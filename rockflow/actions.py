"""What each option of an analysis would lead to, read from its wording and recorded with the analysis.

There are four kinds: discuss or clarify, collect evidence, prepare an evaluation, implement a change. The
reading is deliberately conservative. An option is an implementation only when it plainly asks for a change
to the repository; a number, an abstract "fix" or "improve", a method worth trying, a request for data and an
experiment are not that. Anything unclear is a discussion: no button is better than a misleading one.

The analysis reply has no field that ties an option to the findings behind it, so support is judged by the
smallest rule that field-less structure allows; see unsupported(). Nothing here reads or writes a record.
"""
import re

from .continuity import ASSUMED, EXPERIMENT

DISCUSS, EVIDENCE, EVALUATE, IMPLEMENT = "discuss_or_clarify", "collect_evidence", "prepare_evaluation", "implement_change"
KINDS = (DISCUSS, EVIDENCE, EVALUATE, IMPLEMENT)

# A file path, a quoted identifier, a call, a snake_case or camelCase name: the option names code.
_CODE = re.compile(r"`[^`]+`|\b[\w./-]+\.(?:py|js|jsx|ts|tsx|sql|json|csv|html?|css|md|ya?ml|toml|ini|cfg|sh|ipynb|java|go|rs|rb|"
                   r"c|cc|cpp|h|hpp|php|kt|swift|scala|txt|xml)\b|\b\w+\(\)|\b[a-z][a-z0-9]*(?:_[a-z0-9]+)+\b|\b[a-z]+[A-Z]\w*\b")
# An instruction to edit, as the first word, and a thing in a repository to edit.
_EDIT = re.compile(r"^\W*(?:(?:option|recommendation)\s*\d+\s*[:.-]\s*)?(?:add|remove|delete|rename|replace|rewrite|refactor|move|"
                   r"extract|introduce|create|write|implement|update|modify|change|fix|correct|guard|validate|reject|show|"
                   r"display|hide|mark|store|persist|log|warn|raise|document|test|cover|enforce|require)\b", re.I)
_ARTIFACT = re.compile(r"\b(?:functions?|class(?:es)?|modules?|files?|scripts?|tests?|columns?|fields?|parameters?|arguments?|"
                       r"flags?|config(?:uration)?|settings?|constants?|variables?|quer(?:y|ies)|schemas?|migrations?|"
                       r"endpoints?|handlers?|routes?|templates?|validations?|checks?|guards?|mappings?|lookups?|logic|code|"
                       r"implementation|branch(?:es)?|conditions?|helpers?|wrappers?|interfaces?|api|cli|commands?|"
                       r"warnings?|exceptions?|messages?|imports?|regex(?:es)?|enums?|index(?:es)?)\b", re.I)
# Wording that puts a change off, or only says what code could do.
_HEDGE = re.compile(r"\b(?:could|might|may want|would|consider|eventually|later|in (?:the )?future|at some point|possibly|"
                    r"perhaps|if needed|once (?:it|that|this|the|a)|before (?:changing|deciding))\b", re.I)
_EVALUATE = re.compile(r"\b(?:experiments?|evaluat\w+|pilot\w*|benchmark\w*|back-?test\w*|a/b|trial|(?:held|hold)[- ]out|"
                       r"labell?ed sample|sample of|measure (?:how|whether|the (?:share|rate|accuracy|error|difference|impact|"
                       r"effect|size|number))|compare .{0,60}\b(?:on|against|with|over) the same)\b", re.I)
_EVIDENCE = re.compile(r"\b(?:collect|obtain|gather|supply|provide|request|export|retrieve|acquire)\b.{0,80}\b(?:labels?|"
                       r"histor(?:y|ies)|records?|data|samples?|exports?|logs?|evidence|lists?|vocabular(?:y|ies)|notes?|"
                       r"examples?|figures|numbers|counts?)\b|\bhuman[- ](?:reviewed|labell?ed|checked)\b"
                       r"|\bnot (?:currently |yet )?in (?:the )?(?:repository|scope)\b"
                       r"|\b(?:missing|absent) (?:\w+ ){0,2}(?:histor(?:y|ies)|data|records?|labels?|evidence)\b"
                       r"|\bconfirm the\b.{0,60}\b(?:vocabular(?:y|ies)|values|list)\b|\bask\b.{0,40}\bfor\b", re.I)
