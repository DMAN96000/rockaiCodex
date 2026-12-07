# Held for review

Nothing here is integrated into this branch, and nothing here is rejected. Each item needs a decision from the
owner first. Each section says what it is, where it lives and why it waits. The evidence for the other branches
is in the [inventory](../inventory.md).

## Regression pilot

Three stacked branches, all starting at the base `c5b8d42f9044c7de74189348645f89f90f74a40d`. Each contains the one before it, so
the last tip holds all three commits.

| Order | Branch | Tip |
| --- | --- | --- |
| 1 | [`review/rockflow-regression-testing`](https://github.com/DMAN96000/rockaiCodex/tree/review/rockflow-regression-testing) | [`0ce10df`](https://github.com/DMAN96000/rockaiCodex/commit/0ce10df241c4a7c80b8a5836ab24fea4c5247351) Run project-approved regression examples on each candidate revision |
| 2 | [`review/rockflow-regression-hardening`](https://github.com/DMAN96000/rockaiCodex/tree/review/rockflow-regression-hardening) | [`ef5c24f`](https://github.com/DMAN96000/rockaiCodex/commit/ef5c24f03ceb261ad90b0a452168c6501d87888f) Bind regression readiness to complete evidence and reviewed check inputs |
| 3 | [`review/rockflow-regression-studio-pilot`](https://github.com/DMAN96000/rockaiCodex/tree/review/rockflow-regression-studio-pilot) | [`820a03a`](https://github.com/DMAN96000/rockaiCodex/commit/820a03a86571ddfbe9c0ed92890c768dc16a69c1) Plan regression evidence before exact-candidate execution review |

[Everything the pilot adds to the base](https://github.com/DMAN96000/rockaiCodex/compare/c5b8d42f9044c7de74189348645f89f90f74a40d...820a03a86571ddfbe9c0ed92890c768dc16a69c1)

**What it does**, in the words of its own integration note: a registered project with a trusted, data-driven
unittest suite lets RockFlow append literal regression examples to a tracked JSON list during an ordinary
change request. The examples run on the original source and on the candidate. A green suite with a missing or
skipped expected case blocks verification. Accepted cases are retained and run on later candidates.

**What it changes**, measured against the base: 12 files under `rockflow/` (+708 −52). `engine.py` (+275) and
`verification.py` (+149) carry most of it. `core.py` gains a new reader for check output and three
check settings (`regression_cases`, `case_test_class`, `literal_choices`). `case_data.py` is new (145 lines).
The planning prompt changes, `Workspace.regression_setup` is a new method, and the dashboard's review step
changes. It does not touch the launcher, the runner adapter, authentication or the theme.

**Why it is held**

1. **It changes a safeguard.** It adds a blocking rule to verification, changes how check output is captured,
   and changes how a proof is classified (`verification.classify` gains an argument). `CLAUDE.md` requires
   approval before the acceptance contract changes. This consolidation was also asked to leave it out.
2. **It is three iterations of one idea.** The second commit binds readiness to complete evidence and the third
   plans the evidence before the exact-candidate review. All three are dated 2026-12-06, the day before this
   snapshot, so the design was still moving.
3. **It reaches the Studio-facing surface.** `Workspace.regression_setup` and the review step are API and
   dashboard changes, and this consolidation must not change Studio or its endpoints.
4. **Its own record leaves the live parts open.** It lists live model selection of examples, hosted Studio and
   private integrations as unverified. The test counts it reports were not re-run for this review.
5. **It would conflict with later ports.** It edits the same `classify` and check-execution code that any change
   to proof categories or check capture would also touch.

To review it later, start at `rockflow/case_data.py` and `tests/test_literal_regressions.py` on the last
branch, and run the reproduction commands in its own `VERIFICATION.md` section.

## Step 3 diagnosis fixtures and probe

Branch [`claude/fervent-darwin-7hix6c`](https://github.com/DMAN96000/rockaiCodex/tree/claude/fervent-darwin-7hix6c)
at [`6a5f42b`](https://github.com/DMAN96000/rockaiCodex/commit/6a5f42ba33b86705ab917162aa31e3c58975713d).
Its [brief](../claude/step-3-diagnosis/BRIEF.md) is already in the catalog as reference. What stays out are the
two fictional fixtures (`example/diagnosis/orchard-yield`, `relay-drops`), their grader `fixture.py`, `probe.py` and
`tests/test_diagnosis_fixtures.py`. None of it changes the engine.

It is held because it is unfinished work. The brief names the step that decides whether the work is wanted, a
live baseline of five unguided runs for each request, as still to be run, and says that if the incident case passes
every run, nothing should be added. Its second proposal, one structural rule attached to one guidance text,
"needs your decision".

For orientation only: copied unchanged into a scratch checkout of the base, the 8 fixture tests passed on
Python 3.9.25 and the probe ran. That copy is not part of this branch. The test that was written to skip until
the analysis contract existed no longer skips, because the contract is now in `rockflow/items.py`.

## Other work in progress

Branches created after the snapshot date in the [inventory](../inventory.md) are not covered. At the snapshot
no branch existed for work that another agent session had still running against this repository, and none of
that work is included.

## Older hand-off bundles

Some older branches (`refinement`, `engineering-pilot-refinements`, `reliability`, `verification-recovery`)
carry hand-off notes and chunked source copies that are not in the base. They were not opened, copied or
summarized for this review. Their runtime code is accounted for in the inventory.
