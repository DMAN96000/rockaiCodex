"""Attribute paired unittest observations on the original and candidate trees. No project code is imported."""
import ast
from collections import Counter
from functools import lru_cache
from pathlib import Path, PurePosixPath
import re

from .case_data import automatic_tree, example_result
from .core import matches, scoped
from .verification import _BLOCK, _discovery, _test_id, module_command, test_module


def assertion_sites(output, snapshot, cfg, hidden):
    """Keep only the assertion location from complete evidence, before the display tail is shortened."""
    sites = {}
    for name, owner, block in _BLOCK.findall(output):
        frames = re.findall(r'^  File "([^"\n]+)", line (\d+), in (\w+)', block, re.M)
        if not frames or not re.search(r"^AssertionError\b", block, re.M):
            continue
        filename, line, method = frames[-1]
        try:
            path = Path(filename).relative_to(snapshot).as_posix()
        except ValueError:
            continue
        if scoped(path, cfg.read) and path not in cfg.local_read and not matches(path, hidden):
            sites.setdefault(_test_id(name, owner), []).append((path, int(line), method))
    return sites


def _words(text):
    words = set(re.findall("[a-z]+", text.lower()))
    # Inflection only; the operator's words never create a test result.
    for word in tuple(words):
        for suffix in ("ing", "ed", "es", "s"):
            if word.endswith(suffix) and len(word) - len(suffix) >= 3:
                words.add(word[:-len(suffix)])
    return words - {"get", "set", "the", "for", "from", "with", "new", "result"}


def _assertion_body(body):
    """Allow fixed fixture contexts and table-driven subtests without executing either."""
    # A literal table of (input, expected) rows can run the same assertion at one
    # traceback site several times. Keep the scope at that assertion, never its test name.
    row_names = set()
    if len(body) == 1 and isinstance(body[0], ast.For):
        loop = body[0]
        if not (isinstance(loop.target, ast.Tuple) and all(isinstance(n, ast.Name) for n in loop.target.elts)
                and isinstance(loop.iter, (ast.Tuple, ast.List)) and not loop.orelse and len(loop.body) == 1):
            return
        try:
            rows = ast.literal_eval(loop.iter)
        except (ValueError, TypeError, RecursionError):
            return
        if not all(isinstance(row, (list, tuple)) and len(row) == len(loop.target.elts) for row in rows):
            return
        block = loop.body[0]
        if not (isinstance(block, ast.With) and len(block.items) == 1 and block.items[0].optional_vars is None):
            return
        context = block.items[0].context_expr
        if not (isinstance(context, ast.Call) and isinstance(context.func, ast.Attribute)
                and context.func.attr == "subTest" and isinstance(context.func.value, ast.Name)
                and context.func.value.id == "self" and len(block.body) == 1):
            return
        body = block.body
        row_names = {n.id for n in loop.target.elts}
    locals_in_context = set()
    # A fixture context can provide arguments. Its bound names are local and
    # cannot identify the imported project operation.
    if len(body) == 1 and isinstance(body[0], ast.With):
        context = body[0]
        for item in context.items:
            if item.optional_vars and not isinstance(item.optional_vars, ast.Name):
                return
            if item.optional_vars:
                locals_in_context.add(item.optional_vars.id)
        body = context.body
    return body, row_names, locals_in_context


