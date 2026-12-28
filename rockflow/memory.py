"""Small, editable notes scoped to the registered project.

Notes are kept under the project's stable identity (repository and run storage), so editing the
base branch, checks or scope keeps them. Notes written before that were kept under the execution
policy; that file is still read while it matches the current settings, and is never rewritten.
"""
import json

from .attachments import attached
from .continuity import ASSUMED
from .core import Stop, load, lock, save, text


FIELDS = ("preferences", "user_decisions", "rejected_approaches", "known_issues", "verified_facts", "hypotheses")


def identity_notes_path(engine):
    """Where notes are written: one file per project identity in its run storage."""
    return engine.cfg.storage / ("project-notes-" + engine.identity[:16] + ".json")


def legacy_notes_path(engine):
    """Where notes were kept before the stable identity: one file per execution policy."""
    paths = [engine.cfg.storage / ("project-notes-" + policy[:16] + ".json") for policy in (
        engine.policy, *sorted(engine.same_policies - {engine.policy}))]
    return next((path for path in paths if path.exists()), paths[0])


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


NOTE_CHARS = 1600  # The most one note may hold; read_notes() refuses a longer one.


def _clipped(value, limit):
    flat = " ".join(str(value).split())
    return flat if len(flat) <= limit else flat[:limit - 1].rstrip() + "…"


def hypothesis(state, number, finding):
    """One analysis finding as a project note: never more than a lead, its kind stated and its qualification kept.

    An assumption (labelled, or recorded with the basis "assumed") says so in words, so a later reader cannot take
    it for a decision or a verified fact. The qualification is kept whole whenever the note can hold it; one too
    long to keep is cut with a mark that says where the rest is, never silently.
    """
    assumed = bool(ASSUMED.match(finding["claim"])) or finding.get("basis") == "assumed"
    kind = "assumption, not evidence" if assumed else (finding.get("basis") or "model finding") + ", not verified"
    head = f"Analysis {state['id']}, finding {number} ({kind}): "
    claim = _clipped(finding["claim"], 600)
    room = NOTE_CHARS - len(head) - len(claim) - len(" Qualification: ")
    qualification = " ".join(str(finding["qualification"]).split())
    if len(qualification) > room:
        marker = f"… (shortened; the full qualification is in analysis {state['id']})"
        qualification = qualification[:room - len(marker)].rstrip() + marker
    return head + claim + " Qualification: " + qualification


def remember(engine, state):
    """Add what a finished run leaves to the project's notes.

    A clarification answer is not kept as a project decision: it settled one request, and a later conversation
    could otherwise read it as a decision the operator made for the project. Decisions are what the operator
    writes in the notes. An analysis adds its findings as hypotheses only, never as decisions or verified facts.
    Screenshot feedback adds none: what an image showed once is not something to tell later requests about the project.
    """
    additions = {}
    if state["status"] == "ready":
        additions["verified_facts"] = [f"Run {state['id']} produced candidate {state['commit']} from {state['base']} "
                                       f"with verification {state['verification']}."]
    if state["status"] == "analyzed" and not attached(state):
        additions["hypotheses"] = [hypothesis(state, number, finding)
                                   for number, finding in enumerate(state["analysis"]["findings"], 1)]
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
