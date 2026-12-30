"""Plain-English presentation of run records. No Streamlit here, so it is tested on its own.

Wording is chosen from structured fields only: status, category and reason_code. The engine's
own explanatory reason is shown verbatim beside it, never parsed.
"""
import json
import re

from rockflow import actions
from rockflow import attachments as screenshots
from rockflow.case_data import displayed_proof, evidence_statement
from rockflow.check_setup import check_time
from rockflow.evolution import describe
from rockflow import guidance as specialist
from rockflow import items as contract
from rockflow import plan_runs
from rockflow.continuity import EXPERIMENT, describe as describe_follow_up
from rockflow.conversation import analysis_only
from rockflow.core import Stop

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
    "characterization": "Only tests were added, and they pass on both versions: they record current behavior.",
}


def md(value):
    """Model and operator text is shown literally: no markdown links, images or HTML."""
    return re.sub(r"([\\`*_{}\[\]()#+\-.!|>~<$:])", r"\\\1", str(value))


def plural(count, one, many=None):
    return f"{count} {one if count == 1 else (many or one + 's')}"


def last_with(run, key):
    return next((attempt for attempt in reversed((run or {}).get("attempts", [])) if key in attempt), None)


STOPPED_CHECKS = {"timed_out": "Timed out", "incomplete_output": "Output incomplete", "import_failure": "Import failed"}


def check_outcome(row):
    """Mirrors the CLI's inspect view."""
    if (row.get("code") is None or row.get("error") or row["code"]) and row.get("result") in STOPPED_CHECKS:
        return STOPPED_CHECKS[row["result"]]
    if row.get("runner_invoked") is False or row.get("code") is None:
        return "Could not run"
    if row.get("tests_run") == 0:
        return "No tests found"
    if row.get("tests_run") and row.get("tests_skipped") == row["tests_run"] and row.get("code") == 0:
        return "Skipped"
    if row.get("error") or row.get("code") or row.get("failure_marker_present"):
        return "Failed"
    return "Passed"


