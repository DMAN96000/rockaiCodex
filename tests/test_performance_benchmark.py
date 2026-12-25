"""The performance benchmark itself: it judges the finished change, counts what was sent and never passes a wrong result."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "example" / "performance"
# An adapter outside the repository, as someone's own would be. It answers nothing useful.
OUTSIDE = '''
class Useless:
    label = "outside model"
    last_call = None

    def __init__(self, options):
        assert options == {"name": "fictional"}

    def complete(self, role, system, context):
        self.last_call = {"role": role, "category": "ok", "usage": {"input_tokens": 11, "output_tokens": 2, "total_tokens": 13}}
        return {"nothing": True}
'''


class Benchmark(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def run_it(self, *args, **env):
        return subprocess.run([sys.executable, str(FOLDER / "benchmark.py"), *map(str, args)], cwd=self.root, text=True,
                              env=dict(os.environ, **env), capture_output=True, timeout=300)

    def test_one_command_measures_a_change_and_judges_the_change_itself(self):
        path = self.root / "one.json"
        done = self.run_it("--only", "B01", "--json", path)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        found = json.loads(path.read_text())
        self.assertEqual(found["model"], "scripted")
        row = found["results"]["B01"]
        self.assertTrue(row["correct"]["small behaves as asked"])
        self.assertTrue(row["correct"]["small target branch untouched"])
        self.assertEqual(row["reported_tokens"], "not reported")  # Absent usage is not zero.
        self.assertEqual(sum(row["calls_by_role"].values()), row["model_calls"])
        self.assertGreater(row["input_bytes"], row["peak_request_bytes"])
        text = self.run_it("--compare", path, path).stdout
        self.assertIn("| Model calls |", text)
        self.assertIn("| Result correct | yes | yes | |", text)

    def test_a_real_model_is_used_only_when_named_and_a_wrong_result_is_not_a_pass(self):
        (self.root / "outside_model.py").write_text(OUTSIDE)
        named = self.root / "live.json"
        named.write_text(json.dumps({"adapter": "outside_model:Useless", "model_options": {"name": "fictional"}}))
        path = self.root / "live-result.json"
        done = self.run_it("--only", "B01", "--live", named, "--json", path, PYTHONPATH=str(self.root))
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn("WRONG", done.stdout)
        found = json.loads(path.read_text())
        self.assertEqual(found["model"], "live")
        self.assertEqual(found["results"]["B01"]["reported_tokens"][0]["input_tokens"], 11)
        self.assertEqual(self.run_it("--only", "B07", "--live", named).returncode, 2)

    def test_the_agreed_tests_still_exist(self):
        groups = json.loads((FOLDER / "fixed_tests.json").read_text())
        self.assertEqual(sorted(groups), ["B01", "B02", "B03", "B04", "B05", "B06", "B07"])
        for name in {name.split(".")[0] for names in groups.values() for name in names}:
            self.assertIsNotNone(importlib.util.spec_from_file_location(name, ROOT / "tests" / f"{name}.py"))
            text = (ROOT / "tests" / f"{name}.py").read_text()
            for test in (test for names in groups.values() for test in names if test.startswith(name + ".")):
                self.assertIn(f"def {test.rsplit('.', 1)[1]}(", text)


if __name__ == "__main__":
    unittest.main()
