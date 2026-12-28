"""A one-line repair requested in Studio, reproduced end to end in a disposable fictional project.

nursery/labels.py has tidy(value) returning value.lower(). The operator asks: Fix labels.tidy(" Fern ") to return
"fern". The repair is value.strip().lower(), and the candidate adds one direct unittest equality for that call.

Two workflow failures were reported, and each layer is exercised separately here:

* intake and clarification: whether the operator's stated example survives the request's wording and a
  clarification answer;
* assertion eligibility: whether the candidate's test module is admitted for the call observer before approval;
* independent observation: whether the approved run compares the stated input and result on both trees.

Model replies are scripted. Git, the project's unittest runs on the local runner and approvals are real and stay in
the temporary directory. Nothing is accepted: the target's main branch stays at its base.
"""
import ast
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from example.dashboard.fixture import MODELS
from rockflow import protected_expectations, requested_checks
from rockflow.core import save
from rockflow.git import GitRepo
from rockflow.onboarding import regression_check
from rockflow.workspace import Workspace
from test_verification_workflow import approval


REQUEST = 'Fix labels.tidy(" Fern ") to return "fern".'
BEFORE = "def tidy(value):\n    return value.lower()\n"
AFTER = "def tidy(value):\n    return value.strip().lower()\n"
TEST = "tests/test_tidy.py"
SMOKE = "tests/test_smoke.py"
FERN = dict(operation="labels.tidy", input=" Fern ", expected="fern")
MOSS = dict(operation="labels.tidy", input="Moss  ", expected="moss")

FROM_IMPORT = ("import unittest\nfrom labels import tidy\n\n\nclass Tidy(unittest.TestCase):\n"
               "    def test_fern(self):\n        self.assertEqual(tidy(' Fern '), 'fern')\n")
MODULE_IMPORT = ('import unittest\nimport labels\n\n\nclass Tidy(unittest.TestCase):\n'
                 '    def test_fern(self):\n        self.assertEqual(labels.tidy(" Fern "), "fern")\n')
STYLES = {"from labels import tidy": FROM_IMPORT, "import labels": MODULE_IMPORT}
MAIN_GUARD = '\n\nif __name__ == "__main__":\n    unittest.main()\n'


def with_docstrings(source):
    """Module, class and method docstrings around the same assertion."""
    return ('"""Requested label examples."""\n' + source
            .replace("(unittest.TestCase):\n", '(unittest.TestCase):\n    """Tidy labels."""\n\n')
            .replace("    def test_fern(self):\n", '    def test_fern(self):\n        """Strip, then lower."""\n'))


# Ordinary formatting a model or an operator writes around the same direct assertion. None of it runs during
# discovery or changes what the assertion compares.
FORMATTED = {
    "module, class and method docstrings": [with_docstrings(s) for s in STYLES.values()],
    "unittest.main() behind a __main__ guard": [s + MAIN_GUARD for s in STYLES.values()],
    "from unittest import TestCase": [s.replace("import unittest\n", "from unittest import TestCase\n")
                                      .replace("(unittest.TestCase)", "(TestCase)") for s in STYLES.values()],
    "from __future__ import annotations": ["from __future__ import annotations\n" + s for s in STYLES.values()],
    "a literal failure message": [s.replace("'fern')", "'fern', 'strip the label first')") for s in STYLES.values()]
    + [s.replace('"fern")', '"fern", msg="strip the label first")') for s in STYLES.values()],
    "a multi-line call with a comment": [MODULE_IMPORT.replace(
        'self.assertEqual(labels.tidy(" Fern "), "fern")',
        'self.assertEqual(\n            labels.tidy(" Fern "),  # the request\n            "fern",\n        )')],
}
ALIASES = {
    "import labels as plants": MODULE_IMPORT.replace("import labels\n", "import labels as plants\n")
    .replace("labels.tidy(", "plants.tidy("),
    "from labels import tidy as clean": FROM_IMPORT.replace("import tidy\n", "import tidy as clean\n")
    .replace("tidy(' Fern ')", "clean(' Fern ')"),
    "import unittest as ut": MODULE_IMPORT.replace("import unittest\n", "import unittest as ut\n")
    .replace("(unittest.TestCase)", "(ut.TestCase)"),
}
# Material that can run during discovery, rebind a name or change what is compared: never admitted.
NOT_INERT = {
    "setUp state": MODULE_IMPORT.replace("    def test_fern", "    def setUp(self):\n        self.v = 1\n\n    def test_fern"),
    "a rebound alias": FROM_IMPORT.replace("\n\nclass", "\ntidy = str.lower\n\nclass"),
    "an unguarded unittest.main()": MODULE_IMPORT + "\nunittest.main()\n",
    "other code behind a __main__ guard": MODULE_IMPORT + '\nif __name__ == "__main__":\n    print(labels.tidy("x"))\n',
    "a computed message": MODULE_IMPORT.replace('"fern")', '"fern", labels.tidy("x"))'),
    "a second statement": MODULE_IMPORT.replace('"fern")\n', '"fern")\n        labels.tidy("x")\n'),
    "an import from another module": "from os import path\n" + MODULE_IMPORT,
    "another TestCase import": MODULE_IMPORT.replace("import unittest\n", "from unittest import TestCase, mock\n")
    .replace("(unittest.TestCase)", "(TestCase)"),
}


