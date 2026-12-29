"""Literal input/output examples stated by the operator, measured by a configured unittest check."""
import ast
from hashlib import sha256
import io
import json
import re
import textwrap
import tokenize

from .core import Stop, matches, scoped
from .verification import bounded_parse, test_module


# Consume the entire request. Taking recognizable examples out of a larger instruction could drop a requirement.
_NAME = r"[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z][A-Za-z0-9_]*){1,6}"
# Ordinary ways to quote one string: a JSON double-quoted string, a Python single-quoted string, or typographic quotes
# around text that holds no quote or backslash. Each spelling decodes to exactly one value (see _literal).
_STRING = (r'"(?:[^"\\\x00-\x1f]|\\.){0,512}"'
           r"|'(?:[^'\\\x00-\x1f]|\\.){0,512}'"
           "|\u201c[^\"'\u201c\u201d\u2018\u2019\\\\\x00-\x1f]{0,512}\u201d"
           "|\u2018[^\"'\u201c\u201d\u2018\u2019\\\\\x00-\x1f]{0,512}\u2019")
_CALL = rf"({_NAME})\s*\(\s*({_STRING})\s*\)"
_VALUE = rf"({_STRING})"
# Code spans around the call and around the expected value are formatting: `call` and `"value"`, never `value`.
_CLAUSE = re.compile(rf'(?:`{_CALL}`|{_CALL})\s*(?:->|→|=>|==|(?:should |must |to )?returns?\b|'
                     rf'so (?:that )?(?:it )?(?:returns|should return|must return)\b)\s*(?:`{_VALUE}`|{_VALUE})')
_PROSE = re.compile(rf'({_NAME}) (?:should |must )?return[s]? ({_STRING}) for (?:input )?({_STRING})')
_SHARED = re.compile(rf'({_NAME}) and ({_NAME})\s*[:,]\s*both (?:should |must )?return ({_STRING}) for (?:input )?({_STRING})')
# Between two complete examples: "and", a semicolon, a comma, or a new line with an optional list bullet.
_SEPARATOR = re.compile(r"(?:[ \t]*(?:[;,][ \t]*)?\n\s*(?:[-*\u2022][ \t]+)?|\s+and\s+|\s*;\s*|,\s*(?:and\s+)?)")
DIRECT_TESTS_NEEDED = "The candidate needs a separate direct unittest equality for each example, without setup or rebinding."
_TRANSFORMS = {"lower", "upper", "casefold", "strip", "rstrip", "lstrip", "replace", "capitalize",
               "title", "swapcase", "removeprefix", "removesuffix"}


def _literal(raw):
    """The one string a quoted spelling denotes. Anything else raises ValueError."""
    if raw[0] == '"':
        value = json.loads(raw)
    elif raw[0] == "'":
        value = ast.literal_eval(raw)
    else:
        value = raw[1:-1]
    if type(value) is not str:
        raise ValueError("not a string")
    return value


def requested_examples(text):
    if not isinstance(text, str) or len(text) > 5000:
        return []
    text = re.sub(r"^(?:please\s+)?(?:fix|correct)(?:\s*:)?\s+(?:both\s+)?(?:[-*\u2022][ \t]+)?", "", text.strip(),
                  count=1, flags=re.I)
    # One closing full stop or exclamation mark, also after a space, ends the request without adding to it.
    if text.endswith((".", "!")):
        text = text[:-1].rstrip()
    shared = _SHARED.fullmatch(text)
    clauses = []
    if shared:
        first, second, expected, value = shared.groups()
        clauses = [(name, value, expected) for name in (first, second)]
    else:
        while text and len(clauses) < 8:
            match = _CLAUSE.match(text)
            if match:
                groups = match.groups()
                name, raw_input = groups[0:2] if groups[0] else groups[2:4]
                clauses.append((name, raw_input, groups[4] or groups[5]))
            else:
                match = _PROSE.match(text)
                if not match:
                    return []
                name, expected, value = match.groups()
                clauses.append((name, value, expected))
            text = text[match.end():]
            if not text:
                break
            sep = _SEPARATOR.match(text)
            if not sep or not text[sep.end():]:
                return []
            text = text[sep.end():]
        if text:
            return []
    rows = []
    try:
        for name, raw_input, raw_expected in clauses:
            value, expected = _literal(raw_input), _literal(raw_expected)
            if any(len(x.encode("utf-8")) > 512 for x in (value, expected)):
                return []
            if any((row["operation"], row["input"]) == (name, value) for row in rows):
                return []
            rows.append(dict(operation=name, input=value, expected=expected))
    except (ValueError, UnicodeError, SyntaxError, MemoryError, RecursionError):
        return []
    return rows


