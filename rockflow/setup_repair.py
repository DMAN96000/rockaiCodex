"""Move one registered literal input using only a pinned harness's supported JSON reader."""
import ast
from collections import Counter
from copy import deepcopy
import os
from pathlib import PurePosixPath
import re

from .case_data import literal_cases
from .core import Stop, matches, scoped
from .git import edit, safe_file
from .verification import _discovery, measures_inventory, module_command, test_module


def require_clean(repo, base, old, new, module):
    if repo.git("status", "--porcelain", "--untracked-files=all"):
        raise Stop("The target has local changes. Repair needs the registered files on a clean start revision.")
    if repo.head("HEAD") != base:
        raise Stop("The target moved beyond the pinned repair revision.")
    for name in (old, module):
        path = safe_file(repo.root, name)
        if not path.is_file():
            raise Stop(f"The checked-out {name} is missing or differs from its tracked revision.")
        with path.open("rb") as stream:
            data = stream.read(65537)
        if len(data) > 65536 or data != repo.git("cat-file", "blob", base + ":" + name, max_stdout=65536):
            raise Stop(f"The checked-out {name} differs from the pinned revision or exceeds the repair limit.")
    if os.path.lexists(repo.root / new) or repo.git("check-ignore", "--stdin", "-z", data=new.encode() + b"\0", ok=(0, 1)):
        raise Stop(f"The destination {new} exists locally or is ignored. Repair cannot replace it.")


def reader_change(source, module, old, new):
    """Replace one path expression inside json.loads(Path(...).read_text()), retaining every other byte."""
    try:
        parsed = ast.parse(source)
    except (SyntaxError, ValueError, RecursionError) as exc:
        raise Stop("The tracked harness could not be inspected.") from exc
    pathlib_import = any(isinstance(n, ast.ImportFrom) and n.module == "pathlib" and not n.level
                         and any(a.name == "Path" and not a.asname for a in n.names) for n in parsed.body)
    json_import = any(isinstance(n, ast.Import) and any(a.name == "json" and not a.asname for a in n.names)
                      for n in parsed.body)
    if not pathlib_import or not json_import:
        raise Stop("Repair supports harnesses that import the standard pathlib Path and json reader.")

    def shape(expr):
        return ast.dump(ast.parse(expr, mode="eval").body)
    supported = {shape(f"Path({old!r})")}
    filename = PurePosixPath(old).name
    if PurePosixPath(old).parent == PurePosixPath(module).parent:
        supported.update([shape(f"Path(__file__).with_name({filename!r})"),
                          shape(f"Path(__file__).parent / {filename!r}"),
                          shape(f"Path(__file__).resolve().parent / {filename!r}")])
    # A single-use module constant is also a literal reader. Leave every reference and assertion intact.
    names = Counter(n.id for n in ast.walk(parsed) if isinstance(n, ast.Name))
    constants_by_name = {n.targets[0].id: n.value for n in parsed.body if isinstance(n, ast.Assign)
                         and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)
                         and names[n.targets[0].id] == 2 and ast.dump(n.value) in supported}
    loader = shape("json.loads")
    readers = []
    for node in ast.walk(parsed):
        if not (isinstance(node, ast.Call) and ast.dump(node.func) == loader and len(node.args) == 1):
            continue
        read = node.args[0]
        if isinstance(read, ast.Call) and isinstance(read.func, ast.Attribute) and read.func.attr == "read_text":
            path = read.func.value
            if isinstance(path, ast.Name):
                path = constants_by_name.get(path.id)
            if path is not None and ast.dump(path) in supported:
                readers.append(path)
    constants = [n for n in ast.walk(parsed) if isinstance(n, ast.Constant) and n.value in (old, filename)]
    if len(readers) != 1 or len(constants) != 1:
        raise Stop("The registered harness needs one unambiguous literal Path reader for its JSON examples.")
    expression = ast.get_source_segment(source, readers[0])
    if not expression or "\n" in expression or source.count(expression) != 1:
        raise Stop("The harness path expression cannot be changed independently.")
    if ast.dump(readers[0]) == shape(f"Path({old!r})"):
        return expression, f"Path({new!r})"
    depth = len(PurePosixPath(module).parts) - 1
    return expression, f"(Path(__file__).resolve().parents[{depth}] / {new!r})"


