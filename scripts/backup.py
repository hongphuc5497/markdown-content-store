"""Export posts from Supabase to local markdown files.

Usage:
    python scripts/backup.py          # Export all to posts/
    python scripts/backup.py --all    # Export published + drafts
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.crud import export_all_markdown, list_posts


def main():
    all_posts = "--all" in sys.argv
    status = None if all_posts else "published"

    output_dir = Path(__file__).resolve().parents[1] / "posts"
    posts = list_posts(status=status, limit=1000)

    count = export_all_markdown(str(output_dir))
    print(f"📥 Exported {count} posts to {output_dir}/")


if __name__ == "__main__":
    main()
