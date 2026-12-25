"""Public synthetic source change workflow. The project owns all check commands and its harness."""
from dataclasses import replace
from pathlib import Path
import json
import sys
import tempfile
import unittest
from unittest.mock import patch

from example.dashboard import fixture
from rockflow.case_data import regression_preflight
from rockflow.core import LocalRunner, Stop, load, save
from rockflow.git import GitRepo
from rockflow.onboarding import regression_check
from rockflow.verification import inventory_diagnostic, test_outcomes
from rockflow.workspace import Workspace
from test_literal_regressions import CASES, EXAMPLE, HARNESS

APP = "reading_room/catalogue.py"
MODULE = "tests/test_title_examples.py"
OLD = "def search_titles(books, text):\n    needle = text.strip().lower()"
NEW = 'def search_titles(books, text):\n    needle = " ".join(text.lower().split())'


def project_fixture(ws, *, harness=True, buffered=True):
    entry = ws.project("reading-room")
    config = Path(entry["config"])
    settings = load(config)
    repo = GitRepo(entry["repo"])
    if harness:
        (repo.root / CASES).write_text("[]\n")
        (repo.root / MODULE).write_text("import logging\nimport warnings\n" + HARNESS.replace(
            "        matches = ", '        logging.warning("reading catalogue")\n'
            '        warnings.warn("sample catalogue", UserWarning)\n        matches = '))
        repo.git("add", "--", CASES, MODULE)
        repo.git("commit", "-m", "Register a synthetic catalogue harness")
    paths = list(repo.entries(repo.head("main")))
    check = regression_check(sys.executable, "unittest", paths, [p for p in paths if p.startswith("tests/test_")])
    if not buffered:
        check["argv"].remove("-b")
    if harness:
        check.update(regression_cases=CASES, case_test_class="test_title_examples.TitleExamples")
    save(config, dict(settings, write=[APP, CASES], checks=[check], corrections=2))
    return repo


class SourceModel:
    label = "scripted source change"

    def for_model(self, entry):
        return self

    def complete(self, role, system, ctx):
        if role == "intake":
            return dict(action="change", target="reading-room")
        if role in ("plan", "implement") and not ctx["observations"]:
            return {"inspect": {"reads": [APP] + ([CASES] if CASES in (ctx.get("plan") or {}).get("paths", []) else [])}}
        if role == "plan":
            return dict(summary="Normalize spaces in the existing title search.", steps=["Compare title matches."],
                        paths=[APP, CASES] if ctx.get("previous_plan") else [APP], checks=[])
        if role == "implement":
            if CASES in ctx["plan"]["paths"]:
                return dict(summary="Exercise the repeated-space query", edits=[dict(path=CASES, old="[]", new=json.dumps([EXAMPLE]))])
            if (ctx.get("feedback") or {}).get("regression_evidence"):
                return {"replan": "Include the registered catalogue example file."}
            return dict(summary="Normalize the title query", edits=[dict(path=APP, old=OLD, new=NEW)])
        if role == "review":
            return dict(verdict="pass", summary="The observed example matches the title.", findings=[])
        raise AssertionError(role)


