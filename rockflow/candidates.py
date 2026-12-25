"""Keep the source of every candidate, apart from what was ever said about it.

A candidate is staged in its own Git worktree on a task branch that stays at the base until the candidate is ready.
Until then only that worktree's index names its tree, so losing the checkout could lose the work. keep() therefore
records each staged candidate twice, outside the checkout:

- a commit in the project repository under refs/rockflow/candidates/<run>, with the run's base as first parent and
  the previously kept candidate as second. No branch, tag or remote names it, and Git never collects it;
- a complete binary patch beside the run record, with its digest, which needs only the base commit.

What is kept is source. The record names no check result, review or approval, and grants nothing: recovering it leads
to a new run that is checked, reviewed and approved again. Nothing here moves a branch or deletes a kept candidate.
"""
from hashlib import sha256
import os
from pathlib import Path
import re
import tempfile

from .core import Stop, load, now, save

REFS = "refs/rockflow/candidates/"
RECORD, PATCH = "candidate.json", "candidate.patch"
# Fixed, so no diff or apply setting of the user or the repository changes what is written or applied.
FORMAT = ("--binary", "--full-index", "--no-renames", "--no-color", "--no-ext-diff", "--no-textconv", "--src-prefix=a/",
          "--dst-prefix=b/", "--unified=3", "--ignore-submodules=none", "--submodule=short", "--diff-algorithm=myers")
APPLY = ("--whitespace=nowarn",)
_NAME, _MAIL = "RockFlow", "rockflow@localhost"
_OBJECT = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")


def patch(repo, base, tree):
    """The complete change from base to tree, applicable with git apply."""
    return repo.git("diff", *FORMAT, base, tree)


def keep(record, repo, tree):
    """Record this staged candidate durably. A failure is noted in the run and never stops its work."""
    state, directory = record.state, record.directory
    base = state["base"]
    try:
        if tree == repo.head(base + "^{tree}"):
            return None  # Nothing is staged. An earlier candidate stays kept.
        earlier = _load(directory)
        ref = REFS + state["id"]
        pinned = verify(repo, ref + "^{commit}")
        if earlier and earlier["tree"] == tree and earlier["commit"] == pinned and _patch_problem(directory, earlier) == "":
            return earlier
        content = patch(repo, base, tree)
        parents = ["-p", base] + (["-p", pinned] if pinned else [])
        env = {f"GIT_{who}_{field}": value for who in ("AUTHOR", "COMMITTER")
               for field, value in (("NAME", _NAME), ("EMAIL", _MAIL))}
        commit = repo.output("commit-tree", tree, *parents, "-F", "-", env=env, data=(
            f"RockFlow candidate of run {state['id']}\n\nKept source only. Not reviewed, approved or accepted by this "
            f"commit.\nBase: {base}\n").encode())
        repo.git("update-ref", ref, commit, pinned or "0" * len(commit))
        _write(directory / PATCH, content)
        kept = dict(version=1, run=state["id"], project_identity=state.get("project_identity"), base=base, tree=tree,
                    commit=commit, ref=ref, paths=repo.names("diff", "--name-only", "--no-renames", "-z", base, tree),
                    patch=PATCH, patch_sha256=sha256(content).hexdigest(),
                    configuration=dict(policy=state.get("policy"), context=state.get("execution_context"),
                                       checks=state.get("check_settings")),
                    created=(earlier or {}).get("created") or now(), updated=now())
        save(directory / RECORD, kept)
    except (Stop, OSError, ValueError, KeyError, TypeError) as exc:
        record.note("candidate_not_kept", tree=tree, reason=str(exc)[:500])
        return None
    record.note("candidate_kept", tree=tree, ref=ref, patch_sha256=kept["patch_sha256"])
    return kept


def _write(path, content):
    fd, name = tempfile.mkstemp(dir=path.parent, prefix=path.name)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def _load(directory):
    try:
        kept = load(directory / RECORD)
    except (OSError, ValueError):
        return None
    fields = ("run", "base", "tree", "commit", "ref", "patch_sha256")
    return kept if isinstance(kept, dict) and all(isinstance(kept.get(f), str) for f in fields) and isinstance(
        kept.get("paths"), list) else None


