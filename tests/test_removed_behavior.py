"""A feature removed on purpose while protected tests still require it, in a disposable fictional project.

garden/notes.py has tidy(), label() and slug(). The owner asks to remove label(). The project's tests are protected
and nothing in its settings opens them. RockFlow finds the tests that describe label(), writes their removal itself,
and asks the owner once.

Model replies are scripted. Git, the project's unittest runs on the local runner, approvals and acceptance are real
and stay inside the temporary directory.
"""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from rockflow import evolution, retirement
from rockflow.core import Record, Stop, load, save
from rockflow.git import GitRepo
from rockflow.workspace import RUNNER
from test_regression_evolution import BEFORE, CODE, NOTES, SOURCE, TAG_TESTS, TAGS, TESTS, VALUE, Garden, Model, findings, revised
from test_verification_workflow import HAS_STREAMLIT, ROOT, approval

REMOVE = "Remove the label function."
GONE = dict(path=SOURCE, old="def label(text):\n    return text.title()\n\n\n", new="")
LABEL = '\n    def test_label(self):\n        self.assertEqual(notes.label("fern"), "Fern")\n'


class Removal(Garden):
    """The settings register writes: every test protected, none declared as changeable."""
    project_tests = []
    tests = TESTS + LABEL

    def pending(self, *edits, **options):
        run = self.send(*(edits or (GONE,)), **dict(dict(request=REMOVE), **options))
        self.assertEqual(run["status"], "needs_input", run.get("error"))
        self.assertIn("retirement_review", run)
        self.assertFalse(any("checks" in attempt for attempt in run["attempts"]))
        return run

    def agree(self, run):
        return self.ws.send(self.chat, retirement.reply(run["retirement_review"]))

    def removed(self, *edits, **options):
        run = self.agree(self.pending(*edits, **options))
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertTrue(self.ws.acceptance("garden", run["id"])["eligible"])
        self.assertEqual(self.repo.head("main"), self.base)
        return run

    def content(self, run, path=NOTES):
        return self.repo.git("cat-file", "blob", run["candidate_tree"] + ":" + path).decode()

    def changes(self, run):
        return [(row["test"], row["change"]) for row in run["proof_of_fix"]["test_evolution"]["tests"]]


class AskedOnce(Removal):
    def test_the_owner_sees_the_tests_says_yes_once_and_can_accept(self):
        run = self.pending()
        self.assertIn("Notes.test_label", run["question"])
        self.assertIn("label", run["question"])
        self.assertNotIn("test_tidy", run["question"])
        ready = self.agree(run)
        self.assertEqual(ready["status"], "ready", ready.get("error"))
        self.assertEqual(self.changes(ready), [(NOTES + "::Notes.test_label", "retired")])
        self.assertEqual(self.content(ready), TESTS)  # Every other test, byte for byte.
        self.assertEqual(sorted(ready["files_modified"]), [SOURCE, NOTES])
        self.assertEqual(ready["proof_of_fix"]["status"], evolution.STATUS)
        self.assertEqual(len(self.model.reviewed), 1)
        self.assertEqual(self.model.reviewed[0]["test_evolution"]["tests"][0]["change"], "retired")
        engine = self.ws.engine("garden")
        engine.accept(ready["id"], ready["commit"])
        self.assertEqual(self.repo.output("rev-parse", "main^{tree}"), ready["candidate_tree"])

    def test_a_plan_and_an_edit_that_name_the_protected_test_do_not_stop_it(self):
        run = self.removed(GONE, revised(TESTS[-60:], "        pass\n"))
        self.assertEqual(self.content(run), TESTS)
        self.assertEqual(self.model.implement_calls, 1)

    def test_an_approval_to_run_tests_is_not_this_yes(self):
        run = self.pending()
        review = run["retirement_review"]
        for reply in (approval(run), "yes", retirement.reply(dict(review, digest="0" * 64))):
            with self.subTest(reply), self.assertRaisesRegex(Stop, "removes existing tests"):
                self.ws.send(self.chat, reply)
        waiting = self.ws.view(self.chat)["turns"][-1]["run"]
        self.assertEqual((waiting["status"], waiting["retirement_review"]), ("needs_input", review))

    def test_the_owner_is_told_the_names_the_request_does_not_mention(self):
        run = self.pending(request="Remove the old way of titling plants.")
        self.assertIn("does not mention label", run["question"])
        self.assertNotIn("does not mention", self.fresh()["question"])

    def fresh(self):
        self.again()
        return self.pending()


class ACallerThatWouldComeBackEmpty(Removal):
    def test_one_line_that_fills_a_list_the_caller_still_uses(self):
        """No test runs show(), so nothing but this rule would notice that it returns nothing any more."""
        line = "    out.extend(label(t) for t in ts)\n"
        for used in ("out", "len(out)"):
            with self.subTest(used):
                self.again()
                self.commit(SOURCE, BEFORE + "\n\ndef show(ts):\n    out = []\n" + line + "    return " + used + "\n")
                run = self.unrun(self.send(GONE, dict(path=SOURCE, old=line, new=""), request=REMOVE), "changes other code")
                self.assertEqual(run["blocker"]["code"], "more_than_a_removal")
                self.assertNotIn("retirement_review", run)


