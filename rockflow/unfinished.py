"""Offer a new chat the unfinished change it seems to be about. Never go on with one silently.

Only a recorded run of the same project whose staged change can still be checked again is offered. Going on is what
Engine.revalidate does: a new run with exactly that change, and every check, review and approval made again. The earlier run and
its chat stay as they are.
"""
import re

from . import candidates
from .core import Stop, lock

OPEN = ("blocked", "interrupted", "needs_input", "running")
LIMIT, SCANNED, LISTED = 3, 200, 8
DAMAGED = (Stop, OSError, ValueError, LookupError, TypeError, AttributeError)  # A record that cannot be read is no offer, and no obstacle.
_ASKED = re.compile(r"^\W*(?:(?:please|can you|could you|let'?s|ok(?:ay)?|now)\W+)*(?:continue|resume|finish|pick up|carry on|go on)\b"
                    r"|\bunfinished\b|\bleft off\b|\bhalf[- ](?:done|finished)\b", re.I)
_LEFT = re.compile(r"\bunfinished\b|\bleft off\b|\bhalf[- ](?:done|finished)\b", re.I)
_NOISE = frozenset("""the and for with that this from into are was were will would should could can not but its our your have has had been
continue resume finish pick carry last left off unfinished half done finished where what which when please lets let now work working change changes
changed task tasks chat earlier previous yesterday today candidate request anything any there still add make new use get show want need more than
instead also only when then them they you who how all one two each every""".split())
CONTINUE = re.compile(r"\W*(?:yes\W+)?(?:please\W+)?(?:(?:continue|resume|go on)(?:\W+(?:with\W+)?(?:number\W+|the\W+|it|this|that)?(?:\W*change)?\W*(\d)?)?|(\d))\W*(?:please)?\W*", re.I)
_RUN = r"\d{8}-\d{6}-[0-9a-f]{10}"
_GO_ON = r"\W*(?:(?:yes|please|can you|could you|let'?s|ok(?:ay)?|now)\W+)*(?:continue|resume|finish|pick up|carry on|go on)"
NAMED = re.compile(_GO_ON + r"\W+(?:(?:with|the|unfinished|kept|run|candidate|change|work|task|number)\W+)*(" + _RUN + r")\W*(?:please)?\W*", re.I)
_NUMBER = re.compile(_GO_ON + r"\W+(?:(?:with|the|unfinished|kept|run|candidate|change|work|task|number)\W+)*(\d{8}-\d[\w-]*)(?![\w-]|\.\w)", re.I)
_KEPT = r"(?:unfinished|kept|stopped|stalled|left[- ]?over|half[- ](?:done|finished))"
LIST = re.compile(r"\W*(?:(?:please|can you|could you)\W+)*(?:(?:list|show)(?: me)?(?: all)?(?: the| my)? " + _KEPT + r" (?:work|changes?|candidates?|runs?)"
                  r"|(?:what|which) (?:(?:work|changes|candidates|runs|tasks) )?(?:is|are|was|were)(?: still)? (?:kept|unfinished|left over|not finished)"
                  r"|(?:is|are) there (?:any )?" + _KEPT + r" (?:work|changes|candidates|runs|tasks))\W*(?:please)?\W*", re.I)
EXPORT = "Its exact patch can still be exported: Export patch in its chat, or candidate export {} --output FILE."
FRESH = re.compile(r"\W*(?:no\W+)?(?:start\W+)?(?:a\W+)?(?:new|fresh|separate)(?:\W+(?:one|request|change|start))?\W*(?:please)?\W*"
                   r"|\W*(?:no(?:\W+thanks)?|(?:start\W+)?(?:my\W+request\W+)?(?:over|from scratch))\W*(?:please)?\W*", re.I)


def asked(message):
    """Whether the message itself asks to go on with earlier work."""
    return bool(_ASKED.search(message))


def named(message):
    """The run a message asks to go on with by its number, else "". A number that is cut short or stands beside another wish raises:
    neither another run nor a new change is started in its place."""
    exact = NAMED.fullmatch(message)
    if exact:
        return exact[1].lower()
    said = _NUMBER.match(message)
    if said:
        raise Stop(f"Nothing was started. To go on with one earlier change, send only continue and its whole run number, not {said[1][:40]} with "
                   "anything else. Send list kept work to see the numbers. What should be different can be said once it goes on.", category="selection")
    return ""


