"""How much of a project's unittest suite one change has to run, in which groups, and what an earlier run still shows.

Three things the project owner can configure on a mandatory unittest discovery check, and nobody else can choose:

- workers: test modules run in separate processes, several at a time, instead of one after another in one process.
- focused: areas of the project with the test modules that verify them. A change that stays inside an area, with every
  file that refers to it accounted for, runs those modules. Everything else runs the whole suite.
- reuse_baseline: a passing result of the original code is used again while nothing it depended on has changed.

Collecting tests is not running them. What was collected is kept apart from what ran, and a group result counts as a
complete check only when every collected test it stands for reported an outcome.
"""
import ast
from datetime import datetime
from fnmatch import fnmatch
from hashlib import sha256
import json
import os
from pathlib import PurePosixPath
import re
import shutil
import time

from .core import TEST_COUNTS, load, matches, now, save
from .verification import _discovery, module_command, test_module

# Changes here can affect any test, whatever an area says: dependencies, build and interpreter configuration.
EVERYWHERE = ("requirements*.txt", "constraints*.txt", "setup.py", "setup.cfg", "pyproject.toml", "tox.ini", "Pipfile*",
              "*.lock", "*.pth", "environment*.yml", "environment*.yaml", "Dockerfile*", "sitecustomize.py",
              "usercustomize.py", "conftest.py")
PROSE = (".md", ".rst", ".txt")  # A document that names a file does not depend on it, unless its examples can run.
SOURCE_LIMIT = 1500000
FILES_LIMIT = 5000
BASELINE_HOURS = 24  # A suite can depend on the date. An earlier result is not used past this age.
NO_PASS = "unittest produced no passing tests"


def full(reason):
    return dict(level="full", reason=reason)


def decide(check, paths, files, read, tracked_tests=()):
    """The coverage this check needs for a change of these paths. Focused only when every rule is met.

    files are the original's tracked files and read(path) returns the bytes of one. The decision uses the owner's
    configuration and the original's files alone; nothing a model wrote chooses it, except which files it changes.
    """
    if not check.focused:
        return full("")
    if not paths:
        return full("No changed file is known.")
    general = [p for p in paths if any(fnmatch(PurePosixPath(p).name, name) for name in EVERYWHERE)]
    if general:
        return full(f"{general[0]} can affect every test.")
    edited = [p for p in paths if p in files and (test_module(p) or p in tracked_tests)]
    if edited:
        return full(f"The existing test {edited[0]} changes.")
    command = _discovery(check.argv)
    added = [p for p in paths if p not in files and test_module(p) and module_command(command, p)]
    changed = [p for p in paths if p not in added]
    areas = [area for area in check.focused if any(matches(p, area.paths) for p in changed)]
    outside = [p for p in changed if not any(matches(p, area.paths) for area in areas)]
    if outside or not areas:
        return full(f"{outside[0]} is in no configured area." if outside else "Only new test modules are added.")
    modules = sorted({path for area in areas for path in area.tests})
    missing = [p for p in modules if p not in files or not module_command(command, p)]
    if missing:
        return full(f"{missing[0]}, named by an area, is not a test module this check collects.")
    problem = _unaccounted(changed, areas, modules, files, read)
    if problem:
        return full(problem)
    return dict(level="focused", areas=[area.name for area in areas], modules=sorted({*modules, *added}),
                reason="Every changed file is in " + " and ".join(area.name for area in areas)
                       + ", and every file that refers to one is accounted for.")


def _unaccounted(changed, areas, modules, files, read):
    """Why the areas do not account for everything that refers to the changed files, or "".

    Follows references through the areas' own paths and the test modules they run. Any other file that refers to one
    must be a file the owner listed as unaffected.
    """
    try:
        sources = _sources(files, read)
    except ValueError as exc:
        return str(exc)
    own = [pattern for area in areas for pattern in area.paths]
    unaffected = [pattern for area in areas for pattern in area.unaffected]
    pending, seen, left, named = list(changed), set(changed), set(), set()
    while pending:
        target = pending.pop()
        for path, by_name in _referring(target, sources):
            if path in seen:
                continue
            if path in modules or matches(path, own) and not test_module(path):
                seen.add(path)
                pending.append(path)
            elif not matches(path, unaffected):
                left.add(path)
                named.update([path] if by_name else [])
    if left and not named:
        return (f"{min(left)} loads modules by a name that cannot be read from it, so it can depend on the change. "
                "Its area can list it as unaffected.")
    if left:
        named = sorted(named) + sorted(left - named)
        return ("Files outside the area refer to the changed ones: " + ", ".join(named[:6])
                + (f" and {len(named) - 6} more" if len(named) > 6 else "") + ".")
    return ""


