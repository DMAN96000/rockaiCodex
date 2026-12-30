"""Proof of fix on real Git trees with subTest regressions and false-positive guards."""
import contextlib
import io
from pathlib import Path, PurePosixPath
import subprocess
import sys
import tempfile
import unittest

from rockflow import verification
from rockflow.__main__ import show_proof
from rockflow.core import LocalRunner, Result, Settings, Stop
from rockflow.engine import Engine
from rockflow.git import GitRepo

BUGGY = 'def slugify(title):\n    """Return a URL slug for a title."""\n    return title.lower().replace(" ", "-")\n'
FIXED = ('import re\n\n\ndef slugify(title):\n    """Return a URL slug for a title."""\n'
         '    return "-".join(re.findall(r"[a-z0-9]+", title.lower()))\n')
EXISTING = "import unittest\n\nfrom textkit.slugs import slugify\n\n\nclass SlugBasics(unittest.TestCase):\n" + "".join(
    f"    def test_word_{n:02d}(self):\n        self.assertEqual(slugify('Word{n} Two'), 'word{n}-two')\n\n"
    for n in range(24))
NEW_MODULE = "tests/test_slug_edges.py"
HEADER = "import unittest\n\nfrom textkit import slugs\nfrom textkit.slugs import slugify\n\n\nclass SlugEdges(unittest.TestCase):\n"
# Six subTest methods fail 18 times on the original slugify; test_plain passes on both.
SUBTEST_CASES = {
    "test_collapses_runs": [("a  b", "a-b"), ("a - b", "a-b"), ("a\tb", "a-b")],
    "test_strips_outer": [(" a", "a"), ("a ", "a"), ("  a  ", "a")],
    "test_drops_punctuation": [("Hello, World!", "hello-world"), ("C'est la vie", "c-est-la-vie")],
    "test_dot_separators": [("v1.2", "v1-2"), ("a.b.c", "a-b-c"), ("x..y", "x-y")],
    "test_slash_separators": [("a/b", "a-b"), ("a / b", "a-b"), ("//a//", "a")],
    "test_quotes": [('"a"', "a"), ("'b'", "b"), ("(c)", "c"), ("[d]", "d")],
}
PLAIN = "    def test_plain(self):\n        self.assertEqual(slugify('plain title'), 'plain-title')\n"


def subtest_module(cases=SUBTEST_CASES):
    body = "".join(
        f"    def {name}(self):\n        for title, expected in {rows!r}:\n"
        "            with self.subTest(title=title):\n                self.assertEqual(slugify(title), expected)\n\n"
        for name, rows in cases.items())
    return HEADER + body + PLAIN


def label(name):
    return f"{NEW_MODULE}::SlugEdges.{name}"


class ScriptedModel:
    label = "scripted proof model"

    def __init__(self, test_source, fixed=FIXED, module=NEW_MODULE, extra=None):
        self.test_source, self.fixed, self.module, self.extra = test_source, fixed, module, extra or {}
        self.reviews = []

    def complete(self, role, system, context):
        if role in ("plan", "implement") and not context["observations"]:
            return {"inspect": {"reads": ["textkit/slugs.py"]}}
        if role == "plan":
            return {"summary": "Normalize slug separators", "steps": ["Fix slugify.", "Add edge-case tests."],
                    "paths": ["textkit/slugs.py", self.module, *self.extra], "checks": []}
        if role == "implement":
            edits = [{"path": self.module, "old": "", "new": self.test_source}]
            edits += [{"path": path, "old": "", "new": text} for path, text in self.extra.items()]
            if self.fixed:
                edits.append({"path": "textkit/slugs.py", "old": BUGGY, "new": self.fixed})
            return {"summary": "Fix slugify and add regression tests", "edits": edits}
        if role == "review":
            self.reviews.append(context)
            return {"verdict": "pass", "summary": "Scripted review of the actual diff.", "findings": []}
        raise AssertionError(role)


