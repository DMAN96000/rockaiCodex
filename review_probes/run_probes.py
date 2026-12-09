"""Rerun the packaged synthetic checks for the review of bf5266e and compare them with the pinned observations.

    python review_probes/run_probes.py                 # every scenario against this checkout
    python review_probes/run_probes.py --only canon    # ids, finding names or substrings, comma separated
    python review_probes/run_probes.py --list
    python review_probes/run_probes.py --show f1-composed-test-docstring-only

Exit status: 0 when every scenario ran and reproduced its pinned observation, 1 otherwise. Against a revision that
fixes a finding, DRIFT on that scenario is the expected signal. Scenarios whose expectation is unmet show ISSUE:
that is the finding, not a harness failure.

Each scenario runs in its own process with a private HOME and TMPDIR. The checkout is never modified, nothing is
pushed, no model is called and Accept is never pressed. Python 3.9 compatible.
"""
import argparse
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import textwrap
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
COMMITS = {"reviewed": "bf5266e0aaa79072246b5eebb5c1bc905d9dcde0", "parent": "f7f7415dae3ee266c5440a3cd0fe2a6595a8544b"}
SCENARIOS, OBSERVED, MARKDOWN = HERE / "scenarios.json", HERE / "observed.json", HERE / "expected_vs_observed.md"


def load_scenarios():
    return json.loads(SCENARIOS.read_text())


def scenarios_digest():
    return hashlib.sha256(SCENARIOS.read_bytes()).hexdigest()


def tool(*argv, cwd=None):
    try:
        done = subprocess.run(list(argv), cwd=cwd, capture_output=True, text=True)
        return done.stdout.strip() if done.returncode == 0 else ""
    except OSError:
        return ""


def environment(python):
    streamlit = importlib.util.find_spec("streamlit") is not None
    version = tool(python, "-c", "import streamlit; print(streamlit.__version__)") if streamlit else ""
    return {"python": ".".join(map(str, sys.version_info[:3])), "git": tool("git", "--version").replace("git version ", ""),
            "streamlit": version or None}


def describe(expect):
    parts = []
    if "status" in expect:
        parts.append(expect["status"])
    if "credit" in expect:
        parts.append("credits " + ", ".join(expect["credit"]) if expect["credit"] else "no credit")
    if expect.get("other_changes"):
        parts.append("flags " + ", ".join(expect["other_changes"]))
    if expect.get("other_changes_present"):
        parts.append("flags the uncovered change")
    if "shows" in expect:
        parts.append("dialog shows " + " + ".join(expect["shows"]))
    if "label" in expect:
        parts.append("label '" + expect["label"] + "'")
    if "label_not" in expect:
        parts.append("never '" + expect["label_not"] + "'")
    if expect.get("no_exception"):
        parts.append("no exception")
    return "; ".join(parts)


def digest(obs):
    """The comparable part of one observation: no ids, hashes or timestamps."""
    dialog = obs.get("dialog")
    return {"status": obs.get("status"), "label": obs.get("label"), "credit_functions": obs.get("credit_functions"),
            "other_changes": obs.get("other_changes"), "raised": (obs.get("raised") or {}).get("type"),
            "error_head": (obs.get("error") or "")[:110], "target_unchanged": obs.get("target_unchanged"),
            "assertion_shown": dialog.get("assertion_shown") if dialog else None}


