"""What came of each task: whether it was accepted, what it took, and what the person says about it. No Streamlit.

Two sources, kept apart. The engine's own run records and event logs say what was tried and accepted, how long RockFlow
worked, how many model calls it made and how often it stopped for the person. HOME/outcomes.json holds the one thing no
record can know: the person's own minutes, whether the result was right, and what their usual way would have taken.
Nothing is estimated here. A figure without a record behind it is None, and the pages say "not recorded".
"""
from datetime import datetime
import json
from pathlib import Path
import threading

from .configure import Invalid, write_json
from .core import Stop, load, now

FILE = "outcomes.json"
# The person's verdict on a finished task. The checks and the review passing is not the same as the result being right.
RESULTS = {"right": "It was right", "wrong": "It was wrong", "regression": "It broke something else",
           "false_check": "RockFlow said it was verified, and it was not"}
PREFER = {"rockflow": "RockFlow", "usual": "My usual way", "unsure": "Not sure"}
SOURCES = {"measured": "I measured it", "estimate": "It is an estimate"}
MINUTES = ("active", "upkeep", "usual")
LONGEST = 6000  # Minutes: 100 hours on one task is a typing mistake.
_LOCK = threading.Lock()


# --------------------------------------------------------------------- what the person says
def _checked(value):
    problems, kept = [], {}
    if not isinstance(value, dict) or set(value) - {*MINUTES, "result", "prefer", "usual_from", "time"}:
        raise Invalid(["This is not a record of a task."])
    for name, words in zip(MINUTES, ("Your minutes on the task", "Minutes on RockFlow itself", "Minutes your usual way takes")):
        minutes = value.get(name)
        if minutes is None:
            continue
        if type(minutes) is not int or not 0 <= minutes <= LONGEST:
            problems.append(f"{words} must be a whole number from 0 to {LONGEST:,}.")
        else:
            kept[name] = minutes
    for name, known in (("result", RESULTS), ("prefer", PREFER), ("usual_from", SOURCES)):
        if value.get(name) is not None:
            if value[name] not in known:
                problems.append(f"Unknown choice for {name}.")
            else:
                kept[name] = value[name]
    if "usual" not in kept:
        kept.pop("usual_from", None)
    elif "usual_from" not in kept:
        problems.append("Say whether the time of your usual way was measured or is an estimate.")
    if problems:
        raise Invalid(problems)
    return kept