class WhatIsRetired(Removal):
    def test_only_the_assertions_about_the_removed_code_leave_a_shared_test(self):
        both = ('\n    def test_both(self):\n        name = "fern"\n        shown = notes.label(name)\n'
                '        self.assertEqual(notes.slug("A B"), "a_b")\n        self.assertEqual(shown, "Fern")\n')
        self.commit(NOTES, TESTS + both)
        run = self.removed()
        self.assertEqual(self.changes(run), [(NOTES + "::Notes.test_both", "narrowed")])
        self.assertEqual(self.content(run), TESTS + '\n    def test_both(self):\n        name = "fern"\n'
                                                    '        self.assertEqual(notes.slug("A B"), "a_b")\n')

    def test_an_import_of_the_removed_name_goes_and_the_other_tests_stay(self):
        direct = ("import unittest\nfrom notes import label, slug\n\n\nclass Direct(unittest.TestCase):\n"
                  '    def test_label(self):\n        self.assertEqual(label("fern"), "Fern")\n\n'
                  '    def test_slug(self):\n        self.assertEqual(slug("A B"), "a_b")\n')
        self.commit(NOTES, TESTS)
        self.commit("tests/test_direct.py", direct)
        run = self.removed()
        self.assertEqual(self.changes(run), [("tests/test_direct.py::Direct.test_label", "retired")])
        self.assertEqual(self.content(run, "tests/test_direct.py"),
                         "import unittest\nfrom notes import slug\n\n\nclass Direct(unittest.TestCase):\n"
                         '    def test_slug(self):\n        self.assertEqual(slug("A B"), "a_b")\n')

    def test_a_class_and_a_file_about_nothing_else_go_completely(self):
        alone = ("import unittest\nfrom notes import label\n\n\nclass Labels(unittest.TestCase):\n"
                 '    def test_one(self):\n        self.assertEqual(label("fern"), "Fern")\n\n'
                 '    def test_two(self):\n        self.assertEqual(label("moss"), "Moss")\n')
        self.commit("tests/test_labels.py", alone)
        self.commit(NOTES, TESTS + "\n\nclass Titles(unittest.TestCase):\n" + LABEL[1:])
        run = self.removed()
        self.assertEqual(self.content(run), TESTS)
        self.assertNotIn("tests/test_labels.py", self.repo.entries(run["candidate_tree"]))
        self.assertEqual(len(self.changes(run)), 3)
        self.ws.engine("garden").accept(run["id"], run["commit"])
        self.assertFalse((self.repo.root / "tests/test_labels.py").exists())

    def test_a_test_that_cannot_be_separated_stops_before_the_owner_is_asked(self):
        for name, more, why in (
                ("one assertion about both", '        self.assertEqual((notes.label("a"), notes.slug("A B")), ("A", "a_b"))\n', "test_mixed"),
                ("shared setup", None, "setUp")):
            with self.subTest(name):
                self.again()
                self.commit(NOTES, TESTS + ("\n    def test_mixed(self):\n" + more if more else
                                            "\n    def setUp(self):\n        self.assertTrue(notes.tidy('a'))\n" + LABEL))
                run = self.unrun(self.send(GONE, request=REMOVE), why if more else "setup")
                self.assertEqual(run["blocker"]["code"], "removed_behavior_still_tested")

    def test_a_check_of_kept_code_is_never_dropped_or_cut_in_half(self):
        """Each test also checks slug, in a way that is easy to overlook. RockFlow names the test and asks nothing."""
        helper = TESTS.replace("import notes\n", "import notes\n\n\ndef format(text):\n    return notes.slug(text)\n")
        direct = TESTS.replace("import notes\n", "import notes\nfrom notes import slug\n")
        kept = '        self.assertEqual(notes.tidy(" x "), "x")\n'
        for name, head, body in (
                ("a value derived from it", TESTS, '        raw = notes.slug("A B")\n        shown = raw.strip()\n'
                 '        self.assertEqual([shown, notes.label("fern")], ["a_b", "Fern"])\n' + kept),
                ("a list it was added to", TESTS, '        seen = []\n        seen.append(notes.slug("A B"))\n'
                 '        self.assertEqual([*seen, notes.label("fern")], ["a_b", "Fern"])\n' + kept),
                ("a list both were added to", TESTS, '        seen = []\n        seen.append(notes.slug("A B"))\n'
                 '        seen.append(notes.label("fern"))\n        self.assertEqual(seen, ["a_b", "Fern"])\n' + kept),
                ("a helper named like a builtin", helper, '        self.assertEqual(notes.label("fern"), "Fern")\n'
                 '        self.assertEqual((format("A B"), notes.label("a")), ("a_b", "A"))\n'),
                ("a name a comprehension reuses", direct, '        self.assertEqual([notes.label(slug) for slug in ("fern",)], ["Fern"])\n'
                 '        self.assertEqual((slug("A B"), notes.label("a")), ("a_b", "A"))\n'),
                ("an assertion of the project's own", TESTS + "\n    def assertSlugs(self, text, wanted):\n"
                 "        self.assertEqual(notes.slug(text), wanted)\n", '        self.assertSlugs(notes.label("a b"), "a_b")\n' + kept),
                ("an import inside try, named like a builtin", TESTS.replace("import notes\n", "import notes\ntry:\n    from notes import slug as "
                 "format\nexcept ImportError:\n    pass\n"), '        self.assertEqual((format("A B"), notes.label("a")), ("a_b", "A"))\n' + kept),
                ("an import inside the test, named like a builtin", TESTS, '        from notes import slug as format\n'
                 '        self.assertEqual((format("A B"), notes.label("a")), ("a_b", "A"))\n' + kept),
                ("a list under two names", TESTS, '        seen = []\n        also = seen\n        also.append(notes.slug("A B"))\n'
                 '        self.assertEqual([*seen, notes.label("fern")], ["a_b", "Fern"])\n' + kept),
                ("the method of a list", TESTS, '        seen = []\n        add = seen.append\n        add(notes.slug("A B"))\n'
                 '        self.assertEqual([*seen, notes.label("fern")], ["a_b", "Fern"])\n' + kept),
                ("a list inside another", TESTS, '        seen = []\n        box = []\n        box.append(seen)\n'
                 '        box[0].append(notes.slug("A B"))\n        self.assertEqual([*seen, notes.label("fern")], ["a_b", "Fern"])\n' + kept),
                ("an assertion method that is replaced", TESTS + "\n    def check(self, text, wanted):\n        self.assertIs(notes.slug(text), "
                 "wanted)\n\n    assertEquals = assertIn = check\n", '        self.assertIn(notes.label("a b"), "a_b")\n' + kept),
                ("an import by name", TESTS, '        self.assertEqual((notes.label("a"), __import__("notes").slug("A B")), ("A", "a_b"))\n')):
            with self.subTest(name):
                self.again()
                self.commit(NOTES, head + "\n    def test_both(self):\n" + body)
                run = self.unrun(self.send(GONE, request=REMOVE), "test_both")
                self.assertEqual(run["blocker"]["code"], "removed_behavior_still_tested")

    def test_a_check_beside_it_keeps_its_place(self):
        head = TESTS.replace("import notes\n", "import notes\n\n\ndef format(text):\n    return notes.slug(text)\n")
        test = "\n    def test_both(self):\n{}" + '        self.assertEqual(format("A B"), "a_b")\n'
        self.commit(NOTES, head + test.format('        self.assertEqual([notes.label(name) for name in ("fern",)], ["Fern"])\n'))
        run = self.removed()
        self.assertEqual(self.changes(run), [(NOTES + "::Notes.test_both", "narrowed")])
        self.assertEqual(self.content(run), head + test.format(""))

    def test_a_test_that_did_not_pass_on_the_original_is_not_offered(self):
        self.commit(NOTES, TESTS + LABEL.replace("    def", "    @unittest.skip('later')\n    def"))
        self.unrun(self.send(GONE, request=REMOVE), "test_label")


