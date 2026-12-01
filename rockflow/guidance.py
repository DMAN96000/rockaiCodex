"""Short specialist guidance added to one analysis. Instruction text only: nothing here runs.

A guidance text is engine-owned prose appended to the analysis role's system prompt for a single
request. The intake role may name one, and a narrow keyword covers a request whose routing reply
names none or that never reaches intake. A model can only supply a name: the text always comes
from this registry, and it changes the method of an analysis, never its reply format, its evidence
rules or what the engine permits.

The texts are written for RockFlow. `methodology-review` restates, in its own words, common
practice for reviewing an analytical method: keep kinds of statement apart, start from the
simplest credible baseline, fix the measure and the difference that matters before running
anything, and look for the usual ways a method misleads.
"""
import re


MAX_BYTES = 3600   # Per text, in UTF-8. Every analysis call of a guided run carries the text.
MAX_SELECTED = 2   # Per request.

GUIDANCE = {
    "methodology-review": {
        "use_when": "the message asks whether a method, metric, model or analytical approach is sound, what its "
                    "weaknesses are, or which experiments would test an alternative",
        # Deliberately narrow: "method" and "approach" are everyday words in code requests.
        "keyword": re.compile(r"\bmethodolog", re.IGNORECASE),
        "text": """Methodology review. Apply this only if the request asks you to evaluate a method, metric, model or analytical approach; otherwise ignore it. The reply format, the evidence rules and the permissions are unchanged.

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

6. Propose an experiment only where its result would change the decision. Give the question it settles; the comparison (current method against one alternative on the same inputs, one change at a time); the measure, defined so two people would compute the same number; the difference that would matter, fixed before anything runs; the data needed and whether the repository has it. Use a held-out or later period for anything tuned on history. A difference inside run-to-run variation is not an improvement. Say what cannot be tested.

Reply mapping. summary: the verdict, what is done well and the most important weakness, in two or three sentences. findings: at most six, one or two sentences each; weaknesses go here. recommendation: your next step and why. alternatives: at most two other options. tradeoffs: one per option, in option order. open_questions: up to four experiments first, numbered "Experiment 1:", "Experiment 2:", then anything only the user can answer. verification: one sentence naming the experiment to run first, or what to check if you propose none.""",
    },
}


def known(value):
    """The registry names in a model-supplied or recorded value, in order, at most MAX_SELECTED. Never raises."""
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, (list, tuple)):
        return []
    names = []
    for item in value:
        if isinstance(item, str) and item in GUIDANCE and item not in names:
            names.append(item)
    return names[:MAX_SELECTED]


def matching(request):
    """Names whose narrow keyword appears in the request."""
    found = [name for name, entry in GUIDANCE.items() if isinstance(request, str) and entry["keyword"].search(request)]
    return found[:MAX_SELECTED]


def select(nominated, request):
    """The guidance for one new analysis: the names intake nominated, else the keyword match."""
    return known(nominated) or matching(request)


def recorded(state):
    """The guidance names a run record lists, for display: what the run was given. Tolerates a hand-edited record."""
    value = state.get("guidance") if isinstance(state, dict) else None
    if isinstance(value, str):
        value = [value]
    return [name for name in value if isinstance(name, str)] if isinstance(value, list) else []


def intake_suffix():
    """Appended to the intake role's system prompt while the registry holds a text. "" when it is empty.

    It offers an optional addition to an analysis reply and says that it never decides the action.
    """
    if not GUIDANCE:
        return ""
    return ("\n\nGuidance texts never change which action applies. Only when you return the analysis action and one "
            'of these texts clearly fits the message, you may extend that reply to {"action":"analysis","guidance":["name"]} '
            "with at most " + str(MAX_SELECTED) + " names.\n"
            + "\n".join(f"- {name}: {entry['use_when']}." for name, entry in GUIDANCE.items()))


def analysis_suffix(names):
    """Appended to the analysis role's system prompt for one run. "" when nothing was selected."""
    texts = [GUIDANCE[name]["text"] for name in known(names)]
    if not texts:
        return ""
    return "\n\nSpecialist guidance selected for this request:\n\n" + "\n\n".join(texts)
