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
    def get(url, body=None):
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
        args = mock.Mock(keywords="analyst", exclude="", location="london", days=14, source="ats", max_pages=0)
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


def test_workday_dates_and_locations():
    today = uk_jobs.dt.date(2026, 12, 10)
    assert uk_jobs.workday_date("Posted Today", today) == "2026-12-10"
    assert uk_jobs.workday_date("Posted Yesterday", today) == "2026-12-09"
    assert uk_jobs.workday_date("Posted 30+ Days Ago", today) == "2026-11-10"
    assert uk_jobs.workday_date("", today) is None
    wd = {"portal": "workday"}
    assert uk_jobs.in_location(dict(wd, location="Canary Wharf, 1 Churchill Place"), "london")
    assert uk_jobs.in_location(dict(wd, location="2 Locations"), "london")
    assert not uk_jobs.in_location(dict(wd, location="Chennai, DLF IT Park"), "london")
    assert not uk_jobs.in_location({"portal": "greenhouse", "location": "2 Locations"}, "london")


def test_oracle_parses_requisitions():
    page = {"items": [{"requisitionList": [{"Id": "7", "Title": "Analyst", "PrimaryLocation": "London",
                                            "PostedDate": "2026-12-01", "secondaryLocations": []}]}]}
    with mock.patch.object(uk_jobs, "fetch_json", return_value=page):
        jobs = list(uk_jobs.oracle("Lazard", "https://h|SITE", [], pages=1))
    assert jobs == [{"title": "Analyst", "company": "Lazard", "location": "London", "date": "2026-12-01",
                     "deadline": None, "url": "https://h/hcmUI/CandidateExperience/en/sites/SITE/job/7",
                     "portal": "oracle"}]


def test_epoch_seconds_and_millis():
    assert uk_jobs.iso(1765324800) == "2025-12-10"        # Eightfold: seconds
    assert uk_jobs.iso(1765324800000) == "2025-12-10"     # Lever: milliseconds


def test_exclude_is_whole_word():
    words = ["senior", "lead", "vp"]
    assert uk_jobs.excluded("Senior Credit Analyst", words)
    assert uk_jobs.excluded("Team Lead, Payments", words)
    assert not uk_jobs.excluded("Graduate Leadership Programme", words)
    assert not uk_jobs.excluded("Summer Analyst", words)


def test_stale_intake_years():
    assert uk_jobs.stale_intake("Graduates (2021 Summer intake)", 2026)
    assert not uk_jobs.stale_intake("2027 Summer Analyst Programme", 2026)
    assert not uk_jobs.stale_intake("Graduate Analyst", 2026)
    assert not uk_jobs.stale_intake("Graduate Programme 2026/27", 2027)
    assert not uk_jobs.stale_intake("Internship 2026-2027", 2027)
    assert not uk_jobs.stale_intake("2027 Analyst (Class of 2026)", 2027)
    assert uk_jobs.stale_intake("Graduate Analyst 2025/26 intake", 2027)


def test_nonsense_epoch_is_unknown_date():
    assert uk_jobs.iso(1e18) is None


def test_one_broken_source_does_not_stop_the_search():
    good = {"title": "Analyst", "company": "B", "location": "London", "date": None, "deadline": None, "url": "u", "portal": "lever"}
    boards = [{"company": "A", "ats": "greenhouse", "slug": "a"}, {"company": "B", "ats": "lever", "slug": "b"}]
    args = mock.Mock(keywords="", exclude="", location="london", days=14, source="ats", max_pages=0)
    with mock.patch.object(uk_jobs, "fetch_json", return_value={"jobs": None}), \
         mock.patch.dict(uk_jobs.ATS, {"lever": lambda *a: [good]}), \
         mock.patch.object(uk_jobs, "EMPLOYERS", mock.Mock(read_text=lambda **k: json.dumps(boards))):
        out = uk_jobs.search(args)
    assert out["results"] == [good]
    assert out["skipped"][0]["source"] == "greenhouse:A"


def test_unread_targetjobs_pages_are_reported():
    today = uk_jobs.dt.date.today().isoformat()
    xml = "".join(f"<loc>https://targetjobs.co.uk/jobs/analyst-{n}</loc><lastmod>{today}</lastmod>" for n in (1, 2))
    page = '<script type="application/ld+json">{"@type":"JobPosting","title":"Analyst"}</script>'
    routes = {"https://targetjobs.co.uk/sitemap": (200, xml), "https://targetjobs.co.uk/jobs/analyst-1": (200, page),
              "https://targetjobs.co.uk/jobs/analyst-2": (500, "")}
    skipped = []
    with mock.patch.object(uk_jobs, "get", fake_get(routes)), mock.patch.object(uk_jobs, "robots_ok", return_value=(True, "")), \
         mock.patch.object(uk_jobs.time, "sleep"):
        assert len(list(uk_jobs.targetjobs([], 14, 10, skipped))) == 1
    assert skipped == [{"source": "targetjobs", "reason": "1 of 2 job pages could not be read"}]
