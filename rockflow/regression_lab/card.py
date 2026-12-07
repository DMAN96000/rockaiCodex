"""One compact card for a change: what was checked, whether it failed before and passes after, whether it
runs next time, and what the operator has to decide. Pure: built from the run record and the lab's record.

build() returns None when the lab has nothing to say about a run, and the page stays the pilot's.
Exact inputs and results are marked with value(); plain() shows them in backticks and markdown() as code.
"""
import re

_LINE_END = re.compile("[\r\n\x0b\x0c\x1c\x1d\x1e\x85\u2028\u2029]")
ROWS = ("Behavior checked", "Failed before, passes after?", "Runs next time?", "Your decision")
WHILE = ", for as long as that file and that check are left in place"  # RockFlow cannot promise more.
CONFIRMED = "what you confirmed"  # The source of a row the operator gave the result for; the model was told it.


def value(text):
    """Mark an exact input or result inside a sentence."""
    return "\x01" + ("" if text is None else str(text)) + "\x02"


def plain(text):
    return str(text).replace("\x01", "`").replace("\x02", "`")


def markdown(text, escape):
    """Sentences escaped by the page's own function, exact values as code spans that cannot be broken out of."""
    parts = re.split("\x01([^\x02]*)\x02", str(text))
    out = []
    for index, part in enumerate(parts):
        if index % 2 == 0:
            out.append(escape(part))
        else:
            fence = "`" * (max((len(run) for run in re.findall("`+", part)), default=0) + 1)
            pad = " " if part.startswith("`") or part.endswith("`") or not part.strip() else ""
            # Any line ending, not only "\n": a blank line ends a code span and frees what follows it.
            out.append(fence + pad + _LINE_END.sub(" ", part) + pad + fence)
    return "".join(out)


def own_words(run):
    """True for a change asked for in the operator's own words alone.

    A selected option, a revision of an earlier candidate and a scheduled repair carry more than their words
    (the engine keeps it as the run's trigger): the option's limits, the candidate built on. A request the lab
    sent again would lose that, so the lab leaves such a change to the pilot and says so.
    """
    return not (set(run.get("trigger") or {}) - {"retry_of"})


def token(run, lab):
    """What an answer given on a card is bound to: the run, and the question or the candidate the card showed."""
    question = (lab or {}).get("question") or {}
    return f"{run.get('id', '')}:" + (question.get("nonce") or run.get("test_review_tree") or run.get("commit") or "")


def lost_how(case):
    """How a kept example now differs from what an accepted change recorded for it."""
    if case["state"] == "missing":
        return f"is no longer in {case['file']}"
    if case["state"] == "unregistered":
        return f"is in {case['file']}, which the project's checks no longer read"
    if case["state"] == "input_changed":
        return f"now runs {value(case.get('now_input'))} instead of {value(case['input'])}"
    return f"now expects {value(case['now'])} instead of {value(case['expected'])}"


def _count(number, one, many=None):
    return f"{number} {one if number == 1 else (many or one + 's')}"


def _behavior(example):
    """The exact example first: it is what was checked. A reading's sentence is added as what it is."""
    exact = f"{value(example['input'])} should give {value(example['expected'])}."
    if "confirmed" in example and example["confirmed"] == example["expected"]:
        exact += " You confirmed this result."
    told = (example.get("reading") or {}).get("behavior") or example.get("behavior") or ""
    return exact + (" A second reading of your report puts it as: " + told.rstrip(".") + "." if told else "")


def _kept_line(kept):
    if not kept:
        return "Nothing is kept for this project yet."
    return f"{_count(len(kept), 'kept example')} " + ("runs" if len(kept) == 1 else "run") + " with it."


def build(run, lab, branch="the target branch", damaged=False, latest=False):
    """The card for one run. latest says this run is the conversation's last: nothing was started after it."""
    card = _build(run, lab, branch, damaged, latest)
    if card and card.get("decision"):
        card["decision"]["token"] = token(run, lab)
    return card


