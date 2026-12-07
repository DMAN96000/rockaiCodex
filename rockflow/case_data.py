"""Bounded, append-only string examples consumed by a project's approved test harness."""
import json
import re

from .core import Stop
from .verification import errors_attributed, test_outcomes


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


def observed_cases(check, rows, output):
    outcomes = test_outcomes(output)
    return {row["id"]: outcomes.get(check.case_test_class + ".test_" + row["id"], {}).get("status", "unobserved")
            for row in rows}


def record_case_comparison(proof, check, additions, before, after):
    """Attribute only observed unittest methods, never an aggregate exit code, to a new case."""
    left, right = (test_outcomes(row["output"]) for row in (before, after))
    cases = {}
    proof["comparisons"].append(dict(check=check.name, module=check.regression_cases,
                                     baseline_with_tests=before, candidate=after, cases=cases))
    for example in additions:
        name = check.case_test_class + ".test_" + example["id"]
        was = left.get(name, {}).get("status", "unobserved")
        now = right.get(name, {}).get("status", "unobserved")
        label = check.regression_cases + "::" + name
        cases[label] = {"baseline": was, "candidate": now}
        if (before["tree"] != after["tree"] and before["verification_evidence"] == after["verification_evidence"] == "unittest"
                and before["runner_invoked"] and after["runner_invoked"] and after["code"] == 0 and not after["error"] and now == "ok" and before["code"] == 1
                and not before["error"] and was == "FAIL" and errors_attributed(before["output"], left)):
            proof["fail_to_pass"].append(label)
            proof.update(status="demonstrated", reason_code="fail_before_pass_after",
                         reason="The same literal example failed on the original source and passed on the candidate.")
        elif was == now == "ok":
            proof["pass_on_both"].append(label)
        elif now != "ok" or was in ("unobserved", "ambiguous", "ERROR") or was.startswith("skipped"):
            proof.setdefault("incomplete", []).append(f"{label}: original {was}, candidate {now}")
    if not proof["fail_to_pass"] and proof.get("reason_code") == "no_changed_tests":
        proof.update(reason_code="insufficient_behavioral_evidence",
                     reason="The configured check did not show an assertion failure followed by a pass for a new example.")
