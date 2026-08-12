"""Minimal WordPress REST API client using Application Passwords.

Reads WP_URL / WP_USERNAME / WP_APP_PASSWORD from environment variables
(or a .env file next to this module) and exposes small functions for the
things the publish workflow needs: uploading media with alt text,
creating/updating posts, and writing Rank Math SEO meta fields.
"""

from __future__ import annotations

import mimetypes
import os
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

WP_URL = os.environ.get("WP_URL", "").rstrip("/")
WP_USERNAME = os.environ.get("WP_USERNAME", "")
WP_APP_PASSWORD = os.environ.get("WP_APP_PASSWORD", "")


class WPClientError(RuntimeError):
    pass


def _require_config() -> None:
    missing = [
        name
        for name, val in (
            ("WP_URL", WP_URL),
            ("WP_USERNAME", WP_USERNAME),
            ("WP_APP_PASSWORD", WP_APP_PASSWORD),
        )
        if not val
    ]
    if missing:
        raise WPClientError(
            f"Missing config: {', '.join(missing)}. "
            f"Copy .env.example to .env and fill in the values."
        )


def _auth() -> tuple[str, str]:
    _require_config()
    return (WP_USERNAME, WP_APP_PASSWORD)


def _api(path: str) -> str:
    return f"{WP_URL}/wp-json{path}"


def _check(resp: requests.Response) -> Any:
    if not resp.ok:
        raise WPClientError(f"WP API {resp.status_code} on {resp.url}: {resp.text[:500]}")
    return resp.json()


def upload_media(file_path: str, alt_text: str = "", title: str | None = None) -> dict:
    """Upload an image to the media library and set its alt text."""
    path = Path(file_path)
    if not path.exists():
        raise WPClientError(f"File not found: {file_path}")
    mime, _ = mimetypes.guess_type(path.name)
    mime = mime or "application/octet-stream"

    with path.open("rb") as fh:
        resp = requests.post(
            _api("/wp/v2/media"),
            auth=_auth(),
            headers={"Content-Disposition": f'attachment; filename="{path.name}"'},
            files={"file": (path.name, fh, mime)},
            timeout=60,
        )
    media = _check(resp)

    update_fields: dict[str, Any] = {}
    if alt_text:
        update_fields["alt_text"] = alt_text
    if title:
        update_fields["title"] = title
    if update_fields:
        resp = requests.post(
            _api(f"/wp/v2/media/{media['id']}"), auth=_auth(), json=update_fields, timeout=30
        )
        media = _check(resp)
    return media


def create_post(
    title: str,
    content: str,
    status: str = "draft",
    categories: list[int] | None = None,
    tags: list[int] | None = None,
    featured_media: int | None = None,
    slug: str | None = None,
    excerpt: str | None = None,
) -> dict:
    payload: dict[str, Any] = {"title": title, "content": content, "status": status}
    if categories:
        payload["categories"] = categories
    if tags:
        payload["tags"] = tags
    if featured_media:
        payload["featured_media"] = featured_media
    if slug:
        payload["slug"] = slug
    if excerpt:
        payload["excerpt"] = excerpt
    resp = requests.post(_api("/wp/v2/posts"), auth=_auth(), json=payload, timeout=30)
    return _check(resp)


def update_post(post_id: int, **fields: Any) -> dict:
    resp = requests.post(_api(f"/wp/v2/posts/{post_id}"), auth=_auth(), json=fields, timeout=30)
    return _check(resp)


def set_rank_math_meta(
    post_id: int,
    focus_keyword: str | None = None,
    seo_title: str | None = None,
    meta_description: str | None = None,
) -> dict:
    """Write Rank Math SEO meta via the post's `meta` field.

    Requires the `rank-math-rest-support.php` mu-plugin (see README) to be
    installed on the WordPress site — otherwise WordPress silently drops
    unregistered meta keys sent through the REST API.
    """
    meta: dict[str, str] = {}
    if focus_keyword:
        meta["rank_math_focus_keyword"] = focus_keyword
    if seo_title:
        meta["rank_math_title"] = seo_title
    if meta_description:
        meta["rank_math_description"] = meta_description
    if not meta:
        return {}
    return update_post(post_id, meta=meta)
