"""CRUD operations for markdown posts stored in Supabase.

Uses normalized published_urls table for multi-platform URLs.
"""

from __future__ import annotations

import json
from typing import Any

from postgrest import APIResponse

from .db import get_client

# ── Allowed update fields (prevents field injection) ────────────────────

_ALLOWED_FIELDS = {
    "title", "markdown", "slug", "hero_image",
    "status", "tags",
}


# ═══════════════════════════════════════════════════════════════════════
# CREATE
# ═══════════════════════════════════════════════════════════════════════

def create_post(
    title: str,
    markdown: str,
    *,
    slug: str | None = None,
    hero_image: str | None = None,
    status: str = "draft",
    tags: list[str] | None = None,
    platform_urls: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Insert a new post. Optionally set platform URLs.

    platform_urls: {'substack': 'https://...', 'devto': 'https://...'}
    """
    supabase = get_client()
    data = {
        "title": title,
        "markdown": markdown,
        "status": status,
        "tags": json.dumps(tags or []),
    }
    if slug:
        data["slug"] = slug
    if hero_image:
        data["hero_image"] = hero_image

    result = supabase.table("posts").insert(data).execute()
    post = result.data[0]
    post_id = post["id"]

    # Insert platform URLs
    if platform_urls:
        for platform, url in platform_urls.items():
            _upsert_platform_url(post_id, platform, url)

    return _enrich_post(post)


# ═══════════════════════════════════════════════════════════════════════
# READ
# ═══════════════════════════════════════════════════════════════════════

def _enrich_post(post: dict[str, Any]) -> dict[str, Any]:
    """Attach platform_urls dict to a post dict."""
    urls = get_client().table("published_urls").select("*").eq("post_id", post["id"]).execute()
    post["platforms"] = {}
    for row in (urls.data or []):
        post["platforms"][row["platform"]] = {
            "url": row["url"],
            "published_at": row.get("published_at"),
        }
    return post


def get_post(post_id: str) -> dict[str, Any] | None:
    """Fetch a single post by UUID, with platform URLs."""
    result = get_client().table("posts").select("*").eq("id", post_id).execute()
    if not result.data:
        return None
    return _enrich_post(result.data[0])


def get_post_by_slug(slug: str) -> dict[str, Any] | None:
    """Fetch a single post by slug, with platform URLs."""
    result = get_client().table("posts").select("*").eq("slug", slug).execute()
    if not result.data:
        return None
    return _enrich_post(result.data[0])


def list_posts(
    *,
    status: str | None = None,
    platform: str | None = None,
    limit: int = 20,
    offset: int = 0,
    order: str = "created_at.desc",
) -> list[dict[str, Any]]:
    """List posts, optionally filtered by status and/or platform."""
    col, _, direction = order.partition(".")
    desc = direction == "desc"

    if platform:
        # JOIN to filter by platform
        result = (
            get_client()
            .table("posts")
            .select("*, published_urls!inner(*)")
            .eq("published_urls.platform", platform)
            .order(col, desc=desc)
            .limit(limit)
            .offset(offset)
            .execute()
        )
    else:
        query = get_client().table("posts").select("*").order(col, desc=desc).limit(limit).offset(offset)
        if status:
            query = query.eq("status", status)
        result = query.execute()

    posts = result.data or []
    return [_enrich_post(p) for p in posts]


def search_posts(query: str, limit: int = 10) -> list[dict[str, Any]]:
    """Full-text search across title and markdown content."""
    result = (
        get_client()
        .table("posts")
        .select("*")
        .text_search("title", query)
        .execute()
    )
    data = (result.data or [])[:limit]
    if len(data) < limit:
        result2 = (
            get_client()
            .table("posts")
            .select("*")
            .text_search("markdown", query)
            .execute()
        )
        seen = {r["id"] for r in data}
        for row in (result2.data or []):
            if row["id"] not in seen:
                data.append(row)

    return [_enrich_post(p) for p in data[:limit]]


# ═══════════════════════════════════════════════════════════════════════
# PLATFORM URLS (the important part)
# ═══════════════════════════════════════════════════════════════════════

def _upsert_platform_url(post_id: str, platform: str, url: str) -> None:
    """Insert or update a platform URL for a post."""
    supabase = get_client()
    existing = (
        supabase.table("published_urls")
        .select("id")
        .eq("post_id", post_id)
        .eq("platform", platform)
        .execute()
    )
    if existing.data:
        supabase.table("published_urls").update({"url": url, "published_at": "now()"}).eq(
            "id", existing.data[0]["id"]
        ).execute()
    else:
        supabase.table("published_urls").insert({
            "post_id": post_id,
            "platform": platform,
            "url": url,
        }).execute()


def add_platform_url(post_id: str, platform: str, url: str) -> None:
    """Set a platform URL for a post. Idempotent — safe for re-runs."""
    _upsert_platform_url(post_id, platform, url)


def get_platform_url(post_id: str, platform: str) -> str | None:
    """Get URL for a specific platform, or None."""
    result = (
        get_client()
        .table("published_urls")
        .select("url")
        .eq("post_id", post_id)
        .eq("platform", platform)
        .execute()
    )
    return result.data[0]["url"] if result.data else None


# ═══════════════════════════════════════════════════════════════════════
# UPDATE
# ═══════════════════════════════════════════════════════════════════════

def update_post(post_id: str, **fields) -> dict[str, Any] | None:
    """Update post fields. Whitelist-enforced — only safe fields pass through."""
    safe = {k: v for k, v in fields.items() if k in _ALLOWED_FIELDS}
    if "tags" in safe and isinstance(safe["tags"], list):
        safe["tags"] = json.dumps(safe["tags"])
    result = (
        get_client().table("posts").update(safe).eq("id", post_id).execute()
    )
    if not result.data:
        return None
    return _enrich_post(result.data[0])


def publish_to_platform(post_id: str, platform: str, url: str) -> dict[str, Any] | None:
    """Record a platform publish: set URL + update status to published."""
    _upsert_platform_url(post_id, platform, url)
    return update_post(post_id, status="published")


# ═══════════════════════════════════════════════════════════════════════
# DELETE
# ═══════════════════════════════════════════════════════════════════════

def delete_post(post_id: str) -> bool:
    """Delete a post by UUID. CASCADE removes its platform URLs too."""
    result = (
        get_client().table("posts").delete().eq("id", post_id).execute()
    )
    return len(result.data or []) > 0


# ═══════════════════════════════════════════════════════════════════════
# BULK / CONVENIENCE
# ═══════════════════════════════════════════════════════════════════════

def upsert_by_slug(
    title: str,
    markdown: str,
    slug: str,
    **kwargs,
) -> dict[str, Any]:
    """Insert or update a post by slug (idempotent for publish pipelines)."""
    existing = get_post_by_slug(slug)
    if existing:
        data = {"title": title, "markdown": markdown}
        for k, v in kwargs.items():
            if k in _ALLOWED_FIELDS:
                data[k] = v
        if "tags" in data and isinstance(data["tags"], list):
            data["tags"] = json.dumps(data["tags"])
        get_client().table("posts").update(data).eq("slug", slug).execute()
        post_id = existing["id"]
    else:
        result = get_client().table("posts").insert({
            "title": title, "markdown": markdown, "slug": slug,
            "status": kwargs.get("status", "draft"),
            "hero_image": kwargs.get("hero_image"),
            "tags": json.dumps(kwargs.get("tags", [])),
        }).execute()
        post_id = result.data[0]["id"]

    return _enrich_post({"id": post_id})


def export_all_markdown(output_dir: str = "posts") -> int:
    """Export all posts to local markdown files. Returns count."""
    from pathlib import Path

    dir_path = Path(output_dir)
    dir_path.mkdir(parents=True, exist_ok=True)

    posts = list_posts(limit=1000)
    for post in posts:
        slug = post["slug"] or post["id"]
        safe_slug = slug.replace("/", "-").replace("..", "")
        filepath = dir_path / f"{safe_slug}.md"

        frontmatter = f"---\ntitle: {post['title']}\nslug: {slug}\nstatus: {post['status']}\n---\n\n"
        filepath.write_text(frontmatter + post["markdown"])

    return len(posts)
