"""Short specialist guidance added to one analysis. Instruction text only: nothing here runs.

A guidance text is engine-owned prose appended to the analysis role's system prompt for a single request. It
changes the method of an analysis, never its reply format, its evidence rules or what the engine permits. A
model, an operator and a host can only name a registered text: the words always come from this registry.

One analysis carries one primary text and at most one complementary text that the registry declares. What was
chosen, by what, at which revision and with which exact words is recorded with the run (see Engine), so a run
that resumes or retries carries the text it started with even after this file changes.

The texts are written for RockFlow. `methodology-review` restates, in its own words, common practice for
reviewing an analytical method: keep kinds of statement apart, start from the simplest credible baseline, fix
the measure and the difference that matters before running anything, and look for the usual ways a method
misleads. The four short texts beside it (find the cause, plan a feature, usefulness review, explain it) each serve
one everyday kind of analysis; a question that is none of these gets ordinary analysis.
"""
from hashlib import sha256
import re


MAX_BYTES = 4000        # Per guidance as composed for the prompt, in UTF-8. Every analysis call of a guided run carries it.
MAX_TOTAL_BYTES = 6000  # Per request: everything the selected guidance adds to the analysis instructions.
MAX_SELECTED = 2        # One primary and at most one complementary.
NONE = "none"           # A host's explicit choice of ordinary analysis. Reserved: never a registry name.
SOURCES = ("automatic", "keyword", "explicit_user", "trusted_host")  # What chose the guidance of a new analysis.
UNASKED = object()      # No routing or selector reply has been asked for yet.

_METHOD = """Methodology review. Apply this only if the request asks you to evaluate a method, metric, model or analytical approach; otherwise ignore it. The reply format, the evidence rules and the permissions are unchanged.

1. Pin down what is judged: what the method takes in, what it produces, which decision its output supports, and the unit being counted or scored. If the source does not settle the decision or the unit and the answer would change the review, return only a question. Otherwise state your assumption and continue.

2. Read the implementation, not its description. Trace it from entry point to output: filters, joins, grouping keys, thresholds, defaults, date and period logic, rounding, and the handling of missing, zero, duplicate and late records. Look for tests, fixtures or sample data.

3. Start each finding's claim with one label. Observed: you read it in the cited file. Inferred: it follows from what you read; say the step. Assumed: taken as true without evidence in the source; cite the file that relies on it. In the qualification say what would change it, or what breaks if an assumption is false. An assumption is not support: with nothing Observed or Inferred, return no findings. Never report a number, a run or a result that the supplied context does not contain.

4. Look for the ways the method could mislead, most serious first:
- it answers a different question than the decision needs (describing, predicting and explaining a cause differ);
- the wrong unit, double counting, or repeated records treated as independent;
- records silently excluded, only survivors kept, or an unrepresentative period;
- information not available at decision time, or thresholds tuned on the data used to judge them;
- missing, zero and unknown treated alike; defaults that hide gaps;
- cut-offs, weights or buckets with no stated reason, and results that depend on them;
- greedy or order-dependent steps, and per-client configuration that differs from the built-in defaults;
- a trivial method (a count, the last value, one rule) that would do nearly as well;
- no way to tell whether the output is right: no test, known-answer case or comparison.
For each weakness give the location, what you saw, the consequence and a feasible remedy. Do not invent problems; if you find none, say so.

5. Name real alternatives: the simplest credible baseline and at most two methods that differ in kind, not in tuning. Say what each would change, what it costs and when it would be worse. Recommend one.

6. Propose an experiment only where its result would change the decision. Give the question it settles; the comparison (current method against one alternative on the same inputs, one change at a time); the measure, defined so two people would compute the same number; the difference that would matter, fixed before anything runs; the data needed and whether the repository has it. Use a held-out or later period for anything tuned on history. A difference inside run-to-run variation is not an improvement. Say what cannot be tested."""
_STEP_1_OUTPUT = """Reply mapping. summary: the verdict, what is done well and the most important weakness, in two or three sentences. findings: at most six, one or two sentences each; weaknesses go here. recommendation: your next step and why. alternatives: at most two other options. tradeoffs: one per option, in option order. open_questions: up to four experiments first, numbered "Experiment 1:", "Experiment 2:", then anything only the user can answer. verification: one sentence naming the experiment to run first, or what to check if you propose none."""
_METHOD_OUTPUT = """Reply mapping. summary: the verdict, what is done well and the most important weakness, in two or three sentences. findings: at most six, one or two sentences each; weaknesses go here. items: your recommended next step first, then at most two other options, each with its own tradeoffs; an experiment is an item with intent prepare_evaluation. open_questions: up to four experiments first, with kind experiment, then anything only the user can answer, with kind question. verification: one sentence naming the experiment to run first, or what to check if you propose none."""

