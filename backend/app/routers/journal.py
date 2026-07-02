from fastapi import APIRouter, Depends
from app.models.schemas import JournalEntryCreate
from app.deps import get_current_user, get_market_adapter
from app.market_data.base import MarketDataAdapter
from app.services import journal
from app.db.supabase_client import service_client

router = APIRouter(prefix="/journal", tags=["journal"])


def _is_beginner(user_id: str) -> bool:
    row = service_client().table("investment_profiles").select("experience_level").eq("user_id", user_id).single().execute().data
    return (row or {}).get("experience_level") == "beginner"


@router.post("")
async def create(body: JournalEntryCreate, user=Depends(get_current_user)):
    return await journal.create_entry(user.id, body.ticker, body.action, body.reasons, body.notes, body.entry_price)


@router.get("")
async def list_all(user=Depends(get_current_user)):
    return await journal.list_entries(user.id)


@router.post("/{entry_id}/recheck")
async def recheck(entry_id: str, user=Depends(get_current_user), adapter: MarketDataAdapter = Depends(get_market_adapter)):
    return await journal.recheck_entry(entry_id, user.id, adapter, _is_beginner(user.id))
