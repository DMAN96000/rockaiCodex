"""Small, editable notes scoped to the registered project.

Notes are kept under the project's stable identity (repository and run storage), so editing the
base branch, checks or scope keeps them. Notes written before that were kept under the execution
policy; that file is still read while it matches the current settings, and is never rewritten.
"""
import json

from .core import Stop, load, lock, save, text


FIELDS = ("preferences", "user_decisions", "rejected_approaches", "known_issues", "verified_facts", "hypotheses")


def identity_notes_path(engine):
    """Where notes are written: one file per project identity in its run storage."""
    return engine.cfg.storage / ("project-notes-" + engine.identity[:16] + ".json")


def legacy_notes_path(engine):
    """Where notes were kept before the stable identity: one file per execution policy."""
    return engine.cfg.storage / ("project-notes-" + engine.policy[:16] + ".json")


def notes_path(engine):
    """The notes file in use: the identity file, or an earlier file for the current settings until the first write."""
    path = identity_notes_path(engine)
    if not path.exists() and legacy_notes_path(engine).exists():
        return legacy_notes_path(engine)
    return path


def carry_notes(engine):
    """Copy notes kept for the current settings into the identity file before those settings change.

    The earlier file is left exactly as it was. Returns the identity file when it now exists.
    """
    path = identity_notes_path(engine)
    if not path.exists() and legacy_notes_path(engine).exists():
        with lock(path.with_suffix(".lock")):
            if not path.exists():
                save(path, read_notes(engine))
    return path if path.exists() else None


def read_notes(engine):
    path = notes_path(engine)
    if not path.exists():
        return {key: [] for key in FIELDS}
    if path.stat().st_size > 80000:
        raise Stop(f"Project notes exceed 80 KB: {path}")
    data = load(path)
    if not isinstance(data, dict) or data.keys() - set(FIELDS):
        raise Stop(f"Unknown project notes fields in {path}")
    for field in FIELDS:
        items = data.setdefault(field, [])
        if not isinstance(items, list) or len(items) > 32:
            raise Stop(f"Use up to 32 notes under {field}")
        for item in items:
            text(item, field, 1600)
    return data


def remember(engine, state):
    # Which earlier item a follow-up meant is not a decision about the project, so it is not kept as one.
    additions = {"user_decisions": [
        (a["question"][:500] + " — " + a["answer"][:600]) for a in state.get("answers", []) if a.get("about") != "reference"]}
    if state["status"] == "ready":
        additions["verified_facts"] = [f"Run {state['id']} produced candidate {state['commit']} from {state['base']} "
                                       f"with verification {state['verification']}."]
    if state["status"] == "analyzed":
        additions["hypotheses"] = [f"Analysis {state['id']}: {f['claim'][:600]} ({f['qualification'][:300]})"
                                   for f in state["analysis"]["findings"]]
    path = identity_notes_path(engine)
    with lock(path.with_suffix(".lock")):
        notes = read_notes(engine)
        for field, items in additions.items():
            for item in items:
                if item not in notes[field] and len(notes[field]) < 32:
                    notes[field].append(item)
        # Keep operator edits intact when the file fills up.
        if len(json.dumps(notes, ensure_ascii=False, indent=2).encode()) < 79000:
            save(path, notes)
