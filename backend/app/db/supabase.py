import httpx
from supabase import create_client, Client
from supabase.client import ClientOptions
from app.core.config import get_settings
from typing import Optional


def _create_client(url: str, key: str) -> Client:
    """Create a client with bounded timeouts so stalled requests fail fast."""
    http_client = httpx.Client(
        timeout=httpx.Timeout(20.0, connect=10.0),
        limits=httpx.Limits(max_connections=20, max_keepalive_connections=10),
    )
    return create_client(url, key, options=ClientOptions(httpx_client=http_client))


class SupabaseClient:
    _instance: Optional[Client] = None
    _service_client: Optional[Client] = None

    @classmethod
    def get_client(cls, use_service_role: bool = False) -> Client:
        settings = get_settings()

        if use_service_role:
            if cls._service_client is None:
                cls._service_client = _create_client(
                    settings.SUPABASE_URL,
                    settings.SUPABASE_SERVICE_ROLE_KEY
                )
            return cls._service_client
        else:
            if cls._instance is None:
                cls._instance = _create_client(
                    settings.SUPABASE_URL,
                    settings.SUPABASE_ANON_KEY
                )
            return cls._instance

    @classmethod
    def reset(cls):
        cls._instance = None
        cls._service_client = None


# Convenience functions
def get_supabase() -> Client:
    return SupabaseClient.get_client(use_service_role=False)


def get_supabase_admin() -> Client:
    return SupabaseClient.get_client(use_service_role=True)