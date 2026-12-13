# Independent review: request-scope confirmation for explicit string examples

| | |
| --- | --- |
| Candidate branch | `review/rockflow-request-scope` |
| Candidate commit | `fa5e834d63339555ceaac17e2112a7c6bc054390` |
| Candidate tree | `a674eb36a2a5f2340e5de33f9b325c6b85016dfb` |
| Sole parent | `0cb50a793fa52ec89419fe1de56e5ff6231acdda` |
| Verified | Fetched from GitHub. The branch tip equals the commit. `git cat-file -p` shows exactly this tree and one parent. |
| Environment | Python 3.9.25, Git 2.25.1 (built from source), Streamlit 1.50.0, isolated `HOME`. Built-in `LocalRunner`. Scripted model for intake, plan, implement and review. |

## Verdict: GO for a disposable hosted Studio pilot

The change fixes the reported loss. On the parent, answering intake's scope question discarded the requested-example proof even though both tests failed before and passed after. On the candidate, **Use these exact examples in this project** keeps it, and the dashboard reaches the normal Accept with the measured before and after values for both calls. The target does not move.

Typed, revised or ambiguous answers, stale or replayed confirmations, edited records and missing evidence did not authorize Accept in any probe. I found no blocker. The pilot conditions from the previous review still apply:

- the default `LocalRunner`, with no injected runner;
- a mandatory visible `unittest discover` check;
- no registered `regression_cases`;
- an exact double-quoted request;
- fresh requests rather than resuming old stopped runs.

## Setup

A fictional "orchard" project with `slate.py` and `amber.py`, each `def tidy(value): return value.lower()`, and an unrelated passing test. The check is `onboarding.regression_check(...)`, the `register` default: `-m unittest discover`, mandatory, visible, baseline. There is no registration. The candidate changes both functions to `value.strip().lower()` and adds `tests/test_tidy.py` with one direct `assertEqual` per example. Intake returns `{"question": "Are slate and amber both modules in the selected orchard project?"}` on the first turn.

Request: `Fix slate.tidy("  Fern  ") to return "fern" and amber.tidy("  Moss  ") to return "moss".`

The probe drove the real `rockflow/dashboard/app.py` through Streamlit AppTest, with background tasks on the real `RUNNER`. Final Accept was never pressed.

## Tested

### Parent `0cb50a7`: the answer loses the proof (reproduced)

1. The intake question is shown and no scope button exists. I typed "Yes, slate and amber are both modules in this project."
2. Execution approval was offered once and approved.
3. Record: `fail_to_pass` = `Tidy.test_amber` and `Tidy.test_slate`, so both failed on the original and passed on the candidate. Proof `not_demonstrated`; the evidence plan has no `requested_calls`.
4. Message: "Fix unverified. A named assertion was recorded. The configured check did not independently compare the standalone input and result…"
5. No Accept confirmation. `main` unchanged and clean.

### Candidate `fa5e834`: the button keeps the proof

1. The intake question is shown with the exact examples (`slate.tidy("  Fern  ") → "fern"` / `amber.tidy("  Moss  ") → "moss"`) and **Use these exact examples in this project**.
2. After the click, execution approval is requested. No Accept is offered before it.
3. After approval: status `ready`, proof `requested_examples_demonstrated`, both tests fail-to-pass, `requested_calls` in the plan.
4. Review, then Accept open, then the Accept confirmation is offered (**not pressed**). The dialog shows:
   - `slate.tidy('  Fern  ') | Expected 'fern' | Original returned '  fern  ' | Candidate returned 'fern'`
   - `amber.tidy('  Moss  ') | Expected 'moss' | Original returned '  moss  ' | Candidate returned 'moss'`
5. `main` unchanged and the checkout clean.

### Answers, confirmations and evidence that must not authorize Accept (candidate)

