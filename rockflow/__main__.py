"""CLI for running, resuming, and inspecting RockFlow."""
import argparse
from pathlib import Path
import json
import sys
import tempfile

from .candidates import describe as describe_candidate
from .case_data import displayed_proof
from .check_setup import RESULTS, check_time
from .continuity import describe as describe_follow_up
from .memory import notes_path
from .core import Settings, Stop, load
from .conversation import Conversation, options, project, smaller_step
from .demo import REQUEST, create_demo
from .guidance import summary as guidance_summary
from .items import long_note, refreshable


def setup(path, *, require_model=True):
    if path is None:
        raise Stop("Supply --config PATH before the subcommand")
    return project(path.resolve(), model=require_model)


CATEGORIES = {
    "bug_fix": "bug fix: fail-before/pass-after expected",
    "refactor": "behavior-preserving refactor: no fail-before expected",
    "new_feature": "new feature",
    "characterization": "characterization: tests record current behavior, no fix claimed",
}


def show_proof(state):
    proof = displayed_proof(state.get("proof_of_fix"))
    if proof:
        category = CATEGORIES.get(proof.get("category"))
        print("Proof of fix: " + proof["status"] + (f" ({category})" if category else ""))
        failures = {name: case["baseline_failures"] for run in proof.get("runs", [])
                    for name, case in run.get("cases", {}).items() if case.get("baseline_failures")}
        for label, key in (("Failed on baseline, passed on candidate", "fail_to_pass"),
                           ("Passed on both", "pass_on_both")):
            if proof[key]:
                print(f"  {label}: " + ", ".join(
                    name + (f" ({failures[name]} failure{'s' * (failures[name] != 1)})"
                            if key == "fail_to_pass" and name in failures else "") for name in proof[key]))
        for run in proof.get("runs", []):
            print(f"  Paired run {run['check']} on {run['module']}: original source with candidate tests ran "
                  f"{run['baseline']['tests_run']} (exit {run['baseline']['code']}); candidate ran "
                  f"{run['candidate']['tests_run']} (exit {run['candidate']['code']})")
        if proof.get("not_discovered"):
            print("  Not run by a selected unittest discovery: " + ", ".join(proof["not_discovered"]))
        if proof.get("reason"):
            print("  " + proof["reason"])
        for warning in proof.get("warnings", []):
            print("  Warning: " + warning)


def show_long(run):
    note = long_note(run.get("published"), refreshable(run))
    if note:
        print(note)


def show_change(engine, state):
    print(f"{state['id']}  {state['status']}")
    print(f"Record: {engine.status_path(state['id'])}")
    if state["status"] == "ready":
        print(f"Branch: {state['branch']}  Commit: {state['commit']}")
        if state.get("commit_message"):
            print("Commit message: " + state["commit_message"].splitlines()[0])
        print(f"Verification: {state['verification']}")
        if state.get("regression_coverage"):
            print("Regression coverage: " + state["regression_coverage"]["statement"])
        show_proof(state)
    if state["status"] == "analyzed":
        print(json.dumps(state["analysis"], ensure_ascii=True, indent=2))
        print("Evidence is model-generated from source inspection. No behavioral checks were run.")
        show_long(state)
    for check in state.get("selected_checks", []):
        baseline = state.get("baseline_checks", {}).get(check["name"])
        before = ""
        if baseline:
            if baseline.get("tests_run") == 0:
                before = "baseline discovered zero tests"
            elif baseline["error"] or baseline["code"] is None:
                before = "baseline evidence unavailable: " + baseline["error"]
            else:
                before = "baseline passed" if baseline["code"] == 0 else f"baseline failed (exit {baseline['code']})"
        policy = "mandatory" if check["mandatory"] else "selected"
        print(f"  {check['name']} ({policy}): {check['purpose']} {before}".rstrip())
    for row in state.get("confirmed_behaviors") or []:
        print(f"Confirmed: {row['situation']}: {row['expected']}" + (" (confirmed before)" if row.get("earlier") else ""))
    for tree in state.get("consented_trees") or []:
        print(f"Checks ran after that yes on candidate tree {tree}")
    if state.get("plan_additions"):
        print(f"Files the plan or the selected option did not list: {', '.join(state['plan_additions'])}")
    for revision in state.get("plan_history", []):
        added = [path for path in revision["replacement"]["paths"] if path not in revision["previous"]["paths"]]
        if added:
            print(f"Files added to the plan: {', '.join(added)}")
        print(f"Revised checks: {revision['previous']['checks']} -> {revision['replacement']['checks']}")
    for attempt in state.get("attempts", []):
        outcomes = ", ".join(
            f"{result['name']}={result['code'] if not result['error'] else 'error'}"
            for result in attempt.get("checks", [])
        )
        review = attempt.get("review", {}).get("verdict", "")
        print(f"Attempt {attempt['number']}: " + (outcomes or "no check result") + (f"  review={review}" if review else ""))
        for result in attempt.get("checks", []):
            if result.get("tests_run") is not None:
                print(f"  {result['name']} ran {result['tests_run']} tests ({result['tests_skipped']} skipped)")
            if check_time(result):
                print(f"  {result['name']} took {check_time(result)}")
            if result.get("evidence_error"):
                print(f"  {result['name']}: {result['evidence_error']}")
    if state.get("test_review_tree"):
        print(f"Proposed diff: {engine.status_path(state['id']).parent / 'candidate.diff'}")
    if state.get("question"):
        print(f"Product question: {state['question']}")
    if state.get("error"):
        print(state["error"])
        if smaller_step(state):
            print(smaller_step(state).replace("--new", "talk --new"))
    return 0 if state["status"] in ("ready", "no_change", "analyzed") else 2


