"""What a request asks of a page's controls, resolved against the original app and checked on the candidate.

A request such as "Move Export above the task table", "Put Export above the task table instead of below it" or "Add an
Export shortcut in place of the one below it" names a control, a place and, by saying nothing else, an action that
keeps its result. What counts as proof is decided by that control and that action, resolved here from the request's
words and from the original page, before the candidate exists. A check the candidate declares cannot substitute
another control, another place or another result: whatever it observes, the requested control is observed
independently, by the same project-owned probe on both versions.

The probe is a check the project registers with "ui_probe": true. It is the project's, not the candidate's: its files
are protected paths, so no plan may touch them, and it runs one fixture of its own. Each run prints one line:

    ROCKFLOW_UI_PROBE {"fixture": "tests/fixtures/board_tasks.json",
                       "elements": [{"id": "tasks", "role": "table", "label": "Tasks", "region": "main"},
                                    {"id": "export", "role": "button", "label": "Export", "region": "main"}],
                       "actions": {"export": {"before": {"status": ""}, "after": {"status": "Exported 3 tasks"}}}}

elements lists what the page shows, in reading order (top to bottom), each with a stable identity (id) unique on the
page, its role, its visible label and the region that contains it. An element can also carry "row", a number that
elements shown side by side on one row share: "onto the same row as the title" is checked with it. actions holds, for each control the probe operated,
what the page displayed just before and just after, as plain data.

A probe that cannot observe a page on this host, for example without a browser, prints {"unavailable": why} instead.
On the original that stops a request that moves or replaces a control before it is planned.

A probe that exits nonzero or prints no usable report on the original resolves nothing: the request's control is then
unresolved, which is missing evidence. The candidate and its exact patch are kept, Accept is held back, and the reason
says which control, place and action stay unverified and what the probe did instead.

Without a registered probe nothing observes the original page, so a placed, moved or replaced control is never verified
by it. A request that moves or replaces a control then stops before it is planned: no candidate for it could be
accepted. One that was planned before this stop existed goes on and is held as described here. What the request names is then resolved against the original's program instead (code_named, defined, reach,
code_only). A request that names code the original defines, written as code is written (open_count, `Board`,
board.py), and none of the text that code can show is text the request also names, changes that code. The text code
can show is read from the original's own files by name, wherever it comes from: its own constants, its module's, a
module it imports them from (labels.EXPORT), what its own callers pass it, and data files it names. Then the usual
evidence rules decide, and the assertion that failed before and passes after must depend on what that code returns or
changes (tied, untied): referring to it, or calling it and ignoring the result, does not count. Any other placement,
move or replacement is held, however the original's source writes the control's label (st.button("Export"),
st.button(label="Export"), st.button(labels.EXPORT), markup) and whatever else the candidate's tests show: an ordinary
test that fails before and passes after does not say which control it observed (ORDINARY). That includes a request that
names code that can show text it names (the page function that shows "Export"), code whose text could not all be read,
and a request that names nothing RockFlow can resolve, whose correction says how to name code. A placed control the
original does not have can still be shown by a declared check that reports it missing on the original (shown_new).
Stops name the UI check, never unittest examples (missing). What the original's source shows (page_text) only adds
where the label appears to the reason.

How a request is read. The kind is not taken from a verb: it is resolved against the original page.
- A control the original has, given a place it is not in on the original, moves. A stated earlier place ("instead of
  below it") must be where the original shows it. Whatever the verb (move, put, place, show, ...).
- A control said to go "in place of" or "instead of" another control, or to "replace" it, replaces that control.
- A control the original does not have, given a place, is added, unless the request reports a defect or keeps
  behavior: then the place only says which thing is meant.
- A place the original control already occupies only says which control is meant: nothing moves.
- Several controls, a shared row, or a place together with controls to remove, are one arrangement ("Move A, B and C
  onto the same row as the title. Keep D. Remove the shortcuts."): every named control is checked for its place and its
  action, what is kept must still be there and do the same, what is removed must be gone, and nothing else may
  disappear, appear or move the thing the others are placed next to. A part that names nothing on the page, or that is
  not read here, stops the request before planning: no candidate of it could be verified.
Labels can collide: a request is resolved to one stable id, by the request's words, its stated earlier place, the
containing region or an answer. When it cannot be, one focused question is asked before any model call.

What a moved or replaced control must show, from the same fixture on both versions: it was where the request says on
the original, it is where the request puts it on the candidate, and operating it displays the same result on both
(different from what each displayed just before), unless the request says to change that result. A changed result is
verified only against text the request quotes; otherwise it is left unverified. A control that stayed where it was, a
result that changed, or a replacement that is not there stops the candidate. A missing probe, an unreadable report, a
control that changed identity or an action the probe did not operate leaves the candidate and its exact patch in place,
with Accept held back and the unverified control, place or action named.

A person checking a held candidate is told to inspect layout in HTML Preview, which runs no scripts, and to verify what
a click does with the project's UI check or a running disposable copy of the app. Scripts are never enabled in Preview.

Nothing here runs or imports project code. The probe runs as a configured check, through the configured runner.
"""
import ast
import builtins
import json
import re

from .behavior_examples import SETUP_ACTION
from .ui_observations import CLICK_CHECK, LAYOUT_ONLY, _fixture_path, _plain, _text
from .verification import change_intent, keeps_behavior, moves_control

MARKER = "ROCKFLOW_UI_PROBE"
MAX_ELEMENTS = 200
MAX_LINE = 150000
VERIFIED, CONTRADICTED, UNVERIFIED = "verified", "contradicted", "unverified"
# Spatial relations in reading order, longest phrase first, and the side of its anchor each one puts a control on.
# Bare "before" and "after" are left out: in a request they are mostly about time.
_RELATIONS = (("onto the same row as", "same row"), ("on the same row as", "same row"),
              ("into the same row as", "same row"), ("in the same row as", "same row"),
              ("to the same row as", "same row"), ("on top of", "above"), ("to the left of", "before"), ("to the right of", "after"),
              ("left of", "before"), ("right of", "after"), ("next to", "next to"), ("underneath", "below"),
              ("beneath", "below"), ("beside", "next to"), ("above", "above"), ("below", "below"), ("under", "below"),
              ("over", "above"))
_SIDE = {"above": -1, "before": -1, "below": 1, "after": 1, "next to": 0}
_RELATION = re.compile(r"\b(" + "|".join(re.escape(words) for words, _ in _RELATIONS) + r")\b", re.I)
_INSTEAD = re.compile(r"[,;]?\s*\b(?:in place of|instead of)\s+", re.I)
_QUANTITY = re.compile(r"\s*[$€£]?\d")
_CONTROL_WORD = re.compile(r"\b(?:buttons?|links?|menus?|toolbar|sidebar|toggles?|icons?|checkbox(?:es)?|dropdowns?|tabs?|shortcuts?|"
                           r"controls?|widgets?)\b", re.I)
_REPLACE_WITH = re.compile(r"^\s*replac(?:e|ing)\s+(.+?)\s+with\s+(.+)$", re.I)
# Where a noun phrase ends: a relative clause, a coordinated clause or punctuation.
_PHRASE_END = re.compile(r"\s*(?:[,;:]|\b(?:that|which|so|and|where|while|but|when|then|to be)\b).*$", re.I | re.S)
_SUBJECT_END = re.compile(r"\s+\b(?:should|must|needs? to|has to|is|are|will|so|to|into|onto|from)\b.*$", re.I | re.S)
# Other sentences of an arrangement: what stays, and what goes. "not the registered projects" says what is not meant.
_ALSO = re.compile(r"^\s*(?:please\s+)?(?:also\s+|then\s+|and\s+)?(keep|leave|preserve|retain|remove|delete|drop|get rid of|"
                   r"(?:do not|don't|never)\s+(?:remove|delete|drop|hide|move|touch|change))\s+(.+)$", re.I)
_GOES = {"remove", "delete", "drop", "get rid of"}
# Clauses that say again what is checked of every arrangement: the rest stays as it is, and nothing else goes.
_STAYS = r"(?:\s+(?:as (?:it is|they are|is|before)|unchanged|in place|where (?:it is|they are)|alone|the same|untouched)(?: now)?)?"
_REST = r"(?:(?:everything|anything|all) else|(?:the|all) rest|(?:all |the |all the )?others?(?: \w+)?)"
_SAID_ANYWAY = re.compile(r"(?:(?:keep|leave|preserve|retain|do not (?:change|move|remove|touch)|don't (?:change|move|remove|touch)) "
                          + _REST + _STAYS + r"|" + _REST + r" (?:stays?|remains?|must stay|should stay)" + _STAYS
                          + r"|nothing(?: else)? (?:should|must|may|is to) (?:be )?(?:removed|changed?|moved?|disappear)"
                          r"|(?:change|move|remove) nothing else|(?:do not|don't|never) (?:change|move|remove) (?:anything|any)(?: else)?|without (?:removing|changing|moving) (?:anything|any)(?: else)?"
                          r"|(?:many )?thanks|thank you|please|no other changes|nothing else changes"
                          r"|(?:add|update|run) (?:a |the |its )?tests?(?: for (?:it|them|this))?)", re.I)
# "Make sure Export still works", "Archive stays where it is": the thing named is kept.
_STILL = re.compile(r"(?:(?:make sure|ensure)(?: that)? )?(.+?) (?:(?:must |should )?(?:still|continues? to|keeps?) "
                    r"(?:works?|working|do(?:es|ing)? the same)|(?:must |should )?(?:stays?|remains?)" + _STAYS + r")", re.I)
# Why something is asked, or how it came about, in one plain statement that asks for nothing.
_REASON = re.compile(r"(?!.*(?:[,;:]|\b(?:so|and|but|or|should|must|needs?|have to|has to|supposed|meant|asked|told|wanted|hop(?:ed|ing)|could|would|to be|remove|"
                     r"delete|drop|hide|move|make|change|rename|replace|add|put|take|get rid)\b))"
                     r"(?:(?:because|since) .+|(?:it|this|they|that|we|i|the .+?|\w+) (?:was|were|had|used to) .+|"
                     r"(?:it|this|the .+?|\w+) (?:is|are|looks?|gets?) (?:(?:currently|now|often|very|really) )*"
                     r"(?:(?:too )?(?:hard|difficult) to \w+|overlooked|missed|lost|too (?:low|far (?:down|away))))", re.I)
_NOTHING_GOES = re.compile(r"nothing (?:should|must|may|is to) (?:be removed|disappear)|(?:do not|don't|never) remove (?:anything|any)|"
                           r"without removing (?:anything|any)", re.I)
_RESULT = re.compile(r"(?:pressing|clicking|tapping|selecting|operating) |what it (?:does|did)\b|no (?:functional|behaviou?r)|"
                     r"(?:it|they) (?:must |should |will )?(?:still|keeps?|does|do|works?|behaves?|acts?)\b|(?:keep|leave|preserve|retain) "
                     r"(?:what it does|(?:its |the |their )?(?:\w+ ){0,3}(?:actions?|results?|behaviou?r|output))\b", re.I)
_LAYOUT_LEAD = re.compile(r"^\W*(?:(?:please|ui|layout|page|header|dashboard|small|only|just|change|request|update|fix|task)\s*)+:\s*", re.I)
# A clause that tells to add, remove or change something, whatever that is. Tests and documentation are no part of a page.
_LEAD = r"(?:^|[,;:]\s*|\b(?:and|so|but|then|please|also)\s+)"
_REMOVAL = re.compile(_LEAD + r"(?:hide|remove|delete|drop|eliminate|rename|get rid of|take (?:out|off|away))\b", re.I)
_DEMAND = re.compile(_REMOVAL.pattern + "|" + _LEAD + r"(?:add|insert|create|show|display|make|turn|set|change|replace|swap|move|put|place)\b"
                     r"(?! (?:\w+ ){0,3}(?:tests?|docs?|documentation|docstrings?|comments?|changelog|readme)\b)", re.I)
# What else a listed name may hold beside the words the page shows for it. Not "icon" or "label": a part of a control.
_FILLERS = {_word for _word in ("button link control toggle shortcut item standalone existing current both also two three "
                                "four five all").split()}
