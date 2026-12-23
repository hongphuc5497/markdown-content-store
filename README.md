# Markdown Content Store

Cloud database for storing and managing markdown blog posts. Built on **Supabase** (PostgreSQL + auto REST API + Vercel integration).

## Setup

```bash
# 1. Clone and install
cd ~/repos/markdown-content-store
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -c constraints.txt

# 2. Create Supabase project at https://supabase.com → New Project

# 3. Copy `.env.example` → `.env` and fill in credentials
cp .env.example .env

# 4. Initialize database schema
python scripts/migrate_schema.py

# 5. Start using
python src/crud.py
```

## Project Structure

```
markdown-content-store/
├── src/
│   ├── db.py          # Supabase client singleton
│   ├── models.py       # Schema definition + migration runner
│   └── crud.py         # Create, read, update, delete, search
├── scripts/
│   ├── import_posts.py    # Import existing markdown files into Supabase
│   ├── migrate_schema.py  # SQL migration runner
│   ├── backup.py          # Export posts to local markdown files
│   ├── schema.sql         # Full schema, paste into the Supabase SQL Editor
│   └── migrate-to-published-urls.sql  # One-off: posts.published_url -> published_urls table
├── supabase/migrations/   # Supabase CLI migrations
├── docs/                  # Supported integrations
├── posts/              # Local markdown backup (gitignored)
├── .env.example
└── README.md
```

## Schema
```sql
posts (
  id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  title       text NOT NULL,
  slug        text UNIQUE,            -- auto-generated from title when empty
  markdown    text NOT NULL,
  hero_image  text,
  status      text NOT NULL DEFAULT 'draft'
              CHECK (status IN ('draft', 'published', 'archived')),
  tags        jsonb NOT NULL DEFAULT '[]',
  created_at  timestamptz NOT NULL DEFAULT now(),
  updated_at  timestamptz NOT NULL DEFAULT now()   -- maintained by trigger
)

published_urls (                      -- one row per post and platform
  id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  post_id      uuid NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
  platform     text NOT NULL CHECK (platform <> ''),
  url          text NOT NULL,
  published_at timestamptz DEFAULT now(),
  UNIQUE (post_id, platform)
)
```

The single `posts.published_url` column was replaced by `published_urls`;
existing data is moved by `scripts/migrate-to-published-urls.sql`.

## Quick Start (Python)

```python
from src.db import get_client
from src.crud import create_post, list_posts, get_post_by_slug, search_posts

supabase = get_client()

# Create
create_post("My Post", "# Hello World", status="draft")

# Read
posts = list_posts(status="published")

# Search
results = search_posts("AI tools")
```
