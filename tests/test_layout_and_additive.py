"""Changes that keep or add behavior, verified by what the page displays on both versions.

A fictional task board shows a table of tasks and an Export button. Pressing Export reports how many tasks were
exported. The project owns a small stand-in browser (tests/page_driver.py) and one fixture (tests/fixtures/
board_tasks.json), and registers no example file. Each case is compared by running the same declared UI check with the
same fixture on the original and on the candidate:

- moving or replacing a control: the request decides what counts as proof. RockFlow resolves the requested control
  (by its stable id, and its region where labels collide), its place and its click result from the request and the
  original page, through the project's own UI probe (tests/ui_probe.py, protected, run on both versions with one
  fixture). A check the candidate declares can add evidence but never stands in for another control, place or result.
  The kind is resolved from the original page, not from a verb: "Put Export above the table instead of below it" moves
  it, "in place of" replaces. A move whose button stayed put or whose click result changed, or a replacement that is not
  there, stops; one the probe cannot establish is kept with its exact patch, never acceptable, and what is unverified is
  named. Without a probe, a moved or replaced control is never verified;
- a new button: declared "original": "absent", so the original's check must run and report it missing;
- relabeling: wording such as "layout only" or "add" never weakens what a patch that changes behavior must show:
  a patch that changes existing code, rather than only adding new code next to it, needs a result observed on both
  versions. An insertion into existing code, such as [1:] in len(tasks), changes it.

Model replies are scripted. Git, the unittest runs, approvals and acceptance are real and stay in a temporary folder.
"""
import ast
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest
from unittest.mock import patch

from example.dashboard.fixture import MODELS
from rockflow import ui_observations, ui_requests
from rockflow.core import Stop, load, save
from rockflow.git import GitRepo
from rockflow.onboarding import regression_check
from rockflow.verification import about_display
from rockflow.workspace import Workspace, task_status
from clean_chats import without_offers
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
# The project's own probe of the page. It is protected, so no candidate can change it, and it reads one fixture of
# its own: every element in reading order with a stable id, its role, label and region, and what pressing each
# button displays just before and just after.
PROBE = "tests/ui_probe.py"
PROBE_TEXT = '''"""The board page as the project observes it: its elements in reading order and what each button does."""
from html.parser import HTMLParser
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import board  # noqa: E402

FIXTURE = "tests/fixtures/board_tasks.json"


class _Page(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.elements, self.status, self._text, self._regions, self._in_status = [], "", None, ["main"], False
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "section":
            self._regions.append(attrs.get("id", "section"))
        elif tag in ("h1", "button", "table"):
            ident = attrs.get("name") or attrs.get("id") or tag
            role = {"h1": "heading", "button": "button", "table": "table"}[tag]
            self.elements.append(dict(id=ident, role=role, label="", region=self._regions[-1]))
            self._text = None if tag == "table" else self.elements[-1]
        elif tag == "caption" and self.elements and self.elements[-1]["role"] == "table":
            self._text = self.elements[-1]
        elif tag == "p" and attrs.get("id") == "status":
            self._in_status = True

    def handle_endtag(self, tag):
        if tag == "section":
            self._regions.pop()
        elif tag in ("h1", "button", "caption"):
            self._text = None
        elif tag == "p":
            self._in_status = False

    def handle_data(self, data):
        if self._text is not None:
            self._text["label"] += data
        if self._in_status:
            self.status += data


tasks = json.loads((Path(__file__).resolve().parent.parent / FIXTURE).read_text())
page = _Page(board.page(tasks))
actions = {}
for element in page.elements:
    if element["role"] == "button":
        actions[element["id"]] = {"before": {"status": page.status},
                                  "after": {"status": _Page(board.page(tasks, {element["id"]: "1"})).status}}
print("ROCKFLOW_UI_PROBE " + json.dumps({"fixture": FIXTURE, "elements": page.elements, "actions": actions}))
'''
# The project's probe, broken three ways: it prints no usable report; it exits nonzero on the original page only (it
# fails on any page without the shortcut); it exits nonzero on every page.
UNREPORTED_PROBE = PROBE_TEXT.replace('print("ROCKFLOW_UI_PROBE "', 'print("board page read: "')
PROBE_FAILS_ON_ORIGINAL = PROBE_TEXT.replace("page = _Page(board.page(tasks))\n", (
    "page = _Page(board.page(tasks))\nif not any(element['id'] == 'export_shortcut' for element in page.elements):\n"
    "    sys.exit(3)\n"))
FAILING_PROBE = PROBE_TEXT + "sys.exit(3)\n"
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

# A board with two buttons under a captioned task table: the requests Astra reproduced.
TWO = '''"""The task board of a fictional orchard, with two buttons under its table."""
import html


def page(tasks, query=None):
    """The board for one request. query holds a pressed button, such as {"export": "1"}."""
    query = query or {}
    rows = "".join('<tr class="task"><td>%s</td></tr>' % html.escape(task["title"]) for task in tasks)
    status = ""
    if query.get("export"):
        status = '<p id="status">Exported %d tasks</p>' % len(tasks)
    if query.get("print"):
        status = '<p id="status">Sent %d tasks to the printer</p>' % len(tasks)
    table = '<table id="tasks"><caption>Tasks</caption>' + rows + "</table>"
    buttons = '<button name="export">Export</button><button name="print">Print</button>'
    return "<h1>Tasks</h1>" + table + buttons + status
'''
_BELOW = '''    buttons = '<button name="export">Export</button><button name="print">Print</button>'
    return "<h1>Tasks</h1>" + table + buttons + status'''
EXPORT_UP = TWO.replace(_BELOW, '''    return ("<h1>Tasks</h1>" + '<button name="export">Export</button>' + table
            + '<button name="print">Print</button>' + status)''')
PRINT_UP = TWO.replace(_BELOW, '''    return ("<h1>Tasks</h1>" + '<button name="print">Print</button>' + table
            + '<button name="export">Export</button>' + status)''')
EXPORT_UP_CHANGED = EXPORT_UP.replace("Exported %d tasks", "%d tasks exported")
CAPTIONED = TWO.replace("<caption>Tasks</caption>", "<caption>All tasks</caption>")
# Export above the table under another id: nothing shows it is the same control.
RENAMED_UP = EXPORT_UP.replace('query.get("export")', 'query.get("export_now")').replace('name="export"', 'name="export_now"')
# Export replaced, where it was, by an Export shortcut that does what it did, or that reports something else.
SHORTCUT = TWO.replace('query.get("export")', 'query.get("export_shortcut")').replace(
    '<button name="export">Export</button>', '<button name="export_shortcut">Export shortcut</button>')
SHORTCUT_CHANGED = SHORTCUT.replace("Exported %d tasks", "%d tasks exported")
SHORT_REPLACE = "Add an Export shortcut in place of the one below it."
LONG_REPLACE = "Add an Export shortcut above the task table, in place of the one below it."
# Two buttons labeled Export: one in a toolbar above the heading, one in the footer under the table.
COLLIDING = TWO.replace('query.get("export")', 'query.get("export") or query.get("export_top")').replace(_BELOW, '''    toolbar = '<section id="toolbar"><button name="export_top">Export</button></section>'
    footer = '<section id="footer"><button name="export">Export</button><button name="print">Print</button></section>'
    return toolbar + "<h1>Tasks</h1>" + table + footer + status''')
COLLIDING_MOVED = COLLIDING.replace('''    footer = '<section id="footer"><button name="export">Export</button><button name="print">Print</button></section>'
    return toolbar + "<h1>Tasks</h1>" + table + footer + status''', '''    footer = '<section id="footer"><button name="print">Print</button></section>'
    return toolbar + "<h1>Tasks</h1>" + '<button name="export">Export</button>' + table + footer + status''')
CAPTION = "Export.test_the_table_caption"
PRINT_FIRST_TEST = '''import json
import unittest
from pathlib import Path

import board


class PrintFirst(unittest.TestCase):
    def test_print_sits_above_the_table(self):
        page = board.page(json.loads(Path("tests/fixtures/board_tasks.json").read_text()))
        self.assertLess(page.index('name="print"'), page.index("<table"))
'''
# An ordinary test of the table caption, unrelated to Export: it fails on the original and passes on CAPTIONED.
CAPTION_TEST = '''import json
import unittest
from pathlib import Path

import board


class Caption(unittest.TestCase):
    def test_the_table_caption_reads_all_tasks(self):
        page = board.page(json.loads(Path("tests/fixtures/board_tasks.json").read_text()))
        self.assertIn("<caption>All tasks</caption>", page)
'''
SHORTCUT_TEST = '''import json
import unittest
from pathlib import Path

import board


class Shortcut(unittest.TestCase):
    def test_the_shortcut_is_on_the_page(self):
        page = board.page(json.loads(Path("tests/fixtures/board_tasks.json").read_text()))
        self.assertIn('name="export_shortcut"', page)
'''
CAPTION_CHECK = '''    def test_the_table_caption(self):
        displayed = {"caption": re.search("<caption>(.*?)</caption>", board.page(TASKS)).group(1)}
        page_driver.report(self, displayed=displayed)
        self.assertEqual(displayed, ROCKFLOW_UI_OBSERVATIONS["%s"]["expected"])
''' % CAPTION
EXPORTED_3 = {"status": "Exported 3 tasks"}
CHANGED_RESULT = 'displayed {"status": "Exported 3 tasks"} on the original and displays {"status": "3 tasks exported"} on the candidate'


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


def moved_check(button, label, location, result):
    """A declared moved check of the named button, as the candidate wrote it."""
    name = "Export.test_%s_moves" % button
    method = MOVE_CHECK.replace("test_export_moves_and_still_exports", "test_%s_moves" % button).replace(
        'page.press("export")', 'page.press("%s")' % button).replace(MOVE, name)
    return ui_test(declared(name, {"location": location, "result": result}, "press " + label, "moved", control=label),
                   [method])


def edit(old, new, path=SOURCE):
    return dict(path=path, old=old, new=new)


def added(text, path=ADDED):
    return dict(path=path, old="", new=text)


class Model:
    """A scripted implementer: `rounds` holds the edits of each implementation call, the last one repeating."""
    label = "scripted board change"

    def __init__(self, rounds):
        self.rounds, self.implement_calls, self.reviewed, self.feedback, self.roles = rounds, 0, [], [], []

    def for_model(self, entry):
        return self

    def complete(self, role, system, ctx):
        self.roles.append(role)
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
    probe = True  # The project registers its UI probe. Without it, a moved or replaced control is never verified.
    regression_protects_probe = True  # The generated regression check protects every file under tests/, the probe too.
    probe_text = PROBE_TEXT
    files = {}  # Project files that replace or add to the board's own; None leaves one out.

    def setUp(self):
        without_offers(self)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        project = root / "board"
        files = {SOURCE: self.app, DRIVER: DRIVER_TEXT, FIXTURE: json.dumps(TASKS, indent=1) + "\n",
                 EXISTING: EXISTING_TEST, **({PROBE: self.probe_text} if self.probe else {})}
        files = {name: text for name, text in {**files, **self.files}.items() if text is not None}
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
        listed = sorted(files) if self.regression_protects_probe else sorted(set(files) - {PROBE})
        checks = [regression_check(sys.executable, "unittest", listed, [EXISTING])]
        if not self.regression_protects_probe:
            checks[0]["protect_baseline_tests"] = False
        if self.probe:
            checks.append(dict(name="ui-probe", argv=[sys.executable, PROBE], kind="behavioral", always=False,
                               baseline=True, visibility="visible", ui_probe=True, protected_paths=[PROBE],
                               purpose="List the board's controls in reading order and what pressing each displays.",
                               applies_when="A request places, moves or replaces a control on the page."))
        config = root / "board.json"
        save(config, {"repo": "board", "storage": "runs", "base": "main", "ask_about_tests": False, "read": ["*"],
                      "write": [SOURCE, "tests/*.py", "tests/fixtures/*.json"], "adapter": "workflow_apps:AppModel",
                      "checks": checks})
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

    def assert_stopped_before_planning(self, run, subject, verb="moves"):
        """No check could ever show the requested control, so no model is asked to plan or write, nothing is changed
        and there is no candidate. The stop names the UI check that is missing."""
        self.assertEqual((run["status"], run["failure_category"]), ("blocked", "verification"), run.get("error"))
        self.assertEqual((run["blocker"]["code"], run["blocker"]["continuable"]), ("ui_probe_missing", False))
        self.assertEqual(run["error"], f'This request {verb} {json.dumps(subject)} on a page, and this project has no '
                         "registered UI check that can observe the original page. RockFlow stopped before planning, and "
                         "nothing was changed. " + ui_requests.CORRECT["probe"])
        self.assertLessEqual(set(self.model.roles), {"intake"})
        self.assertEqual((run["attempts"], run.get("plan"), run.get("commit")), ([], None, None))
        self.assertFalse(task_status(self.ws.view(self.chat)["turns"][-1])["continuable"])
        self.assertFalse(self.ws.acceptance("board", run["id"])["eligible"])
        self.assertEqual(self.repo.head("main"), self.base)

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

    def request(self, run):
        return run["proof_of_fix"]["ui_behavior"]["request"]

    def assert_verified(self, run, source=None, kind="move"):
        """The project's probe showed the requested control where the request puts it, doing what was asked."""
        self.assertEqual(run["status"], "ready", run.get("error"))
        proof = run["proof_of_fix"]
        self.assertEqual((proof["status"], proof["reason_code"]), ("ui_behavior_demonstrated", "ui_request_verified"))
        self.assertEqual((self.request(run)["kind"], self.request(run)["status"]), (kind, "verified"))
        self.assertIn("The project's UI probe observed both versions with the same fixture.", proof["reason"])
        if source is None:
            self.assertTrue(self.ws.acceptance("board", run["id"])["eligible"])
        else:
            self.assert_accepted(run, source)
        return proof

    def assert_not_met(self, run, *shown, code="ui_request_not_met"):
        """Stopped: the requested control, place or result is contradicted on the candidate."""
        self.assertEqual((run["status"], run["failure_category"]), ("blocked", "verification"), run.get("error"))
        proof = run["proof_of_fix"]
        self.assertEqual((proof["status"], proof["reason_code"]), ("not_demonstrated", code))
        self.assertEqual(self.request(run)["status"], "contradicted")
        if code == "ui_request_not_met":
            self.assertIn("To correct: " + ui_requests.CORRECT["not_met"], run["error"])
        else:
            self.assertIn("The request itself is not met either", run["error"])
        for text in shown:
            self.assertIn(text, run["error"])
        self.assertNotIn("commit", run)
        self.assertFalse(self.ws.acceptance("board", run["id"])["eligible"])
        self.assertEqual(self.repo.head("main"), self.base)
        return proof

    def assert_unverified(self, run, *shown):
        """Kept with its exact patch, never acceptable, and the unverified control, place or action is named."""
        self.assertEqual(run["status"], "ready", run.get("error"))
        proof = run["proof_of_fix"]
        self.assertEqual((proof["status"], proof["reason_code"]), ("manual_preview", "ui_request_unverified"))
        self.assertEqual(self.request(run)["status"], "unverified")
        for text in shown + ("Accept is held back",):
            self.assertIn(text, proof["reason"])
        patch = self.ws.candidate_patch("board", run["id"])
        self.assertEqual((patch["state"], patch["tree"]), ("changes", run["candidate_tree"]))
        self.assertEqual(patch["diff"], self.repo.diff("--src-prefix=a/", "--dst-prefix=b/", "--unified=3",
                                                       self.base, run["candidate_tree"], complete=True))
        preview = self.ws.acceptance("board", run["id"], include_diff=True)
        self.assertFalse(preview["eligible"])
        self.assertIn("manual_preview", [blocker["code"] for blocker in preview["blockers"]])
        self.assertIn(self.request(run)["reason"][:200], " ".join(preview["manual_preview"]["checklist"]))
        with self.assertRaises(Stop):
            self.ws.accept("board", run["id"], run["commit"])
        self.assertEqual(self.repo.head("main"), self.base)
        return proof