def checks_summary(run):
    attempt = last_with(run, "checks")
    if (not attempt or not attempt["checks"] or run.get("test_review_tree")
            or (run.get("checkpoint") and attempt.get("tree") != run["checkpoint"])):
        return "Not run yet"
    rows = attempt["checks"]
    if any(row.get("tree") and attempt.get("tree") and row["tree"] != attempt["tree"] for row in rows):
        return "No matching check result for this revision"
    if all(check_outcome(row) == "Skipped" for row in rows):
        return "All tests skipped"
    failed = [row for row in rows if check_outcome(row) != "Passed"]
    if failed:
        return f"{plural(len(failed), 'check')} failed: " + ", ".join(row["name"] for row in failed)
    recorded = [row.get("test_counts") or {} for row in rows]
    passed = [counts["passed"] for counts in recorded if "passed" in counts]
    skipped = sum(counts.get("skipped", 0) for counts in recorded)
    totals = [row["tests_run"] for row, counts in zip(rows, recorded)
              if "passed" not in counts and row.get("tests_run") is not None]

    outcomes = []
    if passed:
        outcomes.append(f"{sum(passed)} passed" if skipped else f"{plural(sum(passed), 'test')} passed")
    if skipped:
        outcomes.append(f"{skipped} skipped")
    summary = [", ".join(outcomes)] if outcomes else []
    if totals:
        summary.append(f"{plural(sum(totals), 'test')} run")
    return " · ".join(summary) or "Passed (" + ", ".join(row["name"] for row in rows) + ")"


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
    proof = displayed_proof((run or {}).get("proof_of_fix"))
    if not proof:
        return None
    status, category, code = proof.get("status"), proof.get("category"), proof.get("reason_code")
    label = CATEGORY_LABELS.get((status, category), PROOF_LABELS.get(status, "Not demonstrated"))
    if status in ("example_demonstrated", "assertion_demonstrated") and category == "refactor":
        return "Behavior changed", "orange", proof["reason"] + " The request asked to keep behavior the same."
    if status == "requested_examples_demonstrated":
        return "Requested examples observed", "blue", proof["reason"]
    if status == "evolution_demonstrated":
        return "Changed tests verified on both versions", "blue", proof["reason"]
    if status == "request_test_confirmed":
        return "New test failed before, passes now", "blue", proof["reason"]
    if status == "assertion_demonstrated":
        return "Named assertion demonstrated", "blue", proof["reason"]
    if status == "ui_behavior_demonstrated":
        return "Displayed result observed", "blue", proof["reason"]
    if status == "page_reviewed":
        return "Page not opened · tests and review agree", "orange", proof["reason"]
    if status == "manual_preview":
        # Its own wording: a check a person still has to do is never shown as something that was demonstrated.
        return "Manual Preview check needed", "orange", proof["reason"]
    if proof.get("ui_behavior") and status == "not_demonstrated":
        return "Displayed result not demonstrated", "orange", proof["reason"]
    if status == "example_demonstrated":
        return "Registered example demonstrated", "blue", proof["reason"]
    if status in ("demonstrated", "observed_pair"):
        if category == "refactor":
            return "Behavior changed", "orange", "A named test changed from failure to pass during a behavior-preserving refactor."
        return "Observed change", "orange", "A named test failed before and passed after. Coverage of this request is unconfirmed."
    if status == "not_applicable":
        if category == "characterization":
            return PROOF_LABELS[status], "gray", ("You asked for characterization tests only. Each added test passed on "
                                                  "the original code and on the change, so they record what the code "
                                                  "does now. Nothing is claimed fixed.")
        if category == "refactor" or code == "behavior_preserving_refactor":
            runs = proof.get("regression") or []
            sentence = "This change is meant to keep behavior the same, so nothing was expected to fail first."
            if runs and all(r["baseline"]["code"] == 0 and r["candidate"]["code"] == 0 for r in runs):
                sentence += (f" The existing tests ran on both versions: {runs[0]['baseline']['tests_run']} before, "
                             f"{runs[0]['candidate']['tests_run']} after, all passing.")
            return PROOF_LABELS[status], "gray", sentence
        return PROOF_LABELS[status], "gray", ("This is new behavior, so there is no earlier version to compare with. "
                                              "Its tests run on the new code, and they pass.")
    if code == "unverified_request_scope":
        return label, "orange", proof["reason"]
    sentence = _NOT_DEMONSTRATED.get(code, _NOT_DEMONSTRATED["insufficient_behavioral_evidence"])
    attempt = last_with(run, "checks") or {}
    rows = attempt.get("checks") or []
    verified = (rows and all(check_outcome(row) == "Passed" for row in rows)
                and (not run.get("checkpoint") or run["checkpoint"] == attempt.get("tree")))
    return label, "orange", sentence + (" The checks themselves pass." if verified else "")


def confirmed(run):
    """What the owner said the tests should check, one line each."""
    return [f"{row['situation']}: {row['expected']}" + (" (confirmed before)" if row.get("earlier") else "")
            for row in (run or {}).get("confirmed_behaviors") or ()] + [
                f"{path} may change as well" for path in (run or {}).get("option_files") or ()] + [
                f"Checks ran after your yes, without another approval, on candidate {tree[:12]}" for tree in (run or {}).get("consented_trees") or ()] + [
                "A separate review read candidate " + row["tree"][:12] + " before its checks ran. You were not asked first: " + row["summary"]
                for row in (run or {}).get("first_run_reviews") or () if row["verdict"] == "clear"] + [
                "Not run, as you agreed before any edit: " + row["what"] for row in (run or {}).get("agreed_runs") or ()] + [
                f"Run once after your approval, on candidate {row['tree'][:12]}: {row['command']}. {plan_runs.outcome(row)}. All of its output is in "
                f"{row['output_file']} in this run's record" for row in [(run or {}).get("command_run")] if row]


