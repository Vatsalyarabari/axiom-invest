from fastapi import APIRouter, Depends
from app.deps import get_current_user, get_market_adapter
from app.market_data.base import MarketDataAdapter
from app.services import earnings
from app.db.supabase_client import service_client

router = APIRouter(prefix="/earnings", tags=["earnings"])


def _is_beginner(user_id: str) -> bool:
    row = service_client().table("investment_profiles").select("experience_level").eq("user_id", user_id).single().execute().data
    return (row or {}).get("experience_level") == "beginner"


@router.get("/{ticker}")
async def get_earnings_summary(ticker: str, user=Depends(get_current_user),
                                adapter: MarketDataAdapter = Depends(get_market_adapter)):
    return await earnings.earnings_summary(ticker.upper(), adapter, _is_beginner(user.id))