# The words that place the listed controls, in the clause that names their place.
_PLACING = _FILLERS | set("please kindly can you could would just now let want directly right immediately add move put place bring shift relocate get have show display should must "
                          "need be to go sit up down over onto and so are is".split())
_TEXT_ROLES = {"title", "heading", "text", "caption", "table", "image", "status", "label", "paragraph"}
_GENERAL = {_word[:-1] if len(_word) > 3 and _word.endswith("s") else _word for _word in _PLACING | _TEXT_ROLES} | {"tooltip", "page"}
_NOT_MEANT = re.compile(r"\s*(?:[,;(]\s*|\bbut\s+)(?:not|without|never)\b.*$", re.I)
_AS_IS = re.compile(r"\s+(?:as (?:it is|they are|is)|unchanged|in place|alone|untouched|where (?:it is|they are))(?: now)?$", re.I)
_LISTED = re.compile(r"\s*,\s*(?:and\s+)?|\s+and\s+", re.I)
_COURTESY = re.compile(r"^\s*(?:please|kindly|can you|could you|would you)\s+", re.I)
_ARTICLES = {"the", "a", "an", "this", "that", "its", "our", "my", "your", "their"}
_STOP = _ARTICLES | {"one", "ones", "these", "those", "existing", "current", "same", "it", "of"}
# A result the request explicitly changes, and the displayed text it quotes for it.
_CHANGED_RESULT = re.compile(
    r"\b(?:that|which)\s+(?:now\s+|also\s+|instead\s+)?(?!is\b|was\b|sits\b|stays\b|remains\b|has\b|does\b|its\b)[a-z]+s\b"
    r"|\bso (?:that )?(?:it|pressing it|clicking it)\s+(?:now\s+)?(?!stays\b|still\b|keeps\b|remains\b)[a-z]+s\b"
    r"|\b(?:pressing|clicking|tapping|selecting) it\s+(?:should|must|will)\s+(?:now\s+)?"
    r"(?!do (?:exactly )?what|still\b|keep|stay|remain)[a-z]+"
    r"|\bchange what (?:it|pressing it|clicking it) does\b", re.I)
_QUOTED = re.compile(r"[\"“]([^\"“”]{1,200})[\"”]")
CORRECT = {
    "probe": 'Register a project UI probe (a check with "ui_probe": true) that lists the page\'s controls in reading '
             "order with stable ids and regions and reports what operating each displays, then start a new request. "
             "If the request changes only code, not what the page shows, start a new request that names that code as "
             "the original writes it, such as a function name.",
    "report": "Make the project's UI probe print one ROCKFLOW_UI_PROBE line on both versions, from the same fixture, "
              "that lists this control and reports what operating it displays just before and just after.",
    "not_met": "Change the candidate so that the requested control is where the request puts it and operating it "
               "displays what it did on the original, unless the request says to change that.",
    "unread": 'Name each control by its label in sentences such as "Keep the A button." and "Remove the B button.", or send '
              "that part as a request of its own.",
    "code": "Add a test that fails on the original and passes on the candidate because of what the code the request "
            "names returns or changes: assert on its result, on an argument it changes, or on the error it raises.",
}
# Why an ordinary test never decides a requested control: it does not say which control it observed.
ORDINARY = ("A test that fails on the original and passes on the candidate does not show this control, where it is, or "
            "what operating it displays: only the project's UI check, run on both versions with the same fixture, can.")
_PRONOUNS = ("it", "them", "this", "that")
# What a page's markup shows, read from the original's source when no probe observes it: a tag's own text, a label
# attribute, or a label or text argument. The role words a tag stands for name it in a request ("the Export button").
_TEXT_NODE = re.compile(r"<([A-Za-z][A-Za-z0-9-]*)\b[^<>]*>\s*([^<>{}]{1,80}?)\s*</\1\s*>")
_LABEL_ATTRIBUTE = re.compile(r"<([A-Za-z][A-Za-z0-9-]*)\b[^<>]*?\b(?:aria-label|title|placeholder|alt|value)\s*=\s*"
                              r"[\"']([^\"'<>{}]{1,80})[\"']")
_LABEL_ARGUMENT = re.compile(r"\b(?:label|text)\s*=\s*[\"']([^\"'<>{}\n]{1,80})[\"']")
_TAG = re.compile(r"<([A-Za-z][A-Za-z0-9]*)\b")
_TAG_ROLES = {"button": "button", "a": "link", "caption": "table", "table": "table", "th": "column", "label": "field",
              "input": "field", "select": "field", "textarea": "field", "option": "option", "summary": "summary",
              "li": "item", "img": "image", **{f"h{level}": "heading" for level in range(1, 7)}}
_NOT_SOURCE = (".md", ".rst", ".txt", ".adoc", ".json", ".csv", ".lock")


def _words(text):
    return [word for word in re.findall(r"[a-z0-9]+", text.casefold())]


def _stem(word):
    return word[:-1] if len(word) > 3 and word.endswith("s") and not word.endswith("ss") else word


def _tokens(text):
    return {_stem(word) for word in _words(text) if word not in _STOP}


def _matches(phrase, element, roles, exact=False):
    """Whether a noun phrase can name this element: all of the element's own words appear in the phrase, and a role
    word in the phrase (button, table, ...) is the element's role. exact: the phrase has no other words either, as
    for the anchor of a place ("the task table"), so that "the export finishes" does not name the Export button."""
    words = _tokens(phrase)
    named = {_stem(role) for role in roles} & words
    if named and _stem(element["role"].casefold()) not in named:
        return False
    if not words - named:
        return bool(named)  # Only a role, such as "the table": every element with that role.
    own = _tokens(element["label"]) - {_stem(element["role"].casefold())}
    ident = _tokens(element["id"].replace("_", " ").replace("-", " "))
    if exact:
        return words - named <= own | ident and bool(own or ident)
    return bool(own and own <= words) or bool(ident and ident <= words)


def _named(element):
    label = element["label"] or element["id"]
    where = f" in {element['region']}" if element.get("region") else ""
    return f"{label} ({element['role']} {json.dumps(element['id'])}{where})"


def _brief(element):
    return {key: element[key] for key in ("id", "role", "label", "region")}


def resolved(req):
    """Whether the probe resolved this requirement on the original page: a probe that failed there, or a record that
    names a probe but no control, resolved nothing, whatever probe it names."""
    if not req.get("probe") or req.get("unresolved"):
        return False
    if req["kind"] == "move":
        return isinstance(req.get("control"), dict) and isinstance((req.get("place") or {}).get("anchor"), dict)
    if req["kind"] == "arrange":
        return bool(req.get("controls")) and isinstance((req.get("place") or {}).get("anchor"), dict)
    if req["kind"] == "replace":
        return isinstance(req.get("replaced"), dict)
    return req["kind"] == "add" and isinstance((req.get("place") or {}).get("anchor"), dict)


def read(output):
    """The probe's one report, validated: {"fixture", "elements", "actions"}, or {"error": why} when it is missing,
    repeated or malformed."""
    lines = [line for line in output.splitlines() if line.startswith(MARKER + " ")]
    if not lines:
        return {"error": "it printed no " + MARKER + " line"}
    if len(lines) > 1:
        return {"error": f"it printed {len(lines)} {MARKER} lines, not one"}
    if len(lines[0]) > MAX_LINE:
        return {"error": f"its report is longer than {MAX_LINE} characters"}
    try:
        report = json.loads(lines[0][len(MARKER) + 1:])
    except (ValueError, RecursionError):
        return {"error": "its report is not JSON"}
    if isinstance(report, dict) and set(report) == {"unavailable"} and _text(report["unavailable"], 300):
        return {"error": "it cannot run here: " + " ".join(report["unavailable"].split()), "unavailable": True}
    if not isinstance(report, dict) or set(report) != {"fixture", "elements", "actions"}:
        return {"error": "its report needs exactly fixture, elements and actions"}
    elements, actions = report["elements"], report["actions"]
    if not _fixture_path(report["fixture"]):
        return {"error": "its fixture is not one data file inside the project"}
    if not isinstance(elements, list) or not 1 <= len(elements) <= MAX_ELEMENTS or not all(
            isinstance(row, dict) and set(row) - {"row"} == {"id", "role", "label", "region"}
            and type(row.get("row", 0)) is int and abs(row.get("row", 0)) < 10 ** 6
            and all(_text(row[key], 200) and "\n" not in row[key] for key in row if key != "row") and row["id"].strip()
            and row["role"].strip() for row in elements):
        return {"error": f"its elements must be 1 to {MAX_ELEMENTS} objects with a nonempty id and role, a label and a "
                         "region, and optionally a row number"}
    if len({row["id"] for row in elements}) != len(elements):
        return {"error": "two of its elements have the same id"}
    if not isinstance(actions, dict) or not all(
            name in {row["id"] for row in elements} and isinstance(seen, dict) and set(seen) == {"before", "after"}
            and _plain(seen["before"]) and _plain(seen["after"]) for name, seen in actions.items()):
        return {"error": "its actions must map element ids to what was displayed before and after as plain data"}
    if len(json.dumps(actions)) > MAX_LINE:
        return {"error": "its actions are too large to record"}
    return dict(fixture=report["fixture"], elements=elements, actions=actions)


def _sentences(text):
    return [part.strip() for part in re.split(r"(?<=[.!?])\s+|\n+", text) if part.strip()]


def _subject(text):
    """The noun phrase a clause places: the imperative verb and any courtesy words dropped."""
    text = _COURTESY.sub("", text.rpartition(":")[2] if ":" in text else text).strip(" ,;")
    text = _SUBJECT_END.sub("", text).strip(" ,;")
    words = text.split()
    if len(words) > 1 and words[0].casefold() not in _ARTICLES:
        text = " ".join(words[1:])
    return text.strip(" ,;.")


def _place(relation, anchor):
    side = dict(_RELATIONS)[relation.casefold()]
    anchor = _PHRASE_END.sub("", anchor).strip(" ,;.!?")
    said = "on the same row as" if side == "same row" else relation.casefold()
    return dict(relation=side, said=said, words=f"{said} {anchor}", anchor=anchor) if anchor else None


def _plain_subject(subject):
    words = subject.split()
    return " ".join(words[1:]) if len(words) > 1 and words[0].casefold() in _ARTICLES else subject


def _items(phrase):
    """The things a list names: "the chat title and Run panel toggle" names two."""
    phrase = _NOT_MEANT.sub("", phrase).strip(" .;!")
    return [item for item in (_AS_IS.sub("", part).strip(" .;") for part in _LISTED.split(phrase)) if _tokens(item)][:20]


def parse(text):
    """What the request says about a page's controls, before anything is resolved: the placed phrase, its place,
    a stated earlier place, a replaced phrase, and whether it changes what operating the control displays. None when
    it says nothing of the kind."""
    found = None
    for sentence in _sentences(text):
        replaced, head, earlier = None, sentence, None
        swap = _REPLACE_WITH.match(_COURTESY.sub("", sentence.rpartition(":")[2] if ":" in sentence else sentence))
        if swap:
            replaced, head = swap.group(1), "put " + swap.group(2)
        else:
            parts = _INSTEAD.split(sentence, maxsplit=1)
            if len(parts) == 2:
                head, tail = parts
                relation = _RELATION.match(tail.strip())
                if relation:
                    earlier = _place(relation.group(1), tail.strip()[relation.end():])
                elif not (_QUANTITY.match(tail) and re.search(r"\d", head) and not _CONTROL_WORD.search(sentence)):
                    # "20 percent instead of 10" compares two values, not two controls.
                    replaced = tail
        relation = _RELATION.search(head)
        place = _place(relation.group(1), head[relation.end():]) if relation else None
        subject = _subject(head[:relation.start()] if relation else head)
        if replaced is not None:
            inner = _RELATION.search(replaced)
            replaced = dict(phrase=_PHRASE_END.sub("", replaced[:inner.start()] if inner else replaced).strip(" ,;.") or "it",
                            place=_place(inner.group(1), replaced[inner.end():]) if inner else None)
        # The parts of the sentence that say what is placed, moved or replaced and where: its other clauses ("and keep
        # open_count as it is") name nothing this request changes.
        parts = [_PHRASE_END.sub("", head[:relation.start()] if relation else head)] + [
            row["anchor"] for row in (place, earlier, (replaced or {}).get("place")) if row] + (
            [replaced["phrase"]] if replaced else [])
        if place or earlier or replaced:
            found = dict(subject=_plain_subject(subject), place=place, earlier=earlier, replaced=replaced,
                         sentence=sentence, named=" | ".join(parts))
            break
        if found is None and moves_control(sentence) and subject:
            found = dict(subject=_plain_subject(subject), place=None, earlier=None, replaced=None, sentence=sentence,
                         named=parts[0])
    if not found or not found["subject"]:
        return None
    changed = not keeps_behavior(text) and bool(_CHANGED_RESULT.search(text))
    quoted = _QUOTED.findall(text) if changed else []
    found.update(moves=moves_control(text), result="changed" if changed else "same", quoted=quoted[:3],
                 intent=change_intent(text), text=text)
    return found


