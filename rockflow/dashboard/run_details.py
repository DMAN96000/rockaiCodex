"""Everything recorded about one run, as one text to paste into another assistant when asking for help with it.

Unlike the troubleshooting bundle, which holds only identifiers and numbers, this holds the project's own words, code and
test output. It is built from the records on screen: nothing is run, asked or written. Text that looks like a credential
is masked. That is a pattern match, not a guarantee, so the button says what the text holds. No Streamlit here.
"""
import functools
import re

from . import view as V

MASK = "[masked]"
LIMIT = 120000  # Characters of one patch. Its complete file is offered under Changes.
OUTPUT = 20000  # Characters of one check's output.
# A name that says its value is a credential. Only its end is matched, so api_token, db_password and X-Api-Key count too.
_NAME = (r"(?:passwo?r?d|passwd|passphrase|pwd|secret|token|credential|"
         r"(?:api|access|private|secret|account|signing|encryption|shared)[_ -]?key)s?(?:[_-]?\d{1,3}|[_-](?:value|key))?")
_IS = r"[ \t]{0,8}(?:[:=]=?|=>)[ \t]{0,8}"
_TYPED = r"(?:[ \t]{0,8}:[ \t]{0,8}[\w.\[\], |]{1,60}(?==))?"  # password: str = "..."
_KEY = _NAME + r"\\*[\"']?\]?" + _TYPED + _IS
_PEM_BEGIN = r"-----BEGIN [A-Z ]{0,40}PRIVATE KEY(?: BLOCK)?-----"
_PEM_END = re.compile(r"-----END [A-Z ]{0,40}PRIVATE KEY(?: BLOCK)?-----")
_PEM_LINE = re.compile(r"[\s+>|-]*[A-Za-z0-9+/=]+\s*\Z")
# Written after such a name in code: not a credential itself.
_CODE_WORDS = {"str", "bytes", "int", "bool", "none", "true", "false", "null", "any", "object", "string", "optional", "not",
               "await", "lambda", "yield", "new"}
_CODE_OWNERS = {"self", "cls", "os", "sys", "st", "args", "config", "settings", "request", "options"}


def _bare(match):
    """A value without quotes. A call, an index, a type, a passed-on variable or a count of tokens is code: kept."""
    name, value = match["name"].lower(), match["value"]
    after = match.string[match.end():match.end() + 1]
    owner, _, last = value.rpartition(".")
    if (after in ("(", "[") and after or value.lower() in _CODE_WORDS or name.endswith("tokens") and value.isdigit()
            or last.lower() == name and owner.split(".")[0] in _CODE_OWNERS | {""}):
        return match[0]
    return match["key"] + MASK


def _line(match):
    """The rest of a line that states a value of several words, unless it reads as code."""
    return match[0] if re.search(r"[()\[\]{}=]", match[2]) else match[1] + MASK


# In this order. Each is bounded, so long text without credentials takes time in proportion to its length.
_SECRETS = (
    (re.compile(_PEM_BEGIN + r"(?:(?!-----BEGIN ).)*?-----END [A-Z ]{0,40}PRIVATE KEY(?: BLOCK)?-----", re.S), MASK),
    # One that never ends: its header and the lines after it that can be key material.
    (re.compile(_PEM_BEGIN + r"(?:[ \t\"',)]*(?:\\r|\\n|\r?\n)+[ \t+>|\"'-]*(?:[\w-]{1,20}: [^\n\\]*|[A-Za-z0-9+/=]*)"
                r"(?=[ \t\"',)]*(?:\\[rn]|\r?\n|\Z)))*"), MASK),
    (re.compile(r"(?i)\b(bearer|basic)[ \t]+[\w.~+/-]{6,}=*"), r"\1 " + MASK),
    (re.compile(r"(?i)\b((?:proxy-)?authorization[\"']?[ \t]{0,8}[:=][ \t]{0,8}[\"']?(?:token|apikey|digest|negotiate)[ \t]+)[^\s\"']+"),
     r"\1" + MASK),
    (re.compile(r"(?im)\b((?:set-)?cookie[\"']?:[ \t]*)[^\n]{4,}"), r"\1" + MASK),
    (re.compile(r"\b(?:sk-[\w-]{16,}|[sr]k_(?:live|test)_[\w-]{10,}|npm_[\w-]{10,}|gh[a-z]_\w{20,}|github_pat_\w{20,}|glpat-[\w-]{16,}|xox[a-z]-[\w-]{10,}|"
                r"A[KS]IA[A-Z0-9]{16}|AIza[\w-]{30,}|eyJ[\w-]{5,2000}\.[\w-]{5,4000}\.[\w-]{5,})"), MASK),
    (re.compile(r"(://[^\s:/@]{0,200}:)[^\s/\"']{1,500}(?=@)"), r"\1" + MASK),
    # Quoted, in code, JSON or a log, also where the quotes themselves are escaped. One that never closes ends with its
    # line. Text already masked is closed again, so a second pass changes nothing.
    (re.compile(r"(?is)(" + _KEY + r"[a-z]{0,2})(\"\"\"|\'\'\').+?(?:\2|\Z)"), r"\1\2" + MASK + r"\2"),
    (re.compile(r"(?i)(" + _KEY + r"[a-z]{0,2})(\\+[\"'])(?:(?!\2)[^\n])+(?:\2|$)", re.M), r"\1\2" + MASK + r"\2"),
    (re.compile(r"(?i)(" + _KEY + r"[a-z]{0,2})([\"'])(?:\\[^\n]|(?!\2)[^\\\n])+(?:\2|\\?$)", re.M), r"\1\2" + MASK + r"\2"),
    (re.compile(r"(?i)(<[\w:.-]{0,40}?" + _NAME + r">)[^<\n]+"), r"\1" + MASK),
    (re.compile(r"(?i)((?<![\w-])--?[\w-]{0,40}?" + _NAME + r"[ \t]+)(?![-\[])[^\s\"']+"), r"\1" + MASK),
    (re.compile(r"(?im)^([ \t+>-]{0,40}[\w.-]{0,40}?" + _NAME + r"[ \t]?:[ \t]{1,8})([^\s\"'\[({][^\s]*[ \t]+[^\n]*)$"), _line),
    (re.compile(r"(?i)(?P<key>(?P<name>" + _NAME + r")\\*[\"']?\]?" + _IS + r")(?P<value>(?!=)[^\s\"',;&<>()\[\]{}\\]+)"), _bare),
)