class MovedButton(Board):
    """A request that moves the Export button. The project's probe resolves the button on the original page and checks
    that same button, by its id, on both versions: where it was, where it is, and what pressing it displays."""
    REQUEST = "Move the Export button above the task table. Pressing it should do exactly what it does now."

    def test_the_probe_verifies_the_move_without_a_test_of_the_candidate(self):
        run = self.run_request(self.REQUEST, [edit(APP, MOVED)])
        self.assertEqual(self.model.implement_calls, 1)  # Nothing more is asked: the project's probe observes it.
        self.assertIn('Export (button "export" in main) moves above the task table, and operating it must display the '
                      "same result as before", self.pending["question"])
        self.assertIn("the candidate's own tests cannot stand in for it", self.pending["question"])
        self.assertIn("runs the project's UI probe on the original and on this exact candidate", self.pending["question"])
        request = self.request(run)
        self.assertEqual(request["control"], {"id": "export", "role": "button", "label": "Export", "region": "main"})
        self.assertEqual((request["place"]["anchor"]["id"], request["place"]["relation"], request["result"]),
                         ("tasks", "above", "same"))
        proof = self.assert_verified(run)
        self.assertIn('Export (button "export" in main) was below the task table on the original page and is above the '
                      "task table on the candidate", proof["reason"])
        self.assertIn('operating Export displays the same {"status": "Exported 3 tasks"} on both', proof["reason"])
        self.assertEqual([(check["name"], check["code"]) for check in run["attempts"][-1]["checks"]],
                         [("regression", 0), ("ui-probe", 0)])
        self.assertEqual(self.model.reviewed[0]["proof_of_fix"]["reason_code"], "ui_request_verified")
        self.assert_accepted(run, MOVED)

    def test_a_declared_check_of_the_same_button_adds_to_the_probe(self):
        run = self.run_request(self.REQUEST, [edit(APP, MOVED), added(moved_test())])
        self.assertIn("declared as a control this change moves", self.pending["question"])
        self.assertEqual(self.rows(run)[MOVE]["outcome"], "moved")
        self.assert_verified(run, MOVED)

    def test_checks_of_where_it_sits_a_matching_label_or_the_table_neither_decide_nor_stand_in(self):
        """Astra's earlier cases. Whatever such a check shows, what decides is the probe's view of the button itself:
        here it moved and still does what it did."""
        cases = {
            "where it sits": ui_test(declared(WHERE, ABOVE, "read where it sits"), [PLACEMENT]),
            "a separate check of a button with the same label": move_test(),
            "the task table, declared under the button's label": ui_test(dict(
                declared(WHERE, ABOVE, "read where it sits"),
                **declared(SHOWN, {"table": "shown"}, "read the table", "same", control="Export")), [PLACEMENT, TABLE]),
            "only a result that stays the same": ui_test(declared(PRESS, EXPORTED, "press Export", "same"), [ACTION]),
        }
        for case, test in cases.items():
            with self.subTest(case=case):
                run = self.run_request(self.REQUEST, [edit(APP, MOVED), added(test)])
                self.assert_verified(run)
                self.assertIn("was below the task table on the original page", run["proof_of_fix"]["reason"])

    def test_a_move_whose_result_changed_or_that_did_not_happen_stops_without_any_test(self):
        run = self.run_request(self.REQUEST, [edit(APP, MOVED_AND_CHANGED)])
        self.assert_not_met(run, CHANGED_RESULT, "the request does not change what it does")
        self.assertEqual(len(self.model.reviewed), 1)  # Reviewed, and still not a candidate.
        still = APP.replace("The board for one request.", "The board for one request, as before.")
        run = self.run_request(self.REQUEST, [edit(APP, still)])
        self.assert_not_met(run, 'Export (button "export" in main) is not above the task table on the candidate page: '
                                 "it stayed where it was on the original.")

    def test_a_moved_check_that_reads_what_pressing_does_not_change_still_holds_the_candidate(self):
        """The candidate's own check finds and presses the button but reports the task table, which reads the same
        before and after: a declared check that cannot establish what it declares is listed, even beside a probe
        that verified the move."""
        run = self.run_request(self.REQUEST, [edit(APP, MOVED),
                                              added(moved_test(dict(MOVED_TO, result={"table": "shown"}), READS_TABLE))])
        self.assert_held(run, "both before and after Export (press Export)", "does not show what operating Export does")
        self.assertEqual(self.rows(run)[MOVE]["outcome"], "click_unproven")
        self.assertEqual(self.request(run)["status"], "verified")

    def test_a_declared_check_that_contradicts_itself_stops_and_the_request_is_said_too(self):
        changed = dict(MOVED_TO, result={"status": "3 tasks exported"})
        run = self.run_request(self.REQUEST, [edit(APP, MOVED_AND_CHANGED), added(moved_test(changed))])
        self.assert_blocked(run, "ui_not_kept", "changed_kept", "this patch changes what operating it does")
        self.assert_not_met(run, CHANGED_RESULT, code="ui_not_kept")
        stayed = dict(MOVED_TO, location=["table", "button:export"])
        still = APP.replace("The board for one request.", "The board for one request, as before.")
        run = self.run_request(self.REQUEST, [edit(APP, still), added(moved_test(stayed))])
        self.assert_blocked(run, "ui_not_moved", "not_moved", "this check shows no move")
        self.assert_not_met(run, "it stayed where it was on the original", code="ui_not_moved")


class Relabeled(Board):
    """The same patch, worded three ways. It moves the button and changes what pressing it reports."""
    WORDINGS = ("Move the Export button above the task table. Pressing it should do exactly what it does now.",
                "Layout only: move the Export button above the task table.",
                LONG_REPLACE)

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

    def test_without_any_check_the_probe_stops_the_changed_result_whatever_the_wording(self):
        """Worded as a move, as layout or as an addition in place of the button: each is resolved from the original
        page (two moves and a replacement), and pressing it now reports something else."""
        for request, kind in zip(self.WORDINGS, ("move", "move", "replace")):
            with self.subTest(request=request):
                run = self.run_request(request, [edit(APP, MOVED_AND_CHANGED)])
                self.assert_not_met(run, CHANGED_RESULT)
                self.assertEqual(self.request(run)["kind"], kind)


class AddedInPlace(Board):
    """Astra's case: an "Export shortcut" added in place of the existing button. The request says "add"; it replaces
    that button, and nothing in it changes what pressing it does."""
    REQUEST = LONG_REPLACE

    def test_a_changed_result_stops_with_or_without_a_test(self):
        changed = {"status": "3 tasks exported"}
        both = ui_test(dict(declared(WHERE, ABOVE, "read where it sits"), **declared(PRESS, changed, "press Export")),
                       [PLACEMENT, ACTION])
        for case, tests in (("no test", []), ("an unrelated passing test", [added(UNRELATED)]),
                            ("a check that shows the changed result on both versions", [added(both)])):
            with self.subTest(case=case):
                run = self.run_request(self.REQUEST, [edit(APP, MOVED_AND_CHANGED)] + tests)
                self.assert_not_met(run, CHANGED_RESULT)
                self.assertEqual((self.request(run)["kind"], self.request(run)["replaced"]["id"]), ("replace", "export"))
                self.assertTrue(run["error"].startswith("Change unverified. "), run["error"])

    def test_the_replacement_itself_is_verified(self):
        run = self.run_request(self.REQUEST, [edit(APP, MOVED)])
        proof = self.assert_verified(run, kind="replace")
        self.assertIn('takes the place of Export (button "export" in main): it is above the task table', proof["reason"])
        self.assert_accepted(run, MOVED)


class TwoButtons(Board):
    """Astra's three false accepts, on a board with Export and Print under a captioned task table."""
    app = TWO
    PRINT_FIRST = ["button:print", "table", "button:export"]
    EXPORT_FIRST = ["button:export", "table", "button:print"]

    def test_a_real_move_of_print_does_not_count_for_a_move_of_export(self):
        request = "Move Export above the task table."
        printed = {"status": "Sent 3 tasks to the printer"}
        run = self.run_request(request, [edit(TWO, PRINT_UP), added(moved_check("print", "Print", self.PRINT_FIRST, printed))])
        self.assertEqual(self.rows(run)["Export.test_print_moves"]["outcome"], "moved")  # Print did move.
        self.assert_not_met(run, 'Export (button "export" in main) is not above the task table on the candidate page: '
                                 "it stayed where it was on the original.")
        self.assertEqual(self.request(run)["control"]["id"], "export")
        run = self.run_request(request, [edit(TWO, EXPORT_UP_CHANGED)])  # Export moved, and pressing it changed.
        self.assert_not_met(run, CHANGED_RESULT)
        run = self.run_request(request, [edit(TWO, EXPORT_UP)])  # The move itself, with its click result unchanged.
        self.assert_verified(run, EXPORT_UP)

    def test_an_ordinary_test_of_print_that_fails_before_and_passes_after_does_not_count_for_export(self):
        run = self.run_request("Move Export above the task table.", [edit(TWO, PRINT_UP), added(PRINT_FIRST_TEST)])
        self.assertIn("PrintFirst.test_print_sits_above_the_table", self.pending["question"])
        self.assert_not_met(run, 'Export (button "export" in main) is not above the task table on the candidate page')

    def test_put_above_instead_of_below_is_a_move_and_placement_does_not_decide(self):
        request = "Put Export above the task table instead of below it."
        placement = ui_test(declared(WHERE, {"order": self.EXPORT_FIRST}, "read where it sits"), [PLACEMENT])
        run = self.run_request(request, [edit(TWO, EXPORT_UP_CHANGED), added(placement)])
        self.assertEqual(self.rows(run)[WHERE]["outcome"], "demonstrated")  # Where it sits changed: not enough.
        self.assert_not_met(run, CHANGED_RESULT)
        request_record = self.request(run)
        self.assertEqual((request_record["kind"], request_record["earlier"]["words"]), ("move", "below the task table"))
        run = self.run_request(request, [edit(TWO, EXPORT_UP), added(placement)])
        proof = self.assert_verified(run)
        self.assertIn('Export (button "export" in main) was below the task table on the original page and is above the '
                      "task table on the candidate", proof["reason"])
        self.assert_accepted(run, EXPORT_UP)

    def test_an_unrelated_caption_change_is_not_the_requested_replacement(self):
        caption = ui_test(declared(CAPTION, {"caption": "All tasks"}, "read the caption", control="Task table"),
                          [CAPTION_CHECK], header="import re\n")
        for request in (SHORT_REPLACE, LONG_REPLACE):
            with self.subTest(request=request):
                run = self.run_request(request, [edit(TWO, CAPTIONED), added(caption)])
                self.assertEqual(self.rows(run)[CAPTION]["outcome"], "demonstrated")  # The caption did change.
                self.assert_not_met(run, 'Export (button "export" in main) is unchanged where it was on the candidate '
                                         "page: nothing replaced it")
                self.assertEqual((self.request(run)["kind"], self.request(run)["replaced"]["id"]), ("replace", "export"))

    def test_a_replacement_keeps_the_original_result_unless_the_request_changes_it(self):
        run = self.run_request(SHORT_REPLACE, [edit(TWO, SHORTCUT_CHANGED)])
        self.assert_not_met(run, CHANGED_RESULT, "the request does not change what it does")
        quoted = 'Add an Export shortcut in place of the one below it that shows "3 tasks exported".'
        run = self.run_request(quoted, [edit(TWO, SHORTCUT)])
        self.assert_not_met(run, 'to display "3 tasks exported", but on the candidate it displays {"status": "Exported 3 tasks"}')
        unquoted = "Add an Export shortcut in place of the one below it that shows a shorter message."
        run = self.run_request(unquoted, [edit(TWO, SHORTCUT_CHANGED)])
        self.assert_unverified(run, "without quoting the new result")
        self.assertEqual(self.request(run)["unverified"], ["action"])
        run = self.run_request(quoted, [edit(TWO, SHORTCUT_CHANGED)])
        proof = self.assert_verified(run, kind="replace")
        self.assertIn('displays the requested "3 tasks exported" on the candidate', proof["reason"])
        self.assert_accepted(run, SHORTCUT_CHANGED)

    def test_a_replacement_that_does_what_the_old_control_did_is_verified(self):
        run = self.run_request(SHORT_REPLACE, [edit(TWO, SHORTCUT)])
        proof = self.assert_verified(run, kind="replace")
        self.assertIn('Export shortcut (button "export_shortcut" in main) takes the place of Export (button "export" in '
                      "main)", proof["reason"])
        self.assertIn('displays the same {"status": "Exported 3 tasks"} on both', proof["reason"])
        self.assert_accepted(run, SHORTCUT)

    def test_a_control_whose_identity_changed_is_kept_but_not_verified(self):
        run = self.run_request("Move Export above the task table.", [edit(TWO, RENAMED_UP)])
        self.assert_unverified(run, 'Export (button "export" in main) is not on the candidate page under the same id')
        self.assertEqual(self.request(run)["unverified"], ["control"])


