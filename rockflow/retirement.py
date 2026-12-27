"""Existing tests that describe behavior the owner asked to remove, in a project that protects them.

The implementer never writes these edits. RockFlow compares the original with the candidate, finds the tests that use
a function, class or constant the candidate no longer defines, and writes the only change offered: a test that uses
nothing else of the program goes, and a test that also checks something else loses just the assertions about what was
removed. A test that cannot be separated that way is named and stops the run (see propose).

The owner decides once, on a digest of the exact candidate and of these tests (see grant). What the change claims is
then proven, reviewed and accepted like any other change to existing tests (rockflow.evolution).
"""
import ast
from collections import namedtuple
import copy
import re

from . import evolution
from .core import Stop, matches, scoped
from .verification import discovered_module, measures_inventory, test_module

VERSION = 1
REPLY = "Remove these tests"

# names: what the candidate no longer defines. files: {path: new content, or None for a file that goes}. rows: one for
# each changed test, as evolution.Plan has them. pruned: {path: names its imports lose}. stuck: [(test or file, why not)].
Proposal = namedtuple("Proposal", "names files rows pruned stuck")
NOTHING = Proposal(frozenset(), {}, [], {}, [])


class _Stuck(Exception):
    """Why a module's tests cannot be separated: (test or file, reason)."""


def asked(wording):
    """Whether the request speaks of removing something. The candidate and the owner's yes decide the rest."""
    return bool(evolution._RETIRE.search(wording))


def closed(repo, revision, settings, hidden):
    """The existing test modules this may be proposed for: run by a visible mandatory unittest discovery, inside the
    owner's read and write scope, and no part of a hidden check, a UI probe or another check's own command."""
    checks = settings.checks
    supported = [c for c in checks if measures_inventory(c) and c.baseline and c.visibility == "visible" and not c.ui_probe
                 and tuple(c.argv[1:4]) == ("-m", "unittest", "discover")]
    if not supported or any(c.regression_cases for c in checks):
        return frozenset()
    return frozenset(
        path for path, mode in repo.entries(revision).items()
        if test_module(path) and mode == "100644" and scoped(path, settings.read) and scoped(path, settings.write)
        and path not in settings.local_read and not matches(path, hidden)
        and any(discovered_module(c, path) for c in supported) and not any(
            evolution._named_in(c, path) or path in dict(c.literal_choices)
            or (c.visibility == "hidden" and evolution._depends(c, path))
            or (c.ui_probe and matches(path, c.protected_paths)) for c in checks))


def propose(repo, base, tree, changed, modules, checks=()):
    """The Proposal for one candidate, read from Git blobs alone. The same two trees always give the same one."""
    entries = repo.entries(base)
    removed, _ = evolution._removed_names(repo, base, tree, changed, entries, repo.entries(tree))
    names = frozenset(name for _, name in removed.names)
    if not names:
        return NOTHING
    found = Proposal(names, {}, [], {}, [])
    for path in sorted(modules):
        source = repo.git("cat-file", "blob", base + ":" + path, max_stdout=2000001)
        if not any(name.encode("utf-8") in source for name in names):
            continue
        try:
            module = evolution.read_module(source)
            content, rows, pruned = _separate(path, module, removed)
        except _Stuck as exc:
            found.stuck.append(exc.args)
            continue
        except (evolution.Refused, SyntaxError, ValueError, RecursionError, MemoryError):
            found.stuck.append((path, "RockFlow cannot read this test file"))
            continue
        if not rows:
            continue
        if evolution._imported(repo, base, path, entries, checks):
            found.stuck.append((path, "other code imports or loads this test file"))
            continue
        found.files[path], found.pruned[path] = content, pruned
        found.rows.extend(rows)
    return found


def _lost_imports(nodes, removed):
    """[(import statement, the aliases of it that name something removed)]"""
    found = []
    for node in nodes:
        if isinstance(node, ast.ImportFrom) and not node.level:
            gone = [alias for alias in node.names if evolution._defined(removed, f"{node.module}.{alias.name}")]
            if gone:
                found.append((node, gone))
    return found


