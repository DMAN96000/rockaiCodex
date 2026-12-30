"""Attribute paired unittest observations for projects with registered examples. No project code is imported."""
import ast
from collections import Counter
from functools import lru_cache
from pathlib import Path, PurePosixPath
import re

from .verification import check_ast_size
from .case_data import automatic_tree, example_result
from .core import matches, scoped
from .verification import _BLOCK, _discovery, _test_id, module_command, test_module


def assertion_sites(output, snapshot, cfg, hidden):
    """Keep only the assertion location from complete evidence, before the display tail is shortened."""
    sites = {}
    for name, owner, block in _BLOCK.findall(output):
        frames = re.findall(r'^  File "([^"\n]+)", line (\d+), in (\w+|<\w+>)', block, re.M)
        if not frames or not re.search(r"^AssertionError\b", block, re.M):
            continue
        # A mock's own assertion, and that of assertLogs, end in the standard library. It belongs to the line that made it. Any other code outside
        # the checkout keeps its failure: a test that only called it did not make that assertion.
        while len(frames) > 1 and Path(frames[-1][0]).parts[-2:] in (("unittest", "mock.py"), ("unittest", "_log.py")) and not frames[-1][0].startswith(
                str(snapshot)):
            frames.pop()
        # A comprehension or a lambda belongs to the function it is written in. A module that asserts on import does not.
        while len(frames) > 1 and frames[-1][2].startswith("<") and frames[-1][2] != "<module>" and frames[-1][0] == frames[-2][0]:
            frames.pop()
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


def _observation(module, line, method, literal):
    """A direct comparison, optionally projecting a scalar or a list from one imported call's return."""
    functions = [f for f in ast.walk(module) if isinstance(f, ast.FunctionDef) and f.name == method
                 and f.lineno <= line <= f.end_lineno]
    if len(functions) != 1:
        return
    try:
        check_ast_size(functions[0])
    except ValueError:
        return
    body = functions[0].body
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
                    and call.func.attr == "assertEqual" and len(call.args) == 2):
                break
        elif not (isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant)):
            return
    else:
        return
    expected = call.args[1]
    if isinstance(expected, ast.Name):
        expected = assign.get(expected.id)
    from_case = (literal and isinstance(expected, ast.Subscript) and isinstance(expected.value, ast.Name)
                 and isinstance(expected.slice, ast.Constant) and expected.slice.value == "expected")
    if not from_case:
        try:
            ast.literal_eval(expected)
        except (TypeError, ValueError, RecursionError):
            return
    imports = {}
    ambiguous = set(assign)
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
            return imports[expr.func.id], count_only
        elif (isinstance(expr, ast.Call) and len(expr.args) == 1 and not expr.keywords and
              ((isinstance(expr.func, ast.Name) and expr.func.id in ("len", "str"))
               or (isinstance(expr.func, ast.Attribute) and expr.func.attr == "join"
                   and isinstance(expr.func.value, ast.Constant)))):
            count_only |= isinstance(expr.func, ast.Name) and expr.func.id == "len"
            expr = expr.args[0]
        else:
            return


def spelled(lines, node):
    """A statement's exact source, decorators included, from UTF-8 lines; identical text parses to an identical tree."""
    parts = []
    for item in [*getattr(node, "decorator_list", []), node]:
        start, end = item.lineno - 1, getattr(item, "end_lineno", None)
        if end is None or getattr(item, "end_col_offset", None) is None or end > len(lines):
            return None
        chunk = lines[start:end]
        chunk[-1] = chunk[-1][:item.end_col_offset]
        chunk[0] = chunk[0][item.col_offset:]
        parts.append(b"".join(chunk))
    return tuple(parts)


