"""Import existing markdown posts into Supabase.

Usage:
    # From a directory of .md files
    python scripts/import_posts.py ~/Documents/my-posts/

    # From a single file
    python scripts/import_posts.py /tmp/ai-tools-radar-may28.md
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.crud import create_post, get_post_by_slug, update_post


def parse_frontmatter(content: str) -> dict:
    """Extract YAML-style frontmatter from markdown."""
    meta = {}
    if content.startswith("---"):
        parts = content.split("---", 2)
        if len(parts) >= 3:
            for line in parts[1].strip().split("\n"):
                if ":" in line:
                    key, val = line.split(":", 1)
                    meta[key.strip()] = val.strip()
            meta["markdown"] = parts[2].strip()
        else:
            meta["markdown"] = content
    else:
        meta["markdown"] = content
    return meta


def import_file(filepath: Path) -> str | None:
    """Import a single .md file. Returns slug or None."""
    content = filepath.read_text()
    meta = parse_frontmatter(content)

    title = meta.get("title", filepath.stem.replace("-", " ").title())
    markdown = meta.get("markdown", content)
    slug = meta.get("slug") or title.lower().replace(" ", "-")
    status = meta.get("status", "draft")

    existing = get_post_by_slug(slug)
    if existing:
        print(f"  ⏭️  Skipping (exists): {slug}")
        return None

    post = create_post(title, markdown, slug=slug, status=status)
    print(f"  ✅ Imported: {slug}")
    return slug


def main():
    if len(sys.argv) < 2:
        print("Usage: python scripts/import_posts.py <path-to-.md-file-or-directory>")
        sys.exit(1)

    target = Path(sys.argv[1]).expanduser().resolve()

    if target.is_file():
        import_file(target)
    elif target.is_dir():
        md_files = sorted(target.rglob("*.md"))
        print(f"Found {len(md_files)} markdown files in {target}\n")
        count = 0
        for f in md_files:
            if import_file(f):
                count += 1
        print(f"\n📦 Imported {count} new posts ({len(md_files) - count} skipped)")
    else:
        print(f"Path not found: {target}")
        sys.exit(1)


if __name__ == "__main__":
    main()
