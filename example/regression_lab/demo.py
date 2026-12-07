"""The regression lab on the fictional Initiatives board, start to finish, in about three minutes.

    python -m example.regression_lab.demo                 the whole story in a temporary directory
    python -m example.regression_lab.demo --keep DIR      the same, and DIR is kept so the dashboard can open it
    python -m example.regression_lab.demo --fresh DIR     only create the board in DIR, to type the report yourself

Setup is assumed done: the board already has a mandatory check, an owner-written example harness and an example
file. The model is a scripted test double (example.regression_lab.model). Git, the board's own unittest runs,
the tree-bound approval to run a candidate's checks and the separate acceptance are the pilot's, unchanged, and
real. Every line marked YOU is something a person does in the dashboard; the demo does it through the same
Workspace calls the dashboard's buttons make. Every claim it prints is checked: a claim that does not hold ends
the demo with a non-zero exit.
"""
import argparse
from pathlib import Path
import sys
import tempfile

from rockflow.git import GitRepo
from rockflow.regression_lab import card as cards

from example.regression_lab import model, project
from example.regression_lab.project import IN_PLACE, PROJECT, REPLACED, REPORT, STEPS, TODAY
from example.regression_lab.session import Operator, refused


class Demo:
    def __init__(self, out=print):
        self.out, self.failed = out, []

    def title(self, text):
        self.out("\n" + "=" * 100 + "\n" + text + "\n" + "=" * 100)

    def say(self, text):
        self.out("\n".join(("    " + line) if line and not line.startswith(("YOU", "PROJECT OWNER")) else line
                           for line in str(text).split("\n")))

    def check(self, claim, holds):
        self.out(f"    [{'ok' if holds else 'NOT TRUE'}] {claim}")
        if not holds:
            self.failed.append(claim)

    def card(self, card, headline):
        self.check(f'the card reads "{headline}"', bool(card) and cards.plain(card["headline"]) == headline)


def candidate_checks(run):
    """Checks RockFlow ran on this run's candidate trees (never the unchanged project)."""
    return sum(1 for attempt in run.get("attempts", []) for check in attempt.get("checks", []))


