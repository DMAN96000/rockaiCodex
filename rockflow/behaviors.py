"""What a new or changed test should check, confirmed by the project owner in plain words before anything is written.

The planner states each behavior its tests would assert. RockFlow asks about those the owner has not confirmed before,
once, and holds the work to the answer: the tests must assert the confirmed value, and the independent review compares
every changed test with it. A yes about an existing test opens that one expectation for that request and nothing else.
What may then change in the file, and how it is shown, stays with rockflow.evolution.

Confirmed behaviors are kept per project, beside its notes. They are what the owner said, never what a model read.
"""
import ast
import copy
from hashlib import sha256
import json
from pathlib import PurePosixPath
import re

from . import evolution, guidance
from .core import Stop, load, lock, now, object_keys, save, text
from .verification import bounded_parse

MOST = 6  # Behaviors in one question. More are more than one change.
ROUNDS = 4
KEPT = 200
GIVEN = 40
WORDS = ("situation", "expected", "example")

INSTRUCTIONS = (
    "The project owner decides what tests check. When this change adds a test or changes what one expects, also return "
    "\"behaviors\": one row per behavior those tests will assert, at most 6. RockFlow asks the owner about them before any edit. "
    "Each row: {\"situation\":\"when it happens, in the words of someone who uses the program\",\"expected\":\"what should "
    "happen\",\"example\":\"one concrete made-up input or action\",\"value\":the exact literal the test will assert for that "
    "example (a JSON string, number, true, false, null, list or object; leave it out only when no literal is asserted, such as an error),"
    "\"today\":\"what happens now if this changes it, otherwise an empty string\"}. Write no file name, test name, code, hash or diff in these "
    "words. Read the existing tests first. When the request contradicts one, plan that file and add to its row "
    "\"changes_test\":\"path::Class.method\" and \"old_value\": the literal it asserts now. Only that expectation may change, and only "
    "after the owner's yes. Give one row for each expectation that changes, also when two in one test change alike. An assertion inside a loop or a table cannot be "
    "changed. Plan no other existing test, except one that test_evolution lists. When a behavior in confirmed_behaviors is the one a test will "
    "assert, return {\"confirmed\":\"its id\"} for it and nothing else, so the owner is not asked again. When this request "
    "changes a confirmed behavior, add \"supersedes\":\"its id\" to the new row. "
    "confirmed_behaviors are the owner's own decisions. What you only read from the code is inferred, not confirmed. "
    "Return \"behaviors\":[] when no test is added and no expectation changes.")
FILES = (
    "The selected option bounds the files that may change. A test it needs may be planned without asking. When the option cannot "
    "work without another file, plan that file and add \"extra_files\":[{\"path\":\"the exact path\",\"why\":\"what it is for and "
    "why the change needs it, in plain words\"}]. Name all of them at once. RockFlow asks the owner about exactly these files: do not "
    "return a question for it, and never plan one the owner refused.")
KEPT_ROWS = (
    "The project owner corrected only the scenarios their last answer names. These others stay exactly as they were shown: RockFlow adds them "
    "to your plan itself. Return behaviors rows only for what was corrected, and plan the files that all of them need.")
HOLD = (
    "The project owner confirmed these behaviors. Write the tests for exactly these, and assert each "
    "given value directly with that literal. Do not assert another result for them. In an existing test named by "
    "changes_test, change only that expected value. A test may also pin behavior that stays as it is. In a file "
    "that only their yes opened, change nothing else and add nothing. When the request cannot be done without another changed expectation "
    "in a test, say so in the summary and make that edit: RockFlow asks the owner before anything runs.")
REVIEW = (
    "The project owner confirmed these behaviors. Return behavior_findings with one row per entry of tests, in the same order: "
    "{\"test\":\"copied\",\"behavior\":\"id of the confirmed behavior it asserts, or unchanged when it only pins what the "
    "original already does\",\"matches\":true or false,\"evidence\":\"the assertion and why\"}. matches is false when the "
    "test asserts another result than the owner confirmed, or a new behavior nobody confirmed. Any false blocks.")

_YES = re.compile(
    r"(?:yes|y|yeah|yep|sure|go ahead|ok|okay|correct|right|confirm|confirmed|exactly|looks (?:good|right)|that(?:'|’)?s (?:right|correct|it))"
    r"(?:[\s,.!]+(?:please|thanks|thank you|do|do it|do that|change it|change that|add it|correct|right|exactly|go ahead|looks (?:good|right)|(?:that|it)(?:'|’)?s (?:right|correct|it)))*[\s.!]*", re.I)
_CODE = re.compile(r"::|`|\b[0-9a-f]{12,}\b|\btest_\w+|\bassert\w*\s*\(|^\s*(?:@@|\+\+\+|---)", re.M)