def repair_plan(raw, cfg, repo, base):
    indexes = [i for i, c in enumerate(cfg.checks) if c.always]
    if len(indexes) != 1 or sum(bool(c.regression_cases) for c in cfg.checks) != 1:
        raise Stop("Repair needs one registered mandatory unittest check.")
    idx = indexes[0]
    check = cfg.checks[idx]
    old = check.regression_cases
    files = repo.entries(base)
    if old and files.get(old) != "100644":
        raise Stop(f"{old} must be a regular tracked file on the start revision. Restore the intended examples through project review, then prepare repair on that revision.")
    if not old.startswith("tests/") or not measures_inventory(check) or check.visibility != "visible":
        raise Stop("Repair supports a visible mandatory unittest check with its examples under tests/.")
    if not (check.protect_baseline_tests or matches(old, check.protected_paths)):
        raise Stop("The registered input is outside the supported protected-test migration.")
    new = PurePosixPath(old).name
    if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*\.json", new):
        raise Stop("The destination must be a literal JSON filename.")
    name = check.case_test_class.rsplit(".", 1)[0]
    discovery = _discovery(check.argv)
    modules = [p for p in files if p.endswith(".py") and (module_command(discovery, p) or (None, None))[1] == name]
    if len(modules) != 1 or files[modules[0]] != "100644":
        raise Stop("The registered test class must map to one regular tracked discovery module.")
    module = modules[0]
    if (any(not scoped(p, cfg.read) or p in cfg.local_read for p in (old, module))
            or new in cfg.local_read or not scoped(new, ["*"])):
        raise Stop("A repair input is local-only or outside the project's tracked read scope.")
    if any(matches(new, c.protected_paths) or new in dict(c.literal_choices)
           or (c is not check and any(matches(p, c.protected_paths) or p in dict(c.literal_choices)
                                      for p in (old, module))) for c in cfg.checks):
        raise Stop("Another protected asset or registered input conflicts with this repair.")
    if any(p.split("/")[0].casefold() == new.casefold() for p in files):
        raise Stop(f"The destination {new} already exists on the start revision.")
    require_clean(repo, base, old, new, module)
    rows = literal_cases(repo, base, old)
    if not rows:
        raise Stop("The tracked examples are empty. Repair needs an existing named case it can verify.")
    raw_source = repo.git("cat-file", "blob", base + ":" + module, max_stdout=65000)
    if len(raw_source) > 65000:
        raise Stop("The registered harness exceeds the repair inspection limit.")
    try:
        source = raw_source.decode("utf-8")
    except UnicodeError as exc:
        raise Stop("The registered harness must be UTF-8.") from exc
    before, after = reader_change(source, module, old, new)
    desired = deepcopy(raw)
    item = desired["checks"][idx]
    item["regression_cases"] = new
    # Retain protected paths, including the old location, and prevent future ordinary edits to the harness.
    baseline_protected = check.protect_baseline_tests and (module.startswith("tests/") or test_module(module))
    if not matches(module, check.protected_paths) and not baseline_protected:
        item.setdefault("protected_paths", []).append(module)
    if not scoped(new, cfg.read):
        desired["read"].append(new)
    desired["write"] = [p for p in desired["write"] if p != old]
    if not scoped(new, desired["write"]):
        desired["write"].append(new)
    methods = [check.case_test_class + ".test_" + row["id"] for row in rows]
    return desired, idx, module, dict(old=old, new=new, before=before, after=after, methods=methods)


def stage_repair(repo, checkout, base, module, repair):
    old, new = repair["old"], repair["new"]
    require_clean(repo, base, old, new, module)
    edit(repo, checkout, [dict(path=module, old=repair["before"], new=repair["after"])], [module], [module])
    repo.git("mv", "--", old, new, cwd=checkout)
    paths = sorted((old, new, module))
    tree = repo.output("write-tree", cwd=checkout)
    original = repo.git("cat-file", "blob", base + ":" + module)
    changed = original.replace(repair["before"].encode(), repair["after"].encode(), 1)
    if (repo.output("rev-parse", base + ":" + old) != repo.output("rev-parse", tree + ":" + new)
            or repo.git("cat-file", "blob", tree + ":" + module) != changed or old in repo.entries(tree)):
        raise Stop("The candidate did not preserve the case bytes and exact harness substitution.")
    return paths