PROJECT_SCOPE_REPLY = "All listed calls are in the selected project. Keep every input and expected return exactly as shown."


def _scope_digest(project, request, question):
    return sha256(json.dumps([project, request, question], ensure_ascii=True).encode("ascii")).hexdigest()


def scope_choice(turn):
    """An alternate answer to the first intake question on a standalone request, bound to what was displayed."""
    if (turn.get("status") != "route_question" or turn.get("answers") != [] or not turn.get("question")
            or not turn.get("id") or not turn.get("project_identity") or turn.get("source") or turn.get("previous_change")
            or turn.get("selection") or turn.get("pending_decision") or turn.get("question_about")
            or turn.get("attachment") or "review_preset" in turn or not requested_examples(turn.get("message"))):
        return None
    return dict(turn=turn["id"], scope=_scope_digest(turn["project_identity"], turn["message"], turn["question"]))


def direct_examples(state):
    trigger = state.get("trigger") or {}
    return [] if "prior_analysis" in trigger or "prior_change" in trigger else requested_examples(state.get("request"))


def _scope_confirmed(state):
    answers = state.get("answers")
    if not isinstance(answers, list) or len(answers) != 1 or not isinstance(answers[0], dict):
        return False
    answer = answers[0]
    return bool(state.get("project_identity") and answer.get("question") and answer.get("answer") == PROJECT_SCOPE_REPLY
                and answer.get("confirmed_scope") == _scope_digest(state["project_identity"], state.get("request"),
                                                                   answer["question"]))


def answers_keep_examples(state):
    """No answer, the bound scope choice, or answers that state exactly the request's examples again and nothing else.

    What was said to the question about the tests counts by what it led to: the behaviors then confirmed."""
    answers = state.get("answers")
    asked = requested_examples(state.get("request"))
    confirmed = [row["value"] for row in state.get("confirmed_behaviors") or () if "value" in row]
    if isinstance(answers, list) and asked and all(row["expected"] in confirmed for row in asked):
        answers = [row for row in answers if not (isinstance(row, dict) and row.get("about") == "tests")]
    if answers == []:
        return True
    if _scope_confirmed(state):
        return True
    examples = requested_examples(state.get("request"))
    return bool(examples and isinstance(answers, list) and answers
                and all(isinstance(a, dict) and _same(restated_examples(a.get("answer"), examples), examples)
                        for a in answers))


def keep_examples(state, words):
    """Refuse free words about a request that states exact calls and results: they may change what has to be proven, and no wording settles
    whether they do. The run is untouched. Words that state the same examples again are taken."""
    added = dict(state, answers=[*(state.get("answers") or ()), {"question": "", "answer": words}])
    if direct_examples(state) and answers_keep_examples(state) and not answers_keep_examples(added):
        raise Stop("Nothing was started, and the work so far is kept. Your request states exact calls and results, and a decision in other words may "
                   "change them. Send revise: and the whole request as it should be now, with every call and its result.", category="selection")


def _same(rows, examples):
    key = lambda row: (row["operation"], row["input"], row["expected"])
    return rows is not None and sorted(map(key, rows)) == sorted(map(key, examples))


# A fence names only the language: any other word on it could be an instruction.
_FENCE = re.compile(r"```(?:python3?|py)?[ \t]*\n(.*)\n[ \t]*```", re.S | re.I)


def _only_example_literals(module):
    """True when every literal in an answer is a call's input, its expected return or the guard's "__main__".

    Docstrings, standalone strings and assertion messages run no code, but they are text the operator wrote and can
    state another requirement. Only the values that make up the examples themselves may appear.
    """
    allowed = set()
    for node in ast.walk(module):
        parts = isinstance(node, ast.Call) and _assertion_parts(node)
        if parts and len(node.args) == 2 and not node.keywords:
            allowed.update((id(node.args[0].args[0]), id(node.args[1])))
        elif isinstance(node, ast.If) and _main_guard(node, {"unittest": "unittest"}):
            allowed.add(id(node.test.comparators[0]))
    return all(id(node) in allowed for node in ast.walk(module) if isinstance(node, (ast.Constant, ast.JoinedStr)))


