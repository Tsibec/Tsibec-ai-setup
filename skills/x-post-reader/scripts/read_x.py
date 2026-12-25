#!/usr/bin/env python3
"""Read public X (Twitter) posts, note tweets, articles, quotes, parent threads,
and optionally download attached photos/videos/GIFs via api.fxtwitter.com
(with api.vxtwitter.com fallback), using only Python stdlib.

Usage:
  python3 read_x.py <user>/<post_id>
  python3 read_x.py <user>/<post_id> --media
  python3 read_x.py <post_id> --json
"""

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from urllib.parse import urlparse

# x_thread.py sits next to this file. -I leaves the script folder off sys.path.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from x_thread import fx_article_text

USER_AGENT = (
    "Mozilla/5.0 (compatible; Google-Agent; "
    "+https://developers.google.com/crawling/docs/crawlers-fetchers/google-agent)"
)
MAX_PARENTS = 30
MEDIA_MAX_FILES = 12
MEDIA_MAX_BYTES = 50 * 1024 * 1024  # 50 MB per file cap


def parse_target(raw: str):
    s = raw.strip()
    m = re.search(r"/([^/]+)/status(?:es)?/(\d+)", s)
    if m:
        return m.group(1), m.group(2)
    m = re.fullmatch(r"@?([A-Za-z0-9_]{1,30})/(\d{5,25})", s)
    if m:
        return m.group(1), m.group(2)
    m = re.fullmatch(r"(\d{5,25})", s)
    if m:
        return "i", m.group(1)
    return None


def fetch_json(url: str, timeout: int = 15):
    req = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", "replace"))


def fetch_fx(user: str, post_id: str):
    url = f"https://api.fxtwitter.com/{user}/status/{post_id}"
    data = fetch_json(url)
    tweet = data.get("tweet")
    if not isinstance(tweet, dict):
        raise ValueError("missing tweet payload from fxtwitter")
    return tweet


def fetch_vx(user: str, post_id: str):
    url = f"https://api.vxtwitter.com/{user}/status/{post_id}"
    data = fetch_json(url)
    if not isinstance(data, dict) or not data.get("tweetID"):
        raise ValueError("missing tweet payload from vxtwitter")
    return {
        "id": str(data.get("tweetID")),
        "url": data.get("tweetURL") or "",
        "text": data.get("text") or "",
        "created_at": data.get("date") or "",
        "author": {
            "name": data.get("user_name") or "",
            "screen_name": data.get("user_screen_name") or user,
        },
        "likes": data.get("likes"),
        "retweets": data.get("retweets"),
        "replies": data.get("replies"),
        "replying_to": data.get("replyingTo"),
        "replying_to_status": data.get("replyingToID"),
        "media": {
            "all": [
                {
                    "type": m.get("type", "media"),
                    "url": m.get("url", ""),
                    "thumbnail_url": m.get("thumbnail_url") or "",
                }
                for m in (data.get("media_extended") or [])
                if isinstance(m, dict) and m.get("url")
            ]
        },
        "quote": None,
        "article": None,
    }


def fetch_post(user: str, post_id: str):
    try:
        return fetch_fx(user, post_id), "fxtwitter"
    except Exception as fx_err:
        try:
            return fetch_vx(user, post_id), "vxtwitter"
        except Exception as vx_err:
            raise RuntimeError(f"fxtwitter failed ({fx_err}); vxtwitter failed ({vx_err})")


def _guess_ext(url: str, mtype: str, content_type: str = "") -> str:
    ext = os.path.splitext(urlparse(url).path)[1].lower()
    if ext in (".jpg", ".jpeg", ".png", ".webp", ".gif", ".mp4", ".webm"):
        return ext
    ct = (content_type or "").lower()
    if "mp4" in ct or mtype in ("video", "gif"):
        return ".mp4"
    if "png" in ct:
        return ".png"
    if "webp" in ct:
        return ".webp"
    return ".jpg"


def _download_file(url: str, dest_no_ext: str, mtype: str, timeout: int = 30):
    req = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "*/*"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        cl = resp.headers.get("Content-Length")
        if cl and cl.isdigit() and int(cl) > MEDIA_MAX_BYTES:
            return None, f"skipped (size {int(cl) // (1024 * 1024)}MB exceeds 50MB limit)"
        ext = _guess_ext(url, mtype, resp.headers.get("Content-Type", ""))
        dest = dest_no_ext + ext
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        total = 0
        chunks = []
        while True:
            chunk = resp.read(65536)
            if not chunk:
                break
            total += len(chunk)
            if total > MEDIA_MAX_BYTES:
                return None, "skipped (exceeded 50MB limit during download)"
            chunks.append(chunk)
        with open(dest, "wb") as fh:
            for c in chunks:
                fh.write(c)
        return dest, None


