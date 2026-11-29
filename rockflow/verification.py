"""Compare identifiable unittest cases on two isolated Git trees."""
import ast
from dataclasses import replace
from fnmatch import fnmatch
from pathlib import PurePosixPath
import re

from .core import _UNITTEST_SUMMARY, Stop, _python_module


def test_module(path):
    name = PurePosixPath(path).name
    return name.endswith(".py") and (name.startswith("test_") or name.endswith("_test.py"))


def methods(repo, tree, path):
    source = repo.git("cat-file", "blob", tree + ":" + path, max_stdout=300001)
    if len(source) > 300000:
        raise ValueError("Test module too large")
    result = {}
    for cls in ast.parse(source).body:
        if isinstance(cls, ast.ClassDef):
            for fn in cls.body:
                if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)) and fn.name.startswith("test"):
                    result[(cls.name, fn.name)] = ast.dump(fn)
    return result


def changed_cases(repo, base, tree, paths):
    existing = repo.entries(base)
    cases = {}
    for path in paths:
        if not test_module(path):
            continue
        try:
            old = methods(repo, base, path) if path in existing else {}
            new = methods(repo, tree, path)
        except (SyntaxError, UnicodeError, ValueError, RecursionError):
            continue
        for (cls, name), body in new.items():
            if old.get((cls, name)) != body:
                cases[f"{path}::{cls}.{name}"] = (path, cls, name)
    return cases


_DESCRIPTION = re.compile(r"(\w+) \(([\w.]+)\)")
_STATUS = re.compile(r"ok|FAIL|ERROR|skipped(?: .*)?|expected failure|unexpected success")
# unittest lists every failing test and subtest after a 70-character separator.
_REPORT = re.compile(r"^={70}\r?\n(FAIL|ERROR): (\w+) \(([\w.]+)\)", re.M)


def _test_id(name, owner):
    # Python 3.11 added the method name to the parenthesized owner.
    return owner if owner.endswith("." + name) else owner + "." + name


def test_outcomes(output):
    """Aggregate unittest results per test method from verbose lines and the failure listing.

    A test whose failures all occur in subTest blocks never receives a status line, and
    Python 3.9 continues the next test on that unfinished line. The failure listing names
    each failing test and subtest on every supported version, so failures and errors are
    counted from it. ERROR outranks FAIL; conflicting or repeated reports are ambiguous.
    """
    lines, reports = {}, {}
    pending, docstring = None, False
    for line in output.splitlines():
        segments = line.split(" ... ")
        resumed = docstring
        if docstring:
            # The previous description's docstring opens this line; its separator follows.
            docstring = False
            segments = segments[1:]
        else:
            pending = None
        for index, segment in enumerate(segments):
            last = index == len(segments) - 1
            description = _DESCRIPTION.fullmatch(segment)
            if description:
                pending, docstring = _test_id(*description.groups()), last
            elif pending and last and (index or resumed) and _STATUS.fullmatch(segment):
                lines.setdefault(pending, []).append(segment)
                pending = None
            else:
                pending = None
    for kind, name, owner in _REPORT.findall(output):
        counts = reports.setdefault(_test_id(name, owner), {"FAIL": 0, "ERROR": 0})
        counts[kind] += 1
    results = {}
    for key in set(lines) | set(reports):
        statuses, counts = lines.get(key, []), reports.get(key, {"FAIL": 0, "ERROR": 0})
        if counts["ERROR"] or "ERROR" in statuses:
            status = "ERROR"
        elif len(statuses) > 1:
            status = "ambiguous"
        elif counts["FAIL"] or statuses == ["FAIL"]:
            status = "FAIL" if statuses in ([], ["FAIL"]) else "ambiguous"
        else:
            status = statuses[0]
        failures = max(counts["FAIL"], 1) if status == "FAIL" else counts["FAIL"]
        results[key] = {"status": status, "failures": failures, "errors": counts["ERROR"]}
    return results


def outcomes(result):
    return {key: value["status"] for key, value in test_outcomes(result["output"]).items()}


