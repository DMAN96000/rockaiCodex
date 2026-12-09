# Review probes for `bf5266e`

Synthetic, rerunnable checks from an independent review of `bf5266e0aaa79072246b5eebb5c1bc905d9dcde0`
("Bind unregistered fix proof to the requested assertion", tree `ba2bd18b701377c969b1b1f95cffd2237112b14e`)
against its parent `f7f7415dae3ee266c5440a3cd0fe2a6595a8544b`.

This branch is `bf5266e` plus this directory. Nothing under `rockflow/`, `tests/` or the docs changed, so running the
probes from the branch probes the reviewed engine. It is review material, not a RockFlow change.

Review verdict, for context: **still blocked** for a disposable one-person Studio pilot. The request-to-operation
binding added by the commit works for the canonical request and for the four requested checks, but it matches request
words to function names, so rewording the request or an ordinary word coincidence changes the outcome. The checks
below let anyone reproduce that without the original session.

## Run

Needs Python 3.9 and Git 2.25.1 first on `PATH` (the project's supported stack). Streamlit 1.50.0 adds the Accept
dialog checks and is optional. From the repository root of this branch:

```sh
python review_probes/run_probes.py --jobs 3
```

All 34 scenarios take about 30 seconds. Exit status is `0` when every scenario ran and reproduced its pinned
observation, `1` on a harness error or any `DRIFT`. `ISSUE` is not a failure of the run: it marks a scenario whose
expectation the reviewed commit does not meet, which is the finding. Against a revision that fixes a finding, `DRIFT` on
that scenario is the expected signal.

Other uses: `--list`, `--show ID` (prints the scripted request, base changes and candidate edits with real
newlines), `--only canon,F1,f6-assertIn` (ids, finding names or substrings), `--no-dialog`, `--checkout PATH`
(probe another checkout; use `--role parent` to compare with the parent pins).

## What the checks do

Each scenario builds the synthetic, unregistered "initiatives-tracker" project from the checkout's own fixture
(`tests/test_regression_setup.py`), drives one conversation through plan, implement, exact-candidate approval, the real
unittest runs on the original and the candidate, and a scripted independent review that always passes. Git is real.
Every model reply is scripted: no model, no network, no real project data. Each scenario runs in its own process with a
private `HOME` and `TMPDIR`. The checkout is not modified, nothing is pushed, and Accept is never pressed. The probe
only opens the Accept dialog (Streamlit AppTest) and records what is visible before "Full diff" is expanded.

Request used by most scenarios: "The status filter is wrong for uppercase input." The base has two defects:
`status_view` is case-sensitive and so is `edit_title`.

## Expected vs observed

[`expected_vs_observed.md`](expected_vs_observed.md) lists every scenario: expectation, observation at `bf5266e`,
observation at `f7f7415`, verdict. The machine-readable pins are in `observed.json`; the fixtures are in
`scenarios.json`.

| Finding | Scenarios | What the reviewed commit does |
| --- | --- | --- |
| CANON: the four requested checks | 4 | An unrelated existing or new test is blocked (the parent approves both). A relevant existing or new assertion reaches Ready; the dialog names the test and function, shows the comparison and flags `edit_title`. All met. |
| F1: an unrelated test still proves the fix | 9 | Reworded request ("titles"), a function in another module whose name has "status", a sibling sharing "status", ordinary request words ("is", "not"), and a hard-coded "classifier boundary" allowance each reach Ready with green "Fix demonstrated" credited to the wrong function. A test that builds rows with `edit_title` and then calls `status_view` is credited to `status_view` though only its docstring changed. Under the reworded request the relevant `status_view` assertion is blocked instead. |
| F2: feature wording | 1 | Skips the binding; an unrelated test gives green "New behavior demonstrated". Same on the parent. |
| F3: same function, different behavior | 4 | A whitespace-only fix with a whitespace assertion, a table row pinning uppercase as still broken, and a count check opened by the word "once" all get the same unqualified green label as a real proof. |
| F4: Accept does not show what was checked | 3 | Assertions written with local variables, or longer than the 384-character cut, show neither the input nor the expected value. For an existing owner test the body is not in the diff either. |
| F5: uncovered changes not flagged | 2 | A second behavior change inside the credited function, or an added second test file, is not listed under other changes. |
| F6: honest fixes blocked | 4 | An unchanged `is_done()`, a fix in a private helper, `assertIn`, and the "classifier boundary" wording block with "Supply a named assertion ..." even when one exists. Friction, not deception. |
| F7: new crashes | 2 | A 300-branch `elif` ladder in the module, or (registered project) a roughly 400-term assertion expression, leaves the run in `running` with a raw `RecursionError`. The parent reaches Ready. Fails closed. |
| REG: registered proof | 4 | Same outcome as the parent. |
| STUDIO-SIM | 1 | A local stand-in for a runner printing traceback paths under another directory: relevant fixes are blocked. It shows the dependency, not what Studio does. |

Observed on Python 3.9.25, Git 2.25.1, Streamlit 1.50.0, with every model reply scripted.

## Not packaged

- Needs Studio: the private command runner (does its traceback output resolve under the engine's snapshot? inspect
  `assertion_sites` in a baseline record), a hosted model (which test shapes it writes, whether its review catches a
  request/assertion mismatch), shared storage, interrupted acceptance and the Accept click itself.
- Needs a real browser: the "Other changes" caption renders `initiatives/__init__.py` as `initiatives/init.py`, and a long
  credited assertion is one unwrapped line. AppTest shows the raw strings only.
- A conversation created on the parent and approved on the successor refuses a relevant owner assertion, and a
  candidate that became Ready on the parent through an unrelated test stays green. Both need two checkouts.
- Smaller items from the review: `ast.unparse` can raise `ValueError` for some f-string assertions on Python 3.9, a changed
  module using 3.10+ syntax cannot be attributed by a 3.9 engine, and the classifier/boundary word list is fitted to
  the repository's own lifecycle tests.

## Files

| File | Purpose |
| --- | --- |
| `run_probes.py` | The one command: runs scenarios, evaluates expectations, compares with pins, renders the table. |
| `probe.py` | Runs one scenario and prints one JSON observation line. |
| `scenarios.json` | 34 fixtures: finding, intent, expectation and the scripted request, base changes and candidate edits. |
| `observed.json` | Pinned observations at `bf5266e` and `f7f7415`. |
| `expected_vs_observed.md` | The same, as a table. |

All data is fictional. No company code, data, paths, hostnames or credentials appear here. Regenerate the pins with
`--write-observed --role reviewed` (and `--checkout PARENT_CHECKOUT --role parent --no-dialog --write-observed`), then
`--render-md`.