def _resolve_phrase(phrase, elements, roles, pronoun=None, exact=False):
    if phrase.strip().casefold() in ("it", "them", "this", "that") and pronoun is not None:
        return [pronoun]
    return [row for row in elements if _matches(phrase, row, roles, exact)]


def _side(elements, target, anchor):
    ids = [row["id"] for row in elements]
    if target not in ids or anchor not in ids:
        return None
    i, j = ids.index(target), ids.index(anchor)
    return dict(before=i < j, after=i > j, adjacent=abs(i - j) == 1)


def _row(elements, target):
    return next((row.get("row") for row in elements if row["id"] == target), None)


def holds(elements, target, place):
    if place["relation"] == "same row":
        rows = _row(elements, target), _row(elements, place["anchor"]["id"])
        return None if None in rows else rows[0] == rows[1]
    side = _side(elements, target, place["anchor"]["id"])
    if side is None:
        return None
    return {-1: side["before"], 1: side["after"], 0: side["adjacent"]}[_SIDE[place["relation"]]]


def _neighbours(elements, target):
    ids = [row["id"] for row in elements]
    at = ids.index(target)
    return [ids[at - 1] if at else None, ids[at + 1] if at + 1 < len(ids) else None]


def _between(elements, target, around):
    """Whether target sits where a control between these two neighbours sat: after the one, before the other."""
    ids = [row["id"] for row in elements]
    if target not in ids:
        return False
    at = ids.index(target)
    before, after = around
    return ((before is None or before not in ids or ids.index(before) < at)
            and (after is None or after not in ids or at < ids.index(after)))


def _choose(found, phrase, answers, elements, place=None):
    """One element from several that a phrase could name: by a region the phrase or an answer names, by a stated place
    or by an id an answer names. Only the phrase itself counts, so a region that shares a word with another part of
    the request (an anchor, say) does not pick a control."""
    if len(found) <= 1:
        return found
    words = _tokens(" ".join([phrase] + list(answers)))
    for narrowed in ([row for row in found if row["region"] and _tokens(row["region"]) <= words],
                     [row for row in found if place and holds(elements, row["id"], place)],
                     [row for row in found if _tokens(row["id"].replace("_", " ").replace("-", " ")) <= words
                      and any(_tokens(row["id"].replace("_", " ").replace("-", " ")) <= _tokens(answer)
                              for answer in answers)]):
        if len(narrowed) == 1:
            return narrowed
    return found


def _which(phrase, found):
    return (f"Which {phrase} does this request mean? The original page has {len(found)}: "
            + "; ".join(_named(row) for row in found[:6]) + ". Reply with its id or its region.")


def _split(phrase, elements):
    """The things a list names, where a label of the page that itself holds "and" or a comma is one thing."""
    labels = sorted({row["label"] for row in elements if _LISTED.search(row["label"])}, key=len, reverse=True)
    for at, label in enumerate(labels):
        phrase = re.sub(r"(?<!\w)" + re.escape(label) + r"(?!\w)", f"label{at}held", phrase, flags=re.I)
    return [re.sub(r"label(\d+)held", lambda held: labels[int(held.group(1))], item) for item in _items(phrase)]


def _leftover(phrase, rows):
    """The words of a phrase that the page's own words for these elements, and words that add nothing, do not cover."""
    own = _FILLERS.union(*(_tokens(" ".join((row["label"], row["id"].replace("_", " ").replace("-", " "), row["region"], row["role"])))
                           for row in rows))
    return _tokens(phrase) - own


def _clauses(parsed, place, elements, roles):
    """([("keep" or "remove", name)], [clause that is not read]) of an arrangement. Every clause beside the one that
    places the controls is read as a whole, or it is listed: what is not read is never taken for checked."""
    also, unread, clauses = [], [], []
    for sentence in _sentences(parsed["text"]):
        if sentence != parsed["sentence"]:
            clauses.append(sentence)
            continue
        relation = _RELATION.search(sentence)
        rest, anchor = sentence[relation.end():].strip(), place["phrase"]
        if parsed["earlier"]:
            rest = _INSTEAD.split(rest, maxsplit=1)[0]
        clauses.append(rest[len(anchor):] if rest.casefold().startswith(anchor.casefold()) else rest)
        head = _tokens(_COURTESY.sub("", _LAYOUT_LEAD.sub("", sentence[:relation.start()])))
        named = [row for name in _split(parsed["subject"], elements) for row in _named_elements(name, elements, roles, exact=True)]
        if _leftover(" ".join(head - {_stem(word) for word in _PLACING}), named):
            unread.append(sentence.strip(" .;!"))
    for clause in clauses:
        clause = re.sub(r"^(?:and|but|then|also|please)\s+", "", clause.strip(" ,;.!?"), flags=re.I)
        if not clause or any(rule.fullmatch(clause) for rule in (_SAID_ANYWAY, _REASON)):
            continue
        said, still = _ALSO.match(clause), _STILL.fullmatch(clause)
        if said:
            verb = "remove" if said.group(1).casefold() in _GOES else "keep"
            items = _split(said.group(2), elements)
        else:
            verb, items = "keep", _split(still.group(1), elements) if still else []
        if not any(_named_elements(item, elements, roles) for item in items) and (
                _CHANGED_RESULT.search(clause) or keeps_behavior(clause) and _RESULT.match(clause)):
            continue  # What operating the control shows: parse() reads it, and the verdict checks it.
        if not items:
            unread.append(clause)
        besides = _NOT_MEANT.search(clause)  # "Keep Archive but not Help" says something about Help.
        if besides and any(_named_elements(name, elements, roles) for name in _split(re.sub(
                r"^\W*(?:but\s+)?(?:not|without|never)\s+", "", besides.group(0), flags=re.I), elements)):
            unread.append(clause)
            continue
        for item in items:
            rows = _named_elements(item, elements, roles)
            if rows and _leftover(item, rows):
                unread.append(clause)
                break
            also.append((verb, item))
    return also[:40], unread


def _named_elements(item, elements, roles, exact=False):
    """The elements one listed name means: its exact label first, then a region whose controls it names together."""
    words = _tokens(item)
    same = [row for row in elements if words and words == _tokens(row["label"])]
    if same:
        return same
    if not exact:
        inside = [row for row in elements if row["region"] and _tokens(row["region"]) <= words]
        if inside:  # "The pantry-planner project shortcut" is one of the project shortcuts.
            own = [(row, _tokens(row["label"]) - _tokens(row["region"])) for row in inside]
            return [row for row, label in own if label and label <= words] or inside
    return _resolve_phrase(item, elements, roles)


def _arrangement(parsed, elements, roles, place, answers, earlier=None):
    """An arrangement of several controls, or None when the request is about one control."""
    names = _split(parsed["subject"], elements) or [parsed["subject"]]
    gone, kept, unmatched = [], [], []
    also, unread = _clauses(parsed, place, elements, roles)
    for verb, item in also:
        found = _named_elements(item, elements, roles)
        if not found:
            unmatched.append(f"{verb} {item}")
        together = {row["region"] for row in found} != {""} and all(_tokens(row["region"]) <= _tokens(item) for row in found)
        if verb == "remove" and len(found) > 1 and not together and not re.search(r"[^s]s$", item.casefold()):
            found = _choose(found, item, answers, elements)
            if len(found) != 1:
                return {"question": _which(json.dumps(item), found)}
        for row in found:
            if row not in (gone if verb == "remove" else kept):
                (gone if verb == "remove" else kept).append(row)
    if place["relation"] != "same row" and len(names) < 2:
        # Of a request about one control, what is said about something else on the page counts: checked, or it stops.
        its = [place["anchor"]] + _named_elements(names[0], elements, roles, exact=True)
        others = [row for row in elements if row["id"] not in [one["id"] for one in its]]
        names_other = [_tokens(row["label"]) for row in others if row["label"]] + [
            _tokens(row["region"]) for row in others if row["region"] not in [one["region"] for one in its]]
        main = parsed["sentence"].strip(" .;!")
        unread = [clause for clause in unread if (_DEMAND if clause != main else _REMOVAL).search(clause) or any(
            name and name <= _tokens(clause) and not name <= _tokens(place["phrase"]) for name in names_other)]
        unmatched = [clause for clause in unmatched if clause.startswith("remove ")]
        if not (gone or kept or unread or unmatched):
            return None
    controls = []
    for name in names:
        found = _choose(_named_elements(name, elements, roles, exact=True), name, answers, elements, earlier)
        if len(found) != 1:
            return {"question": _which(json.dumps(name), found) if found else
                    f"Which control is {json.dumps(name)}? It does not match a control on the original page: "
                    + "; ".join(_named(row) for row in elements[:12]) + "."}
        if found[0] not in controls:
            controls.append(found[0])
    if place["anchor"]["id"] in [row["id"] for row in controls]:
        return {"question": f"Where should {json.dumps(parsed['subject'])} go? The request places it relative to itself."}
    clash = [row for row in gone if row in controls or row in kept or row["id"] == place["anchor"]["id"]]
    if gone and any(_NOTHING_GOES.search(sentence) and not re.search(r"\belse\b", sentence, re.I)
                    for sentence in _sentences(parsed["text"])):
        clash = gone
    if clash:
        return {"question": f"Should {_named(clash[0])} stay or go? The request says both."}
    arranged = dict(kind="arrange", subject=parsed["subject"], controls=[_brief(row) for row in controls], place=place,
                    kept=[_brief(row) for row in kept if row not in controls], removed=[_brief(row) for row in gone],
                    unmatched=unmatched, unread=unread, result=parsed["result"], quoted=parsed["quoted"],
                    words=parsed["sentence"])
    there = [holds(elements, row["id"], place) for row in controls]
    if None in there:
        arranged["unresolved"] = "it reports no row for " + _named(controls[there.index(None)]) + " or what it goes next to"
    elif all(there) and not gone and not parsed["moves"] and place["relation"] != "same row":
        return None  # "Fix the Export button below the table" says where it is.
    elif all(there) and not gone:
        return {"question": f"{_named(controls[0])} is already {place['words']} on the original page. Where should it go?"}
    return arranged


