-- Add devto_url column for storing Dev.to article links
ALTER TABLE posts ADD COLUMN IF NOT EXISTS devto_url text;
