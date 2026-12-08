import asyncio
import json
import time
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

import dependencies


def _generate_rsa_jwk(kid: str = "test-kid-1"):
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(private_key.public_key()))
    public_jwk["kid"] = kid
    public_jwk["use"] = "sig"
    public_jwk["alg"] = "RS256"
    return private_key, public_jwk


class TestAuthDependencies(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        dependencies.reset_jwks_cache()
        self.private_key, self.public_jwk = _generate_rsa_jwk("kid-1")
        self.supabase_url = "https://example.supabase.co"
        self.issuer = f"{self.supabase_url}/auth/v1"
        self.jwt_secret = "super-secret-symmetric-key-for-tests-123456"

    def _make_rs256_token(self, exp_offset: int = 300, sub: str | None = "user-123", kid: str = "kid-1") -> str:
        payload = {
            "aud": "authenticated",
            "iss": self.issuer,
            "exp": int(time.time()) + exp_offset,
            "email": "eng@hirenix.dev",
            "user_metadata": {"plan": "pro"},
        }
        if sub is not None:
            payload["sub"] = sub
        return jwt.encode(payload, self.private_key, algorithm="RS256", headers={"kid": kid})

    def _make_hs256_token(self, alg: str = "HS256", exp_offset: int = 300, sub: str | None = "user-123") -> str:
        payload = {
            "aud": "authenticated",
            "iss": self.issuer,
            "exp": int(time.time()) + exp_offset,
            "email": "eng@hirenix.dev",
            "user_metadata": {"plan": "free"},
        }
        if sub is not None:
            payload["sub"] = sub
        return jwt.encode(payload, self.jwt_secret, algorithm=alg)

    def _creds(self, token: str) -> HTTPAuthorizationCredentials:
        return HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)

    async def test_jwks_cache_hit_and_concurrent_refresh_stampede_protection(self):
        token = self._make_rs256_token()
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status.return_value = None
        mock_response.json.return_value = {"keys": [self.public_jwk]}

        async def delayed_get(*args, **kwargs):
            await asyncio.sleep(0.02)
            return mock_response

        mock_client = MagicMock()
        mock_client.is_closed = False
        mock_client.get = AsyncMock(side_effect=delayed_get)

        with patch.object(dependencies.settings, "supabase_url", self.supabase_url), \
             patch("dependencies.get_auth_http_client", return_value=mock_client):
            # Concurrent requests on cold cache should trigger only 1 JWKS fetch
            results = await asyncio.gather(
                *[dependencies.get_current_user(credentials=self._creds(token)) for _ in range(5)]
            )
            self.assertEqual(mock_client.get.await_count, 1)
            self.assertTrue(all(r["user_id"] == "user-123" and r["plan"] == "pro" for r in results))

            # Subsequent call within TTL should hit cache (still 1 fetch)
            res = await dependencies.get_current_user(credentials=self._creds(token))
            self.assertEqual(res["user_id"], "user-123")
            self.assertEqual(mock_client.get.await_count, 1)

    async def test_jwks_stale_cache_fallback_on_provider_timeout(self):
        token = self._make_rs256_token()
        # Seed cache as expired but within stale grace window
        now = time.time()
        dependencies._jwks_cache["keys"] = [self.public_jwk]
        dependencies._jwks_cache["expires_at"] = now - 10
        dependencies._jwks_cache["stale_until"] = now + 1800

        mock_client = MagicMock()
        mock_client.is_closed = False
        mock_client.get = AsyncMock(side_effect=httpx.ReadTimeout("timeout"))

        with patch.object(dependencies.settings, "supabase_url", self.supabase_url), \
             patch("dependencies.get_auth_http_client", return_value=mock_client):
            res = await dependencies.get_current_user(credentials=self._creds(token))
            self.assertEqual(res["user_id"], "user-123")
            self.assertEqual(mock_client.get.await_count, 1)

    async def test_jwks_provider_timeout_without_cache_returns_503(self):
        token = self._make_rs256_token()
        mock_client = MagicMock()
        mock_client.is_closed = False
        mock_client.get = AsyncMock(side_effect=httpx.ConnectTimeout("connect timeout"))

        with patch.object(dependencies.settings, "supabase_url", self.supabase_url), \
             patch("dependencies.get_auth_http_client", return_value=mock_client):
            with self.assertRaises(HTTPException) as ctx:
                await dependencies.get_current_user(credentials=self._creds(token))
            self.assertEqual(ctx.exception.status_code, 503)

    async def test_malformed_jwks_response_without_cache_returns_503(self):
        token = self._make_rs256_token()
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status.return_value = None
        mock_response.json.return_value = {"keys": []}

        mock_client = MagicMock()
        mock_client.is_closed = False
        mock_client.get = AsyncMock(return_value=mock_response)

        with patch.object(dependencies.settings, "supabase_url", self.supabase_url), \
             patch("dependencies.get_auth_http_client", return_value=mock_client):
            with self.assertRaises(HTTPException) as ctx:
                await dependencies.get_current_user(credentials=self._creds(token))
            self.assertEqual(ctx.exception.status_code, 503)

    async def test_missing_server_config_returns_500(self):
        token = self._make_hs256_token()
        with patch.object(dependencies.settings, "supabase_url", ""), \
             patch.object(dependencies.settings, "jwt_secret", ""):
            with self.assertRaises(HTTPException) as ctx:
                await dependencies.get_current_user(credentials=self._creds(token))
            self.assertEqual(ctx.exception.status_code, 500)

    async def test_unsupported_algorithm_and_invalid_tokens_return_401_without_fallback(self):
        mock_client = MagicMock()
        mock_client.is_closed = False
        mock_client.get = AsyncMock()

        # 1. Unsupported algorithm (HS512)
        bad_alg_token = self._make_hs256_token(alg="HS512")
        # 2. Expired HS256 token
        expired_token = self._make_hs256_token(exp_offset=-60)
        # 3. Invalid signature
        other_key, _ = _generate_rsa_jwk("kid-1")
        bad_sig_token = jwt.encode(
            {"aud": "authenticated", "iss": self.issuer, "exp": int(time.time()) + 300, "sub": "u1"},
            other_key,
            algorithm="RS256",
            headers={"kid": "kid-1"},
        )
        # 4. Missing sub claim
        missing_sub_token = self._make_hs256_token(sub=None)
        # 5. Malformed token
        malformed_token = "not.a.valid.jwt"

        with patch.object(dependencies.settings, "supabase_url", self.supabase_url), \
             patch.object(dependencies.settings, "jwt_secret", self.jwt_secret), \
             patch("dependencies.get_auth_http_client", return_value=mock_client):
            dependencies._jwks_cache["keys"] = [self.public_jwk]
            dependencies._jwks_cache["expires_at"] = time.time() + 300
            dependencies._jwks_cache["stale_until"] = time.time() + 3600

            for tok in [bad_alg_token, expired_token, bad_sig_token, missing_sub_token, malformed_token]:
                with self.assertRaises(HTTPException) as ctx:
                    await dependencies.get_current_user(credentials=self._creds(tok))
                self.assertEqual(ctx.exception.status_code, 401)

            # None of these should trigger network fallback to /auth/v1/user
            self.assertEqual(mock_client.get.await_count, 0)


if __name__ == "__main__":
    unittest.main()