def _observation(module, line, method, literal, ordinary):
    """Read one failing comparison and trace its actual operand to an imported function."""
    functions = [f for f in ast.walk(module) if isinstance(f, ast.FunctionDef) and f.name == method
                 and f.lineno <= line <= f.end_lineno]
    if len(functions) != 1:
        return
    body = functions[0].body
    row_names, locals_in_context = set(), set()
    if ordinary:
        context = _assertion_body(body)
        if context is None:
            return
        body, row_names, locals_in_context = context
    assign = {}
    for stmt in body:
        if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name):
            key = stmt.targets[0].id
            if key in assign:
                return
            assign[key] = stmt.value
        elif isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call):
            call = stmt.value
            if (stmt.lineno <= line <= stmt.end_lineno and isinstance(call.func, ast.Attribute)
                    and isinstance(call.func.value, ast.Name) and call.func.value.id == "self"
                    and (not ordinary or all(k.arg == 'msg' for k in call.keywords)) and (
                        (call.func.attr == "assertEqual" and len(call.args) == 2) or
                        (ordinary and call.func.attr in ("assertFalse", "assertTrue") and len(call.args) == 1))):
                break
        elif not (isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant)):
            return
    else:
        return
    expected = call.args[1] if len(call.args) == 2 else ast.Constant(call.func.attr == "assertTrue")
    from_table = isinstance(expected, ast.Name) and expected.id in row_names
    if isinstance(expected, ast.Name):
        expected = assign.get(expected.id)
    from_case = (literal and isinstance(expected, ast.Subscript) and isinstance(expected.value, ast.Name)
                 and isinstance(expected.slice, ast.Constant) and expected.slice.value == "expected")
    if not (from_case or from_table):
        try:
            ast.literal_eval(expected)
        except (TypeError, ValueError, RecursionError):
            return
    imports = {}
    ambiguous = set(assign) | row_names | locals_in_context
    for node in module.body:
        if isinstance(node, ast.ImportFrom) and node.module and not node.level:
            for alias in node.names:
                key = alias.asname or alias.name
                if key in imports:
                    ambiguous.add(key)
                imports[key] = (node.module.replace(".", "/") + ".py", alias.name)
        elif isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            ambiguous.add(node.name)
        else:
            ambiguous.update(n.id for n in ast.walk(node) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store))
            if isinstance(node, ast.Import):
                ambiguous.update(a.asname or a.name.split(".")[0] for a in node.names)
    ambiguous.update(a.arg for a in functions[0].args.args)
    expr = call.args[0]
    count_only = False
    for _ in range(8):
        if isinstance(expr, ast.Name) and expr.id in assign:
            expr = assign[expr.id]
        elif isinstance(expr, (ast.ListComp, ast.GeneratorExp)) and len(expr.generators) == 1 and not expr.generators[0].ifs:
            projection = expr.elt
            while isinstance(projection, ast.Attribute):
                projection = projection.value
            target = expr.generators[0].target
            if not (isinstance(target, ast.Name) and isinstance(projection, ast.Name) and target.id == projection.id):
                return
            expr = expr.generators[0].iter
        elif isinstance(expr, ast.Call) and isinstance(expr.func, ast.Name) and expr.func.id in imports and expr.func.id not in ambiguous:
            expression = ast.unparse(call)
            return imports[expr.func.id], count_only, (expression if len(expression) <= 384 else expression[:383] + "…")
        elif (isinstance(expr, ast.Call) and len(expr.args) == 1 and not expr.keywords and
              ((isinstance(expr.func, ast.Name) and expr.func.id not in ambiguous and expr.func.id not in imports
                and (expr.func.id in ("len", "str") or (ordinary and expr.func.id == "set")))
               or (isinstance(expr.func, ast.Attribute) and expr.func.attr == "join"
                   and isinstance(expr.func.value, ast.Constant)))):
            count_only |= isinstance(expr.func, ast.Name) and expr.func.id == "len"
            expr = expr.args[0]
        else:
            return


def _numeric_boundary(node):
    """A one-expression numeric cutoff on a function argument in the original source."""
    if not isinstance(node, ast.FunctionDef):
        return False
    body = node.body[1:] if ast.get_docstring(node) is not None else node.body
    expr = body[0].value if len(body) == 1 and isinstance(body[0], ast.Return) else None
    return (isinstance(expr, ast.Compare) and len(expr.ops) == 1
            and isinstance(expr.ops[0], (ast.Lt, ast.LtE, ast.Gt, ast.GtE))
            and isinstance(expr.left, ast.Name) and any(arg.arg == expr.left.id for arg in node.args.args)
            and isinstance(expr.comparators[0], ast.Constant) and type(expr.comparators[0].value) in (int, float))