class ProofRunner(LocalRunner):
    """Local execution with optional faults applied only to narrowed proof runs."""

    def __init__(self, fault=None):
        self.fault = fault
        self.proof_argv = []

    def run(self, check, cwd):
        if "-p" not in check.argv:
            return super().run(check, cwd)
        self.proof_argv.append(check.argv)
        if self.fault == "timeout" and len(self.proof_argv) == 1:
            return Result(None, "", "Timed out after 120 seconds", check.argv)
        result = super().run(check, cwd)
        marker = "=" * 70 + "\nFAIL:"
        if self.fault == "truncate" and marker in result.output:
            # A runner with a smaller output limit keeps only the tail: errors print before failures.
            tail = result.output[result.output.index(marker):]
            return Result(result.code, "[earlier output omitted]\n" + tail, result.error, result.executed_argv)
        return result


class ProofOfFixTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        self.count = 0

    def change(self, model, runner=None, request="Collapse separators in slugs", expected_status="ready", before_approval=False):
        """Register-shaped project: the check lists only the test files that existed beforehand."""
        self.count += 1
        root = self.root / f"case-{self.count}"
        app = root / "app"
        (app / "textkit").mkdir(parents=True)
        (app / "tests").mkdir()
        (app / "textkit" / "__init__.py").write_text("")
        (app / "textkit" / "slugs.py").write_text(BUGGY)
        (app / "tests" / "test_slugs.py").write_text(EXISTING)
        repo = GitRepo(app)
        repo.init("main")
        repo.git("config", "user.name", "Proof Test")
        repo.git("config", "user.email", "proof@example.invalid")
        repo.git("add", ".")
        repo.git("commit", "-m", "Original slugify")
        check = {"name": "regression", "kind": "behavioral", "baseline": True, "visibility": "visible",
                 "argv": ["{python}", "-m", "unittest", "discover", "-s", "tests"],
                 "protect_baseline_tests": True, "protected_paths": ["tests/test_slugs.py"]}
        settings = Settings.parse({"repo": "app", "storage": "runs", "base": "main", "ask_about_tests": False, "write": ["*.py"],
                                   "corrections": 0, "checks": [check]}, root)
        self.repo, self.base, self.settings = repo, repo.head("main"), settings
        engine = Engine(settings, model, runner or ProofRunner())
        state = engine.change(request)
        if before_approval:
            self.assertEqual(state["status"], "blocked")
            self.assertFalse(any(a.get("checks") for a in state["attempts"]))
            self.assertNotIn("test_review_tree", state)
            return state, None
        self.assertEqual(state["status"], "needs_input", state.get("error"))
        tree = state["test_review_tree"]
        self.assertEqual(state["attempts"], [])
        self.assertEqual(repo.head("main"), self.base)
        with self.assertRaisesRegex(Stop, "exact tree"):
            engine.resume(state["id"], "yes")
        state = engine.resume(state["id"], f"Run reviewed tests {state['id']} {tree}")
        self.assertEqual(state["status"], expected_status, state.get("error"))
        self.assertEqual(self.repo.head("main"), self.base)
        return state, state["attempts"][-1].get("proof")

    def test_subtest_regressions_in_an_unlisted_module_demonstrate_the_fix(self):
        model, runner = ScriptedModel(subtest_module()), ProofRunner()
        state, proof = self.change(model, runner, expected_status="blocked")
        # The configured source patterns predate the new module.
        self.assertEqual(self.settings.checks[0].contract()["source_patterns"], ["tests/test_slugs.py"])
        self.assertEqual(state["baseline_checks"]["regression"]["tests_run"], 24)
        self.assertEqual(state["attempts"][-1]["checks"][0]["tests_run"], 31)
        failing = sorted(label(name) for name in SUBTEST_CASES)
        self.assertEqual((proof["status"], proof["reason_code"]), ("not_demonstrated", "unverified_request_scope"))
        self.assertEqual(proof["fail_to_pass"], failing)
        self.assertEqual(proof["pass_on_both"], [label("test_plain")])
        comparison, = proof["comparisons"]
        before, after = comparison["baseline_with_tests"], comparison["candidate"]
        self.assertEqual(comparison["module"], NEW_MODULE)
        self.assertEqual((before["code"], before["tests_run"], after["code"], after["tests_run"]), (1, 7, 0, 7))
        self.assertIn("FAILED (failures=18)", before["output"])
        self.assertEqual(before["argv"], after["argv"])
        self.assertEqual(runner.proof_argv, [tuple(before["argv"])] * 2)
        self.assertEqual(tuple(before["argv"][-5:]), ("-s", "tests", "-p", "test_slug_edges.py", "-v"))
        self.assertNotEqual(before["tree"], after["tree"])
        self.assertEqual(self.repo.git("cat-file", "-t", before["tree"] + ":" + NEW_MODULE), b"blob\n")
        self.assertEqual(self.repo.git("rev-parse", before["tree"] + ":textkit/slugs.py"),
                         self.repo.git("rev-parse", self.base + ":textkit/slugs.py"))
        cases = comparison["cases"]
        self.assertEqual({name: cases[label(name)]["baseline_failures"] for name in SUBTEST_CASES},
                         {name: len(rows) for name, rows in SUBTEST_CASES.items()})
        self.assertEqual(sum(cases[name]["baseline_failures"] for name in failing), 18)
        self.assertEqual(cases[label("test_plain")], {"baseline": "ok", "candidate": "ok"})
        summary = state["proof_of_fix"]
        self.assertEqual(summary, verification.proof_summary(proof))
        self.assertEqual(model.reviews[-1]["proof_of_fix"]["status"], "not_demonstrated")
        self.assertEqual(model.reviews[-1]["proof_of_fix"]["runs"], summary["runs"])
        self.assertEqual(summary["runs"][0]["baseline"], {"code": 1, "tests_run": 7})
        shown = io.StringIO()
        with contextlib.redirect_stdout(shown):
            show_proof(state)
        self.assertIn("Proof of fix: not_demonstrated", shown.getvalue())
        self.assertIn(label("test_quotes") + " (4 failures)", shown.getvalue())
        self.assertIn("Paired run regression on tests/test_slug_edges.py: original source with candidate tests "
                      "ran 7 (exit 1); candidate ran 7 (exit 0)", shown.getvalue())

    def test_plain_assertions_are_compared_regardless_of_source_patterns(self):
        cases = {name: rows[:1] for name, rows in SUBTEST_CASES.items()}
        source = HEADER + "".join(f"    def {name}(self):\n        self.assertEqual(slugify({rows[0][0]!r}), "
                                  f"{rows[0][1]!r})\n\n" for name, rows in cases.items()) + PLAIN
        _, proof = self.change(ScriptedModel(source), expected_status="blocked")
        self.assertEqual(proof["status"], "not_demonstrated")
        self.assertEqual(proof["fail_to_pass"], sorted(label(name) for name in cases))
        self.assertEqual({item["baseline_failures"] for item in proof["comparisons"][0]["cases"].values()
                          if item["baseline"] == "FAIL"}, {1})

    def test_errors_skips_and_undiscovered_modules_are_not_proof(self):
        loop = "        for title in ('a  b', 'a - b'):\n            with self.subTest(title=title):\n"
        imports_new_api = (HEADER.replace("import slugify", "import slug_parts, slugify") + "    def test_runs(self):\n"
                           + loop + "                self.assertEqual(slugify(title), 'a-b')\n")
        with_parts = FIXED + "\n\ndef slug_parts(title):\n    return slugify(title).split('-')\n"
        neutral, fix = "Collapse separators in slugs", "Fix separator collapsing in slugs"
        # scenario: (test source, fixed source, request, status, category, baseline status, reason)
        scenarios = {
            "unstated request importing a candidate-only API": (
                imports_new_api, with_parts, neutral, "not_demonstrated", "bug_fix", "not_reported",
                "entry point the original already has"),
            "fix request importing a candidate-only API": (
                imports_new_api, with_parts, fix, "not_demonstrated", "bug_fix", "not_reported",
                "entry point the original already has"),
            "broken setUp": (
                HEADER + "    def setUp(self):\n        if slugify('a  b') != 'a-b':\n"
                "            raise RuntimeError('fixture needs collapsed separators')\n\n"
                "    def test_runs(self):\n" + loop + "                self.assertEqual(slugify(title), 'a-b')\n",
                FIXED, neutral, "not_demonstrated", "bug_fix", "ERROR", "raised errors on the baseline"),
            "broken setUpClass": (
                HEADER + "    @classmethod\n    def setUpClass(cls):\n        cls.separator = slugs.SEPARATOR\n\n"
                "    def test_runs(self):\n" + loop + "                self.assertEqual(slugify(title), 'a' + self.separator + 'b')\n",
                FIXED + "\n\nSEPARATOR = '-'\n", neutral, "not_demonstrated", "bug_fix", None,
                "did not produce usable evidence"),
            "subtest failure mixed with an error": (
                HEADER + "    def test_runs(self):\n" + loop + "                self.assertEqual(slugify(title), 'a-b')\n"
                "        with self.subTest(title='parts'):\n            self.assertEqual(slugs.slug_parts('a b'), ['a', 'b'])\n",
                with_parts, neutral, "not_demonstrated", "bug_fix", "ERROR", "raised errors on the baseline"),
            "baseline cannot import a name the diff does not visibly define": (
                HEADER.replace("from textkit.slugs import slugify", "from textkit.slugs import collapse, slugify")
                + "    def test_runs(self):\n" + loop + "                self.assertEqual(slugify(title), 'a-b')\n",
                FIXED + "\n\nglobals()['collapse'] = slugify\n", neutral, "not_demonstrated", "bug_fix", "not_reported",
                "could not import a test module"),
            "skipped on the baseline": (
                HEADER + "    @unittest.skipIf(slugify('a  b') != 'a-b', 'separator handling missing')\n"
                "    def test_runs(self):\n" + loop + "                self.assertEqual(slugify(title), 'a-b')\n",
                FIXED, neutral, "not_demonstrated", "bug_fix", "skipped 'separator handling missing'",
                "No changed test was observed"),
        }
        codes = {"unstated request importing a candidate-only API": "candidate_only_api",
                 "fix request importing a candidate-only API": "candidate_only_api",
                 "broken setUp": "baseline_errors", "broken setUpClass": "incomplete_evidence",
                 "subtest failure mixed with an error": "baseline_errors",
                 "skipped on the baseline": "insufficient_behavioral_evidence",
                 "baseline cannot import a name the diff does not visibly define": "baseline_import_failure"}
        for scenario, (source, fixed, request, status, category, baseline, reason) in scenarios.items():
            with self.subTest(scenario):
                _, proof = self.change(ScriptedModel(source, fixed), request=request,
                                       expected_status="blocked")
                self.assertEqual((proof["status"], proof["category"], proof["fail_to_pass"]), (status, category, []))
                observed = proof["comparisons"][0]["cases"].get(label("test_runs"))
                self.assertEqual(observed and observed["baseline"], baseline)
                self.assertIn(reason, proof["reason"])
                self.assertEqual(proof["reason_code"], codes[scenario])
        for path in ("tests/slug_edges_test.py", "tests/catalogue_examples.py"):
            with self.subTest(undiscovered=path):
                state, proof = self.change(ScriptedModel(subtest_module(), module=path),
                                           expected_status="blocked", before_approval=True)
                self.assertIsNone(proof)
                self.assertIn("outside configured unittest discovery", state["error"])
                self.assertIn(path + "::SlugEdges.test_plain", state["error"])
                self.assertNotIn("commit", state)

    def test_new_features_without_baseline_behavior_are_not_applicable(self):
        module = HEADER.replace("from textkit import slugs\n", "from textkit.parts import slug_parts\n") + (
            "    def test_parts(self):\n        self.assertEqual(slug_parts('a b'), ['a', 'b'])\n\n" + PLAIN)
        keyword = HEADER + ("    def test_separator(self):\n        for title in ('a b', 'x y'):\n"
                            "            with self.subTest(title=title):\n"
                            "                self.assertIn('_', slugify(title, separator='_'))\n\n" + PLAIN)
        separator = ('def slugify(title, separator="-"):\n    """Return a URL slug for a title."""\n'
                     '    return title.lower().replace(" ", separator)\n')
        scenarios = {
            "new module": (ScriptedModel(module, None, extra={"textkit/parts.py": "def slug_parts(title):\n"
                                                              "    return title.split()\n"}),
                           "Add a slug_parts helper", "test_parts", ["textkit.parts"], []),
            "new keyword argument": (ScriptedModel(keyword, separator), "Support a custom slug separator",
                                     "test_separator", ["slugify(separator=)"], [label("test_plain")]),
        }
        # A module-level import of a new module keeps every test in that module from running on the original.
        for scenario, (model, request, test, missing, both) in scenarios.items():
            with self.subTest(scenario):
                state, proof = self.change(model, request=request)
                self.assertEqual((proof["status"], proof["category"], proof["request_intent"]),
                                 ("not_applicable", "new_feature", "feature"))
                self.assertEqual((proof["fail_to_pass"], proof["pass_on_both"]), ([], both))
                self.assertEqual(proof["comparisons"][0]["cases"][label(test)]["candidate_only"], missing)
                self.assertIn("fail-before evidence does not apply", proof["reason"])
                self.assertEqual(proof["reason_code"], "new_feature")
                shown = io.StringIO()
                with contextlib.redirect_stdout(shown):
                    show_proof(state)
                self.assertIn("Proof of fix: not_applicable (new feature)", shown.getvalue())
                self.assertNotIn("entry point", shown.getvalue())

    def test_refactor_records_regression_evidence_and_flags_changed_behavior(self):
        refactor = BUGGY.replace('return title.lower().replace(" ", "-")',
                                 'return _hyphenate(title.lower())\n\n\ndef _hyphenate(text):\n    return text.replace(" ", "-")')
        tests = HEADER + PLAIN + "\n    def test_two_words(self):\n        self.assertEqual(slugify('A B'), 'a-b')\n"
        state, proof = self.change(ScriptedModel(tests, refactor), request="Extract a helper from slugify without changing behavior")
        self.assertEqual((proof["status"], proof["category"], proof["fail_to_pass"]), ("not_applicable", "refactor", []))
        self.assertEqual(proof["pass_on_both"], [label("test_plain"), label("test_two_words")])
        self.assertEqual(proof["regression"], [{"check": "regression", "baseline": {"code": 0, "tests_run": 24},
                                                "candidate": {"code": 0, "tests_run": 26}}])
        self.assertIn("ran 24 tests on the original source (exit 0) and 26 on the candidate (exit 0)", proof["reason"])
        self.assertEqual(proof["reason_code"], "behavior_preserving_refactor")
        self.assertNotIn("warnings", proof)
        # A refactor request whose tests fail before and pass after changed behavior: report it, never hide it.
        _, proof = self.change(ScriptedModel(subtest_module()), request="Refactor slugify without changing behavior")
        self.assertEqual((proof["status"], proof["category"], proof["reason_code"]),
                         ("observed_pair", "refactor", "observed_pair"))
        self.assertIn("Requested as behavior-preserving", proof["warnings"][0])

    def test_documented_error_does_not_take_the_next_tests_failure(self):
        # Python 3.9 prints the next test on the errored test's unfinished docstring line.
        source = HEADER + (
            "    def test_a_documented(self):\n        \"\"\"Uses a candidate-only helper.\"\"\"\n"
            "        with self.subTest(title='a b'):\n            self.assertEqual(slugs.slug_parts('a b'), ['a', 'b'])\n\n"
            "    def test_b_collapses(self):\n        self.assertEqual(slugify('a  b'), 'a-b')\n")
        fixed = FIXED + "\n\ndef slug_parts(title):\n    return slugify(title).split('-')\n"
        _, proof = self.change(ScriptedModel(source, fixed), expected_status="blocked")
        self.assertEqual(proof["fail_to_pass"], [label("test_b_collapses")])
        self.assertEqual(proof["comparisons"][0]["cases"][label("test_a_documented")],
                         {"baseline": "ERROR", "candidate": "ok", "candidate_only": ["slug_parts"]})
        self.assertEqual((proof["status"], proof["category"]), ("not_demonstrated", "bug_fix"))

    def test_infrastructure_failure_is_incomplete_not_proof(self):
        runner = ProofRunner("timeout")
        _, proof = self.change(ScriptedModel(subtest_module()), runner, expected_status="blocked")
        self.assertEqual((proof["status"], proof["fail_to_pass"], proof["pass_on_both"]), ("not_demonstrated", [], []))
        self.assertEqual(proof["incomplete"], [
            f"regression on {NEW_MODULE}: baseline run error: Timed out after 120 seconds"])
        self.assertIn("did not produce usable evidence", proof["reason"])
        self.assertEqual(proof["reason_code"], "incomplete_evidence")
        self.assertEqual(proof["comparisons"][0]["cases"], {})

    def test_truncated_output_cannot_hide_an_error_behind_a_failure(self):
        mixed = subtest_module({"test_a_mixed": [("a  b", "a-b")], "test_b_runs": SUBTEST_CASES["test_collapses_runs"]})
        mixed = mixed.replace("    def test_b_runs", "        with self.subTest(title='parts'):\n"
                              "            self.assertEqual(slugs.slug_parts('a b'), ['a', 'b'])\n\n    def test_b_runs")
        fixed = FIXED + "\n\ndef slug_parts(title):\n    return slugify(title).split('-')\n"
        _, proof = self.change(ScriptedModel(mixed, fixed), ProofRunner("truncate"), expected_status="blocked")
        for report in (proof, self.change(ScriptedModel(subtest_module()), ProofRunner("truncate"), expected_status="blocked")[1]):
            before = report["comparisons"][0]["baseline_with_tests"]
            self.assertIn("truncated", before["error"])
            self.assertEqual(before["output"], "")
            self.assertEqual(report["status"], "not_demonstrated")
            self.assertEqual(report["fail_to_pass"], [])
            self.assertEqual(report["reason_code"], "incomplete_evidence")