def _key_ends(text):
    """Masks the lines of a private key whose beginning was already cut from the recorded text."""
    if not _PEM_END.search(text):
        return text
    kept = []
    for line in text.split("\n"):
        if _PEM_END.search(line):
            while kept and kept[-1] != MASK and _PEM_LINE.match(kept[-1]):
                kept.pop()
            line = _PEM_END.sub(MASK, line)
        kept.append(line)
    return "\n".join(kept)


@functools.lru_cache(maxsize=16)  # The page is drawn again on every click, with the same run on it.
def masked(text):
    for pattern, replacement in _SECRETS:
        text = pattern.sub(replacement, text)
    return _key_ends(text)


def _cut(text, limit, whole=0, keep_end=False):
    """whole: how long the text was, when only its beginning was passed."""
    if max(len(text), whole) <= limit:
        return text
    note = f"[{max(len(text), whole) - limit} characters left out]"
    if not keep_end:
        return text[:limit] + "\n" + note
    head = limit // 4  # What failed is at the end; how it began is still worth a little.
    return text[:head] + "\n" + note + "\n" + text[-(limit - head):]


def _block(text, language=""):
    fence = "`" * max(3, 1 + max(map(len, re.findall(r"`+", text)), default=0))
    return f"{fence}{language}\n{text.rstrip()}\n{fence}"


def _list(items):
    return "\n".join(f"- {item}" for item in items)


def _answer(record):
    problem = V.answer_problem(record)
    if problem:
        return problem
    summary, findings, verification = V.answer_text(record)
    lines = [summary, *filter(None, [V.long_note(record["run"])])]
    if findings:
        lines += ["Findings:", _list(f"{claim} ({qualification}) {', '.join(evidence)}"
                                     for _, claim, qualification, evidence, _ in findings)]
    options = V.option_actions(record)
    if options:
        lines += ["Options:", _list(f"Option {item['number']}: {item['text']}"
                                    + (f" Held back: {item['reason']}." if item["reason"] else "") for item in options)]
    questions = V.open_items(record)
    if questions:
        lines += ["Still open:", _list(item["text"] for item in questions)]
    return "\n".join(lines + ([f"Suggested verification: {verification}"] if verification else []))


def _withheld(row, visibility):
    """A hidden check's output stays with the operator. An older row does not say, so the project's settings do. Anything
    that is not known to be shown is withheld: an unknown value, and a check the settings no longer have."""
    return (row["visibility"] if "visibility" in row else (visibility or {}).get(row["name"])) not in ("visible", "contract-only", "")