def attribute_proof(repo, state, tree, paths, checks, bindings, proof, request, cfg, hidden):
    """Match actual pairs to observed assertions and account for the candidate's changed operations."""
    ordinary = not bindings
    if not proof["fail_to_pass"] or (ordinary and proof["category"] != "bug_fix"):
        return
    base = state["base"]
    by_name = {c.name: c for c in checks}
    observed, unbound = {}, set()

    source_limit = 128 * 1024 if ordinary else 100000

    @lru_cache(None)
    def source(revision, path):
        if not scoped(path, cfg.read) or path in cfg.local_read or matches(path, hidden):
            return
        entry = repo.output("ls-tree", revision, "--", path).split()
        if not entry or entry[0] not in ("100644", "100755") or int(repo.output("cat-file", "-s", entry[2])) > source_limit:
            return
        try:
            return ast.parse(repo.git("cat-file", "blob", entry[2]).decode("utf-8"))
        except (SyntaxError, ValueError, RecursionError, UnicodeError):
            return

    positives = set(proof["fail_to_pass"])
    paired_scopes = {}
    for pair in proof["comparisons"]:
        check = by_name[pair["check"]]
        original = pair["baseline_with_tests"]
        frames = original.get("assertion_sites", {})
        for label, result in pair["cases"].items():
            if label not in positives or (result["baseline"], result["candidate"]) != ("FAIL", "ok"):
                continue
            literal = pair["module"] == check.regression_cases
            if literal:
                paired_scopes[pair["module"]] = bindings.get(pair["module"])
            method = label.rsplit("::", 1)[-1]
            hits = []
            for identity, entries in frames.items():
                if identity == method or (not literal and "::" in label and identity.endswith("." + method)):
                    hits.extend((identity, frame) for frame in entries)
            if ordinary and hits:
                identity = hits[0][0]
                outcome = original["unittest_outcomes"].get(identity, {})
                if len(hits) != outcome.get("failures") or any(
                        key != identity or frame[2] != identity.rsplit(".", 1)[-1] for key, frame in hits):
                    unbound.add(label)
                    continue
                hits = list({(identity, tuple(frame)) for identity, frame in hits})
            if len(hits) != 1:
                unbound.add(label)
                continue
            identity, (path, line, function) = hits[0]
            if pair["module"].endswith(".py") and pair["module"] != path:
                unbound.add(label)
                continue
            discovery = _discovery(check.argv)
            cmd = module_command(discovery, path) if discovery else None
            module = source(original["tree"], path) if cmd and identity.rsplit(".", 2)[0] == cmd[1] else None
            site = _observation(module, int(line), function, literal, ordinary) if module else None
            op = site[0] if site else None
            app = source(base, op[0]) if op else None
            if app and sum(isinstance(n, ast.FunctionDef) and n.name == op[1] for n in app.body) == 1:
                observed[(check.name, label)] = site
            else:
                unbound.add(label)

    # A method observed by multiple checks does not explain a different function.
    covered = {site[0] for site in observed.values()}
    known, changed, missing = set(), set(), set()
    predicates = set()
    choices = {p for c in checks if c.literal_choices and automatic_tree(repo, base, tree, c)
               for p, _ in c.literal_choices}
    code = set(paths) - set(bindings) - choices
    code = {p for p in code if not test_module(p) and "tests" not in PurePosixPath(p).parts[:-1]}
    for path in code | {p for p, _ in covered}:
        before = source(base, path) if path.endswith(".py") else None
        after = source(tree, path) if before else None
        if not before or not after:
            if path in code:
                missing.add(path)
            continue
        def definitions(module):
            return {n.name: ast.dump(n) for n in module.body if isinstance(n, ast.FunctionDef)}
        old, new = definitions(before), definitions(after)
        known.update((path, name) for name in old)
        if ordinary:
            predicates.update((path, n.name) for n in before.body if _numeric_boundary(n))
        if path in code:
            for name in old.keys() | new.keys():
                if old.get(name) != new.get(name):
                    changed.add((path, name))
                    if (path, name) not in covered:
                        missing.add(name)
            def remainder(module):
                return [ast.dump(n) for n in module.body if not isinstance(n, ast.FunctionDef)]
            if remainder(before) != remainder(after):
                missing.add(path)
    # The registered policy accounts for the entire candidate. An ordinary fix
    # credits only requested operations; a separate incidental edit stays visible.
    incidental = missing if ordinary else set()
    if ordinary:
        missing = set()
    words = _words(request)
    vocabulary = {op: _words(op[1]) for op in known}
    mentioned = set()
    if ordinary:
        for (path, name), tokens in vocabulary.items():
            # saving/saved and save share a stem.
            tokens.update(token[:-1] for token in tuple(tokens) if len(token) > 3 and token.endswith("e"))
            tokens.update(token[:-3] for token in tuple(tokens) if len(token) >= 6 and token.endswith("ify"))
            # Ground a generic classifier/boundary request in an unambiguous original numeric cutoff.
            if (path, name) in predicates and words <= {"correct", "fix", "classifier", "boundary", "a", "please"}:
                tokens.update(("classifier", "boundary"))
    frequency = Counter(token for tokens in vocabulary.values() for token in tokens)
    for op, tokens in vocabulary.items():
        if any(frequency[word] == 1 for word in words & tokens) or re.search(r"(?<!\w)" + re.escape(op[1]) + r"(?!\w)", request, re.I):
            mentioned.add(op)
    if not code and not choices.intersection(paths):
        missing.add("a change to project behavior")
    if ordinary:
        covered &= changed
    missing.update(name for _, name in mentioned - covered)
    if not mentioned or (not ordinary and not mentioned.intersection(covered)):
        missing.add("the requested operation")
    for (path, name) in mentioned & covered:
        only_counts = all(site[1] for site in observed.values() if site[0] == (path, name))
        if only_counts and not re.search(r"\b(?:duplicat\w*|count\w*|number|length|twice|once)\b", request, re.I):
            missing.add(name + " beyond the returned count")
    if not ordinary:
        missing.update(unbound)
    if proof.get("incomplete"):
        missing.add("complete paired evidence")
    proof["observed_operations"] = [dict(check=check, case=label, operation=path + "::" + name,
                                         count_only=count_only)
                                    for (check, label), ((path, name), count_only, _) in sorted(observed.items())]
    if ordinary:
        if missing:
            proof.update(status="not_demonstrated", reason_code="unverified_request_scope",
                         unverified_operations=sorted(missing),
                         reason="The paired test results did not establish the requested behavior: "
                                + ", ".join(sorted(missing)) + ". Supply a named assertion that compares "
                                "the intended operation's result with its expected value.")
        else:
            proof["credited_assertions"] = [
                dict(check=check, case=case, operation=path + "::" + name, assertion=expression, count_only=count_only)
                for (check, case), ((path, name), count_only, expression) in sorted(observed.items())
                if (path, name) in mentioned]
            incidental.update(name for _, name in changed - mentioned)
            if incidental:
                proof["other_changes"] = sorted(incidental)
        return
    if paired_scopes:
        proof.update(example_result(paired_scopes), assertion_scopes=paired_scopes)
    else:
        proof.update(status="assertion_demonstrated", reason="The named assertion failed before and passed after.",
                     request_coverage="partial")
    if covered:
        proof["reason"] += " Observed assertion on " + ", ".join(sorted(name for _, name in covered)) + "."
    if missing:
        proof["unverified_operations"] = sorted(missing)
        proof["reason"] += " Unverified: " + ", ".join(sorted(missing)) + ". Supply a named assertion for the intended operation."
        proof["request_coverage"] = "unverified"
        if proof["category"] == "bug_fix":
            proof.update(status="not_demonstrated", reason_code="unverified_request_scope")
    else:
        proof["reason"] += " Coverage is limited to the observed inputs and assertions."
