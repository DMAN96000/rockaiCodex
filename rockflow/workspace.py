"""A small Python API for the dashboard: projects, conversations, tasks, evidence and acceptance.

The engine's session and run records stay authoritative. A dashboard-owned home keeps only
what the engine has no place for: the registered project configs, the user's model list, and
an index of conversations (title, project, session directory, last known status). Every task,
answer, check, review and acceptance shown to the user is read from the engine's own records.

Layout of the home directory (default ~/.rockflow/dashboard, or ROCKFLOW_DASHBOARD_HOME):

    projects.json        {"projects": [{"id", "config", "name"?}]}        config relative to home or absolute
    models.json          {"models": [{"name", "api_type", "deployment", "max_output_tokens"?, "timeout"?}],
                          "automatic": {"questions": name, "changes": name}?, "default": "Automatic" | name?, "reviewer": name?}
    capacity.json        what tasks running at once share; see rockflow.capacity. Optional.
    conversations.json   index written by this module
    sessions/<id>/       one engine conversation session per dashboard conversation

Settings (rockflow.configure) adds appearance.json, unregistered.json, model-tests.json, projects/ for
configs it registers and backups/ for the previous version of every file it replaces.

This module never imports Streamlit.
"""
from contextlib import contextmanager, nullcontext
from datetime import datetime, timezone
import itertools
import json
import os
from pathlib import Path
import re
import threading
import time

from . import attachments as screenshots, behaviors, capacity, page_changes, release, ui_observations, undo
from .capacity import SHARED
from .conversation import (TIMED_OUT, Conversation, accepts_screenshot, check_screenshot, screenshot_limit, project as open_project,
                           separate, smaller_step, started)
from .engine import has_candidate  # noqa: F401  (the dashboard asks it of a run)
from .core import Settings, Stop, load, lock, now, object_keys, run_id, save, stoppable, text
from .git import GitRepo
from .behavior_examples import STALE
from .case_data import evidence_setup, regression_preflight
from .memory import FIELDS, notes_path, read_notes
from .model import load_model, model_entry
from .troubleshooting import recorded_runner_failure
from .verification import recorded_assets_blocker

AUTOMATIC = "Automatic"
HOME_VARIABLE = "ROCKFLOW_DASHBOARD_HOME"
NEW_TITLE = "New conversation"
PREVIEW_LIMIT = 300000
PATCH_LIMIT = 1000000  # Characters of an exact patch shown and offered for download.
# The exported patch's format, fixed against diff.noprefix, diff.mnemonicPrefix and diff.context settings.
PATCH_FORMAT = ("--src-prefix=a/", "--dst-prefix=b/", "--unified=3")
_RUN_ID = re.compile(r"[0-9]{8}-[0-9]{6}-[0-9a-f]{10}")
_OBJECT_ID = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")
_PROJECT_ID = re.compile(r"[a-z0-9][a-z0-9._-]{0,63}")

STATUS_LABELS = {
    "investigating": "Investigating", "needs_answer": "Needs your answer", "implementing": "Implementing",
    "checking": "Checking", "review_blocked": "Review blocked", "ready": "Candidate ready", "accepted": "Accepted",
    "stopped": "Stopped", "answered": "Answered", "no_change": "Nothing to change",
}


def parse_models(data):
    """A validated model list: {"models", "automatic", "default"}. Raises Stop for the first problem."""
    object_keys(data, ("models",), ("automatic", "default", "reviewer"))
    if not isinstance(data["models"], list) or len(data["models"]) > 50:
        raise Stop("models must be a list of at most 50 entries")
    entries = [model_entry(item) for item in data["models"]]
    names = [entry["name"].casefold() for entry in entries]
    if len(set(names)) != len(names) or AUTOMATIC.casefold() in names:
        raise Stop(f"Model names must be unique and cannot be {AUTOMATIC}")
    by_name = {entry["name"]: entry for entry in entries}
    automatic = data.get("automatic")
    if automatic is not None:
        object_keys(automatic, ("questions", "changes"))
        missing = [value for value in automatic.values() if value not in by_name]
        if missing:
            raise Stop("automatic names models that are not in the list: " + ", ".join(map(str, missing)))
    default = data.get("default", AUTOMATIC)
    if default != AUTOMATIC and default not in by_name:
        raise Stop(f"default must be {AUTOMATIC} or a model in the list")
    reviewer = data.get("reviewer")
    if reviewer is not None and reviewer not in by_name:
        raise Stop("reviewer must be a model in the list")
    return {"models": entries, "automatic": automatic, "default": default, **({"reviewer": reviewer} if reviewer else {})}


def default_home():
    return Path(os.environ.get(HOME_VARIABLE) or Path.home() / ".rockflow" / "dashboard").expanduser()


_READ_ONLY_LEAD = re.compile(r"(?:analysis[ -]only|read[ -]only assessment)\s*[.:!]\s+(?=\S)", re.I)


def short_title(message, limit=70):
    """The first sentence of the first message: the engine records no title, so this is derived.

    A leading "Analysis only." says how to answer, not what was asked, so the title is what follows it.
    """
    flat = " ".join(str(message).split())
    flat = _READ_ONLY_LEAD.sub("", flat, count=1) if _READ_ONLY_LEAD.match(flat) else flat
    first = re.split(r"(?<=[.?!])\s", flat, maxsplit=1)[0] or flat
    first = first[:-1] if first.endswith(".") else first
    return first if len(first) <= limit else first[:limit - 1].rstrip() + "…"


def chat_state(entry):
    """Which state of a chat its entry shows. Every task that ends in the chat gives it another one."""
    return [(entry.get("turns") or [""])[-1], entry.get("changes", 0)]


def task_title(message, run=None):
    """A follow-up such as "Implement recommendation 2" is titled by the option it selected."""
    number = re.match(r"\s*(?:implement|do)\s+(?:the\s+)?(?:recommendation|option)\s*#?\s*(\d+)\b", message or "", re.I)
    chosen = ((run or {}).get("trigger") or {}).get("prior_analysis", {}).get("selected_recommendation")
    if number and chosen:
        return short_title(f"Option {number.group(1)}: {chosen}")
    return short_title(message)


def _tail_events(directory, limit=65536):
    """Recent events of a run or turn, newest last. A partially written last line is ignored."""
    path = Path(directory) / "events.jsonl"
    try:
        with path.open("rb") as stream:
            size = stream.seek(0, os.SEEK_END)
            stream.seek(max(0, size - limit))
            raw = stream.read().decode("utf-8", "replace")
    except OSError:
        return []
    events = []
    for line in raw.splitlines()[1 if size > limit else 0:]:
        try:
            event = json.loads(line)
            if isinstance(event, dict):
                events.append(event)
        except ValueError:
            continue
    return events


