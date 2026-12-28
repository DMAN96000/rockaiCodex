"""Proof-category inference: improvements are not failed bug fixes, and fixes keep their bar.

Fictional requests and a fictional project. Classification changes only the category and its
wording; the proof status always comes from the paired runs.
"""
from pathlib import Path
import tempfile
import unittest

from rockflow.core import LocalRunner, Settings
from rockflow.engine import Engine
from rockflow.git import GitRepo
from rockflow.verification import change_intent, classify, presentation_only

STYLE = ".summary { font-size: 14px; }\n"
TEST = "import unittest\n\n\nclass Totals(unittest.TestCase):\n    def test_total(self):\n        self.assertEqual(1 + 1, 2)\n"


def report(fail_to_pass=(), pass_on_both=(), cases=None, code="insufficient_behavioral_evidence"):
    return {"status": "demonstrated" if fail_to_pass else "not_demonstrated", "fail_to_pass": list(fail_to_pass),
            "pass_on_both": list(pass_on_both), "comparisons": [{"cases": cases or {}}],
            "reason_code": "fail_before_pass_after" if fail_to_pass else code, "reason": "recorded"}


class WordingTests(unittest.TestCase):
    def test_improvement_requests_are_features_and_defects_stay_fixes(self):
        for request, expected in (
                ("Shorten reviewer explanations in the conversation", "feature"),
                ("Improve how implementation options appear", "feature"),
                ("Redesign the order summary layout", "feature"),
                ("Simplify how the options read in the UI", "feature"),  # A simpler interface, not code cleanup.
                ("Reword the welcome tooltip", "feature"),
                ("Clean up the parser module", "refactor"),  # Cleanup with no interface wording stays a refactor.
                ("Rename the internal helpers", "refactor"),
                ("The export button doesn't work", "fix"),
                ("Saving no longer works after the last change", "fix"),
                ("Improve the message shown when the importer crashes", "fix"),  # Defect wording wins.
                ("Fix the broken layout on narrow screens", "fix"),
                ("Require username when saving.", None)):
            with self.subTest(request):
                self.assertEqual(change_intent(request), expected)
        self.assertEqual(change_intent("Improve the layout", repair=True), "fix")  # Weekly repairs are fixes.

    def test_presentation_only_means_markup_and_style_outside_tests(self):
        self.assertTrue(presentation_only(["web/site.css", "templates/order.html", "tests/test_pages.py"]))
        self.assertFalse(presentation_only(["web/site.css", "shop/orders.py"]))
        self.assertFalse(presentation_only(["tests/test_pages.py"]))
        self.assertFalse(presentation_only([]))


class ClassificationTests(unittest.TestCase):
    def test_wording_changes_the_category_never_the_status(self):
        cases = {"tests/test_a.py::A.test_one": {"baseline": "FAIL", "candidate": "ok"}}
        for evidence in (dict(fail_to_pass=["tests/test_a.py::A.test_one"], cases=cases),
                         dict(pass_on_both=["tests/test_a.py::A.test_two"]), {}):
            statuses = {intent: classify(report(**evidence), intent)["status"] for intent in ("fix", "feature", None)}
            with self.subTest(evidence=sorted(evidence)):
                self.assertEqual(len(set(statuses.values())), 1, statuses)

    def test_an_improvement_is_a_feature_whether_or_not_it_was_shown(self):
        shown = classify(report(["tests/test_a.py::A.test_one"]), change_intent("Shorten the review text"))
        self.assertEqual((shown["category"], shown["status"]), ("new_feature", "demonstrated"))
        unshown = classify(report(code="no_changed_tests"), change_intent("Shorten the review text"))
        # No positive proof is invented: the status and reason stay as the paired runs left them.
        self.assertEqual((unshown["category"], unshown["status"], unshown["reason_code"]),
                         ("new_feature", "not_demonstrated", "no_changed_tests"))

    def test_a_fix_keeps_its_bar(self):
        proof = classify(report(code="no_changed_tests"), change_intent("The export button doesn't work"))
        self.assertEqual((proof["category"], proof["status"]), ("bug_fix", "not_demonstrated"))

    def test_the_diff_decides_only_when_the_wording_is_silent(self):
        css = ["web/site.css", "templates/summary.html"]
        silent = classify(report(code="no_changed_tests"), None, paths=css)
        self.assertEqual((silent["category"], silent["request_intent"], silent["intent_source"], silent["status"]),
                         ("new_feature", "unstated", "presentation_only_diff", "not_demonstrated"))
        code = classify(report(code="no_changed_tests"), None, paths=["shop/orders.py"])
        self.assertEqual((code["category"], code["intent_source"]), ("bug_fix", "none"))  # Unchanged default.
        fix = classify(report(code="no_changed_tests"), "fix", paths=css)
        self.assertEqual((fix["category"], fix["intent_source"]), ("bug_fix", "request"))


class ScriptedStyleModel:
    """Plans and writes a stylesheet-only change; the review passes."""
    label = "scripted style model"

    def complete(self, role, system, context):
        if role in ("plan", "implement") and not context["observations"]:
            return {"inspect": {"reads": ["web/site.css"]}}
        if role == "plan":
            return {"summary": "Larger order summary text", "steps": ["Raise the summary font size."],
                    "paths": ["web/site.css"], "checks": []}
        if role == "implement":
            return {"summary": "Raise the summary font size",
                    "edits": [{"path": "web/site.css", "old": "14px", "new": "16px"}]}
        if role == "review":
            return {"verdict": "pass", "summary": "Only the stylesheet changed.", "findings": []}
        raise AssertionError(role)


class EngineTests(unittest.TestCase):
    def test_a_stylesheet_only_change_with_silent_wording_is_not_a_failed_fix(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            app = root / "app"
            (app / "web").mkdir(parents=True)
            (app / "tests").mkdir()
            (app / "web" / "site.css").write_text(STYLE)
            (app / "tests" / "test_totals.py").write_text(TEST)
            repo = GitRepo(app)
            repo.init("main")
            repo.git("config", "user.name", "Category Test")
            repo.git("config", "user.email", "category@example.invalid")
            repo.git("add", ".")
            repo.git("commit", "-m", "Start")
            base = repo.head("main")
            check = {"name": "regression", "kind": "behavioral", "baseline": True,
                     "argv": ["{python}", "-m", "unittest", "discover", "-s", "tests"]}
            settings = Settings.parse({"repo": "app", "storage": "runs", "base": "main", "ask_about_tests": False, "write": ["*"],
                                       "corrections": 0, "checks": [check]}, root)
            engine = Engine(settings, ScriptedStyleModel(), LocalRunner())
            pending = engine.change("Make the order summary easier to scan")
            state = engine.resume(pending["id"], f"Run reviewed tests {pending['id']} {pending['test_review_tree']}")
            self.assertEqual(state["status"], "ready", state.get("error"))
            proof = state["proof_of_fix"]
            self.assertEqual((proof["category"], proof["status"], proof["reason_code"], proof["intent_source"]),
                             ("new_feature", "not_demonstrated", "no_changed_tests", "presentation_only_diff"))
            self.assertEqual(repo.head("main"), base)  # The candidate is on its own branch only.


if __name__ == "__main__":
    unittest.main()
