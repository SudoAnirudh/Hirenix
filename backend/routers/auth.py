import asyncio
import logging
import uuid
import httpx
from fastapi import APIRouter, Depends, HTTPException, Request, status
from supabase import create_client

from config import settings
from dependencies import get_current_user
from models.user import LoginRequest, RegisterRequest, TokenResponse

logger = logging.getLogger("hirenix.auth")
router = APIRouter()


def _correlation_id(request: Request) -> str:
    return request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]


def _classify_supabase_auth_error(exc: Exception, correlation_id: str, action: str) -> HTTPException:
    """Map Supabase auth exceptions to consistent, safe HTTP responses."""
    if isinstance(exc, (httpx.TimeoutException, httpx.HTTPError, OSError)):
        logger.error(
            "Auth provider network error during %s",
            action,
            extra={"correlation_id": correlation_id, "error_type": type(exc).__name__},
        )
        return HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service is temporarily unavailable. Please try again.",
        )

    status_code = getattr(exc, "status", None)
    if isinstance(status_code, int) and status_code >= 500:
        logger.error(
            "Auth provider 5xx during %s",
            action,
            extra={"correlation_id": correlation_id, "status_code": status_code},
        )
        return HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service is temporarily unavailable. Please try again.",
        )

    logger.warning(
        "Auth client error during %s",
        action,
        extra={"correlation_id": correlation_id, "error_type": type(exc).__name__},
    )
    if action == "login":
        return HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Login failed. Please check your credentials.",
        )
    return HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Registration failed.",
    )


@router.post("/register", response_model=dict)
async def register(payload: RegisterRequest, request: Request):
    """Register a new user via Supabase Auth."""
    correlation_id = _correlation_id(request)
    if not settings.supabase_url or not settings.supabase_key:
        logger.error("Supabase auth config missing", extra={"correlation_id": correlation_id})
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Authentication service is misconfigured.",
        )

    client = create_client(settings.supabase_url, settings.supabase_key)
    try:
        result = await asyncio.to_thread(
            client.auth.sign_up,
            {
                "email": payload.email,
                "password": payload.password,
                "options": {
                    "data": {
                        "full_name": payload.full_name or "",
                        "plan": "free",
                    }
                },
            },
        )
        if result.user is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Registration failed.")
        return {
            "message": "Registration successful. Please verify your email.",
            "user_id": result.user.id,
        }
    except HTTPException:
        raise
    except Exception as exc:
        raise _classify_supabase_auth_error(exc, correlation_id, "register") from exc


@router.get("/me")
async def get_me(user: dict = Depends(get_current_user)):
    """Return the current authenticated user's profile information."""
    return user


@router.post("/login", response_model=TokenResponse)
async def login(payload: LoginRequest, request: Request):
    """Authenticate user and return JWT."""
    correlation_id = _correlation_id(request)
    if not settings.supabase_url or not settings.supabase_key:
        logger.error("Supabase auth config missing", extra={"correlation_id": correlation_id})
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Authentication service is misconfigured.",
        )

    client = create_client(settings.supabase_url, settings.supabase_key)
    try:
        result = await asyncio.to_thread(
            client.auth.sign_in_with_password,
            {
                "email": payload.email,
                "password": payload.password,
            },
        )
        if result.session is None or result.user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid credentials.",
            )
        plan = (result.user.user_metadata or {}).get("plan", "free")
        return TokenResponse(
            access_token=result.session.access_token,
            user_id=result.user.id,
            email=result.user.email,
            plan=plan,
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise _classify_supabase_auth_error(exc, correlation_id, "login") from exc
