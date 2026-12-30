"""Bounded, append-only string examples consumed by a project's approved test harness."""
import json
import re

from .behavior_examples import OWN_TEST_RULE
from .core import Stop, matches, pytest_command, scoped
from .evolution import describe
from .setup_examples import scope_text
from .verification import discovery_root, measures_inventory


def _unique_fields(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Repeated case field")
    return result


def literal_cases(repo, revision, path):
    raw = repo.git("cat-file", "blob", revision + ":" + path, max_stdout=65537)
    try:
        rows = json.loads(raw, object_pairs_hook=_unique_fields) if len(raw) <= 65536 else None
    except (ValueError, UnicodeError, RecursionError):
        rows = None
    if not isinstance(rows, list) or len(rows) > 128:
        raise Stop("Regression examples must be a JSON list within 128 cases and 64 KiB.")
    ids = set()
    for row in rows:
        if (not isinstance(row, dict) or set(row) != {"id", "input", "expected"}
                or not all(isinstance(value, str) and len(value) <= 256 for value in row.values())
                or not re.fullmatch("[a-z][a-z0-9_]{0,39}", row["id"]) or row["id"] in ids):
            raise Stop("Each example needs a unique lowercase id, literal input string and expected string.")
        ids.add(row["id"])
    return rows


def added_literal_cases(repo, base, tree, path):
    old = literal_cases(repo, base, path)
    current = literal_cases(repo, tree, path)
    if current[:len(old)] != old or len(current) <= len(old):
        raise Stop("Keep all existing regression examples and append the missing case.")
    return current[len(old):]


def observed_cases(check, rows, outcomes):
    return {row["id"]: outcomes.get(check.case_test_class + ".test_" + row["id"], {}).get("status", "unobserved")
            for row in rows}


def example_result(scopes):
    return dict(status="example_demonstrated", request_coverage="unverified", reason_code="example_fail_before_pass_after",
                reason="The registered example failed before and passed after. " +
                       " ".join(scope_text(value) for value in scopes.values()))


def displayed_proof(proof):
    """Narrow a historical literal comparison when its original per-example outcomes are still available."""
    if proof and proof.get("status") == "confirmed_example":
        return dict(proof, status="observed_pair", request_coverage="unverified",
                    reason="Only the named test outcomes were observed.")
    if not proof or proof.get("status") != "demonstrated":
        return proof
    paired = set(proof.get("fail_to_pass", ()))
    literal = {row["module"]: None for row in proof.get("runs", ()) if isinstance(row.get("module"), str)
               and row["module"].endswith(".json") and any(
                   name in paired and name.startswith(row["module"] + "::") and result == {"baseline": "FAIL", "candidate": "ok"}
                   for name, result in row.get("cases", {}).items())}
    return dict(proof, **example_result(literal)) if literal else dict(
        proof, status="observed_pair", request_coverage="unverified",
        reason="The original record established a change in test outcome. Standalone input and output were not recorded.")


def record_case_comparison(proof, check, additions, before, after, *, scope=None):
    """Attribute only observed unittest methods, never an aggregate exit code, to a new case."""
    left, right = (row.get("unittest_outcomes", {}) for row in (before, after))
    cases = {}
    proof["comparisons"].append(dict(check=check.name, module=check.regression_cases,
                                     baseline_with_tests=before, candidate=after, cases=cases))
    for side, run in (("original with examples", before), ("candidate", after)):
        if not run.get("inventory_complete") or not run.get("runner_invoked"):
            diagnostic = run.get("error") or run.get("inventory_diagnostic") or "Incomplete unittest inventory."
            proof.setdefault("incomplete", []).append(f"{check.name} {side}: {diagnostic}")
            if not proof["fail_to_pass"]:
                proof.update(status="not_demonstrated", reason_code="incomplete_evidence", reason=diagnostic)
            return
    for example in additions:
        name = check.case_test_class + ".test_" + example["id"]
        was = left.get(name, {}).get("status", "unobserved")
        now = right.get(name, {}).get("status", "unobserved")
        label = check.regression_cases + "::" + name
        cases[label] = {"baseline": was, "candidate": now}
        if (before["tree"] != after["tree"] and before["verification_evidence"] == after["verification_evidence"] == "unittest"
                and before.get("inventory_complete") and after.get("inventory_complete")
                and before["runner_invoked"] and after["runner_invoked"] and after["code"] == 0 and not after["error"] and now == "ok" and before["code"] == 1
                and not before["error"] and was == "FAIL" and before.get("errors_attributed")):
            proof["fail_to_pass"].append(label)
            if scope:
                proof.setdefault("registered_comparisons", []).append(dict(
                    check=check.name, case=label, input=example["input"], expected=example["expected"],
                    original_tree=before["tree"], candidate_tree=after["tree"]))
            proof.update(status="demonstrated", reason_code="fail_before_pass_after",
                         reason="The same literal example failed on the original source and passed on the candidate.")
        elif was == now == "ok":
            proof["pass_on_both"].append(label)
        elif now != "ok" or was in ("unobserved", "ambiguous", "ERROR") or was.startswith("skipped"):
            proof.setdefault("incomplete", []).append(f"{label}: original {was}, candidate {now}")
    if not proof["fail_to_pass"] and proof.get("reason_code") == "no_changed_tests":
        proof.update(reason_code="insufficient_behavioral_evidence",
                     reason="The configured check did not show an assertion failure followed by a pass for the example.")


def automatic_tree(repo, base, tree, check):
    """Only the pinned project tree and this harness's explicitly declared literal inputs."""
    if base == tree:
        return True
    paths = repo.names("diff", "--ignore-submodules=none", "--no-renames", "--name-only", "-z", base, tree)
    if not paths:
        return True
    choices = dict(check.literal_choices)
    if not measures_inventory(check) or not check.regression_cases or not set(paths) <= set(choices) | {check.regression_cases}:
        return False
    old, new = repo.entries(base), repo.entries(tree)
    for path in paths:
        if old.get(path) != "100644" or new.get(path) != "100644":
            return False
        if path == check.regression_cases:
            added_literal_cases(repo, base, tree, path)
        else:
            # Compare exact bytes to alternatives from trusted configuration. No interpreter,
            # path lookup or command is selected by the candidate's JSON string.
            allowed = {json.dumps(v).encode("ascii") for v in choices[path]}
            for revision in (base, tree):
                raw = repo.git("cat-file", "blob", revision + ":" + path, max_stdout=256)
                if raw not in allowed and not (raw.endswith(b"\n") and raw[:-1] in allowed):
                    return False
    return True


def editable_literal(settings, files, path):
    return (files.get(path) == "100644" and scoped(path, settings.write) and scoped(path, settings.read)
            and path not in settings.local_read and not any(matches(path, c.protected_paths) for c in settings.checks)
            and not (path.startswith("tests/") and any(c.protect_baseline_tests for c in settings.checks)))


def evidence_setup(settings, files, checks=None, targets=None):
    """Where a before-and-after example can be recorded for this project, or what is missing, in plain words.

    files are the tracked entries of the revision a change starts from. checks defaults to every configured
    check; targets, when a selected option bounds the candidate, are the only files it may edit. Nothing runs.
    Returns {"ready", "files", "registered", "code", "missing"}: code and missing say why no file is usable.
    """
    mandatory = [c for c in (settings.checks if checks is None else checks) if c.always]
    registered = sorted({c.regression_cases for c in mandatory if c.regression_cases and measures_inventory(c)})
    editable = [path for path in registered if editable_literal(settings, files, path)]
    usable = [path for path in editable if targets is None or path in targets]
    if any(c.kind == "behavioral" and pytest_command(c.argv) for c in mandatory):
        usable = []
        code, missing = "unsupported_runner", "the project runs pytest as a mandatory check, which has no supported coverage comparison"
    elif usable:
        code, missing = "", ""
    elif editable:
        code, missing = "outside_selection", (
            f"the option you selected does not list the registered example file {editable[0]} among its files, and "
            "RockFlow never edits beyond a selected option's files. Ask for the change directly in a new chat, or "
            "refresh the answer so its option includes that file")
    elif registered:
        code, missing = "not_editable", (
            f"the registered example file {registered[0]} cannot be edited by RockFlow. It must be tracked, inside "
            "the project's read and write scope and outside the protected test paths. "
            "Open Repair regression setup to inspect the registered input")
    elif not any(measures_inventory(c) for c in mandatory):
        code, missing = "unsupported_runner", (
            "no mandatory check uses unittest discovery, so individual test results cannot be compared between "
            "the original and the candidate")
    else:
        code, missing = "no_example_file", (
            "the project has no registered example file. Use Set up regression testing to propose and verify an "
            "example for this project")
    return dict(ready=bool(usable), files=usable, registered=registered, code=code, missing=missing)


def evidence_statement(plan):
    """The sentences an operator reads before approving a candidate's checks: what the run can show, or cannot."""
    if not isinstance(plan, dict):  # A record made before evidence was described.
        return ["RockFlow did not record what these checks can show for this candidate."]
    lines = [scope_text(scope) for scope in plan.get("assertion_scopes", {}).values()]
    for row in plan.get("examples", []):
        lines.append(f"RockFlow recorded the example {row['id']} in {row['file']}: input {json.dumps(row['input'])} "
                     f"should give {json.dumps(row['expected'])}.")
    tests = plan.get("tests", [])
    edit = plan.get("protected_expectation")
    if edit:
        # Said first and on its own: this is the decision the approval is for.
        lines.append(f'The candidate changes one protected expectation, {edit["test"]} in {edit["path"]} line {edit["line"]}: '
                     f'{json.dumps(edit["old"])} becomes {json.dumps(edit["new"])}. The original suite must pass on the '
                     "original revision, and the revised assertion must fail there for that value and pass on this candidate.")
        tests = [name for name in tests if name != edit["label"]]
    evolved = (plan.get("test_evolution") or {}).get("tests") or []
    if plan.get("test_retirement"):
        lines.append(plan["test_retirement"] + " RockFlow runs the original and the remaining tests on both versions: the "
                     "removed ones must fail on this candidate for exactly that reason, and every other test must pass.")
        tests = []
    elif evolved:
        lines.append("The candidate changes existing project tests: " + ". ".join(describe(row) for row in evolved[:8])
                     + (". And more" if len(evolved) > 8 else "") + ". RockFlow runs the original and the revised tests "
                     "on the original code and on this candidate, with each revised assertion also on its own. Approval "
                     "covers those runs. The independent review assesses every changed test.")
        named = {row["test"] for row in evolved}
        tests = [name for name in tests if name not in named]
    if tests:
        lines.append("The candidate adds or changes " + ("this test" if len(tests) == 1 else "these tests") + ": "
                     + ", ".join(name.split("::")[-1] for name in tests[:8]) + ("." if len(tests) <= 8 else ", and more."))
    for row in plan.get("ui_observations", [])[:4]:
        role = {"same": " It is declared as a behavior this change keeps: both versions must display the same expected "
                        "result, and a different result on the original stops the candidate.",
                "absent": " It is declared as a control new with this change: the original's check must run and report "
                          "the control missing, and the candidate must display the expected result.",
                "moved": " It is declared as a control this change moves: the same check finds it on both versions, the "
                         "candidate must show it at the expected location and the original elsewhere, and operating it "
                         "must display the same result on both, different from what each displayed before."
                }.get(row.get("original"), "")
        lines.append(f"{row['test']} is declared as a UI check: with the fixture {row['fixture']}, {row['control']} "
                     f"({row['action']}) is run the same way on the original and on the candidate, and what each "
                     "displays is compared." + role + " If it cannot run here it is listed for a manual Preview check, "
                     "never counted as proof.")
    if plan.get("ui_request"):
        lines.append(plan["ui_request"])
    if plan.get("moves") and plan.get("ui_observations") and not any(
            row.get("original") == "moved" for row in plan["ui_observations"]):
        # Said before approval: the run can still finish, but this is what Accept will wait for.
        lines.append("This request moves something, and no declared check is a check of a moved control "
                     '("original": "moved"). Where a control sits does not show that operating it still does what it '
                     "did, so a candidate from these checks is kept with its patch but cannot be accepted.")
    failing = plan.get("existing_failures", [])
    if failing or plan.get("retained_failure"):
        lines.append("The original project already fails " + (", ".join(failing[:8]) if failing else "a recorded example")
                     + ", which the candidate is expected to pass.")
    if plan.get("ui_probe_compares"):
        lines.append("With approval, RockFlow runs the project's UI probe on the original and on this exact candidate, "
                     "and the configured checks on this candidate.")
        return lines
    if plan.get("status") == "assembled":
        lines.append("With approval, RockFlow runs the configured checks on the original with this evidence and on "
                     "this exact candidate, and reports whether the same case failed before and passes after.")
        if plan.get("characterization"):
            lines.append("You asked for characterization tests only. They qualify only when the candidate adds new test "
                         "modules and changes nothing else, and every added test passes on the original and on this "
                         "candidate. They then record what the code does now; nothing is claimed fixed.")
        if plan.get("requested_calls"):
            if plan.get("observation_gap"):
                lines.append(plan["observation_gap"])
            else:
                lines.append("The project interpreter will run paired unittest discovery with RockFlow's call observer to measure these calls and equality operands:")
            for row in plan["requested_calls"]:
                lines.append(f'{row["operation"]}({json.dumps(row["input"])}) should return {json.dumps(row["expected"])}.')
        elif plan.get("required") and not plan.get("assertion_scopes") and not plan.get("examples") and not plan.get("ui_request"):
            # A request that names a control already said above what shows it: never unittest examples.
            lines.append(OWN_TEST_RULE + " To measure a standalone string example instead, name the "
                         "function, quoted input and expected return. For fixture-dependent behavior, Set up regression testing is offered "
                         "here if this run cannot show the change. Numbers and other values need an example check the project owner registered, and a "
                         "named test that asserts the value directly.")
        return lines
    if plan.get("status") == "page":  # What decides it is said above.
        return lines
    setup = plan.get("setup") or {}
    lines.append("No before-and-after case covers this change. With approval, RockFlow runs the project's configured "
                 "checks on this exact candidate and reports their results, but it cannot show the same case failing "
                 "before and passing after.")
    if plan.get("ui_request"):
        pass  # What the requested control needs is said above; regression examples cannot show it.
    elif not setup.get("ready") and setup.get("missing"):
        lines.append("What is missing: " + setup["missing"] + ".")
    elif setup.get("asked"):
        lines.append("RockFlow asked the model for an example in " + ", ".join(setup.get("files", []))
                     + " and none was supplied.")
    elif plan.get("intent") == "refactor":
        lines.append("A behavior-preserving change is not expected to fail before.")
    return lines


def regression_preflight(settings, repo, revision):
    mandatory = [c for c in settings.checks if c.always]
    if not mandatory:
        return "Regression setup: no mandatory project check is registered. Set up regression testing is offered on a task that needs one."
    for check in mandatory:
        if check.kind == "behavioral" and pytest_command(check.argv):
            return f"Regression setup: {check.name} uses pytest. Mandatory pytest coverage comparison is unsupported."
    if not all(measures_inventory(c) for c in mandatory):
        return "Regression setup: use mandatory unittest discovery for stable coverage identities. Other checks report only their own results."
    files = repo.entries(revision)
    for check in mandatory:
        root = discovery_root(check.argv, start=True)
        if str(root) != "." and not any(p.startswith(str(root) + "/") for p in files):
            return f"Regression setup: {check.name} needs a tracked discovery directory at {root}."
    case_files = {c.regression_cases for c in mandatory}
    if len(case_files) != 1 or not all(case_files):
        return "Regression setup: suite identities are checked. No named example is registered. Ordinary changes do not need one; Set up regression testing is offered on a task that does."
    path = next(iter(case_files))
    if not editable_literal(settings, files, path):
        return "Regression setup: register a tracked, readable and writable case file outside protected test assets."
    literal_cases(repo, revision, path)
    available = set.intersection(*(set(dict(c.literal_choices)) for c in mandatory))
    for setting in sorted(available):
        allowed = set.intersection(*(set(dict(c.literal_choices)[setting]) for c in mandatory))
        raw = repo.git("cat-file", "blob", revision + ":" + setting, max_stdout=256) if setting in files else b""
        if not editable_literal(settings, files, setting) or not any(raw in (
                json.dumps(v).encode(), (json.dumps(v) + "\n").encode()) for v in allowed):
            return f"Regression setup: pin an allowed project setting in {setting}."
    return (f"Automatic regression examples: {path}. " +
            ("Approved setting changes: " + ", ".join(sorted(available)) + ". " if available else "") +
            "Other edits need execution review. Collection is verified during the run.")
