"""JWT verification and Supabase authentication helpers."""

import uuid
from functools import lru_cache
from typing import Any

import jwt
from fastapi import HTTPException, status
from jwt import PyJWKClient

from app.config import get_settings


@lru_cache(maxsize=4)
def _get_jwks_client(jwks_url: str) -> PyJWKClient:
    return PyJWKClient(jwks_url)


def decode_supabase_jwt(token: str) -> dict[str, Any]:
    """Verify and decode a Supabase-issued JWT.

    Supports HS256 (SUPABASE_JWT_SECRET) and asymmetric JWKS (ES256/RS256)
    from Supabase's `.well-known/jwks.json` endpoint.
    """
    settings = get_settings()
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired authentication token.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if not token:
        raise credentials_exception

    try:
        header = jwt.get_unverified_header(token)
        alg = header.get("alg", "HS256")
    except jwt.PyJWTError as exc:
        raise credentials_exception from exc

    options = {"verify_aud": False}

    try:
        if alg.startswith("HS"):
            if not settings.SUPABASE_JWT_SECRET:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Authentication secret is not configured on the server.",
                )
            payload = jwt.decode(
                token,
                settings.SUPABASE_JWT_SECRET,
                algorithms=[alg],
                options=options,
            )
        else:
            if not settings.SUPABASE_URL:
                raise credentials_exception
            jwks_url = f"{settings.SUPABASE_URL.rstrip('/')}/auth/v1/.well-known/jwks.json"
            signing_key = _get_jwks_client(jwks_url).get_signing_key_from_jwt(token)
            payload = jwt.decode(
                token,
                signing_key.key,
                algorithms=[alg],
                options=options,
            )
    except jwt.PyJWTError as exc:
        raise credentials_exception from exc

    sub = payload.get("sub")
    if not sub:
        raise credentials_exception
    try:
        uuid.UUID(str(sub))
    except ValueError as exc:
        raise credentials_exception from exc

    return payload
