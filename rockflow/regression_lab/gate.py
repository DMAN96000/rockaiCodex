"""The lab's two moments in a change: before the pilot's approval is offered, and after its run.

Before approval (gate): the candidate's example is run against the unchanged project, today's result is read
and confirmed by running it, and the card states the pair the operator is about to approve: what the project
gives today and what it should give. A run of the unchanged project that shows the example cannot prove
anything is asked again once, by RockFlow itself. What the records and the unchanged project show without
running the candidate becomes one question: an example an accepted change kept that is gone or different, a
target branch that moved, checks that pass a made-up result or already fail, a kept example that says
otherwise, a word in the diff. A second reading of the report can add a question; nothing a model says can
remove one.
After the run (outcome): what the pilot's recorded evidence shows about the new example, every example kept
from earlier requests, and, when switched on, a few rows held back from the implementer.

The lab grants nothing. It never approves a candidate, never accepts one, never edits an example and never
writes under <storage>/runs. On the dashboard's path it refuses, and only refuses: the pilot's approval
message for a candidate it holds back or whose record it cannot read, an approval that is not for the
candidate waiting now, and an approval after the target branch moved. What it finds after the run is shown on
the card and does not change what the pilot allows. A failure of the lab itself is recorded and leaves the
pilot exactly as it is.
"""
import json
import re
import secrets

from .. import conversation as conversations
from ..case_data import literal_cases
from ..core import Stop, lock, now, save
from ..items import held
from ..verification import change_intent
from . import store
from .card import CONFIRMED, lost_how, own_words, plain, token, value
from .evidence import (LIMIT, confirm, examine, example_checks, failure_block, made_up_word, observe, other_side,
                       renamed, run_rows, tripwires, with_examples)
from .reading import ask

# What the lab appends to a request it sends again. The word "Regression" is deliberate: the pilot reads a
# request's bar from its wording, and this word holds every request the lab sends to the fix bar (the same
# example must fail before and pass after). _fresh() refuses to send anything that would be read lower.
MARK = "[Regression check]"
AGAIN, ANYWAY, DISMISS, OTHER, RESEND = "ask_again", "run_anyway", "dismiss", "other", "send_again"
MESSAGE_LIMIT = 8000  # The pilot's bound on one message (rockflow.conversation). A longer request is not sent.
# What a run of the unchanged project, or a comparison with what the operator confirmed, settles by itself.
# An attempt that fails one of these is asked again once per report without the operator.
MEASURED = ("already_passes", "crashes", "raised_elsewhere", "not_run", "unstable", "replaces_a_test",
            "unfamiliar_characters", "differs_from_confirmed", "missing_confirmed")
KEPT_ROWS = 3  # At most this many kept examples are tried with made-up names on a later change.
READINGS = 2  # At most this many examples of one candidate are given a second reading (one model call each).
# The engine's own rule (Engine._advance) for a request that may only touch tests. What the lab adds to a request
# must not switch it on; tests/test_regression_lab.py fails when this copy and the engine's rule drift apart.
TESTS_ONLY = re.compile(r"\b(?:tests?[ -]only|only (?:add|write|modify) tests|do not (?:edit|modify|change) "
                        r"(?:application )?source)\b", re.I)
HELD = ("question", "closed", "waiting_owner", "redirected")
OUTCOME_KINDS = ("kept_broken", "held_out_failed", "comparison_not_live", "record_changed")
APPROVAL = re.compile(r"Run reviewed tests \S+ \S+")  # The shape of the pilot's approval message.
# What running a candidate over the lab's objection gives up, by the kind of objection.
RUN_ANYWAY = {None: "they do not show a before and an after",
              "differs_from_confirmed": "they do not check the result you confirmed",
              "missing_confirmed": "they do not check the result you confirmed",
              "suspicious_change": "a pass may not mean what it says",
              "checks_compare_nothing": "a pass shows nothing",
              "red_baseline": "they pass only if this change also mends a test that already fails",
              "base_moved": "the result cannot be accepted onto the branch as it is now"}


def report_of(run):
    """The operator's own words: the request without anything the lab appended to an earlier attempt."""
    return (run.get("request") or "").split(MARK)[0].strip()


def approval_message(run):
    return f"Run reviewed tests {run['id']} {run.get('test_review_tree')}"


def _latest(workspace, conversation_id):
    conversation = workspace.conversation(conversation_id)
    entry = workspace.project(conversation["project"])
    turns = workspace.turns(conversation_id)
    run = turns[-1]["run"] if turns else None
    return entry, (run if run and "attempts" in run and not entry["error"] else None)


def guard(workspace, conversation_id, message):
    """Refuse what would start the wrong thing: the pilot's approval message for a candidate the lab holds back,
    an approval that is not for the candidate waiting now, and ordinary text typed at a waiting candidate."""
    if not store.enabled(workspace.home) or not isinstance(message, str):
        return
    try:
        entry, run = _latest(workspace, conversation_id)
        waiting = bool(run and run.get("status") == "needs_input" and run.get("test_review_tree"))
        state = store.read(entry["storage"], run["id"]) if waiting else None
        unreadable = waiting and state is None and store.damaged(entry["storage"], run["id"])
    except (Stop, OSError, ValueError, KeyError):
        return
    text = message.strip()
    approves = waiting and text == approval_message(run)
    if APPROVAL.fullmatch(text) and not approves:
        # The pilot would take it as the words of a new request and build a candidate named after them.
        raise Stop("That approval is not for a candidate that is waiting now, so nothing was started. Approve "
                   "from the card of the latest request.", category="regression_lab")
    if not waiting or not own_words(run):
        return  # Nothing is waiting, or the change is one the lab leaves to the pilot.
    gate = (state or {}).get("gate") or {}
    if not unreadable and gate.get("tree") != run["test_review_tree"]:
        return  # The lab never looked at this candidate: everything about it is the pilot's alone.
    if not approves:
        try:
            if conversations.separate(message)[0]:
                return
        except Stop:
            return  # A bare --new: the pilot says what is wrong with it.
        raise Stop("This candidate is waiting for your approval, and nothing can be added to it. To say the "
                   "result you meant, use the box on its card. To ask for something else, start a new request.",
                   category="regression_lab")
    if unreadable:
        # What the lab decided about this candidate cannot be read. It is not taken to have been clear.
        raise Stop("The regression check's record for this candidate cannot be read, so RockFlow cannot tell "
                   "whether the candidate was held. Its checks were not started. Send your request again as a new "
                   "request.", category="regression_lab")
    if gate.get("status") in HELD:
        question = (state or {}).get("question")
        raise Stop("The regression check is holding this candidate, so its checks were not started: "
                   + plain(question["text"] if question else gate.get("why") or "it was set aside on its card.")
                   + " Use the card to go on. The candidate has not run.", category="regression_lab")
    try:
        engine = workspace.engine(entry["id"])
        moved = engine.repository(engine.cfg.repo).resolve(engine.cfg.base) != run["base"]
    except (Stop, OSError, ValueError, KeyError):
        moved = False
    if moved and gate.get("overrode") != "base_moved":
        # It moved after the lab looked. The pilot would run the checks and then refuse the acceptance.
        raise Stop("The target branch changed after this candidate was built, so its checks were not started: the "
                   "result could not be accepted. Send your request again as a new request to build it on the "
                   "branch as it is now.", category="regression_lab")


