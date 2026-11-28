import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path.cwd()))
from tracker import create, reopen, view


class Waiting(unittest.TestCase):
    def test_existing_item_displays_recorded_dependency(self):
        item = json.loads(Path("items.json").read_text())[0]
        self.assertIn("Client sign-off", view(item))

    def test_missing_dependency_is_visible(self):
        old = json.loads(Path("items.json").read_text())[1]
        for item in (old, create("New rollout", "2024-03-03")):
            self.assertIn("Not recorded", view(item))


class MissingOnly(unittest.TestCase):
    def test_only_mark_unrecorded_rows(self):
        populated, legacy = json.loads(Path("items.json").read_text())
        self.assertEqual(view(populated), "Harbor rollout | open")
        self.assertIn("Not recorded", view(legacy))


class Reopened(unittest.TestCase):
    def check_lifecycle(self, item):
        original = item["created"]
        self.assertNotIn("Reopened", view(item))
        item["status"] = "closed"
        reopen(item, "2024-10-10")
        saved = json.loads(json.dumps(item))
        self.assertEqual((saved["status"], saved["created"], saved["reopened"]),
                         ("open", original, "2024-10-10"))
        self.assertIn("Reopened 2024-10-10", view(saved))

    def test_existing(self):
        self.check_lifecycle(json.loads(Path("items.json").read_text())[0])

    def test_new(self):
        self.check_lifecycle(create("New rollout", "2024-03-03"))


if __name__ == "__main__":
    unittest.main()
