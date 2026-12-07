"""The person at the dashboard, for the lab's demo, matrix and tests.

Operator does only what a person can do in the dashboard, through the same Workspace calls its buttons make:
type a request, answer the regression card, approve a candidate's checks, accept a change. It counts each of
those. It never writes a test, runs a command or edits a file. owner_applies() is the one step that is not
the operator's: the project owner changing a kept example on the target branch, outside RockFlow.
"""
from rockflow import regression_lab
from rockflow.core import Stop
from rockflow.git import GitRepo
from rockflow.regression_lab import card as cards
from rockflow.regression_lab import store

from example.regression_lab.project import PROJECT


class Operator:
    def __init__(self, home, say=None):
        self.ws = regression_lab.workspace(home)  # What the dashboard itself opens for this home.
        self.say = say or (lambda *args: None)
        self.conversation = None
        self.actions = dict(requests=0, answers=0, approvals=0, acceptances=0)

    # ------------------------------------------------------------ what the page shows
    @property
    def entry(self):
        return self.ws.project(PROJECT)

    def turn(self):
        return self.ws.turns(self.conversation)[-1]

    def run(self):
        return self.turn()["run"] or {}

    def card(self):
        return regression_lab.card_for(self.ws, self.entry, self.turn(), latest=True)

    def lab(self):
        return store.read(self.entry["storage"], self.run().get("id")) or {}

    def waiting(self):
        """True when the pilot is asking for approval to run this candidate's checks."""
        run = self.run()
        return run.get("status") == "needs_input" and bool(run.get("test_review_tree"))

    def show(self):
        card = self.card()
        run = self.run()
        self.say(cards.text(card) if card else f"(no regression card; the run is {run.get('status')}"
                 + (f": {run['error']}" if run.get("error") else "") + ")")
        return card

    # ------------------------------------------------------------ what the operator does
    def ask(self, request, *, new_conversation=True):
        if new_conversation or not self.conversation:
            self.conversation = self.ws.create_conversation(PROJECT)["id"]
        self.actions["requests"] += 1
        self.say(f"\nYOU type: {request}")
        self.ws.send(self.conversation, request)
        return self.show()

    def answer(self, key, text=None):
        card = self.card()
        label = next((cards.plain(c["label"]) for c in card["decision"]["choices"] if c["key"] == key),
                     f"(typed) {text}")
        self.actions["answers"] += 1
        self.say(f"\nYOU answer: {label}")
        result = regression_lab.decide(self.ws, self.conversation, key, text, shown=card["decision"]["token"])
        if result["send"]:
            self.ws.send(self.conversation, result["send"])
        return self.show()

    def correct(self, result):
        """Type the result you meant into the box the card always has while a candidate waits for approval."""
        return self.answer("other", result)

    def approve(self):
        """The pilot's own approval, unchanged: the exact run and tree, sent as the button sends it."""
        run = self.run()
        self.actions["approvals"] += 1
        self.say(f"\nYOU click: Approve this candidate to run checks   (sends: Run reviewed tests {run['id']} "
                 f"{run['test_review_tree'][:12]}…)")
        self.ws.send(self.conversation, f"Run reviewed tests {run['id']} {run['test_review_tree']}")
        return self.show()

    def accept(self):
        """The pilot's own acceptance, unchanged: the exact commit of the ready candidate."""
        run = self.run()
        self.actions["acceptances"] += 1
        self.say(f"\nYOU click: Review and accept… then confirm   (accepts commit {run['commit'][:12]})")
        self.ws.accept(PROJECT, run["id"], run["commit"])
        return self.show()

    def follow(self, answers=(), limit=6):
        """Go on the way the page offers: answer the card with answers in order, approve when it is offered.

        Stops at a decision with no answer left, or when nothing is waiting. Returns the last card."""
        answers = list(answers)
        card = self.card()
        for _ in range(limit):
            if card and card.get("decision") and not card["decision"]["optional"]:
                if not answers:
                    break
                key = answers.pop(0)
                card = self.answer(*key) if isinstance(key, tuple) else self.answer(key)
            elif self.waiting() and (card is None or card["approval"]):
                card = self.approve()
            else:
                break
        return card

    # ------------------------------------------------------------ not the operator
    def owner_applies(self, message):
        """The project owner applies the change RockFlow wrote out for a kept example, and commits it."""
        proposal = self.lab()["proposal"]
        self.say(f"\nPROJECT OWNER applies the written change to {proposal['file']} on {proposal['branch']} "
                 f"(outside RockFlow):\n    git apply {proposal['patch']}\n    git commit -am \"{message}\"")
        repo = GitRepo(proposal["repo"])  # As every fixture commits: no ambient signing, hooks or GIT_* variables.
        repo.git("apply", proposal["patch"])
        repo.git("commit", "-q", "-a", "-m", message)


def refused(function, *args, **kwargs):
    """The Stop a call raises, as text, or "" when it went through."""
    try:
        function(*args, **kwargs)
    except Stop as exc:
        return str(exc)
    return ""
