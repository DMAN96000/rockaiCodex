"""What a configured check collects: read from its command and the tracked files, and named after it ran.

Reading a command certifies nothing. It says where unittest discovery would look, which tracked test files it
would not reach, and what to correct. Only a run shows what was collected, and classify() names what a run showed.
"""
from fnmatch import fnmatch
from pathlib import PurePosixPath
import re

from .verification import _discovery, discovered_module, measures_inventory, test_module

# What one run of a check showed. Only the first two are evidence that its tests pass.
RESULTS = {
    "passed": "Passed",
    "passed_with_skips": "Passed, with skipped tests",
    "all_skipped": "Every test was skipped",
    "no_tests": "No tests were collected",
    "import_failure": "A test module could not be imported",
    "failed": "Failed",
    "timed_out": "Timed out",
    "incomplete_output": "The output was cut short",
    "incomplete_collection": "The collected tests could not all be identified",
    "inventory_unavailable": "Exited successfully without reporting any test",
    "not_started": "Could not run",
}
VERIFIED = ("passed", "passed_with_skips")
_LOADER = re.compile(r"unittest\.loader\.(?:_FailedTest|ModuleImportFailure|LoadTestsFailure)\.")


def unloaded(name):
    """Whether unittest reported this in place of a module it could not load."""
    return bool(_LOADER.match(name))


def classify(check, result, outcome):
    """The one key of RESULTS that names this run. outcome is the engine's row for it, result the runner's own."""
    if outcome["code"] is None:
        if result.stopped == "timeout" or outcome["error"].startswith("Timed out"):
            return "timed_out"
        return "incomplete_output" if result.stopped == "output" else "not_started"
    if check.kind != "behavioral":
        return "failed" if outcome["code"] or outcome["error"] else "passed"
    if any(unloaded(name) for name in outcome.get("unittest_outcomes", ())) or (
            outcome["code"] and "ImportError: Start directory is not importable" in result.output):
        return "import_failure"
    if outcome["tests_run"] == 0:
        return "all_skipped" if outcome["tests_skipped"] else "no_tests"  # A class can be skipped before it counts any.
    if measures_inventory(check) and not outcome.get("inventory_complete"):
        return "incomplete_collection" if result.output_complete else "incomplete_output"
    if outcome["code"] == 0 and outcome["tests_run"] and outcome["tests_skipped"] == outcome["tests_run"]:
        return "all_skipped"
    if outcome["code"] or outcome["error"]:
        return "failed"
    if outcome["tests_run"] is None:
        return "inventory_unavailable"
    return "passed_with_skips" if outcome["tests_skipped"] else "passed"


def check_time(row):
    """How long a check ran, against its own limit. Empty for records that kept neither."""
    if type(row.get("elapsed_seconds")) not in (int, float) or not row.get("timeout"):
        return ""
    return f"{row['elapsed_seconds']:g} s of {row['timeout']} s allowed"


def _reach(start, top, pattern, files):
    """The files unittest's own rules reach from start: matching names there and in packages below it."""
    packages = {str(PurePosixPath(p).parent) for p in files if PurePosixPath(p).name == "__init__.py"}
    root = PurePosixPath(start)
    if top is not None and PurePosixPath(top) != root and str(root) not in packages:
        return []
    found = []
    for name in files:
        path = PurePosixPath(name)
        try:
            inner = path.relative_to(root)
        except ValueError:
            continue
        folders = [root.joinpath(*inner.parts[:n]) for n in range(1, len(inner.parts))]
        if (fnmatch(path.name, pattern) and re.fullmatch(r"[_a-z]\w*\.py", path.name, re.I)
                and all(str(folder) in packages for folder in folders)):
            found.append(name)
    return sorted(found)


def test_files(files, *patterns):
    """Tracked Python files named like a test, by convention or by a discovery pattern in use."""
    patterns = [p for p in patterns if p.strip("*") not in ("", ".py")]  # "*.py" names every file, not the tests.
    return sorted(p for p in files if test_module(p) or p.endswith(".py") and any(
        fnmatch(PurePosixPath(p).name, pattern) for pattern in patterns))


