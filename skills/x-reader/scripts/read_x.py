"""Read public X posts via FxTwitter API v2. Requires only Python 3's stdlib."""

import argparse
import json
import re
import sys
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, build_opener

API = "https://api.fxtwitter.com/2"
MAX_BYTES = 6_000_000
MAX_PAGES = 5


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def post_id(link):
    url = urlsplit(link)
    host = r"(?:(?:www|mobile|m)\.)?(?:x|twitter)\.com"
    path = r"/(?:[a-zA-Z0-9_]{1,15}|i/web)/status(?:es)?/([0-9]{1,20})(?:/(?:photo|video)/[0-9]+)?/?"
    match = re.fullmatch(path, url.path)
    if url.scheme != "https" or not re.fullmatch(host, url.netloc.lower()) or not match:
        raise ValueError("Expected a public HTTPS X/Twitter status link")
    return match[1]


def fetch(endpoint, number, cursor):
    url = f"{API}/{endpoint}/{number}"
    if cursor:
        url += "?" + urlencode({"cursor": cursor})
    try:
        with build_opener(NoRedirect()).open(url, timeout=20) as response:
            raw = response.read(MAX_BYTES + 1)
    except HTTPError as exc:
        raise ValueError(f"FxTwitter HTTP {exc.code}") from exc
    if len(raw) > MAX_BYTES:
        raise ValueError("FxTwitter response too large")
    return json.loads(raw)


def select(obj, fields):
    return {key: obj[key] for key in fields.split() if obj.get(key) is not None}


def media_info(media):
    result = {}
    for group in ("photos", "videos"):
        items = media.get(group)
        if not isinstance(items, list):
            continue
        for item in items:
            entry = select(item, "type url width height alt_text thumbnail_url duration")
            if group == "photos" and not re.fullmatch(
                r"https://pbs\.twimg\.com/media/[a-zA-Z0-9_-]+(?:\.[a-zA-Z0-9]+)?(?:\?[^\s#]*)?",
                entry.get("url", ""),
            ):
                entry.pop("url", None)
            result.setdefault(group, []).append(entry)
    return result


def normalize(post, depth=0):
    if not isinstance(post, dict):
        raise ValueError("Malformed post")
    if post.get("type") == "tombstone":
        return select(post, "type id message text")
    number = str(post.get("id", ""))
    if not re.fullmatch(r"[0-9]{1,20}", number):
        raise ValueError("Missing or invalid post ID")
    author = post.get("author") or {}
    name = author.get("screen_name")
    handle = name if re.fullmatch(r"[a-zA-Z0-9_]{1,15}", name or "") else "i"
    parent = (post.get("replying_to") or {}).get("status")
    item = select(post, "type text created_at created_timestamp likes replies reposts "
                        "views article community_note poll possibly_sensitive")
    item.update(id=number, url=f"https://x.com/{handle}/status/{number}",
                author=name, author_id=author.get("id"), name=author.get("name"),
                parent=str(parent) if parent else None)
    if post.get("media"):
        item["media"] = media_info(post["media"])
    if post.get("quote") and depth < 2:
        item["quote"] = normalize(post["quote"], depth + 1)
    return item


def parse_page(data, number, first):
    """Validate an entire page before exposing any of its posts or stats."""
    if not isinstance(data, dict) or str(data.get("code")) != "200":
        raise ValueError("FxTwitter request unsuccessful")
    focus = data.get("status")
    if first or focus is not None:
        focus = normalize(focus)
        if focus.get("type") == "tombstone" or focus["id"] != number:
            raise ValueError("Post unavailable or ID mismatch")

    groups = {}
    for key in ("thread", "replies"):
        rows = data.get(key)
        if rows is not None and not isinstance(rows, list):
            raise ValueError(f"Malformed {key}")
        groups[key] = [normalize(row) for row in rows or []]
    cursor = (data.get("cursor") or {}).get("bottom")
    if cursor is not None and not isinstance(cursor, str):
        raise ValueError("Malformed cursor")
    return focus, groups, cursor


