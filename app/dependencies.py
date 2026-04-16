from fastapi import Depends, Header, HTTPException, status

from app.database import get_client
from supabase import Client


def get_db() -> Client:
    return get_client()


def get_current_user(
    authorization: str = Header(..., description="Bearer <access_token>"),
    db: Client = Depends(get_db),
) -> dict:
    """
    Validate the Supabase JWT from the Authorization header.
    Returns the authenticated user dict.
    """
    if not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header must be: Bearer <token>",
        )
    token = authorization.removeprefix("Bearer ")
    try:
        res = db.auth.get_user(token)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        ) from exc
    if not res or not res.user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )
    return res.user
