# Independent review: requested string checks without registration

| | |
| --- | --- |
| Candidate branch | `review/rockflow-requested-checks` |
| Candidate commit | `0cb50a793fa52ec89419fe1de56e5ff6231acdda` |
| Candidate tree | `c4e7f6864cf9dcd0b5df9cd85c1869476dfe6e4a` |
| Sole parent (base) | `a20dd5d1d010ce07a94e9160bd8dbfc03f0b17f9` |
| Verified | Fetched from GitHub. `git cat-file -p` shows exactly this tree and one parent, and the branch tip equals the commit. The earlier local-only `5975d91` was never fetched or tested. |
| Environment | Python 3.9.25, Git 2.25.1 (built from the upstream source tarball, `sha256 222796cc…2f26`), Streamlit 1.50.0. Isolated `HOME` with no global Git config. Scripted model only. |

## Verdict: GO for a disposable Studio pilot, with conditions

Yes, with narrow conditions. Describe the fix once, as a complete request in the supported grammar. If the candidate's tests show each stated example failing on the original and passing on the candidate, the dashboard offers the normal Accept with no regression setup. This happens after the usual execution approval, checks and independent review, and the target stays unchanged until a separate Accept.

I found no safety blocker. Unrelated tests, mismatched inputs or outputs, sibling calls, partial coverage and transplanted or old-candidate evidence all failed to earn Accept in my probes.

Conditions for the pilot:

1. **Runner.** Studio must build `Engine` with the default `LocalRunner`. The path is gated on `type(self.runner) is LocalRunner`, so an injected or subclassed host runner turns it off. The dashboard then shows "The configured runner does not measure direct calls…".
2. **Check.** The project needs a mandatory, visible, baseline `python -m unittest discover` check (the `register` default) and **no** `regression_cases` on any check. A project that already ran regression setup stays on the registered path.
3. **Request form.** The request must be exactly the supported grammar, double-quoted. See finding 3.
4. **Fresh requests.** Start new requests after the upgrade. A run already stopped by the old code does not resume (finding 4).

## What I ran (synthetic project "orchard")

The project is fictional: two modules `slate.py` and `amber.py`, each `def tidy(value): return value.lower()`, and an unrelated passing test `tests/test_existing.py`. The check is `onboarding.regression_check(...)`, which is the `register` default (`-m unittest discover -v -b -s tests`, mandatory, visible, baseline). The candidate changes both to `value.strip().lower()`.

Request: `Fix slate.tidy("  Fern  ") to return "fern" and amber.tidy("  Moss  ") to return "moss".`

The probe scripts are not committed. They drove the real dashboard (`rockflow/dashboard/app.py`) through Streamlit AppTest, and the Workspace API that the dashboard calls.

### 1. Both examples: Accept without registration

| Check | Result |
| --- | --- |
| The same two assertions, run by hand outside RockFlow on original vs candidate | Original: exit 1, `AssertionError: '  fern  ' != 'fern'` and `'  moss  ' != 'moss'`. Candidate: exit 0, `OK`. |
| Dashboard before approval | "Approve this candidate to run checks" shown. No `accept-*` control. `acceptance().eligible == False`. |
| Engine record after approval | Paired narrowed discovery: original exit 1, candidate exit 0. Receipts from the observer: original `slate.tidy("  Fern  ")` returned `"  fern  "` and `amber.tidy("  Moss  ")` returned `"  moss  "`; candidate returned `"fern"` and `"moss"`. The recorded original output contains both expected `AssertionError` lines. |
| Proof | `requested_examples_demonstrated`. The independent (scripted) review received this proof. |
| Dashboard after approval | Review, then Accept open, then the Accept confirmation is offered. **Final Accept was not pressed.** The dialog shows `slate.tidy('  Fern  ') / Expected 'fern' / Original returned '  fern  ' / Candidate returned 'fern'` and the same for `amber.tidy`. No "Set up regression testing" wording on this path. |
| Target | `main` is unchanged and the worktree is clean. |