class OrdinaryTestWithoutAProbe(Board):
    """No probe: a passing test of a different control is never reached, because nothing could show the move."""
    app = TWO
    probe = False

    def test_an_ordinary_test_of_print_is_not_accepted_for_a_move_of_export(self):
        run = self.run_request("Move Export above the task table.", [edit(TWO, PRINT_UP), added(PRINT_FIRST_TEST)])
        self.assert_stopped_before_planning(run, "Export")


class UnchangedExportWithoutAProbe(Board):
    """Astra's case: no registered probe and no declared UI check. The scripted candidate would change only the table
    caption, with an ordinary test of it that fails on the original and passes on the candidate, and leave Export as it
    was. A request that moves or replaces Export needs evidence about Export itself, which nothing here can give, so
    the request stops before that candidate is planned or written."""
    app = TWO
    probe = False

    def test_an_unrelated_ordinary_test_never_unlocks_a_move_or_replacement_of_an_existing_control(self):
        for request in (SHORT_REPLACE, LONG_REPLACE, "Move Export above the task table.",
                        "Put Export above the task table instead of below it.",
                        "Replace the Export button with an Export shortcut.",
                        "Add an Export shortcut instead of the Export button."):
            with self.subTest(request=request):
                run = self.run_request(request, [edit(TWO, CAPTIONED), added(CAPTION_TEST)])
                moves = "instead of below" in request or request.startswith("Move")
                self.assert_stopped_before_planning(run, run["ui_requirement"]["subject"], "moves" if moves else "replaces")

    def test_ordinary_changes_keep_their_path(self):
        run = self.run_request("Rename the table caption to All tasks.", [edit(TWO, CAPTIONED), added(CAPTION_TEST)])
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertNotIn("ui_behavior", run["proof_of_fix"])
        self.assertNotIn("no project UI probe", self.pending["question"])
        self.assert_accepted(run, CAPTIONED)


class ProbeProtectsItself(Board):
    """The probe judges the candidate, so no plan may change it, even where no other check protects its file."""
    app = TWO
    regression_protects_probe = False

    def test_a_plan_that_rewrites_the_probe_stops_before_any_implementation(self):
        faked = 'page = _Page(board.page(tasks))\npage.elements.sort(key=lambda element: element["id"] != "export")\n'
        run = self.run_request("Move Export above the task table.",
                               [edit(TWO, PRINT_UP), edit("page = _Page(board.page(tasks))\n", faked, path=PROBE)])
        self.assertEqual((run["status"], run["failure_category"]), ("blocked", "policy"), run.get("error"))
        self.assertIn("The plan touches files protected by check ui-probe", run["error"])
        self.assertEqual(self.model.implement_calls, 0)
        self.assertEqual(self.repo.head("main"), self.base)


class UnresolvedControl(Board):
    """The project's probe printed no usable report on the original page, so the request's control is unresolved.
    That is missing evidence, never an error: the candidate and its exact patch are kept, Accept stays unavailable and
    the reason says what the probe did and which control, place and action are unverified."""
    app = TWO
    probe_text = UNREPORTED_PROBE
    WHY = "it printed no ROCKFLOW_UI_PROBE line"

    def test_the_candidate_is_held_with_its_exact_patch_and_a_readable_reason(self):
        run = self.run_request(SHORT_REPLACE, [edit(TWO, SHORTCUT), added(SHORTCUT_TEST)])
        said = "The project's UI probe (ui-probe) did not report the original page: " + self.WHY
        self.assertIn('This request replaces "Export shortcut" on the page, but the ' + said[4:] + ". Which control it "
                      "names is unresolved, so this candidate is kept with its patch but cannot be accepted.",
                      self.pending["question"])
        self.assertNotIn("runs the project's UI probe on the original and on this exact candidate", self.pending["question"])
        self.assert_unverified(run, said, 'So which control "Export shortcut" names, where it was, and what operating it '
                                          "displays are unverified.", ui_requests.CORRECT["report"])
        request = self.request(run)
        self.assertEqual((request["kind"], request["probe"], request["unresolved"], request["unverified"]),
                         ("replace", "ui-probe", self.WHY, ["control", "location", "action"]))
        self.assertNotIn("replaced", request)
        # It cannot verify anything on the candidate, so it is not run there and its failure asks for no correction.
        self.assertEqual([check["name"] for check in run["attempts"][-1]["checks"]], ["regression"])
        self.assertEqual(self.model.implement_calls, 1)

    def test_without_a_test_it_stops_and_still_names_the_unresolved_control(self):
        run = self.run_request("Move Export above the task table.", [edit(TWO, EXPORT_UP)])
        self.assertEqual((run["status"], run["failure_category"]), ("blocked", "verification"), run.get("error"))
        self.assertIn('The requested control is unverified as well: The project\'s UI probe (ui-probe) did not report the '
                      "original page: " + self.WHY + '. So which control "Export" above the task table names', run["error"])
        self.assertFalse(self.ws.acceptance("board", run["id"])["eligible"])
        patch = self.ws.candidate_patch("board", run["id"])
        self.assertEqual((patch["state"], patch["tree"]), ("changes", run["checkpoint"]))
        self.assertEqual(patch["diff"], self.repo.diff("--src-prefix=a/", "--dst-prefix=b/", "--unified=3",
                                                       self.base, run["checkpoint"], complete=True))
        self.assertEqual(self.repo.head("main"), self.base)


class ProbeFailsOnTheOriginal(UnresolvedControl):
    """The probe exits nonzero on the original page and works on the candidate: nothing about the original is known."""
    probe_text = PROBE_FAILS_ON_ORIGINAL
    WHY = "it exited 3; it printed no ROCKFLOW_UI_PROBE line"


class ProbeFailsEverywhere(UnresolvedControl):
    """The probe exits nonzero on every page, after printing its report: an exit code that fails is not a report."""
    probe_text = FAILING_PROBE
    WHY = "it exited 3"


class PartNobodyReads(Board):
    """A part of an arrangement that RockFlow does not read, or that names nothing on the page, could never be shown.
    The request stops before planning and quotes it, instead of building a candidate that nothing can verify."""
    app = TWO

    def test_it_stops_before_planning_and_quotes_the_part(self):
        for part, said in (("Hide the Print button.", "is not a part of a request that RockFlow can check"),
                           ("Remove the weather panel.", "names nothing the project's UI probe lists")):
            with self.subTest(part=part):
                run = self.run_request("Move Export and Print above the task table. " + part, [edit(TWO, EXPORT_UP)])
                self.assertEqual((run["status"], (run.get("blocker") or {}).get("code")), ("blocked", "ui_request_unread"),
                                 run.get("error"))
                self.assertIn(said, run["error"])
                self.assertIn(part.rstrip(".").lower(), run["error"].lower())
                self.assertNotIn("candidate", run["error"])
                self.assertLessEqual(set(self.model.roles), {"intake"})
                self.assertEqual(run["attempts"], [])


class OneControlAndMore(Board):
    """A request about one control that also says what another one does. The other part is checked or stops it."""
    app = TWO

    def test_a_removal_beside_an_earlier_place_is_checked(self):
        for lead in ("Move", "Put"):
            with self.subTest(lead=lead):
                run = self.run_request(lead + " Export above the task table instead of below it. Remove the Print button.",
                                       [edit(TWO, EXPORT_UP)])
                self.assertFalse(self.ws.acceptance("board", run["id"])["eligible"])

    def test_everyday_wordings_of_one_move_are_not_stopped(self):
        report = dict(elements=[dict(id=name, role="button", label=name.title(), region="main")
                                for name in ("tasks", "export", "print")])
        for request in ("Move Export above Tasks, please.", "Can you move Export above Tasks?", "Just move Export above Tasks.",
                        "Let's move Export directly above Tasks.", "I want Export moved above Tasks. Thanks!") + tuple(
                "Move Print above Export. " + more for more in (
                    "Add a test for it.", "Run the tests.", "No other changes.", "Users keep missing it.", "Update the docs.", "Add a short comment.", "Do not change anything else.")):
            with self.subTest(request=request):
                report["elements"].sort(key=lambda row: ("tasks", "export", "print").index(row["id"]))
                found = ui_requests.resolve(ui_requests.parse(request), report)
                self.assertEqual((found or {}).get("kind"), "move", found)

    def test_a_pronoun_without_a_control_asks(self):
        report = dict(elements=[dict(id=name, role="button", label=name.title(), region="main") for name in ("tasks", "export")])
        found = ui_requests.resolve(ui_requests.parse("The Export button is at the bottom. Move it above Tasks. Remove Export."), report)
        self.assertIn("question", found)
        found = ui_requests.resolve(ui_requests.parse("The Export button is at the bottom. Move it above Tasks."), report)
        self.assertIn("question", found)

    def test_the_words_of_the_place_name_nothing_else(self):
        """The page has a heading "Tasks" beside the task table."""
        run = self.run_request("I want Export above the task table.", [edit(TWO, EXPORT_UP)])
        self.assertTrue(self.ws.acceptance("board", run["id"])["eligible"], run.get("error"))

    def test_a_reason_stops_nothing(self):
        run = self.run_request("Move Export above the task table. It was moved below the Print button last week.",
                               [edit(TWO, EXPORT_UP)])
        self.assertTrue(self.ws.acceptance("board", run["id"])["eligible"], run.get("error"))

    def test_a_part_about_another_control_is_not_dropped(self):
        for part in ("Hide the Print button.", "Remove everything except Print.", "Take out the Print button.",
                     "Make Print red.", "Print is no longer needed.", "Because nobody uses Print, remove it.", "I had hoped Print could go.",
                     "Add a Help button.", "Remove the search box.", "It was blue, make it red.", "Show a search box.",
                     "Print was a mistake, so remove it.", "Since nobody uses it, remove the Print button."):
            with self.subTest(part=part):
                run = self.run_request("Move Export above the task table. " + part, [edit(TWO, EXPORT_UP)])
                self.assertEqual((run["status"], (run.get("blocker") or {}).get("code")), ("blocked", "ui_request_unread"),
                                 run.get("error"))

    def test_a_kept_control_that_is_gone_is_never_accepted(self):
        run = self.run_request("Move Export above the task table. Keep the Print button.",
                               [edit(TWO, EXPORT_UP.replace('<button name="print">Print</button>', ""))])
        self.assertFalse(self.ws.acceptance("board", run["id"])["eligible"])
        self.assertIn("is gone from the candidate page, and the request keeps it", run["error"])


class NotAboutAPage(Board):
    """A request about code or text, in a project without a probe, is not told to register a UI check."""
    probe = False

    def test_words_that_read_like_a_replacement_do_not_stop_it_as_a_page_request(self):
        run = self.run_request("Replace tabs with spaces.", [edit(self.app, self.app + "\n# Spaces only.\n")])
        self.assertNotEqual((run.get("blocker") or {}).get("code"), "ui_probe_missing")
        self.assertIn("plan", self.model.roles)


class ProbeCannotLook(Board):
    """The probe says this host lets it observe no page, for example because it has no browser. That stops the request
    before anything is planned. It can be continued once the host is corrected: the probe is asked again."""
    app = TWO

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.browser = Path(folder.name) / "browser"
        self.probe_text = PROBE_TEXT.replace("page = _Page(", f"""if not Path({str(self.browser)!r}).exists():
    print('ROCKFLOW_UI_PROBE {{"unavailable": "no browser is installed"}}')
    sys.exit(0)
page = _Page(""", 1)
        super().setUp()

    def test_it_stops_before_planning(self):
        run = self.run_request("Move Export above the task table.", [edit(TWO, EXPORT_UP)])
        self.assertEqual((run["status"], run["blocker"]["code"], run["blocker"]["continuable"]),
                         ("blocked", "ui_probe_unavailable", True), run.get("error"))
        self.assertIn("could not observe the original page: it cannot run here: no browser is installed", run["error"])
        self.assertIn("nothing was changed", run["error"])
        self.assertLessEqual(set(self.model.roles), {"intake"})
        self.assertEqual((run["attempts"], run.get("commit"), run.get("ui_requirement")), ([], None, None))
        self.assertNotIn("ui-probe", run["baseline_checks"])
        self.assertFalse(self.ws.acceptance("board", run["id"])["eligible"])
        self.assertEqual(self.repo.head("main"), self.base)
        self.browser.write_text("")
        with patch("rockflow.conversation.load_model", return_value=self.model):
            run = self.ws.send(self.chat, "continue")
        self.assertEqual((run["ui_requirement"]["kind"], ui_requests.resolved(run["ui_requirement"])), ("move", True))
        self.assertEqual(run["status"], "needs_input", run.get("error"))


# The same board as a Streamlit page. The project's tests and its UI probe read the page through a small stand-in for
# Streamlit (tests/streamlit.py), so the fictional project needs no Streamlit installed. Its Export button is written
# with a positional label, st.button("Export"), and, in ST_KEYWORD, with a keyword label, st.button(label="Export").
ST_STUB = '''"""A stand-in for the Streamlit calls the board makes: it records what the page shows, in order."""
shown, pressed = [], set()


def _show(role, label, key):
    shown.append({"role": role, "label": label, "key": key})


def title(body):
    _show("heading", body, "title")


def caption(body):
    _show("caption", body, "caption")


def table(data):
    _show("table", "", "tasks")


def success(body):
    _show("status", body, "status")


def button(label, key=None, **_):
    _show("button", label, key or label.lower())
    return shown[-1]["key"] in pressed


def run(page, tasks, press=()):
    """What the page shows for one run, with the buttons in press pressed."""
    shown.clear()
    pressed.clear()
    pressed.update(press)
    page(tasks)
    return list(shown)
'''
ST_APP = '''"""The task board of a fictional orchard, as a Streamlit page."""
import streamlit as st


def page(tasks):
    st.title("Tasks")
    st.caption("Tasks")
    st.table(tasks)
    if st.button("Export"):
        st.success("Exported %d tasks" % len(tasks))
'''
ST_KEYWORD = ST_APP.replace('st.button("Export")', 'st.button(label="Export")')


