"""Godfather Tracker routes — real public SEC 13F data, no brokerage needed."""
from fastapi import APIRouter, Depends
from app.deps import get_current_user
from app.services import godfather
from app.errors import ApiError
from app.db.supabase_client import service_client

router = APIRouter(prefix="/godfather", tags=["godfather tracker"])


@router.get("/investors")
async def investors(user=Depends(get_current_user)):
    return await godfather.list_tracked_investors()


@router.get("/investors/{investor_id}/holdings")
async def investor_holdings(investor_id: str, user=Depends(get_current_user)):
    return await godfather.get_investor_moves(investor_id)


@router.post("/investors/{investor_id}/sync")
async def sync_investor(investor_id: str, user=Depends(get_current_user)):
    """Pulls the investor's latest public 13F filing from SEC EDGAR right now.
    In production this would run as a scheduled background job (13Fs are
    filed quarterly) rather than on-demand per request."""
    investor = service_client().table("tracked_investors").select("*").eq("id", investor_id).single().execute().data
    if not investor:
        raise ApiError("NOT_FOUND", "Unknown tracked investor.", 404)
    return await godfather.sync_investor(investor)


@router.post("/investors/{investor_id}/explain-move")
async def explain_move(investor_id: str, move: dict, user=Depends(get_current_user)):
    investor = service_client().table("tracked_investors").select("*").eq("id", investor_id).single().execute().data
    if not investor:
        raise ApiError("NOT_FOUND", "Unknown tracked investor.", 404)
    result = await godfather.explain_move(investor["name"], move)
    service_client().table("ai_insights").insert({
        "user_id": user.id, "kind": "godfather_move", "ticker": move.get("issuer"),
        "confidence": "medium", "content": {**result, "investor": investor["name"], "move": move},
    }).execute()
    return result
