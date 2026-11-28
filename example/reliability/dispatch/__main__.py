"""Command-line entry point for a fictional dispatch desk."""
import argparse
import json
import sqlite3
import sys

from .policy import WorkflowError
from .service import Dispatch


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", required=True)
    parser.add_argument("--actor", required=True)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("init")
    commands.add_parser("create").add_argument("label")
    assign = commands.add_parser("assign")
    assign.add_argument("shipment", type=int)
    assign.add_argument("courier")
    for name in ("dispatch", "deliver", "show"):
        commands.add_parser(name).add_argument("shipment", type=int)
    commands.add_parser("manifest")
    args = parser.parse_args(argv)
    desk = Dispatch(args.database)
    try:
        if args.command == "init":
            value = desk.initialize(args.actor)
        elif args.command == "create":
            value = desk.create(args.actor, args.label)
        elif args.command == "show":
            value = desk.show(args.actor, args.shipment)
        elif args.command == "manifest":
            value = desk.manifest(args.actor)
        else:
            state = {"assign": "assigned", "dispatch": "dispatched", "deliver": "delivered"}[args.command]
            value = desk.move(args.actor, args.shipment, state, getattr(args, "courier", None))
    except (WorkflowError, sqlite3.Error) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(json.dumps(value, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
