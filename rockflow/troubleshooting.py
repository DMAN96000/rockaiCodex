"""Share-safe troubleshooting evidence at the engine's adapter boundary."""
from datetime import datetime
from hashlib import sha256
from importlib.metadata import PackageNotFoundError, version
import json
import re
import sys

from .core import CHECK_COUNT_SOURCES, TEST_COUNTS

COMPLETED = ("ready", "blocked", "no_change", "analyzed")
ADAPTERS = ("subprocess", "Codex CLI", "custom")
MISSING = "not retained"
EFFECTIVE_DIFF = "effective base to reviewed tree"
PRIOR_DIFF = "prior candidate to reviewed tree"


def runtime_identity(adapter):
    try:
        release = version("rockflow")
    except PackageNotFoundError:
        release = None
    return {
        "rockflow": release if _matches(release, r"[0-9]{1,4}(?:\.[0-9]{1,4}){1,3}") else None,
        "python": ".".join(map(str, sys.version_info[:3])),
        "adapter": {"rockflow.subprocess_adapter:SubprocessModel": "subprocess",
                    "rockflow.model:CodexModel": "Codex CLI"}.get(adapter, "custom"),
    }


def review_input(call, system, payload, tree, correction_base):
    """Summarize the exact arguments to complete() after context compaction."""
    prior = payload.get("prior_change") or {}
    parent = payload.get("target_base")
    base = prior.get("configured_base") or parent
    candidate = prior.get("commit")
    selected = payload.get("selected_option") or {}
    # Each engine-owned slot has a known origin even when two ranges yield identical patches.
    ranges = [
        (PRIOR_DIFF if candidate and parent != base else EFFECTIVE_DIFF, parent, payload.get("diff")),
        (EFFECTIVE_DIFF, base, selected.get("whole_diff")),
        ("correction", correction_base, payload.get("correction_diff")),
    ]
    diffs = []
    for scope, start, patch in ranges:
        if not patch:
            continue
        files = added = removed = 0
        in_hunk = False
        for line in patch.split("\n"):
            if line.startswith("diff --git "):
                files += 1
                in_hunk = False
            elif line.startswith("@@ "):
                in_hunk = True
            elif in_hunk:
                added += line.startswith("+")
                removed += line.startswith("-")
        diffs.append(dict(scope=scope, start=start, files=files, added=added, removed=removed,
                          partial=patch.endswith("\n[remaining diff omitted]")))
    return dict(call=call, effective_base=base, prior_candidate=candidate, reviewed_tree=tree, diffs=diffs,
                prompt_sha256=sha256(system.encode("utf-8")).hexdigest(),
                payload_sha256=sha256(json.dumps(payload, ensure_ascii=True, separators=(",", ":")).encode("ascii")).hexdigest(),
                result="prepared")


def _matches(value, pattern):
    return isinstance(value, str) and re.fullmatch(pattern, value)


def _fixed(value, choices):
    return value if isinstance(value, str) and value in choices else MISSING


def _id(value):
    return value if _matches(value, r"[0-9a-f]{40}(?:[0-9a-f]{24})?") else MISSING


def _run_id(value):
    return value if _matches(value, r"[0-9]{8}-[0-9]{6}-[0-9a-f]{10}|weekly-[0-9a-f]{24}") else MISSING