def st_moved(app):
    """Export above the table. What pressing it does is the same lines of code, untouched."""
    button = app[app.index("    if st.button("):]
    return app.replace(button, "").replace("    st.table(tasks)\n", button + "    st.table(tasks)\n")


def st_captioned(app):
    """Only the caption changes. Export stays where it was and does what it did."""
    return app.replace('st.caption("Tasks")', 'st.caption("All tasks")')


ST_EXISTING = '''import unittest

import board
import streamlit


class Board(unittest.TestCase):
    def test_title(self):
        self.assertEqual(streamlit.run(board.page, [])[0], {"role": "heading", "label": "Tasks", "key": "title"})
'''
# An ordinary test of the caption, unrelated to Export: it fails on the original and passes on st_captioned.
ST_CAPTION_TEST = '''import json
import unittest
from pathlib import Path

import board
import streamlit


class Caption(unittest.TestCase):
    def test_the_caption_reads_all_tasks(self):
        shown = streamlit.run(board.page, json.loads(Path("tests/fixtures/board_tasks.json").read_text()))
        self.assertIn("All tasks", [element["label"] for element in shown if element["role"] == "caption"])
'''
ST_PROBE = '''"""The board page as the project observes it, through its Streamlit stand-in: its elements in reading order, the
table labeled by its caption, and what pressing each button displays."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import board  # noqa: E402
import streamlit  # noqa: E402

FIXTURE = "tests/fixtures/board_tasks.json"
tasks = json.loads((HERE.parent / FIXTURE).read_text())


def observe(press=()):
    elements, status, caption = [], {"status": ""}, ""
    for shown in streamlit.run(board.page, tasks, press):
        if shown["role"] == "caption":
            caption = shown["label"]
        elif shown["role"] == "status":
            status = {"status": shown["label"]}
        else:
            label = caption if shown["role"] == "table" else shown["label"]
            elements.append(dict(id=shown["key"], role=shown["role"], label=label, region="main"))
    return elements, status


elements, before = observe()
actions = {element["id"]: {"before": before, "after": observe([element["id"]])[1]}
           for element in elements if element["role"] == "button"}
print("ROCKFLOW_UI_PROBE " + json.dumps({"fixture": FIXTURE, "elements": elements, "actions": actions}))
'''
ST_FILES = {DRIVER: None, "tests/streamlit.py": ST_STUB, EXISTING: ST_EXISTING}
# A change with nothing to do with the page: a new helper and an ordinary test of it.
ST_HELPER = ST_APP + '''

def open_count(tasks):
    """How many tasks are not marked done."""
    return sum(1 for task in tasks if not task.get("done"))
'''
ST_HELPER_TEST = '''import unittest

import board


class OpenCount(unittest.TestCase):
    def test_done_tasks_are_not_counted(self):
        self.assertEqual(board.open_count([{"title": "Mend the gate", "done": True}, {"title": "Mulch the beds"}]), 1)
'''


def st_imported(app):
    """A new Import button above the table. Nothing else changes."""
    return app.replace("    st.table(tasks)\n", '    st.button("Import")\n    st.table(tasks)\n')


ST_IMPORT_TEST = '''import json
import unittest
from pathlib import Path

import board
import streamlit


class Import(unittest.TestCase):
    def test_the_import_button_sits_above_the_table(self):
        shown = [element["role"] + ":" + element["label"]
                 for element in streamlit.run(board.page, json.loads(Path("tests/fixtures/board_tasks.json").read_text()))]
        self.assertIn("button:Import", shown)
        self.assertLess(shown.index("button:Import"), shown.index("table:"))
'''
# The original's helper beside the page counts every task. A request that changes only it names it as code.
ST_COUNTING = ST_APP + '''

def open_count(tasks):
    """How many tasks are not marked done."""
    total = 0
    for task in tasks:
        total += 1
    return total
'''
ST_COUNTED = ST_COUNTING.replace('''    total = 0
    for task in tasks:
        total += 1
    return total''', '''    return sum(1 for task in tasks if not task.get("done"))''')
# Finding B of Codex's review: the caption test also refers to open_count, without depending on what it returns.
ST_REFERS_TEST = ST_CAPTION_TEST.replace('        self.assertIn("All tasks"', '''        self.assertTrue(callable(board.open_count))
        count = board.open_count
        self.assertIsNotNone(count)
        self.assertIn("All tasks"''')
# Finding C: the caption test calls open_count on the fixture and ignores the result. open_count changes nothing it is
# given, so the page the test then runs on the same tasks is no effect of it.
ST_IGNORES_TEST = '''import json
import unittest
from pathlib import Path

import board
import streamlit


class Caption(unittest.TestCase):
    def test_the_caption_reads_all_tasks(self):
        tasks = json.loads(Path("tests/fixtures/board_tasks.json").read_text())
        board.open_count(tasks)
        shown = streamlit.run(board.page, tasks)
        self.assertIn("All tasks", [element["label"] for element in shown if element["role"] == "caption"])
'''
# An observable effect: finish changes the task it is given, and the test asserts on that task afterwards.
ST_FINISHING = ST_COUNTING + '''

def finish(task):
    """Mark a task finished."""
    task["status"] = "closed"
'''
ST_FINISHED = ST_FINISHING.replace('task["status"] = "closed"', 'task["done"] = True')
ST_FINISH_TEST = '''import unittest

import board


class Finish(unittest.TestCase):
    def test_a_finished_task_is_done(self):
        task = {"title": "Mend the gate"}
        board.finish(task)
        self.assertIs(task.get("done"), True)
'''
# Finding A: the same page with its labels kept in a module of their own. The page function contains none of the text
# the request names, and still shows the Export button.
ST_LABELS = '''"""What the board shows, kept apart from the page that shows it."""
TITLE = "Tasks"
EXPORT = "Export"
EXPORTED = "Exported %d tasks"
'''
ST_LABELED = '''"""The task board of a fictional orchard, as a Streamlit page. Its words come from a module of their own."""
import streamlit as st

import labels


def render_board(tasks):
    st.title(labels.TITLE)
    st.caption(labels.TITLE)
    st.table(tasks)
    if st.button(labels.EXPORT):
        st.success(labels.EXPORTED % len(tasks))


def open_count(tasks):
    """How many tasks are not marked done."""
    total = 0
    for task in tasks:
        total += 1
    return total
'''
ST_LABELED_FROM = ST_LABELED.replace("import labels\n", "from labels import EXPORT, EXPORTED, TITLE\n").replace(
    "labels.", "")


def st_recaptioned(app):
    """Only the caption changes, in a page whose words come from labels.py."""
    return re.sub(r"st\.caption\([^)]*\)", 'st.caption("All tasks")', app)


class StreamlitWithoutAProbe(Board):
    """The release blocker. An existing Streamlit Export button, no registered UI probe and no declared UI check. The
    candidate changes only the caption, with an ordinary caption test that fails on the original and passes on the
    candidate; Export is untouched. Nothing can show the requested control, its place or its click result. A request
    that moves or replaces it stops before planning. One worded as a placement may ask for a new control, so its
    candidate is made, but Accept is withheld, what is missing is said, the recovery names the UI check rather than
    unittest setup, and the exact patch stays downloadable. This depends on the request, not on how the source writes
    the button's label."""
    app = ST_APP
    probe = False
    files = ST_FILES
    REQUESTS = ("Move the Export button above the task table.", "Put Export above the task table instead of below it.",
                "Add an Export shortcut in place of the one below it.", "Add an Export shortcut instead of the Export button.",
                "Replace the Export button with an Export shortcut.")

    def test_an_unrelated_passing_test_never_unlocks_a_requested_move_or_replacement(self):
        for request in self.REQUESTS:
            with self.subTest(request=request):
                run = self.run_request(request, [edit(self.app, st_captioned(self.app)), added(ST_CAPTION_TEST)])
                moves = "instead of below" in request or request.startswith("Move")
                self.assert_stopped_before_planning(run, run["ui_requirement"]["subject"], "moves" if moves else "replaces")
                self.assertIn("Export", run["ui_requirement"]["subject"])

    def test_an_unrelated_passing_test_never_verifies_a_requested_placement(self):
        """A placement is decided by the control it names, as a move is: "Add the Export button above the task table"
        names no code the original defines, so only the project's UI check, or for a new control a declared check of
        it, could show it. The caption test does neither."""
        for request in ("Add the Export button above the task table.", "Show the Export button above the task table."):
            with self.subTest(request=request):
                run = self.run_request(request, [edit(self.app, st_captioned(self.app)), added(ST_CAPTION_TEST)])
                self.assert_held(run, kind="place")
                said = run.get("error") or run["proof_of_fix"]["reason"]
                self.assertIn('No project UI probe observed the original page, so whether "Export button" above the task '
                              "table names a control the original already has, where it is, and what operating it "
                              "displays are unverified.", said)
                self.assertIn("A declared UI check that reports that control missing on the original and shows it on "
                              "the candidate would show a control new with this change.", said)
                self.assertIn(ui_requests.ORDINARY, said)
                self.assertIn("To correct: " + ui_requests.CORRECT["probe"], said)
                for text in ("Set up regression testing", "module.function"):
                    self.assertNotIn(text, said)
                    self.assertNotIn(text, self.pending["question"])
                self.assertIn("this candidate can be accepted only when a declared check reports that control missing "
                              "on the original and shows it on the candidate", self.pending["question"])

    def test_naming_the_code_that_shows_the_control_does_not_make_it_a_code_change(self):
        """page() is code the original defines, but it contains text the request names ("Tasks", "Export"): it can show
        the control, so the request is still decided by the control."""
        for request in ("Move the Export button above the task table in page().",
                        "Add the Export button above the task table in `page`."):
            with self.subTest(request=request):
                run = self.run_request(request, [edit(self.app, st_captioned(self.app)), added(ST_CAPTION_TEST)])
                if request.startswith("Move"):
                    self.assert_stopped_before_planning(run, "Export button")
                    continue
                self.assert_held(run, kind="place")
                self.assertIn('It names page (board.py), code the original defines, but that code contains the text '
                              '"Tasks", which the request names too, so the request may change what a page shows.',
                              run.get("error") or run["proof_of_fix"]["reason"])

    def test_a_new_control_with_only_an_ordinary_test_is_kept_but_not_acceptable(self):
        """Without a probe, an ordinary test of a new control does not say which control it observed either. A declared
        UI check that reports the control missing on the original shows a new one (NewButtonWithoutAProbe); the probe
        does too (StreamlitWithAProbe). This test does neither, so the candidate is held with its exact patch."""
        run = self.run_request("Add an Import button above the task table.",
                               [edit(self.app, st_imported(self.app)), added(ST_IMPORT_TEST)])
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertEqual(run["proof_of_fix"]["reason_code"], "ui_request_unverified")
        self.assertEqual((self.request(run)["kind"], self.request(run)["status"]), ("place", "unverified"))
        self.assertFalse(self.ws.acceptance("board", run["id"])["eligible"])
        self.assert_exact_patch(run)
        self.assertEqual(self.repo.head("main"), self.base)

    def test_without_any_test_a_placement_stops_before_approval(self):
        run = self.run_request("Add the Export button above the task table.", [edit(self.app, st_moved(self.app))], [])
        self.assertEqual((run["status"], run["failure_category"]), ("blocked", "verification"), run.get("error"))
        self.assertIn("No check here can show the requested control, so RockFlow stopped before asking for any "
                      "approval.", run["error"])
        self.assertIn(ui_requests.ORDINARY + " To correct: " + ui_requests.CORRECT["probe"], run["error"])
        self.assertNotIn("Set up regression testing", run["error"])
        self.assertFalse(self.ws.acceptance("board", run["id"])["eligible"])
        self.assert_exact_patch(run)
        self.assertEqual(self.repo.head("main"), self.base)

    def assert_held(self, run, kind=None):
        """Accept withheld, the exact patch downloadable, the caption test recorded for what it is, and the requested
        control listed as unverified."""
        self.assertFalse(self.ws.acceptance("board", run["id"])["eligible"])
        self.assert_exact_patch(run)
        # The caption test failed on the original and passed on the candidate: real, and about something else.
        self.assertEqual(run["proof_of_fix"]["fail_to_pass"], [ADDED + "::Caption.test_the_caption_reads_all_tasks"])
        record = self.request(run)
        self.assertEqual((record["status"], record["unverified"]), ("unverified", ["control", "location", "action"]))
        if kind:
            self.assertEqual(record["kind"], kind)
        if run["status"] == "ready":
            self.assertEqual(run["proof_of_fix"]["reason_code"], "ui_request_unverified")
            with self.assertRaises(Stop):
                self.ws.accept("board", run["id"], run["commit"])
        else:
            self.assertEqual((run["status"], run["failure_category"]), ("blocked", "verification"))
            self.assertNotIn("commit", run)
        self.assertEqual(self.repo.head("main"), self.base)

    def test_without_any_test_it_stops_before_approval_and_says_what_is_missing(self):
        run = self.run_request("Move the Export button above the task table.", [edit(self.app, st_moved(self.app))], [])
        self.assert_stopped_before_planning(run, "Export button")

    def assert_exact_patch(self, run):
        """The exact candidate patch stays downloadable, whether the run is held or stopped."""
        tree = run.get("candidate_tree") or run["checkpoint"]
        patch = self.ws.candidate_patch("board", run["id"])
        self.assertEqual((patch["state"], patch["tree"]), ("changes", tree))
        self.assertEqual(patch["diff"], self.repo.diff("--src-prefix=a/", "--dst-prefix=b/", "--unified=3",
                                                       self.base, tree, complete=True))

    def test_ordinary_changes_keep_their_path(self):
        run = self.run_request("Rename the caption to All tasks.",
                               [edit(self.app, st_captioned(self.app)), added(ST_CAPTION_TEST)])
        self.assertNotIn("ui_behavior", run["proof_of_fix"])
        self.assert_accepted(run, st_captioned(self.app))

    def test_a_change_off_the_page_keeps_its_path(self):
        helper = ST_HELPER.replace(ST_APP, self.app)
        run = self.run_request("Add an open_count helper that counts the tasks not marked done.",
                               [edit(self.app, helper), added(ST_HELPER_TEST)])
        self.assertNotIn("ui_behavior", run["proof_of_fix"])
        self.assert_accepted(run, helper)


