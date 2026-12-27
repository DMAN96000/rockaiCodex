"""Unregistered unittest outcomes report test transitions, without standalone call observations."""

import ast

from .core import Stop, object_keys, text

# A project's own new test that the independent review confirmed (see own_tests and confirm).
CONFIRMED = "request_test_confirmed"
REVIEW_OWN_TESTS = (
    "request_tests.tests lists each new test that failed at its own assertion on the original and passed on this candidate. "
    "Return request_findings with one row per entry, in the same order: {\"test\":\"copied\",\"shows_request\":true or false,"
    "\"evidence\":\"the exact assertion, and why it does or does not show the request\"}. shows_request is true only when the "
    "assertion checks the behavior the request asks for, so that a candidate without that behavior fails it. A test of "
    "something else, or of only a side effect, is false. So is one that reports a missing name or another exception as a "
    "failure, and, when the request states a call and its result, one that does not assert exactly that. Without one confirmed test the request stays unverified.")
OWN_TEST_RULE = ("A new test here is proof only when it fails at its own assertion on the original and passes on this "
                 "candidate, and the independent review confirms that it shows your request.")

SETUP_ACTION = ("For a direct string comparison, state each module.function with its quoted input and expected return. "
                "For fixture-dependent behavior, use Set up regression testing to bind the intended example. "
                "For numbers and other values, the project needs an example check its owner registered and a named test "
                "that asserts the value directly (INTEGRATION.md, Automatic functional regression examples).")
STALE = "This candidate predates independently checked examples. " + SETUP_ACTION


def require_recoverable_evidence(state):
    blocker = state.get("evidence_blocker") or {}
    if blocker.get("code") == "independent_observation_missing":
        raise Stop(blocker["missing"], category="verification")


def evolved_evidence(proof):
    """Whether the changed tests themselves carry the comparison: every revised test failed on the original and passed
    on the candidate in the paired runs as well, or the candidate only removes what the request retires."""
    record = proof.get("test_evolution") or {}
    if record.get("status") != "demonstrated" or proof.get("incomplete") or proof.get("not_discovered"):
        return False
    revised = {name for row in record["tests"] if row["change"] == "behavior_change" for name in row.get("run_by", [row["test"]])}
    if revised:
        return revised <= set(proof["fail_to_pass"])
    return record["kind"] == "retirement" and record["only_removes"]


def _own_case(rows, path, case):
    """The rows of exactly this test: unittest names it by its module, and another folder can hold the same file name."""
    module = "." + path[:-3].replace("/", ".")
    names = [name for name in rows if name.endswith("." + case) and module.endswith("." + name[:-len(case) - 1])]
    return rows[max(names, key=len)] if names else None


def _reports_an_exception(module, line):
    """Whether this line of a test only runs once something raised."""
    return any(isinstance(node, ast.ExceptHandler) and node.lineno <= line <= node.end_lineno for node in ast.walk(module))


def _hides_an_error(module, method):
    """Whether this test, or code of its file it can use, turns an error into a value: what is missing on the original
    would then look like a failed assertion. The file's other tests do not matter."""
    waiting = [module]
    while waiting:
        node = waiting.pop()
        name = getattr(node, "id", None) or getattr(node, "attr", None)
        if (isinstance(node, ast.ExceptHandler) or name in ("suppress", "hasattr", "__dict__") or (isinstance(node, ast.alias) and node.name == "suppress")
                or (isinstance(node, ast.Call) and (
                    getattr(node.func, "id", None) in ("vars", "dir") or getattr(node.func, "id", None) == "getattr" and len(node.args) > 2))
                or (isinstance(node, ast.Try) and any(isinstance(part, (ast.Return, ast.Break, ast.Continue))
                                                      for after in node.finalbody for part in ast.walk(after)))):
            return True
        waiting.extend(part for part in ast.iter_child_nodes(node) if not (
            isinstance(node, ast.ClassDef) and isinstance(part, (ast.FunctionDef, ast.AsyncFunctionDef))
            and part.name.startswith("test") and part.name != method))
    return False


def own_tests(proof, added, load):
    """The new tests that may count: each failed on the original only by its own assertions, and passes on the candidate,
    in every check that ran it.

    added: the test files the original does not have. load: a parsed file of the candidate, or None. An error, also one the
    test hides or reports as a failure, a failure raised by a helper or the program, and one without a readable location
    do not count.
    """
    if proof.get("incomplete") or proof.get("not_discovered"):
        return []
    found, otherwise = set(), set()
    for pair in proof.get("comparisons") or []:
        before = pair["baseline_with_tests"]
        for label, sides in pair["cases"].items():
            path, _, case = label.partition("::")
            method, module = case.rsplit(".", 1)[-1], load(path)
            outcome = _own_case(before.get("unittest_outcomes") or {}, path, case) or {}
            frames = _own_case(before.get("assertion_sites") or {}, path, case) or []
            if (path in added and label in proof["fail_to_pass"] and (sides["baseline"], sides["candidate"]) == ("FAIL", "ok")
                    and module is not None and not _hides_an_error(module, method) and not outcome.get("errors") and frames and len(frames) == outcome.get("failures")
                    and all((where, name) == (path, method) and not _reports_an_exception(module, line)
                            for where, line, name in frames)):
                found.add(label)
            else:
                otherwise.add(label)
    return sorted(found - otherwise)