def download_media_for_posts(posts: list, media_root: str) -> list:
    notes = []
    downloaded = 0

    def process_item(t: dict):
        nonlocal downloaded
        if not isinstance(t, dict):
            return
        post_id = str(t.get("id") or "unknown")
        media_list = (t.get("media") or {}).get("all") or []
        for idx, m in enumerate(media_list, 1):
            if not isinstance(m, dict) or not m.get("url"):
                continue
            if downloaded >= MEDIA_MAX_FILES:
                notes.append(f"media cap reached ({MEDIA_MAX_FILES} files); remaining media not downloaded")
                return
            mtype = (m.get("type") or "media").lower()
            url = m["url"]
            base = os.path.join(media_root, post_id, f"{idx}-{mtype}")
            try:
                path, reason = _download_file(url, base, mtype)
            except Exception as e:
                path, reason = None, f"download failed ({e})"
            if path:
                m["local_path"] = path
                downloaded += 1
            else:
                m["download_note"] = reason
                thumb = m.get("thumbnail_url")
                if thumb and downloaded < MEDIA_MAX_FILES:
                    try:
                        tpath, _ = _download_file(thumb, base + "-thumb", "photo")
                        if tpath:
                            m["thumbnail_local_path"] = tpath
                            downloaded += 1
                    except Exception:
                        pass

    for p in posts:
        process_item(p)
        if isinstance(p.get("quote"), dict):
            process_item(p["quote"])
    return notes


def _format_media_lines(t: dict, indent: str = "") -> list:
    lines = []
    media = (t.get("media") or {}).get("all") or []
    for m in media:
        if not isinstance(m, dict) or not m.get("url"):
            continue
        mtype = m.get("type", "file")
        if m.get("local_path"):
            lines.append(f"{indent}[media:{mtype}] saved -> {m['local_path']} ({m['url']})")
        elif m.get("download_note"):
            lines.append(f"{indent}[media:{mtype}] {m['download_note']} ({m['url']})")
            if m.get("thumbnail_local_path"):
                lines.append(f"{indent}[media:thumbnail] saved -> {m['thumbnail_local_path']}")
        else:
            lines.append(f"{indent}[media:{mtype}] {m['url']}")
    return lines


def format_post(t: dict, label: str = "") -> str:
    author = t.get("author") or {}
    name = author.get("name") or ""
    handle = author.get("screen_name") or "?"
    created = t.get("created_at") or "?"
    stats = []
    for k, tag in [("likes", "likes"), ("retweets", "RT"), ("replies", "replies"), ("views", "views")]:
        if isinstance(t.get(k), int):
            stats.append(f"{tag} {t[k]}")
    stat_str = f" | {', '.join(stats)}" if stats else ""
    header = f"{label}{name} (@{handle}) · {t.get('id')} · {created}{stat_str}"
    lines = [header]

    article = t.get("article")
    if isinstance(article, dict) and article:
        lines.append(fx_article_text(article))
    else:
        lines.append(t.get("text") or "")

    lines.extend(_format_media_lines(t))

    quote = t.get("quote")
    if isinstance(quote, dict) and quote.get("id"):
        qa = quote.get("author") or {}
        lines.append("")
        lines.append(f"[Quoted @{qa.get('screen_name', '?')} · {quote.get('id')}]")
        lines.append(quote.get("text") or "")
        lines.extend(_format_media_lines(quote, indent="  "))

    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Read a public X post and its parent chain.")
    ap.add_argument("target", help="user/post_id or bare post_id")
    ap.add_argument("--json", action="store_true", help="output raw JSON")
    ap.add_argument("--no-parents", action="store_true", help="do not walk up replying_to_status")
    ap.add_argument(
        "--media",
        action="store_true",
        help="download attached photos/videos/GIFs (up to 50MB each) to local temp dir for inspection",
    )
    ap.add_argument(
        "--media-dir",
        default="/tmp/x-post-media",
        help="directory where --media saves files (default: /tmp/x-post-media)",
    )
    args = ap.parse_args(argv)

    parsed = parse_target(args.target)
    if not parsed:
        print(f"error: invalid target: {args.target}", file=sys.stderr)
        return 2
    user, post_id = parsed

    chain = []
    seen = set()
    cur_user, cur_id = user, post_id
    source_used = None

    while cur_id and cur_id not in seen and len(chain) < MAX_PARENTS:
        seen.add(cur_id)
        try:
            post, src = fetch_post(cur_user, cur_id)
        except Exception as e:
            if not chain:
                print(f"error: {e}", file=sys.stderr)
                return 3
            break
        if source_used is None:
            source_used = src
        chain.append(post)
        if args.no_parents:
            break
        parent_id = post.get("replying_to_status")
        parent_user = post.get("replying_to") or "i"
        if not parent_id:
            break
        cur_user, cur_id = parent_user, str(parent_id)

    chain.reverse()
    media_notes = []
    if args.media:
        media_notes = download_media_for_posts(chain, args.media_dir)

    if args.json:
        print(
            json.dumps(
                {"source": source_used, "posts": chain, "media_notes": media_notes},
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        print(f"[x-post-reader] source={source_used} / {len(chain)} post(s)")
        for idx, p in enumerate(chain, 1):
            print()
            print(format_post(p, label=f"{idx}. "))
        if media_notes:
            print("\n[x-post-reader] notes:")
            for n in media_notes:
                print(f"- {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
