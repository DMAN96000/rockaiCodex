"""The eleven development scenarios, their fictional projects, and the scripted engineer that works on them.

The engineer stands in for a model, and like one it remembers nothing between calls: each reply follows only from what
the request in front of it holds. It asks for the next thing it lacks, does not ask for what it was given, gives up files
it no longer needs only when RockFlow's instructions offer that, and answers once everything the answer rests on is in
front of it. It is the same for every engine, so two engines differ only in what they send and ask.
"""
from hashlib import sha256
import json
import re
import os
from pathlib import Path
import sys
import threading
import time

from rockflow.core import Stop, TemporaryFailure, load, save
from rockflow.git import GitRepo
from rockflow.model import load_model

CHECK = {"name": "regression", "kind": "behavioral", "argv": ["{python}", "-m", "unittest", "discover", "-s", "tests"],
         "baseline": True, "visibility": "visible", "purpose": "Run the project's tests.",
         "applies_when": "Every implementation change.", "failure_report": "Report the failing tests."}
LIVE = "ROCKFLOW_BENCHMARK_LIVE"  # Set by benchmark.py --live: the file that names a real adapter.
ENGINEERS = {}  # A project's name to the engineer that works on it. The adapter below looks itself up here.


class Meter:
    """What each call carried, measured from outside the engine so every version is measured alike."""

    def __init__(self):
        self.rows, self.lines, self.guard = [], set(), threading.Lock()

    def call(self, role, system, context, seconds, last):
        fresh = repeated = 0
        inspecting = 0
        with self.guard:
            for page in context.get("observations") or ():
                for read in page.get("reads", ()):
                    for offset, line in enumerate((read.get("text") or "").splitlines()):
                        key = (context.get("request"), read["path"], read["start"] + offset, line)
                        size = len(line.encode()) + 1
                        if key in self.lines:
                            repeated += size
                        else:
                            self.lines.add(key)
                            fresh += size
            inspecting = (context.get("inspection_progress") or {}).get("omitted_reads") or []
            self.rows.append(dict(role=role, bytes=len(system.encode()) + len(json.dumps(context)), new_source=fresh,
                                  repeated_source=repeated, seconds=seconds, omitted=list(inspecting),
                                  usage=(last or {}).get("usage"), inspection=False))
            return self.rows[-1]


