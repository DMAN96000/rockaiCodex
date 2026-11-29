"""Small, editable notes scoped to the registered project policy."""
import json

from .core import Stop, load, lock, save, text


FIELDS = ("preferences", "user_decisions", "rejected_approaches", "known_issues", "verified_facts", "hypotheses")


def notes_path(engine):
    return engine.cfg.storage / ("project-notes-" + engine.policy[:16] + ".json")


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
    additions = {"user_decisions": [
        (a["question"][:500] + " — " + a["answer"][:600]) for a in state.get("answers", [])]}
    if state["status"] == "ready":
        additions["verified_facts"] = [f"Run {state['id']} produced candidate {state['commit']} from {state['base']} "
                                       f"with verification {state['verification']}."]
    if state["status"] == "analyzed":
        additions["hypotheses"] = [f"Analysis {state['id']}: {f['claim'][:600]} ({f['qualification'][:300]})"
                                   for f in state["analysis"]["findings"]]
    path = notes_path(engine)
    with lock(path.with_suffix(".lock")):
        notes = read_notes(engine)
        for field, items in additions.items():
            for item in items:
                if item not in notes[field] and len(notes[field]) < 32:
                    notes[field].append(item)
        # Keep operator edits intact when the file fills up.
        if len(json.dumps(notes, ensure_ascii=False, indent=2).encode()) < 79000:
            save(path, notes)
