from pydantic import BaseModel, EmailStr


class EmailAuth(BaseModel):
    email: EmailStr
    password: str


class OAuthRequest(BaseModel):
    provider: str = "google"


class ProfileUpdate(BaseModel):
    display_name: str | None = None
    avatar_url: str | None = None
    preferred_level: str | None = None