def errors_attributed(output, results):
    """True when the listing attributes every error the summary counts and no extra failures.

    unittest prints errors before failures, so a truncated head loses error reports first.
    Without full attribution a reported failure may hide an error in the same test.
    """
    summary = None
    for summary in _UNITTEST_SUMMARY.finditer(output):
        pass
    if summary is None:
        return False
    counts = {name: int(value) for name, value in re.findall(r"(?:^|, )(failures|errors)=([0-9]+)", summary[3] or "")}
    reported = {kind: sum(item[kind] for item in results.values()) for kind in ("failures", "errors")}
    return reported["errors"] == counts.get("errors", 0) and reported["failures"] <= counts.get("failures", 0)


_FLAGS = ("-v", "--verbose", "-q", "--quiet", "-f", "--failfast", "-b", "--buffer")


def _discovery(argv):
    """Parse ordinary relative discovery arguments; unfamiliar commands stay operator-owned."""
    if not _python_module(argv, "unittest") or "discover" not in argv:
        return None
    index = argv.index("discover")
    found = {"prefix": tuple(argv[:index + 1]), "start": ".", "top": None, "pattern": "test*.py", "options": ()}
    args = iter(argv[index + 1:])
    for arg in args:
        if arg in _FLAGS:
            if arg in ("-f", "--failfast", "-b", "--buffer"):
                found["options"] += (arg,)
            continue
        if arg not in ("-p", "--pattern", "-s", "--start-directory", "-t", "--top-level-directory"):
            return None
        value = next(args, None)
        if value is None or value.startswith("-"):
            return None
        if arg in ("-p", "--pattern"):
            found["pattern"] = value
            continue
        path = PurePosixPath(value)
        if path.is_absolute() or ".." in path.parts or ":" in value or chr(92) in value:
            return None
        found["start" if arg in ("-s", "--start-directory") else "top"] = value
    return found


def discovery_root(argv):
    found = _discovery(argv)
    return None if found is None else PurePosixPath(found["top"] or found["start"])


def module_command(found, path):
    """Narrow a check's discovery to one changed module it would run, keeping its interpreter and options."""
    module = PurePosixPath(path)
    try:
        module.relative_to(found["start"])
        name = ".".join(module.relative_to(found["top"] or found["start"]).with_suffix("").parts)
    except ValueError:
        return None
    if not fnmatch(module.name, found["pattern"]):
        return None
    directories = ("-s", found["start"]) + (("-t", found["top"]) if found["top"] else ())
    return found["prefix"] + directories + found["options"] + ("-p", module.name.replace("[", "[[]"), "-v"), name


def _run_problem(before, after):
    for side, run, codes in (("baseline", before, (0, 1)), ("candidate", after, (0,))):
        # Evidence errors guard regression checks. A baseline whose changed tests all skip is still an observation.
        error = run["error"] if side == "candidate" or run["error"] != run.get("evidence_error") else ""
        if error:
            return f"{side} run error: {error[:300]}"
        if run["code"] not in codes:
            return f"{side} run did not complete" if run["code"] is None else f"{side} run exited {run['code']}"
        if not run["tests_run"]:
            return f"{side} run reported no tests"
    return ""


