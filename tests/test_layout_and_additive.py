"""Changes that keep or add behavior, verified by what the page displays on both versions.

A fictional task board shows a table of tasks and an Export button. Pressing Export reports how many tasks were
exported. The project owns a small stand-in browser (tests/page_driver.py) and one fixture (tests/fixtures/
board_tasks.json), and registers no example file. Each case is compared by running the same declared UI check with the
same fixture on the original and on the candidate:

- moving the button: one check declared "original": "moved" finds the button on both versions, reports where it
  sits, presses it and reports what was displayed just before and just after. It shows that the same button moved and
  that pressing it still gives the same result. Where it sits, a separate check with the same label, or a check that
  reads something pressing it does not change does not show that: the candidate and its patch are kept, Accept is held
  back, and what is missing is said;
- a new button: declared "original": "absent", so the original's check must run and report it missing;
- relabeling: wording such as "layout only" or "add" never weakens what a patch that changes behavior must show:
  a patch that changes existing code, rather than only adding new code next to it, needs a result observed on both
  versions. An insertion into existing code, such as [1:] in len(tasks), changes it.

Model replies are scripted. Git, the unittest runs, approvals and acceptance are real and stay in a temporary folder.
"""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from example.dashboard.fixture import MODELS
from rockflow import ui_observations
from rockflow.core import Stop, load, save
from rockflow.git import GitRepo
from rockflow.onboarding import regression_check
from rockflow.workspace import Workspace, task_status
from test_verification_workflow import approval

SOURCE = "board.py"
DRIVER = "tests/page_driver.py"
FIXTURE = "tests/fixtures/board_tasks.json"
EXISTING = "tests/test_board.py"
ADDED = "tests/test_export.py"
TASKS = [{"title": "Prune the apple trees"}, {"title": "Mulch the beds"}, {"title": "Mend the gate"}]
APP = '''"""The task board of a fictional orchard, as the page a browser is sent."""
import html


def page(tasks, query=None):
    """The board for one request. query holds a pressed button, such as {"export": "1"}."""
    query = query or {}
    rows = "".join('<tr class="task"><td>%s</td></tr>' % html.escape(task["title"]) for task in tasks)
    status = '<p id="status">Exported %d tasks</p>' % len(tasks) if query.get("export") else ""
    button = '<button name="export">Export</button>'
    return "<h1>Tasks</h1>" + '<table id="tasks">' + rows + "</table>" + button + status
'''
# The button above the table. What pressing it does is the same line of code, untouched.
MOVED = APP.replace('''"<h1>Tasks</h1>" + '<table id="tasks">' + rows + "</table>" + button + status''',
                    '''"<h1>Tasks</h1>" + button + '<table id="tasks">' + rows + "</table>" + status''')
# Moved, and pressing it now reports something else.
MOVED_AND_CHANGED = MOVED.replace("Exported %d tasks", "%d tasks exported")
# A board that never had the button.
BARE = APP.replace(''' + button + status''', "").replace(
    '''    status = '<p id="status">Exported %d tasks</p>' % len(tasks) if query.get("export") else ""
    button = '<button name="export">Export</button>'
''', "")
DRIVER_TEXT = '''"""A stand-in browser: it reads the page, presses a button and reads what is displayed."""
import atexit
from html.parser import HTMLParser
import json
import sys


class MissingControl(LookupError):
    pass


class _Page(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.order, self.buttons, self.status = [], [], ""
        self._in_status = False
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "button":
            self.buttons.append(attrs.get("name"))
            self.order.append("button:" + attrs.get("name", ""))
        elif tag == "table":
            self.order.append("table")
        elif tag == "p" and attrs.get("id") == "status":
            self._in_status = True

    def handle_endtag(self, tag):
        if tag == "p":
            self._in_status = False

    def handle_data(self, data):
        if self._in_status:
            self.status += data


class Browser:
    def __init__(self, render, data):
        self.render, self.data = render, data
        self.page = _Page(render(data))

    def press(self, name):
        if name not in self.page.buttons:
            raise MissingControl("The page has no %s button" % name)
        self.page = _Page(self.render(self.data, {name: "1"}))


_OBSERVED = []


def report(test, status="displayed", displayed=None):
    """Tell RockFlow what the page displayed in this test. Written once, when the test process ends."""
    _OBSERVED.append({"test": ".".join(test.id().split(".")[-2:]), "status": status, "displayed": displayed})


@atexit.register
def _write():
    for row in _OBSERVED:
        sys.__stdout__.write("ROCKFLOW_UI_OBSERVATION " + json.dumps(row) + "\\n")
    sys.__stdout__.flush()
'''
EXISTING_TEST = ("import unittest\n\nimport board\n\n\nclass Board(unittest.TestCase):\n"
                 "    def test_title(self):\n        self.assertIn('<h1>Tasks</h1>', board.page([]))\n")
