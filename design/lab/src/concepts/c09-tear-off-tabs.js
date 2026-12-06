/* c09 Tear-off Tabs. Family 2, Pop-out workspaces.
   Rule: seven browser-style tabs, one open at a time. Drag a tab down (or double-click it, or press T) and it tears off into its own floating
   window holding that module, live. A dashed ghost tab marks where it came from. Up to two windows at once.
   Way back: drag the window onto the tab strip (the strip lights up and the window shrinks to a chip), the Dock button, Esc inside the window,
   or a click on the ghost tab. Evidence can also leave for a real second browser window (the in-app fallback is labelled by the kernel). */
RF.register({
  id: 'c09', n: 9, family: 'popout', name: 'Tear-off Tabs',
  oneLine: 'Seven browser-style tabs. Drag one down to tear it into a floating window, drag it back to dock, or send Evidence to a real window.',
  howItWorks: 'Every module is a tab and one tab fills the room, like a browser. To keep two things open together, drag a tab downward: it detaches into a live window while a dashed ghost tab holds its place. A window parked at the right edge makes the page narrow beside it; drag it into the page and it floats on top. Drag it back onto the strip to dock it, or send Evidence to a real second browser window.',
  tryThis: [
    'Drag the Evidence tab straight down about 40 pixels. It tears into a window under your cursor; keep dragging to place it beside the Run tab.',
    'Drag that window back up onto the tab strip. The strip lights coral and the window shrinks to a chip; let go and it docks.',
    'Double-click the Decisions tab, or press T on it, to tear it off without dragging. Esc inside a window docks it.',
    'Press Open Evidence in a new window on the strip for a real second browser window with the decision options in its footer.',
    'Drag a tab sideways along the strip to reorder it, or use Shift with the left and right arrow keys.'
  ],
  bestFor: 'Reading evidence or the brief beside the live run, then putting everything back with one gesture.',
  tradeoff: 'A window floated into the page can cover what you were watching, and you have to place and dock windows yourself.',
  visual: 'Lilac-grey browser chrome with curved white tabs, a different coloured top edge per module, coral for the drop zone and the decision.',
  accent: '#f26a4b',
  popout: true,
  modules: {
    chat: 'The last tab, closed until you open it. Tear it off for a small floating chat that follows you across tabs.',
    model: 'Chip in the header on every tab, plus a Model tab with the next-run picker.',
    skills: 'Monogram chips in the header (applied first, available dashed), plus a Skills tab with descriptions.',
    project: 'A Project tab with brief, notes and files. Tear it off to keep the brief beside the run.',
    run: 'The default tab. Status, step and clock stay in the header whichever tab is open.',
    evidence: 'An Evidence tab with checks, diff and proof. Tear it off, or open it in a real second window.',
    decisions: 'A coral "Needs you" pill in the header on every tab, plus a Decisions tab with the queue.'
  },
  css: `
.rf-root { --rf-bg: #d9dbe8; --rf-surface: #fff; --rf-wash: #f4f5fb; --rf-wash2: #e8eaf5; --rf-fg: #1d2033; --rf-muted: #565b75; --rf-line: #d9dbea;
  --rf-accent: #3f4396; --rf-on-accent: #fff; --rf-focus: #3f4396; --rf-ok: #1c7650; --rf-warn: #8f5a00; --rf-bad: #b83124; --rf-live: #2b6cdf;
  --rf-add: #e1f4e8; --rf-del: #fce6e2; --rf-warn-bg: #fff1cc; --rf-warn-fg: #5e4300;
  --rf-font: "Segoe UI", system-ui, Inter, -apple-system, "Helvetica Neue", sans-serif; --c09-coral: #f26a4b; --c09-chrome: #d9dbe8; --c09-ink: #1d2033; --c09-edge: #b9bcd3; }
.rf-app { font-size: 13px; }

/* ---------- chrome: tab strip ---------- */
.c09-chrome { position: absolute; left: 0; right: 0; top: 0; height: 48px; display: flex; align-items: flex-end; gap: 10px; padding: 0 12px 0 12px; background: var(--c09-chrome); z-index: 5; }
.c09-mark { align-self: center; flex: none; width: 28px; height: 28px; border-radius: 8px; background: #34376e; display: grid; place-items: center; }
.c09-strip { position: relative; flex: 1; min-width: 0; height: 40px; display: flex; align-items: flex-end; gap: 2px; padding: 0 10px; border-radius: 10px 10px 0 0; transition: background .15s, box-shadow .15s; }
.c09-strip.is-drop { background: rgba(242, 106, 75, .16); box-shadow: inset 0 0 0 2px var(--c09-coral); }
.c09-tab { position: relative; flex: 0 1 150px; min-width: 0; height: 38px; display: flex; align-items: center; gap: 7px; padding: 0 10px 0 9px; border-radius: 10px 10px 0 0; color: #3d4160; font-size: 12.5px; font-weight: 500;
  transition: background .15s, color .15s, transform .2s cubic-bezier(.3, .8, .2, 1), box-shadow .15s; touch-action: none; user-select: none; -webkit-user-select: none; cursor: default; }
.c09-tab:hover { background: rgba(255, 255, 255, .5); }
.c09-tab.is-active { background: #fff; color: var(--c09-ink); font-weight: 650; box-shadow: inset 0 3px 0 var(--mc); z-index: 2; }
.c09-tab.is-active::before, .c09-tab.is-active::after { content: ""; position: absolute; bottom: 0; width: 10px; height: 10px; pointer-events: none; }
.c09-tab.is-active::before { left: -10px; background: radial-gradient(circle at 0 0, transparent 9.5px, #fff 10px); }
.c09-tab.is-active::after { right: -10px; background: radial-gradient(circle at 100% 0, transparent 9.5px, #fff 10px); }
.c09-tab-ic { flex: none; width: 20px; height: 20px; border-radius: 6px; display: grid; place-items: center; color: var(--mc); background: color-mix(in srgb, var(--mc) 16%, #fff); }
.c09-tab-ic .rf-ic { vertical-align: 0; }
.c09-tab-t { flex: 0 1 auto; min-width: 0; display: grid; line-height: 1.12; }
.c09-tab-l { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.c09-tab-g { display: none; font-size: 12px; font-weight: 500; color: #5a5f7c; white-space: nowrap; }
.c09-tab-b { flex: none; display: inline-flex; align-items: center; margin-left: 1px; }
.c09-tab-tip { position: absolute; left: 50%; top: calc(100% + 8px); display: flex; align-items: center; gap: 6px; padding: 5px 10px 5px 8px; border-radius: 8px; background: var(--c09-ink); color: #fff; font-size: 12px; font-weight: 600; white-space: nowrap; box-shadow: 0 6px 16px rgba(34, 36, 80, .3);
  opacity: 0; transform: translate(-50%, -3px); pointer-events: none; transition: opacity .12s, transform .12s; z-index: 12; } .c09-tab-tip .rf-ic { vertical-align: 0; color: #ffb4a2; }
.c09-tab:not(.is-ghost):not(.is-dragging):not(.is-active):hover .c09-tab-tip, .c09-tab:not(.is-ghost):not(.is-dragging):focus-visible .c09-tab-tip { opacity: 1; transform: translate(-50%, 0); transition-delay: .3s; }
.c09-tab.is-ghost { background: transparent; border: 1.5px dashed #8f94b8; border-bottom: 0; color: #4a4f6e; font-style: normal; cursor: pointer; }
.c09-tab.is-ghost:hover { background: rgba(255, 255, 255, .4); border-color: #6c719a; }
.c09-tab.is-ghost .c09-tab-g { display: block; } .c09-tab.is-ghost .c09-tab-ic { background: transparent; box-shadow: inset 0 0 0 1.5px #aab0cf; color: #6d7296; }
.c09-tab.is-target { background: rgba(242, 106, 75, .22); border-color: var(--c09-coral); color: #5a1d0e; }
.c09-tab.is-target .c09-tab-g { font-size: 0; } .c09-tab.is-target .c09-tab-g::after { content: "dock here"; font-size: 12px; font-weight: 700; color: #7a2a14; }
.c09-tab.is-dragging { z-index: 8; transition: box-shadow .15s; box-shadow: 0 8px 20px rgba(34, 36, 80, .28), inset 0 3px 0 var(--mc); background: #fff; color: var(--c09-ink); }
.c09-strip.is-snap .c09-tab { transition: none; }
.c09-tab.is-landed { animation: c09-land .6s ease-out; }
@keyframes c09-land { 0% { box-shadow: 0 0 0 0 rgba(242, 106, 75, .65), inset 0 3px 0 var(--mc); } 100% { box-shadow: 0 0 0 12px rgba(242, 106, 75, 0), inset 0 3px 0 var(--mc); } }
.c09-b { display: inline-grid; place-items: center; min-width: 18px; height: 18px; padding: 0 5px; border-radius: 9px; font-size: 12px; font-weight: 700; line-height: 1; font-variant-numeric: tabular-nums; }
.c09-b-n { background: var(--c09-coral); color: #2a1020; } .c09-b-m { background: #c9cce0; color: #34385a; } .c09-b-step { background: #e3e8f9; color: #1f3f8f; }
.c09-b-step.t-stop { background: #fadcd7; color: #8a2418; } .c09-b-step.t-ok { background: #d9efe3; color: #14573a; }
.c09-b-dot { width: 9px; height: 9px; min-width: 0; padding: 0; border-radius: 50%; background: var(--rf-warn); } .c09-b-dot.t-stop { background: var(--rf-bad); } .c09-b-dot.t-ok { background: var(--rf-ok); } .c09-b-dot.t-live { background: #d28b00; }
.c09-chrome-r { align-self: center; flex: none; display: flex; align-items: center; }
.c09-popbtn { display: inline-flex; align-items: center; gap: 7px; height: 30px; padding: 0 12px 0 10px; border-radius: 8px; background: rgba(255, 255, 255, .7); border: 1px solid #a9adc9; font-size: 12.5px; font-weight: 600; color: var(--c09-ink); white-space: nowrap; }
.c09-popbtn:hover { background: #fff; border-color: #6c719a; } .c09-popbtn[aria-pressed="true"] { background: #fff; border-color: var(--c09-coral); box-shadow: inset 0 0 0 1px var(--c09-coral); }
.c09-pop-short { display: none; }

/* ---------- header bar: always there, whichever tab is open ---------- */
.c09-bar { position: absolute; left: 0; right: 0; top: 48px; height: 60px; display: flex; align-items: center; gap: 16px; padding: 0 16px; background: #fff; border-bottom: 1px solid #cfd2e4; z-index: 4; }
.c09-g { display: grid; gap: 2px; min-width: 0; align-content: center; }
.c09-cap { font-size: 12px; line-height: 1.1; color: var(--rf-muted); white-space: nowrap; }
.c09-proj { flex: 0 1 215px; } .c09-proj b { font-size: 14.5px; font-weight: 650; line-height: 1.25; white-space: nowrap; }
.c09-proj span { font-size: 12.5px; line-height: 1.25; color: var(--rf-muted); display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2; overflow: hidden; }
.c09-st { white-space: nowrap; } .c09-st .rf-status { font-size: 13.5px; } .c09-st span:last-child { font-size: 12.5px; color: var(--rf-muted); }
.c09-clk { padding-left: 14px; border-left: 1px solid var(--rf-line); } .c09-clk [data-rf="elapsed"] { font-size: 20px; font-weight: 650; line-height: 1.1; font-variant-numeric: tabular-nums; letter-spacing: .01em; }
.c09-model { display: inline-flex; align-items: center; gap: 7px; padding: 5px 11px 5px 9px; border: 1px solid #bfc3dc; border-radius: 9px; background: var(--rf-wash); font-size: 13px; width: fit-content; }
.c09-model:hover { border-color: var(--rf-accent); background: #fff; } .c09-model .rf-ic { color: #0e8493; }
.c09-model .rf-model-n { font-weight: 650; } .c09-model .rf-model-r { color: var(--rf-muted); font-size: 12px; }
.c09-skills { display: flex; align-items: center; gap: 4px; }
.c09-skills .rf-skill-mono { width: 26px; height: 26px; font-size: 12px; background: var(--rf-accent); }
.c09-skills .rf-skill.is-available .rf-skill-mono { background: transparent; color: var(--rf-muted); }
.c09-skills .rf-skill.is-queued .rf-skill-mono { box-shadow: inset 0 0 0 1.5px var(--rf-accent); color: var(--rf-accent); }
.c09-skills .rf-skill:hover .rf-skill-mono { box-shadow: 0 0 0 2px #fff, 0 0 0 4px var(--rf-accent); }
.c09-sep { width: 1px; height: 18px; background: var(--rf-line); margin: 0 5px; }
.c09-pill { margin-left: auto; flex: 1 1 300px; max-width: 580px; min-width: 0; display: flex; align-items: center; gap: 10px; padding: 7px 8px 7px 14px; border-radius: 10px; background: var(--c09-coral); color: #2a1020; text-align: left; transition: filter .15s, box-shadow .15s; }
.c09-pill:hover { filter: brightness(1.05); box-shadow: 0 3px 10px rgba(242, 106, 75, .4); }
.c09-pill-t { flex: 1; min-width: 0; display: block; line-height: 1.28; font-size: 12.5px; }
.c09-pill-t .c09-pill-q { display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2; overflow: hidden; white-space: normal; } .c09-pill-t b { font-size: 12.5px; font-weight: 700; margin-right: 6px; }
.c09-pill-n { flex: none; min-width: 24px; height: 24px; border-radius: 12px; display: grid; place-items: center; background: #2a1020; color: #fff; font-size: 12px; font-weight: 700; }
.c09-pill.is-done { background: #e2f3ea; box-shadow: inset 0 0 0 1.5px #8bc6a6; color: #123b27; } .c09-pill.is-done .c09-pill-n { background: #1c7650; }

/* ---------- stage, sheet, footer ---------- */
.c09-stage { position: absolute; left: 0; right: 0; top: 108px; bottom: 28px; background: #e9ebf6; }
.c09-stage.has-hint .c09-sheet { top: 50px; }
.c09-hintbar { position: absolute; left: 10px; right: 10px; top: 7px; height: 36px; display: flex; align-items: center; gap: 10px; padding: 0 6px 0 12px; border: 1.5px dashed #e0907a; border-radius: 10px; background: #fff6f2; color: #4a1c10; font-size: 13px; }
.c09-hintbar[hidden] { display: none; } .c09-hint-ic { flex: none; display: grid; place-items: center; width: 22px; height: 22px; border-radius: 6px; background: var(--c09-coral); color: #2a1020; } .c09-hint-ic .rf-ic { vertical-align: 0; }
.c09-hint-t { flex: 1; min-width: 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; } .c09-hint-t b { font-weight: 700; margin-right: 4px; }
.c09-hintbar .c09-btn { border-color: #e0907a; } .c09-hintbar .c09-btn:hover { border-color: #b8431f; background: #fff; }
.c09-hint-x { flex: none; display: grid; place-items: center; width: 28px; height: 28px; border-radius: 7px; color: #6b2a18; } .c09-hint-x:hover { background: rgba(242, 106, 75, .2); }
.c09-sheet { position: absolute; left: 10px; top: 10px; bottom: 10px; right: var(--c09-sr, 10px); background: #fff; border-radius: 12px; box-shadow: 0 1px 2px rgba(34, 36, 80, .14), 0 10px 28px rgba(34, 36, 80, .08); overflow: hidden; }
.c09-sheet::before { content: ""; position: absolute; left: 0; right: 0; top: 0; height: 3px; background: var(--mc); z-index: 3; transition: background .2s; }
.c09-foot { position: absolute; left: 0; right: 0; bottom: 0; height: 28px; display: flex; align-items: center; gap: 22px; padding: 0 14px; background: var(--c09-chrome); font-size: 12px; color: #444868; white-space: nowrap; z-index: 4; }
.c09-foot b { font-weight: 650; color: var(--c09-ink); margin-right: 5px; } .c09-hint { overflow: hidden; text-overflow: ellipsis; }
.c09-foot kbd { font: 600 12px var(--rf-mono); padding: 0 5px; border: 1px solid #a2a7c4; border-bottom-width: 2px; border-radius: 4px; background: #eef0f9; color: #2b2e4a; }
.c09-fcount { margin-left: auto; font-weight: 600; color: var(--c09-ink); } .c09-sim { flex: none; }

/* ---------- panes (shared by the sheet, the windows and the real pop-out) ---------- */
.c09-pane { position: absolute; inset: 0; display: flex; flex-direction: column; container-type: inline-size; container-name: c09p; background: #fff; color: var(--c09-ink); }
.c09-pane[hidden] { display: none !important; }
.c09-sheet .c09-pane:not([hidden]) { animation: c09-fade .18s ease-out; } @keyframes c09-fade { from { opacity: .0; transform: translateY(4px); } to { opacity: 1; transform: none; } }
.c09-phead { flex: none; display: flex; align-items: center; gap: 14px; padding: 16px 26px 13px; border-bottom: 1px solid var(--rf-line); }
.c09-phead > div { flex: 1; min-width: 0; } .c09-phead h2 { font-size: 18px; font-weight: 650; line-height: 1.2; } .c09-phead p { font-size: 13px; color: var(--rf-muted); margin-top: 1px; }
.c09-pico { width: 34px; height: 34px; border-radius: 10px; background: var(--mc); color: var(--mi, #fff); display: grid; place-items: center; flex: none; } .c09-pico .rf-ic { vertical-align: 0; }
.c09-tearbtn { display: inline-flex; align-items: center; gap: 7px; padding: 6px 12px; border-radius: 8px; border: 1.5px dashed #8f94b8; background: #fff; font-size: 12.5px; font-weight: 600; color: #34385a; }
.c09-tearbtn:hover { border-color: var(--c09-coral); background: #fff4f1; color: #7a2a14; }
.c09-win .c09-phead { display: none; }
.c09-scroll { flex: 1; min-height: 0; overflow: auto; padding: 20px 26px 28px; font-size: 13.5px; line-height: 1.5; }
.c09-win .c09-scroll { padding: 14px 16px 20px; }
.c09-pane h3 { font-size: 14.5px; font-weight: 650; line-height: 1.3; margin: 0 0 8px; } .c09-pane h4 { font-size: 14px; font-weight: 650; }
.c09-pane .muted, .c09-pane p.muted { color: var(--rf-muted); } .c09-pane p + p { margin-top: 6px; }
.c09-pane code { background: var(--rf-wash2); padding: 0 4px; border-radius: 4px; font-size: 12.5px; }
.c09-pane .rf-diff code, .c09-pane .rf-diff-head code { background: none; padding: 0; }
.c09-lead { font-size: 17px; line-height: 1.4; font-weight: 600; max-width: 62ch; margin: 0 0 16px; }
.c09-cols { display: grid; gap: 0 32px; align-items: start; } .c09-cols > * { min-width: 0; }
.c09-card { border: 1px solid var(--rf-line); border-radius: 11px; padding: 14px 16px; background: var(--rf-wash); margin: 0 0 14px; }
.c09-card h3 { margin-bottom: 6px; }
.c09-section { margin: 0 0 20px; } .c09-section > h3 { margin-bottom: 8px; }
.c09-btn { display: inline-flex; align-items: center; gap: 6px; padding: 6px 12px; border-radius: 8px; border: 1px solid #b9bcd3; background: #fff; font-size: 12.5px; font-weight: 600; white-space: nowrap; }
.c09-btn:hover { border-color: var(--rf-accent); } .c09-btn.is-on { background: var(--rf-accent); border-color: var(--rf-accent); color: #fff; } .c09-btn.sm { padding: 4px 10px; } .c09-btn[aria-disabled="true"] { opacity: .55; }
.c09-cta { display: inline-flex; align-items: center; gap: 7px; padding: 8px 14px; border-radius: 9px; background: #8148d1; color: #fff; font-weight: 650; font-size: 13px; } .c09-cta:hover { filter: brightness(1.1); }
.c09-linkbtn { color: var(--rf-accent); font-weight: 600; text-decoration: underline; text-underline-offset: 3px; font-size: 13px; }
.c09-tag { display: inline-block; padding: 1px 9px; border-radius: 999px; font-size: 12px; font-weight: 650; background: var(--rf-wash2); color: #3d4160; white-space: nowrap; }
.c09-tag.t-now { background: #fddcd3; color: #7a2410; } .c09-tag.t-soon { background: #fff1cc; color: #5e4300; } .c09-tag.t-later { background: var(--rf-wash2); color: #3d4160; }
.c09-tag.t-live { background: #e0e9fb; color: #1b4a9e; } .c09-tag.t-ok { background: #d9efe3; color: #14573a; } .c09-tag.t-stop { background: #fadcd7; color: #8a2418; } .c09-tag.t-next { background: #e3e4f6; color: #2e3180; }

/* run */
.c09-run { grid-template-columns: 1fr; }
.c09-now { --tone: var(--rf-live); display: flex; align-items: center; gap: 20px; padding: 16px 20px; margin: 0 0 20px; border-radius: 12px; background: var(--rf-wash); border: 1px solid var(--rf-line); border-left: 5px solid var(--tone); }
.c09-now.t-stop { --tone: var(--rf-bad); } .c09-now.t-ok { --tone: var(--rf-ok); }
.c09-now-t { flex: 1; min-width: 0; } .c09-kicker { font-weight: 650; font-size: 12.5px; color: var(--tone); }
.c09-now h3 { font-size: 19px; line-height: 1.25; margin: 2px 0 3px; } .c09-now p { color: var(--rf-muted); max-width: 60ch; }
.c09-bigclock { flex: none; text-align: right; } .c09-bigclock [data-rf="elapsed"] { display: block; font-size: 36px; font-weight: 600; line-height: 1.05; font-variant-numeric: tabular-nums; }
.c09-bigclock small { font-size: 12px; color: var(--rf-muted); }
.c09-steps { display: grid; margin: 0 0 6px; } .c09-steps li { position: relative; display: grid; grid-template-columns: 28px 1fr; gap: 0 12px; padding-bottom: 12px; } .c09-steps li:last-child { padding-bottom: 0; }
.c09-steps li::before { content: ""; position: absolute; left: 13px; top: 28px; bottom: 0; width: 2px; background: var(--rf-line); } .c09-steps li:last-child::before { display: none; } .c09-steps li.s-done::before { background: var(--rf-ok); }
.c09-sn { position: relative; z-index: 1; width: 28px; height: 28px; border-radius: 50%; display: grid; place-items: center; font-size: 12px; font-weight: 700; border: 2px solid #c3c6dc; background: #fff; color: var(--rf-muted); }
.c09-sn .rf-ic { vertical-align: 0; } .s-done .c09-sn { background: var(--rf-ok); border-color: var(--rf-ok); color: #fff; }
.s-current .c09-sn { background: var(--rf-live); border-color: var(--rf-live); color: #fff; box-shadow: 0 0 0 4px rgba(43, 108, 223, .2); } .s-stopped .c09-sn { background: var(--rf-bad); border-color: var(--rf-bad); color: #fff; box-shadow: 0 0 0 4px rgba(184, 49, 36, .16); }
.s-notreached .c09-sn { border-style: dashed; }
.c09-sb b { display: block; font-size: 13.5px; font-weight: 600; line-height: 1.3; padding-top: 4px; } .c09-sb span { display: block; font-size: 12.5px; color: var(--rf-muted); line-height: 1.35; }
.s-pending .c09-sb b, .s-notreached .c09-sb b { color: var(--rf-muted); font-weight: 500; }
.c09-log li { display: grid; grid-template-columns: 50px 1fr; gap: 10px; padding: 5px 0; border-bottom: 1px solid var(--rf-line); font-size: 13px; line-height: 1.4; }
.c09-log time { font: 600 12.5px var(--rf-mono); color: var(--rf-muted); padding-top: 1px; }
.c09-last b { font-family: var(--rf-mono); font-size: 13px; }
.c09-older { background: #fff; border-style: dashed; border-color: #a9adc9; } .c09-older-h { display: flex; align-items: center; gap: 10px; margin-bottom: 4px; } .c09-older-h h3 { flex: 1; margin: 0; }
.c09-mdiff { margin-top: 10px; border: 1px solid var(--rf-line); border-radius: 8px; overflow: hidden; font: 12.5px/1.55 var(--rf-mono); background: #fff; }
.c09-mdiff > code { display: block; padding: 4px 10px; background: var(--rf-wash2); border-radius: 0; font-weight: 600; } .c09-mdiff > code b { margin-left: 8px; font-weight: 600; color: var(--rf-ok); }
.c09-mdiff div { display: grid; grid-template-columns: 22px 1fr; white-space: pre; } .c09-mdiff div i { font-style: normal; text-align: center; color: var(--rf-muted); } .c09-mdiff div code { background: none; padding: 0; overflow: hidden; }
.c09-mdiff div.add { background: var(--rf-add); } .c09-mdiff div.del { background: var(--rf-del); }
.c09-older .c09-log { margin-top: 8px; }
.c09-pane .rf-metric { padding: 5px 0; border-bottom: 1px solid var(--rf-line); } .c09-pane .rf-metric:last-child { border-bottom: 0; }

/* evidence */
.c09-verdict { display: flex; align-items: center; gap: 10px; padding: 11px 14px; margin: 0 0 18px; border-radius: 10px; font-size: 14px; border: 1px solid; }
.c09-verdict.t-ok { background: #e4f4ec; border-color: #a5d6bc; color: #14573a; } .c09-verdict.t-stop { background: #fbe9e6; border-color: #efb5ac; color: #8a2418; } .c09-verdict.t-live { background: #e6eefc; border-color: #b3cbf3; color: #1b4a9e; }
.c09-evtabs { display: flex; gap: 3px; padding: 3px; background: var(--rf-wash2); border-radius: 9px; margin: 0 0 16px; width: fit-content; max-width: 100%; }
.c09-evtabs button { padding: 6px 13px; border-radius: 7px; font-weight: 600; font-size: 13px; color: #454a68; white-space: nowrap; } .c09-evtabs button:hover { background: rgba(255, 255, 255, .6); }
.c09-evtabs button[aria-selected="true"] { background: #fff; color: var(--c09-ink); box-shadow: 0 1px 3px rgba(34, 36, 80, .25); }
.c09-ev-sec { display: none; min-width: 0; margin: 0 0 22px; }
.c09-ev[data-tab="checks"] [data-sec="checks"], .c09-ev[data-tab="diff"] [data-sec="diff"], .c09-ev[data-tab="proof"] [data-sec="proof"] { display: block; }
.c09-kv { display: grid; grid-template-columns: auto 1fr; gap: 3px 14px; margin: 0 0 12px; } .c09-kv dt { color: var(--rf-muted); } .c09-kv dd { margin: 0; font-weight: 550; }
.c09-kv dd.s-pass { color: var(--rf-ok); } .c09-kv dd.s-not_run, .c09-kv dd.s-pending { color: var(--rf-warn); }
.c09-fine { font-size: 12.5px; color: var(--rf-muted); margin-top: 8px; }
.c09-proofs { display: grid; gap: 8px; margin: 8px 0 14px; } .c09-pf { border: 1px solid var(--rf-line); border-radius: 9px; padding: 8px 12px; background: var(--rf-wash); } .c09-pf b { display: block; font-size: 12.5px; }
.c09-pf.bad { border-color: #efb5ac; background: #fdf1ef; } .c09-pf.good { border-color: #a5d6bc; background: #eef8f2; } .c09-pf.none { border-style: dashed; background: #fff; color: var(--rf-muted); }
.c09-ba { display: grid; gap: 8px; margin-top: 8px; } .c09-ba > div { border: 1px solid var(--rf-line); border-radius: 9px; padding: 9px 12px; } .c09-ba b { display: block; margin-bottom: 2px; }
.c09-ba .bad { border-color: #efb5ac; background: #fdf1ef; } .c09-ba .good { border-color: #a5d6bc; background: #eef8f2; } .c09-ba .none { border-style: dashed; color: var(--rf-muted); }
.c09-fchips { display: flex; flex-wrap: wrap; gap: 6px; margin: 8px 0 10px; }
.c09-fchip { display: inline-flex; align-items: baseline; gap: 6px; padding: 4px 10px; border: 1px solid #c3c6dc; border-radius: 8px; background: #fff; font-size: 12.5px; }
.c09-fchip:hover { border-color: var(--rf-accent); } .c09-fchip[aria-pressed="true"] { background: #8148d1; border-color: #8148d1; color: #fff; }
.c09-fchip code { background: none; padding: 0; font-weight: 600; } .c09-fchip small { font-size: 12px; opacity: .85; font-family: var(--rf-mono); }
.c09-diffbar { display: flex; flex-wrap: wrap; gap: 8px 14px; align-items: center; margin: 0 0 6px; } .c09-diffbar .muted { flex: 1 1 260px; }
.c09-seg { display: inline-flex; padding: 2px; border-radius: 8px; background: var(--rf-wash2); } .c09-seg button { padding: 3px 10px; border-radius: 6px; font-size: 12.5px; font-weight: 600; color: #454a68; } .c09-seg button[aria-pressed="true"] { background: #fff; color: var(--c09-ink); box-shadow: 0 1px 2px rgba(34, 36, 80, .25); }
.c09-skf { display: flex; flex-wrap: wrap; gap: 6px; margin: 0 0 10px; } .c09-skf .rf-skill[aria-pressed="true"] { border-color: var(--rf-accent); background: var(--rf-wash2); }
.c09-pane .rf-test code { background: none; padding: 0; } .c09-pane .rf-diff { margin-bottom: 10px; }
.c09-pane .rf-dl code, .c09-pane .rf-sl code { white-space: pre-wrap; overflow-wrap: anywhere; overflow: visible; min-width: 0; }
.c09-pane .rf-diff-head { flex-wrap: wrap; } .c09-pane .rf-diff-head code { min-width: 0; overflow-wrap: anywhere; }
.c09-pane .rf-tag, .c09-pane .rf-diff-status, .c09-pane .rf-diff-partial, .c09-pane .rf-msg-w, .c09-pane .rf-hunk-head { font-size: 12px; }
.c09-pane .rf-skill-mono, .rf-pop .rf-skill-mono, .rf-pop .rf-model-row em { font-size: 12px; }
.c09-dv-s, .c09-seg-note { display: none; } .c09-dv[data-split="1"] .c09-dv-s { display: block; } .c09-dv[data-split="1"] .c09-dv-u { display: none; }
.c09-seg-note { font-size: 12.5px; color: var(--rf-muted); }

/* decisions */
.c09-dgrid { display: grid; gap: 24px 32px; align-items: start; grid-template-columns: 1fr; }
.c09-dmain { --rf-accent: #c2401d; border: 1.5px solid #f0b8a8; background: #fff8f5; border-radius: 14px; padding: 20px 24px 22px; }
.c09-dmain-h { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 12px; } .c09-pane .c09-dq { font-size: 22px; line-height: 1.27; font-weight: 650; max-width: 36ch; margin: 10px 0 10px; }
.c09-why { color: #4a4e6a; max-width: 62ch; margin: 0 0 6px; }
.c09-dmain .rf-checklist { margin: 14px 0 6px; gap: 6px; } .c09-dmain .rf-checklist li { font-size: 13.5px; grid-template-columns: 20px auto 1fr; }
.c09-dmain .rf-options { grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 10px; margin-top: 16px; }
.c09-dmain .rf-opt { padding: 12px 15px; border-radius: 10px; border: 1.5px solid #d6c3bc; background: #fff; align-content: start; }
.c09-dmain .rf-opt:hover { border-color: var(--rf-accent); box-shadow: 0 2px 8px rgba(194, 64, 29, .15); } .c09-dmain .rf-opt.is-rec { border-color: #e69b87; }
.c09-dmain .rf-opt.is-chosen { background: var(--rf-accent); border-color: var(--rf-accent); } .c09-dmain .rf-opt-l { font-size: 14px; }
.c09-dmain .rf-opt-l em { display: block; margin: 1px 0 0; font-size: 12px; } .c09-dmain .rf-opt-h { margin-top: 2px; }
.c09-dmain .rf-answered { font-size: 13px; color: #3d4160; }
.c09-queue h3 { margin-bottom: 10px; } .c09-q { border: 1px solid var(--rf-line); border-radius: 11px; padding: 13px 15px; margin: 0 0 12px; background: #fff; }
.c09-q-h { display: flex; align-items: center; gap: 8px; margin-bottom: 4px; font-size: 12.5px; } .c09-q h4 { line-height: 1.35; margin-bottom: 3px; }
.c09-qopts { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; } .c09-ans { margin-top: 8px; font-size: 12.5px; color: var(--rf-muted); }

.c09-evsum { margin-top: 16px; border: 1.5px dashed #a9adc9; border-radius: 12px; padding: 14px 16px 6px; background: #fff; } .c09-evsum.is-away { padding-bottom: 14px; }
.c09-evsum-h { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 10px; } .c09-evsum.is-away .c09-evsum-h { margin-bottom: 0; } .c09-evsum-h > div { flex: 1; min-width: 0; } .c09-evsum-h h3 { margin: 0; font-size: 14px; } .c09-evsum-h p { font-size: 13px; }
.c09-evsum-b { flex: none; display: inline-flex; align-items: center; gap: 14px; }
.c09-evsum .c09-verdict { margin: 0 0 10px; padding: 8px 12px; font-size: 13.5px; } .c09-evsum .c09-kv { grid-template-columns: 92px 1fr; gap: 6px 12px; margin: 0 0 8px; font-size: 13px; line-height: 1.4; } .c09-evsum .c09-kv dd { font-weight: 600; } .c09-evsum .c09-kv dd .muted { font-weight: 400; }

/* project, skills, model, chat */
.c09-notes li { display: grid; gap: 2px; padding: 8px 0; border-bottom: 1px solid var(--rf-line); } .c09-notes li > span { font-size: 12.5px; color: var(--rf-muted); }
.c09-kind { display: inline-block; font-size: 12px; font-weight: 700; padding: 0 7px; border-radius: 4px; margin-right: 7px; background: var(--rf-wash2); color: #3d4160; vertical-align: 1px; }
.c09-kind.k-fact { background: #d9efe3; color: #14573a; } .c09-kind.k-hypothesis { background: #fff1cc; color: #5e4300; } .c09-kind.k-rejected { background: #fadcd7; color: #8a2418; } .c09-kind.k-issue { background: #fddcd3; color: #7a2410; } .c09-kind.k-preference { background: #e3e4f6; color: #2e3180; }
.c09-bul { list-style: disc; padding-left: 20px; } .c09-bul li { margin: 3px 0; }
.c09-files h4 { margin: 12px 0 4px; font-size: 12.5px; color: var(--rf-muted); } .c09-files h4:first-child { margin-top: 0; }
.c09-file { display: flex; flex-wrap: wrap; align-items: baseline; gap: 2px 10px; padding: 4px 0; border-bottom: 1px solid var(--rf-line); font-size: 13px; } .c09-file code { background: none; padding: 0; font-size: 12.5px; flex: 1 1 auto; }
.c09-fs { font-size: 12px; font-weight: 600; white-space: nowrap; } .c09-fs.s-A, .c09-fs.s-M { color: var(--rf-ok); } .c09-fs.s-p { color: var(--rf-muted); font-weight: 500; font-style: italic; } .c09-fs.s-o { color: var(--rf-bad); } .c09-fl { font-size: 12px; color: var(--rf-muted); }
.c09-file small { flex-basis: 100%; font-size: 12px; color: var(--rf-muted); }
.c09-sklist { display: grid; gap: 10px; }
.c09-sk { display: grid; grid-template-columns: 30px 1fr auto; gap: 0 12px; align-items: start; padding: 12px 14px; border: 1px solid var(--rf-line); border-radius: 11px; background: #fff; }
.c09-sk.is-applied { background: var(--rf-wash); } .c09-sk:not(.is-applied) { border-style: dashed; }
.c09-sk .rf-skill-mono { width: 30px; height: 30px; font-size: 12px; } .c09-sk:not(.is-applied) .rf-skill-mono { background: transparent; color: var(--rf-muted); box-shadow: inset 0 0 0 1.5px #a9adc9; }
.c09-sk-n { font-weight: 650; font-size: 14px; text-decoration: underline; text-decoration-color: #a9adc9; text-underline-offset: 3px; } .c09-sk-n:hover { text-decoration-color: var(--rf-accent); color: var(--rf-accent); }
.c09-sk p { font-size: 13px; } .c09-sk-st { font-size: 12px; font-weight: 650; color: var(--rf-ok); white-space: nowrap; padding-top: 2px; }
.c09-models { display: grid; gap: 12px; grid-template-columns: 1fr; }
.c09-mcard { display: grid; gap: 6px; align-content: start; padding: 14px 16px; border: 1px solid var(--rf-line); border-radius: 12px; background: #fff; } .c09-mcard.is-next { border-color: var(--rf-accent); box-shadow: inset 0 0 0 1px var(--rf-accent); }
.c09-mcard header { display: flex; align-items: baseline; gap: 10px; flex-wrap: wrap; } .c09-mcard h3 { margin: 0; font-size: 16px; } .c09-msize { font-size: 12.5px; color: var(--rf-muted); }
.c09-mtags { display: flex; flex-wrap: wrap; gap: 6px; min-height: 1px; } .c09-meters { display: flex; gap: 18px; font-size: 12.5px; color: var(--rf-muted); } .c09-mcard .c09-btn { justify-self: start; margin-top: 4px; }
.c09-chatwrap { max-width: 720px; margin: 0 auto; } .c09-chatfoot { flex: none; padding: 10px 26px 14px; border-top: 1px solid var(--rf-line); background: #fff; } .c09-win .c09-chatfoot { padding: 10px 14px 12px; }
.c09-chatfoot .rf-chatform { max-width: 720px; margin: 0 auto; }
.c09-pane .rf-thread { gap: 12px; } .c09-pane .rf-msg { max-width: 88%; } .c09-pane .rf-msg p { padding: 9px 12px; font-size: 13.5px; border-radius: 12px; }
.c09-pane .rf-msg.from-you p { background: var(--rf-accent); } .c09-pane .rf-msg:not(.from-you) p { background: var(--rf-wash2); }

/* ---------- torn-off windows ---------- */
.c09-winlayer { position: absolute; inset: 0; pointer-events: none; z-index: 30; }
.c09-win { position: absolute; display: flex; flex-direction: column; min-width: 340px; min-height: 240px; background: #fff; border: 1px solid var(--c09-edge); border-radius: 12px; overflow: hidden; pointer-events: auto;
  box-shadow: 0 24px 60px rgba(34, 36, 80, .32), 0 3px 8px rgba(34, 36, 80, .16); animation: c09-in .17s cubic-bezier(.2, .9, .3, 1); transition: transform .16s cubic-bezier(.3, .8, .2, 1), opacity .16s; outline: none; }
.c09-win:focus-visible { outline: none; border-color: #6c719a; }
@keyframes c09-in { from { opacity: 0; transform: scale(.94); } to { opacity: 1; transform: none; } }
.c09-win.is-docking { transform: scale(.22); opacity: .92; box-shadow: 0 0 0 5px var(--c09-coral), 0 12px 30px rgba(242, 106, 75, .45); }
.c09-win.is-flash { animation: c09-flash .7s ease-out; } @keyframes c09-flash { 0% { box-shadow: 0 0 0 0 rgba(242, 106, 75, .8), 0 24px 60px rgba(34, 36, 80, .32); } 100% { box-shadow: 0 0 0 16px rgba(242, 106, 75, 0), 0 24px 60px rgba(34, 36, 80, .32); } }
.c09-wbar { flex: none; display: flex; align-items: center; gap: 10px; height: 38px; padding: 0 8px 0 12px; background: var(--c09-chrome); box-shadow: inset 0 3px 0 var(--mc); cursor: grab; touch-action: none; user-select: none; -webkit-user-select: none; }
.c09-wbar:active { cursor: grabbing; }
.c09-wdots { display: inline-flex; gap: 5px; } .c09-wdots i { width: 9px; height: 9px; border-radius: 50%; background: #a4a9c6; }
.c09-wtitle { flex: 1; min-width: 0; display: flex; align-items: center; gap: 7px; font-weight: 650; font-size: 13px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; } .c09-wtitle .rf-ic { color: #3d4160; }
.c09-wtitle small { font-weight: 500; font-size: 12px; color: #4a4f6e; }
.c09-wdock { display: inline-flex; align-items: center; gap: 6px; padding: 4px 10px; border-radius: 7px; background: #fff; border: 1px solid #a9adc9; font-size: 12.5px; font-weight: 600; white-space: nowrap; } .c09-wdock:hover { border-color: var(--c09-coral); background: #fff4f1; }
.c09-wbody { position: relative; flex: 1; min-height: 0; }
.c09-rz { position: absolute; z-index: 5; touch-action: none; } .c09-rz-e { right: 0; top: 38px; bottom: 18px; width: 7px; cursor: ew-resize; } .c09-rz-w { left: 0; top: 38px; bottom: 18px; width: 7px; cursor: ew-resize; } .c09-rz-s { bottom: 0; left: 0; right: 18px; height: 7px; cursor: ns-resize; }
.c09-rz-se { right: 0; bottom: 0; width: 18px; height: 18px; cursor: nwse-resize; background: linear-gradient(135deg, transparent 0 55%, #9a9fc0 55% 62%, transparent 62% 72%, #9a9fc0 72% 79%, transparent 79%); }

/* ---------- real pop-out window ---------- */
.c09-pwin { position: absolute; inset: 0; display: flex; flex-direction: column; background: #fff; font-size: 13px; color: var(--c09-ink); }
.c09-pw-head { flex: none; display: flex; align-items: center; gap: 18px; height: 50px; padding: 0 18px; background: var(--c09-chrome); box-shadow: inset 0 3px 0 #8148d1; white-space: nowrap; }
.c09-pw-head b { font-size: 14px; } .c09-pw-head [data-rf="elapsed"] { font-weight: 650; font-size: 17px; font-variant-numeric: tabular-nums; } .c09-pw-head .c09-pw-step { color: #3d4160; font-size: 12.5px; } .c09-pw-head .rf-status { font-size: 13px; }
.c09-pwin .c09-pane { position: relative; inset: auto; flex: 1; min-height: 0; }
.c09-pw-foot { flex: none; display: flex; flex-wrap: wrap; align-items: center; gap: 8px 14px; padding: 11px 18px; background: #fff8f5; border-top: 1.5px solid #f0b8a8; --rf-accent: #c2401d; }
.c09-pw-foot .c09-pw-q { flex: 1 1 280px; min-width: 0; display: grid; line-height: 1.3; } .c09-pw-foot .c09-pw-q b { font-size: 12.5px; color: #7a2410; } .c09-pw-foot .c09-pw-q span { font-weight: 600; }
.c09-pw-foot .c09-qopts { margin: 0; } .c09-pw-foot .c09-btn { border-color: #d6a597; } .c09-pw-foot .c09-btn:hover { border-color: var(--rf-accent); background: #fff; } .c09-pw-foot .c09-ans { margin: 0; flex: 1 1 100%; }

/* ---------- wide panes lay out in columns (the sheet), narrow ones stack (windows) ---------- */
@container c09p (min-width: 900px) {
  .c09-run { grid-template-columns: minmax(0, 1.45fr) minmax(320px, 1fr); }
  .c09-cols.three { grid-template-columns: repeat(3, minmax(0, 1fr)); } .c09-cols.two { grid-template-columns: minmax(0, 1.2fr) minmax(0, 1fr); }
  .c09-evtabs { display: none; }
  .c09-ev { display: grid; grid-template-columns: minmax(380px, 460px) minmax(0, 1fr); grid-template-areas: "v v" "c d" "p d"; gap: 0 30px; align-items: start; }
  .c09-ev .c09-verdict { grid-area: v; } .c09-ev .c09-ev-sec { display: block !important; } .c09-ev [data-sec="checks"] { grid-area: c; } .c09-ev [data-sec="proof"] { grid-area: p; } .c09-ev [data-sec="diff"] { grid-area: d; }
  .c09-dgrid { grid-template-columns: minmax(0, 1.65fr) minmax(300px, 1fr); }
  .c09-models { grid-template-columns: repeat(2, minmax(0, 1fr)); } .c09-sklist.two { grid-template-columns: 1fr; }
}
@container c09p (max-width: 899px) { .c09-cols > * + * { margin-top: 8px; } }
/* side by side needs room: when the diff itself is narrow (a small window, or the docked 1100px layout), fall back to unified and say so */
.c09-ev-sec[data-sec="diff"] { container-type: inline-size; container-name: c09d; }
@container c09d (max-width: 659px) {
  .c09-seg { display: none; } .c09-seg-note { display: inline; } .c09-dv[data-split="1"] .c09-dv-s { display: none; } .c09-dv[data-split="1"] .c09-dv-u { display: block; }
}
@container c09p (max-width: 640px) {
  .c09-now { flex-direction: column; align-items: flex-start; gap: 8px; } .c09-bigclock { text-align: left; } .c09-bigclock [data-rf="elapsed"] { font-size: 30px; } .c09-pane .c09-dq { font-size: 19px; } .c09-lead { font-size: 15.5px; }
  .c09-dmain { padding: 16px 16px 18px; } .c09-sk { grid-template-columns: 30px 1fr; } .c09-sk > .c09-btn, .c09-sk > .c09-sk-st { grid-column: 2; justify-self: start; margin-top: 6px; }
}
@container rf (max-width: 1250px) {
  .c09-bar { gap: 10px; padding: 0 12px; } .c09-proj { flex-basis: 132px; } .c09-pill { padding: 4px 8px 4px 11px; gap: 8px; } .c09-pill-t { line-height: 1.2; } .c09-pill-t .c09-pill-q { -webkit-line-clamp: 3; } .c09-st span:last-child, .c09-clk .c09-cap { font-size: 12px; } .c09-pop-long { display: none; } .c09-pop-short { display: inline; }
  .c09-skills .rf-skill-mono { width: 24px; height: 24px; } .c09-skills { gap: 3px; } .c09-mrev { display: none; } .c09-clk { padding-left: 12px; } .c09-pill { flex-basis: 220px; }
  .c09-hint + .c09-hint, .c09-hint-2 { display: none; } .c09-tab { padding: 0 7px; gap: 5px; } .c09-tab-ic { width: 18px; height: 18px; } .c09-scroll { padding: 18px 20px 24px; } .c09-phead { padding: 14px 20px 12px; }
  .c09-chrome { gap: 8px; padding: 0 8px; } .c09-strip { padding: 0 8px; } .c09-popbtn { padding: 0 10px 0 8px; }
}
@media (prefers-reduced-motion: reduce) { .c09-win, .c09-tab, .c09-tab-tip, .c09-sheet .c09-pane { animation: none !important; transition: none !important; } }
`,
  mount: function (root, ctx) {
    var esc = ctx.esc, ui = ctx.ui, icon = ctx.icon, doc = ctx.doc;
    var CHROME_H = 48, BAR_H = 60, FOOT_H = 28, STAGE_TOP = CHROME_H + BAR_H, TEAR = 40, MAX = 2, GAP = 2;
    var MODS = {
      run: { label: 'Run', title: 'Active run', ic: 'play', c: '#2b6cdf', mi: '#fff', sub: 'Run #42 on branch rockflow/run-42-waitlist', size: [560, 560] },
      evidence: { label: 'Evidence', title: 'Results and evidence', ic: 'evidence', c: '#8148d1', mi: '#fff', sub: 'Checks, diff and proof against main', size: [620, 580] },
      decisions: { label: 'Decisions', title: 'Decisions', ic: 'decision', c: '#f26a4b', mi: '#2a1020', sub: 'What is waiting for you, most urgent first', size: [520, 560] },
      project: { label: 'Project', title: 'Project', ic: 'project', c: '#2a8f5c', mi: '#fff', sub: 'Tideline Ferry: the brief, what we know and the files', size: [560, 560] },
      skills: { label: 'Skills', title: 'Skills', ic: 'skill', c: '#d79a0a', mi: '#2a1d05', sub: 'What shapes this run, and what you can add to the next one', size: [520, 540] },
      model: { label: 'Model', title: 'Model', ic: 'model', c: '#0e93a3', mi: '#fff', sub: 'Who writes the change and who reviews it', size: [520, 540] },
      chat: { label: 'Chat', title: 'Chat', ic: 'chat', c: '#6b7390', mi: '#fff', sub: 'Ask about this run. Replies here are simulated.', size: [390, 500] }
    };
    var order = ['run', 'evidence', 'decisions', 'project', 'skills', 'model', 'chat'];
    var active = 'run', rover = 'run', mru = ['run'];
    var wins = {}, panes = {}, tabs = {}, zTop = 10, popH = null;
    var ST = { evTab: 'checks', evFile: '', skillFocus: '', olderOpen: false, split: false };
    var D = null, WD = null, RZ = null, justDragged = false, dblGuard = 0, lastView = null, barCache = '', footCache = '', hintOn = !ctx.static, PARK_GAP = 12;

    /* ---------- small html helpers ---------- */
    function tag(cls, text) { return '<span class="c09-tag ' + cls + '">' + esc(text) + '</span>'; }
    function bars(n) { var o = ''; for (var i = 1; i <= 5; i++) o += '<i class="' + (i <= n ? 'on' : '') + '"></i>'; return '<span class="rf-bars" role="img" aria-label="' + n + ' of 5">' + o + '</span>'; }
    function li(arr, cls) { return '<ul class="' + (cls || 'c09-bul') + '">' + arr.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul>'; }
    function frame() { var s = ctx.size(); return s.w ? s : { w: 1440, h: 900 }; }
    /* Panes are re-rendered with innerHTML. Remember which control inside had keyboard focus and give it back to its twin afterwards. */
    var FOCUS_ATTRS = ['data-act', 'data-skill', 'data-option', 'data-decision', 'data-model', 'data-c09-ev', 'data-c09-file', 'data-c09-split', 'data-c09-focus', 'data-c09-older', 'data-c09-goto', 'data-c09-tear'];
    function focusKey(sc) {
      var rn = sc.getRootNode ? sc.getRootNode() : null, a = rn && rn.activeElement;
      if (!a || a === sc || !sc.contains(a)) return null;
      var sel = a.tagName.toLowerCase(), n = 0;
      FOCUS_ATTRS.forEach(function (k) { if (a.hasAttribute(k)) { sel += '[' + k + '="' + String(a.getAttribute(k)).replace(/["\\]/g, '\\$&') + '"]'; n++; } });
      return n ? { sel: sel, act: a.getAttribute('data-act'), dec: a.getAttribute('data-decision') } : null;
    }
    function restoreFocus(sc, key) {
      if (!key) return;
      var el = sc.querySelector(key.sel);
      if (!el && key.act === 'unanswer' && key.dec) el = sc.querySelector('[data-act="answer"][data-decision="' + key.dec + '"]');
      if (el) { try { el.focus({ preventScroll: true }); } catch (e) { /* ignore */ } }
    }

    /* ---------- pane bodies (pure functions of the view) ---------- */
    function runBody(v) {
      var r = v.run, o = v.older, sc = v.scenario, step = r.step;
      var kicker = sc === 'running' ? 'Working now' : (sc === 'interrupted' ? 'Stopped, waiting for you' : (r.status === 'accepted' ? 'Accepted (simulated)' : 'Ready for your decision'));
      var title = sc === 'ready' ? 'All 7 steps are done' : (sc === 'interrupted' ? 'Stopped at step ' + r.stepNo + ' of 7: ' : 'Step ' + r.stepNo + ' of 7: ') + (sc === 'ready' ? '' : step.label);
      var detail = sc === 'running' ? step.note : (sc === 'interrupted' ? r.cause + ' ' + step.note : r.sentence);
      var clockCap = sc === 'running' ? 'elapsed, still counting' : (sc === 'interrupted' ? 'clock stopped here' : 'total time');
      var now = '<div class="c09-now t-' + v.tone + '"><div class="c09-now-t"><span class="c09-kicker">' + esc(kicker) + '</span><h3>' + esc(title) + '</h3><p>' + esc(detail) + '</p></div><div class="c09-bigclock"><span data-rf="elapsed">' + esc(r.elapsedText) + '</span><small>' + clockCap + '</small></div></div>';
      var steps = '<h3>Seven steps</h3><ol class="c09-steps" data-rf="steps">' + v.steps.map(function (s) {
        var glyph = s.state === 'done' ? icon('check', 14) : (s.state === 'stopped' ? icon('x', 14) : s.n);
        var word = { done: 'done', current: 'in progress', stopped: 'stopped', pending: 'not started', notreached: 'not reached' }[s.state];
        return '<li class="s-' + s.state + '" data-step="' + s.n + '"><span class="c09-sn">' + glyph + '</span><span class="c09-sb"><b>' + esc(s.label) + '<span class="rf-sr"> (' + word + ')</span></b><span>' + esc(s.note) + '</span></span></li>';
      }).join('') + '</ol>';
      var evs = r.events.slice(-6).reverse();
      var log = '<h3 style="margin-top:22px">Recorded events</h3><ul class="c09-log">' + evs.map(function (e) { return '<li><time>' + esc(e.at) + '</time><span>' + esc(e.text) + '</span></li>'; }).join('') + '</ul>';
      var left = '<div>' + now + steps + log + '</div>';
      var older = '<div class="c09-card c09-older"><div class="c09-older-h"><h3>Older run ' + esc(o.num) + '</h3>' + tag('t-stop', o.statusLabel + ' ' + o.stoppedAgo) + '</div><p><b>' + esc(o.title) + '</b></p><p>Stopped at step ' + o.stepNo + ' of 7 after ' + esc(o.elapsedText) + ', written by ' + esc(o.model.name) + '.</p><p class="muted">' + esc(o.cause) + '</p>' +
        '<p style="margin-top:8px"><button type="button" class="c09-linkbtn" data-c09-older aria-expanded="' + ST.olderOpen + '">' + (ST.olderOpen ? 'Hide what it left behind' : 'Show what it left behind') + '</button></p>' +
        (ST.olderOpen ? '<p class="muted" style="margin-top:8px">Last recorded: ' + esc(o.lastRecorded) + '</p><ul class="c09-log">' + o.events.slice().reverse().map(function (e) { return '<li><time>' + esc(RF.fmt.clock(e.t * 1000)) + '</time><span>' + esc(e.text) + '</span></li>'; }).join('') + '</ul>' +
          '<div class="c09-mdiff"><code>' + esc(o.diff.path) + '<b>+' + o.diff.add + ' −' + o.diff.del + '</b></code>' + o.diff.lines.map(function (l) { return '<div class="' + (l[0] === '+' ? 'add' : (l[0] === '-' ? 'del' : '')) + '"><i>' + (l[0] === ' ' ? '' : l[0]) + '</i><code>' + esc(l[1]) + '</code></div>'; }).join('') + '</div><p class="muted" style="margin-top:8px">' + esc(o.evidence) + '</p>' : '') + '</div>';
      var right = '<div><div class="c09-card c09-last"><h3>Last recorded</h3><p><b>' + esc(r.lastRecorded.at) + '</b> ' + esc(r.lastRecorded.text) + '</p><p style="margin-top:10px"><button type="button" class="c09-cta" data-c09-goto="evidence">' + icon('evidence', 15) + ' Open evidence</button></p></div>' +
        '<div class="c09-card"><h3>Numbers</h3>' + ui.metrics(v, ['modelCalls', 'files', 'lines', 'checkTime', 'tokens', 'cost', 'coverage']) + '</div>' + older + '</div>';
      return '<div class="c09-cols c09-run">' + left + right + '</div>';
    }

    function evidenceBody(v, st) {
      var e = v.evidence, d = v.diff, cand = e.checks.candidate;
      var file = d.files.filter(function (f) { return f.path === st.evFile; })[0] || d.files[0];
      var vi = { ok: 'check', stop: 'alert', live: 'clock' }[e.verdict.tone];
      var verdict = '<div class="c09-verdict t-' + e.verdict.tone + '">' + icon(vi, 18) + '<b>' + esc(e.verdict.text) + '</b></div>';
      var tabsBar = '<div class="c09-evtabs" role="tablist" aria-label="Evidence sections">' + [['checks', 'Checks'], ['diff', 'Diff, ' + d.totals.files + ' files'], ['proof', 'Proof and review']].map(function (t) {
        return '<button type="button" role="tab" data-c09-ev="' + t[0] + '" aria-selected="' + (st.evTab === t[0]) + '">' + t[1] + '</button>'; }).join('') + '</div>';
      var checks = '<section class="c09-ev-sec" data-sec="checks"><h3>Checks</h3><dl class="c09-kv"><dt>Main</dt><dd class="s-pass">' + esc(e.checks.base.label) + '</dd><dt>Candidate</dt><dd class="s-' + cand.status + '">' + esc(cand.label) + '</dd></dl>' + ui.testRows(v) +
        '<p class="c09-fine">Showing the ' + e.tests.length + ' checks that matter for this change. The full set is ' + cand.total + ' checks.</p></section>';
      var pa = e.proof.after;
      var proof = '<section class="c09-ev-sec" data-sec="proof"><h3>Proof of fix ' + tag(e.proof.status === 'demonstrated' ? 't-ok' : 't-soon', e.proof.statusLabel) + '</h3><p><code>' + esc(e.proof.test) + '</code></p>' +
        '<div class="c09-proofs"><div class="c09-pf bad"><b>On main</b>' + esc(e.proof.before.detail) + '</div><div class="c09-pf ' + (pa.recorded ? 'good' : 'none') + '"><b>On the candidate</b>' + esc(pa.detail) + '</div></div>' +
        '<h3>Independent review ' + tag(e.review.status === 'not_started' ? 't-later' : 't-ok', e.review.statusLabel) + '</h3><p>' + (e.review.caveat ? esc(e.review.caveat) : 'Review has not started, so there is nothing to read yet.') + '</p>' +
        '<h3 style="margin-top:16px">Scope and safety</h3><p>' + esc(e.scope.label) + '.</p><p>' + esc(e.safety.label) + '.</p>' +
        '<h3 style="margin-top:16px">What a traveler sees</h3><p class="muted">' + esc(e.behavior.request) + '</p><div class="c09-ba"><div class="bad"><b>' + esc(e.behavior.before.label) + ': ' + esc(e.behavior.before.headline) + '</b>' + e.behavior.before.lines.map(function (x) { return '<div>' + esc(x) + '</div>'; }).join('') + '</div>' +
        (e.behavior.after ? '<div class="good"><b>' + esc(e.behavior.after.label) + ': ' + esc(e.behavior.after.headline) + '</b>' + e.behavior.after.lines.map(function (x) { return '<div>' + esc(x) + '</div>'; }).join('') + '</div>' : '<div class="none"><b>On the candidate</b>' + ui.unavailable('Not recorded') + ' ' + esc(e.behavior.afterNote) + '</div>') + '</div></section>';
      var diff = '<section class="c09-ev-sec" data-sec="diff"><h3>Diff against main: ' + d.totals.files + ' files, ' + esc(RF.fmt.signed(d.totals.add, d.totals.del)) + '</h3>' +
        '<div class="c09-diffbar"><span class="muted">' + esc(d.note) + '</span><span class="c09-seg" role="group" aria-label="Diff layout"><button type="button" data-c09-split="0" aria-pressed="' + !st.split + '">Unified</button><button type="button" data-c09-split="1" aria-pressed="' + st.split + '">Side by side</button></span><span class="c09-seg-note">Unified here. Side by side needs a wider pane.</span></div>' +
        '<div class="c09-fchips">' + d.files.map(function (f) { return '<button type="button" class="c09-fchip" data-c09-file="' + esc(f.path) + '" aria-pressed="' + (file && f.path === file.path) + '"><code>' + esc(f.path.split('/').pop()) + '</code><small>+' + f.add + ' −' + f.del + (f.complete ? '' : ' unfinished') + '</small></button>'; }).join('') + '</div>' +
        '<div class="c09-skf"><span class="muted" style="align-self:center">Which skill shaped it:</span>' + v.skills.filter(function (s) { return s.applied; }).map(function (s) { return '<button type="button" class="rf-skill is-applied" data-c09-focus="' + esc(s.id) + '" aria-pressed="' + (st.skillFocus === s.id) + '" title="Highlight the hunks ' + esc(s.name) + ' shaped"><span class="rf-skill-mono">' + esc(s.mono) + '</span>' + esc(s.name) + '</button>'; }).join('') + '</div>' +
        (file ? '<div class="c09-dv" data-split="' + (st.split ? 1 : 0) + '"><div class="c09-dv-u">' + ui.diff(file, { why: true, split: false, highlight: st.skillFocus, view: v }) + '</div>' + (st.split ? '<div class="c09-dv-s">' + ui.diff(file, { why: true, split: true, highlight: st.skillFocus, view: v }) + '</div>' : '') + '</div>' : '') +
        (d.planned.length ? '<div class="rf-diff-planned" data-rf="diff-planned">Planned, not written yet: ' + d.planned.map(function (p) { return '<code>' + esc(p.path) + '</code>'; }).join(', ') + '</div>' : '') + '</section>';
      return '<div class="c09-ev" data-tab="' + st.evTab + '">' + verdict + tabsBar + checks + diff + proof + '</div>';
    }

    /* The card under the decision: a read-only digest of the evidence (every line comes from the shared evidence data) with the way to tear Evidence off. */
    function evSummary(v) {
      var e = v.evidence, cand = e.checks.candidate, pa = e.proof.after, vi = { ok: 'check', stop: 'alert', live: 'clock' }[e.verdict.tone];
      var torn = isTorn('evidence'), popped = isPopped(), away = torn || popped;
      var btns = '<span class="c09-evsum-b">' + (away ? '' : '<button type="button" class="c09-linkbtn" data-c09-goto="evidence">Open Evidence</button>') +
        '<button type="button" class="c09-btn" data-c09-tear="evidence">' + icon('popout', 14) + (torn ? ' Dock Evidence' : (popped ? ' Bring it forward' : ' Tear off Evidence')) + '</button></span>';
      var head = '<div class="c09-evsum-h"><div><h3>Decide with the evidence next to you</h3>' + (away ? '<p class="muted">' + (torn ? 'Evidence is torn off into its own window beside this question.' : 'Evidence is open in a second browser window.') + '</p>' : '') + '</div>' + btns + '</div>';
      if (away) return '<section class="c09-evsum is-away" data-rf="evidence-summary">' + head + '</section>';
      return '<section class="c09-evsum" data-rf="evidence-summary" aria-label="Evidence summary">' + head +
        '<div class="c09-verdict t-' + e.verdict.tone + '">' + icon(vi, 18) + '<b>' + esc(e.verdict.text) + '</b></div>' +
        '<dl class="c09-kv"><dt>Checks</dt><dd class="s-' + cand.status + '">' + esc(cand.label) + ' <span class="muted">Main: ' + esc(e.checks.base.label) + '</span></dd>' +
        '<dt>Proof of fix</dt><dd>' + esc(e.proof.statusLabel) + '. <span class="muted">Main: ' + esc(e.proof.before.detail) + ' Candidate: ' + esc(pa.detail) + '</span></dd>' +
        '<dt>Review</dt><dd>' + esc(e.review.statusLabel) + '. <span class="muted">' + (e.review.caveat ? esc(e.review.caveat) : 'Nothing to read yet.') + '</span></dd>' +
        '<dt>Diff</dt><dd>' + v.diff.totals.files + ' files, ' + esc(RF.fmt.signed(v.diff.totals.add, v.diff.totals.del)) + (v.diff.partial ? ' <span class="muted">' + esc(v.diff.note) + '</span>' : '') + '</dd></dl></section>';
    }
    function decisionsBody(v) {
      var d = v.decision;
      var main = '<section class="c09-dmain" data-rf="decision-full"><div class="c09-dmain-h">' + tag(d.priority === 'now' ? 't-now' : 't-soon', d.blocking ? 'Blocking' : 'Not blocking') + '<span class="muted">' + esc(d.due) + '</span></div><h3 class="c09-dq">' + esc(d.question) + '</h3><p class="c09-why">' + esc(d.why) + '</p>' + ui.checklist(d) + ui.options(d) + '</section>';
      var queue = '<aside class="c09-queue"><h3>Also waiting</h3>' + v.decisions.slice(1).map(function (q) {
        return '<article class="c09-q"><div class="c09-q-h">' + tag('t-later', 'Later') + '<span class="muted">' + esc(q.due) + '</span></div><h4>' + esc(q.question) + '</h4><p class="muted">' + esc(q.why) + '</p>' +
          (q.answered ? '<p class="c09-ans">' + esc(q.answeredOption.consequence) + ' <button type="button" class="rf-linkbtn" data-act="unanswer" data-decision="' + esc(q.id) + '">Undo</button></p>' :
            '<div class="c09-qopts">' + q.options.map(function (o) { return '<button type="button" class="c09-btn sm" data-act="answer" data-decision="' + esc(q.id) + '" data-option="' + esc(o.id) + '" title="' + esc(o.hint) + '">' + esc(o.label) + '</button>'; }).join('') + '</div>') + '</article>';
      }).join('') + '</aside>';
      return '<div class="c09-dgrid"><div>' + main + evSummary(v) + '</div>' + queue + '</div>';
    }

    function projectBody(v) {
      var b = v.brief, kinds = ['fact', 'hypothesis', 'rejected', 'preference', 'issue'], names = { fact: 'Fact', hypothesis: 'Hypothesis', rejected: 'Rejected approach', preference: 'Preference', issue: 'Known issue' };
      var notes = kinds.map(function (k) { return v.notes.filter(function (n) { return n.kind === k; }); }).reduce(function (a, b2) { return a.concat(b2); }, []);
      var groups = { booking: [], tests: [], docs: [], other: [] };
      v.files.forEach(function (f) { var g = f.path.indexOf('/') > 0 ? f.path.split('/')[0] : 'other'; (groups[g] = groups[g] || []).push(f); });
      function fileRow(f) {
        var st = (f.status === 'M' || f.status === 'A') ? '<span class="c09-fs s-' + f.status + '">' + (f.status === 'A' ? 'new' : 'edited') + ' +' + f.add + ' −' + f.del + '</span>' : (f.status === 'planned' ? '<span class="c09-fs s-p">planned, not written yet</span>' : (f.status === 'older' ? '<span class="c09-fs s-o">half changed by run #41</span>' : '<span class="c09-fl">' + f.loc + ' lines</span>'));
        return '<div class="c09-file"><code>' + esc(f.path) + '</code>' + st + (f.note ? '<small>' + esc(f.note) + '</small>' : '') + '</div>';
      }
      var files = '<div class="c09-files">' + [['booking', 'booking/'], ['tests', 'tests/'], ['docs', 'docs/'], ['other', 'Top level']].map(function (g) { return '<h4>' + g[1] + '</h4>' + groups[g[0]].map(fileRow).join(''); }).join('') + '</div>';
      return '<div class="c09-cols three"><div><p class="c09-lead">' + esc(b.request) + '</p><div class="c09-section"><h3>Goal</h3><p>' + esc(b.goal) + '</p></div><div class="c09-section"><h3>Constraints</h3>' + li(b.constraints) + '</div><div class="c09-section"><h3>Conventions</h3>' + li(b.conventions) + '</div></div>' +
        '<div><div class="c09-section"><h3>Definition of done</h3>' + li(b.done) + '</div><div class="c09-section"><h3>What we know</h3><ul class="c09-notes">' + notes.map(function (n) { return '<li><div><span class="c09-kind k-' + n.kind + '">' + names[n.kind] + '</span>' + esc(n.text) + '</div><span>' + esc(n.source) + '</span></li>'; }).join('') + '</ul></div></div>' +
        '<div><h3>Files</h3>' + files + '</div></div>';
    }

    function skillsBody(v) {
      function card(s) {
        return '<article class="c09-sk' + (s.applied ? ' is-applied' : '') + '"><span class="rf-skill-mono">' + esc(s.mono) + '</span><div><button type="button" class="c09-sk-n" data-rf="skill" data-act="skill-info" data-skill="' + esc(s.id) + '" aria-haspopup="dialog">' + esc(s.name) + '</button><p>' + esc(s.short) + '</p><p class="muted">' + esc(s.applied ? s.did : s.contributes) + '</p></div>' +
          (s.applied ? '<span class="c09-sk-st">Applied to #42</span>' : '<button type="button" class="c09-btn sm' + (s.queued ? ' is-on' : '') + '" data-act="skill-queue" data-skill="' + esc(s.id) + '">' + (s.queued ? 'In next run' : 'Add to next run') + '</button>') + '</article>';
      }
      var ap = v.skills.filter(function (s) { return s.applied; }), av = v.skills.filter(function (s) { return !s.applied; });
      return '<div class="c09-cols two"><div><h3>Applied to run ' + esc(v.run.num) + '</h3><div class="c09-sklist">' + ap.map(card).join('') + '</div></div><div><h3>Available</h3><div class="c09-sklist">' + av.map(card).join('') + '</div>' +
        '<p class="c09-fine" style="margin-top:12px">Click a skill name to read what it contributes. Changes here apply from the next run. Run ' + esc(v.run.num) + ' keeps the skills it started with.</p></div></div>';
    }

    function modelBody(v) {
      var m = v.models;
      return '<p class="c09-lead">' + esc(m.note) + '</p><div class="c09-models">' + m.list.map(function (x) {
        var isActive = x.id === m.active.id, isNext = x.id === m.next.id, isRev = x.id === m.reviewer.id, canWrite = x.roles.indexOf('implement') >= 0;
        return '<article class="c09-mcard' + (isNext ? ' is-next' : '') + '"><header><h3>' + esc(x.name) + '</h3><span class="c09-msize">' + esc(x.size) + ', ' + esc(x.context) + '</span></header>' +
          '<div class="c09-mtags">' + (isActive ? tag('t-live', 'Writes run ' + v.run.num) : '') + (isRev ? tag('t-ok', 'Reviews run ' + v.run.num) : '') + (isNext && !isActive ? tag('t-next', 'Next run') : '') + '</div>' +
          '<p>' + esc(x.blurb) + '</p><p class="muted">' + esc(x.pace) + '</p><div class="c09-meters"><span>Speed ' + bars(x.speed) + '</span><span>Depth ' + bars(x.depth) + '</span></div>' +
          '<button type="button" class="c09-btn' + (isNext ? ' is-on' : '') + '" data-act="model-pick" data-model="' + esc(x.id) + '"' + (canWrite ? '' : ' aria-disabled="true"') + '>' + (isNext ? 'Selected for next run' : (canWrite ? 'Use for next run' : 'Reviews only')) + '</button></article>';
      }).join('') + '</div>' +
        '<section class="c09-evsum" data-rf="review-summary"><div class="c09-evsum-h"><div><h3>Review by ' + esc(m.reviewer.name) + ' on run ' + esc(v.run.num) + '</h3></div><span class="c09-evsum-b"><button type="button" class="c09-linkbtn" data-c09-goto="evidence">Open Evidence</button></span></div>' +
        '<p><b>' + esc(v.evidence.review.statusLabel) + '.</b> ' + (v.evidence.review.caveat ? esc(v.evidence.review.caveat) : 'The review has not started, so there is nothing to read yet.') + '</p></section>' +
        '<p class="c09-fine" style="margin-top:14px">' + esc(m.reviewerRule) + ' Token use and cost: ' + ui.unavailable('This runner does not report token usage.') + ' this runner does not report token usage.</p>';
    }

    function chatBody(v) { return '<div class="c09-chatwrap">' + ui.chatThread(v) + '</div>'; }

    var BODY = { run: runBody, decisions: decisionsBody, project: projectBody, skills: skillsBody, model: modelBody, chat: chatBody };
    function bodyHtml(id, v) { return id === 'evidence' ? evidenceBody(v, ST) : BODY[id](v); }

    /* ---------- build the shell once ---------- */
    root.innerHTML =
      '<div class="c09-chrome"><span class="c09-mark" aria-hidden="true"><svg width="16" height="16" viewBox="0 0 16 16"><rect x="2" y="2" width="8" height="3" rx="1.5" fill="#fff"/><rect x="5" y="6.5" width="9" height="3" rx="1.5" fill="#f26a4b"/><rect x="2" y="11" width="8" height="3" rx="1.5" fill="#fff"/></svg></span>' +
      '<div class="c09-strip" role="tablist" aria-label="RockFlow modules">' + order.map(function (id) {
        var m = MODS[id];
        return '<button type="button" class="c09-tab" role="tab" data-c09-tab="' + id + '"' + (id === 'evidence' ? ' data-rf-open="evidence"' : '') + ' style="--mc:' + m.c + '"><span class="c09-tab-ic">' + icon(m.ic, 13) + '</span><span class="c09-tab-t"><span class="c09-tab-l">' + m.label + '</span><span class="c09-tab-g"></span></span><span class="c09-tab-b"></span><span class="c09-tab-tip" aria-hidden="true">' + icon('grip', 12) + ' Drag down to tear off</span></button>';
      }).join('') + '</div>' +
      '<div class="c09-chrome-r"><button type="button" class="c09-popbtn" data-rf-open="popout" aria-pressed="false">' + icon('popout', 14) + '<span class="c09-pop-long"></span><span class="c09-pop-short"></span></button></div></div>' +
      '<div class="c09-bar"></div><div class="c09-stage' + (hintOn ? ' has-hint' : '') + '">' +
      '<div class="c09-hintbar" role="note"' + (hintOn ? '' : ' hidden') + '><span class="c09-hint-ic" aria-hidden="true">' + icon('popout', 14) + '</span><span class="c09-hint-t"><b>Tabs tear off.</b>Drag one down into the page, or double-click it, to keep it open beside another.<span class="c09-hint-2"> Drag the window back onto the tabs to put it away.</span></span>' +
      '<button type="button" class="c09-btn sm" data-c09-tear="evidence">Try it with Evidence</button><button type="button" class="c09-hint-x" data-c09-hintx aria-label="Dismiss this hint" title="Dismiss">' + icon('x', 14) + '</button></div>' +
      '<div class="c09-sheet" role="presentation"></div></div><div class="c09-foot"></div><div class="c09-winlayer"></div>';
    var stage = root.querySelector('.c09-stage'), hint = root.querySelector('.c09-hintbar'), strip = root.querySelector('.c09-strip'), bar = root.querySelector('.c09-bar'), sheet = root.querySelector('.c09-sheet'), foot = root.querySelector('.c09-foot'), layer = root.querySelector('.c09-winlayer'), popbtn = root.querySelector('.c09-popbtn');
    order.forEach(function (id) { tabs[id] = strip.querySelector('[data-c09-tab="' + id + '"]'); });

    function makePane(id) {
      var m = MODS[id], el = doc.createElement('section');
      el.className = 'c09-pane'; el.setAttribute('data-mod', id); el.setAttribute('role', 'tabpanel'); el.setAttribute('aria-label', m.title);
      el.style.setProperty('--mc', m.c); el.style.setProperty('--mi', m.mi);
      el.innerHTML = '<header class="c09-phead"><span class="c09-pico">' + icon(m.ic, 18) + '</span><div><h2>' + esc(m.title) + '</h2><p>' + esc(m.sub) + '</p></div>' +
        '<button type="button" class="c09-tearbtn" data-c09-tear="' + id + '" title="Tear this tab off into its own window. You can also drag the tab down, double-click it, or press T.">' + icon('popout', 14) + ' Tear off</button></header><div class="c09-scroll"></div>' +
        (id === 'chat' ? '<div class="c09-chatfoot">' + ui.chatForm('Ask RockFlow about this run') + '</div>' : '');
      var sc = el.querySelector('.c09-scroll'); if (id === 'evidence') sc.setAttribute('data-rf', 'evidence-view');
      return { el: el, scroll: sc, html: '' };
    }
    order.forEach(function (id) { panes[id] = makePane(id); panes[id].el.hidden = id !== active; sheet.appendChild(panes[id].el); });
    sheet.style.setProperty('--mc', MODS[active].c);

    /* ---------- state helpers ---------- */
    function isTorn(id) { return !!wins[id]; }
    function isPopped() { return !!(popH && popH.isOpen()); }
    function isDocked(id) { return !isTorn(id) && !(id === 'evidence' && isPopped()); }
    function nextDocked(except) {
      for (var i = 0; i < mru.length; i++) if (mru[i] !== except && isDocked(mru[i])) return mru[i];
      for (var j = 0; j < order.length; j++) if (order[j] !== except && isDocked(order[j])) return order[j];
      return 'run';
    }
    function overStrip(y) { return y < CHROME_H + 4; }
    function hintOff(refocus) {
      if (!hintOn) return; hintOn = false; stage.classList.remove('has-hint'); hint.hidden = true;
      if (refocus && !ctx.static) { var t = tabs[active] || tabs.run; t.focus({ preventScroll: true }); }
    }

    function select(id) {
      if (!isDocked(id)) { openModule(id); return; }
      active = id; rover = id; mru = [id].concat(mru.filter(function (x) { return x !== id; }));
      order.forEach(function (k) { if (panes[k].el.parentNode === sheet) panes[k].el.hidden = k !== active; });
      sheet.style.setProperty('--mc', MODS[id].c);
      if (id === 'chat') panes.chat.scroll.scrollTop = panes.chat.scroll.scrollHeight;
      renderTabs(lastView);
    }
    function openModule(id) {
      if (isTorn(id)) { var w = wins[id]; raise(w); flash(w); if (!ctx.static) w.el.focus({ preventScroll: true }); }
      else if (id === 'evidence' && isPopped()) { popH.focus(); }
      else select(id);
    }
    function raise(w) { w.el.style.zIndex = ++zTop; }
    function flash(w) { w.el.classList.remove('is-flash'); void w.el.offsetWidth; w.el.classList.add('is-flash'); ctx.after(750, function () { w.el.classList.remove('is-flash'); }); }

    /* ---------- tabs and header ---------- */
    function badgeHtml(id, v) {
      if (id === 'run') return '<span class="c09-b c09-b-step t-' + v.tone + '" title="Step ' + v.run.stepNo + ' of 7">' + v.run.stepNo + '/7</span>';
      if (id === 'evidence') { var lbl = { running: 'Evidence partial', interrupted: 'Evidence unverified', ready: 'Evidence complete' }[v.scenario]; return '<span class="c09-b c09-b-dot t-' + v.tone + '" role="img" aria-label="' + lbl + '" title="' + lbl + '"></span>'; }
      if (id === 'decisions') return v.pendingCount ? '<span class="c09-b c09-b-n" title="' + v.pendingCount + ' waiting for you">' + v.pendingCount + '</span>' : '';
      if (id === 'chat') return '<span class="c09-b c09-b-m" title="' + v.chat.messages.length + ' messages">' + v.chat.messages.length + '</span>';
      return '';
    }
    function renderTabs(v) {
      if (!v) return;
      var popped = isPopped();
      order.forEach(function (id) {
        var t = tabs[id], torn = isTorn(id), ghost = torn || (id === 'evidence' && popped), sel = !ghost && id === active;
        t.classList.toggle('is-ghost', ghost); t.classList.toggle('is-active', sel);
        t.setAttribute('aria-selected', sel ? 'true' : 'false'); t.tabIndex = id === rover ? 0 : -1;
        t.querySelector('.c09-tab-g').textContent = torn ? 'torn off' : (ghost ? 'own window' : '');
        var tt = torn ? MODS[id].label + ' is torn off into a window. Click to dock it back.' : (ghost ? 'Evidence is open in its own window. Click to bring it forward.' : '');
        if (tt) t.setAttribute('title', tt); else t.removeAttribute('title');
        if (ghost) t.removeAttribute('aria-description'); else t.setAttribute('aria-description', MODS[id].title + '. Drag it down, double-click it or press T to tear it off into a window.');
        var b = t.querySelector('.c09-tab-b'), bh = ghost ? '' : badgeHtml(id, v); if (b.innerHTML !== bh) b.innerHTML = bh;
      });
      popbtn.setAttribute('aria-pressed', popped ? 'true' : 'false');
      popbtn.querySelector('.c09-pop-long').textContent = popped ? 'Evidence is in its own window' : 'Open Evidence in a new window';
      popbtn.querySelector('.c09-pop-short').textContent = popped ? 'Window open' : 'New window';
      popbtn.title = popped ? 'Bring the Evidence window forward' : 'Open Evidence in a second browser window, live-linked to this one';
    }
    function monoBtn(s) {
      return '<button type="button" class="rf-skill sm ' + (s.applied ? 'is-applied' : 'is-available' + (s.queued ? ' is-queued' : '')) + (s.applied ? '' : ' c09-skill-avail') + '" data-rf="skill" data-act="skill-info" data-skill="' + esc(s.id) + '" aria-haspopup="dialog" aria-label="' + esc(s.name + (s.applied ? ', applied to this run' : (s.queued ? ', available, queued for the next run' : ', available'))) + '" title="' + esc(s.name + (s.applied ? ' (applied)' : ' (available)')) + '"><span class="rf-skill-mono">' + esc(s.mono) + '</span></button>';
    }
    function barHtml(v) {
      var r = v.run, d = v.decision, m = v.models, ans = d.answered;
      var ap = v.skills.filter(function (s) { return s.applied; }), av = v.skills.filter(function (s) { return !s.applied; });
      var clockCap = v.scenario === 'running' ? 'elapsed' : (v.scenario === 'interrupted' ? 'clock stopped' : 'total time');
      var pillK = ans ? 'You answered' : (d.blocking ? 'Needs you now' : 'Needs you soon'), pillQ = ans ? d.answeredOption.label + ' (simulated)' : d.question;
      return '<div class="c09-g c09-proj" title="' + esc(v.project.name + ', run ' + r.num + ': ' + r.title) + '"><b>' + esc(v.project.name) + '</b><span>Run ' + esc(r.num) + ': ' + esc(r.title) + '</span></div>' +
        '<div class="c09-g c09-st">' + ui.statusChip(v) + '<span data-rf="step">Step ' + r.stepNo + ' of 7: ' + esc(r.step.short) + '</span></div>' +
        '<div class="c09-g c09-clk"><span data-rf="elapsed">' + esc(r.elapsedText) + '</span><span class="c09-cap">' + clockCap + '</span></div>' +
        '<div class="c09-g"><span class="c09-cap">Model</span><button type="button" class="rf-model c09-model" data-rf="model" data-act="model-info" aria-haspopup="dialog">' + icon('model', 15) + '<span class="rf-model-n">' + esc(m.active.name) + '</span><span class="rf-model-r">writes<span class="c09-mrev">, ' + esc(m.reviewer.name) + ' reviews</span></span></button></div>' +
        '<div class="c09-g"><span class="c09-cap">Skills: ' + ap.length + ' applied, ' + av.length + ' available</span><div class="c09-skills">' + ap.map(monoBtn).join('') + '<i class="c09-sep"></i>' + av.map(monoBtn).join('') + '</div></div>' +
        '<button type="button" class="c09-pill' + (ans ? ' is-done' : '') + '" data-rf="decision" data-c09-goto="decisions" title="' + esc(pillK + ': ' + pillQ + (ans ? '' : ' Options: ' + d.options.map(function (o) { return o.label; }).join(', ') + '.') + ' Opens Decisions.') + '"><span class="c09-pill-t"><span class="c09-pill-q"><b>' + pillK + '</b>' + esc(pillQ) + '</span></span>' + (v.pendingCount ? '<span class="c09-pill-n" title="' + v.pendingCount + ' decisions waiting">' + v.pendingCount + '</span>' : '') + '</button>';
    }
    function footHtml() {
      var n = Object.keys(wins).length;
      return '<span class="c09-hint"><b>Tear off</b> drag a tab down, double-click it, or press <kbd>T</kbd></span><span class="c09-hint"><b>Dock</b> drag the window onto the tabs, or press <kbd>Esc</kbd> in it</span>' +
        '<span class="c09-fcount">' + (n ? n + ' of ' + MAX + ' windows torn off' : 'Nothing torn off') + '</span><span class="c09-sim">' + esc(RF.copy.sim) + '</span>';
    }
    function fillPane(id, v) {
      var p = panes[id], html = bodyHtml(id, v);
      if (p.html === html) return; p.html = html;
      var sc = p.scroll, top = sc.scrollTop, atEnd = sc.scrollHeight - sc.clientHeight - top < 60, fk = focusKey(sc);
      sc.innerHTML = html; restoreFocus(sc, fk);
      sc.scrollTop = (id === 'chat' && (atEnd || !top)) ? sc.scrollHeight : top;
    }
    function render(v) {
      lastView = v;
      var bh = barHtml(v); if (bh !== barCache) { bar.innerHTML = bh; barCache = bh; }
      renderTabs(v);
      order.forEach(function (id) { fillPane(id, v); });
      var fh = footHtml(); if (fh !== footCache) { foot.innerHTML = fh; footCache = fh; }
    }

    /* ---------- windows ---------- */
    function maxY() { return frame().h - FOOT_H - 6; }   /* windows stop above the footer line */
    function rectFor(id, at) {
      var s = frame(), sz = MODS[id].size, k = Object.keys(wins), park = !at && !k.length;
      var w = Math.max(340, Math.min(sz[0], s.w - 40, Math.round(s.w * 0.46)));
      var hFull = Math.max(240, Math.min(sz[1], maxY() - STAGE_TOP - 22)), x = s.w - w - 28, y = STAGE_TOP + 22, h = hFull;
      if (k.length) { var o = wins[k[0]], left = o.x - w - 16 >= 12; x = left ? o.x - w - 16 : Math.max(12, o.x - 56); y = left ? o.y : o.y + 44; h = Math.max(240, Math.min(hFull, maxY() - y)); }
      if (at) { x = at.x; y = at.y; h = hFull; }
      return { x: RF.clamp(x, 0, Math.max(0, s.w - w)), y: RF.clamp(y, 0, Math.max(0, maxY() - h)), w: w, h: h, parked: park };
    }
    function place(w) { var st = w.el.style; st.left = w.x + 'px'; st.top = w.y + 'px'; st.width = w.w + 'px'; st.height = w.h + 'px'; }
    function setWinPos(w, x, y) { var s = frame(); w.x = RF.clamp(x, 0, Math.max(0, s.w - w.w)); w.y = RF.clamp(y, 0, Math.max(0, maxY() - w.h)); w.el.style.left = w.x + 'px'; w.el.style.top = w.y + 'px'; }
    /* A window parked against the right edge makes room: the docked page narrows to end just left of it, so the controls it holds stay uncovered.
       Drag a window into the page and it floats on top instead (then it can cover things, which is the trade-off). */
    function parkCheck(w) {
      var s = frame(); w.parked = w.x + w.w >= s.w - 48 && w.x >= s.w * 0.36;
      if (w.parked) setWinPos(w, s.w - w.w - 28, w.y);   /* snap to the same margin the default placement uses */
    }
    function reflow() {
      var s = frame(), edge = s.w;
      Object.keys(wins).forEach(function (k) { var w = wins[k]; if (w.parked) edge = Math.min(edge, w.x); });
      stage.style.setProperty('--c09-sr', (edge < s.w ? Math.max(10, s.w - edge + PARK_GAP) : 10) + 'px');
      Object.keys(wins).forEach(function (k) {
        var w = wins[k], sm = w.el.querySelector('.c09-wtitle small');
        if (sm) { sm.textContent = w.parked ? 'parked, page makes room' : 'floating'; sm.title = w.parked ? 'Parked at the right edge: the page beside it narrows so nothing is covered. Drag it into the page to float it.' : 'Floating over the page. Drag it to the right edge to park it.'; }
      });
    }
    function tear(id, at) {
      if (!isDocked(id)) { openModule(id); return null; }
      if (Object.keys(wins).length >= MAX) { ctx.toast('Two windows are already torn off. Dock one first: drag it onto the tabs, or press Esc inside it.', 'warn'); return null; }
      var m = MODS[id], r = rectFor(id, at), el = doc.createElement('section');
      el.className = 'c09-win'; el.setAttribute('data-win', id); el.setAttribute('role', 'group'); el.setAttribute('aria-label', m.title + ' window'); el.tabIndex = -1; el.style.setProperty('--mc', m.c);
      el.innerHTML = '<header class="c09-wbar"><span class="c09-wdots" aria-hidden="true"><i></i><i></i><i></i></span><span class="c09-wtitle">' + icon(m.ic, 14) + esc(m.title) + '<small></small></span>' +
        '<button type="button" class="c09-wdock" data-c09-dock="' + id + '" title="Put it back in the tab strip (Esc)">' + icon('dock', 14) + ' Dock</button></header><div class="c09-wbody"></div>' +
        '<i class="c09-rz c09-rz-e" data-dir="e"></i><i class="c09-rz c09-rz-w" data-dir="w"></i><i class="c09-rz c09-rz-s" data-dir="s"></i><i class="c09-rz c09-rz-se" data-dir="se"></i>';
      var w = { id: id, el: el, body: el.querySelector('.c09-wbody'), x: r.x, y: r.y, w: r.w, h: r.h, parked: r.parked };
      place(w); wins[id] = w; layer.appendChild(el); raise(w);
      w.body.appendChild(panes[id].el); panes[id].el.hidden = false;
      hintOff(false);
      if (active === id) select(nextDocked(id));
      reflow(); render(lastView);
      return w;
    }
    function hot(on, id) {
      strip.classList.toggle('is-drop', on);
      if (tabs[id]) tabs[id].classList.toggle('is-target', on);
      if (wins[id]) wins[id].el.classList.toggle('is-docking', on);
    }
    function hover(w, m) { var on = overStrip(m.y); if (on) w.el.style.transformOrigin = (m.x - w.x) + 'px ' + (m.y - w.y) + 'px'; hot(on, w.id); }
    function dock(id, quiet, viaKey) {
      var w = wins[id]; if (!w) return;
      hot(false, id); delete wins[id];
      if (w.el.parentNode) w.el.parentNode.removeChild(w.el);
      sheet.appendChild(panes[id].el); panes[id].el.hidden = true;
      hintOff(false); reflow();
      if (!quiet) {
        select(id);
        var t = tabs[id]; t.classList.remove('is-landed'); void t.offsetWidth; t.classList.add('is-landed'); ctx.after(700, function () { t.classList.remove('is-landed'); });
        if (!ctx.static) { if (viaKey) t.focus({ preventScroll: true }); else ctx.focus(); }
      }
      render(lastView);
    }
    function toggleTear(id) {
      if (isTorn(id)) dock(id, false, true); else if (id === 'evidence' && isPopped()) popH.focus();
      else { var w = tear(id); if (w && !ctx.static) w.el.focus({ preventScroll: true }); }
    }

    /* ---------- the real second window (Evidence) ---------- */
    function renderPop(container, api) {
      var st = { evTab: 'checks', evFile: '', skillFocus: '', split: false };
      container.innerHTML = '<div class="c09-pwin"><header class="c09-pw-head"></header><section class="c09-pane" data-mod="evidence" style="--mc:#8148d1"><div class="c09-scroll" data-rf="evidence-view"></div></section><footer class="c09-pw-foot"></footer></div>';
      var head = container.querySelector('.c09-pw-head'), sc = container.querySelector('.c09-scroll'), pf = container.querySelector('.c09-pw-foot'), last = '', lastFoot = '';
      var off = api.subscribe(function (v) {
        head.innerHTML = '<b>Evidence for run ' + esc(v.run.num) + '</b>' + ui.statusChip(v) + '<span class="c09-pw-step" data-rf="step">Step ' + v.run.stepNo + ' of 7: ' + esc(v.run.step.short) + '</span><span data-rf="elapsed">' + esc(v.run.elapsedText) + '</span>';
        var html = evidenceBody(v, st);
        if (html !== last) { last = html; var top = sc.scrollTop, fk = focusKey(sc); sc.innerHTML = html; restoreFocus(sc, fk); sc.scrollTop = top; }
        var d = v.decision, ans = d.answered;
        var fh = ans ? '<div class="c09-pw-q"><b>You answered (simulated)</b><span>' + esc(d.answeredOption.label) + '</span></div><p class="c09-ans">' + esc(d.answeredOption.consequence) + ' <button type="button" class="rf-linkbtn" data-act="unanswer" data-decision="' + esc(d.id) + '">Undo</button></p>' :
          '<div class="c09-pw-q"><b>' + (d.blocking ? 'Needs you now' : 'Needs you soon') + '</b><span>' + esc(d.question) + '</span></div><div class="c09-qopts">' + d.options.map(function (o) { return '<button type="button" class="c09-btn" data-act="answer" data-decision="' + esc(d.id) + '" data-option="' + esc(o.id) + '" title="' + esc(o.hint) + '">' + esc(o.label) + '</button>'; }).join('') + '</div>';
        if (fh !== lastFoot) { lastFoot = fh; pf.innerHTML = fh; }
      });
      function onClick(e) {
        var t = e.target.closest ? e.target.closest('[data-c09-ev],[data-c09-file],[data-c09-focus],[data-c09-split]') : null; if (!t) return;
        if (t.hasAttribute('data-c09-ev')) st.evTab = t.getAttribute('data-c09-ev');
        else if (t.hasAttribute('data-c09-file')) st.evFile = t.getAttribute('data-c09-file');
        else if (t.hasAttribute('data-c09-focus')) { var f = t.getAttribute('data-c09-focus'); st.skillFocus = st.skillFocus === f ? '' : f; }
        else st.split = t.getAttribute('data-c09-split') === '1';
        var v = api.view(), html = evidenceBody(v, st), top = sc.scrollTop, fk = focusKey(sc); last = html; sc.innerHTML = html; restoreFocus(sc, fk); sc.scrollTop = top;
      }
      container.addEventListener('click', onClick);
      return function () { off(); container.removeEventListener('click', onClick); };
    }
    function openPopout() {
      if (isPopped()) { popH.focus(); return; }
      if (wins.evidence) dock('evidence', true);
      var h = ctx.popout.open({
        id: 'evidence', title: 'Evidence, run #42', size: [1040, 760], render: renderPop,
        onClose: function () { popH = null; select('evidence'); render(lastView); ctx.toast('Evidence is back in its tab.'); }
      });
      popH = h;
      if (active === 'evidence') select(nextDocked('evidence'));
      render(lastView);
    }

    /* ---------- tab drag: reorder inside the strip, tear off below it ---------- */
    function measure() { return order.map(function (id) { var r = ctx.rectOf(tabs[id]); return { id: id, x: r.x, w: r.w, c: r.x + r.w / 2 }; }); }
    function preview(m) {
      var s = D.slots, from = D.from, n = s.length;
      var dx = RF.clamp(m.dx, s[0].x - s[from].x, s[n - 1].x - s[from].x), c = s[from].c + dx, to = 0;
      for (var i = 0; i < n; i++) if (i !== from && s[i].c < c) to++;
      D.to = to;
      s.forEach(function (sl, i) {
        var t = tabs[sl.id], x = 0;
        if (i === from) { t.style.transform = 'translate(' + dx + 'px,' + (Math.max(0, Math.min(m.dy, TEAR)) * 0.35) + 'px)'; return; }
        if (from < to && i > from && i <= to) x = -(s[from].w + GAP); else if (from > to && i >= to && i < from) x = s[from].w + GAP;
        t.style.transform = x ? 'translateX(' + x + 'px)' : '';
      });
    }
    function clearPreview() { order.forEach(function (k) { tabs[k].style.transform = ''; tabs[k].classList.remove('is-dragging'); }); }
    function commitOrder(d) {
      /* d is the finished drag record: end() has already cleared D, so never read the global here */
      clearPreview();
      if (!d || d.to === d.from) return;
      strip.classList.add('is-snap');
      order.splice(d.from, 1); order.splice(d.to, 0, d.id); order.forEach(function (k) { strip.appendChild(tabs[k]); });
      renderTabs(lastView); ctx.after(60, function () { strip.classList.remove('is-snap'); });
    }
    ctx.drag(strip, {
      selector: '.c09-tab',
      start: function (e, p, tab) {
        var id = tab.getAttribute('data-c09-tab');
        if (!isDocked(id)) return false;
        D = { id: id, from: order.indexOf(id), to: order.indexOf(id), slots: measure(), torn: false, warned: false };
        tab.classList.add('is-dragging'); select(id);
      },
      move: function (m) {
        if (!D) return;
        if (!D.torn) {
          if (m.dy > TEAR) {
            if (Object.keys(wins).length < MAX) {
              clearPreview();
              var ox = Math.min(150, MODS[D.id].size[0] * 0.3), oy = 19, w = tear(D.id, { x: m.x - ox, y: m.y - oy });
              if (w) { D.torn = true; D.win = w; D.ox = ox; D.oy = oy; }
            } else if (!D.warned) { D.warned = true; tear(D.id); }
          }
          if (!D.torn) { preview(m); return; }
        }
        setWinPos(D.win, m.x - D.ox, m.y - D.oy); hover(D.win, m);
      },
      end: function (r) {
        var d = D; D = null; justDragged = !!r.moved; ctx.after(0, function () { justDragged = false; });
        if (!d) return;
        if (d.torn) {
          var p = ctx.point(r.e);
          if (overStrip(p.y) && wins[d.id]) dock(d.id); else { hot(false, d.id); if (wins[d.id]) { parkCheck(wins[d.id]); reflow(); } }
          if (wins[d.id] && !ctx.static) wins[d.id].el.focus({ preventScroll: true });
        }
        else if (r.moved) commitOrder(d); else clearPreview();
      }
    });

    /* ---------- window drag and resize ---------- */
    ctx.drag(layer, {
      selector: '.c09-wbar',
      start: function (e, p, bar2) {
        if (e.target.closest('button')) return false;
        var w = wins[bar2.parentNode.getAttribute('data-win')]; if (!w) return false;
        raise(w); WD = { w: w, sx: w.x, sy: w.y };
      },
      move: function (m) { if (!WD) return; setWinPos(WD.w, WD.sx + m.dx, WD.sy + m.dy); hover(WD.w, m); },
      end: function (r) {
        var d = WD; WD = null; if (!d) return;
        var p = ctx.point(r.e);
        if (r.moved && overStrip(p.y) && wins[d.w.id]) dock(d.w.id); else { hot(false, d.w.id); if (r.moved && wins[d.w.id]) { parkCheck(d.w); reflow(); } }
      }
    });
    ctx.drag(layer, {
      selector: '.c09-rz',
      start: function (e, p, h) { var w = wins[h.parentNode.getAttribute('data-win')]; if (!w) return false; raise(w); RZ = { w: w, dir: h.getAttribute('data-dir'), sw: w.w, sh: w.h, sx: w.x }; },
      move: function (m) {
        if (!RZ) return; var s = frame(), w = RZ.w;
        if (RZ.dir.indexOf('e') >= 0) w.w = RF.clamp(RZ.sw + m.dx, 340, s.w - w.x);
        if (RZ.dir === 'w') { var nx = RF.clamp(RZ.sx + m.dx, 0, RZ.sx + RZ.sw - 340); w.x = nx; w.w = RZ.sx + RZ.sw - nx; }
        if (RZ.dir.indexOf('s') >= 0) w.h = RF.clamp(RZ.sh + m.dy, 240, Math.max(240, maxY() - w.y));
        place(w); if (w.parked) reflow();
      },
      end: function () { RZ = null; }
    });
    layer.addEventListener('pointerdown', function (e) { var el = e.target.closest ? e.target.closest('.c09-win') : null; if (el && wins[el.getAttribute('data-win')]) raise(wins[el.getAttribute('data-win')]); });

    /* ---------- clicks and keys ---------- */
    root.addEventListener('click', function (e) {
      var tg = e.target; if (!tg.closest) return;
      var sq = tg.closest('.c09-sk [data-act="skill-queue"]');
      if (sq) { e.preventDefault(); var qr = ctx.store.toggleSkill(sq.getAttribute('data-skill')); ctx.toast(qr.reason); return; }   /* in-pane toggle: keep keyboard focus here instead of opening the popover */
      if (tg.closest('[data-act]')) return;
      var t;
      if (tg.closest('[data-c09-hintx]')) { hintOff(true); return; }
      if ((t = tg.closest('[data-c09-tab]'))) {
        if (justDragged) return;
        var id = t.getAttribute('data-c09-tab');
        if (isTorn(id)) { dock(id); dblGuard = Date.now(); } else if (id === 'evidence' && isPopped()) popH.focus(); else select(id);
      } else if ((t = tg.closest('[data-c09-tear]'))) { toggleTear(t.getAttribute('data-c09-tear')); }
      else if ((t = tg.closest('[data-c09-dock]'))) { dock(t.getAttribute('data-c09-dock')); }
      else if ((t = tg.closest('[data-c09-goto]'))) { openModule(t.getAttribute('data-c09-goto')); }
      else if (tg.closest('[data-rf-open="popout"]')) { openPopout(); }
      else if ((t = tg.closest('[data-c09-ev]'))) { ST.evTab = t.getAttribute('data-c09-ev'); render(ctx.view()); }
      else if ((t = tg.closest('[data-c09-file]'))) { ST.evFile = t.getAttribute('data-c09-file'); render(ctx.view()); }
      else if ((t = tg.closest('[data-c09-focus]'))) { var f = t.getAttribute('data-c09-focus'); ST.skillFocus = ST.skillFocus === f ? '' : f; render(ctx.view()); }
      else if ((t = tg.closest('[data-c09-split]'))) { ST.split = t.getAttribute('data-c09-split') === '1'; render(ctx.view()); }
      else if (tg.closest('[data-c09-older]')) { ST.olderOpen = !ST.olderOpen; render(ctx.view()); }
    });
    root.addEventListener('dblclick', function (e) {
      var t = e.target.closest ? e.target.closest('[data-c09-tab]') : null; if (!t || Date.now() - dblGuard < 700) return;
      var id = t.getAttribute('data-c09-tab'); if (isDocked(id)) { var w = tear(id); if (w && !ctx.static) w.el.focus({ preventScroll: true }); }
    });
    function moveFocus(i) { var id = order[(i + order.length) % order.length]; rover = id; if (isDocked(id)) select(id); else renderTabs(lastView); tabs[id].focus({ preventScroll: true }); }
    ctx.onKey(function (e) {
      var t = e.target, inWin = t && t.closest ? t.closest('.c09-win') : null;
      if (e.key === 'Escape') { if (inWin) { e.preventDefault(); dock(inWin.getAttribute('data-win'), false, true); } return; }
      if (t && /input|textarea|select/i.test(t.tagName)) return;
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      var tabEl = t && t.closest ? t.closest('.c09-tab') : null, tid = tabEl ? tabEl.getAttribute('data-c09-tab') : null;
      var onRoot = !!(t && t.classList && t.classList.contains('rf-root'));
      if ((tabEl || onRoot) && (e.key === 'ArrowLeft' || e.key === 'ArrowRight')) {
        e.preventDefault(); var dir = e.key === 'ArrowRight' ? 1 : -1; tid = tid || active; var i = order.indexOf(tid);
        if (e.shiftKey) {
          var j = i + dir; if (j < 0 || j >= order.length) return;
          order.splice(i, 1); order.splice(j, 0, tid); order.forEach(function (k) { strip.appendChild(tabs[k]); }); tabs[tid].focus({ preventScroll: true }); renderTabs(lastView);
        } else moveFocus(i + dir);
        return;
      }
      if ((tabEl || onRoot) && e.key === 'Home') { e.preventDefault(); moveFocus(0); return; }
      if ((tabEl || onRoot) && e.key === 'End') { e.preventDefault(); moveFocus(order.length - 1); return; }
      if (/^[1-7]$/.test(e.key)) {
        var nid = order[parseInt(e.key, 10) - 1]; openModule(nid);
        if (isDocked(nid)) { rover = nid; renderTabs(lastView); if (!ctx.static) tabs[nid].focus({ preventScroll: true }); }   /* keyboard focus follows the visible tab, so T acts on what you see */
      } else if (e.key === 't' || e.key === 'T') { toggleTear(tid || active); }
    });

    ctx.subscribe(render);
    if (ctx.static) tear('evidence');
  }
});