def caveats(run):
    """Things worth knowing before accepting, from structured fields only."""
    out = []
    copy = proof_copy(run)
    proof = (run or {}).get("proof_of_fix") or {}
    if copy and proof.get("status") not in ("demonstrated", "observed_pair", "confirmed_example", "example_demonstrated", "assertion_demonstrated", "requested_examples_demonstrated", "evolution_demonstrated",
                                             "request_test_confirmed", "page_reviewed",
                                             "ui_behavior_demonstrated", "not_applicable"):
        out.append(_GAP.get(proof.get("category"), _GAP["bug_fix"]) + " " + copy[2])
    listed = (run or {}).get("manual_preview") or {}
    if listed.get("status") == "needed" and proof.get("status") != "manual_preview":
        # The proof is about other evidence. The declared UI check that did not run is said beside it, every time.
        out.append("A manual Preview check is listed: a required UI comparison is incomplete, so that behavior is not "
                   "part of the automated evidence." + (" It comes from the earlier candidate this one revises."
                                                       if listed.get("inherited_from") else ""))
    attempt = last_with(run, "checks")
    for row in (attempt or {}).get("checks", []):
        if row.get("tests_skipped"):
            out.append(f"{plural(row['tests_skipped'], 'test')} skipped in {row['name']}.")
        if row.get("evidence_error"):
            out.append(f"{row['name']}: {row['evidence_error']}")
    claim = run.get("regression_coverage") or {}
    if claim.get("claim") in ("partial", "focused", "exit_status") or claim.get("first_suite"):
        out.append(claim["statement"])
    unlisted = [path for path in run.get("plan_additions") or () if path in run.get("files_modified", ())]
    if unlisted:
        out.append("Added beyond the files planned or listed first, and named to the reviewer: " + ", ".join(unlisted) + ".")
    if run.get("verification") == "unverified_fix":
        out.append("The checks did not demonstrate this fix on the tested revision.")
    elif run.get("verification") and run["verification"] != "behavioral":
        out.append("Behavior is unverified: no behavioral check ran.")
    out.extend((run.get("proof_of_fix") or {}).get("warnings", []))
    return out


def manual_preview(run):
    """(heading, steps) of the manual Preview checklist a candidate carries, or None.

    It is listed beside the automated evidence and is never part of it: the heading says so.
    """
    listed = (run or {}).get("manual_preview") or {}
    if listed.get("status") != "needed" or not listed.get("checklist"):
        return None
    return "Manual Preview check needed · not automated proof", list(listed["checklist"])


def page_steps(run):
    """What to click after a page change, from the independent review, or []."""
    return list((((run or {}).get("proof_of_fix") or {}).get("page_change") or {}).get("steps") or ())


def ui_observations(proof):
    """One line per declared UI observation: what was operated, with which fixture, and what each version displayed."""
    lines = []
    for row in ((proof or {}).get("ui_behavior") or {}).get("observations", {}).values():
        def shown(side):
            if "displayed" in side:
                return "displayed " + json.dumps(side["displayed"], ensure_ascii=False)[:400]
            return {"missing_control": "the control was not found",
                    "unusable": "what was reported is too large or not plain data, so it was not recorded",
                    "ambiguous": "the test reported more than once"
                    }.get(side.get("reported"), "nothing displayed was reported") + f" ({side.get('status', '')[:80]})"
        lines.append(f"{row['control']} · {row['action']} · fixture {row['fixture']['path']} ({row['fixture']['origin']})\n"
                     f"Original: {shown(row['baseline'])}\nCandidate: {shown(row['candidate'])}\n"
                     f"Expected: {json.dumps(row['expected'], ensure_ascii=False)[:400]}")
    return lines


def published(run):
    """(snapshot, problem) for an analysed run. The snapshot is the verified published answer of a run answered
    under the analysis contract, and None for a record made before it. problem says why a contract record that
    cannot be verified is not shown; such a record is never read as an older one."""
    if not contract.is_contract(run):
        return None, ""
    try:
        return contract.checked(run), ""
    except Stop as exc:
        return None, str(exc)


def read_only(view):
    """True when the answered request held implementation for its turn: an explanation, an assessment, "Do not
    implement yet.", "No implementation yet." A published answer recorded this when it was answered."""
    run = view.get("run") or {}
    snapshot, _ = published(run)
    if snapshot is not None:
        return snapshot["presentation"]["implementation_held"]
    message = run.get("request") or view.get("message") or view["turn"].get("message", "")
    return analysis_only(message) or contract.held(message)