### 2. Only one parser covered: Accept withheld, names what's missing

The candidate's test file covers only `slate.tidy`.

- No `accept-*` control. `eligible == False`. Target unchanged.
- The dashboard shows: `Fix unverified. Each example needs the same direct equality to fail on the original and pass on the candidate. Missing: amber.tidy("  Moss  ") → "moss"`.
- No "Set up regression testing", "before any approval", "never ran" or "did not run" wording in the rendered text. Composer placeholder: "Verification stopped; what is missing is above. Start with --new for a different request…".
- The run record shows the check ran: `regression` exit 0, 2 passed. The `slate.tidy` measurement is kept.
- The project toolbar's standing **Set up regression testing** button is still visible. It shows on every page, including the success path before approval. It is not a redirect from this message.

### 3. Things that must not count as proof

| Probe | Outcome |
| --- | --- |
| N1: new tests assert `slate.tidy("fern") == "fern"` etc. (unrelated, pass on both) | Blocked. Both examples named as missing. |
| N2: test input `" FERN "` instead of `"  Fern  "` | Blocked. `slate.tidy("  Fern  ")` named; `amber` still measured. |
| N3: request expects `"Fern"` but the test and candidate give `"fern"` | Blocked. `slate.tidy("  Fern  ") → "Fern"` named. |
| N4: test expects `"fern "`, which the candidate does not return | Blocked because the candidate fails its own check ("Correction limit reached… test_slate not passing"). Correct outcome; my probe had expected the missing-example wording instead. |
| N5: the `amber` assertion calls `slate.tidy("  Moss  ")` | Blocked. `amber.tidy` named. |
| S1: a Ready run's `proof_of_fix` transplanted into a second Ready run on a different candidate tree | Accept withdrawn: "The observed examples do not match this request and approved revision. Run a fresh comparison." |
| S2: one measured row deleted from a Ready record | Accept withdrawn with the same message. |
| C1: review blocks candidate A; correction produces candidate B | B needed a new execution approval (new `test_review_tree`). The final proof binding and every measured row point to B's tree only. |
| Unchanged suite tests `test_stale_receipt_cannot_authorize_accept`, `test_older_execution_approval_does_not_enable_the_observer`, `test_exact_approval_and_no_superseded_tree`, `test_clean_checkout_and_target_still_required` | Passed (see results). |

### 4. Registered proof and the separate steps (spot check)

Focused runs, Python 3.9 and Git 2.25.1, no skips:

- `test_requested_checks`: 27 tests OK, including the two dashboard AppTest journeys.
- `test_literal_regressions`: 14 OK.
- `test_named_registration`: 38 OK.
- `test_regression_setup`: 13 OK.
- `test_proof_of_fix`: 14 OK.

Execution approval, independent review and Accept stayed separate in every journey above. A chat message never accepted, and `main` never moved.

### 5. Other probes

- **H1, special-cased fix.** A candidate `return value.replace("  Fern  ", "fern").lower()` (and the same for Moss) reaches Ready with `requested_examples_demonstrated`. This is by design: the evidence covers only the stated examples, and the docs say so. The independent model review is the only guard against literal-matching fixes. In the pilot, check that the real reviewer catches this.
- **X1, different interpreters.** Engine on Python 3.9, project check on Python 3.13: Ready, observations recorded.
- **Upgrade, pending approval.** A run created by the **base** code and left waiting for execution approval was approved with the **candidate** code. RockFlow asked once more (now naming the call observer), and the second approval reached Ready and eligible. Target unchanged.
- **Upgrade, already stopped.** A run the **base** code had already blocked ("Use Set up regression testing…"), sent `continue` under the candidate code: it raised the same old setup message again and did not resume. Start a fresh request.
- **Demos and smoke on base and candidate.** Exit codes are identical on both: `demo` 2, `demo --weekly` 2, conversation demo 2, `offline_smoke.sh --check` 0, `offline_smoke.sh` 1. These are the same gates VERIFICATION.md records; the smoke tails are identical.