def _timestamp(value):
    if _matches(value, r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\+00:00"):
        try:
            return datetime.fromisoformat(value).isoformat(timespec="seconds")
        except ValueError:
            pass
    return MISSING


def _integer(value, minimum=0):
    return str(value) if type(value) is int and minimum <= value <= 999999999 else MISSING


def _check_id(value):
    return value if _matches(value, r"check-[1-9][0-9]{0,3}") else MISSING


def _check_ids(values):
    if not isinstance(values, list):
        return MISSING
    return ", ".join(map(_check_id, values)) or "none"


def _check_line(label, row):
    source = _fixed(row.get("count_source"), CHECK_COUNT_SOURCES)
    counts = (row.get("test_counts") or {}) if source != MISSING else {}
    count_text = ", ".join(f"{key} {_integer(counts.get(key))}" for key in TEST_COUNTS)
    invoked = row.get("runner_invoked")
    invocation = "runner called" if invoked is True else "runner not called" if invoked is False else MISSING
    exit_code = _integer(row.get("code"), minimum=-999999999)
    return (f"- {label} {_check_id(row.get('check_id'))} | {invocation} | exit {exit_code} | "
            f"{count_text} | counts source: {source}")


def bundle(run):
    """Render only typed identifiers, fixed labels, timestamps and numerical evidence."""
    runtime = run.get("runtime_identity") or {}
    release = runtime.get("rockflow")
    python = runtime.get("python")
    status = _fixed(run.get("status"), COMPLETED)
    if status == "ready" and (run.get("acceptance") or {}).get("status") == "accepted":
        status = "accepted"
    trigger = run.get("trigger") or {}
    prior = trigger.get("prior_change") or {}
    lines = [
        "RockFlow troubleshooting bundle v1",
        f"Run: {_run_id(run.get('id'))} | started: {_timestamp(run.get('created'))} | outcome: {status}",
        f"RockFlow: {release if _matches(release, r'[0-9]{1,4}(?:[.][0-9]{1,4}){1,3}') else MISSING} | "
        f"Python: {python if _matches(python, r'[0-9]{1,3}[.][0-9]{1,3}[.][0-9]{1,3}') else MISSING} | "
        f"adapter: {_fixed(runtime.get('adapter'), ADAPTERS)}",
        f"Effective base: {_id(prior.get('configured_base', run.get('base')))} | "
        f"prior candidate: {_id(prior.get('commit'))}",
        f"Candidate commit: {_id(run.get('commit'))} | tree: {_id(run.get('candidate_tree') or run.get('checkpoint'))}",
        f"Retry of: {_run_id(trigger.get('retry_of') or run.get('retry_of'))}",
        "",
        "Review input passed by RockFlow to the model adapter",
    ]
    review_calls = run.get("review_calls")
    if not review_calls:
        lines.append("None." if review_calls == [] else "Review input and call-bound verdict: not retained")
    elif "runtime_identity" not in run:
        lines.append("Review input before this run was resumed: not retained")
    for call in review_calls or ():
        outcome = _fixed(call.get("result"), ("prepared", "temporary failure", "adapter error", "invalid reply",
                                              "inspection", "verdict"))
        verdict = _fixed(call.get("verdict"), ("pass", "block"))
        lines.append(f"- Call {_integer(call.get('call'), 1)} | {outcome} | verdict: {verdict} | "
                     f"base: {_id(call.get('effective_base'))} | prior: {_id(call.get('prior_candidate'))} | "
                     f"reviewed tree: {_id(call.get('reviewed_tree'))}")
        if call.get("adapter_verdict") in ("pass", "block"):
            lines.append(f"  Adapter reply verdict: {call['adapter_verdict']}")
        scopes = {diff.get("scope") for diff in call.get("diffs") or ()}
        shown = " and ".join(scope for scope in (EFFECTIVE_DIFF, PRIOR_DIFF) if scope in scopes)
        lines.append("  Diff ranges: " + ((shown or "neither") if "diffs" in call else MISSING))
        for diff in call.get("diffs") or ():
            scope = _fixed(diff.get("scope"), (EFFECTIVE_DIFF, PRIOR_DIFF, "correction"))
            partial = " (partial)" if diff.get("partial") is True else ""
            lines.append(f"  {scope} from {_id(diff.get('start'))}{partial} | {_integer(diff.get('files'))} files, "
                         f"+{_integer(diff.get('added'))} / -{_integer(diff.get('removed'))} lines")
        for name in ("prompt", "payload"):
            digest = call.get(f"{name}_sha256")
            lines.append(f"  {name} SHA-256: {digest if _matches(digest, '[0-9a-f]{64}') else MISSING}")

    requested = run.get("requested_check_ids") or {}
    lines.extend(["", f"Checks requested in latest plan: {_check_ids(requested.get('plan'))}",
                  f"Checks selected for candidate: {_check_ids(requested.get('selected'))}",
                  f"Checks selected for baseline: {_check_ids(requested.get('baseline'))}", "Check results"])
    check_lines = [_check_line("Baseline", row) for row in (run.get("baseline_checks") or {}).values()]
    for attempt in run.get("attempts", []):
        number = _integer(attempt.get("number"), 1)
        check_lines.extend(_check_line(f"Candidate attempt {number}", row) for row in attempt.get("checks", []))
        for comparison in (attempt.get("proof") or {}).get("comparisons", []):
            check_lines.append(_check_line(f"Baseline comparison, attempt {number}", comparison["baseline_with_tests"]))
            check_lines.append(_check_line(f"Candidate comparison, attempt {number}", comparison["candidate"]))
    lines.extend(check_lines or ["None recorded." if "requested_check_ids" in run else MISSING])
    return "\n".join(lines) + "\n"
