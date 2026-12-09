"""Concrete examples from pinned unittest evidence. The operator identifies the intended outcome."""
import ast
from functools import lru_cache
from .core import matches, scoped
from .verification import _discovery, bounded_parse, module_command

POLICY = "operator-example-v1"


def _one(nodes, kind, name):
    found = [n for n in nodes if isinstance(n, kind) and n.name == name]
    return found[0] if len(found) == 1 else None


def _imports(module):
    result = {}
    for node in module.body:
        if isinstance(node, ast.ImportFrom) and node.module and not node.level:
            for alias in node.names:
                key = alias.asname or alias.name
                if key == "*":
                    return {}
                result[key] = None if key in result else (node.module.replace(".", "/") + ".py", alias.name)
        elif isinstance(node, (ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)):
            result[node.name] = None
        else:
            for child in ast.walk(node):
                if isinstance(child, ast.Name) and isinstance(child.ctx, ast.Store):
                    result[child.id] = None
            if isinstance(node, ast.Import):
                for alias in node.names:
                    result[alias.asname or alias.name.split(".")[0]] = None
    return result


def _fixture_value(module, name):
    """Show pinned data, never a computed project call masquerading as a fixed input."""
    assignments = {target.id: stmt.value for stmt in module.body if isinstance(stmt, ast.Assign)
                   for target in stmt.targets if isinstance(target, ast.Name)}
    value = assignments.get(name)
    if value is None or sum(isinstance(stmt, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == name for t in stmt.targets) for stmt in module.body) != 1:
        raise ValueError("Unresolved fixture")
    imports = _imports(module)

    constructors = {}

    def data(node):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and not node.keywords:
            cls = assignments.get(node.func.id)
            if (isinstance(cls, ast.Call) and isinstance(cls.func, ast.Name) and
                    imports.get(cls.func.id) == ("collections.py", "namedtuple") and len(cls.args) == 2 and
                    not cls.keywords and all(isinstance(n, ast.Constant) and isinstance(n.value, str) for n in cls.args)):
                constructors[node.func.id] = ast.unparse(cls)
                return all(data(a) for a in node.args)
            return False
        if isinstance(node, (ast.Tuple, ast.List)):
            return all(data(n) for n in node.elts)
        ast.literal_eval(node)
        return True

    if not data(value):
        raise ValueError("Computed fixture")
    return ast.unparse(value) + "".join("\n" + key + " = " + val for key, val in sorted(constructors.items()))


