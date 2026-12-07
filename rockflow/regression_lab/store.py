"""Where the regression lab keeps what it observed. Nothing here is read by the engine.

    <dashboard home>/regression-lab.json                 {"enabled": true} switches the lab on for that home
    <project storage>/regression-lab/<run id>/run.json   what the lab observed and decided for one run
    <project storage>/regression-lab/<run id>/events.jsonl   every check and model call the lab made for it
    <project storage>/regression-lab/conversations/<id>.json   what the operator confirmed, per report
    <project storage>/regression-lab/decisions.json      the operator's decisions about kept examples
    <project storage>/regression-lab/proposals/          exact example-file changes for the project owner

There is no ledger of kept examples. Which examples are kept is read from the example file on the target
branch, and where each came from is read from the pilot's own accepted run records, every time it is needed.
The run records under <project storage>/runs are never written here. Removing regression-lab.json returns
the dashboard home to the pilot exactly as it is; the lab's records stay where they are and are not read.
"""
import hashlib
import re

from ..core import Record, load, lock, now, save

RUN_ID = re.compile(r"[0-9]{8}-[0-9]{6}-[0-9a-f]{10}")
CONVERSATION_ID = re.compile(r"[0-9a-z][0-9a-z-]{0,63}")


def options(home):
    """The lab's switches for one dashboard home. Anything but a JSON object with "enabled": true is off.

    reading (default true) asks the project's model, in the review role, for a second reading of the report.
    It can only add a question; it never removes one and never permits anything.
    held_out (default false) lets the lab run a candidate the operator approved and the pilot verified on a
    few more literal examples, under the rule the engine applies to a follow-up change. Every card that
    offers the approval says so before the operator approves.
    """
    try:
        data = load(home / "regression-lab.json")
    except (OSError, ValueError):
        data = None
    data = data if isinstance(data, dict) else {}
    return dict(enabled=data.get("enabled") is True, held_out=data.get("held_out") is True,
                reading=data.get("reading") is not False)


def enabled(home):
    return options(home)["enabled"]


def root(storage):
    return storage / "regression-lab"


def run_directory(storage, key):
    if not RUN_ID.fullmatch(str(key)):
        raise ValueError("Invalid run ID")
    return root(storage) / key


def read(storage, key):
    """The lab's record for one run, or None when the lab never looked at it."""
    try:
        state = load(run_directory(storage, key) / "run.json")
    except (OSError, ValueError):
        return None
    return state if isinstance(state, dict) and state.get("lab") == 1 else None


def raw(storage, key):
    """The bytes of the lab's record for one run, or None when there is none."""
    try:
        return (run_directory(storage, key) / "run.json").read_bytes()
    except (OSError, ValueError):
        return None


def damaged(storage, key):
    """True when the lab wrote a record for this run and it can no longer be read as one."""
    try:
        return (run_directory(storage, key) / "run.json").exists() and read(storage, key) is None
    except (OSError, ValueError):
        return True


def record(storage, run):
    """The lab's own record beside (never inside) a run: its checks and model calls are noted here.

    base and trigger are copied from the run because the engine's permission rule reads them from the record
    a check is run for: the lab's checks are permitted exactly when the same check would be for that run.
    """
    directory = run_directory(storage, run["id"])
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    state = read(storage, run["id"]) or {"lab": 1, "run": run["id"], "created": now()}
    state.update(base=run["base"], trigger=run.get("trigger") or {})
    return Record(directory, state)


def conversation(storage, conversation_id):
    """What the operator settled in one conversation, per report: see report()."""
    try:
        state = load(_conversation_path(storage, conversation_id))
    except (OSError, ValueError):
        state = {}
    state = state if isinstance(state, dict) else {}
    state.setdefault("reports", {})
    return state


def report(talk, words):
    """What is settled for one report in a conversation: {"confirmed": {input: result}, "asked_again": n}, and
    "held_back": the confirmed inputs that came from a row held back from the change.

    Keyed by the operator's own words, so a different request in the same conversation starts clean.
    """
    key = hashlib.sha256(" ".join(words.split()).encode("utf-8")).hexdigest()[:20]
    return talk["reports"].setdefault(key, {"confirmed": {}, "asked_again": 0})


def save_conversation(storage, conversation_id, state):
    path = _conversation_path(storage, conversation_id)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    save(path, state)


def _conversation_path(storage, conversation_id):
    if not CONVERSATION_ID.fullmatch(str(conversation_id)):
        raise ValueError("Invalid conversation ID")
    return root(storage) / "conversations" / (conversation_id + ".json")


def decisions(storage):
    """The operator's decisions about kept examples, oldest first. A missing or unreadable file is none."""
    try:
        found = load(root(storage) / "decisions.json")
    except (OSError, ValueError):
        return []
    return [item for item in found if isinstance(item, dict)] if isinstance(found, list) else []


def add_decision(storage, decision):
    directory = root(storage)
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    with lock(directory / "decisions.lock"):
        save(directory / "decisions.json", decisions(storage) + [decision])


def origins(storage, limit=2000):
    """{(file, example id): where it came from}, read from the pilot's accepted run records.

    The pilot records the request, the examples a run added and the acceptance. Nothing else is needed to
    name a kept example by the report it came from, however the change was accepted. The lab's own record
    for that run, when there is one, adds the plain sentence a reading gave for the behavior.
    """
    found = {}
    try:
        folders = sorted(path for path in (storage / "runs").iterdir() if RUN_ID.fullmatch(path.name))
    except OSError:
        return found
    for folder in folders[-limit:]:
        try:
            run = load(folder / "run.json")
        except (OSError, ValueError):
            continue
        if not isinstance(run, dict) or not isinstance(run.get("acceptance"), dict):
            continue
        accepted = run["acceptance"]
        words = {}
        for item in ((read(storage, folder.name) or {}).get("gate") or {}).get("examples", []):
            words[(item.get("file"), item.get("id"))] = (item.get("reading") or {}).get("behavior", "")
        for path, rows in (run.get("required_literal_cases") or {}).items():
            for row in rows:
                found.setdefault((path, row["id"]), dict(
                    file=path, id=row["id"], input=row["input"], expected=row["expected"], run=folder.name,
                    report=(run.get("request") or ""), commit=accepted.get("commit", ""),
                    accepted=accepted.get("time", ""), behavior=words.get((path, row["id"]), "")))
    return found
