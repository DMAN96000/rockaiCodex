"""Save an entry to a local Gatekeeper register."""
import argparse
from pathlib import Path

from records import save_entry


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("register", type=Path)
    parser.add_argument("name")
    parser.add_argument("username")
    args = parser.parse_args()
    print(save_entry(args.register, args.name, args.username))


if __name__ == "__main__":
    main()