def _patch_problem(directory, kept):
    """Why the patch file cannot stand for the kept candidate, or "" when it matches its digest."""
    try:
        content = (directory / PATCH).read_bytes()
    except OSError:
        return "The kept patch file is missing."
    return "" if sha256(content).hexdigest() == kept["patch_sha256"] else "The kept patch file does not match its digest."


def verify(repo, rev):
    return repo.output("rev-parse", "--verify", "-q", "--end-of-options", rev, ok=(0, 1)) or None


def _complete(repo, base, tree):
    """Whether the repository still holds the tree with every file it changes from base, not only its top object."""
    if not verify(repo, tree + "^{tree}"):
        return False
    try:
        rows = repo.git("diff-tree", "-r", "-z", "--no-renames", base + "^{tree}", tree).split(b"\0")[::2]
        blobs = {row.split()[3] for row in rows if row and row.split()[1] not in (b"160000", b"000000")}
        checked = repo.git("cat-file", "--batch-check", data=b"\n".join(sorted(blobs)) + b"\n") if blobs else b""
    except Stop:
        return False
    return not any(line.endswith(b" missing") for line in checked.splitlines())


def recorded_tree(state):
    """The one tree a run record names as its candidate: the reviewed one of a ready run, else the last staged one."""
    tree = state.get("candidate_tree") if state.get("status") in ("ready", "finalizing") else state.get("checkpoint")
    return tree if isinstance(tree, str) and _OBJECT.fullmatch(tree) else None


def find(repo, directory, state):
    """What can be recovered of a run's candidate, and from where. Read-only.

    {"tree", "base", "paths", "sources": repository and patch as far as each still holds this exact tree,
    "problems", "patch_sha256"}, or None when the run never staged one. A source that does not match is named as a
    problem and never used.
    """
    tree, base = recorded_tree(state), state.get("base")
    if tree is None or not isinstance(base, str):
        return None
    kept = _load(directory)
    found = dict(tree=tree, base=base, sources=[], problems=[], paths=[], patch_sha256=None)
    has_base = verify(repo, base + "^{commit}") is not None
    if not has_base:
        found["problems"].append(f"The base commit {base[:12]} is no longer in the repository.")
    if has_base and tree == repo.head(base + "^{tree}"):
        return None
    if has_base and _complete(repo, base, tree):
        found["sources"].append("repository")
        found["paths"] = repo.names("diff", "--name-only", "--no-renames", "-z", base, tree)
    elif has_base:
        found["problems"].append("The candidate's files are no longer in the repository.")
    if kept and kept["tree"] == tree and kept["base"] == base:
        problem = _patch_problem(directory, kept)
        if problem:
            found["problems"].append(problem)
        else:
            found["sources"].append("patch")
            found["paths"] = found["paths"] or kept["paths"]
            found["patch_sha256"] = kept["patch_sha256"]
    elif (directory / RECORD).exists():
        found["problems"].append("The kept candidate record does not describe this run's candidate.")
    return found


def export(repo, directory, state):
    """The candidate's exact patch, as bytes. From the kept file when it matches its digest, else read from Git."""
    found = find(repo, directory, state)
    if found and "patch" in found["sources"]:
        return (directory / PATCH).read_bytes()
    if found and "repository" in found["sources"]:
        return patch(repo, found["base"], found["tree"])
    raise Stop("This run has no candidate." if not found else "The candidate cannot be recovered. "
               + " ".join(found["problems"]), category="integrity")


