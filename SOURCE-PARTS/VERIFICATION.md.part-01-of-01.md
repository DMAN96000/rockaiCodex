# VERIFICATION.md

- File lines: 115
- File SHA-256: 295b711cb561b8b6ff00dc3fde43fc351b6a1a6023f5e40756d4f1ff4c7734d3
- File part: 1 of 1
- Source lines: 1–115
- Part SHA-256: 295b711cb561b8b6ff00dc3fde43fc351b6a1a6023f5e40756d4f1ff4c7734d3

Copy only the contents of the code block. Preserve its closing newline.

```
# Verification record

## Compatibility and subprocess refinement

This round started from the published RockFlow source. Offline verification
used Linux in personal Codex with both Python 3.9.23 / Git 2.25.1 and
Python 3.12.14 / Git 2.56.1. The older CPython was installed into an
isolated workspace directory and Git 2.25.1 was built from its upstream
release source. These versions match the reported target, and the runtime
checks here do not establish Test Studio host or SDK access.

| Command | Both version pairs |
| --- | --- |
| `python -m rockflow --help` | Passed |
| `python -m unittest discover -s tests -v` | 38 passed, including all 25 original tests |
| `python -m rockflow demo` | Passed after the intended initial behavioral failure and scripted correction |
| `python -m rockflow demo --weekly` | Reproduced twice, repaired through the shared engine, and verified the local task commit |
| `bash -n offline_smoke.sh` and `bash -n live_smoke.sh` | Passed |
| `./offline_smoke.sh --check` and `./offline_smoke.sh` | Passed prerequisites and the full disposable CLI workflow |
| `./live_smoke.sh --check` without work-side options | Exited 1 with missing-configuration guidance |

Here `python` denotes the interpreter from the specified pair, and
`ROCKFLOW_PYTHON` selected the same interpreter in the smoke scripts.
All Git operations, file edits, and behavioral checks were real. The
offline smoke used five fake-runner subprocess calls across plan,
implement, and independent scripted review. The old Git executable
rejected the original `git grep -m 3` invocation with exit 129 and
`error: unknown switch` for `m`. The unfamiliar-repository regression
passed on that same Git version after the fix.

Issue 8 regressions verified that injected grep and blob-read failures
preserve their cause and make no redundant model call. Invalid JSON and
invalid inspection shape still use the bounded model-feedback path.
Added checks also cover non-monotonic Git dates, full exports from sparse
checkouts, streaming SHA-256, and adapter contract, cleanup, and redaction.

Actual work-side runner semantics, configured model labels, approved
authentication, and live inference are pending. No work-side repository
or credentials were accessed in this session. No remote publication
was performed for this refinement.

## Focused follow-up review

| Source | Evidence and scenario | Regression to expose it |
| --- | --- | --- |
| `rockflow/git.py` `Explorer.inspect` | Inferred from `GitRepo.git` buffering grep output. A common literal repeated throughout a large tracked tree can allocate far more than the 35 results allowed in the model reply. | Create many tracked files with a repeated marker and assert bounded peak grep capture while preserving per-file and total results. |
| `rockflow/git.py` `GitRepo.snapshot` | The code compares tracked signatures before and after each check. A check can temporarily rewrite a tracked file, exercise the changed behavior, then restore the original before exit. | Execute a test command that temporarily patches the application and restores it before returning 0, then assert candidate verification does not accept that result under the intended runner isolation. |
| `rockflow/engine.py` `Engine._advance` | Inferred from the fixed plan scope and edit validation. A later check can expose a necessary caller change outside the original plan and consume correction rounds on rejected edits. | Simulate a correct initial edit with a regression that also requires a second file outside the plan, then inspect the blocked result and correction feedback. |

## Original package verification

Executed on Linux with Python 3.12.14 and Git 2.56.1. All repositories and
test data in these runs were fictional and local.

## Commands and observed outcomes

| Command | Observed result |
| --- | --- |
| `python3 -m unittest discover -s tests -v` in the extracted original Change Desk | 5 passed. Its tests exercised scripted replies, local Git worktrees, and retry to a disposable local bare remote. |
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

The supplied Change Desk already implemented worktrees, exact edits, local
check execution, scripted review and a repair loop. The new implementation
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
connection. The actual RockAI repository, SDK and auth, Azure Repos policy,
scheduled operation, and Windows/macOS execution were outside these runs.
The trusted local command adapter still runs with the invoking account's
filesystem and network access. The work integration needs its approved
execution sandbox for stronger isolation.
```
