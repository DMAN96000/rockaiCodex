"""A selected copy edit and an explicit follow-up in a disposable panel project."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from example.conversations import options
from rockflow.conversation import project
from rockflow.git import GitRepo


PANEL = "rulebook/panel.py"
FIRST = ('SAVE = "Save"', 'SAVE = "Save draft"')
SECOND = ('CLOSE = "Close"', 'CLOSE = "Dismiss"')
THIRD = ('HELP = "Help"', 'HELP = "Support"')
REQUEST = 'Keep "Save draft". Also rename "Close" to "Dismiss".'
CONFLICT = 'Keep "Save draft". Also rename "Help" to "Support".'
EXTRA = ('OPEN = "Open"', 'OPEN = "Open file"')
PROTECTED = "Help must remain Help in every revision."


def label_answer():
    answer = options.answer()
    answer.update(summary="The panel defines the Save button label.", findings=[{
        "claim": "The panel defines SAVE as Save.", "basis": "observed", "evidence": [PANEL],
        "qualification": "The panel source was inspected."}])
    item = answer["items"][0]
    item.update(title="Rename Save", support=[1], tradeoffs=[], description='Change exactly one label: Save to Save draft.',
                targets=[{"path": PANEL, "operation": "modify", "change": "Rename the Save label."}],
                verification=[{"expectation": "Exactly one label changes, Save to Save draft.", "required": True},
                              {"expectation": PROTECTED, "required": True}])
    answer["items"] = [item]
    return answer


def lines(diff, prefix):
    return [line[1:] for line in diff.splitlines() if line.startswith(prefix) and not line.startswith(prefix * 3)]


def review_labels(context):
    """Read the actual Git edits. Without a separate request range the selected one-label rule covers the whole diff."""
    subject = context["selected_option"]
    whole = subject.get("whole_diff", context["diff"])
    allowed = [FIRST]
    problems = []
    scopes = context.get("review_ranges", {})
    if scopes:
        patches = {"diff": context["diff"], "selected_option.whole_diff": subject["whole_diff"]}
        layer = patches[scopes["latest_request"]]
        whole = patches[scopes["combined_change"]]
        requested = {REQUEST: SECOND, CONFLICT: THIRD}[context["request"]]
        if lines(layer, "-") != [requested[0]] or lines(layer, "+") != [requested[1]]:
            problems.append("The new edit differs from the requested label change.")
        allowed.append(requested)
    if lines(whole, "-") != [old for old, new in allowed] or lines(whole, "+") != [new for old, new in allowed]:
        problems.append("The cumulative diff exceeds or misses the authorized label changes.")
    protected = THIRD[0] not in lines(whole, "-")
    if not protected:
        problems.append(PROTECTED)
    return {"verdict": "block" if problems else "pass", "summary": "Compared the changed labels.",
            "findings": [{"path": PANEL, "issue": issue} for issue in problems],
            "selection": {"item_id": subject["item_id"], "implements_selected": FIRST[1] in lines(whole, "+"),
                          "unselected": [], "verification": [
                              {"expectation": expectation, "met": met, "evidence": "Compared the label literals."}
                              for expectation, met in zip(subject["required_verification"], [not problems, protected])]}}


from fixture_review import approve_scripted_candidates


class RevisionReviewTests(unittest.TestCase):
    def revise(self, request, edits):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        approve_scripted_candidates(self, root)
        labels = "\n".join(old for old, new in (FIRST, SECOND, THIRD, EXTRA))
        panel = options.PANEL.replace("parts = []", 'parts = [f"<nav>{SAVE} | {CLOSE} | {HELP} | {OPEN}</nav>"]')
        with patch.object(options, "PANEL", panel + "\n" + labels + "\n"):
            engine = project(options.setup(root), model=True)
        repo = GitRepo(root / "rulebook")
        base = repo.head("main")
        original = options.OptionsModel.complete

        def complete(model, role, system, context):
            if context.get("observations"):
                if role == "analysis":
                    return label_answer()
                if role == "implement":
                    changes = edits if "prior_change" in context else [FIRST]
                    return {"summary": "Edit panel labels", "edits": [
                        {"path": PANEL, "old": old, "new": new} for old, new in changes]}
                if role == "review":
                    self.assertEqual("review_ranges" in system, "review_ranges" in context)
                    return review_labels(context)
            return original(model, role, system, context)

        with patch.object(options.OptionsModel, "complete", complete), patch.object(options.OptionsModel, "calls", []):
            answer = engine.analyze("Suggest a small change to the Save label.")
            first = engine.change("Implement option 1", from_analysis=answer["id"], recommendation=1)
            self.assertEqual(first["status"], "ready", first.get("error"))
            run = engine.change(request, from_change=first["id"])
        self.assertEqual(repo.head("main"), base)
        self.assertEqual(repo.git("status", "--porcelain"), b"")
        self.assertNotIn("acceptance", run)
        self.assertEqual(run["trigger"]["prior_analysis"]["selected_item"],
                         first["trigger"]["prior_analysis"]["selected_item"])
        return run, repo

    def test_two_explicit_label_edits_reach_ready(self):
        run, repo = self.revise(REQUEST, [SECOND])
        self.assertEqual(run["status"], "ready", run["attempts"][0].get("review"))
        self.assertEqual(lines(repo.diff("main", run["commit"]), "+"), [FIRST[1], SECOND[1]])
        self.assertIn("<nav>Save draft | Dismiss | Help | Open</nav>", options.rendered(repo.root, run["commit"]))

    def test_unrequested_third_edit_in_same_target_blocks(self):
        run, _ = self.revise(REQUEST, [SECOND, EXTRA])
        self.assertEqual(run["status"], "blocked")
        issues = run["attempts"][0]["review"]["findings"]
        self.assertIn("The new edit differs from the requested label change.", [row["issue"] for row in issues])

    def test_request_conflicting_with_persistent_constraint_blocks(self):
        run, _ = self.revise(CONFLICT, [THIRD])
        self.assertEqual(run["status"], "blocked")
        self.assertIn(PROTECTED, [row["issue"] for row in run["attempts"][0]["review"]["findings"]])

    def test_revision_that_reverts_the_first_label_blocks(self):
        run, _ = self.revise(REQUEST, [SECOND, (FIRST[1], FIRST[0])])
        self.assertEqual(run["status"], "blocked")
        self.assertFalse(run["attempts"][0]["review"]["selection"]["implements_selected"])