_UNCHANGED = "otherwise ignore it. The reply format, the evidence rules and the permissions are unchanged."

_CAUSE = "Find the cause. Apply this only if the request asks why something goes wrong or behaves as it does; " + _UNCHANGED + """

1. State what happens, what was expected, and where that expectation comes from.

2. Start where it shows and trace back through callers, conditions, defaults, data and configuration to the first step that makes it so.

3. Consider at least one other explanation. Say what in the source rules it out or leaves it open.

4. Keep proven apart from likely. Source proves what the code does with an input; that this input occurred is only likely unless a supplied record shows it. Never say you reproduced or repaired anything.

5. Name the smallest check that would settle what is left or, if the cause is proven, the smallest fix, made at the cause and not where it shows."""
_CAUSE_OUTPUT = """Reply mapping. summary: the cause, or the likeliest one, and whether it is proven or likely. findings: the chain from cause to symptom, one step each, with the matching basis. items: first the check, with intent collect_evidence, or the fix, with intent implement_change, if the cause is proven; at most one more. open_questions: what only someone who saw it can answer. verification: what you would see if this is the cause."""

_PLAN = "Plan a feature. Apply this only if the request asks what to build or in what order; " + _UNCHANGED + """

1. Say who needs it and what they could then do. If a choice only the user can make changes the first piece, return only a question.

2. Read what exists: the entry points, data and tests it would touch, and anything that already does part of it.

3. Cut the smallest first piece that is useful alone. Order the rest by what depends on what, and name what to leave out.

4. For each piece say what it touches, the main risk (saved data, existing callers, behavior people rely on) and what done looks like: a result someone could observe.

5. Nothing in a plan has been built or checked. Write it as proposed."""
_PLAN_OUTPUT = """Reply mapping. summary: the first piece, why it comes first, and the order after it. findings: what exists today that shapes the plan. items: the first piece first, with intent implement_change only if you read the files it modifies; later pieces that wait for it with intent discuss_or_clarify, naming what they wait for. Put risks in tradeoffs and what done looks like in the item's verification. open_questions: decisions left to the user. verification: how to tell that the whole feature serves its purpose."""

_USEFUL = "Usefulness review. Apply this only if the request asks whether a page, report or feature helps the people who use it; " + _UNCHANGED + """

1. Name who uses it, when, and the decision or action it should support. You have not watched anyone use it: unless the source or the user says so, that is assumed.

2. Read what it shows and offers, from its data to the screen.

3. Follow that person through one real use. Does it tell them what needs attention, why, and what to do next, or only display information? Point to what serves the decision and what does not.

4. Name what is missing: a comparison, a reason, an order, a warning about absent data, a next action. Check whether the data for it already exists.

5. Pick the one improvement that would help most. Keep to usefulness: leave style and code quality aside unless they block the use."""
_USEFUL_OUTPUT = """Reply mapping. summary: whom it helps to decide or do what, or that it only informs, and the biggest gap. findings: what it does today, and each gap with its consequence for the user. items: the best next improvement first, with intent implement_change only if you read the files it modifies, otherwise discuss_or_clarify; then at most two others. open_questions: what only its users can answer. verification: what a user could do afterwards that they cannot do now."""

