"""Portfolio aggregation, allocation, and risk scoring.

This is deliberately descriptive, not prescriptive: it produces numbers
(diversification %, concentration score, sector weights, correlation-style
risk flags) that the AI layer explains in plain language, but it never
outputs a buy/sell instruction itself. That split keeps the compliance
guardrail enforcement in exactly one place (ai_engine.py).
"""
from collections import defaultdict
from app.market_data.base import MarketDataAdapter


async def build_portfolio_snapshot(holdings: list[dict], adapter: MarketDataAdapter) -> dict:
    """holdings: [{ticker, quantity, avg_price, account_id, source}, ...]"""
    positions = []
    sector_value: dict[str, float] = defaultdict(float)
    total_value = 0.0
    total_cost = 0.0

    for h in holdings:
        ticker = h["ticker"]
        quote = await adapter.get_quote(ticker)
        fundamentals = await adapter.get_fundamentals(ticker)
        price = quote.price if quote else h["avg_price"]
        qty = h["quantity"]
        value = price * qty
        cost = h["avg_price"] * qty
        sector = (fundamentals.sector if fundamentals else None) or "Unknown"

        total_value += value
        total_cost += cost
        sector_value[sector] += value

        positions.append({
            "ticker": ticker,
            "quantity": qty,
            "avg_price": h["avg_price"],
            "current_price": price,
            "market_value": round(value, 2),
            "unrealized_gain_pct": round(((price - h["avg_price"]) / h["avg_price"]) * 100, 2) if h["avg_price"] else 0.0,
            "sector": sector,
            "beta": fundamentals.beta if fundamentals else None,
        })

    allocation = [
        {"sector": s, "value": round(v, 2), "pct": round((v / total_value * 100), 1) if total_value else 0.0}
        for s, v in sorted(sector_value.items(), key=lambda x: -x[1])
    ]

    diversification_score, concentration_warnings = _score_diversification(allocation)
    risk_score, risk_flags = _score_risk(positions, total_value)

    return {
        "total_value": round(total_value, 2),
        "total_cost": round(total_cost, 2),
        "total_gain_pct": round(((total_value - total_cost) / total_cost * 100), 2) if total_cost else 0.0,
        "positions": positions,
        "allocation": allocation,
        "diversification_score": diversification_score,
        "concentration_warnings": concentration_warnings,
        "risk_score": risk_score,
        "risk_flags": risk_flags,
    }


def _score_diversification(allocation: list[dict]) -> tuple[int, list[str]]:
    """Herfindahl-style concentration check. 100 = perfectly diversified across
    many sectors, drops sharply if one sector dominates."""
    if not allocation:
        return 0, []
    hhi = sum((a["pct"] / 100) ** 2 for a in allocation)  # 1/n_sectors <= hhi <= 1
    score = max(0, round((1 - hhi) * 100))
    warnings = []
    for a in allocation:
        if a["pct"] >= 40:
            warnings.append(f"{a['sector']} makes up {a['pct']}% of your portfolio — concentrated in one sector.")
    return score, warnings


def _score_risk(positions: list[dict], total_value: float) -> tuple[int, list[str]]:
    if not positions or not total_value:
        return 50, []
    weighted_beta = sum(
        (p["market_value"] / total_value) * (p["beta"] if p["beta"] is not None else 1.0)
        for p in positions
    )
    # Map weighted beta (~0.5 low .. ~2.0 high) onto a 0-100 "risk score" where
    # higher = higher volatility relative to the market.
    score = max(0, min(100, round((weighted_beta / 2.0) * 100)))
    flags = []
    if weighted_beta > 1.4:
        flags.append(f"Portfolio-weighted beta is {round(weighted_beta, 2)} — more volatile than the broad market.")
    single_names = [p for p in positions if total_value and (p["market_value"] / total_value) > 0.25]
    for p in single_names:
        flags.append(f"{p['ticker']} alone is {round(p['market_value'] / total_value * 100, 1)}% of your portfolio.")
    return score, flags
