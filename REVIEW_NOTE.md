# Review note: evidence tied to the control or code a request names

For the reviewer of branch `review/rockflow-exact-candidate-diff`.

- Parent: `08ce2d4b89d67370a7386aa810cd7ede8b4854b6`. That commit's note listed two open gaps.
- Fix: `126fb7d2f2a93e231d6aff0f8e71a23a801d62d6`, pushed and confirmed with `git ls-remote`.
- This note is the commit after the fix and changes nothing else.
- Earlier round, still in place: `6a5d581`, which made an unrelated test unable to unlock a requested move or
  replacement.

## The two gaps, now closed

| Gap | Request | Before the fix (`08ce2d4`) | With the fix (`126fb7d`) |
| --- | --- | --- | --- |
| Placement | "Add the Export button above the task table." with only a caption test passing, no UI probe | Accept eligible (`observed_pair`) | Held: `ui_request_unverified`, exact patch kept. With no test at all it stops before approval. |
| Code worded as a replacement | "Add a done check instead of counting every task in open_count." with a test that calls open_count, no UI probe | Held for a UI probe (`ui_request_unverified`) | Accepted under the usual evidence rules |

Neither fix uses a list of verbs or of phrasings.

## How evidence is decided

Without a probe, RockFlow can't see the page. It resolves what the request names against the original's parsed program
instead.

**1. What the request names as code** (`ui_requests.code_named`)

- Only the parts of the sentence that say what is placed, moved or replaced, and where.
- Only names written as code is written: an underscore, an inner capital, a dot, a path, call parentheses, or
  backticks.
- A plain word such as "page", "table" or "Export" is never read as code.
- Another clause doesn't count. In "…, and keep open_count as it is", open_count is not part of the change.

**2. Whether the original defines it** (`Engine._named_code`)

- One bounded `git grep -w -F` of the original commit, then the parsed module.
- It must be a function, class, method or top-level name, or a named file.
- Test files and unparsable files resolve to nothing.

**3. Whether it is only code** (`ui_requests.code_only`)

The request is a code change only when none of the named code contains text the request also names. That covers the
code's own string constants and its module's top-level string constants; docstrings are excepted. Code that contains
such text, such as `page()` showing "Tasks" and "Export", may render the requested control, so the request is not
established as code.

**4. Which evidence applies**

| What the request names | Evidence that can unlock Accept | Otherwise |
| --- | --- | --- |
| Code only, as above | The usual evidence rules. A test that fails before and passes after counts only if the failing test method refers to that code (`ui_requests.calls`, `Engine._tied`). | `unverified_request_scope`: blocked, exact patch kept, correction `CORRECT["code"]`. No UI probe is asked for. |
| Anything else: placement, move or replacement | The project's UI probe; for a control new with this change, a declared check that reports it missing on the original (`shown_new`). An ordinary test never counts. | Held or stopped, exact patch kept. The reason names the unverified control, location and action. `CORRECT["probe"]` now also says how to name code if the request changes only code. |

With a probe, nothing changes: the page decides, and a request that names nothing on it is left to the usual rules.

Unchanged: protected checks, independent review, the separate final Accept, and the Studio runner. Preview is not
touched.

## Files changed

- `rockflow/ui_requests.py`:
  - `code_named`, `definitions`, `texts`, `code_only`, `calls`, `untied`.
  - Placement wording in `verify`, `describe`, `missing` and the Preview checklist.
  - `CORRECT["code"]`, and the code hint in `CORRECT["probe"]`.
- `rockflow/engine.py`:
  - `ui_required` now covers placements unless code is established.
  - `_named_code` and `_tied`, plus the untied-code stop.
- `INTEGRATION.md`: the no-probe paragraph.
- `tests/test_layout_and_additive.py`: the new tests below.

## Tests added (`tests/test_layout_and_additive.py`)

**No probe, Streamlit-style board.** The placement tests run with both `st.button("Export")` and
`st.button(label="Export")`.

- An unrelated passing test never verifies a requested placement. Requests: "Add …" and "Show the Export button above
  the task table."
- Without any test, a placement stops before approval and names the UI check.
- Naming the code that shows the control (`page()`, `` `page` ``) does not make it a code change.
- A new control backed only by an ordinary test is kept but can't be accepted.
- Code "instead of" (`StreamlitCodeWithoutAProbe`):
  - accepted when the test calls `open_count`, in three phrasings;
  - blocked (`unverified_request_scope`, exact patch kept) when only the caption test passes;
  - held as a UI move when `open_count` is named only in a trailing clause.

