"""Configuration, subprocess execution, and durable run records."""
import _thread
import atexit
from contextlib import contextmanager, nullcontext
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
import fnmatch
from hashlib import sha256
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from typing import Optional, Protocol
import uuid


class Stop(Exception):
    """An actionable workflow or configuration error."""

    def __init__(self, message, *, category="configuration_or_state"):
        super().__init__(message)
        self.category = category


class TemporaryFailure(Stop):
    """Only explicitly identified transient failures are eligible for retry."""

    def __init__(self, message):
        super().__init__(message, category="temporary_failure")


class LocalDeadline(TemporaryFailure):
    """A model call RockFlow's own adapter stopped at its deadline. The engine raises it from the adapter's typed
    report and never sends the same request again: it would meet the same deadline."""

    def __init__(self, message):
        super().__init__(message)
        self.category = "local_deadline"


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def run_id():
    return datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:10]


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def save(path, value):
    fd, name = tempfile.mkstemp(dir=path.parent, prefix=".record-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


@contextmanager
def lock(path):
    """Keep the lock file in place so all callers lock the same inode."""
    with path.open("a+b") as stream:
        if os.name == "nt":
            import msvcrt
            if not path.stat().st_size:
                stream.write(b"\0")
                stream.flush()
            stream.seek(0)
            try:
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError as exc:
                raise Stop(f"Already active in {path.parent}") from exc
        else:
            import fcntl
            try:
                fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as exc:
                raise Stop(f"Already active in {path.parent}") from exc
        try:
            yield
        finally:
            if os.name != "nt":
                # Closing alone is not enough: a program another thread is just starting has a copy of the file until it runs.
                fcntl.flock(stream, fcntl.LOCK_UN)


class Record:
    def __init__(self, directory, state):
        self.directory = directory
        self.state = state
        self._written = None

    @property
    def path(self):
        return self.directory / "run.json"

    # Git commands are most of a run's events. One changes nothing in the run by itself, so the record is written for it
    # only when something else changed since it was last written: always before the command, so a stop loses nothing.
    QUIET = ("git", "git_result")

    # A stop waits for the next step after these: a result is kept first, and a run that begins can record a stop only then.
    FIRST = ("check_result", "started", "resumed", "running")

    def note(self, stage, **details):
        time_ = now()
        if stage not in self.QUIET or stage == "git" and self._contents() != self._written or not self.path.exists():
            self.state.update(updated=time_, stage=stage)
            save(self.path, self.state)
            self._written = self._contents()
        self._event({"time": time_, "stage": stage, **details})
        if self.state.get("status") == "running" and stage not in self.FIRST:
            checkpoint()

    def _contents(self):
        return sha256(json.dumps({key: value for key, value in self.state.items() if key not in ("updated", "stage")},
                                 ensure_ascii=True).encode("ascii")).digest()

    _LINE = threading.Lock()  # Whole lines only, also when a check of the original runs beside the run.

    def _event(self, event):
        with self._LINE, (self.directory / "events.jsonl").open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(event, ensure_ascii=True) + "\n")

    @staticmethod
    def ended():
        return False

    def finish(self, status, **details):
        self.state.update(status=status, **details)
        self.note(status, **details)
        return self.state


class Aside(Record):
    """Events of work done beside a run that goes on: a check of the original while the change is being written.

    It reads a copy of the run as it was and never writes the run's record, so the two cannot overwrite each other.
    """
    def __init__(self, record):
        super().__init__(record.directory, json.loads(json.dumps(record.state)))
        self._ended = threading.Event()

    def end(self):
        self._ended.set()

    def ended(self):
        return self._ended.is_set()

    def note(self, stage, **details):
        if not self.ended() and stage not in ("git", "git_result"):  # Many, and the run's own events are read from the end.
            self._event({"time": now(), "stage": stage, "beside": True, **details})


def object_keys(value, required, optional=()):
    if not isinstance(value, dict) or not set(required) <= value.keys() or value.keys() - set(required) - set(optional):
        raise Stop(f"Expected fields {', '.join(required)} with optional fields {', '.join(optional) or '(none)'}")
    return value


def text(value, label, limit=4000):
    if not isinstance(value, str) or not value.strip() or len(value) > limit or "\0" in value:
        raise Stop(f"{label} must be nonempty text of at most {limit} characters")
    try:
        value.encode("utf-8")
    except UnicodeError as exc:
        raise Stop(f"{label} must be valid UTF-8 text") from exc
    return value


def strings(value, label, maximum=200):
    if not isinstance(value, list) or len(value) > maximum:
        raise Stop(f"{label} must be a list of at most {maximum} strings")
    return tuple(text(item, label) for item in value)


def number(value, low, high, label):
    if type(value) is not int or not low <= value <= high:
        raise Stop(f"{label} must be an integer from {low} to {high}")
    return value


def matches(name, patterns):
    return any(fnmatch.fnmatchcase(name, pattern) for pattern in patterns)


