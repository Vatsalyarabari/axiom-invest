"""Investment profile — onboarding questionnaire, skip flow, partial-progress
resume, and risk-mismatch detection (spec sections 8.1-8.3)."""
from fastapi import APIRouter, Depends
from app.db.supabase_client import service_client
from app.models.schemas import ProfileUpsert
from app.deps import get_current_user
from app.errors import ApiError

router = APIRouter(prefix="/profile", tags=["profile"])

REQUIRED_FIELDS = [
    "experience_level", "risk_tolerance", "investment_goal",
    "time_horizon", "preferred_assets", "loss_scenario_answer",
]


def _check_mismatch(body: ProfileUpsert) -> dict | None:
    """Spec 8.3: Aggressive risk tolerance + 'sell everything' loss-scenario
    answer ('A') suggests the user is more conservative than they selected."""
    if body.risk_tolerance == "aggressive" and body.loss_scenario_answer == "A":
        return {
            "mismatch": True,
            "message": (
                "Your answers suggest you may be more conservative than Aggressive indicates. "
                "Would you like to review your risk tolerance? You can always change it later."
            ),
        }
    return None


@router.get("")
async def get_profile(user=Depends(get_current_user)):
    row = service_client().table("investment_profiles").select("*").eq("user_id", user.id).single().execute()
    return row.data


@router.post("")
async def upsert_profile(body: ProfileUpsert, user=Depends(get_current_user)):
    update = {k: v for k, v in body.model_dump().items() if v is not None}
    svc = service_client()

    existing = svc.table("investment_profiles").select("*").eq("user_id", user.id).single().execute().data
    merged = {**existing, **update}
    complete = all(merged.get(f) for f in REQUIRED_FIELDS)
    update["profile_complete"] = complete

    svc.table("investment_profiles").update(update).eq("user_id", user.id).execute()
    mismatch = _check_mismatch(body)
    result = svc.table("investment_profiles").select("*").eq("user_id", user.id).single().execute().data
    return {"profile": result, "risk_mismatch": mismatch}


@router.put("")
async def update_profile(body: ProfileUpsert, user=Depends(get_current_user)):
    return await upsert_profile(body, user)


@router.get("/complete")
async def profile_complete(user=Depends(get_current_user)):
    row = service_client().table("investment_profiles").select("*").eq("user_id", user.id).single().execute().data
    missing = [f for f in REQUIRED_FIELDS if not row.get(f)]
    return {"complete": bool(row.get("profile_complete")), "missing_fields": missing}


@router.post("/skip")
async def skip_profile(user=Depends(get_current_user)):
    """Spec 8.1: creates an empty (already-exists from registration) profile,
    explicitly marks it incomplete, and is logged as an analytics-worthy event
    by the frontend (skippers correlate with churn)."""
    svc = service_client()
    svc.table("investment_profiles").update({"profile_complete": False}).eq("user_id", user.id).execute()
    return {"skipped": True}


async def require_complete_profile(user=Depends(get_current_user)):
    """Dependency for any AI route — returns PROFILE_INCOMPLETE (422) instead
    of a generic error, per spec 8.1, so the frontend can show the persistent banner."""
    row = service_client().table("investment_profiles").select("profile_complete").eq("user_id", user.id).single().execute().data
    if not row or not row.get("profile_complete"):
        raise ApiError("PROFILE_INCOMPLETE", "Complete your investment profile to unlock AI insights.", 422)
    return user