def _sources(files, read):
    """{path: (text, the modules it imports or None for a file that is not Python, whether it loads modules by a name
    that cannot be read)}. ValueError when one is unclear."""
    if len(files) > FILES_LIMIT:
        raise ValueError(f"The project has more than {FILES_LIMIT} files, so what depends on the change is not known.")
    found = {}
    for path in sorted(files):
        raw = read(path)
        if path.endswith(PROSE) and b">>>" not in raw:
            continue
        if not path.endswith(".py") and b"\0" in raw[:8000]:
            continue
        if len(raw) > SOURCE_LIMIT:
            raise ValueError(f"{path} is too large to see what it depends on.")
        text = raw.decode("utf-8", "replace")
        imports, unread = None, False
        if path.endswith(".py"):
            try:
                module = ast.parse(raw)
                imports, (unread, loaded) = _imports(path, module), _loads(module)
                text = _uncommented(text, module) + "".join(f'"{name}"\n' for name in loaded)
            except (SyntaxError, ValueError, RecursionError):
                raise ValueError(f"{path} cannot be read as Python, so what it depends on is not known.") from None
        found[path] = (text, imports, unread)
    return found


def _uncommented(text, module):
    """The text without its comment lines: they name other code and no program reads them. Everything else stays."""
    lines, strings = text.splitlines(), set()
    if len(lines) != text.count("\n") + (not text.endswith("\n")):
        return text  # Lines are counted differently here than by Python: leave it all.
    for node in ast.walk(module):
        if isinstance(node, (ast.Constant, ast.JoinedStr)) and node.end_lineno != node.lineno:
            strings.update(range(node.lineno, node.end_lineno + 1))
    return "\n".join("" if line.lstrip().startswith("#") and number not in strings else line
                     for number, line in enumerate(lines, 1)) + "\n"


# The standard ways to load a module by name or path, with how many of their arguments say which one.
LOADERS = {"import_module": 1, "__import__": 1, "run_module": 1, "run_path": 1, "resolve_name": 1, "find_spec": 1,
           "loadTestsFromName": 1, "loadTestsFromNames": 1, "spec_from_file_location": 2, "SourceFileLoader": 2}


def _loads(module):
    """(whether the file uses one of LOADERS with anything but a whole name written out, the names that are). The names
    are what Python makes of them: one written in pieces does not show in the text."""
    names = dict(LOADERS)
    for node in ast.walk(module):
        if isinstance(node, ast.ImportFrom):
            names.update({alias.asname: LOADERS[alias.name] for alias in node.names if alias.asname and alias.name in LOADERS})

    many = {"__import__"} | {alias.asname for node in ast.walk(module) if isinstance(node, ast.ImportFrom)
                             for alias in node.names if alias.name == "__import__"}

    def loader(node):
        return names.get(node.id) if isinstance(node, ast.Name) else LOADERS.get(node.attr) if isinstance(node, ast.Attribute) else None
    read, loaded = set(), []
    for node in ast.walk(module):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value in LOADERS:
            return True, loaded  # Fetched by its name, as with getattr.
        if isinstance(node, ast.Call) and loader(node.func):
            said = node.args[:loader(node.func)]
            # __import__ with more than a name can load parts of what it names.
            whole = not many & {getattr(node.func, "id", ""), getattr(node.func, "attr", "")} or len(node.args) == 1 and not node.keywords
            if whole and len(said) == loader(node.func) and all(isinstance(arg, ast.Constant) and isinstance(arg.value, str)
                                                      and not arg.value.startswith(".") for arg in said):
                read.add(node.func)
                loaded += [arg.value for arg in said]
    return any(loader(node) and node not in read for node in ast.walk(module)), loaded


def _imports(path, module):
    package = PurePosixPath(path).parent.parts
    names = set()
    for node in ast.walk(module):
        if isinstance(node, ast.Import):
            found = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            base = ".".join((*package[:max(0, len(package) - node.level + 1)], *([node.module] if node.module else ()))
                            ) if node.level else node.module
            found = [base] + [(base + "." if base else "") + alias.name for alias in node.names]
        else:
            continue
        for name in found:
            parts = name.split(".")
            names.update(".".join(parts[:n]) for n in range(1, len(parts) + 1))
    return names


