"""Puts a project back as it was before an accepted change, as one new commit on top. History is never rewritten.

What comes back is the exact tree the branch had before that change, which was the project's own accepted state. So it
is offered only while the branch still holds exactly what the change brought: with anything newer on top, the result
would be a mixture nobody checked, and the reason says what is in the way.

No check, review or approval is used again, so an edited project setting does not stand in the way. The project, the
branch and the exact trees must be the recorded ones.
"""
import json

from .core import Record, Stop, load, lock, now
from . import behaviors

LATER = "Later changes are on top of this one, so it cannot be taken back on its own"
ASK = "Ask for a change that takes this one out"


def recorded(engine, key):
    """The run's record, also one of earlier settings of this same project."""
    try:
        state = load(engine.status_path(key))
    except FileNotFoundError as exc:
        raise Stop(f"Unknown run {key}") from exc
    if state.get("project_identity") != engine.identity:
        return engine.status(key)  # Written before the project was recorded, or another project's: the usual rule.
    return state


def settle(engine, key):
    """Finish the record of an undo that was interrupted after the branch moved. Returns the run's record.

    The new commit is recorded before the branch moves, so what the branch holds says whether it happened."""
    state = recorded(engine, key)
    begun = state.get("undoing")
    if state.get("undo") or not begun:
        return state
    directory = engine._run_directory(key)
    try:
        repo = engine.repository(engine.cfg.repo)
        if (repo.output("merge-base", begun["commit"], begun["branch"], ok=(0, 1, 128)) != begun["commit"]
                or repo.output("rev-parse", "--verify", "-q", begun["commit"] + "^", ok=(0, 1)) != begun["previous"]):
            return state
        with lock(directory / "run.lock"):
            return _finish(engine, key, recorded(engine, key), _folder(engine, repo))
    except (Stop, OSError):
        return state


def _folder(engine, repo):
    """What is unfinished in the project's folder after an interruption, or ""."""
    try:
        repo.require_checkout_locks()
        locks = [str(path) for path in (repo.root / (repo.output("rev-parse", "--git-path", name) + ".lock") for name in ("index", "HEAD"))
                 if path.exists()]
        if locks:
            return "Git was interrupted there and left " + " and ".join(locks)
        return "The files there are not all back yet" if engine._unclean(repo) else ""
    except (Stop, OSError) as exc:
        return str(exc)[:300]


def _finish(engine, key, state, folder=""):
    if state.get("undoing") and not state.get("undo"):
        try:
            behaviors.undone(engine, key)
        except (OSError, Stop):
            pass  # The change is undone. Only the mark in the project's list is left.
        state["undo"] = dict(state.pop("undoing"), **({"folder": folder} if folder else {}))
        Record(engine._run_directory(key), state).note("undone", **{name: state["undo"][name] for name in ("commit", "previous", "branch")})
    return state


def in_history(engine, change):
    """Whether this change, or one it was built on, was undone: what follows it starts from the project as it is."""
    key = (change or {}).get("id")
    for step in range(50):
        if not key:
            return False
        try:
            state = settle(engine, key)
        except (Stop, OSError, ValueError):
            if not step:
                raise
            return False  # An earlier record is gone. Accept reads the whole chain itself.
        if state.get("undo"):
            return True
        key = ((state.get("trigger") or {}).get("prior_change") or {}).get("id")
    return False


def _accepted_onto(engine, key, commit):
    """The commit the branch had when this one was accepted, as the run's own list of events says, or ""."""
    found = ""
    try:
        with (engine._run_directory(key) / "events.jsonl").open(encoding="utf-8") as stream:
            for line in stream:
                if '"accepted"' in line:
                    event = json.loads(line)
                    if event.get("stage") == "accepted" and event.get("commit") == commit:
                        found = str(event.get("previous"))
    except (OSError, ValueError, AttributeError):
        return ""
    return found


def _in_the_way(repo, head, previous):
    """A path that would come back and that the folder has already, although Git does not count it as a change."""
    for name in repo.names("diff", "--name-only", "--no-renames", "--diff-filter=A", "-z", head, previous):
        path = repo.root / name
        if path.is_dir() and not path.is_symlink():
            return f"{name} was a file before this change and is a folder now, which cannot be put back by itself. " + ASK
        if path.exists() or path.is_symlink():
            return f"Your folder has its own {name}, which would be overwritten. Move it away first"
    return ""