class WhatACallerLoses(unittest.TestCase):
    """The rule alone, on two versions of a file: whether a statement that leaves was about the removed code only."""

    def only_removes(self, body, gone, head=""):
        label, tidy = "def label(text):\n    return text.title()\n\n\n", "def tidy(text):\n    return text.strip()\n\n\n"
        self.assertIn(gone, body)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            repo = GitRepo(root)
            repo.init("main")
            repo.git("config", "user.name", "Example")
            repo.git("config", "user.email", "example@example.invalid")
            (root / "pay.py").write_text("def charge(x):\n    return x\n")
            trees = []
            for text in (head + label + tidy + body, head + tidy + body.replace(gone, "", 1)):
                (root / "notes.py").write_text(text)
                repo.git("add", ".")
                repo.git("commit", "-m", "A fictional version")
                trees.append(repo.head("main"))
            return evolution._removed_names(repo, *trees, ["notes.py"], *map(repo.entries, trees), callers=True)[1]

    def test_a_statement_that_did_something_else_too(self):
        for name, body, gone, head in (
                ("a row with other data", "def f(ps):\n    rows = []\n    for p in ps:\n        rows.append((label(p), p))\n    return rows\n",
                 "    for p in ps:\n        rows.append((label(p), p))\n", ""),
                ("a sum", "def f(total, fee):\n    total += fee - label(total)\n    return total\n", "    total += fee - label(total)\n", ""),
                ("a sum with a number", "def f(total):\n    total = total + 5 - label(total)\n    return total\n",
                 "    total = total + 5 - label(total)\n", ""),
                ("a printed text", "def f(name):\n    print(f'{name}: {label(name)}')\n    return name\n",
                 "    print(f'{name}: {label(name)}')\n", ""),
                ("other data in a file", "def f(name, total, out):\n    json.dump([label(name), total], out)\n    return total\n",
                 "    json.dump([label(name), total], out)\n", "import json\n"),
                ("a step of an iterator", "def f(rows):\n    label(next(rows))\n    return list(rows)\n", "    label(next(rows))\n", ""),
                ("an item taken out", "def f():\n    rows = [1, 2]\n    label(rows.pop())\n    return rows\n", "    label(rows.pop())\n", ""),
                ("a method handed over", "class S:\n    def f(self, xs):\n        print(label('a'), *map(self.charge, xs))\n        return xs\n",
                 "        print(label('a'), *map(self.charge, xs))\n", ""),
                ("an imported function handed over", "def f(xs):\n    print(label(sorted(xs, key=charge)))\n    return xs\n",
                 "    print(label(sorted(xs, key=charge)))\n", "from pay import charge\n"),
                ("a function handed over", "def f(xs):\n    print(label(charge))\n    return xs\n", "    print(label(charge))\n",
                 "from pay import charge\n"),
                ("a first value", "def f(items):\n    item = [label(item) for item in items]\n    return item\n",
                 "    item = [label(item) for item in items]\n", ""),
                ("a conversion", "def f(t):\n    t = int(label(t))\n    return t\n", "    t = int(label(t))\n", ""),
                ("an order", "def f(t):\n    t = sorted(label(t))\n    return t\n", "    t = sorted(label(t))\n", ""),
                ("a filter", "def f(t):\n    t = [label(x) for x in t if x]\n    return t\n", "    t = [label(x) for x in t if x]\n", ""),
                ("a default", "def f(t):\n    t = label(t) if t else 'none'\n    return t\n", "    t = label(t) if t else 'none'\n", ""),
                ("another default", "def f(t):\n    t = label(t) or 'none'\n    return t\n", "    t = label(t) or 'none'\n", ""),
                ("an added text", "def f(t):\n    t = f'<b>{label(t)}</b>'\n    return t\n", "    t = f'<b>{label(t)}</b>'\n", ""),
                ("a path", "def f(t):\n    t = os.path.abspath(label(t))\n    return t\n", "    t = os.path.abspath(label(t))\n", "import os\n"),
                ("the end of the program", "def f(ok):\n    if not ok:\n        sys.exit(label('bad'))\n    return ok\n",
                 "    if not ok:\n        sys.exit(label('bad'))\n", "import sys\n"),
                ("the end of the program by another name", "def f(ok):\n    if not ok:\n        die(label('bad'))\n    return ok\n",
                 "    if not ok:\n        die(label('bad'))\n", "from sys import exit as die\n"),
                ("a list the loop fills", "def f(ts):\n    out = []\n    for t in ts:\n        out.append(label(t))\n    return ', '.join(out)\n",
                 "    for t in ts:\n        out.append(label(t))\n", ""),
                ("a sum the loop makes", "def f(ts):\n    total = 0\n    for t in ts:\n        total += len(label(t))\n    return total\n",
                 "    for t in ts:\n        total += len(label(t))\n", ""),
                ("a list filled at once", "def f(t):\n    out = []\n    out.extend(label(x) for x in t)\n    return out\n", "    out.extend(label(x) for x in t)\n", ""),
                ("a list filled with a list", "def f(t):\n    out = ['a']\n    out.extend([label(x) for x in t])\n    return out\n", "    out.extend([label(x) for x in t])\n", ""),
                ("a list filled with the result", "def f(t):\n    out = ['a']\n    out.extend(label(t))\n    return out\n", "    out.extend(label(t))\n", ""),
                ("a dictionary filled at once", "def f(t):\n    out = {}\n    out.update({x: label(x) for x in t})\n    return out\n", "    out.update({x: label(x) for x in t})\n", ""),
                ("a list in a list", "def f(t):\n    out = ['a']\n    out.append([label(x) for x in t])\n    return out\n", "    out.append([label(x) for x in t])\n", ""),
                ("a list added on", "def f(t):\n    out = ['a']\n    out += [label(x) for x in t]\n    return out\n", "    out += [label(x) for x in t]\n", ""),
                ("a result added on", "def f(t):\n    out = ['a']\n    out += label(t)\n    return out\n", "    out += label(t)\n", ""),
                ("a sum at once", "def f(t):\n    out = 0\n    out += sum(len(label(x)) for x in t)\n    return out\n", "    out += sum(len(label(x)) for x in t)\n", ""),
                ("the only item", "def f(t):\n    out = []\n    out.append(label(t))\n    return out\n", "    out.append(label(t))\n", ""),
                ("the only text", "def f(t):\n    out = ''\n    out += label(t)\n    return out\n", "    out += label(t)\n", ""),
                ("the last value of a loop", "def f(ts):\n    for t in ts:\n        print(label(t))\n    return t\n",
                 "    for t in ts:\n        print(label(t))\n", "")):
            with self.subTest(name):
                self.assertFalse(self.only_removes(body, gone, head))

    def leaves(self, before, line, after, head=""):
        body = "def f(ts, given='', other=None):\n" + "".join(f"    {part}\n" for part in (before + line + after))
        gone = "".join(f"    {part}\n" for part in line)
        return self.only_removes(body, gone, head)

    def test_what_stays_would_go_on_with_an_empty_or_unfinished_value(self):
        for name, before, line, after, head in (
                ("a list handed over to be filled", ["out = []"], ["label(ts, out)"], ["return out"], ""),
                ("by keyword", ["out = []"], ["label(ts, into=out)"], ["return out"], ""),
                ("its method handed over", ["out = []"], ["label(ts, out.append)"], ["return out"], ""),
                ("a dict", ["out = {}"], ["label(out)"], ["return len(out)"], ""),
                ("a buffer", ["out = io.StringIO()"], ["label(ts, out)"], ["return out.getvalue()"], "import io\n"),
                ("a default dict", ["out = defaultdict(list)"], ["label(ts, out)"], ["return out"], "from collections import defaultdict\n"),
                ("a parser", ["p = ArgumentParser('tea')"], ["label(p)"], ["return p.parse_args(ts)"], "from argparse import ArgumentParser\n"),
                ("in a loop", ["out = []"], ["for t in ts:", "    label(t, out)"], ["return out"], ""),
                ("under a condition", ["out = []"], ["if ts:", "    label(ts, out)"], ["return out"], ""),
                ("in a condition", ["out = []"], ["if label(ts, out):", "    print(label(ts))"], ["return out"], ""),
                ("with a result nothing reads", ["out = []"], ["done = label(ts, out)"], ["return out"], ""),
                ("a step from None", ["best = None"], ["best = label(best)"], ["return best"], ""),
                ("a step from zero", ["total = 0"], ["total = label(ts, total)"], ["return total"], ""),
                ("a step from an empty list", ["out = []"], ["out = label(ts, out)"], ["return out"], ""),
                ("a step under a condition", ["best = None"], ["if ts:", "    best = label(best)"], ["return best"], ""),
                ("a step from a default", [], ["other = label(other)"], ["return other"], ""),
                ("a step for a missing value", [], ["if ts is None:", "    ts = label(ts)"], ["return ts"], ""),
                ("a sum from Decimal zero", ["n = Decimal('0')"], ["n += label(ts)"], ["return n"], "from decimal import Decimal\n"),
                ("a sum from no time", ["n = timedelta(0)"], ["n += label(ts)"], ["return n"], "from datetime import timedelta\n"),
                ("a text from an empty default", [], ["given += label(ts)"], ["return given"], ""),
                ("content only under a condition", ["out = []", "if not ts:", "    out.append('none')"], ["out.append(label(ts))"], ["return out"], ""),
                ("text only under a condition", ["out = ''", "if not ts:", "    out += 'none'"], ["out += label(ts)"], ["return out"], ""),
                ("content only after an error", ["out = []", "try:", "    int(ts)", "except ValueError:", "    out.append('bad')"],
                 ["out.append(label(ts))"], ["return out"], ""),
                ("emptied again", ["out = [ts]", "print(out)", "out = []"], ["out.append(label(ts))"], ["return out"], ""),
                ("used before the next content", ["out = []"], ["out.append(label(ts))"], ["print(out)", "out = [ts]", "return out"], ""),
                ("read by position", ["out = [ts]"], ["out.append(label(ts))"], ["return out[-1]"], ""),
                ("read by slice", ["out = [ts]"], ["out.insert(0, label('name'))"], ["return out[1:]"], ""),
                ("taken out", ["out = [ts]"], ["out.append(label(ts))"], ["return out.pop()"], ""),
                ("taken apart", ["out = [ts]"], ["out.append(label(ts))"], ["a, b = out", "return b"], ""),
                ("spread out", ["out = [ts]"], ["out.append(label(ts))"], ["return '{} {}'.format(*out)"], ""),
                ("a list of problems", ["bad = []"], ["label(ts, bad)"], ["if bad:", "    return False", "return True"], ""),
                ("a list of problems by append", ["bad = []"], ["bad.append(label(ts))"], ["if bad:", "    raise ValueError(ts)", "return ts"], ""),
                ("a loop over it", ["out = []"], ["label(ts, out)"], ["for x in out:", "    print(x)", "return ts"], ""),
                ("a loop while it lasts", ["out = []"], ["label(ts, out)"], ["while out:", "    return 1", "return 0"], ""),
                ("a value that may be missing", ["found = None"], ["found = label(found)"], ["if found is None:", "    return 0", "return 1"], ""),
                ("a sum in a condition", ["n = 0"], ["n += label(ts)"], ["if n > 3:", "    return 1", "return 0"], ""),
                ("read by a function in it", ["out = []"], ["label(ts, out)"], ["def show():", "    return out", "return show()"], ""),
                ("read by a class in it", ["out = []"], ["label(ts, out)"], ["class C:", "    rows = out", "return C"], ""),
                ("two first values in one line", ["out, seen = [], set()"], ["label(ts, out)"], ["return out"], ""),
                ("two numbers in one line", ["n, m = 0, 1"], ["n += label(ts)"], ["return n"], ""),
                ("a record of nothing yet", ["s = {'total': 0, 'name': ts}"], ["label(ts, s)"], ["return s['total']"], ""),
                ("a list in a record", ["s = {'bad': []}"], ["label(ts, s['bad'])"], ["return s"], ""),
                ("places to fill", ["out = [None] * len(ts)"], ["label(ts, out)"], ["return out"], ""),
                ("empty on one way", ["out = [] if ts else ['x']"], ["label(ts, out)"], ["return out"], ""),
                ("empty unless given", ["other = other or []"], ["label(ts, other)"], ["return other"], ""),
                ("empty when missing", ["if other is None:", "    other = []"], ["label(ts, other)"], ["return other"], ""),
                ("an attribute just emptied", ["ts.rows = []"], ["label(ts.rows)"], ["return ts.rows"], ""),
                ("an object with one", ["ts.rows = []"], ["label(ts)"], ["return ts.rows"], ""),
                ("two attributes just emptied", ["ts.rows, ts.count = [], 0"], ["label(ts.rows)"], ["return ts.rows"], ""),
                ("an attribute cleared", ["ts.rows.clear()"], ["label(ts.rows)"], ["return ts.rows"], ""),
                ("empty groups", ["out = {t: [] for t in ts}"], ["label(ts, out)"], ["return out"], ""),
                ("empty rows", ["out = [[] for t in ts]"], ["label(ts, out)"], ["return out"], ""),
                ("zeros by name", ["out = {t: 0 for t in ts}"], ["label(ts, out)"], ["return out"], ""),
                ("a record made by a call", ["out = dict(name=ts, bad=[])"], ["label(out)"], ["return out['bad']"], ""),
                ("zeros made by a call", ["out = dict.fromkeys(ts, 0)"], ["label(out)"], ["return out"], ""),
                ("an object with an empty list", ["out = Page(ts, [])"], ["label(out)"], ["return out.rows"], ""),
                ("an object that may start empty", ["out = Page(ts)"], ["label(out)"], ["return out.rows"], ""),
                ("a second name for it", ["out = {}", "rows = out['rows'] = []"], ["label(ts, rows)"], ["return out"], ""),
                ("read by locals", [], ["title = label(ts)"], ["return '{title}'.format(**locals())"], ""),
                ("a sorted one by position", ["out = [ts]"], ["out.append(label(ts))"], ["return sorted(out)[1]"], ""),
                ("another name for it", ["out = []", "rows = out"], ["label(ts, rows)"], ["return out"], ""),
                ("printed, and filled", ["out = []"], ["print(label(ts, out))"], ["return out"], ""),
                ("what was printed", ["b = io.StringIO()"], ["with redirect_stdout(b):", "    label(ts)"], ["return b.getvalue()"],
                 "import io\nfrom contextlib import redirect_stdout\n"),
                ("as many as there are places", ["out = [ts]"], ["out.append(label(ts))"], ["return '%s %s' % tuple(out)"], ""),
                ("a check", ["ok = True"], ["ok &= label(ts)"], ["return ok"], ""),
                ("a factor", ["n = len(ts)"], ["n *= label(ts)"], ["return n"], ""),
                ("a folder made", [], ["os.makedirs(label(ts))"], ["return open(ts + '/a', 'w')"], "import os\n"),
                ("a setting", [], ["os.environ.setdefault('MODE', label(ts))"], ["return os.environ['MODE']"], "import os\n"),
                ("a search path", [], ["sys.path.insert(0, label(ts))"], ["return ts"], "import sys\n"),
                ("a chosen seed", [], ["random.seed(label(ts))"], ["return random.random()"], "import random\n"),
        ):
            with self.subTest(name):
                self.assertFalse(self.leaves(before, line, after, head))

    def test_an_attribute_another_method_reads(self):
        start = "class Shelf:\n    def __init__(self, names):\n        self.names = names\n        self.rows = []\n"
        read = "\n    def all(self):\n        return self.rows\n"
        fill = "\n    def add(self, row):\n        self.rows.append(row)\n"
        for name, line, rest, expected in (
                ("only the removed code filled it", "        label(names, self.rows)\n", read, False),
                ("through the object", "        label(self)\n", read, False),
                ("in another method", "    def fill(self):\n        print('Filling')\n@        label(self.names, self.rows)\n", read, False),
                ("other code fills it", "        label(names, self.rows)\n", fill + read, True),
                ("another attribute", "        print(label(self.names))\n", read, True),
        ):
            before, at, line = line.rpartition("@")
            with self.subTest(name):
                self.assertIs(self.only_removes(start + before + line + rest, line), expected)

    def test_a_value_declared_outside_the_function(self):
        use, more = "    label(ts, FOUND)\n", "\n\ndef more(t):\n    FOUND.append(t)\n"
        page = "class Page:\n    rows{}\n\n    def fill(self, ts):\n        label(ts, self.rows)\n        return self.rows\n"
        for name, body, gone, head, expected in (
                ("of the module", "FOUND = []\n\n\ndef f(ts):\n" + use + "    return FOUND\n", use, "", False),
                ("by a line of the module", "FOUND = {}\nlabel(FOUND)\n\n\ndef f(t):\n    return FOUND[t]\n", "label(FOUND)\n", "", False),
                ("a local one of that name elsewhere", "FOUND = []\n\n\ndef f(ts):\n" + use + "    return FOUND\n\n\ndef g():\n"
                 "    FOUND = []\n    FOUND.append(1)\n    return FOUND\n", use, "", False),
                ("of the class", page.format(" = []"), "        label(ts, self.rows)\n", "", False),
                ("of a data class", page.format(": list = field(default_factory=list)"), "        label(ts, self.rows)\n",
                 "from dataclasses import field\n", False),
                ("which other code fills", "FOUND = []\n\n\ndef f(ts):\n" + use + "    return FOUND\n" + more, use, "", True),
                ("a fixed text", "NAME = 'tea'\n\n\ndef f():\n    print(label(NAME))\n    return NAME\n", "    print(label(NAME))\n", "", True),
        ):
            with self.subTest(name):
                self.assertIs(self.only_removes(body, gone, head), expected)

    def test_only_the_line_of_the_feature_itself_is_missing(self):
        for name, before, line, after, head in (
                ("one more line", ["out = [ts]"], ["out.append(label(ts))"], ["return ', '.join(out)"], ""),
                ("one more line after a loop", ["out = []", "for t in ts:", "    out.append(t)"], ["out.append(label(ts))"], ["return out"], ""),
                ("one more line by plus", ["out = [ts]"], ["out += [label(ts)]"], ["return out"], ""),
                ("one more joined line", ["out = [ts]"], ["out.append(', '.join(label(t) for t in ts))"], ["return out"], ""),
                ("content on both ways", ["out = []", "if ts:", "    out.append(ts)", "else:", "    out.append('none')"],
                 ["out.append(label(ts))"], ["return out"], ""),
                ("one more text", ["out = 'Tea '"], ["out += label(ts)"], ["return out"], ""),
                ("an annotated number", ["n: int = len(ts)"], ["n += len(label(ts))"], ["return n"], ""),
                ("a step", [], ["ts = label(ts)"], ["return ts"], ""),
                ("a printed line", [], ["print(label(ts))"], ["return ts"], ""),
                ("printed lines", ["out = list(ts)"], ["for t in out:", "    print(label(t))"], ["return out"], ""),
                ("a printed line about a value made here", ["p = Path('tea')"], ["print(label(p))"], ["return p"], "from pathlib import Path\n"),
                ("a number nothing can fill", ["n = 0"], ["print(label(n))"], ["return n"], ""),
                ("an optional value passed on", [], ["label(ts, other)"], ["return other"], ""),
                ("a summary of a filled list", ["out = []", "for t in ts:", "    out.append(t)"], ["print(label(out))"], ["return out"], ""),
                ("a value from other code", ["order = tidy(ts)"], ["print(label(order))"], ["return order"], ""),
                ("an object only shown", ["page = Page(ts)"], ["print(label(page))"], ["return page"], ""),
                ("a record with a zero only shown", ["s = {'name': ts, 'n': 0}"], ["print(label(s))"], ["return s"], ""),
                ("a record with content", ["s = {'name': ts}"], ["print(label(s))"], ["return s"], ""),
                ("a list made from another", ["out = [t for t in ts]"], ["print(label(out))"], ["return out"], ""),
                ("a list nothing else reads", ["out = []"], ["label(ts, out)"], ["return ts"], ""),
        ):
            with self.subTest(name):
                self.assertTrue(self.leaves(before, line, after, head))

    def test_a_statement_about_nothing_else(self):
        for name, body, gone in (
                ("awaited", "async def f(t):\n    await label(t)\n    return t\n", "    await label(t)\n"),
                ("a cleaned argument", "def f(t):\n    print(label(t.strip()))\n    return t\n", "    print(label(t.strip()))\n"),
                ("a printed list", "def f(ts):\n    print([label(t) for t in ts])\n    return ts\n", "    print([label(t) for t in ts])\n"),
                ("a part of a sum", "def f(t):\n    total = len(t)\n    total += len(label(t))\n    return total\n", "    total += len(label(t))\n"),
                ("a step for each", "def f(ts):\n    ts = [label(t) for t in ts]\n    return ts\n", "    ts = [label(t) for t in ts]\n"),
                ("one of two lines", "def f(t):\n    out = []\n    out.append(t)\n    out.append(label(t))\n    return out\n",
                 "    out.append(label(t))\n"),
                ("one of two texts", "def f(t):\n    out = ''\n    out += t\n    out += label(t)\n    return out\n", "    out += label(t)\n"),
                ("a list nothing uses", "def f(t):\n    out = []\n    out.extend(label(x) for x in t)\n    return t\n",
                 "    out.extend(label(x) for x in t)\n"),
                ("one more line of a list", "def f(t):\n    out = [t]\n    out.append(label(t))\n    return out\n", "    out.append(label(t))\n"),
                ("a loop before another", "def f(ts):\n    for t in ts:\n        print(label(t))\n    for t in ts:\n        print(t)\n",
                 "    for t in ts:\n        print(label(t))\n"),
                ("under a condition", "def f(t):\n    if t:\n        print(label(t))\n    return t\n", "    if t:\n        print(label(t))\n"),
                ("a line of the module", "print([label(x) for x in 'ab'])\n", "print([label(x) for x in 'ab'])\n")):
            with self.subTest(name):
                self.assertTrue(self.only_removes(body, gone))