def _id(row):
    return "b" + sha256(json.dumps([row.get(name) for name in (*WORDS, "value")] + ["value" in row], sort_keys=True).encode()).hexdigest()[:10]


def _plain(value, name, names, most=300):
    value = " ".join(text(value, name, most).split())
    named = [word for word in re.findall(r"[\w./-]+\.\w+", value) if PurePosixPath(word.strip("./")).name in names]
    if _CODE.search(value) or named:
        raise Stop(f"{name} is shown to the project owner. Write it without file names, test names, code, hashes or diffs")
    return value


def _value(value, name):
    if len(json.dumps(value)) > 600:
        raise Stop(f"{name} is too long to show. Choose a smaller example")
    return value


def read(rows, known, files):
    """The planner's rows as RockFlow keeps them. files: paths whose names must not appear in the question."""
    if not isinstance(rows, list) or len(rows) > MOST:
        raise Stop(f"behaviors is a list of at most {MOST} rows. Plan a smaller change if it needs more")
    names, by_id, found = {PurePosixPath(path).name for path in files}, {row["id"]: row for row in known}, []
    for row in rows:
        if isinstance(row, dict) and "confirmed" in row:
            object_keys(row, ("confirmed",))
            if row["confirmed"] not in by_id:
                raise Stop("confirmed names no behavior the project owner confirmed. State it as a new row")
            # Its recorded words count, never a retelling of them.
            found.append({**{k: by_id[row["confirmed"]][k] for k in ("id", *WORDS, "value") if k in by_id[row["confirmed"]]},
                          "earlier": True})
            continue
        object_keys(row, WORDS, ("value", "today", "changes_test", "old_value", "supersedes"))
        kept = {name: _plain(row[name], "Behavior " + name, names) for name in WORDS}
        if "value" in row:
            kept["value"] = _value(row["value"], "Behavior value")
        kept["id"] = _id(kept)
        if row.get("today"):
            kept["today"] = _plain(row["today"], "Behavior today", names)
        if row.get("supersedes"):
            if row["supersedes"] not in by_id or row["supersedes"] == kept["id"]:
                raise Stop("supersedes names no other behavior the project owner confirmed")
            kept["supersedes"] = row["supersedes"]
        if row.get("changes_test"):
            if "value" not in kept or "old_value" not in row:
                raise Stop("A row with changes_test also states value and old_value, the literals the test asserts after and before")
            kept.update(changes_test=text(row["changes_test"], "changes_test", 600), old_value=_value(row["old_value"], "old_value"))
            if same(kept["value"], kept["old_value"]):
                raise Stop("value and old_value of a changed expectation are the same")
        elif kept["id"] in by_id:
            kept["earlier"] = True
        found.append(kept)
    if len({(row["id"], row.get("changes_test")) for row in found}) != len(found):
        raise Stop("behaviors repeats a row")
    return found


def test_named(row):
    """(path, (class, method)) of the existing test a row changes, or None."""
    path, separator, name = row.get("changes_test", "").partition("::")
    owner, dot, method = name.partition(".")
    return (path, (owner, method)) if separator and dot else None


def opened(rows):
    """The existing test files the owner's yes in this run opens."""
    return frozenset(test_named(row)[0] for row in rows or () if test_named(row))


def current(source, row):
    """Why the named test does not assert the old value now, or "". The question says what a test expects today."""
    named = test_named(row)
    module = evolution.read_module(source)
    if not named or named[1] not in module.methods:
        return f"{row['changes_test']} is no test of this file"
    if not _revisable(module.methods[named[1]], row):
        if any(same(value, row["old_value"]) for value in asserted(module.methods[named[1]], module.tree)):
            return (f"{row['changes_test']} asserts {json.dumps(row['old_value'])} in a form whose change to {json.dumps(row['value'])} cannot be "
                    "compared, such as a loop, a table or another kind of assertion, so it stays as it is. Return a question that says so if "
                    "the request cannot be done without it")
        return f"{row['changes_test']} does not assert {json.dumps(row['old_value'])} today"
    return ""


# The question.

def shown(value):
    return {True: "yes", False: "no", None: "nothing"}[value] if value is None or isinstance(value, bool) else (
        f"“{value}”" if isinstance(value, str) and value.isprintable() else json.dumps(value, ensure_ascii=False))


def files(rows, wanted):
    """The files a selected option turned out to need, {path: why}. wanted: those its plan names beyond the option."""
    if not isinstance(rows, list) or len(rows) > MOST:
        raise Stop(f"extra_files is a list of at most {MOST} rows")
    found = {}
    for row in rows:
        object_keys(row, ("path", "why"))
        if row["path"] in wanted:
            found[row["path"]] = _plain(row["why"], "extra_files why", {PurePosixPath(path).name for path in wanted})
    return found


def _sentence(words):
    return words if words.rstrip()[-1:] in tuple(".!?") else words.rstrip() + "."


