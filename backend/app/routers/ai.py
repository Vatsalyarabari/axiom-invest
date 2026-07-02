"""AI routes (spec 10.6) — rate limited per spec 4.2 (in-memory limiter for
this MVP; swap the Limiter storage_uri in deps.py to redis:// for multi-process)."""
from fastapi import APIRouter, Depends, Request
from app.db.supabase_client import service_client
from app.models.schemas import AnalyzeStockRequest, InsightStatusUpdate
from app.deps import get_current_user, get_market_adapter, limiter
from app.market_data.base import MarketDataAdapter
from app.services import insights, ai_engine
from app.routers.profile import require_complete_profile
from app.errors import ApiError

router = APIRouter(prefix="/ai", tags=["ai"])


def _is_beginner(user_id: str) -> bool:
    row = service_client().table("investment_profiles").select("experience_level").eq("user_id", user_id).single().execute().data
    return (row or {}).get("experience_level") == "beginner"


@router.post("/analyze-portfolio")
@limiter.limit("3/hour")
async def analyze_portfolio(request: Request, user=Depends(require_complete_profile),
                             adapter: MarketDataAdapter = Depends(get_market_adapter)):
    try:
        result = await insights.analyze_portfolio(user.id, adapter, _is_beginner(user.id))
    except ai_engine.AiGenerationError as e:
        raise ApiError("AI_GENERATION_FAILED", "The AI couldn't generate a valid response. Please try again.", 503)
    service_client().table("ai_insights").insert({
        "user_id": user.id, "kind": "portfolio_analysis", "confidence": result.get("confidence", "medium"), "content": result,
    }).execute()
    return result


@router.post("/generate-ideas")
@limiter.limit("5/day")
async def generate_ideas(request: Request, user=Depends(require_complete_profile),
                          adapter: MarketDataAdapter = Depends(get_market_adapter)):
    try:
        result = await insights.generate_ideas(user.id, adapter, _is_beginner(user.id))
    except ai_engine.AiGenerationError:
        raise ApiError("AI_GENERATION_FAILED", "The AI couldn't generate a valid response. Please try again.", 503)
    for idea in result.get("ideas", []):
        service_client().table("ai_insights").insert({
            "user_id": user.id, "kind": "idea", "ticker": idea.get("ticker"),
            "confidence": idea.get("confidence", "medium"), "content": idea,
        }).execute()
    return result


@router.post("/analyze-stock/{ticker}")
@limiter.limit("10/day")
async def analyze_stock(request: Request, ticker: str, user=Depends(require_complete_profile),
                         adapter: MarketDataAdapter = Depends(get_market_adapter)):
    try:
        return await insights.analyze_stock(ticker.upper(), adapter, _is_beginner(user.id), user_id=user.id)
    except ai_engine.AiGenerationError:
        raise ApiError("AI_GENERATION_FAILED", "The AI couldn't generate a valid response. Please try again.", 503)


@router.get("/insights")
async def list_insights(user=Depends(get_current_user), status: str | None = None):
    q = service_client().table("ai_insights").select("*").eq("user_id", user.id)
    if status:
        q = q.eq("status", status)
    return q.order("created_at", desc=True).execute().data


@router.patch("/insights/{insight_id}")
async def update_insight(insight_id: str, body: InsightStatusUpdate, user=Depends(get_current_user)):
    row = service_client().table("ai_insights").update({"status": body.status}).eq("id", insight_id).eq("user_id", user.id).execute()
    return row.data[0]


@router.delete("/insights/{insight_id}")
async def delete_insight(insight_id: str, user=Depends(get_current_user)):
    service_client().table("ai_insights").delete().eq("id", insight_id).eq("user_id", user.id).execute()
    return {"deleted": True}
