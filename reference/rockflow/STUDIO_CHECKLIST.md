# Studio implementation checklist

Use the existing disposable `rockflow-copy` for one feature at a time. Never replace its launcher, model endpoint configuration, private authentication or runner. Leave the live workspace and its backups untouched. Keep company data, credentials, runner output and private paths inside the approved work environment. Share only synthetic observations and sanitized outcomes.

## Recommended order

1. **Identify the running app.** Open a fresh App Preview session and confirm the actual loaded entry point and RockFlow package path in that session. Record its revision and observe one synthetic text-only run in the copy. A matching Git checkout does not establish which package Preview loaded.
2. **Close the diagnostics check.** Compare the existing port with the [public diagnostics paths](UPDATE_INDEX.md#published-codex-capabilities). Verify the displayed label and click path in Preview. With synthetic input, inspect the last recorded step, elapsed time and any recorded usage. Verify timeout versus generic exit with scripted fixtures. Record what the configured runner actually supplies.
3. **Check other existing capabilities.** Run the [offline quality benchmark](../../example/quality/README.md) with synthetic inputs. Check read-only Reviews and an ordinary followed-up answer through Preview. Port a missing behavior only after inspecting what the copy already implements.
4. **Pilot regression evidence.** Use the exact [Studio pilot guide](https://github.com/DMAN96000/rockaiCodex/blob/820a03a86571ddfbe9c0ed92890c768dc16a69c1/STUDIO_PILOT.md) and [dependency chain](UPDATE_INDEX.md#regression-dependency-chain). Confirm the registered synthetic harness, baseline evidence and actual check runner. Verify that a candidate without eligible evidence stops before an execution approval. With the registered example, verify the complete diff, approval for that exact tree, the original failure and candidate pass, and the separate acceptance decision. Use a synthetic target for any acceptance check.
5. **Evaluate appearance separately.** Use the [Steady Polish reference](claude/c2-steady-polish/README.md) for Quiet and Basalt. If selected, reconcile the theme mappings, preview state and styles together. Verify that preview leaves the saved look alone, that keep/reset persists the choice, and that earlier saved themes still load. Recheck project switching and the existing reply and Details controls.
6. **Separate design review from implementation.** Use [Claude Design Lab](UPDATE_INDEX.md#public-source-map) as an offline gallery. Pick a behavior and define its real acceptance criteria before proposing a port. Keep Sonnet pending until its exact ref, diff and test evidence can be compared with the changes already in the copy.

Compare actual code and local edits before each change. Transfer only the specific behavior and required interfaces. Avoid broad merges, whole-file replacements, and overlays of a patch based on a different tree. Stop the item when the active checkout, required evidence, or approval boundary is unclear.

## Per-feature record

| Field | Record |
| --- | --- |
| Feature and candidate SHA | Exact source SHA, with dependency SHA where required |
| Actual loaded entry point and package path | Confirm in the fresh Preview session and retain full paths locally |
| Baseline in `rockflow-copy` | Observed behavior, revision and local differences |
| Exact selective change | Files and functions changed, or baseline verification only |
| Synthetic App Preview evidence | User action, expected result, observed result and evidence location kept locally |
| Outcome | PASS, FAIL, PENDING or BLOCKED, with the reason and any unverified hosted or runner behavior |