def _names(node):
    """(the names this statement reads or changes, the names it assigns)"""
    names = [part for part in ast.walk(node) if isinstance(part, ast.Name)]
    grown = {id(part.target) for part in ast.walk(node) if isinstance(part, ast.AugAssign)}
    return ({part.id for part in names if not isinstance(part.ctx, ast.Store) or id(part) in grown},
            {part.id for part in names if isinstance(part.ctx, ast.Store)})


def _values(function):
    """The local names that only ever hold a written-out text, number or the like: no call can change those."""
    plain, stored = set(), []
    for node in ast.walk(function):
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant):
            plain.update(id(target) for target in node.targets)
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            stored.append(node)
    return {node.id for node in stored} - {node.id for node in stored if id(node) not in plain}


def _linked(function, shared):
    """{local name: every name that can hold the same value or something that changes it}, by what is assigned from what."""
    groups = {name: {name} for name in shared}
    for node in ast.walk(function):
        if isinstance(node, (ast.Assign, ast.AnnAssign, ast.NamedExpr)):
            read, written = _names(node)
        elif isinstance(node, (ast.For, ast.withitem)):
            into, source = (node.target, node.iter) if isinstance(node, ast.For) else (node.optional_vars, node.context_expr)
            if into is None:
                continue
            read, written = _names(source)[0], _names(into)[1]
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and _names(node.func.value)[0] & shared:
            read, written = _names(node)[0], set()  # What a list is given can be reached through the list.
        else:
            continue
        together = set().union(*(groups[name] for name in (read | written) & shared))
        for name in together:
            groups[name] = together
    return groups


def _narrow(label, module, function, removed):
    """The statements of a test that are only about what was removed, when the rest stands and still asserts.

    A local name belongs to the removed code (lost) or to other code (results) once a statement about that code
    assigned it, or read it and so may have changed it, also through another name for it. A statement about both cannot
    be cut.
    """
    stored = evolution._stored(function)[0]
    shared = _names(function)[1] - _values(function)
    groups = _linked(function, shared)

    def changed(read):
        return set().union(*(groups[name] for name in read & shared))

    head = ast.Module(body=[], type_ignores=[])
    head.body = [ast.Expr(value=node) for node in [*function.decorator_list, *function.args.defaults]]
    if evolution._uses(module, head, removed)[0]:
        raise _Stuck(label, "its decorator uses what was removed")
    dropped, lost, results = [], set(), set()
    for statement in evolution._body(function):
        used, other, _ = evolution._uses(module, statement, removed, stored)
        read, written = _names(statement)
        asserts = evolution._asserts_something(statement)
        rest = other or bool(read & results)
        imported = _lost_imports([statement], removed)
        if not (used or imported or read & lost or _lost_imports(ast.walk(statement), removed)):
            if isinstance(statement, ast.Assign):
                results, lost = results - written, lost - written
            if rest:
                results |= written | (set() if asserts and not other else changed(read))
            continue
        plain = (isinstance(statement, (ast.Expr, ast.Assert)) or evolution._raises(statement)
                 or (isinstance(statement, ast.Assign) and all(isinstance(t, ast.Name) for t in statement.targets))
                 or (imported and len(imported[0][1]) == len(statement.names)))
        if rest or not plain:
            raise _Stuck(label, f"line {statement.lineno} is about what was removed and about something else")
        dropped.append(statement)
        lost |= written | (set() if asserts and not used else changed(read)) | {alias.asname or alias.name for _, gone in imported for alias in gone}
    kept = [statement for statement in evolution._body(function) if not any(statement is other for other in dropped)]
    if not any(evolution._asserts_something(node) for statement in kept for node in ast.walk(statement) if isinstance(node, ast.stmt)):
        raise _Stuck(label, "it also runs other code of the program, and nothing would be left that checks it")
    return dropped


