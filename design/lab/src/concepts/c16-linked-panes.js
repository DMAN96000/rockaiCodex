/* c16 Linked Panes. Family 4, Run and review desks.
   The run is on the left, its result on the right, and the two are wired together. Select a step and the diff or the lower tabs
   jump to what that step produced, with a blue wire between the two sides. Hover a hunk and the step that wrote it lights up.
   A chain on the divider unlinks the panes; both splits drag; a pane title maximises on double-click. Chat is a 28px rail, closed by default. */
RF.register({
  id: 'c16', n: 16, family: 'desk', name: 'Linked Panes',
  oneLine: 'Select a step and the diff, checks or review jump to what it produced. Hover a hunk and its step lights up. Unlink with the chain.',
  howItWorks: 'The run sits on the left and its result on the right, and the two are wired together. Select step 3 and the failing-test hunk lights up with the proof "before"; select step 6 and the review opens. Hover a hunk and the step that wrote it lights up on the left. The chain on the divider unlinks the panes so each side can be browsed alone.',
  tryThis: [
    'Click step 3, then step 6, in the run list. The right side jumps to the test hunk, then to the review, and a blue wire joins the two sides.',
    'Hover any diff hunk: its step lights up on the left and its skill chips appear. Click the hunk to pin it.',
    'Click a line in the event log. It jumps to the exact hunk or check it describes.',
    'Click the chain on the divider (or press L) to unlink the panes. Drag both dividers; double-click a pane title to maximise it.',
    'Press C for Chat and B for the project brief. [ and ] step through the run.'
  ],
  bestFor: 'Reviewing a run against the exact output each step produced.',
  tradeoff: 'Two dense panes plus a pinned decision leave little room, and the wire is easy to miss when the target is scrolled out of sight.',
  visual: 'IDE daylight: white and cool grey, one vivid blue wire, syntax-coloured diffs, 1px dividers with grab handles.',
  accent: '#1769e0',
  modules: {
    chat: 'Closed by default. A 28px rail on the far right; click it or press C and it slides over the right pane.',
    model: 'Chip in the top bar that opens the picker. A change applies to the next run only.',
    skills: 'Mono chips in the top bar, applied first and available dashed. Diff hunks show the ones that shaped them.',
    project: 'Collapsible brief row under the top bar: request, constraints, done-when, facts and hypotheses (B).',
    run: 'Left pane: the seven steps, the event log, the numbers, and run #41 as a collapsible card.',
    evidence: 'Right pane: diff above, Checks, Proof, Review and Candidate below. "Show result" focuses it.',
    decisions: 'Pinned at the foot of the right pane next to the evidence it depends on; the rest of the queue sits behind a button.'
  },
  css: `
.rf-root { --rf-bg: #eff1f4; --rf-surface: #fff; --rf-wash: #f6f7f9; --rf-wash2: #e9ecf0; --rf-fg: #1a1f29; --rf-muted: #586174; --rf-line: #d8dce3; --rf-accent: #1769e0; --rf-on-accent: #fff; --rf-focus: #1769e0;
  --rf-ok: #1a7a3d; --rf-warn: #94600a; --rf-bad: #c0302b; --rf-live: #1769e0; --rf-add: #e3f4e7; --rf-del: #fce8e6; --rf-warn-bg: #fdf0cf; --rf-warn-fg: #5b3d00;
  --rf-font: Inter, "Segoe UI", system-ui, sans-serif; --rf-mono: ui-monospace, "JetBrains Mono", Menlo, Consolas, monospace; font-size: 13px; }
.c16 { position: absolute; inset: 0; display: flex; flex-direction: column; background: var(--rf-bg); }
.c16 button { cursor: pointer; } .c16 code { font-family: var(--rf-mono); font-size: inherit; }
.c16-step:focus-visible, .c16-ev:focus-visible, .c16-rt:focus-visible, .c16-acch:focus-visible, .c16-hsel:focus-visible, .c16-bh:focus-visible, .c16-ck:focus-visible { outline-offset: -2px; }   /* inside a scroller an outer ring would be cut off */
.c16 .a { color: var(--rf-ok); } .c16 .d { color: var(--rf-bad); }

/* top bar */
.c16-top { flex: none; height: 50px; display: flex; align-items: center; gap: 14px; padding: 0 12px 0 14px; background: #fff; border-bottom: 1px solid var(--rf-line); }
.c16-brand { display: flex; align-items: center; gap: 8px; font-size: 14px; white-space: nowrap; }
.c16-logo { display: grid; place-items: center; width: 24px; height: 24px; border-radius: 6px; background: var(--rf-accent); color: #fff; font: 700 12px/1 var(--rf-font); letter-spacing: .03em; }
.c16-runt { display: flex; align-items: baseline; gap: 8px; min-width: 0; flex: 1 1 0; white-space: nowrap; }
.c16-runt code { font-weight: 700; color: var(--rf-accent); } .c16-runt span { overflow: hidden; text-overflow: ellipsis; color: var(--rf-muted); }
.c16-tstat { display: flex; align-items: center; gap: 12px; white-space: nowrap; }
.c16-top .rf-status { padding: 3px 10px; border-radius: 5px; background: #e8f0fd; font-size: 12.5px; }
.c16-top .rf-status.t-ok { background: #e3f3e8; } .c16-top .rf-status.t-stop { background: #fcebea; }
.c16-stepind b { font-weight: 650; } .c16-stepname { margin-left: 4px; padding: 1px 7px; border-radius: 4px; background: var(--rf-wash2); font-size: 12px; }
.c16-clock { display: inline-flex; align-items: center; gap: 5px; font: 600 13.5px var(--rf-mono); font-variant-numeric: tabular-nums; } .c16-clock .rf-ic { color: var(--rf-muted); }
.c16-tmodel { display: flex; align-items: center; gap: 8px; white-space: nowrap; }
.c16-mcell { display: grid; justify-items: start; gap: 2px; }
.c16-top .rf-model { border-radius: 6px; padding: 3px 9px; }
.c16-rev, .c16-next { font-size: 12px; line-height: 14px; color: var(--rf-muted); } .c16-rev { padding-left: 1px; } .c16-next { color: var(--rf-warn); }
.c16-sk { display: flex; align-items: center; gap: 8px; }
.c16-skg { display: grid; justify-items: start; gap: 2px; }
.c16-skc { font-size: 12px; line-height: 14px; color: var(--rf-muted); white-space: nowrap; } .c16-skc b { color: var(--rf-fg); font-weight: 650; }
.c16-skm { display: flex; gap: 4px; }
.c16-sk .rf-skill-mono { width: 25px; height: 25px; border-radius: 6px; font-size: 12px; }
.c16-sk .rf-skill.is-available .rf-skill-mono { box-shadow: none; outline: 1.5px dashed #9aa3b2; outline-offset: -1.5px; }
.c16-sk .rf-skill.is-queued .rf-skill-mono { outline-color: var(--rf-accent); color: var(--rf-accent); }
.c16-sep { width: 1px; height: 32px; background: var(--rf-line); }
.c16-show { display: inline-flex; align-items: center; gap: 7px; padding: 6px 12px; border-radius: 6px; background: var(--rf-accent); color: #fff; font-weight: 600; font-size: 13px; white-space: nowrap; }
.c16-show:hover { background: #1259c2; }

/* brief: a sheet that drops over the panes, so opening it never resizes the workspace */
.c16-brief { flex: none; position: relative; z-index: 30; background: #fff; border-bottom: 1px solid var(--rf-line); }
.c16-bh { display: flex; align-items: center; gap: 12px; width: 100%; height: 32px; padding: 0 14px; font-size: 12.5px; text-align: left; white-space: nowrap; }
.c16-bh:hover, .c16-brief.is-open .c16-bh { background: var(--rf-wash); } .c16-bh > .rf-ic:first-child { color: var(--rf-accent); }
.c16-bq { flex: 1 1 0; min-width: 0; overflow: hidden; text-overflow: ellipsis; color: var(--rf-muted); }
.c16-bc { padding: 1px 8px; border-radius: 10px; background: var(--rf-wash2); font-size: 12px; }
.c16-bb2 { color: var(--rf-muted); font-size: 12px; } .c16-bb2 code { color: var(--rf-fg); }
.c16-bb { position: absolute; left: 0; right: 0; top: 100%; max-height: min(520px, 74cqh); overflow-y: auto; background: #fff; border-bottom: 1px solid var(--rf-line); box-shadow: 0 22px 40px -14px rgba(20, 30, 50, .45); opacity: 0; visibility: hidden; transform: translateY(-6px); transition: opacity .16s ease, transform .16s ease, visibility 0s .16s; }
.c16-brief.is-open .c16-bb { opacity: 1; visibility: visible; transform: none; transition: opacity .16s ease, transform .16s ease; border-top: 1px solid var(--rf-line); }
.c16-bbg { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); }
.c16-bbg > div { padding: 12px 18px 12px; border-right: 1px solid var(--rf-line); min-width: 0; } .c16-bbg > div:nth-child(3) { border-right: 0; }
.c16-bbg > .c16-bnotes { grid-column: 1 / -1; border-top: 1px solid var(--rf-line); border-right: 0; background: var(--rf-wash); }
.c16-nl { columns: 2; column-gap: 32px; } .c16-nl .c16-note { break-inside: avoid; }
.c16-bbg h4 { font-size: 12px; font-weight: 650; color: var(--rf-muted); margin: 0 0 5px; } .c16-bbg h4:not(:first-child) { margin-top: 10px; }
.c16-bbg p, .c16-bbg li { font-size: 12.5px; line-height: 1.4; } .c16-bbg li { padding: 2px 0 2px 12px; position: relative; } .c16-bbg li::before { content: ""; position: absolute; left: 0; top: 9px; width: 5px; height: 5px; border-radius: 1px; background: #9aa3b2; }
.c16-note { display: grid; grid-template-columns: 78px 1fr; gap: 8px; padding: 3px 0; font-size: 12.5px; line-height: 1.4; align-items: baseline; }
.c16-kind { font-size: 12px; padding: 0 6px; border-radius: 4px; background: var(--rf-wash2); text-align: center; }
.c16-kind.fact { background: #e0f1e6; color: #14582c; } .c16-kind.hypothesis { background: #fff; border: 1px dashed #b8861f; color: #7a5200; } .c16-kind.rejected { background: #fbe4e1; color: #8a2019; }

/* layout */
.c16-main { flex: 1 1 0; min-height: 0; display: flex; }
.c16-work { flex: 1 1 0; min-width: 0; display: flex; background: #fff; }
.c16-pane { display: flex; flex-direction: column; min-width: 0; min-height: 0; background: #fff; overflow: hidden; transition: flex-grow .24s ease; }
.c16.is-drag .c16-pane { transition: none; } .c16.is-drag { cursor: grabbing; user-select: none; }
.c16-left { flex: 38 1 0; min-width: 300px; container: c16l / inline-size; } .c16-right { flex: 62 1 0; min-width: 420px; display: flex; flex-direction: column; position: relative; transition: flex-grow .24s ease; container: c16r / inline-size; }
.c16-vd, .c16-hd { position: relative; flex: none; background: var(--rf-bg); z-index: 8; }
.c16-vd { width: 24px; cursor: col-resize; border-left: 1px solid var(--rf-line); border-right: 1px solid var(--rf-line); }
.c16-vd::before { content: ""; position: absolute; left: 0; right: 0; top: 0; height: 32px; background: #f1f3f6; border-bottom: 1px solid var(--rf-line); pointer-events: none; }   /* the link switch sits in its own cell, level with the two pane headers, so it never covers a tab */
.c16-hd { height: 9px; cursor: row-resize; border-top: 1px solid var(--rf-line); border-bottom: 1px solid var(--rf-line); }
.c16-vd:hover, .c16-hd:hover, .c16-vd:focus-visible, .c16-hd:focus-visible, .c16.is-drag .c16-vd.on, .c16.is-drag .c16-hd.on { background: #cfe0fb; outline-offset: -1px; }
.c16-grip { position: absolute; left: 50%; top: 50%; width: 3px; height: 28px; margin: 14px 0 0 -1.5px; border-radius: 2px; background: repeating-linear-gradient(#8e98a8 0 2px, transparent 2px 5px); opacity: .8; pointer-events: none; }
.c16-hd .c16-grip { width: 28px; height: 3px; margin: -1.5px 0 0 -14px; background: repeating-linear-gradient(90deg, #8e98a8 0 2px, transparent 2px 5px); }
.c16-chain { position: absolute; left: 50%; top: 16px; width: 22px; height: 22px; margin: -11px 0 0 -11px; display: grid; place-items: center; border-radius: 50%; border: 1.5px solid var(--rf-accent); background: var(--rf-accent); color: #fff; box-shadow: 0 1px 4px rgba(23, 105, 224, .35); cursor: pointer; }
.c16-chain[aria-pressed="false"] { background: #fff; color: #6b7587; border-color: #aab2c0; box-shadow: 0 1px 3px rgba(20, 30, 50, .18); }
.c16-chain[aria-pressed="false"] .rf-ic { opacity: .6; } .c16-chain[aria-pressed="false"]::after { content: ""; position: absolute; width: 20px; height: 2px; background: #c0302b; transform: rotate(-45deg); border-radius: 1px; box-shadow: 0 0 0 1.5px #fff; }
.c16-chain:hover { filter: brightness(1.06); }

/* pane header (editor-tab look) */
.c16-ph { flex: none; height: 32px; display: flex; align-items: stretch; background: #f1f3f6; border-bottom: 1px solid var(--rf-line); user-select: none; }
.c16-ptab { display: flex; align-items: center; gap: 7px; padding: 0 14px 0 11px; margin-bottom: -1px; background: #fff; border-right: 1px solid var(--rf-line); border-top: 2px solid var(--rf-accent); font-size: 13px; white-space: nowrap; user-select: none; }
.c16-ptab .rf-ic { color: var(--rf-accent); } .c16-ptab code { color: var(--rf-muted); font-size: 12px; }
.c16-pmeta { flex: 1 1 0; min-width: 0; display: flex; align-items: center; gap: 8px; padding: 0 10px; font-size: 12.5px; color: var(--rf-muted); white-space: nowrap; overflow: hidden; }
.c16-pmeta > b { color: var(--rf-fg); font-weight: 600; } .c16-left .c16-pmeta, .c16-lowpane .c16-pmeta { display: block; line-height: 31px; overflow: hidden; text-overflow: ellipsis; }
.c16-mtt { display: none; color: var(--rf-fg); }   /* the small window hides the title in the top bar, so the run's own header carries it */
.c16-ptag { padding: 0 6px; border-radius: 4px; font-size: 12px; line-height: 18px; background: var(--rf-wash2); color: var(--rf-muted); }
.c16-ptag.warn { background: var(--rf-warn-bg); color: var(--rf-warn-fg); } .c16-ptag.ok { background: #e0f1e6; color: #14582c; } .c16-ptag.bad { background: #fbe4e1; color: #8a2019; }
.c16-pbtn { align-self: center; display: grid; place-items: center; width: 26px; height: 24px; margin-right: 6px; border-radius: 5px; color: var(--rf-muted); } .c16-pbtn:hover { background: var(--rf-wash2); color: var(--rf-fg); } .c16-pbtn[aria-pressed="true"] { background: #dce9fd; color: var(--rf-accent); }
.c16-pane.is-folded { flex: 0 0 auto !important; min-height: 0; } .c16-pane.is-folded > :not(.c16-ph) { display: none; }
.c16-pane.is-maxed { flex: 1 1 0 !important; }
.c16.is-max-left .c16-left { flex: 1 1 0 !important; } .c16.is-max-left .c16-right { flex: 0 0 340px !important; min-width: 0; }
.c16.is-max-left .c16-rbody::after { content: "Result panes are folded. Double-click the Active run title to bring them back."; display: block; padding: 14px 16px; color: var(--rf-muted); font-size: 12.5px; }
.c16.is-max-diff .c16-hd, .c16.is-max-lower .c16-hd, .c16.is-max-left .c16-hd { display: none; }

/* left pane */
.c16-lbody { flex: 1 1 0; min-height: 0; display: flex; flex-direction: column; overflow-y: auto; overflow-x: hidden; }
.c16-runsum { flex: none; padding: 10px 14px 8px; display: grid; gap: 3px; font-size: 13px; }
.c16-sent { font-weight: 600; } .c16-last { color: var(--rf-muted); font-size: 12.5px; line-height: 1.4; } .c16-last time { font: 600 12px var(--rf-mono); color: var(--rf-fg); margin-right: 4px; }
.c16-cause { padding: 5px 9px; border-radius: 5px; background: #fcebea; color: #7a1f1a; font-size: 12.5px; line-height: 1.4; }
.c16-stepshead, .c16-loghead { flex: none; display: flex; align-items: center; gap: 10px; padding: 0 14px; height: 26px; font-size: 12px; font-weight: 650; color: var(--rf-muted); background: var(--rf-wash); border-top: 1px solid var(--rf-line); border-bottom: 1px solid var(--rf-line); }
.c16-loghead em { font-style: normal; font-weight: 400; margin-left: auto; }
.c16-hint { margin-left: auto; font-style: normal; font-weight: 400; } .c16-hint[hidden] { display: none; } .c16-follow { margin-left: auto; padding: 1px 9px; border-radius: 10px; background: var(--rf-accent); color: #fff; font-size: 12px; font-weight: 600; }
.c16-steps { flex: none; padding: 4px 0; }
.c16-step { position: relative; display: grid; grid-template-columns: 24px minmax(0, 1fr) auto; align-items: start; column-gap: 9px; width: 100%; padding: 6px 12px 6px 11px; border-left: 3px solid transparent; text-align: left; }
.c16-step:hover { background: #f3f6fb; } .c16-step.is-peek { background: #eaf1fd; }
.c16-step.is-sel { background: #e4eefd; border-left-color: var(--rf-accent); }
.c16-sn { display: grid; place-items: center; width: 22px; height: 22px; border-radius: 50%; border: 1.5px solid #b5bcc9; font: 700 12px/1 var(--rf-font); color: var(--rf-muted); background: #fff; }
.c16-step.s-done .c16-sn { background: var(--rf-ok); border-color: var(--rf-ok); color: #fff; } .c16-step.s-current .c16-sn { background: var(--rf-accent); border-color: var(--rf-accent); color: #fff; box-shadow: 0 0 0 3px rgba(23, 105, 224, .22); }
.c16-step.s-stopped .c16-sn { background: var(--rf-bad); border-color: var(--rf-bad); color: #fff; } .c16-step.s-notreached .c16-sn { border-style: dashed; background: transparent; }
.c16-sm { display: block; min-width: 0; line-height: 22px; } .c16-sm b { font-weight: 650; margin-right: 8px; } .c16-snote { color: var(--rf-muted); font-size: 13px; line-height: 1.4; }   /* the note flows after the name and wraps, so nothing is cut off */
.c16-step.s-pending .c16-sm b, .c16-step.s-notreached .c16-sm b { color: var(--rf-muted); font-weight: 600; }
.c16-sart { margin-top: 2px; font: 12px/18px var(--rf-mono); color: #5d6677; padding: 0 6px; border-radius: 4px; background: var(--rf-wash2); }
.c16-step.is-sel .c16-sart { background: var(--rf-accent); color: #fff; }
.c16-sdet { display: none; grid-column: 2 / -1; padding: 2px 0 1px; font-size: 13px; line-height: 1.4; color: #0f4fb0; } .c16-step.is-sel .c16-sdet { display: block; }
.c16-log { flex: 1 1 0; min-height: 72px; overflow-y: auto; padding: 4px 0; outline: none; }
.c16-ev { display: grid; grid-template-columns: 46px 22px minmax(0, 1fr); gap: 7px; align-items: baseline; width: 100%; padding: 3px 12px 3px 14px; border-left: 3px solid transparent; text-align: left; font-size: 13px; line-height: 1.4; color: var(--rf-muted); }
.c16-ev > span { min-width: 0; overflow-wrap: anywhere; } .c16-ev time { font: 12.5px var(--rf-mono); color: #5a6475; } .c16-ev i { font: 600 12.5px/17px var(--rf-font); font-style: normal; text-align: center; border-radius: 9px; background: var(--rf-wash2); color: var(--rf-muted); }
.c16-ev:hover { background: #f3f6fb; } .c16-ev.is-step { background: #eef4fe; color: var(--rf-fg); } .c16-ev.is-step i { background: #cfe0fb; color: #0d3f8f; }
.c16-ev.is-pin { background: #d7e6fc; border-left-color: var(--rf-accent); color: #0b2f6b; font-weight: 550; }
.c16-now { display: flex; align-items: center; gap: 8px; margin: 4px 14px 2px; padding: 5px 9px; border-radius: 5px; background: #eef4fe; color: #0f4fb0; font-size: 12.5px; }
.c16-pulse { width: 8px; height: 8px; border-radius: 50%; background: var(--rf-accent); animation: c16-pulse 1.4s ease-in-out infinite; flex: none; }
@keyframes c16-pulse { 50% { opacity: .25; } }
.c16-accs { flex: none; max-height: 60%; overflow-y: auto; background: var(--rf-wash); border-top: 1px solid var(--rf-line); }
.c16-acch { display: flex; align-items: center; gap: 8px; width: 100%; height: 30px; padding: 0 14px; font-size: 12.5px; border-bottom: 1px solid var(--rf-line); background: var(--rf-wash); text-align: left; }
.c16-acch:hover { background: var(--rf-wash2); } .c16-acch span { margin-left: auto; color: var(--rf-muted); font-size: 12px; white-space: nowrap; }
.c16-accb { padding: 8px 14px 10px; border-bottom: 1px solid var(--rf-line); }
.c16-nums { display: grid; grid-template-columns: 1fr 1fr; gap: 2px 22px; } .c16-nums .rf-metric { padding: 3px 0; border-bottom: 1px solid #eef0f3; }
.c16-old { display: grid; gap: 7px; font-size: 12.5px; line-height: 1.4; } .c16-old p { color: var(--rf-muted); } .c16-old p b { color: var(--rf-fg); font-weight: 600; }
.c16-mini { display: flex; gap: 4px; } .c16-mini i { flex: 1; height: 6px; border-radius: 2px; background: var(--rf-wash2); } .c16-mini i.done { background: var(--rf-ok); } .c16-mini i.stopped { background: var(--rf-bad); }
.c16-ofile { border: 1px solid var(--rf-line); border-radius: 5px; overflow: hidden; } .c16-ofile > header { padding: 3px 9px; background: var(--rf-wash); font: 600 12px var(--rf-mono); border-bottom: 1px solid var(--rf-line); }

/* diff: every row in the scroller is a whole number of 20px lines, and the pane height is a whole number of lines too, so a cut always falls between two lines */
.c16-right > .c16-rbody { position: relative; flex: 1 1 0; min-height: 0; display: flex; flex-direction: column; overflow: hidden; isolation: isolate; }
.c16-diffpane { flex: 0 0 auto; min-height: 0; transition: none; } .c16-lowpane { flex: 1 1 0; min-height: 90px; transition: none; }
.c16-files { flex: none; box-sizing: border-box; height: 32px; display: flex; align-items: center; gap: 4px; padding: 0 10px; overflow-x: auto; background: #fff; border-bottom: 1px solid var(--rf-line); scrollbar-width: none; }
.c16-files::-webkit-scrollbar { display: none; }
.c16-fmore { position: sticky; right: -10px; flex: none; margin-left: auto; display: inline-flex; align-items: center; gap: 3px; padding: 2px 8px 2px 22px; border-radius: 5px; background: linear-gradient(90deg, rgba(255, 255, 255, 0), #fff 20px); font: 600 12px var(--rf-font); color: var(--rf-accent); white-space: nowrap; } .c16-fmore:hover { text-decoration: underline; text-underline-offset: 3px; } .c16-fmore[hidden] { display: none; }
.c16-fc { display: inline-flex; align-items: center; gap: 6px; flex: none; padding: 2px 9px; border-radius: 5px; border: 1px solid var(--rf-line); background: #fff; font: 12px var(--rf-mono); white-space: nowrap; }
.c16-fc:hover { border-color: #9db7e3; background: #f5f8fe; } .c16-fc.is-planned { border-style: dashed; color: var(--rf-muted); }
.c16-fc .dot { width: 7px; height: 7px; border-radius: 2px; background: #d6a436; } .c16-fc .dot.A { background: var(--rf-ok); } .c16-fc.is-planned .dot { background: transparent; border: 1.5px dashed #9aa3b2; }
.c16-fc em { font-style: normal; color: var(--rf-muted); font-size: 12px; } .c16-fc.is-linked { background: #dce9fd; border-color: var(--rf-accent); color: #0b2f6b; }
.c16-dscroll { flex: none; height: 200px; overflow-y: auto; overflow-x: hidden; background: #fff; scroll-snap-type: y mandatory; scroll-padding-top: 20px; }
.c16-fh { position: sticky; top: 0; z-index: 3; display: flex; align-items: center; gap: 8px; height: 20px; padding: 0 12px; background: #e9edf3; box-shadow: inset 0 1px 0 var(--rf-line), inset 0 -1px 0 var(--rf-line); font-size: 12.5px; line-height: 20px; }
.c16-fh code { font-weight: 650; flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; } .c16-fh .c16-fstat { font: 12.5px var(--rf-mono); }
.c16-fst, .c16-fh .c16-ptag { font-size: 12px; line-height: 16px; padding: 0 6px; border-radius: 4px; } .c16-fst { background: #fbf0cf; color: #6b4a00; } .c16-fst.s-A { background: #dff1e5; color: #14582c; }
.c16-file.is-linked > .c16-fh { background: #d3e3fb; box-shadow: inset 3px 0 0 var(--rf-accent), inset 0 -1px 0 var(--rf-line); }
.c16-hunk { position: relative; transition: opacity .2s; }
.c16-hh { display: flex; align-items: center; gap: 8px; height: 20px; background: #f3f5f9; color: var(--rf-muted); font: 12.5px/20px var(--rf-mono); box-shadow: inset 0 1px 0 #e3e7ee; scroll-snap-align: start; }
.c16-hsel { flex: 1 1 0; min-width: 0; height: 20px; padding: 0 12px 0 14px; text-align: left; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: inherit; font: inherit; }
.c16-hsel:hover { color: var(--rf-fg); text-decoration: underline; text-underline-offset: 3px; }
.c16-hstep { flex: none; margin-right: 10px; padding: 0 7px; border-radius: 8px; background: #e3e7ee; font: 600 12px/16px var(--rf-font); color: #5a6475; }
.c16-hsk { display: inline-flex; gap: 3px; opacity: 0; transition: opacity .15s; }
.c16-hunk:hover .c16-hsk, .c16-hunk:focus-within .c16-hsk, .c16-hunk.is-linked .c16-hsk { opacity: 1; }
.c16-hsk .rf-skill-mono { width: 24px; height: 16px; min-width: 24px; border-radius: 4px; font-size: 12px; line-height: 16px; }
.c16-hstep .w { display: none; } .c16-hunk.is-linked .c16-hstep .w { display: inline; }
.c16-hunk.is-linked { box-shadow: inset 3px 0 0 var(--rf-accent); } .c16-hunk.is-linked .c16-hh { background: #dce9fd; color: #0d3f8f; } .c16-hunk.is-linked .c16-hstep { background: var(--rf-accent); color: #fff; }
.c16-hunk.is-pin { box-shadow: inset 4px 0 0 var(--rf-accent), 0 0 0 1.5px var(--rf-accent) inset; }
.c16-hunk.is-dim { opacity: .5; } .c16-hunk.is-dim:hover, .c16-hunk.is-dim:focus-within { opacity: .95; }
.c16-hwhy { display: none; padding: 0 12px 0 60px; background: #eef4fe; box-shadow: inset 0 1px 0 #b4cdf4; color: #173b72; font-size: 12.5px; line-height: 20px; scroll-snap-align: start; } .c16-hunk.is-pin .c16-hwhy { display: block; }
.c16-dl { display: grid; grid-template-columns: 44px 16px minmax(0, 1fr); font: 13px/20px var(--rf-mono); white-space: pre-wrap; overflow-wrap: anywhere; cursor: default; scroll-snap-align: start; }   /* long lines wrap, so no row grows a scrollbar and no code is hidden */
.c16-dl i { text-align: right; padding-right: 9px; color: #5f6878; background: #f6f7f9; font-style: normal; user-select: none; } .c16-dl b { text-align: center; color: var(--rf-muted); font-weight: 400; }
.c16-dl.add { background: var(--rf-add); } .c16-dl.add i { background: #d3ecd9; } .c16-dl.del { background: var(--rf-del); } .c16-dl.del i { background: #f6d6d2; }
.c16-dl .k { color: #0033b3; } .c16-dl .s { color: #067d17; } .c16-dl .n { color: #1750eb; } .c16-dl .f { color: #00627a; } .c16-dl .c { color: #6f6f6f; font-style: italic; } .c16-dl .h { font-weight: 700; color: #1a1f29; }
.c16-planned { display: flex; flex-wrap: wrap; align-items: center; gap: 6px 10px; margin: 10px 12px 12px; padding: 8px 11px; border: 1px dashed #aab2c0; border-radius: 6px; color: var(--rf-muted); font-size: 12.5px; }
.c16-planned b { color: var(--rf-fg); font-weight: 600; } .c16-planned.is-linked { border-color: var(--rf-accent); background: #eef4fe; color: #0f4fb0; }

/* lower pane */
.c16-lowbody { flex: 1 1 0; min-height: 0; display: flex; }
.c16-rail { flex: none; width: 156px; display: flex; flex-direction: column; overflow-y: auto; background: #f6f7f9; border-right: 1px solid var(--rf-line); }
.c16-rt { position: relative; display: grid; gap: 0; padding: 2px 10px 2px 11px; border-left: 3px solid transparent; border-bottom: 1px solid #e8ebf0; text-align: left; flex: none; }
.c16-rt b { font-weight: 650; font-size: 13px; line-height: 16px; } .c16-rt span { font-size: 12px; line-height: 15px; color: var(--rf-muted); } .c16-rt .dotw { display: inline-block; width: 7px; height: 7px; border-radius: 50%; margin-right: 6px; background: #aab2c0; vertical-align: 1px; } .c16-rt .dotw.ok { background: var(--rf-ok); } .c16-rt .dotw.warn { background: #d29a1f; } .c16-rt .dotw.bad { background: var(--rf-bad); }
.c16-rt:hover { background: #eef2f8; } .c16-rt[aria-selected="true"] { background: #fff; box-shadow: 1px 0 0 #fff; margin-right: -1px; }
.c16-rt.is-linked { border-left-color: var(--rf-accent); background: #dce9fd; } .c16-rt.is-linked[aria-selected="true"] { background: #e8f0fe; }
.c16-rt em { position: absolute; right: 9px; top: 5px; font: normal 12px var(--rf-mono); color: #6f7888; } .c16-rt.is-linked em { color: var(--rf-accent); font-weight: 700; }
.c16-lpanel { flex: 1 1 0; min-width: 0; overflow: auto; padding: 12px 16px 14px; font-size: 13px; line-height: 1.45; }
.c16-lpanel h4 { font-size: 13px; font-weight: 650; margin: 0 0 8px; display: flex; align-items: center; gap: 8px; } .c16-lpanel h4 .c16-ptag { font-weight: 500; }
.c16-bars { display: grid; gap: 5px; margin-bottom: 8px; }
.c16-bar { display: grid; grid-template-columns: 64px minmax(80px, 150px) minmax(0, 1fr); gap: 2px 10px; align-items: center; font-size: 12.5px; line-height: 1.35; } .c16-bar span { color: var(--rf-muted); }
.c16-track { height: 8px; border-radius: 4px; background: var(--rf-wash2); overflow: hidden; } .c16-track i { display: block; height: 100%; background: var(--rf-ok); } .c16-track.empty { background: transparent; border: 1.5px dashed #aab2c0; height: 9px; }
.c16-bar small { min-width: 0; font-size: 12.5px; color: var(--rf-fg); }
.c16-tests { display: grid; } .c16-t { display: grid; grid-template-columns: minmax(0, 1fr) 82px 92px; gap: 8px; align-items: center; padding: 3px 0; border-bottom: 1px solid #eef0f3; font-size: 12px; }
.c16-t code { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 12px; } .c16-t.is-proof code { font-weight: 700; } .c16-t.is-proof { background: #f1f6fe; box-shadow: -6px 0 0 #f1f6fe; }
.c16-t.hd { color: var(--rf-muted); font-size: 12px; padding-top: 0; } .c16-t .s-pass { color: var(--rf-ok); font-weight: 600; } .c16-t .s-fail { color: var(--rf-bad); font-weight: 600; } .c16-t .s-no { color: var(--rf-muted); font-style: italic; }
.c16-fine { margin-top: 8px; color: var(--rf-muted); font-size: 12.5px; }
.c16-pair { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 10px; }
.c16-card { padding: 9px 11px; border: 1px solid var(--rf-line); border-radius: 6px; background: #fff; font-size: 12.5px; line-height: 1.45; position: relative; } .c16-card h5 { font-size: 12.5px; font-weight: 650; margin: 0 0 3px; }
.c16-card.bad { border-color: #e3aaa5; background: #fdf3f2; } .c16-card.good { border-color: #a5d3b2; background: #f1faf4; } .c16-card.none { border-style: dashed; background: transparent; color: var(--rf-muted); }
.c16-card.is-linked { box-shadow: 0 0 0 2px var(--rf-accent); } .c16-card code { font-size: 12px; word-break: break-word; } .c16-card .trav { margin-top: 5px; padding-top: 5px; border-top: 1px dashed rgba(0, 0, 0, .15); color: var(--rf-muted); }
.c16-kv { display: grid; grid-template-columns: 112px minmax(0, 1fr); gap: 3px 12px; font-size: 12.5px; } .c16-kv dt { color: var(--rf-muted); } .c16-kv dd { margin: 0; min-width: 0; overflow-wrap: anywhere; }
.c16-quote { margin: 0 0 8px; padding: 7px 11px; border-left: 3px solid #d29a1f; background: #fdf6e0; color: #4f3600; font-size: 12.5px; line-height: 1.45; }
.c16-empty { padding: 8px 11px; border: 1px dashed #aab2c0; border-radius: 6px; color: var(--rf-muted); font-size: 12.5px; }

/* decision strip */
.c16-strip { flex: none; position: relative; z-index: 12; padding: 10px 14px 12px; background: #fff; border-top: 1px solid var(--rf-line); box-shadow: 0 -8px 16px -12px rgba(20, 30, 50, .3); }
.c16-sin { display: grid; gap: 7px; padding: 3px; margin: -3px; }
.c16-sq { display: flex; align-items: center; gap: 10px; }
.c16-dtag { flex: none; padding: 1px 9px; border-radius: 10px; background: var(--rf-bad); color: #fff; font-size: 12px; font-weight: 650; } .c16-dtag.soon { background: #94600a; } .c16-dtag.done { background: var(--rf-ok); } .c16-dtag.later { background: #586174; }
.c16-q { flex: 1 1 0; min-width: 0; font-size: 14.5px; font-weight: 650; line-height: 1.3; }
.c16-due { flex: none; font-size: 12px; color: var(--rf-muted); }
.c16-sbtn { flex: none; display: inline-flex; align-items: center; gap: 5px; padding: 3px 10px; border-radius: 5px; border: 1px solid var(--rf-line); background: #fff; font-size: 12.5px; } .c16-sbtn:hover, .c16-sbtn[aria-expanded="true"] { border-color: var(--rf-accent); color: var(--rf-accent); }
.c16-why { color: var(--rf-muted); font-size: 13px; line-height: 1.4; } .c16-whybtn, .c16-sbtn .nw { display: none; }
.c16-cl { display: flex; flex-wrap: wrap; gap: 5px 6px; margin: 0; padding: 0; list-style: none; }   /* the evidence chips wrap and are never cut: the review caveat has to be readable where the decision is made */
.c16-cl li { min-width: 0; max-width: 100%; display: flex; }
.c16-ck { display: flex; align-items: flex-start; gap: 6px; min-width: 0; max-width: 100%; padding: 2px 10px 2px 7px; border-radius: 5px; border: 1px solid #cfe3d6; background: #f1faf4; font-size: 12.5px; line-height: 1.4; text-align: left; }
.c16-ck .rf-ic { margin-top: 2px; color: var(--rf-ok); } .c16-ck > span { min-width: 0; color: var(--rf-muted); } .c16-ck b { font-weight: 650; margin-right: 5px; color: var(--rf-fg); } .c16-ck:hover { border-color: var(--rf-accent); background: #eaf2fe; }
.c16-ck.warn { border-color: #e0bd6c; background: #fdf3d6; } .c16-ck.warn .rf-ic { color: var(--rf-warn); } .c16-ck.warn > span { color: #5b3d00; } .c16-ck.no { border-color: #e3aaa5; background: #fdf3f2; } .c16-ck.no .rf-ic { color: var(--rf-bad); }
.c16-strip .rf-options { grid-template-columns: repeat(3, minmax(0, 1fr)); margin-top: 0; gap: 8px; }
.c16-strip .rf-opt { padding: 7px 11px; border-radius: 6px; gap: 0; min-width: 0; text-align: left; } .c16-strip .rf-opt-l { font-size: 13px; }
.c16-strip .rf-opt-h { font-size: 12.5px; line-height: 1.35; }
.c16-strip .rf-opt.is-rec { border-color: var(--rf-accent); } .c16-strip .rf-opt-l em { color: var(--rf-accent); font-size: 12px; } .c16-strip .rf-opt.is-chosen .rf-opt-l em { color: #fff; }
.c16-oh { display: none; font-size: 12.5px; line-height: 1.4; color: var(--rf-muted); } .c16-oh b { color: var(--rf-fg); font-weight: 650; }
.c16-strip .rf-answered { margin: 0; padding: 6px 10px; border-radius: 6px; background: #eef4fe; color: #173b72; font-size: 12.5px; }
.c16-queue { position: absolute; left: 10px; right: 10px; bottom: calc(100% + 8px); max-height: 320px; overflow: auto; padding: 10px 12px; background: #fff; border: 1px solid var(--rf-line); border-radius: 8px; box-shadow: 0 12px 34px rgba(20, 30, 50, .28); display: grid; gap: 12px; }
.c16-queue h4 { display: flex; align-items: center; gap: 8px; font-size: 13px; font-weight: 650; } .c16-queue h4 span { flex: 1; } .c16-queue .qq { font-weight: 650; font-size: 13px; } .c16-queue .qw { color: var(--rf-muted); font-size: 12.5px; margin: 2px 0 6px; }

/* chat rail and drawer */
.c16-crail { flex: none; width: 28px; display: flex; flex-direction: column; align-items: center; gap: 10px; padding: 10px 0; background: #fff; border-left: 1px solid var(--rf-line); color: var(--rf-muted); z-index: 20; position: relative; }
.c16-crail:hover, .c16-crail[aria-expanded="true"] { background: #e8f0fe; color: var(--rf-accent); }
.c16-crail span { writing-mode: vertical-rl; transform: rotate(180deg); font-size: 12.5px; font-weight: 600; letter-spacing: .02em; } .c16-crail b { min-width: 18px; height: 18px; border-radius: 9px; background: var(--rf-accent); color: #fff; font-size: 12px; display: grid; place-items: center; }
.c16-chat { position: absolute; z-index: 40; top: 0; right: 0; bottom: 0; width: min(390px, 94%); display: flex; flex-direction: column; background: #fff; border-left: 1px solid var(--rf-line); box-shadow: -14px 0 30px -14px rgba(20, 30, 50, .35); transform: translateX(106%); visibility: hidden; transition: transform .22s ease, visibility 0s .22s; }
.c16-chat.is-open { transform: none; visibility: visible; transition: transform .22s ease; }
.c16-chat > header { flex: none; display: flex; align-items: center; gap: 8px; height: 32px; padding: 0 8px 0 12px; background: #f1f3f6; border-bottom: 1px solid var(--rf-line); font-weight: 600; } .c16-chat > header small { font-weight: 400; color: var(--rf-muted); font-size: 12px; margin-right: auto; }
.c16-chat .rf-msg-w { font-size: 12px; }
.c16-chat .th { flex: 1 1 0; min-height: 0; overflow-y: auto; padding: 12px; } .c16-chat form { flex: none; padding: 10px 12px 12px; border-top: 1px solid var(--rf-line); }

.c16-sr { position: absolute; left: 0; bottom: 0; width: 100%; height: 24px; opacity: 0; pointer-events: none; }   /* a live region for screen readers, never painted */

/* status bar */
.c16-sb { flex: none; height: 26px; display: flex; align-items: center; gap: 16px; padding: 0 12px; background: #fff; border-top: 1px solid var(--rf-line); font-size: 12px; color: var(--rf-muted); white-space: nowrap; }
.c16-sbl { display: flex; align-items: center; gap: 7px; min-width: 0; overflow: hidden; text-overflow: ellipsis; flex: 1 1 0; color: var(--rf-fg); } .c16-sbl .rf-ic { color: var(--rf-accent); } .c16-sbl.off .rf-ic { color: #8a92a1; } .c16-sbl b { font-weight: 650; margin-right: 3px; }
.c16-sbk { flex: none; } .c16-sbk kbd { font: 600 12px var(--rf-mono); padding: 0 5px; border: 1px solid var(--rf-line); border-bottom-width: 2px; border-radius: 4px; background: #f6f7f9; color: var(--rf-fg); margin: 0 3px 0 8px; }
.c16-sbr { flex: none; }

/* a scroller that has more above or below fades that edge, so text is never sliced by a hard line */
.c16-log, .c16-lpanel, .c16-rail { --ft: 0px; --fb: 0px; -webkit-mask-image: linear-gradient(to bottom, transparent 0, #000 var(--ft), #000 calc(100% - var(--fb)), transparent 100%); mask-image: linear-gradient(to bottom, transparent 0, #000 var(--ft), #000 calc(100% - var(--fb)), transparent 100%); }
.c16-log.fade-t, .c16-lpanel.fade-t, .c16-rail.fade-t { --ft: 14px; } .c16-log.fade-b, .c16-lpanel.fade-b, .c16-rail.fade-b { --fb: 16px; }

/* wire */
.c16-wire { position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none; z-index: 15; overflow: hidden; }
.c16-rbody.c16-flash::before { content: ""; position: absolute; inset: 0; z-index: 60; pointer-events: none; animation: c16-flash .9s ease-out forwards; } @keyframes c16-flash { 0% { box-shadow: inset 0 0 0 3px var(--rf-accent), inset 0 0 60px rgba(23, 105, 224, .28); } 100% { box-shadow: inset 0 0 0 0 transparent; } }
@media (prefers-reduced-motion: reduce) { .c16-pulse, .c16-rbody.c16-flash::before { animation: none; } .c16-bb, .c16-chat, .c16-pane, .c16-right { transition: none; } }

.rf-layer { display: flex; flex-direction: column; align-items: center; gap: 6px; padding-top: 52px; }   /* toasts stack downward from just under the top bar, over the one-line brief, so they never cover the decision strip or its Undo */
.rf-toast { position: static; transform: none; width: max-content; max-width: min(760px, 92%); padding: 6px 13px; pointer-events: none; z-index: 50; }   /* under the popovers, so it never hides a popover's title */
.rf-pop .rf-skill-mono { font-size: 12px; } .rf-model-row em { font-size: 12px; }   /* the shared popovers sit in this root too, so their small type is raised here */

/* wire: draws on when a selection is made, then stays put */
.c16-wire .c16-w { stroke-dasharray: 1; stroke-dashoffset: 0; animation: c16-draw .5s cubic-bezier(.45, .1, .25, 1) both; }
.c16-wire .c16-wd { animation: c16-fade .2s ease-out .42s both; } .c16-wire .c16-ping { transform-box: fill-box; transform-origin: center; animation: c16-ping .7s ease-out .44s both; }
@keyframes c16-draw { from { stroke-dashoffset: 1; } to { stroke-dashoffset: 0; } } @keyframes c16-fade { from { opacity: 0; } to { opacity: 1; } } @keyframes c16-ping { from { transform: scale(.6); opacity: .9; } to { transform: scale(3); opacity: 0; } }
@media (prefers-reduced-motion: reduce) { .c16-wire .c16-w, .c16-wire .c16-wd, .c16-wire .c16-ping { animation: none; } .c16-wire .c16-ping { display: none; } .c16-bb { transition: none; } }

@container rf (max-width: 1250px) {
  .c16-top { gap: 10px; padding: 0 10px; height: 48px; } .c16-runt, .c16-bb2 { display: none; } .c16-mst { display: none; } .c16-mtt { display: inline; } .c16-brand { gap: 6px; } .c16-brand b { font-size: 13px; }
  .c16-tstat { gap: 9px; } .c16-stepname { display: none; } .c16-sk { gap: 6px; } .c16-sk .rf-skill-mono { width: 23px; height: 23px; } .c16-tmodel { margin-left: auto; }
  .c16-bbg > div { padding: 10px 14px; } .c16-nl { column-gap: 24px; }
  .c16-rail { width: 140px; } .c16-t { grid-template-columns: minmax(0, 1fr) 76px 70px; } .c16-rt em { display: none; } .c16-lpanel { padding: 10px 12px; } .c16-sbk { display: none; }
}
@container c16l (max-width: 499px) { .c16-wide { display: none; } }
@container c16l (max-width: 460px) { .c16-sart { display: none; } .c16-step { padding-top: 4px; padding-bottom: 4px; } .c16-runsum { padding: 8px 12px 6px; } .c16-ev { padding-left: 12px; } }
@container c16r (max-width: 780px) {   /* the strip follows the width of its own pane, so dragging the divider adapts it too */
  .c16-strip { padding: 8px 12px 10px; } .c16-sin { gap: 6px; max-height: 36cqh; overflow-y: auto; } .c16-q { font-size: 14px; }
  .c16-why { display: none; } .c16-strip.show-why .c16-why { display: block; } .c16-whybtn { display: inline-flex; } .c16-due, .c16-sbtn .wd { display: none; } .c16-sbtn .nw { display: inline; }
  .c16-strip .rf-opt { padding: 6px 9px; position: relative; } .c16-sin > .rf-options { margin-top: 5px; } .c16-sin > .rf-options .rf-opt-h { display: none; } .c16-oh { display: block; }
  .c16-strip .rf-opt-l em { position: absolute; top: -9px; right: 8px; padding: 0 6px; border: 1px solid var(--rf-accent); border-radius: 8px; background: #fff; font-size: 12px; line-height: 15px; margin: 0; }
  .c16-strip .rf-opt.is-chosen .rf-opt-l em { color: var(--rf-accent); }
}
@container c16r (max-width: 600px) { .c16-bar { grid-template-columns: 58px minmax(40px, 1fr); } .c16-bar small { grid-column: 1 / -1; } }   /* a narrow result column: the bar's sentence drops under it instead of being squeezed into a sliver */
@container c16r (max-width: 520px) {   /* the result column squeezed to a sliver (left pane maximised, or the divider dragged far right): the question gets its own full row and the options stack */
  .c16-sq { flex-wrap: wrap; row-gap: 6px; } .c16-sq > .c16-q { order: 5; flex: 1 1 100%; } .c16-sq > .c16-sbtn:first-of-type { margin-left: auto; }
  .c16-strip .rf-options { grid-template-columns: minmax(0, 1fr); gap: 7px; }
  .c16-diffpane .c16-pmeta > b, .c16-diffpane .c16-pmeta > span:nth-child(2) { display: none; }
}
@container rf (max-height: 780px) {   /* a short window: every row of chrome gives a little, so the diff keeps its lines and all four result tabs stay in view */
  .c16-rt { padding-top: 1px; padding-bottom: 1px; } .c16-rt b { line-height: 15px; } .c16-rt span { line-height: 14px; } .c16-rt em { top: 3px; }
  .c16-strip { padding: 7px 12px 8px; } .c16-sin { gap: 5px; } .c16-cl { gap: 4px 6px; } .c16-ck { padding-top: 1px; padding-bottom: 1px; line-height: 1.35; }
  .c16-strip .rf-opt { padding-top: 5px; padding-bottom: 5px; } .c16-strip .rf-answered { padding: 3px 9px; line-height: 1.35; } .c16-sq { min-height: 24px; }
}
.c16.is-max-left .c16-sin { max-height: none; }   /* with the result panes folded there is room, so the whole decision shows without scrolling */
`,
  mount: function (root, ctx) {
    var esc = ctx.esc, ui = ctx.ui, icon = ctx.icon;
    var TABS = [['checks', 'Checks', 5], ['proof', 'Proof', 7], ['review', 'Review', 6], ['candidate', 'Candidate', 7]];
    var TABNAME = { checks: 'Checks', proof: 'Proof', review: 'Review', candidate: 'Candidate' };
    var STATE_WORD = { done: 'done', current: 'in progress', stopped: 'stopped', pending: 'waiting', notreached: 'not reached' };
    var STEP_TAG = { 1: 'read', 2: 'plan', 3: 'test', 4: 'diff', 5: 'checks', 6: 'review', 7: 'commit' };
    var CK = { 'Checks': [5, null], 'Proof of fix': [7, { tab: 'proof', hunks: [] }], 'Independent review': [6, null], 'Scope': [2, null], 'Main unchanged': [7, null] };
    var VF0 = ctx.size().w && ctx.size().w <= 1250 ? 0.40 : 0.38;   // a small window gives the run list a little more room
    var U = 20;   // one diff line. Every row in the diff is a whole number of these.
    var S = { L: { step: 0, pin: null }, R: { step: 0, pin: null }, tab: 'checks', link: true, peek: { step: 0, el: null, scroller: null }, brief: false, chat: false, queue: false, why: false, acc: { numbers: false, older: false }, max: null, hrov: null, vf: VF0, dk: null, k: 8, scenario: '', fresh: 0, ann: '' };   // dk: diff height in lines once the user drags the divider, otherwise the engine sizes it
    var v = null, chatCount = -1;
    var q = function (sel, el) { return (el || root).querySelector(sel); };
    var qa = function (sel, el) { return Array.prototype.slice.call((el || root).querySelectorAll(sel)); };
    function put(node, html) {   // redraw only what changed, so focus, hover and popover anchors survive an unrelated update; a focused control that is redrawn gets its focus back
      if (node.__h === html) return false; node.__h = html;
      var fa = root.getRootNode().activeElement, k = fa && node.contains(fa) ? focusKey(fa) : '';
      node.innerHTML = html;
      if (k) { var nf = q(k, node); if (nf) nf.focus({ preventScroll: true }); }
      return true;
    }

    root.innerHTML = '<div class="c16">' +
      '<header class="c16-top"></header>' +
      '<section class="c16-brief"><button type="button" class="c16-bh" data-c16="brief" aria-expanded="false" aria-controls="c16-bb"></button><div class="c16-bb" id="c16-bb"></div></section>' +
      '<div class="c16-main"><div class="c16-work">' +
        '<section class="c16-pane c16-left" aria-label="Active run"><div class="c16-ph" data-c16-max="left"></div><div class="c16-lbody">' +
          '<div class="c16-runsum"></div><div class="c16-stepshead"><span>Steps</span><em class="c16-hint">Select one to open what it produced</em><button type="button" class="c16-follow" data-c16="follow" hidden></button></div><ol class="c16-steps"></ol>' +
          '<div class="c16-loghead"><span>Event log</span><em>Click a line to jump to it</em></div><div class="c16-log" role="list" aria-label="Event log"></div><div class="c16-accs"></div>' +
        '</div></section>' +
        '<div class="c16-vd" role="separator" aria-orientation="vertical" aria-valuemin="0" aria-valuemax="100" tabindex="0" aria-label="Resize the run and result panes. Arrow keys move it, Home resets."><span class="c16-grip"></span>' +
          '<button type="button" class="c16-chain" data-c16="link" aria-pressed="true" aria-label="Link the panes" title="Linked. Click to unlink (L)">' + icon('link', 13) + '</button></div>' +
        '<section class="c16-right"><div class="c16-rbody" data-rf="evidence-view">' +
          '<section class="c16-pane c16-diffpane" aria-label="Diff"><div class="c16-ph" data-c16-max="diff"></div><div class="c16-files"></div><div class="c16-dscroll"></div></section>' +
          '<div class="c16-hd" role="separator" aria-orientation="horizontal" aria-valuemin="0" aria-valuemax="100" tabindex="0" aria-label="Resize the diff and the checks. Arrow keys move it, Home resets."><span class="c16-grip"></span></div>' +
          '<section class="c16-pane c16-lowpane" aria-label="Checks, proof and review"><div class="c16-ph" data-c16-max="lower"></div><div class="c16-lowbody"><div class="c16-rail" role="tablist" aria-orientation="vertical" aria-label="Result sections"></div><div class="c16-lpanel" role="tabpanel"></div></div></section>' +
          '<aside class="c16-chat" aria-label="Chat"><header>' + icon('chat', 15) + 'Chat <small>Simulated replies. No model is called.</small><button type="button" class="c16-pbtn" data-c16="chat" aria-label="Close chat (Esc)">' + icon('x', 14) + '</button></header><div class="th"></div>' + ui.chatForm('Ask RockFlow about this run') + '</aside>' +
        '</div><aside class="c16-strip" data-rf="decision" aria-label="Decision waiting for you"></aside></section>' +
      '</div><button type="button" class="c16-crail" data-c16="chat" aria-expanded="false" aria-label="Open chat (C)">' + icon('chat', 17) + '<span>Chat</span></button></div>' +
      '<footer class="c16-sb"><span class="c16-sbl" aria-live="polite"></span><span class="c16-sbk"><kbd>[</kbd><kbd>]</kbd>step<kbd>L</kbd>link<kbd>B</kbd>brief<kbd>D</kbd>decision<kbd>C</kbd>chat<kbd>Esc</kbd>back</span><span class="c16-sbr"></span><span class="c16-sr" role="status" aria-live="polite"></span></footer>' +
      '<svg class="c16-wire" aria-hidden="true"></svg></div>';
    var el = {
      app: q('.c16'), top: q('.c16-top'), brief: q('.c16-brief'), bh: q('.c16-bh'), bb: q('.c16-bb'), left: q('.c16-left'), lbody: q('.c16-lbody'), right: q('.c16-right'), rbody: q('.c16-rbody'),
      vd: q('.c16-vd'), hd: q('.c16-hd'), work: q('.c16-work'), diffpane: q('.c16-diffpane'), lowpane: q('.c16-lowpane'), dscroll: q('.c16-dscroll'), files: q('.c16-files'), rail: q('.c16-rail'),
      lpanel: q('.c16-lpanel'), strip: q('.c16-strip'), chat: q('.c16-chat'), crail: q('.c16-crail'), wire: q('.c16-wire'), log: q('.c16-log'), steps: q('.c16-steps'), sbl: q('.c16-sbl'), chain: q('.c16-chain'), follow: q('.c16-follow'), hint: q('.c16-hint')
    };
    q('.c16-sbr').textContent = ctx.copy.sim;
    var rawToast = ctx.toast;   // an answer already shows its consequence in the strip, so the kernel's toast would only repeat it over the top bar
    ctx.toast = function (msg, tone) { var seen = ctx.view().decisions.some(function (d) { return d.answeredOption && d.answeredOption.consequence === msg; }); if (!seen) rawToast.call(ctx, msg, tone); };

    /* ---------- keep keyboard focus across re-renders (Esc and the arrow keys only work while the root has focus) ---------- */
    function focusKey(f) {
      if (!f || !f.getAttribute) return '';
      var a = function (n) { return f.getAttribute(n); };
      if (a('data-option')) return '[data-decision="' + a('data-decision') + '"][data-option="' + a('data-option') + '"]';
      if (a('data-file')) return '[data-c16="file"][data-file="' + a('data-file') + '"]';
      if (a('data-skill') && a('data-act') === 'skill-info') { var hk = f.closest('.c16-hunk'); return (hk ? '.c16-hunk[data-hunk="' + hk.getAttribute('data-hunk') + '"] ' : '') + '[data-act="skill-info"][data-skill="' + a('data-skill') + '"]'; }
      if (a('data-c16')) return '[data-c16="' + a('data-c16') + '"]' + (a('data-v') ? '[data-v="' + a('data-v') + '"]' : '');
      if (a('data-step')) return '.c16-step[data-step="' + a('data-step') + '"]';
      if (a('data-tab')) return '.c16-rt[data-tab="' + a('data-tab') + '"]';
      if (a('data-ev')) return '.c16-ev[data-ev="' + a('data-ev') + '"]';
      if (a('data-act')) return '[data-act="' + a('data-act') + '"]';
      return '';
    }
    function withFocus(box, fn) {
      var fa = root.getRootNode().activeElement, k = fa && box.contains(fa) ? focusKey(fa) : '';
      fn();
      if (k) { var nf = q(k, box); if (!nf && box === el.strip) nf = q('.rf-opt.is-rec', box); if (nf) nf.focus({ preventScroll: true }); }
    }

    /* ---------- what each step produced ---------- */
    function hunkStep(id) { return id === 'trebook-1' ? 3 : 4; }
    function allHunks() { var o = []; v.diff.files.forEach(function (f) { f.hunks.forEach(function (h) { o.push({ id: h.id, file: f.path, step: hunkStep(h.id), h: h }); }); }); return o; }
    function artifacts(step) {
      var a = { hunks: [], tab: null, files: false };
      if (step === 2) a.files = true;
      if (step === 3 || step === 4) a.hunks = allHunks().filter(function (h) { return h.step === step; }).map(function (h) { return h.id; });
      a.tab = { 3: 'proof', 5: 'checks', 6: 'review', 7: 'candidate' }[step] || null;
      return a;
    }
    function focusOf(sel) {
      if (!sel.step) return { hunks: [], tab: null, files: false, step: 0, pin: false };
      var a = sel.pin ? { hunks: sel.pin.hunks || [], tab: sel.pin.tab || null, files: !!sel.pin.files } : artifacts(sel.step);
      var have = {}; allHunks().forEach(function (h) { have[h.id] = 1; });
      a.hunks = a.hunks.filter(function (id) { return have[id]; }); a.step = sel.step; a.pin = !!sel.pin;
      return a;
    }
    function evPin(e, i) {
      var t = e.text, p = { ev: i, hunks: [], tab: null, files: false };
      if (e.step === 2) p.files = true;
      else if (e.step === 3) { p.hunks = ['trebook-1']; if (/fails on main/.test(t)) p.tab = 'proof'; }
      else if (e.step === 4) {
        if (/next-sailing lookup/.test(t)) p.hunks = ['rebook-1'];
        else if (/waitlist position/.test(t)) p.hunks = ['rebook-2'];
        else if (/Editing booking\/rebook\.py/.test(t)) p.hunks = ['rebook-0', 'rebook-1', 'rebook-2'];
        else if (/Created booking\/waitlist|join\(\) written/.test(t)) p.hunks = ['waitlist-1'];
        else if (/position\(\) and leave/.test(t)) p.hunks = ['waitlist-2', 'events-1'];
        else if (/policies\.md/.test(t)) p.hunks = ['docs-1', 'twait-1'];
        else p.hunks = artifacts(4).hunks;
      } else if (e.step === 5) p.tab = 'checks';
      else if (e.step === 6) p.tab = /Proof of fix/.test(t) ? 'proof' : 'review';
      else if (e.step === 7) p.tab = 'candidate';
      return p;
    }
    function jumpText(n) {
      var cnt = artifacts(n).hunks.length, ev = v.evidence;
      return {
        1: 'Wrote nothing, so there is no result to jump to.',
        2: 'Marks the six planned files in the diff.',
        3: 'Jumps to the failing test hunk and the proof "before".',
        4: 'Jumps to ' + cnt + (cnt === 1 ? ' hunk' : ' hunks') + ' in the diff.',
        5: 'Jumps to the checks. ' + (v.scenario === 'ready' ? ev.checks.candidate.passed + ' of ' + ev.checks.candidate.total + ' pass.' : (v.scenario === 'interrupted' ? 'They never finished.' : 'Not run yet.')),
        6: 'Jumps to the review. ' + (v.scenario === 'ready' ? ev.review.statusLabel + '.' : 'Not started.'),
        7: v.scenario === 'ready' ? 'Jumps to the proof pair and the candidate commit.' : 'Not reached. Jumps to the candidate facts. No commit is recorded yet.'
      }[n];
    }
    function stepEl(n) { return q('.c16-step[data-step="' + n + '"]'); }

    /* ---------- selection ---------- */
    function select(side, step, pin) {
      var other = side === 'L' ? 'R' : 'L', sel = { step: step, pin: pin || null };
      S[side] = sel;
      if (S.link) S[other] = { step: step, pin: pin || null };
      if (S.link || side === 'R') { var f = focusOf(S.R); if (f.tab) S.tab = f.tab; }
      S.hrov = null; S.fresh = Date.now(); applyFocus(true);
    }
    function pickTab(tab) {
      var step = tab === 'proof' ? (S.R.step === 3 || !v.evidence.proof.after.recorded ? 3 : 7) : { checks: 5, review: 6, candidate: 7 }[tab];
      var pin = tab === 'proof' && step === 7 ? { tab: 'proof', hunks: [] } : null;   // step 3 already points at the failing test and the proof "before"
      S.tab = tab; select('R', step, pin);
    }
    function stepBy(d) {
      var n = (S.L.step || v.run.stepNo) + d; if (n < 1 || n > 7) return;
      select('L', n, null);
    }
    function resetFocus() {
      var n = v.run.stepNo; S.L = { step: n, pin: null }; S.R = { step: n, pin: null }; var f = focusOf(S.R); S.tab = f.tab || (v.scenario === 'ready' ? 'candidate' : 'checks');
      S.peek = { step: 0, el: null, scroller: null };
      el.dscroll.scrollTop = 0; el.log.scrollTop = 0; el.lpanel.scrollTop = 0;
    }
    function setLink(on) {
      S.link = on;
      if (on) { S.R = { step: S.L.step, pin: S.L.pin }; var f = focusOf(S.R); if (f.tab) S.tab = f.tab; }
      else clearPeek();
      if (on) S.fresh = Date.now();
      applyFocus(on);
    }

    /* ---------- scrolling helpers ---------- */
    var instant = false;
    function smooth() { return !instant && !v.frozen && !ctx.static && !(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches); }
    function motionOK() { return !v.frozen && !ctx.static && !(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches); }
    function toTop(scroller, target, pad) {
      var r = ctx.rectOf(target), s = ctx.rectOf(scroller), max = scroller.scrollHeight - scroller.clientHeight;
      var top = Math.max(0, Math.min(max, scroller.scrollTop + (r.y - s.y) - pad));
      if (scroller === el.dscroll) top = Math.min(max, Math.round(top / U) * U);   // the diff only ever rests on a line boundary
      if (Math.abs(top - scroller.scrollTop) < 2) return;
      if (smooth() && scroller.scrollTo) scroller.scrollTo({ top: top, behavior: 'smooth' }); else scroller.scrollTop = top;
    }
    function ensure(scroller, target, pad) {
      var r = ctx.rectOf(target), s = ctx.rectOf(scroller);
      if (r.y >= s.y + pad && r.y + r.h <= s.y + s.h - pad) return;
      toTop(scroller, target, pad + 4);
    }

    /* ---------- the focus: classes, scrolling, status ---------- */
    function applyFocus(scroll) {
      var fl = focusOf(S.L), fr = focusOf(S.R), ps = S.peek.step, cur = v.run.stepNo;
      qa('.c16-step').forEach(function (b) {
        var n = +b.getAttribute('data-step');
        b.classList.toggle('is-sel', n === S.L.step); b.classList.toggle('is-peek', S.link && S.peek.el !== null && n === ps && n !== S.L.step);
        b.tabIndex = n === (S.L.step || cur) ? 0 : -1; if (n === S.L.step) b.setAttribute('aria-current', 'step'); else b.removeAttribute('aria-current');
      });
      qa('.c16-ev').forEach(function (b) {
        var i = +b.getAttribute('data-ev'), e = v.run.events[i];
        b.classList.toggle('is-step', !!S.L.step && e.step === S.L.step); b.classList.toggle('is-pin', !!(S.L.pin && S.L.pin.ev === i));
      });
      var hunkFiles = {};
      qa('.c16-hunk').forEach(function (h) {
        var id = h.getAttribute('data-hunk'), on = fr.hunks.indexOf(id) >= 0;
        h.classList.toggle('is-linked', on); h.classList.toggle('is-pin', on && fr.pin && fr.hunks.length === 1);
        h.classList.toggle('is-dim', fr.hunks.length > 0 && !on);
        if (on) hunkFiles[h.closest('.c16-file').getAttribute('data-path')] = 1;
      });
      rove(fr);
      qa('.c16-file').forEach(function (f) { f.classList.toggle('is-linked', !!fr.files || !!hunkFiles[f.getAttribute('data-path')]); });
      qa('.c16-fc').forEach(function (c) { var p = c.getAttribute('data-file'); c.classList.toggle('is-linked', !!fr.files || !!hunkFiles[p]); });
      var pl = q('.c16-planned'); if (pl) pl.classList.toggle('is-linked', !!fr.files);
      qa('.c16-rt').forEach(function (t) { var id = t.getAttribute('data-tab'); t.classList.toggle('is-linked', fr.tab === id); t.setAttribute('aria-selected', S.tab === id ? 'true' : 'false'); t.tabIndex = S.tab === id ? 0 : -1; });
      renderLowerPanel(fr);
      el.follow.hidden = !S.L.step || S.L.step === cur; el.hint.hidden = !el.follow.hidden; el.follow.textContent = 'Back to step ' + cur;
      el.chain.setAttribute('aria-pressed', S.link ? 'true' : 'false'); el.chain.title = S.link ? 'Linked. Click to unlink (L)' : 'Unlinked. Click to link again (L)'; el.chain.setAttribute('aria-label', S.link ? 'Panes are linked. Unlink them' : 'Panes are unlinked. Link them');
      el.sbl.className = 'c16-sbl' + (S.link ? '' : ' off'); el.sbl.innerHTML = icon('link', 14) + describe(fl);
      if (scroll) aim(false);
      roveLog(); drawWire();
    }
    function roveLog() {   // the one event line in the Tab order is a line that is in view, so Tab never scrolls the log away from what the link just showed
      var evs = qa('.c16-ev'), fa = root.getRootNode().activeElement; if (!evs.length || (fa && fa.classList && fa.classList.contains('c16-ev'))) return;
      var s = ctx.rectOf(el.log), pick = S.L.pin && S.L.pin.ev !== undefined ? S.L.pin.ev : -1;
      for (var i = 0; pick < 0 && i < evs.length; i++) { var r = ctx.rectOf(evs[i]); if (r.y >= s.y - 1 && r.y + r.h <= s.y + s.h + 1) pick = i; }
      evs.forEach(function (b, j) { b.tabIndex = j === Math.max(pick, 0) ? 0 : -1; });
    }
    function rove(fr) {   // one hunk at a time is in the Tab order (with its skill chips); the arrow keys walk the rest
      var all = qa('.c16-hunk'), id = S.hrov, ok = all.some(function (h) { return h.getAttribute('data-hunk') === id; });
      if (!ok) id = (fr.hunks[0]) || (all[0] ? all[0].getAttribute('data-hunk') : '');
      all.forEach(function (h) { var on = h.getAttribute('data-hunk') === id; qa('.c16-hsel, .c16-hsk .rf-skill', h).forEach(function (b) { b.tabIndex = on ? 0 : -1; }); });
    }
    function aim(now) {   // bring both sides to what is selected. now: no smooth scrolling (used when the layout moved under a still selection)
      var fr = focusOf(S.R), keep = instant;
      if (S.L.step) { instant = true; var b = stepEl(S.L.step); if (b) ensure(el.lbody, b, 4); var pinned = S.L.pin && S.L.pin.ev !== undefined ? q('.c16-ev[data-ev="' + S.L.pin.ev + '"]') : null, grp = qa('.c16-ev.is-step'); if (pinned) ensure(el.log, pinned, 4); else if (grp.length) { ensure(el.log, grp[grp.length - 1], 4); ensure(el.log, grp[0], 4); } if (v.scenario === 'running' && !pinned && S.L.step === v.run.stepNo) el.log.scrollTop = el.log.scrollHeight;   /* the live step follows the tail, so the "still running" line is never half hidden */ snapLog(); instant = keep; }
      if (S.R.step) {
        instant = now || keep;
        var t = fr.hunks.length ? q('.c16-hunk[data-hunk="' + fr.hunks[0] + '"]') : null, later = t && t.previousElementSibling && t.previousElementSibling.classList.contains('c16-hunk');
        if (t) toTop(el.dscroll, later ? t : t.closest('.c16-file'), later ? 20 : 0);
        else if (fr.files) toTop(el.dscroll, q('.c16-file'), 0);
        if (fr.tab) { var tt = q('.c16-rt[data-tab="' + fr.tab + '"]'); if (tt) ensure(el.rail, tt, 2); }
        instant = keep;
      }
      drawWire();
    }
    function fade(n) { n.classList.toggle('fade-t', n.scrollTop > 2); n.classList.toggle('fade-b', n.scrollTop + n.clientHeight < n.scrollHeight - 2); }
    function fadeAll() { fade(el.log); fade(el.lpanel); fade(el.rail); }
    function snapLog() {   // never leave a half-hidden line at the top edge
      var lg = el.log; lg.style.paddingBottom = '';
      var s = ctx.rectOf(lg), lines = qa('.c16-ev'), top = s.y + 4, max = lg.scrollHeight - lg.clientHeight;
      for (var i = 0; i < lines.length; i++) {
        var r = ctx.rectOf(lines[i]);
        if (r.y < top - 1 && r.y + r.h > top + 1) {
          var fwd = (r.y + r.h) - top, extra = lg.scrollTop + fwd - max;   // already at the end: a little room under the last line lets the sliver scroll away, instead of leaving "of the proof." orphaned under the fade
          if (extra > 0) lg.style.paddingBottom = (4 + Math.ceil(extra)) + 'px';
          lg.scrollTop += fwd;
          break;
        }
      }
    }
    function describe(f) {
      if (!S.link) return '<b>Unlinked.</b> Each side browses on its own. Press L to link them again.';
      if (!S.L.step) return '<b>Linked.</b> Select a step, a log line or a hunk.';
      var st = v.steps[S.L.step - 1], bits = [];
      if (f.hunks.length) bits.push(f.hunks.length + (f.hunks.length === 1 ? ' hunk' : ' hunks') + ' in the diff');
      if (f.files) bits.push('the planned files');
      if (f.tab) bits.push('the ' + TABNAME[f.tab] + ' tab');
      return '<b>Linked.</b> Step ' + st.n + ' ' + esc(st.short) + (bits.length ? ' points at ' + bits.join(' and ') + '.' : ' wrote nothing, so there is nothing to jump to.');
    }

    /* ---------- the wire between the two panes ---------- */
    function anchorR(t) {   // {el, scroller} -> {x, y, off}
      var r = ctx.rectOf(t.el); if (!r.w) return null;
      var y = r.y + Math.min(r.h, 26) / 2, off = '';
      if (t.scroller) { var s = ctx.rectOf(t.scroller); if (y < s.y + 8) { y = s.y + 8; off = 'up'; } else if (y > s.y + s.h - 8) { y = s.y + s.h - 8; off = 'down'; } }
      return { x: r.x, y: y, off: off };
    }
    function rightTargets(f) {
      var o = [];
      if (f.hunks.length) { var h = q('.c16-hunk[data-hunk="' + f.hunks[0] + '"] .c16-hh'); if (h) o.push({ el: h, scroller: el.dscroll }); }
      if (f.tab && (S.tab === f.tab || !f.hunks.length)) { var t = q('.c16-rt[data-tab="' + f.tab + '"]'); if (t) o.push({ el: t, scroller: el.rail }); }
      if (f.files && !o.length) o.push({ el: el.files, scroller: null });
      return o;
    }
    function drawWire() {
      var out = '';
      var age = S.fresh ? Date.now() - S.fresh : 1e9, grow = age < 560 && motionOK();
      if (S.link && !S.chat && !S.queue && !S.brief && !S.max) {
        var lb = ctx.rectOf(el.lbody);
        var segs = [];
        var row = S.L.step ? stepEl(S.L.step) : null;
        if (row) rightTargets(focusOf(S.R)).forEach(function (t) { segs.push({ row: row, t: t, peek: false }); });
        if (S.peek.step && (S.peek.el || S.peek.step !== S.L.step)) {
          var prow = stepEl(S.peek.step);
          var pts = S.peek.el ? [{ el: S.peek.el, scroller: S.peek.scroller }] : rightTargets(focusOf({ step: S.peek.step, pin: null })).slice(0, 1);
          if (prow) pts.forEach(function (t) { segs.push({ row: prow, t: t, peek: true }); });
        }
        segs.forEach(function (sg) {
          var sr = ctx.rectOf(sg.row), a = anchorR(sg.t); if (!a || !sr.w) return;
          var x1 = sr.x + sr.w - 2, y1 = Math.max(lb.y + 8, Math.min(lb.y + lb.h - 8, sr.y + sr.h / 2)), x2 = a.x, y2 = a.y, dx = Math.min(40, Math.max(14, (x2 - x1) * 0.5));
          var d = 'M' + x1 + ' ' + y1 + ' C' + (x1 + dx) + ' ' + y1 + ' ' + (x2 - dx) + ' ' + y2 + ' ' + x2 + ' ' + y2;
          var gr = grow && !sg.peek, cls = gr ? ' class="c16-w" pathLength="1" style="animation-delay:-' + age + 'ms"' : '', dcls = gr ? ' class="c16-wd" style="animation-delay:' + (420 - age) + 'ms"' : '';
          out += '<path d="' + d + '" fill="none" stroke="#fff" stroke-width="' + (sg.peek ? 4 : 6) + '" stroke-linecap="round" opacity=".85"' + cls + '/>' +
            '<path d="' + d + '" fill="none" stroke="#1769e0" stroke-width="' + (sg.peek ? 1.5 : 2.25) + '" stroke-linecap="round"' + (sg.peek ? ' stroke-dasharray="5 4" opacity=".8"' : '') + cls + '/>' +
            '<circle cx="' + x1 + '" cy="' + y1 + '" r="4" fill="#1769e0" stroke="#fff" stroke-width="1.5"/>';
          if (a.off) out += '<path d="M' + (x2 + 2) + ' ' + (y2 + (a.off === 'up' ? 6 : -6)) + ' l6 ' + (a.off === 'up' ? -9 : 9) + ' l6 ' + (a.off === 'up' ? 9 : -9) + ' z" fill="#1769e0" stroke="#fff" stroke-width="1.2"' + dcls + '/>';
          else out += '<circle cx="' + x2 + '" cy="' + y2 + '" r="4.5" fill="#fff" stroke="#1769e0" stroke-width="2.25"' + dcls + '/>' + (gr ? '<circle cx="' + x2 + '" cy="' + y2 + '" r="5" fill="none" stroke="#1769e0" stroke-width="2" class="c16-ping" style="animation-delay:' + (440 - age) + 'ms"/>' : '');
        });
      }
      el.wire.innerHTML = out; fadeAll();
    }
    function setPeek(p) {
      if (S.peek.step === p.step && S.peek.el === p.el) return;
      S.peek = p;
      qa('.c16-step').forEach(function (b) { var n = +b.getAttribute('data-step'); b.classList.toggle('is-peek', S.link && p.el !== null && n === p.step && n !== S.L.step); });
      drawWire();
    }
    function clearPeek() { if (S.peek.step) setPeek({ step: 0, el: null, scroller: null }); }

    /* ---------- syntax colour (Python only; Markdown gets headings) ---------- */
    var RE = /("""[^"]*"""|"[^"]*"|'[^']*')|(#.*$)|\b(def|class)(\s+)([A-Za-z_]\w*)|\b(return|if|else|elif|import|from|not|in|is|None|True|False|self|for|while|with|as|raise|pass|and|or|lambda)\b|\b(\d+)\b/g;
    function hl(text, py) {
      if (!py) return /^#{1,3} /.test(text) ? '<span class="h">' + esc(text) + '</span>' : esc(text);
      var out = '', last = 0, m; RE.lastIndex = 0;
      while ((m = RE.exec(text))) {
        out += esc(text.slice(last, m.index));
        if (m[1]) out += '<span class="s">' + esc(m[1]) + '</span>'; else if (m[2]) out += '<span class="c">' + esc(m[2]) + '</span>';
        else if (m[3]) out += '<span class="k">' + m[3] + '</span>' + m[4] + '<span class="f">' + esc(m[5]) + '</span>';
        else if (m[6]) out += '<span class="k">' + m[6] + '</span>'; else out += '<span class="n">' + m[7] + '</span>';
        last = RE.lastIndex;
      }
      return out + esc(text.slice(last));
    }
    function lineRows(lines, start, py, isNew) {
      var o = start, n = start;
      return lines.map(function (l) {
        var k = l[0], kind = k === '+' ? 'add' : (k === '-' ? 'del' : 'ctx'), num = k === '+' ? n++ : (k === '-' ? o++ : (o++, n++));
        return '<div class="c16-dl ' + kind + '"><i>' + num + '</i><b>' + (k === ' ' ? '' : k) + '</b><code>' + hl(l[1], py) + '</code></div>';
      }).join('');
    }

    /* ---------- renderers ---------- */
    function maxBtn(m) { var on = S.max === m; return '<button type="button" class="c16-pbtn" data-c16="max" data-v="' + m + '" aria-pressed="' + on + '" aria-label="' + (on ? 'Restore the pane' : 'Maximise the pane') + ' (or double-click its title)" title="' + (on ? 'Restore' : 'Maximise (double-click the title)') + '">' + icon(on ? 'collapse' : 'expand', 14) + '</button>'; }
    function paneTab(ic, title, extra) { return '<span class="c16-ptab">' + icon(ic, 14) + '<b>' + title + '</b>' + (extra || '') + '</span>'; }
    function skillMono(s, r) {
      var tip = s.name + (s.applied ? ', applied to run ' + r.num : (s.queued ? ', available, queued for the next run' : ', available, not applied'));
      return '<button type="button" class="rf-skill sm ' + (s.applied ? 'is-applied' : 'is-available') + (s.queued && !s.applied ? ' is-queued' : '') + '" data-rf="skill" data-act="skill-info" data-skill="' + esc(s.id) + '" title="' + esc(tip) + '" aria-label="' + esc(tip) + '" aria-haspopup="dialog"><span class="rf-skill-mono">' + esc(s.mono) + '</span></button>';
    }
    function renderTop() {
      var r = v.run, sc = v.scenario, m = v.models, appl = v.skills.filter(function (s) { return s.applied; }), avail = v.skills.filter(function (s) { return !s.applied; }), queued = avail.filter(function (s) { return s.queued; }).length;
      var stepHtml = '<b>' + (sc === 'interrupted' ? 'Stopped at step ' : 'Step ') + r.stepNo + '</b> of 7<span class="c16-stepname">' + esc(r.step.short) + '</span>';
      var clockTip = sc === 'running' ? 'Elapsed, still counting' : (sc === 'interrupted' ? 'Elapsed. The clock stopped at the last heartbeat.' : 'Elapsed, final');
      var topHtml = '<div class="c16-brand"><span class="c16-logo">RF</span><b>' + esc(v.project.name) + '</b></div>' +
        '<div class="c16-runt"><code>' + esc(r.num) + '</code><span>' + esc(r.title) + '</span></div>' +
        '<div class="c16-tstat">' + ui.statusChip(v) + '<span class="c16-stepind" data-rf="step">' + stepHtml + '</span><span class="c16-clock" title="' + clockTip + '">' + icon('clock', 14) + '<span data-rf="elapsed"></span></span></div>' +
        '<div class="c16-tmodel"><div class="c16-mcell">' + ui.modelChip(v) + '<span class="c16-rev" title="' + esc(r.reviewer.name) + ' reviews run ' + esc(r.num) + '. The reviewer is always a different model from the writer.">' + esc(r.reviewer.name) + ' reviews</span></div>' + (m.changed ? '<span class="c16-next">next run: ' + esc(m.next.name) + '</span>' : '') + '</div>' +
        '<div class="c16-sk" role="group" aria-label="Skills"><div class="c16-skg"><span class="c16-skc"><b>Skills</b> applied ' + appl.length + '</span><span class="c16-skm">' + appl.map(function (s) { return skillMono(s, r); }).join('') + '</span></div><i class="c16-sep"></i>' +
        '<div class="c16-skg"><span class="c16-skc">available ' + avail.length + (queued ? ', ' + queued + ' queued' : '') + '</span><span class="c16-skm">' + avail.map(function (s) { return skillMono(s, r); }).join('') + '</span></div></div>' +
        '<button type="button" class="c16-show" data-rf-open="evidence" data-c16="show">' + icon('evidence', 15) + 'Show result</button>';
      put(el.top, topHtml); q('[data-rf="elapsed"]', el.top).textContent = r.elapsedText;
    }
    function renderBrief() {
      var b = v.brief, n = v.notes, hyp = n.filter(function (x) { return x.kind === 'hypothesis'; }).length;
      el.brief.classList.toggle('is-open', S.brief); el.bh.setAttribute('aria-expanded', String(S.brief));
      el.bh.innerHTML = icon('project', 15) + '<b>Project brief</b><span class="c16-bq" title="' + esc(b.request) + '">' + esc(b.request) + '</span><span class="c16-bc">' + b.constraints.length + ' constraints</span><span class="c16-bc">' + b.done.length + ' done when</span><span class="c16-bc">' + n.length + ' notes' + (hyp ? ', ' + hyp + ' unverified' : '') + '</span>' +
        '<span class="c16-bb2"><code>main ' + esc(v.project.baseCommit) + '</code> ' + v.project.baseChecks + ' of ' + v.project.baseChecks + ' checks pass</span>' + icon(S.brief ? 'chevron-up' : 'chevron-down', 14);
      var order = { fact: 0, hypothesis: 1, rejected: 2, issue: 3, preference: 4 };
      var notes = n.slice().sort(function (a, c) { return order[a.kind] - order[c.kind]; }).map(function (x) { return '<div class="c16-note"><span class="c16-kind ' + x.kind + '">' + (x.kind === 'hypothesis' ? 'hypothesis' : x.kind) + '</span><span>' + esc(x.text) + '</span></div>'; }).join('');
      var keep = el.bb.scrollTop;
      put(el.bb, '<div class="c16-bbg"><div><h4>Asked for</h4><p>' + esc(b.request) + '</p><h4>Goal</h4><p>' + esc(b.goal) + '</p></div><div><h4>Constraints</h4><ul>' + b.constraints.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul></div>' +
        '<div><h4>Done when</h4><ul>' + b.done.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul></div><div class="c16-bnotes"><h4>Project notes. Facts first, then what is not verified</h4><div class="c16-nl">' + notes + '</div></div></div>');
      el.bb.scrollTop = keep;
    }
    function accHtml(id, title, sum, body) {
      var open = S.acc[id];
      return '<div class="c16-acc"><button type="button" class="c16-acch" data-c16="acc" data-v="' + id + '" aria-expanded="' + open + '">' + icon(open ? 'chevron-down' : 'chevron-right', 13) + '<b>' + title + '</b><span>' + sum + '</span></button>' + (open ? '<div class="c16-accb">' + body + '</div>' : '') + '</div>';
    }
    function renderLeft() { withFocus(el.lbody, drawLeft); }
    function drawLeft() {
      var r = v.run, o = v.older, sc = v.scenario;
      var lbs = el.lbody.scrollTop, st = el.log.scrollTop, acs = el.accs ? el.accs.scrollTop : 0;   // read both before the markup changes: a shorter steps list would clamp the log
      put(q('.c16-left .c16-ph'), paneTab('play', 'Active run', '<code>' + esc(r.num) + '</code>') + '<span class="c16-pmeta" title="' + esc(r.title + '. Started ' + r.startedAt + '. ' + r.model.name + ' writes, ' + r.reviewer.name + ' reviews.') + '"><span class="c16-mst">Started ' + esc(r.startedAt) + '.<span class="c16-wide"> ' + esc(r.model.name) + ' writes, ' + esc(r.reviewer.name) + ' reviews.</span></span><span class="c16-mtt">' + esc(r.title) + '</span></span>' + maxBtn('left'));
      put(q('.c16-runsum'), '<p class="c16-sent">' + esc(r.sentence) + '</p><p class="c16-last"><time>' + esc(r.lastRecorded.at) + '</time>Last recorded: ' + esc(r.lastRecorded.text) + '</p>' + (r.cause ? '<p class="c16-cause">' + esc(r.cause) + '</p>' : ''));
      put(el.steps, v.steps.map(function (s) {
        return '<li><button type="button" class="c16-step s-' + s.state + '" data-step="' + s.n + '" title="' + esc(s.label) + '" aria-label="Step ' + s.n + ', ' + esc(s.label) + ', ' + STATE_WORD[s.state] + '">' +
          '<span class="c16-sn">' + s.n + '</span><span class="c16-sm"><b>' + esc(s.short) + '</b><span class="c16-snote">' + esc(s.note) + '</span></span><span class="c16-sart">' + STEP_TAG[s.n] + '</span><span class="c16-sdet">' + esc(jumpText(s.n)) + '</span></button></li>';
      }).join(''));
      put(el.log, r.events.map(function (e, i) {
        return '<button type="button" class="c16-ev k-' + esc(e.kind) + '" role="listitem" tabindex="' + (i === 0 ? 0 : -1) + '" data-ev="' + i + '"><time>' + esc(e.at) + '</time><i>' + e.step + '</i><span>' + esc(e.text).replace(/(::|\/)/g, '$1<wbr>') + '</span></button>';   // a long test id can break after :: or /
      }).join('') + (sc === 'running' ? '<div class="c16-now"><span class="c16-pulse"></span>Still running. New events will appear here.</div>' : ''));   // an interrupted run says it stopped once, in the summary above
      el.log.scrollTop = st;
      var na = v.metrics.filter(function (m) { return !m.available; }).length;
      var old = '<div class="c16-old"><div class="c16-mini" aria-hidden="true">' + o.steps.map(function (s) { return '<i class="' + (s.state === 'done' ? 'done' : (s.state === 'stopped' ? 'stopped' : '')) + '"></i>'; }).join('') + '</div>' +
        '<p><b>' + esc(o.title) + '.</b> ' + esc(o.statusLabel) + ' ' + esc(o.stoppedAgo) + ' at step ' + o.stepNo + ', ' + esc(o.elapsedText) + ' elapsed, written by ' + esc(o.model.name) + '.</p><p>' + esc(o.cause) + '</p><p>Last recorded: ' + esc(o.lastRecorded) + '</p>' +
        '<div class="c16-ofile"><header>' + esc(o.diff.path) + ' <span class="a">+' + o.diff.add + '</span> <span class="d">−' + o.diff.del + '</span></header><div class="c16-dls">' + lineRows(o.diff.lines, 1, true) + '</div></div>' +
        '<p>Half a change. It is not part of ' + esc(r.num) + '. ' + esc(o.evidence) + '</p></div>';
      el.accs = q('.c16-accs'); put(el.accs, accHtml('numbers', 'Numbers', (v.metrics.length - na) + ' recorded, ' + na + ' not reported', '<div class="c16-nums">' + ui.metrics(v) + '</div>') + accHtml('older', 'Older run ' + esc(o.num), esc(o.statusLabel) + ' ' + esc(o.stoppedAgo), old));
      el.lbody.scrollTop = lbs; el.accs.scrollTop = acs; if (Math.abs(el.log.scrollTop - st) > 1) snapLog();
    }
    function renderDiff() {
      var d = v.diff, sc = v.scenario;
      var tag = sc === 'running' ? ['warn', 'Partial. Still being written'] : (sc === 'interrupted' ? ['warn', 'Complete, not verified'] : ['ok', 'Complete']);
      put(q('.c16-diffpane .c16-ph'), paneTab('diff', 'Diff') + '<span class="c16-pmeta"><b>' + d.totals.files + ' of 6 files</b><span><span class="a">+' + d.totals.add + '</span> <span class="d">−' + d.totals.del + '</span></span><span class="c16-ptag ' + tag[0] + '" title="' + esc(d.note) + '">' + tag[1] + '</span></span>' + maxBtn('diff'));
      var fsl = el.files.scrollLeft;
      put(el.files, d.files.map(function (f) { return '<button type="button" class="c16-fc" data-c16="file" data-file="' + esc(f.path) + '" title="' + esc(f.path) + '"><i class="dot ' + f.status + '"></i>' + esc(f.path.split('/').pop()) + (f.complete === false ? '<em>unfinished</em>' : '') + '</button>'; }).join('') +
        d.planned.map(function (p) { return '<button type="button" class="c16-fc is-planned" data-c16="file" data-file="planned" title="' + esc(p.path) + ', planned and not written yet"><i class="dot"></i>' + esc(p.path.split('/').pop()) + '<em>planned</em></button>'; }).join('') + '<button type="button" class="c16-fmore" data-c16="fmore" hidden></button>');
      el.files.scrollLeft = fsl; updateFiles();
      var st = el.dscroll.scrollTop;
      put(el.dscroll, d.files.map(function (f) {
        var py = /\.py$/.test(f.path);
        return '<section class="c16-file" data-path="' + esc(f.path) + '"><header class="c16-fh"><span class="c16-fst s-' + f.status + '">' + (f.status === 'A' ? 'New' : 'Edited') + '</span><code>' + esc(f.path) + '</code>' + (f.complete === false ? '<span class="c16-ptag warn">unfinished</span>' : '') + '<span class="c16-fstat"><span class="a">+' + f.add + '</span> <span class="d">−' + f.del + '</span></span></header>' +
          f.hunks.map(function (h) {
            var step = hunkStep(h.id);
            return '<div class="c16-hunk" data-hunk="' + esc(h.id) + '" data-lstep="' + step + '"><div class="c16-hh"><button type="button" class="c16-hsel" data-c16="hunk" data-v="' + esc(h.id) + '">@@ line ' + h.start + ' in ' + esc(h.header) + '</button>' +
              '<span class="c16-hsk">' + h.skills.map(function (id) { var s = v.skills.filter(function (x) { return x.id === id; })[0]; return s ? skillMono(s, v.run) : ''; }).join('') + '</span><span class="c16-hstep">step ' + step + '<span class="w"> wrote this</span></span></div>' +
              '<div class="c16-hwhy">' + esc(h.why) + '</div><div class="c16-dls">' + lineRows(h.lines, h.start, py) + '</div></div>';
          }).join('') + '</section>';
      }).join('') + (d.planned.length ? '<div class="c16-planned" data-rf="diff-planned"><b>Planned, not written yet:</b>' + d.planned.map(function (p) { return '<code>' + esc(p.path) + '</code>'; }).join('') + '</div>' : ''));
      el.dscroll.scrollTop = st;
    }
    function updateFiles() {   // a file chip is either wholly in view or hidden, never sliced; the button names how many are out of sight and brings them in
      var f = el.files, more = q('.c16-fmore', f); if (!more) return;
      var fr = ctx.rectOf(f), chips = qa('.c16-fc', f), lo = fr.x + 6, hi = fr.x + fr.w - 6;
      chips.forEach(function (c) { c.style.visibility = ''; });
      var out = function (lim) { var r = { l: [], r: [] }; chips.forEach(function (c) { var b = ctx.rectOf(c); if (!b.w) return; if (b.x < lo) r.l.push(c); else if (b.x + b.w > lim) r.r.push(c); }); return r; };
      var o = out(hi); if (o.l.length || o.r.length) o = out(hi - 58);
      chips.forEach(function (c) { if (o.l.indexOf(c) >= 0 || o.r.indexOf(c) >= 0) c.style.visibility = 'hidden'; });
      more.hidden = !o.l.length && !o.r.length; more.setAttribute('data-to', o.r.length ? String(chips.indexOf(o.r[0])) : '0');
      more.innerHTML = o.r.length ? '+' + o.r.length + icon('chevron-right', 12) : icon('chevron-left', 12) + o.l.length;
      more.setAttribute('aria-label', o.r.length ? o.r.length + ' more files. Show them' : 'Back to the first files');
    }
    function tabStatus(id) {
      var e = v.evidence, sc = v.scenario, acc = v.run.status === 'accepted';
      if (id === 'checks') return sc === 'ready' ? ['ok', e.checks.candidate.passed + ' of ' + e.checks.candidate.total + ' pass'] : (sc === 'interrupted' ? ['bad', 'Never finished'] : ['', 'Not run yet']);
      if (id === 'proof') return [sc === 'ready' ? 'ok' : 'warn', e.proof.statusLabel];
      if (id === 'review') return sc === 'ready' ? ['warn', 'Passed, 1 caveat'] : ['', 'Not started'];
      return acc ? ['ok', 'Accepted (simulated)'] : (sc === 'ready' ? ['ok', v.run.commit] : ['', 'Not prepared']);
    }
    function verdictText() {   // the kernel's sentence says "Safe to accept" even after the answer is in, so say what was answered
      var d = v.decision, e = v.evidence;
      return (v.scenario === 'ready' && d.answered && { accept: 'Accepted (simulated). Nothing was merged.', changes: 'Changes asked for (simulated). The candidate stays open.', reject: 'Rejected (simulated). Nothing was deleted.' }[d.answered]) || e.verdict.text;
    }
    function renderRail() {
      var rs = el.rail.scrollTop;
      put(el.rail, TABS.map(function (t) { var s = tabStatus(t[0]); return '<button type="button" class="c16-rt" role="tab" data-tab="' + t[0] + '" data-lstep="' + t[2] + '" aria-selected="false"><b>' + t[1] + '</b><span><i class="dotw ' + s[0] + '"></i>' + esc(s[1]) + '</span><em>step ' + t[2] + '</em></button>'; }).join(''));
      el.rail.scrollTop = rs;
      var e = v.evidence;
      put(q('.c16-lowpane .c16-ph'), paneTab('evidence', 'Checks, proof and review') + '<span class="c16-pmeta" title="' + esc(verdictText()) + '">' + esc(verdictText()) + '</span>' + maxBtn('lower'));
    }
    var lastPanel = '';
    function renderLowerPanel(fr) {
      var e = v.evidence, sc = v.scenario, tab = S.tab, h = '';
      if (tab === 'checks') {
        var c = e.checks, ok = c.candidate.status === 'pass';
        h = '<div class="c16-bars"><div class="c16-bar"><span>Main</span><div class="c16-track"><i style="width:100%"></i></div><small>' + esc(c.base.label) + '</small></div><div class="c16-bar"><span>Candidate</span><div class="c16-track' + (ok ? '' : ' empty') + '">' + (ok ? '<i style="width:100%"></i>' : '') + '</div><small>' + esc(c.candidate.label) + '</small></div></div>' +
          '<div class="c16-tests" data-rf="tests"><div class="c16-t hd"><span>The checks that matter here</span><span>On main</span><span>Candidate</span></div>' + e.tests.map(function (t) {
            var cand = t.candidate === 'pass' ? '<span class="s-pass">pass</span>' : '<span class="s-no">' + (t.candidate === 'pending' ? 'not run yet' : 'not run') + '</span>';
            var base = t.base === 'pass' ? '<span class="s-pass">pass</span>' : (t.base === 'fail' ? '<span class="s-fail" title="' + esc(t.baseMessage) + '">fails</span>' : '<span class="s-no">did not exist</span>');
            return '<div class="c16-t' + (t.proof ? ' is-proof' : '') + '"><code title="' + esc(t.file + '::' + t.name) + '">' + esc(t.name) + '</code>' + base + cand + '</div>';
          }).join('') + '</div><p class="c16-fine">Showing the 8 checks that matter for this change. ' + c.candidate.total + ' run in full.</p>';
      } else if (tab === 'proof') {
        var p = e.proof, b = e.behavior, linkB = fr.tab === 'proof', linkA = linkB && fr.step !== 3;
        h = '<h4>Proof of fix<span class="c16-ptag ' + (sc === 'ready' ? 'ok' : 'warn') + '">' + esc(p.statusLabel) + '</span></h4><p style="margin-bottom:8px"><code>' + esc(p.test) + '</code></p><div class="c16-pair">' +
          '<div class="c16-card bad' + (linkB ? ' is-linked' : '') + '"><h5>On main (before)</h5>' + esc(p.before.detail) + '<div class="trav"><b>Traveler sees:</b> ' + esc(b.before.headline) + '. ' + esc(b.before.lines[0]) + '.</div></div>' +
          (b.after ? '<div class="c16-card good' + (linkA ? ' is-linked' : '') + '"><h5>On the candidate (after)</h5>' + esc(p.after.detail) + '<div class="trav"><b>Traveler sees:</b> ' + esc(b.after.headline) + '. ' + esc(b.after.lines[1]) + '</div></div>'
            : '<div class="c16-card none' + (linkA ? ' is-linked' : '') + '"><h5>On the candidate (after)</h5>' + esc(p.after.detail) + (b.afterNote && b.afterNote !== p.after.detail ? ' ' + esc(b.afterNote.replace(/^Not recorded\.\s*/, '')) : '') + '</div>') + '</div>';
      } else if (tab === 'review') {
        var rv = e.review;
        h = '<h4>Independent review<span class="c16-ptag ' + (sc === 'ready' ? 'warn' : '') + '">' + esc(rv.statusLabel) + '</span></h4><dl class="c16-kv"><dt>Reviewer</dt><dd>' + esc(v.models.reviewer.name) + ', a different model from ' + esc(v.models.active.name) + '</dd></dl><div style="height:8px"></div>' +
          (rv.caveat ? '<p class="c16-quote"><b>One caveat.</b> ' + esc(rv.caveat) + '</p>' : '<p class="c16-empty">Not started. ' + (sc === 'interrupted' ? 'The run stopped before step 6.' : 'Review begins at step 6, after the checks.') + '</p>') + '<p class="c16-fine">' + esc(v.models.reviewerRule) + '</p>';
      } else {
        var acc = v.run.status === 'accepted', ready = sc === 'ready';
        h = (acc ? '<h4>Accepted (simulated)<span class="c16-ptag ok">Nothing was merged</span></h4>' : '') + '<dl class="c16-kv"><dt>Branch</dt><dd><code>' + esc(v.run.branch) + '</code></dd><dt>Candidate commit</dt><dd>' + (ready ? '<code>' + esc(v.run.commit) + '</code>' : '<span class="rf-na" title="Step 7 has not run">not recorded</span> ' + (sc === 'interrupted' ? 'The run stopped before step 7.' : 'Step 7 has not run yet.')) + '</dd>' +
          '<dt>Base</dt><dd><code>main ' + esc(v.run.baseCommit) + '</code>' + (ready ? ', unchanged since the run started' : '') + '</dd><dt>Proof of fix</dt><dd>' + esc(e.proof.statusLabel) + '. ' + esc(e.proof.before.detail) + '. ' + (e.proof.after.recorded ? esc(e.proof.after.detail) + '.' : 'After: ' + esc(e.proof.after.detail.toLowerCase())) + '</dd>' +
          '<dt>Scope</dt><dd>' + esc(e.scope.label) + '</dd><dt>Safety</dt><dd>' + esc(e.safety.label) + '</dd></dl>' + (acc ? '<p class="c16-fine">' + esc(ctx.copy.sim) + '</p>' : '');
      }
      var key = tab + '|' + h, keep = el.lpanel.scrollTop;
      if (key === lastPanel) return;
      var tabChanged = lastPanel.split('|')[0] !== tab; lastPanel = key; el.lpanel.innerHTML = h; el.lpanel.scrollTop = tabChanged ? 0 : keep;
    }
    function optLine(d, id) {   // the one-line consequence under the options (small windows only)
      var o = d.options.filter(function (x) { return x.id === id; })[0] || d.options.filter(function (x) { return x.recommended; })[0] || d.options[0];
      return '<b>' + esc(o.label) + '.</b> ' + esc(o.hint);
    }
    function renderStrip() { withFocus(el.strip, drawStrip); }
    function drawStrip() {
      var d = v.decision, others = v.decisions.slice(1), pend = others.filter(function (x) { return x.pending; }).length;
      var oldQ = q('.c16-queue', el.strip), oldIn = q('.c16-sin', el.strip), qs = oldQ ? oldQ.scrollTop : 0, ss = oldIn ? oldIn.scrollTop : 0;
      var tag = d.answered ? ['done', 'Answered'] : [d.priority, d.blocking ? 'Blocking' : 'Not blocking'];
      var cl = d.checklist;
      var caveat = !!(v.evidence.review && v.evidence.review.caveat);
      var h = '<div class="c16-sin"><div class="c16-sq"><span class="c16-dtag ' + tag[0] + '">' + tag[1] + '</span><h3 class="c16-q"' + (cl ? ' title="' + esc(d.why) + '"' : '') + '>' + esc(d.question) + '</h3><span class="c16-due">' + esc(d.due) + '</span>' +
        (cl ? '' : '<button type="button" class="c16-sbtn c16-whybtn" data-c16="why" aria-expanded="' + S.why + '">Why?' + icon(S.why ? 'chevron-up' : 'chevron-down', 13) + '</button>') +
        '<button type="button" class="c16-sbtn" data-c16="queue" aria-expanded="' + S.queue + '">' + (pend ? '<span class="wd">' + pend + ' more waiting</span><span class="nw">' + pend + ' more</span>' : 'Queue clear') + icon(S.queue ? 'chevron-down' : 'chevron-up', 13) + '</button></div>' +
        (cl ? '' : '<p class="c16-why">' + esc(d.why) + '</p>');   // with a checklist the chips already say why, in full, so the paragraph would only repeat them
      if (cl) h += '<ul class="c16-cl" data-rf="checklist" aria-label="What the evidence says">' + cl.map(function (c) {
        var m = CK[c.label] || [7, null], warn = c.ok && caveat && c.label === 'Independent review';
        return '<li><button type="button" class="c16-ck' + (!c.ok ? ' no' : (warn ? ' warn' : '')) + '" data-c16="ck" data-v="' + esc(c.label) + '" data-lstep="' + m[0] + '" aria-description="' + esc(c.detail) + '">' + icon(c.ok ? (warn ? 'alert' : 'check') : 'x', 13) + '<span><b>' + esc(c.label) + '</b>' + esc(c.detail) + '</span></button></li>';
      }).join('') + '</ul>';
      h += ui.options(d) + (d.answered ? '' : '<p class="c16-oh" aria-live="polite">' + optLine(d, '') + '</p>') + '</div>';
      if (S.queue) h += '<div class="c16-queue" role="dialog" aria-label="More decisions waiting"><h4><span>Also waiting for you</span><button type="button" class="c16-pbtn" data-c16="queue" aria-label="Close the queue">' + icon('x', 14) + '</button></h4>' +
        others.map(function (o) { return '<div><div class="qq">' + esc(o.question) + '</div><div class="qw">' + esc(o.why) + '</div>' + ui.options(o) + '</div>'; }).join('') + '</div>';
      el.strip.classList.toggle('show-why', S.why); put(el.strip, h);
      var ann = d.answered ? d.answeredOption.consequence : ''; if (ann !== S.ann) { S.ann = ann; q('.c16-sr').textContent = ann; }   // the answer is announced once, now that its toast is not shown
      qa('.rf-opt', el.strip).forEach(function (b) {   // the full consequence is always one hover or one screen-reader description away
        var id = b.getAttribute('data-decision'), dec = [d].concat(others).filter(function (x) { return x.id === id; })[0];
        var o = dec && dec.options.filter(function (x) { return x.id === b.getAttribute('data-option'); })[0];
        if (o) { b.title = o.label + '. ' + o.hint; b.setAttribute('aria-description', o.hint); }
      });
      var nq = q('.c16-queue', el.strip), ni = q('.c16-sin', el.strip); if (nq) nq.scrollTop = qs; if (ni) ni.scrollTop = ss;
    }
    function renderChat() {
      var th = q('.th', el.chat), n = v.chat.messages.length;
      var keepT = th.scrollTop; put(th, ui.chatThread(v)); if (n !== chatCount) { th.scrollTop = th.scrollHeight; chatCount = n; } else th.scrollTop = keepT;
      el.crail.innerHTML = icon('chat', 17) + '<span>Chat</span><b>' + n + '</b>';
      el.crail.setAttribute('aria-expanded', String(S.chat)); el.chat.classList.toggle('is-open', S.chat);
      el.chat.setAttribute('aria-hidden', S.chat ? 'false' : 'true');
    }
    function chromeH() { var ph = q('.c16-ph', el.diffpane); return (ph ? ph.offsetHeight : 32) + el.files.offsetHeight; }
    function fitPanes() {   // the diff pane is a whole number of lines tall, so its last line is never cut; what is left goes to the checks below it
      var H = el.rbody.clientHeight; if (!H) return;
      var ch = chromeH();
      if (S.max === 'diff') { var lh = (q('.c16-ph', el.lowpane) || {}).offsetHeight || 32; el.dscroll.style.height = Math.max(3, Math.floor((H - lh - ch) / U)) * U + 'px'; return; }   // the folded checks keep their header bar, which is not diff room
      if (S.max) return;
      var avail = H - el.hd.offsetHeight, rail = qa('.c16-rt').reduce(function (n, t) { return n + t.offsetHeight; }, 0);
      var kMax = Math.max(3, Math.floor((avail - ch - 32 - 72) / U)), k = S.dk;
      if (k === null) k = Math.max(Math.floor((avail - ch - 32 - rail) / U), Math.min(5, kMax));   // the checks get exactly what their tab list needs, so none of the four tabs is ever pushed out of view; the diff takes the rest
      if (S.dk === null && k > 14) k -= Math.min(2, k - 14);   // a tall window: two lines go to the checks, so the proof pair and the candidate facts are not cut in half the moment their tab opens
      k = RF.clamp(k, 3, kMax); S.k = k;
      el.diffpane.style.flex = '0 0 ' + (ch + k * U) + 'px'; el.dscroll.style.height = k * U + 'px';
      el.hd.setAttribute('aria-valuenow', Math.round((ch + k * U) / avail * 100));
    }
    function applyLayout() {
      var c = el.app; ['left', 'diff', 'lower'].forEach(function (m) { c.classList.toggle('is-max-' + m, S.max === m); });
      el.left.style.flexGrow = (S.vf * 100).toFixed(2); el.right.style.flexGrow = ((1 - S.vf) * 100).toFixed(2);
      fitPanes();
      el.diffpane.classList.toggle('is-folded', S.max === 'left' || S.max === 'lower'); el.lowpane.classList.toggle('is-folded', S.max === 'left' || S.max === 'diff');
      el.diffpane.classList.toggle('is-maxed', S.max === 'diff'); el.lowpane.classList.toggle('is-maxed', S.max === 'lower'); el.left.classList.toggle('is-maxed', S.max === 'left');
      el.vd.setAttribute('aria-valuenow', Math.round(S.vf * 100));
      qa('[data-c16="max"]').forEach(function (b) { var on = S.max === b.getAttribute('data-v'); b.setAttribute('aria-pressed', String(on)); b.setAttribute('aria-label', (on ? 'Restore the pane' : 'Maximise the pane') + ' (or double-click its title)'); b.title = on ? 'Restore' : 'Maximise (double-click the title)'; b.innerHTML = icon(on ? 'collapse' : 'expand', 14); });
      drawWire();
    }
    function render(view) {
      v = view;
      if (S.scenario !== v.scenario) { S.scenario = v.scenario; S.queue = false; S.why = false; S.touched = false; lastPanel = ''; renderAll(true); return; }
      renderAll(false);
    }
    function renderAll(reset) {
      renderTop(); renderBrief(); renderLeft(); renderDiff(); renderRail(); renderStrip(); renderChat();
      if (reset || !S.L.step) resetFocus();
      applyFocus(reset); applyLayout();
      if (reset) settle();
    }
    function settle() {   // layout (fonts, wrapping) may still move after the first paint: re-aim the link once
      var go = function () {
        if (S.touched) return;
        applyFocus(true);
        if (v.scenario === 'running') { el.log.scrollTop = el.log.scrollHeight; snapLog(); }   // live tail
      };
      go(); ctx.after(80, go);
    }

    /* ---------- actions ---------- */
    function setChat(on) {
      S.chat = on; if (on) { S.queue = false; S.brief = false; renderBrief(); renderStrip(); }
      renderChat(); drawWire();
      if (on && !ctx.static) { var i = q('input', el.chat); if (i) i.focus({ preventScroll: true }); }
      else if (!on && !ctx.static && el.chat.contains(root.getRootNode().activeElement)) el.crail.focus({ preventScroll: true });
    }
    function toggleBrief(on) {
      S.brief = on === undefined ? !S.brief : on;
      if (S.brief && (S.queue || S.chat)) { S.queue = false; S.chat = false; renderStrip(); renderChat(); }
      renderBrief(); drawWire();
    }
    function goLive() {   // both sides back on the step the run is on
      var cur = v.run.stepNo; S.L = { step: cur, pin: null }; S.R = { step: cur, pin: null };
      var f = focusOf(S.R); if (f.tab) S.tab = f.tab; S.fresh = Date.now(); applyFocus(true);
    }
    function toggleMax(m) { S.max = S.max === m ? null : m; applyLayout(); ctx.after(280, drawWire); }
    function showResult() {
      S.chat = false; S.queue = false; S.brief = false; S.max = null; renderChat(); renderStrip(); renderBrief(); applyLayout();
      var cur = v.run.stepNo; S.R = { step: cur, pin: null }; if (S.link) S.L = { step: cur, pin: null };
      var f = focusOf(S.R); if (f.tab) S.tab = f.tab; else if (!S.tab) S.tab = 'checks';
      S.fresh = Date.now(); applyFocus(true); el.rbody.classList.remove('c16-flash'); void el.rbody.offsetWidth; el.rbody.classList.add('c16-flash');
    }
    function back() {
      if (S.queue) { S.queue = false; renderStrip(); drawWire(); return true; }
      if (S.chat) { setChat(false); return true; }
      if (S.brief) { toggleBrief(false); return true; }
      if (S.max) { toggleMax(S.max); return true; }
      if (S.L.pin || S.R.pin) { S.L.pin = null; S.R.pin = null; var f = focusOf(S.R); if (f.tab) S.tab = f.tab; applyFocus(true); return true; }
      var cur = v.run.stepNo;   // last, a plain selection: Esc returns to the step the run is on
      if ((S.L.step && S.L.step !== cur) || (!S.link && S.R.step && S.R.step !== cur)) { goLive(); return true; }
      return false;
    }
    root.addEventListener('pointerdown', function (e) { S.touched = true; if (S.brief && e.target.closest && !e.target.closest('.c16-brief')) toggleBrief(false); });
    root.addEventListener('click', function (e) {
      var t = e.target; if (!t.closest) return;
      if (t.closest('[data-act]')) return;
      var a = t.closest('[data-c16]'), v1;
      if (!a) {
        var st = t.closest('.c16-step'), ev = t.closest('.c16-ev'), hk = t.closest('.c16-hunk');
        if (st) select('L', +st.getAttribute('data-step'), null);
        else if (ev) { var i = +ev.getAttribute('data-ev'); select('L', v.run.events[i].step, evPin(v.run.events[i], i)); }
        else if (hk) hunkClick(hk.getAttribute('data-hunk'));
        else if (t.closest('.c16-rt')) pickTab(t.closest('.c16-rt').getAttribute('data-tab'));
        return;
      }
      v1 = a.getAttribute('data-v');
      switch (a.getAttribute('data-c16')) {
        case 'brief': toggleBrief(); break;
        case 'link': setLink(!S.link); break;
        case 'chat': setChat(!S.chat); break;
        case 'show': showResult(); break;
        case 'follow': select('L', v.run.stepNo, null); break;
        case 'max': toggleMax(v1); break;
        case 'acc': S.acc[v1] = !S.acc[v1]; renderLeft(); applyFocus(false); if (S.acc[v1]) { var ah = q('[data-c16="acc"][data-v="' + v1 + '"]', el.accs); if (ah) toTop(el.accs, ah, 0); } break;
        case 'why': S.why = !S.why; renderStrip(); break;
        case 'queue': S.queue = !S.queue; if (S.queue) { S.chat = false; S.brief = false; renderChat(); renderBrief(); } renderStrip(); drawWire(); break;
        case 'fmore': { var ci = qa('.c16-fc', el.files)[+a.getAttribute('data-to')]; el.files.scrollTo({ left: ci ? Math.max(0, el.files.scrollLeft + ctx.rectOf(ci).x - ctx.rectOf(el.files).x - 10) : 0, behavior: smooth() ? 'smooth' : 'auto' }); break; }
        case 'hunk': hunkClick(v1); break;
        case 'file': { var fp = a.getAttribute('data-file'), tgt = fp === 'planned' ? q('.c16-planned') : q('.c16-file[data-path="' + fp + '"]'); if (tgt) toTop(el.dscroll, tgt, 0); break; }
        case 'ck': { var m = CK[v1]; if (m) select('R', m[0], m[1]); break; }
        default: break;
      }
    });
    function hunkClick(id) {
      var step = hunkStep(id), same = S.R.pin && S.R.pin.hunks && S.R.pin.hunks.length === 1 && S.R.pin.hunks[0] === id;
      select('R', step, same ? null : { hunks: [id], tab: null, files: false });
      S.hrov = id; rove(focusOf(S.R));
    }
    root.addEventListener('dblclick', function (e) {
      var ph = e.target.closest ? e.target.closest('[data-c16-max]') : null;
      if (ph && !e.target.closest('button')) toggleMax(ph.getAttribute('data-c16-max'));
    });
    root.addEventListener('mouseover', function (e) {
      if (!S.link || !e.target.closest) return;
      var t = e.target.closest('[data-lstep],.c16-step');
      if (!t) return clearPeek();
      if (t.classList.contains('c16-step')) return setPeek({ step: +t.getAttribute('data-step'), el: null, scroller: null });
      var hk = t.classList.contains('c16-hunk');
      setPeek({ step: +t.getAttribute('data-lstep'), el: hk ? t.querySelector('.c16-hh') : t, scroller: hk ? el.dscroll : null });
    });
    root.addEventListener('mouseleave', clearPeek);
    function optHint(e) {   // small windows: the consequence of the option under the pointer or focus, in full, below the options
      var ln = q('.c16-oh', el.strip); if (!ln || !e.target.closest) return;
      var b = e.target.closest('.c16-sin > .rf-options .rf-opt'); ln.innerHTML = optLine(v.decision, b ? b.getAttribute('data-option') : '');
    }
    root.addEventListener('mouseover', optHint); root.addEventListener('focusin', optHint);
    [el.log, el.lpanel, el.rail].forEach(function (n) { n.addEventListener('scroll', function () { fade(n); }); }); el.log.addEventListener('scroll', roveLog);
    el.files.addEventListener('scroll', updateFiles); el.dscroll.addEventListener('scroll', drawWire); el.log.addEventListener('scroll', drawWire); el.lbody.addEventListener('scroll', drawWire);

    /* ---------- dividers ---------- */
    function dragDivider(node, axis) {
      ctx.drag(node, {
        start: function (e) { if (e.target.closest('.c16-chain')) return false; node.classList.add('on'); el.app.classList.add('is-drag'); },
        move: function (m) {
          if (axis === 'x') { var w = ctx.rectOf(el.work); S.vf = RF.clamp((m.x - w.x - 4.5) / (w.w - 9), 0.24, 0.66); }
          else { var r = ctx.rectOf(el.rbody); S.dk = Math.round((m.y - r.y - 4.5 - chromeH()) / U); if (S.max) S.max = null; }
          applyLayout();
        },
        end: function () { node.classList.remove('on'); el.app.classList.remove('is-drag'); applyLayout(); }
      });
      node.addEventListener('dblclick', function (e) { if (e.target.closest('.c16-chain')) return; if (axis === 'x') S.vf = VF0; else S.dk = null; S.max = null; applyLayout(); });
    }
    dragDivider(el.vd, 'x'); dragDivider(el.hd, 'y');

    /* ---------- keyboard ---------- */
    ctx.onKey(function (e) {
      var tg = e.target, tag = tg && tg.tagName ? tg.tagName : '';
      if (/INPUT|TEXTAREA|SELECT/.test(tag)) { if (e.key === 'Escape' && S.chat) { setChat(false); e.stopPropagation(); } return; }
      if (e.metaKey || e.ctrlKey || e.altKey) return;
      var k = e.key;
      if (tg && tg.classList && tg.classList.contains('c16-vd') && /Arrow|Home/.test(k)) { e.preventDefault(); S.vf = k === 'Home' ? VF0 : RF.clamp(S.vf + (k === 'ArrowRight' ? 0.02 : (k === 'ArrowLeft' ? -0.02 : 0)), 0.24, 0.66); applyLayout(); return; }
      if (tg && tg.classList && tg.classList.contains('c16-hd') && /Arrow|Home/.test(k)) { e.preventDefault(); S.dk = k === 'Home' ? null : (S.dk === null ? S.k : S.dk) + (k === 'ArrowDown' ? 2 : (k === 'ArrowUp' ? -2 : 0)); S.max = null; applyLayout(); return; }
      if (tg && tg.classList && tg.classList.contains('c16-step') && (k === 'ArrowDown' || k === 'ArrowUp' || k === 'Home' || k === 'End')) {
        e.preventDefault(); var n = k === 'Home' ? 1 : (k === 'End' ? 7 : RF.clamp(S.L.step + (k === 'ArrowDown' ? 1 : -1), 1, 7)); select('L', n, null); var b = stepEl(n); if (b) b.focus({ preventScroll: true }); return;
      }
      if (tg && tg.classList && tg.classList.contains('rf-opt') && tg.closest('.c16-strip') && /^(Arrow(Left|Right|Up|Down)|Home|End)$/.test(k)) {
        e.preventDefault(); var os = qa('.rf-opt', tg.closest('.rf-options')), oat = os.indexOf(tg), oto = RF.clamp(k === 'Home' ? 0 : (k === 'End' ? os.length - 1 : oat + (/Right|Down/.test(k) ? 1 : -1)), 0, os.length - 1); os[oto].focus(); return;
      }
      if (tg && tg.classList && tg.classList.contains('c16-hsel') && (k === 'ArrowDown' || k === 'ArrowUp' || k === 'Home' || k === 'End')) {
        e.preventDefault(); var hs = qa('.c16-hsel'), hat = hs.indexOf(tg), hto = RF.clamp(k === 'Home' ? 0 : (k === 'End' ? hs.length - 1 : hat + (k === 'ArrowDown' ? 1 : -1)), 0, hs.length - 1);
        S.hrov = hs[hto].getAttribute('data-v'); rove(focusOf(S.R)); hs[hto].focus(); return;
      }
      if (tg && tg.classList && tg.classList.contains('c16-ev') && (k === 'ArrowDown' || k === 'ArrowUp' || k === 'Home' || k === 'End')) {
        e.preventDefault(); var evs = qa('.c16-ev'), at = evs.indexOf(tg), to = RF.clamp(k === 'Home' ? 0 : (k === 'End' ? evs.length - 1 : at + (k === 'ArrowDown' ? 1 : -1)), 0, evs.length - 1);
        evs.forEach(function (b) { b.tabIndex = -1; }); evs[to].tabIndex = 0; evs[to].focus({ preventScroll: true }); ensure(el.log, evs[to], 4); return;
      }
      if (tg && tg.classList && tg.classList.contains('c16-rt') && (k === 'ArrowDown' || k === 'ArrowUp')) {
        e.preventDefault(); var ix = TABS.map(function (t) { return t[0]; }).indexOf(S.tab), nx = RF.clamp(ix + (k === 'ArrowDown' ? 1 : -1), 0, 3); pickTab(TABS[nx][0]); var tb = q('.c16-rt[data-tab="' + TABS[nx][0] + '"]'); if (tb) tb.focus({ preventScroll: true }); return;
      }
      if (k === 'Escape') { if (back()) e.preventDefault(); return; }
      var hit = true;
      if (k === '[') stepBy(-1); else if (k === ']') stepBy(1);
      else if (k === 'l' || k === 'L') setLink(!S.link);
      else if (k === 'c' || k === 'C') setChat(!S.chat);
      else if (k === 'b' || k === 'B') toggleBrief();
      else if (k === 'r' || k === 'R') showResult();
      else if (k === 'd' || k === 'D') { if (S.brief) toggleBrief(false); var ob = q('.c16-sin > .rf-options .rf-opt.is-chosen') || q('.c16-sin > .rf-options .rf-opt.is-rec') || q('.c16-sin > .rf-options .rf-opt'); if (ob) ob.focus(); }
      else hit = false;
      if (hit) e.preventDefault();
    });

    if (typeof ResizeObserver !== 'undefined') { var ro = new ResizeObserver(function () { fitPanes(); drawWire(); updateFiles(); if (!S.touched && S.R.step) aim(true); snapLog(); }); ro.observe(el.work); ro.observe(el.rbody); ro.observe(el.strip); ctx.onDispose(function () { ro.disconnect(); }); }
    ctx.subscribe(render);
    ctx.after(60, drawWire);
  }
});