class Model:
    """Scripted roles. The candidate always changes labels.py and adds `tests`."""
    label = "scripted label repair"

    def __init__(self, tests, question=None):
        self.tests, self.question = tests, question
        self.reviewed, self.plans = [], 0

    def for_model(self, entry):
        return self

    def complete(self, role, system, ctx):
        if role == "intake":
            if self.question and not ctx["clarifications"]:
                return {"question": self.question}
            return {"action": "change", "target": "nursery"}
        if role in ("plan", "implement") and not ctx["observations"]:
            return {"inspect": {"reads": ["labels.py"]}}
        if role == "plan":
            self.plans += 1
            return dict(summary="Strip the label before lowering it", steps=["Strip, then lower."],
                        paths=["labels.py", TEST], checks=[])
        if role == "implement":
            return dict(summary="Strip the label before lowering it",
                        edits=[dict(path="labels.py", old=BEFORE, new=AFTER), dict(path=TEST, old="", new=self.tests)])
        if role == "review":
            self.reviewed.append(ctx["proof_of_fix"])
            return dict(verdict="pass", findings=[], summary="The repair and its direct assertion were reviewed.")
        raise AssertionError(role)


class Nursery:
    """One fresh project: same base, same check configuration, same write scope on every construction."""

    def __init__(self, case, tests, question=None):
        tmp = tempfile.TemporaryDirectory()
        case.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        project = root / "nursery"
        (project / "tests").mkdir(parents=True)
        (project / "labels.py").write_text(BEFORE)
        (project / SMOKE).write_text('import unittest\nimport labels\n\n\nclass Smoke(unittest.TestCase):\n'
                                     '    def test_plain(self):\n        self.assertEqual(labels.tidy("Ash"), "ash")\n')
        self.repo = GitRepo(project)
        self.repo.init("main")
        self.repo.git("config", "user.name", "Fictional nursery author")
        self.repo.git("config", "user.email", "nursery@example.invalid")
        self.repo.git("add", ".")
        self.repo.git("commit", "-m", "A fictional label formatter")
        self.base = self.repo.head("main")
        config = root / "nursery.json"
        save(config, {"repo": "nursery", "storage": "runs", "base": "main", "ask_about_tests": False, "read": ["*"],
                      "write": ["labels.py", TEST], "corrections": 0, "adapter": "workflow_apps:AppModel",
                      "checks": [regression_check(sys.executable, "unittest", ["labels.py", SMOKE], [SMOKE])]})
        self.ws = Workspace(root / "home")
        save(self.ws.home / "projects.json", {"projects": [dict(id="nursery", name="nursery", config=str(config))]})
        save(self.ws.home / "models.json", MODELS)
        self.chat = self.ws.create_conversation("nursery")["id"]
        self.model = Model(tests, question)
        patcher = patch("rockflow.conversation.load_model", return_value=self.model)
        patcher.start()
        case.addCleanup(patcher.stop)
        self.case = case

    def send(self, message):
        return self.ws.send(self.chat, message)

    def approve(self, pending):
        """Approve the exact displayed tree, as the operator does, and check the target branch stayed put."""
        self.case.assertIn("test_review_tree", pending, pending.get("error") or pending.get("question"))
        self.case.assertEqual(self.repo.head("main"), self.base)
        run = self.send(approval(pending))
        self.case.assertEqual(self.repo.head("main"), self.base)
        return run


