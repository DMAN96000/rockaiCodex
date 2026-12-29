"""Development performance of RockFlow, measured the same way on any version. See README.md beside this file.

    python example/performance/benchmark.py --json after.json
    python example/performance/benchmark.py --engine ../earlier-checkout --json before.json
    python example/performance/benchmark.py --compare before.json after.json
"""
import argparse
from datetime import datetime
import importlib.util
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
NAMES = ("B01", "B02", "B03", "B04", "B05", "B06", "B07", "B08", "B09", "B10", "B11", "B12", "B13")
SCRIPTED = ("B05", "B07", "B10", "B13")  # An interruption, a provider's limits and wrong attempts are staged: no real model.
TITLES = {"B01": "Small change in one file", "B02": "Small change in a large repository",
          "B03": "Investigation of several steps, and a follow-up", "B04": "Two projects at the same time",
          "B05": "Candidate kept through an interrupted check", "B06": "Rendered page changed and measured",
          "B07": "Context, output, rate and time limits", "B08": "Small change in a project with a long suite",
          "B09": "A suite longer than its time limit", "B10": "Two wrong attempts before the right one, long suite",
          "B11": "A second change after the first was accepted, long suite",
          "B12": "A chat that comes back to its earlier answers", "B13": "Three corrections of a large new file"}


# ------------------------------------------------------------------ running one scenario (in the engine under test)
def approval(state):
    """The exact reply its question shows: the change, and a command of the plan when one is shown with it."""
    command = (state.get("evidence_plan") or {}).get("command") or {}
    return " ".join(filter(None, ("Run reviewed tests", state.get("id"), state.get("test_review_tree"), command.get("digest"))))


class Bench:
    def __init__(self, root):
        import scenarios
        from rockflow.conversation import Conversation
        self.s, self.root, self.talk = scenarios, root, Conversation
        self.meter, self.configs, self.correct, self.notes = scenarios.Meter(), [], {}, []

    def project(self, name, files, engineer, **settings):
        self.s.ENGINEERS[name] = engineer
        config = self.s.project(self.root, name, files, **settings)
        self.configs.append(config)
        return config

    def send(self, chat, message, config, **options):
        """One message, and the approval of tests it proposes, exactly as the operator would give it. A corrected candidate
        is another one and is approved by itself."""
        _, state = self.talk(self.root / "chats" / chat).send(message, config, **options)
        for _ in range(4):
            if not state.get("test_review_tree") or state["status"] in ("ready", "blocked"):
                break
            _, state = self.talk(self.root / "chats" / chat).send(
                approval(state), config)
        return state

    def judge(self, name, passed, note=""):
        self.correct[name] = bool(passed)
        if not passed and note:
            self.notes.append(f"{name}: {str(note)[:300]}")

    def discount(self, chat, state, config):
        """The candidate itself is evaluated: what RockFlow says about it does not count here."""
        from rockflow.git import GitRepo
        repo = GitRepo(self.root / chat)
        self.judge(chat + " ready", state["status"] == "ready", state.get("error"))
        if state.get("commit"):
            self.judge(chat + " behaves as asked", self.s.discount_works(repo, state["commit"]))
            self.judge(chat + " tests kept", b"test_no_discount_leaves_the_total" in repo.git("show", state["commit"] + ":tests/test_prices.py"))
            self.judge(chat + " target branch untouched", repo.head("main") != state["commit"])

    def events(self):
        for config in self.configs:
            for path in sorted((self.root / (config.stem + ".runs")).glob("runs/*/events.jsonl")):
                yield from map(json.loads, path.read_text(encoding="utf-8").splitlines())

    def report(self, seconds):
        rows, events = self.meter.rows, list(self.events())
        usage = [row["usage"] for row in rows if row["usage"]]
        timed = [e["elapsed_seconds"] for e in events if e["stage"] == "check_result" and "elapsed_seconds" in e]
        checks = sum(timed)
        model = sum(row["seconds"] for row in rows)
        roles = {}
        for row in rows:
            roles[row["role"]] = roles.get(row["role"], 0) + 1
        written = [e["time"] for e in events if e["stage"] == "model_call" and e.get("role") == "implement"]
        waited = (datetime.fromisoformat(written[0]) - datetime.fromisoformat(events[0]["time"])).total_seconds() if written else None
        ran = [e for e in events if e["stage"] == "check_result"]
        # A test counts each time it really ran, also in a check that did not complete. A result kept from before does not.
        tests = sum(len(e.get("unittest_outcomes") or ()) or (e.get("partial_run") or {}).get("completed", 0) for e in ran) - sum(
            (e.get("files_kept") or {}).get("tests", 0) for e in ran)
        corrections = [dict(role=e.get("role"), reason=e.get("category"), scope=e.get("correction_scope", "not recorded"))
                       for e in events if e["stage"] == "invalid_response"]
        return dict(
            seconds=round(seconds, 2), model_seconds=round(model, 2), check_seconds=round(checks, 2) if timed else None,
            other_seconds=round(max(0, seconds - model - checks), 2),  # Git, snapshots, records; less when work overlaps.
            seconds_before_writing=waited, tests_run=tests,
            model_calls=len(rows), calls_by_role=roles, inspection_calls=sum(row["inspection"] for row in rows),
            input_bytes=sum(row["bytes"] for row in rows), peak_request_bytes=max((row["bytes"] for row in rows), default=0),
            new_source_bytes=sum(row["new_source"] for row in rows),
            repeated_source_bytes=sum(row["repeated_source"] for row in rows),
            estimated_input_tokens=sum(row["bytes"] for row in rows) // 4,
            reported_tokens=usage or "not reported",
            git_operations=sum(e["stage"] == "git" for e in events),
            retries=sum(e["stage"] == "temporary_failure" for e in events), corrections=corrections,
            compactions=sum(e["stage"] == "context_compacted" for e in events),
            released=sum(e.get("files", 0) for e in events if e["stage"] == "excerpts_released"),
            omitted_evidence=sorted({str(item) for row in rows for item in row["omitted"]}),
            correct=self.correct, notes=self.notes)


