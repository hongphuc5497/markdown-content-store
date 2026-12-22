# Markdown Content Store

Cloud database for storing and managing markdown blog posts. Built on **Supabase** (PostgreSQL + auto REST API + Vercel integration).

## Setup

```bash
# 1. Clone and install
cd ~/repos/markdown-content-store
python3.12 -m venv .venv && source .venv/bin/activate
pip install supabase python-dotenv

# 2. Create Supabase project at https://supabase.com → New Project

# 3. Copy `.env.example` → `.env` and fill in credentials
cp .env.example .env

# 4. Initialize database schema (run as a module from the repo root)
python -m src.models

# 5. Start using: src/crud.py is a library, import it (see Quick Start below)
```

## Project Structure

```
markdown-content-store/
├── src/
│   ├── db.py          # Supabase client singleton
│   ├── models.py       # Schema definition + migration runner
│   └── crud.py         # Create, read, update, delete, search
├── scripts/
│   ├── migrate.py      # Import existing posts from filesystem
│   └── backup.py       # Export posts to local markdown files
├── posts/              # Local markdown backup (gitignored)
├── .env.example
└── README.md
```

## Schema

```sql
posts (
  id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  title       text NOT NULL,
  slug        text UNIQUE,
  markdown    text NOT NULL,
  hero_image  text,
  status      text DEFAULT 'draft',
  published_url text,
  tags        jsonb DEFAULT '[]',
  created_at  timestamptz DEFAULT now(),
  updated_at  timestamptz DEFAULT now()
)
```

## Quick Start (Python)

```python
from src.db import get_client
from src.crud import create_post, list_posts, get_post_by_slug

supabase = get_client()

# Create
create_post("My Post", "# Hello World", status="draft")

# Read
posts = list_posts(status="published")

# Search
results = search_posts("AI tools")
```
