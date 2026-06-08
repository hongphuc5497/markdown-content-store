"""Supabase client singleton with dotenv support."""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

# ── Fix: resolve .venv site-packages BEFORE importing supabase ──
# The repo has a supabase/migrations/ directory (Supabase CLI layout) which
# shadows the pip package when the repo root is on sys.path. Prepend venv
# site-packages so the real supabase library is found first.
_venv_base = Path(__file__).resolve().parents[1] / ".venv"
if _venv_base.exists():
    for _sp in sorted(_venv_base.glob("lib/python*/site-packages"), reverse=True):
        _sp_str = str(_sp)
        if _sp_str not in sys.path:
            sys.path.insert(0, _sp_str)
        break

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