def candidate_command(engine, args):
    if args.action == "list":
        rows = engine.kept_candidates()
        for row in rows:
            state = "accepted" if row["accepted"] else row["status"].replace("_", " ")
            print(f"{row['run']}  {state}" + ("" if row["recoverable"] else ", cannot be recovered")
                  + (", settings changed since" if row["settings_changed"] else "")
                  + (f"  {row['request'].splitlines()[0][:80]}" if row["request"].strip() else "")
                  + (f"  kept as commit {row['commit'][:12]}" if row.get("commit") else ""))
        print("No candidates are kept." if not rows else "Next: candidate show RUN, candidate export RUN --output FILE")
        return 0
    if not args.run_id:
        raise Stop(f"Name the run: candidate {args.action} RUN. candidate list shows them.")
    if args.action == "show":
        report = engine.candidate_report(args.run_id)
        print(f"Run {report['run']}: {report['status'].replace('_', ' ')}\nBase {report['source']['base'][:12]}, "
              f"candidate {report['source']['tree'][:12]}")
        print("\n".join(describe_candidate(report)))
        print("Files: " + ", ".join(report["source"]["paths"]))
        print("It can be checked again: candidate revalidate " + report["run"] if report["revalidation"]["possible"] else
              "It cannot be checked again: " + report["revalidation"]["reason"])
        return 0
    if args.action == "export":
        content = engine.candidate_patch_bytes(args.run_id)
        if args.output is None:
            sys.stdout.buffer.write(content)
            return 0
        try:
            with args.output.open("xb") as stream:
                stream.write(content)
        except FileExistsError as exc:
            raise Stop(f"{args.output} exists. Nothing was overwritten.") from exc
        print(f"Wrote the complete patch to {args.output}. It carries no approval.")
        return 0
    return show_change(engine, engine.revalidate(args.run_id))


def show_checks(report):
    print(f"Checked the base branch at {report['base'][:12]}. Nothing in the project was changed.")
    for row in report["checks"]:
        count = "" if row["tests_run"] is None else f", {row['tests_run']} tests, {row['tests_skipped']} skipped"
        print(f"{row['name']}: {RESULTS[row['result']]}{count}" + (f" ({check_time(row)})" if check_time(row) else ""))
        if not row["verified"]:
            print((row["error"] + "\n" + row["output"][-1200:]).strip())
    print("Regression coverage: " + report["coverage"]["statement"])
    return 0 if report["checks"] and all(row["verified"] for row in report["checks"]) else 2


