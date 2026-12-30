"""Displayed UI behavior, observed by a project-owned unittest on the original and on the candidate.

A test module declares its UI observations as a literal the engine reads without importing the module:

    ROCKFLOW_UI_OBSERVATIONS = {
        "TeamFilter.test_selecting_garden_shows_its_tasks": {
            "fixture": "tests/fixtures/orchard_tasks.json",
            "control": "Team",
            "action": "select Garden",
            "expected": {"rows": ["Prune the apple trees", "Mulch the beds"], "count": "2 of 5 tasks"},
        },
    }

Each declared test drives the UI with that fixture and reports what the UI displayed as one line of the check's
output, written when the test process ends so that it cannot interleave with unittest's own lines:

    ROCKFLOW_UI_OBSERVATION {"test": "TeamFilter.test_selecting_garden_shows_its_tasks", "status": "displayed", "displayed": {...}}

or {"status": "missing_control"} when the control it would operate is not on the page.

A declaration may also say what the original is expected to show, so that a change that keeps or adds behavior is
compared as such and not as a fix:

    "original": "same"     a behavior this change keeps, such as a moved button's action. Both versions must display
                           the expected result and pass. A different result on the original means the patch changes it.
    "original": "absent"   a control that is new with this change. The original's test must run and report
                           missing_control; the candidate must display the expected result. A control the original
                           already has is not new.
    "original": "moved"    an existing control this change moves, which must still do what it did. One check finds the
                           control, reports where it is, operates it and reports what the page displayed just before
                           and just after: {"location": ..., "before_action": ..., "result": ...}. Its expected value
                           is {"location": ..., "result": ...}: where the candidate must show the control and what
                           operating it must display. The original must show the control somewhere else, operating it
                           must change what is displayed on both versions, and the result must be the same on both.
                           So the control that moved is the one that was operated, by the same test with the same
                           fixture, and its result is the result of operating it, not a table or caption that reads
                           the same either way. It is evidence about the control it operates and never decides a
                           request by itself: a control the request moves or replaces is resolved from the request
                           and the original page and checked by the project's probe (see ui_requests).

Without it, the original must display something other than the expected result and fail. What each declaration says
is checked by running it on both versions; the words of the request decide nothing here. The engine runs the same
narrowed command on the original with the candidate's test module and on the candidate, checks that the fixture is
one and the same file on both, and compares what was displayed with the declared expectation.

Source text is never evidence here, and nothing here runs or imports project code. A check that could not run
(a skip) is not a pass: it leaves a short manual Preview checklist under its own status, and that status is never
worded as automated proof.
"""
import ast
import json
from pathlib import PurePosixPath
import re

from . import page_changes
from .core import Stop
from .verification import _discovery, bounded_parse, methods, module_command

MARKER = "ROCKFLOW_UI_OBSERVATION"
DECLARATION = "ROCKFLOW_UI_OBSERVATIONS"
DEMONSTRATED = "ui_behavior_demonstrated"
MANUAL = "manual_preview"
NEXT_STEP = ("Leave this candidate unaccepted. Start a new request from the target branch where the UI check can "
             "run on both versions with the same fixture. Revising this candidate cannot clear the missing comparison.")
FIELDS = ("fixture", "control", "action", "expected")
# How to write a declared check, for an implementer that has not seen one. An ordinary assertion never says what was
# displayed, so it cannot stand in for this.
HOW_TO_DECLARE = (
    "In the test module, assign one literal at module level: " + DECLARATION + ' = {"Class.test_method": {"fixture": '
    '"path of one data file in the project, or of this module when the data is written in it", "control": "what is looked at or operated, in the words the request uses for it", "action": "what is done", '
    '"expected": the displayed result as plain data}}. The named test loads that fixture, renders the page with the '
    "project's own code, asserts that what is displayed equals the expected value, and before asserting reports it as "
    "one line of output: " + MARKER + ' {"test": "Class.test_method", "status": "displayed", "displayed": the actual '
    "value}. Write that line to sys.__stdout__ from an atexit handler, so that unittest does not capture it. The "
    "original must display something else with the same fixture.")
# What the operator is told when a request about how something looks or reads has no such check.
DISPLAY_ACTION = (
    "This request is about what is displayed. It is verified by a project test that declares it in " + DECLARATION +
    " and reports what the original and the candidate display with the same data (INTEGRATION.md, Declared UI "
    "observations). A new request can ask for that test.")
ORIGINAL = ("same", "absent", "moved")  # The optional "original" field: what the original is expected to show.
# What a check of a moved control reports, and what it declares as expected.
MOVE_REPORT = ("location", "before_action", "result")
MOVE_EXPECTED = ("location", "result")
# From the outcome that decides least to the one that decides most when a candidate declares several observations.
SEVERITY = ("kept", "moved", "demonstrated", "introduced", "skipped", "click_unproven", "unchanged", "not_moved",
            "not_kept", "not_absent", "unobserved", "wrong_result", "missing_control", "setup_failure")