def _attempt(attempt, last, visibility):
    lines = [f"### Attempt {attempt.get('number', '')}", attempt.get("summary", "")]
    for row in attempt.get("checks") or []:
        outcome = V.check_outcome(row)
        counts = [f"{row['tests_run']} tests"] if row.get("tests_run") is not None else []
        counts += [f"{row['tests_skipped']} skipped"] if row.get("tests_skipped") else []
        lines.append(f"- Check {row['name']}: {outcome}" + (f" ({', '.join(counts)})" if counts else ""))
        # Masked before it is cut: a cut can take away the part that shows what the rest is.
        output = masked((row.get("error", "") + "\n" + row.get("output", "")).strip())
        if outcome != "Passed" and output and _withheld(row, visibility):
            lines.append("  Output withheld: this check is hidden, or its visibility is unknown. The Checks tab has it.")
        elif outcome != "Passed" and output:
            lines.append(_block(_cut(output, OUTPUT if last else OUTPUT // 4, keep_end=True)))
    review = attempt.get("review")
    if review:
        lines.append(f"- Independent review: {'passed' if review['verdict'] == 'pass' else 'blocked'}. {review.get('summary', '')}")
        lines += [f"  - {finding.get('path', '')}: {finding.get('issue', '')}" for finding in review.get("findings") or []]
        lines += [f"  - Earlier finding {item.get('id', '')}: {'resolved' if item.get('resolved') else 'still open'}. "
                  f"{item.get('evidence', '')}" for item in review.get("assessments") or []]
    return "\n".join(filter(None, lines))


def _proof(run):
    proof, copy = run["proof_of_fix"], V.proof_copy(run)
    lines = [f"{copy[0]}. {copy[2]}"] if copy else []
    lines.append(f"Status {proof.get('status')}, category {proof.get('category', 'unrecorded')}, "
                 f"reason code {proof.get('reason_code', 'unrecorded')}. {proof.get('reason') or ''}")
    for title, field in (("Failed before, pass now", "fail_to_pass"), ("Passed on both", "pass_on_both"), ("Warnings", "warnings")):
        if proof.get(field):
            lines += [title + ":", _list(proof[field])]
    if V.page_steps(run):
        lines += ["Try it yourself:", _list(V.page_steps(run))]
    for observed in V.ui_observations(proof):
        lines.append(_block(observed))
    return "\n".join(lines)


def text(record, *, project, patch=None, bundle="", visibility=None):
    """The whole run as Markdown. record: a turn as Workspace.view gives it. patch: Workspace.candidate_patch's reading.
    visibility: Workspace.check_visibility, for rows recorded before a check's visibility was."""
    run, status = record.get("run") or {}, record["status"]
    parts = [("", "# RockFlow run details\nContains project code, messages and test output. Text that looks like a "
                  "credential is masked.\n\n"
                  f"Project: {project}\nOutcome: {status['label']}" + (f". {status['detail']}" if status.get("detail") else ""))]
    blocker = run.get("blocker") or {}
    why = [value for value in (run.get("error"), blocker.get("reason"), blocker.get("action")) if value]
    if why:
        parts.append(("Why it stopped", "\n".join(dict.fromkeys(why))))
    parts.append(("Request", record["message"]))
    intake, answers = record["turn"].get("answers") or [], run.get("answers") or []
    pairs = answers if answers[:len(intake)] == intake else intake + answers
    asked = [f"RockFlow: {pair['question']}\nAnswer: {pair['answer']}" for pair in pairs]
    if status.get("question"):
        asked.append(f"RockFlow: {status['question']}\nNot answered yet.")
    if asked:
        parts.append(("Questions and answers", "\n\n".join(asked)))
    if run.get("analysis"):
        parts.append(("Answer", _answer(record)))
    plan = run.get("plan")
    if plan:
        parts.append(("Plan", "\n".join([plan["summary"], _list(plan.get("steps") or []),
                                         "Files it may change: " + ", ".join(plan.get("paths") or [])])))
    if patch:
        # Masked with a margin past the cut, so a credential there is masked whole however long the patch is.
        shown = {"changes": lambda: _block(_cut(masked(patch["diff"][:LIMIT + OUTPUT]), LIMIT, len(patch["diff"])), "diff"),
                 "none": lambda: "The candidate is identical to its base."}.get(
                     patch["state"], lambda: "The exact patch is unavailable. " + patch.get("reason", ""))
        parts.append(("Changes", patch["label"] + "\n" + shown()))
    attempts = run.get("attempts") or []
    if attempts:
        parts.append(("Checks and review", "\n\n".join(_attempt(item, item is attempts[-1], visibility) for item in attempts)))
    if run.get("proof_of_fix"):
        parts.append(("Proof", _proof(run)))
    earlier = [f"- {item.get('id', '')}: {item.get('status', '')}. {item.get('error') or ''}" for item in record.get("earlier") or []]
    if earlier:
        parts.append(("Earlier runs of this request", "\n".join(earlier)))
    if bundle:
        parts.append(("Troubleshooting bundle", _block(bundle)))
    # Each part by itself first, so that a key that never ends in one part takes nothing of the next.
    return masked("\n\n".join((f"## {title}\n" if title else "") + masked(body) for title, body in parts)) + "\n"