# What each kind of next action is called beside an option that has no button, and beside an open question.
OPTION_TAGS = {actions.EVALUATE: "evaluation", actions.EVIDENCE: "needs evidence", actions.DISCUSS: "for discussion"}
OPEN_TAGS = {actions.EVALUATE: "experiment", actions.EVIDENCE: "evidence needed", actions.DISCUSS: "question"}
_CHOSEN = {"automatic": "selected automatically", "keyword": "selected from the wording of your request",
           "explicit_user": "as you asked", "trusted_host": "set by the application"}
REFRESH_HINT = ("This answer was recorded before RockFlow published structured options, so none of them can be "
                "implemented directly. Refresh asks the question again, read-only, and gives options to choose from.")


SCREENSHOT_HINT = ("This is feedback on a screenshot, so nothing here changes the code, and RockFlow did not keep the "
                   "image. To change something, start a new chat and describe the change in full: RockFlow will "
                   "check it against the source.")


CHOOSE_PNG = "Choose a PNG screenshot (up to 5 MiB) to attach, or remove the screenshot to send text only."
NOT_SENT = "Nothing was sent."
CHOOSE_PROJECT = "Choose the project this message is for."
CHOOSE_FIRST = "Choose a project first."
ATTACH_OPEN = ("A screenshot is attached, and it goes only with a request you type. Nothing was started. Send it with "
               "your request, or remove the screenshot first.")
ATTACH_UNSUPPORTED = ("This project's model connection is not set up for screenshots now, so the attached one cannot "
                      "be sent. Remove the screenshot to send text only.")
ATTACH_MOVED = "The screenshot was removed when you left the chat it was attached in. Nothing of it was sent."
ATTACH_HELP = ("Attach one PNG screenshot (up to 5 MiB) to a new request, for read-only feedback. RockFlow sends it "
               "with that request only and does not keep it.")


def attached_here(bound, project, conversation):
    """True when the open attach control was opened in this project and this conversation.

    bound is what was recorded when it was opened: [project id, conversation id], with None for a conversation
    not yet started. A screenshot is never carried to another project's runner, or into another conversation.
    """
    return bound is not None and list(bound) == [project, conversation]


def held_screenshot(upload, supported=True, limit=screenshots.MAX_BYTES):
    """(bytes, "") when the chosen file is a PNG RockFlow accepts, else (None, why it is not).

    upload is what Streamlit hands the dashboard for a chosen file, or None when none is held: nothing was chosen,
    or the upload did not arrive. Only its size and bytes are read, never its name. supported is whether the
    project's connection accepts a screenshot now: when it stopped doing so, nothing is held, whatever was chosen.
    """
    if not supported:
        return None, ATTACH_UNSUPPORTED
    if upload is None:
        return None, CHOOSE_PNG
    try:
        if upload.size > screenshots.MAX_BYTES:  # Refused by its size, before its bytes are copied.
            raise Stop(screenshots.TOO_LARGE)
        data = screenshots.png(bytes(upload.getvalue()))
        screenshots.within(data, limit)
        return data, ""
    except Stop as exc:
        return None, str(exc)


def composer_submission(message, attaching, upload, supported=True, bound=True):
    """(message, attachment, problem) for one press of send.

    attaching is True while the operator has the attach control open. Then the message goes only together with
    a PNG RockFlow accepts: with none, nothing is sent and problem says why. The text is never sent alone until
    the operator removes the screenshot, which closes the control. With the control closed no file is read.
    supported and bound are checked again at the press itself: a connection that no longer accepts a screenshot,
    or a control opened in another project or conversation (attached_here), sends nothing.
    """
    if not message or not message.strip():
        return None, None, ""
    if not attaching:
        return message, None, ""
    if not bound:
        return None, None, ATTACH_MOVED + " " + NOT_SENT
    data, problem = held_screenshot(upload, supported)
    if data is None:
        return None, None, problem + " " + NOT_SENT
    return message, data, ""