class StreamlitKeywordWithoutAProbe(StreamlitWithoutAProbe):
    """The same, with the label written as a keyword argument: st.button(label="Export")."""
    app = ST_KEYWORD


class StreamlitCodeWithoutAProbe(Board):
    """A request worded as a replacement that changes only code. It names open_count, which the original defines and
    which contains no text the request names, so it needs no UI probe: the usual evidence rules decide. The test that
    fails before and passes after must call open_count; an unrelated one does not count."""
    app = ST_COUNTING
    probe = False
    files = ST_FILES
    REQUEST = "Add a done check instead of counting every task in open_count."
    assert_exact_patch = StreamlitWithoutAProbe.assert_exact_patch

    def test_a_change_to_the_code_it_names_needs_no_ui_probe(self):
        for request in ("Add a done check to `open_count` instead of counting every task.",
                        "Add a done check in open_count() in place of counting every task."):
            with self.subTest(request=request):
                run = self.run_request(request, [edit(self.app, ST_COUNTED), added(ST_HELPER_TEST)])
                self.assert_code_change(run)
                self.assertTrue(self.ws.acceptance("board", run["id"])["eligible"])
        run = self.run_request(self.REQUEST, [edit(self.app, ST_COUNTED), added(ST_HELPER_TEST)])
        self.assert_code_change(run)
        self.assert_accepted(run, ST_COUNTED)

    def test_an_unrelated_passing_test_does_not_verify_a_change_to_the_code_it_names(self):
        self.assert_untied(self.run_request(self.REQUEST, [edit(self.app, st_captioned(self.app)),
                                                           added(ST_CAPTION_TEST)]))

    def test_a_test_that_only_refers_to_the_code_does_not_verify_it(self):
        """Finding B. The failing test names open_count, checks that it is callable and keeps a reference to it, but
        what failed on the original and passes on the candidate is the caption. open_count is unchanged."""
        self.assert_untied(self.run_request(self.REQUEST, [edit(self.app, st_captioned(self.app)),
                                                           added(ST_REFERS_TEST)]))

    def test_a_test_that_calls_the_code_and_ignores_its_result_does_not_verify_it(self):
        """Finding C. The failing test calls open_count and throws the result away. open_count changes nothing it is
        given, so the caption the test asserts on is no effect of it. open_count is unchanged."""
        self.assert_untied(self.run_request(self.REQUEST, [edit(self.app, st_captioned(self.app)),
                                                           added(ST_IGNORES_TEST)]))

    def assert_untied(self, run):
        """Blocked before Accept, the exact patch kept, and what evidence is missing said: no UI probe asked for."""
        self.assertFalse(self.ws.acceptance("board", run["id"])["eligible"])
        self.assertEqual((run["status"], run["failure_category"]), ("blocked", "verification"), run.get("error"))
        proof = run["proof_of_fix"]
        self.assertEqual((proof["status"], proof["reason_code"]), ("not_demonstrated", "unverified_request_scope"))
        self.assertEqual(proof["fail_to_pass"], [ADDED + "::Caption.test_the_caption_reads_all_tasks"])
        self.assertNotIn("ui_behavior", proof)
        self.assertIn("This request names open_count (board.py), code the original defines, but no test that fails on "
                      "the original and passes on the candidate asserts on what that code returns or changes: " + ADDED
                      + "::Caption.test_the_caption_reads_all_tasks does not. A test that only refers to the code, or "
                      "calls it and ignores what it returns, does not show the change. So what the request changes is "
                      "unverified: the exact patch stays downloadable, but Accept is withheld. To correct: "
                      + ui_requests.CORRECT["code"], run["error"])
        self.assertNotIn("UI probe", run["error"])
        self.assert_exact_patch(run)
        self.assertEqual(self.repo.head("main"), self.base)

    def test_code_named_outside_what_the_request_changes_does_not_make_it_a_code_change(self):
        """open_count is named in a clause of its own, not in what the request moves or where: the request is still
        decided by the control, which nothing here can show."""
        run = self.run_request("Move the Export button above the task table, and keep open_count as it is.",
                               [edit(self.app, ST_COUNTED), added(ST_HELPER_TEST)])
        self.assert_stopped_before_planning(run, "Export button")

    def assert_code_change(self, run, test=ADDED + "::OpenCount.test_done_tasks_are_not_counted"):
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertNotIn("ui_behavior", run["proof_of_fix"])
        self.assertEqual(run["proof_of_fix"]["fail_to_pass"], [test])
        self.assertNotIn("UI probe", self.pending["question"])


class StreamlitEffectWithoutAProbe(Board):
    """A change to code that returns nothing: what it does is seen in the argument it changes. The test asserts on that
    argument after the call, an observable effect of the code the request names, so the usual rules decide."""
    app = ST_FINISHING
    probe = False
    files = ST_FILES

    def test_an_assertion_on_an_argument_the_code_changes_verifies_it(self):
        run = self.run_request("Add a done flag in `finish` instead of the current marker.",
                               [edit(self.app, ST_FINISHED), added(ST_FINISH_TEST)])
        StreamlitCodeWithoutAProbe.assert_code_change(self, run, ADDED + "::Finish.test_a_finished_task_is_done")
        self.assert_accepted(run, ST_FINISHED)


class StreamlitLabelsWithoutAProbe(Board):
    """Finding A of Codex's review. The page function reads its words from labels.py, so its own text and its module's
    contain none of what the request names. It still shows the Export button: a request to move or place that button
    in render_board is decided by the control, and a test that runs the page and passes for its caption shows nothing
    of it. A helper in the same module that reads no label is still only code."""
    app = ST_LABELED
    probe = False
    files = dict(ST_FILES, **{"labels.py": ST_LABELS, EXISTING: ST_EXISTING.replace("board.page", "board.render_board")})
    assert_held = StreamlitWithoutAProbe.assert_held
    assert_exact_patch = StreamlitWithoutAProbe.assert_exact_patch
    CAPTION_TEST = ST_CAPTION_TEST.replace("board.page", "board.render_board")

    def test_a_label_from_another_module_is_still_the_requested_control(self):
        for request in ("Move the Export button above the task table in `render_board`.",
                        "Add the Export button above the task table in render_board()."):
            with self.subTest(request=request):
                run = self.run_request(request, [edit(self.app, st_recaptioned(self.app)), added(self.CAPTION_TEST)])
                if request.startswith("Move"):
                    self.assert_stopped_before_planning(run, "Export button")
                    continue
                self.assert_held(run, kind="place")
                said = run.get("error") or run["proof_of_fix"]["reason"]
                self.assertRegex(said, r'It names render_board \(board\.py\), code the original defines, but that code '
                                       r'reads the text "(Tasks|Export|Exported %d tasks)" from labels\.py, which the '
                                       r'request names too, so the request may change what a page shows\.')
                self.assertIn("To correct: " + ui_requests.CORRECT["probe"], said)

    def test_a_helper_beside_it_that_reads_no_label_is_still_code(self):
        counted = self.app.replace('''    total = 0
    for task in tasks:
        total += 1
    return total''', '''    return sum(1 for task in tasks if not task.get("done"))''')
        run = self.run_request("Add a done check instead of counting every task in open_count.",
                               [edit(self.app, counted), added(ST_HELPER_TEST)])
        StreamlitCodeWithoutAProbe.assert_code_change(self, run)
        self.assert_accepted(run, counted)


class StreamlitLabelsImportedWithoutAProbe(StreamlitLabelsWithoutAProbe):
    """The same, with the labels imported by name: from labels import EXPORT, EXPORTED, TITLE."""
    app = ST_LABELED_FROM


class StreamlitWithAProbe(Board):
    """The configured happy path on the Streamlit board: the project's own probe observes the page on both versions."""
    app = ST_APP
    files = ST_FILES
    probe_text = ST_PROBE

    def test_a_valid_move_that_keeps_its_click_result_is_verified_and_accepted(self):
        run = self.run_request("Move the Export button above the task table.", [edit(self.app, st_moved(self.app))])
        proof = self.assert_verified(run, st_moved(self.app))
        self.assertIn('displays the same {"status": "Exported 3 tasks"} on both', proof["reason"])

    def test_an_unrelated_passing_test_does_not_count_for_the_move(self):
        run = self.run_request("Move the Export button above the task table.",
                               [edit(self.app, st_captioned(self.app)), added(ST_CAPTION_TEST)])
        self.assert_not_met(run, 'Export (button "export" in main) is not above the task table on the candidate page')


    def test_placement_wording_for_an_existing_control_is_decided_as_its_move(self):
        run = self.run_request("Add the Export button above the task table.",
                               [edit(self.app, st_captioned(self.app)), added(ST_CAPTION_TEST)])
        self.assert_not_met(run, 'Export (button "export" in main) is not above the task table on the candidate page')
        run = self.run_request("Add the Export button above the task table.", [edit(self.app, st_moved(self.app))])
        self.assert_verified(run, st_moved(self.app))

    def test_a_genuinely_new_control_is_verified_where_the_request_puts_it(self):
        """The probe resolves Import as new and shows it above the table on the candidate; the test of it fails on the
        original and passes on the candidate for the code the page function gained."""
        run = self.run_request("Add an Import button above the task table.",
                               [edit(self.app, st_imported(self.app)), added(ST_IMPORT_TEST)])
        self.assertEqual(run["status"], "ready", run.get("error"))
        record = self.request(run)
        self.assertEqual((record["kind"], record["status"]), ("add", "verified"))
        self.assertIn('Import (button "import" in main) is new: the original page has no control matching "Import '
                      'button", and the candidate shows it above the task table.', record["reason"])
        self.assertEqual(run["proof_of_fix"]["fail_to_pass"], [ADDED + "::Import.test_the_import_button_sits_above_the_table"])
        self.assert_accepted(run, st_imported(self.app))


class StreamlitKeywordWithAProbe(StreamlitWithAProbe):
    app = ST_KEYWORD


class TwoExports(Board):
    """Two buttons labeled Export: the request is resolved to one stable id before any model call, by its region."""
    app = COLLIDING
    QUESTION = ('Which "Export" does this request mean? The original page has 2: Export (button "export_top" in '
                'toolbar); Export (button "export" in footer). Reply with its id or its region.')

    def test_colliding_labels_are_asked_about_once_and_the_answer_resolves_them(self):
        self.model = Model([[edit(COLLIDING, COLLIDING_MOVED)]])
        self.chat = self.ws.create_conversation("board")["id"]
        with patch("rockflow.conversation.load_model", return_value=self.model):
            asked = self.ws.send(self.chat, "Move Export above the task table.")
            self.assertEqual(asked["status"], "needs_input", asked.get("error"))
            self.assertEqual(asked["question"], self.QUESTION)
            self.assertNotIn("plan", self.model.roles)  # Asked before any plan or implementation call.
            self.pending = self.ws.send(self.chat, "The one in the footer.")
            self.assertTrue(self.pending.get("test_review_tree"), self.pending.get("question"))
            run = self.ws.send(self.chat, approval(self.pending))
        self.assertEqual(self.request(run)["control"], {"id": "export", "role": "button", "label": "Export",
                                                        "region": "footer"})
        self.assert_verified(run, COLLIDING_MOVED)

    def test_an_answer_that_still_does_not_single_one_out_stops(self):
        self.model = Model([[edit(COLLIDING, COLLIDING_MOVED)]])
        self.chat = self.ws.create_conversation("board")["id"]
        with patch("rockflow.conversation.load_model", return_value=self.model):
            asked = self.ws.send(self.chat, "Move Export above the task table.")
            self.assertEqual(asked["question"], self.QUESTION)
            run = self.ws.send(self.chat, "Either one.")
        self.assertEqual(run["status"], "blocked", run)
        self.assertIn("The answer did not single out one control or place.", run["error"])
        self.assertNotIn("plan", self.model.roles)
        self.assertEqual(self.repo.head("main"), self.base)

    def test_a_stated_earlier_place_or_region_singles_one_out_without_a_question(self):
        for request in ("Put Export above the task table instead of below it.",
                        "Move the footer Export above the task table."):
            with self.subTest(request=request):
                run = self.run_request(request, [edit(COLLIDING, COLLIDING_MOVED)])
                self.assertEqual(self.request(run)["control"]["id"], "export")
                self.assert_verified(run)


class WithoutAProbe(Board):
    """A project that registers no UI probe. Nothing observes the original page independently of the candidate, so a
    moved or replaced control is never verified, whatever the candidate's own tests declare. The request stops before
    planning and says which check is missing, instead of building a candidate that could not be accepted."""
    probe = False

    def test_a_declared_check_of_the_move_does_not_stand_in_for_the_probe(self):
        placement = ui_test(declared(WHERE, ABOVE, "read where it sits"), [PLACEMENT])
        for request, tests in ((MovedButton.REQUEST, moved_test()),
                               ("Put Export above the task table instead of below it.", placement)):
            with self.subTest(request=request):
                run = self.run_request(request, [edit(APP, MOVED), added(tests)])
                self.assert_stopped_before_planning(run, run["ui_requirement"]["subject"])

    def test_without_any_check_a_rewrite_stops_the_same_way(self):
        for request, verb in ((MovedButton.REQUEST, "moves"), (LONG_REPLACE, "replaces")):
            with self.subTest(request=request):
                run = self.run_request(request, [edit(APP, MOVED)], [])
                self.assert_stopped_before_planning(run, run["ui_requirement"]["subject"], verb)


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
        run = self.run_request(self.REQUEST, [edit(APP, self.COUNTED), added(UNRELATED)], [])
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


