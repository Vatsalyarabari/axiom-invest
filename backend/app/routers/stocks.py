"""Stock quotes/fundamentals/news/financials (spec 10.5)."""
from fastapi import APIRouter, Depends
from app.deps import get_market_adapter
from app.market_data.base import MarketDataAdapter
from app.errors import ApiError

router = APIRouter(prefix="/stocks", tags=["stocks"])


@router.get("/search")
async def search(q: str, adapter: MarketDataAdapter = Depends(get_market_adapter)):
    return await adapter.search_ticker(q)


@router.get("/{ticker}")
async def get_stock(ticker: str, adapter: MarketDataAdapter = Depends(get_market_adapter)):
    quote = await adapter.get_quote(ticker.upper())
    fundamentals = await adapter.get_fundamentals(ticker.upper())
    if not quote and not fundamentals:
        raise ApiError("TICKER_INVALID", f"'{ticker}' isn't a recognized ticker.", 422)
    return {"quote": quote, "fundamentals": fundamentals}


@router.get("/{ticker}/news")
async def get_news(ticker: str, adapter: MarketDataAdapter = Depends(get_market_adapter)):
    return await adapter.get_news(ticker.upper(), limit=10)


@router.get("/{ticker}/financials")
async def get_financials(ticker: str, adapter: MarketDataAdapter = Depends(get_market_adapter)):
    fundamentals = await adapter.get_fundamentals(ticker.upper())
    history = await adapter.get_history(ticker.upper())
    if not fundamentals:
        raise ApiError("TICKER_INVALID", f"'{ticker}' isn't a recognized ticker.", 422)
    return {"fundamentals": fundamentals, "history": history}