def best_start(files, pattern="test*.py", preferred="."):
    """Where plain discovery reaches the most test files. preferred wins a tie, then the shallowest directory.

    The start directory is part of every test's name, so a start that already reaches as much is never exchanged.
    """
    named, tests = set(test_files(files)), set(test_files(files, pattern))
    starts = {"."} | {str(parent) for p in tests for parent in PurePosixPath(p).parents}
    found = {start: tests.intersection(_reach(start, None, pattern, files)) for start in starts}
    # Names like testing.py match the pattern too. They decide only between starts that reach as many named tests.
    return min(starts, key=lambda s: (-len(found[s] & named), -len(found[s]), s != preferred, len(PurePosixPath(s).parts), s)
               ) if any(found.values()) else None


def alternatives(argv, files):
    """Other (start, pattern) pairs that could collect the project's tests, each reaching files no earlier one does.

    The configured pattern comes first, then the two conventional ones. Only a run says whether one collects anything.
    """
    command = _discovery(argv)
    if command is None:
        return []
    seen, found, own = set(), [], (str(PurePosixPath(command["start"])), command["pattern"])
    for pattern in dict.fromkeys((command["pattern"], "test*.py", "*_test.py")):
        tests = test_files(files, pattern)
        near = tests + [p for p in files if PurePosixPath(p).name == "__init__.py"]
        reach = {start: set(_reach(start, None, pattern, near)).intersection(tests)
                 for start in {str(parent) for p in tests for parent in PurePosixPath(p).parents}}
        while True:
            left = [start for start in reach if reach[start] - seen and ((start, pattern) != own or command["top"])]
            if not left:
                break
            start = min(left, key=lambda s: (-len(reach[s] - seen), len(PurePosixPath(s).parts), s))
            seen |= reach[start]
            found.append((start, pattern))
    return found


def discovery(argv, files):
    """How a unittest discovery command would look at these tracked files, or None for any other command.

    reached and unreached are the tracked test files. A project's own load_tests can change what runs: only a run
    settles it.
    """
    command = _discovery(argv)
    if command is None:
        return None
    files = sorted(files)
    start, top, pattern = command["start"], command["top"], command["pattern"]
    directories = {str(parent) for p in files for parent in PurePosixPath(p).parents}
    if start.strip(".") and "." in start and "/" not in start and start not in directories:
        return None  # A dotted package name. It is imported, so the files alone do not say what it finds.
    packages = {str(PurePosixPath(p).parent) for p in files if PurePosixPath(p).name == "__init__.py"}
    collected = _reach(start, top, pattern, files)
    tests = test_files(files, pattern)
    unreached = [p for p in tests if p not in collected]
    warnings = []
    if str(PurePosixPath(start)) not in directories:
        warnings.append(f"There is no tracked directory {start}.")
    elif top is not None and PurePosixPath(top) != PurePosixPath(start) and str(PurePosixPath(start)) not in packages:
        warnings.append(f"{start} has no __init__.py, so unittest cannot start there with the top-level directory {top}.")
    elif not collected:
        inside = [p for p in tests if _below(p, start)]
        if not any(fnmatch(PurePosixPath(p).name, pattern) for p in inside or tests):
            warnings.append(f"No tracked file matches the pattern {pattern}.")
    closed = sorted({folder for p in unreached if _below(p, start) and fnmatch(PurePosixPath(p).name, pattern)
                     for folder in [_closed(p, start, packages)] if folder})
    if closed:
        warnings.append(", ".join(closed[:6]) + (" has" if len(closed) == 1 else " have")
                        + f" no __init__.py, so discovery from {start} does not enter "
                        + ("it." if len(closed) == 1 else "them."))
    best = best_start(files, pattern)
    better = best if best is not None and best != str(PurePosixPath(start)) and len(
        set(_reach(best, None, pattern, files)).intersection(tests)) > len(set(collected).intersection(tests)) else None
    return dict(start=start, top=top, pattern=pattern, reached=[p for p in tests if p in collected],
                unreached=unreached, warnings=warnings, suggested_start=better)


def _below(path, start):
    try:
        PurePosixPath(path).relative_to(start)
    except ValueError:
        return False
    return True


