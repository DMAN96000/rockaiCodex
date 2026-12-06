# Claude C2 Steady Polish

The [public reference patch](rockflow-c2-steady-polish-public.patch) contains an alternate dashboard implementation for selective porting. This directory is outside the application runtime.

- Original public base `19bcdaee74c0fd728ef6c699bb097a2085f46a83`
- Verified tree after applying the public patch `ac76a16578f905e45e64ec97df86b3e7498f2a8b`
- Patch SHA-256 `bb466fa01506d38221f97652630d8d57a3aa34fc8635f484d5fe632a2d788838`

The public copy redacts one reference in `VERIFICATION.md`. Applying it on the original base reproduced the source implementation and tests byte for byte.

## What to port

- **Appearance.** Quiet and Basalt each have a session-only **Preview**. Leaving Appearance or closing Settings ends the preview. **Use this look** and **Reset to Quiet** persist a selection. Earlier saved themes and accents continue to display until the operator selects a look.
- **Navigation and prose.** All projects starts the Settings row, with named icon controls in narrow lanes. Add project and Add model lead their lists. Long messages show a preview and an expand control, with actions outside the fold.
- **Task status.** The line above the composer uses the model and workflow step already recorded by RockFlow.

The published app already has overlapping navigation, folding, add controls and run status, along with later Reviews, Details and follow-up behavior. A direct apply check against the published application base `bfa04a26961903e03a076ad783284048181768d0` fails in seven paths. To port Appearance in Studio, inspect the preview state, theme mappings, and CSS together, and reconcile them with the published Settings and conversation behavior.
