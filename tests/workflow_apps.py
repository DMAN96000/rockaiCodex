"""Two fictional applications for auditing who does the verification work, and a scripted model for both.

metrics-board filters a team's metrics; initiatives-tracker lists the initiatives in one status. Each has one
defect a user would describe in a sentence. With harness=True the project owner has registered a harness that
reads literal examples from a JSON file, which is the evidence setup RockFlow needs to show the same case failing
before and passing after. With harness=False that setup is missing.

Every model reply is scripted (a test double). Git, edits, both projects' unittest runs, approvals and acceptance
are real and stay inside the chosen directory. No reply here says anything about how a live model behaves.
"""
import json
from pathlib import Path
import re
import sys

from example.conversations.scripted import answer_for, selection_account
from example.dashboard.fixture import MODELS
from rockflow.core import save
from rockflow.git import GitRepo
from rockflow.onboarding import regression_check
from rockflow.workspace import Workspace

HARNESS = '''import json
from pathlib import Path
import unittest
{imports}


def example(row):
    def check(self):
        self.assertEqual({call}, row["expected"])
    return check


class {name}(unittest.TestCase):
    pass


for row in json.loads(Path("{cases}").read_text()):
    setattr({name}, "test_" + row["id"], example(row))
'''

METRICS = dict(
    id="metrics-board", source="metrics_board/filters.py", cases="team_filter_examples.json",
    harness="tests/test_team_filter_examples.py", klass="test_team_filter_examples.TeamFilterExamples",
    files={
        "metrics_board/__init__.py": "",
        "metrics_board/filters.py": '''"""Filters for the fictional metrics board."""
from collections import namedtuple

Metric = namedtuple("Metric", "name team value")
BOARD = [Metric("Signups", "Growth", 120), Metric("Activation", "Growth", 48), Metric("Uptime", "Platform", 99)]


def filter_by_team(metrics, team):
    """The metrics one team owns."""
    return [metric for metric in metrics if metric.team == team]
''',
        "tests/test_filters.py": '''import unittest

from metrics_board.filters import BOARD, filter_by_team


class TeamFilterTest(unittest.TestCase):
    def test_exact_team_name(self):
        self.assertEqual([m.name for m in filter_by_team(BOARD, "Growth")], ["Signups", "Activation"])

    def test_unknown_team_is_empty(self):
        self.assertEqual(filter_by_team(BOARD, "Finance"), [])
''',
    },
    harness_source=HARNESS.format(
        imports="from metrics_board.filters import BOARD, filter_by_team", name="TeamFilterExamples",
        call='", ".join(m.name for m in filter_by_team(BOARD, row["input"]))', cases="team_filter_examples.json"),
    request="The team filter shows nothing when I type the team in lowercase. Fix it.",
    unclear="Make the team filter better.",
    old="    return [metric for metric in metrics if metric.team == team]",
    new="    wanted = team.strip().casefold()\n    return [metric for metric in metrics if metric.team.casefold() == wanted]",
    wrong="    return [metric for metric in metrics if metric.team == team.strip()]",
    partial="    return [metric for metric in metrics if metric.team.casefold() == team.casefold()]",
    example=dict(id="lowercase_team", input="growth", expected="Signups, Activation"),
    passing_example=dict(id="exact_team", input="Growth", expected="Signups, Activation"),
    summary="Match the team name without regard to case.",
)