class Engineer:
    """trail: what must be seen, in order, as (read, a text that shows it was seen, whether the answer rests on it)."""

    label = "scripted engineer"

    def __init__(self, meter, *, action="change", trail=(), plan=None, edits=(), answer=None, latency=0.0, script=None):
        self.meter, self.action, self.trail, self.latency = meter, action, list(trail), latency
        self.planned, self.edits, self.answer = plan, list(edits), answer
        self.script = script or {}  # Role to a list of failures met by its first calls.
        self.last_call = None

    def complete(self, role, system, context):
        began = time.monotonic()
        self.last_call = {"role": role, "category": "ok"}
        time.sleep(self.latency)
        reply = failure = None
        waiting = self.script.get(role) or []
        if waiting and (role != "implement" or self.missing(context, system) is None):
            failure = waiting.pop(0)
        else:
            reply = self.reply(role, system, context)
        row = self.meter.call(role, system, context, time.monotonic() - began, self.last_call)
        row["inspection"] = isinstance(reply, dict) and "inspect" in reply
        if failure is None:
            return reply
        kind, details = failure
        self.last_call.update(details)
        if kind == "reply":
            return details["text"]
        raise (TemporaryFailure if kind == "temporary" else Stop)(*([details["text"]]), **(
            {} if kind == "temporary" else {"category": details["category"]}))

    @staticmethod
    def seen(context, read, mark):
        return any(mark in (item.get("text") or "") for page in context.get("observations") or ()
                   for item in page.get("reads", ()) if item["path"] == read["path"])

    def follow_up(self, context):
        """A question about finding 1 needs what that finding rests on, and is answered with that finding alone."""
        cited = self.answer["findings"][0]["evidence"]
        inner = Engineer(self.meter, trail=[step for step in self.trail if step[0]["path"] in cited])
        return inner.missing(context, "", keep_only=True) or dict(self.answer, findings=self.answer["findings"][:1])

    def missing(self, context, system, *, keep_only=False):
        """The next inspection, or None when everything the answer rests on is here."""
        found = [self.seen(context, read, mark) for read, mark, _ in self.trail]
        reached = max((place for place, here in enumerate(found) if here), default=-1)
        if keep_only:
            reached = len(self.trail) - 1  # An answer or plan at hand names the files: nothing is left to discover.
        lacking = [read for place, (read, _, keep) in enumerate(self.trail) if not found[place] and
                   ((keep and place <= reached) or (not keep_only and place == reached + 1))]
        if not lacking:
            return None
        inspect = {"reads": lacking[:8]}
        done = [read["path"] for place, (read, _, keep) in enumerate(self.trail) if found[place] and not keep]
        if done and '"release"' in system:
            inspect["release"] = done
        return {"inspect": inspect}

    def reply(self, role, system, context):
        if role == "intake":
            return {"action": "analysis"} if self.action == "analysis" else {
                "action": "change", "target": context["selected_name"]}
        if role == "analysis":
            follows = context.get("request") == LEDGER_FOLLOW
            return self.follow_up(context) if follows else self.missing(context, system) or self.answer
        if role == "plan":
            return self.missing(context, system) or self.planned
        if role == "implement":
            return self.missing(context, system, keep_only=True) or {"summary": self.planned["summary"], "edits": self.edits}
        changed = [path for path in self.planned["paths"] if path in context.get("diff", "")]
        passed = len(changed) == len(self.planned["paths"]) and all(
            row.get("code") == 0 for row in context.get("checks", ()) if row.get("name") == "regression")
        return {"verdict": "pass" if passed else "block", "summary": "Compared the diff with the request.",
                "findings": [] if passed else ["The diff or its checks do not match the request."]}


class Live:
    """A real model in the engineer's place, through the adapter someone named for it. Measured in the same way."""

    def __init__(self, meter, named):
        self.meter, self.model = meter, load_model(named["adapter"], named.get("model_options", {}))
        self.label, self.last_call = self.model.label, None

    def complete(self, role, system, context):
        began, reply = time.monotonic(), None
        try:
            reply = self.model.complete(role, system, context)
            return reply
        finally:
            self.last_call = getattr(self.model, "last_call", None)
            row = self.meter.call(role, system, context, time.monotonic() - began, self.last_call)
            row["inspection"] = isinstance(reply, dict) and "inspect" in reply


class Adapter:
    """Loaded by name from a project's settings, as any adapter is. Each task gets an instance of its own."""

    def __init__(self, options):
        self.engineer, self.label, self.last_call = ENGINEERS[options["project"]], "scripted engineer", None
        if LIVE in os.environ:
            self.engineer = Live(self.engineer.meter, load(Path(os.environ[LIVE])))
            self.label = self.engineer.label

    def complete(self, role, system, context):
        try:
            return self.engineer.complete(role, system, context)
        finally:
            self.last_call = self.engineer.last_call


def project(root, name, files, *, check=None, **settings):
    """A committed fictional repository and its settings. Returns the settings file."""
    app = root / name
    for path, text in files.items():
        (app / path).parent.mkdir(parents=True, exist_ok=True)
        (app / path).write_text(text)
    repo = GitRepo(app)
    repo.init("main")
    repo.git("config", "user.name", "Fictional author")
    repo.git("config", "user.email", "author@example.invalid")
    repo.git("add", ".")
    repo.git("commit", "-qm", "Start the fictional project")
    config = root / f"{name}.json"
    save(config, dict({"repo": name, "storage": name + ".runs", "base": "main", "ask_about_tests": False, "read": ["*"], "write": ["*"], "corrections": 1,
                       "adapter": "scenarios:Adapter", "model_options": {"project": name},
                       "checks": [dict(CHECK, **(check or {}))]}, **settings))
    return config