def story(root, out=print):
    demo = Demo(out)
    root = Path(root)

    # ------------------------------------------------------------------ 1
    demo.title("1. An ordinary bug report. You never write a test or run a command.")
    you = Operator(project.create(root / "board"), demo.say)
    repo = GitRepo(root / "board" / PROJECT)
    start = repo.head("main")
    card = you.ask(REPORT)
    demo.card(card, "This example shows your problem on the unchanged project")
    demo.check("RockFlow wrote the example itself: " + cards.plain(card["rows"][0][1]), STEPS in card["rows"][0][1])
    demo.check("before asking you anything it ran the unchanged board and saw the duplicate: " + TODAY,
               TODAY in card["rows"][1][1])
    demo.check("the candidate's checks have not run: this runner is not an approved isolated one, so the pilot "
               "asks for your approval of this exact candidate", you.waiting() and candidate_checks(you.run()) == 0)
    card = you.approve()
    demo.card(card, "Fix demonstrated")
    run = you.run()
    proof = run["attempts"][-1].get("proof") or {}
    demo.check("the pilot itself counted the same named example failing before and passing after: "
               + ", ".join(proof.get("fail_to_pass", [])), any("edit_keeps_one_entry" in n for n in proof.get("fail_to_pass", [])))
    held = [row for row in you.lab()["outcome"]["held_out"]]
    demo.check(f"{len(held)} rows the model never saw were run on the approved candidate, and every one holds "
               "(renamed inputs pass; yesterday's wrong result is rejected)",
               bool(held) and all(row["verdict"] == "holds" for row in held))
    demo.check("main has not moved", repo.head("main") == start)
    card = you.accept()
    demo.card(card, "Fix demonstrated and kept")
    demo.check("main is now exactly the candidate you accepted", repo.head("main") == run["commit"])
    demo.check("the example is in the board's example file on main, where its mandatory check runs it",
               "edit_keeps_one_entry" in repo.output("show", "main:" + project.CASES))

    # ------------------------------------------------------------------ 2
    demo.title("2. Weeks later, a different request quietly brings the bug back.")
    accepted = repo.head("main")
    card = you.ask(model.REINTRODUCE)
    card = you.follow()
    demo.card(card, "Blocked: this change brings back a problem that was fixed")
    demo.check("the card names the request the kept example came from", REPORT[:40] in card["rows"][0][1])
    demo.check("the pilot blocked the candidate; it cannot be accepted", you.run()["status"] == "blocked"
               and bool(refused(you.ws.accept, PROJECT, you.run()["id"], you.run().get("commit") or "0" * 40)))
    card = you.answer("keep_old")
    demo.check("you kept the earlier behavior; main has not moved", repo.head("main") == accepted)

    # ------------------------------------------------------------------ 3
    demo.title("3. A deliberate behavior change that the kept example contradicts.")
    card = you.ask(model.MARK_EDITED)
    demo.card(card, "One question before this change is checked")
    demo.check("nothing was approved or run for this candidate", candidate_checks(you.run()) == 0)
    card = you.answer("update_kept")
    demo.check("RockFlow did not rewrite the kept example; it wrote the exact change out for the project owner",
               card["headline"].startswith("Waiting for the kept example") and repo.head("main") == accepted)
    demo.check("the pilot's approval is refused while the card holds this candidate", bool(refused(
        you.ws.send, you.conversation, f"Run reviewed tests {you.run()['id']} {you.run()['test_review_tree']}")))
    you.owner_applies("Update the kept example: an edited initiative is marked")
    card = you.answer("retry_after_owner")
    card = you.follow()
    demo.card(card, "Change demonstrated")
    demo.check("the updated kept example failed on main and passes with the change (the pilot's own proof)",
               you.run()["status"] == "ready")
    you.accept()

    # ------------------------------------------------------------------ 4
    demo.title("4. The same report on a fresh board, with a model that guesses wrong.")
    demo.out("    The wrong guess: drop the old entry and keep the edited one under a new number. Two ways it is caught.")
    demo.out("\n    4a. A second reading of your report disagrees, so RockFlow asks before anything is approved.")
    demo.out("        (The second reading is scripted here. A live model objects only when it reads the report differently.)")
    other = Operator(project.create(root / "wrong-guess", script="replace"), demo.say)
    card = other.ask(REPORT)
    demo.card(card, "One question before this change is checked")
    labels = [cards.plain(choice["label"]) for choice in card["decision"]["choices"]]
    demo.check("one plain question, with the two results side by side: " + " / ".join(labels),
               len(labels) == 2 and REPLACED in labels[0] and IN_PLACE in labels[1])
    demo.check("nothing has been approved or run for the wrong guess", candidate_checks(other.run()) == 0)
    card = other.answer("result:1")
    card = other.follow()
    demo.card(card, "Fix demonstrated")
    demo.check("the example that was demonstrated expects the result you chose: " + IN_PLACE, IN_PLACE in card["rows"][0][1])

    demo.out("\n    4b. No second reading at all. The pair you are about to approve is on the card, and you correct it there.")
    third = Operator(project.create(root / "no-second-reading", script="replace", reading=False), demo.say)
    card = third.ask(REPORT)
    demo.check("the card states the pair before you approve: today " + TODAY + ", after the change " + REPLACED,
               bool(card) and card["approval"] and TODAY in card["rows"][3][1] and REPLACED in card["rows"][3][1])
    card = third.correct(IN_PLACE)
    card = third.follow()
    demo.card(card, "Fix demonstrated")
    demo.check("the example that was demonstrated expects the result you typed: " + IN_PLACE,
               IN_PLACE in card["rows"][0][1] and "You confirmed this result" in card["rows"][0][1])
    demo.check("RockFlow asked for nothing else: one correction, one approval",
               third.actions == dict(requests=1, answers=1, approvals=1, acceptances=0))

    # ------------------------------------------------------------------ tally
    demo.title("What you did")
    for name, person in (("Board 1 (acts 1 to 3)", you), ("Board 2 (act 4a)", other), ("Board 3 (act 4b)", third)):
        done = person.actions
        demo.out(f"    {name}: requests typed {done['requests']}, card answers {done['answers']}, "
                 f"approvals to run checks {done['approvals']}, acceptances {done['acceptances']}")
    demo.out("    Tests written by you: 0. Terminal commands run by you: 0. Retries you had to ask for: 0.")
    demo.out("    Not shown here, because scripted replies cannot show it: how a live model reads a report.")
    if demo.failed:
        demo.out("\nNOT TRUE:\n" + "\n".join("  - " + claim for claim in demo.failed))
    return demo.failed


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m example.regression_lab.demo", description=__doc__.split("\n")[0])
    where = parser.add_mutually_exclusive_group()
    where.add_argument("--keep", type=Path, metavar="DIR", help="Run the story in DIR (must not exist) and keep it.")
    where.add_argument("--fresh", type=Path, metavar="DIR",
                       help="Only create the board in DIR (must not exist), to type the report in the dashboard.")
    args = parser.parse_args(argv)
    if args.fresh:
        home = project.create(args.fresh)
        print(f"Created the fictional Initiatives board with the regression lab on.\nOpen it with:\n"
              f"    {sys.executable} -m rockflow.dashboard --home {home}\nThen type:\n    {REPORT}")
        return 0
    if args.keep:
        args.keep.mkdir(parents=True)
        failed = story(args.keep)
        print(f"\nKept. Open any of the boards with:\n"
              f"    {sys.executable} -m rockflow.dashboard --home {args.keep / 'board' / 'dashboard'}\n"
              f"    {sys.executable} -m rockflow.dashboard --home {args.keep / 'wrong-guess' / 'dashboard'}\n"
              f"    {sys.executable} -m rockflow.dashboard --home {args.keep / 'no-second-reading' / 'dashboard'}")
    else:
        with tempfile.TemporaryDirectory(prefix="rockflow-regression-lab-") as temp:
            failed = story(temp)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
