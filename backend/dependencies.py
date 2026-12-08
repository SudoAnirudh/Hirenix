import asyncio
import base64
import logging
import time
import uuid
from functools import lru_cache
from typing import Optional

import httpx
import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from supabase import Client, create_client

from config import settings

logger = logging.getLogger("hirenix.dependencies")

bearer_scheme = HTTPBearer(auto_error=False)
SUPPORTED_SYMMETRIC_ALGORITHMS = {"HS256"}
SUPPORTED_ASYMMETRIC_ALGORITHMS = {"ES256", "RS256"}
JWKS_CACHE_TTL_SECONDS = 300
JWKS_STALE_GRACE_SECONDS = 3600

_jwks_cache: dict[str, object] = {
    "keys": None,
    "expires_at": 0.0,
    "stale_until": 0.0,
}
_jwks_lock = asyncio.Lock()
_auth_http_client: Optional[httpx.AsyncClient] = None


class MalformedTokenError(Exception):
    """Raised when the bearer token is not a syntactically valid JWT."""


class UnsupportedTokenAlgorithmError(Exception):
    """Raised when the JWT header specifies an unsupported signing algorithm."""


class UnknownSigningKeyError(jwt.InvalidTokenError):
    """Raised when an asymmetric JWT references a kid not present in JWKS."""


class AuthProviderUnavailableError(Exception):
    """Raised when the upstream auth/JWKS provider is unreachable or unhealthy."""


class AuthConfigurationError(Exception):
    """Raised when required server-side auth configuration is missing or invalid."""


def get_auth_http_client() -> httpx.AsyncClient:
    """Return a shared, timeout-configured AsyncClient for auth/JWKS requests."""
    global _auth_http_client
    if _auth_http_client is None or _auth_http_client.is_closed:
        _auth_http_client = httpx.AsyncClient(
            timeout=httpx.Timeout(timeout=5.0, connect=2.0, read=4.0),
        )
    return _auth_http_client


async def close_auth_http_client() -> None:
    """Close the shared auth AsyncClient on application shutdown."""
    global _auth_http_client
    if _auth_http_client is not None and not _auth_http_client.is_closed:
        await _auth_http_client.aclose()
    _auth_http_client = None


def reset_jwks_cache() -> None:
    """Reset the in-memory JWKS cache (primarily for deterministic testing)."""
    _jwks_cache["keys"] = None
    _jwks_cache["expires_at"] = 0.0
    _jwks_cache["stale_until"] = 0.0


@lru_cache(maxsize=1)
def get_supabase() -> Client:
    """Return a cached Supabase client (anon key)."""
    return create_client(settings.supabase_url, settings.supabase_key)


@lru_cache(maxsize=1)
def get_supabase_admin() -> Client:
    """Return a cached Supabase client with service role (admin) access."""
    return create_client(settings.supabase_url, settings.supabase_service_key)


def _get_correlation_id(request: Optional[Request]) -> str:
    if request is not None:
        req_id = request.headers.get("X-Request-ID")
        if req_id:
            return req_id[:64]
    return uuid.uuid4().hex[:12]


