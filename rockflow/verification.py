"""Compare identifiable unittest cases on two isolated Git trees."""
import ast
from dataclasses import replace
from pathlib import PurePosixPath
import re

from .core import Stop, _python_module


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


def outcomes(result):
    statuses = {}
    # A verbose unittest description puts its optional docstring on a second line.
    description = r"^(\w+) \(([\w.]+)\)(?:[ \t]*\n(?!\w+ \()[^\n]+)?"
    outcome = r" \.\.\. (ok|FAIL|ERROR|skipped[^\n]*)$"
    for name, owner, status in re.findall(description + outcome, result["output"], re.M):
        key = owner if owner.endswith("." + name) else owner + "." + name
        statuses[key] = "ambiguous" if key in statuses else status
    return statuses


def discovery_root(argv):
    """Resolve ordinary relative discovery arguments; unfamiliar commands stay operator-owned."""
    if not _python_module(argv, "unittest") or "discover" not in argv:
        return None
    start, top = ".", None
    args = iter(argv[argv.index("discover") + 1:])
    for arg in args:
        if arg in ("-v", "--verbose", "-q", "--quiet", "-f", "--failfast", "-b", "--buffer"):
            continue
        if arg not in ("-p", "--pattern", "-s", "--start-directory", "-t", "--top-level-directory"):
            return None
        value = next(args, None)
        if value is None or value.startswith("-"):
            return None
        if arg in ("-p", "--pattern"):
            continue
        path = PurePosixPath(value)
        if path.is_absolute() or ".." in path.parts or ":" in value or chr(92) in value:
            return None
        if arg in ("-s", "--start-directory"):
            start = value
        else:
            top = value
    return PurePosixPath(top or start)


def compare_tests(engine, repo, record, tree, paths, checks, cases):
    report = {"status": "not_demonstrated", "comparisons": [], "fail_to_pass": [], "pass_on_both": []}
    if not cases:
        report["reason"] = "No identifiable new or modified unittest methods."
        return report
    baseline = record.state["base"]
    modules = sorted(path for path in paths if test_module(path))
    eligible = [c for c in checks if c.kind == "behavioral" and c.visibility != "hidden" and
                discovery_root(c.argv) is not None]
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
    baseline_import_error = False
    for check in eligible:
        verbose = replace(check, argv=tuple(a for a in check.argv if a not in ("-q", "--quiet")) + ("-v",))
        before = engine._run_check(repo, record, overlay, verbose)
        after = engine._run_check(repo, record, tree, verbose)
        report["comparisons"].append({"check": check.name, "baseline_with_tests": before, "candidate": after})
        if (before["error"] or before["code"] not in (0, 1) or after["error"] or after["code"] != 0
                or not before["tests_run"] or not after["tests_run"]):
            continue
        previous, current = outcomes(before), outcomes(after)
        if "Failed to import test module" in before["output"]:
            baseline_import_error = True
        for label, (path, cls, method) in cases.items():
            try:
                relative = PurePosixPath(path).relative_to(discovery_root(check.argv))
            except ValueError:
                continue
            module = ".".join(relative.with_suffix("").parts)
            key = f"{module}.{cls}.{method}"
            if current.get(key) != "ok":
                continue
            if application_changed and previous.get(key) == "FAIL" and before["code"] == 1:
                report["fail_to_pass"].append(label)
            if previous.get(key) == "ok":
                report["pass_on_both"].append(label)
    for field in ("fail_to_pass", "pass_on_both"):
        report[field] = sorted(set(report[field]))
    if report["fail_to_pass"]:
        report["status"] = "demonstrated"
    elif baseline_import_error:
        report["reason"] = ("Baseline discovery could not import a test module. Exercise an existing public "
                            "entry point and isolate imports of candidate-only APIs in separate tests.")
    else:
        report["reason"] = "No changed test was observed failing on the baseline and passing on the candidate."
    return report


def proof_summary(report):
    return {k: v for k, v in report.items() if k != "comparisons"}