def resolve(parsed, report, answers=()):
    """The requirement, from the request and the original page: a dict, {"question": ...} when the request does not
    single out one control or place, or None when it places nothing on this page."""
    elements = report["elements"]
    roles = {row["role"].casefold() for row in elements}

    def anchored(place, pronoun=None):
        if place is None:
            return None, None
        found = _resolve_phrase(place["anchor"], elements, roles, pronoun and pronoun["anchor"], exact=True)
        found = _choose(found, place["anchor"], answers, elements)
        if len(found) != 1:
            return None, (_which(json.dumps(place["anchor"]), found) if found else None)
        if pronoun and found == [pronoun["anchor"]] and place["anchor"].casefold() in ("it", "them", "this", "that"):
            place = dict(place, anchor=pronoun["phrase"], words=place["said"] + " " + pronoun["phrase"])
        return dict(place, phrase=place["anchor"], anchor=_brief(found[0])), None

    place, asked = anchored(parsed["place"])
    if asked:
        return {"question": asked}
    pronoun = place
    earlier, asked = anchored(parsed["earlier"], pronoun)
    if asked:
        return {"question": asked}
    subject = parsed["subject"]
    found = _resolve_phrase(subject, elements, roles)
    if place and not parsed["replaced"] and (parsed["moves"] or found):
        arranged = _arrangement(parsed, elements, roles, place, answers, earlier)
        if arranged:
            return arranged
    if parsed["replaced"]:
        old = parsed["replaced"]
        old_place, asked = anchored(old["place"], pronoun)
        if asked and len(found) != 1:
            return {"question": asked}
        named = _tokens(old["phrase"])
        replaced = found if not named else _resolve_phrase(old["phrase"], elements, roles)
        if not replaced and not found:
            return None  # Neither names anything on this page, as in "use json instead of pickle".
        replaced = [row for row in replaced if not old_place or holds(elements, row["id"], old_place)] or replaced
        replaced = _choose(replaced, old["phrase"] + " " + subject, answers, elements, old_place)
        if len(replaced) != 1:
            return {"question": _which(json.dumps(old["phrase"] if named else subject), replaced) if replaced else
                    f"Which control should {json.dumps(subject)} replace? No control on the original page matches "
                    f"{json.dumps(old['phrase'])}: " + "; ".join(_named(row) for row in elements[:8]) + "."}
        if parsed["place"] and place is None:
            return {"question": f"Where should {json.dumps(subject)} go? {json.dumps(parsed['place']['anchor'])} "
                                "does not match a control on the original page."}
        target = replaced[0]
        return dict(kind="replace", subject=subject, replaced=_brief(target), place=place,
                    around=_neighbours(elements, target["id"]), result=parsed["result"], quoted=parsed["quoted"],
                    words=parsed["sentence"])
    if parsed["place"] and place is None:
        if found and (parsed["moves"] or parsed["earlier"]):
            return {"question": f"Where should {json.dumps(subject)} go? {json.dumps(parsed['place']['anchor'])} does "
                                "not match a control on the original page."}
        return None
    found = _choose(found, subject, answers, elements, earlier)
    if len(found) > 1:
        return {"question": _which(json.dumps(subject), found)}
    if not found:
        if place and not (parsed["moves"] or parsed["earlier"]) and parsed["intent"] not in ("fix", "refactor"):
            return dict(kind="add", subject=subject, place=place, result="new", quoted=[], words=parsed["sentence"])
        if place and (parsed["moves"] or parsed["earlier"]):
            return {"question": f"Which control should go {place['words']}? {json.dumps(subject)} does not match a "
                                "control on the original page: " + "; ".join(_named(row) for row in elements[:8]) + "."}
        return None
    target = found[0]
    if place is None:
        if parsed["moves"]:
            return {"question": f"Where should {_named(target)} go? Name the control it should sit above or below."}
        return None
    if place["anchor"]["id"] == target["id"]:
        return {"question": f"Where should {_named(target)} go? The request places it relative to itself."}
    if earlier and not holds(elements, target["id"], earlier):
        return {"question": f"On the original page {_named(target)} is not {earlier['words']}. Where is the one this "
                            "request means, and where should it go?"}
    if holds(elements, target["id"], place):
        if parsed["moves"] or earlier:
            return {"question": f"{_named(target)} is already {place['words']} on the original page. Where should it go?"}
        return None  # The place only says which control is meant.
    return dict(kind="move", subject=subject, control=_brief(target), place=place, earlier=earlier,
                result=parsed["result"], quoted=parsed["quoted"], words=parsed["sentence"])


def unresolved(parsed, probe=None, why=""):
    """A requirement no probe resolved: what the request's words alone say about it. None for a fix or refactor whose
    place only says which control is meant. probe and why: the registered probe that did not report the original page,
    and what it did instead."""
    kind = "replace" if parsed["replaced"] else "move" if parsed["moves"] or parsed["earlier"] else "place"
    if kind == "place" and parsed["intent"] in ("fix", "refactor"):
        return None
    found = dict(kind=kind, subject=parsed["subject"], place=parsed["place"], earlier=parsed["earlier"],
                 result=parsed["result"], quoted=parsed["quoted"], words=parsed["sentence"], probe=probe)
    if probe:
        found["unresolved"] = why or "it did not report the original page"
    return found


_PAGE_WORD = re.compile(r"\b(?:buttons?|links?|menus?|header|footer|toolbar|sidebar|page|panel|toggle|icons?|checkbox|"
                        r"dropdown|heading|table|screen|shortcuts?|controls?|widgets?|same row)\b", re.I)


def about_a_page(req):
    """Whether an unresolved request names a part of a page. "Move the constants to the top of the file" does not."""
    return bool(_PAGE_WORD.search(req["words"]))


def page_text(raw, tree, is_test):
    """What the original's source shows on a page, from `git grep -n -z` output of the original commit: each visible
    text with its file and the role words its tag stands for, and every role a tag on the page stands for."""
    labels, roles, position = [], set(), 0
    while position < len(raw) and len(labels) < 2000:
        name_end = raw.find("\0", position)
        number_end = raw.find("\0", name_end + 1) if name_end >= 0 else -1
        if number_end < 0:
            break
        line_end = raw.find("\n", number_end + 1)
        if line_end < 0:
            break  # Cut off by the read's size bound: half a line is not read.
        path = raw[position:name_end]
        path = path[len(tree) + 1:] if path.startswith(tree + ":") else path
        line = raw[number_end + 1:line_end]
        position = line_end + 1
        if is_test(path) or path.lower().endswith(_NOT_SOURCE):
            continue
        for tag in _TAG.findall(line):
            if tag.casefold() in _TAG_ROLES:
                roles.update({tag.casefold(), _TAG_ROLES[tag.casefold()]})
        found = [(tag, text) for tag, text in _TEXT_NODE.findall(line)] + _LABEL_ATTRIBUTE.findall(line) + [
            ("", text) for text in _LABEL_ARGUMENT.findall(line)]
        for tag, text in found:
            text = " ".join(text.split())
            if re.search(r"[^\W\d_]{2,}", text):
                tag = tag.casefold()
                labels.append(dict(label=text, path=path, roles=sorted({tag, _TAG_ROLES.get(tag, "")} - {""})))
    return dict(labels=labels, roles=sorted(roles))


def _shows(phrase, row, spatial):
    """Whether a phrase names this visible text: every word of the text is in it, and, unless the request places it
    relative to something on the page, at most one more word, the role its tag stands for ("the Export button")."""
    own, words = _tokens(row["label"]), _tokens(phrase)
    if not own or not own <= words:
        return False
    extra = words - own
    return spatial or not extra or (len(extra) == 1 and extra <= {_stem(role) for role in row["roles"]})


def on_page(parsed, page):
    """Without a probe: the visible texts of the original's source that the control a request moves or replaces
    names, or [] when the request names nothing the source shows. A place the request gives must name something the
    source shows too, a text or a role ("the table"), so "Move the parse helper above the main function" is not read
    as a page."""
    if not (parsed["replaced"] or parsed["moves"] or parsed["earlier"]):
        return []
    places = [place for place in (parsed["place"], parsed["earlier"], (parsed["replaced"] or {}).get("place")) if place]
    phrase = parsed["replaced"]["phrase"] if parsed["replaced"] and _tokens(parsed["replaced"]["phrase"]) else \
        parsed["subject"]
    found = [row for row in page["labels"] if _shows(phrase, row, bool(places))]
    roles = {_stem(role) for role in page["roles"]}
    for place in places:
        anchor = place["anchor"]
        if anchor.casefold() in _PRONOUNS:
            continue
        if not (any(_shows(anchor, row, True) for row in page["labels"]) or (_tokens(anchor) and _tokens(anchor) <= roles)):
            return []
    seen, shown = set(), []
    for row in found:
        if (row["label"], row["path"]) not in seen:
            seen.add((row["label"], row["path"]))
            shown.append(dict(label=row["label"], path=row["path"]))
    return shown[:3]


# What a request says about something other than its subject: what stays as it is, and what it is compared with.
_CLAUSES = re.compile(r"[.;:!?\n]+(?=\s|$)|,|\s+(?:but|and|while)\s+(?=(?:please\s+)?(?:keep|leave|preserve|retain|do not|don't|never|without)\b)", re.I)
_KEPT = re.compile(r"^\s*(?:please\s+|but\s+|and\s+)*(?:keep|leave|preserve|retain|do not|don't|never)\b", re.I)
_ASIDE = re.compile(r"\b(?:without|unlike|like|similar to|(?:the )?same (?:\w+ )?as|just as|rather than|instead of|in place of|"
                    r"except|(?:but|and) not)\b.*$", re.I | re.S)


def _asked(request):
    """The words of what a request asks for, without its asides. All of them where nothing else is left."""
    clauses = [_ASIDE.sub("", clause) for clause in _CLAUSES.split(request) if not _KEPT.search(clause)]
    return _tokens(" ".join(clauses)) or _tokens(request)


def _own_words(control):
    """The words that tell one control from another: "Export button" is known by "export"."""
    words = _tokens(control)
    return words - {_stem(word) for word in _FILLERS | _TEXT_ROLES} or words


def subject_words(req):
    """The words that name what a request is about, without general ones such as "button" or "text"."""
    return {word for word in _own_words(req["subject"]) - _GENERAL if len(word) > 2}


def request_words(request):
    return {word for word in _asked(request) - _GENERAL if len(word) > 2}


def spoken(module, test):
    """The texts one test's own code names, such as the control it presses. Not the test's name in its declaration."""
    cls, _, method = test.rpartition(".")
    found = [fn for node in (module.body if module else ()) if isinstance(node, ast.ClassDef) and node.name == cls
             for fn in node.body if getattr(fn, "name", None) == method]
    return [node.value for fn in found for node in ast.walk(fn)
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value != test]


def unobserved(request, rows, page, paths=(), spoken=None):
    """Why what the declared checks observe is not what the request asks for, or "". A check of something the request
    does not name says nothing about it, however faithfully it was made.

    rows: the declared observations that are to show a change, and the others under a true "kept". page: what the
    original's source shows (page_text). paths: the changed files, whose controls the request can mean. spoken: for each
    declared test the texts its own code names. Words the request and a declaration share decide, so a declaration that
    names its control in other words than the request is refused, never guessed."""
    asked = _asked(request)
    controls = {}
    for shown in page["labels"]:
        if {"button", "a", "label"} & set(shown["roles"]) and shown["path"] in paths:
            own = _tokens(shown["label"])
            if own - {_stem(word) for word in _PLACING | _TEXT_ROLES}:
                controls[frozenset(own)] = shown["label"]
    observed, seen, others = [], [], []
    for row in rows:
        words = _own_words(row["control"])
        named = {label for own, label in controls.items() if own <= _tokens(row["action"]) and not own <= asked}
        texts = [frozenset(_tokens(text)) for text in (spoken or {}).get((row["module"], row["test"]), ())]
        if not any(words <= text for text in texts):
            named |= {controls[text] for text in texts if text in controls and not text <= asked}
        seen.append(words)
        if not row.get("kept") and words and words <= asked and not named:
            observed.append(words)
        elif not row.get("kept"):
            others.append(", ".join(sorted(named)) or row["control"])
    if not observed:
        return ("The declared display checks observe " + ", ".join(dict.fromkeys(others or ["nothing that changes"]))
                + ", which is not what the request names.")
    missing = [label for own, label in controls.items() if own <= asked and not any(own <= words or words <= own for words in seen)]
    if missing:
        return "The request also names " + ", ".join(sorted(missing)) + ", and no declared display check observes it."
    return ""


OBSERVE_REQUESTED = ("Declare a check of what the request names, with \"control\" in the request's own words, and make the change "
                     "there. If the request does not name what should change, send a new one that does.")


# Code as it is written, not prose: anything in backticks, or a name with an underscore, an inner capital, a dot between
# parts or a path separator, or followed by "()". A plain word is never read as code: "page", "table" or "Export" can
# name what a page shows as well as a function.
_BACKTICKED = re.compile(r"`([^`\n]{1,120})`")
_CODE_WORD = re.compile(r"(?<![\w./-])([A-Za-z_][\w./-]*\w)(\(\))?")


