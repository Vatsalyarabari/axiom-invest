"""Free, default MarketDataAdapter backed by yfinance.

No API key required. Good enough for an MVP; swap in Finnhub/Polygon later
for better rate limits and news sentiment without touching any route handler.
"""
import asyncio
from datetime import datetime
from typing import List, Optional

import yfinance as yf

from app.market_data.base import (
    MarketDataAdapter, StockQuote, StockFundamentals, NewsArticle,
    PriceHistoryPoint, safe_num,
)


class YFinanceAdapter(MarketDataAdapter):
    async def get_quote(self, ticker: str) -> Optional[StockQuote]:
        return await asyncio.to_thread(self._get_quote_sync, ticker)

    def _get_quote_sync(self, ticker: str) -> Optional[StockQuote]:
        try:
            t = yf.Ticker(ticker)
            info = t.info
            hist = t.history(period="5d")
            if hist.empty:
                return None
            price = safe_num(hist["Close"].iloc[-1])
            prev = safe_num(hist["Close"].iloc[-2]) if len(hist) > 1 else price
            change_pct = ((price - prev) / prev * 100) if price and prev else 0.0
            return StockQuote(
                ticker=ticker,
                price=price or 0.0,
                change_pct=round(change_pct, 2),
                market_cap=safe_num(info.get("marketCap")),
                volume=int(safe_num(info.get("volume"), 0) or 0),
            )
        except Exception:
            return None

    async def get_fundamentals(self, ticker: str) -> Optional[StockFundamentals]:
        return await asyncio.to_thread(self._get_fundamentals_sync, ticker)

    def _get_fundamentals_sync(self, ticker: str) -> Optional[StockFundamentals]:
        try:
            info = yf.Ticker(ticker).info
            if not info or info.get("regularMarketPrice") is None and info.get("currentPrice") is None:
                # Some delisted/invalid tickers still return a near-empty info dict
                if not info.get("longName") and not info.get("shortName"):
                    return None
            return StockFundamentals(
                ticker=ticker,
                name=info.get("longName") or info.get("shortName") or ticker,
                pe_ratio=safe_num(info.get("trailingPE")),
                forward_pe=safe_num(info.get("forwardPE")),
                revenue_growth=safe_num(info.get("revenueGrowth")),
                earnings_growth=safe_num(info.get("earningsGrowth")),
                profit_margin=safe_num(info.get("profitMargins")),
                roe=safe_num(info.get("returnOnEquity")),
                dividend_yield=safe_num(info.get("dividendYield")),
                debt_to_equity=safe_num(info.get("debtToEquity")),
                beta=safe_num(info.get("beta")),
                short_ratio=safe_num(info.get("shortRatio")),
                analyst_target=safe_num(info.get("targetMeanPrice")),
                recommendation_mean=safe_num(info.get("recommendationMean")),
                num_analysts=int(safe_num(info.get("numberOfAnalystOpinions"), 0) or 0),
                fifty_two_week_high=safe_num(info.get("fiftyTwoWeekHigh")),
                fifty_two_week_low=safe_num(info.get("fiftyTwoWeekLow")),
                sector=info.get("sector"),
                country=info.get("country"),
            )
        except Exception:
            return None

    async def get_history(self, ticker: str, period: str = "3mo") -> List[PriceHistoryPoint]:
        return await asyncio.to_thread(self._get_history_sync, ticker, period)

    def _get_history_sync(self, ticker: str, period: str) -> List[PriceHistoryPoint]:
        try:
            hist = yf.Ticker(ticker).history(period=period)
            if hist.empty:
                return []
            out = []
            for idx, row in hist.iterrows():
                out.append(PriceHistoryPoint(
                    date=idx.strftime("%Y-%m-%d"),
                    close=safe_num(row["Close"], 0.0),
                    volume=int(safe_num(row.get("Volume"), 0) or 0),
                ))
            return out
        except Exception:
            return []

    async def get_news(self, ticker: str, limit: int = 10) -> List[NewsArticle]:
        return await asyncio.to_thread(self._get_news_sync, ticker, limit)

    def _get_news_sync(self, ticker: str, limit: int) -> List[NewsArticle]:
        try:
            items = yf.Ticker(ticker).news or []
            out = []
            for item in items[:limit]:
                # yfinance news schema has shifted between versions; be defensive.
                content = item.get("content", item)
                title = content.get("title") or item.get("title") or ""
                url = (content.get("clickThroughUrl") or {}).get("url") or content.get("canonicalUrl", {}).get("url") or item.get("link", "")
                pub = content.get("pubDate") or item.get("providerPublishTime")
                source = (content.get("provider") or {}).get("displayName") or item.get("publisher", "")
                if not title:
                    continue
                out.append(NewsArticle(
                    ticker=ticker,
                    title=title,
                    url=url or "",
                    published_at=str(pub) if pub else datetime.utcnow().isoformat(),
                    source=source or "Unknown",
                ))
            return out
        except Exception:
            return []

    async def search_ticker(self, query: str) -> List[dict]:
        return await asyncio.to_thread(self._search_ticker_sync, query)

    def _search_ticker_sync(self, query: str) -> List[dict]:
        try:
            results = yf.Search(query, max_results=8).quotes
            return [
                {"symbol": r.get("symbol"), "name": r.get("shortname") or r.get("longname"), "exchange": r.get("exchange")}
                for r in results if r.get("symbol")
            ]
        except Exception:
            return []

    async def get_earnings(self, ticker: str) -> dict:
        return await asyncio.to_thread(self._get_earnings_sync, ticker)

    def _get_earnings_sync(self, ticker: str) -> dict:
        try:
            t = yf.Ticker(ticker)
            cal = t.calendar or {}
            eps_est = None
            eps_actual = None
            rev_est = None
            rev_actual = None
            try:
                eh = t.earnings_history
                if eh is not None and not eh.empty:
                    last = eh.iloc[-1]
                    eps_est = safe_num(last.get("epsEstimate"))
                    eps_actual = safe_num(last.get("epsActual"))
            except Exception:
                pass
            next_date = None
            try:
                dates = cal.get("Earnings Date")
                if dates:
                    next_date = str(dates[0])
            except Exception:
                pass
            return {
                "ticker": ticker,
                "next_earnings_date": next_date,
                "eps_estimate": eps_est,
                "eps_actual": eps_actual,
                "revenue_estimate": rev_est,
                "revenue_actual": rev_actual,
            }
        except Exception:
            return {"ticker": ticker, "next_earnings_date": None, "eps_estimate": None,
                    "eps_actual": None, "revenue_estimate": None, "revenue_actual": None}
