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

or {"status": "missing_control"} when the control it would operate is not on the page. The engine runs the same
narrowed command on the original with the candidate's test module and on the candidate, checks that the fixture is
one and the same file on both, and compares what was displayed with the declared expectation.

Source text is never evidence here, and nothing here runs or imports project code. A check that could not run
(a skip) is not a pass: it leaves a short manual Preview checklist under its own status, and that status is never
worded as automated proof.
"""
import ast
import json
from pathlib import PurePosixPath

from .core import Stop
from .verification import _discovery, bounded_parse, module_command

MARKER = "ROCKFLOW_UI_OBSERVATION"
DECLARATION = "ROCKFLOW_UI_OBSERVATIONS"
DEMONSTRATED = "ui_behavior_demonstrated"
MANUAL = "manual_preview"
FIELDS = ("fixture", "control", "action", "expected")
# From the outcome that decides least to the one that decides most when a candidate declares several observations.
SEVERITY = ("demonstrated", "skipped", "unchanged", "unobserved", "wrong_result", "missing_control", "setup_failure")
MAX_OBSERVATIONS = 12


def _plain(value, depth=0):
    """JSON data only: what a displayed result and its expectation are compared as."""
    if value is None or isinstance(value, (str, bool, int, float)):
        return True
    if depth > 6:
        return False
    if isinstance(value, list):
        return all(_plain(item, depth + 1) for item in value)
    return isinstance(value, dict) and all(isinstance(key, str) and _plain(item, depth + 1) for key, item in value.items())


def _declared(path, source):
    """The module's declaration literal, validated. {} when the module declares none."""
    try:
        module = bounded_parse(source.decode("utf-8"))
        nodes = [node.value for node in module.body if isinstance(node, ast.Assign) and len(node.targets) == 1
                 and isinstance(node.targets[0], ast.Name) and node.targets[0].id == DECLARATION]
        if not nodes:
            return {}
        if len(nodes) != 1:
            raise ValueError("it is assigned more than once")
        rows = ast.literal_eval(nodes[0])
    except (SyntaxError, ValueError, RecursionError, UnicodeError, MemoryError) as exc:
        raise Stop(f"{path}: {DECLARATION} cannot be read as a literal ({str(exc)[:200]}).", category="verification") from exc
    if not isinstance(rows, dict) or not rows or len(rows) > MAX_OBSERVATIONS:
        raise Stop(f"{path}: {DECLARATION} must map 1 to {MAX_OBSERVATIONS} test names to their observations.",
                   category="verification")
    for name, row in rows.items():
        fixture = row.get("fixture") if isinstance(row, dict) else None
        usable = (isinstance(name, str) and isinstance(row, dict) and set(row) == set(FIELDS)
                  and all(isinstance(row[field], str) and 0 < len(row[field]) <= 300 for field in FIELDS[:3])
                  and not PurePosixPath(fixture).is_absolute() and ".." not in PurePosixPath(fixture).parts
                  and "\\" not in fixture and not fixture.endswith(".py")
                  and _plain(row["expected"]) and len(json.dumps(row["expected"])) <= 4000)
        if not usable:
            raise Stop(f"{path}: the UI observation for {str(name)[:120]} needs exactly {', '.join(FIELDS)}: a fixture "
                       "data file path inside the project, the control, the action, and the expected displayed "
                       "result as plain data.", category="verification")
    return rows


def declarations(repo, tree, cases):
    """{label: declaration} for the changed test cases their module declares as UI observations."""
    found = {}
    for path in sorted({path for path, _, _ in cases.values()}):
        source = repo.git("cat-file", "blob", tree + ":" + path, max_stdout=300001)
        if DECLARATION.encode() not in source:
            continue
        rows = _declared(path, source)
        for label, (case_path, cls, method) in cases.items():
            if case_path == path and f"{cls}.{method}" in rows:
                found[label] = dict(rows[f"{cls}.{method}"], test=f"{cls}.{method}", module=path)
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


def reported(output):
    """{test: record} from a check's output. A test reported twice, or an unusable line, observes nothing."""
    rows = {}
    for line in output.splitlines():
        if not line.startswith(MARKER + " "):
            continue
        try:
            row = json.loads(line[len(MARKER) + 1:])
        except ValueError:
            continue
        if (not isinstance(row, dict) or not isinstance(row.get("test"), str)
                or row.get("status") not in ("displayed", "missing_control") or not _plain(row.get("displayed"))):
            continue
        rows[row["test"]] = {"status": "ambiguous"} if row["test"] in rows else row
    return rows


def _blob(repo, tree, path):
    listing = repo.git("ls-tree", tree, "--", path).decode("utf-8", "replace").split("\t")[0].split()
    return listing[2] if len(listing) == 3 and listing[1] == "blob" else ""


def fixture(repo, base, tree, path):
    """Whose fixture this is, and whether the original and the candidate were fed the same file."""
    before, after = _blob(repo, base, path), _blob(repo, tree, path)
    origin = ("missing" if not after else "approved" if not before else "project" if before == after else "changed")
    return dict(path=path, blob=after, origin=origin)


def approved_fixtures(repo, base, tree, declared):
    """Declared fixtures that are new with this candidate: data the operator approved with its diff.

    The original is run with them too, so both versions are fed the same file.
    """
    return sorted({row["fixture"] for row in declared.values()
                   if fixture(repo, base, tree, row["fixture"])["origin"] == "approved"})


