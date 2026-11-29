"""CLI for running, resuming, and inspecting RockFlow."""
import argparse
from pathlib import Path
import json
import sys
import tempfile

from .core import Settings, Stop, load
from .conversation import Conversation, options, project
from .demo import REQUEST, create_demo


def setup(path, *, require_model=True):
    if path is None:
        raise Stop("Supply --config PATH before the subcommand")
    return project(path.resolve(), model=require_model)


def show_change(engine, state):
    print(f"{state['id']}  {state['status']}")
    print(f"Record: {engine.status_path(state['id'])}")
    if state["status"] == "ready":
        print(f"Branch: {state['branch']}  Commit: {state['commit']}")
        print(f"Verification: {state['verification']}")
    if state["status"] == "analyzed":
        print(json.dumps(state["analysis"], ensure_ascii=True, indent=2))
        print("Evidence is model-generated from source inspection. No behavioral checks were run.")
    for check in state.get("selected_checks", []):
        baseline = state.get("baseline_checks", {}).get(check["name"])
        before = ""
        if baseline:
            if baseline["error"] or baseline["code"] is None:
                before = "baseline evidence unavailable: " + baseline["error"]
            else:
                before = "baseline passed" if baseline["code"] == 0 else f"baseline failed (exit {baseline['code']})"
        policy = "mandatory" if check["mandatory"] else "selected"
        print(f"  {check['name']} ({policy}): {check['purpose']} {before}".rstrip())
    for revision in state.get("plan_history", []):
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
            if result.get("evidence_error"):
                print(f"  {result['name']}: {result['evidence_error']}")
    if state.get("question"):
        print(f"Product question: {state['question']}")
    if state.get("error"):
        print(state["error"])
    return 0 if state["status"] in ("ready", "no_change", "analyzed") else 2


def show_turn(engine, result):
    print(f"Project: {engine.cfg.repo}")
    if result["status"] == "analyzed":
        report = result["analysis"]
        print(report["summary"])
        for finding in report["findings"]:
            print(f"- {finding['claim']} [{', '.join(finding['evidence'])}] {finding['qualification']}")
        for index, recommendation in enumerate(options(report), 1):
            print(f"Recommendation {index}: {recommendation}")
        for field, label in (("tradeoffs", "Tradeoff"), ("open_questions", "Open question")):
            for item in report[field]:
                print(f"{label}: {item}")
        print(f"Suggested verification: {report['verification']}")
        print(f"Source inspection at {result['base']}. No behavioral checks ran.")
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
    if result["status"] in ("blocked", "interrupted", "finalizing"):
        print("Use talk continue to recover this turn.")
    return code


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


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path)
    parser.add_argument("--session", type=Path, default=Path.home() / ".rockflow" / "conversation",
                        help="Trusted conversation directory (talk only)")
    commands = parser.add_subparsers(dest="command", required=True)
    from .onboarding import add_register, register
    add_register(commands)
    talk = commands.add_parser("talk", help="Give an objective, follow up, or show the current result")
    talk.add_argument("message", nargs="?")
    talk.add_argument("--new", action="store_true", help="Start an independent objective")
    demo = commands.add_parser("demo")
    demo.add_argument("--destination", type=Path)
    demo.add_argument("--weekly", action="store_true")
    demo.add_argument("--live-codex", action="store_true")
    demo.add_argument("--model")
    change = commands.add_parser("change")
    change.add_argument("request")
    change.add_argument("--from-analysis", metavar="RUN_ID")
    change.add_argument("--from-config", type=Path, help="Source project config for a cross-project analysis")
    analysis = commands.add_parser("analyze")
    analysis.add_argument("request")
    commands.add_parser("weekly")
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
        if args.command == "talk":
            engine, result = Conversation(args.session).send(args.message, args.config, fresh=args.new)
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
        engine = setup(args.config, require_model=args.command != "status")
        if args.command == "change":
            if args.from_config and not args.from_analysis:
                raise Stop("--from-config requires --from-analysis")
            source = None
            if args.from_config:
                path = args.from_config.resolve()
                source = Settings.parse(load(path), path.parent)
            return show_change(engine, engine.change(args.request, from_analysis=args.from_analysis, source_settings=source))
        if args.command == "analyze":
            return show_change(engine, engine.analyze(args.request))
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
