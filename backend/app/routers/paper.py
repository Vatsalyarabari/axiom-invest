"""Paper trading routes (spec 10.8)."""
from fastapi import APIRouter, Depends
from app.db.supabase_client import service_client
from app.models.schemas import PaperTradeRequest
from app.deps import get_current_user, get_market_adapter
from app.market_data.base import MarketDataAdapter
from app.services import paper_trading

router = APIRouter(prefix="/paper", tags=["paper trading"])


@router.get("/account")
async def account(user=Depends(get_current_user)):
    return service_client().table("paper_accounts").select("*").eq("user_id", user.id).single().execute().data


@router.post("/trades")
async def trade(body: PaperTradeRequest, user=Depends(get_current_user),
                 adapter: MarketDataAdapter = Depends(get_market_adapter)):
    return await paper_trading.execute_trade(user.id, body.ticker.upper(), body.action, body.quantity, body.trade_reason, adapter)


@router.get("/trades")
async def trades(user=Depends(get_current_user), limit: int = 50, offset: int = 0):
    account_row = service_client().table("paper_accounts").select("id").eq("user_id", user.id).single().execute().data
    rows = (service_client().table("paper_trades").select("*").eq("account_id", account_row["id"])
            .order("created_at", desc=True).range(offset, offset + limit - 1).execute().data)
    return rows


@router.get("/positions")
async def positions(user=Depends(get_current_user), adapter: MarketDataAdapter = Depends(get_market_adapter)):
    dash = await paper_trading.get_paper_dashboard(user.id, adapter)
    return dash["positions"]


@router.get("/portfolio")
async def paper_portfolio(user=Depends(get_current_user), adapter: MarketDataAdapter = Depends(get_market_adapter)):
    return await paper_trading.get_paper_dashboard(user.id, adapter)


@router.post("/reset")
async def reset(user=Depends(get_current_user)):
    return await paper_trading.reset_paper_account(user.id)