class OutsideTheArea(Removal):
    def test_a_test_in_a_file_the_owner_listed_as_unaffected(self):
        """The original was measured for the planned files alone, before anyone knew that this test goes."""
        config = load(self.config)
        config["checks"][0]["focused"] = [dict(name="notes", paths=[SOURCE], tests=[NOTES], unaffected=[TAGS])]
        save(self.config, config)
        self.again()
        self.commit(TAGS, TAG_TESTS + LABEL)
        self.commit(NOTES, TESTS)
        run = self.removed()
        self.assertEqual(self.changes(run), [(TAGS + "::Tags.test_label", "retired")])


class WhatStaysProtected(Removal):
    def test_a_request_that_removes_nothing_keeps_the_refusal(self):
        run = self.send(CODE, VALUE)
        self.assertEqual((run["status"], run["failure_category"]), ("blocked", "policy"), run.get("error"))
        self.assertEqual(self.model.implement_calls, 0)
        self.again()
        run = self.send(CODE, VALUE, request="Remove the outer spaces and join the words of a plant name with a hyphen.")
        self.unrun(run, "Existing regression files are protected")

    def test_a_removal_word_in_an_ordinary_request_changes_nothing(self):
        """The plan names a protected test, and no edit touches it."""
        save(self.config, dict(load(self.config), corrections=2))
        clean = dict(path=SOURCE, old="text.strip().lower()", new='text.strip().lower().replace("#", "")')
        more = dict(path="tests/test_more.py", old="", new="import unittest\nimport notes\n\n\nclass More(unittest.TestCase):\n"
                    "    def test_hash(self):\n        self.assertEqual(notes.tidy('a#'), 'a')\n")
        for request in ("tidy leaves out every # sign in a plant name.", "tidy removes every # sign from a plant name."):
            with self.subTest(request):
                self.again()
                run = self.send(clean, more, request=request, plan=[SOURCE, NOTES, "tests/test_more.py"])
                self.assertIn("test_review_tree", run, run.get("error"))
                self.assertNotIn("retirement_review", run)
                self.assertNotIn(NOTES, run["plan"]["paths"])
                self.assertEqual(self.repo.git("cat-file", "blob", run["test_review_tree"] + ":" + NOTES).decode(), self.tests)

    def test_a_test_edit_nothing_asked_for_is_sent_back_once(self):
        save(self.config, dict(load(self.config), corrections=2))
        self.again()
        run = self.send(rounds=[[CODE, VALUE], [dict(path=SOURCE, old=BEFORE, new=BEFORE + "\n# tidy\n")]],
                        request="Remove the outer spaces of a plant name.")
        said = ["were left out" in json.dumps(feedback) for feedback in self.model.feedback]
        self.assertEqual((said[:2], sum(said)), ([False, True], 1))

    def test_another_change_to_the_code_stops_before_the_owner_is_asked(self):
        both = BEFORE.replace(GONE["old"], "").replace('replace(" ", "_")', 'replace(" ", "+")')
        run = self.unrun(self.send(dict(path=SOURCE, old=BEFORE, new=both), request=REMOVE), "changes other code")
        self.assertEqual(run["blocker"]["code"], "more_than_a_removal")

    def test_code_that_used_the_removed_function_goes_with_it(self):
        caller = "\n\ndef show(text):\n    print(label(text))\n    return tidy(text)\n"
        self.commit(SOURCE, BEFORE + caller)
        self.removed(GONE, dict(path=SOURCE, old="    print(label(text))\n", new=""))
        self.again()
        self.unrun(self.send(GONE, dict(path=SOURCE, old="    print(label(text))\n    return tidy(text)", new="    return text"),
                             request=REMOVE), "changes other code")

    def test_only_statements_that_used_the_removed_definition_may_go(self):
        """An attribute or a method with the same name is something else, and so is a line of the module itself."""
        for name, extra, old, new in (
                ("an attribute", "\n\ndef show(plant):\n    plant.label = tidy(plant.name)\n    return plant\n", "    plant.label = tidy(plant.name)\n", ""),
                ("a method", "\n\nclass Plant:\n    def show(self):\n        return label('a')\n\n    def name(self):\n        return 'a'\n",
                 "    def show(self):\n        return label('a')\n\n", ""),
                ("a call of the module", "\n\nPLANTS = {}\nPLANTS.update(fern=1)\n", "PLANTS.update(fern=1)\n", ""),
                ("a block with more in it", "\n\ndef show(text):\n    if text:\n        label(text)\n        text = tidy(text)\n    return text\n",
                 "    if text:\n        label(text)\n        text = tidy(text)\n", "")):
            with self.subTest(name):
                self.again()
                self.commit(SOURCE, BEFORE + extra)
                run = self.unrun(self.send(GONE, dict(path=SOURCE, old=old, new=new), request=REMOVE), "changes other code")
                self.assertEqual(run["blocker"]["code"], "more_than_a_removal")

    def test_a_caller_that_would_be_broken_is_not_only_a_removal(self):
        """No test runs these callers, so nothing else would notice."""
        for name, body, new in (
                ("its result was returned", "    shown = tidy(text)\n    return label(shown)\n", "    shown = tidy(text)\n"),
                ("its result is still read", "    shown = label(text)\n    return shown + '!'\n", "    return shown + '!'\n"),
                ("another call goes too", "    print(label(text) + tidy(text))\n    return text\n", "    return text\n"),
                ("a condition calls other code", "    if tidy(text):\n        label(text)\n    return text\n", "    return text\n"),
                ("its result went to other code", "    tidy(label(text))\n    return text\n", "    return text\n"),
                ("a name of the module", "    global SHOWN\n    SHOWN = label(text)\n    return text\n",
                 "    global SHOWN\n    return text\n")):
            with self.subTest(name):
                self.again()
                self.commit(SOURCE, BEFORE + "\n\ndef show(text):\n" + body)
                run = self.unrun(self.send(GONE, dict(path=SOURCE, old=body, new=new), request=REMOVE), "changes other code")
                self.assertEqual(run["blocker"]["code"], "more_than_a_removal")
                self.assertIn("first", run["blocker"]["action"])

    def test_a_caller_that_does_without_it_is_only_a_removal(self):
        for name, body, new in (
                ("a step of a chain", "    text = label(text)\n    return tidy(text)\n", "    return tidy(text)\n"),
                ("an unread result", "    shown = label(text)\n    return tidy(text)\n", "    return tidy(text)\n"),
                ("one more line of a list", "    lines = [tidy(text)]\n    lines.append(label(text))\n    return lines\n",
                 "    lines = [tidy(text)]\n    return lines\n"),
                ("a loop about nothing else", "    for part in text:\n        print(label(part))\n    return text\n", "    return text\n")):
            with self.subTest(name):
                self.again()
                self.commit(SOURCE, BEFORE + "\n\ndef show(text):\n" + body)
                self.removed(GONE, dict(path=SOURCE, old=body, new=new))

    def test_an_import_only_the_removed_code_needed_goes_with_it(self):
        self.commit(SOURCE, "import string\nfrom os import path, sep\n\n\n" + BEFORE.replace("text.title()", "string.capwords(text) + sep[:0]")
                    + "\n\ndef base(text):\n    return path.basename(text)\n")
        self.removed(dict(path=SOURCE, old="def label(text):\n    return string.capwords(text) + sep[:0]\n\n\n", new=""),
                     dict(path=SOURCE, old="import string\nfrom os import path, sep\n", new="from os import path\n"))

    def test_the_owner_is_told_everything_that_goes_also_what_no_test_describes(self):
        water = "\n\ndef water(text):\n    return text\n"
        self.commit(SOURCE, BEFORE + water)
        run = self.pending(GONE, dict(path=SOURCE, old=water, new=""))
        self.assertIn("removes label, water", run["question"])
        self.assertIn("does not mention water", run["question"])

    def test_a_kept_test_that_fails_still_stops_it(self):
        """Something no comparison of names can see: a kept test that reads the program's own list of functions."""
        self.commit("tests/test_names.py", "import unittest\nimport notes\n\n\nclass Names(unittest.TestCase):\n    def test_all(self):\n"
                    "        self.assertEqual(sorted(n for n in dir(notes) if n[0] != '_'), ['la' + 'bel', 'slug', 'tidy'])\n")
        self.held(self.agree(self.pending()), "test_names.Names.test_all")

    def test_a_blocking_review_blocks(self):
        self.assertNotEqual(self.agree(self.pending(verdict="block"))["status"], "ready")
        self.again()
        self.held(self.agree(self.pending(judge=lambda rows: findings(rows, coverage_retained=False))))

    def test_a_hidden_check_keeps_its_file_closed(self):
        config = load(self.config)
        save(self.config, dict(config, checks=[*config["checks"], dict(
            name="hidden", kind="behavioral", visibility="hidden", argv=[sys.executable, "-c", "pass"], protected_paths=[NOTES])]))
        self.again()
        run = self.send(GONE, request=REMOVE)
        self.assertNotIn("retirement_review", run)