def _separate(path, module, removed):
    """(new content or None, rows, names its imports lose) of one module, or _Stuck with the first test in the way."""
    rows, gone, cuts, imports = [], set(), [], {}
    lost = _lost_imports(module.tree.body, removed)
    for key, function in module.methods.items():
        label = f"{path}::{'.'.join(key)}"
        used, other, asserts = evolution._uses(module, function, removed)
        used |= {alias.name for _, aliases in _lost_imports(ast.walk(function), removed) for alias in aliases}
        if not used:
            continue
        row = dict(path=path, key=key, was=key, units=[], removed_names=sorted(used))
        if asserts and not other:
            shared = evolution._shared_fixtures(module, key)
            if shared:
                raise _Stuck(label, f"it runs with the setup, teardown or inherited code of {shared}, which can check more "
                                    "than the test itself shows")
            rows.append(dict(row, change="retired"))
            gone.add(id(function))
        else:
            dropped = _narrow(label, module, function, removed)
            rows.append(dict(row, change="narrowed", dropped=[evolution._segment(module, node) for node in dropped]))
            gone.update(map(id, dropped))
    shared_code = [node for node in module.tree.body if not isinstance(node, ast.ClassDef)]
    for node in module.tree.body:
        if isinstance(node, ast.ClassDef):
            shared_code += [ast.Expr(value=part) for part in [*node.bases, *(k.value for k in node.keywords), *node.decorator_list]]
            shared_code += [item for item in node.body if (node.name, getattr(item, "name", "")) not in module.methods]
    top = {id(node) for node, _ in lost}
    for node in shared_code:
        if evolution._uses(module, node, removed)[0] or (id(node) not in top and _lost_imports(ast.walk(node), removed)):
            raise _Stuck(path, "code its tests share uses what was removed" + (f" (line {node.lineno})" if hasattr(node, "lineno") else ""))
    if not rows:
        if lost:
            raise _Stuck(path, "it imports what was removed, although no test in it is about that")
        return None, [], ()

    # A class that keeps no test and nothing but plain values goes too, unless something else in the file names it.
    for node in module.tree.body:
        if not isinstance(node, ast.ClassDef):
            continue
        mine = [item for item in node.body if (node.name, getattr(item, "name", "")) in module.methods]
        if mine and all(id(item) in gone for item in mine):
            if any(getattr(part, "id", None) == node.name or getattr(part, "attr", None) == node.name or getattr(part, "value", None) == node.name
                   for part in ast.walk(module.tree)):
                raise _Stuck(f"{path}::{node.name}", "every test of this class would go, and other code in the file uses the class")
            gone.difference_update(map(id, mine))
            gone.add(id(node))
    for node, aliases in lost:
        rest = [alias for alias in node.names if not any(alias is other for other in aliases)]
        if rest:
            imports[id(node)] = ast.ImportFrom(module=node.module, names=rest, level=0)
        else:
            gone.add(id(node))

    def rebuilt(nodes):
        result = []
        for node in nodes:
            if id(node) in gone:
                cuts.append((node, None))
                continue
            if id(node) in imports:
                cuts.append((node, imports[id(node)]))
                node = imports[id(node)]
            elif isinstance(node, ast.ClassDef) or (isinstance(node, evolution._FUNCTIONS) and node.name.startswith("test")):
                node = copy.copy(node)
                node.body = rebuilt(node.body)
            result.append(node)
        return result

    expected = rebuilt(module.tree.body)
    pruned = tuple(sorted({alias.name for _, aliases in lost for alias in aliases}))
    if not any(isinstance(item, evolution._FUNCTIONS) and item.name.startswith("test")
               for node in expected if isinstance(node, ast.ClassDef) for item in node.body) and all(map(_leftover, expected)):
        return None, rows, pruned
    content = _cut(module.source, cuts)
    # The text is only used when it reads as exactly the tree meant: every other statement is the original's.
    try:
        exact = evolution._same(expected, ast.parse(content).body)
    except (SyntaxError, ValueError):
        exact = False
    if not exact:
        raise _Stuck(path, "its lines cannot be separated without rewriting other tests")
    return content, rows, pruned


def _leftover(node):
    """What a test file without tests may still hold and be of no use: imports, a docstring, the main guard."""
    return (isinstance(node, (ast.Import, ast.ImportFrom)) or (isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant))
            or (isinstance(node, ast.If) and isinstance(node.test, ast.Compare) and getattr(node.test.left, "id", "") == "__name__"))


