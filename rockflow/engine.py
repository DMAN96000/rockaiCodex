"""One change engine for direct requests and reproducible weekly findings."""
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from copy import deepcopy
from contextlib import ExitStack, contextmanager, nullcontext
from dataclasses import asdict, replace
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from pathlib import Path
import json
import math
import re
import shlex
import shutil
import threading
import time

from . import actions, behaviors, candidates, check_setup, continuity, evolution, first_run, looking, plan_runs, protected_expectations, requested_checks, retirement, reviews, suites, ui_observations, ui_requests
from . import attachments as screenshots
from . import items as contract
from . import guidance as specialist
from .attachments import CAPABILITY as PNG_ATTACHMENTS, SIZE_CAPABILITY as PNG_MAX_BYTES
from .core import (
    CHECK_OUTPUT_BYTES, CONTEXT_BYTES_UNSTATED, Aside, Budgets, LocalDeadline, LocalRunner, Record, Result, Stop, TemporaryFailure, check_evidence, check_program, checkpoint, load, lock, matches, now, object_keys, pause, run_id, save,
    _last_unittest_summary, _python_module, pytest_command, pytest_showing_files, scoped, strings, text,
)
from .case_data import (added_literal_cases, automatic_tree, editable_literal, evidence_setup, evidence_statement, literal_cases,
                        observed_cases, record_case_comparison)
from .named_proof import assertion_sites, registered_proof
from .behavior_examples import (CONFIRMED, REVIEW_OWN_TESTS, SETUP_ACTION, STALE, assertion_evidence, confirm, confirmation_matches,
                                own_tests, read_findings, require_recoverable_evidence)
from . import page_changes, regression_tests
from .setup_examples import registered_scope, uncovered_operations
from .git import Explorer, GitRepo, decode, edit, safe_file
from .memory import read_notes
from .troubleshooting import TEMPORARY_STATES, review_input, runtime_identity
from .verification import (assets_blocker, change_intent, changed_baseline_assets, changed_cases, classify, comparable_module, compare_protected_failures, compare_tests, discovered_module, _discovery, errors_attributed,
                           inventory_diagnostic, inventory_problem, measures_inventory, missing_required_cases, partial_run, partial_statement, protected_failures, keeps_behavior, presentation_only, about_display, presentation_wording, proof_summary, rewritten_source, run_counts, test_module, test_outcomes, _program)
from .verification import TEST_FORM, characterization, characterization_intent, characterized, characterizes, test_form, tests_only
from .verification import _BLOCK, _test_id, assertion_values, reproduction
from .capacity import SHARED
from .model import (COMMON, NORMAL_FINISHES, OUTPUT_LIMIT_FINISHES, REVISION_REVIEW, ROLES, accepts_png, bind_model, bind_reviewer,
                    finish_reason, input_capacity, limit_source, model_object, model_selection, MAX_SENT_BYTES, response_shape, sent_room,
                    unwrapped, usage_counts, used_reply)

SUBPROCESS_ADAPTER = "rockflow.subprocess_adapter:SubprocessModel"
CODEX_ADAPTER = "rockflow.model:CodexModel"
# At most this much of the original's markup is read to see what its page shows when no UI probe is registered.
PAGE_TEXT_BYTES = 1000000
# Asked once when a change to existing code has no example file to record a case in. No literal call is required.
OBSERVING_TEST = (
    "No test in this candidate observes the change, and no registered example file applies. Add or change a project "
    "unittest that runs on both the original and the candidate and observes what this change alters. For what a "
    "page displays, declare it in ROCKFLOW_UI_OBSERVATIONS with one fixture data file used on both versions; add "
    '"original": "same" to a check of behavior this change keeps and "original": "absent" to a check of a control '
    'that is new with this change. A control the request moves or replaces is checked by the project\'s UI probe on '
    "both versions, not by a test of this candidate: a declared check of it can only add evidence, never stand in for "
    "the requested control, place or result. Request a replan if the test file is outside the plan. Do not invent a "
    "direct-call example the request did not state.")
# Asked once, before any approval, when a request about how something looks or reads has only ordinary assertions. They
# cannot verify it however they turn out, so the runs and the review would end in a stop that is already known.
DISPLAY_TEST = (
    "This request changes what is displayed, and the tests in this candidate are ordinary assertions: they cannot "
    "verify it, even when they fail on the original and pass on the candidate. Turn one of them into a declared check "
    "of what is displayed, or add one, and keep the rest of the change as it is. " + ui_observations.HOW_TO_DECLARE +
    " Use an existing data file, or add a small one if the plan and the write scope allow it. Request a replan if a "
    "file is outside the plan. If nothing this change alters is displayed, return the summary with no edits.")
# Said from the start, and asked once more, when a request names a control or a text on a page and the project registered
# no UI check: RockFlow has the check written for this change instead of asking its owner to set one up.
PAGE_CHECK = (
    "This request is about what a page shows, and the project has no registered UI check, so this change brings its own. "
    "In a new test module, declare a check of the requested part, with \"control\" in the request's own words. "
    + ui_observations.HOW_TO_DECLARE + ' For a control that moves, declare "original": "moved"; for one that is new, '
    '"original": "absent". For a Streamlit page, render it with streamlit.testing.v1.AppTest, or call its page function '
    "under a stand-in the project's tests already use. Write small made-up data in that module itself, give the module's own path as \"fixture\", add no other new file, and replace whatever loads, saves "
    "or sends real data, so that the check reads and changes nothing real. Skip the test, with the reason, where the page "
    "cannot be rendered. Also add an ordinary test of anything this change alters that is not visible on the page. Existing tests "
    "and fixtures stay as they are. Request a replan if a file is outside the plan. If the page cannot be rendered in a "
    "test at all, return the summary with no edits and say why.")
# A reproduction run, recorded with the run when the operator explicitly asks for one: the reply "reproduce only" to
# the conversation's offer, or reproduction=True from the command line or the API. Never inferred from a request's
# words. It adds new failing tests to the original as evidence, and nothing more. Version 1 records were started from
# the words alone; they read the same.
REPRODUCTION_MODE = {"version": 2, "rule": "explicit operator choice: reproduce only"}
REPRODUCTION_ALONE = (
    "A reproduction is a request of its own: it adds new tests to the original code and is never built on a selected "
    "option or an earlier candidate. Send it as a separate request.")
REPRODUCTION_DONE = (
    "This reproduction is recorded and finished: it cannot be continued, retried or accepted, and nothing was "
    "corrected. To fix the defect, send a new request that asks for the fix.")
REPRODUCTION_EVIDENCE = "A reproduction records evidence only. It is never committed or accepted."
# The settings a run or conversation turn was recorded under, by group, with the words used to explain a
# change. Records keep one digest per group (no values), so a change can be named without storing options.
CONTEXT_GROUPS = (
    ("repository", ("repo",), "the repository"),
    ("storage", ("storage",), "the run storage location"),
    ("base", ("base",), "the base branch"),
    ("permissions", ("read", "write", "local_read"), "the read or write scope"),
    ("checks", ("checks",), "the checks"),
    ("model", ("adapter", "model_options"), "the model connection"),
    ("limits", ("corrections", "budgets"), "the correction or model-call limits"),
    ("weekly", ("lookback_days", "max_weekly_repairs"), "the weekly review settings"),
)


# How a check's suite may run (rockflow.suites). Left out of a digest while unset, so earlier records keep theirs.
SUITE_OPTIONS = (("workers", 0), ("focused", ()), ("reuse_baseline", None))
PROGRESS_SECONDS = 5
# How long the implementer waits for the original's checks. A quick suite is done by then and its result is known to
# the implementer as before. A long one goes on beside the implementer, and is complete before anything needs it.
ORIGINAL_SECONDS = 20
# A suite that took longer than this is not run again on a correction before the tests that failed have passed.
SUITE_SECONDS = 30


class _Beside:
    """The original's checks, running on a thread of their own beside the run that will need them."""

    def __init__(self, aside, wanted, work):
        self.aside, self.wanted, self.rows, self.error = aside, wanted, {}, None

        def run():
            try:
                for name, observe in work:
                    if aside.ended():
                        break
                    self.rows[name] = observe(aside)
            except BaseException as exc:  # Raised again where the result is needed.
                self.error = exc

        self.thread = threading.Thread(target=run, daemon=True)
        self.thread.start()


def _definition(check):
    found = dict(asdict(check), timeout=None)
    for field, default in SUITE_OPTIONS:
        if found[field] == default:
            del found[field]
    return found


_PASSING = re.compile(r"^(?:\w+ \([\w.]+\) \.\.\. ok|\S+::\S+ PASSED\b[^\n]*)\n", re.M)


UNTIDY, TIDY = "Git refuses these lines of the change: ", "Continue asks the implementer to correct these lines."


def _failing(output):
    """A failed run's output for a model, without the list of tests that passed: it would push the failures out of a bounded part."""
    rest, passed = _PASSING.subn("", output)
    return f"[{passed} passing tests are not listed]\n" + rest if passed > 3 else output


def _tail(output):
    return output if len(output) <= 14000 else "[earlier output omitted]\n" + output[-14000:].partition("\n")[2]


def coverage_statement(row, coverage):
    """What a focused run leaves open, for the operator and the reviewer. Collected is never said to be passing."""
    left = row.get("collected", 0) - len(row["unittest_outcomes"])
    return (f"The project owner's settings let a change of {', '.join(coverage['areas'])} run only "
            f"{', '.join(coverage['modules'])}. The other {left} collected tests did not run, so nothing here shows "
            "that they pass.")


KEEP_CHARACTERIZATION = "Reply 'keep characterization'"
EVIDENCE = ("verification", "review", "approval", "acceptance")
# Which evidence a settings change bears on. The proposed source is in no list: only its admission is decided again.
INVALIDATED_BY = {
    "the base branch": EVIDENCE,
    "the read or write scope": EVIDENCE,
    "the checks": EVIDENCE,
    "the model connection": ("review", "acceptance"),
    "the correction or model-call limits": ("acceptance",),
    "the weekly review settings": ("acceptance",),
}


# The field an error message starts with, as a path of known names and numbers: safe to show, unlike its value.
REPLY_FIELD = re.compile(r"(?:findings|items|open_questions)(?:\[[0-9]{1,2}\](?:\.[a-z_]{1,20}(?:\[[0-9]{1,2}\])?){0,3})?"
                         r"|(?:summary|verification|contract_version|question)(?= )")


def _digest(value):
    return sha256(json.dumps(value, default=str, sort_keys=True).encode()).hexdigest()


def _delivered(observations):
    """The excerpts whose text these observations hold: {(path, start, column): (last line, length)}."""
    held = {}
    for page in observations:
        for read in page["reads"]:
            if "text" in read:
                key = (read["path"], read["start"], read.get("column", 1))
                size = (read["start"] + max(1, len(read["text"].splitlines())) - 1, len(read["text"]))
                held[key] = max(size, held.get(key, size))
    return held


def _still_missing(dropped, held):
    """The dropped excerpts that no held one contains."""
    def contained(key, size):
        path, start, column = key
        return held.get(key, (0, -1))[1] >= size[1] or any(
            other[0] == path and other[1] <= start and other[2] == 1 and end > size[0]
            for other, (end, _) in held.items())  # Past its last line, so a line cut short never counts as whole.
    return {key: size for key, size in dropped.items() if not contained(key, size)}


def _name_omitted(progress, dropped, room):
    """Name the excerpts left out for space, within the room that is left: naming them never displaces evidence."""
    names, room = [], room - 90  # Kept for the two field names and the count.
    if room < 0:
        return  # omitted_observations still counts them.
    rows = sorted((path, start, column, size[0]) for (path, start, column), size in dropped.items())
    for path, start, column, end in rows:
        name = f"{path}:{start}-{end}" + (f" from column {column}" if column > 1 else "")
        room -= len(json.dumps(name)) + 2
        if room < 0 or len(names) == 40:
            break
        names.append(name)
    if names:
        progress["omitted_reads"] = names
    if len(names) < len(rows):
        progress["omitted_reads_not_named"] = len(rows) - len(names)


def _window(read):
    """(text, {line: where it starts in text}) of an excerpt: enough to find another excerpt inside it."""
    starts, position = {read["start"]: 0}, 0
    for number, line in enumerate(read["text"].split("\n")[:-1], read["start"] + 1):
        position += len(line) + 1
        starts[number] = position
    return read["text"], starts


def _send_once(observations, latest, replaced):
    """Replace each earlier excerpt that one excerpt of the latest observation contains in full, at the same place in
    the file and character for character. Nothing the model has is lost. One that only overlaps is kept whole, and so
    is an input outside the commit, which can differ between two reads.

    replaced holds (the observation that has it, page, place, the excerpt) of each one replaced so far, to be put back when
    that observation is left out. Returned with the new ones, and with the latest for every excerpt it contains."""
    windows = {}
    for read in latest["reads"]:
        if "text" in read and "origin" not in read:
            windows.setdefault(read["path"], []).append((read["start"], read.get("column", 1), *_window(read)))

    def contained(read):
        start, column = read["start"], read.get("column", 1)
        for first, cut, text, starts in windows.get(read["path"], ()):
            if start in starts:  # A first line cut at its own column begins there, not at column 1.
                offset = starts[start] + column - (cut if start == first else 1)
                if offset >= 0 and read["text"] and text.startswith(read["text"], offset):
                    return True
        return False

    replaced = [(latest if contained(excerpt) else later, page, place, excerpt) for later, page, place, excerpt in replaced]
    for page in observations:
        for index, read in enumerate(page["reads"]):
            if "text" in read and "origin" not in read and contained(read):
                page["reads"][index] = {"path": read["path"], "start": read["start"], "total_lines": read["total_lines"],
                                        "repeated": "This excerpt is in a later observation."}
                replaced.append((latest, page, index, read))
    return replaced


# Added to the instructions of every role that inspects.
SOURCE_MAP = """

An observation's source_map names, for a source file it delivered, other files and tests whose import lines name that
module, and where definitions start in a file you have only part of. It was found by text search: use it as a lead for
your next reads, not as proof that nothing else depends on the file."""
# Also added to theirs, except the reviewer, whose evidence is never given up.
RELEASE = """

Every call carries all the evidence inspected so far, so ask in one inspection for everything you already know you
need. When a file you read turns out not to bear on the request, name it in a later inspection, as
{"inspect":{"reads":[...],"release":["repo/relative"]}}: its text is no longer sent. You cannot rely on a released
file or cite it unless you read it again. Release nothing you may still need, and nothing you are unsure about.""" + looking.INSTRUCTION


def _release(observations, paths):
    """Take the text of these files out of the observations, naming each excerpt. (files, characters) taken out."""
    files, characters = set(), 0
    for page in observations:
        for index, read in enumerate(page["reads"]):
            if read["path"] in paths and ("text" in read or "repeated" in read):
                files.add(read["path"])
                characters += len(read.get("text", ""))
                page["reads"][index] = {
                    "path": read["path"], "start": read["start"], "total_lines": read["total_lines"],
                    "released": "You released this file. Read it again before you rely on it or cite it."}
    return files, characters


def _reapplicable(edits):
    """The edits that would still apply after they were applied once: an insertion next to text it keeps."""
    return {_digest([item["path"], item["old"], item["new"]]) for item in edits
            if item["old"] and item["old"] in item["new"]}


def _already_staged(state, tree, checkout):
    """Whether one edit would repeat an insertion an earlier batch made, for the candidate staged as tree.

    An insertion made in this candidate counts whatever later batches put next to it. One made in a candidate that
    could not be carried onto a newer base counts only where that base already reads as it would after the edit: it
    was not made here, and the implementer may still have to make it.
    """
    saved = state.get("staged_edits") or {}
    made, elsewhere = (set(saved.get(key, ())) for key in ("edits", "not_carried"))
    if saved.get("tree") != tree:
        made = set()

    def repeated(item):
        found = _reapplicable([item])
        if found & made:
            return True
        if not found & elsewhere:
            return False
        try:
            return item["new"] in decode(safe_file(checkout, item["path"]).read_bytes())
        except (Stop, OSError, UnicodeError):
            return False  # Not a file this edit could apply to: edit() refuses it with its own reason.
    return repeated


def has_candidate(state):
    """Whether a run ever staged something to look at. One that stopped before its first edit has no candidate."""
    return bool(state and (state.get("attempts") or any(state.get(name) for name in (
        "checkpoint", "test_review_tree", "candidate_tree", "commit", "rebased_from"))))


class Engine:
    def __init__(self, settings, model, runner=None, repository=GitRepo):
        self.cfg = settings
        self.model, self.reviewer = model, None  # reviewer: only for the review of a task whose selection names one.
        self.runner = runner if runner is not None else LocalRunner()
        self.repository = repository
        self.decisions = []
        self.baseline_tests = set()
        self.verification_assets = set()  # Existing files unittest discovery depends on, per run advanced.
        self.tests_only = False
        self.retirable = self.retired = frozenset()  # Existing tests RockFlow may, and did, retire with removed code.
        self.expectation_paths = set()  # Protected tests whose one pinned expectation a request contradicts, per run advanced.
        self.asking = False  # Whether this run asks what its tests should check (rockflow.behaviors), per run advanced.
        self.preview = False  # Whether the owner asked to see the expected behavior before any code, and did not yet.
        self.looking = None  # Files staged by hand that a pass only asks about: could a plan name them?
        self.unopenable = None  # A row of rockflow.behaviors -> why no answer opens the test it names, or "".
        self.confirmed = ()  # The behaviors confirmed for this project, as given to its planner.
        self.originals = frozenset()  # The files of the base, per run advanced.
        self.answered = frozenset()  # Existing tests a yes in this run opened.
        self.option_files = self.refused_files = frozenset()  # Files beyond a selected option, by the owner's yes or no.
        self.project_tests = frozenset()  # Existing tests a candidate may change (rockflow.evolution), per run advanced.
        self.collected = {}  # What each check collects on a tree, listed once for each pass over a run.
        self.derived_trees = {}  # The trees each accepted candidate's test changes are judged on, by (base, tree).
        self.selected_targets = None  # The targets of the item a candidate implements, set for each run advanced.
        self.reproduction_base = None  # The original's files when the run advanced is a reproduction, else None.
        self.checks = {check.name: check for check in settings.checks}
        self.check_ids = {name: f"check-{index}" for index, name in enumerate(self.checks, 1)}
        self.hidden_paths = tuple(path for c in settings.checks if c.visibility in ("contract-only", "hidden") for path in c.protected_paths)
        self.cfg.storage.mkdir(mode=0o700, parents=True, exist_ok=True)
        # Bind resumable state to the checked-out project and its configured policy.
        policy = asdict(settings)
        policy.pop("ask_about_tests")  # Whether RockFlow asks changes no permission, so it strands no recorded work.
        for permission in ("run_checks_after_yes", "review_before_first_run"):  # What was let run without one never counts with it.
            if not policy[permission]:
                policy.pop(permission)
        if not settings.local_read:
            policy.pop("local_read")
        if settings.budgets == Budgets():
            policy.pop("budgets")
        # Keep old run policy hashes valid when a project uses the original schema.
        for check in policy["checks"]:
            for field, default in (("purpose", ""), ("applies_when", ""), ("visibility", ""),
                                   ("regression_cases", ""), ("case_test_class", ""), ("literal_choices", ()), ("exclusive_group", ""),
                                   ("baseline", False), ("failure_report", ""), ("protect_baseline_tests", False),
                                   ("ui_probe", False), ("project_tests", ()), *SUITE_OPTIONS):
                if check[field] == default:
                    del check[field]
        # The built-in runner's api_types only declares which API types its runner accepts for a named model
        # (each run records the one it used), so declaring them changes no execution policy.
        # png_attachments likewise only declares what its runner accepts: a request without a screenshot is sent
        # exactly as before, and each run records whether one came with it.
        if settings.adapter == SUBPROCESS_ADAPTER:
            policy["model_options"].pop("api_types", None)
            policy["model_options"].pop(PNG_ATTACHMENTS, None)
            for option in (PNG_MAX_BYTES, MAX_SENT_BYTES, "limit_group"):
                policy["model_options"].pop(option, None)
        identity = json.dumps(policy, default=str, sort_keys=True)
        self.policy = sha256(identity.encode()).hexdigest()

        def recorded():
            """These settings with every allowed limit of corrections up to today's. The limit is how often RockFlow may try
            again, never what it may change, how that is checked or who approves it. Raising it therefore keeps recorded work
            open. Lowering it does not: a run could already have used more than is allowed now."""
            return {sha256(json.dumps(dict(policy, corrections=count), default=str, sort_keys=True).encode()).hexdigest()
                    for count in range(settings.corrections + 1)}

        self.same_policies, self.same_recovery = recorded(), set()
        # Only the built-in runner defines this option as an output budget.
        # A private adapter can assign different semantics to the same key.
        if settings.adapter == SUBPROCESS_ADAPTER:
            policy["model_options"].pop("max_output_tokens", None)
        # What earlier builds recorded as recovery_policy. Their runs keep exactly the allowance they had.
        self.same_recovery |= recorded()
        # The project's stable identity: its repository and run storage. Editing its base branch, checks or
        # scope keeps it, so its notes stay with it. It grants nothing: continuing recorded work still
        # requires the execution policy above, unchanged.
        self.identity = _digest({"repo": str(settings.repo), "storage": str(settings.storage)})
        self.context = {key: _digest({name: policy.get(name) for name in names})[:16]
                        for key, names, _ in CONTEXT_GROUPS}
        # Likewise the deadlines of the built-in adapters: how long a call may take, never what it is asked or how
        # its result is checked. A longer one is the remedy for a run stopped at a deadline, so it must not strand it.
        if settings.adapter in (SUBPROCESS_ADAPTER, CODEX_ADAPTER):
            for option in ("timeout", "role_timeouts"):
                policy["model_options"].pop(option, None)
        # And the stated context window, which only decides how much evidence one request carries.
        if settings.adapter == SUBPROCESS_ADAPTER:
            policy["model_options"].pop("context_window", None)
        self.recovery_policy = sha256(json.dumps(policy, default=str, sort_keys=True).encode()).hexdigest()
        self.same_recovery |= recorded()

    @contextmanager
    def using_model(self, selection):
        """Answer every role of one task with its selected model, then restore the project's adapter.

        The selection changes which model answers. It never removes a role: the reviewer is
        still a separate, fresh call that sees the actual diff and check evidence.
        """
        if not selection:
            yield
            return
        project_model = self.model
        reviewer = bind_reviewer(project_model, selection)  # Refused before anything is recorded, like the model itself.
        self.model, self.reviewer = bind_model(project_model, selection), reviewer
        try:
            yield
        finally:
            self.model, self.reviewer = project_model, None

    def matches_policy(self, state):
        return (state.get("policy") in self.same_policies or
                state.get("recovery_policy", state.get("policy")) in self.same_recovery)

    def changed_settings(self, state):
        """Why a record cannot continue under the current settings, in plain words. Empty when it can.

        Explanation only: whether work continues is still decided by matches_policy alone. A record
        written before execution_context existed can only say that the settings changed.
        """
        if self.matches_policy(state):
            return []
        recorded = state.get("execution_context")
        if not isinstance(recorded, dict):
            return ["the project settings"]
        return [label for key, _, label in CONTEXT_GROUPS if recorded.get(key) != self.context[key]] or [
            "the project settings"]

    def recorded_context(self):
        """Fields added to new run and conversation records: the identity and the per-group settings digests."""
        return {"project_identity": self.identity, "execution_context": dict(self.context),
                "check_settings": {check.name: dict(definition=_digest(_definition(check))[:16],
                                                    timeout=check.timeout, ui_probe=check.ui_probe)
                                   for check in self.cfg.checks}}

    def changed_checks(self, state):
        """What changed in the checks since a run was recorded, in plain words. Empty when it kept no such detail."""
        before = state.get("check_settings")
        if not isinstance(before, dict):
            return []
        after = self.recorded_context()["check_settings"]
        words = [f"{name} was added" for name in after if name not in before]
        words += [f"{name} was removed" for name in before if name not in after]
        for name in before:
            if name in after and before[name] != after[name]:
                parts = [word for key, word in (("definition", "its command or rules"), ("timeout", "its time limit"))
                         if before[name].get(key) != after[name][key]]
                words.append(f"{name} changed {' and '.join(parts) or 'its settings'}")
        return words

    # ------------------------------------------------------------------ a kept candidate, whatever became of its run
    def recorded_run(self, key):
        """A run of this project as it was recorded, also under earlier settings. For reading and recovery only.

        status() stays the one way to work with a run: it refuses other settings. Here only the project must be the
        same one, by its recorded identity; a run recorded before identities existed is told apart by the caller.
        """
        try:
            state = load(self.status_path(key))
        except FileNotFoundError as exc:
            raise Stop(f"Unknown run {key}") from exc
        if state.get("project_identity", self.identity) != self.identity:
            raise Stop("This run belongs to another repository or run storage, so nothing of it is carried over. "
                       "Export its patch from the project it was made in.", category="identity")
        return state

    def candidate_patch_bytes(self, key):
        """The exact patch of a run's candidate, whatever its status and the current settings are."""
        repo, directory = self.repository(self.cfg.repo), self._run_directory(key)
        commit = None if self.status_path(key).exists() else candidates.listed(repo).get(key)
        if commit:  # Its record is gone. What the repository keeps is still exact, with the base as first parent.
            return candidates.patch(repo, commit + "^", commit)
        return candidates.export(repo, directory, self.recorded_run(key))

    def candidate_report(self, key):
        """What of a run can still be used now: its source, and separately everything that was said about it.

        Read-only, and it grants nothing. Source and evidence are different things: a settings change can end what
        the checks, the review and the approvals said without touching the files they were about.
        """
        state, repo, directory = self.recorded_run(key), self.repository(self.cfg.repo), self._run_directory(key)
        found = candidates.find(repo, directory, state)
        if not found:
            raise Stop("This run has no candidate.")
        changed = self.changed_settings(state)
        details = self.changed_checks(state) if "the checks" in changed else []
        report = {"run": key, "status": state["status"], "created": state.get("created"), "request": state["request"],
                  "source": dict(found, recoverable=bool(found["sources"])), "settings_changed": changed,
                  "changed_checks": details, "evidence": self._evidence_states(state, found["tree"], changed),
                  "comparison": None, "changed_by_hand": False, "revalidation": {"possible": True, "reason": ""}}
        try:
            report["comparison"] = candidates.compare(repo, directory, state, repo.resolve(self.cfg.base))
        except (Stop, OSError) as exc:
            report["comparison"] = dict(status="unknown", message=candidates.COMPARED["unknown"] + " " + str(exc)[:300])
        try:
            report["changed_by_hand"] = self._revalidation(state, repo, directory)[1]["revalidated_from"]["changed_by_hand"]
        except (Stop, OSError, UnicodeError) as exc:
            report["revalidation"] = {"possible": False, "reason": str(exc)}
        return report

    @staticmethod
    def _evidence_states(state, tree, changed):
        """For each kind of evidence, whether the run holds one for this tree and whether it still counts.

        After any settings change none does: Accept refuses the run as a whole. why names the changes that bear on
        that kind; one without such a change is still not reused, because a run's evidence is only valid together.
        """
        # A tree can be passed over more than once, and a later pass can stop before it checks or reviews anything.
        passes = [a for a in reversed(state.get("attempts") or []) if a.get("tree") == tree]
        rows = next((a["checks"] for a in passes if a.get("checks")), [])
        review = next((a["review"] for a in passes if a.get("review")), {})
        passed = bool(rows) and all(row.get("code") == 0 and not row.get("error") for row in rows)
        approved = state.get("approved_test_tree") == tree or bool(state.get("approved_expectation"))
        held = (("verification", "Check results", "passed" if passed else "did not pass" if rows else ""),
                ("review", "Independent review", {"pass": "passed", "block": "blocked"}.get(
                    review.get("verdict"), "")),
                ("approval", "Your approvals", "not asked: a separate review cleared the first run" if approved and any(
                    row.get("tree") == tree and row.get("verdict") == "clear" for row in state.get("first_run_reviews") or ()) else
                 "given" if approved else ""),
                ("acceptance", "Permission to accept", "accepted" if state.get("acceptance") else
                 "ready" if state["status"] == "ready" else ""))
        found = []
        for key, label, value in held:
            because = [group for group in changed if key in INVALIDATED_BY.get(group, EVIDENCE)]
            counts = "none" if not value else "no longer valid" if because else "not reused" if changed else "valid"
            found.append(dict(kind=key, label=label, recorded=value, counts=counts, because=because if value else []))
        return found

    def _revalidation(self, state, repo, directory):
        """What a new verification cycle of a kept candidate starts from: (base, recovery, dropped). Raises when none
        can start, and writes nothing.

        Taken over is what was asked and proposed: the request, your answers, the plan, the exact source, and what a
        reviewer or a required test still demands of it. Check results, reviews that passed, approvals, proofs and
        the permission to accept are named as dropped and never copied.
        """
        if state.get("kind") == "analysis" or not has_candidate(state):
            raise Stop("This run has no candidate to check again.")
        if state.get("project_identity") != self.identity:
            raise Stop("This run was recorded before projects had an identity, so RockFlow cannot confirm that it "
                       "belongs to this repository. Export its patch and send the request again.", category="identity")
        if state.get("acceptance"):
            raise Stop("This candidate was already accepted.")
        if state["status"] == "abandoned":
            raise Stop("You abandoned this candidate. Its patch can still be exported.")
        if state.get("reproduction_request"):
            raise Stop(REPRODUCTION_DONE, category="evidence")
        if screenshots.attached(state):
            raise Stop(screenshots.NOT_KEPT, category="attachment")
        trigger = state.get("trigger") or {}
        if state["forced_checks"] or set(trigger) - {"retry_of", "prior_analysis"}:
            raise Stop("This candidate builds on an earlier unaccepted candidate or belongs to a repair or setup, so it "
                       "cannot be checked on its own. Export its patch, or send the request again.", category="unsupported")
        plan = state.get("plan")
        if not plan:
            raise Stop("This run recorded no plan for its candidate. Export its patch and send the request again.")
        open_question = bool(state.get("pending_test_conflicts"))
        if open_question and self.matches_policy(state):
            raise Stop("The reviewer's question about this candidate still waits for your answer. Answer it before the "
                       "candidate is checked again.")
        self._require_readable_sources(state)
        latest = next((a for a in reversed(state.get("attempts") or []) if a.get("tree") == state.get("checkpoint")
                       and a.get("review")), None)
        if open_question and latest:
            # It can no longer be answered under these settings, and it was a block. It goes along as one.
            state = dict(state, **{field: json.loads(json.dumps(state.get(field) or []))
                                   for field in ("blocked_trees", "blocking_findings")})
            self._remember_findings(state, latest)
        by_hand = self._changed_by_hand(repo, state)
        if by_hand:
            # The operator's own version, as Continue would check it. No review or correction was about this one.
            tree, paths = by_hand, repo.names("diff", "--name-only", "--no-renames", "-z", state["base"], by_hand)
        else:
            found = candidates.restore(repo, directory, state)
            tree, paths = found["tree"], found["paths"]
        target = repo.resolve(self.cfg.base)
        if target != state["base"] and not self._typed(state):
            apart = self._option_apart(repo, state, target, paths)
            if apart:
                raise Stop("The target moved since the answer this option came from was given, and " + apart + ". Refresh that answer and "
                           "choose the option again; this candidate's patch can still be exported.", category="target_moved")
        outside = [p for p in paths if not scoped(p, self.cfg.write) or not scoped(p, self.cfg.read)
                   or p in self.cfg.local_read]
        if outside:
            raise Stop("The current settings no longer let RockFlow change " + ", ".join(outside[:8]) + ". Nothing was "
                       "started. Export the candidate's patch, or send a request within the current scope.", category="policy")
        plan = dict(plan, checks=[name for name in plan["checks"] if name in self.checks],
                    paths=[p for p in plan["paths"] if p in paths or (
                        scoped(p, self.cfg.write) and scoped(p, self.cfg.read) and p not in self.cfg.local_read)])
        owed = {key: value for key, value in (state.get("feedback") or {}).items() if key not in self.CHECK_FEEDBACK}
        blocked = tree in (state.get("blocked_trees") or ())
        # A candidate the review blocked, or one still being written, is not passed as it stands: its open work comes
        # first, as it would without a settings change. Every other one goes straight to the checks.
        verify = bool(by_hand or state["status"] == "ready" or (state.get("verify_checkpoint") and not open_question)
                      or not (blocked or owed))
        recovery = {field: json.loads(json.dumps(state[field])) for field in (
            "plan_history", "plan_revised", "plan_additions", "unapplied_plan", "blocking_findings", "required_literal_cases", "required_tests",
            "confirmed_behaviors", "refused_files") if field in state}
        # What was agreed to go without is asked again: it may be possible now. A command the settings no longer allow is no command.
        if plan.get("runs"):
            files = repo.entries(target)
            plan["runs"] = [plan_runs.permitted(row, self.cfg, files) for row in plan["runs"]]
        recovery["plan"] = self._with_reasons(plan, state)
        if owed and not verify:
            recovery["feedback"] = owed
        dropped = sorted(field for field in (*self.CANDIDATE_GRANTS, "baseline_checks", "original_checks", "proof_of_fix",
                                             "regression_coverage", "manual_preview", "intentional_tests", "commit")
                         if state.get(field))
        if target != state["base"]:
            recovery["rebased_from"] = dict(run=state["id"], base=state["base"], tree=tree, verify=verify, blocked=blocked)
        else:
            recovery.update(checkpoint=tree, verify_checkpoint=verify)
            if state.get("staged_edits", {}).get("tree") == tree:
                recovery["staged_edits"] = state["staged_edits"]
            if blocked:
                recovery["blocked_trees"] = [tree]
        recovery["revalidated_from"] = dict(run=state["id"], base=state["base"], tree=tree, dropped=dropped,
                                            changed_by_hand=bool(by_hand),
                                            settings_changed=self.changed_settings(state),
                                            changed_checks=self.changed_checks(state))
        return target, recovery

    def _option_apart(self, repo, state, target, paths):
        """Why a change that came from a chosen option does not hold on target, "" when it does: neither a file of the change or of the
        option nor a file its findings rest on differs there, and the answer it was chosen from is still the published one.

        Only what was asked and proposed is then carried over. Every check, approval and review is made again."""
        prior = (state.get("trigger") or {}).get("prior_analysis") or {}
        self._usable(prior)
        chosen = prior.get("selected_item")
        if not chosen:
            return "it was made from an answer without one chosen option of this project"
        try:
            published = contract.checked(self.recorded_run(chosen["run"]))
            item = contract.resolve(published, chosen["binding"])
            findings = contract.linked(published, item)
            same = published["source_commit"] == chosen["source_commit"] and findings == chosen["linked_findings"]
        except (Stop, OSError, ValueError, LookupError, TypeError) as exc:
            return "that answer can no longer be read as it was: " + str(exc)[:300].rstrip(". ")
        if not same:
            return "that answer is no longer the one the option was chosen from"
        moved = {path for commit in {chosen["source_commit"], state["base"]}
                 for path in repo.names("diff", "--name-only", "--no-renames", "-z", commit, target)}
        rests = {path for finding in findings for path in finding["evidence"]}
        if not rests or not rests <= set(repo.entries(chosen["source_commit"])):
            return "its findings rest on something outside the project's commits, which cannot be compared"
        own = sorted(moved & {*paths, *(row["path"] for row in chosen["item"]["targets"])})
        if own:
            return "it changed files of this change there: " + ", ".join(own[:8])
        changed = sorted(moved & rests)
        return "this option rests on " + ", ".join(changed[:8]) + ", which changed there" if changed else ""

    def _require_readable_sources(self, state):
        """Refuse when the plan or the chosen option was made from a file the current settings no longer let a model read.

        Both are text a model wrote after reading, and both go to the implementer and the reviewer of the new run.
        """
        if self.matches_policy(state):
            return
        keys, seen, read = [state["id"]], set(), set()
        prior = ((state.get("trigger") or {}).get("prior_analysis") or {}).get("run_id")
        keys += [prior] if prior else []
        while keys:
            key = keys.pop()
            if key in seen:
                continue
            seen.add(key)
            try:
                directory = self._run_directory(key)
                run = load(directory / "run.json")
                with (directory / "events.jsonl").open(encoding="utf-8") as stream:
                    for line in stream:
                        if '"inspection"' in line:
                            event = json.loads(line)
                            read.update(event.get("files", ()) if event.get("stage") == "inspection" else ())
            except (Stop, OSError, ValueError) as exc:
                raise Stop("What this candidate's plan was made from can no longer be read, so it cannot be compared with "
                           "the current read scope. Export its patch, or send the request again.", category="policy") from exc
            for earlier in ((run.get("trigger") or {}).get("retry_of"), run.get("retry_of")):
                if isinstance(earlier, str):
                    keys.append(earlier)
        outside = sorted(p for p in read if not (scoped(p, self.cfg.read) or p in self.cfg.local_read) or p in self.hidden_paths)
        if outside:
            raise Stop("This candidate was planned from files the current settings no longer let a model read: "
                       + ", ".join(outside[:8]) + ". Nothing was started. Export its patch, or send the request again.",
                       category="policy")

    def _changed_by_hand(self, repo, state):
        """The tree the operator staged in a stopped run's kept checkout, or None. Raises when it is no candidate."""
        if not state.get("plan"):
            return None
        if state["status"] in ("ready", "finalizing"):
            if Path(state["checkout"]).is_dir() and repo.output("status", "--porcelain", cwd=state["checkout"], ok=(0, 128)):
                raise Stop("The checkout of this reviewed candidate was changed by hand afterwards, and those changes are "
                           f"not part of it: {state['checkout']}. Undo or move them, or export the candidate's patch.")
            return None
        return self._staged_by_hand(repo, state, candidates.recorded_tree(state))

    def candidate_can_be_revalidated(self, key):
        """Raise with the reason when a run's candidate cannot be checked again under the current settings."""
        self._revalidation(self.recorded_run(key), self.repository(self.cfg.repo), self._run_directory(key))

    def kept_candidates(self):
        """Every candidate of this project that can still be named, newest first, also without its run's record."""
        repo, rows = self.repository(self.cfg.repo), []
        kept = candidates.listed(repo)
        runs = self.cfg.storage / "runs"
        for path in sorted(runs.glob("*/run.json"), reverse=True) if runs.is_dir() else ():
            try:
                state = self.recorded_run(path.parent.name)
                found = candidates.find(repo, path.parent, state) if state.get("kind") != "analysis" else None
            except (Stop, OSError, ValueError, KeyError, TypeError):
                continue  # Not a readable run of this project. Its kept commit, if any, is listed below.
            kept.pop(path.parent.name, None)
            if found:
                rows.append(dict(run=path.parent.name, status=state["status"], created=state.get("created", ""),
                                 request=state.get("request", ""), base=found["base"], tree=found["tree"],
                                 paths=found["paths"], recoverable=bool(found["sources"]), problems=found["problems"],
                                 settings_changed=self.changed_settings(state), accepted=bool(state.get("acceptance"))))
        for key, commit in sorted(kept.items(), reverse=True):
            # A repository can serve more than one registration, so this names what Git keeps and claims no more.
            rows.append(dict(run=key, status="no_record", created="", request="", commit=commit, recoverable=True,
                             tree=repo.head(commit + "^{tree}"), base=repo.head(commit + "^"), problems=[], paths=[],
                             settings_changed=[], accepted=False))
        return rows

    # Feedback that only repeats what a check run showed. Under other settings it is not known to be true.
    CHECK_FEEDBACK = ("failed_checks", "missing_required_tests", "regression_evidence", "failed_command", "command_output")

    def revalidate(self, key, *, new_key=None):
        """Check a kept candidate again, from the beginning, under the project's current settings and target.

        A new run holds the exact same source and starts with no evidence at all: the current protections and checks
        decide, a fresh independent review reads it, and every approval is asked for again. The implementer is asked
        only when work was still open. The earlier run is read and never changed, and nothing is applied to the target.
        """
        directory = self._run_directory(key)
        if not directory.is_dir():
            raise Stop(f"Unknown run {key}")
        with lock(directory / "run.lock"):
            state = self.recorded_run(key)
            base, recovery = self._revalidation(state, self.repository(self.cfg.repo), directory)
            selection = state.get("model_selection")
            if selection:
                try:
                    bind_model(self.model, selection)
                except Stop:  # The model it used is not available through the current connection. The project's is.
                    recovery["revalidated_from"]["model_not_available"] = selection.get("name", "")
                    selection = None
            if selection and "reviewer" in selection:
                try:
                    bind_reviewer(self.model, selection)
                except Stop:  # Likewise only the reviewer. The model that made the change reviews it, in a call of its own.
                    recovery["revalidated_from"]["reviewer_not_available"] = selection["reviewer"]["name"]
                    selection = {key: value for key, value in selection.items() if key != "reviewer"}
            # A decision to keep a test that preserves a defect was an approval of that one review's finding.
            answers = [row for row in state["answers"] if not (KEEP_CHARACTERIZATION in row["question"]
                       and row["answer"].strip().casefold() == "keep characterization")]
            return self._start(state["request"], base, key=new_key, forced=(), answers=answers,
                               trigger={**(state.get("trigger") or {}), "retry_of": key}, recovery=recovery,
                               selection=selection)

    def _explorer(self, repo, record, request, **revision):
        return Explorer(repo, record, self.cfg.read, request, excluded=self.hidden_paths,
                        local_read=self.cfg.local_read, **revision)

    # Seconds waited before the first and the later automatic retries of a call the provider itself reported as
    # temporarily unavailable. A failure without a reported cause is retried at once. A call stopped at the adapter's
    # own deadline is not retried: the request, with every page inspected so far, would be the same.
    # A longer wait the provider states is kept to, up to automatic_wait_seconds (rockflow.capacity), and so is the one of a
    # rate limit. Beyond that, or when a rate limit states none, the run stops with its work kept and says when to go on.
    # These numbers are RockFlow's own choice, not a provider's rule.
    RETRY_WAITS = (2, 5)
    pause = staticmethod(pause)

    def _model_source(self, model, role, chosen):
        """What a provider's stated wait holds for: the connection and the model, not the project or the name in Settings."""
        return limit_source(model, role, self.cfg.adapter, self.cfg.model_options, chosen.get("deployment"))

    @staticmethod
    def _asked_to_wait(reported):
        """The whole seconds until the time the provider stated, as the adapter read it, never rounded down. None without one."""
        try:
            return max(0, math.ceil((datetime.fromisoformat(reported["retry_at"]) - datetime.now(timezone.utc)).total_seconds()))
        except (KeyError, TypeError, ValueError, OverflowError):
            return None

    @staticmethod
    def check_retry_time(state):
        retry_at = state.get("retry_at")
        if retry_at and datetime.fromisoformat(retry_at) > datetime.now(timezone.utc):
            raise Stop(("The model provider asked to wait" if state.get("failure_category") == "temporary_failure" else
                        "Provider rate limit") + f": resume after {retry_at}", category="rate_limit")

    def _ask(self, role, context, explorer, record, validate, *, inspect=False, suffix="", attempts=None, prompt=None,
             review_tree=None, correction_base=None, evidence_read=None, attachments=None, repair=None, carried=(), look=None):
        """suffix is engine-owned guidance appended to the role's system prompt. The context is never changed by it.
        prompt replaces the role's own instructions: a contract analysis is asked for the contract's reply.

        attachments is the one screenshot of a screenshot request, given to the adapter beside each call of this
        request and never placed in the context. Only an adapter that declares png_attachments is handed one.

        attempts caps the calls of this one request below the role's budget. With 1 the request is a single
        call: a reply that cannot be used, or a temporary failure, ends it and is not tried again.

        repair(value) names the fields of a reply that validate refused when they are its only problems (see
        rockflow.items.repairable), else None. Such a reply gets one field repair in place of the whole-reply
        correction it would otherwise get: one call that asks only for those fields, merged into the reply, which is
        then validated again in full. It is made only where that correction would be, within the same call budgets,
        once per request, and once more when text that was only too long came back shorter but still too long.
        A repair that does not give a valid reply ends the request, unless the fields were only too long and
        repair.keep(fields) lets the text stand as the model first wrote it.

        carried is the observations a recovered request starts from, read again just now by the caller. A request
        that meets the adapter's deadline raises LocalDeadline with .inspections: what it had inspected itself.
        """
        self.check_retry_time(record.state)
        model = self.reviewer if role == "review" and self.reviewer is not None else self.model
        record.state.pop("retry_at", None)  # It is over.
        if attachments and not accepts_png(model):
            raise Stop(screenshots.UNSUPPORTED, category="attachment")
        budgets = self.cfg.budgets
        # What one request may carry: the configured budget, or less where the model's stated window has less room beside
        # its answer. Decided before anything is sent, so a request known not to fit is never dispatched.
        instructions = COMMON + (prompt or ROLES[role]) + SOURCE_MAP + RELEASE + suffix
        room = min(budgets.context_bytes, input_capacity(model, role, len(instructions.encode("utf-8")))
                   or CONTEXT_BYTES_UNSTATED)
        sendable = sent_room(model, instructions, attachments or ())  # As text inside the request, where it is longer.
        memory_room = room if sendable is None else min(room, sendable)  # What is only useful gives way first.

        def left(payload):
            """How many bytes this payload may still grow, below 0 when it is too large already."""
            written = json.dumps(payload, ensure_ascii=True)
            rest = room - len(written)
            if sendable is not None:
                inside = sendable - len(json.dumps(written))
                rest = min(rest, inside if inside < 0 else inside // 4)  # A character takes at most four there.
            return rest

        observations = list(carried)
        # What was asked for and delivered, never its text. What the engine asked for itself is delivered too.
        completed = {"reads": list(explorer.supplied_reads) if carried and explorer is not None else [], "searches": []}
        # A changed file has to be read again whole or by the model itself. A part of one supplied by the caller is neither.
        supplied = {}
        for page in carried:
            for read in page["reads"]:
                if read["path"] in context.get("read_before_answering", ()) and "text" in read and (read["excerpt_truncated"] or read["start"] > 1 or "column" in read):
                    supplied.setdefault(id(page), set()).add(read["path"])
                if context.get("patch_requires_read") and "text" in read and (read["excerpt_truncated"] or read["start"] > 1 or "column" in read):
                    supplied.setdefault(id(page), set()).add(read["path"])  # The change can lie outside that part.
        replaced = []  # (observation, page, place, excerpt): the page's excerpt is not sent while the observation is.
        sent = {}  # Excerpts an earlier call of this request carried.
        dropped = {}  # Excerpts left out for space, until they are delivered again.
        dependency = None
        requests = {}  # Each inspection made, and the page it gave: only a page still sent need not be asked for again.
        inspections = 0
        released = set()  # Files whose text the model gave up, until they are read again.
        releases = explorer is not None and role != "review"
        advertised = set()
        continuation = {}
        omitted = 0
        delivered_paths = {*context.get("candidate_patch_paths", ()), *(context.get("candidate_diff_holds") or {}).get("files", ())}
        reads = set()  # Files read in this role, as opposed to files a search only matched.
        refused = set()  # Files a read was asked for and the engine could not deliver at all (too large, not text).
        patch_requires_read = context.get("patch_requires_read", False)
        delivered_source = bool(delivered_paths) and not patch_requires_read
        error = ""
        invalid = 0
        failed_replies, output_limits = set(), 0  # Consecutive invalid replies: identical ones cannot succeed.
        failed_errors = set()  # The same refusal after its correction: asking again would repeat the same call.
        # The field repair of this request: (reply, fields, whether it is the second) until asked, and the reply it began with.
        field_repair, repair_spent, unrepaired = None, False, None

        def in_full(value, fields):
            """The reply with this text, which is only too long, shown whole, or None. unrepaired is the same reply before its repairs."""
            keep = getattr(repair, "keep", None)
            whole = contract.in_full(value, unrepaired or value, fields) if keep else None
            if whole is None:
                return None
            keep(fields)
            names = [{key: field[key] for key in ("field", "limit", "problems", "characters") if key in field} for field in fields]
            record.state["field_repair"] = {"role": role, "fields": names, "outcome": "kept_in_full"}
            record.note("field_repair_kept", role=role, fields=names)
            return whole

        review_mode = record.state.get("review_preset") is not None
        notes = {} if review_mode else {k: v[-6:] for k, v in read_notes(self).items() if v}
        while sum(len(json.dumps(v)) for v in notes.values()) > min(6000, memory_room // 8):
            field = max(notes, key=lambda k: len(json.dumps(notes[k])))
            notes[field].pop(0)
            if not notes[field]:
                del notes[field]
        temporary_left = budgets.temporary_retries
        temporary_tries, retry_wait, planned, stated = 0, 0, None, False
        limit = min(attempts, budgets.calls_per_role) if attempts else budgets.calls_per_role
        for call in range(1, limit + 1):
            if retry_wait:
                # Only the failed call is sent again, after a short bounded wait. Nothing already done is repeated.
                began, waiting = time.monotonic(), self._waiting(record, role)
                if stated:
                    waiting("provider_wait")
                try:
                    self.pause(retry_wait)
                finally:  # A stop can end the wait early, and then nothing is sent again.
                    planned["waited_seconds"] = round(time.monotonic() - began, 3)
                if stated:
                    waiting(None)
                retry_wait = 0
            run_calls = record.state.get("model_calls", 0)
            # A resume the operator asked for starts its own bounded count, as the retry run it replaces did.
            spent = run_calls - (record.state.get("resume") or {}).get("model_calls", 0)
            if spent >= budgets.calls_per_run:
                raise Stop(f"{role} reached the run model call limit", category="budget")
            progress = {
                "calls_remaining": min(limit - call, budgets.calls_per_run - spent - 1),
                "inspections_remaining": budgets.inspections_per_role - inspections,
                "omitted_observations": omitted,
            }
            if dependency:
                progress["check_proposed_change"] = dependency
                progress["decision"] = ("Does the requested implementation already provide the proposed behavior? "
                                        "If so, return a discuss_or_clarify item explaining why to keep the current behavior. "
                                        "Cite the exact path from each read. A report still needs at least one item.")
            if field_repair:
                # A field repair asks only for the named fields, beside the findings they belong to. Neither
                # the report's context nor a whole report is sent or asked for again.
                payload = contract.repair_request(*field_repair)
            else:
                memory = [] if review_mode else list(self.decisions)
                while memory and len(json.dumps(memory, ensure_ascii=True)) > memory_room // 4:
                    memory.pop(0)
                payload = {"project_decisions": memory, **context, "observations": observations, "inspection_progress": progress}
                if notes:
                    payload["project_notes"] = notes
                if error:
                    payload["response_error"] = error
                if continuation:
                    payload["inspection_continuation"] = continuation
                prior_omitted, present, left_out = omitted, _delivered(observations), 0
                while len(observations) > 1 and left(payload) < 0:
                    # The oldest goes first, except that what the request is known to rest on goes last.
                    oldest = next((index for index, page in enumerate(observations[:-1])
                                   if not any(page is kept for kept in explorer.supplied)), 0)
                    page = observations.pop(oldest)
                    for later, earlier, place, excerpt in replaced:
                        if later is page:  # Only this one held it: it is sent in its own place again.
                            earlier["reads"][place] = excerpt
                    replaced = [row for row in replaced if row[0] is not page]
                    left_out += sum(len(read.get("text", "")) for read in page["reads"])
                    explorer.described -= set(page.get("source_map", ()))
                    omitted += 1
                if observations and left(payload) < 0:
                    if dependency:
                        return validate(contract.missing_dependency(dependency, "The requested source exceeded the context budget."))
                    left_out += sum(len(read.get("text", "")) for page in observations for read in page["reads"])
                    observations.clear()
                    omitted += 1
                    payload["response_error"] = (
                        "The latest inspection page exceeded the context budget. Request fewer items or a smaller read window."
                    )
                progress["omitted_observations"] = omitted
                dropped = _still_missing({**dropped, **present}, _delivered(observations))
                if dropped:  # Named, so nothing the model relied on goes missing silently.
                    _name_omitted(progress, dropped, left(payload))
                if omitted != prior_omitted:
                    record.note("context_compacted", role=role, omitted_observations=omitted, reason="context_limit",
                                pages=omitted - prior_omitted, characters=left_out, limit_bytes=room)
                if left(payload) < 0:
                    raise Stop(
                        f"{role} exceeded the source context limit with required evidence. " + (
                            "The attached screenshot leaves too little room in the largest request this model connection takes: attach a "
                            "smaller one. " if attachments and sendable is not None and len(json.dumps(json.dumps(payload))) > sendable else "") +
                        "Split the task or adjust the configured context budget within the model's limits.",
                        category="budget",
                    )
            record.state["model_calls"] = run_calls + 1
            if role == "review" and record.state.get("checkpoint"):
                record.state["verify_checkpoint"] = True
            for page in observations:
                read_paths = {item["path"] for item in page["reads"] if "text" in item}
                delivered_paths.update(read_paths)
                reads.update(read_paths - supplied.get(id(page), set()))
                released -= read_paths
                refused.update(item["path"] for item in page["reads"] if "error" in item and "total_lines" not in item)
                if context.get("candidate_patch_paths"):
                    own = read_paths - supplied.get(id(page), set()) if patch_requires_read else read_paths
                    if own.intersection(context["candidate_patch_paths"]):
                        delivered_source = True
                else:
                    for matches in page["matches"].values():
                        delivered_paths.update(item["path"] for item in matches)
                    delivered_source = bool(delivered_paths)
            if released:  # Given up: neither cited nor counted as read until it is read again.
                patched = set(context.get("candidate_patch_paths", ()))
                reads -= released
                delivered_paths -= released if patch_requires_read else released - patched  # The patch itself stays.
                delivered_source = bool(reads & patched if patch_requires_read else delivered_paths)
            if explorer is not None:
                explorer.delivered_paths = delivered_paths
                explorer.read_paths = reads
                explorer.refused_paths = refused - reads
                explorer.windows, explorer.searches = completed["reads"], completed["searches"]
            system = contract.REPAIR_PROMPT if field_repair else COMMON + "\n\n" + (prompt or ROLES[role]) + (
                SOURCE_MAP if explorer is not None else "") + (RELEASE if releases else "") + suffix
            review_call = None
            if role == "review":
                review_call = review_input(run_calls + 1, system, payload, review_tree, correction_base)
                record.state.setdefault("review_calls", []).append(review_call)
            # The suffix is outside the context budget, so its size is recorded whenever one is sent.
            images = attachments if not field_repair else None  # A field repair needs no screenshot.
            # Numbers only: how far inspection has grown the context, and where this call stands in the request (its
            # call number, the temporary-failure retry and the correction it is, and the candidate attempt it serves).
            pages = payload.get("observations") or []
            # Of the source text in this request, how much this request sent before. A call remembers nothing, so evidence
            # still in use is sent again; this shows how much of a request that is.
            carrying = _delivered(pages)
            again = sum(size[1] for key, size in carrying.items() if sent.get(key) == size)
            sent.update(carrying)
            attempt = record.state.get("attempts")
            attempt = len(attempt) + (role == "implement") if role in ("implement", "review") and isinstance(attempt, list) else 0
            sent_bytes = len(json.dumps(payload, ensure_ascii=True))
            record.note("model_call", role=role, adapter=model.label, context_bytes=sent_bytes,
                        observation_pages=len(pages), observation_bytes=len(json.dumps(pages, ensure_ascii=True)) if pages else 0,
                        instruction_bytes=len(system.encode("utf-8")), source_characters=sum(size[1] for size in carrying.values()),
                        source_characters_again=again, request_call=call, retry=temporary_tries, correction=invalid, **({"attempt": attempt} if attempt else {}),
                        **({"suffix_bytes": len(suffix.encode("utf-8"))} if suffix and not field_repair else {}),
                        **({"attachments": len(images)} if images else {}),  # A count, never the image.
                        **({"field_repair": len(field_repair[1])} if field_repair else {}))
            record.state.pop("model_diagnostic", None)
            chosen = record.state.get("model_selection") or {}
            sending = chosen.get("reviewer") or chosen if role == "review" else chosen
            source = self._model_source(model, role, sending)
            if review_call is not None and "reviewer" in chosen:
                review_call["model"] = chosen["reviewer"]["name"]
            started, unanswered = time.monotonic(), False
            try:
                with SHARED.model(len(system.encode("utf-8")) + sent_bytes, self._waiting(record, role),
                                  source, sending.get("name")) as place:
                    started = time.monotonic()  # Waiting for a place is no part of the call.
                    if planned:
                        planned["outcome"], planned = "retried", None
                    # Every other call keeps the three-argument form every adapter has always been given.
                    reply = (model.complete(role, system, payload, attachments=images) if images
                             else model.complete(role, system, payload))
                    last = getattr(model, "last_call", None) or {}
                    SHARED.reported(source, last.get("reported_limits"))
                    counts, _ = usage_counts(last.get("usage"))
                    tokens = counts.get("total_tokens") or (
                        counts["input_tokens"] + counts["output_tokens"] if {"input_tokens", "output_tokens"} <= set(counts) else 0)
                    if tokens:  # Nothing, half a report or a zero says nothing of what was used: the estimate stands.
                        place.used(tokens)
                used_reply(model)
            except Stop as exc:
                # What the adapter itself identified, as typed facts. Its message is kept out of the retry record.
                reported = getattr(model, "last_call", None)
                reported = reported if isinstance(reported, dict) else {}
                longest = SHARED.limit("automatic_wait_seconds")
                asked = self._asked_to_wait(reported)
                # A rate limit is sat out only when the provider said for how long, that is short, and a retry is left.
                limited = (exc.category == reported.get("category") == "rate_limit" and asked is not None and asked <= longest
                           and temporary_left and progress["calls_remaining"])
                passing = isinstance(exc, TemporaryFailure) or limited
                # A repair that asked only for a shorter wording: the finished answer is shown as it is, not lost with this call.
                shown = bool(field_repair and (passing or exc.category in ("rate_limit", "model"))
                             and contract.in_full(field_repair[0], unrepaired, field_repair[1]))
                if not (passing or shown):
                    if review_call is not None:
                        review_call["result"] = "adapter error"
                    record.note("model_failed", role=role, category=exc.category, error=str(exc))
                    raise
                if review_call is not None:
                    review_call["result"] = "temporary failure"
                cause = "rate_limit" if limited or exc.category == "rate_limit" else reported.get("category") if reported.get("category") in TEMPORARY_STATES else "temporary_failure"
                local_deadline = cause == "timeout"
                will_retry = bool(passing and temporary_left and progress["calls_remaining"]) and not local_deadline
                temporary_tries += 1
                asked = asked if cause in ("provider_unavailable", "rate_limit") and asked else 0
                later = asked > longest
                will_retry = will_retry and not later
                if later:
                    record.state["retry_at"] = reported["retry_at"]
                if will_retry and cause in ("provider_unavailable", "rate_limit"):
                    stated = bool(asked)
                    if asked:
                        SHARED.hold(source, asked)
                    retry_wait = max(asked, self.RETRY_WAITS[min(temporary_tries, len(self.RETRY_WAITS)) - 1])
                row = dict(role=role, call=run_calls + 1, attempt=temporary_tries, cause=cause,
                           outcome="planned" if will_retry else "deadline" if local_deadline else "later" if later else
                           "exhausted" if not temporary_left else "budget",
                           retries=budgets.temporary_retries - temporary_left, limit=budgets.temporary_retries)
                if type(reported.get("status_code")) is int and cause != "temporary_failure":
                    row["status_code"] = reported["status_code"]
                if retry_wait:
                    row["wait_seconds"] = retry_wait
                # Measured here, whatever the adapter reports. A timeout is the adapter's own deadline, which it
                # names when it knows it; provider_unavailable is a failure the provider or runner reported. Typed
                # facts only: nothing is read from the adapter's message.
                timing = {"elapsed_seconds": round(time.monotonic() - started, 3),
                          "stopped_by": {"timeout": "local_deadline", "provider_unavailable": "provider_reported",
                                         "rate_limit": "provider_reported"}.get(
                              cause, "not_reported")}
                deadline = reported.get("deadline_seconds")
                if cause == "timeout" and type(deadline) in (int, float) and 0 < deadline <= 86400:
                    timing["deadline_seconds"] = deadline
                row.update(timing)
                record.state["model_retries"] = (record.state.get("model_retries") or [])[-23:] + [row]
                record.note("temporary_failure", role=role, operation="model", error=str(exc), will_retry=will_retry,
                            attempt=temporary_tries, cause=cause, **({"wait_seconds": retry_wait} if retry_wait else {}),
                            **timing)
                if not will_retry and shown:
                    reply, temporary_tries, planned, unanswered = "", 0, None, True
                elif local_deadline:
                    stopped = LocalDeadline(str(exc))
                    stopped.inspections = dict(completed, **{key: timing[key] for key in ("deadline_seconds",) if key in timing})
                    raise stopped from exc
                elif later:
                    raise TemporaryFailure(f"{exc} The provider asked to wait until {reported['retry_at']}, so nothing was sent again. "
                                           "The work so far is kept; use Continue after that time") from exc
                elif not will_retry:
                    raise
                else:
                    temporary_left -= 1
                    planned = row  # Until the request really goes out again.
                    continue
            except Exception as exc:
                if review_call is not None:
                    review_call["result"] = "adapter error"
                raise Stop(f"{role} model adapter failed ({type(exc).__name__})", category="model") from exc
            finally:
                metadata = getattr(model, "last_call", None)
                if isinstance(metadata, dict):
                    counts, _ = usage_counts(metadata.get("usage"))
                    if counts:
                        totals = record.state.setdefault("token_usage", {})
                        for key, count in counts.items():
                            totals[key] = totals.get(key, 0) + count
                    if metadata.get("retry_at") and metadata.get("category") == "rate_limit" and not retry_wait:
                        record.state["retry_at"] = metadata["retry_at"]
                    record.note("model_transport", **metadata)
                    if metadata.get("category") and metadata["category"] != "ok":
                        record.state["model_diagnostic"] = {**metadata, "role": role}
            if unanswered:  # The answer is there: nothing of it waits for this call.
                record.state.pop("retry_at", None)
                record.state.pop("model_diagnostic", None)
            if temporary_tries:
                # The retried call came back. Recorded so the diagnostics show how the earlier failures ended.
                record.state["model_retries"] = (record.state.get("model_retries") or [])[-23:] + [dict(
                    role=role, call=run_calls + 1, outcome="recovered", retries=temporary_tries)]
                record.note("temporary_recovered", role=role, retries=temporary_tries)
                temporary_tries = 0
            continuation = {}
            repairing, field_repair = field_repair, None  # The repair call came back.
            value, repair_fields = None, None
            if not repairing:  # A new reply: nothing of an earlier one stands for its text.
                unrepaired = None
                if hasattr(repair, "keep"):
                    repair.keep(())
            try:
                longest = getattr(model, "response_limit", 200000)
                try:
                    try:
                        value = model_object(reply, allow_fence=not getattr(model, "normalizes_json_fence", False), max_chars=longest)
                    except Stop:
                        alone = unwrapped(reply, strict=role == "review") if isinstance(reply, str) and len(reply) <= longest else None
                        if alone is None:
                            raise
                        value = model_object(alone, max_chars=longest)  # Read and validated like any other reply.
                        record.note("reply_unwrapped", role=role, characters=len(reply) - len(alone))
                    if repairing:
                        # Exactly the named fields, merged into the reply as it was. The whole is validated below.
                        value = contract.repaired(*repairing[:2], value)
                except Stop as exc:
                    value = in_full(*repairing[:2]) if repairing else None  # Nothing of a reply that is not a repair is used.
                    if value is None:
                        raise
                    record.note("invalid_response", role=role, error=str(exc), category=exc.category)
                    repairing = None
                automatic_read = None
                if "inspect" not in value:
                    if inspect and not delivered_source:
                        raise Stop("Inspect relevant source before completing this role")
                    if role == "review":
                        adapter_verdict = value.get("verdict")
                    try:
                        validated = validate(value)
                    except Stop:
                        if role == "review" and context.get("blocking_findings"):
                            record.state["verify_checkpoint"] = False
                        fields = repair(value) if repair is not None else None
                        short = bool(fields) and all(field["problems"] == ["too_long"] for field in fields)
                        again = bool(repairing) and not repairing[2] and short and value != repairing[0]
                        first = not repair_spent and invalid + 1 < budgets.invalid_responses
                        whole = None
                        if repairing and not short:
                            whole = in_full(*repairing[:2])  # The repair made it worse: the text as it was.
                        elif short and not ((first or again) and progress["calls_remaining"]
                                            and left(contract.repair_request(value, fields, again)) >= 0):
                            whole = in_full(value, fields)
                        if whole is None:
                            repair_fields = fields if fields and (again or not repair_spent) else None
                            raise
                        value, repairing = whole, None
                        validated = validate(value)
                    if repairing:
                        record.state["field_repair"]["outcome"] = "repaired"
                    # Valid, but it asks for what could still be looked up. It goes back once, as no invalid reply, and only when an
                    # inspection, its call and one for the answer are left. Otherwise it is asked as it is.
                    if (look and not record.state.get("sent_to_look") and progress["calls_remaining"] >= (1 if explorer is None else 2)
                            and (explorer is None or progress["inspections_remaining"]) and (again := look(validated))):
                        record.state["sent_to_look"], error = True, again
                        record.note("sent_to_look", role=role)
                        continue
                    if evidence_read:
                        missing = evidence_read(validated, observations)
                        if missing:
                            automatic_read = dependency = missing
                            if missing["path"] in refused:
                                return validate(contract.missing_dependency(missing, "The decisive source was unavailable."))
                            value = {"inspect": contract.helper_inspection(missing, observations)}
                            record.note("analysis_evidence_read", **missing)
                if "inspect" in value:
                    if explorer is None:
                        raise Stop("This role has no inspection tools")
                    object_keys(value, ("inspect",))
                    wanted, giving_up = value["inspect"], []
                    if releases and isinstance(wanted, dict) and "release" in wanted:
                        giving_up = strings(wanted["release"], "Released path", 40)
                        wanted = {field: item for field, item in wanted.items() if field != "release"}
                    inspection = explorer.validate_request(wanted)
                    if evidence_read and not (progress["inspections_remaining"] and progress["calls_remaining"]):
                        reason = "The inspection or model-call budget ended before the requested evidence was available."
                        if dependency:
                            return validate(contract.missing_dependency(dependency, reason))
                        names = [r["path"] for r in inspection["reads"]] + inspection["queries"] + inspection["path_filters"]
                        return validate(contract.evidence_request("Provide source evidence for " + ", ".join(names) + ".", reason))
                    if inspections >= budgets.inspections_per_role:
                        raise Stop("Inspection budget spent. Return your final response.", category="budget")
                    if not progress["calls_remaining"]:
                        raise Stop("No model call remains to use another inspection result.", category="budget")
                    key = json.dumps(
                        {
                            "reads": inspection["reads"],
                            "queries": inspection["queries"],
                            "path_filters": inspection["path_filters"],
                            "search_paths": inspection["search_paths"] if inspection["queries"] else [],
                            "path_offset": inspection["path_offset"] if inspection["path_filters"] else 0,
                        },
                        sort_keys=True,
                    )
                    if any(requests.get(key) is page for page in observations):
                        if automatic_read:
                            return validate(contract.missing_dependency(dependency, "The inspection did not locate the helper body."))
                        if review_call is not None:
                            review_call["result"] = "invalid reply"
                        record.note("inspection_repeated", role=role)
                        deferred = dict(inspection.get("continuation", {}))
                        if inspection.get("deferred_search_paths"):
                            deferred.setdefault("queries", inspection["queries"])
                            deferred.setdefault("search_paths", inspection["deferred_search_paths"])
                        signature = json.dumps(deferred, sort_keys=True)
                        if deferred and signature not in advertised:
                            advertised.add(signature)
                            continuation = deferred
                            error = "This page already ran. Submit inspection_continuation to inspect the newly deferred items."
                            continue
                        raise Stop("This inspection already ran. Use its continuation, request different evidence, or finish.")
            except Stop as exc:
                if review_call is not None:
                    review_call["result"] = "invalid reply"
                repeated = False
                if isinstance(reply, str):
                    diagnostic = dict(metadata) if isinstance(metadata, dict) else {}
                    finish, _ = finish_reason(diagnostic.get("finish_reason"))
                    if exc.category in ("likely_truncation", "malformed_json") and finish in OUTPUT_LIMIT_FINISHES:
                        exc = Stop(f"The reply reached the model's output token limit (finish_reason {finish}) "
                                   "before its JSON was complete", category="output_limit")
                    elif exc.category == "likely_truncation" and finish in NORMAL_FINISHES:
                        exc = Stop("Invalid JSON despite a reported normal finish", category="malformed_json")
                    shape = diagnostic.get("response", response_shape(reply))
                    diagnostic.update(role=role, category=exc.category, response=shape)
                    record.state["model_diagnostic"] = diagnostic
                    record.note("response_diagnostic", role=role, category=exc.category, **shape)
                    if exc.category in ("likely_truncation", "malformed_json", "output_limit"):
                        digest = sha256(reply.encode("utf-8", "replace")).hexdigest()
                        repeated = digest in failed_replies
                        failed_replies.add(digest)
                        output_limits += exc.category == "output_limit"
                invalid += 1
                error = str(exc)
                refusal = (exc.category, error)
                corrected = refusal in failed_errors and not repeated and exc.category != "budget"
                failed_errors.add(refusal)
                if exc.category in ("likely_truncation", "output_limit"):
                    error += ". Return a shorter, complete JSON object: fewer or smaller items and no repeated text."
                if exc.category == "budget":
                    record.note("inspection_budget", role=role, error=error)
                else:
                    record.note("invalid_response", role=role, error=error, category=exc.category,
                                correction_scope="fields" if repair_fields else "whole_reply",
                                **({"correction_field": repair_fields[0]["field"]} if repair_fields else
                                   {"correction_field": found[0]} if (found := REPLY_FIELD.match(str(exc))) else {}))
                kept = ("policy", "malformed_json", "likely_truncation", "response_size", "output_limit")
                if repairing and not repair_fields:
                    # The field repair did not give a valid reply. Neither it nor a whole new reply is asked for:
                    # the request ends with what was wrong.
                    record.state["field_repair"]["outcome"] = "failed"
                    raise Stop(f"{role} returned invalid responses: the field repair did not give a valid reply: "
                               f"{str(exc).rstrip('.')}." + self._invalid_cause(
                                   exc.category, record.state.get("model_diagnostic", {}), repeated),
                               category=exc.category if exc.category in kept else "invalid_response") from exc
                if not repairing and (invalid >= budgets.invalid_responses or repeated or corrected or output_limits >= 2
                                      or (attempts and call >= limit)):
                    if exc.category == "budget":
                        raise Stop(f"{role} exhausted its inspection budget", category="budget") from exc
                    raise Stop(f"{role} returned invalid responses: {str(exc).rstrip('.')}." + self._invalid_cause(
                        exc.category, record.state.get("model_diagnostic", {}), repeated) + (
                        " The model repeated this after one correction, so RockFlow stopped instead of asking the "
                        "same question again." + (" Next: ask for a change inside the project's read and write scope "
                        "and configured checks, or change the project's setup." if exc.category == "policy" else "")
                        if corrected else ""), category=(
                        exc.category if exc.category in kept else "invalid_response"
                    )) from exc
                if repair_fields:
                    # In place of the whole-reply correction this reply would get, one call asks for the named fields.
                    if not progress["calls_remaining"]:
                        raise Stop(f"{role} returned invalid responses: {str(exc).rstrip('.')}. No model call remained "
                                   "for a field repair.", category="budget") from exc
                    second = bool(repairing)
                    if left(contract.repair_request(value, repair_fields, second)) >= 0:
                        field_repair, repair_spent, error = (value, repair_fields, second), True, ""
                        unrepaired = unrepaired if second else value
                        # Field paths, limits, problem codes and lengths: never the text.
                        fields = [{key: field[key] for key in ("field", "limit", "problems", "characters") if key in field}
                                  for field in repair_fields]
                        record.state["field_repair"] = {"role": role, "fields": fields, "outcome": "requested", **({"again": True} if second else {})}
                        record.note("field_repair", role=role, fields=fields)
                continue
            if "inspect" in value:
                if review_call is not None:
                    review_call["result"] = "inspection"
                while True:
                    try:
                        observation = explorer.inspect(wanted, inspection)
                        break
                    except (Stop, OSError) as exc:
                        if isinstance(exc, TemporaryFailure) and temporary_left:
                            temporary_left -= 1
                            record.note("temporary_failure", role=role, operation="inspection", error=str(exc),
                                        will_retry=True)
                            continue
                        record.note("inspection_failed", role=role, error=str(exc))
                        category = "temporary_failure" if isinstance(exc, TemporaryFailure) else "inspection_tool"
                        raise Stop(f"{role} inspection failed: {exc}", category=category) from exc
                if dependency:
                    for read in observation["reads"]:
                        if read["path"] == dependency["path"] and "error" in read:
                            return validate(contract.missing_dependency(dependency, read["error"]))
                requests[key] = observation
                inspections += 1
                completed["searches"].extend(inspection["queries"] + inspection["path_filters"])
                if giving_up:
                    files, characters = _release(observations, set(giving_up))
                    released |= files
                    completed["reads"] = [read for read in completed["reads"] if read["path"] not in files]
                    # Asking for it again is not a repeated inspection: the page no longer holds it.
                    requests = {name: page for name, page in requests.items()
                                if not any("released" in read for read in page["reads"])}
                    replaced = [row for row in replaced if row[3]["path"] not in files]
                    if files:
                        record.note("excerpts_released", role=role, files=len(files), characters=characters)
                completed["reads"].extend(asked for asked, read in zip(inspection["reads"], observation["reads"]) if "text" in read)
                replaced = _send_once(observations, observation, replaced)
                observations.append(observation)
                error = ""
                invalid = 0
                failed_replies, output_limits = set(), 0
                failed_errors = set()
                continue
            if review_call is not None:
                review_call.update(result="verdict", verdict=validated["verdict"])
                if adapter_verdict in ("pass", "block") and adapter_verdict != validated["verdict"]:
                    review_call["adapter_verdict"] = adapter_verdict
            record.note("model_result", role=role, files=sorted(explorer.seen) if explorer else [])
            return validated
        raise Stop(f"{role} exhausted its model call budget", category="budget")

    @staticmethod
    def _invalid_cause(category, diagnostic, repeated):
        """Why the model's replies could not be used, from the recorded diagnostics only."""
        cause = " The model returned the same reply again, so another identical call cannot succeed." if repeated else ""
        if category == "output_limit":
            return cause + (" The reply needs more output than the model is allowed. Ask for a smaller step, or raise "
                            "the output limit in the model runner's own configuration if the provider allows it.")
        if category == "likely_truncation":
            odd = diagnostic.get("finish_reason_unrecognized")
            return cause + (f" The JSON ended early and the runner reported finish_reason {odd}, which RockFlow does "
                            "not recognize; map it to a known reason in the runner." if odd else
                            " The JSON ended early and the runner reported no finish_reason, so an output limit "
                            "could not be confirmed. Check the runner's output limit and have it report finish_reason.")
        if category == "malformed_json" and finish_reason(diagnostic.get("finish_reason"))[0] in NORMAL_FINISHES:
            return cause + " The runner reported a normal finish, so the reply was invalid JSON rather than cut off."
        return cause

    def _plan(self, value, forced=(), settled=None):
        """settled: the behaviors of a plan that is only extended, as they were read before."""
        if "question" in value or "no_change" in value:
            key = "question" if "question" in value else "no_change"
            object_keys(value, (key,))
            return {key: text(value[key], key)}
        object_keys(value, ("summary", "steps", "paths", "checks"), ("behaviors", "extra_files", "runs"))
        summary = text(value["summary"], "Plan summary")
        steps = strings(value["steps"], "Plan step", 12)
        paths = strings(value["paths"], "Plan path", 40)
        checks = strings(value["checks"], "Planned check", 30)
        if not steps or not paths or len(set(paths)) != len(paths):
            raise Stop("The plan needs concrete steps and unique edit paths")
        outside = [path for path in paths if not scoped(path, self.cfg.write) or not scoped(path, self.cfg.read)]
        if outside:
            # Named, with the scope, so the one correction the model gets is a specific one.
            raise Stop("Planned path outside the configured read or write scope: " + ", ".join(outside[:8])
                       + ". The write scope is " + ", ".join(self.cfg.write[:12]) + ". Plan only paths inside it, or "
                       "return a question that names the file and why it is needed", category="policy")
        unknown = [name for name in checks if name not in self.checks]
        if unknown:
            raise Stop("The plan named an unconfigured check: " + ", ".join(name[:80] for name in unknown[:8])
                       + ". The configured checks are " + ", ".join(sorted(self.checks)[:20]), category="policy")
        rows = None
        if self.asking:
            rows = settled if settled is not None else behaviors.joined(
                behaviors.read(value.get("behaviors", []), self.confirmed, self.originals.union(paths)), self.kept_behaviors)
            self._require_behaviors(paths, rows)
        targets = self.selected_targets
        beyond = set() if targets is None else set(paths) - targets - self._test_files(paths, rows) - self.option_files
        # What the option needs beyond its files is asked for by name (see _confirm_behaviors), once each has a reason.
        extra = behaviors.files(value.get("extra_files", []), beyond - self.refused_files) if beyond and self.asking else {}
        beyond -= set(extra)
        if beyond:
            # Two options may edit the same file, so a path inside the targets proves nothing; one outside them is
            # a change nobody selected, and it is never added without the operator. A test of the option is no such change.
            raise Stop("The plan names " + ", ".join(sorted(beyond)) + ", outside the targets of the "
                       "selected option (" + ", ".join(sorted(targets)) + "). Plan within those targets, or " + (
                           "add each other file with its reason to extra_files, unless the owner refused it." if self.asking else
                           "return a question that names the other file and why it is needed."), category="policy")
        aside = self.retirable.intersection(paths)
        if aside and not aside.issuperset(paths):
            # RockFlow writes these itself, from what the candidate really removes (see _retire). Never the implementer.
            paths = [path for path in paths if path not in aside]
        # A step that needs something run is bound to what can run it. What nothing can is asked about before any edit (_confirm_runs).
        runs = [] if self.reproduction_base is not None else plan_runs.read(value.get("runs", []), steps, self.checks, self.cfg, self.originals)
        checks = tuple(dict.fromkeys((*checks, *(row["check"] for row in runs if "check" in row))))
        groups = {}
        for name in dict.fromkeys((*forced, *checks)):
            group = self.checks[name].exclusive_group
            if group and group in groups:
                raise Stop(f"{name} and {groups[group]} are alternative acceptance checks. "
                           "Select the one matching the current request and decision.")
            groups[group] = name
        self._ensure_unprotected(paths, behaviors.opened(rows))
        return {"summary": summary, "steps": steps, "paths": paths, "checks": checks, **({"behaviors": rows} if rows is not None else {}),
                **({"extra_files": [dict(path=path, why=why) for path, why in extra.items()]} if extra else {}), **({"runs": runs} if runs else {})}

    def _states_tests(self, paths):
        """The planned files that say what the program should do: test modules, and the example files of a check."""
        cases = {c.regression_cases for c in self.checks.values() if c.regression_cases}
        return [path for path in paths if (test_module(path) or path in cases) and path not in self.retirable]

    def _test_files(self, paths, rows=()):
        """Tests a selected option may need beyond the files it listed: new ones, and those the owner is asked about."""
        return {path for path in paths if test_module(path) and path not in self.originals} | behaviors.opened(rows) | self.answered

    def _require_behaviors(self, paths, rows):
        """A plan that touches tests says what they will check, so the owner can be asked before anything is written."""
        for row in rows:
            named = behaviors.test_named(row)
            if not row.get("changes_test"):
                continue
            if not named or named[0] not in paths or named[0] not in self.originals:
                raise Stop("changes_test names an existing test as path::Class.method, and its file is in the plan's paths")
            closed = self.unopenable(row)
            if closed:
                raise Stop(closed, category="policy")
        if self.preview and not rows:
            raise Stop("The project owner asked to see the expected behavior before any code. Return behaviors, one row per behavior this "
                       "change gives the program, also when no test is planned, or a question about what should happen")
        tests = self._states_tests(paths)
        if tests and not rows and not self.project_tests.issuperset(tests):
            raise Stop("The plan adds or changes tests (" + ", ".join(tests[:8]) + ") without saying what they will check. "
                       "Return behaviors, one row per behavior those tests assert")

    def _behavior_context(self):
        if not self.asking:
            return {"planned_runs": {"instructions": plan_runs.INSTRUCTIONS}}
        return {"planned_runs": {"instructions": plan_runs.INSTRUCTIONS}, "test_questions": {"instructions": behaviors.INSTRUCTIONS, "confirmed_behaviors": behaviors.given(self),
                                   **({"asked_to_see": "The owner asked to see the expected behavior before any code: return behaviors also when no test is planned."} if self.preview else {})},
                **({"left_as_they_are": {"behaviors": [row for _, row in self.kept_behaviors], "instructions": behaviors.KEPT_ROWS}} if self.kept_behaviors else {}),
                **({"option_files": {"instructions": behaviors.FILES, "listed": sorted(self.selected_targets),
                                     "added": sorted(self.option_files), "refused": sorted(self.refused_files)}}
                   if self.selected_targets is not None else {})}

    def _unasked_tests(self, plan, edits):
        """What these edits touch that the owner is to be asked about first: tests no plan named, when nothing confirmed
        covers them, and files beyond a selected option."""
        paths = [edit["path"] for edit in edits if isinstance(edit, dict) and isinstance(edit.get("path"), str)]
        found = [path for path in self._states_tests(dict.fromkeys(paths)) if path not in plan["paths"]]
        tests = [path for path in found if not plan.get("behaviors") or (path in self.originals and path not in self.project_tests)]
        other = [] if self.selected_targets is None else sorted(
            set(paths) - set(plan["paths"]) - self.selected_targets - self.option_files - self.refused_files - self._test_files(paths) - set(tests))
        return tests + other

    @staticmethod
    def _with_reasons(plan, state):
        """The plan for a new run. The owner's yes to a file beyond the option was for the earlier one: it is asked again."""
        reasons = {path: why for path, why in (state.get("option_files") or {}).items() if path in plan["paths"]}
        reasons.update({row["path"]: row["why"] for row in plan.get("extra_files") or ()})
        return dict(plan, extra_files=[dict(path=path, why=why) for path, why in reasons.items()]) if reasons else plan

    def _confirm_behaviors(self, record, plan):
        """Ask the owner what the tests should check, once and before any edit. The finished state while waiting, else None.

        Nothing here approves a run: the approval of the exact candidate is asked for as before.
        """
        state = record.state
        if self.selected_targets is not None:  # The reviewer and the result name what the option did not list.
            unlisted = sorted(set(plan["paths"]) - self.selected_targets - set(state.get("plan_additions", ())))
            if unlisted:
                state["plan_additions"] = [*state.get("plan_additions", ()), *unlisted]
        rows = (plan.get("behaviors") or []) if self.asking else []
        extra = {}
        if self.selected_targets is not None:
            reasons = {row["path"]: row["why"] for row in plan.get("extra_files") or ()}
            extra = {path: reasons.get(path, "The plan needs it and gave no reason.") for path in sorted(
                set(plan["paths"]) - self.selected_targets - self._test_files(plan["paths"], rows) - self.option_files)}
            if self.refused_files.intersection(extra):
                raise Stop("You kept " + ", ".join(sorted(self.refused_files.intersection(extra))) + " out of this change, and its "
                           "plan needs it. Send the request again to plan it without that file", category="policy")
            if extra and not self.asking:
                raise Stop("The plan names " + ", ".join(extra) + ", outside the selected option, and this project does not ask about "
                           "files. Send the request again within the option", category="policy")
        if not rows and not extra:
            return None
        if self.preview:  # Asked for in so many words, so what they confirmed in another request is shown again too.
            untested = not self._states_tests(plan["paths"])
            rows = [dict({key: value for key, value in row.items() if key != "earlier"}, **({"no_test": True} if untested else {})) for row in rows]
        settled = {(row["id"], row.get("changes_test")) for row in state.get("confirmed_behaviors") or () if not (self.preview and row.get("earlier"))}
        earlier = [row for row in rows if row.get("earlier") and row["id"] not in {name for name, _ in settled}]
        if earlier:
            state["confirmed_behaviors"] = [*state.get("confirmed_behaviors", ()), *earlier]
        open_ = [row for row in rows if not row.get("earlier") and (row["id"], row.get("changes_test")) not in settled]
        if not open_ and not extra:
            return None
        state["behavior_rounds"] = state.get("behavior_rounds", 0) + 1
        if state["behavior_rounds"] > behaviors.ROUNDS:
            raise Stop("RockFlow asked several times " + ("what the tests should check" if open_ else "about files beyond the "
                       "option you picked") + " and none of the answers was a plain yes. Nothing was written since. Send the request "
                       "again with " + ("the expected result" if open_ else "what should change") + " in it", category="verification")
        state["behavior_review"] = {"digest": _digest([open_, extra]), "rows": open_, "files": extra}
        record.note("behavior_question", digest=state["behavior_review"]["digest"], behaviors=[row["id"] for row in open_],
                    files=sorted(extra))
        return record.finish("needs_input", question=behaviors.question(
            open_, self.confirmed, extra, begun=bool(state.get("checkpoint")), again=state["behavior_rounds"] > 1,
            runs=self.cfg.run_checks_after_yes, reviewed=self.cfg.review_before_first_run, untested=bool(open_) and all(
                row.get("no_test") for row in open_), kept={row["id"] for _, row in self.kept_behaviors}))

    def _confirm_runs(self, record, repo, plan):
        """Tell the owner, before any edit, about a step that needs something run and that nothing here can run. The finished state while
        waiting, else None. Read again on every pass: a check or a file the plan counted on may be gone."""
        state = record.state
        agreed = {row["what"] for row in state.get("agreed_runs") or ()}
        files = {*self.originals, *plan["paths"]}
        rows = [dict(row, why=why) for row in plan.get("runs") or () if row["what"] not in agreed
                for why in [plan_runs.unmet(row, self.checks, self.runner, files)] if why]
        if not rows:
            return None
        state["run_rounds"] = state.get("run_rounds", 0) + 1
        if state["run_rounds"] > plan_runs.ROUNDS:
            raise Stop("Each new plan still needs something run that nothing here can do: " + rows[0]["what"][:300] + ". " + plan_runs.how_to_add(state["request"]),
                       category="verification")
        state["run_review"] = {"digest": _digest(rows), "rows": rows}
        record.note("run_question", digest=state["run_review"]["digest"], steps=[row["what"] for row in rows])
        return record.finish("needs_input", question=plan_runs.question(rows, state["run_rounds"] > 1))

    def _answer_runs(self, record, reply):
        """Go on without those runs, plan again with what the owner said, or stop for a check to be added: then the finished state."""
        state, said = record.state, plan_runs.answer(reply)
        if not said:
            requested_checks.keep_examples(state, reply)
        asked, question = state.pop("run_review"), state.pop("question")
        if _digest(asked["rows"]) != asked["digest"]:
            raise Stop("The recorded question about what cannot be run is damaged. Start a fresh request.", category="integrity")
        if said == "without":
            state["run_rounds"] = 0
            state["agreed_runs"] = [*state.get("agreed_runs", ()), *(dict(what=row["what"], why=row["why"], time=now()) for row in asked["rows"])]
            record.note("run_waived", steps=[row["what"] for row in asked["rows"]], digest=asked["digest"])
        elif said == "add":
            steps, begun = "; ".join(row["what"].rstrip(". ") for row in asked["rows"]), bool(state.get("checkpoint"))
            reason, action = "You chose to add a check for what nothing here can run: " + steps, plan_runs.how_to_add(state["request"])
            state["blocker"] = dict(kind="verification", code="check_to_add", reason=reason, action=action, continuable=False)
            record.note("run_check_wanted", steps=[row["what"] for row in asked["rows"]])
            return record.finish("blocked", failure_category="verification", error=(
                reason + (". The work so far is kept. " if begun else ". Nothing was changed. ") + action))
        else:
            state["answers"].append({"question": question, "answer": reply, "about": "run"})
            if state.get("attempts") or state.get("checkpoint"):
                state.update(clarified_plan=True, verify_checkpoint=False)
            else:
                record.note("run_corrected", plan=state.pop("plan"))
        return None

    def _command(self, state, tree):
        """The one command this plan asks for, bound to the candidate it would run on. None without one, or when the owner went on without it."""
        agreed = {row["what"] for row in state.get("agreed_runs") or ()}
        row = next((row for row in state["plan"].get("runs") or () if "command" in row and row["what"] not in agreed), None)
        ready = row and plan_runs.check(row["command"], self.checks)
        if not ready:
            return None
        command = dict(row["command"], program=ready.argv[0], step=row["what"], inputs=list(row["inputs"]))
        return dict(command, digest=_digest([command, state["id"], self.identity, state["base"], tree]))

    def _run_command(self, repo, record, tree, command):
        """Run it once on exactly this approved candidate, from a throwaway copy. What it printed stays in the run's own folder."""
        state = record.state
        if (state.get("approved_command") != command["digest"] or state.get("approved_test_tree") != tree
                or self._command(state, tree) != command or type(self.runner) is not LocalRunner):
            raise Stop("The command from the plan is not the one that was approved for this candidate.", category="policy")
        ready, known = plan_runs.check(command, self.checks), state.get("command_run") or {}
        if known.get("digest") == command["digest"] and known.get("code") == 0:
            return known  # The same command on the same candidate under the same approval: it already ran, and once was approved.
        shown = plan_runs.shown(command)
        record.note("command_start", tree=tree, command=shown, timeout=command["timeout"])
        entries, started = repo.entries(tree), time.monotonic()
        lost = [path for path in (command["file"], *command["inputs"]) if path not in entries]
        if lost:
            result = Result(1, "This change has no " + ", ".join(lost) + ".")
        else:
            result = Result(None, "")
            try:
                with SHARED.check(self._waiting(record), record.ended), repo.snapshot(tree, record.directory) as snapshot:
                    started = time.monotonic()
                    result = self.runner.run(ready, snapshot)
            except Stop as exc:  # Such as a command that changed the project's own files in its copy: nothing it printed counts.
                result = replace(result, code=None, error=str(exc))
        row = dict(command=shown, step=command["step"], tree=tree, digest=command["digest"], timeout=command["timeout"], code=result.code,
                   error=result.error[:600], seconds=round(time.monotonic() - started, 1), output_file=f"command-{tree[:12]}.txt",
                   output_digest=sha256(result.output.encode("utf-8")).hexdigest(), inputs=[
                       plan_runs.provenance(repo.git("cat-file", "blob", f"{tree}:{path}"), path) for path in command["inputs"] if path in entries])
        with (record.directory / row["output_file"]).open("w", encoding="utf-8", newline="") as stream:
            stream.write(result.output)
        state["command_run"] = row
        record.note("command_result", **row)
        return row

    def _command_output(self, record, row):
        """What the reviewer, or a correction, is given of it. Read from the run's folder and held to the recorded digest."""
        output = (record.directory / row["output_file"]).read_bytes()
        if sha256(output).hexdigest() != row["output_digest"]:
            raise Stop("The recorded output of the plan's command changed since it ran.", category="integrity")
        output, cut = plan_runs.bounded(output.decode("utf-8"))
        return dict(command=row["command"], step=row["step"], exit_code=row["code"], seconds=row["seconds"], inputs=row["inputs"], output=output, cut=cut,
                    **({"error": row["error"]} if row["error"] else {}))

    def _require_prerequisites(self, state, selected, plan):
        """Stop before an edit when a selected check could not run on any candidate: its program or a file it names is missing."""
        if type(self.runner) is not LocalRunner:
            return
        files, begun = {*self.originals, *plan["paths"]}, bool(state.get("checkpoint"))
        for check in selected:
            hidden = check.visibility == "hidden"
            gone, lost = plan_runs.missing_program(check), plan_runs.missing_inputs(check, files)
            if not gone and not lost:
                continue
            reason = f"{check.name} is needed for this change and cannot run: " + (gone or ("a file it names is missing" if hidden else (
                "the project has no " + ", ".join(lost))))
            action = ("Install that program at the configured path, or correct the check in the project's settings" if gone else
                      "Add the file to the project, or correct the check in the project's settings") + ", then continue."
            state["blocker"] = dict(kind="verification", code="check_program_missing" if gone else "check_input_missing", check=check.name,
                                    reason=reason, action=action, continuable=True)
            raise Stop(reason + (". The work so far is kept and nothing more was run on it. " if begun else ". Nothing was edited. ") + action, category="verification")

    @staticmethod
    def _ask_owner_first(state):
        """Whether RockFlow may plan again only to ask the owner. Twice between two Continues, whatever the implementer used."""
        state["asked_replans"] = state.get("asked_replans", 0) + 1
        return state["asked_replans"] <= 2

    def _consent(self, state):
        """What the owner's yes about the tests is bound to: this run, project, base, checks and those behaviors."""
        rows = [row for row in state.get("confirmed_behaviors") or () if not row.get("earlier")]
        return dict(run=state["id"], project=self.identity, base=state["base"], checks=self.context["checks"], behaviors=_digest(rows))

    def _consented(self, state):
        given = state.get("behavior_consent") or {}
        return self.asking and self.cfg.run_checks_after_yes and bool(given) and {key: value for key, value in given.items() if key != "time"} == self._consent(state)

    def _answer_behaviors(self, record, reply):
        """The owner's answer. A yes confirms exactly the shown behaviors; anything else is planned again."""
        state = record.state
        asked, question = state.pop("behavior_review"), state.pop("question")
        state.pop("kept_behaviors", None)
        if behaviors.yes(reply):
            if _digest([asked["rows"], asked["files"]]) != asked["digest"]:
                raise Stop("The recorded question about the tests is damaged. Start a fresh request.", category="integrity")
            kept = True
            state["behavior_rounds"] = 0
            if asked["rows"]:
                replaced = {row.get("supersedes") for row in asked["rows"]}
                again = {row["id"] for row in asked["rows"]}  # Shown again because the owner asked to see it: now it is this request's.
                state["confirmed_behaviors"] = [*(row for row in state.get("confirmed_behaviors", ()) if row["id"] not in replaced
                                                  and not (row.get("earlier") and row["id"] in again)),
                                                *asked["rows"]]
                if self.cfg.run_checks_after_yes:
                    state["behavior_consent"] = dict(self._consent(state), time=now())
                kept = behaviors.keep(self, state["id"], asked["rows"])
            if asked["files"]:
                state["option_files"] = {**(state.get("option_files") or {}), **asked["files"]}
            record.note("behavior_confirmed", digest=asked["digest"], kept=kept, files=sorted(asked["files"]))
            return
        state.pop("planned_guard", None)  # What the owner says in their own words is theirs, and a test of it is not optional.
        if asked["files"] and behaviors.no(reply, alone=not asked["rows"]):
            state["refused_files"] = sorted({*state.get("refused_files", ()), *asked["files"]})
        state["answers"].append({"question": question, "answer": reply, "about": "tests"})
        if state.get("attempts") or state.get("checkpoint"):
            # The staged tests may assert what was just corrected, so the implementer goes on before anything is verified.
            state.update(clarified_plan=True, verify_checkpoint=False)
        else:
            record.note("behavior_corrected", plan=state.pop("plan"))
            named = behaviors.corrected(reply, len(asked["rows"])) if not asked["files"] else None
            if named:  # The others are not settled by this. They are asked about again, word for word, beside the corrected ones.
                if _digest([asked["rows"], asked["files"]]) != asked["digest"]:
                    raise Stop("The recorded question about the tests is damaged. Start a fresh request.", category="integrity")
                state["kept_behaviors"] = [dict(place=place, row=row) for place, row in enumerate(asked["rows"]) if place + 1 not in named]

    def _ensure_unprotected(self, paths, asked=frozenset()):
        """asked: existing tests this plan asks the owner about. Nothing is written before the yes."""
        if self.reproduction_base is not None:
            # A reproduction adds new test modules that a mandatory unittest discovery runs, and nothing else.
            outside = [p for p in paths if p in self.reproduction_base or not test_module(p) or not any(
                discovered_module(c, p) for c in self.checks.values() if measures_inventory(c) and c.visibility != "hidden")]
            if outside:
                raise Stop("A reproduction only adds new test modules that the project's mandatory unittest discovery "
                           "runs. It cannot change program source, existing tests or any other file: "
                           + ", ".join(outside[:8]) + ". Plan only new test modules", category="policy")
        case_files = {c.regression_cases for c in self.checks.values() if c.regression_cases}
        if self.tests_only and any(not (p in case_files or test_module(p) or p.startswith("tests/")) for p in paths):
            raise Stop("Tests-only request: source edits are outside the configured turn scope", category="policy")
        # A protected test that pins the value a request explicitly changes may be planned. What is staged there is
        # then held to that one expected literal, and to the operator's approval of it, before anything runs.
        # A project test the owner declared may be planned too. What is staged there is held to rockflow.evolution.
        # A test RockFlow retired is written by it alone, shown to the owner and approved by name (rockflow.retirement).
        guarded = set(paths) - self.expectation_paths - self.project_tests - self.retired - asked
        if self.baseline_tests.intersection(guarded):
            raise Stop("Existing regression files are protected by check policy. Reconcile changed expectations in the "
                       "project’s own review workflow, then start from the accepted revision. A test the project owner "
                       "lists in the check's project_tests setting can be revised with the change it belongs to, unless "
                       "another check protects or uses it."
                       + (" If the request contradicts one of them, plan it with a behaviors row that has changes_test, value "
                          "and old_value: the owner is asked." if self.asking else ""), category="policy")
        if set(paths).intersection(self.cfg.local_read):
            raise Stop("Local reference inputs are read-only", category="policy")
        for check in self.checks.values():
            if any(matches(path, check.protected_paths) for path in guarded):
                raise Stop(f"The plan touches files protected by check {check.name}", category="policy")

    def _added_files(self, state, edits):
        """(files, problem): what these edits need beyond the plan, when a plan could have named every one of them.

        The plan is the model's own list and is written before the work shows what else it takes, often a test. The
        limits are the project's: its write scope, its protected files and the targets of a selected option bound an
        added file exactly as they bound a planned one. One file outside them refuses them all, with the reason.
        """
        planned = state["plan"]["paths"]
        found = list(dict.fromkeys(
            edit["path"] for edit in edits if isinstance(edit, dict) and isinstance(edit.get("path"), str)
            and edit["path"] not in planned and edit["path"] not in self.retirable))
        if not found or self.reproduction_base is not None:
            return [], ""
        if self.project_tests.intersection(found) and not state.get("plan_revised"):
            return [], ""  # Asked for as a plan revision first: whether that test's assertion changes is a decision.
        try:
            plan = state["plan"]
            self._plan({**{field: value for field, value in plan.items() if field != "runs"}, "steps": list(plan["steps"]),
                        "checks": list(plan["checks"]), "paths": [*planned, *found]},
                       state["forced_checks"], settled=plan.get("behaviors"))
        except Stop as exc:
            return [], str(exc)
        return found, ""

    @staticmethod
    def _withdraw_files(state):
        """The plan without files that were added for edits which were never applied. A planned test must exist, so one
        that nothing wrote would otherwise be demanded of a candidate that needs no such file."""
        previous = state.pop("unapplied_plan", None)
        if previous:
            state["plan_additions"] = [path for path in state.get("plan_additions", ()) if path in previous["paths"]]
            state["plan_history"] = state.get("plan_history", [])[:-1]
            state["plan"] = previous
        return state["plan"]

    def _planned_assets(self, paths):
        return sorted(self.verification_assets.intersection(set(paths) - self.expectation_paths - self.project_tests))

    def _refuse_asset_edits(self, edits):
        """Refuse, before anything is written, an edit the staged candidate's check would refuse once it is staged. A
        plan may name such a file (a target it reads, or one an earlier layer of this candidate created); only an edit
        to it is refused, whatever the check's own protection settings, and the implementer can still correct course."""
        assets = self._planned_assets({e["path"] for e in edits if isinstance(e, dict) and isinstance(e.get("path"), str)})
        if assets:
            raise Stop("Existing verification assets stay as they are: " + ", ".join(assets[:12]) + ". They are tests, "
                       "fixtures or helpers the configured unittest discovery depends on, and a candidate that changes "
                       "them cannot be checked. Put new assertions in a new test module that discovery collects; request "
                       "a replan if it is outside the plan. If an existing test asserts the behavior this request "
                       "changes, return a question that names it, so its owner can reconcile it first", category="policy")

    @staticmethod
    def _assets_changed(state, assets, listed):
        """Edits to existing verification assets are part of the staged candidate, so no Continue can remove them."""
        state["blocker"] = blocker = assets_blocker(assets, listed)
        return Stop(blocker["reason"] + ". " + blocker["action"], category="verification")

    @staticmethod
    def _implementation(value, *, allow_replan=False, staged=None):
        """staged: whether an edit repeats an insertion an earlier batch already made (see _already_staged)."""
        if "question" in value:
            object_keys(value, ("question",))
            return {"question": text(value["question"], "Product question")}
        if "replan" in value:
            object_keys(value, ("replan",))
            if not allow_replan:
                raise Stop("Plan revision already used. Proceed within the current approved plan.")
            return {"replan": text(value["replan"], "Plan revision reason", 1200)}
        object_keys(value, ("summary", "edits"), ("more_edits",))
        if type(value.get("more_edits", False)) is not bool or (value.get("more_edits") and not value["edits"]):
            raise Stop("more_edits requires a nonempty batch")
        text(value["summary"], "Implementation summary")
        if not isinstance(value["edits"], list):
            raise Stop("Implementation edits must be a list")
        for item in value["edits"] if staged else ():  # A malformed item is refused by edit(), with its own reason.
            if (isinstance(item, dict) and all(isinstance(item.get(key), str) for key in ("path", "old", "new"))
                    and staged(item)):
                raise Stop(f"This edit is already staged in the candidate: {item['path'][:400]}. It would be applied twice. "
                           "Return only the edits that are not staged yet")
        return value

    @staticmethod
    def _review(value, prior=(), tree=None, blocked_trees=(), obligations=(), authorized=(), subject=None, evolved=(), counted=(),
                asked=None, page=False, guards=False):
        optional = ((("assessments",) if prior else ()) + (("test_assessments",) if obligations else ())
                    + (("selection",) if subject else ()) + (("test_findings",) if evolved else ())
                    + (("request_findings",) if counted else ()) + (("behavior_findings",) if asked else ())
                    + (("page_findings",) if page else ()) + (("regression_findings",) if guards else ()))
        object_keys(value, ("verdict", "summary", "findings"), optional)
        text(value["summary"], "Review summary")
        verdict, findings = value["verdict"], value["findings"]
        if verdict not in ("pass", "block") or not isinstance(findings, list) or len(findings) > 12:
            raise Stop("Invalid reviewer verdict or findings")
        if (verdict == "block") != bool(findings):
            raise Stop("A blocking review needs concrete findings")
        for finding in findings:
            object_keys(finding, ("path", "issue"))
            text(finding["path"], "Review location", 400)
            text(finding["issue"], "Review issue")
        if subject:
            # A candidate for a selected option passes only when the review shows that option, and no other, in the
            # actual diff and checks. The engine checks the account; a gap in it blocks whatever the verdict said.
            problems = contract.review_problems(value, subject)
            if problems:
                value["verdict"], verdict = "block", "block"
                value["findings"] = findings = (findings + problems)[:12]
        if "request_findings" in value:  # Without it nothing is confirmed (see behavior_examples.confirm).
            read_findings(value["request_findings"], counted)
        if "page_findings" in value:  # Without it nothing is confirmed (see page_changes.confirm).
            page_changes.read_findings(value["page_findings"])
        if evolved:
            problems = evolution.review_problems(value.get("test_findings"), evolved)
            if problems:
                value["verdict"], verdict = "block", "block"
                value["findings"] = findings = (findings + problems)[:12]
        if asked:
            problems = behaviors.review_problems(value.get("behavior_findings"), asked[1], asked[0], asked[2])
            if problems:
                value["verdict"], verdict = "block", "block"
                value["findings"] = findings = (findings + problems)[:12]
        if verdict == "pass" and tree in blocked_trees:
            raise Stop("The candidate tree is identical to a previously blocked candidate.")
        if prior:
            assessments = value.get("assessments")
            if not isinstance(assessments, list) or len(assessments) != len(prior):
                raise Stop("Assess every prior blocking finding in order.")
            for finding, assessment in zip(prior, assessments):
                object_keys(assessment, ("id", "resolved", "evidence"))
                if assessment["id"] != finding["id"] or type(assessment["resolved"]) is not bool:
                    raise Stop("Identify each prior finding and report whether it was resolved.")
                text(assessment["evidence"], "Candidate evidence", 2000)
                if assessment["resolved"] and finding["tree"] == tree:
                    raise Stop("The candidate tree is identical to the one blocked for this finding.")
                if verdict == "pass" and not assessment["resolved"]:
                    raise Stop("An unresolved blocking finding prevents approval.")
        if obligations:
            rows = value.get("test_assessments")
            if not isinstance(rows, list) or len(rows) != len(obligations):
                raise Stop("Compare each changed test with every prior finding in the supplied order.")
            for row, obligation in zip(rows, obligations):
                object_keys(row, ("test", "finding", "relation", "evidence"))
                if (row["test"], row["finding"]) != (obligation["test"], obligation["finding"]):
                    raise Stop("Test assessment does not identify the requested test and finding.")
                if row["relation"] not in ("desired_behavior", "existing_behavior", "unrelated", "preserves_defect"):
                    raise Stop("Invalid test/finding relation")
                text(row["evidence"], "Assertion evidence", 1500)
                if row["relation"] == "preserves_defect" and obligation not in authorized:
                    value.setdefault("test_conflicts", []).append(obligation)
                    issue = f"{row['test']} would preserve {row['finding']}: {row['evidence']}"
                    value["verdict"] = "block"
                    value["findings"].append({"path": row["test"].split("::")[0], "issue": issue})
                    value["summary"] = "Proposed tests preserve behavior identified as defective."
        return value

    def _check_permitted(self, repo, record, tree, check, reviewed_paths=()):
        state = record.state
        base = state["base"]
        prior = (state.get("trigger") or {}).get("prior_change") or {}
        trusted = prior.get("configured_base", base)
        if trusted != base and not automatic_tree(repo, trusted, base, check):
            parent = self.status(prior["id"])
            if (parent.get("commit") != base or parent.get("approved_test_tree") != repo.head(base + "^{tree}")
                    or not self.matches_policy(parent) or check.name not in parent.get("approved_check_names", [])):
                return False
        if automatic_tree(repo, base, tree, check):
            return True
        approved = state.get("approved_test_tree")
        if not approved or check.name not in state.get("approved_check_names", []):
            return False
        if tree == approved:
            return True
        if tree in self.derived_trees.get((base, approved), ()):
            # Composed by the engine from the pinned base and the approved candidate alone, to judge its test changes.
            return True
        # The explicit review also covered the named test blobs over this pinned base.
        return bool(reviewed_paths and tree == repo.overlay_tests(base, approved, reviewed_paths, record.directory))

    def _run_check(self, repo, record, tree, check, *, reviewed_paths=(), module_argv=None, observe=None, ui_tests=(),
                   coverage=None):
        """Run one check on one tree and record what it showed.

        coverage: the engine's decision how much of the suite this change needs (_coverage). Without one, and for
        every check the owner did not configure, the whole command runs.
        """
        admission = check
        if module_argv is not None:
            # A narrowed comparison collects this one module. Admission still uses the owner's full policy.
            check = replace(check, argv=module_argv, regression_cases="", case_test_class="", literal_choices=())
        if measures_inventory(check) and not any(arg in ("-v", "--verbose") for arg in check.argv):
            check = replace(check, argv=(*check.argv, "-v"))
        if check.kind == "behavioral" and pytest_command(check.argv) and "--" not in check.argv:
            check = replace(check, argv=pytest_showing_files(check.argv))
        # A result is bound to the exact tree, the command as run and the check configuration. Observed runs are
        # never reused: their grant is decided inside the run below.
        kept_as = None if observe else _digest(dict(
            tree=tree, check=asdict(check), owner=admission.name, configuration=self.context["checks"],
            reviewed=sorted(reviewed_paths), **({"ui_tests": sorted(ui_tests)} if ui_tests else {}),
            **({"modules": coverage["modules"]} if coverage and coverage["level"] == "focused" else {})))
        if kept_as and record.state.get("resume") and self._check_permitted(repo, record, tree, admission, reviewed_paths):
            # Only a run the operator resumed in place looks here, and admission was decided again just now.
            suite = (module_argv is None and not ui_tests and measures_inventory(admission)
                     and type(self.runner) is LocalRunner)
            kept = self._kept_check(repo, record, tree, check, kept_as, admission if suite else None, coverage)
            if kept:
                record.note("check_reused", tree=tree, name=check.name, kind=check.kind)
                return kept
        record.note("check_start", tree=tree, name=check.name, kind=check.kind, argv=check.argv, timeout=check.timeout)
        invoked = False
        examples = []
        started = None
        elapsed = None
        # The owner's options apply to the suite itself, not to a comparison narrowed to one module.
        suite = module_argv is None and not observe and not ui_tests and admission.suite_options()
        groups, listed, whole = {}, None, ""
        progress = self._progress(record, tree, admission)
        hidden, filled = False, None
        try:
            if not self._check_permitted(repo, record, tree, admission, reviewed_paths):
                raise Stop("This snapshot contains material outside this check's approved inputs.", category="policy")
            if check.regression_cases:
                examples = literal_cases(repo, tree, check.regression_cases)
            if suite:
                groups, listed, whole = self._groups(repo, record, tree, admission, coverage)
            stores = self._file_stores(repo, record, tree, admission) if groups else ()
            with SHARED.check(self._waiting(record), record.ended) as turn, (
                    nullcontext() if groups else repo.snapshot(tree, record.directory)) as snapshot:
                invoked = True
                started = time.monotonic()
                if groups:
                    rows = suites.finished(stores, groups, admission.timeout)
                    carried = dict(files=len(rows), tests=sum(len(row["unittest_outcomes"]) for row in rows.values()),
                                   seconds=round(sum(row["elapsed_seconds"] for row in rows.values()), 1),
                                   ) if rows else {}
                    if rows:
                        rows = {path: dict(row, check_id=self.check_ids[check.name], tree=tree) for path, row in rows.items()}
                        record.note("test_files_kept", name=check.name, tree=tree, **carried)
                    result, waiting = self._run_groups(repo, record, tree, check, groups, progress, rows, stores, turn)
                elif observe:
                    approved = record.state.get("approved_test_tree")
                    grant = record.state.get("approved_call_observation") or {}
                    if not (module_argv and approved and grant.get("version") == 1 and grant.get("tree") == approved
                            and grant.get("base") == record.state["base"] and grant.get("examples") == observe["examples"]
                            and admission.name in grant.get("checks", ())
                            and admission.name in record.state.get("approved_check_names", [])
                            and type(self.runner) is LocalRunner and (tree == approved or (reviewed_paths and
                            tree == repo.overlay_tests(record.state["base"], approved, reviewed_paths, record.directory)))):
                        raise Stop("This call observation is outside the reviewed comparison.", category="policy")
                    result = self.runner.run(check, snapshot, observe=observe)
                else:
                    result = self._runner_result(check, snapshot, progress)
                    hidden = not ui_tests and self._hides_results(check, result)
                    if hidden:
                        # Within the check's one time limit. What the first run showed stays the evidence.
                        left = int(check.timeout - (time.monotonic() - started - turn.waited))
                        if left >= 1:
                            record.note("check_again", name=check.name, tree=tree, reason="Printed text hid results.")
                            with repo.snapshot(tree, record.directory) as fresh:
                                again = self._valid_result(self.runner.run(replace(check, timeout=left), fresh, progress=progress, apart=True))
                            filled = self._filled(check, result, again)
                elapsed = round(time.monotonic() - started - turn.waited, 1)
            result = self._valid_result(result)
        except Stop as exc:
            result = Result(None, "", str(exc), stopped="output" if str(exc).startswith("Check output exceeded") else "")
        except Exception as exc:
            result = Result(None, "", f"Command adapter failed ({type(exc).__name__})")
        if groups and invoked and result.output_complete:
            outcome = self._row(check, tree, Result(None, ""), invoked, elapsed)
            outcome.pop("inventory_diagnostic", None)
            outcome.update(suites.merged(rows, [name for names in groups.values() for name in names], waiting))
            outcome["error"] = (result.error or outcome["error"])[:2000]
            if carried:
                outcome.update(files_kept=carried, ran_seconds=elapsed)
                # What the whole suite takes, so that a later estimate or comparison is not told a part of it.
                outcome["elapsed_seconds"] = round(elapsed + carried["seconds"] / max(1, admission.workers), 1)
            outcome["groups"] = [dict(module=path, **{key: rows[path][key] for key in (
                "code", "tests_run", "tests_skipped", "elapsed_seconds", "output_digest")}, **(
                    {"kept_from": rows[path]["kept_from"]} if "kept_from" in rows[path] else {})) for path in sorted(rows)]
            if outcome["code"] is None:
                self._keep_partial(record, check, tree, self._partial_groups(rows, elapsed), outcome,
                                   sum(map(len, groups.values())))
            result = replace(result, code=outcome["code"], output=outcome["output"])
            outcome["output"] = suites.shown(rows, 14000)
            outcome["result"] = check_setup.classify(check, result, outcome)
        else:
            outcome = self._row(check, tree, result, invoked, elapsed, snapshot=snapshot if invoked else None,
                                examples=examples, ui_tests=ui_tests, observe=observe, outcomes=filled)
            if hidden and not filled:
                outcome["inventory_diagnostic"] = outcome.get("inventory_diagnostic", "") + self.HIDDEN
            if outcome["code"] is None and result.partial and outcome["verification_evidence"] == "unittest":
                self._keep_partial(record, check, tree, partial_run(result.partial, elapsed), outcome,
                                   len(listed["tests"]) if listed else None)
        if suite:
            if listed:
                outcome["collected"] = len(listed["tests"])
            if coverage and coverage["level"] == "focused":
                outcome["coverage"] = coverage_statement(outcome, coverage)
            if whole:
                outcome["ran_whole"] = whole
        record.note("check_result", **outcome)
        if (kept_as and invoked and outcome["code"] == 0 and not outcome["error"]
                and outcome.get("inventory_complete", True)):
            # Kept as observed, before any caller annotates it. Only a completed, passing run is ever reused: a
            # failure is observed again.
            kept = self._kept_checks(record)
            found = dict(self._kept_identity(record, kept_as), outcome=json.loads(json.dumps(outcome)))
            kept[kept_as] = dict(found, digest=suites.record_digest(found))
            save(record.directory / self.KEPT_CHECKS, kept)
        return outcome

    @staticmethod
    def _waiting(record, role=None):
        """Records that this task waits for a place another one holds, for which, and that it goes on."""
        who = {"role": role} if role else {}
        return lambda limit: record.note("waiting", waiting_for=limit, **who) if limit else record.note("waited", **who)

    HIDDEN = " Text that a test prints into its result line can hide the result. A second run with printed text kept apart did not settle it, or there was no time for one."

    def _hides_results(self, check, result):
        """Whether a completed unittest run counted more tests than its lines show: a test printed into its result line.
        Not where the printed text itself is read as evidence, or the command lists no tests."""
        if (type(self.runner) is not LocalRunner or check.failure_line or check.ui_probe or not _python_module(check.argv, "unittest")
                or not {"-v", "--verbose"} & set(check.argv) or not isinstance(result, Result) or not result.output_complete
                or result.code not in (0, 1)):
            return False
        evidence = check_evidence(check, result)
        return evidence["verification_evidence"] == "unittest" and (evidence["tests_run"] or 0) > len(test_outcomes(result.output))

    @staticmethod
    def _filled(check, first, again):
        """The outcome of every test of the first run, with those that printed text hid taken from a second run with that
        text kept apart. None when that one lacks a test itself or differs from the first in anything both show."""
        def seen(result):
            summary, cases = _last_unittest_summary(result.output), test_outcomes(result.output)
            return (result.code, summary and summary.groups(), check_evidence(check, result)["tests_run"]), {
                name: dict(case, status=case["status"].split(" ")[0] if case["status"].startswith("skipped") else case["status"])
                for name, case in cases.items()}
        if not again.output_complete:
            return None
        def listed(cases, name):  # unittest lists every failure below the results, where a printed line hides none.
            return tuple(cases.get(name, {}).get(kind, 0) for kind in ("failures", "errors"))
        (whole, shown), (repeated, every) = seen(first), seen(again)
        if (whole != repeated or len(every) != whole[2] or any(case["status"] == "ambiguous" for case in every.values())
                or any(listed(every, name) != listed(shown, name) for name in set(every) | set(shown))
                or any(every.get(name) != case for name, case in shown.items() if case["status"] != "ambiguous")):
            return None
        return dict(test_outcomes(again.output), **{
            name: case for name, case in test_outcomes(first.output).items() if case["status"] != "ambiguous"})

    def _runner_result(self, check, snapshot, progress):
        # Only RockFlow's own runner reports what a check printed so far. An adapter's runner keeps its own contract.
        if type(self.runner) is LocalRunner:
            return self.runner.run(check, snapshot, progress=progress)
        return self.runner.run(check, snapshot)

    @staticmethod
    def _valid_result(result):
        if not isinstance(result, Result) or (result.code is not None and type(result.code) is not int):
            raise Stop("Command runner must return a Result with an integer exit code or None")
        if type(result.output_complete) is not bool:
            raise Stop("Command runner output_complete must be a boolean.")
        if not isinstance(result.output, str) or not isinstance(result.error, str):
            raise Stop("Command runner output and error must be text")
        if len(result.output.encode("utf-8")) > CHECK_OUTPUT_BYTES or result.output.startswith("[earlier output omitted]"):
            raise Stop("Check output exceeded the evidence limit or was truncated by the runner.")
        return result if isinstance(result.partial, str) else replace(result, partial="")

    def _row(self, check, tree, result, invoked, elapsed, *, snapshot=None, examples=(), ui_tests=(), observe=None, outcomes=None):
        """The engine's record of one completed command: what it reported, and what of that can be read as evidence.
        outcomes: those of every test when printed text hid some in the output (_filled)."""
        evidence = check_evidence(check, result)
        outcomes = outcomes or (test_outcomes(result.output) if evidence["verification_evidence"] == "unittest" else {})
        outcome = {
            "name": check.name, "kind": check.kind, "visibility": check.visibility, "argv": check.argv, "tree": tree,
            "check_id": self.check_ids[check.name], "runner_invoked": invoked,
            "code": result.code, "output": _tail(result.output), "error": (result.error or evidence["evidence_error"])[:2000],
            "executed_argv": result.executed_argv,
            "output_digest": sha256(result.output.encode("utf-8", "surrogatepass")).hexdigest(),
            "timeout": check.timeout, "elapsed_seconds": elapsed, "observed": now(),
            "observed_failure_line": bool(check.failure_line and check.failure_line in result.output.splitlines()),
            **evidence,
        }
        if observe and result.call_observations is not None:
            outcome["call_observations"] = result.call_observations
        if ui_tests:
            # What the declared UI checks reported, read from the complete output: the part kept above for display
            # can have lost a report line, or cut one short.
            outcome["ui_reports"] = ui_observations.reported(result.output, set(ui_tests))
        if check.ui_probe:
            # The project's own probe of the page, read from the complete output.
            outcome["ui_probe"] = ui_requests.read(result.output)
        if evidence["verification_evidence"] == "unittest":
            outcome["unittest_outcomes"] = outcomes
            outcome["errors_attributed"] = errors_attributed(result.output, outcomes)
            outcome["inventory_complete"] = (
                result.output_complete is True and (result.code in (0, 1) or (result.code == 5 and evidence["tests_run"] == 0))
                and not result.error and evidence["tests_run"] == len(outcomes)
                and evidence["tests_skipped"] == sum(row["status"].startswith("skipped") for row in outcomes.values())
                and not any(row["status"] == "ambiguous" for row in outcomes.values()))
            if not outcome["inventory_complete"]:
                outcome["inventory_diagnostic"] = inventory_diagnostic(
                    result.output, outcomes, evidence["tests_run"], result.output_complete)
            if outcome["inventory_complete"] and invoked and result.code == 1 and check.visibility != "hidden":
                outcome["assertion_sites"] = assertion_sites(result.output, snapshot, self.cfg, self.hidden_paths)
            if outcome["inventory_complete"] and "passed" not in outcome.get("test_counts", {}):
                statuses = [r["status"] for r in outcomes.values()]
                outcome.update(count_source="unittest identities", test_counts={
                    "passed": statuses.count("ok"), "failed": statuses.count("FAIL"),
                    "errored": statuses.count("ERROR"), "skipped": sum(s.startswith("skipped") for s in statuses)})
        if check.regression_cases:
            statuses = observed_cases(check, examples, outcomes)
            outcome["literal_outcomes"] = statuses
            gaps = [name for name, status in statuses.items() if status != "ok"]
            if result.code == 0 and gaps:
                outcome["error"] = "Missing passing evidence for regression examples: " + ", ".join(gaps)
        outcome["result"] = check_setup.classify(check, result, outcome)
        return outcome

    # ------------------------------------------------------------------ how much of a suite runs, and in which groups
    def _collect(self, repo, record, tree, check):
        """(what this check collects on this tree, why it could not be listed). Lists tests; runs none of them."""
        key = (tree, check.name)
        if key not in self.collected:
            if not self._check_permitted(repo, record, tree, check):
                raise Stop("This snapshot contains material outside this check's approved inputs.", category="policy")
            files = [path for path in repo.entries(tree) if path.endswith(".py")]
            plan = dict(suites.plan(check, files), environment=False)
            with repo.snapshot(tree, record.directory) as snapshot:
                # Only a check beside the implementer can end early: see _end_original.
                found, error = self.runner.collect(check, snapshot, plan, **(
                    {"progress": self._progress(record, tree, check)} if isinstance(record, Aside) else {}))
            self.collected[key] = suites.valid(found), error or "The collector's answer could not be read."
            record.note("tests_collected", name=check.name, tree=tree,
                        **({"collected": len(found["tests"])} if self.collected[key][0] else {"error": error[:600]}))
        return self.collected[key]

    def _groups(self, repo, record, tree, check, coverage):
        """({test file: its tests} to run by themselves, what the check collects, why the whole command runs instead)."""
        if type(self.runner) is not LocalRunner:
            return {}, None, "This project's own runner runs the whole command."
        focused = coverage and coverage["level"] == "focused"
        listed, error = self._collect(repo, record, tree, check)
        if not (check.workers or focused):
            return {}, listed, ""
        modules = suites.divided(listed)
        if modules is None:
            why = ("The tests could not be listed: " + error if listed is None else
                   "Its test files collect other tests one by one than together, so they ran in one process.")
            if focused:
                raise Stop(f"{check.name}: {why}", category="verification")
            return {}, listed, why
        if focused:
            lost = sorted(set(self._collect(repo, record, record.state["base"], check)[0]["tests"]) - set(listed["tests"]))
            if lost:
                raise Stop("Previously collected tests are no longer collected: " + ", ".join(lost[:12]),
                           category="verification")
            modules = {path: names for path, names in modules.items() if path in coverage["modules"]}
        return modules, listed, ""

    def _coverage(self, repo, record, check, base, paths):
        """How much of this check's suite a change of these paths needs: the owner's areas, or all of it."""
        if check.name in record.state.get("forced_checks", ()):
            return suites.full("This check reproduced the defect being repaired, so all of it decides.")
        reader = self.repository(self.cfg.repo)  # Reading the project's files is not an event of this run.
        found = suites.decide(check, sorted(paths), reader.entries(base),
                              lambda path: reader.git("cat-file", "blob", f"{base}:{path}",
                                                      max_stdout=suites.SOURCE_LIMIT + 1), self.project_tests)
        if found["level"] == "full":
            return found
        if type(self.runner) is not LocalRunner:
            return suites.full("This project's own runner runs the whole command.")
        modules = suites.divided(self._collect(repo, record, base, check)[0])
        if modules is None:
            return suites.full("The original's test files cannot be run one by one.")
        empty = [path for path in found["modules"] if path in reader.entries(base) and path not in modules]
        return suites.full(f"{empty[0]} collects no test on the original.") if empty else found

    def _file_stores(self, repo, record, tree, check):
        """[(folder, whether its rows may be used, the run)] where the finished test files of this check on this tree are kept.

        In the run itself, for Continue on the identical tree. And, where the owner allows a baseline to be used again,
        with the baselines: a file that passed on a tree need not run again when that exact tree is the original of a
        run, which after Accept it is. A candidate is never answered from there, only from its own run.
        """
        if type(self.runner) is not LocalRunner:
            return []
        what = dict(_definition(check), focused=None, workers=None)
        own = record.directory / "test_files" / _digest(dict(
            tree=tree, check=what, configuration=self.context["checks"], harness=suites.harness(Path(suites.__file__).parent)))
        stores = [(own, bool(record.state.get("resume")), record.state.get("id", ""))]
        key = self._baseline_key(repo, record, check, None, tree=tree, files=True) if check.reuse_baseline is not None else None
        if key:
            stores.append((self.cfg.storage / "baselines" / key, tree == record.state["base"], record.state.get("id", "")))
        return stores

    def _run_groups(self, repo, record, tree, check, groups, progress, rows, stores, turn):
        """Run each test file's tests in a process of its own, several at a time, until the check's one time limit.
        rows holds the files that finished on this exact tree before; each one that finishes now is added and kept.

        Every group has a checkout of its own, made for it: what one writes no other ever sees. Returns (a result for
        the whole, the files whose group never started).
        """
        known = {row["module"]: row["elapsed_seconds"] for row in (
            (record.state.get("baseline_checks") or {}).get(check.name) or {}).get("groups", ())}
        # The longest first, by an earlier measurement or by their number of tests, so that none is left for last.
        waiting = sorted(groups.keys() - rows.keys(), key=lambda path: (-known.get(path, 0), -len(groups[path]), path))
        size, deadline = max(1, min(check.workers or 1, len(waiting))), time.monotonic() + check.timeout
        printed, ended, hidden = {}, [], {}

        def group(path, snapshot):
            def reported(output):
                if ended:
                    raise Stop("The check ended.")  # Ends this group's process as well.
                printed[path] = output

            left = max(1, int(deadline - time.monotonic()))
            part, began = replace(check, argv=suites.group_command(check, path), timeout=left), time.monotonic()
            result = self._valid_result(self.runner.run(part, snapshot, progress=reported, **(
                {"apart": True} if path in hidden else {})))
            hides, filled = path not in hidden and self._hides_results(part, result), None
            if path in hidden:  # What the first run showed stays the evidence.
                first, snapshot, took = hidden[path]
                result, filled, began = first, self._filled(part, first, result), began - took
            row = self._row(part, tree, result, True, round(time.monotonic() - began, 1), snapshot=snapshot, outcomes=filled)
            if path in hidden and not filled:
                row["inventory_diagnostic"] = row.get("inventory_diagnostic", "") + self.HIDDEN
            if row["code"] is None and result.partial:
                row["partial_run"] = partial_run(result.partial, row["elapsed_seconds"])
            row["stopped"] = result.stopped
            return row, (result, snapshot, time.monotonic() - began) if hides else None

        with ExitStack() as stack:
            checkouts = stack.enter_context(ExitStack())
            pool = stack.enter_context(ThreadPoolExecutor(size))
            # Undone in reverse: the groups end, the pool joins them, and only then do the checkouts go.
            stack.callback(ended.append, True)
            running = {}
            while waiting or running:
                if waiting and time.monotonic() < deadline and turn.wanted():  # Another project's check goes first; that time is not this check's.
                    if not running:
                        deadline += turn.give()
                while waiting and len(running) < size and time.monotonic() < deadline and not (running and turn.wanted()):
                    path, checkout = waiting.pop(0), checkouts.enter_context(ExitStack())
                    snapshot = checkout.enter_context(repo.snapshot(tree, record.directory))
                    running[pool.submit(group, path, snapshot)] = path, checkout
                if not running:
                    break
                busy, since = len(running), time.monotonic()
                ready = wait(running, timeout=1, return_when=FIRST_COMPLETED).done
                checkpoint()
                if waiting and turn.wanted():  # Its idle workers make room for the other check: not its own time either.
                    deadline += (time.monotonic() - since) * (size - busy) / size
                for future in ready:
                    path, checkout = running.pop(future)
                    row, hides = future.result()
                    checkout.close()  # Refuses a group that changed a tracked file, then removes the checkout.
                    if hides and time.monotonic() < deadline:
                        hidden[path] = hides
                        waiting.insert(0, path)
                        record.note("check_again", name=check.name, tree=tree, module=path, reason="Printed text hid results.")
                        continue
                    rows[path] = row
                    suites.keep_file(stores, path, rows[path])
                done = sum(len(row["unittest_outcomes"]) for row in rows.values())
                progress(b"", done + sum(len(test_outcomes(text.decode("utf-8", "replace")))
                                         for path, text in list(printed.items()) if path not in rows),
                         sum(map(len, groups.values())))
        late = bool(waiting) or any(row["stopped"] == "timeout" for row in rows.values())
        error = next((row["error"] for row in rows.values() if row["code"] is None and row["stopped"] != "timeout"), "")
        if late:
            error = f"Timed out after {check.timeout} seconds"
        return Result(None if late or error else 0, "", error, output_complete=True,
                      stopped="timeout" if late else "output" if error else ""), waiting

    @staticmethod
    def _partial_groups(rows, elapsed):
        """The partial run of a check whose groups did not all complete: finished groups count in full."""
        statuses, running = {}, []
        for row in rows.values():
            part = row.get("partial_run") or {"statuses": {
                name: case["status"] for name, case in row["unittest_outcomes"].items()}}
            statuses.update(part["statuses"])
            running += [part["running"]] if part.get("running") else []
        return dict(completed=len(statuses), statuses=statuses, last_completed=None,
                    running=", ".join(sorted(running)[:4]) or None, elapsed_seconds=elapsed)

    def _progress(self, record, tree, check):
        """Report a running check: tests done, of how many when that is known, and the time left when it was measured.

        The estimate is the time the same tests took on the original in this run. Without one, none is given.
        """
        began, last = time.monotonic(), [0.0]
        original = (record.state.get("baseline_checks") or {}).get(check.name) or {}
        measured = original if tree != record.state.get("base") and original.get("inventory_complete") else {}

        def progress(output, done=None, total=None):
            if record.ended():
                raise Stop("This check is no longer needed.")  # Ends its processes as well.
            elapsed = time.monotonic() - began
            if elapsed - last[0] < PROGRESS_SECONDS:
                return
            last[0] = elapsed
            details = dict(name=check.name, elapsed_seconds=int(elapsed), timeout=check.timeout)
            if check.visibility != "hidden":
                done = len(test_outcomes(output.decode("utf-8", "replace"))) if done is None else done
                details.update(done=done)
                total = total or len(measured.get("unittest_outcomes") or ())
                if total >= done and total:
                    details["total"] = total
            left = (measured.get("elapsed_seconds") or 0) - elapsed
            if left > 0:
                details["remaining_seconds"] = int(left)
            record.note("check_progress", **details)
        return progress

    def _same_environment(self, record):
        """Forget the results this run kept when what its checks run with changed since. Its candidate stays, and so
        does the approval to run that exact candidate: they do not depend on it. Both versions are observed again.
        What cannot be told completely may have changed unseen, so nothing observed with it is kept either."""
        if type(self.runner) is not LocalRunner:
            return
        state, seen = record.state, {}
        for check in self.checks.values():
            if check.argv[0] not in seen:
                seen[check.argv[0]] = self.runner.fingerprint(check)
        # Added only when configured, so other projects' recorded value stays comparable.
        unknown = any(not found.get("complete") for found in seen.values())
        used = sorted({name for check in self.checks.values() for name in check.reuse_baseline or ()})
        if used:
            seen["programs"] = [suites.programs([name]) for name in used]
            unknown = unknown or None in seen["programs"]
        found, before = _digest(seen), state.get("check_environment")
        state["check_environment"] = found
        if unknown or before not in (None, found):
            dropped = sorted(field for field in ("baseline_checks", "original_checks") if state.pop(field, None))
            (record.directory / self.KEPT_CHECKS).unlink(missing_ok=True)
            shutil.rmtree(record.directory / "test_files", ignore_errors=True)
            if dropped or before is not None:
                record.note("environment_changed", dropped=dropped)

    def _run_original(self, repo, record, check, coverage=None):
        """This check on the original: a passing result seen earlier while everything it depended on is unchanged, when
        the owner allows that, or a new run. Only the original is ever answered this way, never a candidate."""
        base = record.state["base"]
        path = key = None
        if check.reuse_baseline is not None and type(self.runner) is LocalRunner:
            key = self._baseline_key(repo, record, check, coverage)
        if key:
            path = self.cfg.storage / "baselines" / f"{key}.json"
            kept = self._kept_baseline(path, check)
            if kept:
                listed = self._collect(repo, record, base, check)[0]
                expected = listed["tests"]
                if coverage and coverage["level"] == "focused":
                    expected = [name for module in coverage["modules"] for name in listed["modules"].get(module, ())]
                # The record names the key it was kept under. What it shows must also be the tests this run needs.
                if kept["outcome"].get("collected") == len(listed["tests"]) and suites.passed(kept["outcome"], expected):
                    record.note("baseline_reused", name=check.name, tree=base, run=kept["run"], time=kept["time"])
                    # Observed on a commit with the same files. The result now belongs to this run's exact base.
                    return dict(kept["outcome"], tree=base, timeout=check.timeout, check_id=self.check_ids[check.name],
                                reused_from=dict(run=kept["run"], time=kept["time"], base=kept["outcome"]["tree"]))
        began = now()
        outcome = self._run_check(repo, record, base, check, coverage=coverage)
        self._keep_baseline(record, path, outcome, began)
        return outcome

    @staticmethod
    def _keep_baseline(record, path, outcome, began):
        """Kept with the time it was observed: the oldest one when some of its files were kept from before.

        A result this run already had before began is not kept. It may come from before a Continue, so nobody can tell
        that what it ran with is what the key says.
        """
        if (path and outcome.get("observed", "") >= began and outcome["result"] in check_setup.VERIFIED
                and outcome.get("inventory_complete") and "collected" in outcome):
            path.parent.mkdir(mode=0o700, exist_ok=True)
            seen = min([outcome["observed"], *(
                row["kept_from"]["time"] for row in outcome.get("groups", ()) if "kept_from" in row)])
            found = dict(version=2, key=path.stem, run=record.state.get("id", ""), time=seen,
                         outcome=json.loads(json.dumps(outcome)))
            save(path, dict(found, digest=suites.record_digest(found)))

    def _check_candidate(self, repo, record, tree, check, coverage):
        """This check on the candidate: always run. A whole suite that passes is kept as what these exact files show,
        so once the candidate is accepted its tree does not have to be observed again as the next run's original."""
        whole = (check.reuse_baseline is not None and type(self.runner) is LocalRunner and not check.workers
                 and not (coverage and coverage["level"] == "focused"))
        key = self._baseline_key(repo, record, check, coverage, tree=tree) if whole else None  # Before it runs.
        began = now()
        outcome = self._run_check(repo, record, tree, check, coverage=coverage)
        self._keep_baseline(record, key and self.cfg.storage / "baselines" / f"{key}.json", outcome, began)
        return outcome

    def _still_failing(self, repo, record, tree, selected):
        """The result of the test files that failed on the last checked candidate, when one still fails here, or None.

        Only where the suite runs file by file: a file of a suite in one process can depend on those before it. The
        complete check would then only say the same again. Once these files pass, it runs as always and alone decides.
        """
        last = next((attempt["checks"] for attempt in reversed(record.state["attempts"][:-1]) if attempt.get("checks")), ())
        for row in last:
            check = self.checks[row["name"]]
            covered = (record.state.get("verification_coverage") or {}).get(check.name) or {}
            if not (check.workers or covered.get("level") == "focused"):
                continue  # The complete check of this candidate is one process, also when the last one was not.
            if (check not in selected or not measures_inventory(check) or check.visibility == "hidden" or check.regression_cases
                    or check.ui_probe or row["code"] != 1 or (row.get("suite_seconds") or row["elapsed_seconds"] or 0) < SUITE_SECONDS
                    or type(self.runner) is not LocalRunner or not (row.get("groups") or row.get("narrowed"))):
                continue
            failed = {name for name, case in row["unittest_outcomes"].items() if case["status"] in ("FAIL", "ERROR")}
            listed = self._collect(repo, record, tree, check)[0]
            modules = sorted(path for path, names in (suites.divided(listed) or {}).items() if failed & set(names))
            for path in modules[:4]:
                found = self._run_check(repo, record, tree, check, module_argv=suites.group_command(check, path))
                again = sorted(name for name, case in found.get("unittest_outcomes", {}).items()
                               if name in failed and case["status"] in ("FAIL", "ERROR"))
                if found["code"] == 1 and again:
                    others = [module for module in modules if module != path]
                    found.update(narrowed=[path], suite_seconds=row.get("suite_seconds") or row["elapsed_seconds"], coverage=(
                        f"These tests failed before and still fail, so only {path} was run. " + (
                            f"{', '.join(others[:6])} also failed before and were not run again yet. " if others else "")
                        + "The complete check runs once they pass."))
                    record.note("still_failing", name=check.name, tree=tree, module=path, tests=again[:12])
                    return found
        return None

    # ------------------------------------------------------------------ the original beside the implementer
    def _observe_original(self, record, needed, beside):
        """Run these checks on the original: [(check, its coverage)]. beside: the implementer is asked next, and does
        not have to wait for a suite that takes long. Nothing of a candidate runs before the result is complete."""
        wanted = {check.name: (covered or {}).get("modules") for check, covered in needed}
        if self.observing and self.observing.wanted != wanted:
            self._end_original()  # A revised plan needs other tests.
        if not needed:
            return
        if not beside or type(self.runner) is not LocalRunner:  # Another runner may not expect two calls at once.
            self._end_original()
            repo = self.repository(self.cfg.repo, record)
            for check, covered in needed:
                self._measured(record.state, check.name, self._run_original(repo, record, check, covered), covered)
            return
        fresh = not self.observing
        if fresh:
            def observing(check, covered):
                return check.name, lambda aside: self._run_original(
                    self.repository(self.cfg.repo, aside), aside, check, covered)
            self.observing = _Beside(Aside(record), wanted, [observing(*row) for row in needed])
        self._join_original(record, needed, ORIGINAL_SECONDS if fresh else 0)  # Waited for once.

    @staticmethod
    def _measured(state, name, row, covered):
        state["baseline_checks"][name] = row
        if covered and covered["level"] == "focused":
            row["coverage_modules"] = covered["modules"]

    def _join_original(self, record, needed, seconds=None):
        """Take over what the original's checks showed. Without seconds, wait until all of them are done."""
        beside = self.observing
        if beside is None:
            return
        if seconds is None and beside.thread.is_alive():
            record.note("original_wait", names=[check.name for check, _ in needed])
        until = None if seconds is None else time.monotonic() + seconds
        while beside.thread.is_alive() and (until is None or time.monotonic() < until):
            checkpoint()
            beside.thread.join(0.2 if until is None else min(0.2, max(0, until - time.monotonic())))
        if beside.thread.is_alive():
            record.note("original_beside", names=[check.name for check, _ in needed])
            return
        self.observing = None
        if beside.error:
            raise beside.error
        for check, covered in needed:
            self._measured(record.state, check.name, beside.rows[check.name], covered)
        record.note("original_measured", names=sorted(beside.rows))

    def _end_original(self):
        """Stop checks of the original that nothing waits for any more. Test files that finished stay kept."""
        beside, self.observing = self.observing, None
        if beside:
            beside.aside.end()
            beside.thread.join()

    def _require_original(self, record, repo, selected):
        """Stop when no candidate can be compared with what the original's checks showed."""
        state, baseline = record.state, record.state["baseline_checks"]
        for check in selected:
            # A run that never completed says nothing about the original, and no candidate can be compared with it.
            # Continue runs it again.
            original = baseline.get(check.name) or {}
            if measures_inventory(check) and original["code"] is None:
                raise Stop(f"{check.name} did not complete on the original code, so no candidate could be compared "
                           f"with it. {original['error']} " + (
                               "The candidate is kept as staged." if state.get("checkpoint") else "Nothing was "
                               "implemented.") + " Continue runs it again." + self._more_time(check, original),
                           category="verification")
            if measures_inventory(check) and not original.get("inventory_complete"):
                raise self._original_incomplete(check, original)
            if measures_inventory(check) and original.get("result") == "no_tests":
                self._collected_none(record, repo, check)

    def _baseline_key(self, repo, record, check, coverage, *, tree=None, files=False):
        """The identity of everything a baseline result depended on, or None when some of it cannot be told.
        files: of the results of single test files, which do not depend on how many ran beside them."""
        tree = tree or record.state["base"]
        programs, environment = suites.programs(check.reuse_baseline), self.runner.fingerprint(check)
        why = ("A program its tests use is not on this host." if programs is None else
               "Part of what it runs with cannot be told." if not environment["complete"] else
               "" if self._collect(repo, record, tree, check)[0] else "Its tests could not be listed.")
        if why:
            record.note("baseline_not_reusable", name=check.name, reason=why)
            return None
        return _digest(dict(
            tree=repo.head(tree + "^{tree}"), **({"files": True} if files else {}),
            check=dict(_definition(check), focused=None, **({"workers": None} if files else {})),
            modules=coverage["modules"] if coverage and coverage["level"] == "focused" else None,
            environment=environment, programs=programs,
            harness=suites.harness(Path(suites.__file__).parent)))

    @staticmethod
    def _kept_baseline(path, check):
        """An intact, recent, passing result that fits the check's present time limit, or None."""
        try:
            kept = load(path)
            age = datetime.fromisoformat(now()) - datetime.fromisoformat(kept["time"])
            outcome = kept["outcome"]
            usable = ((kept["version"], kept["key"]) == (2, path.stem) and kept["digest"] == suites.record_digest(kept)
                      and 0 <= age.total_seconds() <= suites.BASELINE_HOURS * 3600 and outcome["code"] == 0
                      and not outcome["error"] and outcome["inventory_complete"] is True
                      and outcome["result"] in check_setup.VERIFIED and outcome["elapsed_seconds"] <= check.timeout)
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            return None  # Missing or damaged: the original is run.
        return kept if usable else None

    @staticmethod
    def _keep_partial(record, check, tree, partial, outcome, expected=None):
        """Keep what a check that ran out of time had shown, apart from every field that is read as evidence."""
        statuses = partial.pop("statuses")
        if check.visibility == "hidden":
            partial = {key: partial[key] for key in ("completed", "elapsed_seconds")}
        else:
            if expected:
                partial["expected"] = expected
            name = f"partial-{outcome['check_id']}-{tree[:12]}.json"
            save(record.directory / name, dict(partial, name=check.name, tree=tree, timeout=check.timeout,
                                               completed=statuses, note="Diagnosis of a run that did not complete. "
                                                                        "It is not evidence that any test passes."))
            partial["record"] = name
        outcome["partial_run"] = partial
        outcome["error"] = (outcome["error"].rstrip(". ") + ". " + partial_statement(partial))[:2000]

    def _out_of_time(self, rows, baseline):
        """The checks that ran out of time on the candidate, when that is all that is wrong and the original needed more
        than half the limit too. A faster original, or none measured, points at the change: the implementer corrects it."""
        if any(row.get("result") != "timed_out" for row in rows):
            return []
        for row in rows:
            before = baseline.get(row["name"]) or {}
            if before.get("code") is None or (before.get("elapsed_seconds") or 0) * 2 <= row["timeout"]:
                return []
        return rows

    def _more_time(self, check, row):
        """What helps a check that ran out of time, from what this run of it showed and how the owner lets it run."""
        if row.get("groups"):
            slowest = sorted(row["groups"], key=lambda group: -(group["elapsed_seconds"] or 0))[:3]
            said = (f" The {len([g for g in row['groups'] if g['code'] == 0])} test files that passed are kept: "
                    "Continue runs only the others. Slowest: " + ", ".join(
                        f"{group['module']} ({group['elapsed_seconds'] or 0:.0f} s)" for group in slowest) + ".")
        elif measures_inventory(check) and check.visibility == "visible" and not check.workers:
            said = (f' With "workers": 1 in the settings of {check.name}, each test file runs by itself, and Continue '
                    "goes on from the files that finished instead of starting over.")
        else:
            said = ""
        return said + (f" If {check.name} needs longer, raise its time limit in the project's settings. That ends this "
                       "run's evidence, so revalidate the kept candidate afterwards, or send the request again if there is none.")

    def validate_checks(self):
        """Run every configured check once on the base branch as it is, and say what each one really showed.

        For the operator, before a new command is relied on. The project is not changed, no model is called, and the
        report authorizes nothing: every candidate is still checked on its own.
        """
        repo = self.repository(self.cfg.repo)
        base = repo.resolve(self.cfg.base)
        directory = self.cfg.storage / "check-runs" / run_id()
        directory.mkdir(mode=0o700, parents=True)
        record = Record(directory, {"kind": "check_validation", "base": base, "created": now(), "policy": self.policy,
                                    **self.recorded_context()})
        rows = [self._run_check(repo, record, base, check) for check in self.cfg.checks]
        for row in rows:
            row["verified"] = row["result"] in check_setup.VERIFIED
        return record.finish("checked", checks=rows,
                             coverage=check_setup.coverage(self.cfg.checks, rows, repo.entries(base)))

    def list_checks(self, paths=()):
        """List what each unittest discovery check collects on the base branch, and how much of it a change of these
        paths would run. No test runs and no model is called, so this claims nothing about any test."""
        repo = self.repository(self.cfg.repo)
        base = repo.resolve(self.cfg.base)
        directory = self.cfg.storage / "check-runs" / run_id()
        directory.mkdir(mode=0o700, parents=True)
        record = Record(directory, {"kind": "check_listing", "base": base, "created": now(), "policy": self.policy,
                                    **self.recorded_context()})
        rows = []
        for check in self.cfg.checks:
            if not measures_inventory(check) or type(self.runner) is not LocalRunner:
                continue
            listed, error = self._collect(repo, record, base, check)
            names = listed["tests"] if listed else []
            rows.append(dict(name=check.name, collected=len(names) if listed else None, error="" if listed else error,
                             unloaded=[name for name in names if check_setup.unloaded(name)],
                             modules=len(suites.divided(listed) or ()),
                             **({"coverage": self._coverage(repo, record, check, base, paths)} if paths else {})))
        return record.finish("listed", checks=rows)

    def _require_collected_tests(self, record, repo):
        """Stop before planning when a mandatory discovery collects nothing although the project has test files.

        The files only say where to look. The check is then really run on the original, and that run decides: a
        project without tests still goes on to its first ones.
        """
        state = record.state
        files = repo.entries(state["base"])
        for check in self.checks.values():
            found = check_setup.discovery(check.argv, files) if measures_inventory(check) else None
            if not found or found["reached"] or not check_setup.alternatives(check.argv, files):
                continue
            baseline = state.setdefault("baseline_checks", {})
            if baseline.get(check.name, {}).get("tree") != state["base"]:
                baseline[check.name] = self._run_original(repo, record, check)
            self._collected_none(record, repo, check)

    # How many other starts are tried before the rest is only named. Each is one run of a check that collected nothing.
    STARTS_TRIED = 12

    def _collecting_start(self, record, repo, check):
        """(another (start, pattern) with which this check really collects tests on the original or None, starts whose
        test files could not be tried or loaded).

        Shown by a run, never read from the files: they can hold tests that unittest does not run at all, and then
        there is no command to correct.
        """
        unread, others = [], check_setup.alternatives(check.argv, repo.entries(record.state["base"]))
        for start, pattern in others[:self.STARTS_TRIED]:
            argv = (*check.argv[:check.argv.index("discover") + 1], "-v", "-b", "-s", start, "-p", pattern)
            row = self._run_check(repo, record, record.state["base"], check, module_argv=argv)
            if any(not check_setup.unloaded(name) for name in row.get("unittest_outcomes", ())) or row["tests_skipped"]:
                return (start, pattern), []
            if row["result"] != "no_tests":
                unread.append(start)
        return None, unread + [start for start, _ in others[self.STARTS_TRIED:]]

    def _collected_none(self, record, repo, check):
        """Stop when this check collected no tests on the original although another start or pattern does.

        Without one it is the project's first suite. That is allowed and recorded: an original without tests
        shows nothing about behavior the candidate has to keep. Only when every place that could hold its tests was
        tried and collected none is that known. Otherwise its suite is unresolved, and the run stops.
        """
        state = record.state
        if state["baseline_checks"][check.name].get("result") != "no_tests" or (
                check.name in state.get("first_suite", ()) and not state.pop("first_suite_unread", None)):
            return
        better, unread = self._collecting_start(record, repo, check)
        if better is None and unread:
            places = "" if check.visibility == "hidden" else " under " + ", ".join(sorted(unread)[:6]) + (
                f" and {len(unread) - 6} more" if len(unread) > 6 else "")
            raise self._early(state, "verification", "original_suite_unresolved", check=check.name, reason=(
                f"{check.name} collected no tests on the original code, and test files{places} could not be tried or "
                "loaded, so whether the project already has a suite is not known"), action=(
                    "Point the test command in the project's settings at the project's tests (-s DIRECTORY, -p PATTERN), or "
                    "correct what keeps them from loading, then send the request again. Only a project whose test files "
                    "collect nothing anywhere starts its first suite."), continuable=False)
        if better is None:
            state["first_suite"] = sorted({*state.get("first_suite", ()), check.name})
            return
        hidden = check.visibility == "hidden"
        found = check_setup.discovery(check.argv, repo.entries(state["base"]))
        where = "" if hidden or not found else (
            (f" ({', '.join(found['unreached'][:4])})" if found["unreached"] else "") + f". It starts in {found['start']} "
            f"with the pattern {found['pattern']}." + "".join(" " + w for w in found["warnings"]))
        options = f"-s {shlex.quote(better[0])}" + (
            f" -p {shlex.quote(better[1])}" if better[1] != "test*.py" or found and found["pattern"] != "test*.py" else "")
        raise self._early(state, "verification", "no_tests_collected", check=check.name, reason=(
            f"{check.name} collected no tests on the original code, although the project has test files{where}").rstrip("."),
            action="Correct the test command in the project's settings"
            + ("" if hidden else f", for example to discover {options}, which does collect tests")
            + ", then send the request again.", continuable=False)

    @staticmethod
    def _original_incomplete(check, original):
        return Stop(f"{check.name}: original unittest inventory is incomplete. " +
                    (original["error"] or original.get("inventory_diagnostic", "Check verbose discovery.")),
                    category="verification")

    KEPT_CHECKS = "check_results.json"

    def _kept_checks(self, record):
        path = record.directory / self.KEPT_CHECKS
        try:
            kept = load(path) if path.exists() else {}
        except (OSError, ValueError, RecursionError):
            return {}  # An unreadable memo reuses nothing. The checks run.
        return kept if isinstance(kept, dict) else {}

    @staticmethod
    def _kept_identity(record, key):
        """What a kept check was observed with, apart from what its key names."""
        return dict(version=2, key=key, environment=record.state.get("check_environment"),
                    harness=suites.harness(Path(suites.__file__).parent))

    def _kept_check(self, repo, record, tree, check, key, suite, coverage):
        """The result this run kept for exactly this check on this tree, or None when the record does not show, by
        itself, that it completed and passed. suite: the owner's check when it stands for a listed suite, whose tests
        must be exactly those collected now. In doubt the check runs."""
        try:
            kept = self._kept_checks(record)[key]
            row, identity = kept["outcome"], self._kept_identity(record, key)
            if ({name: kept[name] for name in identity} != identity or kept["digest"] != suites.record_digest(kept)
                    or (row["name"], row["tree"], row["argv"], row["check_id"]) != (
                        check.name, tree, list(check.argv), self.check_ids[check.name])
                    or type(row["code"]) is not int or row["code"] != 0 or row["error"] or row["runner_invoked"] is not True
                    or row["result"] not in check_setup.VERIFIED or not row.get("inventory_complete", True)
                    or measures_inventory(check) and "unittest_outcomes" not in row
                    or check.kind == "behavioral" and not (row["tests_run"] or 0) > (row["tests_skipped"] or 0)):
                return None
            if "unittest_outcomes" in row:
                cases, counts = row["unittest_outcomes"], row["test_counts"]
                statuses = [case["status"] for case in cases.values()]
                expected = cases
                if suite:
                    groups, listed, _ = self._groups(repo, record, tree, suite, coverage)
                    if not listed:
                        return None
                    expected = [name for names in groups.values() for name in names] if groups else listed["tests"]
                skipped = sum(status.startswith("skipped") for status in statuses)
                if (not suites.passed(row, expected) or "ok" not in statuses or row["tests_skipped"] != skipped
                        or row["count_source"].startswith("unittest") and [counts[key] for key in (
                            "passed", "skipped", "failed", "errored")] != [statuses.count("ok"), skipped, 0, 0]):
                    return None
            return row
        except (KeyError, TypeError, AttributeError, ValueError, OSError, RecursionError, Stop):
            return None

    def _check_context(self, results):
        evidence = []
        for row in results:
            item = {k: row[k] for k in ("name", "kind", "code", "tests_run", "tests_skipped", "evidence_error",
                                         "verification_evidence", "tree")}
            if row.get("failure_marker_present"):
                item["failure_marker_present"] = True
            if row.get("coverage"):
                item["coverage"] = row["coverage"]
            if self.checks[row["name"]].visibility == "hidden":
                item.update(output="", error="Check execution or evidence error" if row["error"] else "")
            else:
                # A passing run's list of tests tells nobody anything that its counts do not.
                item.update(output=_failing(row["output"])[-2500:] if row["code"] != 0 or row["error"] else row["output"][-300:], error=row["error"])
            evidence.append(item)
        return evidence

    def _run_directory(self, key):
        if not re.fullmatch(r"[0-9]{8}-[0-9]{6}-[0-9a-f]{10}|weekly-[0-9a-f]{24}", key):
            raise Stop("Invalid run ID")
        return self.cfg.storage / "runs" / key

    @staticmethod
    def _analysis(value, inspected, structured=False):
        """Validate an analysis reply. structured: the run asked for the evidence structure, so it is required.

        Without it the structure is optional, but checked whenever it is given, so a record never holds a basis or
        a support list that the engine would misread.
        """
        if "question" in value:
            object_keys(value, ("question",))
            return {"question": text(value["question"], "Analysis question")}
        object_keys(value, ("summary", "findings", "recommendation", "tradeoffs", "open_questions", "verification"),
                    ("alternatives", "support"))
        strings(value.get("alternatives", []), "Alternative recommendation", 8)
        text(value["summary"], "Analysis summary", 4000)
        text(value["recommendation"], "Recommendation", 4000)
        text(value["verification"], "Verification", 4000)
        strings(value["tradeoffs"], "Tradeoff", 12)
        strings(value["open_questions"], "Open question", 12)
        if not isinstance(value["findings"], list) or len(value["findings"]) > 20:
            raise Stop("Analysis findings must be a list of at most 20 entries")
        bases = []
        for finding in value["findings"]:
            object_keys(finding, ("claim", "evidence", "qualification"), ("basis",))
            text(finding["claim"], "Finding", 2000)
            text(finding["qualification"], "Qualification", 2000)
            evidence = strings(finding["evidence"], "Evidence path", 12)
            if not evidence or not set(evidence) <= inspected:
                raise Stop("Each finding must cite a source path inspected during this analysis")
            if "basis" in finding and finding["basis"] not in actions.BASES:
                raise Stop('A finding\'s basis must be "observed", "inferred" or "assumed"')
            bases.append("basis" in finding)
        if structured or any(bases):
            if not all(bases):
                raise Stop('Give every finding a basis: "observed", "inferred" or "assumed"')
        if structured or "support" in value:
            options = 1 + len(value.get("alternatives", []))
            support = value.get("support")
            if (not isinstance(support, list) or len(support) != options
                    or not all(isinstance(numbers, list) and len(set(map(repr, numbers))) == len(numbers)
                               and all(type(number) is int and 1 <= number <= len(value["findings"]) for number in numbers)
                               for numbers in support)):
                raise Stop(f"support must hold {options} list(s), one per option in option order, each with the distinct "
                           f"numbers (1 to {len(value['findings'])}) of the findings that option rests on")
        return value

    @property
    def follow_up_limit(self):
        """The most a follow-up may carry of earlier analyses, in context bytes."""
        return min(continuity.MAX_BYTES, self.cfg.budgets.context_bytes // 4)

    def prior_analysis(self, key):
        """A completed analysis of this project, exactly as recorded, for a follow-up to refer to."""
        state = self.status(key)
        if (state.get("kind") != "analysis" or state.get("status") != "analyzed"
                or state.get("repo") != str(self.cfg.repo)):
            raise Stop("A follow-up needs a completed analysis of this project")
        if "review_preset" in state:
            raise Stop(reviews.SCOPE, category="unsupported")
        self.completed_analysis(state)
        return state

    def completed_analysis(self, state):
        """Check a completed analysis record before anything reads it: its published snapshot when it was answered
        under a contract (a damaged one is refused, never read as an older record), else its recorded reply."""
        if contract.is_contract(state):
            return contract.checked(state)
        self._analysis(state.get("analysis"), set(state.get("inspected_files", [])))
        return None

    def _within_limits(self, prior):
        """Stops work from an answer over a length limit, by what was saved of it and as this project recorded it: an earlier
        version started such work."""
        if not prior:
            return
        contract.within_limits(prior)
        try:
            answer = self.recorded_run(prior["run_id"])
            published = answer.get("published")
            known = published is None or isinstance(published, dict)
            if known and not contract.overlength(published):
                self.completed_analysis(answer)  # A damaged one does not say how long it was.
        except (Stop, OSError, ValueError, LookupError, TypeError, AttributeError):
            published, known = None, False  # Another project's answer, or one no longer there or damaged.
        if contract.overlength(published):
            raise Stop(contract.WORK_TOO_LONG, category="unsupported")
        if not known and prior.get("within_limits") is not True:
            raise Stop(contract.UNKNOWN_LENGTH, category="unsupported")

    def _accept_within_limits(self, trigger):
        """The same for a change that an earlier version already made ready: it and what stands on it are not accepted."""
        try:
            self._within_limits(trigger.get("prior_analysis"))
        except Stop as exc:
            raise Stop(str(exc) + " Its patch, branch and record stay as they are.", category="unsupported") from exc

    def _usable(self, prior):
        """The targets of the option a candidate saved (see items.check_selected), when work may still go on from its answer."""
        targets = contract.check_selected(prior)
        self._within_limits(prior)
        return targets

    def _follow_up(self, reference, base):
        """Check a follow-up reference against the recorded analyses and note which cited files differ at base.

        reference is {"anchor": run, "latest": run?, "focus": {"run", "items"}?}, from trusted code. Nothing is
        recorded here, so a reference that cannot be used stops before a run exists.
        """
        object_keys(reference, ("anchor",), ("latest", "focus"))
        keys = [reference["anchor"]]
        if reference.get("latest") not in (None, reference["anchor"]):
            keys.append(reference["latest"])
        states = [self.prior_analysis(key) for key in keys]
        link = {"anchor": keys[0]}
        if len(keys) == 2:
            link["latest"] = keys[1]
        focus = continuity.focus(reference.get("focus"), states)
        if focus:
            link["focus"] = focus
        repo = self.repository(self.cfg.repo)
        link["sources"] = []
        for state in states:
            outside = continuity.local(state)  # Read-only inputs outside the commit: no commit can compare them.
            tracked = [path for path in continuity.cited(state) if path not in outside]
            link["sources"].append({"run": state["id"], "commit": state["base"],
                                    "changed_files": self._changed(repo, state["base"], base, tracked),
                                    **({"local_files": outside} if outside else {})})
        link["source_changed"] = any(state["base"] != base for state in states)
        return link

    @staticmethod
    def _changed(repo, old, new, paths):
        """The given paths that differ between two commits, including ones that no longer exist."""
        if old == new or not paths:
            return []
        try:
            differing = repo.names("diff", "--name-only", "--no-renames", "-z", old, new, "--", *paths)
        except Stop:
            return list(paths)  # The earlier commit cannot be compared, so no cited file can be shown unchanged.
        return sorted(set(differing).intersection(paths))

    def _keep_guidance(self, record, entry, suffix):
        """Record what guides a run and save the exact words beside it, before any analysis call carries them."""
        state = record.state
        names = [item["id"] for item in entry["selected"]]
        if names:
            state["guidance"] = names  # The names alone, where Step 1 recorded them and older readers look.
        else:
            state.pop("guidance", None)
        state["guidance_selection"] = entry
        if suffix:
            save(record.directory / "guidance.json", {"suffix": suffix, "sha256": entry["suffix_sha256"]})
        record.note("guidance_selected", source=entry["source"], suffix_bytes=entry.get("suffix_bytes", 0),
                    selected=[{field: item.get(field) for field in ("id", "revision", "role")} for item in entry["selected"]])

    @staticmethod
    def _saved_guidance(directory, selection):
        """The suffix a run saved, only if it still matches the digest the run recorded."""
        if not selection.get("selected"):
            return ""
        try:
            suffix = load(directory / "guidance.json")["suffix"]
            if not isinstance(suffix, str) or specialist.digest(suffix) != selection.get("suffix_sha256"):
                raise ValueError("digest")
        except (OSError, ValueError, KeyError, TypeError):
            raise Stop("The guidance text this analysis started with is missing or was changed, so it cannot continue "
                       "with it. Ask again as a new request.", category="guidance") from None
        return suffix

    def _guidance_suffix(self, record):
        """What this run's guidance adds to the analysis instructions: the words it started with, never newer ones."""
        selection = record.state.get("guidance_selection")
        if isinstance(selection, dict):
            return self._saved_guidance(record.directory, selection)
        # Recorded before selections were: Step 1 kept names only, and its text is kept as revision 1.
        entry, suffix = specialist.legacy(specialist.recorded(record.state))
        if suffix:
            self._keep_guidance(record, entry, suffix)
        return suffix

    def _choose_guidance(self, record):
        """Settle the guidance of a run nothing chose for: one small routing-role call, then the narrow keyword.

        The action is already fixed. This runs inside a read-only analysis, reads registered names from the
        reply and nothing else. It is one call, never repeated, and made only while the analysis keeps the calls
        it needs. A failed or unusable reply does not fail the analysis: the keyword decides, and the record
        says the call failed. A provider rate limit stops the run as it stops any call, with nothing chosen
        yet, so the retry asks again.
        """
        state, budgets = record.state, self.cfg.budgets
        choice = specialist.decide(state["request"])
        if choice is not None:  # The operator's own wording settles it, or there is no text to choose from.
            return self._keep_guidance(record, *specialist.freeze(choice))
        named, details = None, {"outcome": "skipped"}
        if budgets.calls_per_run - state.get("model_calls", 0) >= 3:  # The analysis keeps the calls it needs.
            context = {"message": state["request"], "action": "analysis", "selected_project": str(self.cfg.repo),
                       "selected_name": self.cfg.repo.name, "clarifications": [], "recommendation_count": 0,
                       "recommendations": [], "previous_change": None, "assessment_request": None}
            before, calls, started = dict(state.get("token_usage") or {}), state.get("model_calls", 0), time.monotonic()
            try:
                link = state.get("follow_up")
                if link:  # A follow-up is chosen for in the light of what it continues.
                    earlier = self.prior_analysis(link["anchor"])
                    context["assessment_request"] = earlier["request"]
                    if specialist.recorded(earlier):
                        context["assessment_guidance"] = specialist.recorded(earlier)
                named = self._ask("intake", context, None, record, lambda reply: {"guidance": specialist.nominated(reply)},
                                  suffix=specialist.intake_suffix(fixed=True), attempts=1)["guidance"]
                details = {"outcome": "no_decision" if named is None else "decided"}
            except Stop as exc:
                if exc.category == "rate_limit":
                    raise
                details = {"outcome": "failed", "category": exc.category}
                record.note("guidance_selector_failed", category=exc.category, error=str(exc)[:500])
            details.update(calls=state.get("model_calls", 0) - calls, elapsed_seconds=round(time.monotonic() - started, 3))
            usage = {name: count - before.get(name, 0) for name, count in (state.get("token_usage") or {}).items()
                     if count != before.get(name, 0)}
            if usage:
                details["token_usage"] = usage
            state.pop("model_diagnostic", None)  # A selector reply that could not be used is not the analysis's.
        entry, suffix = specialist.freeze(specialist.decide(state["request"], nominated=named))
        entry["selector"] = details
        self._keep_guidance(record, entry, suffix)

    def analyze(self, request, *, key=None, answers=(), from_change=None, model_selection=None, guidance=None,
                follow_up=None, origin=None, attachment=None, review=None):
        """Answer a question from source, read-only.

        attachment is one PNG screenshot, as bytes, for a project whose model connection accepts one. It is visual
        evidence for this answer only: the run records that one was attached and keeps nothing of it, its answer
        may rest on it without reading the repository, and no change is ever started from that answer.

        guidance: None lets the engine choose: the operator's own wording, then one small routing-role call, then
        a narrow keyword. A name or list of names is a trusted host's choice, and "none" its choice of ordinary
        analysis. A dict is a selection trusted code already made (the conversation passes its routing result).

        follow_up names the earlier analysis of this project that the request continues. A bounded copy of it
        is supplied as context; see rockflow.continuity.

        origin is {"conversation", "turn"}: where the request was asked, recorded in the published answer.
        review is an explicit dashboard preset key for source-only, non-actionable analysis.
        """
        request = text(request, "Analysis request", 8000)
        if review is not None:
            reviews.preset(review)
            if from_change is not None or follow_up is not None or attachment is not None:
                raise Stop("Reviews use the selected project's source and the submitted focus.", category="review")
            guidance = specialist.NONE
        if attachment is not None:
            screenshots.png(attachment)
        base = self.repository(self.cfg.repo).resolve(self.cfg.base)
        prior = None
        if from_change:
            change = self.status(from_change)
            if change["status"] != "ready":
                raise Stop("Select a reviewed candidate for inspection")
            base = change["commit"]
            attempt = change["attempts"][-1]
            prior = dict(id=from_change, commit=base, base=change["base"], files=change["files_modified"],
                         summary=attempt["summary"], checks=self._check_context(attempt["checks"]),
                         review=attempt["review"], proof_of_fix=ui_observations.for_model(change.get("proof_of_fix")))
        link = self._follow_up(follow_up, base) if follow_up else None
        choice = specialist.decided(guidance) if isinstance(guidance, dict) else specialist.decide(request, host=guidance)
        return self._start_analysis(request, base, key or run_id(), answers, prior=prior, selection=model_selection,
                                    guidance=specialist.freeze(choice) if choice else None, follow_up=link,
                                    origin=origin, attachment=attachment, review=review)

    def _start_analysis(self, request, base, key, answers=(), retry_of=None, prior=None, selection=None, guidance=None,
                        follow_up=None, structure=None, version=contract.CONTRACT, origin=None, attachment=None, review=None,
                        reads=None):
        """guidance is (entry, suffix) as recorded, or None when the run still has to choose. structure is what a
        retried run recorded about its evidence structure, so a retry asks for exactly what its original asked for.
        version is the analysis contract, pinned before the first model call; None only for the retry of a run
        recorded before contracts existed, which keeps the reply it was started for."""
        selection = model_selection(selection)
        with self.using_model(selection):
            return self._open_analysis(request, base, key, answers, retry_of, prior, selection, guidance, follow_up,
                                       structure, version, origin, attachment, review, reads)

    def _open_analysis(self, request, base, key, answers, retry_of, prior, selection, guidance=None, follow_up=None,
                       structure=None, version=contract.CONTRACT, origin=None, attachment=None, review=None,
                       reads=None):
        if attachment is not None and (version is None or not accepts_png(self.model)):
            # Refused before the run exists: the request is never recorded, or answered, without its screenshot.
            raise Stop(screenshots.UNSUPPORTED, category="attachment")
        directory = self._run_directory(key)
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        with lock(directory / "run.lock"):
            if (directory / "run.json").exists():
                raise Stop(f"Artifacts already exist for run {key}")
            state = {
                "id": key, "policy": self.policy, "recovery_policy": self.recovery_policy,
                "model": self.model.label, "request": request,
                "status": "running", "base": base, "repo": str(self.cfg.repo), "kind": "analysis",
                "created": now(), "answers": list(answers), "attempts": [], "retry_of": retry_of, "previous_candidate": prior,
                "runtime_identity": runtime_identity(self.cfg.adapter), "review_calls": [],
                **self.recorded_context(),
            }
            state.update(reads or {})
            if review is not None:
                state["review_preset"] = review
            if version is not None:
                state["analysis_contract_version"] = version  # Pinned for corrections, resume and retry.
            if isinstance(origin, dict):
                state["origin"] = {field: origin[field] for field in ("conversation", "turn") if isinstance(origin.get(field), str)}
            if selection:
                state["model_selection"] = selection
            if follow_up:
                state["follow_up"] = follow_up
            if attachment is not None:  # That one came with the request, and that nothing of it is kept.
                state["attachment"] = screenshots.marker()
            # The selection, or that one is still to be made, is in the record from its first save, and the words
            # are saved before the record that names them. A run that dies here is never mistaken for an older
            # record that kept names only.
            state["guidance_selection"] = guidance[0] if guidance else {"source": "pending"}
            # A guided analysis records its evidence structure. Settled once guidance is known, and only for runs
            # started here: a run recorded without this field is never asked for it on resume, nor its retry.
            if structure is None or (structure == "pending" and guidance):
                structure = ("pending" if not guidance else
                             "requested" if guidance[0].get("selected") else "not_requested")
            state["evidence_structure"] = structure
            if guidance and guidance[1]:
                save(directory / "guidance.json", {"suffix": guidance[1], "sha256": guidance[0]["suffix_sha256"]})
            record = Record(directory, state)
            record.note("started", base=base, model=self.model.label, kind="analysis")
            try:
                if guidance:
                    self._keep_guidance(record, *guidance)
                return self._analyze(record, self.repository(self.cfg.repo, record), attachment)
            except KeyboardInterrupt:
                return self._interrupt(record)
            except (Stop, OSError, UnicodeError) as exc:
                return self._failure(record, exc)

    def _analyze(self, record, repo, attachment=None):
        state = record.state
        # A screenshot request is answered with its screenshot or not at all, and no other request is given one.
        visual = screenshots.attached(state)
        if visual != (attachment is not None):
            raise Stop(screenshots.NOT_KEPT if visual else screenshots.NEW_REQUEST_ONLY, category="attachment")
        explorer = self._explorer(repo, record, state["request"], tree=state["base"])
        evidence = {}
        if not visual and not state.get("review_preset"):
            registered = [c for c in self.checks.values() if c.regression_cases and measures_inventory(c)]
            if registered:
                files = repo.entries(state["base"])
                evidence["regression_inputs"] = [
                    {"case_file": c.regression_cases, "settings": {p: values for p, values in c.literal_choices
                                                                  if editable_literal(self.cfg, files, p)}}
                    for c in registered if editable_literal(self.cfg, files, c.regression_cases)]
        prior = state.get("previous_candidate")
        if prior:
            paths = sorted(explorer.files.intersection(prior["files"]))
            if not paths:
                raise Stop("No changed candidate source is available in the configured read scope")
            revisions = (prior["base"], state["base"])
            try:
                patch = repo.diff("--function-context", *revisions, paths=paths,
                                 limit=min(90000, self.cfg.budgets.context_bytes // 2))
            except Stop as exc:
                if exc.category != "diff_size":
                    raise
                patch = repo.diff(*revisions, paths=paths)
                evidence["patch_requires_read"] = True
            evidence.update(candidate_patch=patch, candidate_patch_paths=paths)
            record.note("candidate_patch_inspected", base=prior["base"], commit=state["base"], paths=paths)
        link, instruction, required, changed = state.get("follow_up"), "", set(), {}
        carried, stopped = (), state.get("read_windows") or []  # Of a request that stopped before it answered.
        if stopped and not link and not visual:
            carried, given = self._supply(record, "analysis", explorer, (), stopped)
            evidence.update(given)
        if stopped and state.get("searches_made"):
            evidence["searches_already_made"] = state["searches_made"]
        if link:
            # Built again from the records on every entry, so a resumed or retried run carries the same context.
            earlier = [self.prior_analysis(key) for key in (link["anchor"], link.get("latest")) if key]
            changed = {source["run"]: source["changed_files"] for source in link["sources"]}
            # An item the operator names in a reply (asked which omitted one is needed) is carried ahead of the rest.
            named = [item for answer in state["answers"] for item in continuity.references(str(answer.get("answer", "")))[0]]
            evidence["follow_up"], facts = continuity.context(earlier, link, changed, state["base"], self.follow_up_limit,
                                                              also=named)
            link.update(facts)
            instruction = "\n\n" + continuity.INSTRUCTION
            required = continuity.reread(earlier, link, changed) & (explorer.files | explorer.local_files)
            if not visual:
                source, paths = continuity.pointed(earlier, link)
                sources = [source] if source else earlier
                if source is None:  # It goes on with these answers as a whole: with all that their findings rest on.
                    paths = {path for state_ in earlier for finding in state_["analysis"]["findings"] for path in finding["evidence"]}
                    paths -= set() if evidence.get("patch_requires_read") else set(evidence.get("candidate_patch_paths", ()))  # Shown already.
                windows = [row for state_ in sources for row in state_.get("read_windows") or () if row["path"] in paths]
                carried, given = self._supply(record, "analysis", explorer, paths, [
                    *(row for index, row in enumerate(windows) if row not in windows[:index]), *stopped])
                evidence.update(given)
                whole = {read["path"] for page in carried for read in page["reads"]
                         if "text" in read and read["start"] == 1 and not read["excerpt_truncated"]}
                if required - whole:  # Known now, so it is said now and not after an answer that has to be refused.
                    evidence["read_before_answering"] = sorted(required - whole)
            record.note("follow_up_context", anchor=link["anchor"], bytes=facts["context_bytes"], omitted=facts["omitted"])

        moved = []
        version = state.get("analysis_contract_version")
        review = state.get("review_preset")
        review_instruction = reviews.instruction(review) if review is not None else ""
        if review is not None and version != contract.CONTRACT:
            raise Stop("The saved review has no valid analysis contract.", category="integrity")
        if version is not None and version not in contract.KNOWN:  # Never read as an older record.
            raise Stop(f"This analysis was started under contract {str(version)[:40]}, which this RockFlow does not know. "
                       "Ask again as a new request.", category="integrity")

        long = set()  # Text that stayed too long after its repairs, which is shown whole.

        def validate(value):
            if version is not None:
                result = contract.parse(value, explorer.delivered_paths, visual=visual, long=long)
                if review is not None:
                    result = reviews.advice(result)
            else:
                if "question" not in value:  # A tradeoff listed as one more option is moved beside its option first.
                    value, attached = actions.attach_tradeoffs(value)
                    moved[:] = attached
                result = self._analysis(value, explorer.delivered_paths, state.get("evidence_structure") == "requested")
            # A file the engine itself refused to deliver (too large, not text) cannot be read again: asking was enough.
            unread = sorted(required - explorer.read_paths - explorer.refused_paths) if "question" not in result else []
            if unread:
                cites = "the earlier finding this request points at cites " + ("it" if len(unread) == 1 else "them")
                if explorer.local_files.issuperset(unread):
                    raise Stop("Read " + ", ".join(unread[:8]) + f" again before answering: {cites}, and an input outside "
                               "the commit cannot be shown unchanged")
                raise Stop("Read " + ", ".join(unread[:8]) + f" again at the current revision before answering: {cites}, "
                           "and the source has changed since")
            return result

        def evidence_read(report, observations):
            if any(item["intent"] == actions.IMPLEMENT for item in report.get("items", [])):
                return contract.delegated_read(report, observations, self._target_scope(repo, state["base"], explorer, evidence))
            return None

        def repair(value):
            # Finding qualifications that break the text rule are repairable only when they are the reply's only
            # problems: the same validator must pass the reply with each of them provisionally satisfied.
            fields = contract.repairable(value)
            if not fields:
                return None
            try:
                validate(contract.provisional(value, fields))
            except Stop:
                return None
            return fields

        def keep(fields):
            long.clear()
            long.update(field["field"] for field in fields)

        repair.keep = keep

        if (state.get("guidance_selection") or {}).get("source") == "pending":
            self._choose_guidance(record)
        if state.get("evidence_structure") == "pending":
            state["evidence_structure"] = "requested" if (state.get("guidance_selection") or {}).get("selected") else "not_requested"
        # The contract asks for each finding's basis and each item's support itself; the older reply needs it added.
        structure = ("\n\n" + actions.EVIDENCE_INSTRUCTION
                     if state.get("evidence_structure") == "requested" and version is None else "")
        follow_up_focus = "\n\n" + continuity.RESPONSE_FOCUS if link and version is not None else ""
        try:
            # A screenshot is visual evidence for its own answer: that answer may rest on it without a file being
            # read. Every other analysis must inspect source before it completes, exactly as before.
            with self._reads_kept(state, explorer):
                result = self._ask(
                    "analysis",
                    {"request": state["request"], "answers": state["answers"], "repository": explorer.overview(),
                     "source_commit": state["base"], "previous_candidate": prior, **evidence},
                    explorer, record, validate, look=None if visual else self._looked(explorer), inspect=not visual,
                    suffix=instruction + self._guidance_suffix(record) + structure + follow_up_focus
                    + ("\n\n" + screenshots.INSTRUCTION if visual else "") + review_instruction,
                    prompt=contract.PROMPT if version is not None else None,
                    # A screenshot answer is never implemented, so there is no proposed change to check behind it.
                    evidence_read=evidence_read if version is not None and not visual else None,
                    attachments=(attachment,) if visual else None, carried=carried,
                    repair=repair if version is not None else None,
                )
            state.pop("searches_made", None)
        except Stop as exc:
            if version is not None and exc.category not in ("rate_limit", "temporary_failure", "local_deadline", "budget", "attachment"):
                # Corrections are exhausted: the reply never met the contract. Nothing is published, and the older
                # reading is never tried in its place.
                state["contract_validation"] = {"contract_version": version, "status": "failed",
                                                "error": str(exc)[:2000]}
                if state.get("read_windows") and exc.category in ("invalid_response", "malformed_json", "likely_truncation", "response_size", "output_limit"):
                    raise Stop(f"{str(exc).rstrip('.')}. What RockFlow read is kept. Continue asks for the answer again and "
                               "starts from those files.", category=exc.category) from exc
            raise
        if "question" not in result:
            self._keep_windows(state, explorer, {path for finding in result["findings"] for path in finding["evidence"]})
        if link:
            differing = {path for source in link["sources"] for path in source["changed_files"] + source.get("local_files", [])}
            link["reread"] = sorted(differing & explorer.read_paths)
            if required & explorer.refused_paths:
                link["unreadable"] = sorted(required & explorer.refused_paths)
        if "question" in result:
            return self._question(record, result["question"], None if visual else explorer)
        if prior:
            state["inspected_candidate_patch"] = evidence["candidate_patch_paths"]
        if moved:  # Recorded, so what the reply listed and what is shown can be compared.
            state["attached_tradeoffs"] = moved
            record.note("tradeoffs_attached", moved=moved)
        state["inspected_files"] = sorted(explorer.delivered_paths)
        state["local_references"] = sorted(explorer.delivered_paths & explorer.local_files)
        if version is not None:
            # Identities, effective actions and the digest are assigned here, once. Everything later reads this.
            published = contract.publish(result, self._target_scope(repo, state["base"], explorer, evidence),
                                         run=state["id"], project=self.identity, source_commit=state["base"],
                                         origin=state.get("origin"), request=state["request"], screenshot=visual, review=review,
                                         answers=[row["answer"] for row in state["answers"]])
            state["contract_validation"] = {"contract_version": version, "status": "over_length" if contract.overlength(published) else "valid"}
            rested_on = ("source_inspection" if not visual else "screenshot_and_source_inspection"
                         if explorer.delivered_paths else "screenshot_inspection")
            return record.finish("analyzed", published=published, analysis=contract.project(published),
                                 verification=rested_on, assessment="model_generated",
                                 behavioral_checks="not_run", next_actions=contract.next_actions(published))
        # What each option would lead to is settled here, once, so a later reading of the record shows the same.
        return record.finish("analyzed", analysis=result, verification="source_inspection",
                             assessment="model_generated", behavioral_checks="not_run",
                             next_actions=actions.next_actions(result))

    def _target_scope(self, repo, tree, explorer, evidence):
        """What a proposed change's targets are checked against: the analysed tree, the configured scopes and
        protections, and the files actually read (a candidate patch shown in full counts as read)."""
        entries = repo.entries(tree)
        baseline = set()
        if any(check.protect_baseline_tests for check in self.checks.values()):
            baseline = {path for path in entries if test_module(path) or path.startswith("tests/")}
        # Only where project tests are declared: elsewhere such an option keeps the path it had.
        assets = {path for check in self.checks.values() if measures_inventory(check) and any(
                      other.project_tests for other in self.checks.values())
                  for path in changed_baseline_assets(check, entries, entries)}
        protected = tuple(path for check in self.checks.values() for path in check.protected_paths)
        inspected = set(explorer.read_paths) | set(evidence.get("candidate_patch_paths", ()))
        return contract.Scope(entries, self.cfg.read, self.cfg.write, self.hidden_paths, set(self.cfg.local_read),
                              protected, baseline, inspected,
                              evolution.eligible(repo, tree, self.cfg, self.hidden_paths), assets)

    def status_path(self, key):
        return self._run_directory(key) / "run.json"

    def status(self, key):
        try:
            state = load(self.status_path(key))
        except FileNotFoundError as exc:
            raise Stop(f"Unknown run {key}") from exc
        if not self.matches_policy(state):
            raise Stop("Run belongs to a different project or configuration")
        return state

    GIT_OPERATIONS = ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-apply", "rebase-merge", "sequencer")

    def _acceptance_requirements(self, state):
        """Collect permitted bases and unverified UI checks across the changes Accept would bring in."""
        permitted = {state["base"]}
        items = {item["test"]: item for item in ui_observations.pending_items(state)}
        previous = state.get("trigger") or {}
        self._accept_within_limits(previous)
        while previous.get("prior_change"):
            parent = self.status(previous["prior_change"]["id"])
            self._check_proof_policy(parent)
            permitted.add(parent["base"])
            # Reconstruct missing checklists on older revisions too. A later run compares a different base.
            for item in ui_observations.pending_items(parent):
                items.setdefault(item["test"], dict(item, earlier=parent["id"]))
            previous = parent.get("trigger") or {}
            self._accept_within_limits(previous)
        if not items:
            return permitted, None
        owed = dict(status="needed", items=list(items.values()), tree=state.get("candidate_tree"),
                    checklist=[step for item in items.values() for step in item["steps"]])
        inherited = next((item["earlier"] for item in items.values() if item.get("earlier")), None)
        if inherited:
            owed["inherited_from"] = inherited
        return permitted, owed

    @staticmethod
    def _unclean(repo):
        return bool(repo.git("status", "--porcelain", "--untracked-files=all"))

    def _operation_in_progress(self, repo):
        return any((repo.root / repo.output("rev-parse", "--git-path", marker)).exists() for marker in self.GIT_OPERATIONS)

    def accept(self, key, commit=None, *, actor=None, preview_id=None):
        """Preview or explicitly fast-forward. A dialog confirmation must match its displayed preview."""
        if actor is not None:
            actor = text(actor, "Actor", 200)
        directory = self._run_directory(key)
        repo = self.repository(self.cfg.repo)
        with lock(directory / "run.lock") if commit is not None else nullcontext():
            state = self.status(key)
            sha = state.get("commit")
            if commit is not None and state["status"] == "ready" and commit != sha:
                raise Stop("Supply the exact full commit from the candidate preview")
            report = self._acceptance_report(key, state, repo, include_diff=True)
            if preview_id is not None and (not report["eligible"] or report.get("preview_id") != preview_id):
                raise Stop("The acceptance preview changed. Review the current preview and confirm again.")
            if report["state"] == "accepted":
                return f"Already accepted {sha}"
            if "diff" not in report or (commit is not None and not report["eligible"]):
                raise Stop(report["reason"])
            ref, current = report["checked_out"], report["target_head"]
            preview = f"{ref} {current} -> {sha}\n" + report["diff"]
            if commit is None:
                return preview

            def check_checkout():
                if self._unclean(repo) or self._operation_in_progress(repo):
                    raise Stop("Destination checkout changed. Preview the candidate again before accepting")

            with repo.locked_checkout(ref) as index:
                repo.fast_forward_checkout(index, ref, current, sha, check_checkout)
            acceptance = {"status": "accepted", "time": now(), "commit": sha, "branch": ref, "previous": current,
                          "method": "fast-forward"}
            if actor:
                acceptance["actor"] = actor
            state["acceptance"] = acceptance
            # The event's own time and stage already say when and what; keep them authoritative.
            Record(directory, state).note("accepted", **{k: v for k, v in acceptance.items() if k not in ("time", "status")})
            try:
                behaviors.accepted(self, state)
            except (OSError, Stop):
                pass  # The change is accepted. Only the mark in the project's list is missing.
        return preview + f"\nAccepted {sha}"

    def acceptance_status(self, key, *, include_diff=False):
        """Whether the candidate can be accepted now, and every reason it cannot.

        Read-only: no ref, index, record or application file changes. accept() repeats its own
        checks immediately before it moves the branch, so this report never authorizes anything.
        """
        return self._acceptance_report(key, self.status(key), self.repository(self.cfg.repo), include_diff)

    def _acceptance_report(self, key, state, repo, include_diff):
        report = {"run": key, "eligible": False, "state": "", "reason": "", "blockers": [],
                  "target": self.cfg.base, "target_head": None, "checked_out": None,
                  "commit": state.get("commit"), "reviewed_base": state.get("base"), "permitted_bases": [],
                  "acceptance": state.get("acceptance"), "contains_candidate": None}

        def block(code, message):
            report["blockers"].append({"code": code, "message": message})

        def verify(rev):
            return repo.output("rev-parse", "--verify", "-q", "--end-of-options", rev, ok=(0, 1)) or None

        if state.get("reproduction_request"):
            block("reproduction", REPRODUCTION_EVIDENCE)
        if state["status"] != "ready":
            block("not_ready", "Acceptance requires a ready, reviewed candidate")
        elif not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", state.get("commit") or ""):
            block("candidate_changed", "The run does not identify an exact candidate commit")
        else:
            sha = state["commit"]
            try:
                checked_out = repo.output("symbolic-ref", "-q", "HEAD", ok=(0, 1)) or None
                report["checked_out"] = checked_out
                if not checked_out or self.cfg.base not in (checked_out, checked_out.removeprefix("refs/heads/")):
                    block("wrong_branch", "Check out the configured local destination branch before accepting")
                local = self.cfg.base if self.cfg.base.startswith("refs/heads/") else "refs/heads/" + self.cfg.base
                target_head = verify(local) if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", self.cfg.base) else None
                report["target_head"] = target_head
                tree = verify(sha + "^{tree}")
                if tree is None:
                    block("candidate_changed", "The candidate commit is no longer available in the repository")
                elif tree != state.get("candidate_tree"):
                    block("candidate_changed", "The candidate no longer matches the reviewed tree")
                history = state.get("acceptance")
                if target_head and tree and tree == state.get("candidate_tree"):
                    # An event records a move on one specific ref. A different ref cannot attest to it.
                    if not history or (history.get("branch") == local and history.get("commit") == sha):
                        present = sha == target_head or repo.output("merge-base", sha, target_head, ok=(0, 1)) == sha
                        if present or repo.output("rev-parse", "--is-shallow-repository") == "false":
                            report["contains_candidate"] = present
                if report["contains_candidate"] is True and not report["blockers"]:
                    report.update(state="accepted", reason=f"{local} currently contains {sha}")
                    return report
                if history:
                    block("previously_accepted", "Acceptance was already recorded for this candidate")
                self._check_proof_policy(state)
                permitted, owed = self._acceptance_requirements(state)
                if owed:
                    report["manual_preview"] = owed
                    block("manual_preview", "Accept is blocked because a required UI check lacks a valid comparison. "
                          + ui_observations.NEXT_STEP)
                report["permitted_bases"] = sorted(permitted)
                if target_head not in permitted:
                    block("target_moved", "Destination branch diverged from the reviewed base")
                if not report["blockers"]:
                    repo.require_checkout_locks()
                if include_diff and not report["blockers"]:
                    try:
                        # Both ends are immutable. Use the engine's complete diff, with its existing size limit.
                        report["diff"] = repo.diff(target_head, sha, complete=True)
                    except (Stop, OSError) as exc:
                        block("preview_unavailable", f"Complete acceptance diff unavailable: {exc}")
                if self._unclean(repo):
                    block("dirty_checkout", "Destination checkout has unrelated changes; acceptance requires a clean checkout")
                if self._operation_in_progress(repo):
                    block("operation_in_progress", "Finish the in-progress Git operation before acceptance")
            except (Stop, OSError) as exc:
                block("outdated_proof" if getattr(exc, "category", "") == "outdated_proof" else "unavailable",
                      str(exc)[:2000])
        if report["blockers"]:
            report.update(state=report["blockers"][0]["code"], reason=report["blockers"][0]["message"])
        else:
            report.update(eligible=True, state="ready", reason="Ready to fast-forward " + self.cfg.base)
            if include_diff:
                report["preview_id"] = _digest((self.identity, key, checked_out, target_head, sha, report["diff"]))
        return report

    def change(self, request, *, from_analysis=None, source_settings=None, key=None, recommendation=None,
               require_current=False, from_change=None, answers=(), model_selection=None, selection=None,
               reproduction=False):
        """Start a change. With from_analysis, the analysis is evidence; with recommendation or selection as well,
        the change implements one published item of it.

        selection is a binding from rockflow.items (the item's run, identity, digest and display number); a
        recommendation number alone is bound here, once, through the display map. An item-based change passes the
        same gate however it arrives: the published record must be intact, the binding must match it, the source
        must not have moved, and the item's recorded effective action decides. In its own project only an eligible
        implement_change starts a candidate; into another project only its linked evidence is carried, never its
        targets. An answer recorded before structured items cannot be implemented from: it must be refreshed.

        reproduction=True runs a deliberate reproduction (new failing test modules only, evidence only, never
        accepted). It is the operator's explicit choice and is never read from the request's words.
        """
        request = text(request, "Change request", 8000)
        # A reproduction is asked for explicitly (reproduction=True: the conversation passes it only on the operator's
        # explicit reply), never inferred from the request's words. It has less authority than a change: it never
        # implements a selected option and never builds on an earlier candidate. Refused before anything is read.
        reproducing = reproduction is True
        if reproducing and (from_change or recommendation is not None or selection is not None):
            raise Stop(REPRODUCTION_ALONE, category="unsupported")
        base = self.repository(self.cfg.repo).resolve(self.cfg.base)
        trigger = None
        if selection is not None and not from_analysis:
            raise Stop("A selected option needs the analysis it was selected from")
        if from_analysis:
            if source_settings is not None and not source_settings.storage.is_dir():
                raise Stop("Source analysis storage does not exist")
            source = self if source_settings is None else Engine(source_settings, None, repository=self.repository)
            analysis = source.status(from_analysis)
            if analysis.get("kind") != "analysis" or analysis.get("status") != "analyzed":
                raise Stop("The supplied run is not a completed analysis")
            if "review_preset" in analysis:
                raise Stop(reviews.SCOPE, category="unsupported")
            findings = analysis.get("analysis")
            published = source.completed_analysis(analysis)  # A damaged contract record stops here.
            if screenshots.attached(analysis) or ((published or {}).get("presentation") or {}).get("screenshot"):
                # Screenshot feedback is read-only for good: its image was not kept, so nothing can be checked
                # against it again. A change is asked for on its own and verified against source.
                raise Stop(screenshots.READ_ONLY, category="unsupported")
            if contract.overlength(published):  # It is there to be read. By no route does a change start from it.
                raise Stop(contract.TOO_LONG, category="unsupported")
            context = {
                "run_id": analysis["id"], "source_repo": str(source.cfg.repo),
                "source_commit": analysis["base"], "request": analysis["request"],
                "answers": analysis.get("answers", []),
                "findings": findings, "within_limits": True,  # Measured above, for when the answer cannot be read any more.
                "note": "Prior model analysis based on source inspection. Reinspect and verify applicability.",
            }
            if analysis.get("local_references"):
                context["local_references"] = analysis["local_references"]
                context["note"] += " These local references were read outside the pinned revision."
            same_project = source.cfg.repo == self.cfg.repo
            item_based = recommendation is not None or selection is not None
            if item_based and published is None:
                raise Stop(contract.REFRESH, category="refresh_required")
            if item_based:
                if selection is None:
                    selection = contract.binding(published, recommendation, "api")
                elif recommendation is not None and recommendation != selection.get("display_number"):
                    raise contract.selection_stop(f"The selected option is {selection.get('display_number')}, "
                                                  f"but option {recommendation} was routed (conflicting item).")
                item = contract.resolve(published, selection)
                if same_project:
                    reason = contract.refusal(published, item)
                    if reason:
                        raise Stop(reason, category="unsupported")
                    context["selected_item"] = contract.selected_context(published, item, selection)
                    context["selected_recommendation"] = contract.option_text(item)
                    earlier = (((self.status(from_change).get("trigger") or {}).get("prior_analysis") or {})
                               .get("selected_item") if from_change else None)
                    if earlier and earlier.get("item_id") != item["id"]:
                        # Another option is an alternative to the unaccepted candidate, never a layer on it: it starts
                        # from the configured base, so the candidate cannot carry the other option's code.
                        from_change = None
                        context["note"] += (" It starts from the configured base, not from the unaccepted candidate "
                                            "for another option.")
                else:
                    reason = contract.transfer_refusal(published, item)
                    if reason:
                        raise Stop(reason, category="unsupported")
                    carried = contract.transfer_context(published, item, selection)
                    context["transferred_evidence"] = carried
                    context["findings"] = {"summary": published["summary"], "findings": [
                        {field: finding[field] for field in ("claim", "basis", "evidence", "qualification")}
                        for finding in carried["linked_findings"]]}
                    context["note"] += (" Only the findings of the selected option are carried as evidence. Its "
                                        "targets belong to the source project and give no permission here.")
            current = base if same_project and source.cfg.base == self.cfg.base else (
                source.repository(source.cfg.repo).resolve(source.cfg.base)
            )
            if from_change and same_project and self.status(from_change)["commit"] == analysis["base"]:
                current = analysis["base"]
            context["source_current_commit"] = current
            if current != analysis["base"]:
                context["note"] += " The source revision changed since the assessment."
            if (require_current or item_based) and current != analysis["base"]:
                # An item's targets and evidence were checked at the analysed revision: a later one is a new answer.
                raise Stop("The source revision changed. Use talk refresh to reassess the source, then review the "
                           "updated findings.", **({"category": "selection"} if item_based else {}))
            if require_current and not item_based:
                reason = actions.unsupported(findings, recommendation)
                if reason:
                    raise Stop(reason, category="unsupported")
            elif not item_based and actions.assumed_only(findings):
                # By whatever route it is named as the basis of a change: findings that are all assumptions are not one.
                raise Stop(actions.unsupported(findings), category="unsupported")
            if same_project and analysis["base"] != base:
                context["note"] += " The target repository has changed since the analysis."
            if len(json.dumps(context, ensure_ascii=True)) > 60000:
                raise Stop("Analysis is too large to include in the implementation context. Ask for a shorter answer, then choose the option again")
            trigger = {"prior_analysis": context}
        if from_change:
            previous = self.status(from_change)
            self._check_proof_policy(previous)
            if previous["status"] != "ready":
                raise Stop("Only a reviewed candidate can be revised")
            ancestor = (previous.get("trigger") or {}).get("prior_change", {}).get("configured_base", previous["base"])
            if base not in (ancestor, previous["base"], previous["commit"]):
                raise Stop("The configured base advanced. Start a new request against the current base with talk --new.")
            if not trigger and (previous.get("trigger") or {}).get("prior_analysis"):
                self._usable(previous["trigger"]["prior_analysis"])
                trigger = {"prior_analysis": previous["trigger"]["prior_analysis"]}
            trigger = dict(trigger or {}, prior_change={
                "id": from_change, "commit": previous["commit"], "configured_base": base,
                "request": previous["request"], "summary": previous["attempts"][-1]["summary"],
                "previous_checks": previous["plan"]["checks"],
            })
            base = previous["commit"]
        return self._start(request, base, trigger=trigger, key=key, answers=answers, selection=model_selection,
                           reproduction=REPRODUCTION_MODE if reproducing else None)

    def _start(self, request, base, *, key=None, forced=(), answers=(), trigger=None, recovery=None, selection=None,
               reproduction=None):
        selection = model_selection(selection)
        with self.using_model(selection):
            return self._open(request, base, key=key, forced=forced, answers=answers, trigger=trigger,
                              recovery=recovery, selection=selection, reproduction=reproduction)

    def _open(self, request, base, *, key, forced, answers, trigger, recovery, selection, reproduction=None):
        self._within_limits((trigger or {}).get("prior_analysis"))  # Before anything of a run exists, and again when it goes on.
        fixed_id = key is not None
        key = key or run_id()
        directory = self._run_directory(key)
        directory.mkdir(mode=0o700, parents=True, exist_ok=fixed_id)
        with lock(directory / "run.lock"):
            checkout = directory / "checkout"
            if (directory / "run.json").exists() or checkout.exists():
                raise Stop(f"Artifacts already exist for run {key}")
            record = Record(directory, {
                "id": key, "policy": self.policy, "recovery_policy": self.recovery_policy,
                "model": self.model.label, "request": request,
                "status": "running", "base": base, "branch": "rockflow/" + key,
                "checkout": str(checkout), "created": now(), "trigger": trigger,
                "forced_checks": list(forced), "answers": list(answers), "attempts": [],
                "runtime_identity": runtime_identity(self.cfg.adapter), "review_calls": [],
                **self.recorded_context(),
            })
            if selection:
                record.state["model_selection"] = selection
            if reproduction:  # Kept with the run: resume, retry and restart read it, never the request again.
                record.state["reproduction_request"] = dict(reproduction)
            if recovery:
                record.state.update(recovery)
                if recovery.get("rebased_from") or recovery.get("checkpoint"):
                    # The engine is about to write this checkout from a recorded candidate. Until that is complete
                    # and checked, what is in the checkout is the engine's unfinished work, never the operator's.
                    record.state["restoring"] = True
            repo = self.repository(self.cfg.repo, record)
            record.note("started", branch=record.state["branch"], base=base, model=self.model.label)
            if recovery and recovery.get("revalidated_from"):
                record.note("revalidation_started", **recovery["revalidated_from"])
            if recovery and recovery.get("replanned_from"):
                earlier = recovery["replanned_from"]
                record.note("resume_invalidated", reason="baseline_moved", previous_base=earlier["base"], base=base,
                            run=earlier["run"], dropped=earlier["dropped"])
            try:
                repo.worktree(checkout, record.state["branch"], base)
                if recovery and recovery.get("rebased_from"):
                    self._carry(record, repo, checkout)
                    waiting = self._ask_rebuild(record, repo)
                    if waiting:
                        return waiting
                if recovery and recovery.get("checkpoint"):
                    tree = recovery["checkpoint"]
                    repo.candidate(checkout, record.state["branch"], base, ())
                    repo.git("read-tree", "--reset", "-u", tree, cwd=checkout)
                    restored, paths = repo.candidate(checkout, record.state["branch"], base, recovery["plan"]["paths"])
                    if restored != tree:
                        raise Stop("Recovered tree differs from recorded candidate")
                    if paths:
                        candidates.keep(record, repo, tree)
                        self._record_diff(record, repo, checkout)
                record.state.pop("restoring", None)
                return self._advance(record, repo)
            except KeyboardInterrupt:
                return self._interrupt(record)
            except (Stop, OSError, UnicodeError) as exc:
                return self._failure(record, exc)

    def _carry(self, record, repo, checkout):
        """Stage the earlier candidate's changes on the target as it is now, when they apply exactly.

        The result is a new candidate on a new base. It is verified from the approval on, and the earlier run's
        approval and results are named as not reused. Changes that do not apply exactly are not merged: the
        implementer is asked to make the planned change on this base.
        """
        state = record.state
        earlier = state["rebased_from"]
        record.note("resume_invalidated", reason="baseline_moved", previous_base=earlier["base"], base=state["base"],
                    run=earlier["run"], dropped=["approval", "baseline results", "candidate results", "review"])
        patch = repo.git("diff", "--binary", "--full-index", "--no-renames", "--no-ext-diff", "--no-textconv",
                         earlier["base"], earlier["tree"])
        repo.candidate(checkout, state["branch"], state["base"], ())
        applied, tree, paths = False, None, []
        if "reads" not in (state.get("deadline_recovery") or {}):
            state.pop("deadline_recovery", None)  # With reads, _recover_reads drops it and says so: its binding is stale.
        batch = state.pop("staged_edits", None) or {}
        made = sorted({*batch.get("edits", ()), *batch.get("not_carried", ())})
        if patch:
            try:
                # All or nothing: a patch that does not apply exactly leaves the index and the files untouched.
                repo.git("apply", "--index", cwd=checkout, data=patch)
                tree, paths = repo.candidate(checkout, state["branch"], state["base"], state["plan"]["paths"])
                applied = True
            except Stop:
                repo.git("read-tree", "--reset", "-u", "HEAD", cwd=checkout)
        if applied and paths:
            # Verified from the approval on when nothing else was owed. A correction the earlier candidate owed is
            # still made first, and a carried copy of a tree the review blocked is not passed as it stands.
            state.update(checkpoint=tree, verify_checkpoint=earlier.get("verify", True))
            if earlier.get("blocked"):
                state["blocked_trees"] = [tree]
            earlier["carried"] = tree
            if made and not earlier.get("changed_from"):
                # The same insertions on the same lines, so they stay staged once.
                state["staged_edits"] = {**batch, "tree": tree}
            elif made:  # The operator changed the candidate, and may have taken one out again.
                state["staged_edits"] = {"tree": tree, "edits": [], "not_carried": made}
            candidates.keep(record, repo, tree)
            self._record_diff(record, repo, checkout)
            if earlier.get("changed_from"):
                record.note("resume_invalidated", reason="candidate_changed", previous=earlier["changed_from"],
                            tree=earlier["tree"], dropped=["approval", "candidate results", "review"])
            record.note("candidate_carried", tree=tree, paths=paths, correction_owed=not earlier.get("verify", True))
        else:
            earlier["carried"] = ""
            if made:
                state["staged_edits"] = {"tree": "", "edits": [], "not_carried": made}
            # No batch is staged on this base, so the implementer is not told that one is.
            owed = {key: value for key, value in (state.get("feedback") or {}).items() if key != "continue_edits"}
            state["feedback"] = {"rebased": "The target branch moved since the earlier candidate was built, and its "
                                 "changes do not apply to the new base as they were. Make the planned change on this base.",
                                 **({"earlier": owed} if owed else {})}
            record.note("candidate_not_carried")

    def _ask_rebuild(self, record, repo):
        """The question before a change that no longer fits the target is made again there. None when it was carried, or was never staged."""
        state = record.state
        earlier = state["rebased_from"]
        changed = repo.names("diff", "--name-only", "--no-renames", "-z", earlier["base"], earlier["tree"])
        if earlier.get("carried") or not changed:
            return None
        both = sorted(set(changed).intersection(repo.names("diff", "--name-only", "--no-renames", "-z", earlier["base"], state["base"])))
        asked = dict(run=earlier["run"], tree=earlier["tree"], base=state["base"], files=both)
        state["rebuild_review"] = dict(asked, digest=_digest(asked))
        state.pop("restoring", None)
        record.note("rebuild_question", files=both, run=earlier["run"])
        return record.finish("needs_input", question=(
            "The target moved, and the earlier change does not fit it any more: both changed " + ", ".join(both[:8]) + " in the same place. "
            "Nothing was changed or run.\n\nShould RockFlow make the change again on the current version? Reply rebuild it: the request, your answers and what "
            "the review still asked for are kept, and the new change is shown, checked and reviewed as a new one. Reply no to leave it.\n\n"
            f"The earlier change stays as it is either way: candidate export {earlier['run']} --output FILE saves its patch."))

    def _answer_rebuild(self, record, reply):
        """The finished state when the owner leaves it, None when the change is to be made again. Anything else is no answer."""
        state = record.state
        asked = state["rebuild_review"]
        again = behaviors.yes(reply) or re.fullmatch(r"\W*(?:(?:yes|please)\W+)*(?:rebuild|make)(?: it)?(?: again)?\W*(?:please)?\W*", reply, re.I)
        if not again and not behaviors.no(reply):
            raise Stop("Nothing was started. Reply rebuild it to have the change made again on the current version, or no to leave it.")
        if _digest({key: value for key, value in asked.items() if key != "digest"}) != asked["digest"] or asked["base"] != state["base"]:
            raise Stop("The recorded question about the rebuild is damaged. Start a fresh request.", category="integrity")
        state.pop("rebuild_review"), state.pop("question")
        record.note("rebuild_answered", again=bool(again))
        if again:
            return None
        reason = "You left this change as it was: it does not fit the current version of " + ", ".join(asked["files"][:8])
        action = (f"To take it up by hand, save its patch: candidate export {asked['run']} --output FILE. To have it made again after all, send continue "
                  + asked["run"] + " in a new chat.")
        state["blocker"] = dict(kind="target_moved", code="not_rebuilt", reason=reason, action=action, continuable=False)
        return record.finish("blocked", failure_category="target_moved", error=reason + ". Nothing was changed or run. " + action)

    @staticmethod
    def _interrupt(record):
        status = "finalizing" if record.state.get("pending_commit") else "interrupted"
        return record.finish(status, error="Interrupted. The task checkout and records were preserved.")

    @staticmethod
    def _failure(record, exc):
        status = "finalizing" if record.state.get("pending_commit") else "blocked"
        return record.finish(status, error=str(exc)[:4000], failure_category=getattr(exc, "category", "tool"))

    @staticmethod
    def _question(record, question, explorer=None):
        # The reply to the conversation's reproduction offer is no clarification of the change.
        answers = [answer for answer in record.state["answers"] if answer.get("about") not in ("reproduction", "tests", "run", "stop")]
        if len(answers) >= 3 or any(answer["question"].split("\n\nWhere I looked: ")[0] == question for answer in answers):
            raise Stop("The model could not resolve the product decision within the clarification budget")
        return record.finish("needs_input", question=question + (looking.where(question, explorer) if explorer is not None else ""))

    @staticmethod
    def _looked(explorer):
        """For _ask: a question that asks for data goes back once per run while something that may hold it is unread."""
        return lambda result: looking.problem(result.get("question"), explorer) if isinstance(result, dict) else ""

    def resume(self, key, answer=None):
        directory = self._run_directory(key)
        if not directory.is_dir():
            raise Stop(f"Unknown run {key}")
        with lock(directory / "run.lock"):
            state = self.status(key)
            if state.get("example_review"):
                raise Stop(STALE, category="outdated_proof")
            with self.using_model(state.get("model_selection")):
                return self._resume(directory, state, answer)

    def _check_proof_policy(self, state):
        proof = state.get("proof_of_fix") or {}
        if ((proof.get("protected_expectation") or (state.get("approved_expectation") and state.get("candidate_tree")))
                and not protected_expectations.binding_matches(state, proof, self.identity, self.context["checks"])):
            raise Stop("The approved protected expectation does not match this project, base, candidate and checks. "
                       "Run a fresh request.", category="outdated_proof")
        touched = self._touched_project_tests(state)
        if state.get("candidate_tree"):
            touched = sorted({*touched, *self._changed_protected_tests(state)})
        if ((touched or proof.get("test_evolution") or proof.get("status") == evolution.STATUS
             or (state.get("evolved_tests") and state.get("candidate_tree")))
                and not self._evolution_current(state, proof, touched)):
            raise Stop("The evidence for the changed project tests does not match this project, run, base, candidate, "
                       "checks and review. Run a fresh request.", category="outdated_proof")
        if proof.get("status") == "requested_examples_demonstrated" and not requested_checks.binding_matches(state, proof):
            raise Stop("The observed examples do not match this request and approved revision. Run a fresh comparison.",
                       category="outdated_proof")
        if (proof.get("status") == CONFIRMED or proof.get("request_tests")) and not confirmation_matches(state, proof):
            raise Stop("The review's confirmation of the new tests does not match this base, candidate and comparison. "
                       "Run a fresh request.", category="outdated_proof")
        reviewed = (((state.get("attempts") or [{}])[-1] or {}).get("review") or {}).get("page_findings")
        if (proof.get("page_change") or proof.get("status") == page_changes.NOT_OPENED or proof.get("reason_code") == "ui_check_reviewed"
                or reviewed and state.get("status") == "ready" and proof.get("status") != CONFIRMED):
            if not page_changes.settled(state) or self._page_logic(state):
                raise Stop("The review's confirmation of this page change does not match this base, candidate and review. "
                           "Run a fresh request.", category="outdated_proof")
        if ((proof.get("ui_behavior") or proof.get("status") in (ui_observations.DEMONSTRATED, ui_observations.MANUAL))
                and not ui_observations.binding_matches(state, proof)):
            raise Stop("The observed UI behavior does not match this base and candidate. Run a fresh request.",
                       category="outdated_proof")
        if (proof.get("status") in ("confirmed_example", "demonstrated") or proof.get("credited_assertions")
                or proof.get("requires_example") or state.get("example_review")
                or (proof.get("example_policy") == "operator-example-v1" and proof.get("fail_to_pass"))):
            raise Stop(STALE, category="outdated_proof")

    def _evolution_current(self, state, proof, paths):
        """Whether the recorded evidence for changed project tests is still what the same Git trees say."""
        record = proof.get("test_evolution")
        if not isinstance(record, dict) or not paths or state.get("evolved_tests") != paths:
            return False
        repo = self.repository(self.cfg.repo)
        base, tree = state["base"], state["candidate_tree"]
        try:
            found = evolution.plan(repo, base, tree, paths, repo.names("diff", "--name-only", "--no-renames", "-z", base, tree),
                                   wording=self._evolution_wording(state),
                                   preserving=evolution.preserving(self._evolution_wording(state)),
                                   retired=self._retirement(repo, state, tree))
            if state.get("confirmed_behaviors") and behaviors.beyond(state["confirmed_behaviors"], found, self._declared(repo, base))[0]:
                return False
        except (evolution.Refused, KeyError):
            return False
        if (state.get("retired_tests") or state.get("approved_retirement")) and not retirement.binding_matches(state, self.identity, self.context["checks"], found):
            return False
        return evolution.binding_matches(state, record, self.identity, self.context["checks"], found.inventory(),
                                         self._evolution_wording(state))

    def _approve_candidate(self, state):
        """Permit the checks of the exact candidate under review, and of no other tree."""
        tree = state.pop("test_review_tree")
        state["approved_test_tree"] = tree
        state["approved_check_names"] = [c["name"] for c in state["selected_checks"]]
        state.pop("approved_call_observation", None)
        grant = (state.get("evidence_plan") or {}).get("call_observation")
        if grant and grant.get("tree") == tree:
            state["approved_call_observation"] = grant
        state.pop("approved_command", None)
        command = (state.get("evidence_plan") or {}).get("command")
        if command and command == self._command(state, tree):  # The one shown with this approval, on this candidate.
            state["approved_command"] = command["digest"]
        state.pop("test_review_digest", None)

    def _review_before_first_run(self, repo, record, tree, paths, diff, shared, evolved):
        """Whether the checks of this exact candidate may run without the person (rockflow.first_run). Never a reason to stop the run:
        whatever is not clear, a reply that cannot be used included, is the person's to approve as always."""
        state = record.state
        bound = first_run.binding(state, self.identity, self.context["checks"], tree, diff)
        kept = state.setdefault("first_run_reviews", [])
        for row in kept:
            if all(row.get(key) == value for key, value in bound.items()):
                return row  # Asked once for each exact candidate. One that was not clear stays the person's.
        reasons = ["nobody typed this request"] if state["forced_checks"] else []
        if evolved and evolved.rows:
            reasons.append("it changes existing tests: " + ", ".join(evolved.paths))
        reasons += first_run.screen(repo, state["base"], tree, paths, [p for c in self.cfg.checks for p in c.protected_paths])
        result = dict(bound, screen=list(reasons), reviewer="", summary="")
        if not reasons:
            try:
                explorer = self._explorer(repo, record, state["request"], tree=tree)
                value = self._ask("review", {
                    "request": state["request"], "answers": state["answers"], "diff": diff, "changed_files": paths,
                    "check_contracts": [self.checks[name].contract(state["forced_checks"]) for name in bound["names"]],
                    "repository": explorer.overview()}, explorer, record, lambda reply: first_run.verdict(reply, paths),
                    prompt=first_run.PROMPT, review_tree=tree)
                state["review_calls"][-1]["stage"] = "before_first_run"
                reasons, unread = list(value["reasons"]), sorted(set(paths) - set(explorer.read_paths))
                if not reasons and unread:
                    reasons = ["the review did not open " + ", ".join(unread)]
                model = self.reviewer if self.reviewer is not None else self.model
                result.update(reviewer=model.label, summary=value["summary"], files=value["files"])
            except Stop as exc:
                reasons = ["the review could not be made: " + str(exc)[:400]]
                state.pop("retry_at", None)  # Its wait is not one of the checks that the person may now approve.
        result.update(verdict="stop" if reasons else "clear", reasons=reasons, time=now())
        kept.append(result)
        record.note("first_run_review", tree=tree, verdict=result["verdict"], reasons=reasons, screened=not result["screen"])
        return result

    def _touched_project_tests(self, state):
        """Asked of Git, not of the record: the existing tests the owner declared that this candidate changes."""
        opened = behaviors.opened(state.get("confirmed_behaviors"))
        if not state.get("candidate_tree") or not (opened or any(check.project_tests for check in self.checks.values())):
            return []
        repo, base, tree = self.repository(self.cfg.repo), state["base"], state["candidate_tree"]
        changed = repo.names("diff", "--name-only", "--no-renames", "-z", base, tree)
        return sorted(evolution.eligible(repo, base, self.cfg, self.hidden_paths, opened).intersection(changed))

    def _declared(self, repo, base):
        """The existing tests the project's settings open, whatever was asked in a run."""
        return evolution.eligible(repo, base, self.cfg, self.hidden_paths)

    def _changed_protected_tests(self, state):
        """Asked of Git, not of the record: every existing test module under protection that this candidate changes or
        removes, but for the one expectation whose own approval is checked before (rockflow.protected_expectations)."""
        checks = self.checks.values()
        if not any(c.protect_baseline_tests or c.protected_paths for c in checks) or (state.get("trigger") or {}).get("setup"):
            return []  # A regression setup may move its own example module: its activation checks that exact file.
        repo, base, tree = self.repository(self.cfg.repo), state["base"], state["candidate_tree"]
        entries, everything = repo.entries(base), any(c.protect_baseline_tests for c in checks)
        own = ((state.get("approved_expectation") or {}).get("edit") or {}).get("path")
        return [p for p in repo.names("diff", "--name-only", "--no-renames", "-z", base, tree)
                if p in entries and test_module(p) and p != own
                and (everything or p in (state.get("retired_tests") or ()) or any(matches(p, c.protected_paths) for c in checks))]

    def _retirement(self, repo, state, tree):
        """What RockFlow writes for the tests it recorded as retired, read again from the two trees. None without any."""
        if not state.get("retired_tests"):
            return None
        changed = repo.names("diff", "--name-only", "--no-renames", "-z", state["base"], tree)
        return retirement.propose(self.repository(self.cfg.repo), state["base"], tree, changed, state["retired_tests"],
                                  self.cfg.checks)

    def _retire(self, repo, record, checkout, tree, paths):
        """Stage RockFlow's own edit of the existing tests that need what this candidate removes.

        Returns (tree, paths, why a test cannot be separated or "", why the implementer's own test edits cannot stay or "").

        Derived from the program change alone, so a corrected candidate gets its own, and a test an earlier candidate
        would have retired comes back. Nothing the implementer wrote is in these files.
        """
        state = record.state
        base, earlier = state["base"], state.get("retired_tests") or []
        if not (self.retirable or earlier):
            return tree, paths, "", ""
        found, refused = retirement.propose(self.repository(self.cfg.repo), base, tree, paths, self.retirable, self.cfg.checks), ""
        aside = state.pop("tests_set_aside", None)
        if aside and not found.names:
            try:
                self._ensure_unprotected(aside)  # Nothing is removed, so these test edits are what they look like.
                refused = "Existing tests change only with what a request removes, and this candidate removes nothing"
            except Stop as exc:
                refused = str(exc)
        contents = {} if found.stuck else found.files
        kept = repo.entries(base)  # A resumed run can stand on a later original, which may have dropped a test file.
        restored = {path: repo.git("cat-file", "blob", base + ":" + path) for path in earlier if path not in contents and path in kept}
        wanted = repo.compose_tree(tree, {**restored, **{p: c for p, c in contents.items() if c is not None}},
                                   [p for p, c in contents.items() if c is None], record.directory)
        state["plan"] = dict(state["plan"], paths=sorted({*state["plan"]["paths"]} - {*earlier} | {*contents}))
        state["retired_tests"], self.retired = sorted(contents), frozenset(contents)
        if wanted != tree:
            state["mid_write"] = True
            record.note("tests_retired", tree=wanted, names=sorted(found.names), paths=sorted(contents))
            repo.git("read-tree", "--reset", "-u", wanted, cwd=checkout)
            state.pop("mid_write")
        tree, paths = repo.candidate(checkout, state["branch"], base, state["plan"]["paths"])
        return tree, paths, retirement.stuck(found) if found.stuck else "", refused

    @staticmethod
    def _evolution_wording(state):
        """The words that can ask for a feature's removal: the operator's request, or the option they selected."""
        selected = ((state.get("trigger") or {}).get("prior_analysis") or {}).get("selected_recommendation", "")
        return state["request"] + " " + selected

    def _resume(self, directory, state, answer):
        record = Record(directory, state)
        repo = self.repository(self.cfg.repo, record)
        try:
            if state.get("kind") == "analysis" and screenshots.attached(state):
                # Before the answer is taken: the request would be answered again without its screenshot.
                raise Stop(screenshots.NOT_KEPT, category="attachment")
            if state["status"] == "finalizing" and answer is None:
                return self._finalize(record, repo)
            if state["status"] != "needs_input" or answer is None:
                raise Stop("Supply an answer for needs_input, or use retry to start from a preserved base")
            reply = text(answer, "Product answer")
            scoped, pressed = False, behaviors.BUTTON.fullmatch(reply.strip())
            if pressed:  # A button answers the question it was drawn for, and no other that waits by now.
                waiting = state.get("behavior_review") or state.get("scope_review") or state.get("run_review") or state.get("rebuild_review") or {}
                if not waiting.get("digest", "").startswith(pressed["digest"]):
                    raise Stop(behaviors.OTHER_QUESTION)
                reply = pressed["said"].lower()
            pending = state.get("test_review_tree")
            if not pending and state.get("kind") != "analysis" and contract.reply_held(reply):
                raise Stop(contract.WAITS)  # Whatever was asked: this is no answer that a change goes on from.
            if pending:
                approval = f"Run reviewed tests {state['id']} {pending}"
                exact = plan_runs.bound("", state)  # Which command was shown with it, if any.
                if exact and not reply.endswith(exact) and reply.startswith((approval, retirement.REPLY, protected_expectations.REPLY)):
                    raise Stop("Nothing was run: that approval does not name the command that is shown now. " + plan_runs.statement(
                        state["evidence_plan"]["command"]) + " To approve this candidate together with exactly that command, reply: " + plan_runs.bound(
                            retirement.reply(state["retirement_review"]) if state.get("retirement_review") else
                            protected_expectations.reply(state["protected_expectation_review"]) if state.get("protected_expectation_review") else
                            approval, state))
                removal = state.get("retirement_review")
                if removal and reply != plan_runs.bound(retirement.reply(removal), state):
                    raise Stop("This candidate removes existing tests together with the behavior they describe, and is "
                               "waiting for your yes to exactly those tests, so nothing else can be added to it. Reply "
                               "with the approval shown in the question, or start a separate request for a different change.")
                decision = state.get("protected_expectation_review")
                if decision and reply != plan_runs.bound(protected_expectations.reply(decision), state):
                    # An approval to run tests, of another edit or of an earlier candidate is not this decision.
                    raise Stop("This candidate changes a protected test expectation and is waiting for approval of "
                               "that exact edit, so nothing else can be added to it. Review the edit and the candidate "
                               "diff and reply with the approval shown in the question, or start a separate request "
                               "for a different change.")
                if not decision and not removal and reply != approval + exact:
                    raise Stop("This candidate is waiting for approval to run its checks, so nothing else can be added "
                               "to it. Review the candidate diff and approve the exact tree shown in the question, or "
                               "start a separate request for a different change.")
                tree, _ = repo.candidate(Path(state["checkout"]), state["branch"], state["base"], state["plan"]["paths"])
                shown = (directory / "candidate.diff").read_bytes()
                actual = repo.diff(state["base"], tree, complete=True).encode("utf-8")
                if tree != pending or shown != actual:
                    raise Stop("The candidate changed since the test review. Start a fresh request.")
                if decision:
                    current = protected_expectations.grant(
                        state["id"], self.identity, state["base"], tree, self.context["checks"],
                        [c["name"] for c in state["selected_checks"]], decision.get("edit") or {})
                    if current != decision:
                        raise Stop("The approval shown no longer matches this project, base, candidate and checks. "
                                   "Start a fresh request.")
                    state["approved_expectation"] = dict(decision, approved=now())
                    del state["protected_expectation_review"]
                    record.note("protected_expectation_approved", digest=decision["digest"], tree=tree, **decision["edit"])
                else:
                    state.pop("approved_expectation", None)
                state.pop("approved_retirement", None)
                if removal:
                    found = evolution.plan(repo, state["base"], tree, state.get("evolved_tests") or [], repo.names(
                        "diff", "--name-only", "--no-renames", "-z", state["base"], tree), wording=self._evolution_wording(state),
                        retired=self._retirement(repo, state, tree))
                    if removal != json.loads(json.dumps(retirement.grant(
                            state["id"], self.identity, state["base"], tree, self.context["checks"],
                            [c["name"] for c in state["selected_checks"]], found))):
                        raise Stop("The approval shown no longer matches this project, base, candidate, checks and tests. "
                                   "Start a fresh request.")
                    state["approved_retirement"] = dict(removal, approved=now())
                    del state["retirement_review"]
                    record.note("test_retirement_approved", digest=removal["digest"], tree=tree,
                                tests=[row["test"] for row in removal["tests"]])
                self._approve_candidate(state)
                state.pop("question")
                record.note("test_execution_approved", tree=pending)
            elif state.get("behavior_review"):
                self._answer_behaviors(record, reply)
            elif state.get("rebuild_review"):
                if self._answer_rebuild(record, reply):
                    return state
            elif state.get("run_review"):
                if self._answer_runs(record, reply):
                    return state
            elif state.get("scope_review"):
                if not self._answer_unplanned(record, repo, reply):
                    return state
                scoped = True  # Nothing was clarified: the added files are checked as they are, by the same plan.
            else:
                state["answers"].append({"question": state.pop("question"), "answer": reply})
            if state.get("pending_test_conflicts"):
                conflicts = state.pop("pending_test_conflicts")
                if reply.strip().casefold() == "keep characterization":
                    state.setdefault("intentional_tests", {})[state["checkpoint"]] = conflicts
                    state["verify_checkpoint"] = True
                else:
                    state["verify_checkpoint"] = False
                    self._remember_findings(state, state["attempts"][-1])
                    state["clarified_correction"] = True
            if not pending and not scoped and state.get("plan") and state.get("feedback", {}).get("failed_checks"):
                state["clarified_plan"] = True
            record.finish("running", error="")
            if state.get("kind") == "analysis":
                return self._analyze(record, repo)
            self._require_current_target(state)
            return self._advance(record, repo)
        except KeyboardInterrupt:
            return self._interrupt(record)
        except (Stop, OSError, UnicodeError) as exc:
            if state["status"] in ("running", "finalizing"):
                return self._failure(record, exc)
            raise

    def retry(self, key, *, new_key=None, rebase=False):
        """Start a new run of a stopped request from its preserved base and candidate.

        rebase: the target moved since the candidate was built (recovery_mode said so). The new run starts from the
        target as it is now and carries the candidate's changes over when they apply exactly. The approval and
        every result of the earlier run named the earlier base, so none of them is carried.
        """
        directory = self._run_directory(key)
        if not directory.is_dir():
            raise Stop(f"Unknown run {key}")
        left = self.status(key)
        if (left.get("blocker") or {}).get("code") == "not_rebuilt":  # It only asked, and the answer was no. The earlier change is asked about again.
            return self.revalidate(left["rebased_from"]["run"], new_key=new_key)
        with lock(directory / "run.lock"):
            state = self.status(key)
            if screenshots.attached(state):  # A retry is a new run of the same request, and its screenshot is gone.
                raise Stop(screenshots.NOT_KEPT, category="attachment")
            require_recoverable_evidence(state)
            self.check_retry_time(state)
            if state.get("reproduction"):
                raise Stop(REPRODUCTION_DONE, category="evidence")
            if state["status"] not in ("running", "interrupted", "blocked"):
                raise Stop("Retry is available for blocked or interrupted runs")
            selection = state.get("model_selection")
            if state.get("kind") == "analysis":
                # A retry keeps the guidance the original run recorded, at the revision and with the words it
                # recorded, and never selects any anew. Only a run that stopped before it chose still chooses.
                chosen = state.get("guidance_selection")
                asked = chosen.get("selector") if isinstance(chosen, dict) and isinstance(chosen.get("selector"), dict) else {}
                if not isinstance(chosen, dict):  # Step 1 kept names only: its text is revision 1.
                    entry, suffix = specialist.legacy(specialist.recorded(state))
                    guidance = (dict(entry, reused_from=key), suffix)
                elif chosen.get("source") == "pending" or (not chosen.get("selected") and asked.get("outcome") == "failed"):
                    guidance = None  # Nothing was chosen, or nothing only because the one selector call failed: this run asks.
                elif not isinstance(chosen.get("source"), str) or not isinstance(chosen.get("selected"), list):
                    raise Stop("The guidance this analysis recorded cannot be read, so it cannot be retried with it. "
                               "Ask again as a new request.", category="guidance")
                else:
                    entry = {field: value for field, value in specialist.provenance(state)[1].items() if field != "selector"}
                    guidance = (dict(entry, reused_from=key), self._saved_guidance(directory, entry))
                # The follow-up reference is reused as recorded: the same analyses, focus and changed files.
                link = state.get("follow_up")
                link = {field: link[field] for field in ("anchor", "latest", "focus", "sources", "source_changed")
                        if field in link} if link else None
                # A run recorded before the evidence structure existed is retried without it, as it started.
                structure = state.get("evidence_structure", "not_requested")
                if "evidence_structure" in state and not guidance:
                    structure = "pending"  # Its guidance is chosen again, and with it whether the structure is asked for.
                # The contract the run was started under stays pinned. A run recorded before contracts existed keeps
                # the older reply when it carries words chosen for it; with nothing chosen and nothing published, it
                # had nothing pinned at all, and its retry starts under the current contract.
                if "analysis_contract_version" in state:
                    version = state["analysis_contract_version"]
                    if version not in contract.KNOWN:  # Never answered under another contract, or as an older record.
                        raise Stop(f"This analysis was started under contract {str(version)[:40]}, which this RockFlow "
                                   "does not know, so it cannot be retried. Ask again as a new request.",
                                   category="integrity")
                else:
                    version = None if guidance is not None else contract.CONTRACT
                return self._start_analysis(state["request"], state["base"], new_key or run_id(), state["answers"], key,
                                            state.get("previous_candidate"), selection=selection, structure=structure,
                                            guidance=guidance, follow_up=link, version=version,
                                            origin=state.get("origin"), review=state.get("review_preset"),
                                            reads={key: state[key] for key in self.READS if key in state})
            recovery = {field: state[field] for field in (
                "plan", "plan_history", "plan_revised", "plan_additions", "unapplied_plan", "clarified_plan", "feedback", "blocking_findings",
                "checkpoint", "verify_checkpoint", "blocked_trees", "intentional_tests", "required_literal_cases", "required_tests",
                "retired_tests", "tests_set_aside", "confirmed_behaviors", "kept_behaviors", "refused_files", "agreed_runs",
                "deadline_recovery", "staged_edits",  # Each names the exact tree it is for and is dropped on another.
                *self.READS,
            ) if field in state}
            if recovery.get("plan"):
                recovery["plan"] = self._with_reasons(recovery["plan"], state)
            # Recover older records too. Only adopt trees previously captured by candidate().
            for attempt in state["attempts"]:
                if "checkpoint" not in state and "tree" in attempt:
                    recovery["checkpoint"] = attempt["tree"]
                if "blocking_findings" not in state and attempt.get("review", {}).get("verdict") == "block":
                    self._remember_findings(recovery, attempt)
            if recovery.get("checkpoint") and state.get("checkpoint"):
                # Collected by Git since: it is rebuilt from the kept patch, or refused with the reason, before a run starts.
                source = self.repository(self.cfg.repo)
                if (candidates.find(source, directory, state) or {"sources": ["repository"]})["sources"] != ["repository"]:
                    candidates.restore(source, directory, state)
            base = state["base"]
            unfinished = state.get("rebased_from") if state.get("restoring") else None
            if unfinished and recovery.get("plan"):
                # This run was itself carrying a candidate onto a newer target and never completed that. The carry
                # is made again from the same earlier candidate, not from whatever part of it reached this checkout.
                for field in ("checkpoint", "verify_checkpoint", "blocked_trees"):
                    recovery.pop(field, None)
                recovery["rebased_from"] = {field: value for field, value in unfinished.items() if field != "carried"}
                if rebase and self._typed(state):
                    base = self.repository(self.cfg.repo).resolve(self.cfg.base)
            elif rebase and self._typed(state) and not recovery.get("checkpoint"):
                target = self.repository(self.cfg.repo).resolve(self.cfg.base)
                if target != base:
                    # The plan and every correction were made from the earlier commit's source. They are inspected
                    # again on this one instead of being reused.
                    recovery = {**{field: recovery[field] for field in self.READS if field in recovery}, "replanned_from": dict(
                        run=key, base=base, dropped=sorted(recovery.keys() - set(self.READS)))}
                    base = target
            elif rebase and self._typed(state) and recovery.get("plan") and recovery.get("checkpoint"):
                source = self.repository(self.cfg.repo)
                target = source.resolve(self.cfg.base)
                if target != base:
                    # Trees and tree-keyed decisions of the earlier base describe nothing on this one. What the
                    # earlier candidate still owed goes with it: a correction the review asked for is not skipped
                    # because the diff got a new tree, and a tree the review blocked stays blocked as carried.
                    recorded = recovery.pop("checkpoint")
                    carried = dict(run=key, base=base, tree=recorded,
                                   verify=bool(recovery.pop("verify_checkpoint", False)),
                                   blocked=recorded in (recovery.pop("blocked_trees", None) or ()))
                    recovery.pop("intentional_tests", None)
                    staged = self._staged_by_hand(source, state, recorded)
                    if staged:
                        # The operator changed the kept candidate before continuing. That candidate is carried, as
                        # the new candidate it is: no correction or block of the recorded one describes it.
                        carried.update(tree=staged, verify=True, blocked=False, changed_from=recorded)
                    recovery["rebased_from"] = carried
                    # What a command printed is about the earlier source, and what could not run there may run on this one.
                    recovery.pop("agreed_runs", None)
                    recovery["feedback"] = {name: value for name, value in (recovery.get("feedback") or {}).items() if name != "command_output"}
                    base = target
            if base == state["base"]:
                moved = self._moved_target(state)
                if moved:  # The caller chose the preserved base knowing the target had moved: recorded as chosen.
                    recovery["preserved_base"] = dict(target=moved)
            return self._start(
                state["request"], base, key=new_key, forced=state["forced_checks"], answers=state["answers"],
                trigger={**(state["trigger"] or {}), "retry_of": key}, recovery=recovery, selection=selection,
                reproduction=state.get("reproduction_request"),
            )

    @staticmethod
    def _stopped_mid_write(state):
        """The process died, or the engine stopped while it was writing the checkout itself: an edit whose files
        were being written (a write the operating system refused, a failed git add), or the restore or carry of a
        recorded candidate that a new run starts with. The checkout may then be the engine's unfinished work.
        After any other stop, whatever its category, what is in the checkout is the operator's."""
        return state["status"] != "blocked" or bool(state.get("mid_write") or state.get("restoring"))

    def _staged_by_hand(self, repo, state, recorded):
        """The tree staged in a blocked run's kept checkout when the operator changed it, else None.

        A checkout that is not a candidate of the plan is refused, as Continue in place refuses it, instead of
        being silently replaced by the recorded tree. Only where the engine itself may have left it unfinished
        (see _stopped_mid_write) is the recorded tree used.
        """
        checkout = Path(state["checkout"])
        if not checkout.is_dir() or state.get("restoring"):
            return None  # Nothing kept, or a restore that never completed: no part of it is anyone's candidate.
        try:
            tree, _ = repo.candidate(checkout, state["branch"], state["base"], state["plan"]["paths"])
        except Stop:
            if self._stopped_mid_write(state):
                return None
            raise
        return tree if tree != recorded else None

    @staticmethod
    def _typed(state):
        """A request the operator typed directly: no weekly repair, follow-up, selected option or earlier candidate."""
        return not state["forced_checks"] and not set(state.get("trigger") or {}) - {"retry_of"}

    # Which parts of which files a request read, and its searches. Never their text: it is read again from the source as
    # it is then, so they hold on any base.
    READS = ("read_windows", "searches_made")

    # What an approval, or a review waiting for one, names: one exact candidate. A changed candidate keeps none.
    CANDIDATE_GRANTS = ("behavior_consent", "first_run_reviews", "approved_test_tree", "approved_check_names", "approved_call_observation", "approved_expectation",
                        "test_review_tree", "test_review_digest", "test_review_summary", "test_review_supersedes", "approved_command", "command_run",
                        "protected_expectation_review", "retirement_review", "approved_retirement", "evidence_plan")

    def recovery_mode(self, key):
        """How Continue goes on with a stopped run. Read-only.

        "resume": in place, on the candidate that is still staged in its checkout. "rebase": a new run on the
        target as it is now, because it moved under a directly typed request; a candidate that was staged is
        carried, and a run that staged none is planned again there. "retry": a new run from the preserved base, as
        before, for everything else (an analysis, a run that stopped before staging a candidate on an unmoved target).
        """
        state = self.status(key)
        if state.get("kind") == "analysis" or state["status"] not in ("running", "interrupted", "blocked") or \
                screenshots.attached(state):
            return "retry"
        repo = self.repository(self.cfg.repo)
        moved = self._typed(state) and repo.resolve(self.cfg.base) != state["base"]
        if not state.get("plan") or not state.get("checkpoint") or not Path(state["checkout"]).is_dir():
            # No checkout to go on in: a run on the preserved base could not be accepted, so it starts on the target,
            # with the recorded candidate when there is one.
            return "rebase" if moved else "retry"
        if moved:
            return "rebase"
        if state.get("restoring"):
            # The run stopped while the engine was restoring its recorded candidate. Whether that wrote some of the
            # files or none, the checkout is not that candidate: a separate run restores it again.
            return "retry"
        if self._stopped_mid_write(state):
            # A process that died mid-edit, or a Git step or a write that failed under the engine, can leave the
            # checkout half written. The recorded tree is restored in a fresh checkout instead. A checkout the
            # operator left unfinished after any other stop is theirs to finish: Continue in place says so and
            # changes nothing.
            try:
                repo.candidate(Path(state["checkout"]), state["branch"], state["base"], state["plan"]["paths"])
            except Stop:
                return "retry"
        return "resume"

    def resume_blocked(self, key, said=""):
        """Continue a stopped candidate where it stopped: the same run, checkout, staged tree, diff and records.

        Nothing is rebuilt. An approval and the passing results recorded for a tree stay valid for that tree,
        because the run, its base and the project configuration are the ones they were given under (status()
        refuses any other configuration). A candidate that changed in its checkout keeps none of them: it is
        verified as the new candidate it is, from the approval on. A correction, when one is needed, gets its own
        bounded budget, and every earlier attempt stays in the record.

        said: what the operator decided about the stop (continue: ...). It is an answer to it, for the implementer and the reviewer. It approves
        nothing, and a candidate that was blocked or failed stays so: only another one is checked.
        """
        said = said and text(said, "Your decision")
        directory = self._run_directory(key)
        if not directory.is_dir():
            raise Stop(f"Unknown run {key}")
        with lock(directory / "run.lock"):
            if self.recovery_mode(key) != "resume":
                raise Stop("This run has no staged candidate to continue in place. Use retry.")
            state = self.status(key)
            if state.get("reproduction"):
                raise Stop(REPRODUCTION_DONE, category="evidence")
            if said:
                requested_checks.keep_examples(state, said)
            require_recoverable_evidence(state)
            self.check_retry_time(state)
            record = Record(directory, state)
            repo = self.repository(self.cfg.repo, record)
            checkout = Path(state["checkout"])
            self._withdraw_files(state)  # Edits that were never applied cannot be what this candidate is measured by.
            # Read before anything is recorded: a checkout that is not a candidate of this plan changes nothing.
            staged = repo.names("diff", "--cached", "--name-only", "--no-renames", "-z", cwd=checkout)
            unplanned = sorted(set(staged) - set(state["plan"]["paths"]))
            tree, paths = repo.candidate(checkout, state["branch"], state["base"], [*state["plan"]["paths"], *unplanned])
            if unplanned:
                with self.using_model(state.get("model_selection")):
                    return self._ask_unplanned(record, repo, checkout, tree, unplanned, said)
            decided = self._decided(state, said)
            self._take_up(record, repo, checkout, tree, paths)
            self._keep_decision(record, decided)
            with self.using_model(state.get("model_selection")):
                record.finish("running", error="")
                try:
                    self._require_current_target(state)
                    return self._advance(record, repo)
                except KeyboardInterrupt:
                    return self._interrupt(record)
                except (Stop, OSError, UnicodeError) as exc:
                    return self._failure(record, exc)

    @staticmethod
    def _decided(state, said):
        """What the operator said about this stop, beside why it stopped. None without words."""
        why = (state.get("blocker") or {}).get("reason") or state.get("error") or "It stopped"
        return dict(question="RockFlow stopped: " + why[:1500], answer=said, about="stop") if said else None

    @staticmethod
    def _keep_decision(record, decided):
        if decided:
            record.state["answers"].append(decided)
            record.state.update(verify_checkpoint=False, feedback=dict(record.state.get("feedback") or {}, owner_says=decided["answer"]))
            record.note("owner_decided", about=decided["question"][:300])

    def _ask_unplanned(self, record, repo, checkout, tree, unplanned, said=""):
        """Ask whether files staged by hand that the plan does not name belong to this change. Nothing else changes.

        Only files a plan could have named are asked about, by the same rules. A yes is bound to this run, project,
        base, plan and exact candidate. Without one the run stays stopped, with its candidate and records as they were."""
        state, before = record.state, deepcopy(record.state)

        def as_it_was():
            record.state.clear()
            record.state.update(before)
            record.finish(before["status"])

        self.looking = unplanned
        try:
            self._require_current_target(state)
            problem = self._advance(record, repo)
        except BaseException:
            as_it_was()
            raise
        finally:
            self.looking = None
        as_it_was()
        if isinstance(problem, dict):
            problem = "The request has an open question first"
        if problem:
            raise Stop("Staged changes extend outside the plan: " + ", ".join(unplanned[:8]) + ". " + problem, category="policy")
        entries, now_, kept = repo.entries(state["base"]), repo.entries(tree), ("status", "error", "blocker", "failure_category")
        review = dict(self._unplanned_binding(state, tree, unplanned), before={key: state[key] for key in kept if key in state},
                      **({"decided": self._decided(state, said)} if said else {}))
        state["scope_review"] = dict(review, digest=_digest(review))
        state.pop("blocker", None)
        record.note("scope_question", tree=tree, paths=unplanned)
        many = len(unplanned) > 1
        return record.finish("needs_input", error="", question=(
            f"The kept work also changes {'files' if many else 'a file'} the plan does not name: " + ", ".join(
                f"{path} ({'new' if path not in entries else 'changed' if path in now_ else 'deleted'})" for path in unplanned)
            + f". Should {'they' if many else 'it'} be part of this change?\n\nReply yes to add exactly "
            + ("these files" if many else "this file") + ". The whole change is then shown, checked and reviewed as a new candidate. "
            "Any other answer adds nothing, and the work so far stays as it is."))

    def _unplanned_binding(self, state, tree, unplanned):
        return dict(run=state["id"], project=self.identity, base=state["base"], plan=_digest(state["plan"]), tree=tree,
                    paths=list(unplanned))

    def _answer_unplanned(self, record, repo, reply):
        """Whether the run goes on. A yes adds exactly the shown files; anything else leaves the run stopped as it was."""
        state = record.state
        asked = state.pop("scope_review")
        state.pop("question")
        shown = {key: value for key, value in asked.items() if key != "digest"}
        checkout, problem = Path(state["checkout"]), ""
        if _digest(shown) != asked["digest"] or {k: v for k, v in shown.items() if k not in ("before", "decided")} != self._unplanned_binding(
                state, asked["tree"], asked["paths"]):
            problem = "The question about the added files no longer matches this run. Continue asks again"
        elif not behaviors.yes(reply):
            record.note("scope_refused", tree=asked["tree"], paths=asked["paths"])
        else:
            try:
                tree, paths = repo.candidate(checkout, state["branch"], state["base"], [*state["plan"]["paths"], *asked["paths"]])
            except Stop as exc:
                tree, problem = "", str(exc) + ". Continue asks again"
            if tree and tree != asked["tree"]:
                problem = "The candidate changed after the question. Continue asks again"
        if problem or not behaviors.yes(reply):
            state.update(asked["before"])
            record.finish(asked["before"]["status"])
            if problem:
                raise Stop(problem, category="policy")
            return False
        previous = state["plan"]
        state["plan"] = dict(previous, paths=[*previous["paths"], *asked["paths"]])
        state.setdefault("plan_history", []).append({
            "previous": previous, "reason": "The owner added files staged by hand", "replacement": state["plan"]})
        state["plan_additions"] = [*state.get("plan_additions", ()), *asked["paths"]]
        state.update({key: value for key, value in asked["before"].items() if key != "blocker"})
        record.note("scope_approved", tree=tree, paths=asked["paths"], digest=asked["digest"])
        self._take_up(record, repo, checkout, tree, paths)
        self._keep_decision(record, asked.get("decided"))
        return True

    def _take_up(self, record, repo, checkout, tree, paths):
        """Open the next bounded pass on the candidate staged in the checkout."""
        state = record.state
        previous, stopped = state["checkpoint"], state["status"]
        earlier = state.get("resume") or {}
        state["resume"] = dict(count=earlier.get("count", 0) + 1, attempts=len(state["attempts"]),
                               model_calls=state.get("model_calls", 0), tree=tree, time=now())
        # What only described the stop, or limited the pass that stopped. A failure recorded for a tree is
        # observed again when the operator asks to continue; a tree the review blocked stays blocked.
        for field in ("failure_category", "mid_write", "retry_at", "evidence_blocker", "failed_trees",
                      "rejected_edits", "requested_expectation_edit", "requested_regression_evidence",
                      "requested_test_form", "requested_confirmed_test", "asked_replans"):
            state.pop(field, None)
        # A run of the original that did not complete (a timeout, a runner that never started, an inventory cut
        # short) is not a result of the original. Kept, it would stop every Continue the same way.
        unfinished = set()
        for kept in ("baseline_checks", "original_checks"):
            for name, row in list((state.get(kept) or {}).items()):
                measured = name in self.checks and measures_inventory(self.checks[name])
                if self._did_not_complete(row) or (measured and row.get("inventory_complete") is False):
                    del state[kept][name]
                    unfinished.add(name)
        unfinished = sorted(unfinished)
        record.note("resumed", tree=tree, stopped=stopped, blocker=(state.get("blocker") or {}).get("code", ""),
                    candidate_changed=tree != previous, **({"baseline_rerun": unfinished} if unfinished else {}))
        if tree != previous:
            dropped = sorted(field for field in (*self.CANDIDATE_GRANTS, "deadline_recovery", "staged_edits")
                             if state.pop(field, None) is not None)
            state.update(checkpoint=tree, verify_checkpoint=bool(paths))
            candidates.keep(record, repo, tree)
            self._record_diff(record, repo, checkout)
            record.note("resume_invalidated", reason="candidate_changed", previous=previous, tree=tree, dropped=dropped)

    def abandon(self, key):
        """End a stopped or waiting candidate for good. Nothing is deleted and the target is never touched.

        The run, its events, diff and checkout stay to read. Its approvals are withdrawn, and an abandoned run is
        not resumed, retried or accepted.
        """
        directory = self._run_directory(key)
        if not directory.is_dir():
            raise Stop(f"Unknown run {key}")
        with lock(directory / "run.lock"):
            state = self.status(key)
            if state.get("kind") == "analysis" or state["status"] not in ("running", "interrupted", "blocked", "needs_input"):
                raise Stop("Only a candidate that stopped or is waiting for you can be abandoned.")
            record = Record(directory, state)
            dropped = sorted(field for field in self.CANDIDATE_GRANTS if state.pop(field, None) is not None)
            for field in ("question", "blocker", "pending_test_conflicts"):
                state.pop(field, None)
            return record.finish(
                "abandoned", stopped=state["status"], withdrawn=dropped, failure_category="abandoned",
                error=("You abandoned this candidate. Nothing was written to the target branch. Its record and "
                       "checkout are kept to read. " if has_candidate(state) else
                       "You closed this request before anything was changed. Its record is kept to read. ")
                + "Send the request again, or a revised one, to start over.")

    @staticmethod
    def _remember_findings(state, attempt):
        blocked = state.setdefault("blocked_trees", [])
        if attempt["tree"] in blocked:
            blocked.remove(attempt["tree"])
        blocked.append(attempt["tree"])
        prior = state.setdefault("blocking_findings", [])
        for finding in attempt["review"]["findings"]:
            existing = next((item for item in prior if item["path"] == finding["path"]
                             and item["issue"] == finding["issue"]), None)
            if existing:
                existing["tree"] = attempt["tree"]
            else:
                prior.append(dict(finding, id=f"F{len(prior) + 1}", tree=attempt["tree"]))

    def _may_correct(self, state):
        """Whether another correction fits the budget. A resume the operator asked for starts its own bounded count.

        Edits RockFlow refused changed nothing, so they do not use up a correction. They have the same limit of their own."""
        counted = state["attempts"][(state.get("resume") or {}).get("attempts", 0):]
        refused = sum("edits_rejected" in attempt for attempt in counted)
        if len(counted) - refused <= self.cfg.corrections and refused <= self.cfg.corrections:
            return True
        # Failed tests may have used the corrections up. The first finding about a change whose checks passed gets one of its own.
        found = [(attempt.get("review") or {}).get("verdict") == "block" for attempt in counted]
        return bool(self.cfg.corrections and found and found[-1] and sum(found) == 1)

    def _kept_failing(self, state):
        """What stopped each try since the person last asked, in plain words, with how often."""
        found = {}
        for attempt in state["attempts"][(state.get("resume") or {}).get("attempts", 0):]:
            failed = self._failed_checks(attempt.get("checks", []))
            review = attempt.get("review") or {}
            said = ("the edits could not be applied: " + attempt["edits_rejected"][:300] if attempt.get("edits_rejected") else
                    "these checks did not pass: " + failed if failed else
                    self._failed_command(attempt["command_run"]) if (attempt.get("command_run") or {}).get("code") else
                    "the review objected: " + "; ".join(row["issue"][:300] for row in review.get("findings", [])[:3])
                    if review.get("verdict") == "block" else "")
            if said:
                found[said] = found.get(said, 0) + 1
        return [text_ + (f" ({count} times)" if count > 1 else "") for text_, count in found.items()][-4:]

    def _next_step(self, state):
        """The simplest way on after the tries ran out, from what kept going wrong and how large the change is."""
        failing = self._kept_failing(state)
        repeated = len(failing) == 1 and failing[0].endswith(" times)")
        paths = [path for path in (state.get("plan") or {}).get("paths", ()) if not test_module(path)]
        if len(paths) > 3:
            return (f"The simplest next step is a smaller one: this change touches {len(paths)} files, so ask for one part of it first, in a new chat. "
                    "Continue gives the whole change another round")
        if repeated:
            return ("The same thing went wrong each time, so another round alone may not help. The simplest next step is to say in one "
                    "sentence what should happen there. Send: continue: <what should happen>. A plain Continue gives it another round as it is")
        return "The simplest next step is Continue, which gives it another round. Or say in a new request what should be different"

    @staticmethod
    def _size_note(repo, base, paths):
        """One sentence when a planned change is large enough that two smaller ones are safer, else "". Never a stop."""
        paths = [path for path in paths if not test_module(path)]
        there = repo.entries(base)

        def page(path):
            if path.endswith((".css", ".html", ".js")):
                return True
            try:
                return path in there and bool(re.search(r"^\s*(?:import|from) streamlit\b", repo.git(
                    "cat-file", "blob", base + ":" + path, max_stdout=300001).decode("utf-8"), re.M))
            except (Stop, UnicodeError):
                return False

        code = [path for path in paths if path.endswith((".py", ".css", ".html", ".js", ".sql"))]
        if len(code) >= 4 and len({page(path) for path in code}) == 2:
            return (f"This changes both the page and what is behind it, in {len(code)} files. Asked for as two requests, each part is easier to "
                    "check and to undo.")
        return (f"This touches {len(paths)} files. Asked for in smaller parts, each one is easier to check and to undo."
                if len(paths) >= 6 else "")

    @staticmethod
    def _record_diff(record, repo, checkout):
        diff = repo.diff("--cached", cwd=checkout)
        with (record.directory / "candidate.diff").open("w", encoding="utf-8", newline="") as stream:
            stream.write(diff)
        return diff

    def _moved_target(self, state):
        """The configured target's commit when it is none of the bases Accept permits for this run, else None.

        Read-only. A target configured as a fixed commit cannot move.
        """
        if re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", self.cfg.base):
            return None
        head = self.repository(self.cfg.repo).resolve(self.cfg.base)
        permitted, previous = {state["base"]}, state.get("trigger") or {}
        while previous.get("prior_change"):  # A revision may be accepted onto the base its first change started from.
            parent = self.status(previous["prior_change"]["id"])
            permitted.add(parent["base"])
            previous = parent.get("trigger") or {}
        return None if head in permitted else head

    def _require_current_target(self, state):
        """Before a run goes on in place: stop when its target moved past every base Accept permits.

        Work done on the earlier commit could not be accepted. A new run (retry) still starts from the preserved
        base as before, and a run started there after the target had moved was started there on purpose, so it is
        not stopped for it. Continue rebuilds a directly typed request on the current target.
        """
        head = None if state.get("preserved_base") else self._moved_target(state)
        if head:
            typed, carry = self._typed(state), False
            if not typed and has_candidate(state) and state.get("plan"):
                try:
                    self.candidate_can_be_revalidated(state["id"])
                    carry = True
                except (Stop, OSError):
                    pass  # The refusal below says what to do instead.
            raise self._early(state, "target_moved", "target_moved", reason=(
                f"The target branch {self.cfg.base} moved to {head[:12]} since this run started on "
                f"{state['base'][:12]}, so a candidate built here could not be accepted"), action=(
                "Continue rebuilds it on the current target. Your answers are kept; the plan, checks and approvals "
                "made for the earlier commit are not reused." if typed else
                "Neither its files nor the files its option rests on changed there. Send revalidate to carry this change over: every check, "
                "approval and review is made again." if carry else
                "Send the request again so it starts on the current target. For a selected option, refresh the "
                "answer first."), continuable=typed, head=head, **({"carry": True} if carry else {}))

    def _preflight(self, state):
        """Stop before planning when no candidate of this pass could be checked.

        Each condition is fixed by the project's configuration, never by what a model writes: a mandatory check
        runs pytest, or the program of a mandatory check does not exist on this host. The stop names what to
        correct. Nothing is staged or run.
        """
        for check in self.checks.values():
            if not check.always:
                continue  # A check the plan may not select cannot stop every candidate.
            if check.kind == "behavioral" and pytest_command(check.argv):
                raise self._early(state, "verification", "mandatory_pytest", check=check.name, reason=(
                    f"{check.name}: pytest coverage comparison is unsupported. Use the project’s trusted pytest "
                    "workflow to compare collection and outcomes"), action=(
                    "Register a unittest discovery check as the project's mandatory check, then continue."))
            if type(self.runner) is LocalRunner:
                program, refused = check_program(check)
                if refused or not Path(program).is_file():
                    named = "{python}" if check.argv[0] == "{python}" else check.argv[0]
                    raise self._early(state, "verification", "check_program_missing", check=check.name, program=named,
                                      reason=f"{check.name}: its program {named} cannot be started on this host ("
                                             f"{refused or 'Executable missing: no such file'})", action=(
                                          "Install that program at the configured path, or correct the check in the "
                                          "project's setup, then continue."))

    @staticmethod
    def _early(state, category, code, *, reason, action, continuable=True, **details):
        """A stop found before planning: why, and what the operator can correct. No candidate was made. A model may
        already have been asked where the request belongs, so nothing is said about model calls."""
        state["blocker"] = dict(kind=category, code=code, reason=reason, action=action, continuable=continuable, **details)
        return Stop(reason + ". RockFlow stopped before planning, and nothing was changed. " + action, category=category)

    def _advance(self, record, repo):
        self.observing = None
        try:
            return self._pass(record, repo)
        finally:
            self._end_original()  # A question or a stop needs no result any more.

    def _pass(self, record, repo):
        state = record.state
        state.pop("blocker", None)  # It described the last stop. This pass records its own.
        self._preflight(state)
        self.collected = {}
        self._same_environment(record)
        self._require_collected_tests(record, repo)
        checkout = Path(state["checkout"])
        request = state["request"]
        self.tests_only = tests_only(request)
        # Recorded with the run when the operator's own request asked for a reproduction: new failing tests as
        # evidence, run once after approval, and never corrected, reviewed, committed or accepted.
        reproducing = bool(state.get("reproduction_request"))
        if reproducing and not any(measures_inventory(c) and c.visibility != "hidden" for c in self.checks.values()):
            raise self._early(state, "evidence", "reproduction_unsupported", continuable=False, reason=(
                "A reproduction needs a mandatory, visible unittest discovery check to collect its new tests, and this "
                "project has none"), action="Register such a check in the project's setup, or ask for a change instead.")
        self.reproduction_base = set(repo.entries(state["base"])) if reproducing else None
        self.baseline_tests, self.verification_assets = set(), set()
        measuring = [c for c in self.checks.values() if measures_inventory(c)]
        if measuring or any(c.protect_baseline_tests for c in self.checks.values()):
            entries = repo.entries(state["base"])
            if any(c.protect_baseline_tests for c in self.checks.values()):
                self.baseline_tests = {p for p in entries if test_module(p) or p.startswith("tests/")}
            self.verification_assets = {p for c in measuring for p in changed_baseline_assets(c, entries, entries)}
        trigger = state.get("trigger") or {}
        # A weekly repair's request is written by a model: it opens no existing test, whatever the owner declared.
        # What the owner said yes to in this run opens the one test it named; what it allows there is behaviors.beyond.
        self.project_tests = frozenset() if reproducing or state["forced_checks"] else evolution.eligible(
            repo, state["base"], self.cfg, self.hidden_paths, behaviors.opened(state.get("confirmed_behaviors")))
        self.originals = frozenset(repo.entries(state["base"]))
        self.answered = behaviors.opened(state.get("confirmed_behaviors"))
        # A repair nobody typed, a reproduction, a regression setup and a plan made before this existed are not asked about.
        self.option_files, self.refused_files = (frozenset(state.get(name) or ()) for name in ("option_files", "refused_files"))
        self.asking = self.cfg.ask_about_tests and not (reproducing or state["forced_checks"] or trigger.get("setup") or (
            state.get("plan") and "behaviors" not in state["plan"]))
        self.confirmed = behaviors.known(self) if self.asking else ()
        # Words in the request, or in an answer since, that ask to see what should happen before any code: until the owner said yes to it here.
        self.preview = self.asking and not any(not row.get("earlier") for row in state.get("confirmed_behaviors") or ()) and any(
            behaviors.previewed(said) for said in (request, str((trigger.get("prior_analysis") or {}).get("request", "")), *(str(answer.get("answer", "")) for answer in state.get("answers") or ())))
        self.kept_behaviors = [(row["place"], row["row"]) for row in state.get("kept_behaviors") or ()] if self.asking else []
        if state.get("behavior_consent") and not self.cfg.run_checks_after_yes:
            # An earlier version kept that yes as an approval of the candidate, which nobody was shown.
            del state["behavior_consent"]
            if state.get("approved_test_tree") in state.get("consented_trees", ()):
                for name in ("approved_test_tree", "approved_check_names", "approved_call_observation"):
                    state.pop(name, None)

        def unopenable(row):
            path = behaviors.test_named(row)[0]
            if path not in evolution.eligible(repo, state["base"], self.cfg, self.hidden_paths, frozenset({path})):
                return (f"{path} is closed: a hidden check, another check, a helper or the project's settings use or protect it, so no "
                        "answer of the owner opens it. Plan without changing it, or return a question that says why it is needed")
            try:
                found = behaviors.current(repo.git("cat-file", "blob", state["base"] + ":" + path, max_stdout=300001), row)
            except (evolution.Refused, SyntaxError, ValueError, RecursionError, MemoryError):
                found = f"{path} is not a test module RockFlow can read"
            return found and found + ". State the test that contradicts the request and the literal it asserts now"

        self.unopenable = unopenable
        self.derived_trees = {}
        # The item a candidate implements is the copy it saved, checked again on every resume and retry: never the
        # latest answer. Its targets bound every plan and replan.
        self.selected_targets = self._usable(trigger.get("prior_analysis"))
        shared = {
            "request": request, "answers": state["answers"],
            "observed_failure": {key: trigger[key] for key in ("check", "path", "failure_line", "evidence") if key in trigger},
        }
        if "prior_change" in trigger:
            shared["prior_change"] = trigger["prior_change"]
        if "prior_analysis" in trigger:
            # That its lengths were measured is for the record alone.
            shared["prior_analysis"] = {key: value for key, value in trigger["prior_analysis"].items() if key != "within_limits"}
        stated_examples = requested_checks.direct_examples(state)
        literal_request = stated_examples if requested_checks.answers_keep_examples(state) else []
        self.expectation_paths, pinned = set(), None
        if (literal_request and not reproducing and type(self.runner) is LocalRunner
                and not any(c.regression_cases for c in self.checks.values())
                and any(measures_inventory(c) and c.baseline and c.visibility == "visible" for c in self.checks.values())):
            shared["requested_call_examples"] = {
                "examples": literal_request,
                "instructions": "For each stated standalone string call, use a direct unittest assertEqual with its "
                                "literal input and expected return. Reuse an existing failing assertion or add separate "
                                "methods in a discoverable test module within the project's write scope. Preserve the harness."}
            # Only a request the operator typed can open a protected test. A weekly repair task or a follow-up is
            # written by a model or from an earlier answer: its value is not one the operator stated.
            # While the owner is asked in plain words what a test should expect, that question is the one decision.
            pinned = self._pinned_expectation(repo, state["base"], literal_request) if self._typed(state) and not self.asking else None
            if pinned:
                state["pinned_expectation"] = protected_expectations.edit_view(pinned)
                # The one protected file a plan may name, and only for this one literal. Everything else stays refused.
                self.expectation_paths = {pinned["path"]}
                shared["requested_call_examples"]["pinned_expectation"] = protected_expectations.edit_view(pinned)
                shared["requested_call_examples"]["instructions"] += (
                    " A protected test already asserts another return for a stated call and input (pinned_expectation). "
                    "Include that file in the plan and change only that expected string literal to the requested value. "
                    "RockFlow shows that exact edit to the operator for approval before anything runs. Do not add, "
                    "remove, skip or otherwise change anything else in a protected test.")
        # Tests of behavior the request removes: only for the owner's own words, and never beside another decision.
        self.retired = frozenset(state.get("retired_tests") or ())
        self.retirable = frozenset() if (reproducing or pinned or self.tests_only or state["forced_checks"]
                                         or self.selected_targets is not None or not retirement.asked(request)) else (
            retirement.closed(repo, state["base"], self.cfg, self.hidden_paths) - self.project_tests)
        if self.looking:  # Only whether a plan could name these files. Nothing runs and nobody is asked.
            plan = {field: value for field, value in state["plan"].items() if field != "runs"}
            try:
                self._plan({**plan, "steps": list(plan["steps"]), "checks": list(plan["checks"]), "paths": [
                    *plan["paths"], *self.looking]}, state["forced_checks"], settled=plan.get("behaviors"))
            except Stop as exc:
                return str(exc)
            return ""
        if self.retirable:
            shared["removed_behavior"] = {"instructions": (
                "If this request removes a function, class or constant, change only the program. Do not plan or edit the "
                "existing tests of what is removed: RockFlow finds them, removes exactly those and asks the operator. "
                "Remove the definition itself and the statements that use it, and change no other behavior.")}
        declared = self._declared(repo, state["base"]) & self.project_tests  # A file only a yes opened has HOLD instead.
        if declared:
            shared["test_evolution"] = {"paths": sorted(declared)[:200],
                                        "instructions": evolution.PLAN_INSTRUCTIONS + " " + evolution.EDIT_INSTRUCTIONS}
        guarded = not (reproducing or self.tests_only or state["forced_checks"] or trigger.get("setup") or characterization(request)) and (
            regression_tests.wanted(change_intent(request), ["any.py"], self.checks.values()))
        if guarded:
            shared["regression_tests"] = regression_tests.instructions(bool(declared))
        if (state.get("rebased_from") or {}).get("carried") and self.selected_targets is not None:
            shared["carried_over"] = {"option_read_at": trigger["prior_analysis"]["selected_item"]["source_commit"], "note": (
                "The target moved after this option was chosen, and its change was carried over exactly. No file of the change and none its findings cite "
                "changed in between, but others did. Judge it on the source as it is now.")}
        if state.get("agreed_runs"):
            shared["agreed_without_running"] = {"steps": [dict(step=row["what"], why=row["why"]) for row in state["agreed_runs"]],
                                                "instructions": plan_runs.AGREED}
        if self.asking and state.get("confirmed_behaviors"):
            shared["confirmed_behaviors"] = {"behaviors": state["confirmed_behaviors"], "instructions": behaviors.HOLD}
        # A model sees the check catalog and work policy, never arbitrary shell execution.
        check_catalog = [check.contract(state["forced_checks"]) for check in self.checks.values()]
        shared.update(target_base=state["base"], target_project=str(self.cfg.repo))
        # What the request asks of a page's controls, resolved against the original page before planning, so a
        # request that does not single out one control is asked about first.
        requirement = None if reproducing else self._ui_requirement(record, repo, state, trigger)
        if reproducing:
            shared["reproduction"] = {"instructions": (
                "Reproduction only. Add one or more new unittest modules, in files that do not exist yet, that the "
                "project's mandatory unittest discovery collects. Each new test states the behavior the request "
                "expects with a direct assertion (for example assertEqual with the expected literal), so that it "
                "fails on the current code because of the reported defect. Do not change program source, existing "
                "tests or any other file, and do not fix the defect. RockFlow runs the new tests once after the "
                "operator approves, records what they observed and stops: nothing is corrected, reviewed or offered "
                "for Accept.")}
        if requirement and "question" in requirement:
            return self._question(record, requirement["question"])
        # Without a registered UI check, the change brings its own check of the page (see page_changes).
        # A move of code, such as "Move the search into its own module.", names nothing on a page and brings none.
        own_page = bool(requirement) and requirement.get("probe") is None and not requirement.get("code") and bool(
            requirement["kind"] not in ("move", "replace") or requirement.get("shown") or ui_requests.about_a_page(requirement))
        if own_page:
            shared["page_check"] = PAGE_CHECK
        probe_name = (requirement or {}).get("probe")
        # The probe runs on the candidate only when it resolved the request on the original. One that failed there
        # cannot verify anything on the candidate, and its failure there is not the candidate's to correct.
        compared_by = probe_name if requirement and ui_requests.resolved(requirement) else None
        if self.preview and state.get("plan") and not state["plan"].get("behaviors"):
            # The words came in an answer, or an earlier version did not hold the plan to them. What is staged stays; it is planned again.
            record.note("preview_replanned", plan=state["plan"])
            if state.get("checkpoint"):
                state.update(clarified_plan=True, verify_checkpoint=False)
            else:
                state.pop("clarified_plan", None)
                del state["plan"]
        if state.get("clarified_plan"):
            _, staged = repo.candidate(checkout, state["branch"], state["base"], state["plan"]["paths"])
            revised = self._revise_plan(repo, checkout, staged, record, shared, check_catalog,
                                        "Apply the operator's clarification to the existing candidate. "
                                        "Replace superseded optional checks.", clarified=True)
            state.pop("clarified_plan", None)
            if "question" in revised:
                return self._question(record, revised["question"])
        plan = state.get("plan")
        if plan is None:
            repo.candidate(checkout, state["branch"], state["base"], ())
            explorer = self._explorer(repo, record, request, cwd=checkout)
            carried, given = self._supply(record, "plan", explorer, (), state.get("read_windows"))
            with self._reads_kept(state, explorer):
                plan = self._ask("plan", {
                    **shared, **self._behavior_context(), "repository": explorer.overview(), "write_scope": self.cfg.write,
                    "checks": check_catalog, "required_checks": state["forced_checks"], **given,
                    **({"searches_already_made": state["searches_made"]} if given and state.get("searches_made") else {}),
                }, explorer, record, lambda v: self._plan(v, state["forced_checks"]), look=self._looked(explorer), inspect=True, carried=carried)
            state.pop("searches_made", None)
            if "question" in plan:
                return self._question(record, plan["question"], explorer)
            if "no_change" in plan:
                if state["forced_checks"]:
                    raise Stop("The proposed no-op does not address the observed weekly failure")
                return record.finish("no_change", summary=plan["no_change"], verification="not_run")
            state["plan"] = plan
            self._keep_windows(state, explorer)
            state["size_note"] = self._size_note(repo, state["base"], plan["paths"])
            record.note("planned", plan=plan)
            if (guarded and self.asking and not requirement and not state.get("requested_guard")
                    and not (about_display(request) or presentation_wording(request) or regression_tests.about_words(request))
                    and regression_tests.wanted(change_intent(request), plan["paths"], self.checks.values()) and not self._states_tests(plan["paths"])):
                # What a test should expect is asked about before any edit, so a missing one is asked for here and not later.
                state["requested_guard"] = True
                record.note("plan_without_test")
                plan = self._plan_a_test(record, repo, checkout, shared, check_catalog, plan)
        waiting = self._confirm_runs(record, repo, plan) or self._confirm_behaviors(record, plan)
        if waiting:
            return waiting
        recorded = state.get("pinned_expectation")
        if recorded and not pinned and recorded["path"] in plan["paths"]:
            # The plan was allowed that protected test for the stated call. An answer given since can change which
            # calls and values are meant, so the edit can no longer be offered: say that, not a policy refusal.
            raise Stop("This plan changes a protected test expectation for a call the request stated, and an answer "
                       "given since may change which calls or results are meant. Start a new request with --new and "
                       "the complete intended calls, inputs and expected returns.", category="verification")
        self._ensure_unprotected(plan["paths"])

        returned = None  # Edits already returned that wait for the plan to be extended by the files they need.
        while (self._may_correct(state) or state.get("verify_checkpoint")
               or state.get("clarified_correction")):
            if not returned:
                plan = self._withdraw_files(state)
            selected = [c for c in self.checks.values()
                        if c.always or c.name in plan["checks"] or c.name in state["forced_checks"] or c.name == compared_by]
            if not self.tests_only:  # What the project has a check for is run, whether or not the plan thought of it.
                more = check_setup.completing(selected, [c for c in self.checks.values() if c not in selected],
                                              repo.entries(state["base"]), Path(state["checkout"]))
                selected = [c for c in self.checks.values() if c in selected or c in more]
            state["selected_checks"] = [c.contract(state["forced_checks"]) for c in selected]
            state["requested_check_ids"] = {
                "plan": [self.check_ids[name] for name in dict.fromkeys(plan["checks"])],
                "selected": [self.check_ids[c.name] for c in selected],
                "baseline": [self.check_ids[c.name] for c in selected if c.baseline or measures_inventory(c)],
            }
            self._require_prerequisites(state, selected, plan)
            baseline = state.setdefault("baseline_checks", {})
            # Decided from the planned files, which bound every edit, before either version runs: both run the same.
            coverage = state["verification_coverage"] = {
                check.name: self._coverage(repo, record, check, state["base"], plan["paths"])
                for check in selected if check.focused}
            needed = [(check, coverage.get(check.name)) for check in selected
                      if (check.baseline or measures_inventory(check)) and (
                          baseline.get(check.name, {}).get("tree") != state["base"]
                          or baseline[check.name].get("coverage_modules") != (coverage.get(check.name) or {}).get("modules")
                          or (measures_inventory(check) and "inventory_complete" not in baseline[check.name]))]
            self._observe_original(record, needed, beside=not (reproducing or state.get("verify_checkpoint")))
            for check in selected:
                if check.always and baseline.get(check.name, {}).get("verification_evidence") == "pytest":
                    raise Stop(f"{check.name}: the configured runner reported pytest. Mandatory pytest coverage "
                               "comparison is unsupported.", category="verification")
            if not (self.observing or reproducing):
                # Known now, whatever the implementer would write: no candidate can be compared with this original.
                self._require_original(record, repo, selected)
            shared["baseline_checks"] = self._check_context([baseline[c.name] for c in selected if c.name in baseline])
            if guarded:
                shared["regression_tests"]["tests_that_name_the_changed_modules"] = regression_tests.near(
                    repo, state["base"], plan["paths"], lambda path: scoped(path, self.cfg.read) and not matches(path, self.hidden_paths))
            shared.pop("original_checks_running", None)
            if self.observing:
                shared["original_checks_running"] = {"names": [check.name for check, _ in needed], "note": (
                    "Still running on the original code. Do not assume that they pass or fail. Their result is "
                    "compared with this candidate before any of it is accepted as verified.")}
            staged_tree, previous_paths = repo.candidate(checkout, state["branch"], state["base"], plan["paths"])
            explorer = self._explorer(repo, record, request, cwd=checkout)
            shared["blocking_findings"] = state.get("blocking_findings", [])
            allow_replan = not state.get("plan_revised")
            returned, refused_files = returned if returned and returned[0] == staged_tree else None, ""
            partial = bool((state.get("feedback") or {}).get("continue_edits"))
            implemented = not state.get("verify_checkpoint")
            if not implemented:
                reply = {"summary": state.pop("test_review_summary", "Repeat verification of the recorded candidate."),
                         "edits": []}
            elif returned:
                reply, returned = returned[1], None
            else:
                carried, recovery = self._recover_reads(record, explorer, plan, staged_tree)
                given, there, twice = {}, set(previous_paths), set()
                # A carried candidate is new to this run: its first requests have seen none of it.
                shown = recovery or not partial or (state.get("rebased_from") or {}).get("carried")
                if not recovery:
                    # The text of a file that this change adds is sent once: as itself where it fits a whole excerpt, else in the diff.
                    new = there - set(self.originals) if shown else set()
                    long = {path for path in new if (checkout / path).is_file() and (checkout / path).read_bytes().count(b"\n") >= 240}
                    carried, given = self._supply(record, "implement", explorer, [p for p in plan["paths"] if p not in long],
                                                  [row for row in state.get("read_windows") or () if row.get("path") not in long])
                    twice = {read["path"] for page in carried for read in page["reads"] if read["path"] in new and "text" in read
                             and read["start"] == 1 and not read["excerpt_truncated"]}
                    if long:
                        given["candidate_diff_holds"] = {"files": sorted(long), "reason": "This candidate adds them. candidate_diff has their whole present text: no need to read them."}
                    if twice:
                        given["candidate_diff_leaves_out"] = {"files": sorted(twice), "reason": "This candidate adds them. Their whole present text is in observations. Read a file again if it is no longer there."}
                implement = {
                    **shared, "check_contracts": check_catalog, "plan": plan, "repository": explorer.overview(),
                    "staged_paths": previous_paths, "feedback": state.get("feedback"),
                    "candidate_diff": repo.diff("--cached", cwd=checkout, paths=sorted(there - twice) if twice else ()) if there - twice and shown else "",
                    "replan_available": allow_replan, **({"implementation_recovery": recovery} if recovery else {}),
                    **given,
                }
                try:
                    reply = self._ask("implement", implement, explorer, record, lambda value: self._implementation(
                        value, allow_replan=allow_replan, staged=_already_staged(state, staged_tree, checkout)),
                        look=self._looked(explorer), inspect=True, carried=carried)
                except LocalDeadline as exc:
                    self._remember_reads(state, plan, staged_tree, exc.inspections)
                    raise
                (state.get("deadline_recovery") or {}).pop("reads", None)  # Used. The bounded-batch request stays.
            if "question" in reply:
                return self._question(record, reply["question"], explorer)
            if "replan" in reply:
                plan = self._revise_plan(repo, checkout, previous_paths, record, shared, check_catalog, reply["replan"])
                if "question" in plan:
                    return self._question(record, plan["question"])
                waiting = self._confirm_runs(record, repo, plan) or self._confirm_behaviors(record, plan)
                if waiting:
                    return waiting
                continue
            unasked = self._unasked_tests(plan, reply["edits"]) if implemented and self.asking else []
            if unasked and self._ask_owner_first(state):
                # Nothing of this reply is written: what its tests check is the owner's to confirm first.
                record.note("behavior_unplanned", paths=unasked)
                plan = self._revise_plan(repo, checkout, previous_paths, record, shared, check_catalog, (
                    "The implementation needs files the plan did not name: " + ", ".join(unasked)
                    + ". Plan them, with the behaviors any test will check and the reason for any file beyond the selected option"),
                    ask=True)
                if "question" in plan:
                    return self._question(record, plan["question"])
                waiting = self._confirm_runs(record, repo, plan) or self._confirm_behaviors(record, plan)
                if waiting:
                    return waiting
                continue
            added, refused_files = self._added_files(state, reply["edits"]) if implemented else ([], "")
            if added and not self._planned_assets(added):
                # The original's checks are chosen from the planned files, so they are looked at again with these in
                # the plan. The edits themselves are kept: the implementer is not asked for them twice.
                extended = dict(plan, paths=type(plan["paths"])((*plan["paths"], *added)))
                reason = "The implementation needs files the plan did not name: " + ", ".join(added)
                state.setdefault("plan_history", []).append({"previous": plan, "reason": reason, "replacement": extended})
                state["unapplied_plan"], state["plan"] = plan, extended
                plan = extended
                state["plan_additions"] = [*state.get("plan_additions", ()), *added]
                record.note("plan_extended", paths=added, reason=reason)
                returned = (staged_tree, reply)
                continue
            clarified = None if reply.get("more_edits") else state.pop("clarified_correction", None)
            attempt = {"number": len(state["attempts"]) + 1, "summary": reply["summary"]}
            state["attempts"].append(attempt)
            record.note("edit_start", attempt=attempt["number"], summary=reply["summary"])
            written = [e for e in reply["edits"] if not (isinstance(e, dict) and e.get("path") in self.retirable)]
            if len(written) < len(reply["edits"]):
                state["tests_set_aside"] = sorted({*state.get("tests_set_aside", ()), *(
                    e["path"] for e in reply["edits"] if isinstance(e, dict) and e.get("path") in self.retirable)})
                reply["edits"] = written
            try:
                self._refuse_asset_edits(reply["edits"])
                attempt["edited"] = edit(repo, checkout, reply["edits"], plan["paths"], self.cfg.write)
                state.pop("mid_write", None)
                state.pop("unapplied_plan", None)
            except (Stop, OSError) as exc:
                if getattr(exc, "mid_write", False):
                    # The batch stopped while it was being written: files can be in place that were never staged.
                    # Only then is an unstaged checkout the engine's own, and Continue restores the recorded candidate.
                    state["mid_write"] = True
                if not isinstance(exc, Stop) or exc.category in ("git_tool", "temporary_failure"):
                    raise
                plan = self._withdraw_files(state)
                if refused_files and refused_files not in str(exc):
                    exc = Stop(str(exc) + ". " + refused_files, category=exc.category)
                attempt["edits_rejected"] = str(exc)
                if reproducing:  # Never corrected: the operator sends the reproduction again.
                    raise self._blocked(state, exc.category, "reproduction_edits_refused", continuable=False, reason=(
                        "Reproduction run: the implementer's edits were refused: " + str(exc)[:600]), action=(
                        "Nothing was run, corrected or committed. Send the reproduction request again; it may add "
                        "only new test modules."))
                asked = (state.get("feedback") or {}).get("protected_expectation")
                if asked and pinned:
                    # Asked for the one edit a protected test needs and answered with edits that cannot apply: the
                    # decision goes to the operator, with that edit, instead of around the loop again.
                    raise self._expectation_not_staged(state, pinned)
                unplanned = self.project_tests.intersection(
                    e["path"] for e in reply["edits"] if isinstance(e, dict) and isinstance(e.get("path"), str)) - set(plan["paths"])
                if unplanned and allow_replan:
                    exc = Stop(str(exc) + ". Nothing was written. Request a replan that includes "
                               + ", ".join(sorted(unplanned)) + " if the request changes what that test asserts",
                               category=exc.category)
                refusal = _digest((reply["edits"], str(exc)))
                if state.get("rejected_edits") == refusal:
                    # The first refusal was explained and may be fixable. The same edits again will be refused again.
                    raise self._unchanged(state, "the implementer repeated edits that were already refused: " + str(exc)[:600], step="another way to make this edit, or your decision about {}")
                state["rejected_edits"] = refusal
                state["feedback"] = {"edit_error": str(exc), "category": exc.category, **(
                    {"still_to_correct": state["requested_tidy_lines"]} if state.get("requested_tidy_lines") else {})}
                record.note("edits_rejected", error=str(exc), category=exc.category)
                continue
            state.pop("rejected_edits", None)
            if not reply.get("more_edits"):  # Only once applied: a refused batch leaves the staged one to protect.
                for field in ("deadline_recovery", "staged_edits"):
                    state.pop(field, None)
            tree, paths = repo.candidate(checkout, state["branch"], state["base"], plan["paths"])
            in_the_way = ""
            if implemented and paths and not reply.get("more_edits"):
                tree, paths, in_the_way, refused = self._retire(repo, record, checkout, tree, paths)
                plan = state["plan"]
                if refused:
                    if not self._may_correct(state) or state.get("requested_kept_tests"):
                        raise Stop(refused, category="policy")
                    state.update(verify_checkpoint=False, requested_kept_tests=True, feedback={"existing_tests": refused
                                 + " Your edits to existing tests were left out. Continue without them, or add a new test module."})
                    attempt.update(tree=tree, paths=paths)
                    state.setdefault("staged_summaries", []).append(reply["summary"])
                    record.note("verification_incomplete", reason="existing_tests_left_out", problem=refused)
                    continue
            attempt.update(tree=tree, paths=paths)
            failed_before = (state.get("failed_trees") or {}).get(tree)
            if implemented and (failed_before or tree in state.get("blocked_trees", [])):
                # A correction was asked for and the candidate is the one that already failed. Checks and review are
                # deterministic on a tree, so running them again would only repeat the failure and spend the budget.
                raise self._never_loaded(state) or self._unchanged(state, "the correction left the candidate identical to the one that already failed "
                                      "(tree " + tree[:12] + "). " + (
                                          failed_before or "The independent review would block it again"))
            if self.selected_targets is not None:  # For the review of the selected item: which targets changed.
                # Measured from the configured base when this candidate builds on an earlier one, so the review sees
                # everything acceptance would bring, not only this layer.
                origin = (trigger.get("prior_change") or {}).get("configured_base")
                whole = set(repo.names("diff", "--name-only", "--no-renames", "-z", origin, tree)) if origin else paths
                attempt["target_changes"] = {path: path in whole for path in sorted(self.selected_targets)}
            state.update(checkpoint=tree, verify_checkpoint=bool(paths))
            candidates.keep(record, repo, tree)  # Before anything can stop this pass: a check, its limit or a review.
            if not paths and reproducing:
                raise self._blocked(state, "evidence", "reproduction_empty", continuable=False, reason=(
                    "Reproduction run: the implementer staged no new test module"), action=(
                    "Nothing was run, corrected or committed. Send the reproduction request again."))
            if not paths:
                state["feedback"] = {"edit_error": "There is no change to verify"}
                record.note("empty_candidate")
                continue
            if reply.get("more_edits"):
                state["attempts"].pop()
                state.setdefault("staged_summaries", []).append(reply["summary"])
                state["verify_checkpoint"] = False
                state["feedback"] = {"continue_edits": "Earlier batch staged. Finish the approved plan."}
                earlier = state.get("staged_edits") or {}
                made = earlier.get("edits", ()) if earlier.get("tree") == staged_tree else ()
                state["staged_edits"] = {"tree": tree, "edits": sorted({*made, *_reapplicable(reply["edits"])}),
                                         **({"not_carried": earlier["not_carried"]} if earlier.get("not_carried") else {})}
                self._record_diff(record, repo, checkout)
                record.note("partial_edits", tree=tree, paths=paths)
                continue
            diff = self._record_diff(record, repo, checkout)
            record.note("candidate", tree=tree, paths=paths)
            untidy = [] if reproducing else repo.whitespace(checkout)  # A reproduction is never committed.
            if not untidy:
                state.pop("requested_tidy_lines", None)
            elif self.cfg.corrections:  # Without any it stops below, after what else is wrong with it was found.
                # Git refuses such lines at the end, so nobody is asked to approve them and nothing is run on them. It is a slip of the
                # reply, so it takes no correction from the change itself. It is asked for once.
                problem = UNTIDY + "; ".join(untidy[:12])
                if state.get("requested_tidy_lines") or repo.WINDOWS in problem:
                    raise self._untidy(state, untidy)
                state["attempts"].pop()
                if clarified:  # The pass the owner's answer opened is not used up by this.
                    state["clarified_correction"] = clarified
                state.update(verify_checkpoint=False, requested_tidy_lines=problem, feedback={
                    "edit_error": problem + ". Correct exactly these lines and change nothing else"})
                if attempt["edited"]:
                    state.setdefault("staged_summaries", []).append(reply["summary"])
                record.note("verification_incomplete", reason="untidy_lines", problem=problem[:600])
                continue
            if self.observing:
                # The candidate is staged and kept. From here on every step compares it with the original.
                self._join_original(record, needed)
                self._require_original(record, repo, selected)
                shared["baseline_checks"] = self._check_context([baseline[c.name] for c in selected if c.name in baseline])
                shared.pop("original_checks_running", None)
            if reproducing:
                return self._reproduce(record, repo, tree, paths, diff, selected, baseline, reply, attempt)
            additions = {}
            for check in selected:
                if check.regression_cases in paths:
                    additions[check.regression_cases] = added_literal_cases(repo, state["base"], tree, check.regression_cases)
            for path, required in state.get("required_literal_cases", {}).items():
                if additions.get(path, [])[:len(required)] != required:
                    raise Stop("The revised candidate dropped or changed a proposed regression example. "
                               "Its previous results cannot verify this revision.")
            if additions:
                state["required_literal_cases"] = additions
                attempt["proposed_cases"] = additions
            if selected and not all(self._check_permitted(repo, record, state["base"], c) for c in selected):
                raise Stop("The parent revision has no execution approval for these checks. Use the accepted project revision.")
            base_files = repo.entries(state["base"])
            cases = changed_cases(repo, state["base"], tree, paths, selected)
            # Changed tests their module declares as observations of displayed UI behavior. Read as a literal.
            # One that cannot be read, or names a fixture both versions cannot share, is the implementer's to correct,
            # before anyone is asked to approve anything. Nothing ran, so it takes no correction from the change itself;
            # it has a bound of its own: two different problems in one run.
            try:
                ui_declared, malformed = ui_observations.declarations(repo, tree, cases, state["base"]), None
            except Stop as exc:
                ui_declared, malformed = {}, exc
            problem = str(malformed) if malformed else ui_observations.fixture_problem(repo, state["base"], tree, ui_declared)
            told = state.get("display_check_problems", [])
            if (problem and self.cfg.corrections and state.get("approved_test_tree") != tree and problem not in told
                    and len(told) < 2):
                state["attempts"].pop()
                state.update(verify_checkpoint=False, display_check_problems=told + [problem],
                             feedback=ui_observations.correction(problem))
                if attempt["edited"]:
                    state.setdefault("staged_summaries", []).append(reply["summary"])
                record.note("verification_incomplete", reason="display_check_malformed", problem=problem[:600])
                continue
            if malformed:
                raise malformed
            # A request that places, moves or replaces a control is decided by that control, its place and its click
            # result, however the original's source writes it and whatever else the candidate's tests show: an ordinary
            # test never says which control it observed. Only the project's UI probe, or for a new control a declared
            # check of it, can show them; without them the candidate is kept with its exact patch and Accept is
            # withheld. Without a probe, a request that names code the original defines, containing no text the request
            # names, changes that code instead (see ui_requests.code_only): the usual evidence rules decide, with a test
            # that calls that code.
            ui_required = bool(requirement) and bool(probe_name or ui_declared or not requirement.get("code"))
            code_named = requirement["code"] if requirement and not ui_required else None
            # What such a request still needs when nothing resolved it, said instead of advice to set up unittest
            # examples, which cannot show a control.
            ui_missing = ui_requests.missing(requirement) if ui_required else None
            recommendation = (trigger.get("prior_analysis") or {}).get("selected_recommendation", "")
            intent = change_intent(request, repair=bool(state["forced_checks"]))
            if recommendation and intent != "fix":
                intent = change_intent(recommendation)
            # An explicit request for characterization tests only, in the operator's own words (never a selected item's
            # or a weekly task's): "regression tests" there names a kind of test, not a defect. Whether the candidate is
            # that characterization is decided below from what it changes and how its tests ran, not from the words.
            characterizing = characterization(request) and not recommendation and not state["forced_checks"]
            if characterizing:
                intent = characterization_intent(request)
            existing_source = any(p in base_files and p.endswith(".py") and not test_module(p)
                                  and "tests" not in Path(p).parts[:-1] for p in paths)
            needs_comparison = intent == "fix" or (intent is None and existing_source and
                                                    any(measures_inventory(c) for c in selected))
            if stated_examples and existing_source and not any(c.regression_cases for c in selected):
                # The entire request specifies existing calls. Words inside quoted data cannot turn it into a feature.
                needs_comparison = True
                intent = "fix"
            wording = request if characterizing or intent == change_intent(request) else recommendation
            # A request worded as an addition whose patch replaces existing program code, rather than only inserting
            # next to it, changes existing behavior: the wording does not decide, the diff does. It needs evidence
            # observed on both versions. A genuinely new control or operation can still be shown with evidence from
            # the candidate, but not as the only evidence for the code it replaced.
            changes_existing = False
            if (intent == "feature" and existing_source and not needs_comparison and not presentation_only(paths)
                    and any(measures_inventory(c) for c in selected)
                    and rewritten_source(repo, state["base"], tree, paths)):
                if presentation_wording(wording):
                    # Layout or appearance wording does not waive the comparison that a rewrite of existing program
                    # code needs: only a markup or style change is a presentation change. A control new with this
                    # change can still be shown as new.
                    needs_comparison = True
                else:
                    changes_existing = True
            # The request says something stays as it is: a declared UI check must then show it kept. A control the
            # request moves or replaces is shown by the project's UI probe instead (see ui_requests).
            probed = bool(probe_name) and requirement["kind"] in ("move", "replace", "arrange")
            keep = keeps_behavior(wording) and not probed
            if state.get("approved_test_tree") == tree and (state.get("evidence_plan") or {}).get("required"):
                # The comparison requirement presented for approval dominates later category inference.
                needs_comparison = True
                if intent in ("feature", "refactor"):
                    intent = "fix"
            page_only, page_problem = False, ""
            # An approval makes the comparison dominate above; what the request itself says does not change with it.
            if ui_required and own_page or not requirement and change_intent(wording, repair=bool(state["forced_checks"])) != "fix" and not page_changes.WORKINGS.search(wording) and not any(check.ui_probe for check in self.checks.values()) and (
                    about_display(wording) or presentation_wording(wording)):
                page_only, page_problem = self._page_only(repo, state, tree, paths, requirement if own_page else None, wording)
            expectation = None
            if self.expectation_paths.intersection(paths):
                # Held to the one supported edit before any other rule looks at this candidate, and long before a
                # check runs on it. Anything else staged in a protected test stops here, with the reason.
                expectation = self._staged_expectation(repo, record, tree, pinned, selected, baseline)
                needs_comparison, intent = True, "fix"
            elif pinned:
                # The request contradicts that assertion, so no candidate can pass the mandatory suite with it in
                # place. Known before anything runs: asking for an approval now would only lead to that failure.
                edit_needed = protected_expectations.edit_view(pinned)
                if not state.get("requested_expectation_edit") and self._may_correct(state):
                    state.update(verify_checkpoint=False, requested_expectation_edit=True, feedback={"protected_expectation": dict(
                        edit=edit_needed, instruction="This protected assertion pins the value the request changes. Stage "
                        "exactly one more edit: replace only that expected string literal with the requested value. "
                        "Request a replan if its file is outside the plan. Change nothing else in a protected test.")})
                    if attempt["edited"]:
                        state.setdefault("staged_summaries", []).append(reply["summary"])
                    record.note("verification_incomplete", reason="protected_expectation_not_staged", **edit_needed)
                    continue
                raise self._expectation_not_staged(state, pinned)
            if in_the_way:
                raise self._blocked(state, "protected_edit", "removed_behavior_still_tested", reason=in_the_way, action=(
                    "You were not asked to approve anything. Change those tests in the project first, or restate the "
                    "request; Continue asks the implementer for another candidate."),
                    feedback={"removed_behavior": in_the_way})
            unconfirmed = ""
            evolved, state["evolved_tests"] = None, sorted((self.project_tests | self.retired).intersection(paths))
            if state["evolved_tests"]:
                wanted = self._evolution_wording(state)
                try:
                    evolved = evolution.plan(repo, state["base"], tree, state["evolved_tests"], paths, wording=wanted,
                                             preserving=evolution.preserving(wanted), retired=self._retirement(repo, state, tree))
                except evolution.Refused as exc:
                    problem = str(exc)
                    held = {"test_evolution": dict(problem=problem, instruction=(
                        behaviors.HOLD if self.asking and not declared.intersection(state["evolved_tests"]) else evolution.EDIT_INSTRUCTIONS))}
                    if self._may_correct(state) and not state.get("requested_test_correction"):
                        state.update(verify_checkpoint=False, requested_test_correction=True, feedback=held)
                        if attempt["edited"]:
                            state.setdefault("staged_summaries", []).append(reply["summary"])
                        record.note("verification_incomplete", reason="unsupported_test_change", problem=problem)
                        continue
                    raise self._blocked(
                        state, "protected_edit", "unsupported_test_change", paths=state["evolved_tests"],
                        reason="This candidate changes an existing project test in a way that cannot be verified: " + problem,
                        action="Continue asks the implementer to correct the test change; or abandon this candidate, or "
                               "restate the request.", feedback=held)
                cases = evolved.cases(cases)
                if self.asking:
                    unconfirmed, askable = behaviors.beyond(state.get("confirmed_behaviors") or (), evolved, declared)
                    if askable and (state["evolved_tests"][0] in declared or state.get("requested_confirmed_test")
                                    or not self._may_correct(state)) and self._ask_owner_first(state):
                        # A declared test may change, and in another one a correction did not settle it. What either should
                        # expect is the owner's to confirm. Asking consumes no correction.
                        if attempt["edited"]:
                            state.setdefault("staged_summaries", []).append(reply["summary"])
                        state["test_review_summary"] = reply["summary"]
                        state["attempts"].pop()
                        record.note("behavior_unplanned", problem=unconfirmed)
                        plan = self._revise_plan(repo, checkout, paths, record, shared, check_catalog, (
                            unconfirmed + ". Keep the plan and state in behaviors what each new or changed test asserts, so the owner is asked"),
                            ask=True)
                        if "question" in plan:
                            return self._question(record, plan["question"])
                        state["verify_checkpoint"] = True  # A yes settles this candidate as it is.
                        waiting = self._confirm_runs(record, repo, plan) or self._confirm_behaviors(record, plan)
                        if waiting:
                            return waiting
                        continue
                if evolved.kind != "refactor":
                    # A revised or retired expectation is a claim about both versions, whatever the wording suggested.
                    needs_comparison, intent = True, "fix" if intent in (None, "refactor") else intent
            if self.asking and not unconfirmed:
                # Shown without a test because the owner asked to see it, and told so: it asks for none while the plan has none.
                bare = not cases and not self._states_tests([*plan["paths"], *paths])
                unconfirmed = behaviors.untested([row for row in self._meant_behaviors(state, plan) if not (bare and row.get("no_test"))], repo, state["base"], tree, cases, [
                    path for path in self._states_tests(paths) if not test_module(path)])
                if state.get("planned_guard") and not cases:
                    unconfirmed = ""  # Its test was RockFlow's idea. It is asked for below, and the result says when there is none.
            if unconfirmed:
                correction = {"confirmed_behavior": {"problem": unconfirmed, "instruction": behaviors.HOLD}}
                if self._may_correct(state) and not state.get("requested_confirmed_test"):
                    state.update(verify_checkpoint=False, requested_confirmed_test=True, feedback=correction)
                    if attempt["edited"]:
                        state.setdefault("staged_summaries", []).append(reply["summary"])
                    record.note("verification_incomplete", reason="not_the_confirmed_behavior", problem=unconfirmed)
                    continue
                raise self._blocked(
                    state, "verification", "not_the_confirmed_behavior", feedback=correction,
                    reason="The tests do not check what you confirmed: " + unconfirmed,
                    action="Continue asks the implementer to correct them; or abandon this candidate, or restate the request.")
            for check in selected:
                if measures_inventory(check):
                    if not baseline[check.name].get("inventory_complete"):
                        raise self._original_incomplete(check, baseline[check.name])
                    assets = [path for path in changed_baseline_assets(check, base_files, paths)
                              if not (expectation and path == expectation["path"]) and path not in state["evolved_tests"]]
                    if assets:
                        raise self._assets_changed(state, assets, ", ".join(assets[:12]))
                if check.ui_probe and any(matches(path, check.protected_paths) for path in paths):
                    probed = [path for path in paths if matches(path, check.protected_paths)]
                    raise self._assets_changed(state, probed, "the UI probe's files " + ", ".join(probed)[:600])

            if self.retired:
                again = self._only_removal(repo, record, evolved, selected, baseline, reply, attempt)
                if again:
                    continue

            uncollected = sorted(label for label, (path, _, _) in cases.items() if not comparable_module(path, selected))
            if uncollected and any(measures_inventory(c) for c in selected):
                state.update(verification="unverified_tests")
                raise Stop("Required tests fall outside configured unittest discovery: " + ", ".join(uncollected[:12])
                           + ". Candidate checks have not run.", category="verification")
            prior_assertions = {c.name: protected_failures(c, baseline.get(c.name, {}), base_files) for c in selected}
            retained_failure = any(c.regression_cases and measures_inventory(c) and "FAIL" in
                                   baseline[c.name].get("literal_outcomes", {}).values() for c in selected)
            eligible_examples = any(additions.get(c.regression_cases) and measures_inventory(c) for c in selected)
            has_evidence_plan = eligible_examples or retained_failure or any(prior_assertions.values()) or any(
                comparable_module(path, selected) for path, _, _ in cases.values()) or probed or bool(evolved and evolved.rows)
            needs_approval = selected and not all(self._check_permitted(repo, record, tree, c) for c in selected)
            command = self._command(state, tree)
            unapproved = bool(command) and (state.get("approved_command") != command["digest"] or state.get("approved_test_tree") != tree)
            needs_approval = needs_approval or unapproved
            if not command:
                state.pop("command_run", None)  # Of an earlier plan.
            # A request worded as a feature that changes existing source is asked once for an example too. It keeps
            # its own evidence rule: without one it goes on, and says so before anything is approved.
            wants_case = needs_comparison or (intent == "feature" and existing_source
                                              and any(measures_inventory(c) for c in selected))
            setup = evidence_setup(self.cfg, base_files, selected, self.selected_targets)
            bindings = {}
            for check in selected:
                path = check.regression_cases
                if path and measures_inventory(check):
                    # Shared input files cannot establish which registered harness made the observation.
                    bindings[path] = None if path in bindings else registered_scope(
                        repo, state["base"], tree, self.cfg, check, self.hidden_paths)
            # A native count/return assertion cannot testify for another changed operation.
            # An independent proposed test or existing failing assertion has its own comparison path.
            if needs_comparison and len(bindings) == 1 and not cases and not any(prior_assertions.values()):
                path, scope = next(iter(bindings.items()))
                if scope:
                    outside = uncovered_operations(repo, state["base"], tree, set(paths) - {path}, scope, request + " " + recommendation)
                    if outside:
                        issue = ("The registered example exercises " + scope["function"] +
                                 ". It cannot verify changes to " + ", ".join(outside) +
                                 ". Provide a named project assertion for that operation.")
                        state.update(verification="unverified_fix", evidence_blocker={"missing": issue},
                                     assertion_scopes=bindings)
                        raise Stop(issue, category="verification")
            if needs_comparison and not bindings and stated_examples and not literal_request:
                issue = ("Your clarification may change which calls or results to verify. Start a new request "
                         "with --new and the complete intended calls, inputs and expected returns.")
                state.update(verification="unverified_fix",
                             evidence_blocker={"code": "independent_observation_missing", "missing": issue})
                raise Stop(issue, category="verification")
            examples = literal_request if needs_comparison and not bindings else []
            comparison_cases = cases
            observation, observation_gap, grant = {}, "", None
            if examples:
                supported = [c.name for c in selected if measures_inventory(c) and c.baseline and c.visibility == "visible"
                             and c.argv[1:4] == ("-m", "unittest", "discover")]
                if type(self.runner) is LocalRunner and supported:
                    # An unchanged owner assertion can supply its own proof when no new tests were proposed.
                    if not cases:
                        comparison_cases = {}
                        for name in supported:
                            sites = baseline[name].get("assertion_sites", {})
                            for identity in prior_assertions[name]:
                                _, cls, method = identity.rsplit(".", 2)
                                for path, _, failed_in in sites.get(identity, []):
                                    if failed_in == method:
                                        comparison_cases[f"{path}::{cls}.{method}"] = (path, cls, method)
                    observation, observation_gap = requested_checks.observation_plan(
                        repo, state["base"], tree, paths, comparison_cases, examples, self.cfg, self.hidden_paths,
                        expectation=expectation, evolved=state["evolved_tests"])
                    if observation:
                        observation.update(checks=supported, examples=examples)
                        grant = dict(version=1, base=state["base"], tree=tree, examples=examples, checks=sorted(supported))
                        if state.get("approved_call_observation") != grant:
                            needs_approval = True
                else:
                    observation_gap = "The configured runner does not measure direct calls in mandatory visible unittest discovery."
            assessed = evolved.inventory() if evolved else None
            if evolved and not needs_approval and ((state.get("evidence_plan") or {}).get("test_evolution") or {}).get(
                    "inventory") != assessed:
                needs_approval = True  # What was shown for approval described other test changes.
            decision = None
            if expectation:
                decision = protected_expectations.grant(state["id"], self.identity, state["base"], tree, self.context["checks"],
                                                        [c.name for c in selected], protected_expectations.edit_view(expectation))
                if (state.get("approved_expectation") or {}).get("digest") != decision["digest"]:
                    needs_approval = True  # An approval of another candidate, base, project or check set covers nothing here.
            removal = None
            if self.retired:
                removal = retirement.grant(state["id"], self.identity, state["base"], tree, self.context["checks"],
                                           [c.name for c in selected], evolved)
                needs_approval = needs_approval or (state.get("approved_retirement") or {}).get("digest") != removal["digest"]
            # The owner's rule for page changes needs passing tests, and nothing else that decides this request.
            page_only = page_only and not (bindings or examples or expectation or self.retired or self.tests_only or (evolved and evolved.rows)) and any(
                measures_inventory(c) for c in selected)
            # Not asked for where a registered check already shows it, or where no new test could be written or run.
            if (ui_required and own_page and not ui_declared and needs_approval and not any(prior_assertions.values())
                    and self._new_test_module(selected, base_files) and self._request_case(record, plan, selected, base_files, displayed=PAGE_CHECK)):
                if attempt["edited"]:
                    state.setdefault("staged_summaries", []).append(reply["summary"])
                continue
            if ((examples and observation_gap) or (wants_case and not has_evidence_plan)) and (needs_approval or not selected):
                can_request = not examples or observation_gap == requested_checks.DIRECT_TESTS_NEEDED
                if can_request and self._request_case(record, plan, selected, base_files,
                                                      optional=not (needs_comparison or changes_existing),
                                                      direct_examples=examples):
                    if attempt["edited"]:
                        state.setdefault("staged_summaries", []).append(reply["summary"])
                    continue
                if ui_missing and (needs_comparison or changes_existing) and not page_only:
                    missing = self._page_unproven(page_problem) if own_page else ui_missing
                    state.update(verification="unverified_fix",
                                 evidence_blocker=dict(code="independent_observation_missing", missing=missing))
                    raise Stop("No check here can show the requested control, so RockFlow stopped before asking for any "
                               "approval. " + missing + " Candidate checks have not run.", category="verification")
                if needs_comparison and not page_only:
                    blocker = (dict(code="independent_observation_missing", missing=observation_gap + " Missing: " +
                                    "; ".join(map(requested_checks.describe, examples))) if examples
                               else self._evidence_blocker(state, setup))
                    state.update(verification="unverified_fix", evidence_blocker=blocker)
                    raise Stop("Nothing here shows yet that this change works, so RockFlow stopped "
                               "before asking for any approval. What is missing: " + blocker["missing"]
                               + ". Candidate checks have not run.", category="verification")
                if changes_existing and not page_only:
                    blocker = self._evidence_blocker(state, setup)
                    state.update(verification="unverified_fix", evidence_blocker=blocker)
                    raise Stop(self._replaced_code(repo, state["base"], tree, paths) + " No check in this candidate "
                               "compares the two versions, so RockFlow stopped before asking for any approval. What is "
                               "missing: " + blocker["missing"] + ". Candidate checks have not run.", category="verification")
            guards = sorted(cases)
            guard_due = (guarded and not (needs_comparison or characterizing or page_only or ui_required or expectation or self.retired or self.tests_only)
                         and regression_tests.wanted(intent, paths, selected) and not (additions or probed or any(prior_assertions.values()) or evolved and evolved.rows)
                         and not regression_tests.without_effect(repo, state["base"], tree, paths))
            if (guard_due and not guards and state.get("approved_test_tree") != tree and not state.get("written_guard")
                    and not state.get("requested_regression_evidence") and self.cfg.corrections and self._open_test_module(selected, base_files)
                    and (not self.asking or self._states_tests(plan["paths"]))
                    and self.cfg.budgets.calls_per_run - state.get("model_calls", 0) >= 6):  # The review and a correction keep the calls they need.
                # Once, before any approval, and beside the corrections of the change itself. Without a useful test the change goes on as it is.
                state["written_guard"] = True
                if self._write_a_test(record, repo, checkout, shared, check_catalog, plan, selected, tree):
                    state["attempts"].pop()
                    if clarified:
                        state["clarified_correction"] = clarified
                    if attempt["edited"]:
                        state.setdefault("staged_summaries", []).append(reply["summary"])
                    state.update(verify_checkpoint=True, test_review_summary=reply["summary"])
                    plan = state["plan"]
                    continue
            if state.get("planned_guard"):
                # RockFlow asked for these, not the owner: a plan does not wait for a test that nobody could write or that has another name.
                unwritten = set(state["planned_guard"]).difference(paths)
                if unwritten:
                    plan = state["plan"] = dict(plan, paths=type(plan["paths"])(path for path in plan["paths"] if path not in unwritten))
                if not cases:
                    state.pop("behavior_consent", None)  # That yes was to a test, and there is none. The owner approves the exact candidate.
            # Known before anything runs: assertion_evidence credits no ordinary assertion where a comparison is needed.
            display = needs_comparison and about_display(wording)
            if (display and needs_approval and cases and not (bindings or examples or ui_declared or ui_required or expectation)
                    and not (evolved and evolved.rows) and self._request_case(record, plan, selected, base_files, displayed=DISPLAY_TEST)):
                if attempt["edited"]:
                    state.setdefault("staged_summaries", []).append(reply["summary"])
                continue
            # A declared check verifies the request only where it observes what the request names. Decided from the words
            # and the source before anything runs, and applied to the finished proof below.
            astray = ""
            if ui_declared and not (bindings or examples or ui_required or expectation):
                astray = self._unobserved(repo, state, tree, paths, ui_declared, "\n\n".join(
                    [request, recommendation] + [str(row.get("answer", "")) for row in state["answers"]]))
            if astray and needs_approval and (needs_comparison or changes_existing):
                if self._request_case(record, plan, selected, base_files, displayed=astray + " " + ui_requests.OBSERVE_REQUESTED):
                    if attempt["edited"]:
                        state.setdefault("staged_summaries", []).append(reply["summary"])
                    continue
                state.update(verification="unverified_fix",
                             evidence_blocker=dict(code="independent_observation_missing", missing=astray))
                raise Stop(astray + " RockFlow stopped before asking for any approval, and candidate checks have not run. "
                           + ui_requests.OBSERVE_REQUESTED, category="verification")
            if problem and needs_approval and needs_comparison:
                # The fixture is still not one file on both versions, so the runs and the review could not verify this.
                state.update(verification="unverified_fix",
                             evidence_blocker=dict(code="independent_observation_missing", missing=problem))
                raise Stop(problem + " RockFlow stopped before asking for any approval, and candidate checks have not run. "
                           "Use the project's own fixture as it is, or add a new data file.", category="verification")
            if needs_approval:
                if diff != repo.diff(state["base"], tree, complete=True):
                    raise Stop("The displayed diff differs from the candidate. Review this change manually.")
                if attempt["edited"]:
                    state.setdefault("staged_summaries", []).append(reply["summary"])
                state["test_review_summary"] = reply["summary"]
                state["test_review_tree"] = tree
                state["test_review_digest"] = sha256(diff.encode("utf-8")).hexdigest()
                # What the approved run can show, recorded before the operator is asked for anything.
                state["evidence_plan"] = self._evidence_plan(state, additions, cases, selected, prior_assertions,
                                                             retained_failure, needs_comparison, intent, setup)
                if characterizing and not needs_comparison:
                    state["evidence_plan"]["characterization"] = True
                if command:
                    state["evidence_plan"]["command"] = command
                also = "\n\n" + plan_runs.statement(command) if command else ""
                if examples:
                    state["evidence_plan"].update(requested_calls=examples, observation_gap=observation_gap,
                                                  call_observation=grant)
                if bindings:
                    state["evidence_plan"]["assertion_scopes"] = bindings
                if ui_required:  # As in ui_requests.apply below.
                    state["evidence_plan"]["ui_request"] = self._page_plan(
                        ui_declared, page_only, page_problem) if own_page else ui_requests.describe(requirement)
                    if probed and ui_requests.resolved(requirement) and state["evidence_plan"]["status"] == "none":
                        state["evidence_plan"].update(status="assembled", ui_probe_compares=True)
                        state["evidence_plan"].pop("setup", None)
                elif page_only and state["evidence_plan"]["status"] == "none":
                    state["evidence_plan"]["ui_request"] = self._page_plan(ui_declared, page_only, page_problem)
                if page_only and state["evidence_plan"]["status"] == "none":
                    state["evidence_plan"].update(status="page")
                    state["evidence_plan"].pop("setup", None)
                if evolved:
                    state["evidence_plan"].update(status="assembled", test_evolution=dict(
                        inventory=assessed, kind=evolved.kind, tests=evolved.tests()))
                    state["evidence_plan"].pop("setup", None)
                if ui_declared:
                    state["evidence_plan"]["ui_observations"] = [
                        {field: row[field] for field in ("module", "test", "control", "action", "fixture", "original")
                         if field in row} for row in ui_declared.values()]
                state["attempts"].pop()  # Waiting for the operator does not consume a correction.
                earlier = next((a for a in reversed(state["attempts"]) if a.get("checks")), None)
                state.pop("test_review_supersedes", None)
                if earlier:
                    state["test_review_supersedes"] = {"tree": earlier["tree"], "reason": self._superseded(earlier)}
                state.pop("protected_expectation_review", None)
                state.pop("approved_expectation", None)
                state.pop("retirement_review", None)
                state.pop("approved_retirement", None)
                if removal:
                    state["retirement_review"] = removal
                    state["evidence_plan"]["test_retirement"] = retirement.statement(removal, request)
                    record.note("test_retirement_review", digest=removal["digest"], tree=tree,
                                tests=[row["test"] for row in removal["tests"]])
                    return record.finish("needs_input", question=retirement.question(removal, request).replace(
                        retirement.reply(removal), plan_runs.bound(retirement.reply(removal), state)) + also)
                if decision:
                    # The decision is this one edit. Its approval names it and, through the digest, the project, the
                    # base, this exact candidate and the check configuration; an approval to run tests does not.
                    state["protected_expectation_review"] = decision
                    state["evidence_plan"]["protected_expectation"] = decision["edit"]
                    record.note("protected_expectation_review", digest=decision["digest"], tree=tree, **decision["edit"])
                    return record.finish("needs_input", question=protected_expectations.question(
                        decision, evidence_statement(state["evidence_plan"])).replace(
                            protected_expectations.reply(decision), plan_runs.bound(protected_expectations.reply(decision), state)) + also)
                if state.get("approved_test_tree") != tree and self._consented(state) and not command and not (
                        evolved and behaviors.unshown(state["confirmed_behaviors"], evolved)):
                    # The owner confirmed what these tests check, in this run, and they check exactly that (see above). A test
                    # that is removed or changed without being in the question, or a protected expectation, keeps its approval.
                    self._approve_candidate(state)
                    state.setdefault("consented_trees", []).append(tree)
                    record.note("test_execution_confirmed", tree=tree, consent=_digest(state["behavior_consent"]),
                                checks=state["approved_check_names"])
                    continue
                held = ""
                if self.cfg.review_before_first_run and state.get("approved_test_tree") != tree and not command:  # A command is always the person's.
                    result = self._review_before_first_run(repo, record, tree, paths, diff, shared, evolved)
                    if result["verdict"] == "clear":
                        self._approve_candidate(state)
                        continue
                    held = first_run.said(result)
                return record.finish("needs_input", question=(
                    held + (plan_runs.statement(command) + "\n\n" if command else "") + "Candidate checks have not run. " + " ".join(evidence_statement(state["evidence_plan"]))
                    + "".join(f" {name} runs only the tests of {', '.join(found['areas'])}, as the project owner's "
                              "settings allow for these files, not the whole suite."
                              for name, found in coverage.items() if found["level"] == "focused")
                    + " Review the complete diff, including source and any test changes. "
                    "To approve this exact candidate for the configured checks and "
                    f"baseline comparison{' and that one command' if command else ''}, reply: "
                    + plan_runs.bound(f"Run reviewed tests {state['id']} {tree}", state)))
            if expectation and (state.get("approved_expectation") or {}).get("digest") != decision["digest"]:
                raise Stop("A protected test expectation changed without approval of that exact edit.", category="protected_edit")
            if removal and (state.get("approved_retirement") or {}).get("digest") != removal["digest"]:
                raise Stop("Existing tests were removed without approval of exactly those tests.", category="protected_edit")
            if state.get("staged_summaries"):
                attempt["staged_summaries"] = state.pop("staged_summaries")
            results = []
            attempt["checks"] = results
            known = self._still_failing(repo, record, tree, selected)
            results.extend([known] if known else [])
            for check in selected if not known else ():
                result = self._check_candidate(repo, record, tree, check, coverage.get(check.name))
                if check.always and result["verification_evidence"] == "pytest":
                    result["error"] = "Mandatory pytest coverage comparison is unsupported."
                if measures_inventory(check) and not result["error"]:
                    result["baseline_inventory_tree"] = baseline[check.name]["tree"]
                    result["baseline_identity_count"] = len(baseline[check.name].get("unittest_outcomes", {}))
                    result["error"] = inventory_problem(baseline[check.name], result,
                                                        ui_observations.skipped(ui_declared, check, result),
                                                        evolution.reconciled(evolved, check) if evolved and any(
                                                            discovered_module(check, p) for p in evolved.paths) else ())
                    if result["error"]:
                        result["result"] = "failed"
                if check.name in state["forced_checks"] and result["observed_failure_line"]:
                    result["failure_marker_present"] = True
                    record.note("defect_marker_present", name=check.name, marker=check.failure_line)
                results.append(result)
                record.note("verification_progress", done=len(results), total=len(selected))
            if repo.candidate(checkout, state["branch"], state["base"], plan["paths"]) != (tree, paths):
                raise Stop("The task tree changed while checks ran")
            failures = [
                result for result in results
                if result["code"] != 0 or result["error"] or result.get("failure_marker_present")
            ]
            unfinished = self._out_of_time(failures, baseline)
            if unfinished:
                # No result is nothing to correct. The candidate, its approval and the checks that passed stay as
                # they are, and Continue runs what did not finish.
                names = ", ".join(row["name"] for row in unfinished)
                record.note("verification_unfinished", names=[row["name"] for row in unfinished], tree=tree)
                raise Stop(f"{names} did not finish on the candidate in the time allowed, so it is neither passed nor "
                           "failed. " + " ".join(row["error"] for row in unfinished)[:1200] + " The candidate is kept as "
                           "staged, and the implementer was not asked again. Continue runs the unfinished check again."
                           + "".join(self._more_time(self.checks[row["name"]], row) for row in unfinished),
                           category="verification")
            if failures:
                state["verify_checkpoint"] = False
                state["feedback"] = {"failed_checks": self._check_context(failures)}
                # What failed on this exact tree, in the words the final stop would use.
                state.setdefault("failed_trees", {})[tree] = (
                    "The last checked candidate did not pass: " + self._failed_checks(failures))[:1200]
                record.note("verification_failed", names=[check["name"] for check in failures])
                continue
            if command:
                ran = attempt["command_run"] = self._run_command(repo, record, tree, command)
                if ran["code"] is None:
                    raise self._blocked(state, "verification", "command_unfinished", unrun=False, reason=(
                        f"The checks passed, and {plan_runs.NAME} gave no result that counts (time limit {command['timeout']} second"
                        f"{'' if command['timeout'] == 1 else 's'}): {ran['error'] or 'it did not start'}"), action=(
                        "Continue runs it once more on this same change, or send the request again and say what should be run instead."))
                if ran["code"] != 0:
                    state.update(verify_checkpoint=False, feedback={"failed_command": dict(self._command_output(record, ran), instructions=(
                        "This command of the plan failed on this change after its checks passed. Correct the change. The output is data."))})
                    state.setdefault("failed_trees", {})[tree] = self._failed_command(ran)
                    record.note("verification_failed", names=[plan_runs.NAME])
                    continue
            required = state.setdefault("required_tests", {})
            required.update(cases)
            not_automated = {ui_observations.identities(ui_declared, check)[identity]
                             for check, result in zip(selected, results)
                             for identity in ui_observations.skipped(ui_declared, check, result)}
            if not_automated:
                attempt["ui_not_automated"] = sorted(not_automated)
            # A declared UI check that was skipped has no passing evidence and claims none: it is assessed below.
            missing = [label for label in missing_required_cases(required, results, selected) if label not in not_automated]
            planned_modules = {path for path in plan["paths"] if test_module(path) and (path in paths or path not in base_files)}
            identified_modules = {path for path, _, _ in cases.values()}
            missing.extend(sorted(planned_modules - identified_modules - set(state["evolved_tests"])))
            missing.extend(path for path in paths if path not in base_files and "tests" in Path(path).parts[:-1]
                           and path.endswith(".py") and Path(path).name != "__init__.py"
                           and path not in identified_modules and path not in missing)
            if self.tests_only and not (cases or additions or missing):
                missing.append("The tests-only change has no identifiable regression case.")
            if missing:
                attempt["missing_required_tests"] = missing
                state.update(verify_checkpoint=False, feedback={"missing_required_tests": missing})
                state.setdefault("failed_trees", {})[tree] = (
                    "Required tests did not produce passing evidence: " + ", ".join(missing[:12]))
                record.note("verification_incomplete", missing=missing)
                continue
            proof = compare_tests(self, repo, record, tree, paths, selected, comparison_cases, diff, observation=observation,
                                  fixtures=ui_observations.approved_fixtures(repo, state["base"], tree, ui_declared),
                                  not_automated=set(ui_declared))
            form = test_form(proof)  # Before other evidence is written into the report.
            for check, result in zip(selected, results):
                path = check.regression_cases
                # Registered proof checks relevance below. Otherwise, changed tests must supply their own proof.
                if bindings or not (comparison_cases or additions):
                    # Dynamic literal methods have their own paired comparison below.
                    literal_names = {check.case_test_class + ".test_" + key
                                     for key in baseline.get(check.name, {}).get("literal_outcomes", {})}
                    owner_names = [name for name in prior_assertions[check.name] if name not in literal_names]
                    compare_protected_failures(proof, check, owner_names, baseline.get(check.name, {}), result)
                if path and measures_inventory(check):
                    original = baseline[check.name]
                    previously_failing = [case for case in literal_cases(repo, state["base"], path)
                                          if original.get("literal_outcomes", {}).get(case["id"]) == "FAIL"]
                    if previously_failing:
                        record_case_comparison(proof, check, previously_failing, original, result, scope=bindings.get(path))
                if path in additions:
                    overlay = repo.overlay_tests(state["base"], tree, [path], record.directory)
                    before = self._run_check(repo, record, overlay, check)
                    record_case_comparison(proof, check, additions[path], before, result, scope=bindings.get(path))
            # Only where nothing else already holds this candidate to a comparison: other defect wording, a declared UI
            # check or a requested control keep their own rules.
            characterizes_now = (characterizing and not needs_comparison and not (ui_declared or ui_required)
                                 and characterizes(proof, cases, paths, base_files))
            if characterizing and not characterizes_now and change_intent(request) == "fix":
                # Not the characterization the request asked for (a test that did not pass on both versions, or a
                # change to a file the original has): its wording is read as it always was, so a fix keeps its bar.
                intent, needs_comparison = "fix", True
            classify(proof, intent, [
                {"check": check.name, "baseline": run_counts(baseline[check.name]), "candidate": run_counts(result)}
                for check, result in zip(selected, results) if check.kind == "behavioral" and check.name in baseline],
                paths=paths, existing_behavior=needs_comparison)
            if characterizes_now:
                characterized(proof)
            if evolved and evolved.rows:
                problem = self._evolve(repo, record, tree, evolved, selected, baseline, results, proof)
                if problem:
                    attempt["test_evolution_problem"] = problem
                    state.update(verify_checkpoint=False, feedback={"test_evolution": dict(
                        problem=problem, instruction=evolution.EDIT_INSTRUCTIONS)})
                    state.setdefault("failed_trees", {})[tree] = "The changed project tests were not verified: " + problem[:1000]
                    record.note("verification_failed", names=state["evolved_tests"], problem=problem)
                    continue
            if bindings:
                registered_proof(repo, state, tree, paths, selected, bindings, proof,
                                 request + " " + recommendation, self.cfg, self.hidden_paths)
            elif examples:
                requested_checks.apply_observations(proof, examples, state, tree, observation_gap)
            else:
                assertion_evidence(proof, needs_comparison,
                                   ui_observations.DISPLAY_ACTION if display else SETUP_ACTION)
            if ui_declared:
                # What the same check displayed on both versions decides, not which test changed colour. Where
                # requested or registered examples already decided, a declared observation is still assessed: it can
                # take the proof away and a skipped one still leaves its checklist, but it never replaces theirs.
                ui_observations.apply(proof, ui_observations.assess(repo, state["base"], tree, ui_declared, proof),
                                      binding=dict(base=state["base"], tree=tree), decides=not (bindings or examples),
                                      preserving=proof.get("category") == "refactor", fix=intent == "fix", keep=keep)
                unread = ui_observations.unreadable(proof["ui_behavior"]["observations"])
                if (unread and (needs_comparison or changes_existing) and proof["status"] == "not_demonstrated"
                        and not state.get("requested_display_report") and self._may_correct(state)):
                    # The page was never read, so nothing is known against the change. Whatever is corrected is another
                    # candidate: this approval and these results do not carry over to it.
                    state.update(verify_checkpoint=False, requested_display_report=True,
                                 feedback=ui_observations.correction(unread))
                    attempt["proof"] = proof
                    record.note("verification_incomplete", reason="display_report_unreadable", problem=unread[:600])
                    continue
                if astray and proof["status"] == ui_observations.DEMONSTRATED:
                    proof["ui_behavior"]["blocker"] = dict(issue="other_subject", correct=ui_requests.OBSERVE_REQUESTED)
                    proof.update(status="not_demonstrated", reason_code="ui_request_not_observed",
                                 request_coverage="unverified", reason=astray + " To correct: " + ui_requests.OBSERVE_REQUESTED)
            untied = False
            if ui_required:
                # The requested control, place and action decide, observed by the project's probe on both versions.
                ui_requests.apply(proof, requirement, self._request_verdict(repo, state, tree, requirement, selected,
                                                                            results, baseline, proof),
                                  dict(base=state["base"], tree=tree), decides=not (bindings or examples))
            elif (code_named and not (bindings or examples) and proof["fail_to_pass"]
                  and proof["status"] != "not_demonstrated"
                  and not self._tied(repo, tree, proof["fail_to_pass"], code_named, proof)):
                # The code the request names decides, and a test that fails before and passes after shows a change to
                # it only when its failing assertion depends on what that code returns or changes: one about something
                # else, one that only refers to it, or one that calls it and ignores the result does not count.
                proof.update(status="not_demonstrated", reason_code="unverified_request_scope",
                             request_coverage="unverified", reason=ui_requests.untied(requirement, proof["fail_to_pass"]))
                untied = True
            if expectation:
                protected_expectations.attach(proof, decision, self._original_suite(repo, record, selected, baseline),
                                              expectation["check"], expectation["identity"])
            attempt["proof"] = proof
            demonstrated = proof["status"] in ("demonstrated", "example_demonstrated", "assertion_demonstrated",
                                                "requested_examples_demonstrated", ui_observations.DEMONSTRATED,
                                                evolution.STATUS)
            # Automation could not make the declared UI observation. The mandatory checks and the independent review
            # still decide whether there is a candidate at all; it then carries a manual checklist, never a proof.
            manual = proof["status"] == ui_observations.MANUAL and not proof.get("incomplete")
            unverified_fix = needs_comparison and not manual and (not demonstrated or proof.get("incomplete"))
            # A declared UI check that contradicts its own declaration (a behavior declared to stay the same that
            # changed, a control declared new that the original has) stops the candidate whatever the request says.
            contradicted = any(row["outcome"] in ui_observations.CONTRADICTED
                               for row in ((proof.get("ui_behavior") or {}).get("observations") or {}).values()) or (
                ((proof.get("ui_behavior") or {}).get("request") or {}).get("status") == ui_requests.CONTRADICTED)
            unverified_fix = unverified_fix or contradicted or untied
            # A declared UI check that could not observe both versions already holds the candidate: it is listed
            # for a manual Preview check and Accept refuses it (see ui_observations.pending_items).
            held = any(row["outcome"] in ui_observations.HELD + ("unobserved",)
                       for row in ((proof.get("ui_behavior") or {}).get("observations") or {}).values())
            if changes_existing and not manual and not held and not unverified_fix and not self._compared(proof):
                proof.update(status="not_demonstrated", reason_code="existing_behavior_unproven",
                             request_coverage="unverified", reason=self._replaced_code(repo, state["base"], tree, paths)
                             + " No check shows a result on both versions: " + proof["reason"])
                unverified_fix = True
            if unverified_fix and demonstrated and proof.get("incomplete"):
                proof.update(status="not_demonstrated", reason_code="incomplete_evidence",
                             reason="Required comparisons are incomplete: " + "; ".join(proof["incomplete"][:3]))
            # The project's own new tests decide only where nothing else does: a request that is only stated calls, a
            # registered example and an observed control keep their own evidence, and named code needs a test of that code. The review below has the last word.
            counted = own_tests(proof, set(paths) - set(base_files), self._reader(repo, tree)[0]) if (
                needs_comparison and proof.get("reason_code") == "unverified_request_scope" and not (
                    bindings or examples or ui_declared or ui_required or expectation or contradicted or untied)) else []
            if counted and code_named:
                counted = [name for name in counted if self._tied(repo, tree, [name], code_named, proof)]
                if not counted:
                    proof["reason"] = ui_requests.untied(requirement, proof["fail_to_pass"])
            if (unverified_fix and not counted and not needs_approval and all(automatic_tree(repo, state["base"], tree, c) for c in selected)
                    and self._request_case(record, plan, selected, base_files)):
                continue
            if not unverified_fix or counted or bindings or examples or ui_declared or ui_required or expectation or evolved:
                form = ""  # Another rule decides, and says itself what is missing.
            if all(test_module(path) or path.startswith("tests/") for path in paths):
                form = ""  # No program change is there to show, so no other test shows one.
            if form:
                form = {"test_form": {"problem": form, "instruction": TEST_FORM}}
                if not state.get("requested_test_form") and self._may_correct(state):
                    # A right change whose test does not show it. What is corrected is another candidate: this approval
                    # and these results do not carry over to it.
                    attempt["proof"] = proof
                    state.update(verify_checkpoint=False, requested_test_form=True, feedback=form)
                    record.note("verification_incomplete", reason="test_form", problem=form["test_form"]["problem"][:600])
                    continue
            page, page_wrong = (None, "")
            if (ui_required and own_page or page_only) and not (bindings or examples or expectation or evolved and evolved.rows
                                                               or contradicted or untied or astray or proof.get("incomplete")) and (
                    unverified_fix or manual):
                page, page_wrong = self._page_evidence(proof, requirement if own_page else None, page_only, page_problem)
                if page_wrong and not state.get("requested_page_correction") and self._may_correct(state):
                    # What is corrected is another candidate: this approval and these results do not carry over to it.
                    attempt["proof"] = proof
                    state.update(verify_checkpoint=False, requested_page_correction=True, feedback=ui_observations.correction(page_wrong))
                    record.note("verification_incomplete", reason="page_check", problem=page_wrong[:600])
                    continue
            subjects = list(cases)
            for path in paths:
                if test_module(path) and not any(key.startswith(path + "::") for key in cases):
                    subjects.append(path)
            findings = shared.get("prior_analysis", {}).get("findings", {}).get("findings", [])
            obligations = [dict(test=subject, finding=f"A{n}") for subject in subjects
                           for n in range(1, len(findings) + 1)]
            explorer = self._explorer(repo, record, request, tree=tree)
            blocked = state.get("blocked_trees", [])
            correction = {"correction_diff": repo.diff(blocked[-1], tree, limit=12000, truncate=True)} if blocked else {}
            chosen = (trigger.get("prior_analysis") or {}).get("selected_item") if self.selected_targets is not None else None
            subject = contract.review_subject(chosen, attempt.get("target_changes")) if chosen else None
            stacked_on = (trigger.get("prior_change") or {}).get("configured_base")
            added_files = [path for path in state.get("plan_additions", ()) if path in paths]
            selection_context = {"selected_option": subject} if subject else {}
            if subject and stacked_on:
                subject["whole_diff"] = repo.diff(stacked_on, tree)
                selection_context["review_ranges"] = {"latest_request": "diff", "combined_change": "selected_option.whole_diff"}
            confirmed = state.get("confirmed_behaviors") or [] if self.asking else []
            changed = set(proof["fail_to_pass"])
            review = self._ask("review", {
                **shared, **correction, "test_comparisons": obligations,
                # The record keeps what each version displayed in full. The reviewer is given a short view of it.
                "proof_of_fix": ui_observations.for_model(proof_summary(proof)),
                "check_contracts": check_catalog, "diff": diff,
                "checks": self._check_context(results), "repository": explorer.overview(),
                **selection_context,
                **({"added_files": {"paths": added_files, "note": (
                    "The original plan did not name these files; the implementation added them. Block if one of them "
                    "is not needed for the request.")}} if added_files else {}),
                **({"approved_expectation_change": dict(
                    decision["edit"], note="The operator approved this one edit to a protected test for this exact "
                    "candidate. Review the implementation and that nothing else in protected tests changed.")}
                   if expectation else {}),
                **({"test_evolution": dict(kind=evolved.kind, tests=proof["test_evolution"]["tests"],
                                           runs=proof["test_evolution"]["runs"], instructions=evolution.REVIEW_INSTRUCTIONS)}
                   if proof.get("test_evolution") else {}),
                **({"confirmed_behaviors": dict(behaviors=confirmed, tests=subjects, instructions=behaviors.REVIEW)} if confirmed else {}),
                **({"request_tests": dict(tests=counted, instructions=REVIEW_OWN_TESTS)} if counted else {}),
                **({"new_tests": dict(tests=guards, instructions=regression_tests.REVIEW)} if guard_due and guards else {}),
                **({"page_change": dict(opened=page["opened"], checks=sorted(ui_declared), instructions=page_changes.REVIEW)} if page else {}),
                **({"planned_command": dict(self._command_output(record, attempt["command_run"]), instructions=plan_runs.OUTPUT)} if command else {}),
            }, explorer, record, lambda v: self._review(
                v, shared["blocking_findings"], tree, blocked, obligations,
                state.get("intentional_tests", {}).get(tree, []), subject,
                (proof.get("test_evolution") or {}).get("tests", ()), counted,
                (confirmed, subjects, changed) if confirmed else None, page=bool(page), guards=bool(guard_due and guards)),
                suffix=REVISION_REVIEW if subject and stacked_on else "",
                review_tree=tree, correction_base=blocked[-1] if blocked else None)
            attempt["review"] = review
            if review.get("test_conflicts") and len(review["findings"]) == len(review["test_conflicts"]):
                state["pending_test_conflicts"] = review["test_conflicts"]
                state["feedback"] = {"review": review}
                record.note("test_conflict", tree=tree, findings=review["findings"])
                details = "; ".join(f["issue"] for f in review["findings"])
                return self._question(record, "These assertions preserve a reported defect: " + details[:2500]
                                      + ". " + KEEP_CHARACTERIZATION + " to document them intentionally, or describe the correction.")
            if review["verdict"] == "block":
                self._remember_findings(state, attempt)
                state["verify_checkpoint"] = False
                state["feedback"] = {"review": review, **({"command_output": dict(
                    self._command_output(record, attempt["command_run"]), instructions=plan_runs.SEEN)} if command else {})}
                record.note("reviewed", **review)
                record.note("correction_required")
                continue
            if (counted and not (page and page["tests"]) and confirm(proof, counted, review, state["base"], tree)
                    or page and page_changes.confirm(proof, page, review, state["base"], tree)):
                unverified_fix = False
            elif ui_required and own_page and not (contradicted or untied or (proof.get("ui_behavior") or {}).get("blocker")) and (
                    (proof.get("ui_behavior") or {}).get("request") or {}).get("status") == ui_requests.UNVERIFIED:
                proof["reason"] = self._page_unproven(
                    page_problem if not page else "the separate review did not confirm that this change shows your request")
            if unverified_fix:
                if form:
                    # Continue takes up this candidate and asks for the test, instead of the whole request again.
                    proof["reason"] += " Continue keeps the change and asks for a corrected test."
                    state.update(verify_checkpoint=False, feedback=form,
                                 evidence_blocker={"code": "test_form", "missing": proof["reason"]})
                elif not bindings:
                    if (not examples and not proof["fail_to_pass"] and not proof.get("incomplete") and not changes_existing
                            and not ui_required):  # A requested control's own correction is already in the reason.
                        proof["reason"] += " " + (ui_observations.DISPLAY_ACTION if display else SETUP_ACTION)
                    state["evidence_blocker"] = {"code": "independent_observation_missing", "missing": proof["reason"]}
                state.update(proof_of_fix=proof_summary(proof), verification="unverified_fix")
                raise Stop(("Fix unverified. " if needs_comparison else "Change unverified. ") + proof["reason"],
                           category="verification")
            record.note("reviewed", **review)
            if proof.get("test_evolution"):
                evolution.seal(proof["test_evolution"], review)
            if repo.candidate(checkout, state["branch"], state["base"], plan["paths"]) != (tree, paths):
                raise Stop("The task tree changed after verification")
            untidy = repo.whitespace(checkout)
            if untidy:
                raise self._untidy(state, untidy, unrun=False)
            repo.git("diff", "--cached", "--check", cwd=checkout)
            evidence = "behavioral" if any(check.kind == "behavioral" for check in selected) else (
                "static_only" if selected else "no_checks"
            )
            message = self._commit_message(state)
            state["proof_of_fix"] = proof_summary(proof)
            state["regression_tests"] = regression_tests.account(guards, review, proof, guard_due, state.get("guard_declined", ""))
            state["regression_coverage"] = check_setup.coverage(selected, results, repo.entries(tree),
                                                                first_suite=state.get("first_suite", ()))
            state.pop("manual_preview", None)
            state["candidate_tree"] = tree
            _, owed = self._acceptance_requirements(state)
            if owed:
                state["manual_preview"] = owed
                record.note("manual_preview_needed", tree=tree, checklist=owed["checklist"])
            state.update(files_modified=paths, verification=evidence,
                         commit_message=message)
            unrun = [] if self.tests_only else check_setup.unrun(
                state["regression_coverage"], selected, results, repo.entries(tree), checkout)
            if unrun:
                many = len(unrun) > 1
                known = [c.name for c in check_setup.completing(selected, [
                    c for c in self.checks.values() if c not in selected and c.visibility == "visible"], repo.entries(tree), checkout, True)]
                hidden = [path for path in unrun if matches(path, self.hidden_paths)]  # Never named to anybody here.
                unrun = [path for path in unrun if path not in hidden]
                if hidden:
                    record.note("unrun_hidden_tests", count=len(hidden))
                raise self._blocked(
                    state, "verification", "unrun_tests", unrun=False, files=unrun,
                    reason="Every test RockFlow ran passed and the separate review agrees, but no check that ran here ran the tests in "
                           + ", ".join(unrun[:40]) + (" and " if unrun and hidden else "")
                           + (f"{len(hidden)} test files that a hidden check protects" if hidden else "") + (f" and {len(unrun) - 40} more files" if len(unrun) > 40 else "")
                           + f". If this change breaks something only {'they' if many else 'that file'} would find, nobody has seen it",
                    action=(f"The optional check {', '.join(known)} may run them, and its applies_when names another occasion: ask for it "
                            "in the request, or let it apply to every change. " if known else "")
                           + "It can be accepted once a check of this project runs these tests. On the page, one button adds "
                           "such a check and checks this same change again. In a terminal, add the check to the project's configuration "
                           "file and send talk revalidate. If the change itself added the file, ask for its tests in the form the "
                           "project's check runs.")
            state["pending_commit"] = repo.commit(tree, state["base"], message, checkout)
            record.finish("finalizing")
            return self._finalize(record, repo)
        verified_attempt = next((a for a in reversed(state["attempts"]) if a.get("checks")), {})
        if verified_attempt.get("missing_required_tests"):
            raise Stop("Required tests did not produce passing evidence: " +
                       ", ".join(verified_attempt["missing_required_tests"][:12]), category="verification")
        if verified_attempt.get("test_evolution_problem"):
            raise Stop("The changed project tests were not verified. " + verified_attempt["test_evolution_problem"],
                       category="verification")
        for row in verified_attempt.get("checks", []):
            if row.get("error"):
                detail = row["error"] if self.checks[row["name"]].visibility != "hidden" else "Evidence unavailable."
                raise Stop(f"{row['name']} verification incomplete. {detail}", category="verification")
        failing = self._kept_failing(state)
        if self._never_loaded(state):
            raise self._never_loaded(state)
        state["next_step"] = self._next_step(state)
        raise Stop("RockFlow used all its tries on this change and it is still not right. " + (
            "What kept failing: " + "; ".join(failing).rstrip(".") + ". " if failing else "")
            + "The target is unchanged and the work so far is kept. " + state["next_step"], category="budget")

    def _reads_binding(self, state, plan, tree):
        """What the files read for an implementation belong to: this plan, on this exact staged tree and read scope."""
        return _digest([state["base"], tree, plan, state["request"], state["answers"], self.cfg.read,
                        self.cfg.local_read, self.hidden_paths])

    def _remember_reads(self, state, plan, tree, inspections):
        """Keep which windows an implementation request had read when it met its deadline. Never their text."""
        binding, earlier = self._reads_binding(state, plan, tree), state.get("deadline_recovery") or {}
        same = earlier.get("binding") == binding
        merged = {key: [] for key in ("reads", "searches")}
        for source in ((earlier if same else {}), inspections):
            for key, rows in merged.items():
                rows.extend(row for row in source.get(key, ()) if row not in rows)
        state["deadline_recovery"] = dict(
            binding=binding, tree=tree, times=(earlier.get("times", 0) if same else 0) + 1, **merged,
            **{key: inspections[key] for key in ("deadline_seconds",) if key in inspections})

    @staticmethod
    def _keep_windows(state, explorer, paths=None):
        """Which parts of these files, or of all it still used, the model read: for the stage or answer that comes after.
        Never their text."""
        state["read_windows"] = [row for row in explorer.windows if paths is None or row["path"] in paths][-40:]

    @contextmanager
    def _reads_kept(self, state, explorer):
        """What a request that stops here had read and searched, for Continue. Never the text: it is read again then."""
        try:
            yield
        except (Stop, KeyboardInterrupt):
            if explorer.windows:
                left_out = [row for row in state.get("read_windows") or () if row not in explorer.windows]
                self._keep_windows(state, explorer)
                state["read_windows"] = (left_out + state["read_windows"])[-40:]
                state["searches_made"] = list(dict.fromkeys([*state.get("searches_made", ()), *explorer.searches]))[-40:]
            raise

    def _supply(self, record, role, explorer, paths, windows):
        """(observations, context) for a request known to rest on these files: they are read for its first call.

        windows are the parts an earlier stage or answer read, asked for again: the text comes from the source as it is
        now. A file without one is read from its start. All of it takes at most a quarter of the context budget, and the
        files that did not fit are named. The model inspects whatever else it needs, as it always could.
        """
        known = {}
        for row in windows if isinstance(windows, list) else ():
            try:  # From a record: anything that is not a plain read is ignored, and the file is read from its start.
                (row,) = explorer.validate_request({"reads": [row]})["reads"]
            except (Stop, ValueError):
                continue
            if row not in known.setdefault(row["path"], []):  # A stopped request kept the ones it was supplied with, too.
                known[row["path"]].append(row)
        # The files the request is about have the first claim to the room, then what else the earlier stage still used when
        # it finished. They are given last, where a request that outgrows its context keeps them longest.
        there = explorer.files | explorer.local_files
        about, beside = ([row for path in sorted(group & there) for row in known.get(
            path, [{"path": path, "start": 1, "lines": 240, "column": 1}])] for group in (set(paths), known.keys() - set(paths)))
        pages, room, left_out, given = [], self.cfg.budgets.context_bytes // 4, set(), []
        # At most two to a page, so none is cut shorter than when first read.
        for rows in [group[index:index + 2] for group in (about, beside) for index in range(0, len(group), 2)]:
            page = None
            for again in (True, False):
                try:
                    page = explorer.inspect({}, {"reads": rows, "queries": [], "path_filters": [], "search_paths": [], "path_offset": 0})
                    break
                except TemporaryFailure as exc:
                    record.note("temporary_failure", role=role, operation="inspection", error=str(exc), will_retry=again)
            if page is None:  # Never a reason to stop: the model can still ask for these files itself.
                left_out.update(row["path"] for row in rows)
                continue
            size = len(json.dumps(page, ensure_ascii=True))
            if size > room:
                left_out.update(row["path"] for row in rows)
                explorer.described -= set(page.get("source_map", ()))
                continue
            room -= size
            given.extend(rows)
            pages.insert(0 if rows[0] in beside else len(pages), page)
        if not pages:
            return (), {}
        explorer.supplied = pages
        explorer.supplied_reads = given
        record.note("reads_supplied", role=role, pages=len(pages), files=len({row["path"] for row in given}),
                    left_out=len(left_out))
        return pages, {
            "supplied_reads": "The first observations were read just now from the current source, before this request, "
                              "because it is known to rest on those files. Do not ask for them again. Inspect what else "
                              "you need, including the rest of an excerpt that is not the whole file.",
            **({"supplied_reads_left_out": sorted(left_out)[:20]} if left_out else {})}

    def _recover_reads(self, record, explorer, plan, tree):
        """(observations, context) for an implementation that met its deadline before, else ((), None).

        The recorded windows are read again from the staged candidate as it is now, so no saved text is ever used.
        They are used only for the same plan, tree and scope; on any other they are dropped, and that is recorded.
        Every window of a planned file is read. The other files come newest first within a quarter of the context
        budget. What is left out, and every search, is named to the model.
        """
        state = record.state
        saved = state.get("deadline_recovery")
        if not saved:
            return (), None
        if "reads" in saved and saved.get("binding") != self._reads_binding(state, plan, tree):
            del state["deadline_recovery"]
            record.note("deadline_reads_dropped", reason="candidate_or_scope_changed", tree=tree, previous=saved.get("tree"))
            return (), None
        reads = saved.get("reads", [])

        def pages(windows):  # At most two windows to a page, so none is cut shorter than when it was first read.
            for index in range(0, len(windows), 2):
                rows = windows[index:index + 2]
                yield rows, explorer.inspect({}, {"reads": rows, "queries": [], "path_filters": [], "search_paths": [],
                                                  "path_offset": 0})

        planned = [page for _, page in pages([row for row in reads if row["path"] in plan["paths"]])]
        others, room, kept = [], self.cfg.budgets.context_bytes // 4, []
        for rows, page in pages([row for row in reversed(reads) if row["path"] not in plan["paths"]]):
            room -= len(json.dumps(page, ensure_ascii=True))
            if room < 0:
                break
            others.insert(0, page)
            kept.extend(rows)
        left_out = sorted({row["path"] for row in reads if row not in kept and row["path"] not in plan["paths"]})
        if reads:
            record.note("deadline_reads_recovered", tree=tree, pages=len(planned) + len(others), left_out=left_out)
        context = {
            "stopped_by": "local_deadline", "times": saved.get("times", 1),
            **({"deadline_seconds": saved["deadline_seconds"]} if "deadline_seconds" in saved else {}),
            "instructions": "An earlier implementation request for this plan was stopped at RockFlow's deadline before its "
                            "reply arrived, so none of that reply was used. Any observations supplied at the start were "
                            "read again from the staged candidate. Return a small, complete batch of edits now, with "
                            '"more_edits":true while planned edits remain. candidate_diff shows what is already staged: '
                            "do not repeat it. Inspect again only what you still need.",
            "not_repeated": {"reads": left_out, "searches": saved.get("searches", [])[:40]}}
        return [*others, *planned], context  # Under context pressure the oldest goes first: a planned file last.

    def _pinned_expectation(self, repo, base, examples):
        """The one protected assertion that pins another return for a requested call, when exactly one does.

        Only in a test module that a mandatory, visible, baseline unittest discovery runs, that the project lets
        RockFlow read and write, and that no check hides. More than one such assertion is outside this version:
        none is admitted then, and a plan that names a protected test is refused as it always was.
        """
        supported = [c for c in self.checks.values() if measures_inventory(c) and c.baseline and c.visibility == "visible"
                     and c.argv[1:4] == ("-m", "unittest", "discover")]

        def eligible(path):
            return (scoped(path, self.cfg.read) and scoped(path, self.cfg.write) and path not in self.cfg.local_read
                    and path not in self.project_tests  # Changed without a decision of its own (rockflow.evolution).
                    and not matches(path, self.hidden_paths) and any(discovered_module(c, path) for c in supported))

        # Read through a repository without the run record: hundreds of blob reads are not events of this run.
        rows = protected_expectations.pinned(self.repository(self.cfg.repo), base, examples, eligible)
        if len(rows) != 1:
            return None
        check = next(c for c in supported if discovered_module(c, rows[0]["path"]))
        return dict(rows[0], check=check.name, identity=f"{discovered_module(check, rows[0]['path'])}.{rows[0]['test']}")

    def _only_removal(self, repo, record, evolved, selected, baseline, reply, attempt):
        """Before the owner is asked: whether the yes could lead anywhere. True when the implementer is asked once more."""
        state = record.state
        for check in selected:
            # The tests that go were not planned, and can lie outside the area the original was measured for.
            covered = check.focused and self._coverage(repo, record, check, state["base"], state["plan"]["paths"])
            if covered and covered.get("modules") != (baseline.get(check.name) or {}).get("coverage_modules"):
                state["verification_coverage"][check.name] = covered
                self._measured(state, check.name, self._run_original(repo, record, check, covered), covered)
                self._require_original(record, repo, [check])
        for check in selected:
            for name, status in evolution.unproven(evolved, check, baseline.get(check.name) or {}):
                raise self._blocked(state, "protected_edit", "removed_behavior_still_tested", reason=(
                    f"{name} describes the removed behavior, and on the original code it is {status}, so removing it "
                    "cannot be shown to be right"), action=(
                    "You were not asked to approve anything. Make that test pass, or take it out, in the project first."))
        if evolved.only_removes:
            return False
        problem = ("Besides removing " + ", ".join(sorted({n for row in evolved.rows for n in row.get("removed_names", ())}))
                   + ", this candidate changes other code of the program. The removed tests say nothing about that change")
        if self._may_correct(state) and not state.get("requested_pure_removal"):
            state.update(verify_checkpoint=False, requested_pure_removal=True, feedback={"removed_behavior": problem + ". Take "
                         "back every change the removal does not need. A statement that only used what is removed goes too. "
                         "Never leave a caller broken to keep the change small: when one needs something in its place, "
                         "keep that change."})
            if attempt["edited"]:
                state.setdefault("staged_summaries", []).append(reply["summary"])
            record.note("verification_incomplete", reason="more_than_a_removal", problem=problem)
            return True
        raise self._blocked(state, "protected_edit", "more_than_a_removal", reason=problem, action=(
            "You were not asked to approve anything. If other code still uses what is removed, first ask for that code to do "
            "without it, and for the removal once that is accepted. If this candidate only changed more than you asked "
            "for, Continue asks the implementer for one that only removes."),
            feedback={"removed_behavior": problem + ". Make a candidate that only removes."})

    def _evolve(self, repo, record, tree, evolved, selected, baseline, results, proof):
        """Run the original and the revised tests on both versions, record what each run showed, and say what does not
        hold. Whole suites only: every collected identity is accounted for in every run (rockflow.evolution)."""
        state = record.state
        base = state["base"]
        try:
            composed = evolved.compose(record.directory)
        except evolution.Refused as exc:
            return str(exc)
        self.derived_trees[(base, tree)] = {row[2] for row in composed}
        tests, runs = evolved.tests(), []
        unseen = [path for path in evolved.paths + evolved.fresh if not any(
            measures_inventory(check) and discovered_module(check, path) for check in selected)]
        if unseen:
            return "No selected check runs " + ", ".join(unseen)
        shown = {"tests": tests}
        for check, candidate in zip(selected, results):
            if not (measures_inventory(check) and any(
                    discovered_module(check, path) for path in evolved.paths + evolved.fresh)):
                continue
            original = baseline[check.name]
            problem = evolution.original_problem(evolved, check, original, candidate)
            if problem:
                return problem + ", so a change to it cannot be verified"
            done = {base: original, tree: candidate}

            def keep(name, code, row):
                runs.append(dict(check=check.name, tests=name, code=code, tree=row["tree"], exit=row["code"],
                                 tests_run=row["tests_run"]))

            keep("original", "original", original)
            keep("revised", "candidate", candidate)
            for name, code, composed_tree, sites in composed:
                if composed_tree not in done:
                    done[composed_tree] = self._run_check(repo, record, composed_tree, check)
                row = done[composed_tree]
                if self._did_not_complete(row):
                    # No result is not a failing result, and nothing for the implementer to correct.
                    raise Stop(f"{check.name}: the {name} tests did not complete on the {code} code, so the changed "
                               "project tests could not be verified yet. " + (row.get("error") or "")[:300]
                               + " The candidate is kept as staged.", category="verification")
                keep(name, code, row)
                problem = evolution.judge(evolved, check, name, code, sites, row, original, candidate)
                if problem:
                    return problem
                evolution.observed(evolved, check, name, code, sites, row, shown)
        proof["test_evolution"] = evolution.evidence(evolved, dict(
            project=self.identity, run=state["id"], base=base, tree=tree, checks=self.context["checks"],
            check_names=sorted(state.get("approved_check_names") or []),
            request=evolution.digest(self._evolution_wording(state))), runs, tests)
        return ""

    def _original_suite(self, repo, record, selected, baseline):
        """Each selected check's result on the original revision. One the baseline never measured is run there once."""
        state = record.state
        kept = state.setdefault("original_checks", {})
        rows = {}
        for check in selected:
            row = baseline.get(check.name) or {}
            if row.get("tree") != state["base"]:
                row = kept.get(check.name) or {}
                if row.get("tree") != state["base"]:
                    row = kept[check.name] = self._run_check(repo, record, state["base"], check)
            rows[check.name] = row
        return rows

    def _staged_expectation(self, repo, record, tree, pinned, selected, baseline):
        """The pinned assertion when the candidate stages exactly its supported edit. Otherwise the run stops here.

        The candidate stays staged in its checkout, unrun: an edit outside the supported one is never offered for
        approval, and neither is one whose proof could not start from a passing original suite. Neither is sent
        back to the implementer automatically. Whether to correct, abandon or restate is the operator's decision.
        """
        state = record.state
        edit_needed = protected_expectations.edit_view(pinned)
        problem = protected_expectations.staged(repo, state["base"], tree, pinned)
        if problem:
            state.pop("approved_expectation", None)  # It named another candidate. Nothing is approved for this one.
            raise self._blocked(
                state, "protected_edit", "unsupported_edit", edit=edit_needed,
                reason="This candidate changes a protected test in a way that cannot be offered for approval: " + problem,
                action="Only the expected value of that one assertion may change. Continue asks the implementer to "
                       "restage exactly that edit; or abandon this candidate, or restate the request.",
                feedback={"protected_expectation": dict(edit=edit_needed, problem=problem, instruction=(
                    "Restore that protected test to its original content, then replace only that expected string "
                    "literal with the requested value."))})
        originals = self._original_suite(repo, record, selected, baseline)
        for name in sorted(originals):
            if self._did_not_complete(originals[name]):
                # No result is not a failing result, and it is nothing for the operator to decide: Continue runs it again.
                raise Stop(f"{name}: the original suite did not complete on the original revision, so this protected "
                           "expectation change could not be verified yet. " + (originals[name].get("error") or "")[:300]
                           + " The candidate is kept as staged and nothing was run on it. Continue runs the original "
                           "suite again.", category="verification")
        problem = protected_expectations.original_problem(
            originals, pinned["check"], pinned["identity"], state["base"], [check.name for check in selected])
        if problem:
            raise self._blocked(
                state, "protected_edit", "proof_unavailable", edit=edit_needed,
                reason="This protected expectation change cannot be verified: " + problem,
                action="Another attempt on this base cannot help. Make the original suite pass on the project's "
                       "base first, then start the request again; or abandon this candidate.")
        return pinned

    @staticmethod
    def _did_not_complete(row):
        """A check run that produced no result: it timed out, or its runner never started."""
        return row.get("code") is None or row.get("runner_invoked") is False

    def _expectation_not_staged(self, state, pinned):
        edit_needed = protected_expectations.edit_view(pinned)
        return self._blocked(
            state, "protected_edit", "edit_not_staged", edit=edit_needed,
            reason=protected_expectations.conflict(edit_needed) + ". This candidate leaves that expectation in place, "
            "so the mandatory suite cannot pass with the requested value",
            action="Continue asks the implementer once more for a candidate that changes only that expected value, "
                   "which RockFlow then shows you for approval. Or abandon this candidate, or restate the request "
                   "without the conflicting value.",
            feedback={"protected_expectation": dict(edit=edit_needed, instruction=(
                "Stage exactly one more edit: replace only that expected string literal with the requested value."))})

    def _reproduce(self, record, repo, tree, paths, diff, selected, baseline, reply, attempt):
        """The one run of a reproduction: the original plus new test modules, after approval of that exact tree.

        Before approval it asks for it and nothing runs. After, it runs the selected checks once, records what they
        observed (verification.reproduction) and stops for good: nothing is corrected, reviewed, committed or offered
        for Accept, and the record claims no confirmed defect. The candidate stays as staged, with its exact patch.
        """
        state = record.state
        base = state["base"]
        outside = sorted(p for p in paths if p in self.reproduction_base or not test_module(p))
        if outside or tree != repo.overlay_tests(base, tree, paths, record.directory):
            raise self._blocked(state, "policy", "reproduction_scope", continuable=False, reason=(
                "Reproduction run: the candidate is not the original plus new test modules" + (
                    ": it changes " + ", ".join(outside[:8]) if outside else "")),
                action="Nothing was run, corrected or committed. Send the reproduction request again; it may add "
                       "only new test modules.")
        if not all(self._check_permitted(repo, record, tree, c) for c in selected):
            if diff != repo.diff(base, tree, complete=True):
                raise Stop("The displayed diff differs from the candidate. Review this change manually.")
            if attempt["edited"]:
                state.setdefault("staged_summaries", []).append(reply["summary"])
            state.update(test_review_summary=reply["summary"], test_review_tree=tree,
                         test_review_digest=sha256(diff.encode("utf-8")).hexdigest())
            for field in ("evidence_plan", "test_review_supersedes", "protected_expectation_review",
                          "approved_expectation"):
                state.pop(field, None)
            state["attempts"].pop()  # Waiting for the operator does not consume a correction.
            return record.finish("needs_input", question=(
                "Reproduction run: nothing has run. This candidate only adds new test modules to the original code: "
                + ", ".join(paths) + ". With approval, RockFlow runs the configured checks on this exact candidate "
                "once, compares them with the original, records whether a new test fails its own assertion, and "
                "stops. Nothing is corrected, no review runs, and nothing is offered for Accept. Review the complete "
                "diff. To approve this exact candidate for the configured checks, reply: "
                f"Run reviewed tests {state['id']} {tree}"))
        if state.get("staged_summaries"):
            attempt["staged_summaries"] = state.pop("staged_summaries")
        results = []
        attempt["checks"] = results
        for check in selected:
            result = self._run_check(repo, record, tree, check)
            if check.always and result["verification_evidence"] == "pytest":
                result["error"] = "Mandatory pytest coverage comparison is unsupported."
            results.append(result)
            record.note("verification_progress", done=len(results), total=len(selected))
        if repo.candidate(Path(state["checkout"]), state["branch"], base, state["plan"]["paths"]) != (tree, paths):
            raise Stop("The task tree changed while checks ran")
        original = {name: row for name, row in baseline.items() if row.get("tree") == base}
        found = reproduction(selected, results, original, paths)
        blobs = {}
        for entry in repo.git("ls-tree", "-z", tree, "--", *paths).decode("utf-8", "surrogateescape").split("\0"):
            if entry:
                meta, name = entry.split("\t", 1)
                blobs[name] = meta.split()[2]
        by_name = {result["name"]: result for result in results}
        tests = []
        for row in found["tests"]:
            expected = observed = message = None
            if row["status"] == "FAIL" and row["site"]:
                source = repo.git("cat-file", "blob", blobs[row["path"]], max_stdout=300001)
                block = next((text for name, owner, text in _BLOCK.findall(by_name[row["check"]]["output"])
                              if _test_id(name, owner) == row["identity"]), "")
                if len(source) <= 300000:
                    expected, observed, message = assertion_values(
                        source.decode("utf-8", "replace"), row["site"][1], block)
            tests.append(dict(row, blob=blobs.get(row["path"]), expected=expected, observed=observed, message=message))
        checks = []
        for check, result in zip(selected, results):
            before = original.get(check.name)
            checks.append({
                "name": check.name, "contract_digest": _digest(check.contract(state["forced_checks"])),
                "argv_digest": _digest(list(result["argv"])), "code": result["code"],
                "tests_run": result.get("tests_run"), "inventory_complete": result.get("inventory_complete"),
                "output_digest": result.get("output_digest"), "error": (result.get("error") or "")[:600],
                "original": None if before is None else {
                    "code": before.get("code"), "tests_run": before.get("tests_run"),
                    "inventory_complete": before.get("inventory_complete"), "output_digest": before.get("output_digest")},
            })
        approved = state.get("approved_test_tree")
        state["reproduction"] = {
            "version": 1, "outcome": found["outcome"], "reason": found["reason"], "base": base,
            "base_tree": repo.head(base + "^{tree}"), "approved_tree": approved, "tree": tree, "paths": list(paths),
            "tests": tests, "checks": checks,
            "observed_by": "engine", "claim": "unreviewed", "review": "not_run", "time": now(),
        }
        # Spent: the approval covered this one run. Nothing else is run on it, here or from another run.
        withdrawn = sorted(field for field in self.CANDIDATE_GRANTS if state.pop(field, None) is not None)
        state["verify_checkpoint"] = False
        record.note("reproduction_recorded", outcome=found["outcome"], tree=tree, approved_tree=approved,
                    tests=len(tests), withdrawn=withdrawn)
        raise self._blocked(
            state, "evidence", found["outcome"], unrun=False, continuable=False,
            reason="Reproduction run: " + found["reason"].rstrip(". ") + ". This is what RockFlow observed when it ran "
                   "a new, unreviewed test; it does not confirm a defect",
            action="Nothing was corrected, reviewed or committed, and this candidate is never offered for Accept. The "
                   "record keeps the exact patch and the observed results. To fix the defect, send a new request that "
                   "asks for the fix.")

    @staticmethod
    def _blocked(state, category, code, *, reason, action, feedback=None, unrun=True, **details):
        """A stop that needs the operator: why, what they can do, and what a later correction would be told.

        The candidate is kept exactly as staged. Nothing here asks the implementer again.
        """
        reason = reason.rstrip(". ")
        state["blocker"] = dict(kind=category, code=code, reason=reason, action=action, **details)
        if feedback:
            state.update(feedback=feedback, verify_checkpoint=False)
        kept = "The candidate is kept as staged" + (" and nothing was run on it. " if unrun else ". ")
        return Stop(reason + ". " + kept + action, category=category)

    def _untidy(self, state, lines, unrun=True):
        """The stop for lines Git refuses. No edit can take away a Windows line ending: the project's own Git setting decides that."""
        problem = UNTIDY + "; ".join(lines[:12])
        windows = [line for line in lines if line.endswith(GitRepo.WINDOWS)]
        return self._blocked(state, "verification", "untidy_lines", reason=problem, unrun=unrun, action=TIDY if not windows else (
            "This project's files have Windows line endings, which Git reports as an error on every changed line. RockFlow keeps them as they are. To "
            "allow them, run: git config core.whitespace cr-at-eol in the project, then Continue."),
            feedback={"edit_error": problem} if len(windows) < len(lines) else None)

    def _never_loaded(self, state):
        """The stop for a check whose tests cannot be loaded on the original either, or None."""
        last = next((a for a in reversed(state["attempts"]) if a.get("checks")), {})

        def failing(row):
            return {name for name, case in row.get("unittest_outcomes", {}).items() if case["status"] in ("FAIL", "ERROR")}

        names = []
        for row in last.get("checks", ()):
            if row.get("result") == "passed":
                continue
            original = (state.get("baseline_checks") or {}).get(row["name"]) or {}
            if (row.get("result") == original.get("result") == "import_failure" and self.checks[row["name"]].visibility != "hidden"
                    and bool(failing(row)) == bool(failing(original)) and failing(row) <= failing(original)):
                names.append(row["name"])
            elif not failing(row) or not failing(row) <= failing(original):
                return None  # One failure more, in this check or another, may be the change's own: that one is told.
        return Stop(
            "Some tests could not be loaded in " + ", ".join(names) + ", on the original as well as with this change, so this is not a "
            "new failure. Usually a module they import is missing or fails: install it for the project's Python, or correct the check. "
            "The target is unchanged and the work so far is kept; Continue checks it again", category="environment") if names else None

    def _unchanged(self, state, what, step="your decision about {}"):
        """The stop for a failure another automatic attempt would only repeat: what blocks it, and the one step that can change that."""
        found = [f"{row['path']}: {row['issue'][:600].rstrip('.')}" for row in state.get("blocking_findings", ()) if row.get("tree") == state.get("checkpoint")]
        if found:
            what = what.rstrip(". ") + (". The findings that block it: " if len(found) > 1 else ". The finding that blocks it: ") + "; ".join(found[:3])
        exact = bool(requested_checks.direct_examples(state))  # Other words could change what has to be proven: the request is sent whole.
        step = step.format("this failure" if not found else "that finding" if len(found) == 1 else "those findings")
        return self._blocked(
            state, "unchanged_failure", "repeated", unrun=False,
            reason="Stopped instead of repeating the same failure: " + what,
            action="Another automatic attempt cannot help. The one step that can change this is to say how to settle it. Send:\n\n"
                   + (f"revise: <your whole request again, every call and result included, with {step}>\n\nThe work so far is kept. " if exact else
                      f"continue: <{step}>\n\nThe work so far is kept, and the implementer and the reviewer both get your words. ")
                   + "A plain Continue asks the same again, which is worth it only with another model.")

    @staticmethod
    def _commit_message(state):
        """Describe the reviewed tree from summaries the implementer already returned.

        Each correction or edit batch summarizes only its own edits, so several distinct
        summaries are listed under the plan summary. The request stays in the run record.
        """
        def line(value, limit):
            value = " ".join(value.split())
            return value if len(value) <= limit else value[:limit - 3].rsplit(" ", 1)[0] + "..."

        summaries = []
        for attempt in state.get("attempts", []):
            summaries += attempt.get("staged_summaries", [])
            if attempt.get("edited"):  # Skips rejected edits and repeated verification.
                summaries.append(attempt["summary"])
        summaries = list(dict.fromkeys(line(item, 100) for item in summaries if item.strip()))
        plan = (state.get("plan") or {}).get("summary", "")
        if len(summaries) == 1:
            subject, body = summaries[0], []
        else:
            subject, body = plan or (summaries[-1] if summaries else ""), summaries[:10]
        if not subject.strip():  # Only without any summary: the request's first line.
            subject = next((text for text in state["request"].splitlines() if text.strip()), "")
        subject = line(subject, 72)
        if subject.endswith(".") and not subject.endswith("..."):
            subject = subject[:-1]
        message = (subject.strip() or "Apply reviewed application change") + "\n"
        if body:
            message += "\n" + "".join(f"- {item}\n" for item in body)
        return message

    def _failed_checks(self, rows):
        """Which configured checks a candidate did not pass, naming the examples or tests a visible check reported."""
        parts = []
        for row in rows:
            if row["code"] == 0 and not row["error"] and not row.get("failure_marker_present"):
                continue
            part = f"{row['name']} " + ("did not complete" if row["code"] is None else f"exited {row['code']}")
            if self.checks[row["name"]].visibility != "hidden":
                examples = sorted(name for name, status in row.get("literal_outcomes", {}).items() if status != "ok")
                tests = sorted(name for name, case in row.get("unittest_outcomes", {}).items()
                               if case["status"] in ("FAIL", "ERROR"))
                if examples:
                    part += " with " + ("example " if len(examples) == 1 else "examples ") + ", ".join(examples[:6]) + " not passing"
                elif tests:
                    part += " with " + ", ".join(tests[:6]) + " not passing"
                elif row["error"]:
                    part += f" ({row['error'][:300].rstrip('.')})"
            parts.append(part)
        return "; ".join(parts)

    @staticmethod
    def _failed_command(row):
        return f"{plan_runs.NAME} ended with exit code {row['code']}: {row['command']}"

    def _superseded(self, attempt):
        """Why an earlier checked candidate was replaced, so a second approval request explains itself."""
        failed = self._failed_checks(attempt.get("checks", []))
        if failed:
            return "its checks did not pass: " + failed
        if (attempt.get("command_run") or {}).get("code"):
            return self._failed_command(attempt["command_run"])
        if attempt.get("missing_required_tests"):
            return "its required tests did not produce passing evidence"
        if attempt.get("review", {}).get("verdict") == "block":
            return "the independent review asked for a correction: " + attempt["review"]["summary"][:300].rstrip(".")
        return "it was corrected"

    @staticmethod
    def _replaced_code(repo, base, tree, paths):
        """The sentence that says why an addition is held to evidence from both versions."""
        return ("This request is worded as an addition, but the candidate changes existing code in "
                + ", ".join(rewritten_source(repo, base, tree, paths)[:6]) + " instead of only adding new code next to "
                "it, so it changes existing behavior and needs a check that shows the result on both versions: a test "
                "that fails on the original and passes on the candidate, or a declared UI check run on both.")

    @staticmethod
    def _compared(proof):
        """Evidence observed on both versions: a demonstrated comparison, a test that failed before and passes after,
        or a declared UI check that displayed an existing control on both. A control new with this change alone
        does not cover code it changed."""
        if proof["status"] == ui_observations.DEMONSTRATED:
            request = proof["ui_behavior"].get("request") or {}
            if request.get("status") == ui_requests.VERIFIED and request.get("kind") in ("move", "replace"):
                return True  # The project's probe observed the requested control on both versions.
            return any(row["outcome"] in ("demonstrated", "kept", "moved")
                       for row in proof["ui_behavior"]["observations"].values())
        if proof.get("incomplete"):
            return False
        return proof["status"] in ("demonstrated", "example_demonstrated", "assertion_demonstrated",
                                   "requested_examples_demonstrated", "observed_pair", evolution.STATUS, CONFIRMED)

    @staticmethod
    def _evidence_blocker(state, setup):
        """Why no before-and-after case could be assembled: a stable code, and the sentence shown to the operator."""
        if state.get("requested_observing_test"):
            return dict(code="observing_test_not_supplied", files=setup["files"], missing=(
                "no test in the candidate observes this change on both versions. RockFlow asked the model once for one "
                "and it supplied none. The change is kept. Say in one sentence what should be seen or returned once it works, "
                "with an example, and RockFlow goes on from there"))
        if not setup["ready"]:
            return dict(code=setup["code"], missing=setup["missing"], files=setup["registered"])
        files = ", ".join(setup["files"])
        return dict(code="not_supplied", files=setup["files"], missing=(
            f"the project is set up for examples in {files}, and RockFlow asked the model for one, but the candidate "
            "still records none that applies" if state.get("requested_regression_evidence")
            else f"the project is set up for examples in {files}, but this run had no correction or plan revision "
            "left to ask the model for one"))

    def _ui_requirement(self, record, repo, state, trigger):
        """The requirement a request places on a page's controls (see ui_requests), resolved once per run against the
        project's UI probe of the original page. {"question": ...} when one focused question is needed first."""
        if "ui_requirement" in state:
            return state["ui_requirement"]
        request = state["request"]
        recommendation = (trigger.get("prior_analysis") or {}).get("selected_recommendation", "")
        intent = change_intent(request, repair=bool(state["forced_checks"]))
        if recommendation and intent != "fix":
            intent = change_intent(recommendation)
        parsed = None if state["forced_checks"] else ui_requests.parse(
            request if intent == change_intent(request) else recommendation)
        probe = next((check for check in self.checks.values() if check.ui_probe), None)
        requirement = None
        if parsed and probe is None:
            requirement = ui_requests.unresolved(parsed)
            named = ui_requests.code_named(parsed) if requirement else []
            if named:
                # Nothing observes the page, so what the request names is resolved against the original's program.
                requirement.update(ui_requests.code_only(parsed, self._named_code(repo, state["base"], named)) or {})
            if requirement and requirement["kind"] in ("move", "replace") and not requirement.get("code"):
                # Nothing observes the original page, so the requested control is never verified (see ui_required
                # below). Where the original's own source shows its label is added to the reason; it decides nothing.
                shown = ui_requests.on_page(parsed, self._page_text(repo, state["base"]))
                if shown:
                    requirement["shown"] = shown
        elif parsed:
            baseline = state.setdefault("baseline_checks", {})
            if baseline.get(probe.name, {}).get("tree") != state["base"]:
                baseline[probe.name] = self._run_check(repo, record, state["base"], probe)
            original = baseline[probe.name]
            report = original.get("ui_probe") or {"error": "it did not run"}
            if original["code"] != 0 or original["error"] or "error" in report:
                # Nothing about the original page is known, so the request's control is unresolved: missing evidence.
                # The candidate can be made and its exact patch kept, but it cannot be accepted.
                failed = ([f"it exited {original['code']}" if original["code"] is not None else "it did not finish"]
                          if original["code"] != 0 else [])
                failed += [" ".join(str(original["error"]).split())[:300]] if original["error"] else []
                failed += [report["error"]] if "error" in report else []
                requirement = ui_requests.unresolved(parsed, probe.name, "; ".join(failed))
                if (requirement and requirement["kind"] in ("move", "replace") and report.get("unavailable")
                        and not state.get("plan") and not state["attempts"]):
                    del baseline[probe.name]  # The host can be corrected; ask it again then.
                    raise self._early(state, "verification", "ui_probe_unavailable", reason=(
                        f"The project's UI check {probe.name} could not observe the original page: {report['error']}. "
                        "So nothing could show the requested control"), action="Provide what it needs on this host, "
                        "then continue.")
            else:
                requirement = ui_requests.resolve(parsed, report, [str(a.get("answer", "")) for a in state["answers"]])
                if requirement and "question" in requirement:
                    if any(answer.get("question") == requirement["question"] for answer in state["answers"]):
                        raise Stop("The answer did not single out one control or place. " + requirement["question"]
                                   + " Start a new request that names it by its id or region.", category="verification")
                    return requirement
                if requirement:
                    requirement["probe"] = probe.name
                    if requirement["kind"] == "arrange" and ui_requests.unchecked(requirement) \
                            and not state.get("plan") and not state["attempts"]:
                        raise self._early(state, "verification", "ui_request_unread", continuable=False, reason=(
                            "A part of this request could not be checked: " + ui_requests.unchecked(requirement).rstrip(".")),
                            action=ui_requests.CORRECT["unread"])
        state["ui_requirement"] = requirement
        if requirement:
            record.note("ui_requirement", requirement=requirement)
        return requirement

    def _page_logic(self, state):
        """Why the recorded candidate is more than a page change, read again from Git, or ""."""
        repo, base, tree = self.repository(self.cfg.repo), state["base"], state["candidate_tree"]
        names = repo.git("diff", "--name-only", "--no-renames", "-z", base, tree).decode("utf-8", "replace")
        return page_changes.sort(repo, base, tree, [name for name in names.split("\0") if name])["logic"]

    def _page_only(self, repo, state, tree, paths, requirement, wording):
        """(whether this candidate changes only what the page shows, of what the request names; why not)."""
        found = page_changes.sort(repo, state["base"], tree, paths)
        if found["logic"]:
            return False, ("the change is more than what the page shows, or RockFlow could not tell (" + found["logic"] + "). "
                           "You can ask for the page part on its own, and for the rest as another request")
        styled = not found["touched"]
        named = ui_requests.subject_words(requirement) if requirement else ui_requests.request_words(wording)
        if named & found["touched"] or styled and not requirement:
            return True, ""
        return False, "nothing the request names changes on the page"

    @staticmethod
    def _page_evidence(proof, requirement, page_only, page_problem):
        """(what the review is asked to confirm, or None; what to correct first, or "")."""
        rows = (proof.get("ui_behavior") or {}).get("observations") or {}
        outcomes = {row["outcome"] for row in rows.values()}
        blocker = (proof.get("ui_behavior") or {}).get("blocker")
        if not rows or outcomes <= {"skipped", "kept"} and "skipped" in outcomes:
            # The page was not opened on either version. Opened on one alone, the other may no longer open.
            both = all("skipped" in (str((row.get(side) or {}).get("status")).lower() if isinstance(row.get(side), dict) else "")
                       for row in rows.values() if row["outcome"] == "skipped" for side in ("baseline", "candidate"))
            return (dict(opened=False), "") if page_only and both else (None, "")
        shown = [row for row in rows.values() if row["outcome"] in ("demonstrated", "introduced", "moved")]
        if outcomes <= set(page_changes.SEEN) and shown and not blocker:
            if requirement and not any(ui_requests.subject_words(requirement) & ui_requests.subject_words(dict(subject=row["control"]))
                                       for row in shown):
                return None, "The declared check does not observe what the request names. " + ui_requests.OBSERVE_REQUESTED
            if page_only:
                return dict(opened=True), ""
            return None, f"The declared check shows the page, but {page_problem}. Leave out what is not part of the request."
        wrong = next((row for row in rows.values() if row["outcome"] not in ("demonstrated", "introduced", "moved", "kept", "skipped")), None)
        issue = (wrong or {}).get("issue") or (blocker or {}).get("issue") or "nothing_changed"
        return None, ((wrong or {}).get("reason", "") + " " + ui_observations.CORRECTIONS.get(issue, "")).strip()

    @staticmethod
    def _page_unproven(why):
        """What a person is told when a page change stays unproven."""
        return ("RockFlow could not show that this change does what you asked on the page" + (": " + why if why else "")
                + ". The change is kept, and your project is unchanged.")

    @staticmethod
    def _page_plan(declared, page_only, why):
        """What a person is told before approving, when the change brings its own check of the page."""
        if declared:
            return ("This change brings its own check of the page. RockFlow opens the page with made-up data before and after the "
                    "change, and a separate review must agree that the check shows your request.")
        if page_only:
            return ("No check here opens the page. The change alters only what the page shows, so passing tests and a separate "
                    "review are enough, and RockFlow then lists what to click to try it yourself.")
        return ("No check here opens the page" + (", and " + why if why else "") + ". The change is kept, but it cannot be accepted "
                "from these checks.")

    @staticmethod
    def _reader(repo, tree):
        """The parsed modules and the text files of one tree, read from Git and never run: load(path) is a module or
        None, read(path) a file's text or None. Each is read once, so parsed nodes keep their identity."""
        modules = {}

        def load(path):
            if path not in modules:
                try:
                    modules[path] = _program(repo, tree, path)
                except (Stop, SyntaxError, ValueError, RecursionError, MemoryError, UnicodeError):
                    modules[path] = None
            return modules[path]

        def read(path):
            try:
                raw = repo.git("cat-file", "blob", tree + ":" + path, max_stdout=PAGE_TEXT_BYTES)
            except Stop:
                return None
            return raw.decode("utf-8", "replace")

        return load, read

    @staticmethod
    def _named_code(repo, base, names):
        """The original's definitions of code a request names (ui_requests.code_named), each with the text it can show
        (ui_requests.reach): read from the parsed program of the original commit, never run. A name the original does
        not define, or a file that cannot be read or parsed, resolves to nothing."""
        files = set(repo.entries(base))
        own = sorted(path for path in files if not test_module(path) and "tests" not in Path(path).parts[:-1])
        own_code = [path for path in own if path.endswith(".py")]
        load, read = Engine._reader(repo, base)
        found = []
        for name in names:
            if ui_requests.is_path(name):
                wanted, listed = None, []
                paths = [path for path in own_code if path == name or path.endswith("/" + name)][:3]
            else:
                wanted = ui_requests.leaf(name)
                raw = repo.git("grep", "-I", "-l", "-z", "-w", "-F", "-e", wanted, base, ok=(0, 1),
                               max_stdout=PAGE_TEXT_BYTES).decode("utf-8", "replace")
                listed = sorted({path[len(base) + 1:] if path.startswith(base + ":") else path
                                 for path in raw.split("\0") if path}.intersection(own_code))[:20]
                paths = listed
            for path in paths:
                module = load(path)
                if module is None:
                    continue
                for node in ([module] if wanted is None else ui_requests.defined(module, wanted)):
                    # What the original's own callers pass it is text it can show too.
                    callers = [(caller, call) for caller in listed if load(caller) is not None
                               for call in ui_requests.calls_to(load(caller), wanted)][:50]
                    texts, unread = ui_requests.reach(load, own, read, path, node, callers)
                    found.append(dict(name=name, path=path, texts=texts, unread=unread))
        return found

    @staticmethod
    def _tied(repo, tree, tests, code, proof):
        """Whether a test that failed on the original and passes on the candidate asserts on what code the request
        names returns or changes (ui_requests.tied), read from the candidate's parsed program. The assertion that
        failed on the original is located by its recorded traceback frame where the runner supplied one."""
        files = [path for path in repo.entries(tree) if path.endswith(".py")]
        load, _ = Engine._reader(repo, tree)
        named = []
        for row in code:
            leaf = ui_requests.leaf(row["name"])
            module = load(row["path"])
            definitions = ui_requests.defined(module, leaf) if module is not None else []
            top = bool(definitions) and all(ui_requests.top_level(module, node) for node in definitions)
            named.append(dict(leaf=leaf, path=row["path"], module=ui_requests.is_path(row["name"]), top=top,
                              definitions=definitions))
        sites = {}
        for pair in proof.get("comparisons") or []:
            for identity, frames in ((pair.get("baseline_with_tests") or {}).get("assertion_sites") or {}).items():
                sites.setdefault(identity, []).extend(frames)
        for label in tests:
            path, _, case = label.partition("::")
            module = load(path)
            if module is None:
                continue
            lines = [line for identity, frames in sites.items() if identity == case or identity.endswith("." + case)
                     for where, line, method in frames if where == path and method == case.rsplit(".", 1)[-1]]
            if ui_requests.tied(module, label, named, lines, load, files):
                return True
        return False

    def _unobserved(self, repo, state, tree, paths, declared, request):
        """Why the declared display checks do not observe what the request names, or "" (see ui_requests.unobserved)."""
        load = self._reader(repo, tree)[0]
        spoken = {(row["module"], row["test"]): ui_requests.spoken(load(row["module"]), row["test"]) for row in declared.values()}
        rows = [dict(row, kept=row.get("original") == "same") for row in declared.values()]
        return ui_requests.unobserved(request, rows, self._page_text(repo, state["base"]), paths, spoken)

    @staticmethod
    def _page_text(repo, base):
        """What the original's own source shows on a page (ui_requests.page_text), read with one bounded git grep of
        the original commit: lines with markup, or a label or text argument."""
        raw = repo.git("grep", "-I", "-n", "-z", "--no-color", "-E", "-e", "<[A-Za-z]",
                       "-e", "(label|text)[[:space:]]*=", base, "--", ok=(0, 1), max_stdout=PAGE_TEXT_BYTES)
        return ui_requests.page_text(raw[:PAGE_TEXT_BYTES].decode("utf-8", "replace"), base,
                                     lambda path: test_module(path) or "tests" in Path(path).parts[:-1])

    def _request_verdict(self, repo, state, tree, requirement, selected, results, baseline, proof):
        """What the project's probe showed of the requested control on both versions, or why it showed nothing."""
        rows = ((proof.get("ui_behavior") or {}).get("observations") or {})
        if requirement.get("probe") is None and ui_requests.shown_new(requirement, rows):
            return ui_requests.VERIFIED, ["A declared check ran on the original and reported the control missing."], [], ""
        original = (baseline.get(requirement.get("probe") or "") or {}).get("ui_probe")
        candidate = next((result.get("ui_probe") for check, result in zip(selected, results) if check.ui_probe), None)
        same = (isinstance(original, dict) and isinstance(candidate, dict) and "error" not in original
                and "error" not in candidate and original["fixture"] == candidate["fixture"]
                and ui_observations.fixture(repo, state["base"], tree, original["fixture"])["origin"] == "project")
        return ui_requests.verify(requirement, original, candidate, same)

    @staticmethod
    def _evidence_plan(state, additions, cases, selected, prior_assertions, retained_failure, required, intent, setup):
        """What an approved run of this exact candidate can show. Built from the candidate; nothing has run."""
        files = sorted({check.regression_cases for check in selected if check.regression_cases and measures_inventory(check)})
        examples = [dict(file=path, **row) for path in files for row in additions.get(path, [])]
        tests = sorted(label for label, (path, _, _) in cases.items() if comparable_module(path, selected))
        failing = sorted({name for names in prior_assertions.values() for name in names})
        plan = dict(status="assembled" if examples or tests or failing or retained_failure else "none",
                    required=bool(required), intent=intent or "unstated", examples=examples, tests=tests,
                    existing_failures=failing, retained_failure=bool(retained_failure))
        if plan["status"] == "none":
            plan["setup"] = dict(ready=setup["ready"], code=setup["code"], missing=setup["missing"],
                                 files=setup["files"], asked=bool(state.get("requested_regression_evidence")))
        return plan

    def _request_case(self, record, plan, selected, base_files, *, optional=False, direct_examples=(), displayed=""):
        state = record.state
        if state.get("requested_regression_evidence") or not self._may_correct(state):
            return False
        if direct_examples:
            state.update(verify_checkpoint=False, requested_regression_evidence=True, feedback={"regression_evidence":
                "Add the missing discoverable direct unittest assertions for these requested calls: " +
                "; ".join(map(requested_checks.describe, direct_examples)) +
                ". Use a plan revision if needed. Keep existing fixtures and project permissions intact."})
            record.note("verification_incomplete", reason="missing_requested_assertions")
            return True
        if displayed:
            state.update(verify_checkpoint=False, requested_regression_evidence=True,
                         feedback={"regression_evidence": displayed})
            record.note("verification_incomplete", reason="missing_display_check")
            return True
        files = sorted({c.regression_cases for c in selected if c.regression_cases and measures_inventory(c)
                        and editable_literal(self.cfg, base_files, c.regression_cases)
                        and (self.selected_targets is None or c.regression_cases in self.selected_targets)
                        and (not state.get("plan_revised") or c.regression_cases in plan["paths"])})
        if not files and not optional and self._new_test_module(selected, base_files):
            # No example file applies, and no literal call example is needed: a project test that runs on both
            # versions can observe the change, including what a page displays. Asked only where such a test can be
            # written, so a call is not spent on an answer the write scope or the selected option would refuse.
            state.update(verify_checkpoint=False, requested_regression_evidence=True, requested_observing_test=True,
                         feedback={"regression_evidence": OBSERVING_TEST})
            record.note("verification_incomplete", reason="missing_observing_test")
            return True
        if not files:
            return False
        state.update(verify_checkpoint=False, requested_regression_evidence=True,
                     feedback={"regression_evidence": "Add an applicable before-and-after case in " +
                               ", ".join(files) + ". Request a replan if its file is outside the plan." + (
                                   " If the registered harness cannot exercise the changed behavior, return the "
                                   "summary with no edits." if optional else "")})
        record.note("verification_incomplete", reason="missing_regression_example", eligible_files=files)
        return True

    def _asked_beside(self, record, role, context, explorer, validate):
        """The reply to a request that the change can do without, or None when there is no usable one. It never stops the change."""
        try:
            return self._ask(role, context, explorer, record, validate, look=self._looked(explorer), inspect=True)
        except Stop as exc:
            if exc.category in ("integrity", "git_tool", "abandoned"):
                raise
            record.state.pop("retry_at", None)  # Its wait is not one of the change itself.
            record.note("regression_test_not_written", role=role, reason=str(exc)[:400])
            return None

    def _plan_a_test(self, record, repo, checkout, shared, catalog, plan):
        """The same plan with a regression test and what it should expect, asked for once. Nothing else of the second plan is taken."""
        state = record.state
        explorer = self._explorer(repo, record, state["request"], cwd=checkout)
        found = self._asked_beside(record, "plan", {
            **shared, **self._behavior_context(), "repository": explorer.overview(), "write_scope": self.cfg.write, "checks": catalog,
            "required_checks": state["forced_checks"], "previous_plan": plan, "revision_reason": regression_tests.PLAN_AGAIN,
        }, explorer, lambda value: self._plan(value, state["forced_checks"])) or {}
        tests = self._states_tests(found.get("paths", ()))
        if not tests or not found.get("behaviors") or set(tests).intersection(self.originals):
            return plan
        shown = {(row["situation"], row["expected"]) for row in found["behaviors"]}
        if any((row["situation"], row["expected"]) not in shown for row in plan.get("behaviors") or ()):
            return plan  # The owner sees every behavior of the first plan, not a selection of them.
        extended = dict(plan, paths=type(plan["paths"])((*plan["paths"], *tests)), behaviors=found["behaviors"])
        state.setdefault("plan_history", []).append({"previous": plan, "reason": "A regression test of the new behavior", "replacement": extended})
        state.update(plan=extended, planned_guard=list(tests))
        record.note("planned", plan=extended)
        return extended

    def _write_a_test(self, record, repo, checkout, shared, catalog, plan, selected, tree):
        """Stage a regression test beside this finished candidate. Whether there is one. Anything unusable leaves the candidate as it was."""
        state = record.state
        explorer = self._explorer(repo, record, state["request"], cwd=checkout)
        there = repo.entries(tree)

        def allowed(path):
            return scoped(path, self.cfg.write) and scoped(path, self.cfg.read) and not matches(path, self.hidden_paths)

        def validate(value):
            reply = self._implementation(value)
            edits = reply.get("edits", ())
            regression_tests.usable(edits, there, selected, allowed)
            problem = self._added_files(state, edits)[1] or edits and self.asking and behaviors.untold(
                self._meant_behaviors(state, plan), [item["new"] for item in edits])
            if problem:
                raise Stop(problem)
            return reply

        reply = self._asked_beside(record, "implement", {
            **shared, "check_contracts": catalog, "plan": plan, "repository": explorer.overview(), "staged_paths": sorted(set(plan["paths"]).intersection(there)),
            "feedback": {"regression_tests": regression_tests.IMPLEMENT_AGAIN}, "candidate_diff": repo.diff("--cached", cwd=checkout), "replan_available": False,
        }, explorer, validate) or {}
        if not reply.get("edits"):
            state["guard_declined"] = reply.get("summary", "")
            return False
        added = [path for path in dict.fromkeys(item["path"] for item in reply["edits"]) if path not in plan["paths"]]
        extended = dict(plan, paths=type(plan["paths"])((*plan["paths"], *added)))
        try:
            edit(repo, checkout, reply["edits"], extended["paths"], self.cfg.write)
        except Stop as exc:
            if getattr(exc, "mid_write", False) or exc.category == "git_tool":
                raise
            record.note("regression_test_not_written", role="implement", reason=str(exc)[:400])
            return False
        state.update(plan=extended, plan_additions=[*state.get("plan_additions", ()), *added])
        record.note("regression_test_written", paths=[item["path"] for item in reply["edits"]], summary=reply["summary"])
        return True

    @staticmethod
    def _meant_behaviors(state, plan):
        """The confirmed behaviors that the tests of this candidate have to check."""
        meant = {row["id"] for row in plan.get("behaviors") or ()}
        return [row for row in state.get("confirmed_behaviors") or () if row["id"] in meant or not row.get("earlier")]

    def _open_test_module(self, selected, base_files):
        path = self._new_test_module(selected, base_files)
        return path and not any(matches(path, check.protected_paths) for check in self.checks.values())

    def _new_test_module(self, selected, base_files):
        """A path for a new test module that a selected unittest check discovers and the write scope allows, or None.

        None also when a selected option limits the plan to its own targets and nobody is asked what a test should check.
        """
        if self.selected_targets is not None and not self.asking:
            return None
        for check in selected:
            found = _discovery(check.argv) if measures_inventory(check) else None
            if not found:
                continue
            folder = "" if found["start"] in (".", "") else found["start"].rstrip("/") + "/"
            for name in ("test_observed_change.py", "observed_change_test.py", "tests.py"):
                path = folder + name
                if (path not in base_files and matches(path, self.cfg.write) and not matches(path, self.hidden_paths)
                        and discovered_module(check, path)):
                    return path
        return None

    def _revise_plan(self, repo, checkout, staged, record, shared, catalog, reason, *, clarified=False, ask=False):
        """ask: RockFlow plans again only to put a question to the owner. The implementer's own replan stays unused."""
        state = record.state
        previous = state["plan"]

        def validate(value):
            plan = self._plan(value, state["forced_checks"])
            if "question" in plan:
                return plan
            if "paths" in plan:
                plan["paths"] = [*plan["paths"], *sorted(self.retired.difference(plan["paths"]))]
            if "paths" not in plan or not set(staged) <= set(plan["paths"]):
                raise Stop("A revised plan must retain all staged paths.", category="policy")
            if not clarified and not set(previous["checks"]) <= set(plan["checks"]):
                raise Stop("A model-initiated replan must retain previously selected checks.", category="policy")
            return plan

        explorer = self._explorer(repo, record, state["request"], cwd=checkout)
        plan = self._ask("plan", {
            **shared, **self._behavior_context(), "repository": explorer.overview(), "write_scope": self.cfg.write,
            "checks": catalog, "required_checks": state["forced_checks"],
            "previous_plan": previous, "revision_reason": reason, "staged_paths": staged,
            "feedback": state.get("feedback"),
        }, explorer, record, validate, look=self._looked(explorer), inspect=True)
        if "question" not in plan:
            state["plan"] = plan
            self._keep_windows(state, explorer)
            if not (clarified or ask):
                state["plan_revised"] = True
            state.setdefault("plan_history", []).append({"previous": previous, "reason": reason, "replacement": plan})
            record.note("plan_revised", plan=plan, reason=reason)
        return plan

    def _finalize(self, record, repo):
        state = record.state
        checkout = Path(state["checkout"])
        self._check_proof_policy(state)
        commit, branch, base = state["pending_commit"], state["branch"], state["base"]
        actual = repo.head("refs/heads/" + branch, checkout)
        if actual == base:
            tree, paths = repo.candidate(checkout, branch, base, state["plan"]["paths"])
            if tree != state["candidate_tree"] or paths != state["files_modified"]:
                raise Stop("The candidate changed before the branch could be finalized")
            repo.update_task_branch(branch, commit, base)
        elif actual != commit:
            raise Stop("The task branch was moved externally")
        if repo.head(commit + "^{tree}", checkout) != state["candidate_tree"]:
            raise Stop("Commit differs from the reviewed tree")
        state.pop("pending_commit")
        state.pop("feedback", None)
        state.pop("failure_category", None)
        return record.finish("ready", commit=commit, error="")

    def weekly(self):
        area = self.cfg.storage / "weekly"
        area.mkdir(mode=0o700, exist_ok=True)
        with lock(area / "weekly.lock"):
            head = self.repository(self.cfg.repo).resolve(self.cfg.base)
            digest = sha256((self.policy + head).encode()).hexdigest()[:24]
            directory = area / digest
            directory.mkdir(mode=0o700, exist_ok=True)
            state = load(directory / "run.json") if (directory / "run.json").exists() else {
                "status": "running", "base": head, "policy": self.policy, "model": self.model.label,
                "findings": [], "repairs": [], "created": now(),
            }
            if state["status"] == "reviewed":
                for repair in state["repairs"]:
                    repair["status"] = self.status(repair["id"])["status"]
                return state
            record = Record(directory, state)
            repo = self.repository(self.cfg.repo, record)
            try:
                return self._weekly(record, repo, head)
            except KeyboardInterrupt:
                return record.finish("interrupted", error="Interrupted; rerun weekly to recover.")
            except (Stop, OSError, UnicodeError) as exc:
                return record.finish("blocked", error=str(exc)[:4000], failure_category=getattr(exc, "category", "tool"))

    def _weekly(self, record, repo, head):
        state = record.state
        if "review" not in state:
            since = (datetime.now(timezone.utc) - timedelta(days=self.cfg.lookback_days)).isoformat()
            start, all_paths = repo.recent(head, since)
            paths = [path for path in all_paths if scoped(path, self.cfg.read) and not matches(path, self.hidden_paths)]
            state.update(range_start=start, changed_paths=paths, lookback_days=self.cfg.lookback_days)
            record.finish("running", error="")
            if not paths:
                return record.finish("reviewed", summary="No in-scope files changed in the review window.")
            plans = {
                check.name: [path for path in paths if matches(path, check.weekly_paths)]
                for check in self.checks.values() if check.weekly_paths
            }
            evidence = {}
            state["reproductions"] = {}
            for name, covered_paths in plans.items():
                if not covered_paths:
                    continue
                check = self.checks[name]
                results = [self._run_check(repo, record, head, check) for _ in range(2)]
                confirmed = all(
                    result["code"] == check.failure_code and not result["error"]
                    and result["observed_failure_line"]
                    for result in results
                )
                state["reproductions"][name] = {"confirmed": confirmed, "runs": results}
                record.note("reproduction", name=name, confirmed=confirmed)
                if confirmed:
                    evidence[name] = {
                        "paths": covered_paths, "failure_line": check.failure_line,
                    }
            explorer = self._explorer(repo, record, " ".join(paths[:60]), tree=head)
            diff = repo.diff(start, head, paths=paths[:60], limit=48000, truncate=True)
            review = self._ask("weekly", {
                "range": {"start": start, "head": head, "lookback_days": self.cfg.lookback_days},
                "changed_paths": paths[:200], "changed_path_count": len(paths),
                "paths_in_diff": paths[:60], "diff": diff,
                "reproductions": {
                    name: {
                        "confirmed": reproduction["confirmed"],
                        "runs": self._check_context(reproduction["runs"]),
                    }
                    for name, reproduction in state["reproductions"].items()
                },
                "confirmed": {name: {"paths": data["paths"][:200], "failure_line": data["failure_line"]}
                              for name, data in evidence.items()},
                "repository": explorer.overview(),
            }, explorer, record, lambda value: self._weekly_review(value, evidence))
            state["review"] = review
            state["findings"] = review["findings"]
            record.note("weekly_reviewed", **review)
        completed = {repair["check"] for repair in state["repairs"]}
        for finding in state["findings"][:self.cfg.max_weekly_repairs]:
            check_name = finding["check"]
            if check_name in completed:
                continue
            key = "weekly-" + sha256((self.policy + head + "\0" + check_name).encode()).hexdigest()[:24]
            if (self._run_directory(key) / "run.json").exists():
                run = self.status(key)
            else:
                check = self.checks[check_name]
                trigger = {
                    "weekly_record": str(record.path), "check": check_name, "path": finding["path"],
                    "failure_line": check.failure_line, "evidence": finding["evidence"],
                }
                run = self._start(finding["task"], head, key=key, forced=(check_name,), trigger=trigger)
            state["repairs"].append({"check": check_name, "id": key, "status": run["status"]})
            record.note("weekly_repair", **state["repairs"][-1])
        return record.finish(
            "reviewed", summary=state["review"]["summary"], error="",
            deferred_findings=state["findings"][self.cfg.max_weekly_repairs:],
        )

    @staticmethod
    def _weekly_review(value, evidence):
        object_keys(value, ("summary", "findings"))
        text(value["summary"], "Weekly summary")
        findings = value["findings"]
        if not isinstance(findings, list) or len(findings) > 12:
            raise Stop("Weekly findings must be a list of at most twelve entries")
        seen = set()
        for item in findings:
            object_keys(item, ("check", "path", "task", "evidence"))
            name = text(item["check"], "Reproduction name", 80)
            path = text(item["path"], "Affected path", 400)
            text(item["task"], "Repair request", 8000)
            text(item["evidence"], "Reproduction link to behavior")
            if name in seen or name not in evidence or path not in evidence[name]["paths"]:
                raise Stop("Finding lacks a unique, matching repeated behavioral reproduction")
            seen.add(name)
        return value