WHERE = "Export.test_export_sits_above_the_table"
PRESS = "Export.test_pressing_export_reports_the_tasks"
PLACEMENT = '''    def test_export_sits_above_the_table(self):
        page = page_driver.Browser(board.page, TASKS)
        displayed = {"order": page.page.order}
        page_driver.report(self, displayed=displayed)
        self.assertEqual(displayed, ROCKFLOW_UI_OBSERVATIONS["%s"]["expected"])
''' % WHERE
ACTION = '''    def test_pressing_export_reports_the_tasks(self):
        page = page_driver.Browser(board.page, TASKS)
        try:
            page.press("export")
        except page_driver.MissingControl as missing:
            page_driver.report(self, "missing_control")
            self.fail(str(missing))
        displayed = {"status": page.page.status}
        page_driver.report(self, displayed=displayed)
        self.assertEqual(displayed, ROCKFLOW_UI_OBSERVATIONS["%s"]["expected"])
''' % PRESS
ABOVE = {"order": ["button:export", "table"]}
EXPORTED = {"status": "Exported 3 tasks"}
# The moved button, checked by one test: where it sits, then what pressing it displays, just before and just after.
MOVE = "Export.test_export_moves_and_still_exports"
MOVE_CHECK = '''    def test_export_moves_and_still_exports(self):
        page = page_driver.Browser(board.page, TASKS)
        location = page.page.order
        before = {"status": page.page.status}
        try:
            page.press("export")
        except page_driver.MissingControl as missing:
            page_driver.report(self, "missing_control")
            self.fail(str(missing))
        result = {"status": page.page.status}
        page_driver.report(self, displayed={"location": location, "before_action": before, "result": result})
        self.assertEqual({"location": location, "result": result}, ROCKFLOW_UI_OBSERVATIONS["%s"]["expected"])
''' % MOVE
MOVED_TO = {"location": ["button:export", "table"], "result": EXPORTED}
# The same check, but what it reports as the result is the task table, which pressing the button does not change.
READS_TABLE = MOVE_CHECK.replace('{"status": page.page.status}', '{"table": "shown" if "table" in page.page.order else "missing"}')
# Another control, the task table, whose result both versions display the same.
SHOWN = "Export.test_the_table_lists_the_tasks"
TABLE = '''    def test_the_table_lists_the_tasks(self):
        page = page_driver.Browser(board.page, TASKS)
        displayed = {"table": "shown" if "table" in page.page.order else "missing"}
        page_driver.report(self, displayed=displayed)
        self.assertEqual(displayed, ROCKFLOW_UI_OBSERVATIONS["%s"]["expected"])
''' % SHOWN
# A new test that passes on both versions and says nothing about the Export button.
UNRELATED = ("import unittest\n\nimport board\n\n\nclass Title(unittest.TestCase):\n"
             "    def test_title_is_still_shown(self):\n        self.assertIn('<h1>Tasks</h1>', board.page([]))\n")


def declared(name, expected, action, original=None, control="Export"):
    row = dict(fixture=FIXTURE, control=control, action=action, expected=expected)
    return {name: dict(row, original=original) if original else row}


def ui_test(declarations, methods, header=""):
    return ("import json\nfrom pathlib import Path\nimport shutil\nimport unittest\n\nimport board\nimport page_driver\n"
            + header + "\nROCKFLOW_UI_OBSERVATIONS = " + json.dumps(declarations, indent=4) + "\n"
            'TASKS = json.loads((Path(__file__).parent / "fixtures" / "board_tasks.json").read_text())\n\n\n'
            "class Export(unittest.TestCase):\n" + "\n".join(methods))


def moved_test(expected=MOVED_TO, method=MOVE_CHECK):
    """One check of the moved button: the same button moves, and pressing it gives the same result."""
    return ui_test(declared(MOVE, expected, "press Export", "moved"), [method])


def move_test(action_original="same", action_expected=EXPORTED):
    """Where the button sits, which this change alters, and what pressing it does, which it keeps."""
    return ui_test(dict(declared(WHERE, ABOVE, "read where it sits"),
                        **declared(PRESS, action_expected, "press Export", action_original)), [PLACEMENT, ACTION])


def edit(old, new, path=SOURCE):
    return dict(path=path, old=old, new=new)


def added(text, path=ADDED):
    return dict(path=path, old="", new=text)


class Model:
    """A scripted implementer: `rounds` holds the edits of each implementation call, the last one repeating."""
    label = "scripted board change"

    def __init__(self, rounds):
        self.rounds, self.implement_calls, self.reviewed, self.feedback = rounds, 0, [], []

    def for_model(self, entry):
        return self

    def complete(self, role, system, ctx):
        if role == "intake":
            return {"action": "change", "target": "board"}
        if role in ("plan", "implement") and not ctx["observations"]:
            return {"inspect": {"reads": [SOURCE, DRIVER]}}
        if role == "plan":
            return dict(summary="Change the board", steps=["Edit the board and check the page."],
                        paths=sorted({e["path"] for edits in self.rounds for e in edits} | {SOURCE}), checks=[])
        if role == "implement":
            self.feedback.append(ctx.get("feedback"))
            edits = self.rounds[min(self.implement_calls, len(self.rounds) - 1)]
            self.implement_calls += 1
            return dict(summary="Change the board", edits=[dict(e) for e in edits])
        if role == "review":
            self.reviewed.append(ctx)
            return dict(verdict="pass", findings=[], summary="The change matches the request.")
        raise AssertionError(role)


