"""The step that adds the speed settings to one project's settings, and to nothing else in them."""
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def check(name="regression", **options):
    return dict(dict(name=name, kind="behavioral", argv=["{python}", "-m", "unittest", "discover", "-b", "-s", "tests"], timeout=1800,
                     baseline=True, visibility="visible", protect_baseline_tests=True, protected_paths=["tests/*"], purpose="Run the tests.",
                     applies_when="Always.", failure_report="Say which failed."), **options)


class SpeedSettings(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name).resolve() / "tea-shop.json"
        spec = importlib.util.spec_from_file_location("speed_settings", str(ROOT / "rockflow_speed_settings.py"))
        self.tool = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.tool)

    def save(self, *checks, **options):
        raw = dict({"repo": "tea-shop", "storage": "runs", "base": "main", "ask_about_tests": False, "read": ["*"], "write": ["shop/*"], "adapter": "example:adapter",
                    "model_options": {"note": "Größe"}, "checks": list(checks)}, **options)
        self.path.write_text(json.dumps(raw), encoding="utf-8")
        os.chmod(str(self.path), 0o600)
        return raw

    def run_it(self, *words):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), patch("sys.path", list(__import__("sys").path)):
            code = self.tool.main(["--repo", str(ROOT), "--config", str(self.path), *words])
        return code, out.getvalue()

    def files(self):
        return sorted(path.name for path in self.path.parent.iterdir())

    def test_it_shows_first_and_changes_nothing(self):
        self.save(check())
        before = self.path.read_bytes()
        code, said = self.run_it()
        self.assertEqual((code, self.path.read_bytes(), self.files()), (0, before, ["tea-shop.json"]), said)
        self.assertIn('regression: adds "workers": 1, "reuse_baseline": ["git"]. Time limit 1800 s, unchanged.', said)

    def test_it_adds_two_fields_where_they_are_allowed_and_keeps_the_old_file(self):
        raw = self.save(check(), dict(name="lint", kind="static", argv=["lint"]), check("fast", argv=["{python}", "-m", "unittest", "discover", "-f"]),
                        check("own", workers=4))
        before = self.path.read_bytes()
        code, said = self.run_it("--uses", "git", "node", "--write")
        self.assertEqual(code, 0, said)
        both = dict(workers=1, reuse_baseline=["git", "node"])
        raw["checks"][0].update(both)
        raw["checks"][3].update(dict(both, workers=4))
        self.assertEqual(json.loads(self.path.read_text(encoding="utf-8")), raw)
        kept, = [name for name in self.files() if name != self.path.name]
        self.assertEqual((self.path.with_name(kept)).read_bytes(), before)
        self.assertEqual({path.stat().st_mode & 0o777 for path in self.path.parent.iterdir()}, {0o600})
        self.assertIn("lint: left alone.", said)
        self.assertIn("fast: left alone.", said)
        code, said = self.run_it("--write")
        self.assertEqual((code, len(self.files())), (0, 2))
        self.assertIn("Nothing to add.", said)

    def test_a_named_program_that_is_not_here_is_said(self):
        self.save(check())
        self.assertIn("Not found here: a-program-that-is-not-here.", self.run_it("--uses", "git", "a-program-that-is-not-here")[1])
        self.assertNotIn("Not found", self.run_it("--uses", "git")[1])

    def test_settings_that_are_not_valid_stay_as_they_are(self):
        self.save(check(timeout=9999))
        before = self.path.read_bytes()
        code, said = self.run_it("--write")
        self.assertEqual((code, self.path.read_bytes(), self.files()), (1, before, ["tea-shop.json"]))
        self.assertIn("nothing changed", said)

    def test_a_file_that_cannot_be_saved_stays_as_it_is(self):
        self.save(check())
        before = self.path.read_bytes()
        with patch.object(self.tool.os, "replace", side_effect=OSError("No space left")):
            code, said = self.run_it("--write")
        self.assertEqual((code, self.path.read_bytes()), (1, before), said)
        self.assertEqual([name for name in self.files() if ".before-speed-" not in name], ["tea-shop.json"])


if __name__ == "__main__":
    unittest.main()
