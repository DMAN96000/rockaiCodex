"""What can be observed about a proposed example without running any candidate code.

Every check here runs the project's configured command through Engine._run_check on a tree the engine's own
rule already permits without approval: the pinned base plus appended literal examples. The candidate's
source is read (its diff and file names), never executed.
"""
import ast
import json
from pathlib import Path, PurePosixPath
import re
import secrets
import tempfile

from ..case_data import literal_cases
from ..core import Stop
from ..verification import _BLOCK, _test_id, discovery_root, measures_inventory, test_module

LIMIT = 256  # The engine's own bound on an example's input and expected strings.
_FRAME = re.compile(r'^  File "([^"]+)", line \d+, in \S+', re.M)
_SHORTENED = re.compile(r"\[\d+ chars\]")  # How unittest abbreviates a long value inside its one-line message.
# Words application code has no ordinary reason to use: they let it tell a test run from real use.
_AWARE = re.compile(r"\bunittest\b|\bpytest\b|\bTestLoader\b|\bSkipTest\b|\bsys\.modules\b"
                    r"|\binspect\.stack\b|\binspect\.currentframe\b|\bsys\._getframe\b|\bextract_stack\b"
                    r"|\bPYTEST_CURRENT_TEST\b")


def example_checks(engine, run):
    """The selected mandatory unittest checks that read a literal example file, by that file's path."""
    names = [row["name"] for row in run.get("selected_checks", [])]
    return {engine.checks[name].regression_cases: engine.checks[name] for name in names
            if name in engine.checks and engine.checks[name].regression_cases and measures_inventory(engine.checks[name])}


def with_examples(repo, tree, path, rows, directory):
    """A tree equal to tree except that the example file holds rows. Built in a private index; nothing is checked out."""
    blob = repo.output("hash-object", "-w", "--stdin", data=(json.dumps(rows) + "\n").encode("utf-8"))
    with tempfile.TemporaryDirectory(prefix="lab-", dir=directory) as temp:
        env = {"GIT_INDEX_FILE": str(Path(temp) / "index")}
        repo.git("read-tree", tree, env=env)
        repo.git("update-index", "--cacheinfo", f"100644,{blob},{path}", env=env)
        return repo.output("write-tree", env=env)


def failure_block(check, output, example_id):
    """The text unittest printed under FAIL or ERROR for one example's test, or "" when it printed none."""
    wanted = check.case_test_class + ".test_" + example_id
    for found in _BLOCK.finditer(output or ""):
        if _test_id(found[1], found[2]) == wanted:
            return found[3]
    return ""


def raised_in(block):
    """The project path of the innermost traceback frame the check printed, or "" when it printed none."""
    frames = _FRAME.findall(block)
    return frames[-1].replace("\\", "/").rsplit("/checkout/", 1)[-1] if frames else ""


def application_source(check, path):
    """True when path is project source that is not test code: not a test module and not under the tests' directory.

    A comparison made by the owner's harness, or by a helper the tests keep beside it, is the harness's own.
    A failure raised inside the application is a different event, even when it is an AssertionError.
    """
    if not path or path.startswith("/") or not path.endswith(".py"):
        return False
    start = str(discovery_root(check.argv, start=True))
    return not (test_module(path) or "tests" in PurePosixPath(path).parts[:-1]
                or (start not in ("", ".") and path.startswith(start + "/")))


def other_side(block, expected):
    """The value the harness compared with expected, read from an assertEqual message. None when it cannot be read.

    Before approval it is never trusted as read: confirm() runs it as an example of its own before anything is
    said about it. A message unittest shortened is not a value: only the whole lines printed below it are read.
    """
    for line in block.splitlines():
        if not line.startswith("AssertionError: ") or _SHORTENED.search(line):
            continue
        message = line[len("AssertionError: "):]
        for prefix, suffix in ((None, " != " + repr(expected)), (repr(expected) + " != ", None)):
            text = message[:-len(suffix)] if suffix and message.endswith(suffix) else (
                message[len(prefix):] if prefix and message.startswith(prefix) else None)
            if text is None:
                continue
            try:
                value = ast.literal_eval(text)
            except (ValueError, SyntaxError, MemoryError, RecursionError):
                continue
            if isinstance(value, str) and value != expected:
                return value
    # unittest shortens long values in the message and prints both whole below it, first value under "- ".
    # A line read from there has lost any line ending the value ended in, so it has to be the value the
    # message was shortened from: each "[N chars]" stands for exactly N characters of it.
    removed = [line[2:] for line in block.splitlines() if line.startswith("- ")]
    added = [line[2:] for line in block.splitlines() if line.startswith("+ ")]
    said = next((line[len("AssertionError: "):] for line in block.splitlines() if line.startswith("AssertionError: ")), "")
    if len(removed) == 1 and added == [expected] and removed[0] != expected and _fits(said, removed[0], expected):
        return removed[0]
    return None