def evaluate(expect, seen):
    """[(check, verdict, detail)] where verdict is True, False or None (not evaluated)."""
    rows = []
    if "status" in expect:
        rows.append(("status", seen["status"] == expect["status"], "saw " + str(seen["status"])))
    if "credit" in expect:
        rows.append(("credit", sorted(expect["credit"]) == sorted(seen["credit_functions"] or []),
                     "saw " + (", ".join(seen["credit_functions"] or []) or "none")))
    if "other_changes" in expect:
        rows.append(("other changes", sorted(expect["other_changes"]) == sorted(seen["other_changes"] or []),
                     "saw " + (", ".join(seen["other_changes"] or []) or "none")))
    if expect.get("other_changes_present"):
        rows.append(("uncovered change flagged", bool(seen["other_changes"]), "saw " + (", ".join(seen["other_changes"] or []) or "none")))
    if "label" in expect:
        rows.append(("label", seen["label"] == expect["label"], "saw " + str(seen["label"])))
    if "label_not" in expect:
        rows.append(("label", seen["label"] != expect["label_not"], "saw " + str(seen["label"])))
    if expect.get("no_exception"):
        rows.append(("no exception", not seen["raised"], "saw " + str(seen["raised"] or "none")))
    if "shows" in expect:
        shown = seen.get("assertion_shown")
        if shown is None:
            rows.append(("dialog shows", None, "dialog not captured"))
        else:
            missing = [s for s in expect["shows"] if s not in shown]
            rows.append(("dialog shows", not missing, "missing " + ", ".join(missing) if missing else "all present"))
    return rows


def verdict(rows):
    if any(ok is False for _, ok, _ in rows):
        return "ISSUE"
    return "HELD*" if any(ok is None for _, ok, _ in rows) else "HELD"


def summary(seen):
    credit = ",".join(seen["credit_functions"] or []) or "-"
    other = ",".join(seen["other_changes"] or []) or "-"
    raised = (" RAISED " + seen["raised"]) if seen.get("raised") else ""
    return "%s; %s; credit=%s; other=%s%s" % (seen["status"], seen["label"] or "-", credit, other, raised)


def run_one(entry, checkout, python, dialog, timeout):
    home = tempfile.mkdtemp(prefix="rockflow-probe-")
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")}
    env.update(HOME=home, TMPDIR=home, GIT_CONFIG_NOSYSTEM="1", PYTHONDONTWRITEBYTECODE="1", PYTHONHASHSEED="0")
    command = [python, str(HERE / "probe.py"), "--checkout", str(checkout), "--id", entry["id"]] + (["--dialog"] if dialog else [])
    try:
        done = subprocess.run(command, cwd=str(checkout), env=env, capture_output=True, text=True, timeout=timeout)
        lines = [ln for ln in done.stdout.splitlines() if ln.startswith("{")]
        if done.returncode != 0 or not lines:
            return {"id": entry["id"], "harness_error": (done.stderr.strip().splitlines() or ["no output"])[-1][:300]}
        return json.loads(lines[-1])
    except subprocess.TimeoutExpired:
        return {"id": entry["id"], "harness_error": "timed out after %ss" % timeout}
    finally:
        shutil.rmtree(home, ignore_errors=True)


def pick(entries, only):
    if not only:
        return entries
    wanted = [w.strip().lower() for w in only.split(",") if w.strip()]
    return [e for e in entries if any(w == e["finding"].lower() or w in e["id"].lower() for w in wanted)]


def engine_note(checkout, role):
    """Whether rockflow/ in the checkout is byte-identical to the reviewed (or parent) commit."""
    here = tool("git", "rev-parse", "HEAD:rockflow", cwd=str(checkout))
    there = tool("git", "rev-parse", COMMITS[role] + ":rockflow", cwd=str(checkout))
    if not here or not there:
        return "unknown (commit %s not present in this clone)" % COMMITS[role][:7]
    return "identical to %s" % COMMITS[role][:7] if here == there else "DIFFERS from %s: pins may drift" % COMMITS[role][:7]