def _code_word(word, called):
    return (called or "_" in word or "/" in word or bool(re.search(r"[a-z0-9][A-Z]", word))
            or bool(re.fullmatch(r"[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)+", word) and len(word) > 3))


def code_named(parsed):
    """The code a request names, as written, in what it places, moves or replaces and where: function, class, module
    or file names. Resolved against the original's program by the caller (definitions); nothing here decides that they
    exist."""
    text = parsed.get("named") or parsed["sentence"]
    names = [name.strip().rstrip("()") for name in _BACKTICKED.findall(text)]
    names += [word for word, called in _CODE_WORD.findall(_BACKTICKED.sub(" ", text)) if _code_word(word, called)]
    unique = []
    for name in names:
        if name and name not in unique and re.fullmatch(r"[\w./-]{1,120}", name):
            unique.append(name)
    return unique[:8]


def is_path(name):
    return "/" in name or name.endswith(".py")


def leaf(name):
    """The name a definition of this code has: a module's file stem, or the last part of a dotted name."""
    if is_path(name):
        return name.rsplit("/", 1)[-1][:-3] if name.endswith(".py") else name.rsplit("/", 1)[-1]
    return name.rsplit(".", 1)[-1]


def texts(node):
    """The text a piece of parsed code contains: its string constants and the literal parts of its f-strings,
    docstrings excepted."""
    docs = {id(item.body[0].value) for item in ast.walk(node)
            if isinstance(item, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and item.body
            and isinstance(item.body[0], ast.Expr) and isinstance(item.body[0].value, ast.Constant)}
    return [item.value for item in ast.walk(node) if isinstance(item, ast.Constant) and isinstance(item.value, str)
            and id(item) not in docs and item.value.strip()][:500]


def defined(module, name):
    """Each definition of name in a parsed module: a function, class or method of that name, or a statement that assigns
    the name at the module's top level."""
    found = [node for node in ast.walk(module)
             if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.name == name]
    return found + [stmt for stmt in _bindings(module).get(name, []) if not isinstance(stmt, (tuple, ast.FunctionDef,
                                                                                             ast.AsyncFunctionDef,
                                                                                             ast.ClassDef))]


def top_level(module, node):
    """Whether a module defines node at its top level, rather than inside a class or a function."""
    return any(node is bound for bound in _bindings(module).get(getattr(node, "name", None), []))


def _shared(module):
    """The text a module assigns at its top level, which code can also reach by a name RockFlow does not follow
    (globals(), getattr)."""
    return [stmt.value.value for stmt in module.body if isinstance(stmt, (ast.Assign, ast.AnnAssign))
            and isinstance(stmt.value, ast.Constant) and isinstance(stmt.value.value, str)]


def _parents(node):
    return {id(child): item for item in ast.walk(node) for child in ast.iter_child_nodes(item)}


def _stored(target):
    """The names an assignment target binds."""
    return [item.id for item in ast.walk(target) if isinstance(item, ast.Name) and isinstance(item.ctx, ast.Store)]


def _binds(stmt):
    """The names a statement binds where it stands, for an assignment, loop or with statement."""
    if isinstance(stmt, ast.Assign):
        return [name for target in stmt.targets for name in _stored(target)]
    if isinstance(stmt, (ast.AnnAssign, ast.AugAssign, ast.For, ast.AsyncFor, ast.NamedExpr)):
        return _stored(stmt.target)
    if isinstance(stmt, (ast.With, ast.AsyncWith)):
        return [name for item in stmt.items if item.optional_vars is not None for name in _stored(item.optional_vars)]
    return []


def _bindings(module):
    """What a module binds at its top level, by name, read through the if, try, for and with blocks at that level: a
    def or class, an assigning statement, or (import statement, alias)."""
    found = {}

    def visit(body):
        for stmt in body:
            if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                found.setdefault(stmt.name, []).append(stmt)
                continue
            if isinstance(stmt, (ast.Import, ast.ImportFrom)):
                for alias in stmt.names:
                    found.setdefault((alias.asname or alias.name).split(".")[0], []).append((stmt, alias))
            for name in _binds(stmt):
                found.setdefault(name, []).append(stmt)
            for block in ("body", "orelse", "finalbody"):
                if isinstance(stmt, (ast.If, ast.Try, ast.For, ast.AsyncFor, ast.While, ast.With, ast.AsyncWith)):
                    visit(getattr(stmt, block, []))
            for handler in getattr(stmt, "handlers", []):
                visit(handler.body)

    visit(module.body)
    return found


def _module_path(dotted, level, importer, files):
    """The original's own Python file an import names, or None for code from outside it (an installed package)."""
    parts = [part for part in (dotted or "").split(".") if part]
    folder = importer.split("/")[:-1]
    if level:
        if level - 1 > len(folder):
            return None
        roots = ["/".join(folder[:len(folder) - (level - 1)] + parts)]
    else:
        roots = ["/".join(parts)] + (["/".join(folder + parts)] if folder else [])
    for root in roots:
        for candidate in (root + ".py", root + "/__init__.py"):
            if candidate.strip("/") in files:
                return candidate.strip("/")
    if not level and parts:
        # A package below the repository root (src/pkg/labels.py for pkg.labels): one own file, on a path boundary.
        ends = ("/" + "/".join(parts) + ".py", "/" + "/".join(parts) + "/__init__.py")
        below = [path for path in files if path.endswith(ends)]
        return below[0] if len(below) == 1 else None
    return None


def _free(node):
    """The names code reads from outside itself, each with the attribute it reads first (labels.EXPORT -> ("labels",
    "EXPORT")) or None for a bare use. Names it binds itself are not free: its parameters, assignment targets, loop and
    comprehension variables, imports, and the functions and classes it defines."""
    bound = set()
    for item in ast.walk(node):
        if isinstance(item, ast.Name) and isinstance(item.ctx, (ast.Store, ast.Del)):
            bound.add(item.id)
        elif isinstance(item, ast.arg):
            bound.add(item.arg)
        elif isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and item is not node:
            bound.add(item.name)
        elif isinstance(item, ast.alias):
            bound.add((item.asname or item.name).split(".")[0])
        elif isinstance(item, ast.ExceptHandler) and item.name:
            bound.add(item.name)
    parents = _parents(node)
    used = []
    for item in ast.walk(node):
        if isinstance(item, ast.Name) and isinstance(item.ctx, ast.Load) and item.id not in bound:
            parent = parents.get(id(item))
            attr = parent.attr if isinstance(parent, ast.Attribute) and parent.value is item else None
            if (item.id, attr) not in used:
                used.append((item.id, attr))
    return used


_BUILTINS = frozenset(dir(builtins))
# How much of the original's program one request's named code may lead RockFlow through, and how much of a file it
# names is read. Past either, what the code may show is unread, never assumed absent.
_REACH_NODES, _REACH_MODULES, _REACH_FILE = 400, 40, 65536


def reach(load, files, read, path, node, callers=()):
    """The text code can show, read from the parsed program of the original, never run: its own string constants and
    those of what it reaches by name. That is what an enclosing function assigns to a name it reads, what its module
    defines, assigns or imports from the original's own modules (labels.EXPORT, from labels import EXPORT,
    LABELS["export"]), the class of a method, what the original's own callers pass it (callers: [(path, call)]), and the
    files of the original it names by path (labels.json). load(path) is the original's parsed module or None; files are
    the original's own paths, tests excepted; read(path) is a file's text or None. -> ([(text, path)], unread): unread
    says what could not be followed there, a name bound nowhere, a module that cannot be parsed, or more code than
    RockFlow follows. Text from outside the original's own files (an installed package, the environment, a database) is
    not read."""
    modules, found, unread, queue, seen = {}, [], [], [], set()

    def module(where):
        if where not in modules:
            modules[where] = load(where) if len(modules) < _REACH_MODULES else None
            if modules[where] is None:
                unread.append(f"{where} could not be read")
            else:
                modules[where] = (modules[where], _parents(modules[where]), _bindings(modules[where]))
        return modules[where]

    def add(where, item):
        if id(item) not in seen:
            seen.add(id(item))
            queue.append((where, item))

    def follow(where, item, name, attr, chain=()):
        """Queue what name, read by item in the module at where, is bound to; False where it is bound nowhere."""
        if (where, name, attr) in chain:
            return True
        chain += ((where, name, attr),)
        _, parents, bindings = module(where)
        scope = parents.get(id(item))
        while scope is not None:  # Enclosing functions first: a parameter is data, an assignment is followed.
            if isinstance(scope, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
                if name in {arg.arg for arg in ast.walk(scope.args) if isinstance(arg, ast.arg)}:
                    return True
                local = [stmt for stmt in ast.walk(scope) if name in _binds(stmt)] + [
                    stmt for stmt in ast.walk(scope)
                    if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and stmt.name == name
                    and stmt is not scope]
                if local:
                    for stmt in local:
                        add(where, stmt)
                    return True
            scope = parents.get(id(scope))
        if name in bindings:
            for bound in bindings[name]:
                if not isinstance(bound, tuple):
                    add(where, bound)
                    continue
                stmt, alias = bound
                if isinstance(stmt, ast.Import):
                    dotted = alias.name if alias.asname else alias.name.split(".")[0]
                    imported(_module_path(dotted, 0, where, files), dotted, 0, where, attr, chain)
                    continue
                origin = _module_path(stmt.module, stmt.level, where, files)
                if origin is not None and module(origin) and alias.name in module(origin)[2]:
                    follow(origin, module(origin)[0], alias.name, attr, chain)  # Followed through re-exports.
                    continue
                dotted = ".".join(filter(None, [stmt.module, alias.name]))
                imported(_module_path(dotted, stmt.level, where, files), dotted, stmt.level, where, attr, chain)
            return True
        for stmt, _ in [bound for bound in bindings.get("*", []) if isinstance(bound, tuple)]:
            origin = _module_path(stmt.module, stmt.level, where, files)
            if origin is not None and module(origin) and name in module(origin)[2]:
                return follow(origin, module(origin)[0], name, attr, chain)
        return bool(bindings.get("*")) or name in _BUILTINS or (name.startswith("__") and name.endswith("__"))

    def imported(target, dotted, level, importer, attr, chain):
        """Queue what an imported own module shows where it is read: the attribute read, a submodule of that name, or
        the whole module. Code from outside the original's own files is not read."""
        if target is None or not module(target):
            return
        tree, _, inner = module(target)
        submodule = _module_path(dotted + "." + attr, level, importer, files) if attr and attr not in inner else None
        if attr and attr in inner:
            follow(target, tree, attr, None, chain)
        elif submodule is not None and module(submodule):
            add(submodule, module(submodule)[0])
        else:
            add(target, tree)

    add(path, node)
    if module(path):
        found += [(text, path) for text in _shared(module(path)[0])]
        parent = module(path)[1].get(id(node))
        if isinstance(parent, ast.ClassDef) and isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            add(path, parent)  # A method shows what its class sets: class attributes, and what __init__ assigns.
    for where, call in callers:
        if module(where):
            for argument in list(call.args) + [keyword.value for keyword in call.keywords]:
                add(where, argument)
    done = 0
    while queue:
        where, item = queue.pop(0)
        if not module(where):
            continue
        done += 1
        if done > _REACH_NODES:
            unread.append("more code than RockFlow follows")
            break
        own = texts(item)
        found += [(text, where) for text in own]
        for text in own:
            for named in _named_files(text, files)[:3]:
                body = read(named)
                if body is None:
                    unread.append(f"{named} could not be read")
                else:
                    found += [(line, named) for line in _file_texts(named, body)]
        for name, attr in _free(item):
            if not follow(where, item, name, attr):
                unread.append(f"{name} is bound nowhere in the original's source")
    return found, unread[:5]


def _named_files(text, files):
    """The original's own files a string names by path or file name (labels.json, config/labels.yaml)."""
    name = text.strip().replace("\\", "/").lstrip("./")
    if not re.fullmatch(r"[\w./-]{1,160}\.[A-Za-z0-9]{1,8}", name) or name.endswith(".py"):
        return []
    return sorted(path for path in files if path == name or path.endswith("/" + name))


def _file_texts(path, body):
    """The text a data file holds: a JSON file's strings, or any other file's lines."""
    if len(body) > _REACH_FILE:
        return [body[:_REACH_FILE]]
    if path.endswith(".json"):
        try:
            data = json.loads(body)
        except ValueError:
            data = None
        if data is not None:
            values, stack = [], [data]
            while stack and len(values) < 500:
                value = stack.pop()
                if isinstance(value, str) and value.strip():
                    values.append(value)
                elif isinstance(value, dict):
                    stack += list(value.keys()) + list(value.values())
                elif isinstance(value, list):
                    stack += value
            return values
    return [line.strip() for line in body.splitlines() if line.strip()][:500]


def calls_to(module, name):
    """The calls in a parsed module to code of this name: name(...) or anything.name(...)."""
    return [node for node in ast.walk(module) if isinstance(node, ast.Call)
            and ((isinstance(node.func, ast.Name) and node.func.id == name)
                 or (isinstance(node.func, ast.Attribute) and node.func.attr == name))]


def code_only(parsed, found):
    """Whether the request changes code rather than what a page shows, from found: [{"name", "path", "texts",
    "unread"}], the original's definitions of the code it names with the text each can show ([(text, path)], see reach)
    and what could not be read. {"code": [...]} when it names code the original defines, none of that code can show text
    the request also names, and all of it could be read. {"shows": {...}} when some can show such text: that code can
    show it on a page, so the request may change a control. {"unread": {...}} when what some can show could not be
    read. None when it names no code the original defines."""
    if not found:
        return None
    words = _tokens(parsed.get("text") or parsed["sentence"])
    leaves = {leaf(row["name"]) for row in found}
    for row in found:
        for text, origin in row["texts"]:
            own = _tokens(text)
            if own and own <= words and text.strip() not in leaves:
                return {"shows": dict(name=row["name"], path=row["path"], text=" ".join(text.split())[:80],
                                      **({"from": origin} if origin != row["path"] else {}))}
    for row in found:
        if row.get("unread"):
            return {"unread": dict(name=row["name"], path=row["path"], what=row["unread"][0])}
    code = []
    for row in found:
        if dict(name=row["name"], path=row["path"]) not in code:
            code.append(dict(name=row["name"], path=row["path"]))
    return {"code": code[:6]}


# Assertions that call what they are given and pass only when it raises or warns: assertRaises(Error, f, x).
_RAISES = frozenset(("assertRaises", "assertRaisesRegex", "assertWarns", "assertWarnsRegex", "raises", "warns"))


def _callee(func):
    return func.id if isinstance(func, ast.Name) else func.attr if isinstance(func, ast.Attribute) else None


def _dotted(node):
    """self.result for an attribute chain on a name, the name for a name; None for anything else."""
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    return ".".join([node.id] + parts[::-1]) if isinstance(node, ast.Name) else None


def _root(node):
    """The name or attribute chain an expression reads into: tasks for tasks[0]["done"], self.board for
    self.board.rows."""
    while isinstance(node, (ast.Subscript, ast.Starred)):
        node = node.value
    return _dotted(node)


def _test_scope(module, label):
    scope = module
    for part in label.split("::", 1)[-1].split("."):
        scope = next((node for node in getattr(scope, "body", [])
                      if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == part),
                     None)
        if scope is None:
            return None
    return scope


def changes(definition):
    """The parameters a definition changes: ones it assigns or deletes through (task["done"] = True), calls a method on
    for its effect alone (tasks.sort(), path.write_text(...)), or opens in a with statement. What it only reads, or
    hands to other code (print(tasks)), is not changed. -> (parameters, changed)"""
    params = [arg.arg for arg in definition.args.posonlyargs + definition.args.args + definition.args.kwonlyargs]
    changed = set()
    for stmt in ast.walk(definition):
        targets = (stmt.targets if isinstance(stmt, (ast.Assign, ast.Delete)) else
                   [stmt.target] if isinstance(stmt, (ast.AugAssign, ast.AnnAssign)) else [])
        roots = [_root(target.value) for target in targets if isinstance(target, (ast.Attribute, ast.Subscript))]
        call = stmt.value if isinstance(stmt, ast.Expr) else None
        if isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute):
            roots.append(_root(call.func.value))
        if isinstance(stmt, (ast.With, ast.AsyncWith)):
            roots += [item.id for entry in stmt.items for item in ast.walk(entry.context_expr)
                      if isinstance(item, ast.Name)]
        changed.update(root.split(".")[0] for root in roots if root and root.split(".")[0] in params)
    return params, changed


def tied(module, label, code, lines=(), load=None, files=()):
    """Whether the test label names (path::Class.method or path::function) in a parsed test module asserts on what the
    code a request names returns or does. The assertion that failed on the original (lines, from its traceback), or,
    without one, any assertion in the test, must depend on: a value a call of that code returns, or one derived from it;
    an argument the code changes (see changes), read after the call; the error or warning it raises (assertRaises); or
    the result of running it through the project's own code that calls what it is given (run(board.page, tasks)).
    Referring to the code, or calling it and ignoring what it returns, is not enough. code: [{"leaf", "path", "module",
    "top", "definitions"}]: module is true for a named module, top for a function its module defines at the top level
    (reached only through that module, so json.load is not board.load), definitions are the candidate's."""
    scope = _test_scope(module, label)
    if scope is None:
        return False
    test_path = label.split("::", 1)[0]
    bindings = _bindings(module)
    imports = [item for items in bindings.values() for item in items if isinstance(item, tuple)] + [
        (stmt, alias) for stmt in ast.walk(scope) if isinstance(stmt, (ast.Import, ast.ImportFrom))
        for alias in stmt.names]

    def imported_as(path):
        """How the test reaches the module at path: the names it binds to that module, and those it binds to what it
        imports from it by name."""
        modules, members = set(), {}
        for stmt, alias in imports:
            if isinstance(stmt, ast.Import):
                if _module_path(alias.name, 0, test_path, files) == path:
                    modules.add(alias.asname or alias.name)
            elif _module_path(stmt.module, stmt.level, test_path, files) == path:
                members[alias.asname or alias.name] = alias.name
            elif _module_path(".".join(filter(None, [stmt.module, alias.name])), stmt.level, test_path, files) == path:
                modules.add(alias.asname or alias.name)
        return modules, members

    names, receivers, whole, effects = set(), {}, set(), {}
    for row in code:
        modules, members = imported_as(row["path"]) if row.get("path") else (set(), {})
        if row.get("module"):
            whole |= modules  # Any call into a named module: board.anything(...).
            continue
        names.add(row["leaf"])
        names.update(name for name, member in members.items() if member == row["leaf"])
        # A module's own function is reached through that module; a method, through any object.
        receivers[row["leaf"]] = modules if row.get("top") else None
        for definition in row.get("definitions", []):
            if isinstance(definition, (ast.FunctionDef, ast.AsyncFunctionDef)):
                effects.setdefault(row["leaf"], []).append(changes(definition))

    def reference(node):
        if isinstance(node, ast.Name):
            return node.id in names
        if not isinstance(node, ast.Attribute):
            return False
        if _dotted(node.value) in whole:
            return True
        if node.attr not in receivers:
            return False
        return receivers[node.attr] is None or _dotted(node.value) in receivers[node.attr]

    def named_call(call):
        return isinstance(call, ast.Call) and reference(call.func)

    def runs(call):
        """Whether call hands named code to the project's own code that calls it."""
        handed = [(index, None) for index, arg in enumerate(call.args) if reference(arg)] + [
            (None, keyword.arg) for keyword in call.keywords if keyword.arg and reference(keyword.value)]
        if not handed or load is None:
            return False
        definition = _own_function(call.func, bindings, test_path, load, files)
        if definition is None:
            return False
        params = [arg.arg for arg in definition.args.posonlyargs + definition.args.args]
        wanted = {params[index] if index is not None and index < len(params) else keyword for index, keyword in handed}
        return any(isinstance(item, ast.Call) and isinstance(item.func, ast.Name) and item.func.id in wanted
                   for item in ast.walk(definition))

    while True:  # Aliases of the named code: helper = board.open_count.
        aliases = {name for stmt in ast.walk(scope) if isinstance(stmt, ast.Assign) and reference(stmt.value)
                   for target in stmt.targets for name in _stored(target)} - names
        if not aliases:
            break
        names |= aliases
    tainted = set()

    def depends(expr):
        for item in ast.walk(expr):
            if isinstance(item, ast.Call) and (named_call(item) or runs(item)):
                return True
            if isinstance(item, (ast.Name, ast.Attribute)) and _dotted(item) in tainted:
                return True
        return False

    for call in [item for item in ast.walk(scope) if named_call(item)]:
        # What the code changes of what it is given is an effect a later assertion can read.
        for params, changed in effects.get(_callee(call.func), []):
            offset = 1 if params[:1] in (["self"], ["cls"]) and isinstance(call.func, ast.Attribute) else 0
            if offset and params[0] in changed and _root(call.func.value):
                tainted.add(_root(call.func.value))
            for index, arg in enumerate(call.args):
                if index + offset < len(params) and params[index + offset] in changed and _root(arg):
                    tainted.add(_root(arg))
            for keyword in call.keywords:
                if keyword.arg in changed and _root(keyword.value):
                    tainted.add(_root(keyword.value))
    while True:  # What is assigned from such a value depends on it too.
        before = len(tainted)
        for stmt in ast.walk(scope):
            source = (stmt.value if isinstance(stmt, (ast.Assign, ast.AugAssign, ast.AnnAssign, ast.NamedExpr)) else
                      stmt.iter if isinstance(stmt, (ast.For, ast.AsyncFor)) else None)
            if source is not None and depends(source):
                targets = stmt.targets if isinstance(stmt, ast.Assign) else [stmt.target]
                tainted.update(root for root in map(_root, targets) if root)
            if isinstance(stmt, (ast.With, ast.AsyncWith)):
                for entry in stmt.items:
                    if entry.optional_vars is not None and depends(entry.context_expr) and _root(entry.optional_vars):
                        tainted.add(_root(entry.optional_vars))
            if (isinstance(stmt, ast.Call) and isinstance(stmt.func, ast.Attribute) and _root(stmt.func.value)
                    and not (_callee(stmt.func) or "").startswith("assert")
                    and any(depends(arg) for arg in list(stmt.args) + [k.value for k in stmt.keywords])):
                tainted.add(_root(stmt.func.value))  # rows.append(board.open_count(tasks))
        if len(tainted) == before:
            break

    assertions = []
    for item in ast.walk(scope):
        if isinstance(item, ast.Assert):
            assertions.append((item, depends(item.test)))
        elif isinstance(item, ast.Call) and (_callee(item.func) or "").startswith("assert"):
            if _callee(item.func) in _RAISES:
                assertions.append((item, any(reference(arg) or depends(arg) for arg in item.args[1:])))
            else:
                receiver = item.func.value if isinstance(item.func, ast.Attribute) else None
                assertions.append((item, any(depends(arg) for arg in list(item.args) + [k.value for k in item.keywords])
                                   or (receiver is not None and _dotted(receiver) != "self" and depends(receiver))))
        elif isinstance(item, (ast.With, ast.AsyncWith)) and any(
                isinstance(entry.context_expr, ast.Call) and _callee(entry.context_expr.func) in _RAISES
                for entry in item.items):
            assertions.append((item, any(isinstance(inner, ast.Call) and (named_call(inner) or runs(inner))
                                         for stmt in item.body for inner in ast.walk(stmt))))
    failed = [(node, holds) for node, holds in assertions
              if any(node.lineno <= line <= (node.end_lineno or node.lineno) for line in lines)]
    return any(holds for _, holds in (failed or assertions))


def _own_function(func, bindings, importer, load, files):
    """The project's own function a call in a test calls: one the test module defines, or one it imports from a module
    of the project (streamlit.run, from helpers import run). None for anything else."""
    if isinstance(func, ast.Name):
        bound, attr = bindings.get(func.id, []), None
    elif isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
        bound, attr = bindings.get(func.value.id, []), func.attr
    else:
        return None
    for item in bound:
        if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) and attr is None:
            return item
        if not isinstance(item, tuple):
            continue
        stmt, alias = item
        if isinstance(stmt, ast.Import) and attr:
            where, name = _module_path(alias.name, 0, importer, files), attr
        elif isinstance(stmt, ast.ImportFrom) and attr is None:
            where, name = _module_path(stmt.module, stmt.level, importer, files), alias.name
        else:
            continue
        tree = load(where) if where else None
        if tree is not None:
            return next((node for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                         and node.name == name), None)
    return None