class Board(unittest.TestCase):
    app = APP

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        project = root / "board"
        files = {SOURCE: self.app, DRIVER: DRIVER_TEXT, FIXTURE: json.dumps(TASKS, indent=1) + "\n",
                 EXISTING: EXISTING_TEST}
        for name, content in files.items():
            (project / name).parent.mkdir(parents=True, exist_ok=True)
            (project / name).write_text(content)
        self.repo = GitRepo(project)
        self.repo.init("main")
        self.repo.git("config", "user.name", "Fictional board author")
        self.repo.git("config", "user.email", "board@example.invalid")
        self.repo.git("add", ".")
        self.repo.git("commit", "-m", "A fictional task board")
        self.base = self.repo.head("main")
        check = regression_check(sys.executable, "unittest", sorted(files), [EXISTING])
        config = root / "board.json"
        save(config, {"repo": "board", "storage": "runs", "base": "main", "read": ["*"],
                      "write": [SOURCE, "tests/*.py", "tests/fixtures/*.json"], "adapter": "workflow_apps:AppModel",
                      "checks": [check]})
        self.ws = Workspace(root / "home")
        save(self.ws.home / "projects.json", {"projects": [dict(id="board", name="board", config=str(config))]})
        save(self.ws.home / "models.json", MODELS)
        self.assertFalse(self.ws.evidence_setup(self.ws.project("board"))["ready"])  # No registered example file.

    def run_request(self, request, *rounds):
        """The run after the operator approved its diff, or where it stopped before any approval."""
        self.model = Model([list(edits) for edits in rounds])
        self.chat = self.ws.create_conversation("board")["id"]
        with patch("rockflow.conversation.load_model", return_value=self.model):
            self.pending = self.ws.send(self.chat, request)
            if self.pending["status"] != "needs_input":
                return self.pending
            self.assertTrue(self.pending.get("test_review_tree"), self.pending.get("question"))
            self.assertEqual(self.repo.head("main"), self.base)
            return self.ws.send(self.chat, approval(self.pending))

    def rows(self, run):
        return {label.split("::")[-1]: row for label, row in run["proof_of_fix"]["ui_behavior"]["observations"].items()}

    def assert_blocked(self, run, code, issue, *shown):
        self.assertEqual((run["status"], run["failure_category"]), ("blocked", "verification"), run.get("error"))
        proof = run["proof_of_fix"]
        self.assertEqual((proof["status"], proof["reason_code"]), ("not_demonstrated", code))
        self.assertEqual(proof["ui_behavior"]["blocker"]["issue"], issue)
        self.assertIn("To correct: " + ui_observations.CORRECTIONS[issue], run["error"])
        for text in shown:
            self.assertIn(text, run["error"])
        self.assertNotIn("commit", run)
        self.assertFalse(self.ws.acceptance("board", run["id"])["eligible"])
        self.assertEqual(self.repo.head("main"), self.base)
        return proof

    def assert_held(self, run, *shown):
        """Kept with its exact patch, never acceptable, and the operator is told what is missing."""
        self.assertEqual(run["status"], "ready", run.get("error"))
        proof = run["proof_of_fix"]
        self.assertEqual((proof["status"], proof["reason_code"]), ("manual_preview", "ui_move_unproven"))
        for text in shown + ("Accept is held back", "To correct: " + ui_observations.CORRECTIONS["move_unproven"]):
            self.assertIn(text, proof["reason"])
        patch = self.ws.candidate_patch("board", run["id"])
        self.assertEqual((patch["state"], patch["tree"]), ("changes", run["candidate_tree"]))
        self.assertEqual(patch["diff"], self.repo.diff("--src-prefix=a/", "--dst-prefix=b/", "--unified=3",
                                                       self.base, run["candidate_tree"], complete=True))
        preview = self.ws.acceptance("board", run["id"], include_diff=True)
        self.assertFalse(preview["eligible"])
        self.assertIn("manual_preview", [blocker["code"] for blocker in preview["blockers"]])
        self.assertTrue(any("no declared check showed that operating it still does what it did" in step
                            for step in preview["manual_preview"]["checklist"]), preview["manual_preview"])
        with self.assertRaises(Stop):
            self.ws.accept("board", run["id"], run["commit"])
        self.assertEqual(self.repo.head("main"), self.base)
        self.assertEqual(len(self.model.reviewed), 1)  # Reviewed: the hold is about evidence, not the review.
        return proof

    def assert_accepted(self, run, source):
        self.assertEqual(run["status"], "ready", run.get("error"))
        preview = self.ws.acceptance("board", run["id"], include_diff=True)
        self.assertTrue(preview["eligible"], preview.get("reason"))
        self.assertEqual(self.repo.head("main"), self.base)  # Nothing moves before the separate Accept.
        self.ws.accept("board", run["id"], run["commit"], preview_id=preview["preview_id"])
        self.assertEqual(self.repo.head("main"), run["commit"])
        self.assertEqual((self.repo.root / SOURCE).read_text(), source)