class ReworkedDisplay(Board):
    """A request about how the page reads, answered with a changed page and an ordinary test that fails on the original
    and passes on the candidate. An ordinary assertion never says what was displayed, so it cannot verify the change."""
    probe = False
    REQUEST = "Improve how the export status reads: put the number of tasks first."
    REWORDED = APP.replace("Exported %d tasks", "%d tasks exported")
    ORDINARY = ("import unittest\n\nimport board\n\n\nclass Status(unittest.TestCase):\n"
                "    def test_the_count_comes_first(self):\n"
                "        self.assertIn('2 tasks exported', board.page([{'title': 'a'}, {'title': 'b'}], {'export': '1'}))\n")
    OBSERVED = ui_test(declared(PRESS, {"status": "3 tasks exported"}, "press Export"), [ACTION])

    def test_a_display_check_is_asked_for_before_approval_and_verifies_it(self):
        run = self.run_request(self.REQUEST, [edit(APP, self.REWORDED), added(self.ORDINARY)],
                               [edit(self.ORDINARY, self.OBSERVED, ADDED)])
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertEqual((self.model.implement_calls, len(self.model.reviewed)), (2, 1))
        self.assertEqual(self.rows(run)[PRESS]["outcome"], "demonstrated")
        self.assertEqual(run["proof_of_fix"]["status"], ui_observations.DEMONSTRATED)
        asked = json.dumps(self.model.feedback[-1])
        for part in (ui_observations.DECLARATION, ui_observations.MARKER + " {", "fixture", "control", "action", "expected"):
            self.assertIn(part, asked)
        self.assert_accepted(run, self.REWORDED)

    def test_without_one_it_stays_blocked_and_says_what_would_verify_it(self):
        run = self.run_request(self.REQUEST, [edit(APP, self.REWORDED), added(self.ORDINARY)], [])
        self.assertEqual((run["status"], run["verification"]), ("blocked", "unverified_fix"), run.get("error"))
        self.assertEqual(self.model.implement_calls, 2)  # Asked once, never again.
        self.assertIn(ui_observations.DECLARATION, run["error"])
        self.assertNotIn("module.function", run["error"])
        self.assertFalse(self.ws.acceptance("board", run["id"])["eligible"])
        self.assertEqual(self.repo.head("main"), self.base)

    def test_a_display_check_that_shows_no_change_or_another_result_stays_blocked(self):
        for expected, page in ((EXPORTED, self.REWORDED), ({"status": "3 tasks exported"}, APP.replace("<h1>Tasks", "<h1>Jobs"))):
            with self.subTest(expected=expected):
                run = self.run_request(self.REQUEST, [edit(APP, page), added(self.ORDINARY)],
                                       [edit(self.ORDINARY, ui_test(declared(PRESS, expected, "press Export"), [ACTION]), ADDED)])
                self.assertEqual(run["status"], "blocked")
                self.assertNotIn("commit", run)
                self.assertEqual(self.repo.head("main"), self.base)

    def test_only_words_about_the_display_ask_for_a_display_check(self):
        for request in (self.REQUEST, "Tidy the layout of the board.", "Reword the export status.", "Fix the wrong label on the page.",
                        "Improve the user interface.", "Make the caption easier to read; improve its wording."):
            self.assertTrue(about_display(request), request)
        for request in ("Fix the export count, which is wrong by one, and improve its accuracy.",
                        "Improve the performance of the export count.", "Refine the rounding rule.", "Enhance the parser.", None):
            self.assertFalse(about_display(request), request)

    def test_a_display_check_that_reports_nothing_stays_blocked(self):
        silent = self.OBSERVED.replace("        page_driver.report(self, displayed=displayed)\n", "")
        self.assertNotEqual(silent, self.OBSERVED)
        run = self.run_request(self.REQUEST, [edit(APP, self.REWORDED), added(self.ORDINARY)],
                               [edit(self.ORDINARY, silent, ADDED)], [])
        self.assertEqual((run["status"], run["verification"]), ("blocked", "unverified_fix"), run.get("error"))
        self.assertEqual(self.rows(run)[PRESS]["outcome"], "unobserved")
        self.assertFalse(self.ws.acceptance("board", run["id"])["eligible"])

    def test_a_plan_a_fixture_and_two_formats_are_corrected_without_the_operator(self):
        """One request meets the protected test policy, a fixture that is not there, a declaration that cannot be read and
        a report line that cannot be read. Each goes back to the implementer; the operator only approves candidates."""
        missing = self.OBSERVED.replace(FIXTURE, "tests/fixtures/absent.json")
        malformed = self.OBSERVED.replace('"expected"', '"expects"', 1)
        silent = self.OBSERVED.replace("        page_driver.report(self, displayed=displayed)\n", "")
        self.model = Model([[edit(APP, self.REWORDED), added(missing)], [edit(missing, malformed, ADDED)],
                            [edit(malformed, silent, ADDED)], [edit(silent, self.OBSERVED, ADDED)]])
        planned, script = [], self.model.complete

        def complete(role, system, ctx):
            reply = script(role, system, ctx)
            if role == "plan" and "paths" in reply:
                planned.append(ctx)
                if len(planned) == 1:
                    reply["paths"] = reply["paths"] + [EXISTING]
            return reply
        self.model.complete = complete
        chat = self.ws.create_conversation("board")["id"]
        with patch("rockflow.conversation.load_model", return_value=self.model):
            first = self.ws.send(chat, self.REQUEST)
            self.assertEqual(first["status"], "needs_input", first.get("error"))
            self.assertEqual((len(planned), self.model.implement_calls), (2, 3))
            self.assertNotIn(EXISTING, first["plan"]["paths"])
            self.assertFalse(any(attempt.get("checks") for attempt in first["attempts"]))  # Found without running anything.
            told = [json.dumps(feedback) for feedback in self.model.feedback]
            self.assertIn("tests/fixtures/absent.json of " + PRESS + " is not in the candidate", told[1])
            self.assertIn("needs exactly fixture, control, action, expected", told[2])
            second = self.ws.send(chat, approval(first))
            # The page was not read: another candidate, so another approval. The first one covers nothing of it.
            self.assertEqual(second["status"], "needs_input", second.get("error"))
            self.assertNotEqual(second["test_review_tree"], first["test_review_tree"])
            self.assertIn("without reporting what the UI displayed", json.dumps(self.model.feedback[3]))
            self.assertIn(ui_observations.MARKER + " {", json.loads(json.dumps(self.model.feedback[3]))["display_check"]["format"])
            self.assertEqual(self.model.reviewed, [])
            with self.assertRaises(Stop):
                self.ws.send(chat, approval(second).replace(second["test_review_tree"], first["test_review_tree"]))
            run = self.ws.send(chat, approval(second))
        self.assertEqual(run["proof_of_fix"]["status"], ui_observations.DEMONSTRATED, run.get("error"))
        self.assertEqual((self.model.implement_calls, len(self.model.reviewed)), (4, 1))
        self.assertEqual(self.repo.git("cat-file", "blob", run["candidate_tree"] + ":" + EXISTING).decode(), EXISTING_TEST)
        self.assert_accepted(run, self.REWORDED)

    def test_a_fixture_that_stays_missing_stops_before_any_approval(self):
        missing = self.OBSERVED.replace(FIXTURE, "tests/fixtures/absent.json")
        run = self.run_request(self.REQUEST, [edit(APP, self.REWORDED), added(missing)], [])
        self.assertEqual((run["status"], run["verification"]), ("blocked", "unverified_fix"), run.get("error"))
        self.assertIn("tests/fixtures/absent.json of " + PRESS + " is not in the candidate", run["error"])
        self.assertEqual((self.model.implement_calls, self.model.reviewed), (2, []))
        self.assertNotIn("test_review_tree", run)
        self.assertFalse(any(attempt.get("checks") for attempt in run["attempts"]))
        self.assertFalse(self.ws.acceptance("board", run["id"])["eligible"])

    def test_a_declaration_that_stays_malformed_stops_before_any_approval(self):
        malformed = [self.OBSERVED.replace('"expected"', word, 1) for word in ('"expects"', '"wanted"', '"shown"', '"result"')]
        run = self.run_request(self.REQUEST, [edit(APP, self.REWORDED), added(malformed[0])],
                               *[[edit(old, new, ADDED)] for old, new in zip(malformed, malformed[1:])])
        self.assertEqual((run["status"], run["failure_category"]), ("blocked", "verification"))
        self.assertIn("needs exactly fixture, control, action, expected", run["error"])
        self.assertLessEqual(self.model.implement_calls, 3)
        self.assertNotIn("test_review_tree", run)
        self.assertEqual(self.model.reviewed, [])
        self.assertFalse(self.ws.acceptance("board", run["id"])["eligible"])

    def test_nothing_runs_without_the_approval_of_this_exact_candidate(self):
        self.model = Model([[edit(APP, self.REWORDED), added(self.ORDINARY)], [edit(self.ORDINARY, self.OBSERVED, ADDED)]])
        chat = self.ws.create_conversation("board")["id"]
        with patch("rockflow.conversation.load_model", return_value=self.model):
            pending = self.ws.send(chat, self.REQUEST)
            first, asked = pending["attempts"][0]["tree"], pending["test_review_tree"]
            self.assertNotEqual(first, asked)
            with self.assertRaisesRegex(Stop, "approve the exact tree"):  # Not the candidate before the check was added.
                self.ws.send(chat, approval(pending).replace(asked, first))
        run = self.ws.view(chat)["turns"][-1]["run"]
        self.assertEqual(run["status"], "needs_input", run.get("error"))
        self.assertFalse(any(attempt.get("checks") for attempt in run["attempts"]))
        self.assertNotIn("proof_of_fix", run)
        self.assertFalse(self.ws.acceptance("board", run["id"])["eligible"])
        self.assertEqual(self.repo.head("main"), self.base)


class OtherSubject(Board):
    """A page with Export and Print. What a declared check observes has to be what the request is about: a faithful check
    of Print, with a passing suite and review, verifies nothing about Export."""
    probe = False
    app = APP.replace("""'<button name="export">Export</button>'""",
                      """'<button name="export">Export</button><button name="print">Print</button>'""").replace(
        'if query.get("export") else ""',
        'if query.get("export") else (\'<p id="status">Printed %d tasks</p>\' % len(tasks) if query.get("print") else "")')
    REQUEST = ReworkedDisplay.REQUEST
    EXPORT = app.replace("Exported %d tasks", "%d tasks exported")
    PRINT = app.replace("Printed %d tasks", "%d tasks printed")
    BOTH = EXPORT.replace("Printed %d tasks", "%d tasks printed")
    PRINTS = PRESS.replace("export", "print")
    PRINT_ROW = declared(PRINTS, {"status": "3 tasks printed"}, "press Print", control="Print")
    PRINT_TEST = ACTION.replace("export", "print")
    EXPORT_ROW = declared(PRESS, {"status": "3 tasks exported"}, "press Export")
    PRINT_ONLY = ui_test(PRINT_ROW, [PRINT_TEST])
    EXPORT_ONLY = ui_test(EXPORT_ROW, [ACTION])

    def assert_stopped_before_approval(self, run, *shown):
        self.assertEqual((run["status"], run["verification"]), ("blocked", "unverified_fix"), run.get("error"))
        for text in shown:
            self.assertIn(text, run["error"])
        self.assertNotIn("test_review_tree", run)
        self.assertFalse(any(attempt.get("checks") for attempt in run["attempts"]))
        self.assertEqual(self.model.reviewed, [])
        self.assertFalse(self.ws.acceptance("board", run["id"])["eligible"])
        self.assertEqual(self.repo.head("main"), self.base)

    def test_a_check_of_the_requested_subject_verifies_it(self):
        run = self.run_request(self.REQUEST, [edit(self.app, self.EXPORT), added(self.EXPORT_ONLY)])
        self.assertEqual(self.model.implement_calls, 1)
        self.assertEqual(run["proof_of_fix"]["status"], ui_observations.DEMONSTRATED)
        self.assert_accepted(run, self.EXPORT)

    def test_a_check_of_something_else_never_does(self):
        run = self.run_request(self.REQUEST, [edit(self.app, self.PRINT), added(self.PRINT_ONLY)], [])
        self.assert_stopped_before_approval(run, "Print", "not what the request names")
        self.assertEqual(self.model.implement_calls, 2)  # Told once what the check has to observe.
        self.assertIn("Print", json.dumps(self.model.feedback[-1]))

    def test_after_being_told_the_right_check_verifies_it(self):
        run = self.run_request(self.REQUEST, [edit(self.app, self.PRINT), added(self.PRINT_ONLY)],
                               [edit(self.PRINT, self.EXPORT), edit(self.PRINT_ONLY, self.EXPORT_ONLY, ADDED)])
        self.assert_accepted(run, self.EXPORT)

    def test_an_unchanged_export_beside_a_changed_print_does_not_count(self):
        both = ui_test(dict(self.PRINT_ROW, **declared(PRESS, EXPORTED, "press Export", "same")), [ACTION, self.PRINT_TEST])
        run = self.run_request(self.REQUEST, [edit(self.app, self.PRINT), added(both)], [])
        self.assert_stopped_before_approval(run, "not what the request names")

    def test_a_check_that_says_export_but_operates_print_does_not_count(self):
        wrong = declared(PRESS, {"status": "3 tasks printed"}, "press Export")
        run = self.run_request(self.REQUEST, [edit(self.app, self.PRINT), added(
            ui_test(wrong, [ACTION.replace('page.press("export")', 'page.press("print")')]))], [])
        self.assert_stopped_before_approval(run, "Print")
        run = self.run_request(self.REQUEST, [edit(self.app, self.PRINT), added(
            ui_test(declared(PRESS, {"status": "3 tasks printed"}, "press Print"), [ACTION]))], [])
        self.assert_stopped_before_approval(run, "Print")

    def test_every_control_the_request_names_is_observed(self):
        request = "Improve how the export status and the print status read: put the number of tasks first."
        run = self.run_request(request, [edit(self.app, self.EXPORT), added(self.EXPORT_ONLY)], [])
        self.assert_stopped_before_approval(run, "Print")
        run = self.run_request(request, [edit(self.app, self.BOTH), added(
            ui_test(dict(self.EXPORT_ROW, **self.PRINT_ROW), [ACTION, self.PRINT_TEST]))])
        self.assert_accepted(run, self.BOTH)

    def test_what_a_request_only_mentions_is_not_its_subject(self):
        for aside in ("Improve how the export status reads, but leave Print as it is.", "Improve how the export status reads, without changing Print.",
                      "Improve how the export status reads. Do not touch Print.", "Improve how the export status reads, unlike the print one."):
            with self.subTest(aside=aside):
                run = self.run_request(aside, [edit(self.app, self.PRINT), added(self.PRINT_ONLY)], [])
                self.assert_stopped_before_approval(run, "not what the request names")

    def test_an_addition_that_changes_existing_code_is_held_to_it_too(self):
        run = self.run_request("Add a leading count to the export status.", [edit(self.app, self.PRINT), added(self.PRINT_ONLY)], [])
        self.assert_stopped_before_approval(run, "not what the request names")