def snapshot(workspace, conversation_id):
    """(run id, the bytes of the lab's record for the latest run) as they are before the pilot does anything.

    A candidate's checks run the candidate's code, which can write wherever RockFlow can. after_send goes on
    from this copy when the record on disk no longer matches it, and says so.
    """
    try:
        entry, run = _latest(workspace, conversation_id)
        return (run["id"], store.raw(entry["storage"], run["id"])) if run else None
    except (Stop, OSError, ValueError, KeyError):
        return None


def after_send(workspace, conversation_id, retry=True, trusted=None):
    """Look at the latest change run of a conversation once RockFlow has stopped. Never raises.

    Returns a message to send next as a separate request (the lab asking again once, by itself, with what it
    measured), or None. With retry=False it only looks. trusted is snapshot() from before the pilot ran.
    """
    options = store.options(workspace.home)
    if not options["enabled"]:
        return None
    lab = follow = None
    try:
        entry, run = _latest(workspace, conversation_id)
        if not run or not own_words(run):
            return None  # Not a change, or one the lab leaves to the pilot (see card.own_words).
        # Built by the factory the pilot's own requests use, looked up now and not when this module was loaded:
        # a host that gives that factory another runner gives it to the lab's checks too.
        engine = conversations.project(entry["config"], model=options["reading"])
        lab = store.record(engine.cfg.storage, run)
        if trusted and trusted[0] == run["id"] and trusted[1] is not None and (
                store.raw(engine.cfg.storage, run["id"]) != trusted[1]):
            held = json.loads(trusted[1].decode("utf-8"))  # The record as it was before the candidate's code ran.
            lab.state.clear()
            lab.state.update(held, base=run["base"], trigger=run.get("trigger") or {}, changed_during_run=True)
        lab.state.setdefault("conversation", conversation_id)
        lab.state["report"] = report_of(run)
        lab.state.pop("error", None)
        repo = engine.repository(engine.cfg.repo, lab)
        with lock(lab.directory / "lab.lock"), engine.using_model(run.get("model_selection") if options["reading"] else None):
            if run.get("status") == "needs_input" and run.get("test_review_tree"):
                follow = _gate(engine, repo, lab, run, options, retry)
            elif run.get("status") in ("ready", "blocked"):
                _outcome(engine, repo, lab, run, options)
            lab.note("looked", run_status=run.get("status"))
    except Exception as exc:  # The lab must not turn a step the pilot finished into a failure.
        follow = None
        if lab is not None:
            try:
                lab.state["error"] = f"{type(exc).__name__}: {exc}"[:600]
                lab.note("lab_failed", error=lab.state["error"])
            except Exception:  # Whatever kept the record from being written: this function never raises.
                pass
    return follow