def _model_wait(events):
    """A retry records temporary_failure, optional transport metadata, then a fresh model_call."""
    # A call that first waited for another task's request began when it went on.
    began = events[-1].get("time") if events and events[-1].get("stage") == "waited" else None
    recent = (event for event in reversed(events) if event.get("stage") not in ("context_compacted", "waiting", "waited"))
    latest = next(recent, {})
    call = latest.get("stage") == "model_call"
    failure = next(recent, {}) if call else latest
    transport = {}
    if failure.get("stage") == "model_transport":
        transport = failure
        failure = next(recent, {})
    role = failure.get("role")
    retry = (failure.get("stage") == "temporary_failure" and failure.get("operation") == "model"
             and failure.get("will_retry") is True and latest.get("role", role) == role
             and transport.get("role", role) == role
             and (transport.get("category") in ("timeout", "provider_unavailable")
                  or failure.get("cause") in ("provider_unavailable", "rate_limit") or TIMED_OUT.search(str(failure.get("error", "")))))
    if not (call or retry):
        return None
    unavailable = "provider_unavailable" in (transport.get("category"), failure.get("cause"))
    detail = ("Retrying after a rate limit" if retry and failure.get("cause") == "rate_limit" else
              "Retrying after a temporary provider failure" if retry and unavailable else
              "Retrying after a timeout" if retry else "Waiting on the model")
    if call:
        try:
            elapsed = datetime.now(timezone.utc) - datetime.fromisoformat(began or latest["time"])
        except (KeyError, TypeError, ValueError):
            pass  # Older or incomplete timestamps still identify the phase.
        else:
            detail += f" · {max(0, int(elapsed.total_seconds()))}s elapsed"
    return detail


def _duration(seconds):
    return f"{seconds // 60}m {seconds % 60}s" if seconds >= 60 else f"{seconds}s"


def _check_progress(event):
    """How far a running check is. The time left is shown only when the same tests were measured on the original."""
    parts = ["Running the checks"]
    if "done" in event:
        total = event.get("total")
        parts.append(f"{event['done']:,} of {total:,} tests" if total else
                     f"{event['done']:,} test{'' if event['done'] == 1 else 's'}")
    parts.append(_duration(event["elapsed_seconds"]) + " elapsed")
    if event.get("remaining_seconds"):
        parts.append(f"about {_duration(event['remaining_seconds'])} left")
    return " · ".join(parts)


WAITING = {"checks": "Waiting for another project's checks to finish",
           "model_requests": "Waiting for another project's model requests",
           "requests_per_minute": "Waiting for the model requests allowed each minute",
           "tokens_per_minute": "Waiting for the tokens allowed each minute",
           "model_per_minute": "Waiting for what this model is allowed each minute",
           "provider_wait": "Waiting as long as the model provider asked"}


def live_stage(run, run_directory, turn_directory=None):
    """Which plain-English stage a running task is in, from its newest recorded events."""
    directory = run_directory or turn_directory
    events = _tail_events(directory) if directory else []
    # A check of the original can run beside the implementer. From there on, what the run itself does comes first.
    overlap = next((event["stage"] for event in reversed(events) if event["stage"] in (
        "original_beside", "original_wait", "original_measured")), None)
    called = next((event.get("role") for event in reversed(events) if event["stage"] == "model_call"), None)
    if overlap is None and called == "implement" and any(event.get("beside") for event in events):
        overlap = "original_beside"  # Further back than what was read.
    if overlap in (None, "original_wait") and events and events[-1].get("beside") and events[-1]["stage"] == "waiting":
        return "checking", WAITING.get(events[-1].get("waiting_for"), "Waiting for another task")
    beside = next((event for event in reversed(events) if event.get("beside") and event["stage"] == "check_progress"), None)
    events = [event for event in events if not event.get("beside") or overlap is None]
    wait = _model_wait(events)
    attempt = len((run or {}).get("attempts", []))
    for event in reversed(events):
        stage = event.get("stage")
        if stage == "waiting" and event is events[-1]:
            key = "checking" if event.get("waiting_for") == "checks" else {"implement": "implementing", "review": "checking"}.get(
                event.get("role"), "investigating")
            return key, WAITING.get(event.get("waiting_for"), "Waiting for another task")
        if stage == "inspection" or ((run or {}).get("kind") == "analysis" and stage in ("git", "git_result")):
            return "investigating", "Reading locally"
        if stage == "model_call":
            role = event.get("role")
            if role == "implement":
                key, detail = "implementing", f"Writing the change, attempt {attempt + 1}"
            elif role == "review":
                key, detail = "checking", "Independent review"
            elif role == "plan":
                key, detail = "investigating", "Planning the change"
            else:
                return "investigating", wait or "Processing the model reply"
            return key, f"{detail} · {wait}" if wait else detail
        if stage == "check_progress":
            return "checking", _check_progress(event)
        if stage == "original_wait":
            return "checking", "Waiting for the original's tests" + (
                " · " + _check_progress(beside).partition(" · ")[2] if beside else "")
        if stage == "original_beside":
            return "implementing", f"Writing the change, attempt {attempt + 1}"
        if stage in ("tests_collected", "baseline_reused", "check_start", "check_result", "verification_progress", "candidate", "verification_failed"):
            return "checking", "Running the checks"
        if stage in ("edit_start", "partial_edits", "edits_rejected", "planned", "correction_required", "plan_revised",
                     "plan_extended"):
            return "implementing", f"Writing the change, attempt {max(attempt, 1)}"
        if stage in ("finalizing", "reviewed"):
            return "checking", "Saving the reviewed candidate"
        if stage == "started":
            return "investigating", "Reading locally"
    if wait:
        return "investigating", wait  # The preceding call can fall outside the bounded event tail.
    if turn_directory and not run_directory:
        return "investigating", "Reading your request"
    return "investigating", "Working"


def acceptance_detail(event, eligibility):
    branch = event["branch"].removeprefix("refs/heads/")
    contains = (eligibility or {}).get("contains_candidate")
    if contains is None:
        return f"Acceptance recorded for {branch}. Current branch contents could not be verified."
    presence = "currently contains" if contains else "no longer contains"
    return f"{branch} {presence} {event['commit'][:12]}"