def b01(b):
    config = b.project("small", b.s.DISCOUNT_FILES, b.s.discount_engineer(b.meter))
    b.discount("small", b.send("small", b.s.DISCOUNT_REQUEST, config), config)


def b02(b):
    engineer = b.s.Searcher(b.meter, plan=b.s.plan("Add the member price", "shop/prices.py", b.s.ADDED),
                            edits=b.s.DISCOUNT_EDITS)
    config = b.project("large", b.s.big_shop(), engineer)
    b.discount("large", b.send("large", b.s.DISCOUNT_REQUEST, config), config)


def b03(b):
    files, trail = b.s.ledger()
    config = b.project("ledger", files, b.s.Engineer(b.meter, action="analysis", trail=trail, answer=b.s.ledger_answer("")))
    first = b.send("ledger", b.s.LEDGER_QUESTION, config)
    after = b.send("ledger", b.s.LEDGER_FOLLOW, config)
    for name, state in (("answer", first), ("follow-up", after)):
        found = (state.get("analysis") or {}).get("findings") or []
        if b.s.LIVE in os.environ:  # A real model words and splits its findings as it likes. The sources it needs are fixed.
            cited = {path for finding in found for path in finding["evidence"]}
            b.judge(name + " cites both places the rate is applied", {"ledger/part_0.py", "ledger/part_4.py"} <= cited, state.get("error"))
            continue
        expected = [["ledger/part_0.py", "ledger/part_4.py"], ["ledger/part_7.py"]][:2 if name == "answer" else 1]
        b.judge(name + " complete", len(found) == len(expected), state.get("error"))
        b.judge(name + " keeps its evidence and limits", [f["evidence"] for f in found] == expected and all(f["qualification"] for f in found))


