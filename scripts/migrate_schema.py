"""SQL migration runner using Supabase REST API.

Usage:
    python scripts/migrate_schema.py
"""

import sys
from pathlib import Path

# Allow running from project root
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.db import get_client

SCHEMA_SQL = """
-- Enable UUID generation
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

CREATE TABLE IF NOT EXISTS posts (
    id            uuid PRIMARY KEY DEFAULT uuid_generate_v4(),
    title         text NOT NULL,
    slug          text UNIQUE,
    markdown      text NOT NULL,
    hero_image    text,
    status        text NOT NULL DEFAULT 'draft'
                  CHECK (status IN ('draft', 'published', 'archived')),
    published_url text,
    tags          jsonb NOT NULL DEFAULT '[]'::jsonb,
    created_at    timestamptz NOT NULL DEFAULT now(),
    updated_at    timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_posts_fts
    ON posts USING gin(to_tsvector('english', coalesce(title, '') || ' ' || coalesce(markdown, '')));
"""


def migrate():
    supabase = get_client()
    print("Supabase uses PostgREST — direct SQL execution requires the Management API.")
    print("Copy the SQL below into your Supabase Dashboard → SQL Editor:\n")
    print(SCHEMA_SQL)


if __name__ == "__main__":
    migrate()