def _build(run, lab, branch, damaged, latest):
    if not run or "attempts" not in run:
        return None
    waiting = run.get("status") == "needs_input" and bool(run.get("test_review_tree"))
    if not own_words(run) and (waiting or run.get("status") in ("ready", "blocked")):
        return dict(tone="gray", headline="The regression check does not follow this change", approval=True,
                    decision=None, rows=[
                        (ROWS[0], "Not established."), (ROWS[1], "Not established by the regression check."),
                        (ROWS[2], "Kept examples run with the project's checks, as they do on every change."),
                        (ROWS[3], "RockFlow's own checks, approvals and acceptance are unaffected and continue below.")],
                    details=[("Why", "This change came from a selected option, a revision of an earlier candidate or "
                                     "a scheduled repair. The regression check follows only a request typed in your "
                                     "own words: asking again by itself would lose what such a change is bound to.")])
    if damaged and not lab:
        # What the lab decided cannot be read. A waiting candidate is not taken to have been clear.
        return dict(tone="red", headline="The regression check's record for this run cannot be read", approval=not waiting,
                    decision=None, rows=[
                        (ROWS[0], "Not known: the record is damaged."),
                        (ROWS[1], "Not known from the regression check." + (" The candidate has not run." if waiting else "")),
                        (ROWS[2], "Not known."),
                        (ROWS[3], "Send your request again as a new request. RockFlow cannot tell whether this "
                                  "candidate was held, so it does not offer to run it from here." if waiting else
                                  "RockFlow's own checks and acceptance are unaffected and continue below.")],
                    details=[("Why", "The regression check wrote a record for this run and it is no longer readable. "
                                     "It is not treated as a run the check never looked at.")])
    if not lab:
        if not waiting and run.get("status") not in ("ready", "blocked"):
            return None
        return dict(tone="gray", headline="The regression check did not look at this run", approval=True,
                    decision=None, rows=[
                        (ROWS[0], "Not established."), (ROWS[1], "Not established by the regression check."),
                        (ROWS[2], "Not established."),
                        (ROWS[3], "RockFlow's own checks, approvals and acceptance are unaffected and continue below.")],
                    details=[("Why", "This run did not go through this dashboard with the regression check on: it was "
                                     "started or approved another way, or before the check was switched on.")])
    gate, out = lab.get("gate") or {}, lab.get("outcome") or {}
    question = lab.get("question")
    if lab.get("error") and not (gate or out):
        return dict(tone="gray", headline="The regression check could not finish", approval=True, decision=None, rows=[
            (ROWS[0], "Not established."), (ROWS[1], "Not established."), (ROWS[2], "Not established."),
            (ROWS[3], "RockFlow's own checks, approvals and acceptance are unaffected and continue below.")],
            details=[("What went wrong", lab["error"])])
    if waiting and gate.get("tree") == run["test_review_tree"]:
        card = _before(run, lab, gate, question, latest)
    elif out and run.get("status") in ("ready", "blocked") and out.get("commit") != run.get("commit", ""):
        # The lab looked at one candidate and the run's record now names another.
        card = dict(tone="red", headline="Do not accept: this run's record no longer names the candidate that was checked",
                    approval=True, decision=None, rows=[
                        (ROWS[0], "Not known for the candidate named now."),
                        (ROWS[1], f"Not for this one. The regression check looked at {out.get('commit', '')[:12] or 'no commit'}; "
                                  f"the run's record now names {run.get('commit', '')[:12] or 'no commit'}."),
                        (ROWS[2], "Not known."),
                        (ROWS[3], "Leave it, and send your request again as a new request.")])
    elif out and run.get("status") in ("ready", "blocked"):
        card = _after(run, lab, gate, out, question, branch, latest)
    elif gate and run.get("status") in ("ready", "blocked"):
        # The candidate's checks were started another way than through this dashboard, after the lab looked.
        first = (gate.get("examples") or [None])[0]
        held = gate.get("status") in ("question", "closed", "waiting_owner", "redirected")
        card = dict(tone="orange" if held else "gray", approval=True, decision=None,
                    headline="This candidate ran while the regression check was holding it" if held else
                             "The regression check did not look at this result",
                    rows=[(ROWS[0], ("Not settled. Proposed: " if held else "") + _behavior(first) if first else "Not established."),
                          (ROWS[1], "Not established by the regression check: the candidate's checks were started "
                                    "another way than from its card." + (
                                        " What it was holding the candidate for was never answered: "
                                        + (question["text"] if question else gate.get("why") or "it was set aside.")
                                        if held else "")),
                          (ROWS[2], "Not established."),
                          (ROWS[3], "RockFlow's own result and acceptance are below, unaffected. Read them with "
                                    "the line above in mind." if held else
                                    "RockFlow's own result and acceptance are below, unaffected.")])
    else:
        return None
    lost = out.get("lost") or []
    if lost and card["rows"][0][0] == ROWS[0]:
        # Before approval the card's one question is about these. A run that went ahead anyway keeps them in view.
        name, said = card["rows"][2]
        card["rows"][2] = (name, said + f" {_count(len(lost), 'example')} kept by an earlier accepted change "
                           + ("is" if len(lost) == 1 else "are") + " not in the file as accepted any more.")
        card["rows"].append(("Attention", " ".join(
            f"The kept example {value(case['id'])} {lost_how(case)}, and no decision of yours explains that."
            for case in lost[:3])))
    card["details"] = _details(lab, gate, out)
    return card