_DISCUSS = re.compile(r"\b(?:clarif\w+|decid\w+|discuss\w*|agree\w*|define what|confirm with|check with|talk to|consult\w*|"
                      r"whether|challenge|explain)\b|\?\s*$|^\W*(?:should|is|are|does|do|what|which|who|when|why|how|can|"
                      r"could|would)\b|\b(?:keep|leave)\b.{0,30}\b(?:current|existing|as (?:is|it is|they are))\b"
                      r"|\bdo nothing\b|\bno change\b", re.I)
# How an option says that it rests on an assumption, and how it cites findings by number.
_ASSUMES = re.compile(r"\b(?:assuming|on the assumption|if we assume|presum(?:ing|ably)|taking (?:it|that) as given)\b", re.I)
_CITES = re.compile(r"\bfindings?\s+\d{1,2}(?:\s*(?:,|and|&)\s*\d{1,2})*", re.I)


def classify(text):
    """The kind an option's wording points at. Unclear wording, and wording that points two ways, is a discussion."""
    if not isinstance(text, str) or not text.strip():
        return DISCUSS
    prose = _CODE.sub(" ", text)  # A function called evaluate() is code, not an evaluation.
    edit = bool(_EDIT.search(text)) and bool(_CODE.search(text) or _ARTIFACT.search(prose)) and not _HEDGE.search(prose)
    if _EVALUATE.search(prose):
        return DISCUSS if edit else EVALUATE
    if _EVIDENCE.search(prose):
        return DISCUSS if edit else EVIDENCE
    if _DISCUSS.search(prose):
        return DISCUSS
    return IMPLEMENT if edit else DISCUSS


def open_kind(text):
    """The kind of an open question: a numbered experiment, missing evidence, or something to discuss. Never a change."""
    if isinstance(text, str) and EXPERIMENT.match(text):
        return EVALUATE
    return EVIDENCE if isinstance(text, str) and _EVIDENCE.search(text) else DISCUSS


def unsupported(analysis, number=None):
    """Why an analysis, or its option `number`, may not seed a change. "" when it may.

    An assumption is not evidence. An analysis whose findings are all labelled as assumptions supports nothing.
    With mixed findings the reply does not say which finding backs which option, so only what the option itself
    states is used: it is refused when it cites findings by number and all of them are assumptions, or when it
    says it rests on an assumption and cites no other finding. A finding without a label counts as before.
    """
    findings = analysis.get("findings") or []
    if not findings:
        return "The assessment recorded no supported findings to implement."
    backed = {position for position, finding in enumerate(findings, 1) if not ASSUMED.match(finding["claim"])}
    if not backed:
        return ("Every finding in that assessment is labelled as an assumption, and an assumption is not evidence for a "
                "change. Ask what evidence would support it, or describe the change you want directly.")
    options = [analysis["recommendation"], *analysis.get("alternatives", [])]
    if type(number) is int and 1 <= number <= len(options):
        text = options[number - 1]
        cited = {int(digits) for match in _CITES.finditer(text) for digits in re.findall(r"\d{1,2}", match[0])}
        stated = bool(ASSUMED.match(text) or _ASSUMES.search(text))
        if (cited and not cited & backed) or (stated and not cited & backed):
            return (f"Recommendation {number} rests on an assumption, not on a finding read from the source, and an "
                    "assumption is not evidence for a change. Ask what evidence would support it, or describe the change "
                    "you want directly.")
    return ""


def next_actions(analysis):
    """{"options", "open_questions"}: the kind of every option and open question of a completed analysis.

    An option worded as a change is still a discussion when the analysis does not support it.
    """
    options = [analysis["recommendation"], *analysis.get("alternatives", [])]
    kinds = []
    for number, text in enumerate(options, 1):
        kind = classify(text)
        kinds.append(DISCUSS if kind == IMPLEMENT and unsupported(analysis, number) else kind)
    return {"options": kinds, "open_questions": [open_kind(text) for text in analysis.get("open_questions", [])]}


def of(run):
    """The kinds for a recorded analysis: as recorded when it finished, else read from its wording now.

    A record made before kinds were recorded, or one that no longer fits its analysis, is read conservatively
    here every time. Nothing is written back.
    """
    read = next_actions(run["analysis"])
    recorded = run.get("next_actions")
    if isinstance(recorded, dict):
        for field, allowed in (("options", KINDS), ("open_questions", (DISCUSS, EVIDENCE, EVALUATE))):
            kinds = recorded.get(field)
            if isinstance(kinds, list) and len(kinds) == len(read[field]) and all(kind in allowed for kind in kinds):
                read[field] = list(kinds)
    return read