async def _get_jwks(correlation_id: str) -> list[dict]:
    if not settings.supabase_url:
        raise AuthConfigurationError("SUPABASE_URL is not configured")

    now = time.time()
    cached_keys = _jwks_cache.get("keys")
    expires_at = _jwks_cache.get("expires_at", 0.0)
    if (
        isinstance(cached_keys, list)
        and cached_keys
        and isinstance(expires_at, (int, float))
        and now < expires_at
    ):
        return cached_keys

    async with _jwks_lock:
        now = time.time()
        cached_keys = _jwks_cache.get("keys")
        expires_at = _jwks_cache.get("expires_at", 0.0)
        stale_until = _jwks_cache.get("stale_until", 0.0)
        if (
            isinstance(cached_keys, list)
            and cached_keys
            and isinstance(expires_at, (int, float))
            and now < expires_at
        ):
            return cached_keys

        jwks_url = f"{settings.supabase_url.rstrip('/')}/auth/v1/.well-known/jwks.json"
        client = get_auth_http_client()
        try:
            response = await client.get(jwks_url)
            response.raise_for_status()
            payload = response.json()
            keys = payload.get("keys", []) if isinstance(payload, dict) else []
            if not isinstance(keys, list) or not keys:
                raise ValueError("JWKS response did not contain any signing keys")

            _jwks_cache["keys"] = keys
            _jwks_cache["expires_at"] = now + JWKS_CACHE_TTL_SECONDS
            _jwks_cache["stale_until"] = now + JWKS_CACHE_TTL_SECONDS + JWKS_STALE_GRACE_SECONDS
            return keys
        except (httpx.TimeoutException, httpx.HTTPError, ValueError, TypeError) as exc:
            if (
                isinstance(cached_keys, list)
                and cached_keys
                and isinstance(stale_until, (int, float))
                and now < stale_until
            ):
                logger.warning(
                    "JWKS refresh failed; serving stale cached keys",
                    extra={
                        "correlation_id": correlation_id,
                        "error_type": type(exc).__name__,
                    },
                )
                return cached_keys

            logger.error(
                "JWKS provider unavailable with no valid cached keys",
                extra={
                    "correlation_id": correlation_id,
                    "error_type": type(exc).__name__,
                },
            )
            raise AuthProviderUnavailableError("JWKS provider unavailable") from exc


async def _decode_token(token: str, correlation_id: str) -> dict:
    if not settings.supabase_url:
        raise AuthConfigurationError("SUPABASE_URL is not configured")

    try:
        header = jwt.get_unverified_header(token)
    except jwt.DecodeError as exc:
        raise MalformedTokenError("Malformed bearer token") from exc

    algorithm = header.get("alg")
    if not isinstance(algorithm, str) or not algorithm:
        raise MalformedTokenError("Token header missing alg")

    issuer = f"{settings.supabase_url.rstrip('/')}/auth/v1"

    if algorithm in SUPPORTED_SYMMETRIC_ALGORITHMS:
        if not settings.jwt_secret:
            raise AuthConfigurationError("JWT_SECRET is not configured")

        candidates: list[str | bytes] = [settings.jwt_secret]
        try:
            decoded = base64.b64decode(settings.jwt_secret)
            if decoded and decoded != settings.jwt_secret.encode("utf-8"):
                candidates.append(decoded)
        except Exception:
            pass

        last_exc: Optional[Exception] = None
        for key in candidates:
            try:
                return jwt.decode(
                    token,
                    key,
                    algorithms=[algorithm],
                    audience="authenticated",
                    issuer=issuer,
                    options={"verify_exp": True},
                )
            except jwt.InvalidSignatureError as exc:
                last_exc = exc
            except jwt.ExpiredSignatureError:
                raise

        if last_exc:
            raise last_exc
        raise jwt.InvalidTokenError("Could not verify token signature with available secrets")

    if algorithm not in SUPPORTED_ASYMMETRIC_ALGORITHMS:
        raise UnsupportedTokenAlgorithmError(f"Unsupported JWT algorithm: {algorithm}")

    key_id = header.get("kid")
    if not isinstance(key_id, str) or not key_id:
        raise MalformedTokenError("Token header missing kid")

    for jwk in await _get_jwks(correlation_id):
        if jwk.get("kid") == key_id:
            signing_key = jwt.PyJWK.from_dict(jwk).key
            return jwt.decode(
                token,
                signing_key,
                algorithms=[algorithm],
                audience="authenticated",
                issuer=issuer,
                options={"verify_exp": True},
            )

    raise UnknownSigningKeyError(f"No signing key found for kid={key_id}")