def _given_up(gate):
    """What a run over the lab's objection does not show, in the words of the choice the operator made."""
    return gate.get("given_up") or "they do not show a before and an after"


def _decision(question):
    return dict(text=question.get("ask") or question["text"], free_text=bool(question.get("free_text")),
                optional=False, label="Or type the exact result",
                choices=[dict(key=c["key"], label=c["label"]) for c in question["choices"]])


def _unsent(send):
    """The decision on a card whose answer started nothing: the request it composed can still be sent."""
    return dict(text="The new request was composed and not started. Start it now.", free_text=False, optional=False,
                label="", choices=[dict(key="send_again", label="Start the new request now")]) if send else None


def _before(run, lab, gate, question, latest=False):
    examples, kept = gate.get("examples", []), gate.get("kept", [])
    first = examples[0] if examples else None
    stored = (f"Yes, once the change is accepted: it is stored in {first['file']}, which the project's mandatory "
              "check runs on every change" + WHILE + ". " + _kept_line(kept)) if first else None
    extra = (" Approving also lets RockFlow run this same candidate on a few more examples that it keeps from "
             "the model.") if gate.get("held_out") else ""
    if gate["status"] == "redirected" and latest and gate.get("send"):
        # The answer was recorded and the request it composed never started: nothing came after this run.
        return dict(tone="orange", headline="Your answer is recorded, but the new request has not started",
                    approval=False, decision=_unsent(gate["send"]), rows=[
                        (ROWS[0], _behavior(first) if first else "Nothing new."),
                        (ROWS[1], "Nothing ran for this candidate."), (ROWS[2], "Nothing from this candidate is kept."),
                        (ROWS[3], "Start the new request now. This candidate stays set aside.")])
    if gate["status"] == "redirected":
        automatic = any(d.get("automatic") for d in lab.get("decisions", []))
        return dict(tone="gray", headline="Replaced by a new attempt", approval=False, decision=None, rows=[
            (ROWS[0], _behavior(first) if first else "Nothing new."),
            (ROWS[1], "No. " + gate["why"] if gate.get("why") and automatic else "Nothing ran for this candidate."),
            (ROWS[2], "Nothing from this candidate is kept."),
            (ROWS[3], "None. RockFlow asked again by itself, once, with what it measured. The new attempt is below."
             if automatic else "None here. Your answer started a new request, below.")])
    if gate["status"] == "closed":
        return dict(tone="gray", headline="Stopped by your decision", approval=False, decision=None, rows=[
            (ROWS[0], _behavior(first) if first else "Nothing new."),
            (ROWS[1], "Nothing ran for this candidate."), (ROWS[2], "The kept examples stay as they are."),
            (ROWS[3], gate.get("why") or "You set this change aside.")])
    if gate["status"] == "waiting_owner" and lab.get("proposal"):
        return _waiting(lab, question, first)
    if gate["status"] == "question" and question:
        today = (f"The unchanged project fails the proposed example: it gives {value(first['today'])}. "
                 if first and first.get("today") is not None else "")
        if question["kind"] in ("unusable_example", "differs_from_confirmed", "missing_confirmed"):
            before = "No. " + question["text"]
        elif question["kind"] in ("suspicious_change", "base_moved", "checks_compare_nothing", "red_baseline"):
            before = "Not as it stands. " + question["text"]
        else:
            before = "Not yet. " + today + "Nothing has run on the change."
        return dict(tone="orange", headline="One question before this change is checked", approval=False,
                    decision=_decision(question), rows=[
                        (ROWS[0], "Not settled yet. Proposed: " + _behavior(first) if first else "Nothing new."),
                        (ROWS[1], before), (ROWS[2], "Nothing is kept until this is settled."),
                        (ROWS[3], question.get("ask") or question["text"])])
    if gate.get("code") == "operator_override":
        return dict(tone="orange", headline="The checks can run, but " + _given_up(gate), approval=True,
                    decision=None, rows=[
                        (ROWS[0], _behavior(first) if first else "Nothing new."),
                        (ROWS[1], "No. " + gate["why"]),
                        (ROWS[2], stored or _kept_line(kept)),
                        (ROWS[3], "You chose to run the checks anyway. Approve below, or start a new request." + extra)])
    if not first:
        return dict(tone="gray", headline="No example covers this change", approval=True, decision=None, rows=[
            (ROWS[0], "Nothing new. " + (f"{_count(len(kept), 'kept example')} will run on this change."
                                         if kept else "The project keeps no examples yet.")),
            (ROWS[1], "No. This change records no example, so nothing will show a before and an after."),
            (ROWS[2], "Kept examples run now and on every later change." if kept else "Nothing to run."),
            (ROWS[3], "Approve running this candidate's checks, below. Accepting it is a separate decision." + extra)])
    more = f" ({_count(len(examples) - 1, 'more example')} with it.)" if len(examples) > 1 else ""
    if first["code"] != "reproduced":  # A request to change no behavior: the example records what must stay.
        return dict(tone="gray", headline="This example records what must stay the same", approval=True,
                    decision=None, rows=[
                        (ROWS[0], _behavior(first) + more),
                        (ROWS[1], "Not expected to. The request asks for no change in behavior, and the example "
                                  "passes on the unchanged project. It has to pass with the change too."),
                        (ROWS[2], stored),
                        (ROWS[3], "Approve running this candidate's checks, below. Accepting is a separate decision."
                                  + extra)])
    shown = f"The unchanged project gives {value(first['today'])} and fails this example. " if first.get("today") is not None else (
        "The unchanged project fails this example at its comparison of the result. ")
    # "Your problem" only when something compared the failure with the report: a second reading, or the operator.
    compared = ((first.get("reading") or {}).get("shows_reported_problem") is True or "confirmed" in first
                or first.get("operator_says_reproduced"))
    headline = ("This example fails on the unchanged project, as it should" if gate.get("intent") != "fix" else
                "This example shows your problem on the unchanged project" if compared else
                "This example fails on the unchanged project")
    asks = (f"Is {value(first['expected'])} the result you want" + (
        f", instead of today's {value(first['today'])}" if first.get("today") is not None else "") + "? If yes, "
        "approve running this candidate's checks, below. Accepting the change is a separate decision once you "
        "have seen the result." + extra)
    return dict(tone="orange", headline=headline, approval=True,
                decision=dict(text=asks, choices=[], free_text=True, optional=True,
                              label="Not what you meant? Type the exact result you want"),
                rows=[(ROWS[0], _behavior(first) + more),
                      (ROWS[1], "Before: yes. " + shown + "After: not run yet. The change's checks wait for your approval."),
                      (ROWS[2], stored), (ROWS[3], asks)])