def read_findings(rows, tests):
    """The reviewer's rows about own_tests, or Stop when they do not say what was assessed."""
    if not isinstance(rows, list) or len(rows) != len(tests):
        raise Stop("Return one request_findings row for each entry of request_tests.tests, in the same order.")
    for row, test in zip(rows, tests):
        object_keys(row, ("test", "shows_request", "evidence"))
        if row["test"] != test or type(row["shows_request"]) is not bool:
            raise Stop("Each request finding names its test and says true or false.")
        if len(text(row["evidence"], "Request finding evidence", 2000).split()) < 4:
            raise Stop(f"{test}: evidence must say what was assessed, not only a verdict.")


def _confirmed(review, tests):
    if review.get("verdict") != "pass" or "request_findings" not in review:
        return []
    read_findings(review["request_findings"], tests)
    return [row["test"] for row in review["request_findings"] if row["shows_request"]]


def confirm(proof, tests, review, base, tree):
    """Count the tests the passed review confirmed. Whether there is one."""
    counted = _confirmed(review, tests)
    if not counted:
        proof["reason"] = "The independent review did not confirm that a new test shows this request. " + proof["reason"]
        return False
    proof.update(status=CONFIRMED, reason_code="request_test_confirmed", request_coverage="independent_review",
                 request_tests=dict(base=base, tree=tree, tests=tests, confirmed=counted),
                 reason=", ".join(name.split("::")[-1] for name in counted) + " failed at its own assertion on the original and "
                 "passes on the candidate, and the independent review confirmed that it shows the request.")
    return True


def confirmation_matches(state, proof):
    """Whether the recorded confirmation is still about this base, candidate, comparison and review."""
    try:
        return _still_confirmed(state, proof)
    except (Stop, AttributeError, KeyError, IndexError, TypeError):
        return False  # A damaged record confirms nothing.


def _still_confirmed(state, proof):
    record, tree = proof["request_tests"], state["candidate_tree"]
    counted, review = record["confirmed"], state["attempts"][-1]["review"]
    shown = {name: [(run["cases"][name]["baseline"], run["cases"][name]["candidate"]) for run in proof["runs"] if name in run["cases"]]
             for name in counted}
    return (proof.get("status") == CONFIRMED and bool(tree) and tree == state.get("approved_test_tree")
            and (record["base"], record["tree"]) == (state["base"], tree) and bool(counted)
            and counted == _confirmed(review, record["tests"]) and set(counted) <= set(proof["fail_to_pass"])
            and not proof.get("incomplete") and all(set(rows) == {("FAIL", "ok")} for rows in shown.values()))


def assertion_evidence(proof, required, action=SETUP_ACTION):
    if evolved_evidence(proof):
        proof.update(status="evolution_demonstrated", reason_code="regression_evolution", request_coverage="independent_review",
                     reason="The original and the revised project tests ran on the original code and on the candidate. " + (
                         "Each revised assertion fails on the original and passes on the candidate, each original one does "
                         "the reverse, and no other test changed outcome."
                         if proof["test_evolution"]["kind"] == "behavior_change" else
                         "The removed tests fail on the candidate only for the feature the request removes, and no other "
                         "test changed outcome."))
        return
    if not proof["fail_to_pass"]:
        return
    proof.update(status="observed_pair", reason_code="observed_pair", request_coverage="unverified",
                 reason="The named assertion failed on the original and passed on the candidate.")
    if not required:
        return
    # A helper can be the final frame even though unittest reports the owning test as the case.
    # A usable frame never turns a source expression into an observed input/output pair.
    mapped = False
    for pair in proof["comparisons"]:
        sites = pair["baseline_with_tests"].get("assertion_sites", {})
        for case, sides in pair["cases"].items():
            if (sides["baseline"], sides["candidate"]) != ("FAIL", "ok"):
                continue
            name = case.rsplit("::", 1)[-1]
            if any(frames and (identity == name or ("::" in case and identity.endswith("." + name)))
                   for identity, frames in sites.items()):
                mapped = True
    detail = ("A named assertion was recorded. The configured check did not independently compare the "
              "standalone input and result." if mapped else
              "The runner supplied no readable snapshot-local assertion location for the paired test. "
              "Check the adapter’s traceback path mapping before using this check for attribution.")
    proof.update(status="not_demonstrated", reason_code="unverified_request_scope",
                 reason=detail + (" " + action if mapped else ""))
