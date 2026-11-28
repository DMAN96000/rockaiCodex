# Verification record

## Source analysis and implementation handoff

The source-analysis workflow creates a durable assessment from scoped,
tracked text at a pinned commit. Its path citations identify files delivered
to the model. It performs no behavioral tests or historical data analysis.
An explicit follow-up passes the assessment and its provenance to the
existing change engine, including across separately configured projects.

On Python 3.9.23 and Git 2.25.1, the full suite and both offline demos were
run. Tests cover read-only analysis, source citations, clarification and
resume, cross-project handoff, prior findings reaching the planner, and
rejection of unfinished analyses. Scripted model outputs are used in these
tests, with real Git and behavioral subprocess checks. A live analysis and
handoff through the work-side SDK remains to be exercised there.

## Agent workflow reliability

The observed planning failures both came from treating an otherwise usable
inspection as an invalid model response. A large read or too many literal
queries consumed the same two-strike budget as malformed JSON. Successful
inspection evidence also accumulated without a way to make room for the next
page. The revised protocol normalizes safe shorthand, pages large requests,
reports deferred work, and avoids re-running an identical page. The model
receives explicit continuation and budget feedback. Git timeout retries
operate at the inspection layer, with a separate allowance for known
temporary failures. A permanent inspection failure retains its underlying
cause and stops. Invalid response, policy, infrastructure, and budget
outcomes remain distinguishable in the run record.

The engine retains the current staged diff and bounded check feedback
across corrections. One replan is allowed for an essential dependency.
It must retain staged files and previously selected checks, and stay within
configured scopes and all protected paths. Review receives a separate
request with the actual candidate diff and recorded check outcomes before
the existing Git finalization checks.

| Executed in personal Codex | Python 3.9.23 / Git 2.25.1 | Python 3.12.14 / Git 2.56.1 |
| --- | --- | --- |
| `python -m rockflow --help` | Passed | Passed |
| `python -m unittest discover -s tests -v` | 57 passed, including all 38 prior cases | 57 passed |
| `python -m rockflow demo` and `python -m rockflow demo --weekly` | Passed | Passed |
| `./offline_smoke.sh --check` and `./offline_smoke.sh` | Passed | Passed |
| Parcel Dispatch baseline and new acceptance suite on the initial fixture | Four baseline tests passed. Five acceptance tests failed as expected. | Four baseline tests passed. Five acceptance tests failed as expected. |

The new unit tests exercise oversized reads and query lists, malformed and
fenced replies, repeated and deferred inspections, context compaction and
exhaustion, transient tool failures, protected files, zero or skipped tests,
and correction after failed checks and review. They use real Git and test
commands with scripted model replies. The original CLI demos and offline
smoke retain their scripted and fake-runner evidence.

Created the Parcel Dispatch repository with
`python -m example.reliability_demo --destination <new-directory> --adapter rockflow.model:CodexModel`.
Inside the generated app, ran `python -m unittest discover -v -s tests -t .`
and `python -m unittest -v tests.acceptance_hold`. The checkout remained clean.
An independently implemented reference candidate in a separate disposable
checkout passed all nine tests under Python 3.9.23 and Git 2.25.1. The
reference exercised five application modules without changing the checks.
That establishes that the challenge is solvable.

Attempted the actual `rockflow change` command against the fictional fixture
with the local Codex CLI adapter. CLI startup failed with a read-only
filesystem error before returning an inference response. RockFlow reported
the blocked run, and the source and task refs still pointed to the fixture
base. Live completion of this multi-module challenge remains unverified.
Use an approved model adapter and the commands in
[WORK_SIDE_INTEGRATION.md](WORK_SIDE_INTEGRATION.md) for that evaluation.

Generic behavioral checks expose their configured exit status and available
test counts. These results and a model review provide evidence about the
checked behavior, with coverage limited to the supplied assertions. Very
large edits may still need to be split if their required review evidence
exceeds the context budget.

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
