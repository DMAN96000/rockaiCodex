"""Script the operator's test approval for unrelated lifecycle tests on temporary synthetic repos."""
from pathlib import Path
from unittest.mock import patch

from rockflow.engine import Engine


def approve_scripted_candidates(test, root):
    resume = Engine.resume

    def operator(operation):
        def run(engine, *args, **kwargs):
            result = operation(engine, *args, **kwargs)
            while result.get("test_review_tree"):
                engine.cfg.repo.relative_to(root)
                tree = result["test_review_tree"]
                diff = engine.repository(engine.cfg.repo).diff(result["base"], tree, complete=True)
                test.assertEqual(diff, (Path(result["checkout"]).parent / "candidate.diff").read_text())
                result = resume(engine, result["id"], f"Run reviewed tests {result['id']} {tree}")
            return result
        return run

    for name in ("change", "resume", "retry", "resume_blocked", "revalidate"):
        mocked = patch.object(Engine, name, operator(getattr(Engine, name)))
        mocked.start()
        test.addCleanup(mocked.stop)