**With a probe.**

- A correctly verified move: the existing test of the Export move that keeps "Exported 3 tasks".
- Placement wording for the existing Export button is decided as its move: verified and accepted when moved, not met
  when only the caption changed.
- A genuinely new Import button is resolved as new, verified above the table and accepted.
- Existing new-control tests: `NewButton` and `NewButtonWithoutAProbe`, the latter shown by a declared `"absent"`
  check.

**Unit tests (`CodeNamed`).** Plain words are never code, and code is named as it is written. Named code is a code
change only when it contains no text the request names. Definitions and calls are read from the parsed program.

## Fail before, pass after

I copied the same test file onto a `git archive` of `08ce2d4` and ran the `Streamlit` and `CodeNamed` tests on both
commits.

- **On the parent:** 31 tests ran, with 13 failures and 10 errors.
  - Behavioral failures: the placement is Accept-eligible (`True is not false`); the code request is held
    (`'ui_behavior' unexpectedly found … ui_request_unverified`); the untied code request is ready, not blocked;
    `` `page` `` placement is Accept-eligible; and a new control with an ordinary test is `observed_pair`.
  - The `CodeNamed` errors are `AttributeError`s: those functions don't exist on the parent.
- **On the fix:** all 31 pass.
- **Guards that pass on both:**
  - the with-probe move, placement-as-move and new-control tests;
  - the ordinary and off-page change tests;
  - the trailing-clause test, which guards against this fix's own code path.

## Checks run

The same 22 focused files as last round, each with an isolated `HOME`. This is not the full suite.

| Interpreter | Tests | Skipped | Exit codes |
| --- | --- | --- | --- |
| Python 3.13.18 + Git 2.43.0 | 674 OK | 149, all needing Streamlit | all 0 |
| Python 3.9.25 + Streamlit 1.50.0 + Git 2.43.0 | 674 OK | 0 | all 0 |

These six files also exercise the replayed conversation journeys. They ran on both interpreters, 147 OK each:
`test_conversation`, `test_continuity`, `test_analysis`, `test_analysis_evidence`, `test_selection`,
`test_studio_pilot`.

**Demos.** `python -m rockflow demo`, `--weekly` and `python -m example.conversations.demo` each exit 2 on both the
parent and the fix, as before. The two `rockflow` demos are identical once run IDs and paths are normalized. The
conversation replay differs in one approval question. "Show Waiting on beside each item…" is now read as a placement
with no UI probe, so the question says a declared check of it is needed. The replay stops at that question on both
commits, so what happens after approval there was not run.

## Behavior changes and trade-offs

- **New controls need a check of the control.** On a project without a probe, a placed control is no longer verified
  by an ordinary test, even for a genuinely new one. It needs a declared UI check reporting it missing on the
  original, or the probe. The scripted replay's "Show Waiting on beside each item" now says so; past approval it would
  be held without such a check. That is inferred, not run.
- **Code requests that name no code are held.** On a project without a probe, "Use JSON instead of pickle." or "Add a
  docstring above the class." name nothing written as code, so what evidence applies can't be established. They are
  held with the exact patch, and the correction says to name the code (for example `save_board` or `` `Board` ``).
- **Overlapping text causes conservative holds.** If the named code contains text the request names, such as a data
  key "done" in code the request says to change around "done", the request is held.
- **The code tie is direct only.** A failing test method must refer to the named code itself. A test that reaches it
  only through a helper doesn't count, and the run is blocked with a message.
- **Python only.** Code is resolved from Python files only. A name defined only in non-Python files resolves to
  nothing, so the request is held.
- **One narrow route remains.** A request can name, in what it changes, a page function whose labels come from another
  module rather than from its own text or its module's top-level constants. If a test calls that function, fails
  before and passes after, the request follows the code rules.

## Not verified

- **Git 2.25.1:** not available here. The new git call (`git grep -I -l -z -w -F -e <name> <tree>`) uses flags 2.25.1
  supports, but that has not been run.
- **Full suite:** not run.
- **Live TST:** not run.
- **Studio:** untouched.

## Live validation still needed

1. **Studio, no probe:**
   - "Add the Export button above the task table." with only an unrelated test passing: Accept is withheld, the
     message names control, location and action, and the downloaded patch matches Git.
   - "Add a done check instead of counting every task in open_count." with a test that calls `open_count`: it reaches
     Accept.
2. **The same project with its probe registered:** a valid Export move that keeps its click result still reaches
   Accept.
