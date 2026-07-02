"""Watchlist (spec 10.7)."""
from fastapi import APIRouter, Depends
from app.db.supabase_client import service_client
from app.models.schemas import WatchlistCreate
from app.deps import get_current_user, get_market_adapter
from app.market_data.base import MarketDataAdapter

router = APIRouter(prefix="/watchlist", tags=["watchlist"])


@router.post("")
async def add(body: WatchlistCreate, user=Depends(get_current_user)):
    row = service_client().table("watchlist").upsert({
        "user_id": user.id, "ticker": body.ticker.upper(), "note": body.note,
    }, on_conflict="user_id,ticker").execute()
    return row.data[0]


@router.get("")
async def list_watchlist(user=Depends(get_current_user), adapter: MarketDataAdapter = Depends(get_market_adapter)):
    rows = service_client().table("watchlist").select("*").eq("user_id", user.id).execute().data
    enriched = []
    for r in rows:
        quote = await adapter.get_quote(r["ticker"])
        enriched.append({**r, "price": quote.price if quote else None, "change_pct": quote.change_pct if quote else None})
    return enriched


@router.delete("/{item_id}")
async def remove(item_id: str, user=Depends(get_current_user)):
    service_client().table("watchlist").delete().eq("id", item_id).eq("user_id", user.id).execute()
    return {"deleted": True}