def pick(engine, key, chats=None):
    """The row of exactly this run. Raises with why it cannot go on and what still works. Nothing else is ever chosen instead."""
    def refuse(reason, exportable=True):
        raise Stop(f"Run {key} cannot go on: {reason.rstrip('. ')}. Nothing was started, and no other run was taken instead."
                   + (" " + EXPORT.format(key) if exportable else ""), category="selection")

    directory = engine.cfg.storage / "runs" / key
    if not (directory / "run.json").is_file():
        if key in candidates.listed(engine.repository(engine.cfg.repo)):
            refuse("its record is gone, so what was asked and checked is not known. Git still keeps its source")
        refuse("this project has no run with that number", False)
    try:
        state = engine.recorded_run(key)
        if state.get("kind") == "analysis":
            refuse("it is an answer, not a change. Ask about it in its own chat", False)
        if _active(directory):
            refuse("its own chat is working on it now", False)
        tree = candidates.recorded_tree(state)
        if not tree or tree == engine.repository(engine.cfg.repo).head(state["base"] + "^{tree}"):
            refuse("it stopped before anything was written. Send its request again: " + str(state.get("request", ""))[:300], False)
        if state.get("status") == "ready" and not state.get("acceptance") and engine.matches_policy(state) and not engine._moved_target(state):
            refuse("it is finished and waits for your Accept in its own chat")
        try:
            engine.candidate_can_be_revalidated(key)
        except Stop as exc:
            refuse(str(exc))
        return _row(key, state, tree, chats)
    except Stop:
        raise
    except DAMAGED as exc:
        refuse(f"its record cannot be read ({type(exc).__name__})", False)


def _row(key, state, tree, chats):
    chat = (chats or {}).get(key) or {}
    return dict(run=key, tree=tree, request=" ".join(str(state.get("request", "")).split())[:400], created=str(state.get("created", ""))[:10],
                why=why(state), chat=str(chat.get("title", ""))[:80])


def kept(engine, chats=None):
    """(rows, how many more) of every change of this project that is kept and was not accepted, newest first. A row that cannot go on
    says so in stopped. A run that another one took up is left out: that one is listed."""
    runs, rows, replaced, more = engine.cfg.storage / "runs", [], set(), 0
    for path in sorted(runs.glob("*/run.json"), reverse=True) if runs.is_dir() else ():
        key = path.parent.name
        try:
            state = engine.recorded_run(key)
            if state.get("kind") == "analysis":
                continue
            tree = candidates.recorded_tree(state)
            replaced.update([(state.get("trigger") or {}).get("retry_of")] if tree else ())  # One that holds nothing yet replaces nothing.
            if not tree or key in replaced or state.get("acceptance"):
                continue
            if len(rows) == LISTED:
                more += 1
                continue
            row = _row(key, state, tree, chats)
        except DAMAGED:
            continue
        if state.get("status") in ("ready", "finalizing"):
            row["why"] = "it is ready and was not accepted"
        elif state.get("status") == "abandoned":
            row["why"] = "you abandoned it"
        try:
            pick(engine, key, chats)
        except DAMAGED as exc:
            said = str(exc)
            row["stopped"] = said[said.find(": ") + 2:].split(". Nothing was started, and no other", 1)[0]
        rows.append(row)
    return rows, more


def listing(rows, more):
    """What kept() found, as the text of the chat."""
    if not rows:
        return "No unfinished change of this project is kept. Write what you want to do."
    lines = ["These changes are kept. None of them goes on by itself."]
    for number, row in enumerate(rows, 1):
        lines += _shown(row, f"{number}. ")
        lines += ([f"- Cannot be checked again: {row['stopped']}", "- What still works: " + EXPORT.format(row["run"])] if row.get("stopped")
                  else [f"- To go on: continue {row['run']}"])
    lines += ["", "Any other message starts new work." + (f" {more} older ones are not shown: candidate list names them all." if more else "")]
    return "\n".join(lines)


def _shown(row, number=""):
    return ["", number + f"**{row['request']}**", f"- Run {row['run']}, started {row['created'] or 'earlier'}"
            + (f", in the chat “{row['chat']}”" if row["chat"] else ""), f"- Not finished: {row['why']}"]


def _words(value):
    out = set()
    for word in re.findall(r"[^\W_]{3,}", value.lower()):
        if word in _NOISE:
            continue
        for end in ("ing", "ed", "es", "s"):
            if word.endswith(end) and len(word) - len(end) >= 3 and not word.endswith("ss"):
                word = word[:-len(end)]
                break
        out.add(word.rstrip("e"))
    return out


