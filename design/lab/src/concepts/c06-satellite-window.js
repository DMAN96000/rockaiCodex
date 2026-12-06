/* c06 Satellite Window. Family 2, Pop-out workspaces.
   Rule: the main window is for watching and deciding (run, decision, a compact evidence strip). The evidence viewer can leave as a
   satellite: a real second browser window, live-linked to the same store. While it is away the main window shows a placeholder and the
   run timeline grows into the room. Way back: Dock back, closing the window, Esc in the in-app window, or E / P. D jumps to the decision. If the browser blocks the window, the kernel
   provides a labelled in-app floating window and everything below works the same. */
RF.register({
  id: 'c06', n: 6, family: 'popout', name: 'Satellite Window',
  oneLine: 'Evidence pops out into a real second window that stays live-linked, and the run timeline grows into the room it leaves.',
  howItWorks: 'The main window is for watching and deciding: the run on the left, a compact evidence strip in the middle, the decision on the right. Pop out sends the full evidence viewer (files, side-by-side diff, checks, proof, review, before and after) to a second browser window. Both windows read the same store, so a scenario switch, a file you select or an answer you give shows up in both.',
  tryThis: ['Press Pop out on the evidence strip. A real second window opens and this one swaps the strip for an orbit placeholder while the run timeline grows.', 'In the Evidence window pick another file with J and K. The main window says which file you are viewing.', 'Answer the decision here and read the footer of the Evidence window. Then press Dock back, or close that window, to get the compact strip back.', 'Press E for the in-app drawer, a compact view of checks and diff that needs no second window.'],
  bestFor: 'Reading a big diff on one screen while watching the run and the decision on another.',
  tradeoff: 'It leans on a second window, so a blocked pop-up or a single small screen falls back to a floating panel that covers part of the run.',
  visual: 'Calm mission control: soft white, indigo accent, slate text, Charter for the big numbers and orbit lines behind the placeholder.',
  accent: '#4a3fd1',
  popout: true,
  modules: {
    chat: 'A small tab in the bottom bar. Closed by default; it opens upward into a 360 by 380 thread (or press C).',
    model: 'Chip at the right of the top bar, with the reviewer beside it. Opens the shared model picker.',
    skills: 'A slim bar under the header: applied skills as solid chips, available ones dashed. Click a chip for its description.',
    project: 'A collapsible brief card above the run. It opens into goal, constraints, done criteria, notes and files (or press B).',
    run: 'The left column: clock, step track, recorded events and the older run. It grows to full steps and events while evidence is popped out.',
    evidence: 'A compact strip in the middle, an in-app drawer (E), and the full viewer in the Evidence window (Pop out or P).',
    decisions: 'The right column: the decision that needs you, its options, and the two other questions in the queue. Press D to jump to it.'
  },
  css: `
.rf-root { --rf-bg: #f5f6fa; --rf-surface: #ffffff; --rf-wash: #eef0f8; --rf-wash2: #e2e5f3; --rf-fg: #1e2233; --rf-muted: #565d76; --rf-line: #d7dbeb; --rf-accent: #4a3fd1; --rf-on-accent: #fff; --rf-focus: #4a3fd1;
  --rf-ok: #1b7549; --rf-warn: #8c5200; --rf-bad: #b0372d; --rf-live: #3552d6; --rf-add: #e1f3e7; --rf-del: #fbe4e0; --rf-warn-bg: #fff0c9; --rf-warn-fg: #5a3d00;
  --rf-font: "Segoe UI", "Avenir Next", Inter, system-ui, sans-serif; --c06-serif: Charter, "Bitstream Charter", "Sitka Text", Cambria, Georgia, serif; --c06-sat: #eceef7; --c06-ind: #4a3fd1; --c06-ind-w: #efeefc; }
.rf-root.rf-popout-real { --rf-bg: var(--c06-sat); --rf-wash: #e3e6f5; }
.rf-popbar { background: #2b2575; } .rf-popbar-tag { background: #dcd9ff; color: #211a85; }
.c06-frame { position: absolute; inset: 0; display: grid; grid-template-rows: 48px auto minmax(0, 1fr) 40px; background: var(--rf-bg); --decw: 390px; --evw: 430px; --evwp: 250px; }
.c06-frame button:not(:disabled) { cursor: pointer; }
.c06-head { display: flex; align-items: center; gap: 16px; padding: 0 16px; background: #fff; border-bottom: 1px solid var(--rf-line); }
.c06-brand { display: flex; align-items: center; gap: 9px; font-weight: 700; font-size: 16px; letter-spacing: -.01em; color: var(--rf-fg); } .c06-brand svg { color: var(--c06-ind); }
.c06-crumb { display: flex; align-items: center; gap: 10px; padding-left: 16px; border-left: 1px solid var(--rf-line); font-size: 13px; color: var(--rf-muted); min-width: 0; white-space: nowrap; } .c06-crumb b { color: var(--rf-fg); font-size: 14px; }
.c06-code { font-family: var(--rf-mono); font-size: 12px; padding: 1px 7px; border-radius: 5px; background: var(--rf-wash); color: var(--rf-fg); overflow: hidden; text-overflow: ellipsis; }
.c06-models { margin-left: auto; display: flex; align-items: center; gap: 10px; font-size: 13px; color: var(--rf-muted); white-space: nowrap; }
.c06-head .rf-model { border-radius: 999px; padding: 4px 13px; background: var(--c06-ind-w); border-color: #cfcbf6; } .c06-head .rf-model-n { color: #2d2594; } .c06-head .rf-model-r, .c06-head .c06-rev .rf-model-r { font-size: 12px; }
.c06-rev { display: inline-flex; align-items: center; gap: 8px; padding: 4px 13px; border-radius: 999px; border: 1px solid #c3c6dd; background: #fff; font-size: 13px; white-space: nowrap; } .c06-rev:hover { border-color: var(--c06-ind); } .c06-rev .rf-model-n { color: var(--rf-fg); font-weight: 650; }
.c06-next { font-size: 12px; padding: 2px 8px; border-radius: 999px; background: var(--rf-warn-bg); color: var(--rf-warn-fg); }
.c06-skills { position: relative; z-index: 25; display: grid; grid-template-columns: 76px minmax(0, 1fr); grid-template-areas: "la ga" "lv gv"; gap: 6px 10px; padding: 7px 12px 10px; }
.c06-lbl { display: grid; align-content: start; font-size: 12px; font-weight: 700; line-height: 1.25; color: var(--rf-fg); padding-top: 4px; } .c06-lbl small { font-size: 12px; font-weight: 500; color: var(--rf-muted); } .c06-lbl.la { grid-area: la; } .c06-lbl.lv { grid-area: lv; }
.c06-skgrid { grid-area: ga; display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 6px; } .c06-skav { grid-area: gv; display: flex; flex-wrap: wrap; gap: 6px; }
.c06-skw { position: relative; display: flex; min-width: 0; }
.c06-sk { flex: 1; display: flex; align-items: flex-start; gap: 8px; min-width: 0; padding: 5px 10px 5px 6px; border: 1px solid #c3c6dd; border-radius: 10px; background: #fff; text-align: left; }
.c06-sk:hover { border-color: var(--c06-ind); background: var(--c06-ind-w); }
.c06-sk .rf-skill-mono { flex: none; width: 24px; height: 24px; margin-top: 1px; background: var(--c06-ind); color: #fff; font-size: 12px; }
.c06-skt { display: grid; min-width: 0; line-height: 1.3; } .c06-skt b { font-size: 13px; font-weight: 650; color: var(--rf-fg); } .c06-skt span { font-size: 12px; color: var(--rf-muted); }
.c06-sk.is-available { align-items: center; padding: 3px 11px 3px 4px; border: 1px dashed #98a0c2; background: transparent; }
.c06-sk.is-available:hover { background: var(--c06-ind-w); } .c06-sk.is-available .rf-skill-mono { background: transparent; color: #4a4f6b; box-shadow: inset 0 0 0 1.5px #98a0c2; }
.c06-sk.is-available .c06-skt { display: flex; align-items: baseline; gap: 4px 9px; flex-wrap: wrap; }
.c06-sk.is-available .c06-skt b { font-weight: 600; } .c06-sk.is-queued { border-style: solid; border-color: var(--c06-ind); }
.c06-tip { position: absolute; z-index: 60; top: calc(100% + 6px); left: 0; width: 300px; padding: 9px 12px; border-radius: 10px; background: #1e2233; color: #fff; font-size: 12.5px; line-height: 1.4; box-shadow: 0 12px 30px rgba(30, 34, 51, .3); pointer-events: none; visibility: hidden; opacity: 0; transition: opacity .15s .3s, visibility 0s .45s; }
.c06-tip i { display: block; font-style: normal; font-weight: 700; color: #c9c5ff; margin-bottom: 2px; }
.c06-sk:hover + .c06-tip, .c06-sk:focus-visible + .c06-tip { visibility: visible; opacity: 1; transition-delay: .3s, .3s; }
.c06-skills.tip-off .c06-tip { display: none; } .c06-skgrid .c06-skw:nth-child(n + 4) .c06-tip, .c06-skav .c06-skw:last-child .c06-tip { left: auto; right: 0; }
.c06-body { position: relative; display: grid; grid-template-columns: 1fr var(--evw) var(--decw); gap: 12px; padding: 0 12px 12px; min-height: 0; transition: grid-template-columns .5s cubic-bezier(.3, .8, .2, 1); }
.c06-frame[data-popped="1"] .c06-body { grid-template-columns: 1fr var(--evwp) var(--decw); }
.c06-body > section, .c06-body > aside { min-width: 0; min-height: 0; position: relative; background: #fff; border: 1px solid var(--rf-line); border-radius: 12px; overflow: hidden; display: flex; flex-direction: column; }
.c06-phead { flex: none; display: flex; align-items: center; gap: 10px; padding: 0 14px; height: 50px; border-bottom: 1px solid var(--rf-line); }
.c06-phead h2 { display: flex; align-items: center; gap: 8px; font-size: 14px; font-weight: 700; flex: 1; color: var(--rf-fg); } .c06-phead h2 svg { color: var(--c06-ind); }
.c06-btn { display: inline-flex; align-items: center; gap: 6px; padding: 6px 12px; border-radius: 8px; border: 1px solid #c3c6dd; background: #fff; font-size: 13px; font-weight: 600; color: var(--rf-fg); white-space: nowrap; } .c06-btn:hover { border-color: var(--c06-ind); color: var(--c06-ind); }
.c06-btn.primary { background: var(--c06-ind); border-color: var(--c06-ind); color: #fff; } .c06-btn.primary:hover { background: #3b31b8; color: #fff; }
.c06-pill { display: inline-block; padding: 1px 9px; border-radius: 999px; font-size: 12px; font-weight: 600; white-space: nowrap; background: #e6e8f2; color: #444b62; }
.c06-pill.t-ok { background: #dcf1e5; color: #14603c; } .c06-pill.t-warn { background: var(--rf-warn-bg); color: var(--rf-warn-fg); } .c06-pill.t-bad { background: #fbe0db; color: #8e2a21; } .c06-pill.t-live { background: #e1e6ff; color: #2a3fb0; }
/* run column */
.c06-run { container: c06run / size; }
.c06-brief-h { flex: none; display: grid; grid-template-columns: auto minmax(0, 1fr) auto; gap: 0 11px; align-items: center; width: 100%; padding: 9px 12px 9px 14px; border-bottom: 1px solid var(--rf-line); background: #fafaff; text-align: left; } .c06-brief-h:hover, .c06-brief-h[aria-expanded="true"] { background: var(--c06-ind-w); }
.c06-brief-h > svg { color: var(--c06-ind); } .c06-bt { min-width: 0; display: grid; gap: 1px; line-height: 1.35; } .c06-bt b { font-size: 13.5px; } .c06-bq { font-size: 12.5px; color: #2f354d; } .c06-bc { font-size: 12px; color: var(--rf-muted); }
.c06-bo { display: inline-flex; align-items: center; gap: 5px; padding: 5px 9px 5px 11px; border: 1px solid #b9b5ee; border-radius: 8px; background: #fff; font-size: 13px; font-weight: 600; color: #3b31b8; white-space: nowrap; } .c06-brief-h:hover .c06-bo { border-color: var(--c06-ind); }
.c06-sheet { position: absolute; z-index: 6; left: 12px; right: calc(var(--decw) + 24px); top: var(--c06-top, 70px); max-height: calc(100% - var(--c06-top, 70px) - 12px); overflow: auto; padding: 14px 18px 16px; background: #fff; border: 1px solid #b9bcd6; border-top: 0; border-radius: 0 0 12px 12px; box-shadow: 0 16px 30px rgba(30, 34, 51, .18); font-size: 13px; container: c06sheet / inline-size; }
.c06-sheet[hidden] { display: none; } .c06-sheet:focus-visible { outline-offset: -3px; } .c06-sheet-in { display: grid; gap: 0 30px; align-content: start; } .c06-sheet-in > div { min-width: 0; }
@container c06sheet (min-width: 640px) { .c06-sheet-in { grid-template-columns: minmax(0, 1fr) minmax(0, 1.1fr); } }
.c06-sheet h3 { font-size: 12.5px; color: var(--c06-ind); margin: 12px 0 4px; font-weight: 700; } .c06-sheet h3:first-child { margin-top: 0; } .c06-sheet ul { list-style: disc; padding-left: 18px; } .c06-sheet li { margin: 2px 0; } .c06-sheet p { margin: 0; }
.c06-note { display: grid; grid-template-columns: 82px 1fr; gap: 8px; padding: 3px 0; } .c06-kind { font-size: 12px; font-weight: 700; padding: 0 7px; border-radius: 4px; background: var(--rf-wash2); height: 19px; line-height: 19px; text-align: center; } .c06-kind.fact { background: #dcf1e5; color: #14603c; } .c06-kind.hypothesis { background: var(--rf-warn-bg); color: var(--rf-warn-fg); } .c06-kind.rejected { background: #fbe0db; color: #8e2a21; }
.c06-sheet .c06-fl { display: flex; justify-content: space-between; gap: 10px; padding: 1px 0; font-size: 12.5px; } .c06-sheet .c06-fl code { overflow-wrap: anywhere; } .c06-sheet .muted { color: var(--rf-muted); }
.c06-runscroll { flex: 1; min-height: 0; overflow: auto; padding: 14px 18px 16px; }
.c06-rs { display: grid; grid-template-columns: minmax(0, 1fr); grid-template-areas: "hero" "log" "older"; gap: 16px; align-content: start; }
/* docked: the event log takes the room that is left and shows as many whole events as fit; Show all opens the full scrolling list */
.c06-frame[data-popped="0"] .c06-runscroll:not(.is-all) { overflow: hidden; display: flex; flex-direction: column; } .c06-frame[data-popped="0"] .c06-runscroll:not(.is-all) .c06-rs { flex: 1; min-height: 0; display: flex; flex-direction: column; gap: var(--c06-gap, 14px); }
.c06-frame[data-popped="0"] .c06-runscroll:not(.is-all) .c06-rs > * { flex: none; } .c06-frame[data-popped="0"] .c06-runscroll:not(.is-all) .c06-rs > .c06-log { flex: 1 1 0; min-height: 26px; overflow: hidden; } .c06-evs li[hidden] { display: none; }
.c06-lcol { display: contents; } .c06-hero { grid-area: hero; container: c06hero / inline-size; } .c06-steps { grid-area: steps; display: none; } .c06-log { grid-area: log; min-width: 0; } .c06-older { grid-area: older; }
.c06-hero-top { display: flex; justify-content: space-between; gap: 16px; align-items: flex-start; } .c06-hl { min-width: 0; }
.c06-runid { font-size: 12.5px; color: var(--rf-muted); font-weight: 600; } .c06-rt { font-size: 19px; line-height: 1.25; font-weight: 700; letter-spacing: -.01em; margin: 2px 0 0; max-width: 22ch; }
.c06-hmeta { display: flex; align-items: center; flex-wrap: wrap; gap: 2px 12px; margin-top: 8px; font-size: 13.5px; } .c06-calls { margin-left: auto; font-size: 12.5px; color: var(--rf-muted); }
.c06-clock { text-align: right; flex: none; display: grid; justify-items: end; } .c06-clock-l { font-size: 12px; color: var(--rf-muted); font-weight: 600; }
.c06-clock-n { font-family: var(--c06-serif); font-weight: 700; font-size: 50px; line-height: 1; letter-spacing: -.02em; font-variant-numeric: tabular-nums; color: var(--rf-fg); } .c06-clock-s { font-size: 12px; color: var(--rf-muted); margin-top: 3px; }
.c06-sent { margin: 10px 0 14px; font-size: 13.5px; color: #2f354d; max-width: 58ch; }
.c06-track { display: flex; margin: 0 0 4px; } .c06-track li { position: relative; flex: 1 1 auto; display: grid; justify-items: center; align-content: start; gap: 5px; padding: 0 5px; font-size: 12px; white-space: nowrap; color: var(--rf-muted); }
/* a slot is as wide as its label plus an equal share of the spare room, so neighbouring labels always keep a clear gap; each slot draws the half of the line on either side of its dot */
.c06-track li::before, .c06-track li::after { content: ""; position: absolute; top: 10px; width: 50%; height: 2px; background: var(--rf-line); } .c06-track li::before { left: 0; } .c06-track li::after { left: 50%; } .c06-track li:first-child::before, .c06-track li:last-child::after { display: none; }
.c06-track li.s-done::before, .c06-track li.s-current::before, .c06-track li.s-stopped::before, .c06-track li.s-done::after { background: var(--rf-ok); }
.c06-track i { position: relative; z-index: 1; width: 22px; height: 22px; border-radius: 50%; display: grid; place-items: center; background: #fff; border: 2px solid var(--rf-line); font-style: normal; font-size: 12px; font-weight: 700; }
.c06-track .s-done i { background: var(--rf-ok); border-color: var(--rf-ok); color: #fff; } .c06-track .s-current i { border-color: var(--rf-live); color: var(--rf-live); box-shadow: 0 0 0 4px #dfe5ff; } .c06-track .s-current { color: var(--rf-fg); font-weight: 600; }
.c06-track .s-stopped i { background: var(--rf-bad); border-color: var(--rf-bad); color: #fff; } .c06-track .s-stopped { color: var(--rf-bad); font-weight: 600; } .c06-track .s-notreached i { border-style: dashed; }
@container c06run (max-width: 500px) { .c06-rt { font-size: 17px; } .c06-clock-n { font-size: 40px; } }
.c06-last { margin: 10px 0 0; font-size: 12.5px; color: #2f354d; } .c06-last b { font-weight: 700; }
.c06-nums { display: grid; gap: 6px; margin-top: 12px; padding-top: 10px; border-top: 1px dashed var(--rf-line); font-size: 12.5px; color: var(--rf-muted); }
.c06-nums div { display: flex; flex-wrap: wrap; gap: 4px 16px; align-items: baseline; } .c06-nums b { color: var(--rf-fg); font-variant-numeric: tabular-nums; } .c06-nums .rf-na { font-size: 12px; line-height: 1.4; } .c06-nums .why { display: block; line-height: 1.4; }
.c06-lh { display: flex; align-items: baseline; justify-content: space-between; gap: 8px; margin-bottom: 4px; font-size: 13px; } .c06-lh b { font-size: 13px; } .c06-lh span, .c06-lh button { font-size: 12px; color: var(--rf-muted); }
.c06-lh button { color: var(--c06-ind); font-weight: 600; text-decoration: underline; text-underline-offset: 2px; padding: 3px 4px; margin: -3px -4px; }
.c06-evs li span:last-child, .c06-sl b { overflow-wrap: anywhere; } .c06-evs li { display: grid; grid-template-columns: 46px 20px 1fr; gap: 8px; align-items: baseline; padding: 6px 0; border-top: 1px solid #e9ebf5; font-size: 13px; } .c06-evs time { font-variant-numeric: tabular-nums; color: var(--rf-muted); font-size: 12.5px; }
.c06-evs .n { display: inline-grid; place-items: center; width: 20px; height: 20px; border-radius: 50%; background: var(--rf-wash2); font-size: 12px; font-weight: 700; color: #3a4056; } .c06-evs li:first-child { font-weight: 600; }
.c06-sl li { display: grid; grid-template-columns: 24px 1fr; gap: 0 9px; padding: 6px 0; border-top: 1px solid #e9ebf5; font-size: 13px; } .c06-sl .n { width: 22px; height: 22px; border-radius: 50%; display: grid; place-items: center; font-size: 12px; font-weight: 700; border: 2px solid var(--rf-line); }
.c06-sl .s-done .n { background: var(--rf-ok); border-color: var(--rf-ok); color: #fff; } .c06-sl .s-current .n { border-color: var(--rf-live); color: var(--rf-live); box-shadow: 0 0 0 3px #dfe5ff; } .c06-sl .s-stopped .n { background: var(--rf-bad); border-color: var(--rf-bad); color: #fff; } .c06-sl .s-notreached .n { border-style: dashed; }
.c06-sl small { grid-column: 2; font-size: 12px; color: var(--rf-muted); } .c06-sl .s-pending b, .c06-sl .s-notreached b { color: var(--rf-muted); font-weight: 600; } .c06-sl b { font-weight: 650; }
.c06-wide-tag { display: none; margin-bottom: 8px; font-size: 12px; color: #3b31b8; background: var(--c06-ind-w); border-radius: 8px; padding: 6px 10px; }
.c06-frame[data-popped="1"] .c06-steps, .c06-frame[data-popped="1"] .c06-wide-tag { display: block; } .c06-frame[data-popped="1"] .c06-rs { grid-template-areas: "hero" "log" "steps" "older"; }
.c06-frame[data-popped="1"] .c06-evs li { display: grid !important; }
@container c06run (min-width: 660px) { .c06-frame[data-popped="1"] .c06-rs { grid-template-columns: minmax(0, 1fr) minmax(0, 1.15fr); grid-template-areas: "lcol log" "lcol older"; grid-template-rows: minmax(0, 1fr) auto; gap: 12px 30px; height: 100%; }
  .c06-frame[data-popped="1"] .c06-lcol { display: flex; flex-direction: column; gap: 16px; grid-area: lcol; overflow: auto; min-height: 0; padding-right: 6px; } .c06-frame[data-popped="1"] .c06-log { overflow: auto; min-height: 0; padding-right: 6px; } .c06-frame[data-popped="1"] .c06-runscroll { overflow: hidden; }
  .c06-frame[data-popped="1"] .c06-track { display: none; } .c06-frame[data-popped="1"] .c06-clock-s { max-width: 15ch; text-align: right; }
  .c06-frame[data-popped="1"] .c06-lcol, .c06-frame[data-popped="1"] .c06-log { padding-bottom: 36px; -webkit-mask-image: linear-gradient(#000 calc(100% - 36px), transparent); mask-image: linear-gradient(#000 calc(100% - 36px), transparent); } }
.c06-older { border: 1.5px dashed #b6bad3; border-radius: 10px; background: #fafaff; } .c06-older-h { display: flex; align-items: center; gap: 10px; width: 100%; padding: 10px 12px; text-align: left; } .c06-older-h:hover { background: var(--c06-ind-w); border-radius: 9px; }
.c06-older-h .t { flex: 1; min-width: 0; display: grid; font-size: 13px; line-height: 1.35; } .c06-older-h .t span { font-size: 12.5px; color: var(--rf-muted); }
.c06-older-b { padding: 2px 12px 12px; font-size: 12.5px; color: #2f354d; display: grid; gap: 6px; } .c06-older-b code { font-size: 12px; } .c06-od { border: 1px solid var(--rf-line); border-radius: 6px; overflow: hidden; background: #fff; font: 12px/1.5 var(--rf-mono); } .c06-od div { padding: 0 8px; white-space: pre-wrap; overflow-wrap: anywhere; } .c06-od .add { background: var(--rf-add); } .c06-od .del { background: var(--rf-del); }
/* evidence strip and the orbit placeholder */
.c06-evi { background: #fff; }
.c06-strip, .c06-ph { position: absolute; inset: 0; display: flex; flex-direction: column; transition: opacity .3s .1s, visibility 0s; }
.c06-frame[data-popped="1"] .c06-strip { opacity: 0; visibility: hidden; transition: opacity .15s, visibility 0s .15s; pointer-events: none; }
.c06-ph { opacity: 0; visibility: hidden; transition: opacity .15s, visibility 0s .15s; background: var(--c06-ind-w); border-radius: 11px; } .c06-frame[data-popped="1"] .c06-ph { opacity: 1; visibility: visible; transition: opacity .35s .2s, visibility 0s; }
.c06-orbits { position: absolute; inset: 0; width: 100%; height: 100%; color: var(--c06-ind); pointer-events: none; }
.c06-phin { position: relative; z-index: 1; flex: 1; min-height: 0; overflow: auto; display: flex; flex-direction: column; gap: 10px; padding: 18px 16px; }
.c06-ph-tag { display: inline-flex; align-items: center; gap: 7px; align-self: flex-start; padding: 3px 10px; border-radius: 999px; background: #fff; border: 1px solid #cfcbf6; font-size: 12px; font-weight: 600; color: #2d2594; } .c06-ph-tag .rf-dot { margin: 0; background: #1b7549; }
.c06-phin h3 { font-size: 19px; line-height: 1.22; font-weight: 700; letter-spacing: -.01em; color: #211a85; margin-top: 4px; }
.c06-ph-view { font-size: 13px; color: #2f354d; padding: 8px 10px; border-radius: 8px; background: rgba(255, 255, 255, .78); border: 1px solid #d9d6f8; } .c06-ph-view b { font-family: var(--rf-mono); font-size: 12px; word-break: break-all; }
.c06-ph-sub { font-size: 12.5px; color: #3c4260; }
.c06-ph-btns { display: grid; gap: 7px; }
.c06-ph-tele { display: grid; gap: 6px; margin-top: 4px; padding-top: 10px; border-top: 1px solid #d3d0f5; font-size: 12.5px; } .c06-ph-tele div { display: grid; gap: 1px; } .c06-ph-tele dt { color: #4a4f6b; font-size: 12px; font-weight: 600; } .c06-ph-tele dd { margin: 0; color: #1e2233; }
.c06-ph-mode { margin-top: auto; font-size: 12px; color: #3c4260; }
.c06-pbody { flex: 1; min-height: 0; overflow: auto; padding: 12px 14px 14px; display: flex; flex-direction: column; gap: 11px; } .c06-pbody > * { flex: none; }
.c06-acts { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
.c06-act { display: flex; align-items: center; gap: 9px; min-width: 0; padding: 8px 10px; border: 1.5px solid #b9b5ee; border-radius: 10px; background: #fff; text-align: left; color: var(--rf-fg); } .c06-act:hover { border-color: var(--c06-ind); background: var(--c06-ind-w); }
.c06-act > svg { flex: none; color: var(--c06-ind); } .c06-act-t { display: grid; min-width: 0; line-height: 1.3; } .c06-act-t b { font-size: 13.5px; } .c06-act-t span { font-size: 12px; color: var(--rf-muted); }
.c06-act.primary { background: var(--c06-ind); border-color: var(--c06-ind); color: #fff; } .c06-act.primary:hover { background: #3b31b8; } .c06-act.primary > svg { color: #fff; } .c06-act.primary .c06-act-t span { color: #e4e1ff; }
.c06-verdict { padding: 8px 12px; border-radius: 9px; font-size: 13px; line-height: 1.35; font-weight: 600; background: var(--rf-wash); border-left: 4px solid #8a90ab; } .c06-verdict.t-ok { background: #e6f5ec; border-color: var(--rf-ok); color: #134f33; } .c06-verdict.t-live { background: #e8ecff; border-color: var(--rf-live); color: #222f87; } .c06-verdict.t-bad { background: #fbe9e5; border-color: var(--rf-bad); color: #7d2119; }
.c06-ev h3 { display: flex; align-items: center; gap: 8px; font-size: 12.5px; font-weight: 700; color: var(--rf-muted); margin-bottom: 3px; } .c06-ev h3 .c06-pill { margin-left: auto; }
.c06-big { font-family: var(--c06-serif); font-size: 34px; line-height: 1.1; font-weight: 700; letter-spacing: -.02em; color: var(--rf-fg); } .c06-big.off { font-family: var(--rf-font); font-size: 20px; font-weight: 600; color: var(--rf-muted); letter-spacing: 0; }
.c06-ev p { font-size: 13px; color: #2f354d; margin-top: 2px; } .c06-ev p.m { color: var(--rf-muted); font-size: 12.5px; }
.c06-frow { display: grid; grid-template-columns: 20px minmax(0, 1fr) auto; gap: 8px; align-items: center; width: 100%; padding: 5px 8px; border-radius: 7px; font-size: 12.5px; text-align: left; } .c06-frow:hover { background: var(--rf-wash); }
.c06-evi .c06-frow:not(.planned), .c06-tray-b .c06-frow:not(.planned) { grid-template-columns: 20px minmax(0, 1fr) auto 14px; border: 1px solid #e0e3f2; } .c06-evi .c06-frow:not(.planned):hover, .c06-tray-b .c06-frow:not(.planned):hover { border-color: var(--c06-ind); background: var(--c06-ind-w); } .c06-evi .c06-frow > svg, .c06-tray-b .c06-frow > svg { color: #6a6f8c; } .c06-evs-d { display: grid; gap: 4px; } .c06-evs-d > [hidden], .c06-evs li[hidden] { display: none !important; } .c06-frow.is-sel { background: var(--c06-ind-w); box-shadow: inset 2px 0 0 var(--c06-ind); }
.c06-frow code { overflow-wrap: anywhere; font-size: 12px; } .c06-frow.planned { color: var(--rf-muted); cursor: default; border: 1px dashed var(--rf-line); margin-top: 2px; } .c06-frow.planned:hover { background: none; }
.c06-fs { display: grid; place-items: center; width: 20px; height: 20px; border-radius: 4px; font-size: 12px; font-weight: 700; background: var(--rf-wash2); color: #3a4056; } .c06-fs.A { background: #dcf1e5; color: #14603c; } .c06-fs.P { background: transparent; border: 1px dashed #9aa0bc; }
.c06-fnum { font-family: var(--rf-mono); font-size: 12px; white-space: nowrap; } .c06-fnum .a { color: var(--rf-ok); font-weight: 600; margin-right: 6px; } .c06-fnum .d { color: var(--rf-bad); font-weight: 600; } .c06-tagu { font-size: 12px; padding: 0 6px; border-radius: 4px; background: var(--rf-warn-bg); color: var(--rf-warn-fg); } .c06-frow > .c06-tagu { grid-column: 2 / -1; justify-self: start; margin-top: -1px; }
.c06-planned { padding: 6px 9px; border: 1px dashed #aab0cc; border-radius: 7px; font-size: 12.5px; color: var(--rf-muted); line-height: 1.4; } .c06-planned code { font-size: 12px; color: var(--rf-fg); overflow-wrap: anywhere; }
.c06-more { margin-top: 5px; font-size: 12.5px; font-weight: 600; color: #3b31b8; text-decoration: underline; text-underline-offset: 2px; text-align: left; } .c06-more[hidden] { display: none; }
.c06-hint { margin: -1px 0 5px; font-size: 12px; color: var(--rf-muted); }
/* decision */
.c06-dec { background: #fff; } .c06-dband { flex: none; display: flex; align-items: center; gap: 9px; padding: 0 16px; height: 50px; background: var(--c06-ind); color: #fff; font-weight: 700; font-size: 14px; } .c06-dband .r { margin-left: auto; font-size: 12px; font-weight: 600; padding: 2px 9px; border-radius: 999px; background: rgba(20, 14, 90, .34); }
.c06-dband.soon { background: #5b52d6; } .c06-dband.done { background: var(--rf-ok); }
.c06-dscroll { flex: 1; min-height: 0; overflow: auto; padding: 16px 16px 16px; }
.c06-q { font-size: 20px; line-height: 1.27; font-weight: 700; letter-spacing: -.012em; color: var(--rf-fg); } .c06-why { margin: 8px 0 4px; font-size: 13px; color: #2f354d; }
.c06-dscroll .rf-options { gap: 5px; margin-top: 6px; } .c06-dscroll .rf-opt { padding: 9px 13px; border-radius: 10px; border-color: #c9ccdf; } .c06-dscroll .rf-opt:hover { border-color: var(--c06-ind); background: var(--c06-ind-w); } .c06-dscroll .rf-opt.is-chosen { background: var(--c06-ind); } .c06-dscroll .rf-opt.is-rec { border-color: #9d97ec; }
.c06-dscroll .rf-opt-l em { color: var(--c06-ind); font-weight: 600; font-size: 12px; } .c06-dscroll .rf-linkbtn { color: var(--c06-ind); }
.c06-dscroll .rf-checklist { gap: 4px; margin: 8px 0 10px; } .c06-dscroll .rf-checklist li { display: block; position: relative; padding-left: 22px; font-size: 13px; line-height: 1.4; } .c06-dscroll .rf-checklist li .rf-ic { position: absolute; left: 0; top: 3px; } .c06-dscroll .rf-checklist li b { margin-right: 6px; }
.c06-also { margin-top: 16px; padding-top: 10px; border-top: 1px solid var(--rf-line); } .c06-also h3 { font-size: 12.5px; color: var(--rf-muted); font-weight: 700; margin-bottom: 6px; }
.c06-also.is-tight > h3 { display: none; } .c06-also.is-tight .c06-also-h { display: flex; } .c06-also.is-tight:not(.is-open) .c06-aqs { display: none; } .c06-dscroll.is-compact .c06-why-cl { display: none; }
.c06-also-h { display: none; width: 100%; align-items: center; gap: 8px; padding: 4px 2px; font-size: 13px; font-weight: 700; text-align: left; color: var(--rf-fg); } .c06-also-h:hover { color: var(--c06-ind); } .c06-also-h .t { flex: 1; } .c06-also-h .s { font-size: 12px; font-weight: 500; color: var(--rf-muted); }
.c06-aq { padding: 8px 0; border-top: 1px solid #e9ebf5; font-size: 13px; } .c06-aq:first-of-type { border-top: 0; } .c06-aq b { font-weight: 650; display: block; line-height: 1.35; } .c06-aq p { font-size: 12.5px; color: var(--rf-muted); margin: 3px 0; }
.c06-chips { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 6px; } .c06-chip { padding: 3px 11px; border-radius: 999px; border: 1px solid #c3c6dd; font-size: 12.5px; background: #fff; } .c06-chip:hover { border-color: var(--c06-ind); color: var(--c06-ind); }
/* bottom bar, chat dock, tray */
.c06-dock { display: flex; align-items: center; gap: 16px; padding: 0 12px; background: #fff; border-top: 1px solid var(--rf-line); font-size: 12.5px; color: var(--rf-muted); }
.c06-chattab { display: inline-flex; align-items: center; gap: 7px; padding: 5px 12px; border-radius: 999px; border: 1px solid #c3c6dd; background: #fff; font-weight: 600; font-size: 13px; color: var(--rf-fg); } .c06-chattab:hover, .c06-chattab[aria-expanded="true"] { border-color: var(--c06-ind); color: var(--c06-ind); background: var(--c06-ind-w); }
.c06-chattab .cnt { min-width: 20px; height: 20px; padding: 0 6px; border-radius: 10px; background: var(--rf-wash2); font-size: 12px; display: inline-grid; place-items: center; color: #3a4056; }
.c06-wins { display: flex; gap: 14px; margin-left: 6px; } .c06-win { display: inline-flex; align-items: center; gap: 7px; } .c06-win i { width: 9px; height: 9px; border-radius: 50%; background: var(--rf-ok); } .c06-win.off i { background: transparent; border: 1.5px solid #8a90ab; } .c06-win.inapp i { background: var(--rf-warn); }
.c06-keys { margin-left: auto; display: flex; gap: 12px; white-space: nowrap; } kbd { font: 600 12px var(--rf-font); padding: 0 6px; border-radius: 4px; border: 1px solid #c3c6dd; background: #fff; color: var(--rf-fg); }
.c06-sim { white-space: nowrap; }
.c06-chat { position: absolute; left: 12px; bottom: 48px; z-index: 30; width: 360px; height: 380px; display: flex; flex-direction: column; background: #fff; border: 1px solid #b9bcd6; border-radius: 14px; box-shadow: 0 18px 44px rgba(30, 34, 51, .24); overflow: hidden; opacity: 0; visibility: hidden; transform: translateY(14px); transition: opacity .2s, transform .25s, visibility 0s .25s; }
.c06-chat.is-open { opacity: 1; visibility: visible; transform: none; transition: opacity .2s, transform .25s, visibility 0s; }
.c06-chat-h { flex: none; display: flex; align-items: center; gap: 8px; padding: 0 8px 0 14px; height: 42px; border-bottom: 1px solid var(--rf-line); background: #fafaff; } .c06-chat-h b { flex: 1; font-size: 13.5px; } .c06-x { display: grid; place-items: center; width: 28px; height: 28px; border-radius: 7px; } .c06-x:hover { background: var(--rf-wash2); }
.c06-chat-t { flex: 1; min-height: 0; overflow: auto; padding: 12px; } .c06-chat .rf-chatform { padding: 10px; border-top: 1px solid var(--rf-line); } .c06-chat .rf-sendbtn { background: var(--c06-ind); } .c06-chat .rf-msg.from-you p { background: var(--c06-ind); }
.c06-tray { position: absolute; z-index: 20; left: 12px; right: calc(var(--decw) + 24px); bottom: 12px; height: 60%; display: flex; flex-direction: column; background: #fff; border: 1px solid #b9bcd6; border-radius: 14px; box-shadow: 0 -14px 44px rgba(30, 34, 51, .22); overflow: hidden; transform: translateY(calc(100% + 20px)); visibility: hidden; transition: transform .32s cubic-bezier(.3, .8, .2, 1), visibility 0s .32s; }
.c06-tray.is-open { transform: none; visibility: visible; transition: transform .32s cubic-bezier(.3, .8, .2, 1), visibility 0s; }
.c06-tray-h { flex: none; display: flex; align-items: center; gap: 10px; padding: 0 8px 0 16px; height: 50px; border-bottom: 1px solid var(--rf-line); background: #fafaff; } .c06-tray-h h2 { flex: 1; font-size: 14px; display: flex; align-items: center; gap: 8px; } .c06-tray-h h2 span { font-weight: 400; color: var(--rf-muted); font-size: 12.5px; }
.c06-tray-b { flex: 1; min-height: 0; display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.2fr); } .c06-tray-b > div { min-width: 0; overflow: auto; padding: 14px 16px; } .c06-tray-b > div + div { border-left: 1px solid var(--rf-line); }
.c06-tray-b h3 { font-size: 12.5px; color: var(--rf-muted); margin: 0 0 6px; font-weight: 700; } .c06-tray-b .sm { font-size: 13px; margin-bottom: 8px; } .c06-tray-b .rf-diff { margin-top: 10px; }
/* satellite window */
.c06-sat { position: absolute; inset: 0; display: grid; grid-template-rows: auto auto minmax(0, 1fr) auto; background: var(--c06-sat); color: var(--rf-fg); container: c06sat / inline-size; }
.c06-sat-h { display: flex; align-items: center; gap: 12px; padding: 9px 16px; background: #fff; border-bottom: 1px solid #d3d7ea; min-width: 0; } .c06-sat-h h1 { font-size: 15px; font-weight: 700; display: flex; align-items: center; gap: 8px; white-space: nowrap; } .c06-sat-h h1 svg { color: var(--c06-ind); }
.c06-sat-h .rt { font-size: 13px; color: var(--rf-muted); flex: 1; min-width: 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; } .c06-sat-h .st { display: flex; align-items: center; gap: 12px; font-size: 13px; white-space: nowrap; }
.c06-sat-h .clk { font-family: var(--c06-serif); font-weight: 700; font-size: 20px; font-variant-numeric: tabular-nums; }
.c06-stabs { display: flex; gap: 2px; padding: 0 12px; background: #fff; border-bottom: 1px solid #d3d7ea; } .c06-stabs button { display: inline-flex; align-items: center; gap: 7px; padding: 10px 14px 9px; font-size: 13.5px; font-weight: 600; color: var(--rf-muted); border-bottom: 3px solid transparent; margin-bottom: -1px; } .c06-stabs button:hover { color: var(--rf-fg); }
.c06-stabs button[aria-selected="true"] { color: var(--c06-ind); border-bottom-color: var(--c06-ind); } .c06-stabs kbd { font-size: 12px; padding: 0 5px; } .c06-dotk { width: 9px; height: 9px; border-radius: 50%; background: transparent; box-shadow: inset 0 0 0 1.5px #8a90ab; } .c06-dotk.ok { background: var(--rf-ok); box-shadow: none; } .c06-dotk.warn { background: #d08a00; box-shadow: none; } .c06-dotk.bad { background: var(--rf-bad); box-shadow: none; }
.c06-sbody { display: grid; grid-template-columns: 270px minmax(0, 1fr); min-height: 0; } .c06-files { overflow: auto; padding: 14px 10px 14px 14px; display: grid; gap: 4px; align-content: start; }
.c06-files h3 { font-size: 12.5px; color: var(--rf-muted); font-weight: 700; margin: 10px 4px 2px; } .c06-files .c06-verdict { margin-bottom: 4px; }
.c06-files .c06-frow { grid-template-columns: 20px minmax(0, 1fr); padding: 7px 9px; background: #fff; border: 1px solid #d3d7ea; border-radius: 9px; align-items: start; } .c06-files .c06-frow:hover { border-color: var(--c06-ind); } .c06-files .c06-frow.is-sel { background: #fff; border-color: var(--c06-ind); box-shadow: 0 0 0 1px var(--c06-ind), inset 3px 0 0 var(--c06-ind); }
.c06-frow .fn { display: grid; min-width: 0; line-height: 1.3; } .c06-frow .fn .l1 { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 0 8px; align-items: baseline; min-width: 0; } .c06-frow .fn .c06-fnum { margin-left: auto; } .c06-frow .fn b { font-size: 13px; font-weight: 650; min-width: 0; overflow-wrap: anywhere; } .c06-frow .fn .l2 { font-size: 12px; color: var(--rf-muted); display: flex; align-items: center; gap: 6px; }
.c06-pane { overflow: auto; padding: 14px 18px 18px 8px; } .c06-pane:focus-visible { outline: 2px solid #c9c5f5; outline-offset: -3px; border-radius: 10px; } .c06-behind { margin-top: 12px; } .c06-card .rf-skill { margin: 2px 0 4px; } .c06-pane h3 { font-size: 15px; margin: 0 0 8px; } .c06-pane p { margin: 0 0 8px; font-size: 13.5px; max-width: 74ch; }
.c06-tb { display: flex; align-items: center; gap: 10px; margin-bottom: 10px; flex-wrap: wrap; } .c06-seg { display: inline-flex; border: 1px solid #b9bcd6; border-radius: 8px; overflow: hidden; background: #fff; } .c06-seg button { padding: 5px 12px; font-size: 12.5px; font-weight: 600; } .c06-seg button[aria-pressed="true"] { background: var(--c06-ind); color: #fff; }
.c06-tb .n { font-size: 12.5px; color: var(--rf-muted); } .c06-tb .c06-x { border: 1px solid #b9bcd6; background: #fff; } .c06-tb .note { flex-basis: 100%; font-size: 12.5px; color: var(--rf-muted); }
.c06-sat .rf-diff { background: #fff; border-color: #cfd3e8; } .c06-sat .rf-sl, .c06-sat .rf-sl code, .c06-sat .rf-dl code { white-space: pre-wrap; overflow-wrap: anywhere; } .c06-sat .rf-hunk-why { align-items: flex-start; }
.c06-cards2 { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin-bottom: 12px; } .c06-card { background: #fff; border: 1px solid #cfd3e8; border-radius: 10px; padding: 12px 14px; } .c06-card.bad { background: #fdf0ed; border-color: #e6aaa1; } .c06-card.good { background: #edf8f1; border-color: #9fd2b1; } .c06-card.na { border-style: dashed; background: transparent; }
.c06-k { display: block; font-size: 12px; font-weight: 700; color: var(--rf-muted); margin-bottom: 3px; } .c06-card b { font-size: 14px; } .c06-card p { margin: 4px 0 0; font-size: 13px; } .c06-card .big { font-family: var(--c06-serif); font-size: 26px; font-weight: 700; display: block; }
.c06-sat .rf-test { font-size: 12.5px; } .c06-quote { border-left: 4px solid #9d97ec; background: #fff; padding: 10px 14px; border-radius: 0 10px 10px 0; font-size: 14px; max-width: 70ch; } .c06-empty { padding: 30px 10px; color: var(--rf-muted); font-size: 14px; }
.c06-sat-f { display: flex; align-items: center; gap: 14px; padding: 10px 16px; background: #fff; border-top: 1px solid #d3d7ea; font-size: 13px; min-width: 0; } .c06-sat-f .tx { flex: 1; min-width: 0; line-height: 1.35; } .c06-sat-f .tx b { font-weight: 700; } .c06-sat-f .tx svg { color: var(--c06-ind); } .c06-sat-f .tx.ok svg { color: var(--rf-ok); } .c06-sat-f .keys { font-size: 12px; color: var(--rf-muted); white-space: nowrap; display: flex; gap: 8px; align-items: center; }
@container c06sat (max-width: 820px) { .c06-sbody { grid-template-columns: 210px minmax(0, 1fr); } .c06-sat-h .rt { display: none; } .c06-sat-f .keys { display: none; } .c06-stabs button { padding: 10px 10px 9px; } .c06-stabs kbd { display: none; } }
@container rf (max-width: 1330px) { .c06-frame { --decw: 352px; --evw: 300px; --evwp: 232px; --c06-gap: 10px; grid-template-rows: 46px auto minmax(0, 1fr) 36px; } .c06-keys, .c06-bc { display: none; }
  .c06-pbody { padding: 9px 12px 10px; gap: 7px; } .c06-phead { height: 38px; } .c06-act > svg { display: none; } .c06-act { padding: 6px 10px; } .c06-ev p { line-height: 1.32; } .c06-ev h3 { font-size: 12px; } .c06-pill { padding: 1px 8px; } .c06-narrow-hide { display: none; } .c06-big { font-size: 26px; } .c06-big.off { font-size: 19px; } .c06-ev h3 { margin-bottom: 1px; } .c06-calls { display: none; } .c06-runscroll { padding: 10px 14px 10px; } .c06-rs { gap: 10px; }
  .c06-sent { margin: 8px 0 10px; } .c06-last { margin-top: 8px; } .c06-nums { margin-top: 8px; padding-top: 7px; gap: 3px; } .c06-older-h { padding: 7px 12px; } .c06-runid { display: inline; } .c06-hl { display: block; }
  .c06-skills { display: flex; flex-wrap: wrap; gap: 5px 10px; padding: 6px 12px 8px; align-items: center; } .c06-skgrid { order: 5; flex: 0 0 100%; } .c06-skav { flex: 0 1 auto; min-width: 0; } .c06-lbl { display: flex; gap: 5px; align-items: baseline; padding: 0; white-space: nowrap; } .c06-lbl.lv { margin-left: auto; } .c06-sk.is-available .c06-skt span { display: none; }
  .c06-q { font-size: 17px; } .c06-due { display: none; } .c06-why { margin: 6px 0 2px; } .c06-dscroll { padding: 12px 14px; } .c06-dscroll .rf-opt { padding: 7px 11px; } .c06-big { font-size: 28px; } .c06-clock-n { font-size: 40px; } .c06-rt { font-size: 17px; }
  .c06-also > h3 { display: none; } .c06-also-h { display: flex; } .c06-also:not(.is-open) .c06-aqs { display: none; } .c06-dband { height: 40px; } .c06-dscroll { padding: 10px 14px 12px !important; } .c06-dscroll .rf-checklist { gap: 2px; margin: 6px 0 8px; } .c06-dscroll .rf-checklist li { font-size: 12.5px; line-height: 1.32; } .c06-dscroll .rf-options { gap: 4px; } .c06-dscroll .rf-opt { padding: 6px 11px; } .c06-also { margin-top: 10px; padding-top: 6px; } .c06-hint { display: none; } }
/* the run column fades out at an edge that has more behind it (set by edges()), so a line met at that edge reads as "keep scrolling", never as cut text */
.c06-runscroll.can-up { -webkit-mask-image: linear-gradient(transparent, #000 22px); mask-image: linear-gradient(transparent, #000 22px); } .c06-runscroll.can-dn { -webkit-mask-image: linear-gradient(#000 calc(100% - 22px), transparent); mask-image: linear-gradient(#000 calc(100% - 22px), transparent); }
.c06-runscroll.can-up.can-dn { -webkit-mask-image: linear-gradient(transparent, #000 22px, #000 calc(100% - 22px), transparent); mask-image: linear-gradient(transparent, #000 22px, #000 calc(100% - 22px), transparent); }
/* a short run column (1100 by 720) trims its spacing so the newest event, the older run and the whole hero fit without scrolling; a taller column keeps the roomy spacing */
@container c06run (max-height: 560px) {
  .c06-brief-h { padding-top: 6px; padding-bottom: 6px; } .c06-runscroll { padding: 8px 14px 8px; --c06-gap: 8px; } .c06-rs { gap: 8px; }
  .c06-clock-n { font-size: 36px; } .c06-clock-s { margin-top: 1px; } .c06-sent { margin: 6px 0 8px; } .c06-hmeta { margin-top: 6px; } .c06-last { margin-top: 6px; } .c06-nums { margin-top: 6px; padding-top: 5px; gap: 2px; }
  .c06-track { margin-bottom: 2px; } .c06-older-h { padding: 5px 12px; } .c06-lh { margin-bottom: 2px; } .c06-evs li { padding: 5px 0; }
}
/* nothing the kernel draws is smaller than 12px here, and a diff line in a narrow panel wraps instead of ending in an ellipsis */
code, .rf-skill-mono, .rf-tag, .rf-diff-status, .rf-diff-partial, .rf-opt-l em, .rf-msg-w, .rf-model-row em, .rf-float-tag, .rf-test-n { font-size: 12px; }
.c06-tray-b .rf-dl { white-space: pre-wrap; } .c06-tray-b .rf-dl code { white-space: pre-wrap; overflow: visible; text-overflow: clip; overflow-wrap: anywhere; } .c06-tray-b .rf-sl code { white-space: pre-wrap; overflow: visible; text-overflow: clip; overflow-wrap: anywhere; }
/* a panel that scrolls shows a soft shadow on the edge that has more behind it, so a line cut at the edge reads as "keep scrolling", not as lost text */
.c06-sheet, .c06-dscroll, .c06-tray-b > div, .c06-runscroll { background: linear-gradient(#fff 30%, rgba(255, 255, 255, 0)) top / 100% 34px local no-repeat, linear-gradient(rgba(255, 255, 255, 0), #fff 70%) bottom / 100% 34px local no-repeat, radial-gradient(farthest-side at 50% 0, rgba(30, 34, 51, .2), rgba(30, 34, 51, 0)) top / 100% 9px scroll no-repeat, radial-gradient(farthest-side at 50% 100%, rgba(30, 34, 51, .26), rgba(30, 34, 51, 0)) bottom / 100% 11px scroll no-repeat, #fff; }
@media (prefers-reduced-motion: reduce) { .c06-body, .c06-tray, .c06-chat, .c06-strip, .c06-ph { transition: none !important; } }
`,
  mount: function (root, ctx) {
    var esc = ctx.esc, ui = ctx.ui, icon = ctx.icon;
    var st = { brief: false, chat: false, tray: false, older: false, logAll: false, queue: false, file: '', satTab: 'diff', split: true };
    var sat = null, satRefresh = [], lastDec = '', lastSc = '';
    var TONE = { ok: 'ok', live: 'live', stop: 'bad' };
    var TABS = [['diff', 'Diff'], ['checks', 'Checks'], ['proof', 'Proof'], ['review', 'Review'], ['ba', 'Before and after']];
    var STEPTXT = { done: 'done', current: 'in progress', stopped: 'stopped', pending: 'not started', notreached: 'not reached' };
    function $(s) { return root.querySelector(s); }
    function pill(tone, text) { return '<span class="c06-pill t-' + tone + '">' + esc(text) + '</span>'; }
    function num(f) { return '<span class="c06-fnum"><b class="a">+' + f.add + '</b><b class="d">−' + f.del + '</b></span>'; }
    function bn(p) { return p.split('/').pop(); } function dn(p) { var a = p.split('/'); a.pop(); return a.join('/') + '/'; }
    function totalFiles(v) { return v.diff.files.length + v.diff.planned.length; }
    function fixFile(v) { if (!v.diff.files.some(function (f) { return f.path === st.file; })) st.file = v.diff.files.length ? v.diff.files[0].path : ''; }
    /* a review that passed with a caveat is amber, never the plain green of an unqualified pass */
    function revTone(r) { return r.status === 'not_started' ? 'idle' : (r.caveat ? 'warn' : 'ok'); }
    function candTone(c) { return c.status === 'pass' ? 'ok' : (c.status === 'pending' ? 'idle' : 'warn'); }
    function stepText(v) { var r = v.run; return 'Step ' + r.stepNo + ' of 7 · ' + r.step.short + (r.step.state === 'stopped' ? ' (stopped)' : ''); }
    function sentenceOnly(r) {
      var m = /^(Stopped at )?[Ss]tep \d+ of \d+:\s*/.exec(r.sentence);
      if (!m) return r.sentence;
      var rest = (m[1] ? 'Was ' : '') + r.sentence.slice(m[0].length);
      return rest.charAt(0).toUpperCase() + rest.slice(1);
    }
    function viewing() { var n = { diff: '', checks: 'Checks', proof: 'Proof', review: 'Review', ba: 'Before and after' }[st.satTab]; return st.satTab === 'diff' ? 'Viewing <b>' + esc(st.file) + '</b> in the Evidence window' : 'Reading <b>' + n + '</b> in the Evidence window'; }
    function viewingPlain() { return st.satTab === 'diff' ? 'Viewing ' + st.file + ' in the Evidence window' : 'Reading the ' + TABS.filter(function (t) { return t[0] === st.satTab; })[0][1] + ' tab in the Evidence window'; }
    function focusKey(el) { var r = el.closest ? el.closest('[data-reg]') : null; return (r ? r.getAttribute('data-reg') : '') + '|' + el.tagName + '|' + ['data-act', 'data-decision', 'data-option', 'data-skill', 'data-c06', 'data-c06s', 'data-path', 'data-v', 'data-model'].map(function (a) { return el.getAttribute(a) || ''; }).join('|'); }
    /* scroll areas whose contents renderMain rewrites: their scrollTop is saved and put back after every render */
    var SCROLLERS = ['.c06-dscroll', '.c06-pbody', '.c06-sheet', '.c06-tray-b > div', '.c06-runscroll', '.c06-lcol', '.c06-log', '.c06-phin', '.c06-files'];
    function withFocus(scope, fn) {
      var key = '', ae = scope.getRootNode().activeElement, tops = [], did = '', reg = '';
      if (!ctx.static && ae && scope.contains(ae) && ae.getAttribute && /^(BUTTON|DIV)$/.test(ae.tagName)) { key = focusKey(ae); did = ae.getAttribute('data-decision') || ''; var rg = ae.closest('[data-reg]'); reg = rg ? rg.getAttribute('data-reg') : ''; }
      SCROLLERS.forEach(function (sel) { var all = scope.querySelectorAll(sel); for (var j = 0; j < all.length; j++) if (all[j].scrollTop) tops.push([sel, j, all[j].scrollTop]); });
      fn();
      tops.forEach(function (t) { var n = scope.querySelectorAll(t[0])[t[1]]; if (n) n.scrollTop = t[2]; });
      if (key) {
        var all = scope.querySelectorAll('button,[tabindex]'), hit = null;
        for (var i = 0; i < all.length && !hit; i++) if (focusKey(all[i]) === key) hit = all[i];
        /* answering a queued question swaps its chips for Undo, and Undo swaps them back: focus follows the same question, never falls to the page */
        if (!hit && did) for (var k = 0; k < all.length && !hit; k++) if (all[k].getAttribute('data-decision') === did) hit = all[k];
        /* the focused control is gone (a scenario switch removed its file or row): focus stays in the same panel so keys and Esc keep working */
        if (!hit && reg) { var pr = scope.querySelector('[data-reg="' + reg + '"]'); hit = pr && pr.querySelector('button,[tabindex]'); }
        if (hit) hit.focus({ preventScroll: true });
      }
    }

    /* ---------- main window shell ---------- */
    root.innerHTML = '<div class="c06-frame" data-popped="0">' +
      '<header class="c06-head" data-reg="head"></header><div class="c06-skills" data-reg="skills"></div>' +
      '<div class="c06-body">' +
      '<section class="c06-run" aria-label="Active run"><div data-reg="brief"></div><div class="c06-runscroll"><div class="c06-rs"><div class="c06-lcol"><div class="c06-hero" data-reg="hero"></div><div class="c06-steps" data-reg="steps"></div></div><div class="c06-log" data-reg="log"></div><div class="c06-older" data-reg="older"></div></div></div></section>' +
      '<section class="c06-evi" aria-label="Evidence"><div class="c06-strip" data-reg="strip"></div><div class="c06-ph" data-reg="ph" aria-live="polite"></div></section>' +
      '<aside class="c06-dec" aria-label="Decisions" data-reg="dec"></aside>' +
      '<div class="c06-sheet" id="c06-sheet" data-reg="sheet" role="region" aria-label="Project brief" tabindex="0" hidden></div>' +
      '<div class="c06-tray" data-reg="tray" role="region" aria-label="Evidence drawer"></div></div>' +
      '<footer class="c06-dock" data-reg="dock"></footer>' +
      '<div class="c06-chat" data-reg="chat" role="dialog" aria-label="Chat"><div class="c06-chat-h"><b>Chat with RockFlow</b><button type="button" class="c06-x" data-c06="chat" aria-label="Close chat">' + icon('x', 15) + '</button></div><div class="c06-chat-t" data-reg="thread"></div>' + ui.chatForm('Ask RockFlow about this run') + '</div></div>';
    var frame = $('.c06-frame');
    /* orbit lines behind the placeholder: drawn once so the satellite keeps its place across re-renders */
    var motion = !(ctx.static || RF.store.frozen) && !(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
    $('[data-reg="ph"]').innerHTML = '<svg class="c06-orbits" viewBox="0 0 300 700" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="1.3" transform="rotate(-22 150 575)"><ellipse cx="150" cy="575" rx="62" ry="140" opacity=".24"/><ellipse cx="150" cy="575" rx="120" ry="250" opacity=".2"/><ellipse cx="150" cy="575" rx="178" ry="370" opacity=".13"/></g>' +
      '<g transform="rotate(-22 150 575)"><circle cx="150" cy="575" r="7" fill="currentColor" opacity=".5"/><circle cx="' + (motion ? 0 : 270) + '" cy="' + (motion ? 0 : 575) + '" r="6" fill="#4a3fd1">' + (motion ? '<animateMotion dur="40s" repeatCount="indefinite" path="M30 575 a120 250 0 1 0 240 0 a120 250 0 1 0 -240 0"/>' : '') + '</circle></g></svg><div class="c06-phin" data-reg="phin"></div>';
    $('[data-reg="tray"]').innerHTML = '<div class="c06-tray-h"><h2>' + icon('evidence', 17) + 'Evidence <span>compact drawer</span></h2><button type="button" class="c06-btn primary" data-c06="pop">' + icon('popout', 15) + 'Pop out the full viewer</button><button type="button" class="c06-x" data-c06="tray-x" aria-label="Close drawer">' + icon('x', 16) + '</button></div><div class="c06-tray-b" data-rf="evidence-view" data-reg="trayb"></div>';

    /* ---------- main window renderers ---------- */
    function headHtml(v) {
      var m = v.models;
      return '<div class="c06-brand"><svg width="28" height="28" viewBox="0 0 28 28" aria-hidden="true"><ellipse cx="14" cy="14" rx="12" ry="5.2" transform="rotate(-32 14 14)" fill="none" stroke="currentColor" stroke-width="1.7"/><circle cx="14" cy="14" r="3.6" fill="currentColor"/><circle cx="22.6" cy="8.2" r="2.1" fill="currentColor"/></svg>RockFlow</div>' +
        '<div class="c06-crumb"><b>' + esc(v.project.name) + '</b><span class="c06-code">' + esc(v.project.baseBranch) + ' ' + esc(v.project.baseCommit) + '</span><span class="c06-code br">' + esc(v.run.branch) + '</span></div>' +
        '<div class="c06-models">' + (m.changed ? '<span class="c06-next">Next run: ' + esc(m.next.name) + '</span>' : '') + ui.modelChip(v) +
        '<button type="button" class="c06-rev" data-rf="reviewer" data-act="model-info" aria-haspopup="dialog" title="' + esc(m.reviewerRule) + '"><span class="rf-model-n">' + esc(m.reviewer.name) + '</span><span class="rf-model-r">reviews</span></button></div>';
    }
    /* A skill is a card with its name and one line saying what it contributes. The same line, longer, appears on hover and keyboard focus. */
    function skillCard(v, s) {
      var tag = s.applied && !s.queued ? 'Left out of next run' : (!s.applied && s.queued ? 'Queued for next run' : '');
      return '<span class="c06-skw"><button type="button" class="c06-sk ' + (s.applied ? 'is-applied' : 'is-available') + (s.queued && !s.applied ? ' is-queued' : '') + '" data-rf="skill" data-act="skill-info" data-skill="' + esc(s.id) + '" aria-haspopup="dialog" aria-describedby="c06tip-' + esc(s.id) + '">' +
        '<span class="rf-skill-mono">' + esc(s.mono) + '</span><span class="c06-skt"><b>' + esc(s.name) + '</b><span>' + esc(tag ? tag + '. ' + s.short : s.short) + '</span></span></button>' +
        '<span class="c06-tip" role="tooltip" id="c06tip-' + esc(s.id) + '"><i>' + (s.applied ? 'What it contributes to run ' + esc(v.run.num) : 'What it would contribute') + '</i>' + esc(s.contributes) + '</span></span>';
    }
    function skillsHtml(v) {
      var ap = v.skills.filter(function (s) { return s.applied; }), av = v.skills.filter(function (s) { return !s.applied; });
      return '<span class="c06-lbl la">Skills<small>on run ' + esc(v.run.num) + '</small></span><div class="c06-skgrid">' + ap.map(function (s) { return skillCard(v, s); }).join('') + '</div>' +
        '<span class="c06-lbl lv">Available<small>next run</small></span><div class="c06-skav">' + av.map(function (s) { return skillCard(v, s); }).join('') + '</div>';
    }
    function briefHtml(v) {
      var b = v.brief, first = (b.request.match(/^.*?[.!?](?=\s|$)/) || [b.request])[0];
      return '<button type="button" class="c06-brief-h" data-c06="brief" aria-expanded="' + st.brief + '" aria-controls="c06-sheet" title="Project brief (B)">' + icon('project', 18) + '<span class="c06-bt"><b>Project brief</b><span class="c06-bq">' + esc(first) + '</span><span class="c06-bc">' + b.constraints.length + ' constraints, ' + b.done.length + ' done criteria, ' + v.notes.length + ' notes</span></span><span class="c06-bo">' + (st.brief ? 'Close brief' : 'Read brief') + icon(st.brief ? 'chevron-up' : 'chevron-down', 15) + '</span></button>';
    }
    function sheetHtml(v) {
      var b = v.brief, li = function (a) { return '<ul>' + a.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul>'; };
      return '<div class="c06-sheet-in"><div><h3>The request</h3><p>' + esc(b.request) + '</p><h3>Goal</h3><p>' + esc(b.goal) + '</p><h3>Constraints</h3>' + li(b.constraints) + '<h3>Conventions</h3>' + li(b.conventions) + '<h3>Done when</h3>' + li(b.done) + '</div>' +
        '<div><h3>Project notes: facts and guesses are kept apart</h3>' + v.notes.map(function (n) { return '<div class="c06-note"><span class="c06-kind ' + n.kind + '">' + n.kind + '</span><span>' + esc(n.text) + ' <span class="muted">' + esc(n.source) + '</span></span></div>'; }).join('') +
        '<h3>Files this run touches</h3>' + v.files.filter(function (f) { return f.status; }).map(function (f) { return '<div class="c06-fl"><code>' + esc(f.path) + '</code><span class="muted">' + (f.status === 'planned' ? 'planned, not written yet' : (f.status === 'older' ? 'half edited by run #41' : '+' + f.add + ' −' + f.del)) + '</span></div>'; }).join('') + '</div></div>';
    }
    /* the newest recorded event already says what was last recorded, so the line is only repeated when it adds something */
    function dupLast(r) { var e = r.events[r.events.length - 1]; return !!e && e.at === r.lastRecorded.at && e.text === r.lastRecorded.text; }
    function heroHtml(v) {
      var r = v.run, el = v.metrics[0], mm = function (k) { return v.metrics.filter(function (m) { return m.key === k; })[0]; };
      var nas = v.metrics.filter(function (m) { return !m.available && /tokens|cost|coverage/.test(m.key); });
      return '<div class="c06-hero-top"><div class="c06-hl"><div class="c06-runid">Run ' + esc(r.num) + '</div><h1 class="c06-rt">' + esc(r.title) + '</h1></div>' +
        '<div class="c06-clock"><span class="c06-clock-l">Elapsed</span><b class="c06-clock-n" data-rf="elapsed">' + esc(r.elapsedText) + '</b><span class="c06-clock-s">' + esc(el.note) + '</span></div></div>' +
        '<div class="c06-hmeta">' + ui.statusChip(v) + '<span data-rf="step">' + esc(stepText(v)) + '</span><span class="c06-calls">' + esc(mm('modelCalls').value) + ' model calls</span></div>' +
        '<p class="c06-sent">' + esc(sentenceOnly(r)) + (r.cause ? ' ' + esc(r.cause.replace(/^The runner process ended unexpectedly\.\s*/, '')) : '') + '</p>' +
        '<ol class="c06-track" aria-label="The seven steps">' + v.steps.map(function (s) { return '<li class="s-' + s.state + '" title="Step ' + s.n + ': ' + esc(s.label) + ', ' + STEPTXT[s.state] + '"><i>' + (s.state === 'done' ? icon('check', 12) : s.n) + '</i><span>' + esc(s.short) + '</span></li>'; }).join('') + '</ol>' +
        (dupLast(r) ? '' : '<p class="c06-last"><b>Last recorded ' + esc(r.lastRecorded.at) + '.</b> ' + esc(r.lastRecorded.text) + '</p>') +
        '<div class="c06-nums"><div><span>Not reported:</span>' + nas.map(function (m) { return '<span>' + { tokens: 'Tokens', cost: 'Cost', coverage: 'Coverage' }[m.key] + ' ' + ui.metricValue(m) + '</span>'; }).join('') + '</div><div class="why">' + esc(nas[0].reason) + ' ' + esc(nas[2].reason) + '</div></div>';
    }
    function stepsHtml(v) {
      return '<div class="c06-wide-tag">Evidence is in its own window, so every step and every recorded event is open here.</div><div class="c06-lh"><b>Steps</b><span>' + v.run.stepNo + ' of 7 reached</span></div><ol class="c06-sl">' + v.steps.map(function (s) { return '<li class="s-' + s.state + '"><span class="n">' + (s.state === 'done' ? icon('check', 12) : s.n) + '</span><b>' + esc(s.label) + '</b><small>' + esc(s.note) + '</small></li>'; }).join('') + '</ol>';
    }
    function logHtml(v) {
      var ev = v.run.events.slice().reverse();
      return '<div class="c06-lh"><b>Recorded events</b>' + (ev.length > 3 && !sat ? '<button type="button" data-c06="logall" aria-pressed="' + st.logAll + '">' + (st.logAll ? 'Show fewer' : 'Show all ' + ev.length) + '</button>' : '<span>' + ev.length + ' recorded, newest first</span>') + '</div><ol class="c06-evs' + (st.logAll || sat ? ' is-all' : '') + '">' + ev.map(function (e) { return '<li><time>' + esc(e.at) + '</time><span class="n" title="Step ' + e.step + '">' + e.step + '</span><span>' + esc(e.text) + '</span></li>'; }).join('') + '</ol>';
    }
    function olderHtml(v) {
      var o = v.older;
      var h = '<button type="button" class="c06-older-h" data-c06="older" aria-expanded="' + st.older + '">' + icon('history', 18) + '<span class="t"><b>Run ' + esc(o.num) + ' ' + esc(o.title) + '</b><span>Interrupted ' + esc(o.stoppedAgo) + ' at step ' + o.stepNo + '. ' + esc(o.elapsedText) + ' elapsed.</span></span>' + icon(st.older ? 'chevron-up' : 'chevron-down', 15) + '</button>';
      if (!st.older) return h;
      return h + '<div class="c06-older-b"><span><b>Cause.</b> ' + esc(o.cause) + '</span><span><b>Last recorded.</b> ' + esc(o.lastRecorded) + '</span><span><b>Written by</b> ' + esc(o.model.name) + '. <b>Half a change to</b> <code>' + esc(o.diff.path) + '</code>:</span><div class="c06-od">' + o.diff.lines.map(function (l) { return '<div class="' + (l[0] === '+' ? 'add' : (l[0] === '-' ? 'del' : '')) + '">' + esc((l[0] === ' ' ? ' ' : l[0]) + ' ' + l[1]) + '</div>'; }).join('') + '</div><span class="muted">' + esc(o.evidence) + '</span></div>';
    }
    function planned(v) { return v.diff.planned.length ? '<div class="c06-planned">Not written yet: ' + v.diff.planned.map(function (f) { return '<code>' + esc(f.path) + '</code>'; }).join(', ') + '</div>' : ''; }
    function frows(v, sel) {
      return '<div class="c06-evs-d">' + v.diff.files.map(function (f) { return '<button type="button" class="c06-frow' + (sel && f.path === st.file ? ' is-sel' : '') + '" data-c06="file" data-path="' + esc(f.path) + '" title="Read the diff of ' + esc(f.path) + '"><span class="c06-fs ' + f.status + '" title="' + (f.status === 'A' ? 'Added' : 'Modified') + '">' + f.status + '</span><code>' + esc(f.path) + '</code>' + num(f) + icon('chevron-right', 14) + (f.complete ? '' : '<span class="c06-tagu">unfinished</span>') + '</button>'; }).join('') + planned(v) + '</div>';
    }
    function verdictText(v) { return v.run.status === 'accepted' ? 'Accepted into main (simulated). Nothing was merged, saved or sent.' : v.evidence.verdict.text; }
    function stripHtml(v) {
      var e = v.evidence, c = e.checks.candidate, d = v.diff, pass = c.status === 'pass';
      var sub = pass ? 'checks pass on the candidate. ' + e.checks.base.label + '.' : (c.status === 'pending' ? 'Checks start at step 5. ' + e.checks.base.label + '.' : 'The run stopped while the checks were starting. ' + e.checks.base.label + '.');
      var dp = d.partial ? pill('warn', 'Partial') : (e.verdict.tone === 'ok' ? pill('ok', 'Complete') : pill('warn', 'Complete, not verified'));
      return '<div class="c06-phead"><h2>' + icon('evidence', 17) + 'Evidence</h2></div>' +
        '<div class="c06-pbody"><div class="c06-verdict t-' + TONE[e.verdict.tone] + '">' + esc(verdictText(v)) + '</div>' +
        '<div class="c06-acts"><button type="button" class="c06-act" data-rf-open="evidence" data-c06="tray" title="Open checks and the diff in this window (E)">' + icon('layers', 18) + '<span class="c06-act-t"><b>Open here</b><span>This window</span></span></button>' +
        '<button type="button" class="c06-act primary" data-rf-open="popout" data-c06="pop" title="Open the full evidence viewer in a second window (P)">' + icon('popout', 18) + '<span class="c06-act-t"><b>Pop out</b><span>Second window</span></span></button></div>' +
        '<div class="c06-ev"><h3>Checks ' + pill(candTone(c), pass ? 'Pass' : (c.status === 'pending' ? 'Waiting' : 'No result')) + '</h3><div class="c06-big' + (pass ? '' : ' off') + '">' + (pass ? c.passed + ' of ' + c.total : (c.status === 'pending' ? 'Not run yet' : 'Never finished')) + '</div><p class="m">' + (pass ? '<span class="c06-narrow-hide">checks pass on the candidate. </span>' + esc(e.checks.base.label) + '.' : esc(sub)) + '</p></div>' +
        '<div class="c06-ev"><h3>Proof of fix ' + pill(e.proof.status === 'demonstrated' ? 'ok' : 'warn', e.proof.statusLabel) + '</h3><p>On main: fails with KeyError. On the candidate: ' + (e.proof.after.recorded ? 'passes.' : esc(e.proof.after.detail)) + '</p></div>' +
        '<div class="c06-ev"><h3>Independent review ' + pill(revTone(e.review), e.review.statusLabel) + '</h3><p>' + (e.review.caveat ? esc(e.review.reviewer) + ': ' + esc(e.review.caveat) : esc(e.review.reviewer) + ' has not started. Review is step 6.') + '</p></div>' +
        '<div class="c06-ev"><h3>Diff ' + dp + '</h3><p class="c06-hint">' + d.totals.files + ' of ' + totalFiles(v) + ' files, ' + esc(RF.fmt.signed(d.totals.add, d.totals.del)) + '<span class="c06-wide">. Select a file to read its diff here.</span></p>' + frows(v, false) + '<button type="button" class="c06-more" data-c06="tray" hidden></button></div></div>';
    }
    function phHtml(v) {
      var e = v.evidence, c = e.checks.candidate, inapp = sat && sat.mode === 'inapp';
      return '<span class="c06-ph-tag"><span class="rf-dot"></span>' + (inapp ? 'Floating window, simulated' : 'Second window, live') + '</span>' +
        '<h3>' + (inapp ? 'Evidence is open in a floating window' : 'Evidence is open in another window') + '</h3>' +
        '<p class="c06-ph-view" data-rf="viewing">' + viewing() + '</p>' +
        '<div class="c06-ph-btns"><button type="button" class="c06-btn primary" data-rf-open="evidence" data-c06="focus">' + icon('eye', 15) + 'Focus window</button><button type="button" class="c06-btn" data-c06="dock">' + icon('dock', 15) + 'Dock back</button></div>' +
        '<dl class="c06-ph-tele"><div><dt>Checks</dt><dd>' + esc(c.status === 'pass' ? c.label : (c.status === 'pending' ? 'Not run yet' : 'Not run')) + '</dd></div><div><dt>Proof of fix</dt><dd>' + esc(e.proof.statusLabel) + '</dd></div><div><dt>Review</dt><dd>' + esc(e.review.statusLabel) + '</dd></div></dl>' +
        '<p class="c06-ph-mode">' + (inapp ? esc(ctx.copy.popoutFallback) : 'Real second browser window. Scenario, answers and the selected file stay in step in both.') + '</p>';
    }
    function trayHtml(v) {
      var e = v.evidence, c = e.checks, f = v.diff.files.filter(function (x) { return x.path === st.file; })[0];
      return '<div><h3>Checks</h3><p class="sm"><b>Main:</b> ' + esc(c.base.label) + '<br><b>Candidate:</b> ' + esc(c.candidate.label) + '</p>' + ui.testRows(v) + '<p class="sm" style="margin-top:8px;color:var(--rf-muted)">The 8 checks that matter here. ' + c.candidate.total + ' run in full.</p></div>' +
        '<div><h3>Diff summary: ' + v.diff.totals.files + ' of ' + totalFiles(v) + ' files</h3>' + frows(v, true) + (f ? ui.diff(f, { why: false, view: v }) : '') + '</div>';
    }
    function decHtml(v) {
      var d = v.decision, others = v.decisions.slice(1), open = others.filter(function (q) { return !q.answered; }).length;
      var band = d.answered ? ['done', 'Answered', 'Simulated'] : [d.priority === 'now' ? '' : 'soon', d.priority === 'now' ? 'Needs you now' : 'Needs you soon', d.blocking ? 'Blocking' : 'Not blocking'];
      return '<div class="c06-dband ' + band[0] + '">' + icon('decision', 18) + band[1] + '<span class="r">' + band[2] + '</span></div><div class="c06-dscroll"><div data-rf="decision"><p class="rf-sr">' + esc(d.due) + '</p><h2 class="c06-q">' + esc(d.question) + '</h2><p class="c06-why' + (d.checklist ? ' c06-why-cl' : '') + '">' + esc(d.why) + '</p><p class="c06-why c06-due" style="color:var(--rf-muted)">' + esc(d.due) + '.</p>' + ui.checklist(d) + ui.options(d) + '</div>' +
        '<div class="c06-also' + (st.queue ? ' is-open' : '') + '"><h3>Also in the queue (' + others.length + ')</h3><button type="button" class="c06-also-h" data-c06="queue" aria-expanded="' + st.queue + '"><span class="t">Also in the queue (' + others.length + ')</span><span class="s">' + open + ' unanswered</span>' + icon(st.queue ? 'chevron-up' : 'chevron-down', 15) + '</button><div class="c06-aqs">' + others.map(function (q) {
          return '<div class="c06-aq"><b>' + esc(q.question) + '</b>' + (q.answered ? '<p>' + esc(q.answeredOption.consequence) + ' <button type="button" class="rf-linkbtn" data-act="unanswer" data-decision="' + esc(q.id) + '">Undo</button></p>' : '<div class="c06-chips">' + q.options.map(function (o) { return '<button type="button" class="c06-chip" data-act="answer" data-decision="' + esc(q.id) + '" data-option="' + esc(o.id) + '" title="' + esc(o.hint) + '">' + esc(o.label) + '</button>'; }).join('') + '</div>') + '</div>';
        }).join('') + '</div></div></div>';
    }
    function dockHtml(v) {
      var n = v.chat.messages.length, w = sat ? (sat.mode === 'window' ? ['', 'Evidence window open (real)'] : ['inapp', 'Evidence window open (in-app, simulated)']) : ['off', 'Evidence window closed'];
      return '<button type="button" class="c06-chattab" data-c06="chat" aria-expanded="' + st.chat + '">' + icon('chat', 15) + 'Chat<span class="cnt">' + n + '</span>' + icon('chevron-up', 14) + '</button>' +
        '<div class="c06-wins"><span class="c06-win"><i></i>Main window</span><span class="c06-win ' + w[0] + '"><i></i>' + w[1] + '</span></div>' +
        '<div class="c06-keys"><span><kbd>E</kbd> drawer</span><span><kbd>P</kbd> pop out</span><span><kbd>C</kbd> chat</span><span><kbd>B</kbd> brief</span><span><kbd>D</kbd> decision</span></div><span class="c06-sim">' + esc(ctx.copy.sim) + '</span>';
    }
    function renderMain(v) {
      fixFile(v);
      /* a new scenario is a different run: expansions that belong to the old one (all events, the older run, the queue) start closed */
      var newSc = lastSc !== v.scenario;
      if (newSc) { if (lastSc) { st.logAll = false; st.older = false; st.queue = false; } lastSc = v.scenario; }
      if (sat && !sat.isOpen()) sat = null;
      var popped = !!sat;
      if (popped) st.tray = false;
      if (st.brief) st.tray = false;
      frame.setAttribute('data-popped', popped ? '1' : '0'); frame.setAttribute('data-sc', v.scenario);
      var th = $('[data-reg="thread"]'), stick = th.scrollTop + th.clientHeight >= th.scrollHeight - 6, thTop = th.scrollTop;
      withFocus(root, function () {
        var set = function (reg, html) { var el = $('[data-reg="' + reg + '"]'); if (el) el.innerHTML = html; };
        set('head', headHtml(v)); set('skills', skillsHtml(v)); set('brief', briefHtml(v)); set('hero', heroHtml(v)); set('steps', stepsHtml(v)); set('log', logHtml(v)); set('older', olderHtml(v));
        set('strip', stripHtml(v)); set('phin', phHtml(v)); set('dec', decHtml(v)); set('trayb', trayHtml(v)); set('dock', dockHtml(v)); set('sheet', st.brief ? sheetHtml(v) : '');
        th.innerHTML = ui.chatThread(v, { last: 8 }); th.scrollTop = stick ? th.scrollHeight : thTop;
      });
      $('.c06-runscroll').classList.toggle('is-all', st.logAll);
      if (newSc) { var rsc = $('.c06-runscroll'); if (rsc) rsc.scrollTop = 0; }
      if (lastDec !== v.decision.id) { lastDec = v.decision.id; var ds = $('.c06-dscroll'); if (ds) ds.scrollTop = 0; }
      $('[data-reg="tray"]').classList.toggle('is-open', st.tray);
      $('[data-reg="chat"]').classList.toggle('is-open', st.chat);
      /* the brief sheet hangs from the brief strip: it starts exactly where the strip ends, whatever the strip's height */
      var sheet = $('[data-reg="sheet"]'), hb = $('.c06-brief-h'); sheet.hidden = !st.brief;
      fit(); fitDec();
      if (st.brief && hb) { var hr = ctx.rectOf(hb), br = ctx.rectOf($('.c06-body')); sheet.style.setProperty('--c06-top', Math.round(hr.y + hr.h - br.y) + 'px'); }
    }
    /* Nothing is ever cut mid-line. The event log and the file list show as many whole rows as the column has room for (never fewer than the
       newest event), and say what the rest is. If the run column still cannot hold its content, with an older run opened or in a short window, it
       becomes a scrolling column instead of cutting a card off, and the open older run is scrolled into view. */
    function moreText(v, k) {
      var w = v.diff.files.length, p = v.diff.planned.length, hw = Math.max(0, w - k), hp = k <= w ? p : 0, parts = [];
      if (hw) parts.push('+' + hw + ' more file' + (hw === 1 ? '' : 's'));
      if (hp) parts.push(hp + ' not written yet');
      if (!k) return p ? 'Open here to read the diff of the ' + w + ' files written so far.' : 'Open here to read the diff of all ' + w + ' files.';
      return parts.join(', ') + '. Open here to read ' + (p ? 'the diff' : 'all ' + w) + '.';
    }
    function edges(el) { el.classList.toggle('can-up', el.scrollTop > 1); el.classList.toggle('can-dn', el.scrollTop + el.clientHeight < el.scrollHeight - 1); }
    function fit() {
      var rsc = $('.c06-runscroll'), rs = rsc.querySelector('.c06-rs'), log = $('.c06-log'), ol = log && log.querySelector('.c06-evs'), i, n, keep = rsc.scrollTop;
      rsc.classList.toggle('is-all', st.logAll);
      if (ol && !st.logAll && !sat) {
        n = ol.children.length; for (i = 0; i < n; i++) ol.children[i].hidden = false;
        if (log.clientHeight > 0) {
          for (i = 6; i < n; i++) ol.children[i].hidden = true; i = Math.min(n, 6);
          while (i > 1 && log.scrollHeight > log.clientHeight + 1) ol.children[--i].hidden = true;
          if (log.scrollHeight > log.clientHeight + 1 || rs.scrollHeight > rs.clientHeight + 1) rsc.classList.add('is-all');
        }
      }
      /* the column only keeps a scroll position while it scrolls; a column that fits is never left scrolled */
      rsc.scrollTop = rsc.classList.contains('is-all') ? keep : 0; edges(rsc);
      var pb = $('.c06-pbody'), rows = pb ? pb.querySelectorAll('.c06-evs-d > *') : [], more = pb && pb.querySelector('.c06-more');
      if (more && pb.clientHeight > 0) {
        for (i = 0; i < rows.length; i++) rows[i].hidden = false; more.hidden = true;
        var k = rows.length, v = ctx.view();
        while (k > 0 && pb.scrollHeight > pb.clientHeight + 1) {
          rows[--k].hidden = true; more.hidden = false;
          var shown = 0; for (i = 0; i < k; i++) shown += rows[i].classList.contains('c06-planned') ? 0 : 1;
          more.textContent = moreText(v, shown);
        }
      }
    }
    function fitDec() {
      var ds = $('.c06-dscroll'), also = ds && ds.querySelector('.c06-also');
      if (!ds || !also || ds.clientHeight <= 0) return;
      /* measured with the queue closed, so the toggle stays on screen once the queue is opened and can close it again */
      var over = function () { return ds.scrollHeight > ds.clientHeight + 1; }, top = ds.scrollTop;
      ds.classList.remove('is-compact'); also.classList.remove('is-tight', 'is-open');
      if (over()) { also.classList.add('is-tight'); if (over()) ds.classList.add('is-compact'); }
      also.classList.toggle('is-open', st.queue);
      ds.scrollTop = top;   /* measuring with the queue closed made the browser clamp the scroll position: put it back */
    }
    function syncAll() { renderMain(ctx.view()); satRefresh.slice().forEach(function (f) { f(); }); }

    /* ---------- the satellite: the full evidence viewer ---------- */
    function renderSat(el, api) {
      el.innerHTML = '<div class="c06-sat" data-rf="evidence-view"><header class="c06-sat-h" data-reg="sh"></header><div class="c06-stabs" role="tablist" aria-label="Evidence sections" data-reg="stabs"></div><div class="c06-sbody"><nav class="c06-files" aria-label="Changed files" data-reg="sfiles"></nav><div class="c06-pane" tabindex="0" data-reg="pane" aria-live="polite"></div></div><footer class="c06-sat-f" data-reg="sf"></footer></div>';
      var q = function (s) { return el.querySelector(s); }, lastKey = '';
      var pane = q('.c06-pane');
      /* [dot colour, words]: the dot is never the only carrier of the status. A hollow dot means nothing to report yet. */
      function tabState(v, id) {
        var e = v.evidence, c = e.checks.candidate;
        return {
          diff: v.diff.partial ? ['warn', 'partial, ' + v.diff.totals.files + ' of ' + totalFiles(v) + ' files written'] : (e.verdict.tone === 'ok' ? ['ok', 'complete'] : ['', 'complete, not verified']),
          checks: c.status === 'pass' ? ['ok', 'all pass'] : (c.status === 'pending' ? ['', 'not run yet'] : ['warn', 'no result']),
          proof: e.proof.status === 'demonstrated' ? ['ok', 'demonstrated'] : ['warn', e.proof.statusLabel.toLowerCase()],
          review: e.review.status === 'not_started' ? ['', 'not started'] : [revTone(e.review), e.review.statusLabel.toLowerCase()],
          ba: e.behavior.after ? ['ok', 'recorded'] : ['', 'not recorded']
        }[id];
      }
      function behind(v, ids, label) {
        var cards = v.skills.filter(function (s) { return ids.indexOf(s.id) >= 0; }).map(function (s) { return '<div class="c06-card"><span class="c06-k">' + label + '</span>' + api.ui.skillChip(s) + '<p>' + esc(s.did) + '</p></div>'; });
        return '<div class="c06-cards2 c06-behind">' + cards.join('') + '</div>';
      }
      function paneHtml(v) {
        var e = v.evidence, p = e.proof, r = e.review, b = e.behavior;
        if (st.satTab === 'diff') {
          var files = v.diff.files, f = files.filter(function (x) { return x.path === st.file; })[0], i = files.indexOf(f);
          if (!f) return '<div class="c06-empty">No file has been written yet.</div>';
          return '<div class="c06-tb"><div class="c06-seg" role="group" aria-label="Diff layout"><button type="button" data-c06s="split" data-v="1" aria-pressed="' + st.split + '">Side by side</button><button type="button" data-c06s="split" data-v="0" aria-pressed="' + !st.split + '">Inline</button></div>' +
            '<span class="n">File ' + (i + 1) + ' of ' + files.length + '</span><button type="button" class="c06-x" data-c06s="prev" aria-label="Previous file (K)">' + api.icon('chevron-up', 16) + '</button><button type="button" class="c06-x" data-c06s="next" aria-label="Next file (J)">' + api.icon('chevron-down', 16) + '</button><span class="note">' + esc(v.diff.note) + '</span></div>' + api.ui.diff(f, { split: st.split, why: true, view: v });
        }
        if (st.satTab === 'checks') return '<div class="c06-cards2"><div class="c06-card"><span class="c06-k">On main</span><b>' + esc(e.checks.base.label) + '</b></div><div class="c06-card' + (e.checks.candidate.status === 'pass' ? ' good' : ' na') + '"><span class="c06-k">On the candidate</span><b>' + esc(e.checks.candidate.label) + '</b></div></div><div class="c06-card">' + api.ui.testRows(v) + '</div><p style="margin-top:10px;color:var(--rf-muted)">Showing the 8 checks that matter for this change. ' + e.checks.candidate.total + ' run in full.</p>';
        if (st.satTab === 'proof') return '<h3>' + esc(p.test) + '</h3><div class="c06-cards2"><div class="c06-card bad"><span class="c06-k">Before: on main</span><span class="big">Fails</span><p>' + esc(p.before.detail) + '</p></div><div class="c06-card ' + (p.after.recorded ? 'good' : 'na') + '"><span class="c06-k">After: on the candidate</span><span class="big">' + (p.after.recorded ? 'Passes' : 'Not recorded') + '</span><p>' + esc(p.after.detail) + '</p></div></div><p>' + pill(p.status === 'demonstrated' ? 'ok' : 'warn', p.statusLabel) + ' ' + (p.status === 'demonstrated' ? 'The test fails without the change and passes with it.' : 'Only the before half exists, so the fix is not yet demonstrated.') + '</p>' + behind(v, ['test-first'], 'Skill behind this proof');
        if (st.satTab === 'review') return '<h3>Independent review by ' + esc(r.reviewer) + '</h3><p>' + pill(revTone(r), r.statusLabel) + ' The reviewer is always a different model from ' + esc(v.run.model.name) + ', which wrote the change.</p>' + (r.caveat ? '<div class="c06-quote"><b>One caveat.</b> ' + esc(r.caveat) + '</div>' : '<div class="c06-card na"><b>Not started.</b><p>Review is step 6. It runs after the checks, and the checks have not finished.</p></div>') + '<div class="c06-cards2" style="margin-top:12px"><div class="c06-card"><span class="c06-k">Scope</span>' + esc(e.scope.label) + '</div><div class="c06-card"><span class="c06-k">Safety</span>' + esc(e.safety.label) + '</div></div>' + behind(v, ['no-side-effects', 'minimal-diff'], 'Skill behind this');
        return '<h3>What a traveler sees</h3><p style="color:var(--rf-muted)">' + esc(b.request) + '</p><div class="c06-cards2"><div class="c06-card bad"><span class="c06-k">' + esc(b.before.label) + '</span><b>' + esc(b.before.headline) + '</b>' + b.before.lines.map(function (x) { return '<p>' + esc(x) + '</p>'; }).join('') + '</div>' +
          (b.after ? '<div class="c06-card good"><span class="c06-k">' + esc(b.after.label) + '</span><b>' + esc(b.after.headline) + '</b>' + b.after.lines.map(function (x) { return '<p>' + esc(x) + '</p>'; }).join('') + '</div>' : '<div class="c06-card na"><span class="c06-k">On the candidate</span><b>' + api.ui.unavailable('Not recorded') + ' Not recorded</b><p>' + esc(b.afterNote) + '</p></div>') + '</div>' + behind(v, ['minor-units'], 'Skill that guards the fare');
      }
      function draw(v) {
        fixFile(v);
        var r = v.run, e = v.evidence;
        withFocus(el, function () {
          q('[data-reg="sh"]').innerHTML = '<h1>' + api.icon('evidence', 18) + 'Evidence</h1><span class="rt">Run ' + esc(r.num) + ', ' + esc(r.title) + '</span><div class="st">' + api.ui.statusChip(v) + '<span data-rf="step">' + esc(stepText(v)) + '</span><span class="clk" data-rf="elapsed">' + esc(r.elapsedText) + '</span></div>';
          q('[data-reg="stabs"]').innerHTML = TABS.map(function (t, i) { var ts = tabState(v, t[0]); return '<button type="button" role="tab" data-c06s="tab" data-v="' + t[0] + '" aria-selected="' + (st.satTab === t[0]) + '" title="' + t[1] + ': ' + esc(ts[1]) + ' (key ' + (i + 1) + ')"><span class="c06-dotk ' + ts[0] + '" aria-hidden="true"></span>' + t[1] + '<span class="rf-sr"> (' + esc(ts[1]) + ')</span> <kbd>' + (i + 1) + '</kbd></button>'; }).join('');
          q('[data-reg="sfiles"]').innerHTML = '<div class="c06-verdict t-' + TONE[e.verdict.tone] + '">' + esc(e.verdict.text) + '</div><h3>Files changed: ' + v.diff.totals.files + ' of ' + totalFiles(v) + ' <span style="white-space:nowrap">(' + esc(RF.fmt.signed(v.diff.totals.add, v.diff.totals.del)) + ')</span></h3>' +
            v.diff.files.map(function (f) { return '<button type="button" class="c06-frow' + (st.satTab === 'diff' && f.path === st.file ? ' is-sel' : '') + '" data-c06s="file" data-path="' + esc(f.path) + '" title="' + esc(f.path) + '"><span class="c06-fs ' + f.status + '">' + f.status + '</span><span class="fn"><span class="l1"><b>' + esc(bn(f.path)) + '</b>' + num(f) + '</span><span class="l2">' + esc(dn(f.path)) + (f.complete ? '' : '<span class="c06-tagu">unfinished</span>') + '</span></span></button>'; }).join('') +
            v.diff.planned.map(function (f) { return '<div class="c06-frow planned" style="grid-template-columns:20px 1fr"><span class="c06-fs P">·</span><span class="fn"><span class="l1"><b>' + esc(bn(f.path)) + '</b></span><span class="l2">' + esc(dn(f.path)) + ' not written yet</span></span></div>'; }).join('');
          var key = st.satTab + '|' + st.file + '|' + st.split, top = pane.scrollTop;
          pane.innerHTML = paneHtml(v); pane.scrollTop = key === lastKey ? top : 0; lastKey = key;
          var d = v.decision;
          q('[data-reg="sf"]').innerHTML = '<span class="tx' + (d.answered ? ' ok' : '') + '">' + api.icon('decision', 16) + ' ' + (d.answered ? '<b>Answered in the main window:</b> ' + esc(d.answeredOption.label) + '. ' + esc(d.answeredOption.consequence) : '<b>Waiting for you in the main window:</b> ' + esc(d.question)) + '</span><span class="keys"><kbd>J</kbd><kbd>K</kbd> files <kbd>1</kbd> to <kbd>5</kbd> sections</span>' + (api.mode === 'window' ? '<button type="button" class="c06-btn" data-c06s="main">Show decision</button>' : '');
        });
        if (api.mode === 'window') ensureFocus();
      }
      function step(dir) {
        var v = api.view(), fs = v.diff.files; if (!fs.length) return;
        var ae = el.getRootNode().activeElement, onRail = !!(ae && el.contains(ae) && ae.closest && ae.closest('[data-reg="sfiles"]'));
        var i = Math.max(0, Math.min(fs.length - 1, fs.map(function (f) { return f.path; }).indexOf(st.file) + dir)); st.file = fs[i].path; st.satTab = 'diff'; syncAll();
        /* keyboard focus follows the selection, so the rail never shows a stale focus ring beside the selected row */
        if (onRail) { var b = q('[data-reg="sfiles"] .c06-frow.is-sel'); if (b) { b.focus({ preventScroll: true }); if (b.scrollIntoView) b.scrollIntoView({ block: 'nearest' }); } }
      }
      el.addEventListener('click', function (e) {
        var t = e.target.closest ? e.target.closest('[data-c06s]') : null; if (!t) return;
        var a = t.getAttribute('data-c06s'), val = t.getAttribute('data-v');
        if (a === 'file') { st.file = t.getAttribute('data-path'); st.satTab = 'diff'; syncAll(); }
        else if (a === 'tab') { st.satTab = val; syncAll(); }
        else if (a === 'split') { st.split = val === '1'; syncAll(); }
        else if (a === 'prev') step(-1); else if (a === 'next') step(1);
        else if (a === 'main') { try { (api.win && api.win.opener ? api.win.opener : window).focus(); } catch (er) { /* ignore */ } }
      });
      function onKey(e) {
        if (e.metaKey || e.ctrlKey || e.altKey || (e.target && /input|textarea/i.test(e.target.tagName))) return;
        /* the in-app window is a floating layer, so Esc docks it back, unless a skill or model popover is open: that one closes first */
        if (e.key === 'Escape') { if (api.mode === 'inapp' && !el.getRootNode().querySelector('.rf-pop')) { e.preventDefault(); api.close(); } return; }
        var inRail = e.target && e.target.closest && e.target.closest('[data-reg="sfiles"]'), inTabs = e.target && e.target.closest && e.target.closest('[data-reg="stabs"]');
        if (e.key === 'j' || (e.key === 'ArrowDown' && inRail)) { step(1); e.preventDefault(); }
        else if (e.key === 'k' || (e.key === 'ArrowUp' && inRail)) { step(-1); e.preventDefault(); }
        else if (/^[1-5]$/.test(e.key)) { st.satTab = TABS[parseInt(e.key, 10) - 1][0]; syncAll(); }
        else if (inTabs && (e.key === 'ArrowLeft' || e.key === 'ArrowRight')) { var i = TABS.map(function (t) { return t[0]; }).indexOf(st.satTab); st.satTab = TABS[(i + (e.key === 'ArrowRight' ? 1 : TABS.length - 1)) % TABS.length][0]; syncAll(); var b = el.querySelector('[role="tab"][aria-selected="true"]'); if (b) b.focus(); e.preventDefault(); }
      }
      /* J, K and 1 to 5 must work the moment the window opens, so the window takes keyboard focus itself (and takes it back if a
         redraw removed the focused button, or when the window is focused again). */
      function ensureFocus() { if (!el.getRootNode().activeElement) api.focus(); }
      if (api.mode === 'window') {
        api.onKey(onKey); api.focus();
        try { api.win.addEventListener('focus', ensureFocus); } catch (er) { /* window already gone */ }
      } else {
        el.tabIndex = -1; el.addEventListener('keydown', onKey);
        el.addEventListener('pointerdown', function () { api.after(0, function () { var a = el.getRootNode().activeElement; if (!el.contains(a) && !(a && a.closest && a.closest('.rf-pop'))) el.focus({ preventScroll: true }); }); });   /* a popover opened from here keeps the focus it was given */
        api.after(0, function () { el.focus({ preventScroll: true }); });
      }
      var off = api.subscribe(draw);
      var refresh = function () { draw(api.view()); }; satRefresh.push(refresh);
      return function () { satRefresh = satRefresh.filter(function (f) { return f !== refresh; }); if (off) off(); if (api.mode === 'window') { try { api.win.removeEventListener('focus', ensureFocus); } catch (er) { /* ignore */ } } };
    }

    /* ---------- opening, focusing and docking the satellite ---------- */
    function openSat() {
      if (ctx.static) return;
      if (sat && sat.isOpen()) { focusSat(); return; }
      var trayWas = st.tray;
      st.tray = false; st.brief = false;
      /* docking returns to the compact strip; the drawer comes back only if it was open before the pop out */
      sat = ctx.popout.open({ id: 'evidence', title: 'Evidence', size: [1100, 760], render: renderSat, onClose: function () {
        sat = null; st.tray = trayWas; renderMain(ctx.view());
        var pb = $('[data-rf-open="popout"]'); if (pb && !ctx.static) pb.focus({ preventScroll: true });
        ctx.toast('Evidence docked back to the compact strip.' + (trayWas ? ' The drawer is open again.' : ' Press E for the drawer.'));
      } });
      if (sat.mode === 'inapp' && sat.el) {
        /* the float keeps the decision clear, and (when the run column is wide enough) the placeholder too */
        var s = ctx.size(), dec = ctx.rectOf($('.c06-dec')), evwp = parseFloat(getComputedStyle(frame).getPropertyValue('--evwp')) || 250;
        var right = s.w > 1330 ? dec.x - 12 - evwp - 12 : dec.x - 12, w = Math.max(540, Math.min(720, Math.round(right - 12)));
        var top = Math.round(ctx.rectOf($('.c06-body')).y) + 4, h = Math.min(640, s.h - top - 54);   /* below the skills bar, above the bottom bar */
        sat.el.style.width = w + 'px'; sat.el.style.height = h + 'px'; sat.el.style.left = Math.max(12, Math.round(right - w)) + 'px'; sat.el.style.top = top + 'px';
      }
      if (sat.mode !== 'window') st.split = false;
      syncAll();
      ctx.toast(sat.mode === 'window' ? 'Evidence opened in a second window.' : 'This browser blocked a second window, so Evidence is in a floating in-app window (simulated).', sat.mode === 'window' ? '' : 'warn');
    }
    /* The in-app window is the only floating layer, so it never needs raising: re-attaching it would drop its scroll positions and the keyboard focus inside it. */
    function focusSat() {
      if (!sat || !sat.isOpen()) return;
      if (sat.mode === 'inapp') { var a = !ctx.static && sat.el && sat.el.querySelector('.rf-app'); if (a) a.focus({ preventScroll: true }); } else sat.focus();
    }
    function dock() { if (sat) sat.close(); }

    /* when the run column scrolls (an opened older run in a short window), the card is brought to the top so its cause, diff and evidence line are all reachable */
    function revealOlder() {
      var rsc = $('.c06-runscroll'), o = $('.c06-older'), lg = $('.c06-log');
      if (!rsc || !o || sat || !rsc.classList.contains('is-all')) return;
      /* start at the top of the event log when the whole older run still fits below it, so the cut falls between blocks; otherwise at the older run itself */
      var base = ctx.rectOf(rsc), ob = ctx.rectOf(o), lt = ctx.rectOf(lg).y - base.y - 8, ot = ob.y - base.y - 8;
      rsc.scrollTop += (ob.y + ob.h - base.y) - lt <= rsc.clientHeight ? lt : ot;
    }
    function focusSel(sel) { if (ctx.static) return; var el = $(sel); if (el) el.focus({ preventScroll: true }); }
    /* The drawer and the brief sheet share the same space, so only one is open. Focus goes into what opened and comes back to its button. */
    function toggleTray(on) {
      if (sat) { focusSat(); return; }
      var was = st.tray; st.tray = on === undefined ? !st.tray : on; if (st.tray) st.brief = false;
      renderMain(ctx.view());
      if (st.tray && !was) focusSel('[data-c06="tray-x"]'); else if (!st.tray && was) focusSel('[data-c06="tray"]');
    }
    function toggleBrief(on) { st.brief = on === undefined ? !st.brief : on; if (st.brief) st.tray = false; renderMain(ctx.view()); focusSel('.c06-brief-h'); }
    function toggleChat(on) {
      var was = st.chat; st.chat = on === undefined ? !st.chat : on; renderMain(ctx.view());
      if (st.chat) focusSel('.c06-chat input'); else if (was) focusSel('.c06-chattab');
    }

    root.addEventListener('click', function (e) {
      if (e.target.closest && e.target.closest('.c06-sk')) { $('[data-reg="skills"]').classList.add('tip-off'); return; }   /* the skill popover replaces the hover card */
      if (e.target.closest && e.target.closest('[data-act]')) return;
      var t = e.target.closest ? e.target.closest('[data-c06]') : null; if (!t) return;
      var a = t.getAttribute('data-c06');
      if (a === 'pop') openSat();
      else if (a === 'focus') focusSat();
      else if (a === 'dock') dock();
      else if (a === 'tray') toggleTray(true);
      else if (a === 'tray-x') toggleTray(false);
      else if (a === 'chat') toggleChat();
      else if (a === 'brief') toggleBrief();
      else if (a === 'older') { st.older = !st.older; renderMain(ctx.view()); if (st.older) revealOlder(); }
      else if (a === 'queue') { st.queue = !st.queue; renderMain(ctx.view()); }
      else if (a === 'logall') { st.logAll = !st.logAll; renderMain(ctx.view()); var rs = $('.c06-runscroll'); if (rs && !st.logAll) rs.scrollTop = 0; }
      else if (a === 'file') { st.file = t.getAttribute('data-path'); st.tray = true; st.brief = false; renderMain(ctx.view()); focusSel('[data-reg="trayb"] .c06-frow.is-sel'); }
    });
    root.addEventListener('focusin', function (e) { if (e.target.closest && e.target.closest('.c06-sk')) $('[data-reg="skills"]').classList.remove('tip-off'); });
    $('[data-reg="skills"]').addEventListener('pointerleave', function () { this.classList.remove('tip-off'); });
    ctx.onKey(function (e) {
      if (e.metaKey || e.ctrlKey || e.altKey) return;
      if (sat && sat.el && e.target && sat.el.contains(e.target)) return;   /* keys typed in the floating Evidence window belong to it */
      var k = e.key.toLowerCase(), typing = e.target && /input|textarea/i.test(e.target.tagName);
      if (typing && e.key !== 'Escape') return;
      if (e.key === 'Escape') { if (st.chat) toggleChat(false); else if (st.brief) toggleBrief(false); else if (st.tray) toggleTray(false); else if (st.older) { st.older = false; renderMain(ctx.view()); focusSel('[data-c06="older"]'); } }
      else if (k === 'e') toggleTray(); else if (k === 'p') openSat(); else if (k === 'c') { toggleChat(); e.preventDefault(); } else if (k === 'b') toggleBrief(); else if (k === 'd') focusSel('[data-reg="dec"] [data-rf="option"]');
    });
    $('.c06-runscroll').addEventListener('scroll', function () { edges(this); });
    if (window.ResizeObserver && !ctx.static) { var ro = new ResizeObserver(function () { fit(); fitDec(); }); ro.observe($('.c06-run')); ro.observe($('.c06-evi')); ro.observe($('.c06-dec')); ctx.onDispose(function () { ro.disconnect(); }); }
    ctx.subscribe(renderMain);
  }
});
