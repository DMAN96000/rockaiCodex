"""Unregistered unittest outcomes report test transitions, without standalone call observations."""

from .core import Stop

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