# Outcomes in which the observation contradicts its own declaration. They stop a candidate whatever the request says.
CONTRADICTED = ("not_kept", "not_absent", "not_moved")
# Outcomes that keep the candidate but hold Accept back: automation could not establish what the check needs.
HELD = ("skipped", "click_unproven")
# What the operator is told to correct, by the kind of problem an outcome shows.
CORRECTIONS = {
    "skipped": "Run the check where its UI driver is available, or operate the control in a running disposable copy "
               "of the app. HTML Preview runs no scripts, so it cannot show what a click does.",
    "fixture": "Feed both versions the same fixture: keep the project's fixture file as it is, or add a new one "
               "with this candidate.",
    "observation": "Make the test report what the page displayed (one ROCKFLOW_UI_OBSERVATION line) on both versions.",
    "wrong_result": "The candidate does not display the declared result. Correct the candidate, or the declared "
                    "expectation if that is what is wrong.",
    "control": "The control was not found. Check the control the test operates; if it is new with this change, "
               'declare "original": "absent" for it.',
    "setup": "Make the test import and set up on the original too: it must not need code only the candidate has.",
    "no_change": "The original already displayed this result. Declare \"original\": \"same\" if this behavior is meant to "
                 "stay, and observe what the change alters in another check.",
    "nothing_changed": "Add a check that observes what this change alters on the page.",
    "changed_kept": "This patch changes a behavior declared to stay the same. Restore it, or declare its new result "
                    'without "original": "same" so the change is compared.',
    "not_new": "The control already exists on the original, so it is not new. Declare its result before and after "
               'the change instead of "original": "absent".',
    "not_a_fix": "A fix needs the original to display the wrong result. A control the original does not have cannot "
                 "show that.",
    "keep_unproven": "The request says existing behavior stays the same. Add a check that operates the control on both "
                     'versions with the same fixture and declares "original": "same" for its result.',
    "keep_same_control": "The request says a control this change moves keeps what it does. Add a check that operates "
                         'that same control on both versions with the same fixture and declares "original": "same" for '
                         "its result.",
    "not_moved": "The original already shows the control where the candidate does, so this check shows no move. "
                 "Correct the candidate, or the declared location if that is what is wrong.",
    "move_unproven": "Declare one check of the moved control with \"original\": \"moved\". With the same fixture on both "
                     "versions it finds that control, reports where it is, operates it and reports what the page "
                     "displayed just before and just after: {\"location\": ..., \"before_action\": ..., \"result\": ...}. "
                     "Its expected value is {\"location\": ..., \"result\": ...}.",
}
MAX_OBSERVATIONS = 12
# A fixture is one data file. Nothing that Python could import or run is ever fed to the original as a fixture.
FIXTURE_SUFFIXES = (".json", ".csv", ".tsv", ".txt", ".yaml", ".yml", ".xml", ".html", ".toml", ".ini")
MAX_REPORT_LINE = 20000
# Where a report names its test first, as the protocol writes it. A longer line is never parsed beyond this.
_NAMED_FIRST = re.compile(r'\s*\{\s*"test"\s*:\s*"([^"\\]{1,200})"')


def _text(value, limit):
    """A string that can be stored, shown and handed to Git as it is: no control or unencodable characters."""
    if not isinstance(value, str) or len(value) > limit:
        return False
    try:
        value.encode("utf-8")
    except UnicodeError:
        return False
    return all(ch >= " " and ch != "\x7f" or ch in "\n\t" for ch in value)


def _plain(value, depth=0):
    """JSON data only: what a displayed result and its expectation are compared as."""
    if value is None or isinstance(value, bool):
        return True
    if isinstance(value, int):
        return abs(value) < 2 ** 63
    if isinstance(value, float):
        return value == value and abs(value) != float("inf")
    if isinstance(value, str):
        return _text(value, 4000)
    if depth > 6:
        return False
    if isinstance(value, list):
        return len(value) <= 500 and all(_plain(item, depth + 1) for item in value)
    return (isinstance(value, dict) and len(value) <= 500
            and all(_text(key, 200) and _plain(item, depth + 1) for key, item in value.items()))


def _fixture_path(value):
    """One normalized relative path to a data file. A directory, a module or an odd spelling is not a fixture."""
    if not _text(value, 300) or not value or "\n" in value or "\t" in value or "\\" in value:
        return False
    path = PurePosixPath(value)
    return (not path.is_absolute() and path.as_posix() == value and ".." not in path.parts and "." not in path.parts
            and all(part and not part.startswith("-") for part in path.parts)
            and path.suffix.lower() in FIXTURE_SUFFIXES and path.name != path.suffix)


