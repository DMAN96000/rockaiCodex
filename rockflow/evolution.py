"""Changes to a project's existing unittest modules that a request legitimately needs.

The project owner names the modules in a check's project_tests. Nothing else opens one: a generated check lists every
test in its own protections and declares none, so being discovered by it never makes a file editable, and any other
check that protects, hides, probes with, runs or imports the file keeps it closed (see eligible).

Inside such a module only test methods may change, and only in ways that keep what they establish (see plan). What the
edit claims is then shown by running complete suites on isolated trees (see judge): the original and the revised tests,
each on the original and on the candidate code. The implementer's own test file is not enough for that: a first,
expected failure hides whatever the same test would have reported after it. So the engine also composes modules from
the original's text with one revised assertion at a time, and with all of them and nothing else. Only assertions the
inventory accepted are ever spliced in; no added statement, renamed test or new test module takes part.

Everything here reads Git blobs and recorded results. Only the engine runs a check, after the operator's ordinary
approval of the exact candidate tree.
"""
import ast
import builtins
from collections import namedtuple
from hashlib import sha256
import json
from pathlib import PurePosixPath
import re
import unittest

from .core import Stop, matches, object_keys, scoped, text
from .verification import (_BLOCK, _MISSING, _PRESERVE, _discovery, _test_id, assertion_values, bounded_parse, changed_baseline_assets,
                           discovered_module, measures_inventory, test_module)

VERSION = 1
STATUS = "evolution_demonstrated"
# Revised assertions of one test method: each is run alone on both versions, so they are bounded.
MAX_REVISIONS = 6
FINDING_FIELDS = ("test", "change", "relevant", "coverage_retained", "rejects_incorrect", "incorrect_implementation", "evidence")

PLAN_INSTRUCTIONS = (
    "The project owner allows these existing test modules to change when this request changes the behavior they assert. "
    "List such a module in the plan's paths when one of its assertions contradicts the request. Every other existing "
    "test, fixture, helper, probe and check stays read-only.")
EDIT_INSTRUCTIONS = (
    "In these existing test modules change only test methods. To revise an expectation, keep the assertion method and the "
    "tested expression and change only the literal expected value. You may add assertions at the end of the test, replace a weaker assertion "
    "with assertEqual on the same expression, rename a test without changing its body, or add test methods to an existing "
    "class. Do not change inputs, setup, imports, helpers, decorators or other statements; do not skip, weaken or remove "
    "a test. Put a new input in a new test method. Remove a test only when the request names the feature to remove and "
    "the test uses nothing else of the program, and runs without setup, teardown or a base class of its own. RockFlow compares the Git trees, runs the original and revised tests "
    "on both versions, each revised assertion on its own, and stops the candidate when any of this does not hold.")
REVIEW_INSTRUCTIONS = (
    "test_evolution.tests lists every substantive test change with what the isolated runs showed. Return test_findings "
    "with one row per entry, in the same order: {\"test\":\"copied\",\"change\":\"copied\",\"relevant\":true or false,"
    "\"coverage_retained\":true or false,\"rejects_incorrect\":true or false,\"incorrect_implementation\":\"a plausible "
    "wrong implementation this test would catch, or fails to catch\",\"evidence\":\"the exact assertion and why\"}. "
    "relevant: the request asks for the behavior this change asserts. coverage_retained: nothing the original test "
    "established is lost. rejects_incorrect: a plausible wrong implementation still fails it. Any false blocks.")

_RETIRE = re.compile(r"\b(?:remov\w*|retir\w*|delet\w*|drop(?:s|ped|ping)?|discontinu\w*)\b", re.I)
# Said outright. A softer cleanup word can be the name of the function a request is about, so it decides nothing here.
_PRESERVING = re.compile(r"\s*(?:please\s+)?refactor\b", re.I)
_EQUALITY = {"assertEqual", "assertEquals", "assertListEqual", "assertDictEqual", "assertTupleEqual", "assertSetEqual",
             "assertSequenceEqual", "assertMultiLineEqual", "assertCountEqual", "assertAlmostEqual"}
_OPPOSITE = {"assertTrue": "assertFalse", "assertFalse": "assertTrue", "assertNotIn": "assertIn",
             "assertIsNotNone": "assertIsNone"}
# What added test code may be made of. Anything not listed is refused: a line that yields, binds, imports, patches or
# branches can make an assertion beside it pass, or never run, whatever the program does.
_PLAIN = (ast.Constant, ast.Name, ast.Attribute, ast.Call, ast.keyword, ast.Starred, ast.BinOp, ast.UnaryOp, ast.BoolOp, ast.Compare,
          ast.List, ast.Tuple, ast.Dict, ast.Set, ast.Subscript, ast.Slice, ast.JoinedStr, ast.FormattedValue, ast.ListComp,
          ast.SetComp, ast.DictComp, ast.GeneratorExp, ast.comprehension, ast.Lambda, ast.arguments, ast.arg, ast.Await,
          ast.expr_context, ast.operator, ast.unaryop, ast.cmpop, ast.boolop)
_SKIPS = {"skip", "skipIf", "skipUnless", "skipTest", "SkipTest", "expectedFailure"}
_UNSAFE_NAMES = _SKIPS | {"setattr", "delattr", "getattr", "exec", "eval", "compile", "globals", "locals", "vars", "exit", "quit",
                          "super", "breakpoint", "patch"}
# Libraries that can put something in the place of a function for the rest of the suite, or end or skip it.
# Python's own functions that can reach the program or a file without naming it. So can its names with underscores.
_REACHING = {"eval", "exec", "compile", "open", "getattr", "setattr", "delattr", "globals", "locals", "vars"}
_STEPPING = {"next", "map", "filter"}  # They move an iterator on, or call what they are given.
_ADDING = {"append", "add", "extend", "insert", "update"}
# What makes an empty value, beside a class. And the classes whose values nothing fills afterwards.
_MAKING = {"list", "dict", "set", "tuple", "str", "int", "float", "bytes", "bytearray", "defaultdict", "deque", "timedelta"}
_COMPLETE = {"Path", "PurePath", "PurePosixPath", "Decimal", "Fraction", "UUID"}
# Libraries whose calls change what later code finds: files, settings, the next random number.
_ELSEWHERE = {"os", "sys", "shutil", "random", "locale", "signal", "tempfile", "socket", "decimal", "warnings"}
_HELPERS = {"unittest", "mock", "functools", "sys", "builtins", "importlib", "operator", "ctypes", "gc", "inspect", "atexit", "signal"}
_UNSAFE_ATTRIBUTES = _SKIPS | (_HELPERS - {"operator", "signal"}) | {"modules", "start", "update_wrapper", "wraps", "mro"}
# What a named tuple offers, although it starts with an underscore.
_PUBLIC = {"_asdict", "_replace", "_fields"}
_FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, default=str).encode("utf-8")).hexdigest()


# Eligibility: the one policy boundary. Planning, option targets, edits and the staged candidate all read this answer.

def _runs_everything(check):
    """The command starts a test runner without naming modules in a form _discovery reads, so it may run any test."""
    argv = list(check.argv)
    if _discovery(argv) is not None:
        return False
    runners = [i for i, arg in enumerate(argv) if PurePosixPath(arg).name in ("unittest", "pytest", "py.test", "nose2", "tox", "nox")]
    if not runners:
        return any(re.search(r"\b(?:unittest|pytest|tox|nox)\b", arg) for arg in argv)
    rest = argv[runners[0] + 1:]
    if PurePosixPath(argv[runners[0]]).name == "unittest":
        return "discover" in rest or all(arg.startswith("-") or before == "-k" for before, arg in zip(["", *rest], rest))
    return not any(".py" in arg and not arg.startswith("-") for arg in rest)


def _depends(check, path):
    return (_runs_everything(check) or matches(path, check.protected_paths) or check.regression_cases == path or path in dict(check.literal_choices)
            or (check.protect_baseline_tests and (test_module(path) or path.startswith("tests/")))
            or bool(changed_baseline_assets(check, {path}, [path])))


def _only_near(check, path):
    """A visible unittest discovery that depends on this file by its folder alone. Who imports it is asked apart (_imported)."""
    return (check.visibility == "visible" and _discovery(check.argv) is not None and not discovered_module(check, path)
            and not check.protect_baseline_tests and not matches(path, check.protected_paths)
            and check.regression_cases != path and path not in dict(check.literal_choices))


def _named_in(check, path):
    """The file is part of how a check runs: its harness, or a module its command names."""
    stem = PurePosixPath(path).stem
    word = re.compile(r"(?<!\w)" + re.escape(stem) + r"(?!\w)")
    if check.case_test_class and check.case_test_class.rpartition(".")[0].rpartition(".")[2] == stem:
        return True
    return _discovery(check.argv) is None and any(word.search(arg) for arg in check.argv)


def _imported(repo, revision, path, entries, checks):
    """Whether other tracked Python code, or a script a check runs, imports or loads this module: then it is a helper
    as well, whatever its name."""
    commands = [PurePosixPath(arg) for check in checks for arg in check.argv]
    stem = PurePosixPath(path).stem
    found = repo.git("grep", "-l", "-z", "-w", "-F", "-e", stem, revision, ok=(0, 1)).decode("utf-8", "replace")
    for name in found.split("\0"):
        other = name.partition(":")[2]
        if other == path or other not in entries:
            continue
        if not other.endswith(".py"):
            if any(str(arg) == other or arg.name == PurePosixPath(other).name for arg in commands):
                return True
            continue
        try:
            module = ast.parse(repo.git("cat-file", "blob", revision + ":" + other, max_stdout=2000001))
        except (SyntaxError, ValueError, RecursionError, MemoryError):
            return True
        prose = {id(node.value) for node in ast.walk(module) if isinstance(node, ast.Expr)}
        for node in ast.walk(module):
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [node.module or "", *(alias.name for alias in node.names)]
            elif isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in prose:
                # A name or a path handed to an import function, a test loader or a command.
                names = [re.sub(r"[^\w.]+", ".", word) for word in node.value[:2000].split()]
            else:
                continue
            if any(stem in value.split(".") for value in names):
                return True
    return False


def supporting(checks, path):
    """The checks that can show what a change to this test module does."""
    return [c for c in checks if measures_inventory(c) and c.baseline and c.visibility == "visible"
            and tuple(c.argv[1:4]) == ("-m", "unittest", "discover") and not c.ui_probe
            and discovered_module(c, path)]


def eligible(repo, revision, settings, hidden, opened=frozenset()):
    """The existing test modules a candidate may change, read from trusted configuration and one Git revision.

    Never from a request, a plan or a model. A file is open only when a mandatory, visible, baseline unittest
    discovery runs it and declares it in project_tests, and every other check that protects it or depends on it
    declares it too.

    opened: files the project owner said yes to in this run (rockflow.behaviors). That yes stands for project_tests, in
    the visible discovery checks that run the file. Any other check that protects or uses it keeps it closed. A visible
    discovery that neither runs nor protects it, and only stands for tests of the same folder, does not.
    """
    checks = settings.checks
    if not opened and not any(c.project_tests for c in checks):
        return frozenset()
    entries = repo.entries(revision)

    def declared(check, path):
        return matches(path, check.project_tests) or (path in opened and bool(supporting([check], path)))

    return frozenset(
        path for path, mode in entries.items()
        if (path in opened or any(c.project_tests for c in checks))
        and test_module(path) and mode == "100644" and scoped(path, settings.read) and scoped(path, settings.write)
        and path not in settings.local_read and not matches(path, hidden)
        and any(declared(c, path) for c in supporting(checks, path))
        and all(declared(c, path) or path in opened and _only_near(c, path) for c in checks if _depends(c, path))
        and not any(_named_in(c, path) for c in checks) and not _imported(repo, revision, path, entries, checks))


# The inventory: what changed between two exact blobs.

# One assertion that differs. kind is "revised" (another expected value), "strengthened" or "added". old and new are
# the statements that differ; the sites are the assertion statements a failure would be reported at.
Unit = namedtuple("Unit", "kind old new old_site new_site")
Module = namedtuple("Module", "source tree methods frame")