class MovedButton(Board):
    REQUEST = "Move the Export button above the task table. Pressing it should do exactly what it does now."

    def test_a_move_reaches_the_checks_and_review_without_a_made_up_call_example(self):
        """The move stopped before any check for want of a registered example. RockFlow asks once for a check that
        observes it, and one declared check shows the same button moved and still does what it did."""
        run = self.run_request(self.REQUEST, [edit(APP, MOVED)], [added(moved_test())])
        self.assertEqual(self.model.implement_calls, 2)
        asked = self.model.feedback[1]["regression_evidence"]
        self.assertIn("No test in this candidate observes the change", asked)
        self.assertIn('"original": "moved"', asked)
        self.assertNotIn("before-and-after case in", asked)  # No literal direct-call example is asked for.
        # Before approval the operator is told what the check compares.
        self.assertIn("declared as a control this change moves", self.pending["question"])
        self.assertNotIn("cannot be accepted", self.pending["question"])
        self.assertNotIn("requested_calls", self.pending["evidence_plan"])
        self.assertEqual(run["status"], "ready", run.get("error"))
        proof = run["proof_of_fix"]
        self.assertEqual((proof["status"], proof["reason_code"]), ("ui_behavior_demonstrated", "ui_control_moved"))
        row = self.rows(run)[MOVE]
        self.assertEqual((row["outcome"], row["original"]), ("moved", "moved"))
        self.assertEqual(row["baseline"]["displayed"], {"location": ["table", "button:export"],
                                                        "before_action": {"status": ""}, "result": EXPORTED})
        self.assertEqual(row["candidate"]["displayed"], dict(MOVED_TO, before_action={"status": ""}))
        self.assertIn("both then display the same", proof["reason"])
        self.assertEqual(proof["ui_behavior"]["move"], {"status": "verified", "controls": ["export"]})
        # One fixture, the project's own, the same file on both versions.
        blob = self.repo.output("rev-parse", self.base + ":" + FIXTURE)
        self.assertEqual((row["fixture"]["blob"], row["fixture"]["origin"]), (blob, "project"))
        self.assertEqual(run["attempts"][-1]["checks"][0]["code"], 0)
        self.assertEqual(len(self.model.reviewed), 1)
        self.assertEqual(self.model.reviewed[0]["proof_of_fix"]["status"], "ui_behavior_demonstrated")
        self.assert_accepted(run, MOVED)

    def test_a_move_without_any_check_stops_and_says_what_to_add(self):
        run = self.run_request(self.REQUEST, [edit(APP, MOVED)], [])
        self.assertEqual(self.model.implement_calls, 2)  # Asked once, not again.
        self.assertEqual((run["status"], run["verification"]), ("blocked", "unverified_fix"), run.get("error"))
        self.assertEqual(run["evidence_blocker"]["code"], "observing_test_not_supplied")
        self.assertIn("no test in the candidate observes this change", run["error"])
        self.assertIn('"original": "moved" for a control that moves', run["error"])
        self.assertEqual(self.model.reviewed, [])
        status = task_status(self.ws.view(self.chat)["turns"][-1])
        self.assertEqual((status["key"], status["continuable"]), ("stopped", True))  # A model can answer differently.
        self.assertEqual(self.repo.head("main"), self.base)

    def test_a_check_that_only_shows_what_stayed_the_same_shows_no_change(self):
        same = ui_test(declared(PRESS, EXPORTED, "press Export", "same"), [ACTION])
        run = self.run_request(self.REQUEST, [edit(APP, MOVED), added(same)])
        self.assert_blocked(run, "ui_nothing_changed", "nothing_changed", "none shows what this change alters")
        self.assertEqual(self.rows(run)[PRESS]["outcome"], "kept")
        self.assertTrue(run["error"].startswith("Fix unverified. "))

    def test_where_it_sits_alone_does_not_show_that_it_still_works(self):
        """Astra's case: only the button's placement was checked. Kept with its patch; Accept held back."""
        placement = ui_test(declared(WHERE, ABOVE, "read where it sits"), [PLACEMENT])
        for request in (self.REQUEST, Relabeled.WORDINGS[1]):  # With or without words about keeping its action.
            with self.subTest(request=request):
                run = self.run_request(request, [edit(APP, MOVED), added(placement)])
                self.assert_held(run, "no declared check shows that the control that moved still does what it did")
                self.assertEqual(self.rows(run)[WHERE]["outcome"], "demonstrated")  # The move itself was shown.
                self.assertEqual(run["proof_of_fix"]["ui_behavior"]["move"]["controls"], ["Export"])

    def test_a_matching_label_or_an_unrelated_table_does_not_show_that_it_still_works(self):
        """Separate checks prove nothing about the button that moved, even when one presses a button labeled
        Export or reads the task table under the label Export, and whatever their results."""
        cases = {
            "a separate check of a button with the same label": move_test(),
            "the task table, declared under the button's label": ui_test(dict(
                declared(WHERE, ABOVE, "read where it sits"),
                **declared(SHOWN, {"table": "shown"}, "read the table", "same", control="Export")), [PLACEMENT, TABLE]),
            "the task table, under its own label": ui_test(dict(
                declared(WHERE, ABOVE, "read where it sits"),
                **declared(SHOWN, {"table": "shown"}, "read the table", "same", control="Task table")), [PLACEMENT, TABLE]),
        }
        for case, test in cases.items():
            with self.subTest(case=case):
                run = self.run_request(self.REQUEST, [edit(APP, MOVED), added(test)])
                self.assert_held(run, "a result read by another check with the same label does not show it")
                self.assertIn("kept", {row["outcome"] for row in self.rows(run).values()})

    def test_a_moved_check_that_reads_what_pressing_does_not_change_does_not_establish_the_result(self):
        """The one check finds and presses the button, but what it reports is the task table, which reads the
        same before and after the press: it does not show what pressing the button does."""
        run = self.run_request(self.REQUEST, [edit(APP, MOVED),
                                              added(moved_test(dict(MOVED_TO, result={"table": "shown"}), READS_TABLE))])
        self.assert_held(run, "both before and after Export (press Export)", "does not show what operating Export does")
        row = self.rows(run)[MOVE]
        self.assertEqual(row["outcome"], "click_unproven")
        self.assertEqual(row["candidate"]["displayed"]["before_action"], row["candidate"]["displayed"]["result"])

    def test_a_moved_check_shows_a_changed_action_and_a_move_that_did_not_happen(self):
        """Contradictions stop the candidate: pressing it now reports something else, or it never moved."""
        changed = dict(MOVED_TO, result={"status": "3 tasks exported"})
        run = self.run_request(self.REQUEST, [edit(APP, MOVED_AND_CHANGED), added(moved_test(changed))])
        self.assert_blocked(run, "ui_not_kept", "changed_kept", "this patch changes what operating it does")
        stayed = dict(MOVED_TO, location=["table", "button:export"])
        still = APP.replace("The board for one request.", "The board for one request, as before.")
        run = self.run_request(self.REQUEST, [edit(APP, still), added(moved_test(stayed))])
        self.assert_blocked(run, "ui_not_moved", "not_moved", "this check shows no move")


class Relabeled(Board):
    """The same patch, worded three ways. It moves the button and changes what pressing it reports."""
    WORDINGS = ("Move the Export button above the task table. Pressing it should do exactly what it does now.",
                "Layout only: move the Export button above the task table.",
                "Add an Export shortcut above the task table, in place of the one below it.")

    def test_a_declared_unchanged_action_that_changed_stops_whatever_the_wording(self):
        changed = {"status": "3 tasks exported"}
        for request in self.WORDINGS:
            with self.subTest(request=request):
                run = self.run_request(request, [edit(APP, MOVED_AND_CHANGED), added(move_test("same", changed))])
                self.assert_blocked(run, "ui_not_kept", "changed_kept", "this patch changes that behavior")
                self.assertEqual(self.rows(run)[PRESS]["baseline"]["displayed"], EXPORTED)
                self.assertEqual(len(self.model.reviewed), 1)  # Reviewed, and still not a candidate.

    def test_a_moved_control_whose_action_changed_stops_whatever_the_wording(self):
        changed = dict(MOVED_TO, result={"status": "3 tasks exported"})
        for request in self.WORDINGS:
            with self.subTest(request=request):
                run = self.run_request(request, [edit(APP, MOVED_AND_CHANGED), added(moved_test(changed))])
                self.assert_blocked(run, "ui_not_kept", "changed_kept", "this patch changes what operating it does")

    def test_an_existing_control_declared_new_is_not_new_whatever_the_wording(self):
        changed = {"status": "3 tasks exported"}
        for request in self.WORDINGS:
            with self.subTest(request=request):
                run = self.run_request(request, [edit(APP, MOVED_AND_CHANGED), added(move_test("absent", changed))])
                self.assert_blocked(run, "ui_not_absent", "not_new", "the original already has it")

    def test_layout_wording_does_not_waive_the_comparison_a_rewrite_of_code_needs(self):
        """No check at all: worded plainly, as layout or as an addition, the rewrite of existing code must show
        what it changes."""
        for request in self.WORDINGS:
            with self.subTest(request=request):
                run = self.run_request(request, [edit(APP, MOVED_AND_CHANGED)], [])
                self.assertEqual((run["status"], run["verification"]), ("blocked", "unverified_fix"), run.get("error"))
                self.assertEqual(run["evidence_blocker"]["code"], "observing_test_not_supplied")
                self.assertNotIn("test_review_tree", run)
                self.assertEqual(self.model.reviewed, [])