def _declared(path, source):
    """The module's declaration literal, validated. {} when the module declares none."""
    usable = False
    try:
        module = bounded_parse(source.decode("utf-8"))
        nodes = [node.value for node in module.body if isinstance(node, ast.Assign) and len(node.targets) == 1
                 and isinstance(node.targets[0], ast.Name) and node.targets[0].id == DECLARATION]
        if not nodes:
            return {}
        if len(nodes) != 1:
            raise ValueError("it is assigned more than once")
        rows = ast.literal_eval(nodes[0])
        usable = isinstance(rows, dict) and 0 < len(rows) <= MAX_OBSERVATIONS
        for name, row in rows.items() if usable else ():
            if not (_text(name, 200) and isinstance(row, dict) and set(FIELDS) <= set(row) <= set(FIELDS) | {"original"}
                    and row.get("original", "same") in ORIGINAL
                    and all(_text(row[field], 300) and row[field].strip() and "\n" not in row[field]
                            for field in ("control", "action"))
                    and (_fixture_path(row["fixture"]) or row["fixture"] == path) and _plain(row["expected"])
                    and len(json.dumps(row["expected"])) <= 4000
                    and (row.get("original") != "moved" or isinstance(row["expected"], dict)
                         and sorted(row["expected"]) == sorted(MOVE_EXPECTED))):
                raise Stop(f"{path}: the UI observation for {ascii(name)[:120]} needs exactly {', '.join(FIELDS)}: the "
                           "path of one fixture data file inside the project ("
                           + ", ".join(FIXTURE_SUFFIXES) + "), or this module's own path when its data is written in it, the control, the action, and the expected displayed "
                           'result as plain data; and optionally "original": "same", "absent" or "moved". The '
                           'expected result of a moved control is {"location": ..., "result": ...}.', category="verification")
    except (SyntaxError, ValueError, TypeError, RecursionError, UnicodeError, MemoryError) as exc:
        raise Stop(f"{path}: {DECLARATION} cannot be read as a literal ({ascii(str(exc))[:200]}).",
                   category="verification") from exc
    if not usable:
        raise Stop(f"{path}: {DECLARATION} must map 1 to {MAX_OBSERVATIONS} test names to their observations.",
                   category="verification")
    return rows


def declarations(repo, tree, cases, base=None):
    """{label: declaration} for the changed test cases their module declares as UI observations.

    Nothing a changed module declares is dropped without a word: a declaration has to name a test the module
    defines, and a declaration that is new or changed has to come with a change to that test, so that it is
    compared. A declaration the original already had, for a test this candidate leaves alone, is not this
    candidate's evidence and is left out.
    """
    found = {}
    for path in sorted({path for path, _, _ in cases.values()}):
        source = repo.git("cat-file", "blob", tree + ":" + path, max_stdout=300001)
        if DECLARATION.encode() not in source:
            continue
        rows = _declared(path, source)
        try:
            defined = {f"{cls}.{name}" for cls, name in methods(repo, tree, path)}
        except (SyntaxError, UnicodeError, ValueError, RecursionError):
            defined = set()
        before = {}
        if base and path in repo.entries(base):
            try:
                before = _declared(path, repo.git("cat-file", "blob", base + ":" + path, max_stdout=300001))
            except Stop:
                before = {}
        changed = {f"{cls}.{method}": label for label, (case_path, cls, method) in cases.items() if case_path == path}
        for name, row in rows.items():
            if name not in defined:
                raise Stop(f"{path}: {DECLARATION} names {ascii(name)[:120]}, which is not a test this module defines "
                           "as Class.test_method.", category="verification")
            if name in changed:
                found[changed[name]] = dict(row, test=name, module=path)
            elif before.get(name) != row:
                raise Stop(f"{path}: the UI observation for {ascii(name)[:120]} is new or changed, but its test is not, "
                           "so the two versions would not be compared. Change the test together with its declaration.",
                           category="verification")
    return found


def identities(declared, check):
    """{unittest identity: label} of the declared observations this check's discovery runs."""
    discovery = _discovery(check.argv)
    found = {}
    for label, row in declared.items() if discovery else ():
        target = module_command(discovery, row["module"])
        if target:
            found[f"{target[1]}.{row['test']}"] = label
    return found


def skipped(declared, check, outcome):
    """Identities of declared observations that this run reported as skipped. They are not passes and not losses."""
    reported_as = outcome.get("unittest_outcomes") or {}
    return sorted(identity for identity in identities(declared, check)
                  if reported_as.get(identity, {}).get("status", "").startswith("skipped"))


def reported(output, only=None):
    """{test: record} from a check's complete output. A test reported twice observes nothing, and neither does a
    report that cannot be recorded as bounded plain data: it is kept as "unusable", so it is not mistaken for no
    report at all.

    only: the declared tests whose reports are wanted. What is kept is then bounded by them: at most
    MAX_OBSERVATIONS records of at most MAX_REPORT_LINE characters each.
    """
    rows = {}
    for line in output.splitlines():
        if not line.startswith(MARKER + " "):
            continue
        body = line[len(MARKER) + 1:]
        if len(line) > MAX_REPORT_LINE:
            # Too long to record, and not parsed at that length: its test is read from where a report names it.
            named = _NAMED_FIRST.match(body)
            row = {"test": named.group(1), "status": "unusable"} if named and _text(named.group(1), 200) else None
        else:
            try:
                row = json.loads(body)
            except (ValueError, RecursionError):
                continue
            if (not isinstance(row, dict) or not _text(row.get("test"), 200)
                    or row.get("status") not in ("displayed", "missing_control")):
                row = None
            elif not _plain(row.get("displayed")):
                row = {"test": row["test"], "status": "unusable"}
            else:
                # Only what is compared is kept. Anything else a project put in the line is not recorded.
                row = {field: row[field] for field in ("test", "status", "displayed")
                       if field in row and (field != "displayed" or row["status"] == "displayed")}
        if row is None or (only is not None and row["test"] not in only):
            continue
        rows[row["test"]] = {"status": "ambiguous"} if row["test"] in rows else row
    return rows


