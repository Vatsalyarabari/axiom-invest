"""Portfolio analysis routes (spec 10.4)."""
from fastapi import APIRouter, Depends
from app.db.supabase_client import service_client
from app.deps import get_current_user, get_market_adapter
from app.market_data.base import MarketDataAdapter
from app.services.portfolio import build_portfolio_snapshot

router = APIRouter(prefix="/portfolio", tags=["portfolio"])


async def _snapshot(user_id: str, adapter: MarketDataAdapter) -> dict:
    holdings = service_client().table("holdings").select("*").eq("user_id", user_id).execute().data
    return await build_portfolio_snapshot(holdings, adapter)


@router.get("/summary")
async def summary(user=Depends(get_current_user), adapter: MarketDataAdapter = Depends(get_market_adapter)):
    snap = await _snapshot(user.id, adapter)
    return {"total_value": snap["total_value"], "total_cost": snap["total_cost"], "total_gain_pct": snap["total_gain_pct"]}


@router.get("/risk")
async def risk(user=Depends(get_current_user), adapter: MarketDataAdapter = Depends(get_market_adapter)):
    snap = await _snapshot(user.id, adapter)
    return {
        "risk_score": snap["risk_score"], "risk_flags": snap["risk_flags"],
        "diversification_score": snap["diversification_score"], "concentration_warnings": snap["concentration_warnings"],
        "allocation": snap["allocation"],
    }


@router.get("/allocation")
async def allocation(user=Depends(get_current_user), adapter: MarketDataAdapter = Depends(get_market_adapter)):
    snap = await _snapshot(user.id, adapter)
    return {"allocation": snap["allocation"], "positions": snap["positions"]}