def separate_request_needed(turn):
    """True for a message that started nothing because the answer before it is screenshot feedback."""
    return turn.get("error") in (screenshots.READ_ONLY, screenshots.SEPARATE_REQUEST)


def sent_note(turn):
    """What the operator's own line says about a screenshot sent with it. "" for a message without one."""
    return "Screenshot attached (not kept)" if screenshots.attached(turn) else ""


def _evaluation(item, number):
    item.update(button="Plan this evaluation",
                message=contract.evaluation_message(number))


def _published_option(snapshot, entry, held):
    """One published item as both the conversation and Details show it."""
    item = contract.by_id(snapshot, entry["item"])
    number, kind = entry["number"], item["effective_action"]
    long = contract.overlength(snapshot) and kind == actions.IMPLEMENT  # Recorded as eligible by an earlier version.
    eligible = kind == actions.IMPLEMENT and item["validation_status"] == "eligible" and not long
    findings = {finding["id"]: index for index, finding in enumerate(snapshot["findings"], 1)}
    shown = {
        "number": number, "item_id": item["id"], "title": item["title"], "description": item["description"],
        "text": contract.option_text(item), "kind": kind, "proposed": item["proposed_intent"],
        "status": "suppressed" if long else item["validation_status"],
        "reason": contract.REASONS["text_too_long"] if long else contract.reasons_text(item),
        "blockers": [blocker["explanation"] for blocker in item["blockers"]],
        "tradeoffs": list(item["tradeoffs"]), "tradeoff": "; ".join(item["tradeoffs"]) or None,
        "qualifications": [f"Finding {findings[finding['id']]}: {finding['qualification']}"
                           for finding in snapshot["findings"] if finding["id"] in item["support"]],
        "verification": [("Required: " if check["required"] else "Optional: ") + check["expectation"]
                         + (f" ({check['condition']})" if check.get("condition") else "")
                         for check in item["verification"]],
        "targets": [target["path"] for target in item["targets"]],
        "button": None, "message": None, "selection": None,
        "tag": ("held back" if long or item["validation_status"] == "suppressed"
                else OPTION_TAGS.get(kind, "code change" if held else "")),
    }
    if eligible and not held:
        # The button carries the option exactly as shown. The engine checks the same binding a typed choice gets.
        shown.update(button=f"Implement option {number}", message=f"Implement recommendation {number}",
                     selection=contract.binding(snapshot, number, "button"))
    elif kind == actions.EVALUATE:
        _evaluation(shown, number)
    return shown


def option_actions(view):
    """Each option of an answered analysis with the one thing RockFlow would do for it.

    The conversation and Details both render this list. For an answer published under the analysis contract it is
    read from the published items: each item's effective action, why a proposed change is held back, its tradeoffs,
    the qualifications of the findings it rests on and its verification. Only an eligible change gets "Implement",
    and none does when the turn held implementation. An evaluation is planned, read-only. Anything else has no
    button. A damaged published answer has no options to show. A record made before published options shows its
    options as recorded, without "Implement": the engine would refuse it, so a refresh is offered instead.
    """
    run = view["run"]
    held = read_only(view)
    snapshot, problem = published(run)
    if snapshot is not None:
        return [_published_option(snapshot, entry, held) for entry in snapshot["display"]]
    if problem:
        return []
    analysis = run["analysis"]
    choices = [analysis["recommendation"], *analysis.get("alternatives", [])]
    tradeoffs = analysis.get("tradeoffs", [])
    items = []
    for number, (text, kind) in enumerate(zip(choices, actions.of(run)["options"]), 1):
        tradeoff = tradeoffs[number - 1] if number <= len(tradeoffs) else None
        item = {"number": number, "item_id": None, "title": None, "description": text, "text": text, "kind": kind,
                "proposed": None, "status": "recorded", "reason": "", "blockers": [],
                "tradeoffs": [tradeoff] if tradeoff else [],
                "tradeoff": tradeoff, "qualifications": [], "verification": [], "targets": [],
                "button": None, "message": None, "selection": None,
                "tag": OPTION_TAGS.get(kind, "code change" if held else "")}
        if kind == actions.EVALUATE:
            _evaluation(item, number)
        items.append(item)
    return items


