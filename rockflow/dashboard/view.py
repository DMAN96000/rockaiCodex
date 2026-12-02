"""Plain-English presentation of run records. No Streamlit here, so it is tested on its own.

Wording is chosen from structured fields only: status, category and reason_code. The engine's
own explanatory reason is shown verbatim beside it, never parsed.
"""
import re

from rockflow import actions
from rockflow import guidance as specialist
from rockflow.continuity import EXPERIMENT, describe as describe_follow_up
from rockflow.conversation import analysis_only

TONES = {"investigating": "blue", "implementing": "blue", "checking": "blue", "needs_answer": "orange",
         "review_blocked": "orange", "ready": "green", "accepted": "green", "stopped": "red",
         "answered": "gray", "no_change": "gray"}

PROOF_LABELS = {"demonstrated": "Fix demonstrated", "not_applicable": "No before/after test expected",
                "not_demonstrated": "Not demonstrated"}
# A new feature or a behavior-preserving change is never worded as a bug fix.
CATEGORY_LABELS = {("demonstrated", "new_feature"): "New behavior demonstrated",
                   ("demonstrated", "refactor"): "Behavior changed",
                   ("not_demonstrated", "new_feature"): "New behavior not demonstrated"}
_GAP = {"bug_fix": "Proof of fix is not demonstrated.", "new_feature": "No before/after test shows the new behavior.",
        "refactor": "Unchanged behavior is not established."}

_NOT_DEMONSTRATED = {
    "no_changed_tests": "No test was added or changed that could show a difference.",
    "baseline_errors": "The new tests crashed on the original code instead of failing an assertion, "
                       "so they are not before/after evidence.",
    "baseline_import_failure": "The original code could not load the changed tests, so they are not "
                               "before/after evidence.",
    "candidate_only_api": "The tests rely on code that only exists in the change, so they cannot show the "
                          "original problem. A test through code the original already has would.",
    "passes_on_both": "The changed tests also pass on the original code, so they do not show the new behavior.",
    "incomplete_evidence": "The before/after test runs did not produce usable results.",
    "unattributed_errors": "The original code's test output could not be matched to individual tests.",
    "not_discovered": "No configured test run covers the changed tests.",
    "no_comparable_check": "No configured unittest run can compare the two versions.",
    "test_support_differs": "Changed test helpers would differ between the two runs, so they were not compared.",
    "comparison_unavailable": "The before/after comparison could not be set up.",
    "new_feature_partly_unproven": "Some tests need the new code; the others did not show a before/after difference.",
    "insufficient_behavioral_evidence": "No test was seen failing on the original code and passing with the change.",
}


def md(value):
    """Model and operator text is shown literally: no markdown links, images or HTML."""
    return re.sub(r"([\\`*_{}\[\]()#+\-.!|>~<$:])", r"\\\1", str(value))


def plural(count, one, many=None):
    return f"{count} {one if count == 1 else (many or one + 's')}"


def last_with(run, key):
    return next((attempt for attempt in reversed((run or {}).get("attempts", [])) if key in attempt), None)


def check_outcome(row):
    """Mirrors the CLI's inspect view."""
    if row.get("code") is None:
        return "Could not run"
    if row.get("tests_run") == 0:
        return "No tests found"
    if row.get("error") or row.get("code") or row.get("failure_marker_present"):
        return "Failed"
    return "Passed"


def checks_summary(run):
    attempt = last_with(run, "checks")
    if not attempt:
        return "Not run yet"
    rows = attempt["checks"]
    failed = [row for row in rows if check_outcome(row) != "Passed"]
    if failed:
        return f"{plural(len(failed), 'check')} failed: " + ", ".join(row["name"] for row in failed)
    counted = [row for row in rows if row.get("tests_run") is not None]
    if not counted:
        return "Passed (" + ", ".join(row["name"] for row in rows) + ")"
    total = sum(row["tests_run"] for row in counted)
    skipped = sum(row.get("tests_skipped") or 0 for row in counted)
    return plural(total, "test") + " passed" + (f", {skipped} skipped" if skipped else "")


