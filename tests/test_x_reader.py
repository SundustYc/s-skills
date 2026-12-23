"""Offline regression tests for the public X reader."""

import io
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/x-reader/scripts"))
import read_x


LINK = "https://x.com/alice/status/20?s=1#private"


def post(number, parent=None, user="alice", **kwargs):
    return dict(id=str(number), type="status", author={"screen_name": user},
                replying_to={"status": parent} if parent else None, **kwargs)


def page(*replies, thread=None, cursor=None):
    return dict(code=200, status=post(20, 10, replies=100), thread=thread or [],
                replies=list(replies), cursor={"bottom": cursor})


class ReaderTests(unittest.TestCase):
    def test_request_scope(self):
        for link in (LINK, "https://mobile.twitter.com/i/web/status/20",
                     "https://twitter.com/alice/status/20/photo/2"):
            with patch.object(read_x, "build_opener") as opener:
                opener.return_value.open.return_value = io.BytesIO(json.dumps(page()).encode())
                result = read_x.read(link)
                opener.return_value.open.assert_called_once_with(
                    "https://api.fxtwitter.com/2/status/20", timeout=20)
                self.assertIsNone(opener.call_args.args[0].redirect_request())
                self.assertEqual(result["reported_replies"], 100)
                self.assertEqual(result["posts"], [])

    def test_invalid_links(self):
        for link in ("https://x.com.example.org/a/status/1", "http://x.com/a/status/1",
                     "https://x.com@other.com/a/status/1", "https://x.com/a/status/text"):
            with self.assertRaises(ValueError):
                read_x.post_id(link)

    def test_page_bounds_and_modes(self):
        with patch.object(read_x, "fetch") as fetch:
            for options in (dict(pages=0), dict(pages=6), dict(thread=True, pages=2)):
                with self.assertRaises(ValueError):
                    read_x.read(LINK, **options)
            fetch.assert_not_called()

    def test_cursor_encoding(self):
        with patch.object(read_x, "build_opener") as opener:
            opener.return_value.open.return_value = io.BytesIO(b"{}")
            read_x.fetch("conversation", "20", "a+b&lang=en")
            opener.return_value.open.assert_called_once_with(
                "https://api.fxtwitter.com/2/conversation/20?cursor=a%2Bb%26lang%3Den", timeout=20)

    def test_thread_context(self):
        with patch.object(read_x, "fetch", return_value=page(thread=[
            post(10), post(20), post(22, 21), post(21, 20, "bob"), post(23, 999)
        ])) as fetch:
            result = read_x.read(LINK, thread=True)
            fetch.assert_called_once_with("thread", "20", None)
        self.assertEqual(result["counts"], dict(ancestor=1, direct=1, nested=1,
                                                unknown=1, author_followups=1))
        self.assertEqual([p["id"] for p in result["posts"] if p["author_followup"]], ["22"])

    def test_context_and_photos(self):
        good = "https://pbs.twimg.com/media/a.jpg?name=orig"
        bad = "https://pbs.twimg.com.example.org/media/a.jpg"
        reply = post(21, 20, quote=post(1, text="quote"), article={"title": "title"},
                     replies=4, views=5, community_note={"text": "note"},
                     media={"photos": [{"url": good}, {"url": bad, "alt_text": "alt"}]})
        with patch.object(read_x, "fetch", return_value=page(reply)):
            item = read_x.read(LINK, pages=3)["posts"][0]
        self.assertEqual(item["quote"]["text"], "quote")
        for key in ("article", "community_note", "views", "replies", "type"):
            self.assertEqual(item[key], reply[key])
        self.assertEqual(item["media"]["photos"], [{"url": good}, {"alt_text": "alt"}])

    def test_unavailable_then_readable(self):
        with patch.object(read_x, "fetch", side_effect=[
            page({"type": "tombstone", "id": "21"}, cursor="c"),
            page(post(21, 20), post(21, 20))
        ]):
            result = read_x.read(LINK, pages=3)
        self.assertEqual(result["unavailable"], 1)
        self.assertEqual(result["counts"]["direct"], 1)
        self.assertEqual(result["stop_reason"], "no_cursor")

    def test_pagination(self):
        one, two = post(21, 20), post(22, 21)
        cases = [
            ([page(cursor="a"), page(two)], "no_cursor", 1),
            ([page(cursor="a"), page(cursor="b")], "empty_pages", 0),
            ([page(one, cursor="a"), page(two, cursor="a")], "repeated_cursor", 2),
            ([page(one, cursor="a"), page(one, cursor="b")], "no_new_posts", 1),
            ([page(thread=[one], cursor="a"), page(thread=[two], cursor="b"),
              page(one, post(23, 22), cursor="c")], "page_limit", 3),
        ]
        for pages, reason, count in cases:
            with self.subTest(reason=reason), patch.object(read_x, "fetch", side_effect=pages):
                result = read_x.read(LINK, pages=3)
                self.assertEqual(result["stop_reason"], reason)
                self.assertEqual(len(result["posts"]), count)
                self.assertEqual(sum(p["added_posts"] for p in result["page_stats"]), count)

    def test_broken_page_does_not_leak_posts(self):
        for bad in (page(post(22, 20), 42), TimeoutError(), dict(page(), status=post(99))):
            with patch.object(read_x, "fetch", side_effect=[page(post(21, 20), cursor="a"), bad]):
                result = read_x.read(LINK, pages=3)
            self.assertEqual(result["stop_reason"], "request_error")
            self.assertEqual(result["pages"], 1)
            self.assertTrue(result["has_cursor"])
            self.assertEqual([p["id"] for p in result["posts"]], ["21"])

    def test_wrong_or_unavailable_focus(self):
        for status in (None, post(99), {"type": "tombstone", "id": "20"}):
            with patch.object(read_x, "fetch", return_value=dict(page(), status=status)):
                with self.assertRaises(ValueError):
                    read_x.read(LINK)


if __name__ == "__main__":
    unittest.main()