def b04(b):
    from rockflow.core import Stop, save
    from rockflow.workspace import RUNNER, Workspace
    names = ("tea", "coffee")
    for name in names:
        b.project(name, b.s.DISCOUNT_FILES, b.s.discount_engineer(b.meter, latency=1.0))
    home = b.root / "home"
    home.mkdir()
    save(home / "projects.json", {"projects": [{"id": name, "config": str(b.root / f"{name}.json")} for name in names]})
    ws = Workspace(home)
    chats = {name: ws.create_conversation(name)["id"] for name in names}
    waiting = [(name, b.s.DISCOUNT_REQUEST) for name in names]
    asked, overlapped, last = set(), False, {}
    while waiting or RUNNER.active():
        for name, message in list(waiting):
            try:
                RUNNER.start(ws, chats[name], message)
                waiting.remove((name, message))
                asked.add((name, message))
            except Stop:
                pass  # An engine that works on one project at a time: this one is asked again when that ends.
        jobs = getattr(RUNNER, "jobs", lambda: [])()
        overlapped = overlapped or sum(not job["waiting"] for job in jobs) == 2
        time.sleep(0.05)
        for name in names:
            view = ws.view(chats[name])
            state = (view["turns"][-1]["run"] if view["turns"] else None) or {}
            last[name] = state
            review = approval(state)
            if not view["live"] and state.get("test_review_tree") and state["status"] not in ("ready", "blocked", "running") and (
                    name, review) not in asked and (name, review) not in waiting:
                waiting.append((name, review))
    for name in names:
        view = ws.view(chats[name])
        b.discount(name, view["turns"][-1]["run"], None)
    b.notes.append("both projects were worked on at once" if overlapped else "one project was worked on at a time")


def b05(b):
    """RockFlow itself is killed while it checks a candidate. What was written must not have to be written again."""
    slow, started = b.root / "slow", b.root / "started"
    test = b.s.DISCOUNT_TEST.replace("import unittest\n", "import pathlib\nimport time\nimport unittest\n", 1).replace(
        "    def test_no", f"    def test_the_till_answers(self):\n        end = time.monotonic() + 60\n"
        f"        while hasattr(prices, 'member_price') and pathlib.Path({str(slow)!r}).exists() and time.monotonic() < end:\n"
        f"            pathlib.Path({str(started)!r}).touch()\n            time.sleep(0.05)\n\n    def test_no", 1)
    config = b.project("kept", dict(b.s.DISCOUNT_FILES, **{"tests/test_prices.py": test}), b.s.discount_engineer(b.meter))
    slow.touch()
    child = os.fork()
    if not child:
        try:
            b.send("kept", b.s.DISCOUNT_REQUEST, config)
        finally:
            os._exit(0)
    end = time.monotonic() + 60
    while not started.exists() and time.monotonic() < end:
        time.sleep(0.05)
    os.kill(child, signal.SIGKILL)
    os.waitpid(child, 0)
    slow.unlink()
    state = b.send("kept", "continue", config)
    b.discount("kept", state, config)
    again = sum(row["role"] == "implement" and not row["inspection"] for row in b.meter.rows)
    b.judge("the check really was interrupted", started.exists())
    b.notes.append(f"measured from Continue on: the change was written again {again} time(s)")