class NewButton(Board):
    app = BARE
    REQUEST = "Put an Export button under the task table that reports how many tasks were exported."

    def new_button(self, test, request=REQUEST, then=()):
        return self.run_request(request, [edit(BARE, APP), added(test)], *then)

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
        request = self.request(run)
        self.assertEqual((request["kind"], request["status"]), ("add", "verified") if self.probe else ("place", "verified"))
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
        run = self.new_button(silent, then=[[]])  # Asked once to correct the report, and it changes nothing.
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


class NewButtonWithoutAProbe(NewButton):
    """A genuinely new control keeps the lighter path without a probe: the original's own run reports it missing."""
    probe = False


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


class CodeNamed(unittest.TestCase):
    """What a request names as code is read from how code is written, never from a list of words: a plain word such
    as "page", "table" or "Export" can name what a page shows as well as a function."""

    def named(self, request):
        return ui_requests.code_named(ui_requests.parse(request))

    def test_plain_words_are_never_code(self):
        for request in ("Add the Export button above the task table.", "Move the Export button above the table on the page.",
                        "Show Export above the table, e.g. near the top.", "Add a JSON export instead of the CSV one."):
            with self.subTest(request=request):
                self.assertEqual(self.named(request), [])

    def test_code_is_named_as_it_is_written(self):
        self.assertEqual(self.named("Add a done check instead of counting every task in open_count."), ["open_count"])
        self.assertEqual(self.named("Add a constant above the `Board` class."), ["Board"])
        self.assertEqual(self.named("Move the Export button above the task table in page()."), ["page"])
        self.assertEqual(self.named("Put the helper above main in board.py."), ["board.py"])
        self.assertEqual(self.named("Use loadTasks instead of tasks.read in the page."), ["loadTasks", "tasks.read"])
        # Only what the request places, moves or replaces, and where: not its other clauses.
        self.assertEqual(self.named("Move the Export button above the task table, and keep open_count as it is."), [])
        self.assertEqual(self.named("Add a done check to open_count instead of counting every task."), ["open_count"])

    def test_named_code_is_a_code_change_only_when_it_can_show_no_text_the_request_names(self):
        parsed = ui_requests.parse("Move the Export button above the task table in page().")
        page = dict(name="page", path="board.py", texts=[("Export", "board.py"), ("Exported %d tasks", "board.py")],
                    unread=[])
        self.assertEqual(ui_requests.code_only(parsed, [page]),
                         {"shows": dict(name="page", path="board.py", text="Export")})
        self.assertEqual(ui_requests.code_only(parsed, [dict(page, texts=[("Export", "labels.py")])]),
                         {"shows": {"name": "page", "path": "board.py", "text": "Export", "from": "labels.py"}})
        parsed = ui_requests.parse("Add a done check instead of counting every task in open_count.")
        count = dict(name="open_count", path="board.py", texts=[], unread=[])
        self.assertEqual(ui_requests.code_only(parsed, [count]), {"code": [dict(name="open_count", path="board.py")]})
        self.assertEqual(ui_requests.code_only(parsed, [dict(count, unread=["LABEL is bound nowhere"])]),
                         {"unread": dict(name="open_count", path="board.py", what="LABEL is bound nowhere")})
        self.assertIsNone(ui_requests.code_only(parsed, []))


class ShownText(unittest.TestCase):
    """What named code can show is read from the original's own files by name, wherever its text is kept."""

    def shown(self, sources, path, name):
        modules = {where: ast.parse(text) for where, text in sources.items() if where.endswith(".py")}
        files = sorted(sources)
        node = ui_requests.defined(modules[path], name)[0]
        callers = [(where, call) for where in files if where in modules
                   for call in ui_requests.calls_to(modules[where], name)]
        texts, unread = ui_requests.reach(modules.get, files, sources.get, path, node, callers)
        return sorted({text for text, _ in texts}), unread

    def test_labels_from_another_module_are_read_whichever_way_they_are_imported(self):
        for app in (ST_LABELED, ST_LABELED_FROM):
            with self.subTest(app=app.splitlines()[3]):
                sources = {"board.py": app, "labels.py": ST_LABELS}
                self.assertEqual(self.shown(sources, "board.py", "render_board"),
                                 (["Export", "Exported %d tasks", "Tasks"], []))
                self.assertEqual(self.shown(sources, "board.py", "open_count"), ([], []))  # It reads no label.

    def test_a_table_of_labels_a_package_and_a_re_export(self):
        page = 'from ui import LABELS\nimport streamlit as st\n\n\ndef page():\n    st.button(LABELS["b1"])\n'
        sources = {"app/board.py": page, "ui/__init__.py": "from .words import LABELS\n",
                   "ui/words.py": 'LABELS = {"b1": "Export", "b2": "Import"}\n'}
        self.assertEqual(self.shown(sources, "app/board.py", "page"), (["Export", "Import", "b1", "b2"], []))

    def test_what_the_own_callers_pass_is_read(self):
        page = "import streamlit as st\n\n\ndef page(tasks, label):\n    st.button(label)\n"
        caller = "import board\nimport labels\n\n\ndef main():\n    label = labels.EXPORT\n    board.page([], label)\n"
        sources = {"board.py": page, "main.py": caller, "labels.py": ST_LABELS}
        self.assertEqual(self.shown(sources, "board.py", "page"), (["Export"], []))

    def test_a_method_shows_what_its_class_sets(self):
        page = ('import streamlit as st\n\n\nclass Board:\n    def __init__(self):\n        self.label = "Export"\n\n'
                "    def render(self):\n        st.button(self.label)\n")
        self.assertEqual(self.shown({"board.py": page}, "board.py", "render"), (["Export"], []))

    def test_a_data_file_the_code_names_is_read(self):
        page = ('import json\nfrom pathlib import Path\nimport streamlit as st\n\n'
                'WORDS = json.loads(Path(__file__).with_name("words.json").read_text())\n\n\n'
                'def page():\n    st.button(WORDS["b1"])\n')
        sources = {"board.py": page, "words.json": '{"b1": "Export"}'}
        self.assertEqual(self.shown(sources, "board.py", "page"), (["Export", "b1", "words.json"], []))

    def test_what_cannot_be_read_is_said_and_never_assumed_absent(self):
        page = "import streamlit as st\nimport labels\n\n\ndef page():\n    st.button(LABEL)\n    st.title(labels.TITLE)\n"
        modules = {"board.py": ast.parse(page)}
        texts, unread = ui_requests.reach(modules.get, ["board.py", "labels.py"], {}.get, "board.py",
                                          ui_requests.defined(modules["board.py"], "page")[0])
        self.assertEqual(texts, [])
        self.assertEqual(sorted(unread), ["LABEL is bound nowhere in the original's source",
                                          "labels.py could not be read"])


class AssertionTie(unittest.TestCase):
    """A test shows a change to the code a request names only when its failing assertion depends on what that code
    returns or changes: referring to it, or calling it and ignoring what it returns, is not enough."""

    def tied(self, test, case, name="open_count", app=ST_COUNTING, lines=()):
        sources = {"board.py": ast.parse(app), "tests/streamlit.py": ast.parse(ST_STUB), ADDED: ast.parse(test)}
        code = [dict(leaf=name, path="board.py", module=False, top=True,
                     definitions=ui_requests.defined(sources["board.py"], name))]
        return ui_requests.tied(sources[ADDED], ADDED + "::" + case, code, lines, sources.get, sorted(sources))

    def test_codex_findings_b_and_c_and_the_caption_test(self):
        for test in (ST_REFERS_TEST, ST_IGNORES_TEST, ST_CAPTION_TEST):
            with self.subTest(test=test):
                self.assertFalse(self.tied(test, "Caption.test_the_caption_reads_all_tasks"))

    def test_an_assertion_on_what_the_code_returns(self):
        self.assertTrue(self.tied(ST_HELPER_TEST, "OpenCount.test_done_tasks_are_not_counted"))
        head = "import unittest\n\nimport board\n\n\nclass T(unittest.TestCase):\n    def test_it(self):\n"
        for body in ("        count = board.open_count([])\n        self.assertEqual(count, 0)\n",
                     "        helper = board.open_count\n        self.assertEqual(helper([]), 0)\n",
                     "        rows = []\n        rows.append(board.open_count([]))\n        self.assertEqual(rows, [0])\n",
                     "        self.result = board.open_count([])\n        self.assertEqual(self.result, 0)\n",
                     "        assert board.open_count([]) == 0\n",
                     "        with self.assertRaises(TypeError):\n            board.open_count(None)\n",
                     "        self.assertRaises(TypeError, board.open_count, None)\n",
                     "        from board import open_count as count\n        self.assertEqual(count([]), 0)\n"):
            with self.subTest(body=body):
                self.assertTrue(self.tied(head + body, "T.test_it"))
        for body in ("        helper = board.open_count\n        self.assertIsNotNone(helper)\n",
                     "        board.open_count([])\n        self.assertEqual(len([]), 0)\n",
                     '        self.assertTrue(hasattr(board, "open_count"))\n',
                     # The same name in another module is not the code the request names.
                     "        tally = Counter()\n        self.assertEqual(tally.open_count([]), 0)\n"):
            with self.subTest(body=body):
                self.assertFalse(self.tied(head + body, "T.test_it"))

    def test_an_assertion_on_an_argument_the_code_changes(self):
        self.assertTrue(self.tied(ST_FINISH_TEST, "Finish.test_a_finished_task_is_done", "finish", ST_FINISHED))
        printing = ST_FINISHED.replace('task["done"] = True', "print(task)")
        self.assertFalse(self.tied(ST_FINISH_TEST, "Finish.test_a_finished_task_is_done", "finish", printing))

    def test_running_it_through_the_projects_own_code_that_calls_it(self):
        self.assertTrue(self.tied(ST_CAPTION_TEST, "Caption.test_the_caption_reads_all_tasks", "page"))
        self.assertFalse(self.tied(ST_CAPTION_TEST.replace("streamlit.run(board.page, ", "(callable(board.page), "),
                                   "Caption.test_the_caption_reads_all_tasks", "page"))

    def test_the_assertion_that_failed_on_the_original_decides(self):
        test = ST_CAPTION_TEST.replace('        self.assertIn("All tasks"',
                                       '        self.assertEqual(board.open_count([]), 0)\n        self.assertIn("All tasks"')
        lines = test.splitlines()
        caption = next(number for number, line in enumerate(lines, 1) if '"All tasks"' in line)
        count = next(number for number, line in enumerate(lines, 1) if "open_count([])" in line)
        case = "Caption.test_the_caption_reads_all_tasks"
        self.assertFalse(self.tied(test, case, lines=[caption]))
        self.assertTrue(self.tied(test, case, lines=[count]))
        self.assertTrue(self.tied(test, case))  # Without a recorded frame, any assertion in the test.


