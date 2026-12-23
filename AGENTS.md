# AGENTS.md

## 1. ROLE
Maintain a small Python library that stores markdown blog posts in Supabase (Postgres).
Make minimal, behavior-preserving changes. Work on a branch and open a PR; never commit to main.

## 2. CONTEXT
- `src/db.py`: Supabase client singleton (`get_client()`), loads `.env` from the repo root.
- `src/models.py`: schema SQL plus `migrate()`. `src/crud.py`: post CRUD, search, platform URLs, export.
- `scripts/backup.py`, `import_posts.py`, `migrate_schema.py`: filesystem import/export and schema helpers.
  `scripts/*.sql` and `supabase/migrations/` hold SQL.
- `posts/`: local markdown backup (`posts/*.md` gitignored). No tests exist.
- Env var names (set in `.env`, template in `.env.example`): `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`.
  The service key is a full-access credential.

## 3. RULES
1. Never commit `.env` or print/copy any key value. Report secrets by file:line only.
2. Do not hand-edit vendored Agent Ops files: `scripts/ao`, `scripts/agent-ops-tool.py` (v0.6.0),
   `scripts/agent-ops-check.sh`, `scripts/init-repo.sh`, `scripts/install-integration.sh`,
   `.github/workflows/agent-ops-check.yml`, `notify-failure.yml`, `stale-task-monitor.yml`,
   `docs/supported-integrations.md`. Update them by re-running agent-ops, not by patching.
3. `.ai/` is the agent-ops runtime dir and is gitignored. Do not commit it.
4. Never run scripts against a real Supabase project unless asked; they write data.
5. Keep CLAUDE.md and AGENTS.md consistent: change shared sections in both.

## 4. TECH
- Python >= 3.12 (README says 3.11, unverified against code). Deps: `supabase`, `python-dotenv` (`requirements.txt`, unpinned).
- Backend: Supabase Postgres via the supabase-py client.

## 5. FORMAT
- Conventional commits (`feat:`, `fix:`, `docs:`, `chore:`). One theme per PR.
- Type hints and short docstrings, matching `src/crud.py`.

## 6. PITFALLS
- Namespace shadowing: the repo has a `supabase/` directory (Supabase CLI layout). With the repo root
  on `sys.path` it shadows the pip package `supabase`. `src/db.py:6-17` works around it by prepending
  `.venv` site-packages before `import supabase`. Keep that block above the import; do not rename or
  add `__init__.py` to `supabase/` without testing.
- `src/models.py` uses a relative import, so `python src/models.py` (as the README says) fails.
  Use `python -m src.models`.
- Importing `src.db` does not need credentials; `get_client()` raises if the env vars are missing.

## 7. EXAMPLES
Import smoke test (no network, no credentials needed):
```bash
python3.12 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
python -c "import src.db, src.crud, src.models"
python -m compileall -q src scripts
```
Good PR: "docs: fix README setup command (python -m src.models)" touching only README.md.

## Other agents (Codex, Cursor, Copilot)
This file is the source of truth for non-Claude tools; CLAUDE.md mirrors it. Same rules apply.