def _code(req):
    return ", ".join(f"{row['name']} ({row['path']})" for row in req["code"][:3])


def untied(req, tests):
    """Why tests that failed on the original and pass on the candidate do not show a change to the code the request
    names: none asserts on what it returns or changes (see tied)."""
    listed = ", ".join(tests[:3]) + (f" and {len(tests) - 3} more" if len(tests) > 3 else "")
    return (f"This request names {_code(req)}, code the original defines, but no test that fails on the original and "
            f"passes on the candidate asserts on what that code returns or changes: {listed} "
            f"{'does' if len(tests) == 1 else 'do'} not. A test that only refers to the code, or calls it and ignores "
            "what it returns, does not show the change. So what the request changes is unverified: the exact patch "
            "stays downloadable, but Accept is withheld. To correct: " + CORRECT["code"])


def _shown(value):
    return json.dumps(value, ensure_ascii=False)[:300]


def _outcome(req, name, start, finish, original, candidate):
    """(status, reason) for what operating the control displays: original's control on the original, candidate's on
    the candidate."""
    first, second = original["actions"].get(start), candidate["actions"].get(finish)
    action = f"operating {name}"
    for label, seen in (("original", first), ("candidate", second)):
        if seen is None:
            return UNVERIFIED, f"the probe did not report {action} on the {label}, so its result is unverified."
        if seen["before"] == seen["after"]:
            return UNVERIFIED, (f"on the {label} the page displayed {_shown(seen['after'])} both before and after "
                                f"{action}, so the probe does not show what operating it does.")
    if req["result"] == "changed":
        flat = json.dumps(second["after"], ensure_ascii=False)
        if not req["quoted"]:
            return UNVERIFIED, (f"the request changes what {action} displays without quoting the new result, so the new "
                                f"result ({_shown(second['after'])}) is not verified automatically.")
        missing = [text for text in req["quoted"] if text not in flat]
        if missing:
            return CONTRADICTED, (f"the request asks {action} to display {json.dumps(missing[0])}, but on the candidate "
                                  f"it displays {_shown(second['after'])}.")
        return VERIFIED, (f"{action} displays the requested {', '.join(map(json.dumps, req['quoted']))} on the candidate "
                          f"(on the original it displayed {_shown(first['after'])}).")
    if first["after"] != second["after"]:
        return CONTRADICTED, (f"{action} displayed {_shown(first['after'])} on the original and displays "
                              f"{_shown(second['after'])} on the candidate, and the request does not change what it does.")
    return VERIFIED, f"{action} displays the same {_shown(second['after'])} on both, which differs from what each displayed just before."