def _entry(repo, tree, path):
    """("file", blob) for one regular file at exactly this path, ("absent", "") or ("other", "")."""
    listed = [line for line in repo.git("ls-tree", "-z", tree, "--", path).decode("utf-8", "replace").split("\0") if line]
    if not listed:
        return "absent", ""
    if len(listed) != 1:
        return "other", ""
    meta, _, name = listed[0].partition("\t")
    parts = meta.split()
    if name != path or len(parts) != 3 or parts[1] != "blob" or parts[0] not in ("100644", "100755"):
        return "other", ""  # A directory, a link, a submodule, or another path Git matched.
    return "file", parts[2]


def fixture(repo, base, tree, path):
    """Whose fixture this is, and whether the original and the candidate were fed the same file."""
    (was, before), (now, after) = _entry(repo, base, path), _entry(repo, tree, path)
    origin = ("missing" if now != "file" else "approved" if was == "absent" else
              "project" if was == "file" and before == after else "changed")
    if now == "file" and path.endswith(".py"):
        origin = "approved"  # The check's own module, with its data written in it: both versions run the candidate's.
    return dict(path=path, blob=after, origin=origin)


def approved_fixtures(repo, base, tree, declared):
    """Declared fixtures that are new with this candidate: data the operator approved with its diff.

    The original is run with them too, so both versions are fed the same file.
    """
    return sorted({row["fixture"] for row in declared.values()
                   if not row["fixture"].endswith(".py") and fixture(repo, base, tree, row["fixture"])["origin"] == "approved"})


def fixture_problem(repo, base, tree, declared):
    """Why a declared check's fixture cannot be fed to both versions, or ""."""
    for row in declared.values():
        origin = fixture(repo, base, tree, row["fixture"])["origin"]
        if origin in ("missing", "changed"):
            return (f"{row['module']}: the fixture {row['fixture']} of {row['test']} "
                    + ("is not in the candidate." if origin == "missing" else
                       "is changed by the candidate, so the original and the candidate would not be fed the same file."))
    return ""


def unreadable(rows):
    """What the declared checks that ran did not report in a form that can be read, or "". A wrong result, a missing
    control and a skip are findings, not this."""
    return " ".join(row["reason"] for row in rows.values() if row["fixture"]["origin"] in ("approved", "project")
                    and row["outcome"] == "unobserved" and row.get("check")
                    and any(row[side]["reported"] in ("", "ambiguous", "unusable") for side in ("baseline", "candidate")))[:1500]


def correction(problem):
    """The implementer's next instruction about its own declared check."""
    return {"display_check": dict(problem=problem, format=HOW_TO_DECLARE, instruction=(
        "Correct only the declared check, its report or its fixture. Keep the program change exactly as it is, and keep "
        "the project's own fixture files and tests unchanged: add a new small data file where none fits. Request a "
        "replan if a file is outside the plan."))}


def _side(status, record):
    record = record or {}
    side = dict(status=status, reported=record.get("status", ""))
    if record.get("status") == "displayed":
        side["displayed"] = record.get("displayed")
    return side


def _role(row):
    """The declared "original" field, kept on an assessed row only when it was declared."""
    return {"original": row["original"]} if row.get("original") in ORIGINAL else {}


