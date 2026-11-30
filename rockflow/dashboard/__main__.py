"""Start the RockFlow dashboard locally: python -m rockflow.dashboard [--home DIR | --demo DIR] [--port N]

Streamlit is needed only here. The engine and the CLI work without it.
"""
import argparse
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
SERIF = "Iowan Old Style, Palatino Linotype, Palatino, Book Antiqua, Georgia, serif"
SANS = "system-ui, -apple-system, Segoe UI, Roboto, Helvetica Neue, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, Liberation Mono, monospace"
# The approved Concept A palette and typography, applied through Streamlit's native theme.
THEME = {"base": "light", "primaryColor": "#2b5c58", "backgroundColor": "#f6f3ed",
         "secondaryBackgroundColor": "#efebe3", "textColor": "#23201b", "linkColor": "#2b5c58",
         "borderColor": "#e3ddd2", "font": SANS, "headingFont": SERIF, "codeFont": MONO,
         "baseFontSize": "15", "baseRadius": "6px", "sidebar.backgroundColor": "#efebe3"}
# Local only and quiet: no usage statistics, no file watcher, no browser prompt.
SERVER = {"server.headless": "true", "browser.gatherUsageStats": "false", "server.fileWatcherType": "none",
          "client.toolbarMode": "minimal"}


def streamlit_argv(home_app, port, address):
    argv = [sys.executable, "-m", "streamlit", "run", str(home_app), "--server.port", str(port),
            "--server.address", address]
    for key, value in {**SERVER, **{"theme." + k: v for k, v in THEME.items()}}.items():
        argv += ["--" + key, value]
    return argv


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m rockflow.dashboard", description=__doc__.split("\n")[0])
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--home", type=Path, help="Dashboard home with projects.json and models.json "
                                                  "(default: $ROCKFLOW_DASHBOARD_HOME or ~/.rockflow/dashboard)")
    source.add_argument("--demo", type=Path, metavar="DIR", help="Create the fictional demo in a new directory and open it. "
                                                                 "Its model is a scripted test double.")
    parser.add_argument("--port", type=int, default=8501)
    parser.add_argument("--address", default="127.0.0.1",
                        help="Bind address (default 127.0.0.1). The dashboard can move branches, so keep it local.")
    args = parser.parse_args(argv)
    try:
        import streamlit  # noqa: F401
    except ImportError:
        print("The dashboard needs Streamlit (developed against 1.50.0) in this Python environment. "
              "The engine and the CLI do not.", file=sys.stderr)
        return 1
    env = dict(os.environ)
    # The app imports rockflow, and any demo or private adapter, from this checkout without a manual PYTHONPATH.
    env["PYTHONPATH"] = os.pathsep.join(p for p in (str(ROOT), env.get("PYTHONPATH", "")) if p)
    if args.demo:
        if args.demo.exists():
            print(f"{args.demo} already exists. Choose a new directory for the demo.", file=sys.stderr)
            return 1
        sys.path.insert(0, str(ROOT))
        from example.dashboard.fixture import create
        env["ROCKFLOW_DASHBOARD_HOME"] = str(Path(create(args.demo)).resolve())
        print("Demo created. Its model replies are scripted (a test double); Git, checks and reviews run for real.")
    elif args.home:
        env["ROCKFLOW_DASHBOARD_HOME"] = str(args.home.expanduser().resolve())
    elif env.get("ROCKFLOW_DASHBOARD_HOME"):
        env["ROCKFLOW_DASHBOARD_HOME"] = str(Path(env["ROCKFLOW_DASHBOARD_HOME"]).expanduser().resolve())
    print(f"RockFlow dashboard: http://{args.address}:{args.port}  (home: "
          f"{env.get('ROCKFLOW_DASHBOARD_HOME', '~/.rockflow/dashboard')})", flush=True)
    try:
        # Run from the checkout root, as the CLI imports: `python -m` puts the working directory first on
        # sys.path, and a same-named module where the command was typed must never replace an adapter.
        return subprocess.call(streamlit_argv(Path(__file__).with_name("app.py"), args.port, args.address),
                               env=env, cwd=str(ROOT))
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
