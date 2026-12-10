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