# ------------------------------------------------------------------ before approval
def _gate(engine, repo, lab, run, options, retry=True):
    state, tree = lab.state, run["test_review_tree"]
    if (state.get("gate") or {}).get("tree") == tree:
        return None  # This exact candidate was already looked at; an answered question stays answered.
    storage = engine.cfg.storage
    talk = store.conversation(storage, state["conversation"])
    settled = store.report(talk, state["report"])
    plan = run.get("evidence_plan") or {}
    gate = dict(tree=tree, status="clear", code="", why="", examples=[], flags=[], kept=[], lost=[], looked=now(),
                intent=plan.get("intent", "unstated"), required=bool(plan.get("required")),
                held_out=options["held_out"])
    diff = repo.diff(run["base"], tree, complete=True)
    checks = example_checks(engine, run)
    gate["base_moved"] = repo.resolve(engine.cfg.base) != run["base"]
    gate["lost"] += _unregistered(storage, checks)
    for path, check in checks.items():
        gate["flags"] += tripwires(repo, run["base"], tree, check, diff)
        kept, lost = _kept(engine, repo, run, check)
        gate["kept"] += kept
        gate["lost"] += lost
        before_change = (run.get("baseline_checks") or {}).get(check.name) or {}
        mine = {f"{check.case_test_class}.test_{case['id']}" for case in kept}
        gate.setdefault("red", [])
        gate["red"] += sorted(name for name, seen in (before_change.get("unittest_outcomes") or {}).items()
                              if isinstance(seen, dict) and seen.get("status") in ("FAIL", "ERROR") and name not in mine)
        proposed = [dict(id=e["id"], input=e["input"], expected=e["expected"])
                    for e in plan.get("examples", []) if e["file"] == path]
        # One row that has to fail, on the unchanged project: an example with a result made up for this run.
        # A check that reports a pass for it compares nothing, and then no example, new or kept, shows anything.
        subject = (proposed or kept or [None])[-1]
        canary = (subject["input"], subject["expected"] + " " + made_up_word("x")) if subject else None
        canary = canary if canary and len(canary[1]) <= LIMIT else None
        if not proposed:
            if canary:
                gate["canary"] = run_rows(engine, repo, lab, check, run["base"], [canary], "lab_must_fail")[0][0]
            continue
        overlay, before = observe(engine, repo, lab, check, tree)
        found = [examine(check, before, example) for example in proposed]
        tried = confirm(engine, repo, lab, check, overlay, found, [canary] if canary else [])
        gate["canary"] = tried[0] if tried else "unobserved"
        report_text = state["report"] + " ".join(row["input"] + row["expected"] for row in kept)
        known = literal_cases(repo, run["base"], path)
        # The owner's harness turns each example into a test named after it. A name the checks already use for
        # a test that is not an example would make the new example replace that test, not add one.
        tests = set(((run.get("baseline_checks") or {}).get(check.name) or {}).get("unittest_outcomes") or {})
        examples = {row["id"] for row in known}
        for item in found:
            item["original_tree"] = overlay
            if f"{check.case_test_class}.test_{item['id']}" in tests and item["id"] not in examples:
                item.update(code="replaces_a_test", why=(
                    f"The project's checks already have a test named test_{item['id']} that is not an example. "
                    "Recording this example under that name would replace that test instead of adding one."))
            odd = sorted({ch for ch in item["input"] + item["expected"]
                          if not 32 <= ord(ch) < 127 and ch not in report_text})
            if odd:  # A letter from another alphabet reads like the reported steps and is a different input.
                item.update(code="unfamiliar_characters", why=(
                    "The example uses characters that are neither in your report nor in a kept example and can "
                    "look like ordinary ones: " + ", ".join(json.dumps(ch) for ch in odd[:5]) + ". Written out, "
                    "its input is " + json.dumps(item["input"]) + "."))
            if item["input"] in settled["confirmed"]:  # What the operator said outranks any reading.
                item["confirmed"] = settled["confirmed"][item["input"]]
            elif item["code"] == "reproduced" and options["reading"] and sum(
                    1 for seen in gate["examples"] + found if "reading" in seen or "reading_error" in seen) < READINGS:
                try:
                    item["reading"] = ask(engine, lab, state["report"], item, item["today"], known)
                    if item["today"] is None:  # It was shown no result, so it compared none with the report.
                        item["reading"]["shows_reported_problem"] = None
                except Stop as exc:
                    item["reading_error"] = str(exc)[:300]
        gate["examples"] += found
    recorded = {item["input"] for item in gate["examples"]}
    # A result the operator confirmed has to be checked on this candidate. One confirmed for a row that was held
    # back from the change is run again after approval, as a held-back row; any other has to be among the
    # candidate's own examples, where it also stays for next time.
    later = settled.get("held_back", []) if options["held_out"] else []
    gate["missing_confirmed"] = [dict(input=given, expected=result) for given, result in settled["confirmed"].items()
                                 if given not in recorded and given not in later]
    state["gate"] = gate
    state.pop("question", None)
    _settle(state, settled)
    follow = None
    question = state.get("question")
    if retry and question and question["code"] in MEASURED and not settled["asked_again"]:
        # Measured, and this report was not yet asked again: RockFlow asks once by itself.
        decision = dict(question=question["kind"], text=question["text"], key=AGAIN, at=now(), automatic=True,
                        answer="RockFlow asked again by itself, once, with what it measured")
        try:
            follow = _again(state, settled, question)
        except Stop:  # It cannot be sent without lowering the request's bar: the operator sees the question.
            follow = None
        else:
            state.setdefault("decisions", []).append(decision)
            gate["send"] = follow  # Kept until it has been sent: a send that fails must not strand the candidate.
            store.save_conversation(storage, state["conversation"], talk)
    lab.note("gate", status=gate["status"], code=gate["code"], automatic_retry=bool(follow))
    return follow


def _kept(engine, repo, run, check):
    """The examples in the file on the run's base, each with the request it came from when a run record says.

    Also compares the pilot's accepted run records with the file, every time: an example a run added that is
    gone or different, with no decision of the operator's that explains it, is lost. Only the operator's own
    answer makes it explained; until then every candidate is held before approval with that one question.
    """
    path, storage = check.regression_cases, engine.cfg.storage
    known = {key: entry for key, entry in store.origins(storage).items() if key[0] == path}
    decided = store.decisions(storage)
    try:
        current = {row["id"]: row for row in literal_cases(repo, run["base"], path)}
    except Stop:
        current = {}
    rows, lost = [], []
    for row in current.values():
        entry = known.get((path, row["id"])) or {}
        rows.append(dict(file=path, **row, behavior=entry.get("behavior", ""), accepted=entry.get("accepted", ""),
                         report=entry.get("report", "").split(MARK)[0].strip(), run=entry.get("run", "")))
    for (file, name), entry in known.items():
        row = current.get(name)
        now_expected = row["expected"] if row and row["input"] == entry["input"] else None
        if now_expected == entry["expected"]:
            continue
        how = "missing" if not row else "changed" if now_expected is not None else "input_changed"
        mine = [d for d in decided if d.get("file") == file and d.get("id") == name]
        if any(d.get("kind") == "update_kept" and now_expected is not None and d.get("new_expected") == now_expected
               for d in mine):
            continue
        if any(d.get("kind") == "noted_lost" and d.get("now") == now_expected and d.get("state", how) == how
               and d.get("now_input") == (row["input"] if how == "input_changed" else None) for d in mine):
            continue  # The operator said this was on purpose.
        lost.append(dict(file=file, id=name, input=entry["input"], expected=entry["expected"], now=now_expected,
                         state=how, report=entry.get("report", "").split(MARK)[0].strip(),
                         **({"now_input": row["input"]} if how == "input_changed" else {})))
    return rows, lost


def _unregistered(storage, checks):
    """Examples kept by accepted changes whose file the project's mandatory checks no longer read."""
    decided = store.decisions(storage)
    return [dict(file=file, id=name, input=entry["input"], expected=entry["expected"], now=None,
                 state="unregistered", report=entry.get("report", "").split(MARK)[0].strip())
            for (file, name), entry in store.origins(storage).items()
            if file not in checks and not any(d.get("kind") == "noted_lost" and d.get("file") == file
                                              and d.get("id") == name and d.get("now") is None for d in decided)]


