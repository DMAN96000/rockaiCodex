"""Start the RockFlow dashboard locally: python -m rockflow.dashboard [--home DIR | --demo DIR] [--port N]

Streamlit is needed only to serve the dashboard. The engine and the CLI work without it.
`--write-config DIR` only writes DIR/.streamlit/config.toml with the theme, for hosts that start
Streamlit themselves, and needs no Streamlit.
"""
import argparse
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:  # Run as a file rather than with -m: import the theme from this checkout.
    sys.path.insert(1, str(ROOT))
from rockflow.dashboard.notebook import write_notebook  # noqa: E402
from rockflow.dashboard.theme import THEME, write_config  # noqa: E402

# Local only and quiet: no usage statistics, no file watcher, no browser prompt.
SERVER = {"server.headless": "true", "browser.gatherUsageStats": "false", "server.fileWatcherType": "none",
          "client.toolbarMode": "minimal"}


def streamlit_argv(home_app, port, address):
    argv = [sys.executable, "-m", "streamlit", "run", str(home_app), "--server.port", str(port),
            "--server.address", address]
    for key, value in {**SERVER, **{"theme." + k: str(v) for k, v in THEME.items()}}.items():
        argv += ["--" + key, value]
    return argv


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m rockflow.dashboard", description=__doc__.split("\n")[0])
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--home", type=Path, help="Dashboard home with projects.json and models.json "
                                                  "(default: $ROCKFLOW_DASHBOARD_HOME or ~/.rockflow/dashboard)")
    source.add_argument("--demo", type=Path, metavar="DIR", help="Create the fictional demo in a new directory and open it. "
                                                                 "Its model is a scripted test double.")
    source.add_argument("--write-config", type=Path, metavar="DIR",
                        help="Write DIR/.streamlit/config.toml with the dashboard theme and exit. Use the directory "
                             "a host starts Streamlit in, such as a notebook Preview App's working directory.")
    source.add_argument("--write-notebook", type=Path, metavar="DIR",
                        help="Write an untracked working copy of the notebook entry point "
                             "(rockflow_dashboard.local.ipynb) and the theme config to DIR, then exit. Open that copy "
                             "in a notebook platform so saving it never changes the tracked notebook.")
    parser.add_argument("--port", type=int, default=8501)
    parser.add_argument("--address", default="127.0.0.1",
                        help="Bind address (default 127.0.0.1). The dashboard can move branches, so keep it local.")
    args = parser.parse_args(argv)
    if args.write_notebook:
        try:
            notebook, created = write_notebook(args.write_notebook)
            config, changed = write_config(args.write_notebook)
        except (OSError, ValueError) as exc:
            print(exc, file=sys.stderr)
            return 1
        print(f"{'Wrote' if created else 'Kept your existing'} {notebook}")
        print(f"{'Wrote' if changed else 'Already current:'} {config}")
        print("Open the notebook copy in the platform and start its Preview App from that directory.")
        return 0
    if args.write_config:
        try:
            target, changed = write_config(args.write_config)
        except (OSError, ValueError) as exc:
            print(exc, file=sys.stderr)
            return 1
        print(f"{'Wrote' if changed else 'Already current:'} {target}")
        return 0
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