def _where(elements, target, place):
    """Where target sits relative to place's anchor, in the words of the relation the request used."""
    side = _side(elements, target, place["anchor"]["id"])
    if side is None:
        return "elsewhere"
    pair = ("above", "below") if place["said"] in ("above", "below", "over", "under", "underneath", "beneath",
                                                    "on top of") else ("before", "after")
    return f"{pair[0] if side['before'] else pair[1]} {place['phrase']}"


def _order(rows, one, other):
    """Whether one is on a row above, the same row as or a row below other. None when the probe reports no row."""
    first, second = rows[one].get("row"), rows[other].get("row")
    return None if None in (first, second) else (first > second) - (first < second)


def unchecked(req):
    """What an arrangement asks for that no part of it checks, in one sentence, or "". It can never be verified."""
    said = [f"{json.dumps(part)} names nothing the project's UI probe lists" for part in req.get("unmatched") or ()]
    said += [f"{json.dumps(part)} is not a part of a request that RockFlow can check" for part in req.get("unread") or ()]
    return "; ".join(said) + "." if said else ""


def _arranged(req, original, candidate, ids):
    """The verdict on an arrangement: every part must be shown, and one part that is contradicted decides."""
    place, wrong, open_, shown, missing = req["place"], [], [], [], set()
    for control in req["controls"]:
        name = _named(control)
        there = holds(candidate["elements"], control["id"], place) if control["id"] in ids else None
        if control["id"] not in ids:
            open_.append(f"{name} is not on the candidate page under the same id.")
            missing.add("control")
            continue
        if there is None:
            open_.append(f"the probe reports no row for {name} on the candidate.")
            missing.add("location")
        elif not there:
            wrong.append(f"{name} is not {place['words']} on the candidate page.")
    for control in req["controls"] + req["kept"]:
        if control["id"] not in ids:
            if control in req["kept"]:
                wrong.append(f"{_named(control)} is gone from the candidate page, and the request keeps it.")
            continue
        if control in req["kept"] and control["id"] not in original["actions"]:
            if control["role"].casefold() not in _TEXT_ROLES:
                open_.append(f"the probe did not operate {_named(control)}, so whether it still does the same is unverified.")
                missing.add("action")
            continue  # Text such as a title: it is there, and there is nothing to operate.
        asked = dict(req, result="same") if control in req["kept"] else req
        status, said = _outcome(asked, _named(control), control["id"], control["id"], original, candidate)
        if status == CONTRADICTED:
            wrong.append(said)
        elif status == UNVERIFIED:
            open_.append(said)
            missing.add("action")
        else:
            shown.append(control)
    wrong += [f"{_named(control)} is still on the candidate page, and the request removes it."
              for control in req["removed"] if control["id"] in ids]
    named = {row["id"] for row in req["controls"] + req["kept"] + req["removed"]}
    wrong += [f"{_named(row)} is gone from the candidate page, and the request does not say so."
              for row in original["elements"] if row["id"] not in ids and row["id"] not in named]
    before = {row["id"]: row for row in original["elements"]}
    wrong += [f"{_named(row)} is new on the candidate page, and the request does not ask for it."
              for row in candidate["elements"] if row["id"] not in before]
    # What the request does not move, the place itself included, keeps its order and its rows.
    moving = {row["id"] for row in req["controls"]}
    fixed = [name for name in before if name in ids and name not in moving]
    order = {name: at for at, name in enumerate(ids)}
    shifted = next(((one, other) for at, one in enumerate(fixed) for other in fixed[at + 1:]
                    if order[one] > order[other] or _order(before, one, other) != _order(ids, one, other)), None)
    if shifted:
        wrong.append(f"{_named(before[shifted[0]])} and {_named(before[shifted[1]])} are placed differently to each other "
                     "on the candidate page, and the request moves neither.")
    if unchecked(req):
        open_.append(unchecked(req))
        missing.add("control")
    if wrong:
        return CONTRADICTED, [text[0].upper() + text[1:] for text in wrong + open_], [], "not_met"
    if open_:
        return UNVERIFIED, [text[0].upper() + text[1:] for text in open_], sorted(missing), \
            "unread" if unchecked(req) else "report"
    moved = [row for row in req["controls"] if not holds(original["elements"], row["id"], place)]
    listed = ", ".join(row["label"] or row["id"] for row in req["controls"])
    reasons = [f"{listed}: each is {place['words']} on the candidate page"
               + (f", and {len(moved)} of them {'was' if len(moved) == 1 else 'were'} not on the original." if moved else ".")]
    reasons.append(f"Operating each of {', '.join(row['label'] or row['id'] for row in shown)} displays the same on both "
                   "versions, and something other than just before.")
    if req["kept"]:
        reasons.append("Still there: " + ", ".join(map(_named, req["kept"])) + ".")
    if req["removed"]:
        reasons.append("Gone, as requested: " + ", ".join(map(_named, req["removed"])) + ".")
    return VERIFIED, reasons, [], ""


def verify(req, original, candidate, same_fixture):
    """(status, reasons, unverified) for the requirement, from the probe's report on each version."""
    what = f"{json.dumps(req['subject'])}" + (f" {req['place']['words']}" if req.get("place") else "")
    if req.get("probe") is None:
        shown = "".join(f" The original's source shows {json.dumps(row['label'])} in {row['path']}."
                        for row in (req.get("shown") or [])[:1])
        if req["kind"] == "place":
            said = (f"No project UI probe observed the original page, so whether {what} names a control the original "
                    "already has, where it is, and what operating it displays are unverified. A declared UI check that "
                    "reports that control missing on the original and shows it on the candidate would show a control new "
                    "with this change.")
        else:
            said = (f"No project UI probe observed the original page, so which control {what} names, if it names one, "
                    "where it was, and what operating it displays are unverified.")
        return UNVERIFIED, [said + _shows_text(req) + shown + " " + ORDINARY], ["control", "location", "action"], "probe"
    if not resolved(req):
        return UNVERIFIED, [f"The project's UI probe ({req['probe']}) did not report the original page: "
                            f"{req.get('unresolved') or 'it resolved no control there'}. So which control {what} names, "
                            "where it was, and what operating it displays are unverified. " + ORDINARY], \
            ["control", "location", "action"], "report"
    for label, seen in (("original", original), ("candidate", candidate)):
        if not isinstance(seen, dict) or "error" in seen:
            why = (seen or {}).get("error", "it did not run") if isinstance(seen, dict) else "it did not run"
            return UNVERIFIED, [f"The project's UI probe did not report the {label} page: {why}."], ["control", "location", "action"], "report"
    if not same_fixture:
        return UNVERIFIED, ["The project's UI probe did not use one and the same fixture file on both versions."], \
            ["control", "location", "action"], "report"
    after = candidate["elements"]
    ids = {row["id"]: row for row in after}
    place = req.get("place")
    if place and place["anchor"]["id"] not in ids:
        return UNVERIFIED, [f"{_named(place['anchor'])} is not on the candidate page under the same id, so whether the "
                            f"control is {place['words']} is unverified."], ["location"], "report"
    if req["kind"] == "add":
        made = [row for row in after if row["id"] not in {e["id"] for e in original["elements"]}
                and _matches(req["subject"], row, {e["role"].casefold() for e in after})]
        there = [row for row in made if holds(after, row["id"], place)]
        if made and None in [holds(after, row["id"], place) for row in made]:
            return UNVERIFIED, ["The project's UI probe reports no row for " + ", ".join(map(_named, made[:3])) + " or what "
                                f"it goes next to, so whether it is {place['words']} is unverified."], ["location"], "report"
        if not made:
            return UNVERIFIED, [f"The project's UI probe lists no new control matching {json.dumps(req['subject'])} on "
                                f"the candidate page, so whether it is {place['words']} is unverified."], ["location"], "report"
        if not there:
            return CONTRADICTED, [f"The new {', '.join(map(_named, made[:3]))} is not {place['words']} on the "
                                  "candidate page."], [], "not_met"
        if len(there) > 1:
            return UNVERIFIED, [f"Several new controls match {json.dumps(req['subject'])} {place['words']}: "
                                + "; ".join(map(_named, there[:4])) + "."], ["control"], "report"
        return VERIFIED, [f"{_named(there[0])} is new: the original page has no control matching "
                          f"{json.dumps(req['subject'])}, and the candidate shows it {place['words']}."], [], ""
    if req["kind"] == "move":
        control = req["control"]
        name = _named(control)
        if control["id"] not in ids:
            return UNVERIFIED, [f"{name} is not on the candidate page under the same id, so the control "
                                f"{place['words']} there is not shown to be the one that moved."], ["control"], "report"
        reasons, status = [], VERIFIED
        if not holds(after, control["id"], place):
            stayed = holds(after, control["id"], req["earlier"]) if req.get("earlier") else (
                _side(after, control["id"], place["anchor"]["id"]) == _side(original["elements"], control["id"],
                                                                                place["anchor"]["id"]))
            status = CONTRADICTED
            reasons.append(f"{name} is not {place['words']} on the candidate page" + (
                ": it stayed where it was on the original." if stayed else "."))
        result, said = _outcome(req, control["label"] or control["id"], control["id"], control["id"], original, candidate)
        if status == VERIFIED and result == VERIFIED:
            was = req["earlier"]["words"] if req.get("earlier") else _where(original["elements"], control["id"], place)
            return VERIFIED, [f"{name} was {was} on the original page and is {place['words']} on the candidate, and "
                              + said], [], ""
        # Only a verified place and a verified result verify a move: anything else contradicts it or leaves it open.
        status = CONTRADICTED if CONTRADICTED in (status, result) else UNVERIFIED
        reasons.append(said[0].upper() + said[1:])
        missing = [] if status == CONTRADICTED else ["action"]
        return status, reasons, missing, "not_met" if status == CONTRADICTED else "report"
    if req["kind"] == "arrange":
        return _arranged(req, original, candidate, ids)
    replaced = req["replaced"]
    roles = {row["role"].casefold() for row in after}
    matching = [row for row in after if _matches(req["subject"], row, roles)]
    where = place["words"] if place else f"where {_named(replaced)} was"
    there = [row for row in matching if (holds(after, row["id"], place) if place else _between(after, row["id"], req["around"]))]
    still = replaced["id"] in ids and _between(after, replaced["id"], req["around"]) and all(
        ids[replaced["id"]][key] == replaced[key] for key in ("role", "label"))
    if still and (not there or there == [ids[replaced["id"]]]):
        return CONTRADICTED, [f"{_named(replaced)} is unchanged where it was on the candidate page: nothing replaced it"
                              + (f", and nothing matching {json.dumps(req['subject'])} is {place['words']}." if place else ".")], [], "not_met"
    if not there:
        return CONTRADICTED, [f"No control matching {json.dumps(req['subject'])} is {where} on the candidate page."], [], "not_met"
    if len(there) > 1:
        return UNVERIFIED, [f"Several controls match {json.dumps(req['subject'])} {where}: "
                            + "; ".join(map(_named, there[:4])) + "."], ["control"], "report"
    if still:
        return CONTRADICTED, [f"{_named(replaced)} is still where it was on the candidate page, so it was not replaced."], [], "not_met"
    new = there[0]
    result, said = _outcome(req, _named(new), replaced["id"], new["id"], original, candidate)
    if result == VERIFIED:
        return VERIFIED, [f"{_named(new)} takes the place of {_named(replaced)}: it is {where} on the candidate page, "
                          f"and the original control is no longer there. Operating {replaced['label'] or replaced['id']} "
                          f"on the original and {new['label'] or new['id']} on the candidate: " + said], [], ""
    return result, [said[0].upper() + said[1:]], [] if result == CONTRADICTED else ["action"], \
        "not_met" if result == CONTRADICTED else "report"