class Refused(Exception):
    """An edit to an existing test module outside what plan() supports, in words for the implementer."""


def _dump(node):
    return ast.dump(node, include_attributes=False)


def read_module(source):
    if b"\r" in source.replace(b"\r\n", b""):
        raise Refused("has line endings RockFlow cannot compare")
    source.decode("utf-8")
    tree = bounded_parse(source)
    methods, seen = {}, set()
    frame = ast.Module(body=[], type_ignores=[])
    for node in tree.body:
        if not isinstance(node, ast.ClassDef):
            frame.body.append(node)
            continue
        if node.name in seen:
            raise Refused(f"defines class {node.name} twice")
        seen.add(node.name)
        rest = []
        for item in node.body:
            if isinstance(item, _FUNCTIONS) and item.name.startswith("test"):
                if (node.name, item.name) in methods:
                    raise Refused(f"defines {node.name}.{item.name} twice, so only one of them runs")
                methods[(node.name, item.name)] = item
            else:
                rest.append(item)
        frame.body.append(ast.ClassDef(name=node.name, bases=node.bases, keywords=node.keywords, body=rest,
                                       decorator_list=node.decorator_list, type_params=getattr(node, "type_params", [])))
    return Module(source, tree, methods, [_dump(node) for node in frame.body])


def _written_tests_run(module):
    """Refuse a new module that puts something else in place of a test written in it."""
    classes = {node.name: node for node in module.tree.body if isinstance(node, ast.ClassDef)}
    inside = {part.id for node in classes.values() for item in node.body if not isinstance(item, (*_FUNCTIONS, ast.ClassDef))
              for part in ast.walk(item) if isinstance(part, ast.Name) and not isinstance(part.ctx, ast.Load)}
    replaced = inside.intersection(name for _, name in module.methods)

    def decides(name):
        return name.startswith(("test", "setUp", "tearDown", "asyncSetUp", "asyncTearDown", "__")) or name in ("run", "debug")

    for node in ast.walk(module.tree):
        if isinstance(node, ast.Attribute) and not isinstance(node.ctx, ast.Load) and (
                getattr(node.value, "id", None) in classes and decides(node.attr)):
            replaced.add(f"{node.value.id}.{node.attr}")
        elif isinstance(node, ast.Call) and getattr(node.func, "id", None) in ("setattr", "delattr") and node.args and (
                getattr(node.args[0], "id", None) in classes) and not (
                len(node.args) > 1 and isinstance(getattr(node.args[1], "value", None), str) and not decides(node.args[1].value)):
            replaced.add(node.args[0].id)
    if replaced:
        raise Refused(f"changes {sorted(replaced)[0]} after it is written, so another test may run than the one reviewed")


def _body(function):
    body = function.body
    if (body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant)
            and isinstance(body[0].value.value, str)):
        body = body[1:]
    return body


def _literal(node):
    try:
        ast.literal_eval(node)
        return True
    except (ValueError, TypeError, SyntaxError, RecursionError, MemoryError):
        return False


def assertion(statement):
    """(name, operands, everything else) of one assertion statement, or None."""
    if isinstance(statement, ast.Assert):
        test = statement.test
        if isinstance(test, ast.Compare) and len(test.ops) == 1 and isinstance(test.ops[0], ast.Eq):
            return "assert ==", [test.left, test.comparators[0]], [_dump(statement.msg) if statement.msg else ""]
        return "assert", [test], [_dump(statement.msg) if statement.msg else ""]
    call = statement.value if isinstance(statement, ast.Expr) else None
    if (isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute) and call.func.attr.startswith("assert")
            and isinstance(call.func.value, ast.Name) and call.func.value.id == "self"):
        single = call.func.attr in ("assertTrue", "assertFalse", "assertIsNone", "assertIsNotNone")
        count = 1 if single else 2
        return (call.func.attr, call.args[:count],
                [_dump(node) for node in call.args[count:]] + [str(k.arg) + _dump(k.value) for k in call.keywords])
    return None


def _raises(statement):
    """A block that asserts an exception, such as with self.assertRaises(ValueError):"""
    return (isinstance(statement, ast.With) and len(statement.items) == 1
            and bool(assertion(ast.Expr(value=statement.items[0].context_expr))))


def _subtest(statement):
    call = statement.items[0].context_expr
    return len(statement.items) == 1 and isinstance(call, ast.Call) and _dump(call.func) == _dump(
        ast.parse("self.subTest", mode="eval").body)


def _same(left, right):
    return [_dump(node) for node in left] == [_dump(node) for node in right]


def _operand(node):
    while isinstance(node, ast.UnaryOp):
        node = node.operand
    return [node]


def _compare(old, new):
    """"revised" or "strengthened" when one assertion replaces another without losing what it tests, else None."""
    a, b = assertion(old), assertion(new)
    if not a or not b or a[2] != b[2] or not a[1] or not b[1]:
        return None
    (name, before, _), (other, after, _) = a, b
    if name == other and len(before) == len(after) == 2:
        differs = [i for i in (0, 1) if _dump(before[i]) != _dump(after[i])]
        if len(differs) != 1:
            return None
        index = differs[0]
        if not (_literal(before[index]) and _literal(after[index])) or _literal(before[1 - index]):
            return None
        if name in _EQUALITY or name == "assert ==" or name == "assertIs":
            return "revised"
        if name == "assertIn" and index == 0:
            # A shorter part of a text is found in more texts.
            was, now = (ast.literal_eval(side[0]) for side in (before, after))
            if type(was) is type(now) and (not isinstance(was, (str, bytes)) or len(now) >= len(was)):
                return "revised"
        return None
    if (_OPPOSITE.get(name) == other and _same(before, after) and not all(_literal(n) for n in before)
            # The opposite of a comparison says only what the value is not.
            and not any(isinstance(part, (ast.Compare, ast.BoolOp)) for part in _operand(before[0]))):
        return "revised"
    if other == "assertEqual" and name not in _EQUALITY and len(after) == 2:
        fixed = [node for node in after if _literal(node)]
        tested = [node for node in after if not _literal(node)]
        if len(fixed) == len(tested) == 1:
            value, subject = ast.literal_eval(fixed[0]), _dump(tested[0])
            if name in ("assertTrue", "assert") and _dump(before[0]) == subject and value:
                return "strengthened"
            if name == "assertIsNotNone" and _dump(before[0]) == subject and value is not None:
                return "strengthened"
            if name == "assertIn" and len(before) == 2 and _dump(before[1]) == subject and _literal(before[0]):
                try:
                    return "strengthened" if ast.literal_eval(before[0]) in value else None
                except TypeError:
                    return None
    return None


def _used_once(function, name):
    """The one assertion that reads this local name as its expected value, when nothing else uses the name."""
    uses = [node for node in ast.walk(function) if isinstance(node, ast.Name) and node.id == name]
    if sum(isinstance(node.ctx, ast.Load) for node in uses) != 1 or len(uses) != 2:
        return None
    if any(node in uses for loop in ast.walk(function) if isinstance(loop, (ast.For, ast.AsyncFor, ast.While))
           for node in ast.walk(loop)):
        return None  # One failure in a loop hides the others.
    for statement in ast.walk(function):
        found = assertion(statement) if isinstance(statement, (ast.Expr, ast.Assert)) else None
        if found and (found[0] in _EQUALITY or found[0] == "assert ==") and len(found[1]) == 2:
            named = [isinstance(node, ast.Name) and node.id == name for node in found[1]]
            if sum(named) == 1 and not _literal(found[1][named.index(False)]):
                return statement
    return None


def _asserts_something(statement):
    found = assertion(statement)
    if found is None:
        return _raises(statement)
    return (not all(_literal(node) for node in found[1])
            and not (len(found[1]) == 2 and _dump(found[1][0]) == _dump(found[1][1])))


def _helpers(tree, known=None):
    """The names this module gives to a library that can replace a test's or the program's functions.

    What a function assigns counts for that function only: pass it as tree, with the module's own names as known.
    """
    found, local = set(known or ()), set()
    if known is None:
        local = {id(node) for outer in ast.walk(tree) if isinstance(outer, _FUNCTIONS) for node in ast.walk(outer)}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.update(alias.asname or alias.name.split(".")[0] for alias in node.names if alias.name.split(".")[0] in _HELPERS)
        elif isinstance(node, ast.ImportFrom) and (node.module or "").split(".")[0] in _HELPERS:
            found.update(alias.asname or alias.name for alias in node.names)
        elif isinstance(node, ast.Assign) and id(node) not in local and any(isinstance(part, ast.Name) and part.id in found for part in ast.walk(node.value)):
            found.update(part.id for target in node.targets for part in ast.walk(target)
                         if isinstance(part, ast.Name) and isinstance(part.ctx, ast.Store))
    return frozenset(found)


def _unsafe(node, helpers):
    """What an added expression does beyond calling the program and reading results, or empty.

    helpers: the module's own names for what _HELPERS lists (see _helpers).
    """
    called = {id(part.func) for part in ast.walk(node) if isinstance(part, ast.Call)}
    asked = {id(part.value) for part in ast.walk(node) if isinstance(part, ast.Attribute)}
    for part in ast.walk(node):
        if not isinstance(part, _PLAIN):
            return "uses " + type(part).__name__.lower()
        if isinstance(part, (ast.Attribute, ast.Subscript)) and not isinstance(part.ctx, ast.Load):
            return "stores into something other than a local name"
        name = part.id if isinstance(part, ast.Name) else part.attr if isinstance(part, ast.Attribute) else ""
        if ((name.startswith("_") and name not in _PUBLIC)
                or name in (_UNSAFE_ATTRIBUTES if isinstance(part, ast.Attribute) else _UNSAFE_NAMES | helpers)):
            return "uses " + name
        if isinstance(part, ast.Name) and part.id == "self" and id(part) not in asked:
            return "hands the test case on"
        if isinstance(part, ast.Attribute) and isinstance(part.value, ast.Name) and part.value.id == "self" and not (
                (part.attr.startswith("assert") and id(part) in called) or not hasattr(unittest.TestCase, part.attr)):
            return "uses self." + part.attr
    return ""


def _unsafe_statement(statement, helpers, nested=False):
    """Why this added statement is more than an assertion about the program, or empty.

    nested: it stands in a test method of its own, where it may also prepare a value, loop over written-out cases or
    group them in self.subTest.
    """
    if _raises(statement):
        if len(statement.body) != 1 or not isinstance(statement.body[0], ast.Expr) or assertion(statement.body[0]):
            return "expects an exception from more than one call"
        if statement.items[0].optional_vars and not nested:
            return "binds a name"
        return _unsafe(statement.items[0].context_expr, helpers) or _unsafe(statement.body[0].value, helpers)
    if assertion(statement):
        return _unsafe(statement.value if isinstance(statement, ast.Expr) else statement.test, helpers) or (
            _unsafe(statement.msg, helpers) if isinstance(statement, ast.Assert) and statement.msg else "")
    if not nested:
        return "is not an assertion"
    if isinstance(statement, ast.Expr):
        return _unsafe(statement.value, helpers)
    if isinstance(statement, ast.Assign):
        names = [name for target in statement.targets for name in (target.elts if isinstance(target, ast.Tuple) else [target])]
        if not all(isinstance(name, ast.Name) and name.id != "self" for name in names):
            return "stores into something other than a local name"
        return _unsafe(statement.value, helpers)
    if isinstance(statement, ast.With) and _subtest(statement) and not statement.items[0].optional_vars:
        call = statement.items[0].context_expr
        return next(filter(None, [*(_unsafe(a, helpers) for a in call.args), *(_unsafe(k.value, helpers) for k in call.keywords),
                                  *(_unsafe_statement(s, helpers, True) for s in statement.body)]), "")
    if isinstance(statement, ast.For) and not statement.orelse:
        if not (isinstance(statement.iter, (ast.List, ast.Tuple)) and statement.iter.elts):
            return "loops over something other than a written-out list"
        return next(filter(None, [_unsafe(statement.iter, helpers), _unsafe(statement.target, helpers),
                                  *(_unsafe_statement(s, helpers, True) for s in statement.body)]), "")
    return "uses " + type(statement).__name__.lower()


