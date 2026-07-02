"""Investment journal — log why you bought something, and later check
whether that reasoning still holds up against current data."""
from datetime import datetime, timezone

from app.market_data.base import MarketDataAdapter
from app.services import ai_engine
from app.db.supabase_client import service_client


async def create_entry(user_id: str, ticker: str, action: str, reasons: list[str],
                        notes: str | None, entry_price: float | None) -> dict:
    row = service_client().table("journal_entries").insert({
        "user_id": user_id, "ticker": ticker.upper(), "action": action,
        "reasons": reasons, "notes": notes, "entry_price": entry_price,
    }).execute()
    return row.data[0]


async def list_entries(user_id: str) -> list[dict]:
    return service_client().table("journal_entries").select("*").eq("user_id", user_id).order("created_at", desc=True).execute().data


async def recheck_entry(entry_id: str, user_id: str, adapter: MarketDataAdapter, beginner: bool) -> dict:
    entry = service_client().table("journal_entries").select("*").eq("id", entry_id).eq("user_id", user_id).single().execute().data
    fundamentals = await adapter.get_fundamentals(entry["ticker"])
    quote = await adapter.get_quote(entry["ticker"])
    news = await adapter.get_news(entry["ticker"], limit=3)

    price_change_pct = None
    if entry.get("entry_price") and quote and quote.price:
        price_change_pct = round((quote.price - entry["entry_price"]) / entry["entry_price"] * 100, 2)

    prompt = f"""You are Axiom Invest's investment journal assistant.

ORIGINAL REASONS THE USER GAVE FOR THIS {entry['action'].upper()} ({entry['ticker']}): {entry['reasons']}
ORIGINAL NOTES: {entry.get('notes')}
PRICE CHANGE SINCE ENTRY: {price_change_pct}%
CURRENT FUNDAMENTALS: {fundamentals}
RECENT HEADLINES: {[n.title for n in news]}

TASK: Compare the original reasoning to what's true today. Say whether each
original reason still holds, has weakened, or has strengthened, and give an
overall verdict: 'thesis_still_valid', 'thesis_weakened', or
'thesis_strengthened'. This is retrospective self-reflection help, not a
buy/sell instruction."""

    schema = """{
  "verdict": "thesis_still_valid | thesis_weakened | thesis_strengthened",
  "reason_by_reason": [{"original_reason": "string", "still_holds": true, "note": "string"}],
  "summary": "string",
  "disclaimer": "string"
}"""

    try:
        result = await ai_engine.generate_json(prompt, schema, beginner=beginner)
    except ai_engine.AiGenerationError:
        result = {"verdict": "unknown", "reason_by_reason": [], "summary": "Recheck unavailable right now.", "disclaimer": ai_engine.DISCLAIMER}

    service_client().table("journal_entries").update({
        "last_reviewed_at": datetime.now(timezone.utc).isoformat(),
        "last_review_verdict": result.get("verdict"),
        "last_review_content": result,
    }).eq("id", entry_id).execute()

    return {**result, "price_change_pct": price_change_pct}