INITIATIVES = dict(
    id="initiatives-tracker", source="initiatives/status.py", cases="status_view_examples.json",
    harness="tests/test_status_view_examples.py", klass="test_status_view_examples.StatusViewExamples",
    files={
        "initiatives/__init__.py": "",
        "initiatives/status.py": '''"""The status view of the fictional initiatives tracker."""
from collections import namedtuple

Initiative = namedtuple("Initiative", "title status")
PORTFOLIO = [Initiative("Onboarding refresh", "on_track"), Initiative("Billing migration", "at_risk"),
             Initiative("Search relevance", "at_risk"), Initiative("Archive tooling", "done")]


def status_view(initiatives, status):
    """Titles of the initiatives in one status."""
    return [item.title for item in initiatives if item.status == status]
''',
        "tests/test_status.py": '''import unittest

from initiatives.status import PORTFOLIO, status_view


class StatusViewTest(unittest.TestCase):
    def test_stored_status_name(self):
        self.assertEqual(status_view(PORTFOLIO, "done"), ["Archive tooling"])

    def test_unknown_status_is_empty(self):
        self.assertEqual(status_view(PORTFOLIO, "paused"), [])
''',
    },
    harness_source=HARNESS.format(
        imports="from initiatives.status import PORTFOLIO, status_view", name="StatusViewExamples",
        call='", ".join(status_view(PORTFOLIO, row["input"]))', cases="status_view_examples.json"),
    question="Why is the At risk view empty when two initiatives are at risk?",
    request="The At risk status view is empty although two initiatives are at risk. Fix it.",
    unclear="Tidy how the status view treats labels.",
    feature_on_existing="Add support for the At risk label in the status view.",
    # Only added next to the existing code, which stays whole: a genuinely new operation.
    feature_additive="Add a status_count() helper that counts the initiatives in one status.",
    additive='\n\n\ndef status_count(initiatives, status):\n    """How many initiatives are in one status."""\n'
             "    return len(status_view(initiatives, status))",
    old="    return [item.title for item in initiatives if item.status == status]",
    new='    wanted = status.strip().lower().replace(" ", "_")\n'
        "    return [item.title for item in initiatives if item.status == wanted]",
    wrong="    return [item.title for item in initiatives if item.status == status.strip()]",
    partial='    return [item.title for item in initiatives if item.status == status.lower().replace(" ", "_")]',
    example=dict(id="at_risk_label", input="At risk", expected="Billing migration, Search relevance"),
    passing_example=dict(id="stored_name", input="at_risk", expected="Billing migration, Search relevance"),
    summary="Match the status label people see to the stored status.",
)
APPS = {app["id"]: app for app in (METRICS, INITIATIVES)}
# The recommendation the analysis of the status view offers, and an alternative that changes nothing.
NORMALIZE = "Normalize the status label in status_view() so the label people see matches the stored status."
ASK_OWNER = "Ask whoever owns the tracker whether the view should receive stored names instead."


def create(root, *, harness=True, corrections=2):
    """Build both projects under root (which must not exist yet) and return the dashboard home."""
    root = Path(root).resolve()
    root.mkdir(parents=True)
    projects = []
    for name, app in APPS.items():
        directory = root / name
        files = dict(app["files"])
        if harness:
            files.update({app["cases"]: "[]\n", app["harness"]: app["harness_source"]})
        for path, content in files.items():
            (directory / path).parent.mkdir(parents=True, exist_ok=True)
            (directory / path).write_text(content, encoding="utf-8")
        repo = GitRepo(directory)
        repo.init("main")
        repo.git("config", "user.name", "Fictional demo")
        repo.git("config", "user.email", "demo@example.invalid")
        repo.git("add", ".")
        repo.git("commit", "-m", f"Initialize the fictional {name} project")
        paths = sorted(files)
        check = regression_check(sys.executable, "unittest", paths, [p for p in paths if p.startswith("tests/test_")])
        if harness:
            check.update(regression_cases=app["cases"], case_test_class=app["klass"])
        config = root / f"{name}.json"
        save(config, {"repo": name, "storage": f"{name}.runs", "base": "main", "ask_about_tests": False, "read": ["*"],
                      "write": [app["source"], app["cases"]] if harness else [app["source"]],
                      "corrections": corrections, "adapter": "workflow_apps:AppModel", "model_options": {},
                      "checks": [check]})
        projects.append({"id": name, "name": name, "config": str(config)})
    home = Workspace(root / "dashboard").home
    save(home / "projects.json", {"projects": projects})
    save(home / "models.json", MODELS)
    return home