def portable_path(name):
    parts = PurePosixPath(name).parts
    return (
        bool(parts) and name == "/".join(parts)
        and len(name) <= 400
        and not any(c in '<>:"\\|?*' or ord(c) < 32 or 0xD800 <= ord(c) <= 0xDFFF for c in name)
        and all(
            part not in {".", "..", "/"} and not part.endswith((" ", "."))
            and not re.fullmatch(r"(?i:CON|PRN|AUX|NUL|COM[0-9¹²³]|LPT[0-9¹²³])", part.split(".")[0])
            for part in parts
        )
    )


def scoped(name, patterns):
    if not portable_path(name):
        return False
    excluded = {"node_modules", "vendor", "__pycache__", "secrets", "credentials", "dist"}
    parts = name.lower().split("/")
    return (
        all(not part.startswith(".") and part not in excluded for part in parts)
        and not any(word in parts[-1] for word in ("credential", "secret", "private_key"))
        and not parts[-1].endswith((".pem", ".key", ".p12", ".pfx"))
        and matches(name, patterns)
    )


@dataclass(frozen=True)
class Area:
    """A part of the project, with the test modules its owner says verify a change that stays inside it."""
    name: str
    paths: tuple[str, ...]
    tests: tuple[str, ...]
    unaffected: tuple[str, ...] = ()  # Files that refer to the area and that such a change does not affect.

    @classmethod
    def parse(cls, raw):
        object_keys(raw, ("name", "paths", "tests"), ("unaffected",))
        name = text(raw["name"], "Area name", 80)
        paths, tests = strings(raw["paths"], "Area paths", 40), strings(raw["tests"], "Area tests", 100)
        unaffected = strings(raw.get("unaffected", []), "Area unaffected files", 100)
        if not paths or not tests or any(re.search(r"[*?\[]", path.split("/")[0]) for path in (*paths, *unaffected)):
            raise Stop(f"Area {name} needs paths and tests, and each of its patterns must begin with a named directory "
                       "or file.")
        if any(not portable_path(path) or not path.endswith(".py") for path in tests):
            raise Stop(f"Area {name}: name each test module by its path, without a pattern.")
        return cls(name, paths, tests, unaffected)


