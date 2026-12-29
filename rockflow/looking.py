"""Look before asking: a model may not call data missing, or ask for a file or an example, while something it may read is unread.

The engine decides from its own record of what was read and searched. A question of that kind goes back once per run, with the
files to look at. When it is asked after all, the person is told where was looked. This gives no new access: only files in the
project's read scope and its listed local inputs are ever named, and never a hidden check's files.
"""
import re

_THING = r"(?:data(?:sets?|bases?)?|files?|examples?|samples?|rows?|csvs?|tables?|schemas?|columns?|extracts?|spreadsheets?|exports?|workbooks?|records?|inputs?|fixtures?)"
_ASKED = re.compile(
    rf"\b(?:provide|share|send|upload|attach|paste|supply|(?:give|show) (?:me|us)|point me to|where (?:is|are|can i find))\b[^.?!]{{0,80}}\b{_THING}\b"
    rf"|\b{_THING}\b[^.?!]{{0,60}}\b(?:missing|absent|unavailable|not (?:available|found|provided|included|present|visible|there|supplied|given|shared|attached))\b"
    rf"|\b(?:missing|without|no access to|(?:do not|don't|cannot|can't|could not|couldn't) (?:have|see|find|access|locate))\b[^.?!]{{0,60}}\b{_THING}\b"
    rf"|\b(?:have|got|is there|are there)\b[^.?!]{{0,40}}\b(?:sample|example)s?\b", re.I)
# What should happen is the person's to say, also when it is about files or missing rows.
_CHOICE = re.compile(r"\W*(?:(?:and|or|if|when)\b[^,]*,\s*)?(?:should|shall|would(?! you)|do you want|what should|which|how should|when(?! can))\b", re.I)
_DATA = (".csv", ".tsv", ".json", ".jsonl", ".parquet", ".xlsx", ".xls", ".sqlite", ".sqlite3", ".db", ".db3", ".duckdb", ".feather", ".sql", ".yaml", ".yml", ".xml", ".txt")
_CONFIGURATION = ("package.json", "package-lock.json", "tsconfig.json", "requirements.txt", "docker-compose.yml", "docker-compose.yaml")
SHOWN = 8

# Told to every role that can inspect source and may ask the operator something.
INSTRUCTION = """

Before you call data missing or ask for a file, a sample or an example, look for it in the repository and in
local_read_only. Ask for none that a read or a search can show. If it is not there, say what you looked for.
A database in committed_local_read is read like one in local_read_only: the file for its schema, then with "table" for a row
sample, and with "columns":["name"] for up to 12 columns of your choice. A data file that is there but cannot be opened is not
missing: name it and say what would let you read it, and make up no example in its place."""
ROUTING = ("You cannot see the project's files here, so do not ask for data, a file or an example: the next step looks for it in the "
           "repository. Return the action the message asks for, or a question about what is really the operator's choice")


def asks_for_data(question):
    """Whether a question calls data missing or asks for a file, a sample or an example."""
    return isinstance(question, str) and any(
        _ASKED.search(sentence) and not _CHOICE.match(sentence) for sentence in re.split(r"(?<=[.?!;:])\s+|\n+", question))


def _seen(explorer):
    return set(getattr(explorer, "read_paths", ())) | set(getattr(explorer, "refused_paths", ()))


def unread(explorer):
    """The data files and local inputs a model may read and has not, best match for the request first."""
    seen = _seen(explorer)
    return [path for path in explorer.collection if path not in seen and (
        path in explorer.local_files
        or path.lower().endswith(_DATA) and path.rpartition("/")[2].lower() not in _CONFIGURATION)]


def problem(question, explorer):
    """Why this question goes back, or '' when it may be asked."""
    if not asks_for_data(question):
        return ""
    left = unread(explorer)
    if left:
        return ("Look before you ask for data. These files can be read and were not: " + ", ".join(left[:12])
                + (f" and {len(left) - 12} more" if len(left) > 12 else "") + ". Read the ones that may answer it. Ask only for what none of them has")
    if not _seen(explorer) and not explorer.searches:
        return "Look before you ask for data: nothing was read or searched yet. Inspect the repository first"
    return ""


def where(question, explorer):
    """What the person is told below such a question, from the engine's own record."""
    if not asks_for_data(question):
        return ""

    def some(names):
        names = list(dict.fromkeys(names))
        return ", ".join(names[:SHOWN]) + (f" and {len(names) - SHOWN} more" if len(names) > SHOWN else "")
    read, left = sorted(getattr(explorer, "read_paths", ())), unread(explorer)
    parts = ["read " + some(read)] if read else []
    if explorer.searches:
        parts.append("searched for " + some(f"“{term}”" for term in explorer.searches))
    return ("\n\nWhere I looked: " + ("; ".join(parts) if parts else "nowhere yet") + "."
            + (f" Not opened: {some(left)}." if left else "")
            + "".join(f" Not readable: {path}, {why}." for path, why in sorted(getattr(explorer, "unopened", {}).items())[:SHOWN]))
