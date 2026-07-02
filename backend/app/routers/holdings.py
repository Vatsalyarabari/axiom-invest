"""Manual holdings CRUD (spec 10.3). This is the MVP's brokerage-connection
story: the spec itself defers real brokerage OAuth to a post-MVP decision
(SnapTrade vs Plaid). accounts.source records which broker a holding is
associated with even though only 'manual' has live entry today."""
import csv
import io
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from app.db.supabase_client import service_client
from app.models.schemas import HoldingCreate, HoldingUpdate, AccountCreate
from app.deps import get_current_user, get_market_adapter
from app.market_data.base import MarketDataAdapter
from app.errors import ApiError

router = APIRouter(tags=["holdings"])


@router.post("/accounts")
async def create_account(body: AccountCreate, user=Depends(get_current_user)):
    row = service_client().table("accounts").insert({
        "user_id": user.id, "source": body.source, "label": body.label,
        "sync_enabled": body.source in ("ibkr", "questrade"),
    }).execute()
    return row.data[0]


@router.get("/accounts")
async def list_accounts(user=Depends(get_current_user)):
    return service_client().table("accounts").select("*").eq("user_id", user.id).execute().data


@router.post("/holdings")
async def add_holding(body: HoldingCreate, user=Depends(get_current_user),
                       adapter: MarketDataAdapter = Depends(get_market_adapter)):
    quote = await adapter.get_quote(body.ticker.upper())
    if not quote:
        raise ApiError("TICKER_INVALID", f"'{body.ticker}' isn't a recognized ticker.", 422)
    row = service_client().table("holdings").insert({
        "user_id": user.id, "account_id": body.account_id, "ticker": body.ticker.upper(),
        "quantity": body.quantity, "avg_price": body.avg_price,
    }).execute()
    return row.data[0]


@router.get("/holdings")
async def list_holdings(user=Depends(get_current_user), adapter: MarketDataAdapter = Depends(get_market_adapter)):
    rows = service_client().table("holdings").select("*").eq("user_id", user.id).execute().data
    enriched = []
    for r in rows:
        quote = await adapter.get_quote(r["ticker"])
        price = quote.price if quote else r["avg_price"]
        enriched.append({**r, "current_price": price, "market_value": round(price * r["quantity"], 2)})
    return enriched


@router.put("/holdings/{holding_id}")
async def update_holding(holding_id: str, body: HoldingUpdate, user=Depends(get_current_user)):
    update = {k: v for k, v in body.model_dump().items() if v is not None}
    existing = service_client().table("holdings").select("id").eq("id", holding_id).eq("user_id", user.id).execute().data
    if not existing:
        raise ApiError("HOLDING_NOT_FOUND", "No holding with that ID exists for your account.", 404, field="holding_id")
    row = service_client().table("holdings").update(update).eq("id", holding_id).execute()
    return row.data[0]


@router.delete("/holdings/{holding_id}")
async def delete_holding(holding_id: str, user=Depends(get_current_user)):
    existing = service_client().table("holdings").select("id").eq("id", holding_id).eq("user_id", user.id).execute().data
    if not existing:
        raise ApiError("HOLDING_NOT_FOUND", "No holding with that ID exists for your account.", 404, field="holding_id")
    service_client().table("holdings").delete().eq("id", holding_id).execute()
    return {"deleted": True}


@router.get("/holdings/export")
async def export_holdings(user=Depends(get_current_user)):
    rows = service_client().table("holdings").select("*").eq("user_id", user.id).execute().data
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=["ticker", "quantity", "avg_price", "created_at"])
    writer.writeheader()
    for r in rows:
        writer.writerow({k: r.get(k) for k in ["ticker", "quantity", "avg_price", "created_at"]})
    buf.seek(0)
    return StreamingResponse(buf, media_type="text/csv",
                              headers={"Content-Disposition": "attachment; filename=holdings.csv"})
