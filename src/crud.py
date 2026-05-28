"""CRUD operations for markdown posts stored in Supabase."""

from __future__ import annotations

import json
from typing import Any

from postgrest import APIResponse

from .db import get_client

# ── Create ──────────────────────────────────────────────────────────────


def create_post(
    title: str,
    markdown: str,
    *,
    slug: str | None = None,
    hero_image: str | None = None,
    status: str = "draft",
    published_url: str | None = None,
    tags: list[str] | None = None,
) -> dict[str, Any]:
    """Insert a new post. Slug auto-generated if not provided."""
    supabase = get_client()
    data = {
        "title": title,
        "markdown": markdown,
        "status": status,
        "tags": json.dumps(tags or []),  # jsonb requires string
    }
    if slug:
        data["slug"] = slug
    if hero_image:
        data["hero_image"] = hero_image
    if published_url:
        data["published_url"] = published_url

    result = supabase.table("posts").insert(data).execute()
    return result.data[0]


# ── Read ────────────────────────────────────────────────────────────────


def get_post(post_id: str) -> dict[str, Any] | None:
    """Fetch a single post by UUID."""
    result: APIResponse = get_client().table("posts").select("*").eq("id", post_id).execute()
    return result.data[0] if result.data else None


def get_post_by_slug(slug: str) -> dict[str, Any] | None:
    """Fetch a single post by slug."""
    result: APIResponse = get_client().table("posts").select("*").eq("slug", slug).execute()
    return result.data[0] if result.data else None


def list_posts(
    *,
    status: str | None = None,
    limit: int = 20,
    offset: int = 0,
    order: str = "created_at.desc",
) -> list[dict[str, Any]]:
    """List posts, optionally filtered by status."""
    col, _, direction = order.partition(".")
    desc = direction == "desc"
    query = get_client().table("posts").select("*").order(col, desc=desc).limit(limit).offset(offset)
    if status:
        query = query.eq("status", status)
    result: APIResponse = query.execute()
    return result.data or []


def search_posts(query: str, limit: int = 10) -> list[dict[str, Any]]:
    """Full-text search across title and markdown content."""
    result: APIResponse = (
        get_client()
        .table("posts")
        .select("*")
        .text_search("title", query)
        .execute()
    )
    data = (result.data or [])[:limit]
    # Also try markdown match if title search returns few results
    if len(result.data or []) < limit:
        result2: APIResponse = (
            get_client()
            .table("posts")
            .select("*")
            .text_search("markdown", query)
            .execute()
        )
        seen = {r["id"] for r in (result.data or [])}
        for row in (result2.data or []):
            if row["id"] not in seen:
                data.append(row)

    return data[:limit]


# ── Update ──────────────────────────────────────────────────────────────

_ALLOWED_FIELDS = {
    "title", "markdown", "slug", "hero_image",
    "status", "published_url", "tags",
}


def update_post(post_id: str, **fields) -> dict[str, Any] | None:
    """Update post fields. Handles tags auto-serialization.
    
    Only safe fields are passed through — id, created_at, and
    other system columns cannot be modified via this function.
    """
    safe = {k: v for k, v in fields.items() if k in _ALLOWED_FIELDS}
    if "tags" in safe and isinstance(safe["tags"], list):
        safe["tags"] = json.dumps(safe["tags"])
    result: APIResponse = (
        get_client().table("posts").update(safe).eq("id", post_id).execute()
    )
    return result.data[0] if result.data else None


def publish_post(post_id: str, url: str) -> dict[str, Any] | None:
    """Mark a post as published and set the live URL."""
    return update_post(post_id, status="published", published_url=url)


# ── Delete ──────────────────────────────────────────────────────────────


def delete_post(post_id: str) -> bool:
    """Delete a post by UUID. Returns True if deleted."""
    result: APIResponse = (
        get_client().table("posts").delete().eq("id", post_id).execute()
    )
    return len(result.data or []) > 0


# ── Bulk / Convenience ──────────────────────────────────────────────────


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
        result: APIResponse = (
            get_client().table("posts").update(data).eq("slug", slug).execute()
        )
        return result.data[0] if result.data else {}
    return create_post(title, markdown, slug=slug, **kwargs)


def export_all_markdown(output_dir: str = "posts") -> int:
    """Export all posts to local markdown files. Returns count."""
    from pathlib import Path

    dir_path = Path(output_dir)
    dir_path.mkdir(parents=True, exist_ok=True)

    posts = list_posts(limit=1000)
    for post in posts:
        slug = post["slug"] or post["id"]
        # Sanitize: prevent path traversal
        safe_slug = slug.replace("/", "-").replace("..", "")
        filepath = dir_path / f"{safe_slug}.md"

        # Prepend frontmatter
        frontmatter = f"---\ntitle: {post['title']}\nslug: {slug}\nstatus: {post['status']}\n---\n\n"
        filepath.write_text(frontmatter + post["markdown"])

    return len(posts)
