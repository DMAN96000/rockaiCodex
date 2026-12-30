"""A project-approved unittest harness reads literal search examples in a synthetic catalogue."""
import json
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch
import sys

from example.dashboard import fixture
from rockflow.core import CHECK_OUTPUT_BYTES, Check, Stop, capture_check, load, save
from rockflow.git import GitRepo
from rockflow.workspace import Workspace

SOURCE = "title_matching.json"
CASES = "title_examples.json"
BEFORE = '"literal"'
AFTER = '"words"'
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
            old, new = (AFTER, BEFORE) if revert else (BEFORE, AFTER)
            edits = [dict(path=SOURCE, old=old, new=new)]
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
    app = repo.root / "reading_room/catalogue.py"
    app.write_text("import json\nfrom pathlib import Path\n" + app.read_text().replace(
        "needle = text.strip().lower()", 'mode = json.loads(Path("title_matching.json").read_text())\n'
        '    needle = " ".join(text.lower().split()) if mode == "words" else text.strip().lower()', 1))
    (repo.root / SOURCE).write_text(BEFORE + "\n")
    (repo.root / CASES).write_text("[]\n")
    (repo.root / "tests/test_title_examples.py").write_text(HARNESS)
    repo.git("add", SOURCE, CASES, "reading_room/catalogue.py", "tests/test_title_examples.py")
    repo.git("commit", "-m", "Install trusted catalogue examples harness")
    settings["checks"][0].update(regression_cases=CASES, case_test_class="test_title_examples.TitleExamples",
                                 literal_choices={SOURCE: ["literal", "words"]})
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
                self.assertEqual(run["proof_of_fix"]["status"], "example_demonstrated")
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

    def test_all_128_cases_in_long_output_and_first_case_proves_fix(self):
        class AppendExample(CatalogueModel):
            def complete(self, role, system, ctx):
                reply = super().complete(role, system, ctx)
                if role == "implement" and "edits" in reply:
                    reply["edits"][-1].update(old="]", new=", " + json.dumps(EXAMPLE) + "]")
                return reply

        with tempfile.TemporaryDirectory() as temp:
            ws = Workspace(fixture.create(Path(temp) / "demo"))
            repo = configure_fixture(ws)
            harness = repo.root / "tests/test_title_examples.py"
            harness.write_text(HARNESS + '\nimport atexit\natexit.register(print, "benign details\\n" * 1400)\n')
            previous = [dict(id=f"zzz_catalogue_{i:03d}", input="blue", expected="Blue Moon") for i in range(127)]
            (repo.root / CASES).write_text(json.dumps(previous, indent=1) + "\n")
            repo.git("commit", "-am", "Install 127 synthetic examples and verbose catalogue report")
            chat = ws.create_conversation("reading-room")["id"]
            with patch("rockflow.conversation.load_model", return_value=AppendExample()):
                run = ws.send(chat, "Fix repeated spaces in title searches.")
            self.assertEqual(run["status"], "ready", run.get("error"))
            pair, = run["attempts"][-1]["proof"]["comparisons"]
            for row, expected in ((pair["baseline_with_tests"], "FAIL"), (pair["candidate"], "ok")):
                self.assertTrue(row["inventory_complete"])
                self.assertEqual(len(row["literal_outcomes"]), 128)
                self.assertEqual(row["literal_outcomes"][EXAMPLE["id"]], expected)
                self.assertIn("earlier output omitted", row["output"])
                self.assertNotIn("test_repeat_space", row["output"])
            self.assertEqual(run["proof_of_fix"]["status"], "example_demonstrated")

    def test_output_overflow_produces_explicit_incomplete_evidence(self):
        with tempfile.TemporaryDirectory() as temp:
            result = capture_check((sys.executable, "-c", f"print('x' * {CHECK_OUTPUT_BYTES})"),
                             temp, 10, {})
        self.assertIsNone(result.code)
        self.assertFalse(result.output_complete)
        self.assertIn("evidence is incomplete", result.error)

    def test_silent_loss_and_new_skips_block_at_the_project_entry(self):
        for missing in (False, True):
            with self.subTest(missing=missing), tempfile.TemporaryDirectory() as temp:
                ws = Workspace(fixture.create(Path(temp) / "demo"))
                repo = configure_fixture(ws)
                harness = repo.root / "tests/test_title_examples.py"
                # Two variants of a previously approved synthetic collection exercising a real skip
                # or a suite that collects a different method while reporting the same total.
                class_body = ("    def test_old(self): pass" if not missing else
                              '    if mode == "literal":\n        def test_old(self): pass\n'
                              '    else:\n        def test_other(self): pass')
                if not missing:
                    class_body = '    @unittest.skipIf(mode == "words", "sample unavailable")\n' + class_body
                harness.write_text(HARNESS + '\nmode = json.loads(Path("title_matching.json").read_text())\n'
                                   + 'class Previous(unittest.TestCase):\n' + class_body + '\n')
                repo.git("commit", "-am", "Install synthetic coverage contract")
                chat = ws.create_conversation("reading-room")["id"]
                with patch("rockflow.conversation.load_model", return_value=CatalogueModel()):
                    run = ws.send(chat, "Fix repeated spaces in title searches.")
                self.assertEqual(run["status"], "blocked")
                row = run["attempts"][-1]["checks"][0]
                self.assertEqual(row["code"], 0)
                self.assertIn("Previous.test_old", row["error"])

    def test_unapproved_snapshot_never_invokes_any_check_adapter(self):
        with tempfile.TemporaryDirectory() as temp:
            ws = Workspace(fixture.create(Path(temp) / "demo"))
            repo = configure_fixture(ws)
            base = repo.head("main")
            (repo.root / "catalogue_notes.txt").write_text("fictional catalogue notes\n")
            repo.git("add", "catalogue_notes.txt")
            tree = repo.output("write-tree")
            engine = ws.engine("reading-room")
            record = SimpleNamespace(state={"base": base}, note=Mock())
            engine.runner = Mock()
            registered, = engine.cfg.checks
            custom = Check.parse(dict(name="other", kind="behavioral", argv=["custom-check"]))
            engine.check_ids = {registered.name: "first", custom.name: "other"}
            for check in (registered, custom):
                row = engine._run_check(repo, record, tree, check)
                self.assertFalse(row["runner_invoked"])
                self.assertIsNone(row["code"])
                self.assertIn("outside", row["error"])
            engine.runner.run.assert_not_called()

    def test_reviewed_but_uncollected_required_method_blocks_readiness(self):
        path = "tests/test_catalogue_extra.py"

        class WithExtra(CatalogueModel):
            def complete(self, role, system, ctx):
                reply = super().complete(role, system, ctx)
                if role == "plan" and "paths" in reply:
                    reply["paths"].append(path)
                if role == "implement" and "edits" in reply:
                    reply["edits"].append(dict(path=path, old="", new="import unittest\n"
                        "class Missing:\n    def test_catalogue(self):\n        self.assertEqual(2 + 2, 4)\n"))
                return reply

        with tempfile.TemporaryDirectory() as temp:
            ws = Workspace(fixture.create(Path(temp) / "demo"))
            repo = configure_fixture(ws)
            config = Path(ws.project("reading-room")["config"])
            settings = load(config)
            settings["write"].append(path)
            save(config, settings)
            with patch("rockflow.conversation.load_model", return_value=WithExtra()):
                chat = ws.create_conversation("reading-room")["id"]
                pending = ws.send(chat, "Fix repeated spaces in title searches.")
                self.assertEqual(pending["status"], "needs_input", pending.get("error"))
                self.assertEqual(repo.head("main"), pending["base"])
                run = ws.send(chat, f"Run reviewed tests {pending['id']} {pending['test_review_tree']}")
            self.assertEqual(run["status"], "blocked", run.get("error"))
            self.assertIn("Missing.test_catalogue", run["error"])
            self.assertEqual(run["attempts"][-1]["checks"][0]["code"], 0)

    def test_analysis_then_selected_fix_runs_without_test_selection(self):
        from screenshot_project import answer
        from rockflow.dashboard.view import option_actions

        class Options(CatalogueModel):
            def complete(self, role, system, ctx):
                if role == "intake" and not ctx.get("recommendation_count"):
                    return {"action": "analysis"}
                if role == "intake":
                    return {"action": "followup", "target": "reading-room", "recommendation": 1}
                if role == "analysis":
                    if not ctx["observations"]:
                        return {"inspect": {"reads": [SOURCE, CASES]}}
                    assert ctx["regression_inputs"][0]["case_file"] == CASES
                    report = answer([SOURCE, CASES], "Search uses literal spaces and has no example for repeated spaces.")
                    item = report["items"][0]
                    item.update(title="Fix repeated spaces in title searches", description="Use word matching for title search.",
                                targets=[dict(path=SOURCE, operation="modify", change="Select word matching."),
                                         dict(path=CASES, operation="modify", change="Append a repeated-space example.")],
                                verification=[dict(expectation="A repeated space matches Blue Moon.", required=True)])
                    return report
                reply = super().complete(role, system, ctx)
                if role == "review" and ctx.get("selected_option"):
                    selected = ctx["selected_option"]
                    reply["selection"] = dict(item_id=selected["item_id"], implements_selected=True, unselected=[],
                        verification=[dict(expectation=e, met=True, evidence="The selected example passes on the candidate.")
                                      for e in selected["required_verification"]])
                return reply

        with tempfile.TemporaryDirectory() as temp:
            ws = Workspace(fixture.create(Path(temp) / "demo"))
            repo = configure_fixture(ws)
            chat = ws.create_conversation("reading-room")["id"]
            with patch("rockflow.conversation.load_model", return_value=Options()):
                analyzed = ws.send(chat, "Recommend how to fix repeated spaces in title searches.")
                self.assertEqual(analyzed["status"], "analyzed", analyzed.get("error"))
                button, = option_actions({"run": analyzed, "turn": {}})
                run = ws.send(chat, button["message"], selection=button["selection"])
            self.assertEqual(run["status"], "ready", run.get("error"))
            self.assertEqual(run["proof_of_fix"]["status"], "example_demonstrated")
            self.assertNotIn("approved_test_tree", run)
            self.assertEqual(run["trigger"]["prior_analysis"]["selected_item"]["binding"], button["selection"])
            self.assertEqual(repo.head("main"), run["base"])

    def test_preflight_distinguishes_default_checks_from_the_registered_literal_contract(self):
        with tempfile.TemporaryDirectory() as temp:
            ws = Workspace(fixture.create(Path(temp) / "demo"))
            project = ws.project("reading-room")
            self.assertIn("Ordinary changes do not need one", ws.regression_setup(project))
            configure_fixture(ws)
            self.assertIn("Approved setting changes: " + SOURCE, ws.regression_setup(project))
            config = Path(project["config"])
            settings = load(config)
            settings["checks"][0]["protected_paths"].append(SOURCE)
            save(config, settings)
            self.assertIn("pin an allowed project setting", ws.regression_setup(project))

    def test_applicable_retained_failure_proves_fix_without_adding_a_duplicate(self):
        class ExistingExample(CatalogueModel):
            def complete(self, role, system, ctx):
                reply = super().complete(role, system, ctx)
                if role == "plan" and "paths" in reply:
                    reply["paths"] = [SOURCE]
                if role == "implement" and "edits" in reply:
                    reply["edits"] = reply["edits"][:1]
                return reply

        for retained in (False, True):
            with self.subTest(retained=retained), tempfile.TemporaryDirectory() as temp:
                ws = Workspace(fixture.create(Path(temp) / "demo"))
                repo = configure_fixture(ws)
                if retained:
                    (repo.root / CASES).write_text(json.dumps([EXAMPLE]) + "\n")
                    repo.git("commit", "-am", "Install previously accepted title example")
                chat = ws.create_conversation("reading-room")["id"]
                with patch("rockflow.conversation.load_model", return_value=ExistingExample()):
                    run = ws.send(chat, "Fix repeated spaces in title searches.")
                if retained:
                    self.assertEqual(run["status"], "ready", run.get("error"))
                    self.assertEqual(run["proof_of_fix"]["status"], "example_demonstrated")
                else:
                    self.assertEqual(run["status"], "blocked")
                    self.assertEqual(run["verification"], "unverified_fix")
                    self.assertNotIn("commit", run)
                self.assertNotIn("approved_test_tree", run)

    def test_missing_case_triggers_a_scoped_replan_and_rerun(self):
        class MissingCase(CatalogueModel):
            def complete(self, role, system, ctx):
                reply = super().complete(role, system, ctx)
                if role == "plan" and "paths" in reply and not ctx.get("previous_plan"):
                    reply["paths"] = [SOURCE]
                if role == "implement" and "edits" in reply:
                    if CASES in ctx["plan"]["paths"]:
                        reply["edits"] = reply["edits"][1:]
                    elif (ctx.get("feedback") or {}).get("regression_evidence"):
                        return {"replan": "Add the registered catalogue case file to the plan."}
                    else:
                        reply["edits"] = reply["edits"][:1]
                return reply

        with tempfile.TemporaryDirectory() as temp:
            ws = Workspace(fixture.create(Path(temp) / "demo"))
            repo = configure_fixture(ws)
            config = Path(ws.project("reading-room")["config"])
            save(config, dict(load(config), corrections=1))
            chat = ws.create_conversation("reading-room")["id"]
            with patch("rockflow.conversation.load_model", return_value=MissingCase()):
                run = ws.send(chat, "Fix repeated spaces in title searches.")
            self.assertEqual(run["status"], "ready", run.get("error"))
            first, second = run["attempts"]
            self.assertNotEqual(first["checks"][0]["tree"], second["checks"][0]["tree"])
            self.assertEqual(first["proof"]["status"], "not_demonstrated")
            self.assertEqual(second["proof"]["status"], "example_demonstrated")
            self.assertNotIn("approved_test_tree", run)
            self.assertEqual(repo.head("main"), run["base"])

    def test_known_fixture_is_part_of_the_baseline_and_protected_at_planning(self):
        path = "tests/catalogue_labels.txt"

        class ChangeFixture(CatalogueModel):
            def complete(self, role, system, ctx):
                reply = super().complete(role, system, ctx)
                if role == "plan" and "paths" in reply:
                    reply["paths"].append(path)
                if role == "implement" and "edits" in reply:
                    reply["edits"].append(dict(path=path, old="alpha, beta", new="alpha"))
                return reply

        with tempfile.TemporaryDirectory() as temp:
            ws = Workspace(fixture.create(Path(temp) / "demo"))
            repo = configure_fixture(ws)
            (repo.root / path).write_text("alpha, beta\n")
            repo.git("add", path)
            repo.git("commit", "-m", "Install a synthetic catalogue fixture")
            config = Path(ws.project("reading-room")["config"])
            settings = load(config)
            settings["write"].append(path)
            save(config, settings)
            chat = ws.create_conversation("reading-room")["id"]
            with patch("rockflow.conversation.load_model", return_value=ChangeFixture()):
                run = ws.send(chat, "Fix repeated spaces in title searches.")
            self.assertEqual(run["status"], "blocked", run.get("error"))
            self.assertIn("protected", run["error"])
            from rockflow.verification import changed_baseline_assets
            check, = ws.engine("reading-room").cfg.checks
            self.assertEqual(changed_baseline_assets(check, repo.entries(run["base"]), [SOURCE, CASES, path]), [path])
            self.assertEqual(run["attempts"], [])
