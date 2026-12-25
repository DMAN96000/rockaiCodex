"""Which line of which test failed must stay known after the temporary checkout it ran in is gone.

A real Git repository, the real local runner and the ordinary change path. Model replies are scripted.
"""
from pathlib import Path
import unittest
from unittest.mock import patch

from rockflow.core import LocalRunner
import test_proof_of_fix as proof
from test_check_discovery import Case
from test_proof_of_fix import BUGGY, HEADER, NEW_MODULE, ScriptedModel

LITERAL = HEADER.replace("from textkit import slugs\n", "") + "    def test_runs_collapse(self):\n        self.assertEqual(slugify('a  b'), 'a-b')\n"
LINE = LITERAL.splitlines().index("        self.assertEqual(slugify('a  b'), 'a-b')") + 1
NAME = f"{Path(NEW_MODULE).stem}.SlugEdges.test_runs_collapse"

FIXED = BUGGY.replace('title.lower().replace(" ", "-")', 'title.lower().replace("  ", " ").replace(" ", "-")')
REQUEST = 'Fix textkit.slugs.slugify("a  b") so it returns "a-b".'


class AfterTheCheckoutIsGone(unittest.TestCase):
    setUp, change = proof.ProofOfFixTests.setUp, proof.ProofOfFixTests.change

    def observed(self, source=LITERAL):
        used = []

        run = LocalRunner.run

        def watched(runner, check, cwd, **options):
            used.append(Path(cwd))
            return run(runner, check, cwd, **options)

        with patch.object(LocalRunner, "run", watched):  # The engine's own runner, so it may observe the requested call.
            state, compared = self.change(ScriptedModel(source, FIXED), LocalRunner(), REQUEST)
        self.assertTrue(used)
        self.assertEqual([path for path in used if path.exists()], [])  # Every checkout really was removed.
        (pair,) = compared["comparisons"]
        return state, pair

    def test_the_failure_keeps_its_file_line_and_values(self):
        pair = self.observed()[1]
        before = pair["baseline_with_tests"]
        self.assertEqual(before["assertion_sites"], {NAME: [(NEW_MODULE, LINE, "test_runs_collapse")]})
        self.assertIn("'a--b' != 'a-b'", before["output"])
        # The line is read from the exact candidate tree, not from a folder.
        text = self.repo.git("show", f"{pair['candidate']['tree']}:{NEW_MODULE}").decode()
        self.assertIn("slugify('a  b'), 'a-b'", text.splitlines()[LINE - 1])

    def test_a_failure_the_change_did_not_cause_is_not_credited(self):
        source = LITERAL + "\n    def test_plain(self):\n        self.assertEqual(slugify('Plain'), 'plain')\n"
        _, pair = self.observed(source)
        self.assertEqual(list(pair["baseline_with_tests"]["assertion_sites"]), [NAME])


class WhereItFailed(Case):
    """The engine's record of a failing check, from a real run."""
    SCRIPT = ("import sys\nsys.path.insert(0, 'tests')\nimport unittest\n"
              "unittest.main(module='test_sum', verbosity=2)\n")
    TEST = ("import unittest\n\n\nclass Sum(unittest.TestCase):\n    def test_two(self):\n"
            "        self.assertEqual(1 + 2, 2)\n")

    def sites(self, script, source):
        engine = self.project({"run_tests.py": script, "tests/test_sum.py": source}, dict(argv=["{python}", "run_tests.py"]))
        rows, row = [], engine._row
        with patch.object(engine, "_row", lambda *args, **options: rows.append(row(*args, **options)) or rows[-1]):
            engine.validate_checks()
        self.assertEqual(rows[0]["result"], "failed", rows[0])
        return rows[0]["assertion_sites"]

    def test_a_module_found_through_a_relative_search_path(self):
        self.assertEqual(self.sites(self.SCRIPT, self.TEST), {"test_sum.Sum.test_two": [("tests/test_sum.py", 6, "test_two")]})

    def test_an_assertion_of_a_mock_is_at_the_line_of_the_test_that_made_it(self):
        source = ("import unittest\nfrom unittest.mock import Mock\n\n\nclass Sum(unittest.TestCase):\n    def test_two(self):\n"
                  "        called = Mock()\n        called(3)\n        called.assert_called_once_with(2)\n")
        self.assertEqual(self.sites(self.SCRIPT, source), {"test_sum.Sum.test_two": [("tests/test_sum.py", 9, "test_two")]})

    def test_an_assertion_inside_other_code_outside_the_checkout_is_not_the_tests(self):
        outside = self.root / "outside"
        outside.mkdir()
        (outside / "helper.py").write_text("def value():\n    assert False\n")
        source = "import helper\n" + self.TEST.replace("1 + 2", "helper.value()")
        self.assertEqual(self.sites(self.SCRIPT.replace("'tests')", f"'tests'); sys.path.append({str(outside)!r})"), source), {})