_NUMBERED = re.compile(r"(?:(?:scenario|number|case|example)\s+|#)?([1-9])\s*[:.)]\s+(\S.*)", re.I)
_MORE = re.compile(r"(?<![\w.])[1-9]\s*[:)]\s|\b(?:scenarios?|numbers?|cases?|examples?)\s+[1-9]\b|\b(?:all|both|others?|rest|except)\b", re.I)  # Speaks of another one too.


def corrected(reply, count):
    """The scenarios this answer corrects by their number, or None when it is about anything else. Every line has to start with one
    and speak of no other: which ones are meant is never guessed."""
    found = set()
    for line in filter(str.strip, reply.splitlines()):
        match = _NUMBERED.fullmatch(line.strip())
        number = int(match[1]) if match and not _MORE.search(match[2]) else 0
        if not 1 <= number <= count:
            return None
        found.add(number)
    return found if count > 1 and 0 < len(found) < count else None


def joined(rows, kept):
    """A new plan's rows with the ones the owner left alone, each in its place. Those are the engine's copies: a plan can neither drop nor change one."""
    held = {row["id"] for _, row in kept}
    tests = {(row["changes_test"], json.dumps(row["old_value"], sort_keys=True)) for _, row in kept if row.get("changes_test")}
    rows = [row for row in rows if row["id"] not in held]
    if any((row.get("changes_test"), json.dumps(row.get("old_value"), sort_keys=True)) in tests for row in rows):
        raise Stop("A behaviors row changes an expectation of a scenario the project owner left as it is. Return only the corrected ones")
    same = {(field, " ".join(row[field].casefold().split())) for _, row in kept for field in ("situation", "example")}
    if any((field, " ".join(row[field].casefold().split())) in same for row in rows for field in ("situation", "example")):
        raise Stop("A behaviors row repeats the situation or the example of a scenario the project owner left as it is. Return only the corrected ones")
    for place, row in kept:
        rows.insert(place, row)
    if len(rows) > MOST:
        raise Stop(f"With the scenarios the project owner left as they are, that is more than {MOST}. Return only the corrected ones")
    return rows


# "Show me the expected behavior before coding." Read one sentence at a time. What the program itself is to show, and when, is not that.
_KIND = r"(?:expected|intended|desired|correct|proposed|planned|user-visible|resulting)"
_OUTCOME = (rf"(?:{_KIND}\s+(?:behaviou?rs?|outcomes?|results?|outputs?|scenarios?|examples?|inputs?\s+and\s+outputs?)|(?:behaviou?rs?|scenarios)\b|(?:a\s+few\s+)?examples\b"
            r"|what\s+(?:should|will|would|is\s+(?:expected|supposed)\s+to)\s+happen|how\s+(?:it|this|that)\s+(?:should|will|would)\s+(?:behave|work)|what\s+you\s+expect)")
_TO = r"(?:\s+(?:me|us|to\s+me|with\s+me))?"
_SHOW = (r"(?:show|tell|give|list|describe|present|preview|propose|state|summari[sz]e|explain|confirm|verify|ask|write\s+(?:down|out)|walk"
         r"|let\s+me\s+(?:see|check|review|confirm|approve)|i(?:['’]d|\s+would)\s+like\s+to\s+(?:see|check|review|confirm|approve)|i\s+(?:want|need)\s+to\s+(?:see|check|review|confirm|approve))")
_ASKS = re.compile(rf"(?P<verb>\b{_SHOW})(?P<me>{_TO})(?:\s+(?!not\b)[\w-]+,?){{0,4}}?\s+{_OUTCOME}", re.I)
_EDITING = r"(?:cod|writ|touch|chang|edit|mak|modify|updat|fix|refactor|rewrit|implement|build)(?:e|ing)?"
_CODING = (r"(?:(?:you|we|rockflow)\s+(?:(?:actually|even|start\s+to)\s+)?(?:code|implement|edit|write|build|begin|start|proceed|do|make|touch|change|fix|refactor|rewrite)\b"
           r"(?!\s+the\s+(?!code\b|files?\b|implementation\b))"
           r"|(?:the\s+|any\s+|you\s+)?(?:coding|implementation|implementing|code|edits)\b(?!\s+(?:is|are|section|block|column|step)\b)"
           rf"|(?:start(?:ing)?\s+)?{_EDITING}\s+(?:any\s+|the\s+)?(?:code|files?|anything|edits|changes)\b"
           rf"|(?:{_EDITING}|(?:any\s+)?changes?|anything(?:\s+else)?)\s*(?=[,.;:!?)]|$)"  # "Before editing, show me …"
           rf"|(?:(?:you|we|rockflow)\s+)?{_EDITING}\s+(?:to\s+|in\s+)?(?:the\s+)?(?:file\s+)?(?:(?:[\w.-]+[\\/])*[\w-]*\.(?!g\b)[a-z]\w{{0,7}}|(?:docker|make)file|readme)\b)")
