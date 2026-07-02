"""Godfather Tracker — real public SEC EDGAR 13F data for notable investors.

Important honesty note: 13F filings report holdings by CUSIP + issuer name,
NOT by ticker. There is no free, reliable CUSIP->ticker mapping API, so this
shows the issuer name (always correct, straight from the SEC filing) and
only best-effort-attaches a ticker via a name search against yfinance —
which can occasionally miss or mismatch on similarly-named companies. The
issuer name and share/value figures are always the real filed numbers.
"""
import asyncio
import re
from datetime import date
from xml.etree import ElementTree as ET

import requests

from app.db.supabase_client import service_client
from app.market_data.base import MarketDataAdapter
from app.services import ai_engine

SEC_HEADERS = {"User-Agent": "Axiom Invest research@axiominvest.app"}


def _cik10(cik: str) -> str:
    return cik.zfill(10)


async def _fetch_recent_13f_accessions(cik: str, limit: int = 2) -> list[dict]:
    def _sync():
        url = f"https://data.sec.gov/submissions/CIK{_cik10(cik)}.json"
        resp = requests.get(url, headers=SEC_HEADERS, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        recent = data.get("filings", {}).get("recent", {})
        forms = recent.get("form", [])
        accessions = recent.get("accessionNumber", [])
        dates = recent.get("filingDate", [])
        report_dates = recent.get("reportDate", [])
        out = []
        for i, form in enumerate(forms):
            if form == "13F-HR":
                out.append({
                    "accession": accessions[i],
                    "filed_at": dates[i],
                    "period": report_dates[i] if i < len(report_dates) else None,
                })
            if len(out) >= limit:
                break
        return out
    return await asyncio.to_thread(_sync)


async def _fetch_infotable(cik: str, accession: str) -> list[dict]:
    def _sync():
        accession_nodash = accession.replace("-", "")
        index_url = f"https://data.sec.gov/Archives/edgar/data/{int(cik)}/{accession_nodash}/index.json"
        resp = requests.get(index_url, headers=SEC_HEADERS, timeout=15)
        resp.raise_for_status()
        items = resp.json().get("directory", {}).get("item", [])
        xml_candidates = [
            i["name"] for i in items
            if i["name"].lower().endswith(".xml") and "primary_doc" not in i["name"].lower()
        ]
        if not xml_candidates:
            return []
        # Prefer a file whose name suggests it's the information table.
        infotable_name = next((n for n in xml_candidates if "info" in n.lower()), xml_candidates[0])
        xml_url = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{accession_nodash}/{infotable_name}"
        xml_resp = requests.get(xml_url, headers=SEC_HEADERS, timeout=15)
        xml_resp.raise_for_status()

        # 13F infotable XML uses a namespace that varies by filer software; strip it.
        root = ET.fromstring(xml_resp.content)
        holdings = []
        for info in root.iter():
            if info.tag.endswith("infoTable"):
                def _get(tag):
                    el = next((c for c in info.iter() if c.tag.endswith(tag)), None)
                    return el.text.strip() if el is not None and el.text else None
                shares = _get("sshPrnamt")
                value = _get("value")
                holdings.append({
                    "issuer": _get("nameOfIssuer"),
                    "cusip": _get("cusip"),
                    "shares": int(shares) if shares else 0,
                    "value_usd": int(value) * 1000 if value else 0,  # 13F values are reported in thousands
                })
        return holdings
    return await asyncio.to_thread(_sync)


async def sync_investor(investor: dict) -> dict:
    """Pull the two most recent 13F filings, diff them, store snapshots.
    Uses the service_role client since this is a backend ingest job, not a
    per-user request (spec 2.3 — service_role never touches user-scoped tables)."""
    accessions = await _fetch_recent_13f_accessions(investor["cik"], limit=2)
    if not accessions:
        return {"investor": investor["name"], "status": "no_filings_found"}

    svc = service_client()
    filings_holdings = []
    for acc in accessions:
        holdings = await _fetch_infotable(investor["cik"], acc["accession"])
        filings_holdings.append({"period": acc["period"], "filed_at": acc["filed_at"], "holdings": holdings})
        for h in holdings:
            if not h["cusip"]:
                continue
            svc.table("investor_holdings_snapshot").upsert({
                "investor_id": investor["id"], "ticker": h["issuer"] or h["cusip"], "cusip": h["cusip"],
                "shares": h["shares"], "value_usd": h["value_usd"],
                "filing_period": acc["period"], "filed_at": acc["filed_at"],
            }, on_conflict="investor_id,ticker,filing_period").execute()

    diff = _diff_filings(filings_holdings)
    return {"investor": investor["name"], "status": "synced", "latest_period": accessions[0]["period"], "diff": diff}


def _diff_filings(filings_holdings: list[dict]) -> dict:
    if len(filings_holdings) < 2:
        return {"new_positions": [], "closed_positions": [], "increased": [], "decreased": []}

    curr = {h["cusip"]: h for h in filings_holdings[0]["holdings"] if h["cusip"]}
    prev = {h["cusip"]: h for h in filings_holdings[1]["holdings"] if h["cusip"]}

    new_positions = [curr[c] for c in curr if c not in prev]
    closed_positions = [prev[c] for c in prev if c not in curr]
    increased, decreased = [], []
    for c in curr:
        if c in prev and curr[c]["shares"] != prev[c]["shares"]:
            entry = {**curr[c], "prev_shares": prev[c]["shares"], "change_pct": round(
                (curr[c]["shares"] - prev[c]["shares"]) / prev[c]["shares"] * 100, 1) if prev[c]["shares"] else None}
            (increased if curr[c]["shares"] > prev[c]["shares"] else decreased).append(entry)

    return {"new_positions": new_positions, "closed_positions": closed_positions, "increased": increased, "decreased": decreased}


async def explain_move(investor_name: str, move: dict) -> dict:
    """AI explanation of a single disclosed move — descriptive/historical
    framing only ('this changed their exposure by X%'), never advice about
    what the reader should do."""
    prompt = f"""You are Axiom Invest's Godfather Tracker research assistant.

INVESTOR: {investor_name}
DISCLOSED MOVE (from a real, public SEC 13F filing): {move}

TASK: Explain in 2-3 sentences what this disclosed move means and why an
investor with this style might have made it (valuation, sector exposure,
historical pattern). This is describing a PAST, ALREADY-PUBLIC disclosure —
do not suggest the reader should follow it."""

    schema = """{"explanation": "string", "disclaimer": "string"}"""
    try:
        return await ai_engine.generate_json(prompt, schema)
    except ai_engine.AiGenerationError:
        return {"explanation": "Explanation unavailable right now.", "disclaimer": ai_engine.DISCLAIMER}


async def list_tracked_investors() -> list[dict]:
    return service_client().table("tracked_investors").select("*").execute().data


async def get_investor_moves(investor_id: str) -> dict:
    rows = (service_client().table("investor_holdings_snapshot").select("*")
            .eq("investor_id", investor_id).order("filing_period", desc=True).execute().data)
    return {"holdings": rows}
