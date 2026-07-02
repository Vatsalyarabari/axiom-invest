"""Axiom Invest backend — FastAPI app entrypoint.

Run with: uvicorn app.main:app --reload --port 8000
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import HTTPException as FastAPIHTTPException
from slowapi.errors import RateLimitExceeded
from slowapi import _rate_limit_exceeded_handler

from app.config import settings
from app.deps import limiter
from app.errors import ApiError, api_error_handler, http_exception_handler, unhandled_exception_handler
from app.routers import auth, profile, holdings, portfolio, stocks, ai, watchlist, paper, godfather, news, earnings, simulate, journal, brokerages

app = FastAPI(title="Axiom Invest API", version="0.1.0")

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_exception_handler(ApiError, api_error_handler)
app.add_exception_handler(FastAPIHTTPException, http_exception_handler)
app.add_exception_handler(Exception, unhandled_exception_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(profile.router)
app.include_router(holdings.router)
app.include_router(brokerages.router)
app.include_router(portfolio.router)
app.include_router(stocks.router)
app.include_router(ai.router)
app.include_router(watchlist.router)
app.include_router(paper.router)
app.include_router(godfather.router)
app.include_router(news.router)
app.include_router(earnings.router)
app.include_router(simulate.router)
app.include_router(journal.router)


@app.get("/health")
async def health():
    return {"status": "ok", "env": settings.ENV}
