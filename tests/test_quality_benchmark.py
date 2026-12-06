"""Offline benchmark controls, blinded comparisons and manual import. No endpoint is involved."""
from copy import deepcopy
from html import escape
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from example.quality import benchmark as b
from example.quality.fixtures import OFF, PROMPTS, SKILL, fixture_digest, simulate


class QualityBenchmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.study = simulate(b.template(simulated=True))

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name)
        self.data = deepcopy(self.study)

    def render(self, **kw):
        packet = b.render(self.data, self.out, **kw)
        return packet["pairs"], (self.out / "report.html").read_text(encoding="utf-8")

    def test_simulation_exercises_all_pairs_and_observable_signals(self):
        rows = self.data["runs"]
        self.assertEqual(len(rows), 12)
        for r in rows:
            case = r["case"]
            with self.subTest(case=case, model=r["model"], skill=r["skill"]):
                self.assertEqual((r["status"], r["prompt"], r["fixture_sha256"]),
                                 ("answered", PROMPTS[case], fixture_digest(case)))
                self.assertEqual(r["skill_version"], None if r["skill"] == OFF else "3")
                self.assertIsNone(r["tokens"])
                signals = b.checks(case, r)
                self.assertTrue(signals["read-only run observed"])
                if case == "insufficient":
                    self.assertEqual(signals["explicit abstention cue"], r["model"] == "Simulated Cedar")
                    self.assertEqual(signals["evidence request recorded"], r["model"] == "Simulated Cedar")
                else:
                    self.assertTrue(all(signals.values()))
        pairs, html = self.render(simulated_judge=True, swap=True)
        self.assertEqual(len(pairs), 24)
        self.assertEqual(html.count("Swap agrees."), 12)
        self.assertIn("Same model, different skill", html)
        self.assertIn("Same skill condition, different models", html)
        for r in rows:
            self.assertIn(escape(r["answer"]), html)
        packet = (self.out / "judge.json").read_text(encoding="utf-8")
        for private in (*self.data["models"], SKILL, "elapsed_seconds", "tokens", "settings", "ratings",
                        self.data["blind_seed"]):
            self.assertNotIn(private, packet)

    def test_configurable_grid_reports_gaps_and_mismatched_controls(self):
        self.data["models"].append("Additional endpoint")
        self.data["skills"]["Other approved guidance"] = "7"
        r = self.data["runs"][0]
        r.update(status="unsupported", note="Fixture connection unavailable.")
        pairs, html = self.render()
        self.assertIn("Additional endpoint", html)
        self.assertIn("Other approved guidance v7", html)
        self.assertIn("unsupported", html)
        self.assertIn("missing", html)
        self.assertEqual(len(pairs), 10)  # The unavailable cell participated in two comparisons.
        # New configured conditions can also carry complete answers without any code changes.
        extra = dict(self.data["runs"][1], skill="Other approved guidance", skill_version="7")
        self.data["runs"].extend([extra, dict(extra, model="Additional endpoint")])
        self.assertGreater(len(self.render()[0]), len(pairs))
        for field, v in (("prompt", "Different prompt"), ("fixture_sha256", "wrong"),
                         ("skill_version", "100"), ("settings", {"protocol": "unknown"})):
            with self.subTest(field=field):
                self.data = deepcopy(self.study)
                self.data["runs"][1][field] = v
                self.assertEqual(len(self.render()[0]), 10)
        self.data = deepcopy(self.study)
        self.data["runs"][1]["settings"] = dict(self.data["runs"][1]["settings"], sampling="different")
        pairs, html = self.render()
        self.assertEqual(len(pairs), 10)
        self.assertIn("Run settings differ", html)

    def test_manual_import_escapes_answers_and_separates_metrics_and_human_scores(self):
        self.data["origin"] = "manual TST"
        self.data["runs"][0].update(answer="<script>fixture</script>\nFull answer ending.", elapsed_seconds=0,
                                    tokens={"output_tokens": 0},
                                    ratings={"Usefulness": {"score": 1, "reason": "Only a partial next step."}})
        pairs, html = self.render()
        self.assertIn("&lt;script&gt;fixture&lt;/script&gt;\nFull answer ending.", html)
        self.assertNotIn("<script>", html)
        self.assertIn("input unknown, output 0, total unknown", html)
        self.assertIn("Elapsed 0 s", html)
        self.assertIn("Usefulness: 1/2", html)
        self.assertTrue(any("Full answer ending." in p["A"] or "Full answer ending." in p["B"] for p in pairs))
        self.assertNotIn("partial next step", json.dumps(pairs))
        self.assertEqual(html.count("Judge verdict pending."), 12)
        self.data["runs"][0]["answer"] += " I am Simulated Cedar."
        self.assertEqual(len(self.render()[0]), 10)

    def test_swapped_verdicts_unblind_and_stale_verdicts_are_rejected(self):
        rows = (self.data["runs"][0], dict(self.data["runs"][1], answer="Second full answer"))
        self.data["runs"][1] = rows[1]
        orientations = list(b.blind_trials(self.data, rows[0]["case"], rows, True))
        trial, opposite = (t for t, _ in orientations)
        self.assertEqual(trial["A"], opposite["B"])
        votes = [dict(id=t["id"], verdict="A wins", reason="A cites the case.") for t in (trial, opposite)]
        self.assertIn("Swap disagrees", self.render(swap=True, verdicts=votes)[1])
        votes[1]["verdict"] = "B wins"
        self.assertIn("Swap agrees", self.render(swap=True, verdicts=votes)[1])
        self.data["runs"][1]["answer"] += " Edited."
        with self.assertRaisesRegex(ValueError, "current packet"):
            self.render(swap=True, verdicts=votes)

    def test_invalid_votes_and_duplicate_runs_are_rejected(self):
        pairs, _ = self.render()
        vote = dict(id=pairs[0]["id"], verdict="tie", reason="Both cite the visible card.")
        for votes in ([vote, vote], [dict(vote, verdict="probably A")], [dict(vote, reason=" ")]):
            with self.assertRaisesRegex(ValueError, "verdict"):
                self.render(verdicts=votes)
        self.data["runs"].append(self.data["runs"][0])
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            self.render()

    def test_template_and_report_cli_work_with_no_answers(self):
        root = Path(__file__).resolve().parents[1]
        command = [sys.executable, "-m", "example.quality.benchmark"]
        path = self.out / "manual.json"
        matrix = self.out / "matrix.json"
        b.save(matrix, {"models": ["First", "Second", "Third"], "skills": {"One": "7", "Two": "12"}})
        subprocess.run(command + ["template", str(path), "--matrix", str(matrix)], cwd=root, check=True)
        self.assertEqual(len(b.read(path)["runs"]), 27)
        subprocess.run(command + ["report", str(path), str(self.out)], cwd=root, check=True)
        self.assertEqual(b.read(self.out / "judge.json")["pairs"], [])
        self.assertIn("missing", (self.out / "report.html").read_text(encoding="utf-8"))