def _question(state, kind, text, choices, *, free_text=False, subject=None, code="", ask=""):
    state["question"] = dict(kind=kind, text=text, choices=choices, free_text=free_text, asked=now(),
                             subject=subject or {}, code=code or kind, ask=ask, nonce=secrets.token_hex(8))
    if kind not in OUTCOME_KINDS and state.get("gate") and not (state.get("outcome") or {}).get("signature"):
        state["gate"].update(status="question", code=code or kind, why=text)


def _problem(state, settled, kind, code, why, subject):
    """A candidate that cannot show the change as it stands: ask again once, or run it anyway."""
    choices = [dict(key=ANYWAY, label="Run the checks anyway (" + RUN_ANYWAY.get(kind, RUN_ANYWAY[None]) + ")")]
    ask, free_text = "What should RockFlow do with this attempt?", False
    if settled["asked_again"]:
        why += " RockFlow already asked again once for this report."
        if subject.get("input"):
            ask = (f"After {value(subject['input'])}, what should the result be? Type it and RockFlow tries again "
                   "with your answer, or run the checks anyway.")
            free_text = True
    else:
        choices.insert(0, dict(key=AGAIN, label="Ask RockFlow for a better attempt"))
    _question(state, kind, why, choices, subject=subject, code=code, ask=ask, free_text=free_text)


def _settle(state, settled):
    """Turn what was observed into one of: offer the pilot's approval, or ask the operator one question."""
    gate = state["gate"]
    if gate.get("lost"):
        case = gate["lost"][0]
        what = lost_how(case)
        origin = f" It came from your earlier request: “{case['report']}”" if case.get("report") else ""
        more = f" ({len(gate['lost']) - 1} more like it.)" if len(gate["lost"]) > 1 else ""
        return _question(state, "kept_lost", f"An accepted change kept the example {value(case['id'])} "
                         f"({value(case['input'])} gives {value(case['expected'])}).{origin} It {what}, and RockFlow "
                         f"did not make that change.{more} Until this is settled, a change that brings the old "
                         "problem back would not be noticed. Was it on purpose?",
                         [dict(key="lost_on_purpose", label="Yes, on purpose. Go on without it"),
                          dict(key="stop_until_restored", label="No. Stop here until it is put back")], subject=case)
    if gate.get("base_moved"):
        return _question(state, "base_moved", "The target branch changed after this candidate was built. Its "
                         "checks would be compared with the branch as it was, and the result could not be accepted.",
                         [dict(key=AGAIN, label="Build it again on the branch as it is now"),
                          dict(key=ANYWAY, label="Run the checks anyway (" + RUN_ANYWAY["base_moved"] + ")")])
    if gate.get("canary") == "ok":
        return _question(state, "checks_compare_nothing", "On the unchanged project, the project's checks reported "
                         "a pass for an example whose result was made up for this run and has to be wrong. They "
                         "are not comparing results, so no example, new or kept, can show anything until the "
                         "project's own tests are put right.",
                         [dict(key=ANYWAY, label="Run the checks anyway (" + RUN_ANYWAY["checks_compare_nothing"] + ")")])
    if gate.get("red"):
        names = ", ".join(gate["red"][:3]) + (" and others" if len(gate["red"]) > 3 else "")
        return _question(state, "red_baseline", f"The unchanged project already fails {names}, before any change, "
                         "and that is not one of its examples. RockFlow calls a change verified only when the "
                         "whole check passes, so this one can be verified only if it also mends that.",
                         [dict(key=ANYWAY, label="Run the checks anyway (" + RUN_ANYWAY["red_baseline"] + ")")])
    keeps_behavior = gate["intent"] == "refactor"  # Asked to change nothing: an example that passes is expected.
    for item in gate["examples"]:
        if item["code"] != "reproduced" and not (keeps_behavior and item["code"] == "already_passes"):
            return _problem(state, settled, "unusable_example", item["code"], item["why"], item)
    kept = {(case["file"], case["input"]): case for case in gate["kept"]}
    for item in gate["examples"]:
        case = kept.get((item["file"], item["input"]))
        if case and case["expected"] != item["expected"]:
            origin = f", from your earlier request: “{case['report']}”" if case.get("report") else ""
            return _question(state, "contradicts_kept", f"This change would make {value(item['input'])} give "
                             f"{value(item['expected'])}. A kept example says it gives {value(case['expected'])}{origin}. "
                             "Both cannot hold. Which is right?", _kept_choices(case, item["expected"]),
                             subject=dict(case, wanted=item["expected"]))
    for item in gate["examples"]:
        if "confirmed" in item and item["confirmed"] != item["expected"]:
            return _problem(state, settled, "differs_from_confirmed", "differs_from_confirmed",
                            f"You confirmed that {value(item['input'])} should give {value(item['confirmed'])}, "
                            f"but this candidate's example expects {value(item['expected'])}.", item)
    for pair in gate["missing_confirmed"]:
        return _problem(state, settled, "missing_confirmed", "missing_confirmed",
                        f"You confirmed that {value(pair['input'])} should give {value(pair['expected'])}, but this "
                        "candidate records no example for that input.", dict(pair))
    if gate["flags"]:
        return _problem(state, settled, "suspicious_change", "tripwire", gate["flags"][0], {})
    for item in gate["examples"]:
        reading = item.get("reading")
        if reading is None or "confirmed" in item or item["code"] != "reproduced":
            continue  # No second reading: the pair on the approval card is the question, as it always is.
        shown = f" Today it gives {value(item['today'])}." if item["today"] is not None else ""
        if (reading["shows_reported_problem"] is False and not item.get("operator_says_reproduced")
                and item["today"] is not None):  # Only about a result that was observed and confirmed.
            return _question(state, "not_the_reported_problem", f"For {value(item['input'])} the unchanged project "
                             f"gives {value(item['today'])}. A second reading of your report says that is not the "
                             "problem you described. Is it?", [
                                 dict(key="is_the_problem", label="Yes, that is the problem I reported"),
                                 dict(key=AGAIN, label="No. Ask RockFlow for an example that shows my problem")],
                             subject=item)
        results = [dict(key="result:0", label=value(item["expected"]) + " (what the proposed change does)",
                        value=item["expected"])]
        others = [r for r in [reading["expected"]] + reading["alternatives"] if r is not None and r != item["expected"]]
        for other in dict.fromkeys(others):
            if len(results) < 3:
                results.append(dict(key=f"result:{len(results)}", value=other, label=value(other) + (
                    " (what a second reading of your report expects)" if other == reading["expected"]
                    else " (another way to read your report)")))
        if len(results) > 1:
            return _question(state, "expected_result", f"After {value(item['input'])}, what should the result "
                             "be?" + shown, results, free_text=True, subject=item)
    gate.update(status="clear", why="", code=gate["code"] if gate["code"] == "confirmed_by_operator" else "")
    state.pop("question", None)


