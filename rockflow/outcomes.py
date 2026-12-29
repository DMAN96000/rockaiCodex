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

from .configure import Invalid, _write_json, settings_guard
from .core import Stop, load, now, text
from .model import usage_counts

FILE = "outcomes.json"
# The person's verdict on a finished task. The checks and the review passing is not the same as the result being right.
RESULTS = {"right": "It was right", "wrong": "It was wrong", "regression": "It broke something else",
           "false_check": "RockFlow said it was verified, and it was not"}
PREFER = {"rockflow": "RockFlow", "usual": "My usual way", "unsure": "Not sure"}
SOURCES = {"measured": "I measured it", "estimate": "It is an estimate"}
MINUTES = ("active", "upkeep", "usual")
LONGEST = 6000  # Minutes: 100 hours on one task is a typing mistake.
LINE = 200  # Characters of a line of the person's own words.
_LOCK = threading.Lock()


# --------------------------------------------------------------------- what the person says
def _checked(value):
    problems, kept = [], {}
    if not isinstance(value, dict) or set(value) - {*MINUTES, "result", "prefer", "usual_from", "solved", "time"}:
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
    try:
        kept.update({"solved": solved} if (solved := _line(value.get("solved"), "The problem it solved")) else {})
    except Invalid as exc:
        problems += exc.problems
    if problems:
        raise Invalid(problems)
    return kept


def _line(value, label):
    """One line of the person's own words, or "" for none."""
    if value is None or value == "":
        return ""
    try:
        return " ".join(text(value, label, LINE).split()) if str(value).strip() else ""
    except Stop as exc:
        raise Invalid([f"{exc}."]) from exc


