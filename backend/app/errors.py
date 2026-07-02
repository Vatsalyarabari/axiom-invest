"""Standardised error envelope + error code registry (spec section 5)."""
import uuid
from fastapi import Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import HTTPException as FastAPIHTTPException


class ApiError(Exception):
    """Raise this anywhere in route/service code for a standardised error response."""

    def __init__(self, code: str, message: str, status_code: int = 400, field: str | None = None):
        self.code = code
        self.message = message
        self.status_code = status_code
        self.field = field


# Error code registry (spec 5.2) — kept here as documentation + constants
AUTH_REQUIRED = "AUTH_REQUIRED"                 # 401
AUTH_FORBIDDEN = "AUTH_FORBIDDEN"               # 403
NOT_FOUND = "NOT_FOUND"                         # 404
HOLDING_NOT_FOUND = "HOLDING_NOT_FOUND"         # 404
TICKER_INVALID = "TICKER_INVALID"               # 422
PROFILE_INCOMPLETE = "PROFILE_INCOMPLETE"       # 422
RATE_LIMITED = "RATE_LIMITED"                   # 429
MARKET_DATA_UNAVAILABLE = "MARKET_DATA_UNAVAILABLE"  # 503
AI_GENERATION_FAILED = "AI_GENERATION_FAILED"   # 503


def _envelope(code: str, message: str, field: str | None = None) -> dict:
    body = {"error": {"code": code, "message": message, "request_id": str(uuid.uuid4())}}
    if field:
        body["error"]["field"] = field
    return body


async def api_error_handler(request: Request, exc: ApiError):
    return JSONResponse(status_code=exc.status_code, content=_envelope(exc.code, exc.message, exc.field))


async def http_exception_handler(request: Request, exc: FastAPIHTTPException):
    # Fallback for plain HTTPException (e.g. raised by auth dependency) so every
    # error response — not just ApiError ones — matches the standard envelope.
    code = {401: AUTH_REQUIRED, 403: AUTH_FORBIDDEN, 404: NOT_FOUND, 429: RATE_LIMITED}.get(
        exc.status_code, "ERROR"
    )
    return JSONResponse(status_code=exc.status_code, content=_envelope(code, str(exc.detail)))


async def unhandled_exception_handler(request: Request, exc: Exception):
    # Never leak raw stack traces to the client (spec 5.3).
    return JSONResponse(status_code=500, content=_envelope("INTERNAL_ERROR", "Something went wrong on our end. Try again in a moment."))