def classify(focus, posts):
    """Determine relationships to the requested post, even when it is a reply."""
    root = focus["id"]
    ancestors = set()
    key = focus["parent"]
    while key in posts and key not in ancestors:
        ancestors.add(key)
        key = posts[key]["parent"]

    counts = dict(ancestor=0, direct=0, nested=0, unknown=0, author_followups=0)
    for key, post in posts.items():
        parent = post["parent"]
        relation = "unknown"
        if key in ancestors:
            relation = "ancestor"
        elif parent == root:
            relation = "direct"
        else:
            seen = {key}
            while parent in posts and parent not in seen:
                seen.add(parent)
                parent = posts[parent]["parent"]
                if parent == root:
                    relation = "nested"
                    break
        if focus["author_id"] and post["author_id"]:
            same = str(focus["author_id"]) == str(post["author_id"])
        else:
            same = bool(focus["author"]) and focus["author"].lower() == (post["author"] or "").lower()
        followup = same and relation in ("direct", "nested")
        post.update(relation=relation, author_followup=followup)
        counts[relation] += 1
        counts["author_followups"] += int(followup)
    return counts


def read(link, *, thread=False, pages=None):
    if pages is not None and (thread or pages not in range(1, MAX_PAGES + 1)):
        raise ValueError("Choose either thread mode or 1–5 pages of replies")
    number = post_id(link)
    endpoint = "conversation" if pages else "thread" if thread else "status"
    result = dict(mode=endpoint, page_stats=[], unavailable=0, has_cursor=False)
    posts, cursors = {}, set()
    cursor = None
    empty = 0
    for page in range(1, (pages or 1) + 1):
        try:
            data = fetch(endpoint, number, cursor)
            focus, groups, cursor = parse_page(data, number, page == 1)
        except (OSError, HTTPException, ValueError, TypeError, AttributeError, RecursionError) as exc:
            if page == 1:
                raise ValueError(f"Cannot read public post: {exc}") from exc
            result.update(stop_reason="request_error", warning=f"Page {page} failed: {exc}")
            break

        if page == 1:
            result.update(focus=focus, reported_replies=focus.get("replies"))
        before = len(posts)
        unavailable = 0
        for source, items in groups.items():
            for item in items:
                if item.get("type") == "tombstone":
                    unavailable += 1
                elif item["id"] != number and item["id"] not in posts:
                    item["group"] = source
                    posts[item["id"]] = item

        added = len(posts) - before
        replies = len(groups["replies"])
        result["unavailable"] += unavailable
        result["has_cursor"] = bool(cursor)
        result["page_stats"].append(dict(page=page, replies=replies, added_posts=added,
                                         unavailable=unavailable, has_cursor=bool(cursor)))
        if not pages:
            result["stop_reason"] = "single_request"
            break
        if not cursor:
            result["stop_reason"] = "no_cursor"
            break
        if cursor in cursors:
            result.update(stop_reason="repeated_cursor", warning="Repeated pagination cursor")
            break
        if replies and not added and not unavailable:
            result.update(stop_reason="no_new_posts", warning="No new posts after deduplication")
            break
        empty = 0 if added else empty + 1
        if empty >= 2:
            result.update(stop_reason="empty_pages", warning="Two pages without readable additions")
            break
        cursors.add(cursor)
    else:
        result["stop_reason"] = "page_limit"

    result["pages"] = len(result["page_stats"])
    result["counts"] = classify(result["focus"], posts)
    result["posts"] = list(posts.values())
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", help="public HTTPS status URL")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--thread", action="store_true", help="include the thread chain")
    mode.add_argument("--pages", type=int, choices=range(1, MAX_PAGES + 1),
                      help="include conversation replies up to this many pages")
    args = parser.parse_args()
    try:
        result = read(args.url, thread=args.thread, pages=args.pages)
    except ValueError as exc:
        parser.exit(1, f"{exc}\n")
    print(json.dumps(result, separators=(",", ":")))


if __name__ == "__main__":
    main()
