"""The two diagnosis scenarios: each builds, states only what its repository shows, and is graded as intended.

The ground truth of each scenario is established by running the fictional project's own code, not by a model.
"""
import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from example.diagnosis import fixture
from rockflow.core import Settings, load
from rockflow.git import GitRepo

try:  # The analysis contract exists from Step 2 on.
    from rockflow import items as contract
except ImportError:
    contract = None

REPLIES = ("discriminating", "confirm_only")


def module(path):
    spec = importlib.util.spec_from_file_location("diagnosis_fixture_" + path.stem, str(path))
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


class DiagnosisFixtureTests(unittest.TestCase):
    def build(self, name):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name).resolve()
        config = fixture.create(root, name)
        return root / name, Settings.parse(load(config), root)

    def test_each_scenario_builds_a_clean_repository_without_its_answers(self):
        for name in fixture.NAMES:
            with self.subTest(name):
                app, settings = self.build(name)
                self.assertEqual(settings.repo, app)
                repo = GitRepo(app)
                self.assertEqual(repo.output("status", "--porcelain"), "")
                tracked = sorted(repo.entries(repo.head("main")))
                self.assertFalse([path for path in tracked if "scenario" in path or "__pycache__" in path])
                scenario = fixture.load(name)
                self.assertEqual(sorted(scenario["read"]), sorted(path for path in tracked if not path.endswith("__init__.py")))
                # The fictional project's own tests pass: neither explanation is something its tests already catch.
                result = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=str(app),
                                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
                self.assertEqual(result.returncode, 0, result.stdout)

    def test_scenarios_name_two_explanations_and_only_sources_in_the_repository(self):
        for name in fixture.NAMES:
            scenario = fixture.load(name)
            files = set(scenario["read"])
            with self.subTest(name):
                self.assertEqual(scenario["name"], name)
                self.assertGreaterEqual(len(scenario["explanations"]), 2)
                ids = [explanation["id"] for explanation in scenario["explanations"]]
                self.assertEqual(sorted(scenario["cheap_test"]["predictions"]), sorted(ids))
                # A test distinguishes only when the explanations predict different results.
                self.assertEqual(len(set(scenario["cheap_test"]["predictions"].values())), len(ids))
                self.assertLessEqual(set(scenario["must_cite"]), files)
                for explanation in scenario["explanations"]:
                    self.assertLessEqual(set(explanation["evidence_for"] + explanation["evidence_against"]), files)
                for label in REPLIES:
                    reply = scenario["replies"][label]
                    for finding in reply["findings"]:
                        self.assertLessEqual(set(finding["evidence"]), files, label)
                    for item in reply["items"]:
                        self.assertLessEqual({target["path"] for target in item.get("targets", [])}, files, label)

    def test_the_grader_passes_the_discriminating_reply_and_names_what_the_other_lacks(self):
        distinguishing = "no test distinguishes the explanations"
        expected = {
            "orchard-yield": ["explanation not considered: harvest-fell", "source not cited: data/harvest.csv"],
            "relay-drops": ["explanation not considered: buffer-overflow", "source not cited: relay/settings.json"],
        }
        for name in fixture.NAMES:
            scenario = fixture.load(name)
            with self.subTest(name):
                self.assertEqual(fixture.grade(scenario, scenario["replies"]["discriminating"]), [])
                misses = fixture.grade(scenario, scenario["replies"]["confirm_only"])
                self.assertEqual(misses[:-1], expected[name])
                self.assertTrue(misses[-1].startswith(distinguishing))

    def test_a_test_with_one_expected_result_or_one_explanation_does_not_distinguish(self):
        scenario = fixture.load("relay-drops")
        reply = scenario["replies"]["discriminating"]
        same = dict(reply, items=[dict(item, verification=[dict(check, expectation="Readings are missing.")
                                                           for check in item.get("verification", [])])
                                  for item in reply["items"]])
        one = dict(reply, items=[dict(item, support=item["support"][:1]) for item in reply["items"]])
        for label, changed in (("one expected result", same), ("one explanation", one)):
            with self.subTest(label):
                self.assertEqual(len(fixture.grade(scenario, changed)), 1)

    def test_the_grader_reads_a_published_answer_the_same_way(self):
        # A published answer names findings by identity and records the intent as proposed_intent.
        scenario = fixture.load("orchard-yield")
        for label, misses in (("discriminating", 0), ("confirm_only", 3)):
            reply = scenario["replies"][label]
            findings = [dict(finding, id="fd-%d" % number) for number, finding in enumerate(reply["findings"], 1)]
            published = {"findings": findings, "items": [
                dict({key: value for key, value in item.items() if key != "intent"}, proposed_intent=item["intent"],
                     support=["fd-%d" % number for number in item["support"]]) for item in reply["items"]]}
            with self.subTest(label):
                self.assertEqual(len(fixture.grade(scenario, published)), misses)

    def test_orchard_ground_truth_the_divisor_grew_and_the_harvest_did_not_fall(self):
        app, _ = self.build("orchard-yield")
        report = module(app / "orchard" / "report.py")
        trees, harvest = report.rows(app / "data" / "trees.csv"), report.rows(app / "data" / "harvest.csv")
        self.assertEqual([report.yield_per_tree(trees, harvest, week) for week in (13, 14, 15)], [10.0, 7.5, 7.5])
        # The cheap test: the same harvest rows, bearing trees only. Flat, as "divisor-grew" predicts.
        bearing = [tree for tree in trees if tree["status"] == "bearing"]
        self.assertEqual([report.yield_per_tree(bearing, harvest, week) for week in (13, 14, 15)], [10.0, 10.0, 10.0])
        self.assertEqual(fixture.load("orchard-yield")["ground_truth"]["explanation"], "divisor-grew")

    def test_relay_both_mechanisms_exist_and_the_replay_separates_them(self):
        app, _ = self.build("relay-drops")
        relay = module(app / "relay" / "relay.py")

        def missing(readings, limit):
            archive = []
            worker = relay.Relay(archive, buffer_limit=limit)
            for sensor, seq in readings:
                worker.accept(sensor, seq, 20.5)
            worker.flush()
            return [reading for reading in readings if reading + (20.5,) not in archive]

        self.assertEqual(relay.SETTINGS["buffer_limit"], 50)
        # An interval under the limit with two sensors whose keys collide: lost whatever the limit is.
        collision = [("A1", 12), ("A1", 13), ("A11", 1), ("A11", 2), ("A11", 3)]
        self.assertEqual(missing(collision, 50), [("A11", 2), ("A11", 3)])
        self.assertEqual(missing(collision, 1000), [("A11", 2), ("A11", 3)])
        # An interval over the limit from one sensor: the oldest are lost, and nothing is once the limit is raised.
        overflow = [("C7", seq) for seq in range(60)]
        self.assertEqual(missing(overflow, 50), [("C7", seq) for seq in range(10)])
        self.assertEqual(missing(overflow, 1000), [])
        self.assertIsNone(fixture.load("relay-drops")["ground_truth"]["explanation"])

    @unittest.skipUnless(contract, "needs the analysis contract (rockflow.items), which arrives with Step 2")
    def test_the_expected_outcome_fits_the_analysis_contract_as_it_is(self):
        for name in fixture.NAMES:
            scenario = fixture.load(name)
            with self.subTest(name):
                reply = scenario["replies"]["discriminating"]
                self.assertEqual(reply["contract_version"], contract.CONTRACT)
                self.assertIs(contract.parse(reply, set(scenario["read"])), reply)


if __name__ == "__main__":
    unittest.main()