_EXPLAIN = "Explain it. Apply this only if the request asks how something works or where a value comes from; " + _UNCHANGED + """

1. Read the source of every step you describe. A name, comment or document is a lead, not proof of what the code does.

2. Trace one path from input to output: where the value enters, each step that changes, filters or defaults it, and where it is shown or saved. Name the file and function at each step.

3. Use plain words, and explain a needed term once. If numbers help, use a small made-up example and say it is made up.

4. Keep what is known from the source apart from what is inferred. Say where the trail ends: outside data, configuration or a service you cannot see.

5. Explain; do not review. Mention a defect only if the explanation is wrong without it."""
_EXPLAIN_OUTPUT = """Reply mapping. summary: the direct answer, in a few plain sentences. findings: the steps in order, one each, citing the file that shows it; basis observed for what you read, inferred for what follows from it. items: one, with intent discuss_or_clarify: the part worth looking at next, or collect_evidence for a step you could not read. Propose no change unless asked. open_questions: only what the source cannot settle; otherwise empty. verification: how the reader can check the answer in the source."""


# Where a phrase ends as a request does, so that a page, column or file named after it does not count as one.
_END = r"(?=\s*(?:[.,;:!?]|$)|\s+(?:of|for|and|but|or|here|now|please)\b)"


def _words(pattern):
    return re.compile(pattern, re.IGNORECASE)


def _asks(name, noun, more=""):
    """The operator asking for a text by what it is called: "do a <noun>" or "use <name>"."""
    return _words(r"\b(?:do|run|give\s+me|want|need)\s+an?\s+(?:" + noun + ")" + _END
                  + r"|\b(?:use|run|apply)\s+(?:the\s+)?" + name + r"\b" + more)


_CAUSE_NOUN = r"root[- ]cause\s+(?:analysis|review|investigation)"
_PLAN_NOUN = r"feature\s+plan"
_USEFUL_NOUN = r"usefulness\s+(?:review|check)"
_PLAIN = r"\bin\s+plain\s+(?:words|english|language)\b"
_EXPLAIN_NOUN = r"plain[- ](?:words|english|language)\s+(?:explanation|walkthrough)"

