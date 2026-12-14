"""Literal input/output examples stated by the operator, measured by a configured unittest check."""
import ast
from hashlib import sha256
import json
import re

from .core import matches, scoped
from .verification import bounded_parse, test_module


# Consume the entire request. Taking recognizable examples out of a larger instruction could drop a requirement.
_NAME = r"[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z][A-Za-z0-9_]*){1,6}"
_STRING = r'"(?:[^"\\\x00-\x1f]|\\.){0,512}"'
_CLAUSE = re.compile(rf'({_NAME})\s*\(\s*({_STRING})\s*\)\s*(?:->|→|==|(?:should |must |to )?returns?\b)\s*({_STRING})')
_PROSE = re.compile(rf'({_NAME}) (?:should |must )?return[s]? ({_STRING}) for (?:input )?({_STRING})')
_SHARED = re.compile(rf'({_NAME}) and ({_NAME})\s*[:,]\s*both (?:should |must )?return ({_STRING}) for (?:input )?({_STRING})')
DIRECT_TESTS_NEEDED = "The candidate needs a separate direct unittest equality for each example, without setup or rebinding."
_TRANSFORMS = {"lower", "upper", "casefold", "strip", "rstrip", "lstrip", "replace", "capitalize",
               "title", "swapcase", "removeprefix", "removesuffix"}


def requested_examples(text):
    if not isinstance(text, str) or len(text) > 5000:
        return []
    text = re.sub(r"^(?:please\s+)?(?:fix|correct)\s+(?:both\s+)?", "", text.strip(), count=1, flags=re.I).removesuffix(".")
    shared = _SHARED.fullmatch(text)
    clauses = []
    if shared:
        first, second, expected, value = shared.groups()
        clauses = [(name, value, expected) for name in (first, second)]
    else:
        while text and len(clauses) < 8:
            match = _CLAUSE.match(text)
            if match:
                clauses.append(match.groups())
            else:
                match = _PROSE.match(text)
                if not match:
                    return []
                name, expected, value = match.groups()
                clauses.append((name, value, expected))
            text = text[match.end():]
            if not text:
                break
            sep = re.match(r"(?:\s+and\s+|\s*;\s*|,\s*(?:and\s+)?)", text)
            if not sep or not text[sep.end():]:
                return []
            text = text[sep.end():]
        if text:
            return []
    rows = []
    try:
        for name, raw_input, raw_expected in clauses:
            value, expected = json.loads(raw_input), json.loads(raw_expected)
            if any(len(x.encode("utf-8")) > 512 for x in (value, expected)):
                return []
            if any((row["operation"], row["input"]) == (name, value) for row in rows):
                return []
            rows.append(dict(operation=name, input=value, expected=expected))
    except (ValueError, UnicodeError):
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


def answers_keep_examples(state):
    answers = state.get("answers")
    if answers == []:
        return True
    if not isinstance(answers, list) or len(answers) != 1 or not isinstance(answers[0], dict):
        return False
    answer = answers[0]
    return bool(state.get("project_identity") and answer.get("question") and answer.get("answer") == PROJECT_SCOPE_REPLY
                and answer.get("confirmed_scope") == _scope_digest(state["project_identity"], state.get("request"),
                                                                   answer["question"]))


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


def _direct_methods(module, allowed_modules):
    """Only transparent unittest modules. Setup, helpers, redirects and custom assertions stay uncredited."""
    found, imports = {}, {}
    for node in module.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            if isinstance(node, ast.ImportFrom) and (node.level or node.module not in allowed_modules):
                return {}
            for alias in node.names:
                if isinstance(node, ast.Import):
                    if alias.name not in allowed_modules | {"unittest"}:
                        return {}
                    target = alias.name if alias.asname else alias.name.split(".")[0]
                else:
                    target = node.module + "." + alias.name
                local = alias.asname or alias.name.split(".")[0]
                if (local in imports and imports[local] != target) or alias.name == "*":
                    return {}
                imports[local] = target
            continue
        if not (isinstance(node, ast.ClassDef) and imports.get("unittest") == "unittest" and
                not node.decorator_list and not node.keywords and len(node.bases) == 1
                and isinstance(node.bases[0], ast.Attribute) and node.bases[0].attr == "TestCase"
                and isinstance(node.bases[0].value, ast.Name) and node.bases[0].value.id == "unittest"):
            return {}
        for fn in node.body:
            if not (isinstance(fn, ast.FunctionDef) and fn.name.startswith("test") and not fn.decorator_list
                    and len(fn.body) == 1 and isinstance(fn.body[0], ast.Expr)):
                return {}
            args = fn.args
            if (args.defaults or args.kw_defaults or args.vararg or args.kwarg or args.posonlyargs
                    or len(args.args) != 1 or args.args[0].arg != "self" or args.args[0].annotation or fn.returns):
                return {}
            assertion = fn.body[0].value
            if not (isinstance(assertion, ast.Call) and isinstance(assertion.func, ast.Attribute)
                    and isinstance(assertion.func.value, ast.Name) and assertion.func.value.id == "self"
                    and assertion.func.attr == "assertEqual" and len(assertion.args) == 2 and not assertion.keywords):
                return {}
            call, expected = assertion.args
            if not (isinstance(call, ast.Call) and isinstance(call.func, (ast.Attribute, ast.Name))
                    and len(call.args) == 1 and not call.keywords
                    and all(isinstance(v, ast.Constant) and type(v.value) is str for v in (call.args[0], expected))):
                return {}
            found[(node.name, fn.name)] = (_operation(call.func, imports), [assertion.lineno, assertion.end_lineno])
    return found


def observation_plan(repo, base, tree, paths, cases, examples, cfg, hidden, *, expectation=None):
    """Read exact Git blobs. No discovery, import, or project execution happens here.

    expectation is the one protected assertion whose expected literal the candidate changes, already checked by
    rockflow.protected_expectations to be exactly that edit. No other existing test may change.
    """
    modules = {row["operation"].rpartition(".")[0] for row in examples}
    targets = {m.replace(".", "/") + ".py" for m in modules}
    existing = repo.entries(base)
    new_tests = {p for p in paths if p not in existing and test_module(p)}
    if set(paths) - targets - new_tests - ({expectation["path"]} if expectation else set()):
        return {}, "The candidate also changes other source or verification assets outside the requested calls."
    tests = {path for path, _, _ in cases.values() if path in new_tests or (path in existing and path not in paths)}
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
        result["confirmed_scope"] = state["answers"][0]["confirmed_scope"]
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
