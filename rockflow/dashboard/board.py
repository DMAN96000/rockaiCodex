"""What the project board and a project's dashboard show, read from the engine's records. No Streamlit.

Every state here is one RockFlow recorded. A part of a task counts as done only from evidence about the revision it
has now: a check that did not run, was skipped or belongs to another revision is never shown as passed.
"""
from datetime import datetime, timezone
import json
import os
from pathlib import Path

from rockflow import outcomes
from rockflow.core import Stop
from rockflow.dashboard import view as V
from rockflow.workspace import has_candidate, task_status

PARTS = ("Plan", "Change", "Checks", "Review", "Ready")
# How one part of the progress bar stands, in words. The color is never the only sign.
PART_WORDS = {"done": "done", "now": "under way", "wait": "waits for you", "stop": "stopped here", "todo": "not yet"}
RECENT = 100  # Conversations of a project whose records the board reads and counts, newest first.
FINISHED = 6

# A project's state: (words, tone). Tones are the names of theme.py's status colors.
STATES = {"error": ("Cannot start", "stop"), "working": ("Working", "accent"), "waiting": ("Waiting its turn", "ink2"),
          "stopping": ("Stopping", "attn"), "needs": ("Needs you", "attn"), "ready": ("Ready to review", "ok"),
          "stopped": ("Stopped", "stop"), "idle": ("Nothing running", "ink2")}
# How a project's state is marked in every list: the color and the shape. The words always stand beside it.
MARKS = {"error": "stopped", "working": "working", "waiting": "idle", "stopping": "working", "needs": "needs", "ready": "done",
         "stopped": "stopped", "idle": "idle"}
CHECK_WORDS = {"pass": "Done", "warn": "Done, with a note", "fail": "Failed", "todo": "Not run yet", "none": "Not needed"}


# ------------------------------------------------------------------------- one task
def is_change(view):
    """Whether this task changes code. A question, a review and a request nobody has placed yet do not."""
    run = (view or {}).get("run") or {}
    return bool(run) and run.get("kind") != "analysis" and not run.get("analysis")


def _attempt(run):
    """The last attempt whose checks are about the candidate as it is now, or None."""
    attempt = V.last_with(run, "checks")
    if not attempt or not attempt["checks"] or attempt is not run["attempts"][-1] or run.get("test_review_tree"):
        return None
    if run.get("checkpoint") and attempt.get("tree") != run["checkpoint"]:
        return None
    if any(row.get("tree") and attempt.get("tree") and row["tree"] != attempt["tree"] for row in attempt["checks"]):
        return None
    return attempt


def _complete(run, attempt):
    """(how many of the change's checks have a result on this candidate, how many there are). The engine records a check as
    it ends, so there can be fewer results than checks, and one that repeats only what failed is not the check itself."""
    named = {check["name"] for check in run.get("selected_checks") or []}
    recorded = {row["name"] for row in attempt["checks"] if not row.get("narrowed")}
    return (len(named & recorded), len(named)) if named else (len(recorded), len(recorded))


def _on_original(view):
    """Whether the checks under way are the original code's: nothing of the change exists yet."""
    status = view["status"]
    return bool(status.get("live")) and status["detail"].startswith("Running the checks") and not has_candidate(view.get("run"))