## Findings (none blocking for a disposable pilot)

1. **Partial coverage is not caught before approval or auto-corrected.** `observation_plan` admits a plan when *any* direct method matches. It does not check that every requested example has a matching method. So the approval prompt says it will measure both calls even when only one test exists, and the gap shows up only after the checks. With `corrections: 2`, the model got no feedback and the run stopped. Smallest repro (run on this tree): take `tests/test_requested_checks.py::test_one_of_two_missing` and set `corrections` to 1 in the project config before `attempt()`. The run still ends `blocked` with `Missing: indigo.parse("  Plum  ") → "plum"`, and the implementer is never sent any feedback. Impact: an extra round-trip (resend with `--new`), not a false Accept.
2. **Literal-matching fixes earn proof.** See H1. This is within the documented scope; review is the guard.
3. **Strict request grammar.** Parsed (2 examples each): `->`, `to return`, `should return`, `returns`, lowercase `fix`, `Please fix`. Not parsed (falls back to the generic message "name the function, quoted input and expected return"): single quotes, curly "smart" quotes, a bare function name, `Fix slate.tidy so that …`, and any trailing sentence such as "Both should trim whitespace." The fallback does not say *which* form is expected, so pilot users should be given the exact template.
4. **Old stopped runs do not resume.** See "Upgrade, already stopped" in section 5. `continue` repeats the pre-upgrade setup message. I did not find or test any way to resume such a run.
5. **Minor copy.** The composer placeholder says "Start with --new for a different request…". This is a command-line style hint in the dashboard. It is pre-existing style, not introduced here.

## Test results

- Full suite, `python -m unittest discover -s tests`, Python 3.9.25 + Git 2.25.1, isolated `HOME`, Streamlit 1.50.0: **Ran 882 tests in 564 s: OK, 0 failures, 0 errors, 2 skipped.** Both skips are in `test_usability` ("…venv39/bin/python has no wheel distribution"): my Python 3.9 venv had no `wheel` package. They are unrelated to this change. The Streamlit AppTest dashboard tests ran, not skipped.
- Focused: 106 tests across the five modules above, all OK, 0 skipped.
- Independent probes: dashboard D1 (10 checks) and D2 (8 checks), engine E1, N1–N5, S0–S2, H1, X1 and C1. Every substantive check passed. Two probe expectations were wrong in my own harness, and neither is a product defect: D2 "no setup button" (it is the standing toolbar button) and N4 (blocked by the failing check rather than the missing-example message).

## Not tested / needs the hosted runner

- **Hosted Studio itself.** I made no Studio changes and did no Studio runs. Confirm the host builds `Engine` without an injected runner. If it injects one, or a `LocalRunner` subclass, this path is disabled by design.
- **The observer file on the host.** `LocalRunner` launches `rockflow/unittest_observer.py` from the engine's install, using the project interpreter inside the snapshot. Confirm that file is readable by the project interpreter on the host. A runner that executes checks in a separate container would not have it.
- **The real model.** Whether the hosted implementer writes the separate direct `assertEqual` methods the path needs, and whether the real reviewer rejects literal-matching fixes (H1).
- **A real browser.** I used Streamlit AppTest only, not Chromium, so layout, wrapping and the Accept dialog's look in the hosted UI are unverified.
- **Concurrency and file locks, timeouts on slow suites, large projects.** These were not exercised.

## Pilot scenarios to run on the hosted runner (disposable project only)

1. Run the two-parser request above. Expect one approval, Ready, and an Accept dialog with four measured values per example. Do not press final Accept. Confirm `main` is unchanged.
2. Same request, but ask the model in a follow-up `--new` to test only one parser, or edit the candidate so it does. Expect a block naming the uncovered call.
3. Send the request with single quotes. Expect the generic fallback, not Accept.
4. Check the run record: `call_observations` on both comparison sides, and `executed_argv` showing the observer driver path under the host's RockFlow install.