def show_collected(report):
    print(f"Listed the tests of the base branch at {report['base'][:12]}. None ran, so this does not show that any passes.")
    for row in report["checks"]:
        if row["collected"] is None:
            print(f"{row['name']}: the tests could not be listed. {row['error']}")
            continue
        print(f"{row['name']}: {row['collected']} tests collected" + (
            f" in {row['modules']} test files" if row["modules"] else "; its test files cannot be run one by one"))
        for name in row["unloaded"][:8]:
            print(f"  Could not be loaded: {name}")
        found = row.get("coverage")
        if found:
            print("  This change runs " + (", ".join(found["modules"]) if found["level"] == "focused" else "the whole suite")
                  + ". " + (found["reason"] or "No areas are configured."))
    return 0 if report["checks"] and all(row["collected"] and not row["unloaded"] for row in report["checks"]) else 2


def show_turn(engine, result):
    print(f"Project: {engine.cfg.repo}")
    if result["status"] == "analyzed":
        report = result["analysis"]
        print(report["summary"])
        show_long(result)
        for number, finding in enumerate(report["findings"], 1):  # Numbered as a follow-up refers to them.
            print(f"Finding {number}: {finding['claim']} [{', '.join(finding['evidence'])}] {finding['qualification']}")
        for index, recommendation in enumerate(options(report), 1):
            print(f"Recommendation {index}: {recommendation}")
        for field, label in (("tradeoffs", "Tradeoff"), ("open_questions", "Open question")):
            for item in report[field]:
                print(f"{label}: {item}")
        print(f"Suggested verification: {report['verification']}")
        if guidance_summary(result):
            print("Guidance: " + guidance_summary(result))
        for line in describe_follow_up(result):
            print(line)
        if result.get("inspected_candidate_patch"):
            prior = result["previous_candidate"]
            print(f"Inspected candidate diff {prior['base'][:12]}..{prior['commit'][:12]}. "
                  f"Check and review results come from run {prior['id']}.")
        else:
            print(f"Source inspection at {result['base']}. No behavioral checks ran.")
        if result.get("local_references"):
            print("Local inputs outside that revision: " + ", ".join(result["local_references"]))
        return 0
    if "message" in result:
        print(result.get("question") or result.get("error") or result["status"])
        return 2
    if result["status"] == "ready":
        print(result["attempts"][-1]["summary"])
        print("Changed: " + ", ".join(result["files_modified"]))
        print(f"Reviewed diff: {engine.status_path(result['id']).parent / 'candidate.diff'}")
        if result["verification"] != "behavioral":
            show_change(engine, result)
            print("Behavior remains unverified. Configure a behavioral check for this objective.")
            return 2
    if result["status"] == "no_change":
        print(result["summary"] + " (behavior unverified)")
        show_change(engine, result)
        return 2
    code = show_change(engine, result)
    if result["status"] == "running":
        print(f"Stage: {result.get('stage', 'starting')}. If the previous process exited, use talk continue.")
    if (result["status"] in ("blocked", "interrupted", "finalizing")
            and (result.get("evidence_blocker") or {}).get("code") != "independent_observation_missing"):
        print("Use talk continue to recover this turn.")
    return code