def _kept_choices(case, wanted):
    choices = [dict(key="keep_old", label=f"Keep {value(case['expected'])}. This change stays out")]
    if wanted is not None and len(wanted) <= LIMIT:
        choices.append(dict(key="update_kept", value=wanted,
                            label=f"{value(wanted)} is what I want now. The kept example is out of date"))
    return choices


# ------------------------------------------------------------------ the operator's answer
def _correction(state, run):
    """The question that is always open on a candidate waiting for approval: is the result shown the one meant?"""
    gate = state.get("gate") or {}
    if (run.get("status") != "needs_input" or gate.get("tree") != run.get("test_review_tree")
            or gate.get("status") != "clear" or not gate.get("examples")):
        return None
    item = gate["examples"][0]
    return dict(kind="correction", code="correction", free_text=True, choices=[], subject=item,
                text=f"The result shown for {value(item['input'])} is not the one you meant.")


def decide(workspace, conversation_id, key, text=None, *, shown):
    """Record the operator's answer on the regression card of the latest run.

    shown is the token of the card the answer was given on (card["decision"]["token"]): the run and the
    question it showed. An answer from a card that is no longer the latest one, such as a page left open in
    another tab, answers nothing, the way a stale approval or option button starts nothing in the pilot.

    Returns {"send": message or None}: a message the caller sends as the next message (a separate request
    that carries what was decided), or None when the card simply changes. Nothing is recorded when the
    answer is refused.
    """
    if not store.enabled(workspace.home):
        raise Stop("The regression check is not switched on for this dashboard.", category="regression_lab")
    entry, run = _latest(workspace, conversation_id)
    if not run or not own_words(run):
        raise Stop("There is no change here to decide about.", category="regression_lab")
    storage = entry["storage"]
    with lock(store.run_directory(storage, run["id"]) / "lab.lock"):
        lab = store.record(storage, run)
        state = lab.state
        if not shown or shown != token(run, state):
            raise Stop("That card is no longer the latest one, so your answer was not recorded. Answer on the card "
                       "of the latest request.", category="regression_lab")
        if key == RESEND:  # An answer was recorded and the request it composed never started.
            pending = _holder(state).get("send")
            if not pending or _holder(state).get("status" if _holder(state) is state.get("gate") else "decision") != "redirected":
                raise Stop("There is no request waiting to be started.", category="regression_lab")
            lab.note("resent")
            return {"send": pending}
        question = state.get("question") or (_correction(state, run) if key == OTHER else None)
        if not question:
            raise Stop("That question is no longer open.", category="regression_lab")
        choice = next((c for c in question["choices"] if c["key"] == key), None)
        if key == OTHER and question.get("free_text"):
            if not isinstance(text, str) or not text.strip() or len(text) > LIMIT or "`" in text or "\n" in text:
                raise Stop(f"Type the exact result on one line, at most {LIMIT} characters, without backticks.",
                           category="regression_lab")
            choice = dict(key=OTHER, label=value(text.strip()), value=text.strip())
        if choice is None:
            raise Stop("That is not one of the answers to this question.", category="regression_lab")
        talk = store.conversation(storage, state.get("conversation", conversation_id))
        settled = store.report(talk, state["report"])
        subject, send, kind = question.get("subject") or {}, None, question["kind"]
        if kind == "owner_update":  # Checked before it is recorded: the answer is only true once the branch changed.
            _owner_applied(workspace, entry, subject)
            store.add_decision(storage, subject["decision"])  # Only now does it explain the changed example.
        decision = dict(question=kind, text=question["text"], answer=choice["label"], key=key, at=now())
        state.setdefault("decisions", []).append(decision)
        state.pop("question", None)
        if kind == "owner_update":
            _close(state, "redirected", "owner_update")
            send = "--new " + state["report"]  # The operator's own words, unchanged.
        elif key == "keep_old":
            _close(state, "closed", kind, "You kept the earlier behavior, so this change stays out.")
        elif key == "update_kept":
            proposal = _propose(workspace, entry, run, subject, choice["value"], state["report"])
            state["proposal"] = proposal
            _close(state, "waiting_owner", kind)
            _question(state, "owner_update", f"Waiting for {proposal['file']} on {proposal['branch']} to say that "
                      f"{value(subject['input'])} gives {value(proposal['new'])}.",
                      [dict(key="retry_after_owner", label="It is updated. Try this change again")], subject=proposal)
            _close(state, "waiting_owner", kind)  # Asking the follow-up question must not reopen the candidate.
        elif key == DISMISS:
            state["outcome"]["dismissed"] = True
        elif key == "lost_on_purpose":
            for case in state["gate"]["lost"]:
                store.add_decision(storage, dict(kind="noted_lost", file=case["file"], id=case["id"], now=case["now"],
                                                 state=case["state"], now_input=case.get("now_input"),
                                                 run=run["id"], at=now(), by="operator"))
            state["gate"].update(lost=[], explained=state["gate"]["lost"], status="clear", code="", why="")
            _settle(state, settled)
        elif key == "stop_until_restored":
            _close(state, "closed", kind, "You stopped this change until the kept example is put back. RockFlow "
                   "never edits a kept example: the project owner restores it on the target branch, and then you "
                   "send the request again.")
        elif key == "incomplete":
            settled["confirmed"][subject["input"]] = choice["value"]
            if subject["input"] not in settled.setdefault("held_back", []):
                settled["held_back"].append(subject["input"])
            _close(state, "redirected", question["code"])
            send = _fresh(state["report"], settled, "An earlier attempt passed its own example but not this one.")
        elif key == ANYWAY:
            state["gate"].update(status="clear", code="operator_override", why=question["text"],
                                 overrode=question["kind"], given_up=RUN_ANYWAY.get(kind, RUN_ANYWAY[None]))
        elif key == AGAIN:
            send = _again(state, settled, question)
        elif key == "is_the_problem":
            subject["operator_says_reproduced"] = True
            _mark(state, subject)
            _settle(state, settled)
        else:  # A result the operator chose or typed for this input.
            settled["confirmed"][subject["input"]] = choice["value"]
            if choice["value"] == subject.get("expected") and subject.get("code") == "reproduced":
                subject["confirmed"] = choice["value"]
                _mark(state, subject)
                state["gate"]["code"] = "confirmed_by_operator"
                _settle(state, settled)
            else:
                _close(state, "redirected", question["code"])
                send = _fresh(state["report"], settled)
        if send:
            _holder(state)["send"] = send  # Kept so the card can offer it again if the caller never sends it.
        store.save_conversation(storage, state.get("conversation", conversation_id), talk)
        lab.note("decided", **decision)
    return {"send": send}