async def _verify_via_supabase_user_endpoint(token: str, correlation_id: str) -> dict:
    """Async fallback to Supabase /auth/v1/user when an asymmetric kid is rotated/unknown."""
    if not settings.supabase_url or not settings.supabase_key:
        raise AuthConfigurationError("Supabase auth endpoint configuration is missing")

    user_url = f"{settings.supabase_url.rstrip('/')}/auth/v1/user"
    client = get_auth_http_client()
    try:
        response = await client.get(
            user_url,
            headers={
                "apikey": settings.supabase_key,
                "Authorization": f"Bearer {token}",
            },
        )
    except (httpx.TimeoutException, httpx.HTTPError) as exc:
        logger.error(
            "Supabase user verification request failed",
            extra={"correlation_id": correlation_id, "error_type": type(exc).__name__},
        )
        raise AuthProviderUnavailableError("Authentication provider unavailable") from exc

    if response.status_code in (401, 403):
        raise jwt.InvalidTokenError("Upstream auth rejected bearer token")
    if response.status_code >= 500:
        raise AuthProviderUnavailableError("Authentication provider returned server error")
    if response.status_code != 200:
        raise jwt.InvalidTokenError("Unexpected auth verification status")

    data = response.json()
    user_id = data.get("id")
    if not user_id:
        raise jwt.InvalidTokenError("Upstream user response missing id")
    metadata = data.get("user_metadata") or {}
    return {
        "user_id": user_id,
        "email": data.get("email"),
        "plan": metadata.get("plan", "free"),
    }


async def get_current_user(
    request: Request = None,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> dict:
    """Validate the Supabase JWT using local symmetric keys or async cached JWKS."""
    correlation_id = _get_correlation_id(request)

    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated. Please log in.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials

    try:
        payload = await _decode_token(token, correlation_id)
        user_id = payload.get("sub")
        if not user_id:
            raise MalformedTokenError("Token missing 'sub' claim")

        metadata = payload.get("user_metadata") or {}
        return {
            "user_id": user_id,
            "email": payload.get("email"),
            "plan": metadata.get("plan", "free"),
        }
    except AuthConfigurationError as exc:
        logger.error(
            "Authentication configuration error",
            extra={"correlation_id": correlation_id, "error_type": type(exc).__name__},
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Authentication service is misconfigured.",
        )
    except AuthProviderUnavailableError as exc:
        logger.error(
            "Authentication provider unavailable",
            extra={"correlation_id": correlation_id, "error_type": type(exc).__name__},
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication provider is temporarily unavailable. Please try again.",
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired. Please log in again.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except (
        MalformedTokenError,
        UnsupportedTokenAlgorithmError,
        jwt.InvalidSignatureError,
        jwt.InvalidAudienceError,
        jwt.InvalidIssuerError,
    ) as exc:
        logger.warning(
            "Rejected invalid authentication token",
            extra={"correlation_id": correlation_id, "error_type": type(exc).__name__},
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except UnknownSigningKeyError:
        try:
            return await _verify_via_supabase_user_endpoint(token, correlation_id)
        except AuthConfigurationError:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Authentication service is misconfigured.",
            )
        except AuthProviderUnavailableError:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Authentication provider is temporarily unavailable. Please try again.",
            )
        except jwt.InvalidTokenError as exc:
            logger.warning(
                "Unknown signing key rejected by upstream auth",
                extra={"correlation_id": correlation_id, "error_type": type(exc).__name__},
            )
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not validate credentials. Please log in again.",
                headers={"WWW-Authenticate": "Bearer"},
            )
    except jwt.InvalidTokenError as exc:
        logger.warning(
            "Token validation failed",
            extra={"correlation_id": correlation_id, "error_type": type(exc).__name__},
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials. Please log in again.",
            headers={"WWW-Authenticate": "Bearer"},
        )


def require_plan(*allowed_plans: str):
    """Factory that returns a dependency enforcing a minimum subscription plan."""

    async def _check_plan(user: dict = Depends(get_current_user)) -> dict:
        if user.get("plan", "free") not in allowed_plans:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have access to this feature. Please upgrade your plan.",
            )
        return user

    return _check_plan
