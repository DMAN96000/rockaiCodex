/* c22 Light Table. Family 5, Wildcards.
   Metaphor: evidence as physical sheets on a lit glass table. Base and Candidate are transparencies that multiply onto each other on a
   registration peg bar (removed lines print red, added lines print blue, a nudge off the pegs makes everything double). Papers (checks,
   run, older run, notes, approval slip) come out of a drawer. Skills are coloured gels that light the hunks they shaped. A loupe magnifies
   whatever lies under it. Decisions are rubber stamps pressed onto the approval slip.
   Way back: Reset table, Esc (note, loupe, solo), the X on every tab, R to re-register. */
RF.register({
  id: 'c22', n: 22, family: 'wild', name: 'Light Table',
  oneLine: 'Lay translucent sheets of base and candidate on a glowing table, fade and offset them, and read the difference through a loupe.',
  howItWorks: 'Base and Candidate are transparencies that multiply onto each other on a peg bar: removed lines print red, added lines print blue, and nudging one sheet off the pegs makes every line double like a misregistered print. Papers (checks, run, notes, slip) come out of a drawer. Skills are gels that light the hunks they shaped, and decisions are rubber stamps pressed onto an approval slip.',
  tryThis: [
    'Drag the Candidate sheet a few pixels off the pegs and watch every line double, then press R (or Register) to snap it back.',
    'Press L for the loupe and sweep it over the changed lines. It magnifies everything under it, including sheets you have faded with the dimmer.',
    'Click the swatch of a skill gel: only the hunks that skill shaped stay lit. Click the gel name to read what the skill contributes.',
    'Press a stamp, or drag it onto the table. In Running and Interrupted, press the locked Accept into main stamp and see what is missing.'
  ],
  bestFor: 'Seeing exactly what changed by laying evidence over evidence, and deciding with the proof still under your hand.',
  tradeoff: 'Overlaying is playful but not efficient: reading several papers at once means shuffling them, and long diffs scroll a small window.',
  visual: 'Dark room, luminous ice-white glass, brass loupe and model tag, red and blue registration inks, Gill Sans and Charter.',
  accent: '#b8893b',
  modules: {
    chat: 'A tracing-paper note curled into the lower right corner of the table. Closed by default; click the curl to unroll the thread.',
    model: 'Brass tag in the top strip. Click it for the model popover and the next-run picker.',
    skills: 'Gel tray under the table: swatch lays the gel, the name opens what the skill contributes.',
    project: 'Project notes paper in the drawer (brief, constraints, notes), plus the project name in the strip and the file tabs above the table.',
    run: 'Exposure strip on top (status, seven frames, step, clock) and the Run sheet paper in the drawer.',
    evidence: 'Base and Candidate transparencies on the pegs, and the Checks paper (drawer, key 3) with proof, review and numbers.',
    decisions: 'Stamp pad under the table, always visible; stamping presses the mark onto the Approval slip paper.'
  },
  css: `
.rf-root { --rf-bg: #1c2126; --rf-surface: #f7fbfd; --rf-wash: #e8f1f6; --rf-wash2: #d6e5ee; --rf-fg: #1c2126; --rf-muted: #4d5d68; --rf-line: #bccfda; --rf-accent: #2b6fd6; --rf-on-accent: #fff;
  --rf-ok: #1f7a4f; --rf-warn: #a86a00; --rf-bad: #c4352a; --rf-live: #2b6fd6; --rf-add: #dde8fb; --rf-del: #fbe3df;
  --rf-focus: #f3e7c6; --rf-font: "Gill Sans", "Gill Sans MT", Calibri, Carlito, sans-serif; --c22-serif: Charter, "Bitstream Charter", Georgia, serif; --c22-brass: #b8893b; --c22-night: #1c2126; }
.c22-sheet, .c22-note, .rf-pop { --rf-focus: #2b6fd6; }
.rf-app { background: radial-gradient(900px 520px at 55% 40%, #232b32, #14181c 80%); color: #dce8ef; }

/* top strip: the exposure timer */
.c22-top { position: absolute; left: 0; right: 0; top: 0; height: 56px; display: flex; align-items: center; gap: 20px; padding: 0 16px 0 18px; background: #12161a; border-bottom: 1px solid #2b343b; }
.c22-brand { flex: 1; min-width: 0; line-height: 1.25; } .c22-brand b { display: block; font-size: 17px; font-weight: 700; letter-spacing: .01em; color: #f1f6f9; }
.c22-brand span { display: block; font-size: 12.5px; color: #93a8b5; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.c22-exp { display: flex; align-items: center; gap: 18px; }
.c22-top .rf-status { font-size: 14px; } .c22-top .rf-status.t-live { color: #8dbcff; } .c22-top .rf-status.t-ok { color: #6fdba5; } .c22-top .rf-status.t-stop { color: #ff9184; }
.c22-top .rf-dot.t-live { background: #8dbcff; } .c22-top .rf-dot.t-ok { background: #6fdba5; } .c22-top .rf-dot.t-stop { background: #ff9184; }
.c22-film { display: grid; gap: 3px; } .c22-frames { display: flex; gap: 3px; }
.c22-frames i { width: 21px; height: 22px; display: grid; place-items: center; border-radius: 2px; font: 700 12px/1 var(--rf-font); font-style: normal; color: #93a8b5; border: 1px solid #3b4852; background: #1a2025; position: relative; }
.c22-frames i.s-done { background: #3fae7a; border-color: #3fae7a; color: #0c2418; } .c22-frames i.s-current { background: #6aa8ff; border-color: #6aa8ff; color: #0b2347; box-shadow: 0 0 10px rgba(106, 168, 255, .6); }
.c22-frames i.s-stopped { background: #ff7e70; border-color: #ff7e70; color: #3a0b06; } .c22-frames i.s-notreached { border-style: dashed; color: #6c7f8c; }
.c22-film span { font-size: 12.5px; color: #c8d8e2; white-space: nowrap; }
.c22-clock { display: grid; justify-items: end; line-height: 1.1; } .c22-clock small { font-size: 12px; color: #93a8b5; }
.c22-clock b { font: 600 22px/1.1 var(--rf-mono); letter-spacing: .02em; color: #f3e7c6; font-variant-numeric: tabular-nums; }
.c22-top .rf-model { position: relative; padding: 6px 13px 6px 24px; border: 0; border-radius: 3px 15px 15px 3px; background: linear-gradient(180deg, #e0b863, #b8893b); color: #2a1c04; font-weight: 700; box-shadow: inset 0 1px 0 rgba(255, 255, 255, .45), 0 1px 0 #000; }
.c22-top .rf-model::before { content: ""; position: absolute; left: 8px; top: 50%; width: 8px; height: 8px; margin-top: -4px; border-radius: 50%; background: #12161a; box-shadow: inset 0 1px 2px rgba(0, 0, 0, .7), 0 1px 0 rgba(255, 255, 255, .35); }
.c22-top .rf-model:hover { filter: brightness(1.08); } .c22-top .rf-model-r { color: #4e3708; }
.c22-slips { padding: 6px 12px; border-radius: 6px; background: #2a3238; color: #f1f6f9; font-weight: 600; border: 1px solid #44525c; white-space: nowrap; } .c22-slips:hover { background: #36404a; }
.c22-slips b { display: inline-grid; place-items: center; min-width: 20px; height: 20px; margin-right: 6px; border-radius: 10px; background: #f3e7c6; color: #2a1c04; font-size: 12px; }

.c22-main { position: absolute; left: 0; right: 0; top: 56px; bottom: 0; display: flex; gap: 12px; padding: 10px 14px 12px 12px; }

/* sheet drawer */
.c22-drawer { flex: none; width: 212px; display: flex; flex-direction: column; gap: 7px; padding: 10px 9px 10px; border-radius: 8px; background: #161b1f; box-shadow: inset 0 3px 10px rgba(0, 0, 0, .55), 0 0 0 1px #2b343b; overflow: auto; }
.c22-dr-h b { display: block; font-size: 15px; color: #f1f6f9; } .c22-dr-h span, .c22-dr-g span { font-size: 12px; color: #8ea3b0; }
.c22-dr-g { margin-top: 4px; font-size: 13px; font-weight: 700; color: #c5d6e0; line-height: 1.2; } .c22-dr-g span { display: block; font-weight: 400; }
.c22-slot { position: relative; display: flex; align-items: stretch; gap: 4px; }
.c22-slot-b { position: relative; flex: 1; min-width: 0; display: grid; align-content: center; gap: 1px; padding: 6px 8px 6px 15px; border-radius: 3px; background: linear-gradient(#f6fafc, #e3edf3); color: #1c2126; text-align: left;
  box-shadow: 0 2px 0 #aebfca, 0 3px 0 #11161a, 0 5px 0 -1px #c4d3dc, 0 6px 0 -1px #11161a; transition: transform .15s; margin-bottom: 6px; }
.c22-slot-b:hover { transform: translateY(-2px); } .c22-edge { position: absolute; left: 0; top: 0; bottom: 0; width: 6px; border-radius: 3px 0 0 3px; background: var(--ink); }
.c22-slot-t { font-size: 14px; font-weight: 700; line-height: 1.2; } .c22-slot-s { font-size: 12px; color: #4d5d68; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.c22-slot.is-on .c22-slot-b { background: transparent; box-shadow: none; border: 1.5px dashed #46545e; color: #9bb0bd; transform: none; padding-left: 14px; } .c22-slot.is-on .c22-slot-s { color: #8ea3b0; } .c22-slot.is-on .c22-edge { opacity: .55; }
.c22-slot.is-on .c22-slot-t::after { content: " on the table"; font-weight: 400; font-size: 12px; }
.c22-slot kbd, .c22-slot-x { flex: none; width: 24px; align-self: center; margin-bottom: 6px; display: grid; place-items: center; font: 600 12px var(--rf-font); color: #7f95a3; }
.c22-slot-x { height: 24px; border-radius: 12px; color: #c5d6e0; } .c22-slot-x:hover { background: #36404a; }
.c22-legend { margin-top: 6px; display: flex; flex-wrap: wrap; gap: 2px 10px; padding: 8px 4px 0; font-size: 12.5px; color: #c5d6e0; } .c22-legend i { display: inline-block; width: 18px; height: 9px; margin-right: 8px; border-radius: 1px; vertical-align: 0; } .c22-legend .r { background: #e0453a; } .c22-legend .b { background: #2b6fd6; } .c22-legend .k { background: #20272d; box-shadow: 0 0 0 1px #6b7c88; }
.c22-keys { display: none; margin-top: 8px; font-size: 12px; line-height: 1.4; color: #8ea3b0; padding-top: 6px; border-top: 1px solid #2b343b; }
.c22-kgrid { display: grid; margin: 8px 0 0; padding-top: 8px; border-top: 1px solid #2b343b; grid-template-columns: 1fr 1fr; gap: 4px 6px; font-size: 12.5px; color: #b7cad6; } .c22-kgrid span { display: flex; align-items: center; min-width: 0; white-space: nowrap; }
.c22-kgrid kbd { flex: none; min-width: 24px; margin-right: 6px; padding: 0 5px; text-align: center; border-radius: 3px; border: 1px solid #44525c; background: #232b31; color: #f3e7c6; font: 600 12px/18px var(--rf-mono); }
.c22-kgrid p { grid-column: 1 / -1; margin: 2px 0 0; font-size: 12px; color: #8ea3b0; }
.c22-slot-st { font-weight: 700; color: #8a2a21; } .c22-slot.is-on .c22-slot-st { color: #ff9184; }

/* table column */
.c22-table { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 7px; }
.c22-bar { display: flex; align-items: center; gap: 10px; min-height: 32px; }
.c22-files { flex: 1; min-width: 0; display: flex; gap: 4px; overflow-x: auto; padding: 1px 1px 3px; scrollbar-width: thin; }
.c22-files.is-more-r { -webkit-mask-image: linear-gradient(90deg, #000 calc(100% - 44px), transparent); mask-image: linear-gradient(90deg, #000 calc(100% - 44px), transparent); }
.c22-files.is-more-l { -webkit-mask-image: linear-gradient(90deg, transparent, #000 44px); mask-image: linear-gradient(90deg, transparent, #000 44px); }
.c22-files.is-more-l.is-more-r { -webkit-mask-image: linear-gradient(90deg, transparent, #000 44px, #000 calc(100% - 44px), transparent); mask-image: linear-gradient(90deg, transparent, #000 44px, #000 calc(100% - 44px), transparent); }
.c22-file { flex: none; display: inline-flex; align-items: center; gap: 6px; padding: 5px 11px; border-radius: 4px; background: #232b31; border: 1px solid #3a4751; color: #cfdde6; font-size: 13px; white-space: nowrap; }
.c22-file:hover { background: #2d373e; } .c22-file em { font-style: normal; font-size: 12px; color: #9fb3c0; }
.c22-file.is-sel { background: #f4fbff; color: #1c2126; border-color: #f4fbff; box-shadow: 0 0 14px rgba(190, 230, 255, .35); } .c22-file.is-sel em { color: #4d5d68; }
.c22-file.is-planned { border-style: dashed; color: #8ea3b0; background: transparent; cursor: default; }
.c22-file i { width: 9px; height: 9px; border-radius: 2px; background: var(--g); box-shadow: 0 0 0 1px rgba(0, 0, 0, .35); }
.c22-tools { flex: none; display: flex; gap: 6px; }
.c22-tool { display: inline-flex; align-items: center; gap: 6px; padding: 5px 11px; border-radius: 4px; background: #232b31; border: 1px solid #3a4751; color: #e1ecf2; font-size: 13px; white-space: nowrap; }
.c22-tool:hover { background: #2d373e; } .c22-tool[aria-pressed="true"] { background: linear-gradient(#e0b863, #b8893b); color: #2a1c04; border-color: #e0b863; font-weight: 700; }
.c22-tabs { display: flex; flex-wrap: wrap; gap: 6px; min-height: 34px; }
.c22-tab { display: flex; align-items: center; gap: 2px; height: 34px; padding: 0 5px 0 4px; border-radius: 4px 4px 0 0; background: #232b31; border-bottom: 3px solid var(--ink); color: #dce8ef; }
.c22-tab.is-active { background: #36424b; box-shadow: 0 -2px 10px rgba(190, 230, 255, .15); }
.c22-tab-n { padding: 3px 7px 3px 5px; font-size: 13px; font-weight: 700; border-radius: 3px; white-space: nowrap; } .c22-tab-n:hover { background: #3d4b55; }
.c22-dim-l { display: none; padding-left: 7px; font-size: 12px; color: #9fb3c0; } .c22-tab:first-child .c22-dim-l { display: inline; }
.c22-dim { -webkit-appearance: none; appearance: none; width: 66px; height: 18px; background: transparent; margin: 0 4px; cursor: ew-resize; }
.c22-dim::-webkit-slider-runnable-track { height: 4px; border-radius: 2px; background: linear-gradient(90deg, #3a4751, #dfeaf1); }
.c22-dim::-webkit-slider-thumb { -webkit-appearance: none; width: 12px; height: 16px; margin-top: -6px; border-radius: 2px; background: #f4fbff; border: 1px solid #1c2126; box-shadow: 0 1px 3px rgba(0, 0, 0, .5); }
.c22-ib { width: 24px; height: 24px; display: grid; place-items: center; border-radius: 4px; color: #b7cad6; } .c22-ib:hover { background: #46555f; color: #fff; } .c22-ib[aria-pressed="true"] { background: #f3e7c6; color: #2a1c04; }

.c22-glass { position: relative; flex: 1; min-height: 0; border: 7px solid #0b0e10; border-radius: 10px; box-shadow: 0 0 0 1px #34414a, 0 0 70px rgba(150, 215, 255, .2); background: #0b0e10; }
.c22-stage { --cx: calc(50% - 20px); position: absolute; inset: 0; isolation: isolate; overflow: hidden; border-radius: 3px;
  background: radial-gradient(ellipse 72% 80% at 50% 44%, #ffffff 0%, #f4fbff 36%, #d9ecf7 100%); }
.c22-stage::before { content: ""; position: absolute; inset: 0; z-index: 0; pointer-events: none; opacity: .5;
  background: linear-gradient(rgba(60, 120, 160, .09) 1px, transparent 1px) 0 0 / 40px 40px, linear-gradient(90deg, rgba(60, 120, 160, .09) 1px, transparent 1px) 0 0 / 40px 40px; }
.c22-stage::after { content: ""; position: absolute; inset: 0; z-index: 90; pointer-events: none; box-shadow: inset 0 0 36px rgba(40, 90, 130, .28), inset 0 0 0 1px rgba(20, 50, 80, .25); }
.c22-pegbar { position: absolute; left: 0; right: 0; top: 36px; height: 20px; z-index: 1; background: linear-gradient(#e6edf1, #a9bac5 60%, #8fa3b0); border-top: 1px solid #fff; border-bottom: 1px solid #6f8594; box-shadow: 0 2px 4px rgba(20, 50, 80, .25); }
.c22-peg { position: absolute; z-index: 30; left: calc(var(--cx) + var(--px) - 6px); top: 40px; width: 12px; height: 12px; border-radius: 50%; pointer-events: none; background: radial-gradient(circle at 35% 30%, #fff, #b9c9d3 55%, #6f8594); box-shadow: 0 1px 2px rgba(0, 0, 0, .55); }
/* Stage order: transparencies (one isolated group, 20), gels 29, pegs 30, papers 40-80. The papers live in a wrapper with no z-index, so their own z-index
   competes with the pegs directly: a paper laid over a peg covers it. */
.c22-sheets { position: absolute; inset: 0; z-index: 20; isolation: isolate; }
.c22-papers { position: absolute; inset: 0; }

.c22-regnote { position: absolute; z-index: 95; left: 14px; top: 10px; font-size: 13px; font-weight: 600; color: #26465e; background: rgba(255, 255, 255, .72); padding: 3px 9px; border-radius: 3px; pointer-events: none; }
.c22-regnote.is-off { color: #8a2a21; } .c22-regnote:empty { display: none; }
.c22-empty { position: absolute; z-index: 5; left: 50%; top: 46%; transform: translate(-50%, -50%); text-align: center; color: #3d5a6e; font-size: 15px; display: none; } .c22-empty b { display: block; font-size: 17px; margin-bottom: 4px; }
.c22-glass[data-empty="1"] .c22-empty { display: block; }
.c22-glass.has-loupe .c22-stage, .c22-glass.has-loupe .c22-sheet, .c22-glass.has-loupe .c22-sh-body { cursor: none; }

/* sheets */
.c22-sheet { position: absolute; top: 34px; left: var(--lx); width: var(--w); max-height: calc(100% - 44px); display: flex; flex-direction: column; opacity: var(--op, 1); transform: translate(var(--dx, 0px), var(--dy, 0px)); outline: none; cursor: grab; transition: opacity .18s; }
.c22-sheet:active { cursor: grabbing; }
.c22-sheet[data-kind="trans"] { --w: min(860px, calc(100% - 170px)); --lx: calc(var(--cx) - var(--w) / 2); mix-blend-mode: multiply; }
.c22-sheet[data-kind="paper"] { --w: min(var(--pw), 56%); --lx: calc(100% - var(--w) - 22px); }
.c22-sheet[data-kind="trans"][data-flip="1"] { mix-blend-mode: normal; opacity: 1; } .c22-sheet[data-kind="trans"][data-flip="1"] .c22-back { background: #fdfeff; } .c22-sheet[data-kind="trans"][data-flip="1"] .c22-sh-head { padding-left: 14px; padding-right: 14px; }
.c22-sheet.is-faded, .c22-sheet.is-faded[data-kind="trans"][data-flip="1"] { opacity: .07; pointer-events: none; }
/* papers underneath another paper are veiled so that peeking edges read as depth, not as stray fragments */
.c22-sheet.is-under .c22-face { filter: brightness(.93) saturate(.85); }
.c22-sheet.is-under .c22-sh-body { opacity: .3; }
.c22-sheet.is-under { cursor: pointer; }
.c22-sheet.is-snap { transition: opacity .18s, transform .22s cubic-bezier(.3, 1.4, .5, 1); }
.c22-sheet.is-new { animation: c22-lay .3s ease-out; } @keyframes c22-lay { from { opacity: 0; margin-top: -16px; } }
.c22-sheet.is-flipping { animation: c22-flip .26s ease-in-out; } @keyframes c22-flip { 50% { transform: translate(var(--dx, 0px), var(--dy, 0px)) scaleX(.02); } }
.c22-sheet.is-flash .c22-face { animation: c22-pulse .7s ease-out; } @keyframes c22-pulse { 30% { box-shadow: 0 0 0 4px var(--ink), 0 8px 24px rgba(15, 60, 95, .3); } }
.c22-sheet[data-flip="0"] .c22-back, .c22-sheet[data-flip="1"] .c22-front { display: none; }
.c22-face { position: relative; flex: 1; min-height: 0; display: flex; flex-direction: column; background: var(--paper, #fdfeff); border: 1px solid rgba(28, 33, 38, .22); border-left: 6px solid var(--ink); border-radius: 3px; box-shadow: 0 1px 0 rgba(28, 33, 38, .12), 0 8px 20px rgba(15, 60, 95, .16); color: #1c2126; }
.c22-sheet.is-active .c22-face { box-shadow: 0 0 0 1.5px var(--ink), 0 10px 26px rgba(15, 60, 95, .26); }
.c22-sh-head { flex: none; position: relative; padding: 9px 14px 7px; border-bottom: 1px solid rgba(28, 33, 38, .16); display: flex; align-items: baseline; gap: 10px; flex-wrap: wrap; }
.c22-sh-head b { font-size: 14.5px; font-weight: 700; } .c22-sh-head span { font-size: 12.5px; color: #4d5d68; }
.c22-sheet[data-kind="trans"] .c22-sh-head { padding-top: 26px; }
.c22-sheet[data-sheet="base"] .c22-sh-head { padding-right: calc(50% + 14px); } .c22-sheet[data-sheet="cand"] .c22-sh-head { padding-left: calc(50% + 14px); }
.c22-sheet[data-kind="trans"] .c22-sh-head span { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; min-width: 0; flex: 1; }
.c22-sheet[data-kind="trans"] .c22-sh-head i.c22-tag { flex: none; font-style: normal; font-size: 12px; font-weight: 700; line-height: 1.25; padding: 0 7px; border-radius: 3px; border: 1.5px dashed currentColor; color: #8a2a21; background: rgba(255, 255, 255, .5); }
.c22-sheet[data-kind="trans"] .c22-sh-head i.c22-tag.is-partial { color: #26465e; }
.c22-hole { position: absolute; top: 4px; left: calc(50% + var(--hx) - 8px); width: 16px; height: 16px; border-radius: 50%; background: #f5fbff; box-shadow: inset 0 0 0 2px rgba(28, 33, 38, .6), inset 0 2px 4px rgba(28, 33, 38, .4); }
.c22-sh-body { flex: 1; min-height: 0; overflow: auto; padding: 10px 14px 14px; font-size: 13.5px; line-height: 1.45; cursor: auto; }
.c22-sh-body.is-print { padding: 0; overflow: hidden; position: relative; cursor: grab; display: flex; flex-direction: column; }
.c22-win { flex: 1 1 auto; min-height: 0; overflow: hidden; } .c22-code { flex: none; padding-bottom: 8px; will-change: transform; }
.c22-thumb { position: absolute; right: 3px; width: 4px; border-radius: 2px; background: rgba(28, 33, 38, .38); pointer-events: none; }

/* printed code rows, shared by Base and Candidate so that their grids register exactly */
.c22-h { position: relative; } .c22-h.is-dim { opacity: .2; } .c22-h.is-lit { background-clip: padding-box; }
.c22-hh { height: 26px; line-height: 26px; padding-left: 16px; font: 600 12px/26px var(--rf-font); color: #3e4e5a; border-top: 1px dashed rgba(28, 33, 38, .3); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.c22-h:first-child .c22-hh { border-top: 0; }
.c22-r { display: grid; grid-template-columns: 16px 1fr; height: 19px; font: 12px/19px var(--rf-mono); white-space: pre; color: #20272d; }
.c22-r b { text-align: center; font-weight: 700; } .c22-r code { font: inherit; overflow: hidden; text-overflow: ellipsis; padding-right: 8px; }
.c22-r.del { color: #b9301f; background: rgba(224, 69, 58, .13); } .c22-r.add { color: #1f58bd; background: rgba(43, 111, 214, .12); }
.c22-r.blank { background: repeating-linear-gradient(0deg, transparent 0 18px, rgba(28, 33, 38, .06) 18px 19px); }
.c22-unfin { height: 38px; padding: 9px 0 0 16px; font: italic 13px var(--rf-font); color: #4d5d68; } .c22-unfin.is-ghost { visibility: hidden; }
.c22-none { padding: 14px; color: #4d5d68; }

/* papers */
.c22-sheet[data-kind="paper"] .c22-face { background: #fdfeff; }
.c22-sh-body h3 { font-size: 13.5px; margin: 14px 0 5px; } .c22-sh-body h3:first-child { margin-top: 0; } .c22-sh-body p { margin: 0 0 6px; } .c22-sh-body .m { color: #4d5d68; font-size: 13px; }
.c22-sh-body ul.dots { list-style: disc; padding-left: 18px; } .c22-sh-body ul.dots li { margin: 2px 0; }
.c22-sh-body .rf-steps li { font-size: 13.5px; } .c22-sh-body .rf-step-note { font-size: 12.5px; }
.c22-verdict { font-weight: 700; font-size: 15px; padding: 7px 10px; border-radius: 3px; margin-bottom: 8px; background: #e8f1f6; border-left: 4px solid #4d5d68; }
.c22-verdict.t-ok { background: #e3f4ea; border-color: #1f7a4f; } .c22-verdict.t-stop { background: #fbe9e6; border-color: #c4352a; } .c22-verdict.t-live { background: #e6effc; border-color: #2b6fd6; }
.c22-cmp { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-bottom: 8px; } .c22-cmp div { padding: 6px 9px; background: #f0f6f9; border-radius: 3px; font-size: 13px; } .c22-cmp small { display: block; color: #4d5d68; font-size: 12px; }
.c22-tl { display: grid; gap: 0; } .c22-t { display: flex; flex-wrap: wrap; align-items: baseline; gap: 1px 10px; padding: 5px 0 5px 8px; border-bottom: 1px solid #dbe6ec; font-size: 12.5px; } .c22-t code { font-weight: 600; font-size: 12px; }
.c22-t em { font-style: normal; font-size: 12px; padding: 0 6px; border-radius: 3px; background: #e3edf3; color: #3e4e5a; } .c22-t span { color: #4d5d68; }
.c22-t .b-fail { color: #b9301f; font-weight: 700; } .c22-t .c-pass { color: #1f7a4f; font-weight: 700; } .c22-t.is-proof { border-left: 3px solid var(--c22-brass); background: #fbf5e6; padding-left: 7px; }
.c22-ba { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; } .c22-ba div { padding: 7px 9px; border-radius: 3px; font-size: 12.5px; border: 1px solid #dbe6ec; } .c22-ba b { display: block; font-size: 13px; }
.c22-ba .bad { background: #fdf0ee; border-color: #efb9b1; } .c22-ba .good { background: #eaf6ee; border-color: #a7d6b7; }
.c22-flipnote { margin-top: 12px; font-size: 12.5px; color: #4d5d68; }
.c22-ev3 { padding: 6px 9px; background: #f7f1df; border-radius: 3px; font-size: 13px; margin: 0 0 6px; }
.c22-ev { display: grid; grid-template-columns: auto 1fr; gap: 3px 10px; font-size: 13px; } .c22-ev dt { color: #4d5d68; } .c22-ev dd { margin: 0; }
.c22-evl { display: grid; gap: 3px; } .c22-evl li { display: grid; grid-template-columns: 46px 1fr; gap: 8px; font-size: 13px; } .c22-evl time { font: 12px var(--rf-mono); color: #4d5d68; padding-top: 1px; }
.c22-note-k { display: inline-block; font-size: 12px; font-weight: 700; padding: 0 6px; border-radius: 3px; margin-right: 6px; background: #e3edf3; } .c22-note-k.fact { background: #dcefe3; color: #1d5a37; } .c22-note-k.hypothesis { background: #fbefc8; color: #5e4300; } .c22-note-k.rejected { background: #f7dcd7; color: #7a2218; }
.c22-nl li { padding: 5px 0; border-bottom: 1px solid #e0eaf0; font-size: 13px; } .c22-nl li small { display: block; font-size: 12px; color: #4d5d68; }
.c22-pips { display: flex; gap: 3px; margin: 4px 0 8px; } .c22-pips i { width: 22px; height: 22px; display: grid; place-items: center; border-radius: 2px; border: 1px solid #b7c8d3; font: 700 12px var(--rf-font); font-style: normal; color: #4d5d68; }
.c22-pips i.s-done { background: #3fae7a; border-color: #3fae7a; color: #0c2418; } .c22-pips i.s-stopped { background: #ff7e70; border-color: #ff7e70; color: #3a0b06; } .c22-pips i.s-notreached { border-style: dashed; }
.c22-mini { border: 1px solid #dbe6ec; border-radius: 3px; overflow: hidden; margin: 4px 0 8px; } .c22-mini .c22-r { height: 19px; }

/* the approval slip: serif, like a form */
.c22-slip { font-family: var(--c22-serif); } .c22-slip h3 { font-family: var(--rf-font); }
.c22-slip-q { font-size: 18px; line-height: 1.3; font-weight: 700; margin: 2px 0 8px; } .c22-slip-why { font-size: 14px; font-style: italic; color: #3e4e5a; }
.c22-sl { display: grid; gap: 4px; margin: 6px 0 12px; } .c22-sl li { display: grid; grid-template-columns: 20px auto 1fr; gap: 6px; align-items: baseline; font-size: 13.5px; padding: 3px 4px; border-radius: 2px; }
.c22-sl li .rf-ic { color: #1f7a4f; } .c22-sl li.no .rf-ic { color: #c4352a; } .c22-sl li.no { background: #fcefed; } .c22-sl li span { color: #3e4e5a; } .c22-sl li.is-flash { animation: c22-miss 1.1s ease-out; } @keyframes c22-miss { 25% { background: #f8b8b0; } }
.c22-so { display: grid; gap: 3px; margin: 4px 0 8px; font-size: 13.5px; } .c22-so li::before { content: "\\25A1"; margin-right: 8px; color: #4d5d68; } .c22-so li span { color: #4d5d68; }
.c22-imp { position: relative; margin: 12px 0 6px 6px; padding: 8px 14px; width: max-content; max-width: 92%; border: 3px double var(--sk, #1f7a4f); border-radius: 6px; color: var(--sk, #1f7a4f); transform: rotate(-5deg); font-family: var(--rf-font); font-weight: 800; font-size: 19px; line-height: 1.15; opacity: .92; mix-blend-mode: multiply; }
.c22-imp small { display: block; font-size: 12px; font-weight: 600; margin-top: 2px; } .c22-imp.is-fresh { animation: c22-thump .5s cubic-bezier(.2, .9, .3, 1.2); }
@keyframes c22-thump { 0% { transform: rotate(-14deg) scale(2.3); opacity: 0; } 60% { transform: rotate(-5deg) scale(.93); opacity: 1; } 100% { transform: rotate(-5deg) scale(1); } }
.c22-impnote { font-size: 13.5px; margin-bottom: 4px; } .c22-impnote button, .c22-more2 button.u { color: #2b6fd6; text-decoration: underline; text-underline-offset: 2px; }
.c22-more2 { margin-top: 14px; padding-top: 8px; border-top: 1px dashed #aebfca; } .c22-more2 > div { margin: 8px 0; font-size: 13.5px; } .c22-more2 b { font-weight: 700; }
.c22-opts { display: flex; flex-wrap: wrap; gap: 5px; margin-top: 4px; } .c22-opts button { padding: 3px 10px; border: 1px solid #8ea3b0; border-radius: 3px; font: 600 12.5px var(--rf-font); background: #f4fbff; } .c22-opts button:hover { background: #fff; border-color: #2b6fd6; }

/* gel squares lying on the glass */
.c22-gelcol { position: absolute; z-index: 29; left: 12px; top: 70px; display: grid; gap: 8px; }
.c22-gelsq { width: 46px; height: 46px; display: grid; place-items: center; border-radius: 4px; background: color-mix(in srgb, var(--g) 78%, transparent); mix-blend-mode: multiply; box-shadow: inset 0 0 0 1.5px color-mix(in srgb, var(--g) 70%, #000), 0 4px 10px rgba(15, 60, 95, .2); font: 700 14px var(--rf-font); color: #1c2126; }
.c22-gelsq:hover { filter: saturate(1.3); }

/* loupe */
.c22-lens { position: absolute; z-index: 96; display: none; width: 172px; height: 172px; pointer-events: none; }
.c22-lens-in { position: absolute; inset: 0; border-radius: 50%; overflow: hidden; background: #f4fbff; }
.c22-lens-in .c22-stage { position: absolute; inset: auto; left: 0; top: 0; transform-origin: 0 0; border-radius: 0; }
.c22-lens-in .c22-stage::after { display: none; }
.c22-lens-ring { position: absolute; inset: -7px; border-radius: 50%; border: 8px solid transparent; background: linear-gradient(135deg, #f0d28a, #b8893b 45%, #6d4e16) border-box; -webkit-mask: linear-gradient(#000 0 0) padding-box exclude, linear-gradient(#000 0 0) border-box; mask: linear-gradient(#000 0 0) padding-box exclude, linear-gradient(#000 0 0) border-box; box-shadow: 0 6px 16px rgba(10, 30, 50, .4); }
.c22-lens::before { content: ""; position: absolute; left: 50%; top: 50%; width: 15px; height: 15px; margin: -7px; z-index: 2; background: linear-gradient(#e0453a, #e0453a) center / 1.5px 100% no-repeat, linear-gradient(#e0453a, #e0453a) center / 100% 1.5px no-repeat; opacity: .6; }
.c22-lens::after { content: ""; position: absolute; left: 132px; top: 138px; width: 14px; height: 74px; border-radius: 7px; transform: rotate(-42deg); transform-origin: 50% 0; background: linear-gradient(90deg, #6d4e16, #d3a54f 45%, #6d4e16); box-shadow: 0 5px 10px rgba(10, 30, 50, .35); z-index: -1; }

/* tracing-paper chat note */
.c22-curl { position: absolute; z-index: 97; right: 0; bottom: 0; width: 52px; height: 52px; border-radius: 0 0 3px 0; overflow: hidden; background: transparent; }
.c22-curl::before { content: ""; position: absolute; inset: 0; background: linear-gradient(315deg, #f7fcff 0 42%, #c4d6e1 44%, #eef6fa 50%, rgba(255, 255, 255, 0) 51%); filter: drop-shadow(-3px -3px 4px rgba(20, 60, 90, .25)); transition: transform .2s; transform-origin: 100% 100%; }
.c22-curl:hover::before { transform: scale(1.12); } .c22-curl span { position: absolute; right: 5px; bottom: 4px; display: inline-flex; align-items: center; gap: 3px; color: #26465e; font-size: 12px; font-weight: 700; }
.c22-note { position: absolute; z-index: 98; right: 10px; bottom: 10px; width: 360px; height: 330px; max-height: calc(100% - 20px); display: flex; flex-direction: column; border-radius: 6px 6px 3px 6px; background: rgba(250, 253, 255, .9); backdrop-filter: blur(4px); border: 1px solid rgba(40, 90, 130, .35); box-shadow: 0 14px 34px rgba(10, 40, 70, .35); color: #1c2126;
  transform-origin: 100% 100%; transform: scale(.08) rotate(6deg); opacity: 0; pointer-events: none; visibility: hidden; transition: transform .28s cubic-bezier(.3, 1.2, .5, 1), opacity .18s, visibility 0s linear .3s; }
.c22-note[data-open="1"] { transform: none; opacity: 1; pointer-events: auto; visibility: visible; transition: transform .28s cubic-bezier(.3, 1.2, .5, 1), opacity .18s, visibility 0s; } .c22-glass[data-note="1"] .c22-curl { visibility: hidden; }
.c22-note-h { flex: none; display: flex; align-items: center; gap: 8px; padding: 8px 10px 6px 14px; border-bottom: 1px dashed rgba(40, 90, 130, .4); } .c22-note-h b { font-size: 14.5px; } .c22-note-h span { flex: 1; font-size: 12px; color: #4d5d68; line-height: 1.25; }
.c22-note-h button { width: 26px; height: 26px; display: grid; place-items: center; border-radius: 4px; } .c22-note-h button:hover { background: rgba(40, 90, 130, .14); }
.c22-note-t { flex: 1; min-height: 0; overflow: auto; padding: 10px 12px; } .c22-note .rf-chatform { padding: 8px 10px 10px; } .c22-note .rf-msg p { font-size: 13px; background: rgba(214, 229, 238, .9); } .c22-note .rf-msg.from-you p { background: #2b6fd6; }
.c22-note .rf-msg-w, .c22-note .rf-msg-w time { color: #4d5d68; font-size: 12px; }

/* tray: gels on the left, stamp pad on the right */
.c22-tray { position: relative; z-index: 3; flex: none; height: 150px; display: grid; grid-template-columns: minmax(0, 1fr) minmax(392px, 44%); gap: 12px; align-items: stretch; }
.c22-gels { min-width: 0; padding: 7px 12px 8px; border-radius: 6px; background: #161b1f; box-shadow: inset 0 2px 8px rgba(0, 0, 0, .5), 0 0 0 1px #2b343b; display: flex; flex-direction: column; gap: 5px; overflow: hidden; }
.c22-gels-h { font-size: 13px; color: #c5d6e0; line-height: 1.3; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; } .c22-gels-h b { color: #f1f6f9; font-size: 14.5px; margin-right: 8px; } .c22-gels-h.is-lit { color: #f3e7c6; }
.c22-gelgrid { display: grid; grid-auto-flow: column; grid-template-rows: repeat(4, 26px); grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 3px 14px; align-content: start; }
.c22-gel { display: flex; align-items: center; gap: 7px; min-width: 0; } .c22-gel-n { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; min-width: 0; }
.c22-gel-sw { flex: none; width: 26px; height: 24px; display: grid; place-items: center; border-radius: 3px; background: color-mix(in srgb, var(--g) 84%, #fff 0%); box-shadow: inset 0 0 0 1.5px color-mix(in srgb, var(--g) 60%, #000), 0 2px 0 rgba(0, 0, 0, .5); font: 700 12px var(--rf-font); color: #1c2126; transition: transform .12s; }
.c22-gel-sw:hover { transform: translateY(-2px); }
.c22-gel.is-laid .c22-gel-sw { background: transparent; box-shadow: inset 0 0 0 1.5px var(--g); color: var(--g); border-style: dashed; }
.c22-gel.is-avail .c22-gel-sw { background: rgba(190, 215, 230, .1); box-shadow: inset 0 0 0 1.5px #5b6c78; color: #9fb3c0; border-radius: 3px; }
.c22-gel-n { font-size: 13px; color: #e1ecf2; padding: 2px 3px; border-radius: 3px; text-decoration: underline; text-decoration-color: rgba(225, 236, 242, .35); text-underline-offset: 3px; } .c22-gel-n:hover { background: #2d373e; }
.c22-gel.is-avail .c22-gel-n { color: #9fb3c0; } .c22-gel.is-avail.is-q .c22-gel-n { color: #f3e7c6; }

.c22-pad { position: relative; min-width: 0; padding: 7px 12px 9px; border-radius: 6px; background: #232b31; box-shadow: inset 0 2px 8px rgba(0, 0, 0, .45), 0 0 0 1px #44525c; display: flex; flex-direction: column; gap: 6px; }
.c22-pad.is-flash { animation: c22-padflash .9s ease-out; } @keyframes c22-padflash { 20% { box-shadow: inset 0 2px 8px rgba(0, 0, 0, .45), 0 0 0 3px #f3e7c6, 0 0 24px rgba(243, 231, 198, .5); } }
.c22-pad-h { display: flex; flex-wrap: wrap; align-items: center; gap: 1px 8px; font-size: 12.5px; color: #b7cad6; min-height: 20px; } .c22-pad-h .grow { flex: 1 1 auto; min-width: 0; line-height: 1.3; }
.c22-pad-h .c22-more { margin-left: auto; }
.c22-prio { font-weight: 700; font-size: 12.5px; padding: 1px 8px; border-radius: 3px; background: #b0352b; color: #fff; white-space: nowrap; } .c22-prio.soon { background: #8a5a12; } .c22-prio.ok { background: #2d7a4d; } .c22-prio.warn { background: #f3e7c6; color: #5c1a12; }
.c22-pad-h button { color: #f3e7c6; text-decoration: underline; text-underline-offset: 3px; white-space: nowrap; font-size: 12.5px; }
.c22-q { margin: 0; font: 700 14.5px/1.28 var(--c22-serif); color: #f6efe0; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.c22-stamps { display: flex; gap: 8px; align-items: stretch; margin-top: auto; padding: 0 2px; }
.c22-stamp { position: relative; flex: 1 1 0; min-width: 0; height: 44px; padding: 3px 6px; margin-top: 8px; display: grid; place-items: center; text-align: center; font: 800 13px/1.15 var(--rf-font); color: var(--sk); background: #f4efe3; border-radius: 3px; border: 3px double var(--sk); transform: rotate(-1.2deg); box-shadow: 0 3px 0 #0a0d10, 0 6px 8px rgba(0, 0, 0, .4); transition: transform .12s, box-shadow .12s; touch-action: none; cursor: grab; }
.c22-stamp::before { content: ""; position: absolute; left: 50%; top: -10px; width: 26px; height: 10px; margin-left: -13px; border-radius: 5px 5px 0 0; background: linear-gradient(90deg, #6a4a22, #a67b3f 50%, #6a4a22); }
.c22-stamp:nth-child(2) { transform: rotate(.8deg); } .c22-stamp:nth-child(3) { transform: rotate(-.5deg); }
.c22-stamp:hover { transform: translateY(-3px) rotate(0deg); box-shadow: 0 6px 0 #0a0d10, 0 10px 12px rgba(0, 0, 0, .45); }
.c22-stamp.is-press { transform: translateY(5px) scale(.97); box-shadow: 0 0 0 #0a0d10; transition-duration: .08s; }
.c22-stamp.is-lift { z-index: 120; cursor: grabbing; transition: none; box-shadow: 0 14px 18px rgba(0, 0, 0, .5); }
.c22-stamp.is-bounce { animation: c22-bounce .6s ease-out; } @keyframes c22-bounce { 0%, 100% { translate: 0 0; } 20% { translate: 0 -12px; } 40% { translate: 0 0; } 60% { translate: 0 -6px; } 80% { translate: 0 0; } }
.c22-stamp.is-used { background: var(--sk); color: #fff; } .c22-stamp.is-dimmed { opacity: .45; filter: grayscale(.6); }
.c22-stamp.go { --sk: #1f7a4f; } .c22-stamp.hold { --sk: #946109; } .c22-stamp.stop { --sk: #b9301f; }
.c22-stamp.is-gate { flex: 0 0 100px; display: block; padding: 4px 6px; font-size: 12.5px; line-height: 1.2; border-style: dashed; --sk: #5d6e7a; background: #d9e3e9; font-weight: 700; } .c22-stamp.is-gate .rf-ic { vertical-align: -2px; }
.c22-sk-go { --sk: #1f7a4f; } .c22-sk-hold { --sk: #946109; } .c22-sk-stop { --sk: #b9301f; }
.c22-glass.is-target .c22-stage { box-shadow: inset 0 0 0 4px #f3e7c6; }
/* the kernel toast sits above the tray so it never hides the stamps or the gels */
.rf-root .rf-toast { bottom: 172px; }

@container rf (max-width: 1250px) {
  .c22-kgrid { display: none; } .c22-keys { display: block; } .c22-slot-b { padding-top: 5px; padding-bottom: 5px; margin-bottom: 4px; } .c22-legend { padding-top: 4px; }
  .c22-dr-g span, .c22-dr-h span { display: none; } .c22-drawer { gap: 5px; } .c22-file { padding: 5px 9px; } .c22-files { gap: 3px; }
  .c22-top { gap: 14px; } .c22-exp { gap: 12px; } .c22-drawer { width: 196px; } .c22-slot-b { padding-left: 13px; } .c22-slot-s { font-size: 12px; }
  .c22-tray { grid-template-columns: minmax(0, 1fr) minmax(384px, 46%); } .c22-tool { padding: 5px 9px; } .c22-dim { width: 54px; }
  .c22-stamp { font-size: 12.5px; padding-left: 4px; padding-right: 4px; } .c22-stamp.is-gate { flex-basis: 94px; }
}
@media (prefers-reduced-motion: reduce) { .c22-sheet, .c22-sheet * , .c22-note, .c22-stamp { animation: none !important; transition: none !important; } }
`,
  mount: function (root, ctx) {
    var esc = ctx.esc, ui = ctx.ui, icon = ctx.icon, store = ctx.store, doc = ctx.doc;
    var ORDER = ['base', 'cand', 'checks', 'run', 'older', 'notes', 'slip'];
    var SH = {
      base: { kind: 'trans', name: 'Base', ink: '#e0453a', paper: 'rgba(255, 238, 234, .78)', op: 0.92 },
      cand: { kind: 'trans', name: 'Candidate', ink: '#2b6fd6', paper: 'rgba(232, 242, 255, .78)', op: 0.9 },
      checks: { kind: 'paper', name: 'Checks', ink: '#1f8a70', pw: 430, op: 1 },
      run: { kind: 'paper', name: 'Run sheet', ink: '#c98a1a', pw: 390, op: 1 },
      older: { kind: 'paper', name: 'Older run #41', ink: '#9a7a3a', pw: 420, op: 1 },
      notes: { kind: 'paper', name: 'Project notes', ink: '#6f5f96', pw: 430, op: 1 },
      slip: { kind: 'paper', name: 'Approval slip', ink: '#1c2126', pw: 410, op: 1 }
    };
    var GEL = { 'minimal-diff': '#f0b020', 'test-first': '#27b07c', 'minor-units': '#8f62ea', 'no-side-effects': '#ee7a2e', 'docs-sync': '#27a9d0' };
    var STAMP = { accept: ['Accept into main', 'go'], changes: ['Ask for changes', 'hold'], reject: ['Reject', 'stop'], resume: ['Resume from step 5', 'go'], restart: ['Start again', 'hold'], discard: ['Discard', 'stop'], waitlist: ['Waitlist', 'go'], refund: ['Offer a refund', 'hold'], ask: ['Ask me at review', 'hold'] };
    var SKC = { go: '#1f7a4f', hold: '#946109', stop: '#b9301f' };
    var LENS_R = 86;

    var laid = ['base', 'cand'], pos = {}, op = {}, flip = {}, zi = {}, els = {}, tabs = {};
    var zc = { trans: 10, paper: 40 }, active = 'cand', solo = '', file = '', gels = [], loupe = false, chatOpen = false;
    var printY = 0, fresh = '', padMsg = '', padLabel = '', needReveal = false, lensPt = null, lensDirty = true, flashSlip = false;
    ORDER.forEach(function (id) { pos[id] = { dx: 0, dy: 0 }; op[id] = SH[id].op; flip[id] = 0; zi[id] = 0; });

    root.innerHTML =
      '<div class="c22-top"></div>' +
      '<div class="c22-main">' +
        '<aside class="c22-drawer" aria-label="Sheet drawer"></aside>' +
        '<section class="c22-table">' +
          '<div class="c22-bar"><div class="c22-files" role="group" aria-label="File printed on the Base and Candidate sheets"></div>' +
            '<div class="c22-tools"><button type="button" class="c22-tool" data-c22-loupe aria-pressed="false" title="Loupe (L)">' + icon('search', 15) + 'Loupe</button>' +
            '<button type="button" class="c22-tool" data-c22-register title="Snap Base and Candidate back onto the pegs (R)">' + icon('grid', 15) + 'Register</button>' +
            '<button type="button" class="c22-tool" data-c22-reset title="Clear the table and start again">' + icon('history', 15) + 'Reset table</button></div></div>' +
          '<div class="c22-tabs" role="group" aria-label="Sheets on the table"></div>' +
          '<div class="c22-glass" data-empty="0" data-note="0">' +
            '<div class="c22-stage"><div class="c22-pegbar"></div><div class="c22-sheets"></div><div class="c22-papers"></div><i class="c22-peg" style="--px:-150px"></i><i class="c22-peg" style="--px:0px"></i><i class="c22-peg" style="--px:150px"></i><div class="c22-gelcol"></div></div>' +
            '<p class="c22-regnote" aria-live="polite"></p>' +
            '<div class="c22-empty"><b>The table is bare.</b>Lay a sheet from the drawer, or press Reset table.</div>' +
            '<div class="c22-lens" aria-hidden="true"><div class="c22-lens-in"></div><i class="c22-lens-ring"></i></div>' +
            '<div class="c22-note" data-open="0" inert><div class="c22-note-h"><b>Note to RockFlow</b><span>Tracing paper. Replies are simulated; no model is called.</span><button type="button" data-c22-note aria-label="Roll the note up">' + icon('chevron-down', 16) + '</button></div><div class="c22-note-t"></div>' + ui.chatForm('Write on the tracing paper') + '</div>' +
            '<button type="button" class="c22-curl" data-c22-note aria-label="Unroll the chat note" aria-expanded="false"><span>' + icon('chat', 14) + '<i class="c22-cnt"></i></span></button>' +
          '</div>' +
          '<div class="c22-tray"><div class="c22-gels"></div><div class="c22-pad" data-rf="decision"></div></div>' +
        '</section>' +
      '</div>';
    var $ = function (s) { return root.querySelector(s); };
    var topEl = $('.c22-top'), drawer = $('.c22-drawer'), filesEl = $('.c22-files'), tabsEl = $('.c22-tabs'), glass = $('.c22-glass'), stage = $('.c22-stage'), sheetsEl = $('.c22-sheets'), papersEl = $('.c22-papers'),
      gelcol = $('.c22-gelcol'), regnote = $('.c22-regnote'), lens = $('.c22-lens'), lensIn = $('.c22-lens-in'), noteEl = $('.c22-note'), noteT = $('.c22-note-t'), cnt = $('.c22-cnt'),
      gelsEl = $('.c22-gels'), padEl = $('.c22-pad'), loupeBtn = $('[data-c22-loupe]');

    /* ---------- helpers ---------- */
    /* innerHTML swap that keeps keyboard focus on the equivalent control (render() rebuilds a lot) */
    function swap(node, html) {
      var sr = root.getRootNode(), ae = sr.activeElement, key = '';
      if (ae && ae !== node && node.contains(ae) && ae.attributes) {
        key = ae.tagName.toLowerCase() + (ae.className && typeof ae.className === 'string' ? '.' + ae.className.split(' ')[0] : '');
        Array.prototype.forEach.call(ae.attributes, function (a) { if (/^data-/.test(a.name)) key += '[' + a.name + '="' + a.value.replace(/"/g, '') + '"]'; });
      }
      node.innerHTML = html;
      if (key && !ctx.static) { var n = null; try { n = node.querySelector(key); } catch (er) { n = null; } if (n) n.focus({ preventScroll: true }); }
    }
    function el(tag, cls, html) { var e = doc.createElement(tag); if (cls) e.className = cls; if (html !== undefined) e.innerHTML = html; return e; }
    function base(p) { return p.split('/').pop(); }
    function curFile(v) { var f = v.diff.files.filter(function (x) { return x.path === file; })[0] || v.diff.files[0]; file = f ? f.path : ''; return f; }
    function litGels(h) { return gels.filter(function (g) { return h.skills.indexOf(g) >= 0; }); }
    function kindOf(id) { return SH[id].kind; }
    function lensDirt() { lensDirty = true; syncLens(); }
    function rowsFor(lines) {
      var out = [], i = 0;
      while (i < lines.length) {
        if (lines[i][0] === ' ') { out.push({ a: lines[i], b: lines[i] }); i++; continue; }
        var d = [], a = [];
        while (i < lines.length && lines[i][0] === '-') d.push(lines[i++]);
        while (i < lines.length && lines[i][0] === '+') a.push(lines[i++]);
        d.forEach(function (l) { out.push({ a: l, b: null }); }); a.forEach(function (l) { out.push({ a: null, b: l }); });
      }
      return out;
    }
    /* How far the candidate can be trusted, straight from the view: partial while it is being written, unverified when checks did not pass */
    function candState(v) {
      var c = v.evidence.checks.candidate.status;
      if (v.diff.partial) return { tag: 'Partial', full: 'Partial: still writing. ' + v.diff.totals.files + ' of 6 files are on the sheet so far.', cls: ' is-partial' };
      if (c === 'not_run') return { tag: 'Unverified', full: 'Unverified: checks never finished.', cls: '' };
      if (c !== 'pass') return { tag: 'Unverified', full: 'Unverified: checks have not run yet.', cls: '' };
      return null;
    }
    function missingItems(v) { return slipItems(v).filter(function (x) { return !x.ok; }); }
    function slipItems(v) {
      var d = v.decision;
      if (d.checklist) return d.checklist.map(function (c) { return { label: c.label, ok: c.ok, detail: c.detail, why: c.label + ': ' + c.detail }; });
      var e = v.evidence, c = e.checks.candidate;
      var chk = c.status === 'pass' ? '' : (c.status === 'not_run' ? 'Checks never finished' : 'Checks have not run yet');
      return [
        { label: 'Checks', ok: c.status === 'pass', detail: c.status === 'not_run' ? 'Never finished. The run stopped as they started.' : (c.status === 'pending' ? 'Not run yet. They start at step 5.' : c.label), why: chk },
        { label: 'Proof of fix', ok: e.proof.status === 'demonstrated', detail: e.proof.statusLabel + '. ' + e.proof.after.detail, why: 'Proof of fix is only half recorded' },
        { label: 'Independent review', ok: e.review.status.indexOf('pass') === 0, detail: e.review.statusLabel, why: 'Review has not started' },
        { label: 'Scope', ok: e.scope.ok, detail: e.scope.label, why: 'Scope check failed' },
        { label: 'Main unchanged', ok: true, detail: 'Still at ' + v.project.baseCommit, why: '' }
      ];
    }

    /* ---------- top strip ---------- */
    function renderTop(v) {
      var r = v.run;
      var verb = v.scenario === 'running' ? 'elapsed' : (v.scenario === 'interrupted' ? 'stopped at' : 'total');
      var frames = v.steps.map(function (s) { return '<i class="s-' + s.state + '" title="Step ' + s.n + ': ' + esc(s.label) + (s.state === 'stopped' ? ' (stopped)' : '') + '">' + s.n + '</i>'; }).join('');
      swap(topEl, '<div class="c22-brand"><b>' + esc(v.project.name) + '</b><span>Run ' + esc(r.num) + ': ' + esc(r.title) + '</span></div>' +
        '<div class="c22-exp">' + ui.statusChip(v) + '<div class="c22-film"><div class="c22-frames" role="img" aria-label="Seven steps">' + frames + '</div><span data-rf="step">Step ' + r.stepNo + ' of 7: ' + esc(r.step.short) + (v.scenario === 'interrupted' ? ', stopped' : '') + '</span></div>' +
        '<div class="c22-clock"><small>' + verb + '</small><b data-rf="elapsed">' + esc(r.elapsedText) + '</b></div></div>' +
        ui.modelChip(v) + '<button type="button" class="c22-slips" data-c22-pad><b>' + v.pendingCount + '</b>' + (v.pendingCount === 1 ? 'decision waiting' : 'decisions waiting') + '</button>');
    }

    /* ---------- drawer ---------- */
    function subOf(id, v) {
      var e = v.evidence;
      if (id === 'base') return 'main ' + v.project.baseCommit + ', ' + v.project.baseChecks + ' of ' + v.project.baseChecks + ' checks pass';
      if (id === 'cand') return v.diff.totals.files + ' of 6 files, ' + ctx.fmt.signed(v.diff.totals.add, v.diff.totals.del);
      if (id === 'checks') return e.checks.candidate.status === 'pass' ? '52 of 52 pass' : (e.checks.candidate.status === 'not_run' ? 'Never finished' : 'Not run yet');
      if (id === 'run') return 'Step ' + v.run.stepNo + ' of 7: ' + v.run.step.short;
      if (id === 'older') return 'Stopped ' + v.older.stoppedAgo + ' at step ' + v.older.stepNo;
      if (id === 'notes') return v.notes.length + ' notes, ' + v.notes.filter(function (n) { return n.kind === 'hypothesis'; }).length + ' unverified';
      return v.pendingCount + ' waiting for you';
    }
    function slot(id, i, v) {
      var on = laid.indexOf(id) >= 0, s = SH[id];
      return '<div class="c22-slot' + (on ? ' is-on' : '') + '" style="--ink:' + s.ink + '"><button type="button" class="c22-slot-b" data-c22-lay="' + id + '"' + (id === 'checks' ? ' data-rf-open="evidence"' : '') +
        ' aria-label="' + (id === 'checks' ? (on ? 'Bring the checks to the top' : 'Lay checks on the table') : (on ? 'Bring ' + s.name + ' to the top' : 'Lay ' + s.name + ' on the table')) + '"><i class="c22-edge"></i><span class="c22-slot-t">' + esc(s.name) + '</span><span class="c22-slot-s">' + esc(subOf(id, v)) + '</span>' + (id === 'cand' && candState(v) ? '<span class="c22-slot-s c22-slot-st" title="' + esc(candState(v).full) + '">' + esc(candState(v).tag) + '</span>' : '') + '</button>' +
        (on ? '<button type="button" class="c22-slot-x" data-c22-off="' + id + '" aria-label="Put ' + esc(s.name) + ' back in the drawer" title="Back in the drawer">' + icon('x', 13) + '</button>' : '<kbd>' + (i + 1) + '</kbd>') + '</div>';
    }
    function renderDrawer(v) {
      swap(drawer, '<div class="c22-dr-h"><b>Sheet drawer</b><span>Click a sheet to lay it on the table</span></div>' +
        '<div class="c22-dr-g">Transparencies<span>Blend when stacked. Drag to offset.</span></div>' + slot('base', 0, v) + slot('cand', 1, v) +
        '<div class="c22-dr-g">Papers<span>Read one at a time.</span></div>' + ['checks', 'run', 'older', 'notes', 'slip'].map(function (id, i) { return slot(id, i + 2, v); }).join('') +
        '<div class="c22-legend"><p><i class="r"></i>Removed</p><p><i class="b"></i>Added</p><p><i class="k"></i>Unchanged</p></div><p class="c22-keys">1 to 7 lay. L loupe, F flip, S solo, R register, [ ] dimmer, arrows nudge 1 px (Shift 10), Esc back.</p>' +
        '<div class="c22-kgrid" aria-label="Keys"><span title="Lay a sheet, or bring it to the top"><kbd>1-7</kbd>Lay</span><span title="Loupe"><kbd>L</kbd>Loupe</span><span title="Flip the active sheet"><kbd>F</kbd>Flip</span><span title="Solo the active sheet"><kbd>S</kbd>Solo</span><span title="Register Base and Candidate on the pegs"><kbd>R</kbd>Register</span><span title="Dimmer of the active sheet, down and up"><kbd>[ ]</kbd>Dimmer</span><span title="Nudge the active sheet"><kbd>Arrows</kbd>Nudge</span><span title="Lift the active sheet back into the drawer"><kbd>Del</kbd>Lift off</span><span title="Close the note, the loupe or solo"><kbd>Esc</kbd>Back</span><p>Arrows nudge 1 px, Shift 10 px.</p></div>');
    }

    /* ---------- file tabs ---------- */
    function renderFiles(v) {
      swap(filesEl, v.diff.files.map(function (f) {
        var lit = gels.filter(function (g) { return f.hunks.some(function (h) { return h.skills.indexOf(g) >= 0; }); });
        return '<button type="button" class="c22-file' + (f.path === file ? ' is-sel' : '') + '" data-c22-file="' + esc(f.path) + '" aria-pressed="' + (f.path === file) + '" title="' + esc(f.path) + '">' + esc(base(f.path)) + (f.status === 'A' ? '<em>new</em>' : '') + (f.complete === false ? '<em>unfinished</em>' : '') +
          lit.map(function (g) { return '<i style="--g:' + GEL[g] + '"></i>'; }).join('') + '</button>';
      }).join('') + v.diff.planned.map(function (p) { return '<span class="c22-file is-planned" title="Not written yet: ' + esc(p.path) + '">' + esc(base(p.path)) + '<em>not written</em></span>'; }).join(''));
      if (needReveal) { needReveal = false; var sel = filesEl.querySelector('.is-sel'); if (sel) { var fr = ctx.rectOf(filesEl), sr = ctx.rectOf(sel), l = sr.x - fr.x + filesEl.scrollLeft; if (l < filesEl.scrollLeft + 44) filesEl.scrollLeft = Math.max(0, l - 44); else if (l + sr.w > filesEl.scrollLeft + fr.w - 44) filesEl.scrollLeft = l + sr.w - fr.w + 44; } }
      filesMore();
    }
    function filesMore() { var e = filesEl; e.classList.toggle('is-more-l', e.scrollLeft > 2); e.classList.toggle('is-more-r', e.scrollLeft + e.clientWidth < e.scrollWidth - 2); }

    /* ---------- sheets: content ---------- */
    function codeHtml(side, df) {
      if (!df) return '<p class="c22-none">Nothing is printed yet.</p>';
      var out = '';
      df.hunks.forEach(function (h) {
        var lit = litGels(h), st = '';
        if (lit.length) st = ' style="box-shadow:' + lit.map(function (g, i) { return 'inset ' + (5 * (i + 1)) + 'px 0 0 ' + GEL[g]; }).join(',') + ';background:color-mix(in srgb,' + GEL[lit[0]] + ' 14%,transparent)"';
        out += '<div class="c22-h' + (gels.length ? (lit.length ? ' is-lit' : ' is-dim') : '') + '" data-hunk="' + esc(h.id) + '"' + st + '><div class="c22-hh">@@ line ' + h.start + ': ' + esc(h.header) + '</div>';
        rowsFor(h.lines).forEach(function (r) {
          var l = side === 'base' ? r.a : r.b;
          if (!l) { out += '<div class="c22-r blank"><b></b><code> </code></div>'; return; }
          out += '<div class="c22-r ' + (l[0] === '-' ? 'del' : (l[0] === '+' ? 'add' : 'ctx')) + '"><b>' + (l[0] === '-' ? '−' : (l[0] === '+' ? '+' : '')) + '</b><code>' + esc(l[1] || ' ') + '</code></div>';
        });
        out += '</div>';
      });
      if (df.complete === false) out += '<div class="c22-unfin' + (side === 'base' ? ' is-ghost' : '') + '">Still writing. The rest of this file is not on the sheet yet.</div>';
      return out;
    }
    function lines(arr) { return arr.map(function (x) { return '<li>' + x + '</li>'; }).join(''); }
    function frontOf(id, v) {
      var r = v.run, e = v.evidence, df = curFile(v), cst = candState(v);
      if (id === 'base' || id === 'cand') {
        var isNew = df && df.status === 'A';
        var head = id === 'base' ? '<b>Base</b><span>main ' + esc(v.project.baseCommit) + (df ? ', ' + esc(base(df.path)) + (isNew ? ': new file, nothing on main' : '') : '') + '</span>'
          : '<b>Candidate</b>' + (cst ? '<i class="c22-tag' + cst.cls + '" title="' + esc(cst.full) + '">' + cst.tag + '</i>' : '') + '<span' + (cst ? ' title="' + esc(cst.full) + '"' : '') + '>' + esc(r.num) + (df ? ', ' + esc(base(df.path)) + ' ' + ctx.fmt.signed(df.add, df.del) : '') + '</span>';
        return { head: head, cls: 'is-print', body: '<div class="c22-win"><div class="c22-code" data-side="' + id + '">' + codeHtml(id, df) + '</div></div><i class="c22-thumb"></i>' };
      }
      if (id === 'checks') {
        var c = e.checks;
        var rows = e.tests.map(function (t) {
          var cand = { pass: 'passes', not_run: 'not run', pending: 'not run yet', fail: 'fails' }[t.candidate];
          return '<li class="c22-t' + (t.proof ? ' is-proof' : '') + '"><code>' + esc(t.name) + '</code>' + (t.isNew ? '<em>new</em>' : '') + (t.proof ? '<em>proof of fix</em>' : '') + '<span class="b-' + t.base + '" title="' + esc(t.baseMessage) + '">main ' + (t.base === 'na' ? 'did not exist' : (t.base === 'fail' ? 'fails' : 'passes')) + '</span><span class="c-' + t.candidate + '">candidate ' + cand + '</span></li>';
        }).join('');
        var ba = e.behavior;
        return { head: '<b>Checks</b><span>' + esc(v.project.checkCommand) + '</span>', body: '<div data-rf="evidence-view"><p class="c22-verdict t-' + e.verdict.tone + '">' + esc(e.verdict.text) + '</p>' +
          '<div class="c22-cmp"><div><small>Checks on main</small>' + esc(c.base.label) + '</div><div><small>Checks on the candidate</small>' + esc(c.candidate.label) + '</div></div>' +
          '<div class="c22-cmp"><div><small>Proof of fix</small>' + esc(e.proof.statusLabel) + '</div><div><small>Independent review</small>' + esc(e.review.statusLabel) + '</div></div></div>' +
          '<h3>The 8 checks that matter here (of ' + c.candidate.total + ')</h3><ul class="c22-tl">' + rows + '</ul>' +
          '<h3>Proof of fix: ' + esc(e.proof.statusLabel) + '</h3><p class="m"><code>' + esc(e.proof.test) + '</code></p><p>On main: ' + esc(e.proof.before.detail) + '</p><p>On the candidate: ' + esc(e.proof.after.detail) + '</p>' +
          '<h3>Independent review: ' + esc(e.review.statusLabel) + '</h3><p>' + (e.review.caveat ? esc(e.review.caveat) : 'Quill-M has not started. Nothing was reviewed.') + '</p>' +
          '<h3>What a traveler sees</h3><p class="m">' + esc(ba.request) + '</p><div class="c22-ba"><div class="bad"><b>' + esc(ba.before.label) + ': ' + esc(ba.before.headline) + '</b>' + ba.before.lines.map(esc).join('<br>') + '</div>' +
          (ba.after ? '<div class="good"><b>' + esc(ba.after.label) + ': ' + esc(ba.after.headline) + '</b>' + ba.after.lines.map(esc).join('<br>') + '</div>' : '<div><b>On the candidate</b>' + ui.unavailable('Not recorded') + ' ' + esc(ba.afterNote) + '</div>') + '</div>' +
          '<p class="c22-flipnote">Flip this sheet for the numbers. Tokens, cost and coverage are not reported.</p>' };
      }
      if (id === 'run') {
        return { head: '<b>Run ' + esc(r.num) + '</b><span>' + esc(r.title) + '</span>', body: '<p>' + ui.statusChip(v).replace('rf-status', 'rf-status') + ' <span class="m">' + esc(r.sentence) + '</span></p>' + (r.cause ? '<p class="m">' + esc(r.cause) + '</p>' : '') +
          '<h3>Steps</h3>' + ui.stepsList(v) + '<h3>Last recorded</h3><p>' + esc(r.lastRecorded.at) + ': ' + esc(r.lastRecorded.text) + '</p>' +
          '<h3>Models</h3><p>' + esc(r.model.name) + ' writes. ' + esc(r.reviewer.name) + ' reviews. The reviewer is always a different model.</p><p class="m">Changing the model or skills applies from the next run.</p>' };
      }
      if (id === 'older') {
        var o = v.older;
        return { head: '<b>Run ' + esc(o.num) + '</b><span>' + esc(o.title) + '</span>', body: '<p><b>' + esc(o.statusLabel) + ' ' + esc(o.stoppedAgo) + '</b> at step ' + o.stepNo + ' of 7, after ' + esc(o.elapsedText) + '. ' + esc(o.model.name) + ' wrote it.</p>' +
          '<div class="c22-pips" role="img" aria-label="Steps of run 41">' + o.steps.map(function (s) { return '<i class="s-' + s.state + '" title="' + esc(s.label) + '">' + s.n + '</i>'; }).join('') + '</div>' +
          '<p>' + esc(o.cause) + '</p><p class="m">Last recorded: ' + esc(o.lastRecorded) + '</p><h3>Half a change to ' + esc(o.diff.path) + ' ' + ctx.fmt.signed(o.diff.add, o.diff.del) + '</h3>' +
          '<div class="c22-mini">' + rowsFor(o.diff.lines).map(function (rw) { var l = rw.a || rw.b; return '<div class="c22-r ' + (l[0] === '-' ? 'del' : (l[0] === '+' ? 'add' : 'ctx')) + '"><b>' + (l[0] === '-' ? '−' : (l[0] === '+' ? '+' : '')) + '</b><code>' + esc(l[1]) + '</code></div>'; }).join('') + '</div>' +
          '<p class="m">' + esc(o.evidence) + '</p>' };
      }
      if (id === 'notes') {
        var b = v.brief;
        function grp(title, kind) { var l = v.notes.filter(function (n) { return n.kind === kind; }); return l.length ? '<h3>' + title + '</h3><ul class="c22-nl">' + l.map(function (n) { return '<li><span class="c22-note-k ' + n.kind + '">' + n.kind + '</span>' + esc(n.text) + '<small>' + esc(n.source) + '</small></li>'; }).join('') + '</ul>' : ''; }
        return { head: '<b>Project notes</b><span>' + esc(v.project.tagline) + '</span>', body: '<h3>Asked for</h3><p>' + esc(b.request) + '</p><h3>Goal</h3><p>' + esc(b.goal) + '</p><h3>Constraints</h3><ul class="dots">' + lines(b.constraints.map(esc)) + '</ul>' +
          '<h3>Done means</h3><ul class="dots">' + lines(b.done.map(esc)) + '</ul>' + grp('Facts', 'fact') + grp('Hypotheses, not verified', 'hypothesis') + grp('Rejected approaches', 'rejected') + grp('Preferences', 'preference') + grp('Known issues', 'issue') };
      }
      /* slip */
      var d = v.decision, items = slipItems(v), miss = items.filter(function (x) { return !x.ok; });
      var imp = '';
      if (d.answered) { var k = STAMP[d.answered] ? STAMP[d.answered][1] : 'go'; imp = '<div class="c22-imp' + (fresh === d.id ? ' is-fresh' : '') + '" style="--sk:' + SKC[k] + '">' + esc((STAMP[d.answered] || [d.answeredOption.label])[0]).toUpperCase() + '<small>Simulated. Nothing was changed.</small></div><p class="c22-impnote">' + esc(d.answeredOption.consequence) + ' <button type="button" data-act="unanswer" data-decision="' + esc(d.id) + '">Undo</button></p>'; }
      var more = v.decisions.slice(1).map(function (q) {
        return '<div><b>' + esc(q.question) + '</b>' + (q.answered ? '<br><span class="m">' + esc(q.answeredOption.consequence) + '</span> <button type="button" class="u" data-act="unanswer" data-decision="' + esc(q.id) + '">Undo</button>' :
          '<div class="c22-opts">' + q.options.map(function (o) { return '<button type="button" data-act="answer" data-decision="' + esc(q.id) + '" data-option="' + esc(o.id) + '" title="' + esc(o.hint) + '">' + esc(o.label) + '</button>'; }).join('') + '</div>') + '</div>';
      }).join('');
      return { head: '<b>Approval slip</b><span>Run ' + esc(r.num) + ', ' + esc(v.project.name) + '</span>', body: '<div class="c22-slip"><p class="c22-slip-q">' + esc(d.question) + '</p><p class="c22-slip-why">' + esc(d.why) + '</p>' + imp +
        '<h3>' + (d.checklist ? 'Checked before you stamp' : 'What the slip needs before anything reaches main') + '</h3><ul class="c22-sl">' + items.map(function (x) { return '<li class="' + (x.ok ? 'ok' : 'no') + (flashSlip && !x.ok ? ' is-flash' : '') + '">' + icon(x.ok ? 'check' : 'x', 14) + '<b>' + esc(x.label) + '</b><span>' + esc(x.detail) + '</span></li>'; }).join('') + '</ul>' +
        (miss.length ? '<p class="m">' + miss.length + ' of ' + items.length + ' items are open, so Accept into main stays locked.</p>' : '') +
        '<h3>Stamps on the pad</h3><ul class="c22-so">' + d.options.map(function (o) { return '<li><b>' + esc(o.label) + '</b> <span>' + esc(o.hint) + '</span></li>'; }).join('') + '</ul>' +
        '<div class="c22-more2"><h3>Also waiting</h3>' + more + '</div></div>' };
    }
    function backOf(id, v) {
      var r = v.run, e = v.evidence, df = curFile(v);
      if (id === 'base') {
        var f = v.files.filter(function (x) { return df && x.path === df.path; })[0];
        return { head: '<b>Base, reverse</b><span>where this print comes from</span>', body: '<dl class="c22-ev"><dt>Branch</dt><dd>' + esc(v.project.baseBranch) + '</dd><dt>Commit</dt><dd><code>' + esc(v.project.baseCommit) + '</code> ' + esc(v.project.baseSubject) + '</dd><dt>Checks</dt><dd>' + esc(e.checks.base.label) + '</dd><dt>This file</dt><dd>' +
          (df ? esc(df.path) + (df.status === 'A' ? ' does not exist on main.' : (f ? ', ' + f.loc + ' lines on main.' : '')) : 'none') + '</dd></dl><p class="m" style="margin-top:10px">Red marks what the candidate removes. Laid under Candidate on the same pegs, a red row and a blue row on the same line mean the candidate replaced it.</p><p class="c22-flipnote">Flip again for the front.</p>' };
      }
      if (id === 'cand') {
        var sk = {}; if (df) df.hunks.forEach(function (h) { h.skills.forEach(function (s) { sk[s] = 1; }); });
        return { head: '<b>Candidate, reverse</b><span>provenance and summary</span>', body: '<dl class="c22-ev"><dt>Branch</dt><dd><code>' + esc(r.branch) + '</code></dd><dt>Commit</dt><dd>' + (v.scenario === 'ready' ? '<code>' + esc(r.commit) + '</code>' : 'Not made yet. Step 7 prepares the candidate.') + '</dd><dt>Written</dt><dd>' + v.diff.totals.files + ' of 6 files, ' + ctx.fmt.signed(v.diff.totals.add, v.diff.totals.del) + '</dd><dt>Writer</dt><dd>' + esc(r.model.name) + '</dd><dt>State</dt><dd>' + (candState(v) ? esc(candState(v).full) : 'Checks pass on the candidate.') + '</dd></dl>' +
          '<p style="margin-top:10px">' + esc(v.diff.note) + '</p><h3>Files</h3><ul class="dots">' + lines(v.diff.files.map(function (x) { return '<code>' + esc(x.path) + '</code> ' + ctx.fmt.signed(x.add, x.del) + (x.complete === false ? ' (unfinished)' : ''); })) + '</ul>' +
          '<h3>Skills that shaped ' + esc(df ? base(df.path) : 'this file') + '</h3><p>' + (Object.keys(sk).length ? Object.keys(sk).map(function (s) { var o = v.skills.filter(function (x) { return x.id === s; })[0]; return esc(o ? o.name : s); }).join(', ') : 'None.') + '</p><p class="c22-flipnote">Flip again for the front.</p>' };
      }
      if (id === 'checks') return { head: '<b>Checks, reverse</b><span>numbers and provenance</span>', body: '<h3>Numbers</h3>' + ui.metrics(v) + '<h3>Scope and safety</h3><p>' + esc(e.scope.label) + '</p><p>' + esc(e.safety.label) + '</p><h3>Review</h3><p>' + esc(r.reviewer.name) + ': ' + esc(e.review.statusLabel) + '</p><p class="c22-flipnote">Flip again for the front.</p>' };
      if (id === 'run' || id === 'older') {
        var evs = id === 'run' ? r.events : v.older.events.map(function (x) { return { at: ctx.fmt.clock(x.t * 1000), text: x.text }; });
        return { head: '<b>' + (id === 'run' ? 'Run sheet' : 'Run #41') + ', reverse</b><span>everything recorded, in order</span>', body: '<ul class="c22-evl">' + evs.map(function (x) { return '<li><time>' + esc(x.at) + '</time><span>' + esc(x.text) + '</span></li>'; }).join('') + '</ul><p class="c22-flipnote">Flip again for the front.</p>' };
      }
      if (id === 'notes') return { head: '<b>Project notes, reverse</b><span>conventions and files</span>', body: '<h3>Conventions</h3><ul class="dots">' + lines(v.brief.conventions.map(esc)) + '</ul><h3>Files this run touches</h3><ul class="dots">' + lines(v.files.filter(function (f) { return f.status; }).map(function (f) { return '<code>' + esc(f.path) + '</code> ' + (f.status === 'planned' ? 'planned' : (f.status === 'older' ? 'run #41' : ctx.fmt.signed(f.add, f.del))); })) + '</ul><p class="c22-flipnote">Flip again for the front.</p>' };
      var d = v.decision;
      return { head: '<b>Approval slip, reverse</b><span>what each stamp does</span>', body: '<ul class="c22-evl" style="grid-template-columns:1fr">' + d.options.map(function (o) { return '<li style="grid-template-columns:1fr"><span><b>' + esc(o.label) + '</b>' + (o.recommended ? ' (recommended)' : '') + '<br>' + esc(o.consequence) + '</span></li>'; }).join('') + '</ul><p class="m">Every stamp here is a simulation. ' + esc(RF.copy.sim) + '</p><p class="c22-flipnote">Flip again for the front.</p>' };
    }

    function ensureSheet(id) {
      if (els[id]) return els[id];
      var s = SH[id], e = el('div', 'c22-sheet');
      e.setAttribute('data-sheet', id); e.setAttribute('data-kind', s.kind); e.tabIndex = 0; e.setAttribute('role', 'group');
      e.setAttribute('aria-label', s.name + ' on the light table. Arrow keys nudge it, [ and ] change the dimmer, F flips it.');
      e.style.setProperty('--ink', s.ink); if (s.paper) e.style.setProperty('--paper', s.paper); if (s.pw) e.style.setProperty('--pw', s.pw + 'px');
      els[id] = e; return e;
    }
    function faceHtml(cls, f, trans) {
      return '<div class="c22-face ' + cls + '">' + (f.head ? '<div class="c22-sh-head">' + (trans ? '<i class="c22-hole" style="--hx:-150px"></i><i class="c22-hole" style="--hx:0px"></i><i class="c22-hole" style="--hx:150px"></i>' : '') + f.head + '</div>' : '') +
        '<div class="c22-sh-body ' + (f.cls || '') + '">' + f.body + '</div></div>';
    }
    function fillSheet(id, v) {
      var e = ensureSheet(id), keep = Array.prototype.map.call(e.querySelectorAll('.c22-sh-body'), function (b) { return b.scrollTop; });
      var fr = frontOf(id, v), bk = backOf(id, v), trans = kindOf(id) === 'trans';
      swap(e, faceHtml('c22-front', fr, trans) + faceHtml('c22-back', bk, trans));
      Array.prototype.forEach.call(e.querySelectorAll('.c22-sh-body'), function (b, i) { if (keep[i]) b.scrollTop = keep[i]; });
    }

    /* ---------- layout state on the table ---------- */
    function applySheet(id) {
      var e = els[id]; if (!e) return;
      e.style.setProperty('--dx', pos[id].dx + 'px'); e.style.setProperty('--dy', pos[id].dy + 'px'); e.style.setProperty('--op', op[id]);
      e.style.zIndex = zi[id]; e.setAttribute('data-flip', flip[id] ? '1' : '0');
      if (SH[id].kind === 'paper') e.style.maxHeight = 'calc(100% - ' + (58 + Math.max(0, pos[id].dy)) + 'px)';
      e.classList.toggle('is-active', active === id); e.classList.toggle('is-faded', !!solo && solo !== id); e.classList.toggle('is-under', SH[id].kind === 'paper' && topPaper() !== id);
    }
    function ensureTab(id) {
      if (tabs[id]) return tabs[id];
      var s = SH[id], t = el('div', 'c22-tab', '<button type="button" class="c22-tab-n" data-c22-pick="' + id + '" title="Bring ' + esc(s.name) + ' to the top">' + esc(s.name) + '</button>' +
        '<span class="c22-dim-l" aria-hidden="true">Dim</span><input type="range" class="c22-dim" min="15" max="100" step="1" aria-label="Dimmer for ' + esc(s.name) + '" title="Dimmer for ' + esc(s.name) + '">' +
        '<button type="button" class="c22-ib" data-c22-solo="' + id + '" aria-pressed="false" aria-label="Solo ' + esc(s.name) + '" title="Solo (S): fade every other sheet">' + icon('eye', 15) + '</button>' +
        '<button type="button" class="c22-ib" data-c22-flip="' + id + '" aria-label="Flip ' + esc(s.name) + ' over" title="Flip over (F)">' + icon('diff', 15) + '</button>' +
        '<button type="button" class="c22-ib" data-c22-off="' + id + '" aria-label="Put ' + esc(s.name) + ' back in the drawer" title="Back in the drawer">' + icon('x', 15) + '</button>');
      t.setAttribute('data-tab', id); t.style.setProperty('--ink', s.ink); tabs[id] = t; return t;
    }
    function applyTabs() {
      Array.prototype.slice.call(tabsEl.children).forEach(function (t) { if (laid.indexOf(t.getAttribute('data-tab')) < 0) tabsEl.removeChild(t); });
      laid.forEach(function (id, i) {
        var t = ensureTab(id); if (tabsEl.children[i] !== t) tabsEl.insertBefore(t, tabsEl.children[i] || null);
        t.classList.toggle('is-active', active === id);
        var r = t.querySelector('.c22-dim'); if (parseInt(r.value, 10) !== Math.round(op[id] * 100)) r.value = Math.round(op[id] * 100);
        t.querySelector('[data-c22-solo]').setAttribute('aria-pressed', String(solo === id));
      });
    }
    function applyAll() {
      laid.forEach(function (id) { var host = kindOf(id) === 'trans' ? sheetsEl : papersEl; if (els[id].parentNode !== host) host.appendChild(els[id]); applySheet(id); });
      [sheetsEl, papersEl].forEach(function (c) { Array.prototype.slice.call(c.children).forEach(function (e) { if (laid.indexOf(e.getAttribute('data-sheet')) < 0) c.removeChild(e); }); });
      applyTabs();
      glass.setAttribute('data-empty', laid.length ? '0' : '1'); glass.classList.toggle('has-loupe', loupe);
      loupeBtn.setAttribute('aria-pressed', String(loupe));
      var gc = ctx.view().skills.filter(function (s) { return gels.indexOf(s.id) >= 0; });
      swap(gelcol, gc.map(function (s) { return '<button type="button" class="c22-gelsq" style="--g:' + GEL[s.id] + '" data-c22-gel="' + s.id + '" aria-label="Take the ' + esc(s.name) + ' gel off the table" title="' + esc(s.name) + ': click to take it off">' + esc(s.mono) + '</button>'; }).join(''));
    }
    var ZBAND = { trans: [10, 28], paper: [40, 80] };
    function raise(id) {
      var k = kindOf(id); zi[id] = ++zc[k];
      if (zc[k] > ZBAND[k][1]) { /* re-rank inside the band, so transparencies stay under the pegs and papers over them */
        var z = ZBAND[k][0]; ORDER.filter(function (x) { return kindOf(x) === k; }).sort(function (a, b) { return zi[a] - zi[b]; }).forEach(function (x) { zi[x] = z++; if (els[x]) els[x].style.zIndex = zi[x]; });
        zc[k] = z - 1;
      }
      active = id;
    }
    function topPaper() { var best = '', bz = -1; laid.forEach(function (x) { if (kindOf(x) === 'paper' && zi[x] > bz) { bz = zi[x]; best = x; } }); return best; }
    /* keep the keyboard on the table after the focused control or sheet was removed from the page */
    function refocus() {
      if (ctx.static) return;
      var ae = root.getRootNode().activeElement;
      if (ae && (root.contains(ae) || ae.contains(root))) return;
      var e = active && els[active]; if (e && (e.parentNode === sheetsEl || e.parentNode === papersEl)) e.focus({ preventScroll: true }); else ctx.focus();
    }
    function lay(id, quiet) {
      var isNew = laid.indexOf(id) < 0;
      if (isNew) {
        if (kindOf(id) === 'paper') {
          var ps = laid.filter(function (x) { return kindOf(x) === 'paper'; });
          if (ps.length >= 3) { unlay(ps[0], true); if (!quiet) ctx.toast('The oldest paper went back in the drawer to keep the table readable.'); }
          var k = laid.filter(function (x) { return kindOf(x) === 'paper'; }).length;
          pos[id] = { dx: -k * 52, dy: k * 46 };
        } else pos[id] = { dx: 0, dy: 0 };
        laid.push(id); flip[id] = 0; fillSheet(id, ctx.view());
      }
      flip[id] = 0; raise(id); applyAll();
      var e = els[id]; e.classList.remove('is-new', 'is-flash'); void e.offsetWidth; e.classList.add(isNew ? 'is-new' : 'is-flash');
      ctx.after(isNew ? 360 : 760, function () { e.classList.remove('is-new', 'is-flash'); });
      renderDrawer(ctx.view()); applyPrint(); regNote(); lensDirt();
    }
    function unlay(id, silent) {
      laid = laid.filter(function (x) { return x !== id; });
      if (solo === id) solo = '';
      if (active === id) active = laid.filter(function (x) { return zi[x] }).sort(function (a, b) { return zi[b] - zi[a]; })[0] || laid[laid.length - 1] || '';
      if (!silent) { applyAll(); renderDrawer(ctx.view()); regNote(); lensDirt(); refocus(); }
    }
    function flipSheet(id) {
      var e = els[id]; if (!e) return; raise(id);
      e.classList.add('is-flipping');
      ctx.after(130, function () { flip[id] = flip[id] ? 0 : 1; applySheet(id); lensDirt(); });
      ctx.after(280, function () { e.classList.remove('is-flipping'); });
      applyAll();
    }
    function register() {
      ['base', 'cand'].forEach(function (id) { if (laid.indexOf(id) < 0) return; pos[id] = { dx: 0, dy: 0 }; var e = els[id]; e.classList.add('is-snap'); applySheet(id); ctx.after(300, function () { e.classList.remove('is-snap'); lensDirt(); }); });
      regNote(); lensDirt();
    }
    function resetTable() {
      laid.slice().forEach(function (id) { if (id !== 'base' && id !== 'cand') unlay(id, true); });
      laid = ['base', 'cand']; gels = []; solo = ''; loupe = false; lensPt = null; printY = 0; chatOpen = false;
      ORDER.forEach(function (id) { pos[id] = { dx: 0, dy: 0 }; op[id] = SH[id].op; flip[id] = 0; });
      active = 'cand'; setNote(false); render(ctx.view()); ctx.toast('Table cleared. Base and Candidate are back on the pegs.');
    }
    function regNote() {
      var b = pos.base, c = pos.cand;
      if (laid.indexOf('base') < 0 || laid.indexOf('cand') < 0) { regnote.textContent = laid.indexOf('base') >= 0 || laid.indexOf('cand') >= 0 ? 'One transparency on the table. Lay the other to compare.' : ''; regnote.classList.remove('is-off'); return; }
      var px = Math.round(c.dx - b.dx), py = Math.round(c.dy - b.dy), onPegs = !b.dx && !b.dy && !c.dx && !c.dy;
      if (!px && !py) { regnote.textContent = onPegs ? 'Registered on the pegs. Drag a sheet off them and every line doubles.' : 'Base and Candidate agree, but both are off the pegs.'; regnote.classList.toggle('is-off', !onPegs); return; }
      regnote.classList.add('is-off');
      regnote.textContent = 'Candidate is ' + (px ? Math.abs(px) + ' px ' + (px > 0 ? 'right of' : 'left of') + ' Base' + (py ? ' and ' : '') : '') + (py ? Math.abs(py) + ' px ' + (py > 0 ? 'below' : 'above') + (px ? ' it' : ' Base') : '') + '. Press R to register.';
    }

    /* ---------- the printed window: one shared scroll offset so Base and Candidate always register ---------- */
    function printMax() { var m = 0; Array.prototype.forEach.call(root.querySelectorAll('.c22-stage:not(.c22-clone) .c22-sheet[data-kind="trans"] .c22-front .c22-win'), function (w) { var c = w.firstChild; if (c) m = Math.max(m, c.offsetHeight - w.clientHeight); }); return Math.max(0, m); }
    function applyPrint() {
      var m = printMax(); printY = Math.max(0, Math.min(m, printY));
      Array.prototype.forEach.call(sheetsEl.querySelectorAll('.c22-sheet[data-kind="trans"]'), function (e) {
        Array.prototype.forEach.call(e.querySelectorAll('.c22-front .c22-code'), function (c) { c.style.transform = 'translateY(' + (-printY) + 'px)'; });
        Array.prototype.forEach.call(e.querySelectorAll('.c22-front .c22-win'), function (w) {
          var th = w.parentNode.querySelector('.c22-thumb'); if (!th) return;
          var vis = w.clientHeight, tot = vis + m;
          th.style.display = m > 2 ? 'block' : 'none'; th.style.height = Math.max(24, vis * vis / tot) + 'px'; th.style.top = (m ? (vis - Math.max(24, vis * vis / tot)) * printY / m : 0) + 'px';
        });
      });
      lensDirt();
    }

    /* ---------- loupe ---------- */
    function syncLens() {
      if (!loupe || !lensPt) { lens.style.display = 'none'; return; }
      lens.style.display = 'block'; lens.style.left = (lensPt.x - LENS_R) + 'px'; lens.style.top = (lensPt.y - LENS_R) + 'px';
      if (lensDirty) {
        lensDirty = false;
        var c = stage.cloneNode(true), o = stage.querySelectorAll('.c22-sh-body'), n;
        c.classList.add('c22-clone'); c.setAttribute('aria-hidden', 'true'); c.style.width = stage.offsetWidth + 'px'; c.style.height = stage.offsetHeight + 'px';
        Array.prototype.forEach.call(c.querySelectorAll('[data-rf],[data-act],[data-rf-open],[tabindex],[id]'), function (x) { ['data-rf', 'data-act', 'data-rf-open', 'tabindex', 'id'].forEach(function (a) { x.removeAttribute(a); }); });
        lensIn.innerHTML = ''; lensIn.appendChild(c); n = c.querySelectorAll('.c22-sh-body');
        Array.prototype.forEach.call(o, function (b, i) { if (n[i] && b.scrollTop) n[i].scrollTop = b.scrollTop; });
      }
      var c2 = lensIn.firstChild; if (c2) c2.style.transform = 'translate(' + (LENS_R - 2 * lensPt.x) + 'px,' + (LENS_R - 2 * lensPt.y) + 'px) scale(2)';
    }
    function setLoupe(on) {
      loupe = on; if (on && !lensPt) lensPt = { x: stage.offsetWidth * 0.42, y: stage.offsetHeight * 0.45 };
      lensDirty = true; applyAll(); syncLens(); if (on) ctx.toast('Loupe on. Sweep it over the sheets. L or Esc puts it away.');
    }

    /* ---------- gels, tray, pad ---------- */
    function litSummary(v) {
      var tot = 0, n = 0; v.diff.files.forEach(function (f) { f.hunks.forEach(function (h) { tot++; if (litGels(h).length) n++; }); });
      return { n: n, tot: tot };
    }
    function renderGels(v) {
      var ap = v.skills.filter(function (s) { return s.applied; }), av = v.skills.filter(function (s) { return !s.applied; });
      var head;
      if (gels.length) { var ls = litSummary(v), gn = gels.map(function (g) { return esc(v.skills.filter(function (s) { return s.id === g; })[0].name); }); head = '<b>Skills</b><span title="' + gn.join(' + ') + '">' + (gels.length > 2 ? gels.length + ' gels' : gn.join(' + ')) + '</span> ' + (gels.length > 1 ? 'light ' : 'lights ') + ls.n + ' of ' + ls.tot + ' hunks; the rest dim.'; }
      else head = '<b>Skills</b>Lay a gel to light the hunks it shaped. Grey ones are not applied.';
      swap(gelsEl, '<div class="c22-gels-h' + (gels.length ? ' is-lit' : '') + '">' + head + '</div><div class="c22-gelgrid">' + ap.map(function (s) {
          var on = gels.indexOf(s.id) >= 0;
          return '<span class="c22-gel' + (on ? ' is-laid' : '') + '" style="--g:' + GEL[s.id] + '"><button type="button" class="c22-gel-sw" data-c22-gel="' + s.id + '" aria-pressed="' + on + '" aria-label="' + (on ? 'Take the ' + esc(s.name) + ' gel off the table' : 'Lay the ' + esc(s.name) + ' gel on the table') + '">' + esc(s.mono) + '</button><button type="button" class="c22-gel-n" data-rf="skill" data-act="skill-info" data-skill="' + esc(s.id) + '">' + esc(s.name) + '</button></span>';
        }).join('') + av.map(function (s) {
          return '<span class="c22-gel is-avail' + (s.queued ? ' is-q' : '') + '"><button type="button" class="c22-gel-sw" data-act="skill-info" data-skill="' + esc(s.id) + '" aria-label="Read about ' + esc(s.name) + '">' + esc(s.mono) + '</button><button type="button" class="c22-gel-n" data-rf="skill" data-act="skill-info" data-skill="' + esc(s.id) + '">' + esc(s.name) + (s.queued ? ' (next run)' : '') + '</button></span>';
        }).join('') + '</div>');
    }
    function renderPad(v) {
      var d = v.decision;
      var head;
      if (padMsg) head = '<span class="c22-prio warn">' + esc(padLabel) + '</span><span class="grow">' + esc(padMsg) + '</span>';
      else if (d.answered) head = '<span class="c22-prio ok">Stamped</span><span class="grow">' + esc((STAMP[d.answered] || [d.answeredOption.label])[0]) + '. Simulated, nothing was changed.</span><button type="button" data-act="unanswer" data-decision="' + esc(d.id) + '">Undo</button>';
      else head = '<span class="c22-prio ' + (d.priority === 'now' ? '' : 'soon') + '">' + (d.priority === 'now' ? 'Needs you now' : 'Needs you soon') + '</span><span class="grow">' + (d.blocking ? 'Blocking' : 'Not blocking') + ': ' + esc(d.due) + '</span>' + (v.decisions.length > 1 ? '<button type="button" class="c22-more" data-c22-lay="slip">' + (v.pendingCount - (d.answered ? 0 : 1)) + ' more on the slip</button>' : '');
      swap(padEl, '<div class="c22-pad-h">' + head + '</div><p class="c22-q" title="' + esc(d.question) + '">' + esc(d.question) + '</p><div class="c22-stamps" role="group" aria-label="Stamps for this decision">' +
        d.options.map(function (o) {
          var m = STAMP[o.id] || [o.label, 'hold'], used = d.answered === o.id;
          return '<button type="button" class="c22-stamp ' + m[1] + (used ? ' is-used' : '') + (d.answered && !used ? ' is-dimmed' : '') + '" data-c22-stamp="' + esc(o.id) + '" aria-label="Stamp: ' + esc(o.label) + '. ' + esc(o.hint) + '" title="' + esc(o.hint) + '">' + esc(m[0]) + '</button>';
        }).join('') + (v.scenario !== 'ready' ? '<button type="button" class="c22-stamp is-gate" data-c22-gate aria-label="Accept into main. Locked until the slip is complete." title="Try it: this stamp stays locked until checks, proof and review are in.">' + icon('lock', 13) + ' Accept into main</button>' : '') + '</div>');
    }
    function renderNote(v) {
      swap(noteT, ui.chatThread(v)); noteT.scrollTop = noteT.scrollHeight; cnt.textContent = String(v.chat.messages.length);
    }
    /* A rolled-up note is out of the tab order (inert, plus visibility: hidden after the roll), and focus goes back to the curl that unrolls it. */
    function setNote(on) {
      var curl = $('.c22-curl'), had = noteEl.contains(root.getRootNode().activeElement);
      chatOpen = on; noteEl.setAttribute('data-open', on ? '1' : '0'); glass.setAttribute('data-note', on ? '1' : '0'); curl.setAttribute('aria-expanded', String(on));
      if (on) noteEl.removeAttribute('inert'); else noteEl.setAttribute('inert', '');
      if (on) { noteT.scrollTop = noteT.scrollHeight; if (!ctx.static) { var i = noteEl.querySelector('input'); if (i) i.focus({ preventScroll: true }); } }
      else if (!ctx.static) { if (had) curl.focus({ preventScroll: true }); else ctx.focus(); }
    }

    /* ---------- stamping ---------- */
    function stampFx(optId, cls, ms) {
      var b = padEl.querySelector('[data-c22-stamp="' + optId + '"]') || padEl.querySelector('[data-c22-gate]'); if (!b) return;
      b.classList.remove(cls); void b.offsetWidth; b.classList.add(cls); ctx.after(ms, function () { b.classList.remove(cls); });
    }
    function say(msg, label) { padMsg = msg; padLabel = label || 'Not yet'; renderPad(ctx.view()); ctx.after(3600, function () { padMsg = ''; renderPad(ctx.view()); }); }
    function doStamp(optId) {
      var v = ctx.view(), d = v.decision, o = d.options.filter(function (x) { return x.id === optId; })[0]; if (!o) return;
      if (d.answered === optId) { say('Already stamped. Use Undo to change it.', 'Stamped'); return; }
      lay('slip', true);
      var miss = missingItems(v);
      if (optId === 'accept' && miss.length) { stampFx(optId, 'is-bounce', 600); say(miss[0].why); flashSlip = true; fillSheet('slip', v); ctx.after(1200, function () { flashSlip = false; fillSheet('slip', ctx.view()); }); return; }
      stampFx(optId, 'is-press', 200);
      ctx.after(190, function () { fresh = d.id; var r = store.answer(d.id, optId); if (!r.ok) say(r.reason); ctx.after(1200, function () { if (fresh === d.id) { fresh = ''; fillSheet('slip', ctx.view()); } }); });
    }
    function doGate() {
      var v = ctx.view(), miss = missingItems(v); lay('slip', true);
      stampFx('', 'is-bounce', 600); flashSlip = true; fillSheet('slip', v); ctx.after(1200, function () { flashSlip = false; fillSheet('slip', ctx.view()); });
      if (miss.length) say(miss[0].why + '. ' + miss.length + ' open on the slip');
      else say('Everything on the slip is in. Use the Accept stamp.', 'Ready');
    }

    /* ---------- render ---------- */
    function render(v) {
      if (fresh && v.decision.id !== fresh) fresh = '';
      curFile(v); renderTop(v); renderDrawer(v); renderFiles(v); renderGels(v); renderPad(v); renderNote(v);
      laid.forEach(function (id) { fillSheet(id, v); });
      applyAll(); applyPrint(); regNote(); ctx.after(80, filesMore);
    }

    /* ---------- events ---------- */
    filesEl.addEventListener('scroll', filesMore);
    root.addEventListener('click', function (e) {
      var t = e.target.closest ? e.target.closest('[data-c22-lay],[data-c22-off],[data-c22-pick],[data-c22-solo],[data-c22-flip],[data-c22-file],[data-c22-gel],[data-c22-loupe],[data-c22-register],[data-c22-reset],[data-c22-note],[data-c22-pad],[data-c22-stamp],[data-c22-gate]') : null;
      if (!t || (e.target.closest && e.target.closest('[data-act]') && !t.hasAttribute('data-c22-gel'))) return;
      var a = function (n) { return t.getAttribute(n); };
      if (t.hasAttribute('data-c22-lay')) { var id = a('data-c22-lay'); lay(id); if (id === 'checks') { flip.checks = 0; applySheet('checks'); } }
      else if (t.hasAttribute('data-c22-off')) unlay(a('data-c22-off'));
      else if (t.hasAttribute('data-c22-pick')) { raise(a('data-c22-pick')); applyAll(); }
      else if (t.hasAttribute('data-c22-solo')) { var s = a('data-c22-solo'); solo = solo === s ? '' : s; raise(s); applyAll(); lensDirt(); }
      else if (t.hasAttribute('data-c22-flip')) flipSheet(a('data-c22-flip'));
      else if (t.hasAttribute('data-c22-file')) { file = a('data-c22-file'); printY = 0; needReveal = true; render(ctx.view()); }
      else if (t.hasAttribute('data-c22-gel')) {
        var g = a('data-c22-gel'), i = gels.indexOf(g); if (i >= 0) gels.splice(i, 1); else gels.push(g);
        var v = ctx.view();
        if (i < 0) { var inCur = v.diff.files.filter(function (f) { return f.path === file; })[0]; var has = function (f) { return f && f.hunks.some(function (h) { return h.skills.indexOf(g) >= 0; }); };
          if (!has(inCur)) { var other = v.diff.files.filter(has)[0]; if (other) { file = other.path; printY = 0; needReveal = true; ctx.toast('Showing ' + base(other.path) + ', where this gel leaves its mark.'); } } }
        render(v); refocus();
      }
      else if (t.hasAttribute('data-c22-loupe')) setLoupe(!loupe);
      else if (t.hasAttribute('data-c22-register')) register();
      else if (t.hasAttribute('data-c22-reset')) resetTable();
      else if (t.hasAttribute('data-c22-note')) setNote(!chatOpen);
      else if (t.hasAttribute('data-c22-pad')) { padEl.classList.remove('is-flash'); void padEl.offsetWidth; padEl.classList.add('is-flash'); ctx.after(900, function () { padEl.classList.remove('is-flash'); }); var f1 = padEl.querySelector('.c22-stamp'); if (f1 && !ctx.static) f1.focus({ preventScroll: true }); }
      else if (t.hasAttribute('data-c22-stamp') && e.detail === 0) doStamp(a('data-c22-stamp'));
      else if (t.hasAttribute('data-c22-gate') && e.detail === 0) doGate();
    });
    root.addEventListener('input', function (e) {
      var r = e.target; if (!r.classList || !r.classList.contains('c22-dim')) return;
      var id = r.closest('.c22-tab').getAttribute('data-tab'); op[id] = r.value / 100; raise(id); applySheet(id);
      Array.prototype.forEach.call(tabsEl.children, function (t) { t.classList.toggle('is-active', t.getAttribute('data-tab') === id); }); lensDirt();
    });
    root.addEventListener('focusin', function (e) {
      var s = e.target.closest && e.target.closest('.c22-sheet'); if (!s) return; var id = s.getAttribute('data-sheet');
      if (id !== active || (kindOf(id) === 'paper' && topPaper() !== id)) { raise(id); applyAll(); }
    });
    root.addEventListener('dblclick', function (e) { var s = e.target.closest && e.target.closest('.c22-sheet[data-kind="trans"]'); if (s && !e.target.closest('button')) register(); });
    stage.addEventListener('wheel', function (e) {
      if (!e.target.closest || !e.target.closest('.c22-sheet[data-kind="trans"]')) return;
      e.preventDefault(); printY += e.deltaY; applyPrint();
    }, { passive: false });
    glass.addEventListener('pointermove', function (e) {
      if (!loupe) return; var p = ctx.point(e), r = ctx.rectOf(stage);
      if (p.x < r.x || p.y < r.y || p.x > r.x + r.w || p.y > r.y + r.h) { lens.style.display = 'none'; return; }
      lensPt = { x: p.x - r.x, y: p.y - r.y }; syncLens();
    });
    glass.addEventListener('pointerleave', function () { lens.style.display = 'none'; });

    /* dragging sheets off the pegs */
    var dragFrom = null;
    ctx.drag(stage, {
      selector: '.c22-sheet',
      start: function (e, p0, t) {
        var id = t.getAttribute('data-sheet');
        if (kindOf(id) === 'paper' && topPaper() !== id) { raise(id); applyAll(); } /* a veiled paper comes up when touched */
        if (e.target.closest('button,input,a,[data-act],.c22-gelsq')) return false;
        if (kindOf(id) === 'paper' && !e.target.closest('.c22-sh-head')) return false;
        raise(id); applyAll(); dragFrom = { dx: pos[id].dx, dy: pos[id].dy };
      },
      move: function (m) {
        var id = m.target.getAttribute('data-sheet'), nx = dragFrom.dx + m.dx, ny = dragFrom.dy + m.dy, sz = ctx.size();
        pos[id] = { dx: Math.max(-sz.w * 0.6, Math.min(sz.w * 0.6, nx)), dy: Math.max(-40, Math.min(sz.h * 0.7, ny)) };
        if (kindOf(id) === 'trans' && (dragFrom.dx || dragFrom.dy) && Math.abs(pos[id].dx) < 6 && Math.abs(pos[id].dy) < 6) pos[id] = { dx: 0, dy: 0 }; /* magnetic pegs, only when coming back to them */
        applySheet(id); regNote(); lensDirt();
      },
      end: function (r) { var id = r.target.getAttribute('data-sheet'); applySheet(id); regNote(); lensDirt(); }
    });
    /* stamps: click to press, or drag onto the table */
    ctx.drag(padEl, {
      selector: '.c22-stamp',
      start: function (e, p0, t) { t.classList.add('is-lift'); },
      move: function (m) { m.target.style.transform = 'translate(' + m.dx + 'px,' + m.dy + 'px) rotate(-4deg)'; var p = ctx.rectOf(stage); glass.classList.toggle('is-target', m.x > p.x && m.x < p.x + p.w && m.y > p.y && m.y < p.y + p.h); },
      end: function (r) {
        var t = r.target; t.classList.remove('is-lift'); t.style.transform = ''; glass.classList.remove('is-target');
        var pt = ctx.point(r.e), sr = ctx.rectOf(stage), over = pt.x > sr.x && pt.x < sr.x + sr.w && pt.y > sr.y && pt.y < sr.y + sr.h;
        if (!r.moved || over) { if (t.hasAttribute('data-c22-gate')) doGate(); else doStamp(t.getAttribute('data-c22-stamp')); }
        else say('Drop the stamp on the table to press it, or simply click it.', 'Tip');
      }
    });

    ctx.onKey(function (e) {
      var tg = e.target, tag = tg && tg.tagName ? tg.tagName.toLowerCase() : '';
      if (e.key === 'Escape') {
        if (chatOpen) { setNote(false); return; } if (loupe) { setLoupe(false); return; } if (solo) { solo = ''; applyAll(); lensDirt(); return; }
        return;
      }
      if (tag === 'textarea' || (tag === 'input' && tg.type !== 'range') || e.ctrlKey || e.metaKey || e.altKey) return;
      var k = e.key, id;
      if (/^[1-7]$/.test(k)) { id = ORDER[parseInt(k, 10) - 1]; lay(id); e.preventDefault(); return; }
      if (k === 'l' || k === 'L') { setLoupe(!loupe); return; }
      if (k === 'r' || k === 'R') { register(); return; }
      if (tag === 'button' && (k === 'Enter' || k === ' ')) return;
      if (!active) return;
      if (k === 'f' || k === 'F') { flipSheet(active); return; }
      if (k === 's' || k === 'S') { solo = solo === active ? '' : active; applyAll(); lensDirt(); return; }
      if (k === '[' || k === ']') { op[active] = Math.max(.15, Math.min(1, op[active] + (k === ']' ? .1 : -.1))); applySheet(active); applyTabs(); lensDirt(); return; }
      if (k === 'Backspace' || k === 'Delete') { unlay(active); return; }
      if (tag === 'input') return;
      var st = e.shiftKey ? 10 : 1;
      if (k === 'ArrowLeft' || k === 'ArrowRight' || k === 'ArrowUp' || k === 'ArrowDown') {
        pos[active].dx += k === 'ArrowLeft' ? -st : (k === 'ArrowRight' ? st : 0); pos[active].dy += k === 'ArrowUp' ? -st : (k === 'ArrowDown' ? st : 0);
        applySheet(active); regNote(); lensDirt(); e.preventDefault(); return;
      }
      if (k === 'PageDown' || k === 'PageUp') { printY += (k === 'PageDown' ? 1 : -1) * 200; applyPrint(); e.preventDefault(); }
    });

    ctx.subscribe(render);
  }
});