def restated_examples(text, examples):
    """The examples an answer states when it is nothing but stated examples, else None.

    An answer counts in the request's own example wording, or as test text: optionally fenced code made only of
    imports of unittest and the requested modules, docstrings, a unittest.main() guard, direct unittest classes, and
    bare self.assertEqual(call("literal"), "literal") lines. The caller compares the result with the request's
    examples: an answer that changes, drops or adds any call, input or expected value never matches.
    """
    if not isinstance(text, str) or len(text) > 5000 or not examples:
        return None
    stated = requested_examples(text)
    if stated:
        return stated
    body = text.strip()
    fence = _FENCE.fullmatch(body)
    if fence:
        body = fence.group(1)
    operations = {row["operation"] for row in examples}
    modules = {name.rpartition(".")[0] for name in operations}
    body = textwrap.dedent(body)
    try:
        module = bounded_parse(body)
        # Python ignores a comment, but the operator's words in it can add a requirement. Such an answer is not a
        # restatement of the examples.
        if any(token.type == tokenize.COMMENT for token in tokenize.generate_tokens(io.StringIO(body).readline)):
            return None
    except (SyntaxError, ValueError, RecursionError, MemoryError, UnicodeError, tokenize.TokenError):
        return None
    if not _only_example_literals(module):
        return None
    imports, classes, rows = {}, [], []
    for node in module.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            if not _admit_import(node, modules, imports):
                return None
        elif isinstance(node, ast.ClassDef):
            classes.append(node)
        elif isinstance(node, ast.Expr) and _assertion_parts(node.value):
            function, value, expected = _assertion_parts(node.value)
            if not (isinstance(function.value, ast.Name) and function.value.id == "self"):
                return None
            call = node.value.args[0].func
            operation = _operation(call, imports)
            # Pasted without its import (nothing else in an answer can bind a name): a dotted requested call names
            # itself, a bare name the one requested function with that name.
            if isinstance(call, ast.Attribute) and isinstance(call.value, ast.Name) and call.value.id not in imports:
                operation = call.value.id + "." + call.attr
            elif isinstance(call, ast.Name) and call.id not in imports:
                named = [name for name in operations if name.rpartition(".")[2] == call.id]
                operation = named[0] if len(named) == 1 else ""
            rows.append(dict(operation=operation, input=value, expected=expected))
        elif not (_docstring(node) or _main_guard(node, imports)):
            return None
    if classes:
        methods = _direct_assertions(ast.Module(body=[n for n in module.body if not isinstance(n, ast.Expr)],
                                                type_ignores=[]), modules)
        if sum(1 for cls in classes for fn in cls.body if isinstance(fn, ast.FunctionDef)) != len(methods):
            return None
        for operation, assertion in methods.values():
            _, value, expected = _assertion_parts(assertion)
            rows.append(dict(operation=operation, input=value, expected=expected))
    if not rows or any(row["operation"] not in operations for row in rows):
        return None
    unique = []
    for row in rows:
        if row not in unique:
            unique.append(row)
    return unique


def describe(row):
    return f'{row["operation"]}({json.dumps(row["input"], ensure_ascii=False)}) → {json.dumps(row["expected"], ensure_ascii=False)}'


def _string_expression(node, parameter):
    """Admission only. Values come from Python executing the function, never from evaluating this tree."""
    if isinstance(node, ast.Name):
        return node.id == parameter
    if isinstance(node, ast.Constant):
        return type(node.value) is str
    return (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in _TRANSFORMS
            and not node.keywords and _string_expression(node.func.value, parameter)
            and all(_string_expression(arg, parameter) for arg in node.args))


def _function_line(module, name):
    funcs = [n for n in module.body if isinstance(n, ast.FunctionDef) and n.name == name]
    if len(funcs) != 1:
        return None
    fn, = funcs
    args = fn.args
    if (fn.decorator_list or args.defaults or args.vararg or args.kwarg or args.kwonlyargs
            or len(args.posonlyargs + args.args) != 1):
        return None
    body = fn.body[1:] if ast.get_docstring(fn, clean=False) is not None else fn.body
    if (len(body) == 1 and isinstance(body[0], ast.Return)
            and _string_expression(body[0].value, (args.posonlyargs + args.args)[0].arg)):
        return fn.lineno


