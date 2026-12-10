"""UK fork: salary_lookup.normalize strips UK legal forms."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import salary_lookup  # noqa: E402


class UkSuffixTests(unittest.TestCase):
    def test_uk_legal_forms_removed(self):
        for raw in ("Barclays PLC", "Barclays plc", "Barclays Limited", "Barclays Ltd", "Barclays Ltd.", "Barclays UK", "Barclays LLP"):
            self.assertEqual(salary_lookup.normalize(raw), "barclays", raw)

    def test_word_inside_name_kept(self):
        # "Ltd" only as a whole word: "Ltdesign" is a different name
        self.assertNotEqual(salary_lookup.normalize("Ltdesign"), "")


if __name__ == "__main__":
    unittest.main()