def _cut(source, cuts):
    """source without the lines of each node, or with one import in its place. A comment directly above goes with it."""
    lines = source.split(b"\n")
    for node, instead in sorted(cuts, key=lambda cut: cut[0].lineno, reverse=True):
        first = min([node.lineno, *(part.lineno for part in getattr(node, "decorator_list", ()))]) - 1
        last = node.end_lineno
        if not instead and isinstance(node, ast.ImportFrom):
            del lines[first:last]  # A comment above an import can be the file's own.
            continue
        if instead:
            end = b"\r" if lines[last - 1].endswith(b"\r") else b""
            names = [alias.name + (" as " + alias.asname if alias.asname else "") for alias in instead.names]
            text = ([f"from {instead.module} import {', '.join(names)}"] if last - first == 1 else
                    [f"from {instead.module} import (", *(f"    {name}," for name in names), ")"])
            lines[first:last] = [line.encode("utf-8") + end for line in text]
            continue
        margin = lines[first][:len(lines[first]) - len(lines[first].lstrip())]
        while first and lines[first - 1].startswith(margin + b"#"):
            first -= 1
        if isinstance(node, (ast.ClassDef, *evolution._FUNCTIONS)):
            if first and not lines[first - 1].strip():
                while first and not lines[first - 1].strip():
                    first -= 1
            else:
                while last < len(lines) - 1 and not lines[last].strip():
                    last += 1
        del lines[first:last]
    return b"\n".join(lines)


def stuck(proposal):
    """One sentence on the tests in the way, for the owner."""
    shown = [f"{label}: {why}" for label, why in proposal.stuck[:8]]
    more = f"; and {len(proposal.stuck) - 8} more" if len(proposal.stuck) > 8 else ""
    return "This change removes " + ", ".join(sorted(proposal.names)[:8]) + (
        ", and existing tests that need it cannot be separated safely: ") + "; ".join(shown) + more


def grant(run, project, base, tree, checks, names, plan):
    """What the owner's yes covers. Its digest changes with the project, base, candidate, checks or any of the tests."""
    body = dict(version=VERSION, run=run, project=project, base=base, tree=tree, checks=checks, check_names=sorted(names),
                inventory=plan.inventory(), tests=plan.tests(), removed=plan.removed)
    return dict(body, digest=evolution.digest(body))


def reply(review):
    if not all(isinstance(review.get(field), str) for field in ("run", "digest")):
        raise Stop("The recorded question about these tests is damaged. Start a fresh request.")
    return f"{REPLY} {review['run']} {review['digest']}"


def unnamed(review, wording):
    """The removed names the request does not mention, in any spelling with spaces or underscores."""
    said = re.sub(r"[\s_-]+", "", wording).casefold()
    return [name for name in review["removed"] if name.replace("_", "").casefold() not in said]


def statement(review, wording):
    """The decision in plain words: which tests, why, and what stays."""
    names = review["removed"]
    rows = [row["test"] + (" is removed" if row["change"] == "retired" else " keeps its other checks and loses: "
                           + "; ".join(line[:200] for line in row["removed_checks"][:6])) for row in review["tests"]
            if row["change"] in ("retired", "narrowed")]
    extra = unnamed(review, wording)
    return (f"You asked to remove something, and this candidate removes {', '.join(names)}. "
            + ("This existing test describes" if len(rows) == 1 else f"These {len(rows)} existing tests describe")
            + " that behavior: " + ". ".join(rows[:30]) + (f". And {len(rows) - 30} more, all in the diff" if len(rows) > 30 else "")
            + ". Every other test stays exactly as it is."
            + (f" Your request does not mention {', '.join(extra)}: check that you want it gone." if extra else ""))


def question(review, wording):
    return (statement(review, wording) + " Nothing has run yet. Review the complete diff. To remove exactly these tests and run the "
            "configured checks on this exact candidate, reply: " + reply(review))


def binding_matches(state, project, checks, plan):
    """True only while the owner's yes still describes this project, base, candidate, checks and tests."""
    approved = state.get("approved_retirement") or {}
    tree = state.get("candidate_tree")
    current = grant(state.get("id"), project, state.get("base"), tree, checks, state.get("approved_check_names") or [], plan)
    paths = {row["test"].split("::")[0] for row in current["tests"] if row["change"] in ("retired", "narrowed")}
    return (bool(tree) and tree == state.get("approved_test_tree") and approved.get("digest") == current["digest"]
            and paths == set(state.get("retired_tests") or ()))