def progress(view):
    """[(part, state)] of a change, or None where there is nothing to follow, such as a question."""
    if not is_change(view) or view["status"]["key"] == "no_change":
        return None
    run, status = view["run"], view["status"]
    attempts, attempt = run.get("attempts") or [], _attempt(run)
    review = (attempts[-1].get("review") or {}).get("verdict") if attempts else None
    finished_checks, wanted = _complete(run, attempt) if attempt else (0, 0)
    passed = bool(attempt) and finished_checks == wanted and all(V.check_outcome(row) == "Passed" for row in attempt["checks"])
    finished = run.get("status") == "ready"
    done = {"Plan": bool(run.get("plan")), "Change": has_candidate(run), "Checks": passed,
            "Review": bool(attempt) and review == "pass",
            "Ready": finished and (status["key"] == "accepted" or (status["key"] == "ready" and not status.get("blocked")))}
    if status.get("live"):
        now = {"investigating": "Plan", "implementing": "Change"}.get(status["key"], "Checks")
        if now == "Plan" and done["Plan"] and not status["detail"].startswith("Planning"):
            now = "Review" if passed else "Change"  # Reading files again in a later step is not planning.
        if now == "Checks" and status["detail"].startswith("Independent review"):
            now = "Review"
        elif now == "Checks" and status["detail"].startswith("Saving"):
            now = "Ready"
    elif status["key"] == "accepted":
        now = None
    else:
        now = next((part for part in PARTS if not done[part]), None)
    states, reached = [], False
    for part in PARTS:
        if part == now:
            reached = True
            states.append((part, "now" if status.get("live") else "wait" if status["key"] == "needs_answer" else "stop"))
        else:  # While it runs, what comes after the present step is about an earlier attempt.
            states.append((part, "done" if done[part] and not reached else "todo"))
    return states


def _passed_before(rows):
    """What the original code's checks showed. A skipped test did not pass, so it is counted apart."""
    ran = [row for row in rows if row.get("tests_run") is not None]
    if not ran:
        return f"{V.plural(len(rows), 'check')} passed before the change"
    skipped = sum(row.get("tests_skipped") or 0 for row in ran)
    return (f"{V.plural(sum(row['tests_run'] for row in ran) - skipped, 'test')} passed before the change"
            + (f", {skipped} skipped" if skipped else ""))


def check_rows(view):
    """The four checks of a change as [{name, state, text}], or [] for a task that has none.

    state: pass, warn (it ran and its result needs reading), fail, todo (no result) or none (not part of this change)."""
    if not is_change(view) or view["status"]["key"] == "no_change":
        return []
    run = view["run"]
    attempt = _attempt(run)
    over = not view["status"].get("live") and run.get("status") in ("ready", "abandoned", "no_change")
    missing = ("todo", "Did not run" if over else "Not run yet")

    original = list((run.get("baseline_checks") or {}).values())
    bad = [row for row in original if V.check_outcome(row) != "Passed"]
    if not original:
        first = ("todo", "Running now") if _on_original(view) else missing
    elif not bad:
        first = "pass", _passed_before(original)
    else:
        first = "warn", "Before the change: " + ", ".join(f"{row.get('name', 'check')} {V.check_outcome(row).lower()}" for row in bad)

    before, after = _before_and_after(run, (attempt or {}).get("proof"), missing)

    if not attempt:
        full = missing
    else:
        rows, text = attempt["checks"], V.checks_summary(run)
        # What the results allow to say is recorded once the change is ready. Until then only a run that accounted for
        # every test it found is called a full one.
        claim = (run.get("regression_coverage") or {}).get("claim") or (
            "focused" if any(row.get("coverage") for row in rows) else
            "full" if any(row.get("inventory_complete") for row in rows) else
            "partial" if any(row.get("tests_run") for row in rows) else "exit_status")
        finished_checks, wanted = _complete(run, attempt)
        outcomes = {V.check_outcome(row) for row in rows}
        if outcomes == {"Skipped"}:
            full = "warn", text
        elif outcomes - {"Passed", "Skipped"}:
            full = "fail", text
        elif finished_checks < wanted:
            full = "todo", f"{finished_checks} of {wanted} checks finished"
        elif "Skipped" in outcomes:
            full = "warn", text
        elif claim in ("partial", "focused", "exit_status", "none"):
            full = "warn", {"exit_status": "The check ended well but reported no tests",
                            "none": "No check showed passing tests"}.get(claim, "Only part of the tests ran: " + text)
        else:
            full = "pass", text
    named = zip(("Original code's tests", "New test fails before the change", "New test passes after the change", "Full test run"),
                (first, before, after, full))
    return [{"name": name, "state": state, "text": text} for name, (state, text) in named]


