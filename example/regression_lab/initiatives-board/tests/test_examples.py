"""The owner's harness: every row of examples.json becomes one named test."""
import json
from pathlib import Path
import unittest

from initiatives.board import play


def example(row):
    def check(self):
        self.assertEqual(play(row["input"]), row["expected"])
    return check


class InitiativeExamples(unittest.TestCase):
    pass


for row in json.loads((Path(__file__).resolve().parents[1] / "examples.json").read_text(encoding="utf-8")):
    setattr(InitiativeExamples, "test_" + row["id"], example(row))