def restore(repo, directory, state):
    """Make sure Git holds the candidate's exact tree, rebuilding it from the kept patch if it must. Moves no ref.

    A rebuilt tree that is not the recorded one is refused: only the exact candidate is ever recovered.
    """
    found = find(repo, directory, state)
    if not found:
        raise Stop("This run has no candidate to recover.")
    if verify(repo, found["base"] + "^{commit}") is None or not found["sources"]:
        raise Stop("The candidate cannot be recovered. " + " ".join(found["problems"]), category="integrity")
    if "repository" in found["sources"]:
        return found
    with tempfile.TemporaryDirectory(prefix="recover-", dir=directory) as temp:
        env = {"GIT_INDEX_FILE": str(Path(temp) / "index")}
        repo.git("read-tree", found["base"], env=env)
        try:
            repo.git("apply", "--cached", *APPLY, env=env, data=(directory / PATCH).read_bytes())
        except Stop as exc:
            raise Stop(f"The kept patch does not apply to its base. Nothing was recovered. {exc}", category="integrity") from exc
        rebuilt = repo.output("write-tree", env=env)
    if rebuilt != found["tree"]:
        raise Stop(f"The kept patch rebuilds {rebuilt[:12]}, not the recorded candidate {found['tree'][:12]}. Nothing "
                   "was recovered.", category="integrity")
    return dict(found, sources=["repository", *found["sources"]])


COMPARED = {
    "same_base": "The target is still at the commit this candidate was built on.",
    "applies": "The target has moved. The candidate's changes still apply to it exactly, as a new candidate that has "
               "not been checked there.",
    "conflicts": "The target has moved, and the candidate's changes do not apply to it as they are.",
    "contained": "The target already has the content of every file this candidate changes.",
    "unknown": "The candidate could not be compared with the target.",
}


def compare(repo, directory, state, target):
    """Whether the candidate could be reintroduced on target, a commit. Nothing is applied, staged or moved."""
    found = restore(repo, directory, state)
    base, tree = found["base"], found["tree"]
    moved = repo.names("diff", "--name-only", "--no-renames", "-z", base, target)
    both = sorted(set(moved).intersection(found["paths"]))
    if target == base:
        status = "same_base"
    elif not repo.names("diff", "--name-only", "--no-renames", "-z", tree, target, "--", *found["paths"]):
        status = "contained"
    else:
        with tempfile.TemporaryDirectory(prefix="compare-", dir=directory) as temp:
            env = {"GIT_INDEX_FILE": str(Path(temp) / "index")}
            repo.git("read-tree", target, env=env)
            try:
                repo.git("apply", "--cached", "--check", *APPLY, env=env, data=patch(repo, base, tree))
                status = "applies"
            except Stop as exc:
                if exc.category != "git_tool":
                    raise
                status = "conflicts"
    return dict(status=status, message=COMPARED[status], base=base, target=target, changed_in_both=both)


def listed(repo):
    """{run id: kept commit} of every candidate the repository keeps, also when a run's records are gone."""
    rows = repo.output("for-each-ref", "--format=%(refname) %(objectname)", REFS).splitlines()
    return {name[len(REFS):]: commit for name, commit in (row.split(" ") for row in rows)}


def describe(report):
    """What of a candidate still counts, one line each: its source, then every kind of evidence it had."""
    source = report["source"]
    files = f"{len(source['paths'])} file" + "s" * (len(source["paths"]) != 1)
    lines = [f"Implementation: preserved ({files})" if source["recoverable"] else
             "Implementation: cannot be recovered. " + " ".join(source["problems"])]
    for row in report["evidence"]:
        if row["counts"] == "none":
            continue
        because = " and ".join(row["because"])
        if row["because"] == ["the checks"] and report["changed_checks"]:
            because = "; ".join(report["changed_checks"])
            why = f" ({because})"
        else:
            why = f" (after {because} changed)" if because else ""
        lines.append(f"{row['label']}: {row['recorded']}, {row['counts']}{why}")
    if report.get("changed_by_hand"):
        lines.append("Its kept checkout holds changes staged by hand. Checking it again starts from those; the exported "
                     "patch is the recorded candidate")
    comparison = report.get("comparison")
    if comparison:
        lines.append("Target branch: " + comparison["message"] + (
            " Changed in both: " + ", ".join(comparison["changed_in_both"][:6]) + "."
            if comparison["status"] == "conflicts" and comparison.get("changed_in_both") else ""))
    return lines