class AddedInPlace(Board):
    """Astra's case: an "Export shortcut" added in place of the existing button, and pressing it now reports
    something else. The request says "add"; the patch replaces the existing button's code."""
    REQUEST = Relabeled.WORDINGS[2]

    def assert_held(self, run):
        self.assertEqual((run["status"], run["failure_category"], run["verification"]),
                         ("blocked", "verification", "unverified_fix"), run.get("error"))
        self.assertIn("worded as an addition, but the candidate changes existing code in board.py", run["error"])
        self.assertNotIn("commit", run)
        self.assertFalse(self.ws.acceptance("board", run["id"])["eligible"])
        self.assertEqual(self.repo.head("main"), self.base)

    def test_without_any_check_it_stays_blocked(self):
        run = self.run_request(self.REQUEST, [edit(APP, MOVED_AND_CHANGED)], [])
        self.assert_held(run)
        self.assertEqual(run["evidence_blocker"]["code"], "observing_test_not_supplied")
        self.assertEqual(self.model.implement_calls, 2)  # Asked once for a check that observes the change.
        self.assertNotIn("test_review_tree", run)
        self.assertEqual(self.model.reviewed, [])

    def test_a_new_unrelated_passing_test_is_not_evidence_for_it(self):
        run = self.run_request(self.REQUEST, [edit(APP, MOVED_AND_CHANGED), added(UNRELATED)])
        self.assert_held(run)
        self.assertTrue(run["error"].startswith("Change unverified. "), run["error"])
        self.assertEqual(run["proof_of_fix"]["reason_code"], "existing_behavior_unproven")
        self.assertEqual(run["attempts"][-1]["checks"][0]["code"], 0)  # The checks ran and passed: still not proof.
        self.assertEqual(len(self.model.reviewed), 1)

    def test_a_check_that_shows_the_changed_result_on_both_versions_lets_it_through(self):
        """The same wording and patch, with evidence observed on both versions: what pressing it reports changed."""
        changed = {"status": "3 tasks exported"}
        both = ui_test(dict(declared(WHERE, ABOVE, "read where it sits"), **declared(PRESS, changed, "press Export")),
                       [PLACEMENT, ACTION])
        run = self.run_request(self.REQUEST, [edit(APP, MOVED_AND_CHANGED), added(both)])
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertEqual(self.rows(run)[PRESS]["outcome"], "demonstrated")
        self.assertEqual(self.rows(run)[PRESS]["baseline"]["displayed"], EXPORTED)
        self.assert_accepted(run, MOVED_AND_CHANGED)


class InsertedIntoExisting(Board):
    """Astra's case: a request worded as an addition whose patch only inserts text, [1:], into existing code. What
    pressing Export reports now counts one task fewer: the insertion changes existing behavior."""
    REQUEST = "Add header-row handling to the Export status."
    COUNTED = APP.replace("% len(tasks)", "% len(tasks[1:])")
    HELPER = APP + "\n\ndef export_count(tasks):\n    \"\"\"How many tasks an export holds.\"\"\"\n    return len(tasks)\n"
    HELPER_TEST = ("import unittest\n\nfrom board import export_count\n\n\nclass ExportCount(unittest.TestCase):\n"
                   "    def test_counts_every_task(self):\n        self.assertEqual(export_count([{}, {}]), 2)\n")

    def assert_held(self, run):
        self.assertEqual((run["status"], run["failure_category"], run["verification"]),
                         ("blocked", "verification", "unverified_fix"), run.get("error"))
        self.assertIn("worded as an addition, but the candidate changes existing code in board.py", run["error"])
        self.assertNotIn("commit", run)
        self.assertFalse(self.ws.acceptance("board", run["id"])["eligible"])
        self.assertEqual(self.repo.head("main"), self.base)

    def test_the_patch_only_inserts_text(self):
        old, new = APP.splitlines(), self.COUNTED.splitlines()
        changed = [n for n, (a, b) in enumerate(zip(old, new)) if a != b]
        self.assertEqual((len(old), len(new), len(changed)), (len(old), len(old), 1))
        at = old[changed[0]].index("len(tasks)") + len("len(tasks")
        self.assertEqual(new[changed[0]], old[changed[0]][:at] + "[1:]" + old[changed[0]][at:])

    def test_without_any_check_it_stays_blocked(self):
        run = self.run_request(self.REQUEST, [edit(APP, self.COUNTED)], [])
        self.assert_held(run)
        self.assertEqual(run["evidence_blocker"]["code"], "observing_test_not_supplied")
        self.assertEqual(self.model.implement_calls, 2)  # Asked once for a check that observes the change.
        self.assertNotIn("test_review_tree", run)
        self.assertEqual(self.model.reviewed, [])

    def test_a_new_unrelated_passing_test_is_not_evidence_for_it(self):
        run = self.run_request(self.REQUEST, [edit(APP, self.COUNTED), added(UNRELATED)])
        self.assert_held(run)
        self.assertEqual(run["proof_of_fix"]["reason_code"], "existing_behavior_unproven")
        self.assertEqual(run["attempts"][-1]["checks"][0]["code"], 0)  # The checks ran and passed: still not proof.

    def test_a_check_that_shows_the_changed_count_on_both_versions_lets_it_through(self):
        counted = {"status": "Exported 2 tasks"}
        run = self.run_request(self.REQUEST, [edit(APP, self.COUNTED),
                                              added(ui_test(declared(PRESS, counted, "press Export"), [ACTION]))])
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertEqual((self.rows(run)[PRESS]["outcome"], self.rows(run)[PRESS]["baseline"]["displayed"]),
                         ("demonstrated", EXPORTED))
        self.assert_accepted(run, self.COUNTED)

    def test_genuinely_new_code_next_to_untouched_code_keeps_the_lighter_path(self):
        """A new helper beside the page, which stays as it was: its test runs only on the candidate, and that is
        enough for new behavior."""
        run = self.run_request("Add an export_count() helper that counts the tasks.",
                               [edit(APP, self.HELPER), added(self.HELPER_TEST)])
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertEqual((run["proof_of_fix"]["category"], run["proof_of_fix"]["status"]), ("new_feature", "not_applicable"))
        self.assert_accepted(run, self.HELPER)


