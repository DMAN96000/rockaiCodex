/* c13 File Map. Family 3, Project workbenches.
   The repository is a squarified treemap (area = lines). Click a tile and the inspector hangs everything off that file:
   its diff and why, the skills that shaped each hunk, notes, covering checks. Colour by State, Skill or Run.
   Decisions are flags planted on the files they concern. Way back: Back button, Esc, or the tabs. */
RF.register({
  id: 'c13', n: 13, family: 'workbench', name: 'File Map',
  oneLine: 'The repository is a treemap you navigate; each tile shows who touched it, and everything else hangs off the selected file.',
  howItWorks: 'Every file in Tideline Ferry is a tile, sized by lines of code. Click one and the inspector shows its diff, the skills behind each hunk, the notes and the checks that cover it. Recolour the map by state, skill or run, and answer decisions where they are planted: as flags on the files they concern.',
  tryThis: ['Click booking/rebook.py, then press the arrow keys to walk the map file by file while the inspector follows.', 'Switch Colour by to Skill, then click a skill in the legend: tiles it did not shape fade and its hunks light up in the diff.', 'Click a flag on a tile to open the decision it marks. Press Changed only and watch the map regroup around what the run touched.', 'Drag the seam between map and inspector to give the diff more room.'],
  bestFor: 'Seeing which files a run touched, and which skill shaped them, before reading any diff.',
  tradeoff: 'Area follows file size, so a one-line fix in a big file looks larger than a new small file: the map shows where, not how much.',
  visual: 'Survey map. Dark slate ground, jewel-toned tiles with thin gutters, group labels like map sheets, and a pale paper inspector on the right.',
  accent: '#2f8f87',
  modules: {
    chat: 'A small tab at the foot of the inspector, "Ask about <file>". Closed by default; it opens as a drawer anchored to the selected file.',
    model: 'Chip in the header strip. Opens the shared model picker.',
    skills: 'Header strip lists applied and available skills; the Skill colouring turns each one into a legend filter.',
    project: 'The map itself is the project. The Project tab holds the brief, constraints, definition of done and notes.',
    run: 'Header strip (status, step, clock, progress rail) plus a row of seven step tiles under the map. The Run tab holds the log and the older run #41.',
    evidence: '"Evidence" button above the map and the Evidence tab: checks, proof of fix, review, what a traveler sees. Tiles show a tick when the test file named for them passes (matched by file name, not measured coverage).',
    decisions: 'A banner under the header, and flags planted on the files each decision concerns: a full flag on the main file, small pins on the others. The Decision tab holds the options.'
  },
  css: `
.rf-root { --rf-bg: #25323a; --rf-surface: #fff; --rf-wash: #f2f4f3; --rf-wash2: #e3e8e6; --rf-fg: #1c2a2f; --rf-muted: #546870; --rf-line: #cdd5d3;
  --rf-accent: #1f6f69; --rf-on-accent: #fff; --rf-focus: #1f6f69; --rf-add: #d6ecdb; --rf-del: #f7dad2; --rf-live: #2a62b0; --rf-ok: #2d7a4d; --rf-bad: #b03a2b;
  --rf-font: Inter, system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; --c13-cond: "Avenir Next Condensed", "Arial Narrow", "Roboto Condensed", "Liberation Sans Narrow", Inter, sans-serif; }
.c13 { position: absolute; inset: 0; display: flex; flex-direction: column; background: #25323a; color: #e6edef; font: 13px/1.35 var(--c13-cond); }
.c13 button:focus-visible { outline: 2px solid #ffd479; outline-offset: 2px; }
.c13-ins button:focus-visible, .c13-ins input:focus-visible { outline-color: #1f6f69; }
/* header */
.c13-head { position: relative; flex: none; background: #182127; padding: 0 18px 4px; border-bottom: 1px solid #0f171b; }
.c13-h1 { display: flex; align-items: center; gap: 22px; height: 54px; }
.c13-brand { min-width: 0; flex: 0 1 330px; } .c13-brand b { display: block; font: 700 19px/1.1 var(--c13-cond); color: #fff; white-space: nowrap; }
.c13-brand span { display: block; font: 13px/1.3 var(--c13-cond); color: #9fb4bd; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.c13-read { display: flex; align-items: center; gap: 18px; font-size: 14px; }
.c13-head .rf-status { font: 700 14px var(--c13-cond); } .c13-head .rf-status.t-live { color: #8cc4ff; } .c13-head .rf-status.t-ok { color: #7fe0a6; } .c13-head .rf-status.t-stop { color: #ff9e8c; }
.c13-head .rf-dot.t-live { background: #8cc4ff; } .c13-head .rf-dot.t-ok { background: #7fe0a6; } .c13-head .rf-dot.t-stop { background: #ff9e8c; }
.c13-step { color: #d6e2e6; font-size: 14px; white-space: nowrap; }
.c13-clk { display: flex; flex-direction: column; align-items: flex-end; line-height: 1.05; } .c13-clk b { font: 700 25px/1 var(--c13-cond); font-variant-numeric: tabular-nums; color: #fff; letter-spacing: .01em; }
.c13-clk small { font: 12px var(--c13-cond); color: #9fb4bd; }
.c13-head .rf-model { margin-left: auto; background: #26343c; border-color: #43585f; color: #fff; padding: 6px 12px; font-size: 14px; } .c13-head .rf-model:hover { border-color: #8fd3ca; } .c13-head .rf-model-r { color: #9fb4bd; }
.c13-h2 { display: flex; align-items: center; gap: 8px; height: 34px; overflow: hidden; }
.c13-lab { font: 12.5px var(--c13-cond); color: #8fa5af; white-space: nowrap; } .c13-lab + .c13-sk { margin-left: 2px; } .c13-div { width: 1px; height: 18px; background: #3b4d56; margin: 0 6px; flex: none; }
.c13-sk { background: #26343c; border-color: #43585f; color: #eef4f5; font: 600 12.5px var(--c13-cond); padding: 2px 9px 2px 3px; white-space: nowrap; } .c13-sk .rf-skill-mono { color: #fff; }
.rf-skill[data-skill="minimal-diff"].is-applied .rf-skill-mono { background: #34809f; } .rf-skill[data-skill="test-first"].is-applied .rf-skill-mono { background: #7762ad; } .rf-skill[data-skill="minor-units"].is-applied .rf-skill-mono { background: #d4a63f; color: #1c2a2f; }
.rf-skill[data-skill="no-side-effects"].is-applied .rf-skill-mono { background: #b5523b; } .rf-skill[data-skill="docs-sync"].is-applied .rf-skill-mono { background: #3a8346; }
.c13-ss { display: none; } .c13-sk:hover { border-color: #8fd3ca; } .c13-sk.is-available { background: transparent; border-color: #5a707a; color: #c4d3d9; } .c13-sk.is-available .rf-skill-mono { box-shadow: inset 0 0 0 1.5px #6f858f; color: #c4d3d9; }
.c13-sk.is-queued { border-style: solid; border-color: #8fd3ca; }
.c13-rail { position: absolute; left: 0; right: 0; bottom: 0; height: 4px; background: #2a3a43; } .c13-rail i { display: block; height: 100%; background: #4bb5a9; transition: width .5s; } .c13-rail.t-live i { background: #6aaef2; } .c13-rail.t-stop i { background: #e0705a; }
/* banner */
.c13-banner { flex: none; display: flex; align-items: center; gap: 12px; height: 44px; padding: 0 18px; width: 100%; color: #fff; background: #b5523b; text-align: left; font: 14px/1.25 var(--rf-font); }
.c13-banner.is-soon { background: #8b6612; } .c13-banner.is-done { background: #2e7a43; } .c13-banner:hover { filter: brightness(1.08); }
.c13-bflag { display: block; width: 16px; height: 20px; color: #fff; flex: none; } .c13-bflag .c13-fsv { filter: none; } .c13-bl { font-weight: 700; white-space: nowrap; } .c13-bq { flex: 1; min-width: 0; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.c13-bt { white-space: nowrap; padding: 2px 9px; border-radius: 999px; background: rgba(255, 255, 255, .2); font-size: 12.5px; font-weight: 600; } .c13-bg { display: inline-flex; align-items: center; gap: 4px; white-space: nowrap; font-weight: 600; font-size: 13px; }
/* body and left column */
.c13-body { flex: 1; min-height: 0; display: flex; --c13-iw: 440px; } .c13-left { flex: 1; min-width: 0; display: flex; flex-direction: column; padding: 10px 0 10px 14px; }
.c13-tools { flex: none; min-width: 0; display: flex; align-items: center; gap: 12px; height: 38px; padding-right: 8px; margin-bottom: 8px; }
.c13-segl { font: 13px var(--c13-cond); color: #9fb4bd; margin-right: 6px; } .c13-seg { display: inline-flex; align-items: center; background: #182127; border-radius: 7px; padding: 3px 3px 3px 12px; }
.c13-seg button { padding: 5px 13px; border-radius: 5px; font: 600 13.5px var(--c13-cond); color: #bccbd1; } .c13-seg button:hover { color: #fff; } .c13-seg button[aria-pressed="true"] { background: #e9f0f1; color: #182127; }
.c13-fc { flex: none; white-space: nowrap; display: inline-flex; align-items: center; gap: 5px; padding: 5px 12px; border: 1px solid #4b5f6a; border-radius: 999px; font: 13.5px var(--c13-cond); color: #d3dfe3; } .c13-fc:hover { border-color: #8fd3ca; color: #fff; }
.c13-fc[aria-pressed="true"] { background: #1f5550; border-color: #7fd8cc; color: #fff; font-weight: 700; }
.c13-evb { margin-left: auto; display: inline-flex; align-items: center; gap: 8px; padding: 6px 12px; border-radius: 7px; background: #e9f0f1; color: #182127; font: 700 13.5px var(--c13-cond); white-space: nowrap; } .c13-evb:hover { background: #fff; }
.c13-evb { min-width: 0; flex: 0 1 auto; white-space: nowrap; } .c13-body.is-tight .c13-evb small { display: none; } .c13-evb small { min-width: 0; overflow: hidden; text-overflow: ellipsis; font: 600 12.5px var(--c13-cond); color: #435a64; } .c13-evb .rf-dot { margin: 0; } .c13-evb[aria-pressed="true"] { box-shadow: 0 0 0 2px #7fd8cc; }
.c13-evb .rf-dot.t-ok { background: #2d7a4d; } .c13-evb .rf-dot.t-stop { background: #b03a2b; } .c13-evb .rf-dot.t-live { background: #2a62b0; }
/* the map */
.c13-map { position: relative; flex: 1; min-height: 0; background: #1b262c linear-gradient(rgba(143, 211, 202, .06) 1px, transparent 1px) 0 0 / 36px 36px, linear-gradient(90deg, rgba(143, 211, 202, .06) 1px, transparent 1px) 0 0 / 36px 36px; border-radius: 6px; margin-right: 8px; box-shadow: inset 0 0 0 1px #33444d; } .c13-plot { position: absolute; inset: 8px; }
.c13-grp, .c13-tw { position: absolute; transition: left .42s cubic-bezier(.3, .8, .2, 1), top .42s cubic-bezier(.3, .8, .2, 1), width .42s cubic-bezier(.3, .8, .2, 1), height .42s cubic-bezier(.3, .8, .2, 1), opacity .28s, transform .28s; }
.c13-plot.no-anim .c13-grp, .c13-plot.no-anim .c13-tw { transition: none; }
.c13-grp { background: #2a3941; border-radius: 4px; pointer-events: none; } .c13-grp.is-out, .c13-tw.is-out { opacity: 0; pointer-events: none; } .c13-tw.is-out { transform: scale(.94); }
.c13-gl { position: absolute; left: 8px; top: 2px; font: 700 13px/18px var(--c13-cond); color: #c1d0d6; white-space: nowrap; } .c13-gn { font: 400 12.5px/18px var(--c13-cond); color: #8fa4ae; margin-left: 8px; }
.c13-tile { position: absolute; inset: 0; display: flex; flex-direction: column; gap: 1px; padding: 7px 8px; border-radius: 3px; overflow: hidden; text-align: left; background: #475862; color: #edf3f4; font-family: var(--c13-cond); transition: background-color .3s, color .3s, opacity .25s, filter .15s; }
.c13-tile:hover { filter: brightness(1.14); } .c13-tw.is-lit .c13-tile { box-shadow: inset 0 0 0 3px var(--lit, #fff); } .c13-tw.is-sel { z-index: 3; } .c13-tw.is-sel .c13-tile { box-shadow: inset 0 0 0 3px #fff, inset 0 0 0 5px rgba(20, 30, 36, .55); }
.c13-tile:focus-visible { outline: 3px solid #ffd479; outline-offset: -3px; border-radius: 3px; }
.c13-tn { font: 700 14px/1.15 var(--c13-cond); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; } .c13-ts, .c13-tl { font: 13px/1.2 var(--c13-cond); opacity: .92; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.c13-tile[data-sz="xs"] { padding: 5px 6px; } .c13-tile[data-sz="xs"] .c13-tn, .c13-tile[data-sz="s"] .c13-tn { font-size: 12.5px; white-space: normal; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow-wrap: anywhere; } .c13-tile[data-sz="xs"] .c13-ts, .c13-tile[data-sz="xs"] .c13-tl, .c13-tile[data-sz="s"] .c13-tl { display: none; }
.c13-tile[data-sz="v"] { padding: 8px 4px 6px; align-items: center; } .c13-tile[data-sz="v"] .c13-tn { writing-mode: vertical-rl; display: block; white-space: nowrap; font-size: 12.5px; } .c13-tile[data-sz="v"] .c13-ts, .c13-tile[data-sz="v"] .c13-tl, .c13-tile[data-sz="v"] .c13-ok { display: none !important; }
.c13-tw[data-flag="1"] .c13-tn { margin-right: 20px; } .c13-tw[data-flag="1"][data-pf="1"] .c13-tn { margin-right: 30px; }
.c13-tw[data-flag="1"][data-pf="1"] .c13-ts { margin-right: 26px; }
.c13-tw[data-flag="1"][data-fb="1"] .c13-tile { padding-bottom: 26px; } .c13-tw[data-flag="1"][data-fb="1"][data-pf="1"] .c13-tile { padding-bottom: 34px; } .c13-tw[data-flag="1"][data-fb="1"] .c13-tn, .c13-tw[data-flag="1"][data-fb="1"] .c13-ts { margin-right: 0; }
.c13-tile[data-sz="l"] .c13-tn { font-size: 18px; } .c13-tile[data-sz="l"] .c13-ts, .c13-tile[data-sz="l"] .c13-tl { font-size: 14px; }
.c13-tile[data-c="teal"] { background: #1f7a73; } .c13-tile[data-c="green"] { background: #3a8346; } .c13-tile[data-c="slate"] { background: #44555f; color: #d3e0e5; }
.c13-tile[data-c="stripe"] { background: #44555f; color: #e4ecef; box-shadow: inset 7px 0 0 #d4a63f; padding-left: 15px; } .c13-tile[data-c="ochre"] { background: #d4a63f; color: #1c2a2f; }
.c13-tile[data-c="plan"] { background-color: #36474f; background-image: repeating-linear-gradient(-45deg, rgba(79, 190, 178, .26) 0 5px, transparent 5px 11px); text-shadow: 0 1px 2px rgba(0, 0, 0, .7); }
.c13-tile[data-c="sk-minimal-diff"] { background: #34809f; } .c13-tile[data-c="sk-test-first"] { background: #7762ad; } .c13-tile[data-c="sk-minor-units"] { background: #d4a63f; color: #1c2a2f; }
.c13-tile[data-c="sk-no-side-effects"] { background: #b5523b; } .c13-tile[data-c="sk-docs-sync"] { background: #3a8346; }
.c13-tile[data-new="1"]::after, .c13-tile[data-c="plan"]::after { content: ""; position: absolute; inset: 4px; border: 1.5px dashed rgba(255, 255, 255, .7); border-radius: 2px; pointer-events: none; } .c13-tile[data-c="plan"]::after { border-color: rgba(127, 216, 204, .8); }
.c13-tw.is-dim .c13-tile { opacity: .28; filter: saturate(.6); } .c13-plot.has-trace .c13-tw:not(.is-trace) .c13-tile { opacity: .38; } .c13-tw.is-trace .c13-tile { box-shadow: inset 0 0 0 3px #ffd479; }
.c13-mix { position: absolute; left: 0; right: 0; bottom: 0; height: 5px; display: none; } .c13-plot[data-mode="skill"] .c13-mix { display: flex; } .c13-mix i { flex: 1 1 0; }
.c13-ok { position: absolute; right: 6px; bottom: 7px; width: 18px; height: 18px; border-radius: 50%; background: rgba(255, 255, 255, .92); color: #1d6b3d; display: none; place-items: center; } .c13-tw[data-ok="1"] .c13-ok { display: grid; } .c13-tile[data-sz="xs"] .c13-ok { display: none !important; }
.c13-tw.is-pulse::before { content: ""; position: absolute; inset: -3px; border: 2px solid #9ff0e3; border-radius: 6px; z-index: 2; pointer-events: none; animation: c13-pulse 1.5s ease-in-out infinite; } @keyframes c13-pulse { 50% { opacity: .15; transform: scale(1.02); } }
.c13-flag { position: absolute; right: 4px; top: 4px; z-index: 4; display: block; width: 22px; height: 26px; padding: 0; background: none; color: #c8452f; cursor: pointer; transform-origin: 100% 0; transition: transform .18s; }
.c13-flag.is-pin { width: 15px; height: 18px; top: 5px; } .c13-flag.is-pin::after { content: ""; position: absolute; inset: -5px -4px; } .c13-tw[data-fb="1"] .c13-flag { top: auto; bottom: 6px; }
.c13-fsv { display: block; width: 100%; height: 100%; overflow: visible; filter: drop-shadow(0 1px 1.5px rgba(0, 0, 0, .5)); } .c13-fsv .fp { fill: none; stroke: #fff; stroke-width: 2.4; stroke-linecap: round; } .c13-fsv .fb { fill: currentColor; stroke: #fff; stroke-width: 1.6; stroke-linejoin: round; } .c13-fsv .fk { fill: none; stroke: #fff; stroke-width: 1.7; stroke-linecap: round; stroke-linejoin: round; }
.c13-flag[data-pri="soon"] { color: #a86f08; } .c13-flag[data-pri="later"] { color: #3f86b3; } .c13-flag[data-done="1"] { color: #2e8f4f; }
.c13-flag:hover, .c13-flag.is-hot { transform: scale(1.12); } .c13-flag.is-hot .c13-fsv { filter: drop-shadow(0 0 2px #ffd479) drop-shadow(0 0 3px #ffd479) drop-shadow(0 1px 1.5px rgba(0, 0, 0, .5)); }
.c13-flag:focus-visible { outline: 3px solid #ffd479; outline-offset: 2px; border-radius: 3px; }
.c13-lgw { position: relative; flex: none; margin-top: 4px; min-height: 32px; }
.c13-legend { display: flex; flex-wrap: wrap; align-items: center; gap: 2px 14px; min-height: 32px; padding-right: 8px; font: 13px var(--c13-cond); color: #c1d0d6; }
.c13-lga { display: flex; flex-wrap: wrap; align-items: center; gap: 2px 8px; min-width: 0; } .c13-lgb { display: flex; align-items: center; gap: 12px; margin-left: auto; flex: none; }
.c13-lg { display: inline-flex; align-items: center; gap: 6px; padding: 3px 6px; border-radius: 5px; white-space: nowrap; } .c13-lg i { width: 15px; height: 15px; border-radius: 3px; flex: none; background: var(--lc, #44555f); } .c13-lg em { font-style: normal; color: #8fa4ae; }
.c13-lg i.is-plan { background: #36474f repeating-linear-gradient(-45deg, rgba(79, 190, 178, .6) 0 3px, transparent 3px 6px); } .c13-lg i.is-new { border: 1.5px dashed rgba(255, 255, 255, .85); } .c13-lg i.is-stripe { box-shadow: inset 4px 0 0 #d4a63f; }
button.c13-lg { cursor: pointer; border: 1px solid transparent; color: #dbe6ea; } button.c13-lg:hover { border-color: #5b717c; } button.c13-lg[aria-pressed="true"] { background: #e9f0f1; color: #182127; } button.c13-lg[aria-pressed="true"] em { color: #435a64; }
.c13-lg-sp { color: #8fa4ae; white-space: nowrap; } .c13-lgb .c13-ok { position: static; display: grid; width: 17px; height: 17px; flex: none; } .c13-ls { display: none; }
.c13-trc { position: absolute; inset: 0 8px 0 0; display: none; align-items: center; padding: 0 12px; border-radius: 6px; background: #2e3f48; box-shadow: inset 0 0 0 1.5px #ffd479; color: #fff; font: 13.5px/1.3 var(--c13-cond); } .c13-trc b { margin-right: 8px; white-space: nowrap; } .c13-trc span { color: #d6e2e6; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.c13-lgw.is-tracing .c13-legend { opacity: 0; } .c13-lgw.is-tracing .c13-trc { display: flex; }
/* run row */
.c13-runrow { flex: none; display: flex; align-items: stretch; gap: 8px; height: 52px; margin: 4px 8px 0 0; }
.c13-rl { display: flex; flex-direction: column; justify-content: center; padding-right: 6px; } .c13-rl b { font: 700 15px/1.1 var(--c13-cond); color: #fff; } .c13-rl > span { font: 12.5px var(--c13-cond); color: #9fb4bd; }
.c13-steps { flex: 1; display: flex; gap: 4px; min-width: 0; }
.c13-st { flex: 1 1 0; min-width: 0; display: flex; flex-direction: column; justify-content: center; align-items: flex-start; gap: 1px; padding: 0 9px; border-radius: 5px; background: #1b262c; border: 1px solid #3a4d57; color: #bccbd1; overflow: hidden; } .c13-st:hover { border-color: #8fd3ca; color: #fff; }
.c13-st small { display: flex; align-items: center; gap: 4px; font: 700 12px/1.2 var(--c13-cond); opacity: .85; } .c13-st span { font: 600 13.5px/1.2 var(--c13-cond); max-width: 100%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.c13-st.s-done { background: #1f5f58; border-color: #1f5f58; color: #fff; } .c13-st.s-current { background: #25508a; border-color: #8cc4ff; color: #fff; box-shadow: 0 0 0 2px rgba(140, 196, 255, .35); } .c13-st.s-stopped { background: #8d3b2a; border-color: #ff9e8c; color: #fff; }
.c13-st.s-notreached, .c13-st.s-pending { border-style: dashed; color: #9fb4bd; } .c13-st[aria-pressed="true"] { box-shadow: 0 0 0 2px #ffd479; }
.c13-old { flex: none; display: flex; align-items: center; gap: 8px; padding: 0 12px; border-radius: 5px; background: #1b262c; border: 1px dashed #8a7233; color: #e6d7a9; text-align: left; font: 600 13.5px/1.2 var(--c13-cond); } .c13-old small { display: block; font: 12.5px var(--c13-cond); color: #b9ab7c; }
.c13-old:hover { border-color: #d4a63f; } .c13-old .c13-sw { width: 10px; height: 26px; border-radius: 2px; background: #d4a63f; flex: none; opacity: .4; } .c13-old[aria-pressed="true"] { border-style: solid; border-color: #d4a63f; background: #3a3320; } .c13-old[aria-pressed="true"] .c13-sw { opacity: 1; }
/* seam */
.c13-seam { flex: none; width: 12px; cursor: col-resize; position: relative; touch-action: none; } .c13-seam::after { content: ""; position: absolute; left: 5px; top: 14px; bottom: 14px; width: 2px; border-radius: 1px; background: #3f525c; transition: background .15s; }
.c13-seam:hover::after, .c13-seam:focus-visible::after { background: #8fd3ca; }
/* inspector */
.c13-ins { flex: none; width: var(--c13-iw); display: flex; flex-direction: column; background: #f2f4f3; color: var(--rf-fg); font: 13.5px/1.45 var(--rf-font); border-left: 1px solid #0f171b; }
.c13-tabs { flex: none; display: flex; align-items: flex-end; gap: 2px; padding: 8px 10px 0 6px; background: #dfe5e3; border-bottom: 1px solid #c3ccc9; }
.c13-back { display: grid; place-items: center; width: 28px; height: 30px; border-radius: 6px; color: #2c4048; margin-bottom: 1px; } .c13-back:hover:not([disabled]) { background: #cdd7d4; } .c13-back[disabled] { opacity: .3; cursor: default; }
.c13-tab { position: relative; display: inline-flex; align-items: center; gap: 6px; padding: 8px 11px 8px; border-radius: 7px 7px 0 0; font: 600 13.5px var(--rf-font); color: #4a5f67; margin-bottom: -1px; border: 1px solid transparent; border-bottom: 0; } .c13-tab:hover { color: #14262c; background: #e9eeec; }
.c13-tab[aria-selected="true"] { background: #f2f4f3; color: #14262c; border-color: #c3ccc9; box-shadow: inset 0 3px 0 #1f6f69; padding-top: 9px; }
.c13-tab b { min-width: 18px; height: 18px; padding: 0 5px; border-radius: 9px; background: #b5523b; color: #fff; font: 700 12px/18px var(--rf-font); text-align: center; }
.c13-ib { flex: 1; min-height: 0; overflow: auto; padding: 16px 18px 24px; } .c13-ib.c13-in { animation: c13-in .24s ease-out; } @keyframes c13-in { from { opacity: 0; transform: translateX(10px); } }
.c13-fh { display: grid; grid-template-columns: 7px 1fr; gap: 0 12px; } .c13-fbar { grid-row: 1 / span 3; border-radius: 3px; background: var(--fc, #44555f); }
.c13-fdir { font: 600 13px var(--rf-font); color: var(--rf-muted); } .c13-fn { font: 700 28px/1.1 var(--c13-cond); color: #14262c; word-break: break-all; }
.c13-badges { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }
.c13-pill { display: inline-flex; align-items: center; gap: 5px; padding: 2px 9px; border-radius: 999px; background: #e0e7e5; color: #2c4048; font: 600 12.5px var(--rf-font); } .c13-pill.teal { background: #cbe8e4; color: #0f4f4a; } .c13-pill.green { background: #d4ebd7; color: #1f5a2c; }
.c13-pill.ochre { background: #f1e1b4; color: #5a4208; } .c13-pill.plain { background: #e0e7e5; } .c13-pill.mono { font-family: var(--rf-mono); font-weight: 600; }
.c13-sec { margin-top: 18px; padding-top: 14px; border-top: 1px solid #d0d8d6; } .c13-sec > h3 { font: 700 14px var(--rf-font); color: #14262c; margin-bottom: 8px; display: flex; align-items: baseline; gap: 8px; } .c13-sec > h3 small { font: 400 12.5px var(--rf-font); color: var(--rf-muted); }
.c13-ins code { overflow-wrap: anywhere; } .c13-ins p { margin: 0 0 6px; } .c13-ins p.muted, .c13-ins .muted { color: var(--rf-muted); } .c13-ins .rf-diff { margin-bottom: 12px; }
.c13-ins .rf-dl { white-space: normal; } .c13-ins .rf-dl code { overflow: visible; white-space: pre-wrap; overflow-wrap: anywhere; min-width: 0; } .c13-ins .rf-dl b { text-align: center; }
.c13-who { display: grid; grid-template-columns: 38px 1fr; gap: 10px; align-items: start; } .c13-who + .c13-who { margin-top: 10px; } .c13-wb { display: grid; place-items: center; width: 38px; height: 38px; border-radius: 6px; background: #1f7a73; color: #fff; font: 700 14px var(--c13-cond); } .c13-wb.ochre { background: #d4a63f; color: #1c2a2f; } .c13-wb.none { background: #cdd5d3; color: #4a5f67; }
.c13-chips { display: flex; flex-wrap: wrap; gap: 6px; } .c13-chips .rf-skill { background: #fff; } .c13-n { font-size: 12.5px; color: var(--rf-muted); margin-left: 2px; }
.c13-empty { padding: 14px; border: 1.5px dashed #b4c0bd; border-radius: 8px; color: #405259; background: #eaeeed; }
.c13-note { padding: 8px 10px; border-radius: 6px; background: #fff; border: 1px solid #d0d8d6; margin-bottom: 6px; } .c13-note p { margin: 2px 0 0; font-size: 12.5px; color: var(--rf-muted); }
.c13-kind { display: inline-block; font: 700 12px var(--rf-font); padding: 0 7px; border-radius: 4px; background: #e0e7e5; margin-right: 6px; } .c13-kind.fact { background: #d4ebd7; color: #1f5a2c; } .c13-kind.hypothesis { background: #f6e6b5; color: #5a4208; } .c13-kind.rejected { background: #f3d6cf; color: #7a2a1a; } .c13-kind.issue { background: #f6dcc4; color: #6b3a0b; }
.c13-tr { display: grid; grid-template-columns: 1fr 1fr; gap: 2px 10px; padding: 7px 4px; border-bottom: 1px solid #d9dfdd; font-size: 12.5px; } .c13-tr.is-proof { background: #e7efed; border-radius: 5px; }
.c13-tr-n { grid-column: 1 / -1; display: flex; flex-wrap: wrap; align-items: baseline; gap: 2px 6px; } .c13-tr-n code { font-weight: 600; overflow-wrap: anywhere; } .c13-pf { font-size: 12px; font-weight: 700; color: #1f6f69; }
.c13-tr-v { display: flex; align-items: baseline; gap: 6px; min-width: 0; color: var(--rf-muted); } .c13-tr-v small { font-size: 12px; min-width: 64px; color: var(--rf-muted); } .c13-tr-v.s-fail { color: #b03a2b; font-weight: 700; } .c13-tr-v.s-pass { color: #1f6f3f; font-weight: 700; }
.c13-btn { display: inline-flex; align-items: center; gap: 6px; padding: 6px 12px; border-radius: 7px; background: #1f6f69; color: #fff; font: 600 13px var(--rf-font); } .c13-btn:hover { filter: brightness(1.12); } .c13-btn.ghost { background: transparent; color: #1f6f69; box-shadow: inset 0 0 0 1.5px #1f6f69; }
.c13-tag { display: inline-block; white-space: nowrap; padding: 2px 10px; border-radius: 999px; font: 700 12.5px var(--rf-font); color: #fff; background: #b5523b; } .c13-tag.soon { background: #8b6612; } .c13-tag.later { background: #4a6672; } .c13-tag.done { background: #2e7a43; }
.c13-dq { font: 700 20px/1.3 var(--rf-font); margin: 10px 0 8px; color: #14262c; } .c13-ins .rf-opt { padding: 10px 14px; } .c13-ins .rf-opt-l { font-size: 14px; }
.c13-q { display: grid; grid-template-columns: auto 1fr; align-items: start; gap: 10px; width: 100%; text-align: left; padding: 9px 10px; margin-bottom: 6px; border: 1px solid #cdd5d3; border-radius: 8px; background: #fff; } .c13-q:hover { border-color: #1f6f69; } .c13-q[aria-current="true"] { border-color: #1f6f69; box-shadow: inset 3px 0 0 #1f6f69; } .c13-q > div > span { color: var(--rf-muted); font-size: 12.5px; display: block; }
.c13-verdict { display: flex; gap: 8px; align-items: flex-start; padding: 10px 12px; border-radius: 8px; font-weight: 600; background: #dbe8f6; color: #163a66; } .c13-verdict.t-ok { background: #d4ebd7; color: #1d4d2a; } .c13-verdict.t-stop { background: #f6dcd5; color: #7a2a1a; }
.c13-cmp { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; } .c13-cmp > div { padding: 9px 11px; border-radius: 8px; background: #fff; border: 1px solid #d0d8d6; } .c13-cmp span { display: block; font-size: 12.5px; color: var(--rf-muted); } .c13-cmp b { font-size: 14px; } .c13-cmp .is-pass { border-color: #84c397; background: #eff9f1; } .c13-cmp .is-pending, .c13-cmp .is-not_run { border-style: dashed; }
.c13-ba { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; } .c13-ba > div { padding: 10px 12px; border-radius: 8px; border: 1px solid #d0d8d6; background: #fff; font-size: 13px; } .c13-ba b { display: block; margin-bottom: 3px; } .c13-ba .bad { background: #fbece8; border-color: #e3b0a6; } .c13-ba .good { background: #eff9f1; border-color: #9fd2ae; } .c13-ba .na { border-style: dashed; color: var(--rf-muted); }
.c13-frow { display: flex; align-items: center; gap: 8px; width: 100%; padding: 6px 4px; border-bottom: 1px solid #d9dfdd; text-align: left; font-size: 13px; } .c13-frow:hover { background: #e6ebe9; } .c13-frow code { font-weight: 600; flex: 1; word-break: break-all; } .c13-frow .a { color: #1d6b3d; font-family: var(--rf-mono); font-size: 12.5px; } .c13-frow .d { color: #b03a2b; font-family: var(--rf-mono); font-size: 12.5px; }
.c13-ev { display: grid; gap: 0; } .c13-ev .c13-tests { margin-top: 2px; } .c13-log li { display: grid; grid-template-columns: 52px 1fr; gap: 8px; padding: 4px 0; font-size: 12.5px; border-bottom: 1px solid #e0e6e4; } .c13-log time { font-variant-numeric: tabular-nums; color: var(--rf-muted); } .c13-ins .rf-steps li.is-pin { background: #fdf0c8; border-radius: 5px; }
.c13-ins .rf-steps li { padding: 4px 4px; } .c13-lead { font: 600 17px/1.4 var(--rf-font); margin-bottom: 10px; color: #14262c; } .c13-ul { padding-left: 18px; list-style: disc; } .c13-ul li { margin: 2px 0; }
/* chat drawer */
.c13-chat { flex: none; background: #dfe5e3; border-top: 1px solid #c3ccc9; } .c13-cb { display: flex; align-items: center; gap: 8px; width: 100%; height: 38px; padding: 0 16px; font: 600 13.5px var(--rf-font); color: #2c4048; } .c13-cb:hover { background: #d3dbd8; } .c13-cb small { margin-left: auto; font: 500 12.5px var(--rf-font); color: var(--rf-muted); } .c13-cb .rf-ic.up { transition: transform .25s; } .c13-chat[data-open="true"] .c13-cb .rf-ic.up { transform: rotate(180deg); }
.c13-cd { height: 0; visibility: hidden; overflow: hidden; display: flex; flex-direction: column; transition: height .3s cubic-bezier(.3, .8, .2, 1), visibility 0s .3s; background: #f2f4f3; } .c13-chat[data-open="true"] .c13-cd { height: 290px; visibility: visible; transition: height .3s cubic-bezier(.3, .8, .2, 1); }
.c13-ctx { flex: none; padding: 7px 16px; font-size: 12.5px; color: var(--rf-muted); border-bottom: 1px solid #d9dfdd; } .c13-ct { flex: 1; min-height: 0; overflow: auto; padding: 10px 16px; } .c13-cf { flex: none; padding: 8px 16px 12px; }
@container rf (max-width: 1250px) {
  .c13-body { --c13-iw: 372px; } .c13-h1 { gap: 14px; } .c13-brand { flex-basis: 250px; } .c13-read { gap: 12px; } .c13-sf { display: none; } .c13-ss { display: inline; } .c13-h2 { gap: 6px; } .c13-div { margin: 0 2px; }
  .c13-segl, .c13-lg-sp { display: none; } .c13-tools { gap: 8px; } .c13-seg { padding-left: 3px; } .c13-seg button { padding: 5px 10px; } .c13-fc { padding: 5px 10px; }
  .c13-lg em { display: none; } .c13-legend { gap: 2px 8px; } .c13-lga { gap: 2px 4px; } .c13-lgb { gap: 6px; } .c13-ll { display: none; } .c13-ls { display: inline; } .c13-lg { padding: 3px 4px; gap: 5px; } .c13-rl > span, .c13-rw { display: none; } .c13-old small { display: none; } .c13-old { padding: 0 9px; } .c13-st { padding: 0 5px; } .c13-st span { font-size: 12px; } .c13-rl b { font-size: 13px; } .c13-runrow { gap: 6px; }
  .c13-bt { display: none; } .c13-fn { font-size: 24px; } .c13-tab { padding-left: 9px; padding-right: 9px; } .c13-ib { padding: 14px 14px 20px; } .c13-cmp, .c13-ba { grid-template-columns: 1fr; }
}
@media (prefers-reduced-motion: reduce) { .c13-ib.c13-in { animation: none; } .c13-tw.is-pulse::before { animation: none; } }
`,
  mount: function (root, ctx) {
    var esc = ctx.esc, ui = ctx.ui, icon = ctx.icon, D = ctx.data;
    var MINUS = '−';
    var SK = { 'minimal-diff': { c: '#34809f', fg: '#fff' }, 'test-first': { c: '#7762ad', fg: '#fff' }, 'minor-units': { c: '#d4a63f', fg: '#1c2a2f' }, 'no-side-effects': { c: '#b5523b', fg: '#fff' }, 'docs-sync': { c: '#3a8346', fg: '#fff' } };
    var SKSHORT = { 'minimal-diff': 'Minimal diff', 'test-first': 'Test first', 'minor-units': 'Minor units', 'no-side-effects': 'No side effects', 'docs-sync': 'Docs sync', 'release-note': 'Release note', 'type-hints': 'Type hints', 'query-budget': 'Query budget' };
    var CAND = { pass: 'Pass', fail: 'Fail', pending: 'Not run yet', not_run: 'Not run', na: 'n/a' };
    var GH = 20; // height of a group's label strip

    /* ---------- files: stable across scenarios. New files are sized by their finished diff. ---------- */
    var finalAdd = {};
    D.diffFiles.forEach(function (f) { var a = 0; f.hunks.forEach(function (h) { a += h.add; }); finalAdd[f.path] = a; });
    var FILES = ctx.view().files.map(function (f) {
      var loc = f.loc || finalAdd[f.path] || 0, parts = f.path.split('/');
      return { path: f.path, name: parts[parts.length - 1], dir: parts.length > 1 ? parts[0] : '', w: Math.max(loc, 34), loc: f.loc, kind: /^tests\//.test(f.path) ? 'test' : (/^docs\/|\.md$/.test(f.path) ? 'doc' : 'src') };
    });
    var BY = {}; FILES.forEach(function (f) { BY[f.path] = f; });

    /* ---------- ui state (never reset by a render) ---------- */
    var mode = 'state', filt = { changed: false, tests: false, docs: false }, skillF = '', showOlder = true;
    var sel = { kind: 'file', path: 'booking/rebook.py' }, lastFile = 'booking/rebook.py', lastDec = '', hist = [];
    var chatOpen = false, hoverStep = 0, pinStep = 0, inspW = 0, lastKey = '', LAY = { tiles: {}, groups: {} }, visSig = '';
    var FM = {}, DM = {}, FLAGS = {}, PRIM = {}, STEPFILES = {}, curView = null;
    var chatStick = true, chatN = -1, popAnchor = null;

    /* ---------- skeleton ---------- */
    root.innerHTML = '<div class="c13"><header class="c13-head"></header><button type="button" class="c13-banner" data-rf="decision" data-c13="banner"></button>' +
      '<div class="c13-body"><section class="c13-left"><div class="c13-tools"></div><div class="c13-map" data-mode="state"><div class="c13-plot" data-mode="state"></div></div><div class="c13-lgw"><div class="c13-legend"></div><div class="c13-trc"></div></div><div class="c13-runrow"></div></section>' +
      '<div class="c13-seam" role="separator" aria-orientation="vertical" aria-label="Resize the inspector. Arrow keys nudge it, double click resets." tabindex="0"></div>' +
      '<aside class="c13-ins" aria-label="Inspector"><div class="c13-tabs" role="tablist"></div><div class="c13-ib" tabindex="0"></div>' +
      '<div class="c13-chat" data-open="false"><button type="button" class="c13-cb" data-c13="chat" aria-expanded="false"></button><div class="c13-cd"><div class="c13-ctx"></div><div class="c13-ct"></div><div class="c13-cf">' + ui.chatForm('Ask about this file') + '</div></div></div></aside></div></div>';
    var q = function (s) { return root.querySelector(s); };
    var head = q('.c13-head'), banner = q('.c13-banner'), tools = q('.c13-tools'), plot = q('.c13-plot'), mapEl = q('.c13-map'), legend = q('.c13-legend'), lgw = q('.c13-lgw'), trc = q('.c13-trc'), runrow = q('.c13-runrow');
    var bodyEl = q('.c13-body'), seam = q('.c13-seam'), tabs = q('.c13-tabs'), ib = q('.c13-ib'), chat = q('.c13-chat'), chatBar = q('.c13-cb'), chatCtx = q('.c13-ctx'), chatThread = q('.c13-ct'), chatInput = q('.c13-cf input');
    var GROUPS = {}, TW = {};
    ['booking', 'tests', 'docs', ''].forEach(function (g) {
      var el = document.createElement('div'); el.className = 'c13-grp is-out'; el.innerHTML = '<span class="c13-gl">' + (g ? g + '/' : 'root') + '<span class="c13-gn"></span></span>'; plot.appendChild(el); GROUPS[g] = el;
    });
    FILES.forEach(function (f) {
      var el = document.createElement('div'); el.className = 'c13-tw is-out'; el.setAttribute('data-path', f.path);
      el.innerHTML = '<button type="button" class="c13-tile" data-c13="tile" data-path="' + esc(f.path) + '"><span class="c13-tn">' + esc(f.name).replace(/([_.])/g, '$1<wbr>') + '</span><span class="c13-ts"></span><span class="c13-tl"></span><span class="c13-ok">' + icon('check', 12) + '</span><span class="c13-mix"></span></button>' +
        '<button type="button" class="c13-flag" data-c13="flag" style="display:none"></button>';
      plot.appendChild(el); TW[f.path] = el;
    });

    /* ---------- derived helpers ---------- */
    function stOf(fm) { return fm.status === 'M' ? 'mod' : fm.status === 'A' ? 'new' : fm.status === 'planned' ? 'plan' : fm.status === 'older' ? 'old' : 'same'; }
    function isChanged(st) { return st === 'mod' || st === 'new' || st === 'plan' || (st === 'old' && showOlder); }
    function skillWeights(d) {
      var c = {}; if (!d) return c;
      d.hunks.forEach(function (h) { h.skills.forEach(function (id, i) { c[id] = (c[id] || 0) + (i === 0 ? 1.5 : 1); }); });
      return c;
    }
    function dominant(c, v) { var best = '', n = 0; v.skills.forEach(function (s) { if ((c[s.id] || 0) > n) { best = s.id; n = c[s.id]; } }); return best; }
    function coverFor(v, path) {
      var base = path.split('/').pop(), file = /^tests\//.test(path) ? path : (/^booking\//.test(path) ? 'tests/test_' + base : '');
      return file ? v.evidence.tests.filter(function (t) { return t.file === file; }) : [];
    }
    function hit(text, f) {
      if (text.indexOf(f.path) >= 0) return true;
      return new RegExp('(^|[\\s,(])' + f.name.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '(?![\\w])').test(text);
    }
    function stepFilesOf(v) {
      var m = {};
      v.run.events.forEach(function (e) { FILES.forEach(function (f) { if (hit(e.text, f)) { (m[e.step] = m[e.step] || {})[f.path] = 1; } }); });
      return m;
    }
    function writingPath(v) { if (v.scenario !== 'running') return ''; var hitP = ''; FILES.forEach(function (f) { if (v.run.sentence.indexOf(f.path) >= 0) hitP = f.path; }); return hitP; }
    function flagMap(v) {
      var m = {}, d0 = v.decision;
      v.files.forEach(function (f) {
        var st = stOf(f);
        if (st === 'mod' || st === 'new' || st === 'plan') { if (v.scenario !== 'running' || f.path === 'booking/rebook.py' || f.path === 'booking/waitlist.py') m[f.path] = d0; }
      });
      v.decisions.forEach(function (d) { if (d.id === 'resume-41') m['booking/fares.py'] = d; });
      return m;
    }
    function flaggedOf(v, id) { var out = []; Object.keys(FLAGS).forEach(function (p) { if (FLAGS[p].id === id) out.push(p); }); return out; }
    /* one full-size flag per decision, on the file it is mainly about; the other files it affects get small pins */
    function primaryMap() { var m = {}, seen = {}; Object.keys(FLAGS).forEach(function (p) { var id = FLAGS[p].id; if (!seen[id]) { seen[id] = flaggedOf(null, id); m[id] = seen[id].indexOf('booking/rebook.py') >= 0 ? 'booking/rebook.py' : seen[id][0]; } }); return m; }
    function flagSvg(done, tick) {
      return '<svg class="c13-fsv" viewBox="0 0 20 24" aria-hidden="true" focusable="false"><path class="fp" d="M4.2 2.4V22"/><path class="fb" d="M4.8 3.2h12.4l-3.7 4.8 3.7 4.8H4.8z"/>' + (done && tick ? '<path class="fk" d="M7.6 7.9l2.1 2.2 3.8-4"/>' : '') + '</svg>';
    }
    function sname(v, id) { var s = v.skills.filter(function (x) { return x.id === id; })[0]; return s ? s.name : id; }
    function labelOf(s, v) {
      return s.kind === 'file' ? s.path : { decision: 'the decision', evidence: 'the evidence', run: 'the run', project: 'the project' }[s.kind];
    }
    function colourOf(st, d, v) {
      if (mode === 'skill') {
        if (st === 'mod' || st === 'new') { var dom = dominant(skillWeights(d), v); return dom ? 'sk-' + dom : 'slate'; }
        if (st === 'plan') return 'plan';
        return st === 'old' && showOlder ? 'stripe' : 'slate';
      }
      if (st === 'mod') return 'teal'; if (st === 'new') return mode === 'run' ? 'teal' : 'green'; if (st === 'plan') return 'plan';
      if (st === 'old') return showOlder ? (mode === 'run' ? 'ochre' : 'stripe') : 'slate';
      return 'slate';
    }
    function fileHasSkill(d, id) { return !!d && d.hunks.some(function (h) { return h.skills.indexOf(id) >= 0; }); }

    /* ---------- treemap: squarified layout ---------- */
    function squarify(items, x, y, w, h) {
      var out = {}; if (!items.length || w <= 0 || h <= 0) return out;
      items = items.slice().sort(function (a, b) { return b.v - a.v; });
      var total = 0; items.forEach(function (i) { total += i.v; });
      var k = (w * h) / total, rest = items.map(function (i) { return { key: i.key, a: i.v * k }; });
      var rx = x, ry = y, rw = w, rh = h, row = [], rowSum = 0;
      function worst(r, sum, side) { var mx = 0, mn = Infinity; r.forEach(function (c) { if (c.a > mx) mx = c.a; if (c.a < mn) mn = c.a; }); return Math.max((side * side * mx) / (sum * sum), (sum * sum) / (side * side * mn)); }
      function flush() {
        if (!row.length) return;
        var i, c;
        if (rw >= rh) { var cw = rowSum / rh, cy = ry; for (i = 0; i < row.length; i++) { c = row[i]; out[c.key] = { x: rx, y: cy, w: cw, h: c.a / cw }; cy += c.a / cw; } rx += cw; rw -= cw; }
        else { var ch = rowSum / rw, cx = rx; for (i = 0; i < row.length; i++) { c = row[i]; out[c.key] = { x: cx, y: ry, w: c.a / ch, h: ch }; cx += c.a / ch; } ry += ch; rh -= ch; }
        row = []; rowSum = 0;
      }
      rest.forEach(function (c) {
        var side = Math.min(rw, rh), nr = row.concat([c]), ns = rowSum + c.a;
        if (!row.length || worst(nr, ns, side) <= worst(row, rowSum, side)) { row = nr; rowSum = ns; } else { flush(); row = [c]; rowSum = c.a; }
      });
      flush();
      return out;
    }
    function computeLayout(W, H, vis) {
      var gs = {}, order = [], out = { groups: {}, tiles: {} };
      FILES.forEach(function (f) { if (!vis[f.path]) return; if (!gs[f.dir]) { gs[f.dir] = { v: 0, files: [] }; order.push(f.dir); } gs[f.dir].v += f.w; gs[f.dir].files.push(f); });
      var gr = squarify(order.map(function (g) { return { key: g, v: gs[g].v }; }), 0, 0, W, H);
      order.forEach(function (g) {
        var r = gr[g], gx = r.x + 2, gy = r.y + 2, gw = r.w - 4, gh = r.h - 4;
        out.groups[g] = { x: gx, y: gy, w: gw, h: gh, n: gs[g].files.length };
        var tr = squarify(gs[g].files.map(function (f) { return { key: f.path, v: f.w }; }), gx + 3, gy + GH, gw - 6, gh - GH - 3);
        Object.keys(tr).forEach(function (p) { var t = tr[p]; out.tiles[p] = { x: t.x + 1.5, y: t.y + 1.5, w: Math.max(6, t.w - 3), h: Math.max(6, t.h - 3) }; });
      });
      return out;
    }
    function visibility() {
      var m = {}, kinds = filt.tests || filt.docs;
      FILES.forEach(function (f) {
        var ok = true;
        if (filt.changed && FM[f.path]) ok = isChanged(stOf(FM[f.path]));
        if (ok && kinds) ok = (filt.tests && f.kind === 'test') || (filt.docs && f.kind === 'doc');
        m[f.path] = ok;
      });
      return m;
    }
    function place(el, r) { el.style.left = r.x + 'px'; el.style.top = r.y + 'px'; el.style.width = r.w + 'px'; el.style.height = r.h + 'px'; }
    function applyLayout(animate) {
      var W = plot.clientWidth, H = plot.clientHeight; if (W < 80 || H < 80) return;
      if (!animate) plot.classList.add('no-anim');
      LAY = computeLayout(W, H, visibility());
      Object.keys(GROUPS).forEach(function (g) {
        var r = LAY.groups[g], el = GROUPS[g];
        if (r) { place(el, r); el.classList.remove('is-out'); var n = el.querySelector('.c13-gn'); n.textContent = r.w > 120 ? r.n + (r.n === 1 ? ' file' : ' files') : ''; } else el.classList.add('is-out');
      });
      FILES.forEach(function (f) {
        var r = LAY.tiles[f.path], el = TW[f.path], b = el.firstChild;
        if (r) {
          place(el, r); el.classList.remove('is-out'); b.tabIndex = 0;
          var sz = (r.w < 64 && r.h > r.w * 1.45) ? 'v' : (r.w < 76 || r.h < 46) ? 'xs' : ((r.w < 130 || r.h < 66) ? 's' : (r.w > 210 && r.h > 120 ? 'l' : 'm'));
          b.setAttribute('data-sz', sz); el.setAttribute('data-sz', sz);
          el.setAttribute('data-fb', (sz === 'v' || (sz === 'xs' && r.w < 76 && r.h >= 70)) ? '1' : '');   // narrow tiles carry their flag at the foot so the name keeps the width
        } else { el.classList.add('is-out'); b.tabIndex = -1; }
      });
      if (!animate) { void plot.offsetWidth; plot.classList.remove('no-anim'); }
    }

    /* ---------- paint the map from the view ---------- */
    function paintMap(v) {
      FM = {}; v.files.forEach(function (f) { FM[f.path] = f; }); DM = {}; v.diff.files.forEach(function (d) { DM[d.path] = d; });
      FLAGS = flagMap(v); PRIM = primaryMap(); STEPFILES = stepFilesOf(v);
      var writing = writingPath(v);
      mapEl.setAttribute('data-mode', mode); plot.setAttribute('data-mode', mode);
      FILES.forEach(function (f) {
        var el = TW[f.path], b = el.firstChild, fl = el.lastChild, fm = FM[f.path], d = DM[f.path], st = stOf(fm), isW = f.path === writing;
        b.setAttribute('data-c', colourOf(st, d, v)); b.setAttribute('data-new', st === 'new' ? '1' : '');
        var sub = isW ? 'writing now' : st === 'mod' ? '+' + fm.add + ' ' + MINUS + fm.del : st === 'new' ? (d && !d.complete ? '+' + fm.add + ' so far' : 'new, +' + fm.add) : st === 'plan' ? 'planned' : st === 'old' ? 'run #41, half done' : f.loc + ' lines';
        b.querySelector('.c13-ts').textContent = sub;
        b.querySelector('.c13-tl').textContent = (st === 'mod' || st === 'old') && f.loc ? f.loc + ' lines' : '';
        var w = skillWeights(d), tot = 0, mix = ''; Object.keys(w).forEach(function (k) { tot += w[k]; });
        v.skills.forEach(function (s) { if (w[s.id] && SK[s.id]) mix += '<i style="flex-grow:' + w[s.id] + ';background:' + SK[s.id].c + '"></i>'; });
        b.querySelector('.c13-mix').innerHTML = mix;
        var cov = (st === 'mod' || st === 'new') ? coverFor(v, f.path) : [], ok = cov.length > 0 && cov.every(function (t) { return t.candidate === 'pass'; });
        el.setAttribute('data-ok', ok ? '1' : ''); el.setAttribute('data-flag', FLAGS[f.path] ? '1' : '');
        b.setAttribute('aria-label', f.path + ': ' + (st === 'mod' ? 'edited by run #42, ' + sub : st === 'new' ? 'new file, ' + sub : st === 'plan' ? 'planned, not written yet' : st === 'old' ? 'half-edited by run #41' : 'not touched, ' + f.loc + ' lines') + (ok ? '. Matching test file passes, matched by file name, not measured coverage' : '') + (FLAGS[f.path] ? (PRIM[FLAGS[f.path].id] === f.path ? '. A decision is flagged here' : '. A decision also affects this file') : ''));
        b.setAttribute('title', f.path + ' (' + sub + ')' + (ok ? '. Matching test file passes (matched by file name, not measured coverage)' : ''));
        var on = sel.kind === 'file' && sel.path === f.path;
        el.classList.toggle('is-sel', on); b.setAttribute('aria-pressed', on ? 'true' : 'false'); el.classList.toggle('is-pulse', isW);
        el.classList.toggle('is-dim', !!skillF && !fileHasSkill(d, skillF)); el.classList.toggle('is-lit', !!skillF && fileHasSkill(d, skillF)); if (skillF && SK[skillF]) el.style.setProperty('--lit', SK[skillF].c);
        var dec = FLAGS[f.path];
        if (dec) {
          var main = PRIM[dec.id] === f.path;
          el.setAttribute('data-pf', main ? '1' : '');
          fl.style.display = ''; fl.setAttribute('data-dec', dec.id); fl.setAttribute('data-pri', dec.priority); fl.setAttribute('data-done', dec.answered ? '1' : ''); fl.classList.toggle('is-pin', !main);
          fl.innerHTML = flagSvg(dec.answered, main);
          fl.setAttribute('aria-label', (main ? 'Decision flagged on ' : 'Decision also affects ') + f.name + ': ' + dec.question); fl.setAttribute('title', (dec.answered ? 'Answered: ' : (main ? 'Decision: ' : 'Same decision, also affects this file: ')) + dec.question);
          fl.classList.toggle('is-hot', sel.kind === 'decision' && sel.id === dec.id);
        } else { fl.style.display = 'none'; el.setAttribute('data-pf', ''); }
      });
      var sig = JSON.stringify(visibility()); if (sig !== visSig) { var anim = visSig !== ''; visSig = sig; applyLayout(anim); }
      paintTrace();
    }
    function traceText(n) {
      var v = curView || ctx.view(), st = v.steps[n - 1], k = Object.keys(STEPFILES[n] || {}).length;
      return '<b>Step ' + n + ', ' + esc(st.short) + '</b><span>' + (k ? 'The run log names ' + k + (k === 1 ? ' file' : ' files') + ' for this step' : 'The run log names no file for this step') + '. ' + esc(st.note.replace(/\.$/, '')) + '.</span>';
    }
    function paintTrace() {
      var n = hoverStep || pinStep, set = n ? (STEPFILES[n] || {}) : null;
      plot.classList.toggle('has-trace', !!n && !!Object.keys(set).length);
      FILES.forEach(function (f) { TW[f.path].classList.toggle('is-trace', !!(set && set[f.path])); });
      lgw.classList.toggle('is-tracing', !!n); if (n) trc.innerHTML = traceText(n);
    }

    /* ---------- header, banner, tools, legend, run row ---------- */
    function skChip(s) {
      var c = SK[s.id];
      return '<button type="button" class="rf-skill c13-sk ' + (s.applied ? 'is-applied' : 'is-available' + (s.queued ? ' is-queued' : '')) + '" data-rf="skill" data-act="skill-info" data-skill="' + esc(s.id) + '" title="' + esc(s.name + (s.applied ? ' (applied)' : ' (available)')) + '"' +
        (s.applied && c ? ' style="--sk:' + c.c + ';--skfg:' + c.fg + '"' : '') + '><span class="rf-skill-mono">' + esc(s.mono) + '</span><span class="rf-skill-name"><span class="c13-sf">' + esc(s.name) + '</span><span class="c13-ss">' + esc(SKSHORT[s.id] || s.name) + '</span></span></button>';
    }
    function renderHead(v) {
      var r = v.run, cap = { running: 'elapsed, still counting', interrupted: 'stopped here', ready: 'run time, final' }[v.scenario];
      head.innerHTML = '<div class="c13-h1"><div class="c13-brand"><b>' + esc(v.project.name) + '</b><span>Run ' + esc(r.num) + ': ' + esc(r.title) + '</span></div>' +
        '<div class="c13-read">' + ui.statusChip(v) + '<span class="c13-step" data-rf="step" title="' + esc('Last recorded ' + r.lastRecorded.at + ': ' + r.lastRecorded.text) + '">Step ' + r.stepNo + ' of ' + r.stepsTotal + ' · ' + esc(r.step.short) + (v.scenario === 'interrupted' ? ' (stopped)' : '') + '</span>' +
        '<span class="c13-clk"><b data-rf="elapsed">' + esc(r.elapsedText) + '</b><small>' + cap + '</small></span></div>' + ui.modelChip(v) + '</div>' +
        '<div class="c13-h2"><span class="c13-lab">Applied</span>' + v.skills.filter(function (s) { return s.applied; }).map(skChip).join('') + '<span class="c13-div"></span><span class="c13-lab">Available</span>' + v.skills.filter(function (s) { return !s.applied; }).map(skChip).join('') + '</div>' +
        '<div class="c13-rail t-' + v.tone + '"><i style="width:' + Math.round(r.progress * 100) + '%"></i></div>';
    }
    function renderBanner(v) {
      var d = v.decision, kind = d.answered ? 'done' : d.priority, more = v.pendingCount - (d.pending ? 1 : 0), n = flaggedOf(v, d.id).length;
      banner.className = 'c13-banner is-' + kind;
      banner.setAttribute('aria-label', (d.answered ? 'Answered. ' : 'Needs you. ') + d.question + ' Open the decision.');
      banner.innerHTML = '<span class="c13-bflag">' + flagSvg(false, false) + '</span>' + '<b class="c13-bl">' + (d.answered ? 'You answered' : (d.priority === 'now' ? 'Needs you now' : 'Needs you soon')) + '</b><span class="c13-bq">' + esc(d.question) + '</span>' +
        '<span class="c13-bt">' + (d.answered ? esc(d.answeredOption.label) : (d.blocking ? 'Blocking' : 'Not blocking')) + '</span>' +
        '<span class="c13-bg" title="Flags on the map mark the files this decision concerns: a full flag on the main one, small pins on the others">' + (n ? 'Flagged on ' + n + (n === 1 ? ' file' : ' files') : 'Open') + (more > 0 ? ', ' + more + ' more waiting' : '') + icon('chevron-right', 14) + '</span>';
    }
    function pressed(b) { return ' aria-pressed="' + (b ? 'true' : 'false') + '"'; }
    function renderTools(v) {
      var c = v.evidence.checks.candidate, ev = c.status === 'pass' ? c.passed + ' of ' + c.total + ' pass' : (c.status === 'not_run' ? 'checks never finished' : 'checks not run yet');
      tools.innerHTML = '<span class="c13-seg" role="group" aria-label="Colour by"><span class="c13-segl">Colour by</span>' + [['state', 'State'], ['skill', 'Skill'], ['run', 'Run']].map(function (m) { return '<button type="button" data-c13="mode" data-v="' + m[0] + '"' + pressed(mode === m[0]) + ' title="Colour by ' + m[1].toLowerCase() + ' (' + ({ state: 1, skill: 2, run: 3 }[m[0]]) + ')">' + m[1] + '</button>'; }).join('') + '</span>' +
        '<span role="group" aria-label="Filter files" style="display:inline-flex;gap:6px">' + [['changed', 'Changed only'], ['tests', 'Tests'], ['docs', 'Docs']].map(function (f) { return '<button type="button" class="c13-fc" data-c13="filter" data-v="' + f[0] + '"' + pressed(filt[f[0]]) + '>' + (filt[f[0]] ? icon('check', 13) : '') + f[1] + '</button>'; }).join('') + '</span>' +
        '<button type="button" class="c13-evb" data-rf-open="evidence" data-c13="evidence"' + pressed(sel.kind === 'evidence') + ' title="Evidence (e)">' + ui.dot(v.evidence.verdict.tone) + 'Evidence <small>' + esc(ev) + '</small></button>';
    }
    function renderLegend(v) {
      var h = '';
      function sw(c, cls, label, title) { return '<span class="c13-lg" title="' + esc(title || label) + '"><i class="' + (cls || '') + '" style="--lc:' + c + '"></i>' + esc(label) + '</span>'; }
      if (mode === 'skill') {
        h = v.skills.filter(function (s) { return s.applied && SK[s.id]; }).map(function (s) {
          var n = FILES.filter(function (f) { return fileHasSkill(DM[f.path], s.id); }).length;
          return '<button type="button" class="c13-lg" data-c13="skf" data-v="' + s.id + '"' + pressed(skillF === s.id) + ' title="' + esc(s.name + ': shaped ' + n + ' files. Click to light up its tiles and hunks. Tile colour is the skill behind most of a file\'s hunks.') + '"><i style="--lc:' + SK[s.id].c + '"></i>' + esc(SKSHORT[s.id]) + ' <em>' + n + '</em></button>';
        }).join('') + '<span class="c13-lg" title="Not shaped by a skill: unchanged files, or files not written yet"><i style="--lc:#44555f"></i><span class="c13-ll">Not shaped</span><span class="c13-ls">None</span></span>';
      } else if (mode === 'run') {
        h = sw('#1f7a73', '', 'Run #42: edited or new') + sw('#36474f', 'is-plan', 'Run #42: planned') + sw('#d4a63f', '', 'Run #41: half done') + sw('#44555f', '', 'No run') + '<span class="c13-lg-sp">Area = lines of code</span>';
      } else {
        h = sw('#1f7a73', '', 'Edited') + sw('#3a8346', 'is-new', 'New file') + sw('#36474f', 'is-plan', 'Planned', 'Planned, not written yet') + sw('#44555f', 'is-stripe', 'Run #41', 'Touched by the older run #41') + sw('#44555f', '', 'Untouched') + '<span class="c13-lg-sp">Area = lines of code</span>';
      }
      var keys = '';
      if (v.scenario === 'ready') keys += '<span class="c13-lg" title="The test file named for this file passes. Matched by file name (booking/x.py with tests/test_x.py), not measured coverage."><span class="c13-ok">' + icon('check', 11) + '</span><span class="c13-ll">Matching test file passes</span><span class="c13-ls">Test passes</span></span>';
      legend.innerHTML = '<div class="c13-lga">' + h + '</div><div class="c13-lgb">' + keys + '</div>';
    }
    function renderRunRow(v) {
      var r = v.run;
      runrow.innerHTML = '<div class="c13-rl"><b><span class="c13-rw">Run </span>' + esc(r.num) + '</b><span>seven steps</span></div><div class="c13-steps" role="group" aria-label="Run steps. Hover, focus or click a step to ring the files its run log lines name. The log does not name every file a step touched.">' +
        v.steps.map(function (s) { var k = Object.keys(STEPFILES[s.n] || {}).length; return '<button type="button" class="c13-st s-' + s.state + '" data-c13="step" data-n="' + s.n + '"' + pressed(pinStep === s.n) + ' title="' + esc(s.label + ': ' + s.note + '. ' + (k ? 'The run log names ' + k + (k === 1 ? ' file' : ' files') + ' for this step.' : 'The run log names no file for this step.')) + '"><small>' + icon({ done: 'check', current: 'play', stopped: 'stop', pending: 'dashed', notreached: 'dashed' }[s.state], 11) + s.n + '</small><span>' + esc(s.short) + '</span></button>'; }).join('') + '</div>' +
        '<button type="button" class="c13-old" data-c13="older"' + pressed(showOlder) + ' title="Overlay the files touched by older run #41 on the map"><span class="c13-sw"></span><span>Run ' + esc(v.older.num) + '<small>stopped ' + esc(v.older.stoppedAgo) + ', step ' + v.older.stepNo + '</small></span></button>';
    }

    /* ---------- inspector ---------- */
    function sec(title, body, extra) { return '<section class="c13-sec"><h3>' + title + (extra ? '<small>' + extra + '</small>' : '') + '</h3>' + body + '</section>'; }
    /* two-line rows: the check name, then main and candidate in two fixed columns */
    function testRows(tests, ev) {
      return '<div class="c13-tests"' + (ev ? ' data-rf="tests"' : '') + '>' + tests.map(function (t) {
        var b = t.base === 'na' ? 'did not exist' : (CAND[t.base] || t.base);
        return '<div class="c13-tr' + (t.proof ? ' is-proof' : '') + '"><div class="c13-tr-n"><code>' + esc(t.name) + '</code>' + (t.isNew ? '<span class="rf-tag">new</span>' : '') + (t.proof ? '<span class="c13-pf">proof of fix</span>' : '') + '</div>' +
          '<div class="c13-tr-v s-' + esc(t.base) + '"' + (t.baseMessage ? ' title="' + esc(t.baseMessage) + '"' : '') + '><small>main</small>' + esc(b) + '</div><div class="c13-tr-v s-' + esc(t.candidate) + '"><small>candidate</small>' + esc(CAND[t.candidate] || t.candidate) + '</div></div>';
      }).join('') + '</div>';
    }
    function noteMatch(n, f) {
      var s = n.source + ' ' + n.text;
      return s.indexOf(f.path) >= 0 || (f.dir === 'booking' && new RegExp('(^|[\\s,(])' + f.name.replace(/\./g, '\\.') + '(?![\\w])').test(s));
    }
    function fileView(v) {
      var f = BY[sel.path], fm = FM[f.path], d = DM[f.path], st = stOf(fm), r = v.run, writing = writingPath(v) === f.path;
      var steps = []; Object.keys(STEPFILES).forEach(function (n) { if (STEPFILES[n][f.path]) steps.push(n); });
      var col = colourOf(st, d, v), swatch = { teal: '#1f7a73', green: '#3a8346', plan: '#4fbeb2', stripe: '#d4a63f', ochre: '#d4a63f', slate: '#6d808a' }[col] || (SK[col.replace('sk-', '')] || {}).c;
      var label = { mod: 'Edited by run ' + r.num, 'new': 'New file in run ' + r.num, plan: 'Planned, not written yet', old: 'Half-edited by run ' + v.older.num, same: 'Not touched by any run' }[st];
      var h = '<header class="c13-fh" style="--fc:' + swatch + '"><span class="c13-fbar"></span><div class="c13-fdir">' + esc(f.dir ? f.dir + '/' : 'repository root') + '</div><h2 class="c13-fn">' + esc(f.name) + '</h2>' +
        '<div class="c13-badges"><span class="c13-pill ' + ({ mod: 'teal', 'new': 'green', old: 'ochre' }[st] || 'plain') + '">' + esc(label) + '</span>' + (f.loc ? '<span class="c13-pill">' + f.loc + ' lines</span>' : '') +
        (d ? '<span class="c13-pill mono">+' + fm.add + ' ' + MINUS + fm.del + '</span>' : '') + (d && !d.complete ? '<span class="c13-pill ochre">unfinished</span>' : '') + '</div></header>';
      /* who touched it */
      var who = '';
      if (st === 'mod' || st === 'new') {
        who = '<div class="c13-who"><span class="c13-wb">' + esc(r.num) + '</span><div><b>Run ' + esc(r.num) + '</b> ' + (writing ? 'is writing this file now.' : (d && !d.complete ? 'has written part of this file so far.' : (st === 'new' ? 'created this file.' : 'edited this file.'))) +
          ' <span class="muted">Written by ' + esc(r.model.name) + (steps.length ? '. Named in the run log at step' + (steps.length > 1 ? 's ' : ' ') + steps.join(' and ') : '') + '.</span>' + (v.scenario === 'interrupted' ? '<p class="muted" style="margin-top:4px">Unverified: the run stopped before its checks finished.</p>' : '') + '</div></div>';
      } else if (st === 'plan') {
        who = '<div class="c13-who"><span class="c13-wb none">' + esc(r.num) + '</span><div><b>Planned by run ' + esc(r.num) + '.</b> <span class="muted">The plan (step 2) names this file' + (f.dir === 'tests' || f.kind === 'doc' ? '' : '') + ', and step 4 has not reached it yet. Nothing to diff.</span></div></div>';
      } else if (st === 'old') {
        who = '<div class="c13-who"><span class="c13-wb ochre">' + esc(v.older.num) + '</span><div><b>Run ' + esc(v.older.num) + '</b> ' + esc(v.older.title) + '. <span class="muted">Stopped ' + esc(v.older.stoppedAgo) + ' at step ' + v.older.stepNo + ' with ' + esc(v.older.model.name) + '. ' + esc(v.older.cause) + ' Run ' + esc(r.num) + ' does not touch this file.</span></div></div>';
      } else who = '<div class="c13-who"><span class="c13-wb none">–</span><div><b>No run has touched this file.</b> <span class="muted">It is part of main at ' + esc(v.project.baseCommit) + '.</span></div></div>';
      h += sec('Who touched it', who);
      /* skills */
      if (d) {
        var w = skillWeights(d), counts = {}; d.hunks.forEach(function (hk) { hk.skills.forEach(function (id) { counts[id] = (counts[id] || 0) + 1; }); });
        h += sec('Skills behind it', '<div class="c13-chips">' + v.skills.filter(function (s) { return counts[s.id]; }).map(function (s) {
          return '<span style="display:inline-flex;align-items:center;gap:4px">' + ui.skillChip(s) + '<span class="c13-n">' + counts[s.id] + (counts[s.id] === 1 ? ' hunk' : ' hunks') + '</span></span>'; }).join('') + '</div>' + (skillF ? '<p class="muted" style="margin-top:8px">Lit: hunks shaped by ' + esc(sname(v, skillF)) + '.</p>' : ''), 'click one for what it contributes');
        h += sec('Diff', ui.diff(d, { why: true, view: v, highlight: skillF }) + (d.complete ? '' : '<p class="muted">Run ' + esc(r.num) + ' is still writing this file.</p>'), (d.hunks.length) + (d.hunks.length === 1 ? ' hunk' : ' hunks'));
      } else if (st === 'plan') h += sec('Diff', '<div class="c13-empty">Planned, not written yet. The diff will appear here when step 4 reaches this file.</div>');
      else if (st === 'old') {
        var o = v.older.diff, lines = o.lines.map(function (l) { var k = l[0] === '+' ? 'add' : (l[0] === '-' ? 'del' : 'ctx'); return '<div class="rf-dl ' + k + '"><i></i><b>' + (l[0] === ' ' ? '' : l[0]) + '</b><code>' + esc(l[1]) + '</code></div>'; }).join('');
        h += sec('Half a change', '<div class="rf-diff"><div class="rf-diff-head"><span class="rf-diff-status">Edited</span><code>' + esc(o.path) + '</code><span class="rf-diff-stat"><b class="a">+' + o.add + '</b> <b class="d">' + MINUS + o.del + '</b></span><span class="rf-diff-partial">unfinished</span></div><div class="rf-hunk"><div class="rf-hunk-head">on branch ' + esc(v.older.branch) + '</div>' + lines + '<div class="rf-hunk-why"><span>' + esc(v.older.evidence) + '</span></div></div></div>');
      } else h += sec('Diff', '<div class="c13-empty">Nothing changed here. ' + (Object.keys(DM).length ? 'Click a coloured tile to read a diff.' : 'No file has a diff yet.') + '</div>');
      /* notes */
      var notes = v.notes.filter(function (n) { return noteMatch(n, f); });
      if (fm.note || notes.length) h += sec('Notes about this file', (fm.note ? '<div class="c13-note"><span class="c13-kind">repository</span>' + esc(fm.note) + '</div>' : '') + notes.map(function (n) { return '<div class="c13-note"><span class="c13-kind ' + n.kind + '">' + n.kind + '</span>' + esc(n.text) + '<p>' + esc(n.source) + '</p></div>'; }).join(''));
      else h += sec('Notes about this file', '<p class="muted">No project note mentions this file.</p>');
      /* checks */
      var cov = coverFor(v, f.path), tf = /^tests\//.test(f.path) ? f.path : (f.dir === 'booking' ? 'tests/test_' + f.name : '');
      h += sec(tf ? 'Tests in ' + esc(tf) : 'Tests matched by file name', cov.length ? testRows(cov) + '<p class="muted" style="margin:8px 0 0">Matched by file name, not measured coverage. Test coverage: ' + ui.unavailable('No coverage tool is configured for this project.') + '</p><div style="margin-top:10px"><button type="button" class="c13-btn ghost" data-c13="evidence">' + icon('evidence', 14) + ' Open evidence</button></div>' :
        '<p class="muted">' + (f.kind === 'doc' ? 'No check reads documentation.' : 'No test file in this run is named for it.') + ' Matching is by file name only. Test coverage: ' + ui.unavailable('No coverage tool is configured for this project.') + '</p>', cov.length ? cov.length + (cov.length === 1 ? ' test' : ' tests') : '');
      return h;
    }
    function decCard(v, d) {
      var fl = flaggedOf(v, d.id), tag = d.answered ? '<span class="c13-tag done">Answered</span>' : '<span class="c13-tag ' + d.priority + '">' + (d.blocking ? 'Blocking' : 'Not blocking') + '</span>';
      var h = '<div data-rf="decision-full">' + tag + ' <span class="muted">' + esc(d.due) + '</span><h2 class="c13-dq">' + esc(d.question) + '</h2><p class="muted">' + esc(d.why) + '</p>';
      h += '<p style="margin-top:10px"><b>Flagged on</b></p>' + (fl.length ? '<div class="c13-chips">' + fl.map(function (p) { return '<button type="button" class="rf-skill c13-fchip" data-c13="file" data-path="' + esc(p) + '" style="padding:3px 10px"><span class="rf-skill-name">' + esc(BY[p].name) + '</span></button>'; }).join('') + '</div>' : '<p class="muted">No file. This one is about the project notes, so it has no flag on the map.</p>');
      return h + ui.checklist(d) + ui.options(d) + '</div>';
    }
    function decView(v) {
      var d = v.decisions.filter(function (x) { return x.id === sel.id; })[0] || v.decision; sel.id = d.id; lastDec = d.id;
      var h = decCard(v, d), others = v.decisions.filter(function (x) { return x.id !== d.id; });
      h += sec('Also in the queue', others.map(function (x) {
        var fl = flaggedOf(v, x.id);
        return '<button type="button" class="c13-q" data-c13="dec" data-id="' + esc(x.id) + '"><span class="c13-tag ' + (x.answered ? 'done' : x.priority) + '">' + (x.answered ? 'Answered' : (x.priority === 'now' ? 'Now' : (x.priority === 'soon' ? 'Soon' : 'Later'))) + '</span><div><b>' + esc(x.question) + '</b><span>' + (fl.length ? 'Flagged on ' + esc(fl.map(function (p) { return BY[p].name; }).join(', ')) : 'Not tied to a file') + '</span></div></button>'; }).join(''));
      return h;
    }
    function cardVal(label) { return String(label).replace(/ on (main|the candidate)$/, ''); }
    function evView(v) {
      var e = v.evidence, c = e.checks, h = '<div class="c13-ev"><div data-rf="evidence-view"><div class="c13-verdict t-' + e.verdict.tone + '">' + icon(e.verdict.tone === 'ok' ? 'check' : (e.verdict.tone === 'stop' ? 'alert' : 'clock'), 16) + '<span>' + esc(e.verdict.text) + '</span></div>';
      h += sec('Checks', '<div class="c13-cmp"><div class="is-' + c.base.status + '"><span>On main</span><b>' + esc(cardVal(c.base.label)) + '</b></div><div class="is-' + c.candidate.status + '"><span>On the candidate</span><b>' + esc(cardVal(c.candidate.label)) + '</b></div></div><div style="margin-top:8px">' + testRows(e.tests, true) + '</div><p class="muted" style="margin-top:6px">Showing the 8 checks that matter for this change. ' + c.candidate.total + ' run in full. Test coverage: ' + ui.unavailable('No coverage tool is configured for this project.') + '</p><p class="muted" style="margin-top:6px">The ticks on the map and the tests listed per file match a source file to the test file with its name (booking/x.py with tests/test_x.py). That is a naming convention, not measured coverage.</p>') + '</div>';
      h += sec('Proof of fix', '<p><code>' + esc(e.proof.test) + '</code></p><div class="c13-ba"><div class="bad"><b>On main: fails</b>' + esc(e.proof.before.detail) + '</div>' + (e.proof.after.recorded ? '<div class="good"><b>On the candidate: passes</b>' + esc(e.proof.after.detail) + '</div>' : '<div class="na"><b>On the candidate: not recorded</b>' + esc(e.proof.after.detail) + '</div>') + '</div>', esc(e.proof.statusLabel));
      h += sec('Independent review', '<p>' + (e.review.caveat ? esc(e.review.caveat) : 'Review has not started. ' + esc(e.review.reviewer) + ' reviews after the checks pass.') + '</p>', esc(e.review.statusLabel));
      h += sec('Changed files', v.diff.files.map(function (d) { return '<button type="button" class="c13-frow" data-c13="file" data-path="' + esc(d.path) + '"><code>' + esc(d.path) + '</code>' + (d.complete ? '' : '<span class="rf-diff-partial">unfinished</span>') + '<span class="a">+' + d.add + '</span><span class="d">' + MINUS + d.del + '</span></button>'; }).join('') +
        (v.diff.planned.length ? '<div class="c13-empty" style="margin-top:8px">Planned, not written yet: ' + v.diff.planned.map(function (p) { return '<code>' + esc(p.path) + '</code>'; }).join(', ') + '</div>' : '') + '<p class="muted" style="margin-top:6px">' + esc(v.diff.note) + '</p>', v.diff.totals.files + ' of 6');
      var b = e.behavior;
      h += sec('What a traveler sees', '<p class="muted">' + esc(b.request) + '</p><div class="c13-ba"><div class="bad"><b>' + esc(b.before.label) + ': ' + esc(b.before.headline) + '</b>' + b.before.lines.map(esc).join('<br>') + '</div>' +
        (b.after ? '<div class="good"><b>' + esc(b.after.label) + ': ' + esc(b.after.headline) + '</b>' + b.after.lines.map(esc).join('<br>') + '</div>' : '<div class="na"><b>On the candidate</b>Not recorded. ' + esc(b.afterNote) + '</div>') + '</div>');
      h += sec('Safety and scope', '<p>' + esc(e.safety.label) + '</p><p>' + esc(e.scope.label) + '</p>');
      return h + '</div>';
    }
    function runView(v) {
      var r = v.run, o = v.older, evs = r.events.slice(-8).reverse();
      var h = '<p class="c13-lead">' + esc(r.sentence) + '</p><p class="muted">' + esc(r.title) + ', started ' + esc(r.startedAt) + ' on <code>' + esc(r.branch) + '</code> with ' + esc(r.model.name) + '. Reviewer: ' + esc(r.reviewer.name) + '.</p>' + (r.cause ? '<p>' + esc(r.cause) + '</p>' : '');
      h += '<p class="muted">Last recorded at ' + esc(r.lastRecorded.at) + ': ' + esc(r.lastRecorded.text) + '</p>';
      h += sec('Steps', '<ol class="rf-steps">' + v.steps.map(function (s) { return '<li class="s-' + s.state + (pinStep === s.n ? ' is-pin' : '') + '"><span class="rf-step-n">' + s.n + '</span><span class="rf-step-l">' + esc(s.label) + '</span><span class="rf-step-note">' + esc(s.note) + '</span></li>'; }).join('') + '</ol>', pinStep ? 'step ' + pinStep + ' pinned: map rings the files its log lines name' : 'click a step tile to ring the files its log lines name');
      h += sec('Recorded events', '<ul class="c13-log">' + evs.map(function (e) { return '<li><time>' + esc(e.at) + '</time><span>' + esc(e.text) + '</span></li>'; }).join('') + '</ul>', 'latest ' + evs.length + ' of ' + r.events.length);
      h += sec('Numbers', ui.metrics(v));
      h += sec('Older run ' + esc(o.num), '<div class="c13-who"><span class="c13-wb ochre">' + esc(o.num) + '</span><div><b>' + esc(o.title) + '</b><p class="muted">' + esc(o.statusLabel) + ' ' + esc(o.stoppedAgo) + ' at step ' + o.stepNo + ' of 7, ' + esc(o.elapsedText) + ' elapsed, ' + esc(o.model.name) + '.</p><p>' + esc(o.cause) + '</p><p class="muted">Last recorded: ' + esc(o.lastRecorded) + '</p>' +
        '<button type="button" class="c13-btn ghost" data-c13="file" data-path="booking/fares.py">' + icon('file', 14) + ' Show fares.py on the map</button></div></div>');
      return h;
    }
    function projView(v) {
      var b = v.brief, p = v.project, groups = [['fact', 'Facts'], ['hypothesis', 'Hypotheses, not verified'], ['rejected', 'Rejected approaches'], ['preference', 'Preferences'], ['issue', 'Known issues']];
      var h = '<p class="c13-lead">' + esc(b.request) + '</p><p><b>Goal.</b> ' + esc(b.goal) + '</p><p class="muted">' + esc(p.name) + ': ' + esc(p.tagline) + '. ' + esc(p.language) + ', base <code>main ' + esc(p.baseCommit) + '</code> "' + esc(p.baseSubject) + '", ' + p.baseChecks + ' checks pass on main (<code>' + esc(p.checkCommand) + '</code>).</p>';
      h += sec('Constraints', '<ul class="c13-ul">' + b.constraints.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul>');
      h += sec('Definition of done', '<ul class="c13-ul">' + b.done.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul>');
      h += sec('Project notes', groups.map(function (g) {
        var ns = v.notes.filter(function (n) { return n.kind === g[0]; });
        return ns.length ? '<p style="margin:8px 0 4px"><b>' + g[1] + '</b></p>' + ns.map(function (n) { return '<div class="c13-note">' + esc(n.text) + '<p>' + esc(n.source) + '</p></div>'; }).join('') : '';
      }).join(''));
      return h;
    }
    function renderTabs(v) {
      var prev = hist.length ? hist[hist.length - 1] : null;
      tabs.innerHTML = '<button type="button" class="c13-back" data-c13="back"' + (prev ? '' : ' disabled') + ' aria-label="' + (prev ? 'Back to ' + esc(labelOf(prev, v)) : 'Nothing to go back to') + '" title="Back (Esc)">' + icon('chevron-left', 16) + '</button>' +
        [['file', 'File'], ['decision', 'Decision'], ['evidence', 'Evidence'], ['run', 'Run'], ['project', 'Project']].map(function (t) {
          return '<button type="button" role="tab" class="c13-tab" data-c13="tab" data-v="' + t[0] + '" aria-selected="' + (sel.kind === t[0]) + '">' + t[1] + (t[0] === 'decision' && v.pendingCount ? '<b>' + v.pendingCount + '</b>' : '') + '</button>'; }).join('');
    }
    function renderIns(v) {
      if (sel.kind === 'decision' && !v.decisions.some(function (x) { return x.id === sel.id; })) sel.id = v.decision.id;
      var key = sel.kind + ':' + (sel.path || sel.id || ''), changed = key !== lastKey, st = ib.scrollTop;
      ib.innerHTML = { file: fileView, decision: decView, evidence: evView, run: runView, project: projView }[sel.kind](v);
      if (changed) { ib.scrollTop = 0; ib.classList.remove('c13-in'); void ib.offsetWidth; ib.classList.add('c13-in'); } else ib.scrollTop = st;
      lastKey = key;
    }
    function renderChat(v, stick) {
      var about = sel.kind === 'file' ? BY[sel.path].name : { decision: 'this decision', evidence: 'the evidence', run: 'run ' + v.run.num, project: 'the project' }[sel.kind];
      chatBar.innerHTML = icon('chat', 16) + 'Ask about ' + esc(about) + '<small>' + v.chat.messages.length + ' messages</small>' + icon('chevron-up', 14, 'up');
      chatBar.setAttribute('aria-expanded', chatOpen ? 'true' : 'false');
      chatCtx.textContent = 'Anchored to ' + (sel.kind === 'file' ? sel.path : about) + '. Replies are simulated; nothing is sent to a model.';
      chatInput.setAttribute('placeholder', 'Ask about ' + about);
      var keep = chatThread.scrollTop, n = v.chat.messages.length, grew = n !== chatN; chatN = n;
      chatThread.innerHTML = ui.chatThread(v);
      if (grew || stick || chatStick) chatThread.scrollTop = chatThread.scrollHeight; else chatThread.scrollTop = keep;
    }
    chatThread.addEventListener('scroll', function () { if (chatThread.clientHeight > 20) chatStick = chatThread.scrollHeight - chatThread.scrollTop - chatThread.clientHeight < 24; });

    /* ---------- keyboard focus survives re-renders ---------- */
    var FOCUS_AREAS = ['.c13-head', '.c13-tools', '.c13-legend', '.c13-runrow', '.c13-tabs', '.c13-ib'];
    var SIGATTR = ['data-c13', 'data-v', 'data-n', 'data-path', 'data-dec', 'data-id', 'data-act', 'data-skill', 'data-option', 'data-decision', 'data-model', 'data-rf', 'data-rf-open'];
    function sigOf(ae) {
      if (!ae || ctx.static) return null;
      for (var i = 0; i < FOCUS_AREAS.length; i++) {
        var host = q(FOCUS_AREAS[i]); if (!host || host === ae || !host.contains(ae)) continue;
        var sel = ae.tagName.toLowerCase();
        SIGATTR.forEach(function (a) { var val = ae.getAttribute(a); if (val !== null) sel += '[' + a + '="' + val.replace(/(["\\])/g, '\\$1') + '"]'; });
        return { area: FOCUS_AREAS[i], sel: sel, idx: Array.prototype.indexOf.call(host.querySelectorAll(sel), ae) };
      }
      return null;
    }
    function focusSig() { return sigOf(root.getRootNode().activeElement); }
    function restoreFocus(sig) {
      if (!sig) return;
      var host = q(sig.area), list = host ? host.querySelectorAll(sig.sel) : [], el = list[sig.idx] || list[0];
      if (el && el.disabled) el = q('.c13-tab[aria-selected="true"]');   // the Back chevron went dead: land on the current tab
      if (!el && sig.area === '.c13-ib') el = ib;                          // the control is gone (it opened another view): land on the new view
      if (el) el.focus({ preventScroll: true }); else ctx.focus();
    }

    /* ---------- selection and navigation ---------- */
    function sameSel(a, b) { return a.kind === b.kind && (a.path || a.id || '') === (b.path || b.id || ''); }
    function select(next) {
      if (sameSel(sel, next)) { render(); return; }
      hist.push(sel); if (hist.length > 30) hist.shift();
      if (next.kind !== 'run') pinStep = 0;
      sel = next; if (sel.kind === 'file') lastFile = sel.path; if (sel.kind === 'decision') lastDec = sel.id;
      render();
    }
    function back() {
      if (!hist.length) return false;
      var inPlot = !ctx.static && plot.contains(root.getRootNode().activeElement);
      sel = hist.pop(); if (sel.kind !== 'run') pinStep = 0; if (sel.kind === 'file') lastFile = sel.path; render();
      if (inPlot && sel.kind === 'file' && LAY.tiles[sel.path]) TW[sel.path].firstChild.focus({ preventScroll: true });   // the focus ring follows the selection back
      return true;
    }
    function tabTo(k) {
      var v = ctx.view();
      select(k === 'file' ? { kind: 'file', path: lastFile } : k === 'decision' ? { kind: 'decision', id: lastDec || v.decision.id } : { kind: k });
    }
    function neighbour(dir) {
      var cur = LAY.tiles[lastFile], best = '', bs = 1e9;
      if (!cur) return LAY.tiles['booking/rebook.py'] ? 'booking/rebook.py' : Object.keys(LAY.tiles)[0];
      var cr = cur.x + cur.w, cb = cur.y + cur.h;
      Object.keys(LAY.tiles).forEach(function (p) {
        if (p === lastFile) return;
        var t = LAY.tiles[p], tr = t.x + t.w, tb = t.y + t.h, gap, sep, off;
        if (dir === 'ArrowRight' || dir === 'ArrowLeft') {
          if (dir === 'ArrowRight' ? t.x < cr - 4 : tr > cur.x + 4) return;
          gap = dir === 'ArrowRight' ? t.x - cr : cur.x - tr; sep = Math.max(0, t.y - cb, cur.y - tb); off = Math.abs(t.y + t.h / 2 - cur.y - cur.h / 2);
        } else {
          if (dir === 'ArrowDown' ? t.y < cb - 4 : tb > cur.y + 4) return;
          gap = dir === 'ArrowDown' ? t.y - cb : cur.y - tb; sep = Math.max(0, t.x - cr, cur.x - tr); off = Math.abs(t.x + t.w / 2 - cur.x - cur.w / 2);
        }
        var sc = gap + 2.5 * sep + 0.25 * off; if (sc < bs) { bs = sc; best = p; }
      });
      return best;
    }
    function render() {
      var v = curView = ctx.view(), sig = focusSig();
      if (skillF && mode !== 'skill') skillF = '';
      paintMap(v); renderHead(v); renderBanner(v); renderTools(v); renderLegend(v); renderRunRow(v); renderTabs(v); renderIns(v); renderChat(v);
      restoreFocus(sig);
    }

    root.addEventListener('click', function (e) {
      var pa = e.target.closest ? e.target.closest('[data-act="skill-info"], [data-act="model-info"]') : null; if (pa) popAnchor = sigOf(pa);
      if (!ctx.static) ctx.after(0, function () { if (!root.getRootNode().activeElement) ctx.focus(); });   // backstop: a click must never leave the keyboard shortcuts without a home
      if (e.target.closest && e.target.closest('[data-act]')) return;   // kernel actions (skills, model, answers, chat) are handled by the kernel
      var t = e.target.closest ? e.target.closest('[data-c13]') : null; if (!t) return;
      var k = t.getAttribute('data-c13'), v = ctx.view();
      if (k === 'tile') select({ kind: 'file', path: t.getAttribute('data-path') });
      else if (k === 'file') { var p = t.getAttribute('data-path'); if (BY[p] && !LAY.tiles[p]) { filt = { changed: false, tests: false, docs: false }; } select({ kind: 'file', path: p }); applyLayout(true); }
      else if (k === 'flag') select({ kind: 'decision', id: t.getAttribute('data-dec') });
      else if (k === 'banner') select({ kind: 'decision', id: v.decision.id });
      else if (k === 'dec') select({ kind: 'decision', id: t.getAttribute('data-id') });
      else if (k === 'evidence') select({ kind: 'evidence' });
      else if (k === 'tab') tabTo(t.getAttribute('data-v'));
      else if (k === 'back') back();
      else if (k === 'mode') { mode = t.getAttribute('data-v'); if (mode !== 'skill') skillF = ''; render(); }
      else if (k === 'filter') { var fv = t.getAttribute('data-v'); filt[fv] = !filt[fv]; render(); }
      else if (k === 'skf') { var sv = t.getAttribute('data-v'); skillF = skillF === sv ? '' : sv; render(); }
      else if (k === 'older') { showOlder = !showOlder; render(); }
      else if (k === 'step') { var n = parseInt(t.getAttribute('data-n'), 10); pinStep = pinStep === n ? 0 : n; if (pinStep) select({ kind: 'run' }); else render(); }
      else if (k === 'chat') { chatOpen = !chatOpen; chat.setAttribute('data-open', chatOpen ? 'true' : 'false'); renderChat(v, true); if (chatOpen && !ctx.static) ctx.after(320, function () { chatInput.focus({ preventScroll: true }); }); }
    });
    function stepHover(e, on) { var t = e.target.closest ? e.target.closest('[data-c13="step"]') : null; if (!t) return; hoverStep = on ? parseInt(t.getAttribute('data-n'), 10) : 0; paintTrace(); }
    runrow.addEventListener('mouseover', function (e) { stepHover(e, true); }); runrow.addEventListener('mouseout', function (e) { stepHover(e, false); });
    runrow.addEventListener('focusin', function (e) { stepHover(e, true); }); runrow.addEventListener('focusout', function (e) { stepHover(e, false); });

    ctx.onKey(function (e) {
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      var typing = e.target && /input|textarea/i.test(e.target.tagName);
      if (e.key === 'Escape') { if (chatOpen) { chatOpen = false; chat.setAttribute('data-open', 'false'); renderChat(ctx.view()); if (!ctx.static) ctx.focus(); } else back(); return; }
      if (typing) return;
      var inIns = e.target && e.target.closest && (e.target.closest('.c13-ins') || e.target.closest('.c13-seam'));
      if (/^Arrow/.test(e.key) && !inIns) {
        var nx = neighbour(e.key); if (!nx) return; e.preventDefault(); select({ kind: 'file', path: nx });
        if (!ctx.static && e.target && e.target.closest && e.target.closest('.c13-plot')) { var b = TW[nx].firstChild; if (b) b.focus({ preventScroll: true }); }
        return;
      }
      var m = { '1': 'state', '2': 'skill', '3': 'run' }[e.key];
      if (m) { mode = m; if (m !== 'skill') skillF = ''; render(); return; }
      var k = { e: 'evidence', d: 'decision', r: 'run', p: 'project', f: 'file' }[e.key];
      if (k) tabTo(k); else if (e.key === 'c') { chatBar.click(); }
    });

    /* seam: drag to give the inspector more room */
    function setW(w) { var max = Math.max(380, Math.min(720, ctx.size().w - 560)); inspW = Math.max(340, Math.min(max, w)); bodyEl.style.setProperty('--c13-iw', inspW + 'px'); }
    var w0 = 0;
    ctx.drag(seam, { start: function () { w0 = q('.c13-ins').offsetWidth; plot.classList.add('no-anim'); }, move: function (m) { setW(w0 - m.dx); }, end: function () { plot.classList.remove('no-anim'); } });
    seam.addEventListener('dblclick', function () { inspW = 0; bodyEl.style.removeProperty('--c13-iw'); });
    seam.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') { var cur = q('.c13-ins').offsetWidth; setW(cur + (e.key === 'ArrowLeft' ? 28 : -28)); e.preventDefault(); e.stopPropagation(); }
    });

    /* the kernel closes its popovers without returning focus: hand it back to the control that opened one */
    if (typeof MutationObserver !== 'undefined' && !ctx.static) {
      var mo = new MutationObserver(function (recs) {
        var gone = recs.some(function (r) { return Array.prototype.some.call(r.removedNodes, function (n) { return n.classList && n.classList.contains('rf-pop'); }); });
        if (gone && ctx.doc.activeElement === ctx.doc.body) { if (popAnchor) restoreFocus(popAnchor); else ctx.focus(); }
      });
      mo.observe(ctx.layer, { childList: true }); ctx.onDispose(function () { mo.disconnect(); });
    }

    if (typeof ResizeObserver !== 'undefined') { var ro = new ResizeObserver(function () { bodyEl.classList.toggle('is-tight', plot.clientWidth < 600); applyLayout(false); }); ro.observe(plot); ctx.onDispose(function () { ro.disconnect(); }); }
    ctx.subscribe(function () { render(); });
    applyLayout(false);
  }
});