def open_findings(run):
    """Findings the latest review left open, numbered as the engine numbered them."""
    attempt = last_with(run, "review")
    if not attempt or attempt["review"]["verdict"] != "block":
        return []
    known = run.get("blocking_findings", [])
    found = []
    for finding in attempt["review"]["findings"]:
        match = next((k for k in known if k["path"] == finding["path"] and k["issue"] == finding["issue"]), {})
        found.append(dict(finding, id=match.get("id", "")))
    for item in attempt["review"].get("assessments", []):
        if not item.get("resolved"):
            match = next((k for k in known if k["id"] == item["id"]), None)
            if match and all(match["issue"] != f["issue"] for f in found):
                found.append(match)
    return found


def review_summary(run):
    attempt = last_with(run, "review")
    if not attempt:
        return "Not reviewed yet"
    if attempt["review"]["verdict"] == "pass":
        return "Passed"
    return "Blocked, " + plural(len(open_findings(run)), "open finding")


def reviewer_note(run):
    attempt = last_with(run, "review")
    return attempt["review"]["summary"] if attempt and attempt["review"]["verdict"] == "pass" else ""


def proof_copy(run):
    """(label, tone, sentence) for the proof of fix, or None when the run recorded none."""
    proof = (run or {}).get("proof_of_fix")
    if not proof:
        return None
    status, category, code = proof.get("status"), proof.get("category"), proof.get("reason_code")
    label = CATEGORY_LABELS.get((status, category), PROOF_LABELS.get(status, "Not demonstrated"))
    if status == "demonstrated":
        count = len(proof.get("fail_to_pass", []))
        both = len(proof.get("pass_on_both", []))
        sentence = f"{plural(count, 'test')} failed on the original code and pass with the change."
        if both:
            sentence += f" {plural(both, 'other changed test')} passed on both."
        if category == "refactor":  # Asked to keep behavior, but the tests show it changed.
            return label, "orange", sentence + " The request asked to keep behavior the same."
        return label, "green", sentence
    if status == "not_applicable":
        if category == "refactor" or code == "behavior_preserving_refactor":
            runs = proof.get("regression") or []
            sentence = "This change is meant to keep behavior the same, so nothing was expected to fail first."
            if runs and all(r["baseline"]["code"] == 0 and r["candidate"]["code"] == 0 for r in runs):
                sentence += (f" The existing tests ran on both versions: {runs[0]['baseline']['tests_run']} before, "
                             f"{runs[0]['candidate']['tests_run']} after, all passing.")
            return PROOF_LABELS[status], "gray", sentence
        return PROOF_LABELS[status], "gray", ("This is new behavior, so there is no earlier version to compare with. "
                                              "Its tests run on the new code, and they pass.")
    sentence = _NOT_DEMONSTRATED.get(code, _NOT_DEMONSTRATED["insufficient_behavioral_evidence"])
    return label, "orange", sentence + " The checks themselves pass."


def caveats(run):
    """Things worth knowing before accepting, from structured fields only."""
    out = []
    copy = proof_copy(run)
    proof = (run or {}).get("proof_of_fix") or {}
    if copy and proof.get("status") not in ("demonstrated", "not_applicable"):
        out.append(_GAP.get(proof.get("category"), _GAP["bug_fix"]) + " " + copy[2])
    attempt = last_with(run, "checks")
    for row in (attempt or {}).get("checks", []):
        if row.get("tests_skipped"):
            out.append(f"{plural(row['tests_skipped'], 'test')} skipped in {row['name']}.")
        if row.get("evidence_error"):
            out.append(f"{row['name']}: {row['evidence_error']}")
    if run.get("verification") and run["verification"] != "behavioral":
        out.append("Behavior is unverified: no behavioral check ran.")
    out.extend((run.get("proof_of_fix") or {}).get("warnings", []))
    return out


# Display only: wording that asks for an explanation and no changes, beyond the engine's own routing rule.
_READ_ONLY = re.compile(r"\bread[ -]only\b|\b(?:just|only) (?:explain|describe|investigate|trace)\b|\bexplain only\b"
                        r"|\b(?:do not|don[’']t) (?:change|touch)(?: anything| any (?:code|files))?(?: yet)?\s*(?:[.!?,;]|$)"
                        r"|\bwithout (?:changing|modifying|editing|touching) anything\b|\bno code changes\b", re.I)