def b06(b):
    if importlib.util.find_spec("playwright") is None:
        raise Unavailable("Playwright is not installed for this interpreter")
    from rockflow.git import GitRepo
    # A check gets no variables of ours, so the browser is named in the test.
    page_test = b.s.PAGE_TEST.replace("BROWSER", repr(browser_program()))
    added = ('import unittest\n\nfrom test_page import measured\n\n\nclass Compact(unittest.TestCase):\n'
             '    def test_the_banner_is_compact(self):\n        self.assertEqual(measured()[0]["height"], 56)\n')
    edits = [b.s.edit("web/index.html", "height: 96px", "height: 56px"),
             b.s.edit("web/index.html", "font-size: 40px; margin: 0; padding: 24px", "font-size: 24px; margin: 0; padding: 12px"),
             b.s.edit("tests/test_compact.py", "", added)]
    trail = [({"path": "web/index.html"}, "banner", True), ({"path": "tests/test_page.py"}, "class Page", True)]
    config = b.project("page", {"web/index.html": b.s.PAGE, "tests/test_page.py": page_test},
                       b.s.Engineer(b.meter, trail=trail, edits=edits,
                                    plan=b.s.plan("Make the banner compact", "web/index.html", "tests/test_compact.py")),
                       check={"timeout": 120})
    state = b.send("page", "Make the banner of web/index.html 56 pixels high without cutting its title off.", config)
    b.judge("page ready", state["status"] == "ready", state.get("error"))
    if state.get("commit"):
        before, after = (measure(GitRepo(b.root / "page").git("show", f"{commit}:web/index.html").decode())
                         for commit in ("main", state["commit"]))
        b.judge("the banner is laid out 56 pixels high", (before["banner"]["height"], after["banner"]["height"]) == (96, 56), after)
        b.judge("the title is not cut off", after["title"]["height"] <= 56, after)
        b.judge("the list moved up and nothing overlaps", after["first"]["y"] == 56, after)


def browser_program():
    """The Chromium to use: ROCKFLOW_BROWSER, the one Playwright installed, or one on this machine."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as playwright:
        own = playwright.chromium.executable_path
    for path in (os.environ.get("ROCKFLOW_BROWSER"), own, shutil.which("chromium"), "/opt/pw-browsers/chromium"):
        if path and Path(path).exists():
            return path
    raise Unavailable("No Chromium was found. Name one in ROCKFLOW_BROWSER")


def measure(html):
    program = browser_program()
    from playwright.sync_api import sync_playwright
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=program, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 900, "height": 600})
        page.set_content(html)
        found = {name: page.locator(place).bounding_box() for name, place in (
            ("banner", ".banner"), ("title", ".title"), ("first", "#first"))}
        browser.close()
    return found


def b07(b):
    failures = {
        "rate": ("stop", dict(category="rate_limit", status_code=429, text="The provider reported a rate limit")),
        "deadline": ("temporary", dict(category="timeout", deadline_seconds=240, text="The runner stopped at its deadline")),
        "output": ("reply", dict(finish_reason="length", text='{"summary":"Add the member pri')),
    }
    for name, failure in failures.items():
        config = b.project(name, b.s.DISCOUNT_FILES, b.s.discount_engineer(b.meter, script={"implement": [failure]}))
        state = b.send(name, b.s.DISCOUNT_REQUEST, config)
        if name != "output":
            b.judge(name + " stopped the run and was named", state["status"] == "blocked" and state.get("failure_category") == (
                "rate_limit" if name == "rate" else "local_deadline"), (state["status"], state.get("failure_category")))
            state = b.send(name, "continue", config)
        b.discount(name, state, config)
    files, trail = b.s.ledger()
    config = b.project("narrow", files, b.s.Engineer(b.meter, action="analysis", trail=trail, answer=b.s.ledger_answer("")),
                       budgets={"context_bytes": 36000})
    state = b.send("narrow", b.s.LEDGER_QUESTION, config)
    found = (state.get("analysis") or {}).get("findings") or []
    b.judge("an investigation larger than the context is answered", len(found) == 2, state.get("error"))
    b.judge("no request exceeded the context", all(row["bytes"] < 36000 + 40000 for row in b.meter.rows))


# The long suites below sleep. That keeps the machine's speed out of the result; B08 to B11 count what is run and when.
def b08(b):
    """The original's suite takes 40 seconds, the engineer 10 for each reply."""
    config = b.project("long", b.s.long_suite(8, 5), b.s.discount_engineer(b.meter, latency=10.0))
    b.discount("long", b.send("long", b.s.DISCOUNT_REQUEST, config), config)


