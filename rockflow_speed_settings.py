#!/usr/bin/env python3
"""Add the two speed settings to the checks of one project that can have them. Without --write nothing is changed.

  python -B rockflow_speed_settings.py --repo ROCKFLOW_CHECKOUT --config PROJECT_JSON [--uses git ...] [--write]

--repo    The RockFlow checkout whose rules the settings must meet.
--config  The project's settings file.
--uses    The programs besides Python that the project's tests run. The default is git. Name every one of them.
--write   Save. The file as it was is kept beside it first. Do this while no change of the project is in progress: a
          changed setting ends the evidence of a run, which then has to be checked again.

It adds "workers": 1 (each test file by itself, so a suite that runs out of time goes on instead of starting over) and
"reuse_baseline" (an original that passed within 24 hours is not run again while nothing it depends on changed). It never
changes a setting that is there, a time limit, a protected path or any other field, and it adds no focused area. A check
that cannot have them is named and left alone. Exit codes: 0 done or nothing to do, 1 stopped with nothing changed.
"""
import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

ADDED = ("workers", "reuse_baseline")


def without(settings):
    found = asdict(settings)
    for check in found["checks"]:
        for field in ADDED:
            check.pop(field, None)
    return found


def proposal(parse, raw, uses):
    """(the settings with what was added, what to say about each check)."""
    raw, said = json.loads(json.dumps(raw)), []
    for number, check in enumerate(raw["checks"]):
        new = {key: value for key, value in (("workers", 1), ("reuse_baseline", list(uses))) if key not in check}
        if not new:
            said.append("{}: has both already.".format(check["name"]))
            continue
        tried = dict(raw, checks=[dict(row, **new) if at == number else row for at, row in enumerate(raw["checks"])])
        try:
            parse(tried)
        except Exception as exc:
            said.append("{}: left alone. {}".format(check["name"], exc))
            continue
        raw = tried
        said.append("{}: adds {}. Time limit {} s, unchanged.".format(
            check["name"], ", ".join('"{}": {}'.format(key, json.dumps(value)) for key, value in new.items()),
            check.get("timeout", 120)))
    return raw, said


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--uses", nargs="*", default=["git"])
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args(argv)
    sys.path.insert(0, str(args.repo.resolve()))
    from rockflow.core import Settings
    path = args.config.resolve()

    def parse(raw):
        return Settings.parse(raw, path.parent)

    try:
        before = path.read_bytes()
        raw = json.loads(before.decode("utf-8"))
        old = parse(raw)
        new, said = proposal(parse, raw, args.uses)
        if without(parse(new)) != without(old):
            raise ValueError("Another setting would change.")
    except Exception as exc:
        print("Stopped, nothing changed. {}".format(exc))
        return 1
    print("\n".join(said))
    absent = [name for name in args.uses if shutil.which(name) is None]
    if absent:
        print("Not found here: {}. While a named program is missing, no earlier result is used.".format(", ".join(absent)))
    if new == raw:
        print("Nothing to add.")
        return 0
    if not args.write:
        print("Nothing was changed. Run it again with --write to save this.")
        return 0
    backup = path.with_name(path.name + datetime.now(timezone.utc).strftime(".before-speed-%Y%m%dT%H%M%S%fZ"))
    temporary = None
    try:
        with open(str(backup), "xb") as stream:
            os.fchmod(stream.fileno(), path.stat().st_mode & 0o777)
            stream.write(before)
        handle, temporary = tempfile.mkstemp(prefix=path.name + ".", dir=str(path.parent))
        with os.fdopen(handle, "wb") as stream:
            stream.write((json.dumps(new, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(temporary, path.stat().st_mode & 0o777)
        if parse(json.loads(Path(temporary).read_text(encoding="utf-8"))) != parse(new) or path.read_bytes() != before:
            raise ValueError("The settings file changed meanwhile.")
        os.replace(temporary, str(path))
    except Exception as exc:
        if temporary and os.path.exists(temporary):
            os.unlink(temporary)
        print("Stopped, the settings are as they were. {}".format(exc))
        return 1
    print("Saved. The file as it was: {}".format(backup))
    return 0


if __name__ == "__main__":
    sys.exit(main())