def _shows_text(req):
    """Why code the request names did not establish that it changes only code."""
    row, unread = req.get("shows"), req.get("unread")
    if row:
        found = (f"reads the text {json.dumps(row['text'])} from {row['from']}" if row.get("from") else
                 f"contains the text {json.dumps(row['text'])}")
        return (f" It names {row['name']} ({row['path']}), code the original defines, but that code {found}, which the "
                "request names too, so the request may change what a page shows.")
    if unread:
        return (f" It names {unread['name']} ({unread['path']}), code the original defines, but not all the text that "
                f"code can show could be read from the original's source ({unread['what']}), so the request may change "
                "what a page shows.")
    return ""


def missing(req):
    """What a placement, move or replacement nothing resolved still needs, and how to provide it: said wherever
    RockFlow would otherwise ask for unittest examples, which cannot show a control. None once the project's probe
    resolved the request on the original, or for code the request names (code_only), which the usual rules decide."""
    if req["kind"] not in ("move", "replace", "place", "arrange") or resolved(req) or req.get("code"):
        return None
    _, reasons, _, correct = verify(req, None, None, False)
    return " ".join(reasons) + " To correct: " + CORRECT[correct]


def describe(req):
    """One sentence for the operator: what this request was resolved to, before anything runs."""
    verb = {"move": "moves", "replace": "replaces"}.get(req["kind"], "places")
    if req.get("probe") is None:
        held = ("only the project's UI check can verify which control it names, where it is and what operating it "
                "displays, so this candidate is kept with its patch but cannot be accepted. " + ORDINARY[:-1]
                if req["kind"] in ("move", "replace") else
                "this candidate can be accepted only when a declared check reports that control missing on the original "
                "and shows it on the candidate; otherwise it is kept with its patch but cannot be accepted. "
                + ORDINARY[:-1])
        shown = "".join(f" (the original's source shows {json.dumps(row['label'])} in {row['path']})"
                        for row in (req.get("shown") or [])[:1])
        return (f"This request {verb} {json.dumps(req['subject'])} on the page{shown}, and no project UI probe is "
                f"registered to observe the original: {held}.{_shows_text(req)}")
    if not resolved(req):
        return (f"This request {verb} {json.dumps(req['subject'])} on the page, but the project's UI probe "
                f"({req['probe']}) did not report the original page: {req.get('unresolved') or 'it resolved no control'}. "
                "Which control it names is unresolved, so this candidate is kept with its patch but cannot be accepted. "
                "To correct: " + CORRECT["report"])
    if req["kind"] == "add":
        return (f"RockFlow resolved this request against the original page: {json.dumps(req['subject'])} is new and "
                f"goes {req['place']['words']}. The project's UI probe checks that the candidate shows it there.")
    if req["kind"] == "arrange":
        parts = [", ".join(map(_named, req["controls"])) + f" go {req['place']['words']}"]
        if req["kept"]:
            parts.append(", ".join(map(_named, req["kept"])) + " stay" + ("s" if len(req["kept"]) == 1 else ""))
        if req["removed"]:
            parts.append(", ".join(map(_named, req["removed"])) + " go away")
        return ("RockFlow resolved this request against the original page: " + "; ".join(parts) + ". Operating each "
                "control must display the same result as before. The project's UI probe checks this on the original and "
                "on this candidate with the same fixture; the candidate's own tests cannot stand in for it."
                + (f" Not checked by it: {', '.join(map(json.dumps, req['unmatched']))}." if req["unmatched"] else ""))
    result = ("what operating it displays changes as the request says" if req["result"] == "changed"
              else "operating it must display the same result as before")
    if req["kind"] == "move":
        return (f"RockFlow resolved this request against the original page: {_named(req['control'])} moves "
                f"{req['place']['words']}, and {result}. The project's UI probe checks both on the original and on "
                "this candidate with the same fixture; the candidate's own tests cannot stand in for it.")
    return (f"RockFlow resolved this request against the original page: {json.dumps(req['subject'])} replaces "
            f"{_named(req['replaced'])}" + (f" and goes {req['place']['words']}" if req.get("place") else " in its place")
            + f", and {result}. The project's UI probe checks both on the original and on this candidate with the "
            "same fixture; the candidate's own tests cannot stand in for it.")


def _steps(req, reasons):
    subject = _named(req["control"]) if req.get("control") else _named(req["replaced"]) if req.get("replaced") else \
        json.dumps(req["subject"])
    if req.get("controls"):
        subject = ", ".join(map(_named, req["controls"]))
    where = req["place"]["words"] if req.get("place") else "in the place of the control it replaces"
    steps = [" ".join(reasons)[:600],
             f"Inspect the original and this candidate in HTML Preview with the same data and confirm {subject} is "
             f"{where} on the candidate" + (" and was elsewhere on the original. " if req["kind"] in ("move", "replace")
                                            else ", and whether the original already had it. " if req["kind"] == "place"
                                            else ". ")
             + LAYOUT_ONLY]
    if req["kind"] in ("move", "replace", "arrange"):
        steps.append(f"Verify the click with {CLICK_CHECK}, on both versions with the same data: confirm what operating "
                     "it displays " + ("changes as the request says." if req["result"] == "changed" else "is the same."))
    elif req["kind"] == "place":
        steps.append(f"Verify the click with {CLICK_CHECK}, on both versions with the same data: if the original "
                     "already had this control, confirm what operating it displays is the same.")
    return steps


def apply(proof, req, verdict, binding, *, decides=True):
    """Record the requirement's verdict in the proof. It decides what the request's control and action show: a
    declared check cannot stand in for it, and its contradiction stops the candidate whatever the checks showed."""
    status, reasons, missing, correct = verdict
    seen = proof.setdefault("ui_behavior", dict(version=1, observations={}, binding=binding))
    seen["binding"] = binding
    record = dict(kind=req["kind"], subject=req["subject"], status=status, reason=" ".join(reasons)[:1500],
                  unverified=missing, words=req.get("words", ""), probe=req.get("probe"))
    for key in ("control", "controls", "kept", "removed", "unmatched", "replaced", "place", "earlier", "result", "quoted", "unresolved", "shown", "shows",
                "unread"):
        if req.get(key) is not None:
            record[key] = req[key]
    if correct:
        record["correct"] = CORRECT[correct]
    seen["request"] = record
    said = " ".join(reasons)
    if status == CONTRADICTED:
        if (proof.get("status") == "not_demonstrated" and seen.get("blocker")
                and seen["blocker"].get("issue") != "nothing_changed"):
            # A declared check already stopped it: both are said, the declared check's code is kept.
            proof["reason"] = (proof["reason"] + " The request itself is not met either: " + said)[:2000]
            return
        seen["blocker"] = dict(issue="request_not_met", correct=CORRECT["not_met"])
        proof.update(status="not_demonstrated", reason_code="ui_request_not_met", request_coverage="unverified",
                     reason=(said + " To correct: " + CORRECT["not_met"])[:2000])
        return
    if proof.get("status") == "not_demonstrated" and seen.get("blocker") and seen["blocker"].get("issue") != "nothing_changed":
        return  # A declared check that contradicts or cannot be read stops the candidate on its own.
    if status == UNVERIFIED:
        record["items"] = [dict(test="request::" + (req.get("control") or req.get("replaced") or (req.get("controls") or [{}])[0]).get("id", req["subject"]),
                                steps=_steps(req, reasons))]
        held = (said + " The candidate and its exact patch are kept, but Accept is held back until this is shown. "
                "To correct: " + CORRECT[correct])[:2000]
        if proof.get("status") == "not_demonstrated" and not seen.get("blocker") and not resolved(req):
            # Nothing observed the requested control, so this verdict is no observation and cannot replace the run's
            # own reason for stopping: it stays stopped, and what the request still needs is said too. Advice to set up
            # unittest examples is dropped: no example can show a control, only the project's UI check can.
            proof["reason"] = (" ".join(proof.get("reason", "").replace(SETUP_ACTION, "").split())
                               + " The requested control is unverified as well: " + said + " To correct: "
                               + CORRECT[correct])[:2000]
            return
        # Either way the record above lists this request for the operator, and Accept refuses it until it is shown.
        if decides and not proof.get("incomplete"):
            seen.pop("blocker", None)
            proof.update(status="manual_preview", reason_code="ui_request_unverified", request_coverage="unverified",
                         reason=held)
        else:
            proof.setdefault("warnings", []).append(held)
        return
    if req["kind"] in ("add", "place") or not decides:
        return  # A new control's result is the declared checks' to show; other evidence keeps its own status.
    if proof.get("status") == "manual_preview":
        return  # A declared check that could not run here stays listed.
    seen.pop("blocker", None)
    proof.update(status="ui_behavior_demonstrated", reason_code="ui_request_verified", request_coverage="ui_request",
                 reason=(said + " The project's UI probe observed both versions with the same fixture.")[:2000])


def shown_new(req, rows):
    """Without a probe, a request that places a control is shown to add it only by a declared check that ran on the
    original and reported that same control missing, with nothing an existing control showed beside it. A move or a
    replacement needs the original page observed and is never shown this way."""
    if req["kind"] != "place":
        return False
    outcomes = [row["outcome"] for row in rows.values()]
    words = _tokens(req["subject"])
    return (any(row["outcome"] == "introduced" and _tokens(row["control"]) and _tokens(row["control"]) <= words
                for row in rows.values())
            and not any(outcome in ("demonstrated", "kept", "moved", "unchanged") for outcome in outcomes))
