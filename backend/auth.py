
from uuid import UUID

import httpx

from fastapi import Depends, HTTPException
from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials
)

from backend.supabase_client import (
    SUPABASE_URL,
    SUPABASE_PUBLIC_KEY
)


bearer_scheme = HTTPBearer(auto_error=False)


def validate_token(token: str) -> UUID:

    token = token.strip()

    if len(token.split(".")) != 3:
        raise HTTPException(
            status_code=401,
            detail="Invalid JWT format"
        )

    try:
        response = httpx.get(
            f"{SUPABASE_URL.rstrip('/')}/auth/v1/user",
            headers={
                "apikey": SUPABASE_PUBLIC_KEY,
                "Authorization": f"Bearer {token}"
            },
            timeout=10.0
        )

    except httpx.RequestError:
        raise HTTPException(
            status_code=503,
            detail="Authentication service unavailable"
        )

    if response.status_code != 200:
        print("Supabase auth status:", response.status_code)

        raise HTTPException(
            status_code=401,
            detail="Invalid or expired access token"
        )

    user = response.json()

    return UUID(user["id"])


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(
        bearer_scheme
    )
) -> UUID:

    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Authentication required"
        )

    return validate_token(credentials.credentials)
