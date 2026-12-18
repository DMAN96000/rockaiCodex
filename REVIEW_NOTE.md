# Review note: reproduction, characterization, field repair and call diagnostics

For the reviewer of branch `review/rockflow-reproduction-integrated`.

- Base: `b89e90d46c7c69daed83774e25357bb35339b6c7` (`review/rockflow-exact-candidate-diff`).
- Tested code commit: `2804537df444d73a95887329a7f7b11c920fc7ae`. The commit that adds this note changes only this
  file and `VERIFICATION.md`.
- Lane branches, unchanged since they were pushed:
  - `review/rockflow-verification-recovery` at `8ee645973ffc0facbe822b0578ee64d887fff3c0`;
  - `review/rockflow-analysis-reliability` at `527a48fb113ea4c20e8fea70e7eca188305c5bed`.
- Evidence: the section "Reproduction as evidence, test-only characterization, analysis field repair and call
  diagnostics" at the top of `VERIFICATION.md`.

## Commits

| Commit | What |
| --- | --- |
| `c1f5961` | Test fixture: `OtherBaselineCheck` gets `tests/__init__.py`. Smoke stays non-discovery; baseline reuse still checked. |
| `1e603e4` | Explicit test-only characterization can reach the normal Accept; real fixes keep fail-before/pass-after. |
| `8ee6459` | Deliberate reproduction as evidence only: never corrected, reviewed, committed or accepted. |
| `eb1103c` | Explicit finding text limits, precise diagnostics, one budgeted field-only repair of qualifications. |
| `527a48f` | Numeric context and timeout diagnostics; local deadline told apart from provider failure. |
| `b124ee5` | Merge of the two lanes (no conflicts); `AGENTS.md` updated. |
| `53184c7` | First review fixes: import-failure attribution, comment and docs; a wording fix later superseded. |
| `640c8b1` | Second wording fix, superseded. |
| `ae66b64` | A reproduction starts only on the operator's explicit choice, never from wording. |
| `2804537` | Fourth review fixes: no offer over a chosen option, the offer's reply is no clarification, plain reply variants. |

## Where Accept can and cannot become available

- **Reproduction.** It starts only on an explicit choice: the reply `reproduce only` to the conversation's offer, or
  `reproduction=True` / `change --reproduce-only`. `Engine._acceptance_report` adds the `reproduction` blocker
  whenever the run recorded `reproduction_request`, whatever its status. The run never reaches `ready`:
  `_reproduce` always ends in a non-continuable `evidence` blocker, the test-run approval is withdrawn, and `retry`,
  `resume_blocked` and the conversation's Continue raise `REPRODUCTION_DONE` once `reproduction` is recorded.
  `Engine.change` refuses a reproduction with an option, an item binding or an earlier candidate before anything is
  read or written.
- **Characterization.** Accept needs the usual `ready`: mandatory checks, the exact-tree approval, the independent
  review and the acceptance checks. `verification.characterizes` decides from recorded facts only: new test modules
  (and empty package markers under `tests`), no file of the original changed, every new module's tests identified,
  complete inventories on both revisions, and every added test passing on both. A request with defect wording other
  than "regression test(s)/cases/suite" keeps the fix bar, so the same pass/pass tree under a fix request stops as
  "Fix unverified" and is not eligible (`tests/test_characterization_intent.py`).
- **Approvals.** No approval is reused across a reproduction and a change: a reproduction run's approval is withdrawn
  when it is recorded, a retry is a new run with its own approval, and a resume keeps an approval only for the exact
  tree it named (unchanged behavior).
- **Analysis.** A failed field repair stops the analysis; nothing is published, so no item can be selected. A
  repaired reply is revalidated in full and published only if it passes.

## Independent reviews

Each review was done by a fresh agent that wrote none of the code. None found a way to reach Accept or to reuse an
approval.