def _referring(target, sources):
    """(file, True) for the files that import target or name it: by its path, its file name, its dotted name, or its last name where
    that can reach it. A search by text finds too many rather than too few. (file, False) for one that loads modules by a
    name that cannot be read there: it can be this one. A name put together for anything else, such as a command, is not found."""
    path = PurePosixPath(target)
    package = path.name == "__init__.py"
    parts = (path.parent if package else path.with_suffix("")).parts if path.suffix == ".py" else ()
    # The root the project imports from is not known, so any ending of the path counts.
    dotted = {".".join(parts[n:]) for n in range(len(parts))}
    above = {".".join(parts[n:-1]) for n in range(len(parts) - 1)}
    last = re.escape(parts[-1] if parts else path.stem)
    patterns = [re.escape(target)]
    if not package:
        patterns.append(rf"(?<![\w.-]){re.escape(path.name)}(?![\w-])")
        patterns.append(rf"""[/\\]{last}["']""")
    if len(parts) > 1:
        patterns.append(rf"(?<!\w){re.escape('.'.join(parts[-2:]))}(?!\w)")
    if parts:
        patterns.append(rf"""-m["',\s]+(?:[\w.]+\.)?{last}(?!\w)""")
        folder = path.parent.parent if package else path.parent
        if (folder / "__init__.py").as_posix() not in sources:  # Importable by its last name alone.
            patterns.append(rf"""["']{last}(?:\.\w+)*["']""")
    named, member = re.compile("|".join(patterns)), re.compile(rf"""\.{last}(?!\w)|["']{last}["']""")
    beside = (path.parent.parent if package else path.parent) / "__init__.py"
    word = parts[-1] if parts else path.stem  # Part of every pattern above, so most files need no search.
    for name, (text, imports, unread) in sources.items():
        if name == target:
            continue
        by_name = bool(imports is not None and dotted & imports or word in text and (named.search(text) or parts and (
            name == beside.as_posix() or imports is not None and above & imports) and member.search(text)))
        if by_name or unread:
            yield name, by_name


# ---------------------------------------------------------------------------------------------- collecting and grouping
def plan(check, files):
    """What the collector needs to list this check's tests, whole and for each test file by itself."""
    command = _discovery(check.argv)
    modules = {}
    for path in sorted(files):
        if path.endswith(".py") and module_command(command, path):
            modules[path] = module_command(command, path)[0][-2]
    return dict(start=command["start"], pattern=command["pattern"], top=command["top"], modules=modules)


def valid(value):
    """The collector's answer, or None for anything else."""
    def listed(names):
        return isinstance(names, list) and all(isinstance(name, str) for name in names)
    if (not isinstance(value, dict) or not listed(value.get("tests")) or not isinstance(value.get("modules"), dict)
            or not all(listed(names) for names in value["modules"].values())):
        return None
    return value


def divided(collected):
    """{test file: its tests} when running the files one by one collects exactly the whole suite, or None."""
    if collected is None:
        return None
    modules = {path: names for path, names in collected["modules"].items() if names}
    apart = [name for names in modules.values() for name in names]
    return modules if modules and len(apart) == len(set(apart)) and sorted(apart) == sorted(collected["tests"]) else None


def group_command(check, path):
    return module_command(_discovery(check.argv), path)[0]


