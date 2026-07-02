"""Earnings assistant: turns a report into beat/miss + a plain-English summary."""
from app.market_data.base import MarketDataAdapter
from app.services import ai_engine


async def earnings_summary(ticker: str, adapter: MarketDataAdapter, beginner: bool) -> dict:
    data = await adapter.get_earnings(ticker)
    eps_actual, eps_estimate = data.get("eps_actual"), data.get("eps_estimate")

    eps_result = "unknown"
    if eps_actual is not None and eps_estimate is not None:
        eps_result = "beat" if eps_actual > eps_estimate else ("miss" if eps_actual < eps_estimate else "in_line")

    prompt = f"""You are Axiom Invest's earnings assistant.

TICKER: {ticker}
EPS ACTUAL: {eps_actual}  EPS ESTIMATE: {eps_estimate}  RESULT: {eps_result}
NEXT EARNINGS DATE: {data.get('next_earnings_date')}

TASK: Write a 2-3 sentence plain-English summary of what this earnings
result likely means (e.g. revenue drivers, margin pressure) based on the
EPS beat/miss direction. If data is missing, say so honestly instead of
guessing specifics. Do not recommend buying or selling."""

    schema = """{"summary": "string", "overall_impact": "positive | negative | neutral | unclear", "disclaimer": "string"}"""

    try:
        analysis = await ai_engine.generate_json(prompt, schema, beginner=beginner)
    except ai_engine.AiGenerationError:
        analysis = {"summary": "Summary unavailable right now.", "overall_impact": "unclear", "disclaimer": ai_engine.DISCLAIMER}

    return {**data, "eps_result": eps_result, "analysis": analysis}