def _holder(state):
    """Where a decision about this candidate is kept: its outcome once it has run, else its gate."""
    return state["outcome"] if (state.get("outcome") or {}).get("signature") else (state.get("gate") or {})


def _close(state, status, code, why=""):
    """Set this candidate aside. A finished run has no gate left to close; its outcome keeps the decision."""
    if (state.get("outcome") or {}).get("signature"):
        state["outcome"].update(decision=status, decision_why=why)
    elif state.get("gate"):
        state["gate"].update(status=status, code=code, why=why or state["gate"].get("why", ""))


def _again(state, settled, question):
    """Ask for this request again as a separate request that says what was wrong with the last attempt."""
    advice = ("" if question["kind"] == "base_moved" else
              "Leave the tests, the way they run and RockFlow's own files alone, and change only what the request "
              "needs." if question["kind"] in ("suspicious_change", "comparison_not_live", "record_changed") else
              "Record an example that fails on the unchanged project because of what was reported, and change "
              "only what the request needs.")
    message = _fresh(state["report"], settled, "An earlier attempt at this request was not usable. "
                     + plain(question["text"]) + " " + advice)
    settled["asked_again"] += 1
    _close(state, "redirected", question["code"])
    state.pop("question", None)
    return message


def _mark(state, subject):
    """Write the answered example back into the gate, so the next look at it sees the answer."""
    for item in state["gate"]["examples"]:
        if item["id"] == subject.get("id") and item["file"] == subject.get("file"):
            item.update({k: subject[k] for k in ("confirmed", "operator_says_reproduced") if k in subject})


def _fresh(report, settled, note=""):
    """The operator's report again, as a separate request, carrying what was decided since.

    The pilot decides from a request's wording how it is handled: whether the same example must fail before
    and pass after, whether it is only a question, whether it may only touch tests. What the lab adds can hold
    exact inputs and results, which are arbitrary text a model may have written. So they are written as JSON
    strings, which cannot end the sentence they stand in, and the composed request is read back the pilot's
    way before it is sent: it must be held to the fix bar or to the bar of the operator's own words, never to
    a lower one, and it must be routed as the operator's own words are. Raises Stop, having changed nothing,
    when it would not be.
    """
    lines = [f"Confirmed by the operator: for {_quoted(given)}, the result should be {_quoted(result)}."
             for given, result in settled["confirmed"].items()]
    message = report + "\n\n" + MARK + " " + " ".join(([note] if note else []) + lines)
    if len("--new " + message) > MESSAGE_LIMIT:
        raise Stop("RockFlow did not send this on. With what the regression check would add, the request would be "
                   "longer than one message can be. Start a new request that says the result you want in fewer "
                   "words.", category="regression_lab")
    if (change_intent(message) not in ("fix", change_intent(report)) or held(message) != held(report)
            or bool(TESTS_ONLY.search(message)) != bool(TESTS_ONLY.search(report))):
        raise Stop("RockFlow did not send this on. With what the regression check would add, the request would be "
                   "read differently from your own words. Start a new request that says the result you want in "
                   "your own words.", category="regression_lab")
    return "--new " + message


def _quoted(text):
    return json.dumps(str(text), ensure_ascii=False)


def _propose(workspace, entry, run, case, expected, report):
    """Write the exact change to a kept example for the project owner. RockFlow applies nothing itself."""
    engine = workspace.engine(entry["id"])
    repo = engine.repository(engine.cfg.repo)
    storage = engine.cfg.storage
    head = repo.resolve(engine.cfg.base)
    rows = literal_cases(repo, head, case["file"])
    changed = [dict(row, expected=expected) if row["id"] == case["id"] else row for row in rows]
    folder = store.root(storage) / "proposals"
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    tree = with_examples(repo, head, case["file"], changed, folder)
    patch = folder / f"{run['id']}-{case['id']}.patch"
    patch.write_text(repo.diff(head, tree, complete=True), encoding="utf-8")
    decision = dict(kind="update_kept", file=case["file"], id=case["id"], input=case["input"],
                    old_expected=case["expected"], new_expected=expected, run=run["id"], at=now(), report=report,
                    base=head, patch=str(patch))
    save(patch.with_suffix(".json"), decision)
    return dict(patch=str(patch), repo=str(engine.cfg.repo), branch=engine.cfg.base, file=case["file"],
                id=case["id"], input=case["input"], old=case["expected"], new=expected, decision=decision)


def _owner_applied(workspace, entry, proposal):
    engine = workspace.engine(entry["id"])
    repo = engine.repository(engine.cfg.repo)
    try:
        rows = literal_cases(repo, repo.resolve(engine.cfg.base), proposal["file"])
    except Stop:
        rows = []
    row = next((r for r in rows if r["id"] == proposal["id"]), None)
    if not row or row["input"] != proposal["input"] or row["expected"] != proposal["new"]:
        raise Stop(f"{proposal['file']} on {proposal['branch']} still says {plain(value(proposal['input']))} gives "
                   f"{plain(value(row['expected'] if row else 'nothing'))}. The project owner applies the change "
                   f"written at {proposal['patch']} first.", category="regression_lab")