class Binding(Removal):
    def record(self):
        return Path(self.ws.view(self.chat)["turns"][-1]["run_directory"]) / "run.json"

    def test_a_changed_decision_or_record_is_refused(self):
        run = self.pending()
        path = self.record()
        state, intact = load(path), load(path)
        state["retirement_review"]["tests"] = []
        save(path, state)
        with self.assertRaisesRegex(Stop, "no longer matches"):
            self.agree(run)
        for change in (lambda s: s.pop("evolved_tests"), lambda s: s["retirement_review"].pop("run")):
            damaged = json.loads(json.dumps(intact))
            change(damaged)
            save(path, damaged)
            with self.assertRaises(Stop):
                self.agree(run)

    def test_accept_refuses_a_candidate_without_its_yes(self):
        run = self.removed()
        path = self.record()
        original = load(path)
        for change in (lambda s: s.pop("approved_retirement"), lambda s: s["approved_retirement"].update(digest="0" * 64),
                       lambda s: s["proof_of_fix"].pop("test_evolution"), lambda s: s.update(retired_tests=[])):
            state = json.loads(json.dumps(original))
            change(state)
            save(path, state)
            self.assertFalse(self.ws.acceptance("garden", run["id"])["eligible"])
        # Every trace of the decision gone at once: Git still shows that a protected test left.
        state = json.loads(json.dumps(original))
        del state["approved_retirement"], state["retired_tests"], state["proof_of_fix"]["test_evolution"]
        state["evolved_tests"], state["proof_of_fix"]["status"] = [], "not_applicable"
        save(path, state)
        self.assertFalse(self.ws.acceptance("garden", run["id"])["eligible"])
        save(path, original)
        self.assertTrue(self.ws.acceptance("garden", run["id"])["eligible"])

    def test_a_correction_asks_again_for_the_new_candidate(self):
        class BlocksFirst(Model):
            def complete(self, role, system, ctx):
                if role == "review":
                    self.verdict = "pass" if self.reviewed else "block"
                reply = super().complete(role, system, ctx)
                if role == "review" and ctx["blocking_findings"]:
                    reply["assessments"] = [dict(id=row["id"], resolved=True, evidence="The comment is gone.")
                                            for row in ctx["blocking_findings"]]
                return reply

        save(self.config, dict(load(self.config), corrections=2))
        self.again()
        first = dict(GONE, new="# label is gone\n")
        with patch("test_regression_evolution.Model", BlocksFirst):
            run = self.pending(rounds=[[first], [dict(path=SOURCE, old="# label is gone\n", new="")]])
            again = self.agree(run)
        self.assertEqual(again["status"], "needs_input", again.get("error"))
        self.assertNotEqual(again["retirement_review"]["digest"], run["retirement_review"]["digest"])
        done = self.agree(again)
        self.assertEqual(done["status"], "ready", done.get("error"))
        self.assertEqual(self.content(done), TESTS)

    def test_a_test_comes_back_when_the_correction_keeps_its_code(self):
        """The first candidate also removes slug, so its test was offered. The owner declines by saying nothing and the
        implementer's next candidate keeps slug: RockFlow puts that test back by itself."""
        both = dict(path=SOURCE, old=BEFORE[BEFORE.index("def label"):], new="")
        run = self.pending(both)
        self.assertIn("does not mention slug", run["question"])
        self.assertIn(TAGS, run["retired_tests"])
        engine = self.ws.engine("garden")
        repo, record = engine.repository(engine.cfg.repo), Record(engine._run_directory(run["id"]), engine.status(run["id"]))
        engine.retirable = frozenset([NOTES, TAGS])
        checkout = Path(record.state["checkout"])
        (checkout / SOURCE).write_text(BEFORE.replace(GONE["old"], ""))
        repo.git("add", SOURCE, cwd=checkout)
        tree, paths = repo.candidate(checkout, record.state["branch"], self.base, record.state["plan"]["paths"])
        tree, paths, stuck, _ = engine._retire(repo, record, checkout, tree, paths)
        self.assertEqual((paths, stuck, record.state["retired_tests"]), ([SOURCE, NOTES], "", [NOTES]))
        self.assertEqual((checkout / TAGS).read_text(), TAG_TESTS)

    def test_a_moved_target_is_checked_and_asked_again(self):
        run = self.pending()
        self.commit("README.md", "Fictional plant names\n")
        self.assertNotEqual(self.agree(run)["status"], "ready")
        again = self.ws.send(self.chat, "continue")
        self.assertEqual(again["status"], "needs_input", again.get("error"))
        self.assertEqual(again["base"], self.base)
        done = self.agree(again)
        self.assertEqual(done["status"], "ready", done.get("error"))
        self.assertEqual(self.content(done), TESTS)


    def test_a_test_file_the_target_dropped_meanwhile_is_not_brought_back(self):
        self.commit(NOTES, TESTS)
        self.commit("tests/test_labels.py", "import unittest\nfrom notes import label\n\n\nclass L(unittest.TestCase):\n"
                    "    def test_one(self):\n        self.assertEqual(label('a'), 'A')\n")
        run = self.pending()
        self.repo.git("rm", "tests/test_labels.py")
        self.repo.git("commit", "-m", "The fictional author dropped the test")
        self.assertNotEqual(self.agree(run)["status"], "ready")
        again = self.ws.send(self.chat, "continue")
        self.assertEqual(again["rebuild_review"]["files"], ["tests/test_labels.py"])  # Both changed it: asked before it is made again.
        again = self.ws.send(self.chat, "rebuild it")
        self.assertNotIn("Git", again.get("error") or "")
        self.assertNotIn("retirement_review", again)
        self.assertEqual(again.get("retired_tests"), [])