def _closed(path, start, packages):
    """The first directory on the way from start to path that unittest does not enter, or ""."""
    folder = PurePosixPath(start)
    for part in PurePosixPath(path).relative_to(start).parts[:-1]:
        folder = folder / part
        if str(folder) not in packages:
            return str(folder)
    return ""


def describe(argv, files):
    """The preview line for a discovery command, or "" for any other command."""
    found = discovery(argv, files)
    if found is None:
        return ""
    total = len(found["reached"]) + len(found["unreached"])
    line = f"starts in {found['start']}, pattern {found['pattern']}" + (
        f", top-level directory {found['top']}" if found["top"] else "") + (
        f"; reaches {len(found['reached'])} of {total} test files." if total else "; no test files are tracked yet.")
    if found["unreached"] and found["reached"]:
        line += " Not reached: " + ", ".join(found["unreached"][:6]) + (
            f" and {len(found['unreached']) - 6} more." if len(found["unreached"]) > 6 else ".")
    line += "".join(" " + warning for warning in found["warnings"])
    if found["suggested_start"]:
        line += f" Starting with -s {found['suggested_start']} would reach more."
    return line + " Nothing has run: only a run shows what is collected."


CLAIMS = {
    "full": "Unittest discovery ran tests from every tracked file named like a test (test_*.py, *_test.py or the "
            "configured pattern), and each collected test is accounted for.",
    "partial": "Unittest discovery ran and each collected test is accounted for, but no test ran from some tracked test "
               "files, so this does not show that the whole suite passes.",
    "focused": "Only selected tests ran. That is useful feedback, but it does not show that the whole suite passes.",
    "exit_status": "The check reported a successful exit and no tests, so it does not show that a suite passes.",
    "none": "No check showed passing tests.",
}


def coverage(checks, rows, files, first_suite=()):
    """What these results allow anyone to say about the project's suite: a claim of CLAIMS, never more.

    Only a mandatory check that ran unittest discovery and accounted for every test can support a claim about the
    suite, and only for the files whose tests it reported: a file can be reached and still contribute none. A check that
    failed or did not complete supports nothing.
    """
    rows = {row["name"]: row for row in rows}
    failed = [c.name for c in checks if c.kind == "behavioral" and c.always and c.name in rows and (
        rows[c.name]["code"] != 0 or rows[c.name]["error"]
        or rows[c.name].get("result") in ("incomplete_collection", "incomplete_output"))]
    ran = [(c, rows[c.name]) for c in checks if c.kind == "behavioral" and not c.ui_probe and c.name in rows
           and rows[c.name]["code"] == 0 and not rows[c.name]["error"]
           and rows[c.name].get("result") not in ("incomplete_collection", "incomplete_output") and not failed]
    measured = [(c, row) for c, row in ran if measures_inventory(c) and row.get("inventory_complete")]
    unreached = []
    if measured:
        reached = set()
        tests = test_files(files, *(_discovery(check.argv)["pattern"] for check, _ in measured))
        for check, row in measured:
            for path in tests:
                module = discovered_module(check, path)
                if module and any(name.startswith(module + ".") for name in row.get("unittest_outcomes", ())):
                    reached.add(path)
        unreached = [p for p in tests if p not in reached]
        claim = "partial" if unreached else "full"
    elif any(row.get("tests_run") for _, row in ran):
        claim = "focused"
    else:
        claim = "exit_status" if ran else "none"
    statement = CLAIMS[claim] if not failed else (
        ", ".join(failed) + " did not pass, so nothing is claimed about the whole suite.")
    if unreached:
        statement += " No test ran from: " + ", ".join(unreached[:6]) + (
            f" and {len(unreached) - 6} more." if len(unreached) > 6 else ".")
    chosen = [row["coverage"] for _, row in ran if row.get("coverage")]
    if chosen and claim != "none":
        claim, statement = "focused", " ".join([CLAIMS["focused"], *chosen])
    if first_suite and claim != "none":
        statement += " The original collected no tests, so nothing here shows that the behavior it had before is kept."
    return dict(claim=claim, statement=statement, unreached=unreached[:200], checks=[c.name for c, _ in ran],
                first_suite=sorted(first_suite))