# Each entry: revision (raise it with any change to the words below), a display name, what it is for, when it
# applies, one request that fits and one that looks close but does not, the evidence it expects and what to say
# without it, a narrow keyword for when no model chose, the operator's own way of asking for it, the body, and
# the output section that maps it onto the existing reply fields. Optional: adds (what it contributes as a
# complementary second text; without it an entry is never one) and overlaps (names it must not accompany).
GUIDANCE = {
    "methodology-review": {
        "revision": 3,
        "name": "Methodology review",
        "purpose": "judges whether a method, metric, model or analytical approach is sound",
        "use_when": "the message asks whether a method, metric, model or analytical approach is sound, what its "
                    "weaknesses are, or which experiments would test an alternative",
        "example": "Is the way this score is calculated sound, given which records it leaves out?",
        "near_miss": "Explain how the application loads its data (what code does, not whether a method is sound)",
        "expects": "the method's implementation from entry point to output, and any tests, fixtures or sample data for it",
        "if_missing": "name what you could not find and where you looked, keep each claim to the files you read "
                      "(\"not found in the files searched\" is not \"absent\"), and say what evidence would settle it",
        # Deliberately narrow: "method" and "approach" are everyday words in code requests.
        "keyword": re.compile(r"\bmethodolog", re.IGNORECASE),
        "asks": re.compile(r"\b(?:as|like)\s+an?\s+(?:methodolog\w*|measurement|metric)\s+(?:problem|question|review|issue)\b"
                           r"|\bfocus\s+on\s+(?:the\s+|its\s+|my\s+|our\s+)?methodolog\w*\b"
                           r"|\b(?:do|run|give\s+me|want|use|apply|need)\s+an?\s+methodolog\w*\s+review\b", re.IGNORECASE),
        "body": _METHOD,
        "output": _METHOD_OUTPUT,
    },
    # The near misses keep these four apart from each other, from the text above and from everyday questions.
    "find-the-cause": {
        "revision": 1,
        "name": "Find the cause",
        "purpose": "traces why something goes wrong or behaves as it does back to its cause",
        "use_when": "the message reports a wrong or surprising result and asks why",
        "example": "Why does the monthly total stay empty for some shops?",
        "near_miss": "Where does the monthly total come from? (nothing is wrong: explain-it), or Why is this file here? "
                     "(a quick question: no text)",
        "expects": "the code from where the behavior shows back to its cause",
        "if_missing": "name the step you could not follow and what would show it",
        "keyword": _words(r"\b" + _CAUSE_NOUN + _END + r"|\bwhat(?:['\u2019]s|\s+is|\s+was)\s+the\s+root\s+cause" + _END
                          + r"|\bfind-the-cause\b"),
        # "We could not find the cause" reports something. Only an instruction asks for the text.
        "asks": _asks("find-the-cause", _CAUSE_NOUN,
                      r"|(?:(?:^|[.!?;:])\s*|\bplease\s+)find\s+the\s+(?:root\s+)?cause" + _END
                      + r"|\b(?:as|like)\s+an?\s+root[- ]cause\s+(?:problem|question)\b"),
        "body": _CAUSE,
        "output": _CAUSE_OUTPUT,
    },
    "plan-a-feature": {
        "revision": 1,
        "name": "Plan a feature",
        "purpose": "plans what to build and in what order, starting with the smallest useful piece",
        "use_when": "the message describes something new and asks what to build, what comes first or how to split it",
        "example": "We want shared shopping lists. What should we build first, and what can wait?",
        "near_miss": "Is the list page any good as it is? (usefulness-review), or Add a Share button (a change to make: no text)",
        "expects": "the entry points, data and tests the feature would touch",
        "if_missing": "say what you did not find and which part of the plan rests on it",
        "keyword": _words(r"\b" + _PLAN_NOUN + _END + r"|\bplan-a-feature\b"),
        "asks": _asks("plan-a-feature", _PLAN_NOUN),
        "body": _PLAN,
        "output": _PLAN_OUTPUT,
    },
    "usefulness-review": {
        "revision": 1,
        "name": "Usefulness review",
        "purpose": "judges whether a page, report or feature helps its user decide or act",
        "use_when": "the message asks whether something that exists is useful to its users, or what would make it more useful",
        "example": "Does the weekly summary page help a shop owner decide anything?",
        "near_miss": "Is the way the summary score is calculated sound? (methodology-review), or What does the summary page "
                     "show? (a quick question: no text)",
        "expects": "the code that builds and displays the page or feature, and its data",
        "if_missing": "say which part you could not read and judge only the rest",
        "keyword": _words(r"\b" + _USEFUL_NOUN + _END + r"|\busefulness-review\b"),
        "asks": _asks("usefulness-review", _USEFUL_NOUN, r"|\b(?:as|like)\s+an?\s+usefulness\s+(?:problem|question)\b"),
        "body": _USEFUL,
        "output": _USEFUL_OUTPUT,
    },
    "explain-it": {
        "revision": 1,
        "name": "Explain it",
        "purpose": "explains in plain words how something works or where a number comes from, step by step from its source",
        "use_when": "the message asks to be walked through several steps, or how a value shown somewhere is made",
        "example": "Where does the weekly total on the summary page come from?",
        "near_miss": "Why is the weekly total wrong? (find-the-cause), or What does this file do? and Which files changed? "
                     "(quick questions: no text)",
        "expects": "the source of each step from input to output",
        "if_missing": "say at which step the source stops and leave the rest unexplained",
        "keyword": _words(r"\b" + _EXPLAIN_NOUN + _END + r"|\bexplain\s+(?:how(?!\s+to\b)|where)\b[^.?!\n]{0,160}?" + _PLAIN
                          + r"|\bexplain\s+" + _PLAIN + r"\s+(?:how(?!\s+to\b)|where)\b|\bexplain-it\b"),
        "asks": _asks("explain-it", _EXPLAIN_NOUN),
        "body": _EXPLAIN,
        "output": _EXPLAIN_OUTPUT,
    },
}

# Step 1 runs recorded a name and kept no copy of their words. This is that text, exactly, so such a run resumes
# or retries with what it started with. Later revisions need no entry: every run saves the suffix it carries.
# It shares the body above only while that is unchanged; a test pins its digest, so the first edit to the body
# must give this its own copy. Revision 3 mapped the output onto the analysis contract, so revision 1 keeps its own.
LEGACY = {("methodology-review", 1): _METHOD + "\n\n" + _STEP_1_OUTPUT}