def option_note(item):
    """The tooltip beside an option in the conversation: its tradeoffs, the files it may change, its verification and
    the limits of the findings it rests on, from the same item Details shows in full. An older record has only its
    tradeoff."""
    if item["item_id"] is None:
        return item["tradeoff"]
    parts = [("Tradeoffs: " + "; ".join(item["tradeoffs"])) if item["tradeoffs"] else "No tradeoff stated."]
    if item["targets"]:
        parts.append("Files: " + ", ".join(item["targets"]))
    if item["verification"]:
        parts.append("Verification: " + " ".join(item["verification"]))
    if item["qualifications"]:
        parts.append("Limits: " + " ".join(item["qualifications"]))
    return "\n\n".join(parts)


def answer_problem(view):
    """Why an answered analysis cannot be shown, or "". Nothing of a damaged published answer is offered."""
    return published((view or {}).get("run") or {})[1]


def needs_refresh(view):
    """True for an answer recorded before published options, or over a length limit: its options can be discussed, not implemented."""
    run = (view or {}).get("run") or {}
    if long_note(run):
        return contract.refreshable(run)
    return isinstance(run.get("analysis"), dict) and not contract.is_contract(run)


def answer_text(view):
    """(summary, findings, verification) as shown: from the published answer when there is one.

    findings are (number, claim, qualification, evidence, basis); basis is None for an older record.
    """
    run = view["run"]
    snapshot, _ = published(run)
    if snapshot is not None:
        return (snapshot["summary"],
                [(n, f["claim"], f["qualification"], f["evidence"], f["basis"]) for n, f in enumerate(snapshot["findings"], 1)],
                snapshot["verification"] or "No report-wide check was suggested.")
    analysis = run["analysis"]
    return (analysis["summary"],
            [(n, f["claim"], f["qualification"], f["evidence"], f.get("basis")) for n, f in enumerate(analysis["findings"], 1)],
            analysis["verification"])


def long_note(run):
    """That some text of this answer is longer than usual, and is shown whole. "" otherwise."""
    return contract.long_note(published(run)[0], contract.refreshable(run))


def open_items(view):
    """Each open question with its kind. A numbered experiment can be planned, read-only; nothing here is a change."""
    run = view["run"]
    snapshot, problem = published(run)
    if snapshot is not None:
        pairs = [(question["text"], question["effective_action"]) for question in snapshot["open_questions"]]
    elif problem:
        return []
    else:
        pairs = list(zip(run["analysis"].get("open_questions", []), actions.of(run)["open_questions"]))
    items = []
    for number, (text, kind) in enumerate(pairs, 1):
        item = {"number": number, "text": text, "kind": kind, "tag": OPEN_TAGS[kind], "button": None, "message": None}
        experiment = EXPERIMENT.match(text) if kind == actions.EVALUATE else None
        if experiment:
            item.update(button=f"Plan Experiment {int(experiment[1])}",
                        message=f"Analysis only. Turn Experiment {int(experiment[1])} of your last answer into a concrete "
                                "evaluation plan.")
        items.append(item)
    return items


def inline_options(view, items, summary):
    """Keep action controls and held changes in the thread. Full options stay in Details."""
    follow_up = bool(view["run"].get("follow_up"))
    return [item for item in items if item["button"] or item["proposed"] == actions.IMPLEMENT
            or (not follow_up and item["text"] != summary)]


def answer_wording(summary, findings, options, questions):
    """Reference exact repeats across sections while keeping each numbered item and its metadata."""
    seen = {summary: "the answer"}
    for kind, entries in (("finding", [(f[0], f[1]) for f in findings]),
                          ("option", [(o["number"], o["text"]) for o in options]),
                          ("open item", [(q["number"], q["text"]) for q in questions])):
        for number, wording in entries:
            label = f"{kind} {number}"
            earlier = seen.setdefault(wording, label)
            yield (kind, number), wording if earlier == label else f"Same wording as {earlier}."


def offers_change(view):
    """True when at least one option of this answer is offered as a code change."""
    return any(item["kind"] == actions.IMPLEMENT and item["button"] for item in option_actions(view))


