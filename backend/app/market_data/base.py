"""Market data abstraction layer (spec section 3).

Route handlers and services depend only on MarketDataAdapter, never on a
specific provider's SDK. Swapping providers means writing a new adapter class
and changing MARKET_DATA_PROVIDER in .env — no other code changes.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Optional


def safe_num(value, default=None):
    """Coerce a market-data field to float.

    Providers (yfinance included) occasionally return strings, NaN, or other
    junk for numeric fields on certain tickers instead of a clean float or
    None — this exact bug crashed stock_advisor.py with
    "TypeError: '<' not supported between instances of 'str' and 'int'".
    Every numeric field pulled from an external provider should go through
    this instead of being trusted directly.
    """
    if value is None:
        return default
    try:
        f = float(value)
        if f != f:  # NaN
            return default
        return f
    except (TypeError, ValueError):
        return default


@dataclass
class StockQuote:
    ticker: str
    price: float
    change_pct: float
    market_cap: Optional[float]
    volume: Optional[int]


@dataclass
class StockFundamentals:
    ticker: str
    name: str
    pe_ratio: Optional[float]
    forward_pe: Optional[float]
    revenue_growth: Optional[float]
    earnings_growth: Optional[float]
    profit_margin: Optional[float]
    roe: Optional[float]
    dividend_yield: Optional[float]
    debt_to_equity: Optional[float]
    beta: Optional[float]
    short_ratio: Optional[float]
    analyst_target: Optional[float]
    recommendation_mean: Optional[float]  # 1 = Strong Buy .. 5 = Sell (raw data, not advice)
    num_analysts: Optional[int]
    fifty_two_week_high: Optional[float]
    fifty_two_week_low: Optional[float]
    sector: Optional[str]
    country: Optional[str]
    provider: str = "yfinance"


@dataclass
class NewsArticle:
    ticker: str
    title: str
    url: str
    published_at: str
    source: str
    sentiment: Optional[str] = None  # positive | negative | neutral


@dataclass
class PriceHistoryPoint:
    date: str
    close: float
    volume: Optional[int]


class MarketDataAdapter(ABC):
    @abstractmethod
    async def get_quote(self, ticker: str) -> Optional[StockQuote]: ...

    @abstractmethod
    async def get_fundamentals(self, ticker: str) -> Optional[StockFundamentals]: ...

    @abstractmethod
    async def get_history(self, ticker: str, period: str = "3mo") -> List[PriceHistoryPoint]: ...

    @abstractmethod
    async def get_news(self, ticker: str, limit: int = 10) -> List[NewsArticle]: ...

    @abstractmethod
    async def search_ticker(self, query: str) -> List[dict]: ...

    @abstractmethod
    async def get_earnings(self, ticker: str) -> dict: ...
