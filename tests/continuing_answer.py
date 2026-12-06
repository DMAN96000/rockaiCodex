"""Fictional catalogue answers with deliberately repeated prose and distinct evidence."""
from pathlib import Path

from rockflow.core import load, save
from rockflow.git import GitRepo
from rockflow.items import CONTRACT
import screenshot_project

PROJECT = "reading-room"
SOURCE = screenshot_project.SOURCE
FIRST = "Review how the catalogue lists matching titles. What could improve it?"
NARROW = "Analysis only. Use ordinary analysis. What does the latest answer's finding 2 establish about duplicates?"
NEW_SOURCE = "Analysis only. Use ordinary analysis. Recheck the review's finding 1 after the catalogue change."
UNRELATED = "Analysis only. Use ordinary analysis. How does author lookup work?"
ORIGINAL = "Matching titles retain their input order."
UNIQUE = "Matching titles retain duplicate entries."
LIMIT = "The match function was inspected. Storage and import paths were outside this finding."
ACTION = "Make visible order predictable"
NEW_FACT = "Matching titles are now sorted alphabetically."
UPDATED_LIMIT = "Case-insensitive ordering is verified in source only."
NARROW_FACT = "The search returns both entries when titles are duplicated."
OPEN_DECISION = "Should duplicate editions be shown separately?"


def finding(claim, limit="This describes the matching function at this revision."):
    return dict(claim=claim, basis="observed", evidence=[SOURCE], qualification=limit)


def option(title, description, *, intent="discuss_or_clarify", support=()):
    return dict(title=title, description=description, intent=intent, support=list(support), tradeoffs=[], blockers=[])


def response(case):
    """Return valid structured replies with repeat-prone fields, independent of prompt wording."""
    if case == FIRST:
        action = option(ACTION, "Sort matching titles by normalized title.", intent="implement_change", support=[1])
        action.update(targets=[dict(path=SOURCE, operation="modify", change="Sort the result by title.")],
                      verification=[dict(expectation="Results are alphabetical.", required=True)])
        return dict(contract_version=CONTRACT, summary=ORIGINAL, findings=[finding(ORIGINAL), finding(UNIQUE, LIMIT)],
                    items=[option(ORIGINAL, ORIGINAL), action],
                    open_questions=[dict(kind="question", text=ORIGINAL), dict(kind="question", text=OPEN_DECISION)])
    if case == NARROW:
        return dict(contract_version=CONTRACT, summary=NARROW_FACT, findings=[finding(NARROW_FACT, LIMIT)],
                    items=[option(NARROW_FACT, NARROW_FACT)], open_questions=[])
    if case == NEW_SOURCE:
        return dict(contract_version=CONTRACT, summary=NEW_FACT, findings=[finding(NEW_FACT, UPDATED_LIMIT)],
                    items=[option(NEW_FACT, NEW_FACT)], open_questions=[])
    return dict(contract_version=CONTRACT, summary="Author lookup lowercases each author name.",
                findings=[finding("Author lookup lowercases each author name.")],
                items=[option("No further action needed", "No further action needed.")], open_questions=[])


def setup(ws, root):
    runner, log = screenshot_project.use_runner(ws, root)
    return runner, log


def prepare(runner, log, case):
    screenshot_project.script(runner, log, replies={
        "intake": {"action": "analysis", "guidance": []},
        "analysis": [{"inspect": {"reads": [{"path": SOURCE}]}}, response(case)],
    })


def advance(ws):
    repo = GitRepo(ws.project(PROJECT)["repo"])
    path = repo.root / SOURCE
    source = path.read_text(encoding="utf-8")
    old = "return [book for book in books if needle in book.title.lower()]"
    assert old in source
    path.write_text(source.replace(old, "return sorted([book for book in books if needle in book.title.lower()], "
                                        "key=lambda book: book.title.lower())", 1), encoding="utf-8")
    repo.git("add", SOURCE)
    repo.git("commit", "-m", "Sort fictional catalogue matches")
    return repo.head("main")


def legacy(ws, conversation):
    """Represent a saved pre-contract answer, including its original option text."""
    run = ws.turns(conversation)[0]
    record = Path(run["run_directory"]) / "run.json"
    stored = load(record)
    for field in ("analysis_contract_version", "published", "next_actions"):
        stored.pop(field)
    save(record, stored)
    return record, record.read_bytes()