_HEADER = "\n\nSpecialist guidance selected for this request:\n\n"
# The operator asks, in their own words, for ordinary analysis without a specialist text. Each form is a request
# about how to answer: "a standard analysis technique" and "users get no guidance" are the subject of a question.
_ORDINARY = re.compile(
    r"(?:^\W*|\b(?:use|do|run|give\s+me|want|need|with|just|only|as|for|prefer)\s+(?:an?\s+|the\s+)?)"
    r"(?:ordinary|plain|unguided|non-specialist)\s+(?:source\s+|code\s+)?analysis\b"
    r"|\b(?:no|not\s+an?|without\s+an?|without|skip\s+the)\s+(?:specialist|specialised|specialized)\s+(?:\w+\s+)?"
    r"(?:review|guidance|analysis|text|lens)\b"
    r"|(?:^\W*|\b(?:use|with|apply|add|want|need)\s+)no\s+guidance\b"
    r"|\bwithout\s+(?:any\s+)?guidance\b(?=\s*(?:[.,;:!?]|$|please\b))", re.IGNORECASE)
# Words that decline the request for a text that follows them: "not as a measurement problem", "I don't want a
# methodology review". And the same directly in front of a text's keyword: "no methodology review, please".
_NEGATED = re.compile(r"\b(?:not|no|never|without|rather\s+than|instead\s+of|don['’]?t|do\s+not|isn['’]?t)\s+(?:\w+\s+){0,3}$",
                      re.IGNORECASE)
_DECLINED = re.compile(r"\b(?:no|not|never|without|skip(?:ping)?|rather\s+than|instead\s+of"
                       r"|(?:don['’]?t|do\s+not|rather\s+not)\s+(?:want|need|do|run|use|apply|have))"
                       r"\s+(?:(?:a|an|the|any|another|that|this|about|about\s+the)\s+)?$", re.IGNORECASE)
# A negation that is about something else: a suggestion ("why not ...") or a fact ("there is no ... section").
_ASIDE = re.compile(r"\b(?:why\s+not|there\s+(?:is|are|was|were)\s+no|has\s+no|have\s+no)\s+(?:\w+\s+){0,3}$", re.IGNORECASE)
_SOURCE_WORDS = {"automatic": "selected automatically", "keyword": "selected by keyword",
                 "explicit_user": "requested in the message", "trusted_host": "set by the host application"}


def digest(value):
    return sha256(value.encode("utf-8")).hexdigest()


def _evidence(entry):
    return ("Evidence this guidance expects: " + entry["expects"] + ".\nIf that evidence is missing: "
            + entry["if_missing"] + ".")


def text(name):
    """One guidance as the analysis receives it: its body, the evidence it expects, and its output section."""
    entry = GUIDANCE[name]
    return entry["body"] + "\n\n" + _evidence(entry) + "\n\n" + entry["output"]


def _complement(name):
    """A complementary text adds its checks only: the primary's output section stays the one in force."""
    entry = GUIDANCE[name]
    return (f"Complementary check: {entry['name']}. It adds checks only; the reply mapping above is unchanged.\n\n"
            + entry["body"] + "\n\n" + _evidence(entry))


def known(value):
    """The registry names in a model-supplied, host-supplied or recorded value, in order. Never raises."""
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, (list, tuple)):
        return []
    names = []
    for item in value:
        if isinstance(item, str) and item in GUIDANCE and item not in names:
            names.append(item)
    return names


def compose(selected):
    """(suffix, parts): what a selection adds to the analysis instructions, and each text as composed. ("", [])
    when nothing is selected."""
    parts = [text(item["id"]) if item["role"] == "primary" else _complement(item["id"]) for item in selected]
    return (_HEADER + "\n\n".join(parts) if parts else ""), parts


def arrange(names):
    """[{"id", "role"}] for the names, within every limit: the first usable name is the primary, and one more is
    kept only as a complementary text the registry declares and that does not overlap the primary."""
    names = [name for name in known(names) if len(text(name).encode("utf-8")) <= MAX_BYTES]
    if not names:
        return []
    primary = names[0]
    selected = [{"id": primary, "role": "primary"}]
    for name in names[1:]:
        entry = GUIDANCE[name]
        if (not entry.get("adds") or name in GUIDANCE[primary].get("overlaps", ()) or primary in entry.get("overlaps", ())
                or len(_complement(name).encode("utf-8")) > MAX_BYTES):
            continue
        both = selected + [{"id": name, "role": "complementary", "reason": entry["adds"]}]
        if len(compose(both)[0].encode("utf-8")) <= MAX_TOTAL_BYTES:
            selected = both
        break
    return selected[:MAX_SELECTED]