def _example(module, cls, method, line, failures, source, base, tree):
    """Return complete displayable comparisons or an empty list. Never evaluate project code."""
    owner = _one(module.body, ast.ClassDef, cls)
    fn = _one(owner.body, ast.FunctionDef, method) if owner else None
    if not fn or fn.decorator_list or not fn.lineno <= line <= fn.end_lineno:
        return []
    imports = _imports(module)
    body = fn.body
    rows = [{}]
    if len(body) == 1 and isinstance(body[0], ast.For):
        loop = body[0]
        # Only credit individual rows if *all* failed at the same site on the original.
        # A method-level flip with a mixture of outcomes cannot identify the failing row.
        if not (isinstance(loop.target, ast.Tuple) and all(isinstance(n, ast.Name) for n in loop.target.elts)
                and not loop.orelse and len(loop.body) == 1 and isinstance(loop.body[0], ast.With)):
            return []
        data = ast.literal_eval(loop.iter)
        ctx = loop.body[0]
        if (not isinstance(data, (list, tuple)) or not 0 < len(data) == failures <= 32 or
                len(ctx.items) != 1 or ast.unparse(ctx.items[0].context_expr).split("(")[0] != "self.subTest"):
            return []
        names = [n.id for n in loop.target.elts]
        if not all(isinstance(item, (list, tuple)) and len(item) == len(names) for item in data):
            return []
        rows = [dict(zip(names, (ast.parse(repr(v), mode="eval").body for v in item))) for item in data]
        body = ctx.body
    elif failures != 1:
        return []
    context_args = {}
    if len(body) == 1 and isinstance(body[0], ast.With):
        ctx = body[0]
        if len(ctx.items) != 1:
            return []
        item = ctx.items[0]
        call = item.context_expr
        if not (isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and not (call.args or call.keywords)
                and imports.get(call.func.id) == ("tempfile.py", "TemporaryDirectory")
                and isinstance(item.optional_vars, ast.Name)):
            return []
        context_args[item.optional_vars.id] = "fresh temporary directory"
        body = ctx.body
    assignments = {}
    # No earlier method calls, mutated arguments, or uninspected control flow.
    for stmt in body:
        if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant):
            continue
        if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name):
            name = stmt.targets[0].id
            if name in assignments or name in imports or name in rows[0]:
                return []
            assignments[name] = stmt.value
            continue
        if not (isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call) and stmt.lineno <= line <= stmt.end_lineno):
            return []
        assertion = stmt.value
        break
    else:
        return []
    if not (isinstance(assertion.func, ast.Attribute) and isinstance(assertion.func.value, ast.Name)
            and assertion.func.value.id == "self" and all(k.arg == "msg" for k in assertion.keywords)):
        return []
    form = assertion.func.attr
    if form == "assertEqual" and len(assertion.args) == 2:
        actual, expected = assertion.args
    elif form in ("assertFalse", "assertTrue") and len(assertion.args) == 1:
        actual, expected = assertion.args[0], ast.Constant(form == "assertTrue")
    else:
        return []

    used = set()

    def resolve(node, values):
        for _ in range(10):
            if not isinstance(node, ast.Name) or node.id not in values:
                return node
            used.add(node.id)
            node = values[node.id]
        raise ValueError("Ambiguous example input")

    actual = resolve(actual, assignments)
    projections = []
    call = actual
    while (isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.func.id in ("len", "set")
           and call.func.id not in imports and call.func.id not in assignments and len(call.args) == 1 and not call.keywords):
        projections.append(call.func.id)
        call = resolve(call.args[0], assignments)
    if not (isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and imports.get(call.func.id)
            and all(k.arg is not None for k in call.keywords)):
        return []
    path, name = imports[call.func.id]
    before, after = source(base, path), source(tree, path)
    if not all(mod and _one(mod.body, ast.FunctionDef, name) for mod in (before, after)):
        return []

    # This identifies a tested interface, not which changed line caused the result.
    # A stable public function may delegate the fix to a helper.
    examples = []
    for row in rows:
        values = dict(assignments, **row)

        def argument(node):
            node = resolve(node, values)
            # Display deterministic fixture construction as source. Nothing is evaluated.
            if isinstance(node, ast.Name) and node.id in context_args:
                return context_args[node.id]
            if (isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div) and
                    isinstance(node.left, ast.Call) and isinstance(node.left.func, ast.Name) and
                    imports.get(node.left.func.id) == ("pathlib.py", "Path") and len(node.left.args) == 1 and
                    not node.left.keywords and isinstance(node.left.args[0], ast.Name) and
                    node.left.args[0].id in context_args and isinstance(node.right, ast.Constant)):
                return context_args[node.left.args[0].id] + " / " + repr(node.right.value)
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and
                    isinstance(node.func.value, ast.Name) and node.func.value.id == "random" and
                    node.func.attr == "Random" and len(node.args) == 1 and not node.keywords and
                    any(isinstance(n, ast.Import) and any(a.name == "random" and not a.asname for a in n.names)
                        for n in module.body)):
                return "random.Random(" + repr(ast.literal_eval(node.args[0])) + ")"
            if isinstance(node, ast.ListComp) and len(node.generators) == 1:
                # A literal range and pure formatting define a finite fixture. Show its
                # complete construction instead of executing it or expanding a partial list.
                g = node.generators[0]
                if (isinstance(g.target, ast.Name) and not g.ifs and not g.is_async and
                        isinstance(g.iter, ast.Call) and isinstance(g.iter.func, ast.Name) and
                        g.iter.func.id == "range" and "range" not in imports and "range" not in values and
                        len(g.iter.args) == 1 and not g.iter.keywords and isinstance(g.iter.args[0], ast.Constant)
                        and type(g.iter.args[0].value) is int and 0 < g.iter.args[0].value <= 32
                        and all(isinstance(n, (ast.Constant, ast.Name, ast.Load, ast.JoinedStr, ast.FormattedValue))
                                and (not isinstance(n, ast.Name) or n.id == g.target.id) for n in ast.walk(node.elt))):
                    return ast.unparse(node)
            if isinstance(node, ast.Name) and imports.get(node.id):
                fixture_path, fixture = imports[node.id]
                # A pinned, unchanged module-level fixture. Display its complete initializer.
                definitions = []
                for revision in (base, tree):
                    mod = source(revision, fixture_path)
                    if not mod:
                        raise ValueError("Unreadable fixture")
                    definitions.append(_fixture_value(mod, fixture))
                if definitions[0] != definitions[1]:
                    raise ValueError("Changed fixture")
                fixtures[fixture_path + "::" + fixture] = definitions[0]
                return fixture
            return repr(ast.literal_eval(node))

        fixtures = {}
        args = [argument(a) for a in call.args] + [k.arg + "=" + argument(k.value) for k in call.keywords]
        wanted = repr(ast.literal_eval(resolve(expected, values)))
        expression = name + "(" + ", ".join(args) + ")"
        for projection in reversed(projections):
            expression = projection + "(" + expression + ")"
        if form != "assertEqual":
            expression = "bool(" + expression + ")"
        example = dict(operation=path + "::" + name, input=expression, expected=wanted, fixtures=fixtures)
        if len(str(example)) > 3000:
            raise ValueError("Example too large to show completely")
        examples.append(example)
    if any(name not in used for name in assignments):
        return []
    return examples


