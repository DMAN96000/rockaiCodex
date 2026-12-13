"""Unregistered unittest outcomes report test transitions, without standalone call observations."""

from .core import Stop

SETUP_ACTION = ("For a direct string comparison, state each module.function with its quoted input and expected return. "
                "For fixture-dependent behavior, use Set up regression testing to bind the intended example.")
STALE = "This candidate predates independently checked examples. " + SETUP_ACTION


def require_recoverable_evidence(state):
    blocker = state.get("evidence_blocker") or {}
    if blocker.get("code") == "independent_observation_missing":
        raise Stop(blocker["missing"], category="verification")


def assertion_evidence(proof, required):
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
                 reason=detail + (" " + SETUP_ACTION if mapped else ""))
