from fastapi import APIRouter, Depends
from app.models.schemas import SimulateRequest
from app.deps import get_current_user, get_market_adapter
from app.market_data.base import MarketDataAdapter
from app.services import simulation

router = APIRouter(prefix="/simulate", tags=["simulation"])


@router.post("")
async def simulate(body: SimulateRequest, user=Depends(get_current_user),
                    adapter: MarketDataAdapter = Depends(get_market_adapter)):
    return await simulation.simulate_investment(user.id, body.ticker.upper(), body.amount_cad, adapter)