_KEPT, _REVISED, _ADDED, _LOST, _OTHER = 0, 1, 1, 100, 100


def _align(old, new, functions, helpers, loop=False, nested=False):
    """(cost, units, problems) of the cheapest way to read the new statements as the old ones, in order."""
    was, now = [_dump(node) for node in old], [_dump(node) for node in new]
    first = 0
    while first < min(len(old), len(new)) and was[first] == now[first]:
        first += 1
    last = 0
    # Only to keep a long test comparable: a repeated last statement may as well be the added one.
    while (len(old) - first - last) * (len(new) - first - last) > 2500 and last < min(len(old), len(new)) - first and was[-1 - last] == now[-1 - last]:
        last += 1
    end = len(new) - last
    old, was, new, now = old[first:len(old) - last], was[first:len(was) - last], new[first:end], now[first:end]
    if len(old) * len(new) > 2500:
        return _OTHER, [], ["changes too many statements at once to compare"]
    best, unsafe = {}, [None if nested else _unsafe_statement(statement, helpers) for statement in new]

    def match(i, j):
        a, b = old[i], new[j]
        if was[i] == now[j]:
            return _KEPT, [], []
        kind = _compare(a, b)
        if kind:
            problem = [f"revises the assertion on line {a.lineno} inside a loop, where one failure hides the others"] if loop else []
            return _REVISED, [Unit(kind, a, b, a, b)], problem
        if (isinstance(a, ast.Assign) and isinstance(b, ast.Assign) and len(a.targets) == 1 and isinstance(a.targets[0], ast.Name)
                and _same(a.targets, b.targets) and _literal(a.value) and _literal(b.value)):
            sites = [_used_once(function, a.targets[0].id) for function in functions]
            if all(sites) and not loop:
                return _REVISED, [Unit("revised", a, b, *sites)], []
        if type(a) is type(b) and isinstance(a, (ast.With, ast.AsyncWith, ast.For, ast.AsyncFor)) and not getattr(a, "orelse", None) \
                and not getattr(b, "orelse", None):
            headers = [[_dump(node) for name, value in ast.iter_fields(part) if name not in ("body", "orelse", "type_comment")
                        for node in (value if isinstance(value, list) else [value]) if node is not None] for part in (a, b)]
            if headers[0] == headers[1] and not _raises(a):
                return _align(a.body, b.body, functions, helpers, loop or not isinstance(a, (ast.With, ast.AsyncWith)), True)
        return None

    def solve(i, j):
        if (i, j) in best:
            return best[(i, j)]
        options = []
        if i == len(old) and j == len(new):
            options.append((0, [], []))
        if i < len(old) and j < len(new):
            step = match(i, j)
            if step:
                options.append((step, solve(i + 1, j + 1)))
        if j < len(new):
            statement = new[j]
            # Last in the method, it can change nothing that an assertion of the original reads.
            if unsafe[j] == "" and i == len(old) and not last:
                step = (_ADDED, [Unit("added", None, statement, None, statement)], [])
            else:
                step = (_OTHER, [], [f"adds or changes a statement on line {statement.lineno} that is not an assertion at the "
                                     "end of the test" + (f" ({unsafe[j]})" if unsafe[j] else "")])
            options.append((step, solve(i, j + 1)))
        if i < len(old):
            asserts = assertion(old[i]) or _raises(old[i])
            step = ((_LOST, [], [f"removes or weakens the assertion on line {old[i].lineno}"]) if asserts else
                    (_OTHER, [], [f"changes or removes the statement on line {old[i].lineno}"]))
            options.append((step, solve(i + 1, j)))
        joined = [o if isinstance(o[0], int) else (o[0][0] + o[1][0], o[0][1] + o[1][1], o[0][2] + o[1][2]) for o in options]
        best[(i, j)] = min(joined, key=lambda option: option[0])
        return best[(i, j)]

    return solve(0, 0)


def _signature(function):
    """Everything of a definition that is evaluated when the module is imported, decorators aside."""
    return [_dump(function.args), _dump(function.returns) if function.returns else "",
            [_dump(node) for node in getattr(function, "type_params", ())]]


def _changes(old, new, helpers=frozenset()):
    """(units, problems) between two versions of one test method, its name aside."""
    if type(old) is not type(new) or not _same(old.decorator_list, new.decorator_list):
        return [], ["changes a decorator, which can skip the test"]
    if _signature(old) != _signature(new):
        return [], ["changes the test's parameters or annotations"]
    _, units, problems = _align(_body(old), _body(new), (old, new), helpers)
    revised = [unit for unit in units if unit.kind == "revised"]
    if len(revised) > MAX_REVISIONS:
        problems = problems + [f"revises more than {MAX_REVISIONS} assertions in one test"]
    return units, problems


def _inherited(module, key):
    """The classes of this module that run the method: its own, and subclasses that do not define it again."""
    owner, method = key
    classes = {node.name: [base.id for base in node.bases if isinstance(base, ast.Name)]
               for node in module.tree.body if isinstance(node, ast.ClassDef)}
    found, grew = {owner}, True
    while grew:
        grew = False
        for name, bases in classes.items():
            if name not in found and (name, method) not in module.methods and found.intersection(bases):
                found.add(name)
                grew = True
    bases = {node.name: [getattr(base, "id", "") for base in node.bases] for node in module.tree.body if isinstance(node, ast.ClassDef)}

    def plain(name, seen=()):
        return name == "object" or (name in bases and name not in seen and all(plain(b, (*seen, name)) for b in bases[name]))

    # A plain mixin is collected only through the test cases that use it.
    return sorted(name for name in found if not plain(name)) or [owner]


def _segment(module, node):
    return (ast.get_source_segment(module.source.decode("utf-8"), node) or "").strip()