def read_only(view):
    """True when an answered question explicitly asked for an explanation only, not a change."""
    run = view.get("run") or {}
    message = run.get("request") or view.get("message") or view["turn"].get("message", "")
    return analysis_only(message) or bool(_READ_ONLY.search(message))


# What each kind of next action is called beside an option that has no button, and beside an open question.
OPTION_TAGS = {actions.EVALUATE: "evaluation", actions.EVIDENCE: "needs evidence", actions.DISCUSS: "for discussion"}
OPEN_TAGS = {actions.EVALUATE: "experiment", actions.EVIDENCE: "evidence needed", actions.DISCUSS: "question"}
_CHOSEN = {"automatic": "selected automatically", "keyword": "selected from the wording of your request",
           "explicit_user": "as you asked", "trusted_host": "set by the application"}


def option_actions(view):
    """Each option of an answered analysis with the one thing RockFlow would do for it.

    The conversation and Details both render this list, and it comes from the kinds recorded with the analysis
    (read conservatively from the wording for a record made before kinds were recorded). Only an option that
    plainly asks for a repository change gets "Implement", and none does when the turn asked for an explanation
    only. An evaluation is planned, read-only. Anything else has no button.
    """
    run = view["run"]
    analysis, held = run["analysis"], read_only(view)
    choices = [analysis["recommendation"], *analysis.get("alternatives", [])]
    tradeoffs = analysis.get("tradeoffs", [])
    items = []
    for number, (text, kind) in enumerate(zip(choices, actions.of(run)["options"]), 1):
        item = {"number": number, "text": text, "kind": kind, "button": None, "message": None,
                "tradeoff": tradeoffs[number - 1] if number <= len(tradeoffs) else None,
                "tag": OPTION_TAGS.get(kind, "code change" if held else "")}
        if kind == actions.IMPLEMENT and not held:
            item.update(button=f"Implement option {number}", message=f"Implement recommendation {number}")
        elif kind == actions.EVALUATE:
            item.update(button="Plan this evaluation",
                        message=f"Analysis only. Prepare an evaluation plan for option {number} of your last answer.")
        items.append(item)
    return items


def open_items(view):
    """Each open question with its kind. A numbered experiment can be planned, read-only; nothing here is a change."""
    run = view["run"]
    items = []
    for number, (text, kind) in enumerate(zip(run["analysis"].get("open_questions", []), actions.of(run)["open_questions"]), 1):
        item = {"number": number, "text": text, "kind": kind, "tag": OPEN_TAGS[kind], "button": None, "message": None}
        experiment = EXPERIMENT.match(text) if kind == actions.EVALUATE else None
        if experiment:
            item.update(button=f"Plan Experiment {int(experiment[1])}",
                        message=f"Analysis only. Turn Experiment {int(experiment[1])} of your last answer into a concrete "
                                "evaluation plan.")
        items.append(item)
    return items


def offers_change(view):
    """True when at least one option of this answer is offered as a code change."""
    return any(item["kind"] == actions.IMPLEMENT and item["button"] for item in option_actions(view))


def options_hint(view, items):
    """One line under the options when some have no button, saying why and what still works.

    It never suggests a hand-off the engine would refuse: an option is named as an example only if asking for it
    would start a change.
    """
    analysis = view["run"]["analysis"]
    if actions.unsupported(analysis):
        why = ("Every finding in this answer is labelled as an assumption" if actions.assumed_only(analysis)
               else "This answer recorded no findings")
        return (why + ", so RockFlow will not start a change from it. Ask what evidence would support one, or describe "
                "the change you want directly.")
    allowed = [item["number"] for item in items if not actions.unsupported(analysis, item["number"])]
    if read_only(view):
        example = 2 if 2 in allowed else allowed[0] if allowed else None
        return ("This was an explanation only, so nothing here changes the code."
                + (f" To go ahead with one, say so, for example “Implement recommendation {example}”." if example else ""))
    plain = [item["number"] for item in items if not item["button"]]
    if not plain:
        return ""
    offer = [number for number in plain if number in allowed]
    return ("An option without a button is not offered as a code change: it reads as something to discuss or to find "
            "evidence for." + (f" To make a change from one anyway, say so, for example “Implement recommendation {offer[0]}”."
                               if offer else ""))


