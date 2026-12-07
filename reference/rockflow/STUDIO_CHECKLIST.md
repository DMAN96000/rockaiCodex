# Studio implementation checklist

Use the existing disposable `rockflow-copy` for one feature at a time. Never replace its launcher, model endpoint configuration, private authentication or runner. Leave the live workspace and its backups untouched. Keep company data, credentials, runner output and private paths inside the approved work environment. Share only synthetic observations and sanitized outcomes.

## Recommended order

1. **Identify the running app.** Start with read-only checks in the copy. In a fresh App Preview session, confirm the loaded entry point, RockFlow package path and revision. Read the working-tree status, local diff and registered check configuration before editing or running project checks. Observe one synthetic text-only run in the copy. Confirm the paths in the active session itself.
2. **Close the diagnostics check.** Compare the existing port with the [public diagnostics paths](UPDATE_INDEX.md#published-codex-capabilities). Verify the displayed label and click path in Preview. With synthetic input, inspect the last recorded step, elapsed time and any recorded usage. Verify timeout versus generic exit with scripted fixtures. Record what the configured runner actually supplies.
3. **Check other existing capabilities.** Run the [offline quality benchmark](../../example/quality/README.md) with synthetic inputs. Check read-only Reviews and an ordinary followed-up answer through Preview. Port a missing behavior only after inspecting what the copy already implements.
4. **Pilot regression evidence in the disposable copy.** Pin `23b9b62d3c6abb9277cc4baa4d52aae117a99fc8` for this controlled pilot. Read its [Studio pilot guide](https://github.com/DMAN96000/rockaiCodex/blob/23b9b62d3c6abb9277cc4baa4d52aae117a99fc8/STUDIO_PILOT.md), the [exact delta from prerequisite `820a03a`](https://github.com/DMAN96000/rockaiCodex/compare/820a03a86571ddfbe9c0ed92890c768dc16a69c1...23b9b62d3c6abb9277cc4baa4d52aae117a99fc8), and the [dependency chain](UPDATE_INDEX.md#regression-dependency-chain). Confirm which prerequisites are present and trace the registered synthetic harness to the actual check runner before approving execution. Record missing evidence and stop if the runner or capture cannot be established.
   - Test a repair with missing setup. Confirm that the stop names what is missing and offers neither execution approval nor Continue. A status banner can mislead. Record the actual controls and evidence alongside the banner.
   - With an eligible registered example, inspect the full source and test diff. Verify that the evidence statement precedes the button and that execution approval binds to that exact tree. A revision to the tree requires fresh approval. Verify the same named case fails on the original source and passes on the candidate, with complete output and the actual command recorded by the Studio runner. Hosted runner and output are still unverified.
   - Confirm that check execution leaves the synthetic target unchanged. If checking acceptance, use the separate acceptance action on the reviewed candidate and verify the synthetic target only then advances. Record the outcome for the copy before considering anything further.
5. **Evaluate appearance separately.** Use the [Steady Polish reference](claude/c2-steady-polish/README.md) for Quiet and Basalt. If selected, reconcile the theme mappings, preview state and styles together. Verify that preview leaves the saved look alone, that keep/reset persists the choice, and that earlier saved themes still load. Recheck project switching and the existing reply and Details controls.
6. **Use the design and catalog references.** Use [Claude Design Lab and the reviewed Sonnet entry](UPDATE_INDEX.md#public-source-map) for reference. Pick a design behavior and define its acceptance criteria before proposing a port. Sonnet supplies catalog documentation and tests, with no runtime port to perform.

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
