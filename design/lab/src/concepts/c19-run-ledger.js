/* c19 Run Ledger. Family 4, Run and review desks.
   Rule: the current run (#42) is a pinned ribbon that is always on screen. Any run's recorded events read as a ledger below it, line by line,
   with running balances (files, added, removed, checks passed). Pick #41 to read it under the ribbon, or Compare to line both runs up by step.
   Back: click the ribbon or run #42, press 1, or Esc (one level per press). A line opens a drawer with what is behind it.
   The drawer shares the right edge with the memo pad (opening one closes the other) and sits in the flow, so the sign-off band under both is never covered. */
RF.register({
  id: 'c19', n: 19, family: 'desk', name: 'Run Ledger',
  oneLine: 'Runs are ledgers: the live run stays pinned as a ribbon while you read an older run line by line, or set both side by side.',
  howItWorks: 'Run #42 is always a pinned ribbon with its status, step, clock and running balances. The main area is a ruled ledger of the recorded events of one run, with balances for files, lines and checks carried down the page. Pick run #41 to read it under the ribbon, or Compare to line both runs up step by step.',
  tryThis: [
    'Click Run #41 in the run index: its ledger opens under the ribbon, and #42 keeps ticking above it.',
    'Press Compare: both runs line up by step with a balance carried forward at the end of each step.',
    'Click a ledger line to open the diff hunk, proof or skill behind it, then Show checks and diff.',
    'Stamp the sign-off line, then switch scenario: the ledger posts your entry or rules off the unfinished lines.'
  ],
  bestFor: 'Reading what a run actually did, in order, with running totals, next to an older run.',
  tradeoff: 'A ledger is exact but linear, so judging the overall shape of a change at a glance is harder than in a map or a diff.',
  visual: 'Mint ledger paper, ruled lines, bottle-green and red ink, a rubber stamp, tabular numerals.',
  accent: '#14532d',
  modules: {
    chat: 'A memo tab on the right edge slides out a narrow memo pad over the ledger (the sign-off band stays visible). Closed by default; the tab shows the message count. Opening it closes any drawer.',
    model: 'Terms block in the left column: the writer chip opens the model popover, with the reviewer named beneath.',
    skills: 'Terms block: applied skills as boxed account codes, available ones dashed. Lines they shaped carry the same codes.',
    project: 'Left column: name, base and checks. Brief and Notes open in the right drawer, so the run index and Terms stay in view.',
    run: 'The pinned ribbon (status, step, clock, balances) plus the run index and the ledger of whichever run you open.',
    evidence: '"Show checks and diff" in the ledger header opens a drawer beside the ledger. Any ledger line opens the proof behind it.',
    decisions: 'The sign-off line under the totals holds the main decision as stamps. Other items sit beside it as Open items.'
  },
  css: `
.rf-root { --rf-bg: #eef5f0; --rf-surface: #f8fbf9; --rf-wash: #e3eee7; --rf-wash2: #d3e4d9; --rf-fg: #14261b; --rf-muted: #496253; --rf-line: #b9d0c2; --rf-accent: #14532d; --rf-on-accent: #f2f9f4;
  --rf-ok: #14532d; --rf-bad: #a4262c; --rf-warn: #8a5a12; --rf-live: #1d4e89; --rf-warn-bg: #f4e7bd; --rf-warn-fg: #573d06; --rf-add: #d9eddd; --rf-del: #f6dcd8;
  --rf-font: "Gill Sans", "Gill Sans MT", Calibri, Carlito, sans-serif; --rf-mono: ui-monospace, "SF Mono", Menlo, Consolas, "Liberation Mono", monospace;
  --c19-serif: Rockwell, "Roboto Slab", Charter, Georgia, serif; --c19-ink: #14532d; --c19-red: #a4262c; --c19-rule: #b9d0c2; --c19-rule2: #86ac97; --c19-margin: #d79ca0; --c19-paper: #eef5f0; --c19-carry: #4f6d5d; --c19-carry-d: #8a5a5e;
  font-size: 15px; line-height: 1.4; }
.c19-app { position: absolute; inset: 0; display: flex; }
.c19-left { flex: none; position: relative; width: 256px; overflow: auto; background: #dfeae3; border-right: 3px double var(--c19-rule2); padding-bottom: 14px; }
.c19-brand { padding: 13px 18px 8px; } .c19-brand b { display: block; font: 700 23px/1.1 var(--c19-serif); color: var(--c19-ink); letter-spacing: -.01em; } .c19-brand span { font-size: 13.5px; color: var(--rf-muted); }
.c19-sec { padding: 10px 16px 6px; }
.c19-sec h2 { display: flex; justify-content: space-between; align-items: baseline; font: 700 15px/1.2 var(--c19-serif); color: var(--c19-ink); padding-bottom: 4px; border-bottom: 2px solid var(--c19-ink); margin-bottom: 8px; }
.c19-sec h2 span { font: 400 13px var(--rf-font); color: var(--rf-muted); }
.c19-pname { font: 700 17px/1.2 var(--c19-serif); } .c19-ptag { font-size: 13px; color: var(--rf-muted); margin: 1px 0 3px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; } .c19-base { font-size: 13px; color: var(--rf-muted); margin-bottom: 4px; } .c19-base code { font: 12.5px var(--rf-mono); color: var(--rf-fg); }
.c19-docs { display: flex; gap: 8px; margin-top: 7px; } .c19-docs .c19-btn { flex: 1 1 0; min-width: 0; padding: 4px 8px 4px 5px; gap: 3px; font-size: 14px; } .c19-docs .c19-btn em { margin-left: auto; font: 400 13px var(--rf-font); font-style: normal; color: var(--rf-muted); }
.c19-docs .rf-ic { transition: transform .18s; } .c19-docs .c19-btn[aria-pressed="true"] .rf-ic { transform: rotate(180deg); }
.c19-db ul { padding-left: 18px; list-style: disc; margin: 0 0 6px; } .c19-db li { margin: 2px 0; }
.c19-db .c19-note { font-size: 14px; }
.c19-note { padding: 5px 0; border-bottom: 1px dotted var(--c19-rule); } .c19-note:last-child { border: 0; }
.c19-kind { display: inline-block; font: 700 12px/1.4 var(--rf-font); padding: 0 6px; margin-right: 6px; border: 1px solid currentColor; border-radius: 2px; } .c19-kind.fact { color: var(--c19-ink); } .c19-kind.hypothesis { color: #8a5a12; border-style: dashed; } .c19-kind.rejected { color: var(--c19-red); } .c19-kind.preference, .c19-kind.issue { color: var(--rf-muted); }
.c19-nsrc { display: block; font-size: 12.5px; color: var(--rf-muted); }
.c19-idx { display: grid; } .c19-ix { display: grid; grid-template-columns: auto 1fr; gap: 0 9px; width: 100%; align-items: baseline; padding: 8px 8px 8px 10px; border-left: 4px solid transparent; border-bottom: 1px solid var(--c19-rule); }
.c19-ix:hover { background: rgba(20, 83, 45, .07); } .c19-ix.is-open { background: var(--c19-paper); border-left-color: var(--c19-ink); box-shadow: 0 1px 0 var(--c19-rule2), 0 -1px 0 var(--c19-rule2); }
.c19-ix-n { font: 700 17px var(--c19-serif); color: var(--c19-ink); } .c19-ix-t { font-weight: 600; font-size: 14.5px; line-height: 1.25; min-width: 0; overflow-wrap: break-word; } .c19-ix-s { grid-column: 2; font-size: 13px; color: var(--rf-muted); margin-top: 2px; }
.c19-ix .rf-dot { margin-right: 6px; } .c19-ix-s.stop { color: var(--c19-red); } .c19-ix-s.live { color: var(--rf-live); }
.c19-terms .rf-model { width: 100%; justify-content: space-between; border-radius: 3px; border: 1.5px solid var(--c19-ink); background: #f6faf7; padding: 6px 10px; font-size: 14px; }
.c19-terms .rf-model-n { font: 700 16px var(--c19-serif); } .c19-terms .rf-model-r { font-size: 13px; }
.c19-sub2 { margin: 6px 0 0; font-size: 13.5px; color: var(--rf-muted); } .c19-sub2 b { color: var(--rf-fg); font-weight: 600; }
.c19-sk-h { display: flex; justify-content: space-between; font-size: 13.5px; font-weight: 600; margin: 11px 0 5px; } .c19-sk-h span { font-weight: 400; color: var(--rf-muted); }
.c19-skills { display: flex; flex-wrap: wrap; gap: 6px; }
.c19-skills .rf-skill { border-radius: 3px; padding: 2px 8px 2px 3px; background: #f6faf7; border: 1px solid var(--c19-ink); font-size: 13.5px; }
.c19-skills .rf-skill-mono, .c19-chips .rf-skill-mono { border-radius: 2px; height: 20px; min-width: 24px; background: var(--c19-ink); font: 700 12px var(--rf-mono); letter-spacing: 0; }
.c19-skills .rf-skill.is-available { border-style: dashed; border-color: #7f9d8c; background: transparent; } .c19-skills .rf-skill.is-available .rf-skill-mono, .c19-chips .rf-skill.is-available .rf-skill-mono { background: transparent; color: var(--rf-muted); box-shadow: inset 0 0 0 1.5px #7f9d8c; }
.c19-skills .rf-skill.is-queued { border-style: solid; border-color: var(--c19-ink); background: #f6f0df; } .c19-skills .rf-skill.is-dropped { border-style: dashed; background: transparent; color: var(--rf-muted); } .c19-skills .rf-skill.is-dropped .rf-skill-name { text-decoration: line-through; text-decoration-thickness: 1.5px; }
.c19-skills .rf-skill.is-queued::after, .c19-skills .rf-skill.is-dropped::after { margin-left: 7px; padding: 0 5px; border-radius: 2px; font: 700 12px/1.45 var(--rf-font); background: #f4e7bd; color: #573d06; white-space: nowrap; } .c19-skills .rf-skill.is-queued::after { content: "+ next run"; } .c19-skills .rf-skill.is-dropped::after { content: "out next run"; }
.c19-next { margin-top: 10px; padding: 5px 9px 7px; background: #f6f0df; border: 1px dashed #b57f1e; border-radius: 3px; font-size: 13.5px; } .c19-next h3 { font: 700 13.5px var(--c19-serif); color: #573d06; margin-bottom: 1px; } .c19-next li { display: flex; gap: 7px; line-height: 1.4; } .c19-next li b { flex: none; width: 11px; font: 700 14px var(--rf-mono); } .c19-next li.a b { color: var(--c19-ink); } .c19-next li.d b { color: var(--c19-red); } .c19-next li.d span { text-decoration: line-through; color: var(--rf-muted); } .c19-next li i { font-style: normal; color: var(--rf-muted); } .c19-next p { margin: 3px 0 0; font-size: 13px; color: var(--rf-muted); line-height: 1.3; }
.c19-keys { margin: 12px 16px 0; padding-top: 8px; border-top: 1px solid var(--c19-rule); font-size: 13px; color: var(--rf-muted); display: flex; flex-wrap: wrap; gap: 4px 12px; } .c19-keys span { white-space: nowrap; } .c19-keys kbd { margin-right: 2px; } .c19-keys kbd { font: 700 12px var(--rf-mono); padding: 0 5px; border: 1px solid var(--c19-rule2); border-bottom-width: 2px; border-radius: 3px; background: #f6faf7; color: var(--rf-fg); }

.c19-stage { flex: 1; min-width: 0; display: flex; flex-direction: column; background: var(--c19-paper); }
.c19-ribbon { flex: none; display: flex; align-items: stretch; width: 100%; height: 70px; padding-left: 20px; position: relative; color: #f2f9f4; background: var(--c19-ink); border-bottom: 4px double rgba(0, 0, 0, .4); text-align: left; }
.c19-ribbon.t-stop { background: #8b1d24; } .c19-ribbon:hover { filter: brightness(1.08); } .c19-ribbon:focus-visible { outline-offset: -4px; outline-color: #fff; }
.c19-rib-id { flex: 1 1 0; min-width: 0; align-self: center; padding-right: 16px; } .c19-rib-id b { display: flex; align-items: center; gap: 8px; font: 700 22px/1.1 var(--c19-serif); } .c19-rib-id b .rf-ic { opacity: .75; }
.c19-rib-id i { display: block; font-style: normal; font-size: 14px; opacity: .92; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; margin-top: 2px; }
.c19-rib-state, .c19-rib-clock, .c19-rb { align-self: stretch; display: flex; flex-direction: column; justify-content: center; padding: 0 16px; border-left: 1px solid rgba(255, 255, 255, .28); }
.c19-chip { display: inline-flex; align-items: center; align-self: flex-start; gap: 6px; padding: 1px 10px 1px 8px; border-radius: 3px; background: var(--c19-paper); font-weight: 700; font-size: 14px; color: var(--c19-ink); } .c19-chip.t-stop { color: var(--c19-red); } .c19-chip.t-live { color: var(--rf-live); } .c19-chip .rf-dot { margin: 0; }
.c19-rib-step { margin-top: 5px; font-size: 14px; white-space: nowrap; display: flex; align-items: center; gap: 9px; }
.c19-notch { display: inline-flex; gap: 2px; } .c19-notch i { width: 9px; height: 9px; border: 1.5px solid #f2f9f4; } .c19-notch i.done { background: #f2f9f4; } .c19-notch i.current { background: linear-gradient(90deg, #f2f9f4 50%, transparent 50%); } .c19-notch i.stopped { background: repeating-linear-gradient(135deg, #f2f9f4 0 2px, transparent 2px 4px); }
.c19-rib-clock small, .c19-rb small { font-size: 12.5px; opacity: .88; line-height: 1.2; } .c19-rib-clock b { font: 700 24px/1.15 var(--rf-mono); font-variant-numeric: tabular-nums; }
.c19-rb { min-width: 74px; align-items: flex-end; } .c19-rb b { font: 700 20px/1.15 var(--rf-mono); } .c19-rb b.txt { font: 700 14px/1.2 var(--rf-font); } .c19-rb.ck { min-width: 104px; }
.c19-rib-go { align-self: stretch; display: flex; align-items: center; gap: 4px; padding: 0 16px 0 14px; font-size: 13px; border-left: 1px solid rgba(255, 255, 255, .28); background: rgba(0, 0, 0, .16); min-width: 104px; line-height: 1.2; } .c19-ribbon.is-open .c19-rib-go { background: rgba(255, 255, 255, .12); }
.c19-sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }

.c19-lower { flex: 1; min-height: 0; display: flex; position: relative; overflow: hidden; }
.c19-main { flex: 1; min-width: 0; display: flex; flex-direction: column; }
.c19-mid { flex: 1; min-height: 0; display: flex; position: relative; overflow: hidden; }
.c19-sheet { flex: 1; min-width: 0; display: flex; flex-direction: column; container-type: inline-size; container-name: sheet; position: relative; }
.c19-sh { flex: none; display: flex; align-items: center; gap: 10px; padding: 0 18px 0 20px; height: 64px; position: relative; }
.c19-sh-t { flex: 1 1 0; min-width: 150px; } .c19-sh-t h1 { font: 700 19px/1.2 var(--c19-serif); color: var(--c19-ink); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; } .c19-sh-t span { font-size: 13.5px; color: var(--rf-muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; display: block; line-height: 1.25; }
.c19-sh-b { flex: none; display: flex; align-items: center; gap: 10px; } .c19-bs { display: none; }
.c19-btn { display: inline-flex; align-items: center; gap: 6px; padding: 6px 12px; border: 1.5px solid var(--c19-ink); border-radius: 3px; font-weight: 600; font-size: 14px; color: var(--c19-ink); background: #f8fbf9; white-space: nowrap; }
.c19-btn:hover { background: #dcebe2; } .c19-btn.solid { background: var(--c19-ink); color: #f2f9f4; } .c19-btn.solid:hover { background: #0e3d21; } .c19-btn[aria-pressed="true"] { background: #cfe3d6; box-shadow: inset 0 -3px 0 var(--c19-ink); }
.c19-scroll { --cols: 58px 112px minmax(0, 1fr) 56px 66px 66px 106px; flex: 1; min-height: 0; overflow: auto; display: flex; flex-direction: column; position: relative; border-top: 1px solid var(--c19-rule2); scroll-padding-top: var(--c19-ph, 34px); scroll-padding-bottom: var(--c19-pf, 90px); } .c19-grid { display: contents; }
.c19-colhead { position: sticky; top: 0; z-index: 4; display: grid; grid-template-columns: var(--cols); background: var(--c19-paper); border-bottom: 2px solid var(--c19-ink); font: 700 13.5px var(--c19-serif); color: var(--c19-ink); }
.c19-colhead span { padding: 6px 8px 5px; } .c19-colhead .n { text-align: right; } .c19-colhead .what { border-left: 3px double var(--c19-margin); }
.c19-rows { flex: none; }
.c19-line { display: grid; grid-template-columns: var(--cols); position: relative; border-bottom: 1px solid var(--c19-rule); cursor: pointer; min-height: 33px; }
.c19-line:hover { background: rgba(20, 83, 45, .06); } .c19-line.is-sel { background: #dcebe2; box-shadow: inset 4px 0 0 var(--c19-ink); } .c19-line.is-newstep { margin-top: -1px; border-top: 2px solid var(--c19-rule2); }
.c19-line > span { padding: 6px 8px; min-width: 0; line-height: 20px; }
.c19-t { font: 13px/20px var(--rf-mono); color: var(--rf-muted); font-variant-numeric: tabular-nums; padding-left: 14px !important; }
.c19-st { font-size: 14px; color: var(--rf-muted); } .c19-st b { font: 700 14px var(--rf-mono); color: var(--c19-ink); margin-right: 6px; } .c19-dit { font-style: normal; color: var(--rf-muted); padding-left: 3px; }
.c19-what { border-left: 3px double var(--c19-margin); font-size: 15px; } .c19-wt { overflow-wrap: break-word; } .c19-sub { font-size: 13.5px; color: var(--rf-muted); margin-left: 10px; font-style: normal; } .c19-sub::before { content: ""; display: inline-block; width: 14px; border-top: 1px solid var(--c19-rule2); vertical-align: 4px; margin-right: 8px; }
.c19-chips { display: inline-flex; gap: 3px; margin-left: 8px; vertical-align: middle; } .c19-chips .rf-skill { display: inline-flex; }
.c19-tagc { display: inline-block; margin-left: 8px; padding: 0 6px; font: 600 12.5px/1.45 var(--rf-font); border: 1px solid var(--c19-ink); border-radius: 2px; color: var(--c19-ink); vertical-align: 1px; } .c19-tagc.warn { color: #6d4608; border-color: #b57f1e; background: #f8ecc6; } .c19-tagc.red { color: var(--c19-red); border-color: var(--c19-red); }
.c19-n { text-align: right; font: 13.5px/20px var(--rf-mono); font-variant-numeric: tabular-nums; color: var(--c19-carry); border-left: 1px solid var(--c19-rule); white-space: nowrap; } .c19-n.f { border-left: 3px double var(--c19-rule2); }
.c19-n.chg { color: var(--c19-ink); font-weight: 700; } .c19-n.d { color: var(--c19-carry-d); } .c19-n.d.chg { color: var(--c19-red); }
.c19-ck { font: 600 13px/20px var(--rf-font); } .c19-ck.st { color: var(--rf-live); font-style: italic; } .c19-ck.nr { color: var(--c19-red); font-weight: 700; } .c19-ck.ok { font: 700 13.5px/20px var(--rf-mono); } .c19-ck.ok.carried { font-weight: 400; color: var(--c19-carry); } .c19-ck.na { color: var(--rf-muted); font-style: italic; font-weight: 400; }
.c19-line.k-live { background: rgba(29, 78, 137, .07); } .c19-line.k-live .c19-what { color: var(--rf-live); font-weight: 600; } .c19-line.k-live .c19-t { color: var(--rf-live); font-weight: 700; } .c19-line.k-live .rf-dot { margin-right: 8px; }
.c19-line.k-ghost { color: var(--rf-muted); } .c19-line.k-ghost .c19-what { font-style: italic; } .c19-line.g-pending { border-bottom-style: dashed; }
.c19-line.g-notreached { background: repeating-linear-gradient(135deg, transparent 0 7px, rgba(164, 38, 44, .16) 7px 8px); color: var(--c19-red); } .c19-line.g-notreached .c19-what { font-style: italic; }
.c19-line.k-remark .c19-what, .c19-line.k-beat .c19-what { color: var(--c19-red); } .c19-line.k-remark .c19-what { font-style: italic; } .c19-line.k-beat .c19-t { color: var(--c19-red); font-weight: 700; }
.c19-line.k-adjust { background: #f6f0df; } .c19-line.k-adjust .c19-what { font-style: italic; } .c19-line.k-adjust .c19-st b { color: var(--c19-red); }
.c19-line.k-sign { background: #e0efe5; } .c19-line.k-sign .c19-what { font-family: var(--c19-serif); font-style: italic; color: var(--c19-ink); } .c19-line.k-sign .c19-st b { font-family: var(--c19-serif); font-style: italic; }
.c19-line.k-ready .c19-what, .c19-line.k-ready .c19-wt { font-weight: 700; color: var(--c19-ink); }
.c19-fill { flex: 1 1 0; min-height: 0; position: relative; display: grid; grid-template-columns: var(--cols); background: repeating-linear-gradient(to bottom, transparent 0 35px, var(--c19-rule) 35px 36px); overflow: hidden; }
.c19-fill i { border-left: 1px solid var(--c19-rule); } .c19-fill i:nth-child(3) { border-left: 3px double var(--c19-margin); } .c19-fill i:nth-child(4) { border-left: 3px double var(--c19-rule2); }
.c19-fill.is-ruled::after { content: ""; position: absolute; inset: 0; background: linear-gradient(to top right, transparent calc(50% - 1px), rgba(164, 38, 44, .7) 50%, transparent calc(50% + 1px)); pointer-events: none; } .c19-fill.is-tiny::after { display: none; }
.c19-foot { position: sticky; bottom: 0; z-index: 4; background: var(--c19-paper); box-shadow: 0 -10px 12px -10px rgba(20, 83, 45, .35); }
.c19-tot { display: grid; grid-template-columns: var(--cols); border-top: 2px solid var(--c19-ink); border-bottom: 5px double var(--c19-ink); background: #e1eee6; }
.c19-tot > span { padding: 7px 8px; font: 700 15px/20px var(--c19-serif); min-width: 0; } .c19-tot .lab { grid-column: 1 / 4; padding-left: 14px; } .c19-tot .lab em { font: 400 13.5px var(--rf-font); font-style: normal; color: var(--rf-muted); margin-left: 8px; }
.c19-tot .c19-n { color: var(--c19-ink); font: 700 15px/20px var(--rf-mono); } .c19-tot .c19-n.d { color: var(--c19-red); } .c19-tot .c19-ck { font-size: 14px; text-align: right; }
.c19-nkept { display: flex; flex-wrap: wrap; align-items: baseline; gap: 1px 12px; padding: 3px 14px 3px; font-size: 13px; line-height: 1.35; color: var(--rf-muted); } .c19-nkept b { color: var(--rf-fg); font-weight: 600; } .c19-nkept .rf-na { margin-left: 4px; } .c19-nk-why { flex: 1 1 220px; min-width: 0; }
.c19-legend { display: flex; flex-wrap: wrap; align-items: center; gap: 1px 14px; padding: 2px 14px 4px; border-top: 1px dotted var(--c19-rule2); font-size: 13px; line-height: 1.35; color: var(--rf-muted); } .c19-legend b { color: var(--rf-fg); font-weight: 600; } .c19-legend span { display: inline-flex; align-items: center; gap: 5px; white-space: nowrap; } .c19-legend i { font: 700 12px/16px var(--rf-mono); font-style: normal; min-width: 24px; text-align: center; border-radius: 2px; background: var(--c19-ink); color: #f2f9f4; }

.c19-sign { flex: none; container-type: inline-size; container-name: signc; border-top: 4px double var(--c19-ink); background: #e3eee7; padding: 9px 18px 10px 20px; }
.c19-sg { display: grid; grid-template-columns: minmax(0, 1fr); gap: 0 24px; } .c19-sg-head, .c19-sg-main { min-width: 0; }
.c19-sg-side { display: none; }
.c19-sg-k { display: flex; gap: 8px; align-items: center; font-size: 13.5px; color: var(--rf-muted); } .c19-flag { padding: 0 8px; font-weight: 700; font-size: 13px; border-radius: 2px; color: #fff; background: var(--c19-red); } .c19-flag.soft { background: #7a5412; }
.c19-open-btn { margin-left: auto; font-size: 13.5px; color: var(--c19-ink); font-weight: 600; text-decoration: underline; text-underline-offset: 3px; }
.c19-sg-q { font: 700 18px/1.25 var(--c19-serif); color: var(--c19-ink); margin: 2px 0 0; max-width: 95ch; }
.c19-opts { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; margin: 7px 0 6px; }
.c19-opt { display: block; padding: 6px 10px 7px; border: 1.5px solid var(--c19-ink); border-radius: 3px; background: #f8fbf9; text-align: left; box-shadow: 0 2px 0 var(--c19-ink); position: relative; top: 0; transition: top .08s, box-shadow .08s; min-width: 0; }
.c19-opt:hover { background: #fff; } .c19-opt:active { top: 2px; box-shadow: 0 0 0 var(--c19-ink); }
.c19-opt b { display: flex; flex-wrap: wrap; align-items: baseline; gap: 0 8px; font: 700 15px/1.25 var(--c19-serif); color: var(--c19-ink); } .c19-opt em { font: 600 12.5px var(--rf-font); font-style: normal; color: var(--rf-muted); } .c19-opt span { display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; font-size: 13px; color: var(--rf-muted); line-height: 1.28; margin-top: 1px; }
.c19-opt.is-chosen { background: var(--c19-ink); box-shadow: 0 0 0 var(--c19-ink); top: 2px; } .c19-opt.is-chosen b, .c19-opt.is-chosen span, .c19-opt.is-chosen em { color: #f2f9f4; }
.c19-appr { display: flex; align-items: flex-end; gap: 10px; min-height: 34px; } .c19-appr > span:first-child { font: 700 15px var(--c19-serif); color: var(--c19-ink); padding-bottom: 3px; white-space: nowrap; }
.c19-appr-line { flex: 1; min-width: 0; border-bottom: 2px solid var(--c19-ink); min-height: 36px; display: flex; align-items: center; gap: 12px; padding: 0 8px 3px; } .c19-appr-line i { font-size: 13.5px; color: var(--rf-muted); }
.c19-stamp { display: inline-flex; flex: none; max-width: 62%; align-items: baseline; gap: 10px; padding: 1px 12px; border: 3px double var(--c19-ink); color: var(--c19-ink); font: 700 15px/1.15 var(--c19-serif); text-transform: uppercase; letter-spacing: .09em; transform: rotate(-3deg); mix-blend-mode: multiply; text-shadow: 0 0 1px currentColor; background: rgba(20, 83, 45, .05); text-align: center; }
.c19-stamp.bad { color: var(--c19-red); border-color: var(--c19-red); background: rgba(164, 38, 44, .05); } .c19-stamp small { font: 700 12px/1.2 var(--rf-font); letter-spacing: .06em; white-space: nowrap; }
.c19-stamp.is-fresh { animation: c19-slam .38s cubic-bezier(.2, .9, .3, 1.2); } @keyframes c19-slam { 0% { transform: rotate(-9deg) scale(1.9); opacity: 0; } 70% { opacity: 1; } 100% { transform: rotate(-3deg) scale(1); } }
.c19-cons-t { flex: 1; min-width: 0; font-size: 13.5px; color: var(--rf-muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; } .c19-undo { flex: none; font-size: 13.5px; font-weight: 600; }
.c19-strip { display: flex; flex-wrap: wrap; gap: 0 14px; font-size: 13.5px; color: var(--rf-muted); margin-bottom: 4px; } .c19-strip span { display: inline-flex; align-items: center; gap: 4px; } .c19-strip .rf-ic { color: var(--c19-ink); } .c19-strip b { color: var(--rf-fg); font-weight: 600; }
.c19-sg-side h3 { font: 700 14.5px var(--c19-serif); color: var(--c19-ink); border-bottom: 1.5px solid var(--c19-ink); padding-bottom: 2px; margin: 0 0 4px; display: flex; justify-content: space-between; } .c19-sg-side h3 span { font: 400 13px var(--rf-font); color: var(--rf-muted); }
.c19-ticks { display: grid; gap: 1px; } .c19-ticks li { display: grid; grid-template-columns: 18px 1fr; gap: 6px; font-size: 13.5px; line-height: 1.3; padding: 1px 0; } .c19-ticks .rf-ic { color: var(--c19-ink); margin-top: 2px; } .c19-ticks b { font-weight: 600; } .c19-ticks span { color: var(--rf-muted); }
.c19-why { font-size: 13.5px; color: var(--rf-muted); line-height: 1.35; }
.c19-items { display: grid; } .c19-item { text-align: left; display: grid; grid-template-columns: 18px 1fr; gap: 6px; width: 100%; padding: 4px 4px 4px 0; border-bottom: 1px dotted var(--c19-rule2); font-size: 13.5px; line-height: 1.3; } .c19-item:hover { background: rgba(20, 83, 45, .07); }
.c19-item .rf-ic { margin-top: 2px; color: var(--rf-muted); } .c19-item.is-done .rf-ic { color: var(--c19-ink); } .c19-item-q { display: block; text-align: left; } .c19-item.is-here { background: #f6f0df; box-shadow: inset 3px 0 0 #b57f1e; padding-left: 6px; } .c19-item em { display: block; font-style: normal; font-size: 12.5px; color: var(--rf-muted); }
@container signc (min-width: 980px) {
  .c19-sg { grid-template-columns: minmax(0, 1fr) 250px 246px; } .c19-sg-head { grid-column: 1 / -1; } .c19-sg-side { display: block; padding-top: 2px; } .c19-strip, .c19-open-btn { display: none; }
}

.c19-gutter { flex: none; width: 32px; background: #dbe8e0; border-left: 1px solid var(--c19-rule2); position: relative; z-index: 12; }
.c19-tab { position: absolute; left: 0; top: 74px; width: 32px; padding: 10px 0 12px; display: flex; flex-direction: column; align-items: center; gap: 8px; background: var(--c19-ink); color: #f2f9f4; border-radius: 0 0 0 0; box-shadow: -2px 2px 0 rgba(0, 0, 0, .18); }
.c19-tab:hover { background: #0e3d21; } .c19-tab span { writing-mode: vertical-rl; transform: rotate(180deg); font: 700 14px var(--c19-serif); letter-spacing: .04em; } .c19-tab b { min-width: 20px; height: 20px; display: grid; place-items: center; background: #f2f9f4; color: var(--c19-ink); font: 700 12px var(--rf-mono); border-radius: 2px; }
.c19-drawer { flex: none; width: 0; overflow: hidden; background: var(--rf-surface); border-left: 3px double var(--c19-rule2); transition: width .26s cubic-bezier(.3, .8, .2, 1), visibility 0s .26s; visibility: hidden; position: relative; z-index: 6; }
.c19-drawer.is-open { width: 450px; visibility: visible; transition: width .26s cubic-bezier(.3, .8, .2, 1); } .c19-drawer.is-wide.is-open { width: 500px; }
.c19-drawer-in { width: 450px; height: 100%; overflow: auto; padding: 0 0 18px; } .c19-drawer.is-wide .c19-drawer-in { width: 500px; }
.c19-dh { position: sticky; top: 0; z-index: 2; display: flex; gap: 10px; align-items: flex-start; padding: 12px 14px 10px 16px; background: var(--rf-surface); border-bottom: 2px solid var(--c19-ink); }
.c19-dh > div { flex: 1; min-width: 0; } .c19-dk { font-size: 13px; color: var(--rf-muted); } .c19-dh h3 { font: 700 17px/1.25 var(--c19-serif); color: var(--c19-ink); margin-top: 1px; }
.c19-x { display: grid; place-items: center; width: 30px; height: 30px; border: 1.5px solid var(--c19-ink); border-radius: 3px; color: var(--c19-ink); flex: none; } .c19-x:hover { background: #dcebe2; }
.c19-db { padding: 4px 16px 0; font-size: 14.5px; } .c19-db h4 { font: 700 14px var(--c19-serif); color: var(--c19-ink); margin: 14px 0 5px; padding-bottom: 2px; border-bottom: 1px solid var(--c19-rule2); } .c19-db p { margin: 0 0 6px; } .c19-db .muted { color: var(--rf-muted); }
.c19-db .rf-diff { overflow-x: auto; } .c19-db .rf-hunk { overflow-x: auto; } .c19-db .rf-dl { min-width: max-content; } .c19-db .rf-dl code { overflow: visible; }
.c19-dbal { margin: 16px 16px 0; border-top: 2px solid var(--c19-ink); border-bottom: 5px double var(--c19-ink); background: #e1eee6; padding: 6px 10px 8px; } .c19-dbal h4 { font: 700 14px var(--c19-serif); color: var(--c19-ink); } .c19-dbal-g { display: grid; grid-template-columns: repeat(4, 1fr); gap: 6px; margin-top: 4px; } .c19-dbal-g div { font: 700 15px var(--rf-mono); text-align: right; } .c19-dbal-g small { display: block; font: 400 12.5px var(--rf-font); color: var(--rf-muted); } .c19-dbal-g .t { font: 600 13px var(--rf-font); }
.c19-tabs { display: flex; gap: 0; padding: 0 16px; margin-top: 10px; border-bottom: 2px solid var(--c19-ink); } .c19-tabs button { padding: 5px 12px; font-weight: 600; font-size: 14px; border: 1.5px solid transparent; border-bottom: 0; margin-bottom: -2px; color: var(--rf-muted); } .c19-tabs button:hover { color: var(--c19-ink); } .c19-tabs button[aria-selected="true"] { color: var(--c19-ink); background: var(--c19-paper); border-color: var(--c19-ink); border-bottom: 2px solid var(--c19-paper); }
.c19-verdict { margin: 4px 0 8px; padding: 6px 10px; border-left: 4px solid var(--c19-ink); background: #e1eee6; font-weight: 600; } .c19-verdict.stop { border-color: var(--c19-red); background: #f6e4e2; } .c19-verdict.live { border-color: var(--rf-live); background: #e3ebf5; }
.c19-ba { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; } .c19-ba > div { border: 1.5px solid var(--c19-rule2); padding: 8px 10px; font-size: 13.5px; } .c19-ba .bad { border-color: var(--c19-red); background: #f8e8e6; } .c19-ba .good { border-color: var(--c19-ink); background: #e1f0e6; } .c19-ba b { display: block; }
.c19-opts-d .rf-opt { margin-bottom: 4px; border-radius: 3px; }
.c19-memo { position: absolute; z-index: 20; right: 0; top: 0; bottom: 0; width: 340px; transform: translateX(105%); visibility: hidden; transition: transform .26s cubic-bezier(.3, .8, .2, 1), visibility 0s .26s; background: #fbfdfb; border-left: 3px double var(--c19-margin); box-shadow: -14px 0 26px -14px rgba(20, 83, 45, .45); display: flex; flex-direction: column;
  background-image: repeating-linear-gradient(to bottom, transparent 0 31px, #d3e3d9 31px 32px); }
.c19-memo.is-open { transform: none; visibility: visible; transition: transform .26s cubic-bezier(.3, .8, .2, 1); }
.c19-memo-h { flex: none; display: flex; align-items: center; gap: 8px; padding: 10px 12px 8px 16px; background: #fbfdfb; border-bottom: 2px solid var(--c19-ink); } .c19-memo-h b { flex: 1; font: 700 17px var(--c19-serif); color: var(--c19-ink); } .c19-memo-h small { font-size: 12.5px; color: var(--rf-muted); }
.c19-memo-b { flex: 1; min-height: 0; overflow: auto; padding: 12px 14px 8px 16px; } .c19-memo .rf-msg { max-width: 100%; } .c19-memo .rf-msg p { border-radius: 2px; background: #eef5f0; border: 1px solid var(--c19-rule); } .c19-memo .rf-msg.from-you p { background: var(--c19-ink); color: #f2f9f4; border-color: var(--c19-ink); }
.c19-memo-f { flex: none; padding: 10px 12px 12px 16px; background: #fbfdfb; border-top: 1px solid var(--c19-rule2); } .c19-memo .rf-chatform input { border-radius: 2px; border-color: var(--c19-ink); } .c19-memo .rf-sendbtn { border-radius: 2px; background: var(--c19-ink); }

.c19-stampbig { flex: none; margin: 0 4px 0 0; pointer-events: none; padding: 1px 12px; border: 3px double var(--c19-red); color: var(--c19-red); font: 700 21px/1.05 var(--c19-serif); text-transform: uppercase; letter-spacing: .14em; transform: rotate(-3.5deg); mix-blend-mode: multiply; text-shadow: 0 0 1px currentColor; opacity: .9; text-align: center; position: relative; z-index: 5; }
.c19-stampbig small { display: block; font: 700 12.5px/1.3 var(--rf-font); letter-spacing: .06em; text-transform: none; }
.c19-cmp-head, .c19-grp, .c19-cmp-tot { display: grid; grid-template-columns: 96px minmax(0, 1fr) minmax(0, 1fr); }
.c19-cmp-head { position: sticky; top: 0; z-index: 4; background: var(--c19-paper); border-bottom: 2px solid var(--c19-ink); } .c19-cmp-head > div { padding: 7px 12px 6px; min-width: 0; } .c19-cmp-head > div + div { border-left: 3px double var(--c19-rule2); }
.c19-lh { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; } .c19-lh b { font: 700 18px var(--c19-serif); color: var(--c19-ink); } .c19-lh .c19-chip { font-size: 13px; padding: 0 8px; background: transparent; border: 1.5px solid currentColor; } .c19-lh .c19-btn { margin-left: auto; padding: 3px 9px; font-size: 13px; } .c19-lh-t { font-size: 13.5px; color: var(--rf-muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.c19-grp { border-bottom: 2px solid var(--c19-rule2); } .c19-gs { padding: 9px 8px 8px 14px; border-right: 3px double var(--c19-margin); font-size: 13.5px; color: var(--rf-muted); } .c19-gs b { display: block; font: 700 22px/1.1 var(--c19-serif); color: var(--c19-ink); }
.c19-lane { min-width: 0; display: flex; flex-direction: column; } .c19-lane + .c19-lane { border-left: 3px double var(--c19-rule2); }
.c19-ent { display: grid; grid-template-columns: 50px minmax(0, 1fr); border-bottom: 1px solid var(--c19-rule); cursor: pointer; } .c19-ent > span { padding: 6px 8px; line-height: 20px; min-width: 0; } .c19-ent:hover { background: rgba(20, 83, 45, .06); } .c19-ent.is-sel { background: #dcebe2; box-shadow: inset 4px 0 0 var(--c19-ink); }
.c19-ent .c19-t { padding-left: 10px !important; } .c19-ent.k-beat .c19-what, .c19-ent.k-remark .c19-what { color: var(--c19-red); } .c19-ent .c19-what { border-left: 0; font-size: 14.5px; } .c19-ent.k-adjust { background: #f6f0df; } .c19-ent.k-sign { background: #e0efe5; } .c19-ent.k-sign .c19-what { font-family: var(--c19-serif); font-style: italic; color: var(--c19-ink); }
.c19-ent.k-live { background: rgba(29, 78, 137, .07); } .c19-ent.k-live .c19-what { color: var(--rf-live); font-weight: 600; } .c19-ent.k-ghost { color: var(--rf-muted); } .c19-ent.k-ghost .c19-what { font-style: italic; }
.c19-ent.g-notreached { background: repeating-linear-gradient(135deg, transparent 0 7px, rgba(164, 38, 44, .16) 7px 8px); color: var(--c19-red); } .c19-ent.g-pending { border-bottom-style: dashed; }
.c19-carry { margin-top: auto; padding: 5px 10px 6px 12px; font: 12.5px/1.4 var(--rf-mono); color: var(--c19-ink); background: rgba(20, 83, 45, .07); border-top: 1px solid var(--c19-ink); } .c19-carry b { font-family: var(--rf-font); font-weight: 700; margin-right: 4px; }
.c19-cmp-tot { border-top: 2px solid var(--c19-ink); border-bottom: 5px double var(--c19-ink); background: #e1eee6; } .c19-cmp-tot > div { padding: 7px 12px; font: 700 14px/1.4 var(--rf-mono); color: var(--c19-ink); } .c19-cmp-tot > div:first-child { font: 700 15px var(--c19-serif); } .c19-cmp-tot > div + div { border-left: 3px double var(--c19-rule2); } .c19-cmp-tot .c19-ck { font-size: 14px; }

@container sheet (max-width: 999px) { .c19-scroll { --cols: 54px 86px minmax(0, 1fr) 48px 58px 62px 100px; } .c19-colhead span { padding-left: 6px; padding-right: 6px; } .c19-line > span { padding-left: 6px; padding-right: 6px; } }
@container sheet (max-width: 759px) { .c19-scroll { --cols: 50px 42px minmax(0, 1fr) 42px 54px 54px 90px; } .c19-tot .c19-ck, .c19-ck { font-size: 13px; } .c19-st { padding-left: 4px !important; padding-right: 2px !important; } .c19-st .c19-sn, .c19-colhead i { display: none; } .c19-t { padding-left: 8px !important; } .c19-cmp-head, .c19-grp, .c19-cmp-tot { grid-template-columns: 54px minmax(0, 1fr) minmax(0, 1fr); } .c19-gs span { display: none; } .c19-gs b { font-size: 19px; }
  .c19-bl { display: none; } .c19-bs { display: inline; } .c19-sh-t span { white-space: normal; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; } }
@container sheet (max-width: 900px) { .c19-stampbig { font-size: 16px; padding: 1px 9px; letter-spacing: .1em; } .c19-stampbig small { display: none; } .c19-btn { padding: 5px 9px; } }
@container sheet (max-width: 599px) {
  .c19-scroll { --cols: 54px 38px minmax(0, 1fr) 36px 46px 44px 76px; } .c19-colhead span:nth-child(2) { padding-left: 4px; padding-right: 2px; } .c19-ck, .c19-tot .c19-ck, .c19-ck.ok, .c19-tot .c19-ck.ok { font-size: 12.5px; } .c19-n, .c19-tot .c19-n { font-size: 13px; }
  .c19-cmp-head, .c19-grp, .c19-cmp-tot { grid-template-columns: 34px minmax(0, 1fr) minmax(0, 1fr); } .c19-gs { padding-left: 8px; padding-right: 4px; } .c19-ent { grid-template-columns: 42px minmax(0, 1fr); } .c19-ent .c19-t { padding-left: 6px !important; padding-right: 2px !important; } .c19-lh .c19-btn { margin-left: 0; } .c19-cmp-head > div { padding: 6px 8px 5px; }
  .c19-sh { display: grid; grid-template-columns: minmax(0, 1fr) auto; grid-template-rows: auto auto; align-content: center; align-items: center; gap: 1px 8px; padding: 2px 12px 2px 14px; } .c19-sh-t { display: contents; } .c19-sh-t h1 { grid-column: 1; grid-row: 1; font-size: 18px; } .c19-sh-t span { grid-column: 1; grid-row: 2; align-self: start; }
  .c19-stampbig { grid-column: 2; grid-row: 1; justify-self: end; margin: 3px 0 0; font-size: 13px; line-height: 1.05; letter-spacing: .08em; border-width: 2px; padding: 0 6px; transform: rotate(-2deg); } .c19-sh-b { grid-column: 2; grid-row: 2; gap: 6px; } .c19-sh-b .c19-btn { padding: 4px 8px; font-size: 13.5px; gap: 5px; }
  .c19-legend { display: none; } .c19-nkept { padding-left: 10px; padding-right: 10px; }
}
@container rf (max-width: 1250px) {
  .c19-left { width: 232px; } .c19-ribbon { padding-left: 16px; height: 66px; } .c19-rib-id i { display: none; } .c19-rib-id b { font-size: 20px; } .c19-rib-state, .c19-rib-clock, .c19-rb { padding: 0 12px; } .c19-rb { min-width: 58px; } .c19-rb.ck { min-width: 92px; } .c19-rb b { font-size: 18px; } .c19-rib-clock b { font-size: 21px; } .c19-rib-go { min-width: 0; padding: 0 12px; } .c19-rib-go span { display: none; }
  .c19-sign { padding: 7px 14px 8px 16px; } .c19-sg-q { font-size: 16.5px; } .c19-opts { margin: 5px 0 4px; }
  .c19-opt span { font-size: 12.5px; -webkit-line-clamp: 2; } .c19-drawer.is-open { width: 380px; } .c19-drawer.is-wide.is-open { width: 400px; } .c19-drawer-in { width: 380px; } .c19-drawer.is-wide .c19-drawer-in { width: 400px; } .c19-memo { width: 320px; }
  .c19-sh { padding-left: 16px; } .c19-cmp-head, .c19-grp, .c19-cmp-tot { grid-template-columns: 62px minmax(0, 1fr) minmax(0, 1fr); } .c19-gs b { font-size: 19px; } .c19-gs span { display: none; } .c19-sec { padding: 8px 14px 4px; }
  .c19-brand { display: flex; align-items: baseline; gap: 8px; padding: 10px 14px 2px; } .c19-brand b { font-size: 21px; } .c19-ptag { display: none; } .c19-base { margin-bottom: 2px; } .c19-base code { font-size: 12px; } .c19-sec h2 { margin-bottom: 6px; } .c19-ix { padding: 6px 6px 6px 10px; } .c19-ix-t { font-size: 14px; }
  .c19-terms .rf-model { padding: 4px 10px; } .c19-sub2 { margin-top: 4px; font-size: 13px; } .c19-sk-h { margin: 7px 0 4px; } .c19-skills { gap: 4px; } .c19-skills .rf-skill { font-size: 13px; } .c19-keys { margin: 8px 14px 0; font-size: 12.5px; gap: 3px 10px; } .c19-next { margin-top: 7px; }
}
@media (prefers-reduced-motion: reduce) { .c19-stamp.is-fresh { animation: none; } }
`,
  mount: function (root, ctx) {
    var esc = ctx.esc, ui = ctx.ui, icon = ctx.icon, fmt = ctx.fmt;

    /* ---- how recorded events map onto diff hunks (UI only: the numbers come from the hunks themselves) ---- */
    var HUNKS_AT = { 118: ['trebook-1'], 168: ['rebook-0'], 233: ['rebook-1'], 310: ['rebook-2'], 402: ['waitlist-1'], 455: ['waitlist-2', 'events-1'], 502: ['docs-1', 'twait-1'] };
    var TOUCH_AT = { 372: ['booking/waitlist.py'] };
    var STEP41 = [1, 1, 2, 2, 3, 3];
    var BAD = { reject: 1, discard: 1, restart: 1, refund: 1 };

    var openRun = 42, compare = false, sel = '', dr = null, memo = false, evTab = 'checks';
    var L = null, drKey = '', lastSig = '', fresh = false, scrollSel = false, shownKey = '', lastScenario = '', tabKey = '', pinBottom = false, nextSig = '';
    var NA_NAME = { tokens: 'Tokens', cost: 'Cost', coverage: 'Coverage' };

    root.innerHTML = '<div class="c19-app"><aside class="c19-left" data-sc="left"></aside><div class="c19-stage"><div data-sc="ribbon" style="flex:none"></div>' +
      '<div class="c19-lower"><div class="c19-main"><div class="c19-mid"><section class="c19-sheet"><div class="c19-sh" data-sc="sh"></div><div class="c19-scroll" data-sc="scroll"></div></section>' +
      '<aside class="c19-drawer" data-sc="drawer" aria-label="Detail drawer"><div class="c19-drawer-in" data-sc="drawerin"></div></aside>' +
      '<section class="c19-memo" data-sc="memo" aria-label="Memo pad"><div class="c19-memo-h"><b>Memo pad</b><small>Chat with RockFlow</small><button type="button" class="c19-x" data-c19-memo data-fid="memoclose" aria-label="Close memo pad">' + icon('x', 15) + '</button></div>' +
      '<div class="c19-memo-b" data-sc="thread"></div><div class="c19-memo-f">' + ui.chatForm('Write a memo to RockFlow') + '</div></section></div>' +
      '<div class="c19-sign" data-sc="sign"></div></div>' +
      '<div class="c19-gutter"><button type="button" class="c19-tab" data-c19-memo data-fid="memotab" aria-label="Memo pad (chat)" aria-expanded="false"></button></div></div></div></div>';
    function $(n) { return root.querySelector('[data-sc="' + n + '"]'); }
    var elLeft = $('left'), elRibbon = $('ribbon'), elSh = $('sh'), elScroll = $('scroll'), elSign = $('sign'), elDrawer = $('drawer'), elDrawerIn = $('drawerin'), elMemo = $('memo'), elThread = $('thread');
    var elTab = root.querySelector('.c19-tab');

    /* ---------- the two ledgers ---------- */
    function ckState(v, r, prev) {
      var c = v.evidence.checks.candidate;
      if (/^Step 5 started/.test(r.text)) return 'started';
      if (/^Last heartbeat/.test(r.text)) return v.scenario === 'interrupted' ? 'norecord' : prev;
      if (/^Checks finished/.test(r.text) && c.status === 'pass') return 'pass';
      return prev;
    }
    function build42(v) {
      var idx = {}; v.diff.files.forEach(function (f) { f.hunks.forEach(function (h) { idx[h.id] = { f: f, h: h }; }); });
      var seen = {}, nf = 0, add = 0, del = 0, ck = 'none', rows = [];
      v.run.events.forEach(function (e) {
        var hs = (HUNKS_AT[e.t] || []).map(function (id) { return idx[id]; }).filter(Boolean), touched = (TOUCH_AT[e.t] || []).slice();
        var p = { f: nf, a: add, d: del, c: ck };
        hs.forEach(function (x) { touched.push(x.f.path); add += x.h.add; del += x.h.del; });
        touched.forEach(function (pth) { if (!seen[pth]) { seen[pth] = 1; nf++; } });
        var r = { key: '42:' + e.t, run: 42, kind: e.kind === 'beat' && v.scenario !== 'interrupted' ? 'event' : e.kind, t: e.t, at: e.at, step: e.step, text: e.text, hunks: hs };
        ck = ckState(v, r, ck);
        r.bal = { files: nf, add: add, del: del, ck: ck }; r.chg = { f: nf !== p.f, a: add !== p.a, d: del !== p.d, c: ck !== p.c };
        if (e.t === 141) r.tag = { t: 'proof, before', c: '' };
        if (/^Proof of fix/.test(e.text)) r.tag = { t: 'proof, after', c: '' };
        if (/passed with one caveat/.test(e.text)) r.tag = { t: 'one caveat', c: 'warn' };
        rows.push(r);
      });
      var last = rows.length ? rows[rows.length - 1].bal : { files: 0, add: 0, del: 0, ck: 'none' }, sc = v.scenario, st = v.steps, n;
      if (sc === 'running') {
        rows.push({ key: '42:live', run: 42, kind: 'live', live: true, step: v.run.stepNo, text: v.run.step.note + '. Still writing.', bal: last, chg: {} });
        for (n = v.run.stepNo + 1; n <= 7; n++) rows.push({ key: '42:g' + n, run: 42, kind: 'ghost', ghost: 'pending', step: n, text: st[n - 1].label, sub: st[n - 1].note, bal: last, chg: {}, ckNote: n === 5 ? 'not run yet' : '' });
      } else if (sc === 'interrupted') {
        rows.push({ key: '42:cause', run: 42, kind: 'remark', step: 5, text: v.run.cause + ' Steps 6 and 7 were not reached.', bal: last, chg: {} });
        for (n = 6; n <= 7; n++) rows.push({ key: '42:g' + n, run: 42, kind: 'ghost', ghost: 'notreached', step: n, text: st[n - 1].label, sub: 'Not reached', bal: last, chg: {} });
      }
      if (v.decision.answered) rows.push({ key: '42:sign', run: 42, kind: 'sign', step: v.run.stepNo, at: 'now', text: 'You signed off: ' + v.decision.answeredOption.label + '. ' + v.decision.answeredOption.consequence, bal: last, chg: {} });
      return { run: 42, rows: rows, merged: mergedRows(rows), tot: last, n: posted(rows) };
    }
    function build41(v) {
      var o = v.older, rows = [], nf = 0, add = 0, del = 0, n;
      o.events.forEach(function (e, i) {
        var beat = i === o.events.length - 1;
        rows.push({ key: '41:' + e.t, run: 41, kind: beat ? 'beat' : 'event', t: e.t, at: fmt.clock(e.t * 1000), step: STEP41[i], text: e.text, hunks: [], bal: { files: 0, add: 0, del: 0, ck: 'none' }, chg: {} });
      });
      rows.push({ key: '41:cause', run: 41, kind: 'remark', step: 3, text: 'Cause. ' + o.cause, bal: { files: 0, add: 0, del: 0, ck: 'none' }, chg: {} });
      nf = 1; add = o.diff.add; del = o.diff.del;
      var b = { files: nf, add: add, del: del, ck: 'none' };
      rows.push({ key: '41:adj', run: 41, kind: 'adjust', step: 3, text: 'Adjusting entry. ' + o.diff.path + ' holds half a change on the branch. No event recorded when it was written.', bal: b, chg: { f: true, a: true, d: true } });
      for (n = 4; n <= 7; n++) rows.push({ key: '41:g' + n, run: 41, kind: 'ghost', ghost: 'notreached', step: n, text: v.steps[n - 1].label, sub: 'Not reached', bal: b, chg: {} });
      if (v.decisions[1] && v.decisions[1].answered) rows.push({ key: '41:sign', run: 41, kind: 'sign', step: 3, at: 'now', text: 'You decided: ' + v.decisions[1].answeredOption.label + '. ' + v.decisions[1].answeredOption.consequence, bal: b, chg: {} });
      return { run: 41, rows: rows, merged: mergedRows(rows), tot: b, n: posted(rows) };
    }
    function posted(rows) { return rows.filter(function (r) { return !r.ghost && !r.live; }).length; }
    function findRow(key) { var r = null; [42, 41].forEach(function (n) { L[n].rows.concat(L[n].merged).forEach(function (x) { if (x.key === key) r = x; }); }); return r; }
    function rowEls() { return Array.prototype.slice.call(elScroll.querySelectorAll('[data-row]')); }
    function rowEl(key) { var all = rowEls(), i; for (i = 0; i < all.length; i++) if (all[i].getAttribute('data-row') === key) return all[i]; return null; }
    /* Names and ids contain '::' and '_': offer a break after them so a long test name wraps at a boundary instead of mid-token. */
    function wb(t) { return esc(t).replace(/(::|_)/g, '$1<wbr>'); }
    function ckLabel(state, v) { var c = v.evidence.checks.candidate; return { none: 'not run', started: 'started', norecord: 'not recorded', pass: c.passed + ' of ' + c.total }[state] || ''; }

    /* ---------- small pieces ---------- */
    function monoChip(s) { return '<button type="button" class="rf-skill sm is-applied" data-rf="skill" data-act="skill-info" data-skill="' + esc(s.id) + '" title="' + esc(s.name) + '" aria-label="Skill: ' + esc(s.name) + '" aria-haspopup="dialog"><span class="rf-skill-mono">' + esc(s.mono) + '</span></button>'; }
    function skillsOf(r, v) {
      var ids = [];
      if (r.kind === 'skill') return v.skills.filter(function (s) { return s.applied; });
      (r.hunks || []).forEach(function (x) { x.h.skills.forEach(function (id) { if (ids.indexOf(id) < 0) ids.push(id); }); });
      return v.skills.filter(function (s) { return ids.indexOf(s.id) >= 0; });
    }
    function whatInner(r, v) {
      var sk = skillsOf(r, v), h = (r.live ? '<span class="rf-dot t-live" aria-hidden="true"></span>' : '') + '<span class="c19-wt">' + wb(r.text) + '</span>';
      if (r.tag) h += '<span class="c19-tagc ' + r.tag.c + '">' + esc(r.tag.t) + '</span>';
      if (sk.length) h += '<span class="c19-chips">' + sk.map(monoChip).join('') + '</span>';
      if (r.sub) h += '<span class="c19-sub">' + esc(r.sub) + '</span>';
      return h;
    }
    function ckHtml(r, v) {
      var s = r.bal.ck, c = v.evidence.checks.candidate;
      if (r.ghost === 'pending' && r.ckNote) return '<span class="c19-ck na">' + r.ckNote + '</span>';
      if (r.ghost) return '';
      if (r.run === 41) return '';
      if (s === 'started') return '<span class="c19-ck st">started</span>';
      if (s === 'norecord') return '<span class="c19-ck nr">not recorded</span>';
      if (s === 'pass') return '<span class="c19-ck ok' + (r.chg.c ? '' : ' carried') + '">' + c.passed + ' of ' + c.total + '</span>';
      return '';
    }
    function numCells(r, v) {
      var b = r.bal, has = b.files > 0 && !r.ghost;
      return '<span class="c19-n f' + (r.chg.f ? ' chg' : '') + '" role="gridcell">' + (has ? b.files : '') + '</span><span class="c19-n a' + (r.chg.a ? ' chg' : '') + '" role="gridcell">' + (has ? '+' + b.add : '') + '</span><span class="c19-n d' + (r.chg.d ? ' chg' : '') + '" role="gridcell">' + (has ? '−' + b.del : '') + '</span><span class="c19-n c" role="gridcell">' + ckHtml(r, v) + '</span>';
    }
    function stepCell(r, prev, v) {
      if (r.kind === 'sign') return '<b>you</b>';
      if (r.stepSpan) return '<b>' + r.stepSpan + '</b>';
      if (prev && prev.step === r.step && prev.kind !== 'sign') return '<i class="c19-dit" aria-label="same step">″</i>';
      var s = v.steps[r.step - 1];
      return '<b>' + r.step + '</b><span class="c19-sn">' + esc(s ? s.short : '') + '</span>';
    }
    function lineHtml(r, prev, v) {
      var newStep = !prev || prev.step !== r.step || r.kind === 'sign';
      var cls = 'c19-line k-' + r.kind + (r.ghost ? ' g-' + r.ghost : '') + (newStep && prev ? ' is-newstep' : '') + (sel === r.key ? ' is-sel' : '');
      var time = r.live ? '<span data-rf="elapsed">' + esc(v.run.elapsedText) + '</span>' : (r.at ? esc(r.at) : '');
      return '<div class="' + cls + '" role="row" tabindex="' + (tabKey === r.key ? 0 : -1) + '" data-row="' + esc(r.key) + '" data-fid="row:' + esc(r.key) + '" aria-selected="' + (sel === r.key) + '">' +
        '<span class="c19-t" role="gridcell">' + time + '</span><span class="c19-st" role="gridcell">' + stepCell(r, prev, v) + '</span><span class="c19-what" role="gridcell">' + whatInner(r, v) + '</span>' + numCells(r, v) + '</div>';
    }
    function mergedRows(rows) {
      var out = [], i = 0;
      while (i < rows.length) {
        var r = rows[i];
        if (r.ghost === 'notreached') {
          var j = i; while (j + 1 < rows.length && rows[j + 1].ghost === 'notreached') j++;
          if (j > i) { out.push(Object.assign({}, r, { key: r.run + ':g' + r.step + '-' + rows[j].step, stepSpan: r.step + '–' + rows[j].step, text: 'Steps ' + r.step + ' to ' + rows[j].step + ' were not reached.', sub: 'Ruled off. Nothing was recorded for them.' })); i = j + 1; continue; }
        }
        out.push(r); i++;
      }
      return out;
    }
    function ckTotal(v, run) {
      var c = v.evidence.checks.candidate;
      if (run === 41) return '<span class="c19-ck na">none recorded</span>';
      if (c.status === 'pass') return '<span class="c19-ck ok">' + c.passed + ' of ' + c.total + '</span>';
      return c.status === 'not_run' ? '<span class="c19-ck nr">not recorded</span>' : '<span class="c19-ck na">not run yet</span>';
    }
    /* Metrics the runner or project cannot give: always n/a, with the reason written out where everyone can read it (not only as a tooltip). */
    function nkeptHtml(v, scope) {
      var na = v.metrics.filter(function (m) { return !m.available && NA_NAME[m.key]; }), seen = {}, why = [];
      /* a reason that starts "Needs ..." only points back at another n/a metric (cost needs tokens): say the root causes once; each chip still carries its own full reason */
      na.forEach(function (m) { if (!seen[m.reason] && !/^Needs\b/.test(m.reason)) { seen[m.reason] = 1; why.push(m.reason); } });
      return '<div class="c19-nkept"><b>Not kept on ' + scope + '</b>' + na.map(function (m) { return esc(NA_NAME[m.key]) + ui.metricValue(m); }).join(' ') + '<span class="c19-nk-why">' + esc(why.join(' ')) + '</span></div>';
    }
    /* Legend for the two-letter skill codes in the entries: only the skills that actually shaped a line on the ledger(s) shown. */
    function legendHtml(v) {
      var seen = {};
      L[42].rows.forEach(function (r) { skillsOf(r, v).forEach(function (s) { seen[s.id] = 1; }); });
      var list = v.skills.filter(function (s) { return seen[s.id]; });
      if (!list.length) return '';
      return '<div class="c19-legend"><b>Skill codes</b>' + list.map(function (s) { return '<span><i>' + esc(s.mono) + '</i>' + esc(s.name) + '</span>'; }).join('') + '</div>';
    }
    function totalsHtml(v, run) {
      var t = L[run].tot, sc = v.scenario, label = run === 41 ? 'Totals at the stop' : (sc === 'running' ? 'Totals so far' : (sc === 'interrupted' ? 'Totals at the last entry' : 'Totals'));
      return '<div class="c19-foot"><div class="c19-tot"><span class="lab">' + label + '<em>' + L[run].n + ' entries' + (sc === 'running' && run === 42 ? ', still posting' : '') + '</em></span>' +
        '<span class="c19-n f">' + t.files + '</span><span class="c19-n a">+' + t.add + '</span><span class="c19-n d">−' + t.del + '</span><span class="c19-n c">' + ckTotal(v, run) + '</span></div>' + nkeptHtml(v, 'this ledger') + (run === 42 ? legendHtml(v) : '') + '</div>';
    }

    /* ---------- single ledger and compare ---------- */
    function ledgerHtml(v, run) {
      var rows = L[run].merged, prev = null, h = '<div class="c19-grid" role="grid" aria-label="Ledger of run #' + run + '"><div class="c19-colhead" role="row"><span role="columnheader">Time</span><span role="columnheader">Step</span><span class="what" role="columnheader">What happened</span><span class="n" role="columnheader">Files</span><span class="n" role="columnheader">Added</span><span class="n" role="columnheader">Removed</span><span class="n" role="columnheader">Checks<i style="font-style:normal"> passed</i></span></div><div class="c19-rows" role="rowgroup">';
      rows.forEach(function (r) { h += lineHtml(r, prev, v); prev = r; });
      var stopped = run === 41 || v.scenario === 'interrupted';
      h += '</div></div><div class="c19-fill' + (stopped ? ' is-ruled' : '') + '" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i><i></i><i></i></div>' + totalsHtml(v, run);
      return h;
    }
    function entHtml(r, v) {
      var time = r.live ? '<span data-rf="elapsed">' + esc(v.run.elapsedText) + '</span>' : (r.at ? esc(r.at) : '—');
      return '<div class="c19-ent k-' + r.kind + (r.ghost ? ' g-' + r.ghost : '') + (sel === r.key ? ' is-sel' : '') + '" role="button" tabindex="' + (tabKey === r.key ? 0 : -1) + '" data-row="' + esc(r.key) + '" data-fid="row:' + esc(r.key) + '" aria-pressed="' + (sel === r.key) + '"><span class="c19-t">' + (r.kind === 'sign' ? 'you' : time) + '</span><span class="c19-what">' + whatInner(r, v) + '</span></div>';
    }
    function carryHtml(r, v) {
      var b = r.bal; if (!b.files) return '';
      return '<div class="c19-carry"><b>Carried forward</b>' + b.files + (b.files === 1 ? ' file' : ' files') + ' · +' + b.add + ' −' + b.del + ' · checks ' + ckLabel(b.ck, v) + '</div>';
    }
    function laneHtml(run, n, v) {
      var rows = L[run].rows.filter(function (r) { return r.step === n; });
      if (!rows.length) return '<div class="c19-lane"></div>';
      var h = '<div class="c19-lane">' + rows.map(function (r) { return entHtml(r, v); }).join(''), last = null;
      rows.forEach(function (r) { if (!r.ghost) last = r; });
      if (last) h += carryHtml(last, v);
      return h + '</div>';
    }
    function laneHead(run, v) {
      var r = run === 42 ? v.run : v.older, tone = run === 42 ? v.tone : 'stop', label = run === 42 ? v.run.statusLabel : v.older.statusLabel;
      return '<div class="c19-lh"><b>Run #' + run + '</b><span class="c19-chip t-' + tone + '">' + esc(label) + '</span><button type="button" class="c19-btn" data-rf-open="evidence" data-c19-ev="' + run + '" data-fid="ev' + run + '">' + icon('evidence', 14) + 'Checks and diff</button></div><div class="c19-lh-t">' + esc(r.title) + '</div>';
    }
    function compareHtml(v) {
      var h = '<div class="c19-cmp-head"><div></div><div>' + laneHead(42, v) + '</div><div>' + laneHead(41, v) + '</div></div>';
      for (var n = 1; n <= 7; n++) {
        var s = v.steps[n - 1];
        h += '<div class="c19-grp"><div class="c19-gs"><b>' + n + '</b><span>' + esc(s.short) + '</span></div>' + laneHtml(42, n, v) + laneHtml(41, n, v) + '</div>';
      }
      var t2 = L[42].tot, t1 = L[41].tot;
      h += '<div class="c19-foot"><div class="c19-cmp-tot"><div>Totals</div><div>' + t2.files + ' files · +' + t2.add + ' −' + t2.del + ' · checks ' + ckTotal(v, 42) + '</div><div>' + t1.files + ' file · +' + t1.add + ' −' + t1.del + ' · checks ' + ckTotal(v, 41) + '</div></div>' + nkeptHtml(v, 'either ledger') + legendHtml(v) + '</div>';
      return h;
    }

    /* ---------- chrome: ribbon, header, sign-off, left column ---------- */
    function ribbonHtml(v) {
      var r = v.run, t = L[42].tot, stop = v.scenario === 'interrupted', isOpen = openRun === 42 && !compare;
      var c = v.evidence.checks.candidate;
      var ckv = c.status === 'pass' ? '<b>' + c.passed + ' of ' + c.total + '</b>' : '<b class="txt">' + (c.status === 'not_run' ? 'Not recorded' : 'Not run yet') + '</b>';
      return '<button type="button" class="c19-ribbon t-' + v.tone + (isOpen ? ' is-open' : '') + '" data-c19-open="42" data-fid="rib" aria-pressed="' + isOpen + '"><span class="c19-sr">Pinned run. Press to open its ledger.</span>' +
        '<span class="c19-rib-id"><b>' + icon('pin', 18) + 'Run ' + esc(r.num) + '</b><i>' + esc(r.title) + '</i></span>' +
        '<span class="c19-rib-state"><span class="c19-chip t-' + v.tone + '" data-rf="status">' + ui.dot(v.tone) + esc(r.statusLabel) + '</span>' +
        '<span class="c19-rib-step"><span data-rf="step">' + (stop ? 'Stopped at step ' : 'Step ') + r.stepNo + ' of 7 · ' + esc(r.step.short) + '</span><span class="c19-notch" aria-hidden="true">' + v.steps.map(function (s) { return '<i class="' + (s.state === 'done' || s.state === 'current' || s.state === 'stopped' ? s.state : '') + '"></i>'; }).join('') + '</span></span></span>' +
        '<span class="c19-rib-clock"><small>' + (stop ? 'Stopped at' : (v.scenario === 'ready' ? 'Total time' : 'Elapsed')) + '</small><b data-rf="elapsed">' + esc(r.elapsedText) + '</b></span>' +
        '<span class="c19-rb"><small>Files</small><b>' + t.files + '</b></span><span class="c19-rb"><small>Added</small><b>+' + t.add + '</b></span><span class="c19-rb"><small>Removed</small><b>−' + t.del + '</b></span><span class="c19-rb ck"><small>Checks passed</small>' + ckv + '</span>' +
        '<span class="c19-rib-go">' + (isOpen ? icon('chevron-down', 15) + '<span>Ledger open</span>' : icon('chevron-right', 15) + '<span>Open ledger</span>') + '</span></button>';
    }
    function shHtml(v) {
      if (compare) return '<div class="c19-sh-t"><h1>Runs #42 and #41</h1><span>Lined up by step. Read across to see what each run had done by then.</span></div><div class="c19-sh-b"><button type="button" class="c19-btn" data-c19-compare data-fid="cmp" aria-pressed="true">' + icon('layers', 15) + 'Compare: on</button></div>';
      var r = openRun === 42 ? v.run : v.older, stop = openRun === 41 || v.scenario === 'interrupted';
      return '<div class="c19-sh-t"><h1>Run #' + openRun + ' ledger</h1><span>' + esc(r.title) + '</span></div>' +
        (stop ? '<div class="c19-stampbig" aria-hidden="true">Interrupted<small>' + (openRun === 41 ? esc(v.older.stoppedAgo) + ' · rate limit' : 'runner ended, cause not recorded') + '</small></div>' : '') +
        '<div class="c19-sh-b"><button type="button" class="c19-btn" data-c19-compare data-fid="cmp" aria-pressed="false">' + icon('layers', 15) + '<span class="c19-bl">Compare with #' + (openRun === 42 ? 41 : 42) + '</span><span class="c19-bs">Compare</span></button>' +
        '<button type="button" class="c19-btn solid" data-rf-open="evidence" data-c19-ev="' + openRun + '" data-fid="ev' + openRun + '">' + icon('evidence', 15) + '<span class="c19-bl">Show checks and diff</span><span class="c19-bs">Checks and diff</span></button></div>';
    }
    function signHtml(v) {
      var d = v.decision, sc = v.scenario, lead = { running: 'Confirmed by', interrupted: 'Decided by', ready: 'Approved by' }[sc], ans = d.answered ? d.answeredOption : null;
      var others = v.decisions.slice(1), waiting = others.filter(function (x) { return x.pending; }).length;
      var h = '<div class="c19-sg" data-rf="decision" data-decision="' + esc(d.id) + '"><div class="c19-sg-head">';
      h += '<div class="c19-sg-k"><span class="c19-flag ' + (d.blocking ? '' : 'soft') + '">' + (d.blocking ? 'Blocking' : 'Not blocking') + '</span>' + esc(d.due) + ' · run #42<button type="button" class="c19-open-btn" data-c19-item="all" data-fid="items-all">' + waiting + ' open item' + (waiting === 1 ? '' : 's') + '</button></div><p class="c19-sg-q" title="' + esc(d.why) + '">' + esc(d.question) + '</p></div><div class="c19-sg-main">';
      h += '<div class="c19-opts" role="group" aria-label="Options">' + d.options.map(function (o) {
        var on = d.answered === o.id;
        return '<button type="button" class="c19-opt' + (on ? ' is-chosen' : '') + '" data-rf="option" data-act="answer" data-decision="' + esc(d.id) + '" data-option="' + esc(o.id) + '" data-fid="opt:' + esc(o.id) + '" aria-pressed="' + on + '" title="' + esc(o.hint) + '"><b>' + esc(o.label) + (o.recommended ? '<em>recommended</em>' : '') + '</b><span>' + esc(o.hint) + '</span></button>';
      }).join('') + '</div>';
      if (d.checklist) h += '<div class="c19-strip" aria-label="Checked before signing">' + d.checklist.map(function (c) { return '<span title="' + esc(c.detail) + '">' + icon(c.ok ? 'check' : 'x', 13) + '<b>' + esc(c.label) + '</b></span>'; }).join('') + '</div>';
      h += '<div class="c19-appr"><span>' + lead + '</span><span class="c19-appr-line">' + (ans ? '<span class="c19-stamp ' + (BAD[ans.id] ? 'bad' : '') + (fresh ? ' is-fresh' : '') + '">' + esc(ans.label) + '<small>simulated</small></span><span class="c19-cons-t" title="' + esc(ans.consequence) + '">' + esc(ans.consequence) + '</span><button type="button" class="rf-linkbtn c19-undo" data-act="unanswer" data-decision="' + esc(d.id) + '" data-fid="undo">Undo</button>' : '<i>Awaiting your decision. Nothing is signed.</i>') + '</span></div>';
      h += '</div><div class="c19-sg-side"><h3>' + (d.checklist ? 'Checked before signing' : 'Why you are asked') + '</h3>';
      h += d.checklist ? '<ul class="c19-ticks">' + d.checklist.map(function (c) { return '<li>' + icon(c.ok ? 'check' : 'x', 14) + '<div><b>' + esc(c.label) + '</b> <span>' + esc(c.detail) + '</span></div></li>'; }).join('') + '</ul>' : '<p class="c19-why">' + esc(d.why) + '</p>';
      h += '</div><div class="c19-sg-side"><h3>Open items<span>' + waiting + ' waiting</span></h3><ul class="c19-items">' + others.map(function (o) {
        var here = o.id === 'resume-41' && (openRun === 41 || compare);
        return '<li><button type="button" class="c19-item' + (o.answered ? ' is-done' : '') + (here ? ' is-here' : '') + '" data-c19-item="' + esc(o.id) + '" data-fid="item:' + esc(o.id) + '" title="' + esc(o.question) + '">' + icon(o.answered ? 'check' : 'dashed', 14) + '<span><span class="c19-item-q">' + esc(o.question) + '</span>' + (o.answered ? '<em>' + esc(o.answeredOption.label) + ' (simulated)</em>' : (here ? '<em>About the ledger you are reading</em>' : '')) + '</span></button></li>';
      }).join('') + '</ul></div></div>';
      return h;
    }
    function docBtn(id, label, count) {
      var on = !!(dr && dr.type === 'doc' && dr.id === id);
      return '<button type="button" class="c19-btn" data-c19-doc="' + id + '" data-fid="doc-' + id + '" aria-pressed="' + on + '" title="Open the ' + label.toLowerCase() + ' in the side drawer">' + icon('chevron-right', 13) + label + (count === '' ? '' : '<em>' + count + '</em>') + '</button>';
    }
    function chipsOf(v, applied) {
      return v.skills.filter(function (s) { return !!s.applied === applied; }).map(function (s) {
        var h = ui.skillChip(s);
        return s.applied && !s.queued ? h.replace('class="rf-skill', 'class="rf-skill is-dropped') : h;
      }).join('');
    }
    /* What the user asked to change for the NEXT run, kept on screen: the run in flight keeps what it started with. */
    function nextHtml(v) {
      var add = v.skills.filter(function (s) { return s.queued && !s.applied; }), out = v.skills.filter(function (s) { return s.applied && !s.queued; }), md = v.models.changed;
      if (!add.length && !out.length && !md) return '';
      return '<div class="c19-next"><h3>Next run</h3><ul>' + (md ? '<li><b></b><i>Writer</i> ' + esc(v.models.next.name) + '</li>' : '') +
        add.map(function (x) { return '<li class="a"><b>+</b><span>' + esc(x.name) + '</span></li>'; }).join('') + out.map(function (x) { return '<li class="d"><b>−</b><span>' + esc(x.name) + '</span></li>'; }).join('') +
        '</ul><p>Run ' + esc(v.run.num) + ' keeps its own model and skills.</p></div>';
    }
    function leftHtml(v) {
      var p = v.project, st = function (r) { return r === 42 ? { cls: v.tone === 'stop' ? 'stop' : (v.tone === 'live' ? 'live' : ''), t: ui.dot(v.tone) + v.run.statusLabel + (v.run.statusLabel.length > 16 ? '' : ' · ' + v.run.stepNo + ' of 7') } : { cls: 'stop', t: ui.dot('stop') + 'Interrupted ' + v.older.stoppedAgo }; };
      var h = '<div class="c19-brand"><b>RockFlow</b><span>Run ledgers</span></div>';
      h += '<div class="c19-sec"><h2>Project</h2><div class="c19-pname">' + esc(p.name) + '</div><div class="c19-ptag">' + esc(p.tagline) + '</div><div class="c19-base"><code>main ' + esc(p.baseCommit) + '</code> · ' + p.baseChecks + ' checks pass</div>' +
        '<div class="c19-docs">' + docBtn('brief', 'Brief', '') + docBtn('notes', 'Notes', v.notes.length) + '</div></div>';
      h += '<div class="c19-sec"><h2>Runs<span>read one, pin one</span></h2><div class="c19-idx">' + [42, 41].map(function (n) {
        var s = st(n), r = n === 42 ? v.run : v.older, on = openRun === n && !compare;
        return '<button type="button" class="c19-ix' + (on ? ' is-open' : '') + '" data-c19-open="' + n + '" data-fid="ix' + n + '" aria-pressed="' + on + '" title="' + esc(r.title) + '"><span class="c19-ix-n">#' + n + '</span><span class="c19-ix-t">' + esc(r.title) + '</span><span class="c19-ix-s ' + s.cls + '">' + s.t + '</span></button>';
      }).join('') + '</div></div>';
      h += '<div class="c19-sec c19-terms"><h2>Terms<span>model and skills</span></h2>' + ui.modelChip(v) +
        '<p class="c19-sub2"><b>' + esc(v.models.reviewer.name) + '</b> reviews. Always a different model.</p>' +
        '<div class="c19-sk-h">Applied to ' + esc(v.run.num) + '<span>' + v.skills.filter(function (s) { return s.applied; }).length + '</span></div><div class="c19-skills">' + chipsOf(v, true) + '</div>' +
        '<div class="c19-sk-h">Available<span>' + v.skills.filter(function (s) { return !s.applied; }).length + '</span></div><div class="c19-skills">' + chipsOf(v, false) + '</div>' + nextHtml(v) + '</div>';
      h += '<div class="c19-keys"><span><kbd>1</kbd><kbd>2</kbd> runs</span><span><kbd>C</kbd> compare</span><span><kbd>E</kbd> evidence</span><span><kbd>M</kbd> memo</span><span><kbd>↑</kbd><kbd>↓</kbd> lines</span><span><kbd>Esc</kbd> back</span></div>';
      return h;
    }

    /* ---------- drawer ---------- */
    function dHead(kick, title) { return '<div class="c19-dh"><div><div class="c19-dk">' + kick + '</div><h3>' + esc(title) + '</h3></div><button type="button" class="c19-x" data-c19-close data-fid="dclose" aria-label="Close drawer">' + icon('x', 15) + '</button></div>'; }
    function balHtml(r, v) {
      var b = r.bal, cls = ckLabel(b.ck, v);
      if (r.ghost) return '';
      return '<div class="c19-dbal"><h4>Balances after this line</h4>' + (b.files ? '<div class="c19-dbal-g"><div><small>Files</small>' + b.files + '</div><div><small>Added</small>+' + b.add + '</div><div><small>Removed</small>−' + b.del + '</div><div><small>Checks passed</small><span class="t">' + cls + '</span></div></div>' : '<p class="c19-sub2">Nothing has been posted to the files yet.</p>') + '</div>';
    }
    function miniDiff(lines) { return '<div class="rf-diff"><div class="rf-diff-head"><span class="rf-diff-status">Edited</span><code>' + esc(lines.path) + '</code><span class="rf-diff-stat"><b class="a">+' + lines.add + '</b> <b class="d">−' + lines.del + '</b></span><span class="rf-diff-partial">unfinished</span></div>' + lines.lines.map(function (l) { return '<div class="rf-dl ' + (l[0] === '+' ? 'add' : (l[0] === '-' ? 'del' : 'ctx')) + '"><i></i><b>' + (l[0] === ' ' ? '' : l[0]) + '</b><code>' + esc(l[1]) + '</code></div>'; }).join('') + '</div>'; }
    function proofBlock(v) {
      var p = v.evidence.proof;
      return '<h4>Proof of fix · ' + esc(p.statusLabel) + '</h4><p><code>' + esc(p.test) + '</code></p><p><b>On main:</b> ' + esc(p.before.detail) + '</p><p><b>On the candidate:</b> ' + (p.after.recorded ? esc(p.after.detail) : ui.unavailable(p.after.detail) + ' ' + esc(p.after.detail)) + '</p>';
    }
    function checksBlock(v) {
      var e = v.evidence, c = e.checks.candidate;
      return '<h4>Checks</h4><p><b>Main:</b> ' + esc(e.checks.base.label) + '</p><p><b>Candidate:</b> ' + (c.status === 'pass' ? esc(c.label) : ui.unavailable('Not recorded') + ' <b>Not recorded.</b> ' + esc(c.label)) + '</p>' + (c.status === 'pass' ? ui.testRows(v) : '');
    }
    function lineDetail(r, v) {
      var kick = 'Run #' + r.run + (r.at ? ' · ' + r.at : '') + (r.step ? ' · step ' + r.step : ''), b = '';
      if (r.hunks && r.hunks.length) b += '<h4>The change on this line</h4>' + r.hunks.map(function (x) { return ui.diff(x.f, { only: x.h.id, why: true, view: v }); }).join('');
      if (r.kind === 'skill') b += '<h4>Skills applied to run #42</h4>' + v.skills.filter(function (s) { return s.applied; }).map(function (s) { return '<p>' + ui.skillChip(s) + '<br><span class="muted">' + esc(s.contributes) + '</span></p>'; }).join('');
      if (r.run === 42 && (r.t === 141 || r.kind === 'proof')) b += proofBlock(v);
      if (r.run === 42 && (r.ck || r.bal.ck !== 'none') && (/^Step 5 started|^Checks finished/.test(r.text) || r.kind === 'beat')) b += checksBlock(v) + (r.kind === 'beat' ? '<p class="muted">The runner went quiet here. No check result was recorded, so none is shown.</p>' : '');
      if (r.kind === 'review') b += '<h4>Independent review · ' + esc(v.evidence.review.statusLabel) + '</h4><p>' + esc(v.evidence.review.reviewer) + ' reviews, a different model from the writer.</p>' + (v.evidence.review.caveat ? '<p><b>Caveat.</b> ' + esc(v.evidence.review.caveat) + '</p>' : '');
      if (r.kind === 'ready') b += '<h4>Candidate</h4><p>Branch <code>' + esc(v.run.branch) + '</code> at <code>' + esc(v.run.commit) + '</code>, based on <code>main ' + esc(v.run.baseCommit) + '</code>. Nothing is on main yet.</p>';
      if (r.kind === 'live') b += '<h4>Right now</h4><p>The runner is writing this file. The clock on this line and on the ribbon keeps counting. The diff so far is in Checks and diff.</p>';
      if (r.kind === 'remark' || r.kind === 'beat') b += '<h4>Cause</h4><p>' + esc(r.run === 42 ? v.run.cause : v.older.cause) + '</p>' + (r.run === 41 ? '<p class="muted">Last recorded: ' + esc(v.older.lastRecorded) + '</p>' : '<p class="muted">Last recorded: ' + esc(v.run.lastRecorded.text) + '</p>');
      if (r.kind === 'adjust') b += '<h4>Found on the branch</h4>' + miniDiff(v.older.diff) + '<p class="muted">The edit is on the branch but no ledger event says when it was written, so it is posted as an adjusting entry.</p>';
      if (r.kind === 'sign') b += '<h4>Your entry</h4><p>' + esc(r.text) + '</p><p class="muted">' + esc(ctx.copy.sim) + '</p>';
      if (r.ghost) b += '<h4>' + (r.ghost === 'notreached' ? 'Not reached' : 'Not started') + '</h4><p>' + esc(r.text) + (/[.]$/.test(r.text) ? ' ' : '. ') + esc(r.sub || '') + '</p><p class="muted">Nothing was recorded for this step, so no result is shown. A blank is not a pass.</p>';
      if (!b) { var s = r.run === 42 ? v.steps[r.step - 1] : null; b += '<h4>Step ' + r.step + (s ? ' · ' + esc(s.label) : '') + '</h4>' + (s ? '<p>' + esc(s.note) + '</p>' : '<p>' + esc(v.older.steps[r.step - 1].label) + '</p>'); }
      b += '<p style="margin-top:12px"><button type="button" class="c19-btn" data-c19-ev="' + r.run + '" data-fid="dev">' + icon('evidence', 14) + 'Show checks and diff</button></p>';
      return dHead(kick, r.ghost ? r.text : (r.kind === 'live' ? 'Writing now' : r.text)) + '<div class="c19-db">' + b + '</div>' + balHtml(r, v);
    }
    function evidenceHtml(v, run) {
      var tabs = [['checks', 'Checks'], ['diff', 'Diff'], ['proof', run === 42 ? 'Proof and review' : 'Why it stopped']];
      var head = dHead('Run #' + run + ' · supporting papers', 'Checks and diff') + '<div data-rf="evidence-view"><div class="c19-tabs" role="tablist">' + tabs.map(function (t) { return '<button type="button" role="tab" data-c19-tab="' + t[0] + '" data-fid="tab:' + t[0] + '" aria-selected="' + (evTab === t[0]) + '">' + t[1] + '</button>'; }).join('') + '</div><div class="c19-db">';
      var e = v.evidence, b = '';
      if (run === 41) {
        if (evTab === 'checks') b = '<div class="c19-verdict stop">Unverified. ' + esc(v.older.evidence) + '</div><p><b>Main:</b> ' + esc(e.checks.base.label) + '</p><p><b>Run #41:</b> ' + ui.unavailable('No checks were recorded.') + ' Not recorded.</p>';
        else if (evTab === 'diff') b = '<p class="muted">Half a change, found on the branch. Line numbers were not recorded.</p>' + miniDiff(v.older.diff);
        else b = '<h4>Last recorded</h4><p>' + esc(v.older.lastRecorded) + '</p><h4>Cause</h4><p>' + esc(v.older.cause) + '</p><h4>Model</h4><p>' + esc(v.older.model.name) + ' wrote this run.</p>';
        return head + b + '</div></div>';
      }
      if (evTab === 'checks') b = '<div class="c19-verdict ' + e.verdict.tone + '">' + esc(e.verdict.text) + '</div>' + checksBlock(v);
      else if (evTab === 'diff') b = '<p class="muted">' + esc(v.diff.note) + '</p>' + ui.diffAll(v, { why: true });
      else b = proofBlock(v) + '<h4>Independent review · ' + esc(e.review.statusLabel) + '</h4><p>' + (e.review.caveat ? esc(e.review.caveat) : ui.unavailable('Review has not started.') + ' Review has not started.') + '</p><h4>What a traveler sees</h4><p class="muted">' + esc(e.behavior.request) + '</p><div class="c19-ba"><div class="bad"><b>' + esc(e.behavior.before.label) + ': ' + esc(e.behavior.before.headline) + '</b>' + e.behavior.before.lines.map(esc).join('<br>') + '</div>' +
        (e.behavior.after ? '<div class="good"><b>' + esc(e.behavior.after.label) + ': ' + esc(e.behavior.after.headline) + '</b>' + e.behavior.after.lines.map(esc).join('<br>') + '</div>' : '<div><b>On the candidate</b>' + ui.unavailable('Not recorded') + ' ' + esc(e.behavior.afterNote) + '</div>') + '</div><h4>Scope and safety</h4><p>' + esc(e.scope.label) + '</p><p>' + esc(e.safety.label) + '</p>';
      return head + b + '</div></div>';
    }
    function itemHtml(v, id) {
      var list = id === 'all' ? v.decisions.slice(1) : v.decisions.filter(function (x) { return x.id === id; });
      if (!list.length) return '';
      return dHead('Open items · they do not block run #42', id === 'all' ? 'Open items' : list[0].question) + '<div class="c19-db">' + list.map(function (d) {
        return (id === 'all' ? '<h4>' + esc(d.question) + '</h4>' : '') + '<p>' + esc(d.why) + '</p><div class="c19-opts-d">' + ui.options(d) + '</div>';
      }).join('') + '</div>';
    }
    function docHtml(v, id) {
      var b = v.brief, list = function (a) { return '<ul>' + a.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul>'; };
      if (id === 'brief') return dHead('Project · ' + esc(v.project.name), 'Brief') + '<div class="c19-db"><p><b>' + esc(b.goal) + '</b></p><p>' + esc(b.request) + '</p><h4>Constraints</h4>' + list(b.constraints) + '<h4>Done when</h4>' + list(b.done) + (b.conventions && b.conventions.length ? '<h4>Conventions</h4>' + list(b.conventions) : '') + '</div>';
      return dHead('Project · what RockFlow remembers', 'Notes') + '<div class="c19-db">' + v.notes.map(function (n) { return '<div class="c19-note"><span class="c19-kind ' + n.kind + '">' + (n.kind === 'hypothesis' ? 'unverified' : n.kind) + '</span>' + esc(n.text) + '<span class="c19-nsrc">' + esc(n.source) + '</span></div>'; }).join('') + '</div>';
    }
    function drawerHtml(v) {
      if (!dr) return '';
      if (dr.type === 'doc') return docHtml(v, dr.id);
      if (dr.type === 'line') { var r = findRow(dr.key); if (!r) { dr = null; return ''; } return lineDetail(r, v); }
      if (dr.type === 'ev') return evidenceHtml(v, dr.run);
      return itemHtml(v, dr.id);
    }

    /* ---------- render ---------- */
    function sigOf() { var ae = root.getRootNode().activeElement; return ae && ae.getAttribute ? ae.getAttribute('data-fid') : null; }
    function focusedEl() { var ae = root.getRootNode().activeElement; return ae && ae !== root && root.contains(ae) ? ae : null; }
    /* One tab stop for the whole ledger: the selected line, else the last recorded line (single ledger) or the first entry (compare). */
    function tabKeyFor() {
      var rows = compare ? L[42].rows.concat(L[41].rows) : L[openRun].merged, last = null;
      if (sel && rows.some(function (r) { return r.key === sel; })) return sel;
      if (compare) return rows.length ? rows[0].key : '';
      rows.forEach(function (r) { if (!r.ghost) last = r; });
      return (last || rows[rows.length - 1] || {}).key || '';
    }
    /* Park the ledger on its newest lines, then nudge to a row boundary: the column head and the totals foot are sticky, so a plain
       scroll-to-end leaves the top row sliced under the head. The few pixels it takes are given back as blank ruled paper above the totals. */
    function anchorBottom() {
      var hd = elScroll.querySelector('.c19-colhead'), fill = elScroll.querySelector('.c19-fill'), hh = hd ? hd.offsetHeight : 0, rows = elScroll.querySelectorAll('.c19-line'), i, pick = null;
      elScroll.scrollTop = elScroll.scrollHeight;
      if (!hd || !fill || elScroll.scrollTop < 1) return;
      for (i = 0; i < rows.length; i++) { if (rows[i].offsetTop >= elScroll.scrollTop + hh - 0.5) { pick = rows[i]; break; } }
      if (!pick) return;
      var gap = pick.offsetTop - hh - elScroll.scrollTop;
      if (gap > 0.5 && gap < 120) { fill.style.minHeight = (fill.offsetHeight + gap) + 'px'; fill.classList.add('is-tiny'); elScroll.scrollTop = pick.offsetTop - hh; }
    }
    function render(v) {
      if (v.scenario !== lastScenario) { ctx.closePop(); lastScenario = v.scenario; }   /* a skill or model popover would keep the old scenario's text */
      var atBottom = elScroll.scrollHeight - elScroll.scrollTop - elScroll.clientHeight < 8, fid = sigOf(), fe = focusedEl(), nextSig0 = nextSig, sLeft = elLeft.scrollTop, sScroll = elScroll.scrollTop, sDr = elDrawerIn.scrollTop, lastDk = drKey, sThread = elThread.scrollTop;
      L = { 42: build42(v), 41: build41(v) };
      var sig = v.scenario + ':' + (v.decision.answered || ''); fresh = !!(lastSig && v.decision.answered && lastSig.split(':')[0] === v.scenario && lastSig !== sig); lastSig = sig;
      if (sel && !findRow(sel)) sel = '';
      tabKey = tabKeyFor();
      elLeft.innerHTML = leftHtml(v);
      elRibbon.innerHTML = ribbonHtml(v);
      elSh.innerHTML = shHtml(v);
      elScroll.innerHTML = compare ? compareHtml(v) : ledgerHtml(v, openRun);
      elScroll.classList.toggle('is-compare', compare);
      var key = v.scenario + ':' + openRun + ':' + compare, jump = key !== shownKey; shownKey = key;
      elSign.innerHTML = signHtml(v);
      var dh = drawerHtml(v);
      drKey = dr ? dr.type + ':' + (dr.key || dr.run || dr.id) + ':' + (dr.type === 'ev' ? evTab : '') : '';
      elDrawerIn.innerHTML = dh;
      elDrawer.classList.toggle('is-open', !!dh); elDrawer.classList.toggle('is-wide', !!dh && dr && dr.type === 'ev');
      elMemo.classList.toggle('is-open', memo); elTab.setAttribute('aria-expanded', String(memo));
      elTab.innerHTML = '<span>Chat memo</span><b>' + v.chat.messages.length + '</b>';
      elThread.innerHTML = ui.chatThread(v);
      var hd = elScroll.querySelector('.c19-colhead'), ft = elScroll.querySelector('.c19-foot');
      elScroll.style.setProperty('--c19-ph', (hd ? hd.offsetHeight : 34) + 'px'); elScroll.style.setProperty('--c19-pf', (ft ? ft.offsetHeight : 90) + 'px');
      elLeft.scrollTop = sLeft; elDrawerIn.scrollTop = drKey === lastDk ? sDr : 0;
      pinBottom = !compare && (jump || atBottom);
      if (jump && compare) elScroll.scrollTop = 0; else if (pinBottom) anchorBottom(); else elScroll.scrollTop = sScroll;
      /* the drawer slides over 260ms and re-wraps the ledger as it goes: settle on the newest lines again afterwards */
      if (pinBottom) ctx.after(300, function () { if (pinBottom && !compare) anchorBottom(); });
      elThread.scrollTop = memo ? elThread.scrollHeight : sThread;
      if (!ctx.static && fe && !fe.isConnected) {
        var f = fid ? root.querySelector('[data-fid="' + fid + '"]') : null;
        if (f) { try { f.focus({ preventScroll: true }); } catch (e) { /* ignore */ } }
        else ctx.focus();   /* what had focus is gone (another run's ledger, a closed drawer): keep the keys 1 2 C E M alive */
      }
      /* a change queued for the next run lands at the foot of the Terms block: bring it into view once, when it first appears or changes */
      var nb = elLeft.querySelector('.c19-next'); nextSig = nb ? nb.textContent : '';
      if (nb && nextSig !== nextSig0) { var need = nb.offsetTop + nb.offsetHeight + 12 - elLeft.clientHeight; if (need > elLeft.scrollTop) elLeft.scrollTop = need; }
      if (scrollSel) { scrollSel = false; pinBottom = false; var s = rowEl(sel); if (s) { s.scrollIntoView({ block: 'nearest' }); } }   /* a chosen line stays in view; do not re-park on the newest lines */
    }
    function redraw() { render(ctx.view()); }

    /* ---------- interaction ---------- */
    /* The drawer and the memo pad share the right edge: opening one closes the other, so neither can hide the other. */
    function openLedger(n) { openRun = n; compare = false; if (dr && dr.type === 'line') dr = null; if (dr && dr.type === 'ev') dr = { type: 'ev', run: n }; redraw(); }
    function toggleEv(n) { dr = dr && dr.type === 'ev' && dr.run === n ? null : { type: 'ev', run: n }; memo = false; redraw(); }
    function toggleDoc(id) { dr = dr && dr.type === 'doc' && dr.id === id ? null : { type: 'doc', id: id }; sel = ''; memo = false; redraw(); }
    function toggleItem(id) { dr = dr && dr.type === 'item' && dr.id === id ? null : { type: 'item', id: id }; sel = ''; memo = false; redraw(); }
    function toggleMemo() {
      memo = !memo; if (memo) { dr = null; sel = ''; }
      redraw();
      if (memo && !ctx.static) { var i = root.querySelector('.c19-memo input'); if (i) i.focus({ preventScroll: true }); }
    }
    function selectRow(key) {
      if (dr && dr.type === 'line' && dr.key === key) { dr = null; sel = ''; }
      else { sel = key; dr = { type: 'line', key: key }; memo = false; scrollSel = true; ctx.after(320, function () { var e = rowEl(sel); if (e && dr) e.scrollIntoView({ block: 'nearest' }); }); }
      redraw();
    }
    function back() {
      if (memo) memo = false; else if (dr) { dr = null; sel = ''; } else if (compare) compare = false; else if (openRun === 41) openRun = 42; else return false;
      redraw(); return true;
    }
    function focusRow(el) {
      pinBottom = false;
      rowEls().forEach(function (x) { x.tabIndex = -1; }); el.tabIndex = 0; tabKey = el.getAttribute('data-row');
      el.focus({ preventScroll: true }); el.scrollIntoView({ block: 'nearest' });
    }
    elScroll.addEventListener('wheel', function () { pinBottom = false; }, { passive: true });
    elScroll.addEventListener('pointerdown', function () { pinBottom = false; });
    root.addEventListener('click', function (e) {
      var t = e.target; if (!t.closest || t.closest('[data-act]') || t.closest('.rf-chatform')) return;
      var el = t.closest('[data-c19-open],[data-c19-compare],[data-c19-ev],[data-c19-close],[data-c19-tab],[data-c19-memo],[data-c19-item],[data-c19-doc],[data-row]');
      if (!el) return;
      if (el.hasAttribute('data-c19-open')) openLedger(parseInt(el.getAttribute('data-c19-open'), 10));
      else if (el.hasAttribute('data-c19-compare')) { compare = !compare; redraw(); }
      else if (el.hasAttribute('data-c19-ev')) toggleEv(parseInt(el.getAttribute('data-c19-ev'), 10));
      else if (el.hasAttribute('data-c19-close')) { dr = null; sel = ''; redraw(); }
      else if (el.hasAttribute('data-c19-tab')) { evTab = el.getAttribute('data-c19-tab'); redraw(); }
      else if (el.hasAttribute('data-c19-memo')) toggleMemo();
      else if (el.hasAttribute('data-c19-item')) toggleItem(el.getAttribute('data-c19-item'));
      else if (el.hasAttribute('data-c19-doc')) toggleDoc(el.getAttribute('data-c19-doc'));
      else if (el.hasAttribute('data-row')) selectRow(el.getAttribute('data-row'));
    });
    ctx.onKey(function (e) {
      var tg = e.target, k = e.key;
      if (tg && /^(input|textarea|select)$/i.test(tg.tagName)) { if (k === 'Escape' && memo) { memo = false; redraw(); ctx.focus(); } return; }
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      if (k === 'Escape') { if (back()) e.preventDefault(); return; }
      var inRow = tg && tg.closest ? tg.closest('[data-row]') : null;
      if (inRow && tg === inRow && (k === 'Enter' || k === ' ')) { e.preventDefault(); selectRow(inRow.getAttribute('data-row')); return; }
      if (/^(ArrowDown|ArrowUp|Home|End)$/.test(k)) {
        var all = rowEls(), cur = inRow, i, n;
        if (!inRow && tg && tg.closest && tg.closest('.c19-drawer, .c19-memo, .c19-sign, .c19-left, .rf-pop')) return;   /* those areas keep their own arrow keys */
        if (!all.length) return;
        if (k === 'Home') n = 0;
        else if (k === 'End') n = all.length - 1;
        else {
          if (!cur) cur = rowEl(sel) || rowEl(tabKey);   /* coming from outside the ledger: land on the selected or default line first */
          i = cur ? all.indexOf(cur) : -1;
          if (!inRow && i >= 0) n = i;
          else if (i < 0) n = k === 'ArrowDown' ? 0 : all.length - 1;
          else n = Math.max(0, Math.min(all.length - 1, i + (k === 'ArrowDown' ? 1 : -1)));
        }
        e.preventDefault(); focusRow(all[n]);
        return;
      }
      if (k === '1') openLedger(42); else if (k === '2') openLedger(41);
      else if (k === 'c' || k === 'C') { compare = !compare; redraw(); }
      else if (k === 'e' || k === 'E') toggleEv(compare ? 42 : openRun);
      else if (k === 'm' || k === 'M') { toggleMemo(); e.preventDefault(); }
    });
    ctx.subscribe(render);
  }
});
