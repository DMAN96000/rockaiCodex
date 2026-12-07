"""The regression lab: an additive, opt-in layer over the pilot's regression verification.

It adds no test framework. The examples are the project's own literal example file, run by the project's
own harness under its mandatory unittest check, through the engine's own check runner and permission rule.
The lab is off unless <dashboard home>/regression-lab.json says {"enabled": true}; with it off,
workspace() returns the pilot's Workspace and the dashboard asks the lab for nothing else.

What it adds, in the order a change meets it:

    before approval   the candidate's example is run on the unchanged project (which needs no approval) and
                      the result read from that run is confirmed by running it. The card states the pair
                      the operator is about to approve: today's result and the result after the change.
                      An example that cannot show anything is asked again once without the operator.
                      An example an accepted change kept that is gone or different is one question first.
    after the run     one card: what was checked, whether it failed before and passes after, whether it runs
                      next time, what to decide; kept examples the change breaks, named by the request they
                      came from; and, when switched on, rows held back from the implementer

It keeps no list of kept examples: the example file on the target branch and the pilot's accepted run
records are read each time. It never approves, never accepts, never edits an example and never writes a run
record. The engine and rockflow/workspace.py are not changed for it.
"""
from ..core import Stop
from ..workspace import AUTOMATIC, Workspace
from . import card as _card
from . import gate, store
from .card import markdown, plain
from .gate import MARK, decide

__all__ = ["LabWorkspace", "card_for", "decide", "enabled", "markdown", "plain", "sent_by_lab", "workspace"]

enabled = store.enabled


class LabWorkspace(Workspace):
    """The pilot's Workspace with the lab looking on around send(). Everything else is inherited unchanged."""

    def send(self, conversation_id, message, model=AUTOMATIC, selection=None, attachment=None, *, review=None):
        gate.guard(self, conversation_id, message)  # Refuses; never permits anything the pilot would not.
        trusted = gate.snapshot(self, conversation_id)  # The lab's record, before any candidate code can run.
        state = super().send(conversation_id, message, model, selection, attachment, review=review)
        follow = gate.after_send(self, conversation_id, trusted=trusted)
        if follow:
            # A run of the unchanged project showed the example cannot show anything: ask again once, as a
            # separate request. The lab looks at that attempt too, and whatever it finds goes to the operator:
            # this is the only place a request is sent for the lab, and it sends one.
            try:
                state = super().send(conversation_id, follow, model)
            except Stop:
                return state  # Not started. The card of the first attempt offers to start it.
            gate.after_send(self, conversation_id, retry=False)
        return state


def workspace(home=None):
    """The Workspace for a dashboard home: the pilot's own, or LabWorkspace when the lab is on for that home."""
    plain_workspace = Workspace(home)
    return LabWorkspace(home) if store.enabled(plain_workspace.home) else plain_workspace


def sent_by_lab(message):
    """(the operator's own words, what the lab added) for a request the lab sent again, else (message, "")."""
    words, found, note = str(message).partition(MARK)
    return (words.strip(), note.strip()) if found else (message, "")


def card_for(workspace, entry, turn, latest=False):
    """The lab's card for one task view from Workspace.turns, or None. Reads records only.

    latest says the task is the conversation's last one: only then can a card offer to start a request that
    an answer composed and that never started.
    """
    run = turn.get("run")
    if not run or not entry or entry.get("error") or not store.enabled(workspace.home):
        return None
    lab = store.read(entry["storage"], run.get("id"))
    card = _card.build(run, lab, branch=str(entry.get("base") or "the target branch"),
                       damaged=lab is None and store.damaged(entry["storage"], run.get("id")), latest=latest)
    if card and lab:
        card["details"].append(("Lab record", str(store.run_directory(entry["storage"], run["id"]))))
    return card
