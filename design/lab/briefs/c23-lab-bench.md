# c23 Lab Bench (family 5: Wildcards)

**One line:** A lab bench: skills are vials you drop into the run's flask, the model is a dial, and evidence is slides you put under a microscope.

## The idea
The metaphor drives the controls.
- **Skill rack (left):** eight vials with label-tape names. The five applied skills are already **in the flask** as coloured layers; the three available ones stand in the rack. **Drag an available vial into the flask** (`ctx.drag`; the flask highlights as a drop target) to queue it for the next run (kernel `store.toggleSkill`; show "Queued for the next run. Run #42 keeps its current skills." and mark the vial). Click any vial (applied or not) to open its label card with what it contributes (`data-rf="skill-desc"` via `data-act="skill-info"` is fine).
- **Reaction flask (centre):** an SVG flask whose **liquid level is the run's progress** (7 steps), bubbling while running, a hairline crack and the level frozen when interrupted, stoppered and labelled when ready. The label shows run id, status chip, step and the clock. Run #41 is a cracked flask on a back shelf; click it to bring it forward and read its details without losing the current flask.
- **Microscope (right):** evidence items are **slides** in a tray (Checks, Diff, Proof, Behaviour, Review). Click a slide to slide it under the microscope; the viewport shows it (`data-rf="evidence-view"`). A **focus knob** (range input styled as a knob) zooms between coarse (summary) and fine (per-test or per-hunk detail). `[data-rf-open="evidence"]` is the first slide or an "Examine evidence" button.
- **Model dial (front):** a rotary dial with the four models at stops; click a stop or drag around it to select the model for the **next** run (kernel `store.pickModel`; the reviewer stop shows "reviewer only" and refuses with the kernel's reason). `data-rf="model"` is the dial's readout showing the selected/active model name.
- **Lab notebook (right of bench or lower):** the **decision** is a notebook page: question, protocol options as checkboxes/buttons, a signature line you click to sign (answering). `data-rf="decision"` here. Chat is the notebook's margin notes tab, closed by default.

## Visual identity
Pale sage bench `#d9e3dc`, stainless `#c8ced3`, glassware tinted teal `#2aa7a0`, amber `#e0a030`, violet `#8b6bd0`, label tape in black `#1b1d20` with white `ui-monospace` text, brass dial `#b8893b`. Body type `"Gill Sans","Gill Sans MT",Calibri,Carlito,sans-serif` 14px. Soft top-down light, no heavy skeuomorphic gradients: flat vector with a few highlights.

## Avoid
It must remain usable: every control has a text label, nothing is only an icon, and keyboard users can reach the vials, slides and dial.