PROOF_ARGV = ("-m", "unittest", "discover", "-v", "-b", "-s", "tests")


def write_proof(directory, app=METRICS):
    """Write the smallest source-only before-and-after pair as two plain directories, for trying a command runner.

    original-with-example/ is the project with the example added and the source untouched; candidate/ has the one
    changed source line as well. A runner that executes `<python> -m unittest discover -v -b -s tests` in each must
    report exit 1 with test_<example id> FAIL in the first and exit 0 with it ok in the second.
    """
    directory = Path(directory)
    files = dict(app["files"], **{app["harness"]: app["harness_source"],
                                  app["cases"]: json.dumps([app["example"]]) + "\n"})
    found = {}
    for name, source in (("original-with-example", files[app["source"]]),
                         ("candidate", files[app["source"]].replace(app["old"], app["new"]))):
        for path, content in dict(files, **{app["source"]: source}).items():
            (directory / name / path).parent.mkdir(parents=True, exist_ok=True)
            (directory / name / path).write_text(content, encoding="utf-8")
        found[name] = directory / name
    return found


class AppModel:
    """Scripted roles for either fictional project. It plans the source change alone, as a model that has not
    been told about the evidence would, and adds the example only when the engine asks for one.

    fix selects what the implementer writes: "right", "wrong" (a change that leaves the defect),
    "wrong_then_right" (the wrong change, corrected once the approved check has really failed) or "review_fix"
    (a change that passes the example and that the reviewer blocks once, for a reason the example does not cover).
    targets_cases says whether the recommendation the analysis offers names the example file among its targets.
    example names the example it records: "example" exposes the defect; "passing_example" already passes; None
    records none, even when asked.
    """
    label = "scripted workflow audit (test double)"

    def __init__(self, options=None, *, fix="right", targets_cases=True, example="example"):
        self.fix, self.targets_cases, self.example = fix, targets_cases, example
        self.seen = []  # (role, feedback) for each answer, so a test can read what the engine asked for.
        self.calls = []

    def for_model(self, entry):
        return self

    @staticmethod
    def app(ctx):
        for key in ("target_project", "selected_name"):
            name = Path(str(ctx.get(key) or "")).name
            if name in APPS:
                return APPS[name]
        paths = (ctx.get("repository") or {}).get("paths", [])
        return next(app for app in APPS.values() if app["source"] in paths)

    def complete(self, role, system, ctx):
        self.calls.append(role)
        if ctx.get("observations"):  # Once per answer: the call that only asks to read files is not counted.
            self.seen.append((role, ctx.get("feedback")))
        app = self.app(ctx)
        reply = getattr(self, "_" + role)(app, ctx)
        if role == "analysis":
            plans = {NORMALIZE: ("implement_change", [(app["source"], "modify", app["summary"])] + (
                [(app["cases"], "modify", "Record the label people see as a regression example.")]
                if self.targets_cases else []), [("The At risk label lists both at-risk initiatives.", True)])}
            return answer_for(reply, system, plans)
        return reply

    @staticmethod
    def _intake(app, ctx):
        message = ctx["message"].strip()
        number = re.search(r"\b(?:recommendation|option)\s*#?\s*(\d)\b", message.lower())
        if number and ctx["recommendation_count"]:
            return {"action": "followup", "target": ctx["selected_name"], "recommendation": int(number.group(1))}
        if message == app.get("question"):
            return {"action": "analysis"}
        return {"action": "change", "target": ctx["selected_name"]}

    @staticmethod
    def _analysis(app, ctx):
        if not ctx["observations"]:
            paths = [app["source"]] + ([app["cases"]] if app["cases"] in ctx["repository"]["paths"] else [])
            return {"inspect": {"reads": [{"path": path} for path in paths]}}
        return dict(
            summary="The view compares the label it is given with the stored status exactly, so At risk never "
                    "equals at_risk.",
            findings=[{"claim": "Observed: status_view() compares the given status with the stored one exactly.",
                       "evidence": [app["source"]], "qualification": "Read in status_view(); no tests ran.",
                       "basis": "observed"}],
            recommendation=NORMALIZE, alternatives=[ASK_OWNER],
            tradeoffs=["It changes what the view accepts.", "It delays the fix."], open_questions=[],
            verification="The At risk label lists both at-risk initiatives.")

    @staticmethod
    def _plan(app, ctx):
        if not ctx["observations"]:
            return {"inspect": {"reads": [{"path": app["source"]}]}}
        if ctx["request"] == app["unclear"] and not ctx["answers"]:
            return {"question": "Which behavior should change? For example: should the filter ignore case, "
                                "ignore surrounding spaces, or match part of a name?"}
        revised = bool(ctx.get("previous_plan"))
        return dict(summary=app["summary"], steps=["Change the comparison.", "Compare the result with the request."],
                    paths=[app["source"], app["cases"]] if revised else [app["source"]], checks=[])

    def _implement(self, app, ctx):
        plan, feedback = ctx["plan"], ctx.get("feedback") or {}
        if not ctx["observations"]:
            return {"inspect": {"reads": [{"path": p} for p in plan["paths"]]}}
        texts = {item["path"]: item.get("text") or "" for page in ctx["observations"] for item in page["reads"]}
        source = texts.get(app["source"], "")
        if ctx["request"] == app.get("feature_additive"):
            edits = [] if "def status_count" in source else [
                dict(path=app["source"], old=app["old"], new=app["old"] + app["additive"])]
            return dict(summary="Add status_count()", edits=edits)
        if feedback.get("regression_evidence") and self.example is None:
            return dict(summary=app["summary"], edits=[])  # Nothing the registered harness could exercise.
        if feedback.get("regression_evidence") and app["cases"] not in plan["paths"]:
            return {"replan": "Include the registered example file."}
        example = app[self.example or "example"]
        if self.example and app["cases"] in plan["paths"] and example["id"] not in texts.get(app["cases"], ""):
            return dict(summary="Record the reported input as a regression example",
                        edits=[dict(path=app["cases"], old="[]", new=json.dumps([example]))])
        if app["old"] in source:
            first = {"right": app["new"], "review_fix": app["partial"]}.get(self.fix, app["wrong"])
            return dict(summary=app["summary"], edits=[dict(path=app["source"], old=app["old"], new=first)])
        if app["partial"] in source and feedback.get("review"):
            return dict(summary="Also ignore surrounding spaces, as the review asked",
                        edits=[dict(path=app["source"], old=app["partial"], new=app["new"])])
        if app["wrong"] in source and self.fix == "wrong_then_right" and feedback.get("failed_checks"):
            return dict(summary="Correct the comparison the failing example exposed",
                        edits=[dict(path=app["source"], old=app["wrong"], new=app["new"])])
        if app["wrong"] in source:  # A model that keeps offering a change that does not fix the defect.
            marker = "  # retried" * (source.count("# retried") + 1)
            return dict(summary="Try the same comparison again",
                        edits=[dict(path=app["source"], old=app["wrong"] + "  # retried" * source.count("# retried"),
                                    new=app["wrong"] + marker)])
        return dict(summary="No scripted edit for this request", edits=[])

    @staticmethod
    def _review(app, ctx):
        reply = dict(verdict="pass", summary="The change matches the request and the observed example.", findings=[])
        if "+" + app["partial"] in ctx["diff"]:
            reply = dict(verdict="block", summary="Surrounding spaces still defeat the comparison.",
                         findings=[dict(path=app["source"], issue="A value with surrounding spaces still matches nothing.")])
        if ctx.get("blocking_findings"):
            reply["assessments"] = [dict(id=item["id"], resolved=True, evidence="Addressed in the current diff.")
                                    for item in ctx["blocking_findings"]]
        if ctx.get("test_comparisons"):
            reply["test_assessments"] = [dict(row, relation="desired_behavior", evidence="Checks the requested behavior.")
                                         for row in ctx["test_comparisons"]]
        reply.update(selection_account(ctx))
        return reply