class RequestReading(unittest.TestCase):
    """How a request is resolved against the original page: by what the page has, never by a verb alone."""
    PAGE = {"fixture": FIXTURE, "actions": {}, "elements": [
        dict(id="heading", role="heading", label="Tasks", region="main"),
        dict(id="tasks", role="table", label="Tasks", region="main"),
        dict(id="export", role="button", label="Export", region="main"),
        dict(id="print", role="button", label="Print", region="main")]}
    TWO_EXPORTS = {"fixture": FIXTURE, "actions": {}, "elements": [
        dict(id="export_top", role="button", label="Export", region="toolbar"),
        dict(id="heading", role="heading", label="Tasks", region="main"),
        dict(id="tasks", role="table", label="Tasks", region="main"),
        dict(id="export", role="button", label="Export", region="footer")]}

    def resolved(self, request, page=None, answers=()):
        parsed = ui_requests.parse(request)
        return parsed and ui_requests.resolve(parsed, page or self.PAGE, answers)

    def test_a_named_probe_that_resolved_nothing_is_never_read_as_a_resolved_control(self):
        """A probe that failed on the original, and a record written before failures were marked, describe, verify and
        apply as missing evidence; none of them is read as naming a control, place or anchor."""
        records = [ui_requests.unresolved(ui_requests.parse(text), "ui-probe", "it exited 3")
                   for text in ("Move Export above the task table.", SHORT_REPLACE, "Put an Archive button under the task table.")]
        records += [dict(ui_requests.unresolved(ui_requests.parse(text)), probe="ui-probe")
                    for text in ("Move Export above the task table.", SHORT_REPLACE, "Put an Archive button under the task table.")]
        self.assertEqual([record["kind"] for record in records], ["move", "replace", "place"] * 2)
        for record in records:
            with self.subTest(record=record):
                self.assertFalse(ui_requests.resolved(record))
                described = ui_requests.describe(record)
                self.assertIn("but the project's UI probe (ui-probe) did not report the original page", described)
                self.assertIn("Which control it names is unresolved, so this candidate is kept with its patch but cannot "
                              "be accepted.", described)
                verdict = ui_requests.verify(record, self.PAGE, self.PAGE, True)
                self.assertEqual(verdict[0], ui_requests.UNVERIFIED)
                self.assertEqual(verdict[2:], (["control", "location", "action"], "report"))
                proof = dict(status="observed_pair", reason="A named test failed before and passed after.")
                ui_requests.apply(proof, record, verdict, {})
                self.assertEqual((proof["status"], proof["reason_code"]), ("manual_preview", "ui_request_unverified"))
                item, = proof["ui_behavior"]["request"]["items"]
                self.assertEqual(item["test"], "request::" + record["subject"])
        self.assertTrue(ui_requests.resolved(self.resolved("Move Export above the task table.") | {"probe": "ui-probe"}))

    def test_without_a_probe_the_original_source_says_whether_a_control_exists(self):
        def line(path, number, text):
            return f"base:{path}\0{number}\0{text}\n"
        raw = (line("board.py", 9, "    table = '<table><caption>Tasks</caption>' + rows + '</table>'")
               + line("board.py", 10, "    buttons = '<button name=\"export\">Export</button><button name=\"print\">Print</button>'")
               + line("board.py", 11, "    title = '<h1>Tasks</h1>' + '<td>%s</td>'")
               + line("tests/test_board.py", 3, "    <button>Archive</button>")
               + line("README.md", 1, "<button>Archive</button>"))
        page = ui_requests.page_text(raw, "base", lambda path: path.startswith("tests/"))
        self.assertEqual([(row["label"], row["path"], row["roles"]) for row in page["labels"]],
                         [("Tasks", "board.py", ["caption", "table"]), ("Export", "board.py", ["button"]),
                          ("Print", "board.py", ["button"]), ("Tasks", "board.py", ["h1", "heading"])])
        self.assertEqual(page["roles"], ["button", "caption", "h1", "heading", "table"])

        def shown(text):
            return [row["label"] for row in ui_requests.on_page(ui_requests.parse(text), page)]
        for text in ("Move Export above the task table.", "Move Export above the table.",
                     "Put Export above the task table instead of below it.", SHORT_REPLACE, LONG_REPLACE,
                     "Replace the Export button with an Export shortcut.", "Add an Export shortcut instead of the Export button."):
            with self.subTest(text=text):
                self.assertEqual(shown(text), ["Export"])
        cut = raw + "base:board.py\0" + "12\0" + "    more = '<button>Arch"  # The size bound cut this record off.
        self.assertEqual(ui_requests.page_text(cut, "base", lambda path: path.startswith("tests/")), page)
        for text in ("Move the parse helper above the main function.", "Move export_rows above main().",
                     "Use JSON instead of pickle for the cache.", "Replace the tasks cache with a dict.",
                     "Replace print calls with logging.", "Put the retry loop inside the client instead of the caller.",
                     "Move the Archive button above the task table.", "Rename the table caption to All tasks."):
            with self.subTest(text=text):
                self.assertEqual(shown(text) if ui_requests.parse(text) else [], [])

    def test_the_original_source_is_read_from_the_original_commit_by_one_bounded_git_grep(self):
        from rockflow import engine
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        project = Path(tmp.name) / "board"
        files = {"board.py": "page = '<caption>Tasks</caption>'\nbuttons = '<button name=\"export\">Export</button>'\n",
                 "ui pages/view.py": "link = '<a title=\"Settings\" href=\"#\">'\nrefresh = button(label=\"Refresh\")\n",
                 "tests/test_board.py": "EXPECTED = '<button>Archive</button>'\n", "README.md": "<button>Archive</button>\n",
                 "notes.txt": "<button>Archive</button>\n", "plain.py": "x = 1\n"}
        for name, content in files.items():
            (project / name).parent.mkdir(parents=True, exist_ok=True)
            (project / name).write_text(content)
        (project / "logo.bin").write_bytes(b"\0\1<button>Archive</button>\n")  # Binary: never read.
        repo = GitRepo(project)
        repo.init("main")
        repo.git("config", "user.name", "Fictional board author")
        repo.git("config", "user.email", "board@example.invalid")
        repo.git("add", ".")
        repo.git("commit", "-m", "A fictional task board")
        base = repo.head("main")
        (project / "board.py").write_text("buttons = '<button>Archive</button>'\n")  # Uncommitted: never read.
        page = engine.Engine._page_text(repo, base)
        self.assertEqual([(row["label"], row["path"]) for row in page["labels"]],
                         [("Tasks", "board.py"), ("Export", "board.py"), ("Settings", "ui pages/view.py"),
                          ("Refresh", "ui pages/view.py")])
        self.assertEqual(page["roles"], ["a", "button", "caption", "link", "table"])
        first = len(f"{base}:README.md\0" "1\0" "<button>Archive</button>\n"  # Git lists README.md first.
                    f"{base}:board.py\0" "1\0" "page = '<caption>Tasks</caption>'\n")
        with patch.object(engine, "PAGE_TEXT_BYTES", first + 20):  # A bounded read keeps whole records only.
            self.assertEqual([row["label"] for row in engine.Engine._page_text(repo, base)["labels"]], ["Tasks"])
        empty = Path(tmp.name) / "empty"
        (empty / "app.py").parent.mkdir()
        (empty / "app.py").write_text("x = 1\n")
        other = GitRepo(empty)
        other.init("main")
        other.git("config", "user.name", "Fictional board author")
        other.git("config", "user.email", "board@example.invalid")
        other.git("add", ".")
        other.git("commit", "-m", "No markup")
        self.assertEqual(engine.Engine._page_text(other, other.head("main")), dict(labels=[], roles=[]))

    def test_the_kind_comes_from_the_original_page(self):
        for request in ("Move Export above the task table.", "Put Export above the task table instead of below it.",
                        "Place the Export button over the table.", "Have the Export button sit above the tasks table.",
                        "Layout only: move the Export button above the task table.",
                        "Please put Export on top of the tasks table."):
            with self.subTest(request=request):
                found = self.resolved(request)
                self.assertEqual((found["kind"], found["control"]["id"], found["place"]["anchor"]["id"]),
                                 ("move", "export", "tasks"))
        for request in (SHORT_REPLACE, LONG_REPLACE, "Replace the Export button with an Export link.",
                        "Show an Export link instead of the Export button."):
            with self.subTest(request=request):
                found = self.resolved(request)
                self.assertEqual((found["kind"], found["replaced"]["id"]), ("replace", "export"))
        found = self.resolved("Put a Share button under the task table.")
        self.assertEqual((found["kind"], found["subject"], found["place"]["anchor"]["id"]), ("add", "Share button", "tasks"))
        # A place the control already has only says which control is meant; other wording places nothing.
        for request in ("Fix the Export button below the task table so it counts every task.",
                        "Add header-row handling to the Export status.", "Move the helper into utils.py.",
                        "Use json instead of pickle.", "Show the count after the export finishes.",
                        "Replace the loop with a comprehension.",
                        "The Print button is broken: pressing it does nothing. Fix it."):
            with self.subTest(request=request):
                self.assertIsNone(self.resolved(request))

    def test_one_focused_question_where_the_request_does_not_single_out_a_control_or_place(self):
        self.assertIn("is already below the task table on the original page",
                      self.resolved("Move Export below the task table.")["question"])
        self.assertIn("Where should Export", self.resolved("Move Export.")["question"])
        self.assertIn("does not match a control on the original page",
                      self.resolved("Move Export above the sidebar.")["question"])
        self.assertIn("is not above the task table. Where is the one",
                      self.resolved("Put Export below the task table instead of above it.")["question"])

    def test_colliding_labels_are_resolved_by_a_stated_place_region_or_answer(self):
        self.assertEqual(self.resolved("Move Export above the task table.", self.TWO_EXPORTS)["question"],
                         TwoExports.QUESTION)
        # A region that shares a word with the anchor ("tasks") is not named by the request: it still asks.
        regions = dict(self.TWO_EXPORTS, elements=[dict(row, region="tasks") if row["id"] == "export_top" else row
                                                   for row in self.TWO_EXPORTS["elements"]])
        self.assertIn("Reply with its id or its region.", self.resolved("Move Export above the task table.", regions)["question"])
        for request, answers in (("Move Export above the task table.", ["The one in the footer."]),
                                 ("Move Export above the task table.", ["export"]),
                                 ("Move the footer Export above the task table.", []),
                                 ("Put Export above the task table instead of below it.", [])):
            with self.subTest(request=request, answers=answers):
                found = self.resolved(request, self.TWO_EXPORTS, answers)
                self.assertEqual((found["kind"], found["control"]["id"]), ("move", "export"))

    def test_without_a_probe_only_the_words_say_what_is_placed(self):
        kinds = {request: (ui_requests.unresolved(ui_requests.parse(request)) or {}).get("kind")
                 for request in ("Move Export above the task table.", "Put Export above the task table instead of below it.",
                                 SHORT_REPLACE, "Put Export above the task table.",
                                 "Fix the total below the task table so it counts every task.")}
        self.assertEqual(list(kinds.values()), ["move", "move", "replace", "place", None])

    def test_what_the_request_says_about_the_result(self):
        for request in ("Move Export above the task table.", MovedButton.REQUEST, SHORT_REPLACE):
            self.assertEqual(ui_requests.parse(request)["result"], "same")
        quoted = ui_requests.parse('Replace the Export button with an Export link that shows "3 tasks exported".')
        self.assertEqual((quoted["result"], quoted["quoted"]), ("changed", ["3 tasks exported"]))

    def probe(self, elements, actions):
        return {"fixture": FIXTURE, "elements": [dict(id=i, role=r, label=l, region="main") for i, r, l in elements],
                "actions": {name: {"before": {"status": ""}, "after": {"status": text}} for name, text in actions.items()}}

    def test_a_move_is_verified_only_for_the_same_control_its_place_and_its_result(self):
        below = [("tasks", "table", "Tasks"), ("export", "button", "Export"), ("print", "button", "Print")]
        above = [("export", "button", "Export"), ("tasks", "table", "Tasks"), ("print", "button", "Print")]
        exported, printed = {"export": "Exported 3 tasks", "print": "Printed"}, {"export": "Exported 3 tasks"}
        req = dict(ui_requests.resolve(ui_requests.parse("Move Export above the task table."), self.probe(below, exported)),
                   probe="ui-probe")

        def verdict(after, actions=exported, original=below, same=True):
            return ui_requests.verify(req, self.probe(original, exported), self.probe(after, actions), same)[0]

        self.assertEqual(verdict(above), "verified")
        self.assertEqual(verdict(below), "contradicted")  # Stayed put.
        self.assertEqual(verdict(above, {"export": "3 tasks exported"}), "contradicted")  # Its result changed.
        self.assertEqual(verdict(above, {"print": "Printed"}), "unverified")  # Not operated on the candidate.
        self.assertEqual(verdict(above, {"export": ""}), "unverified")  # Operating it changed nothing observed.
        self.assertEqual(verdict([("export_now", "button", "Export")] + above[1:]), "unverified")  # Another id.
        self.assertEqual(verdict([row for row in above if row[0] != "tasks"]), "unverified")  # The anchor is gone.
        self.assertEqual(verdict(above, same=False), "unverified")  # Not one fixture on both versions.
        self.assertEqual(ui_requests.verify(req, {"error": "it did not run"}, self.probe(above, printed), True)[0],
                         "unverified")
        self.assertEqual(ui_requests.verify(dict(req, probe=None), None, None, False)[0], "unverified")

    def test_the_probe_report_is_validated(self):
        good = self.probe([("export", "button", "Export")], {"export": "Exported"})
        self.assertEqual(ui_requests.read("x\nROCKFLOW_UI_PROBE " + json.dumps(good) + "\n"), good)
        line = "ROCKFLOW_UI_PROBE " + json.dumps(good)
        for output, why in (("", "printed no"), (line + "\n" + line, "not one"), ("ROCKFLOW_UI_PROBE {", "not JSON"),
                            ("ROCKFLOW_UI_PROBE " + json.dumps(dict(good, extra=1)), "exactly fixture"),
                            ("ROCKFLOW_UI_PROBE " + json.dumps(dict(good, fixture="../x.json")), "one data file"),
                            ("ROCKFLOW_UI_PROBE " + json.dumps(dict(good, elements=good["elements"] * 2)), "same id"),
                            ("ROCKFLOW_UI_PROBE " + json.dumps(dict(good, actions={"print": {"before": 1, "after": 2}})),
                             "element ids")):
            with self.subTest(why=why):
                self.assertIn(why, ui_requests.read(output)["error"])

    def test_a_probe_must_be_a_behavioral_baseline_check_that_protects_its_files(self):
        from rockflow.core import Check
        probe = dict(name="ui-probe", argv=["python", PROBE], kind="behavioral", baseline=True, ui_probe=True,
                     protected_paths=[PROBE])
        self.assertTrue(Check.parse(probe).ui_probe)
        self.assertTrue(Check.parse(probe).contract()["ui_probe"])
        self.assertNotIn("ui_probe", Check.parse(dict(probe, ui_probe=False)).contract())
        for broken in (dict(probe, baseline=False), dict(probe, protected_paths=[]), dict(probe, kind="static"),
                       dict(probe, ui_probe="yes")):
            with self.assertRaisesRegex(Stop, "ui_probe"):
                Check.parse(broken)


class ChecklistWording(unittest.TestCase):
    """HTML Preview runs no scripts: a checklist uses it to inspect layout only, and verifies a click with the
    project's UI check or a running disposable copy of the app. Nothing asks for scripts to be enabled in Preview."""

    def test_preview_is_for_layout_and_clicks_are_verified_elsewhere(self):
        move = ui_requests.resolve(ui_requests.parse("Move Export above the task table."), RequestReading.PAGE)
        replace = ui_requests.resolve(ui_requests.parse(SHORT_REPLACE), RequestReading.PAGE)
        row = dict(fixture={"path": FIXTURE, "origin": "project"}, control="Export", action="press Export",
                   expected={"status": "Exported 3 tasks"})
        moved = dict(row, original="moved", expected={"location": "above the table", "result": "Exported 3 tasks"})
        steps = (ui_requests._steps(move, ["Unverified."]) + ui_requests._steps(replace, ["Unverified."])
                 + ui_observations._steps(row) + ui_observations._steps(moved)
                 + ui_observations._steps(dict(row, fixture={"path": FIXTURE, "origin": "changed"}))
                 + ui_observations._move_steps("Export") + [ui_observations.CORRECTIONS["skipped"]]
                 + [step for item in ui_observations.pending_items(dict(proof_of_fix=dict(status="manual_preview", ui_behavior=dict(
                     observations={}, binding={}, request=dict(status="unverified", subject="Export")))))
                    for step in item["steps"]])
        for step in steps:
            with self.subTest(step=step):
                self.assertNotRegex(step, r"(?i)\b(?:operate|press|click|select)\w*\b[^.]*\bin (?:HTML )?Preview\b")
                self.assertNotRegex(step, r"(?i)\benabl\w*\b[^.]*\bscripts?\b")
                if "Preview" in step:
                    self.assertRegex(step, r"HTML Preview (?:runs no scripts|can show this layout)|place in HTML Preview")
        clicks = [step for step in steps if "the project's UI check or a running disposable copy of the app" in step]
        self.assertGreaterEqual(len(clicks), 8)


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
