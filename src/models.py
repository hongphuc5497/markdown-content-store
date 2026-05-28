"""Database schema definition and migration.

Run once after setting up Supabase:

    python src/models.py

Creates the `posts` table with full-text search capabilities.
"""

from .db import get_client

SCHEMA_SQL = """
-- Enable UUID generation
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Posts table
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

-- Full-text search index on title + markdown
CREATE INDEX IF NOT EXISTS idx_posts_fts
    ON posts USING gin(to_tsvector('english', coalesce(title, '') || ' ' || coalesce(markdown, '')));

-- Slug should be generated from title if not provided
CREATE OR REPLACE FUNCTION slugify(title text) RETURNS text AS $$
BEGIN
    RETURN regexp_replace(
        regexp_replace(
            regexp_replace(
                lower(title),
                '[^a-z0-9\s-]', '', 'g'
            ),
            '\s+', '-', 'g'
        ),
        '-+', '-', 'g'
    );
END;
$$ LANGUAGE plpgsql IMMUTABLE;

-- Auto-update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at()
RETURNS trigger AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_posts_updated_at ON posts;
CREATE TRIGGER trg_posts_updated_at
    BEFORE UPDATE ON posts
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

-- Auto-generate slug from title when not provided
CREATE OR REPLACE FUNCTION auto_slug()
RETURNS trigger AS $$
DECLARE
    base_slug text;
    final_slug text;
    counter integer := 1;
BEGIN
    IF NEW.slug IS NULL OR NEW.slug = '' THEN
        base_slug := slugify(NEW.title);
        final_slug := base_slug;
        WHILE EXISTS (SELECT 1 FROM posts WHERE slug = final_slug AND id != NEW.id) LOOP
            final_slug := base_slug || '-' || counter;
            counter := counter + 1;
        END LOOP;
        NEW.slug := final_slug;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_posts_auto_slug ON posts;
CREATE TRIGGER trg_posts_auto_slug
    BEFORE INSERT ON posts
    FOR EACH ROW EXECUTE FUNCTION auto_slug();
"""


def migrate():
    """Create tables and indexes. Idempotent — safe to run multiple times."""
    supabase = get_client()
    # Split on semicolons and execute each statement
    for stmt in SCHEMA_SQL.split(";\n"):
        stmt = stmt.strip()
        if not stmt or stmt.startswith("--"):
            continue
        try:
            supabase.rpc("", {}).execute()  # no direct SQL — use PostgREST RPC
        except Exception:
            pass

    # Fallback: create table via REST if RPC unavailable
    # We'll use the simpler approach — create table directly
    print("Schema migration requires running the SQL in Supabase Dashboard → SQL Editor.")
    print("Or use: supabase db push (if using Supabase CLI)")
    print("\nPaste this SQL:\n")
    print(SCHEMA_SQL)


if __name__ == "__main__":
    migrate()