def _read(home):
    """(tasks, projects) as kept. A damaged file is refused, never read as "nothing recorded"."""
    path = Path(home) / FILE
    if not path.exists():
        return {}, {}
    try:
        value = load(path)
        tasks = {key: dict(_checked(one), time=str(one.get("time", ""))) for key, one in value["tasks"].items()}
        return tasks, {key: {"used": _line(one["used"], "The note"), "time": str(one.get("time", ""))}
                       for key, one in value.get("projects", {}).items()}
    except (Stop, OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        raise Stop(f"What you recorded about earlier tasks cannot be read, and is left as it is: {path}") from exc


def said(home):
    """{turn id: what the person recorded}."""
    return _read(home)[0]


def used(home):
    """{project id: {"used", "time"}}: who uses it now, in the person's own words. Nothing else says that it is in use."""
    return _read(home)[1]


def _keep(home, change):
    path = Path(home) / FILE
    with _LOCK, settings_guard([path], required=False):  # The guard also holds off another dashboard on this home.
        tasks, projects = _read(home)
        change(tasks, projects)
        _write_json(home, path, {"tasks": tasks, **({"projects": projects} if projects else {})})


def record(home, task, value):
    """Keep what the person says about one task. Nothing said at all removes the record."""
    kept = _checked(value)

    def change(tasks, _):
        tasks.pop(task, None)
        if kept:
            tasks[task] = dict(kept, time=now())
    _keep(home, change)


def record_use(home, project, words):
    """Keep who uses a project now. No words remove the note."""
    words = _line(words, "The note")

    def change(_, projects):
        projects.pop(project, None)
        if words:
            projects[project] = {"used": words, "time": now()}
    _keep(home, change)


# --------------------------------------------------------------------- what the records say
def _events(directory):
    try:
        with (Path(directory) / "events.jsonl").open(encoding="utf-8") as stream:
            for line in stream:
                try:
                    event = json.loads(line)
                    yield datetime.fromisoformat(event["time"]), event["stage"], event
                except (ValueError, KeyError, TypeError):
                    continue  # A crash can cut a line short.
    except OSError:
        return


STOPS = ("needs_input", "route_question", "blocked", "interrupted")  # The run went no further without the person.
AFTER = ("accepted", "abandoned")  # Said about a run that had ended: its waiting before is nobody's work.


def _spent(directory):
    """(seconds RockFlow worked, times it stopped for the person), or None where there is no readable log."""
    first = last = stopped = None
    seconds, stops, unsure = 0.0, 0, 0.0
    for at, stage, event in _events(directory):
        if event.get("beside"):
            continue
        if stage in AFTER and first is not None:
            break
        if first is None:
            first = at
        elif stage == "resumed" and stopped is None:
            # It had ended without saying so (a crash, a restart). Continue reads the repository before it says that it
            # goes on, so the time without RockFlow lies somewhere since the last step of the work itself.
            unsure, stops = 0.0, stops + 1
        elif stopped is None:
            unsure += max(0.0, (at - last).total_seconds())
        if stage not in ("git", "git_result"):
            seconds, unsure = seconds + unsure, 0.0
        last, stopped = at, None
        if stage in STOPS:
            stopped, stops = at, stops + 1
    return None if first is None else (seconds + unsure, stops)


def _reported(directory):
    """(model calls in a log, the tokens each reported call took, None for one whose reply said nothing about it)."""
    calls, reported = 0, []
    for _, stage, event in _events(directory):
        if stage == "model_call":
            calls += 1
        elif stage == "model_transport":
            counts = usage_counts(event.get("usage"))[0]
            both = [counts.get(name) for name in ("input_tokens", "output_tokens")]  # A provider may leave out the total.
            reported.append(counts.get("total_tokens", None if None in both else sum(both)))
    return calls, reported


def _tokens(directory):
    """The tokens of every model call in a log, or None when one call did not report them: a lower total would mislead."""
    calls, reported = _reported(directory)
    return sum(reported) if len(reported) >= calls and None not in reported else None


def tokens_shown(spent):
    """The tokens of a task in words. A part that is known is called a part, and a connection that reports none is named as the reason."""
    if spent["tokens"] is not None:
        return f"{spent['tokens']:,}"
    calls, known = spent.get("token_calls") or (0, [])
    return (f"at least {sum(known):,} ({len(known)} of {max(calls, len(known))} calls reported)" if known else
            "not reported by the model connection" if calls else "not recorded")


def _sum(values):
    """The sum, or None when a part of it is not recorded."""
    values = list(values)
    return sum(values) if values and None not in values else None


def cost(turn):
    """What one task took, over every run made for it, from its records: seconds, stops, calls and tokens."""
    runs = [run for run in [*turn.get("earlier", ()), turn.get("run")] if run]
    folders = [turn["directory"]]
    if turn.get("run_directory"):
        folders += [Path(turn["run_directory"]).parent / run["id"] for run in runs]
    spent = [_spent(folder) for folder in folders]
    calls = [record.get("model_calls") for record in [turn["turn"], *runs]]
    told = [_reported(folder) for folder in folders]
    worked = spent[1:] or spent  # Reading the request is short, and the page's time leaves it out too.
    calls = _sum(count if type(count) is int else None for count in calls)
    return {"seconds": _sum(item and item[0] for item in worked), "stops": _sum(item and item[1] for item in spent), "calls": calls,
            "tokens": _sum(_tokens(folder) for folder in folders) if calls else None,
            "token_calls": [sum(count for count, _ in told), [value for _, found in told for value in found if value is not None]]}


def outcome(turn):
    """accepted, answered, nothing (it found nothing to change), open (still under way or waiting) or unfinished.

    What was accepted or answered stays so: the records are asked before the status, which speaks of what can be done
    now and calls every task of earlier project settings stopped."""
    run = turn.get("run") or {}
    state = run if run and turn["turn"].get("status") == "dispatched" else turn["turn"]
    key = turn["status"]["key"]
    if key == "accepted" or (run.get("acceptance") or {}).get("status") == "accepted":
        return "accepted"
    if state.get("status") == "analyzed" or key == "answered":
        return "answered"
    if state.get("status") == "no_change" or key == "no_change":
        return "nothing"
    return "unfinished" if key == "stopped" else "open"


def rows(turns, is_change):
    """The tasks of one conversation as the results count them. A change that came in through its accepted revision is
    "revised": not accepted as it was, and nothing waits for the person any more."""
    found = [dict(cost(turn), turn=turn["id"], title=turn["title"], change=is_change(turn), outcome=outcome(turn)) for turn in turns]
    runs = [turn.get("run") or {} for turn in turns]
    revises = {run["id"]: ((run.get("trigger") or {}).get("prior_change") or {}).get("id") for run in runs if run}
    carried = set()
    for one, run in zip(found, runs):
        earlier = revises.get(run.get("id")) if one["outcome"] == "accepted" else None
        while earlier and earlier not in carried:
            carried.add(earlier)
            earlier = revises.get(earlier)
    for one, run in zip(found, runs):
        if run.get("id") in carried and one["outcome"] != "accepted":
            one["outcome"] = "revised"
    return found


# --------------------------------------------------------------------- together
def net(task, mine):
    """Minutes this task saved by the person's own figures, before RockFlow's upkeep, or None when a figure is missing.

    What the usual way would have taken counts only for a finished task the person called right, and only when they also
    said what RockFlow itself took, if only 0. Any other task saved nothing, and what it took is still counted."""
    if not mine or "active" not in mine or task["outcome"] == "open":
        return None
    if task["outcome"] not in ("accepted", "answered"):
        return -mine["active"]
    if "result" not in mine:
        return None
    if mine["result"] != "right":
        return -mine["active"]
    return mine["usual"] - mine["active"] if "usual" in mine and "upkeep" in mine else None


def total(tasks, recorded, own=()):
    """The sums over some tasks. A sum of which no part is recorded is None. known: how many tasks each sum rests on.
    own: the tasks on RockFlow itself. They are in no sum, but the person's minutes on them are upkeep. unsaid: how many of
    them have no minutes, so the upkeep is more than it says."""
    changes = [task for task in tasks if task["change"]]
    asked = [task for task in tasks if not task["change"]]
    mine = [(task, recorded[task["turn"]]) for task in tasks if task["turn"] in recorded]
    nets = [(net(task, one), one) for task, one in mine]
    nets = [(minutes, one) for minutes, one in nets if minutes is not None]
    figures = ("seconds", "stops", "calls")

    def add(values):
        values = [value for value in values if value is not None]
        return sum(values) if values else None

    spent = [recorded.get(task["turn"], {}) for task in own]
    upkeep = add([one.get("upkeep") for _, one in mine] + [one.get(name) for one in spent for name in ("active", "upkeep")])
    done = [task for task in tasks if task["outcome"] in ("accepted", "answered")]
    judged = [recorded[task["turn"]]["result"] for task in done if recorded.get(task["turn"], {}).get("result")]
    # A wrong result that was noticed before it was accepted is still a wrong result.
    every = [one["result"] for _, one in mine if one.get("result")]
    return {"tried": len(changes), "accepted": sum(task["outcome"] == "accepted" for task in changes),
            "open": sum(task["outcome"] == "open" for task in changes),
            "asked": len(asked), "answered": sum(task["outcome"] == "answered" for task in asked),
            "done": len(done), "judged": len(judged), "right": judged.count("right"), "said": len(every),
            **{name: every.count(name) for name in ("wrong", "regression", "false_check")},
            **{name: add(task[name] for task in tasks) for name in figures},
            "known": {name: sum(task[name] is not None for task in tasks) for name in figures},
            "active": add(one.get("active") for _, one in mine), "timed": sum("active" in one for _, one in mine),
            "upkeep": upkeep, "own": len(spent), "unsaid": sum("active" not in one for one in spent),
            # Upkeep is RockFlow's, whatever became of the task it was recorded with: all of it comes off.
            "net": sum(minutes for minutes, _ in nets) - (upkeep or 0) if nets else None, "netted": len(nets), "tasks": len(tasks),
            "estimated": any(one.get("usual_from") == "estimate" and one.get("result") == "right" for _, one in nets),
            "prefer": {name: sum(one.get("prefer") == name for _, one in mine) for name in PREFER}}
