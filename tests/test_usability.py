"""Installed command, commit messages from implementation summaries, and register argument checks."""
import configparser
import contextlib
import importlib
import io
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import venv

import rockflow
from rockflow.__main__ import console, main
from rockflow.core import load, save
from rockflow.demo import DemoModel, REQUEST, create_demo
from rockflow.engine import Engine
from rockflow.core import Settings
from rockflow.git import GitRepo

ROOT = Path(rockflow.__file__).resolve().parents[1]


def cli(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = main(list(argv))
        except SystemExit as exc:
            code = exc.code
    return code, out.getvalue(), err.getvalue()


class PackagingTests(unittest.TestCase):
    def test_console_entry_point_is_declared(self):
        config = configparser.ConfigParser()
        config.read(ROOT / "setup.cfg")
        self.assertEqual(config["options"]["packages"].strip(), "rockflow")
        self.assertEqual(config["options"]["python_requires"].strip(), ">=3.9")
        entry = config["options.entry_points"]["console_scripts"].strip()
        self.assertEqual(entry, "rockflow = rockflow.__main__:console")
        module, _, name = entry.split(" = ")[1].partition(":")
        self.assertIs(getattr(importlib.import_module(module), name), console)
        self.assertFalse(config.has_option("options", "install_requires"))

    def test_console_adds_the_rockflow_root_but_never_the_callers_directory(self):
        with tempfile.TemporaryDirectory() as caller:
            path = [entry for entry in sys.path if entry not in ("", str(ROOT))]
            with patch.object(sys, "path", path), patch.object(sys, "argv", ["rockflow", "--help"]), \
                    contextlib.redirect_stdout(io.StringIO()) as shown:
                cwd = os.getcwd()
                os.chdir(caller)
                try:
                    with self.assertRaises(SystemExit) as exit_:
                        console()
                finally:
                    os.chdir(cwd)
                self.assertEqual(exit_.exception.code, 0)
                self.assertEqual(sys.path[-1], str(ROOT))
                self.assertNotIn(caller, sys.path)
                self.assertNotIn("", sys.path)
        self.assertTrue(shown.getvalue().startswith("usage: rockflow "))

    def test_offline_editable_install_runs_from_any_directory(self):
        """pip install --no-build-isolation -e . with the pip and setuptools a fresh venv already has."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            project, caller = tmp / "rockflow-checkout", tmp / "elsewhere"
            caller.mkdir()
            shutil.copytree(ROOT / "rockflow", project / "rockflow", ignore=shutil.ignore_patterns("__pycache__"))
            shutil.copytree(ROOT / "example", project / "example", ignore=shutil.ignore_patterns("__pycache__"))
            for name in ("setup.cfg", "setup.py", "README.md"):
                shutil.copy2(ROOT / name, project / name)
            # A private adapter kept beside the package, as `python -m rockflow` from the checkout allows.
            (project / "private_probe.py").write_text(
                "from rockflow.demo import DemoModel\n\n\nclass Probe(DemoModel):\n    label = 'private probe'\n")
            # A same-named module where the command runs must not be imported.
            (caller / "private_probe.py").write_text("raise SystemExit('caller directory module imported')\n")
            venv.EnvBuilder(with_pip=True, symlinks=os.name != "nt").create(tmp / "env")
            bin_dir = tmp / "env" / ("Scripts" if os.name == "nt" else "bin")
            python = bin_dir / ("python.exe" if os.name == "nt" else "python")
            env = {key: value for key, value in os.environ.items() if not key.startswith(("PYTHON", "PIP_"))}
            env.update(PIP_NO_INDEX="1", PIP_DISABLE_PIP_VERSION_CHECK="1")
            if subprocess.run([str(python), "-c", "import setuptools"], env=env, capture_output=True).returncode:
                self.skipTest("A fresh venv has no setuptools for an offline editable install (Python 3.12+ ensurepip)")
            def run(*argv):
                result = subprocess.run([str(a) for a in argv], cwd=caller, env=env, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                return result.stdout

            # The documented command, then PEP 660 as newer pip uses, which exposes only the rockflow package.
            for number, mode in enumerate(([], ["--use-pep517"])):
                with self.subTest(mode=mode or "documented"):
                    run(python, "-m", "pip", "uninstall", "-y", "-q", "rockflow")
                    run(python, "-m", "pip", "install", "-q", "--no-build-isolation", *mode, "-e", project)
                    self.assertIn("usage: rockflow ", run(bin_dir / "rockflow", "--help"))
                    self.assertIn("usage: python -m rockflow ", run(python, "-m", "rockflow", "--help"))
                    config = run(python, "-c", "from pathlib import Path\nfrom rockflow.demo import create_demo\n"
                                 f"print(create_demo(Path({str(tmp / str(number))!r}), 'private_probe:Probe'))").strip()
                    changed = run(bin_dir / "rockflow", "--config", config, "change", REQUEST)
                    self.assertIn("ready", changed.splitlines()[0])


class CommitMessageTests(unittest.TestCase):
    def message(self, attempts, plan="Reject blank usernames before saving.", request="Please do the thing"):
        state = {"attempts": attempts, "plan": {"summary": plan} if plan else None, "request": request}
        return Engine._commit_message(state)

    def test_single_or_repeated_summary_becomes_the_subject(self):
        attempt = {"summary": "Check username before writing the register.", "edited": ["records.py"]}
        self.assertEqual(self.message([attempt, dict(attempt)]), "Check username before writing the register\n")

    def test_batches_and_corrections_are_listed_under_the_plan_summary(self):
        attempts = [
            {"summary": "Add boundary tests.", "edited": ["test_rules.py"], "staged_summaries": ["Stage helper."]},
            {"summary": "Edits rejected.", "edited": [], "edits_rejected": "no unique match"},
            {"summary": "Repeat verification of the recorded candidate.", "edited": []},
            {"summary": "Correct the zero boundary.", "edited": ["rules.py"]},
        ]
        self.assertEqual(self.message(attempts), "Reject blank usernames before saving\n\n"
                         "- Stage helper.\n- Add boundary tests.\n- Correct the zero boundary.\n")

    def test_fallbacks_and_length(self):
        recovered = [{"summary": "Repeat verification of the recorded candidate.", "edited": []}]
        self.assertEqual(self.message(recovered), "Reject blank usernames before saving\n")
        self.assertEqual(self.message([], plan=None, request="\n  Require username when saving.\nMore detail"),
                         "Require username when saving\n")
        long = self.message([{"summary": "Normalize " + "very " * 30 + "long input.", "edited": ["a.py"]}])
        self.assertLessEqual(len(long.splitlines()[0]), 72)
        self.assertTrue(long.splitlines()[0].endswith("..."))

    def test_commit_uses_the_implementation_summary_and_record_keeps_the_request(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = create_demo(Path(tmp).resolve(), "rockflow.demo:DemoModel")
            state = Engine(Settings.parse(load(config), config.parent), DemoModel()).change(REQUEST)
            self.assertEqual(state["status"], "ready")
            repo = GitRepo(Path(tmp).resolve() / "sample-app")
            message = repo.output("log", "-1", "--format=%B", state["commit"]) + "\n"
            self.assertEqual(message, "Check username before reading or writing the register\n")
            self.assertEqual(state["commit_message"], message)
            self.assertEqual(load(Path(state["checkout"]).parent / "run.json")["request"], REQUEST)


class RegisterArgumentTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.app = self.root / "app"
        self.app.mkdir()
        (self.app / "mod.py").write_text("VALUE = 1\n")
        repo = GitRepo(self.app)
        repo.init("main")
        repo.git("config", "user.name", "test")
        repo.git("config", "user.email", "test@example.invalid")
        repo.git("add", ".")
        repo.git("commit", "-m", "Application")
        self.approved = self.root / "approved.json"
        save(self.approved, {"adapter": "rockflow.demo:DemoModel"})
        self.fixed = self.root / "fixed-checks.json"
        save(self.fixed, {"checks": [{"name": "unit", "kind": "behavioral", "argv": [sys.executable, "-m", "unittest"]}]})
        self.placeholder = self.root / "placeholder-checks.json"
        save(self.placeholder, {"checks": [{"name": "unit", "kind": "behavioral", "argv": ["{python}", "-m", "unittest"]}]})

    def test_every_conflict_is_reported_in_one_message_without_side_effects(self):
        out = self.root / "out.json"
        code, _, err = cli("register", "--config", str(out), str(self.app), "--checks-from", str(self.fixed),
                           "--suite", "unittest", "--python", str(self.root / "missing-python"), "--local-read", "*.txt")
        self.assertEqual(code, 1)
        self.assertEqual(err.count("Registration not saved"), 1)
        for expected in (f"--config is a global option. Put it before register: rockflow --config {out} register",
                         "--model-config PATH is required",
                         "--checks-from and --suite both select checks",
                         "missing-python is not an executable interpreter",
                         "--python has no effect with --checks-from",
                         "local_read requires exact permitted"):
            self.assertIn(expected, err)
        self.assertEqual(len([line for line in err.splitlines() if line.startswith("- ")]), 6)
        self.assertFalse(out.exists())
        self.assertFalse((self.root / "out.json.runs").exists())

    def test_missing_arguments_and_existing_output_are_reported_together(self):
        code, _, err = cli("register")
        self.assertEqual(code, 1)
        for expected in ("global --config OUTPUT, placed before register", "register REPO", "--model-config PATH"):
            self.assertIn(expected, err)
        existing = self.root / "existing.json"
        existing.write_text("{}")
        code, _, err = cli("--config", str(existing), "register", str(self.root / "not-a-checkout"),
                           "--model-config", str(self.approved), "--config", str(existing))
        self.assertEqual(code, 1)
        for expected in ("given both before and after register", "REPO " + str(self.root / "not-a-checkout"),
                         "already exists"):
            self.assertIn(expected, err)
        self.assertEqual(existing.read_text(), "{}")

    def test_python_with_reused_placeholder_checks_is_accepted(self):
        out = self.root / "reuse.json"
        code, printed, err = cli("--config", str(out), "register", str(self.app), "--model-config", str(self.approved),
                                 "--checks-from", str(self.placeholder), "--python", sys.executable)
        self.assertEqual(code, 0, err)
        self.assertIn("Registered", printed)
        self.assertEqual(load(out)["checks"][0]["argv"][0], str(Path(sys.executable).absolute()))

    def test_help_states_placement_and_exclusions(self):
        code, shown, _ = cli("register", "--help")
        self.assertEqual(code, 0)
        self.assertIn("usage: rockflow --config OUTPUT register REPO --model-config PATH "
                      "[--checks-from PATH | --suite {unittest,pytest}]", shown)
        self.assertIn("check selection (use at most one)", shown)
        self.assertIn("--config OUTPUT is a global option: put it before register", shown)
        self.assertIn("conflicts with reused checks that already name their interpreter", shown)
        self.assertNotIn("register_config", shown)


if __name__ == "__main__":
    unittest.main()
