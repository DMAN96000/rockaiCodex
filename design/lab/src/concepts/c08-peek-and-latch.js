/* c08 Peek and Latch. Family 2, Pop-out workspaces.
   Rule: the main surface (run, decision, brief) never moves unless you latch something. Hold a chip (or its letter key) and a sheet floats over
   the work; release and it is gone. Click it (or Shift+letter) and it latches into a split on the right. Two panes at most, a third replaces the older.
   Return: let go (peek), click the chip again or the X (latch), Esc closes the newest latch. */
RF.register({
  id: 'c08', n: 8, family: 'popout', name: 'Peek and Latch',
  oneLine: 'Hold any chip to peek over your work and let go to dismiss it; click to latch it into a split so two things stay open.',
  howItWorks: 'The main surface holds the run, the decision and the brief, and nothing else. Along the bottom, seven chips (Evidence, Diff, Checks, Skills, Model, Older run, Chat) work like Quick Look: hold one and a large sheet floats over the work, release and it vanishes. A short click latches it into a pane on the right; latch a second and the column splits with a draggable divider.',
  tryThis: [
    'Press and hold the Evidence chip until the sheet appears, then let go. The sheet is gone and nothing changed.',
    'Click Evidence, then click Diff. They latch into two stacked panes. Drag the divider between them, or press the swap button in a pane header.',
    'Use the keyboard: hold E, D, C, S, M, O or T to peek, tap Shift+letter to latch, press Esc to close the newest latch.',
    'Latch Evidence and Older run side by side to compare run #42 with the interrupted run #41, then latch a third item and watch the older pane get replaced.'
  ],
  bestFor: 'Glancing at evidence or the diff without losing your place, then pinning any two things side by side.',
  tradeoff: 'A peek needs a held button or key, so you cannot click or type inside it until you latch it.',
  visual: 'Paper white and ink with thin black frames, light and bold Helvetica numerals, and one highlighter yellow reserved for peek, latch and the decision.',
  accent: '#ffd84d',
  modules: {
    chat: 'Closed by default. The Chat chip in the peek bar (key T): hold to read the thread, click to latch it and type.',
    model: 'Model chip in the header (opens the picker). The Model chip in the peek bar shows the full list for the next run.',
    skills: 'Applied and available skill chips sit in the header; click one for its description. The Skills chip (S) peeks the full list.',
    project: 'The brief sits on the main surface: the request, constraints and what done means. Older run (O) peeks run #41.',
    run: 'Main surface, left: status, big clock, step counter, seven-step track and the last recorded events.',
    evidence: 'Evidence (E), Diff (D) and Checks (C) chips in the peek bar. Hold to peek, click to latch beside the run.',
    decisions: 'A yellow card on the main surface with its options; the other two waiting decisions sit under it.'
  },
  css: `
.rf-root { --rf-bg: #fff; --rf-surface: #fff; --rf-wash: #f3f3ef; --rf-wash2: #e6e6e1; --rf-fg: #111; --rf-muted: #5a5a56; --rf-line: #cfcfc9; --rf-accent: #111; --rf-on-accent: #fff; --rf-focus: #111;
  --rf-ok: #1b6a3d; --rf-warn: #8a5a00; --rf-bad: #b3261e; --rf-live: #111; --rf-add: #e4efe0; --rf-del: #f6e3df; --rf-warn-bg: #ffe9a3; --rf-warn-fg: #4a3500;
  --rf-font: "Helvetica Neue", Helvetica, Arial, Inter, sans-serif; --c08-ink: #111; --c08-y: #ffd84d; --c08-y2: #fff0a8; --c08-ease: cubic-bezier(.3, .8, .2, 1); }
.c08-app { display: flex; flex-direction: column; background: #fff; letter-spacing: -.01em; }
.c08-app button { letter-spacing: inherit; }
.c08-app :where(code) { letter-spacing: 0; font-size: max(12px, .92em); }

/* header */
.c08-head { flex: none; height: 56px; display: flex; align-items: center; gap: 20px; padding: 0 20px 0 24px; border-bottom: 1px solid var(--c08-ink); min-width: 0; }
.c08-brand { flex: none; display: flex; align-items: baseline; gap: 10px; white-space: nowrap; }
.c08-brand b { font-size: 18px; font-weight: 800; letter-spacing: -.04em; } .c08-brand i { font-style: normal; font-size: 18px; font-weight: 300; letter-spacing: -.03em; }
.c08-brand small { font-size: 12.5px; color: var(--rf-muted); letter-spacing: 0; }
.c08-hr { margin-left: auto; display: flex; align-items: center; gap: 16px; min-width: 0; }
.c08-rev { font-size: 12.5px; color: var(--rf-muted); white-space: nowrap; } .c08-rev b { color: var(--c08-ink); font-weight: 700; }
.c08-head .rf-model { border: 1px solid var(--c08-ink); border-radius: 0; padding: 5px 10px; background: #fff; }
.c08-head .rf-model:hover { background: var(--c08-ink); color: #fff; } .c08-head .rf-model:hover .rf-model-r { color: #cfcfc9; }
.c08-head .rf-model-n { font-weight: 800; letter-spacing: -.02em; }
.c08-sk { display: flex; gap: 16px; align-items: center; padding-left: 16px; border-left: 1px solid var(--c08-ink); height: 44px; }
.c08-skg { display: flex; flex-direction: column; gap: 2px; } .c08-skr { display: flex; gap: 6px; align-items: center; }
.c08-sk-l { font-size: 12px; line-height: 1.15; color: var(--rf-muted); white-space: nowrap; letter-spacing: 0; } .c08-sk-l b { color: var(--c08-ink); font-weight: 800; }
.c08-rev .short { display: none; }
.c08-sk .rf-skill { border-radius: 0; border: 1px solid var(--c08-ink); padding: 2px 8px 2px 2px; background: #fff; gap: 6px; font-weight: 600; font-size: 12.5px; letter-spacing: -.01em; }
.c08-sk .rf-skill:hover { background: var(--rf-wash); }
.c08-sk .rf-skill-mono { border-radius: 0; width: 22px; min-width: 22px; height: 22px; background: var(--c08-ink); }
.c08-sk .rf-skill.is-available { border: 1px dashed #8a8a84; padding: 2px; background: transparent; }
.c08-sk .rf-skill.is-available .rf-skill-mono { background: transparent; color: var(--rf-muted); box-shadow: none; }
.c08-sk .rf-skill.is-queued { border-style: solid; }

/* work area */
.c08-work { position: relative; flex: 1; min-height: 0; display: flex; overflow: hidden; }
.c08-mainwrap { position: relative; flex: 1 1 0; min-width: 0; display: flex; }
.c08-main { flex: 1 1 0; min-width: 0; overflow: auto; container: c08m / inline-size; }
.c08-fade, .c08-sheet::after, .c08-pane::after { content: ""; position: absolute; left: 0; right: 0; bottom: 0; height: 26px; pointer-events: none; background: linear-gradient(rgba(255, 255, 255, 0), #fff); }
.c08-sheet::after { left: 1px; right: 1px; bottom: 1px; } .c08-pane { position: relative; }
.c08-main-in { display: grid; grid-template-columns: minmax(0, 1.2fr) minmax(0, 1fr); column-gap: 56px; padding: 26px 40px 32px; align-items: start; }
.c08-col { display: flex; flex-direction: column; gap: 26px; min-width: 0; }

/* the run */
.c08-run-top { display: flex; align-items: center; gap: 14px; flex-wrap: wrap; }
.c08-run-top .rf-status { font-size: 14px; font-weight: 700; padding: 3px 10px 3px 8px; border: 1px solid var(--c08-ink); }
.c08-runno { font-weight: 800; font-size: 14px; } .c08-branch { color: var(--rf-muted); font-size: 13px; }
.c08-title { font-size: 30px; line-height: 1.08; font-weight: 800; letter-spacing: -.035em; margin: 14px 0 0; }
.c08-hero { display: flex; align-items: flex-end; gap: 52px; margin: 18px 0 20px; flex-wrap: wrap; }
.c08-clockn { display: block; font-size: 120px; font-weight: 300; line-height: .8; letter-spacing: -.06em; font-variant-numeric: tabular-nums; }
.c08-clock small, .c08-stepbig small { display: block; margin-top: 12px; font-size: 13px; color: var(--rf-muted); letter-spacing: 0; }
.c08-stepn { display: block; font-size: 76px; font-weight: 800; line-height: .8; letter-spacing: -.06em; } .c08-stepn i { font-style: normal; font-weight: 300; font-size: 34px; color: var(--rf-muted); letter-spacing: -.04em; margin-left: 4px; }
.c08-step-l { display: block; margin-top: 12px; font-size: 15px; font-weight: 700; letter-spacing: -.015em; }
.c08-track { display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); column-gap: 6px; container: c08t / inline-size; }
.c08-track li { display: flex; flex-direction: column; gap: 6px; min-width: 0; font-size: 12.5px; }
.c08-track .bar { display: block; height: 10px; border: 1px solid var(--c08-ink); background: #fff; }
.c08-track .s-done .bar { background: var(--c08-ink); }
.c08-track .s-current .bar { background: repeating-linear-gradient(135deg, var(--c08-ink) 0 4px, #fff 4px 8px); }
.c08-track .s-stopped .bar { background: var(--rf-bad); border-color: var(--rf-bad); }
.c08-track .s-pending .bar { border-color: #8a8a84; } .c08-track .s-notreached .bar { border: 1px dashed #8a8a84; }
.c08-track .t { display: flex; gap: 5px; align-items: baseline; min-width: 0; white-space: nowrap; padding-right: 10px; }
.c08-track .t b { font-weight: 800; } .c08-track .t span { color: var(--rf-muted); overflow: hidden; text-overflow: ellipsis; }
.c08-track .s-current .t span, .c08-track .s-stopped .t span { color: var(--c08-ink); font-weight: 700; } .c08-track .s-stopped .t b { color: var(--rf-bad); }
@container c08t (max-width: 700px) { .c08-track .t { flex-direction: column; gap: 0; padding-right: 0; } .c08-track li { font-size: 12px; } }
.c08-stepnote { margin-top: 12px; font-size: 14px; line-height: 1.4; } .c08-sn-l { display: none; font-weight: 700; }
.c08-sec > header { display: flex; align-items: baseline; justify-content: space-between; gap: 12px; border-top: 2px solid var(--c08-ink); padding-top: 7px; margin-bottom: 10px; }
.c08-sec > header h3 { font-size: 14px; font-weight: 800; letter-spacing: -.02em; } .c08-sec > header span { font-size: 12.5px; color: var(--rf-muted); letter-spacing: 0; }
.c08-run .c08-sec { margin-top: 22px; }
.c08-last { display: grid; grid-template-columns: auto 1fr; gap: 14px; align-items: baseline; font-size: 15px; font-weight: 600; line-height: 1.35; }
.c08-last time { font-size: 22px; font-weight: 800; letter-spacing: -.04em; font-variant-numeric: tabular-nums; }
.c08-earlier { margin-top: 8px; } .c08-earlier li { display: grid; grid-template-columns: 52px 1fr; gap: 10px; padding: 4px 0; border-top: 1px solid var(--rf-line); font-size: 13px; color: var(--rf-muted); } .c08-earlier time { font-variant-numeric: tabular-nums; font-weight: 700; color: var(--c08-ink); }

/* the decision (yellow) */
.c08-dec { background: var(--c08-y); border: 1px solid var(--c08-ink); padding: 18px 22px 20px; }
.c08-dec-tag { display: flex; align-items: center; gap: 10px; font-size: 13px; font-weight: 700; flex-wrap: wrap; }
.c08-badge { display: inline-block; padding: 1px 8px; background: var(--c08-ink); color: #fff; font-size: 12px; font-weight: 700; } .c08-badge.soft { background: transparent; color: var(--c08-ink); border: 1px solid var(--c08-ink); padding: 0 8px; }
.c08-dec h2 { font-size: 25px; line-height: 1.12; font-weight: 800; letter-spacing: -.035em; margin: 10px 0 8px; }
.c08-dec .why { font-size: 13.5px; line-height: 1.45; }
.c08-dec .rf-checklist { background: #fff; border: 1px solid var(--c08-ink); padding: 8px 12px; margin: 12px 0 2px; gap: 2px; }
.c08-dec .rf-opt { border: 1px solid var(--c08-ink); border-radius: 0; background: #fff; padding: 8px 14px; }
.c08-dec .rf-options { gap: 6px; margin-top: 12px; }
.c08-dec .rf-opt:hover { background: var(--c08-ink); color: #fff; } .c08-dec .rf-opt:hover .rf-opt-h { color: #d9d9d3; }
.c08-dec .rf-opt.is-rec { box-shadow: inset 5px 0 0 var(--c08-ink); border-color: var(--c08-ink); padding-left: 19px; }
.c08-dec .rf-opt.is-chosen { background: var(--c08-ink); color: #fff; } .c08-dec .rf-opt-l em { color: inherit; opacity: .75; }
.c08-dec .rf-opt-l { font-size: 15px; letter-spacing: -.015em; } .c08-dec .rf-opt-h { color: #4d4d49; }
.c08-dec .rf-answered { color: var(--c08-ink); font-size: 13px; } .c08-dec .rf-linkbtn { color: var(--c08-ink); font-weight: 700; }
.c08-sim { margin-top: 6px; font-size: 12.5px; }
.c08-q { padding: 10px 0; border-top: 1px solid var(--rf-line); } .c08-q:first-of-type { border-top: 0; padding-top: 2px; }
.c08-q .q { font-weight: 700; font-size: 14px; letter-spacing: -.015em; line-height: 1.3; } .c08-q .d { font-size: 12.5px; color: var(--rf-muted); margin-top: 3px; letter-spacing: 0; }
.c08-q-o { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; align-items: center; } .c08-q-o .d { margin: 0 0 0 auto; font-size: 12.5px; color: var(--rf-muted); }
.c08-qbtn { border: 1px solid var(--c08-ink); padding: 4px 10px; font-size: 12.5px; font-weight: 600; background: #fff; } .c08-qbtn:hover, .c08-qbtn.on { background: var(--c08-ink); color: #fff; }
.c08-ask { font-size: 17px; line-height: 1.35; font-weight: 600; letter-spacing: -.02em; max-width: 48ch; }
.c08-cols2 { display: grid; grid-template-columns: 1fr 1fr; gap: 26px; margin-top: 14px; } .c08-cols2 h4 { font-size: 12.5px; font-weight: 800; margin-bottom: 4px; }
.c08-cols2 li { position: relative; padding: 3px 0 3px 14px; font-size: 13px; line-height: 1.4; letter-spacing: 0; } .c08-cols2 li::before { content: ""; position: absolute; left: 0; top: 12px; width: 7px; height: 1px; background: var(--c08-ink); }

/* latched panes */
.c08-panes { flex: 0 0 0; width: 0; min-width: 0; overflow: hidden; display: flex; flex-direction: column; background: #fff; border-left: 0 solid var(--c08-ink); transition: flex-basis .3s var(--c08-ease), border-width .3s; visibility: hidden; }
.c08-work:not([data-n="0"]) .c08-panes { flex-basis: 45%; border-left-width: 1px; visibility: visible; }
.c08-work[data-n="0"] .c08-panes { transition: flex-basis .3s var(--c08-ease), border-width .3s, visibility 0s .3s; }
.c08-pane { width: 45cqw; flex: 1 1 0; min-height: 0; display: flex; flex-direction: column; overflow: hidden; transition: flex-grow .28s var(--c08-ease), visibility 0s; }
.c08-pane[data-empty] { visibility: hidden; transition: flex-grow .28s var(--c08-ease), visibility 0s .28s; }
.c08-panes.is-drag .c08-pane { transition: none; }
.c08-pane-h { flex: none; height: 42px; display: flex; align-items: center; gap: 8px; padding: 0 8px 0 12px; background: var(--c08-y); border-bottom: 1px solid var(--c08-ink); }
.c08-pane-h h2 { font-size: 15px; font-weight: 800; letter-spacing: -.025em; } .c08-pane-h .sp { flex: 1; }
.c08-pane-h .c08-latched { font-size: 12px; font-weight: 600; margin-left: 4px; }
.c08-hb { display: grid; place-items: center; width: 28px; height: 28px; border: 1px solid var(--c08-ink); background: #fff; } .c08-hb:hover { background: var(--c08-ink); color: #fff; }
.c08-pane-b, .c08-sheet-b { flex: 1; min-height: 0; overflow: auto; padding: 18px 20px 24px; container: c08p / inline-size; }
.c08-pane-b[data-k="chat"], .c08-sheet-b[data-k="chat"] { overflow: hidden; padding: 0; display: flex; flex-direction: column; }
.c08-div { flex: none; order: 1; width: 45cqw; height: 0; position: relative; cursor: row-resize; touch-action: none; z-index: 3; transition: height .28s var(--c08-ease); outline-offset: -2px; }
.c08-work[data-n="2"] .c08-div { height: 16px; }
.c08-div::before { content: ""; position: absolute; left: 0; right: 0; top: 50%; height: 1px; background: var(--c08-ink); }
.c08-div i { position: absolute; left: 50%; top: 50%; width: 48px; height: 10px; transform: translate(-50%, -50%); background: #fff; border: 1px solid var(--c08-ink); }
.c08-div::before, .c08-div i { opacity: 0; transition: opacity .15s; }
.c08-work[data-n="2"] .c08-div::before, .c08-work[data-n="2"] .c08-div i { opacity: 1; transition-delay: .22s; }
.c08-work:not([data-n="2"]) .c08-div { visibility: hidden; transition: height .28s var(--c08-ease), visibility 0s .16s; }
.c08-div i::after { content: ""; position: absolute; left: 8px; right: 8px; top: 3px; height: 2px; border-top: 1px solid var(--c08-ink); border-bottom: 1px solid var(--c08-ink); }
.c08-div:hover i, .c08-div:focus-visible i, .c08-div.is-drag i { background: var(--c08-y); }

/* kernel toasts float above the peek bar and never take a click */
.rf-toast { bottom: 80px; pointer-events: none; }

/* the peek sheet */
.c08-scrim { position: absolute; inset: 0; z-index: 10; background: rgba(17, 17, 17, .34); -webkit-backdrop-filter: blur(6px); backdrop-filter: blur(6px); opacity: 0; visibility: hidden; transition: opacity .14s, visibility 0s .14s; }
.c08-scrim[data-open] { opacity: 1; visibility: visible; transition: opacity .14s; }
.c08-sheet { position: absolute; left: 14%; width: 72%; top: 6%; height: 88%; display: flex; flex-direction: column; background: #fff; border: 1px solid var(--c08-ink); box-shadow: 0 30px 80px rgba(0, 0, 0, .34); transform: translateY(12px) scale(.985); transition: transform .18s var(--c08-ease); }
.c08-scrim[data-open] .c08-sheet { transform: none; }
.c08-sheet-h { flex: none; height: 46px; display: flex; align-items: center; gap: 10px; padding: 0 16px; background: var(--c08-y); border-bottom: 1px solid var(--c08-ink); }
.c08-sheet-h b { font-size: 17px; font-weight: 800; letter-spacing: -.03em; } .c08-sheet-tag { font-size: 12px; font-weight: 700; padding: 1px 8px; background: var(--c08-ink); color: #fff; }
.c08-sheet-hint { margin-left: auto; font-size: 13px; font-weight: 600; text-align: right; }
.c08-sheet-b { padding: 22px 28px 28px; }

/* the peek bar */
.c08-bar { flex: none; height: 64px; display: flex; align-items: stretch; background: #fff; border-top: 1px solid var(--c08-ink); user-select: none; -webkit-user-select: none; position: relative; z-index: 20; }
.c08-legend { flex: none; width: 168px; padding: 0 16px; display: flex; flex-direction: column; justify-content: center; border-right: 1px solid var(--c08-ink); font-size: 12.5px; color: var(--rf-muted); line-height: 1.3; }
.c08-legend b { color: var(--c08-ink); font-size: 14px; font-weight: 800; letter-spacing: -.02em; }
.c08-chip { position: relative; flex: 1 1 0; min-width: 0; display: flex; align-items: center; gap: 10px; padding: 0 12px; border-right: 1px solid var(--c08-ink); text-align: left; touch-action: none; transition: background .08s; }
.c08-chip:last-child { border-right: 0; } .c08-chip:hover { background: var(--rf-wash); }
.c08-chip[data-down] { background: var(--c08-y2); } .c08-chip[data-peek] { background: var(--c08-y); }
.c08-chip[aria-pressed="true"]::after { content: ""; position: absolute; left: 0; right: 0; bottom: 0; height: 6px; background: var(--c08-y); border-top: 1px solid var(--c08-ink); }
.c08-key { flex: none; width: 24px; height: 24px; display: grid; place-items: center; border: 1px solid var(--c08-ink); background: #fff; font-size: 13px; font-weight: 800; letter-spacing: 0; }
.c08-chip[aria-pressed="true"] .c08-key { background: var(--c08-y); } .c08-chip[data-peek] .c08-key { background: var(--c08-ink); color: #fff; }
.c08-chip-t { min-width: 0; display: flex; flex-direction: column; gap: 1px; }
.c08-chip-t b { font-size: 14px; font-weight: 800; letter-spacing: -.025em; white-space: nowrap; }
.c08-chip-t small { font-size: 12px; color: var(--rf-muted); letter-spacing: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; } .c08-chip[data-peek] small { color: var(--c08-ink); }

/* shared body parts (panes and sheet) */
.c08-body-sec { margin-top: 22px; } .c08-body-sec:first-child { margin-top: 0; }
.c08-verdict { display: flex; align-items: center; gap: 4px; font-size: 18px; font-weight: 800; letter-spacing: -.03em; line-height: 1.25; margin-bottom: 14px; }
.c08-verdict .rf-dot { width: 11px; height: 11px; margin-right: 8px; }
.c08-ledger { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); border: 1px solid var(--c08-ink); }
.c08-cell { padding: 12px 14px 14px; border-left: 1px solid var(--c08-ink); min-width: 0; } .c08-cell:first-child { border-left: 0; }
.c08-cell h4 { font-size: 12.5px; font-weight: 700; color: var(--rf-muted); } .c08-cell .v { margin-top: 4px; font-size: 21px; font-weight: 800; letter-spacing: -.035em; line-height: 1.15; }
.c08-cell .v.num { font-size: 40px; font-weight: 300; letter-spacing: -.06em; line-height: 1; } .c08-cell .v.num i { font-style: normal; color: var(--rf-muted); font-size: 24px; letter-spacing: -.04em; }
.c08-cell .v.na { font-weight: 300; color: var(--rf-muted); } .c08-cell .v.num.na { font-size: 28px; padding-top: 6px; }
.c08-pane-b .c08-cell .v { font-size: 18px; } .c08-pane-b .c08-cell .v.num { font-size: 34px; } .c08-pane-b .c08-cell { padding: 10px 12px 12px; }
.c08-cell p { margin-top: 6px; font-size: 12.5px; color: var(--rf-muted); line-height: 1.4; letter-spacing: 0; }
@container c08p (max-width: 540px) { .c08-ledger { grid-template-columns: 1fr; } .c08-cell { border-left: 0; border-top: 1px solid var(--c08-ink); } .c08-cell:first-child { border-top: 0; } .c08-ba { grid-template-columns: 1fr !important; } }
@container c08p (max-width: 760px) { .c08-two, .c08-skills { grid-template-columns: 1fr !important; } }
.c08-pf { display: grid; grid-template-columns: 120px 1fr; gap: 4px 12px; padding: 8px 0; border-top: 1px solid var(--rf-line); font-size: 13px; line-height: 1.4; letter-spacing: 0; } .c08-pf b { font-weight: 700; letter-spacing: -.01em; } .c08-pf .r { font-weight: 800; margin-right: 6px; }
.c08-pf .fail { color: var(--rf-bad); } .c08-pf .pass { color: var(--rf-ok); } .c08-pf .na { color: var(--rf-muted); }
.c08-two { display: grid; grid-template-columns: 1fr 1fr; gap: 24px; }
.c08-ba { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin-top: 8px; } .c08-ba > div { border: 1px solid var(--c08-ink); padding: 10px 12px; font-size: 13px; line-height: 1.4; letter-spacing: 0; } .c08-ba b { display: block; font-size: 14px; letter-spacing: -.02em; margin: 2px 0 4px; }
.c08-ba .lbl { font-size: 12px; font-weight: 700; color: var(--rf-muted); } .c08-ba .bad { background: var(--rf-del); } .c08-ba .good { background: var(--rf-add); } .c08-ba .none { border-style: dashed; color: var(--rf-muted); }
.c08-ba p + p { margin-top: 2px; }
.c08-note { font-size: 13px; color: var(--rf-muted); line-height: 1.45; letter-spacing: 0; margin: 0 0 12px; }
.c08-lead { font-size: 17px; font-weight: 700; letter-spacing: -.025em; line-height: 1.3; margin-bottom: 8px; }
.c08-links { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 22px; padding-top: 14px; border-top: 1px solid var(--rf-line); }
.c08-btn { border: 1px solid var(--c08-ink); padding: 5px 12px; font-size: 13px; font-weight: 700; background: #fff; letter-spacing: -.01em; } .c08-btn:hover, .c08-btn.on { background: var(--c08-ink); color: #fff; } .c08-btn.sm { padding: 3px 9px; font-size: 12.5px; white-space: nowrap; align-self: start; }
.c08-app .rf-test { border-bottom-color: var(--rf-line); font-size: 13px; padding: 6px 0; } .c08-app .rf-test.is-proof { background: var(--c08-y2); padding-left: 8px; }
.c08-app .rf-diff { border-color: var(--c08-ink); border-radius: 0; } .c08-app .rf-diff-head { background: var(--rf-wash); border-bottom-color: var(--c08-ink); }
.c08-app .rf-metric { padding: 5px 0; border-top: 1px solid var(--rf-line); }
.c08-skills { display: grid; grid-template-columns: 1fr 1fr; gap: 10px 22px; }
.c08-sk-card { display: grid; grid-template-columns: 26px 1fr auto; gap: 4px 12px; align-items: start; padding: 11px 0; border-top: 1px solid var(--rf-line); }
.c08-sk-card .rf-skill-mono { border-radius: 0; width: 26px; height: 26px; }
.c08-sk-card.off .rf-skill-mono { background: transparent; color: var(--rf-muted); box-shadow: inset 0 0 0 1.5px #8a8a84; }
.c08-sk-name { font-size: 14.5px; font-weight: 800; letter-spacing: -.025em; text-decoration: underline; text-decoration-thickness: 1px; text-underline-offset: 3px; }
.c08-sk-card p { font-size: 12.5px; line-height: 1.4; color: var(--rf-muted); letter-spacing: 0; margin-top: 2px; } .c08-sk-card p.s { color: var(--c08-ink); font-weight: 600; }
.c08-sk-card .c08-btn { grid-column: 3; grid-row: 1; }
.c08-sk-card .c08-tag { grid-column: 3; grid-row: 1; margin: 0; align-self: start; white-space: nowrap; } .c08-sk-name.plain { text-decoration: none; cursor: default; }
.c08-model { display: grid; grid-template-columns: 1fr auto; gap: 4px 16px; padding: 13px 0; border-top: 1px solid var(--rf-line); }
.c08-model h4 { font-size: 16px; font-weight: 800; letter-spacing: -.03em; } .c08-model h4 small { font-weight: 400; font-size: 12.5px; color: var(--rf-muted); letter-spacing: 0; margin-left: 6px; }
.c08-model p { font-size: 13px; line-height: 1.4; letter-spacing: 0; color: var(--rf-muted); margin-top: 2px; } .c08-model .tags { margin-left: 8px; }
.c08-tag { display: inline-block; font-size: 12px; font-weight: 700; padding: 0 7px; border: 1px solid var(--c08-ink); margin-left: 6px; letter-spacing: 0; vertical-align: 2px; } .c08-tag.on { background: var(--c08-ink); color: #fff; }
.c08-model .rf-bars { margin-right: 10px; }
.c08-model > .c08-tag { margin: 0; align-self: start; white-space: nowrap; padding: 2px 8px; }
.c08-older-top { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; font-size: 13px; color: var(--rf-muted); margin-bottom: 6px; } .c08-older-top .rf-status { color: var(--c08-ink); }
.c08-older-h { font-size: 22px; font-weight: 800; letter-spacing: -.035em; line-height: 1.12; margin-bottom: 14px; }
.c08-facts { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); border: 1px solid var(--c08-ink); margin: 14px 0; } .c08-facts > div { padding: 9px 12px; border-left: 1px solid var(--c08-ink); } .c08-facts > div:first-child { border-left: 0; }
.c08-facts small { display: block; font-size: 12px; color: var(--rf-muted); letter-spacing: 0; } .c08-facts b { font-size: 20px; font-weight: 300; letter-spacing: -.04em; font-variant-numeric: tabular-nums; } .c08-facts b.w { font-weight: 800; font-size: 15px; letter-spacing: -.02em; line-height: 1.5; }
.c08-older .c08-track { margin: 6px 0 4px; }
.c08-older-dec { background: var(--c08-y); border: 1px solid var(--c08-ink); padding: 14px 16px 16px; } .c08-older-dec b { display: block; font-size: 16px; letter-spacing: -.025em; line-height: 1.3; margin-bottom: 4px; }
.c08-older-dec p { font-size: 13px; letter-spacing: 0; } .c08-older-dec .c08-q-o { margin-top: 10px; } .c08-older-dec .c08-qbtn { padding: 6px 12px; font-size: 13px; }
.c08-chat { flex: 1; min-height: 0; display: flex; flex-direction: column; }
.c08-thread { flex: 1; min-height: 0; overflow: auto; padding: 16px 20px; }
.c08-thread .rf-thread { gap: 12px; } .c08-thread .rf-msg { max-width: 88%; } .c08-thread .rf-msg p { border-radius: 0; background: var(--rf-wash); font-size: 13.5px; line-height: 1.45; letter-spacing: 0; padding: 8px 12px; } .c08-thread .rf-msg.from-you p { background: var(--c08-ink); color: #fff; }
.c08-thread .rf-msg-w { font-size: 12px; font-weight: 600; margin-bottom: 2px; }
.c08-compose { flex: none; padding: 12px 16px; border-top: 1px solid var(--c08-ink); background: var(--rf-wash); }
.c08-compose .rf-chatform input { border: 1px solid var(--c08-ink); border-radius: 0; padding: 9px 12px; font-size: 13.5px; } .c08-compose .rf-chatform input:disabled { background: #fff; border-style: dashed; color: var(--rf-muted); }
.c08-compose .rf-sendbtn { border-radius: 0; width: 40px; background: var(--c08-ink); } .c08-compose .rf-sendbtn:disabled { opacity: .35; cursor: default; }
.c08-app .rf-skill-mono, .c08-app .rf-opt-l em, .c08-app .rf-diff-status, .c08-app .rf-diff-partial { font-size: 12px; }
.c08-hint-lock { font-size: 12.5px; color: var(--rf-muted); margin-top: 6px; letter-spacing: 0; }

@container rf (max-width: 1250px) {
  .c08-head { gap: 14px; padding: 0 14px 0 18px; } .c08-hr { gap: 12px; } .c08-brand small { display: none; } .c08-rev .long { display: none; } .c08-rev .short { display: inline; }
  .c08-sk { padding-left: 12px; gap: 12px; } .c08-sk .rf-skill-name { display: none; } .c08-sk .rf-skill { padding: 2px; }
  .c08-legend { width: 118px; padding: 0 12px; } .c08-chip { padding: 0 9px; gap: 7px; } .c08-chip-t b { font-size: 13.5px; }
  .c08-main-in { padding: 20px 28px 26px; column-gap: 36px; }
  .c08-clockn { font-size: 96px; } .c08-stepn { font-size: 60px; } .c08-hero { gap: 38px; margin: 16px 0 18px; }
  .c08-title { font-size: 26px; }
  .c08-dec { padding: 16px 18px 18px; } .c08-dec h2 { font-size: 22px; }
  .c08-sheet { left: 9%; width: 82%; }
}
@container rf (max-height: 780px) { .c08-run .c08-sec { margin-top: 16px; } .c08-col { gap: 18px; } .c08-hide-short { display: none; } .c08-clockn { font-size: 88px; } .c08-hero { margin: 14px 0 14px; } }

/* A latched pane narrows the main surface. One column: a compact run, and a blocking decision moves to the top so its options
   are answerable without a scroll. The run's detail (step note, last recorded) follows the decision. Placed last so it wins. */
@container c08m (max-width: 900px) {
  .c08-main-in { display: flex; flex-direction: column; align-items: stretch; gap: 0; padding: 16px 26px 28px; }
  .c08-col, .c08-run { display: contents; }
  .c08-run-top, .c08-title, .c08-hero, .c08-track { order: 1; }
  .c08-dec { order: 2; margin-bottom: 20px; }
  .c08-stepnote, .c08-run .c08-sec { order: 3; }
  .c08-queue { order: 4; margin-bottom: 22px; } .c08-brief { order: 5; }
  .c08-main-in.dec-first .c08-dec { order: 0; }
  .c08-run-top { margin-bottom: 8px; }
  .c08-title { font-size: 22px; margin: 0 0 2px; }
  .c08-hero { gap: 28px; margin: 8px 0 16px; }
  .c08-clockn { font-size: 56px; } .c08-stepn { font-size: 40px; } .c08-stepn i { font-size: 20px; }
  .c08-clock small, .c08-stepbig small { margin-top: 8px; } .c08-step-l { margin-top: 8px; }
  .c08-track { margin-bottom: 20px; }
  .c08-stepnote { margin: 0 0 14px; } .c08-sn-l { display: inline; }
  .c08-run .c08-sec { margin: 0 0 22px; }
  .c08-dec h2 { font-size: 22px; }
}
`,
  mount: function (root, ctx) {
    var esc = ctx.esc, ui = ctx.ui, icon = ctx.icon, fmt = ctx.fmt;
    var HOLD = 240;        // ms of holding before the sheet appears (a peek)
    var TAP_MAX = 450;     // a press let go within this many ms is still a click: it latches, even if the sheet had just begun to show
    var KINDS = [
      { id: 'evidence', key: 'e', label: 'Evidence' }, { id: 'diff', key: 'd', label: 'Diff' }, { id: 'checks', key: 'c', label: 'Checks' },
      { id: 'skills', key: 's', label: 'Skills' }, { id: 'model', key: 'm', label: 'Model' }, { id: 'older', key: 'o', label: 'Older run' }, { id: 'chat', key: 't', label: 'Chat' }
    ];
    var KMAP = {}, BYKEY = {};
    KINDS.forEach(function (k) { KMAP[k.id] = k; BYKEY[k.key] = k; });
    var shell = root.parentNode;
    root.classList.add('c08-app');

    var panes = [];            // latched panes in slot order (0 = top): {kind, stamp, el}
    var stamp = 0;             // latch order, so a third latch can replace the older pane
    var ratio = 0.5;           // share of the right column given to the top pane
    var peek = null;           // {kind, source: 'pointer' | 'key'}
    var press = null;          // a pointer press on a chip: {chip, kind, timer, fired, cancelled}
    var kheld = null;          // a held letter key: {key, kind, timer, fired}
    var timers = [];

    /* ---------- static shell ---------- */
    root.innerHTML = '<header class="c08-head"></header>' +
      '<div class="c08-work" data-n="0">' +
        '<div class="c08-mainwrap"><main class="c08-main"><div class="c08-main-in"></div></main><i class="c08-fade" aria-hidden="true"></i></div>' +
        '<div class="c08-panes" aria-label="Latched panes">' +
          '<section class="c08-pane" data-empty data-rf="pane"><div class="c08-pane-h"></div><div class="c08-pane-b"></div></section>' +
          '<div class="c08-div" role="separator" aria-orientation="horizontal" aria-valuemin="18" aria-valuemax="82" aria-valuenow="50" tabindex="0" aria-label="Resize the two latched panes. Arrow keys move the divider." title="Drag to resize"><i></i></div>' +
          '<section class="c08-pane" data-empty data-rf="pane"><div class="c08-pane-h"></div><div class="c08-pane-b"></div></section>' +
        '</div>' +
        '<div class="c08-scrim" aria-hidden="true"><div class="c08-sheet" role="dialog" aria-label="Peek" data-rf="peek-sheet"><div class="c08-sheet-h"></div><div class="c08-sheet-b"></div></div></div>' +
      '</div>' +
      '<footer class="c08-bar" role="toolbar" aria-label="Peek bar. Hold a chip to peek, click it to latch."></footer>';
    var head = root.querySelector('.c08-head'), work = root.querySelector('.c08-work'), main = root.querySelector('.c08-main'), mainIn = root.querySelector('.c08-main-in');
    var panesEl = root.querySelector('.c08-panes'), divider = root.querySelector('.c08-div');
    var pe = [].slice.call(root.querySelectorAll('.c08-pane'));
    var scrim = root.querySelector('.c08-scrim'), sheetH = root.querySelector('.c08-sheet-h'), sheetB = root.querySelector('.c08-sheet-b');
    var bar = root.querySelector('.c08-bar');
    bar.innerHTML = '<div class="c08-legend"><b>Hold to peek</b><span>Click to latch</span></div>' + KINDS.map(function (k) {
      var K = k.key.toUpperCase();
      return '<button type="button" class="c08-chip" data-kind="' + k.id + '"' + (k.id === 'evidence' ? ' data-rf-open="evidence"' : '') + ' aria-pressed="false" aria-keyshortcuts="' + K + '" title="' + k.label + ': hold to peek, click to latch. Key ' + K + ', or Shift+' + K + ' to latch."><span class="c08-key">' + K + '</span><span class="c08-chip-t"><b>' + k.label + '</b><small></small></span></button>';
    }).join('');
    var chipEls = {}; [].forEach.call(bar.querySelectorAll('.c08-chip'), function (c) { chipEls[c.getAttribute('data-kind')] = c; });

    /* ---------- small view helpers ---------- */
    function sec(title, meta, inner, cls) { return '<section class="c08-sec' + (cls ? ' ' + cls : '') + '"><header><h3>' + esc(title) + '</h3>' + (meta ? '<span>' + esc(meta) + '</span>' : '') + '</header>' + inner + '</section>'; }
    function track(steps) {
      return '<ol class="c08-track" aria-label="Seven steps">' + steps.map(function (s) {
        return '<li class="s-' + s.state + '" title="' + esc(s.label + (s.note ? '. ' + s.note : '')) + '"><span class="bar"></span><span class="t"><b>' + s.n + '</b><span>' + esc(s.short) + '</span></span></li>';
      }).join('') + '</ol>';
    }
    function bars(n) { var o = ''; for (var i = 1; i <= 5; i++) o += '<i class="' + (i <= n ? 'on' : '') + '"></i>'; return '<span class="rf-bars" aria-label="' + n + ' of 5">' + o + '</span>'; }
    function paneIndex(kind) { for (var i = 0; i < panes.length; i++) if (panes[i].kind === kind) return i; return -1; }
    function chipFact(kind, v) {
      var e = v.evidence, sc = v.scenario;
      switch (kind) {
        case 'evidence': return sc === 'ready' ? 'Safe to accept' : (sc === 'interrupted' ? 'Unverified' : 'In progress');
        case 'diff': return v.diff.totals.files + (v.diff.partial ? ' of 6 files' : ' files, ' + fmt.signed(v.diff.totals.add, v.diff.totals.del));
        case 'checks': return e.checks.candidate.status === 'pass' ? e.checks.candidate.passed + ' of ' + e.checks.candidate.total + ' pass' : (e.checks.candidate.status === 'pending' ? 'Not run yet' : 'Never finished');
        case 'skills': return v.skills.filter(function (s) { return s.applied; }).length + ' of ' + v.skills.length + ' applied';
        case 'model': return v.models.changed ? 'Next run: ' + v.models.next.name : v.models.active.name;
        case 'older': return v.older.num + ', ' + v.older.stoppedAgo;
        default: return v.chat.messages.length + ' messages';
      }
    }

    /* ---------- header ---------- */
    function headHtml(v) {
      function skillBtn(s) {
        return '<button type="button" class="rf-skill ' + (s.applied ? 'is-applied' : 'is-available') + (s.queued && !s.applied ? ' is-queued' : '') + '" data-rf="skill" data-act="skill-info" data-skill="' + esc(s.id) + '" aria-haspopup="dialog" title="' + esc(s.name + (s.applied ? ', applied to this run' : (s.queued ? ', queued for the next run' : ', available'))) + '">' +
          '<span class="rf-skill-mono">' + esc(s.mono) + '</span>' + (s.applied ? '<span class="rf-skill-name">' + esc(s.name) + '</span>' : '') + '</button>';
      }
      var ap = v.skills.filter(function (s) { return s.applied; }), av = v.skills.filter(function (s) { return !s.applied; });
      var sk = '<div class="c08-skg"><span class="c08-sk-l"><b>Applied</b> ' + ap.length + '</span><div class="c08-skr">' + ap.map(skillBtn).join('') + '</div></div>' +
        '<div class="c08-skg"><span class="c08-sk-l"><b>Available</b> ' + av.length + '</span><div class="c08-skr">' + av.map(skillBtn).join('') + '</div></div>';
      return '<div class="c08-brand"><b>RockFlow</b><i>' + esc(v.project.name) + '</i><small>main ' + esc(v.project.baseCommit) + '</small></div>' +
        '<div class="c08-hr"><span class="c08-rev"><span class="long">Reviewed by </span><span class="short">Review: </span><b>' + esc(v.models.reviewer.name) + '</b></span>' + ui.modelChip(v) + '<div class="c08-sk" role="group" aria-label="Skills. Solid are applied to this run, dashed are available.">' + sk + '</div></div>';
    }

    /* ---------- main surface ---------- */
    function runHtml(v) {
      var r = v.run, cur = r.step;
      var el = v.metrics[0];
      var earlier = r.events.slice(-3, -1).reverse();
      return '<section class="c08-run">' +
        '<div class="c08-run-top">' + ui.statusChip(v) + '<span class="c08-runno">Run ' + esc(r.num) + '</span><span class="c08-branch">' + esc(r.branch) + '</span></div>' +
        '<h1 class="c08-title">' + esc(r.title) + '</h1>' +
        '<div class="c08-hero"><div class="c08-clock"><span class="c08-clockn" data-rf="elapsed">' + esc(r.elapsedText) + '</span><small>Elapsed. ' + esc(el.note || '') + '</small></div>' +
        '<div class="c08-stepbig"><span class="c08-stepn">' + r.stepNo + '<i>/' + r.stepsTotal + '</i></span><span class="c08-step-l" data-rf="step">' + (r.status === 'interrupted' ? 'Stopped at: ' : (r.status === 'running' ? 'Now: ' : 'Last step: ')) + esc(cur.label) + '</span></div></div>' +
        track(v.steps) + '<p class="c08-stepnote"><span class="c08-sn-l">Step ' + r.stepNo + ': </span>' + esc(cur.note) + '</p>' +
        sec('Last recorded', 'Writer ' + r.model.name, '<p class="c08-last"><time>' + esc(r.lastRecorded.at) + '</time><span>' + esc(r.lastRecorded.text) + '</span></p>' +
          '<ul class="c08-earlier c08-hide-short">' + earlier.map(function (e) { return '<li><time>' + esc(e.at) + '</time><span>' + esc(e.text) + '</span></li>'; }).join('') + '</ul>') +
        '</section>';
    }
    function decisionHtml(v) {
      var d = v.decision;
      return '<section class="c08-dec" data-rf="decision"><div class="c08-dec-tag">' + (d.answered ? '<span class="c08-badge soft">Answered</span>' : (d.blocking ? '<span class="c08-badge">Blocking</span>' : '<span class="c08-badge soft">Not blocking</span>')) + '<span>' + (d.priority === 'now' ? 'Needs you now' : 'Needs you soon') + '. ' + esc(d.due) + '</span></div>' +
        '<h2>' + esc(d.question) + '</h2><p class="why">' + esc(d.why) + '</p>' + ui.checklist(d) + ui.options(d) + (d.answered ? '<p class="c08-sim">' + esc(ctx.copy.sim) + '</p>' : '') + '</section>';
    }
    function queueHtml(v) {
      var rest = v.decisions.filter(function (d) { return !d.primary; });
      return '<section class="c08-queue c08-sec"><header><h3>Also waiting</h3><span>' + rest.filter(function (d) { return d.pending; }).length + ' of ' + rest.length + ' open</span></header>' + rest.map(function (d) {
        return '<div class="c08-q"><p class="q">' + esc(d.question) + '</p>' + (d.answered ? '<div class="c08-q-o"><span class="c08-qbtn on" aria-hidden="true">' + esc(d.answeredOption.label) + '</span><button type="button" class="c08-qbtn" data-act="unanswer" data-decision="' + esc(d.id) + '">Undo</button></div><p class="d">' + esc(d.answeredOption.consequence) + '</p>' :
          '<div class="c08-q-o">' + d.options.map(function (o) { return '<button type="button" class="c08-qbtn" data-act="answer" data-decision="' + esc(d.id) + '" data-option="' + esc(o.id) + '" title="' + esc(o.hint) + '">' + esc(o.label) + '</button>'; }).join('') + '<span class="d">' + esc(d.due) + '</span></div>') + '</div>';
      }).join('') + '</section>';
    }
    function briefHtml(v) {
      var b = v.brief;
      return '<section class="c08-brief c08-sec"><header><h3>The brief</h3><span>' + esc(b.goal) + '</span></header><p class="c08-ask">' + esc(b.request) + '</p><div class="c08-cols2"><div><h4>Constraints</h4><ul>' +
        b.constraints.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul></div><div><h4>Done when</h4><ul>' + b.done.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul></div></div></section>';
    }

    /* ---------- peek and pane bodies ---------- */
    function proofRows(pr) {
      return '<p class="c08-note" style="margin:0 0 6px"><code>' + esc(pr.test) + '</code></p>' +
        '<div class="c08-pf"><b>On main</b><span><span class="r fail">Fails</span>' + esc(pr.before.detail.replace(/^Fails on main with /, '')) + '</span></div>' +
        '<div class="c08-pf"><b>On the candidate</b><span>' + (pr.after.recorded ? '<span class="r pass">Passes</span>The same test, run again on the candidate.' : '<span class="r na">Not recorded</span>' + esc(pr.after.detail.replace(/^Not recorded( yet)?\.? ?/, '') || 'Checks start at step 5.')) + '</span></div>';
    }
    function evidenceHtml(v) {
      var e = v.evidence, sc = v.scenario, ck = e.checks.candidate, pr = e.proof, rv = e.review;
      var cChecks = ck.status === 'pass' ? '<div class="v num">' + ck.passed + '<i>/' + ck.total + '</i></div><p>Pass on the candidate. Main passes ' + e.checks.base.passed + ' of ' + e.checks.base.total + '.</p>' :
        '<div class="v num na">Not run</div><p>' + (sc === 'interrupted' ? 'The run stopped while the checks were starting.' : 'They start at step 5.') + '</p>';
      var cProof = '<div class="v' + (pr.status === 'demonstrated' ? '' : ' na') + '">' + esc(pr.statusLabel) + '</div><p>' + (pr.status === 'demonstrated' ? 'Fails on main, passes on the candidate.' : 'Fails on main. The candidate half is not recorded.') + '</p>';
      var cRev = '<div class="v' + (rv.status === 'not_started' ? ' na' : '') + '">' + esc(rv.statusLabel) + '</div><p>' + (rv.status === 'not_started' ? esc(rv.reviewer) + ' has not started.' : 'By ' + esc(rv.reviewer) + ', a different model from the writer.') + '</p>';
      var b = e.behavior;
      var after = b.after ? '<div class="good"><span class="lbl">' + esc(b.after.label) + '</span><b>' + esc(b.after.headline) + '</b>' + b.after.lines.map(function (x) { return '<p>' + esc(x) + '</p>'; }).join('') + '</div>' :
        '<div class="none"><span class="lbl">On the candidate</span><b>Not recorded</b><p>' + esc(b.afterNote.replace(/^Not recorded( yet)?\.? ?/, '') || 'Nothing to show until the candidate has been exercised.') + '</p></div>';
      return '<div class="c08-ev" data-rf="evidence-view">' +
        '<p class="c08-verdict"><span>' + ui.dot(e.verdict.tone) + '</span>' + esc(e.verdict.text) + '</p>' +
        '<div class="c08-ledger"><div class="c08-cell"><h4>Checks</h4>' + cChecks + '</div><div class="c08-cell"><h4>Proof of fix</h4>' + cProof + '</div><div class="c08-cell"><h4>Independent review</h4>' + cRev + '</div></div></div>' +
        '<div class="c08-body-sec">' + sec('Proof of fix', pr.statusLabel, proofRows(pr)) + '</div>' +
        '<div class="c08-body-sec">' + sec('Review', rv.statusLabel, '<p class="c08-note" style="margin:0">' + (rv.caveat ? esc(rv.caveat) : 'Not started. Review runs at step 6, after the checks.') + '</p>') + '</div>' +
        '<div class="c08-body-sec">' + sec('What a traveler sees', '', '<p class="c08-note" style="margin:0">' + esc(b.request) + '</p><div class="c08-ba"><div class="bad"><span class="lbl">' + esc(b.before.label) + '</span><b>' + esc(b.before.headline) + '</b>' + b.before.lines.map(function (x) { return '<p>' + esc(x) + '</p>'; }).join('') + '</div>' + after + '</div>') + '</div>' +
        '<div class="c08-body-sec c08-two"><div>' + sec('Scope and safety', '', '<p class="c08-note" style="margin:0 0 4px">' + esc(e.scope.label) + '.</p><p class="c08-note" style="margin:0">' + esc(e.safety.label) + '.</p>') + '</div>' +
        '<div>' + sec('Not reported', 'by this runner', ui.metrics(v, ['tokens', 'cost', 'coverage'])) + '</div></div>' +
        '<div class="c08-links"><button type="button" class="c08-btn" data-c08-open="diff">Open the diff beside this</button><button type="button" class="c08-btn" data-c08-open="checks">Open the checks</button></div>';
    }
    function diffHtml(v) {
      var sc = v.scenario;
      var note = sc === 'interrupted' ? 'All 6 files are written, but nothing has been checked: the checks never finished and the review has not started.' : v.diff.note;
      return '<div data-rf="diff-view"><p class="c08-lead">' + v.diff.totals.files + (v.diff.partial ? ' of 6 files written so far' : ' files changed') + ', <span style="font-weight:400">' + esc(fmt.signed(v.diff.totals.add, v.diff.totals.del)) + ' lines</span></p><p class="c08-note">' + esc(note) + ' Each hunk says why it is there and which skills shaped it.</p>' + ui.diffAll(v, { why: true }) + '</div>';
    }
    function checksHtml(v) {
      var e = v.evidence, ck = e.checks.candidate;
      return '<div data-rf="checks-view"><p class="c08-lead">' + (ck.status === 'pass' ? '52 of 52 checks pass on the candidate' : 'Checks: not run') + '</p><p class="c08-note">Main: ' + esc(e.checks.base.label) + '. Candidate: ' + esc(ck.label) + '</p>' + ui.testRows(v) +
        '<p class="c08-note" style="margin-top:12px">Showing the 8 checks that matter for this change. ' + ck.total + ' run in full. ' + (ck.status === 'pass' ? '' : 'Nothing is counted as passing until it has run.') + '</p>' +
        '<div class="c08-body-sec">' + sec('Proof of fix', e.proof.statusLabel, proofRows(e.proof)) + '</div></div>';
    }
    /* A peek is read-only (the pointer is held down), so the Skills and Model peeks show plain text and say how to change things. */
    function skillsHtml(v, mode) {
      var ro = mode === 'peek';
      function card(s) {
        var name = ro ? '<span class="c08-sk-name plain">' + esc(s.name) + '</span>' : '<button type="button" class="c08-sk-name" data-rf="skill" data-act="skill-info" data-skill="' + esc(s.id) + '" aria-haspopup="dialog">' + esc(s.name) + '</button>';
        var act = ro ? '<span class="c08-tag' + (s.queued ? ' on' : '') + '">' + (s.queued ? 'In next run' : 'Not in next run') + '</span>' :
          '<button type="button" class="c08-btn sm' + (s.queued ? ' on' : '') + '" data-act="skill-queue" data-skill="' + esc(s.id) + '" aria-pressed="' + s.queued + '">' + (s.queued ? 'In next run' : 'Add to next run') + '</button>';
        return '<article class="c08-sk-card' + (s.applied ? '' : ' off') + (ro ? ' ro' : '') + '"><span class="rf-skill-mono">' + esc(s.mono) + '</span><div>' + name + '<p class="s">' + esc(s.short) + '</p><p>' + esc(ro || !s.applied ? s.contributes : s.did) + '</p></div>' + act + '</article>';
      }
      var ap = v.skills.filter(function (s) { return s.applied; }), av = v.skills.filter(function (s) { return !s.applied; });
      var note = ro ? 'Latch Skills to change the next run. Run ' + esc(v.run.num) + ' keeps the skills it started with.' : 'Click a name to read what the skill contributes. Changes here apply from the next run; run ' + esc(v.run.num) + ' keeps the skills it started with.';
      return '<div data-rf="skills-view"><p class="c08-note">' + note + '</p>' +
        sec('Applied to run ' + v.run.num, ap.length + ' skills', '<div class="c08-skills">' + ap.map(card).join('') + '</div>') + '<div class="c08-body-sec">' + sec('Available', av.length + ' skills, not applied', '<div class="c08-skills">' + av.map(card).join('') + '</div>') + '</div></div>';
    }
    function modelHtml(v, mode) {
      var m = v.models, ro = mode === 'peek';
      return '<div data-rf="model-view"><p class="c08-lead">' + esc(m.note) + '</p><p class="c08-note">' + esc(m.reviewerRule) + (ro ? ' Latch Model to change the next run.' : '') + '</p>' + m.list.map(function (x) {
        var next = x.id === m.next.id, canWrite = x.roles.indexOf('implement') >= 0;
        var act = ro ? '<span class="c08-tag' + (next ? ' on' : '') + '">' + (!canWrite ? 'Review only' : (next ? 'Next run uses this' : 'Not chosen for next run')) + '</span>' :
          '<button type="button" class="c08-btn sm' + (next ? ' on' : '') + '" data-act="model-pick" data-model="' + esc(x.id) + '"' + (canWrite ? '' : ' aria-disabled="true"') + '>' + (!canWrite ? 'Review only' : (next ? 'Next run uses this' : 'Use for next run')) + '</button>';
        return '<div class="c08-model"><div><h4>' + esc(x.name) + '<small>' + esc(x.size) + ', ' + esc(x.context) + '</small>' + (x.id === m.active.id ? '<span class="c08-tag on">Writes ' + esc(v.run.num) + '</span>' : '') + (x.id === m.reviewer.id ? '<span class="c08-tag">Reviews ' + esc(v.run.num) + '</span>' : '') + '</h4>' +
          '<p>' + esc(x.blurb) + ' ' + esc(x.pace) + '</p><p>Speed ' + bars(x.speed) + 'Depth ' + bars(x.depth) + '</p></div>' + act + '</div>';
      }).join('') + '<div class="c08-body-sec">' + sec('Not reported', 'by this runner', ui.metrics(v, ['tokens', 'cost'])) + '</div></div>';
    }
    function olderHtml(v) {
      var o = v.older, d = o.diff, dec = v.decisions.filter(function (x) { return x.id === 'resume-41'; })[0];
      var decHtml = dec ? '<div class="c08-older-dec"><b>' + esc(dec.question) + '</b>' + (dec.answered ? '<p>' + esc(dec.answeredOption.consequence) + '</p><div class="c08-q-o"><button type="button" class="c08-qbtn" data-act="unanswer" data-decision="' + esc(dec.id) + '">Undo</button></div>' :
        '<p>' + esc(dec.why) + '</p><div class="c08-q-o">' + dec.options.map(function (op) { return '<button type="button" class="c08-qbtn" data-act="answer" data-decision="' + esc(dec.id) + '" data-option="' + esc(op.id) + '" title="' + esc(op.hint) + '">' + esc(op.label) + '</button>'; }).join('') + '</div>') + '</div>' : '';
      var lines = d.lines.map(function (l) { return '<div class="rf-dl ' + (l[0] === '+' ? 'add' : (l[0] === '-' ? 'del' : 'ctx')) + '"><i></i><b>' + (l[0] === ' ' ? '' : l[0]) + '</b><code>' + esc(l[1]) + '</code></div>'; }).join('');
      return '<div class="c08-older" data-rf="older-view"><div class="c08-older-top"><span class="rf-status t-stop"><span class="rf-dot t-stop"></span>' + esc(o.statusLabel) + '</span><span>' + esc(o.stoppedAgo) + '</span><span>Writer ' + esc(o.model.name) + '</span></div>' +
        '<h3 class="c08-older-h">Run ' + esc(o.num) + ', ' + esc(o.title) + '</h3>' + track(o.steps) +
        '<div class="c08-facts"><div><small>Stopped at step</small><b>' + o.stepNo + ' of 7</b></div><div><small>Elapsed</small><b>' + esc(o.elapsedText) + '</b></div><div><small>Checks</small><b class="w">None recorded</b></div></div>' +
        sec('Why it stopped', '', '<p class="c08-note" style="margin:0 0 4px">' + esc(o.cause) + '</p><p class="c08-note" style="margin:0"><b style="color:var(--c08-ink)">Last recorded:</b> ' + esc(o.lastRecorded) + '</p>') +
        '<div class="c08-body-sec">' + decHtml + '</div>' +
        '<div class="c08-body-sec">' + sec('Half a change', 'not verified', '<div class="rf-diff"><div class="rf-diff-head"><span class="rf-diff-status">Edited</span><code>' + esc(d.path) + '</code><span class="rf-diff-stat"><b class="a">+' + d.add + '</b> <b class="d">−' + d.del + '</b></span><span class="rf-diff-partial">unfinished</span></div>' + lines + '</div><p class="c08-note" style="margin:6px 0 0">' + esc(o.evidence) + '</p>') + '</div>' +
        '<div class="c08-body-sec">' + sec('What was recorded', o.events.length + ' events', '<ul class="c08-earlier">' + o.events.map(function (e) { return '<li><time>' + fmt.clock(e.t * 1000) + '</time><span>' + esc(e.text) + '</span></li>'; }).join('') + '</ul>') + '</div></div>';
    }
    function bodyHtml(kind, v, mode) {
      switch (kind) {
        case 'evidence': return evidenceHtml(v); case 'diff': return diffHtml(v); case 'checks': return checksHtml(v);
        case 'skills': return skillsHtml(v, mode); case 'model': return modelHtml(v, mode); default: return olderHtml(v);
      }
    }
    /* Fill a pane or sheet body. Chat keeps its input between renders; the others keep their scroll position. */
    function fillBody(el, kind, v, mode) {
      var tag = kind + ':' + mode, same = el.__k === tag;
      el.setAttribute('data-k', kind);
      if (kind === 'chat') {
        if (!same) {
          el.innerHTML = '<div class="c08-chat"><div class="c08-thread"></div><div class="c08-compose">' + (mode === 'peek' ?
            '<form class="rf-chatform" onsubmit="return false"><input type="text" disabled placeholder="Latch Chat to reply" aria-label="Latch Chat to reply"><button type="button" class="rf-sendbtn" disabled aria-label="Send">' + icon('send', 15) + '</button></form><p class="c08-hint-lock">A peek is read-only. Click the Chat chip to latch it and type.</p>' :
            ui.chatForm('Ask RockFlow about this run')) + '</div></div>';
        }
        var th = el.querySelector('.c08-thread'), n = v.chat.messages.length, grew = el.__n !== n;
        th.innerHTML = ui.chatThread(v); el.__n = n;
        if (grew || !same) th.scrollTop = th.scrollHeight;
      } else {
        var st = same ? el.scrollTop : 0;
        el.innerHTML = bodyHtml(kind, v, mode);
        el.scrollTop = st;
      }
      el.__k = tag;
    }

    /* ---------- panes ---------- */
    function paneHead(p) {
      var k = KMAP[p.kind], K = k.key.toUpperCase();
      return '<span class="c08-key" aria-hidden="true">' + K + '</span><h2>' + esc(k.label) + '</h2><span class="c08-latched">latched</span><span class="sp"></span>' +
        (panes.length === 2 ? '<button type="button" class="c08-hb" data-c08="swap" data-kind="' + p.kind + '" aria-label="Swap the two panes" title="Swap places"><svg class="rf-ic" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M8 20V5M4 9l4-4 4 4M16 4v15M12 15l4 4 4-4"/></svg></button>' : '') +
        '<button type="button" class="c08-hb" data-c08="close" data-kind="' + p.kind + '" aria-label="Close ' + esc(k.label) + '" title="Close (Esc closes the newest)">' + icon('x', 15) + '</button>';
    }
    function setFlex() {
      panes.forEach(function (p, i) { pe[p.el].style.flex = panes.length === 2 ? (i === 0 ? ratio : 1 - ratio) + ' 1 0' : '1 1 0'; });
      divider.setAttribute('aria-valuenow', String(Math.round(ratio * 100)));
    }
    function applyLayout() {
      work.setAttribute('data-n', String(panes.length));
      pe.forEach(function (el) { el.setAttribute('data-empty', ''); el.style.order = '2'; el.style.flex = '0 0 0'; });
      panes.forEach(function (p, i) { var el = pe[p.el]; el.removeAttribute('data-empty'); el.style.order = i === 0 ? '0' : '2'; });
      setFlex();
      divider.setAttribute('aria-hidden', String(panes.length < 2)); divider.tabIndex = panes.length === 2 ? 0 : -1;
      ctx.after(340, function () {
        pe.forEach(function (el) { if (el.hasAttribute('data-empty')) { var b = el.querySelector('.c08-pane-b'); b.innerHTML = ''; b.__k = null; el.querySelector('.c08-pane-h').innerHTML = ''; } });
      });
    }
    function syncPanes(v) {
      applyLayout();
      panes.forEach(function (p) {
        var el = pe[p.el];
        el.querySelector('.c08-pane-h').innerHTML = paneHead(p);
        fillBody(el.querySelector('.c08-pane-b'), p.kind, v || ctx.view(), 'pane');
      });
      KINDS.forEach(function (k) { chipEls[k.id].setAttribute('aria-pressed', String(paneIndex(k.id) >= 0)); });
    }
    function latch(kind, opts) {
      opts = opts || {};
      var i = paneIndex(kind);
      if (i >= 0) { if (opts.toggle === false) { ctx.toast(KMAP[kind].label + ' is already latched.'); return; } closePane(i); return; }
      stamp++;
      if (panes.length < 2) {
        var used = panes.length ? panes[0].el : -1;
        panes.push({ kind: kind, stamp: stamp, el: used === 0 ? 1 : 0 });
      } else {
        var k = panes[0].stamp < panes[1].stamp ? 0 : 1, old = panes[k];
        panes[k] = { kind: kind, stamp: stamp, el: old.el };
        ctx.toast('Latched ' + KMAP[kind].label + '. Only two panes fit, so ' + KMAP[old.kind].label + ' was closed.');
      }
      syncPanes(ctx.view());
    }
    function closePane(i, focusChip) {
      var p = panes[i]; if (!p) return;
      panes.splice(i, 1);
      if (panes.length === 1) ratio = 0.5;
      syncPanes(ctx.view());
      if (focusChip !== false && !ctx.static) { try { chipEls[p.kind].focus({ preventScroll: true }); } catch (e) { /* ignore */ } }
    }
    function swapPanes() {
      if (panes.length < 2) return;
      panes.reverse(); ratio = 1 - ratio; syncPanes(ctx.view());
    }

    /* ---------- peeking ---------- */
    function fillSheet(v) {
      if (!peek) return;
      var k = KMAP[peek.kind], K = k.key.toUpperCase();
      sheetH.innerHTML = icon('eye', 17) + '<b>' + esc(k.label) + '</b><span class="c08-sheet-tag">Peek</span><span class="c08-sheet-hint">' +
        (peek.source === 'key' ? 'Release ' + K + ' to close. Shift+' + K + ' keeps it open.' : 'Release to close. Press Shift to keep it open, or click the chip once to latch it.') + '</span>';
      fillBody(sheetB, peek.kind, v || ctx.view(), 'peek');
    }
    function startPeek(kind, source) {
      peek = { kind: kind, source: source };
      fillSheet(ctx.view());
      scrim.setAttribute('data-open', ''); scrim.setAttribute('aria-hidden', 'false'); sheetB.scrollTop = 0;
      KINDS.forEach(function (k) { if (k.id === kind) chipEls[k.id].setAttribute('data-peek', ''); else chipEls[k.id].removeAttribute('data-peek'); });
    }
    function endPeek() {
      if (!peek) return;
      peek = null;
      scrim.removeAttribute('data-open'); scrim.setAttribute('aria-hidden', 'true');
      KINDS.forEach(function (k) { chipEls[k.id].removeAttribute('data-peek'); });
      ctx.after(220, function () { if (!peek) { sheetB.innerHTML = ''; sheetB.__k = null; sheetH.innerHTML = ''; } });
    }
    function clearHolds() {
      if (press) { clearTimeout(press.timer); press.cancelled = true; press.chip.removeAttribute('data-down'); }
      if (kheld) { clearTimeout(kheld.timer); kheld = null; }
    }

    /* pointer: a short press latches (up to TAP_MAX), a longer hold peeks and release closes */
    bar.addEventListener('pointerdown', function (e) {
      var chip = e.target.closest ? e.target.closest('.c08-chip') : null;
      if (!chip || (e.button !== undefined && e.button !== 0)) return;
      clearHolds(); if (peek) endPeek();
      var kind = chip.getAttribute('data-kind');
      var p = press = { chip: chip, kind: kind, fired: false, cancelled: false, timer: 0, t0: Date.now() };
      try { chip.setPointerCapture(e.pointerId); } catch (er) { /* synthetic events */ }
      chip.setAttribute('data-down', '');
      p.timer = setTimeout(function () { if (press !== p || p.cancelled) return; p.fired = true; startPeek(kind, 'pointer'); }, HOLD);
    });
    function pointerUp(e) {
      var p = press; if (!p) return;
      clearTimeout(p.timer); press = null; p.chip.removeAttribute('data-down');
      if (p.cancelled) return;
      var r = p.chip.getBoundingClientRect();
      var inside = e.type === 'pointerup' && e.clientX >= r.left && e.clientX <= r.right && e.clientY >= r.top && e.clientY <= r.bottom;
      if (p.fired) { endPeek(); if (inside && Date.now() - p.t0 < TAP_MAX) latch(p.kind); return; }   // a slow click: the sheet had begun to show, so close it and latch
      if (inside) latch(p.kind);
    }
    bar.addEventListener('pointerup', pointerUp); bar.addEventListener('pointercancel', pointerUp);
    bar.addEventListener('click', function (e) {   // keyboard activation of a focused chip (Enter or Space) latches
      var chip = e.target.closest ? e.target.closest('.c08-chip') : null;
      if (chip && e.detail === 0) latch(chip.getAttribute('data-kind'));
    });

    /* keyboard: hold a letter to peek, tap or Shift+letter to latch, Esc to go back */
    ctx.onKey(function (e) {
      var t = e.target;
      if (t && /^(input|textarea|select)$/i.test(t.tagName)) { if (e.key === 'Escape') ctx.focus(); return; }   // Esc leaves the field; a second Esc closes the newest latch
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      if (e.key === 'Escape') {
        if (peek || press || kheld) { clearHolds(); endPeek(); return; }
        if (panes.length) { var n = panes[0].stamp > (panes[1] ? panes[1].stamp : -1) ? 0 : 1; closePane(n); }
        return;
      }
      if (e.key === 'Shift') { if (peek) { var kk = peek.kind; clearHolds(); endPeek(); latch(kk, { toggle: false }); } return; }
      var kd = e.key && e.key.length === 1 ? BYKEY[e.key.toLowerCase()] : null;
      if (!kd) return;
      if (e.repeat) return;
      if (e.shiftKey) { clearHolds(); if (peek) endPeek(); latch(kd.id); return; }
      clearHolds(); if (peek) endPeek();
      var h = kheld = { key: kd.key, kind: kd.id, fired: false, timer: 0, t0: Date.now() };
      h.timer = setTimeout(function () { if (kheld !== h) return; h.fired = true; startPeek(kd.id, 'key'); }, HOLD);
    });
    function onKeyUp(e) {
      var h = kheld; if (!h || !e.key || e.key.toLowerCase() !== h.key) return;
      clearTimeout(h.timer); kheld = null;
      if (h.fired) { endPeek(); if (Date.now() - h.t0 < TAP_MAX) latch(h.kind); } else latch(h.kind);   // same grace as a click
    }
    shell.addEventListener('keyup', onKeyUp);
    function onFocusOut(e) { if (!e.relatedTarget && (kheld || peek)) { clearHolds(); endPeek(); } }
    shell.addEventListener('focusout', onFocusOut);
    ctx.onDispose(function () { shell.removeEventListener('keyup', onKeyUp); shell.removeEventListener('focusout', onFocusOut); clearHolds(); });

    /* in-body buttons: swap, close, cross-links */
    root.addEventListener('click', function (e) {
      var t = e.target.closest ? e.target.closest('[data-c08],[data-c08-open]') : null;
      if (!t) return;
      if (t.hasAttribute('data-c08-open')) { latch(t.getAttribute('data-c08-open'), { toggle: false }); if (peek) endPeek(); return; }
      var act = t.getAttribute('data-c08');
      if (act === 'swap') swapPanes(); else if (act === 'close') closePane(paneIndex(t.getAttribute('data-kind')));
    });

    /* divider: drag or arrow keys */
    var dragR0 = 0, dragH = 1;
    ctx.drag(divider, {
      start: function () { if (panes.length < 2) return false; dragR0 = ratio; dragH = Math.max(80, pe[0].offsetHeight + pe[1].offsetHeight); panesEl.classList.add('is-drag'); divider.classList.add('is-drag'); },
      move: function (m) { ratio = Math.max(0.18, Math.min(0.82, dragR0 + m.dy / dragH)); setFlex(); },
      end: function () { panesEl.classList.remove('is-drag'); divider.classList.remove('is-drag'); }
    });
    divider.addEventListener('keydown', function (e) {
      if (panes.length < 2 || (e.key !== 'ArrowUp' && e.key !== 'ArrowDown')) return;
      ratio = Math.max(0.18, Math.min(0.82, ratio + (e.key === 'ArrowUp' ? -0.05 : 0.05))); setFlex(); e.preventDefault(); e.stopPropagation();
    });

    /* ---------- render ---------- */
    function fkey(el) {
      if (!el || !el.getAttribute) return '';
      return ['data-act', 'data-decision', 'data-option', 'data-skill', 'data-model', 'data-c08', 'data-c08-open', 'data-kind'].map(function (a) { return el.getAttribute(a) || ''; }).join('|');
    }
    function render(v) {
      var sr = root.getRootNode(), a = sr.activeElement;
      var fk = (a && root.contains(a) && !a.closest('.c08-bar') && a.tagName === 'BUTTON') ? fkey(a) : null;
      head.innerHTML = headHtml(v);
      var st = main.scrollTop;
      mainIn.className = 'c08-main-in' + (v.decision.blocking ? ' dec-first' : '');
      mainIn.innerHTML = '<div class="c08-col">' + runHtml(v) + briefHtml(v) + '</div><div class="c08-col">' + decisionHtml(v) + queueHtml(v) + '</div>';
      main.scrollTop = st;
      KINDS.forEach(function (k) { chipEls[k.id].querySelector('small').textContent = chipFact(k.id, v); });
      syncPanes(v);
      if (peek) fillSheet(v);
      if (fk && !ctx.static) {
        var cur = sr.activeElement;
        if (!cur || !root.contains(cur)) {
          var found = null; [].some.call(root.querySelectorAll('button'), function (b) { if (!b.closest('.c08-bar') && fkey(b) === fk && b.offsetParent !== null) { found = b; return true; } return false; });
          if (found) { try { found.focus({ preventScroll: true }); } catch (e) { /* ignore */ } } else ctx.focus();
        }
      }
    }

    if (ctx.static) {   // thumbnails show the idea: two latched panes. The live preview starts calm with nothing latched.
      panes = [{ kind: 'evidence', stamp: 1, el: 0 }, { kind: 'diff', stamp: 2, el: 1 }]; stamp = 2; ratio = 0.5;
    }
    ctx.subscribe(render);
  }
});