class StudioRepairReliability(unittest.TestCase):
    def assert_observed(self, run, *examples):
        self.assertEqual(run["status"], "ready", run.get("error"))
        proof = run["proof_of_fix"]
        self.assertEqual(proof["status"], "requested_examples_demonstrated", proof.get("reason"))
        self.assertEqual([{k: row[k] for k in ("operation", "input", "expected")} for row in proof["requested_observations"]],
                         list(examples))
        for row in proof["requested_observations"]:
            # Observed by the engine on both trees: what the original really returned, and the candidate's return.
            self.assertEqual(row["original"], row["input"].lower())
            self.assertEqual(row["candidate"], row["expected"])
            self.assertNotEqual(row["original_tree"], row["candidate_tree"])
            self.assertEqual(row["candidate_tree"], run["candidate_tree"])

    def assert_held(self, project, run, text):
        self.assertEqual(run["status"], "blocked")
        self.assertIn(text, run.get("error", ""))
        self.assertFalse(project.ws.acceptance("nursery", run["id"])["eligible"])
        self.assertEqual(project.repo.head("main"), project.base)

    # Reproducer: both assertion styles, fresh runs, the same tree.

    def test_both_assertion_styles_are_observed_and_reach_accept(self):
        for style, source in STYLES.items():
            with self.subTest(style=style):
                project = Nursery(self, source)
                pending = project.send(REQUEST)
                self.assertEqual(pending["evidence_plan"]["requested_calls"], [FERN])
                run = project.approve(pending)
                self.assert_observed(run, FERN)
                self.assertEqual(project.model.reviewed, [run["proof_of_fix"]])
                # Human Accept is still required: the candidate is eligible, nothing has moved the target.
                self.assertTrue(project.ws.acceptance("nursery", run["id"])["eligible"])

    def test_same_tree_with_ordinary_request_wording_is_observed(self):
        """Fresh runs, same base, checks and candidate tree; only the wording of the same example differs."""
        wordings = [
            "Fix labels.tidy(' Fern ') to return 'fern'.",
            'Fix `labels.tidy(" Fern ")` to return `"fern"`.',
            'Fix labels.tidy(" Fern ") to return "fern"!',
            'Fix labels.tidy(" Fern ") to return "fern" .',
            'Fix labels.tidy(" Fern ") so it returns "fern".',
            'Fix labels.tidy(" Fern ") so that it returns "fern"',
            "Fix labels.tidy(\u201c Fern \u201d) to return \u201cfern\u201d.",
            'Please fix labels.tidy(" Fern ") => "fern"',
        ]
        for style, source in STYLES.items():
            reference = Nursery(self, source)
            first = reference.approve(reference.send(REQUEST))
            self.assert_observed(first, FERN)
            for wording in wordings:
                with self.subTest(style=style, wording=wording):
                    self.assertEqual(requested_checks.requested_examples(wording), [FERN])
                    project = Nursery(self, source)
                    pending = project.send(wording)
                    # The exact tree the operator approves is the tree the earlier run made ready.
                    self.assertEqual(pending["test_review_tree"], first["candidate_tree"])
                    run = project.approve(pending)
                    self.assertEqual(run["candidate_tree"], first["candidate_tree"])
                    self.assert_observed(run, FERN)

    # Assertion eligibility.

    def test_ordinary_test_module_formatting_is_eligible(self):
        for name, sources in FORMATTED.items():
            for source in sources:
                with self.subTest(formatting=name, source=source):
                    project = Nursery(self, source)
                    pending = project.send(REQUEST)
                    self.assertEqual(pending.get("status"), "needs_input", pending.get("error"))
                    self.assert_observed(project.approve(pending), FERN)

    def test_safe_import_aliases_are_eligible(self):
        for name, source in ALIASES.items():
            with self.subTest(alias=name):
                project = Nursery(self, source)
                self.assert_observed(project.approve(project.send(REQUEST)), FERN)

    def test_material_that_can_change_the_comparison_is_not_admitted(self):
        for name, source in NOT_INERT.items():
            with self.subTest(module=name):
                self.assertEqual(requested_checks._direct_methods(ast.parse(source), {"labels"}), {})
        project = Nursery(self, NOT_INERT["a rebound alias"])
        self.assert_held(project, project.send(REQUEST), requested_checks.DIRECT_TESTS_NEEDED)
        self.assertFalse(project.model.reviewed)

    def test_protected_edit_offer_keeps_its_one_plain_shape(self):
        """New test modules gain the inert formatting above. Which protected assertion may be edited does not."""
        plain = protected_expectations._rows(TEST, MODULE_IMPORT.encode(), {"labels"})
        self.assertEqual([(r["test"], r["input"], r["old"]) for r in plain], [("Tidy.test_fern", " Fern ", "fern")])
        for name, source in (("docstrings", with_docstrings(MODULE_IMPORT)),
                             ("a message", FORMATTED["a literal failure message"][3]),
                             ("an aliased TestCase", ALIASES["import unittest as ut"]),
                             ("from unittest import TestCase", FORMATTED["from unittest import TestCase"][1])):
            with self.subTest(shape=name):
                self.assertTrue(requested_checks._direct_methods(ast.parse(source), {"labels"}))
                self.assertEqual(protected_expectations._rows(TEST, source.encode(), {"labels"}), [])

    # Multiple literal examples.

    def test_multiple_literal_examples(self):
        two = (MODULE_IMPORT + '\n    def test_moss(self):\n        self.assertEqual(labels.tidy("Moss  "), "moss")\n')
        for wording in ('Fix labels.tidy(" Fern ") to return "fern" and labels.tidy("Moss  ") to return "moss".',
                        "Fix:\n- labels.tidy(' Fern ') -> 'fern'\n- labels.tidy('Moss  ') -> 'moss'\n",
                        'Fix labels.tidy(" Fern ") -> "fern"; labels.tidy("Moss  ") -> "moss"'):
            with self.subTest(wording=wording):
                self.assertEqual(requested_checks.requested_examples(wording), [FERN, MOSS])
                project = Nursery(self, with_docstrings(two) + MAIN_GUARD)
                self.assert_observed(project.approve(project.send(wording)), FERN, MOSS)
        project = Nursery(self, MODULE_IMPORT)
        run = project.approve(project.send('Fix labels.tidy(" Fern ") -> "fern" and labels.tidy("Moss  ") -> "moss".'))
        self.assert_held(project, run, 'Missing: labels.tidy("Moss  ") → "moss"')

    # Intake and clarification.

    def test_clarification_restating_the_examples_as_test_text_keeps_them(self):
        question = "Should I add a unittest for this, and what should it assert?"
        answers = [
            'self.assertEqual(labels.tidy(" Fern "), "fern")',
            "self.assertEqual(tidy(' Fern '), 'fern')",
            "```python\nfrom labels import tidy\nself.assertEqual(tidy(' Fern '), 'fern')\n```",
            "```python\n" + FROM_IMPORT + MAIN_GUARD + "```",
            "```\n" + MODULE_IMPORT + MAIN_GUARD.replace('"__main__"', "'__main__'") + "\n```",
            'labels.tidy(" Fern ") should return "fern".',
        ]
        for answer in answers:
            with self.subTest(answer=answer):
                project = Nursery(self, FROM_IMPORT, question)
                self.assertEqual(project.send(REQUEST)["question"], question)
                pending = project.send(answer)
                self.assertEqual(pending["evidence_plan"]["requested_calls"], [FERN])
                run = project.approve(pending)
                self.assert_observed(run, FERN)
                self.assertEqual(run["proof_of_fix"]["observation_binding"]["restated_answers"],
                                 requested_checks.binding(run, run["candidate_tree"])["restated_answers"])

    def test_clarification_cannot_hide_requirements_in_comments_or_strings(self):
        """Text Python ignores can still be an instruction to the operator's reader. With it, the answer is not a
        restatement: the original example alone must not qualify for verification."""
        question = "Should I add a unittest for this, and what should it assert?"
        line = 'self.assertEqual(labels.tidy(" Fern "), "fern")'
        hidden = {
            "a trailing comment": line + "  # and collapse inner spaces too",
            "a comment line": "# Also drop accents from every label.\n" + line,
            "a comment in a fenced module": "```python\n" + MODULE_IMPORT.replace(
                "    def test_fern", "    # Labels must also be title case on screen.\n    def test_fern") + "```",
            "a comment in the guard": "```\n" + MODULE_IMPORT + MAIN_GUARD.replace(
                "unittest.main()", "unittest.main()  # also rename tidy to clean") + "```",
            "a standalone string": '"Also collapse inner spaces."\n' + line,
            "a string after the assertion": line + "\n'Keep the old behaviour for empty labels.'",
            "a module docstring": "```python\n" + '"""Also strip tabs."""\n' + MODULE_IMPORT + "```",
            "class and method docstrings": "```python\n" + with_docstrings(MODULE_IMPORT)[len('"""Requested label examples."""\n'):] + "```",
            "words on the fence": "```keep-tabs\n" + line + "\n```",
            "an assertion message": line.replace('"fern")', '"fern", "and drop accents")'),
            "a message keyword": line.replace('"fern")', '"fern", msg="and drop accents")'),
        }
        for name, answer in hidden.items():
            with self.subTest(form=name):
                project = Nursery(self, MODULE_IMPORT, question)
                self.assertEqual(project.send(REQUEST)["question"], question)
                run = project.send(answer)
                self.assert_held(project, run, "complete intended calls")
                self.assertNotIn("test_review_tree", run)
                self.assertNotIn("approved_test_tree", run)
                self.assertFalse(project.model.reviewed)
                # The same candidate with the plain restatement does reach the exact-tree approval.
        plain = Nursery(self, MODULE_IMPORT, question)
        plain.send(REQUEST)
        self.assertEqual(plain.send(line)["evidence_plan"]["requested_calls"], [FERN])

    def test_clarification_that_changes_or_adds_anything_still_stops(self):
        question = "Should I add a unittest for this, and what should it assert?"
        answers = [
            "Yes.",
            'self.assertEqual(labels.tidy(" Fern "), "Fern")',
            'self.assertEqual(labels.tidy("Fern"), "fern")',
            'self.assertEqual(labels.tidy(" Fern "), "fern")\nself.assertEqual(labels.tidy("Moss "), "moss")',
            'Use labels.py. Test: self.assertEqual(labels.tidy(" Fern "), "fern")',
            "self.assertEqual(clean(' Fern '), 'fern')",
            'self.assertEqual(other.tidy(" Fern "), "fern")',
            'tidy = str.strip\nself.assertEqual(tidy(" Fern "), "fern")',
            'import other as labels\nself.assertEqual(labels.tidy(" Fern "), "fern")',
            requested_checks.PROJECT_SCOPE_REPLY,
        ]
        for answer in answers:
            with self.subTest(answer=answer):
                project = Nursery(self, MODULE_IMPORT, question)
                project.send(REQUEST)
                run = project.send(answer)
                self.assert_held(project, run, "complete intended calls")
                self.assertNotIn("test_review_tree", run)
                self.assertFalse(project.model.reviewed)

    # Negative controls on the request.

    def test_ambiguous_or_unstated_requests_get_no_observer(self):
        for wording in ('Fix tidy(" Fern ") to return "fern".',
                        'Fix labels.tidy(" Fern ") to return "fern". It also drops the accents.',
                        'Fix labels.tidy(" Fern ") to return "fern" and labels.tidy(" Fern ") to return "FERN".',
                        "Fix labels.tidy(' Fern \") to return 'fern'.",
                        "Fix labels.tidy(` Fern `) to return `fern`.",
                        'Fix labels.tidy(" Fern ") to return "fern" if possible.'):
            with self.subTest(wording=wording):
                self.assertEqual(requested_checks.requested_examples(wording), [])
        project = Nursery(self, MODULE_IMPORT)
        pending = project.send('Fix tidy(" Fern ") to return "fern".')
        self.assertNotIn("requested_calls", pending["evidence_plan"])
        run = project.approve(pending)
        self.assert_held(project, run, "did not independently compare the standalone input and result")

    def test_unrelated_assertion_is_not_credited(self):
        unrelated = MODULE_IMPORT.replace('labels.tidy(" Fern "), "fern"', 'labels.tidy("FERN"), "fern"')
        project = Nursery(self, unrelated)
        pending = project.send(REQUEST)
        run = project.approve(pending) if "test_review_tree" in pending else pending
        self.assert_held(project, run, 'Missing: labels.tidy(" Fern ") → "fern"')
        self.assertEqual(run["proof_of_fix"]["requested_observations"], [])


if __name__ == "__main__":
    unittest.main()