def said(home):
    """{turn id: what the person recorded}. A damaged file is refused, never read as "nothing recorded"."""
    path = Path(home) / FILE
    if not path.exists():
        return {}
    try:
        tasks = load(path)["tasks"]
        return {key: dict(_checked(value), time=str(value.get("time", ""))) for key, value in tasks.items()}
    except (Stop, OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        raise Stop(f"What you recorded about earlier tasks cannot be read, and is left as it is: {path}") from exc


def record(home, task, value):
    """Keep what the person says about one task. Nothing said at all removes the record."""
    kept = _checked(value)
    with _LOCK:
        tasks = said(home)
        tasks.pop(task, None)
        if kept:
            tasks[task] = dict(kept, time=now())
        write_json(home, Path(home) / FILE, {"tasks": tasks})


# --------------------------------------------------------------------- what the records say
def _events(directory):
    try:
        with (Path(directory) / "events.jsonl").open(encoding="utf-8") as stream:
            for line in stream:
                try:
                    event = json.loads(line)
                    yield datetime.fromisoformat(event["time"]), event["stage"], bool(event.get("beside"))
                except (ValueError, KeyError, TypeError):
                    continue  # A crash can cut a line short.
    except OSError:
        return


STOPS = ("needs_input", "route_question", "blocked", "interrupted")  # The run went no further without the person.
AFTER = ("accepted", "abandoned")  # Said about a run that had ended: its waiting before is nobody's work.


def _spent(directory):
    """(seconds RockFlow worked, times it stopped for the person), or None where there is no readable log."""
    first = last = stopped = None
    seconds, stops = 0.0, 0
    for at, stage, beside in _events(directory):
        if beside:
            continue
        if stage in AFTER and first is not None:
            break
        if first is None:
            first = at
        elif stopped is None:
            seconds += max(0.0, (at - last).total_seconds())
        last, stopped = at, None
        if stage in STOPS:
            stopped, stops = at, stops + 1
    return None if first is None else (seconds, stops)


def cost(turn):
    """What one task took, over every run made for it, from its records: seconds, stops, calls and tokens."""
    runs = [run for run in [*turn.get("earlier", ()), turn.get("run")] if run]
    folders = [turn["directory"]]
    if turn.get("run_directory"):
        folders += [Path(turn["run_directory"]).parent / run["id"] for run in runs]
    spent = [_spent(folder) for folder in folders]
    calls = [record.get("model_calls") for record in [turn["turn"], *runs]]
    tokens = [(run.get("token_usage") or {}).get("total_tokens") for run in runs]
    known = [item for item in spent if item]
    worked = [item for item in spent[1:] if item] or known  # Reading the request is short, and the page's time leaves it out too.
    return {"seconds": sum(item[0] for item in worked) if worked else None, "stops": sum(item[1] for item in known) if known else None,
            "calls": sum(count for count in calls if type(count) is int) if any(type(count) is int for count in calls) else None,
            # A total that leaves out a run would be too low without saying so.
            "tokens": sum(tokens) if tokens and all(type(count) is int for count in tokens) else None}


def outcome(status, change):
    """accepted, answered, nothing (it found nothing to change), open (still under way or waiting) or unfinished."""
    key = status["key"]
    if key in ("accepted", "answered"):
        return key
    if key == "no_change":
        return "nothing"
    if key == "stopped":
        return "unfinished"
    return "open"


def row(turn, change):
    """One task as the results count it."""
    return dict(cost(turn), turn=turn["id"], title=turn["title"], change=change, outcome=outcome(turn["status"], change))


# --------------------------------------------------------------------- together
def net(task, mine):
    """Minutes this task saved by the person's own figures, or None when a figure is missing.

    What the usual way would have taken counts only for a finished task the person called right. Any other task saved
    nothing, and what it took is still counted. RockFlow's own upkeep is always taken off."""
    if not mine or "active" not in mine or "result" not in mine and task["outcome"] in ("accepted", "answered"):
        return None
    if task["outcome"] == "open":
        return None
    gained = 0
    if task["outcome"] in ("accepted", "answered") and mine["result"] == "right":
        if "usual" not in mine:
            return None
        gained = mine["usual"]
    return gained - mine["active"] - mine.get("upkeep", 0)


def total(tasks, recorded):
    """The sums over some tasks. A sum of which no part is recorded is None. known: how many tasks a sum has."""
    changes = [task for task in tasks if task["change"]]
    asked = [task for task in tasks if not task["change"]]
    mine = [(task, recorded[task["turn"]]) for task in tasks if task["turn"] in recorded]
    nets = [(net(task, one), one) for task, one in mine]
    nets = [(minutes, one) for minutes, one in nets if minutes is not None]

    def add(values):
        values = [value for value in values if value is not None]
        return sum(values) if values else None

    done = [task for task in tasks if task["outcome"] in ("accepted", "answered")]
    judged = [recorded[task["turn"]]["result"] for task in done if recorded.get(task["turn"], {}).get("result")]
    # A wrong result that was noticed before it was accepted is still a wrong result.
    every = [one["result"] for _, one in mine if one.get("result")]
    return {"tried": len(changes), "accepted": sum(task["outcome"] == "accepted" for task in changes),
            "open": sum(task["outcome"] == "open" for task in changes),
            "asked": len(asked), "answered": sum(task["outcome"] == "answered" for task in asked),
            "done": len(done), "judged": len(judged), "right": judged.count("right"), "said": len(every),
            **{name: every.count(name) for name in ("wrong", "regression", "false_check")},
            **{name: add(task[name] for task in tasks) for name in ("seconds", "stops", "calls")},
            "active": add(one.get("active") for _, one in mine), "timed": sum("active" in one for _, one in mine),
            "upkeep": add(one.get("upkeep") for _, one in mine),
            "net": add(minutes for minutes, _ in nets), "netted": len(nets), "tasks": len(tasks),
            "estimated": any(one.get("usual_from") == "estimate" for _, one in nets),
            "prefer": {name: sum(one.get("prefer") == name for _, one in mine) for name in PREFER}}
