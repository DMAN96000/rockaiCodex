# Verification record

Executed on Linux with Python 3.12.14 and Git 2.56.1. All repositories and
test data in these runs were fictional and local.

## Commands and observed outcomes

| Command | Observed result |
| --- | --- |
| `python3 -m unittest discover -s tests -v` in the extracted predecessor implementation | 5 passed. Its tests exercised scripted replies, local Git worktrees, and retry to a disposable local bare remote. |
| `python3 -m unittest discover -s tests -v` in RockFlow | 25 passed. The final source run took 11.5 seconds. |
| `python3 -m rockflow demo --destination /workspace/work/final-verification/direct` | Exit 0. The first acceptance run failed on whitespace-only input. The second passed, the separate scripted reviewer accepted the diff, and the commit tree matched the verified candidate. |
| `python3 -m rockflow demo --weekly --destination /workspace/work/final-verification/weekly` | Exit 0. The same application defect was observed twice on the base, with exit codes `[1, 1]` and the exact configured marker. The shared engine repaired it. Final acceptance and the forced reproduction both exited 0. |
| `python3 -m rockflow demo --live-codex --destination /workspace/work/final-verification/live` | Exit 2. The local Codex CLI could not initialize its runtime state on the read-only filesystem. A separate CLI probe with a narrow runtime-state grant reached the model service and received HTTP 401. No live model response was obtained. |

The ZIP passed `unzip -t /workspace/output/RockFlow.zip`. After extracting
it into a fresh directory, `python3 -m unittest discover -s tests -v` passed
all 25 tests again. `python3 -m rockflow demo --destination /workspace/work/final-verification/archive-direct`
and `python3 -m rockflow demo --weekly --destination /workspace/work/final-verification/archive-weekly`
both exited 0 from the extracted package with the same check outcomes.

The acceptance suite exercised the actual Gatekeeper CLI and checked persisted
state. It covered blank and whitespace-only usernames, missing registers,
preservation of previously stored rows, and successful saves with name and
username formatting unchanged. The model replies and reviewer judgments in the
offline runs were scripted. The tests, subprocesses, Git operations, and files
were real.

The orchestration suite also exercised a differently structured invoice example
with literal repository search and creation of a new regression test. Failure
coverage included invalid model JSON, a failed adapter, command timeout, a
missing executable, out-of-scope edits, preserved pre-existing Git changes,
snapshot tampering, persistent check and review failures, a real correction
after a blocking review, resuming after a product answer, and recovery after
an interrupted ref update. Weekly coverage included handling of repeated
evidence, single transient failures, setup failures, protected paths, a defect
marker that persisted after a nominal pass, and duplicate invocations.

## Engineering review

The supplied predecessor implementation already implemented worktrees, exact
edits, local check execution, scripted review and a repair loop. The new implementation
keeps those practical primitives. Separate planning and bounded on-demand
discovery replace the all-source implementation prompt. One fresh reviewer
call consumes the actual diff and executed results. Durable state and
conditional ref updates allow recovery around the final commit. The earlier
menu, HTML reports, workflow-controlled publishing and scheduler installer
were replaced by a CLI, local run records and host integration points.

The review addressed several false-success paths. A generic failure exit can
coincide with an application failure code, so weekly routing now requires an
exact marker twice and checks the same reproduction after repair. A check can
accidentally rewrite its checkout, so each check uses a fresh candidate export
and persistent tracked-file changes invalidate the result. Candidate-tree and
task-ref checks bracket review and Git finalization. Model-selected commands
are catalog IDs. Planned file paths, batch validation, and protected harness
paths constrain edits.

## Remaining validation

Live model-driven planning, editing, and review require a working approved
connection. The target host repository, SDK and auth, version-control policy,
scheduled operation, and Windows/macOS execution were outside these runs.
The trusted local command adapter still runs with the invoking account's
filesystem and network access. A host integration needs its approved
execution sandbox for stronger isolation.