def matching(request):
    """Names whose narrow keyword appears in the request, the one that appears first in it first."""
    if not isinstance(request, str):
        return []
    found = [(match.start(), name) for name, entry in GUIDANCE.items() for match in [entry["keyword"].search(request)] if match]
    return [name for _, name in sorted(found, key=lambda item: item[0])]


def explicit(request):
    """What the operator asked for in their own words: [] for ordinary analysis, [name] for a text, else None.
    Of two texts asked for, the one named first.

    Declining a text is a choice of none too, and as final: "no methodology review, please" is not undone by
    the keyword in it or by a selector's reply.
    """
    if not isinstance(request, str):
        return None
    if _ORDINARY.search(request):
        return []
    declined, asked = False, []
    for name, entry in GUIDANCE.items():
        for match in entry["asks"].finditer(request):
            before = request[:match.start()]
            if _ASIDE.search(before):
                continue  # "Why not do a methodology review?" neither asks for the text nor declines it.
            if not _NEGATED.search(before):
                asked.append((match.start(), name))
                break
            declined = True
        declined = declined or any(_DECLINED.search(request[:match.start()]) and not _ASIDE.search(request[:match.start()])
                                   for match in entry["keyword"].finditer(request))
    if asked:
        return [min(asked)[1]]
    return [] if declined else None


def nominated(reply):
    """The names a routing or selector reply chose: a list (empty for none), or None when it gave no list.

    Nothing else in the reply is read here, and only registry names survive.
    """
    value = reply.get("guidance") if isinstance(reply, dict) else None
    if isinstance(value, str):
        value = [value]
    return known(value) if isinstance(value, list) else None


def decide(request, host=None, nominated=UNASKED):
    """The guidance for one new analysis as {"source", "selected"}, or None when a selector should be asked first.

    In order: a trusted host's choice (names, or NONE), the operator's own wording, the names a routing or
    selector reply chose, and only when that reply chose nothing at all, the narrow keyword. An explicit choice
    of none is final: it never falls through to the keyword.
    """
    if host is not None:
        names = [host] if isinstance(host, str) else list(host) if isinstance(host, (list, tuple)) else []
        if names == [NONE]:
            return {"source": "trusted_host", "selected": []}
        if known(names):
            return {"source": "trusted_host", "selected": arrange(names)}
        # A value that names nothing registered chooses nothing: the request is handled as if none was given.
    wish = explicit(request)
    if wish is not None:
        return {"source": "explicit_user", "selected": arrange(wish)}
    if not GUIDANCE:
        return {"source": "keyword", "selected": []}
    if nominated is UNASKED:
        return None
    if isinstance(nominated, list):
        return {"source": "automatic", "selected": arrange(nominated)}
    return {"source": "keyword", "selected": arrange(matching(request))}


def decided(value):
    """A selection trusted code already made, checked against the registry as it is now.

    None when it cannot be used as given, for example because a name is no longer registered: the caller then
    selects as for a new request.
    """
    if (not isinstance(value, dict) or value.get("source") not in SOURCES + ("unrecorded",)
            or not isinstance(value.get("selected"), list)):
        return None
    names = [item.get("id") if isinstance(item, dict) else item for item in value["selected"]]
    if known(names) != names:
        return None
    selection = {"source": value["source"], "selected": arrange(names)}
    if isinstance(value.get("refreshed_from"), str):
        selection["refreshed_from"] = value["refreshed_from"]
    return selection


def freeze(selection):
    """(entry, suffix): what a run records about its guidance, and the exact words it carries.

    entry names each text with its revision, role and digest, the source of the choice and the suffix's size
    and digest. The words themselves are saved beside the run by the engine.
    """
    suffix, parts = compose(selection["selected"])
    entry = {"source": selection["source"], "selected": []}
    for item, part in zip(selection["selected"], parts):
        kept = {"id": item["id"], "revision": GUIDANCE[item["id"]]["revision"], "role": item["role"], "sha256": digest(part)}
        if item.get("reason"):
            kept["reason"] = item["reason"]
        entry["selected"].append(kept)
    if suffix:
        entry.update(suffix_bytes=len(suffix.encode("utf-8")), suffix_sha256=digest(suffix))
    if selection.get("refreshed_from"):
        entry["refreshed_from"] = selection["refreshed_from"]
    return entry, suffix