_BEFORE = re.compile(rf"\b(?:before|prior\s+to)\s+(?:any\s+|you\s+start\s+|starting\s+)?{_CODING}", re.I)
# "Do not code until I have confirmed the expected behavior.": these, in this order.
_NO_CODE = tuple(re.compile(part, re.I) for part in (
    r"\b(?:do\s+not|don['’]?t|never|no)\s+(?:\w+\s+){0,2}?(?:cod(?:e|ing)|implement\w*|edit\w*|writ(?:e|ing)|chang(?:e|ing)|start\w*|begin|touch)\b",
    r"\b(?:until|before|unless|without)\b", r"\b(?:confirm|approv|agree|show|seen?\b|told|tell)\w*", _OUTCOME))
_THEN = re.compile(rf"(?:\b{_SHOW}{_TO}\s+)?(?:the\s+)?{_OUTCOME}(?:\s+first)?[\s,.;:]+(?:and\s+)?(?:only\s+)?then\s+(?:you\s+(?:can\s+|may\s+)?)?(?:start\s+)?(?:code|coding|implement\w*)\b", re.I)
# "Show expected behavior first." as its whole sentence. With anything after it, it may be about what a page shows.
_PLAIN = rf"{_SHOW}{_TO}\s+(?:the\s+)?{_OUTCOME}"
_CHANGE = r"(?:making\s+)?(?:the|this|that|any)\s+change"
_LEAD = r"(?:(?:and|but|also|please|just|always|ok|okay|yes|so|now)[\s,]+)*"
_FIRST = re.compile(rf"{_LEAD}(?:first[\s,]+(?:please\s+)?{_PLAIN}|(?:{_PLAIN}|{_KIND}\s+behaviou?rs?)[\s,]+first"
                    rf"|{_PLAIN}\s+before\s+{_CHANGE}|before\s+{_CHANGE}[\s,:]+(?:please\s+)?{_PLAIN})(?:[\s,]+please)?[.!?]*", re.I)
# The expected behavior itself is seldom what a page shows, so for that a part of a sentence is enough.
_BEHAVIOR = rf"{_SHOW}{_TO}\s+(?:the\s+)?{_KIND}\s+behaviou?rs?"
_PART = re.compile(rf"(?:^|[,;:(–—-]\s*|\b(?:and|but)\s+){_LEAD}(?:first[\s,]+(?:please\s+)?{_BEHAVIOR}|{_BEHAVIOR}[\s,]+first)(?=\s*(?:$|[.,;:!?)–—-]|(?:and|then|before|please|so)\b))", re.I)
_FILE = re.compile(r"[`\"'“‘]((?:[\w.-]+[\\/])*(?:[\w-]*\.[a-z]\w{0,7}|\w+file))[`\"'”’]", re.I)
_SENTENCES = re.compile(r"(?<=[.?!])(?<!\be\.g\.)(?<!\bi\.e\.)[\"”'’)]*\s+|\n\s*(?:\n|[-*•]|\d+[.)])\s*", re.I)
_QUESTION = re.compile(r"(?:(?:please|just|only|first|ok|okay)[\s,]+)*(?:explain|describe|list|summari[sz]e|investigate|analy[sz]e|review|compare|find\s+out|trace|assess|tell|why|how|what|where|which|who|when|is|are|does|do\s+(?:we|you|they))\b", re.I)
_REFUSED = re.compile(r"(?:\b(?:do\s+not|don['’]?t|never|not|without|no\s+need\s+to|need\s+not|needn['’]?t|skip|instead\s+of|rather\s+than)\s+(?:(?:have|need|bother|want)\s+(?:you\s+)?(?:to\s+)?|to\s+|just\s+|even\s+)?)$", re.I)


def _in_order(patterns, words):
    at = 0
    for pattern in patterns:
        found = pattern.search(words, at)
        if not found:
            return False
        at = found.end()
    return True


def asks(request):
    """Whether any sentence of it, but for one that only asks to see the behavior first, wants something answered or explained."""
    return any(("?" in sentence or _QUESTION.match(sentence.strip())) and not previewed(sentence)
               for sentence in _SENTENCES.split(request) if sentence.strip())


