"""News intelligence: 'why does this matter to you' instead of a raw feed."""
from app.market_data.base import MarketDataAdapter
from app.services import ai_engine
from app.db.supabase_client import service_client


async def personalized_news(user_id: str, ticker: str, adapter: MarketDataAdapter, beginner: bool) -> dict:
    articles = await adapter.get_news(ticker, limit=5)
    if not articles:
        return {"ticker": ticker, "articles": [], "relevance": None, "disclaimer": ai_engine.DISCLAIMER}

    holding = service_client().table("holdings").select("quantity").eq("user_id", user_id).eq("ticker", ticker).execute().data
    is_held = bool(holding)

    prompt = f"""You are Axiom Invest's news relevance assistant.

TICKER: {ticker}
USER HOLDS THIS STOCK: {is_held}
RECENT HEADLINES: {[{"title": a.title, "source": a.source} for a in articles]}

TASK: In 2-3 sentences, explain what these headlines mean and why they may
or may not matter to someone tracking this stock. Do not tell the user to
buy, sell, or hold. Just explain the news in plain English and its likely
relevance (does it affect fundamentals, sentiment, or is it noise?)."""

    schema = """{"relevance_summary": "string", "likely_impact": "high | medium | low | noise", "disclaimer": "string"}"""

    try:
        analysis = await ai_engine.generate_json(prompt, schema, beginner=beginner)
    except ai_engine.AiGenerationError:
        analysis = {"relevance_summary": "Analysis unavailable right now.", "likely_impact": "unknown", "disclaimer": ai_engine.DISCLAIMER}

    return {"ticker": ticker, "articles": articles, "analysis": analysis}