def b09(b):
    """The suite takes 50 seconds and is given 25. The operator says continue, eight times at most."""
    config = b.project("limited", b.s.long_suite(10, 5), b.s.discount_engineer(b.meter), check={"timeout": 25, "workers": 1})
    state, said = b.send("limited", b.s.DISCOUNT_REQUEST, config), 0
    while state["status"] == "blocked" and said < 8:
        state, said = b.send("limited", "continue", config), said + 1
    b.discount("limited", state, config)
    b.notes.append(f"Continue was needed {said} time(s)" if state["status"] == "ready" else f"still blocked after Continue {said} times")


def b10(b):
    engineer = b.s.discount_engineer(b.meter)
    engineer.__class__ = b.s.Corrector
    config = b.project("wrong", b.s.long_suite(8, 5), engineer, check={"workers": 1}, corrections=3)
    b.discount("wrong", b.send("wrong", b.s.DISCOUNT_REQUEST, config), config)


def b11(b):
    from rockflow.engine import Engine
    from rockflow.core import Settings, load
    from rockflow.git import GitRepo
    engineer = b.s.discount_engineer(b.meter)
    config = b.project("twice", b.s.long_suite(8, 5), engineer, check={"reuse_baseline": []})
    first = b.send("twice", b.s.DISCOUNT_REQUEST, config)
    b.discount("twice", first, config)
    engine = Engine(Settings.parse(load(config), config.parent), None)
    preview = engine.acceptance_status(first["id"], include_diff=True)
    engine.accept(first["id"], commit=first["commit"], preview_id=preview["preview_id"])
    engineer.planned, engineer.edits = b.s.plan("Add the guest price", "shop/prices.py", b.s.SECOND), b.s.SECOND_EDITS
    second = b.send("twice-again", b.s.SECOND_REQUEST, config)
    b.judge("the second change is ready", second["status"] == "ready", second.get("error"))
    if second.get("commit"):
        b.judge("the second change behaves as asked", b.s.evaluates(GitRepo(b.root / "twice"), second["commit"], "shop/prices.py",
                                                                    "guest_price(200), member_price(200)", (190, 180)))
        b.judge("the second change ran the whole suite on its own files",
                len(second["attempts"][-1]["checks"][0]["unittest_outcomes"]) == 11, second["attempts"][-1]["checks"][0])


def b12(b):
    """The question, a follow-up on one finding, then the question again: what was found is not to be searched for anew."""
    files, trail = b.s.ledger()
    config = b.project("again", files, b.s.Engineer(b.meter, action="analysis", trail=trail, answer=b.s.ledger_answer("")))
    for number, message in enumerate((b.s.LEDGER_QUESTION, b.s.LEDGER_FOLLOW, b.s.LEDGER_QUESTION), 1):
        state = b.send("again", message, config)
        found = (state.get("analysis") or {}).get("findings") or []
        cited = {path for finding in found for path in finding["evidence"]}
        b.judge(f"answer {number} cites both places the rate is applied", {"ledger/part_0.py", "ledger/part_4.py"} <= cited, state.get("error"))
        if b.s.LIVE not in os.environ:  # A real model words and splits its findings as it likes.
            b.judge(f"answer {number} complete", len(found) == (1 if number == 2 else 2), state.get("error"))
        b.judge(f"answer {number} keeps its limits", bool(found) and all(finding["qualification"] for finding in found))


def b13(b):
    from rockflow.git import GitRepo
    config = b.project("report", b.s.DISCOUNT_FILES, b.s.Reporter(
        b.meter, trail=[({"path": "shop/prices.py"}, "def discount", True)],
        plan=b.s.plan("Add the member report", "shop/report.py", "tests/test_report.py")), corrections=4)
    state = b.send("report", b.s.REPORT_REQUEST, config)
    b.judge("the report is ready", state["status"] == "ready", state.get("error"))
    if state.get("commit"):
        b.judge("every step adds its number", b.s.evaluates(GitRepo(b.root / "report"), state["commit"], "shop/report.py",
                                                            "[step_0(1), step_7(1), step_77(1), step_147(1)]", [1, 8, 78, 148]))


class Unavailable(Exception):
    pass


