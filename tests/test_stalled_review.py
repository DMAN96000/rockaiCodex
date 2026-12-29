"""The stall as a person met it: the tests pass, the review finds two things that can be corrected, and the work stands still.

It uses nothing that the version before lacks, so the same file shows both sides: there every test here fails. Fictional shop, scripted model.
"""
import unittest

from test_behavior_questions import Asked, Asker
from test_everyday_tasks import edit, tested
from test_verification_workflow import approval

REQUEST = "Add a member discount: members pay 10 percent less on the total."
TODAY = dict(situation="A member orders for 100", expected="The total is 90", example="an order of 100", value=90, today="There is no member total")
CODE = "def member_total(lines):\n    return total(lines) * {} / 100\n\n\ndef shipping"
WRONG, RIGHT = edit("orders.py", "def shipping", CODE.format(95)), edit("orders.py", "def shipping", CODE.format(90))
TEST = tested("member", "orders", "self.assertEqual(orders.member_total([(50, 2)]), 90)")
FIXED = edit("orders.py", "* 95 / 100", "* 90 / 100")
BOTH = edit("orders.py", "def member_total(lines):\n", 'def member_total(lines):\n    """What a member pays, before shipping and before gift cards."""\n')
SHIPPING, CARDS = "Nothing says that shipping is not part of the member total.", "Nothing says that gift cards are taken off later."


class TwoFindings(Asker):
    """The review names whichever of the two the difference does not say yet."""

    def __init__(self, *batches):
        super().__init__(*batches, rows=(TODAY,))
        self.told, self.reviews, self.earlier = [], [], []

    def complete(self, role, system, ctx):
        if role == "implement":
            self.told.append(str(ctx))
        reply = super().complete(role, system, ctx)
        if role == "review" and "verdict" in reply:
            missing = [dict(path="orders.py", issue=issue) for issue, word in ((SHIPPING, "before shipping"), (CARDS, "gift cards."))
                       if word not in ctx["diff"]]
            self.reviews.append(len(missing))
            self.earlier.append(sorted(row["issue"] for row in ctx.get("blocking_findings") or ()))
            if missing:
                reply.update(verdict="block", findings=missing, summary="Two things are missing.")
            if ctx.get("blocking_findings"):
                reply["assessments"] = [dict(id=row["id"], resolved=not missing, evidence="The docstring, or its absence.")
                                        for row in ctx["blocking_findings"]]
        return reply


class Stalled(Asked):
    def finish(self, run):
        for _ in range(9):
            if run["status"] != "needs_input":
                break
            run = self.say(approval(run) if run.get("test_review_tree") else "yes")
        return run

    def test_two_findings_after_passing_tests_are_corrected_without_the_person(self):
        """One failed test used the one correction. The findings came after that."""
        self.configure(corrections=1)
        model = TwoFindings([WRONG, TEST], [FIXED], [BOTH])
        run = self.finish(self.say(REQUEST, model))
        self.assertEqual((run["status"], model.reviews), ("ready", [2, 0]), run.get("error"))
        self.assertIn(SHIPPING, model.told[-1])
        self.assertIn(CARDS, model.told[-1])
        self.accept(run)

    def test_a_new_chat_takes_the_stalled_change_and_both_findings_to_ready(self):
        self.configure(corrections=0)  # The run stands still at the review, on any version.
        stalled = self.finish(self.say(REQUEST, TwoFindings([RIGHT, TEST])))
        self.assertEqual((stalled["status"], stalled["attempts"][-1]["checks"][0]["result"], len(stalled["attempts"][-1]["review"]["findings"])),
                         ("blocked", "passed", 2))
        self.configure(corrections=4)
        self.chat = self.ws.create_conversation("shop")["id"]
        model = TwoFindings([BOTH])
        offered = self.say("Finish the member discount on the total", model)
        self.assertEqual(offered["status"], "route_question", offered.get("question"))  # Before: planned from the beginning.
        for text in (REQUEST, SHIPPING, CARDS):
            self.assertIn(text, offered["question"])
        self.assertEqual(model.asked, [])
        run = self.finish(self.say("continue"))
        self.assertEqual((run["status"], model.reviews), ("ready", [0]), run.get("error"))
        self.assertEqual((run["trigger"]["retry_of"], run["revalidated_from"]["tree"]), (stalled["id"], stalled["checkpoint"]))
        self.assertIn(SHIPPING, model.told[0])
        self.assertIn(CARDS, model.told[0])
        self.assertEqual(model.earlier, [sorted([SHIPPING, CARDS])])  # The new review had to judge each of the two again.
        self.assertNotIn("plan", [role for role, _ in model.asked])  # The same candidate. Nothing was planned again.
        self.accept(run)


if __name__ == "__main__":
    unittest.main()
