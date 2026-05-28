"""src package marker."""

from .db import get_client
from .crud import (
    add_platform_url,
    create_post,
    delete_post,
    export_all_markdown,
    get_platform_url,
    get_post,
    get_post_by_slug,
    list_posts,
    publish_to_platform,
    search_posts,
    update_post,
    upsert_by_slug,
)

__all__ = [
    "get_client",
    "add_platform_url",
    "create_post",
    "get_post",
    "get_post_by_slug",
    "get_platform_url",
    "list_posts",
    "search_posts",
    "update_post",
    "publish_to_platform",
    "delete_post",
    "upsert_by_slug",
    "export_all_markdown",
]
