"""One fixture-dependent UI behavior, verified by what the page displays on the original and on the candidate.

A fictional orchard work board has a Breakdown page: a Team filter above a table of tasks and a count. On the
original, selecting a team shows no tasks. The project owns a small stand-in browser (tests/browser.py) and a
fixture (tests/fixtures/orchard_tasks.json). The candidate fixes the filter and adds one test that operates the
Team control and compares the rows and count the page then displays. The application is not reshaped for the check.

Model replies are scripted. Git, the unittest runs on the local runner, approvals and acceptance are real and stay
inside the temporary directory.
"""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from example.dashboard.fixture import MODELS
from rockflow import ui_observations
from rockflow.core import Stop, load, save
from rockflow.dashboard import view
from rockflow.git import GitRepo
from rockflow.onboarding import regression_check
from rockflow.workspace import RUNNER, Workspace, task_status
import test_requested_checks as parsers
from test_verification_workflow import HAS_STREAMLIT, ROOT, approval


REQUEST = ("In the Breakdown view, selecting a team in the Team filter shows no tasks. "
           "Fix it so that team's tasks and their count are shown.")
FEATURE = "Add a Team filter to the Breakdown view so choosing a team lists only that team's tasks."
SOURCE = "breakdown.py"
DRIVER = "tests/browser.py"
FIXTURE = "tests/fixtures/orchard_tasks.json"
EXISTING = "tests/test_breakdown.py"
ADDED = "tests/test_breakdown_filter.py"
TEST = "TeamFilter.test_selecting_garden_shows_its_tasks"
LABEL = ADDED + "::" + TEST
EXPECTED = {"rows": ["Prune the apple trees", "Mulch the beds"], "count": "2 of 5 tasks"}
TASKS = [
    {"title": "Prune the apple trees", "team": "garden", "owner": "Wren", "hours": 3},
    {"title": "Press the cider apples", "team": "cellar", "owner": "Sorrel", "hours": 5},
    {"title": "Mulch the beds", "team": "garden", "owner": "Wren", "hours": 2},
    {"title": "Label the bottles", "team": "cellar", "owner": "Sorrel", "hours": 1},
    {"title": "Mend the orchard gate", "team": "yard", "owner": "Tansy", "hours": 4},
]
APP = '''"""The Breakdown view of a fictional orchard work board, as the page a browser is sent."""
import html


def page(tasks, query=None):
    """The Breakdown page for one request. query holds the submitted form values, such as {"team": "garden"}."""
    selected = (query or {}).get("team", "all")
    teams = sorted({task["team"] for task in tasks})
    shown = [task for task in tasks if selected in ("all", task["owner"])]
    options = "".join('<option value="%s"%s>%s</option>' % (
        html.escape(team), " selected" if team == selected else "", html.escape(team.title())) for team in ["all"] + teams)
    rows = "".join('<tr class="task"><td>%s</td><td>%s</td><td>%d</td></tr>' % (
        html.escape(task["title"]), html.escape(task["team"]), task["hours"]) for task in shown)
    return ('<form><label for="team">Team</label><select id="team" name="team">' + options + "</select></form>"
            + '<p id="count">%d of %d tasks</p><table id="breakdown">%s</table>' % (len(shown), len(tasks), rows))
'''
FIXED = APP.replace('task["owner"])]', 'task["team"])]')
# The filter now matches the team, and then wrongly drops the short tasks: one garden task instead of two.
STILL_WRONG = APP.replace('task["owner"])]', 'task["team"]) and (selected == "all" or task["hours"] > 2)]')
# A page that never had the control: no form at all.
BARE = APP.replace('''('<form><label for="team">Team</label><select id="team" name="team">' + options + "</select></form>"
            + ''', "(")
BROWSER = '''"""A small stand-in for a browser: it reads the page, operates a control and reads what is displayed."""
import atexit
from html.parser import HTMLParser
import json
import sys


class MissingControl(LookupError):
    pass


class _Page(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.controls, self.rows, self.texts = {}, [], {}
        self._select = self._cell = self._text = None
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "select":
            self._select = attrs.get("name")
            self.controls[self._select] = []
        elif tag == "option" and self._select is not None:
            self.controls[self._select].append(attrs.get("value"))
        elif tag == "tr" and attrs.get("class") == "task":
            self.rows.append([])
        elif tag == "td" and self.rows:
            self._cell = ""
        elif tag == "p" and attrs.get("id"):
            self._text = attrs["id"]
            self.texts[self._text] = ""

    def handle_endtag(self, tag):
        if tag == "select":
            self._select = None
        elif tag == "td" and self._cell is not None:
            self.rows[-1].append(self._cell)
            self._cell = None
        elif tag == "p":
            self._text = None

    def handle_data(self, data):
        if self._cell is not None:
            self._cell += data
        elif self._text is not None:
            self.texts[self._text] += data


class Browser:
    """Requests a page with its data, as a visitor's browser would, and submits its form when a control changes."""

    def __init__(self, render, data):
        self.render, self.data, self.query = render, data, {}
        self.page = _Page(render(data))

    def select(self, control, value):
        if value not in self.page.controls.get(control, ()):
            raise MissingControl("The page has no %s control offering %s" % (control, value))
        self.query[control] = value
        self.page = _Page(self.render(self.data, dict(self.query)))

    def rows(self):
        return [cells[0] for cells in self.page.rows]

    def text(self, element):
        return self.page.texts.get(element, "")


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
EXISTING_TEST = '''import json
from pathlib import Path
import unittest

import breakdown
import browser

TASKS = json.loads((Path(__file__).parent / "fixtures" / "orchard_tasks.json").read_text())


class Breakdown(unittest.TestCase):
    def test_every_task_is_listed_before_a_team_is_chosen(self):
        page = browser.Browser(breakdown.page, TASKS)
        self.assertEqual((len(page.rows()), page.text("count")), (5, "5 of 5 tasks"))
'''
UI_TEST = '''import json
from pathlib import Path
import unittest

import breakdown
import browser

ROCKFLOW_UI_OBSERVATIONS = {
    "TeamFilter.test_selecting_garden_shows_its_tasks": {
        "fixture": "tests/fixtures/orchard_tasks.json",
        "control": "Team",
        "action": "select Garden",
        "expected": {"rows": ["Prune the apple trees", "Mulch the beds"], "count": "2 of 5 tasks"},
    },
}
TASKS = json.loads((Path(__file__).parent / "fixtures" / "orchard_tasks.json").read_text())


class TeamFilter(unittest.TestCase):
    def test_selecting_garden_shows_its_tasks(self):
        expected = ROCKFLOW_UI_OBSERVATIONS["TeamFilter.test_selecting_garden_shows_its_tasks"]["expected"]
        page = browser.Browser(breakdown.page, TASKS)
        try:
            page.select("team", "garden")
        except browser.MissingControl as missing:
            browser.report(self, "missing_control")
            self.fail(str(missing))
        displayed = {"rows": page.rows(), "count": page.text("count")}
        browser.report(self, displayed=displayed)
        self.assertEqual(displayed, expected)