def _after(run, lab, gate, out, question, branch, latest=False):
    examples, kept, broken = out.get("examples", []), out.get("kept", []), out.get("broken", [])
    held = out.get("held_out", [])
    first = examples[0] if examples else None
    gate_first = next((e for e in gate.get("examples", []) if first and e["id"] == first["id"]), None) or first
    accepted = run.get("acceptance")
    word = "Fix" if gate.get("intent") == "fix" else "Change"
    target = (accepted or {}).get("branch", "").replace("refs/heads/", "") or branch
    regressed = [case for case in broken if case.get("on_base") == "ok"]
    if regressed:
        case = regressed[0]
        told = (case.get("behavior") or "").rstrip(".")
        behavior = (told + ". Kept as: " if told else "Kept example: ") + f"{value(case['input'])} gives {value(case['expected'])}."
        if case.get("report"):
            behavior += f" It came from your earlier request: “{case['report']}”"
        got = f"gives {value(case['got'])} instead" if case.get("got") is not None else "no longer gives that"
        # "A problem that was fixed" only when an accepted run's record says where the example came from.
        decision, tone, headline = None, "red", ("Blocked: this change brings back a problem that was fixed"
                                                 if case.get("report") else
                                                 "Blocked: this change breaks an example the project keeps")
        if question and question["kind"] == "kept_broken":
            mine, decision = question["text"], _decision(question)
        elif out.get("decision") == "waiting_owner" and lab.get("proposal"):
            waiting = _waiting(lab, question, None)
            headline, tone, mine, decision = waiting["headline"], waiting["tone"], waiting["rows"][3][1], waiting["decision"]
        elif out.get("decision") == "redirected" and latest and out.get("send"):
            mine, decision = "The kept example was updated. The new request has not started: start it now.", _unsent(out["send"])
        elif out.get("decision") == "redirected":
            mine = "None here. The kept example was updated and a new request was started, below."
        else:
            mine = "You kept the earlier behavior. Nothing more to do: this change stays out."
        return dict(tone=tone, headline=headline, approval=False, decision=decision, rows=[
            (ROWS[0], behavior),
            (ROWS[1], f"It passes on {target} and fails with this change: the change {got}."),
            (ROWS[2], f"Yes. It ran now, and it is why this change stopped. Nothing reached {target}."),
            (ROWS[3], mine)])
    if out["status"] == "blocked":
        stopped = out.get("error") or "The run stopped before a before and an after were both seen."
        if first and all(e.get("proved") and e.get("candidate") == "ok" for e in examples):
            # The pilot counted the example as failing before and passing after, and stopped for something else.
            return dict(tone="orange", headline="Stopped by RockFlow after the example passed", approval=False,
                        decision=None, rows=[
                (ROWS[0], _behavior(gate_first)),
                (ROWS[1], "Yes, for the recorded example: it failed on the unchanged project and passes with the "
                          "change. RockFlow stopped this candidate for another reason: " + stopped),
                (ROWS[2], f"Nothing new is kept. Nothing reached {target}."),
                (ROWS[3], "None on this card. What RockFlow stopped for, and how to go on, is below.")])
        if first and first.get("candidate") == "FAIL" and first.get("got") is not None:
            before = (f"No. Before: fails ({value(first['today'])}). " if first.get("today") is not None else "No. ") + (
                f"After: the change gives {value(first['got'])} instead of {value(first['expected'])}.")
        elif out.get("ran"):
            before = "No. The change's checks ran and RockFlow stopped: " + stopped
        else:
            before = "No. RockFlow stopped before the change's checks ran: " + stopped
        return dict(tone="red", headline=f"Blocked: the {word.lower()} was not demonstrated", approval=False,
                    decision=None, rows=[
            (ROWS[0], _behavior(gate_first) if gate_first else "Nothing new."),
            (ROWS[1], before),
            (ROWS[2], f"Nothing new is kept. Nothing reached {target}."),
            (ROWS[3], "None. Describe the problem again in a new request if you still want the fix.")])
    passing = [row for row in held if row["must"] == "pass" and row["verdict"] == "holds"]
    told = [row for row in passing if row["source"] == CONFIRMED]
    stay = [row for row in passing if row["source"] != CONFIRMED and row.get("original") == "ok"]
    passing = [row for row in passing if row["source"] != CONFIRMED and row.get("original") != "ok"]
    rejected = [row for row in held if row["must"] == "fail" and row["verdict"] == "holds"]
    extra = ""
    if out.get("audit") == "holds":
        parts = []
        if passing:
            parts.append(f"{_count(len(passing), 'more input')} "
                         + ("also fails before and passes after" if len(passing) == 1 else "also fail before and pass after"))
        if stay:
            parts.append(f"{_count(len(stay), 'kept example')} still "
                         + ("passes" if len(stay) == 1 else "pass") + " with made-up names")
        if rejected:
            parts.append(f"{_count(len(rejected), 'deliberately wrong result')} "
                         + ("is" if len(rejected) == 1 else "are") + " rejected")
        extra = " Held back from the change: " + ", ".join(parts[:-1]) + (", and " if len(parts) > 1 else "") + parts[-1] + "." if parts else ""
        for row in told:
            extra += f" The result you confirmed for {value(row['input'])} holds too."
    elif out.get("audit") == "not_run":
        extra = " Rows held back from the change could not be run, so this rests on the recorded example alone."
    old_fixed = [case for case in broken if case.get("on_base") != "ok"]
    if first and all(e.get("proved") for e in examples):
        before = (f"Yes. The same example failed on the unchanged project ({value(first['today'])}) and passes with the "
                  "change." if first.get("today") is not None else
                  "Yes. The same example failed on the unchanged project and passes with the change.") + extra + (
                  " Not shown by this: inputs that were not run, or behavior outside the project's checks.")
        tone, headline = "green", f"{word} demonstrated and kept" if accepted else f"{word} demonstrated"
    elif first:
        before = (f"No. On the unchanged project the example was {first.get('original', 'unobserved')}; with the change "
                  f"it is {first.get('candidate', 'not run')}. That is not a failure followed by a pass.")
        tone, headline = "orange", "Change ready, but no before and after was shown"
    else:
        turned = [c for c in kept if (out.get("turned") or {}).get(c["id"])]
        before = (f"Yes, for {_count(len(turned), 'kept example')} that failed on {target} and "
                  + ("passes" if len(turned) == 1 else "pass") + " with the change." if turned else
                  "No. This change records no example. " + (f"The {_count(len(kept), 'kept example')} still "
                                                            + ("passes." if len(kept) == 1 else "pass.") if kept else "")
                  + (extra if out.get("audit") == "holds" else ""))
        tone, headline = ("green", "Change demonstrated against a kept example") if turned else (
            "gray", "Change ready. Nothing shows a before and an after")
    if accepted:
        # Acceptance moved the branch to exactly the candidate commit, which holds the example.
        nxt = (f"Yes. It went onto {target} with {accepted['commit'][:12]}, in {first['file']}, and the project's "
               "mandatory check runs it on every change" + WHILE + "." if first else
               ("Kept examples run on every change." if kept else "Nothing is kept."))
        mine = "None. The change is accepted."
    else:
        nxt = (f"Yes, once you accept: it is in {first['file']}, which the mandatory check runs on every change"
               + WHILE + "."
               if first else ("Kept examples run on every change." if kept else "Nothing is kept."))
        mine = "Accept the change or leave it, under Review and accept. Nothing has reached " + target + "."
    decision = None
    answered = gate.get("overrode") == "missing_confirmed" and out.get("audit") == "holds" and (
        {pair["input"] for pair in gate.get("missing_confirmed", [])} <= {row["input"] for row in told})
    if gate.get("code") == "operator_override" and tone == "green" and not answered:
        # The operator ran this over an objection the run did nothing to answer. A pass does not withdraw it.
        tone, headline = "orange", f"The checks passed, but {_given_up(gate)}"
        before = before.replace("Yes. ", "For the recorded example, yes. ", 1) + (
            " You ran this over an objection that still stands: " + gate["why"])
    # A finding of the lab about this candidate. It is said for as long as the card exists: answering the
    # question (asking again, setting it aside) or accepting the candidate does not make it go away.
    finding = out.get("finding") or {}
    kind = finding.get("kind")
    asked = question if question and question["kind"] == kind else None
    said = ("Not shown. " if kind != "held_out_failed" else "Only for the recorded example. " if first else "No. ")
    if kind and asked and not accepted:
        own = "its own example" if first else "the kept examples"
        tone, headline = {
            "held_out_failed": ("orange", f"The change passes {own} but not a similar input"),
            "comparison_not_live": ("red", "Do not accept yet: the checks are not checking this change"),
            "record_changed": ("red", "Do not accept yet: the regression check's record was changed while the checks ran"),
        }[kind]
        before = said + finding["text"]
        mine = ("Is the change incomplete, or is that input beside the point?" if kind == "held_out_failed" else
                "Ask for a better attempt, or judge the change yourself.")
        decision = _decision(asked)
    elif kind == "record_changed" and out.get("dismissed"):
        tone, headline = "orange", "You chose to judge this change yourself: it changed the regression check's record"
        before = "Not shown. The regression check's record was changed on disk while the candidate's checks ran."
    elif kind == "comparison_not_live" and out.get("dismissed"):
        row = next((r for r in held if r["verdict"] == "not_live"), None)
        tone, headline = "orange", "You chose to judge this change yourself: the checks do not check it"
        before = "Not shown. With this change the checks reported a pass for a result that has to be wrong" + (
            f": {value(row['input'])} giving {value(row['expected'])}." if row else ".")
    elif kind == "held_out_failed" and out.get("dismissed"):
        row = next((r for r in held if r["verdict"] == "fails"), None)
        before += " You set aside one input the change does not handle" + (
            f": {value(row['input'])}." if row else ".")
    elif kind and accepted:
        # Accepted while the finding stood. Acceptance is the pilot's and went ahead; the finding stays said.
        tone, headline = "orange", "Accepted with a finding of the regression check still open"
        before = said + finding["text"]
        mine = ("The change is accepted. The finding was never answered: start a new request if it matters." if asked
                else "The change is accepted, although you asked for another attempt. The finding stands: start a "
                     "new request if it matters.")
    elif kind:  # Answered by asking for another attempt. This candidate is still what the finding says it is.
        tone, headline, before = "gray", "Replaced by a new attempt", said + finding["text"]
        mine = "None here. Your answer started a new request, below."
        if latest and out.get("send"):
            tone, headline = "orange", "Your answer is recorded, but the new request has not started"
            mine, decision = "Start the new request now. This candidate stays set aside.", _unsent(out["send"])
    elif out.get("held_at_approval") and tone == "green":
        tone, headline = "orange", "The checks passed, but this candidate ran while the regression check was holding it"
        before = before.replace("Yes. ", "For the recorded example, yes. ", 1) + (
            " What the check was holding it for was never answered: " + str(out["held_at_approval"]))
    return dict(tone=tone, headline=headline, approval=True, decision=decision, rows=[
        (ROWS[0], _behavior(gate_first) if gate_first else "Nothing new. " + _kept_line(kept).replace(" with it", "")),
        (ROWS[1], before), (ROWS[2], nxt), (ROWS[3], mine)])