# ------------------------------------------------------------------ after the run
def _attempt(run):
    return next((a for a in reversed(run.get("attempts", [])) if a.get("checks")), None)


def _complete(row):
    return bool(row.get("runner_invoked") and row.get("inventory_complete"))


def _baseline(run, name):
    return ((run.get("baseline_checks") or {}).get(name) or {}).get("literal_outcomes") or {}


def _outcome(engine, repo, lab, run, options):
    state, held_out = lab.state, options["held_out"]
    attempt = _attempt(run)
    signature = [run["status"], run.get("commit") or (attempt or {}).get("tree"), bool(run.get("acceptance"))]
    if (state.get("outcome") or {}).get("signature") == signature:
        return
    out = dict(signature=signature, status=run["status"], commit=run.get("commit", ""), error=run.get("error", ""),
               category=run.get("failure_category", ""), examples=[], kept=[], broken=[], held_out=[], lost=[],
               turned={}, looked=now(), ran=bool(attempt), audit="none" if held_out else "off")
    proven = set(((attempt or {}).get("proof") or {}).get("fail_to_pass", []))
    gate_examples = {(e["file"], e["id"]): e for e in (state.get("gate") or {}).get("examples", [])}
    rows = {row["name"]: row for row in (attempt or {}).get("checks", [])}
    for path, check in example_checks(engine, run).items():
        row = rows.get(check.name) or {}
        seen = row.get("literal_outcomes", {})
        added = (run.get("required_literal_cases") or {}).get(path, [])
        for example in added:
            before = gate_examples.get((path, example["id"]), {})
            got = None
            if seen.get(example["id"]) == "FAIL":
                got = other_side(failure_block(check, row.get("output", ""), example["id"]), example["expected"])
            out["examples"].append(dict(
                file=path, **example, original=before.get("original", "unobserved"), today=before.get("today"),
                candidate=seen.get(example["id"], "not run"), got=got,
                proved=f"{path}::{check.case_test_class}.test_{example['id']}" in proven,
                behavior=(before.get("reading") or {}).get("behavior", "")))
        kept, lost = _kept(engine, repo, run, check)
        out["kept"] += kept
        out["lost"] += lost
        new_ids = {e["id"] for e in added}
        for case in kept:
            status, on_base = seen.get(case["id"]), _baseline(run, check.name).get(case["id"], "unobserved")
            if case["id"] in new_ids or not row:
                continue
            if status != "ok" and _complete(row):
                got = other_side(failure_block(check, row.get("output", ""), case["id"]), case["expected"])
                out["broken"].append(dict(case, candidate=status or "not run", got=got, on_base=on_base))
            elif status == "ok" and on_base == "FAIL" and not any(gone["id"] == case["id"] for gone in lost):
                # Failed on the base, passes with the change. Not counted for a kept example that was changed
                # outside RockFlow: turning a rewritten example green shows nothing about the accepted one.
                out["turned"][case["id"]] = True
        if held_out and run["status"] == "ready" and run.get("commit") and not run.get("acceptance"):
            if repo.resolve(engine.cfg.base) != run["base"]:
                # The rule these runs rely on is the pilot's for a follow-up of a verified candidate, and the
                # pilot starts no follow-up once the configured base has moved.
                out["audit"], out["audit_why"] = "not_run", (
                    f"{engine.cfg.base} moved after this candidate was verified, so nothing more was run on it.")
            else:
                out["held_out"] += _held_out(engine, repo, lab, run, check, state, added, kept)
    if held_out and out["held_out"]:
        verdicts = {row["verdict"] for row in out["held_out"]}
        out["audit"] = next(v for v in ("not_live", "fails", "not_run", "holds") if v in verdicts)
    out["held_at_approval"] = (state.get("gate") or {}).get("status") in HELD and (
        (state.get("gate") or {}).get("why") or "the regression check had set this candidate aside")
    state["outcome"] = out
    state.pop("question", None)
    regressed = [case for case in out["broken"] if case["on_base"] == "ok"]
    if state.pop("changed_during_run", None):
        out["record_changed"] = True
        _finding(state, "record_changed", "The regression check's record for this run was changed on disk while "
                 "the candidate's checks ran. RockFlow went on from the copy it held from before they ran. A "
                 "change that edits RockFlow's own records is not one to accept.",
                 [dict(key=AGAIN, label="Ask RockFlow for a better attempt"),
                  dict(key=DISMISS, label="Leave it. I will judge the change myself")])
    elif regressed:
        case = regressed[0]
        shown = f"gives {value(case['got'])} instead of {value(case['expected'])}" if case["got"] is not None else (
            f"no longer gives {value(case['expected'])}")
        origin = ("That example was kept from an earlier request." if case.get("report") else
                  "That example is in the project's example file.")
        _question(state, "kept_broken", f"With this change, {value(case['input'])} {shown}. {origin} Which is "
                  "right?", _kept_choices(case, case["got"]), subject=case)
    elif out["audit"] == "not_live":
        row = next(r for r in out["held_out"] if r["verdict"] == "not_live")
        said = "reported a pass" if row["candidate"] == "ok" else f"did not report a failure (it was {row['candidate']})"
        _finding(state, "comparison_not_live", f"With this change, the checks {said} for a "
                 f"result that has to be wrong: {value(row['input'])} giving {value(row['expected'])}, which is "
                 f"{row['source']}. The checks are not comparing results for this change, so its pass shows "
                 "nothing.", [dict(key=AGAIN, label="Ask RockFlow for a better attempt"),
                              dict(key=DISMISS, label="Leave it. I will judge the change myself")], subject=row)
    elif out["audit"] == "fails":
        row = next(r for r in out["held_out"] if r["verdict"] == "fails")
        got = f"gives {value(row['got'])}" if row["got"] is not None else "does not give that"
        choices = [dict(key="incomplete", value=row["expected"],
                        label=f"{value(row['expected'])} is right. The change is incomplete, ask again")]
        if row["source"] != CONFIRMED:  # A result the operator confirmed is never offered to be ignored.
            choices.append(dict(key=DISMISS, label="The change is right. Ignore this input"))
        own = "The change passes its own example" if out["examples"] else "The kept examples still pass"
        _finding(state, "held_out_failed", f"{own}, but {value(row['input'])} {got}, "
                 f"where {row['source']} expects {value(row['expected'])}.", choices, subject=row)
    lab.note("outcome", status=out["status"], broken=len(out["broken"]), audit=out["audit"])