def previewed(request):
    """Whether these words ask to see the expected behavior before any code. Quoted or refused words do not."""
    if not isinstance(request, str):
        return False
    request = request.replace("**", "")
    whole = request.strip().rstrip(".!?")  # Quoted as a whole, it is the request.
    plain = guidance.QUOTES.sub(lambda match: match[0] if match[0] == whole else name[1] if (name := _FILE.fullmatch(match[0])) else "“”", request)
    then = _THEN.search(plain)
    if then and not _REFUSED.search(plain[:then.start()]):
        return True
    for sentence in _SENTENCES.split(plain):
        sentence = " ".join(sentence.split())
        if _in_order(_NO_CODE, sentence) or _FIRST.fullmatch(sentence) or _PART.search(sentence):
            return True
        early = _BEFORE.search(sentence)
        for asks in _ASKS.finditer(sentence):
            if _REFUSED.search(sentence[:asks.start()]):
                continue
            personal = asks["me"].strip() or re.match(r"(?:let|i)\b", asks["verb"], re.I) or re.search(r"\b(?:please|you)\s+(?:first\s+)?$|^first,?\s+(?:please\s+)?$", sentence[:asks.start()], re.I) and re.search(
                rf"\b(?:{_KIND}|what|how)\b", asks[0], re.I)
            if early or personal and re.search(r"\bfirst\b", sentence, re.I):
                return True
    return False


def question(rows, known=(), extra=None, *, begun=False, again=False, runs=False, reviewed=False, kept=(), untested=False):
    """The one question before any edit. A yes covers all that it shows, and nothing else.

    begun: a change is staged already, so the question comes later. again: it follows an answer that was not a yes.
    kept: ids of the rows that are as they were in the question before.
    untested: the plan adds no test for them, and they are shown because the owner asked to see them.
    runs: this project lets the yes run the checks too, before the change was shown. reviewed: a separate review may let them run."""
    earlier = {row["id"]: row for row in known}
    lines = [("Before I go on" if begun else "Before I change anything") + ": is this what should happen?"] if rows else []
    for number, row in enumerate(rows, 1):
        lines += ["", f"{number}. **{row['situation']}**" + " (as before)" * (row["id"] in kept) if len(rows) > 1 else f"**{row['situation']}**",
                  f"- Expected: {row['expected']}",
                  f"- Example: {row['example']}" + (f" → {shown(row['value'])}" if "value" in row else "")]
        if "old_value" in row:
            lines.append(f"- Today: {_sentence(row['today']) + ' ' if row.get('today') else ''}A current test expects "
                         f"{shown(row['old_value'])}. Your yes changes that one expectation.")
        elif row.get("today"):
            lines.append(f"- Today: {row['today']} (read from the code, not confirmed)")
        if row.get("supersedes") in earlier:
            before = earlier[row["supersedes"]]
            lines.append(f"- This replaces what you confirmed before: {before['expected']}")
    if untested:
        lines += ["", "No test is planned for this: it would be checked by the project's own checks and the review of the change."]
    if extra:
        lines += [""] * bool(lines) + ["The option you picked did not list " + ("this file. Should I change it too?" if len(extra) == 1 else
                                                                               "these files. Should I change them too?"), ""]
        lines += [f"- **{path}**: {why}" for path, why in sorted(extra.items())]
    lines += ["", "If this is right as it stands, reply with just yes. Otherwise say what should be different." if again else
              "Reply yes, or say what should be different."]
    if len(rows) > 1 and not begun and not extra:  # Else an answer plans all of them again.
        lines.append("To correct one, start with its number, for example “2: it should be 10”. The others then stay as they are.")
    if rows:
        lines.append("After a yes RockFlow makes the change and runs the project's checks on it, with this account's own "
                     "access. You still see the whole change before you accept it." if runs else
                     "After a yes RockFlow makes the change. A separate review reads it before anything of it runs, and it is shown to you "
                     "first if that review is not clear. You always see the whole change before you accept it." if reviewed else
                     "After a yes RockFlow makes the change and shows it to you before anything of it runs.")
    return "\n".join(lines)


BUTTON = re.compile(r"(?P<said>Yes|No) to question (?P<digest>[0-9a-f]{12})")
OTHER_QUESTION = ("Nothing was sent: that button belonged to a question that is no longer the one waiting. Read the one shown now and "
                  "answer it")


def button(said, digest):
    """What a button sends: its answer, and the question it was drawn for."""
    return f"{said} to question {digest[:12]}"


def said(message):
    """What a button sent, as a person reads it."""
    pressed = BUTTON.fullmatch(message.strip())
    return pressed["said"] if pressed else message


def awaited(message, run):
    """Refuse a button when no such question waits: its text would otherwise start a new request."""
    if BUTTON.fullmatch(message.strip()) and not (
            run.get("status") == "needs_input" and (run.get("behavior_review") or run.get("scope_review") or run.get("run_review") or run.get("rebuild_review"))):
        raise Stop(OTHER_QUESTION)


def yes(reply):
    return bool(_YES.fullmatch(reply.strip()))


def no(reply, alone=True):
    """Whether this declines. alone: files are all that was asked about; beside behaviors a longer "no" may be about those."""
    return bool(re.match(r"(?:no(?! problem| worries)|nope|don(?:'|’)?t(?! worry)|do not(?! worry))\b" + ("" if alone else r"[^.!?;,]*[.!]*$"), reply.strip(), re.I))


