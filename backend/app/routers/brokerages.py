"""Real brokerage sync — IBKR and Questrade only (see brokerages/base.py for why)."""
from fastapi import APIRouter, Depends
from app.deps import get_current_user
from app.db.supabase_client import service_client
from app.config import settings
from app.brokerages.ibkr import IBKRAdapter
from app.brokerages.questrade import QuestradeAdapter
from app.errors import ApiError

router = APIRouter(prefix="/accounts", tags=["brokerage sync"])


@router.post("/{account_id}/sync")
async def sync_account(account_id: str, user=Depends(get_current_user)):
    account = service_client().table("accounts").select("*").eq("id", account_id).eq("user_id", user.id).single().execute().data
    if not account:
        raise ApiError("NOT_FOUND", "Unknown account.", 404)
    if account["source"] not in ("ibkr", "questrade"):
        raise ApiError("SYNC_NOT_SUPPORTED", f"Live sync isn't available for {account['source']} — add holdings manually instead.", 422)

    if account["source"] == "ibkr":
        adapter = IBKRAdapter(settings.IBKR_GATEWAY_URL)
    else:
        if not settings.QUESTRADE_REFRESH_TOKEN:
            raise ApiError("SYNC_NOT_CONFIGURED", "Set QUESTRADE_REFRESH_TOKEN in .env first.", 422)
        adapter = QuestradeAdapter(settings.QUESTRADE_REFRESH_TOKEN)

    try:
        positions = await adapter.get_positions()
    except Exception as e:
        raise ApiError("MARKET_DATA_UNAVAILABLE", f"Couldn't reach {account['source']}: {e}", 503)

    svc = service_client()
    svc.table("holdings").delete().eq("account_id", account_id).execute()
    inserted = []
    for p in positions:
        if p.quantity <= 0:
            continue
        row = svc.table("holdings").insert({
            "user_id": user.id, "account_id": account_id, "ticker": p.ticker,
            "quantity": p.quantity, "avg_price": p.avg_price or 0.01,
        }).execute()
        inserted.append(row.data[0])

    svc.table("accounts").update({"last_synced_at": "now()"}).eq("id", account_id).execute()
    return {"synced_positions": len(inserted), "holdings": inserted}