def _removed_names(repo, base, tree, paths, entries, now, *, callers=False):
    """(names, only): what the original's changed program files define at module level and the candidate defines or
    imports nowhere in them, as {(file, name)}, and whether removing definitions is all the candidate does to them.

    callers: also count statements that leave another function because they use something removed: they cannot stay.
    Then everything else that leaves must be one of the removed definitions, or an import nothing uses any more.
    """
    def names(module, imports=False):
        found = set()
        for node in module.body if not imports else ast.walk(module):
            if isinstance(node, _FUNCTIONS + (ast.ClassDef,)):
                found.add(node.name)
            elif isinstance(node, ast.Assign):
                found.update(target.id for target in node.targets if isinstance(target, ast.Name))
            elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
                found.add(node.target.id)
            elif imports and isinstance(node, (ast.Import, ast.ImportFrom)):
                found.update(alias.asname or alias.name for alias in node.names)
        return found

    def exported(statement):
        """The names __all__ lists, or None for another statement."""
        if (isinstance(statement, ast.Assign) and [getattr(t, "id", "") for t in statement.targets] == ["__all__"]
                and isinstance(statement.value, (ast.List, ast.Tuple)) and all(
                    isinstance(item, ast.Constant) and isinstance(item.value, str) for item in statement.value.elts)):
            return {item.value for item in statement.value.elts}
        return None

    def source(path, node):
        """What an import statement of this file imports from, dotted."""
        parts = PurePosixPath(path).parts[:-1]
        return ".".join([*(parts[:len(parts) - node.level + 1] if node.level else ()), *filter(None, [node.module])])

    def left_out(statement, local=frozenset(), new=None, filled=frozenset(), looped=False):
        """Whether a statement was about a removed definition only, so nothing but that leaves with it: it, or each
        statement in it, uses one, does nothing else (see alone), and assigns nothing the rest still reads.

        new: the function it left, None for a statement of the module or a class. filled: as in without_calls. looped:
        a loop around it leaves too, and what that loop filled or added up would stay empty. A return is never one: the
        caller would get None instead. What stays may go on with a value this statement changed in one case only: it has
        other content on every way (see _has_content), and what leaves is one line, text or number of its own.
        """
        if not callers or isinstance(statement, _FUNCTIONS + (ast.ClassDef,)):
            return False
        if new is not None and _stored(statement)[0] and any(isinstance(node, ast.Call) and getattr(
                node.func, "id", None) in ("locals", "vars", "eval") for node in ast.walk(new)):
            return False  # It reads every name.
        given, attributes = handed(statement, local)
        if attributes & here[3]:
            return False
        if new is not None:  # Whether the removed code was given an empty value to fill.
            given |= {value.id for node in ast.walk(new) if isinstance(node, ast.Assign) for target, value in _given(node)
                      if getattr(target, "id", None) in given and isinstance(value, ast.Name) and value.id in local}
            made = "shown" if isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Call) and not names_removed(
                statement.value.func, local) else True
            twice = {target.id for node in ast.walk(new) if isinstance(node, ast.Assign) and len(node.targets) > 1  # Two names for one.
                     for target, value in _given(node) if isinstance(target, ast.Name) and _empty(value, True)}
            if given & twice or "self" in given and "self" not in attributes and here[3] or any(
                    not _has_content(new, name, made) or _emptied(new, name) for name in given & _reads(new)):
                return False
        inner = [part for part in ast.iter_child_nodes(statement) if isinstance(part, (ast.stmt, ast.ExceptHandler))]
        if inner:
            looped = looped or isinstance(statement, (ast.For, ast.While))
            if not (isinstance(statement, (ast.If, ast.For, ast.While, ast.With))
                    and all(isinstance(part, ast.stmt) and left_out(part, local, new, filled, looped) for part in inner)):
                return False
            header = [part for part in ast.iter_child_nodes(statement) if not isinstance(part, ast.stmt)]
            targets = {name for part in header for name in _stored(part)[0]}
            if new is not None and _reads(ast.Module(body=header, type_ignores=[])) & _stored(statement)[0] & _reads(new):
                return False  # "if text is None: text = label(text)" gave it its value.
            return not targets & (_reads(new) if new else targets) and all(alone(part, local, True) for part in header)
        if not uses_removed(statement, local):
            return False
        if isinstance(statement, (ast.Import, ast.ImportFrom)):
            return True
        if any({here[1].get(name, name).split(".")[-1] for name in (getattr(part.func, "id", ""), getattr(part.func, "attr", ""))}
               & {"exit", "quit", "_exit", "abort"}
               for part in ast.walk(statement) if isinstance(part, ast.Call)):
            return False  # What follows would run.
        if isinstance(statement, ast.Expr):
            value = statement.value
            if (isinstance(value, ast.Call) and isinstance(value.func, ast.Attribute) and isinstance(value.func.value, ast.Name)
                    and value.func.value.id in filled and value.func.attr in _ADDING and not value.keywords):
                name = value.func.value.id
                many = looped or value.func.attr in ("extend", "update") or repeats(value)
                return not (name in _reads(new) and (many or not _has_content(new, name) or _by_position(new, name))) and all(
                    alone(part, local) for part in value.args)
            for part in ast.walk(value):
                root, called = part.func if isinstance(part, ast.Call) else None, ""
                while isinstance(root, ast.Attribute):
                    root, called = root.value, f".{root.attr}{called}"
                if isinstance(root, ast.Name) and root.id not in local:
                    called = here[1].get(root.id, "") + called
                    if called.split(".")[0] in _ELSEWHERE and not called.startswith(
                            ("os.path.", "sys.stdout.", "sys.stderr.", "warnings.warn")):
                        return False
            return alone(value, local)
        if not isinstance(statement, (ast.Assign, ast.AugAssign, ast.AnnAssign)) or new is None or statement.value is None:
            return False  # A name of the module that goes is a removed definition itself.
        to = statement.targets if isinstance(statement, ast.Assign) else [statement.target]
        if not all(isinstance(target, ast.Name) and target.id in local for target in to):
            return False
        # One step of a chain, "text = label(text)", may go although text is read afterwards: it had a value before. Only
        # the bare step, so that no conversion, filter or default around it goes too.
        targets = {target.id for target in to}
        before = _reads(statement.value) | (targets if isinstance(statement, ast.AugAssign) else set())
        still = targets & _reads(new)
        if not all(_has_content(new, name) for name in still):
            return False
        if still and isinstance(statement, ast.AugAssign):
            one = isinstance(statement.value, ast.List) and len(statement.value.elts) == 1 and not isinstance(
                statement.value.elts[0], ast.Starred)
            if (not isinstance(statement.op, ast.Add) or repeats(statement.value) or any(_by_position(new, name) for name in still)
                    or not one and any(_is_list(new, name) for name in still)):
                return False
        return (still <= before and not (still and looped) and alone(statement.value, local, own=frozenset(still))
                and (not still or isinstance(statement, ast.AugAssign) or bare(statement.value, local)))

    def repeats(code):
        """Whether this is a loop in one line, other than one that joins its items to one text."""
        joined = {id(item) for part in ast.walk(code) if isinstance(part, ast.Call) and getattr(part.func, "attr", "") == "join"
                  and isinstance(part.func.value, ast.Constant) for item in part.args}
        return any(isinstance(part, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)) and id(part) not in joined
                   for part in ast.walk(code))

    def handed(code, local):
        """The local names something removed is given as they are, or by a method or attribute of theirs, so that it can fill
        them; and those attributes and names of the module, with "self" among them if it is given no more than its attributes."""
        found, attributes, whole = set(), set(), False  # What a "with" is about can take what the code in it prints.
        for part in ast.walk(code):
            if isinstance(part, (ast.With, ast.AsyncWith)):
                found |= {name for item in part.items for name in _reads(item.context_expr) & local}
            waiting = [*part.args, *(word.value for word in part.keywords)] if isinstance(part, ast.Call) and names_removed(
                part.func, local) else []
            while waiting:
                item = waiting.pop()
                if isinstance(item, ast.Name) and item.id not in local:
                    attributes.add(item.id)
                elif isinstance(item, ast.Name):
                    found.add(item.id)
                    whole = whole or item.id == "self"
                elif isinstance(item, ast.Attribute):
                    attributes |= {step.attr for step in ast.walk(item) if isinstance(step, ast.Attribute)}
                    root = item
                    while isinstance(root, (ast.Attribute, ast.Subscript)):
                        root = root.value
                    if isinstance(root, ast.Name):
                        (found if root.id in local else attributes).add(root.id)
                elif isinstance(item, (ast.Subscript, ast.Starred)):
                    waiting.append(item.value)
                elif isinstance(item, (ast.List, ast.Tuple, ast.Set, ast.Dict, ast.IfExp, ast.BoolOp)):
                    waiting.extend(ast.iter_child_nodes(item))
        return found, attributes if whole else attributes | {"self"}

    def bare(value, local):
        """Whether this is a call of something removed and nothing else, or that for each item of a list."""
        value = value.value if isinstance(value, ast.Await) else value
        if isinstance(value, ast.ListComp):
            loop = value.generators[0]
            return len(value.generators) == 1 and not loop.ifs and bare(value.elt, local | _stored(loop.target)[0])
        return isinstance(value, ast.Call) and names_removed(value.func, local)

    def names_removed(node, local):
        """Whether this is the name of something removed, not something read from its result."""
        return uses_removed(ast.Expr(value=node), local) and not any(isinstance(part, ast.Call) for part in ast.walk(node))

    def alone(code, local, within=False, own=frozenset()):
        """Whether this code only passes something removed on: around it, it reads no other value and runs nothing but
        Python's own functions and other libraries.

        within: this is what the removed code is given, or a condition, which may read values and clean up a text. own:
        the names this statement gives a new value, which it may read.
        """
        path, imported, defined, _ = here

        def ours(name):
            return any("/".join(name.split(".")[:cut]) in removed.files for cut in range(1, name.count(".") + 2))

        def rest(*parts, **options):
            return all(alone(part, options.get("local", local), options.get("within", within), own) for part in parts if part)

        if isinstance(code, ast.Await):
            return isinstance(code.value, ast.Call) and names_removed(code.value.func, local) and rest(code.value)
        if isinstance(code, (ast.Yield, ast.YieldFrom, ast.NamedExpr, ast.Lambda)):
            return False
        if isinstance(code, (ast.Name, ast.Attribute)) and isinstance(code.ctx, ast.Load) and names_removed(code, local):
            return True
        if isinstance(code, ast.Name) and isinstance(code.ctx, ast.Load):
            if code.id in local:
                return within or code.id in own
            if code.id in defined or code.id in imported and ours(imported[code.id]):
                return False  # Other code of the program, called here or handed to something that can call it.
            return within or code.id in imported or hasattr(builtins, code.id)
        if isinstance(code, ast.Constant):  # A number beside it was part of the sum.
            return within or not own or not isinstance(code.value, (int, float, complex)) or isinstance(code.value, bool)
        if isinstance(code, ast.IfExp):
            return rest(code.test, within=True) and rest(code.body, code.orelse)
        if isinstance(code, (ast.ListComp, ast.SetComp, ast.GeneratorExp, ast.DictComp)):
            bound = local | {part.id for loop in code.generators for part in ast.walk(loop.target) if isinstance(part, ast.Name)}
            return (rest(*(part for loop in code.generators for part in [loop.iter, *loop.ifs]), local=bound, within=True)
                    and rest(*([code.key, code.value] if isinstance(code, ast.DictComp) else [code.elt]), local=bound))
        if not isinstance(code, ast.Call):
            return rest(*ast.iter_child_nodes(code))
        given = [*code.args, *(keyword.value for keyword in code.keywords)]
        if any(keyword.arg == "key" for keyword in code.keywords):
            return False  # A function something else calls.
        if names_removed(code.func, local):
            return rest(*given, within=True)
        if isinstance(code.func, ast.Attribute):
            chain, root = code.func.attr, code.func
            while isinstance(root, ast.Attribute):
                root = root.value
            if isinstance(root, ast.Name) and root.id not in local and root.id in imported:
                return rest(root, *given)  # Another library: a name of the program's own files is refused there.
            return hasattr(str, chain) and chain not in defined and rest(code.func.value, *given)
        return (isinstance(code.func, ast.Name) and code.func.id not in local and code.func.id not in _REACHING | _STEPPING
                and "*" not in imported and (code.func.id in imported or hasattr(builtins, code.func.id)
                                             and not code.func.id.startswith("__")) and rest(code.func, *given))

    def uses_removed(statement, local):
        path, imported, *_ = here
        for part in ast.walk(statement):
            if isinstance(part, ast.ImportFrom) and any(_defined(removed, f"{source(path, part)}.{a.name}") for a in part.names):
                return len(part.names) == 1
            chain, root = [], part
            while isinstance(root, ast.Attribute):
                chain.insert(0, root.attr)
                root = root.value
            if not isinstance(root, ast.Name) or not isinstance(getattr(part, "ctx", None), ast.Load) or root.id in local:
                continue
            if (not chain and (path, root.id) in gone) or (
                    root.id in imported and _defined(removed, ".".join([imported[root.id], *chain]))):
                return True
        return False

    def unused(alias, new):
        """Whether an import may leave with the code that needed it: nothing in the candidate's file names it."""
        name = alias.asname or alias.name.split(".")[0]
        return not any(name in (getattr(part, "id", None), getattr(part, "value", None)) for part in ast.walk(new))

    def may_leave(statement, module):
        """Whether a statement of the module itself may be gone. module is the candidate's file, None inside a class."""
        if not callers or left_out(statement):
            return True
        if module is None:
            return False
        if isinstance(statement, (ast.Import, ast.ImportFrom)):
            return all(unused(alias, module) for alias in statement.names)
        defined = names(ast.Module(body=[statement], type_ignores=[]))
        return bool(defined) and all((here[0], name) in gone for name in defined)

    def shorter_import(old, new, module):
        """Whether new is this import without names nothing uses any more."""
        if not (callers and module is not None and isinstance(old, ast.ImportFrom) and isinstance(new, ast.ImportFrom)
                and (old.module, old.level) == (new.module, new.level)):
            return False
        kept = [_dump(alias) for alias in new.names]
        return kept == [_dump(alias) for alias in old.names if _dump(alias) in kept] and all(
            unused(alias, module) for alias in old.names if _dump(alias) not in kept)

    def without_calls(old, new):
        """Whether new is this function without statements that were only about something removed."""
        if not (callers and isinstance(old, _FUNCTIONS) and type(old) is type(new) and old.name == new.name
                and _signature(old) == _signature(new) and _same(old.decorator_list, new.decorator_list)):
            return False
        local = _stored(old)[0] | {part.arg for part in ast.walk(old) if isinstance(part, ast.arg)}
        shared = {name for part in ast.walk(old) if isinstance(part, (ast.Global, ast.Nonlocal)) for name in part.names}
        # The names that only ever hold a list, dict or set written out here: adding to one runs no code of the program.
        stored = [part for part in ast.walk(old) if isinstance(part, ast.Name) and isinstance(part.ctx, ast.Store)]
        plain = {id(target) for part in ast.walk(old) if isinstance(part, ast.Assign) and isinstance(
            part.value, (ast.List, ast.Dict, ast.Set, ast.ListComp, ast.DictComp, ast.SetComp)) for target in part.targets}
        filled = {part.id for part in stored} - {part.id for part in stored if id(part) not in plain} - {
            part.arg for part in ast.walk(old) if isinstance(part, ast.arg)}
        local, filled = local - shared, filled - shared
        rest = iter(old.body)
        for statement in new.body:
            for candidate in rest:
                if _dump(candidate) == _dump(statement):
                    break
                if not left_out(candidate, local, new, filled):
                    return False
            else:
                return False
        return all(left_out(candidate, local, new, filled) for candidate in rest)

    def subset(old, new, module=None):
        rest = iter(old)
        for statement in new:
            for candidate in rest:
                if _dump(candidate) == _dump(statement) or without_calls(candidate, statement) or (
                        isinstance(candidate, ast.ClassDef) and isinstance(statement, ast.ClassDef)
                        and candidate.name == statement.name and _same(candidate.bases, statement.bases)
                        and _same(candidate.decorator_list, statement.decorator_list) and subset(candidate.body, statement.body)):
                    break
                if exported(candidate) is not None and exported(statement) is not None and exported(statement) <= exported(candidate):
                    break
                if shorter_import(candidate, statement, module):
                    break
                if not may_leave(candidate, module):
                    return False
            else:
                return False
        return all(may_leave(candidate, module) for candidate in rest)

    before, after, only, bodies = set(), set(), True, []
    for path in paths:
        if test_module(path) or "tests" in PurePosixPath(path).parts[:-1]:
            continue
        if path.endswith((".md", ".rst")):
            continue
        only = only and path.endswith(".py") and path in entries
        if not path.endswith(".py"):
            continue
        try:  # What a new file defines was moved there, not removed.
            old, new = (bounded_parse(repo.git("cat-file", "blob", revision + ":" + path, max_stdout=300001) if path in files else b"")
                        for revision, files in ((base, entries), (tree, now)))
        except (SyntaxError, ValueError, RecursionError, MemoryError):
            return _Removed(frozenset(), {}), False
        before |= {(path, name) for name in names(old)}
        after |= names(new, imports=True)
        bodies.append((path, old, new))
    gone = {(path, name) for path, name in before if name not in after}
    removed = _Removed(gone, _by_suffix(entries))
    for path, old, new in bodies if only else ():
        here = path, {alias.asname or alias.name.split(".")[0]: (
            f"{source(path, node)}.{alias.name}" if isinstance(node, ast.ImportFrom) else
            alias.name if alias.asname else alias.name.split(".")[0])
            for node in ast.walk(old) if isinstance(node, (ast.Import, ast.ImportFrom)) for alias in node.names}, {
            node.name for node in ast.walk(old) if isinstance(node, _FUNCTIONS + (ast.ClassDef,))}, _never_filled(new)
        only = only and subset(old.body, new.body, new)
    return removed, only and bool(gone)


def _by_suffix(entries):
    """{every way an import can end that means a file: the files it can mean}, for the Python files of a tree."""
    found = {}
    for path in entries:
        if path.endswith(".py"):
            parts = path[:-len("/__init__.py")].split("/") if path.endswith("/__init__.py") else path[:-3].split("/")
            for start in range(len(parts)):
                found.setdefault("/".join(parts[start:]), []).append(path)
    return found