**First review, of the merge `b124ee5`.**
1. Major, confirmed: fix requests whose words resembled "no fix" ("no fixtures", "without correct rounding", "do not
   fix unrelated tests") became reproductions, so the fix could not be made. Closed by `ae66b64`.
2. Major, confirmed: a question about reproducing skipped the routing call and staged a candidate. Closed by
   `ae66b64`.
3. Minor, confirmed: an import failure the original already had was classified as `reproduction_import_error`.
   Fixed in `53184c7`; an original module that stops importing is now `reproduction_unrelated_failure`.
4. Minor, plausible: the field-repair comment overstated that a qualification cannot affect anything. Comment fixed
   in `53184c7`: its words can add one cited read or an evidence request, never eligibility.
5. Minor, plausible, open (safe direction): a characterization request that does not qualify, and whose only defect
   wording is "regression tests", has its tests approved and run before the fix bar applies. It still ends as an
   unverified fix and is not eligible.

Docs: `INTEGRATION.md` said Continue and retry are refused for any reproduction; it now says once the outcome is
recorded.

**Second review, of `53184c7`, and third, of `640c8b1`.** Both confirmed that the wording fixes held only for the
phrasings they were tested with. Ordinary test-first requests ("Reproduce it first; don't fix it yet. Once it fails,
make format_tag strip the spaces.") and questions ("Explain how to reproduce it") still became reproductions, and
`640c8b1`'s clause splitter was quadratic on long whitespace runs. Since words cannot tell "only reproduce it" from
"reproduce it first, then fix it", `ae66b64` stops deciding from them. They only offer a reproduction, and the
operator's exact reply starts one.

**Fourth review, of `ae66b64`.** The safety goal holds. No path starts a reproduction without the operator's
reply in that turn: only `route()` sets the flag, the router model cannot inject it (`object_keys` rejects it), a
message reading "reproduce only" by itself is routed normally, and retry and resume use the run's own record. The
reply is not reused across turns, and Accept is never available. Confirmed and fixed in `2804537`:
1. Medium: words that offer a reproduction refused an ordinary "Implement option 2" before routing, and a reply that
   named an option was refused too.
2. Low: the offer's reply used up one of the three clarification answers.
3. Low: plain variants of the reply were routed as ordinary changes.
4. Low: "not correctly rounded" offered a reproduction.

Open, low:
- an early reproduction stop is marked not continuable, but a typed `continue` retries it as a new reproduction run
  (needs its own approval, never accepted; from `8ee6459`);
- the offer is shown in a project without a discovery check, and then stops as `reproduction_unsupported`.

The reviewer also asked that the characterization route to Accept (`1e603e4`) be confirmed as approved. The task
asked for it: "all added tests passing on both revisions can qualify for normal Accept after mandatory checks and
independent review."

**Fifth review, of `2804537`.** No blocker or major finding. Checked and confirmed with scripted probes:
- the offer is asked at most once per message;
- the router model cannot inject `reproduction` or the reply's `about` tag;
- a pressed button or a leading option choice suppresses the offer;
- `Engine.change` still refuses a reproduction with an item, recommendation or earlier candidate;
- the reply matcher rejects "yes", "no, reproduce only", "Reproduce only, then fix it" and replies naming an option;
- the clarification budget stays at three counted answers.

The commit touches no Accept or approval code. Open, minor:
1. The adjective "not correct" still offers a reproduction ("the total is not correct. Please fix it."); the cost
   is one extra question that does not count as a clarification. The comment in `verification.py` overstates this.
2. Narrowing the negated-fix words dropped "not fixed", "no correction(s)" and similar forms, and neither version
   reads "no need to fix" or "don't bother fixing". Those messages get no offer and are routed as ordinary
   requests (the safe direction); `--reproduce-only` and `reproduction=True` need no wording.
3. Only an option chosen at the start of the message suppresses the offer. "Reproduce what option 2 describes; do
   not fix it. Then implement option 2." gets the offer; `reproduce only` then runs a standalone reproduction with
   no option, and any other reply routes the message as usual.
4. Nit: the rewritten selection test shows the message reaching routing, not the whole ordinary run. With a router
   that selects option 2, "Implement option 2. Reproduce ... failing test only; do not fix it." plans and then
   stops on the tests-only scope ("source edits are outside the configured turn scope"), as "Implement option 2.
   Add a failing test only." does.

The reviewer's own full run on Python 3.13 also passed.

## Checks run

See `VERIFICATION.md`. In short, on `2804537`:

- full suite, Python 3.13.18 + Git 2.43.0: 1220 tests, OK, 158 skipped;
- full suite, Python 3.9.25 + Streamlit 1.50.0 + Git 2.25.1, isolated HOME: 1220 tests, OK, 2 skipped;
- focused files on both: all OK;
- demos, replay and smoke on 3.13: the same exits and output as `b89e90d`, apart from run identifiers.

## Live validation still needed

- In a disposable Studio project, "Reproduce <bug> with a failing test; do not fix it." shows the offer. Check two
  replies:
  - `reproduce only`: the reproduction stops with its recorded outcome, the dashboard shows no Continue and no
    Accept, the patch downloads, and the target branch is unchanged.
  - any other reply: the message is routed as an ordinary request.
- A test-first fix request ("Reproduce <bug> first; don't fix it yet, then make it pass") answered with anything but
  `reproduce only` is verified and accepted as a fix.
- A characterization request ("Write characterization tests only for <module>") whose tests pass on both revisions
  reaches review and Accept. The same tests under "Fix <bug>" do not.
- With the private adapter, check the troubleshooting bundle:
  - an analysis whose qualification is too long shows `field_repair` in `run.json` and in the bundle;
  - a timeout shows `stopped_by: local_deadline`, with `deadline_seconds` only if the adapter reports it.