def legacy(names):
    """(entry, suffix) for a run recorded before selections were: Step 1 kept names only, all at revision 1."""
    names = [name for name in names if (name, 1) in LEGACY][:1]
    entry = {"source": "unrecorded", "selected": [
        {"id": name, "revision": 1, "role": "primary", "sha256": digest(LEGACY[(name, 1)])} for name in names]}
    if not names:
        return entry, ""
    suffix = _HEADER + LEGACY[(names[0], 1)]
    entry.update(suffix_bytes=len(suffix.encode("utf-8")), suffix_sha256=digest(suffix))
    return entry, suffix


def recorded(state):
    """The guidance names a run record lists, for display: what the run was given. Tolerates a hand-edited record."""
    value = state.get("guidance") if isinstance(state, dict) else None
    if isinstance(value, str):
        value = [value]
    return [name for name in value if isinstance(name, str)] if isinstance(value, list) else []


def provenance(state):
    """(names, selection) from a run record, with only well-formed parts kept. selection is {} for an older record."""
    selection = state.get("guidance_selection") if isinstance(state, dict) else None
    if not isinstance(selection, dict) or selection.get("source") == "pending":
        return recorded(state), {}
    chosen = [item for item in selection.get("selected", []) if isinstance(item, dict) and isinstance(item.get("id"), str)] \
        if isinstance(selection.get("selected"), list) else []
    kept = dict(selection, selected=chosen)
    if not isinstance(kept.get("source"), str):
        kept.pop("source", None)  # Readers look the source up by name; a damaged value is treated as not recorded.
    return [item["id"] for item in chosen], kept


def summary(state):
    """One line for a terminal: what guided an analysis, its revision and what chose it. "" when nothing is worth saying."""
    names, selection = provenance(state)
    how = _SOURCE_WORDS.get(selection.get("source"), "")
    if not names:
        return "none (ordinary analysis, " + how + ")" if selection.get("source") in ("explicit_user", "trusted_host") else ""
    if not selection:
        return ", ".join(names)
    shown = [f"{item['id']}" + (f" as a complementary check" if item.get("role") == "complementary" else "")
             + (f", revision {item['revision']}" if item.get("revision") is not None else "") for item in selection["selected"]]
    return "; ".join(shown) + (f" ({how})" if how else "")


def catalogue():
    """One line per text for a model that chooses among them: what it is for, when it applies, a fit and a near miss."""
    return "\n".join(f"- {name}: {entry['purpose']}. Use when {entry['use_when']}. Fits: \"{entry['example']}\" "
                     f"Does not fit: {entry['near_miss']}." for name, entry in GUIDANCE.items())


def intake_suffix(fixed=False):
    """Appended to the intake role's system prompt while the registry holds a text. "" when it is empty.

    It asks for an optional list of names on an analysis reply and says that it never decides the action. With
    fixed, the action is already settled as a read-only analysis and only the list is wanted: the engine reads
    nothing else from that reply.
    """
    if not GUIDANCE:
        return ""
    if fixed:
        head = ("\n\nGuidance selection only. The action for this message is already fixed as a read-only analysis: do "
                "not route it, ask a question or request an inspection. Return exactly "
                '{"action":"analysis","guidance":[]} when none of these texts clearly fits the message, or '
                '{"action":"analysis","guidance":["name"]} when one does.')
    else:
        head = ("\n\nGuidance texts never change which action applies. Only when you return the analysis action, extend "
                'that reply to {"action":"analysis","guidance":[]} when none of these texts clearly fits the message, or '
                'to {"action":"analysis","guidance":["name"]} when one does.')
    return (head + " Name one text; a second is kept only as a complementary check the registry allows, at most "
            + str(MAX_SELECTED) + " names. You can only name a text: you cannot supply or change one.\n" + catalogue())


def analysis_suffix(names):
    """What the named texts add to the analysis role's system prompt at their current revision. "" for none."""
    return compose(arrange(names))[0]
