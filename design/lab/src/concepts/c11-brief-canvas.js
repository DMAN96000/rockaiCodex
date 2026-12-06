/* c11 Brief Canvas. Family 3, Project workbenches.
   The project brief is a pan-able whiteboard of editable cards. The run, evidence, decision, skills tray and model tag hang off it on lines.
   Each "Definition of done" item is wired to the evidence row that proves it and shows a tick, a half or open ring, or "not yet".
   Primary interaction: drag cards, drag the background to pan, double-click text to edit (a draft, never saved), Tidy to snap back.
   Way back: Tidy, Overview (press again), Esc (closes evidence, help, the older run, chat), Revert on any edited card.
   The camera is only auto-fitted on mount, resize, scenario switch and Tidy, so growing a card never moves the view. */
RF.register({
  id: 'c11', n: 11, family: 'workbench', name: 'Brief Canvas',
  oneLine: 'The brief is a canvas of editable cards. Run, evidence and decision hang off it on lines, and each done-item shows what proves it.',
  howItWorks: 'Goal, request, constraints and conventions are cards you can drag, double-click and rewrite as drafts. The run, evidence, decision, skills tray and model tag are connected to them by lines, and every item in "Definition of done" is wired to the evidence row that proves it, so a tick, a half ring or "not yet" tells you what is settled. Chat is a closed sticky in the corner; open it and drag a message onto the canvas to pin it.',
  tryThis: [
    'Drag the Request card across the canvas. Its line to the run stretches with it. Press Tidy to snap everything back.',
    'Double-click a constraint and rewrite it. A "Draft, not saved" strip appears on that card, with Revert.',
    'Click "See evidence" on a done-item. The evidence card grows over the canvas, already filtered to what proves that item.',
    'Answer the decision, then read the gate row at the bottom of "Definition of done" change.',
    'Open the Chat sticky and drag a message onto the canvas to pin it as a new note.'
  ],
  bestFor: 'Seeing what the work is for, and exactly what still proves it, at one glance.',
  tradeoff: 'Free positioning means the layout can drift, and reading the run history is harder than in a list or timeline.',
  visual: 'Whiteboard. Cool white dot-grid ground, pastel sticky cards at slight tilts with tape, one cobalt decision card.',
  accent: '#2b44d9',
  modules: {
    chat: 'A closed lemon sticky at the bottom right (in the toolbar on smaller windows). Open it, move it by its header, and drag a message onto the canvas to pin it.',
    model: 'A luggage-tag card with the model chip, tied to the run by a line.',
    skills: 'A skills tray card: applied chips on top, available chips below. Click any chip for its description.',
    project: 'The brief itself: goal, request, constraints, conventions and notes are the cards on the canvas.',
    run: 'The Active run card: status, step, clock and the seven-step stepper, plus an earlier-run slip you can pull out.',
    evidence: 'An evidence card with Checks, Proof, Diff and Review rows. Open it and it grows over the canvas.',
    decisions: 'The cobalt Decision card holds the options and the queue; its answer updates the gate row in "Definition of done".'
  },
  css: `
.rf-root { --rf-bg: #f7f8fb; --rf-surface: #fff; --rf-wash: #f1f3f9; --rf-wash2: #e4e8f2; --rf-fg: #23283a; --rf-muted: #586079; --rf-line: #d3d8e6;
  --rf-accent: #2b44d9; --rf-on-accent: #fff; --rf-ok: #1c8650; --rf-warn: #9a5f00; --rf-bad: #bf3326; --rf-live: #2b44d9; --rf-add: #dcf3e4; --rf-del: #fde4e0;
  --rf-font: "Avenir Next", "Segoe UI", Inter, system-ui, -apple-system, sans-serif;
  --c11-lemon: #fff3a8; --c11-sky: #cfe6ff; --c11-mint: #d3f2dd; --c11-blush: #ffd9d6; --c11-lilac: #e5dcff; }
.rf-app { z-index: 0; }
.c11-board { position: absolute; inset: 0; overflow: hidden; overflow: clip; background-color: #f7f8fb; background-image: radial-gradient(circle, #c6cce0 1.3px, transparent 1.7px); background-size: 24px 24px; touch-action: none; outline: none; cursor: default; }
.c11-board.is-panning { cursor: grabbing; }
.c11-world { position: absolute; left: 0; top: 0; width: 0; height: 0; transform-origin: 0 0; }
.c11-svg { position: absolute; left: 0; top: 0; width: 1px; height: 1px; overflow: visible; pointer-events: none; }
.c11-lines { z-index: 1; } .c11-dots { z-index: 5000; }
.c11-ln { fill: none; stroke: #7a829f; stroke-width: 2; stroke-linecap: round; transition: stroke .15s, opacity .15s, stroke-width .15s; }
.c11-ln[data-k="ghost"] { stroke-dasharray: 1 7; stroke-width: 2.6; }
.c11-ln[data-st="tick"] { stroke: #1c8650; stroke-width: 2.8; } .c11-ln[data-st="half"] { stroke: #c98200; stroke-width: 2.6; stroke-dasharray: 10 5; }
.c11-ln[data-st="ring"] { stroke: #c98200; stroke-width: 2.4; stroke-dasharray: 3 6; } .c11-ln[data-st="no"], .c11-ln[data-st="replan"] { stroke: #9199b3; stroke-width: 2.2; stroke-dasharray: 1 7; }
.c11-ln.on { stroke-width: 3.8; } .c11-ln.on:not([data-st]) { stroke: #23283a; } .c11-ln.off { opacity: .4; } .c11-ln[data-k="done"].off { opacity: .55; }
.c11-dot { fill: #7a829f; stroke: #f7f8fb; stroke-width: 2.2; transition: opacity .15s; } .c11-dot[data-st="tick"] { fill: #1c8650; } .c11-dot[data-st="half"], .c11-dot[data-st="ring"] { fill: #c98200; } .c11-dot.off { opacity: .4; }
.c11-lbl { position: absolute; z-index: 5001; transform: translate(-50%, -50%); padding: 0 8px; border-radius: 999px; background: #f7f8fb; color: #586079; font-size: 12px; font-style: italic; white-space: nowrap; pointer-events: none; opacity: 0; transition: opacity .15s; }
.c11-lbl.show, .c11-lbl.on { opacity: 1; } .c11-lbl.on { color: #23283a; font-weight: 650; }

/* toolbar */
.c11-bar { position: absolute; left: 12px; right: 12px; top: 10px; height: 36px; z-index: 4300; display: flex; align-items: center; gap: 10px; pointer-events: none; user-select: none; -webkit-user-select: none; }
.c11-bar > * { pointer-events: auto; }
.c11-brand { flex: none; display: flex; align-items: baseline; gap: 9px; padding: 6px 14px; background: #fff; border-radius: 999px; font-weight: 800; font-size: 14px; box-shadow: 0 1px 2px rgba(35, 40, 58, .16), 0 5px 12px -5px rgba(35, 40, 58, .22); white-space: nowrap; }
.c11-brand span { font-weight: 500; font-size: 12.5px; color: var(--rf-muted); }
.c11-bar.has-more .c11-hintbar { display: none; }
.c11-hintbar { flex: 0 1 auto; color: var(--rf-muted); font-size: 12.5px; pointer-events: none !important; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; min-width: 0; }
.c11-key { flex: none; display: inline-flex; align-items: center; gap: 11px; min-width: 0; height: 32px; padding: 0 13px; border-radius: 999px; background: #fff; font-size: 12px; font-weight: 650; color: #3a4260; white-space: nowrap; overflow: hidden; box-shadow: 0 1px 2px rgba(35, 40, 58, .16), 0 5px 12px -5px rgba(35, 40, 58, .22); }
.c11-key span { display: inline-flex; align-items: center; gap: 5px; flex: none; } .c11-key em { font-style: normal; } .c11-key b { font-weight: 800; color: var(--rf-fg); } .c11-key svg { flex: none; width: 24px; height: 10px; overflow: visible; }
.c11-tb.c11-helpb { display: none; flex: none; width: 32px; padding: 0; justify-content: center; }
.c11-bar.is-tight .c11-key em { display: none; } .c11-bar.is-tight .c11-key { gap: 8px; }
.c11-helpbox { position: absolute; left: 12px; top: 52px; z-index: 4310; width: 372px; padding: 11px 14px 12px; border-radius: 10px; background: #fff; font-size: 12.5px; line-height: 1.4; box-shadow: 0 3px 6px rgba(35, 40, 58, .2), 0 22px 40px -10px rgba(35, 40, 58, .5); }
.c11-helpbox[hidden] { display: none; } .c11-helpbox p + p { margin-top: 5px; } .c11-helpbox b { font-weight: 800; }
.c11-tools { margin-left: auto; flex: none; display: flex; align-items: center; gap: 7px; }
.c11-tb.c11-bchat { display: none; background: var(--c11-lemon); } .c11-tb.c11-bchat i { font-style: normal; min-width: 20px; padding: 0 5px; border-radius: 999px; background: #23283a; color: #fff; font-size: 12px; text-align: center; } .c11-tb.c11-bchat[aria-pressed="true"] { box-shadow: inset 0 0 0 2px #23283a; }
.c11-tb, .c11-zoom { display: inline-flex; align-items: center; gap: 6px; height: 32px; padding: 0 13px; border-radius: 999px; background: #fff; font-weight: 650; font-size: 13px; box-shadow: 0 1px 2px rgba(35, 40, 58, .16), 0 5px 12px -5px rgba(35, 40, 58, .22); white-space: nowrap; }
.c11-tb:hover { background: var(--c11-lemon); } .c11-fitb[aria-pressed="true"] { background: #23283a; color: #fff; }
.c11-zoom { padding: 0 3px; gap: 0; } .c11-zoom button { width: 30px; height: 30px; display: grid; place-items: center; border-radius: 50%; } .c11-zoom button:hover { background: var(--c11-lemon); }
.c11-zoom output { min-width: 46px; text-align: center; font-size: 12.5px; font-variant-numeric: tabular-nums; color: var(--rf-muted); }
.c11-drafts { display: inline-flex; align-items: center; gap: 8px; height: 32px; padding: 0 5px 0 13px; border-radius: 999px; background: var(--c11-lemon); font-size: 12.5px; font-weight: 700; box-shadow: 0 1px 2px rgba(35, 40, 58, .16); white-space: nowrap; }
.c11-drafts button { padding: 3px 10px; border-radius: 999px; background: #fff; font-weight: 650; }
.c11-more { flex: none; }
.c11-more button { display: inline-flex; align-items: center; gap: 7px; height: 32px; padding: 0 15px; border-radius: 999px; background: #23283a; color: #fff; font-weight: 650; font-size: 13px; box-shadow: 0 8px 20px -6px rgba(35, 40, 58, .5); }
.c11-more button:hover { background: var(--rf-accent); }

/* cards */
.c11-card { overflow-wrap: anywhere; position: absolute; background: #fff; border-radius: 3px; color: var(--rf-fg); font-size: 13.5px; line-height: 1.4; cursor: grab; user-select: none; -webkit-user-select: none;
  box-shadow: 0 1px 1px rgba(35, 40, 58, .12), 0 2px 5px rgba(35, 40, 58, .1), 0 12px 24px -9px rgba(35, 40, 58, .3);
  transform: rotate(var(--rot, 0deg)) scale(var(--sc, 1)); transform-origin: 50% 35%; transition: box-shadow .16s, transform .16s; }
.c11-card.is-lift { --sc: 1.016; cursor: grabbing; box-shadow: 0 2px 3px rgba(35, 40, 58, .14), 0 26px 42px -10px rgba(35, 40, 58, .45); }
.c11-card:focus-visible { outline: 3px solid var(--rf-accent); outline-offset: 3px; border-radius: 3px; }
.c11-card.is-ping { animation: c11-ping .9s ease-out; }
@keyframes c11-ping { 0% { box-shadow: 0 0 0 0 rgba(255, 207, 51, .95); } 100% { box-shadow: 0 0 0 26px rgba(255, 207, 51, 0); } }
.c11-card.is-pop { animation: c11-pop .28s cubic-bezier(.2, 1.4, .4, 1); }
@keyframes c11-pop { 0% { transform: rotate(var(--rot, 0deg)) scale(.7); opacity: 0; } 100% { transform: rotate(var(--rot, 0deg)) scale(1); opacity: 1; } }
.c11-tape { position: absolute; top: -10px; left: 50%; width: 72px; height: 20px; margin-left: -36px; transform: rotate(var(--tape, -2deg)); background: var(--tapec, rgba(255, 224, 120, .82)); box-shadow: 0 1px 2px rgba(35, 40, 58, .16); pointer-events: none; z-index: 2; }
.c11-band { display: flex; align-items: center; gap: 8px; padding: 8px 12px 7px; background: var(--tone, #e4e8f2); border-radius: 3px 3px 0 0; }
.c11-band h3 { flex: 1; min-width: 0; font-size: 14px; font-weight: 800; }
.c11-bd { padding: 10px 12px 12px; }
.c11-ed { margin: 0 -3px; padding: 0 3px; border-radius: 3px; }
.c11-ed:hover { background: rgba(35, 40, 58, .06); box-shadow: inset 0 -1.5px 0 rgba(35, 40, 58, .26); }
.c11-ed.is-draft { box-shadow: inset 0 -2.5px 0 #e0a100; }
.c11-ed.editing { user-select: text; -webkit-user-select: text; cursor: text; background: #fff; color: #23283a; box-shadow: 0 0 0 2px var(--rf-accent); outline: none; text-decoration: none !important; font-style: normal; }
.c11-draft { display: none; align-items: center; gap: 8px; padding: 5px 12px; border-top: 1.5px dashed rgba(35, 40, 58, .3); background: #fff4c2; color: #5f4200; font-size: 12px; font-weight: 700; border-radius: 0 0 3px 3px; }
.c11-card.has-draft .c11-draft { display: flex; } .c11-draft button { margin-left: auto; text-decoration: underline; text-underline-offset: 2px; font-weight: 700; }

/* brief cards */
.c11-lead { font-size: 15px; line-height: 1.35; font-weight: 700; }
.c11-bl { display: grid; gap: 7px; } .c11-bl li { position: relative; padding-left: 16px; }
.c11-bl li::before { content: ""; position: absolute; left: 1px; top: .5em; width: 8px; height: 8px; border-radius: 2px; background: var(--tone); box-shadow: inset 0 0 0 1.5px rgba(35, 40, 58, .4); }
.c11-bl li.c11-ed { margin: 0; padding: 0 3px 0 16px; }

/* definition of done */
.c11-done { border-top: 4px solid #23283a; }
.c11-done .c11-band { background: #fff; padding-top: 9px; } .c11-prog { font-size: 12.5px; font-weight: 800; color: #17703f; padding: 2px 9px; border-radius: 999px; background: var(--c11-mint); }
.c11-rows { padding: 2px 8px 8px; }
.c11-row { display: grid; grid-template-columns: 22px 1fr; gap: 10px; padding: 6px 6px; border-bottom: 1.5px dashed #d6dae8; border-radius: 5px; align-items: start; transition: background .15s; }
.c11-row:hover, .c11-row.is-hot { background: #f2f4fb; } .c11-row:nth-last-child(2) { border-bottom: 0; }
.c11-mark { display: block; padding-top: 1px; } .c11-mark svg { display: block; }
.c11-rt .c11-ed { font-size: 14px; font-weight: 650; line-height: 1.3; }
.c11-st { margin-top: 2px; font-size: 12.5px; line-height: 1.35; color: var(--rf-muted); }
.c11-row[data-state="tick"] .c11-stt { color: #17703f; font-weight: 650; }
.c11-see { margin-left: 4px; color: var(--rf-accent); font-weight: 700; font-size: 12.5px; text-decoration: underline; text-underline-offset: 2px; }
.c11-gate { margin-top: 6px; border: 2px dashed var(--rf-accent); background: rgba(43, 68, 217, .06); border-radius: 7px; }
.c11-gl { font-weight: 800; font-size: 14px; color: var(--rf-accent); }

/* run */
.c11-run .c11-band { background: var(--c11-sky); } .c11-run[data-tone="stop"] .c11-band { background: var(--c11-blush); } .c11-run[data-tone="ok"] .c11-band { background: var(--c11-mint); }
.c11-run .rf-status { font-size: 13px; } .c11-run .rf-status.t-stop { color: #a12e22; } .c11-run .rf-status.t-ok { color: #17703f; }
.c11-rb { padding: 9px 14px 11px; } .c11-rtitle { font-size: 16px; font-weight: 800; line-height: 1.25; }
.c11-clockrow { display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 12px; margin: 7px 0 2px; }
.c11-clock { font-size: 26px; line-height: 1; font-weight: 800; font-variant-numeric: tabular-nums; } .c11-clk-l { font-size: 12.5px; color: var(--rf-muted); margin-left: -6px; } .c11-step { font-weight: 700; font-size: 13.5px; }
.c11-stepper { display: flex; align-items: center; margin: 5px 0 6px; } .c11-stepper li { flex: 1; display: flex; align-items: center; } .c11-stepper li:last-child { flex: none; }
.c11-stepper li::after { content: ""; flex: 1; height: 2px; margin: 0 3px; background: #cdd2e3; } .c11-stepper li:last-child::after { display: none; }
.c11-sn { width: 25px; height: 25px; border-radius: 50%; display: grid; place-items: center; flex: none; font-size: 12px; font-weight: 800; border: 2px solid #b4bbd0; background: #fff; color: #586079; }
.c11-stepper .s-done .c11-sn { background: var(--rf-ok); border-color: var(--rf-ok); color: #fff; } .c11-stepper .s-done::after { background: var(--rf-ok); }
.c11-stepper .s-current .c11-sn { background: var(--rf-live); border-color: var(--rf-live); color: #fff; box-shadow: 0 0 0 4px rgba(43, 68, 217, .22); }
.c11-stepper .s-stopped .c11-sn { background: var(--rf-bad); border-color: var(--rf-bad); color: #fff; box-shadow: 0 0 0 4px rgba(191, 51, 38, .2); } .c11-stepper .s-notreached .c11-sn { border-style: dashed; color: #8a91aa; }
.c11-last { margin-top: 4px; font-size: 12.5px; color: var(--rf-muted); } .c11-last b { color: var(--rf-fg); }
.c11-nas { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 12px; margin-top: 9px; padding-top: 8px; border-top: 1.5px dashed #d6dae8; font-size: 12.5px; } .c11-nas span.i { display: inline-flex; align-items: center; gap: 5px; }
.c11-nac { margin-top: 3px; font-size: 12px; color: var(--rf-muted); }

/* evidence card */
.c11-evc .c11-band { background: #e8e5f6; } .c11-eb { padding: 10px 12px 10px; }
.c11-verdict { display: flex; gap: 6px; align-items: flex-start; font-weight: 700; font-size: 13.5px; line-height: 1.3; } .c11-verdict .rf-dot { margin-top: 5px; }
.c11-evrows { margin: 6px 0 0; }
.c11-evr { display: grid; grid-template-columns: 16px 82px 1fr; gap: 8px; align-items: baseline; padding: 4px 6px 4px 4px; border-radius: 5px; font-size: 13px; line-height: 1.3; }
.c11-evr:hover, .c11-evr.is-hot { background: #f2f4fb; } .c11-evr .k { font-weight: 800; } .c11-evr .sub { display: block; font-size: 12px; color: var(--rf-muted); margin-top: 1px; } .c11-evr svg { position: relative; top: 3px; }
.c11-open { display: inline-flex; align-items: center; gap: 7px; padding: 4px 11px; border-radius: 999px; background: #23283a; color: #fff; font-weight: 700; font-size: 12.5px; } .c11-open:hover { background: var(--rf-accent); }

/* decision */
.c11-dec { background: var(--rf-accent); color: #fff; border-radius: 5px; padding: 13px 15px 12px; box-shadow: 0 2px 4px rgba(43, 68, 217, .35), 0 20px 36px -10px rgba(43, 68, 217, .6); }
.c11-dec .c11-tape { background: rgba(255, 240, 150, .92); } .c11-dec :focus-visible { outline-color: #fff3a8; } .c11-dec.is-lift { box-shadow: 0 4px 6px rgba(43, 68, 217, .4), 0 30px 50px -10px rgba(43, 68, 217, .7); }
.c11-dh { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 10px; }
.c11-tag { display: inline-flex; align-items: center; gap: 6px; padding: 2px 10px; border-radius: 999px; background: #fff3a8; color: #23283a; font-weight: 800; font-size: 12.5px; }
.c11-due { font-size: 12.5px; color: #dfe4ff; }
.c11-q { margin: 7px 0 5px; font-size: 17px; line-height: 1.27; font-weight: 800; } .c11-why { font-size: 12.5px; line-height: 1.4; color: #e2e6ff; }
.c11-cav { display: flex; gap: 7px; margin-top: 8px; padding: 6px 9px; border-radius: 6px; background: rgba(255, 243, 168, .96); color: #4c3600; font-size: 12.5px; line-height: 1.35; } .c11-cav b { white-space: nowrap; }
.c11-dec .rf-options { margin-top: 8px; gap: 5px; }
.c11-dec .rf-opt { background: #fff; color: #23283a; border: 0; border-radius: 6px; padding: 6px 11px; } .c11-dec .rf-opt:hover { background: #fff3a8; }
.c11-dec .rf-opt.is-rec { box-shadow: inset 0 0 0 2px #fff3a8; } .c11-dec .rf-opt.is-chosen { background: #fff3a8; color: #23283a; box-shadow: inset 0 0 0 2.5px #23283a; }
.c11-dec .rf-opt-h { color: #586079; } .c11-dec .rf-opt-l em { color: #2b44d9; font-weight: 700; font-size: 12.5px; } .c11-dec .rf-opt.is-chosen .rf-opt-l em { color: #23283a; }
.c11-dec .rf-answered { color: #fff; } .c11-dec .rf-linkbtn { color: #fff3a8; font-weight: 700; }
.c11-whyb { margin-left: auto; display: none; padding: 1px 9px; border-radius: 999px; background: rgba(255,255,255,.2); font-weight: 700; font-size: 12.5px; } .c11-whyb:hover { background: rgba(255,255,255,.34); }
.c11-evlink { margin-top: 8px; color: #fff3a8; font-weight: 700; font-size: 12.5px; text-decoration: underline; text-underline-offset: 2px; }
.c11-queue { margin-top: 9px; padding-top: 7px; border-top: 1.5px solid rgba(255, 255, 255, .3); }
.c11-qtog { display: flex; align-items: center; justify-content: space-between; gap: 8px; width: 100%; padding: 3px 4px; margin-bottom: 2px; border-radius: 5px; font-size: 12.5px; font-weight: 800; color: #fff3a8; text-align: left; } .c11-qtog:hover { background: rgba(255, 255, 255, .12); }
.c11-qh { display: grid; grid-template-columns: auto 1fr auto; gap: 8px; align-items: center; width: 100%; padding: 5px 4px; border-radius: 5px; font-size: 13px; text-align: left; } .c11-qh:hover { background: rgba(255, 255, 255, .12); }
.c11-qt { font-size: 12px; font-weight: 800; padding: 1px 8px; border-radius: 999px; background: rgba(255, 255, 255, .22); } .c11-qh .rf-ic { opacity: .85; }
.c11-qb { margin: 2px 4px 8px; padding: 8px 10px; border-radius: 6px; background: rgba(255, 255, 255, .14); font-size: 12.5px; }
.c11-qb p + p { margin-top: 4px; } .c11-qo { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }
.c11-qopt { padding: 4px 10px; border-radius: 999px; background: #fff; color: #23283a; font-weight: 650; font-size: 12.5px; } .c11-qopt:hover, .c11-qopt.is-chosen { background: #fff3a8; } .c11-qopt.is-chosen { box-shadow: inset 0 0 0 2px #23283a; }

/* skills tray and model tag */
.c11-tray { background: #e8ebf4; border: 1px solid #c9cfe2; border-radius: 8px; box-shadow: 0 1px 1px rgba(35, 40, 58, .12), 0 12px 22px -9px rgba(35, 40, 58, .3), inset 0 2px 0 rgba(255, 255, 255, .8); }
.c11-tray .c11-band { background: transparent; padding-bottom: 2px; } .c11-tray .c11-tape { display: none; } .c11-tcount { font-size: 12.5px; color: var(--rf-muted); }
.c11-tin { margin: 0 10px 10px; padding: 7px 9px 9px; border-radius: 6px; background: #f6f7fb; box-shadow: inset 0 2px 5px rgba(35, 40, 58, .16); }
.c11-tl { margin: 1px 0 4px; font-size: 12.5px; font-weight: 800; } .c11-grp + .c11-grp { margin-top: 7px; } .c11-tray .rf-skill-mono { min-width: 20px; height: 20px; font-size: 12px; }
.c11-chips { display: flex; flex-wrap: wrap; gap: 5px; } .c11-tray .rf-skill { background: #fff; border: 1px solid #c4cade; border-radius: 7px; padding: 2px 8px 2px 3px; font-size: 12px; gap: 5px; box-shadow: 0 1px 0 rgba(35, 40, 58, .12); }
.c11-tray .rf-skill:hover { border-color: var(--rf-accent); background: #fffdf0; } .c11-tray .rf-skill.is-available { background: transparent; border: 1.5px dashed #8e96b2; box-shadow: none; } .c11-tray .rf-skill.is-queued { border-style: solid; border-color: var(--rf-accent); }
.c11-tnote { margin-top: 8px; font-size: 12px; color: var(--rf-muted); }
.c11-model { background: #ffe9a6; border-radius: 6px 24px 24px 6px; padding: 10px 16px 10px 38px; }
.c11-hole { position: absolute; left: 15px; top: 50%; margin-top: -4px; width: 8px; height: 8px; border-radius: 50%; background: #f7f8fb; box-shadow: 0 0 0 3.5px #f0c75a, 0 0 0 4.5px rgba(35, 40, 58, .3), inset 0 1px 2px rgba(35, 40, 58, .5); pointer-events: none; }
.c11-mrow { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 9px; } .c11-mrow + .c11-mrow { margin-top: 5px; } .c11-mk { font-size: 12.5px; font-weight: 700; color: #4b4220; }
.c11-model .rf-model { background: #fff; border-color: #d9c77a; } .c11-mn { margin-top: 5px; font-size: 12.5px; line-height: 1.35; color: #4b4220; }

/* older run slip */
.c11-older { background: #f1eff7; border: 1.5px dashed #a59dc6; }
.c11-older .c11-tape { background: rgba(200, 188, 240, .85); } .c11-older .c11-band { background: transparent; padding-bottom: 0; } .c11-ostat { font-size: 12.5px; font-weight: 800; color: #a12e22; display: inline-flex; align-items: center; gap: 6px; }
.c11-ob { padding: 4px 13px 11px; } .c11-ot { font-weight: 700; font-size: 14px; line-height: 1.3; } .c11-om { font-size: 12.5px; color: var(--rf-muted); margin-top: 2px; }
.c11-oact { margin-top: 7px; color: var(--rf-accent); font-weight: 700; font-size: 12.5px; text-decoration: underline; text-underline-offset: 2px; }
.c11-flap { margin: 0 8px 9px; padding: 9px 12px 10px; background: #fff; border-radius: 4px; box-shadow: inset 0 0 0 1.5px #d9d4ee, 0 1px 2px rgba(35, 40, 58, .12); cursor: default; user-select: text; -webkit-user-select: text; }
.c11-flap p { font-size: 12.5px; line-height: 1.35; } .c11-flap p + p { margin-top: 5px; }
.c11-flap .rf-diff { margin: 6px 0 0; font-size: 12px; max-height: 100px; overflow: auto; } .c11-flap .rf-dl { grid-template-columns: 30px 14px 1fr; } .c11-flap .rf-dl code { white-space: pre-wrap; overflow-wrap: anywhere; overflow: visible; }

/* notes */
.c11-sticky { padding: 10px 11px 9px; border-radius: 2px; font-size: 12.5px; line-height: 1.35; overflow-wrap: break-word; }
.c11-kind { display: inline-flex; align-items: center; gap: 5px; margin-bottom: 4px; font-size: 12px; font-weight: 800; } .c11-src { margin-top: 5px; font-size: 12px; line-height: 1.3; color: rgba(35, 40, 58, .75); }
.c11-n-fact { background: var(--c11-mint); } .c11-n-fact .c11-kind { color: #17703f; }
.c11-n-hypothesis { background: #fbfcff; border: 2px dashed #6f93d8; padding: 8px 10px 8px; } .c11-n-hypothesis .c11-kind { color: #27489a; } .c11-n-hypothesis .c11-ed:not(.editing) { font-style: italic; }
.c11-n-rejected { background: var(--c11-blush); } .c11-n-rejected .c11-kind { color: #a12e22; } .c11-n-rejected .c11-ed:not(.editing) { text-decoration: line-through; text-decoration-thickness: 1.5px; color: #5a4a4c; }
.c11-n-preference { background: var(--c11-lilac); } .c11-n-preference .c11-kind { color: #4b3a8c; }
.c11-n-issue { background: var(--c11-lemon); padding-top: 16px; } .c11-n-issue .c11-kind { color: #7a4a00; }
.c11-n-issue::before { content: ""; position: absolute; left: 0; right: 0; top: 0; height: 7px; background: repeating-linear-gradient(135deg, #23283a 0 7px, #ffd23f 7px 14px); border-radius: 2px 2px 0 0; }
.c11-n-chat { background: #fff8c9; } .c11-n-chat .c11-kind { color: #6d5600; }
.c11-rm { position: absolute; right: 4px; top: 4px; width: 22px; height: 22px; display: grid; place-items: center; border-radius: 50%; } .c11-rm:hover { background: rgba(35, 40, 58, .14); }

/* evidence overlay */
.c11-scrim { position: absolute; inset: 0; z-index: 4400; background: rgba(35, 40, 58, .36); opacity: 0; pointer-events: none; transition: opacity .28s; } .c11-scrim.is-on { opacity: 1; pointer-events: auto; }
.c11-ev { position: absolute; z-index: 4500; display: none; background: #fff; border-radius: 6px; overflow: hidden; box-shadow: 0 4px 8px rgba(35, 40, 58, .2), 0 40px 80px -12px rgba(35, 40, 58, .6);
  transition: left .34s cubic-bezier(.2, .8, .2, 1), top .34s cubic-bezier(.2, .8, .2, 1), width .34s cubic-bezier(.2, .8, .2, 1), height .34s cubic-bezier(.2, .8, .2, 1); }
.c11-ev.is-shown { display: block; }
.c11-evin { position: absolute; inset: 0; display: grid; grid-template-columns: 270px minmax(0, 1fr); grid-template-rows: auto minmax(0, 1fr); opacity: 0; transition: opacity .2s .12s; } .c11-ev.is-open .c11-evin { opacity: 1; }
.c11-evh { grid-column: 1 / -1; background: #e8e5f6; border-bottom: 1px solid #d3cfe8; } .c11-evh1 { display: flex; align-items: center; gap: 16px; padding: 12px 20px 10px; }
.c11-evrem { display: flex; align-items: center; gap: 12px; padding: 6px 20px 7px; background: #fff3a8; border-top: 1px solid rgba(35, 40, 58, .14); font-size: 13px; line-height: 1.3; } .c11-evrem > span { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; } .c11-evrem button { flex: none; margin-left: auto; padding: 4px 12px; border-radius: 999px; background: #23283a; color: #fff; font-weight: 700; font-size: 12.5px; } .c11-evrem button:hover { background: var(--rf-accent); }
.c11-evh h2 { font-size: 18px; font-weight: 800; } .c11-evh p { font-size: 12.5px; color: var(--rf-muted); } .c11-evh .c11-verdict { margin-left: auto; font-size: 13.5px; align-items: center; } .c11-evh .c11-verdict .rf-dot { margin-top: 0; }
.c11-xb { display: inline-flex; align-items: center; gap: 7px; padding: 7px 13px; border-radius: 7px; background: #23283a; color: #fff; font-weight: 700; font-size: 13px; } .c11-xb:hover { background: var(--rf-accent); }
.c11-evl { padding: 16px 14px; background: #f4f5fa; border-right: 1px solid var(--rf-line); overflow: auto; }
.c11-evl h3 { font-size: 14px; font-weight: 800; } .c11-evl .lh { margin: 3px 0 10px; font-size: 12.5px; color: var(--rf-muted); }
.c11-evi { display: grid; grid-template-columns: 22px 1fr; gap: 9px; width: 100%; padding: 8px 9px; margin-bottom: 4px; border-radius: 7px; border: 1.5px solid transparent; font-size: 13px; line-height: 1.3; font-weight: 600; text-align: left; align-items: start; }
.c11-evi:hover { background: #fff; } .c11-evi.is-on { background: #fff; border-color: var(--rf-accent); box-shadow: 0 2px 8px -3px rgba(43, 68, 217, .5); } .c11-evi small { display: block; margin-top: 2px; font-size: 12px; font-weight: 500; color: var(--rf-muted); }
.c11-evall { margin-top: 6px; padding: 5px 4px; color: var(--rf-accent); font-weight: 700; font-size: 12.5px; text-decoration: underline; text-underline-offset: 2px; }
.c11-evm { padding: 14px 24px 26px; overflow: auto; min-width: 0; }
.c11-tabs { display: flex; gap: 4px; border-bottom: 2px solid var(--rf-line); margin-bottom: 14px; } .c11-tabs button { padding: 7px 15px; font-weight: 700; color: var(--rf-muted); border-radius: 7px 7px 0 0; }
.c11-tabs button[aria-selected="true"] { background: #23283a; color: #fff; } .c11-tabs button:hover:not([aria-selected="true"]) { background: var(--rf-wash); }
.c11-lead2 { font-size: 17px; font-weight: 800; line-height: 1.3; margin-bottom: 8px; max-width: 62ch; } .c11-ns { font-size: 12.5px; color: var(--rf-muted); margin: 8px 0; max-width: 70ch; }
.c11-cmp { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin: 8px 0 12px; max-width: 720px; } .c11-cmp div { padding: 8px 12px; border-radius: 7px; background: var(--rf-wash); font-size: 13px; } .c11-cmp b { display: block; font-size: 12px; color: var(--rf-muted); }
.c11-two { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 26px; } .c11-two h3 { font-size: 13.5px; font-weight: 800; margin: 14px 0 4px; } .c11-two > div { min-width: 0; } .c11-two code { overflow-wrap: anywhere; } .c11-two h3:first-child { margin-top: 0; } .c11-two p { margin: 0 0 6px; font-size: 13.5px; max-width: 62ch; }
.c11-ba { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; } .c11-ba > div { padding: 10px 12px; border-radius: 8px; border: 1.5px solid var(--rf-line); font-size: 13px; } .c11-ba b { display: block; margin-bottom: 3px; }
.c11-ba .bad { background: #fdf0ee; border-color: #e6aaa2; } .c11-ba .good { background: #edf8f1; border-color: #9fd2b1; }
.c11-evm .rf-test.is-dim, .c11-evm .rf-hunk.is-dim { opacity: .45; }
.c11-evm .rf-diff-status, .c11-evm .rf-diff-partial, .c11-evm .rf-tag, .c11-evm .rf-skill-mono, .c11-evm .rf-diff-head code, .c11-evm .rf-diff-planned code, .c11-evm .rf-test-n { font-size: 12px; } .c11-evm .rf-test.is-hl { background: #fff7cc; box-shadow: inset 3px 0 0 #e0a100; padding-left: 6px; }

/* chat sticky and dock */
.c11-chat { position: absolute; right: 10px; bottom: 12px; z-index: 4300; }
.c11-chat.is-placed { right: auto; bottom: auto; }
.c11-ctab { display: inline-flex; align-items: center; gap: 8px; padding: 9px 15px 9px 13px; background: var(--c11-lemon); font-weight: 800; border-radius: 3px 3px 3px 16px; transform: rotate(-1.6deg); box-shadow: 0 1px 2px rgba(35, 40, 58, .2), 0 10px 20px -8px rgba(35, 40, 58, .4); }
.c11-ctab:hover { transform: rotate(0deg) translateY(-2px); } .c11-ctab i { font-style: normal; min-width: 22px; padding: 0 6px; border-radius: 999px; background: #23283a; color: #fff; font-size: 12px; text-align: center; }
.c11-cpanel { display: none; flex-direction: column; width: 340px; height: 280px; background: #fffbe0; border-radius: 3px 3px 3px 18px; overflow: hidden; box-shadow: 0 3px 5px rgba(35, 40, 58, .2), 0 28px 50px -12px rgba(35, 40, 58, .55); transition: opacity .15s; }
.c11-chat.is-open .c11-cpanel { display: flex; } .c11-chat.is-open .c11-ctab { display: none; } .c11-chat.is-dragging .c11-cpanel { opacity: .4; }
.c11-ch { display: flex; align-items: center; gap: 8px; padding: 9px 12px; background: var(--c11-lemon); cursor: grab; user-select: none; -webkit-user-select: none; touch-action: none; } .c11-chat.is-moving .c11-ch { cursor: grabbing; } .c11-ch .c11-grip { opacity: .55; } .c11-ch b { flex: 1; font-size: 14px; } .c11-ch button { width: 26px; height: 26px; display: grid; place-items: center; border-radius: 50%; } .c11-ch button:hover { background: rgba(35, 40, 58, .12); }
.c11-chint { padding: 6px 12px; font-size: 12.5px; color: var(--rf-muted); border-bottom: 1px dashed #e0d58a; user-select: none; -webkit-user-select: none; }
.c11-thread { flex: 1; min-height: 0; overflow: auto; padding: 10px 12px; display: grid; gap: 9px; align-content: start; }
.c11-msg { padding: 6px 8px 7px; border-radius: 7px; background: #fff; box-shadow: 0 1px 2px rgba(35, 40, 58, .14); cursor: grab; user-select: none; } .c11-msg.from-you { background: #e4eaff; }
.c11-mh { display: flex; align-items: center; gap: 6px; font-size: 12px; color: var(--rf-muted); } .c11-mh b { color: var(--rf-fg); } .c11-mh time { margin-right: auto; } .c11-mh .rf-ic { opacity: .6; }
.c11-pinb { width: 24px; height: 24px; display: grid; place-items: center; border-radius: 6px; } .c11-pinb:hover { background: var(--c11-lemon); } .c11-msg p { margin-top: 2px; font-size: 13px; line-height: 1.38; }
.c11-cpanel .rf-chatform { padding: 8px 10px 10px; border-top: 1px dashed #e0d58a; } .c11-cpanel .rf-sendbtn { width: 36px; }
.c11-ghost { position: absolute; z-index: 4800; width: 200px; padding: 9px 11px; background: #fff8c9; font-size: 12.5px; line-height: 1.35; border-radius: 2px; transform: rotate(2deg); pointer-events: none; box-shadow: 0 20px 34px -8px rgba(35, 40, 58, .5); }

/* compact arrangement (set by the layout, not by width alone) */
.c11-narrow .c11-hintbar, .c11-narrow .c11-brand span, .c11-narrow .c11-mn { display: none; } .c11-narrow .c11-key { flex: 0 1 auto; }
.c11-narrow .c11-helpb { display: inline-flex; } .c11-narrow .c11-ctab { display: none; } .c11-narrow .c11-tb.c11-bchat { display: inline-flex; }
.c11-narrow .c11-whyb { display: inline-flex; } .c11-narrow .c11-why { display: none; } .c11-narrow .c11-dec.why-open .c11-why { display: block; } .c11-narrow .c11-due { display: none; } .c11-narrow .c11-dec.why-open .c11-due { display: block; flex-basis: 100%; }
.c11-narrow .c11-fitb span { display: none; } .c11-narrow .c11-fitb { padding: 0 9px; }
@media (prefers-reduced-motion: reduce) { .c11-card.is-ping, .c11-card.is-pop { animation: none; } }
`,
  mount: function (root, ctx) {
    var esc = ctx.esc, ui = ctx.ui, icon = ctx.icon, doc = ctx.doc;
    var reduce = false; try { reduce = !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches); } catch (e) { /* ignore */ }

    /* ---------- UI-only copy and tables ---------- */
    var ROT = { goal: -1.5, request: 0.9, constraints: -0.8, conventions: 1.2, done: -0.3, run: 0.3, tray: -0.3, model: 1.4, older: -1.2, evidence: 0.5, decision: 0.4, n1: -2, n2: 1.4, n3: -0.8, n4: 1.8, n5: -1.3, n6: 0.9 };
    var TONE = { goal: '#fff3a8', request: '#cfe6ff', constraints: '#ffd9d6', conventions: '#e5dcff' };
    var TAPEC = { goal: 'rgba(255,224,120,.85)', request: 'rgba(160,205,250,.85)', constraints: 'rgba(250,170,165,.8)', conventions: 'rgba(200,185,245,.85)', done: 'rgba(170,230,190,.85)', run: 'rgba(160,205,250,.85)', evidence: 'rgba(205,195,240,.85)' };
    var ZB = { goal: 10, request: 10, constraints: 11, conventions: 11, done: 14, run: 20, tray: 22, model: 24, older: 22, evidence: 20, decision: 30 };
    var KIND = { fact: 'Fact', hypothesis: 'Hypothesis', rejected: 'Rejected approach', preference: 'Preference', issue: 'Known issue', chat: 'From chat' };
    var QSHORT = { 'resume-41': 'Run #41: park, resume or discard?', 'save-note': 'Save the seat-lock note?' };
    var EVROW = ['checks', 'proof', 'diff', 'review'], EVTAB = ['checks', 'proof', 'diff', 'proof'];
    var FOCUSMAP = [
      { tests: ['test_rebook_no_next_sailing'], hunks: ['rebook-1', 'trebook-1'] },
      { tests: ['test_rebook_when_next_sailing_full', 'test_waitlist_orders_by_join_time', 'test_waitlist_leave_returns_next_in_line'], hunks: ['rebook-2', 'waitlist-1', 'waitlist-2', 'trebook-1', 'twait-1'] },
      { tests: ['test_fares_stay_in_minor_units'], hunks: ['rebook-2'] },
      { tests: null, hunks: null }
    ];
    function svg(inner, s) { return '<svg viewBox="0 0 24 24" width="' + (s || 20) + '" height="' + (s || 20) + '" aria-hidden="true">' + inner + '</svg>'; }
    var MARKS = {
      tick: '<circle cx="12" cy="12" r="10.5" fill="#1c8650"/><path d="M7 12.5l3.6 3.6L17.2 9" fill="none" stroke="#fff" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>',
      half: '<circle cx="12" cy="12" r="9.5" fill="#fff" stroke="#c98200" stroke-width="2.2"/><path d="M12 2.5a9.5 9.5 0 010 19z" fill="#e8a317"/>',
      ring: '<circle cx="12" cy="12" r="9.5" fill="#fff" stroke="#c98200" stroke-width="2.4"/>',
      no: '<circle cx="12" cy="12" r="9.5" fill="#fff" stroke="#8a91aa" stroke-width="2" stroke-dasharray="3.2 3.2"/>',
      wait: '<circle cx="12" cy="12" r="9.5" fill="#fff" stroke="#2b44d9" stroke-width="2.4"/><circle cx="12" cy="12" r="3.8" fill="#2b44d9"/>',
      replan: '<path d="M12 2.8L22 20.5H2z" fill="#fff" stroke="#c98200" stroke-width="2.2" stroke-linejoin="round"/><path d="M12 9.5v5M12 17.4v.1" stroke="#c98200" stroke-width="2.2" stroke-linecap="round"/>'
    };
    function mark(s, n) { return svg(MARKS[s] || MARKS.no, n); }

    /* ---------- state ---------- */
    var pan = { x: 0, y: 0 }, zoom = 1, overviewBack = null;
    var pos = {}, moved = {}, orig = {}, drafts = {}, cards = {}, zTop = 40, lines = [];
    var whyOpen = false, evOpen = false, evTab = 'checks', evFocus = null, openQ = null, olderOpen = false, chatOpen = false;
    var editing = null, hot = null, hotRow = null, drag = null, lastTap = { el: null, t: 0 };
    var userNotes = [], userSeq = 0, doneSt = [], tweenToken = 0, lastW = 0, lastH = 0, moreHtml = '', lastThreadSig = '', lastScenario = null, qAll, cpos = null, cdrag = null, helpOpen = false, moreEl = null;

    root.innerHTML = '<div class="c11-board" tabindex="-1"><div class="c11-world"><svg class="c11-svg c11-lines"></svg><svg class="c11-svg c11-dots"></svg></div></div>' +
      '<div class="c11-bar"></div><div class="c11-helpbox" role="note" hidden><p><b>Drag</b> a card to move it. <b>Drag the background</b> to pan. <b>Double-click</b> text to edit it. <b>Ctrl and scroll</b> to zoom.</p><p>Simulated: nothing is saved. Tidy puts every card back.</p></div><div class="c11-scrim" data-c11="close-ev"></div>' +
      '<section class="c11-ev" data-rf="evidence-view" role="dialog" aria-modal="true" aria-label="Evidence"><div class="c11-evin"></div></section><div class="c11-chat"></div>';
    var board = root.querySelector('.c11-board'), world = root.querySelector('.c11-world'), linesSvg = root.querySelector('.c11-lines'), dotsSvg = root.querySelector('.c11-dots');
    var bar = root.querySelector('.c11-bar'), helpBox = root.querySelector('.c11-helpbox'), scrim = root.querySelector('.c11-scrim'), ev = root.querySelector('.c11-ev'), evin = root.querySelector('.c11-evin'), chat = root.querySelector('.c11-chat');

    /* ---------- card factory ---------- */
    function ed(key, text, tag, cls) {
      orig[key] = text;
      return '<' + (tag || 'p') + ' class="c11-ed ' + (cls || '') + '" data-ed="' + key + '" title="Double-click to edit">' + esc(drafts[key] !== undefined ? drafts[key] : text) + '</' + (tag || 'p') + '>';
    }
    function band(title, extra) { return '<header class="c11-band"><h3>' + esc(title) + '</h3>' + (extra || '') + '</header>'; }
    var DRAFTF = '<footer class="c11-draft"><span>Draft, not saved</span><button type="button" data-c11="revert">Revert</button></footer>';
    function makeCard(id, cls, html, label, opt) {
      opt = opt || {};
      var el = doc.createElement('section');
      el.className = 'c11-card ' + cls; el.setAttribute('data-id', id); el.tabIndex = 0; el.setAttribute('role', 'group');
      el.setAttribute('aria-label', label + '. Drag to move' + (opt.editable ? ', press Enter to edit' : '') + '.');
      el.style.setProperty('--rot', (ROT[id] !== undefined ? ROT[id] : (opt.rot || 0)) + 'deg');
      el.style.setProperty('--tape', ((id.length * 7) % 5 - 2) + 'deg');
      if (TONE[id]) el.style.setProperty('--tone', TONE[id]);
      if (TAPEC[id]) el.style.setProperty('--tapec', TAPEC[id]);
      el.style.zIndex = opt.z || ZB[id] || 12;
      el.innerHTML = html;
      world.appendChild(el); cards[id] = el;
      return el;
    }
    var v0 = ctx.view(), B = v0.brief;
    function list(id, arr) { return '<ul class="c11-bl">' + arr.map(function (t, i) { return ed(id + ':' + i, t, 'li'); }).join('') + '</ul>'; }
    makeCard('goal', 'c11-bc', '<i class="c11-tape"></i>' + band('Goal') + '<div class="c11-bd">' + ed('goal:0', B.goal, 'p', 'c11-lead') + '</div>' + DRAFTF, 'Goal card', { editable: true });
    makeCard('request', 'c11-bc', '<i class="c11-tape"></i>' + band('Request') + '<div class="c11-bd">' + ed('request:0', B.request, 'p') + '</div>' + DRAFTF, 'Request card', { editable: true });
    makeCard('constraints', 'c11-bc', '<i class="c11-tape"></i>' + band('Constraints') + '<div class="c11-bd">' + list('constraints', B.constraints) + '</div>' + DRAFTF, 'Constraints card', { editable: true });
    makeCard('conventions', 'c11-bc', '<i class="c11-tape"></i>' + band('Conventions') + '<div class="c11-bd">' + list('conventions', B.conventions) + '</div>' + DRAFTF, 'Conventions card', { editable: true });
    makeCard('done', 'c11-done', '<i class="c11-tape"></i>' + band('Definition of done', '<span class="c11-prog"></span>') + '<ol class="c11-rows">' + B.done.map(function (t, i) {
      return '<li class="c11-row" data-i="' + i + '" data-state="no"><span class="c11-mark"></span><div class="c11-rt">' + ed('done:' + i, t, 'p') + '<p class="c11-st"><span class="c11-stt"></span> <button type="button" class="c11-see" data-c11="see" data-i="' + i + '">See evidence</button></p></div></li>';
    }).join('') + '<li class="c11-row c11-gate" data-i="g" data-state="wait"><span class="c11-mark"></span><div class="c11-rt"><p class="c11-gl">Your call</p><p class="c11-st"><span class="c11-stt"></span> <button type="button" class="c11-see" data-c11="to-dec">Jump to it</button></p></div></li></ol>' + DRAFTF, 'Definition of done card', { editable: true });
    makeCard('run', 'c11-run', '', 'Active run card');
    makeCard('tray', 'c11-tray', '', 'Skills tray');
    makeCard('model', 'c11-model', '', 'Model tag');
    makeCard('older', 'c11-older', '', 'Earlier run slip');
    makeCard('evidence', 'c11-evc', '', 'Evidence card');
    makeCard('decision', 'c11-dec', '', 'Decision card');
    var NOTE_IDS = [];
    function stickyHtml(n, user) {
      orig[n.id + ':0'] = n.text;
      return '<i class="c11-tape" style="--tapec:rgba(255,255,255,.55);width:54px;margin-left:-27px"></i>' + (user ? '<button type="button" class="c11-rm" data-c11="rm-note" data-id="' + n.id + '" aria-label="Remove this sticky">' + icon('x', 12) + '</button>' : '') +
        '<span class="c11-kind">' + (n.kind === 'hypothesis' ? icon('info', 13) : (n.kind === 'issue' ? icon('alert', 13) : (n.kind === 'rejected' ? icon('x', 13) : (n.kind === 'fact' ? icon('check', 13) : (n.kind === 'chat' ? icon('chat', 13) : icon('pin', 13)))))) + KIND[n.kind] + '</span>' +
        ed(n.id + ':0', n.text, 'p') + '<p class="c11-src">' + esc(n.source) + '</p>' + DRAFTF;
    }
    v0.notes.forEach(function (n, i) { var id = 'n' + (i + 1); NOTE_IDS.push(id); makeCard(id, 'c11-sticky c11-n-' + n.kind, stickyHtml({ id: id, kind: n.kind, text: n.text, source: n.source }), KIND[n.kind] + ' note', { editable: true, z: 12 + i }); });

    /* ---------- derived done-item state (what proves each item, per scenario and answer) ---------- */
    function T(s, t, sh) { return { s: s, t: t, sh: sh || t }; }
    function doneStates(v) {
      var sc = v.scenario, d = v.decision, a = d.answered, out;
      if (sc === 'ready') out = [T('tick', 'Proven by the no-next-sailing test. 52 of 52 pass.', 'Proven. 52 of 52 checks pass.'), T('tick', 'Proven: fails on main, passes on the candidate.', 'Proven: fails on main, passes.'), T('tick', 'Proven: the fare check passes, cents stay integers.', 'Proven: fare check passes.'), T('tick', 'Checks pass. Review passed, with one caveat.', 'Proven. Review passed, 1 caveat.')];
      else if (sc === 'running') out = [T('ring', 'Written in rebook.py. Checks have not run yet.', 'Written. Checks not run yet.'), T('half', 'Half proven: fails on main, no "after" yet.', 'Half proven: fails on main.'), T('ring', 'Written in rebook.py. Checks have not run yet.', 'Written. Checks not run yet.'), T('no', 'Not yet: checks run at step 5, review at step 6.', 'Not yet: checks at step 5.')];
      else out = [T('ring', 'Written, unproven. The checks never finished.', 'Written. Checks never finished.'), T('half', 'Half proven: fails on main, "after" never recorded.', 'Half proven: fails on main.'), T('ring', 'Written, unproven. The checks never finished.', 'Written. Checks never finished.'), T('no', 'Not yet: checks stopped at step 5, no review.', 'Not yet: no checks, no review.')];
      var gate = T('wait', 'Waiting for you. ' + d.due + '.', 'Waiting for you.');
      if (a) {
        var k = d.id + ':' + a;
        var G = { 'confirm-waitlist:waitlist': ['tick', 'You confirmed the waitlist. The run continues.'], 'confirm-waitlist:refund': ['replan', 'Refund chosen (simulated). Step 4 re-plans.'], 'confirm-waitlist:ask': ['ring', 'Asked again at review (simulated).'],
          'resume-or-restart:resume': ['ring', 'Resume from step 5 (simulated).'], 'resume-or-restart:restart': ['no', 'Start again from the plan (simulated).'], 'resume-or-restart:discard': ['no', 'Run discarded (simulated).'],
          'accept-candidate:accept': ['tick', 'Accepted into main (simulated). Nothing merged.'], 'accept-candidate:changes': ['ring', 'Changes requested (simulated).'], 'accept-candidate:reject': ['no', 'Rejected (simulated). Nothing merged.'] }[k];
        gate = G ? T(G[0], G[1]) : T('tick', d.answeredOption.consequence);
        if (k === 'confirm-waitlist:refund') out[1] = T('replan', 'Would be re-planned (simulated): refund.');
        if (k === 'resume-or-restart:restart') for (var i = 0; i < 3; i++) out[i] = T('no', 'Reset by the restart (simulated).');
        if (k === 'resume-or-restart:discard' || k === 'accept-candidate:reject') for (var j = 0; j < 4; j++) out[j] = T('no', k.indexOf('discard') > 0 ? 'Discarded (simulated).' : 'Candidate rejected (simulated).');
        if (k === 'resume-or-restart:resume') out[3] = T('ring', 'Checks re-run from step 5 (simulated).');
        if (k === 'accept-candidate:changes') out[3] = T('ring', 'Changes requested (simulated).');
      }
      out.push(gate);
      return out;
    }

    /* ---------- render: dynamic cards ---------- */
    function renderRun(v) {
      var r = v.run, el = cards.run;
      el.setAttribute('data-tone', v.tone);
      var stepTxt = (v.scenario === 'interrupted' ? 'Stopped at step ' : 'Step ') + r.stepNo + ' of 7: ' + r.step.short;
      var clkL = v.scenario === 'running' ? 'elapsed, counting' : (v.scenario === 'interrupted' ? 'elapsed, stopped' : 'total elapsed');
      var na = v.metrics.filter(function (m) { return m.key === 'tokens' || m.key === 'cost' || m.key === 'coverage'; });
      el.innerHTML = '<i class="c11-tape" style="--tapec:' + TAPEC.run + '"></i>' + band('Active run ' + r.num, ui.statusChip(v)) +
        '<div class="c11-rb"><h4 class="c11-rtitle">' + esc(r.title) + '</h4>' +
        '<div class="c11-clockrow"><span class="c11-clock">' + ui.elapsed(v) + '</span><span class="c11-clk-l">' + clkL + '</span><span class="c11-step" data-rf="step">' + esc(stepTxt) + '</span></div>' +
        '<ol class="c11-stepper" aria-label="Seven steps">' + v.steps.map(function (s) {
          return '<li class="s-' + s.state + '" title="' + esc(s.n + '. ' + s.label + '. ' + s.note) + '"><span class="c11-sn">' + (s.state === 'done' ? icon('check', 13) : (s.state === 'stopped' ? icon('x', 13) : s.n)) + '</span></li>';
        }).join('') + '</ol>' +
        '<p class="c11-last"><b>Last recorded ' + esc(r.lastRecorded.at) + '.</b> ' + (v.scenario === 'interrupted' ? esc(r.sentence.replace(/^[^.]*\.\s*/, '')) + ' ' : '') + esc(r.lastRecorded.text) + '</p>' +
        '<div class="c11-nas">' + na.map(function (m) { return '<span class="i" title="' + esc(m.reason) + '">' + esc(m.label.replace('Tokens used', 'Tokens').replace('Estimated cost', 'Cost').replace('Test coverage', 'Coverage')) + ' ' + ui.metricValue(m) + '</span>'; }).join('') + '</div>' +
        '<p class="c11-nac">Not reported by this runner. No coverage tool is set up.</p></div>';
    }
    function evRows(v) {
      var e = v.evidence, c = e.checks.candidate, d = v.diff, sc = v.scenario;
      return [
        { k: 'checks', l: 'Checks', s: c.status === 'pass' ? 'tick' : (c.status === 'not_run' ? 'no' : 'ring'), t: c.status === 'pass' ? '52 of 52 pass' : (c.status === 'not_run' ? 'Never finished' : 'Not run yet'), sub: 'On main: ' + e.checks.base.passed + ' of ' + e.checks.base.total + ' pass' },
        { k: 'proof', l: 'Proof of fix', s: e.proof.status === 'demonstrated' ? 'tick' : 'half', t: e.proof.statusLabel, sub: e.proof.status === 'demonstrated' ? 'Fails on main, passes here' : 'Fails on main. The "after" is not recorded.' },
        { k: 'diff', l: 'Diff', s: sc === 'ready' ? 'tick' : 'ring', t: d.totals.files + ' of 6 files' + (sc === 'running' ? ', partial' : (sc === 'interrupted' ? ', unverified' : '')), sub: RF.fmt.signed(d.totals.add, d.totals.del) + ' lines' },
        { k: 'review', l: 'Review', s: e.review.status === 'pass_caveat' ? 'tick' : 'no', t: e.review.statusLabel, sub: e.review.status === 'pass_caveat' ? 'One caveat: order resets on restart' : 'By ' + e.review.reviewer + ' at step 6' }
      ];
    }
    function renderEvCard(v) {
      var e = v.evidence;
      cards.evidence.innerHTML = '<i class="c11-tape" style="--tapec:' + TAPEC.evidence + '"></i>' + band('Results and evidence', '<button type="button" class="c11-open" data-rf-open="evidence" data-c11="open-ev">' + icon('expand', 14) + ' Open evidence</button>') +
        '<div class="c11-eb"><p class="c11-verdict">' + ui.dot(e.verdict.tone === 'ok' ? 'ok' : (e.verdict.tone === 'stop' ? 'stop' : 'live')) + '<span>' + esc(e.verdict.text) + '</span></p><div class="c11-evrows">' +
        evRows(v).map(function (r) { return '<div class="c11-evr" data-ev-row="' + r.k + '" title="' + esc(r.sub) + '"><span>' + mark(r.s, 15) + '</span><span class="k">' + r.l + '</span><span>' + esc(r.t) + '</span></div>'; }).join('') + '</div></div>';
    }
    function chip(s) { return ui.skillChip(s).replace('<button ', '<button title="' + esc(s.name) + '" '); }
    function renderTray(v) {
      var SK = ['minimal-diff', 'test-first', 'docs-sync', 'minor-units', 'no-side-effects', 'release-note', 'query-budget', 'type-hints'], byLen = function (a, b) { return SK.indexOf(a.id) - SK.indexOf(b.id); }, ap = v.skills.filter(function (s) { return s.applied; }).sort(byLen), av = v.skills.filter(function (s) { return !s.applied; }).sort(byLen);
      cards.tray.innerHTML = band('Skills tray', '<span class="c11-tcount">' + ap.length + ' applied, ' + av.length + ' available</span>') +
        '<div class="c11-tin"><div class="c11-grp"><p class="c11-tl">Applied to run ' + esc(v.run.num) + '</p><div class="c11-chips">' + ap.map(chip).join('') + '</div></div>' +
        '<div class="c11-grp is-av"><p class="c11-tl">Available, not applied</p><div class="c11-chips">' + av.map(chip).join('') + '</div></div></div>';
    }
    function renderModel(v) {
      var m = v.models;
      cards.model.innerHTML = '<span class="c11-hole"></span><div class="c11-mrow"><span class="c11-mk">Run ' + esc(v.run.num) + '</span>' + ui.modelChip(v) + '</div>' +
        '<div class="c11-mrow"><span class="c11-mk">Reviews</span><b>' + esc(m.reviewer.name) + '</b><span class="c11-mk">always a different model</span></div><p class="c11-mn">' + (m.changed ? esc(m.note) : 'Changes apply from the next run.') + '</p>';
    }
    function renderOlder(v) {
      var o = v.older;
      cards.older.innerHTML = '<i class="c11-tape"></i>' + band('Earlier run ' + o.num, '<span class="c11-ostat">' + ui.dot('stop') + esc(o.statusLabel) + '</span>') +
        '<div class="c11-ob"><p class="c11-ot">' + esc(o.title) + '</p><p class="c11-om">Stopped ' + esc(o.stoppedAgo) + ' at step ' + o.stepNo + ' of 7. ' + esc(o.elapsedText) + ' elapsed.</p>' +
        '<button type="button" class="c11-oact" data-c11="older" aria-expanded="' + olderOpen + '">' + (olderOpen ? 'Put it back' : 'Pull it out') + '</button></div>' +
        (olderOpen ? '<div class="c11-flap" role="region" aria-label="Earlier run details"><p><b>Why it stopped.</b> ' + esc(o.cause) + '</p><p><b>Last recorded.</b> ' + esc(o.lastRecorded) + '</p><p><b>Written by ' + esc(o.model.name) + ':</b> half a change to ' + esc(o.diff.path) + ' (' + RF.fmt.signed(o.diff.add, o.diff.del) + '). ' + esc(o.evidence) + '</p>' +
          '<div class="rf-diff" tabindex="0" aria-label="Half-written change, scrolls">' + o.diff.lines.map(function (l) { return '<div class="rf-dl ' + (l[0] === '+' ? 'add' : (l[0] === '-' ? 'del' : 'ctx')) + '"><i></i><b>' + (l[0] === ' ' ? '' : l[0]) + '</b><code>' + esc(l[1]) + '</code></div>'; }).join('') + '</div></div>' : '');
    }
    function caveatOf(d) { var c = (d.checklist || []).filter(function (x) { return /review/i.test(x.label); })[0]; return c ? c.detail : ''; }
    function renderDecision(v) {
      var d = v.decision, q = v.decisions.slice(1), cav = d.answered ? '' : caveatOf(d), qShown = qAll === undefined ? isWide() : qAll;
      var tag = d.answered ? 'Answered' : (d.priority === 'now' ? 'Needs you now' : 'Needs you soon');
      cards.decision.innerHTML = '<i class="c11-tape"></i><div class="c11-dh"><span class="c11-tag">' + (d.answered ? icon('check', 13) : icon('decision', 13)) + tag + '</span>' + (d.answered ? '' : '<span class="c11-due">' + (d.blocking ? 'Blocking: ' : 'Not blocking: ') + esc(d.due) + '</span>') + '<button type="button" class="c11-whyb" data-c11="why" aria-expanded="' + whyOpen + '">Why?</button></div>' +
        '<div data-rf="decision"><p class="c11-q">' + esc(d.question) + '</p><p class="c11-why">' + esc(d.why) + '</p>' +
        (cav ? '<p class="c11-cav"><b>Review caveat:</b> ' + esc(cav.replace(/^Passed\. One caveat: /, '')) + '</p>' : '') + ui.options(d) +
        '</div>' +
        '<div class="c11-queue"><button type="button" class="c11-qtog" data-c11="qall" aria-expanded="' + qShown + '"><span>Also waiting: ' + q.filter(function (x) { return x.pending; }).length + ' of ' + q.length + '</span>' + icon(qShown ? 'chevron-up' : 'chevron-down', 14) + '</button>' + (!qShown ? '' : q.map(function (x) {
          var isOpen = openQ === x.id;
          return '<div class="c11-qi"><button type="button" class="c11-qh" data-c11="q" data-q="' + esc(x.id) + '" aria-expanded="' + isOpen + '"><span class="c11-qt">' + (x.answered ? 'Answered' : 'Later') + '</span><span>' + esc(QSHORT[x.id] || x.question) + '</span>' + icon(isOpen ? 'chevron-up' : 'chevron-down', 14) + '</button>' +
            (isOpen ? '<div class="c11-qb"><p><b>' + esc(x.question) + '</b></p><p>' + esc(x.why) + '</p>' + (x.answered ? '<p>' + esc(x.answeredOption.consequence) + ' <button type="button" class="rf-linkbtn" data-act="unanswer" data-decision="' + esc(x.id) + '">Undo</button></p>' :
              '<div class="c11-qo">' + x.options.map(function (o) { return '<button type="button" class="c11-qopt" data-act="answer" data-decision="' + esc(x.id) + '" data-option="' + esc(o.id) + '" title="' + esc(o.hint) + '">' + esc(o.label) + '</button>'; }).join('') + '</div>') + '</div>' : '') + '</div>';
        }).join('')) + '</div>';
    }
    function renderDone(v) {
      doneSt = doneStates(v);
      var rows = cards.done.querySelectorAll('.c11-row'), proven = 0;
      for (var i = 0; i < rows.length; i++) {
        var s = doneSt[i]; rows[i].setAttribute('data-state', s.s);
        rows[i].querySelector('.c11-mark').innerHTML = mark(s.s, 21); rows[i].querySelector('.c11-stt').textContent = s.sh; rows[i].querySelector('.c11-st').title = s.t;
        if (i < 4 && s.s === 'tick') proven++;
      }
      cards.done.querySelector('.c11-prog').textContent = proven + ' of 4 proven';
    }
    var LINEKEY = { tick: ['#1c8650', 2.8, ''], half: ['#c98200', 2.6, '7 4'], ring: ['#c98200', 2.4, '1 5.5'], no: ['#9199b3', 2.2, '1 6.5'] };
    function sample(k) { var m = LINEKEY[k]; return '<svg viewBox="0 0 24 10" aria-hidden="true"><path d="M1.5 5H22.5" fill="none" stroke="' + m[0] + '" stroke-width="' + m[1] + '" stroke-linecap="round"' + (m[2] ? ' stroke-dasharray="' + m[2] + '"' : '') + '/></svg>'; }
    var KEYHTML = '<b>Lines:</b><span>' + sample('tick') + '<em>proven</em></span><span>' + sample('half') + '<em>half</em></span><span>' + sample('ring') + '<em>open</em></span><span>' + sample('no') + '<em>not yet</em></span>';
    var KEYTIP = 'Colored lines run from each done-item to the evidence row that proves it. Green solid: proven. Amber dashed: half proven. Amber dotted: written, not proven yet. Grey dotted: not yet. Point at a card or line to read how it connects.';
    function renderBar() {
      var v = ctx.view(), n = Object.keys(drafts).length;
      bar.innerHTML = '<div class="c11-brand">RockFlow <span>' + esc(v.project.name) + ', main ' + esc(v.project.baseCommit) + '</span></div>' +
        '<div class="c11-key" role="group" aria-label="Line key" title="' + esc(KEYTIP) + '">' + KEYHTML + '</div>' +
        '<button type="button" class="c11-tb c11-helpb" data-c11="help" aria-expanded="' + helpOpen + '" aria-label="How the canvas works" title="How the canvas works">' + icon('info', 15) + '</button>' +
        '<div class="c11-hintbar">Drag cards, drag the background to pan, double-click text to edit.</div><div class="c11-more"></div>' +
        '<div class="c11-tools">' + (n ? '<span class="c11-drafts">' + n + (n === 1 ? ' edit' : ' edits') + ', draft only<button type="button" data-c11="revert-all">Revert all</button></span>' : '') +
        '<button type="button" class="c11-tb c11-bchat" data-c11="chat-toggle" aria-pressed="' + chatOpen + '" title="Chat, closed until you need it">' + icon('chat', 14) + ' Chat <i>' + v.chat.messages.length + '</i></button>' +
        '<button type="button" class="c11-tb" data-c11="tidy" title="Put every card back where it started (T)">' + icon('grid', 14) + ' Tidy</button>' +
        '<span class="c11-zoom"><button type="button" data-c11="zoom-out" aria-label="Zoom out">' + icon('minus', 14) + '</button><output class="c11-zl">' + Math.round(zoom * 100) + '%</output><button type="button" data-c11="zoom-in" aria-label="Zoom in">' + icon('plus', 14) + '</button></span>' +
        '<button type="button" class="c11-tb c11-fitb" data-c11="fit"></button></div>';
      moreEl = bar.querySelector('.c11-more'); moreHtml = ''; syncFit(); updateMore(); fitKey();
    }
    /* When drafts, the more pill and the tools crowd the bar, the key keeps its line samples and drops the words (the tooltip still explains them). */
    function fitKey() {
      var k = bar.querySelector('.c11-key'); if (!k) return;
      bar.classList.remove('is-tight'); if (k.scrollWidth > k.clientWidth + 1) bar.classList.add('is-tight');
    }
    function syncFit() {
      var b = bar.querySelector('.c11-fitb'); if (!b) return;
      var back = !!overviewBack, t = back ? 'Reading size' : 'Overview';
      b.innerHTML = icon(back ? 'collapse' : 'expand', 14) + ' <span>' + t + '</span>'; b.setAttribute('aria-label', t); b.setAttribute('aria-pressed', back);
      b.title = back ? 'Go back to the zoom you were reading at' : 'Zoom out to see every card. Text gets small, so this is for orientation. Press again to return.';
    }

    /* chat dock */
    function renderChat(v) {
      var msgs = v.chat.messages;
      if (!chat.firstChild) {
        chat.innerHTML = '<button type="button" class="c11-ctab" data-c11="chat-open" aria-label="Open chat">' + icon('chat', 15) + ' Chat <i></i></button>' +
          '<section class="c11-cpanel" aria-label="Chat"><header class="c11-ch" title="Drag this bar to move the chat">' + icon('chat', 15) + '<b>Chat</b><span class="c11-grip" aria-hidden="true">' + icon('grip', 15) + '</span><button type="button" data-c11="chat-close" aria-label="Close chat">' + icon('x', 14) + '</button></header>' +
          '<p class="c11-chint">Drag a message out to pin it. Local only.</p><div class="c11-thread" data-rf="chat-thread"></div>' + ui.chatForm('Ask RockFlow about this run') + '</section>';
      }
      chat.querySelector('.c11-ctab i').textContent = msgs.length;
      var sig = msgs.length + ':' + msgs[msgs.length - 1].text, th = chat.querySelector('.c11-thread');
      if (sig !== lastThreadSig) {
        var atEnd = th.scrollTop + th.clientHeight >= th.scrollHeight - 12 || !lastThreadSig;
        th.innerHTML = msgs.map(function (m, i) {
          return '<div class="c11-msg from-' + m.who + '" data-i="' + i + '"><div class="c11-mh">' + icon('grip', 12) + '<b>' + (m.who === 'you' ? 'You' : 'RockFlow') + '</b><time>' + esc(m.at) + (m.simulated ? ', simulated' : '') + '</time>' +
            '<button type="button" class="c11-pinb" data-c11="pinmsg" data-i="' + i + '" aria-label="Pin this message to the canvas">' + icon('pin', 13) + '</button></div><p>' + esc(m.text) + '</p></div>';
        }).join('');
        if (atEnd) th.scrollTop = th.scrollHeight;
        lastThreadSig = sig;
      }
    }
    function placeChat() {
      var on = chatOpen && cpos; chat.classList.toggle('is-placed', !!on);
      if (on) { chat.style.left = cpos.x + 'px'; chat.style.top = cpos.y + 'px'; } else { chat.style.left = ''; chat.style.top = ''; }
    }
    function toggleChat(on) {
      chatOpen = on === undefined ? !chatOpen : on; chat.classList.toggle('is-open', chatOpen); placeChat();
      var bc = bar.querySelector('.c11-bchat'); if (bc) bc.setAttribute('aria-pressed', chatOpen);
      if (chatOpen && !ctx.static) { var inp = chat.querySelector('.rf-chatform input'); if (inp) inp.focus({ preventScroll: true }); var th = chat.querySelector('.c11-thread'); th.scrollTop = th.scrollHeight; }
      else if (!chatOpen && !ctx.static) { var t = isWide() ? chat.querySelector('.c11-ctab') : bc; if (t) t.focus({ preventScroll: true }); }
    }

    /* ---------- pinning chat messages as local stickies ---------- */
    function addUserNote(text, who, wx, wy, simulated) {
      var id = 'u' + (++userSeq);
      var n = { id: id, kind: 'chat', text: text, source: 'Pinned from chat (' + who + (simulated ? ', simulated' : '') + '). Local sticky, not saved.' };
      var el = makeCard(id, 'c11-sticky c11-n-chat is-pop', stickyHtml(n, true), 'Pinned chat note', { editable: true, z: ++zTop, rot: (userSeq % 2 ? -1.6 : 1.4) });
      el.setAttribute('data-user', '1'); el.style.width = '200px'; userNotes.push(id);
      pos[id] = { x: wx, y: wy }; moved[id] = true; applyPos(id);
      ctx.after(400, function () { el.classList.remove('is-pop'); });
      refreshDrafts(); drawLines();
      return el;
    }
    function removeUserNote(id) {
      var el = cards[id]; if (!el) return; world.removeChild(el); delete cards[id]; delete pos[id]; delete moved[id];
      Object.keys(drafts).forEach(function (k) { if (k.indexOf(id + ':') === 0) delete drafts[k]; });
      userNotes = userNotes.filter(function (x) { return x !== id; }); refreshDrafts(); drawLines(); updateMore();
    }
    function toWorld(p) { return { x: (p.x - pan.x) / zoom, y: (p.y - pan.y) / zoom }; }

    /* ---------- edits (always drafts) ---------- */
    function startEdit(el) {
      if (editing || !el) return;
      editing = el; el.classList.add('editing'); el.setAttribute('contenteditable', 'plaintext-only'); if (el.contentEditable !== 'plaintext-only') el.setAttribute('contenteditable', 'true');
      el.setAttribute('data-before', el.textContent); if (!ctx.static) el.focus({ preventScroll: true });
      try { var r = doc.createRange(); r.selectNodeContents(el); r.collapse(false); var s = window.getSelection(); s.removeAllRanges(); s.addRange(r); } catch (e) { /* ignore */ }
    }
    function endEdit(cancel) {
      var el = editing; if (!el) return; editing = null;
      var key = el.getAttribute('data-ed'), txt = cancel ? el.getAttribute('data-before') : el.textContent.replace(/\s+/g, ' ').trim();
      if (!txt) txt = orig[key];
      el.textContent = txt; el.removeAttribute('contenteditable'); el.removeAttribute('data-before'); el.classList.remove('editing');
      if (txt !== orig[key]) drafts[key] = txt; else delete drafts[key];
      refreshDrafts(); layout(); drawLines();
      var c = el.closest('.c11-card'); if (c && !ctx.static) c.focus({ preventScroll: true });
      if (evOpen) renderEv(ctx.view());
    }
    function refreshDrafts() {
      Object.keys(cards).forEach(function (id) {
        var has = Object.keys(drafts).some(function (k) { return k.indexOf(id + ':') === 0; });
        cards[id].classList.toggle('has-draft', has);
        var eds = cards[id].querySelectorAll('.c11-ed');
        for (var i = 0; i < eds.length; i++) eds[i].classList.toggle('is-draft', drafts[eds[i].getAttribute('data-ed')] !== undefined);
      });
      renderBar();
    }
    function revert(id) {
      Object.keys(drafts).forEach(function (k) {
        if (k.indexOf(id + ':') !== 0) return; delete drafts[k];
        var el = cards[id].querySelector('[data-ed="' + k + '"]'); if (el) el.textContent = orig[k];
      });
      refreshDrafts(); layout(); drawLines(); if (evOpen) renderEv(ctx.view());
    }

    /* ---------- geometry and layout ---------- */
    /* Two arrangements. WIDE is the 1440x900 whiteboard. COMPACT is three columns of whatever width is left, with the brief, run, evidence,
       decision and skills above the fold and the rest below. It is chosen by height as well as width so the resting zoom is never under 95%. */
    var WIDE = {
      rows: [{ y: 68, items: [['goal', 24, 208], ['request', 250, 340]] }, { gap: 22, items: [['conventions', 24, 252], ['constraints', 292, 298]] }, { gap: 26, items: [['done', 44, 512]] }],
      cols: [{ x: 624, w: 396, y: 64, gap: 12, ids: ['run', 'tray', 'evidence'] }, { x: 1044, w: 372, y: 64, gap: 12, ids: ['model', 'older', 'decision'] }],
      notes: [['n1', 184], ['n2', 184], ['n3', 262], ['n4', 222], ['n5', 146], ['n6', 252]], notesGap: 8
    };
    function isWide() { var s = ctx.size(); return s.w >= 1400 && s.h >= 880; }
    function syncMode() { root.classList.toggle('c11-narrow', !isWide()); }
    function compactSpec(sz) {
      var side = 12, g1 = 36, g2 = 26, w = RF.clamp(Math.floor((sz.w - side * 2 - g1 - g2) / 3), 320, 440), x0 = Math.max(side, Math.round((sz.w - (w * 3 + g1 + g2)) / 2));
      return { w: w, gap: 12, cols: [
        { x: x0, ids: ['goal', 'request', 'done'], rest: ['constraints', 'conventions'] },
        { x: x0 + w + g1, ids: ['run', 'model', 'evidence'], rest: ['older', 'n1', 'n2', 'n3'] },
        { x: x0 + w * 2 + g1 + g2, ids: ['decision', 'tray'], rest: ['n4', 'n5', 'n6'] }] };
    }
    function computeLayout() {
      var sz = ctx.size(); if (!sz.w) return null;
      var wide = isWide(), out = {}, bottom = 0;
      function put(id, x, y, w) { var el = cards[id]; el.style.width = w + 'px'; out[id] = { x: x, y: y, w: w }; return y + el.offsetHeight; }
      if (wide) {
        var ry = 0;
        WIDE.rows.forEach(function (row, ri) {
          var y = ri === 0 ? row.y : ry + row.gap, h = 0;
          row.items.forEach(function (it) { put(it[0], it[1], y, it[2]); h = Math.max(h, cards[it[0]].offsetHeight); });
          ry = y + h;
        });
        bottom = ry;
        WIDE.cols.forEach(function (col) { var y = col.y; col.ids.forEach(function (id) { y = put(id, col.x, y, col.w) + col.gap; }); bottom = Math.max(bottom, y); });
        var ny = Math.max(sz.h - 128, bottom - 2), x = 20;
        WIDE.notes.forEach(function (n) { put(n[0], x, ny, n[1]); x += n[1] + WIDE.notesGap; });
      } else {
        var sp = compactSpec(sz);
        sp.cols.forEach(function (col) { var y = 62; col.ids.forEach(function (id) { y = put(id, col.x, y, sp.w) + sp.gap; }); bottom = Math.max(bottom, y); });
        var ey = bottom + 30; if (ey > sz.h - 70 && ey < sz.h + 14) ey = sz.h + 14;
        sp.cols.forEach(function (col) { var y = ey; col.rest.forEach(function (id) { y = put(id, col.x, y, sp.w) + 14; }); });
      }
      return { pos: out, wide: wide, bottom: bottom };
    }
    function applyPos(id) { var p = pos[id], el = cards[id]; if (p && el) { el.style.left = p.x + 'px'; el.style.top = p.y + 'px'; } }
    /* The camera is re-fitted only when asked to (mount, resize, scenario switch, Tidy). Growing or shrinking a card never moves the view. */
    var pendingFit = true;
    function layout(refit) {
      syncMode(); if (refit) pendingFit = true;
      var L = computeLayout(); if (!L) return;
      Object.keys(L.pos).forEach(function (id) { if (!moved[id]) { pos[id] = { x: L.pos[id].x, y: L.pos[id].y }; applyPos(id); } });
      if (pendingFit) { pendingFit = false; var H = homeCam(); zoom = H.z; pan.x = H.x; pan.y = H.y; overviewBack = null; syncFit(); applyCam(); }
      updateMore();
    }
    /* The resting view: zoom 1 when everything fits, otherwise eased out a little, never below 95%, so the bottom row of notes stays in frame. */
    function homeCam(Lp) {
      var sz = ctx.size(), W = 1440, wide = Lp ? Lp.wide : isWide();
      if (wide) {
        var bt = 0; Object.keys(cards).forEach(function (id) { var p = Lp ? Lp.pos[id] : (moved[id] ? null : pos[id]); if (p) bt = Math.max(bt, p.y + cards[id].offsetHeight); });
        var z = RF.clamp(Math.min(1, sz.w / W, bt + 8 > sz.h ? sz.h / (bt + 8) : 1), 0.95, 1);
        return { z: z, x: Math.max(0, (sz.w - W * z) / 2), y: 0 };
      }
      return { z: 1, x: 0, y: 0 };
    }
    function nodeRect(id) { var el = cards[id], p = pos[id]; return { x: p.x, y: p.y, w: el.offsetWidth, h: el.offsetHeight }; }
    function applyCam() {
      world.style.transform = 'translate(' + pan.x + 'px,' + pan.y + 'px) scale(' + zoom + ')';
      board.style.backgroundPosition = pan.x + 'px ' + pan.y + 'px'; board.style.backgroundSize = (24 * zoom) + 'px ' + (24 * zoom) + 'px';
      var zl = bar.querySelector('.c11-zl'); if (zl) zl.textContent = Math.round(zoom * 100) + '%';
      updateMore();
    }
    function bounds() {
      var b = { x0: 1e9, y0: 1e9, x1: -1e9, y1: -1e9 };
      Object.keys(cards).forEach(function (id) { var p = pos[id]; if (!p) return; var el = cards[id]; b.x0 = Math.min(b.x0, p.x); b.y0 = Math.min(b.y0, p.y); b.x1 = Math.max(b.x1, p.x + el.offsetWidth); b.y1 = Math.max(b.y1, p.y + el.offsetHeight); });
      return b;
    }
    function clampPan(x, y) {
      var sz = ctx.size(), b = bounds(), m = 180;
      return { x: RF.clamp(x, m - b.x1 * zoom, sz.w - m - b.x0 * zoom), y: RF.clamp(y, m - b.y1 * zoom, sz.h - m - b.y0 * zoom) };
    }
    function leaveOverview() { if (overviewBack) { overviewBack = null; syncFit(); } }
    function setPan(x, y) { leaveOverview(); var p = clampPan(x, y); pan.x = p.x; pan.y = p.y; applyCam(); }
    function zoomAt(px, py, nz) {
      leaveOverview(); nz = RF.clamp(nz, 0.5, 1.6); var wx = (px - pan.x) / zoom, wy = (py - pan.y) / zoom; zoom = nz; var p = clampPan(px - wx * nz, py - wy * nz); pan.x = p.x; pan.y = p.y; applyCam(); drawLines();
    }
    var BELOWNAME = { constraints: 'Constraints', conventions: 'Conventions', older: 'Earlier run' };
    function updateMore() {
      if (!moreEl) return;
      var sz = ctx.size(), below = [];
      Object.keys(cards).forEach(function (id) { var p = pos[id]; if (p && p.y * zoom + pan.y > sz.h - 40) below.push(id); });
      var n = below.length, notes = below.filter(function (id) { return !BELOWNAME[id]; }).length, names = below.filter(function (id) { return BELOWNAME[id]; }).map(function (id) { return BELOWNAME[id]; });
      if (notes) names.push(notes + (notes === 1 ? ' note' : ' notes'));
      var h = n ? '<button type="button" data-c11="more" title="Below the view: ' + esc(names.join(', ')) + '. Click to scroll there.">' + icon('chevron-down', 14) + ' ' + n + ' more cards below</button>' : '';
      if (h !== moreHtml) { moreHtml = h; moreEl.innerHTML = h; fitKey(); }
      bar.classList.toggle('has-more', !!n);
    }
    function ease(t) { return t < .5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2; }
    function tween(ms, step, done) {
      var token = ++tweenToken, i = 0, n = reduce ? 1 : Math.max(1, Math.round(ms / 16)), finished = false;
      function fin() { if (finished || token !== tweenToken) return; finished = true; off(); step(1); if (done) done(); }
      var off = ctx.every(16, function () { if (token !== tweenToken) { off(); return; } i++; step(ease(Math.min(1, i / n))); if (i >= n) fin(); });
      ctx.after(reduce ? 0 : ms + 40, fin);
    }
    function tidy() {
      var L = computeLayout(); if (!L) return;
      var ids = Object.keys(L.pos), from = {}, c0 = { x: pan.x, y: pan.y, z: zoom }, H = homeCam(L); overviewBack = null; syncFit();
      ids.forEach(function (id) { from[id] = pos[id] ? { x: pos[id].x, y: pos[id].y } : { x: L.pos[id].x, y: L.pos[id].y }; });
      moved = {}; cpos = null; placeChat(); Object.keys(cards).forEach(function (id) { cards[id].style.zIndex = ZB[id] || 12; });
      tween(460, function (k) {
        ids.forEach(function (id) { pos[id] = { x: from[id].x + (L.pos[id].x - from[id].x) * k, y: from[id].y + (L.pos[id].y - from[id].y) * k }; applyPos(id); });
        zoom = c0.z + (H.z - c0.z) * k; pan.x = c0.x + (H.x - c0.x) * k; pan.y = c0.y + (H.y - c0.y) * k; applyCam(); drawLines();
      }, function () { layout(); drawLines(); });
      if (!ctx.static) ctx.toast('Cards are back where they started. Your edits are still drafts.');
    }
    /* Overview zooms out so every card is in view (text gets small, so it is labelled as an overview). Pressing it again goes back. */
    function fitAll() {
      var sz = ctx.size(), c0 = { x: pan.x, y: pan.y, z: zoom }, tz, tx, ty;
      if (overviewBack) { var bk = overviewBack; overviewBack = null; syncFit(); tz = bk.z; tx = bk.x; ty = bk.y; }
      else {
        overviewBack = c0; syncFit();
        var b = bounds(), bw = b.x1 - b.x0, bh = b.y1 - b.y0;
        tz = RF.clamp(Math.min(1, (sz.w - 48) / bw, (sz.h - 80) / bh), 0.5, 1); tx = (sz.w - bw * tz) / 2 - b.x0 * tz; ty = 54 - b.y0 * tz + Math.max(0, (sz.h - 80 - bh * tz) / 2);
      }
      tween(420, function (k) { zoom = c0.z + (tz - c0.z) * k; pan.x = c0.x + (tx - c0.x) * k; pan.y = c0.y + (ty - c0.y) * k; applyCam(); drawLines(); });
    }
    function panTo(tx, ty) { leaveOverview(); var c0 = { x: pan.x, y: pan.y }, t = clampPan(tx, ty); tween(380, function (k) { pan.x = c0.x + (t.x - c0.x) * k; pan.y = c0.y + (t.y - c0.y) * k; applyCam(); }); }

    /* ---------- lines ---------- */
    var NS = 'http://www.w3.org/2000/svg';
    var LINEDEFS = [
      { id: 'req-run', a: 'request', b: 'run', label: 'asked for' }, { id: 'con-tray', a: 'constraints', b: 'tray', label: 'enforced by', wideOnly: true },
      { id: 'tray-run', a: 'tray', b: 'run', label: 'applied to', wideOnly: true }, { id: 'model-run', a: 'model', b: 'run', label: 'writes' },
      { id: 'run-older', a: 'run', b: 'older', label: 'earlier run', k: 'ghost', wideOnly: true }, { id: 'ev-dec', a: 'evidence', b: 'decision', label: 'then you decide' }
    ];
    var DONELBL = { tick: 'proven by', half: 'half proven by', ring: 'written, not proven', no: 'not yet', wait: 'not yet', replan: 'to be re-planned' };
    for (var ri = 0; ri < 4; ri++) LINEDEFS.push({ id: 'done-' + ri, a: 'done', b: 'evidence', rowA: ri, rowB: EVROW[ri], k: 'done', label: 'proven by', hoverOnly: true });
    LINEDEFS.forEach(function (L) {
      L.path = doc.createElementNS(NS, 'path'); L.path.setAttribute('class', 'c11-ln'); if (L.k) L.path.setAttribute('data-k', L.k); linesSvg.appendChild(L.path);
      L.d1 = doc.createElementNS(NS, 'circle'); L.d2 = doc.createElementNS(NS, 'circle');
      [L.d1, L.d2].forEach(function (c) { c.setAttribute('r', 4.6); c.setAttribute('class', 'c11-dot'); dotsSvg.appendChild(c); });
      if (L.label) { L.lbl = doc.createElement('div'); L.lbl.className = 'c11-lbl'; L.lbl.textContent = L.label; world.appendChild(L.lbl); }
      lines.push(L);
    });
    function worldY(el) { var r = ctx.rectOf(el); return (r.y + r.h / 2 - pan.y) / zoom; }
    function bez(P, t) { var u = 1 - t; return { x: u * u * u * P[0].x + 3 * u * u * t * P[1].x + 3 * u * t * t * P[2].x + t * t * t * P[3].x, y: u * u * u * P[0].y + 3 * u * u * t * P[1].y + 3 * u * t * t * P[2].y + t * t * t * P[3].y }; }
    function lerp(a, b, t) { return { x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t }; }
    function split(P, t) { var a = lerp(P[0], P[1], t), b = lerp(P[1], P[2], t), c = lerp(P[2], P[3], t), d = lerp(a, b, t), e = lerp(b, c, t), f = lerp(d, e, t); return [[P[0], a, d, f], [f, e, c, P[3]]]; }
    function inRect(p, r) { return p.x > r.x + 1 && p.x < r.x + r.w - 1 && p.y > r.y + 1 && p.y < r.y + r.h - 1; }
    function drawLines() {
      var narrow = !isWide();
      lines.forEach(function (L) {
        var ra = pos[L.a] && nodeRect(L.a), rb = pos[L.b] && nodeRect(L.b), show = !!(ra && rb) && !(narrow && L.wideOnly);
        if (show && L.rowA !== undefined) { var rowEl = cards.done.querySelector('.c11-row[data-i="' + L.rowA + '"]'), evEl = cards.evidence.querySelector('[data-ev-row="' + L.rowB + '"]'); if (!rowEl || !evEl) show = false; }
        if (!show) { L.path.setAttribute('d', ''); L.d1.style.display = L.d2.style.display = 'none'; if (L.lbl) L.lbl.classList.remove('show'); return; }
        var A, Bp, clip = true, horiz = false;
        if (L.rowA !== undefined) {
          var right = rb.x + rb.w / 2 >= ra.x + ra.w / 2;
          A = { x: right ? ra.x + ra.w : ra.x, y: worldY(rowEl) }; Bp = { x: right ? rb.x : rb.x + rb.w, y: worldY(evEl) }; clip = false; horiz = true;
          var st = doneSt[L.rowA] ? doneSt[L.rowA].s : 'no'; L.path.setAttribute('data-st', st); L.d1.setAttribute('data-st', st); L.d2.setAttribute('data-st', st); if (L.lbl && L.lbl.textContent !== DONELBL[st]) L.lbl.textContent = DONELBL[st] || '';
        } else { A = { x: ra.x + ra.w / 2, y: ra.y + ra.h / 2 }; Bp = { x: rb.x + rb.w / 2, y: rb.y + rb.h / 2 }; }
        var dx = Bp.x - A.x, dy = Bp.y - A.y, P;
        if (horiz || Math.abs(dx) >= Math.abs(dy) * 0.7) { var k = RF.clamp(Math.abs(dx) * 0.5, horiz ? 9 : 30, 240), sg = dx >= 0 ? 1 : -1; P = [A, { x: A.x + sg * k, y: A.y }, { x: Bp.x - sg * k, y: Bp.y }, Bp]; }
        else { var k2 = RF.clamp(Math.abs(dy) * 0.5, 30, 240), sg2 = dy >= 0 ? 1 : -1; P = [A, { x: A.x, y: A.y + sg2 * k2 }, { x: Bp.x, y: Bp.y - sg2 * k2 }, Bp]; }
        var t0 = 0, t1 = 1, i;
        if (clip) {
          for (i = 0; i <= 60; i++) { if (!inRect(bez(P, i / 60), ra)) { t0 = i / 60; break; } }
          for (i = Math.round(t0 * 60); i <= 60; i++) { if (inRect(bez(P, i / 60), rb)) { t1 = i / 60; break; } }
          // refine
          var lo = Math.max(0, t0 - 1 / 60), hi = t0; for (i = 0; i < 6; i++) { var mid = (lo + hi) / 2; if (inRect(bez(P, mid), ra)) lo = mid; else hi = mid; } t0 = hi;
          lo = Math.max(0, t1 - 1 / 60); hi = t1; for (i = 0; i < 6; i++) { var mid2 = (lo + hi) / 2; if (inRect(bez(P, mid2), rb)) hi = mid2; else lo = mid2; } t1 = lo;
        }
        if (t1 - t0 < 0.02) { L.path.setAttribute('d', ''); L.d1.style.display = L.d2.style.display = 'none'; if (L.lbl) L.lbl.classList.remove('show'); return; }
        var Q = split(P, t1)[0]; Q = t0 > 0 ? split(Q, t0 / t1)[1] : Q;
        L.path.setAttribute('d', 'M' + Q[0].x.toFixed(1) + ' ' + Q[0].y.toFixed(1) + ' C' + Q[1].x.toFixed(1) + ' ' + Q[1].y.toFixed(1) + ' ' + Q[2].x.toFixed(1) + ' ' + Q[2].y.toFixed(1) + ' ' + Q[3].x.toFixed(1) + ' ' + Q[3].y.toFixed(1));
        L.d1.style.display = L.d2.style.display = ''; L.d1.setAttribute('cx', Q[0].x); L.d1.setAttribute('cy', Q[0].y); L.d2.setAttribute('cx', Q[3].x); L.d2.setAttribute('cy', Q[3].y);
        if (L.lbl) { var m = bez(Q, 0.5); L.lbl.style.left = m.x + 'px'; L.lbl.style.top = m.y + 'px'; var len = Math.sqrt(Math.pow(Q[3].x - Q[0].x, 2) + Math.pow(Q[3].y - Q[0].y, 2)); L.lbl.classList.toggle('show', !L.hoverOnly && len > L.lbl.offsetWidth + 34); }
      });
      applyHot();
    }
    function applyHot() {
      lines.forEach(function (L) {
        var on = false, off = false;
        if (hot || hotRow !== null) {
          if (L.rowA !== undefined && hotRow !== null && hotRow !== 'g') on = (L.rowA === hotRow); else if (hotRow !== null && hotRow !== 'g') off = true;
          else if (hot) { on = (L.a === hot || L.b === hot); off = !on; }
        }
        L.path.classList.toggle('on', on); L.path.classList.toggle('off', off); L.d1.classList.toggle('off', off); L.d2.classList.toggle('off', off);
        if (L.lbl) L.lbl.classList.toggle('on', on);
      });
      Object.keys(cards).forEach(function (id) { cards[id].classList.toggle('is-hot', id === hot); });
      var rows = cards.done.querySelectorAll('.c11-row'), er = cards.evidence.querySelectorAll('.c11-evr');
      for (var i = 0; i < rows.length; i++) rows[i].classList.toggle('is-hot', hotRow !== null && String(hotRow) === rows[i].getAttribute('data-i'));
      for (var j = 0; j < er.length; j++) er[j].classList.toggle('is-hot', hotRow !== null && hotRow !== 'g' && EVROW[hotRow] === er[j].getAttribute('data-ev-row'));
    }

    /* ---------- evidence overlay (grows out of the evidence card) ---------- */
    function evRect(open) {
      var sz = ctx.size();
      if (open) return { x: 40, y: 58, w: sz.w - 80, h: sz.h - 58 - 32 };
      var r = ctx.rectOf(cards.evidence); return { x: r.x, y: r.y, w: r.w, h: r.h };
    }
    function setRect(r) { ev.style.left = r.x + 'px'; ev.style.top = r.y + 'px'; ev.style.width = r.w + 'px'; ev.style.height = r.h + 'px'; }
    function openEvidence(i) {
      evFocus = (i === null || i === undefined) ? null : i; evTab = evFocus === null ? 'checks' : EVTAB[evFocus];
      closeOlder(true); closeHelp();
      renderEv(ctx.view());
      if (evOpen) return; evOpen = true;
      setModal(true);
      setRect(evRect(false)); ev.classList.add('is-shown'); void ev.offsetWidth; scrim.classList.add('is-on');
      ev.classList.add('is-open'); setRect(evRect(true));
      var b = ev.querySelector('.c11-xb'); if (b && !ctx.static) b.focus({ preventScroll: true });
    }
    /* While evidence is open the canvas, toolbar and chat are inert: no clicks, no Tab, no way to wander behind the scrim. */
    function setModal(on) { [board, bar, helpBox, chat].forEach(function (el) { if (on) el.setAttribute('inert', ''); else el.removeAttribute('inert'); }); }
    function closeEvidence() {
      if (!evOpen) return; evOpen = false; setModal(false); ev.classList.remove('is-open'); scrim.classList.remove('is-on'); setRect(evRect(false));
      ctx.after(360, function () { if (!evOpen) ev.classList.remove('is-shown'); });
      var b = cards.evidence.querySelector('[data-rf-open="evidence"]'); if (b && !ctx.static) b.focus({ preventScroll: true });
    }
    function evHtml(v) {
      var e = v.evidence, st = doneSt, body = '';
      var side = '<aside class="c11-evl"><h3>Definition of done</h3><p class="lh">Pick an item to dim everything that does not prove it.</p>' + v.brief.done.map(function (t, i) {
        return '<button type="button" class="c11-evi' + (evFocus === i ? ' is-on' : '') + '" data-c11="evf" data-i="' + i + '" aria-pressed="' + (evFocus === i) + '"><span>' + mark(st[i].s, 20) + '</span><span>' + esc(drafts['done:' + i] || t) + '<small>' + esc(st[i].t) + '</small></span></button>';
      }).join('') + '<button type="button" class="c11-evall" data-c11="evf" data-i="-1">Show everything</button></aside>';
      if (evTab === 'checks') body = '<p class="c11-lead2">' + esc(e.verdict.text) + '</p><div class="c11-cmp"><div><b>On main</b>' + esc(e.checks.base.label) + '</div><div><b>On the candidate</b>' + esc(e.checks.candidate.label) + '</div></div>' + ui.testRows(v) + '<p class="c11-ns">Showing the 8 checks that matter for this change. ' + e.checks.candidate.total + ' run in full.</p>';
      else if (evTab === 'diff') body = '<p class="c11-ns" style="margin-top:0">' + esc(v.diff.note) + ' Click a skill mark on a hunk to see what it contributed.</p>' + ui.diffAll(v, { why: true });
      else body = '<div class="c11-two"><div><h3>Proof of fix: ' + esc(e.proof.statusLabel) + '</h3><p><code>' + esc(e.proof.test) + '</code></p><p><b>On main:</b> ' + esc(e.proof.before.detail) + '</p><p><b>On the candidate:</b> ' + esc(e.proof.after.detail) + '</p>' +
        '<h3>Independent review: ' + esc(e.review.statusLabel) + '</h3><p>' + (e.review.caveat ? esc(e.review.caveat) : 'Review has not started.') + '</p><h3>Safety and scope</h3><p>' + esc(e.safety.label) + '</p><p>' + esc(e.scope.label) + '</p></div>' +
        '<div><h3>What a traveler sees</h3><p style="color:var(--rf-muted)">' + esc(e.behavior.request) + '</p><div class="c11-ba"><div class="bad"><b>' + esc(e.behavior.before.label) + ': ' + esc(e.behavior.before.headline) + '</b>' + e.behavior.before.lines.map(function (x) { return '<div>' + esc(x) + '</div>'; }).join('') + '</div>' +
        (e.behavior.after ? '<div class="good"><b>' + esc(e.behavior.after.label) + ': ' + esc(e.behavior.after.headline) + '</b>' + e.behavior.after.lines.map(function (x) { return '<div>' + esc(x) + '</div>'; }).join('') + '</div>' : '<div><b>On the candidate</b><div style="color:var(--rf-muted)">' + ui.unavailable('Not recorded') + ' ' + esc(e.behavior.afterNote) + '</div></div>') + '</div></div></div>';
      var dd = v.decision, rem = dd.answered ? '<span><b>Answered (simulated):</b> ' + esc(dd.answeredOption.label) + '. ' + esc(dd.question) + '</span>' : '<span><b>Waiting for you' + (dd.blocking ? ' (blocking)' : '') + ':</b> ' + esc(dd.question) + '</span><button type="button" data-c11="back-dec">Back to decision</button>';
      return '<header class="c11-evh"><div class="c11-evh1"><div><h2>Evidence for run ' + esc(v.run.num) + '</h2><p>' + esc(v.run.title) + (evFocus !== null ? '. Showing what proves item ' + (evFocus + 1) + '.' : '.') + '</p></div>' +
        '<p class="c11-verdict">' + ui.dot(e.verdict.tone === 'ok' ? 'ok' : (e.verdict.tone === 'stop' ? 'stop' : 'live')) + '<span>' + esc(e.verdict.text) + '</span></p><button type="button" class="c11-xb" data-c11="close-ev">' + icon('x', 14) + ' Close (Esc)</button></div>' +
        '<div class="c11-evrem">' + rem + '</div></header>' + side +
        '<div class="c11-evm"><div class="c11-tabs" role="tablist">' + [['checks', 'Checks'], ['proof', 'Proof and review'], ['diff', 'Diff (' + v.diff.totals.files + ' files)']].map(function (t) { return '<button type="button" role="tab" data-c11="evtab" data-t="' + t[0] + '" aria-selected="' + (evTab === t[0]) + '">' + t[1] + '</button>'; }).join('') + '</div><div class="c11-evb">' + body + '</div></div>';
    }
    function renderEv(v) {
      var m = evin.querySelector('.c11-evm'), st = m ? m.scrollTop : 0;
      evin.innerHTML = evHtml(v);
      var fm = evFocus !== null && evFocus >= 0 ? FOCUSMAP[evFocus] : null;
      if (fm && evTab === 'checks' && fm.tests) { var rowsT = evin.querySelectorAll('.rf-test'); v.evidence.tests.forEach(function (t, i) { var hit = fm.tests.indexOf(t.name) >= 0; if (rowsT[i]) { rowsT[i].classList.toggle('is-dim', !hit); rowsT[i].classList.toggle('is-hl', hit); } }); }
      if (fm && evTab === 'diff' && fm.hunks) { var hs = evin.querySelectorAll('.rf-hunk'); for (var i = 0; i < hs.length; i++) hs[i].classList.toggle('is-dim', fm.hunks.indexOf(hs[i].getAttribute('data-hunk')) < 0); }
      var m2 = evin.querySelector('.c11-evm'); if (m2) m2.scrollTop = st;
      if (evOpen) setRect(evRect(true));
    }

    /* ---------- focus survival across re-renders ---------- */
    function rememberFocus() {
      var a = root.getRootNode().activeElement; if (!a || !root.contains(a) || a === root || (a.classList && (a.classList.contains('c11-card') || a.classList.contains('c11-ed')))) return null;
      var sel = '', at = a.attributes; for (var i = 0; i < at.length; i++) if (/^data-/.test(at[i].name) && at[i].name !== 'data-rf') sel += '[' + at[i].name + '="' + at[i].value + '"]';
      if (!sel) { if (a.tagName === 'INPUT') return null; sel = '.' + (a.className && a.className.split ? a.className.split(' ')[0] : ''); }
      var sc = a.closest('.c11-card, .c11-ev, .c11-chat, .c11-bar'); return { sel: sel, scope: sc ? (sc.getAttribute('data-id') ? '[data-id="' + sc.getAttribute('data-id') + '"]' : '.' + sc.className.split(' ')[0]) : '' };
    }
    function restoreFocus(f) {
      if (!f || ctx.static) return; var a = root.getRootNode().activeElement; if (a && root.contains(a) && a !== root) return;
      var sc = f.scope ? root.querySelector(f.scope) : root, el = sc && f.sel.length > 1 ? sc.querySelector(f.sel) : null; if (el) el.focus({ preventScroll: true });
    }

    /* ---------- render ---------- */
    function render(v) {
      var f = rememberFocus(), refit = v.scenario !== lastScenario; lastScenario = v.scenario;
      syncMode();
      renderRun(v); renderEvCard(v); renderTray(v); renderModel(v); renderOlder(v); renderDecision(v); renderDone(v); renderChat(v); renderBar();
      if (evOpen) renderEv(v);
      layout(refit); drawLines(); applyCam(); restoreFocus(f);
    }

    /* ---------- pointer: drag cards, pan the background, edit on double tap ---------- */
    function raise(el) { el.style.zIndex = Math.min(4300, ++zTop); }
    ctx.drag(board, {
      allowDefault: true,
      start: function (e) {
        var t = e.target;
        if (t.closest('button, a, input, textarea, select, [data-act], .rf-skill, .rf-model, .c11-flap, .c11-ed.editing')) return false;
        var card = t.closest('.c11-card'), edEl = t.closest('.c11-ed');
        if (card) { var id = card.getAttribute('data-id'); drag = { mode: 'card', id: id, x0: pos[id].x, y0: pos[id].y, ed: edEl }; raise(card); }
        else drag = { mode: 'pan', x0: pan.x, y0: pan.y };
      },
      move: function (m) {
        if (!drag) return;
        if (drag.mode === 'card') {
          if (!drag.lift) { drag.lift = true; cards[drag.id].classList.add('is-lift'); hot = drag.id; }
          moved[drag.id] = true; pos[drag.id] = { x: drag.x0 + m.dx / zoom, y: drag.y0 + m.dy / zoom }; applyPos(drag.id); drawLines(); updateMore();
        } else { board.classList.add('is-panning'); setPan(drag.x0 + m.dx, drag.y0 + m.dy); }
      },
      end: function (m) {
        var d = drag; drag = null; board.classList.remove('is-panning'); if (!d) return;
        if (d.mode === 'card') {
          cards[d.id].classList.remove('is-lift');
          if (!m.moved && d.ed) { var now = m.e.timeStamp; if (lastTap.el === d.ed && now - lastTap.t < 450) { lastTap = { el: null, t: 0 }; startEdit(d.ed); } else lastTap = { el: d.ed, t: now }; }
          if (!m.moved && !ctx.static && !editing) { cards[d.id].focus({ preventScroll: true }); }
          if (m.moved) { hot = d.id; drawLines(); }
        }
      }
    });
    board.addEventListener('dblclick', function (e) { var el = e.target.closest && e.target.closest('.c11-ed'); if (el && !editing && !el.closest('.c11-flap')) startEdit(el); });
    var onWheel = function (e) { e.preventDefault(); var p = ctx.point(e); if (e.ctrlKey || e.metaKey) zoomAt(p.x, p.y, zoom * Math.exp(-e.deltaY * 0.0025)); else setPan(pan.x - e.deltaX, pan.y - e.deltaY); };
    board.addEventListener('wheel', onWheel, { passive: false }); ctx.onDispose(function () { board.removeEventListener('wheel', onWheel); });
    world.addEventListener('pointerover', function (e) {
      if (drag) return; var c = e.target.closest('.c11-card'), row = e.target.closest('.c11-row'), er = e.target.closest('.c11-evr');
      var nh = c ? c.getAttribute('data-id') : null, nr = row ? (row.getAttribute('data-i') === 'g' ? 'g' : +row.getAttribute('data-i')) : (er ? EVROW.indexOf(er.getAttribute('data-ev-row')) : null);
      if (nh !== hot || nr !== hotRow) { hot = nh; hotRow = nr; applyHot(); }
    });
    world.addEventListener('pointerleave', function () { if (drag) return; hot = null; hotRow = null; applyHot(); });
    /* Keyboard focus pans the camera to the card (the board itself can never scroll: it is overflow: clip). */
    world.addEventListener('focusin', function (e) {
      var c = e.target.closest('.c11-card'); if (!c) return;
      hot = c.getAttribute('data-id'); applyHot();
      if (drag || ctx.static || evOpen) return;
      var kb = false; try { kb = e.target.matches(':focus-visible'); } catch (er) { kb = false; }
      if (kb) ensureVisible(hot);
    });
    board.addEventListener('scroll', function () {
      var dx = board.scrollLeft, dy = board.scrollTop; if (!dx && !dy) return;
      board.scrollLeft = 0; board.scrollTop = 0; setPan(pan.x - dx, pan.y - dy); drawLines();
    });
    world.addEventListener('focusout', function (e) {
      if (e.target === editing) endEdit(false);
      if (!world.contains(e.relatedTarget)) { hot = null; hotRow = null; applyHot(); }
    });
    world.addEventListener('keydown', function (e) {
      if (!editing || e.target !== editing) return;
      if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); endEdit(false); } else if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); endEdit(true); } e.stopPropagation();
    });

    /* ---------- clicks ---------- */
    function closeOlder() { if (!olderOpen) return; olderOpen = false; renderOlder(ctx.view()); layout(); drawLines(); }
    function closeHelp() { if (!helpOpen) return; helpOpen = false; helpBox.hidden = true; var hb = bar.querySelector('.c11-helpb'); if (hb) hb.setAttribute('aria-expanded', 'false'); }
    function ping(id) { var el = cards[id]; if (!el) return; raise(el); el.classList.remove('is-ping'); void el.offsetWidth; el.classList.add('is-ping'); if (!ctx.static) el.focus({ preventScroll: true }); ctx.after(950, function () { el.classList.remove('is-ping'); }); }
    /* Pan just enough to bring the cards fully into view, never pushing the first card's top under the toolbar. Leaves room for the chat tab at the bottom right. */
    function ensureVisible() {
      var sz = ctx.size(), x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9, i;
      for (i = 0; i < arguments.length; i++) { var p = pos[arguments[i]], el = cards[arguments[i]]; if (!p) continue; x0 = Math.min(x0, p.x); y0 = Math.min(y0, p.y); x1 = Math.max(x1, p.x + el.offsetWidth); y1 = Math.max(y1, p.y + el.offsetHeight); }
      if (x0 > x1) return;
      var l = x0 * zoom + pan.x, t = y0 * zoom + pan.y, r = x1 * zoom + pan.x, b = y1 * zoom + pan.y, nx = pan.x, ny = pan.y, bm = isWide() ? 58 : 20;
      if (l < 10) nx += 10 - l; else if (r > sz.w - 10) nx -= Math.min(r - (sz.w - 10), l - 10);
      if (t < 56) ny += 56 - t; else if (b > sz.h - bm) ny -= Math.min(b - (sz.h - bm), t - 56);
      if (Math.abs(nx - pan.x) > .5 || Math.abs(ny - pan.y) > .5) panTo(nx, ny);
    }
    root.addEventListener('click', function (e) {
      if (helpOpen && !(e.target.closest && e.target.closest('.c11-helpb, .c11-helpbox'))) closeHelp();
      var t = e.target.closest ? e.target.closest('[data-c11]') : null; if (!t) return;
      var a = t.getAttribute('data-c11'), v = ctx.view();
      switch (a) {
        case 'open-ev': openEvidence(null); break;
        case 'close-ev': closeEvidence(); break;
        case 'see': openEvidence(+t.getAttribute('data-i')); break;
        case 'evf': { var i = +t.getAttribute('data-i'); evFocus = (i < 0 || evFocus === i) ? null : i; if (evFocus !== null) evTab = EVTAB[evFocus]; renderEv(v); var nb = evin.querySelector(i < 0 ? '.c11-evall' : '[data-i="' + i + '"].c11-evi'); if (nb && !ctx.static) nb.focus({ preventScroll: true }); break; }
        case 'evtab': evTab = t.getAttribute('data-t'); renderEv(v); { var tb = evin.querySelector('[data-t="' + evTab + '"]'); if (tb && !ctx.static) tb.focus({ preventScroll: true }); } break;
        case 'q': { var qid = t.getAttribute('data-q'); openQ = openQ === qid ? null : qid; renderDecision(v); layout(); drawLines(); var qb = cards.decision.querySelector('[data-q="' + qid + '"]'); if (qb && !ctx.static) qb.focus({ preventScroll: true }); ensureVisible('decision'); break; }
        case 'qall': { qAll = !(qAll === undefined ? isWide() : qAll); if (!qAll) openQ = null; renderDecision(v); layout(); drawLines(); var qt = cards.decision.querySelector('[data-c11="qall"]'); if (qt && !ctx.static) qt.focus({ preventScroll: true }); ensureVisible('decision'); break; }
        case 'older': olderOpen = !olderOpen; renderOlder(v); layout(); drawLines(); { var ob = cards.older.querySelector('.c11-oact'); if (ob && !ctx.static) ob.focus({ preventScroll: true }); } if (olderOpen) { if (isWide()) ensureVisible('older', 'decision'); else ensureVisible('older'); } break;
        case 'back-dec': closeEvidence(); ensureVisible('decision'); ping('decision'); break;
        case 'help': helpOpen = !helpOpen; helpBox.hidden = !helpOpen; t.setAttribute('aria-expanded', helpOpen); break;
        case 'chat-toggle': toggleChat(); break;
        case 'to-dec': ensureVisible('decision'); ping('decision'); break;
        case 'why': whyOpen = !whyOpen; cards.decision.classList.toggle('why-open', whyOpen); t.setAttribute('aria-expanded', whyOpen); layout(); drawLines(); ensureVisible('decision'); break;
        case 'tidy': tidy(); break;
        case 'zoom-in': { var s = ctx.size(); zoomAt(s.w / 2, s.h / 2, zoom + 0.1); break; }
        case 'zoom-out': { var s2 = ctx.size(); zoomAt(s2.w / 2, s2.h / 2, zoom - 0.1); break; }
        case 'fit': fitAll(); break;
        case 'more': { var sz = ctx.size(), minY = 1e9; Object.keys(cards).forEach(function (id) { var p = pos[id]; if (p && p.y * zoom + pan.y > sz.h - 40) minY = Math.min(minY, p.y); }); panTo(pan.x, 64 - minY * zoom); break; }
        case 'revert': { var c = t.closest('.c11-card'); if (c) revert(c.getAttribute('data-id')); break; }
        case 'revert-all': Object.keys(cards).forEach(revert); break;
        case 'chat-open': toggleChat(true); break;
        case 'chat-close': toggleChat(false); break;
        case 'pinmsg': { var m = v.chat.messages[+t.getAttribute('data-i')]; if (m) { var b = ctx.size(), w = toWorld({ x: b.w * 0.5 - 100 + (userSeq % 4) * 26, y: b.h * 0.5 - 40 + (userSeq % 4) * 26 }); addUserNote(m.text, m.who === 'you' ? 'you' : 'RockFlow', w.x, w.y, m.simulated); ctx.toast('Pinned to the canvas as a sticky. Local only, nothing is saved.'); } break; }
        case 'rm-note': removeUserNote(t.getAttribute('data-id')); break;
        default: break;
      }
    });

    /* ---------- chat messages dragged onto the canvas ---------- */
    var ghost = null;
    ctx.drag(chat, {
      selector: '.c11-msg', allowDefault: false,
      start: function (e) { if (e.target.closest('button')) return false; },
      move: function (m) {
        if (!ghost) { var i = +m.target.getAttribute('data-i'), msg = ctx.view().chat.messages[i]; ghost = doc.createElement('div'); ghost.className = 'c11-ghost'; ghost.textContent = msg ? msg.text : ''; ghost.setAttribute('data-i', i); root.appendChild(ghost); chat.classList.add('is-dragging'); }
        ghost.style.left = (m.x - 100) + 'px'; ghost.style.top = (m.y - 18) + 'px';
      },
      end: function (m) {
        chat.classList.remove('is-dragging'); if (!ghost) return;
        var i = +ghost.getAttribute('data-i'), p = ctx.point(m.e), r = ctx.rectOf(chat.querySelector('.c11-cpanel')); root.removeChild(ghost); ghost = null;
        var onPanel = p.x > r.x && p.x < r.x + r.w && p.y > r.y && p.y < r.y + r.h;
        if (onPanel || p.y < 52) { ctx.toast('Drop it on the canvas to pin it as a sticky.'); return; }
        var msg = ctx.view().chat.messages[i], w = toWorld({ x: p.x - 100, y: p.y - 18 });
        if (msg) { addUserNote(msg.text, msg.who === 'you' ? 'you' : 'RockFlow', w.x, w.y, msg.simulated); ctx.toast('Pinned as a sticky. Local only, nothing is saved.'); }
      }
    });

    /* ---------- the chat panel moves by its header, so it can be parked off the decision ---------- */
    ctx.drag(chat, {
      selector: '.c11-ch', allowDefault: true,
      start: function (e) { if (e.target.closest('button')) return false; var r = ctx.rectOf(chat.querySelector('.c11-cpanel')); cdrag = { x0: r.x, y0: r.y, w: r.w, h: r.h }; chat.classList.add('is-moving'); },
      move: function (m) {
        if (!cdrag) return; var sz = ctx.size();
        cpos = { x: RF.clamp(cdrag.x0 + m.dx, 4, Math.max(4, sz.w - cdrag.w - 4)), y: RF.clamp(cdrag.y0 + m.dy, 48, Math.max(48, sz.h - cdrag.h - 4)) }; placeChat();
      },
      end: function () { cdrag = null; chat.classList.remove('is-moving'); }
    });

    /* ---------- keyboard ---------- */
    ctx.onKey(function (e) {
      var t = e.target; if (editing) return;
      var inChat = !!(t && t.closest && t.closest('.c11-chat'));
      if (e.key === 'Escape' && inChat && chatOpen && !evOpen) { toggleChat(false); e.preventDefault(); return; }
      if (t && (t.isContentEditable || /input|textarea/i.test(t.tagName))) return;
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      if (e.key === 'Escape') {
        if (evOpen) { closeEvidence(); e.preventDefault(); } else if (helpOpen) closeHelp(); else if (olderOpen) closeOlder(); else if (chatOpen) toggleChat(false); else if (openQ) { openQ = null; renderDecision(ctx.view()); layout(); drawLines(); }
        return;
      }
      if (evOpen) return;
      var card = t && t.classList && t.classList.contains('c11-card') ? t : null, step = e.shiftKey ? 48 : 12;
      var dir = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key];
      if (dir) {
        e.preventDefault();
        if (card) { var id = card.getAttribute('data-id'); moved[id] = true; pos[id] = { x: pos[id].x + dir[0] * step, y: pos[id].y + dir[1] * step }; applyPos(id); drawLines(); updateMore(); ensureVisible(id); }
        else if (t === ctx.shell || t === board) setPan(pan.x - dir[0] * 60, pan.y - dir[1] * 60);
        return;
      }
      if (card && e.key === 'Enter') { var first = card.querySelector('.c11-ed'); if (first) { e.preventDefault(); startEdit(first); } return; }
      if (card && card.getAttribute('data-user') && (e.key === 'Delete' || e.key === 'Backspace')) { e.preventDefault(); removeUserNote(card.getAttribute('data-id')); return; }
      if (t && t.tagName === 'BUTTON') { if (e.key === 'Enter' || e.key === ' ') return; }
      var s = ctx.size();
      var k = e.key.toLowerCase();
      if (k === 't') tidy(); else if (k === 'e') openEvidence(null); else if (k === 'c') toggleChat(true);
      else if (k === '+' || k === '=') zoomAt(s.w / 2, s.h / 2, zoom + 0.1); else if (k === '-') zoomAt(s.w / 2, s.h / 2, zoom - 0.1); else if (k === '0') fitAll();
      else return;
      e.preventDefault();
    });

    /* ---------- size changes and start ---------- */
    if (typeof ResizeObserver !== 'undefined' && !ctx.static) {
      var ro = new ResizeObserver(function () {
        var s = ctx.size();
        if (s.w !== lastW || s.h !== lastH) {
          lastW = s.w; lastH = s.h; var nw = isWide();
          if (nw !== lastWide) { lastWide = nw; syncMode(); renderDecision(ctx.view()); renderBar(); }
          if (cpos) { cpos = { x: RF.clamp(cpos.x, 4, Math.max(4, s.w - 344)), y: RF.clamp(cpos.y, 48, Math.max(48, s.h - 284)) }; placeChat(); }
          layout(true); drawLines(); fitKey(); if (evOpen) setRect(evRect(true));
        }
      });
      ro.observe(root); ctx.onDispose(function () { ro.disconnect(); });
    }
    lastW = ctx.size().w; lastH = ctx.size().h; var lastWide = isWide();
    ctx.subscribe(render);
    refreshDrafts();
  }
});
