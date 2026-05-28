-- Paste this into Supabase SQL Editor and Run
-- https://supabase.com/dashboard/project/fmunjzksmfvdygaybwuq/sql/new

CREATE TABLE IF NOT EXISTS posts (
    id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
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

CREATE INDEX IF NOT EXISTS idx_posts_status ON posts(status);
CREATE INDEX IF NOT EXISTS idx_posts_created ON posts(created_at DESC);