# What a test asserts.

def _json(value):
    if isinstance(value, (list, tuple)):
        return [_json(item) for item in value]
    if isinstance(value, dict):
        return {str(key): _json(item) for key, item in value.items()}
    return value


def same(left, right):
    left, right = _json(left), _json(right)
    if isinstance(left, bool) or isinstance(right, bool):
        return left is right
    if isinstance(left, list) and isinstance(right, list):
        return len(left) == len(right) and all(map(same, left, right))
    if isinstance(left, dict) and isinstance(right, dict):
        return left.keys() == right.keys() and all(same(left[key], right[key]) for key in left)
    return left == right


def _literals(node):
    for part in ast.walk(node):
        try:
            yield ast.literal_eval(part)
        except (ValueError, TypeError, SyntaxError, RecursionError, MemoryError):
            pass


_FIXED = {"assertTrue": True, "assertFalse": False, "assertIsNone": None, "assert": True}
_EQUAL = evolution._EQUALITY | {"assert ==", "assertIs", "assertIn"}  # Never a form that says what a value is not.


def asserted(function, module):
    """The literals this test compares with: written in the assertion, or in the name or the table it reads there."""
    found = []

    def named(name):
        for scope in (function, module):
            before = len(found)
            for node in ast.walk(scope) if scope is function else scope.body:
                if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
                    found.extend(list(_literals(node.value))[:1])
                elif isinstance(node, (ast.For, ast.AsyncFor)) and any(
                        isinstance(t, ast.Name) and t.id == name for t in ast.walk(node.target)):
                    found.extend(_literals(node.iter))
            if len(found) > before:
                return

    for statement in ast.walk(function):
        read_ = evolution.assertion(statement) if isinstance(statement, (ast.Expr, ast.Assert)) else None
        if not read_:
            continue
        name, operands, _ = read_
        if name in _FIXED:
            found.append(_FIXED[name])
        if name not in _EQUAL:
            continue
        for operand in operands:
            if isinstance(operand, ast.Name):
                named(operand.id)
            else:
                try:
                    found.append(ast.literal_eval(operand))
                except (ValueError, TypeError, SyntaxError, RecursionError, MemoryError):
                    pass
    return found


def beyond(rows, plan, declared=frozenset()):
    """(what a candidate changes in existing tests that the owner did not say yes to, whether asking the owner settles it).

    plan: the rockflow.evolution.Plan of the candidate. declared: files the owner opened in the project's own settings.
    """
    for change in plan.rows:
        # A declared file may gain, move or lose tests under the project's settings. Its approval is asked for (see unshown).
        new = change["change"] == "added" and change["path"] not in opened(rows)
        if change["change"] in ("retired", "narrowed") and change["path"] not in opened(rows) or (
                new and (rows or change["path"] not in declared)):
            continue
        name = change["path"] + "::" + ".".join(change["key"])
        if new:
            return f"{name} is a new test, and the project owner was not asked what it should check", True
        revised = [unit for unit in change["units"] if unit.kind == "revised"]
        # One confirmed row covers one changed expectation.
        left = [row for row in rows if test_named(row) == (change["path"], change["key"])]
        if change["path"] in declared:
            if not left:  # No question showed this test, so its exact approval follows (see unshown).
                for value in (value for unit in revised for value in _expected(unit.new, unit.old)):
                    if not any("value" in row and same(value, row["value"]) for row in rows):
                        return f"{name} now expects {json.dumps(_json(value), default=str)}, which the project owner did not confirm", True
                continue
        elif not left or change["was"] != change["key"] or len(revised) != len(change["units"]):
            return f"{name} changes in a way the project owner was not asked about", False
        for unit in revised:
            before, after = _expected(unit.old, unit.new), _expected(unit.new, unit.old)
            row = next((row for row in left if all(same(value, row["old_value"]) for value in before)
                        and all(same(value, row["value"]) for value in after)), None)
            if not row:
                return (f"{name} changes an expectation from {json.dumps(_json(before), default=str)[1:-1]} to "
                        f"{json.dumps(_json(after), default=str)[1:-1]}, which is not one the project owner was asked about"), True
            left.remove(row)
    return "", False


def unshown(rows, plan):
    """Whether existing tests change beyond what the question showed. The owner then approves the exact candidate."""
    named = {test_named(row) for row in rows}
    return any(change["change"] != "added" and (change["change"] in ("retired", "narrowed") or (change["was"] and change["was"] != change["key"])
                                               or (change["path"], change["key"]) not in named or any(
        unit.kind != "revised" for unit in change["units"])) for change in plan.rows)