def guidance_note(run):
    """'Methodology review · selected automatically' for a guided analysis, from its record. "" otherwise.

    The registry's name and revision stay in the record and in engine_details().
    """
    names, selection = specialist.provenance(run)
    how = _CHOSEN.get(selection.get("source"), "")
    if not names:
        return "Ordinary analysis · " + how if selection.get("source") in ("explicit_user", "trusted_host") else ""
    shown = [specialist.GUIDANCE.get(name, {}).get("name", name) for name in names]
    text = shown[0] + (" with " + ", ".join(shown[1:]) + " as a second check" if len(shown) > 1 else "")
    return text + (" · " + how if how else "")


def engine_details(run):
    """Technical lines for Details: the guidance as recorded, the extra selector call, and the recorded kinds."""
    lines = []
    names, selection = specialist.provenance(run)
    if specialist.summary(run):
        size = selection.get("suffix_bytes")
        lines.append("Guidance: " + specialist.summary(run) + (f", {size:,} bytes of instructions" if type(size) is int else ""))
    selector = selection.get("selector") if isinstance(selection.get("selector"), dict) else None
    if selector:
        seconds = selector.get("elapsed_seconds")
        lines.append(f"Guidance selector: {selector.get('outcome', 'unrecorded')}"
                     + (f", {selector['calls']} call(s)" if type(selector.get("calls")) is int else "")
                     + (f", {seconds:.2f} s" if isinstance(seconds, (int, float)) else ""))
    if isinstance((run or {}).get("analysis"), dict):
        kinds = actions.of(run)["options"]
        origin = "recorded" if isinstance(run.get("next_actions"), dict) else "read from the wording, not recorded"
        lines.append("Option kinds (" + origin + "): " + ", ".join(f"{n} {kind}" for n, kind in enumerate(kinds, 1)))
    return lines


def follow_up_note(run):
    """What a follow-up analysis continued, and whether the source it cites has changed since. "" otherwise."""
    return " ".join(describe_follow_up(run))


def source_changed(run):
    """True when a follow-up's earlier analysis was made on different source."""
    recorded = (run or {}).get("follow_up")
    return isinstance(recorded, dict) and recorded.get("source_changed") is True


def evidence_lines(run):
    """The conversation's short evidence: (name, text, tone) for Checks, Review and Proof.

    One line each. The reviewer's full summary, findings, caveats and test output stay in Details.
    """
    lines = [("Checks", checks_summary(run), None), ("Review", review_summary(run), None)]
    copy = proof_copy(run)
    if copy:
        lines.append(("Proof", copy[0], copy[1]))
    return lines


def caveat_hint(run):
    """A short pointer when there are things worth knowing before accepting; empty when there are none."""
    count = len(caveats(run))
    return f"{plural(count, 'thing')} worth knowing in Details" if count else ""


def diff_files(diff):
    """[(path, added, removed, is_new, text)] from a unified diff."""
    files, current = [], None
    for line in (diff or "").splitlines():
        if line.startswith("diff --git "):
            current = [line.split(" b/", 1)[-1], 0, 0, False, []]
            files.append(current)
        if current is None:
            continue
        current[4].append(line)
        if line.startswith("new file mode"):
            current[3] = True
        elif line.startswith("+") and not line.startswith("+++ "):
            current[1] += 1
        elif line.startswith("-") and not line.startswith("--- "):
            current[2] += 1
    return [(path, added, removed, new, "\n".join(lines)) for path, added, removed, new, lines in files]


def model_used(view):
    """What answered this task: the recorded selection, or the project adapter's label for older runs."""
    run = view.get("run") or {}
    selection = run.get("model_selection")
    if selection:
        return selection["name"] + (" (Automatic)" if selection["mode"] == "automatic" else "")
    choice = view["turn"].get("model_choice")
    if choice:
        return choice["name"] if choice["mode"] == "manual" else "Automatic"
    return run.get("model") or "Project default"


