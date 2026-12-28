"""Exercise discovery and three separate CLI processes on an existing Git checkout."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import venv

from rockflow.core import load, save
from rockflow.git import GitRepo


class BillingModel:
    label = "scripted billing fixture"

    def __init__(self, options):
        pass

    def complete(self, role, system, ctx):
        if role == "intake":
            return {"action": "change", "target": "billing"}
        if role in ("plan", "implement") and not ctx["observations"]:
            return {"inspect": {"reads": [{"path": "src/billing/price.py"}]}}
        if role == "plan":
            return dict(summary="Floor negative invoices", steps=["Clamp totals and test a negative invoice"],
                        paths=["src/billing/price.py", "tests/test_floor.py"], checks=[], behaviors=[
                            dict(situation="an invoice adds up to less than zero", expected="The total is 0.",
                                 example="[-8]", value=0)])
        if role == "implement":
            return dict(summary="Floor negative invoices and preserve positive totals.", edits=[
                dict(path="src/billing/price.py", old="return sum(rows)", new="return max(0, sum(rows))"),
                dict(path="tests/test_floor.py", old="", new="import unittest\nfrom src.billing.price import total\n"
                     "class Floor(unittest.TestCase):\n    def test_credit(self):\n        self.assertEqual(total([-8]), 0)\n")])
        assert ctx["checks"][0]["tests_run"] == 2
        row, = ctx["confirmed_behaviors"]["behaviors"]
        name, = ctx["confirmed_behaviors"]["tests"]
        return dict(verdict="pass", summary="Executed both invoice cases", findings=[], behavior_findings=[
            dict(test=name, behavior=row["id"], matches=True, evidence="It asserts a total of 0.")])


class RegistrationTests(unittest.TestCase):
    def test_existing_checkout_uses_project_venv_and_protects_existing_tests(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            app = root / "billing"
            src = app / "src/billing"
            src.mkdir(parents=True)
            (src / "price.py").write_text("def total(rows):\n    return sum(rows)\n")
            venv.EnvBuilder(with_pip=False, symlinks=os.name != "nt").create(root / "env")
            interpreter = root / ("env/Scripts/python.exe" if os.name == "nt" else "env/bin/python")
            suite = app / "tests"
            suite.mkdir()
            (suite / "test_price.py").write_text(
                "import unittest, sys\nfrom src.billing.price import total\nclass Existing(unittest.TestCase):\n"
                "    def test_positive(self):\n        self.assertEqual(total([9]), 9)\n"
                f"        self.assertEqual(sys.prefix, {str(root / 'env')!r})\n")
            repo = GitRepo(app)
            repo.init("trunk")
            repo.git("config", "user.name", "test")
            repo.git("config", "user.email", "test@example.invalid")
            repo.git("add", ".")
            repo.git("commit", "-m", "Existing repository")
            base = repo.head("HEAD")
            approved = root / "approved.json"
            save(approved, {"adapter": "test_registration:BillingModel"})
            config = root / "registered.json"
            args = [sys.executable, "-m", "rockflow", "--session", str(root / "chat"), "--config", str(config)]
            env = {**os.environ, "PYTHONPATH": str(Path(__file__).parent.resolve())}

            def cli(*cmd, code=0):
                proc = subprocess.run(args + list(cmd), capture_output=True, text=True, env=env)
                self.assertEqual(proc.returncode, code, proc.stdout + proc.stderr)
                return proc.stdout

            register = ["register", str(app), "--model-config", str(approved), "--python", str(interpreter)]
            self.assertIn("Write patterns: ['*']", cli(*register, "--preview"))
            self.assertIn(base, cli(*register, "--preview", "--base", base))
            self.assertFalse(config.exists())
            cli(*register)
            self.assertEqual(load(config)["checks"][0]["protected_paths"], ["tests/test_price.py"])
            pending = cli("talk", "Add a floor for negative invoice totals.", code=2)
            self.assertIn("an invoice adds up to less than zero", pending)  # Asked before anything was edited or run.
            self.assertNotIn("Reviewed diff:", pending)
            pending = cli("talk", "yes", code=2)  # The change is made and shown. Nothing of it has run.
            approval = pending.split("reply: ")[1].splitlines()[0]
            self.assertTrue(approval.startswith("Run reviewed tests "))
            summary = cli("talk", approval)
            self.assertIn("regression ran 2 tests", summary)
            self.assertIn("baseline passed", cli("talk"))
            self.assertEqual(repo.head("trunk"), base)
            diff_path = next(line.split(": ", 1)[1] for line in summary.splitlines() if line.startswith("Reviewed diff:"))
            diff = Path(diff_path).read_text()
            self.assertIn("+    return max(0, sum(rows))", diff)
            if os.environ.get("ROCKFLOW_SHOW_TRANSCRIPT"):
                print(summary, diff)