def _side(status, record):
    record = record or {}
    side = dict(status=status, reported=record.get("status", ""))
    if record.get("status") == "displayed":
        side["displayed"] = record.get("displayed")
    return side


def _outcome(row, credited):
    """(outcome, reason) for one declared observation from both sides of its paired run."""
    name, expected = f"{row['control']} ({row['action']})", json.dumps(row["expected"], ensure_ascii=False)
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
    for label, side in sides:
        if side["reported"] == "missing_control":
            return "missing_control", f"The control {row['control']} was not found on the {label}, so {row['action']} could not be done."
    for label, side in sides:
        if side["reported"] != "displayed":
            return "unobserved", f"The test for {name} ran on the {label} without reporting what the UI displayed."
    before, after = row["baseline"], row["candidate"]
    shown = json.dumps(after["displayed"], ensure_ascii=False)
    if after["status"] != "ok" or after["displayed"] != row["expected"]:
        return "wrong_result", f"After {name} the candidate displayed {shown[:600]}, not the expected {expected[:600]}."
    if before["displayed"] == row["expected"]:
        if before["status"] == "ok":
            return "unchanged", f"After {name} the original already displayed the expected result, so this check shows no change."
        return "unobserved", f"After {name} the original displayed the expected result but its test failed for another reason."
    if before["status"] != "FAIL" or not credited:
        return "unobserved", f"The original's failing run for {name} could not be attributed to this test's assertion."
    return "demonstrated", (f"After {name} with {row['fixture']['path']}, the original displayed "
                            f"{json.dumps(before['displayed'], ensure_ascii=False)[:600]} and the candidate displays "
                            f"the expected {expected[:600]}.")


def assess(repo, base, tree, declared, report):
    """One row for each declared observation, from the paired runs of the changed test modules."""
    rows = {}
    for comparison in report.get("comparisons", ()):
        seen = [reported(comparison[side].get("output") or "") for side in ("baseline_with_tests", "candidate")]
        for label, case in comparison.get("cases", {}).items():
            row = declared.get(label)
            if not row or label in rows:
                continue
            found = dict(test=row["test"], module=row["module"], check=comparison["check"], control=row["control"],
                         action=row["action"], expected=row["expected"],
                         fixture=fixture(repo, base, tree, row["fixture"]),
                         baseline=_side(case["baseline"], seen[0].get(row["test"])),
                         candidate=_side(case["candidate"], seen[1].get(row["test"])))
            found["outcome"], found["reason"] = _outcome(found, label in report.get("fail_to_pass", ()))
            rows[label] = found
    for label, row in declared.items():
        if label not in rows:
            found = dict(test=row["test"], module=row["module"], check="", control=row["control"], action=row["action"],
                         expected=row["expected"], fixture=fixture(repo, base, tree, row["fixture"]),
                         baseline=_side("not_reported", None), candidate=_side("not_reported", None), outcome="unobserved")
            # A fixture that is not one file on both versions is the reason no pair was run, so it is the reason shown.
            found["reason"] = (_outcome(found, False)[1] if found["fixture"]["origin"] in ("missing", "changed") else
                               f"No selected check ran the UI check for {row['control']} ({row['action']}) on both versions.")
            rows[label] = found
    return rows


def checklist(rows):
    """The short manual Preview checklist for the observations automation could not make."""
    steps = []
    for row in rows.values():
        if row["outcome"] != "skipped":
            continue
        owner = "the project's own" if row["fixture"]["origin"] == "project" else "approved with this candidate"
        steps += [f"Open the app in Preview with the fixture {row['fixture']['path']} ({owner}).",
                  f"In {row['control']}: {row['action']}.",
                  "Confirm it shows " + json.dumps(row["expected"], ensure_ascii=False)[:600] + "."]
    return steps


def binding_matches(state, proof):
    """The observations were made for exactly this base and this candidate tree."""
    tree = state.get("candidate_tree")
    return bool(tree) and (proof.get("ui_behavior") or {}).get("binding") == dict(base=state.get("base"), tree=tree)


def apply(proof, rows, binding=None):
    """Let the declared observations decide the proof. Without any, the proof is left as it was.

    binding: the base and candidate tree the observations were made for, checked again before acceptance.
    """
    if not rows:
        return
    worst = max((row["outcome"] for row in rows.values()), key=SEVERITY.index)
    decisive = [row["reason"] for row in rows.values() if row["outcome"] == worst]
    proof["ui_behavior"] = dict(version=1, observations=rows, binding=binding)
    if worst == "demonstrated":
        proof.update(status=DEMONSTRATED, reason_code="ui_displayed_result_changed",
                     request_coverage="declared_ui_observations", reason=" ".join(decisive)[:1500]
                     + " The same check ran on both, with the same fixture.")
    elif worst == "skipped":
        proof["ui_behavior"]["manual_preview"] = dict(status="needed", checklist=checklist(rows))
        proof.update(status=MANUAL, reason_code="ui_check_not_automated", request_coverage="unverified",
                     reason=" ".join(decisive)[:1500] + " A manual Preview check is listed instead. It is not automated proof.")
    else:
        proof.update(status="not_demonstrated", reason_code="ui_" + worst, request_coverage="unverified",
                     reason=" ".join(decisive)[:1500])