class PilotContractTests(unittest.TestCase):
    def test_unbuffered_existing_check_and_stale_tree(self):
        with tempfile.TemporaryDirectory() as temp:
            ws = Workspace(fixture.create(Path(temp) / "demo"))
            repo = project_fixture(ws, buffered=False)
            config = Path(ws.project("reading-room")["config"])
            original = config.read_bytes()
            chat = ws.create_conversation("reading-room")["id"]
            with patch("rockflow.conversation.load_model", return_value=SourceModel()):
                pending = ws.send(chat, "Collapse repeated spaces in title searches.")
                self.assertEqual(pending["status"], "needs_input", pending.get("error"))
                stale = pending["attempts"][0]["tree"]
                self.assertNotEqual(stale, pending["test_review_tree"])
                with self.assertRaisesRegex(Stop, "exact tree"):
                    ws.send(chat, f"Run reviewed tests {pending['id']} {stale}")
                ready = ws.send(chat, f"Run reviewed tests {pending['id']} {pending['test_review_tree']}")
            self.assertEqual(ready["status"], "ready", ready.get("error"))
            self.assertEqual(ready["proof_of_fix"]["status"], "example_demonstrated")
            self.assertEqual(ready["candidate_tree"], pending["test_review_tree"])
            self.assertEqual(repo.head("main"), ready["base"])
            self.assertEqual(config.read_bytes(), original)

    def test_changed_source_after_failed_approved_run_requires_its_own_approval(self):
        wrong = OLD.replace("text.strip().lower()", "text.lower().strip()")

        class CorrectedModel(SourceModel):
            def complete(self, role, system, ctx):
                reply = super().complete(role, system, ctx)
                if role == "implement" and reply.get("edits"):
                    if (ctx.get("feedback") or {}).get("failed_checks"):
                        return dict(summary="Correct the observed mismatch", edits=[dict(path=APP, old=wrong, new=NEW)])
                    for edit in reply["edits"]:
                        if edit["path"] == APP:
                            edit["new"] = wrong
                return reply

        with tempfile.TemporaryDirectory() as temp:
            ws = Workspace(fixture.create(Path(temp) / "demo"))
            repo = project_fixture(ws)
            chat = ws.create_conversation("reading-room")["id"]
            with patch("rockflow.conversation.load_model", return_value=CorrectedModel()):
                first = ws.send(chat, "Collapse repeated spaces in title searches.")
                self.assertEqual(first["status"], "needs_input", first.get("error"))
                approve = "Run reviewed tests " + first["id"] + " "
                old_tree = first["test_review_tree"]
                second = ws.send(chat, approve + old_tree)
                self.assertEqual(second["status"], "needs_input", second.get("error"))
                new_tree = second["test_review_tree"]
                self.assertNotEqual(new_tree, old_tree)
                failed, = [c for a in second["attempts"] for c in a.get("checks", [])]
                self.assertEqual((failed["tree"], failed["code"]), (old_tree, 1))
                with self.assertRaisesRegex(Stop, "exact tree"):
                    ws.send(chat, approve + old_tree)
                ready = ws.send(chat, approve + new_tree)
            self.assertEqual((ready["status"], ready.get("candidate_tree")), ("ready", new_tree), ready.get("error"))
            self.assertEqual(repo.head("main"), ready["base"])

    def test_incomplete_or_invalid_adapter_capture_blocks_on_original(self):
        original = LocalRunner.run
        for flag, diagnostic in [(False, "output_complete=True"), ("true", "must be a boolean")]:
            with self.subTest(flag=flag), tempfile.TemporaryDirectory() as temp:
                ws = Workspace(fixture.create(Path(temp) / "demo"))
                repo = project_fixture(ws)
                chat = ws.create_conversation("reading-room")["id"]
                def capture(runner, check, cwd, **options):
                    return replace(original(runner, check, cwd, **options), output_complete=flag)
                with patch("rockflow.conversation.load_model", return_value=SourceModel()), patch.object(LocalRunner, "run", capture):
                    run = ws.send(chat, "Fix repeated spaces in title searches.")
                self.assertEqual(run["status"], "blocked")
                self.assertIn(diagnostic, run["error"])
                self.assertFalse(any(a.get("checks") for a in run["attempts"]))
                self.assertNotIn("test_review_tree", run)
                self.assertEqual(repo.head("main"), run["base"])

    def test_partial_capture_on_paired_original_does_not_demonstrate_fix(self):
        original = LocalRunner.run
        with tempfile.TemporaryDirectory() as temp:
            ws = Workspace(fixture.create(Path(temp) / "demo"))
            project_fixture(ws)
            chat = ws.create_conversation("reading-room")["id"]
            def capture(runner, check, cwd, **options):
                result = original(runner, check, cwd, **options)
                return replace(result, output_complete=False) if result.code == 1 else result
            with patch("rockflow.conversation.load_model", return_value=SourceModel()), patch.object(LocalRunner, "run", capture):
                pending = ws.send(chat, "Fix repeated spaces in title searches.")
                run = ws.send(chat, f"Run reviewed tests {pending['id']} {pending['test_review_tree']}")
            self.assertEqual(run["status"], "blocked", run.get("error"))
            proof = run["proof_of_fix"]
            self.assertEqual((proof["status"], proof["fail_to_pass"]), ("not_demonstrated", []))
            self.assertIn("output_complete=True", proof["incomplete"][0])

    def test_mandatory_pytest_has_no_supported_comparison(self):
        with tempfile.TemporaryDirectory() as temp:
            ws = Workspace(fixture.create(Path(temp) / "demo"))
            repo = project_fixture(ws, harness=False)
            config = Path(ws.project("reading-room")["config"])
            settings = load(config)
            settings["checks"][0]["argv"] = [sys.executable, "-m", "pytest"]
            save(config, settings)
            chat = ws.create_conversation("reading-room")["id"]
            self.assertIn("pytest coverage comparison is unsupported", regression_preflight(
                ws.engine("reading-room").cfg, repo, repo.head("main")))
            with patch("rockflow.conversation.load_model", return_value=SourceModel()), patch.object(LocalRunner, "run") as runner:
                run = ws.send(chat, "Collapse repeated spaces in title searches.")
            runner.assert_not_called()
            self.assertEqual(run["status"], "blocked")
            self.assertIn("pytest coverage comparison is unsupported", run["error"])
            self.assertNotIn("test_review_tree", run)

    def test_unparseable_identity_and_incomplete_adapter_are_actionable(self):
        listing = "test_title (catalogue.Titles) ... unexpected interleaving\nok\n"
        rows = test_outcomes(listing)
        self.assertEqual(rows, {})
        uncertain = listing.replace("unexpected interleaving", "INFO:catalogue:starting\n  unidentified text")
        self.assertEqual(test_outcomes(uncertain), {})
        self.assertIn("catalogue.Titles.test_title", inventory_diagnostic(listing, rows, 1, True))
        self.assertIn("output_complete=True", inventory_diagnostic(listing, rows, 1, False))