def _outcome(row, credited):
    """(outcome, reason) for one declared observation from both sides of its paired run."""
    name, expected = f"{row['control']} ({row['action']})", json.dumps(row["expected"], ensure_ascii=False)
    role = row.get("original")
    sides = (("original", row["baseline"]), ("candidate", row["candidate"]))
    if row["fixture"]["origin"] in ("missing", "changed"):
        return "unobserved", (f"The fixture {row['fixture']['path']} is "
                              + ("not in the candidate" if row["fixture"]["origin"] == "missing"
                                 else "not the same file on the original and the candidate")
                              + ", so the two runs are not the same check.")
    for label, side in sides:
        if side["status"].startswith("skipped"):
            why = side["status"][len("skipped"):].strip(" '\"") or "no reason given"
            return "skipped", f"The UI check for {name} was skipped on the {label} ({why[:200]}), so nothing was displayed to compare."
    for label, side in sides:
        if side["status"] in ("ERROR", "not_reported"):
            return "setup_failure", (f"The UI check for {name} could not be set up on the {label}: it stopped with an "
                                     "import or setup error before any displayed result was compared.")
    before, after = row["baseline"], row["candidate"]
    if role == "absent" and before["reported"] == "missing_control" and after["reported"] == "displayed":
        # The expected absence: the original's test ran and looked for the control. Skips and errors were told apart above.
        shown = json.dumps(after["displayed"], ensure_ascii=False)
        if after["status"] != "ok" or after["displayed"] != row["expected"]:
            return "wrong_result", f"After {name} the candidate displayed {shown[:600]}, not the expected {expected[:600]}."
        return "introduced", (f"The original has no {row['control']} control: its check ran with {row['fixture']['path']} "
                              f"and reported it missing. After {name} the candidate displays the expected {expected[:600]}.")
    if role == "absent" and before["reported"] == "displayed":
        return "not_absent", (f"{row['control']} was declared new with this change, but the original already has it: after "
                              f"{name} it displayed {json.dumps(before['displayed'], ensure_ascii=False)[:600]}.")
    for label, side in sides:
        if side["reported"] == "missing_control":
            return "missing_control", f"The control {row['control']} was not found on the {label}, so {row['action']} could not be done."
    for label, side in sides:
        if side["reported"] == "unusable":
            return "unobserved", (f"The test for {name} reported a displayed result on the {label} that cannot be "
                                  f"recorded: it must be plain data with at most 500 items in a list, 4000 characters "
                                  f"in a text and {MAX_REPORT_LINE} characters in all. Report a smaller view of what is "
                                  "displayed, such as the count and the first rows.")
    for label, side in sides:
        if side["reported"] != "displayed":
            return "unobserved", f"The test for {name} ran on the {label} without reporting what the UI displayed."
    if role == "moved":
        return _moved(row, name, credited)
    shown = json.dumps(after["displayed"], ensure_ascii=False)
    if after["status"] != "ok" or after["displayed"] != row["expected"]:
        return "wrong_result", f"After {name} the candidate displayed {shown[:600]}, not the expected {expected[:600]}."
    if role == "same":
        if before["displayed"] == row["expected"] and before["status"] == "ok":
            return "kept", f"After {name} both versions display the expected {expected[:600]}: this behavior is unchanged."
        if before["displayed"] == row["expected"]:
            return "unobserved", f"After {name} the original displayed the expected result but its test failed for another reason."
        return "not_kept", (f"{name} was declared to stay the same, but after it the original displayed "
                            f"{json.dumps(before['displayed'], ensure_ascii=False)[:600]} and the candidate displays "
                            f"{expected[:600]}: this patch changes that behavior.")
    if before["displayed"] == row["expected"]:
        if before["status"] == "ok":
            return "unchanged", f"After {name} the original already displayed the expected result, so this check shows no change."
        return "unobserved", f"After {name} the original displayed the expected result but its test failed for another reason."
    if before["status"] != "FAIL" or not credited:
        return "unobserved", f"The original's failing run for {name} could not be attributed to this test's assertion."
    return "demonstrated", (f"After {name} with {row['fixture']['path']}, the original displayed "
                            f"{json.dumps(before['displayed'], ensure_ascii=False)[:600]} and the candidate displays "
                            f"the expected {expected[:600]}.")


def _moved(row, name, credited):
    """(outcome, reason) for a moved control: the same control, found and operated by one check on both versions."""
    control, expected, fixture_path = row["control"], row["expected"], row["fixture"]["path"]
    before, after = row["baseline"], row["candidate"]
    shown = {}
    for label, side in (("original", before), ("candidate", after)):
        value = side["displayed"]
        if not (isinstance(value, dict) and sorted(value) == sorted(MOVE_REPORT)):
            return "click_unproven", (
                f"The check of {name} did not report, on the {label}, where {control} is and what the page displayed "
                f"just before and just after it was operated ({', '.join(MOVE_REPORT)}), so it does not establish what "
                f"operating {control} does.")
        shown[label] = value

    def text(value):
        return json.dumps(value, ensure_ascii=False)[:400]

    if after["status"] != "ok" or {key: shown["candidate"][key] for key in MOVE_EXPECTED} != expected:
        return "wrong_result", (f"After {name} the candidate displayed {text(shown['candidate'])}, not the expected "
                                f"{text(expected)}.")
    if shown["original"]["location"] == expected["location"]:
        return "not_moved", (f"{control} was declared moved, but the original already shows it at "
                             f"{text(expected['location'])}: this check shows no move.")
    for label in ("original", "candidate"):
        if shown[label]["result"] == shown[label]["before_action"]:
            return "click_unproven", (
                f"On the {label}, the page displayed {text(shown[label]['result'])} both before and after {name}, so "
                f"this check does not show what operating {control} does: it may read something that operating it "
                "does not change.")
    if shown["original"]["result"] != expected["result"]:
        return "not_kept", (f"{control} moved, but after {name} the original displayed "
                            f"{text(shown['original']['result'])} and the candidate displays {text(expected['result'])}: "
                            "this patch changes what operating it does.")
    if not (before["status"] == "ok" or before["status"] == "FAIL" and credited):
        return "unobserved", (f"The original's run of {name} failed for another reason than this check's own "
                              "assertion, so its displayed result is not attributed to it.")
    return "moved", (f"{control} moved: the original shows it at {text(shown['original']['location'])} and the candidate "
                     f"at the expected {text(expected['location'])}. The same check, with {fixture_path}, operated it "
                     f"({row['action']}) on both versions, and both then display the same {text(expected['result'])}, "
                     f"which differs from what each displayed just before.")


def issue(row, *, fix=False):
    """The kind of problem an assessed row shows, which says what to correct, or None when it shows none."""
    outcome = row["outcome"]
    if outcome == "unobserved":
        return "fixture" if row["fixture"]["origin"] in ("missing", "changed") else "observation"
    if outcome == "introduced":
        return "not_a_fix" if fix else None
    return {"skipped": "skipped", "wrong_result": "wrong_result", "missing_control": "control", "setup_failure": "setup",
            "unchanged": "no_change", "not_kept": "changed_kept", "not_absent": "not_new", "not_moved": "not_moved",
            "click_unproven": "move_unproven"}.get(outcome)


