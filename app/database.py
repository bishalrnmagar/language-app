from app.config import get_settings
from supabase import Client, create_client


def get_client() -> Client:
    """Create and return a Supabase client."""
    settings = get_settings()
    return create_client(settings.supabase_url, settings.supabase_key)