def ordinary_proof(repo, state, tree, checks, proof, cfg, hidden):
    """Collect observations without assigning natural-language meaning to an assertion."""
    proof.update(example_policy=POLICY, request_coverage="unverified")
    if not proof["fail_to_pass"]:
        return
    proof.update(status="observed_pair", reason_code="observed_pair",
                 reason="The named checks changed from assertion failure to pass. Request coverage is unconfirmed.")
    facts = []
    gaps = []
    by_name = {c.name: c for c in checks}

    @lru_cache(None)
    def source(revision, path):
        if not scoped(path, cfg.read) or path in cfg.local_read or matches(path, hidden):
            return
        entry = repo.output("ls-tree", revision, "--", path).split()
        if entry and entry[0] in ("100644", "100755") and int(repo.output("cat-file", "-s", entry[2])) <= 150000:
            return bounded_parse(repo.git("cat-file", "blob", entry[2]).decode("utf-8"))

    for pair in proof["comparisons"]:
        original = pair["baseline_with_tests"]
        sites = original.get("assertion_sites", {})
        for label, result in pair["cases"].items():
            if (result["baseline"], result["candidate"]) != ("FAIL", "ok"):
                continue
            suffix = label.split("::")[-1]
            matches_id = [i for i in sites if i == suffix or ("::" in label and i.endswith("." + suffix))]
            rows = []
            location_missing = True
            gap = "The runner must return a complete unittest failure with a readable snapshot-local assertion location."
            if len(matches_id) == 1:
                identity = matches_id[0]
                hits = sites[identity]
                unique = {tuple(h) for h in hits}
                failures = original["unittest_outcomes"][identity]["failures"]
                if len(unique) == 1 and len(hits) == failures:
                    path, line, fn = unique.pop()
                    discover = _discovery(by_name[pair["check"]].argv)
                    cmd = module_command(discover, path) if discover else None
                    parts = identity.rsplit(".", 2)
                    if (cmd and len(parts) == 3 and parts[0] == cmd[1] and parts[2] == fn
                            and ("::" not in label or pair["module"] == path)):
                        location_missing = False
                        gap = ("This observation needs a direct comparison with a concrete input and expected result. "
                               "A helper, composed call, mixed table, or unsupported assertion cannot supply that comparison.")
                        try:
                            mod = source(original["tree"], path)
                            if mod:
                                rows = _example(mod, parts[1], fn, line, failures, source, state["base"], tree)
                        except (RecursionError, ValueError) as exc:
                            if isinstance(exc, RecursionError) or "limit" in str(exc) or "too large" in str(exc):
                                gap = "The complete example exceeds the inspection limit. Use a smaller representative example."
                        except (TypeError, SyntaxError, UnicodeError):
                            pass
            if not rows:
                gaps.append(dict(case=label, detail=gap, location_missing=location_missing))
            facts.extend(dict(check=pair["check"], case=label, original_tree=original["tree"],
                              candidate_tree=pair["candidate"]["tree"], **row) for row in rows)
            if len(facts) + len(gaps) > 48 or len(str(facts)) > 18000:
                proof["example_gap"] = "The examples exceed the display limit. Narrow the check to one representative input."
                return
    proof.update(observed_examples=facts, observation_gaps=gaps)
