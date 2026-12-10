"""Offline tests for tools/uk_jobs.py (no network: get() is patched)."""

import json
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import uk_jobs  # noqa: E402

ROBOTS_OK = "User-agent: *\nAllow: /\n"


def fake_get(routes):
    def get(url):
        for prefix, reply in routes.items():
            if url.startswith(prefix):
                return reply
        return 404, ""
    return get


class RobotsTests(unittest.TestCase):
    def setUp(self):
        uk_jobs._robots_cache.clear()

    def test_disallowed_path_is_skipped(self):
        routes = {"https://api.example.com/robots.txt": (200, "User-agent: *\nDisallow: /\n")}
        with mock.patch.object(uk_jobs, "get", fake_get(routes)):
            skipped = []
            self.assertIsNone(uk_jobs.fetch_json("https://api.example.com/jobs", skipped, "x"))
            self.assertIn("disallows", skipped[0]["reason"])

    def test_unreadable_robots_fails_closed(self):
        # a bot-check page served as robots.txt is not permission
        routes = {"https://cf.example.com/robots.txt": (403, "<html>Just a moment</html>")}
        with mock.patch.object(uk_jobs, "get", fake_get(routes)):
            ok, why = uk_jobs.robots_ok("https://cf.example.com/jobs")
        self.assertFalse(ok)
        self.assertIn("unreadable", why)

    def test_missing_robots_is_permission(self):
        with mock.patch.object(uk_jobs, "get", fake_get({})):
            self.assertTrue(uk_jobs.robots_ok("https://none.example.com/x")[0])


class SourceTests(unittest.TestCase):
    def setUp(self):
        uk_jobs._robots_cache.clear()

    def test_greenhouse_and_filters(self):
        board = {"jobs": [
            {"title": "Graduate Analyst", "location": {"name": "London"}, "first_published": "2099-01-01T00:00:00Z",
             "absolute_url": "https://boards.greenhouse.io/acme/jobs/1"},
            {"title": "Graduate Analyst", "location": {"name": "New York"}, "first_published": "2099-01-01",
             "absolute_url": "https://boards.greenhouse.io/acme/jobs/2"},
            {"title": "Office Manager", "location": {"name": "London"}, "first_published": "2099-01-01",
             "absolute_url": "https://boards.greenhouse.io/acme/jobs/3"},
        ]}
        routes = {"https://boards-api.greenhouse.io/robots.txt": (200, ROBOTS_OK),
                  "https://boards-api.greenhouse.io/v1/boards/acme/jobs": (200, json.dumps(board))}
        args = mock.Mock(keywords="analyst", location="london", days=14, source="ats", max_pages=0)
        with mock.patch.object(uk_jobs, "get", fake_get(routes)), \
             mock.patch.object(uk_jobs, "EMPLOYERS", mock.Mock(exists=lambda: True, read_text=lambda **k: json.dumps(
                 [{"company": "Acme", "ats": "greenhouse", "slug": "acme"}]))):
            out = uk_jobs.search(args)
        self.assertEqual([j["url"] for j in out["results"]], ["https://boards.greenhouse.io/acme/jobs/1"])
        self.assertEqual(out["results"][0]["date"], "2099-01-01")

    def test_lever_epoch_millis(self):
        self.assertEqual(uk_jobs.iso(0), "1970-01-01")
        self.assertIsNone(uk_jobs.iso(""))

    def test_jobposting_parse(self):
        html = ('<script type="application/ld+json">{"@type":"JobPosting","title":"Graduate Scheme",'
                '"hiringOrganization":{"name":"Bank"},"datePosted":"2026-12-01","validThrough":"2027-01-05T23:59",'
                '"jobLocation":{"address":{"addressLocality":"London","addressRegion":"Greater London"}}}</script>')
        rec = uk_jobs.parse_jobposting(html)
        self.assertEqual(rec["company"], "Bank")
        self.assertEqual(rec["deadline"], "2027-01-05")
        self.assertIn("London", rec["location"])
        self.assertIsNone(uk_jobs.parse_jobposting("<html></html>"))


if __name__ == "__main__":
    unittest.main()


def test_table_shows_link_count_and_skipped():
    out = {"results": [{"title": "Analyst", "company": "Acme", "location": "London ", "date": None,
                        "deadline": "2027-01-05", "url": "https://x/1", "portal": "greenhouse"}],
           "skipped": [{"source": "lever:acme", "reason": "HTTP 404"}]}
    text = uk_jobs.table(out)
    assert "https://x/1" in text and "date unknown" in text and "closes 2027-01-05" in text
    assert "1 role found." in text and "lever:acme: HTTP 404" in text and "London  ·" in text
    assert "No matching roles" in uk_jobs.table({"results": [], "skipped": []})