def inspect_turn(engine, state):
    print(f"Status: {state['status']}  Project: {engine.cfg.repo}")
    print(f"Project notes: {notes_path(engine)}")
    for field in ("question", "error", "failure_category", "retry_at", "verification", "branch", "commit"):
        if state.get(field):
            print(f"{field.capitalize()}: {state[field]}")
    if guidance_summary(state):  # Also for a stopped analysis: a retry keeps the same guidance.
        print("Guidance: " + guidance_summary(state))
    for line in describe_follow_up(state):
        print(line)
    if state.get("model_diagnostic"):
        diagnostic = state["model_diagnostic"]
        print("Last failed model response (" + diagnostic["role"] + ")")
        print("  Category: " + diagnostic["category"])
        print("  Finish reason: " + str(diagnostic.get("finish_reason", "unreported")))
        print("  Output tokens: " + str(diagnostic.get("usage", {}).get("output_tokens", "unreported")))
        if diagnostic.get("finish_reason_unrecognized"):
            print("  Unrecognized finish reason: " + str(diagnostic["finish_reason_unrecognized"]))
        if diagnostic.get("usage_unrecognized"):
            odd = diagnostic["usage_unrecognized"]
            print("  Unrecognized usage shape: " + odd["type"] + (" with keys " + ", ".join(odd["keys"]) if odd.get("keys") else ""))
        if diagnostic.get("unrecognized_fields"):
            print("  Unmapped runner fields: " + ", ".join(diagnostic["unrecognized_fields"]))
        if diagnostic.get("response"):
            shape = diagnostic["response"]
            print(f"  Characters: {shape['characters']}  Redacted start/end: {shape['head_shape']} … {shape['tail_shape']}")
    if state.get("token_usage"):
        print("Reported tokens for run: " + ", ".join(f"{k}={v}" for k, v in state["token_usage"].items()))
    show_proof(state)
    if state.get("kind") == "analysis" and state.get("analysis"):
        print(state["analysis"]["summary"])
        show_long(state)
    directory = engine.status_path(state["id"]).parent
    if (directory / "candidate.diff").is_file():
        print(f"Candidate diff: {directory / 'candidate.diff'}")
    attempts = state.get("attempts", [])
    latest = next((a for a in reversed(attempts) if "checks" in a), {})
    for label, results in (("Baseline", state.get("baseline_checks", {}).values()),
                           ("Candidate", latest.get("checks", []))):
        for row in results:
            if row["code"] is None:
                outcome = "could not execute or complete"
            elif row.get("tests_run") == 0:
                outcome = "no tests discovered"
            elif row["error"] or row["code"] or row.get("failure_marker_present"):
                outcome = "failed"
            else:
                outcome = "passed"
            count = row.get("tests_run")
            print(f"{label} check {row['name']}: {outcome}" + (f" ({count} tests)" if count is not None else ""))
            if outcome != "passed":
                print((row["error"] + "\n" + row["output"][-1200:]).strip())
    reviewed = next((a for a in reversed(attempts) if "review" in a), None)
    if reviewed:
        review = reviewed["review"]
        print(f"Reviewer (attempt {reviewed['number']}): {review['verdict']} — {review['summary']}")
        for finding in review["findings"]:
            print(f"  {finding['path']}: {finding['issue']}")
        for item in review.get("assessments", []):
            disposition = "resolved" if item["resolved"] else "open"
            print(f"  {item['id']} {disposition}: {item['evidence']}")
    if state.get("status") != "ready":
        for finding in state.get("blocking_findings", []):
            print(f"Requires re-review {finding['id']} ({finding['path']}): {finding['issue']}")
    return 0


def show_weekly(engine, state):
    print(f"Weekly {state['status']} at {state['base']}")
    if state.get("summary"):
        print(state["summary"])
    if state.get("error"):
        print(state["error"])
    print(f"Records: {engine.cfg.storage / 'weekly'}")
    for name, evidence in state.get("reproductions", {}).items():
        print(f"{name}: {[run['code'] for run in evidence['runs']]}  confirmed={evidence['confirmed']}")
    for repair in state["repairs"]:
        show_change(engine, engine.status(repair["id"]))
    pending = any(repair["status"] != "ready" for repair in state["repairs"])
    return 0 if state["status"] == "reviewed" and not pending and not state.get("deferred_findings") else 2


def console():
    """Installed `rockflow` command."""
    # `python -m rockflow` run from the RockFlow checkout, as documented, can import private
    # adapters and environment providers placed beside the package. Keep that root importable,
    # but never the caller's directory: the command may run inside an untrusted checkout.
    root = str(Path(__file__).resolve().parents[1])
    if root not in sys.path:
        sys.path.append(root)
    return main()