def render_markdown(entries, pins):
    reviewed, parent = pins.get("reviewed", {}), pins.get("parent", {})
    env = reviewed.get("environment", {})
    lines = [
        "# Expected vs observed",
        "",
        "Generated by `python review_probes/run_probes.py --render-md` from `scenarios.json` and `observed.json`.",
        "Every scenario is synthetic. Observed values were taken on Python %s, Git %s, Streamlit %s with scripted model replies."
        % (env.get("python"), env.get("git"), env.get("streamlit")),
        "",
        "- Reviewed: `%s` (tree `ba2bd18b701377c969b1b1f95cffd2237112b14e`). Parent: `%s`." % (COMMITS["reviewed"], COMMITS["parent"]),
        "- **HELD**: the reviewed commit meets the expectation. **ISSUE**: it does not; that is the finding. "
        "**HELD\\***: met, but a dialog check was not captured.",
        "- `credit` is the project function the Accept dialog names for the credited assertion. The parent has no such block, "
        "so its column shows status and proof label only.",
        "",
        "| Scenario | Finding | Expected | Observed at bf5266e | Observed at f7f7415 | Verdict |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    counts = {}
    for entry in entries:
        seen = reviewed.get("observed", {}).get(entry["id"])
        old = parent.get("observed", {}).get(entry["id"])
        result = verdict(evaluate(entry["expect"], seen)) if seen else "not run"
        counts[result] = counts.get(result, 0) + 1
        now = summary(seen).replace("|", "/") if seen else "-"
        before = ("%s; %s" % (old["status"], old["label"] or "-")) if old else "-"
        lines.append("| `%s` | %s | %s | %s | %s | **%s** |" % (entry["id"], entry["finding"], describe(entry["expect"]), now, before, result))
    lines += ["", "Totals: " + ", ".join("%s %d" % (k, v) for k, v in sorted(counts.items())) + "."]
    return "\n".join(lines) + "\n"


def show(entry):
    scenario = entry["scenario"]
    print("%s  [%s]\n%s\nexpected: %s\nrequest : %s" % (entry["id"], entry["finding"], textwrap.fill(entry["intent"], 100),
                                                         describe(entry["expect"]), scenario["request"]))
    for name, content in scenario.get("base_files", {}).items():
        print("\n--- committed on main first: %s ---\n%s" % (name, content.rstrip("\n")))
    for old, new in scenario.get("base_source_replace", []):
        print("\n--- committed on main first: replace in initiatives/status.py ---\n- %s\n+ %s" % (old, new))
    if scenario.get("base_source_append"):
        print("\n--- committed on main first: appended to initiatives/status.py ---%s" % scenario["base_source_append"].rstrip("\n"))
    if scenario.get("protected"):
        print("\nprotected owner tests: " + ", ".join(scenario["protected"]))
    if scenario.get("registered"):
        print("\nproject first gets the fixture's native regression registration (a registered project)")
    for edit in scenario["edits"]:
        print("\n--- scripted candidate edit: %s ---" % edit["path"])
        print(("replace %r with:\n" % edit["old"] if edit["old"] else "new file:\n") + edit["new"].rstrip("\n"))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--checkout", default=str(HERE.parent), help="checkout to probe (default: the repository holding this file)")
    parser.add_argument("--role", choices=sorted(COMMITS), default="reviewed", help="which pins to compare with or write")
    parser.add_argument("--only", help="comma separated ids, finding names (F1, CANON, REG...) or id substrings")
    parser.add_argument("--jobs", type=int, default=1, help="scenarios to run at once (each is its own process)")
    parser.add_argument("--timeout", type=int, default=600, help="seconds per scenario")
    parser.add_argument("--no-dialog", action="store_true", help="skip the Streamlit AppTest Accept dialog")
    parser.add_argument("--write-observed", action="store_true", help="store this run as the pins for --role")
    parser.add_argument("--render-md", action="store_true", help="rewrite expected_vs_observed.md from the pins; runs nothing")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--show", metavar="ID")
    args = parser.parse_args()
    entries = load_scenarios()

    if args.list:
        for e in entries:
            print("%-38s %-10s %s" % (e["id"], e["finding"], describe(e["expect"])))
        return 0
    if args.show:
        found = [e for e in entries if e["id"] == args.show]
        if not found:
            print("unknown id; use --list")
            return 2
        show(found[0])
        return 0
    pins = json.loads(OBSERVED.read_text()) if OBSERVED.exists() else {}
    if args.render_md:
        MARKDOWN.write_text(render_markdown(entries, pins))
        print("wrote", MARKDOWN.name)
        return 0

    checkout = Path(args.checkout).resolve()
    chosen = pick(entries, args.only)
    if not chosen:
        print("no scenario matches --only")
        return 2
    python = sys.executable
    env = environment(python)
    dialog = not args.no_dialog and env["streamlit"] is not None
    print("checkout   : %s (engine rockflow/ %s)" % (checkout.name, engine_note(checkout, args.role)))
    print("environment: python %(python)s, git %(git)s, streamlit %(streamlit)s" % env)
    if not (env["python"].startswith("3.9.") and env["git"].startswith("2.25")):
        print("note       : the supported stack is Python 3.9 with Git 2.25.1; other versions do not establish compatibility")
    if not dialog:
        print("note       : Accept dialog not captured (%s); 'dialog shows' checks are not evaluated"
              % ("--no-dialog" if args.no_dialog else "Streamlit is not installed"))
    stale = pins.get("scenarios_sha256") not in (None, scenarios_digest())
    if stale:
        print("note       : scenarios.json changed since the pins were written")
    pinned = pins.get(args.role, {}).get("observed", {})
    print("running %d scenario(s) with %d job(s)\n" % (len(chosen), max(1, args.jobs)), flush=True)

    with ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
        results = list(pool.map(lambda e: run_one(e, checkout, python, dialog, args.timeout), chosen))

    width = max(len(e["id"]) for e in chosen)
    failures = drift = issues = 0
    fresh = {}
    for entry, obs in zip(chosen, results):
        if "harness_error" in obs:
            failures += 1
            print("%-*s  HARNESS ERROR  %s" % (width, entry["id"], obs["harness_error"]))
            continue
        seen = digest(obs)
        fresh[entry["id"]] = seen
        # The parent has no credited-assertion block, so the review expectations apply to the reviewed role only.
        rows = evaluate(entry["expect"], seen) if args.role == "reviewed" else []
        result = verdict(rows) if rows else "-"
        issues += result == "ISSUE"
        pin = pinned.get(entry["id"])
        if pin is None:
            same = "no pin"
        else:
            keys = [k for k in seen if k != "assertion_shown" or (seen[k] is not None and pin.get(k) is not None)]
            same = "same" if all(seen[k] == pin.get(k) for k in keys) else "DRIFT"
            drift += same == "DRIFT"
        print("%-*s  %-6s  pin:%-6s  %s" % (width, entry["id"], result, same, summary(seen)))
        for name, ok, detail in rows:
            if ok is not True:
                print("%-*s          %s: %s (%s)" % (width, "", "not evaluated" if ok is None else "unmet", name, detail))
        if same == "DRIFT":
            print("%-*s          pinned: %s" % (width, "", summary(pin)))

    print("\n%d ran, %d harness error(s), %d expectation(s) unmet (ISSUE), %d differ from the pins (DRIFT)"
          % (len(chosen) - failures, failures, issues, drift))
    if args.role != "reviewed":
        print("(expectations are evaluated for --role reviewed only)")
    if args.write_observed:
        if args.only:
            print("refusing to write pins from a partial run (--only)")
            return 2
        if failures:
            print("refusing to write pins: harness errors")
            return 2
        merged = json.loads(OBSERVED.read_text()) if OBSERVED.exists() else {}
        merged["scenarios_sha256"] = scenarios_digest()
        merged[args.role] = {"commit": COMMITS[args.role], "engine": engine_note(checkout, args.role),
                             "environment": dict(env, dialog_captured=dialog), "observed": fresh}
        OBSERVED.write_text(json.dumps(merged, indent=1, sort_keys=True) + "\n")
        print("wrote %s pins to %s" % (args.role, OBSERVED.name))
    return 1 if (failures or drift) else 0


if __name__ == "__main__":
    sys.exit(main())