def _expected(statement, other):
    """The literal of an assertion, or of the name it reads, that differs from the one it replaces."""
    if isinstance(statement, ast.Assign):
        return [ast.literal_eval(statement.value)]
    name, operands, _ = evolution.assertion(statement) or ("", [], None)
    if name in _FIXED:
        return [_FIXED[name]]
    theirs = [ast.dump(node) for node in (evolution.assertion(other) or ("", [], None))[1]]
    found = []
    for operand in operands:
        if ast.dump(operand) not in theirs:
            try:
                found.append(ast.literal_eval(operand))
            except (ValueError, TypeError, SyntaxError, RecursionError, MemoryError):
                found.append(ast.dump(operand))
    return found or ["another assertion"]


def _revisable(function, row):
    """Whether this test expects row's old value in an assertion that rockflow.evolution can compare with the new one."""
    looped = {id(node) for loop in ast.walk(function) if isinstance(loop, (ast.For, ast.AsyncFor, ast.While)) for node in ast.walk(loop)}
    old, new = row["old_value"], row["value"]
    literal = ast.parse(repr(new), mode="eval").body
    holds = lambda node: evolution._literal(node) and same(ast.literal_eval(node), old)
    for statement in ast.walk(function):
        if id(statement) in looped:
            continue
        if isinstance(statement, ast.Assign) and len(statement.targets) == 1 and isinstance(statement.targets[0], ast.Name) \
                and holds(statement.value) and evolution._used_once(function, statement.targets[0].id):
            return True
        name, operands, _ = (evolution.assertion(statement) if isinstance(statement, (ast.Expr, ast.Assert)) else None) or ("", [], None)
        changed = []
        if name in _FIXED and isinstance(statement, ast.Expr) and same(_FIXED[name], old):
            other = next((key for key, value in _FIXED.items() if key != "assert" and same(value, new)), None)
            if other:
                call = copy.deepcopy(statement)
                call.value.func.attr = other
                changed = [call]
        elif name in _EQUAL:
            for index, node in enumerate(operands):
                if holds(node):
                    revised = copy.deepcopy(statement)
                    if isinstance(revised, ast.Expr):
                        revised.value.args[index] = literal
                    elif index:
                        revised.test.comparators[0] = literal
                    else:
                        revised.test.left = literal
                    changed.append(revised)
        if any(evolution._compare(statement, revised) == "revised" for revised in changed):
            return True
    return False


def _examples(repo, side, path):
    if path not in repo.entries(side):
        return []
    try:
        rows = json.loads(repo.git("cat-file", "blob", side + ":" + path, max_stdout=300001))
    except ValueError:
        return []
    return rows if isinstance(rows, list) else []


def _displayed(module, case):
    """What a UI check declares that the page shows (see rockflow.ui_observations)."""
    for node in module.body:
        if isinstance(node, ast.Assign) and [getattr(target, "id", "") for target in node.targets] == ["ROCKFLOW_UI_OBSERVATIONS"]:
            try:
                row = ast.literal_eval(node.value).get(case) or {}
            except (AttributeError, ValueError, TypeError, SyntaxError, RecursionError, MemoryError):
                return []
            return list(_literals(ast.parse(repr(row.get("expected")), mode="eval"))) if isinstance(row, dict) else []
    return []


def untested(rows, repo, base, tree, cases, data=()):
    """The confirmed values that no changed test asserts, in words, or "". data: example files the checks read."""
    wanted = [row for row in rows if "value" in row]
    if rows and not cases and not data:
        return "no test was added or changed for: " + "; ".join(row["situation"] for row in rows)
    if not wanted:
        return ""
    values, sources = [], {}
    for path, owner, method in cases.values():
        if path not in sources:
            try:
                sources[path] = bounded_parse(repo.git("cat-file", "blob", tree + ":" + path, max_stdout=300001))
            except (SyntaxError, UnicodeError, ValueError, RecursionError, MemoryError):
                continue
        values += _stated(sources[path], owner, method)
    for path in data:
        old, new = (_examples(repo, side, path) for side in (base, tree))
        values += [row.get("expected") for row in new if isinstance(row, dict) and row not in old]
    return _missing(wanted, values)


def untold(rows, sources):
    """The same for whole new test modules that are not staged yet. sources: their texts."""
    values = []
    for module in map(bounded_parse, sources):
        for node in module.body:
            if isinstance(node, ast.ClassDef):
                for name in {getattr(part, "name", "") for part in node.body}:
                    if name.startswith("test"):
                        values += _stated(module, node.name, name)
    return _missing([row for row in rows if "value" in row], values)


def _stated(module, owner, method):
    values = []
    for node in module.body:
        if isinstance(node, ast.ClassDef) and node.name == owner:
            for function in node.body:
                if getattr(function, "name", "") == method:
                    values += asserted(function, module) + _displayed(module, owner + "." + method)
    return values


