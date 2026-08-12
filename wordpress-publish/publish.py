#!/usr/bin/env python3
"""CLI for publishing/updating WordPress posts: content, Rank Math SEO meta,
and image alt text, all via the REST API + Application Passwords.

Examples:
  python3 publish.py media upload photo.jpg --alt "제품 사용 예시 사진" --title "대표이미지"

  python3 publish.py post create \\
      --title "글 제목" \\
      --content-file body.html \\
      --status draft \\
      --focus-keyword "핵심 키워드" \\
      --seo-title "SEO용 제목" \\
      --meta-description "검색결과에 노출될 설명" \\
      --categories 3,5 --tags 12 --featured-media 42

  python3 publish.py post update 123 --status publish
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import wp_client as wp


def _ids(value: str | None) -> list[int] | None:
    if not value:
        return None
    return [int(v) for v in value.split(",") if v.strip()]


def cmd_media_upload(args: argparse.Namespace) -> None:
    media = wp.upload_media(args.file, alt_text=args.alt or "", title=args.title)
    print(
        json.dumps(
            {
                "id": media["id"],
                "source_url": media["source_url"],
                "alt_text": media.get("alt_text", ""),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


def cmd_post_create(args: argparse.Namespace) -> None:
    content = Path(args.content_file).read_text(encoding="utf-8")
    post = wp.create_post(
        title=args.title,
        content=content,
        status=args.status,
        categories=_ids(args.categories),
        tags=_ids(args.tags),
        featured_media=args.featured_media,
        slug=args.slug,
        excerpt=args.excerpt,
    )
    if args.focus_keyword or args.seo_title or args.meta_description:
        wp.set_rank_math_meta(
            post["id"],
            focus_keyword=args.focus_keyword,
            seo_title=args.seo_title,
            meta_description=args.meta_description,
        )
    print(
        json.dumps(
            {
                "id": post["id"],
                "status": post["status"],
                "link": post["link"],
                "edit_link": f"{wp.WP_URL}/wp-admin/post.php?post={post['id']}&action=edit",
            },
            ensure_ascii=False,
            indent=2,
        )
    )


def cmd_post_update(args: argparse.Namespace) -> None:
    fields: dict = {}
    if args.title:
        fields["title"] = args.title
    if args.content_file:
        fields["content"] = Path(args.content_file).read_text(encoding="utf-8")
    if args.status:
        fields["status"] = args.status
    if args.categories:
        fields["categories"] = _ids(args.categories)
    if args.tags:
        fields["tags"] = _ids(args.tags)
    if args.featured_media:
        fields["featured_media"] = args.featured_media
    if args.slug:
        fields["slug"] = args.slug
    if args.excerpt:
        fields["excerpt"] = args.excerpt

    post = wp.update_post(args.post_id, **fields) if fields else {"id": args.post_id}

    if args.focus_keyword or args.seo_title or args.meta_description:
        wp.set_rank_math_meta(
            args.post_id,
            focus_keyword=args.focus_keyword,
            seo_title=args.seo_title,
            meta_description=args.meta_description,
        )

    print(
        json.dumps(
            {
                "id": post.get("id", args.post_id),
                "status": post.get("status"),
                "link": post.get("link"),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Publish/update WordPress content via REST API")
    sub = parser.add_subparsers(dest="command", required=True)

    media = sub.add_parser("media", help="Media operations")
    media_sub = media.add_subparsers(dest="media_command", required=True)
    m_upload = media_sub.add_parser("upload", help="Upload an image and set alt text")
    m_upload.add_argument("file")
    m_upload.add_argument("--alt", default="", help="Alt text for the image")
    m_upload.add_argument("--title", default=None, help="Media title")
    m_upload.set_defaults(func=cmd_media_upload)

    post = sub.add_parser("post", help="Post operations")
    post_sub = post.add_subparsers(dest="post_command", required=True)

    p_create = post_sub.add_parser("create", help="Create a new post")
    p_create.add_argument("--title", required=True)
    p_create.add_argument("--content-file", required=True, help="Path to an HTML content file")
    p_create.add_argument(
        "--status", default="draft", choices=["draft", "publish", "pending", "private"]
    )
    p_create.add_argument("--categories", default=None, help="Comma-separated category IDs")
    p_create.add_argument("--tags", default=None, help="Comma-separated tag IDs")
    p_create.add_argument("--featured-media", type=int, default=None)
    p_create.add_argument("--slug", default=None)
    p_create.add_argument("--excerpt", default=None)
    p_create.add_argument("--focus-keyword", default=None, help="Rank Math focus keyword")
    p_create.add_argument("--seo-title", default=None, help="Rank Math SEO title")
    p_create.add_argument("--meta-description", default=None, help="Rank Math meta description")
    p_create.set_defaults(func=cmd_post_create)

    p_update = post_sub.add_parser("update", help="Update an existing post")
    p_update.add_argument("post_id", type=int)
    p_update.add_argument("--title", default=None)
    p_update.add_argument("--content-file", default=None)
    p_update.add_argument(
        "--status", default=None, choices=["draft", "publish", "pending", "private"]
    )
    p_update.add_argument("--categories", default=None)
    p_update.add_argument("--tags", default=None)
    p_update.add_argument("--featured-media", type=int, default=None)
    p_update.add_argument("--slug", default=None)
    p_update.add_argument("--excerpt", default=None)
    p_update.add_argument("--focus-keyword", default=None)
    p_update.add_argument("--seo-title", default=None)
    p_update.add_argument("--meta-description", default=None)
    p_update.set_defaults(func=cmd_post_update)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    try:
        args.func(args)
    except wp.WPClientError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