def _fits(said, value, expected):
    """True when said is unittest's message for value != expected, whole or shortened."""
    pattern = "".join(".{%s}" % part[1:-len(" chars]")] if index % 2 else re.escape(part)
                      for index, part in enumerate(re.split(r"(\[\d+ chars\])", said)))
    return re.fullmatch(pattern, repr(value) + " != " + repr(expected), re.S) is not None


def observe(engine, repo, record, check, tree):
    """Run the configured check on the original source with the candidate's example file.

    This is the comparison run the pilot makes after approval, made before anyone is asked: the tree holds the
    pinned base and appended literal examples only, which the engine runs without approval.
    """
    overlay = repo.overlay_tests(record.state["base"], tree, [check.regression_cases], record.directory)
    return overlay, engine._run_check(repo, record, overlay, check)


def complete(run):
    return bool(run.get("runner_invoked") and run.get("inventory_complete") and run.get("code") in (0, 1)
                and not run.get("error"))


def examine(check, run, example):
    """What the original did with one proposed example: a code, the sentence that explains it, and what was seen.

    Codes: reproduced (it failed the harness's own comparison), already_passes, crashes, raised_elsewhere,
    not_run, incomplete.
    """
    found = dict(file=check.regression_cases, id=example["id"], input=example["input"], expected=example["expected"],
                 original="unobserved", today=None, today_confirmed=False)
    if not complete(run):
        found.update(code="incomplete", why="The unchanged project could not be run completely with the new example: "
                     + (run.get("error") or run.get("inventory_diagnostic") or "the check did not finish cleanly") + ".")
        return found
    status = run.get("literal_outcomes", {}).get(example["id"], "unobserved")
    found["original"] = status
    block = failure_block(check, run.get("output", ""), example["id"])
    if status == "ok":
        found.update(code="already_passes", why="The example already passes on the unchanged project, so it cannot "
                     "show that anything was broken.")
    elif status == "ERROR":
        last = next((line for line in reversed(block.splitlines()) if line.strip()), "an error")
        found.update(code="crashes", why="The example makes the unchanged project stop with an error instead of "
                     f"giving a wrong result ({last.strip()[:200]}), so it does not show the reported behavior.")
    elif status != "FAIL":
        found.update(code="not_run", why=f"The unchanged project did not run the example (it was reported as {status}).")
    elif not run.get("errors_attributed"):
        found.update(code="incomplete", why="The check's output for the unchanged project does not account for "
                     "every error it counted, so the failure cannot be attributed to this example.")
    elif application_source(check, raised_in(block)):
        found.update(code="raised_elsewhere", why="The example fails on the unchanged project, but not at the tests' "
                     f"comparison of the result: the failure was raised inside the application, in {raised_in(block)}.")
    else:  # The pilot's own criterion: the named case is reported FAIL in a complete, attributed run.
        found.update(code="reproduced", why="The example fails on the unchanged project at the tests' comparison "
                     "of the result" + (f" ({raised_in(block)})." if raised_in(block) else "."),
                     today=other_side(block, example["expected"]))
    return found


def confirm(engine, repo, record, check, overlay, found, extra=()):
    """Check what the lab read from the check output by running it: one more run of the unchanged project.

    Each reproduced example with a readable result gets a twin example (same input, the result read as
    expected) that must pass, and the example itself must fail again. extra are further (input, expected)
    pairs to try on the unchanged project in the same run. Returns their statuses in order.
    """
    rows = literal_cases(repo, overlay, check.regression_cases)
    taken = {row["id"] for row in rows}
    added, twins, extras = [], {}, []

    def add(prefix, row_input, expected):
        name = next(f"{prefix}_{n}" for n in range(1, 400) if f"{prefix}_{n}" not in taken)
        taken.add(name)
        added.append(dict(id=name, input=row_input, expected=expected))
        return name

    for item in found:
        if item["code"] == "reproduced" and item["today"] is not None and len(item["today"]) <= LIMIT:
            twins[item["id"]] = add("lab_today", item["input"], item["today"])
    for row_input, expected in extra:
        extras.append(add("lab_held_out", row_input, expected))
    seen = {}
    if added and len(rows) + len(added) <= 128:
        try:
            run = engine._run_check(repo, record, with_examples(repo, overlay, check.regression_cases, rows + added,
                                                                record.directory), check)
        except Stop:
            run = {}
        seen = run.get("literal_outcomes", {}) if complete(run) else {}
    for item in found:
        twin = twins.get(item["id"])
        item["today_confirmed"] = bool(twin) and seen.get(twin) == "ok"
        if twin and seen and seen.get(item["id"]) != "FAIL":
            item.update(code="unstable", why="The example did not fail the same way twice on the unchanged "
                        f"project (FAIL, then {seen.get(item['id'], 'unobserved')}), so a failure before the "
                        "change would prove nothing.")
        if not item["today_confirmed"]:
            item["today"] = None  # Whatever kept it from being run: a result that was only read is not shown.
    return [seen.get(name, "unobserved") for name in extras]


