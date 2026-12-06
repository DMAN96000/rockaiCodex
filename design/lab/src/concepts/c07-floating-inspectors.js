/* c07 Floating Inspectors. Family 2, Pop-out workspaces.
   Rule: the desk is a calm base layer (it starts with no window open). Anything you click opens in a floating inspector next to it. The next click swaps the
   content of the unpinned "preview" in place; pin keeps it, so the next click opens a second. Unpinning never closes anything: two previews can coexist and the
   next click replaces the one you used least recently. Four windows at most. Drag to a screen edge to snap to an exact half. The desk size is re-read on resize.
   The top rail (model, skills, status, the decision) and the bottom dock (launchers, open windows) are never covered, because windows are clamped between them.
   Way back: Esc closes the front preview, the red dot closes any window, P pins or unpins, [ and ] snap, F fills, double-click a title bar fills. */
RF.register({
  id: 'c07', n: 7, family: 'popout', name: 'Floating Inspectors',
  oneLine: 'Click anything and it opens in a floating inspector. Pin one, open another, then snap the pair to the two halves of the screen.',
  howItWorks: 'The desk is a calm layer of cards. Every file, check, step, skill, model and decision opens in a frosted inspector window beside the thing you clicked. One unpinned preview window is swapped in place by your next click; pin it and the next click opens a second. Drag a title bar to a screen edge and it snaps to an exact half, so two windows make a side-by-side compare.',
  tryThis: [
    'Click a file under "Files touched", then click a different file. The preview window swaps in place instead of piling up.',
    'Pin the open diff with the pin button or P, click a test under Evidence, then press "Side by side" in the dock.',
    'Drag a window by its title bar to the left or right screen edge. A dashed guide shows the half it will snap to.',
    'Click a skill chip in the top rail, then a skill chip inside a diff hunk. The first window stays because you opened something from inside it.',
    'Press Esc to close the preview. Use the arrow keys on a focused title bar to move a window, Shift plus arrows to resize it.'
  ],
  bestFor: 'Comparing two details at once, such as a diff beside the test that proves it, without leaving the overview.',
  tradeoff: 'Windows cover the overview you are comparing against, so on a small screen the desk is mostly hidden behind two inspectors.',
  visual: 'Frosted glass desk. A dusk wallpaper in blue, lilac and peach, translucent white windows with traffic-light dots, deep slate text.',
  accent: '#4b5bd8',
  modules: {
    chat: 'Closed by default. Dock launcher (or C) opens a small thread window that can float or snap like any other.',
    model: 'Chip at the left of the top rail. It opens a model inspector with the next-run picker.',
    skills: 'Round chips in the top rail with a count (filled = applied, dashed ring = available). Each opens its description; the Skills launcher shows "5 of 8" and lists all eight.',
    project: 'Project brief card and a Files card on the desk. Both open inspectors; the project name in the rail reopens the brief.',
    run: 'Active run card with a clickable 7-step rail and the older run beneath it. Status, step and clock also stay in the top rail.',
    evidence: 'Evidence card and the dock launcher open the evidence inspector. Each check and file inside it opens its own window.',
    decisions: 'Decision card with options on the desk, and a dark "Needs you" pill in the rail that no window can cover.'
  },
  css: `
.rf-root { --rf-bg: #8f9be0; --rf-surface: #fff; --rf-wash: #eef0fb; --rf-wash2: #e0e4f5; --rf-fg: #1c2340; --rf-muted: #424a6b; --rf-line: #cdd2ea;
  --rf-accent: #4b5bd8; --rf-on-accent: #fff; --rf-focus: #2f3dc0; --rf-ok: #17794a; --rf-warn: #8f5400; --rf-bad: #b3382a; --rf-live: #2556c4;
  --rf-add: #def3e6; --rf-del: #fbe3df; --rf-pop-bg: rgba(255, 255, 255, .97);
  --rf-font: -apple-system, "SF Pro Text", "Segoe UI", Inter, sans-serif;
  --c07-ink: #3442c2; --c07-glass: rgba(255, 255, 255, .72); --c07-win: rgba(255, 255, 255, .86); }
.c07-wall { position: absolute; inset: 0; background:
  radial-gradient(58% 52% at 10% 6%, rgba(255, 255, 255, .42), transparent 64%), radial-gradient(48% 48% at 90% 12%, rgba(98, 120, 236, .55), transparent 68%),
  radial-gradient(62% 58% at 84% 96%, rgba(255, 200, 158, .8), transparent 70%), radial-gradient(46% 50% at 16% 90%, rgba(186, 146, 236, .65), transparent 70%),
  linear-gradient(160deg, #6f86d6 0%, #c9a7e8 52%, #f2b5a0 100%); }
.c07-wall svg { position: absolute; left: 0; bottom: 0; width: 100%; height: 38%; opacity: .55; }
.c07-pill { display: flex; align-items: center; gap: 10px; height: 48px; padding: 0 12px; border-radius: 24px; background: var(--c07-glass); backdrop-filter: blur(18px) saturate(1.4);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, .95), 0 0 0 1px rgba(255, 255, 255, .5), 0 8px 24px rgba(40, 50, 120, .16); }
.c07-sep { flex: none; width: 1px; height: 22px; background: rgba(60, 70, 140, .2); }
.c07-rail { position: absolute; left: 16px; right: 16px; top: 12px; height: 48px; display: flex; gap: 12px; z-index: 30; }
.c07-palette { flex: none; } .c07-pulse { flex: none; } .c07-need-wrap { flex: 1; min-width: 0; display: flex; justify-content: flex-end; }
.c07-brand { display: flex; align-items: center; gap: 9px; padding: 3px 8px 3px 2px; border-radius: 14px; text-align: left; line-height: 1.15; }
.c07-mark { width: 24px; height: 24px; border-radius: 50%; background: conic-gradient(from 210deg, #6f86d6, #c9a7e8, #f2b5a0, #6f86d6); box-shadow: inset 0 0 0 2px rgba(255, 255, 255, .8); }
.c07-brand b { display: block; font-size: 14px; font-weight: 680; } .c07-brand small { display: block; font-size: 12px; color: var(--rf-muted); }
.c07-palette .rf-model { background: rgba(255, 255, 255, .9); border: 0; border-radius: 12px; padding: 5px 11px; box-shadow: 0 0 0 1px rgba(60, 70, 140, .16); }
.c07-palette .rf-model-n { font-weight: 700; }
.c07-skills { display: flex; align-items: center; gap: 5px; } .c07-lab { font-size: 12.5px; color: var(--rf-muted); margin-right: 3px; font-weight: 600; white-space: nowrap; } .c07-lab b { color: var(--rf-fg); font-weight: 700; } .c07-gap { width: 6px; }
.c07-sk { width: 28px; height: 28px; border-radius: 50%; display: grid; place-items: center; font: 700 12px/1 var(--rf-font); letter-spacing: 0; text-align: center; border: 1.5px solid transparent; }
.c07-sk.is-applied { background: var(--rf-accent); color: #fff; } .c07-sk.is-available { background: rgba(255, 255, 255, .55); color: var(--rf-muted); border: 1.5px dashed rgba(66, 74, 107, .8); }
.c07-sk.is-queued { border: 2px solid var(--rf-accent); color: var(--c07-ink); }
.c07-sk:hover { transform: translateY(-1px); } .c07-sk.is-open { box-shadow: 0 0 0 2px #fff, 0 0 0 4px var(--rf-accent); }
.c07-statusbtn { border-radius: 10px; padding: 3px 6px; } .c07-statusbtn .rf-status { font-size: 14px; }
.c07-step { font-size: 13.5px; white-space: nowrap; } .c07-clock { font-weight: 700; font-size: 17px; font-variant-numeric: tabular-nums; letter-spacing: .01em; } .c07-clock-n { font-size: 12px; color: var(--rf-muted); margin-left: -4px; }
.c07-need { display: flex; align-items: center; gap: 10px; max-width: 520px; min-width: 0; height: 48px; padding: 0 14px 0 16px; border-radius: 24px; background: #1c2340; color: #fff; text-align: left;
  box-shadow: 0 8px 22px rgba(28, 35, 64, .3), inset 0 1px 0 rgba(255, 255, 255, .18); }
.c07-need:hover { background: #29325c; } .c07-need.is-open { box-shadow: 0 0 0 2px #fff, 0 0 0 4px #1c2340; }
.c07-need-t { flex: 1; min-width: 0; display: grid; gap: 2px; justify-items: start; } .c07-need-k { max-width: 100%; font-weight: 700; font-size: 12px; line-height: 18px; padding: 0 9px; border-radius: 999px; background: #ff8a6b; color: #3a1209; white-space: nowrap; } .c07-need.soon .c07-need-k { background: #ffd27a; color: #3b2800; } .c07-need.done .c07-need-k { background: #8fe0b2; color: #0c3320; }
.c07-need-q { max-width: 100%; font-size: 13px; line-height: 1.25; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; text-align: left; }
.c07-cards { position: absolute; left: 16px; right: 16px; top: 72px; bottom: 72px; display: grid; grid-template-columns: minmax(0, .92fr) minmax(0, 1.1fr) minmax(0, 1fr); gap: 16px; z-index: 1; }
.c07-col { display: flex; flex-direction: column; gap: 16px; min-height: 0; min-width: 0; }
.c07-card { position: relative; min-height: 0; display: flex; flex-direction: column; border-radius: 18px; background: rgba(255, 255, 255, .6); backdrop-filter: blur(14px) saturate(1.25);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, .85), 0 0 0 1px rgba(255, 255, 255, .42); overflow: hidden; }
.c07-card.grow { flex: 1 1 0; } .c07-card.fit { flex: 0 1 auto; }
.c07-ch { display: flex; align-items: center; gap: 10px; width: 100%; padding: 13px 14px 8px; flex: none; text-align: left; }
.c07-tile { flex: none; width: 28px; height: 28px; border-radius: 9px; display: grid; place-items: center; background: color-mix(in srgb, var(--c) 18%, #fff); color: var(--c); }
.c07-ch b { font-size: 15px; font-weight: 680; letter-spacing: -.004em; } .c07-ch .c07-sp { flex: 1; } .c07-sub { font-size: 13px; color: var(--rf-muted); }
.c07-pg { flex: none; display: inline-flex; color: var(--rf-muted); opacity: .5; } [data-c07-open]:hover .c07-pg, [data-c07-open]:focus-visible .c07-pg, .is-open > .c07-pg, .c07-sk:hover { opacity: 1; }
.c07-cb { flex: 1 1 auto; min-height: 0; padding: 2px 14px 14px; overflow: hidden; }
.c07-scroll { overflow: auto; }
.c07-row:hover, .c07-qrow:hover, .c07-st:hover, .c07-older:hover, .c07-trow:hover, .c07-mini:hover, .c07-stats:hover, .c07-modelline:hover, .c07-latest:hover, .c07-ch:hover, .c07-statusbtn:hover, .c07-brand:hover, .c07-chip:hover { background: rgba(255, 255, 255, .55); } .c07-ch:hover { border-radius: 14px 14px 0 0; }
.c07-row.is-open, .c07-latest.is-open, .c07-modelline.is-open, .c07-stats.is-open, .c07-qrow.is-open, .c07-st.is-open, .c07-older.is-open, .c07-trow.is-open, .c07-mini.is-open, .c07-ch.is-open { background: rgba(75, 91, 216, .13); box-shadow: inset 3px 0 0 var(--rf-accent); }
.c07-statusbtn.is-open, .c07-brand.is-open { background: rgba(75, 91, 216, .12); box-shadow: 0 0 0 2px var(--rf-accent); }
.c07-lead { font-size: 15.5px; line-height: 1.45; font-weight: 520; } .c07-p { font-size: 13.5px; margin: 6px 0; } .c07-muted { color: var(--rf-muted); }
.c07-done { margin: 5px 0 0; display: grid; gap: 3px; font-size: 13.5px; } .c07-done li { position: relative; padding-left: 20px; } .c07-done li::before { content: ""; position: absolute; left: 2px; top: 5px; width: 9px; height: 9px; border-radius: 50%; box-shadow: inset 0 0 0 1.5px var(--rf-muted); }
.c07-card[data-card="brief"] .c07-cb { display: flex; flex-direction: column; } .c07-chips { display: flex; flex-wrap: wrap; gap: 6px; margin-top: auto; padding-top: 8px; } .c07-chip { display: inline-flex; align-items: center; gap: 6px; padding: 2px 9px; border-radius: 999px; background: rgba(255, 255, 255, .7); box-shadow: 0 0 0 1px rgba(60, 70, 140, .14); font-size: 12.5px; }
.c07-chip i { flex: none; width: 8px; height: 8px; border-radius: 50%; background: var(--rf-muted); } .c07-chip.fact i { background: var(--rf-ok); } .c07-chip.hypothesis i { background: #c98900; } .c07-chip.rejected i { background: var(--rf-bad); } .c07-chip.preference i { background: var(--rf-accent); }
.c07-row { display: flex; align-items: center; gap: 10px; width: 100%; padding: 5px 10px; border-radius: 10px; font-size: 13.5px; text-align: left; } .c07-rows { padding: 0 6px 10px; display: grid; gap: 1px; }
.c07-fs { flex: none; width: 24px; height: 24px; border-radius: 7px; display: grid; place-items: center; font: 700 12px/1 var(--rf-mono); background: rgba(75, 91, 216, .14); color: var(--c07-ink); }
.c07-fs.A { background: #d5f0df; color: #0f5d37; } .c07-fs.planned { background: transparent; box-shadow: inset 0 0 0 1.5px var(--rf-muted); color: var(--rf-muted); border-radius: 50%; } .c07-fs.older { background: #fbe6c2; color: #6b3f00; width: auto; padding: 0 5px; }
.c07-path { flex: 1; min-width: 0; display: flex; white-space: nowrap; overflow: hidden; font-family: var(--rf-mono); font-size: 12.5px; } .c07-path i { flex: 0 100 auto; min-width: 0; overflow: hidden; text-overflow: ellipsis; font-style: normal; color: var(--rf-muted); } .c07-path b { flex: 0 1 auto; min-width: 0; overflow: hidden; text-overflow: ellipsis; font-weight: 650; }
.c07-meta { flex: none; font-size: 12.5px; color: var(--rf-muted); font-variant-numeric: tabular-nums; } .c07-meta .a { color: var(--rf-ok); font-weight: 650; } .c07-meta .d { color: var(--rf-bad); font-weight: 650; }
.c07-runtitle { font-size: 17px; line-height: 1.3; font-weight: 650; margin: 0 0 8px; } .c07-runtitle span { color: var(--rf-muted); font-weight: 600; margin-right: 6px; }
.c07-clockrow { display: flex; align-items: baseline; gap: 12px; margin-bottom: 12px; } .c07-bigclock { font-size: 34px; line-height: 1; font-weight: 700; font-variant-numeric: tabular-nums; letter-spacing: -.01em; } .c07-clockcap { font-size: 13px; color: var(--rf-muted); }
.c07-steps { display: grid; grid-template-columns: repeat(7, 1fr); margin: 4px -4px 10px; } .c07-st { position: relative; display: grid; justify-items: center; gap: 4px; padding: 6px 2px 5px; border-radius: 10px; font-size: 12.5px; text-align: center; min-width: 0; }
.c07-st::before { content: ""; position: absolute; top: 19px; right: 50%; width: 100%; height: 2px; background: var(--rf-muted); opacity: .35; } .c07-st:first-child::before { display: none; } .c07-st.s-done::before, .c07-st.s-current::before { background: var(--rf-ok); opacity: .8; } .c07-st.s-stopped::before { background: var(--rf-ok); opacity: .8; }
.c07-stn { position: relative; z-index: 1; width: 26px; height: 26px; border-radius: 50%; display: grid; place-items: center; font-weight: 700; font-size: 12.5px; background: #eef0fb; box-shadow: inset 0 0 0 1.5px var(--rf-muted); color: var(--rf-muted); }
.c07-st.s-done .c07-stn { background: var(--rf-ok); box-shadow: none; color: #fff; } .c07-st.s-current .c07-stn { background: var(--rf-live); box-shadow: 0 0 0 4px rgba(37, 86, 196, .22); color: #fff; } .c07-st.s-stopped .c07-stn { background: var(--rf-bad); box-shadow: 0 0 0 4px rgba(179, 56, 42, .2); color: #fff; }
.c07-stl { white-space: nowrap; font-size: 12px; } .c07-st.s-current .c07-stl, .c07-st.s-stopped .c07-stl { font-weight: 700; }
.c07-steps.mini { margin: 6px 0 4px; } .c07-steps.mini .c07-st { padding: 2px; pointer-events: none; } .c07-steps.mini .c07-st::before { top: 9px; } .c07-steps.mini .c07-stn { width: 16px; height: 16px; font-size: 0; }
.c07-last { font-size: 13.5px; margin: 0 0 10px; } .c07-last b { font-weight: 650; }
.c07-stats { display: flex; flex-wrap: wrap; gap: 6px; width: 100%; padding: 6px; margin: 0 -6px 8px; border-radius: 12px; text-align: left; } .c07-stat { display: inline-flex; gap: 6px; align-items: baseline; padding: 2px 9px; border-radius: 8px; background: rgba(255, 255, 255, .6); font-size: 12.5px; }
.c07-stat b { font-weight: 700; font-variant-numeric: tabular-nums; } .c07-stat.na { background: transparent; box-shadow: inset 0 0 0 1.5px rgba(66, 74, 107, .5); color: var(--rf-muted); } .c07-stat.na b { font-weight: 600; font-style: italic; }
.c07-pn { display: none; } .c07-nr { margin: 0 0 8px; font-size: 12.5px; line-height: 1.4; color: var(--rf-muted); } .c07-nr b { color: var(--rf-fg); font-weight: 650; white-space: nowrap; }
.c07-unf { margin-left: 4px; color: #6b3f00; font-weight: 600; }
.c07-modelline { display: flex; flex-wrap: wrap; gap: 4px 16px; width: 100%; padding: 7px 8px; border-radius: 10px; font-size: 13.5px; text-align: left; } .c07-modelline span { color: var(--rf-muted); } .c07-modelline b { color: var(--rf-fg); }
.c07-latest { display: grid; gap: 3px; width: 100%; padding: 7px 8px; margin-bottom: 4px; border-radius: 10px; text-align: left; } .c07-lev { display: grid; grid-template-columns: 44px 1fr; gap: 6px; font-size: 13px; } .c07-lev time { color: var(--rf-muted); font-variant-numeric: tabular-nums; } .c07-lev span:last-child { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.c07-older { display: block; width: 100%; text-align: left; padding: 2px 14px 14px; } .c07-card.dashed { background: rgba(255, 255, 255, .38); box-shadow: inset 0 0 0 1.5px rgba(66, 74, 107, .45); }
.c07-card.dashed .c07-ch { padding-bottom: 4px; } .c07-state { display: inline-flex; align-items: center; font-size: 13px; font-weight: 650; } .c07-state.t-stop { color: var(--rf-bad); }
.c07-q { font-size: 18px; line-height: 1.32; font-weight: 700; margin: 2px 0 6px; letter-spacing: -.005em; } .c07-why { font-size: 13.5px; color: var(--rf-muted); margin: 0 0 6px; }
.c07-tag { display: inline-block; padding: 1px 9px; border-radius: 999px; font-size: 12px; font-weight: 700; background: #b3382a; color: #fff; } .c07-tag.soon { background: #8f5400; } .c07-tag.later { background: #4a5272; } .c07-tag.done { background: #17794a; }
.c07-card .rf-opt { background: rgba(255, 255, 255, .82); border-color: rgba(60, 70, 140, .22); } .c07-card .rf-opt.is-rec { border-color: var(--rf-accent); } .c07-card .rf-opt.is-chosen, .c07-win .rf-opt.is-chosen { background: var(--rf-accent); color: #fff; }
.c07-card .rf-opt-h, .c07-win .rf-opt-h { color: var(--rf-muted); } .c07-card .rf-opt:hover, .c07-win .rf-opt:hover { border-color: var(--rf-accent); }
.c07-card .rf-options { gap: 5px; margin-top: 6px; } .c07-card .rf-opt { padding: 6px 12px; } .c07-card .rf-checklist { margin: 4px 0 2px; gap: 2px; } .c07-card .rf-checklist li { font-size: 13px; }
.c07-card[data-card="decision"] .c07-cb { display: flex; flex-direction: column; padding-bottom: 9px; } .c07-card .rf-answered { margin-top: 5px; } .c07-queue { margin-top: auto; padding-top: 4px; border-top: 1px solid rgba(60, 70, 140, .16); }
.c07-ob-gap { height: 0; } .c07-qrow { display: flex; align-items: flex-start; gap: 8px; width: 100%; padding: 3px 6px; border-radius: 8px; font-size: 13px; text-align: left; } .c07-qrow .c07-tag { flex: none; margin-top: 1px; } .c07-qrow .c07-pg { margin-top: 3px; }
.c07-card.is-answered .c07-qt { -webkit-line-clamp: 1; }
.c07-qt { flex: 1; min-width: 0; line-height: 1.3; display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2; overflow: hidden; }
.c07-verdict { font-size: 14px; font-weight: 600; line-height: 1.35; margin: 0 0 8px; } .c07-verdict.t-ok { color: var(--rf-ok); } .c07-verdict.t-stop { color: var(--rf-bad); } .c07-verdict.t-live { color: var(--rf-live); }
.c07-mini { display: flex; align-items: center; gap: 8px; width: 100%; padding: 4px 8px; border-radius: 9px; font-size: 13.5px; text-align: left; } .c07-mini .k { color: var(--rf-muted); flex: none; width: 92px; } .c07-mini .v { flex: 1; min-width: 0; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.c07-dt { flex: none; width: 10px; height: 10px; border-radius: 50%; box-shadow: inset 0 0 0 1.5px var(--rf-muted); } .c07-dt.ok { background: var(--rf-ok); box-shadow: none; } .c07-dt.warn { background: #c98900; box-shadow: none; } .c07-dt.bad { background: var(--rf-bad); box-shadow: none; }
.c07-btn { display: inline-flex; align-items: center; gap: 7px; padding: 6px 13px; border-radius: 10px; background: var(--rf-accent); color: #fff; font-weight: 650; font-size: 13.5px; } .c07-btn:hover { filter: brightness(1.1); }
.c07-btn.ghost { background: rgba(255, 255, 255, .8); color: var(--c07-ink); box-shadow: 0 0 0 1.5px var(--rf-accent); } .c07-foot { margin-top: 8px; display: flex; }
.c07-desk { position: absolute; left: 0; right: 0; top: 72px; bottom: 72px; z-index: 5; pointer-events: none; }
.c07-win { container: c07w / inline-size; position: absolute; pointer-events: auto; display: flex; flex-direction: column; min-width: 300px; min-height: 180px; overflow: hidden; resize: both; border-radius: 14px; background: var(--c07-win);
  backdrop-filter: blur(18px) saturate(1.5); box-shadow: inset 0 1px 0 rgba(255, 255, 255, .95), 0 0 0 1px rgba(255, 255, 255, .6), 0 3px 10px rgba(40, 48, 110, .12), 0 14px 34px rgba(40, 48, 110, .16); animation: c07-pop .22s cubic-bezier(.2, .9, .3, 1.15) both; }
.c07-win.is-front { box-shadow: inset 0 1px 0 #fff, 0 0 0 1px rgba(255, 255, 255, .8), 0 6px 16px rgba(40, 48, 110, .2), 0 28px 64px rgba(40, 48, 110, .34); }
.c07-win.is-glide { transition: left .26s cubic-bezier(.2, .85, .25, 1), top .26s cubic-bezier(.2, .85, .25, 1), width .26s cubic-bezier(.2, .85, .25, 1), height .26s cubic-bezier(.2, .85, .25, 1); }
.c07-win.is-dragging { box-shadow: inset 0 1px 0 #fff, 0 0 0 1px rgba(255, 255, 255, .85), 0 12px 28px rgba(40, 48, 110, .26), 0 40px 90px rgba(40, 48, 110, .38); cursor: grabbing; } .c07-win[data-snap] { border-radius: 10px; }
.c07-win.is-pulse { animation: c07-pulse .5s ease-out; } .c07-win.is-pinned::before { content: ""; position: absolute; left: 0; right: 0; top: 0; height: 3px; z-index: 2; background: linear-gradient(90deg, #4b5bd8, #a37bde, #f08f78); }
@keyframes c07-swap { from { opacity: .2; transform: translateY(5px); } to { opacity: 1; transform: none; } } .c07-body.is-swap { animation: c07-swap .2s ease-out; }
@keyframes c07-pop { from { opacity: 0; transform: translateY(8px) scale(.97); } to { opacity: 1; transform: none; } }
@keyframes c07-pulse { 0% { box-shadow: 0 0 0 0 rgba(75, 91, 216, .75), 0 28px 64px rgba(40, 48, 110, .34); } 100% { box-shadow: 0 0 0 14px rgba(75, 91, 216, 0), 0 28px 64px rgba(40, 48, 110, .34); } }
@media (prefers-reduced-motion: reduce) { .c07-win, .c07-win.is-pulse, .c07-body.is-swap { animation: none; } }
.c07-win::-webkit-resizer { background: transparent; }
.c07-grip { position: absolute; right: 4px; bottom: 4px; width: 14px; height: 14px; pointer-events: none; opacity: .5; color: var(--rf-muted); }
.c07-bar { flex: none; display: flex; align-items: center; gap: 10px; height: 44px; padding: 0 10px 0 14px; cursor: grab; touch-action: none; user-select: none; background: rgba(255, 255, 255, .55); border-bottom: 1px solid rgba(60, 70, 140, .13); }
.c07-win:not(.is-front) .c07-bar { background: rgba(255, 255, 255, .28); } .c07-win:not(.is-front) .c07-wt { color: var(--rf-muted); }
.c07-dots { display: flex; gap: 8px; } .c07-dot { position: relative; width: 14px; height: 14px; border-radius: 50%; display: grid; place-items: center; box-shadow: inset 0 0 0 1px rgba(0, 0, 0, .16); color: rgba(0, 0, 0, .62); }
.c07-dot::after { content: ""; position: absolute; inset: -5px; } .c07-dot svg { opacity: 0; width: 9px; height: 9px; } .c07-dots:hover .c07-dot svg, .c07-dot:focus-visible svg { opacity: 1; }
.c07-dot.r { background: #ff6159; } .c07-dot.y { background: #ffbd2e; } .c07-dot.g { background: #28c941; } .c07-win:not(.is-front):not(:hover) .c07-dot { background: #c3c8e0; }
.c07-wi { flex: none; display: inline-flex; color: var(--c07-ink); } .c07-wt { flex: 1; min-width: 0; font-size: 14px; font-weight: 650; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; } .c07-wt i { font-style: normal; font-weight: 500; color: var(--rf-muted); }
.c07-wtag { flex: none; font-size: 12px; font-weight: 600; padding: 1px 9px; border-radius: 999px; background: rgba(28, 35, 64, .08); color: var(--rf-muted); } .c07-win.is-pinned .c07-wtag { background: rgba(75, 91, 216, .15); color: var(--c07-ink); }
.c07-pin { flex: none; width: 28px; height: 28px; border-radius: 8px; display: grid; place-items: center; color: var(--rf-muted); } .c07-pin:hover { background: rgba(75, 91, 216, .12); color: var(--c07-ink); } .c07-pin[aria-pressed="true"] { background: var(--rf-accent); color: #fff; }
.c07-body { flex: 1; min-height: 0; overflow: auto; padding: 12px 16px 20px; font-size: 13.5px; } .c07-body.is-chat { display: flex; flex-direction: column; padding: 0; overflow: hidden; }
.c07-body h4 { margin: 18px 0 6px; font-size: 13px; font-weight: 700; } .c07-body h4:first-child { margin-top: 2px; } .c07-body h4 small { font-weight: 500; color: var(--rf-muted); margin-left: 6px; font-size: 12.5px; }
.c07-body p { margin: 4px 0; } .c07-note { font-size: 12.5px; color: var(--rf-muted); } .c07-body ul.c07-dots-l { padding-left: 18px; list-style: disc; } .c07-body ul.c07-dots-l li { margin: 2px 0; }
.c07-wlead { font-size: 16px; font-weight: 650; line-height: 1.35; margin: 0 0 4px; } .c07-hd { display: flex; align-items: center; gap: 10px; margin-bottom: 8px; }
.c07-mono { flex: none; display: inline-grid; place-items: center; width: 34px; height: 34px; border-radius: 50%; font: 700 13px/1 var(--rf-font); background: var(--rf-accent); color: #fff; } .c07-mono.off { background: transparent; color: var(--rf-muted); box-shadow: inset 0 0 0 1.5px var(--rf-muted); }
.c07-state-chip { display: inline-block; font-size: 12.5px; font-weight: 650; padding: 1px 9px; border-radius: 999px; background: rgba(75, 91, 216, .13); color: var(--c07-ink); } .c07-state-chip.s-stopped, .c07-state-chip.bad { background: #fbe3df; color: #8c2418; } .c07-state-chip.s-done, .c07-state-chip.ok { background: #d5f0df; color: #0f5d37; } .c07-state-chip.s-current { background: #dbe5fb; color: #17419a; } .c07-state-chip.na { background: transparent; box-shadow: inset 0 0 0 1.5px rgba(66, 74, 107, .5); color: var(--rf-muted); }
.c07-trio { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin: 8px 0 4px; } .c07-tcell { padding: 9px 10px; border-radius: 12px; background: rgba(255, 255, 255, .8); box-shadow: 0 0 0 1px rgba(60, 70, 140, .14); font-size: 12.5px; } .c07-tcell.na { background: transparent; box-shadow: inset 0 0 0 1.5px rgba(66, 74, 107, .4); }
.c07-tcell span { display: block; color: var(--rf-muted); } .c07-tcell b { display: block; font-size: 14.5px; margin: 1px 0 2px; line-height: 1.25; }
.c07-trow { display: grid; grid-template-columns: minmax(0, 1fr) auto auto; align-items: baseline; gap: 2px 12px; width: 100%; padding: 6px 8px; border-radius: 9px; text-align: left; font-size: 12.5px; } .c07-trow code { font-weight: 650; word-break: break-all; } .c07-trow .rf-test-b, .c07-trow .rf-test-c { font-size: 12.5px; }
.c07-trow + .c07-trow { box-shadow: 0 -1px 0 rgba(60, 70, 140, .1); }
.c07-ba { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; } .c07-bac { padding: 9px 11px; border-radius: 11px; font-size: 13px; background: rgba(255, 255, 255, .8); box-shadow: 0 0 0 1px rgba(60, 70, 140, .14); } .c07-bac b { display: block; margin-bottom: 3px; } .c07-bac.bad { background: #fdeceb; box-shadow: 0 0 0 1px #e3a59d; } .c07-bac.good { background: #e8f6ee; box-shadow: 0 0 0 1px #8fcfa8; } .c07-bac.na { background: transparent; box-shadow: inset 0 0 0 1.5px rgba(66, 74, 107, .4); color: var(--rf-muted); }
.c07-body .rf-diff { margin: 0 0 10px; } .c07-body .rf-dl code { white-space: pre-wrap; overflow-wrap: anywhere; } .c07-body .rf-dl { white-space: normal; }
.c07-body .rf-skill.sm .rf-skill-mono, .c07-body .rf-hunk-skills .rf-skill-mono { width: 24px; height: 24px; }
.c07-body .rf-skill-mono, .c07-body .rf-tag, .c07-body .rf-diff-status, .c07-body .rf-diff-partial, .c07-body .rf-step-n, .c07-body .rf-msg-w { font-size: 12px; } .c07-card .rf-opt-l em, .c07-win .rf-opt-l em { font-size: 12px; }
.c07-sn { flex: none; display: inline-grid; place-items: center; width: 24px; height: 24px; border-radius: 50%; font-size: 12px; font-weight: 700; background: #eef0fb; box-shadow: inset 0 0 0 1.5px var(--rf-muted); color: var(--rf-muted); } .c07-sn.s-done { background: var(--rf-ok); box-shadow: none; color: #fff; } .c07-sn.s-current { background: var(--rf-live); box-shadow: none; color: #fff; } .c07-sn.s-stopped { background: var(--rf-bad); box-shadow: none; color: #fff; }
.c07-ev { list-style: none; display: grid; gap: 4px; } .c07-ev li { display: grid; grid-template-columns: 46px 1fr; gap: 8px; font-size: 13px; } .c07-ev time { color: var(--rf-muted); font-variant-numeric: tabular-nums; }
.c07-mrow { display: flex; gap: 12px; padding: 10px 12px; border-radius: 12px; background: rgba(255, 255, 255, .8); box-shadow: 0 0 0 1px rgba(60, 70, 140, .14); margin-bottom: 8px; } .c07-mrow.is-next { box-shadow: 0 0 0 2px var(--rf-accent); } .c07-mrow > div { flex: 1; min-width: 0; } .c07-mrow p { margin: 2px 0; font-size: 13px; color: var(--rf-muted); }
.c07-mrow .rf-pop-btn { margin: 0; align-self: flex-start; } .c07-roles { display: flex; gap: 5px; flex-wrap: wrap; margin: 3px 0; }
.c07-skrow { display: flex; align-items: center; gap: 10px; width: 100%; padding: 6px 8px; border-radius: 10px; text-align: left; } .c07-skrow:hover { background: rgba(75, 91, 216, .1); } .c07-skrow.is-open { background: rgba(75, 91, 216, .13); box-shadow: inset 3px 0 0 var(--rf-accent); }
.c07-skrow .c07-mono { width: 30px; height: 30px; font-size: 12px; } .c07-skrow div { flex: 1; min-width: 0; } .c07-skrow small { display: block; font-size: 12.5px; color: var(--rf-muted); } .c07-skrow em { font-style: normal; font-size: 12.5px; color: var(--rf-muted); }
.c07-thread-wrap { flex: 1; min-height: 0; overflow: auto; padding: 12px 14px; } .c07-chatfoot { flex: none; padding: 8px 12px 12px; border-top: 1px solid rgba(60, 70, 140, .13); background: rgba(255, 255, 255, .5); } .c07-chatfoot .c07-note { margin: 6px 2px 0; }
.c07-guide { position: absolute; z-index: 5; pointer-events: none; opacity: 0; border-radius: 14px; background: rgba(75, 91, 216, .16); border: 2px dashed rgba(52, 66, 194, .75); display: grid; place-items: center; transition: opacity .14s, left .18s, top .18s, width .18s, height .18s; }
.c07-guide[data-on] { opacity: 1; } .c07-guide span { padding: 5px 14px; border-radius: 999px; background: #fff; color: var(--c07-ink); font-weight: 700; font-size: 13.5px; box-shadow: 0 4px 14px rgba(40, 48, 110, .2); }
.c07-dock { position: absolute; left: 16px; right: 16px; bottom: 12px; height: 48px; z-index: 30; display: flex; align-items: center; gap: 10px; padding: 0 8px 0 8px; border-radius: 24px; background: var(--c07-glass); backdrop-filter: blur(18px) saturate(1.4);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, .95), 0 0 0 1px rgba(255, 255, 255, .5), 0 8px 24px rgba(40, 50, 120, .16); }
.c07-launch { display: flex; gap: 2px; flex: none; } .c07-launch .is-open { background: #fff; box-shadow: inset 0 0 0 1.5px var(--rf-accent); }
.c07-launch button { display: inline-flex; align-items: center; gap: 7px; height: 34px; padding: 0 12px; border-radius: 17px; font-size: 13.5px; font-weight: 600; } .c07-launch button:hover { background: rgba(255, 255, 255, .7); }
.c07-launch .c07-badge { font-size: 12px; font-weight: 700; padding: 0 6px; border-radius: 999px; background: rgba(28, 35, 64, .1); color: var(--rf-muted); }
.c07-tasks { flex: 1; min-width: 0; display: flex; gap: 6px; } .c07-empty { font-size: 13px; color: var(--rf-muted); padding-left: 4px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.c07-task { flex: 0 1 172px; min-width: 64px; display: inline-flex; align-items: center; gap: 7px; height: 34px; padding: 0 11px; border-radius: 12px; background: rgba(255, 255, 255, .5); font-size: 13px; box-shadow: 0 0 0 1px rgba(60, 70, 140, .12); }
.c07-task:hover { background: rgba(255, 255, 255, .85); } .c07-task.is-front { background: #fff; box-shadow: 0 0 0 1px rgba(60, 70, 140, .2), inset 0 -3px 0 var(--rf-accent); font-weight: 650; }
.c07-task .t { flex: 1; min-width: 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; text-align: left; } .c07-task .p { flex: none; display: inline-flex; color: var(--c07-ink); }
.c07-dock-r { flex: none; display: flex; align-items: center; gap: 10px; } .c07-tile-btn { display: inline-flex; align-items: center; gap: 7px; height: 34px; padding: 0 14px; border-radius: 17px; font-size: 13.5px; font-weight: 650; background: rgba(28, 35, 64, .9); color: #fff; } .c07-tile-btn:hover { background: #29325c; } .c07-tile-btn[aria-disabled="true"] { background: rgba(28, 35, 64, .12); color: var(--rf-muted); }
.c07-hint { font-size: 12.5px; color: var(--rf-muted); white-space: nowrap; } .c07-hint kbd { font: 650 12px var(--rf-mono); padding: 0 5px; border-radius: 5px; background: rgba(255, 255, 255, .8); box-shadow: 0 0 0 1px rgba(60, 70, 140, .2); }
.rf-toast { bottom: 76px; }
@container rf (max-width: 1250px) {
  .c07-brand small, .c07-lab, .c07-hint, .c07-clock-n { display: none; } .c07-rail { gap: 8px; left: 12px; right: 12px; } .c07-pill { padding: 0 9px; gap: 7px; } .c07-pulse { gap: 8px; }
  .c07-brand b { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; } .c07-brand { padding-right: 2px; } .c07-pn { display: inline; }
  .c07-unf { margin-left: 1px; } .c07-unf span { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; } .c07-unf::before { content: ""; display: inline-block; width: 9px; height: 9px; border-radius: 50%; background: #c98900; vertical-align: -1px; }
  .c07-step .long { display: none; } .c07-need { padding: 0 11px 0 12px; gap: 8px; }
  .c07-cards { left: 12px; right: 12px; gap: 12px; } .c07-col { gap: 12px; } .c07-dock { left: 12px; right: 12px; } .c07-launch button { padding: 0 9px; gap: 6px; } .c07-task { flex-basis: 140px; padding: 0 9px; }
  .c07-why, .c07-bdone, .c07-stats .c07-stat:not(.na), .c07-card .rf-checklist, .c07-card .c07-verdict { display: none; } .c07-q { font-size: 16.5px; } .c07-lead { font-size: 14.5px; } .c07-bigclock { font-size: 28px; } .c07-clockrow { margin-bottom: 6px; }
  .c07-st:not(.s-current):not(.s-stopped) .c07-stl { display: none; } .c07-mini .k { width: 78px; } .c07-trio { grid-template-columns: 1fr; } .c07-ba { grid-template-columns: 1fr; }
}
@container c07w (max-width: 440px) { .c07-trio, .c07-ba { grid-template-columns: 1fr; } }
@container rf (max-height: 780px) {
  .c07-ch { padding-top: 9px; padding-bottom: 5px; } .c07-cb { padding-bottom: 10px; } .c07-runtitle { font-size: 15.5px; margin-bottom: 4px; } .c07-last, .c07-latest { display: none; } .c07-card.dashed .c07-steps { display: none; }
  .c07-row { padding-top: 4px; padding-bottom: 4px; } .c07-card .rf-opt { padding: 5px 11px; } .c07-card .rf-opt-h { display: none; } .c07-queue .c07-sub { display: none; } .c07-mini { padding-top: 3px; padding-bottom: 3px; }
  .c07-skrow { padding-top: 3px; padding-bottom: 3px; } .c07-bcons { display: none; } .c07-modelline { padding: 3px 8px; } .c07-steps { margin-bottom: 4px; } .c07-q { margin-bottom: 4px; }
}
`,
  mount: function (root, ctx) {
    var esc = ctx.esc, ui = ctx.ui, icon = ctx.icon, store = ctx.store, fmt = ctx.fmt;
    var TOP = 72, BOT = 72, MAXWIN = 4;
    var wins = [];      // back to front
    var seq = 0, booted = false, lastV = null;
    var KIND_IC = { evidence: 'evidence', file: 'file', check: 'check', step: 'clock', skill: 'skill', skills: 'skill', model: 'model', older: 'history', decision: 'decision', chat: 'chat', brief: 'project', run: 'play' };
    var SIZES = { evidence: [600, 680], file: [580, 560], check: [470, 420], step: [440, 360], skill: [430, 440], skills: [420, 612], model: [470, 560], older: [500, 600], decision: [490, 520], chat: [380, 470], brief: [540, 640], run: [500, 620] };
    var POPG = '<span class="c07-pg">' + icon('popout', 13) + '</span>';
    var WAVES = '<svg viewBox="0 0 1440 300" preserveAspectRatio="none" aria-hidden="true" fill="none" stroke="#fff" stroke-width="1.6">' +
      [0, 1, 2, 3, 4].map(function (i) { var y = 120 + i * 34; return '<path d="M0 ' + y + ' C 180 ' + (y - 50) + ' 360 ' + (y + 40) + ' 560 ' + y + ' S 940 ' + (y - 46) + ' 1130 ' + y + ' S 1340 ' + (y + 36) + ' 1440 ' + (y - 10) + '" opacity="' + (0.8 - i * 0.14) + '"/>'; }).join('') + '</svg>';

    /* ---------- small helpers ---------- */
    function q(sel, el) { return (el || root).querySelector(sel); }
    function qa(sel, el) { return Array.prototype.slice.call((el || root).querySelectorAll(sel)); }
    function clamp(v, lo, hi) { return Math.max(lo, Math.min(hi, v)); }
    function deskSize() { var s = ctx.size(); return { w: Math.max(320, s.w), h: Math.max(220, s.h - TOP - BOT) }; }
    function kindOf(key) { return key.split(':')[0]; }
    function argOf(key) { var i = key.indexOf(':'); return i < 0 ? '' : key.slice(i + 1); }
    function ob(key, cls, inner, label, title) { return '<button type="button" class="' + cls + '" data-c07-open="' + esc(key) + '"' + (label ? ' aria-label="' + esc(label) + '"' : '') + (title ? ' title="' + esc(title) + '"' : '') + '>' + inner + '</button>'; }
    function activeEl() { var r = root.getRootNode(); return r && r.activeElement; }
    function sigOf(el) { return el.tagName + '|' + ['data-c07-open', 'data-act', 'data-decision', 'data-option', 'data-skill', 'data-model', 'data-w', 'data-c07-queue', 'data-c07-focus', 'data-c07-tile'].map(function (a) { return el.getAttribute(a) || ''; }).join('|'); }
    function findBySig(container, sig) { var all = qa('button,a,input', container); for (var i = 0; i < all.length; i++) if (sigOf(all[i]) === sig) return all[i]; return null; }
    function setHtml(el, html) {
      if (el.__sig === html) return;
      el.__sig = html;
      var ae = activeEl(), sig = ae && el.contains(ae) ? sigOf(ae) : null;
      var sc = qa('.c07-scroll', el).map(function (s) { return s.scrollTop; });
      el.innerHTML = html;
      qa('.c07-scroll', el).forEach(function (s, i) { s.scrollTop = sc[i] || 0; });
      if (sig && !ctx.static) { var n = findBySig(el, sig); if (n) n.focus({ preventScroll: true }); }
    }
    function keyOf(el) {
      var k = el.getAttribute('data-c07-open'); if (k) return k;
      var a = el.getAttribute('data-act');
      if (a === 'skill-info') return 'skill:' + el.getAttribute('data-skill');
      if (a === 'model-info') return 'model';
      return '';
    }
    function markAll() {
      var open = {}; wins.forEach(function (w) { open[w.key] = true; });
      qa('[data-c07-open],[data-act="skill-info"],[data-act="model-info"]').forEach(function (el) { var k = keyOf(el); el.classList.toggle('is-open', !!(k && open[k])); });
    }
    function bars(n) { var o = ''; for (var i = 1; i <= 5; i++) o += '<i class="' + (i <= n ? 'on' : '') + '"></i>'; return '<span class="rf-bars" aria-label="' + n + ' of 5">' + o + '</span>'; }
    function split(path) { var i = path.lastIndexOf('/'); return { dir: i < 0 ? '' : path.slice(0, i + 1), base: path.slice(i + 1) }; }
    function pathHtml(p) { var s = split(p); return '<span class="c07-path" title="' + esc(p) + '"><i>' + esc(s.dir) + '</i><b>' + esc(s.base) + '</b></span>'; }
    function decisionFor(v, id) { return id === 'primary' ? v.decision : v.decisions.filter(function (d) { return d.id === id; })[0] || null; }
    function skillOf(v, id) { return v.skills.filter(function (s) { return s.id === id; })[0] || null; }
    function nf(html) { return '<p class="c07-p c07-muted">' + html + '</p>'; }
    var CAND = { pass: 'Pass', fail: 'Fail', pending: 'Not run yet', not_run: 'Not run', na: 'n/a' };
    function stateLabel(s) { return { done: 'Done', current: 'In progress', stopped: 'Stopped', pending: 'Not started', notreached: 'Not reached' }[s] || s; }

    /* ---------- shell ---------- */
    function card(id, c, cls) { return '<section class="c07-card ' + cls + '" data-card="' + id + '" style="--c:' + c + '"></section>'; }
    root.innerHTML = '<div class="c07-wall">' + WAVES + '</div>' +
      '<header class="c07-rail"><div class="c07-pill c07-palette"></div><div class="c07-pill c07-pulse"></div><div class="c07-need-wrap"></div></header>' +
      '<main class="c07-cards"><div class="c07-col">' + card('brief', '#2c7a8e', 'grow') + card('files', '#4b5bd8', 'fit') + '</div><div class="c07-col">' + card('run', '#4b5bd8', 'grow') + card('older', '#8a5a12', 'fit dashed') + '</div>' +
      '<div class="c07-col">' + card('decision', '#c4492f', 'grow') + card('evidence', '#7d4cc4', 'fit') + '</div></main>' +
      '<div class="c07-desk"><div class="c07-guide"><span></span></div></div><footer class="c07-dock"></footer>';
    var desk = q('.c07-desk'), guide = q('.c07-guide');

    /* ---------- base layer ---------- */
    function head(ic, title, key, extra) {
      var inner = '<span class="c07-tile">' + icon(ic, 16) + '</span><b>' + title + '</b><span class="c07-sp"></span>' + (extra || '') + (key ? POPG : '');
      return key ? ob(key, 'c07-ch', inner) : '<div class="c07-ch">' + inner + '</div>';
    }
    function renderPalette(v) {
      var on = v.skills.filter(function (s) { return s.applied; }), off = v.skills.filter(function (s) { return !s.applied; });
      var chip = function (s) {
        return '<button type="button" class="c07-sk ' + (s.applied ? 'is-applied' : 'is-available') + (s.queued && !s.applied ? ' is-queued' : '') + '" data-rf="skill" data-act="skill-info" data-skill="' + esc(s.id) + '" title="' + esc(s.name + (s.applied ? ' (applied to run ' + v.run.num + ')' : ' (available, not applied)')) + '" aria-label="Skill: ' + esc(s.name) + ', ' + (s.applied ? 'applied' : 'available') + '">' + esc(s.mono) + '</button>';
      };
      return ob('brief', 'c07-brand', '<span class="c07-mark"></span><span><b>' + esc(v.project.name) + '</b><small>main ' + esc(v.project.baseCommit) + '</small></span>', 'Project brief for ' + v.project.name, 'Project brief: ' + v.project.name + ', main at ' + v.project.baseCommit) +
        '<span class="c07-sep"></span>' + ui.modelChip(v) + '<span class="c07-sep"></span>' +
        '<span class="c07-skills" role="group" aria-label="Skills: ' + on.length + ' applied, ' + off.length + ' available"><span class="c07-lab">Skills <b>' + on.length + '</b> applied</span>' + on.map(chip).join('') + '<i class="c07-gap"></i><span class="c07-lab" title="Dashed rings are available but not applied to this run">' + off.length + ' more</span>' + off.map(chip).join('') + '</span>';
    }
    function renderPulse(v) {
      var r = v.run, note = { running: '', interrupted: 'stopped', ready: 'final' }[v.scenario];
      return ob('run', 'c07-statusbtn', ui.statusChip(v), 'Run ' + r.num + ' log. Status ' + r.statusLabel) + '<span class="c07-step" data-rf="step">Step ' + r.stepNo + ' of 7<span class="long"> · ' + esc(r.step.short) + '</span></span>' +
        '<span class="c07-clock" data-rf="elapsed">' + esc(r.elapsedText) + '</span>' + (note ? '<span class="c07-clock-n">' + note + '</span>' : '');
    }
    function renderNeed(v) {
      var d = v.decision, cls = d.answered ? 'done' : (d.priority === 'now' ? '' : 'soon');
      return '<button type="button" class="c07-need ' + cls + '" data-rf="decision" data-c07-open="decision:primary" title="' + esc(d.question) + '"><span class="c07-need-t"><span class="c07-need-k">' + (d.answered ? 'Answered' : (d.priority === 'now' ? 'Needs you now' : 'Needs you soon')) + '</span><span class="c07-need-q">' + esc(d.answered ? d.answeredOption.label + ': ' + d.question : d.question) + '</span></span>' + icon('chevron-right', 15) + '</button>';
    }
    function cardBrief(v) {
      var kinds = [['fact', 'fact', 'facts'], ['hypothesis', 'hypothesis', 'hypotheses'], ['rejected', 'rejected', 'rejected'], ['preference', 'preference', 'preferences'], ['issue', 'known issue', 'known issues']];
      var chips = kinds.map(function (k) { var n = v.notes.filter(function (x) { return x.kind === k[0]; }).length; return n ? ob('brief', 'c07-chip ' + k[0], '<i></i>' + n + ' ' + (n === 1 ? k[1] : k[2]), '', k[0] === 'rejected' ? n + (n === 1 ? ' rejected approach' : ' rejected approaches') : '') : ''; }).join('');
      return head('project', 'Project brief', 'brief', '<span class="c07-sub c07-pn">' + esc(v.project.name) + '</span>') + '<div class="c07-cb"><p class="c07-lead">' + esc(v.brief.request) + '</p><div class="c07-bdone"><p class="c07-sub" style="margin-top:10px">Definition of done</p><ul class="c07-done">' +
        v.brief.done.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul><p class="c07-sub c07-bcons" style="margin-top:10px">Constraints</p><ul class="c07-done c07-bcons">' + v.brief.constraints.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul></div><div class="c07-chips">' + chips + '</div></div>';
    }
    function cardFiles(v) {
      var rows = v.diff.files.map(function (f) { return { path: f.path, st: f.status, meta: '<span class="a">+' + f.add + '</span> <span class="d">−' + f.del + '</span>' + (f.complete ? '' : ' <span class="c07-unf" title="Still being written"><span>unfinished</span></span>') }; })
        .concat(v.diff.planned.map(function (f) { return { path: f.path, st: 'planned', meta: 'planned' }; }))
        .concat(v.files.filter(function (f) { return f.status === 'older'; }).map(function (f) { return { path: f.path, st: 'older', meta: 'half-changed' }; }));
      return head('file', 'Files touched', '', '<span class="c07-sub">' + v.diff.totals.files + ' of 6 written</span>') + '<div class="c07-rows c07-scroll">' + rows.map(function (r) {
        return ob('file:' + r.path, 'c07-row', '<span class="c07-fs ' + r.st + '" title="' + (r.st === 'M' ? 'Edited' : r.st === 'A' ? 'New file' : r.st === 'planned' ? 'Planned, not written yet' : 'Left half-changed by run #41') + '">' + (r.st === 'planned' ? '' : (r.st === 'older' ? '#41' : r.st)) + '</span>' + pathHtml(r.path) + '<span class="c07-meta">' + r.meta + '</span>' + POPG);
      }).join('') + '</div>';
    }
    function cardRun(v) {
      var r = v.run, clockCap = { running: 'Clock running', interrupted: 'Clock stopped at the last heartbeat', ready: 'Final time' }[v.scenario];
      var steps = '<div class="c07-steps" role="list">' + v.steps.map(function (s) { return ob('step:' + s.n, 'c07-st s-' + s.state, '<span class="c07-stn">' + s.n + '</span><span class="c07-stl">' + esc(s.short) + '</span>', 'Step ' + s.n + ': ' + s.label + '. ' + stateLabel(s.state)); }).join('') + '</div>';
      var stats = v.metrics.filter(function (m) { return m.key !== 'elapsed'; }).map(function (m) {
        return '<span class="c07-stat' + (m.available ? '' : ' na') + '" title="' + esc(m.available ? m.label : m.label + ': ' + m.reason) + '"><span>' + esc(m.label) + '</span><b>' + (m.available ? esc(m.value) : 'n/a') + '</b></span>';
      }).join('');
      var na = v.metrics.filter(function (m) { return m.key !== 'elapsed' && !m.available; }), why = function (key, label) { var m = na.filter(function (x) { return x.key === key; })[0]; return m ? '<b>' + label + '.</b> ' + esc(m.reason) + ' ' : ''; };
      var nr = na.length ? '<p class="c07-nr">' + why('checkTime', 'Check time') + why('tokens', 'Tokens and cost') + why('coverage', 'Coverage') + '</p>' : '';
      return head('play', 'Active run', 'run', ui.statusChip(v)) + '<div class="c07-cb"><p class="c07-runtitle"><span>' + esc(r.num) + '</span>' + esc(r.title) + '</p>' +
        '<div class="c07-clockrow"><span class="c07-bigclock" data-rf="elapsed">' + esc(r.elapsedText) + '</span><span class="c07-clockcap">' + clockCap + '</span></div>' + steps +
        '<p class="c07-last"><b>Last recorded ' + esc(r.lastRecorded.at) + '.</b> ' + esc(r.lastRecorded.text) + '</p>' +
        ob('run', 'c07-stats', stats, 'Run numbers. Tokens, cost and coverage are not available.') + nr + ob('run', 'c07-latest', '<span class="c07-sub">Latest in the log</span>' + r.events.slice(-3).reverse().map(function (e) { return '<span class="c07-lev"><time>' + esc(e.at) + '</time><span>' + esc(e.text) + '</span></span>'; }).join('')) + ob('model', 'c07-modelline', '<span>Writes <b>' + esc(v.models.active.name) + '</b></span><span>Reviews <b>' + esc(v.models.reviewer.name) + '</b></span>' + POPG) + '</div>';
    }
    function cardOlder(v) {
      var o = v.older;
      return ob('older', 'c07-older c07-ob', '<span class="c07-ch" style="padding-left:0;padding-right:0"><span class="c07-tile" style="--c:#8a5a12">' + icon('history', 16) + '</span><b>Older run ' + esc(o.num) + '</b><span class="c07-sp"></span><span class="c07-state t-stop">' + ui.dot('stop') + esc(o.statusLabel) + ' ' + esc(o.stoppedAgo) + '</span>' + POPG + '</span>' +
        '<span style="display:block;font-weight:650;font-size:14.5px">' + esc(o.title) + '</span><span class="c07-steps mini" style="display:grid">' + o.steps.map(function (s) { return '<span class="c07-st s-' + s.state + '"><span class="c07-stn"></span></span>'; }).join('') + '</span>' +
        '<span style="display:block;font-size:13px;color:var(--rf-muted)">Stopped at step ' + o.stepNo + ' of 7 after ' + esc(o.elapsedText) + '. ' + esc(o.cause) + '</span>');
    }
    function cardDecision(v) {
      var d = v.decision, others = v.decisions.slice(1);
      return head('decision', 'Decision', 'decision:primary', '<span class="c07-tag ' + (d.answered ? 'done' : d.priority) + '">' + (d.answered ? 'Answered' : (d.blocking ? 'Blocking' : 'Not blocking')) + '</span>') +
        '<div class="c07-cb c07-scroll"><p class="c07-q">' + esc(d.question) + '</p>' + (d.checklist ? '' : '<p class="c07-why">' + esc(d.why) + '</p>') + ui.checklist(d) + ui.options(d) +
        '<div class="c07-queue"><p class="c07-sub">Also waiting for you</p>' + others.map(function (o) {
          return ob('decision:' + o.id, 'c07-qrow', '<span class="c07-tag ' + (o.answered ? 'done' : 'later') + '">' + (o.answered ? 'Answered' : 'Later') + '</span><span class="c07-qt">' + esc(o.question) + '</span>' + POPG, '', o.question);
        }).join('') + '</div></div>';
    }
    function evRows(v) {
      var e = v.evidence, c = e.checks.candidate.status;
      return [
        ['Checks', c === 'pass' ? '52 of 52 pass' : (c === 'not_run' ? 'Not run' : 'Not run yet'), c === 'pass' ? 'ok' : '', 'evidence'],
        ['Proof of fix', e.proof.statusLabel, e.proof.status === 'demonstrated' ? 'ok' : 'warn', 'check:' + v.evidence.proof.test.split('::')[1]],
        ['Review', e.review.statusLabel, e.review.status === 'not_started' ? '' : 'warn', 'evidence'],
        ['Diff', v.diff.totals.files + ' of 6 files' + (v.diff.partial ? ', unfinished' : ''), '', 'file:booking/rebook.py']
      ];
    }
    function cardEvidence(v) {
      var e = v.evidence;
      return head('evidence', 'Results and evidence', 'evidence') + '<div class="c07-cb"><p class="c07-verdict t-' + e.verdict.tone + '">' + esc(e.verdict.text) + '</p>' + evRows(v).map(function (r) {
        return ob(r[3], 'c07-mini', '<span class="c07-dt ' + r[2] + '"></span><span class="k">' + r[0] + '</span><span class="v">' + esc(r[1]) + '</span>' + POPG);
      }).join('') + '</div>';
    }
    function renderCards(v) {
      qa('[data-card]').forEach(function (el) {
        var id = el.getAttribute('data-card');
        var html = { brief: cardBrief, files: cardFiles, run: cardRun, older: cardOlder, decision: cardDecision, evidence: cardEvidence }[id](v);
        if (id === 'decision') { el.setAttribute('data-rf', 'decision'); el.classList.toggle('is-answered', !!v.decision.answered); }
        setHtml(el, html);
      });
    }

    /* ---------- the dock ---------- */
    function winTitle(w) { return w.title || w.key; }
    function renderDock() {
      var v = lastV; if (!v) return;
      var open = function (key, ic, label, extra) { return ob(key, '', icon(ic, 16) + label + (extra || ''), '') ; };
      var nOn = v.skills.filter(function (s) { return s.applied; }).length;
      var evBtn = '<button type="button" data-c07-open="evidence" data-rf-open="evidence">' + icon('evidence', 16) + 'Evidence</button>';
      var launch = '<div class="c07-launch">' + evBtn + open('model', 'model', 'Model') + open('skills', 'skill', 'Skills', '<span class="c07-badge" title="' + nOn + ' applied to run ' + esc(v.run.num) + ', ' + (v.skills.length - nOn) + ' available">' + nOn + ' of ' + v.skills.length + '</span>') + open('chat', 'chat', 'Chat', '<span class="c07-badge" title="Messages in the thread">' + v.chat.messages.length + '</span>') + '</div>';
      var tasks = wins.slice().sort(function (a, b) { return a.id - b.id; }).map(function (w) {
        return '<button type="button" class="c07-task' + (wins[wins.length - 1] === w ? ' is-front' : '') + '" data-c07-focus="' + w.id + '" title="' + esc(winTitle(w)) + '">' + icon(KIND_IC[w.kind] || 'file', 15) + '<span class="t">' + esc(winTitle(w)) + '</span>' + (w.pinned ? '<span class="p" title="Pinned">' + icon('pin', 14) + '</span>' : '') + '</button>';
      }).join('') || '<span class="c07-empty">No inspectors open. Click a file, a check, a step or a skill to open one.</span>';
      var can = wins.length >= 2;
      var html = launch + '<span class="c07-sep"></span><div class="c07-tasks">' + tasks + '</div><div class="c07-dock-r"><span class="c07-hint"><kbd>Esc</kbd> closes preview <kbd>P</kbd> pins <kbd>[</kbd><kbd>]</kbd> snap</span>' +
        '<button type="button" class="c07-tile-btn" data-c07-tile aria-disabled="' + (!can) + '" title="Snap the two front windows to the left and right halves">' + icon('layers', 15) + 'Side by side</button></div>';
      setHtml(q('.c07-dock'), html);
      markAll();
    }

    /* ---------- window bodies ---------- */
    function evidenceHtml(v) {
      var e = v.evidence, c = e.checks.candidate, rv = e.review;
      var cell = function (k, big, small, cls) { return '<div class="c07-tcell ' + (cls || '') + '"><span>' + k + '</span><b>' + esc(big) + '</b>' + esc(small) + '</div>'; };
      var trio = '<div class="c07-trio">' + cell('Checks', c.status === 'pass' ? '52 of 52 pass' : (c.status === 'not_run' ? 'Not run' : 'Not run yet'), c.status === 'pass' ? 'Main: ' + e.checks.base.label : (c.status === 'not_run' ? 'The run stopped first.' : 'They start at step 5.'), c.status === 'pass' ? '' : 'na') +
        cell('Proof of fix', e.proof.statusLabel, e.proof.after.recorded ? 'Fails on main, passes here.' : 'Fails on main. After: not recorded.', e.proof.status === 'demonstrated' ? '' : 'na') +
        cell('Review by ' + rv.reviewer, rv.statusLabel, rv.status === 'not_started' ? 'Starts after the checks.' : 'One caveat below.', rv.status === 'not_started' ? 'na' : '') + '</div>';
      var tests = e.tests.map(function (t) {
        return ob('check:' + t.name, 'c07-trow', '<span><code>' + esc(t.name) + '</code>' + (t.isNew ? '<span class="rf-tag">new</span>' : '') + '</span><span class="rf-test-b s-' + esc(t.base) + '">main: ' + esc(t.base === 'na' ? 'did not exist' : CAND[t.base]) + '</span><span class="rf-test-c s-' + esc(t.candidate) + '">candidate: ' + esc(CAND[t.candidate]) + '</span>');
      }).join('');
      var files = v.diff.files.map(function (f) { return ob('file:' + f.path, 'c07-row', '<span class="c07-fs ' + f.status + '">' + f.status + '</span>' + pathHtml(f.path) + '<span class="c07-meta"><span class="a">+' + f.add + '</span> <span class="d">−' + f.del + '</span>' + (f.complete ? '' : ' unfinished') + '</span>'); }).join('') +
        v.diff.planned.map(function (f) { return ob('file:' + f.path, 'c07-row', '<span class="c07-fs planned"></span>' + pathHtml(f.path) + '<span class="c07-meta">not written yet</span>'); }).join('');
      var b = e.behavior;
      var ba = '<div class="c07-ba"><div class="c07-bac bad"><b>' + esc(b.before.label) + ': ' + esc(b.before.headline) + '</b>' + b.before.lines.map(esc).join('<br>') + '</div>' +
        (b.after ? '<div class="c07-bac good"><b>' + esc(b.after.label) + ': ' + esc(b.after.headline) + '</b>' + b.after.lines.map(esc).join('<br>') + '</div>' : '<div class="c07-bac na"><b>On the candidate</b>Not recorded. ' + esc(b.afterNote) + '</div>') + '</div>';
      return '<div><p class="c07-wlead c07-verdict t-' + e.verdict.tone + '" style="font-size:15px">' + esc(e.verdict.text) + '</p>' + trio +
        '<h4>Checks that matter here <small>' + esc(c.label) + '</small></h4>' + tests + '<h4>Changes <small>' + esc(v.diff.note) + '</small></h4>' + files +
        (rv.caveat ? '<h4>Reviewer caveat</h4><p>' + esc(rv.caveat) + '</p>' : '') + '<h4>What a traveler sees</h4>' + nf(esc(b.request)) + ba +
        '<h4>Not reported</h4>' + ui.metrics(v, ['tokens', 'cost', 'coverage']) + '<h4>Safety and scope</h4><p>' + esc(e.safety.label) + '. ' + esc(e.scope.label) + '.</p></div>';
    }
    function fileHtml(v, path) {
      var f = v.diff.files.filter(function (x) { return x.path === path; })[0];
      if (f) {
        var ids = {}; f.hunks.forEach(function (h) { h.skills.forEach(function (s) { ids[s] = 1; }); });
        var chips = Object.keys(ids).map(function (id) { var s = skillOf(v, id); return s ? ui.skillChip(s) : ''; }).join(' ');
        return '<p class="c07-note" style="margin-bottom:8px">' + (f.complete ? 'All ' + f.hunks.length + ' planned hunks are written.' : 'Unfinished. ' + f.hunks.length + ' hunk' + (f.hunks.length === 1 ? ' is' : 's are') + ' written so far; the run is still writing this file.') + '</p>' +
          ui.diff(f, { why: true, view: v }) + '<h4>Skills that shaped this file</h4><div class="c07-chips" style="margin-top:2px">' + chips + '</div>';
      }
      var pl = v.diff.planned.filter(function (x) { return x.path === path; })[0], rf = v.files.filter(function (x) { return x.path === path; })[0] || { path: path, loc: 0, note: '' };
      if (pl) return '<p class="c07-wlead">' + esc(split(path).base) + ' is planned, not written yet.</p>' + nf('The plan covers this file and step 4 is still working through the list. No diff exists to show. ' + (v.scenario === 'running' ? 'It will appear here as soon as it is written.' : '')) + '<p class="c07-p"><code>' + esc(path) + '</code></p>';
      if (rf.status === 'older') return '<p class="c07-wlead">Half-changed by run #41, not by run #42.</p>' + nf('The older interrupted run left a partial edit in this file. Run #42 does not touch it.') + '<p style="margin-top:10px"><button type="button" class="c07-btn ghost" data-c07-open="older">Open run #41</button></p>';
      return '<p class="c07-wlead">' + esc(split(path).base) + '</p>' + nf('Not touched by this run. ' + rf.loc + ' lines.') + (rf.note ? '<p class="c07-p">' + esc(rf.note) + '</p>' : '');
    }
    function checkHtml(v, name) {
      var t = v.evidence.tests.filter(function (x) { return x.name === name; })[0];
      if (!t) return nf('This check is not in the current evidence.');
      var candTxt = { pass: 'Passes.', pending: 'Not run yet. The checks start at step 5.', not_run: 'Not run. The run stopped while the checks were starting.' }[t.candidate];
      var baseTxt = t.base === 'pass' ? 'Passes on main.' : (t.base === 'fail' ? 'Fails on main. ' + t.baseMessage : 'Did not exist on main.');
      return '<div class="c07-hd"><code style="font-weight:700;font-size:13.5px;word-break:break-all">' + esc(t.name) + '</code></div><p class="c07-note">' + esc(t.file) + (t.isNew ? ' (a check this run added)' : ' (an existing check)') + '</p>' +
        (t.proof ? '<p class="c07-p"><b>This is the proof-of-fix check.</b> It has to fail on main and pass on the candidate. Proof status: ' + esc(v.evidence.proof.statusLabel) + '.</p>' : '') +
        '<div class="c07-ba" style="margin-top:10px"><div class="c07-bac ' + (t.base === 'fail' ? 'bad' : (t.base === 'na' ? 'na' : 'good')) + '"><b>On main</b>' + esc(baseTxt) + '</div><div class="c07-bac ' + (t.candidate === 'pass' ? 'good' : 'na') + '"><b>On the candidate</b>' + esc(candTxt) + '</div></div>' +
        '<h4>The test</h4>' + testCode(v, t) + '<p style="margin-top:12px;display:flex;gap:8px;flex-wrap:wrap"><button type="button" class="c07-btn ghost" data-c07-open="file:' + esc(t.file) + '">Open ' + esc(split(t.file).base) + '</button><button type="button" class="c07-btn ghost" data-c07-open="evidence">All evidence</button></p>';
    }
    function testCode(v, t) {
      var f = v.diff.files.filter(function (x) { return x.path === t.file; })[0], alt = t.name.replace(/^test_waitlist_/, 'test_');
      if (!f) return v.diff.planned.some(function (x) { return x.path === t.file; }) ? nf(esc(t.file) + ' is planned, not written yet, so there is no code to show.') : nf('This existing check is not changed by run ' + esc(v.run.num) + '.');
      var h = f.hunks.filter(function (x) { return x.lines.some(function (l) { return l[1].indexOf('def ' + t.name) >= 0 || l[1].indexOf('def ' + alt) >= 0; }); })[0];
      return h ? ui.diff(f, { only: h.id, view: v }) : nf('The code for this check is in ' + esc(t.file) + ', which this run has not finished writing.');
    }
    function stepHtml(v, n) {
      var s = v.steps[n - 1]; if (!s) return '';
      var evs = v.run.events.filter(function (e) { return e.step === n; });
      var rel = { 1: ['brief', 'Open the project brief'], 2: ['brief', 'Open the project brief'], 3: ['check:test_rebook_when_next_sailing_full', 'Open the proof test'], 4: ['file:booking/rebook.py', 'Open booking/rebook.py'], 5: ['evidence', 'Open the checks'], 6: ['evidence', 'Open the review'], 7: ['decision:primary', 'Open the decision'] }[n];
      return '<div class="c07-hd"><span class="c07-state-chip s-' + s.state + '">' + stateLabel(s.state) + '</span><span class="c07-wlead" style="margin:0">' + esc(s.label) + '</span></div><p>' + esc(s.note) + '</p>' +
        (s.state === 'stopped' && v.run.cause ? '<p class="c07-p" style="color:var(--rf-bad)">' + esc(v.run.cause) + '</p>' : '') +
        '<h4>Recorded for this step</h4>' + (evs.length ? '<ul class="c07-ev">' + evs.map(function (e) { return '<li><time>' + esc(e.at) + '</time><span>' + esc(e.text) + '</span></li>'; }).join('') + '</ul>' : nf('Nothing recorded for this step.')) +
        '<p style="margin-top:14px"><button type="button" class="c07-btn ghost" data-c07-open="' + rel[0] + '">' + rel[1] + '</button></p>';
    }
    function skillHunks(v, id) { var out = []; v.diff.files.forEach(function (f) { f.hunks.forEach(function (h) { if (h.skills.indexOf(id) >= 0) out.push({ f: f, h: h }); }); }); return out; }
    function sizeOf(w) {      // a skill window grows with the hunks it lists, so the add-to-next-run button is never below the fold
      var sz = SIZES[w.kind] || [480, 480];
      return w.kind === 'skill' ? [sz[0], Math.max(sz[1], 424 + 28 * skillHunks(lastV || ctx.view(), argOf(w.key)).length)] : sz;
    }
    function skillHtml(v, id) {
      var s = skillOf(v, id); if (!s) return nf('Unknown skill.');
      var hunks = skillHunks(v, id);
      return '<div data-rf="skill-desc" data-skill="' + esc(s.id) + '"><div class="c07-hd"><span class="c07-mono' + (s.applied ? '' : ' off') + '">' + esc(s.mono) + '</span><div><div class="c07-wlead" style="margin:0">' + esc(s.name) + '</div><span class="c07-state-chip' + (s.applied ? '' : ' na') + '">' + (s.applied ? 'Applied to run ' + esc(v.run.num) : (s.queued ? 'Available, queued for the next run' : 'Available, not applied')) + '</span></div></div>' +
        '<h4>What it contributes</h4><p>' + esc(s.contributes) + '</p><h4>' + (s.applied ? 'In this run' : 'Here') + '</h4><p>' + esc(s.did) + '</p>' +
        '<h4>Hunks it shaped <small>' + (s.applied ? hunks.length + (v.scenario === 'running' ? ' so far' : '') : 'none, it is not applied') + '</small></h4>' + hunks.map(function (x) { return ob('file:' + x.f.path, 'c07-row', pathHtml(x.f.path) + '<span class="c07-meta">' + esc(x.h.header) + '</span>'); }).join('') +
        '<p style="margin-top:14px"><button type="button" class="c07-btn" data-c07-queue="' + esc(s.id) + '">' + (s.queued ? 'Remove from the next run' : 'Add to the next run') + '</button></p><p class="c07-note">Changes apply from the next run. Run ' + esc(v.run.num) + ' keeps the skills it started with.</p></div>';
    }
    function skillsHtml(v) {
      var row = function (s) { return '<button type="button" class="c07-skrow" data-rf="skill" data-act="skill-info" data-skill="' + esc(s.id) + '"><span class="c07-mono' + (s.applied ? '' : ' off') + '">' + esc(s.mono) + '</span><div><b>' + esc(s.name) + '</b><small>' + esc(s.short) + '</small></div><em>' + (s.applied ? 'applied' : (s.queued ? 'queued' : 'available')) + '</em></button>'; };
      return '<h4>Applied to run ' + esc(v.run.num) + ' <small>' + v.skills.filter(function (s) { return s.applied; }).length + '</small></h4>' + v.skills.filter(function (s) { return s.applied; }).map(row).join('') +
        '<h4>Available <small>' + v.skills.filter(function (s) { return !s.applied; }).length + ', not applied</small></h4>' + v.skills.filter(function (s) { return !s.applied; }).map(row).join('') + '<p class="c07-note" style="margin-top:12px">Click a skill to open what it contributes. This list stays open while you do.</p>';
    }
    function modelHtml(v) {
      var m = v.models;
      return '<div data-rf="model-desc"><p class="c07-wlead" style="font-size:14.5px;font-weight:600">' + esc(m.note) + '</p><div style="margin-top:10px">' + m.list.map(function (x) {
        var next = x.id === m.next.id, canWrite = x.roles.indexOf('implement') >= 0;
        return '<div class="c07-mrow' + (next ? ' is-next' : '') + '"><div><b>' + esc(x.name) + '</b> <span class="c07-note">' + esc(x.size) + ', ' + esc(x.context) + '</span><div class="c07-roles">' + (x.id === m.active.id ? '<span class="c07-state-chip">Writes run ' + esc(v.run.num) + '</span>' : '') + (x.id === m.reviewer.id ? '<span class="c07-state-chip ok">Reviews run ' + esc(v.run.num) + '</span>' : '') + (next && x.id !== m.active.id ? '<span class="c07-state-chip na">Next run</span>' : '') + '</div><p>' + esc(x.blurb) + '</p><p>Speed ' + bars(x.speed) + ' Depth ' + bars(x.depth) + '</p><p>' + esc(x.pace) + '</p></div>' +
          '<button type="button" class="rf-pop-btn sm" data-act="model-pick" data-model="' + esc(x.id) + '"' + (canWrite ? '' : ' aria-disabled="true"') + '>' + (next ? 'Selected' : (canWrite ? 'Use next run' : 'Reviews only')) + '</button></div>';
      }).join('') + '</div><p class="c07-note">' + esc(m.reviewerRule) + '</p><h4>Not reported</h4>' + ui.metrics(v, ['tokens', 'cost']) + '</div>';
    }
    function olderHtml(v) {
      var o = v.older, d = o.diff, dd = decisionFor(v, 'resume-41');
      return '<p class="c07-wlead">' + esc(o.num) + ' ' + esc(o.title) + '</p><p class="c07-note">' + esc(o.statusLabel) + ' ' + esc(o.stoppedAgo) + ', started ' + esc(o.startedAt) + '. ' + esc(o.model.name) + ' wrote it. ' + esc(o.elapsedText) + ' elapsed.</p>' +
        '<div class="c07-bac bad" style="margin:10px 0"><b>Why it stopped</b>' + esc(o.cause) + '</div><p><b>Last recorded.</b> ' + esc(o.lastRecorded) + '</p>' +
        '<h4>Steps</h4><ol class="rf-steps">' + o.steps.map(function (s) { return '<li class="s-' + s.state + '"><span class="rf-step-n">' + s.n + '</span><span class="rf-step-l">' + esc(s.label) + (s.state === 'stopped' ? ' (stopped here)' : (s.state === 'notreached' ? ' (not reached)' : '')) + '</span></li>'; }).join('') + '</ol>' +
        '<h4>What was recorded</h4><ul class="c07-ev">' + o.events.map(function (e) { return '<li><time>' + fmt.clock(e.t * 1000) + '</time><span>' + esc(e.text) + '</span></li>'; }).join('') + '</ul>' +
        '<h4>The half change <small>' + esc(d.path) + ' +' + d.add + ' −' + d.del + '</small></h4><div class="rf-diff">' + d.lines.map(function (l) { return '<div class="rf-dl ' + (l[0] === '+' ? 'add' : (l[0] === '-' ? 'del' : 'ctx')) + '"><i></i><b>' + (l[0] === ' ' ? '' : l[0]) + '</b><code>' + esc(l[1]) + '</code></div>'; }).join('') + '</div>' +
        nf('Evidence: ' + esc(o.evidence)) + (dd ? '<p style="margin-top:10px">' + ob('decision:resume-41', 'c07-btn ghost', 'Decide what happens to ' + esc(o.num)) + '</p>' : '');
    }
    function decisionHtml(v, id) {
      var d = decisionFor(v, id); if (!d) return nf('This decision is not part of the current scenario.');
      return '<div data-rf="decision-full"><span class="c07-tag ' + (d.answered ? 'done' : d.priority) + '">' + (d.answered ? 'Answered' : (d.blocking ? 'Blocking' : 'Not blocking')) + '</span> <span class="c07-note">' + esc(d.due) + '</span><p class="c07-q" style="margin-top:8px">' + esc(d.question) + '</p><p class="c07-why">' + esc(d.why) + '</p>' + ui.checklist(d) + ui.options(d) +
        '<p class="c07-note" style="margin-top:12px">' + esc(RF.copy.sim) + '</p>' + (d.primary ? '<p style="margin-top:8px"><button type="button" class="c07-btn ghost" data-c07-open="evidence">Open the evidence first</button></p>' : '') + '</div>';
    }
    function briefHtml(v) {
      var b = v.brief, g = [['fact', 'Facts, checked in the code'], ['hypothesis', 'Hypotheses, not verified'], ['rejected', 'Rejected approaches'], ['preference', 'Preferences'], ['issue', 'Known issues']];
      var list = function (a) { return '<ul class="c07-dots-l">' + a.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul>'; };
      return '<p class="c07-wlead">' + esc(b.request) + '</p><p class="c07-note">' + esc(v.project.tagline) + '. ' + esc(v.project.language) + ', base main at ' + esc(v.project.baseCommit) + ' with ' + v.project.baseChecks + ' checks passing.</p><h4>Goal</h4><p>' + esc(b.goal) + '</p><h4>Constraints</h4>' + list(b.constraints) + '<h4>Definition of done</h4>' + list(b.done) + '<h4>Conventions</h4>' + list(b.conventions) +
        g.map(function (k) { var ns = v.notes.filter(function (n) { return n.kind === k[0]; }); return ns.length ? '<h4>' + k[1] + '</h4>' + ns.map(function (n) { return '<p>' + esc(n.text) + ' <span class="c07-note">' + esc(n.source) + '</span></p>'; }).join('') : ''; }).join('');
    }
    function runHtml(v) {
      var r = v.run;
      return '<div class="c07-hd">' + ui.statusChip(v) + '<span data-rf="elapsed" style="font-weight:700;font-variant-numeric:tabular-nums">' + esc(r.elapsedText) + '</span></div><p class="c07-wlead">' + esc(r.num) + ' ' + esc(r.title) + '</p><p>' + esc(r.sentence) + '</p>' + (r.cause ? '<p style="color:var(--rf-bad)">' + esc(r.cause) + '</p>' : '') +
        '<p class="c07-note">Branch ' + esc(r.branch) + ' at ' + esc(r.commit) + ', started ' + esc(r.startedAt) + '. ' + esc(v.models.active.name) + ' writes, ' + esc(v.models.reviewer.name) + ' reviews.</p>' +
        '<h4>Steps</h4>' + v.steps.map(function (s) { return ob('step:' + s.n, 'c07-row', '<span class="c07-sn s-' + s.state + '">' + s.n + '</span><span style="flex:1;min-width:0"><b' + (s.state === 'current' || s.state === 'stopped' ? '' : ' style="font-weight:560"') + '>' + esc(s.label) + '</b><br><span class="c07-note">' + esc(s.note) + '</span></span><span class="c07-note">' + stateLabel(s.state) + '</span>'); }).join('') +
        '<h4>Numbers</h4>' + ui.metrics(v) + '<h4>Recorded events <small>' + r.events.length + '</small></h4><ul class="c07-ev">' + r.events.slice().reverse().map(function (e) { return '<li><time>' + esc(e.at) + '</time><span>' + esc(e.text) + '</span></li>'; }).join('') + '</ul>';
    }

    function spec(w, v) {
      var a = argOf(w.key);
      switch (w.kind) {
        case 'evidence': return { title: 'Evidence', html: evidenceHtml(v) };
        case 'file': var s = split(a); return { title: s.base, sub: s.dir, html: fileHtml(v, a) };
        case 'check': return { title: a, html: checkHtml(v, a) };
        case 'step': var st = v.steps[parseInt(a, 10) - 1]; return { title: 'Step ' + a + ': ' + (st ? st.short : ''), html: stepHtml(v, parseInt(a, 10)) };
        case 'skill': var sk = skillOf(v, a); return { title: sk ? sk.name : 'Skill', html: skillHtml(v, a) };
        case 'skills': return { title: 'Skills', html: skillsHtml(v) };
        case 'model': return { title: 'Model', html: modelHtml(v) };
        case 'older': return { title: 'Run ' + v.older.num + ', older', html: olderHtml(v) };
        case 'decision': var d = decisionFor(v, a); return { title: d && d.primary ? 'Decision for you' : 'Decision', html: decisionHtml(v, a) };
        case 'brief': return { title: 'Project brief', html: briefHtml(v) };
        case 'run': return { title: 'Run ' + v.run.num + ' log', html: runHtml(v) };
        case 'chat': return { title: 'Chat', chat: true };
        default: return { title: w.key, html: '' };
      }
    }

    /* ---------- windows ---------- */
    function byEl(el) { for (var i = 0; i < wins.length; i++) if (wins[i].el === el) return wins[i]; return null; }
    function byKey(key) { for (var i = 0; i < wins.length; i++) if (wins[i].key === key) return wins[i]; return null; }
    function byId(id) { for (var i = 0; i < wins.length; i++) if (String(wins[i].id) === String(id)) return wins[i]; return null; }
    function unpinned() { return wins.filter(function (w) { return !w.pinned; }); }
    function winOfNode(n) { var el = n && n.closest ? n.closest('.c07-win') : null; return el ? byEl(el) : null; }

    function setRect(w, x, y, ww, hh, glide) {
      var D = deskSize(), el = w.el;
      ww = clamp(ww, 300, D.w); hh = clamp(hh, 180, D.h); x = clamp(x, 0, D.w - ww); y = clamp(y, 0, D.h - hh);
      if (glide) { el.classList.add('is-glide'); ctx.after(320, function () { el.classList.remove('is-glide'); }); }
      el.style.left = x + 'px'; el.style.top = y + 'px'; el.style.width = ww + 'px'; el.style.height = hh + 'px';
      el.style.maxWidth = (D.w - x) + 'px'; el.style.maxHeight = (D.h - y) + 'px';
      w.x = x; w.y = y; w.w = ww; w.h = hh; w.pw = ww; w.ph = hh;
    }
    function syncRect(w) {       // read back what the browser did (native resize), so clamping and snap state stay truthful
      var el = w.el, ow = el.offsetWidth, oh = el.offsetHeight;
      if (Math.abs(ow - w.pw) > 2 || Math.abs(oh - w.ph) > 2) { w.userSized = true; if (w.snap) { w.snap = null; el.removeAttribute('data-snap'); } }
      w.x = el.offsetLeft; w.y = el.offsetTop; w.w = ow; w.h = oh; w.pw = ow; w.ph = oh;
      var D = deskSize(); el.style.maxWidth = (D.w - w.x) + 'px'; el.style.maxHeight = (D.h - w.y) + 'px';
    }
    function halfRect(mode, D) { var hw = Math.floor(D.w / 2); return mode === 'l' ? [0, 0, hw, D.h] : (mode === 'r' ? [hw, 0, D.w - hw, D.h] : [0, 0, D.w, D.h]); }
    function snap(w, mode) {
      var D = deskSize();
      syncRect(w);
      if (!mode) {
        if (w.snap && w.restore) { var r = w.restore; w.snap = null; w.el.removeAttribute('data-snap'); setRect(w, r.x, r.y, r.w, r.h, true); }
        return;
      }
      if (!w.snap) w.restore = { x: w.x, y: w.y, w: w.w, h: w.h };
      w.snap = mode; w.el.setAttribute('data-snap', mode); w.moved = true;
      var r2 = halfRect(mode, D);
      setRect(w, r2[0], r2[1], r2[2], r2[3], true);
    }
    function refit(w) {       // the desk changed size: re-clamp every window, keep snapped ones on their exact half
      if (w.snap) { var r = halfRect(w.snap, deskSize()); setRect(w, r[0], r[1], r[2], r[3]); }
      else { syncRect(w); setRect(w, w.x, w.y, w.w, w.h); }
    }
    function showGuide(mode) {
      if (!mode) { guide.removeAttribute('data-on'); return; }
      var r = halfRect(mode, deskSize());
      guide.style.left = r[0] + 'px'; guide.style.top = r[1] + 'px'; guide.style.width = r[2] + 'px'; guide.style.height = r[3] + 'px';
      guide.firstChild.textContent = mode === 'l' ? 'Left half' : (mode === 'r' ? 'Right half' : 'Fill the desk');
      guide.setAttribute('data-on', '1');
    }
    function restack() {
      wins.forEach(function (w, i) { w.el.style.zIndex = 10 + i * 2; w.el.classList.toggle('is-front', i === wins.length - 1); });
      renderDock();
    }
    function raise(w) { var i = wins.indexOf(w); if (i < 0) return; if (i !== wins.length - 1) { wins.splice(i, 1); wins.push(w); restack(); } }
    function pulse(w) { var el = w.el; el.classList.remove('is-pulse'); void el.offsetWidth; el.classList.add('is-pulse'); ctx.after(520, function () { el.classList.remove('is-pulse'); }); }

    function create(key) {
      var w = { id: ++seq, key: key, kind: kindOf(key), pinned: false, snap: null, restore: null, moved: false, userSized: false, x: 0, y: 0, w: 0, h: 0, pw: 0, ph: 0, opener: null, title: '' };
      var el = ctx.doc.createElement('section');
      el.className = 'c07-win'; el.setAttribute('data-win', w.id); el.tabIndex = -1; el.setAttribute('role', 'dialog');
      el.innerHTML = '<header class="c07-bar" tabindex="0" aria-label="Inspector title bar. Arrow keys move the window, Shift plus arrow keys resize it."><span class="c07-dots"><button type="button" class="c07-dot r" data-w="close" aria-label="Close inspector" title="Close">' + icon('x', 9) + '</button>' +
        '<button type="button" class="c07-dot y" data-w="snap" aria-label="Snap to the left half, then the right half, then back" title="Snap: left half, right half, back">' + icon('dock', 9) + '</button><button type="button" class="c07-dot g" data-w="fill" aria-label="Fill the desk, or go back" title="Fill the desk or go back">' + icon('expand', 9) + '</button></span>' +
        '<span class="c07-wi"></span><span class="c07-wt"></span><span class="c07-wtag"></span><button type="button" class="c07-pin" data-w="pin" aria-pressed="false" aria-label="Pin this inspector" title="Pin: keep this open (P)">' + icon('pin', 15) + '</button></header><div class="c07-body"></div>' +
        '<svg class="c07-grip" viewBox="0 0 14 14" aria-hidden="true"><path d="M13 5L5 13M13 9l-4 4" stroke="currentColor" stroke-width="1.6" fill="none" stroke-linecap="round"/></svg>';
      w.el = el; w.body = q('.c07-body', el); desk.insertBefore(el, guide);
      return w;
    }
    function renderWin(w, v) {
      var s = spec(w, v), el = w.el;
      w.title = s.title + (s.sub ? '' : '');
      q('.c07-wi', el).innerHTML = icon(KIND_IC[w.kind] || 'file', 16);
      q('.c07-wt', el).innerHTML = (s.sub ? '<i>' + esc(s.sub) + '</i>' : '') + esc(s.title);
      q('.c07-wtag', el).textContent = w.pinned ? 'Pinned' : 'Preview';
      el.classList.toggle('is-pinned', w.pinned);
      var pb = q('.c07-pin', el); pb.setAttribute('aria-pressed', String(w.pinned)); pb.setAttribute('aria-label', w.pinned ? 'Unpin this inspector' : 'Pin this inspector'); pb.title = w.pinned ? 'Unpin: this becomes a preview again, and a later click can replace it (P)' : 'Pin: keep this open, so the next click opens another window (P)';
      el.setAttribute('aria-label', s.title);
      var body = w.body;
      if (w.kind === 'evidence') body.setAttribute('data-rf', 'evidence-view'); else body.removeAttribute('data-rf');
      if (s.chat) {
        if (!w.chatBuilt) { body.classList.add('is-chat'); body.__sig = ''; body.innerHTML = '<div class="c07-thread-wrap"><div class="c07-thread-in"></div></div><div class="c07-chatfoot">' + ui.chatForm('Ask RockFlow about this run') + '<p class="c07-note">Replies are simulated. No model is called and nothing changes.</p></div>'; w.chatBuilt = true; }
        var th = q('.c07-thread-in', body), wrap = q('.c07-thread-wrap', body), html = ui.chatThread(v);
        if (th.__sig !== html) { var stick = !th.__sig || wrap.scrollHeight - wrap.scrollTop - wrap.clientHeight < 40; th.__sig = html; th.innerHTML = html; if (stick) wrap.scrollTop = wrap.scrollHeight; }
      } else {
        if (w.chatBuilt) { w.chatBuilt = false; body.classList.remove('is-chat'); body.__sig = ''; }
        if (body.__sig !== s.html) { var top = body.scrollTop; setHtml(body, s.html); body.scrollTop = w.keepTop ? top : 0; }
        w.keepTop = true;
      }
    }
    function placeNear(w, anchor, src) {
      var D = deskSize(), sz = sizeOf(w), ww = Math.min(sz[0], D.w - 24), hh = Math.min(sz[1], D.h - 16);
      if (w.userSized && w.w) { ww = w.w; hh = w.h; }
      var r = null;
      if (src) { r = { x: src.x, y: src.y, w: src.w, h: src.h }; }
      else if (anchor && anchor.getBoundingClientRect) { var a = ctx.rectOf(anchor); r = { x: a.x, y: a.y - TOP, w: a.w, h: a.h }; }
      var cands = [], onDesk = !!(src || (anchor && anchor.closest && anchor.closest('.c07-cards'))), dec = q('[data-card="decision"]');
      var toDesk = function (el) { if (!el) return null; var a = ctx.rectOf(el); return { x: a.x, y: a.y - TOP, w: a.w, h: a.h }; };
      var dr = toDesk(dec), rr = toDesk(q('[data-card="run"]')), strip = toDesk(q('[data-card="run"] .c07-steps')), clk = toDesk(q('[data-card="run"] .c07-clockrow'));
      if (r) { cands = [[r.x + r.w + 14, src ? r.y : r.y - 20, 0], [r.x - ww - 14, src ? r.y : r.y - 20, 0], [r.x, r.y + r.h + 12, onDesk ? 500 : 0], [r.x, r.y - hh - 12, onDesk ? 500 : 0]]; }
      else cands = [[(D.w - ww) / 2 + (seq % 4) * 28, 24 + (seq % 4) * 24, 0]];
      if (w.kind === 'step' && strip) cands.unshift([strip.x + (strip.w - ww) / 2, strip.y + strip.h + 10, 0]);     // a step window opens under the strip, so the steps and the clock stay in view
      var fr = wins.filter(function (o) { return o !== w; }).pop();
      if (fr) cands.push([fr.x + fr.w + 12, fr.y, 120], [fr.x - ww - 12, fr.y, 120]);
      var best = null;
      cands.forEach(function (c) {
        var x = clamp(c[0], 0, D.w - ww), y = clamp(c[1], 0, D.h - hh), cost = Math.abs(x - c[0]) * 3 + Math.abs(y - c[1]) + c[2];
        if (dr && w.kind !== 'decision') cost += overlap(x, y, ww, hh, dr) * 1.5;
        if (rr && w.kind !== 'run' && w.kind !== 'step') cost += overlap(x, y, ww, hh, rr) * 1.5;     // keep the live run card and its clock in view
        if (w.kind === 'step') { if (strip) cost += overlap(x, y, ww, hh, strip) * 8; if (clk) cost += overlap(x, y, ww, hh, clk) * 4; }   // a step window sits beside or below the step strip, not on it
        if (r) cost += overlap(x, y, ww, hh, r) * 30;
        wins.forEach(function (o) { if (o !== w) cost += overlap(x, y, ww, hh, o) * 3; });
        if (!best || cost < best.cost) best = { x: x, y: y, cost: cost };
      });
      var bx = best.x, by = best.y, n = 0;       // never stack exactly on another window: cascade instead
      while (n++ < 6 && wins.some(function (o) { return o !== w && Math.abs(o.x - bx) < 10 && Math.abs(o.y - by) < 10; })) { bx = clamp(bx + 30, 0, D.w - ww); by = clamp(by + 30, 0, D.h - hh); }
      setRect(w, bx, by, ww, hh, !!w.placedOnce);
      w.placedOnce = true;
    }
    function overlap(x, y, ww, hh, o) { var ox = Math.min(x + ww, o.x + o.w) - Math.max(x, o.x), oy = Math.min(y + hh, o.y + o.h) - Math.max(y, o.y); return ox > 0 && oy > 0 ? ox * oy / 400 : 0; }

    function refuse() { ctx.toast('Four inspectors are pinned. Close one with its red dot, or unpin one, to open another.', 'warn'); return null; }
    function open(key, anchor, o) {
      o = o || {};
      var v = lastV || ctx.view(), ex = byKey(key);
      if (ex) { raise(ex); pulse(ex); if (o.focus) ex.el.focus({ preventScroll: true }); markAll(); return ex; }
      var src = winOfNode(anchor), preview = unpinned()[0] || null;
      if (src && !src.pinned) {
        if (wins.length >= MAXWIN) return refuse();
        setPin(src, true, true);
        ctx.toast('Pinned "' + winTitle(src) + '" so it stays while you look closer.');
        preview = null;
      }
      var w;
      if (preview) {
        w = preview; w.key = key; w.kind = kindOf(key); w.keepTop = false;
        w.body.classList.remove('is-swap'); void w.body.offsetWidth; w.body.classList.add('is-swap');
        if (!w.moved && !w.snap) placeNear(w, anchor, src);
        else if (!w.snap && !w.userSized) { var sz = sizeOf(w), D = deskSize(); setRect(w, w.x, w.y, Math.min(sz[0], D.w - 24), Math.min(sz[1], D.h - 16), true); }
      } else {
        if (wins.length >= MAXWIN) return refuse();
        w = create(key); wins.push(w); placeNear(w, anchor, src);
      }
      w.opener = anchor && anchor.isConnected !== false ? sigOf(anchor) : null;
      renderWin(w, v); raise(w); restack(); markAll();
      if (o.focus && !ctx.static) w.el.focus({ preventScroll: true });
      return w;
    }
    function closeWin(w) {
      var i = wins.indexOf(w); if (i < 0) return;
      var had = w.el.contains(activeEl());
      wins.splice(i, 1); if (w.el.parentNode) w.el.parentNode.removeChild(w.el);
      restack(); markAll();
      if (had && !ctx.static) { var n = w.opener ? findBySig(root, w.opener) : null; if (n) n.focus({ preventScroll: true }); else ctx.focus(); }
    }
    function setPin(w, on, quiet) {
      if (w.pinned === on) return;
      w.pinned = on;
      renderWin(w, lastV || ctx.view()); renderDock();
      var ups = on ? [] : unpinned();      // two previews can coexist until your next click, which replaces the one you used least recently
      if (ups.length > 1 && !quiet) ctx.toast('Unpinned "' + winTitle(w) + '". Two previews are open now. Your next click replaces "' + winTitle(ups[0]) + '", the one you used least recently.');
    }
    function tile() {
      if (wins.length < 2) { ctx.toast('Open two inspectors first, then place them side by side.'); return; }
      var f = wins[wins.length - 1], s = wins[wins.length - 2];
      snap(s, 'l'); snap(f, 'r'); raise(f);
      ctx.toast('Side by side: "' + winTitle(s) + '" on the left, "' + winTitle(f) + '" on the right.');
    }
    function cycleSnap(w) { syncRect(w); snap(w, w.snap === 'l' ? 'r' : (w.snap === 'r' ? null : 'l')); }
    function toggleFill(w) { syncRect(w); snap(w, w.snap === 't' ? null : 't'); }

    /* ---------- events ---------- */
    root.addEventListener('click', function (e) {
      var t = e.target; if (!t.closest) return;
      var kb = e.detail === 0;
      var wb = t.closest('[data-w]');
      if (wb) {
        var w = winOfNode(wb), act = wb.getAttribute('data-w');
        if (!w) return;
        if (act === 'close') closeWin(w); else if (act === 'pin') setPin(w, !w.pinned); else if (act === 'snap') cycleSnap(w); else if (act === 'fill') toggleFill(w);
        return;
      }
      var sk = t.closest('[data-act="skill-info"]');
      if (sk) { e.preventDefault(); open('skill:' + sk.getAttribute('data-skill'), sk, { focus: kb }); return; }
      var mi = t.closest('[data-act="model-info"]');
      if (mi) { e.preventDefault(); open('model', mi, { focus: kb }); return; }
      if (t.closest('[data-act]')) return;              // answers, model picks, chat: the kernel handles them
      var qb = t.closest('[data-c07-queue]');
      if (qb) { var r = store.toggleSkill(qb.getAttribute('data-c07-queue')); ctx.toast(r.reason); return; }
      var op = t.closest('[data-c07-open]');
      if (op) { open(op.getAttribute('data-c07-open'), op, { focus: kb }); return; }
      var fc = t.closest('[data-c07-focus]');
      if (fc) { var fw = byId(fc.getAttribute('data-c07-focus')); if (fw) { raise(fw); pulse(fw); if (kb) fw.el.focus({ preventScroll: true }); } return; }
      if (t.closest('[data-c07-tile]')) tile();
    });
    desk.addEventListener('pointerdown', function (e) { var w = winOfNode(e.target); if (w) raise(w); }, true);
    desk.addEventListener('dblclick', function (e) { var b = e.target.closest ? e.target.closest('.c07-bar') : null; if (!b || e.target.closest('button')) return; var w = winOfNode(b); if (w) toggleFill(w); });

    var drag = null;
    ctx.drag(desk, {
      selector: '.c07-bar',
      start: function (e, p0, target) {
        if (e.target.closest && e.target.closest('button')) return false;
        var w = winOfNode(target); if (!w) return false;
        syncRect(w); raise(w);
        drag = { w: w, p0: p0, x0: w.x, y0: w.y, mode: null };
        w.el.classList.add('is-dragging'); guide.style.zIndex = 10 + (wins.length - 1) * 2 - 1;
      },
      move: function (m) {
        if (!drag) return;
        var w = drag.w, D = deskSize();
        if (w.snap) {            // lift the window out of its snap, keeping the grabbed point under the pointer
          var r = w.restore || { w: 480, h: 440 }, rel = clamp((drag.p0.x - w.x) / Math.max(1, w.w), 0, 1), nw = Math.min(r.w, D.w), nh = Math.min(r.h, D.h);
          w.snap = null; w.el.removeAttribute('data-snap'); w.el.classList.remove('is-glide');
          w.el.style.width = nw + 'px'; w.el.style.height = nh + 'px'; w.w = nw; w.h = nh; w.pw = nw; w.ph = nh;
          drag.x0 = drag.p0.x - rel * nw; drag.y0 = (drag.p0.y - TOP) - 20;
        }
        var nx = clamp(drag.x0 + m.dx, 0, D.w - w.w), ny = clamp(drag.y0 + m.dy, 0, D.h - w.h);
        w.el.style.left = nx + 'px'; w.el.style.top = ny + 'px'; w.x = nx; w.y = ny;
        w.el.style.maxWidth = (D.w - nx) + 'px'; w.el.style.maxHeight = (D.h - ny) + 'px';
        drag.mode = m.x <= 22 ? 'l' : (m.x >= D.w - 22 ? 'r' : (m.y <= TOP - 10 ? 't' : null));
        showGuide(drag.mode);
      },
      end: function (r) {
        if (!drag) return;
        var w = drag.w, mode = drag.mode; drag = null;
        w.el.classList.remove('is-dragging'); showGuide(null);
        if (r.moved) { w.moved = true; if (mode) snap(w, mode); }
      }
    });

    ctx.onKey(function (e) {
      var t = e.target, typing = t && /input|textarea|select/i.test(t.tagName);
      if (e.key === 'Escape') {
        var front = null; for (var i = wins.length - 1; i >= 0; i--) if (!wins[i].pinned) { front = wins[i]; break; }
        if (front) closeWin(front); else if (wins.length && !typing) ctx.toast('Pinned inspectors stay open. Press P on one to unpin it, or use its red dot.');
        return;
      }
      if (typing || e.altKey || e.ctrlKey || e.metaKey) return;
      var w = winOfNode(t) || wins[wins.length - 1] || null;
      var onBar = t && t.closest && t.closest('.c07-bar') && !t.closest('button');
      if (onBar && w && /^Arrow/.test(e.key)) {
        e.preventDefault(); syncRect(w);
        var s = e.shiftKey ? 'size' : 'move', d = 24, dx = e.key === 'ArrowRight' ? d : (e.key === 'ArrowLeft' ? -d : 0), dy = e.key === 'ArrowDown' ? d : (e.key === 'ArrowUp' ? -d : 0);
        if (w.snap) { w.snap = null; w.el.removeAttribute('data-snap'); }
        if (s === 'move') setRect(w, w.x + dx, w.y + dy, w.w, w.h); else setRect(w, w.x, w.y, w.w + dx, w.h + dy);
        w.moved = true; return;
      }
      var k = e.key.toLowerCase();
      if (w && k === 'p') { setPin(w, !w.pinned); return; }
      if (w && k === '[') { syncRect(w); snap(w, 'l'); return; }
      if (w && k === ']') { syncRect(w); snap(w, 'r'); return; }
      if (w && k === 'f') { toggleFill(w); return; }
      var hot = { e: 'evidence', d: 'decision:primary', m: 'model', s: 'skills', c: 'chat', r: 'run', b: 'brief' }[k];
      if (hot) open(hot, q('.c07-dock'), { focus: true });
    });

    /* ---------- render ---------- */
    function renderAll(v) {
      lastV = v;
      setHtml(q('.c07-palette'), renderPalette(v)); setHtml(q('.c07-pulse'), renderPulse(v)); setHtml(q('.c07-need-wrap'), renderNeed(v));
      renderCards(v);
      wins.forEach(function (w) { renderWin(w, v); });
      renderDock(); markAll();
    }

    /* ---------- the frame size ---------- */
    // The gallery mounts into an unsized host and sizes it afterwards, and its size toggle resizes in place without remounting.
    // So the desk size is read again whenever it changes: every window is re-clamped, snapped ones stay on their exact half.
    var lastW = 0, lastH = 0, ro = null;
    function bootThumb() {    // thumbnails only: show one window floating over the left column. The interactive desk starts calm, with none open.
      var D = deskSize(), w = open('file:booking/rebook.py', null, {});
      if (!w) return;
      var ww = Math.max(300, Math.min(420, Math.round(D.w * 0.29))), y0 = Math.round(D.h * 0.34);
      setRect(w, Math.round(D.w * 0.016), y0, ww, Math.min(470, D.h - y0 - 12)); w.placedOnce = true; w.moved = false;
    }
    function onSize() {
      var s = ctx.size(); if (!s.w || !s.h || (s.w === lastW && s.h === lastH)) return;
      lastW = s.w; lastH = s.h;
      if (ctx.static && !booted && lastV) { booted = true; bootThumb(); }
      wins.forEach(refit);
      if (ctx.static && booted && ro) { ro.disconnect(); ro = null; }
    }
    ctx.subscribe(renderAll);
    onSize();
    if (typeof ResizeObserver !== 'undefined' && (!ctx.static || !booted)) { ro = new ResizeObserver(onSize); ro.observe(root); ctx.onDispose(function () { if (ro) ro.disconnect(); }); }
  }
});
