"""Offline tests for tools/uk_sponsor_check.py name matching."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import uk_sponsor_check as s  # noqa: E402

ROWS = [
    {"Organisation Name": "Goldman Sachs International", "Town/City": "London", "Type & Rating": "Worker (A rating)", "Route": "Skilled Worker"},
    {"Organisation Name": "Monzo Bank Ltd", "Town/City": "London", "Type & Rating": "Worker (A rating)", "Route": "Skilled Worker"},
    {"Organisation Name": "Monzo Bank Ltd", "Town/City": "London", "Type & Rating": "Worker (A rating)", "Route": "Skilled Worker"},
    {"Organisation Name": "Acme Seasonal Ltd", "Town/City": "Kent", "Type & Rating": "Temporary Worker (A rating)", "Route": "Seasonal Worker"},
    {"Organisation Name": "Bankside Cafe Ltd", "Town/City": "London", "Type & Rating": "Worker (A rating)", "Route": "Skilled Worker"},
]


class SponsorMatchTests(unittest.TestCase):
    def test_legal_suffixes_ignored(self):
        self.assertEqual(s.norm("J.P. Morgan Securities PLC"), "jp morgan securities")
        m = s.find(ROWS, "Goldman Sachs")
        self.assertEqual([x["name"] for x in m], ["Goldman Sachs International"])
        self.assertTrue(m[0]["exact"])

    def test_duplicates_collapsed(self):
        self.assertEqual(len(s.find(ROWS, "Monzo Bank Limited")), 1)

    def test_route_filter(self):
        self.assertEqual(s.find(ROWS, "Acme Seasonal", "Skilled Worker"), [])
        self.assertEqual(len(s.find(ROWS, "Acme Seasonal", None)), 1)

    def test_whole_words_only(self):
        # "Bank" alone must not match "Bankside Cafe"
        self.assertNotIn("Bankside Cafe Ltd", [x["name"] for x in s.find(ROWS, "Bank")])

    def test_empty_query(self):
        self.assertEqual(s.find(ROWS, "Ltd"), [])


if __name__ == "__main__":
    unittest.main()


def test_short_brand_does_not_match_everything():
    import uk_sponsor_check as s
    rows = [{"Organisation Name": n, "Town/City": "London", "Type & Rating": "Worker (A rating)", "Route": "Skilled Worker"}
            for n in ("Man Group Services Limited", "Man & Co", "Boss Man Booze", "Goldman Sachs International")]
    assert [m["name"] for m in s.find(rows, "Man Group")] == ["Man Group Services Limited"]
    assert [m["name"] for m in s.find(rows, "Goldman Sachs")] == ["Goldman Sachs International"]


def test_spacing_and_accents_do_not_hide_a_sponsor():
    rows = [{"Organisation Name": n, "Route": "Skilled Worker"} for n in ("J.P. Morgan Securities plc", "Société Générale", "B P Foods Ltd")]
    assert [m["name"] for m in s.find(rows, "JPMorgan")] == ["J.P. Morgan Securities plc"]
    assert [m["name"] for m in s.find(rows, "Societe Generale")] == ["Société Générale"]
    assert s.find(rows, "BP") == []          # too short to ignore spacing


def test_bad_download_is_not_cached(tmp_path, monkeypatch):
    cache = tmp_path / "register.csv"
    monkeypatch.setattr(s, "CACHE", str(cache))
    page = b'{"details": {"attachments": [{"url": "https://x/r.csv"}]}}'
    reply = {"csv": b"<html>Service unavailable</html>"}
    monkeypatch.setattr(s, "_get", lambda url: reply["csv"] if url.endswith(".csv") else page)
    try:
        s.load_register()
        assert False, "a page that is not the register was accepted"
    except RuntimeError:
        assert not cache.exists()
    reply["csv"] = "Organisation Name,Route\nAcme Ltd,Skilled Worker\n".encode()
    assert s.load_register()[0]["Organisation Name"] == "Acme Ltd"
    assert [p.name for p in tmp_path.iterdir()] == ["register.csv"]
