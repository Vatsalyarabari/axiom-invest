"""Shared FastAPI dependencies: auth, market data adapter, rate limiting."""
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.config import settings
from app.db.supabase_client import public_client
from app.market_data.base import MarketDataAdapter
from app.market_data.yfinance_adapter import YFinanceAdapter

security = HTTPBearer()

# In-memory rate limiter for MVP (single process). Swap storage_uri to a
# redis:// URL in slowapi's Limiter(...) to make this multi-process/production
# safe — see spec 4.2. Keyed per-user below, not just per-IP, since limits are
# per-account (e.g. "3 AI analyses per user per hour").
limiter = Limiter(key_func=get_remote_address)


async def get_current_user(creds: HTTPAuthorizationCredentials = Depends(security)):
    """Verify the Supabase JWT from the Authorization header and return the user.

    Mirrors the pattern in spec 2.2. Any failure -> 401 AUTH_REQUIRED so the
    frontend's error handling rules (spec 5.3) can show a consistent toast.
    """
    try:
        result = public_client().auth.get_user(creds.credentials)
        if not result or not result.user:
            raise ValueError("no user on token")
        return result.user
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired token")


def user_id_key(request) -> str:
    """Rate-limit key that falls back to IP if there's no authenticated user yet
    (e.g. the login endpoint itself)."""
    auth = request.headers.get("authorization", "")
    return auth or get_remote_address(request)


_adapter_singleton: MarketDataAdapter | None = None


def get_market_adapter() -> MarketDataAdapter:
    """Provider is chosen by a single env var (MARKET_DATA_PROVIDER) — spec 3.3.
    Only a free yfinance adapter ships in this MVP; add Finnhub/Polygon/etc.
    adapters in market_data/ and register them here without touching any route."""
    global _adapter_singleton
    if _adapter_singleton is None:
        provider = settings.MARKET_DATA_PROVIDER
        if provider == "yfinance":
            _adapter_singleton = YFinanceAdapter()
        else:
            raise ValueError(f"Unknown market data provider: {provider}")
    return _adapter_singleton