def edit(path, old, new):
    return {"path": path, "old": old, "new": new}


def plan(summary, *paths):
    return {"summary": summary, "steps": ["Make the change and extend its test."], "paths": list(paths), "checks": ["regression"]}


# ------------------------------------------------------------------ fictional sources
DISCOUNT = '''"""Prices of a fictional tea shop."""


def discount(total, percent):
    """The total less this many percent, in whole cents."""
    return total - total * percent // 100
'''
DISCOUNT_TEST = '''import unittest

from shop import prices


class Prices(unittest.TestCase):
    def test_no_discount_leaves_the_total(self):
        self.assertEqual(prices.discount(200, 0), 200)
'''
ADDED = "tests/test_member_prices.py"  # A new module: the tests that exist stay as they are.
ADDED_TEST = '''import unittest

from shop import prices


class MemberPrices(unittest.TestCase):
    def test_a_member_pays_ten_percent_less(self):
        self.assertEqual(prices.member_price(200), 180)
'''
DISCOUNT_EDITS = [edit("shop/prices.py", "    return total - total * percent // 100\n",
                       "    return total - total * percent // 100\n\n\ndef member_price(total):\n"
                       '    """Members pay ten percent less."""\n    return discount(total, 10)\n'),
                  edit(ADDED, "", ADDED_TEST)]
DISCOUNT_FILES = {"shop/__init__.py": "", "shop/prices.py": DISCOUNT, "tests/__init__.py": "", "tests/test_prices.py": DISCOUNT_TEST}
DISCOUNT_REQUEST = "Add member_price(total) to shop/prices.py. It returns the total less ten percent, using discount()."


def discount_engineer(meter, **options):
    return Engineer(meter, trail=[({"path": "shop/prices.py"}, "def discount", True),
                                  ({"path": "tests/test_prices.py"}, "class Prices", True)],
                    plan=plan("Add the member price", "shop/prices.py", ADDED),
                    edits=DISCOUNT_EDITS, **options)


class Corrector(Engineer):
    """Gets it wrong twice in different ways, then right: each reply builds on what the one before it staged."""
    ROUNDS = ((edit("shop/prices.py", *([DISCOUNT_EDITS[0]["old"], DISCOUNT_EDITS[0]["new"].replace("10)", "1)")])), DISCOUNT_EDITS[1]),
              (edit("shop/prices.py", "discount(total, 1)", "discount(total, 5)"),),
              (edit("shop/prices.py", "discount(total, 5)", "discount(total, 10)"),))

    def reply(self, role, system, context):
        reply = super().reply(role, system, context)
        if role == "implement" and "edits" in reply:
            self.done = getattr(self, "done", 0) + 1
            reply["edits"] = [dict(row) for row in self.ROUNDS[min(self.done, 3) - 1]]
        return reply


REPORT_STEPS = 150
REPORT_REQUEST = f"Add shop/report.py with step_0 to step_{REPORT_STEPS - 1}. Each returns its argument plus its own number."


def report_module(wrong=()):
    return '"""Steps of a fictional member report."""\n' + "".join(
        f'\n\ndef step_{n}(value):\n    """Step {n} of the member report."""\n    return value + {n + (n in wrong)}\n' for n in range(REPORT_STEPS))


REPORT_TEST = ("import unittest\n\nfrom shop import report\n\n\nclass Report(unittest.TestCase):\n" + "\n".join(
    f"    def test_step_{n}(self):\n        self.assertEqual(report.step_{n}(1), {n + 1})\n" for n in range(REPORT_STEPS)))


