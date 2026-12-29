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
misleads. `rethink-a-workflow` and `rethink-a-report` look for a different way of working and for a report built
around its reader's decision. What the user tells about their work is theirs to tell: an answer may build on it and
says so. The texts forbid making it a finding, and the engine holds back a change without a cited finding that is not
an assumption.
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

_ACCOUNT = "otherwise ignore it. The reply format, the evidence rules and the permissions are unchanged."
_PLAIN = """Be bold in the ideas and strict about facts. Everything new is proposed. Repeat what the user told you as they told it, adding nothing. A cause they did not name is your reading: say "probably". Say something is missing only from the files you read.

Write as you would tell a busy person who does not read code. Open with the one idea in a plain sentence. Everyday words and running prose, no labels such as "Needs:" or "Pilot:", no code, file or column names outside findings and targets. At most 150 words for the recommended option, 80 for the other bold one, 50 for the small fix, two tradeoffs each. Say each thing once. Show, do not describe: one worked example with invented names and figures, called invented; never a blank to fill in. "Find out more" or "ask people" is not an option; it is an open question."""
_WORKFLOW = "Rethink a workflow. Apply this only if the request asks how people could do their work differently; " + _ACCOUNT + """

1. What the user says about their own work is their account. Use it and call it that. It is never a finding: findings cite files you read. Inspect source only for what bears on the work, such as a tool or data it uses; if nothing does, read one file that says what the project is, then answer. Never state a step, figure, system or opinion as theirs that they did not give. Where the account is silent, say so and go on; ask instead of answering only if you cannot tell what work is meant.

2. Follow one piece of work from its trigger to the result somebody needs. Mark each handoff, wait, re-entry of the same facts, check and decision. Which steps change the result, and which only move, repeat or approve it? Name the one cause behind most of the trouble.

3. Ask of the steps that matter: who would notice if it stopped? What has to be true for it to be needed? Typical answers to doubt: everything takes the same path, it goes in batches, one person must approve, a document carries it, it is checked at the end.

4. Offer exactly three options that differ in kind:
- a small fix inside today's way of working;
- a redesign: who does what, when, or in which order changes;
- dropping a central step, or the assumption that makes it necessary.
If one is only a larger or later version of another, replace it. For each say which assumption goes, how one case runs afterwards, and who loses something or could be hurt.

5. Recommend one. Deal with its main risk in the design, not only as a warning. Give a trial that can start next week by hand: who, how many cases, how long, the one thing to count today and again after, and the result that would stop it.

""" + _PLAIN
_WORKFLOW_OUTPUT = """Reply mapping. summary: the recommended idea first, then the cause behind today's trouble, in at most 80 words. findings: at most three, only what files you read show and only if it changes an option; often none. items: the three options, recommended first, titles starting "Small fix:", "Redesign:" or "Drop it:"; intent discuss_or_clarify, or prepare_evaluation if its pilot could start now; implement_change only for a patch to files you read. Put the worked example and trial in the recommended one, and losses and risk in tradeoffs. open_questions: at most three facts that could change the choice. verification: the measure to take first."""

_REPORT = "Rethink a report. Apply this only if the request asks what a report, dashboard or regular update should be; " + _ACCOUNT + """

1. What the user says about readers and use is their account. Use it and call it that. It is never a finding: findings cite files you read, such as the code or data behind the report. If the source holds nothing about it, read one file that says what the project is, then answer. Never state a figure, field, reader or opinion as theirs that they did not give. Where the account is silent, say so and go on; ask instead of answering only if you cannot tell which report is meant.

2. Start from the reader, not from today's columns. Who reads it, at what moment, and what do they decide or do next? If nobody acts on it, say so: stopping it is a real option.

3. Sort what it holds now. Keep what changes a decision. Stop what is only shown because it exists. Move what is needed rarely to a place to look it up.

4. Design what replaces it. First thing seen: the answer to the reader's question, in one line. Then only the exceptions, each with why it is there, since when, who acts and by when. For each signal give the rule that raises it and the action it asks for; a threshold nobody has set is proposed, to be set by the reader. Say what a quiet day looks like, and how missing or late data is shown.

5. Check the data for each part: exists (you read it), exists by the user's account, or has to be collected, by whom.

6. Offer exactly three options that differ in kind: a small fix to today's report; a report built around the decision; and no regular report, for instance a message only when something needs someone, or a decision made without one. If one is only a longer version of another, replace it. Recommend one. Deal with its main risk in the design, not only as a warning. Give a trial that can start next week by hand: which reader, how long, what would show that decisions changed, and what would stop it.

""" + _PLAIN
_REPORT_OUTPUT = """Reply mapping. summary: the recommended idea first, then the decision it serves that today's report does not, in at most 80 words. findings: at most three, only what files you read show and only if it changes an option. items: the three options, recommended first, titles starting "Small fix:", "Redesign:" or "Drop it:"; intent discuss_or_clarify, or prepare_evaluation if its trial could start now; implement_change only for a patch to files you read. In the recommended one, show the new report as its reader would see it, filled in with invented figures that you call invented. Put losses and risk in tradeoffs. open_questions: at most three facts that could change the choice. verification: how to tell that it helps decide."""

_RETHINK = r"\b(?:rethink|reimagin|reinvent)(?:e|ing)?\s+(?:\w+\s+){0,6}?"