def assess(repo, base, tree, declared, report):
    """One row for each declared observation, from the paired runs of the changed test modules."""
    rows = {}
    for comparison in report.get("comparisons", ()):
        # Read from each run's complete output when it ran. The output kept for display is only its last part.
        seen = [comparison[side]["ui_reports"] if "ui_reports" in comparison[side]
                else reported(comparison[side].get("output") or "") for side in ("baseline_with_tests", "candidate")]
        for label, case in comparison.get("cases", {}).items():
            row = declared.get(label)
            if not row or label in rows:
                continue
            found = dict(test=row["test"], module=row["module"], check=comparison["check"], control=row["control"],
                         action=row["action"], expected=row["expected"], **_role(row),
                         fixture=fixture(repo, base, tree, row["fixture"]),
                         baseline=_side(case["baseline"], seen[0].get(row["test"])),
                         candidate=_side(case["candidate"], seen[1].get(row["test"])))
            found["outcome"], found["reason"] = _outcome(found, label in report.get("fail_to_pass", ()))
            found["issue"] = issue(found)
            rows[label] = found
    for label, row in declared.items():
        if label not in rows:
            found = dict(test=row["test"], module=row["module"], check="", control=row["control"], action=row["action"],
                         expected=row["expected"], **_role(row), fixture=fixture(repo, base, tree, row["fixture"]),
                         baseline=_side("not_reported", None), candidate=_side("not_reported", None), outcome="unobserved")
            # A fixture that is not one file on both versions is the reason no pair was run, so it is the reason shown.
            found["reason"] = (_outcome(found, False)[1] if found["fixture"]["origin"] in ("missing", "changed") else
                               f"No selected check ran the UI check for {row['control']} ({row['action']}) on both versions.")
            found["issue"] = issue(found)
            rows[label] = found
    return rows


# Where a person checks what automation did not. HTML Preview runs no scripts: it shows layout, never a click.
LAYOUT_ONLY = "HTML Preview runs no scripts, so use it only to inspect layout."
CLICK_CHECK = "the project's UI check or a running disposable copy of the app"


def _steps(row):
    path, origin = row["fixture"]["path"], row["fixture"]["origin"]
    if origin in ("missing", "changed"):
        first = f"The fixture {path} is {origin}. Use one and the same fixture on both versions in {CLICK_CHECK}."
    else:
        owner = "the project's own" if origin == "project" else "approved with this candidate"
        first = f"With the fixture {path} ({owner}), use {CLICK_CHECK}. {LAYOUT_ONLY}"
    if row.get("original") == "moved" and isinstance(row["expected"], dict):
        return [first + " Do the same on the original.",
                f"Find {row['control']} on both (HTML Preview can show this layout): the candidate must show it at "
                + json.dumps(row["expected"].get("location"), ensure_ascii=False)[:300] + " and the original elsewhere.",
                f"On both, {row['action']} in {CLICK_CHECK} and confirm both then show "
                + json.dumps(row["expected"].get("result"), ensure_ascii=False)[:300] + "."]
    return [first,
            f"In {row['control']}: {row['action']}.",
            "Confirm it shows " + json.dumps(row["expected"], ensure_ascii=False)[:600] + "."]


def _move_steps(control):
    """What a person checks for a moved control that no declared check showed still works."""
    return [f"{control} was moved, and no declared check showed that operating it still does what it did.",
            f"Inspect where {control} sits on the original and on this candidate in HTML Preview with the same data. "
            + LAYOUT_ONLY,
            f"Operate {control} on both with {CLICK_CHECK}, with the same data, and confirm both display the same result.",
            "This does not make the candidate acceptable: " + CORRECTIONS["move_unproven"]]


def checklist(rows):
    """The short manual Preview checklist for the observations automation could not make."""
    return [step for row in rows.values() if row["outcome"] in HELD for step in _steps(row)]


MODEL_VIEW = 600


def _grouped(run):
    alike, rest = {}, {}
    for label, case in (run.get("cases") or {}).items():
        if set(case) == {"baseline", "candidate"}:
            alike.setdefault((case["baseline"], case["candidate"]), []).append(label)
        else:
            rest[label] = case
    if max(map(len, alike.values()), default=0) < 8:
        return run
    prefix = f"{run.get('module')}::"
    return dict(run, cases=rest, cases_with_one_outcome=[
        dict(baseline=before, candidate=after, count=len(names),
             tests=[name[len(prefix):] if name.startswith(prefix) else name for name in names])
        for (before, after), names in alike.items()])