'''
SKIPPED_TEST = UI_TEST.replace("import unittest\n", "import shutil\nimport unittest\n").replace(
    "    def test_selecting_garden", '    @unittest.skipUnless(shutil.which("orchard-ui-driver"), '
    '"the orchard UI driver is not installed here")\n    def test_selecting_garden')
UNREPORTED_TEST = UI_TEST.replace("        browser.report(self, displayed=displayed)\n", "")
# It reaches for a helper only the candidate has, so the original cannot even import it.
IMPORTING_TEST = UI_TEST.replace("import breakdown\n", "import breakdown\nfrom breakdown import team_tasks\n")


class Model:
    """A scripted implementer: `rounds` holds the edits of each implementation call, the last one repeating."""
    label = "scripted orchard change"

    def __init__(self, rounds):
        self.rounds, self.implement_calls, self.reviewed = rounds, 0, []

    def for_model(self, entry):
        return self

    def complete(self, role, system, ctx):
        if role == "intake":
            return {"action": "change", "target": "orchard"}
        if role in ("plan", "implement") and not ctx["observations"]:
            return {"inspect": {"reads": [SOURCE, DRIVER]}}
        if role == "plan":
            return dict(summary="Filter the Breakdown tasks by the chosen team", steps=["Fix the filter and check the page."],
                        paths=sorted({edit["path"] for edits in self.rounds for edit in edits}), checks=[])
        if role == "implement":
            edits = self.rounds[min(self.implement_calls, len(self.rounds) - 1)]
            self.implement_calls += 1
            return dict(summary="Filter the Breakdown tasks by the chosen team", edits=[dict(edit) for edit in edits])
        if role == "review":
            self.reviewed.append(ctx)
            return dict(verdict="pass", findings=[], summary="The filter change matches the request.")
        raise AssertionError(role)


FIX = dict(path=SOURCE, old=APP, new=FIXED)


def added(text, path=ADDED):
    return dict(path=path, old="", new=text)


class OrchardProject(unittest.TestCase):
    app = APP
    fixture = FIXTURE

    def located(self, text):
        """A test module reading the task data from where this project keeps it."""
        return text if self.fixture == FIXTURE else text.replace(
            'Path(__file__).parent / "fixtures"', 'Path(__file__).parent.parent / "data"').replace(FIXTURE, self.fixture)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        project = root / "orchard"
        files = {SOURCE: self.app, DRIVER: BROWSER, self.fixture: json.dumps(TASKS, indent=1) + "\n",
                 EXISTING: self.located(EXISTING_TEST)}
        if self.app == BARE:
            del files[EXISTING]
            files["tests/test_board.py"] = "import unittest\nimport breakdown\n\n\nclass Board(unittest.TestCase):\n" \
                                           "    def test_page(self):\n        self.assertIn('breakdown', breakdown.page([]))\n"
        for name, content in files.items():
            (project / name).parent.mkdir(parents=True, exist_ok=True)
            (project / name).write_text(content)
        self.repo = GitRepo(project)
        self.repo.init("main")
        self.repo.git("config", "user.name", "Fictional orchard author")
        self.repo.git("config", "user.email", "orchard@example.invalid")
        self.repo.git("add", ".")
        self.repo.git("commit", "-m", "A fictional orchard work board")
        self.base = self.repo.head("main")
        check = regression_check(sys.executable, "unittest", sorted(files), [p for p in files if p.startswith("tests/test_")])
        self.config = root / "orchard.json"
        save(self.config, {"repo": "orchard", "storage": "runs", "base": "main", "ask_about_tests": False, "read": ["*"],
                           "write": [SOURCE, "tests/*.py", "tests/fixtures/*.json", "tests/fixtures/*.ini", "data/*.json"], "corrections": 0,
                           "adapter": "workflow_apps:AppModel", "checks": [check]})
        self.ws = Workspace(root / "home")
        save(self.ws.home / "projects.json", {"projects": [dict(id="orchard", name="orchard", config=str(self.config))]})
        save(self.ws.home / "models.json", MODELS)
        self.chat = self.ws.create_conversation("orchard")["id"]

    def use(self, *edits):
        self.model = Model([list(edits)])
        patcher = patch("rockflow.conversation.load_model", return_value=self.model)
        patcher.start()
        self.addCleanup(patcher.stop)

    def checked(self, *edits, request=REQUEST):
        """The candidate after the operator approved its diff and its checks ran."""
        self.use(*edits)
        self.pending = self.ws.send(self.chat, request)
        self.assertEqual(self.pending["status"], "needs_input", self.pending.get("error"))
        self.assertEqual(self.repo.head("main"), self.base)
        return self.ws.send(self.chat, approval(self.pending))

    def events(self, run):
        return [json.loads(line) for line in (Path(run["checkout"]).parent / "events.jsonl").read_text().splitlines()]

    def unverified(self, run, code, *shown):
        """Blocked as an unverified fix, with the reason that tells this outcome from the others."""
        self.assertEqual((run["status"], run["failure_category"]), ("blocked", "verification"), run.get("error"))
        proof = run["proof_of_fix"]
        self.assertEqual((proof["status"], proof["reason_code"]), ("not_demonstrated", code))
        self.assertTrue(run["error"].startswith("Fix unverified. "), run["error"])
        for text in shown:
            self.assertIn(text, run["error"])
        self.assertNotIn("manual_preview", run)
        self.assertNotIn("commit", run)
        self.assertFalse(self.ws.acceptance("orchard", run["id"])["eligible"])
        self.assertEqual(self.repo.head("main"), self.base)
        return proof["ui_behavior"]["observations"][LABEL]

    def assert_accept_blocked(self, run):
        report = self.ws.acceptance("orchard", run["id"], include_diff=True)
        self.assertEqual((report["eligible"], report["state"]), (False, "manual_preview"))
        self.assertNotIn("preview_id", report)
        with self.assertRaisesRegex(Stop, "required UI check"):
            self.ws.accept("orchard", run["id"], run["commit"])
        self.assertNotIn("acceptance", self.ws.engine("orchard").status(run["id"]))
        self.assertEqual(self.repo.head("main"), self.base)
        self.assertEqual((self.repo.root / SOURCE).read_text(), APP)
        self.assertFalse((self.repo.root / ADDED).exists())

    def assert_required_ui(self, *edits, origin):
        for request in (FEATURE, BehaviorPreserving.KEEP):
            with self.subTest(request=request):
                self.chat = self.ws.create_conversation("orchard")["id"]
                run = self.checked(FIX, *edits, request=request)
                self.assertEqual(run["status"], "ready", run.get("error"))
                row = run["proof_of_fix"]["ui_behavior"]["observations"][LABEL]
                self.assertEqual((row["outcome"], row["fixture"]["origin"]), ("unobserved", origin))
                self.assertEqual(run["attempts"][-1]["ui_not_automated"], [LABEL])
                self.assert_accept_blocked(run)
                self.assertEqual([item["test"] for item in run["manual_preview"]["items"]], [LABEL])
                steps = run["manual_preview"]["checklist"]
                self.assertIn(row["fixture"]["path"], steps[0])
                self.assertIn("select Garden", steps[1])
                self.assertIn(json.dumps(EXPECTED), steps[2])
                status = task_status(self.ws.view(self.chat)["turns"][-1])
                self.assertTrue(status["blocked"] and status["manual_preview"])
                self.assertIn("new request", status["detail"])

    def accept(self, run):
        preview = self.ws.acceptance("orchard", run["id"], include_diff=True)
        self.assertTrue(preview["eligible"], preview.get("reason"))
        with self.assertRaisesRegex(Stop, "preview changed"):
            self.ws.accept("orchard", run["id"], run["commit"], preview_id="0" * 64)
        self.assertEqual(self.repo.head("main"), self.base)
        self.ws.accept("orchard", run["id"], run["commit"], preview_id=preview["preview_id"])
        self.assertEqual(self.repo.head("main"), run["commit"])
        self.assertEqual((self.repo.root / SOURCE).read_text(), FIXED)


class DisplayedResult(OrchardProject):
    def test_the_filter_fix_is_demonstrated_by_what_the_page_displays(self):
        ready = self.checked(FIX, added(UI_TEST))
        self.assertEqual(ready["status"], "ready", ready.get("error"))
        # Before anything ran, the operator was told this is a UI check and what it compares.
        self.assertIn(TEST + " is declared as a UI check", self.pending["question"])
        self.assertIn("with the fixture " + FIXTURE + ", Team (select Garden)", self.pending["question"])
        proof = ready["proof_of_fix"]
        self.assertEqual((proof["status"], proof["reason_code"], proof["request_coverage"]),
                         ("ui_behavior_demonstrated", "ui_displayed_result_changed", "declared_ui_observations"))
        seen = proof["ui_behavior"]["observations"][LABEL]
        self.assertEqual((seen["outcome"], seen["control"], seen["action"], seen["expected"]),
                         ("demonstrated", "Team", "select Garden", EXPECTED))
        # The displayed rows and count, not source text: nothing on the original, the team's two tasks on the candidate.
        self.assertEqual(seen["baseline"], {"status": "FAIL", "reported": "displayed",
                                            "displayed": {"rows": [], "count": "0 of 5 tasks"}})
        self.assertEqual(seen["candidate"], {"status": "ok", "reported": "displayed", "displayed": EXPECTED})
        # The project's own fixture, the same file on both versions.
        blob = self.repo.git("rev-parse", self.base + ":" + FIXTURE).decode().strip()
        self.assertEqual(seen["fixture"], {"path": FIXTURE, "blob": blob, "origin": "project"})
        self.assertEqual(self.repo.git("rev-parse", ready["candidate_tree"] + ":" + FIXTURE).decode().strip(), blob)
        # The same executable check on both: one narrowed command, once on the original with the candidate's test
        # and once on the candidate.
        tree = ready["candidate_tree"]
        narrowed = [e for e in self.events(ready) if e["stage"] == "check_start" and "test_breakdown_filter.py" in e["argv"]]
        self.assertEqual(len(narrowed), 2)
        self.assertEqual(narrowed[0]["argv"], narrowed[1]["argv"])
        self.assertEqual(narrowed[1]["tree"], tree)
        self.assertNotIn(narrowed[0]["tree"], (tree, self.base))
        self.assertEqual(self.repo.git("diff", "--name-only", self.base, narrowed[0]["tree"]).decode().split(), [ADDED])
        self.assertEqual(proof["fail_to_pass"], [LABEL])
        self.assertEqual(ready["attempts"][-1]["checks"][0]["test_counts"]["passed"], 2)
        self.assertNotIn("manual_preview", ready)
        # The independent reviewer saw the proof, and the page says what was observed.
        self.assertEqual(self.model.reviewed[0]["proof_of_fix"]["status"], "ui_behavior_demonstrated")
        label, tone, sentence = view.proof_copy(ready)
        self.assertEqual((label, tone), ("Displayed result observed", "blue"))
        self.assertIn('the original displayed {"rows": [], "count": "0 of 5 tasks"}', sentence)
        self.assertEqual(view.manual_preview(ready), None)
        self.accept(ready)

    def test_observations_of_another_candidate_cannot_be_accepted(self):
        """The record names the base and tree the page was observed on. Anything else is not this proof."""
        ready = self.checked(FIX, added(UI_TEST))
        self.assertEqual(ready["proof_of_fix"]["ui_behavior"]["binding"], {"base": self.base, "tree": ready["candidate_tree"]})
        self.assertTrue(self.ws.acceptance("orchard", ready["id"])["eligible"])
        path = Path(ready["checkout"]).parent / "run.json"
        state = load(path)
        state["proof_of_fix"]["ui_behavior"]["binding"]["tree"] = self.repo.git("rev-parse", self.base + "^{tree}").decode().strip()
        save(path, state)
        refused = self.ws.acceptance("orchard", ready["id"])
        self.assertEqual((refused["eligible"], refused["state"]), (False, "outdated_proof"))
        self.assertIn("does not match this base and candidate", refused["reason"])
        with self.assertRaisesRegex(Stop, "does not match this base and candidate"):
            self.ws.accept("orchard", ready["id"], ready["commit"])
        self.assertEqual(self.repo.head("main"), self.base)

    def test_a_declaration_that_would_not_be_compared_stops_the_run(self):
        """A declared observation is never dropped without a word: it names a test of the module, and it is compared."""
        row = ('    "TeamFilter.test_selecting_cellar_shows_its_tasks": {\n'
               '        "fixture": "tests/fixtures/orchard_tasks.json", "control": "Team", "action": "select Cellar",\n'
               '        "expected": {"rows": [], "count": "2 of 5 tasks"},\n    },\n}\nTASKS = ')
        self.use(FIX, added(UI_TEST.replace("}\nTASKS = ", row, 1)))
        run = self.ws.send(self.chat, REQUEST)
        self.assertEqual((run["status"], run["failure_category"]), ("blocked", "verification"), run.get("error"))
        self.assertIn("names 'TeamFilter.test_selecting_cellar_shows_its_tasks', which is not a test this module defines",
                      run["error"])
        self.assertNotIn("commit", run)
        self.assertEqual(self.repo.head("main"), self.base)

    def test_only_one_regular_file_is_a_fixture(self):
        blob = self.repo.git("rev-parse", self.base + ":" + FIXTURE).decode().strip()
        self.assertEqual(ui_observations._entry(self.repo, self.base, FIXTURE), ("file", blob))
        self.assertEqual(ui_observations._entry(self.repo, self.base, "tests/fixtures/none.json"), ("absent", ""))
        for other in ("tests/fixtures", "tests/fixtures/", "tests"):
            self.assertEqual(ui_observations._entry(self.repo, self.base, other), ("other", ""))
        # A directory where the candidate wants a file is not "new with the candidate": it is not the same check.
        tree = self.repo.git("rev-parse", self.base + "^{tree}").decode().strip()
        self.assertEqual(ui_observations.fixture(self.repo, self.base, tree, "tests/fixtures")["origin"], "missing")

    def test_the_projects_own_fixture_cannot_be_edited_to_fit_the_candidate(self):
        """Editing the fixture so the candidate's page looks right is refused before a candidate exists. Were it
        ever changed, the two runs would not be one check: Outcomes covers that rule."""
        fewer = json.dumps(TASKS[:3], indent=1) + "\n"
        self.use(FIX, added(UI_TEST), dict(path=FIXTURE, old=json.dumps(TASKS, indent=1) + "\n", new=fewer))
        run = self.ws.send(self.chat, REQUEST)
        self.assertEqual(run["status"], "blocked", run.get("error"))
        self.assertIn("Existing regression files are protected by check policy", run["error"])
        self.assertEqual(self.model.implement_calls, 0)
        self.assertEqual(self.repo.head("main"), self.base)

    def test_a_fixture_approved_with_the_candidate_is_fed_to_both_versions(self):
        """A new data file is part of the approved diff. The original is run with it too."""
        other = "tests/fixtures/harvest_tasks.json"
        test = UI_TEST.replace("orchard_tasks.json", "harvest_tasks.json")
        ready = self.checked(FIX, added(test), added(json.dumps(TASKS) + "\n", other))
        self.assertEqual(ready["status"], "ready", ready.get("error"))
        seen = ready["proof_of_fix"]["ui_behavior"]["observations"][LABEL]
        self.assertEqual((seen["outcome"], seen["fixture"]["path"], seen["fixture"]["origin"]),
                         ("demonstrated", other, "approved"))
        overlay = next(e["tree"] for e in self.events(ready)
                       if e["stage"] == "check_start" and "test_breakdown_filter.py" in e["argv"])
        self.assertEqual(self.repo.git("diff", "--name-only", self.base, overlay).decode().split(), [other, ADDED])
        self.assertEqual(seen["baseline"]["displayed"], {"rows": [], "count": "0 of 5 tasks"})

# The original ignores the Team filter altogether and lists every task, so what it displays grows with the data.
UNFILTERED = APP.replace('[task for task in tasks if selected in ("all", task["owner"])]', "list(tasks)")
MANY = "tests/fixtures/orchard_many.json"
TEAMS = ("garden", "cellar", "yard", "press", "hives")
NINE_TEAMS = TEAMS + ("bees", "nursery", "mill", "barn")


def many_tasks(garden, others, width, teams=TEAMS):
    """`garden` tasks for the garden team and `others` for each other team, with titles of `width` characters."""
    return [{"title": ("%s task %03d " % (team.title(), n)).ljust(width, "."), "team": team, "owner": "Wren", "hours": 1}
            for team in teams for n in range(garden if team == "garden" else others)]


def many_test(tasks, teams):
    """A test module with one declared UI check for each of `teams`, on the larger fixture."""
    declared = {"TeamFilter.test_selecting_%s_shows_its_tasks" % team: {
        "fixture": MANY, "control": "Team", "action": "select " + team.title(),
        "expected": {"rows": [task["title"] for task in tasks if task["team"] == team],
                     "count": "%d of %d tasks" % (sum(task["team"] == team for task in tasks), len(tasks))}}
        for team in teams}
    methods = "".join('''
    def test_selecting_%(team)s_shows_its_tasks(self):
        page = browser.Browser(breakdown.page, TASKS)
        page.select("team", "%(team)s")
        displayed = {"rows": page.rows(), "count": page.text("count")}
        browser.report(self, displayed=displayed)
        self.assertEqual(displayed, ROCKFLOW_UI_OBSERVATIONS["TeamFilter.test_selecting_%(team)s_shows_its_tasks"]["expected"])