_MODEL_FIELDS = ("api_type", "deployment", "max_output_tokens", "timeout")


def model_note(view, entries):
    """For a task waiting on the operator: why its recorded model differs from the model list now. Or "".

    A task keeps the model it started with, so nothing is switched; the operator is told instead.
    """
    run = view.get("run") or {}
    choice = view["turn"].get("model_choice") or {}
    if run.get("model_selection"):
        used = [run["model_selection"]]
    elif choice.get("mode") == "manual":
        used = [choice]
    else:
        used = [choice.get("questions") or {}, choice.get("changes") or {}]
    listed = {entry["name"]: entry for entry in entries}
    for entry in used:
        name = entry.get("name")
        if not name:
            continue
        current = listed.get(name)
        sent = f"{entry.get('deployment', '')} with API type {entry.get('api_type', '')}"
        if current is None:
            return (f"This task started with {name}, which is no longer in your model list. It keeps that model: "
                    f"answering or Continue still sends {sent}. If the model connection no longer accepts it, "
                    "start a new conversation.")
        if any(current.get(field) != entry.get(field) for field in _MODEL_FIELDS):
            return (f"{name} was changed in Settings after this task started. The task keeps the settings it "
                    f"started with ({sent}); new tasks use the current ones.")
    return ""


def clip(value, limit=150):
    """Keep a summary row to about two lines; the full text is one click away."""
    value = " ".join(str(value).split())
    return value if len(value) <= limit else value[:limit - 1].rsplit(" ", 1)[0] + "…"


def summary_rows(view, diff_text, eligibility=None):
    """The artifact panel's summary: (id, label, one or two lines). Rows exist only for recorded evidence."""
    run, turn = view.get("run") or {}, view["turn"]
    rows = []
    analysis = run.get("analysis") if run.get("status") == "analyzed" else None
    if analysis:
        options = [analysis["recommendation"], *analysis.get("alternatives", [])]
        rows.append(("answer", "Findings", clip(f"{plural(len(analysis['findings']), 'finding')}. {analysis['summary']}")))
        rows.append(("answer", "Options", f"{plural(len(options), 'option')}, option 1 recommended"))
    question = run.get("question") or turn.get("question")
    if question and view["status"]["key"] == "needs_answer":
        rows.append(("question", "Question", clip(question, 220)))
    if run.get("plan"):
        rows.append(("plan", "Plan", clip(run["plan"]["summary"])))
    files = diff_files(diff_text)
    if files:
        added = sum(f[1] for f in files)
        removed = sum(f[2] for f in files)
        names = ", ".join(path.rsplit("/", 1)[-1] for path, *_ in files[:4]) + (" …" if len(files) > 4 else "")
        rows.append(("changes", "Changes", f"{plural(len(files), 'file')}, +{added} −{removed}: {names}"))
    if last_with(run, "checks"):
        rows.append(("checks", "Checks", checks_summary(run)))
    if last_with(run, "review"):
        note = reviewer_note(run)
        rows.append(("review", "Review", clip(review_summary(run) + (f". {note}" if note else ""))))
    copy = proof_copy(run)
    if copy:
        rows.append(("proof", "Proof", clip(f"{copy[0]}. {copy[2]}")))
    if run.get("status") == "ready":
        if run.get("acceptance"):
            text = f"Accepted {run['acceptance']['time'][:16].replace('T', ' ')} UTC into " \
                   f"{run['acceptance']['branch'].removeprefix('refs/heads/')}"
        elif eligibility and eligibility.get("state") == "accepted":
            text = "Already on the target branch"
        elif eligibility and not eligibility.get("eligible"):
            text = eligibility.get("reason", "Not eligible for acceptance")
        else:
            extra = len(caveats(run))
            text = f"{run['commit'][:12]} can fast-forward the target branch" + (
                f". {plural(extra, 'thing')} worth knowing" if extra else "")
        rows.append(("decision", "Decision", text))
    return rows