# Real verbose transcripts of the same module; traceback frames are omitted.
PY39 = """\
test_a_subtests (test_sample.Sample) ... test_b_plain (test_sample.Sample) ... ok
test_c_documented (test_sample.Sample)
Documented subtest error. ... test_d_plain_failure (test_sample.Sample) ... FAIL

{sep}
ERROR: test_c_documented (test_sample.Sample) (value=1)
Documented subtest error.
{dash}
NameError: name 'missing_name' is not defined

{sep}
FAIL: test_a_subtests (test_sample.Sample) (value=1)
{dash}
AssertionError: 1 != 0

{sep}
FAIL: test_a_subtests (test_sample.Sample) (value=2)
{dash}
AssertionError: 2 != 0

{sep}
FAIL: test_a_subtests (test_sample.Sample) (value=3)
{dash}
AssertionError: 3 != 0

{sep}
FAIL: test_d_plain_failure (test_sample.Sample)
{dash}
AssertionError: 1 != 2

{dash}
Ran 4 tests in 0.000s

FAILED (failures=4, errors=1)
""".format(sep="=" * 70, dash="-" * 70)
PY311 = PY39.replace("test_a_subtests (test_sample.Sample) ... test_b_plain (test_sample.Sample) ... ok\n", (
    "test_a_subtests (test_sample.Sample.test_a_subtests) ... \n"
    + "".join(f"  test_a_subtests (test_sample.Sample.test_a_subtests) (value={n}) ... FAIL\n" for n in (1, 2, 3))
    + "test_b_plain (test_sample.Sample.test_b_plain) ... ok\n")).replace(
    "Documented subtest error. ... test_d_plain_failure (test_sample.Sample) ... FAIL\n",
    "Documented subtest error. ... \n  test_c_documented (test_sample.Sample.test_c_documented) (value=1)\n"
    "Documented subtest error. ... ERROR\ntest_d_plain_failure (test_sample.Sample.test_d_plain_failure) ... FAIL\n")