def shown(rows, limit):
    """The groups' output within limit characters. Each group that did not pass gets an equal share of it, its end
    first, so no report pushes out another's. With none, the end of what the passing ones printed."""
    said = [(path, rows[path]["output"]) for path in sorted(rows) if rows[path]["output"]]
    wrong = [(path, text) for path, text in said if rows[path]["code"] != 0]
    if not wrong:
        return "\n".join(text for _, text in said)[-limit:]
    share = max(limit // len(wrong), 200)
    return "\n".join(f"[{path}]\n" + (text if len(text) <= share else "[earlier output omitted]\n" + text[-share:])
                     for path, text in wrong)


def merged(rows, expected, waiting):
    """One result for the groups of a check. rows: {test file: the engine's row for it}. expected: every test the
    groups stand for. waiting: test files whose group never ran.

    A test without an outcome of its own is an unexecuted test: the check is then incomplete, never passed.
    """
    rows = {path: rows[path] for path in sorted(rows)}
    values = list(rows.values())
    outcomes, repeated = {}, set()
    for row in values:
        repeated.update(outcomes.keys() & row["unittest_outcomes"].keys())
        outcomes.update(row["unittest_outcomes"])
    stopped = [row for row in values if row["code"] is None]
    codes = [row["code"] for row in values if row["code"]]
    result = dict(
        code=None if stopped or waiting else (1 if 1 in codes else codes[0]) if codes else 0,
        output="\n".join(row["output"] for row in sorted(values, key=lambda row: bool(row["code"])) if row["output"]),
        output_digest=sha256("".join(row["output_digest"] for row in values).encode("ascii")).hexdigest(),
        tests_run=None if stopped or waiting else sum(row["tests_run"] or 0 for row in values),
        tests_skipped=None if stopped or waiting else sum(row["tests_skipped"] or 0 for row in values),
        unittest_outcomes={} if stopped or waiting else outcomes,
        errors_attributed=all(row["errors_attributed"] for row in values),
        observed_failure_line=any(row["observed_failure_line"] for row in values),
        verification_evidence="unittest", evidence_error="")
    sites = {}
    for row in values:
        sites.update(row.get("assertion_sites") or {})
    if sites:
        result["assertion_sites"] = sites
    errors = [f"{path}: {row['error']}" for path, row in rows.items() if row["error"] and not (
        row["code"] == 0 and row["evidence_error"].startswith(NO_PASS))]
    if not errors and result["code"] == 0 and not any(row["status"] == "ok" for row in outcomes.values()):
        result["evidence_error"] = NO_PASS + ". Check skipped and expected-failure cases."
        errors.append(result["evidence_error"])
    unseen = sorted(set(expected) - outcomes.keys())
    complete = not (stopped or waiting or repeated or unseen) and all(row["inventory_complete"] for row in values)
    result["inventory_complete"] = complete
    if not complete and not (stopped or waiting):
        said = [row["inventory_diagnostic"] for row in values if row.get("inventory_diagnostic")]
        said += [f"{len(unseen)} collected tests reported no outcome: " + ", ".join(unseen[:8]) + "."] if unseen else []
        said += ["Reported by more than one test file: " + ", ".join(sorted(repeated)[:8]) + "."] if repeated else []
        result["inventory_diagnostic"] = " ".join(said)
    if complete:
        counted = [row["test_counts"] for row in values]
        result.update(count_source=values[0]["count_source"],
                      test_counts={key: sum(row.get(key, 0) for row in counted) for key in TEST_COUNTS})
    result["error"] = "; ".join(errors)
    return result


# ------------------------------------------------------------------------------- test files that finished before
def passed(row, expected):
    """Whether this row shows a completed, passing run of exactly these tests, each with an outcome a pass can have."""
    cases = row["unittest_outcomes"]
    return (row["code"] == 0 and row["inventory_complete"] is True and row["tests_run"] == len(cases)
            and cases.keys() == set(expected) and all(
                case["status"] in ("ok", "expected failure") or case["status"].startswith("skipped") for case in cases.values()))


def keep_file(stores, path, row):
    """Keep the row of a test file that finished and passed: alone in its process and its own checkout, it is complete
    evidence for that file on that tree, whatever becomes of the rest of its check. A failure is observed again."""
    if row["code"] != 0 or not row["inventory_complete"] or row["error"] and not row["evidence_error"].startswith(NO_PASS):
        return
    for folder, _, run in stores:
        try:
            if not folder.is_dir():
                folder.mkdir(mode=0o700, parents=True, exist_ok=True)
                for other in folder.parent.iterdir():  # Too old to be used: see finished.
                    if other.is_dir() and time.time() - other.stat().st_mtime > 2 * BASELINE_HOURS * 3600:
                        shutil.rmtree(other, ignore_errors=True)
            found = dict(version=2, key=folder.name, run=run, time=now(), module=path, row=json.loads(json.dumps(row)))
            save(folder / (sha256(path.encode("utf-8")).hexdigest() + ".json"), dict(found, digest=record_digest(found)))
        except OSError:
            continue  # Another task removed an old folder first, or the disk is full. Not kept: the file runs again.


def finished(stores, groups, limit):
    """{test file: its kept row} for the files of groups that passed before with exactly the tests expected now."""
    rows = {}
    for folder, usable, _ in stores:
        for path in groups.keys() - rows.keys() if usable else ():
            try:
                kept = load(folder / (sha256(path.encode("utf-8")).hexdigest() + ".json"))
                age = datetime.fromisoformat(now()) - datetime.fromisoformat(kept["time"])
                row = kept["row"]
                if ((kept["version"], kept["key"], kept["module"]) == (2, folder.name, path)
                        and kept["digest"] == record_digest(kept) and 0 <= age.total_seconds() <= BASELINE_HOURS * 3600
                        and row["elapsed_seconds"] <= limit and passed(row, groups[path])):
                    rows[path] = dict(row, kept_from=dict(run=kept["run"], time=kept["time"]))
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                continue  # Missing or damaged: the file runs.
    return rows


# ----------------------------------------------------------------------------------------------- an earlier baseline
def _sha(path):
    digest = sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def programs(names):
    """[name, resolved path, content digest] of each external program the owner says the tests use, or None."""
    found = []
    for name in names:
        path = shutil.which(name)
        if path is None:
            return None
        try:
            found.append([name, os.path.realpath(path), _sha(os.path.realpath(path))])
        except OSError:
            return None
    return found


def harness(folder):
    """The digest of RockFlow's own modules: another build may run or read a check differently."""
    digest = sha256()
    for path in sorted(folder.glob("*.py")):
        digest.update(path.name.encode() + b"\0" + path.read_bytes() + b"\0")
    return digest.hexdigest()


def record_digest(record):
    return sha256(json.dumps({key: value for key, value in record.items() if key != "digest"}, sort_keys=True,
                             ensure_ascii=True).encode("ascii")).hexdigest()