def options_hint(view, items):
    """One line under the options when some have no button, saying why and what still works.

    It never advertises implementation for an option that is not one: an option is named as an example only when
    the engine would accept it. An evaluation, evidence to collect, a clarification, a discussion or a proposed
    change that is held back is never offered as "Implement".
    """
    problem = answer_problem(view)
    if problem:
        return problem
    snapshot, _ = published(view["run"])
    if snapshot is None and needs_refresh(view):
        return REFRESH_HINT
    if snapshot["presentation"].get("screenshot"):  # Read-only for good: no option of it is ever offered or taken.
        return SCREENSHOT_HINT
    if contract.overlength(snapshot):
        return contract.NEXT_SHORTER if contract.refreshable(view["run"]) else contract.NEXT_NEW_CHAT
    if not any(finding["counts_as_evidence"] for finding in snapshot["findings"]):
        why = ("Every finding in this answer is an assumption" if snapshot["findings"]
               else "This answer recorded no findings")
        return (why + ", so RockFlow will not start a change from it. Ask what evidence would support one, or describe "
                "the change you want directly.")
    eligible = [item["number"] for item in items if item["kind"] == actions.IMPLEMENT and item["status"] == "eligible"]
    if read_only(view):
        example = 2 if 2 in eligible else eligible[0] if eligible else None
        return ("This was an explanation only, so nothing here changes the code."
                + (f" To go ahead with one, say so, for example “Implement recommendation {example}”." if example else ""))
    if all(item["button"] for item in items):
        return ""
    if any(item["status"] == "suppressed" for item in items):
        return "An option without a button is not offered as a code change: each says why it is held back or what it is."
    return "An option without a button is not offered as a code change: it reads as something to discuss or to find evidence for."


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
    snapshot, problem = published(run or {})
    if snapshot is not None:
        lines.append(f"Published answer: {snapshot['contract_version']}, digest {snapshot['digest'][:12]}")
        lines.append("Option kinds (published): " + ", ".join(
            f"{entry['number']} {contract.by_id(snapshot, entry['item'])['effective_action']}" for entry in snapshot["display"]))
        lines += [f"Option {entry['number']}: item {entry['item']}" for entry in snapshot["display"]]
    elif problem:
        lines.append("Published answer: damaged, not shown")
    elif isinstance((run or {}).get("analysis"), dict):
        kinds = actions.of(run)["options"]
        origin = "recorded" if isinstance(run.get("next_actions"), dict) else "read from the wording, not recorded"
        lines.append("Option kinds (" + origin + ", before published options): "
                     + ", ".join(f"{n} {kind}" for n, kind in enumerate(kinds, 1)))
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
    guard = guarded_by(run)
    if guard:
        lines.append(("Regression test", *guard))
    return lines


def guarded_by(run):
    """(what the tests that came with this change check, or that none guards it; tone), or None when there is nothing to say."""
    record = (run or {}).get("regression_tests") or {}
    rows = record.get("tests") or []
    said = " ".join(row["checks"].rstrip(". ") + "." for row in rows[:3]) + (f" And {len(rows) - 3} more." if len(rows) > 3 else "")
    if record.get("unguarded"):
        return " ".join(filter(None, (record["unguarded"], record.get("why"), said))), "orange"
    if rows and record.get("due") and not any(row["guards"] for row in rows):
        said += " The review did not say whether it would notice this feature breaking."
    return (said, None) if rows else None


def expectation_edit(edit):
    """(location, values) of one protected expectation edit: where it is, and the call with both expected values."""
    return (f"{edit['path']} · line {edit['line']} · {edit['test']}",
            f"{edit['operation']}({edit['input']!r})\nExpected before {edit['old']!r}\nExpected now {edit['new']!r}")