def main(argv=None):
    prog = "python -m rockflow" if Path(sys.argv[0]).name == "__main__.py" else "rockflow"
    parser = argparse.ArgumentParser(prog=prog, description=__doc__)
    parser.add_argument("--config", type=Path, metavar="PATH",
                        help="Project configuration. Global: put it before the subcommand (register writes it)")
    parser.add_argument("--session", type=Path, default=Path.home() / ".rockflow" / "conversation",
                        help="Trusted conversation directory (talk only)")
    commands = parser.add_subparsers(dest="command", required=True)
    from .onboarding import add_register, register
    add_register(commands, prog)
    talk = commands.add_parser("talk", help="Give an objective, follow up, or show the current result")
    talk.add_argument("message", nargs="?")
    talk.add_argument("--new", action="store_true", help="Start an independent objective")
    talk.add_argument("--confirm-example", action="store_true",
                      help="For a request made only of exact examples: ask for its assertions first, then start the change")
    accept = commands.add_parser("accept", help="Preview the current candidate, or accept its full commit")
    accept.add_argument("--commit", help="Full reviewed commit to fast-forward into the configured checkout")
    demo = commands.add_parser("demo")
    demo.add_argument("--destination", type=Path)
    demo.add_argument("--weekly", action="store_true")
    demo.add_argument("--live-codex", action="store_true")
    demo.add_argument("--model")
    change = commands.add_parser("change")
    change.add_argument("request")
    change.add_argument("--from-analysis", metavar="RUN_ID")
    change.add_argument("--from-config", type=Path, help="Source project config for a cross-project analysis")
    change.add_argument("--reproduce-only", action="store_true",
                        help="Add new failing test modules only, run the checks once, record what they observe and stop")
    analysis = commands.add_parser("analyze")
    analysis.add_argument("request")
    commands.add_parser("weekly")
    checked = commands.add_parser("check", help="Run the configured checks once on the base branch and say what they "
                                                "showed. No model is called")
    checked.add_argument("--collect-only", nargs="*", metavar="FILE", help="List the tests instead of running them. "
                         "With files, also say how much of the suite a change of exactly those files would run")
    kept = commands.add_parser("candidate", help="List, inspect, export or check again the candidates RockFlow kept")
    kept.add_argument("action", choices=("list", "show", "export", "revalidate"))
    kept.add_argument("run_id", nargs="?")
    kept.add_argument("--output", type=Path, metavar="FILE", help="Where export writes the patch. It must not exist yet")
    status = commands.add_parser("status")
    status.add_argument("id")
    resume = commands.add_parser("resume")
    resume.add_argument("id")
    resume.add_argument("--answer")
    retry = commands.add_parser("retry")
    retry.add_argument("id")
    args = parser.parse_args(argv)

    try:
        if args.command == "register":
            return register(args)
        if args.command == "accept":
            engine, result = Conversation(args.session).send(None, args.config)
            key = result["id"] if result["status"] == "ready" else (result.get("previous_candidate") or {}).get("id")
            if not key or result["status"] not in ("ready", "analyzed"):
                raise Stop("The current turn has no ready candidate")
            print(engine.accept(key, args.commit))
            return 0
        if args.command == "talk":
            inspect_only = args.message == "show" and not args.new and not args.confirm_example
            engine, result = Conversation(args.session).send(None if inspect_only else args.message, args.config, fresh=args.new,
                                                              confirm_example=args.confirm_example)
            if inspect_only:
                return inspect_turn(engine, result)
            return show_turn(engine, result)
        if args.command == "demo":
            if args.model and not args.live_codex:
                raise Stop("--model requires --live-codex")
            directory = args.destination or Path(tempfile.mkdtemp(prefix="rockflow-demo-"))
            directory.mkdir(parents=True, exist_ok=True)
            adapter = "rockflow.model:CodexModel" if args.live_codex else "rockflow.demo:DemoModel"
            config = create_demo(directory, adapter, args.model)
            engine = setup(config)
            print(f"Demo adapter: {engine.model.label}")
            return show_weekly(engine, engine.weekly()) if args.weekly else show_change(engine, engine.change(REQUEST))
        engine = setup(args.config, require_model=args.command not in ("status", "check") and (
            args.command != "candidate" or args.action == "revalidate"))
        if args.command == "change":
            if args.from_config and not args.from_analysis:
                raise Stop("--from-config requires --from-analysis")
            source = None
            if args.from_config:
                path = args.from_config.resolve()
                source = Settings.parse(load(path), path.parent)
            return show_change(engine, engine.change(args.request, from_analysis=args.from_analysis, source_settings=source,
                                                     reproduction=args.reproduce_only))
        if args.command == "analyze":
            return show_change(engine, engine.analyze(args.request))
        if args.command == "candidate":
            return candidate_command(engine, args)
        if args.command == "check":
            if args.collect_only is not None:
                return show_collected(engine.list_checks(args.collect_only))
            return show_checks(engine.validate_checks())
        if args.command == "weekly":
            return show_weekly(engine, engine.weekly())
        if args.command == "resume":
            return show_change(engine, engine.resume(args.id, args.answer))
        if args.command == "retry":
            return show_change(engine, engine.retry(args.id))
        print(json.dumps(engine.status(args.id), ensure_ascii=True, indent=2))
        return 0
    except (Stop, OSError, ValueError) as exc:
        print(f"Stopped: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
