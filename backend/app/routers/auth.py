"""Thin wrapper around Supabase Auth (spec 10.1). The frontend can also call
Supabase directly with the anon key for login/register — these routes exist
so the whole API surface is consistent and so we can create the matching
public.users row + paper_accounts row on registration."""
from fastapi import APIRouter, Depends
from app.db.supabase_client import public_client, service_client
from app.models.schemas import RegisterRequest, LoginRequest
from app.errors import ApiError
from app.deps import get_current_user

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register")
async def register(body: RegisterRequest):
    try:
        result = public_client().auth.sign_up({"email": body.email, "password": body.password})
    except Exception as e:
        raise ApiError("AUTH_REGISTER_FAILED", str(e), 400)

    if not result.user:
        raise ApiError("AUTH_REGISTER_FAILED", "Registration failed.", 400)

    # Create the app-level profile row + paper trading account with service_role
    # (bypasses RLS deliberately — this is a backend-only write on signup).
    svc = service_client()
    svc.table("users").insert({
        "id": result.user.id, "name": body.name, "email": body.email, "country": body.country,
    }).execute()
    svc.table("investment_profiles").insert({"user_id": result.user.id}).execute()
    svc.table("paper_accounts").insert({"user_id": result.user.id}).execute()

    return {"user_id": result.user.id, "email": body.email, "message": "Check your email to verify your account."}


@router.post("/login")
async def login(body: LoginRequest):
    try:
        result = public_client().auth.sign_in_with_password({"email": body.email, "password": body.password})
    except Exception:
        raise ApiError("AUTH_INVALID_CREDENTIALS", "Incorrect email or password.", 401)
    return {"access_token": result.session.access_token, "refresh_token": result.session.refresh_token}


@router.post("/logout")
async def logout(user=Depends(get_current_user)):
    public_client().auth.sign_out()
    return {"message": "Logged out."}


@router.get("/me")
async def me(user=Depends(get_current_user)):
    row = service_client().table("users").select("*").eq("id", user.id).single().execute()
    return row.data
