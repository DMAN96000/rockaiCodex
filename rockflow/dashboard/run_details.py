"""Everything recorded about one run, as one text to paste into another assistant when asking for help with it.

Unlike the troubleshooting bundle, which holds only identifiers and numbers, this holds the project's own words, code and
test output. It is built from the records on screen: nothing is run, asked or written. Text that looks like a credential
is masked. That is a pattern match, not a guarantee, so the button says what the text holds. No Streamlit here.
"""
import re

from . import view as V

MASK = "[masked]"
LIMIT = 120000  # Characters of one patch. Its complete file is offered under Changes.
OUTPUT = 20000  # Characters of one check's output.
_SECRET_NAME = r"[\w.-]*(?:passwo?r?d|passwd|secret|token|api[_-]?key|access[_-]?key|private[_-]?key|credential)s?"
_SECRETS = (
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)", re.S), MASK),
    (re.compile(r"(?i)\b(bearer|basic)\s+[\w.~+/-]{6,}=*"), r"\1 " + MASK),
    (re.compile(r"\b(?:sk-[\w-]{16,}|gh[a-z]_\w{20,}|github_pat_\w{20,}|glpat-[\w-]{16,}|xox[a-z]-[\w-]{10,}|"
                r"A[KS]IA[A-Z0-9]{16}|AIza[\w-]{30,}|eyJ[\w-]{5,}\.[\w-]{5,}\.[\w-]{5,})"), MASK),
    (re.compile(r"(\b[a-z][a-z0-9+.-]*://[^\s:/@]*:)[^\s/@]+(?=@)", re.I), r"\1" + MASK),
    # A quoted value after a name such as password, in code, JSON or a log. A call or a variable there is code: kept.
    (re.compile(r"(?i)(" + _SECRET_NAME + r"[\"']?\s*[:=]\s*[a-z]{0,2})([\"'])(?:(?!\2)[^\n]){4,}\2"), r"\1\2" + MASK + r"\2"),
    # The same without quotes: an environment setting (DB_PASSWORD=...) or a line that states one (password: ...).
    (re.compile(r"\b([A-Z0-9_]*(?:PASSWORD|SECRET|TOKEN|API_?KEY|ACCESS_KEY|CREDENTIAL)S?=)[^\s\"'()\[\]{}]{4,}"), r"\1" + MASK),
    (re.compile(r"(?i)\b((?:password|passwd|secret|api[_-]?key)\s*:\s*)(?![\"'\[])[^\s()\[\]{},]{6,}(?=\s|$)"), r"\1" + MASK),
)


def masked(text):
    for pattern, replacement in _SECRETS:
        text = pattern.sub(replacement, text)
    return text


def _cut(text, limit, keep_end=False):
    if len(text) <= limit:
        return text
    note = f"[{len(text) - limit} characters left out]"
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
    lines = [summary]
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


def _attempt(attempt, last):
    lines = [f"### Attempt {attempt.get('number', '')}", attempt.get("summary", "")]
    for row in attempt.get("checks") or []:
        outcome = V.check_outcome(row)
        counts = [f"{row['tests_run']} tests"] if row.get("tests_run") is not None else []
        counts += [f"{row['tests_skipped']} skipped"] if row.get("tests_skipped") else []
        lines.append(f"- Check {row['name']}: {outcome}" + (f" ({', '.join(counts)})" if counts else ""))
        output = (row.get("error", "") + "\n" + row.get("output", "")).strip()
        if outcome != "Passed" and output:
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
    for observed in V.ui_observations(proof):
        lines.append(_block(observed))
    return "\n".join(lines)


def text(record, *, project, patch=None, bundle=""):
    """The whole run as Markdown. record: a turn as Workspace.view gives it. patch: Workspace.candidate_patch's reading."""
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
        shown = {"changes": lambda: _block(_cut(patch["diff"], LIMIT), "diff"),
                 "none": lambda: "The candidate is identical to its base."}.get(
                     patch["state"], lambda: "The exact patch is unavailable. " + patch.get("reason", ""))
        parts.append(("Changes", patch["label"] + "\n" + shown()))
    attempts = run.get("attempts") or []
    if attempts:
        parts.append(("Checks and review", "\n\n".join(_attempt(item, item is attempts[-1]) for item in attempts)))
    if run.get("proof_of_fix"):
        parts.append(("Proof", _proof(run)))
    earlier = [f"- {item.get('id', '')}: {item.get('status', '')}. {item.get('error') or ''}" for item in record.get("earlier") or []]
    if earlier:
        parts.append(("Earlier runs of this request", "\n".join(earlier)))
    if bundle:
        parts.append(("Troubleshooting bundle", _block(bundle)))
    return masked("\n\n".join((f"## {title}\n" if title else "") + body for title, body in parts)) + "\n"
