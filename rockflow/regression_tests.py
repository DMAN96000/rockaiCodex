"""The regression test a new feature leaves behind, so that a later change cannot break it unseen.

A fix has always needed a test that fails before and passes after. A new feature did not: it could be ready without any
test. The planner and the implementer are now told to bring one, and are asked once more when they did not. The independent
review says what each test checks and whether it would notice the feature breaking. None of this stops a change: a
feature without a useful test stays ready as before, and one plain line says that nothing guards it.
"""
import ast
import re

from .core import Stop
from .page_changes import sort
from .verification import bounded_parse, discovered_module, measures_inventory, presentation_only, test_module

INSTRUCTIONS = (
    "This project keeps growing, and only its tests stop a later change from breaking an earlier one unseen. When this request adds or "
    "changes what the program does or how it handles data, bring its regression test with it, in the project's own suite. "
    "First look for a test that already checks the behavior: then add none and name it in the summary. {where} "
    "Use small made-up data and the public function or page a user reaches, replace anything that loads, saves or sends real data, and assert the "
    "result the request asks for with its literal value, so that the test fails when the feature is taken out or goes wrong. That the "
    "code runs or returns something is no assertion of it. Name the test after the behavior in plain words. A change of only how "
    "something looks, reads or is arranged needs none.")
OPEN = "Add test methods to an existing test file of the same area where test_evolution lists it. The others are read-only: then add"
CLOSED = "The existing test files are read-only here, so add"
WHERE = " one new file named after the area and the behavior, that the project's test discovery finds, and repeat no test that is there."
PLAN_AGAIN = (
    "This plan adds behavior and no test of it. Plan the smallest regression test of that behavior as regression_tests describes, and keep "
    "the rest of the plan. When a test already checks it, or none can be useful, return the plan as it was and say why in its summary.")
IMPLEMENT_AGAIN = (
    "This candidate adds behavior and no test of it. Add the smallest regression test of that behavior as regression_tests describes, "
    "and return only edits that create new unittest modules which the project's discovery finds. The rest of the candidate stays as it is. "
    "When a test already checks it, or none can be useful, return no edits and say why in the summary.")
REVIEW = (
    "These tests come with the change. Return regression_findings with one row per entry of tests, in the same order: "
    "{\"test\":\"copied\",\"checks\":\"one short sentence in the words of someone who uses the program: what goes wrong if this "
    "test fails\",\"guards\":true or false}. guards is true only when the test asserts the behavior the request asks for and "
    "would fail if that behavior were missing or plausibly wrong, not when it only shows that the code runs. guards false alone does not block.")
UNGUARDED = "This change brought no regression test of its own."
UNNOTICED = "Unless another test checks it, a later change could break it unnoticed."
WEAK = "The tests that came with this change would not notice if it broke, so a later change could break it unnoticed."


def instructions(opened):
    """opened: whether the project's settings let a change add to an existing test file."""
    return {"instructions": INSTRUCTIONS.format(where=(OPEN if opened else CLOSED) + WHERE)}


def near(repo, revision, paths, readable):
    """The existing test modules that name one of these program modules: where a test of them may be already.
    readable: whether the model may know of a file."""
    stems = sorted({path.rsplit("/", 1)[-1][:-3] for path in paths if path.endswith(".py") and not _test(path)} - {"__init__", "__main__"})
    if not stems:
        return []
    found = repo.names("grep", "-l", "-z", "-w", "-F", *(part for stem in stems for part in ("-e", stem)), revision, ok=(0, 1))
    names = [name.partition(":")[2] for name in found]
    return sorted(name for name in names if test_module(name) and readable(name))[:20]


def _test(path):
    return test_module(path) or "tests" in path.split("/")[:-1] or path.split("/")[-1] == "conftest.py"


def wanted(intent, paths, checks):
    """Whether a change of these files should bring a test. A fix has a stricter rule of its own, and a refactoring keeps what is there."""
    program = [path for path in paths if not _test(path)]
    return (intent not in ("fix", "refactor") and any(path.lower().endswith((".py", ".json", ".sql", ".csv")) for path in program)
            and not presentation_only(paths) and any(measures_inventory(check) and check.visibility == "visible" for check in checks))


def about_words(request):
    """Whether a request asks for words about the code. It decides only whether a plan is asked for a test, before there is a change to look at."""
    return bool(re.search(r"\b(?:docstrings?|comments? (?:that|which|to|about|in|for)|documentation|readme|type hints?)\b", request, re.I))