def status(engine, key, *, include_diff=False):
    """Whether this accepted change can be undone now, and why not. It changes nothing in the project."""
    state, repo = settle(engine, key), engine.repository(engine.cfg.repo)
    report = dict(run=key, possible=False, undone=state.get("undo"), reason="", later=[])
    acceptance = state.get("acceptance") or {}
    if state.get("undo"):
        return dict(report, reason="This change was undone before")
    if state.get("status") != "ready" or acceptance.get("status") != "accepted" or acceptance.get("commit") != state.get("commit"):
        return dict(report, reason="Only an accepted change can be undone")
    ref, commit, previous = acceptance["branch"], acceptance["commit"], str(acceptance.get("previous"))
    if engine.cfg.base not in (ref, ref.replace("refs/heads/", "", 1)):
        return dict(report, reason="This change was accepted into another branch than the project uses now")
    try:
        head = repo.output("rev-parse", "--verify", "-q", "--end-of-options", ref, ok=(0, 1))
        trees = [repo.output("rev-parse", "--verify", "-q", "--end-of-options", rev + "^{tree}", ok=(0, 1)) for rev in (head or ref, commit, previous)]
        report.update(branch=ref, head=head, commit=commit, previous=previous)
        if not all((head, *trees)) or trees[1] != state.get("candidate_tree"):
            return dict(report, reason="The project's history no longer holds this change as it was accepted")
        # Written down twice when it was accepted, and Accept only moves the branch forward.
        if previous != _accepted_onto(engine, key, commit) or previous == commit or repo.output("merge-base", previous, commit, ok=(0, 1)) != previous:
            return dict(report, reason="The record of what the project was before this change no longer fits its history")
        if repo.output("merge-base", commit, head, ok=(0, 1)) != commit:
            return dict(report, reason="The project no longer contains this change")
        if trees[0] != trees[1]:
            later = repo.output("log", "--format=%h %s", "--first-parent", "-n", "5", commit + ".." + head).splitlines()
            return dict(report, later=later, reason=LATER + ". If the newest one is an accepted change, you can undo that one first. Or a"
                        + ASK[1:])
        if repo.output("symbolic-ref", "-q", "HEAD", ok=(0, 1)) != ref:
            return dict(report, reason=f"The project has another branch open. Open {ref.replace('refs/heads/', '', 1)} first")
        repo.require_checkout_locks()
        if engine._unclean(repo):
            return dict(report, reason="The project's folder has changes that are not committed. Commit or remove them first")
        if engine._operation_in_progress(repo):
            return dict(report, reason="A Git operation is not finished in the project's folder. Finish it first")
        blocked = _in_the_way(repo, head, previous)
        if blocked:
            return dict(report, reason=blocked)
        report.update(possible=True, tree=trees[2], reason="The project goes back to what it was before this change")
        if include_diff:
            report["files"] = repo.names("diff", "--name-only", "--no-renames", "-z", head, previous)
            try:
                report["diff"] = repo.diff(head, previous, complete=True)
            except Stop:
                report["diff"] = ""  # Too long or not text. The files are named, and what comes back is exact all the same.
    except (Stop, OSError) as exc:
        return dict(report, possible=False, reason=str(exc)[:600])
    return report


def undo(engine, key, head, tree):
    """Undo an accepted change. head and tree: the commit the person saw it would be undone on, and what would come back."""
    settle(engine, key)
    directory = engine._run_directory(key)
    with lock(directory / "run.lock"):
        report = status(engine, key)
        if not report["possible"]:
            raise Stop(report["reason"])
        if (report["head"], report["tree"]) != (head, tree):
            raise Stop("The project changed since this was shown. Look at it again before undoing")
        state, repo = recorded(engine, key), engine.repository(engine.cfg.repo)
        title = " ".join((state.get("commit_message") or state.get("request") or key).split("\n")[0].split())[:60]
        made = repo.commit(report["tree"], head, f"Undo: {title}\n\nPuts back what commit {report['commit']} changed.\n", repo.root)

        def unchanged():
            if engine._unclean(repo) or engine._operation_in_progress(repo):
                raise Stop("The project's folder changed. Look at it again before undoing")

        # Written down first: an interruption after the branch moved is finished from it (see settle).
        state["undoing"] = dict(time=now(), commit=made, previous=head, branch=report["branch"])
        Record(directory, state).note("undoing", commit=made, previous=head, branch=report["branch"])
        try:
            with repo.locked_checkout(report["branch"]) as index:
                repo.fast_forward_checkout(index, report["branch"], head, made, unchanged, reflog="RockFlow undo: fast-forward")
        except (Stop, OSError) as exc:
            if repo.head(report["branch"]) != head:
                raise Stop("The undo was interrupted: " + str(exc)[:600]) from exc
            raise Stop("Nothing was undone, because Git could not put the project's folder back: " + str(exc)[:600]) from exc
        return _finish(engine, key, state)["undo"]
