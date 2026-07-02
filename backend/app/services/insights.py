"""AI-generated insights: portfolio analysis, idea generation, per-stock thesis.

All three go through ai_engine.generate_json, which enforces the compliance
guardrails. Output here is framed as research/hypothesis, never instruction —
e.g. a stock's "stance" is bullish_case/bearish_case/mixed, not buy/sell.
"""
from app.market_data.base import MarketDataAdapter
from app.services import ai_engine
from app.services.portfolio import build_portfolio_snapshot
from app.db.supabase_client import service_client


async def analyze_portfolio(user_id: str, adapter: MarketDataAdapter, beginner: bool) -> dict:
    holdings = service_client().table("holdings").select("*").eq("user_id", user_id).execute().data
    if not holdings:
        return {
            "summary": "You don't have any holdings yet. Add a holding to get a portfolio analysis.",
            "observations": [], "confidence": "low", "disclaimer": ai_engine.DISCLAIMER,
        }

    snapshot = await build_portfolio_snapshot(holdings, adapter)
    profile = service_client().table("investment_profiles").select("*").eq("user_id", user_id).single().execute().data

    prompt = f"""You are Axiom Invest's portfolio research assistant.

USER'S INVESTMENT PROFILE:
{profile}

CURRENT PORTFOLIO (real numbers, already calculated — do not invent different ones):
Total value: ${snapshot['total_value']}
Total gain/loss: {snapshot['total_gain_pct']}%
Sector allocation: {snapshot['allocation']}
Diversification score (0-100): {snapshot['diversification_score']}
Concentration warnings: {snapshot['concentration_warnings']}
Risk score (0-100): {snapshot['risk_score']}
Risk flags: {snapshot['risk_flags']}
Positions: {snapshot['positions']}

TASK: Write a plain-English portfolio research summary. Explain what the
allocation and risk numbers mean for someone with this profile. Point out
what to research further if the user wants better diversification or lower
concentration risk. Do not tell the user to buy or sell anything specific."""

    schema = """{
  "summary": "string, 2-4 sentences",
  "observations": [{"topic": "string", "explanation": "string"}],
  "confidence": "high | medium | low",
  "disclaimer": "string"
}"""

    result = await ai_engine.generate_json(prompt, schema, beginner=beginner)
    result["portfolio_snapshot"] = snapshot
    return result


async def generate_ideas(user_id: str, adapter: MarketDataAdapter, beginner: bool, sectors: list[str] | None = None) -> dict:
    profile = service_client().table("investment_profiles").select("*").eq("user_id", user_id).single().execute().data
    holdings = service_client().table("holdings").select("ticker").eq("user_id", user_id).execute().data
    held_tickers = {h["ticker"] for h in holdings}

    # Reuses the same free-data screening approach as stock_advisor.py, just
    # without the buy/target/stop framing — we hand the LLM real numbers and
    # ask for research hypotheses, not trade calls.
    universe = sectors or ["Technology", "Healthcare", "Finance", "Consumer", "Industrial"]
    candidates = []

    prompt = f"""You are Axiom Invest's idea-generation research assistant.

USER PROFILE: {profile}
USER'S CURRENT HOLDINGS (avoid duplicating these): {sorted(held_tickers)}
SECTORS OF INTEREST: {universe}

TASK: Suggest 3-5 research ideas (tickers) that could be worth the user's own
further research, given their stated goals and risk tolerance. For each,
explain WHY it's relevant to explore (thematically, not a price prediction).
Never say to buy or sell. Frame everything as "you may want to research"."""

    schema = """{
  "ideas": [{"ticker": "string", "why_relevant": "string", "confidence": "high | medium | low"}],
  "disclaimer": "string"
}"""

    return await ai_engine.generate_json(prompt, schema, beginner=beginner)


async def analyze_stock(ticker: str, adapter: MarketDataAdapter, beginner: bool, user_id: str | None = None) -> dict:
    fundamentals = await adapter.get_fundamentals(ticker)
    quote = await adapter.get_quote(ticker)
    news = await adapter.get_news(ticker, limit=5)

    prompt = f"""You are Axiom Invest's per-stock research assistant. Produce
an investment thesis PAGE for {ticker} — bull case, bear case, a fair-value
ESTIMATE (never call it a prediction or a target), and a confidence score.

REAL DATA (use this, do not invent numbers):
Quote: {quote}
Fundamentals: {fundamentals}
Recent headlines: {[n.title for n in news]}

TASK: Write 3 bull-case bullet points, 3 bear-case bullet points, a fair
value ESTIMATE range (not a prediction), and a confidence score 0-100.
Use "stance" as one of bullish_case / bearish_case / mixed — never
buy/sell/hold as an instruction."""

    schema = """{
  "ticker": "string",
  "bull_case": ["string", "string", "string"],
  "bear_case": ["string", "string", "string"],
  "fair_value_estimate_low": number,
  "fair_value_estimate_high": number,
  "confidence": number,
  "stance": "bullish_case | bearish_case | mixed",
  "disclaimer": "string"
}"""

    result = await ai_engine.generate_json(prompt, schema, beginner=beginner)
    result["confidence_bucket"] = ai_engine.confidence_bucket(result.get("confidence", 0))
    result["quote"] = quote
    result["fundamentals"] = fundamentals

    if user_id:
        service_client().table("ai_insights").insert({
            "user_id": user_id, "kind": "stock_analysis", "ticker": ticker,
            "confidence": result["confidence_bucket"], "content": result,
        }).execute()

    return result