def without_effect(repo, base, tree, paths):
    """Whether the change alters only what a page shows, or only comments and docstrings."""
    return not sort(repo, base, tree, paths)["logic"] or all(_same_code(repo, base, tree, path) for path in paths)


def _same_code(repo, base, tree, path):
    if not path.endswith(".py") or any(path not in repo.entries(at) for at in (base, tree)):
        return False
    try:
        return len({_code(repo.git("cat-file", "blob", at + ":" + path, max_stdout=300001)) for at in (base, tree)}) == 1
    except (Stop, SyntaxError, ValueError, RecursionError, MemoryError):
        return False


def _code(source):
    module = bounded_parse(source)
    for node in ast.walk(module):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and ast.get_docstring(node, clean=False) is not None:
            node.body = node.body[1:]
    return ast.dump(module)


def usable(edits, there, checks, allowed):
    """Refuse a test written on request that could not count, before any of it is staged. Only new unittest modules may come this way."""
    for item in edits:
        path, new = (item.get("path"), item.get("new")) if isinstance(item, dict) else (None, None)
        if not isinstance(path, str) or not isinstance(new, str) or item.get("old") != "":
            raise Stop("Return only new test modules here: a path that does not exist yet, an empty old value and the whole text")
        if path in there or not test_module(path) or not allowed(path) or not any(
                measures_inventory(check) and _found(check, path, there) for check in checks):
            raise Stop(f"{path[:200]} is no new test module that the project's unittest discovery finds and this change may add")
        if not new.endswith("\n") or new.endswith("\n\n") or any(line != line.rstrip() for line in new.split("\n")):
            raise Stop(f"{path[:200]} has trailing blanks or no single line end at its end")
        try:
            module = bounded_parse(new)
        except (SyntaxError, ValueError, RecursionError, MemoryError) as exc:
            raise Stop(f"{path[:200]} is not Python that can be read") from exc
        if any(isinstance(node, (ast.Name, ast.Attribute)) and re.match(
                r"(?:skip|SkipTest|expectedFailure)", getattr(node, "id", "") or getattr(node, "attr", "")) for node in ast.walk(module)):
            raise Stop(f"{path[:200]} skips a test or expects it to fail, so it checks nothing")
        if not any(isinstance(node, ast.ClassDef) and any(getattr(base, "id", "") != "object" for base in node.bases) and any(
                isinstance(part, (ast.FunctionDef, ast.AsyncFunctionDef)) and part.name.startswith("test") for part in node.body) for node in module.body):
            raise Stop(f"{path[:200]} has no unittest test: write a method of a unittest.TestCase class")


def _found(check, path, there):
    """Whether this check's discovery reaches the file. It enters a folder below its start only when that is a package."""
    module = discovered_module(check, path)
    folders = path.split("/")[:-1]
    return bool(module) and all("/".join([*folders[:len(folders) - up], "__init__.py"]) in there for up in range(module.count(".")))


def read(rows, labels):
    """{test: (what it checks, whether it guards the change)}. What cannot be used is left out: this account never refuses a review."""
    found = {}
    for row in rows if isinstance(rows, list) else ():
        if isinstance(row, dict) and row.get("test") in labels and type(row.get("guards")) is bool and isinstance(row.get("checks"), str):
            found[row["test"]] = (" ".join(row["checks"].split())[:300], row["guards"])
    return found


def plain(label):
    """A test's own name as words: "path::Class.test_an_overdue_loan_is_listed" says "An overdue loan is listed"."""
    words = re.sub(r"^test_?", "", label.rsplit(".", 1)[-1]).replace("_", " ").strip()
    return words[:1].upper() + words[1:] or label


def account(labels, review, proof, due, why=""):
    """What the finished change says about its tests. due: it should have brought one. why: what the model said when it brought none."""
    found = read((review or {}).get("regression_findings"), labels)
    same = set(proof.get("pass_on_both") or ())
    rows = [dict(test=label, checks=(found.get(label) or ("",))[0] or plain(label),
                 guards=False if label in same else (found.get(label) or (None, None))[1]) for label in labels]
    result = dict(tests=rows, unguarded="", due=bool(due))
    if due and not rows:
        result["unguarded"] = UNGUARDED + (" The model says: " + why[:600] if why else " " + UNNOTICED)
    elif due and all(row["guards"] is False for row in rows):
        result["unguarded"] = WEAK
    return result