for method in ("test_a_subtests", "test_b_plain", "test_c_documented", "test_d_plain_failure"):
    PY311 = PY311.replace(f"{method} (test_sample.Sample)", f"{method} (test_sample.Sample.{method})")

OUTCOME_MODULE = '''\
import unittest


class Outcomes(unittest.TestCase):
    def test_a_subtests_fail(self):
        for value in (1, 2, 3):
            with self.subTest(value=value):
                self.assertEqual(value, 0)

    def test_b_passes_after_subtests(self):
        pass

    def test_c_documented_subtests(self):
        """A docstring line."""
        for value in (1, 2):
            with self.subTest(value=value):
                self.assertEqual(value, 1)

    def test_d_plain_failure(self):
        self.assertEqual(1, 2)

    def test_e_subtest_error(self):
        with self.subTest("lookup"):
            missing_name

    def test_f_failure_and_error(self):
        with self.subTest(part=1):
            self.assertTrue(False)
        with self.subTest(part=2):
            missing_name

    def test_g_skipped(self):
        self.skipTest("not applicable")

    @unittest.expectedFailure
    def test_h_expected_failure(self):
        self.assertEqual(1, 2)

    def test_i_failure_then_teardown_error(self):
        self.addCleanup(lambda: missing_name)
        self.assertEqual(1, 2)


class BrokenSetUp(unittest.TestCase):
    def setUp(self):
        missing_name

    def test_setup_error(self):
        pass


class BrokenClass(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        missing_name

    def test_never_runs(self):
        pass
'''