def _operation(node, imports):
    if isinstance(node, ast.Name):
        return imports.get(node.id, "")
    if isinstance(node, ast.Attribute):
        prefix = _operation(node.value, imports)
        return prefix + "." + node.attr if prefix else ""
    return ""


def _docstring(node):
    return isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and type(node.value.value) is str


def _main_guard(node, imports):
    """if __name__ == "__main__": unittest.main(). Discovery imports the module under its own name: it never runs."""
    test = node.test if isinstance(node, ast.If) else None
    return bool(test and not node.orelse and len(node.body) == 1 and isinstance(test, ast.Compare)
                and isinstance(test.left, ast.Name) and test.left.id == "__name__" and len(test.ops) == 1
                and isinstance(test.ops[0], ast.Eq) and len(test.comparators) == 1
                and isinstance(test.comparators[0], ast.Constant) and test.comparators[0].value == "__main__"
                and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Call)
                and not node.body[0].value.args and not node.body[0].value.keywords
                and _operation(node.body[0].value.func, imports) == "unittest.main")


def _admit_import(node, allowed_modules, imports):
    """Record one import of unittest or a requested module under its local name. False for anything else."""
    if isinstance(node, ast.ImportFrom):
        if node.level:
            return False
        if node.module == "__future__":
            return True  # A compiler directive. Annotations, the only feature that could matter, are refused below.
        if node.module == "unittest":
            if any(alias.name != "TestCase" for alias in node.names):
                return False
        elif node.module not in allowed_modules:
            return False
    for alias in node.names:
        if isinstance(node, ast.Import):
            if alias.name not in allowed_modules | {"unittest"}:
                return False
            target = alias.name if alias.asname else alias.name.split(".")[0]
        else:
            target = node.module + "." + alias.name
        local = alias.asname or alias.name.split(".")[0]
        if (local in imports and imports[local] != target) or alias.name == "*":
            return False
        imports[local] = target
    return True


def _assertion_parts(call):
    """(assertEqual attribute, input, expected) for self.assertEqual(f("literal"), "literal"[, "message"]), else None."""
    if not (isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute) and call.func.attr == "assertEqual"
            and 2 <= len(call.args) <= 3 and len(call.args) + len(call.keywords) <= 3
            and all(k.arg == "msg" for k in call.keywords)
            and all(isinstance(v, ast.Constant) and type(v.value) is str for v in call.args[1:] + [k.value for k in call.keywords])):
        return None
    inner = call.args[0]
    if not (isinstance(inner, ast.Call) and isinstance(inner.func, (ast.Attribute, ast.Name)) and len(inner.args) == 1
            and not inner.keywords and isinstance(inner.args[0], ast.Constant) and type(inner.args[0].value) is str):
        return None
    return call.func, inner.args[0].value, call.args[1].value


def _direct_assertions(module, allowed_modules):
    """{(class, method): (operation, assertion call)}. Only transparent unittest modules: one direct equality per
    test method. Docstrings, a unittest.main() guard and a literal failure message are inert and admitted. Setup,
    helpers, redirects, rebinding and custom assertions leave the whole module uncredited."""
    found, imports, classes = {}, {}, []
    for node in module.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            if not _admit_import(node, allowed_modules, imports):
                return {}
        elif isinstance(node, ast.ClassDef):
            classes.append(node)
        elif not (_docstring(node) or isinstance(node, ast.If)):
            return {}
    for node in module.body:
        if isinstance(node, ast.If) and not _main_guard(node, imports):
            return {}
    for node in classes:
        if not (not node.decorator_list and not node.keywords and len(node.bases) == 1
                and _operation(node.bases[0], imports) == "unittest.TestCase"):
            return {}
        for fn in node.body[1:] if node.body and _docstring(node.body[0]) else node.body:
            body = fn.body[1:] if isinstance(fn, ast.FunctionDef) and len(fn.body) == 2 and _docstring(fn.body[0]) else (
                getattr(fn, "body", None))
            if not (isinstance(fn, ast.FunctionDef) and fn.name.startswith("test") and not fn.decorator_list
                    and len(body) == 1 and isinstance(body[0], ast.Expr)):
                return {}
            args = fn.args
            if (args.defaults or args.kw_defaults or args.vararg or args.kwarg or args.posonlyargs
                    or len(args.args) != 1 or args.args[0].arg != "self" or args.args[0].annotation or fn.returns):
                return {}
            assertion = body[0].value
            parts = _assertion_parts(assertion)
            if not (parts and isinstance(parts[0].value, ast.Name) and parts[0].value.id == "self"):
                return {}
            found[(node.name, fn.name)] = (_operation(assertion.args[0].func, imports), assertion)
    return found