# Each entry: revision (raise it with any change to the words below), a display name, what it is for, when it
# applies, one request that fits and one that looks close but does not, the evidence it expects and what to say
# without it, a narrow keyword for when no model chose, the operator's own way of asking for it, the body, and
# the output section that maps it onto the existing reply fields. Optional: adds (what it contributes as a
# complementary second text; without it an entry is never one), overlaps (names it must not accompany) and named (its
# name alone, for a keyword that is about the operator's work: only the name declines such a text).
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
    "rethink-a-workflow": {
        "revision": 1,
        "name": "Rethink a workflow",
        "purpose": "finds different ways for people to do a piece of work, beyond improving its steps",
        "use_when": "the message describes how people do some work, or names it, and asks how it could work better or differently",
        "example": "Every new shop takes us weeks to set up, with three handovers. How could we do this differently?",
        "near_miss": "Why did last night's import fail? (a fault to trace, not a way of working), or Add a retry to the import "
                     "(a change to make)",
        "expects": "the user's account of the work, and any source that does part of it",
        "if_missing": "say which step you know nothing about and what your options assume there",
        "keyword": re.compile(r"\brethink-a-workflow\b|" + _RETHINK + r"(?:workflows?|process(?:es)?)\b", re.IGNORECASE),
        "named": re.compile(r"\brethink-a-workflow\b", re.IGNORECASE),
        "asks": re.compile(r"\b(?:use|run|apply|want|need|give\s+me)\s+(?:the\s+|a\s+)?rethink-a-workflow\b", re.IGNORECASE),
        "body": _WORKFLOW,
        "output": _WORKFLOW_OUTPUT,
    },
    "rethink-a-report": {
        "revision": 1,
        "name": "Rethink a report",
        "purpose": "redesigns a report, dashboard or regular update around what its reader decides",
        "use_when": "the message asks openly what a report, dashboard or update should be or show, without saying which change to make",
        "example": "Nobody acts on our weekly shop report. What should it be instead?",
        "near_miss": "Is the score in the report calculated soundly? (methodology-review), or Add a column to the report "
                     "(a change to make)",
        "expects": "the user's account of who reads it and why, and the source and data behind it",
        "if_missing": "say what you do not know about the reader or the data and what your options assume there",
        "keyword": re.compile(r"\brethink-a-report\b|" + _RETHINK + r"(?:reports?|reporting|dashboards?)\b", re.IGNORECASE),
        "named": re.compile(r"\brethink-a-report\b", re.IGNORECASE),
        "asks": re.compile(r"\b(?:use|run|apply|want|need|give\s+me)\s+(?:the\s+|a\s+)?rethink-a-report\b", re.IGNORECASE),
        "body": _REPORT,
        "output": _REPORT_OUTPUT,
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
_ASIDE = re.compile(r"\b(?:why\s+not|why\s+don['’]?t\s+(?:we|you)|should\s+(?:we|I)\s+not|there\s+(?:is|are|was|were)\s+no|has\s+no|have\s+no)\s+(?:\w+\s+){0,3}$", re.IGNORECASE)
_NOT_ONLY = re.compile(r"\b(?:not|don['’]?t|without)\s+(?:just|only|merely|simply|(?:forget|hesitate|fail|be\s+afraid|be\s+shy)\s+to)\s+(?:\w+\s+){0,2}$", re.IGNORECASE)
_QUOTES = re.compile(r"\"[^\"\n]*\"|“[^”\n]*”|‘[^’\n]*’|`[^`\n]*`|(?<!\w)'[^'\n]*'(?!\w)")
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


def _quoted(request):
    """Whether a match lies in words the request quotes: they are what it is about, not what it asks for."""
    text = request.strip().rstrip(".!?")
    spans = [match.span() for match in _QUOTES.finditer(request) if match[0] != text]  # Quoted as a whole, it is the request.
    return lambda match: any(start < match.start() and match.end() < end for start, end in spans)


def _negated(before):
    return bool(_NEGATED.search(before)) and not (_ASIDE.search(before) or _NOT_ONLY.search(before))


def refused(request):
    """Names whose keyword appears in the request, and only where it says not to: "do not rethink this workflow"."""
    if not isinstance(request, str):
        return set()
    quoted, out = _quoted(request), set()
    for name, entry in GUIDANCE.items():
        found = [match for match in entry["keyword"].finditer(request) if not quoted(match)] if "named" in entry else []
        if found and all(_negated(request[:match.start()]) for match in found):
            out.add(name)
    return out


def matching(request):
    """Names whose narrow keyword appears in the request. "Don't rethink the report" does not count as one."""
    if not isinstance(request, str):
        return []
    quoted = _quoted(request)
    return [name for name, entry in GUIDANCE.items()
            if any(not quoted(match) and ("named" not in entry or not _negated(request[:match.start()]))
                   for match in entry["keyword"].finditer(request))]


def explicit(request):
    """What the operator asked for in their own words: [] for ordinary analysis, [name] for a text, else None.

    Declining a text is a choice of none too, and as final: "no methodology review, please" is not undone by
    the keyword in it or by a selector's reply. Only another text
    asked for by name still stands.
    """
    if not isinstance(request, str):
        return None
    if _ORDINARY.search(request):
        return []
    declined, quoted = False, _quoted(request)
    for name, entry in GUIDANCE.items():
        for match in entry["asks"].finditer(request):
            before = request[:match.start()]
            if _ASIDE.search(before) or quoted(match):
                continue  # "Why not do a methodology review?" neither asks for the text nor declines it.
            if not _NEGATED.search(before):
                return [name]
            declined = True
        declined = declined or any(_DECLINED.search(request[:match.start()]) and not _ASIDE.search(request[:match.start()])
                                   for match in entry.get("named", entry["keyword"]).finditer(request))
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
        return {"source": "automatic", "selected": arrange([name for name in nominated if name not in refused(request)])}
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