def task_status(view, *, live=False, eligibility=None):
    """One plain-English status for a task, derived only from its records.

    view is a turn view from Workspace.turns(). live means this dashboard is running the task now.
    eligibility, when given, is Engine.acceptance_status() for a ready candidate.
    """
    turn, run = view["turn"], view.get("run")
    state = run if (run and turn.get("status") == "dispatched") else None
    status = (state or turn).get("status")

    def result(key, detail="", **extra):
        if key == "stopped" and extra.get("continuable") and (state or {}).get("kind") == "analysis":
            detail += " Continue starts a fresh analysis and may repeat earlier inspections."
        found = dict(key=key, label=STATUS_LABELS[key], detail=detail, live=False, continuable=False)
        found.update(extra)
        return found

    if (state or {}).get("undo"):
        folder = state["undo"].get("folder")
        return result("accepted", "You undid this change. " + (
            f"It was interrupted: the branch went back, but the project's folder was not finished. {folder}. Do not commit there before that "
            "is put right" if folder else "The project went back to what it was before it"), label="Undone", undone=True)
    if view.get("settings_changed"):
        changes = view.get("settings_changes") or []
        why = (" Since then " + (changes[0] if len(changes) == 1 else ", ".join(changes[:-1]) + " and " + changes[-1])
               + " changed, so RockFlow cannot continue this work safely.") if changes and changes != [
            "the project settings"] else ""
        recovery = view.get("recovery") or {}
        if (recovery.get("source") or {}).get("recoverable"):
            possible = recovery["revalidation"]["possible"]
            return result("stopped", "Started under earlier settings for this project." + why + " Its implementation is "
                          "preserved, but its checks, review and approvals no longer apply. " + (
                              "Revalidate it using the current settings, or start a new conversation." if possible else
                              recovery["revalidation"]["reason"]), revalidate=possible)
        return result("stopped", "Started under earlier settings for this project." + why + " You can read it; "
                                 "start a new conversation to continue.")
    if live and status in ("routing", "dispatched", "running", "finalizing", None):
        key, detail = live_stage(state, view.get("run_directory") if state else None, view.get("directory"))
        return result(key, detail, live=True)
    if screenshots.attached(turn) and status not in ("analyzed", "handoff_stopped"):
        # Its image was never kept, so there is nothing to answer or continue: say what stopped it and what to do.
        asked = (state or turn).get("question") if status in ("route_question", "needs_input") else ""
        said = ("RockFlow asked: " + asked if asked else (recorded_runner_failure(state) if state else "")
                or (state or turn).get("error") or view.get("worker_error") or "The request stopped")
        return result("stopped", said + ("" if said.endswith((".", "?", "!")) else ".") + " " + screenshots.NOT_KEPT,
                      screenshot_gone=True)
    if state and status == "needs_input" and state.get("example_review"):
        return result("stopped", STALE)
    if status == "needs_input" and state and state.get("test_review_tree") and state.get("protected_expectation_review"):
        # A decision about one edit to a protected test. No model call and no check waits behind it.
        return result("needs_answer", "Approve the shown change to a protected test expectation to run the checks. "
                                      "Nothing has run", question=state.get("question", ""), approval=True,
                      protected_expectation=True)
    if status == "needs_input" and state and state.get("test_review_tree") and state.get("retirement_review"):
        return result("needs_answer", "Say whether the shown tests may go with the removed behavior. Nothing has run",
                      question=state.get("question", ""), approval=True, test_retirement=True)
    if status == "needs_input" and state and state.get("test_review_tree"):
        # Not a question: the candidate is built and described, and nothing runs until its exact tree is approved.
        return result("needs_answer", "Approve the shown candidate to run its checks. Nothing has run",
                      question=state.get("question", ""), approval=True)
    if status == "needs_input" and state and state.get("behavior_review"):
        return result("needs_answer", "Say whether this is what should happen. RockFlow waits for your answer",
                      question=state.get("question", ""), behavior=True)
    if status == "needs_input" and state and state.get("rebuild_review"):
        return result("needs_answer", "The earlier change does not fit the current version. Nothing was changed or run",
                      question=state.get("question", ""), rebuild=True)
    if status == "needs_input" and state and state.get("run_review"):
        return result("needs_answer", "Something this change needs run cannot be run here. Nothing has changed yet" if not state.get("checkpoint") else
                      "Something this change needs run cannot be run here. The work so far is kept",
                      question=state.get("question", ""), runs=True)
    if status == "needs_input" and state and state.get("scope_review"):
        return result("needs_answer", "Say whether the added files belong to this change. Nothing has run",
                      question=state.get("question", ""), scope=True)
    if status == "route_question" or status == "needs_input":
        return result("needs_answer", "One question before RockFlow can continue",
                      question=(state or turn).get("question", ""))
    if status == "analyzed":
        return result("answered", "Findings and options are ready")
    if status == "no_change":
        return result("no_change", (state or {}).get("summary", ""))
    if status == "ready":
        acceptance = state.get("acceptance")
        if acceptance and acceptance.get("status") == "accepted":
            return result("accepted", acceptance_detail(acceptance, eligibility))
        if eligibility and eligibility.get("state") == "accepted":
            return result("accepted", eligibility.get("reason", ""))
        if (state.get("manual_preview") or {}).get("status") == "needed" or (eligibility or {}).get("manual_preview"):
            return result("ready", "A manual Preview check is listed: the UI behavior was not verified by automation. "
                          + ui_observations.NEXT_STEP,
                          manual_preview=True, blocked=True)
        if eligibility and not eligibility.get("eligible"):
            moved = eligibility.get("state") == "target_moved"
            return result("ready", f"{eligibility.get('target', 'The target branch')} has moved since this was reviewed"
                          if moved else eligibility.get("reason", ""), blocked=True,
                          recheck_request=eligibility.get("state") == "outdated_proof" and not state.get("trigger")
                          and not state.get("forced_checks") and not screenshots.attached(state))
        if (state.get("proof_of_fix") or {}).get("status") == page_changes.NOT_OPENED:
            return result("ready", "Tests passed and the separate review agrees. RockFlow did not open the page, so try it "
                          "yourself first. Nothing has touched the target branch")
        return result("ready", "Checked and reviewed. Nothing has touched the target branch")
    if status == "abandoned" and state:
        # The operator ended this candidate. Nothing waits on it and nothing of it can be continued or accepted.
        return result("stopped", state.get("error") or "This candidate was abandoned", abandoned=True)
    if status == "blocked" and state:
        reviewed = state.get("attempts", [])[-1:] or [{}]
        if state.get("failure_category") == "budget" and reviewed[0].get("review", {}).get("verdict") == "block":
            return result("review_blocked", "The independent review did not pass the candidate. Nothing has touched "
                                            "the target branch", continuable=True)
        detail = recorded_runner_failure(state)
        if state.get("failure_category") == "rate_limit":
            retry_at = state.get("retry_at")
            if detail and retry_at:
                detail += f" Retry after {retry_at}."
            return result("stopped", detail or f"The model provider asked RockFlow to wait until {retry_at or 'later'}",
                          continuable=True, retry_at=retry_at)
        recorded = recorded_assets_blocker(state)
        if recorded:
            # An earlier build stopped this candidate for its edits to existing verification assets and recorded no
            # blocker. It reads as the same stop does now, without rewriting the record: Continue would only repeat it.
            return result("stopped", recorded["reason"] + ". " + recorded["action"], blocker=recorded, continuable=False)
        blocker = state.get("blocker")
        if blocker:
            # A stop that waits for the operator: the reason and what they can do are recorded, not inferred. Where
            # another attempt on this base cannot change the outcome, Continue is not offered.
            return result("stopped", state.get("error") or blocker["reason"], blocker=blocker,
                          continuable=blocker.get("continuable", blocker.get("code") != "proof_unavailable"))
        hint = smaller_step(state)
        # Missing evidence setup stops the same way every time: Continue would spend model calls to arrive here again.
        missing = state.get("verification") == "unverified_fix" and (state.get("evidence_blocker") or {}).get(
            "code") not in (None, "not_supplied", "observing_test_not_supplied", "test_form")
        return result("stopped", (detail or state.get("error") or "The task stopped") + (" " + hint if hint else ""),
                      continuable=not missing, evidence_missing=bool(missing))
    if status in ("interrupted", "running"):
        return result("stopped", "The task was interrupted. Use Continue to retry or start a separate request "
                                 "with --new.", continuable=True)
    if status == "finalizing":
        return result("stopped", "The reviewed candidate was not finalized. Continue completes it", continuable=True)
    if status == "select_project":
        return result("stopped", "This request names another project. Start a new conversation in that project")
    if status == "handoff_stopped":
        return result("stopped", turn.get("error") or "The hand-off from the earlier answer stopped")
    error = view.get("worker_error") or turn.get("error")
    return result("stopped", error or "The request did not start", continuable=True)


STOPPED = "You stopped this request."


