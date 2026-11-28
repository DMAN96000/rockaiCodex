"""CLI for running, resuming, and inspecting RockFlow."""
import argparse
from pathlib import Path
import json
import sys
import tempfile

from .core import Settings, Stop, load
from .demo import REQUEST, create_demo
from .engine import Engine
from .model import load_model


def setup(path, *, require_model=True):
    if path is None:
        raise Stop("Supply --config PATH before the subcommand")
    path = path.resolve()
    settings = Settings.parse(load(path), path.parent)
    return Engine(settings, load_model(settings.adapter, settings.model_options) if require_model else None)


def show_change(engine, state):
    print(f"{state['id']}  {state['status']}")
    print(f"Record: {engine.status_path(state['id'])}")
    if state["status"] == "ready":
        print(f"Branch: {state['branch']}  Commit: {state['commit']}")
        print(f"Verification: {state['verification']}")
    if state["status"] == "analyzed":
        print(json.dumps(state["analysis"], ensure_ascii=True, indent=2))
        print("Evidence is model-generated from source inspection. No behavioral checks were run.")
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
    commands = parser.add_subparsers(dest="command", required=True)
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