@unittest.skipUnless(HAS_STREAMLIT, "Streamlit is not installed")
class OnThePage(Removal):
    def test_one_button_gives_the_yes(self):
        from streamlit.testing.v1 import AppTest
        self.model = Model([[GONE]])
        with patch("rockflow.conversation.load_model", return_value=self.model), patch.dict(
                os.environ, {"ROCKFLOW_DASHBOARD_HOME": str(self.ws.home)}):
            at = AppTest.from_file(str(ROOT / "rockflow/dashboard/app.py"), default_timeout=60).run()
            at.button(key="all-project-garden").click().run()
            at.chat_input(key="composer").set_value(REMOVE).run()
            self.assertTrue(RUNNER.wait(60))
            at.run()
            self.assertFalse(list(at.exception))
            shown = [m.value.replace(chr(92), "") for m in at.markdown]
            self.assertTrue(any("Notes.test_label" in text and "label" in text for text in shown), shown)
            self.assertTrue(any(c.value.startswith("diff --git") for c in at.code))
            self.assertFalse(any(b.label == "Approve this candidate to run checks" for b in at.button))
            yes, = [b for b in at.button if (b.key or "").startswith("retirement-review-")]
            self.assertEqual(yes.label, "Remove these tests and run checks")
            yes.click().run()
            self.assertTrue(RUNNER.wait(60))
            at.run()
            self.assertFalse(list(at.exception))
            run = self.ws.view(at.session_state["conversation"])["turns"][-1]["run"]
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertEqual(self.content(run), TESTS)
        self.assertEqual(self.repo.head("main"), self.base)


if __name__ == "__main__":
    unittest.main()
