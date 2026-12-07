"""A project-approved unittest harness reads literal search examples in a synthetic catalogue."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from example.dashboard import fixture
from rockflow.core import Stop, load, save
from rockflow.git import GitRepo
from rockflow.workspace import Workspace

SOURCE = "reading_room/catalogue.py"
CASES = "title_examples.json"
BEFORE = "needle = text.strip().lower()"
AFTER = 'needle = " ".join(text.lower().split())'
EXAMPLE = dict(id="repeat_space", input="blue  moon", expected="Blue Moon")
HARNESS = '''import json
from pathlib import Path
import unittest
from reading_room.catalogue import Book, search_titles


def title_case(row):
    def check(self):
        matches = search_titles([Book("Blue Moon", [])], row["input"])
        self.assertEqual(", ".join(book.title for book in matches), row["expected"])
    return check


class TitleExamples(unittest.TestCase):
    pass


for row in json.loads(Path("title_examples.json").read_text()):
    setattr(TitleExamples, "test_" + row["id"], title_case(row))
'''


class CatalogueModel:
    label = "scripted catalogue"

    def for_model(self, entry):
        return self

    def complete(self, role, system, ctx):
        revert = "single space" in ctx.get("request", "")
        if role == "intake":
            return {"action": "change", "target": "reading-room"}
        if role in ("plan", "implement") and not ctx["observations"]:
            return {"inspect": {"reads": [SOURCE, CASES, "tests/test_title_examples.py"]}}
        if role == "plan":
            assert ctx["checks"][0]["regression_cases"] == CASES
            return dict(summary="Handle repeated spaces in title searches", steps=["Exercise the existing search."],
                        paths=[SOURCE] if revert else [SOURCE, CASES], checks=[])
        if role == "implement":
            # Match the title function specifically; the author search has a similar line.
            old, new = (AFTER, BEFORE) if revert else (BEFORE, AFTER)
            edits = [dict(path=SOURCE, old=old + "\n    return [book for book in books if needle",
                          new=new + "\n    return [book for book in books if needle")]
            if not revert:
                edits.append(dict(path=CASES, old="[]", new=json.dumps([EXAMPLE])))
            return dict(summary="Update title matching", edits=edits)
        if role == "review":
            return dict(verdict="pass", summary="Title search and its literal case agree.", findings=[])
        raise AssertionError(role)


def configure_fixture(ws):
    config = Path(ws.project("reading-room")["config"])
    settings = load(config)
    repo = GitRepo(config.parent / "reading-room")
    (repo.root / CASES).write_text("[]\n")
    (repo.root / "tests/test_title_examples.py").write_text(HARNESS)
    repo.git("add", CASES, "tests/test_title_examples.py")
    repo.git("commit", "-m", "Install trusted catalogue examples harness")
    settings["checks"][0].update(regression_cases=CASES, case_test_class="test_title_examples.TitleExamples")
    settings["checks"][0]["argv"].append("-v")
    settings["checks"][0]["protected_paths"].append("tests/test_title_examples.py")
    settings.update(write=[SOURCE, CASES], corrections=0)
    save(config, settings)
    return repo


class LiteralRegressionTests(unittest.TestCase):
    def test_automatic_comparison_and_future_candidate_rerun(self):
        with tempfile.TemporaryDirectory() as temp:
            ws = Workspace(fixture.create(Path(temp) / "demo"))
            repo = configure_fixture(ws)
            original = repo.head("main")
            with patch("rockflow.conversation.load_model", return_value=CatalogueModel()):
                chat = ws.create_conversation("reading-room")["id"]
                run = ws.send(chat, "Fix repeated spaces in title searches.")
                self.assertEqual(run["status"], "ready", run.get("error"))
                self.assertEqual(repo.head("main"), original)
                self.assertNotIn("approved_test_tree", run)
                pair, = run["attempts"][-1]["proof"]["comparisons"]
                self.assertEqual((pair["baseline_with_tests"]["code"], pair["candidate"]["code"]), (1, 0))
                self.assertEqual(pair["candidate"]["tree"], run["candidate_tree"])
                self.assertEqual(run["proof_of_fix"]["status"], "demonstrated")
                with self.assertRaises(Stop):
                    ws.engine("pantry-planner").status(run["id"])
                ws.accept("reading-room", run["id"], run["commit"])
                other = ws.create_conversation("reading-room")["id"]
                broken = ws.send(other, "Change title matching back to single space.")
                self.assertEqual(broken["status"], "blocked")
                failed = broken["attempts"][-1]["checks"][0]
                self.assertEqual(failed["code"], 1)
                self.assertEqual(failed["literal_outcomes"], {"repeat_space": "FAIL"})
                self.assertIn("test_repeat_space", failed["output"])
                self.assertNotEqual(failed["tree"], pair["candidate"]["tree"])
                self.assertEqual(repo.head("main"), run["commit"])

    def test_unobserved_and_skipped_examples_block_a_green_suite(self):
        for skip, expected in ((False, "unobserved"), (True, "skipped")):
            with self.subTest(skip=skip), tempfile.TemporaryDirectory() as temp:
                ws = Workspace(fixture.create(Path(temp) / "demo"))
                repo = configure_fixture(ws)
                harness = repo.root / "tests/test_title_examples.py"
                change = ('        self.skipTest("sample unavailable")' if skip else '        return')
                harness.write_text(HARNESS.replace("        matches = ", change + "\n        matches = ")
                                   if skip else HARNESS.replace('"test_" + row["id"]', '"test_other"'))
                repo.git("commit", "-am", "Install synthetic incomplete harness")
                chat = ws.create_conversation("reading-room")["id"]
                with patch("rockflow.conversation.load_model", return_value=CatalogueModel()):
                    run = ws.send(chat, "Fix repeated spaces in title searches.")
                self.assertEqual(run["status"], "blocked")
                row = run["attempts"][-1]["checks"][0]
                self.assertEqual(row["code"], 0)
                self.assertTrue(row["literal_outcomes"]["repeat_space"].startswith(expected))
                self.assertIn("Missing passing evidence", row["error"])
                self.assertNotIn("proof_of_fix", run)

    def test_invalid_literal_proposal_never_reaches_candidate_check(self):
        class InvalidCase(CatalogueModel):
            def complete(self, role, system, ctx):
                reply = super().complete(role, system, ctx)
                if role == "implement" and "edits" in reply:
                    reply["edits"][-1]["new"] = '[{"id":"missing_expected","input":"sample"}]'
                return reply

        with tempfile.TemporaryDirectory() as temp:
            ws = Workspace(fixture.create(Path(temp) / "demo"))
            repo = configure_fixture(ws)
            chat = ws.create_conversation("reading-room")["id"]
            with patch("rockflow.conversation.load_model", return_value=InvalidCase()):
                run = ws.send(chat, "Fix repeated spaces in title searches.")
            self.assertEqual(run["status"], "blocked")
            self.assertIn("expected string", run["error"])
            events = (Path(run["checkout"]).parent / "events.jsonl").read_text().splitlines()
            revisions = [event["tree"] for event in map(json.loads, events) if event["stage"] == "check_start"]
            self.assertEqual(revisions, [repo.head("main")])

    def test_correction_cannot_drop_its_failing_example(self):
        class DropsCase(CatalogueModel):
            def complete(self, role, system, ctx):
                reply = super().complete(role, system, ctx)
                if role == "implement" and "edits" in reply:
                    if ctx.get("feedback"):
                        reply["edits"][-1].update(old=json.dumps([EXAMPLE]), new="[]")
                    else:
                        reply["edits"] = reply["edits"][-1:]  # Add the failing case before the fix.
                return reply

        with tempfile.TemporaryDirectory() as temp:
            ws = Workspace(fixture.create(Path(temp) / "demo"))
            configure_fixture(ws)
            config = Path(ws.project("reading-room")["config"])
            save(config, dict(load(config), corrections=1))
            chat = ws.create_conversation("reading-room")["id"]
            with patch("rockflow.conversation.load_model", return_value=DropsCase()):
                run = ws.send(chat, "Fix repeated spaces in title searches.")
            self.assertEqual(run["status"], "blocked")
            self.assertIn("dropped or changed", run["error"])
            self.assertEqual(run["attempts"][0]["checks"][0]["literal_outcomes"]["repeat_space"], "FAIL")
            self.assertNotIn("checks", run["attempts"][-1])
