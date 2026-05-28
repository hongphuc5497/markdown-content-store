-- Migrate from single published_url column to multi-platform published_urls table
-- Run this in Supabase SQL Editor

-- 1. Create the new table
CREATE TABLE IF NOT EXISTS published_urls (
    id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    post_id      uuid NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
    platform     text NOT NULL CHECK (platform <> ''),
    url          text NOT NULL,
    published_at timestamptz DEFAULT now(),
    UNIQUE(post_id, platform)
);

CREATE INDEX IF NOT EXISTS idx_published_urls_platform ON published_urls(platform);
CREATE INDEX IF NOT EXISTS idx_published_urls_post ON published_urls(post_id);

-- 2. Migrate existing Substack URLs
INSERT INTO published_urls (post_id, platform, url)
SELECT id, 'substack', published_url
FROM posts
WHERE published_url IS NOT NULL
ON CONFLICT (post_id, platform) DO NOTHING;

-- 3. Drop the old column (only after verifying the migration)
ALTER TABLE posts DROP COLUMN IF EXISTS published_url;