def expectation_evidence(proof):
    """What the isolated runs showed for an approved expectation edit, one line each. Empty when none is recorded."""
    record = (proof or {}).get("protected_expectation")
    if not record:
        return []
    suite, revised = record.get("original_suite") or {}, record.get("revised_assertion")
    codes = suite.get("checks") or {}
    passed = bool(codes) and all(code == 0 for code in codes.values()) and suite.get("status") == "ok"
    lines = [f"Original suite on {str(suite.get('tree'))[:12]} ({', '.join(sorted(codes)) or 'no checks'}): " + (
        f"passed, with {suite.get('test')} passing" if passed else f"did not pass ({suite.get('test')}: {suite.get('status')})")]
    if revised:
        lines.append(f"Revised assertion on the original ({revised['original_tree'][:12]}): returned "
                     f"{revised['original_returned']!r}, expected {revised['expected']!r}")
        lines.append(f"Revised assertion on the candidate ({revised['candidate_tree'][:12]}): returned "
                     f"{revised['candidate_returned']!r}")
    else:
        lines.append("Revised assertion: not observed on both revisions")
    return lines


def test_evolution(proof):
    """One line for each existing test the candidate changes, with what each version returned. Empty when none."""
    lines = []
    for row in ((proof or {}).get("test_evolution") or {}).get("tests", []):
        lines.append(describe(row))
        lines += [f"  original returned {a['original_returned']}, candidate returned {a['candidate_returned']}"
                  for a in row.get("assertions", ()) if "original_returned" in a and "candidate_returned" in a]
    return lines


def approval_notes(run):
    """(replaced, lines, assembled) for a candidate awaiting approval: why it replaces an earlier checked candidate,
    what its checks can show, and whether a before-and-after case was assembled. Shown before the approve button."""
    replaced = run.get("test_review_supersedes")
    note = (f"This replaces the candidate checked earlier ({replaced['tree'][:12]}): {replaced['reason']}. "
            "That approval does not cover this revision.") if replaced else ""
    moved = run.get("rebased_from")
    if moved and not replaced:
        # The target moved under the earlier candidate. What it was approved and checked against is gone.
        if not moved.get("carried"):
            carried = "Its changes did not apply to the new base and were made again. "
        elif run.get("test_review_tree") not in (None, moved["carried"]):
            carried = "Its changes were carried onto the new base and then corrected. "
        else:
            carried = "Its changes were carried onto the new base unchanged. "
        if moved.get("carried") and moved.get("changed_from"):
            carried += "They include what was staged by hand in its checkout. "
        note = (f"The target branch moved since the earlier candidate was built ({moved['base'][:12]} to "
                f"{run['base'][:12]}). " + carried + "The earlier approval and check results were not reused.")
    plan = run.get("evidence_plan")
    return note, evidence_statement(plan), isinstance(plan, dict) and plan.get("status") in ("assembled", "page")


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
        return selection["name"] + (" (Automatic)" if selection["mode"] == "automatic" else "") + (
            f", reviewed by {selection['reviewer']['name']}" if "reviewer" in selection else "")
    choice = view["turn"].get("model_choice")
    if choice:
        return choice["name"] if choice["mode"] == "manual" else "Automatic"
    return run.get("model") or "Project default"


_MODEL_FIELDS = ("api_type", "deployment", "max_output_tokens", "timeout", "context_window")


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


PATCH_STATES = {"none": "No changes", "unavailable": "Exact patch unavailable"}


def summary_rows(view, diff_text, eligibility=None, patch=None):
    """The artifact panel's summary: (id, label, one or two lines). Rows exist only for recorded evidence.

    patch, when given, is Workspace.candidate_patch's reading; its diff_text is that patch's exact diff. A candidate
    equal to its base, or one whose exact patch cannot be read, still has a Changes row that says so.
    """
    run, turn = view.get("run") or {}, view["turn"]
    rows = []
    analysis = run.get("analysis") if run.get("status") == "analyzed" else None
    if analysis and answer_problem(view):
        rows.append(("answer", "Answer", clip(answer_problem(view), 220)))
    elif analysis:
        _, findings, _ = answer_text(view)
        options = option_actions(view)
        rows.append(("answer", "Findings", plural(len(findings), "finding")))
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
    elif patch and patch["state"] in PATCH_STATES:
        rows.append(("changes", "Changes", PATCH_STATES[patch["state"]]))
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