class NewButton(Board):
    app = BARE
    REQUEST = "Put an Export button under the task table that reports how many tasks were exported."

    def new_button(self, test, request=REQUEST):
        return self.run_request(request, [edit(BARE, APP), added(test)])

    def test_a_new_button_is_absent_on_the_original_and_works_on_the_candidate(self):
        run = self.new_button(ui_test(declared(PRESS, EXPORTED, "press Export", "absent"), [ACTION]))
        self.assertIn("declared as a control new with this change", self.pending["question"])
        self.assertEqual(run["status"], "ready", run.get("error"))
        proof = run["proof_of_fix"]
        self.assertEqual((proof["status"], proof["reason_code"]), ("ui_behavior_demonstrated", "ui_control_introduced"))
        press = self.rows(run)[PRESS]
        self.assertEqual((press["outcome"], press["baseline"], press["candidate"]["displayed"]),
                         ("introduced", {"status": "FAIL", "reported": "missing_control"}, EXPORTED))
        self.assertIn("reported it missing", proof["reason"])
        self.assertEqual(len(self.model.reviewed), 1)
        self.assert_accepted(run, APP)

    def test_an_absence_is_told_apart_from_a_skipped_broken_or_unobserved_check(self):
        row = declared(PRESS, EXPORTED, "press Export", "absent")
        skipped = ui_test(row, [ACTION.replace("    def test_pressing", '    @unittest.skipUnless(shutil.which('
                                               '"board-ui-driver"), "the board UI driver is not installed here")\n'
                                               "    def test_pressing")])
        broken = ui_test(row, [ACTION], header="from board import page as _needs_new_code, export_summary\n")
        silent = ui_test(row, [ACTION.replace('            page_driver.report(self, "missing_control")\n', "")])
        # The original's check ran, but the candidate's displays the wrong result.
        wrong = ui_test(declared(PRESS, {"status": "Exported 4 tasks"}, "press Export", "absent"), [ACTION])
        with_helper = APP + "\n\ndef export_summary(tasks):\n    return len(tasks)\n"
        manual = self.run_request(self.REQUEST, [edit(BARE, APP), added(skipped)])
        self.assertEqual((manual["status"], manual["proof_of_fix"]["status"]), ("ready", "manual_preview"), manual.get("error"))
        self.assertEqual(self.rows(manual)[PRESS]["outcome"], "skipped")
        self.assertFalse(self.ws.acceptance("board", manual["id"])["eligible"])
        run = self.run_request(self.REQUEST, [edit(BARE, with_helper), added(broken)])
        self.assert_blocked(run, "ui_setup_failure", "setup", "could not be set up on the original")
        run = self.new_button(silent)
        self.assert_blocked(run, "ui_unobserved", "observation", "without reporting what the UI displayed")
        run = self.new_button(wrong)  # The candidate's own check fails: a wrong result is never a candidate.
        checked = [attempt for attempt in run["attempts"] if attempt.get("checks")]
        self.assertEqual((run["status"], checked[0]["checks"][0]["code"]), ("blocked", 1), run.get("error"))
        self.assertIn("'Exported 4 tasks'", checked[0]["checks"][0]["output"])
        self.assertNotIn("commit", run)
        self.assertEqual(self.repo.head("main"), self.base)

    def test_a_missing_control_cannot_prove_a_bug_fix(self):
        run = self.new_button(ui_test(declared(PRESS, EXPORTED, "press Export", "absent"), [ACTION]),
                              request="The Export button is broken: pressing it does nothing. Fix it.")
        self.assert_blocked(run, "ui_introduced", "not_a_fix", "reported it missing")