def _score(message, request, named):
    """How much the two share, 0 when it is too little to be about the same change."""
    said, wanted = _words(message), _words(request)
    shared = said & wanted
    if named:
        return len(shared) / len(said) if len(shared) >= 2 or shared and shared == said or shared and _LEFT.search(message) else 0
    return len(shared) / min(len(said), len(wanted)) if len(shared) >= 2 and len(shared) * 2 >= min(len(said), len(wanted)) else 0


def _active(directory):
    try:
        with lock(directory / "run.lock"):
            return False
    except Stop:
        return True


def why(state):
    """Why the run stopped, from its own record: what the review found, else what it said."""
    if state.get("test_review_tree"):
        return "it waits for your approval before its checks run"
    if state.get("status") == "needs_input":
        return "it waits for an answer of yours"
    tree = state.get("checkpoint")
    found = [row["issue"] for row in state.get("blocking_findings") or () if row.get("tree") == tree]
    if found:
        return "the review still objects: " + "; ".join(issue[:200] for issue in found[:3])
    said = (state.get("blocker") or {}).get("reason") or state.get("error") or ""
    return said[:300].rstrip(". ") or "it was interrupted"


def find(engine, message, chats=None):
    """[{run, tree, request, created, why, chat}], best match first, of the unfinished changes this message may be about.

    chats: {run: {"title", "trashed"}} where the caller knows them. A run whose chat is in the trash is not offered."""
    named, chats = asked(message), chats or {}
    everything = named and not _words(message)
    runs = engine.cfg.storage / "runs"
    states, replaced, finished = [], set(), set()
    for path in sorted(runs.glob("*/run.json"), reverse=True)[:SCANNED] if runs.is_dir() else ():
        try:
            state = engine.recorded_run(path.parent.name)
            if state.get("kind") == "analysis":
                continue
            replaced.update([(state.get("trigger") or {}).get("retry_of")] if candidates.recorded_tree(state) else ())
            request = " ".join(str(state.get("request", "")).split())
            if state.get("status") in ("ready", "finalizing", "no_change"):
                finished.add(request)  # Sent again later, and that time it was finished.
            elif state.get("status") in OPEN and request not in finished:
                score = 1 if everything else _score(message, request, named)
                states += [(score, path.parent, state, request)] if score else []
        except DAMAGED:
            continue
    rows = []
    for _, directory, state, request in sorted(states, key=lambda item: -item[0]):  # Stable, so the newest of equals comes first.
        key = directory.name
        try:
            tree = candidates.recorded_tree(state)
            if key in replaced or (chats.get(key) or {}).get("trashed") or not tree or _active(directory):  # Active: its chat is working on it now.
                continue
            engine.candidate_can_be_revalidated(key)
            rows.append(_row(key, state, tree, chats))
        except DAMAGED:
            continue
        if len(rows) == LIMIT:
            break
    return rows


def question(rows):
    many = len(rows) > 1
    lines = ["There is unfinished work this may be about." if not many else "There are unfinished changes this may be about."]
    for number, row in enumerate(rows, 1):
        lines += _shown(row, f"{number}. " if many else "")
    lines += ["", ("Reply continue and its number, 1 to " + str(len(rows)) + " or the run number," if many else "Reply continue") + " to go on with that change, or new to start your request "
              "from scratch. Continuing keeps the earlier request as it is written above. The change is checked and reviewed again from "
              "the beginning, and the earlier chat stays as it is."]
    return "\n".join(lines)


def answer(reply, rows):
    """The row the person chose, None for a new start. Raises when the reply is neither: nothing is guessed."""
    if FRESH.fullmatch(reply):
        return None
    key = named(reply)
    if key:  # Also one that is not among those shown: the caller looks for exactly that run.
        return next((row for row in rows if row["run"] == key), key)
    chosen = CONTINUE.fullmatch(reply)
    digit = chosen and (chosen[1] or chosen[2])
    number = int(digit) if digit else 1 if chosen and len(rows) == 1 else 0
    if not 1 <= number <= len(rows):
        raise Stop("Nothing was started. Reply " + ("continue 1" + (f" to continue {len(rows)}" if len(rows) > 1 else "") if len(rows) > 1 else "continue")
                   + " to go on with the earlier change, or new to start your request from scratch.")
    return rows[number - 1]
