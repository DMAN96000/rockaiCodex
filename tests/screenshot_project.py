"""A dashboard project on the subprocess adapter and the fictional runner, for the screenshot tests.

The runner (tests/fixtures/fake_runner.py) answers from a script and records what each call handed it, so a test
can compare the bytes it read with the bytes that were attached. It proves transport. It is not a model and
proves nothing about whether a real one can see an image.
"""
import json
from pathlib import Path
import sys

from rockflow import attachments
from rockflow.core import load, save
from rockflow.items import CONTRACT

ADAPTER = "rockflow.subprocess_adapter:SubprocessModel"
RUNNER = Path(__file__).resolve().parent / "fixtures/fake_runner.py"
SOURCE = "reading_room/catalogue.py"


def answer(evidence, summary):
    return {"contract_version": CONTRACT, "summary": summary,
            "findings": [{"claim": summary, "basis": "observed", "evidence": list(evidence),
                          "qualification": "Scripted reply of the fictional runner."}],
            "items": [{"title": "Add a sorted view", "description": "Return the catalogue sorted by title.",
                       "intent": "implement_change", "support": [1], "tradeoffs": [], "blockers": [],
                       "targets": [{"path": SOURCE, "operation": "modify", "change": "Add the sorted view."}],
                       "verification": [{"expectation": "Titles come back in order.", "required": True}]}],
            "open_questions": []}


SEEN = "The screenshot shows a function named settle()."
READ = "The catalogue keeps its entries in a list."
REPLIES = {
    "intake": {"action": "analysis"},
    # Without a screenshot a file is read first, as any analysis must. With one, the answer rests on the image.
    "analysis": [{"inspect": {"reads": [{"path": SOURCE}]}}, answer([SOURCE], READ)],
    "analysis+attachment": answer([attachments.CITATION], SEEN),
}


def use_runner(ws, root, project="reading-room", *, capable=True, mode="scripted", replies=None, **adapter):
    """Put the project on the fictional runner. Returns (runner config, the file that logs each call).
    adapter: further options of the connection, such as timeout."""
    config, runner, log = Path(ws.project(project)["config"]), root / (project + "-runner.json"), root / (project + "-calls.jsonl")
    script(runner, log, mode, replies)
    options = {"interpreter": sys.executable, "runner": str(RUNNER), "config_path": str(runner),
               "models": dict.fromkeys(("plan", "implement", "review", "weekly"), "fixture")}
    if capable:
        options[attachments.CAPABILITY] = True
    options.update(adapter)
    save(config, dict(load(config), adapter=ADAPTER, model_options=options))
    return runner, log


def script(runner, log, mode="scripted", replies=None, **more):
    save(runner, dict({"mode": mode, "record": str(log.with_suffix(".last.json")), "log": str(log),
                       "replies": REPLIES if replies is None else replies}, **more))


def calls(log):
    return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()] if log.exists() else []
