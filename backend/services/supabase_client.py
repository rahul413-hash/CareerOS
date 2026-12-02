import logging
import os

from dotenv import load_dotenv
from supabase import Client, create_client

load_dotenv()

logger = logging.getLogger("careeros.supabase")

SUPABASE_URL = os.getenv("SUPABASE_URL", "").strip()
SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY", "").strip()
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()

_supabase_client: Client | None = None
_supabase_admin_client: Client | None = None


def is_supabase_configured() -> bool:
    """Returns True if valid Supabase credentials have been configured."""
    return bool(
        SUPABASE_URL
        and SUPABASE_ANON_KEY
        and not SUPABASE_URL.startswith("https://your-project")
        and not SUPABASE_ANON_KEY.startswith("your-supabase")
    )


def get_supabase_client() -> Client | None:
    """Returns the standard Supabase client (using anon key for client-level queries)."""
    global _supabase_client
    if _supabase_client is not None:
        return _supabase_client

    if not is_supabase_configured():
        return None

    try:
        _supabase_client = create_client(SUPABASE_URL, SUPABASE_ANON_KEY)
        return _supabase_client
    except Exception as exc:
        logger.warning(f"Could not initialize Supabase client: {exc}")
        return None


def get_supabase_admin_client() -> Client | None:
    """Returns the admin Supabase client (using service role key for backend elevated operations)."""
    global _supabase_admin_client
    if _supabase_admin_client is not None:
        return _supabase_admin_client

    if not SUPABASE_URL or not SUPABASE_SERVICE_ROLE_KEY or SUPABASE_SERVICE_ROLE_KEY.startswith("your-"):
        return None

    try:
        _supabase_admin_client = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)
        return _supabase_admin_client
    except Exception as exc:
        logger.warning(f"Could not initialize Supabase admin client: {exc}")
        return None


def verify_supabase_user(bearer_token: str) -> dict | None:
    """
    Validates a Supabase JWT access token and returns user details if valid.
    """
    client = get_supabase_client()
    if not client or not bearer_token:
        return None

    clean_token = bearer_token.replace("Bearer ", "").strip()
    try:
        user_response = client.auth.get_user(clean_token)
        if user_response and user_response.user:
            return {
                "id": user_response.user.id,
                "email": user_response.user.email,
                "user_metadata": user_response.user.user_metadata or {}
            }
    except Exception as exc:
        logger.debug(f"Supabase token validation error: {exc}")

    return None