def _finding(state, kind, text, choices, subject=None):
    """Something the lab found about a candidate that ran. It is asked about once and stays on the card after
    the question is answered, whatever the answer and whether or not the candidate is accepted."""
    state["outcome"]["finding"] = dict(kind=kind, text=text)
    _question(state, kind, text, choices, subject=subject)



def _held_out(engine, repo, lab, run, check, state, added, kept):
    """Rows the implementer was never shown, run on the unchanged project and on the approved candidate.

    Must fail with the change: the recorded input giving what the project gave before the change, the same
    with made-up names, and a row that stands alone with a result no project gives. A check that reports a
    pass for those is not comparing anything. Must pass with the change: the recorded example with made-up
    names (no model involved) and inputs a second reading proposed, each used only if it fails on the unchanged
    project; kept examples with made-up names, each used only if it passes there; and results the operator
    confirmed, whatever the unchanged project gives.

    The two groups run in separate trees, so code that looks up answers in the example file cannot satisfy
    both. The candidate runs use the rule the pilot applies to a follow-up change: literal examples appended
    to an approved, verified candidate need no new approval. The engine decides; a refusal is reported.
    """
    path = check.regression_cases
    recorded = {example["input"] for example in added}
    gate = {e["id"]: e for e in (state.get("gate") or {}).get("examples", []) if e["file"] == path}
    must_pass, must_fail = [], []
    for example in added:
        seen = gate.get(example["id"]) or {}
        if seen.get("today_confirmed"):
            must_fail.append(dict(input=example["input"], expected=seen["today"],
                                  source="what the project gave before the change"))
            copy = renamed(example, seen["today"])
            if copy:
                must_pass.append(dict(input=copy["input"], expected=copy["expected"], twin=copy["today"], needs="FAIL",
                                      source="the same example with made-up names"))
            alone = renamed(example, seen["today"])  # Other made-up names: the only row for its input.
            made_up = (alone["expected"] + " " + made_up_word("x")) if alone else ""
            if alone and alone["input"] != (copy or {}).get("input") and len(made_up) <= LIMIT:
                must_fail.append(dict(input=alone["input"], expected=made_up, alone=True,
                                      source="a result made up for this run, which no project gives"))
        for row in (seen.get("reading") or {}).get("variations", []):
            if row["input"] not in recorded and row["input"] not in [r["input"] for r in must_pass]:
                must_pass.append(dict(row, needs="FAIL", source="a second reading of your report"))
    new_ids = {example["id"] for example in added}
    passing = [case for case in kept if case["file"] == path and case["id"] not in new_ids
               and _baseline(run, check.name).get(case["id"]) == "ok"]
    for case in passing[-KEPT_ROWS:]:  # The latest kept examples: a later change must not fit only their words.
        copy = renamed(case, case["expected"])
        if copy and copy["input"] not in recorded:
            must_pass.append(dict(input=copy["input"], expected=copy["expected"], needs="ok",
                                  source="a kept example with made-up names"))
    talk = store.conversation(engine.cfg.storage, state["conversation"])
    for given, result in store.report(talk, state["report"])["confirmed"].items():
        if given not in recorded and len(given) <= LIMIT:
            must_pass = [r for r in must_pass if r["input"] != given] + [
                dict(input=given, expected=result, needs=None, source=CONFIRMED)]
    # 1. On the unchanged project: what each row needs there, and a renamed row's old result has to pass.
    pairs = [(r["input"], r["expected"]) for r in must_pass] + [(r["input"], r["twin"]) for r in must_pass if "twin" in r]
    statuses, _, _ = run_rows(engine, repo, lab, check, run["base"], pairs, "lab_held_out")
    twins = iter(statuses[len(must_pass):])
    usable = []
    for row, status in zip(must_pass, statuses):
        row["original"] = status
        twin = next(twins) if "twin" in row else "ok"
        if row["needs"] in (None, status) and twin == "ok":
            usable.append(row)
            if "twin" in row:
                must_fail.append(dict(input=row["input"], expected=row["twin"],
                                      source="what the project gave before the change, with made-up names"))
    # 2. On the approved candidate, as a follow-up of this run would be permitted. This record holds no approval:
    #    the engine permits these trees only because they are the verified candidate plus appended examples.
    child = store.Record(lab.directory / "held-out", {"lab": 1, "base": run["commit"], "trigger": {
        "prior_change": {"id": run["id"], "configured_base": run["base"]}}})
    child.directory.mkdir(mode=0o700, exist_ok=True)
    child_repo = engine.repository(engine.cfg.repo, child)
    found = []
    passes = {example["input"]: "ok" for example in added}  # The run is ready: its own examples pass.
    for rows, wanted, prefix in ((usable, "ok", "lab_held_out"), (must_fail, "FAIL", "lab_must_fail")):
        statuses, result, names = run_rows(engine, child_repo, child, check, run["commit"],
                                           [(r["input"], r["expected"]) for r in rows], prefix)
        for row, status, name in zip(rows, statuses, names):
            got = other_side(failure_block(check, result.get("output", ""), name), row["expected"]) if status == "FAIL" else None
            if status == wanted:
                verdict = "holds"
            elif status == "not run" and (not result.get("runner_invoked") or result.get("code") is None):
                verdict = "not_run"  # The engine or the runner refused; nothing was observed either way.
            elif wanted == "ok":
                verdict = "fails"
            elif row.get("alone") or passes.get(row["input"]) == "ok":
                verdict = "not_live"  # A made-up result, or the right and the old result for one input, both pass.
            else:
                verdict = "unchanged"  # The old result still comes out: the same finding as the row that must pass.
            if wanted == "ok":
                passes[row["input"]] = status
            found.append(dict(input=row["input"], expected=row["expected"], source=row["source"],
                              must="pass" if wanted == "ok" else "fail", original=row.get("original", "FAIL"),
                              candidate=status, got=got, verdict=verdict,
                              why=(result.get("error") or "")[:300] if verdict == "not_run" else ""))
    return found