''' % {"team": team} for team in teams)
    return ("import json\nfrom pathlib import Path\nimport unittest\n\nimport breakdown\nimport browser\n\n"
            "ROCKFLOW_UI_OBSERVATIONS = " + json.dumps(declared, indent=4) + "\n"
            'TASKS = json.loads((Path(__file__).parent / "fixtures" / "orchard_many.json").read_text())\n\n\n'
            "class TeamFilter(unittest.TestCase):" + methods)


class LongReports(OrchardProject):
    """What a declared check reported is read from the run's complete output, not from the part kept for display."""
    app = UNFILTERED

    def many(self, tasks, teams=("garden",)):
        run = self.checked(dict(path=SOURCE, old=UNFILTERED, new=FIXED), added(many_test(tasks, teams)),
                           added(json.dumps(tasks) + "\n", MANY))
        # The narrowed runs of the changed test module: on the original with the candidate's test, then on the candidate.
        before, after = [e for e in self.events(run)
                         if e["stage"] == "check_result" and "test_breakdown_filter.py" in e["argv"]]
        seen = ((run.get("proof_of_fix") or {}).get("ui_behavior") or {}).get("observations", {})
        return run, dict(baseline_with_tests=before, candidate=after), seen

    def test_a_report_longer_than_the_output_kept_for_display_is_still_read(self):
        tasks = many_tasks(90, 90, 30)  # The original displays all 450 rows: inside every bound, past the display tail.
        ready, pair, rows = self.many(tasks)
        self.assertEqual(ready["status"], "ready", ready.get("error"))
        self.assertEqual(ready["proof_of_fix"]["status"], "ui_behavior_demonstrated")
        seen = rows[LABEL]
        self.assertEqual((seen["outcome"], len(seen["baseline"]["displayed"]["rows"]), len(seen["candidate"]["displayed"]["rows"])),
                         ("demonstrated", 450, 90))
        line = len("ROCKFLOW_UI_OBSERVATION " + json.dumps(pair["baseline_with_tests"]["ui_reports"][TEST]))
        self.assertTrue(14000 < line <= ui_observations.MAX_REPORT_LINE, line)
        # The output kept for display lost that line. The record of what was displayed did not.
        self.assertTrue(pair["baseline_with_tests"]["output"].startswith("[earlier output omitted]"))
        self.assertNotIn("ROCKFLOW_UI_OBSERVATION", pair["baseline_with_tests"]["output"])
        self.accept(ready)

    def test_a_report_over_the_bound_is_named_as_too_large(self):
        tasks = many_tasks(60, 100, 45)  # 460 rows on the original: no list is too long, the one line is.
        run, pair, rows = self.many(tasks)
        seen = self.unverified(run, "ui_unobserved", "reported a displayed result on the original that cannot be recorded",
                               "20000 characters in all")
        self.assertNotIn("without reporting", run["error"])
        self.assertEqual((seen["baseline"]["reported"], "displayed" in seen["baseline"]), ("unusable", False))
        self.assertEqual(pair["baseline_with_tests"].get("ui_reports"), {TEST: {"test": TEST, "status": "unusable"}})
        self.assertIn("too large or not plain data, so it was not recorded", view.ui_observations(run["proof_of_fix"])[0])

    def test_several_reports_are_all_read_when_together_they_outgrow_the_display(self):
        tasks = many_tasks(45, 45, 70)  # Five declared checks. Each expected result is inside the bound of one.
        ready, pair, rows = self.many(tasks, TEAMS)
        self.assertEqual(ready["status"], "ready", ready.get("error"))
        self.assertEqual({row["outcome"] for row in rows.values()}, {"demonstrated"})
        self.assertEqual(len(rows), 5)
        reports = pair["candidate"]["ui_reports"]
        self.assertEqual(sorted(reports), sorted(row["test"] for row in rows.values()))
        self.assertGreater(sum(len(json.dumps(row)) for row in reports.values()), 14000)
        self.assertTrue(all(len(json.dumps(row["expected"])) <= 4000 for row in rows.values()))

    def test_the_reviewer_is_given_a_short_view_and_the_record_keeps_every_row(self):
        """Nine declared checks, each inside every bound: together they are far more than a review can read."""
        tasks = many_tasks(29, 29, 70, NINE_TEAMS)
        ready, pair, rows = self.many(tasks, NINE_TEAMS)
        self.assertEqual(ready["status"], "ready", ready.get("error"))
        self.assertEqual([row["outcome"] for row in rows.values()], ["demonstrated"] * 9)
        # The record: what each version displayed, whole.
        self.assertEqual({(len(row["baseline"]["displayed"]["rows"]), len(row["candidate"]["displayed"]["rows"]))
                          for row in rows.values()}, {(261, 29)})
        self.assertGreater(len(json.dumps(ready["proof_of_fix"]["ui_behavior"])), 200000)
        # The reviewer: the same observations, each long value as a short view with its length.
        reviewed, = self.model.reviewed
        given = reviewed["proof_of_fix"]["ui_behavior"]["observations"]
        self.assertEqual(sorted(given), sorted(rows))
        self.assertLess(len(json.dumps(reviewed["proof_of_fix"])), 40000)
        for label, row in given.items():
            self.assertEqual((row["outcome"], row["reason"]), (rows[label]["outcome"], rows[label]["reason"]))
            self.assertRegex(row["baseline"]["displayed"], r" \.\.\. \(\d+ characters in all\)$")
            self.assertEqual((row["baseline"]["equals_expected"], row["candidate"]["equals_expected"]), (False, True))
        self.accept(ready)


class DataOutsideTheTests(OrchardProject):
    fixture = "data/orchard_tasks.json"  # In the write scope, and not a file the check policy protects.

    def test_skipped_check_with_changed_project_fixture(self):
        original = json.dumps(TASKS, indent=1) + "\n"
        self.assert_required_ui(added(self.located(SKIPPED_TEST)),
                                dict(path=self.fixture, old=original, new=json.dumps(TASKS) + "\n"), origin="changed")

    def test_a_fixture_rewritten_to_fit_the_candidate_is_not_the_same_check(self):
        """The bug stays and the data is edited until the page looks right: the two runs did not read one file."""
        original = json.dumps(TASKS, indent=1) + "\n"
        fitted = json.dumps([dict(task, owner=task["team"]) for task in TASKS], indent=1) + "\n"
        self.use(dict(path=SOURCE, old=APP, new=APP + "# reviewed\n"), added(self.located(UI_TEST)),
                 dict(path=self.fixture, old=original, new=fitted))
        run = self.ws.send(self.chat, REQUEST)  # Seen in the candidate, so it stops before any approval or run.
        self.assertEqual((run["status"], run["verification"]), ("blocked", "unverified_fix"), run.get("error"))
        self.assertIn(f"the fixture {self.fixture} of {TEST} is changed by the candidate", run["error"])
        self.assertNotIn("test_review_tree", run)
        self.assertFalse(any(attempt.get("checks") for attempt in run["attempts"]))
        self.assertFalse(self.ws.acceptance("orchard", run["id"])["eligible"])
        self.assertEqual(self.repo.head("main"), self.base)
        self.assertNotIn("task[\"team\"])]", (Path(run["checkout"]) / SOURCE).read_text())  # The bug is still there.

    def test_the_same_fix_with_the_data_left_alone_is_demonstrated(self):
        ready = self.checked(FIX, added(self.located(UI_TEST)))
        self.assertEqual(ready["status"], "ready", ready.get("error"))
        seen = ready["proof_of_fix"]["ui_behavior"]["observations"][LABEL]
        self.assertEqual((seen["outcome"], seen["fixture"]["path"], seen["fixture"]["origin"]),
                         ("demonstrated", self.fixture, "project"))


class BehaviorPreserving(OrchardProject):
    """A request to keep behavior the same keeps its own proof wording. A declared UI check does not invert it."""
    KEEP = "Refactor the Breakdown view's filter code. Keep behavior the same."

    def test_a_page_that_displays_the_same_is_what_was_asked_for(self):
        unchanged = {"rows": [], "count": "0 of 5 tasks"}
        same = UI_TEST.replace(json.dumps(EXPECTED), json.dumps(unchanged))
        self.assertNotEqual(same, UI_TEST)
        ready = self.checked(dict(path=SOURCE, old=APP, new=APP.replace("shown", "visible")), added(same), request=self.KEEP)
        self.assertEqual(ready["status"], "ready", ready.get("error"))
        proof = ready["proof_of_fix"]
        self.assertEqual((proof["status"], proof["category"], proof["reason_code"]),
                         ("not_applicable", "refactor", "behavior_preserving_refactor"))
        # The observation is on record, as what it was: the same displayed result on both versions.
        seen = proof["ui_behavior"]["observations"][LABEL]
        self.assertEqual((seen["outcome"], seen["baseline"]["displayed"], seen["candidate"]["displayed"]),
                         ("unchanged", unchanged, unchanged))
        self.assertEqual(view.proof_copy(ready)[:2], ("No before/after test expected", "gray"))
        self.assertEqual(view.caveats(ready), [])
        self.assertNotIn("manual_preview", ready)
        self.assertTrue(self.ws.acceptance("orchard", ready["id"])["eligible"])

    def test_the_observation_beside_that_proof_is_bound_to_its_candidate_too(self):
        """The proof status is not a UI one here. What was observed still names one base and one tree."""
        unchanged = {"rows": [], "count": "0 of 5 tasks"}
        ready = self.checked(dict(path=SOURCE, old=APP, new=APP.replace("shown", "visible")),
                             added(UI_TEST.replace(json.dumps(EXPECTED), json.dumps(unchanged))), request=self.KEEP)
        self.assertEqual((ready["status"], ready["proof_of_fix"]["status"]), ("ready", "not_applicable"), ready.get("error"))
        self.assertTrue(self.ws.acceptance("orchard", ready["id"])["eligible"])
        path = Path(ready["checkout"]).parent / "run.json"
        state = load(path)
        state["proof_of_fix"]["ui_behavior"]["binding"]["tree"] = self.repo.git("rev-parse", self.base + "^{tree}").decode().strip()
        save(path, state)
        refused = self.ws.acceptance("orchard", ready["id"])
        self.assertEqual((refused["eligible"], refused["state"]), (False, "outdated_proof"))
        self.assertEqual(self.repo.head("main"), self.base)

    def test_a_page_that_changed_keeps_the_refactor_warning(self):
        ready = self.checked(FIX, added(UI_TEST), request=self.KEEP)
        self.assertEqual(ready["status"], "ready", ready.get("error"))
        proof = ready["proof_of_fix"]
        self.assertEqual((proof["status"], proof["category"]), ("observed_pair", "refactor"))
        self.assertEqual(proof["ui_behavior"]["observations"][LABEL]["outcome"], "demonstrated")
        self.assertEqual(view.proof_copy(ready)[:2], ("Behavior changed", "orange"))
        self.assertIn("Requested as behavior-preserving", view.caveats(ready)[0])


class NotDemonstrated(OrchardProject):
    def test_a_test_that_reports_nothing_displayed_is_unobserved(self):
        """It fails before and passes after, and that alone is not an observation of the page."""
        seen = self.unverified(self.checked(FIX, added(UNREPORTED_TEST)), "ui_unobserved",
                               "without reporting what the UI displayed")
        self.assertEqual((seen["outcome"], seen["baseline"], seen["candidate"]),
                         ("unobserved", {"status": "FAIL", "reported": ""}, {"status": "ok", "reported": ""}))

    def test_an_import_error_on_the_original_is_a_setup_failure_not_a_wrong_result(self):
        helper = FIXED + "\n\ndef team_tasks(tasks, team):\n    return [task for task in tasks if task[\"team\"] == team]\n"
        run = self.checked(dict(path=SOURCE, old=APP, new=helper), added(IMPORTING_TEST))
        seen = self.unverified(run, "ui_setup_failure", "could not be set up on the original", "import or setup error")
        self.assertEqual((seen["outcome"], seen["baseline"]["status"], seen["candidate"]["status"]),
                         ("setup_failure", "not_reported", "ok"))
        self.assertNotIn("displayed", seen["baseline"])
        self.assertEqual(seen["candidate"]["displayed"], EXPECTED)

    def test_a_wrong_displayed_result_fails_the_configured_suite(self):
        """The candidate still shows the wrong rows: its own mandatory check fails, with the mismatch."""
        run = self.checked(dict(path=SOURCE, old=APP, new=STILL_WRONG), added(UI_TEST))
        self.assertEqual(run["status"], "blocked", run.get("error"))
        self.assertIn("these checks did not pass: regression", run["error"])
        failed = run["attempts"][-1]["checks"][0]
        self.assertEqual((failed["code"], failed["test_counts"]["failed"], failed["test_counts"]["errored"]), (1, 1, 0))
        self.assertIn("'rows': ['Prune the apple trees']", failed["output"])
        self.assertNotIn("proof_of_fix", run)
        self.assertEqual(self.repo.head("main"), self.base)


class MissingControl(OrchardProject):
    app = BARE

    def test_a_control_that_was_never_on_the_original_is_not_a_displayed_change(self):
        run = self.checked(dict(path=SOURCE, old=BARE, new=FIXED), added(UI_TEST))
        seen = self.unverified(run, "ui_missing_control", "The control Team was not found on the original")
        self.assertEqual((seen["outcome"], seen["baseline"], seen["candidate"]["displayed"]),
                         ("missing_control", {"status": "FAIL", "reported": "missing_control"}, EXPECTED))


NOTES = added("[note]\nby = orchard team\n", "tests/fixtures/notes.ini")  # Not a kind both versions are given: no paired run.
DATA = added('{"note": "orchard team"}\n', "tests/fixtures/notes.json")


class ManualPreview(OrchardProject):
    def test_skipped_check_with_missing_fixture(self):
        self.assert_required_ui(added(SKIPPED_TEST.replace(FIXTURE, "tests/fixtures/garden.json")), origin="missing")

    def test_skipped_check_without_a_paired_run(self):
        self.assert_required_ui(added(SKIPPED_TEST), NOTES, origin="project")

    def test_a_data_file_beside_a_skipped_check_proves_nothing(self):
        run = self.checked(FIX, added(SKIPPED_TEST), DATA, request=FEATURE)
        self.assertEqual(run["proof_of_fix"]["ui_behavior"]["observations"][LABEL]["outcome"], "skipped")
        self.assertEqual(run["proof_of_fix"]["fail_to_pass"], [])
        self.assert_accept_blocked(run)

    def test_an_unreported_display_still_needs_evidence_when_the_suite_passes(self):
        run = self.checked(FIX, added(UNREPORTED_TEST), request=FEATURE)
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertNotIn("ui_not_automated", run["attempts"][-1])
        self.assert_accept_blocked(run)

    def test_a_different_observed_filter_does_not_clear_an_unreported_one(self):
        test = many_test(TASKS, ("garden", "cellar")).replace(
            "        browser.report(self, displayed=displayed)\n", "", 1)
        ready = self.checked(FIX, added(test), added(json.dumps(TASKS) + "\n", MANY), request=FEATURE)
        rows = ready["proof_of_fix"]["ui_behavior"]["observations"]
        self.assertEqual(rows[LABEL]["outcome"], "unobserved")
        self.assertEqual(rows[LABEL.replace("garden", "cellar")]["outcome"], "demonstrated")
        self.assertEqual([item["test"] for item in ready["manual_preview"]["items"]], [LABEL])
        self.assert_accept_blocked(ready)

    def test_accept_rechecks_the_approved_observation_if_its_row_is_missing(self):
        ready = self.checked(FIX, added(UI_TEST))
        path = Path(ready["checkout"]).parent / "run.json"
        record = load(path)
        record["proof_of_fix"]["ui_behavior"]["observations"].clear()
        save(path, record)
        self.assert_accept_blocked(ready)

    def test_a_check_that_cannot_run_here_leaves_a_manual_checklist_and_no_proof(self):
        ready = self.checked(FIX, added(SKIPPED_TEST))
        self.assertEqual(ready["status"], "ready", ready.get("error"))
        proof = ready["proof_of_fix"]
        # Its own status. Nothing about it says demonstrated, and no test is credited as fail-to-pass.
        self.assertEqual((proof["status"], proof["reason_code"], proof["request_coverage"], proof["fail_to_pass"]),
                         ("manual_preview", "ui_check_not_automated", "unverified", []))
        seen = proof["ui_behavior"]["observations"][LABEL]
        self.assertEqual(seen["outcome"], "skipped")
        self.assertIn("the orchard UI driver is not installed here", seen["reason"])
        self.assertNotIn("displayed", seen["baseline"])
        self.assertNotIn("displayed", seen["candidate"])
        checklist = ready["manual_preview"]["checklist"]
        self.assertEqual(checklist, [
            "With the fixture " + FIXTURE + " (the project's own), use the project's UI check or a running disposable "
            "copy of the app. HTML Preview runs no scripts, so use it only to inspect layout.",
            "In Team: select Garden.",
            "Confirm it shows " + json.dumps(EXPECTED) + "."])
        self.assertEqual((ready["manual_preview"]["status"], ready["manual_preview"]["tree"]),
                         ("needed", ready["candidate_tree"]))
        # The mandatory suite still ran and passed, with the UI check reported as skipped, never as passed.
        suite = ready["attempts"][-1]["checks"][0]
        self.assertEqual((suite["code"], suite["error"], suite["test_counts"]),
                         (0, "", {"passed": 1, "failed": 0, "errored": 0, "skipped": 1}))
        self.assertEqual(ready["attempts"][-1]["ui_not_automated"], [LABEL])
        # The independent review still happened, and was told what was not observed.
        reviewed, = self.model.reviewed
        self.assertEqual(reviewed["proof_of_fix"]["status"], "manual_preview")
        self.assertEqual(ready["attempts"][-1]["review"]["verdict"], "pass")
        # What the operator reads: a distinct status and the checklist, with the wording of a manual check.
        label, tone, sentence = view.proof_copy(ready)
        self.assertEqual((label, tone), ("Manual Preview check needed", "orange"))
        self.assertIn("It is not automated proof", sentence)
        self.assertEqual(view.manual_preview(ready), ("Manual Preview check needed · not automated proof", checklist))
        self.assertTrue(any("manual Preview check" in caveat for caveat in view.caveats(ready)))
        status = task_status(self.ws.view(self.chat)["turns"][-1])
        self.assertEqual((status["key"], status["manual_preview"]), ("ready", True))
        self.assertIn("manual Preview check", status["detail"])
        self.assert_accept_blocked(ready)

    def test_a_revision_of_the_candidate_still_carries_the_manual_check(self):
        """Accepting a revision brings the never-observed UI change too, so the check owed on it stays listed."""
        first = self.checked(FIX, added(SKIPPED_TEST))
        self.assertEqual(first["proof_of_fix"]["status"], "manual_preview", first.get("error"))
        self.assert_revision_blocked(first)

    def test_a_revision_inherits_an_unpaired_observation(self):
        first = self.checked(FIX, added(SKIPPED_TEST), NOTES, request=FEATURE)
        self.assertEqual(first["proof_of_fix"]["reason_code"], "ui_unobserved")
        revised = self.assert_revision_blocked(first)
        # The previous release saved neither checklist in this case. Reassess both records read-only.
        for run in (first, revised):
            path = Path(run["checkout"]).parent / "run.json"
            state = load(path)
            del state["manual_preview"]
            for declaration in state["evidence_plan"].get("ui_observations", ()):
                declaration.pop("module", None)
            save(path, state)
            self.assert_accept_blocked(run)
            self.assertEqual(load(path), state)

    def assert_revision_blocked(self, first):
        docstring = '"""The Breakdown view of a fictional orchard work board, as the page a browser is sent."""'
        shorter = dict(path=SOURCE, old=docstring, new='"""The Breakdown view of a fictional orchard work board."""')
        original = self.model.complete

        def complete(role, system, ctx):
            if role == "intake":
                return {"action": "revise", "target": "orchard"}
            if role == "plan" and ctx["observations"]:
                return dict(summary="Shorten the module docstring", steps=["Edit the docstring."], paths=[SOURCE], checks=[])
            if role == "implement" and ctx["observations"]:
                return dict(summary="Shorten the module docstring", edits=[dict(shorter)])
            return original(role, system, ctx)

        self.model.complete = complete
        revised = self.ws.send(self.chat, "Also shorten the module docstring of breakdown.py without changing behavior.")
        if revised["status"] == "needs_input":
            revised = self.ws.send(self.chat, approval(revised))
        self.assertEqual(revised["status"], "ready", revised.get("error"))
        self.assertEqual(revised["trigger"]["prior_change"]["id"], first["id"])
        # Its own proof is about its own change. The earlier candidate's unobserved UI behavior is still owed.
        self.assertNotEqual(revised["proof_of_fix"]["status"], "manual_preview")
        self.assert_accept_blocked(revised)
        owed = revised["manual_preview"]
        self.assertEqual((owed["status"], owed["inherited_from"], owed["tree"]),
                         ("needed", first["id"], revised["candidate_tree"]))
        self.assertEqual(owed["checklist"], first["manual_preview"]["checklist"])
        self.assertEqual([(item["test"], item["earlier"]) for item in owed["items"]], [(LABEL, first["id"])])
        status = task_status(self.ws.view(self.chat)["turns"][-1])
        self.assertEqual((status["key"], status["manual_preview"]), ("ready", True))
        self.assertEqual(view.manual_preview(revised), ("Manual Preview check needed · not automated proof", owed["checklist"]))
        self.assertTrue(any("A manual Preview check is listed" in caveat and "earlier candidate" in caveat
                            for caveat in view.caveats(revised)))
        return revised

    def test_unusable_paired_runs_are_not_renamed_a_manual_check(self):
        """Another changed test module cannot be compared. That stays the reason; the skip is not the excuse."""
        crashing = ("import os\nimport unittest\n\nimport breakdown\n\nif 'owner' in open(breakdown.__file__).read():\n"
                    "    os._exit(3)\n\n\nclass Other(unittest.TestCase):\n    def test_page(self):\n"
                    "        self.assertIn('breakdown', breakdown.page([]))\n")
        run = self.checked(FIX, added(SKIPPED_TEST), added(crashing, "tests/test_other.py"))
        self.assertEqual((run["status"], run["failure_category"]), ("blocked", "verification"), run.get("error"))
        proof = run["proof_of_fix"]
        self.assertEqual(proof["status"], "not_demonstrated")
        self.assertTrue(proof["incomplete"])
        self.assertNotIn("A manual Preview check is listed instead", run["error"])
        self.assertNotIn("manual_preview", run)

    def test_a_skipped_check_is_listed_beside_one_that_observed_nothing(self):
        """A feature request is not held back by its proof. The check that did not run here is still listed."""
        cellar = ADDED + "::TeamFilter.test_selecting_cellar_shows_its_tasks"
        row = ('    "TeamFilter.test_selecting_cellar_shows_its_tasks": {\n'
               '        "fixture": "tests/fixtures/orchard_tasks.json", "control": "Team", "action": "select Cellar",\n'
               '        "expected": {"rows": [], "count": "0 of 5 tasks"},\n    },\n}\nTASKS = ')
        unreported = ("\n    def test_selecting_cellar_shows_its_tasks(self):\n"
                      "        page = browser.Browser(breakdown.page, TASKS)\n        page.select(\"team\", \"cellar\")\n"
                      "        self.assertEqual(page.text(\"count\"), page.text(\"count\"))\n")
        ready = self.checked(dict(path=SOURCE, old=APP, new=APP.replace("shown", "visible")),
                             added(SKIPPED_TEST.replace("}\nTASKS = ", row, 1) + unreported),
                             request="Add a Team filter summary to the Breakdown view.")
        self.assertEqual(ready["status"], "ready", ready.get("error"))
        self.assertIn("If it cannot run here it is listed for a manual Preview check", self.pending["question"])
        proof = ready["proof_of_fix"]
        self.assertEqual((proof["status"], proof["reason_code"]), ("not_demonstrated", "ui_unobserved"))
        self.assertEqual({label: seen["outcome"] for label, seen in proof["ui_behavior"]["observations"].items()},
                         {LABEL: "skipped", cellar: "unobserved"})
        self.assertCountEqual([item["test"] for item in ready["manual_preview"]["items"]], [LABEL, cellar])
        self.assertTrue(task_status(self.ws.view(self.chat)["turns"][-1])["manual_preview"])
        self.assertEqual(view.manual_preview(ready)[0], "Manual Preview check needed · not automated proof")
        self.assertTrue(any("A manual Preview check is listed" in caveat for caveat in view.caveats(ready)))

    def test_a_failing_suite_is_not_excused_by_a_skipped_ui_check(self):
        run = self.checked(dict(path=SOURCE, old=APP, new=FIXED.replace("%d of %d tasks", "%d / %d tasks")),
                           added(SKIPPED_TEST))
        self.assertEqual(run["status"], "blocked", run.get("error"))
        self.assertIn("no longer pass: test_breakdown.Breakdown.test_every_task_is_listed_before_a_team_is_chosen", run["error"])
        self.assertNotIn("manual_preview", run)
        self.assertNotIn("commit", run)

    def test_a_skipped_ordinary_test_is_still_refused(self):
        """Only a declared UI check may be listed for manual Preview. Any other new skipped test fails the suite."""
        plain = SKIPPED_TEST.replace("ROCKFLOW_UI_OBSERVATIONS", "NOTES")
        run = self.checked(FIX, added(plain))
        self.assertEqual(run["status"], "blocked", run.get("error"))
        self.assertIn("Newly collected tests did not pass", run["error"])
        self.assertNotIn("manual_preview", run)


@unittest.skipUnless(HAS_STREAMLIT, "Streamlit is not installed")
class Dashboard(OrchardProject):
    @contextmanager
    def dashboard(self, test, *extra, request=REQUEST):
        from streamlit.testing.v1 import AppTest
        self.use(FIX, added(test), *extra)

        def button(prefix):
            found, = [b for b in at.button if (b.key or "").startswith(prefix)]
            return found

        with patch.dict(os.environ, {"ROCKFLOW_DASHBOARD_HOME": str(self.ws.home)}):
            at = AppTest.from_file(str(ROOT / "rockflow/dashboard/app.py"), default_timeout=60).run()
            at.button(key="all-project-orchard").click().run()
            at.chat_input(key="composer").set_value(request).run()
            self.assertTrue(RUNNER.wait(60))
            at.run()
            button("test-review-").click().run()
            self.assertTrue(RUNNER.wait(60))
            at.run()
            self.assertFalse(list(at.exception))
            run = self.ws.view(at.session_state["conversation"])["turns"][-1]["run"]
            yield at, button, run

    def test_the_manual_checklist_stays_visible_but_accept_is_unavailable(self):
        with self.dashboard(SKIPPED_TEST) as (at, button, run):
            def shown():
                return [m.value.replace(chr(92), "") for m in at.markdown] + [item.proto.body for item in at.get("html")]

            self.assertEqual((run["status"], run["proof_of_fix"]["status"]), ("ready", "manual_preview"), run.get("error"))
            self.assertTrue(any("A manual Preview check is listed: the UI behavior was not verified by automation" in text
                                for text in shown()))
            # The conversation names the status beside the checks and the review, in its own words.
            self.assertTrue(any("**Proof** :orange[●] Manual Preview check needed" in text for text in shown()))
            self.assertEqual(button("review-").label, "Why it cannot be accepted")
            for prefix in ("review-", "tab-proof"):
                button(prefix).click().run()
                self.assertFalse(list(at.exception))
                self.assertFalse(any((b.key or "").startswith("accept-") for b in at.button))
                self.assertFalse(any(b.label == "Review and accept…" for b in at.button))
                if prefix == "review-":
                    self.assertTrue(any("required UI check lacks a valid comparison" in w.value for w in at.warning))
                text = shown()
                # Its own heading and steps, and the proof line never says demonstrated or observed.
                self.assertIn(":orange[●] **Manual Preview check needed · not automated proof**", text)
                steps, = [t for t in text if t.startswith("1. With the fixture " + FIXTURE)]
                self.assertIn("HTML Preview runs no scripts", steps.splitlines()[0])
                self.assertEqual(steps.splitlines()[1:], ["2. In Team: select Garden.",
                                                          "3. Confirm it shows " + json.dumps(EXPECTED) + "."])
                if prefix == "tab-proof":
                    self.assertTrue(any("Manual Preview check needed" in t and "It is not automated proof" in t
                                        for t in text))
                self.assertFalse(any("Displayed result observed" in t or "Fix demonstrated" in t for t in text))
                skipped, = [c.value for c in at.code if c.value.startswith("Team · select Garden")]
                self.assertIn("Original: nothing displayed was reported (skipped", skipped)
                self.assertIn("Candidate: nothing displayed was reported (skipped", skipped)
            self.assertNotIn("acceptance", self.ws.engine("orchard").status(run["id"]))
        self.assertEqual(self.repo.head("main"), self.base)
        self.assertEqual((self.repo.root / SOURCE).read_text(), APP)
        self.assertFalse((self.repo.root / ADDED).exists())

    def test_unpaired_check_shows_the_checklist_and_a_fresh_start(self):
        with self.dashboard(SKIPPED_TEST, NOTES, request=FEATURE) as (at, button, run):
            self.assertEqual(button("review-").label, "Why it cannot be accepted")
            for prefix in ("review-", "tab-proof"):
                button(prefix).click().run()
                self.assertFalse(list(at.exception))
                self.assertFalse(any((b.key or "").startswith("accept-") for b in at.button))
                if prefix == "review-":
                    self.assertTrue(any("new request" in w.value for w in at.warning))
                self.assertTrue(any(view.md("In Team: select Garden") in m.value for m in at.markdown))
            self.assert_accept_blocked(run)

    def test_the_observed_result_can_be_accepted(self):
        with self.dashboard(UI_TEST) as (at, button, run):
            self.assertEqual(run["proof_of_fix"]["status"], "ui_behavior_demonstrated")
            for prefix in ("review-", "accept-open-"):
                button(prefix).click().run()
                self.assertFalse(list(at.exception))
            self.assertTrue(any("Displayed result observed" in m.value for m in at.markdown))
            self.assertEqual(self.repo.head("main"), self.base)
            button("accept-confirm-").click().run()
            at.run()
            self.assertFalse(list(at.exception))
        self.assertEqual(self.repo.head("main"), run["commit"])
        self.assertEqual((self.repo.root / SOURCE).read_text(), FIXED)


class BesideRequestedExamples(unittest.TestCase):
    """A request with literal examples is decided by those examples. A declared UI check beside them is still
    assessed: skipped, it leaves its checklist; and its declaration is never a way around the checks.

    The project is the two fictional parsers of the requested-check tests, with one data file of its own.
    """
    page, data = "tests/test_page.py", "tests/names.json"
    attempt = parsers.ParserTests.attempt

    def setUp(self):
        parsers.ParserTests.setUp(self)
        (self.repo.root / self.data).write_text('["Lime"]\n')
        self.repo.git("add", self.data)
        self.repo.git("commit", "-m", "A fixture of names")
        self.base = self.repo.head("main")
    declared = ('import unittest\n\nROCKFLOW_UI_OBSERVATIONS = {\n    "Page.test_page_shows_trimmed": {\n'
                '        "fixture": "tests/names.json", "control": "Name", "action": "type Lime",\n'
                '        "expected": {"shown": "lime"},\n    },\n}\n\n\nclass Page(unittest.TestCase):\n'
                '    @unittest.skip("no browser here")\n    def test_page_shows_trimmed(self):\n        self.fail("never ran")\n')

    def with_page(self, text):
        config = load(self.config)
        config["write"].append(self.page)
        save(self.config, config)
        original = self.model.complete

        def complete(role, system, ctx):
            reply = original(role, system, ctx)
            if role == "plan" and "paths" in reply:
                reply["paths"].append(self.page)
            if role == "implement" and "edits" in reply:
                reply["edits"].append(dict(path=self.page, old="", new=text))
            return reply

        self.model.complete = complete
        return self.attempt()

    def test_a_skipped_declared_check_leaves_its_checklist_beside_the_observed_examples(self):
        run = self.with_page(self.declared)
        self.assertEqual(run["status"], "ready", run.get("error"))
        proof = run["proof_of_fix"]
        # The examples keep their own status and binding. The UI check is on record as skipped, with its checklist.
        self.assertEqual(proof["status"], "requested_examples_demonstrated")
        label = self.page + "::Page.test_page_shows_trimmed"
        self.assertEqual(proof["ui_behavior"]["observations"][label]["outcome"], "skipped")
        self.assertEqual(proof["ui_behavior"]["binding"], {"base": self.base, "tree": run["candidate_tree"]})
        self.assertEqual(run["manual_preview"]["checklist"], [
            "With the fixture tests/names.json (the project's own), use the project's UI check or a running disposable "
            "copy of the app. HTML Preview runs no scripts, so use it only to inspect layout.",
            "In Name: type Lime.", 'Confirm it shows {"shown": "lime"}.'])
        status = task_status(self.ws.view(self.chat)["turns"][-1])
        self.assertEqual((status["key"], status["manual_preview"]), ("ready", True))
        self.assertIn("manual Preview check", status["detail"])
        self.assertEqual(view.proof_copy(run)[0], "Requested examples observed")
        self.assertTrue(any("A manual Preview check is listed" in caveat for caveat in view.caveats(run)))
        report = self.ws.acceptance("pigments", run["id"])
        self.assertEqual((report["eligible"], report["state"]), (False, "manual_preview"))
        self.assertEqual(self.repo.head("main"), self.base)

    def test_the_same_skipped_test_without_a_declaration_is_refused(self):
        run = self.with_page(self.declared.replace("ROCKFLOW_UI_OBSERVATIONS", "NOTES"))
        self.assertEqual(run["status"], "blocked", run.get("error"))
        self.assertIn("Newly collected tests did not pass", run["error"])
        self.assertNotIn("manual_preview", run)


class Declaration(unittest.TestCase):
    def declared(self, text):
        return ui_observations._declared(ADDED, text.encode())

    def test_the_literal_is_read_without_running_the_module(self):
        rows = self.declared("raise SystemExit('never imported')\n" + UI_TEST)
        self.assertEqual(rows[TEST], {"fixture": FIXTURE, "control": "Team", "action": "select Garden", "expected": EXPECTED})
        self.assertEqual(self.declared("import unittest\n"), {})

    def test_a_declaration_that_is_not_plain_data_is_refused(self):
        expected = '"expected": {"rows": ["Prune the apple trees", "Mulch the beds"], "count": "2 of 5 tasks"},'
        self.assertIn(expected, UI_TEST)
        for broken in (UI_TEST.replace('"control": "Team",', '"control": str(1),'),
                       UI_TEST.replace('"action": "select Garden",', ""),
                       UI_TEST.replace(FIXTURE, "../outside.json"),
                       UI_TEST.replace(FIXTURE, "/etc/passwd"),
                       UI_TEST.replace(FIXTURE, "breakdown.py"),
                       # A fixture is one data file: never a directory, a module in disguise or an odd spelling.
                       UI_TEST.replace(FIXTURE, "tests/fixtures/"),
                       UI_TEST.replace(FIXTURE, "tests/fixtures"),
                       UI_TEST.replace(FIXTURE, "tests//fixtures/orchard_tasks.json"),
                       UI_TEST.replace(FIXTURE, "./tests/fixtures/orchard_tasks.json"),
                       UI_TEST.replace(FIXTURE, "tests/fixtures/render.so"),
                       UI_TEST.replace(FIXTURE, "tests/fixtures/a\\x00b.json"),
                       UI_TEST.replace(FIXTURE, "-tests/orchard_tasks.json"),
                       # Data that cannot be stored or compared is refused here, not left to crash later.
                       UI_TEST.replace(expected, '"expected": {"rows": {["Prune the apple trees"]}},'),
                       UI_TEST.replace(expected, '"expected": {["rows"]: 1},'),
                       UI_TEST.replace(expected, '"expected": 0x' + "f" * 5000 + ","),
                       UI_TEST.replace('"control": "Team",', '"control": "Team \\ud800",'),
                       UI_TEST.replace(expected, '"expected": {"rows": "\\udc80"},'),
                       UI_TEST.replace(expected, '"expected": ' + "[" * 40 + "]" * 40 + ","),
                       UI_TEST + "ROCKFLOW_UI_OBSERVATIONS = {}\n"):
            with self.assertRaises(Stop) as refused:
                self.declared(broken)
            self.assertEqual(refused.exception.category, "verification")

    def test_a_declaration_is_compared_only_together_with_its_test(self):
        """Which declarations of a changed module are compared, left alone or refused, on a small fictional repository."""
        from rockflow.verification import changed_cases
        path = "tests/test_page.py"

        def module(rows, first, second):
            declared = "".join('    "%s": {"fixture": "tests/names.json", "control": "Name", "action": "type Lime", '
                               '"expected": "%s"},\n' % row for row in rows)
            return ("import unittest\n\nROCKFLOW_UI_OBSERVATIONS = {\n" + declared + "}\n\n\nclass Page(unittest.TestCase):\n"
                    "    def test_a(self):\n        self.assertTrue(%d)\n\n    def test_b(self):\n        self.assertTrue(%d)\n"
                    % (first, second))

        def compared(before, after):
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp) / "pages"
                (root / "tests").mkdir(parents=True)
                (root / "tests/names.json").write_text('["Lime"]\n')
                (root / path).write_text(before)
                repo = GitRepo(root)
                repo.init("main")
                repo.git("config", "user.name", "Fictional page author")
                repo.git("config", "user.email", "pages@example.invalid")
                repo.git("add", ".")
                repo.git("commit", "-m", "A fictional page test")
                base = repo.head("main")
                (root / path).write_text(after)
                repo.git("add", ".")
                tree = repo.git("write-tree").decode().strip()
                found = ui_observations.declarations(repo, tree, changed_cases(repo, base, tree, [path]), base)
                return sorted(label.split("::")[1] for label in found)

        one = [("Page.test_a", "x")]
        # Changed together with its test: compared. Already there and untouched: not this candidate's observation.
        self.assertEqual(compared(module(one, 1, 1), module([("Page.test_a", "y")], 2, 1)), ["Page.test_a"])
        self.assertEqual(compared(module(one, 1, 1), module(one, 1, 2)), [])
        # Rewritten, or added, for a test the candidate leaves alone: it would never be compared, so the run stops.
        for refused in (module([("Page.test_a", "y")], 1, 2), module(one + [("Page.test_b", "z")], 2, 1)):
            with self.assertRaisesRegex(Stop, "is new or changed, but its test is not"):
                compared(module(one, 1, 1), refused)

    def test_report_lines_are_read_from_output_and_duplicates_observe_nothing(self):
        line = 'ROCKFLOW_UI_OBSERVATION {"test": "A.t", "status": "displayed", "displayed": {"count": 2}}'
        self.assertEqual(ui_observations.reported("Ran 1 test\n\nOK\n" + line + "\n")["A.t"]["displayed"], {"count": 2})
        self.assertEqual(ui_observations.reported(line + "\n" + line + "\n")["A.t"], {"status": "ambiguous"})
        for nothing in ("ROCKFLOW_UI_OBSERVATION not json", 'ROCKFLOW_UI_OBSERVATION {"test": "A.t", "status": "passed"}',
                        '  ' + line, 'ROCKFLOW_UI_OBSERVATION ["A.t"]'):
            self.assertEqual(ui_observations.reported(nothing), {})
        # Nested as deeply and far past the length bound: a report was made, and it is not parsed to find that out.
        deep = ('ROCKFLOW_UI_OBSERVATION {"test": "A.t", "status": "displayed", "displayed": '
                + "[" * 100000 + "]" * 100000 + "}")
        self.assertEqual(ui_observations.reported(deep), {"A.t": {"test": "A.t", "status": "unusable"}})

    def test_a_report_that_cannot_be_recorded_is_not_mistaken_for_no_report(self):
        """Bounded plain data only is kept. What exceeds it names its test, and none of its content is kept."""
        def line(displayed):
            return 'ROCKFLOW_UI_OBSERVATION {"test": "A.t", "status": "displayed", "displayed": ' + displayed + "}"

        rows = ["Task %03d" % n for n in range(501)]
        self.assertEqual(ui_observations.reported(line(json.dumps(rows[:500])))["A.t"]["displayed"], rows[:500])
        for unusable in (json.dumps(rows), json.dumps(["x" * 150] * 150), '"\\udc80"', "[" * 30 + "]" * 30, "1e999",
                         json.dumps("y" * 4001)):
            self.assertEqual(ui_observations.reported(line(unusable)), {"A.t": {"test": "A.t", "status": "unusable"}})
        self.assertGreater(len(line(json.dumps(["x" * 150] * 150))), ui_observations.MAX_REPORT_LINE)
        ok = ui_observations._side("ok", dict(status="displayed", displayed=EXPECTED))
        row = dict(control="Team", action="select Garden", expected=EXPECTED, fixture=dict(path=FIXTURE, blob="b", origin="project"),
                   baseline=ui_observations._side("FAIL", {"test": "A.t", "status": "unusable"}), candidate=ok)
        outcome, reason = ui_observations._outcome(row, True)
        self.assertEqual(outcome, "unobserved")
        self.assertIn("reported a displayed result on the original that cannot be recorded", reason)
        self.assertIn("at most 500 items in a list, 4000 characters in a text and 20000 characters in all", reason)
        self.assertNotIn("without reporting", reason)


    def test_only_the_declared_tests_are_kept_and_a_long_line_is_never_parsed(self):
        def line(test, displayed, first=True):
            row = {"test": test, "status": "displayed", "displayed": displayed}
            return "ROCKFLOW_UI_OBSERVATION " + json.dumps(row if first else dict(reversed(list(row.items()))))

        output = "\n".join([line("A.t", ["one"]), line("B.t", ["two"]), line("C.t", ["three"])])
        self.assertEqual(sorted(ui_observations.reported(output, {"A.t", "C.t"})), ["A.t", "C.t"])
        self.assertEqual(sorted(ui_observations.reported(output)), ["A.t", "B.t", "C.t"])
        # Past the bound the line is not parsed at all: what follows the test's name need not even be JSON.
        long = 'ROCKFLOW_UI_OBSERVATION {"test": "A.t", "status": "displayed", "displayed": [' + "9" * 30000
        self.assertEqual(ui_observations.reported(long, {"A.t"}), {"A.t": {"test": "A.t", "status": "unusable"}})
        self.assertEqual(ui_observations.reported(long, {"B.t"}), {})
        # A long line that does not name its test first cannot be attributed, and is not searched for a name.
        self.assertEqual(ui_observations.reported(line("A.t", ["x" * 150] * 150, first=False)), {})
        # Only what is compared is kept from a report: nothing else a project wrote into the line is recorded.
        extra = 'ROCKFLOW_UI_OBSERVATION {"test": "A.t", "status": "displayed", "displayed": [1], "note": "\\udc80"}'
        self.assertEqual(ui_observations.reported(extra), {"A.t": {"test": "A.t", "status": "displayed", "displayed": [1]}})
        gone = 'ROCKFLOW_UI_OBSERVATION {"test": "A.t", "status": "missing_control", "displayed": [1]}'
        self.assertEqual(ui_observations.reported(gone), {"A.t": {"test": "A.t", "status": "missing_control"}})
        # A short report and a long one for the same test observe nothing, as two short ones do.
        self.assertEqual(ui_observations.reported(line("A.t", ["one"]) + "\n" + long), {"A.t": {"status": "ambiguous"}})


    def test_the_view_for_a_model_is_short_and_leaves_the_record_alone(self):
        long, small = {"rows": ["Task %03d" % n for n in range(400)], "count": "400 of 400 tasks"}, {"rows": [], "count": "0"}
        row = dict(test="A.t", outcome="demonstrated", reason="r", expected=small,
                   baseline=ui_observations._side("FAIL", dict(status="displayed", displayed=long)),
                   candidate=ui_observations._side("ok", dict(status="displayed", displayed=small)))
        skipped = dict(test="B.t", outcome="skipped", reason="s", expected=long,
                       baseline=ui_observations._side("skipped 'no driver'", None),
                       candidate=ui_observations._side("skipped 'no driver'", None))
        proof = dict(status="ui_behavior_demonstrated", ui_behavior=dict(version=1, binding=dict(base="b", tree="t"),
                                                                         observations={"m::A.t": row, "m::B.t": skipped}))
        kept = json.dumps(proof, sort_keys=True)
        view = ui_observations.for_model(proof)
        self.assertEqual(json.dumps(proof, sort_keys=True), kept)  # The record itself is not touched.
        seen = view["ui_behavior"]["observations"]
        text = json.dumps(long)
        self.assertEqual(seen["m::A.t"]["baseline"]["displayed"], text[:600] + " ... (%d characters in all)" % len(text))
        self.assertEqual((seen["m::A.t"]["baseline"]["equals_expected"], seen["m::A.t"]["candidate"]["equals_expected"]),
                         (False, True))
        # A value that is short already is given as it is, and a side that displayed nothing gains nothing.
        self.assertEqual((seen["m::A.t"]["candidate"]["displayed"], seen["m::A.t"]["expected"]), (small, small))
        self.assertEqual(seen["m::B.t"]["baseline"], skipped["baseline"])
        self.assertTrue(seen["m::B.t"]["expected"].endswith("characters in all)"))
        self.assertEqual((view["status"], view["ui_behavior"]["binding"]), (proof["status"], proof["ui_behavior"]["binding"]))
        # A proof without UI observations, or no proof at all, is passed through.
        for other in (None, {}, dict(status="demonstrated"), dict(ui_behavior=None)):
            self.assertIs(ui_observations.for_model(other), other)


class Outcomes(unittest.TestCase):
    """Each outcome from both sides of one paired run, without a project: the rule that tells them apart."""

    def row(self, baseline, candidate, origin="project"):
        return dict(control="Team", action="select Garden", expected=EXPECTED, fixture=dict(path=FIXTURE, blob="b", origin=origin),
                    baseline=baseline, candidate=candidate)

    def side(self, status, displayed=None, reported="displayed"):
        return ui_observations._side(status, None if reported == "" else dict(status=reported, displayed=displayed))

    def outcome(self, baseline, candidate, credited=True, **options):
        return ui_observations._outcome(self.row(baseline, candidate, **options), credited)[0]

    def test_every_outcome_has_its_own_rule(self):
        wrong, right = {"rows": [], "count": "0 of 5 tasks"}, EXPECTED
        ok, failed = self.side("ok", right), self.side("FAIL", wrong)
        self.assertEqual(self.outcome(failed, ok), "demonstrated")
        self.assertEqual(self.outcome(failed, self.side("FAIL", wrong)), "wrong_result")
        self.assertEqual(self.outcome(failed, self.side("ok", wrong)), "wrong_result")  # A pass that displayed another result.
        self.assertEqual(self.outcome(self.side("ok", right), ok), "unchanged")
        self.assertEqual(self.outcome(self.side("ERROR", reported=""), ok), "setup_failure")
        self.assertEqual(self.outcome(self.side("not_reported", reported=""), ok), "setup_failure")
        self.assertEqual(self.outcome(self.side("FAIL", reported="missing_control"), ok), "missing_control")
        self.assertEqual(self.outcome(self.side("skipped 'no driver'", reported=""), ok), "skipped")
        self.assertEqual(self.outcome(failed, self.side("skipped 'no driver'", reported="")), "skipped")
        self.assertEqual(self.outcome(self.side("FAIL", reported=""), ok), "unobserved")
        self.assertEqual(self.outcome(failed, ok, credited=False), "unobserved")
        self.assertEqual(self.outcome(self.side("FAIL", right), ok), "unobserved")  # It failed for another reason.
        self.assertEqual(self.outcome(failed, ok, origin="changed"), "unobserved")  # Not the same fixture on both.
        self.assertEqual(self.outcome(failed, ok, origin="missing"), "unobserved")

    def test_the_worst_outcome_decides_and_a_skip_always_leaves_its_checklist(self):
        def proof(*outcomes):
            rows = {str(n): dict(self.row({}, {}), outcome=o, reason=o + ".") for n, o in enumerate(outcomes)}
            report = {"status": "demonstrated", "fail_to_pass": []}
            ui_observations.apply(report, rows)
            return report

        self.assertEqual(proof("demonstrated", "demonstrated")["status"], "ui_behavior_demonstrated")
        manual = proof("demonstrated", "skipped")
        self.assertEqual((manual["status"], manual["reason_code"]), ("manual_preview", "ui_check_not_automated"))
        self.assertEqual(len(manual["ui_behavior"]["manual_preview"]["checklist"]), 3)
        for worst in ("unchanged", "unobserved", "wrong_result", "missing_control", "setup_failure"):
            blocked = proof("demonstrated", "skipped", worst)
            self.assertEqual((blocked["status"], blocked["reason_code"]), ("not_demonstrated", "ui_" + worst))
            # The check that did not run is still listed: a request its proof does not hold back can finish.
            self.assertEqual([item["test"] for item in blocked["ui_behavior"]["manual_preview"]["items"]], ["1"])
            self.assertNotIn("manual_preview", proof("demonstrated", worst)["ui_behavior"])
        untouched = {"status": "observed_pair"}
        ui_observations.apply(untouched, {})
        self.assertEqual(untouched, {"status": "observed_pair"})

    def test_beside_other_evidence_an_observation_can_take_the_proof_away_but_never_replaces_it(self):
        def proof(status, *outcomes, **extra):
            rows = {str(n): dict(self.row({}, {}), outcome=o, reason=o + ".") for n, o in enumerate(outcomes)}
            report = dict({"status": status, "reason_code": "observed_requested_calls", "fail_to_pass": []}, **extra)
            ui_observations.apply(report, rows, decides=False)
            return report

        kept = proof("requested_examples_demonstrated", "demonstrated")
        self.assertEqual((kept["status"], kept["reason_code"]), ("requested_examples_demonstrated", "observed_requested_calls"))
        self.assertNotIn("manual_preview", kept["ui_behavior"])
        listed = proof("requested_examples_demonstrated", "demonstrated", "skipped")
        self.assertEqual(listed["status"], "requested_examples_demonstrated")
        self.assertEqual([item["test"] for item in listed["ui_behavior"]["manual_preview"]["items"]], ["1"])
        for worse in ("unchanged", "unobserved", "wrong_result", "missing_control", "setup_failure"):
            taken = proof("requested_examples_demonstrated", "demonstrated", worse)
            self.assertEqual((taken["status"], taken["reason_code"]), ("not_demonstrated", "ui_" + worse))
        # Where it would decide, unusable paired runs stay the reason: a skip does not rename them a manual check.
        rows = {"0": dict(self.row({}, {}), outcome="skipped", reason="skipped.")}
        unusable = {"status": "not_demonstrated", "reason_code": "incomplete_evidence", "incomplete": ["x"], "fail_to_pass": []}
        ui_observations.apply(unusable, rows)
        self.assertEqual((unusable["status"], unusable["reason_code"]), ("not_demonstrated", "incomplete_evidence"))
        self.assertEqual(len(unusable["ui_behavior"]["manual_preview"]["checklist"]), 3)

    def test_a_request_to_keep_behavior_is_not_renamed_by_an_observation(self):
        def proof(*outcomes):
            rows = {str(n): dict(self.row({}, {}), outcome=o, reason=o + ".") for n, o in enumerate(outcomes)}
            report = {"status": "not_applicable", "reason_code": "behavior_preserving_refactor", "fail_to_pass": []}
            ui_observations.apply(report, rows, preserving=True)
            return report

        for same in (("unchanged",), ("demonstrated",), ("unchanged", "demonstrated")):
            kept = proof(*same)
            self.assertEqual((kept["status"], kept["reason_code"]), ("not_applicable", "behavior_preserving_refactor"))
            self.assertNotIn("manual_preview", kept["ui_behavior"])
        listed = proof("unchanged", "skipped")  # A check that did not run is still listed, whatever the request.
        self.assertEqual(listed["status"], "not_applicable")
        self.assertEqual([item["test"] for item in listed["ui_behavior"]["manual_preview"]["items"]], ["1"])
        for broken in ("unobserved", "wrong_result", "missing_control", "setup_failure"):
            taken = proof("unchanged", broken)
            self.assertEqual((taken["status"], taken["reason_code"]), ("not_demonstrated", "ui_" + broken))


class BlockedBeside(OrchardProject):
    def test_a_review_that_blocks_beside_an_unobserved_check_is_corrected(self):
        save(self.config, dict(load(self.config), corrections=2))
        real, blocked = Model.complete, []

        def complete(model, role, system, ctx):
            if role == "review" and not blocked:
                blocked.append(ctx)
                return {"verdict": "block", "summary": "Not yet.", "findings": [{"path": SOURCE, "issue": "The label is missing."}]}
            return real(model, role, system, ctx)

        with patch.object(Model, "complete", complete):
            run = self.checked(FIX, added(SKIPPED_TEST))
        self.assertEqual(len(blocked), 1)
        self.assertNotEqual(run["status"], "running")
        self.assertGreater(len(run["attempts"]), 1)  # The correction the review asked for was made.