class Corrections(unittest.TestCase):
    """What a blocked declared check tells the operator to correct, by the kind of problem."""

    def row(self, outcome, origin="project"):
        return dict(control="Export", action="press Export", expected=EXPORTED, outcome=outcome, reason=outcome + ".",
                    fixture=dict(path=FIXTURE, blob="b", origin=origin), baseline={}, candidate={})

    def test_each_problem_names_its_own_correction(self):
        for outcome, origin, issue in (("unobserved", "changed", "fixture"), ("unobserved", "missing", "fixture"),
                                       ("unobserved", "project", "observation"), ("wrong_result", "project", "wrong_result"),
                                       ("setup_failure", "project", "setup"), ("missing_control", "project", "control"),
                                       ("unchanged", "project", "no_change"), ("not_kept", "project", "changed_kept"),
                                       ("not_absent", "project", "not_new")):
            with self.subTest(outcome=outcome, origin=origin):
                proof = {"status": "demonstrated", "fail_to_pass": []}
                ui_observations.apply(proof, {"x": self.row(outcome, origin)})
                self.assertEqual((proof["status"], proof["ui_behavior"]["blocker"]["issue"]), ("not_demonstrated", issue))
                self.assertTrue(proof["reason"].endswith("To correct: " + ui_observations.CORRECTIONS[issue]))
        # A skipped check is not a block: it is listed for a manual Preview check, never counted as proof.
        proof = {"status": "demonstrated", "fail_to_pass": []}
        ui_observations.apply(proof, {"x": self.row("skipped")})
        self.assertEqual((proof["status"], proof["ui_behavior"]["manual_preview"]["status"]), ("manual_preview", "needed"))
        self.assertNotIn("blocker", proof["ui_behavior"])

    def test_kept_and_introduced_never_stand_in_for_a_fix_or_for_a_change(self):
        def proof(*outcomes, **options):
            report = {"status": "demonstrated", "fail_to_pass": []}
            ui_observations.apply(report, {str(n): self.row(o) for n, o in enumerate(outcomes)}, **options)
            return report["status"], report.get("reason_code")

        self.assertEqual(proof("demonstrated", "kept"), ("ui_behavior_demonstrated", "ui_displayed_result_changed"))
        self.assertEqual(proof("introduced", "kept"), ("ui_behavior_demonstrated", "ui_control_introduced"))
        self.assertEqual(proof("introduced", fix=True), ("not_demonstrated", "ui_introduced"))
        self.assertEqual(proof("demonstrated", fix=True), ("ui_behavior_demonstrated", "ui_displayed_result_changed"))
        self.assertEqual(proof("kept"), ("not_demonstrated", "ui_nothing_changed"))
        self.assertEqual(proof("kept", preserving=True), ("demonstrated", None))  # A refactor keeps its own proof.

    def test_a_request_to_keep_behavior_needs_a_kept_result_of_each_moved_control(self):
        def proof(*rows, keep=True, preserving=False):
            report = {"status": "demonstrated", "fail_to_pass": []}
            ui_observations.apply(report, {str(n): dict(self.row(outcome), control=control, **(
                {"original": "same"} if outcome in ("kept", "skipped") else {})) for n, (outcome, control) in enumerate(rows)},
                keep=keep, preserving=preserving)
            return report["status"], report.get("reason_code")

        moved, kept = ("demonstrated", "Export"), ("kept", "Export")
        self.assertEqual(proof(moved, kept), ("ui_behavior_demonstrated", "ui_displayed_result_changed"))
        self.assertEqual(proof(moved), ("not_demonstrated", "ui_keep_unproven"))
        self.assertEqual(proof(moved, ("kept", "Task table")), ("not_demonstrated", "ui_keep_same_control"))
        self.assertEqual(proof(("introduced", "Shortcut")), ("not_demonstrated", "ui_keep_unproven"))
        self.assertEqual(proof(("introduced", "Shortcut"), ("kept", "Export")),
                         ("ui_behavior_demonstrated", "ui_control_introduced"))
        # A kept check that cannot run here is listed for Preview, as any skipped check is.
        self.assertEqual(proof(moved, ("skipped", "Export")), ("manual_preview", "ui_check_not_automated"))
        # Without such wording, or for a behavior-preserving refactor, nothing more is asked.
        self.assertEqual(proof(moved, keep=False), ("ui_behavior_demonstrated", "ui_displayed_result_changed"))
        self.assertEqual(proof(moved, preserving=True), ("demonstrated", None))

    def test_a_request_to_move_needs_a_verified_check_of_each_control_whose_display_changed(self):
        def proof(*rows, moves=True, preserving=False, decides=True):
            report = {"status": "demonstrated", "fail_to_pass": []}
            ui_observations.apply(report, {str(n): dict(self.row(outcome), control=control, **(
                {"original": "moved"} if outcome in ("moved", "click_unproven") else
                {"original": "same"} if outcome == "kept" else {})) for n, (outcome, control) in enumerate(rows)},
                moves=moves, preserving=preserving, decides=decides)
            return report

        def decided(*rows, **options):
            report = proof(*rows, **options)
            return report["status"], report.get("reason_code")

        moved, placed = ("moved", "Export"), ("demonstrated", "Export")
        self.assertEqual(decided(moved), ("ui_behavior_demonstrated", "ui_control_moved"))
        self.assertEqual(decided(placed, moved), ("ui_behavior_demonstrated", "ui_displayed_result_changed"))
        held = ("manual_preview", "ui_move_unproven")
        self.assertEqual(decided(placed), held)  # Where it sits.
        self.assertEqual(decided(placed, ("kept", "Export")), held)  # A kept result under the same label.
        self.assertEqual(decided(placed, moved, ("demonstrated", "Print")), held)  # Print changed, unshown.
        self.assertIn("No declared check of Print", proof(placed, moved, ("demonstrated", "Print"))["reason"])
        self.assertEqual(decided(("click_unproven", "Export")), held)
        self.assertEqual(decided(placed, ("click_unproven", "Export")), held)
        self.assertEqual(decided(("introduced", "Print")), held)  # Nothing that moved was shown.
        # Every check showing the same result on both versions still stops: none shows what changed.
        self.assertEqual(decided(("kept", "Export")), ("not_demonstrated", "ui_nothing_changed"))
        # Where other evidence decided, it keeps its status, and Accept still waits for the move.
        report = proof(placed, decides=False)
        self.assertEqual((report["status"], report["ui_behavior"]["move"]["status"]), ("demonstrated", "unproven"))
        self.assertIn("Accept is held back", report["warnings"][0])
        state = dict(proof_of_fix=report, candidate_tree="t", base="b", attempts=[])
        self.assertIn("move::Export", [item["test"] for item in ui_observations.pending_items(state)])
        # Without move wording, or for a behavior-preserving refactor, nothing more is asked.
        self.assertEqual(decided(placed, moves=False), ("ui_behavior_demonstrated", "ui_displayed_result_changed"))
        self.assertEqual(decided(placed, preserving=True), ("demonstrated", None))

    def test_a_moved_control_is_one_check_of_one_control_operated_on_both_versions(self):
        def outcome(before, after, *, original_status="FAIL", credited=True, candidate_status="ok"):
            row = dict(control="Export", action="press Export", expected=MOVED_TO, original="moved",
                       fixture=dict(path=FIXTURE, blob="b", origin="project"),
                       baseline=dict(status=original_status, reported="displayed", displayed=before),
                       candidate=dict(status=candidate_status, reported="displayed", displayed=after))
            return ui_observations._outcome(row, credited)[0]

        def shown(location, before, result):
            return {"location": location, "before_action": {"status": before}, "result": {"status": result}}

        below, above = ["table", "button:export"], ["button:export", "table"]
        good = shown(above, "", "Exported 3 tasks")
        self.assertEqual(outcome(shown(below, "", "Exported 3 tasks"), good), "moved")
        self.assertEqual(outcome(shown(below, "", "Exported 3 tasks"), good, original_status="ok"), "moved")
        self.assertEqual(outcome(shown(below, "", "Exported 3 tasks"), good, credited=False), "unobserved")
        self.assertEqual(outcome(shown(above, "", "Exported 3 tasks"), good), "not_moved")
        self.assertEqual(outcome(shown(below, "", "Exported 2 tasks"), good), "not_kept")
        self.assertEqual(outcome(shown(below, "Exported 3 tasks", "Exported 3 tasks"), good), "click_unproven")
        self.assertEqual(outcome(shown(below, "", "Exported 3 tasks"), shown(above, "Exported 3 tasks", "Exported 3 tasks")),
                         "click_unproven")
        self.assertEqual(outcome({"location": below, "result": {"status": "Exported 3 tasks"}}, good), "click_unproven")
        self.assertEqual(outcome(shown(below, "", "Exported 3 tasks"), shown(above, "", "Exported 2 tasks")), "wrong_result")
        self.assertEqual(outcome(shown(below, "", "Exported 3 tasks"), good, candidate_status="FAIL"), "wrong_result")

    def test_the_declared_original_is_validated(self):
        def source(original):
            return ("ROCKFLOW_UI_OBSERVATIONS = " + repr({PRESS: dict(
                fixture=FIXTURE, control="Export", action="press", expected=EXPORTED, original=original)})).encode()

        for value in ("same", "absent"):
            self.assertEqual(ui_observations._declared("t.py", source(value))[PRESS]["original"], value)
        for value in ("changed", "", None, True, "moved"):  # A moved control declares its location and result.
            with self.assertRaisesRegex(Stop, 'optionally "original": "same", "absent" or "moved"'):
                ui_observations._declared("t.py", source(value))
        moved = ("ROCKFLOW_UI_OBSERVATIONS = " + repr({MOVE: dict(
            fixture=FIXTURE, control="Export", action="press", expected=MOVED_TO, original="moved")})).encode()
        self.assertEqual(ui_observations._declared("t.py", moved)[MOVE]["expected"], MOVED_TO)
        for expected in (dict(MOVED_TO, before_action={}), {"location": ["table"]}, [MOVED_TO]):
            with self.assertRaisesRegex(Stop, r'The expected result of a moved control is \{"location"'):
                ui_observations._declared("t.py", moved.replace(repr(MOVED_TO).encode(), repr(expected).encode()))