class Reporter(Engineer):
    """Writes two long new files with three wrong steps, then corrects one step for each failed run. It goes only by what the request
    shows: the failure names the step, and the file's own text the line. Without either it has nothing to correct."""

    def reply(self, role, system, context):
        reply = super().reply(role, system, context)
        if role == "implement" and "edits" in reply:
            self.done = getattr(self, "done", 0) + 1
            if self.done == 1:
                reply["edits"] = [edit("shop/report.py", "", report_module((7, 77, 147))), edit("tests/test_report.py", "", REPORT_TEST)]
                return reply
            failed = re.findall(r"FAIL: test_step_(\d+)", json.dumps(context.get("feedback")))
            shown = "\n".join([re.sub(r"(?m)^\+", "", context.get("candidate_diff") or ""), *(
                read.get("text", "") for page in context["observations"] for read in page["reads"] if read["path"] == "shop/report.py")])
            line = failed and re.search(rf'"""Step {failed[0]} of the member report\."""\n    return value \+ (\d+)', shown)
            if not line:
                return {"question": "Which step is wrong? Neither the failure nor its line was shown."}
            reply["edits"] = [edit("shop/report.py", line[0], line[0][:-len(line[1])] + failed[0])]
        return reply


def long_suite(files, seconds):
    """The small project with this many more test files, each taking so long, as an integration test does."""
    slow = ("import time\nimport unittest\n\n\nclass Slow{0}(unittest.TestCase):\n    def test_slow_{0}(self):\n"
            "        time.sleep({1})\n")
    return dict(DISCOUNT_FILES, **{f"tests/test_slow_{n}.py": slow.format(n, seconds) for n in range(files)})


SECOND = "tests/test_guest_prices.py"
SECOND_EDITS = [edit("shop/prices.py", "    return discount(total, 10)\n", "    return discount(total, 10)\n\n\ndef guest_price(total):\n"
                     '    """Guests pay five percent less."""\n    return discount(total, 5)\n'),
                edit(SECOND, "", ADDED_TEST.replace("MemberPrices", "GuestPrices").replace("a_member_pays_ten", "a_guest_pays_five")
                     .replace("member_price(200), 180", "guest_price(200), 190"))]
SECOND_REQUEST = "Add guest_price(total) to shop/prices.py. It returns the total less five percent, using discount()."


def discount_works(repo, commit):
    return evaluates(repo, commit, "shop/prices.py", "member_price(200), discount(200, 0)", (180, 200))


def evaluates(repo, commit, path, expression, expected):
    """Whether the module committed there computes this. Read from the commit, not from any report of it."""
    space = {}
    exec(compile(repo.git("show", f"{commit}:{path}").decode(), path, "exec"), space)  # Our own fictional source.
    return eval(expression, space) == expected


def filler(name, count, note="A step of the fictional ledger."):
    return "".join(f'def {name}_{n}(entry):\n    """{note} Part {n}."""\n    return entry + {n}\n\n\n' for n in range(count))


def ledger():
    """Eight modules that lead from one to the next. Three decide the answer; the rest are read on the way."""
    files, trail = {"ledger/__init__.py": "", "tests/__init__.py": "", "tests/test_ledger.py": (
        "import unittest\nfrom ledger import part_0\n\n\nclass Ledger(unittest.TestCase):\n    def test_entry(self):\n"
        "        self.assertEqual(part_0.enter(1), 1)\n")}, []
    decisive = {0: "RATE = 3  # Applied once here.", 4: "RATE = 3  # Applied a second time here.",
                7: "ROUND = 'down'  # Cents are dropped."}
    for n in range(8):
        path, following = f"ledger/part_{n}.py", f"ledger/part_{n + 1}.py" if n < 7 else "nothing further"
        mark = f"The entry continues in {following}."
        # Imported nowhere: the name in the text is what leads on.
        files[path] = (f'"""Part {n}. {mark}"""\n' + decisive.get(n, f"STEP = {n}") + "\n\n\ndef enter(entry):\n    return entry\n\n\n"
                       + filler(f"part_{n}", 42))
        trail.append(({"path": path, "lines": 240}, mark, n in decisive))
    return files, trail


LEDGER_QUESTION = "Why is the rate applied twice between the first and the last part of the ledger? Do not change anything."
LEDGER_FOLLOW = "Explain finding 1 again with the lines it rests on. Do not change anything."