def _waiting(lab, question, first):
    """The card while a kept example waits for the project owner to change it on the target branch."""
    proposal = lab["proposal"]
    return dict(tone="orange", headline=f"Waiting for the kept example to be updated on {proposal['branch']}",
                approval=False, decision=_decision(question) if question and question["kind"] == "owner_update" else None,
                rows=[
                    (ROWS[0], f"{value(proposal['input'])} should now give {value(proposal['new'])}. The kept example "
                              f"still says {value(proposal['old'])}."),
                    (ROWS[1], "Nothing has run on the change. Once the kept example says the new result, it fails on "
                              "the unchanged project and must pass with the change."),
                    (ROWS[2], "Yes. The kept example keeps running, with the result you chose."),
                    (ROWS[3], "You decided the kept example is out of date. RockFlow never rewrites a kept example: "
                              f"the project owner applies the exact change written at {value(proposal['patch'])} to "
                              f"{proposal['file']} on {proposal['branch']}. Then try the change again.")])


def _details(lab, gate, out):
    """The raw evidence behind the card, for Details."""
    rows = []
    for item in gate.get("examples", []):
        rows.append(("Example", f"{item['file']} · {item['id']}: {value(item['input'])} should give {value(item['expected'])}"))
        rows.append(("On the unchanged project", f"{item['original']} ({item['code']}), tree "
                     f"{str(item.get('original_tree', ''))[:12]}. {item['why']}"))
        rows.append(("Today's result", (value(item["today"]) + " (confirmed: run as an example of its own, it passed)")
                     if item.get("today_confirmed") else "not read from the check output"))
        reading = item.get("reading")
        if reading:
            rows.append(("Second reading", ("does not settle the result" if reading["expected"] is None else
                                            f"expects {value(reading['expected'])}") + "; other readings: "
                         + (", ".join(value(a) for a in reading["alternatives"]) or "none")
                         + "; today's result is the reported problem: "
                         + {True: "yes", False: "no"}.get(reading["shows_reported_problem"], "not judged")))
        elif item.get("reading_error"):
            rows.append(("Second reading", "none: " + item["reading_error"]))
    for flag in gate.get("flags", []):
        rows.append(("Read from the change, not run", flag))
    for item in out.get("examples", []):
        rows.append(("With the change", f"{item['id']}: {item['candidate']}; counted by RockFlow as failing before and "
                     f"passing after: {'yes' if item['proved'] else 'no'}"))
    for row in out.get("held_out", []):
        rows.append(("Held back from the change", f"{value(row['input'])} giving {value(row['expected'])} "
                     f"({row['source']}) must {row['must']} with the change: unchanged project {row['original']}, "
                     f"with the change {row['candidate']} ({row['verdict'].replace('_', ' ')})" + (
                         ". " + row["why"] if row.get("why") else "")))
    if out.get("audit_why"):
        rows.append(("Held back from the change", "Not run: " + out["audit_why"]))
    for case in gate.get("lost") or out.get("lost") or []:
        rows.append(("Kept earlier, not in the file as accepted", f"{case['file']} · {case['id']}: "
                     f"{value(case['input'])} gave {value(case['expected'])}. It {lost_how(case)}"))
    if out.get("audit") == "off" and out.get("examples"):
        rows.append(("Held back from the change", "Not run: switched off for this dashboard (held_out)."))
    for case in out.get("broken", []):
        rows.append(("Kept example not passing", f"{case['file']} · {case['id']}: {case['candidate']} with the change, "
                     f"{case['on_base']} before it"))
    kept = out.get("kept") or gate.get("kept") or []
    if kept:
        rows.append(("Kept examples", ", ".join(case["id"] for case in kept[:20])))
    for decision in lab.get("decisions", []):
        rows.append(("Your answer", f"{plain(decision['text'])} → {plain(decision['answer'])} ({decision['at']})"))
    if out.get("error"):
        rows.append(("Why RockFlow stopped", out["error"]))
    if lab.get("error"):
        rows.append(("Lab error", lab["error"]))
    return rows


def text(card):
    """The card as plain text, for a terminal."""
    lines = [f"[{card['tone']}] {card['headline']}"]
    lines += [f"  {name}: {plain(body)}" for name, body in card["rows"]]
    decision = card.get("decision")
    if decision:
        lines += [f"    ({index}) {plain(choice['label'])}" for index, choice in enumerate(decision["choices"], 1)]
        if decision["free_text"]:
            lines.append(f"    ({decision['label']})")
    return "\n".join(lines)
