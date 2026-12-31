# Verification record

## One combined release

**GO for a bounded, disposable trial only. Not merged, not deployed, no live model, private runner or notebook host used.** Base
`00a20abbde09267069664699b89eb180b149e64f`. Branch `review/rockflow-combined-dec27`. Tested commit
`e3ad44c2ebb9c19e6d7c17b4e18703e3ec1adefc`, tree `53470d26a24f1aca40f713e172f10b91aef4acf0`; later commits change only documentation. Model
replies are scripted, projects fictional. The sections below it are of the parts and of earlier versions.

| Command | Environment | Passed | Failed | Skipped |
| --- | --- | ---: | ---: | ---: |
| every test `unittest discover -s tests` finds, one process per class | Python 3.9.25, Git 2.25.1, Streamlit 1.50.0 | 2515 | 0 | 1 |
| same | Python 3.13.18, Git 2.43.0, no Streamlit | 2287 | 0 | 229 |
| eight `tests/browser_*.py` scripts in Chromium, one failure (below) | Python 3.9.25, Git 2.25.1 | 18 | 1 | 0 |
| `test_stopping` | Python 3.11 and 3.12 | 15 each | 0 | 0 |
| `test_unrun_tests` with a real pytest | Python 3.13.18 | 19 | 0 | 1 |

All from fresh clones of the tested commit. The skipped tests on 3.13 need Streamlit, setuptools or pytest; the one on 3.9 needs pytest. The offline smoke and its check exit 0.
The two demos and the conversation replay exit 2, as on the base: they stop at an approval or for want of a before-and-after case.
`browser_continuity` failed in that run: at the second screen width a click on Details, right after a saved chat was opened, showed no drawer.
Repeated, it passed 35 of 36 times here and 35 of 36 times on `6f5ef11`, where the same line failed. The cause is open.

One CPU and 2 GB for all processes, `python example/performance/benchmark.py --only B08,B09,B10,B11`, seconds in all, `00a20ab` (measured
earlier the same day) → the earlier candidate `446dacd`; not repeated since: 40-second suite 141.6 → 131.7; suite longer than its limit 230.9 (blocked) → 126.3 (correct, four
Continues); two wrong attempts first 165.4 → 126.2; second change after Accept 163.7 → 124.7. The last three need the settings `workers`
or `reuse_baseline`; without them the gain is modest. The suites sleep, so this shows what is run and when, not how fast a machine is.

What is in it, findings and limits: [REVIEW_NOTE.md](REVIEW_NOTE.md).

## The project board and a dashboard for each project

**READY FOR REVIEW. Not merged, not deployed, no live model, private runner or notebook host used.** Base
`bbd6f6a` of `review/rockflow-performance-dec27`. Branch `review/rockflow-dashboard-dec27`. Tested code commit
`1a136f211ad1ece8df8e6c231510df657d0797d3`, tree `8cfddfeaaca4d0ef7d6d2ddda27b4e0fa85734b2`, from a clean clone. Model replies are scripted, projects fictional.

| Command | Environment | Passed | Failed | Skipped |
| --- | --- | ---: | ---: | ---: |
| every test `unittest discover -s tests` finds | Python 3.9.25, Git 2.25.1, Streamlit 1.50.0 | 1905 | 0 | 0 |
| seven `tests/browser_*.py` scripts in Chromium | same | 14 | 0 | 0 |

- On an earlier commit, `browser_dashboard` failed once: it pressed Escape in the instant before the panel's close button was there. The
  test now waits for the button.
- On an earlier commit, the offline smoke and its check exited 0. The two demos and the conversation replay exited 2, where the
  performance branch stops too (compared at `531992e`): at an approval or for want of a before-and-after case.
- Not run on the final code: Python 3.13. `test_outcomes` ran there on an earlier commit: 20 passed, 3 skipped (no Streamlit).

| Test module | Shows |
| --- | --- |
| `test_project_board` | Each state and check row against real records; opening, switching, choosing a project, Copy all, Stop |
| `test_outcomes` | What was accepted and what it took, against real records; nothing claimed without a record; the person's own record |
| `browser_board` | Unsent text over switching; readable help and text in four color choices; 44 px, focus, no overflow at three widths |

Tests changed on purpose, review findings and limits: [REVIEW_NOTE.md](REVIEW_NOTE.md).

## Begin a change sooner, verify less often what is already known

**SUPERSEDED by `review/rockflow-combined-dec27`. Not merged, not deployed, no live model, private runner or notebook host used.** Base
`00a20abbde09267069664699b89eb180b149e64f`. Branch `review/rockflow-performance-dec27`. Tested commit
`d3f801223a0162843fd5b2dfe76f376d9a3e7ddd`, tree `b243894ec3a3b13a06fb69a082a5fcca6a1460fb`, from fresh clones; the commit after it changes
only documentation. It replaces `7ebe3bc`. Model replies are scripted, projects fictional.

| Command | Environment | Passed | Failed | Skipped |
| --- | --- | ---: | ---: | ---: |
| every test `unittest discover -s tests` finds, one process per class | Python 3.9.25, Git 2.25.1, Streamlit 1.50.0 | 1843 | 0 | 0 |
| same | Python 3.13.18, Git 2.43.0, no Streamlit | 1667 | 0 | 176 |
| six `tests/browser_*.py` scripts in Chromium, one after a repeat (below) | Python 3.9.25, Git 2.25.1 | 11 | 0 | 0 |

175 of the skipped tests need Streamlit, 1 needs setuptools. The offline
smoke and its check exit 0. The two demos and the conversation replay exit 2, as on the base: they stop at an approval. `browser_continuity` failed in 2 of 7 runs on a busy machine and passed the others: a click on Details
is lost now and then. `00a20ab` fails at the same line, 1 run in 22. The page's code there is unchanged on this branch.

| Test module | Shows |
| --- | --- |
| `test_efficiency` | The change written beside a long original and nothing of it run before; files kept for Continue and refused when old, altered or of another tree; an accepted result as the next original; failed files first, and not where order matters; turns between projects; the time line |
| `test_verification_coverage` | What counts as a reference; a kept result in the wrong place or of another scope is not used |
| `test_stopping` | No program outlives a stop or RockFlow's end; places are given back; a stop is recorded, also at a run's first steps; long prompts arrive whole |
| `test_check_discovery` | A run repeated when printed text hid results; nothing of the first run replaced |
| `test_transient_recovery`, `test_model_diagnostics` | HTTP 500 and 529 retried like 503; before this version they were not |
| `test_speed_settings` | Two settings added, nothing else changed, the old file kept |

Measurements before and after, causes, findings and limits: [REVIEW_NOTE.md](REVIEW_NOTE.md).

## Verification time, context, two projects at once and a health check

**READY FOR REVIEW. Not merged, not deployed, no live model, private runner or notebook host used.** Base
`ea9f510aeb468baf17aaf1d52f3bbe403a516cfc`. Branch `review/rockflow-reliability-dec24`. Tested code commit
`d821c53d4abd4834badfe6256e1566012f20d8a2`, tree `04e6d7e543e30ae003e5df0c62472451c4fcb647`, from fresh clones; later
commits change only `REVIEW_NOTE.md` and this file. Model replies are scripted, projects fictional.

| Command | Environment | Passed | Failed | Skipped |
| --- | --- | ---: | ---: | ---: |
| every test `unittest discover -s tests` finds, one process per class | Python 3.9.25, Git 2.25.1, Streamlit 1.50.0 | 1740 | 0 | 0 |
| same, with `example/self_update/header.patch` applied | same | 1740 | 0 | 0 |
| same, without the patch | Python 3.13.18, Git 2.43.0, no Streamlit | 1564 | 0 | 176 |
| six `tests/browser_*.py` scripts in Chromium, one after a repeat (below) | Python 3.9.25, Git 2.25.1 | 11 | 0 | 0 |
| the self-update rehearsal in Chromium, six more times, two at once | same | 6 | 0 | 0 |

175 of the skipped tests need Streamlit, 1 needs setuptools. The offline smoke and its check exit 0. The two demos and the
conversation replay exit 2, as on the base: they stop at an approval. The suite as RockFlow's own check runs it, 4 workers, was
last run on `c418689` (1699 passed).

`python example/performance/benchmark.py --repeat 3 --fixed-tests` on `edfa994` and `b881e26`: 29 of 29 named tests pass on
both. On the older one the investigation larger than its context (B07) is not answered; everything else is correct on both.

| Test module | Shows |
| --- | --- |
| `test_verification_coverage`, `test_verification_time` | Side by side, focused and reused runs; what makes each run again or widen |
| `test_context_efficiency`, `test_deadline_recovery` | What a request carries, gives up, names as left out, and has again after a stop |
| `test_analysis_repair`, `test_subprocess_adapter` | One text repaired alone; each runner failure under its own category |
| `test_two_projects` | Two implementations inside their model call at once; one task per repository; queue, limits, restart, Accept |
| `test_layout_and_additive` (`ReworkedDisplay`, `OtherSubject`) | A display change verified by a declared check of what the request names; wrong subject, format, fixture or approval blocked |
| `test_run_details`, `browser_dashboard` | Copy all: contents, masking, hidden checks, an embedded page; the one-row header and its menus |
| `test_settings`, `test_offline_smoke` | Every color combination stays readable; the smoke reaches ready and blocks wrong arithmetic |
| `test_assertion_evidence`, `test_maintenance`, `test_performance_benchmark` | A mock's assertion located; a health check that writes nothing; a benchmark that fails a wrong result |

Causes, measurements, protections kept, findings and limits: [REVIEW_NOTE.md](REVIEW_NOTE.md).

## Discovery, kept candidates, changed settings and a separate release

**READY FOR REVIEW. Not merged, not deployed, no live model, adapter or notebook host used.** Base
`ea9f510aeb468baf17aaf1d52f3bbe403a516cfc`. Branch `review/rockflow-reliability-dec24`. Tested code commit
`1b1b87bf6a7decc410cf2fbbd4ed11c7bbfef923`, tree `899b49800e92bf7088df70b7e5116a22a8c22b5f`, from fresh clones; later
commits change only `REVIEW_NOTE.md` and this file. Model replies are scripted, projects fictional.

| Command | Environment | Result |
| --- | --- | --- |
| Every test `unittest discover -s tests` finds, one process per class, four at a time | Python 3.9.25, Streamlit 1.50.0, Git 2.25.1 first on `PATH`, isolated `HOME` | 1541 tests, OK, 0 skipped |
| Same, with `example/self_update/header.patch` applied | Same | 1541 tests, OK, 0 skipped |
| Same, without the patch | Python 3.13.18, Git 2.43.0, isolated `HOME` | 1541 tests, OK, 166 skipped: 165 need Streamlit, 1 needs setuptools |
| `browser_accept`, `browser_dashboard`, `browser_reviews`, `browser_continuity`, `browser_screenshot`, `browser_release` with `tests` on `PYTHONPATH` | Python 3.9.25, Git 2.25.1, Chromium | 1, 1, 1, 1, 1 and 5 tests, OK |
| `python -m rockflow demo`, `demo --weekly`, `python -m example.conversations.demo`, `./offline_smoke.sh --check`, `./offline_smoke.sh` | Python 3.9.25, Git 2.25.1 | Exit 2, 2, 2, 0 and 1, as on the base. They stop at approval or for a missing comparison. Not a passing demonstration. |
| `python -m unittest test_reliability_regressions` on `ea9f510` with only that file added | Python 3.9.25 | 4 tests, 4 failures: three planning calls made, "Ran 0 tests", the tree gone after collection, revalidation refused |

`tests/test_check_discovery.py` covers each named result by running it, the early stop and the coverage statement.
`tests/test_candidate_recovery.py` removes checkouts, branches, records and Git objects and compares the recovered bytes.
`tests/test_revalidation.py` and three tests in `tests/test_refinements.py` cover what a settings change invalidates and
what may not be carried. These modules use new functions, so on the base they fail to import; that is not proof of a
defect there. `tests/test_release.py` and
`tests/browser_release.py` show that Accept changes neither the release record nor what a later start loads. Causes, protections kept, findings and limits: [REVIEW_NOTE.md](REVIEW_NOTE.md).

## One RockFlow that updates itself

**READY FOR REVIEW. Not merged, not deployed, no live model, adapter or notebook host used.** Base
`6f01554524af6772e103578e0bbdaa712241764a`. Branch `review/rockflow-single-release-dec24`. Tested code commit
`edfa994d66f534782a53a673720e0dbac62b67ee`, tree `eff35b11c60e496f3a80820749da5471aefec26c`, from fresh clones; later
commits change only `REVIEW_NOTE.md` and this file. Model replies are scripted, projects fictional.

| Command | Environment | Result |
| --- | --- | --- |
| Every test `unittest discover -s tests` finds, one process per class, four at a time | Python 3.9.25, Streamlit 1.50.0, Git 2.25.1 first on `PATH`, isolated `HOME` | 1445 tests, OK, 0 skipped |
| Same, with `example/self_update/header.patch` applied | Same | 1445 tests, OK, 0 skipped |
| Same, without the patch | Python 3.13.18, Git 2.43.0, isolated `HOME` | 1445 tests, OK, 162 skipped: 161 need Streamlit, 1 needs setuptools |
| `python -m unittest browser_release` with `tests` on `PYTHONPATH` | Python 3.9.25, Git 2.25.1, Playwright 1.60.0, Chromium 159 | 5 tests, OK (667 s) |
| `browser_accept`, `browser_dashboard`, `browser_reviews`, `browser_continuity`, `browser_screenshot`, the same way | Same | 1 test each, OK |
| `python -m rockflow demo`, `demo --weekly`, `python -m example.conversations.demo`, `./offline_smoke.sh --check`, `./offline_smoke.sh` | Python 3.9.25, Git 2.25.1 | Exit 2, 2, 2, 0 and 1, as on the base. They stop at approval or for a missing comparison. Not a passing demonstration. |

`tests/test_release.py` covers the import, publishing and every refusal: unaccepted, failed verification, wrong tree or
branch, a manual commit, two publishers, failed starts, and kills at each write of a publish and of an import.
`tests/test_dashboard_header.py` covers the header request part by part. On `d1dced0` the suites passed and two browser
scripts failed, because they acted before the page had switched projects; the scripts were corrected. Findings and limits:
[REVIEW_NOTE.md](REVIEW_NOTE.md).

## Project tests that change with the behavior they assert

**READY FOR REVIEW. Not merged, not deployed, no live model or adapter used.** Base
`6077be4748df4e63b3ec7446bceb4a359df22765`. Branch `review/rockflow-regression-evolution-dec24`. Tested code commit
`a789f17f3743f6bed24ae62b39b5735e0ec8b12d`, from a clean export; later commits change only `REVIEW_NOTE.md` and this file. Model
replies are scripted, projects fictional.

### Commits

| Commit | What |
| --- | --- |
| `0e27590` | `project_tests`, `rockflow/evolution.py`, the four-way runs, per-test review findings, the binding checked again at Accept. |
| `ee2b3de` | First review: coverage lost through a strengthened, retired, annotated or patched test; files another command may run. |
| `7b187ac` | Second review: added test code is held to a list of what it may be. A removal must name its object. Evidence is bound to the request. |
| `ec36285` | Third review: stores through loop targets, renames that hide an inherited test. |
| `c417e0a` | Review of those fixes: two tests becoming one, libraries that replace functions. |
| `d261ddd` | Last pass: `wraps`, aliased helpers, polite requests. Refused by the external review (issue 1). |
| `59e69a6`, `9b15d4c`, `d92d601` | External findings 1 to 3: tests per check, setup lost with a retired test, new modules on both versions. Large modules compared quickly. |
| `3bae91e`, `7ab112a` | External finding 4: no retirement where setup, teardown or inherited code runs. |
| `fef056e`, `5c174a2`, `a789f17` | External finding 5: every test the candidate runs is accounted for. |

### Fail before, pass after

`BehaviorChange` in `tests/test_regression_evolution.py`, as it stood at `0e27590`, on the base without the new
setting: 6 tests, 5 failures and 1 error. The runs stop while planning with "Existing regression files are protected by
check policy", the reported defect. The new setting does not exist there. Each review finding was first a failing test on
the commit it was found in; all pass on the tested commit.

`tests/test_regression_evolution.py` (78 tests) covers the four combinations with different old and new values while the
lowercase, trim and empty-input tests stay; stronger, weaker, skipped, removed, renamed and retired tests; failures
behind a first expected one; closed files; replanning; reviewer refusals; stale evidence; Accept; projects that
declare nothing; several checks; setup lost with a retired test; and new modules. One test looks at option targets only; no test here takes a selected option to Accept.

### Commands and results (`a789f17`)

| Command | Environment | Result |
| --- | --- | --- |
| Every test `unittest discover -s tests` finds, one process per class, four at a time | Python 3.9.25, Streamlit 1.50.0, Git 2.25.1 first on `PATH`, isolated `HOME` | 1359 tests, OK, 0 skipped |
| Same | Python 3.13.18, Git 2.43.0, isolated `HOME` | 1359 tests, OK, 158 skipped: 157 need Streamlit, 1 needs setuptools |
| `python -m rockflow demo`, `demo --weekly`, `python -m example.conversations.demo`, `./offline_smoke.sh --check`, `./offline_smoke.sh` | Python 3.9.25, Git 2.25.1 | Exit 2, 2, 2, 0 and 1, as on the base. They stop at approval or for a missing comparison. Not a passing demonstration. |

Limits, open gates and the checks that need a private environment are in [REVIEW_NOTE.md](REVIEW_NOTE.md).

## Deadlines, recovery from an implementation timeout, and the terminal clarification pilot

**READY FOR REVIEW. Not merged, not deployed, no live adapter used.** Base `1086a024afa4d7eef86632034c76efddb4116529`
(`review/studio-repair-reliability`). Branch `claude/modest-bell-ium86r`. Tested code commit
`06151365a67790ef6ac69c4c2456f2cea8f22103`, from a clean export; the commit that adds this section changes only this
file. Model replies are scripted, projects fictional. No test waits for a long deadline.

### Commits

| Commit | What |
| --- | --- |
| `e0d8888` | A model call stopped at RockFlow's own deadline is sent once and stops as `local_deadline`. A provider 408/502/503/504 keeps its bounded retry. |
| `f86fabe` | Optional `role_timeouts` in both built-in adapters. Changing only their deadlines no longer strands recorded work; private adapter options stay opaque. |
| `f53695b` | Continue after an implementation deadline keeps the plan and reads the recorded windows again, for the same base, tree, plan, request, answers and scope only. A repeated excerpt is sent once. A staged insertion is refused a second time. |
| `fe249b5` | `talk --confirm-example`, `example/labels_pilot.py` and [TERMINAL_PILOT.md](TERMINAL_PILOT.md). |
| `0615136` | Fixes for the independent review below. |

### Fail before, pass after

The final test files (and, for the pilot, its new helper) on the base, Python 3.9.25; all pass on `0615136`:

| Module | Base |
| --- | --- |
| `test_call_diagnostics` | 7 failures of 12 |
| `test_deadline_recovery` | 8 failures and 13 errors across 23 tests (subtests counted) |
| `test_labels_pilot` | cannot be loaded: the pathway does not exist there |

Some of these fail because an option or name is new, not because of a defect. The defect itself is shown by the
existing one-second fixture in `test_call_diagnostics`: the base sent the identical timed-out request twice.

### Independent review

A separate agent that wrote none of the code reviewed `1086a02..fe249b5`. It found no way around approval, exact-tree
binding, review or Accept. Its six findings were confirmed and fixed in `0615136`: a refused final batch forgot the
staged insertions, so one was applied twice; naming dropped files could push a request over its limit; a partly
dropped file was not named; "Do not implement yet." as the reply to `--confirm-example` started a change; the advice
after a deadline was wrong for a model with its own timeout; and one screenshot test still expected the retry.
The fixes themselves were not reviewed independently.

### Commands and results (`0615136`)

| Command | Environment | Result |
| --- | --- | --- |
| Every test `unittest discover -s tests` finds, one process per class, four at a time | Python 3.9.25, Streamlit 1.50.0, Git 2.25.1 first on `PATH`, isolated `HOME` | 1265 tests, OK, 0 skipped |
| `python -m rockflow demo`, `demo --weekly`, `python -m example.conversations.demo`, `./offline_smoke.sh --check`, `./offline_smoke.sh` | same | Exit 2, 2, 2, 0 and 1, the same as on the base run beside it. They stop at approval or for a missing comparison. Not a passing demonstration. |
| The commands of `TERMINAL_PILOT.md` with a scripted runner | same | `exact`, `extra` and `deadline` MET; the fixture's `main` unchanged |

The full suite was not run on a newer Python on this commit.

### Second review of `661fa87`: three findings, reproduced and fixed

Tested code commit `a26a313943f3abe7eea9de86263ff5d02bdb00ad`, from a clean export. Each finding was reproduced on
`661fa87` first. The fixes themselves were not reviewed independently.

| Finding | Commit | Fix |
| --- | --- | --- |
| P1: a batch staged before a stop and carried onto a moved base lost its guard, and a repeated insertion reached `ready` twice | `da40dbb` | The guard follows an exact carry (also a second move, an interrupted carry, a provider failure, a change elsewhere in the same file). The carried diff is shown. After a conflict an insertion may be made again unless the new base already contains it. Reads, approval, results and review are dropped as before. |
| P1: the pilot's `check` reported MET for an ordinary request and for a planning deadline | `c5f96d6` | It requires the recorded question and the scenario's own reply, the engine's own binding rule with `restated_answers`, and exactly one implementation-stage typed deadline. Not exercised, unfinished or skipped is INCONCLUSIVE (exit 2). |
| P2: continuing was suggested after a private adapter's deadline changed, which is refused | `c5f96d6`, `a26a313` | Procedure and product advice corrected. The recovery policy is unchanged. |

Final test files on `661fa87`: `test_deadline_recovery` 8 failures in 31 tests, `test_labels_pilot` 9 in 17 (subtests
counted). On `a26a313`, Python 3.9.25, Streamlit 1.50.0, Git 2.25.1, isolated `HOME`: 1281 tests, OK, 0 skipped. The
demos, replay and smoke exit 2, 2, 2, 0 and 1, as before. The scripted walk of `TERMINAL_PILOT.md` gives `exact`,
`extra` and `deadline` MET, and INCONCLUSIVE while the approval is pending.

### Limitations and live validation still needed

- The duplicate guard recognises the same insertion (path, old and new text). The same lines inserted through other
  surrounding text are left to the shown diff, the checks and the reviewer.
- Planning and analysis deadlines have no read recovery. An identical inspection request is still refused, also when
  its excerpt was dropped for space: the model must ask for a different window.
- A private adapter is protected from the repeat only when it reports `last_call["category"] = "timeout"`.
- A run recorded by an earlier build cannot continue after its deadline is changed.
- Live: all three scenarios of `TERMINAL_PILOT.md` with the configured adapter; an implementation stopped after it
  has read files, continued, with `deadline_reads_recovered` in `events.jsonl`; one real provider 503 still retried.

## Studio repair reliability: stated examples and direct assertions through ordinary formatting

**READY FOR INDEPENDENT REVIEW.** Base `e7d0a06a66a424ae10e3708caa485d3092281b82`
(`review/rockflow-reproduction-integrated`). Branch `review/studio-repair-reliability`. Tested code commit
`8b25f651f78e204917c478e80abae6747e2abbc6`, from a clean export; the commit that adds this section changes only this
file. The fixture is fictional (`labels.tidy(value)` returning `value.lower()`; request
`Fix labels.tidy(" Fern ") to return "fern".`; repair `value.strip().lower()`). Model replies are scripted. Git, the
unittest runs on the local runner and approvals are real and stay in temporary directories. Nothing was accepted.
Nothing ran in Studio, on a shared project or against a real model or adapter.

### Reproduction and first divergence

`tests/test_studio_repair_reliability.py` builds a fresh project for each run with the same base, check
configuration (`regression_check`, mandatory visible `-m unittest discover -v -b -s tests`), write scope and
candidate, then varies one input at a time. On the base:

| Layer | Input varied (everything else equal) | Result on `e7d0a06` |
| --- | --- | --- |
| Canonical | none, both assertion styles (`from labels import tidy` + `tidy(' Fern ')`; `import labels` + `labels.tidy(" Fern ")`) | `ready`, `requested_examples_demonstrated`, both values observed. Repeated runs give the same candidate tree. |
| Check configuration | without `-b`; with `-p test_*.py` (scratch runs of the same fixture, not in the suite) | no divergence |
| Assertion eligibility | the same assertion line in a module with a module, class or method docstring; `if __name__ == "__main__": unittest.main()`; `from unittest import TestCase`; `from __future__ import annotations`; `import unittest as ut`; a literal message | stops before approval: "The candidate needs a separate direct unittest equality for each example, without setup or rebinding." The assertion itself is admitted when the module holds nothing else. |
| Intake (request wording) | single quotes, code spans, `"fern"!`, `"fern" .`, "so it returns", typographic quotes, `=>` | `requested_examples` returns nothing, so no call observer is planned. The **identical candidate tree** is approved, runs, and ends "Fix unverified. A named assertion was recorded. The configured check did not independently compare the standalone input and result." |
| Clarification | any answer to an intake question, including one that is exactly the same `self.assertEqual(...)` | stops before approval: "Your clarification may change which calls or results to verify." |

The two reported symptoms have separate causes: the pre-approval refusal is reproduced by assertion eligibility
(module formatting) and by clarification; the same-tree "Fix unverified" is reproduced only by request wording.
A follow-up run (`trigger.prior_change` or `trigger.prior_analysis`) also reaches it by design, because a follow-up's
examples are not operator-stated; that safeguard is unchanged.

**Not proven:** which of these produced the reported Studio runs. That needs both Studio run records (`run.json`),
specifically: `request`, `answers` (each `question`, `answer`, `confirmed_scope`), `trigger`, `base`,
`attempts[-1].tree` and the candidate test module at that tree (or `candidate.diff`), `error`, `failure_category`,
`evidence_blocker`, `evidence_plan` (`requested_calls`, `observation_gap`, `call_observation`),
`approved_call_observation`, `selected_checks[].argv`, `execution_context.checks`, `runtime_identity`, and for the
"Fix unverified" run `proof_of_fix` (`reason`, `reason_code`, `requested_observations`) with
`comparisons[].baseline_with_tests.call_observations` and `comparisons[].candidate.call_observations`.

### What changed (`8b25f65`)

| File | Change |
| --- | --- |
| `rockflow/requested_checks.py` | `requested_examples` reads the same examples through ordinary formatting: Python single-quoted and typographic quotes (each decodes to one string), code spans around the call and the expected value, `=>` and "so (that) it returns", one closing `.` or `!`, and one example per line with optional bullets. Still the whole request: a bare function name, other text, conflicting duplicates and mixed quotes give nothing. The check stays linear (worst case 0.19 ms on 5,000-character inputs). |
| | `_direct_methods` (now `_direct_assertions` plus a wrapper) also admits docstrings, the exact `unittest.main()` guard, `from unittest import TestCase`, `__future__` imports, aliased imports and a literal message. Setup, helpers, rebinding, other guarded code, computed messages and other imports still leave the module uncredited. |
| | `answers_keep_examples` also keeps the examples when every answer is nothing but the same examples (`restated_examples`): the request's own wording, or test text (bare `self.assertEqual` lines or a direct unittest module, optionally fenced, importing only unittest and the requested modules). A bare call name maps only to the one requested function of that name. `binding` records the answers' digest as `restated_answers`, so an edited answer no longer matches at Accept. |
| `rockflow/protected_expectations.py` | Uses the new helper and keeps its previous admission exactly: an edit to a protected expectation is offered only for the plain shape (no docstring, no message, `unittest.TestCase` spelled out), as `test_every_other_shape_is_left_protected` pins. |
| `INTEGRATION.md`, `README.md` | The accepted forms and the restated-answer rule. |

Unchanged: protected baseline tests, the exact-tree execution approval and call-observation grant, the observer and
its independent fail-before/pass-after receipts, independent review, human Accept, reproduction-only and
characterization behavior.

### Fail before, pass after

`tests/test_studio_repair_reliability.py` (11 tests) run against a clean export of `e7d0a06` with the new file copied in:
34 failures and 5 errors, in the six tests that cover the fixes (formatting 10, wording on the same tree 16, multiple
examples 3, restated clarification 5 errors, safe aliases 1, protected shape 4 from the new helper's half). The
canonical reproducer and the four negative-control tests (non-inert modules, changed or added clarification answers,
ambiguous requests, an unrelated assertion) pass on both. On `8b25f65` all 11 pass.

### Commands and results

| Command | Environment | Result |
| --- | --- | --- |
| `python -m unittest discover -s tests -v` on `8b25f65` | Python 3.9.25, Streamlit 1.50.0, Git 2.25.1 first on `PATH`, isolated `HOME` | 1231 tests in 971 s, OK, 2 skipped (the venv has no `wheel` distribution, as in earlier records); the 11 new tests included |
| Focused on the working tree before commit: `test_requested_checks`, `test_protected_expectations`, `test_reproduction`, `test_resume_blocked`, `test_ui_observations`, `test_literal_regressions`, `test_studio_pilot`, `test_conversation`, `test_characterization_intent`, `test_proof_reasons` | Python 3.13.18, Git 2.43.0, no Streamlit | 249 tests, OK, 9 skipped (Streamlit) |
| `python -m rockflow demo`, `python -m rockflow demo --weekly`, `python -m example.conversations.demo`, `./offline_smoke.sh --check`, `./offline_smoke.sh` on `8b25f65` | Python 3.9.25, Git 2.25.1 | Exit 2, 2, 2, 0 and 1, the same as recorded for the base. The demos stop at approval or for a missing comparison. Not a passing demonstration. |

Real-adapter trial: none. No real model, private runner or Studio was available in this environment.

### Review fix: clarification text Python ignores (`e08bc7b`)

The review of `befe9b3` found that a clarification answer whose code restated the example kept the examples even
when it also carried a comment, a docstring or standalone string, an assertion message, or words on the code fence.
Python ignores that text, so the original example alone still qualified for verification while the answer could
add a requirement. `restated_examples` now refuses an answer with any comment token, any literal other than the
examples' inputs and expected values (and the guard's `"__main__"`), or a fence marked other than `python`, `py`,
`python3` or nothing. Such an answer stops before approval, as other changed answers do. New test modules written
by the candidate keep the formatting admitted in `8b25f65`.

`test_clarification_cannot_hide_requirements_in_comments_or_strings` drives 11 forms end to end (trailing comment,
comment line, comment in a fenced module, comment in the guard, standalone string before and after the assertion,
module docstring, class and method docstrings, words on the fence, positional and keyword messages). On a clean
export of `befe9b3` with the new test file: 11 failures, one per form; the other 11 tests pass there too, including
fenced restatements with a standard `unittest.main()` guard. On `e08bc7b` all 12 pass.

| Command | Environment | Result |
| --- | --- | --- |
| `python -m unittest test_studio_repair_reliability test_requested_checks test_protected_expectations test_conversation test_reproduction test_selection` on a clean export of `e08bc7b` | Python 3.9.25, Streamlit 1.50.0, Git 2.25.1 first on `PATH`, isolated `HOME` | 174 tests, OK, 0 skipped |
| the same | Python 3.13.18, Git 2.43.0, no Streamlit | 174 tests, OK, 6 skipped (Streamlit) |

The full suite was not rerun for `e08bc7b`; its last full run is the one on `8b25f65` above.

### Live validation still needed

- In Studio, with a real model: `Fix labels.tidy(" Fern ") to return "fern".` on a scratch project with a mandatory
  visible unittest discovery check. Repeat until the model writes a test module with a docstring or a `__main__`
  guard; the plan must reach the approval question listing `labels.tidy(" Fern ") should return "fern"`, and after
  approval Accept must show `Original returned ' fern '` and `Candidate returned 'fern'`.
- The same request typed with single quotes and with a closing `!`; then a run whose intake asks a question,
  answered first with the bare `self.assertEqual(labels.tidy(" Fern "), "fern")` (kept) and then with "Yes." (stops
  before approval).
- Retrieve the two original Studio `run.json` files and compare the fields listed above to confirm which cause each
  run hit.

## Reproduction as evidence, test-only characterization, analysis field repair and call diagnostics

**READY FOR INDEPENDENT REVIEW.** Base `b89e90d46c7c69daed83774e25357bb35339b6c7`
(`review/rockflow-exact-candidate-diff`). Branch `review/rockflow-reproduction-integrated`. Tested code commit
`2804537df444d73a95887329a7f7b11c920fc7ae`, from a clean export; the commit that adds this section changes only this
file and `REVIEW_NOTE.md`. Two build lanes were developed in separate worktrees and pushed as their own review
branches (`review/rockflow-verification-recovery` at `8ee6459`, `review/rockflow-analysis-reliability` at `527a48f`),
then merged without conflicts. Every project and fixture is fictional (the nursery label formatter of
`test_protected_expectations`). Model replies are scripted. Git, the unittest runs on the local runner and approvals
are real and stay in temporary directories. Nothing here ran in Studio or against a real model.

### What shipped