def _before_and_after(run, proof, missing):
    """The new tests on the original code and with the change, each from its own recorded run."""
    if not proof:
        return missing, missing
    pairs = proof.get("comparisons") or []
    cases = [case for pair in pairs for case in pair.get("cases", {}).values()]
    summary = run.get("proof_of_fix") or proof
    unneeded = summary.get("status") == "not_applicable"
    if not cases:
        if unneeded:
            return ("none", "Not needed for this change"), ("none", "Not needed for this change")
        if proof.get("status") or proof.get("reason_code"):
            return ("todo", "No comparison was made"), ("todo", "No comparison was made")
        return missing, missing
    failed = sum(case["baseline"] == "FAIL" for case in cases)
    worked = sum(case["baseline"] == "ok" for case in cases)
    passing = sum(case["candidate"] == "ok" for case in cases)
    if failed:
        before = "pass", f"{V.plural(failed, 'test')} failed on the original, as {'it' if failed == 1 else 'they'} should"
    elif unneeded:
        before = "none", "Nothing was expected to fail before"
    elif worked == len(cases):
        before = "warn", "The new tests pass on the original too"
    elif any(case["baseline"] == "ERROR" for case in cases):
        before = "warn", "The new tests crashed on the original instead of failing"
    else:
        before = "warn", "No usable result on the original"
    if passing == len(cases):
        after = "pass", f"{V.plural(passing, 'test')} passed"
    elif any(case["candidate"] in ("FAIL", "ERROR") for case in cases):
        broken = sum(case["candidate"] in ("FAIL", "ERROR") for case in cases)
        after = "fail", f"{V.plural(broken, 'test')} of {len(cases)} did not pass"
    else:
        after = "warn", f"{passing} of {len(cases)} reported a pass"
    return before, after


def checks_done(rows):
    """"3 of 4 done": how many of the checks this change needs have a result."""
    needed = [row for row in rows if row["state"] != "none"]
    done = sum(row["state"] != "todo" for row in needed)
    return f"{done} of {len(needed)} done" if needed else "None needed"


def elapsed(start, end=None):
    """The time from one recorded moment to another, or to now, as a person says it. "" when it is not known."""
    try:
        until = datetime.fromisoformat(end) if end else datetime.now(timezone.utc)
        seconds = max(0, int((until - datetime.fromisoformat(start)).total_seconds()))
    except (TypeError, ValueError):
        return ""
    hours, minutes = seconds // 3600, seconds % 3600 // 60
    return f"{hours}h {minutes}m" if hours else f"{minutes}m {seconds % 60}s" if minutes else f"{seconds}s"


def explanation(view, target="", limit=240):
    """One plain line on what is happening in a task, or what it waits for. limit: about how many characters it may take."""
    if not view:
        return "Nothing has been asked here yet."
    run, status = view.get("run") or {}, view["status"]
    key = status["key"]
    branch = target or "the target branch"
    if status.get("live"):
        said = status["detail"] + "."
        return said.replace("Running the checks", "Running the original code's tests", 1) if _on_original(view) else said
    if status.get("approval"):
        return "The change is written. " + status["detail"] + "."
    if key == "needs_answer":
        return "RockFlow asks: " + V.clip(status.get("question") or status["detail"], limit)
    if key == "ready":
        return V.clip(status["detail"], limit).rstrip(".") + "." if status.get("blocked") else (
            f"Checked and reviewed. {branch[0].upper() + branch[1:]} is unchanged until you accept.")
    if status.get("undone"):
        return status["detail"] + "."
    if key == "accepted":
        accepted = (run.get("acceptance") or {}).get("branch", branch).replace("refs/heads/", "", 1)
        return V.clip(status["detail"], limit) if status["detail"] and limit > 240 else f"Accepted into {accepted}."
    if key == "answered":
        return "Answered. It changed nothing."
    if key == "no_change":
        return V.clip(status["detail"] or "Nothing to change.", limit)
    if key == "review_blocked":
        return "The independent review did not pass this change. Nothing has touched " + branch + "."
    return V.clip(status["detail"], limit)


def at_work(task, limit=240):
    """The step of a running task. Until its first record is written, the chat's last turn is still the one before, or none."""
    if not task:
        return "Reading your request."
    return explanation(task, limit=limit) if task["status"].get("live") else "Working on your message."


