"""Bounded, append-only string examples consumed by a project's approved test harness."""
import json
import re

from .core import Stop, matches, pytest_command, scoped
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


def record_case_comparison(proof, check, additions, before, after):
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


def regression_preflight(settings, repo, revision):
    mandatory = [c for c in settings.checks if c.always]
    if not mandatory:
        return "Regression setup: configure a mandatory project check to verify changes."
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
        return "Regression setup: suite identities are checked. Configure a shared literal case file for unattended examples; other edits need execution review."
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
