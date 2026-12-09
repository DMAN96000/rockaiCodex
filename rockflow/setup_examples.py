"""Build an example from a literal assertion on a tracked project function, without importing the project."""
import ast
import json
import re
from pathlib import PurePosixPath

from .core import matches, scoped
from .verification import _discovery, bounded_parse, module_command, test_module

CASES = "rockflow_regression_examples.json"
CLASS = "ProjectExamples"
SMOKE = "baseline_example"
INPUT = r"[A-Za-z0-9][A-Za-z0-9 _-]{0,63}"


def _source(repo, base, path):
    raw = repo.git("cat-file", "blob", base + ":" + path, max_stdout=100001)
    if len(raw) > 100000:
        raise ValueError("Source exceeds inspection limit")
    return bounded_parse(raw.decode("utf-8"))


def _assertion(method, imports):
    body = [s for s in method.body if not (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant)
                                            and isinstance(s.value.value, str))]
    if len(body) != 1 or not isinstance(body[0], ast.Expr):
        return
    equal = body[0].value
    if not (isinstance(equal, ast.Call) and isinstance(equal.func, ast.Attribute) and equal.func.attr == "assertEqual"
            and isinstance(equal.func.value, ast.Name) and equal.func.value.id == "self"
            and len(equal.args) == 2 and not equal.keywords):
        return
    call, expected = equal.args
    size = (isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.func.id == "len"
            and len(call.args) == 1 and not call.keywords)
    if size:
        call = call.args[0]
    if not (isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.func.id in imports
            and call.args and not call.keywords and isinstance(call.args[-1], ast.Constant)
            and isinstance(call.args[-1].value, str) and re.fullmatch(INPUT, call.args[-1].value)
            and isinstance(expected, ast.Constant) and type(expected.value) in (str, int)
            and len(str(expected.value)) <= 256):
        return
    # Only literals become fixed fixtures. Neither the model nor the example can supply Python.
    try:
        literals = call.args[:-1]
        if any(isinstance(n, (ast.Set, ast.Call)) for node in literals for n in ast.walk(node)):
            return
        fixed = [ast.literal_eval(node) for node in literals]
        if len(json.dumps(fixed, allow_nan=False)) > 2048:
            return
        fixed = [repr(value) for value in fixed]
    except (ValueError, TypeError, RecursionError):
        return
    expression = "operation(" + ", ".join([*fixed, "value"]) + ")"
    return (imports[call.func.id], "len(" + expression + ")" if size else expression,
            call.args[-1].value, expected.value)


def _data_function(fn):
    """Select only ordinary operations on argument data; arbitrary project callables are outside this template."""
    if fn.decorator_list or fn.args.vararg or fn.args.kwarg or fn.args.kwonlyargs or fn.args.defaults:
        return False
    parameters = [arg.arg for arg in (*fn.args.posonlyargs, *fn.args.args)]
    names = set(parameters)
    nodes = [node for stmt in fn.body for node in ast.walk(stmt)]
    if not parameters or not any(isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)
                                 and n.id == parameters[-1] for n in nodes):
        return False
    names.update(n.id for n in nodes if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store))
    simple = (ast.Return, ast.Assign, ast.If, ast.For, ast.Expr, ast.Compare, ast.BoolOp, ast.BinOp, ast.UnaryOp,
              ast.Constant, ast.Name, ast.Load, ast.Store, ast.List, ast.Tuple, ast.Dict, ast.Subscript, ast.Slice,
              ast.Eq, ast.NotEq, ast.In, ast.NotIn, ast.And, ast.Or, ast.Not, ast.Add, ast.Call, ast.Attribute)
    methods = ("lower", "upper", "casefold", "strip", "get", "copy", "append")
    for node in nodes:
        if not isinstance(node, simple) or (isinstance(node, ast.Name) and node.id not in names):
            return False
        if isinstance(node, ast.Attribute) and (node.attr not in methods or not isinstance(node.ctx, ast.Load)):
            return False
        if isinstance(node, ast.Call) and (not isinstance(node.func, ast.Attribute) or node.keywords):
            return False
    return True


