# Review note: evidence that depends on the named code or the requested control

For the reviewer of branch `review/rockflow-exact-candidate-diff`.

- Parent: `008e74cd8163e2c90e2d2be4f4511bc8c8589504`.
- Fix: `da075c4337b438b49a3df66660de12fa5568cba3`, pushed and confirmed with `git ls-remote`.
- This note is the commit after the fix and changes nothing else.
- I couldn't open Codex's review page from this environment: the proxy refuses `chatgpt.com`, and the page needs a
  login. The three findings below are as stated in the handoff.

## Findings and results

All three are on a project with no UI probe, where only an unrelated test (the caption) fails before and passes after.

| Finding | Before (`008e74c`) | After (`da075c4`) |
| --- | --- | --- |
| A. The request names a page function whose labels come from another module (`st.button(labels.EXPORT)`, `from labels import EXPORT`). | Read as a code change. Placement: Accept eligible. Move: blocked by the generic gate, with regression-setup advice and no control record. | Decided by the control and never acceptable, with the exact patch kept. The placement is held (`ui_request_unverified`); the move stops in verification. The reason names the unverified control, location and action, and where the text came from: `…reads the text "Tasks" from labels.py…`. |
| B. The failing test only refers to the helper (`callable(board.open_count)`, `count = board.open_count`). | Accept eligible | Blocked: `unverified_request_scope`, exact patch kept |
| C. The failing test calls `board.open_count(tasks)` and ignores the result. | Accept eligible | Blocked: `unverified_request_scope`, exact patch kept |

## What changed

**1. What named code can show (`ui_requests.reach`, used by `Engine._named_code`).**

RockFlow follows names from the code, through the original's parsed files, without running anything. It reads text
from:

- the code's own constants and its module's;
- what it reads from modules of the project, through either import style, re-exports or a table of labels;
- the class of a method;
- what the project's own callers pass it, including local variables in the caller;
- data files it names (for example `words.json`).

If the text the code can show can't all be read, the request is not treated as a code change. That covers a name bound
nowhere, a module that doesn't parse, and more code than RockFlow follows.

**2. What counts as proof for a code change (`ui_requests.tied`, used by `Engine._tied`).**

The assertion that failed on the original must depend on what the named code returns or changes. RockFlow locates it
from the recorded traceback frame; without one, it uses any assertion in the test. These count:

- the code's result, or a value derived from it;
- an argument the code changes: one it assigns through, calls a method on for its effect, or opens with `with`;
- the error it raises (`assertRaises`);
- the output of project code that runs it, such as `streamlit.run(board.page, …)`.

These don't count:

- a reference to the code;
- a call to it whose result is ignored;
- a function of the same name in another module (`json.load` is not `board.load`).

**3. Messages.** `untied` and `CORRECT["code"]` now ask for an assertion on the code's result, on an argument it
changes, or on the error it raises. `_shows_text` gives the module the text came from, or what couldn't be read.

**Unchanged:** probe-verified moves, declared checks, independent review and the separate final Accept. Studio and
Preview are not touched.

## Tests (`tests/test_layout_and_additive.py`)

**Regressions for the findings**

- A: `StreamlitLabelsWithoutAProbe` and `StreamlitLabelsImportedWithoutAProbe`, each with a move and a placement.
- B and C: in `StreamlitCodeWithoutAProbe`.

**Guards: cases that must keep working**

- `open_count` accepted when its result is asserted.
- `finish` accepted when the test asserts on the task it changed (`StreamlitEffectWithoutAProbe`).
- A helper beside the labeled page that reads no label is still a code change, and is accepted.
- The existing probe-verified Export move, placement as a move, and the new Import control.

**Unit tests**

- `ShownText`: each source of text listed under item 1.
- `AssertionTie`: each case that counts and each that doesn't, and the failing-line selection.

## Fail before, pass after

I copied the final test file onto a `git archive` of `008e74c` and ran the same 36 tests there.

- **On the parent:** 5 failures and 17 errors.
  - Failures:
    - B and C are Accept eligible (`True is not false`).
    - A's placement is Accept eligible, with both import styles.
    - The old untied message.
  - Errors:
    - 15 are unit tests of functions the parent lacks (`AttributeError`, plus one tuple unpack).
    - 2 are A's move, which has no requested-control record on the parent (`KeyError: 'ui_behavior'`).
- **On the fix:** all 36 pass.

## Checks run

Each file ran with an isolated `HOME`. This is not the full suite.

| File | Python 3.13.18 + Git 2.43.0 | Python 3.9.25 + Streamlit 1.50.0 + Git 2.43.0 |
| --- | --- | --- |
| `test_layout_and_additive` | 115 OK | 115 OK |
| `test_proof_of_fix` | 14 OK | 14 OK |
| `test_ui_observations` | 48 OK, 3 skipped (need Streamlit) | 48 OK |
| `test_early_stops` | 11 OK | 11 OK |
| `test_acceptance` | 22 OK | 22 OK |
| `test_options_journey` | 15 OK | 15 OK |
| **Total** | **225 OK, 3 skipped** | **225 OK, 0 skipped** |

Every run exited 0.

**Demos.** `python -m rockflow demo`, `--weekly` and `python -m example.conversations.demo` each exit 2 on both the
parent and the fix, as before. Once run IDs and paths are normalized:

- the standard demo and the conversation replay are identical;
- the weekly demo differs only in its random weekly ID.

## Trade-offs and limits

**More holds and blocks, in the safe direction**

- More text is attributed to named code, such as a method's whole class or a whole module that is imported and used
  bare. Some requests on projects without a probe are held that weren't before.
- Some legitimate tests are now blocked, each with the message. These are tests that see the code's effect only through:
  - a file the code opens through another object, such as `Path(path).write_text(...)` or `json.dump(data, f)`;
  - module globals;
  - patches.

**Not covered**

- **Text from outside the project's files** (an installed package, the environment, a database) is not read. A page
  function whose label comes only from there, and which contains no text the request names, is still treated as code.
  A test that runs it through project code and asserts on its output can then count. That output can be unrelated to
  the request, such as the caption.
- **Arguments from code outside the project**, such as a framework callback, are not read.
- **Methods are matched by name**, not by type. A call to any object's method with that name counts as the named
  method.

## Not verified

- **Git 2.25.1:** not available here. No new Git flags were added: `cat-file blob` and the existing `grep -I -l -z -w -F`.
- **Full suite:** not run.
- **Live TST:** not run.
- **Studio:** untouched.

## Live validation still needed

On a project without a probe:

1. A page function whose labels live in `labels.py`.
   - "Move the Export button above the task table in `render_board`." with only a caption test: Accept is withheld,
     the reason names `labels.py`, and the downloaded patch matches Git.
2. "Add a done check instead of counting every task in open_count."
   - With a test asserting on `open_count`'s result: it reaches Accept.
   - With a test that only calls it: blocked, with the correction.
3. With the project's probe registered, a valid Export move still reaches Accept.
