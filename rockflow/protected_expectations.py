"""One approved edit to a protected test expectation: the string a direct assertion expects for a requested call.

A request can state a call, its input and the return it should have. When a protected unittest already asserts a
different return for that same call and input, no candidate can satisfy both. This module finds that assertion on
the pinned revision, recognises the one edit that replaces only its expected string literal with the requested
value, and binds the operator's approval and the measured evidence to the project, the base, the exact candidate
and the check configuration. It reads exact Git blobs and never imports or runs project code.
"""
import ast
from hashlib import sha256
import json
import re

from .requested_checks import _direct_assertions
from .verification import bounded_parse, test_module

VERSION = 1
REPLY = "Approve protected expectation"
MAX_FILES = 400  # Test modules read for one request. A larger eligible suite is not searched, and no edit is offered.
# One plain quoted string: no prefix, no continuation, no adjacent literal.
_LITERAL = re.compile(r'"(?:[^"\\\r\n]|\\.)*"|\'(?:[^\'\\\r\n]|\\.)*\'')
EDIT_FIELDS = ("path", "test", "label", "line", "operation", "input", "old", "new")


def _bindings(nodes):
    """Every name a statement could bind, at any depth. Deliberately broad: a doubt disqualifies the module."""
    names = set()
    for node in nodes:
        for child in ast.walk(node):
            if isinstance(child, ast.Name) and isinstance(child.ctx, (ast.Store, ast.Del)):
                names.add(child.id)
            elif isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                names.add(child.name)
            elif isinstance(child, (ast.Import, ast.ImportFrom)):
                names.update(alias.asname or alias.name.split(".")[0] for alias in child.names)
            elif isinstance(child, (ast.Global, ast.Nonlocal)):
                names.update(child.names)
            elif isinstance(child, ast.arg):
                names.add(child.arg)
    return names


def direct_assertions(module, modules):
    """{(class, method): (operation, assertion call)} for each direct equality on a requested module's function.

    Only the plain imports of the requested modules and of unittest are read, and any other binding of the names
    they define disqualifies the whole module. A method counts under the rules requested checks already use: one
    statement, self.assertEqual(function("literal"), "literal"), in an undecorated unittest.TestCase class. Other
    tests and setup may be present. They are pinned content, and the call observer decides what a run showed.
    """
    allowed = set(modules) | {"unittest"}
    kept = [node for node in module.body
            if (isinstance(node, ast.Import) and all(alias.name in allowed for alias in node.names))
            or (isinstance(node, ast.ImportFrom) and not node.level and node.module in modules)]
    classes = [node for node in module.body if isinstance(node, ast.ClassDef)]
    names = _bindings(kept)
    if names & _bindings(node for node in module.body if not any(node is other for other in kept)):
        return {}
    found = {}
    for cls in classes:
        for fn in cls.body:
            if not (isinstance(fn, ast.FunctionDef) and fn.name.startswith("test")):
                continue
            reduced = ast.Module(body=[*kept, ast.ClassDef(name=cls.name, bases=cls.bases, keywords=cls.keywords,
                                                           body=[fn], decorator_list=cls.decorator_list)],
                                 type_ignores=[])
            direct = _direct_assertions(reduced, set(modules)).get((cls.name, fn.name))
            # Narrower than requested checks admit for new tests: an edit to a protected test is offered only for
            # the one plain shape (no docstring, no message, unittest.TestCase spelled out).
            if (direct and direct[0] and len(fn.body) == 1 and len(direct[1].args) == 2 and not direct[1].keywords
                    and isinstance(cls.bases[0], ast.Attribute) and isinstance(cls.bases[0].value, ast.Name)
                    and cls.bases[0].value.id == "unittest"):
                found[(cls.name, fn.name)] = None if (cls.name, fn.name) in found else direct
    return {key: value for key, value in found.items() if value}


def _rows(path, source, modules):
    """Direct assertions in one test module blob, each with the exact byte range of its expected literal."""
    try:
        if len(source) > 300000 or source.startswith(b"\xef\xbb\xbf"):
            return []
        module = bounded_parse(source.decode("utf-8"))
        lines = source.splitlines(keepends=True)
        rows = []
        for (cls, method), (operation, assertion) in sorted(direct_assertions(module, modules).items()):
            call, expected = assertion.args
            if expected.lineno != expected.end_lineno or expected.lineno > len(lines):
                continue
            start = sum(map(len, lines[:expected.lineno - 1])) + expected.col_offset
            end = start + expected.end_col_offset - expected.col_offset
            token = source[start:end].decode("utf-8")
            if not _LITERAL.fullmatch(token) or ast.literal_eval(token) != expected.value:
                continue
            rows.append(dict(path=path, cls=cls, method=method, test=f"{cls}.{method}", label=f"{path}::{cls}.{method}",
                             line=expected.lineno, span=[assertion.lineno, assertion.end_lineno], operation=operation,
                             input=call.args[0].value, old=expected.value, start=start, end=end))
        return rows
    except (SyntaxError, ValueError, RecursionError, UnicodeError, MemoryError):
        return []