def ledger_answer(system):
    from rockflow.items import CONTRACT
    cited = ["ledger/part_0.py", "ledger/part_4.py", "ledger/part_7.py"]
    return {"contract_version": CONTRACT, "summary": "The rate is applied in part 0 and again in part 4.",
            "findings": [{"claim": "Both part 0 and part 4 apply RATE.", "basis": "observed", "evidence": cited[:2],
                          "qualification": "Read from the source; no entry was traced at run time."},
                         {"claim": "Part 7 drops the cents.", "basis": "observed", "evidence": cited[2:],
                          "qualification": "Whether that is intended is not stated."}],
            "items": [{"title": "Apply the rate once", "description": "Remove the second application in part 4.",
                       "intent": "discuss_or_clarify", "support": [1], "tradeoffs": [], "blockers": []}],
            "open_questions": [], "verification": "Trace one entry through all parts."}


def big_shop():
    """Six hundred files. The change concerns one long module, one module that uses it and one test."""
    files = {f"areas/area_{n // 20:02d}/part_{n % 20:02d}.py": filler(f"area_{n}", 6) for n in range(596)}
    files.update({"shop/__init__.py": "", "tests/__init__.py": "",
                  "shop/prices.py": filler("early", 120) + DISCOUNT.split('"""\n', 1)[1].lstrip() + "\n\n" + filler("late", 60),
                  "shop/till.py": "from shop.prices import discount\n\n\ndef pay(total, percent):\n    return discount(total, percent)\n",
                  "tests/test_prices.py": DISCOUNT_TEST})
    return files


class Searcher(Engineer):
    """Finds the definition by searching, reads around it, then looks for its users unless it was told them."""

    def missing(self, context, system, *, keep_only=False):
        pages = context.get("observations") or ()
        reads, release = [], []
        if not self.seen(context, {"path": "shop/prices.py"}, "def discount"):
            line = next((row["line"] for page in pages for rows in page.get("matches", {}).values() for row in rows
                         if row.get("path") == "shop/prices.py"), 601 if keep_only else None)
            if line is None:
                return {"inspect": {"queries": ["def discount"]}}
            reads.append({"path": "shop/prices.py", "start": max(1, line - 20), "lines": 60})
        if not self.seen(context, {"path": "tests/test_prices.py"}, "class Prices"):
            known = keep_only or any("tests/test_prices.py" in json.dumps(page.get(field) or "") for page in pages
                                     for field in ("source_map", "matches"))
            if known:
                reads.append({"path": "tests/test_prices.py"})
            elif not reads:
                return {"inspect": {"queries": ["prices"], "search_paths": ["shop", "tests"]}}
        return {"inspect": {"reads": reads}} if reads else None


PAGE = '''<!doctype html>
<html><head><meta charset="utf-8"><style>
body { margin: 0; font: 16px sans-serif; }
.banner { height: 96px; background: #dde; }
.title { font-size: 40px; margin: 0; padding: 24px; }
</style></head><body><header class="banner"><h1 class="title">Fictional reading list</h1></header>
<main id="first">The list starts here.</main></body></html>
'''
PAGE_TEST = '''import os
import pathlib
import unittest

from playwright.sync_api import sync_playwright


def measured():
    """The banner and the list as a browser lays them out."""
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=BROWSER, args=["--no-sandbox"],
                                              env=dict(os.environ, TMPDIR="/tmp"))  # Its sockets need a short path.
        page = browser.new_page(viewport={"width": 900, "height": 600})
        page.goto((pathlib.Path(__file__).parents[1] / "web/index.html").as_uri())
        found = [page.locator(name).bounding_box() for name in (".banner", ".title", "#first")]
        browser.close()
    return found


class Page(unittest.TestCase):
    def test_the_list_starts_below_the_banner(self):
        banner, title, first = measured()
        self.assertGreaterEqual(first["y"], banner["y"] + banner["height"])
        self.assertLessEqual(title["y"] + title["height"], banner["y"] + banner["height"] + 1)
'''