| Probe | Result |
| --- | --- |
| Dashboard: typed revision "Only change the first parser." | Stops **before** execution approval: "Your clarification may change which calls or results to verify. Start a new request with --new…". No Accept. Target unchanged. |
| Dashboard: the same typed "Yes…" answer that the parent accepted | Same pre-approval stop. A typed answer never confirms, even an affirmative one; you must use the button. |
| E1: the exact `PROJECT_SCOPE_REPLY` text typed without the button binding | Same stop. No `test_review_tree`. |
| E2: ambiguous "Probably, I think so." | Same stop before approval. |
| E3: a confirmation from conversation A sent to conversation B (same project, request and question) | Refused: "That confirmation does not match the current project, question and examples." |
| E5: confirmed, but the candidate tests only `slate` | Accept withheld. "Missing: amber.tidy("  Moss  ") → "moss"". Target unchanged. |
| E6: Ready after confirmation, then the record is edited. Each edit separately: answer text revised, `confirmed_scope` removed, question changed, a second answer appended, the request's expected value changed | Each removed eligibility ("The observed examples do not match this request and approved revision…"). Restoring the record restored eligibility, as a control. Target unchanged. |
| Suite: `test_scope_choice_binds_turn_question_project_and_request` | Stale id, question, project or message; a replayed confirmation; a non-standard message with a valid confirmation; and prior-analysis or prior-change triggers are all refused or uncredited. Passed. |
| Suite: `test_later_product_answer_supersedes_project_scope_choice` | A later product clarification after the button stops before approval. Passed. |

### No-question and registered paths (spot check)

- **No question (E8):** Ready, both examples measured, eligible.
- **Registered path:** `test_scope_choice_cannot_replace_unscoped_registered_proof` passed. With `regression_cases` configured, the scope button does not create `requested_calls`, and the existing stop for an unscoped legacy harness still applies.
- **Focused suites:** `test_named_registration` (38), `test_literal_regressions` (14), `test_regression_setup` (13) and `test_proof_of_fix` (14) all OK. `test_requested_checks` (33, including the 6 new tests and their 2 AppTest journeys) OK. That is 112 tests with 0 skipped.

### Test results

- Full suite, `python -m unittest discover -s tests`, Python 3.9.25 + Git 2.25.1, isolated `HOME`: **Ran 888 tests in 577 s: OK, 0 failures, 0 errors, 2 skipped.** Both skips are in `test_usability` ("…has no wheel distribution"): my Python 3.9 venv lacked `wheel`. They are unrelated to this change. The Streamlit AppTest tests ran.
- Demos, parent vs candidate: `demo` 2/2, `demo --weekly` 2/2, conversation replay 2/2. These are unchanged approval and evidence gates.
- Independent probes: 14 dashboard checks and 13 engine checks, all passed.

## Observations (not blocking)

1. **Typed answers now stop earlier.** On the parent, a typed affirmative ran checks and then blocked. On the candidate it stops before execution approval and asks for `--new`. That is safer, but the only path to Accept after a question is the button. Pilot users should be told this.
2. **The button appears for any first intake question.** It is not limited to scope questions. With intake asking "Should tidy also collapse repeated inner spaces?", the confirmation is still offered (E7). The caption says to use it only if the question asks which project to use. The recorded answer says to keep every input and expected return exactly as shown, so proof still covers only the stated examples. A user could still answer a product question with it, so watch what the real intake model asks.
3. **The confirmation is bound by content, not by secret.** The digest covers project identity, request and question. The turn id is checked against the current turn but is not secret. A hand-built confirmation re-labelled with the current turn id and the same project, request and question was accepted (E4). This matches what the user saw, and only the dashboard or a local caller can send it, so it is not a bypass.
4. The earlier review's non-blocking findings still apply: partial coverage is not caught before approval, literal-matching fixes need the reviewer, the request grammar is strict, and old stopped runs do not resume.

## Not tested

- **Hosted Studio:** not accessed. Confirm the host builds `Engine` without an injected runner and passes `scope_confirmation` through its own `RUNNER`/`Workspace.send` wiring. Any host wrapper around `RUNNER.start` or `Workspace.send` must accept and forward the new keyword. I did not test a wrapper.
- **The real intake model:** whether it asks scope questions at all, and how often it asks product questions where the button would also appear.
- **A real browser:** I used AppTest only, not Chromium, so the button's layout, disabled state while a task runs, and double-click behaviour in the hosted UI are unverified. Replay after use is refused in the suite.
- **Settings changed while the question is open:** the code hides the button (`settings_changed`), but I did not exercise it.
- **Concurrency, resuming runs stopped before the upgrade, and any live model output.** None were exercised.

## Pilot scenarios for the hosted runner (disposable project)

1. The request above. Intake asks a scope question; click the button; approve once. Expect Accept to show four values per call. Do not press final Accept. Confirm `main` is unchanged.
2. The same request, but type "Yes". Expect the `--new` stop before any approval.
3. The same request, but click the button in two browser tabs, or twice. Expect the second click to be refused.
4. A request with no intake question. Expect the same Accept evidence as scenario 1.