def _direct_methods(module, allowed_modules):
    return {key: (operation, [assertion.lineno, assertion.end_lineno])
            for key, (operation, assertion) in _direct_assertions(module, allowed_modules).items()}


def observation_plan(repo, base, tree, paths, cases, examples, cfg, hidden, *, expectation=None, evolved=()):
    """Read exact Git blobs. No discovery, import, or project execution happens here.

    expectation is the one protected assertion whose expected literal the candidate changes, already checked by
    rockflow.protected_expectations to be exactly that edit. evolved are existing project tests whose edits
    rockflow.evolution accepted. No other existing test may change.
    """
    modules = {row["operation"].rpartition(".")[0] for row in examples}
    targets = {m.replace(".", "/") + ".py" for m in modules}
    existing = repo.entries(base)
    new_tests = {p for p in paths if p not in existing and test_module(p)}
    if set(paths) - targets - new_tests - ({expectation["path"]} if expectation else set()) - set(evolved):
        return {}, "The candidate also changes other source or verification assets outside the requested calls."
    tests = {path for path, _, _ in cases.values() if path in new_tests or (path in existing and path not in paths) or path in evolved}
    if any(not scoped(p, cfg.read) or p in cfg.local_read or matches(p, hidden) for p in targets | tests):
        return {}, "The project does not permit reading every source and assertion needed for these examples."

    def read(revision, path):
        return bounded_parse(repo.git("cat-file", "blob", revision + ":" + path, max_stdout=300001))

    lines = {}
    candidate_files = repo.entries(tree)
    try:
        for module in sorted(modules):
            path = module.replace(".", "/") + ".py"
            if path not in existing or path not in candidate_files:
                return {}, f"{module} needs the same tracked Python module on both revisions."
            sources = [read(rev, path) for rev in (base, tree)]
            names = {row["operation"] for row in examples if row["operation"].rpartition(".")[0] == module}
            for name in sorted(names):
                function = name.rsplit(".", 1)[1]
                both = [_function_line(source, function) for source in sources]
                if not all(both):
                    return {}, f"{name} is outside supported standalone string returns on one or both revisions."
                lines[name] = (path, both)
            # Erase only admitted function bodies from the bounded in-memory syntax trees. Changes to setup,
            # imports, defaults, sibling functions or other executable material cannot supply a passing receipt.
            for source in sources:
                for node in source.body:
                    if isinstance(node, ast.FunctionDef) and module + "." + node.name in names:
                        node.body = []
            if ast.dump(sources[0]) != ast.dump(sources[1]):
                return {}, f"{path} also changes declarations or setup outside the requested function bodies."
        plan = {}
        if expectation:
            # The approval names one literal. A new test module beside it may hold only direct assertions of the
            # requested calls: anything else could run code on import and change what other protected tests do.
            for path in sorted(new_tests):
                if not _direct_methods(read(tree, path), modules):
                    return {}, (f"{path} is not a plain direct-assertion test module. Beside a protected expectation "
                                "change, a new test module may hold only direct unittest assertions of the requested calls.")
        if expectation and expectation["label"] in cases and expectation["operation"] in lines:
            plan[expectation["label"]] = dict(file=expectation["path"], cls=expectation["cls"], method=expectation["method"],
                                              lines=expectation["span"], operation=expectation["operation"])
        for path in sorted(tests):
            methods = _direct_methods(read(tree, path), modules)
            for label, (file, cls, method) in cases.items():
                if file == path and (cls, method) in methods:
                    name, span = methods[(cls, method)]
                    if name in lines:
                        plan[label] = dict(file=file, cls=cls, method=method, lines=span, operation=name)
    except (SyntaxError, ValueError, RecursionError, UnicodeError):
        return {}, "A source or test module could not be inspected within the configured proof limits."
    if len(plan) > 64:
        return {}, "The number of direct assertions exceeds the observation limit for one candidate."
    if not plan:
        return {}, DIRECT_TESTS_NEEDED
    return dict(functions=lines, tests=plan), ""