def seams(repo, base, cfg, check, hidden):
    files = repo.entries(base)
    discovery = _discovery(check.argv)

    def readable(path):
        return (files.get(path) in ("100644", "100755") and path not in cfg.local_read
                and scoped(path, cfg.read) and not matches(path, hidden))

    result = {}
    paths = [p for p in files if p.endswith(".py") and readable(p) and module_command(discovery, p)]
    for path in sorted(paths)[:80]:
        try:
            module = _source(repo, base, path)
        except (SyntaxError, UnicodeError, ValueError, RecursionError):
            continue
        imports = {name.asname or name.name: (node.module, name.name) for node in module.body
                   if isinstance(node, ast.ImportFrom) and not node.level and node.module for name in node.names}
        for cls in (n for n in module.body if isinstance(n, ast.ClassDef)):
            for method in (n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name.startswith("test")):
                match = _assertion(method, imports)
                if not match:
                    continue
                (origin, func), expression, value, expected = match
                app = origin.replace(".", "/") + ".py"
                if (app == path or not readable(app) or test_module(app)
                        or {"test", "tests"}.intersection(app.split("/")[:-1])
                        or any(matches(app, c.protected_paths) for c in cfg.checks)):
                    continue
                try:
                    definitions = [n for n in _source(repo, base, app).body if isinstance(n, ast.FunctionDef)
                                   and n.name == func and _data_function(n)]
                except (SyntaxError, UnicodeError, ValueError, RecursionError):
                    continue
                if len(definitions) != 1 or len(ast.unparse(definitions[0])) > 3000 or len(ast.unparse(method)) > 2000:
                    continue
                qualified = module_command(discovery, path)[1] + "." + cls.name + "." + method.name
                result[qualified] = dict(test=path, source=app, origin=origin, function=func, expression=expression,
                                         input=value, expected=expected, assertion=ast.unparse(method)[:2000],
                                         implementation=ast.unparse(definitions[0]))
                if len(result) == 24:
                    return result
    return result


def harness(seam, module):
    expected_type = "int" if type(seam["expected"]) is int else "str"
    return f'''"""Project-owned regression examples for {seam["origin"]}.{seam["function"]}."""
import json
from pathlib import Path
import re
import unittest

from {seam["origin"]} import {seam["function"]} as operation

ASSERTION_SCOPE = {(seam["origin"], seam["function"], seam["expression"], expected_type)!r}
PROJECT_ROOT = Path(__file__).resolve().parents[{len(PurePosixPath(module).parts) - 1}]


def example(row):
    def check(self):
        value = row["input"]
        self.assertIsNotNone(re.fullmatch({INPUT!r}, value))
        self.assertEqual(Path(operation.__code__.co_filename).resolve(), (PROJECT_ROOT / {seam["source"]!r}).resolve())
        actual = {seam["expression"]}
        self.assertIs(type(actual), {expected_type})
        self.assertEqual(str(actual), row["expected"])
    return check


class {CLASS}(unittest.TestCase):
    pass


for row in json.loads((PROJECT_ROOT / {CASES!r}).read_text(encoding="utf-8")):
    setattr({CLASS}, "test_" + row["id"], example(row))
'''


def seed(seam):
    return json.dumps([dict(id=SMOKE, input=seam["input"], expected=str(seam["expected"]))], indent=2) + "\n"

def scope_text(scope):
    if not scope:
        return ("The registered harness has no verified assertion description. Only the collected example's "
                "own outcome is recorded; its coverage of the request is unknown.")
    return scope["assertion"] + " " + scope["limit"]


