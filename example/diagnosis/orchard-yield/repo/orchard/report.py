"""Weekly yield per tree for the orchard ledger."""
import csv
import sys
from pathlib import Path


def rows(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def yield_per_tree(trees, harvest, week):
    counted = [tree for tree in trees if int(tree["planted_week"]) <= week]
    kilograms = sum(float(row["kg"]) for row in harvest if int(row["week"]) == week)
    return round(kilograms / len(counted), 2) if counted else 0.0


def main(argv):
    data, week = Path(argv[0]), int(argv[1])
    print(yield_per_tree(rows(data / "trees.csv"), rows(data / "harvest.csv"), week))


if __name__ == "__main__":
    main(sys.argv[1:])