class ChangedOrAdded(unittest.TestCase):
    """Whether a patch changes existing code or only adds new code next to it, read from the parsed program."""

    def changes(self, old, new):
        import ast
        from rockflow.verification import _keeps_body, _used
        before = ast.parse(old)
        return not _keeps_body(before.body, ast.parse(new).body, _used(before))

    COUNT = "def summary(tasks):\n    return '%d tasks' % len(tasks)\n"

    def test_an_insertion_into_existing_code_changes_it(self):
        """Astra's case: inserting [1:] into len(tasks) is an insertion-only diff that changes what it counts."""
        self.assertTrue(self.changes(self.COUNT, self.COUNT.replace("len(tasks)", "len(tasks[1:])")))
        # A new statement before an existing one, a new term, a wrapped expression, a reorder, a changed literal.
        self.assertTrue(self.changes(self.COUNT, self.COUNT.replace("    return", "    tasks = tasks[1:]\n    return")))
        self.assertTrue(self.changes("def page(table):\n    return '<h1>Tasks</h1>' + table\n",
                                     "def page(table):\n    return '<h1>Tasks</h1>' + table + '<p>Done</p>'\n"))
        self.assertTrue(self.changes("def total(rows):\n    return sum(rows)\n", "def total(rows):\n    return max(0, sum(rows))\n"))
        self.assertTrue(self.changes("A = 1\nB = 2\n", "B = 2\nA = 1\n"))
        self.assertTrue(self.changes("def low(value):\n    return value < 1\n", "def low(value):\n    return value < 0\n"))
        self.assertTrue(self.changes("A = 1\nB = 2\n", "A = 1\n"))
        self.assertTrue(self.changes(APP, MOVED))  # The button moved: the page's markup is reordered.
        self.assertTrue(self.changes(BARE, APP))  # A new button rendered by the existing page function.

    def test_new_code_next_to_unchanged_code_is_an_addition(self):
        added_function = self.COUNT + "\n\ndef export_count(tasks):\n    return len(tasks)\n"
        self.assertFalse(self.changes(self.COUNT, added_function))
        self.assertFalse(self.changes(self.COUNT, "import json\nLIMIT = 5\n" + self.COUNT))
        self.assertFalse(self.changes("class Board:\n    def rows(self):\n        return 1\n",
                                      "class Board:\n    def rows(self):\n        return 1\n\n    def export(self):\n        return 2\n"))
        self.assertFalse(self.changes(self.COUNT, '"""Docs."""\n' + self.COUNT.replace(":\n", ':\n    """Counted."""\n', 1)
                                      + "# A comment\n"))
        # A new parameter with a literal default, used only where that literal was: existing calls see no change.
        self.assertFalse(self.changes("def slugify(title):\n    return title.replace(' ', '-')\n",
                                      "def slugify(title, separator='-'):\n    return title.replace(' ', separator)\n"))

    def test_what_could_reach_existing_code_is_not_an_addition(self):
        slug = "def slugify(title):\n    return title.replace(' ', '-')\n"
        # The parameter's default is not the literal it replaced, or is not a literal, or gates a new branch.
        self.assertTrue(self.changes(slug, slug.replace("(title)", "(title, separator='_')").replace("'-'", "separator")))
        self.assertTrue(self.changes(slug, slug.replace("(title)", "(title, separator=DASH)").replace("'-'", "separator")))
        self.assertTrue(self.changes(slug, slug.replace("(title)", "(title, short=False)").replace(
            "    return", "    if short:\n        return title[:8]\n    return")))
        self.assertTrue(self.changes("def f(*rest):\n    return rest\n", "def f(first=None, *rest):\n    return rest\n"))
        # A new definition that shadows a builtin or a name existing code reaches, or a special method.
        self.assertTrue(self.changes(self.COUNT, self.COUNT + "\n\ndef len(items):\n    return 0\n"))
        self.assertTrue(self.changes("class Task:\n    pass\n", "class Task:\n    def __eq__(self, other):\n        return True\n"))
        # A statement that does more than bind a new name, or a star import.
        self.assertTrue(self.changes(self.COUNT, self.COUNT + "print('loaded')\n"))
        self.assertTrue(self.changes(self.COUNT, "from os.path import *\n" + self.COUNT))

    def test_words_that_keep_or_move(self):
        from rockflow.verification import keeps_behavior, moves_control
        self.assertTrue(keeps_behavior(MovedButton.REQUEST))
        self.assertFalse(any(keeps_behavior(request) for request in Relabeled.WORDINGS[1:] + (NewButton.REQUEST,)))
        self.assertTrue(all(moves_control(request) for request in Relabeled.WORDINGS[:2]))
        self.assertFalse(any(moves_control(request) for request in (Relabeled.WORDINGS[2], NewButton.REQUEST,
                                                                    "Remove the Export button.")))


if __name__ == "__main__":
    unittest.main()
