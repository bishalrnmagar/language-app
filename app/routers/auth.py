from fastapi import APIRouter, Depends, HTTPException, status

from app.config import get_settings
from app.dependencies import get_current_user, get_db
from app.schemas.auth import EmailAuth, OAuthRequest, ProfileUpdate
from supabase import Client

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/signup")
def sign_up(body: EmailAuth, db: Client = Depends(get_db)):
    try:
        res = db.auth.sign_up({"email": body.email, "password": body.password})
        return {"user": res.user, "session": res.session}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e


@router.post("/signin")
def sign_in(body: EmailAuth, db: Client = Depends(get_db)):
    try:
        res = db.auth.sign_in_with_password({"email": body.email, "password": body.password})
        return {"user": res.user, "session": res.session}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e)) from e


@router.post("/oauth")
def oauth_url(body: OAuthRequest, db: Client = Depends(get_db)):
    """Returns the OAuth URL for the client to redirect to."""
    settings = get_settings()
    res = db.auth.sign_in_with_oauth(
        {"provider": body.provider, "options": {"redirect_to": settings.oauth_redirect_url}}
    )
    return {"url": res.url}


@router.post("/signout")
def sign_out(db: Client = Depends(get_db), user: dict = Depends(get_current_user)):
    db.auth.sign_out()
    return {"message": "Signed out"}


@router.get("/me")
def me(user: dict = Depends(get_current_user)):
    return {"user": user}


@router.get("/profile")
def get_profile(
    db: Client = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    res = db.table("profiles").select("*").eq("id", user.id).single().execute()
    return res.data


@router.patch("/profile")
def update_profile(
    body: ProfileUpdate,
    db: Client = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    updates = body.model_dump(exclude_none=True)
    if not updates:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No fields to update")
    res = db.table("profiles").update(updates).eq("id", user.id).execute()
    return res.data