def for_model(proof):
    """The proof as a model is given it: a displayed or expected value longer than a short view is cut to that view
    and its length. The complete values stay in the run record, where the engine compared them, and whether each
    displayed value equals the expected one is said beside it. Many cases with one and the same outcome are listed under it once."""
    if isinstance(proof, dict) and isinstance(proof.get("runs"), list):
        proof = dict(proof, runs=[_grouped(run) for run in proof["runs"]])
    seen = proof.get("ui_behavior") if isinstance(proof, dict) else None
    if not isinstance(seen, dict) or not isinstance(seen.get("observations"), dict):
        return proof

    def short(value):
        text = json.dumps(value)
        return value if len(text) <= MODEL_VIEW else f"{text[:MODEL_VIEW]} ... ({len(text)} characters in all)"

    rows = {}
    for label, row in seen["observations"].items():
        brief = dict(row, expected=short(row["expected"]))
        for name in ("baseline", "candidate"):
            side = dict(row[name])
            if "displayed" in side:
                side.update(displayed=short(side["displayed"]), equals_expected=side["displayed"] == row["expected"])
            brief[name] = side
        rows[label] = brief
    return dict(proof, ui_behavior=dict(seen, observations=rows))


def binding_matches(state, proof):
    """The observations were made for exactly this base and this candidate tree."""
    tree = state.get("candidate_tree")
    return bool(tree) and (proof.get("ui_behavior") or {}).get("binding") == dict(base=state.get("base"), tree=tree)


def pending_items(state):
    """Recheck each declared comparison, including records written before unpaired checks had a checklist."""
    proof = state.get("proof_of_fix") or {}
    if proof.get("page_change") and page_changes.settled(state):
        return []
    rows = (proof.get("ui_behavior") or {}).get("observations") or {}
    tree = state.get("candidate_tree")
    attempt = next((a for a in reversed(state.get("attempts", ())) if a.get("tree") == tree and a.get("checks")), {})
    skipped = set(attempt.get("ui_not_automated", ()))
    items = {}
    for label, row in rows.items():
        fixture = row["fixture"]
        paired = (binding_matches(state, proof) and row.get("check") and fixture.get("blob")
                  and fixture.get("origin") in ("approved", "project")
                  and label == row["module"] + "::" + row["test"]
                  and "displayed" in row["candidate"] and row["candidate"].get("reported") == "displayed"
                  and ("displayed" in row["baseline"] and row["baseline"].get("reported") == "displayed"
                       # A control declared new: the original's check ran and reported it missing.
                       or row.get("original") == "absent" and row["baseline"].get("reported") == "missing_control"))
        # Both sides may already show the right result. This satisfies the observation only,
        # and never supplies a failing original for a fix.
        if paired and label not in skipped:
            result, _ = _outcome(row, label in proof.get("fail_to_pass", ()))
            if result in ("demonstrated", "unchanged", "kept", "introduced", "moved"):
                continue
        items[label] = dict(test=label, steps=_steps(row))
    # What the request asked of a control, unless the project's probe verified it for exactly this candidate.
    request = (proof.get("ui_behavior") or {}).get("request")
    if request and (request.get("status") != "verified" or not binding_matches(state, proof)):
        for item in request.get("items") or [dict(test="request::" + str(request.get("subject", "control")),
                                                  steps=[request.get("reason") or "Check the requested control: "
                                                         f"its place in HTML Preview, its click with {CLICK_CHECK}."])]:
            items.setdefault(item["test"], item)
    # A move no declared check showed, in a record written before requests were resolved against the original page.
    move = (proof.get("ui_behavior") or {}).get("move") or {}
    if move.get("status") != "verified" and (move or proof.get("reason_code") == "ui_move_unproven"):
        for control in move.get("controls") or ["The moved control"]:
            items.setdefault("move::" + control, dict(test="move::" + control, steps=_move_steps(control)))

    # A missing row cannot discharge an approved declaration or an excused suite skip.
    for label in sorted(skipped.difference(rows)):
        items[label] = dict(test=label, steps=[f"Run {label} with {CLICK_CHECK}. Its displayed result is missing."])
    plan = (state.get("evidence_plan") or {}).get("ui_observations", ())
    for declared in plan:
        if not any(row["test"] == declared["test"] and row["fixture"]["path"] == declared["fixture"]
                   and row["control"] == declared["control"] and row["action"] == declared["action"]
                   and declared.get("module", row["module"]) == row["module"] for row in rows.values()):
            label = declared.get("module", "") + "::" + declared["test"]
            step = (f"Operate {declared['control']} ({declared['action']}) with {declared['fixture']} in {CLICK_CHECK}. "
                    "Its displayed result is missing.")
            items[label] = dict(test=label, steps=[step])
    listed = state.get("manual_preview") or {}
    if listed.get("status") == "needed":
        for item in listed.get("items", ()):
            items.setdefault(item["test"], item)
    if not items and (listed.get("status") == "needed" or proof.get("status") == MANUAL):
        return [dict(test="UI check", steps=listed.get("checklist") or [f"Check the required UI behavior with {CLICK_CHECK}."])]
    return list(items.values())