def registered_proof(repo, state, tree, paths, checks, bindings, proof, request, cfg, hidden):
    """Match actual pairs to observed assertions and account for the candidate's changed operations."""
    if not bindings or not proof["fail_to_pass"]:
        return
    base = state["base"]
    by_name = {c.name: c for c in checks}
    observed, unbound = {}, set()

    @lru_cache(None)
    def text(revision, path):
        if not scoped(path, cfg.read) or path in cfg.local_read or matches(path, hidden):
            return
        entry = repo.output("ls-tree", revision, "--", path).split()
        if not entry or entry[0] not in ("100644", "100755") or int(repo.output("cat-file", "-s", entry[2])) > 300000:
            return
        try:
            return repo.git("cat-file", "blob", entry[2], max_stdout=300001).decode("utf-8")
        except UnicodeError:
            return

    @lru_cache(None)
    def source(revision, path):
        raw = text(revision, path)
        if raw is None:
            return
        try:
            return ast.parse(raw)
        except (SyntaxError, ValueError, RecursionError):
            return

    @lru_cache(None)
    def lines(revision, path):
        # Split once, on the same line endings the parser counts, as UTF-8 for byte column offsets.
        return [line.encode("utf-8") for line in re.split(r"(?<=\r\n)|(?<=\r)(?!\n)|(?<=\n)", text(revision, path))]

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
            site = _observation(module, int(line), function, literal) if module else None
            op = site[0] if site else None
            app = source(base, op[0]) if op else None
            if app and sum(isinstance(n, ast.FunctionDef) and n.name == op[1] for n in app.body) == 1:
                observed[(check.name, label)] = site
            else:
                unbound.add(label)

    # A method observed by multiple checks does not explain a different function.
    covered = {op for op, count_only in observed.values()}
    known, missing = set(), set()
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
        def dump(node):
            check_ast_size(node)
            return ast.dump(node)
        def same(a, b):
            # Unchanged code is recognized by its text, so its size never blocks a change elsewhere.
            # Changed code is still compared structurally under the inspection limit.
            first, second = spelled(lines(base, path), a), spelled(lines(tree, path), b)
            return (first is not None and first == second) or dump(a) == dump(b)
        def definitions(module):
            return {n.name: n for n in module.body if isinstance(n, ast.FunctionDef)}
        old, new = definitions(before), definitions(after)
        known.update((path, name) for name in old)
        if path in code:
            try:
                for name in old.keys() | new.keys():
                    if (path, name) not in covered and (name not in old or name not in new or
                                                        not same(old[name], new[name])):
                        missing.add(name)
                def remainder(module):
                    return [n for n in module.body if not isinstance(n, ast.FunctionDef)]
                rest = remainder(before), remainder(after)
                if len(rest[0]) != len(rest[1]) or not all(same(a, b) for a, b in zip(*rest)):
                    missing.add(path)
            except (RecursionError, ValueError):
                missing.add(path)
    words = _words(request)
    vocabulary = {op: _words(op[1]) for op in known}
    mentioned = set()
    frequency = Counter(token for tokens in vocabulary.values() for token in tokens)
    for op, tokens in vocabulary.items():
        if any(frequency[word] == 1 for word in words & tokens) or re.search(r"(?<!\w)" + re.escape(op[1]) + r"(?!\w)", request, re.I):
            mentioned.add(op)
    if not code and not choices.intersection(paths):
        missing.add("a change to project behavior")
    missing.update(name for _, name in mentioned - covered)
    if not mentioned.intersection(covered):
        missing.add("the requested operation")
    for (path, name) in mentioned & covered:
        only_counts = all(count for op, count in observed.values() if op == (path, name))
        if only_counts and not re.search(r"\b(?:duplicat\w*|count\w*|number|length|twice|once)\b", request, re.I):
            missing.add(name + " beyond the returned count")
    missing.update(unbound)
    if proof.get("incomplete"):
        missing.add("complete paired evidence")
    proof["observed_operations"] = [dict(check=check, case=label, operation=path + "::" + name,
                                         count_only=count_only)
                                    for (check, label), ((path, name), count_only) in sorted(observed.items())]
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