def pinned(repo, base, examples, eligible):
    """Protected direct assertions on the pinned revision that expect another return for a requested call and input.

    eligible(path) is the engine's rule for which tracked test modules a mandatory check runs and the project lets
    RockFlow read. Each row carries the requested value as "new".
    """
    wanted = {(row["operation"], row["input"]): row["expected"] for row in examples}
    modules = {operation.rpartition(".")[0] for operation, _ in wanted}
    leaves = {operation.rpartition(".")[2].encode("utf-8") for operation, _ in wanted}
    tracked = repo.entries(base)
    rows = []
    found = sorted(p for p in tracked if test_module(p) and tracked[p] in ("100644", "100755") and eligible(p))
    if len(found) > MAX_FILES:
        return []  # Not all of them can be read, so a second assertion pinning the call could go unseen. None is offered.
    for path in found:
        source = repo.git("cat-file", "blob", base + ":" + path, max_stdout=300001)
        if not any(leaf in source for leaf in leaves):
            continue
        for row in _rows(path, source, modules):
            requested = wanted.get((row["operation"], row["input"]))
            if requested is not None and requested != row["old"]:
                rows.append(dict(row, new=requested))
    return rows


def describe(edit):
    """The edit in one sentence: where it is, the call, and both values."""
    return (f'{edit["path"]} line {edit["line"]} ({edit["test"]}): {edit["operation"]}({json.dumps(edit["input"], ensure_ascii=False)}) '
            f'is expected to return {json.dumps(edit["old"], ensure_ascii=False)}; the candidate expects '
            f'{json.dumps(edit["new"], ensure_ascii=False)}')


def conflict(edit):
    """Why a request and a protected assertion cannot both hold, in one sentence."""
    return (f'The request asks {edit["operation"]}({json.dumps(edit["input"], ensure_ascii=False)}) to return '
            f'{json.dumps(edit["new"], ensure_ascii=False)}, and a protected test pins '
            f'{json.dumps(edit["old"], ensure_ascii=False)}: {edit["path"]} line {edit["line"]} ({edit["test"]})')


def staged(repo, base, tree, row):
    """Why the candidate's copy of a protected test is not the supported edit. Empty when it is exactly that edit.

    Supported means byte for byte the pinned file with one token replaced: the expected string literal of the pinned
    assertion, now one plain string literal equal to the requested value. A deleted, skipped, renamed or reworded
    test, another assertion, a changed input, a comment, or a different value all fail this.
    """
    path = row["path"]
    before, after = repo.entries(base).get(path), repo.entries(tree).get(path)
    if after is None:
        return f"it removes the protected test file {path}"
    if before != after:
        return f"it changes the file mode of {path}"
    old = repo.git("cat-file", "blob", base + ":" + path, max_stdout=300001)
    new = repo.git("cat-file", "blob", tree + ":" + path, max_stdout=300001)
    prefix, suffix = old[:row["start"]], old[row["end"]:]
    if len(new) < len(prefix) + len(suffix) or not new.startswith(prefix) or not new.endswith(suffix):
        return (f"it changes more of {path} than the expected value on line {row['line']}. Only that one string "
                "literal may change: tests cannot be removed, skipped, reworded or added to here")
    try:
        token = new[len(prefix):len(new) - len(suffix)].decode("utf-8")
        value = ast.literal_eval(token) if _LITERAL.fullmatch(token) else None
    except (ValueError, SyntaxError, UnicodeError):
        value = None
    if type(value) is not str:
        return f"the new expected value on line {row['line']} of {path} is not one plain string literal"
    if value != row["new"]:
        return (f"the new expected value on line {row['line']} of {path} is {json.dumps(value, ensure_ascii=False)}, "
                f"not the requested {json.dumps(row['new'], ensure_ascii=False)}")
    # Read the candidate's module again from nothing: the same test must still be the same direct call.
    modules = {row["operation"].rpartition(".")[0]}
    again = [r for r in _rows(path, new, modules) if (r["cls"], r["method"]) == (row["cls"], row["method"])]
    if len(again) != 1 or (again[0]["operation"], again[0]["input"], again[0]["old"]) != (
            row["operation"], row["input"], row["new"]):
        return f"{row['test']} in {path} is no longer one direct assertion of the same call and input"
    return ""


def edit_view(row):
    return {field: row[field] for field in EDIT_FIELDS}


def grant(run, project, base, tree, checks, names, edit):
    """What an approval covers. Its digest changes with the project, base, candidate, check configuration or edit."""
    body = dict(version=VERSION, run=run, project=project, base=base, tree=tree, checks=checks,
                check_names=sorted(names), edit={field: edit[field] for field in EDIT_FIELDS})
    return dict(body, digest=sha256(json.dumps(body, sort_keys=True, ensure_ascii=True).encode("ascii")).hexdigest())


def reply(review):
    return f"{REPLY} {review['run']} {review['digest']}"