@dataclass(frozen=True)
class Check:
    name: str
    argv: tuple[str, ...]
    kind: str
    timeout: int = 120
    always: bool = True
    weekly_paths: tuple[str, ...] = ()
    failure_line: str = ""
    failure_code: int = 1
    protected_paths: tuple[str, ...] = ()

    purpose: str = ""
    applies_when: str = ""
    visibility: str = ""
    exclusive_group: str = ""
    baseline: bool = False
    failure_report: str = ""
    protect_baseline_tests: bool = False
    regression_cases: str = ""
    case_test_class: str = ""
    literal_choices: tuple = ()
    ui_probe: bool = False
    # Existing test modules the project owner lets a candidate change, under the rules of rockflow.evolution.
    project_tests: tuple[str, ...] = ()
    # How the owner lets the suite run (rockflow.suites). Unset, every run is the whole command in one process.
    workers: int = 0
    focused: tuple[Area, ...] = ()
    reuse_baseline: Optional[tuple[str, ...]] = None  # The programs besides Python that the tests use.

    def contract(self, forced=()):
        visibility = self.visibility or ("visible" if self.protected_paths else "contract-only")
        contract = dict(
            name=self.name, kind=self.kind, always=self.always, mandatory=self.always or self.name in forced,
            purpose=self.purpose or f"Run configured {self.kind} check {self.name} (purpose not configured).",
            applies_when=self.applies_when or ("Every change." if self.always else "When selected or required."),
            failure_report=self.failure_report or "Report exit status and permitted diagnostic output.",
            visibility=visibility, exclusive_group=self.exclusive_group,
            source_patterns=list(self.protected_paths) if visibility == "visible" else [],
        )
        if self.regression_cases:
            contract["regression_cases"] = self.regression_cases
            contract["literal_choices"] = dict(self.literal_choices)
        if visibility == "visible":
            contract["argv"] = list(self.argv)
        if self.ui_probe:
            contract["ui_probe"] = True
        if self.project_tests:
            contract["project_tests"] = list(self.project_tests)
        if self.focused:
            contract["focused"] = [area.name for area in self.focused]
        return contract

    def suite_options(self):
        """Whether the owner configured how this check's suite runs."""
        return bool(self.workers or self.focused or self.reuse_baseline is not None)

    @classmethod
    def parse(cls, raw):
        object_keys(
            raw, ("name", "argv", "kind"),
            ("timeout", "always", "weekly_paths", "failure_line", "failure_code", "protected_paths",
             "purpose", "applies_when", "visibility", "exclusive_group", "baseline", "failure_report", "protect_baseline_tests", "regression_cases", "case_test_class", "literal_choices", "ui_probe", "project_tests", "workers", "focused", "reuse_baseline"),
        )
        name = text(raw["name"], "Check name", 80)
        raw_argv = raw["argv"]
        if not isinstance(raw_argv, list) or not 1 <= len(raw_argv) <= 200:
            raise Stop(f"{name} needs an executable and an argument array")
        if any(not isinstance(arg, str) or "\0" in arg or len(arg) > 8000 for arg in raw_argv):
            raise Stop(f"{name} arguments must be bounded strings")
        text(raw_argv[0], "Check executable")
        argv = tuple(raw_argv)
        kind = raw["kind"]
        always = raw.get("always", True)
        paths = strings(raw.get("weekly_paths", []), "weekly_paths")
        line = raw.get("failure_line", "")
        if kind not in ("behavioral", "static") or type(always) is not bool:
            raise Stop(f"Invalid check configuration for {name}")
        visibility = raw.get("visibility", "")
        if visibility not in ("", "visible", "contract-only", "hidden") or type(raw.get("baseline", False)) is not bool:
            raise Stop(f"Invalid visibility or baseline flag for {name}")
        if type(raw.get("protect_baseline_tests", False)) is not bool:
            raise Stop("protect_baseline_tests must be boolean")
        cases = raw.get("regression_cases", "")
        if cases and (not isinstance(cases, str) or not portable_path(cases) or not cases.endswith(".json")
                      or kind != "behavioral" or not always or visibility != "visible" or not raw.get("baseline")):
            raise Stop("regression_cases needs a portable JSON path and a mandatory visible baseline behavioral check")
        case_class = raw.get("case_test_class", "")
        if not isinstance(case_class, str) or bool(cases) != bool(case_class) or (cases and
                not re.fullmatch(r"(?:[A-Za-z_]\w*\.)+[A-Za-z_]\w*", case_class)):
            raise Stop("A regression_cases check needs its trusted, fully qualified unittest case_test_class")
        if not isinstance(cases, str):
            raise Stop("regression_cases must be a path")
        choices = raw.get("literal_choices", {})
        if not isinstance(choices, dict) or len(choices) > 16 or (choices and not cases):
            raise Stop("literal_choices requires a regression case harness and at most 16 JSON settings.")
        for path, options in choices.items():
            if (not scoped(path, ["*.json"]) or path == cases or not isinstance(options, list)
                    or not 1 <= len(options) <= 32 or not all(isinstance(v, str)
                    and re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", v) for v in options)):
                raise Stop("Each literal choice must name a separate JSON file and a bounded list of setting names.")
        probe = raw.get("ui_probe", False)
        if type(probe) is not bool or (probe and (kind != "behavioral" or not raw.get("baseline") or cases
                                                  or not raw.get("protected_paths"))):
            raise Stop(f"{name}: a ui_probe check must be a behavioral baseline check that protects its own files "
                       "(protected_paths), and not a regression case harness.")
        project_tests = strings(raw.get("project_tests", []), "project_tests")
        if project_tests and (kind != "behavioral" or not always or visibility != "visible" or not raw.get("baseline")
                              or probe or argv[1:4] != ("-m", "unittest", "discover")):
            raise Stop(f"{name}: project_tests needs a mandatory, visible, baseline check that runs unittest discovery "
                       "(python -m unittest discover), because a changed test is shown by running it on both versions.")
        suite = {key: raw[key] for key in ("workers", "focused", "reuse_baseline") if key in raw}
        if suite and (kind != "behavioral" or not always or visibility != "visible" or not raw.get("baseline")
                      or probe or cases or argv[1:4] != ("-m", "unittest", "discover")
                      or set(argv) & {"-f", "--failfast"}):
            raise Stop(f"{name}: {', '.join(suite)} needs a mandatory, visible, baseline check that runs unittest "
                       "discovery (python -m unittest discover) without --failfast, a UI probe or regression examples.")
        if suite:
            from .verification import _discovery  # That module builds on this one.
            if _discovery(argv) is None:
                raise Stop(f"{name}: {', '.join(suite)} needs a discovery RockFlow can divide: only -s, -t and -p with paths "
                           "inside the project, -v, -q and -b. Another option can change which tests run.")
        areas = suite.get("focused", [])
        if not isinstance(areas, list) or len(areas) > 20:
            raise Stop(f"{name}: focused must be a list of at most 20 areas")
        if always and "exclusive_group" in raw:
            raise Stop("Exclusive groups apply only to optional acceptance checks")
        if paths or line:
            if kind != "behavioral" or not paths or "\n" in text(line, "failure_line", 300) or "\r" in line:
                raise Stop(f"Weekly check {name} needs paths and a single behavioral failure line")
        return cls(
            name, argv, kind, number(raw.get("timeout", 120), 1, 1800, "timeout"), always,
            paths, line, number(raw.get("failure_code", 1), 1, 125, "failure_code"),
            strings(raw.get("protected_paths", []), "protected_paths"),
            text(raw["purpose"], "Check purpose", 1000) if "purpose" in raw else "",
            text(raw["applies_when"], "Check applicability", 1000) if "applies_when" in raw else "",
            visibility, text(raw["exclusive_group"], "Exclusive group", 80) if "exclusive_group" in raw else "",
            raw.get("baseline", False),
            text(raw["failure_report"], "Failure reporting", 1000) if "failure_report" in raw else "",
            raw.get("protect_baseline_tests", False), cases, case_class, tuple((p, tuple(v)) for p, v in sorted(choices.items())),
            probe, project_tests, number(suite["workers"], 1, 16, "workers") if "workers" in suite else 0,
            tuple(Area.parse(area) for area in areas),
            strings(suite["reuse_baseline"], "reuse_baseline", 20) if "reuse_baseline" in suite else None,
        )


CONTEXT_BYTES_UNSTATED = 340000  # The most one request carries for a model whose context window nobody stated.


@dataclass(frozen=True)
class Budgets:
    calls_per_role: int = 16
    inspections_per_role: int = 12
    invalid_responses: int = 2
    calls_per_run: int = 96
    context_bytes: int = 300000
    temporary_retries: int = 1

    @classmethod
    def parse(cls, raw):
        limits = {
            "calls_per_role": (2, 30), "inspections_per_role": (1, 24),
            "invalid_responses": (1, 5), "calls_per_run": (2, 256),
            "context_bytes": (4096, 2000000), "temporary_retries": (0, 2),
        }
        object_keys(raw, (), limits)
        return cls(**{name: number(value, *limits[name], name) for name, value in raw.items()})


@dataclass(frozen=True)
class Settings:
    repo: Path
    storage: Path
    base: str
    read: tuple[str, ...]
    write: tuple[str, ...]
    checks: tuple[Check, ...]
    corrections: int
    lookback_days: int
    max_weekly_repairs: int
    adapter: str
    model_options: dict
    budgets: Budgets = Budgets()
    local_read: tuple[str, ...] = ()
    # On: the owner's yes about what the tests check also lets the checks run, on code nobody was shown yet.
    run_checks_after_yes: bool = False
    # On: a separate review of the exact candidate, when it is clear, lets the checks run without the person's approval.
    review_before_first_run: bool = False
    ask_about_tests: bool = True  # Off for work nobody answers: then no existing test opens by an answer either.

    @classmethod
    def parse(cls, raw, directory):
        object_keys(
            raw, ("repo", "storage", "base", "write", "checks"),
            ("read", "corrections", "lookback_days", "max_weekly_repairs", "adapter", "model_options", "budgets", "local_read",
             "ask_about_tests", "run_checks_after_yes", "review_before_first_run"),
        )
        for name in ("ask_about_tests", "run_checks_after_yes", "review_before_first_run"):
            if type(raw.get(name, True)) is not bool:
                raise Stop(f"{name} must be true or false")
        repo = (directory / text(raw["repo"], "repo")).resolve()
        storage = (directory / text(raw["storage"], "storage")).resolve()
        if repo == storage or repo in storage.parents or storage in repo.parents:
            raise Stop("Use a dedicated run directory beside the source repository")
        base = text(raw["base"], "base")
        if not isinstance(raw["checks"], list) or len(raw["checks"]) > 30:
            raise Stop("Configure at most 30 checks")
        checks = tuple(Check.parse(check) for check in raw["checks"])
        if len(set(check.name for check in checks)) != len(checks):
            raise Stop("Check names must be unique")
        if sum(check.ui_probe for check in checks) > 1:
            raise Stop("Configure at most one ui_probe check")
        read = strings(raw.get("read", ["*"]), "read patterns")
        write = strings(raw["write"], "write patterns")
        if not read or not write:
            raise Stop("Configure nonempty read and write scopes")
        local_read = strings(raw.get("local_read", []), "Local read-only file", 40)
        if any(not scoped(name, read) or any(ch in name for ch in "*?[]") for name in local_read):
            raise Stop("local_read requires exact permitted repository-relative paths in the read scope")
        options = raw.get("model_options", {})
        if not isinstance(options, dict):
            raise Stop("model_options must be an object")
        return cls(
            repo, storage, base, read, write, checks,
            number(raw.get("corrections", 4), 0, 5, "corrections"),
            number(raw.get("lookback_days", 7), 1, 90, "lookback_days"),
            number(raw.get("max_weekly_repairs", 2), 1, 10, "max_weekly_repairs"),
            text(raw.get("adapter", ""), "adapter") if "adapter" in raw else "", options,
            Budgets.parse(raw.get("budgets", {})), local_read, raw.get("run_checks_after_yes", False),
            raw.get("review_before_first_run", False), raw.get("ask_about_tests", True),
        )


@dataclass(frozen=True)
class Result:
    code: Optional[int]
    output: str
    error: str = ""
    executed_argv: tuple[str, ...] = ()
    test_counts: Optional[dict] = None
    output_complete: bool = False
    call_observations: Optional[dict] = None
    stopped: str = ""  # "timeout" or "output" when the runner ended the check itself.
    partial: str = ""  # What a check that did not complete had printed. A diagnosis only: never read as evidence.


_UNITTEST_SUMMARY = re.compile(
    r"^Ran ([0-9]{1,9}) tests? in [^\r\n]+\r?\n"
    r"(?:\r?\n)*"
    r"(OK|FAILED|NO TESTS RAN)(?: \(([^\r\n]*)\))?\r?$",
    re.MULTILINE,
)


def _last_unittest_summary(output):
    summary = None
    for summary in _UNITTEST_SUMMARY.finditer(output):
        pass
    return summary


def _python_module(argv, module):
    """Identify the Python interpreter's module, ignoring script arguments."""
    if not isinstance(argv, (list, tuple)) or not argv or not isinstance(argv[0], str):
        return False
    executable = Path(argv[0]).name.lower()
    if not re.fullmatch(r"\{python\}|(?:pythonw?|pypy|py)(?:[0-9.]+)?(?:\.exe)?", executable):
        return False
    arguments = iter(argv[1:])
    for arg in arguments:
        if not isinstance(arg, str):
            return False
        if arg == "-m":
            return next(arguments, None) == module
        if arg.startswith("-m"):
            return arg[2:] == module
        if arg in ("-c", "-", "--") or not arg.startswith("-"):
            break
        if arg in ("-X", "-W", "--check-hash-based-pycs"):
            next(arguments, None)
    return False


def pytest_command(argv):
    return bool(argv and (_python_module(argv, "pytest") or Path(argv[0]).stem == "pytest"))


def pytest_showing_files(argv):
    """The command with pytest's usual progress, which names each file it runs. A verbose one names them already."""
    return argv if any(re.fullmatch(r"-v+|--verbose", arg) for arg in argv) else (*argv, "--verbosity=0")


def _uses_pytest(check, result):
    return pytest_command(check.argv) or pytest_command(result.executed_argv)


TEST_COUNTS = ("passed", "failed", "errored", "skipped")
CHECK_COUNT_SOURCES = ("structured runner result", "pytest summary", "unittest summary", "unittest identities")
_PYTEST_SUMMARY = re.compile(
    r"(?:=+ )?([0-9]{1,9} [a-z]+(?:, [0-9]{1,9} [a-z]+)*) in [0-9.]+s(?: =+)?"
)


def _reported_counts(check, result, unittest_summary):
    """Use only runner-supported evidence. Missing categories in a structured result stay unknown."""
    if isinstance(result.test_counts, dict):
        counts = {key: result.test_counts[key] for key in TEST_COUNTS
                  if type(result.test_counts.get(key)) is int and 0 <= result.test_counts[key] <= 999999999}
        if counts:
            return {"count_source": "structured runner result", "test_counts": counts}
    if result.error or result.code is None:
        return {}
    if unittest_summary and not result.output[unittest_summary.end():].strip():
        fields = {}
        for part in (unittest_summary[3] or "").split(", ") if unittest_summary[3] else ():
            match = re.fullmatch(r"(failures|errors|skipped|expected failures|unexpected successes)=([0-9]{1,9})", part)
            if not match or match[1] in fields:
                return {}
            fields[match[1]] = int(match[2])
        counts = {"failed": fields.get("failures", 0), "errored": fields.get("errors", 0),
                  "skipped": fields.get("skipped", 0)}
        total = int(unittest_summary[1])
        if unittest_summary[2] == "NO TESTS RAN" and total == 0:
            counts["passed"] = 0
        elif unittest_summary[2] == "OK" and not any(fields.get(key) for key in ("failures", "errors", "unexpected successes")):
            # Skips in class/module fixtures can be outside "Ran N". Failing subtests can
            # also outnumber their parent test. A complete progress line resolves normal skips.
            nonpassing = counts["skipped"] + fields.get("expected failures", 0)
            if not counts["skipped"] and nonpassing <= total:
                counts["passed"] = total - nonpassing
            elif counts["skipped"]:
                before = result.output[:unittest_summary.start()].rstrip().splitlines()
                if len(before) >= 2 and re.fullmatch(r"-{10,}", before[-1]):
                    progress = before[-2].strip()
                    if (re.fullmatch(r"[.sx]+", progress) and len(progress) == total
                            and progress.count("s") == counts["skipped"] and progress.count("x") == fields.get("expected failures", 0)):
                        counts["passed"] = progress.count(".")
        return {"count_source": "unittest summary", "test_counts": counts}
    if _uses_pytest(check, result):
        last_line = result.output.rstrip().rpartition("\n")[2].strip()
        match = _PYTEST_SUMMARY.fullmatch(last_line)
        fields = {}
        if match:
            for part in match[1].split(", "):
                count, key = part.split(" ")
                key = {"error": "errored", "errors": "errored"}.get(key, key)
                if key in fields or key not in (*TEST_COUNTS, "xfailed", "xpassed", "deselected", "warning", "warnings"):
                    return {}
                fields[key] = int(count)
        if any(key in fields for key in (*TEST_COUNTS, "xfailed", "xpassed")) or re.fullmatch(
                r"(?:=+ )?no tests ran in [0-9.]+s(?: =+)?", last_line):
            return {"count_source": "pytest summary", "test_counts": {key: fields.get(key, 0) for key in TEST_COUNTS}}
    return {}


def check_evidence(check, result):
    """Summarize known runner evidence without altering its actual exit code."""
    evidence = {
        "verification_evidence": "configured_exit_status" if check.kind == "behavioral" else "static",
        "tests_run": None,
        "tests_skipped": None,
        "evidence_error": "",
    }
    summary = _last_unittest_summary(result.output)
    evidence.update(_reported_counts(check, result, summary))
    if check.kind != "behavioral":
        return evidence
    successful = result.code == 0 and not result.error
    if summary is None:
        if _python_module(check.argv, "unittest") or _python_module(result.executed_argv, "unittest"):
            evidence["verification_evidence"] = "unittest"
            if successful:
                evidence["evidence_error"] = "unittest exited 0 without a test summary. Check its discovery arguments or output."
        elif _uses_pytest(check, result):
            evidence["verification_evidence"] = "pytest"
            summaries = re.findall(r"^(?:=+ )?([^\r\n=]+) in [0-9.]+s(?: =+)?\s*$", result.output, re.M)
            counts = {}
            if summaries:
                counts = {label: int(n) for n, label in re.findall(
                    r"(\d+) (passed|failed|errors?|skipped|xfailed|xpassed)\b", summaries[-1])}
            if counts or (summaries and "no tests ran" in summaries[-1]):
                evidence.update(tests_run=sum(counts.values()), tests_skipped=counts.get("skipped", 0))
            left_out = re.search(r"(\d+) deselected\b", summaries[-1]) if summaries else None
            if left_out:
                evidence["tests_deselected"] = int(left_out[1])
            # Which files it ran: its progress begins a line with each file, or with each test when it is verbose.
            evidence["pytest_files"] = sorted(set(re.findall(r"^([^\s:]+\.py)(?: [.FEsxX]|::\S)", result.output, re.M)))
            if successful and (not counts.get("passed") or any(counts.get(k) for k in ("failed", "error", "errors"))):
                evidence["evidence_error"] = "pytest exit 0 without evidence of a passing suite. Check test discovery."
        return evidence
    total = int(summary[1])
    skipped = re.search(r"(?:^|, )skipped=([0-9]{1,9})(?:,|$)", summary[3] or "")
    expected = re.search(r"(?:^|, )expected failures=([0-9]{1,9})(?:,|$)", summary[3] or "")
    skipped = int(skipped[1]) if skipped else 0
    expected = int(expected[1]) if expected else 0
    evidence.update(verification_evidence="unittest", tests_run=total, tests_skipped=skipped)
    if total == 0 or summary[2] == "NO TESTS RAN":
        evidence["evidence_error"] = "unittest ran zero tests. Check the discovery start directory and filename pattern."
    elif successful:
        if summary[2] != "OK":
            evidence["evidence_error"] = "unittest reported failures despite exit 0. Check the test command's exit handling."
        elif total <= skipped + expected:
            evidence["evidence_error"] = "unittest produced no passing tests. Check skipped and expected-failure cases."
    return evidence


class CommandRunner(Protocol):
    def run(self, check: Check, cwd: Path) -> Result: ...


CHECK_OUTPUT_BYTES = 1024 * 1024


_STOP = threading.local()


@contextmanager
def stoppable(asked):
    """Within this block, setting asked (a threading.Event) ends what this thread does at its next checkpoint, as Ctrl-C
    does: with a KeyboardInterrupt. It arrives only where RockFlow waits or records a step, never in the middle of taking
    a place or a lock, and once, so that the record of the interruption can still be written."""
    before, _STOP.asked = getattr(_STOP, "asked", None), asked
    try:
        yield
    finally:
        _STOP.asked = before


def checkpoint():
    asked = getattr(_STOP, "asked", None)
    if asked is not None and asked.is_set():
        _STOP.asked = None
        raise KeyboardInterrupt


def pause(seconds):
    """Sleep, unless a stop comes first."""
    until = time.monotonic() + seconds
    while True:
        checkpoint()
        left = until - time.monotonic()
        if left <= 0:
            return
        time.sleep(min(0.2, left))


class _Program:
    """A program and everything it starts, owned by a thread of its own from before it exists until it is reaped.

    Ctrl-C and a stop reach the thread that waits for a program, never this one. So there is no moment in which the
    program runs and nobody would end it: once the caller gives up, in whatever way, or this process ends, its whole
    process group is killed here. Only locks and plain fields are used, which an interruption cannot leave half done.
    """
    running = set()

    def __init__(self, work, argv, **options):
        self.work, self.argv, self.options = work, argv, options
        self.begun = self.over = self.cancelled = False
        self.left = True  # Whether it was given up rather than done.
        self.result = self.error = None
        self.caller, self.done = threading.current_thread(), _thread.allocate_lock()
        self.done.acquire()

    def wanted(self):
        return not self.cancelled and self.caller.is_alive() and threading.main_thread().is_alive()

    def own(self):
        self.begun = True
        self.running.add(self)
        try:
            if self.wanted():
                self.process = subprocess.Popen(self.argv, start_new_session=os.name == "posix", **self.options)
                try:
                    self.result = self.work(self)
                finally:
                    self.kill()
                    self.process.wait()
        except BaseException as exc:
            self.error = exc
        finally:
            self.running.discard(self)
            self.over = True
            self.done.release()

    def kill(self):
        try:
            if os.name == "posix":
                os.killpg(self.process.pid, signal.SIGKILL)
            elif self.process.poll() is None:
                self.process.kill()
        except ProcessLookupError:
            pass

    def wait(self, timeout, step):
        """Call step(seconds) until it returns without a timeout. False when the time is up or nobody waits any more."""
        self.left = False
        deadline = time.monotonic() + timeout
        while self.wanted():
            left = deadline - time.monotonic()
            try:
                step(max(0, min(0.25, left)))
                return True
            except subprocess.TimeoutExpired:
                if left <= 0.25 and time.monotonic() >= deadline:
                    return False
        self.left = True
        return False

    def run(self, beat=None):
        """Start it, wait for it and return what its work returned. beat is called about once a second meanwhile."""
        try:
            _thread.start_new_thread(self.own, ())
            told = time.monotonic()
            while not self.over:
                self.done.acquire(timeout=0.2)
                checkpoint()
                if beat and not self.over and time.monotonic() - told >= 1:
                    told = time.monotonic()
                    beat()
        finally:
            self.end()
        if self.error is not None:
            raise self.error
        if self.left:
            raise KeyboardInterrupt  # This process is ending. What the program showed is no result.
        return self.result

    def end(self):
        self.cancelled = True  # Before anything else. An owner that has not begun starts nothing any more.
        while self.begun and not self.over:
            self.done.acquire(timeout=0.2)

    @classmethod
    def end_all(cls):
        """This process ends: its programs end first."""
        left = list(cls.running)
        for program in left:
            program.cancelled = True
        deadline = time.monotonic() + 5
        while any(not program.over for program in left) and time.monotonic() < deadline:
            time.sleep(0.02)


atexit.register(_Program.end_all)


def capture_check(argv, cwd, timeout, env, progress=None, errors_only=False):
    """Drain the complete combined check stream up to the evidence limit; stop on overflow.

    progress, when given, is called about once a second with what the check has printed so far.
    errors_only: read the error stream alone, where unittest reports, and drop what is printed.
    """
    streams = (dict(stdout=subprocess.DEVNULL, stderr=subprocess.PIPE) if errors_only else
               dict(stdout=subprocess.PIPE, stderr=subprocess.STDOUT))
    data = bytearray()
    errors, stopped = [], []

    def work(program):
        proc = program.process

        def collect():
            try:
                with proc.stderr if errors_only else proc.stdout as stream:
                    while len(data) <= CHECK_OUTPUT_BYTES:
                        chunk = stream.read1(min(65536, CHECK_OUTPUT_BYTES + 1 - len(data)))  # As it is printed.
                        if not chunk:
                            return
                        data.extend(chunk)
                    errors.append(f"Check output exceeded {CHECK_OUTPUT_BYTES} bytes; verification evidence is incomplete.")
                    stopped.append("output")
            except OSError:
                errors.append("The complete check output could not be read.")
                stopped.append("output")
            program.kill()

        reader = threading.Thread(target=collect, daemon=True)
        reader.start()
        try:
            if not program.wait(timeout, lambda left: proc.wait(timeout=left)):
                errors.append(f"Timed out after {timeout} seconds")
                stopped.append("timeout")
        finally:
            program.kill()
            proc.wait()
            reader.join(timeout=2)
        return proc.returncode, not reader.is_alive()

    code, complete = _Program(work, argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL, **streams).run(
        progress and (lambda: progress(bytes(data))))
    if not complete or errors:
        return Result(None, "", errors[0] if errors else "Incomplete check output.", tuple(argv),
                      stopped=stopped[0] if stopped else "output",
                      partial=bytes(data[:CHECK_OUTPUT_BYTES]).decode("utf-8", "replace"))
    try:
        report = data.decode("utf-8")
    except UnicodeDecodeError:
        return Result(None, "", "The check did not produce complete UTF-8 text.", tuple(argv),
                      stopped="output")
    return Result(code, report, executed_argv=tuple(argv), output_complete=True)


def capture(argv, cwd, timeout, env, *, input_text=None, limit=12000):
    """Spool input and output to disk and tear down a POSIX process group on exit."""
    def work(program):
        if program.wait(timeout, lambda left: program.process.wait(timeout=left)):
            return program.process.returncode, ""
        return None, f"Timed out after {timeout} seconds"

    # From a file, a program can read its input whenever it is ready, and nobody has to stay to hand it over.
    with tempfile.TemporaryFile() as output, tempfile.TemporaryFile() if input_text is not None else nullcontext() as given:
        if given:
            given.write(input_text.encode("utf-8"))
            given.seek(0)
        code, error = _Program(work, argv, cwd=cwd, env=env, stdout=output, stderr=subprocess.STDOUT,
                               stdin=given or subprocess.DEVNULL).run()
        size = output.seek(0, os.SEEK_END)
        output.seek(max(0, size - limit))
        report = output.read().decode("utf-8", errors="replace")
        if size > limit:
            # Discard the partial first line so it cannot become a false evidence marker.
            report = "[earlier output omitted]\n" + report.partition("\n")[2]
        return Result(None if error else code, report, error, tuple(argv), output_complete=size <= limit and not error)


def check_program(check):
    """The program LocalRunner starts for check, resolved on this host: (path, "") or (None, why it cannot).

    An absolute path is returned as configured; whether it exists is for the caller to ask.
    """
    executable = sys.executable if check.argv[0] == "{python}" else check.argv[0]
    if not Path(executable).is_absolute() and ("/" in executable or "\\" in executable):
        return None, "Use a PATH executable or an absolute tool path"
    executable = executable if Path(executable).is_absolute() else shutil.which(executable)
    if not executable or Path(executable).suffix.lower() in (".bat", ".cmd"):
        return None, "Executable missing or requires a shell wrapper"
    return executable, ""


class LocalRunner:
    """Run operator-selected tests from a throwaway export of a trusted checkout."""

    @staticmethod
    def environment(scratch):
        # Keep tool discovery and platform basics. Work adapters own any extra credentials.
        inherited = {"PATH", "PATHEXT", "SYSTEMROOT", "WINDIR", "COMSPEC", "LANG", "LC_ALL"}
        env = {key: value for key, value in os.environ.items() if key.upper() in inherited}
        env.update(
            PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1", HOME=scratch, USERPROFILE=scratch,
            TMPDIR=scratch, TMP=scratch, TEMP=scratch,
        )
        return env

    def collect(self, check, cwd, plan, progress=None):
        """(what this check's discovery collects in cwd, "") or (None, why not). Its own interpreter lists the tests;
        none is run, so the list claims nothing about any of them."""
        with tempfile.TemporaryDirectory(prefix="rockflow-test-", dir=cwd.parent) as scratch:
            executable, refused = check_program(check)
            if refused:
                return None, refused
            manifest, receipt = Path(scratch) / "plan.json", Path(scratch) / "collected.json"
            manifest.write_text(json.dumps(plan), encoding="utf-8")
            driver = Path(__file__).resolve().with_name("unittest_collector.py")
            try:
                result = capture_check((str(Path(executable).absolute()), str(driver), str(manifest), str(receipt)),
                                       cwd, check.timeout, self.environment(scratch), progress)
                if result.code == 0 and receipt.stat().st_size <= 16 * CHECK_OUTPUT_BYTES:
                    return json.loads(receipt.read_text(encoding="utf-8")), ""
            except (OSError, ValueError) as exc:
                return None, str(exc)
            return None, (result.error or result.output[-600:]).strip() or "The collector reported nothing."

    def fingerprint(self, check):
        """What this check runs with, apart from the project: its program, the variables it is given and, for a Python
        program, every importable installed file. "complete" is False when part of that cannot be told."""
        executable, refused = check_program(check)
        if refused or not Path(executable).is_file():
            return dict(program=refused or str(executable), complete=False)
        found = dict(program=str(Path(executable).absolute()), variables={
            key: value for key, value in self.environment("").items() if value}, complete=True)
        if not re.fullmatch(r"python[0-9.]*(?:\.exe)?", Path(executable).name, re.I):
            with open(executable, "rb") as stream:
                return dict(found, file=sha256(stream.read()).hexdigest())
        with tempfile.TemporaryDirectory(prefix="rockflow-environment-") as folder:
            empty = Path(folder) / "empty"
            empty.mkdir()
            listed, error = self.collect(check, empty, dict(start=None, environment=True))
        return dict(found, **listed["environment"]) if listed else dict(found, complete=False, error=error[:300])

    def run(self, check, cwd, *, observe=None, progress=None, apart=False):
        """apart: a unittest run whose printed text is kept out of the lines that report its results."""
        with tempfile.TemporaryDirectory(prefix="rockflow-test-", dir=cwd.parent) as scratch:
            env = self.environment(scratch)
            argv = tuple(sys.executable if arg == "{python}" else arg for arg in check.argv)
            if apart and not {"-b", "--buffer"} & set(argv):
                argv += ("-b",)
            # Resolve bare executables on the host, before entering the candidate directory.
            executable, refused = check_program(check)
            if refused:
                return Result(None, "", refused)
            try:
                command = (str(Path(executable).absolute()), *argv[1:])
                if not observe:
                    return capture_check(command, cwd, check.timeout, env, progress, errors_only=apart)
                if (check.argv[1:4] != ("-m", "unittest", "discover") or not check.always or not check.baseline
                        or check.kind != "behavioral" or check.visibility != "visible" or not _python_module(argv, "unittest")):
                    return Result(None, "", "Call observations need the project's mandatory visible unittest discovery.")
                manifest, receipt = Path(scratch) / "calls.json", Path(scratch) / "observed.json"
                manifest.write_text(json.dumps(observe), encoding="utf-8")
                driver = Path(__file__).resolve().with_name("unittest_observer.py")
                result = capture_check((command[0], str(driver), str(manifest), str(receipt), *command[3:]),
                                       cwd, check.timeout, env)
                if not result.output_complete or result.code not in (0, 1):
                    return result
                with receipt.open("rb") as stream:
                    raw = stream.read(128 * 1024 + 1)
                if len(raw) > 128 * 1024:
                    return replace(result, error="Call observations exceeded the evidence limit.")
                observations = json.loads(raw)
                if not isinstance(observations, dict) or not set(observations) <= observe["tests"].keys():
                    return replace(result, error="The configured comparison did not return the expected observations.")
                for row in observations.values():
                    if (not isinstance(row, dict) or set(row) != {"operation", "input", "actual", "expected"}
                            or any(type(value) is not str or len(value) > 512 for value in row.values())):
                        return replace(result, error="A call observation was incomplete.")
                return replace(result, call_observations=observations)
            except OSError as exc:
                return Result(None, "", str(exc))