| Commit | Behavior | Tests |
| --- | --- | --- |
| `c1f5961` | `OtherBaselineCheck`'s fixture project gets an empty `tests/__init__.py`, so its smoke check `python -m unittest tests.test_tags` resolves the project's own package, not a regular `tests` package elsewhere on the interpreter's path. The smoke stays non-discovery; the test still checks that Continue reuses the kept baseline result without rerunning the original. Tests only. | `tests/test_resume_blocked.py`, 31 tests. |
| `1e603e4` | An explicit test-only characterization (`verification.characterization`: the operator's own words limit the change to tests and name characterization) whose added test modules all pass on the original and on the candidate, with complete inventories, is recorded as proof `not_applicable`, category `characterization`, and goes on to the independent review, `ready` and the normal Accept. Only "regression test(s)/cases/suite" is read as a kind of test there. Anything else keeps the fix bar: the same pass/pass tree under a fix request stops as "Fix unverified", is not continuable and is not eligible. | `tests/test_characterization_intent.py`, 6 tests; one in `tests/test_refinements.py`. |
| `8ee6459` | Deliberate reproduction as evidence only. The run stages new test modules only, asks for approval of that exact tree, runs the checks once, records the typed outcome and observed facts (`reproduction`, `observed_by: engine`, `claim: unreviewed`), withdraws the approval and stops with a non-continuable `evidence` blocker. Nothing is corrected, reviewed, committed or offered for Accept; Continue and retry are refused once the outcome is recorded. It never implements an option or builds on an earlier candidate. (How a reproduction is asked for changed in `ae66b64`.) | `tests/test_reproduction.py`, 9 tests; one in `tests/test_selection.py`. |
| `eb1103c` | Explicit finding text limits (`CLAIM_CHARS`, `QUALIFICATION_CHARS`, `EVIDENCE_PATHS`, `PATH_CHARS`, stated in the prompt) and a precise diagnostic naming the field, the limit and the size. A report whose only problems are over-limit or invalid finding qualifications gets one budgeted field-only repair call. Every other field is kept, the merged reply is validated strictly, and `run.json` records `field_repair` (`requested`, `repaired` or `failed`). A failed repair stops the analysis; nothing incomplete is published or selectable. | `tests/test_analysis_repair.py`, 12 tests. |
| `527a48f` | Numeric call diagnostics: observation pages and bytes, request call, retry and correction index, and the implement or review attempt on each `model_call`. A temporarily failed call records `elapsed_seconds` (monotonic) and `stopped_by` (`local_deadline`, `provider_reported` or `not_reported`), plus `deadline_seconds` on a timeout when the adapter knows it. No prompt text is logged; retry behavior and timeout defaults are unchanged. | `tests/test_call_diagnostics.py`, 11 tests; one updated assertion in `tests/test_transient_recovery.py`. |
| `b124ee5` | Merge of the two lanes. `AGENTS.md` names the `field_repair` context key and the new verification responsibilities. | (the whole suite) |
| `53184c7` | Fixes for the first independent review: only a new module's own import failure is `reproduction_import_error` (an import failure the original already had is not); comment and `INTEGRATION.md` corrections; a first wording fix for fix requests read as reproductions, superseded by `ae66b64`. | 4 tests in `tests/test_reproduction.py`. |
| `640c8b1` | A second wording fix after the second review, superseded by `ae66b64`. | 4 tests in `tests/test_reproduction.py`. |
| `ae66b64` | A reproduction starts only on the operator's explicit choice. Wording only offers one: the conversation asks once, without a model call (`REPRODUCTION_OFFER`), and only the reply `reproduce only` starts it; any other reply routes the message as an ordinary request. `Engine.change` runs a reproduction only with `reproduction=True` (the conversation on that reply, the command line with `change --reproduce-only`), never from the request's words. The record says `reproduction_request` version 2. The wording check is linear-time again. | `tests/test_reproduction.py`, 18 tests; `tests/test_selection.py` passes the explicit flag. |
| `2804537` | Fixes for the fourth review. An option chosen in the message, a reply or with a button is never offered a reproduction and is routed as usual (before, the words refused an ordinary "Implement option 2"). The offer's reply does not count toward the three clarification answers. Plain variants of the reply ("Reproduce only, please.", "Yes, reproduce only", quoted, hyphenated) start it; "yes" alone does not. Only fix, correct and repair verbs offer one ("not correctly rounded" does not). | `tests/test_reproduction.py`, 21 tests; the selection test rewritten for this contract. |

### Fail before, pass after

Each new or changed test file was run against its commit's parent from a `git archive`, with the new tests copied in.

| Commit | On the parent | On the commit |
| --- | --- | --- |
| `c1f5961` | With a `tests/__init__.py` package in the interpreter's site-packages, `OtherBaselineCheck` stops `blocked` instead of `needs_input` (smoke failed on the original), on Python 3.13 and on Python 3.9 with Git 2.25.1. | Passes on both. |
| `1e603e4` | `test_characterization_intent`: 6 tests, 2 failures and 13 errors (subtests that call the new functions); `test_refinements`: 1 failure of 12. | All pass. |
| `8ee6459` | `test_reproduction` cannot import on the parent (its constants are new), so that is not behavioral proof. Behavioral: the same request and candidate on the parent stop as "Correction limit reached" (category `budget`) after 2 implement calls, with no reproduction record. `test_selection`: 1 failure of 23. | Stops `blocked`, `evidence`, `defect_reproduced` after 1 implement call, with the record; all pass. |
| `eb1103c` | `test_analysis_repair`: 10 of 12 fail. | All pass. |
| `527a48f` | `test_call_diagnostics`: 9 of 11 fail. | All pass. |
| `53184c7` | On `b124ee5`, the original's own import failure was classified as the reproduction's (the import-failure test fails there). | Passes. |
| `ae66b64` | `test_reproduction` cannot import on `640c8b1` (`REPRODUCTION_OFFER` is new). Behavioral, end to end on `640c8b1`: "Reproduce the label bug with a failing test first; don't fix it yet. Once it fails, make format_label return the label in capitals." made no routing call, recorded `reproduction_request` and stopped `blocked` ("A reproduction only adds new test modules"): the fix could not be made. The third reviewer showed the same for further phrasings, and the wording check took about 15 s on 32,000 spaces. | The same message is offered, and the reply "No, fix it as described." routes it as an ordinary change whose plan includes `labels.py`. The check takes under 1 ms on that input. All 18 pass. |
| `2804537` | On `ae66b64` (the new helper name shimmed in a copy so the module imports): 7 failures and 2 errors in `test_reproduction`, and the rewritten selection test fails ("Implement option 2. ..." was refused before routing). | All 21 and 23 pass. |

### Commands and results

| Command | Environment | Result |
| --- | --- | --- |
| `python -m unittest discover -s tests` on `b124ee5` | Python 3.13.18, Git 2.43.0, no Streamlit | 1208 tests in 536 s, OK, 158 skipped |
| `python -m unittest discover -s tests` on `b124ee5` | Python 3.9.25, Streamlit 1.50.0, Git 2.25.1 first on `PATH`, isolated `HOME` | 1208 tests in 1051 s, OK, 2 skipped |
| `python -m unittest discover -s tests` on `53184c7` | Python 3.13.18, Git 2.43.0, no Streamlit | 1212 tests in 554 s, OK, 158 skipped |
| `python -m unittest discover -s tests` on `53184c7` | Python 3.9.25, Streamlit 1.50.0, Git 2.25.1 first on `PATH`, isolated `HOME` | 1212 tests in 1091 s, OK, 2 skipped |
| `python -m unittest discover -s tests` on `ae66b64` | Python 3.13.18, Git 2.43.0, no Streamlit | 1217 tests in 538 s, OK, 158 skipped |
| `python -m unittest discover -s tests` on `ae66b64` | Python 3.9.25, Streamlit 1.50.0, Git 2.25.1 first on `PATH`, isolated `HOME` | 1217 tests in 1023 s, OK, 2 skipped |
| `python -m unittest discover -s tests` on `2804537` | Python 3.13.18, Git 2.43.0, no Streamlit | 1220 tests in 547 s, OK, 158 skipped |
| `python -m unittest discover -s tests` on `2804537` | Python 3.9.25, Streamlit 1.50.0, Git 2.25.1 first on `PATH`, isolated `HOME` | 1220 tests in 1026 s, OK, 2 skipped |
| Focused on `2804537`: `test_reproduction` (21), `test_selection` (23), `test_characterization_intent` (6), `test_conversation` (44), `test_refinements` (12), `test_workspace` (13), `test_dashboard_app` (124; skipped on 3.13, which has no Streamlit); `test_layout_and_additive` (115) on `ae66b64` | both | all OK |
| `python -m rockflow demo`, `python -m rockflow demo --weekly`, `python -m example.conversations.demo`, `./offline_smoke.sh --check`, `./offline_smoke.sh` on `53184c7`, `640c8b1`, `ae66b64` and `2804537` | Python 3.13.18 | Exit 2, 2, 2, 0 and 1, the same as on `b89e90d`; outputs identical apart from run identifiers. The demo projects stop at the approval question or for a missing before-and-after case there too. Not a regression, and not a passing demonstration. |

`640c8b1` was superseded before its full suite finished; that run was stopped. By their skip conditions, the skips on
Python 3.13 are the tests that need Streamlit, which is not installed for that interpreter, and the fresh-venv
`setuptools` case; the 2 on Python 3.9 need `wheel` in the interpreter. The base `b89e90d` ran 1168 tests.

### Limits

- A reproduction costs one extra reply: the operator answers the offer with `reproduce only` (or a plain variant of
  it), then approves the exact tree. Any other reply, including "yes", routes the message as an ordinary request:
  the safe direction, but an operator who meant a reproduction gets the ordinary change.
- The offer is shown even when the project has no mandatory, visible unittest discovery check; `reproduce only`
  then stops as `reproduction_unsupported` before any model call.
- An early reproduction stop (edits refused, empty candidate, scope) is marked not continuable, yet a typed
  `continue` retries it as a new reproduction run, which asks for its own approval and can never be accepted
  (documented in `INTEGRATION.md`; the flag and the behavior differ).
- The offer is made from fixed expressions over the operator's words (reproduce, plus tests only or a negated fix).
  A reproduction request worded otherwise ("no need to fix", "not fixed") is not offered one; the command line's
  `--reproduce-only` and the `reproduction=True` API need no wording. The adjective "not correct" still offers one
  (one extra question).
- Only an option chosen at the start of the message suppresses the offer; elsewhere, `reproduce only` runs a
  standalone reproduction without the option, and any other reply routes the message as usual.
- A reproduction records expected and observed values only from a direct `assertEqual` with one literal side;
  otherwise only the assertion message is kept.
- When a characterization request fails to qualify and its only defect wording is "regression tests", its tests are
  approved and run before the fix bar applies. It still ends as an unverified fix and is not eligible for Accept.
- The field repair covers finding qualifications only and runs at most once per analysis call, within the call
  budget. A qualification's words can lead to one more cited read or an evidence request, never to eligibility.
- `deadline_seconds` is recorded only when the adapter reports its own deadline (the bundled subprocess adapter
  does); `stopped_by` comes from the adapter's typed category, never from its message.
- `items.HELD` (held turns such as "do not implement") reads straight and right-curly apostrophes only; it predates
  this branch and is unchanged.

### Not verified here

- Nothing ran in Studio, against a real model, or with the private runner. Whether real models produce reports
  that need the field repair, and whether the private adapter reports `deadline_seconds`, are unknown.
- How the offer question and the `reproduce only` reply read to operators in the dashboard is unknown.
- The dashboard was exercised through Streamlit AppTest on Python 3.9, not in a rendered browser.

## Required UI evidence at Accept

Parent `4b31c746d2ec75a253bb82cec71c10e288b79ea4` contains the runtime from
`7b921132a2f7423768bf4593c1078ce9fed63bff`. This change supersedes the
milestone 4 rule that allowed a manual Preview checklist through Accept.

Before the change, six new tests produced nine failures in 20.663 seconds.
With both feature and refactor wording the engine offered Accept for a skipped
UI check with a missing declared fixture (A), extra test data that prevented a
paired run (B), or changed project fixture data (C). Each was recorded as
`unobserved`. A revision of B and a test that passed without reporting a display
were also eligible. The dashboard offered “Review and accept…” for B.

After the change, **87 focused tests passed in 127.850 seconds with zero skips**
on Python 3.9.25, Git 2.25.1 first on PATH, isolated HOME and Streamlit 1.50.0.

- All six A/B/C scenarios kept their diagnostic and checklist, withheld a preview
  ID and refused the exact commit. The original target and files stayed intact.
  A second filter's observed result and passing requested calls could not clear
  a missing comparison. A revision carried the requirement. Older record shapes
  simulated by removing the saved checklists still blocked without a record write.
- Streamlit AppTest showed the checklist under Decision and Proof and directed
  the operator to a new request from the target with the same fixture and a
  working UI check. A valid paired display reached final Accept. Approving a
  protected expectation still required a separate acceptance decision.
- Checks used disposable repositories, scripted models and the project's fictional
  browser. The full suite, hosted Studio, a live browser driver and real models
  were outside this focused run.

```sh
PYTHONPATH=tests python -m unittest -v \
  test_ui_observations test_acceptance \
  test_protected_expectations.Approval test_protected_expectations.ApprovedChange \
  test_protected_expectations.Dashboard \
  test_dashboard_app.DashboardAppTests.test_options_follow_up_and_acceptance_through_the_dialog \
  test_dashboard_app.DashboardAppTests.test_moved_target_blocks_acceptance_with_an_explanation
```

## Skipped UI observations block Accept

Tested commit `7b921132a2f7423768bf4593c1078ce9fed63bff` on
`review/rockflow-protected-expectations`, based on reviewed tip
`960e52f2cefca79fcf2c1d3006962896f36d4337`. This supersedes the manual
Preview acceptance rule recorded for milestone 4 below.

The first four tests failed against the reviewed code with the updated
assertions. The engine allowed all three candidates and the dashboard offered
“Review and accept…”. On the tested commit, **7 passed, 0 failed, 0 errors,
0 skipped** in 19.164 seconds (Python 3.12.14, Git 2.56.1, Streamlit 1.50.0).

- The dashboard kept all three checklist steps visible in Decision and Proof
  without an Accept action. The target commit and files stayed unchanged.
- The engine withheld the preview ID and refused direct acceptance of the
  exact commit, including a revision carrying the skipped check. Passing
  requested examples also left acceptance blocked.
- A displayed result that failed on the original and passed on the candidate
  reached normal Accept through the engine and dashboard. The protected
  expectation still required explicit approval and a separate final Accept.

```sh
PYTHONPATH=tests python -m unittest -v \
  test_ui_observations.ManualPreview.test_a_check_that_cannot_run_here_leaves_a_manual_checklist_and_no_proof \
  test_ui_observations.ManualPreview.test_a_revision_of_the_candidate_still_carries_the_manual_check \
  test_ui_observations.BesideRequestedExamples.test_a_skipped_declared_check_leaves_its_checklist_beside_the_observed_examples \
  test_ui_observations.Dashboard.test_the_manual_checklist_stays_visible_but_accept_is_unavailable \
  test_ui_observations.DisplayedResult.test_the_filter_fix_is_demonstrated_by_what_the_page_displays \
  test_ui_observations.Dashboard.test_the_observed_result_can_be_accepted \
  test_protected_expectations.Dashboard.test_the_edit_is_approved_and_accepted_from_the_dashboard
```

Only these focused checks ran. They used scripted models, disposable Git
repositories, the fixture's stand-in browser and Streamlit AppTest. No Studio,
live driver, full suite or Python 3.9 / Git 2.25.1 run.

## Protected expectations, decision blockers, continuing in place, one UI observation and temporary model failures

**READY FOR INDEPENDENT REVIEW.** Base `fa5e834d63339555ceaac17e2112a7c6bc054390` (`review/rockflow-request-scope`, the Studio-piloted commit). Branch `review/rockflow-protected-expectations`. Tested code commit `f8348a7523b622d06e5fa8eda6f23d94ce4ba5ae`, from a clean export; the commit that adds this section changes only this file. Every project and fixture is fictional: a nursery label formatter, an orchard work board, two pigment parsers. Model replies are scripted. Git, the unittest runs on the local runner, approvals and acceptance are real and stay in temporary directories. Nothing here ran in Studio or against a real model.

### What shipped

| Milestone | Commits | Behavior | Tests |
| --- | --- | --- | --- |
| 1. Approve an intentional edit to a protected test expectation | `6fddd23` (reproduction), `6927141`, `ccdc2e4`, `bdcd18d`, `7a9b4c7` | A direct request for a new expected value that a protected assertion pins stops as `needs_input` with the one edit shown (path, test, line, old, new). The operator approves that exact edit on that exact tree before anything runs. The original suite runs unchanged first; the revised assertion must fail on the original and pass on the candidate. The approval is bound to project, base, tree and check configuration and is checked again at Accept. | `tests/test_protected_expectations.py`, 41 tests. `Dashboard.test_the_edit_is_approved_and_accepted_from_the_dashboard` drives the Streamlit app from the request through approval, review and the final Accept on a disposable project. |
| 2. Stop retrying blockers that need a decision | `f02baa8` | A stop that another model attempt cannot resolve is recorded as `blocker` (`kind`, `code`, `reason`, `action`) and is not retried. An identical failure is not repeated. The candidate is kept as staged. | `DecisionsAreNotRetried`, `UnchangedFailures`, `WithoutTheEdit`, `UnsupportedEdits` in the same module; two updated cases in `tests/test_workflow.py`. |
| 3. Resume blocked candidates without rebuilding | `810bd54`, `f24b213`, `ae333bc`, `fca3d68`, `0aac286` | `continue` goes on in the same run, checkout and tree. A passing check result is reused only for the identical tree and check; review calls are never reused. A candidate changed by hand, or a target that moved, keeps no approval or result. An unstaged checkout is refused unless the engine itself stopped while writing it (an edit, or the restore of a recorded candidate). `abandon` and `revise: <request>` end a stopped candidate without a target write. | `tests/test_resume_blocked.py`, 31 tests. |
| 4. Verify one fixture-dependent UI behavior | `c8a8e94`, `f24b213`, `fca3d68`, `0aac286`, `f8348a7` | A test module declares one UI observation (fixture, control, action, expected displayed result). The same command runs on the original, with the candidate's test, and on the candidate, with the same fixture. The proof is what the page displayed, never source text. A wrong result, an import or setup failure, a missing control, an unobserved check and a skipped check each have their own status. **Superseded acceptance rule.** A required UI check without valid evidence now blocks Accept. The manual Preview checklist remains available for inspection. | `tests/test_ui_observations.py`, 39 tests: selecting the Team filter on the fictional Breakdown view changes the rows and the count shown. |
| 5. Recover from clearly temporary model failures | `7eb3647`, `fca3d68` | Only a failure the adapter reports as temporary (a timeout, or HTTP 408, 502, 503 or 504 without a named provider error) is retried, within the existing bound (one retry by default, two at most), and only the failed call. Authentication, permission, validation, unknown process failures, rate limits and cancellation are not retried. Each attempt and the final cause are in Run Diagnostics as typed facts, without provider text. | `tests/test_transient_recovery.py`, 13 tests (recovery, exhaustion, not retried, adapter contract, waiting status); the HTTP 504 and HTTP 500 cases in `tests/test_model_diagnostics.py`. |

Review: separate agents reviewed milestones 1 and 2, then 3 and 4, then 5, then each fix commit in turn. A second agent had to reproduce a finding before it was acted on. `ccdc2e4`, `bdcd18d`, `7a9b4c7`, `f24b213`, `ae333bc`, `fca3d68`, `0aac286` and `f8348a7` fix what was confirmed. The last commit, `f8348a7`, was checked the same way and nothing of high or medium severity was found: the stored proof, the events and Accept are the same as on `0aac286`, except that the review context is smaller.

Fail before, pass after, each with the tests as then written: on the source of `5655f8f`, 7 resume and 11 UI tests fail; on `ae333bc`, 7 resume, 3 UI and 2 temporary-failure tests; on `fca3d68`, the 5 restore and carry tests and the 3 long-report tests (the message of `0aac286` says six; five is right); on `0aac286`, the nine-check review test. All pass on the tested commit. Fourteen mutations of the rules fixed in `fca3d68` and `0aac286`, run in a private copy, each fail at least one of the new tests.

### Commands and results

| Command | Environment | Result |
| --- | --- | --- |
| `python -m unittest discover -s tests` | Python 3.13.18, Streamlit 1.50.0, Git 2.43.0 | 1012 tests in 543 s, OK, 1 skipped |
| `python -m unittest discover -s tests` | Python 3.9.25, Streamlit 1.50.0, Git 2.25.1 first on `PATH`, isolated `HOME` | 1012 tests in 778 s, OK, none skipped |
| `python -m unittest discover -s tests -p "test_protected_expectations.py"` | both | 41 tests, OK |
| `python -m unittest discover -s tests -p "test_resume_blocked.py"` | both | 31 tests, OK |
| `python -m unittest discover -s tests -p "test_ui_observations.py"` | both | 39 tests, OK |
| `python -m unittest discover -s tests -p "test_transient_recovery.py"` | both | 13 tests, OK |
| `python -m rockflow demo`, `python -m rockflow demo --weekly`, `python -m example.conversations.demo`, `./offline_smoke.sh --check`, `./offline_smoke.sh` | Python 3.13.18 | Exit 2, 2, 2, 0 and 1, with the same closing messages as on the base commit: the demo projects stop at the approval question or for a missing before-and-after case there too. Not a regression, and not a passing demonstration. |

The full suite never failed. It was run again after each fix a review confirmed: on `7eb3647` (971 tests), `f24b213` (991), `fca3d68` (1001), `0aac286` (1010) and the tested commit, each time on both environments. The one skip is `setuptools` missing from a fresh virtual environment on Python 3.13.

### Limits

- A protected expectation approval covers one assertion comparing a call with a plain string literal, in a directly typed request, on the local runner with no setup of its own.
- An original suite run that did not complete (a timeout, a runner that never started) is no longer the decision blocker `proof_unavailable`; it stops as a verification failure that `continue` runs again.
- A moved target is rebuilt in place only for a directly typed request. Review calls and failing or observed check results are never reused. A run that stopped before it staged a candidate of its own restarts from its pinned base; if the target moved meanwhile, Accept refuses it as moved, as before.
- The UI example is one synthetic view driven by the project's own stand-in for a browser. The displayed value is the one the project's test reports, within fixed bounds (500 items, 4000 characters a text, 20000 characters a report); RockFlow checks that the same command, the same fixture and a failing-then-passing run stand behind it. The reviewer is given the first 600 characters of a longer value.
- **Superseded milestone 4 rule.** This version allowed Accept after mandatory checks and review with a skipped UI check and a `manual_preview` checklist. The required UI evidence gate above now blocks that path, including skipped checks recorded as `unobserved` and inherited checks on revisions.
- Temporary failures: waits are fixed at 2 and 5 seconds and a provider's `retry_after` is not used for them. Rate limits keep their existing wait-until behavior and are not retried automatically.

### Not verified here

- Nothing ran in the hosted Studio environment or against a real model, runner wrapper or provider. Which HTTP statuses and transport errors the private runner really reports, and whether its exit codes and `last_call` fields match the documented contract, are unknown.
- No real browser or UI driver was used. Whether a real project's UI test can report its displayed result through the one-line protocol under its own runner is unknown.
- The dashboard was exercised through Streamlit AppTest, not in a rendered browser.
- Continuing after a real process restart, a full disk or a failing Git on the integration host, with its Git 2.25.1 and file system, was covered only by scripted failures.

## Project scope confirmation for explicit string examples

Compared with public parent `0cb50a793fa52ec89419fe1de56e5ff6231acdda`, tree `c4e7f6864cf9dcd0b5df9cd85c1869476dfe6e4a`. A fresh fictional project had two tracked parsers, a mandatory visible unittest discovery check, the built-in local runner and no registered case file. The intake, plan, implementation and independent review roles used a scripted model. Git, the checks, the measured calls and the Streamlit dashboard ran locally.

| Chromium journey | Execution approvals | Observed result |
| --- | ---: | --- |
| Parent, answer that the two modules belong to this project | 1 | Both named assertions failed on original and passed on candidate. Review passed. The observation plan contained no requested calls. Accept was unavailable. |
| Successor, choose **Use these exact examples in this project** after the same question | 1 | The Accept dialog showed `slate.tidy("  Fern  ")` returning `"  fern  "` then `"fern"`, and `amber.tidy("  Moss  ")` returning `"  moss  "` then `"moss"`. Review passed. |
| Successor, answer “Only change the first parser” | 0 | RockFlow asked for a complete revised request before candidate execution. Accept was unavailable. |

Each browser run ended on its original target commit with a clean checkout. The successful comparison used original source plus the proposed assertions at tree `b4502cbe6f74ed9d4285a933f71b82422f470b27` and candidate tree `3e71defa0227a3d037913d1ccc8882022a7a0391`. The two named tests were `Tidy.test_fern` and `Tidy.test_moss`. The scope choice records what to verify. Exact-tree execution approval authorizes the comparison. Accept remains a separate decision.

Streamlit AppTest also exercised a request with no question. Lifecycle tests covered altered inputs, outputs, callable and project scope, ambiguous text, a later product clarification, stale choices and a changed or removed confirmation at acceptance. The registered workflow kept its own evidence rules, including the stop for a legacy harness with unknown assertion scope. Prior-analysis and prior-change evidence stays on its existing path.

Python 3.9.25, Git 2.25.1, Streamlit 1.50.0 and Chromium 138.0.7204.0. The focused requested-check, named-registration and workflow suites passed all 104 tests in 191.936 seconds. The complete discovery run passed all 888 tests in 895.538 seconds. Both runs had zero skips. Each suite used an isolated home. The completed full run disabled Streamlit public-IP discovery and denied off-host connections in the test interpreter. The standard demo and conversation replay paused for execution approval, and the weekly demo stopped for missing paired evidence, with exit 2 on both revisions. The hosted dashboard, private runners and live models were outside this verification.

## Direct requests with measured string examples

The parent is `a20dd5d1d010ce07a94e9160bd8dbfc03f0b17f9`, with tree `3a14f20e360198148aa065955ab13191a288749d`, verified against the public repository. All fixtures were invented for this comparison. The two parser modules shared a function name. The project had a mandatory visible unittest discovery check and no regression registration.

| Requested call | Original returned | Candidate returned | Expected |
| --- | --- | --- | --- |
| `copper.parse("  Lime  ")` | `"  lime  "` | `"lime"` | `"lime"` |
| `indigo.parse("  Plum  ")` | `"  plum  "` | `"plum"` | `"plum"` |

On the parent, both named assertions failed on the original and passed on the candidate. The scripted independent review passed. RockFlow blocked Accept and directed the user to regression setup. The parent did not record standalone return values. On the successor, the table contains actual runtime observations from the paired configured comparisons. One approval of the exact candidate authorized both comparisons. Only the complete pair qualified for Accept after the review. A missing second assertion retained the first measurement in the run record and named the uncovered call in chat. Neither browser journey accepted the change or moved the target.

The tests also exercised an existing failing owner assertion, a bounded automatic request for missing tests, unrelated and sibling calls, mismatched inputs and expected returns, original passes, errors and skips, input or fixture changes, module setup, import rebinding, absent adapter capability, a blocked independent review, stale approval and receipts, and dirty or advanced targets. An older approval that covered only test outcomes prompted for the measured comparison before any observer ran. Registered example, named assertion and owner-proof checks were included.

One fresh engine run compared original source plus the exact proposed tests in tree `97f46f58c59ade49172a621407b9dc52ce39ca9c` against approved candidate tree `bba1732e1b117d660a6474a5ccc160713b9ffc3f`. The paired discovery ran two tests on each side, with exits 1 and 0. The complete candidate check ran three passing tests. The separate review returned `pass`.

A clean export of Git tree `3bd54f1d47544ee87d1e0586984feae0825b58d9` ran on Python 3.9.25, Git 2.25.1 and Streamlit 1.50.0 with an isolated home and loopback-only networking. All 882 discovered tests passed across five groups (120, 164, 203, 169 and 226). The separate focused run passed all 32 tests, including the 27 new cases and five existing proof checks. Both runs had zero skips. Streamlit AppTest exercised the real dashboard. Chromium separately entered the two requests through chat, approved each exact candidate once and verified the complete Accept dialog or the specific missing-call message. Only this verification record was added after the export.

The standard and conversation demos paused for execution approval (exit 2). The weekly demo (exit 2) and offline smoke workflow (exit 1) stopped when their configured checks could not provide paired evidence. The same four commands reached the same gates on the pinned parent. The offline smoke prerequisite check passed.

The new path covers complete requests for explicit single-string calls and self-contained string returns using the built-in local runner and ordinary mandatory visible unittest discovery. It does not attest to other inputs or general application correctness. Fixture-dependent behavior and custom runners need an appropriate project-owned evidence path. Hosted Studio, private runners and live model behavior were not exercised.

## Unchanged deep code beside a registered named fix

Parent `90258597763d7ce34cd8145f93c9f73070b56816`. A registered named assertion that failed before and passed after was blocked as “Unverified: initiatives/status.py” when the changed source module also held an unchanged function with a 60-branch `elif` chain. Chains of 5, 20 and 40 branches reached Ready. The account of changed operations compared every top-level statement structurally under the inspection depth limit, so unchanged deep code failed the whole file. It now compares unchanged statements, decorators included, by their exact source text. Only statements whose text differs are compared structurally under the unchanged limit, and they still fail closed.

| Case | Parent | This change |
| --- | --- | --- |
| Covered status fix beside an unchanged 60-branch function and class method | Blocked | Ready, “Named assertion demonstrated”, target unchanged |
| The same fix plus an uncovered edit inside the deep function, the deep method, or a new decorator on it | Blocked | Blocked, edit present in the candidate tree |
| The same fix beside 8,000 unchanged top-level statements | Ready | Ready |

The full offline suite ran on Python 3.9.25, Git 2.25.1 and Streamlit 1.50.0. All 855 tests passed with 2 skips, both for a venv without the `wheel` distribution. `python -m rockflow demo`, `python -m rockflow demo --weekly` and `python -m example.conversations.demo` each exited 2. The dashboard showed **Review and accept…** for the 60-branch case; Accept was not pressed. Hosted Studio, private adapters and live models were outside this check.

## Standalone input and result evidence

Parent `7a42ef01dcdc73028313386fbb3e0577ffd58062`, tree `ea5ec48c5046c0c9e48cbecbb334e0de9c4fd8e0`. Fresh synthetic projects used the Streamlit dashboard through its chat composer, its exact-tree execution approval button, and real local Git and unittest. Model replies were scripted. External networking and credentials were unavailable to the runs.

| Case | Published parent | Local successor |
| --- | --- | --- |
| The last entry of a 158-character expected list is a duplicate | Unwrapped comparison. Selecting it made the candidate Ready. | The named test transition is recorded. The mandatory fix stops. |
| The callable mutates the same rows used as its expected result | The selectable card showed the pre-call title `Old`. Selecting it made the candidate Ready. | No standalone value is attributed to the call. The fix stops. |
| A unittest setup flag changes the result | The card omitted setup and credited the displayed bare call. | The fix stops. The same evidence requirement applies with or without “Since the new release” in the report. |
| A later import binds the test name to a different lookup | The card named the first binding. Selecting it made the candidate Ready. | The test outcome stands. RockFlow makes no claim about which standalone callable returned those values. |
| A helper contains the assertion | — | The stop identifies the recorded assertion and the missing standalone observation. A missing snapshot traceback has a separate adapter diagnostic. |
| The registered native harness checks the record count after editing `ROW-1` | Registered comparison Ready. | One execution approval. Accept shows the complete wrapped literal input and expected count `1`, the named test, both trees, and the count-only scope. The operator stopped before final acceptance. |

The ordinary runner returns unittest outcomes and failure locations. Its success output contains no independent observation of a standalone callable's arguments, setup and result. The dashboard therefore offers project-owned regression setup when mandatory proof is missing. Typed Continue preserves the original conversation and cannot rerun the same terminal observation. Historical source-derived confirmations cannot authorize acceptance. A feature remains eligible under its existing policy with unconfirmed request coverage.

The working comparison uses the already approved native harness, including its actual runtime evaluation and equality check. Only the byte-recognized visible harness gets the literal comparison display. Other registered named checks retain their existing assertion-level evidence. The synthetic projects' target heads stayed at their starting revisions. Hosted Studio, private adapters and live models were outside this check.

Chromium 131 also rendered the registered comparison in the real Accept dialog at a 640-pixel viewport. The visible code element used `pre-wrap` and its content and client widths both measured 563 pixels. The parent separately reproduced the registered-module regression on a 17,000-entry literal lookup table. The same named check passed under the successor. Model-selection and acceptance-mechanics fixtures that need a reviewable feature now explicitly request one. Recovery tests that need a proven bug fix use a real project-owned check.

The final offline suite ran all 45 test modules on Python 3.9.25, Git 2.25.1 and Streamlit 1.50.0. All 851 tests passed with zero skips, including 120 dashboard tests and 101 tests across the named-proof, proof-of-fix, classification, verification-workflow and native setup modules. Both real Streamlit launcher checks passed with namespace loopback. This change adds no runner dependency.

## Explicit expected outcomes for unregistered fixes

Parent `bf5266e0aaa79072246b5eebb5c1bc905d9dcde0`, tree `ba2bd18b701377c969b1b1f95cffd2237112b14e`. For “Filtering by AT_RISK returns no titles. Fix it.” the parent credited the unrelated non-count edit-title assertion in both owner and newly added tests, and blocked the relevant status assertion. These outcomes were reproduced with real Git and unittest in a synthetic project.

| Synthetic case | Observed decision |
| --- | --- |
| Existing or new assertion that edits a title, a sibling formatter, a common-word function, or a different numeric boundary | The pair is recorded. No bug-fix acceptance is available without the operator identifying the intended example. |
| Reworded request and a direct status comparison on uppercase input | The operator chooses the tested example. The confirmation shows the check, case, complete input, expected titles, fixture declaration and paired revision identities. A local variable used in the comparison is resolved. |
| Strip-only behavior, a mixed table where uppercase still expects an empty list, or an input computed by another project operation | A whitespace example is displayed with its whitespace intact. The mixed table and composed input supply no selectable example. A change to a docstring supplies no causal evidence. |
| Feature wording with an unrelated passing comparison | Normal feature acceptance remains available under the existing policy. The dialog reports observed change and unconfirmed request coverage. |
| Earlier Ready record with ambiguous proof | The acceptance and revision checks refuse it. The dashboard offers to recheck an ordinary direct request. Already recorded acceptance remains historical evidence. |
| The operator describes a different input and result | The same conversation retains its request, replans within scope, asks for fresh execution approval on the changed tree and offers the newly observed comparison. |

Ordinary attribution uses a bounded source reader for direct, complete unittest comparisons. It does not read natural-language tokens to award proof. The runner supplies the per-test failure and pass. The displayed input, fixture declaration and expected value come from the pinned assertion source. Tracing runtime objects and identifying the changed line that caused the result are outside this comparison. The operator identifies what the example means for their request. An example confirms only that comparison, including for a function that delegates to a helper. Computed inputs, unresolvable fixtures, mixed subtest outcomes and excessively large assertions can leave the fix pending. For unavailable snapshot-local traceback locations the run identifies the runner integration blocker. No setup or permission to run a different runner is implied.

Claude's handoff `662a6c4ce6180b22599b257bab02aee0355152d9` was inspected in a separate checkout. The 32 ordinary app scenarios ran in credential-free scratch homes with no external network route. At the kit's stopping point, before any new example confirmation, 26 awaited operator input, three blocked, and three were Ready. The Ready cases were a feature with unconfirmed coverage and the two supported registered cases. The four registered cases matched the recorded decisions. Every target HEAD stayed at its starting commit. Both oversized handoff inputs were inspected as text and rejected by the parser bound; their test code was not executed. The probe scripts are outside this candidate.

Chromium 131 exercised separate execution approval, expected-example confirmation and the unopened Full diff in the actual Accept dialog. It also showed the unrelated comparison waiting, the feature's neutral evidence, and the stale record's recovery action. The browser operator stopped before final acceptance. A separate synthetic test exercised a correction and renewed approval. All model replies were scripted. Hosted Studio, company data, a private runner and a hosted model were outside verification.

On Python 3.9.25, Git 2.25.1 and Streamlit 1.50.0, the final full run passed all 847 discovered tests across six groups with zero skips. The separate focused run passed all 114 tests with zero skips. Both used disposable homes and a loopback-only network. The direct and chat demos stopped for exact-candidate execution approval. The weekly demo stopped for missing paired evidence. All three demos returned 2 as expected.

## Unregistered assertion scope in the Accept dialog

Compared with public parent `f7f7415dae3ee266c5440a3cd0fe2a6595a8544b` (tree `431ad813d8defa01903074fec951565e3e4e20ef`). The synthetic request was “The status filter is wrong for uppercase input.” Each candidate changed both `status_view` and `edit_title`. Each of the four assertions below failed on the original source and passed on the approved candidate.

| Assertion used as evidence | Parent | Local successor |
| --- | --- | --- |
| Existing owner test counts records after an edit | Ready | Blocked. The observed count leaves `status_view` unverified. |
| Newly proposed test counts records after an edit | Ready | Blocked for the same reason. |
| Existing owner test checks the records returned for uppercase status | Ready with only a test count in confirmation | Ready. Confirmation credits `test_owner_result.MixedStatus.test_result`. |
| Newly proposed test checks the same status result | Ready with only a test count in confirmation | Ready. Confirmation credits `tests/test_status_result.py::MixedStatus.test_result`. |

On the parent, the four targeted checks reproduced both false approvals and both missing credits. On the successor, Chromium 131 opened each pending conversation prepared through the workspace API. The browser approved the exact candidate and the real local runner performed the paired checks. Both blocked conversations asked for a named assertion on the requested operation and offered no acceptance action. Both positive confirmation dialogs displayed `initiatives/status.py::status_view` and the observed comparison of `status_view(PORTFOLIO, 'AT_RISK')` with `['Billing migration', 'Search relevance']` before opening Full diff. They identified `edit_title` as outside those assertions. The browser stopped before accepting, and each target branch still pointed at its original commit. A separate Streamlit AppTest entered the positive request through the chat composer.

Unregistered bug-fix credit uses the failing traceback, test identity, inspected assertion and changed operation in the pinned source and candidate. A test name alone supplies no credit. The record retains the raw paired results even when the request cannot be attributed. The previous passing-on-both test still cannot borrow an owner failure. Attribution supports a bounded set of direct Python unittest assertions. Indirect helpers, opaque expressions and ambiguous request wording can leave a genuine fix unverified. The evidence shows the recorded inputs and comparison. General behavioral coverage, hosted models, private runners, shared Studio storage and interrupted acceptance were outside this local verification.

On Linux with Python 3.9.25, Git 2.25.1 and Streamlit 1.50.0, all 839 discovered tests passed across six groups. The separate focused run passed all 91 proof, model-selection, recovery and compatibility tests. Both runs reported zero skips. The direct demo and conversation replay stopped at exact-candidate execution approval. The weekly demo stopped for missing eligible evidence. Each returned 2. All model responses in these checks were scripted.

## Unregistered status-filter proof

The successor starts at public commit `98c403376db5ae12366e74cf861e4f2f0a58c07d` (tree `9c72cd3401a9b9f9e2d1d45060208bb4c247d39e`). A synthetic unregistered tracker had a mandatory unittest check and a protected owner assertion about record count after editing. Each candidate changed the status filter and incidentally fixed editing. The owner assertion failed on the original and passed on both candidates. Only the proposed status test differed.

| Status test on original → candidate | Earlier `ef3dd8a` | Published `98c4033` | Local successor |
| --- | --- | --- | --- |
| Unknown status returns an empty list, pass → pass | Blocked | Ready on the unrelated owner assertion | Blocked. The status test is recorded as passing on both. |
| Uppercase status returns the expected records, fail → pass | Ready, status test credited | Ready, status and owner tests credited | Ready, only the status test credited. |

The same conversation fixture, exact-candidate execution approval, local Git and real unittest discovery exercised all three revisions. In the successor the full suite still records the owner assertion's outcome. For an unregistered project with changed test cases, only the changed-test comparison contributes fix proof. Registered named and owner assertions continue through the existing relevance check.

On Linux with Python 3.9.25, Git 2.25.1 and Streamlit 1.50.0, all 833 discovered tests passed across six groups, and a separate run of 114 focused proof, registration, activation recovery, setup and workflow tests passed. Both runs reported zero skips. Test homes were isolated and local commits used disabled signing. Streamlit AppTest recorded the paired outcomes above. In Chromium 131, the real dashboard showed “Fix unverified” for the passing-on-both test and offered “Review and accept…” for the failing-then-passing test after exact-candidate execution approval. Both browser runs used a scripted model and real local checks.

Independent retest: run `test_unregistered_fix_needs_its_changed_status_test_to_fail_first` in `tests/test_named_registration.py` and inspect both the full check inventory and the proof. The two candidates leave the target branch at its starting commit. The direct CLI demo stopped at execution approval and the weekly demo stopped for missing eligible evidence; both returned 2.

At that revision, separate findings remained open: owner-only proof relevance when an unregistered project has no new or changed test, the feature headline, false blocks from request matching, and recovery after an interrupted Accept. Shared or hosted Studio storage, the private runner and a hosted model were outside this local check.

## Named-test proof and activation signals

Compared with `ef3dd8a53c6a549613832a401104632e23000f3d` on Python 3.9.25, Git 2.25.1 (local files transport), Streamlit 1.50.0 and Linux. The tests use synthetic projects, scripted model replies, disposable Git repositories and actual unittest discovery.

| Scenario | On the parent | On this change |
| --- | --- | --- |
| Add an in-scope status assertion alongside an active edit-example registration | Narrowed run demanded the unrelated passing `baseline_example`. | The full suite collects the literal examples. The narrowed module supplies its own named assertion failure on the original and pass on the candidate. The same comparison works for a changed test in an explicitly editable optional suite. |
| Fix a protected owner assertion while the registered examples pass | The original owner failure and candidate pass appeared in the inventories but were omitted from proof. | The owner comparison survives independently, including when a literal example also changes from failure to pass. Existing protected methods remain protected against editing. |
| Ask for a status fix and present only edit-count evidence | Plain-language and duplicate reports could reach ready. Adding a passing incidental test or a second check did not establish relevance. | The status operation stays unverified. Count-only proof cannot establish that a title persisted. Recognizable registered or legacy tests report only the observed assertion. |
| Request a feature or a behavior-preserving refactor | The feature confirmation omitted the coverage gap. A changed refactor example could display blue. | The actual Chromium 131 confirmation on the synthetic feature showed five tests passed, edit count observed, persistence unverified and `status_view` unverified. The target remained unchanged. A changed refactor displays the orange warning. |
| Signal the helper on separate fresh Git checkouts | TERM and HUP each left all three guards; Git commit returned 128. INT released the guards and Git commit succeeded. | TERM, HUP and INT each released the helper's own guards and a real Git commit succeeded. During the settings transaction the helper holds the pin until its owner closes the pipe. |
| Interrupt activation or lose ownership | Parent exit and ambiguous guards had distinct recovery requirements. | Tests terminate the real activation parent before and after saving. A killed guardian or replacement lock stays untouched. Post-write cleanup failure reports saved settings, and a mismatched accepted index or busy checkout suppresses a healthy receipt. |

All 832 discovered tests passed in six isolated groups on the compatibility stack above. The expanded focused run passed all 46 tests, including the native app, notebook, long-output and activation recovery cases. Neither run reported skips. The command-line change and conversation demos stopped for exact-candidate approval; the weekly demo stopped because its mandatory command supplied no eligible comparison. All three returned 2. They exercise those gates only.

Independent retest: use the synthetic cases in `tests/test_named_registration.py`, `tests/test_pilot_recovery.py` and the dashboard and notebook journeys in `tests/test_regression_setup.py`. Check a second configured suite and compare actual paired identities, then open the feature's Accept confirmation. Repeat TERM and HUP on fresh local checkouts, verify a real Git commit, and confirm a killed helper is reported busy with repository-owner guidance.

Unsupported or pending: arbitrary custom helper logic, complex assertions or opaque runner output can leave request coverage unknown. The code attributes observed inputs and assertions, not every consequence of a change. Shared operators, hosted models, the private adapter, Studio storage semantics and a hosted launch were not exercised. The wider setup freeze, stale chat, skipped setup anchor, superseded drafts and onboarding another operation remain outside this revision.


## Setup pilot hardening on the protected-example repair

Public, synthetic comparisons used parent `e6cfe8786759109a00d9d42c350e880f7694155f`, Python 3.9.25, Git 2.25.1 and Streamlit 1.50.0.

| Reproduction | Pinned parent | Follow-up |
| --- | --- | --- |
| Kill activation immediately before or after the settings write | HEAD, index and branch locks remained. A Git commit exited 128 in both cases. The post-write panel reported active. | With Chromium driving each local Streamlit app, the test killed its server at the write. Reopening offered activation before the write, or showed its receipt after the write. An ordinary Git commit succeeded in both checkouts. Foreign, replaced or orphaned lock ownership blocks activation. |
| Run the file-relative reader from an unrelated working directory | Original passed. Migrated reader and newly generated harness both failed to find their JSON. | Original and migrated readers passed the named case from that directory. The generated baseline passed there too. Migration retained the literal bytes and its exact scope. |
| Use an editing-count example to verify a status filter | The unrelated editing comparison earned a ready fix, including when the candidate changed both functions. A silently dropped edit also earned a demonstrated fix. | The status change stops before approval and names the uncovered operation. The dropped edit can still pass the count example, but the stored result and UI limit proof to the returned count; persistence remains unverified. |

All 811 discovered tests passed with zero skips in six batches. Chromium 131.0.6778.0 drove the real local dashboard. The positive browser journey used separate setup execution approval, file acceptance, registration activation and the ordinary candidate's exact-tree execution approval. Its registered example actually failed on the original and passed on the candidate. Older custom registrations retain named outcomes with unknown request coverage. The tests use scripted model replies. Hosted Studio, private runners and shared storage were outside this verification. Long-check UI responsiveness, stale chat after activation, broader unsupported-case guidance, skipped anchors and superseded drafts remain separate review items.

## Repairing a protected example registration

Starting from `3a74fccf18c1849d4c555adbe8ea555034972313`, both the app-file and notebook Streamlit AppTests exercised a fictional project with two existing examples under protected `tests/`. Analysis completed before repair. A separate fix request explained its missing evidence and offered no execution approval. The active project offered **Repair regression setup**.

The proposal contained exactly three changed paths: the removed old JSON, its byte-identical replacement in the project root, and the original harness with one pathname expression changed. The check command and protections were preserved. Exact-tree approval ran four methods on each revision. The two registered methods, ending in `test_stored_name` and `test_unknown_status`, passed in both complete inventories. Acceptance alone left the old registration in place. Activation updated the registration and granted the exact JSON destination in this fixture's read and write scopes. A later ordinary repair for the status label then recorded exit 1 on the original with the new example and exit 0 on the approved candidate.

All nine focused migration tests passed. They include an interrupted activation that resumes from the old registration without rerunning checks, a stale accepted revision that cannot activate, missing or local-only data, a destination collision, an ambiguous harness, uncollected cases, incomplete output and repeated setup. The 794-test compatibility suite passed in class-preserving batches on Python 3.9.25, Git 2.25.1 and Streamlit 1.50.0. The local startup checks used loopback. The CLI change and conversation demos stopped at execution approval and the weekly repair stopped for missing eligible comparison evidence. Models were scripted and all test data were synthetic. Hosted Studio and private runners were not exercised.

On `e6cfe8786759109a00d9d42c350e880f7694155f`, removing the optional `read` field from the synthetic repair registration produced an effective scope of `["*"]`, then `prepare_repair()` raised `KeyError: 'read'`. The app and notebook tests now verify that the proposal displays that default, the original configuration survives file acceptance, and activation preserves the omitted field. With explicit narrow scope, both previews include the exact destination and activation persists it. All 11 repair tests passed on Python 3.9.25, Git 2.25.1 and Streamlit 1.50.0.

## Native regression setup

The setup work starts from verification-workflow commit `23b9b62d3c6abb9277cc4baa4d52aae117a99fc8`. All 785 discovered tests passed across five class-preserving batches on Python 3.9.25, Git 2.25.1 and Streamlit 1.50.0, with zero skips. This includes the two local server-start checks using a loopback-only temporary Streamlit profile. One batch was repeated with its own temporary directory because a cleanup assertion in the first run saw an attachment from a simultaneous test. The final focused native setup and settings run passed all 38 tests, including all 13 setup tests. All projects, data and model responses were synthetic. The local Git operations, unittest discovery, candidate execution, acceptance, registration write and dashboard controls were real.

Both the app-file and notebook AppTests began with an unregistered fictional tracker. An existing-record edit should leave one record. Preparing setup displayed the chosen project operation, reviewed harness, literal input and proposed registration. No check ran during preparation. After exact-tree execution approval, the original suite passed three methods, including `test_edits.EditTests.test_existing_key`. The setup candidate passed four, including `test_rockflow_examples.ProjectExamples.test_baseline_example`. The target moved only after separate Git acceptance and the registration changed only after activation.

Both entry points then requested a repair for the uppercase form of the same record key. The appended case expected one record. On the original source plus that example the mandatory suite ran five tests and exited 1. The same named case passed on the approved source candidate, with five tests and exit 0. The repair was ready while the target still pointed at the accepted setup commit.

The service tests also cover an explicitly requested different literal and count, a clarification, proposing a check when none exists, reusing an exact tracked harness, refused file collisions and unsupported operations, replacement of a changed draft, wrong project or revision, a shared registration, empty or incomplete discovery, skipped and missing smoke methods, target ref locking, and retrying a settings write after acceptance. The settings suite checks that normal CLI registration directories and unregister history keep their existing file layout.

The direct CLI demo and conversation replay stopped at their execution-approval gates. The weekly demo confirmed its synthetic baseline failure twice and stopped because the proposed repair lacked a supported comparison. Hosted Studio, production models and private command adapters were outside this run.

## Verification workflow audit

Two fictional apps (`tests/workflow_apps.py`): a Metrics board whose team filter ignores lowercase input, and an Initiatives tracker whose status view is empty for the label people see. `python tests/workflow_audit.py` drives both through the public dashboard and prints every human step and what the page shows. Model replies were scripted. Git, discovery, both check runs and the target ref update were real and ran on the public local runner. The page was a Streamlit AppTest, plus one real-browser pass noted below. No live model, hosted Studio or private adapter was involved.

Audit of `820a03a86571ddfbe9c0ed92890c768dc16a69c1` before any change, and the same script afterwards:

| Scenario | Human steps and outcome on `820a03a` | After this change |
| --- | --- | --- |
| Direct fix request, example file registered | Request, one execution approval, three acceptance clicks. Original with the example exited 1, candidate exited 0 | Same steps. The approval card now states the recorded example and what the run will show |
| Selected recommendation, example file registered | Question, select option 1, one execution approval. Ready | Same steps, same statement on the card |
| Selected recommendation whose files omit the example file | Blocked after planning with a message addressed to a test author | Blocked at the same point. The message names the file and the two ways forward. Candidate scope is unchanged |
| Fix request, no example file registered | Nothing shown beforehand. Blocked after planning with "Include a collected unittest case". Continue was offered and reached the same stop | The empty conversation names what is missing before anything is typed. The stop repeats it, says no approval was asked and offers no Continue |
| Feature-worded request, no example file registered | One execution approval with no notice. Ready with "New behavior not demonstrated" | The approval card warns, before the click, that no case can fail before and pass after, and why. Outcome unchanged |
| Feature-worded request, example file registered | No example assembled. Ready with "New behavior not demonstrated" | RockFlow asks the model once for an example. Original with it exited 1, candidate exited 0. Ready with "New behavior demonstrated" |
| First candidate wrong, corrected | Two execution approvals. The second card was identical to the first | Two approvals. The second card names the replaced tree and the check and example that did not pass |
| Change never fixes the defect | Two approvals, then "Correction limit reached" with no failure named | Two approvals. The stop names the check, its exit code and the example. Still blocked |
| Unclear request | One question, one answer, one execution approval. Ready | Unchanged |
| Text typed at the approval | Refused with "confirm the exact tree shown in the question" | Refused. The message says the candidate is waiting, nothing can be added, and how to ask for something else |
| Approved check passes, independent review blocks once | Two execution approvals | Unchanged |
| Recorded example never failed on the original | Blocked as an unverified fix | Unchanged |

Properties that held before and still hold, each asserted in `tests/test_verification_workflow.py`: the same example fails on the original and passes on the candidate; an unverified fix stays blocked; a changed candidate needs a new approval and the earlier tree is not runnable; the target is unchanged until the separate acceptance; typed text never approves.

The same 33 tests on a clean export of `820a03a`: 2 passed (the unverified-fix invariant and the source-only runner pair) and 31 did not. Those 31 include assertion failures on displayed text and errors where the record or the setup query does not exist there; the transcripts above are the behavioral before and after.

A real-browser pass (Chromium through Playwright against `python -m rockflow.dashboard --home` on the same synthetic homes) showed the setup note before any request, the evidence statement above the approval button, one approval leading to "Fix demonstrated", and the missing-setup stop with no approval button. It covered the direct request with and without an example file, not every scenario.

Results for commit `8fb0bbd`, each from a clean export. Python 3.9.25, Git 2.25.1 (isolated `HOME`) and Streamlit 1.50.0: 772 tests passed, none skipped. Python 3.13.18, Git 2.43.0 and Streamlit 1.50.0: 772 ran, 769 passed and 3 skipped; the three are packaging tests in `test_usability` that need `wheel` or `setuptools` in the interpreter. No failures or errors in either run. The unchanged base `820a03a` ran 739 tests, all passing, in the first environment. On Python 3.9.25 with Git 2.25.1 the standard demo, the weekly demo and the conversation replay exited 2, `./offline_smoke.sh --check` exited 0 and `./offline_smoke.sh` exited 1, the same codes as on `820a03a`: they pause at the exact-candidate approval or block for want of a paired comparison, and now say which.

Not changed here, and left as decisions: running the independent review before the execution approval (it would remove the second approval when a review blocks, at the cost of reviewing unexecuted code); allowing a registered example file to join a selected option's files; whether a feature-worded change may be ready without a demonstrated case; treating text typed at an approval as a revision. A missing-setup stop still spends one plan and one implementation call before it is reached.

Unverified: live model behavior for every step above, including whether a live model supplies a usable example when asked; hosted Studio; any private adapter or isolated job runner. `STUDIO_PILOT.md` describes what an unattended source check would need and the smallest proof.

## Source-change dashboard pilot

The public app-file and notebook-entry Streamlit AppTests used a fictional catalogue. A source-only change with no eligible comparison stopped before execution approval. With a registered harness, the model revised its initial source-only plan once to add a literal example. The dashboard requested one execution approval for the resulting tree. The original source with that example exited 1 and the approved candidate exited 0. The original target head stayed pinned until the separate acceptance action. Git, both check runs and the target ref update were real. Model replies were scripted.

A replay of the same source change recorded the following evidence for `test_title_examples.TitleExamples.test_repeat_space`.

| Snapshot | Revision | Methods | Exit |
| --- | --- | ---: | ---: |
| Original project | `6e98cd077d79a15bb210f8e394fa0d001bf40426` | 2 | 0 |
| Original with the new example | `4172f6138611a40c9e2ac7b18eeabc9c23c36012` | 3 | 1 |
| Approved source and example | `18475aed14e98a14abbe109c082bdc4a78616c28` | 3 | 0 |

The adapter contract tests exercised incomplete and invalid capture flags, normal logging and warnings in an existing unbuffered check, unparseable method output, unsupported mandatory pytest, and a source correction invalidating the earlier approval. A required method omitted by discovery after approval blocked readiness despite an otherwise green suite. See the [Studio pilot guide](STUDIO_PILOT.md) for reproduction, runtime files and port limits.

All 737 offline tests passed on Python 3.9.25, Git 2.25.1 and Streamlit 1.50.0. This included 114 dashboard AppTests across the app-file and notebook entry points. No executed test skipped. The six pilot contract tests also passed with Python 3.12.16 and Git 2.56.1. The real server-start tests and hosted Studio were outside this offline validation. The scripted CLI change and conversation demos paused for exact-candidate approval. The weekly demo confirmed its original failure twice and blocked its proposed fix because the custom checks had no eligible paired comparison.

## Earlier literal-only regression demonstration

A Streamlit AppTest submitted one ordinary bug report to the fictional catalogue:
`Fix repeated spaces in title searches.` A scripted model selected a registered literal setting
and added a literal case for the project-approved harness. Git, discovery, assertions, the
before/after comparison and subsequent rerun were real. The operator supplied no test,
command or approval to run the example.

| Synthetic check | Revision tested | Result |
| --- | --- | --- |
| Original configured suite | Original project commit | 2 tests passed |
| Original source with the new example | Tree `2f47f11f6670ba0f168861c9132030ef61711e65` | 3 tests ran, `repeat_space` failed |
| Candidate with the same example | Tree `c790cf9031de2f9e0d42ce090c388b3a22392cef` | All 3 passed |
| Later candidate reintroducing the bug | Tree `2f47f11f6670ba0f168861c9132030ef61711e65` | The retained example failed again and blocked the candidate |

The later candidate produced the same content tree as the original source with the new
example. Its run recorded a fresh command invocation. Project acceptance was exercised
only in the temporary synthetic checkout.

The final full suite passed all 719 tests on Python 3.9.25, Git 2.25.1 and Streamlit 1.50.0
with zero errors, failures or skips. The Python 3.12.16, Git 2.56.1 and Streamlit 1.50.0
discovery run finished with 715 passes,
3 packaging-environment skips and zero failures. The subsequent four-test literal-case
suite also covered a correction attempting to drop a failing example. Both offline demos
and all seven scripted conversation journeys completed.

### Review reproduction

Run `PYTHONPATH=tests python -m unittest test_literal_regressions -v` for the retained
case, unrelated project, invalid JSON shape, skipped/unobserved assertions and correction
that drops a failure. With Streamlit 1.50.0 installed, run
`PYTHONPATH=tests python -m unittest test_dashboard_app.DashboardAppTests.test_configured_literal_regression_needs_only_the_bug_report test_dashboard_app.DashboardAppTests.test_regression_review_runs_only_after_the_displayed_candidate_is_approved -v`.
The first dashboard test allows no approval clicks. The second exercises the separate
review path for executable test source.

Live model selection of appropriate examples, hosted Studio and private integrations
remain unverified. Evaluate data-driven coverage on an authorized project with its own
trusted harness. Confirm that the displayed case ID and revision match the actual
assertion, and that target-branch acceptance remains a separate decision.

## Consolidated RockFlow review candidate

The application base is `19bcdaee74c0fd728ef6c699bb097a2085f46a83`.
The newer diagnostics, benchmark, cleanup, Reviews and continuing
conversation changes each started from this code. A remote descendant
adds a hand-off report only. It provided no newer application code.

- **Run diagnostics** uses existing turn, run and transport records in the
  troubleshooting bundle. Missing usage stays unavailable. No collector,
  adapter change or new data capture is required.
- **Offline quality benchmark** includes the three synthetic cases, a data-driven
  model and guidance matrix, and blind judging with a swap check. Its outputs
  are simulated and can be generated without network calls.
- **Cleanup** shares project check setup and test-evidence parsing. The launcher,
  model adapter, model contract and dashboard theme configuration are still
  the reviewed base files.
- **Reviews and chat** share one answer renderer, with citations, caveats and
  exact-repeat references in Details. Completed Reviews remain read-only in
  their own chats. Ordinary follow-ups use their existing same-chat reference
  and inspect current source when required. The new prompt prose adds no calls.
- **Dashboard** incorporates the saved Claude C2 patch's project picker,
  creation controls, long-reply folding and recorded model/step display.
  The picker starts the Settings row at app padding and the full review and
  conversation Details controls stay outside the prose fold. The layout smoke
  covers mouse project switching before and after scrolling under a synthetic
  overlay that covers the branding row. Alternative layouts were not included.

The overlay intercepted the mouse target on the reviewed base. The candidate
passed all five local Chromium tests, including the overlay regression at 680
and 1440 pixels, Reviews at 420 and 1440 pixels, follow-ups, PNG attachment,
and stacked acceptance. Separate Chromium checks through the module launcher
and the generated notebook's cell exercised project switching, ordinary chat,
linked follow-up and read-only Reviews using the scripted runner.

Use a disposable synthetic project for the first host check. Open All projects
with the mouse while the branding row is covered, then repeat after scrolling
a long chat. Run a read-only preset and confirm its source citation and
absence of an implementation action. In ordinary chat ask a narrow follow-up
and use Earlier answer details to see its verified source. Compare the
troubleshooting bundle with the actual runner's available transport fields.
Hosted Studio, live model behavior and the private runner remain unverified.

## Integrated candidate, second review round: five further fixes

Branch `review/png-tst-integrated`, on top of
`21f1451b467900d33b1af5f7d84a26438b4fbd97` (the section below). All projects,
runner replies and images were synthetic, and the runner was the fictional
script in `tests/fixtures/fake_runner.py`. Nothing in this section is
live-verified, and it does not show that a model can see an image.

Each finding of the independent re-review was reproduced first: the new checks
were run against the engine code of `21f1451` and failed as quoted.

1. **A change saved after screenshot feedback was dispatched without a second
   check.** The refusal was made once, when the message was routed. A turn
   already recorded as a change, follow-up or revision of a screenshot answer
   (dispatched, blocked, interrupted and retried, waiting for an answer,
   finalizing, or waiting for a project to be chosen) was handed to the engine
   when it was continued (`Stop not raised`). The conversation now checks the
   turn's recorded source before every hand-off: after routing, at dispatch,
   and at the start of every continue, retry and resume. When the source is
   screenshot feedback the turn ends as `handoff_stopped` (`unsupported`)
   before any engine call, with nothing planned, no candidate and no write.
   The check reads the recorded source only; no wording is examined, so a
   change written out in full after a screenshot answer is refused like a
   vague one. The message now says to start a new chat. A saved change that
   follows an ordinary text-only answer is continued as before. Reviewing
   this fix showed one more case: when the project's settings had changed
   since the screenshot answer, the recheck stopped with `Run belongs to a
   different project or configuration` and left the turn waiting. The
   screenshot marker is now read from the answer's record as saved, whatever
   the settings are now, so that saved change is refused like the others and
   its turn ends.
2. **New Chat from an unsent draft kept the staged screenshot.** With a
   screenshot staged in a draft that had no conversation yet, New Chat left
   the control open (`['attach-remove']` where `['attach-png']` was
   expected): the draft before and the draft after were both "no
   conversation", so the binding check saw no move. New Chat now closes the
   control, releases the upload and says so, whatever the draft's state. In
   the browser the upload store and the widget state were both empty
   afterwards.
3. **A truncated helper excerpt was taken as the helper.** When the read of a
   called helper was cut off and showed only its introductory comment, only a
   signature spread over several lines, or a docstring, the proposal was
   published as eligible (`'implement_change' != 'collect_evidence'`, three
   checks). A truncated excerpt now counts only when it shows the definition
   through to a line of code at or left of the definition's own indentation,
   that is, the whole body. Otherwise the helper is requested again, and if
   the decisive part is still not shown the recommendation is published as
   pending evidence. A helper that fits in the excerpt still decides, as
   before.
4. **A relative staged path reached the records.** The runner works in the
   request directory, so a model can name the image as `./attachment-1.png`.
   The run then ended with `findings[1].evidence cites a path that was not
   inspected during this analysis: ./attachment-1.png.`, saved in the run
   record, the events and the stopped turn. For a call that carried a
   screenshot the adapter now also replaces the staged file's own name, alone
   or behind `./`, with `<temporary-path-removed>`. A longer name or path that
   only contains it (`docs/attachment-1.png`, `attachment-1.png.orig`) is left
   alone, absolute paths are replaced once as before, and a reply to a call
   without a screenshot is returned unchanged. The replacement is still a
   single pass, timed on a 620,000-character reply.
5. **A background worker could outlive its test.** One screenshot test
   started a second background task and ended without waiting for it, so the
   task could still be writing while the fixture's folder was removed. The
   test now waits for it. Every test of that class also ends with a check that
   no `rockflow-task` thread is running; with the wait taken out again, that
   check failed three times out of three
   (`[<Thread(rockflow-task, ...)>] != []`).

**A browser-test race, found while repeating the suite.** One of fourteen runs
of `browser_screenshot.py` failed with a strict-mode error: two message boxes
matched for a moment after Remove. Streamlit keeps the previous page's node
until a run finishes; 71 repeats of that step alone never showed a second box
that stayed. The test now waits for the page to report that no run is in
progress before it reads the box, as `browser_accept.py` already did. It then
passed six runs in a row. This was a fault in the test, not in the dashboard.

**Checks added** (9 test executions, 677 before, 686 now): four in
`tests/test_analysis_evidence.py`; three in `tests/test_screenshot.py`, one of
them replacing an earlier test that expected a change already under way to
go on; one in `tests/test_attachments.py`; one in `tests/test_dashboard_app.py`
from both entry points. Existing checks in `tests/test_screenshot.py`,
`tests/test_attachments.py`, `tests/test_subprocess_adapter.py` and
`tests/test_dashboard_app.py` were extended for relative paths and the new
wording, and `tests/browser_screenshot.py` has a New Chat step from an unsent
draft.

**Results, on the committed tree** (clean export of the commit that adds this
section). Python 3.9.25, Streamlit 1.50.0, Git 2.25.1 first on `PATH`, isolated
`HOME`:

- Full discovery: 686 tests, all passed, none skipped.
- `tests/test_analysis_evidence.py`: 12 passed (text-only evidence).
- `tests/test_screenshot.py`: 35 passed (hand-off through engine,
  conversation, workspace and the real subprocess adapter).
- `tests/test_attachments.py` 14 passed, `tests/test_subprocess_adapter.py`
  23 passed.
- `browser_screenshot.py`, `browser_dashboard.py`, `browser_accept.py`
  (Chromium): one test each, all passed.
- Standard demo, weekly demo, seven-journey replay, offline smoke check and
  smoke run: each exited 0.

**Not verified here, and known limits.** Live vision through a real runner and
model. A helper longer than one read (120 lines or 14,000 characters from its
definition) is never shown whole, so a recommendation that depends on it
stays pending evidence. Whether an excerpt shows the whole helper is judged
from indentation and parentheses, without parsing the language; where that
cannot tell, the recommendation stays pending. In a reply to a screenshot
call, a repository file at the root that is itself named `attachment-1.png`
would be replaced too. A private adapter that stages the image itself must
remove its own paths. If the record of a screenshot answer has been deleted
or cannot be parsed, a saved turn that followed it is handled as it was
before this round: nothing then says it was screenshot feedback. A request started with `--new` in the same conversation
has no recorded source, so it is not screenshot feedback's follow-up and is
verified against the source like a request in a new chat; the dashboard and
the refusal point to a new chat. The other limits of the section below still
apply.

## Integrated candidate: screenshot feedback on the research fix, with five review fixes

Branch `review/png-tst-integrated`, started from
`bb211bfbcbb443b6043468599fa82d6298faabf7` (`fix/research-evidence`). The
screenshot feature of `dd0c55c295b27f0ef1ddec0e30df4ea98479d4fc` was brought in
as one commit; the two conflicts were in `Engine._ask` (both keywords kept: a
screenshot run passes `attachments` and skips the delegated-evidence read,
since nothing is implemented from it) and in this file. The commit after it
holds the five fixes below. All projects, runner replies and images were
synthetic, and the runner was the fictional script in
`tests/fixtures/fake_runner.py`. It proves transport, not that a model can see
an image. Nothing in this section is live-verified.

Each finding of the independent review was reproduced by a failing check
before it was fixed.

1. **A staged screenshot followed the operator to another project.** With the
   attach control open in one project, opening another project that also
   accepts screenshots showed the control still open
   (`['attach-remove']` where `['attach-png']` was expected). The control now
   records the project and conversation it was opened in. Arriving anywhere
   else removes the screenshot before the page is drawn and says so, and a
   press of send checks the same binding again. Looking at Details does not
   count as leaving.
2. **Remove left the upload on the server.** In the real composer, a test-only
   entry script (`tests/fixtures/dashboard_upload_probe.py`) wrote down what
   Streamlit's upload store and the session's widget state held after each
   run. After a file was chosen and Remove pressed, the store still held it
   under its original name (`wide.png` beside the next upload). Remove,
   sending, and leaving now delete the session's uploads and the widget's
   state, and every run with the control closed does so again, which covers a
   file that arrives after Remove. The probe showed both empty after each of
   the three. Staged request files: the checks added for a timed-out call
   through the workspace, and for the background runner holding no reference
   to the bytes once its task ends (success and failure), passed without a
   code change; the second was confirmed to fail when a reference was kept on
   purpose.
3. **Losing screenshot support dropped the screenshot silently.** With the
   control open, changing the connection so it no longer accepted screenshots
   closed the control on the next run and left a working text box
   (`[]` where `['attach-remove']` was expected). The control now stays in
   sight, the message box is disabled with the reason, a send that reaches the
   server is refused with nothing sent, and only the operator's own Remove
   lets text go alone. In the browser this was done with a real file staged
   and the send pressed while the page still showed the box enabled.
4. **A vague follow-up could be routed into a change.** After a screenshot
   answer, "Go ahead with that." routed as `change` was handed to
   `Engine.change` (`Stop not raised`). Now any message after a screenshot
   answer that routing turns into `followup`, `change` or `revise`, for this
   project or another, ends the turn as `handoff_stopped` (`unsupported`)
   with a fixed explanation, and nothing is planned. This is deliberately
   strict: a change written out in full in the same conversation is refused
   the same way, because the engine has no structured way to tell it from a
   vague one. A separate request (`--new`) stands alone and is verified
   against the source. The answer stays available to ask about. A vague
   go-ahead after an ordinary text-only answer is handed over as before.
5. **A temporary image path reached the records.** The fictional runner
   repeated the staged file's path as a finding's evidence. The run ended with
   `findings[1].evidence cites a path that was not inspected during this
   analysis: /tmp/rockflow-runner-<random>/attachment-1.png`, saved in the run
   record, the events and the stopped turn's detail. For a call that carried
   a screenshot, the subprocess adapter now replaces every path through its
   request directory in the reply with `<temporary-path-removed>` before the
   reply is used. The same scenario then showed the placeholder in the error,
   and a reply that named the path in its summary was saved with the
   placeholder; no record, event, bundle or turn view held the directory name
   or the staged file name. The first version of this replacement took 33.8 s
   on a 150,000-character reply with no space in it; it was replaced by a
   single pass, checked by a test that failed at that figure.

**Checks added** (17 test executions, 660 before, 677 now): six in
`tests/test_screenshot.py` (one replacing the earlier "stands alone" test),
one in `tests/test_subprocess_adapter.py`, two in `tests/test_attachments.py`,
two in `tests/test_dashboard_view.py`, three in `tests/test_dashboard_app.py`
(each from both entry points), and new steps in `tests/browser_screenshot.py`
for findings 1, 2 and 3 with a real file.

**Results, on the committed tree** (clean export of the commit that adds this
section). Python 3.9.25, Streamlit 1.50.0, Git 2.25.1 first on `PATH`, isolated
`HOME`:

- Full discovery: 677 tests, all passed, none skipped.
- `tests/test_analysis_evidence.py`: all eight text-only evidence regressions
  passed.
- `tests/test_screenshot.py` (hand-off through engine, conversation, workspace
  and the real subprocess adapter): 33 passed.
- `browser_screenshot.py`, `browser_dashboard.py`, `browser_accept.py`
  (Chromium): one test each, all passed.
- Standard demo, weekly demo, seven-journey replay, offline smoke check and
  smoke run: each exited 0.

**Not verified here, and known limits.** Live vision through a real runner and
model. A private adapter that stages the image itself must remove its own
paths from its reply; the engine does not know them. The path replacement
takes a whole path token, so punctuation written directly after a repeated
path goes with it. A follow-up question about a screenshot answer is an
ordinary analysis that must inspect the source; an option of that later
answer can be implemented under the ordinary evidence rules. The upload
release uses Streamlit 1.50.0's upload store through the script run context;
on a version without it nothing is released early, and the browser test
would fail. Text typed into the composer is not restored when a send is
refused.

## Evidence for a proposed save guard

On `37808203bb56ece1cebc0312bd633e685d389b8c`, a synthetic register delegated
`records.save_entry` to `rows.update_row`. The helper returned before writing
when `username.strip()` was empty. After a caller-only read, a live local
Qwen2.5-Coder-7B-Instruct assessment proposed adding the guard in the caller.
RockFlow published it as eligible. A scripted follow-up that read the helper
withdrew the recommendation. A separate base run with Qwen3 also proposed the
duplicate after reading only the caller. Its repeated target caused the existing
eligibility check to suppress that particular option.

The stop decision was in `Engine._ask`. Once any relevant source had been
delivered, a valid report could finish the loop. The citation and change
target both correctly identified a file that had been read. Neither check
established what the delegated call did. The new check applies to an otherwise
eligible proposal when cited source identifies a directly called helper. It
recognizes simple local imports and Python functions that forward a call.
Other dependencies rely on the analysis model to request the decisive read.

With the fix, a local Qwen3-4B-Instruct-2507 retest used the same fixture and
question. The harness seeded the first caller read. The subsequent replies
were generated live with JSON-schema decoding, with all four item intents
available. The model proposed validation before calling `update_row`. The run
recorded `analysis_evidence_read` for that symbol, then a scoped inspection of
`rows.py`. The final report identified the existing whitespace guard and
published only “Maintain current behavior” in run `20261204-061508-cd72ee58bd`.
The configured Codex CLI connection returned
HTTP 401, so these observations cover local inference.

The eight scripted regressions in `tests/test_analysis_evidence.py` all failed
on the base. They check the published action and the dashboard's option data
for a guarded writer, a genuinely unguarded writer, a helper outside read scope,
an absent helper, exhausted inspection and model-call limits, and definitions
beyond the first page in the caller's file or in a sibling file.

Full discovery passed all 605 tests with zero failures, errors or skips on
Python 3.9.25, Git 2.25.1 and Streamlit 1.50.0. The direct demo, weekly demo and
seven-journey conversation replay each exited 0. The eight focused tests also
passed on Python 3.12.14 and Git 2.56.1.

## Manual PNG screenshot feedback

Base `37808203bb56ece1cebc0312bd633e685d389b8c` (`ui/c2-integrated`). All
projects, runner replies and images were synthetic. The runner was the
fictional script in `tests/fixtures/fake_runner.py`. It proves transport: the
exact bytes and the descriptor that reach a runner. It is not a model, so no
result here shows that a model can see an image. Nothing in this section is
live-verified.

**Native picker, observed first.** Streamlit 1.50.0's own
`st.chat_input(accept_file=True)` was driven in Chromium with a synthetic PNG.
With the upload request aborted, with the upload answered by HTTP 500, and
with a file over the server's upload limit, the file was dropped and the
callback received the typed text with an empty file list. The server could
not tell these cases from a message sent without a file. The composer
therefore uses an explicit attach control instead of the native picker.

**Real composer** (`tests/browser_screenshot.py`, Streamlit 1.50.0 and
Chromium, subprocess adapter and the fictional runner). A project whose
connection lacks `png_attachments` showed no attach control. With the control
open, the message box was disabled and showed the reason for: nothing chosen,
words saved under a `.png` name, a PNG of 5 MiB plus one byte, a PNG declaring
8,001 by 100 pixels, and an upload request that was aborted. A forced press of
send sent nothing in each case, and the runner had not been called and no turn
existed after all five. After choosing a valid PNG its file name was shown;
Remove screenshot took it away, and the next message reached the runner with
`"attachments": []` and was answered from an inspected file as before. With
the PNG attached, "What is visible in this screenshot?" reached the runner
with `[{"path": "<request directory>/attachment-1.png", "mime_type":
"image/png"}]`, the file the runner read was byte-identical to the chosen one
with mode 0600, the answer was shown, the run recorded no inspected file and
`screenshot_inspection`, and no Implement button was offered. With the runner
exiting 1, the request stopped with what to do and no Continue. Afterwards no
file under the dashboard home, the sessions or the run storage, and no
troubleshooting bundle, contained the image bytes, their base64, the upload's
file name, the staged name or the request directory's name, and every request
directory was gone. With the composer lock removed in a copy of the tree, this
test failed at the first disabled check.

**Scripted tests.** 55 added test executions (597 before, 652 now):
`tests/test_attachments.py` (11), `tests/test_screenshot.py` (27, through the
engine, the conversation and the workspace), six in
`tests/test_subprocess_adapter.py`, three in `tests/test_model_settings.py`,
four in `tests/test_dashboard_view.py` and two in
`tests/test_dashboard_app.py`, each run from both entry points. Each was
written first and seen failing for the missing behaviour, except the checks
that ordinary text-only analysis keeps its evidence requirements and that a
text-only "Analysis only." answer still accepts a later selection, which
guard unchanged behaviour and passed from the start.

**Security review.** One independent review of attachment validation,
temporary files and persistence read the finished diff and ran its own
probes. It found no image bytes, base64, name, path, size or hash in any
record, index, note, log or troubleshooting bundle after an answered run and
four failure modes, and no route from a screenshot answer to a change
(same project and cross-project, with and without a selection, with the run
marker deleted, by refresh, retry and resume). It confirmed four defects,
each then reproduced by a failing test and fixed: the validator compared each
chunk with all earlier ones, so a valid file of 80,000 chunks under 1 MiB
took 6.8 s here and a 5 MiB one minutes (now one pass, 0.1 s for the same
file); an animated PNG, a reserved chunk name and a palette longer than the
bit depth allows were accepted (now refused); a message refused for carrying
a screenshot with "Implement option N" still renamed a new conversation (now
refused first); and with the attach control open an option button started
its action without the screenshot and dropped it unseen (now nothing starts
and the reason is shown). Left as documented limits: a hang-up or unhandled
termination signal during a call leaves the request directory behind;
compressed text chunks and image data are not inflated or bounded by
RockFlow; and RockFlow cannot tell whether a runner used the attachment.

Full discovery passed all 652 tests, none skipped, on Python 3.9.25 with
Streamlit 1.50.0 and Git 2.25.1 first on `PATH` with an isolated `HOME`. In
the same environment the standard and weekly demos, the conversation replay,
the offline smoke check and the smoke run each exited 0, and
`browser_screenshot.py`, `browser_dashboard.py` and `browser_accept.py` each
passed their one test.

**Not verified here.** Live vision through a real runner and model. RockFlow
does not decode pixels. Text typed into the composer is not restored when a
send is refused. A screenshot request that needs a clarifying reference
question first ends with that question and must be sent again with its
screenshot.

## Subprocess runner failure diagnostics

Six synthetic failure cases reproduced missing transport details on
`ee079639f54959978b3d5b65508bed5937548195`. On the patched branch, the
stopped task and the troubleshooting bundle showed the plan role and measured
elapsed time for an opaque exit 1, HTTP 401, HTTP 504, an explicit permission
error, HTTP 429, and a one-second RockFlow deadline. The provider's HTTP 504
appeared with exit 0. Only the local deadline produced an automatic retry.

The runner wrote a private marker to stderr and included it in failure
envelopes. The marker was absent from the saved transport events, run records
and both diagnostics. Two Streamlit AppTest checks ran the script and notebook
entry points. Each opened Details after the fixture process exited with code 1
and checked the diagnostic in the task header and the troubleshooting bundle.

Full discovery passed all 597 tests on Python 3.9.25, Git 2.25.1 and
Streamlit 1.50.0. The 54 focused tests passed on Python 3.12.14 and Git 2.56.1.
The standard and weekly demos and the offline adapter smoke check and smoke
run each exited 0. All projects and runner replies were synthetic.

## Analysis status and Continue

On `ee5d0141dc68e164ea2e8cbb0b74ff33248ed430`, the fictional pantry runner's
model wait and timeout retry both appeared as reading code. After Continue,
neither dashboard entry point offered the earlier analysis in Details.

The regression tests observe the dashboard during a local inspection, a model
call and its automatic retry. A fixed clock checks that each call has its own
elapsed time. Exiting the worker during a call leaves the saved run marked
running, but the dashboard shows Stopped and removes the timer. Both the
script and notebook entry points show the earlier run ID and its interrupted
outcome in Details after Continue.

A separate synthetic subprocess exceeded a one-second fixture timeout twice.
The dashboard showed the wait, the automatic retry and the stop. Continue
then completed a fresh analysis and retained the timed-out run in its history.

With Streamlit 1.50.0, full discovery on Python 3.9.25 and Git 2.25.1 passed
all 594 tests. The standard and weekly demos and the seven-journey conversation
replay each exited 0. On Python 3.12.14 and Git 2.56.1, full discovery during
development passed 593 with one skip because a fresh venv lacks setuptools
for the offline editable-install test. All 39 focused tests passed on that
toolchain with the final changes. All runs used synthetic projects and models.

## Selected-option revision review

On `644facbc0b85bae6c809222e97bf46a87a478fb9`, a disposable panel project
reproduced the one-label limit blocking a two-label revision. A scripted
reviewer applied the selected option's required verification to the cumulative
Git diff. The first candidate reached Ready and the second was blocked even
though it retained “Save draft” and added the requested “Dismiss” label.

With the two review ranges identified, the revised candidate reached Ready
and rendered both labels. Separate cases blocked an unrelated third label
inside the same target, loss of the first label, and a request conflicting
with an explicitly persistent label requirement. Each case checked the
destination ref and clean checkout. The reviewer was scripted. The Git diffs,
checks, candidate state transitions and HTML rendering used the fixture code.

| Command | Result on Python 3.9.25 and Git 2.25.1 |
| --- | --- |
| `PYTHONPATH=tests python -m unittest -v test_revision_review test_options_journey test_selection test_troubleshooting` | 43 passed, zero skips |
| `python -m rockflow demo` | Exit 0 |
| `python -m rockflow demo --weekly` | Exit 0 |
| `python -m example.conversations.demo` | Exit 0, seven journeys |

Full discovery includes acceptance writes and was excluded. No candidate was
accepted. Live reviewer behavior and work-side TST were outside this run.

## Step 2 Accept write race

On `af9a729b902f7d2b89d4c9ca23c9b51e77ff14bd`, switching to another
branch at the same commit just before the merge advanced the other branch
and recorded acceptance on the previewed branch. Moving the destination to
the candidate at the same point also recorded a spurious acceptance.

The regressions inject a branch switch and update the destination from a
linked worktree at the actual compare-and-swap. Both a divergent head and
a competing update to the candidate leave the index, files and run history
untouched by the losing confirmation. When independent processes confirm
the same preview or compete for the same checkout, only the winner advances
the branch and records acceptance. Further cases exercise packed refs, linked
and sparse checkouts, ignored files arriving during publication, and recovery
after a failed index installation.

The commands ran with Python 3.9.25, Streamlit 1.50.0, an isolated home and
disposable synthetic repositories. Git 2.25.1 was first on PATH unless the
row specifies otherwise. The real-dialog smoke used Playwright 1.51.0 and
Chromium 156.0.8078.79.

| Command | Observed result |
| --- | --- |
| `python -m unittest discover -s tests -v` | 583 passed |
| `PYTHONPATH=tests python -m unittest -v test_acceptance test_refinements.RefinementTests.test_accept_preserves_ignored_file test_workspace test_dashboard_app.DashboardAppTests.test_stacked_dialog_binds_the_displayed_range_and_preserves_history test_dashboard_app.NotebookEntryTests.test_stacked_dialog_binds_the_displayed_range_and_preserves_history` | 35 passed |
| `PYTHONPATH=tests python -m unittest -v test_acceptance test_refinements.RefinementTests.test_accept_preserves_ignored_file` | 23 passed on Git 2.56.1 |
| `python -m unittest discover -s tests -p browser_accept.py -v` | 1 passed in Chromium |
| `python -m rockflow demo` | Exit 0 |
| `python -m rockflow demo --weekly` | Exit 0 |
| `python -m example.conversations.demo` | Exit 0, seven journeys completed |

All test commands reported zero failures, errors and skips. The focused tests
overlap full discovery. On Git 2.56.1, a separate disposable repository
initialized with `git init --ref-format=reftable` exercised the files-backend
check and it refused acceptance. Live models, work-side TST and abrupt process
or machine failure were outside this verification.

## Step 2 Accept preview

Base `bc48a4681cf01d0874270ef5725b5ec24abe0272` failed the stacked-dialog
regression. With the destination at A, the displayed patch contained only
B→C. The fixed dialog and its confirmation use the complete diff from the
displayed destination head. Ordinary Changes in Details still shows B→C.

All commands below ran from the source checkout with Python 3.9.25,
Streamlit 1.50.0 and Git 2.25.1 first on PATH, an isolated home and disposable
synthetic projects. The browser check used Playwright 1.51.0 and Chromium
156.0.8078.79.

| Command | Observed result |
| --- | --- |
| `python -m unittest discover -s tests -v` | 573 passed during implementation |
| `PYTHONPATH=tests python -m unittest -v test_acceptance test_workspace test_dashboard_view test_dashboard_app test_dashboard_launcher` | Final implementation, 139 passed (12 acceptance, 10 workspace, 24 view, 82 app, 11 launcher) |
| `python -m unittest discover -s tests -p browser_accept.py -v` | Final implementation, 1 real-browser smoke passed |
| `python -m rockflow demo` | Exit 0 |
| `python -m rockflow demo --weekly` | Exit 0 |
| `python -m example.conversations.demo` | Exit 0, seven journeys completed |

Each passing suite above had zero failures, errors and skips. The focused
suite overlaps full discovery. The browser smoke is a separate invocation.
The smoke compared the rendered A→C and B→C patches to Git and checked the
checkout files, index, refs, run files and dashboard records across opening
and refreshing. An external fast-forward to B invalidated the first click.
The next confirmation moved B to C and recorded one event. An advance beyond C
showed present, and a rollback to A showed absent while preserving that event.
The smoke waits for the refreshed confirmation widget before moving the fixture
branch so the refresh and the external move have a defined order.

Engine and dashboard regressions also exercised a divergent move, a different
checked-out ref, a changed candidate, a dirty checkout, duplicate confirmation,
an unavailable branch, a binary diff summary and a simulated diff-size failure.
Live model calls, private work projects and the work-side TST checklist were
outside this automated verification. Independent review is pending.

## Troubleshooting bundle follow-up

Starting at `6b2e2ab1699b4493c1c414fd65f0e202306599fd`, the repeated-inspection
regression observed two adjacent prepared calls after the first had answered.
A timeout and a crashing runner both rendered missing exit and count evidence
as “not retained” and omitted the check error.

On Python 3.12.14, Git 2.56.1 and Streamlit 1.50.0, 18 focused tests passed
with zero failures, errors or skips. They covered the three fixes, partial
and legacy evidence, both review ranges, direct revision and retry, runner
counts, and the dashboard and notebook copy views. The other 550 discovered
tests and the Python 3.9 / Git 2.25.1 matrix were outside this run.

In a disposable TST with the scripted two-option model, option 2 and its
docstring revision both reached ready. Both captured revision review calls
received the exact Git patches from the prior candidate (1 file, +1/-1) and
the effective base (2 files, +31/-2) to the reviewed tree. The four passing
candidate tests and one skipped optional JavaScript check matched the bundle.
Its run-start and review fingerprints matched an independent hash of the
checkout's RockFlow Python sources. Chromium's native copy button put all
2,385 displayed bytes on the clipboard. A denied write showed no copy
confirmation. The run record, all target repository refs and checkout status
matched their pre-copy values. The smoke excluded the Accept preview,
candidate acceptance, live models and private integration infrastructure.

## Details troubleshooting bundle

The scripted selected-option revision dispatched both the effective-base diff
and the prior-candidate layer. The direct revision dispatched only the layer.
Tests captured the adapter arguments, verified both digests and file counts,
and checked that inspection, rejected replies, and a retry kept their own
outcomes. The selected-option fixture's unittest check reported four passed,
zero failed, zero errored, and one skipped.

A separate synthetic pytest fixture ran through the local command runner on
the baseline and candidate. Both runs exited 1 with one passed, one failed,
one errored, and one skipped. The bundle retained those four counts and named
their source. An ambiguous unittest summary and an incomplete structured
result left the unsupported counts unavailable.

Both dashboard entry points rendered the bundle and the existing Details
views. In headless Chromium, the native copy control put the displayed bundle
on the clipboard and showed confirmation. A rejected clipboard write left
the confirmation hidden. The synthetic run record, event log, candidate diff,
and Git refs were byte-for-byte unchanged. A record without the new review
fields displayed “Review input and call-bound verdict: not retained.”

With Python 3.9.25, Git 2.25.1, Streamlit 1.50.0, and an isolated home
directory, discovery found 563 tests. The 12 tests that accept or merge
candidates were excluded. All 551 remaining tests passed, with zero failures,
errors, or skips. Both offline demos exited 0.

## Step 2C focused release review

The review started at `80fe25f`. The diff from `3238426` contained only
`CLAUDE.md` and `VERIFICATION.md`. Both new scripted tests use the fictional
project in `example/conversations/options.py`.

| Revision scenario | At `80fe25f` | With the fix |
| --- | --- | --- |
| Change a docstring after an option 2 patch whose header hunk begins past character 40,000 | The first candidate reached ready. The revision reviewer received a truncated diff, missed the header and blocked. | The reviewer received the complete diff and the revision reached ready. A separate over-budget case stopped with `diff_size` before review. |
| Change a docstring after option 2 added `rulebook/résumé.py` | The revision recorded the earlier target as unchanged because Git quoted the name. | NUL-delimited Git paths preserved the name. The target counted as changed and the revision reached ready. |

The two regressions were run with `python -m unittest discover -s tests -p test_options_journey.py -k test_revision_ -v`.
Both failed before and passed after. Separate conversations exercised both option-switch directions after a revision.
Each revision's reviewer received the exact Git diff from the configured base. Each alternative had that base as
its parent and contained only its own behavior. A blocked option made zero calls to `Engine._start` or
`GitRepo.worktree` and created no branch.

On Python 3.12.14 and Git 2.56.1, full discovery ran 557 tests (478 passed, 79 skipped, zero failures or errors).
With Streamlit 1.50.0 installed separately, all 78 dashboard tests passed. A headless AppTest using the two-option
fixture produced identical diffs from the composer and the option 2 button. Each candidate rendered two header
summaries and zero per-row reasons. The standard demo, weekly demo and seven-journey replay all exited 0.
The option 2 fixture's regression check ran five tests, four passed and the optional JavaScript runner case
skipped. The dashboard displays “5 tests passed, 1 skipped” because its pass count includes that skip.
Full discovery on Python 3.9.25 with Git 2.25.1 first on `PATH`, an isolated `HOME` and Streamlit 1.50.0
passed all 557 tests with zero skips, failures or errors.
Live models, rendered-browser validation and private integration TST remain pending.

## Step 2C: structured actionable items (Commits A, B, C and review fixes)

Base: `955fe9d`. Commit A `f47ddfe` (contract, validation, persistence, legacy reading), Commit B `3735f5a`
(selection binding and the single hand-off gate), Commit C (dashboard from the published item, held turns,
review enforcement of the selected item, the two-option journey). Context and invariants: `CLAUDE.md`, "RockFlow
Development Context". All fictional projects; scripted model replies; Git, checks, review gating and acceptance
status are real.

**Fail-before, Commit B (on `f47ddfe`, public conversation flow).** Typed "Implement option 3/4/5/6" of a
six-option answer (discussion, evidence, evaluation, blocked change) each produced a ready candidate with a task
branch, and a plan naming a file outside the selected option's targets was accepted. At `3735f5a` each stops
before any run or worktree, and the plan is refused.

**Fail-before, Commit C (on `3735f5a`, `talk` only, fixture `example/conversations/options.py`).**

| Scenario | `3735f5a` | Commit C |
| --- | --- | --- |
| Option 1's code under option 2's identity, reviewer passes anyway | ready, eligible for acceptance | blocked; the pass became a block |
| Same wrong code, reviewer gives no comparison | ready, eligible for acceptance | review invalid; blocked |
| "... No implementation yet." while routing would say change | change started, task branch created | analysed, read-only |

At `3735f5a` the dashboard also offered "Implement option N" for an answer recorded before the contract (the
engine then refused it), and its button sent no binding (the hand-off recorded `origin: typed`).

**Focused results, Commit C tree before commit.** Python 3.13: `test_options_journey` 9 OK, `test_dashboard_view`
24 OK, `test_selection` 20 OK, `test_contract` 26 OK, `test_conversation` 44 OK, `test_model_selection` and
`test_refinements` OK. Python 3.9.25: `test_options_journey` 8 OK (before the ninth test was added),
`test_dashboard_view` 24, `test_selection` 20, `test_contract` 26, `test_conversation` 44, all OK. Python 3.9.25 +
Streamlit 1.50.0: `test_dashboard_*` 113 OK (system Git). Commit C was `78b81e3`; its default suite on a clean
export (Python 3.13, Git 2.43.0): 545 OK, 79 skipped.

**What the journey proves** (`tests/test_options_journey.py`): typed option 2 and a button's binding for option 2
in a separate run bind option 2's item ID and produce the same diff; the diff adds `why_summary` and the header
span and nothing of option 1; the candidate's rendered HTML has one summary per group header and no row reason;
the required tests pass and the optional browser-runner case is reported as one skipped test; the destination is
unchanged before acceptance and after the operator moves on; an interrupted change resumes after `continue` with
the identical saved binding; an altered saved alternatives list is refused (`integrity`); "Do not implement yet."
and "No implementation yet." answer without routing, offer no Implement, and a later typed selection implements
option 2; option 1's code under option 2's identity is blocked (honest reviewer), overruled (reviewer passes
anyway), refused (no comparison), and an unchanged target blocks a pass. None of these candidates is eligible
for acceptance.

**Targeted reviews of `78b81e3` and the fixes (`3238426`).** Each finding below was reproduced as a test that
fails on a clean export of `78b81e3` and passes at `3238426`.

| Finding | On `78b81e3` | At `3238426` |
| --- | --- | --- |
| A: snapshot source commit differs from the run's base | read as valid | damaged (`integrity`) |
| A: structurally incomplete snapshot under a matching digest | crash (KeyError/TypeError) | damaged |
| A: item recorded eligible while declaring a blocker | offered as a change | refused as damaged |
| A: unknown field named with a lone surrogate | crash writing the record | refused with a field-named error |
| A: created file under a directory differing only in case | accepted | `target_collision` |
| A: damaged answer read through its summary (routing, direct change) | crash or read | stops `integrity`, nothing started |
| B: option 1 after option 2's unaccepted candidate | built on option 2's commit | starts from the configured base, option 2 absent |
| B: one-file revision of the selected candidate | blocked (other target "unchanged") | ready; reviewed as the whole change from the base |
| B: six hold phrasings; two change requests | routed by the model (one started a change); two shown held | analysed read-only; the two reach routing |
| B: refused selection (stale digest, discussion item) | turn left in `routing`; later messages refused | `handoff_stopped` (`selection`); "Implement option 2" then works |
| B: conversation tooltip | no files | names the option's files, as Details |

Known limitation: when two options edit the same file, distinguishing them in the diff relies on the independent
reviewer's comparison; the engine enforces that the comparison is present and consistent.

**Final matrix, once, on a clean export of `3238426`** (isolated `HOME`, `GIT_CONFIG_NOSYSTEM=1`):

| Environment | Tests | Result | Skipped |
| --- | --- | --- | --- |
| Python 3.13.18, Git 2.43.0 | 555 | OK, exit 0 | 79: 78 need Streamlit, 1 needs setuptools in a fresh venv |
| Python 3.9.25, Git 2.25.1 | 555 | OK, exit 0 | 80: 78 need Streamlit, 2 need `wheel` |
| Python 3.9.25, Streamlit 1.50.0, Git 2.25.1 | 555 | OK, exit 0 | 2: the same `wheel` tests |

No failures or errors. Same export, Python 3.13: `python -m rockflow demo` exit 0 (attempt 2 passed checks and
review); `--weekly` exit 0; `python -m example.conversations.demo` exit 0 ("Seven journeys completed. Source
branches remained at their initial commits."); `./offline_smoke.sh --check` exit 0; `./offline_smoke.sh` exit 0
("Offline smoke passed with scripted replies."). Not run: rendered-UI/browser checks, live models, live TST. The
commit after `3238426` changes only `CLAUDE.md` and `VERIFICATION.md`.

## Step 2 stabilization follow-up 2: the live-shaped UI patches

Base: `9df9f4f`. Live TST answered the same request with two fully specified UI patches and recorded three
options, all `discuss_or_clarify`; the third was option 2's tradeoff. The simplified fixture had missed both
causes. `LIVE_ONE`, `LIVE_TWO`, `LIVE_TRADEOFF_TWO` and `live_shaped_answer()` in
`example/conversations/scripted.py` keep the live answer's structure and order with fictional names:
qualifications before the options, a title before the instruction, numbered Python, JavaScript, CSS and test
steps, Node tests "skipped if node is absent" and "skipped without node", a tradeoff after the option, and the
tradeoff for option 2 listed as a third option.

**Reproduced at `9df9f4f`:** `LIVE_ONE` and `LIVE_TWO` classify as `discuss_or_clarify`; the recorded options are
`[LIVE_ONE, LIVE_TWO, "Tradeoff for 2: …"]`; the dashboard shows no Implement action.

**Root causes.** (1, 2) Both options open with a title, "Row-level 'Why grouped' line." and "Group-header 'Why
grouped' line.". `_patch()` checked each sentence against the reading's discussion rule (which reads a sentence
starting "Why", "Should" or "Do" as asking) after masking hyphenated names and CSS selectors, a mask added so that
".waiting-summary" is not the word "waiting". The mask removed "Row-level" and "Group-header", so each title began
with "'Why" and was read as a question. Nothing else in either option blocked it: not the conditional tests, the
stated limits, the numbered steps or the code with parentheses. (3) Options are the reply's `recommendation` and
`alternatives`; the model put the tradeoff in `alternatives`, and the engine recorded each entry as an option.

**Correction.** Within a patch, the reading's evidence, evaluation and discussion rules, including its question
rule, see each sentence with only code masked; hyphenated names and selectors are masked only for the refusal
words. A stated limit made a prerequisite ("Read the other callers first.") refuses. Before an analysis is
recorded, an alternative that is a tradeoff ("Tradeoff for 2:", "Trade-off of option 1 -", unnumbered
"Tradeoff:") is moved beside the option it names or follows: into that option's place in `tradeoffs`, or, where
the list has no such place, onto the option's own text. The run records `attached_tradeoffs`. Only a reply of the
expected shape is changed; anything else is left for the validator to refuse.

**Targeted review.** One reviewer probed this boundary and reproduced: questions without "?" passing inside a
patch (blocking: the first version replaced the question rule instead of fixing the mask); a moved tradeoff
landing on option 1 when the tradeoffs list was short; malformed replies (`tradeoffs` not a list of strings, more
than 8 alternatives) reaching the move before the validator, one raising an uncaught error; "Tradeoff-free
variant: ..." and "Tradeoff for 0:" being moved; and, already possible at `9df9f4f` and now reachable in the live
shape, negated blockers followed by "and runs" or "and ships", "First, ..." and "Before making the change, ..."
prerequisites, "has not chosen" and "needs design input", restarting a server, sending to a team, uploading to a
CDN, running on a server, "whichever" and "the other repository" targets, and comparing variants on users. All
are corrected and are regression tests. Over every string literal in the repository, two readings differ from
`9df9f4f`: the two live-shaped options.

**Tests.** `test_actions.LiveShapeTests`, `test_conversation.LiveShapeFlowTests` and
`test_dashboard_app.DashboardAppTests.test_the_live_shaped_patches_offer_two_implement_actions_in_both_places` fail
at `9df9f4f` (11 failures) and pass here. The typed "Implement option 2" test passed there too: binding never
depended on the option kinds; it now runs on the live shape, stops before planning for routing replies of option
1, 3, a direct change or an analysis, and produces option 2's candidate when routing agrees.

## Step 2 stabilization follow-up: concrete patches offered as changes

Base: the stabilization commit `c4086d3`. Live validation asked for two independent, implementation-ready UI
patches and got both recorded as `discuss_or_clarify`, so no Implement action was offered.

**Reproduced** with two fictional options of the same shape (`PATCH_ONE`, `PATCH_TWO` in
`example/conversations/scripted.py`), through `talk`: both recorded as `discuss_or_clarify` at `c4086d3`.
**Root cause:** the reading recognises an edit only as the option's first word, and any hedge word anywhere in
the option vetoes it. Both patches open with a label and a location ("REPOSITORY CODE CHANGE. In
tracker_ui/waiting_panel.py add …"), and a tradeoff ("could") or qualification ("would") follows the patch.
Either cause alone leaves the option a discussion.

**Correction:** `actions.classify` relaxes only those two vetoes, through `actions._patch`, for an option that
is a patch in substance: a file or function; a sentence that, after an optional label and location, orders an
edit whose object is named code; a test file or tests that say what they check; and every other sentence either
a plain scope statement ("This does not change …", "… are unchanged", with no "but", "until" or the like) or
free of the reading's evidence, evaluation and discussion words, of questions, and of words of waiting,
deciding, vagueness or acting outside the repository. "Could" and "would" are allowed outside the edit order;
words of later work only in a sentence labelled as a tradeoff or qualification. A label grants nothing. An
option that the first-word reading already offered is read exactly as before.

**Targeted review.** One reviewer probed this boundary only and reproduced blocking defects in the first
version: it overturned every discussion verdict (so "Hold it until the owner picks …", "Talk to the designer
first" and "not in scope yet" became changes); a loose "no", "without" or "not" before a word counted as ruling
it out ("with no decision yet", "does not touch production data, but run it once on production"); many waiting,
decision and outside-action phrasings were missing; and a file, a name and "Add tests" passed as a patch. The
first version also applied decision and outside-action words to every option, which refused ordinary changes
such as "Fix the production settings loader in settings.py …" that `c4086d3` offered; that was reverted, so an
option that starts with its instruction ("Add backfill_owner() … and run it against production") is still read
as at `c4086d3`. All reproduced inputs are now regression tests. Over every string literal in the repository,
five readings differ from `c4086d3`, all intended: the two UI patches, two other concrete patches, and one
outside-store write that the patch reading refuses.

**Tests:** `test_actions.ConcretePatchTests` and `test_conversation.ConcretePatchFlowTests`. At `c4086d3` the
two UI patches and the engine patch fail; the refusal cases already failed closed there and guard the boundary.
The flow test shows both buttons, a typed "Implement option 2" refused when routing returns option 1, and a
ready candidate for option 2 when it returns 2.

## Step 2 stabilization: seven corrections from the live pilot

Base: `f1d7c2f` (Step 2). One commit. Each correction was reproduced through public behavior on the base
first; the new tests below fail there for that behavioral reason (none from a missing import), and pass
here. Model replies are scripted, with fictional projects.

1. **Typed option numbers.** "Implement option 2" was not bound at all, so routing could pick option 1
   and a candidate for option 1 followed. "Implement option N" and "Implement recommendation N" now
   select displayed item N: a missing or ambiguous number is asked about before any model call, and
   a routing reply with another item, a direct change or an analysis in its place stops before
   planning. `test_conversation.StabilizationTests`.
2. **Structured evidence.** "We assume every item has an owner…" passed the wording rule and reached a
   ready candidate. A guided analysis now records each finding's `basis` and each option's `support`,
   required by the validator for that run, and the hand-off reads only those. Runs recorded before,
   and unguided replies without the structure, keep the wording rule. `test_actions.StructuredEvidenceTests`,
   `test_conversation.StabilizationTests`.
3. **Implementation hints.** Answers with only evaluation, evidence and discussion options still said
   "for example “Implement recommendation 2”". The hint now names only an option read as a supported
   repository change. `test_dashboard_view.WordingTests.test_no_implementation_hint_when_no_option_is_a_change`.
4. **Ranges.** "Challenge findings 2 through 4" focused on finding 2 only. A range (through, thru, to,
   a hyphen or a dash) names every item; findings are shown numbered in `talk` and in Details.
   `test_continuity.StabilizationTests`.
5. **Assumption references.** "The assumption about the unit" went to routing, which sees no findings
   and asked about a unit it could not find. A question naming an assumption by its topic is now a
   read-only analysis resolved against this conversation's recent analyses of the project; two matches
   are asked about. `test_continuity.StabilizationTests`.
6. **After a timeout.** `--new` in the dashboard composer was sent as text and refused as a pending
   turn. The composer now starts a separate request with it; the stopped run stays as recorded, nothing
   is retried, and a timeout suggests a smaller first step. `test_workspace.WorkspaceTests`.
7. **Project notes.** Answers to clarifying questions were saved as project `user_decisions`, which a
   new conversation reads; that is how "the unit is one open rule, per the earlier decision" can arise
   from a clarification. They are no longer saved there, nor in the conversation's decisions file that
   later requests received as `project_decisions`. Files written before are read and never rewritten. Findings stay hypotheses, now with their kind
   ("assumption, not evidence") and their whole qualification instead of the first 300 characters.
   No path promoted an assumption to a verified fact. `test_conversation.StabilizationTests`.

**Targeted review.** One reviewer that did not write the code read the commit against these seven findings
only and probed it. It found 3, 4 and 6 adequate and reproduced gaps that the commit now closes:
an answer that only mentioned "recommendation 1" replaced a typed "Implement option 2" and produced a
candidate for option 1; "option 2, then option 3" and similar were read as option 2 alone; a recorded
basis of "assumed" was ignored when the reply had no support list; "Can you add a guard … for the
assumption about the unit?" was turned into an analysis without routing; any "timed out" error, Git's
included, suggested a smaller model question; clarifications still reached later requests of the same
conversation as `project_decisions`. Each has a regression test. Not changed: "finding 2 to 3 people"
still widens to findings 2 and 3 (read-only focus only); the reported gap after a ready candidate did not
reproduce (the conversation keeps the review as its source, and the question resolved to its assumption).

The final commit's code was run once, on a clean `git archive` export of it, each setup with an isolated
`HOME`. Git 2.25.1 is Ubuntu 20.04's `git 1:2.25.1-1ubuntu3` binary, first on `PATH`:

| Setup | `python -m unittest discover -s tests` |
| --- | --- |
| Python 3.13.18, Git 2.43.0, no Streamlit | 464 run: 391 passed, 0 failed, 0 errors, 73 skipped |
| Python 3.9.25, Git 2.25.1, no Streamlit | 464 run: 390 passed, 0 failed, 0 errors, 74 skipped |
| Python 3.9.25 venv with Streamlit 1.50.0, Git 2.25.1 | 464 run: 462 passed, 0 failed, 0 errors, 2 skipped |

In each of the three setups these exited 0: `python -m rockflow demo`, `python -m rockflow demo --weekly`
and `python -m example.conversations.demo` (seven journeys; the seventh ends in its expected refusal).
`./offline_smoke.sh --check` and `./offline_smoke.sh` passed with Python 3.9.25 and Git 2.25.1. This
table was added afterwards, and nothing but this file differs from the code that was run.

## Step 2: follow-up continuity, guidance selection and provenance, truthful next actions

Base: `9eb4a65` (specialist guidance for analyses). The step is four commits: one for each part, then
one with the corrections from an independent review of those three. The suite ran 328 tests at
`9eb4a65`, 404 after the three part commits and 438 after the corrections. All model replies are
scripted, with fictional projects and identifiers; the dashboard fixture's model and the subprocess
runner are test doubles.

The fourth commit's code was run once, on a clean export, after it was committed:

| Setup | `python -m unittest discover -s tests` |
| --- | --- |
| Python 3.13.18, Git 2.43.0, isolated `HOME`, no Streamlit | 438 run: 365 passed, 0 failed, 0 errors, 73 skipped |
| Python 3.9.25, Git 2.43.0, isolated `HOME`, no Streamlit | 438 run: 364 passed, 0 failed, 0 errors, 74 skipped |
| Python 3.9.25 venv with Streamlit 1.50.0, Git 2.43.0, isolated `HOME` | 438 run: 436 passed, 0 failed, 0 errors, 2 skipped |

On the same export, with Python 3.13.18 and with Python 3.9.25, these exited 0: `python -m rockflow demo`,
`python -m rockflow demo --weekly` and `python -m example.conversations.demo` (seven journeys). The
offline smoke was not repeated for the fourth commit, which changes no adapter code; it passed on the
third. This table was added afterwards, and nothing but this file differs from the code that was run.

**Not run on Git 2.25.1.** Only Git 2.43.0 was available where this step was made, so this record does
not establish compatibility with Git 2.25.1. The step adds one Git invocation,
`git diff --name-only --no-renames -z OLD NEW -- PATHS` in `Engine._changed`, with the flags
`GitRepo.recent` already uses, and `rockflow/git.py` is untouched. Run the suite on Python 3.9 with Git
2.25.1 first on `PATH` and an isolated `HOME` before relying on it there.

Without Streamlit the 72 dashboard UI tests skip by design; the other skips are the existing packaging
skips. Before the review each part commit was also run on a clean export of itself on the same three
setups, with no failure: 361 tests after the first, 376 after the second and 404 after the third.

**Independent review.** Two reviewers that did not write the code read the three part commits and ran
their own probes. Neither found a path by which a read-only request writes, creates a branch or changes
its routing, or by which model-written text reaches a system prompt. They did find one blocking defect
and a number of smaller ones, and the fourth commit corrects them:

- **Next actions.** The reading offered "Implement" for options that are not repository changes: a
  verb counted as its own object ("Test."), everyday and statistical nouns counted as code ("a second
  reviewer", "the weighting variable", "a placebo test"), an abstract "fix the code", a negated or
  deferred change, and letters that only look like an identifier ("pH"). An edit now needs an object
  that is a thing a repository holds, or code named in the option. An evaluation the option says to
  skip is no longer offered as one to plan.
- **Assumption guard.** It ran only on the routed follow-up, so `change --from-analysis` could still
  start from an assessment made only of assumptions, and an assessment that had just been refused was
  attached to the next change described directly. Both are closed. It also refused ordinary options
  for the word "assuming" or for a finding number that belongs to another answer, and read a claim
  that only begins with "Assumed" as a label; a label now needs its delimiter, and the wording rule
  applies only where the assessment labels an assumption. The dashboard hint no longer suggests a
  hand-off that would be refused, and a refusal keeps the candidate the assessment was about.
- **Follow-ups.** Ordinary wording ("the last response", "the code review") could pick one of two
  analyses without a question; a phrase now names an analysis only where it is attached to the item.
  More than 12 named items stranded the turn and repeated the routing call; they are asked about, and
  the routing decision is kept whatever stops. The 12,000-byte bound could be passed by the marks on
  omitted focus items. A cited file too large to read made the re-read rule impossible to meet. A cited
  input outside the commit was reported as unchanged. Answers to the engine's own "which item?"
  questions were saved as project decisions.
- **Guidance.** A text the operator declined ("no methodology review, please") could still be selected
  by the keyword. The selector call could be repeated and take the calls the analysis needed, and a
  rate limit on it fixed the choice for every retry. A run that died right after it was opened looked
  like a record from before selections were recorded. Refreshing an analysis recorded with no guidance
  could come back guided.

A third reviewer then made a targeted check of those corrections against the reported findings, on
Python 3.13.18 with Git 2.43.0: all 86 of its listed probes passed and it confirmed the nine engine and
conversation corrections by reading them. Variants of its own found further wording that was still read
wrongly: an option whose last word only ends like a repository thing ("spot-check", "profile"), "mmHg"
read as an identifier, a change that waits for a definition to be settled, a finding number of another
answer read as this one's, "I would rather not have a methodology review" not read as declining, and
"why not do a methodology review?" read as declining. Those are corrected in the same commit and added
as tests. That last round of corrections has had no independent check. Two readings it reported are left
as they are and are limitations: "update the interviewer script" reads as a repository change, because
"script" is one of the requested examples, and a typed "Implement option N" is tied to the
recommendation only when the routing model treats it as a follow-up.

What the tests cover, by part:

- **Follow-ups.** The five requested messages ("Challenge finding 3.", "Expand on the second
  weakness.", "Why would a blank status count as coded?", "Would Option 1 break historical
  comparability?", "Turn Experiment 1 into a concrete evaluation plan.") on a fictional review;
  references to a finding, an option, an experiment and an assumption; a number that is missing
  (including 0 and 100), a bare ordinal that fits several kinds, more than 12 items, and the same number
  in two recent analyses, each asked about with no analysis call until answered and with routing run
  once, also when something stops meanwhile; wording such as "the review's option 1" or "option 1 of
  the latest answer" settling it without a question, and the same words elsewhere in a sentence never
  choosing an analysis; replies that replace only the item asked about, rule one analysis out, or say
  both; three unclear replies ending in both analyses carried and neither preferred; another project
  and another conversation receiving no follow-up context, with the project's notes as they always
  were; a changed source recorded with the cited files that changed, and a final answer rejected until
  the changed files of the finding in focus are read again; a cited file that can no longer be
  delivered, one that was deleted, and a cited input outside the commit; the context staying within its
  bound with every item whole or named as omitted, including when every focus item is marked omitted
  and for requests outside ASCII; an item the operator names later being carried when the run resumes;
  a scoped absence claim and its qualification arriving unchanged; guidance present and absent on the
  earlier analysis; resume, retry and refresh; an explicit analysis-only follow-up staying read-only; no
  other turn of the conversation being carried; reference clarifications kept out of project notes;
  and the implementation hand-off context being exactly what it was.
- **Selection and provenance.** One order of precedence (trusted host, the operator's own wording,
  the names a reply chose, the keyword); an explicit choice of none, including a declined text, never
  reaching the keyword or a selector; words about the subject of a question not read as a choice; a
  near miss left unguided when the selector says none; unknown names and wrong value types ignored;
  one primary and one declared, non-overlapping complement, with fictional fixture entries; the
  per-text and per-request size limits; the record's id, revision, role, source, digest and suffix
  size, present from the record's first save; the selector call's size, outcome, time and reported
  tokens; a selector that fails, asks for tools, returns text or reroutes, none of which changes the
  action or fails the analysis, and none of which is tried again; the smallest call budget that allows
  a selector call; a rate limit that leaves the choice open for the retry; resume and retry keeping the
  saved words after the registry is given new ones; a missing or altered saved text, or a selection
  that cannot be read, stopping the run with a reason; a run recorded by Step 1 resuming and retrying
  with the revision-1 text, pinned by digest; a refresh keeping the choice, including a choice of none,
  and taking the current revision; and the unguided analysis and routing prompts being byte-identical
  to Step 1, pinned by digest.
- **Next actions.** The four kinds on fictional wording, with the requested examples as given and the
  reviewers' counterexamples by category; kinds recorded with the analysis and used as recorded, with
  an older record read conservatively and never rewritten; the conversation and Details offering the
  same action per option; "Plan this evaluation" and "Plan Experiment N" creating read-only follow-ups
  with no branch or edit; a guided and an unguided option still becoming reviewed candidates, with
  acceptance unchanged; the verification recommendation, the friendly guidance wording and the
  recorded technical detail in Details; a damaged record shown as far as it can be; no new selector,
  mode or page; an assessment resting only on assumptions refused before any candidate exists by the
  routed follow-up, a typed message and `change --from-analysis`, and not attached to a change
  described directly; an option that is worded as resting on an assumption, or cites only such
  findings, refused while a supported option of the same assessment still becomes a candidate; and
  ordinary options that are not refused for a word or for another answer's number.

One-off checks, not committed tests:

- Before the review, the same public calls were run on an export of `9eb4a65` and on the tree of the
  third commit, with one scripted model. A follow-up to a review: before, the analysis received the
  earlier finding only as an unnumbered project note; after, as a numbered analysis with finding 3 in
  focus. An explicit analysis-only question for which the routing reply names the text: before, no
  routing call and no guidance; after, one call and a guided analysis, with no branch either way.
  "Implement the first recommendation" after an assessment whose one finding is an assumption: before,
  the planner was reached; after, the hand-off is refused.
- Sizes, measured from the code of the fourth commit: the routing suffix is 873 bytes (411 before the
  step) and the selector call's instructions are 4,240 bytes; a guided analysis sends 7,401 bytes of
  instructions (7,055 before), 3,980 of them guidance (3,634 before); a follow-up adds 1,179 bytes of
  instructions and at most 12,000 bytes of context, 2,173 for the fictional five-finding review used
  in the tests. With the scripted model the selector call took under 0.01 s; with a real model it is
  one more round trip, recorded per run as `guidance_selection.selector.elapsed_seconds`.

Remaining validation needs a real model and the integration environment: the suite on Git 2.25.1;
whether the routing model treats "Challenge finding 3." and "Turn Experiment 1 into a concrete
evaluation plan." as analyses; whether a follow-up answer keeps the earlier labels and qualifications
and re-reads changed files without being corrected; how often two recent analyses share a number and a
question is asked; whether the selector call names the text for an analysis-only methodology question
and none for an unrelated explanation, and what it adds in time and tokens; whether a runner accepts
the 7.4 KB guided instructions and a 12 KB larger context; whether revision 2 of the text changes the
quality of a review; whether real findings carry the "Assumed:" label in a form the guard reads; and
how real option wording falls into the four kinds, in particular how often a real code change is
worded so that no Implement button appears.

## Specialist guidance for analyses: methodology review

Base: `9b5fefa` (Stage 2). At `9b5fefa` the suite ran 308 tests. This change adds 20. All model
replies are scripted, with fictional projects and identifiers; the subprocess runner is a test
double.

| Setup | `python -m unittest discover -s tests -v` |
| --- | --- |
| Python 3.9.25, Git 2.43.0, isolated `HOME`, no Streamlit | 328 run: 266 passed, 0 failed, 62 skipped |
| Python 3.9.25 venv with Streamlit 1.50.0, Git 2.43.0, isolated `HOME` | 328 run: 326 passed, 0 failed, 2 skipped |
| Python 3.13.18, Git 2.43.0, no Streamlit | 328 run: 267 passed, 0 failed, 61 skipped |

**Not run on Git 2.25.1.** A Git 2.25.1 build could not be used in the environment where this
change was made, so this record does not establish compatibility with Git 2.25.1. The change
adds and edits no Git invocation, and `rockflow/git.py` is untouched. Run the suite with Git
2.25.1 first on `PATH` and an isolated `HOME` before relying on it there.

Without Streamlit, the 60 dashboard UI tests skip by design; the other skips are the existing
packaging skips. On Python 3.9.25 and on Python 3.13.18, both with Git 2.43.0, these all exited
0 and left the checkout unchanged: `python -m rockflow demo`, `python -m rockflow demo --weekly`,
`python -m example.conversations.demo` (now four journeys), `./offline_smoke.sh --check` and
`./offline_smoke.sh`.

Fail before, pass after, through the public `talk` entry point:
`test_routing_reply_may_name_guidance_for_an_analysis` fails on `9b5fefa` by assertion, with exit
status 1 and "Stopped: intake returned invalid responses: Expected fields action with optional
fields (none)." It passes with the change. The other new tests need the new module or the new
scripted journey, so on the base they fail to import and are not offered as proof.

The 20 new tests cover: every text within 3,600 bytes, plain ASCII, with no link or command,
and with a slot for every reply field the analysis validator requires; only registry names
surviving a reply or an edited record, at most two; the keyword matching "methodology" and not
the documented "Analysis only. ... Recommend three approaches" request or a question about a code
method; an unguided analysis sending the same prompt as before and recording nothing new; a
guided analysis changing only the system prompt, with its size in each `model_call` event and,
for the same request, a context identical call for call; resume and retry using only the
recorded names, so a text named by intake survives a clarifying question and an earlier run
recorded without one gains none; the routing prompt listing the texts only while one is
registered; a routing reply that names a text on a change, a follow-up or a question being
handled as before, with the numbered-option guard still firing; an explicit analysis-only
message making no routing call while the keyword decides; a refreshed assessment keeping its
text; the full journey from a guided methodology review, with labelled findings and an
"Experiment 1:" open question saved only as hypotheses, to "Implement the second
recommendation" as a reviewed candidate with an executed check and an unchanged base branch; a
longer system prompt reaching the fake runner through the unchanged subprocess adapter with a
byte-identical context file; and the dashboard's guidance wording.

An independent review of the diff, by a reviewer that did not write it, found nothing blocking.
Its wording and test findings were applied before these runs. It reproduced the fail-before
result on an export of `9b5fefa`.

One-off check, not a committed test: the dashboard, driven headlessly with Streamlit 1.50.0 on
Python 3.9.25, showed "Guidance: methodology-review" in the answer details of a guided analysis
and no such line for an unguided one. The committed dashboard test covers the wording helper only.

Remaining validation needs a real model and the integration environment: whether the routing
model names the text for a methodology question that lacks the word "methodology"; whether the
runner accepts the longer analysis instructions (about 7 KB against at most 3.7 KB before);
whether a guided answer is better than an unguided one on real source; reply size against output
limits, including the review step of a change built from a guided analysis; and token use per
guided review.

## Dashboard Stage 2: Settings (appearance, projects, models) and stable project identity

Base: `dd21f07` (Stage 1 cleanup). At `dd21f07` the suite ran 248 tests: on Python 3.9.25 / Git
2.25.1 without Streamlit 201 passed and 47 skipped; with Streamlit 1.50.0, 246 passed and 2
skipped. All model replies are scripted, with fictional projects, models and identifiers; the
dashboard fixture's model and the subprocess runner are test doubles.

| Setup | `python -m unittest discover -s tests -v` |
| --- | --- |
| Python 3.9.25, Git 2.25.1, isolated `HOME`, no Streamlit | 308 run: 246 passed, 0 failed, 62 skipped |
| Python 3.9.25 venv with Streamlit 1.50.0, Git 2.25.1, isolated `HOME` | 308 run: 306 passed, 0 failed, 2 skipped |
| Python 3.13.18, Git 2.43.0, no Streamlit | 308 run: 245 passed, 0 failed, 63 skipped |

Without Streamlit, the 60 dashboard UI tests skip by design; the other skips are the existing
packaging skips. On Python 3.9.25 / Git 2.25.1 these all exited 0 and left the checkout
unchanged: `python -m rockflow demo`, `python -m rockflow demo --weekly`,
`python -m example.conversations.demo`, `./offline_smoke.sh --check` and `./offline_smoke.sh`.

The 60 new tests cover: every preset and accent loading, contrast in every combination, colors
defined only in `theme.py`, appearance persisting across a restart without touching any Streamlit
configuration; registering with a preview, all problems reported together, inconclusive detection
inventing no command, pytest detection, edits with backups, CLI registrations edited in place and
still usable by the CLI, unregistering deleting nothing and registering again restoring the
history; model add, edit, remove, default and Automatic; duplicate, invalid and undeclared entries
rejected together; removed and edited models kept by waiting tasks; Model Test success and failure
without records; overrides reaching every role including review, and old behavior when unset;
backups, atomic writes, rollback of a failed second write, no rewrite of a broken list, writes
refused while a task runs; stable identity, notes kept across edits, explained read-only
conversations, blocked acceptance after a base change, and old records still readable. The
Streamlit tests drive Settings from the gear through each section, both from the app file and from
the notebook entry point, and one checks `appearance.css`'s colored-text values against the
installed Streamlit.

Fail-before, through public behavior present at `dd21f07` and on this change:

| Behavior | `dd21f07` | This change |
| --- | --- | --- |
| Project notes after a hand edit of the checks | `[]` (orphaned under the old policy) | the decision recorded before the edit |
| Answering a waiting CLI conversation after a write-scope edit | refused: "configuration changed" | refused, naming "the read or write scope" |
| Dashboard status of a conversation after a checks edit | "Started under earlier settings" | the same, plus "Since then the checks changed" |
| `api_types` in the subprocess adapter's options | refused as an unknown option | accepted; policy unchanged |
| A model choice with a `timeout` override | refused | accepted; the bound adapter uses it |

Continuing a conversation is still decided by the unchanged policy comparison in both versions.

Real browser (Chromium via Playwright, Python 3.9.25, Streamlit 1.50.0, Git 2.25.1, the launcher's
`--demo`, scripted delay 1.5 s per model call, plus one new fictional repository): 11 of 11
checks passed.
1. Settings opens from the gear at the end of the top bar.
2. Back to conversation restores the same conversation with its details panel open.
3. Dark applies at once (background `#f6f3ed` to `#1b1a18`) and survives a reload.
4. A project is previewed, registered, edited, unregistered and registered again; the repository's
   commit and status were unchanged afterwards.
5. A model is added, and another removed.
6. Configuring Automatic's questions model changed the next answer's header to that model.
7. Model Test passed for a served identifier and failed with the runner's refusal for another.
8. While a task ran, Settings said why, Unregister and Test were disabled, and Appearance was not.
9. A clarification, acceptance through the dialog and the sandboxed preview still worked.
10. No horizontal scrolling in four presets, in the conversation and in Settings, at 1280, 1440
    and 1920 px.

Neither server logged a page error or made a request beyond the local server, and nothing was
written to the user's home. Screenshots of every preset (conversation, panel, diff, previews,
menus, drop-downs, dialogs, Settings forms with problems, keyboard focus) were reviewed by eye.

Streamlit 1.50.0 reads its native theme once, at server start, so Light (Concept A) stays the
native theme and the other presets are CSS over native elements, using `data-testid`,
`data-baseweb` and `st-key-*` hooks only. Found and handled in the browser:
- Colored text (`:green[●]`, `:gray[…]`) carries an inline color from Streamlit's light palette.
  It is matched by those values, which are specific to 1.50.0; a test compares them with the
  installed Streamlit, and if they change, colored text keeps Streamlit's own colors.
- The help-icon stroke and a chat-input wrapper are painted by Streamlit with more specific rules
  or without a test id; they needed `!important` and a child selector.
- Dialogs and drop-down menus render outside the app container, so their rules are not scoped to it.

Not restyled: Streamlit's own tooltip bubbles (dark on every preset, readable), its toolbar menu
and its spinners. A candidate's HTML preview keeps the candidate's own styling. On a full page load
the native Light theme can show for a moment before the stylesheet arrives. Muted text is at least
4.5:1 on every background of every preset. For Light, Concept A's muted label color `#8b8478`
(3.3:1 on the page) was darkened in the same hue to `#6f6a60` (4.85:1 on the page, 4.52:1 on
the soft panel, 5.29:1 on inputs); the native theme values in `config.toml` are unchanged.

Not exercised: a real model runner, a private adapter's `capabilities()` and model resolution,
real provider output capacities, and the integration host's Streamlit setup.

## Stage 1 final cleanup: short evidence, proof categories, response diagnostics, notebook copy

Base: `rockflow-dashboard-stage1` at `034a810` (219 tests). All model replies are scripted, with
fictional projects and requests.

| Setup | `python -m unittest discover -s tests -v` |
| --- | --- |
| Python 3.9.25, Git 2.25.1, isolated `HOME`, no Streamlit | 248 run: 201 passed, 0 failed, 47 skipped |
| Python 3.9.25 venv with Streamlit 1.50.0, Git 2.25.1, isolated `HOME` | 248 run: 246 passed, 0 failed, 2 skipped |
| Python 3.13.18, Git 2.43.0, no Streamlit | 248 run: 202 passed, 0 failed, 46 skipped |

Skips are the 45 dashboard UI tests without Streamlit plus the existing packaging skips. On
Python 3.9.25 / Git 2.25.1 these all exited 0 and left the checkout unchanged:
`python -m rockflow demo`, `python -m rockflow demo --weekly`,
`python -m example.conversations.demo`, `./offline_smoke.sh --check` and `./offline_smoke.sh`.

Fail-before, through behavior present at `034a810` and on this change:

| Behavior | `034a810` | This change |
| --- | --- | --- |
| Intent of "Shorten reviewer explanations in the conversation" | unstated, so `bug_fix` | `feature` |
| Stylesheet-only candidate, wording silent | `bug_fix` | `new_feature`, `intent_source` `presentation_only_diff`, status unchanged |
| Identical cut-off JSON reply, `invalid_responses` 5 | 5 plan calls, no cause named | 2 calls, "same reply again" and the missing `finish_reason` named |
| Cut-off JSON with `finish_reason` `length`, budget 5 | 5 calls, `likely_truncation` | 2 calls, `output_limit` |
| Runner usage `{"inputTokens", "outputTokens"}` and an extra `stop_reason` field | dropped silently | counted; `stop_reason` reported as unmapped |
| Runner `finish_reason` `MAX_TOKENS` | accepted as a normal reply | stopped as `output_limit` |
| Conversation after a passing review | reviewer's full paragraph in the chat | one line each, plus "1 thing worth knowing in Details" |
| "… Explain the options only. Don't change anything." | three Do option buttons | none; how to go ahead is shown |

"Improve how implementation options appear" was already a feature at `034a810`, because
"implementation" matches the existing feature wording. A recoverable timeout is still retried.
An output limit reported by the runner itself was already a single call, and still is.

Real browser (Chromium via Playwright, Python 3.9.25, Streamlit 1.50.0, Git 2.25.1):
- `python -m rockflow.dashboard --demo`: 14 of 14 checks passed.
  - The conversation showed "Checks 8 tests passed, 1 skipped / Review Passed / Proof ● No
    before/after test expected / 1 thing worth knowing in Details" and not the reviewer's
    paragraph, which was complete in the Review detail.
  - The explanation-only question showed no Do buttons or "recommended" tag, kept the options
    and their tooltips, and changed the placeholder to "Ask a follow-up question…". A typed
    "Implement recommendation 2" produced a ready candidate.
  - There was no horizontal scrolling.
- Notebook working copy written by `--write-notebook` into a directory outside the checkout,
  with its cell run by the plain `streamlit run` command from that directory: 2 of 2 passed,
  with the Concept A theme from the config written beside it.

Neither server logged a page error or made a request beyond the local server. A simulated
platform save of outputs and metadata into a working copy inside a Git checkout left
`git status` clean.

Not exercised: a real model runner's usage and finish-reason shapes, and a real notebook
platform's save behavior.

## Dashboard Stage 1 revision: full-width layout, notebook entry point, generated theme config

Base: `rockflow-dashboard-stage1` at `3242c3a`. Only `rockflow/dashboard/`, tests and docs changed;
the engine, `rockflow/workspace.py`, model routing, adapters and record formats are untouched.
All model replies are scripted (fictional fixture).

| Setup | `python -m unittest discover -s tests -v` |
| --- | --- |
| Python 3.9.25, Git 2.25.1, isolated `HOME`, no Streamlit | 217 run: 176 passed, 0 failed, 41 skipped |
| Python 3.9.25 venv with Streamlit 1.50.0, Git 2.25.1, isolated `HOME` | 217 run: 215 passed, 0 failed, 2 skipped |
| Python 3.13.18, Git 2.43.0, no Streamlit | 217 run: 177 passed, 0 failed, 40 skipped |

Without Streamlit, the 39 dashboard UI tests skip by design. The other skips are the existing
packaging skips. The 36 new tests run every app test twice, once from the script file (as
`streamlit run` and the launcher execute it) and once from the notebook's two-line cell. They
also check that importing `main` shows nothing and calling it runs the page, and that the
dashboard reads `ROCKFLOW_DASHBOARD_HOME`. Streamlit's own config loader, started in the
checkout, must return exactly the generated theme. A real server must come up healthy through
both the module launcher (started from another directory) and `streamlit run
rockflow/dashboard/app.py`. Without Streamlit they check that the theme flags and the generated
`config.toml` match `theme.py`, that the checked-in file is current, that `--write-config`
refuses another application's file and `~/.streamlit/config.toml`, and that the notebook holds
only the two-line cell.

Real browser (Chromium via Playwright, Python 3.9.25, Streamlit 1.50.0, Git 2.25.1, 0.5 s scripted
delay), with two servers:
- `python -m rockflow.dashboard --demo`: 32 of 32 checks passed. No sidebar. The top bar
  works. The theme matched (background `#f6f3ed`, text `#23201b`, serif headings at 19.5 px).
  The conversation was centered at 820 px. The composer sat 15 px below a short reply, with no
  bordered frame taller than 400 px. The panel opened in two columns and closing it restored
  the centered conversation. Acceptance worked through the dialog. Long Chats titles stayed on
  one line with an ellipsis. Selecting a chat showed it. Chats closed on an outside click and
  on Escape. History showed status, time and conversation and opened a task with its panel.
  Notes opened in the panel. There was no horizontal scrolling at 1280, 1440 and 1920 px. The
  project switch worked and the model picker sat beside the composer.
- A notebook Preview App simulation: the notebook's cell written out as a script outside the
  checkout, started with the plain `streamlit run` command from the checkout root, with the
  checkout on `PYTHONPATH` and no theme flags. 7 of 7 passed: the same theme values from
  `.streamlit/config.toml`, no sidebar, the top bar, and a question answered end to end.

Neither server logged a page error or made a request beyond the local server.

Observed limitation: in Streamlit 1.50.0 a popover's open state lives only in the browser
(trigger click, outside click, Escape). After a selection inside Chats or History, the page
behind updates but the list stays open until the next click elsewhere.

Not exercised: a real notebook platform's Preview App, its working directory, and how it sets
environment variables. Also not exercised: a real model runner.

## Dashboard Stage 1: model choice, recorded acceptance, eligibility, proof reason codes

Base: `main` at `770fa44` plus the approved mockup commit `e978a3e`. At
`e978a3e` the suite ran 129 tests on Python 3.9.25 / Git 2.25.1: 127 passed,
2 skipped. Every model reply in these runs is scripted. The dashboard fixture's
model is a test double. Git, worktrees, checks, review records and
fast-forwards are real.

| Setup | `python -m unittest discover -s tests -v` |
| --- | --- |
| Python 3.9.25, Git 2.25.1, isolated `HOME`, no Streamlit | 181 run: 170 passed, 0 failed, 11 skipped |
| Python 3.9.25 venv with Streamlit 1.50.0, Git 2.25.1, isolated `HOME` | 181 run: 179 passed, 0 failed, 2 skipped |
| Python 3.13.18, Git 2.43.0, no Streamlit | 181 run: 171 passed, 0 failed, 10 skipped |

Without Streamlit, the nine `test_dashboard_app` tests skip by design. The other
skips are the existing packaging skips described in the next entry: two where
the interpreter or venv has no wheel to copy, one on Python 3.13. The 52 new
tests cover model selection, the subprocess `api_type` field, acceptance
recording and eligibility, proof reason codes, the workspace API, view wording,
the preview sanitizer, the launcher, and the app through Streamlit's AppTest.

On Python 3.9.25 / Git 2.25.1, each of these exited 0:
`python -m rockflow demo` (attempt 1 `save-flow=1`, attempt 2 `save-flow=0
review=pass`), `python -m rockflow demo --weekly`, `python -m
example.conversations.demo` (three journeys, source branches unchanged),
`./offline_smoke.sh --check` and `./offline_smoke.sh`.

Fail-before evidence:
- The new engine tests, run against `e978a3e`: 26 of 39 errored, each on API
  that does not exist there (`acceptance_status`, `for_model`, `reason_code`,
  `actor`, the `acceptance` record). That shows the features are new. It is not
  behavioral proof.
- Accepting while another process holds the run lock, through `accept()` only:
  `e978a3e` fast-forwarded `main`. This branch refuses with `Already active`
  and leaves `main` unchanged.
- A `projects.json` entry without `config`: the app before the fix raised an
  uncaught exception. Now the page shows the problem.
- The launcher before the fix started Streamlit in the caller's directory.
  `test_runs_from_the_checkout_never_the_callers_directory` failed there.
- A full run failed once with `'accepted' != 'target_moved'`. Two identical
  candidates committed in the same second share one commit, so accepting one
  accepted both. The test now builds different candidates and asserts that.

In a real browser (Chromium via Playwright, viewport 1440×900), the dashboard
ran from `python -m rockflow.dashboard --demo` with Python 3.9.25, Streamlit
1.50.0 and Git 2.25.1. It was started from a directory holding decoy `rockflow`
and `example` packages that abort on import, and neither was imported. 19 of 20
scripted checks passed. These covered options and follow-up, every detail tab,
acceptance through the dialog, a clarification with a chosen model, review
blocked then Continue, sandboxed previews and continuing from one,
moved-target explanation, notes, and the second project. The failing check
sampled the header once, 400 ms after Enter. A polling probe with a 0.5 s
scripted delay then saw `Investigating`, `Checking`, `Implementing`,
`Checking · Independent review` and `Review blocked`, with the composer
disabled while live. The page had no script errors and made no requests
beyond the local server.

Not exercised: a real model runner or private adapter, including `for_model()`,
real deployments, and a runner's handling of `api_type`. Also not exercised:
Streamlit on the integration machine, several browsers acting at once, and Windows.

## Offline editable-install test: PEP 517 case without wheel in the fresh venv

The integration environment's test interpreter has pip 22.2.2, a local build of
setuptools 68.0.0 and wheel 0.41.0. A venv that `venv.EnvBuilder(with_pip=True)`
creates gets pip 22.2.2 and setuptools 58.1.0 from ensurepip, without wheel
and without a `bdist_wheel` command. At `a7132e0` and again at `2389257`, the
`--use-pep517` case of `test_offline_editable_install_runs_from_any_directory`
failed there with `invalid command 'bdist_wheel'` (127 passed, 1 failed at
`2389257`).

Cause, read from setuptools 58.1.0: pip 22.2.2 with `--use-pep517` asks the
backend for metadata through `prepare_metadata_for_build_wheel`. That runs the
`dist_info` command, which calls `get_finalized_command('bdist_wheel')`
(`setuptools/command/dist_info.py`). Before setuptools 70.1, only the wheel
package provides `bdist_wheel`. Setuptools 58 has no `build_editable` hook, so
after the metadata step pip 22.2.2 installs through `setup.py develop`.
Setuptools 64 to 70.0 need `bdist_wheel` for the PEP 660 build instead.
`2389257` copied wheel only when `build_editable` existed, so it never copied
for setuptools 58. Its record of the integration venv having setuptools 68.0.0
was wrong: that is the test interpreter's version, not the venv's.

Fix, test-only: the documented install still runs in the venv exactly as
created. Before the PEP 517 case, a probe in the venv checks whether its
setuptools resolves `bdist_wheel`. If it cannot, the test copies the wheel
distribution that the test interpreter already has into the venv's
site-packages. It copies from the file record when there is one. Without one,
as with system packages that strip it, it copies the metadata and the
top-level packages that the metadata names. The test interpreter's environment
is only read. The PEP 517 case now asserts that pip prepared metadata through
the PEP 517 hook (`metadata (pyproject.toml)`). Where setuptools has
`build_editable`, it also asserts a PEP 660 install
(`__editable__.rockflow-*.pth`). If no local wheel exists, the case fails with
a message that names it. It is not skipped.

Reproduction: copies of Python 3.9.25 whose ensurepip bundles pip 22.2.2 with
setuptools 58.1.0 (as reported for the integration venv) or 68.0.0. Each ran
the suite from a venv with setuptools 68.0.0 and wheel 0.41.0 (58.1.0 case) or
wheel 0.41.0 (68.0.0 case), with Git 2.25.1 first on `PATH` and an isolated
`HOME`. The fresh venv in the 58.1.0 case listed pip 22.2.2 and setuptools
58.1.0 only, and `bdist_wheel` was an invalid command. At `2389257` the test
failed there with the reported error.

| Setup | `python -m unittest discover -s tests -v` |
| --- | --- |
| Integration-like: venv pip 22.2.2 / setuptools 58.1.0 / no wheel; test interpreter setuptools 68.0.0 / wheel 0.41.0; Python 3.9.25; Git 2.25.1 | 129 passed, 0 failed, 0 skipped |
| Venv pip 22.2.2 / setuptools 68.0.0 / no wheel; test interpreter wheel 0.41.0; Python 3.9.25; Git 2.25.1 | 129 passed, 0 failed, 0 skipped |
| Python 3.9.25, stock ensurepip (setuptools 79.0.1), no wheel on the test interpreter, Git 2.25.1 | 127 passed, 0 failed, 2 skipped |
| Python 3.13.18, Debian wheel 0.42.0 without RECORD, Git 2.43.0 | 128 passed, 0 failed, 1 skipped |

The stock 3.9 skips are the two wheel-copy checks, because that interpreter
has no wheel to copy. Its setuptools 79 includes `bdist_wheel`, and both
install cases ran. The 3.13 skip is the existing editable-install test,
because ensurepip on Python 3.12+ gives a venv no setuptools.

In the integration-like setup:
- The documented case used legacy metadata, then `setup.py develop`.
- The PEP 517 case used the PEP 517 metadata hook, then `setup.py develop`.
- With `2389257`'s condition restored, the new regression test and the PEP 517
  case both failed.
- The packaging tests passed with a wheel whose RECORD was deleted.
- A test interpreter without wheel failed the PEP 517 case with the explicit
  message.
- Checksums of the test interpreter's venv and its base site-packages were
  identical before and after.

Limitation: with setuptools 58 in the venv, neither case is a PEP 660 install.
`setup.py develop` puts the checkout root on `sys.path`, so the integration
test there cannot detect a `console()` that stops adding the checkout root.
`test_console_adds_the_rockflow_root_but_never_the_callers_directory` still
checks that directly. With the checkout-root lines removed from `console()`,
that unit test failed in both setups. In the setuptools 68.0.0 venv the PEP 660
case also failed, with `Could not import model adapter private_probe:Probe`.

The same setuptools range affects the documented command outside this test.
With pip 23.1 or later, pip uses PEP 517 when wheel is missing, and
`pip install --no-build-isolation -e .` failed the same way with pip 23.1 and
setuptools 68.0.0. The README says so. Pip 22.2.2 uses `setup.py develop` there
and is unaffected.

The integration environment's interpreter build and its locally built setuptools
were not exercised.

## Usability: installable command, commit messages, proof categories, register errors

Base: `main` at `0fd0cb4`, which passed 111 tests on both version pairs below
before any change.

| Command | Python 3.9.25 / Git 2.25.1 | Python 3.13.18 / Git 2.43.0 |
| --- | --- | --- |
| `python -m unittest discover -s tests -v` | 126 passed, 0 failed, 0 skipped | 125 passed, 0 failed, 1 skipped |
| `python -m rockflow demo` and `demo --weekly` | Passed | Passed |
| `python -m example.conversations.demo` | Passed | Passed |
| `./offline_smoke.sh --check` and `./offline_smoke.sh` | Passed | Passed |

The skip is the real offline editable-install test: Python 3.12+ ensurepip
gives a fresh venv no setuptools. On 3.9 it installed with
`--no-build-isolation`, both as documented and as PEP 660. It then ran
`rockflow` and `python -m rockflow` from an unrelated directory. A change
completed through a private adapter kept beside the package, while a
same-named module in the calling directory was ignored. With the checkout-root
line removed from `console()`, the PEP 660 case failed with
`Could not import model adapter`.

A separate offline matrix (`--no-index`, fresh venvs) installed with
`--no-build-isolation` on Python 3.9 with pip 23.0.1 and setuptools 58.1.0, pip
23.0.1 with setuptools 80.9.0, and pip 25.3 with setuptools 80.9.0 (with and
without wheel). It also installed on Python 3.13 with pip 25.3 and setuptools
80.9.0. Plain `pip install -e .` worked offline only with pip 23. pip 25.3
tries to download setuptools into an isolated build environment, so there is
no `pyproject.toml`; with one, offline plain installs fail on every pip. Debian's
patched system setuptools 68 failed in a venv (`install_layout`), unrelated to
this project.

Against the base engine the new and changed tests fail, mostly because the
fields and functions they check did not exist. Registration with a misplaced
`--config`, conflicting `--checks-from`/`--suite`, and an invalid `--python`
stopped at one argparse error about `--model-config`; it now lists all five
problems. The demo commit subject changed from the truncated request
`Require username when saving.` to the implementer's summary
`Check username before reading or writing the register`.

Two existing expectations changed by design. A request with no fix wording
whose tests import an API only the candidate defines is now
`not_applicable` / `new_feature`, previously `not_demonstrated` with advice to
restructure the tests. Both remain no proof with empty `fail_to_pass`. A
fix-worded variant was added and keeps `not_demonstrated`.

Model decisions were scripted. Live providers, private adapters, the
integration environment's pip and setuptools, and real model summaries were
not exercised.

## Proof of fix for subTest regressions

A live run reported `not_demonstrated` although seven new tests failed 18 times
on the original source and passed on the candidate. A scripted fictional
reproduction in `tests/test_proof_of_fix.py` uses a `register`-shaped check:
`discover -s tests`, a baseline run, and `protected_paths` listing only the test
file that existed before. It produced the same record: baseline check 24
tests, candidate 31, `fail_to_pass: []`, `pass_on_both: []`.

Causes found with scripted runs before any engine change:

- The parser read only verbose status lines. On every Python version, a test
  whose failures all occur in `subTest` blocks never gets a status line. On
  Python 3.9 the next test continues that unfinished line, so its status was
  lost too, or, after a docstring line, credited to the wrong test. On 3.9 the
  original engine reported a test that errored on the baseline as
  `fail_to_pass` and missed the test that really failed.
- Proof runs re-ran the whole suite. At live scale on Python 3.11 and 3.13 the
  baseline output exceeded the local runner's 12,000-byte tail, which dropped
  the new module's status lines.
- Ruled out: the paired baseline run already executed the candidate's tests
  (31 tests, `failures=18`); the 24 tests came from the separate baseline
  check. Ruled out: `protected_paths`/`source_patterns` play no part in proof
  selection. The same unlisted module with plain assertions was demonstrated
  before the change.

The fix counts failures and errors from unittest's failure listing, parses
3.9's continued lines, narrows each paired run to the changed module, and
requires every reported error to be attributed before a failure counts.
Afterward the reproduction records `demonstrated` with six `fail_to_pass`
methods totalling 18 failures, `test_plain` passing on both, and 7 tests run on
each side. New tests also cover import, setUp, setUpClass and mixed
subtest errors, skips, a timed-out baseline run, truncated output, an
undiscovered module, and transcripts in both output formats.

| Command | Python 3.9.25 / Git 2.25.1 | Python 3.13.18 / Git 2.43.0 |
| --- | --- | --- |
| `python -m unittest discover -s tests -v` | 111 passed, 0 failed, 0 skipped | 111 passed, 0 failed, 0 skipped |
| `python -m rockflow demo` and `demo --weekly` | Passed | Passed |
| `python -m example.conversations.demo` | Passed | Passed |
| `./offline_smoke.sh --check` and `./offline_smoke.sh` | Passed | Passed |

`tests/test_proof_of_fix.py` also passed on Python 3.11.18 and 3.12.3 with
Git 2.43.0. Against the previous engine the reproduction failed on 3.9 and
3.13 (`'not_demonstrated' != 'demonstrated'`), and the misattribution test
failed on 3.9. Git 2.25.1 was the Ubuntu `2.25.1-1ubuntu3.14` build, first on
`PATH` with an isolated `HOME`. Model decisions were scripted. Live providers,
private adapters, and the integration environment were not exercised.

## Consolidation onto main

`main` was consolidated from `engineering-pilot-refinements` at `80613821`.
On top of that engine: sanitized documentation and messages, a
provider-neutral rate-limit classifier, `.gitignore`, and reconciled
`CLAUDE.md` and `AGENTS.md`. Engine behavior is otherwise unchanged.

Each run used a clean export of the consolidation commit, an isolated `HOME`,
and the stated Git first on `PATH`. Python 3.9.25 and Git 2.25.1 were built
from their upstream release tags.

| Command | Python 3.9.25 / Git 2.25.1 | Python 3.13.18 / Git 2.43.0 |
| --- | --- | --- |
| `python -m rockflow --help` | Passed | Passed |
| `python -m unittest discover -s tests -v` | 101 passed, 0 failed, 0 skipped | 101 passed, 0 failed, 0 skipped |
| `python -m rockflow demo` and `demo --weekly` | Passed; weekly reported `[1, 1]  confirmed=True` | Same |
| `python -m example.conversations.demo` | Three journeys completed; source branches unchanged | Same |
| `./offline_smoke.sh --check` and `./offline_smoke.sh` | Passed | Passed |
| `./live_smoke.sh --check` without runner options | Exit 1 with configuration guidance, as intended | Same |

The rate-limit change was shown fail-before/pass-after. With a generic and a
module-qualified `RateLimitError` name, the previous classifier reported a
runner exit with code 7 and the new one reports a retryable rate limit. The
previously recognized exception name still matches.

Static checks covered code the suite may not reach. Every module compiles
under Python 3.9.25. No 3.10+ standard-library use was found; the one
`X | Y` annotation is deferred by `from __future__ import annotations`.
Every Git subcommand and flag combination found in the engine was accepted
by Git 2.25.1. Git 2.25.1 exits with a fatal config error when the global
config sets `gpg.format = ssh`, so these runs isolated `HOME`.

Model decisions were scripted. Live providers, private adapters, and the
integration environment were not exercised.

## Engineering improvements after Pilot 2

The full suite passed all 101 tests on Linux with Python 3.9.25 and Git 2.25.1,
and with Python 3.12.14 and Git 2.56.1. Both offline demos completed, and
`bash offline_smoke.sh` passed using the subprocess fixture.

The conversation regressions used real Git trees and unittest discovery.
They observed the same public boundary assertion fail before the fix and pass
afterward, including a test with a docstring. A baseline import error produced
`not_demonstrated`. After a malformed review and a capacity change, recovery
reran checks and review on the same tree in a different worktree. A write-scope
change was refused. The substantive-block scenario retained its original
findings through a malformed re-review. The recommendation handoff exercised
a selected alternative after restart. Candidate explanations received the
pinned diff, and a search alone was insufficient when Git function context
exceeded the budget.

Model decisions and runner metadata were simulated. Use the live validation
scenarios in [SUBPROCESS_RUNNER.md](SUBPROCESS_RUNNER.md#live-validation-scenarios)
to validate private deployment capacity, authentication, recovery, positive proof
and recommendation handoff with live models.

## Git 2.25.1 acceptance

`python -m unittest discover -s tests -v` passed all 97 tests with Git 2.25.1
and Git 2.56.1. Coverage includes acceptance after a candidate explanation,
refusal of dirty or diverged destinations, and preservation of a colliding
ignored file. Both offline demos also passed with Git 2.25.1.

## Engineering pilot refinements

The full suite passed 96 of 96 tests, with zero failures or skips under both
CPython 3.9.25 and 3.12.14 (Linux). Command: `python -m unittest discover -s tests -v`.
Nine new tests cover malformed replies and redaction, provider limits and usage,
pausing at implementation and review, intentional characterization, baseline
import failure, and a same-session analysis, two-batch edit, evidence-grounded
explanation and fast-forward acceptance. The comparison observed the zero
boundary test fail on the original implementation and pass on the candidate;
the negative boundary test passed on both. Dirty, diverged and mismatched
acceptance requests were refused. A fresh session reused typed project notes.

The direct and weekly demos, the three-conversation replay, and the offline subprocess
smoke test also passed. Commands: `python -m rockflow demo`, `python -m rockflow demo --weekly`,
`python -m example.conversations.demo`, and `bash offline_smoke.sh`.

These tests use scripted model decisions and real Git and unittest processes.
They do not exercise a live provider, private project, or production sandbox.

## Recovery and Python repository pilot

`python -m unittest discover -s tests -v` passed all 87 tests on CPython
3.9.25 (102.249 seconds) and 3.12.14 (60.112 seconds), with zero failures
or skips on either interpreter. Git version was 2.56.1 on Linux.

The regression in `tests/test_conversation.py` starts with a candidate that
mistakes negated text for a missing dependency. A scripted reviewer records
two blockers. Separate CLI invocations of `talk continue` exercise an unchanged
candidate, a partial vocabulary fix that retains the defect, and a correction.
An approval of the identical tree and an approval omitting prior findings both
leave the candidate uncommitted. The final reviewer records evidence for each finding. Real
Git worktrees preserve the earlier candidates and leave the base ref untouched.

The flat-repository test in `tests/test_pilot.py` starts without tests or a
manifest. It checks planner contract delivery, rejects a source edit under a
tests-only policy, reports zero baseline tests, and produces a tests-only
candidate. After an explicit fast-forward acceptance, a second registration
protects the established test and package initializer. The implementation run
executes one baseline test and two passing candidate tests. An explicitly
readable local file stays read-only even with an overlapping write pattern.
The explorer regression reads an ignored SQLite schema and row sample plus
untracked text and checks that the database bytes and Git status are unchanged.

The direct and weekly demos produced ready behavioral candidates. The three
conversation journeys completed with their source branches at the starting
commits. The offline subprocess smoke test passed. Model decisions in these
runs were scripted. Git, project subprocesses, SQLite and unittest were real.
Live model quality, the private application, its dependencies and service
integration still require a host-side pilot.

## Check selection, clarification and registration

An integration-environment report for `1ea434c9` describes a successful live model
assessment followed by three failing checks and a product question. On that
exact revision a scripted eager planner selected all three optional checks.
Its context contained only name, kind and always. On a candidate showing
populated dependencies only, waiting failed one of two tests, reopening
errored twice, and missing-only failed its single compact-row test. The
implementation saw the failures and stopped for clarification. The previous
replanner required retaining earlier selections. The fixture's two display
contracts represent alternative recommendations and reopening is independent.

A paused record created with that revision was resumed under the new code
using its original config and session. The result reported the following.

```text
Attempt 1: waiting=1, reopened=1, missing-only=1
Attempt 2: waiting=0  review=pass
  waiting ran 2 tests (0 skipped)
```

With the annotated config the planner's initial three-check selection received
a conflict error before editing. The corrected plan selected waiting. A separate
test changed the requirement after a ready commit, used the reviewed commit as
the next base and ran missing-only. A mandatory hidden check remained selected
during clarification in the legacy-config regression, while its raw output
stayed out of model context.

The registration regression initialized a separate fictional billing repository,
registered its existing trunk and a project venv, and launched the normal CLI
in separate processes. Its pre-existing positive-total test asserted that the
running interpreter was in that venv. The change created a new nested test and
changed the invoice calculation. Actual CLI and diff excerpts follow.

```text
Changed: src/billing/price.py, tests/test_floor.py
Verification: behavioral
  regression (mandatory): Run the project's test suite. baseline passed
Attempt 1: regression=0  review=pass
  regression ran 2 tests (0 skipped)

-    return sum(rows)
+    return max(0, sum(rows))
```

84 tests passed under Python 3.9.23 / Git 2.25.1 and Python 3.12.14 / Git
2.56.1. Both toolchains completed the three conversation journeys, original
direct and weekly demos and subprocess smoke. The model decisions in these
runs were scripted. Git operations, tests and process boundaries were real.
The local live Codex replay stopped at the first intake call with
`failed to initialize in-process app-server client: Read-only file system (os error 30)`.
There was no new live model result or manual implementation in this pass.
The effectiveness of these contracts with a live model and the target
application's suite still needs integration-environment validation.


## Project conversations

The starting revision was `1197ef2414c9078b524ebd535b2fc502c3d6266d`
on `analysis-workflow`, a child of `reliability` at `948417d`.
On that checkout the CLI rejected the follow-up sentence as an invalid
subcommand. Replacing an assessed source file before an explicit cross-project
handoff still produced a ready target change with the original assessment.
Retrying a blocked analysis returned “Start a new analysis for an interrupted
or blocked analysis run.” Conversation tests now cover each case.

| Public CLI journey | Observed result with scripted model decisions |
| --- | --- |
| Tracker assessment and implementation in separate processes | Cited `tracker.py` and `items.json`, gave two options and the ambiguity of a blank field. The follow-up selected the first option, committed the reviewed change and passed two behavioral tests. The resulting CLI view showed `Harbor rollout \| open \| Waiting on: Client sign-off` and `North rollout \| open \| Waiting on: Not recorded`. |
| Direct reopen objective | One message and one change attempt. Two tests covered legacy and newly created items, original creation date, persisted reopen date and rendered text. |
| Rule history to tranche review | The fixture oracle calculated 202, 14 and 216 days for R17, R23 and R31. R17 documented a missing feed at intake, R23 had the feed and R31 recorded no cause. The destination received the original qualifications and revision. Three behavioral tests exercised the actual one-sheet workbook, CSV source rows 2, 4, 5 and 6, and the internal-check, client-question and ready dispositions. |
| Unknown cause | A separate R31 question produced an insufficient-evidence assessment. A regression test confirmed an empty finding set could not initiate a follow-up change. |

Running the fixture acceptance checks against the original apps produced two
waiting-view failures, two reopen errors and one tranche disposition failure.
All seven checks passed on their respective task commits. Only the three
fixture apps and generated run directories were involved. The demo launched a
fresh CLI process for each turn and checked all three original base refs.

The conversation regressions exercise the second recommendation, an invalid
intake reply, explicit analysis-only requests, rerouting to a selected project,
resuming clarification, refresh after source drift, insufficient evidence,
configuration drift, a blocked analysis retry and a fresh retry after the edit
had already passed verification but review failed. The suite also covers
exit-zero checks that discover zero tests. A conversation that has only static
checks or no checks reports that behavior remains unverified and exits 2.

The complete 77-test suite passed in a clean export on both Python 3.9.23 with
Git 2.25.1 and Python 3.12.14 with Git 2.56.1. Both environments completed the
three-journey replay, the original direct and weekly demos, and the offline
subprocess smoke. Replaying with an external model config was also exercised
using the scripted adapter.

The live Codex run stopped on the very first `intake` call with
`Error: failed to initialize in-process app-server client: Read-only file system (os error 30)`.
It produced no model reply, findings, application edits or verification. The
scripted replay executes real Git operations, file changes, conversion and
behavior checks. The larger SQLite fixture's earlier manual reference pass
remains separate from the three journeys here.

In the integration environment, run the fictional demo with `--model-config` and the approved SDK
config first. Check whether the live model selects an appropriate destination,
retains R31's uncertainty and chooses tests that fail on the unfixed behavior.
Then compare original row numbers and cell values with the host template's
CSV export, and inspect one resulting task diff under the host's
version-control workflow. Review model claims against dated records before applying them to
business decisions.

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
handoff through the host SDK remains to be exercised in the integration environment.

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
[SUBPROCESS_RUNNER.md](SUBPROCESS_RUNNER.md) for that evaluation.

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
checks here do not establish integration-host or SDK access.

| Command | Both version pairs |
| --- | --- |
| `python -m rockflow --help` | Passed |
| `python -m unittest discover -s tests -v` | 38 passed, including all 25 original tests |
| `python -m rockflow demo` | Passed after the intended initial behavioral failure and scripted correction |
| `python -m rockflow demo --weekly` | Reproduced twice, repaired through the shared engine, and verified the local task commit |
| `bash -n offline_smoke.sh` and `bash -n live_smoke.sh` | Passed |
| `./offline_smoke.sh --check` and `./offline_smoke.sh` | Passed prerequisites and the full disposable CLI workflow |
| `./live_smoke.sh --check` without live runner options | Exited 1 with missing-configuration guidance |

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

Actual host runner semantics, configured model labels, approved
authentication, and live inference are pending. No host repository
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

The supplied predecessor implementation already implemented worktrees,
exact edits, local check execution, scripted review and a repair loop. The new implementation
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

### Regression hardening on the public synthetic fixtures

Python 3.9.25, Git 2.25.1 and Streamlit 1.50.0 ran 727 offline tests in
five groups (258, 97, 151, 107 and 114). The dashboard group includes
both AppTest entry points. No tests skipped in those groups. Two real
Streamlit server-start tests were excluded. An unfiltered discovery run
was stopped when a dependency attempted an external IP lookup. The
offline AppTests used in-process network test doubles. Hosted deployment,
external model services and interactive browser operation were unverified.

The catalogue test suite runs with
`python -m unittest discover -s tests -p test_literal_regressions.py -v`.
Its fixed source reads an owner-registered literal setting and search
examples. A single request exercised a repeated space, expecting `Blue Moon`.
The same case failed (exit 1) at synthetic tree
`a0bcbfa94b026b41316213fa7933a8ac26e3029e` and passed (exit 0) at
`22444f50d880e30d36399cca9b8c8ff5fa076db7`. The project ref was
unchanged until acceptance. Restoring the old setting produced the first
tree again and a fresh failing run. The chosen recommendation and a
bounded model replan also reached proof without an execution-approval
turn. The suite exercises a 128-example file with the first example
outside the displayed output, overflow, missing or skipped identities,
a reviewed but uncollected method, and a mock check that receives no
call for an unapproved snapshot.

The CLI direct and weekly demos, the conversation replay and the offline
arithmetic smoke example propose executable changes. All stopped at
execution review. The weekly baseline really failed twice. These scripts
did not demonstrate unattended source-code verification. Lifecycle
tests for unrelated features use a scripted operator on temporary
repositories and exercise real tree-bound approvals. Only the catalogue
data path demonstrates unattended candidate checking. Existing checks
can report individual results without establishing full fixture coverage
or proof of a requested fix.