def apply(proof, rows, binding=None, *, decides=True, preserving=False, fix=False, keep=False):
    """Record the declared observations in the proof and let them decide it. Without any, the proof is left as it was.

    binding: the base and candidate tree the observations were made for, checked again before acceptance.
    decides: False where other evidence (requested examples, a registered example) already decided the status.
    There a declared observation can still take the proof away, and a skipped one still leaves its checklist, but
    it never replaces that evidence's own status.
    preserving: the request asked for unchanged behavior. A page that displays the same on both versions is then
    what was asked for, and one that changed stays the warning the paired runs already gave: neither is renamed.
    fix: the request reports a defect. A control the original does not have cannot show that it was fixed.
    A kept observation ("original": "same") confirms what stays the same and never shows a change by itself.
    A control the request moves or replaces is not decided here: what was declared cannot stand in for the requested
    control, its place or its result. ui_requests resolves them from the request and the original page and checks them
    with the project's own probe (see ui_requests.apply, which runs after this).
    keep: the request (other than a behavior-preserving refactor) says existing behavior stays the same. A
    check that shows only what changed is then not enough: some declared check must show a result kept on both
    versions, and every existing control whose display changed needs one of its own. A check of it that cannot run
    here is listed for a manual Preview check, as any skipped check is.
    """
    if not rows:
        return
    fine = ({"kept", "moved", "demonstrated"} | set(HELD) | ({"unchanged"} if preserving else set())
            | (set() if fix else {"introduced"}))
    outcomes = {row["outcome"] for row in rows.values()}
    failing = outcomes - fine
    worst = max(failing or outcomes, key=SEVERITY.index)
    for row in rows.values():
        row["issue"] = issue(row, fix=fix)
    decisive = [row["reason"] for row in rows.values() if row["outcome"] == worst]
    kept = [row["reason"] for row in rows.values() if row["outcome"] in ("kept", "moved") and row["outcome"] != worst]
    proof["ui_behavior"] = dict(version=1, observations=rows, binding=binding)
    listed = [dict(test=label, steps=_steps(row)) for label, row in rows.items() if row["outcome"] in HELD]
    if listed:
        # Listed whatever else was observed: a request that its proof does not hold back can still finish, and the
        # operator was told before approving that a check that cannot run here is listed.
        proof["ui_behavior"]["manual_preview"] = dict(status="needed", checklist=checklist(rows), items=listed)
    if failing:
        kind = next(row["issue"] for row in rows.values() if row["outcome"] == worst)
        proof["ui_behavior"]["blocker"] = dict(issue=kind, correct=CORRECTIONS.get(kind, ""))
        code = "ui_introduced" if worst == "introduced" else "ui_" + worst
        proof.update(status="not_demonstrated", reason_code=code, request_coverage="unverified",
                     reason=(" ".join(decisive)[:1300] + (" To correct: " + CORRECTIONS[kind] if kind in CORRECTIONS else ""))[:1500])
        return
    if keep and not preserving:
        kept_controls = {row["control"].casefold() for row in rows.values()
                         if row["outcome"] in ("kept", "moved", "skipped", "click_unproven")
                         and row.get("original") in ("same", "moved")}
        moved = sorted({row["control"] for row in rows.values() if row["outcome"] == "demonstrated"})
        unkept = [control for control in moved if control.casefold() not in kept_controls]
        if not kept_controls or unkept:
            kind = "keep_unproven" if not kept_controls else "keep_same_control"
            proof["ui_behavior"]["blocker"] = dict(issue=kind, correct=CORRECTIONS[kind])
            said = ("No declared check shows a result that stays the same on both versions." if not kept_controls else
                    "No declared check shows that " + ", ".join(unkept) + " still does what it did: its display changed, "
                    "and no check of that same control declares \"original\": \"same\".")
            proof.update(status="not_demonstrated", reason_code="ui_" + kind, request_coverage="unverified",
                         reason=(said + " To correct: " + CORRECTIONS[kind])[:1500])
            return
    if not decides or preserving or (worst in HELD and proof.get("incomplete")):
        # The other evidence, or the unusable paired runs it reported, stays what the proof says.
        return
    if worst in ("demonstrated", "introduced", "moved"):
        shown = " ".join(decisive)[:1100] + (" " + " ".join(kept)[:300] if kept else "")
        code = {"demonstrated": "ui_displayed_result_changed", "introduced": "ui_control_introduced",
                "moved": "ui_control_moved"}[worst]
        proof.update(status=DEMONSTRATED, request_coverage="declared_ui_observations", reason_code=code,
                     reason=shown + " The same check ran on both, with the same fixture.")
    elif worst == "kept":
        proof["ui_behavior"]["blocker"] = dict(issue="nothing_changed", correct=CORRECTIONS["nothing_changed"])
        proof.update(status="not_demonstrated", reason_code="ui_nothing_changed", request_coverage="unverified",
                     reason=("Every declared UI check displayed the same result on both versions, so none shows what "
                             "this change alters. To correct: " + CORRECTIONS["nothing_changed"]))
    elif worst == "click_unproven":
        proof.update(status=MANUAL, reason_code="ui_move_unproven", request_coverage="unverified",
                     reason=(" ".join(decisive)[:1100] + " The candidate and its patch are kept, but Accept is held "
                             "back until a check shows it. To correct: " + CORRECTIONS["move_unproven"])[:1500])
    else:
        proof.update(status=MANUAL, reason_code="ui_check_not_automated", request_coverage="unverified",
                     reason=" ".join(decisive)[:1500] + " A manual Preview check is listed instead. It is not automated proof.")