def _empty(value, made=False):
    """Whether this first value has nothing in it yet, or may have. made: also an object only just made, or one that holds
    something empty, which something else fills."""
    if isinstance(value, ast.Constant):
        return not value.value or isinstance(value.value, str) and not value.value.strip("0.")
    if isinstance(value, (ast.List, ast.Set, ast.Tuple, ast.Dict)):
        parts = value.values if isinstance(value, ast.Dict) else value.elts
        return not parts or made and any(_empty(part, made) for part in parts)
    if isinstance(value, ast.IfExp):
        return _empty(value.body, made) or _empty(value.orelse, made)
    if isinstance(value, ast.BoolOp):
        return any(_empty(part, made) for part in value.values)
    if isinstance(value, ast.BinOp) and isinstance(value.op, ast.Mult):
        return _empty(value.left, made) or _empty(value.right, made)
    if made and isinstance(value, (ast.ListComp, ast.SetComp, ast.DictComp)):
        return _empty(value.value if isinstance(value, ast.DictComp) else value.elt, made)
    if not isinstance(value, ast.Call):
        return False
    name = getattr(value.func, "attr", getattr(value.func, "id", ""))
    given = [*value.args, *(word.value for word in value.keywords)]
    if made and any(word.arg == "default_factory" for word in value.keywords):
        return True  # A field of a data class.
    if made and name not in _COMPLETE and (name[:1].isupper() or any(  # An object may start empty whatever it is given.
            _empty(part, made) and (name in _MAKING | {"fromkeys"} or not isinstance(part, ast.Constant)) for part in given)):
        return True
    if not (name[:1].isupper() or name in _MAKING) or made and name in _COMPLETE:
        return False
    return all(_empty(part) or made and isinstance(part, ast.Constant) or isinstance(part, ast.Name) and hasattr(builtins, part.id)
               for part in given)


def _has_content(function, name, made=False):
    """Whether this local name of a function surely holds something wherever the function uses it: a parameter without an
    empty default, a first value that is not empty, or a line that adds to it, on every way through. Any other mention of
    it before that, in whatever kind of statement, is a use.

    made: for a value that is only handed over. Then a plain number, text or None is no empty value: nothing can fill it.
    "shown": what the code it is handed to makes of it is printed, so only a value with nothing in it at all is empty.
    """
    def empty(value):
        return _empty(value, made is True) and not (made and isinstance(value, ast.Constant))

    args = function.args
    places = [*args.posonlyargs, *args.args]
    defaults = dict(zip((part.arg for part in reversed(places)), reversed(args.defaults)))
    defaults.update({part.arg: value for part, value in zip(args.kwonlyargs, args.kw_defaults) if value})
    start = name in {part.arg for part in ast.walk(args) if isinstance(part, ast.arg)} and not (
        name in defaults and empty(defaults[name]))
    used = []

    def after(body, holds):
        for node in body:
            blocks = [part for part in ast.iter_child_nodes(node) if isinstance(part, ast.stmt) or hasattr(part, "body")
                      and not isinstance(part, ast.expr)]  # A handler or a case has statements too.
            whole = not blocks or isinstance(node, _FUNCTIONS + (ast.ClassDef,))
            adds = (isinstance(node, ast.AugAssign) and getattr(node.target, "id", None) == name
                    or isinstance(node, ast.Expr) and isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Attribute)
                    and getattr(node.value.func.value, "id", None) == name and node.value.func.attr in _ADDING)
            if not holds and not adds and any(name in _reads(part) for part in (
                    [node] if whole else [part for part in ast.iter_child_nodes(node) if part not in blocks])):
                used.append(node)
            if adds:
                holds = True
            elif isinstance(node, (ast.Assign, ast.AnnAssign)) and name in _stored(node)[0]:
                holds = node.value is not None and not any(empty(value) for target, value in _given(node) if name in _stored(target)[0])
            elif isinstance(node, ast.If):
                holds = all([after(node.body, holds), after(node.orelse, holds)])
            elif isinstance(node, (ast.For, ast.AsyncFor, ast.While, ast.With, ast.AsyncWith)):
                into = [node.target] if isinstance(node, (ast.For, ast.AsyncFor)) else [
                    item.optional_vars for item in getattr(node, "items", ()) if item.optional_vars]
                holds = after(node.body, holds or any(name in _stored(part)[0] for part in into))
                holds = after(getattr(node, "orelse", ()), holds)
            elif hasattr(node, "handlers"):
                ended = after(node.orelse, after(node.body, holds))
                holds = after(node.finalbody, all([ended, *(after(handler.body, holds) for handler in node.handlers)]))
            elif not whole:  # Another kind of block: every way through it, and the one around it.
                holds = all([holds, *(after(part.body, holds) for part in blocks if hasattr(part, "body"))])
        return holds
    after(function.body, start)
    return not used


def _given(node):
    """[(target, value)] of an assignment, each place of a written-out pair with its own value."""
    pairs = [(target, node.value) for target in getattr(node, "targets", None) or [node.target]] if node.value else []
    found = []
    while pairs:
        target, value = pairs.pop()
        if isinstance(target, (ast.Tuple, ast.List)) and isinstance(value, (ast.Tuple, ast.List)) and len(target.elts) == len(value.elts):
            pairs.extend(zip(target.elts, value.elts))
        else:
            found.append((target, value))
    return found


def _emptied(function, name):
    """Whether this function gives an attribute or item of this name's value an empty value, or clears it, and reads it."""
    def of(node):
        root = node
        while isinstance(root, (ast.Attribute, ast.Subscript)):
            root = root.value
        return root is not node and getattr(root, "id", None) == name
    kept = {_dump(target).replace("Store()", "Load()") for node in ast.walk(function) if isinstance(node, (ast.Assign, ast.AnnAssign))
            for target, value in _given(node) if of(target) and _empty(value, True)}
    kept |= {_dump(node.value) for node in ast.walk(function) if isinstance(node, ast.Attribute) and node.attr == "clear" and of(node.value)}
    return bool(kept) and any(_dump(node) in kept for node in ast.walk(function) if isinstance(node, (ast.Attribute, ast.Subscript)))


def _never_filled(module):
    """The attributes, and the names of the module or a class, that this file gives an empty value and reads, and to which
    no code in it gives any content."""
    empty, filled, read = set(), set(), set()

    def visit(node, local):
        if isinstance(node, _FUNCTIONS):
            shared = {name for part in ast.walk(node) if isinstance(part, ast.Global) for name in part.names}
            local = (local or frozenset()) | (_stored(node)[0] | {
                part.arg for part in ast.walk(node.args) if isinstance(part, ast.arg)}) - shared

        def known(part):
            """The name or attribute this is, unless only the function around it has it."""
            return part.attr if isinstance(part, ast.Attribute) else part.id if isinstance(part, ast.Name) and part.id not in (
                local or ()) else None
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            for target, value in _given(node):
                if isinstance(target, ast.Subscript):
                    filled.add(known(target.value))
                elif not isinstance(target, ast.Name) or not isinstance(value, ast.Constant):
                    (empty if _empty(value, True) else filled).add(known(target))
        elif isinstance(node, ast.AugAssign):
            filled.add(known(node.target))
        elif isinstance(node, (ast.Name, ast.Attribute)) and isinstance(node.ctx, ast.Load):
            read.add(known(node))
            if isinstance(node, ast.Attribute) and node.attr in _ADDING:
                filled.add(known(node.value))
        for part in ast.iter_child_nodes(node):
            visit(part, local)
    visit(module, None)
    return (empty & read) - filled - {None}


def _is_list(function, name):
    """Whether this name ever holds a list written out or made here, to which += adds as many items as it is given."""
    return any(isinstance(node, (ast.Assign, ast.AnnAssign)) and name in _stored(node)[0] and (
        isinstance(node.value, (ast.List, ast.ListComp)) or isinstance(node.value, ast.Call) and getattr(
            node.value.func, "attr", getattr(node.value.func, "id", "")) in ("list", "sorted", "split", "splitlines"))
        for node in ast.walk(function))


def _by_position(function, name):
    """Whether this function takes single items of this name's value, so that one item less moves the others."""
    def it(node):
        return isinstance(node, ast.Name) and node.id == name
    for node in ast.walk(function):
        if isinstance(node, (ast.Subscript, ast.Starred)) and (it(node.value) or isinstance(node.value, ast.Call) and any(
                map(it, node.value.args))):
            return True
        if isinstance(node, ast.Call) and getattr(node.func, "id", "") in ("tuple", "zip", "enumerate") and any(map(it, node.args)):
            return True
        if isinstance(node, ast.Assign) and it(node.value) and any(isinstance(target, (ast.Tuple, ast.List)) for target in node.targets):
            return True
        if isinstance(node, ast.Attribute) and it(node.value) and node.attr not in _ADDING | {"copy", "count"} and not hasattr(str, node.attr):
            return True
    return False


def _reads(code):
    """The names this code reads that a loop or comprehension around the place has not just set itself."""
    found = set()

    def visit(node, bound):
        if isinstance(node, ast.Name) and not isinstance(node.ctx, ast.Store) and node.id not in bound:
            found.add(node.id)
        inner = bound
        if isinstance(node, ast.For):
            visit(node.iter, bound)
            inner = bound | _stored(node.target)[0]
            for part in node.body:
                visit(part, inner)
            for part in node.orelse:
                visit(part, bound)
            return
        if isinstance(node, (ast.ListComp, ast.SetComp, ast.GeneratorExp, ast.DictComp)):
            visit(node.generators[0].iter, bound)
            inner = bound.union(*(_stored(loop.target)[0] for loop in node.generators))
        elif isinstance(node, ast.Lambda):
            inner = bound | {part.arg for part in ast.walk(node.args) if isinstance(part, ast.arg)}
        elif isinstance(node, ast.AugAssign) and isinstance(node.target, ast.Name) and node.target.id not in bound:
            found.add(node.target.id)
        for part in ast.iter_child_nodes(node):
            visit(part, inner)
    visit(code, frozenset())
    return found


def _stored(code):
    """(the names this code assigns, the names only a comprehension in it binds)"""
    inside = {id(name) for node in ast.walk(code) if isinstance(node, ast.comprehension) for name in ast.walk(node.target)}
    names = [node for node in ast.walk(code) if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store)]
    return {node.id for node in names if id(node) not in inside}, {node.id for node in names if id(node) in inside}


# names: {(file, name)} no longer defined. files: _by_suffix of the original's tree, to tell which file an import means.
_Removed = namedtuple("_Removed", "names files")


def _defined(removed, dotted):
    """The removed name this dotted reference reaches, or None."""
    parts = dotted.split(".")
    for cut in range(len(parts) - 1, 0, -1):
        files = removed.files.get("/".join(parts[:cut]))
        if files:
            return parts[cut] if len(files) == 1 and (files[0], parts[cut]) in removed.names else None
    return None