def _missing(wanted, values):
    missing = [row for row in wanted if not any(same(value, row["value"]) for value in values)]
    return "; ".join(f"no changed test asserts {json.dumps(row['value'])} for: {row['situation']}" for row in missing)


def review_problems(findings, tests, rows, changed):
    """What the review says a test asserts beyond the owner's answer. changed: tests that fail on the original."""
    if not isinstance(findings, list) or len(findings) != len(tests):
        raise Stop("Return behavior_findings with one row per test, in the given order")
    ids, problems = {row["id"] for row in rows}, []
    for test, row in zip(tests, findings):
        object_keys(row, ("test", "behavior", "matches", "evidence"))
        if row["test"] != test or type(row["matches"]) is not bool or row["behavior"] not in ids | {"unchanged"}:
            raise Stop("Each behavior_findings row copies its test, names a confirmed behavior or unchanged, and says true or false")
        text(row["evidence"], "Behavior evidence", 2000)
        if not row["matches"]:
            problems.append({"path": test.partition("::")[0], "issue": f"{test} does not check what the project owner confirmed: {row['evidence']}"[:2000]})
        elif row["behavior"] == "unchanged" and test in changed:
            problems.append({"path": test.partition("::")[0], "issue": f"{test} fails on the original, so it asserts a new behavior the project "
                             "owner did not confirm"})
    return problems


# What the project's owner confirmed so far.

def _path(engine):
    return engine.cfg.storage / ("confirmed-behaviors-" + engine.identity[:16] + ".json")


def known(engine, *, everything=False):
    """The confirmed behaviors of this project, newest last. A file that cannot be read confirms nothing."""
    path = _path(engine)
    try:
        rows = load(path)["behaviors"] if path.exists() else []
        rows = [row for row in rows if isinstance(row["id"], str) and all(isinstance(row[name], str) for name in WORDS)]
    except (OSError, ValueError, KeyError, TypeError, Stop):
        return []
    return rows if everything else [row for row in rows if not row.get("superseded_by")]


def given(engine):
    return [{key: row[key] for key in ("id", *WORDS, "value", "in_project") if key in row} for row in known(engine)[-GIVEN:]]


def _before(path):
    """{run: {behavior: whether it was in the project before that run was accepted}}, of the latest accepted runs."""
    try:
        found = load(path).get("before", {}) if path.exists() else {}
        return found if isinstance(found, dict) else {}
    except (OSError, ValueError, AttributeError, Stop):
        return {}


def keep(engine, run, rows):
    path = _path(engine)
    with lock(path.with_suffix(".lock")):
        kept = known(engine, everything=True)
        if path.exists() and not kept:
            return False  # Not readable: what is there stays for the owner to look at.
        there = {old["id"] for old in kept if old.get("in_project")}  # Confirmed again, it is in the project all the same.
        for row in rows:
            for old in kept:
                if old["id"] == row.get("supersedes"):
                    old["superseded_by"] = row["id"]
            kept = [old for old in kept if old["id"] != row["id"]]
            kept.append({**{key: row[key] for key in ("id", *WORDS, "value", "supersedes") if key in row},
                         "confirmed": now(), "run": run, "in_project": row["id"] in there})
        save(path, {"behaviors": kept[-KEPT:], "before": _before(path)})
    return True


def accepted(engine, state):
    """Mark what this accepted run brought into the project, and what it replaced there."""
    ids = {row["id"] for row in state.get("confirmed_behaviors") or ()}
    path = _path(engine)
    if not ids or not path.exists():
        return
    with lock(path.with_suffix(".lock")):
        kept, before = known(engine, everything=True), _before(path)
        gone = {row["supersedes"] for row in kept if row["id"] in ids and row.get("supersedes")} - ids
        before[state["id"]] = {row["id"]: bool(row.get("in_project")) for row in kept if row["id"] in ids | gone}
        for row in kept:
            if row["id"] in ids:
                row["in_project"] = True
            elif row["id"] in gone:
                row["in_project"] = False
        if kept:
            save(path, {"behaviors": kept, "before": dict(list(before.items())[-KEPT:])})


def undone(engine, run):
    """What an undone run brought is confirmed still, and no longer in the project. What it replaced holds again.
    Doing it twice changes nothing more."""
    path = _path(engine)
    if not path.exists():
        return
    with lock(path.with_suffix(".lock")):
        kept, before = known(engine, everything=True), _before(path)
        # Accepted by an earlier version: only what this run confirmed itself is known to be its own.
        was = before.get(run, {row["id"]: False for row in kept if row.get("run") == run})
        for row in kept:
            if row["id"] in was:
                row["in_project"] = was[row["id"]]
                if was[row["id"]]:
                    row.pop("superseded_by", None)
        if kept:
            save(path, {"behaviors": kept, "before": before})