class TaskRunner:
    """Runs tasks in background threads so the dashboard stays responsive: one at a time in a repository, and as many
    projects at once as capacity.json allows (two by default).

    The engine writes its records as it goes, so the dashboard shows progress by reading them.
    Continue uses the saved records. An interrupted analysis can repeat inspections. A message for one project more waits
    here, in memory only, until a project finishes; it is recorded when it starts.
    """

    BUSY = ("RockFlow is working on a task. Project and model settings can be saved when it finishes, so the "
            "running task keeps the settings it started with.")

    def __init__(self):
        self._guard = threading.Lock()
        self._changed = threading.Condition(self._guard)
        self._jobs = {}  # Conversation id to {"job", "uses", "work", "running"}, in the order they were sent.
        self._numbers = itertools.count(1)
        self._testing = 0
        self._critical = 0
        self._changing = []  # What each Accept that is running now uses.
        self.closing = False
        self._projects = capacity.DEFAULTS["projects"]
        self.errors = {}

    def jobs(self, *, locked=False):
        """Every task running or waiting for its turn, oldest first. locked: the caller is inside exclusive()."""
        with nullcontext() if locked else self._guard:
            return [dict(entry["job"], waiting=not entry["running"]) for entry in self._jobs.values()]

    def active(self):
        """The task that has run longest, or None. For what no task may be running beside, such as a settings write."""
        return next(iter(self.jobs()), None)

    def taken(self, workspace, project_id):
        """The task that keeps a new one from starting in this project, because it uses the same repository or records."""
        jobs = self.jobs()
        if not jobs:
            return None
        found = next((job for job in jobs if job["project"] == project_id), None)
        if found:
            return found
        uses = workspace.uses(project_id)
        with self._guard:
            return next((dict(entry["job"]) for entry in self._jobs.values() if _shares(entry["uses"], uses)), None)

    @contextmanager
    def idle(self, conversation_id):
        """Hold off new tasks for a moment in which this conversation has none, or refuse."""
        with self._guard:
            job = (self._jobs.get(conversation_id) or {}).get("job")
            if job:
                raise Stop("RockFlow is still stopping in this chat. Move it to the trash when it has stopped." if job.get("stopping")
                           else "RockFlow is working in this chat. Stop it first, then move it to the trash.", category="trash")
            yield

    @contextmanager
    def exclusive(self):
        """Hold off new tasks during a settings write, and refuse the write while a task runs or waits."""
        with self._guard:
            if self._jobs:
                raise Stop(self.BUSY, category="busy")
            if self._changing:
                raise Stop("A change is being accepted. Try again in a moment.", category="busy")
            yield

    @contextmanager
    def changing(self, workspace, project_id):
        """Hold a project's repository and records for an Accept: no task runs, waits or starts in them meanwhile. A page
        that was open before a task started can still ask, so the button being disabled is not enough."""
        with self._guard:
            uses = workspace.uses(project_id)
            if any(_shares(entry["uses"], uses) for entry in self._jobs.values()):
                raise Stop("RockFlow is working on a task in this project. Try again when it finishes.", category="busy")
            if any(_shares(held, uses) for held in self._changing):
                raise Stop("Another change is being accepted in this project.", category="busy")
            self._changing.append(uses)
        try:
            yield
        finally:
            with self._guard:
                self._changing = [held for held in self._changing if held is not uses]

    @contextmanager
    def last_tasks(self):
        """From here on no new task is accepted: this process is about to be replaced. What was accepted still runs."""
        with self._guard:
            self.closing = True
        try:
            yield
        finally:
            with self._guard:
                self.closing = False

    @contextmanager
    def uninterrupted(self):
        """Mark an Accept or a publication: this process is not replaced meanwhile. Tasks may run beside it."""
        with self._guard:
            self._critical += 1
        try:
            yield
        finally:
            with self._guard:
                self._critical -= 1

    def uninterruptible(self):
        """Whether something runs that replacing this process would cut off. Only meaningful inside exclusive()."""
        return bool(self._testing or self._critical)

    @contextmanager
    def testing(self, what="Test the model"):
        """Mark a model or check test as running: no task starts meanwhile, and none may be running now."""
        with self._guard:
            if self._jobs:
                raise Stop(f"RockFlow is working on a task. {what} when it finishes.", category="busy")
            self._testing += 1
        try:
            yield
        finally:
            with self._guard:
                self._testing -= 1

    def start(self, workspace, conversation_id, message, model=AUTOMATIC, selection=None, attachment=None, *, review=None,
              scope_confirmation=None):
        """attachment is one PNG screenshot, as bytes. It is handed to the task and is never part of the job."""
        project = workspace.conversation(conversation_id)["project"]
        with self._guard:
            # Read here: trash() marks a chat before it looks for the chat's task, so one of the two sees the other.
            workspace._refuse_trashed(workspace.conversation(conversation_id))
            # Read here, where no settings write can come between what a project uses and its admission.
            uses, limits = workspace.uses(project), workspace.capacity()
            if self.closing:
                raise Stop("RockFlow is about to restart. Send this again when the page is back.")
            if self._testing:
                raise Stop("A model test is running. Try again in a moment.")
            if any(_shares(entry["uses"], uses) for entry in self._jobs.values()):
                raise Stop("RockFlow is already working on a task in this project. One task runs at a time in each project.")
            if any(_shares(held, uses) for held in self._changing):
                raise Stop("A change is being accepted in this project. Send this again in a moment.")
            self.errors.pop(conversation_id, None)
            job = {"conversation": conversation_id, "project": project, "message": message, "model": model, "started": now(),
                   "id": next(self._numbers)}
            extra = {}
            if scope_confirmation is not None:
                extra["scope_confirmation"] = scope_confirmation
            if review is not None:
                extra["review"] = review
            if attachment is not None:
                job["screenshot"], extra["attachment"] = True, attachment

            asked = threading.Event()  # Set by stop().

            def work():
                try:
                    with stoppable(asked):
                        workspace.send(conversation_id, message, model, selection=selection, **extra)
                except KeyboardInterrupt:  # Stopped before or after the engine's own handling of it.
                    self.errors[conversation_id] = STOPPED
                except Exception as exc:  # Report it to the dashboard; never take the server down.
                    self.errors[conversation_id] = str(exc) or type(exc).__name__
                finally:
                    with self._guard:
                        self._jobs.pop(conversation_id, None)
                        self._start_next()
                        self._changed.notify_all()

            SHARED.configure(limits)
            self._projects = limits["projects"]
            entry = {"job": job, "uses": uses, "work": work, "running": False, "stop": asked}
            self._jobs[conversation_id] = entry
            self._start_next()
            return job

    def _start_next(self):
        """Start what waits, oldest first, while there is room. Holds the guard. No two entries share a repository."""
        for conversation_id, entry in list(self._jobs.items()):
            if sum(other["running"] for other in self._jobs.values()) >= self._projects:
                return
            if entry["running"]:
                continue
            thread = threading.Thread(target=entry["work"], name="rockflow-task", daemon=True)
            entry["running"] = True
            try:
                thread.start()
            except RuntimeError as exc:  # The system gave no thread: the place must not stay taken.
                del self._jobs[conversation_id]
                self.errors[conversation_id] = f"The task could not start: {exc}"

    def cancel(self, conversation_id):
        """Take back a message that still waits for its turn. False when it already started or is gone."""
        with self._guard:
            entry = self._jobs.get(conversation_id)
            if not entry or entry["running"]:
                return False
            del self._jobs[conversation_id]
            self._changed.notify_all()
            return True

    def stop(self, conversation_id, job=None):
        """Interrupt the task of this conversation, and no other, as Ctrl-C interrupts one on the command line: the engine
        records it as interrupted and keeps the checkout, so Continue can take it up. True once it was asked.

        The task looks for it where it waits or records a step (rockflow.core.stoppable), so it never arrives in the
        middle of taking a lock or a place. A running check or a model program that RockFlow started ends within about a
        second. A model call that waits inside other code is answered first, so the task can go on for a while:
        job["stopping"] says so until it ends. job: the id of the task a page shows. A later one is left alone."""
        with self._guard:
            entry = self._jobs.get(conversation_id)
            if not entry or not entry["running"] or job not in (None, entry["job"]["id"]):
                return False
            entry["job"]["stopping"] = True
            entry["stop"].set()
            return True

    def wait(self, timeout=None):
        """Wait until nothing runs or waits any more."""
        with self._guard:
            return self._changed.wait_for(lambda: not self._jobs, timeout)