def _uses(module, code, removed, stored=None):
    """(the removed names this code of a test module uses, whether it uses anything else of the program, whether it
    asserts). stored: the local names, when code is only a part of the function that has them."""
    imports = {}
    for node in [*module.tree.body, *ast.walk(code)]:
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports[alias.asname or alias.name.split(".")[0]] = alias.name if alias.asname else alias.name.split(".")[0]
        elif isinstance(node, ast.ImportFrom) and not node.level:
            imports.update({alias.asname or alias.name: f"{node.module}.{alias.name}" for alias in node.names})
    assigned, looped = _stored(code)
    stored = assigned if stored is None else stored
    # A name the module defines or imports is not Python's own, whatever it is called and wherever it does so, and a
    # comprehension hides it only inside.
    bound = {alias.asname or alias.name.split(".")[0] for node in ast.walk(module.tree)
             if isinstance(node, (ast.Import, ast.ImportFrom)) for alias in node.names}
    if "*" in bound:
        bound.update(dir(builtins))
    own = {n.name for n in module.tree.body if isinstance(n, _FUNCTIONS + (ast.ClassDef,))}.union(
        *(_stored(n)[0] for n in module.tree.body if not isinstance(n, _FUNCTIONS + (ast.ClassDef,))), imports, bound)
    # An assertion method the module writes itself can check anything.
    defined = {n.name for n in ast.walk(module.tree) if isinstance(n, _FUNCTIONS)}.union(
        *(_stored(n)[0] for c in ast.walk(module.tree) if isinstance(c, ast.ClassDef) for n in c.body if not isinstance(n, _FUNCTIONS)))
    inner = {id(node.value) for node in ast.walk(code) if isinstance(node, ast.Attribute)}
    used, other, asserts = set(), False, False
    for node in ast.walk(code):
        other = other or isinstance(node, (ast.Global, ast.Nonlocal))
        if isinstance(node, ast.stmt):
            asserts = asserts or bool(assertion(node) or _raises(node))
        if not isinstance(node, (ast.Name, ast.Attribute)) or id(node) in inner or not isinstance(node.ctx, ast.Load):
            continue
        chain, root = [], node
        while isinstance(root, ast.Attribute):
            chain.insert(0, root.attr)
            root = root.value
        if not isinstance(root, ast.Name):
            continue  # Read from a value: what gave the value is looked at by itself.
        if root.id == "self":
            other = other or len(chain) != 1 or chain[0] in defined or not (chain[0] == "subTest" or (
                chain[0].startswith("assert") and hasattr(unittest.TestCase, chain[0])))
        elif root.id in stored or (root.id not in own and (root.id in looped or (
                hasattr(builtins, root.id) and root.id not in _REACHING and not root.id.startswith("__")))):
            continue
        else:
            found = _defined(removed, ".".join([imports.get(root.id, root.id), *chain]))
            other = other or found is None
            used |= {found} - {None}
    return used, other, asserts


def _only_uses(module, function, removed):
    """The removed names a test uses, when it uses nothing else of the program. Otherwise empty.

    The first missing name stops the test, so nothing after it runs: any other use would be coverage lost unseen.
    """
    used, other, asserts = _uses(module, function, removed)
    return used if asserts and not other else set()


_KIND = r"(?:function|class|constant|method|helper|feature|command|api)s?"


def _asked_to_remove(wording, name):
    """Whether the request asks to remove exactly this name: as the object of the verb, or "<name> should be removed".

    A word that is also a name needs a sign that the code is meant, unless it stands alone after the verb: "Remove
    label", "Remove the label function", "Drop `label`", but not "removes the label from the text".
    """
    def named(value, group):
        words = r"[_\s]".join(re.escape(part) for part in value.split("_"))
        # Not "the label function's space" or "the label function call": those name something of it.
        end = r"(?!['\u2019\w])(?!\s+(?:calls?|arguments?|parameters?|names?|docstrings?|comments?|tests?|output|results?)\b)"
        return (rf"(?P<{group}m>(?:`(?:\w+\.)*{words}(?:\(\))?`(?:\s+{_KIND}\b)?|(?:\w+\.)+{words}\b(?:\(\))?(?:\s+{_KIND}\b)?"
                rf"|\b{words}\(\)(?:\s+{_KIND}\b)?|{_KIND}\s+{words}\b|\b{words}\s+{_KIND}\b){end})|(?P<{group}b>\b{words}\b{{after}})")

    if not _RETIRE.search(wording):
        return False
    wording = "\n".join(" ".join(line.split()) for line in wording.splitlines() if line.strip())
    text = re.sub(r"\n\s*[-*]\s+", ", ", re.sub(r":\s*\n\s*[-*]\s+", " ", wording))
    text = re.sub(r"(?:\b(?:not|never|without|avoid\w*|if|whether|rather\s+than|instead\s+of)|n['\u2019]t)\b[^.;,\n]*"
                  r"|(?:^|(?<=[.;!?\n]))(?!\s*(?:please\s+)?(?:can|could|would|will)\s+you\b)[^.;!?\n]*\?", " ",
                  re.sub(r",\s*(?:ok|okay|please|right)\s*\?", ".", text, flags=re.I), flags=re.I)
    other = r"`?(?:\w+\.)*\w+(?:\(\))?`?(?:\s+" + _KIND + r")?"
    fill = r"(?P<the>(?:(?:the|a|an|its|our|this|these|both|old|unused|obsolete|deprecated|legacy|dead|redundant|existing|entire|whole|following|" + _KIND + r")\s+)*)"
    after = r"(?=\s*(?:[.;:,!?)]|$|\n|and\b|because\b|since\b|from\s+`?[\w./]+`?\s*(?:[.;,!?]|$)))"
    asked = re.compile(rf"(?P<verb>{_RETIRE.pattern})\s+{fill}(?:{other}\s*(?:,\s*and|,|and)\s+(?:the\s+)?){{0,8}}?(?:{named(name, 'x').replace('{after}', after)})",
                       re.I)
    for found in asked.finditer(text):
        plain = found["verb"].lower() in ("remove", "retire", "delete", "drop", "discontinue")
        if found["xm"] or re.search(_KIND, found["the"], re.I) or (plain and not found["the"].strip()):
            return True
    passive = re.compile(rf"(?:{named(name, 'x').replace('{after}', '')})\s+(?:should|must|can|will|is|are)\s+(?:to\s+)?(?:be\s+)?(?:remov|retir|delet|dropp)ed\b", re.I)
    return bool(passive.search(text))


_LIFECYCLE = {"setUpModule", "tearDownModule", "load_tests", "addModuleCleanup", "doModuleCleanups", "enterModuleContext"}