def assertion_scope(seam, module, blob):
    expression = seam["expression"].replace("operation(", seam["origin"] + "." + seam["function"] + "(", 1)
    return dict(module=module, blob=blob, source=seam["source"], function=seam["function"],
                assertion=f"Compares {expression} with the example's expected value.",
                limit=("Only the returned count is compared. Item values and whether edits persisted are unverified."
                       if expression.startswith("len(") else
                       "Only the returned scalar is compared. Side effects and other operations are unverified."))


def registered_scope(repo, base, tree, cfg, check, hidden):
    """Recognize the exact native harness bytes on both revisions, without loading any project module."""
    if check.regression_cases != CASES or check.visibility != "visible":
        return
    discovery = _discovery(check.argv)
    if not discovery:
        return
    module = str(PurePosixPath(discovery["start"]) / "test_rockflow_examples.py")
    target = module_command(discovery, module)
    if (not target or target[1] + "." + CLASS != check.case_test_class or module in cfg.local_read
            or not scoped(module, cfg.read) or matches(module, hidden) or not matches(module, check.protected_paths)):
        return
    if module not in repo.entries(base) or module not in repo.entries(tree):
        return
    blob = repo.head(base + ":" + module)
    if blob != repo.head(tree + ":" + module):
        return
    if int(repo.output("cat-file", "-s", blob)) > 8192:
        return
    raw = repo.git("cat-file", "blob", blob)
    try:
        parsed = bounded_parse(raw.decode("utf-8"))
        declaration, = [n for n in parsed.body if isinstance(n, ast.Assign) and len(n.targets) == 1
                        and isinstance(n.targets[0], ast.Name) and n.targets[0].id == "ASSERTION_SCOPE"]
        origin, function, expression, result = ast.literal_eval(declaration.value)
        if (not all(isinstance(x, str) for x in (origin, function, expression, result))
                or not all(x.isidentifier() for x in origin.split("."))
                or not function.isidentifier() or result not in ("str", "int")):
            return
        call = ast.parse(expression, mode="eval").body
        if isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.func.id == "len":
            if call.keywords or len(call.args) != 1:
                return
            call = call.args[0]
        if not (isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.func.id == "operation"
                and not call.keywords and call.args and isinstance(call.args[-1], ast.Name) and call.args[-1].id == "value"):
            return
        for arg in call.args[:-1]:
            ast.literal_eval(arg)
        seam = dict(origin=origin, source=origin.replace(".", "/") + ".py", function=function, expression=expression,
                    expected=0 if result == "int" else "")
        if (raw == harness(seam, module).encode() and scoped(seam["source"], cfg.read)
                and seam["source"] not in cfg.local_read and not matches(seam["source"], hidden)):
            return dict(assertion_scope(seam, module, blob), baseline=base, candidate=tree)
    except (SyntaxError, UnicodeError, ValueError, TypeError, RecursionError):
        return


def uncovered_operations(repo, base, tree, paths, scope, request):
    """Ignore only the body of the registered function. Report any other source change conservatively."""
    outside = set(paths) - {scope["source"]}
    if scope["source"] in paths:
        if scope["source"] not in repo.entries(base) or scope["source"] not in repo.entries(tree):
            return sorted(outside | {scope["source"]})

        def structure(revision):
            module = _source(repo, revision, scope["source"])
            found = [n for n in module.body if isinstance(n, ast.FunctionDef) and n.name == scope["function"]]
            if len(found) != 1:
                raise ValueError
            found[0].body = []
            return ast.dump(module), {n.name: ast.dump(n) for n in module.body if isinstance(n, ast.FunctionDef)}

        try:
            left, old = structure(base)
            right, new = structure(tree)
            # An exact operation name in the request is independent of the model's chosen edit.
            outside.update(name for name in old if name != scope["function"] and
                           re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", request))
            if left != right:
                outside.update([k for k in old.keys() | new.keys() if old.get(k) != new.get(k)] or [scope["source"]])
        except (ValueError, SyntaxError, UnicodeError, RecursionError):
            outside.add(scope["source"])
    return sorted(outside)