def question(review, statements):
    return ("Candidate checks have not run. This candidate changes one protected test expectation, which needs your "
            "approval: " + describe(review["edit"]) + ", the value you requested. Nothing else in that file changes. "
            + " ".join(statements) + " Review the complete diff, including the source change. To approve this exact "
            "expectation change and run the configured checks and baseline comparison on this exact candidate, "
            "reply: " + reply(review))


def original_problem(originals, owner, identity, base, names):
    """Why the original suite cannot serve as the starting point. Empty when all of it passed on the base.

    originals maps each selected check to its result on the original revision. owner is the check whose discovery
    runs the pinned test, which must have passed there by name. Every other selected check must have passed too: a
    suite that is already red could hide what the changed expectation does.
    """
    for name in sorted(names):
        row = originals.get(name) or {}
        if row.get("tree") != base:
            return f"{name} has no result on the reviewed base"
        if row.get("code") != 0 or row.get("error") or (name == owner and not row.get("inventory_complete")):
            return (f"the original suite does not pass on the original revision ({name} did not pass there), so a "
                    "changed expectation could not be told apart from an existing failure")
    if owner not in names:
        return "the check that runs the protected test is not among the checks for this candidate"
    if (originals[owner].get("unittest_outcomes") or {}).get(identity, {}).get("status") != "ok":
        return f"{identity} did not run and pass on the original revision"
    return ""


def attach(proof, review, originals, owner, identity):
    """Record what the isolated runs showed for the approved edit. Evidence that falls short is not a demonstration.

    Three observations are required: every configured check passed on the original revision with the pinned
    assertion passing, the revised assertion failed on the original because the call returned the pinned value
    instead of the requested one, and the same assertion passed on the exact candidate. A missing test, an error, a
    skip or a green candidate suite alone supplies none of them.
    """
    edit = review["edit"]
    record = dict(edit=edit, approval=review["digest"],
                  binding={field: review[field] for field in ("run", "project", "base", "tree", "checks", "check_names")},
                  original_suite=dict(check=owner, tree=review["base"], test=identity,
                                      checks={name: (originals.get(name) or {}).get("code") for name in review["check_names"]},
                                      status=((originals.get(owner) or {}).get("unittest_outcomes") or {}).get(
                                          identity, {}).get("status", "not_reported")))
    proof["protected_expectation"] = record
    problem = original_problem(originals, owner, identity, review["base"], review["check_names"])
    row = next((r for r in proof.get("requested_observations", []) if r.get("test") == edit["label"]
                and (r.get("operation"), r.get("input"), r.get("expected")) == (edit["operation"], edit["input"], edit["new"])),
               None)
    if row:
        record["revised_assertion"] = dict(check=row["check"], expected=row["expected"],
                                           original_tree=row["original_tree"], original_returned=row["original"],
                                           candidate_tree=row["candidate_tree"], candidate_returned=row["candidate"])
        if not problem and row["original"] != edit["old"]:
            problem = (f"the original returned {json.dumps(row['original'], ensure_ascii=False)}, not the pinned "
                       f"{json.dumps(edit['old'], ensure_ascii=False)}")
    elif not problem:
        problem = ("the revised assertion was not observed failing on the original for the expected value and "
                   "passing on the candidate")
    if problem and proof.get("status") == "requested_examples_demonstrated":
        proof.update(status="not_demonstrated", reason_code="protected_expectation_unproven", request_coverage="unverified",
                     reason="The approved expectation change is unproven: " + problem + ".")
    return problem


def binding_matches(state, proof, project, checks):
    """True only while the approval and its evidence still describe this project, base, candidate and checks."""
    approved, record = state.get("approved_expectation") or {}, proof.get("protected_expectation") or {}
    tree, edit = state.get("candidate_tree"), approved.get("edit")
    if not tree or not isinstance(edit, dict) or set(edit) != set(EDIT_FIELDS) or record.get("edit") != edit:
        return False
    current = grant(state.get("id"), project, state.get("base"), tree, checks, state.get("approved_check_names") or [], edit)
    if not (current["digest"] == approved.get("digest") == record.get("approval") and tree == state.get("approved_test_tree")
            and record.get("binding") == {field: current[field] for field in ("run", "project", "base", "tree", "checks", "check_names")}):
        return False
    suite, revised = record.get("original_suite") or {}, record.get("revised_assertion") or {}
    passed = suite.get("checks")
    return (proof.get("status") == "requested_examples_demonstrated" and edit["label"] in proof.get("fail_to_pass", ())
            and suite.get("tree") == state.get("base") and suite.get("status") == "ok" and isinstance(passed, dict)
            and sorted(passed) == current["check_names"] and suite.get("check") in passed
            and all(type(code) is int and code == 0 for code in passed.values())
            and revised.get("candidate_tree") == tree and revised.get("original_tree") not in (None, tree)
            and revised.get("original_returned") == edit["old"] != edit["new"]
            and revised.get("candidate_returned") == edit["new"] == revised.get("expected"))