def _shares(one, other):
    """Whether two projects use the same repository, or records of which one holds the other's."""
    return one["repository"] == other["repository"] or any(
        a == b or a in b.parents or b in a.parents for a, b in ((one["storage"], other["storage"]),))


RUNNER = TaskRunner()


class Workspace:
    def __init__(self, home=None):
        self.home = Path(home or default_home()).expanduser().resolve()
        self.home.mkdir(mode=0o700, parents=True, exist_ok=True)
        (self.home / "sessions").mkdir(mode=0o700, exist_ok=True)

    # ---------------------------------------------------------------- projects
    def projects(self):
        """Registered projects. A broken entry is listed with its error, never silently dropped."""
        path = self.home / "projects.json"
        if not path.exists():
            return []
        try:
            data = load(path)
            object_keys(data, ("projects",))
            if not isinstance(data["projects"], list) or len(data["projects"]) > 200:
                raise Stop("projects must be a list of at most 200 entries")
            listed, seen = [], set()
            for item in data["projects"]:
                object_keys(item, ("id", "config"), ("name",))
                key = text(item["id"], "Project id", 64)
                if not _PROJECT_ID.fullmatch(key) or key in seen:
                    raise Stop(f"Project ids must be unique lowercase slugs: {key}")
                seen.add(key)
                listed.append((key, text(item.get("name", key), "Project name", 80),
                               Path(text(item["config"], "Project config", 4096)).expanduser()))
        except (Stop, OSError, ValueError) as exc:
            raise Stop(f"Could not read {path}: {exc}") from exc
        result = []
        for key, name, config in listed:
            config = (config if config.is_absolute() else self.home / config).resolve()
            entry = {"id": key, "name": name, "config": config,
                     "repo": None, "base": None, "storage": None, "error": None}
            try:
                settings = Settings.parse(load(config), config.parent)
                entry.update(repo=settings.repo, base=settings.base, storage=settings.storage)
            except (Stop, OSError, ValueError) as exc:
                entry["error"] = f"{config}: {exc}"
            result.append(entry)
        return result

    def project(self, project_id):
        for entry in self.projects():
            if entry["id"] == project_id:
                return entry
        raise Stop(f"Unknown project {project_id}")

    def regression_setup(self, entry):
        try:
            settings = Settings.parse(load(entry["config"]), entry["config"].parent)
            repo = GitRepo(settings.repo)
            return regression_preflight(settings, repo, repo.resolve(settings.base))
        except (Stop, OSError, ValueError) as exc:
            return f"Regression setup: correct the project registration. {exc}"

    def check_visibility(self, entry):
        """{check name: its visibility} as the project's settings have it now. {} when they cannot be read."""
        try:
            return {check.name: check.visibility for check in Settings.parse(load(entry["config"]), entry["config"].parent).checks}
        except (Stop, OSError, ValueError):
            return {}

    def evidence_setup(self, entry):
        """Whether this project can show a change failing before and passing after, or what is missing.

        Read from the registration and the tracked files of its base. Nothing runs.
        """
        try:
            settings = Settings.parse(load(entry["config"]), entry["config"].parent)
            repo = GitRepo(settings.repo)
            return evidence_setup(settings, repo.entries(repo.resolve(settings.base)))
        except (Stop, OSError, ValueError) as exc:
            return dict(ready=False, files=[], registered=[], code="registration",
                        missing=f"the project registration needs correcting ({str(exc).rstrip('.')})")

    def engine(self, project_id):
        """A read-only engine for a project: records, notes and acceptance checks. No model is loaded."""
        entry = self.project(project_id)
        if entry["error"]:
            raise Stop(entry["error"])
        return open_project(entry["config"])

    def capacity(self):
        """What tasks running at once may use together: capacity.json, or the defaults.

        same_model, only beside a limit for one model: each other name of the list that sends the same identifier."""
        limits, models = capacity.read(self.home / "capacity.json"), self.models()["models"]
        sends = {entry["name"]: entry["deployment"] for entry in models}
        same = {name: found for name in sends if (found := [other for other in limits.get("per_model") or () if (
            other != name and sends.get(other) == sends[name])])}
        return dict(limits, same_model=same) if same else limits

    def uses(self, project_id):
        """The physical repository and the run storage of a project, however its settings name them.

        A symlink and a linked worktree lead to the same Git directory as the checkout they belong to. A project whose
        settings cannot be read starts nothing, so it stands for itself.
        """
        entry = self.project(project_id)
        if entry["error"]:
            alone = self.home / "projects" / ("unreadable-" + project_id)
            return {"repository": alone, "storage": alone}
        storage = Path(entry["storage"]).resolve()
        repo = Path(entry["repo"])
        try:
            repository = (repo / GitRepo(repo).output("rev-parse", "--git-common-dir")).resolve()
        except (Stop, OSError):
            repository = repo.resolve()
        return {"repository": repository, "storage": storage}

    # ---------------------------------------------------------------- models
    def models(self):
        """The user's model list. Missing file: only Automatic, which uses the project adapter's own models."""
        path = self.home / "models.json"
        result = {"models": [], "automatic": None, "default": AUTOMATIC, "error": None}
        if not path.exists():
            return result
        try:
            return dict(parse_models(load(path)), error=None)
        except (Stop, OSError, ValueError) as exc:
            return dict(result, error=f"{path}: {exc}")

    def model_options(self):
        """Labels for the composer's picker and the index of the configured default."""
        models = self.models()
        labels = [AUTOMATIC] + [entry["name"] for entry in models["models"]]
        return labels, labels.index(models["default"]) if models["default"] in labels else 0

    def model_choice(self, label):
        """The engine's model choice for a picker label. None keeps the project adapter's own models."""
        models = self.models()
        by_name = {entry["name"]: entry for entry in models["models"]}
        reviewer = {"reviewer": by_name[models["reviewer"]]} if models.get("reviewer") else {}
        if label in (None, AUTOMATIC):
            if not models["automatic"]:
                return None  # The project's own adapter also decides which of its models reviews.
            return {"mode": "automatic", "questions": by_name[models["automatic"]["questions"]],
                    "changes": by_name[models["automatic"]["changes"]], **reviewer}
        if label in by_name:
            return {"mode": "manual", **by_name[label], **reviewer}
        raise Stop(f"Model {label} is not in the model list")

    # ---------------------------------------------------------------- conversation index
    def _index_path(self):
        return self.home / "conversations.json"

    def _read_index(self):
        path = self._index_path()
        if not path.exists():
            return {"conversations": []}
        data = load(path)
        if not isinstance(data, dict) or not isinstance(data.get("conversations"), list):
            raise Stop(f"Unreadable conversation index {path}")
        return data

    def _update_index(self, change):
        """Apply one change under the index lock. Waits briefly for another writer."""
        path = self.home / "index.lock"
        for _ in range(100):
            try:
                with lock(path):
                    data = self._read_index()
                    result = change(data)
                    save(self._index_path(), data)
                    return result
            except Stop as exc:
                if "Already active" not in str(exc):
                    raise
                time.sleep(0.05)
        raise Stop("The conversation index is busy. Try again.")

    def conversations(self, project_id=None, *, trashed=None):
        """trashed: only those in the trash, or only those that are not. All of them when it is not said."""
        entries = [entry for entry in self._read_index()["conversations"]
                   if (project_id is None or entry["project"] == project_id)
                   and (trashed is None or bool(entry.get("trashed")) == trashed)]
        return sorted(entries, key=lambda entry: entry["updated"], reverse=True)

    def conversation(self, conversation_id):
        for entry in self._read_index()["conversations"]:
            if entry["id"] == conversation_id:
                return entry
        raise Stop(f"Unknown conversation {conversation_id}")

    def create_conversation(self, project_id):
        self.project(project_id)
        key = "c" + run_id()
        (self.home / "sessions" / key).mkdir(mode=0o700)
        entry = {"id": key, "project": project_id, "title": NEW_TITLE, "session": f"sessions/{key}",
                 "created": now(), "updated": now(), "status": "", "turns": [], "runs": []}
        self._update_index(lambda data: data["conversations"].append(entry))
        return entry

    def _mark(self, conversation_id, change):
        def apply(data):
            for entry in data["conversations"]:
                if entry["id"] == conversation_id:
                    return change(entry)
            raise Stop(f"Unknown conversation {conversation_id}")
        self._update_index(apply)

    def trash(self, conversation_id, runner=RUNNER, *, shown=None):
        """Take a conversation out of every list. Only the list of conversations is written: its messages, runs, patches,
        checkouts and branches stay as they are, so restore() brings it back where it was. Nothing is sent, continued or
        accepted in it meanwhile.

        A chat whose task runs or waits is refused: Stop is its own step, and only an ended task has released its
        repository, its locks and its programs. shown is chat_state() of the chat as the page drew it: a click on an old
        page does not put away work that began since.
        """
        def change(entry):
            if shown is not None and chat_state(entry) != shown:
                raise Stop("This chat has gone on since the page was drawn, so it was not moved. Look at it again first.", category="trash")
            entry.setdefault("trashed", now())
        with runner.idle(conversation_id):
            self._mark(conversation_id, change)

    def restore(self, conversation_id):
        """Bring a conversation back from the trash as it was."""
        self._mark(conversation_id, lambda entry: entry.pop("trashed", None))

    @staticmethod
    def _refuse_trashed(conversation):
        if conversation.get("trashed"):
            raise Stop("This chat is in the trash. Restore it first.", category="trash")

    def session(self, conversation):
        return (self.home / conversation["session"]).resolve()

    def _current_turn(self, conversation):
        pointer = self.session(conversation) / "current.json"
        try:
            key = load(pointer)["turn"]
        except (OSError, ValueError, KeyError, TypeError):
            return None
        return key if isinstance(key, str) and _RUN_ID.fullmatch(key) else None

    def note_turn(self, conversation_id):
        """Record the order of turns. Run ids alone cannot order two turns started in the same second."""
        key = self._current_turn(self.conversation(conversation_id))

        def change(data):
            for entry in data["conversations"]:
                if entry["id"] == conversation_id and key and key not in entry.setdefault("turns", []):
                    entry["turns"].append(key)
        if key:
            self._update_index(change)

    def refresh_index(self, conversation_id):
        """Bring the cached title, status and run list up to date from the authoritative records."""
        try:
            self.note_turn(conversation_id)
            views = self.turns(conversation_id)
        except Stop:
            return
        runs = []
        for view in views:
            runs.extend(run["id"] for run in view["earlier"])
            if view.get("run"):
                runs.append(view["run"]["id"])
        latest = views[-1] if views else None

        def change(data):
            for entry in data["conversations"]:
                if entry["id"] == conversation_id:
                    if latest and entry["title"] == NEW_TITLE:
                        entry["title"] = short_title(views[0]["turn"]["message"])
                    entry.update(updated=now(), runs=runs, changes=entry.get("changes", 0) + 1,
                                 status=task_status(latest)["label"] if latest else "")
        self._update_index(change)

    # ---------------------------------------------------------------- reading tasks
    def _storage(self, project_entry):
        return project_entry["storage"] if project_entry and not project_entry["error"] else None

    @staticmethod
    def read_run(storage, key):
        """A run record exactly as written. Policy is not checked: reading history never needs it."""
        if not storage or not key or not _RUN_ID.fullmatch(str(key)):
            return None
        path = Path(storage) / "runs" / key / "run.json"
        try:
            return load(path)
        except (OSError, ValueError):
            return None

    def turns(self, conversation_id, live=False):
        """Every task in a conversation, oldest first, read from the session and run records."""
        conversation = self.conversation(conversation_id)
        try:
            entry = self.project(conversation["project"])
        except Stop:
            entry = None
        storage = self._storage(entry)
        engine = None
        if entry and not entry["error"]:
            try:
                engine = open_project(entry["config"])
            except (Stop, OSError, ValueError):
                engine = None
        session = self.session(conversation)
        known = conversation.get("turns", [])
        directories = sorted((p for p in session.iterdir() if p.is_dir() and _RUN_ID.fullmatch(p.name)
                              and (p / "run.json").exists()) if session.is_dir() else (),
                             key=lambda p: (known.index(p.name) if p.name in known else len(known), p.name))
        views = []
        for directory in directories:
            try:
                turn = load(directory / "run.json")
            except (OSError, ValueError):
                continue
            run = self.read_run(storage, turn.get("run"))
            if engine and run and run.get("undoing"):  # Interrupted after the branch moved, perhaps.
                try:
                    run = undo.settle(engine, run["id"])
                except (Stop, OSError, ValueError):
                    pass
            if engine and not live and run is None and turn.get("revalidates") and not engine.matches_policy(turn):
                # Interrupted before its new run was made, under settings that changed again: the earlier run counts.
                turn = started(turn, False)
                run = self.read_run(storage, turn.get("run"))
            earlier, previous = [], run
            seen = {turn.get("run")}
            while previous and len(earlier) < 20:
                key = (previous.get("trigger") or {}).get("retry_of") or previous.get("retry_of")
                if not isinstance(key, str) or key in seen:
                    break
                previous = self.read_run(storage, key)
                if previous:
                    seen.add(key)
                    earlier.append(previous)
            earlier.reverse()
            changes = engine.changed_settings(turn) if engine else []
            views.append({
                "id": directory.name, "directory": directory, "turn": turn, "run": run, "earlier": earlier,
                "run_directory": (Path(storage) / "runs" / turn["run"]) if run else None,
                "message": turn.get("message", ""), "title": task_title(turn.get("message", ""), run),
                "settings_changed": bool(changes), "settings_changes": changes,
            })
        return views

    def view(self, conversation_id, runner=RUNNER):
        """Everything the dashboard needs for one conversation, in one read."""
        conversation = self.conversation(conversation_id)
        job = next((job for job in runner.jobs() if job["conversation"] == conversation_id), None)
        live = bool(job and not job["waiting"])
        turns = self.turns(conversation_id, live=live)
        error = runner.errors.get(conversation_id)
        for index, turn in enumerate(turns):
            latest = index == len(turns) - 1
            turn["worker_error"] = error if latest else None
            if latest and turn["settings_changed"] and has_candidate(turn["run"]):
                turn["recovery"] = self.candidate_report(conversation["project"], turn["run"]["id"])
            turn["status"] = task_status(turn, live=live and latest)
        return {"conversation": conversation, "turns": turns, "live": live, "job": job, "error": error,
                "waiting": bool(job) and not live,
                "busy_elsewhere": not job and bool(runner.taken(self, conversation["project"]))}

    # ---------------------------------------------------------------- acting
    def send(self, conversation_id, message, model=AUTOMATIC, selection=None, attachment=None, *, review=None,
             scope_confirmation=None):
        """Send one message. Blocks until RockFlow stops; the dashboard calls it through RUNNER.

        selection is the binding of the option a button showed; see rockflow.conversation.Conversation.send.
        attachment is one PNG screenshot, as bytes, for a new read-only request; see there too.
        review is an explicit preset for a new source-only review chat. Its message is optional focus text.
        """
        conversation = self.conversation(conversation_id)
        self._refuse_trashed(conversation)
        entry = self.project(conversation["project"])
        if entry["error"]:
            raise Stop(entry["error"])
        choice = self.model_choice(model)
        if review is not None:
            if attachment is not None or selection is not None or scope_confirmation is not None:
                raise Stop("A dashboard review takes only its preset and focus.", category="review")
            try:
                _, state = Conversation(self.session(conversation)).review(entry["config"], review, message, model=choice)
            finally:
                self.refresh_index(conversation_id)
            return state
        # "--new …" starts a separate request, as talk --new does. The previous turn and its run stay as they are.
        fresh, message = separate(message)
        if attachment is not None:
            # Refused before the conversation is named after the message or anything about it is recorded.
            check_screenshot(attachment, message, selection)
            settings = Settings.parse(load(entry["config"]), entry["config"].parent)
            if not accepts_screenshot(load_model(settings.adapter, settings.model_options), choice):
                raise Stop(screenshots.UNSUPPORTED, category="attachment")
            screenshots.within(attachment, screenshot_limit(load_model(settings.adapter, settings.model_options), choice))
        if behaviors.BUTTON.fullmatch(message.strip()):  # Otherwise a late press would start a new request.
            turns = self.view(conversation_id)["turns"]
            behaviors.awaited(message, (turns[-1].get("run") or {}) if turns and not fresh else {})
        self.note_turn(conversation_id)  # The previous turn keeps its place before a new one starts.
        if conversation["title"] == NEW_TITLE and not conversation.get("turns"):
            def name(data):
                for item in data["conversations"]:
                    if item["id"] == conversation_id and item["title"] == NEW_TITLE:
                        item["title"] = short_title(message)
            self._update_index(name)  # The first message names the conversation while it runs.
        def chats():
            return {run: {"title": item["title"], "trashed": bool(item.get("trashed"))} for item in self.conversations(conversation["project"])
                    for run in item.get("runs", ())}
        try:
            _, state = Conversation(self.session(conversation), chats).send(message, entry["config"], fresh=fresh, model=choice,
                                                                     selection=selection, attachment=attachment,
                                                                     scope_confirmation=scope_confirmation)
        finally:
            self.refresh_index(conversation_id)
        return state

    def acceptance(self, project_id, run_key, *, include_diff=False):
        try:
            return self.engine(project_id).acceptance_status(run_key, include_diff=include_diff)
        except (Stop, OSError, ValueError) as exc:
            return {"run": run_key, "eligible": False, "state": "unavailable", "reason": str(exc), "blockers": [
                {"code": "unavailable", "message": str(exc)}]}

    def accept(self, project_id, run_key, commit, *, preview_id=None):
        """Fast-forward the target branch to exactly commit. The engine revalidates everything first.

        For RockFlow's own source repository too this changes only the branch. What the installed RockFlow runs is a
        separate decision: see release_proposal() and publish().
        """
        with RUNNER.changing(self, project_id), RUNNER.uninterrupted():
            holding = [entry for entry in self.conversations(project_id) if run_key in entry.get("runs", [])]
            if holding and all(entry.get("trashed") for entry in holding):
                self._refuse_trashed(holding[0])
            message = self.engine(project_id).accept(run_key, text(commit, "Commit", 64), preview_id=preview_id)
            for entry in self.conversations(project_id):
                if run_key in entry.get("runs", []):
                    self.refresh_index(entry["id"])
            outcome = self.deployment(project_id, commit)
        return message + (f"\n{outcome['label']}. {outcome['detail']}" if outcome else "")

    def undo_status(self, project_id, run_key, *, include_diff=False):
        """Whether an accepted change can be undone now, what that would put back, and why not when it cannot."""
        try:
            home = release.installed()
            if home and release.is_source(home, self.project(project_id)):
                return dict(run=run_key, possible=False, reason="This is RockFlow's own source. Ask for a change that takes this one out, "
                            "so that it is checked before RockFlow runs it")
            return undo.status(self.engine(project_id), run_key, include_diff=include_diff)
        except (AttributeError, TypeError):
            return dict(run=run_key, possible=False, reason="The record of this change is damaged")
        except (Stop, release.LaunchError, OSError, ValueError, KeyError) as exc:
            return dict(run=run_key, possible=False, reason=str(exc)[:600])

    def undo(self, project_id, run_key, head, tree):
        """Put the project back as it was before an accepted change, with one new commit on the target branch.
        head and tree: what undo_status showed."""
        with RUNNER.changing(self, project_id), RUNNER.uninterrupted():
            holding = [entry for entry in self.conversations(project_id) if run_key in entry.get("runs", [])]
            if holding and all(entry.get("trashed") for entry in holding):
                self._refuse_trashed(holding[0])
            report = self.undo_status(project_id, run_key)
            if not report["possible"]:
                raise Stop(report["reason"])
            done = undo.undo(self.engine(project_id), run_key, text(head, "Commit", 64), text(tree, "Tree", 64))
            for entry in self.conversations(project_id):
                if run_key in entry.get("runs", []):
                    self.refresh_index(entry["id"])
        return done

    # ---------------------------------------------------------------- the installed release of RockFlow itself
    def deployment(self, project_id, commit):
        """What became of an accepted commit in the installed RockFlow: {"key", "label", "detail"}. None for every
        other project, and where the dashboard does not run from an installed release."""
        home = release.installed()
        try:
            if home and release.is_source(home, self.project(project_id)):
                return release.describe(home, commit)
        except (Stop, release.LaunchError, OSError, ValueError, KeyError) as exc:
            return dict(key="deployment_failed", label=release.LABELS["deployment_failed"],
                        detail=f"The release record is unavailable: {exc}")
        return None

    def release_proposal(self, project_id, commit):
        """What releasing an accepted commit of RockFlow's own source repository would replace and bring, with the id
        that approves exactly that, or {"problem"}. Changes nothing."""
        home = release.installed()
        try:
            if not home or not release.is_source(home, self.project(project_id)):
                return {"problem": "This project is not the source repository of an installed RockFlow."}
            return release.proposal(home, self.project(project_id), commit)
        except (Stop, release.LaunchError, OSError, ValueError, KeyError) as exc:
            return {"problem": str(exc)}

    def publish(self, project_id, commit, *, approval):
        """Release an accepted commit of RockFlow's own source repository. approval is the id of the release_proposal()
        the operator confirmed. A failure never undoes the acceptance and never raises: the deployed release stays."""
        found = self.deployment(project_id, commit)
        if found and found["key"] in ("accepted", "deployment_failed"):
            try:
                with RUNNER.uninterrupted():
                    release.publish(release.installed(), self.project(project_id), commit, approval=approval)
            except (Stop, release.LaunchError, OSError, ValueError, KeyError) as exc:
                found = self.deployment(project_id, commit)
                if str(exc).rstrip(".") not in found["detail"]:  # Refused before anything was recorded.
                    return dict(found, detail=f"{exc} {found['detail']}")
            return self.deployment(project_id, commit)
        return found

    # ---------------------------------------------------------------- evidence
    def diff(self, project_id, run_key):
        storage = self._storage(self.project(project_id))
        path = Path(storage) / "runs" / run_key / "candidate.diff" if storage and _RUN_ID.fullmatch(run_key) else None
        try:
            return path.read_text(encoding="utf-8", errors="replace") if path else ""
        except OSError:
            return ""

    def candidate_patch(self, project_id, run_key):
        """The exact current candidate patch for Changes and its download, read from Git. Read-only.

        Compares the run's recorded base commit with its recorded candidate tree: for a ready run, the reviewed tree,
        which must be the tree of the recorded commit; otherwise the latest checkpoint. Never the branch tip, never the
        cached candidate.diff (which approval keeps as its own evidence), and nothing is repaired or written. A ready
        record whose commit and tree cannot be verified to agree is unavailable; it never falls back to a checkpoint.
        The patch format is fixed (a/ and b/ prefixes, three context lines), so repository or user diff settings such
        as diff.noprefix or diff.context cannot change what applies. Returns None when the run records no candidate,
        else {"state": "changes" | "none" | "unavailable", "diff", "base", "tree", "source", "label", "reason"}.
        "unavailable" carries no diff: a partial or approximate patch is never offered as the exact one.
        """
        entry = self.project(project_id)
        run = self.read_run(self._storage(entry), run_key)
        if not run:
            return None
        base = run.get("base") or ""
        ready = run.get("status") == "ready"
        if ready:
            tree, source, commit = run.get("candidate_tree") or "", "reviewed tree", run.get("commit") or ""
        else:
            tree, source, commit = run.get("checkpoint") or "", "checkpoint", ""
        patch = {"state": "unavailable", "diff": "", "base": base, "tree": tree, "source": source, "reason": "",
                 "label": f"Base {base[:12] or 'unrecorded'} → {source} {tree[:12] or 'unrecorded'}"
                          + (f" (commit {commit[:12]})" if commit else "")}
        if ready and not (_OBJECT_ID.fullmatch(commit) and _OBJECT_ID.fullmatch(tree)):
            patch["reason"] = "This ready run does not record an exact reviewed commit and tree."
            return patch
        if not tree:
            cached = Path(self._storage(entry)) / "runs" / run_key / "candidate.diff"
            if not cached.is_file():
                return None  # No candidate yet, as before: nothing to show.
            patch["reason"] = "This run records no candidate tree, so its exact patch cannot be read from Git."
            return patch
        if not (_OBJECT_ID.fullmatch(base) and _OBJECT_ID.fullmatch(tree)):
            patch["reason"] = "This run does not record an exact base commit and candidate tree."
            return patch
        try:
            repo = GitRepo(entry["repo"])

            def verify(rev):
                return repo.output("rev-parse", "--verify", "-q", "--end-of-options", rev, ok=(0, 1))

            for name, rev in (("base commit", base + "^{commit}"), (source, tree + "^{tree}")):
                if not verify(rev):
                    patch["reason"] = f"The recorded {name} is no longer in the repository."
                    return patch
            if ready and verify(commit + "^{tree}") != tree:
                patch["reason"] = ("The ready run's recorded commit and reviewed tree do not agree, or the commit is "
                                   "no longer in the repository.")
                return patch
            diff = repo.diff(*PATCH_FORMAT, base, tree, complete=True, limit=PATCH_LIMIT)
        except Stop as exc:
            reason = str(exc)
            if getattr(exc, "category", "") == "diff_size":
                reason = f"The patch is larger than {PATCH_LIMIT:,} characters."
            patch["reason"] = reason[:500]
            return patch
        except OSError as exc:
            patch["reason"] = f"Git could not be read: {exc}"[:500]
            return patch
        patch.update(state="changes" if diff else "none", diff=diff)
        return patch

    def candidate_report(self, project_id, run_key):
        """What of a run can still be used under the current settings (Engine.candidate_report), or None. Read-only."""
        try:
            return self.engine(project_id).candidate_report(run_key)
        except (Stop, OSError, ValueError, KeyError):
            return None

    def export_candidate(self, project_id, run_key):
        """The exact patch of a run's candidate as bytes, whatever the settings are now and whether Git still has it."""
        return self.engine(project_id).candidate_patch_bytes(run_key)

    def previews(self, project_id, run):
        """HTML files the reviewed candidate added or changed, read from its commit. Never rendered here."""
        if not run or run.get("status") != "ready" or not run.get("commit"):
            return []
        entry = self.project(project_id)
        if entry["error"]:
            return []
        paths = [p for p in run.get("files_modified", []) if p.lower().endswith((".html", ".htm"))][:12]
        repo = GitRepo(entry["repo"])
        found = []
        for path in paths:
            try:
                raw = repo.git("cat-file", "blob", f"{run['commit']}:{path}", max_stdout=PREVIEW_LIMIT + 1)
            except Stop:
                continue
            if len(raw) > PREVIEW_LIMIT:
                found.append({"path": path, "html": None, "error": "Larger than the preview limit"})
                continue
            found.append({"path": path, "html": raw.decode("utf-8", "replace"), "error": None})
        return found

    def notes(self, project_id):
        """Project notes for the current settings, plus notes kept under earlier settings. Read-only."""
        engine = self.engine(project_id)
        current = read_notes(engine)
        earlier = []
        for path in sorted(engine.cfg.storage.glob("project-notes-*.json")):
            if path == notes_path(engine):
                continue
            try:
                data = load(path)
            except (OSError, ValueError):
                continue
            if isinstance(data, dict):
                notes = {key: list(data.get(key, [])) for key in FIELDS}
                # A file whose notes were all carried into the current notes adds nothing; it stays on disk.
                if any(item not in current.get(key, []) for key, items in notes.items() for item in items):
                    earlier.append({"file": path.name, "notes": notes})
        return {"current": current, "earlier": earlier, "behaviors": behaviors.known(engine)}

    def history(self, project_id):
        """Every task in the project's conversations, newest first."""
        tasks = []
        for conversation in self.conversations(project_id):
            for position, view in enumerate(self.turns(conversation["id"])):
                view.update(conversation=conversation, position=position, status=task_status(view))
                tasks.append(view)
        # Records have one-second times, so a conversation's own order breaks ties.
        return sorted(tasks, key=lambda view: (view["turn"].get("updated", ""), view["position"]), reverse=True)