def worker(name, destination):
    sys.path.insert(0, str(HERE))
    with tempfile.TemporaryDirectory(prefix="rockflow-benchmark-") as folder:
        bench, began = Bench(Path(folder).resolve()), time.monotonic()
        try:
            globals()[name.lower()](bench)
            found = bench.report(time.monotonic() - began)
        except Unavailable as exc:
            found = dict(unavailable=str(exc))
        except Exception as exc:  # What was measured until then is kept, and the scenario is not correct.
            bench.judge("the scenario finished", False, f"{type(exc).__name__}: {exc}")
            found = bench.report(time.monotonic() - began)
    Path(destination).write_text(json.dumps(found), encoding="utf-8")


# ------------------------------------------------------------------ the command
def environment(engine, live=None):
    paths = [str(engine)] + ([os.environ["PYTHONPATH"]] if live and os.environ.get("PYTHONPATH") else [])
    env = dict(os.environ, PYTHONPATH=os.pathsep.join(paths), PYTHONDONTWRITEBYTECODE="1")
    env.pop("ROCKFLOW_BENCHMARK_LIVE", None)  # Only the option chooses a real model.
    return dict(env, ROCKFLOW_BENCHMARK_LIVE=str(live)) if live else env


def revision(engine):
    def git(*args):
        return subprocess.run(["git", "-C", str(engine), *args], capture_output=True, text=True).stdout.strip()
    return git("rev-parse", "HEAD") + (" with uncommitted changes" if git("status", "--porcelain", "--", "rockflow") else "")


