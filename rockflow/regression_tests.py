"""The regression test a new feature leaves behind, so that a later change cannot break it unseen.

A fix has always needed a test that fails before and passes after. A new feature did not: it could be ready without any
test. The planner and the implementer are now told to bring one, and are asked once more when they did not. The independent
review says what each test checks and whether it would notice the feature breaking. None of this stops a change: a
feature without a useful test stays ready as before, and one plain line says that nothing guards it.
"""
import re

from .core import pytest_command
from .page_changes import sort
from .verification import measures_inventory, presentation_only, test_module

INSTRUCTIONS = (
    "This project keeps growing, and only its tests stop a later change from breaking an earlier one unseen. When this request adds or "
    "changes what the program does or how it handles data, bring its regression test with it, in the project's own suite. "
    "First look for a test that already checks the behavior: then add none and name it in the summary. {where} "
    "Use small made-up data and the public function or page a user reaches, replace anything that loads, saves or sends real data, and assert the "
    "result the request asks for with its literal value, so that the test fails when the feature is taken out or goes wrong. That the "
    "code runs or returns something is no assertion of it. Name the test after the behavior in plain words. A change of only how "
    "something looks, reads or is arranged needs none.")
OPEN = "Add test methods to an existing test file of the same area where test_evolution lists it. The others are read-only: then add"
CLOSED = "The existing test files are read-only here, so add"
WHERE = " one new file named after the area and the behavior, that the project's test discovery finds, and repeat no test that is there."
PLAN_AGAIN = (
    "This plan adds behavior and no test of it. Plan the smallest regression test of that behavior as regression_tests describes, and keep "
    "the rest of the plan. When a test already checks it, or none can be useful, return the plan as it was and say why in its summary.")
IMPLEMENT_AGAIN = (
    "This candidate adds behavior and no test of it. Add the smallest regression test of that behavior as regression_tests describes, "
    "and leave the rest of the candidate as it is. When a test already checks it, or none can be useful, return no edits and say why in the summary.")
REVIEW = (
    "These tests come with the change. Return regression_findings with one row per entry of tests, in the same order: "
    "{\"test\":\"copied\",\"checks\":\"one short sentence in the words of someone who uses the program: what goes wrong if this "
    "test fails\",\"guards\":true or false}. guards is true only when the test asserts the behavior the request asks for and "
    "would fail if that behavior were missing or plausibly wrong, not when it only shows that the code runs. guards false alone does not block.")
UNGUARDED = "No test guards this change, so a later change could break it unnoticed."
WEAK = "The tests that came with this change would not notice if it broke, so a later change could break it unnoticed."


def instructions(opened):
    """opened: whether the project's settings let a change add to an existing test file."""
    return {"instructions": INSTRUCTIONS.format(where=(OPEN if opened else CLOSED) + WHERE)}


def near(repo, revision, paths):
    """The existing test modules that name one of these program modules: where a test of them may be already."""
    stems = sorted({path.rsplit("/", 1)[-1][:-3] for path in paths if path.endswith(".py") and not _test(path)} - {"__init__", "__main__"})
    if not stems:
        return []
    found = repo.names("grep", "-l", "-z", "-w", "-F", *(part for stem in stems for part in ("-e", stem)), revision, ok=(0, 1))
    return sorted(name.partition(":")[2] for name in found if test_module(name.partition(":")[2]))[:20]


def _test(path):
    return test_module(path) or "tests" in path.split("/")[:-1] or path.split("/")[-1] == "conftest.py"


def tests(cases, paths, there):
    """The tests this candidate adds or changes: unittest methods, and whole files of a suite that has none."""
    return sorted(cases) + sorted(path for path in paths if test_module(path) and path in there and not any(
        label.startswith(path + "::") for label in cases))


def wanted(intent, paths, checks):
    """Whether a change of these files should bring a test. A fix has a stricter rule of its own, and a refactoring keeps what is there."""
    program = [path for path in paths if not _test(path)]
    return (intent not in ("fix", "refactor") and any(path.lower().endswith((".py", ".json", ".sql", ".yaml", ".yml", ".toml", ".csv")) for path in program)
            and not presentation_only(paths) and any(
                measures_inventory(check) or check.kind == "behavioral" and check.visibility != "hidden" and pytest_command(check.argv) for check in checks))


def looks_only(repo, base, tree, paths):
    return not sort(repo, base, tree, paths)["logic"]


def read(rows, labels):
    """{test: (what it checks, whether it guards the change)}. What cannot be used is left out: this account never refuses a review."""
    found = {}
    for row in rows if isinstance(rows, list) else ():
        if isinstance(row, dict) and row.get("test") in labels and type(row.get("guards")) is bool and isinstance(row.get("checks"), str):
            found[row["test"]] = (" ".join(row["checks"].split())[:300], row["guards"])
    return found


def plain(label):
    """A test's own name as words: "path::Class.test_an_overdue_loan_is_listed" says "An overdue loan is listed"."""
    if "::" not in label:
        return label
    words = re.sub(r"^test_?", "", label.rsplit(".", 1)[-1]).replace("_", " ").strip()
    return words[:1].upper() + words[1:] or label


def account(labels, review, proof, due, why=""):
    """What the finished change says about its tests. due: it should have brought one. why: what the model said when it brought none."""
    found = read((review or {}).get("regression_findings"), labels)
    same = set(proof.get("pass_on_both") or ())
    rows = [dict(test=label, checks=(found.get(label) or ("",))[0] or plain(label),
                 guards=False if label in same else (found.get(label) or (None, None))[1]) for label in labels]
    result = dict(tests=rows, unguarded="", due=bool(due))
    if due and not rows:
        result.update(unguarded=UNGUARDED, why=why[:600])
    elif due and all(row["guards"] is False for row in rows):
        result["unguarded"] = WEAK
    return result