def compare_tests(engine, repo, record, tree, paths, checks, cases):
    report = {"status": "not_demonstrated", "comparisons": [], "fail_to_pass": [], "pass_on_both": []}
    if not cases:
        report["reason"] = "No identifiable new or modified unittest methods."
        return report
    baseline = record.state["base"]
    modules = sorted(path for path in paths if test_module(path))
    eligible = [(c, _discovery(c.argv)) for c in checks if c.kind == "behavioral" and c.visibility != "hidden"]
    eligible = [(check, found) for check, found in eligible if found is not None]
    if not eligible:
        report["reason"] = "No selected direct unittest discovery command with visible results."
        return report
    try:
        initializers = []
        existing = repo.entries(baseline)
        for path in paths:
            if path.endswith("/__init__.py") and path not in existing and any(
                    PurePosixPath(path).parent in PurePosixPath(m).parents for m in modules):
                # Import markers are needed by older unittest discovery. Never overlay package logic.
                raw = repo.git("cat-file", "blob", tree + ":" + path, max_stdout=4097)
                if len(raw) <= 4096 and all(not line.strip() or line.lstrip().startswith(b"#") for line in raw.splitlines()):
                    initializers.append(path)
        support = [p for p in paths if "tests" in PurePosixPath(p).parts[:-1]
                   and p not in modules and p not in initializers]
        if support:
            report["reason"] = "Changed test support would differ between environments: " + ", ".join(support)
            return report
        overlay = repo.overlay_tests(baseline, tree, modules + initializers, record.directory)
        application_changed = overlay != tree
    except (Stop, OSError) as exc:
        report["reason"] = f"Could not build isolated comparison: {exc}"
        return report
    baseline_import_error = unattributed = False
    incomplete, errored, compared = [], [], set()
    for check, found in eligible:
        for path in sorted({case[0] for case in cases.values()}):
            command = module_command(found, path)
            if command is None:
                continue
            argv, module = command
            compared.add(path)
            # Identical narrowed discovery on both trees keeps output proportional to the changed tests.
            narrowed = replace(check, argv=argv)
            before = engine._run_check(repo, record, overlay, narrowed)
            after = engine._run_check(repo, record, tree, narrowed)
            comparison = {"check": check.name, "module": path, "baseline_with_tests": before,
                          "candidate": after, "cases": {}}
            report["comparisons"].append(comparison)
            problem = _run_problem(before, after)
            if problem:
                incomplete.append(f"{check.name} on {path}: {problem}")
                continue
            previous, current = test_outcomes(before["output"]), test_outcomes(after["output"])
            if "Failed to import test module" in before["output"]:
                baseline_import_error = True
            attributed = errors_attributed(before["output"], previous)
            for label, (case_path, cls, method) in sorted(cases.items()):
                if case_path != path:
                    continue
                key = f"{module}.{cls}.{method}"
                was = previous.get(key, {"status": "not_reported", "failures": 0})
                now = current.get(key, {"status": "not_reported"})["status"]
                comparison["cases"][label] = {"baseline": was["status"], "candidate": now}
                if was["status"] == "FAIL":
                    comparison["cases"][label]["baseline_failures"] = was["failures"]
                if now != "ok":
                    continue
                if was["status"] == "FAIL" and not attributed:
                    unattributed = True
                elif application_changed and was["status"] == "FAIL" and before["code"] == 1:
                    report["fail_to_pass"].append(label)
                elif was["status"] == "ok":
                    report["pass_on_both"].append(label)
                elif was["status"] == "ERROR":
                    errored.append(label)
    for field in ("fail_to_pass", "pass_on_both"):
        report[field] = sorted(set(report[field]))
    uncompared = sorted({case[0] for case in cases.values()} - compared)
    if incomplete:
        report["incomplete"] = incomplete
    if uncompared:
        report["not_discovered"] = uncompared
    if report["fail_to_pass"]:
        report["status"] = "demonstrated"
    elif incomplete:
        report["reason"] = "Paired test runs did not produce usable evidence: " + "; ".join(incomplete)
    elif baseline_import_error:
        report["reason"] = ("Baseline discovery could not import a test module. Exercise an existing public "
                            "entry point and isolate imports of candidate-only APIs in separate tests.")
    elif unattributed:
        report["reason"] = ("Baseline output did not attribute every reported error to a test, so assertion "
                            "failures could not be separated from errors. Split the changed tests into smaller modules.")
    elif errored:
        report["reason"] = ("Changed tests raised errors on the baseline instead of failing an assertion: "
                            + ", ".join(sorted(set(errored))) + ". Exercise behavior that exists on both versions.")
    elif uncompared and not compared:
        report["reason"] = "No selected unittest discovery runs the changed test modules: " + ", ".join(uncompared)
    else:
        report["reason"] = "No changed test was observed failing on the baseline and passing on the candidate."
    return report


def proof_summary(report):
    summary = {k: v for k, v in report.items() if k != "comparisons"}
    runs = [{"check": item["check"], "module": item.get("module"),
             "baseline": {k: item["baseline_with_tests"][k] for k in ("code", "tests_run")},
             "candidate": {k: item["candidate"][k] for k in ("code", "tests_run")},
             "cases": item.get("cases", {})} for item in report.get("comparisons", [])]
    if runs:
        summary["runs"] = runs
    return summary