# The parts of a project's settings that must be there, as the person knows them.
NEEDED = {"repo": "where its code is", "storage": "where RockFlow keeps its work", "base": "which branch to start from",
          "write": "which files may be changed", "checks": "which checks to run"}


def plain_problem(project):
    """(what is wrong, what to do) for a project whose settings cannot be used. The exact message stays in its Details."""
    correct = "Correct its settings file. Open the project: Details has the file and the exact problem."
    try:
        value = json.loads(Path(project["config"]).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return ("Its settings file is not there any more.",
                "Put the file back, or unregister the project in Settings. Open the project: Details says where it was.")
    except OSError:
        return "Its settings file cannot be opened.", "Allow RockFlow to read it. Open the project: Details has its path."
    except ValueError as exc:
        at = f" The mistake is near line {exc.lineno}." if isinstance(exc, json.JSONDecodeError) else ""
        return "Its settings file has a typing mistake, so it cannot be read." + at, correct
    if not isinstance(value, dict):
        return "Its settings file does not describe a project.", correct
    missing = [words for name, words in NEEDED.items() if name not in value]
    if len(missing) == len(NEEDED):
        return ("Its settings file does not say anything about the project.",
                "Unregister the project in Settings and add it again. Open it to see the file under Details.")
    if missing:
        return ("Its settings do not say " + (", ".join(missing[:-1]) + " or " if missing[1:] else "") + missing[-1] + ".",
                "Add that to its settings file. Open the project: Details has its path.")
    return "Something in its settings is not valid, so nothing can start.", correct


def next_step(view):
    """What the person does next about a task that is not running, or "" when it asks for nothing."""
    status = view["status"]
    if status.get("live") or status.get("abandoned"):
        return ""
    if status.get("approval"):
        return "Look at the change and approve its checks."
    if status["key"] == "needs_answer":
        return "Answer the question."
    if status["key"] == "ready":
        return "See why it cannot be accepted." if status.get("blocked") else "Review it, then accept it or leave it."
    if status["key"] == "review_blocked":
        return "Continue, revise the request, or abandon it."
    if status["key"] == "stopped":
        if status.get("revalidate"):
            return "Check the kept change again under the present settings."
        return "Continue it, or send a new request." if status.get("continuable") else "Send it again in a new chat."
    return ""


def excerpt(diff, lines=14):
    """The first changed lines of a diff for a glance, and how many lines the whole diff has more."""
    rows = [row for row in (diff or "").splitlines()
            if not row.startswith(("index ", "diff --git ", "--- ", "similarity ", "new file mode ", "deleted file mode "))]
    first = next((number for number, row in enumerate(rows) if row.startswith(("+", "-")) and not row.startswith("+++ ")), 0)
    start = max(0, first - 4)
    return "\n".join(rows[start:start + lines]), max(0, len(rows) - start - lines)


# ------------------------------------------------------------------------- projects
def _stamp(path):
    try:
        found = os.stat(path)
        return found.st_mtime_ns, found.st_size
    except OSError:
        return None


def recent(projects, conversations, jobs):
    """The projects with the latest activity first: one that works now, then by its latest message, run or acceptance. Those without
    any stay last, in the order they are registered in. An empty chat is no activity, and neither is one in the trash."""
    latest = {}
    for entry in conversations:
        if entry.get("turns") or entry.get("runs"):
            latest[entry["project"]] = max(latest.get(entry["project"], ""), str(entry.get("updated", "")))
    working = {job["project"] for job in jobs}
    return sorted(projects, key=lambda item: (item["id"] in working, latest.get(item["id"], "")), reverse=True)


class Reader:
    """Reads what the board needs, and reads a conversation again only when one of its records changed.

    One is kept for each browser session. Whether a change can be accepted is asked anew each time, because the target
    branch can move without any record changing."""

    def __init__(self):
        self._kept = {}

    def _conversation(self, ws, project, entry, error):
        """A conversation's latest task, the finished change it may have before a later question, and every accepted task.
        error: why its last message stopped, when the runner still knows it."""
        folder, runs = ws.home / entry["session"], Path(project["storage"]) / "runs"
        stamp = (entry["updated"], entry["title"], error, _stamp(project["config"]), _stamp(folder / "current.json"),
                 *(_stamp(folder / key / "run.json") for key in entry.get("turns", [])[-2:]),
                 *(_stamp(runs / key / "run.json") for key in entry.get("runs", [])))
        kept = self._kept.get(entry["id"])
        if not kept or kept[0] != stamp:
            turns = ws.turns(entry["id"])
            for turn in turns:
                turn["worker_error"] = error if turn is turns[-1] else None
                turn["status"] = task_status(turn)
            change = next((turn for turn in reversed(turns) if is_change(turn)), None)
            earlier = change if change and change is not turns[-1] and change["status"]["key"] == "ready" else None
            if turns:
                progress(turns[-1]), check_rows(turns[-1])  # Records a card could not be drawn from are refused here.
            kept = self._kept[entry["id"]] = (stamp, turns[-1] if turns else None, earlier, *self._results(project, entry["id"], turns))
        return kept[1:]

    @staticmethod
    def _results(project, conversation, turns):
        """(every accepted task, every task as the results count it) of a conversation."""
        finished = [{"title": turn["title"], "time": turn["run"]["acceptance"]["time"], "conversation": conversation,
                     "project": project["id"], "name": project["name"], "turn": turn["id"],
                     "commit": turn["run"]["acceptance"].get("commit", "")}
                    for turn in turns if ((turn["run"] or {}).get("acceptance") or {}).get("status") == "accepted"
                    and not turn["run"].get("undo")]
        return finished, outcomes.rows(turns, is_change)

    def project(self, ws, project, jobs, errors=None):
        """One project as the board shows it: its state, the task that matters most now, what waits for the person, and
        what was accepted. Damaged records are said on its own card and leave every other project alone."""
        try:
            return self._project(ws, project, jobs, errors or {})
        except Exception as exc:
            return dict(self._card(project), state="error", line="Its records cannot be read, so its tasks are not shown.",
                        next="Open it and look in Details.", raw=f"{type(exc).__name__}: {exc}")

    @staticmethod
    def _card(project):
        return {"id": project["id"], "name": project["name"], "state": "idle", "conversation": None, "task": None,
                "job": None, "finished": [], "tasks": [], "older": 0, "unread": 0, "waiting": [], "more": 0, "next": "", "line": "Nothing has been asked here yet.", "error": project["error"]}

    def _project(self, ws, project, jobs, errors):
        card = self._card(project)
        if project["error"]:
            line, step = plain_problem(project)
            return dict(card, state="error", line=line, next=step)
        listed = ws.conversations(project["id"])
        entries = [entry for entry in listed if not entry.get("trashed")]
        card["older"], entries = max(0, len(entries) - RECENT), entries[:RECENT]
        job = next((job for job in jobs if job["project"] == project["id"]), None)
        found, damaged = [], None
        for entry in entries:
            if job and job["conversation"] == entry["id"]:
                continue  # Its records are being written: they are read below, with the running task.
            error = errors.get(entry["id"])
            try:
                latest, earlier, finished, tasks = self._conversation(ws, project, entry, error)
            except Exception:
                card["unread"] += 1
                if entry is entries[0]:
                    damaged = entry["id"]
                continue
            card["finished"] += finished
            card["tasks"] += tasks
            found.append((entry["id"], latest, earlier, error))
        for entry in [entry for entry in listed if entry.get("trashed")][:RECENT]:
            # A chat in the trash asks for nothing and is not the project's newest work. What was done in it was still done.
            if not job or job["conversation"] != entry["id"]:
                try:
                    _, _, finished, tasks = self._conversation(ws, project, entry, None)
                except Exception:
                    continue
                card["finished"] += finished
                card["tasks"] += tasks
        merged = set()
        waiting = [item for position, item in enumerate(found) for item in self._waiting(ws, project, item, position == 0, merged)]
        card["waiting"] = [{"state": state, "conversation": conversation, "turn": task["id"], "title": task["title"],
                            "earlier": earlier, "change": is_change(task)} for state, conversation, task, earlier in waiting]
        card["more"] = len(waiting)
        # What the repository says now: a change can have been merged there without RockFlow.
        card["tasks"] = [dict(row, outcome="accepted") if row["turn"] in merged else row for row in card["tasks"]]
        if job:
            view = ws.view(job["conversation"])
            task = view["turns"][-1] if view["turns"] and view["live"] else None
            finished, tasks = self._results(project, job["conversation"], view["turns"])
            card["finished"] += finished
            card["tasks"] += tasks
            card.update(state="waiting" if job["waiting"] else "stopping" if job.get("stopping") else "working",
                        job=job, conversation=job["conversation"], task=task,
                        line="It starts when another project finishes, while RockFlow stays open." if job["waiting"] else
                        "Stopping. The step under way ends first." if job.get("stopping") else
                        at_work(task))
            return card
        # A message that stopped before anything was recorded has only the runner's word for it.
        failed = next(((conversation, error) for conversation, latest, _, error in found if error and (
            not latest or latest["status"]["key"] in ("answered", "ready", "accepted", "no_change"))), None)
        newest = next(((conversation, task) for conversation, task, _, _ in found if task), None)
        if waiting:
            state, conversation, task, _ = waiting[0]
            card["more"] -= 1
        elif failed:
            return dict(card, state="stopped", conversation=failed[0], line=V.clip(failed[1], 240),
                        next="Open it and send the message again.")
        elif damaged:
            return dict(card, state="stopped", conversation=damaged, line="The records of its newest chat cannot be read.",
                        next="Start a new chat. The old one is left as it is.")
        elif newest:
            conversation, task = newest
            state = project_state(task) if newest[0] == found[0][0] else "idle"
        else:
            return card
        return dict(card, state=state, conversation=conversation, task=task, line=explanation(task, project["base"] or ""),
                    next=next_step(task))

    def _waiting(self, ws, project, item, newest, merged):
        """[(state, conversation, task, whether later messages follow it)] of what a conversation wants from the person.
        A finished change of an older chat that can no longer be accepted asks for nothing. merged gets the tasks whose
        change the target branch already has."""
        conversation, latest, earlier, _ = item
        rows = []
        for task in (latest, earlier):
            if not task:
                continue
            run = task.get("run") or {}
            if task["status"]["key"] == "ready" or (newest and task["status"]["key"] == "accepted" and run.get("commit")):
                task = dict(task, status=task_status(task, eligibility=ws.acceptance(project["id"], run["id"])))
                if task["status"]["key"] == "accepted":
                    merged.add(task["id"])
            state = project_state(task)
            if state == "ready" or (state == "needs" and (task["status"]["key"] != "ready" or (newest and task["turn"] is latest["turn"]))):
                rows.append((state, conversation, task, task["id"] != latest["id"]))
        return rows


def project_state(task):
    """The state a task that is not running gives its project."""
    status = task["status"]
    if status["key"] == "ready":
        return "needs" if status.get("blocked") else "ready"
    if status["key"] in ("needs_answer", "review_blocked"):
        return "needs"
    if status["key"] == "stopped" and not status.get("abandoned"):
        return "stopped"
    return "idle"


def mark(card):
    """(mark, words) of a project: needs, stopped, working, done or idle. What waits for the person's answer comes before work that goes on."""
    state = card["state"]
    if state in ("working", "waiting", "stopping", "ready") and any(row["state"] == "needs" for row in card["waiting"]):
        return "needs", "Needs you, working" if state == "working" else "Needs you"
    status = (card["task"] or {}).get("status") or {}
    if state == "idle" and status.get("key") in ("answered", "accepted", "no_change") and not status.get("undone"):
        return "done", "Done"
    return MARKS[state], STATES[state][0]


def headline(cards):
    """"1 change needs you, 2 are running": how many tasks wait for the person, run, wait and stopped."""
    if not cards:
        return "No projects yet"
    states = [card["state"] for card in cards]
    needing = [card for card in cards if card["state"] in ("needs", "ready")]
    running = sum(state in ("working", "stopping") for state in states)
    parts = []
    count = sum(bool(card in needing) + card["more"] for card in cards)
    if count:
        changes = [item["change"] for card in cards for item in card["waiting"]]
        parts.append(f"{V.plural(count, 'change' if all(changes) else 'task')} {'needs' if count == 1 else 'need'} you")
    for count, words, alone in ((running, "running", "task"), (states.count("waiting"), "waiting", "task"),
                                (states.count("stopped"), "stopped", "task"),
                                (states.count("error"), "cannot start", "project")):
        if count:
            subject = str(count) if parts and alone == "task" else V.plural(count, alone)
            verb = {"running": "is running" if count == 1 else "are running", "stopped": "stopped",
                    "waiting": "is waiting" if count == 1 else "are waiting"}.get(words, words)
            parts.append(f"{subject} {verb}")
    return ", ".join(parts) or "Nothing needs you, and nothing is running"


def finished(cards, limit=FINISHED):
    """The most recently accepted tasks of every project, newest first."""
    return sorted((row for card in cards for row in card["finished"]), key=lambda row: row["time"], reverse=True)[:limit]


# ------------------------------------------------------------------------- results
UNKNOWN = "not recorded"


def spent(seconds):
    if seconds is None:
        return UNKNOWN
    seconds = int(seconds)
    return (f"{seconds // 3600}h {seconds % 3600 // 60}m" if seconds >= 3600 else
            f"{seconds // 60}m {seconds % 60}s" if seconds >= 60 else f"{seconds}s")


def minutes(count):
    return UNKNOWN if count is None else f"{count} min" if count < 60 else f"{count // 60}h {count % 60}m"


def number(count):
    return UNKNOWN if count is None else f"{count:,}"


def own_source(project):
    """Whether a project is RockFlow's own source. Work on it is upkeep, not something done with RockFlow."""
    return bool(project["repo"]) and all((Path(project["repo"]) / "rockflow" / name).is_file() for name in ("engine.py", "release.py"))


def net_words(sums):
    """The net time by the person's own figures, and on how many tasks it rests. Never a claim without them."""
    if sums["net"] is None:
        return UNKNOWN, "Needs your minutes, any on RockFlow itself, whether it was right, and your usual way's time."
    words = f"{minutes(abs(sums['net']))} {'saved' if sums['net'] >= 0 else 'lost'}"
    return words, (f"By your own figures for {sums['netted']} of {V.plural(sums['tasks'], 'task')}, "
                   + ("no RockFlow upkeep recorded." if sums["upkeep"] is None else f"{minutes(sums['upkeep'])} on RockFlow itself taken off.")
                   + (f" {V.plural(sums['unsaid'], 'task')} on RockFlow itself {'has' if sums['unsaid'] == 1 else 'have'} no minutes, so the "
                      "real figure is lower." if sums["unsaid"] else "")
                   + (" The time of your usual way is partly an estimate." if sums["estimated"] else ""))


def right_words(sums):
    """What the person said about finished tasks. Checks that passed do not count as their word."""
    if not sums["done"]:
        return "Nothing finished yet"
    if not sums["judged"]:
        return UNKNOWN
    return f"{sums['right']} of {sums['judged']}" + (f", {sums['done'] - sums['judged']} not said" if sums["done"] > sums["judged"] else "")


def problems_words(sums):
    found = [(sums["wrong"], "wrong"), (sums["regression"], "broke something else"), (sums["false_check"], "verified but wrong")]
    said = ", ".join(f"{count} {words}" for count, words in found if count)
    return said or ("none reported" if sums["said"] else UNKNOWN)


def partly(words, known, tasks):
    """A sum with, when some tasks have no such figure, on how many it rests."""
    return words if known in (0, tasks) else f"{words}, from {known} of {tasks} tasks"


def accepted_words(sums):
    return f"{sums['accepted']} of {sums['tried']}" if sums["tried"] else "None tried"