def measure_engine(engine, names, repeat, live=None):
    results = {}
    for name in names:
        runs = []
        for _ in range(repeat):
            with tempfile.TemporaryDirectory(prefix="rockflow-benchmark-") as folder:
                path = Path(folder) / "result.json"
                done = subprocess.run([sys.executable, str(HERE / "benchmark.py"), "--worker", name, str(path)], cwd=folder,
                                      env=environment(engine, live), capture_output=True, text=True)
                runs.append(json.loads(path.read_text(encoding="utf-8")) if path.exists() else dict(
                    failed=(done.stderr or done.stdout)[-1500:]))
        # The middle run by time. Everything but time is the same in each.
        results[name] = sorted(runs, key=lambda run: run.get("seconds", 0))[len(runs) // 2]
        print(f"{name} {TITLES[name]}: {line(results[name])}", flush=True)
    return results


def fixed_tests(engine):
    """The agreed tests, run by name in the engine's own checkout. They show behavior, not performance."""
    groups, results = json.loads((HERE / "fixed_tests.json").read_text(encoding="utf-8")), {}
    for name, tests in groups.items():
        env = dict(environment(engine), PYTHONPATH=os.pathsep.join([str(engine), str(engine / "tests")]))
        began = time.monotonic()
        done = subprocess.run([sys.executable, "-m", "unittest", *tests], cwd=engine, env=env, capture_output=True, text=True)
        tail = done.stderr.strip().splitlines()
        ran = next((row for row in reversed(tail) if row.startswith("Ran ")), "Ran nothing")
        results[name] = dict(tests=len(tests), ran=ran, outcome=tail[-1] if tail else "", seconds=round(time.monotonic() - began, 2),
                             passed=done.returncode == 0)
        print(f"{name} fixed tests: {ran}, {results[name]['outcome']}", flush=True)
    return results


def correct(result):
    return bool(result.get("correct")) and all(result["correct"].values())


def line(result):
    if "correct" not in result:
        return "UNAVAILABLE: " + result["unavailable"] if "unavailable" in result else "FAILED\n" + result.get("failed", "")
    wrong = [name for name, passed in result["correct"].items() if not passed]
    return (f"{'correct' if correct(result) else 'WRONG (' + '; '.join(wrong) + ')'}, {result['seconds']} s, "
            f"{result['model_calls']} model calls, {result['input_bytes']:,} bytes sent, peak {result['peak_request_bytes']:,}")


MEASURES = (("seconds", "Total seconds"), ("seconds_before_writing", "Seconds until the change is being written"),
            ("tests_run", "Tests run, repeats included"), ("check_seconds", "Seconds in checks"), ("model_calls", "Model calls"),
            ("inspection_calls", "Inspection calls"), ("input_bytes", "Bytes sent, all calls"),
            ("peak_request_bytes", "Largest request, bytes"), ("new_source_bytes", "Source sent the first time, bytes"),
            ("repeated_source_bytes", "Source sent again, bytes"))


def compare(before, after):
    lines = [f"Before: {before['engine']}", f"After:  {after['engine']}", ""]
    for name in NAMES:
        one, two = (found["results"].get(name) for found in (before, after))
        if not one or not two:
            continue
        lines += [f"### {name} {TITLES[name]}", ""]
        if "correct" not in one or "correct" not in two:
            lines += [f"Before: {line(one)}", f"After: {line(two)}", ""]
            continue
        lines += ["| Measure | Before | After | Change |", "| --- | ---: | ---: | ---: |"]
        for key, title in MEASURES:
            values = one.get(key), two.get(key)
            change = f"{100 * (values[1] - values[0]) / values[0]:+.0f}%" if values[0] and values[1] is not None else "-"
            shown = ["not recorded" if value is None else f"{value:,}" for value in values]
            lines.append(f"| {title} | {shown[0]} | {shown[1]} | {change} |")
        lines.append(f"| Result correct | {'yes' if correct(one) else 'NO'} | {'yes' if correct(two) else 'NO'} | |")
        for label, found in (("Before", one), ("After", two)):
            wrong = [item for item, passed in found["correct"].items() if not passed]
            lines += [""] * bool(wrong or found["notes"]) + [f"{label}: {text}" for text in [f"not correct: {item}" for item in wrong] + found["notes"]]
        lines.append("")
    lines.append("A smaller number counts as an improvement only in a scenario whose result is correct both times.")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--engine", type=Path, default=HERE.parents[1], help="The RockFlow checkout to measure. Default: this one.")
    parser.add_argument("--only", help="Scenarios, for example B01,B03.")
    parser.add_argument("--repeat", type=int, default=1, help="Runs of each scenario; the middle one by time is reported.")
    parser.add_argument("--json", type=Path, help="Write the measurements here.")
    parser.add_argument("--fixed-tests", action="store_true", help="Also run the agreed tests by name.")
    parser.add_argument("--compare", nargs=2, type=Path, metavar=("BEFORE", "AFTER"))
    parser.add_argument("--live", type=Path, metavar="FILE", help="Use the real model this JSON file names, as {adapter, "
                        "model_options}. It sends the fictional projects to that model and may cost money. Not for B05, B07, B10 and B13.")
    parser.add_argument("--worker", nargs=2, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if args.worker:
        worker(*args.worker)
        return 0
    if args.compare:
        print(compare(*(json.loads(path.read_text(encoding="utf-8")) for path in args.compare)))
        return 0
    offered = [name for name in NAMES if not (args.live and name in SCRIPTED)]
    names, engine = args.only.split(",") if args.only else offered, args.engine.resolve()
    if set(names) - set(offered) or args.repeat < 1:
        parser.error("Choose scenarios from " + ", ".join(offered) + " and at least one run")
    if args.live and not args.live.is_file():
        parser.error(f"There is no file {args.live}")
    if not (engine / "rockflow" / "engine.py").is_file():
        parser.error(f"No RockFlow checkout in {engine}")
    found = dict(engine=revision(engine), python=sys.version.split()[0], model="live" if args.live else "scripted",
                 results=measure_engine(engine, names, args.repeat, args.live and args.live.resolve()))
    if args.fixed_tests:
        found["fixed_tests"] = fixed_tests(engine)
    if args.json:
        args.json.write_text(json.dumps(found, indent=2) + "\n", encoding="utf-8")
    ok = all(correct(result) or "unavailable" in result for result in found["results"].values())
    return 0 if ok and all(row["passed"] for row in found.get("fixed_tests", {}).values()) else 1


if __name__ == "__main__":
    sys.exit(main())