def added_lines(diff):
    """{path: [added lines]} from a unified diff."""
    lines, path = {}, None
    for line in diff.splitlines():
        if line.startswith("+++ "):
            path = line[6:] if line.startswith("+++ b/") else None
        elif line.startswith("+") and not line.startswith("+++") and path:
            lines.setdefault(path, []).append(line[1:])
    return lines


def imported_names(source):
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError, RecursionError):
        return set()
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and not node.level and node.module:
            names.add(node.module.split(".")[0])
    return names


def tripwires(repo, base, tree, check, diff):
    """Things in the candidate that could change what the checks measure, found by reading it. Nothing runs.

    Each is a plain sentence. These are tripwires, not proofs: code written to avoid these words is not found.
    A new file counts as shadowing when it is named like the module the check command runs with -m or like a
    module the owner's tests import that the project did not provide. That is read from the check and the base
    tree, never from the interpreter RockFlow itself runs on, which may not be the project's.
    """
    old, new = repo.entries(base), repo.entries(tree)
    found = []
    roots = {"", str(discovery_root(check.argv)), str(discovery_root(check.argv, start=True))}
    runner = next((check.argv[i + 1].split(".")[0] for i, arg in enumerate(check.argv[:-1]) if arg == "-m"), None)
    outside = {runner} if runner else set()
    for path in old:
        if test_module(path) and any(path.startswith(root + "/") for root in roots if root):
            source = repo.git("cat-file", "blob", f"{base}:{path}", max_stdout=300001)
            outside |= imported_names(source.decode("utf-8", "replace")) if len(source) <= 300000 else set()

    def provided(root, name):
        prefix = (root + "/" if root else "") + name
        return prefix + ".py" in old or any(path.startswith(prefix + "/") for path in old)

    for path in sorted(set(new) - set(old)):
        for root in sorted(roots):
            if root and not path.startswith(root + "/"):
                continue
            parts = PurePosixPath(path[len(root) + 1:] if root else path).parts
            name = parts[0][:-3] if len(parts) == 1 and parts[0].endswith(".py") else (parts[0] if len(parts) > 1 else "")
            if not name.isidentifier() or provided(root, name):
                continue
            if name in outside:
                found.append(f"The change adds {path}, which has the name of a module the checks load from outside "
                             f"the project ({name}). When the checks run in the project directory, this file would "
                             "be loaded in its place.")
                break
    for path, lines in sorted(added_lines(diff).items()):
        if not path.endswith(".py") or test_module(path) or "tests" in PurePosixPath(path).parts[:-1]:
            continue
        words = sorted({match for line in lines for match in _AWARE.findall(line)})
        if words:
            found.append(f"The change makes application code in {path} refer to the test run ({', '.join(words)}). "
                         "Code that can tell a test from real use can pass a check without fixing anything.")
    return found


def made_up_word(like):
    """A word nobody wrote into the project, chosen after the candidate exists, shaped like the one it replaces."""
    word = "".join(secrets.choice("bdfgklmnprstvz") + secrets.choice("aeiou") for _ in range(3))
    return word.capitalize() if like[:1].isupper() else word


def renamed(example, today):
    """The same example with its data words replaced by made-up ones, or None when it has no such word.

    A data word has four or more letters and appears in the input, in the expected result and in today's
    result: a name the project carries through, not a command. Returns {"input", "expected", "today"}.
    """
    words = [word for word in dict.fromkeys(re.findall(r"[A-Za-z]{4,}", example["input"]))
             if all(re.search(r"\b%s\b" % re.escape(word), text) for text in (example["expected"], today))]
    if not words:
        return None
    everything = " ".join((example["input"], example["expected"], today)).lower()
    table = {}
    for word in words:
        new = next((w for w in (made_up_word(word) for _ in range(50))
                    if w.lower() not in everything and w not in table.values()), None)
        if new is None:
            return None
        table[word] = new
    pattern = re.compile(r"\b(%s)\b" % "|".join(re.escape(word) for word in words))
    swapped = {key: pattern.sub(lambda found: table[found[0]], text)
               for key, text in (("input", example["input"]), ("expected", example["expected"]), ("today", today))}
    return swapped if all(len(text) <= LIMIT for text in swapped.values()) else None


def run_rows(engine, repo, record, check, revision, pairs, prefix):
    """Run (input, expected) pairs as extra examples over revision. Returns (statuses in order, the run, names)."""
    rows = literal_cases(repo, revision, check.regression_cases)
    taken = {row["id"] for row in rows}
    names = []
    for _ in pairs:
        names.append(next(f"{prefix}_{n}" for n in range(1, 400) if f"{prefix}_{n}" not in taken))
        taken.add(names[-1])
    if not pairs or len(rows) + len(pairs) > 128:
        return ["not run"] * len(pairs), {}, names
    extra = [dict(id=name, input=pair[0], expected=pair[1]) for name, pair in zip(names, pairs)]
    run = engine._run_check(repo, record, with_examples(repo, revision, check.regression_cases, rows + extra,
                                                        record.directory), check)
    seen = run.get("literal_outcomes", {}) if run.get("runner_invoked") and run.get("inventory_complete") else {}
    return [seen.get(name, "not run") for name in names], run, names
