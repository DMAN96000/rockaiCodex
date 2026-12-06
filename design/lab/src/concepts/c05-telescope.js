/* c05 Telescope. Family 1, Expandable workspaces.
   Rule: modules open as Miller columns. Each click opens the next column to the right and every column behind it narrows one step
   (wide, row, slim, micro, strip). The newest column takes the remaining room.
   Return: click any narrowed column, the Back button, the breadcrumb, Left, Backspace or Esc. Right or Enter go deeper. */
RF.register({
  id: 'c05', n: 5, family: 'expand', name: 'Telescope',
  oneLine: 'Drill through columns: each click opens the next, and the path behind it telescopes into narrower strips you click to climb back.',
  howItWorks: 'The left column is an index of the seven modules, each showing one live fact. Click a module and its column opens to the right; click an item in it and the next column opens. Every earlier column narrows a step (300px, 200px, 130px, 72px) but stays readable, and the newest column takes the room. Click any narrowed column to collapse everything deeper.',
  tryThis: [
    'Click the Steps card. The index narrows to 204px, Steps opens at 304px and the current step opens beside it. Click another step and watch the path behind it step down again.',
    'Click any row, then use the keys: Right goes deeper, Left or Backspace climbs back, Up and Down move through rows while the next column follows. 1 to 7 jump to a module.',
    'Open Project, then Files, then booking/, then a file: five columns deep with the module index squeezed into a 72px rail. Click the rail, a breadcrumb or Back to climb out.',
    'In Skills, open a skill and click a hunk it shaped. The path jumps across modules to that file in the diff, with the skill highlighted.'
  ],
  bestFor: 'Following one thread from a module down to a single step, hunk or check without losing the way back.',
  tradeoff: 'Deep paths squeeze the early columns, so the facts-at-a-glance index is only whole at the top of the path; only the decision, the models and the skills stay pinned in the frame.',
  visual: 'Blueprint. Prussian-blue paper, pale-cyan linework, corner ticks on every column and one amber signal for the selected path and the decision.',
  accent: '#0e3a5f',
  modules: {
    chat: 'A dashed row at the bottom of the index, closed by default. Click it and the thread opens as a column; Esc closes it.',
    model: 'Index row names the writer and the reviewer, and the footer keeps both at any depth. Opens a column of four models with Use for next run.',
    skills: 'Monogram chips live on the index row and in the footer (applied filled, available outlined). Click one for its description, or open the column.',
    project: 'Index row shows the goal. Opens Brief, Notes and Files, down to a single file and its diff.',
    run: 'Index row shows the step and a progress bar; the clock and status stay in the title block. Opens Steps, Events, Numbers and Older run.',
    evidence: 'Index row states the verdict. Opens Checks, Diff, Proof, Behaviour and Review. Open evidence is also in the run column.',
    decisions: 'Amber index row with the question, plus a needs-you chip in the title block at any depth. Opens the queue, with options on the cards and the evidence each decision needs.'
  },
  css: `
.rf-root { --rf-bg: #0e3a5f; --rf-surface: #0a2f4e; --rf-wash: #0d3a5d; --rf-wash2: #164b73; --rf-fg: #eaf7fc; --rf-muted: #9fc8da; --rf-line: rgba(191, 230, 242, .32);
  --rf-accent: #bfe6f2; --rf-on-accent: #0a2f4e; --rf-focus: #ffffff; --rf-ok: #6fe0a8; --rf-warn: #ffb703; --rf-bad: #ff9a8b; --rf-live: #7cc4ff;
  --rf-add: rgba(79, 214, 151, .2); --rf-del: rgba(255, 128, 112, .24); --rf-warn-bg: rgba(255, 183, 3, .2); --rf-warn-fg: #ffd36b;
  --rf-font: "Avenir Next", Inter, "Segoe UI", "Helvetica Neue", Arial, sans-serif;
  --c05-sig: #ffb703; --c05-cy: #bfe6f2; --c05-dim: #9fc8da; --c05-rule: rgba(191, 230, 242, .3); --c05-faint: rgba(191, 230, 242, .13); --c05-deep: #09294a;
  --c05-mono: ui-monospace, "SF Mono", "JetBrains Mono", Menlo, Consolas, "DejaVu Sans Mono", monospace; }
.c05-app { background: var(--rf-bg); color: var(--rf-fg); }
.c05-app button { cursor: pointer; }
.c05-app .rf-pop { background: #0a2f4e; border-color: rgba(191, 230, 242, .5); }
.c05-app .rf-skill-mono { background: var(--c05-cy); color: #0a2f4e; }
.c05-app .rf-skill.is-available .rf-skill-mono { background: transparent; color: var(--c05-dim); box-shadow: inset 0 0 0 1.5px var(--c05-dim); }
.c05-app .rf-opt.is-rec { border-color: rgba(255, 183, 3, .6); } .c05-app .rf-opt.is-chosen { background: var(--c05-sig); border-color: var(--c05-sig); color: #1a1200; } .c05-app .rf-opt-l em { color: var(--c05-sig); } .c05-app .rf-opt.is-chosen .rf-opt-l em { color: #1a1200; }
.c05-app .rf-opt:hover { border-color: var(--c05-sig); } .c05-app .rf-opt { background: rgba(9, 41, 74, .6); }
.c05-app .rf-linkbtn { color: var(--c05-sig); } .c05-app .rf-sendbtn { background: var(--c05-cy); color: #0a2f4e; } .c05-app .rf-msg.from-you p { background: var(--c05-cy); color: #0a2f4e; }
.c05-app .rf-pop-btn { background: rgba(191, 230, 242, .1); } .c05-app .rf-model-row.is-next { border-color: var(--c05-cy); }

/* title block */
.c05-title { position: absolute; left: 0; right: 0; top: 0; height: 56px; display: flex; align-items: stretch; background: var(--c05-deep); border-bottom: 1px solid var(--c05-rule); z-index: 5; }
.c05-tb { display: flex; flex-direction: column; justify-content: center; padding: 0 18px; border-right: 1px solid var(--c05-rule); min-width: 0; }
.c05-brand { flex-direction: row; align-items: center; gap: 11px; padding-left: 16px; color: var(--c05-cy); }
.c05-brand b { display: block; font-size: 16px; font-weight: 700; color: #fff; letter-spacing: .01em; line-height: 1.15; } .c05-brand small { display: block; font-size: 12.5px; color: var(--c05-dim); line-height: 1.2; }
.c05-k { display: block; font: 12px/1 var(--c05-mono); color: var(--c05-dim); margin-bottom: 4px; }
.c05-pathcell { flex: 1; min-width: 0; padding-left: 14px; }
.c05-crumbs { display: flex; align-items: center; gap: 2px; min-width: 0; white-space: nowrap; overflow: hidden; }
.c05-crumb { font: 13px/1.2 var(--c05-mono); color: var(--c05-cy); padding: 4px 7px; border-radius: 4px; max-width: 25ch; overflow: hidden; text-overflow: ellipsis; flex: 0 1 auto; }
.c05-crumb:hover { background: rgba(191, 230, 242, .14); } .c05-hi { display: none; } .c05-crumb.is-here { color: var(--c05-sig); font-weight: 600; cursor: default; background: none; flex-shrink: 0; max-width: none; } .c05-crumb.is-home { padding-left: 0; flex-shrink: 3; }
.c05-sl { color: var(--c05-dim); font: 13px var(--c05-mono); flex: none; }
.c05-clock { font: 600 20px/1 var(--c05-mono); letter-spacing: .02em; color: #fff; font-variant-numeric: tabular-nums; } .c05-clock + small { margin-left: 8px; font-size: 12.5px; color: var(--c05-dim); }
.c05-tb .rf-status { font-size: 15px; } .c05-tb .rf-dot { margin-right: 8px; }
.c05-tb:last-child { border-right: 0; }
.c05-needcell { flex: none; max-width: 340px; }
.c05-need { display: flex; align-items: center; gap: 8px; max-width: 100%; padding: 3px 9px 3px 8px; border: 1px solid rgba(255, 183, 3, .55); border-radius: 6px; background: rgba(255, 183, 3, .09); color: var(--c05-sig); font-size: 14px; font-weight: 600; line-height: 1.25; text-align: left; }
.c05-need:hover { background: rgba(255, 183, 3, .2); border-color: var(--c05-sig); } .c05-need svg { flex: none; }
.c05-needq { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.c05-need.is-none { border-color: var(--c05-rule); background: none; color: var(--c05-dim); font-weight: 500; cursor: default; }

/* the column field */
.c05-cols { position: absolute; left: 0; right: 0; top: 56px; bottom: 30px; display: flex; overflow: hidden;
  background-color: var(--rf-bg); background-image: linear-gradient(rgba(191, 230, 242, .05) 1px, transparent 1px), linear-gradient(90deg, rgba(191, 230, 242, .05) 1px, transparent 1px); background-size: 24px 24px; }
.c05-foot { position: absolute; left: 0; right: 0; bottom: 0; height: 30px; display: flex; align-items: center; gap: 22px; padding: 0 16px; background: var(--c05-deep); border-top: 1px solid var(--c05-rule); font: 12px var(--c05-mono); color: var(--c05-dim); z-index: 5; }
.c05-foot > span:first-child { flex: 1; font-family: var(--rf-font); font-size: 12.5px; min-width: 0; } .c05-foot b { color: var(--c05-cy); font-weight: 600; }
.c05-fmodel { display: inline-flex; align-items: center; gap: 6px; flex: none; padding: 1px 8px; border: 1px solid var(--c05-rule); border-radius: 5px; font: 12.5px var(--rf-font); color: var(--c05-dim); } .c05-fmodel:hover { border-color: var(--c05-cy); color: #fff; } .c05-foot .c05-fmodel b { color: #fff; }
.c05-foot .c05-mono { width: 22px; height: 22px; font-size: 12px; } .c05-foot .c05-mono-row { flex: none; flex-wrap: nowrap; }

.c05-col { --tick: rgba(191, 230, 242, .6); position: relative; flex: 0 0 auto; min-width: 0; height: 100%; overflow: hidden; border-right: 1px solid var(--c05-rule); background: rgba(9, 41, 74, .5);
  display: flex; flex-direction: column; transition: width .36s cubic-bezier(.3, .8, .2, 1), opacity .25s, background-color .3s; }
.c05-in { flex: none; width: calc(var(--w, 100%) - 1px); height: 100%; display: flex; flex-direction: column; container-type: inline-size; container-name: c05c; }
.c05-col::before { content: ""; position: absolute; inset: 5px; pointer-events: none; z-index: 4;
  background: linear-gradient(var(--tick), var(--tick)) 0 0 / 9px 1px no-repeat, linear-gradient(var(--tick), var(--tick)) 0 0 / 1px 9px no-repeat, linear-gradient(var(--tick), var(--tick)) 100% 0 / 9px 1px no-repeat, linear-gradient(var(--tick), var(--tick)) 100% 0 / 1px 9px no-repeat,
    linear-gradient(var(--tick), var(--tick)) 0 100% / 9px 1px no-repeat, linear-gradient(var(--tick), var(--tick)) 0 100% / 1px 9px no-repeat, linear-gradient(var(--tick), var(--tick)) 100% 100% / 9px 1px no-repeat, linear-gradient(var(--tick), var(--tick)) 100% 100% / 1px 9px no-repeat; }
.c05-col[data-mode="wide"] { background: transparent; } .c05-col[data-mode="row"] { background: rgba(9, 41, 74, .38); } .c05-col[data-mode="slim"] { background: rgba(9, 41, 74, .6); } .c05-col[data-mode="micro"] { background: rgba(9, 41, 74, .78); } .c05-col[data-mode="strip"] { background: var(--c05-deep); }
.c05-col.is-leaving { opacity: 0; pointer-events: none; }
.c05-col[data-mode="micro"], .c05-col[data-mode="strip"] { cursor: pointer; }

/* column header */
.c05-headw { flex: none; }
.c05-head { display: flex; align-items: center; gap: 10px; width: 100%; min-height: 58px; padding: 9px 16px 8px; text-align: left; border-bottom: 1px solid var(--c05-faint); }
.c05-hx { flex: 1; min-width: 0; } .c05-ht { display: block; font-size: 16px; font-weight: 650; line-height: 1.25; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: #fff; }
.c05-hs { display: block; font: 12.5px/1.3 var(--c05-mono); color: var(--c05-dim); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; margin-top: 2px; } .c05-hs.is-sel { color: var(--c05-sig); }
button.c05-head:hover { background: rgba(191, 230, 242, .09); }
.c05-back { display: inline-flex; align-items: center; gap: 4px; flex: none; font-size: 13px; padding: 5px 10px 5px 6px; border: 1px solid var(--c05-rule); border-radius: 6px; color: var(--c05-cy); }
.c05-back:hover { border-color: var(--c05-cy); background: rgba(191, 230, 242, .1); } .c05-back kbd { font: 12px var(--c05-mono); color: var(--c05-dim); margin-left: 4px; }
.c05-col[data-mode="wide"] .c05-head { min-height: 64px; padding: 12px 26px 10px; } .c05-col[data-mode="wide"] .c05-ht { font-size: 19px; }
.c05-col[data-mode="slim"] .c05-head { padding-left: 14px; padding-right: 10px; } .c05-col[data-mode="slim"] .c05-ht { font-size: 15px; }
.c05-col[data-mode="micro"] .c05-head { padding: 9px 10px; } .c05-col[data-mode="micro"] .c05-ht { font: 600 13px var(--c05-mono); } .c05-col[data-mode="micro"] .c05-hs { font-size: 12px; }
.c05-col[data-mode="strip"] .c05-head { display: none; } .c05-col[data-mode="strip"][data-i="0"] .c05-head { display: flex; justify-content: center; padding: 10px 0; min-height: 0; } .c05-col[data-mode="strip"] .c05-hx { display: none; }
.c05-col[data-mode="strip"] .c05-head::before { content: ""; width: 14px; height: 14px; border: 1.5px solid var(--c05-cy); border-radius: 2px; box-shadow: 4px 4px 0 -1.5px var(--rf-bg), 4px 4px 0 0 var(--c05-cy); }
.c05-body { position: relative; flex: 1; min-height: 0; overflow-y: auto; overflow-x: hidden; }
.c05-col[data-mode="strip"] .c05-body { overflow: hidden; }

/* lists and rows */
.c05-lead { display: none; }
.c05-col[data-mode="wide"] .c05-lead { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 8px 24px; align-items: end; margin: 18px 26px 0; padding: 0 0 16px; border-bottom: 1px solid var(--c05-faint); }
.c05-lead h2 { font-size: 24px; line-height: 1.2; font-weight: 650; color: #fff; max-width: 30ch; } .c05-lead p { margin-top: 6px; font-size: 14.5px; max-width: 64ch; } .c05-lead .c05-dim { color: var(--c05-dim); font-size: 13px; }
.c05-lead-k { font: 12.5px var(--c05-mono); color: var(--c05-dim); margin-bottom: 4px; }
.c05-rows { padding: 6px 0 14px; }
.c05-grp { font: 12.5px var(--c05-mono); color: var(--c05-dim); padding: 12px 16px 4px; display: flex; align-items: center; gap: 8px; grid-column: 1 / -1; }
.c05-grp::after { content: ""; flex: 1; height: 1px; background: var(--c05-faint); }
.c05-row { position: relative; border-left: 3px solid transparent; }
.c05-row.is-sel { border-left-color: var(--c05-sig); background: rgba(191, 230, 242, .11); } .c05-row.is-sel .c05-r-l { color: var(--c05-sig); }
.c05-row + .c05-row { border-top: 1px solid var(--c05-faint); }
.c05-rowbtn { display: grid; grid-template-columns: auto minmax(0, 1fr) auto; gap: 0 11px; align-items: start; width: 100%; padding: 10px 12px 10px 11px; text-align: left; }
.c05-rowbtn::after { content: ""; position: absolute; inset: 0; }
.c05-rowbtn:hover { background: rgba(191, 230, 242, .08); }
.c05-r-ic { display: grid; place-items: center; min-width: 24px; height: 24px; color: var(--c05-cy); }
.c05-r-main { min-width: 0; } .c05-r-l { display: block; font-size: 14px; font-weight: 600; line-height: 1.3; overflow-wrap: break-word; } .c05-r-f { display: block; margin-top: 2px; font-size: 12.5px; line-height: 1.4; color: var(--c05-dim); overflow-wrap: break-word; }
.c05-r-f b { color: #fff; font-weight: 600; } .c05-r-tag { font: 12px/1.4 var(--c05-mono); color: var(--c05-dim); white-space: nowrap; padding-top: 2px; }
.c05-r-tag.c05-tl { display: inline-block; margin: 2px 0 0; padding-top: 0; } .c05-col[data-mode="wide"] .c05-r-tag.c05-tl { display: none; }
.c05-nw { display: inline; } .c05-col[data-mode="wide"] .c05-nw { display: none; } .c05-wo { display: none; } .c05-col[data-mode="wide"] .c05-wo { display: block; }
.c05-r-bd { display: none; font: 700 12px/18px var(--c05-mono); min-width: 20px; height: 18px; padding: 0 5px; border-radius: 9px; background: var(--c05-sig); color: #1a1200; text-align: center; }
.c05-col[data-mode="micro"] .c05-r-bd { display: block; position: absolute; right: 5px; top: 4px; font-size: 11px; min-width: 16px; height: 16px; line-height: 16px; padding: 0 3px; } .c05-col[data-mode="strip"] .c05-r-bd { display: block; position: absolute; right: 5px; top: 6px; font-size: 11px; min-width: 16px; height: 16px; line-height: 16px; padding: 0 3px; }
.c05-more { position: relative; pointer-events: none; padding: 0 12px 11px 46px; font-size: 12.5px; display: none; } .c05-more button, .c05-more a { pointer-events: auto; position: relative; z-index: 2; }
.c05-more.c05-keep { display: block; }
.c05-rowbtn:focus-visible { outline: none; } .c05-rowbtn:focus-visible::after { outline: 2px solid var(--rf-focus); outline-offset: -3px; border-radius: 3px; }
.c05-row.t-need { border-left-color: var(--c05-sig); } .c05-row.t-need .c05-r-ic { color: var(--c05-sig); } .c05-row.t-need .c05-r-tag { color: #1a1200; background: var(--c05-sig); border-radius: 10px; padding: 0 8px; font-weight: 700; height: 20px; line-height: 20px; margin-top: 1px; }
.c05-row.t-done .c05-r-ic { color: var(--rf-ok); } .c05-row.is-dashed .c05-rowbtn { background-image: none; } .c05-row.is-dashed { border-left-style: dashed; border-left-color: var(--c05-rule); }
.c05-row.is-dashed.is-sel { border-left-style: solid; border-left-color: var(--c05-sig); }
.c05-row.t-need .c05-r-f { -webkit-line-clamp: 5 !important; } .c05-col[data-mode="row"] .c05-r-f { display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }
.c05-col[data-mode="row"] .c05-r-l { display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }
.c05-col[data-mode="slim"] .c05-r-f, .c05-col[data-mode="slim"] .c05-r-l { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; display: block; }
.c05-col[data-mode="slim"] .c05-more, .c05-col[data-mode="micro"] .c05-more, .c05-col[data-mode="strip"] .c05-more { display: none; } .c05-col[data-mode="slim"] .c05-r-tag { display: none; }
.c05-col[data-mode="slim"] .c05-rowbtn { padding-left: 9px; gap: 0 9px; }
.c05-col[data-mode="micro"] .c05-r-f, .c05-col[data-mode="micro"] .c05-r-tag { display: none; } .c05-col[data-mode="micro"] .c05-rowbtn { padding: 8px 6px 8px 6px; gap: 0 6px; align-items: center; grid-template-columns: auto minmax(0, 1fr); }
.c05-col[data-mode="micro"] .c05-r-l { font-size: 12.5px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; } .c05-col[data-mode="micro"] .c05-r-ic { min-width: 18px; transform: scale(.88); transform-origin: left center; }
.c05-col[data-mode="strip"] .c05-r-main, .c05-col[data-mode="strip"] .c05-r-tag { display: none; } .c05-col[data-mode="strip"] .c05-rowbtn { grid-template-columns: 1fr; padding: 13px 0; justify-items: center; } .c05-col[data-mode="strip"] .c05-row { border-left-width: 0; border-top: 0 !important; }
.c05-col[data-mode="strip"] .c05-row.is-sel { box-shadow: inset 3px 0 0 var(--c05-sig); } .c05-col[data-mode="strip"] .c05-r-ic { transform: scale(1.1); }
.c05-col[data-mode="strip"] .c05-row.is-sel .c05-r-ic { color: var(--c05-sig); }
.c05-col[data-mode="wide"] .c05-more { display: block; }

/* wide cards */
.c05-col[data-mode="wide"] .c05-rows { display: grid; gap: 14px; padding: 18px 26px 30px; align-content: start; }
.c05-col[data-mode="wide"][data-lay="cards"] .c05-rows { grid-template-columns: repeat(auto-fill, minmax(380px, 1fr)); }
.c05-col[data-mode="wide"] .c05-grp { padding: 10px 0 0; }
.c05-col[data-mode="wide"] .c05-row { border: 1px solid var(--c05-rule); border-left: 3px solid var(--c05-rule); background: rgba(9, 41, 74, .62); box-shadow: 0 1px 0 rgba(0, 0, 0, .12); }
.c05-col[data-mode="wide"] .c05-row:hover { border-color: var(--c05-cy); background: rgba(14, 58, 95, .9); } .c05-col[data-mode="wide"] .c05-row + .c05-row { border-top: 1px solid var(--c05-rule); }
.c05-col[data-mode="wide"] .c05-row.is-dashed { border-style: dashed; } .c05-col[data-mode="wide"] .c05-row.t-need { border-color: rgba(255, 183, 3, .7); border-left-color: var(--c05-sig); background: rgba(52, 52, 40, .5); }
.c05-col[data-mode="wide"] .c05-rowbtn { padding: 14px 16px 8px 14px; gap: 0 12px; } .c05-col[data-mode="wide"] .c05-r-l { font-size: 17px; line-height: 1.3; } .c05-col[data-mode="wide"] .c05-r-f { font-size: 13.5px; margin-top: 4px; }
.c05-col[data-mode="wide"] .c05-more { padding: 4px 16px 15px 52px; font-size: 13px; }
.c05-col[data-mode="wide"][data-lay="rows"] .c05-rows { max-width: 900px; padding-top: 14px; gap: 0; } .c05-col[data-mode="wide"][data-lay="rows"] .c05-row { border-radius: 0; }
.c05-col[data-mode="wide"][data-lay="rows"] .c05-row + .c05-row { border-top: 0; margin-top: -1px; } .c05-col[data-mode="wide"][data-lay="rows"] .c05-rowbtn { padding: 10px 16px 10px 12px; } .c05-col[data-mode="wide"][data-lay="rows"] .c05-r-l { font-size: 14.5px; }
.c05-col[data-mode="wide"] .c05-row.span { grid-column: 1 / -1; }

.c05-num { display: inline-grid; place-items: center; width: 24px; height: 24px; border-radius: 50%; border: 1.5px solid var(--c05-dim); font: 700 12px var(--c05-mono); color: var(--c05-dim); background: transparent; }
.c05-num.s-done, .c05-num.s-pass { background: var(--rf-ok); border-color: var(--rf-ok); color: #06311d; } .c05-num.s-current { background: var(--rf-live); border-color: var(--rf-live); color: #05243f; } .c05-num.s-stopped, .c05-num.s-fail { background: var(--rf-bad); border-color: var(--rf-bad); color: #3a0c05; }
.c05-num.s-pending, .c05-num.s-notreached, .c05-num.s-na { border-style: dashed; }
.c05-time { font: 12.5px var(--c05-mono); color: var(--c05-cy); min-width: 38px; text-align: left; }
.c05-fl { display: inline-grid; place-items: center; min-width: 24px; height: 22px; padding: 0 4px; border-radius: 3px; font: 700 12px var(--c05-mono); border: 1px solid var(--c05-rule); color: var(--c05-dim); }
.c05-fl.s-M { color: var(--c05-cy); border-color: var(--c05-cy); } .c05-fl.s-A { color: var(--rf-ok); border-color: var(--rf-ok); } .c05-fl.s-planned { border-style: dashed; } .c05-fl.s-older { color: var(--rf-bad); border-color: var(--rf-bad); border-style: dashed; }
.c05-mono { display: inline-grid; place-items: center; width: 25px; height: 25px; border-radius: 50%; font: 700 12px var(--rf-font); background: var(--c05-cy); color: #0a2f4e; flex: none; }
.c05-mono.is-av { background: transparent; color: var(--c05-dim); box-shadow: inset 0 0 0 1.5px var(--c05-dim); } .c05-mono:hover { box-shadow: 0 0 0 2px var(--c05-sig); }
.c05-mono-row { display: flex; align-items: center; flex-wrap: wrap; gap: 4px; pointer-events: none; } .c05-mono-row button { pointer-events: auto; }
.c05-sep { width: 1px; height: 18px; background: var(--c05-rule); margin: 0 3px; }
.c05-seg { display: flex; gap: 3px; margin-top: 7px; max-width: 220px; } .c05-seg i { flex: 1; height: 6px; border-radius: 1px; border: 1px solid var(--c05-rule); }
.c05-seg i.s-done { background: var(--rf-ok); border-color: var(--rf-ok); } .c05-seg i.s-current { background: var(--rf-live); border-color: var(--rf-live); } .c05-seg i.s-stopped { background: var(--rf-bad); border-color: var(--rf-bad); }
.c05-step { display: block; margin-top: 6px; font-size: 12.5px; color: var(--c05-cy); } .c05-col[data-mode="row"] .c05-row.no-clamp .c05-r-f { display: block; -webkit-line-clamp: unset; } .c05-col[data-mode="slim"] .c05-step, .c05-col[data-mode="micro"] .c05-step { display: none; }
.c05-stepper { display: flex; gap: 2px; margin: 6px 0 4px; position: relative; } .c05-st { flex: 1; display: grid; justify-items: center; gap: 5px; min-width: 0; } .c05-stepnav { margin: 18px 0 6px; max-width: 640px; } .c05-stepnav::before { content: ""; position: absolute; left: 7%; right: 7%; top: 12px; height: 1px; background: var(--c05-rule); } .c05-stepnav .c05-st { position: relative; padding: 4px 0 6px; border-radius: 6px; } .c05-stepnav .c05-st:hover { background: rgba(191, 230, 242, .09); }
.c05-st.is-cur em { color: var(--c05-sig); font-weight: 600; } .c05-st.is-cur .c05-num { box-shadow: 0 0 0 3px var(--rf-bg), 0 0 0 4.5px var(--c05-sig); } .c05-num.s-pending, .c05-num.s-notreached { background: #0e3a5f; }
.c05-st em { font-style: normal; font-size: 12px; color: var(--c05-dim); } .c05-st:nth-child(n+2)::before { content: ""; position: absolute; } .c05-badge { display: inline-block; min-width: 20px; padding: 0 6px; border-radius: 10px; background: var(--c05-sig); color: #1a1200; font: 700 12px/20px var(--c05-mono); text-align: center; }
.c05-ev { display: grid; grid-template-columns: 44px 1fr; gap: 8px; padding: 2px 0; line-height: 1.4; } .c05-ev time { font: 12.5px var(--c05-mono); color: var(--c05-cy); }
.c05-tiles { display: flex; gap: 8px; flex-wrap: wrap; } .c05-mini { padding: 4px 9px; border: 1px solid var(--c05-faint); border-radius: 4px; font-size: 12.5px; } .c05-mini b { color: #fff; font-variant-numeric: tabular-nums; } .c05-mini.is-na { border-style: dashed; color: var(--c05-dim); }
.c05-opts { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 10px; } .c05-opt { padding: 6px 13px; border: 1px solid var(--c05-rule); border-radius: 6px; font-size: 13px; font-weight: 600; background: rgba(9, 41, 74, .5); }
.c05-opt:hover { border-color: var(--c05-sig); } .c05-opt.is-rec { border-color: rgba(255, 183, 3, .7); color: #ffd36b; } .c05-ans { color: var(--c05-dim); }
.c05-lnk { color: var(--c05-sig); text-decoration: underline; text-underline-offset: 2px; }
.c05-pill { display: inline-flex; align-items: center; gap: 6px; padding: 2px 10px 2px 8px; border-radius: 999px; font: 600 12.5px var(--rf-font); border: 1px solid var(--c05-rule); color: var(--c05-cy); }
.c05-pill::before { content: ""; width: 8px; height: 8px; border-radius: 50%; background: currentColor; } .c05-pill.t-ok { color: var(--rf-ok); } .c05-pill.t-live { color: var(--rf-live); } .c05-pill.t-stop { color: var(--rf-bad); } .c05-pill.t-dim { color: var(--c05-dim); } .c05-pill.t-dim::before { background: none; border: 1.5px dashed currentColor; width: 9px; height: 9px; } .c05-pill.t-need { color: var(--c05-sig); }

.c05-gauge { display: none; }
.c05-col[data-mode="wide"] .c05-gauge { display: block; margin: 4px 26px 28px; padding: 14px 0 0; border-top: 1px dashed var(--c05-rule); }
.c05-gk { font: 12.5px var(--c05-mono); color: var(--c05-dim); } .c05-gbar { display: flex; margin: 10px 0 8px; height: 46px; max-width: 560px; border: 1px solid var(--c05-rule); }
.c05-gb { position: relative; display: flex; flex-direction: column; justify-content: center; padding: 0 8px; border-right: 1px solid var(--c05-rule); overflow: hidden; min-width: 0; background: rgba(9, 41, 74, .5); }
.c05-gb:nth-child(1) { background: var(--c05-deep); } .c05-gb:nth-child(2) { background: rgba(9, 41, 74, .85); } .c05-gb.is-new { flex: 1; border-right: 0; border: 0; background: rgba(191, 230, 242, .1); box-shadow: inset 3px 0 0 var(--c05-sig); }
.c05-gb em { font: normal 12px var(--c05-mono); color: var(--c05-cy); white-space: nowrap; } .c05-gb i { font: normal 12px var(--rf-font); color: var(--c05-dim); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.c05-gauge p { margin: 0; font-size: 13px; color: var(--c05-dim); max-width: 64ch; line-height: 1.5; }

/* leaves */
.c05-leaf { padding: 22px 28px 40px; max-width: 980px; } .c05-leaf:focus-visible { outline: none; box-shadow: inset 3px 0 0 var(--c05-cy); border-radius: 0; } .c05-kick { font: 12.5px var(--c05-mono); color: var(--c05-dim); margin-bottom: 6px; }
.c05-lt { font-size: 24px; line-height: 1.25; font-weight: 650; color: #fff; max-width: 34ch; } .c05-lt code { font-size: .8em; color: var(--c05-cy); }
.c05-lede { font-size: 15.5px; line-height: 1.5; margin-top: 10px; max-width: 62ch; } .c05-dim { color: var(--c05-dim); } .c05-leaf p { margin-top: 8px; max-width: 70ch; line-height: 1.5; } .c05-leaf p.c05-kick { margin-top: 0; }
.c05-sec { margin-top: 22px; } .c05-sec h3 { display: flex; align-items: center; gap: 10px; font: 600 13px var(--c05-mono); color: var(--c05-cy); margin-bottom: 10px; } .c05-sec h3::after { content: ""; flex: 1; height: 1px; background: var(--c05-faint); }
.c05-two { display: grid; gap: 4px 34px; } @container c05c (min-width: 760px) { .c05-two { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); } }
.c05-leaf ul.c05-ul { display: grid; gap: 6px; margin: 0; padding: 0; } .c05-ul li { position: relative; padding-left: 16px; line-height: 1.45; max-width: 66ch; } .c05-ul li::before { content: ""; position: absolute; left: 0; top: .6em; width: 8px; height: 1px; background: var(--c05-cy); }
.c05-go { display: inline-flex; align-items: center; gap: 7px; margin: 0 8px 8px 0; padding: 6px 11px; border: 1px solid var(--c05-rule); border-radius: 6px; font-size: 13px; color: var(--c05-cy); text-align: left; background: rgba(9, 41, 74, .5); }
.c05-go:hover { border-color: var(--c05-sig); color: #fff; } .c05-go.is-need { border-color: var(--c05-sig); color: var(--c05-sig); font-weight: 600; padding: 8px 14px; } .c05-go.is-cta { border-color: var(--c05-cy); background: rgba(191, 230, 242, .12); font-weight: 600; padding: 8px 14px; }
.c05-go code { color: inherit; font-size: 12.5px; }
.c05-box { padding: 12px 14px; border: 1px solid var(--c05-rule); border-radius: 6px; background: rgba(9, 41, 74, .55); } .c05-box + .c05-box { margin-top: 10px; }
.c05-box.bad { border-color: rgba(255, 154, 139, .6); } .c05-box.good { border-color: rgba(111, 224, 168, .6); } .c05-box.dash { border-style: dashed; } .c05-box b { display: block; margin-bottom: 3px; }
.c05-box.need { border-color: rgba(255, 183, 3, .7); } .c05-box.bad b { color: var(--rf-bad); } .c05-box.good b { color: var(--rf-ok); }
.c05-tiles2 { display: grid; grid-template-columns: repeat(auto-fill, minmax(190px, 1fr)); gap: 10px; } .c05-tile { padding: 11px 13px; border: 1px solid var(--c05-rule); border-radius: 6px; background: rgba(9, 41, 74, .55); display: grid; gap: 3px; align-content: start; }
.c05-tile.is-na { border-style: dashed; } .c05-tk { font-size: 13px; color: var(--c05-dim); } .c05-tv { font: 600 22px/1.2 var(--c05-mono); color: #fff; font-variant-numeric: tabular-nums; } .c05-tv .rf-na { font-size: 13px; } .c05-tw { font-size: 12.5px; color: var(--c05-dim); line-height: 1.35; }
.c05-kv { display: grid; grid-template-columns: 120px 1fr; gap: 4px 14px; padding: 7px 0; border-bottom: 1px solid var(--c05-faint); } .c05-kv > span { font: 12.5px var(--c05-mono); color: var(--c05-dim); padding-top: 2px; } .c05-kv > div { min-width: 0; overflow-wrap: anywhere; }
.c05-notes li { padding: 8px 0 8px 12px; border-left: 2px solid var(--c05-rule); } .c05-notes li.hyp { border-left-style: dashed; color: #dcecf3; } .c05-notes small { display: block; color: var(--c05-dim); font-size: 12.5px; margin-top: 2px; }
.c05-pol { font: 12.5px var(--c05-mono); color: var(--c05-dim); }
.c05-chat { display: grid; grid-template-rows: minmax(0, 1fr) auto; height: 100%; padding: 14px 24px 18px; gap: 10px; max-width: 860px; } .c05-chat-t { overflow-y: auto; padding-right: 6px; } .c05-chat-n { font-size: 12.5px; color: var(--c05-dim); margin-top: 8px; }
.c05-chat .rf-msg p { background: rgba(191, 230, 242, .1); font-size: 14px; } .c05-chat .rf-chatform input { background: rgba(9, 41, 74, .7); }
.c05-bars { display: inline-flex; gap: 3px; vertical-align: middle; margin-left: 6px; } .c05-bars i { width: 14px; height: 8px; border: 1px solid var(--c05-cy); } .c05-bars i.on { background: var(--c05-cy); }
.c05-hl { box-shadow: inset 3px 0 0 var(--c05-sig); }
.c05-focusrow { display: flex; flex-wrap: wrap; gap: 6px; margin: 4px 0 12px; align-items: center; } .c05-focusrow button { display: inline-flex; align-items: center; gap: 6px; padding: 3px 10px 3px 4px; border: 1px solid var(--c05-rule); border-radius: 999px; font-size: 12.5px; }
.c05-focusrow button[aria-pressed="true"] { border-color: var(--c05-sig); background: rgba(255, 183, 3, .15); }
.c05-app .rf-diff { border-color: var(--c05-rule); overflow-x: auto; } .c05-app .rf-diff .rf-hunk, .c05-app .rf-diff .rf-diff-head { min-width: max-content; } .c05-app .rf-hunk-why { white-space: normal; position: sticky; left: 0; } .c05-app .rf-diff-head, .c05-app .rf-hunk-head, .c05-app .rf-hunk-why { background: rgba(191, 230, 242, .07); }

@container rf (max-height: 800px) { .c05-col[data-mode="row"] .c05-rowbtn { padding-top: 7px; padding-bottom: 7px; } .c05-col[data-mode="row"] .c05-r-f { -webkit-line-clamp: 2; } .c05-col[data-mode="row"] .c05-row.t-need .c05-r-f { -webkit-line-clamp: 3 !important; } .c05-col[data-mode="row"] .c05-more { padding-bottom: 8px; }
  .c05-col[data-mode="row"] .c05-mono { width: 22px; height: 22px; font-size: 12px; } .c05-col .c05-head { min-height: 50px; padding-top: 6px; padding-bottom: 6px; } .c05-mono-row { gap: 3px; } .c05-col[data-mode="row"] .c05-seg { margin-top: 5px; } .c05-col[data-mode="row"] .c05-step { margin-top: 3px; } .c05-col[data-mode="row"] .c05-r-ic { height: 20px; } }
@container c05c (max-width: 1000px) { .c05-more .c05-stepper { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px 6px; margin: 8px 0 2px; } .c05-more .c05-st { display: flex; align-items: center; justify-content: flex-start; gap: 7px; }
  .c05-more .c05-st em { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; } }
@container rf (max-width: 1250px) { .c05-brand small { display: none; } .c05-crumb.is-home .c05-cname { display: none; } .c05-crumb.is-home .c05-hi { display: inline-block; vertical-align: middle; } .c05-tb { padding: 0 13px; } .c05-crumb { max-width: 18ch; } .c05-foot .c05-hide { display: none; } .c05-lead h2 { font-size: 21px; } .c05-leaf { padding: 20px 22px 36px; } }
@media (prefers-reduced-motion: reduce) { .c05-col { transition: none; } }
`,
  mount: function (root, ctx) {
    var esc = ctx.esc, ui = ctx.ui, icon = ctx.icon;
    var MODS = ['run', 'evidence', 'decisions', 'project', 'model', 'skills', 'chat'];
    var MODE = ['wide', 'row', 'slim', 'micro', 'strip'];
    var STATE = { done: ['Done', 'ok'], current: ['In progress', 'live'], stopped: ['Stopped', 'stop'], pending: ['Waiting', 'dim'], notreached: ['Not reached', 'dim'] };
    var path = ['run'];        // the selection made in each column; the newest column is path.length
    var skillFocus = '';       // skill whose hunks are highlighted in the diff
    var lastKey = {};          // column id -> last selected key, so coming back lands where you were
    var colEls = [], built = false, pendingFocus = null;
    var legendGone = false;    // the "how the path telescopes" legend is only for the first overview
    var popOpener = null;      // {el, sel}: the chip that opened a shared popover, so focus can return to it

    root.classList.add('c05-app');
    root.innerHTML = '<header class="c05-title"></header><div class="c05-cols"></div><footer class="c05-foot"></footer>';
    var titleEl = root.querySelector('.c05-title'), colsEl = root.querySelector('.c05-cols'), footEl = root.querySelector('.c05-foot');

    /* ---------- small html helpers ---------- */
    function sec(t, h) { return '<section class="c05-sec"><h3>' + esc(t) + '</h3>' + h + '</section>'; }
    function leaf(kick, title, body, raw) { return '<div class="c05-leaf" tabindex="-1"><p class="c05-kick">' + esc(kick) + '</p><h2 class="c05-lt">' + (raw ? title : esc(title)) + '</h2>' + body + '</div>'; }
    function go(label, p, cls, raw) { return '<button type="button" class="c05-go ' + (cls || '') + '" data-c05-go="' + esc(p) + '">' + (raw ? label : esc(label)) + icon('chevron-right', 13) + '</button>'; }
    function pill(state) { var s = STATE[state] || STATE.pending; return '<span class="c05-pill t-' + s[1] + '">' + s[0] + '</span>'; }
    function seg(steps) { return '<span class="c05-seg" aria-hidden="true">' + steps.map(function (s) { return '<i class="s-' + s.state + '"></i>'; }).join('') + '</span>'; }
    function num(n, st) { return '<span class="c05-num s-' + st + '">' + n + '</span>'; }
    function monoBtn(s) { return '<button type="button" class="c05-mono ' + (s.applied ? 'is-ap' : 'is-av') + '" data-rf="skill" data-act="skill-info" data-skill="' + esc(s.id) + '" aria-label="' + esc(s.name + (s.applied ? ' (applied)' : ' (available)')) + '" title="' + esc(s.name) + '">' + esc(s.mono) + '</button>'; }
    function clip(t, n) {      // cut at a word, never mid-word, and say so
      t = String(t); if (t.length <= n) return t;
      var cut = t.lastIndexOf(' ', n); if (cut < n * 0.5) cut = n;
      var out = t.slice(0, cut), o = out.lastIndexOf('(');
      if (o > 0 && out.indexOf(')', o) < 0) out = out.slice(0, o);      // no dangling open bracket
      return out.replace(/[\s,.;:(\-]+$/, '') + '…';
    }
    function plain(h) { return String(h).replace(/<[^>]+>/g, ''); }
    function candText(s) { return { pass: 'Pass', fail: 'Fail', pending: 'Not run yet', not_run: 'Not run', na: 'Did not exist' }[s] || s; }
    function R(key, label, o) { o = o || {}; o.key = key; o.label = label; return o; }
    function findBy(arr, k, val) { return arr.filter(function (x) { return x[k] === val; })[0]; }
    function baseName(p) { return p.slice(p.lastIndexOf('/') + 1); }
    function dirOf(p) { var i = p.indexOf('/'); return i < 0 ? '(root)' : p.slice(0, i); }
    function stepSentence(v) { return (v.scenario === 'interrupted' ? 'Last recorded: step ' : 'Step ') + v.run.stepNo + ' of 7: ' + v.run.step.short; }
    function optButtons(d) {
      if (d.answered) return '<span class="c05-ans">' + esc(d.answeredOption.label) + ': ' + esc(d.answeredOption.consequence) + '</span> <button type="button" class="c05-lnk" data-act="unanswer" data-decision="' + esc(d.id) + '">Undo</button>';
      return '<div class="c05-opts" style="margin-top:0">' + d.options.map(function (o) { return '<button type="button" class="c05-opt' + (o.recommended ? ' is-rec' : '') + '" data-act="answer" data-decision="' + esc(d.id) + '" data-option="' + esc(o.id) + '" title="' + esc(o.hint) + '">' + esc(o.label) + '</button>'; }).join('') + '</div>';
    }
    var SHORT = { 'confirm-waitlist': 'Waitlist or refund?', 'resume-or-restart': 'Resume or restart #42?', 'accept-candidate': 'Accept #42 into main?', 'resume-41': 'What to do with #41?', 'save-note': 'Save a rejected approach?' };
    function pri(d) { return d.answered ? 'Answered' : (d.priority === 'now' ? 'Needs you now' : (d.priority === 'soon' ? 'Needs you soon' : 'Later')); }

    /* ---------- column specs. Each returns {kind:'list'|'leaf', title, sub, ...} or null when the key no longer exists ---------- */
    function indexSpec(v) {
      var r = v.run, e = v.evidence, d = v.decision, mo = v.models;
      var ap = v.skills.filter(function (s) { return s.applied; }), av = v.skills.filter(function (s) { return !s.applied; });
      var cs = e.checks.candidate.status;
      var chk = cs === 'pass' ? '52 of 52 checks pass' : (cs === 'pending' ? 'Checks not run yet' : 'Checks never finished');
      var last = v.chat.messages[v.chat.messages.length - 1];
      return { kind: 'list', layout: 'cards', title: 'Modules', sub: '7 modules, one live fact each', rows: [
        R('run', 'Active run', { ic: icon('play', 18), factHtml: '#42 ' + esc(r.title) + '<span class="c05-step" data-rf="step">' + esc(stepSentence(v)) + '</span>', cls: ' no-clamp', tone: v.tone, keep: true, more: seg(v.steps) }),
        R('evidence', 'Evidence', { ic: icon('evidence', 18), fact: chk + ', proof ' + e.proof.statusLabel.toLowerCase(), attrs: ' data-rf-open="evidence"', more: esc(e.verdict.text) }),
        R('decisions', 'Decisions', { ic: icon('decision', 18), factHtml: (d.answered ? '<b>Answered: ' + esc(d.answeredOption.label) + '.</b> ' : '') + esc(d.question), tag: v.pendingCount ? v.pendingCount + ' waiting' : 'all answered', badge: v.pendingCount ? String(v.pendingCount) : '', tone: d.answered ? 'done' : 'need', attrs: ' data-rf="decision"', more: d.answered ? esc(d.answeredOption.consequence) : esc(d.why) }),
        R('project', 'Project', { ic: icon('project', 18), fact: v.brief.goal, more: esc(v.project.name) + ', main ' + esc(v.project.baseCommit) + ', ' + v.project.baseChecks + ' checks pass on main' }),
        R('model', 'Model', { ic: icon('model', 18), factHtml: '<b>' + esc(mo.active.name) + '</b> writes, ' + esc(mo.reviewer.name) + ' reviews' + (mo.changed ? '. Next run: ' + esc(mo.next.name) : ''), attrs: ' data-rf="model"', more: esc(mo.note) }),
        R('skills', 'Skills', { ic: icon('skill', 18), fact: ap.length + ' applied, ' + av.length + ' available', keep: true, more: '<div class="c05-mono-row">' + ap.map(monoBtn).join('') + '<span class="c05-sep"></span>' + av.map(monoBtn).join('') + '</div>' }),
        R('chat', 'Chat', { ic: icon('chat', 18), fact: (path[0] === 'chat' ? 'Open. ' : 'Closed. ') + v.chat.messages.length + ' messages.' + (path[0] === 'chat' ? '' : ' Opens as a column.'), dashed: true, more: esc(last.who === 'you' ? 'You: ' : 'RockFlow: ') + esc(last.text.slice(0, 120)) + (last.text.length > 120 ? '...' : '') })
      ] };
    }

    function runList(v) {
      var r = v.run, o = v.older;
      var tl = v.metrics.filter(function (m) { return m.available; }).length;
      var evs = r.events.slice(-3).reverse();
      return { kind: 'list', layout: 'cards', title: 'Active run', sub: 'run ' + r.num + ', 4 views', lead:
        '<div><p class="c05-lead-k">Run ' + esc(r.num) + '</p><h2>' + esc(r.title) + '</h2><p>' + esc(r.sentence) + (r.cause && !/cause/i.test(r.sentence) ? ' The cause was not recorded.' : '') + '</p><p class="c05-dim">Last recorded ' + esc(r.lastRecorded.at) + ': ' + esc(r.lastRecorded.text) + '</p></div>' +
        '<div>' + '<button type="button" class="c05-go is-cta" data-rf-open="evidence" data-c05-go="evidence">' + icon('evidence', 15) + 'Open evidence' + icon('chevron-right', 13) + '</button></div>',
      rows: [
        R('steps', 'Steps', { ic: icon('layers', 18), fact: stepSentence(v), tag: r.stepNo + ' of 7', more: '<div class="c05-stepper">' + v.steps.map(function (s) { return '<span class="c05-st' + (s.n === r.stepNo ? ' is-cur' : '') + '">' + num(s.n, s.state) + '<em>' + esc(s.short) + '</em></span>'; }).join('') + '</div>' }),
        R('events', 'Events', { ic: icon('history', 18), fact: r.events.length + ' recorded, newest first', tag: 'latest ' + r.events[r.events.length - 1].at, more: evs.map(function (e) { return '<div class="c05-ev"><time>' + esc(e.at) + '</time><span>' + esc(e.text) + '</span></div>'; }).join('') }),
        R('numbers', 'Numbers', { ic: icon('sliders', 18), fact: tl + ' of ' + v.metrics.length + ' reported', more: '<div class="c05-tiles">' + v.metrics.filter(function (m) { return ['files', 'lines', 'tokens', 'cost', 'coverage'].indexOf(m.key) >= 0; }).map(function (m) { return '<span class="c05-mini' + (m.available ? '' : ' is-na') + '"' + (m.available ? '' : ' title="' + esc(m.reason) + '"') + '>' + esc(m.label) + ' <b>' + (m.available ? esc(m.value) : 'n/a') + '</b></span>'; }).join('') + '</div><p class="c05-dim" style="margin-top:6px">' + naNote(v) + '</p>' }),
        R('older', 'Older run ' + o.num, { ic: icon('dashed', 18), fact: o.title + '. ' + o.statusLabel + ' ' + o.stoppedAgo + ' at step ' + o.stepNo + '.', tag: o.elapsedText, dashed: true, more: esc(o.cause) + '<br><span class="c05-dim">Last recorded: ' + esc(o.lastRecorded) + '</span>' })
      ] };
    }
    function stepsList(v) {
      return { kind: 'list', layout: 'rows', title: 'Steps', sub: '7 steps, ' + (v.scenario === 'ready' ? 'all done' : 'at ' + v.run.stepNo), auto: 'step:' + v.run.stepNo, rows: v.steps.map(function (s) {
        return R('step:' + s.n, s.label, { ic: num(s.n, s.state), fact: s.note, tag: STATE[s.state][0], tone: s.state === 'done' ? 'done' : '' }); }) };
    }
    function eventsList(v) {
      var evs = v.run.events.slice().reverse();
      return { kind: 'list', layout: 'rows', title: 'Events', sub: evs.length + ' recorded, newest first', auto: 'ev:' + evs[0].t, rows: evs.map(function (e) {
        return R('ev:' + e.t, e.text, { ic: '<span class="c05-time">' + esc(e.at) + '</span>', tag: 'step ' + e.step }); }) };
    }
    function olderList(v) {
      var o = v.older;
      return { kind: 'list', layout: 'rows', title: 'Older run ' + o.num, sub: o.title, auto: 'ostep:' + o.stepNo, rows: o.steps.map(function (s) {
        return R('ostep:' + s.n, s.label, { ic: num(s.n, s.state), fact: s.n === 3 ? 'Started 02:31. No result recorded.' : (s.n < 3 ? 'Done' : 'Not reached'), tag: STATE[s.state][0] }); }) };
    }
    function naNote(v) {      // one honest sentence per kind of gap, taken from what the data says
      var by = {}; v.metrics.forEach(function (m) { by[m.key] = m; });
      var out = [];
      if ((by.tokens && !by.tokens.available) || (by.cost && !by.cost.available)) out.push('Tokens and cost: the runner does not report them.');
      if (by.coverage && !by.coverage.available) out.push('Coverage: no tool is configured.');
      return esc(out.join(' ') || 'Every number here was reported by the runner.');
    }
    function stepNav(steps, cur, base) {
      return '<div class="c05-stepper c05-stepnav">' + steps.map(function (s) { return '<button type="button" class="c05-st' + (s.n === cur ? ' is-cur' : '') + '" data-c05-go="' + base + s.n + '" title="Step ' + s.n + ': ' + esc(s.label) + '">' + num(s.n, s.state) + '<em>' + esc(s.short) + '</em></button>'; }).join('') + '</div>';
    }
    function stepLeaf(key, v) {
      var n = +key.split(':')[1], s = v.steps[n - 1], r = v.run; if (!s) return null;
      var evs = r.events.filter(function (e) { return e.step === n; }), rel = '';
      if (n === 3) rel += go('Proof of fix', 'evidence|proof');
      if (n === 4) v.diff.files.forEach(function (f) { rel += go('<code>' + esc(f.path) + '</code> +' + f.add + ' −' + f.del, 'evidence|diff|f:' + f.path, '', true); });
      if (n === 5) { rel += go('Checks', 'evidence|checks'); if (v.scenario === 'interrupted') rel += go('Resume or restart?', 'decisions|resume-or-restart'); }
      if (n === 6) rel += go('Independent review', 'evidence|review');
      if (n === 7) rel += go('Candidate ' + r.branch + ' at ' + r.commit, 'evidence|diff', '', false);
      var stopped = s.state === 'stopped' ? '<div class="c05-box bad" style="margin-top:14px"><b>Where it stopped</b>' + esc(r.lastRecorded.text) + ' <span class="c05-dim">' + esc(r.cause) + '</span></div>' : '';
      return { kind: 'leaf', title: 'Step ' + n + ': ' + s.short, sub: STATE[s.state][0], html: leaf('Run ' + r.num + ', step ' + n + ' of 7', s.label, '<p style="margin-top:12px">' + pill(s.state) + '</p>' + stepNav(v.steps, n, 'run|steps|step:') + '<p class="c05-lede">' + esc(s.note) + '</p>' + stopped +
        '<div class="c05-two">' + sec('Recorded in this step', evs.length ? evs.map(function (e) { return '<div class="c05-ev"><time>' + esc(e.at) + '</time><span>' + esc(e.text) + '</span></div>'; }).join('') : '<p class="c05-dim">Nothing recorded for this step. ' + (s.state === 'notreached' ? 'The run stopped before it.' : 'It has not started.') + '</p>') + (rel ? sec('Related', rel) : '') + '</div>') };
    }
    function eventLeaf(key, v) {
      var t = +key.split(':')[1], i = -1; v.run.events.forEach(function (e, k) { if (e.t === t) i = k; });
      if (i < 0) return null;
      var e = v.run.events[i], p = v.run.events[i - 1], nx = v.run.events[i + 1];
      return { kind: 'leaf', title: e.at + ' ' + e.kind, sub: 'step ' + e.step, html: leaf('Run ' + v.run.num + ', event ' + (i + 1) + ' of ' + v.run.events.length, e.text, '<div style="margin-top:14px">' + '<div class="c05-kv"><span>Recorded at</span><div>' + esc(e.at) + ' into the run</div></div><div class="c05-kv"><span>During</span><div>Step ' + e.step + ': ' + esc(v.steps[e.step - 1].label) + '</div></div><div class="c05-kv"><span>Kind</span><div>' + esc(e.kind) + '</div></div></div>' +
        sec('Go to', go('Step ' + e.step, 'run|steps|step:' + e.step) + (p ? go('Before: ' + clip(p.text, 46), 'run|events|ev:' + p.t) : '') + (nx ? go('After: ' + clip(nx.text, 46), 'run|events|ev:' + nx.t) : ''))) };
    }
    function numbersLeaf(v) {
      return { kind: 'leaf', title: 'Numbers', sub: 'run ' + v.run.num, html: leaf('Run ' + v.run.num, 'What the runner reports', '<p class="c05-lede c05-dim">Anything the runner does not report is marked n/a with the reason. It is never shown as zero.</p><div class="c05-tiles2" style="margin-top:16px">' + v.metrics.map(function (m) {
        var val = m.key === 'elapsed' ? '<span data-rf="elapsed">' + esc(m.value) + '</span>' : ui.metricValue(m);
        return '<div class="c05-tile' + (m.available ? '' : ' is-na') + '"><span class="c05-tk">' + esc(m.label) + '</span><span class="c05-tv">' + val + '</span><span class="c05-tw">' + esc(m.available ? (m.note || '') : m.reason) + '</span></div>'; }).join('') + '</div>') };
    }
    function olderStepLeaf(key, v) {
      var n = +key.split(':')[1], o = v.older, s = o.steps[n - 1]; if (!s) return null;
      var evs = o.events.filter(function (e) { return (e.t <= 12 ? 1 : (e.t <= 95 ? 2 : 3)) === n; });
      var d = o.diff;
      var diffH = '<div class="rf-diff"><div class="rf-diff-head"><span class="rf-diff-status">Edited</span><code>' + esc(d.path) + '</code><span class="rf-diff-stat"><b class="a">+' + d.add + '</b> <b class="d">−' + d.del + '</b></span><span class="rf-diff-partial">half a change</span></div>' + d.lines.map(function (l) { return '<div class="rf-dl ' + (l[0] === '+' ? 'add' : (l[0] === '-' ? 'del' : 'ctx')) + '"><i></i><b>' + (l[0] === ' ' ? '' : l[0]) + '</b><code>' + esc(l[1]) + '</code></div>'; }).join('') + '</div>';
      var body = '<p style="margin-top:12px">' + pill(s.state) + '</p>' + stepNav(o.steps, n, 'run|older|ostep:');
      if (n === 3) body += '<div class="c05-box bad" style="margin-top:14px"><b>Why it stopped</b>' + esc(o.cause) + '<div class="c05-dim" style="margin-top:4px">Last recorded: ' + esc(o.lastRecorded) + '. Elapsed ' + esc(o.elapsedText) + ' with ' + esc(o.model.name) + '.</div></div>';
      else body += '<p class="c05-lede">' + (n < 3 ? 'Completed before the run stopped.' : 'Not reached. The run stopped at step 3.') + '</p>';
      body += '<div class="c05-two">' + sec('Recorded in this step', evs.length ? evs.map(function (e) { return '<div class="c05-ev"><time>' + esc(RF.fmt.clock(e.t * 1000)) + '</time><span>' + esc(e.text) + '</span></div>'; }).join('') : '<p class="c05-dim">Nothing recorded.</p>') +
        (n === 3 ? sec('Left behind', '<p class="c05-dim" style="margin:0 0 8px">' + esc(o.evidence) + '</p>' + go('What to do with #41', 'decisions|resume-41')) : '') + '</div>';
      if (n === 3) body += sec('Half a change to ' + d.path, diffH);
      return { kind: 'leaf', title: 'Step ' + n + ': ' + s.short, sub: STATE[s.state][0], html: leaf('Older run ' + o.num + ', ' + o.stoppedAgo, s.label, body) };
    }

    function evList(v) {
      var e = v.evidence, pr = e.proof, cs = e.checks.candidate;
      return { kind: 'list', layout: 'cards', title: 'Evidence', sub: 'against main ' + v.project.baseCommit, lead:
        '<div><p class="c05-lead-k">Verdict</p><h2>' + esc(e.verdict.text) + '</h2><p class="c05-dim">Compared with main at ' + esc(v.project.baseCommit) + '. Nothing here changes main.</p></div><div>' + go('The decision waiting for you', 'decisions|' + v.decision.id, 'is-need') + '</div>',
      rows: [
        R('checks', 'Checks', { ic: icon(cs.status === 'pass' ? 'check' : 'dashed', 18), fact: e.checks.base.label + '. Candidate: ' + cs.label, tag: cs.status === 'pass' ? '52 of 52' : (cs.status === 'pending' ? 'not run yet' : 'not run'), tone: cs.status === 'pass' ? 'done' : '' }),
        R('diff', 'Diff', { ic: icon('diff', 18), fact: v.diff.note, tag: v.diff.totals.files + ' of 6 files', more: '<span class="c05-mini">+' + v.diff.totals.add + ' −' + v.diff.totals.del + '</span>' }),
        R('proof', 'Proof of fix', { ic: icon('evidence', 18), fact: 'On main: ' + pr.before.detail.split(' at ')[0] + '. On candidate: ' + pr.after.detail, tag: pr.statusLabel.toLowerCase(), tone: pr.status === 'demonstrated' ? 'done' : '' }),
        R('behaviour', 'Behaviour', { ic: icon('eye', 18), fact: e.behavior.after ? 'A full sailing: error 500 on main, a waitlist place on the candidate.' : 'On main: error 500. On the candidate: ' + e.behavior.afterNote.toLowerCase(), tag: e.behavior.after ? 'before and after' : 'before only' }),
        R('review', 'Independent review', { ic: icon('eye', 18), fact: e.review.caveat ? 'Caveat: ' + e.review.caveat.split('.')[0] + '.' : 'Review by ' + e.review.reviewer + ' has not started.', tag: e.review.caveat ? 'caveat' : e.review.statusLabel.toLowerCase() })
      ] };
    }
    function checksList(v) {
      var e = v.evidence;
      return { kind: 'list', layout: 'rows', title: 'Checks', sub: '8 of ' + e.checks.candidate.total + ' shown', auto: 'tc:' + 1, rows: e.tests.map(function (t, i) {
        var st = t.candidate === 'pass' ? 'pass' : (t.proof ? 'fail' : 'na');
        return R('tc:' + i, t.name, { ic: '<span class="c05-num s-' + (t.candidate === 'pass' ? 'pass' : 'na') + '">' + (t.candidate === 'pass' ? '✓' : '·') + '</span>', fact: 'main: ' + (t.base === 'na' ? 'did not exist' : candText(t.base).toLowerCase()) + (t.isNew ? ', new test' : ''), wtag: t.candidate === 'pass' ? 'pass' : candText(t.candidate).toLowerCase() }); }) };
    }
    function testLeaf(key, v) {
      var i = +key.split(':')[1], e = v.evidence, t = e.tests[i]; if (!t) return null;
      return { kind: 'leaf', title: t.name, sub: candText(t.candidate), html: leaf(t.file + (t.isNew ? ', new test' : ''), '<code>' + esc(t.name) + '</code>', '<div class="c05-two" style="margin-top:16px"><div class="c05-box ' + (t.base === 'fail' ? 'bad' : (t.base === 'pass' ? 'good' : 'dash')) + '"><b>On main (a41c9e2)</b>' + esc(t.base === 'na' ? 'Did not exist on main.' : candText(t.base)) + (t.baseMessage ? '<div class="c05-dim" style="margin-top:4px"><code>' + esc(t.baseMessage) + '</code></div>' : '') + '</div>' +
        '<div class="c05-box ' + (t.candidate === 'pass' ? 'good' : 'dash') + '"><b>On the candidate</b>' + esc(candText(t.candidate)) + '<div class="c05-dim" style="margin-top:4px">' + esc(t.candidate === 'pass' ? 'Passed in the 52-check run.' : (t.candidate === 'pending' ? 'Not run yet. Checks start at step 5.' : 'Not run. The checks never finished.')) + '</div></div></div>' +
        (t.proof ? sec('Why this one matters', '<p>This is the proof test. It fails on main and has to pass on the candidate before the fix counts as demonstrated.</p>' + go('Proof of fix', 'evidence|proof')) : '') + sec('Whole run', '<p class="c05-dim" style="margin:0 0 8px">' + esc(e.checks.base.label) + '. ' + esc(e.checks.candidate.label) + '</p>'), true) };
    }
    function diffList(v) {
      var rows = v.diff.files.map(function (f) { return R('f:' + f.path, baseName(f.path), { ic: '<span class="c05-fl s-' + f.status + '">' + f.status + '</span>', fact: dirOf(f.path) + '/' + (f.complete === false ? ', unfinished' : ''), tag: '+' + f.add + ' −' + f.del }); })
        .concat(v.diff.planned.map(function (p) { return R('f:' + p.path, baseName(p.path), { ic: '<span class="c05-fl s-planned">…</span>', fact: dirOf(p.path) + '/, not written yet', tag: 'planned' }); }));
      return { kind: 'list', layout: 'rows', title: 'Diff', sub: v.diff.totals.files + ' written, ' + v.diff.planned.length + ' planned', auto: rows[0].key, rows: rows };
    }
    function diffLeaf(key, v) {
      var pth = key.slice(2), f = findBy(v.diff.files, 'path', pth), pl = findBy(v.diff.planned, 'path', pth);
      if (!f && !pl) return null;
      if (!f) return { kind: 'leaf', title: baseName(pth), sub: 'planned', html: leaf('Planned file', '<code>' + esc(pth) + '</code>', '<div class="c05-box dash" style="margin-top:16px"><b>Not written yet</b>The plan includes this file. ' + (v.scenario === 'interrupted' ? 'The runner stopped before it was written.' : 'The run has not reached it.') + ' Nothing is shown rather than an empty diff.</div>', true) };
      var sk = {}; f.hunks.forEach(function (h) { h.skills.forEach(function (s) { sk[s] = 1; }); });
      var chips = '<div class="c05-focusrow"><span class="c05-dim">Highlight what a skill shaped:</span>' + v.skills.filter(function (s) { return sk[s.id]; }).map(function (s) { return '<button type="button" data-c05-focus="' + esc(s.id) + '" aria-pressed="' + (skillFocus === s.id) + '"><span class="rf-skill-mono">' + esc(s.mono) + '</span>' + esc(s.name) + '</button>'; }).join('') + '</div>';
      return { kind: 'leaf', title: baseName(pth), sub: '+' + f.add + ' −' + f.del, html: leaf((f.status === 'A' ? 'New file' : 'Edited file') + ', ' + f.hunks.length + (f.hunks.length === 1 ? ' hunk' : ' hunks'), '<code>' + esc(pth) + '</code>', '<div style="margin-top:14px">' + chips + ui.diff(f, { why: true, view: v, highlight: skillFocus }) + '</div>', true) };
    }
    function proofLeaf(v) {
      var p = v.evidence.proof;
      return { kind: 'leaf', title: 'Proof of fix', sub: p.statusLabel, html: leaf('Bug fix, ' + p.statusLabel.toLowerCase(), 'Proof of fix: ' + p.statusLabel, '<p class="c05-lede"><code>' + esc(p.test) + '</code></p><div class="c05-two" style="margin-top:16px"><div class="c05-box bad"><b>On main: recorded</b>' + esc(p.before.detail) + '</div>' +
        '<div class="c05-box ' + (p.after.recorded ? 'good' : 'dash') + '"><b>On the candidate: ' + (p.after.recorded ? 'recorded' : 'not recorded') + '</b>' + esc(p.after.detail) + '</div></div>' +
        '<p class="c05-dim" style="margin-top:14px">' + (p.status === 'demonstrated' ? 'The same test fails before the change and passes after it.' : 'Half the proof exists. Without the second half this is not evidence that the fix works.') + '</p>' + sec('Related', go('The test in Checks', 'evidence|checks|tc:1') + go('Step 3: write the failing test', 'run|steps|step:3'))) };
    }
    function behaviourLeaf(v) {
      var b = v.evidence.behavior;
      return { kind: 'leaf', title: 'Behaviour', sub: b.after ? 'before and after' : 'before only', html: leaf('What a traveler sees', 'Same booking, before and after', '<p class="c05-lede c05-dim">' + esc(b.request) + '</p><div class="c05-two" style="margin-top:16px"><div class="c05-box bad"><b>' + esc(b.before.label) + ': ' + esc(b.before.headline) + '</b>' + b.before.lines.map(function (x) { return '<div>' + esc(x) + '</div>'; }).join('') + '</div>' +
        (b.after ? '<div class="c05-box good"><b>' + esc(b.after.label) + ': ' + esc(b.after.headline) + '</b>' + b.after.lines.map(function (x) { return '<div>' + esc(x) + '</div>'; }).join('') + '</div>' : '<div class="c05-box dash"><b>On the candidate: not recorded</b>' + esc(b.afterNote) + '</div>') + '</div>') };
    }
    function reviewLeaf(v) {
      var e = v.evidence, rv = e.review;
      return { kind: 'leaf', title: 'Independent review', sub: rv.statusLabel, html: leaf('Reviewer ' + rv.reviewer + ', not the model that wrote the change', 'Review: ' + rv.statusLabel, (rv.caveat ? '<div class="c05-box need" style="margin-top:14px"><b>The caveat</b>' + esc(rv.caveat) + '</div>' : '<div class="c05-box dash" style="margin-top:14px"><b>Not started</b>The review runs at step 6 and has not begun, so there is nothing to read yet.</div>') +
        '<div class="c05-two">' + sec('Scope and safety', '<p>' + esc(e.scope.label) + '</p><p>' + esc(e.safety.label) + '</p>') + sec('Rule', '<p>' + esc(v.models.reviewerRule) + '</p>' + go('Reviewer in Model', 'model|quill-m')) + '</div>') };
    }

    function needsFor(d, v) {
      var cs = v.evidence.checks.candidate.status, ct = cs === 'pass' ? 'Checks: 52 of 52 pass' : 'Checks: not run';
      return ({
        'confirm-waitlist': [['Run: step 4, writing waitlist.py', 'run|steps|step:4'], ['Diff so far: ' + v.diff.totals.files + ' of 6 files', 'evidence|diff'], ['Proof: before is recorded', 'evidence|proof']],
        'resume-or-restart': [['Where it stopped: step 5', 'run|steps|step:5'], ['Diff: 6 files, unverified', 'evidence|diff'], [ct, 'evidence|checks']],
        'accept-candidate': [[ct, 'evidence|checks'], ['Proof of fix: demonstrated', 'evidence|proof'], ['Review and its caveat', 'evidence|review'], ['Diff: 6 files', 'evidence|diff']],
        'resume-41': [['Run #41: where it stopped', 'run|older|ostep:3'], ['The half change to fares.py', 'project|files|dir:booking|file:booking/fares.py']],
        'save-note': [['Rejected approaches in Notes', 'project|notes']]
      })[d.id] || [];
    }
    function decList(v) {
      return { kind: 'list', layout: 'cards', title: 'Decisions', sub: v.pendingCount + ' waiting for you', rows: v.decisions.map(function (d, i) {
        return R(d.id, d.question, { ic: icon('decision', 18), factHtml: '<span class="c05-nw">' + esc(pri(d)) + '. </span>' + esc((d.blocking ? 'Blocking: ' : 'Not blocking: ') + d.due), wtag: pri(d), tone: d.answered ? 'done' : (d.priority === 'later' ? '' : 'need'), span: i === 0, more: '<div class="c05-dim" style="margin-bottom:2px">' + esc(d.why) + '</div>' + optButtons(d) }); }) };
    }
    function decLeaf(key, v) {
      var d = findBy(v.decisions, 'id', key); if (!d) return null;
      var nd = needsFor(d, v);
      return { kind: 'leaf', title: SHORT[d.id] || 'Decision', sub: pri(d), html: leaf((d.blocking ? 'Blocking' : 'Not blocking') + ', ' + d.due, d.question, '<p class="c05-lede c05-dim" style="margin-top:8px">' + esc(d.why) + '</p><div data-rf="decision-full" style="max-width:640px;margin-top:6px">' + ui.checklist(d) + ui.options(d) + '</div>' +
        (nd.length ? sec('Evidence this decision needs', nd.map(function (x) { return go(x[0], x[1]); }).join('')) : '') + '<p class="c05-dim" style="margin-top:20px;font-size:12.5px">' + esc(ctx.copy.sim) + '</p>') };
    }

    function modelList(v) {
      var m = v.models;
      return { kind: 'list', layout: 'cards', title: 'Model', sub: 'run ' + v.run.num + ' keeps ' + m.active.name, lead: '<div><p class="c05-lead-k">Selected</p><h2>' + esc(m.active.name) + ' writes, ' + esc(m.reviewer.name) + ' reviews</h2><p class="c05-dim">' + esc(m.note) + ' ' + esc(m.reviewerRule) + '</p></div><div></div>',
        rows: m.list.map(function (x) {
          var role = x.id === m.active.id ? 'writes run ' + v.run.num : (x.id === m.reviewer.id ? 'reviews run ' + v.run.num : (x.id === m.next.id ? 'next run' : x.size));
          return R(x.id, x.name, { ic: icon('model', 18), fact: x.blurb, tag: role, more: '<button type="button" class="c05-opt' + (x.id === m.next.id ? ' is-rec' : '') + '" data-act="model-pick" data-model="' + esc(x.id) + '"' + (x.roles.indexOf('implement') < 0 ? ' aria-disabled="true"' : '') + '>' + (x.id === m.next.id ? 'Selected for next run' : 'Use for next run') + '</button>' }); }) };
    }
    function bars(n) { var o = ''; for (var i = 1; i <= 5; i++) o += '<i class="' + (i <= n ? 'on' : '') + '"></i>'; return '<span class="c05-bars" aria-label="' + n + ' of 5">' + o + '</span>'; }
    function modelLeaf(key, v) {
      var m = v.models, x = findBy(m.list, 'id', key); if (!x) return null;
      var can = x.roles.indexOf('implement') >= 0;
      return { kind: 'leaf', title: x.name, sub: x.size, html: leaf(x.size + ', ' + x.context + ' of context', x.name, '<p class="c05-lede">' + esc(x.blurb) + '</p><div style="margin-top:12px;max-width:520px"><div class="c05-kv"><span>Roles</span><div>' + (x.roles.indexOf('implement') >= 0 ? 'Writes changes' : 'Does not write changes') + (x.roles.indexOf('review') >= 0 ? ', reviews' : '') + '</div></div><div class="c05-kv"><span>Pace</span><div>' + esc(x.pace) + '</div></div><div class="c05-kv"><span>Speed</span><div>' + bars(x.speed) + '</div></div><div class="c05-kv"><span>Depth</span><div>' + bars(x.depth) + '</div></div><div class="c05-kv"><span>Token use, cost</span><div>' + ui.unavailable('This runner does not report token usage.') + ' This runner does not report them.</div></div></div>' +
        sec('Next run', '<p style="margin:0 0 10px">' + esc(m.note) + '</p><button type="button" class="c05-opt' + (x.id === m.next.id ? ' is-rec' : '') + '" data-act="model-pick" data-model="' + esc(x.id) + '"' + (can ? '' : ' aria-disabled="true"') + '>' + (x.id === m.next.id ? 'Selected for next run' : (can ? 'Use for next run' : 'Review model: cannot write')) + '</button><p class="c05-dim" style="margin-top:10px">' + esc(m.reviewerRule) + ' Changing it never touches run ' + esc(v.run.num) + '.</p>')) };
    }

    function skillList(v) {
      var rows = [];
      v.skills.forEach(function (s) { rows.push(R(s.id, s.name, { ic: '<span class="c05-mono ' + (s.applied ? 'is-ap' : 'is-av') + '">' + esc(s.mono) + '</span>', fact: s.short, tag: !s.applied && s.queued ? 'queued' : '', group: s.applied ? 'Applied to run ' + v.run.num : 'Available, not applied', more: esc(s.applied ? s.did : s.contributes) })); });
      return { kind: 'list', layout: 'cards', title: 'Skills', sub: rows.filter(function (r) { return /^Applied/.test(r.group); }).length + ' applied, ' + rows.filter(function (r) { return !/^Applied/.test(r.group); }).length + ' available', rows: rows };
    }
    function skillLeaf(key, v) {
      var s = findBy(v.skills, 'id', key); if (!s) return null;
      var hs = [];
      v.diff.files.forEach(function (f) { f.hunks.forEach(function (h) { if (h.skills.indexOf(s.id) >= 0) hs.push({ f: f, h: h }); }); });
      return { kind: 'leaf', title: s.name, sub: s.applied ? 'applied' : 'available', html: leaf(s.applied ? 'Applied to run ' + v.run.num : 'Available, not applied to this run', s.name, '<div data-rf="skill-desc" data-skill="' + esc(s.id) + '">' + '<p class="c05-lede">' + esc(s.contributes) + '</p></div>' + sec(s.applied ? 'In this run' : 'In this run', '<p>' + esc(s.did) + '</p>') +
        sec('Where it shaped the diff', hs.length ? hs.map(function (x) { return go('<code>' + esc(baseName(x.f.path)) + '</code> ' + esc(x.h.header) + ' +' + x.h.add + ' −' + x.h.del + '<span class="c05-dim"> ' + esc(x.h.why.split('. ')[0]) + '</span>', 'evidence|diff|f:' + x.f.path + '#' + s.id, '', true); }).join('') : '<p class="c05-dim">' + (s.applied ? 'No hunk written so far carries this skill.' : 'Not applied, so it has shaped nothing in this run.') + '</p>') +
        sec('Next run', '<button type="button" class="c05-opt" data-act="skill-queue" data-skill="' + esc(s.id) + '">' + (s.queued ? 'Remove from next run' : 'Add to next run') + '</button><p class="c05-dim" style="margin-top:8px">Run ' + esc(v.run.num) + ' keeps the skills it started with.</p>')) };
    }

    function projList(v) {
      var ch = v.files.filter(function (f) { return f.status === 'M' || f.status === 'A'; }).length;
      var kinds = {}; v.notes.forEach(function (n) { kinds[n.kind] = (kinds[n.kind] || 0) + 1; });
      return { kind: 'list', layout: 'cards', title: 'Project', sub: v.project.name, lead: '<div><p class="c05-lead-k">' + esc(v.project.name) + ', ' + esc(v.project.language) + '</p><h2>' + esc(v.brief.goal) + '</h2><p class="c05-dim">' + esc(v.project.tagline) + '. Base is main at ' + esc(v.project.baseCommit) + ', ' + v.project.baseChecks + ' checks pass.</p></div><div></div>', rows: [
        R('brief', 'Brief', { ic: icon('file', 18), fact: v.brief.request, tag: v.brief.done.length + ' done-when', more: '' }),
        R('notes', 'Notes', { ic: icon('pin', 18), fact: v.notes.length + ' notes: ' + (kinds.fact || 0) + ' facts, ' + (kinds.hypothesis || 0) + ' unverified, ' + (kinds.rejected || 0) + ' rejected approach, ' + (kinds.issue || 0) + ' known issue.', tag: 'facts apart' }),
        R('files', 'Files', { ic: icon('folder', 18), fact: v.files.length + ' files. Run #42 has written ' + ch + ' of 6.', tag: ch + ' changed' })
      ] };
    }
    function briefLeaf(v) {
      var b = v.brief;
      function ul(a) { return '<ul class="c05-ul">' + a.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul>'; }
      return { kind: 'leaf', title: 'Brief', sub: 'what was asked', html: leaf('What was asked', b.request, '<div class="c05-two">' + sec('Goal', '<p style="margin-top:0">' + esc(b.goal) + '</p>') + sec('Constraints', ul(b.constraints)) + sec('Conventions', ul(b.conventions)) + sec('Done when', ul(b.done)) + '</div>') };
    }
    function notesLeaf(v) {
      var G = [['fact', 'Facts', 'Verified in the code or the tests.'], ['hypothesis', 'Hypotheses', 'Not verified. Treat as a guess.'], ['rejected', 'Rejected approaches', 'Tried or considered, and set aside.'], ['preference', 'Preferences', ''], ['issue', 'Known issues', 'Not caused by runs.']];
      return { kind: 'leaf', title: 'Notes', sub: v.notes.length + ' notes', html: leaf('Project memory', 'What the project already knows', '<div class="c05-two">' + G.map(function (g) {
        var ns = v.notes.filter(function (n) { return n.kind === g[0]; }); if (!ns.length) return '';
        return sec(g[1], (g[2] ? '<p class="c05-dim" style="margin:0 0 6px">' + g[2] + '</p>' : '') + '<ul class="c05-ul c05-notes">' + ns.map(function (n) { return '<li class="' + (n.kind === 'hypothesis' ? 'hyp' : '') + '">' + esc(n.text) + '<small>' + esc(n.source) + '</small></li>'; }).join('') + '</ul>'); }).join('') + '</div>') };
    }
    function dirsList(v) {
      var ds = ['booking', 'tests', 'docs', '(root)'];
      return { kind: 'list', layout: 'rows', title: 'Files', sub: v.files.length + ' files in 4 places', rows: ds.map(function (d) {
        var fs = v.files.filter(function (f) { return dirOf(f.path) === d; }), ch = fs.filter(function (f) { return f.status === 'M' || f.status === 'A'; }).length;
        return R('dir:' + d, d === '(root)' ? 'Repository root' : d + '/', { ic: icon('folder', 18), fact: fs.length + (fs.length === 1 ? ' file' : ' files'), tag: ch ? ch + ' changed' : 'untouched' }); }) };
    }
    function filesList(d, v) {
      var fs = v.files.filter(function (f) { return dirOf(f.path) === d; }); if (!fs.length) return null;
      return { kind: 'list', layout: 'rows', noAuto: true, title: d === '(root)' ? 'Repository root' : d + '/', sub: fs.length + ' files, pick one', rows: fs.map(function (f) {
        var st = f.status || '';
        return R('file:' + f.path, baseName(f.path), { ic: '<span class="c05-fl s-' + (st || 'x') + '">' + ({ M: 'M', A: 'A', planned: '…', older: '41', '': '' }[st] || '') + '</span>', fact: f.isNew ? 'new file' : f.loc + ' lines' + (f.note ? '. ' + f.note : ''), tag: st === 'M' || st === 'A' ? '+' + f.add + ' −' + f.del : (st === 'planned' ? 'planned' : (st === 'older' ? 'run #41' : '')) }); }) };
    }
    function fileLeaf(pth, v) {
      var f = findBy(v.files, 'path', pth); if (!f) return null;
      var df = findBy(v.diff.files, 'path', pth), body, o = v.older.diff;
      if (df) body = '<div style="margin-top:14px">' + ui.diff(df, { why: true, view: v }) + '</div>';
      else if (f.status === 'planned') body = '<div class="c05-box dash" style="margin-top:16px"><b>Planned, not written yet</b>Run ' + esc(v.run.num) + ' intends to change this file but has not.</div>';
      else if (f.status === 'older') body = '<div class="c05-box bad" style="margin-top:16px"><b>Half a change from run #41</b>' + esc(v.older.title) + ' stopped at step 3 and left this edit behind.</div>' + go('Run #41, step 3', 'run|older|ostep:3') + '<div class="rf-diff"><div class="rf-diff-head"><code>' + esc(o.path) + '</code><span class="rf-diff-stat"><b class="a">+' + o.add + '</b> <b class="d">−' + o.del + '</b></span></div>' + o.lines.map(function (l) { return '<div class="rf-dl ' + (l[0] === '+' ? 'add' : (l[0] === '-' ? 'del' : 'ctx')) + '"><i></i><b>' + (l[0] === ' ' ? '' : l[0]) + '</b><code>' + esc(l[1]) + '</code></div>'; }).join('') + '</div>';
      else body = '<div class="c05-box dash" style="margin-top:16px"><b>Untouched by run ' + esc(v.run.num) + '</b>' + (f.note ? esc(f.note) : 'No change here, in the diff or in the plan.') + '</div>';
      return { kind: 'leaf', title: baseName(pth), sub: ({ M: 'edited', A: 'new in this run', planned: 'planned', older: 'half-edited by #41' }[f.status] || 'untouched by this run'), html: leaf((f.isNew ? 'New file' : f.loc + ' lines') + (f.status ? ', ' + ({ M: 'edited', A: 'new in this run', planned: 'planned', older: 'half-edited by run #41' }[f.status]) : ''), '<code>' + esc(pth) + '</code>', body, true) };
    }
    function chatLeaf(v) {
      return { kind: 'leaf', title: 'Chat', sub: v.chat.messages.length + ' messages', patch: true, html: '<div class="c05-chat"><div class="c05-chat-t" data-c05-thread></div><div><form class="rf-chatform" data-act="chat-form" autocomplete="off"><input name="msg" type="text" placeholder="Ask RockFlow about this run" aria-label="Message"><button type="submit" class="rf-sendbtn" aria-label="Send">' + icon('send', 15) + '</button></form><p class="c05-chat-n">Replies are simulated; no model is called. Esc closes the chat, and the project reads the same without it.</p></div></div>' };
    }

    var MOD = {
      run: function (p, v) { var a = p[1], k = p[2];
        if (p.length === 1) return runList(v);
        if (p.length === 2) return { steps: stepsList, events: eventsList, numbers: numbersLeaf, older: olderList }[a] ? { steps: stepsList, events: eventsList, numbers: numbersLeaf, older: olderList }[a](v) : null;
        if (p.length === 3) return a === 'steps' ? stepLeaf(k, v) : (a === 'events' ? eventLeaf(k, v) : (a === 'older' ? olderStepLeaf(k, v) : null));
        return null; },
      evidence: function (p, v) { var a = p[1], k = p[2];
        if (p.length === 1) return evList(v);
        if (p.length === 2) return { checks: checksList, diff: diffList, proof: proofLeaf, behaviour: behaviourLeaf, review: reviewLeaf }[a] ? { checks: checksList, diff: diffList, proof: proofLeaf, behaviour: behaviourLeaf, review: reviewLeaf }[a](v) : null;
        if (p.length === 3) return a === 'checks' ? testLeaf(k, v) : (a === 'diff' ? diffLeaf(k, v) : null);
        return null; },
      decisions: function (p, v) { return p.length === 1 ? decList(v) : (p.length === 2 ? decLeaf(p[1], v) : null); },
      model: function (p, v) { return p.length === 1 ? modelList(v) : (p.length === 2 ? modelLeaf(p[1], v) : null); },
      skills: function (p, v) { return p.length === 1 ? skillList(v) : (p.length === 2 ? skillLeaf(p[1], v) : null); },
      chat: function (p, v) { return p.length === 1 ? chatLeaf(v) : null; },
      project: function (p, v) { var a = p[1];
        if (p.length === 1) return projList(v);
        if (p.length === 2) return a === 'brief' ? briefLeaf(v) : (a === 'notes' ? notesLeaf(v) : (a === 'files' ? dirsList(v) : null));
        if (a !== 'files') return null;
        if (p.length === 3) return /^dir:/.test(p[2]) ? filesList(p[2].slice(4), v) : null;
        if (p.length === 4) return /^file:/.test(p[3]) ? fileLeaf(p[3].slice(5), v) : null;
        return null; }
    };
    function colSpec(p, v) { var s = p.length ? (MOD[p[0]] ? MOD[p[0]](p, v) : null) : indexSpec(v); if (s) s.id = p.join('|'); return s; }

    /* ---------- path logic ---------- */
    function remember(old) { old.forEach(function (k, j) { lastKey[old.slice(0, j).join('|')] = k; }); }
    function autodescend(p, v) {
      for (var guard = 0; guard < 4; guard++) {
        var s = colSpec(p, v); if (!s || s.kind !== 'list' || s.layout !== 'rows' || s.noAuto || !s.rows.length) break;
        var k = lastKey[p.join('|')]; if (!k || !s.rows.some(function (r) { return r.key === k; })) k = s.auto && s.rows.some(function (r) { return r.key === s.auto; }) ? s.auto : s.rows[0].key;
        p = p.concat(k);
      }
      return p;
    }
    function validate(v) {
      var cut = false;
      for (var j = 0; j < path.length; j++) {
        var s = colSpec(path.slice(0, j), v);
        if (!s || s.kind !== 'list' || !s.rows.some(function (r) { return r.key === path[j]; })) { path = path.slice(0, j); cut = true; break; }
      }
      while (path.length && !colSpec(path, v)) { path.pop(); cut = true; }
      if (cut) path = autodescend(path, v);
    }
    function setPath(p, focus, noAuto) {      // noAuto: climbing back must not re-open the column you just closed
      remember(path); var v = ctx.view(); legendGone = true;
      path = noAuto ? p : autodescend(p, v); pendingFocus = focus || null; render(v); keepFocus();
    }
    function keepFocus() {      // a clicked control may have been replaced by the new column; keep keys flowing to the concept
      if (ctx.static) return;
      var a = root.getRootNode().activeElement;
      if (!a || a === root || !root.contains(a)) { var c = root.querySelector('.c05-col:last-child .c05-leaf, .c05-col:last-child [data-c05-row]'); if (a && a.closest && a.closest('.rf-pop')) return; ctx.focus(); }
    }
    function climbTo(j) { if (j < path.length) setPath(path.slice(0, j), { col: Math.max(0, j - 1), key: j ? path[j - 1] : path[0] }, true); }
    function goTo(p) {
      var last = p[p.length - 1], h = (last || '').indexOf('#');
      if (h > 0) { skillFocus = last.slice(h + 1); p[p.length - 1] = last.slice(0, h); }
      setPath(p, { col: Math.max(0, p.length - 1), key: p[p.length - 1] });
    }
    function clickRow(j, key) {
      if (j < path.length && path[j] === key) { if (path.length > j + 1) setPath(path.slice(0, j + 1), { col: j, key: key }, true); else focusRow(j, key); }   // selected row: collapse everything deeper than its child
      else setPath(path.slice(0, j).concat(key), { col: j, key: key });
    }

    /* ---------- rendering ---------- */
    function rowHtml(r, j, sel, tab) {
      var on = r.key === sel, longTag = r.tag && r.tag.length > 10;
      return '<div class="c05-row' + (on ? ' is-sel' : '') + (r.tone ? ' t-' + r.tone : '') + (r.dashed ? ' is-dashed' : '') + (r.span ? ' span' : '') + (r.cls || '') + '">' +
        '<button type="button" class="c05-rowbtn" data-c05-row="' + j + '" data-key="' + esc(r.key) + '" tabindex="' + (r.key === tab ? 0 : -1) + '"' + (on ? ' aria-current="true"' : '') + ' title="' + esc(r.label) + '"' + (r.attrs || '') + '>' +
        '<span class="c05-r-ic">' + (r.ic || '') + '</span><span class="c05-r-main"><b class="c05-r-l">' + esc(r.label).replace(/_/g, '_<wbr>') + '</b>' + (longTag ? '<span class="c05-r-tag c05-tl">' + esc(r.tag) + '</span>' : '') + (r.fact || r.factHtml ? '<span class="c05-r-f">' + (r.factHtml || esc(r.fact)) + '</span>' : '') + '</span>' +
        (r.tag ? '<span class="c05-r-tag' + (longTag ? ' c05-wo' : '') + '">' + esc(r.tag) + '</span>' : '') + (r.wtag ? '<span class="c05-r-tag c05-wo">' + esc(r.wtag) + '</span>' : '') + (r.badge ? '<span class="c05-r-bd">' + esc(r.badge) + '</span>' : '') + '</button>' + (r.more ? '<div class="c05-more' + (r.keep ? ' c05-keep' : '') + '">' + r.more + '</div>' : '') + '</div>';
    }
    function bodyHtml(s, j) {
      if (s.kind === 'leaf') return s.html;
      var sel = path[j], tab = sel || (lastKey[s.id] && s.rows.some(function (r) { return r.key === lastKey[s.id]; }) ? lastKey[s.id] : s.rows[0].key), grp = null, out = '';
      s.rows.forEach(function (r) { if (r.group && r.group !== grp) { grp = r.group; out += '<div class="c05-grp">' + esc(grp) + '</div>'; } out += rowHtml(r, j, sel, tab); });
      return (s.lead ? '<div class="c05-lead">' + s.lead + '</div>' : '') + '<div class="c05-rows">' + out + '</div>' + (s.layout === 'cards' && !legendGone && (s.id === '' || s.id === 'run') ? gauge() : '');
    }
    function gauge() {
      var L = [['72', 'rail'], ['130', 'micro'], ['204', 'slim'], ['304', 'row']];
      return '<div class="c05-gauge" aria-hidden="true"><span class="c05-gk">How the path telescopes</span><div class="c05-gbar">' + L.map(function (x) { return '<span class="c05-gb" style="flex:0 0 ' + Math.round(+x[0] * .62) + 'px"><em>' + x[0] + 'px</em><i>' + x[1] + '</i></span>'; }).join('') + '<span class="c05-gb is-new"><em>the rest</em><i>newest</i></span></div>' +
        '<p>Click a card: this column steps down to 304px and a new one opens beside it. Click any narrowed column, or press Esc, to climb back.</p></div>';
    }
    function headHtml(s, j, N) {
      if (j === N) return '<div class="c05-head"><div class="c05-hx"><span class="c05-ht">' + esc(s.title) + '</span><span class="c05-hs">' + esc(s.sub || '') + '</span></div>' + (j > 0 ? '<button type="button" class="c05-back" data-c05-back title="Back one column (Left, Backspace or Esc)">' + icon('chevron-left', 14) + 'Back<kbd>Esc</kbd></button>' : '') + '</div>';
      var sr = s.rows && findBy(s.rows, 'key', path[j]);
      return '<button type="button" class="c05-head" data-c05-climb="' + j + '" tabindex="-1" title="Climb back to ' + esc(s.title) + '"><span class="c05-hx"><span class="c05-ht">' + esc(s.title) + '</span><span class="c05-hs is-sel">' + (sr ? esc(sr.label) : '') + '</span></span></button>';
    }
    function selOf(el) {      // a selector that finds the same control again after its column is redrawn
      var out = 'button';
      ['data-key', 'data-c05-row', 'data-c05-go', 'data-act', 'data-decision', 'data-option', 'data-model', 'data-skill', 'data-c05-focus', 'data-c05-back'].forEach(function (a) { if (el.hasAttribute(a)) out += '[' + a + '="' + String(el.getAttribute(a)).replace(/"/g, '\\"') + '"]'; });
      return out;
    }
    function activeInCol(el) { var a = root.getRootNode().activeElement; return a && el.contains(a) ? a : null; }
    function makeCol() {
      var el = ctx.doc.createElement('section'); el.className = 'c05-col'; el.setAttribute('role', 'group');
      el.innerHTML = '<div class="c05-in"><div class="c05-headw"></div><div class="c05-body"></div></div>';
      var inn = el.firstChild;
      return { el: el, inn: inn, head: inn.firstChild, body: inn.lastChild, id: null, html: '', hhtml: '' };
    }
    function patchChat(c, v) {
      var t = c.body.querySelector('[data-c05-thread]'); if (!t) return;
      var h = ui.chatThread(v), atEnd = t.scrollHeight - t.scrollTop - t.clientHeight < 40;
      if (t.__h !== h) { t.innerHTML = h; t.__h = h; if (atEnd || !t.__seen) t.scrollTop = t.scrollHeight; t.__seen = 1; }
    }
    function ensureVisible(c, r, tries) {      // keep a row inside its column's scroll area (strips do not scroll)
      if (!r || !c.el.parentNode || c.el.getAttribute('data-mode') === 'strip') return;
      var b = c.body; tries = tries || 0;
      if (!b.clientHeight) { if (tries < 5) ctx.after(120, function () { ensureVisible(c, r, tries + 1); }); return; }
      var top = r.offsetTop, h = r.offsetHeight;
      if (top < b.scrollTop + 4) b.scrollTop = Math.max(0, top - 8); else if (top + h > b.scrollTop + b.clientHeight - 4) b.scrollTop = top + h - b.clientHeight + 10;
    }
    function reveal(c) { ensureVisible(c, c.body.querySelector('.c05-row.is-sel')); }
    function layout() {
      var n = colEls.length; if (!n) return;
      var W = colsEl.clientWidth || ctx.size().w; if (!W) return;
      var lad = W < 1250 ? [272, 184, 118, 64] : [304, 204, 130, 72], used = 0, i;
      for (i = 0; i < n - 1; i++) used += lad[Math.min(n - 1 - i, 4) - 1];
      for (i = 0; i < n; i++) {
        var w = (i < n - 1 ? lad[Math.min(n - 1 - i, 4) - 1] : Math.max(300, W - used)) + 'px';
        colEls[i].el.style.width = w; colEls[i].inn.style.setProperty('--w', w);
      }
    }

    function render(v) {
      validate(v);
      var N = path.length, specs = [], j;
      for (j = 0; j <= N; j++) specs.push(colSpec(path.slice(0, j), v));
      var focusEl = activeInCol(root), fcol = focusEl && focusEl.closest ? focusEl.closest('.c05-col') : null, fi = fcol ? +fcol.getAttribute('data-i') : -1, fsel = focusEl && focusEl.tagName === 'BUTTON' ? selOf(focusEl) : '';
      while (colEls.length > N + 1) { var gone = colEls.pop(); gone.el.classList.add('is-leaving'); gone.el.style.width = '0px'; (function (g) { ctx.after(380, function () { if (g.el.parentNode) g.el.parentNode.removeChild(g.el); }); })(gone); }
      for (j = 0; j <= N; j++) if (!colEls[j]) { var nc = colEls[j] = makeCol(); nc.el.style.width = built ? '0px' : ''; colsEl.appendChild(nc.el); nc.el.offsetWidth; }
      layout();
      for (j = 0; j <= N; j++) {
        var c = colEls[j];
        var s = specs[j], d = N - j, mode = MODE[Math.min(d, 4)];
        c.el.setAttribute('data-i', j); c.el.setAttribute('data-mode', mode); c.el.setAttribute('data-kind', s.kind); c.el.setAttribute('data-lay', s.layout || '');
        c.el.setAttribute('aria-label', s.title);
        if (j > 0 && path[0] === 'evidence') c.el.setAttribute('data-rf', 'evidence-view'); else c.el.removeAttribute('data-rf');
        var hh = headHtml(s, j, N);
        if (c.hhtml !== hh) { c.head.innerHTML = hh; c.hhtml = hh; }
        var same = c.id === s.id;
        if (s.patch && same) patchChat(c, v);
        else {
          var bh = bodyHtml(s, j);
          if (c.html !== bh || !same) { var st = c.body.scrollTop; c.body.innerHTML = bh; c.html = bh; c.body.scrollTop = same ? st : 0; if (!same) { if (s.patch) patchChat(c, v); reveal(c); } }
        }
        c.id = s.id;
      }
      built = true;
      var pf = pendingFocus; pendingFocus = null;
      if (!ctx.static) {
        if (pf) focusRow(pf.col, pf.key);
        else if (fsel && fi >= 0) { var again = colEls[fi] ? colEls[fi].el.querySelector(fsel) : null; if (!again) restoreCursor(fi); else if (again !== focusEl) again.focus({ preventScroll: true }); }
      }
      paintChrome(v);
    }
    function cursorRow() {      // the row the keys act on when focus is not on a row: the selected row of the newest list column
      for (var j = path.length; j >= 0; j--) {
        var rows = rowsOf(j); if (!rows.length) continue;
        return rows.filter(function (b) { return b.getAttribute('aria-current') === 'true'; })[0] || rows.filter(function (b) { return b.tabIndex === 0; })[0] || rows[0];
      }
      return null;
    }
    function restoreCursor(fi) {      // the control that had focus is gone (an answer replaced it): focus the row that owns its column
      for (var j = Math.min(fi, colEls.length - 1); j >= 0; j--) if (rowsOf(j).length) { focusRow(j, path[j]); return; }
      keepFocus();
    }
    function focusRow(j, key) {
      var c = colEls[j]; if (!c) return;
      var b = key ? c.el.querySelector('[data-c05-row][data-key="' + String(key).replace(/"/g, '\\"') + '"]') : null;
      b = b || c.el.querySelector('[data-c05-row][tabindex="0"]') || c.el.querySelector('[data-c05-row]');
      if (b) { b.focus({ preventScroll: true }); ensureVisible(c, b.closest('.c05-row')); }
    }
    function paintChrome(v) {
      var N = path.length, crumbs = '', j;
      for (j = 0; j <= N; j++) {
        var sp = colSpec(path.slice(0, j), v), here = j === N;
        crumbs += (j ? '<span class="c05-sl">/</span>' : '') + '<button type="button" class="c05-crumb' + (here ? ' is-here' : '') + (j === 0 ? ' is-home' : '') + '" data-c05-climb="' + j + '"' + (here ? ' aria-current="location"' : '') + ' title="' + esc(sp ? sp.title : '') + '">' + (j === 0 ? '<span class="c05-cname">' + esc(v.project.name) + '</span><span class="c05-hi">' + icon('home', 15) + '</span>' : esc(sp ? sp.title : '')) + '</button>';
      }
      var pend = v.decisions.filter(function (x) { return x.pending; })[0], mo = v.models, skAll = v.skills;
      var need = pend
        ? '<div class="c05-tb c05-needcell"><span class="c05-k">needs you' + (pend.blocking ? ', blocking' : ', not blocking') + '</span><button type="button" class="c05-need" data-rf="decision" data-c05-go="decisions|' + esc(pend.id) + '" title="' + esc(pend.question) + '">' + icon('decision', 15) + '<span class="c05-needq">' + esc(SHORT[pend.id] || pend.question) + '</span>' + (v.pendingCount > 1 ? '<span class="c05-badge" title="' + v.pendingCount + ' decisions waiting">' + v.pendingCount + '</span>' : '') + '</button></div>'
        : '<div class="c05-tb c05-needcell"><span class="c05-k">needs you</span><span class="c05-need is-none" data-rf="decision">Nothing waiting. All answered.</span></div>';
      var r = v.run, endLbl = v.scenario === 'running' ? 'running' : (v.scenario === 'interrupted' ? 'stopped' : (r.status === 'accepted' ? 'final' : 'final'));
      var h = '<div class="c05-tb c05-brand"><svg width="30" height="22" viewBox="0 0 30 22" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><rect x="1" y="8" width="8" height="6" rx="1"/><rect x="9" y="6" width="9" height="10" rx="1"/><rect x="18" y="3" width="11" height="16" rx="1"/></svg><div><b>RockFlow</b><small>' + esc(v.project.name) + ', main ' + esc(v.project.baseCommit) + '</small></div></div>' +
        '<div class="c05-tb c05-pathcell"><span class="c05-k">' + esc(v.project.name) + ' path, ' + (N + 1) + (N === 0 ? ' column' : ' columns') + '</span><nav class="c05-crumbs" aria-label="Path">' + crumbs + '</nav></div>' +
        need + '<div class="c05-tb"><span class="c05-k">status</span>' + ui.statusChip(v) + '</div>' +
        '<div class="c05-tb"><span class="c05-k">elapsed</span><span><b class="c05-clock" data-rf="elapsed">' + esc(r.elapsedText) + '</b><small>' + endLbl + '</small></span></div>';
      if (titleEl.__h !== h) { titleEl.innerHTML = h; titleEl.__h = h; }
      var f = '<span>Simulation only. Nothing here is merged, saved or sent.</span><button type="button" class="c05-fmodel" data-rf="model" data-act="model-info" title="Models for this run and the next">' + icon('model', 14) + '<span><b>' + esc(mo.active.name) + '</b> writes, <b>' + esc(mo.reviewer.name) + '</b> reviews' + (mo.changed ? ', next run ' + esc(mo.next.name) : '') + '</span></button><span class="c05-mono-row">' + skAll.filter(function (x) { return x.applied; }).map(monoBtn).join('') + '<span class="c05-sep"></span>' + skAll.filter(function (x) { return !x.applied; }).map(monoBtn).join('') + '</span><span class="c05-hide"><b>Up Down</b> move</span><span class="c05-hide"><b>Right</b> deeper</span><span class="c05-hide"><b>Left</b> back</span><span><b>1 to 7</b> modules</span>';
      if (footEl.__h !== f) { footEl.innerHTML = f; footEl.__h = f; }
    }

    /* ---------- events ---------- */
    root.addEventListener('click', function (e) {
      var t = e.target; if (!t.closest) return;
      var po = t.closest('[data-act="skill-info"], [data-act="model-info"]'); if (po) popOpener = { el: po, sel: selOf(po) };
      if (t.closest('[data-act]')) return;                  // kernel actions: skill peek, answers, model pick
      var g = t.closest('[data-c05-go]'); if (g) { goTo(g.getAttribute('data-c05-go').split('|')); return; }
      var f = t.closest('[data-c05-focus]'); if (f) { var id = f.getAttribute('data-c05-focus'); skillFocus = skillFocus === id ? '' : id; render(ctx.view()); return; }
      if (t.closest('[data-c05-back]')) { var jj = path.length - 1; if (jj >= 0) setPath(path.slice(0, jj), { col: Math.max(0, jj - 1), key: jj ? path[jj - 1] : path[0] }, true); return; }
      var cl = t.closest('[data-c05-climb]'); if (cl) { climbTo(+cl.getAttribute('data-c05-climb')); return; }
      var rw = t.closest('[data-c05-row]'); if (rw) { clickRow(+rw.getAttribute('data-c05-row'), rw.getAttribute('data-key')); return; }
      var col = t.closest('.c05-col'); if (col && col.getAttribute('data-kind') === 'list') { var j = +col.getAttribute('data-i'); if (j < path.length) climbTo(j); }
    });
    function rowsOf(j) { return colEls[j] ? Array.prototype.slice.call(colEls[j].el.querySelectorAll('[data-c05-row]')) : []; }
    ctx.onKey(function (e) {
      var t = e.target, k = e.key;
      if (t && /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName)) { if (k === 'Escape') { t.blur(); ctx.focus(); e.preventDefault(); } return; }
      if (e.altKey || e.ctrlKey || e.metaKey) return;
      var colEl = t && t.closest ? t.closest('.c05-col') : null, j = colEl ? +colEl.getAttribute('data-i') : Math.max(0, path.length - 1);
      var N = path.length, rowEl = t && t.closest ? t.closest('[data-c05-row]') : null;
      var inPop = !!(t && t.closest && t.closest('.rf-pop')), near = rowEl;      // near: the row a control belongs to, even a chip or option button inside a row card
      if (!near && colEl) { var orow = t.closest('.c05-row'); if (orow) near = orow.querySelector('[data-c05-row]'); }
      if (/^[1-7]$/.test(k)) { e.preventDefault(); goTo([MODS[+k - 1]]); return; }
      if (k === 'Home') { e.preventDefault(); setPath([], { col: 0, key: path[0] }, true); return; }
      if (k === 'Escape' || k === 'Backspace' || k === 'ArrowLeft') {
        e.preventDefault();
        var cut = Math.min(j, N);
        if (cut === N && N > 0 && !near) cut = N - 1;      // inside a leaf: climb out of it
        if (j === N && near) { focusRow(Math.max(0, N - 1), path[N - 1]); return; }   // newest list, no selection: move the cursor left first
        if (N === 0) return;
        setPath(path.slice(0, cut), { col: Math.max(0, cut - 1), key: cut ? path[cut - 1] : path[0] }, true);
        return;
      }
      var arrow = k === 'ArrowDown' || k === 'ArrowUp', lost = !colEl && !inPop;      // lost: focus sits on the frame (a popover closed, an answer replaced the button)
      if (arrow) rowEl = near || (lost ? cursorRow() : null);                      // Up and Down also work from a chip or option button in a row; the cursor is picked up where it was
      else if (k === 'ArrowRight' && !rowEl && lost) rowEl = cursorRow();
      if (!rowEl) return;
      j = +rowEl.getAttribute('data-c05-row');
      var rows = rowsOf(j), i = rows.indexOf(rowEl), key = rowEl.getAttribute('data-key');
      if (k === 'ArrowDown' || k === 'ArrowUp') {
        e.preventDefault(); var ni = Math.max(0, Math.min(rows.length - 1, i + (k === 'ArrowDown' ? 1 : -1))), nk = rows[ni].getAttribute('data-key');
        if (j < N) setPath(path.slice(0, j).concat(nk), { col: j, key: nk }); else rows[ni].focus({ preventScroll: true });
        if (j === N) focusRow(j, nk);
        return;
      }
      if (k === 'ArrowRight' || k === 'Enter' || k === ' ') {
        e.preventDefault();
        if (j < N - 1) { focusRow(j + 1, path[j + 1]); return; }                 // deeper selections already exist: move the cursor into them
        if (j === N - 1 && path[j] === key) {                                     // selected row, newest column is its child
          var child = colEls[N], s = colSpec(path, ctx.view());
          if (s && s.kind === 'list') { var ck = lastKey[s.id] && s.rows.some(function (r) { return r.key === lastKey[s.id]; }) ? lastKey[s.id] : s.rows[0].key; setPath(path.concat(ck), { col: N, key: ck }); }
          else if (child) { var lf = child.el.querySelector('.c05-leaf, .c05-chat input'); if (lf) lf.focus({ preventScroll: true }); }
          return;
        }
        setPath(path.slice(0, j).concat(key), { col: j, key: key });
        return;
      }
    });
    if (typeof ResizeObserver !== 'undefined' && !ctx.static) { var ro = new ResizeObserver(function () { layout(); }); ro.observe(colsEl); ctx.onDispose(function () { ro.disconnect(); }); }
    ctx.subscribe(render);
    if (!ctx.static) {
      var sroot = root.getRootNode();
      if (typeof MutationObserver !== 'undefined') {      // a shared popover closed (Esc, its X, a click outside): the kernel leaves focus on nothing, so hand it back
        var mo = new MutationObserver(function () {
          if (ctx.layer.querySelector('.rf-pop') || sroot.activeElement) return;
          var o = popOpener; popOpener = null;
          var cands = !o ? [] : (root.contains(o.el) ? [o.el] : Array.prototype.slice.call(root.querySelectorAll(o.sel)));      // the chip may have been redrawn, or a twin of it may be the visible one
          for (var ci = 0; ci < cands.length && !sroot.activeElement; ci++) { try { cands[ci].focus({ preventScroll: true }); } catch (er) { /* ignore */ } }
          if (!sroot.activeElement) ctx.focus();
        });
        mo.observe(ctx.layer, { childList: true });
        ctx.onDispose(function () { mo.disconnect(); });
      }
      ctx.focus();      // keys work on the first press, without a click
      ctx.after(0, function () { if (!sroot.activeElement) ctx.focus(); });
    }
  }
});