class OutcomeParsingTests(unittest.TestCase):
    def test_transcripts_from_python_39_and_311_formats(self):
        expected = {
            "test_sample.Sample.test_a_subtests": {"status": "FAIL", "failures": 3, "errors": 0},
            "test_sample.Sample.test_b_plain": {"status": "ok", "failures": 0, "errors": 0},
            "test_sample.Sample.test_c_documented": {"status": "ERROR", "failures": 0, "errors": 1},
            "test_sample.Sample.test_d_plain_failure": {"status": "FAIL", "failures": 1, "errors": 0},
        }
        for name, output in (("3.9", PY39), ("3.11", PY311)):
            with self.subTest(name):
                results = verification.test_outcomes(output)
                self.assertEqual(results, expected)
                self.assertTrue(verification.errors_attributed(output, results))
                # Removing the error block, as a truncated head would, leaves the error unattributed.
                cut = output[output.index("=" * 70 + "\nFAIL:"):]
                self.assertFalse(verification.errors_attributed(cut, verification.test_outcomes(cut)))

    def test_a_log_line_with_its_time_does_not_hide_the_status_after_it(self):
        """Streamlit prints one for each test that runs without its server, in the middle of the test's line."""
        note = "missing ScriptRunContext! This warning can be ignored when running in bare mode."
        for said in ("2031-02-03 04:05:06.789 WARNING streamlit.runtime.scriptrunner_utils.script_run_context: Thread 'MainThread': ",
                     "2031-02-03 04:05:06.789 Thread 'MainThread': "):
            for status in ("ok", "FAIL"):
                output = f"test_a (test_sample.Sample) ... {said}{note}\n{said}{note}\n{status}\n"
                self.assertEqual(verification.test_outcomes(output)["test_sample.Sample.test_a"]["status"], status)
            for unfinished in (f"{said}ok\n", f"{said}{note}\nprinted by the test\nok\n"):
                found = verification.test_outcomes("test_a (test_sample.Sample) ... " + unfinished)
                self.assertNotEqual(found.get("test_sample.Sample.test_a", {}).get("status"), "ok")

    def test_current_interpreter_outcomes(self):
        with tempfile.TemporaryDirectory() as directory:
            Path(directory, "test_outcomes_sample.py").write_text(OUTCOME_MODULE)
            output = subprocess.run([sys.executable, "-m", "unittest", "-v", "test_outcomes_sample"], cwd=directory,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True).stdout
        results = verification.test_outcomes(output)
        status = {key.rpartition(".")[2]: value["status"] for key, value in results.items()}
        self.assertEqual(status, {
            "test_a_subtests_fail": "FAIL", "test_b_passes_after_subtests": "ok",
            "test_c_documented_subtests": "FAIL", "test_d_plain_failure": "FAIL",
            "test_e_subtest_error": "ERROR", "test_f_failure_and_error": "ERROR",
            "test_g_skipped": "skipped 'not applicable'", "test_h_expected_failure": "expected failure",
            "test_i_failure_then_teardown_error": "ERROR", "test_setup_error": "ERROR", "setUpClass": "ERROR",
        }, output)
        self.assertEqual(results["test_outcomes_sample.Outcomes.test_a_subtests_fail"]["failures"], 3)
        self.assertTrue(verification.errors_attributed(output, results), output)

    def test_spoofed_failure_report_is_not_attributed(self):
        spoof = "=" * 70 + "\nFAIL: test_b_plain (test_sample.Sample)\n"
        output = PY39.replace("\n\n" + "=" * 70 + "\nERROR:", "\n\n" + spoof + "\n\n" + "=" * 70 + "\nERROR:", 1)
        results = verification.test_outcomes(output)
        self.assertEqual(results["test_sample.Sample.test_b_plain"]["status"], "ambiguous")
        self.assertFalse(verification.errors_attributed(output, results))

    def test_request_wording_sets_the_expected_evidence(self):
        intent = verification.change_intent
        for request, expected in (
                ("Fix separator collapsing in slugs", "fix"),
                ("Implement recommendation 2\nCorrect the zero boundary.", "fix"),
                ("Extract a helper without changing behavior", "refactor"),
                ("Add a parser without changing the output of existing calls", "refactor"),
                ("Refactor the parser and fix the off-by-one", "fix"),
                ("Rename the internal helpers", "refactor"),
                ("Add a slug_parts helper", "feature"),
                ("Require username when saving.", None)):
            with self.subTest(request):
                self.assertEqual(intent(request), expected)
        self.assertEqual(intent("Add a slug_parts helper", repair=True), "fix")

    def test_records_without_a_category_still_display(self):
        old = {"proof_of_fix": {"status": "not_demonstrated", "fail_to_pass": [], "pass_on_both": ["t.py::A.test"],
                                "reason": "No changed test was observed failing on the baseline and passing on the candidate."}}
        shown = io.StringIO()
        with contextlib.redirect_stdout(shown):
            show_proof(old)
        self.assertEqual(shown.getvalue().splitlines(), [
            "Proof of fix: not_demonstrated", "  Passed on both: t.py::A.test",
            "  No changed test was observed failing on the baseline and passing on the candidate."])

    def test_narrowed_discovery_follows_the_configured_command(self):
        command = verification.module_command
        found = verification._discovery(("py", "-B", "-m", "unittest", "discover", "-q", "-s", "tests", "-b", "-t", "."))
        self.assertEqual(command(found, "tests/unit/test_a[1].py"), (
            ("py", "-B", "-m", "unittest", "discover", "-s", "tests", "-t", ".", "-b", "-p", "test_a[[]1].py", "-v"),
            "tests.unit.test_a[1]"))
        found = verification._discovery(("py", "-m", "unittest", "discover", "-s", "tests", "-p", "*_check.py"))
        self.assertIsNone(command(found, "tests/test_a.py"))
        self.assertEqual(command(found, "tests/a_check.py")[1], "a_check")
        self.assertIsNone(command(found, "other/b_check.py"))
        self.assertEqual(verification.discovery_root(("py", "-m", "unittest", "discover", "-s", "tests")),
                         PurePosixPath("tests"))
        self.assertIsNone(verification._discovery(("py", "-m", "unittest", "discover", "-k", "x")))


if __name__ == "__main__":
    unittest.main()