def _fixtures(module):
    """The classes whose tests run setup, teardown or inherited code, and whether the module itself has any.

    Anything not plainly free of it counts: a base from elsewhere, a star import, a statement that touches a class.
    """
    classes = {node.name: node for node in module.tree.body if isinstance(node, ast.ClassDef)}
    known = {"unittest.TestCase", "unittest.IsolatedAsyncioTestCase"}
    imports, stored = {}, {node.id for node in ast.walk(module.tree) if isinstance(node, ast.Name) and not isinstance(node.ctx, ast.Load)}
    for node in ast.walk(module.tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            for alias in node.names:
                name = alias.name if isinstance(node, ast.Import) else "." * node.level + f"{node.module or ''}.{alias.name}"
                bound = alias.asname or alias.name.split(".")[0]
                imports.setdefault(bound, set()).add(name if alias.asname or isinstance(node, ast.ImportFrom) else bound)

    def standard(text):
        """Whether this base is unittest's own: bound only by importing it, and mentioned by no other statement."""
        root, _, member = text.partition(".")
        return (imports.get(root) == ({"unittest"} if member else {f"unittest.{root}"}) and f"unittest.{member or root}" in known
                and root not in stored and (member or root) not in used)

    def mentions(tree):
        for node in ast.walk(tree):
            for field in ("id", "attr", "name", "asname", "value"):
                if isinstance(getattr(node, field, None), str):
                    yield getattr(node, field)

    touched = {name for node in module.tree.body if not isinstance(node, ast.ClassDef) for name in mentions(node)}
    used = {name for node in module.tree.body if not isinstance(node, (ast.ClassDef, ast.Import, ast.ImportFrom))
            for name in mentions(node)}
    starred = any("*" in name for names in imports.values() for name in names)

    def has(name, seen=()):
        node = classes[name]
        if node.decorator_list or node.keywords or name in seen or name in touched:
            return True
        for item in node.body:
            if not (isinstance(item, _FUNCTIONS) and item.name.startswith("test")) and not (
                    isinstance(item, ast.Expr) and isinstance(item.value, ast.Constant)) and not isinstance(item, ast.Pass) and not (
                    isinstance(item, ast.Assign) and _literal(item.value)):
                return True
        for base in node.bases:
            text = base.id if isinstance(base, ast.Name) else (
                f"{base.value.id}.{base.attr}" if isinstance(base, ast.Attribute) and isinstance(base.value, ast.Name) else "")
            if text in classes:
                if has(text, (*seen, name)):
                    return True
            elif text != "object" and not standard(text):
                return True
        return False

    return {name for name in classes if has(name)}, starred or bool(_LIFECYCLE.intersection(mentions(module.tree)))


def _shared_fixtures(module, key):
    """The class or the module whose setup, teardown or inherited code runs with this test, or None.

    It can assert something for this test alone, so another test that stays does not show that nothing is lost.
    """
    classes, own = _fixtures(module)
    return next((name for name in _inherited(module, key) if name in classes), "the module" if own else None)


def _reads_test_name(module):
    """Whether this module asks which test is running, or hands the test to something that could."""
    plain = {id(node.value) for node in ast.walk(module.tree) if isinstance(node, ast.Attribute)}
    plain.update(id(part) for node in ast.walk(module.tree) if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "super"
                 for part in node.args)
    return any((isinstance(node, ast.Name) and node.id == "self" and id(node) not in plain) or getattr(node, "attr", None) == "_testMethodName" or getattr(node, "value", None) == "_testMethodName"
               or (isinstance(node, ast.Attribute) and node.attr == "id" and getattr(node.value, "id", None) == "self")
               for node in ast.walk(module.tree))


def _module_rows(path, old, new, wording, removed):
    """What changed between two versions of one test module, or Refused with the first problem."""
    if old.frame != new.frame:
        raise Refused("changes code outside its test methods (imports, helpers, class setup or whether a test is collected)")
    rows, problems = [], []
    known, by_name = _helpers(new.tree), _reads_test_name(old)
    helpers = {key: _helpers(function, known) for key, function in new.methods.items()}

    def row(change, key, was=None, units=(), **details):
        rows.append(dict(path=path, change=change, key=key, was=was, units=list(units), **details))

    gone = [key for key in old.methods if key not in new.methods]
    arrived = [key for key in new.methods if key not in old.methods]
    for key in old.methods:
        if key in new.methods:
            units, wrong = _changes(old.methods[key], new.methods[key], helpers[key])
            problems += [f"{'.'.join(key)} {text}" for text in wrong]
            if units:
                kinds = {unit.kind for unit in units}
                row("behavior_change" if "revised" in kinds else "strengthened", key, key, units)
    readings, bodies = {}, {key: [_dump(node) for node in _body(module.methods[key])]
                            for module, keys in ((old, gone), (new, arrived)) for key in keys}
    same = {key for key in gone if any(key[0] == other[0] and bodies[key] == bodies[other] for other in arrived)}
    matched = {other for other in arrived if any(key[0] == other[0] and bodies[key] == bodies[other] for key in gone)}
    if (len(gone) - len(same)) * (len(arrived) - len(matched)) > 100:
        raise Refused("renames and changes too many tests at once to match them. Rename them without changing their bodies")
    for key in gone:
        for other in arrived:
            # A test kept under another name is that one: it is not also read as a revision of its neighbours.
            if key[0] == other[0] and (bodies[key] == bodies[other] if key in same or other in matched else True):
                units, wrong = _changes(old.methods[key], new.methods[other], helpers[other])
                if not wrong:
                    readings.setdefault(key, []).append((bool(units), other, units))
    taken = set()
    for key in gone:
        # The same body under another name first; otherwise the one added test that reads as this one, revised.
        found = [r for r in readings.get(key, ()) if r[1] not in taken]
        exact = [r for r in found if not r[0]]
        rivals = [other for other in gone if other != key and any(r[1] == (exact or found or [(0, None)])[0][1]
                                                                 for r in readings.get(other, ()))]
        chosen = exact or found
        if len(chosen) == 1 and not rivals:
            _, other, units = chosen[0]
            taken.add(other)
            if by_name:
                problems.append(f"{'.'.join(key)} is renamed in a module that asks for the name of the running test")
                continue
            kinds = {unit.kind for unit in units}
            row("behavior_change" if "revised" in kinds else "renamed", other, key, units)
            continue
        name = ".".join(key)
        used = _only_uses(old, old.methods[key], removed)
        shared = _shared_fixtures(old, key)
        if used and shared:
            problems.append(f"{name} runs with the setup, teardown or inherited code of {shared}, which can assert more than the "
                            "test itself shows. Leave its removal to the project's own review")
        elif used and all(_asked_to_remove(wording, item) for item in used):
            row("retired", key, key, removed_names=sorted(used))
        else:
            problems.append(f"{name} is removed. A test may be removed only when the request names the feature to remove, "
                            "the candidate removes it from the program, and the test uses nothing else of the program; "
                            "a renamed test must keep its body")
    for key in arrived:
        if key in taken:
            continue
        function, name = new.methods[key], ".".join(key)
        cases = [getattr(base, "attr", getattr(base, "id", "")) for node in new.tree.body
                 if isinstance(node, ast.ClassDef) and node.name == key[0] for base in node.bases]
        unsafe = next(filter(None, (_unsafe_statement(statement, helpers[key], True) for statement in _body(function))), "")
        if isinstance(function, ast.AsyncFunctionDef) and "IsolatedAsyncioTestCase" not in cases:
            unsafe = "is async in a class that never awaits it"
        if unsafe or function.decorator_list or _signature(function) != _signature(ast.parse("def f(self): pass").body[0]):
            problems.append(f"{name} {unsafe or 'is decorated, annotated or takes parameters'}. A test added to an existing module "
                            "only calls the program and asserts")
        elif not any(_asserts_something(node) for node in ast.walk(function) if isinstance(node, ast.stmt)):
            problems.append(f"{name} asserts nothing about the program")
        else:
            row("added", key)
    if problems:
        raise Refused("; ".join(problems[:6]))
    return rows


class Plan:
    """The accepted changes of one candidate. rows hold syntax nodes; tests() is what is recorded and reviewed."""

    def __init__(self, repo, base, tree, paths, rows, modules, only_removes, pruned=None, removed=()):
        self.repo, self.base, self.tree, self.paths, self.rows = repo, base, tree, list(paths), rows
        self.modules, self.only_removes = modules, only_removes
        self.pruned = pruned or {}  # {path: removed names its imports named}, for the tests RockFlow retires itself.
        self.removed = sorted(removed)  # Every name the candidate no longer defines, also what no test uses.
        entries, now = repo.entries(base), repo.entries(tree)
        self.gone = [path for path in self.paths if path not in now]  # Test files that held nothing else.
        # Files the candidate adds beside the tests: absent from every tree the original tests are judged on.
        self.beside = sorted(p for p in now if p not in entries and (test_module(p) or "tests" in PurePosixPath(p).parts[:-1]))
        # The test modules among them. They run on the original as well, and each of their tests is reviewed.
        self.fresh = [path for path in self.beside if path in modules]
        self.rounds = max([sum(u.kind == "revised" for u in row["units"]) for row in rows] or [0])

    @property
    def kind(self):
        changes = {row["change"] for row in self.rows}
        return "behavior_change" if "behavior_change" in changes else "retirement" if changes & {"retired", "narrowed"} else "refactor"

    def tests(self):
        found = []
        for row in self.rows:
            old, new = self.modules[row["path"]]
            entry = dict(test=row["path"] + "::" + ".".join(row["key"]), change=row["change"])
            if row["was"] and row["was"] != row["key"]:
                entry["was"] = row["path"] + "::" + ".".join(row["was"])
            owners = _inherited(new if row["change"] != "retired" else old, row["key"])
            if row["key"][0] not in owners:
                entry["run_by"] = [f"{row['path']}::{owner}.{row['key'][1]}" for owner in owners]
            if row["units"]:
                entry["assertions"] = [dict(kind=u.kind, line=u.new.lineno, old=_segment(old, u.old) if u.old else None,
                                            new=_segment(new, u.new)) for u in row["units"]]
            if "removed_names" in row:
                entry["removed_names"] = row["removed_names"]
            if "dropped" in row:
                entry["removed_checks"] = row["dropped"]
            found.append(entry)
        return found

    def cases(self, cases):
        """changed_cases, with a method of a plain mixin named by the test cases that run it."""
        found = {}
        for label, (path, cls, method) in cases.items():
            if path in self.modules:
                for owner in _inherited(self.modules[path][1], (cls, method)):
                    found[f"{path}::{owner}.{method}"] = (path, owner, method)
            else:
                found[label] = (path, cls, method)
        return found

    def inventory(self):
        """A digest of exactly what was accepted, for comparison with the same reading of the same trees later."""
        blobs = {path: [None if revision == self.tree and path in self.gone else self.repo.output("rev-parse", revision + ":" + path)
                        for revision in (self.base, self.tree)]
                 for path in self.paths}
        return digest([VERSION, self.base, self.tree, blobs, self.tests()])

    def _spliced(self, path, wanted):
        """The original module's text with only the wanted revisions. (source, {(row, unit): (first, last) line})"""
        old, new = self.modules[path]
        lines, marks, edits = old.source.split(b"\n"), {}, []
        for r, row in enumerate(self.rows):
            for u, unit in enumerate(row["units"] if row["path"] == path else ()):
                if unit.kind != "added":
                    marks[(r, u)] = unit.old_site
                    if wanted(r, u):
                        edits.append(unit)
        shifts = []
        for unit in sorted(edits, key=lambda item: (item.old.lineno, item.old.col_offset), reverse=True):
            a, b = unit.old, unit.new
            text = new.source.split(b"\n")[b.lineno - 1:b.end_lineno]
            text[-1] = text[-1][:b.end_col_offset]
            text[0] = text[0][b.col_offset:]
            head, tail = lines[a.lineno - 1][:a.col_offset], lines[a.end_lineno - 1][a.end_col_offset:]
            text[0] = head + text[0]
            text[-1] += tail
            lines[a.lineno - 1:a.end_lineno] = text
            shifts.append((a.lineno, a.end_lineno, len(text) - (a.end_lineno - a.lineno + 1)))

        def moved(node):
            before = sum(delta for _, last, delta in shifts if last < node.lineno)
            inside = sum(delta for first, last, delta in shifts if first == node.lineno and last == node.end_lineno)
            return node.lineno + before, node.end_lineno + before + inside

        source = b"\n".join(lines)
        try:
            whole = read_module(source).frame == old.frame
        except (SyntaxError, ValueError):
            whole = False
        if not whole:
            raise Refused(f"{path} could not be composed with one revised assertion at a time")
        return source, {key: moved(site) for key, site in marks.items()}

    def compose(self, directory):
        """[(tests, code, tree, sites)] for every run that decides, in order. Deterministic: the same candidate always
        gives the same trees, so they can be recognized as derived from the one the operator approved.

        sites: {row index: [(first, last)]} where that row's test must fail in this run; None for the candidate's own
        suite and the original's.
        """
        repo, runs = self.repo, []

        def module_tree(code, wanted):
            blobs, sites = {}, {}
            for path in self.paths:
                source, marks = self._spliced(path, wanted)
                blobs[path] = source
                for (r, u), lines in marks.items():
                    sites[(r, u)] = lines
            tree = repo.compose_tree(code, blobs, self.beside, directory)
            return tree, sites

        def numbered(row):
            return [u for u, unit in enumerate(row["units"]) if unit.kind == "revised"]

        def claimed(r, u):
            # A strengthened assertion stays as the original wrote it: it must still hold on the candidate.
            return self.rows[r]["units"][u].kind == "revised"

        blobs = {path: self.modules[path][1].source for path in self.paths if path not in self.gone}
        blobs.update({path: repo.git("cat-file", "blob", self.tree + ":" + path) for path in self.beside})
        runs.append(("revised", "original", repo.compose_tree(self.base, blobs, self.gone, directory), {
            r: [(u.new_site.lineno, u.new_site.end_lineno) for u in row["units"]] for r, row in enumerate(self.rows)}))
        tree, sites = module_tree(self.tree, lambda r, u: False)
        runs.append(("original", "candidate", tree, {
            r: [sites[(r, u)] for u in numbered(row)] for r, row in enumerate(self.rows)}))
        for n in range(self.rounds):
            def nth(r, u, n=n):
                found = numbered(self.rows[r])
                return n < len(found) and found[n] == u

            for tests, code, wanted in (
                    (f"original with revision {n + 1} alone", "original", nth),
                    (f"original with every revision but {n + 1}", "candidate",
                     lambda r, u, nth=nth: claimed(r, u) and not nth(r, u))):
                tree, sites = module_tree(self.base if code == "original" else self.tree, wanted)
                runs.append((tests, code, tree, {r: [lines for (row, u), lines in sites.items() if row == r and nth(r, u)]
                                                 for r in range(len(self.rows))}))
        tree, _ = module_tree(self.tree, claimed)
        runs.append(("original with every revision", "candidate", tree, {r: [] for r in range(len(self.rows))}))
        return runs


def preserving(wording):
    """Whether the request itself says that behavior as a whole stays the same, not that of something it names."""
    return bool(_PRESERVING.match(wording) or any(
        re.match(r"\s*(?:[.,;:!?)]|$)", wording[found.end():]) for found in _PRESERVE.finditer(wording)))


def plan(repo, base, tree, paths, changed, *, wording="", preserving=False, retired=None):
    """The Plan of a candidate's edits to eligible test modules, or Refused with what to correct. Nothing runs.

    retired: the Proposal of rockflow.retirement for these trees. Its files must be exactly what it wrote.
    """
    entries, now = repo.entries(base), repo.entries(tree)
    removed, only = _removed_names(repo, base, tree, changed, entries, now, callers=bool(retired))
    rows, modules, problems = [], {}, []
    for path in sorted(paths):
        if retired and path in retired.files:
            content = retired.files[path]
            staged = repo.git("cat-file", "blob", tree + ":" + path, max_stdout=2000001) if path in now else None
            if staged != content or now.get(path, entries[path]) != entries[path]:
                problems.append(f"{path}: is not the change RockFlow wrote for the removed behavior")
                continue
            modules[path] = read_module(repo.git("cat-file", "blob", base + ":" + path, max_stdout=2000001)), read_module(content or b"")
            rows += [row for row in retired.rows if row["path"] == path]
            continue
        try:
            if now.get(path) != entries[path]:
                raise Refused("is removed or changes its file mode")
            old, new = (read_module(repo.git("cat-file", "blob", revision + ":" + path, max_stdout=300001))
                        for revision in (base, tree))
            modules[path] = old, new
            found = _module_rows(path, old, new, wording or "", removed)
            if not found:
                raise Refused("changes no test, only comments or formatting. Leave it as it was")
            rows += found
        except Refused as exc:
            problems.append(f"{path}: {exc}")
        except (SyntaxError, ValueError, RecursionError, MemoryError):
            problems.append(f"{path}: is not a test module RockFlow can read on both versions")
    for path in sorted(path for path in now if path not in entries and test_module(path)):
        # A new module is written freely, as in any other candidate. What it asserts is reviewed test by test.
        try:
            module = read_module(repo.git("cat-file", "blob", tree + ":" + path, max_stdout=300001))
            _written_tests_run(module)
        except Refused as exc:
            problems.append(f"{path}: {exc}")
            continue
        except (SyntaxError, ValueError, RecursionError, MemoryError):
            problems.append(f"{path}: is not a test module RockFlow can read")
            continue
        modules[path] = read_module(b""), module
        rows += [dict(path=path, change="added", key=key, was=None, units=[], fresh=True) for key in module.methods]
    found = Plan(repo, base, tree, sorted(paths), rows, modules, only, retired.pruned if retired else None,
                 {name for _, name in removed.names})
    if not problems and preserving and found.kind == "behavior_change":
        problems.append("The request is behavior-preserving, but " + ", ".join(
            r["path"] + "::" + ".".join(r["key"]) for r in rows if r["change"] == "behavior_change")
            + " would expect another result")
    if problems:
        raise Refused(". ".join(problems)[:2500])
    return found


# The runs: what each combination must show.

def _names(plan_, check, row, new):
    old_module, new_module = plan_.modules[row["path"]]
    module = discovered_module(check, row["path"])
    # Only what this check collects. A new module's tests are read from the candidate's own run (see _fresh).
    if module is None or row.get("fresh") or (row["change"] == "added" and not new):
        return []
    key = row["key"] if new else row["was"]
    return [f"{module}.{cls}.{key[1]}" for cls in _inherited(new_module if new else old_module, key)]


def _fresh(plan_, check, candidate):
    """What the candidate's run collected from the test modules it adds."""
    modules = tuple(name + "." for name in (discovered_module(check, path) for path in plan_.fresh) if name)
    return {name for name in candidate["unittest_outcomes"] if modules and name.startswith(modules)}


def _unloaded(plan_, check, result):
    """The placeholders unittest reports for new modules that need what the original does not have."""
    names = {f"unittest.loader._FailedTest.{name.rpartition('.')[2]}": name
             for name in (discovered_module(check, path) for path in plan_.fresh) if name}
    return {placeholder: name for placeholder, name in names.items()
            if result["unittest_outcomes"].get(placeholder, {}).get("status") == "ERROR"
            and not any(other.startswith(name + ".") for other in result["unittest_outcomes"])}


def _unimported(plan_, check, result):
    """{placeholder: module} where the original's tests cannot load on the candidate because they import a removed
    name. Their other tests are the same in the candidate, and pass there."""
    found = {}
    blocks = {_test_id(method, owner): text for method, owner, text in _BLOCK.findall(result["output"])} if plan_.pruned else {}
    for path, names in plan_.pruned.items():
        module = discovered_module(check, path)
        placeholder = "unittest.loader._FailedTest." + (module or "").rpartition(".")[2]
        if module and names and result["unittest_outcomes"].get(placeholder, {}).get("status") == "ERROR" and any(
                m["name"] in names for m in _MISSING.finditer(blocks.get(placeholder, ""))):
            found[placeholder] = module
    return found


def reconciled(plan_, check):
    """Identities the candidate no longer has because their test was renamed, or retired with its feature."""
    return {name for row in plan_.rows if row["change"] == "retired" or (row["was"] and row["was"] != row["key"])
            for name in _names(plan_, check, row, False)}


def unproven(plan_, check, original):
    """[(test, status)] of the tests this plan retires or narrows that did not pass on the original."""
    outcomes = original.get("unittest_outcomes") or {}
    return [(name, outcomes.get(name, {}).get("status", "not collected")) for row in plan_.rows
            if row["change"] in ("retired", "narrowed") for name in _names(plan_, check, row, False)
            if outcomes.get(name, {}).get("status") != "ok"]


def _unmapped(plan_, check, original, candidate):
    """Where the candidate's tests differ from the original's with the reviewed changes. A new module's are read from its source."""
    shown = {f"{discovered_module(check, row['path'])}.{cls}.{row['key'][1]}" for row in plan_.rows
             if row.get("fresh") and discovered_module(check, row["path"])
             for cls in _inherited(plan_.modules[row["path"]][1], row["key"])}
    before, after = (set(result.get("unittest_outcomes") or {}) for result in (original, candidate))
    for row in plan_.rows:
        before -= set(_names(plan_, check, row, False))
        shown |= set() if row["change"] == "retired" else set(_names(plan_, check, row, True))
    return sorted((before | shown) ^ after)


def original_problem(plan_, check, original, candidate):
    outcomes, claimed = original.get("unittest_outcomes") or {}, set()
    for row in plan_.rows:
        if row["change"] == "added" or (row["was"] and row["was"] != row["key"]):
            mine = set(_names(plan_, check, row, True))
            if mine & claimed:
                return f"{sorted(mine & claimed)[0]} would be two tests of which only one runs"
            claimed |= mine
        if row["was"] and row["was"] != row["key"]:
            old, new = _names(plan_, check, row, False), _names(plan_, check, row, True)
            taken = sorted(set(new) & set(outcomes))
            if taken or [name.rpartition(".")[0] for name in old] != [name.rpartition(".")[0] for name in new]:
                return (f"{'.'.join(row['was'])} renamed to {row['key'][1]} would hide another test the original runs, "
                        "in this class or one that shares it" + (": " + ", ".join(taken) if taken else ""))
        for name in _names(plan_, check, row, False):
            if outcomes.get(name, {}).get("status") != "ok":
                return f"{name} does not pass on the original code ({outcomes.get(name, {}).get('status', 'not collected')})"
        if row["change"] == "added":
            for name in _names(plan_, check, row, True):
                if name in outcomes:
                    return f"{name} would replace a test the original already runs"
    unmapped = _unmapped(plan_, check, original, candidate)
    if unmapped:
        return ("the candidate's tests are not the original's with the changes shown for review: " + ", ".join(unmapped[:8]))
    return ""


def judge(plan_, check, tests, code, sites, result, original, candidate):
    """Why one run does not show what the accepted changes claim, or empty. Every identity is accounted for."""
    where = f"With the {tests} tests on the {code} code, "
    if result.get("error") or result["code"] not in (0, 1) or not result.get("inventory_complete") or not result.get("errors_attributed"):
        return where + f"{check.name} gave no complete result: " + str(
            result.get("error") or result.get("inventory_diagnostic") or f"exit {result['code']}")[:300]
    outcomes, frames, new = result["unittest_outcomes"], result.get("assertion_sites") or {}, tests == "revised"
    before, after = original["unittest_outcomes"], candidate["unittest_outcomes"]
    expected, mine, fresh = set(before), {}, set()
    if new:
        fresh = _fresh(plan_, check, candidate)
        for placeholder, module in _unloaded(plan_, check, result).items():
            fresh = {name for name in fresh if not name.startswith(module + ".")} | {placeholder}
        expected |= fresh
    for r, row in enumerate(plan_.rows):
        if new:
            expected -= set(_names(plan_, check, row, False))
            expected |= set() if row["change"] == "retired" else set(_names(plan_, check, row, True))
        for name in ([] if new and row["change"] == "retired" else _names(plan_, check, row, new)):
            mine[name] = (r, row)
    unloaded = _unimported(plan_, check, result) if code == "candidate" else {}
    for placeholder, module in unloaded.items():
        expected = {name for name in expected if not name.startswith(module + ".")} | {placeholder}
    if set(outcomes) != expected:
        return where + "other tests were collected: " + ", ".join(sorted(set(outcomes) ^ expected)[:8])
    blocks = {}
    for method, owner, text in _BLOCK.findall(result["output"]):
        blocks.setdefault(_test_id(method, owner), []).append(text)
    for name in sorted(outcomes):
        status = outcomes[name]["status"]
        if name in fresh or name in unloaded:
            continue  # On the original code a new test may pass, fail or need what is new.
        if name not in mine:
            wanted = before[name]["status"] if code == "original" else after.get(name, {}).get("status")
            if status != wanted:
                return where + f"{name} is {status}, not {wanted}: a change the revised tests do not explain"
            continue
        r, row = mine[name]
        if row["change"] == "added":
            continue  # On the original code a new test may pass, fail or need what is new.
        if row["change"] in ("retired", "narrowed") and code == "candidate":
            missing = {m["name"] or m["attr"] or m["member"] for text in blocks.get(name, ()) for m in _MISSING.finditer(text)}
            if status != "ERROR" or not missing & set(row["removed_names"]):
                return where + f"{name} does not fail for the removed " + ", ".join(row["removed_names"])
            continue
        must = bool(sites[r]) and any(unit.kind == "revised" for unit in row["units"])
        may = bool(sites[r])
        if status == "ok" and must:
            return where + (f"{name} did not fail on the {code} code at the revised assertion, so the revision shows no "
                            "change in behavior")
        if status == "ok":
            continue
        located = frames.get(name, [])
        at_site = status == "FAIL" and len(located) == outcomes[name]["failures"] and all(
            path == row["path"] and any(first <= line <= last for first, last in sites[r]) for path, line, _ in located)
        if not (may and at_site):
            return where + f"{name} is {status} somewhere other than at a revised assertion"
    return ""


def observed(plan_, check, tests, code, sites, result, record):
    """Add what the program returned at each revised assertion, where the listing shows it."""
    number = re.search(r"revision (\d+) alone|but (\d+)$", tests)
    if not number:
        return
    n = int(number[1] or number[2]) - 1
    blocks = {_test_id(method, owner): text for method, owner, text in _BLOCK.findall(result["output"])}
    for r, row in enumerate(plan_.rows):
        revised = [u for u, unit in enumerate(row["units"]) if unit.kind == "revised"]
        if n >= len(revised):
            continue
        source = plan_.repo.git("cat-file", "blob", result["tree"] + ":" + row["path"], max_stdout=300001)
        names = _names(plan_, check, row, False)
        if not names:
            continue
        _, value, _ = assertion_values(source, sites[r][0][0], blocks.get(names[0], ""))
        if value is not None:
            record["tests"][r]["assertions"][revised[n]][code + "_returned"] = value


# The record: bound to what it was measured on.

def evidence(plan_, binding, runs, tests):
    return dict(version=VERSION, status="demonstrated", kind=plan_.kind, paths=plan_.paths, binding=binding,
                inventory=plan_.inventory(), tests=tests, runs=runs, only_removes=plan_.only_removes)


def seal(record, review):
    """Bind the record to the review of these tests. Done once, when the review has passed."""
    record["findings"] = digest(review.get("test_findings"))
    record["digest"] = digest({key: value for key, value in record.items() if key != "digest"})


def review_problems(findings, tests):
    """The reviewer's findings that block, one per changed test. Raises Stop when a changed test was not assessed."""
    if not isinstance(findings, list) or len(findings) != len(tests):
        raise Stop("Return one test_findings row for each entry of test_evolution.tests, in the same order.")
    problems, said = [], set()
    for row, entry in zip(findings, tests):
        object_keys(row, FINDING_FIELDS)
        if (row["test"], row["change"]) != (entry["test"], entry["change"]):
            raise Stop("A test finding does not identify the changed test it assesses.")
        for field in ("incorrect_implementation", "evidence"):
            if len(text(row[field], "Test finding " + field, 2000).split()) < 4:
                raise Stop(f"{entry['test']}: {field} must say what was assessed, not only a verdict.")
        if row["evidence"] in said:
            raise Stop("Assess each changed test on its own evidence.")
        said.add(row["evidence"])
        for field, issue in (("relevant", "is not relevant to the request"), ("coverage_retained", "loses existing coverage"),
                             ("rejects_incorrect", "would pass on an incorrect implementation")):
            if type(row[field]) is not bool:
                raise Stop(f"{entry['test']}: {field} must be true or false.")
            if not row[field]:
                problems.append({"path": entry["test"].split("::")[0],
                                 "issue": f"{entry['test']} {issue}: {row['evidence']}"[:2000]})
    return problems


def binding_matches(state, record, project, checks, inventory, wording):
    """True only while the record still describes this project, run, base, candidate, checks, tests and review.

    inventory: the digest of the same reading of the same Git trees, made now.
    """
    if not isinstance(record, dict) or record.get("version") != VERSION or record.get("status") != "demonstrated":
        return False
    tree, review = state.get("candidate_tree"), ((state.get("attempts") or [{}])[-1] or {}).get("review") or {}
    names = sorted(state.get("approved_check_names") or [])
    current = dict(project=project, run=state.get("id"), base=state.get("base"), tree=tree, checks=checks, check_names=names,
                   request=digest(wording))
    return (bool(tree) and tree == state.get("approved_test_tree") and record.get("binding") == current
            and record.get("inventory") == inventory and record.get("digest") == digest(
                {key: value for key, value in record.items() if key != "digest"})
            and review.get("verdict") == "pass" and record.get("findings") == digest(review.get("test_findings")))


def describe(entry):
    """One sentence for the operator about one changed test."""
    name = entry["test"].split("::")[-1]
    words = {"behavior_change": "expects another result", "strengthened": "asserts more", "renamed": "is renamed",
             "retired": "is removed with " + ", ".join(entry.get("removed_names", ())),
             "narrowed": "no longer checks " + ", ".join(entry.get("removed_names", ())), "added": "is new"}[entry["change"]]
    text = f"{name} {words}"
    if entry.get("was"):
        text += " (was " + entry["was"].split("::")[-1] + ")"
    if entry.get("removed_checks"):
        text += ": without " + "; ".join(line[:200] for line in entry["removed_checks"][:6])
    shown = [f"{a['old'][:200]} becomes {a['new'][:200]}" if a["old"] else f"adds {a['new'][:200]}" for a in entry.get("assertions", ())]
    if shown:
        text += ": " + "; ".join(shown[:6]) + (f"; and {len(shown) - 6} more" if len(shown) > 6 else "")
    return text
