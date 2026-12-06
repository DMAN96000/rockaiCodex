# c25 Patch Bay (family 5: Wildcards)

**One line:** A modular patch panel: modules are rack panels with jacks, signals are cables you plug and unplug, and accept lights up only when its inputs are live.

## The idea
Show how the pieces depend on each other by wiring them. Rack of panels:
- **Model:** outputs `Implement` (Meridian-L) and `Review` (Quill-M); a rotary switch for the implementer for the next run.
- **Skills:** eight outputs (one per skill), five patched into the Run panel's `Skills` input (applied) and three unplugged (available).
- **Project:** outputs `Brief` and `Scope`.
- **Run:** inputs `Model`, `Skills`, `Brief`; output `Candidate`. Shows status, step, clock.
- **Checks:** input `Candidate`; output `Result`. **Review:** inputs `Candidate`, `Reviewer`; output `Verdict`. **Proof:** inputs `Result`, `Candidate`; output `Proof`.
- **Gate (Decisions):** inputs `Result`, `Verdict`, `Proof`, one big **Accept** switch and the other options; lamp `Ready`.
Cables are SVG bezier curves with sag, coloured by signal type (model orange, skill yellow, code blue, evidence green, review violet). A signal that does not exist (not run yet, never finished, unavailable) is a **dangling dotted cable** ending in a "no signal" cap on the output side, never a live-looking cable.

## Primary interaction
- **Drag from a jack to a compatible jack** to patch (`ctx.drag`; show a live cable following the pointer; compatible targets glow; incompatible show a plain reason: "Reviewer cannot write the change"). Drag a plug off to unplug.
- Patching a skill output into the Run's Skills input queues that skill for the next run (kernel `store.toggleSkill`, with the toast); unplugging dequeues it. Patching an `Implement` source from a different model sets the next-run model (`store.pickModel`; refuse with the reason for the review-only model). The run in flight keeps its own.
- Click a jack or cable: a **scope** panel (signal inspector) shows what is on it: the checks result for `Result`, the proof pair for `Proof`, the review verdict and caveat for `Verdict`, the diff summary for `Candidate`. `[data-rf-open="evidence"]` is the Checks panel's "Scope" button; it shows `data-rf="evidence-view"`.
- The Gate's `Ready` lamp lights only when Result, Verdict and Proof are all live. The big **Accept** switch is enabled then (ready scenario). Otherwise it names what is missing. Other options are plain buttons. `data-rf="decision"` is the gate panel.
- The older run #41 is a second Run panel in the rack (collapsed, its Candidate output a stub), patch-able into a scope to inspect it.
- Chat is an **Operator** panel at the bottom with a headset jack and a one-line input, closed by default.

## Visual identity
Vintage modular synth. Sage-olive panel `#8a9580` with silkscreen white labels, black jack sockets with brass rings `#b8893b`, cables orange `#e8702a`, yellow `#f2c230`, blue `#2f6fd6`, green `#2f9e5b`, violet `#7b4fc9`; lamps in red/green; knobs black with a white indicator. Type: `"Futura","Century Gothic","Avenir Next",Inter,sans-serif` for silkscreen labels at 12 to 13px medium, `ui-monospace` for readouts.

## Avoid
Cables must stay readable (no hairball): lay the panels so that cables mostly run left to right. Pointer maths through `ctx.point`; recompute cable paths on drag and scenario change.
