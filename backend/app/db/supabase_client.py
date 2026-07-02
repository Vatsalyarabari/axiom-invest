"""Supabase client factories.

Two clients are used deliberately:
- `public_client()` uses the anon key. Safe defaults, respects RLS.
- `service_client()` uses the service_role key, which BYPASSES row-level
  security. Only ever use this inside backend background jobs (e.g. the
  Godfather Tracker ingest job) — never expose it in a request path that
  echoes data back to a possibly-different user. See spec 2.3.
"""
from functools import lru_cache
from supabase import create_client, Client
from app.config import settings


@lru_cache
def public_client() -> Client:
    return create_client(settings.SUPABASE_URL, settings.SUPABASE_ANON_KEY)


@lru_cache
def service_client() -> Client:
    return create_client(settings.SUPABASE_URL, settings.SUPABASE_SERVICE_ROLE_KEY)
