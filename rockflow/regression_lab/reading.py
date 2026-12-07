"""A second reading of a problem report: what the result should be once the problem is fixed.

One read-only model call in the review role, with the lab's own instructions. It is given the report in the
operator's words, the example's input, what the unchanged project returned for it (when that was observed and
confirmed) and a few examples the project already keeps, to show how inputs and results are written. It is
never given the candidate, the plan, the proposed expected result or the implementer's summary, so that its
answer can disagree with them. It is not independent in any stronger sense: it is the model the project's
reviews use, the engine's review call adds the project's notes and decisions to what it sees, and it can make
the same wrong guess the implementer made. So the reading grants nothing and removes nothing: a disagreement
becomes one question for the operator, and agreement changes nothing the card says.
"""
from ..core import Stop, object_keys, text

MARKER = "regression_lab"  # The context key a model adapter can recognise this request by.
LIMIT = 256

PROMPT = """You are a second reader for a regression check. You did not write the change that is being
checked, and you are not shown it.

The context holds regression_lab: a problem report in the operator's own words (report), one input for the
project's example harness (input), what the unchanged project returns for that input today (observed_today,
or null when it was not observed) and examples the project already keeps (known_examples), which show how
inputs and results are written.

From the report alone, decide what the input should give once the reported problem is fixed. Do not guess
what a fix does. Reply with one JSON object and nothing else:

{"shows_reported_problem": true when what the unchanged project returns today is the problem the report
   describes, false when it is something else such as an unrelated error, null when observed_today is null,
 "behavior": one plain sentence in the operator's terms saying what should happen, with no code or test names,
 "expected": the exact result the input should give once the problem is fixed, written the way the known
   results are written, or null when the report does not settle it,
 "alternatives": up to two other exact results the report could equally mean, [] when the report settles it,
 "variations": up to two other inputs that show the same problem, each {"input": ..., "expected": ...} with
   the exact result it should give once the problem is fixed, [] when you are not sure of any}"""


def _result(value, label):
    """An exact result: it may be empty, and it has to be text the lab's record can store."""
    if not isinstance(value, str) or len(value) > LIMIT or "\0" in value:
        raise Stop(f"{label} must be a result of at most {LIMIT} characters")
    try:
        value.encode("utf-8")
    except UnicodeError as exc:
        raise Stop(f"{label} must be valid UTF-8 text") from exc
    return value


def validate(value):
    object_keys(value, ("shows_reported_problem", "behavior", "expected", "alternatives"), ("variations",))
    if value["shows_reported_problem"] not in (True, False, None):
        raise Stop("shows_reported_problem must be true, false or null")
    # The engine's bookkeeping for the review role reads a verdict from every reply. A reading judges no
    # candidate, so it is recorded as what it is.
    reading = dict(verdict="reading", shows_reported_problem=value["shows_reported_problem"],
                   behavior=" ".join(text(value["behavior"], "behavior", 300).split()),
                   expected=None if value["expected"] is None else _result(value["expected"], "expected"))
    alternatives = value["alternatives"]
    if not isinstance(alternatives, list) or len(alternatives) > 2:
        raise Stop("alternatives must be a list of at most two results")
    reading["alternatives"] = [_result(item, "alternatives") for item in alternatives]
    variations = value.get("variations", [])
    if not isinstance(variations, list) or len(variations) > 2:
        raise Stop("variations must be a list of at most two inputs with their results")
    reading["variations"] = [dict(input=text(object_keys(item, ("input", "expected"))["input"], "variation input", LIMIT),
                                  expected=_result(item["expected"], "variation expected")) for item in variations]
    return reading


def ask(engine, record, report, example, today, known):
    """One call, tried again once if the reply cannot be used. Raises Stop when no reading was obtained."""
    context = {MARKER: {"report": report, "input": example["input"], "observed_today": today,
                        "known_examples": [dict(input=row["input"], expected=row["expected"]) for row in known[-5:]]}}
    return engine._ask("review", context, None, record, validate, prompt=PROMPT, attempts=2)
