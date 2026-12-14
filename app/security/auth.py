import os
import secrets

from fastapi import Depends, HTTPException
from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials
)

bearer_scheme = HTTPBearer(
    auto_error=False,
    scheme_name="OwnerToken"
)


def require_owner(
    credentials: HTTPAuthorizationCredentials | None
        = Depends(bearer_scheme)
):
    expected_token = os.getenv("GITPILOT_OWNER_TOKEN")

    if not expected_token or len(expected_token) < 32:
        raise HTTPException(
            status_code=503,
            detail="Authentication is not configured"
        )

    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"}
        )

    valid = secrets.compare_digest(
        credentials.credentials.encode("utf-8"),
        expected_token.encode("utf-8")
    )

    if not valid:
        raise HTTPException(
            status_code=401,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"}
        )

    return {"role": "owner"}