def apply_observations(proof, examples, state, tree, problem):
    rows = []
    for pair in proof["comparisons"]:
        before, after = pair["baseline_with_tests"], pair["candidate"]
        if (not before.get("inventory_complete") or not after.get("inventory_complete") or not before.get("errors_attributed")
                or before["code"] != 1 or after["code"] != 0 or before["tree"] == tree or after["tree"] != tree):
            continue
        left, right = before.get("call_observations", {}), after.get("call_observations", {})
        for test, sides in pair["cases"].items():
            if (test not in proof["fail_to_pass"] or sides["baseline"] != "FAIL" or sides["candidate"] != "ok"
                    or test not in left or test not in right):
                continue
            path, _, case = test.partition("::")
            sites = before.get("assertion_sites", {})
            if not any(identity.endswith("." + case) and any(p == path and method == case.rsplit(".", 1)[-1]
                       for p, _, method in frames) for identity, frames in sites.items()):
                continue
            a, b = left[test], right[test]
            identity = {k: b[k] for k in ("operation", "input", "expected")}
            if (identity not in examples or any(a[k] != v for k, v in identity.items())
                    or a["actual"] == a["expected"] or b["actual"] != b["expected"]):
                continue
            rows.append(dict(**identity, original=a["actual"], candidate=b["actual"], test=test,
                             check=pair["check"], original_tree=before["tree"], candidate_tree=tree))
    missing = [describe(ex) for ex in examples if not any(all(row[k] == v for k, v in ex.items()) for row in rows)]
    proof["requested_observations"] = rows
    if missing or proof.get("incomplete") or proof.get("not_discovered"):
        reason = (problem or "; ".join(proof.get("incomplete", [])[:2]) or
                  "Each example needs the same direct equality to fail on the original and pass on the candidate.")
        proof.update(status="not_demonstrated", request_coverage="unverified", reason_code="unverified_request_scope",
                     reason=reason + (" Missing: " + "; ".join(missing) if missing else " Check evidence is incomplete."))
    else:
        proof.update(status="requested_examples_demonstrated", reason_code="observed_requested_calls",
                     request_coverage="stated_examples", observation_binding=binding(state, tree),
                     reason="The configured check observed every stated input and return value on both revisions.")


def binding(state, tree):
    result = dict(run=state["id"], policy=state["policy"], base=state["base"], candidate_tree=tree)
    if state.get("answers") and answers_keep_examples(state):
        if _scope_confirmed(state):
            result["confirmed_scope"] = state["answers"][0]["confirmed_scope"]
        else:
            result["restated_answers"] = sha256(json.dumps([a.get("answer") for a in state["answers"]],
                                                           ensure_ascii=True).encode("ascii")).hexdigest()
    return result


def binding_matches(state, proof):
    tree = state.get("candidate_tree")
    examples = direct_examples(state) if answers_keep_examples(state) else []
    rows = proof.get("requested_observations") or []
    attempt = (state.get("attempts") or [{}])[-1]
    grant = state.get("approved_call_observation") or {}
    if (grant.get("version") != 1 or grant.get("tree") != tree or grant.get("base") != state["base"]
            or grant.get("examples") != examples):
        return False
    if (not examples or not rows or not tree or tree != state.get("approved_test_tree")
            or proof.get("observation_binding") != binding(state, tree) or attempt.get("tree") != tree
            or (attempt.get("review") or {}).get("verdict") != "pass"):
        return False
    measured = []
    for row in rows:
        if (not isinstance(row, dict) or row.get("candidate_tree") != tree or not row.get("original_tree")
                or row["original_tree"] == tree or type(row.get("original")) is not str
                or row["original"] == row.get("expected") or row.get("candidate") != row.get("expected")
                or row.get("check") not in grant.get("checks", ()) or row.get("check") not in state.get("approved_check_names", ())
                or row.get("test") not in proof.get("fail_to_pass", ())):
            return False
        measured.append({k: row.get(k) for k in ("operation", "input", "expected")})
    return all(ex in measured for ex in examples) and all(ex in examples for ex in measured)
