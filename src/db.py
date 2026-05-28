"""Supabase client singleton with dotenv support."""

import os
from pathlib import Path

from dotenv import load_dotenv
from supabase import Client, create_client

_env_path = Path(__file__).resolve().parents[1] / ".env"
load_dotenv(_env_path)

_client: Client | None = None


def get_client() -> Client:
    """Return a singleton Supabase client, initializing on first call."""
    global _client
    if _client is None:
        url = os.environ.get("SUPABASE_URL")
        key = os.environ.get("SUPABASE_SERVICE_KEY")
        missing = []
        if not url:
            missing.append("SUPABASE_URL")
        if not key:
            missing.append("SUPABASE_SERVICE_KEY")
        if missing:
            raise RuntimeError(
                f"Missing environment variables: {', '.join(missing)}.\n"
                f"Copy .env.example → .env and fill in your Supabase credentials."
            )
        _client = create_client(url, key)
    return _client
