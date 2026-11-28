import io
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path.cwd()))
from reviewer import review
from template import convert


class Tranche(unittest.TestCase):
    def setUp(self):
        output = io.StringIO()
        convert("template.xlsx", output)
        self.rows = {row: (status, comment) for row, status, comment in review(io.StringIO(output.getvalue()))}

    def test_preserve_excel_rows_including_gap(self):
        self.assertEqual(sorted(self.rows), [2, 4, 5, 6])

    def test_only_explicit_missing_feed_routes_to_internal_check(self):
        self.assertEqual(self.rows[2][0], "internal dependency check")
        self.assertIn("position-cost feed", self.rows[2][1])
        self.assertEqual(self.rows[4][0], "ready to code")
        self.assertEqual(self.rows[6][0], "ready to code")

    def test_missing_denominator_has_specific_client_question(self):
        self.assertEqual(self.rows[5], ("client clarification", "Which denominator applies?"))


if __name__ == "__main__":
    unittest.main()
