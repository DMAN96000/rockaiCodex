/* c14 Living Brief. Family 3, Project workbenches.
   The project is a working document. Goal and Request are editable prose; the run, evidence, decision, skills and the rest are live blocks
   set between paragraphs. Type "/" on an empty line to insert one at the caret, drag a block by its grip (or use Up and Down on the grip)
   to change the order, and use the outline at the left to jump. Chat stays closed: "/ask" puts a simulated reply inline in the page. */
RF.register({
  id: 'c14', n: 14, family: 'workbench', name: 'Living Brief',
  oneLine: 'The project is a page you edit. Type / to drop the run, evidence or decision into it as live blocks, then drag them into reading order.',
  howItWorks: 'A narrow editorial page holds the brief as editable prose, with live blocks set between the paragraphs: the run, the evidence, the decision, skills and more. On an empty line, type / to insert a block at the caret; drag a block by its grip to reorder the page; the outline at the left jumps to any block. Chat has no panel: /ask puts a simulated reply inline.',
  tryThis: [
    'Click the empty line at the end of the page, type / then ev and press Enter. Evidence is already in the page, so it jumps there instead of adding a copy.',
    'Drag the grip at the left of the Decision block up above the Run block. A line shows where it will land. Or focus the grip and press Up or Down.',
    'Click the Goal or Request text and change a word. It is highlighted green and the page says "Draft, not saved".',
    'Type /ask why did main fail on the new test and press Enter. The reply lands inline, labelled simulated.',
    'Press the X on the Run block, then type /run on the empty line to bring it back.'
  ],
  bestFor: 'Writing and arranging the brief around the work, with the run and the evidence set inside the story.',
  tradeoff: 'Everything lives in one long column, so side-by-side comparison (the run next to its evidence) means scrolling or reordering.',
  visual: 'Quiet editorial page: Charter prose on white paper over a pale grey desk, live blocks set in with a coloured left rule.',
  accent: '#2f6b57',
  modules: {
    chat: 'Closed by default. /ask or the Ask button inserts a simulated reply block into the page.',
    model: 'Chip in the sticky top bar, plus a Model block (insert with /model) with the next-run picker.',
    skills: 'Monogram chips in the top bar and a Skills block with applied and available chips. Click one for its description.',
    project: 'The page itself: editable Goal and Request, a fold for constraints, and Files and Notes blocks on demand.',
    run: 'Run block near the top (status, clock, the seven steps) and a live status line in the top bar.',
    evidence: 'Evidence block, collapsed to four indicators. "Open evidence" unfolds checks, diff, proof and review in the page.',
    decisions: 'Decision block with its options, a "Needs you" pill in the top bar that jumps to it, and the rest of the queue inside.'
  },
  css: `
.rf-root { --rf-bg: #eceeef; --rf-surface: #fffefd; --rf-wash: #f6f8f7; --rf-wash2: #e6ebe9; --rf-fg: #1d2427; --rf-muted: #566267; --rf-line: #d3d9db;
  --rf-accent: #2f6b57; --rf-on-accent: #fff; --rf-ok: #2a7549; --rf-warn: #94600a; --rf-bad: #b03a2b; --rf-live: #2a62b0; --rf-add: #e1f2e5; --rf-del: #f9e3df;
  --rf-font: Inter, system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  --c14-serif: Charter, "Bitstream Charter", "Iowan Old Style", "Palatino Linotype", Georgia, serif; }
.c14-desk { position: absolute; inset: 0; display: flex; flex-direction: column; font-size: 13px; }
.c14-bar { flex: none; height: 56px; display: flex; align-items: center; gap: 16px; padding: 0 20px; background: #fffefd; border-bottom: 1px solid #cfd6d8; position: relative; z-index: 25; }
.c14-brand { display: flex; align-items: baseline; gap: 12px; white-space: nowrap; } .c14-brand b { font-size: 14.5px; font-weight: 750; letter-spacing: -.005em; }
.c14-crumb { display: inline-flex; align-items: center; gap: 4px; color: var(--rf-muted); }
.c14-tick { display: flex; align-items: center; gap: 12px; padding-left: 16px; border-left: 1px solid var(--rf-line); white-space: nowrap; }
.c14-clock { font-variant-numeric: tabular-nums; font-weight: 700; font-size: 15px; letter-spacing: .01em; }
.c14-hr { margin-left: auto; display: flex; align-items: center; gap: 14px; min-width: 0; }
.c14-skl { display: flex; align-items: center; gap: 9px; flex: none; } .c14-skl-c { display: flex; align-items: center; gap: 4px; } .c14-skl .sep { width: 1px; height: 18px; background: var(--rf-line); margin: 0 5px; }
.c14-skl-l { display: grid; line-height: 1.25; white-space: nowrap; } .c14-skl-l b { font-size: 13px; font-weight: 650; } .c14-skl-l small { font-size: 12px; color: var(--rf-muted); }
.c14-mono { position: relative; } .c14-mono .rf-skill-mono { width: 28px; height: 28px; font-size: 12px; } .c14-mono.is-available .rf-skill-mono { background: #fff; }
.c14-mono.is-queued .rf-skill-mono { box-shadow: inset 0 0 0 1.5px var(--rf-accent); color: var(--rf-accent); }
.c14-mono::after { content: attr(data-hint); position: absolute; left: 0; top: calc(100% + 8px); padding: 4px 9px; border-radius: 6px; background: #1d2427; color: #fff; font: 600 12px/1.3 var(--rf-font); white-space: nowrap; opacity: 0; pointer-events: none; z-index: 40; }
.c14-mono:hover::after, .c14-mono:focus-visible::after { opacity: 1; }
.c14-hr .rf-model { background: #fff; white-space: nowrap; flex: none; }
.c14-model { flex-direction: column; align-items: flex-start; gap: 0; padding: 4px 12px; line-height: 1.3; text-align: left; } .c14-m1 { display: flex; align-items: baseline; gap: 8px; } .c14-m2 { font-size: 12px; color: var(--rf-muted); }
.c14-mq { color: var(--rf-accent); font-size: 12px; font-weight: 650; } .c14-mq .sm { display: none; } .c14-model.is-queued { border-color: var(--rf-accent); box-shadow: inset 0 0 0 1px var(--rf-accent); }
.c14-need { display: flex; align-items: center; gap: 9px; max-width: 340px; min-width: 120px; flex: 0 1 auto; padding: 5px 10px 5px 11px; border-radius: 8px; border-left: 3px solid var(--nc); background: var(--nb); text-align: left; line-height: 1.25; }
.c14-need:hover { filter: brightness(.97); } .c14-need b { color: var(--nc); font-size: 12.5px; white-space: nowrap; }
.c14-need span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; min-width: 0; } .c14-need .rf-ic { color: var(--nc); }

.c14-scroll { flex: 1; min-height: 0; overflow-y: auto; overflow-x: hidden; position: relative; }
.c14-stage { display: grid; grid-template-columns: 1fr minmax(0, 800px) 1fr; padding: 0 24px; min-height: 100%; align-items: start; }
.c14-outline { position: sticky; top: 30px; justify-self: end; width: 200px; margin: 36px 28px 0 0; }
.c14-rail { position: sticky; top: 30px; justify-self: start; width: 212px; margin: 36px 0 0 28px; }
.c14-ph { font-weight: 650; font-size: 12.5px; color: var(--rf-muted); margin: 0 0 8px 12px; }
.c14-ol { display: grid; gap: 1px; }
.c14-ol button { display: flex; align-items: center; gap: 9px; width: 100%; padding: 6px 8px 6px 10px; border-left: 2px solid transparent; border-radius: 0 7px 7px 0; color: var(--rf-muted); }
.c14-ol button:hover { background: rgba(255, 255, 255, .75); color: var(--rf-fg); }
.c14-ol button.is-on { border-left-color: var(--bc, var(--rf-accent)); background: #fff; color: var(--rf-fg); font-weight: 650; box-shadow: 0 1px 2px rgba(30, 40, 45, .08); }
.c14-ol .tg { margin-left: auto; font-size: 12px; font-weight: 400; color: var(--rf-muted); white-space: nowrap; }
.c14-sd { width: 9px; height: 9px; border-radius: 50%; flex: none; background: var(--sc, #aab4b8); } .c14-sd.hollow { background: transparent; box-shadow: inset 0 0 0 1.5px #aab4b8; }
.c14-sd.t-live { background: var(--rf-live); } .c14-sd.t-stop { background: var(--rf-bad); } .c14-sd.t-ok { background: var(--rf-ok); } .c14-sd.t-warn { background: #b57a10; }
.c14-ol .c14-ol-ghost { margin-top: 6px; border-top: 1px dashed #c3cbce; border-radius: 0 7px 7px 0; padding-top: 8px; } .c14-ol .c14-ol-ghost:hover .c14-sd { box-shadow: 0 0 0 3px color-mix(in srgb, var(--bc) 22%, transparent); }
.c14-ol-add { display: flex; align-items: center; gap: 8px; margin: 12px 0 0 10px; padding: 6px 10px; border: 1px dashed #aab4b8; border-radius: 7px; color: var(--rf-fg); width: calc(100% - 10px); }
.c14-ol-add:hover { background: #fff; border-color: var(--rf-accent); }
.c14-k { display: inline-block; min-width: 20px; text-align: center; padding: 0 5px; border: 1px solid #b9c2c5; border-bottom-width: 2px; border-radius: 4px; font: 600 12px/1.45 var(--rf-mono); background: #fff; color: var(--rf-fg); }
.c14-pal { display: grid; grid-template-columns: 20px 1fr auto; gap: 8px; align-items: center; width: 100%; padding: 6px 8px; border-radius: 7px; }
.c14-pal:hover { background: #fff; } .c14-pal .rf-ic { color: var(--bc); } .c14-pal .st { font-size: 12px; color: var(--rf-muted); }
.c14-pal .st.on { color: var(--rf-ok); display: inline-flex; align-items: center; gap: 3px; }
.c14-hint { margin: 12px 8px 0; color: var(--rf-muted); font-size: 12.5px; line-height: 1.5; }

.c14-paper { position: relative; margin: 24px 0 72px; padding: 40px 44px 36px 96px; background: #fffefd; border: 1px solid #dadfe0; border-radius: 3px; box-shadow: 0 1px 2px rgba(30, 40, 45, .05), 0 14px 44px rgba(30, 40, 45, .07); min-width: 0; }
.c14-title { font: 700 33px/1.14 var(--c14-serif); letter-spacing: -.012em; margin: 0 0 8px; }
.c14-meta { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 18px; margin-bottom: 20px; color: var(--rf-muted); font-size: 13px; }
.c14-meta b { color: var(--rf-fg); font-weight: 650; } .c14-draftbox { flex-basis: 100%; display: flex; align-items: center; gap: 12px; min-height: 26px; }
.c14-draft { display: inline-flex; align-items: center; gap: 10px; padding: 2px 4px 2px 11px; border-radius: 999px; background: #d8f3c9; color: #21451a; font-weight: 650; }
.c14-draft button { padding: 2px 9px; border-radius: 999px; background: rgba(255, 255, 255, .6); font-weight: 600; } .c14-draft button:hover { background: #fff; }
.c14-flow { position: relative; }
.c14-item { position: relative; }
.c14-lab { position: absolute; left: -76px; width: 58px; top: 7px; text-align: right; font-size: 12.5px; font-weight: 650; color: var(--rf-muted); }
.c14-p { font: 17px/1.65 var(--c14-serif); color: var(--rf-fg); padding: 0 5px; margin: 0 -5px; border-radius: 3px; cursor: text; min-height: 28px; outline-offset: 0; }
.c14-p:hover { background: #f1f5f3; } .c14-p:focus { background: #f1f5f3; }
.c14-prose-goal .c14-p { font-size: 20px; line-height: 1.5; font-weight: 500; }
.c14-p.is-edited { box-shadow: -3px 0 0 #8fd16f; }
.c14-mark { background: #d8f3c9; color: inherit; border-radius: 2px; padding: 0 1px; } .c14-mark.cut { display: inline-block; width: 4px; height: 1.1em; vertical-align: -3px; padding: 0; }
.c14-fold .c14-lab { top: 5px; }
.c14-foldbtn { display: inline-flex; align-items: center; gap: 6px; padding: 3px 4px 3px 0; font: 15px/1.5 var(--c14-serif); color: var(--rf-muted); border-radius: 4px; }
.c14-foldbtn:hover { color: var(--rf-fg); } .c14-foldbtn .rf-ic { transition: transform .15s; } .c14-foldbtn[aria-expanded="true"] .rf-ic { transform: rotate(90deg); }
.c14-foldbody { display: none; margin-top: 8px; gap: 4px 36px; grid-template-columns: 1fr 1fr; } .c14-fold.is-open .c14-foldbody { display: grid; }
.c14-foldbody h3 { font: 650 12.5px var(--rf-font); color: var(--rf-muted); margin: 4px 0 6px; }
.c14-foldbody li { display: grid; grid-template-columns: 14px 1fr; align-items: start; } .c14-foldbody li::before { content: ""; width: 5px; height: 5px; border-radius: 50%; background: #98a5a9; margin: 12px 0 0 2px; }
.c14-foldbody .c14-p { font-size: 15px; line-height: 1.5; min-height: 24px; }

.c14-gap { display: block; position: relative; width: 100%; height: 20px; cursor: pointer; }
.c14-gap::before { content: ""; position: absolute; left: -4px; right: 0; top: 50%; height: 2px; margin-top: -1px; border-radius: 1px; background: transparent; }
.c14-gap:hover::before, .c14-gap:focus-visible::before { background: color-mix(in srgb, var(--rf-accent) 38%, transparent); }
.c14-gap .pl { position: absolute; left: -32px; top: 50%; margin-top: -10px; width: 20px; height: 20px; border-radius: 50%; border: 1px solid #b9c2c5; background: #fff; color: var(--rf-muted); display: grid; place-items: center; opacity: 0; transition: opacity .12s; }
.c14-gap:hover .pl, .c14-gap:focus-visible .pl { opacity: 1; }
.c14-line { position: relative; min-height: 36px; margin: 6px 0; }
.c14-caret { display: block; width: calc(100% + 10px); height: 36px; margin: 0 -5px; padding: 0 5px; border: 0; border-radius: 4px; background: transparent; font: italic 17px var(--c14-serif); color: var(--rf-fg); }
.c14-caret:focus-visible { outline-width: 1.5px; outline-offset: 0; background: #f1f5f3; }
.c14-caret::placeholder { color: #67747a; opacity: 1; }
.c14-drop { position: absolute; left: -26px; right: -4px; height: 3px; margin-top: -1px; border-radius: 2px; background: var(--rf-accent); opacity: 0; pointer-events: none; z-index: 16; }
.c14-home { position: absolute; left: -22px; right: 0; border: 1.5px dashed #aab4b8; border-radius: 0 7px 7px 0; background: rgba(236, 238, 239, .5); pointer-events: none; display: none; }
.c14-home.is-on { display: block; }
.c14-drop::before { content: ""; position: absolute; left: -4px; top: -3px; width: 9px; height: 9px; border-radius: 50%; background: var(--rf-accent); } .c14-drop.is-on { opacity: 1; }
.c14-menu { display: none; position: absolute; left: -8px; top: 38px; width: 392px; padding: 6px; background: #fff; border: 1px solid #c3cbce; border-radius: 10px; box-shadow: 0 18px 44px rgba(25, 35, 40, .2); z-index: 30; font: 13px/1.35 var(--rf-font); }
.c14-menu.is-open { display: block; } .c14-mh { padding: 5px 8px 6px; color: var(--rf-muted); font-size: 12px; }
.c14-mi { display: grid; grid-template-columns: 26px 96px 1fr auto; gap: 8px; align-items: center; width: 100%; padding: 5px 8px; border-radius: 7px; }
.c14-mi .ic { width: 26px; height: 26px; border-radius: 7px; display: grid; place-items: center; background: color-mix(in srgb, var(--bc) 13%, #fff); color: var(--bc); }
.c14-mi b { font-weight: 650; } .c14-mi .bl { color: var(--rf-muted); font-size: 12px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.c14-mi .tg { font-size: 12px; color: var(--rf-muted); border: 1px solid var(--rf-line); border-radius: 999px; padding: 0 7px; }
.c14-mi.is-sel { background: #edf3f0; box-shadow: inset 2px 0 0 var(--bc); }
.c14-mf { margin-top: 4px; padding: 7px 8px 3px; border-top: 1px solid #e3e8e8; color: var(--rf-muted); font-size: 12px; } .c14-mn { padding: 8px; color: var(--rf-muted); }
.c14-foot { display: flex; flex-wrap: wrap; align-items: center; gap: 10px 12px; margin-top: 22px; padding-top: 18px; border-top: 1px solid #e3e7e8; }
.c14-btn { display: inline-flex; align-items: center; gap: 7px; padding: 6px 12px; border: 1px solid #b9c2c5; border-radius: 8px; background: #fff; font-weight: 600; }
.c14-btn:hover { border-color: var(--rf-accent); color: var(--rf-accent); } .c14-foot .fine { color: var(--rf-muted); font-size: 12.5px; flex-basis: 100%; }

/* live blocks */
.c14-block { margin-left: -22px; background: #f6f8f7; border: 1px solid #e0e6e4; border-left: 3px solid var(--bc); border-radius: 0 7px 7px 0; }
.c14-block.is-new { animation: c14-in .32s cubic-bezier(.2, .8, .2, 1); } .c14-block.is-flash { animation: c14-flash 1.3s ease-out; }
@keyframes c14-in { from { opacity: 0; transform: translateY(-10px); } } @keyframes c14-flash { 0%, 30% { box-shadow: 0 0 0 4px color-mix(in srgb, var(--bc) 28%, transparent); background: #fff; } }
.c14-block.is-lifted { z-index: 14; background: #fff; box-shadow: 0 16px 36px rgba(25, 35, 40, .22); cursor: grabbing; }
.c14-block.is-lifted .c14-bbody { display: none !important; } .c14-block.is-lifted .c14-bsum { display: block !important; }
.c14-flow.is-sorting { cursor: grabbing; user-select: none; }
.c14-grip { position: absolute; left: -30px; top: 8px; width: 24px; height: 26px; display: grid; place-items: center; border-radius: 5px; color: #7b878c; cursor: grab; touch-action: none; }
.c14-grip:hover { background: #e6ebe9; color: var(--rf-fg); } .c14-grip:active { cursor: grabbing; }
.c14-bh { display: flex; align-items: center; gap: 6px; min-height: 42px; padding: 6px 10px 6px 6px; }
.c14-cb { display: grid; place-items: center; width: 24px; height: 24px; border-radius: 5px; color: var(--rf-muted); flex: none; } .c14-cb:hover { background: #e3e9e7; color: var(--rf-fg); }
.c14-cb .rf-ic { transition: transform .15s; } .c14-block[data-open="true"] .c14-cb .rf-ic { transform: rotate(90deg); }
.c14-bt { display: inline-flex; align-items: center; gap: 7px; font-weight: 700; font-size: 13.5px; color: var(--bc); white-space: nowrap; }
.c14-bact { margin-left: auto; display: flex; align-items: center; gap: 8px; }
.c14-x { display: grid; place-items: center; width: 24px; height: 24px; border-radius: 5px; color: #7b878c; flex: none; } .c14-x:hover { background: #f1dad6; color: var(--rf-bad); }
.c14-bsum { padding: 0 18px 14px 40px; margin-top: -2px; }
.c14-bbody { padding: 0 20px 18px 40px; }
.c14-block[data-open="true"] .c14-bsum, .c14-block[data-open="false"] .c14-bbody { display: none; }
.c14-sumline { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 14px; } .c14-sumline > span { white-space: nowrap; }
.c14-sq { font: 16px/1.4 var(--c14-serif); white-space: normal !important; }
.c14-lead { font: 17px/1.5 var(--c14-serif); max-width: 52ch; margin: 2px 0 0; } .c14-fine { font-size: 12.5px; color: var(--rf-muted); line-height: 1.5; }
.c14-bbody p + p { margin-top: 8px; } .c14-bbody b { font-weight: 650; }
.c14-k2 { display: block; font-size: 12px; font-weight: 600; color: var(--rf-muted); margin-bottom: 2px; }
.c14-runtop { display: flex; align-items: flex-start; gap: 24px; justify-content: space-between; }
.c14-clockbox { text-align: right; flex: none; } .c14-clockbox .c14-clock { display: block; font-size: 28px; line-height: 1.1; font-weight: 650; letter-spacing: -.01em; } .c14-clockbox small { color: var(--rf-muted); font-size: 12px; }
.c14-steps { display: grid; grid-template-columns: repeat(7, 1fr); margin: 16px 0 10px; }
.c14-steps li { position: relative; text-align: center; padding-top: 31px; font-size: 12px; color: var(--rf-muted); }
.c14-steps li::before { content: ""; position: absolute; top: 11px; left: -50%; right: 50%; height: 2px; background: #cfd6d8; } .c14-steps li:first-child::before { display: none; }
.c14-steps li.s-done::before, .c14-steps li.s-current::before, .c14-steps li.s-stopped::before { background: var(--rf-ok); } .c14-steps li.s-notreached::before { background: repeating-linear-gradient(90deg, #cfd6d8 0 4px, transparent 4px 8px); }
.c14-steps .n { position: absolute; top: 0; left: 50%; margin-left: -12px; width: 24px; height: 24px; border-radius: 50%; display: grid; place-items: center; font-size: 12px; font-weight: 700; background: #f6f8f7; border: 1.5px solid #b4bec1; color: var(--rf-muted); z-index: 1; }
.c14-steps .s-done .n { background: var(--rf-ok); border-color: var(--rf-ok); color: #fff; } .c14-steps .s-current .n { background: var(--rf-live); border-color: var(--rf-live); color: #fff; box-shadow: 0 0 0 4px rgba(42, 98, 176, .18); }
.c14-steps .s-stopped .n { background: var(--rf-bad); border-color: var(--rf-bad); color: #fff; box-shadow: 0 0 0 4px rgba(176, 58, 43, .16); } .c14-steps .s-notreached .n { border-style: dashed; }
.c14-steps .s-current, .c14-steps .s-stopped { color: var(--rf-fg); font-weight: 650; }
.c14-pair { display: grid; grid-template-columns: 1fr 1fr; gap: 0 28px; margin: 4px 0 0; } .c14-pair > div { line-height: 1.45; }
.c14-cause { margin-top: 10px; padding: 7px 11px; border-left: 3px solid var(--rf-bad); background: #f9e9e6; border-radius: 0 6px 6px 0; }
.c14-nums { margin-top: 12px; padding-top: 11px; border-top: 1px solid #e0e6e4; font-size: 13px; line-height: 1.9; color: #3b474c; }
.c14-pill { display: inline-block; padding: 1px 9px; border-radius: 999px; font-size: 12px; font-weight: 700; color: #fff; background: var(--pc, #5f6b76); white-space: nowrap; }
.c14-due { color: var(--rf-muted); font-size: 12.5px; }
.c14-dq { font: 700 21px/1.32 var(--c14-serif); margin: 8px 0 6px; max-width: 42ch; } .c14-why { font: 15px/1.5 var(--c14-serif); color: #3b474c; max-width: 58ch; }
.c14-block .rf-checklist { gap: 1px; margin: 12px 0 2px; padding: 8px 12px; background: #fff; border: 1px solid #dde3e1; border-radius: 7px; } .c14-block .rf-checklist li { grid-template-columns: 16px 136px 1fr; gap: 8px; font-size: 13px; line-height: 1.45; padding: 1px 0; }
.c14-block .rf-options { grid-auto-flow: column; grid-auto-columns: 1fr; gap: 9px; margin-top: 14px; }
.c14-block .rf-opt { background: #fff; align-content: start; gap: 4px; padding: 10px 12px; border-radius: 8px; min-height: 76px; border-color: #c6cfd1; }
.c14-block .rf-opt:hover { border-color: var(--bc); box-shadow: 0 1px 0 var(--bc); } .c14-block .rf-opt.is-rec { border-color: var(--bc); }
.c14-block .rf-opt.is-chosen { background: var(--rf-ok); border-color: var(--rf-ok); } .c14-block .rf-opt-l { font-size: 13.5px; } .c14-block .rf-opt-l em { display: block; margin: 1px 0 0; color: var(--bc); font-weight: 650; font-size: 12px; }
.c14-block .rf-opt.is-chosen .rf-opt-l em { color: #fff; }
.c14-also { margin-top: 14px; padding-top: 10px; border-top: 1px solid #e0e6e4; }
.c14-also > button { display: inline-flex; align-items: center; gap: 6px; font-weight: 600; color: var(--rf-muted); } .c14-also > button:hover { color: var(--rf-fg); } .c14-also > button .rf-ic { transition: transform .15s; } .c14-also > button[aria-expanded="true"] .rf-ic { transform: rotate(90deg); }
.c14-q { padding: 9px 0; border-top: 1px solid #e0e6e4; } .c14-q:first-of-type { border-top: 0; } .c14-q p { font: 15px/1.4 var(--c14-serif); } .c14-q .row { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 7px; }
.c14-block .rf-pop-btn.sm { margin-top: 0; padding: 4px 10px; background: #fff; }
.c14-ind { display: grid; grid-template-columns: repeat(4, 1fr); margin-top: 8px; border: 1px solid #dde3e1; border-radius: 7px; background: #fff; }
.c14-ind li { padding: 7px 11px 8px; border-left: 1px solid #e3e8e6; min-width: 0; } .c14-ind li:first-child { border-left: 0; }
.c14-ind .k { display: block; font-size: 12px; color: var(--rf-muted); } .c14-ind .v { display: flex; align-items: flex-start; gap: 5px; font-weight: 650; font-size: 13px; line-height: 1.3; margin-top: 1px; }
.c14-ind .rf-ic { margin-top: 1px; } .c14-ind .t-ok .v { color: var(--rf-ok); } .c14-ind .t-warn .v { color: var(--rf-warn); } .c14-ind .t-stop .v { color: var(--rf-bad); } .c14-ind .t-idle .v { color: #4b575c; }
.c14-verdict { font: 16px/1.45 var(--c14-serif); }
.c14-open.is-on { background: transparent; color: var(--bc); box-shadow: inset 0 0 0 1.5px var(--bc); }
.c14-open { display: inline-flex; align-items: center; gap: 6px; padding: 5px 11px 5px 12px; border-radius: 7px; background: var(--bc); color: #fff; font-weight: 650; } .c14-open:hover { filter: brightness(1.12); }
.c14-tabs { display: flex; gap: 20px; border-bottom: 1px solid #d9dfdd; margin: 2px 0 14px; }
.c14-tabs button { padding: 6px 0 8px; margin-bottom: -1px; font-weight: 600; color: var(--rf-muted); border-bottom: 2px solid transparent; } .c14-tabs button:hover { color: var(--rf-fg); }
.c14-tabs button[aria-selected="true"] { color: var(--bc); border-bottom-color: var(--bc); }
.c14-h { font: 650 12.5px var(--rf-font); color: var(--rf-muted); margin: 16px 0 5px; } .c14-h:first-child { margin-top: 0; }
.c14-bbody .rf-diff, .c14-bbody .rf-tests { background: #fff; } .c14-bbody .rf-diff { overflow-x: auto; margin-bottom: 10px; } .c14-bbody .rf-dl { min-width: max-content; }
.c14-bbody .rf-test.is-proof { background: #f3edf0; }
.c14-ba { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-top: 6px; } .c14-ba p { margin: 2px 0 0 !important; } .c14-ba > div { padding: 9px 12px; border: 1px solid #d5dbdc; border-radius: 7px; background: #fff; }
.c14-ba .bad { border-color: #e1a79f; background: #fdf1ef; } .c14-ba .good { border-color: #a0d3b2; background: #eef8f1; }
.c14-rows li { display: grid; grid-template-columns: 26px 1fr auto; gap: 10px; align-items: center; padding: 7px 0; border-top: 1px solid #e0e6e4; } .c14-rows li:first-child { border-top: 0; }
.c14-rows li > div p { font-size: 12.5px; color: var(--rf-muted); margin: 1px 0 0; }
.c14-chips { display: flex; flex-wrap: wrap; gap: 7px; margin: 4px 0 12px; } .c14-chips .rf-skill { font-size: 13px; padding: 3px 11px 3px 4px; background: #fff; }
.c14-mrow { display: grid; grid-template-columns: 1fr auto; gap: 14px; align-items: center; padding: 8px 0; border-top: 1px solid #e0e6e4; } .c14-mrow:first-of-type { border-top: 0; } .c14-mrow p { font-size: 12.5px; color: var(--rf-muted); }
.c14-pairs { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin: 4px 0 10px; } .c14-pairs > div { padding: 9px 12px; background: #fff; border: 1px solid #d5dbdc; border-radius: 7px; } .c14-pairs b { display: block; font: 700 19px/1.3 var(--c14-serif); } .c14-pairs small { color: var(--rf-muted); font-size: 12px; }
.c14-dots { letter-spacing: 1px; color: var(--bc); }
.c14-fr[aria-disabled="true"] { cursor: default; } .c14-fr[aria-disabled="true"]:hover { background: none; } .c14-fr + .rf-diff .rf-diff-head { display: none; } .c14-fr .tg { white-space: nowrap; }
.c14-fr { display: grid; grid-template-columns: 66px 1fr auto; gap: 10px; align-items: center; width: 100%; padding: 6px 0; border-top: 1px solid #e0e6e4; text-align: left; } .c14-fr:hover { background: #fff; }
.c14-fr code { font-weight: 600; } .c14-fr .tg { font-size: 12px; font-weight: 700; padding: 0 7px; border-radius: 4px; text-align: center; background: #e4e9e7; color: #3b474c; } .c14-fr .tg.A { background: var(--rf-add); color: var(--rf-ok); } .c14-fr .tg.M { background: #e3ecf7; color: #234c86; } .c14-fr .tg.planned { background: #fff1cc; color: #5e4300; }
.c14-fr .st { font: 12.5px var(--rf-mono); color: var(--rf-muted); } .c14-fr .st .a { color: var(--rf-ok); } .c14-fr .st .d { color: var(--rf-bad); }
.c14-fnote { display: flex; gap: 8px; align-items: flex-start; margin: 8px 0; padding: 8px 11px; border-radius: 6px; background: #fff; border: 1px dashed #b9c2c5; font-size: 12.5px; }
.c14-ng { margin-top: 12px; } .c14-ng:first-child { margin-top: 0; } .c14-ng h4 { font: 650 12.5px var(--rf-font); margin-bottom: 4px; }
.c14-n { display: grid; grid-template-columns: 1fr; padding: 6px 0 6px 12px; border-left: 3px solid var(--nk); margin: 3px 0; } .c14-n p { font: 15px/1.45 var(--c14-serif); } .c14-n small { color: var(--rf-muted); font-size: 12px; }
.c14-n.hypothesis p { font-style: italic; } .c14-n .hl { background: linear-gradient(transparent 60%, #f6e4a2 60%); } .c14-n.rejected p { color: #5b676c; text-decoration: line-through; text-decoration-color: #b0352b; text-decoration-thickness: 1.5px; }
.c14-askq { font: italic 16px/1.5 var(--c14-serif); padding-left: 12px; border-left: 3px solid #9aa6aa; margin: 4px 0 8px; }
.c14-reply { padding: 9px 13px; background: #fff; border-radius: 7px; border: 1px solid #d5dbdc; } .c14-reply p { font: 15.5px/1.5 var(--c14-serif); margin-top: 2px; }
.c14-by { font-size: 12px; font-weight: 700; color: var(--rf-muted); }
.c14-askform { display: flex; gap: 6px; margin-top: 10px; } .c14-askform input { flex: 1; min-width: 0; padding: 7px 10px; border: 1px solid #b9c2c5; border-radius: 7px; background: #fff; }
.c14-sendb { display: grid; place-items: center; width: 34px; border-radius: 7px; background: #1d2427; color: #fff; }
.c14-block .rf-na { background: #fff; }
.rf-root .rf-skill-mono, .rf-root .rf-tag, .rf-root .rf-diff-status, .rf-root .rf-diff-partial, .rf-root .rf-test-b, .rf-root .rf-test-c, .rf-root .rf-model-r { font-size: 12px; }
.rf-root .rf-model-row em, .rf-root .rf-opt-l em { font-size: 12px; } .rf-root code { font-size: max(12px, .92em); }
@container rf (max-width: 1500px) { .c14-crumb { display: none; } }
@container rf (max-width: 1250px) {
  .c14-bar { gap: 12px; padding: 0 14px; } .c14-brand { display: none; } .c14-tick { gap: 10px; padding-left: 0; border-left: 0; } .c14-need { max-width: 310px; } .c14-hr { gap: 10px; }
  .c14-m2, .c14-skl-l small { display: none; } .c14-model { padding: 5px 12px; } .c14-mq .lg { display: none; } .c14-mq .sm { display: inline; }
  .c14-stage { grid-template-columns: minmax(150px, 1fr) minmax(0, 760px) minmax(0, 1fr); padding: 0 14px; } .c14-outline { justify-self: stretch; width: auto; margin: 36px 12px 0 0; } .c14-rail { display: none; }
  .c14-paper { padding: 44px 36px 32px 88px; } .c14-lab { left: -70px; width: 54px; } .c14-title { font-size: 31px; } .c14-block .rf-opt { min-height: 0; }
  .c14-ol .tg { display: none; }
}
`,
  mount: function (root, ctx) {
    var esc = ctx.esc, ui = ctx.ui, icon = ctx.icon, store = ctx.store, doc = ctx.doc;
    var TYPES = {
      run: { label: 'Run', c: '#2a62b0', ic: 'play', blurb: 'Status, steps and the clock', kw: 'progress steps clock active' },
      evidence: { label: 'Evidence', c: '#7a2e4d', ic: 'evidence', blurb: 'Checks, diff, proof, review', kw: 'checks diff proof review results' },
      decision: { label: 'Decision', c: '#b0352b', ic: 'decision', blurb: 'What needs you', kw: 'decide accept queue' },
      skills: { label: 'Skills', c: '#8a5a12', ic: 'skill', blurb: 'Applied and available', kw: 'applied available' },
      model: { label: 'Model', c: '#0e7c86', ic: 'model', blurb: 'Who writes, who reviews', kw: 'reviewer meridian quill' },
      older: { label: 'Older run', c: '#5f6b76', ic: 'history', blurb: 'Run #41, interrupted', kw: 'previous 41 interrupted' },
      files: { label: 'Files', c: '#2f5d50', ic: 'folder', blurb: 'What the run touches', kw: 'changed diff paths' },
      notes: { label: 'Notes', c: '#6b4c9a', ic: 'info', blurb: 'Facts and rejected ideas', kw: 'memory facts hypotheses rejected' },
      ask: { label: 'Ask RockFlow', c: '#1d2427', ic: 'chat', blurb: 'Inline reply, simulated', kw: 'chat question' }
    };
    var MENU_ORDER = ['run', 'evidence', 'decision', 'skills', 'model', 'older', 'files', 'notes', 'ask'];

    var items = [
      { id: 'goal', type: 'prose', key: 'goal', label: 'Goal' }, { id: 'request', type: 'prose', key: 'request', label: 'Request' }, { id: 'brief', type: 'fold' },
      { id: 'decision', type: 'decision', open: true }, { id: 'run', type: 'run', open: true }, { id: 'evidence', type: 'evidence', open: false }, { id: 'skills', type: 'skills', open: true }
    ];
    var caretAfter = 'skills';           // the caret line sits after this item ('' = top of the page)
    var els = {}, uid = 1, ORIG = {}, CUR = {};
    var evTab = 'checks', foldOpen = false, openFiles = {}, olderDiff = false, alsoOpen = false, lastScenario = null, activeId = '';
    var menu = { open: false, sel: 0, rows: [], q: null };

    root.innerHTML = '<div class="c14-desk"><header class="c14-bar"></header><div class="c14-scroll"><div class="c14-stage">' +
      '<nav class="c14-outline" aria-label="Page outline"></nav>' +
      '<article class="c14-paper"><h1 class="c14-title"></h1><div class="c14-meta"></div><div class="c14-flow"></div><div class="c14-foot"></div></article>' +
      '<aside class="c14-rail" aria-label="Blocks you can add"></aside></div></div><div class="rf-sr" role="status" aria-live="polite"></div></div>';
    function q1(s) { return root.querySelector(s); }
    var bar = q1('.c14-bar'), scroller = q1('.c14-scroll'), outline = q1('.c14-outline'), rail = q1('.c14-rail'), titleEl = q1('.c14-title'), metaEl = q1('.c14-meta'),
      flow = q1('.c14-flow'), foot = q1('.c14-foot'), live = q1('.rf-sr');
    var lineEl = doc.createElement('div'); lineEl.className = 'c14-line';
    lineEl.innerHTML = '<input class="c14-caret" type="text" placeholder="Type / to add a block, or just write" aria-label="New line. Type slash to insert a block, or slash ask to ask RockFlow." role="combobox" aria-expanded="false" aria-controls="c14-menu" autocomplete="off" spellcheck="false"><div class="c14-menu" id="c14-menu" role="listbox"></div>';
    var inp = lineEl.querySelector('.c14-caret'), menuEl = lineEl.querySelector('.c14-menu');
    var dropEl = doc.createElement('div'); dropEl.className = 'c14-drop'; dropEl.setAttribute('aria-hidden', 'true');
    var homeEl = doc.createElement('div'); homeEl.className = 'c14-home'; homeEl.setAttribute('aria-hidden', 'true');

    /* ---------- small helpers ---------- */
    function setHtml(el, html) { if (el.__h !== html) { el.__h = html; el.innerHTML = html; } }
    function byId(id) { for (var i = 0; i < items.length; i++) if (items[i].id === id) return items[i]; return null; }
    function indexOf(id) { for (var i = 0; i < items.length; i++) if (items[i].id === id) return i; return -1; }
    function caretIdx() { return caretAfter ? indexOf(caretAfter) + 1 : 0; }
    function present(type) { return type !== 'ask' && items.some(function (i) { return i.type === type; }); }
    function firstOf(type) { for (var i = 0; i < items.length; i++) if (items[i].type === type) return items[i]; return null; }
    function say(t) { live.textContent = t; }
    function isEditing(t) { return !!(t && t.closest && t.closest('input,textarea,[contenteditable="true"]')); }
    function activeEl() { return root.getRootNode().activeElement; }
    function skill(v, id) { return v.skills.filter(function (s) { return s.id === id; })[0]; }
    function metric(v, k) { return v.metrics.filter(function (m) { return m.key === k; })[0]; }
    function why(m) { var r = String(m.reason || '').replace(/\.$/, ''); return r.charAt(0).toLowerCase() + r.slice(1); }   /* the unavailable reason, as inline words */
    function pillFor(d) {
      if (d.answered) return { t: 'Answered', c: '#2a7549', bg: '#e4f3e8', tone: 'ok' };
      if (d.priority === 'now') return { t: 'Needs you now', c: '#b0352b', bg: '#fbeae7', tone: 'stop' };
      if (d.priority === 'soon') return { t: 'Needs you soon', c: '#94600a', bg: '#fdf1d3', tone: 'warn' };
      return { t: 'Later', c: '#5f6b76', bg: '#eceeef', tone: 'idle' };
    }
    function glyph(tone) { return icon(tone === 'ok' ? 'check' : (tone === 'stop' ? 'x' : (tone === 'warn' ? 'alert' : 'dashed')), 14); }
    function monoChip(s) {
      return '<button type="button" class="rf-skill sm c14-mono ' + (s.applied ? 'is-applied' : 'is-available') + (s.queued && !s.applied ? ' is-queued' : '') + '" data-rf="skill" data-act="skill-info" data-skill="' + esc(s.id) + '" aria-haspopup="dialog" aria-label="' + esc(s.name + (s.applied ? ', applied to this run' : (s.queued ? ', available, queued for the next run' : ', available'))) + '" data-hint="' + esc(s.name + (s.applied ? ', applied' : (s.queued ? ', queued for next run' : ', available'))) + '"><span class="rf-skill-mono">' + esc(s.mono) + '</span></button>';
    }

    /* ---------- prose: editable text with highlighter marks for edits ---------- */
    function markedHtml(key) {
      var o = ORIG[key], c = CUR[key];
      if (o === undefined) return '<mark class="c14-mark">' + esc(c) + '</mark>';
      if (o === c) return esc(c);
      /* word-level diff: keep what is shared, mark what was added, show a small tick where text was only removed */
      var A = o.split(/(\s+)/), B = c.split(/(\s+)/), n = A.length, m = B.length, T = [], i, j;
      for (i = 0; i <= n; i++) { T.push([]); for (j = 0; j <= m; j++) T[i].push(0); }
      for (i = n - 1; i >= 0; i--) for (j = m - 1; j >= 0; j--) T[i][j] = A[i] === B[j] ? T[i + 1][j + 1] + 1 : Math.max(T[i + 1][j], T[i][j + 1]);
      var out = '', add = '', cut = false; i = 0; j = 0;
      function flush() { if (add) { out += '<mark class="c14-mark">' + esc(add) + '</mark>'; add = ''; } else if (cut) { out += '<mark class="c14-mark cut" title="Text was removed here"></mark>'; } cut = false; }
      while (j < m) {
        if (i < n && A[i] === B[j]) { flush(); out += esc(B[j]); i++; j++; }
        else if (i < n && T[i + 1][j] >= T[i][j + 1]) { cut = true; i++; }
        else { add += B[j]; j++; }
      }
      if (i < n) cut = true;
      flush();
      return out;
    }
    function isDraft() {
      return Object.keys(ORIG).some(function (k) { return CUR[k] !== ORIG[k]; }) || items.some(function (i) { return i.type === 'para'; });
    }
    function paintProse() {
      var ps = flow.querySelectorAll('[data-p]');
      for (var i = 0; i < ps.length; i++) {
        var p = ps[i], k = p.getAttribute('data-p');
        if (p === activeEl()) continue;
        p.classList.remove('is-edited');
        setHtml(p, markedHtml(k));
      }
    }
    function refreshDraft() {
      var d = isDraft();
      var html = d ? '<span class="c14-draft" data-rf="draft">Draft, not saved<button type="button" data-c14="discard">Discard edits</button></span><span>Edits stay on this page. Nothing is sent to RockFlow.</span>' : '<span title="Edits stay on this page. Nothing is sent to RockFlow.">Click any paragraph to edit it</span>';
      setHtml(q1('.c14-draftbox'), html);
    }
    function initBrief(v) {
      if (ORIG.goal !== undefined) return;
      ORIG.goal = CUR.goal = v.brief.goal; ORIG.request = CUR.request = v.brief.request;
      v.brief.constraints.forEach(function (t, i) { ORIG['c' + i] = CUR['c' + i] = t; });
      v.brief.done.forEach(function (t, i) { ORIG['d' + i] = CUR['d' + i] = t; });
    }

    /* ---------- item DOM ---------- */
    function makeProse(it) {
      var el = doc.createElement('div'); el.className = 'c14-item c14-prose c14-prose-' + it.id; el.setAttribute('data-id', it.id);
      el.innerHTML = '<span class="c14-lab">' + esc(it.label) + '</span><div class="c14-p" contenteditable="true" role="textbox" aria-label="' + esc(it.label) + ', click to edit" data-p="' + it.key + '" spellcheck="false"></div>';
      return el;
    }
    function makePara(it) {
      var el = doc.createElement('div'); el.className = 'c14-item c14-para c14-block is-new'; el.setAttribute('data-id', it.id); el.setAttribute('data-type', 'para'); el.style.setProperty('--bc', '#6fbf4a');
      el.style.cssText += ';background:transparent;border-color:transparent;border-left-color:#8fd16f;padding:2px 28px 2px 12px';
      el.innerHTML = '<button type="button" class="c14-grip" aria-label="Move this paragraph. Drag, or press Up or Down." title="Drag to move">' + icon('grip', 16) + '</button>' +
        '<div class="c14-p" contenteditable="true" role="textbox" aria-label="Paragraph you wrote, click to edit" data-p="' + it.key + '" spellcheck="false"></div>' +
        '<button type="button" class="c14-x" data-c14="remove" data-id="' + it.id + '" aria-label="Remove this paragraph" style="position:absolute;right:4px;top:6px">' + icon('x', 14) + '</button>';
      return el;
    }
    function makeFold() {
      var el = doc.createElement('div'); el.className = 'c14-item c14-fold'; el.setAttribute('data-id', 'brief');
      el.innerHTML = '<span class="c14-lab">Brief</span><button type="button" class="c14-foldbtn" data-c14="fold" aria-expanded="false">' + icon('chevron-right', 14) + '<span class="ft"></span></button>' +
        '<div class="c14-foldbody"><div><h3>Constraints</h3><ul class="c14-cl"></ul></div><div><h3>Done when</h3><ul class="c14-dl"></ul></div></div>';
      return el;
    }
    function makeBlock(it) {
      var T = TYPES[it.type], el = doc.createElement('section');
      el.className = 'c14-item c14-block'; el.setAttribute('data-id', it.id); el.setAttribute('data-type', it.type); el.style.setProperty('--bc', T.c);
      el.setAttribute('data-open', it.open ? 'true' : 'false'); el.setAttribute('aria-label', T.label + ' block');
      if (it.type === 'decision') el.setAttribute('data-rf', 'decision');
      el.innerHTML = '<button type="button" class="c14-grip" aria-label="Move the ' + esc(T.label) + ' block. Drag, or press Up or Down." title="Drag to move. Up and Down also move it.">' + icon('grip', 16) + '</button>' +
        '<div class="c14-bh"><button type="button" class="c14-cb" data-c14="toggle" data-id="' + it.id + '" aria-expanded="' + !!it.open + '" aria-label="Fold or unfold the ' + esc(T.label) + ' block">' + icon('chevron-right', 15) + '</button>' +
        '<span class="c14-bt">' + icon(T.ic, 16) + '<span class="c14-btl"></span></span><span class="c14-bact"></span>' +
        '<button type="button" class="c14-x" data-c14="remove" data-id="' + it.id + '" aria-label="Remove the ' + esc(T.label) + ' block (insert it again with a slash)" title="Remove from the page">' + icon('x', 14) + '</button></div>' +
        '<div class="c14-bsum"></div>' +
        (it.type === 'ask' ? '<div class="c14-bbody"><div class="c14-ask-t"></div><form class="c14-askform" autocomplete="off"><input name="msg" type="text" placeholder="Ask about this run" aria-label="Ask RockFlow"><button type="submit" class="c14-sendb" aria-label="Send">' + icon('send', 15) + '</button></form></div>' : '<div class="c14-bbody"></div>');
      return el;
    }
    function elFor(it) {
      if (els[it.id]) return els[it.id];
      var el = it.type === 'prose' ? makeProse(it) : (it.type === 'fold' ? makeFold() : (it.type === 'para' ? makePara(it) : makeBlock(it)));
      els[it.id] = el; return el;
    }
    function makeGap(i) {
      var g = doc.createElement('button'); g.type = 'button'; g.className = 'c14-gap'; g.tabIndex = -1; g.setAttribute('data-c14', 'gap'); g.setAttribute('data-i', i);
      g.setAttribute('aria-label', 'Put the insertion line here'); g.innerHTML = '<span class="pl">' + icon('plus', 12) + '</span>'; return g;
    }
    function arrange() {
      var had = activeEl() === inp;
      Array.prototype.slice.call(flow.querySelectorAll('.c14-gap')).forEach(function (g) { g.parentNode.removeChild(g); });
      var want = [], ci = caretIdx();
      for (var i = 0; i <= items.length; i++) { want.push(i === ci ? lineEl : makeGap(i)); if (i < items.length) want.push(elFor(items[i])); }
      want.push(dropEl); want.push(homeEl);
      for (var k = 0; k < want.length; k++) if (flow.children[k] !== want[k]) flow.insertBefore(want[k], flow.children[k] || null);
      while (flow.children.length > want.length) flow.removeChild(flow.lastChild);
      if (had && !ctx.static) inp.focus({ preventScroll: true });
    }

    /* ---------- block content ---------- */
    function stepsHtml(steps) {
      return '<ol class="c14-steps" data-rf="steps">' + steps.map(function (s) {
        return '<li class="s-' + s.state + '" title="' + esc(s.label + (s.note ? '. ' + s.note : '')) + '"><span class="n">' + (s.state === 'done' ? icon('check', 13) : (s.state === 'stopped' ? icon('x', 13) : s.n)) + '</span>' + esc(s.short) + '</li>';
      }).join('') + '</ol>';
    }
    function stepText(v) { return (v.tone === 'stop' ? 'Stopped at step ' : 'Step ') + v.run.stepNo + ' of 7: ' + v.run.step.short; }

    function fillRun(v, P) {
      var r = v.run, el = metric(v, 'elapsed'), calls = metric(v, 'modelCalls'), files = metric(v, 'files'), lines = metric(v, 'lines'), ct = metric(v, 'checkTime');
      var when = v.scenario === 'running' ? 'so far' : (v.scenario === 'interrupted' ? 'before it stopped' : 'in total');
      P.title = 'Run ' + esc(r.num);
      P.sum = '<div class="c14-sumline">' + ui.statusChip(v) + '<span>' + esc(stepText(v)) + '</span><span class="c14-clock" data-rf="elapsed">' + esc(r.elapsedText) + '</span></div>';
      P.body = '<div class="c14-runtop"><p class="c14-lead">' + esc(r.sentence) + '</p><div class="c14-clockbox"><span class="c14-clock" data-rf="elapsed">' + esc(r.elapsedText) + '</span><small>' + esc(el.note || '') + '</small></div></div>' +
        stepsHtml(v.steps) +
        '<div class="c14-pair"><div><span class="c14-k2">' + (v.tone === 'stop' ? 'Stopped at step ' : 'Step ') + r.stepNo + ' of 7</span><b>' + esc(r.step.short) + '.</b> ' + esc(r.step.note) + '</div>' +
        '<div><span class="c14-k2">Last recorded at ' + esc(r.lastRecorded.at) + '</span>' + esc(r.lastRecorded.text) + '</div></div>' +
        (r.cause ? '<p class="c14-cause"><b>Cause.</b> ' + esc(r.cause) + '</p>' : '') +
        '<p class="c14-nums"><b>' + esc(calls.value) + '</b> model calls, <b>' + esc(files.value) + '</b> files and <b>' + esc(lines.value) + '</b> lines ' + when + '. Check time ' + (ct.available ? '<b>' + esc(ct.value) + '</b>' : ui.metricValue(ct) + ' (' + esc(why(ct)) + ')') + '. ' +
        'Tokens ' + ui.metricValue(metric(v, 'tokens')) + ', cost ' + ui.metricValue(metric(v, 'cost')) + ' and coverage ' + ui.metricValue(metric(v, 'coverage')) + ' are not reported: this runner gives no usage figures and no coverage tool is configured.</p>';
    }

    function fillDecision(v, P, el) {
      var d = v.decision, p = pillFor(d), T = el.style;
      T.setProperty('--bc', p.c);
      P.title = 'Decision';
      P.sum = '<div class="c14-sumline"><span class="c14-pill" style="--pc:' + p.c + '">' + p.t + '</span><span class="c14-sq">' + esc(d.question) + '</span></div>';
      var more = v.decisions.slice(1);
      var also = '<div class="c14-also"><button type="button" data-c14="also" aria-expanded="' + alsoOpen + '">' + icon('chevron-right', 13) + 'Also waiting: ' + more.filter(function (q) { return q.pending; }).length + ' more in the queue</button>' +
        (alsoOpen ? '<div style="margin-top:8px">' + more.map(function (q) {
          return '<div class="c14-q"><p>' + esc(q.question) + '</p>' + (q.answered ? '<p class="c14-fine" style="font-family:var(--rf-font)">' + esc(q.answeredOption.consequence) + ' <button type="button" class="rf-linkbtn" data-act="unanswer" data-decision="' + esc(q.id) + '">Undo</button></p>' :
            '<div class="row">' + q.options.map(function (o) { return '<button type="button" class="rf-pop-btn sm" data-act="answer" data-decision="' + esc(q.id) + '" data-option="' + esc(o.id) + '" title="' + esc(o.hint) + '">' + esc(o.label) + '</button>'; }).join('') + '</div>') + '</div>';
        }).join('') + '</div>' : '') + '</div>';
      P.body = '<div><span class="c14-pill" style="--pc:' + p.c + '">' + p.t + '</span> <span class="c14-due">' + (d.answered ? 'Recorded in this demo only. Nothing merged.' : (d.blocking ? 'Blocking' : 'Not blocking') + ': ' + esc(d.due.charAt(0).toLowerCase() + d.due.slice(1))) + '</span></div>' +
        '<p class="c14-dq">' + esc(d.question) + '</p><p class="c14-why">' + esc(d.why) + '</p>' + ui.checklist(d) + ui.options(d) + also;
    }

    function ev_open_btn() {
      var it = firstOf('evidence');
      return it && it.open ? '<button type="button" class="c14-open is-on" data-c14="toggle" data-id="evidence">Fold evidence' + icon('chevron-up', 14) + '</button>' : '<button type="button" class="c14-open" data-rf-open="evidence" data-c14="open-evidence">Open evidence' + icon('chevron-down', 14) + '</button>';
    }
    function ranLine(c) {   /* what the full suite actually did, never more */
      if (c.status === 'pass') return 'All ' + c.total + ' checks ran.';
      if (c.status === 'pending') return 'The full suite of ' + c.total + ' checks has not run yet. It starts at step 5.';
      return 'The full suite of ' + c.total + ' checks never finished.';
    }
    function fillEvidence(v, P) {
      var e = v.evidence, c = e.checks.candidate, dt = v.diff.totals;
      var ind = [
        ['Checks', c.status === 'pass' ? c.passed + ' of ' + c.total + ' pass' : (c.status === 'pending' ? 'Not run yet' : 'Never finished'), c.status === 'pass' ? 'ok' : (c.status === 'pending' ? 'idle' : 'stop')],
        ['Diff', v.diff.partial ? dt.files + ' of 6 files, unfinished' : (c.status === 'pass' ? dt.files + ' of 6 files' : dt.files + ' of 6 written, unverified'), v.diff.partial ? 'warn' : (c.status === 'pass' ? 'ok' : 'idle')],
        ['Proof of fix', e.proof.statusLabel, e.proof.status === 'demonstrated' ? 'ok' : 'warn'],
        ['Review', e.review.statusLabel, e.review.status === 'pass_caveat' ? 'ok' : 'idle']
      ];
      P.title = 'Evidence';
      P.act = ev_open_btn();
      P.sum = '<p class="c14-verdict">' + esc(e.verdict.text) + '</p><ul class="c14-ind">' + ind.map(function (x) { return '<li class="t-' + x[2] + '"><span class="k">' + x[0] + '</span><span class="v">' + glyph(x[2]) + '<span>' + esc(x[1]) + '</span></span></li>'; }).join('') + '</ul>';
      var body;
      if (evTab === 'checks') {
        body = '<p class="c14-verdict">' + esc(e.verdict.text) + '</p><p class="c14-h">Counts</p><p><b>On main:</b> ' + esc(e.checks.base.label) + '.<br><b>On the candidate:</b> ' + esc(c.label) + '</p><p class="c14-h">The 8 checks that matter for this change</p>' + ui.testRows(v) +
          '<p class="c14-fine" style="margin-top:8px">' + ranLine(c) + ' Test coverage is ' + ui.metricValue(metric(v, 'coverage')) + ' because no coverage tool is configured.</p>';
      } else if (evTab === 'diff') {
        body = '<p class="c14-fine" style="margin-bottom:10px">' + esc(v.diff.note) + ' ' + dt.files + ' files, ' + esc(RF.fmt.signed(dt.add, dt.del)) + ' lines so far. Each hunk says why it exists and which skill shaped it.</p>' + ui.diffAll(v, { why: true });
      } else {
        var b = e.behavior;
        body = '<p class="c14-h">Proof of fix: ' + esc(e.proof.statusLabel) + '</p><p><code>' + esc(e.proof.test) + '</code></p><p><b>On main:</b> ' + esc(e.proof.before.detail) + '.<br><b>On the candidate:</b> ' + esc(e.proof.after.detail) + '</p>' +
          '<p class="c14-h">Independent review: ' + esc(e.review.statusLabel) + '</p><p>' + (e.review.caveat ? esc(e.review.caveat) : 'The reviewer (' + esc(v.models.reviewer.name) + ') has not started. Nothing to report yet.') + '</p>' +
          '<p class="c14-h">Safety and scope</p><p>' + esc(e.safety.label) + '. ' + esc(e.scope.label) + '.</p>' +
          '<p class="c14-h">What a traveler sees</p><p class="c14-fine">' + esc(b.request) + '</p><div class="c14-ba"><div class="bad"><b>' + esc(b.before.label) + ': ' + esc(b.before.headline) + '</b>' + b.before.lines.map(function (x) { return '<p>' + esc(x) + '</p>'; }).join('') + '</div>' +
          (b.after ? '<div class="good"><b>' + esc(b.after.label) + ': ' + esc(b.after.headline) + '</b>' + b.after.lines.map(function (x) { return '<p>' + esc(x) + '</p>'; }).join('') + '</div>' : '<div><b>On the candidate</b><p class="c14-fine">' + ui.unavailable('Not recorded') + ' ' + esc(b.afterNote) + '</p></div>') + '</div>';
      }
      P.body = '<div data-rf="evidence-view"><div class="c14-tabs" role="tablist">' + [['checks', 'Checks'], ['diff', 'Diff, ' + dt.files + ' files'], ['proof', 'Proof and review']].map(function (t) {
        return '<button type="button" role="tab" data-c14="tab" data-tab="' + t[0] + '" aria-selected="' + (evTab === t[0]) + '">' + t[1] + '</button>'; }).join('') + '</div>' + body + '</div>';
    }

    function fillSkills(v, P) {
      var ap = v.skills.filter(function (s) { return s.applied; }), av = v.skills.filter(function (s) { return !s.applied; });
      P.title = 'Skills';
      P.sum = '<div class="c14-sumline"><span>' + ap.length + ' applied, ' + av.length + ' available.</span><span class="c14-skl">' + ap.map(monoChip).join('') + '<i class="sep"></i>' + av.map(monoChip).join('') + '</span></div>';
      P.body = '<p class="c14-k2" style="margin-top:2px">Applied to run ' + esc(v.run.num) + '</p><div class="c14-chips">' + ui.skillChips(v, 'applied') + '</div>' +
        '<p class="c14-k2">Available</p><div class="c14-chips">' + ui.skillChips(v, 'available') + '</div>' +
        '<p class="c14-fine">Click a skill to read what it contributes. Changes apply from the next run; ' + esc(v.run.num) + ' keeps the ' + ap.length + ' it started with.</p>';
    }

    function fillModel(v, P) {
      var m = v.models;
      P.title = 'Model';
      P.sum = '<div class="c14-sumline"><span><b>' + esc(m.active.name) + '</b> writes</span><span><b>' + esc(m.reviewer.name) + '</b> reviews</span></div>';
      function dots(n) { return '<span class="c14-dots" aria-label="' + n + ' of 5">' + '●'.repeat(n) + '<span style="color:#c3cbce">' + '●'.repeat(5 - n) + '</span></span>'; }
      P.body = '<div class="c14-pairs"><div><small>Writes run ' + esc(v.run.num) + '</small><b>' + esc(m.active.name) + '</b><small>' + esc(m.active.size) + ', ' + esc(m.active.context) + '</small></div>' +
        '<div><small>Reviews it</small><b>' + esc(m.reviewer.name) + '</b><small>' + esc(m.reviewer.size) + ', ' + esc(m.reviewer.context) + '</small></div></div><p class="c14-fine" style="margin-bottom:6px">' + esc(m.note) + '</p>' +
        m.list.map(function (x) {
          var can = x.roles.indexOf('implement') >= 0;
          return '<div class="c14-mrow"><div><b>' + esc(x.name) + '</b> <span class="c14-fine">' + esc(x.size) + '</span><p>' + esc(x.blurb) + '</p><p>Speed ' + dots(x.speed) + ' Depth ' + dots(x.depth) + '</p></div>' +
            '<button type="button" class="rf-pop-btn sm" data-act="model-pick" data-model="' + esc(x.id) + '"' + (can ? '' : ' aria-disabled="true"') + '>' + (x.id === m.next.id ? 'Next run uses this' : (can ? 'Use for next run' : 'Review only')) + '</button></div>';
        }).join('') + '<p class="c14-fine" style="margin-top:8px">' + esc(m.reviewerRule) + ' Token use ' + ui.metricValue(metric(v, 'tokens')) + ' and cost ' + ui.metricValue(metric(v, 'cost')) + ': ' + esc(why(metric(v, 'tokens'))) + '.</p>';
    }

    function fillOlder(v, P) {
      var o = v.older, d = o.diff, dec = v.decisions.filter(function (x) { return x.id === 'resume-41'; })[0];
      P.title = 'Older run ' + esc(o.num);
      P.sum = '<div class="c14-sumline"><span class="rf-status t-stop">' + ui.dot('stop') + esc(o.statusLabel) + '</span><span>' + esc(o.stoppedAgo) + ', at step ' + o.stepNo + ' of 7</span></div>';
      P.body = '<p class="c14-lead" style="font-size:16px">' + esc(o.title) + '</p>' + stepsHtml(o.steps) +
        '<div class="c14-pair"><div><span class="c14-k2">Why it stopped</span>' + esc(o.cause) + '</div><div><span class="c14-k2">Last recorded</span>' + esc(o.lastRecorded) + '</div></div>' +
        '<p class="c14-fine" style="margin-top:8px">' + esc(o.elapsedText) + ' elapsed, written by ' + esc(o.model.name) + '. ' + esc(o.evidence) + '</p>' +
        '<p style="margin-top:10px"><button type="button" class="rf-linkbtn" data-c14="older-diff" aria-expanded="' + olderDiff + '">' + (olderDiff ? 'Hide' : 'Show') + ' the half-finished change to ' + esc(d.path) + '</button> <span class="c14-fine">+' + d.add + ' −' + d.del + '</span></p>' +
        (olderDiff ? '<div class="rf-diff" style="margin-top:8px"><div class="rf-diff-head"><span class="rf-diff-status">Edited</span><code>' + esc(d.path) + '</code><span class="rf-diff-partial">unfinished</span></div>' + d.lines.map(function (l) {
          return '<div class="rf-dl ' + (l[0] === '+' ? 'add' : (l[0] === '-' ? 'del' : 'ctx')) + '"><i></i><b>' + (l[0] === ' ' ? '' : l[0]) + '</b><code>' + esc(l[1]) + '</code></div>'; }).join('') + '</div>' : '') +
        (dec ? '<div class="c14-q" style="margin-top:10px"><span class="c14-k2">Waiting on you</span><p>' + esc(dec.question) + '</p>' + (dec.answered ? '<p class="c14-fine">' + esc(dec.answeredOption.consequence) + ' <button type="button" class="rf-linkbtn" data-act="unanswer" data-decision="' + esc(dec.id) + '">Undo</button></p>' :
          '<div class="row">' + dec.options.map(function (op) { return '<button type="button" class="rf-pop-btn sm" data-act="answer" data-decision="resume-41" data-option="' + esc(op.id) + '" title="' + esc(op.hint) + '">' + esc(op.label) + '</button>'; }).join('') + '</div>') + '</div>' : '');
    }

    function fillFiles(v, P) {
      var touched = v.files.filter(function (f) { return f.status; }), rest = v.files.length - touched.length, notes = v.files.filter(function (f) { return f.note; });
      var tagTxt = { M: 'Edited', A: 'New', planned: 'Planned', older: 'Run #41' };
      P.title = 'Files';
      P.sum = '<div class="c14-sumline"><span>' + v.diff.totals.files + ' of 6 planned files written, ' + esc(RF.fmt.signed(v.diff.totals.add, v.diff.totals.del)) + ' lines.</span></div>';
      P.body = '<p class="c14-fine" style="margin-bottom:4px">Click a file to read its change in the page.</p>' + touched.map(function (f) {
        var d = v.diff.files.filter(function (x) { return x.path === f.path; })[0], isOpen = !!(d && openFiles[f.path]);
        var stat = f.status === 'planned' ? 'not written yet' : (f.status === 'older' ? 'half a change from #41' : '<span class="a">+' + f.add + '</span> <span class="d">−' + f.del + '</span>');
        return '<button type="button" class="c14-fr" data-c14="file" data-path="' + esc(f.path) + '"' + (d ? ' aria-expanded="' + isOpen + '"' : ' aria-disabled="true"') + '><span class="tg ' + f.status + '">' + tagTxt[f.status] + '</span><code>' + esc(f.path) + '</code><span class="st">' + stat + '</span></button>' + (isOpen ? ui.diff(d, { view: v }) : '');
      }).join('') + notes.map(function (f) { return '<div class="c14-fnote">' + icon('lock', 14) + '<div><code>' + esc(f.path) + '</code> is not touched. ' + esc(f.note) + '</div></div>'; }).join('') +
        '<p class="c14-fine" style="margin-top:8px">' + rest + ' other files in the repository are untouched.</p>';
    }

    function fillNotes(v, P) {
      var G = [['fact', 'Facts', '#2a7549'], ['preference', 'Preferences', '#2a62b0'], ['hypothesis', 'Hypotheses, not verified', '#b57a10'], ['rejected', 'Rejected approaches', '#b0352b'], ['issue', 'Known issues', '#5f6b76']];
      var dec = v.decisions.filter(function (x) { return x.id === 'save-note'; })[0];
      P.title = 'Notes';
      P.sum = '<div class="c14-sumline"><span>' + v.notes.length + ' notes: ' + v.notes.filter(function (n) { return n.kind === 'fact'; }).length + ' facts, ' + v.notes.filter(function (n) { return n.kind === 'hypothesis'; }).length + ' hypothesis, ' + v.notes.filter(function (n) { return n.kind === 'rejected'; }).length + ' rejected approach.</span></div>';
      P.body = G.map(function (g) {
        var ns = v.notes.filter(function (n) { return n.kind === g[0]; });
        return ns.length ? '<div class="c14-ng"><h4 style="color:' + g[2] + '">' + g[1] + '</h4>' + ns.map(function (n) { return '<div class="c14-n ' + n.kind + '" style="--nk:' + g[2] + '"><p>' + (n.kind === 'hypothesis' ? '<span class="hl">' + esc(n.text) + '</span>' : esc(n.text)) + '</p><small>' + esc(n.source) + '</small></div>'; }).join('') + '</div>' : '';
      }).join('') + (dec ? '<div class="c14-q" style="margin-top:12px"><span class="c14-k2">Waiting on you</span><p>' + esc(dec.question) + '</p>' + (dec.answered ? '<p class="c14-fine">' + esc(dec.answeredOption.consequence) + ' <button type="button" class="rf-linkbtn" data-act="unanswer" data-decision="' + esc(dec.id) + '">Undo</button></p>' :
        '<div class="row">' + dec.options.map(function (op) { return '<button type="button" class="rf-pop-btn sm" data-act="answer" data-decision="save-note" data-option="' + esc(op.id) + '" title="' + esc(op.hint) + '">' + esc(op.label) + '</button>'; }).join('') + '</div>') + '</div>' : '');
    }

    function fillAsk(it, v, P) {
      var ex = v.chat.messages.filter(function (m) { return m.at === 'now'; });
      (it.ex || []).forEach(function (x) { if (!x.reply && ex[x.base] && ex[x.base].text === x.q && ex[x.base + 1] && ex[x.base + 1].who === 'rockflow') x.reply = ex[x.base + 1].text; });
      P.title = 'Ask RockFlow';
      P.act = '<span class="c14-fine">Simulated. No model is called.</span>';
      P.sum = '<div class="c14-sumline"><span>' + (it.ex && it.ex.length ? esc(it.ex[0].q) : 'No question yet') + '</span></div>';
      P.thread = (it.ex && it.ex.length ? it.ex.map(function (x) {
        return '<p class="c14-askq">' + esc(x.q) + '</p>' + (x.reply ? '<div class="c14-reply"><span class="c14-by">RockFlow, simulated</span><p>' + esc(x.reply) + '</p></div>' : (x.lost ? '<p class="c14-fine">The scenario changed before a reply came, so nothing was recorded.</p>' : '<p class="c14-fine">RockFlow is answering…</p>'));
      }).join('') : '<p class="c14-fine">Ask about this run. The answer lands here in the page, labelled as simulated.</p>');
    }

    var FILL = { run: fillRun, evidence: fillEvidence, skills: fillSkills, model: fillModel, older: fillOlder, files: fillFiles, notes: fillNotes };
    function fillItem(it, v) {
      var el = els[it.id]; if (!el) return;
      if (it.type === 'fold') {
        setHtml(el.querySelector('.ft'), 'Constraints (' + v.brief.constraints.length + ') and when it is done (' + v.brief.done.length + ')');
        el.classList.toggle('is-open', foldOpen); el.querySelector('.c14-foldbtn').setAttribute('aria-expanded', foldOpen);
        var li = function (pre, n) { var o = ''; for (var i = 0; i < n; i++) o += '<li><div class="c14-p c14-li" contenteditable="true" role="textbox" aria-label="Edit" data-p="' + pre + i + '" spellcheck="false"></div></li>'; return o; };
        var cl = el.querySelector('.c14-cl'), dl = el.querySelector('.c14-dl');
        if (!cl.firstChild) { cl.innerHTML = li('c', v.brief.constraints.length); dl.innerHTML = li('d', v.brief.done.length); }
        return;
      }
      if (it.type === 'prose' || it.type === 'para') return;
      var P = { title: '', act: '', sum: '', body: '', thread: null };
      if (it.type === 'ask') fillAsk(it, v, P); else if (it.type === 'decision') fillDecision(v, P, el); else FILL[it.type](v, P);
      setHtml(el.querySelector('.c14-btl'), P.title);
      setHtml(el.querySelector('.c14-bact'), P.act);
      setHtml(el.querySelector('.c14-bsum'), P.sum);
      if (it.type === 'ask') setHtml(el.querySelector('.c14-ask-t'), P.thread); else setHtml(el.querySelector('.c14-bbody'), P.body);
      el.setAttribute('data-open', it.open ? 'true' : 'false');
      var cb = el.querySelector('.c14-cb'); if (cb) cb.setAttribute('aria-expanded', !!it.open);
    }

    /* ---------- header, title, outline, palette, footer ---------- */
    function modelChip(v) {
      var m = v.models;
      return '<button type="button" class="rf-model c14-model' + (m.changed ? ' is-queued' : '') + '" data-rf="model" data-act="model-info" aria-haspopup="dialog" aria-label="' + esc(m.active.name + ' writes run ' + v.run.num + '. ' + m.reviewer.name + ' reviews.' + (m.changed ? ' ' + m.next.name + ' is queued for the next run.' : '') + ' Open the model list') + '">' +
        '<span class="c14-m1"><span class="rf-model-n">' + esc(m.active.name) + '</span><span class="rf-model-r">writes</span>' + (m.changed ? '<span class="c14-mq"><span class="lg">next run: </span><span class="sm">next: </span>' + esc(m.next.name) + '</span>' : '') + '</span>' +
        '<span class="c14-m2">' + esc(m.reviewer.name) + ' reviews</span></button>';
    }
    function renderBar(v) {
      var d = v.decision, p = pillFor(d), ap = v.skills.filter(function (s) { return s.applied; }), av = v.skills.filter(function (s) { return !s.applied; });
      var counts = ap.length + ' applied, ' + av.length + ' available';
      setHtml(bar, '<div class="c14-brand"><b>RockFlow</b><span class="c14-crumb">' + esc(v.project.name) + icon('chevron-right', 12) + 'Brief for run ' + esc(v.run.num) + '</span></div>' +
        '<div class="c14-tick">' + ui.statusChip(v) + '<span data-rf="step">' + esc(stepText(v)) + '</span><span class="c14-clock" data-rf="elapsed">' + esc(v.run.elapsedText) + '</span></div>' +
        '<div class="c14-hr">' + modelChip(v) + '<div class="c14-skl" role="group" aria-label="Skills: ' + esc(counts) + '"><span class="c14-skl-l" title="' + esc(counts) + '"><b>Skills</b><small>' + esc(counts) + '</small></span><span class="c14-skl-c">' +
        ap.map(monoChip).join('') + '<i class="sep"></i>' + av.map(monoChip).join('') + '</span></div>' +
        '<button type="button" class="c14-need" data-rf="decision" data-c14="goto" data-id="decision" style="--nc:' + p.c + ';--nb:' + p.bg + '" aria-label="' + esc(p.t + ': ' + d.question + ' Jump to the decision') + '"><b>' + p.t + '</b><span>' + esc(d.question) + '</span>' + icon('chevron-right', 14) + '</button></div>');
    }
    function renderTitle(v) {
      setHtml(titleEl, esc(v.run.title));
      var base = '<span><b>' + esc(v.project.name) + '</b></span><span>' + esc(v.project.baseBranch) + ' at ' + esc(v.project.baseCommit) + ', ' + v.project.baseChecks + ' of ' + v.project.baseChecks + ' checks pass</span>';
      if (!metaEl.firstChild || metaEl.__base !== base) { metaEl.__base = base; metaEl.innerHTML = base + '<div class="c14-draftbox"></div>'; refreshDraft(); }
    }
    function outlineStatus(it, v) {
      if (it.type === 'run') return { cls: 't-' + v.tone, tag: v.run.stepNo + '/7' };
      if (it.type === 'evidence') { var c = v.evidence.checks.candidate; return { cls: 't-' + (c.status === 'pass' ? 'ok' : (c.status === 'pending' ? 'live' : 'stop')), tag: c.status === 'pass' ? c.passed + ' of ' + c.total : (c.status === 'pending' ? 'partial' : 'unverified') }; }
      if (it.type === 'decision') { var p = pillFor(v.decision); return { cls: 't-' + (p.tone === 'idle' ? 'ok' : p.tone), tag: v.decision.answered ? 'answered' : v.pendingCount + ' waiting' }; }
      return null;
    }
    function renderOutline(v) {
      var rows = items.map(function (it) {
        if (it.type === 'fold') return '<button type="button" data-c14="outline" data-id="brief"><i class="c14-sd hollow"></i>Constraints</button>';
        if (it.type === 'para') return '<button type="button" data-c14="outline" data-id="' + it.id + '" style="--bc:#6fbf4a"><i class="c14-sd" style="--sc:#8fd16f"></i>Your paragraph</button>';
        if (it.type === 'prose') return '<button type="button" data-c14="outline" data-id="' + it.id + '"><i class="c14-sd hollow"></i>' + esc(it.label) + '</button>';
        var T = TYPES[it.type], s = outlineStatus(it, v), nm = it.type === 'ask' ? 'Ask RockFlow' : T.label;
        return '<button type="button" data-c14="outline" data-id="' + it.id + '" style="--bc:' + (it.type === 'decision' ? pillFor(v.decision).c : T.c) + '"' + (it.type === 'evidence' ? ' data-rf-open="evidence"' : '') + '><i class="c14-sd ' + (s ? s.cls : '') + '" ' + (s ? '' : 'style="--sc:' + T.c + '"') + '></i>' + nm + (s ? '<span class="tg">' + esc(s.tag) + '</span>' : '') + '</button>';
      }).join('');
      if (!firstOf('evidence')) {   /* the block was removed: keep evidence one click away, and bring the block back on click */
        var ce = v.evidence.checks.candidate;
        rows += '<button type="button" class="c14-ol-ghost" data-c14="outline" data-id="evidence" data-rf-open="evidence" style="--bc:' + TYPES.evidence.c + '" title="Evidence is not in the page. Click to add the block back and open it." aria-label="Open evidence. It is not in the page, so the block is added back.">' +
          '<i class="c14-sd t-' + (ce.status === 'pass' ? 'ok' : (ce.status === 'pending' ? 'live' : 'stop')) + '"></i>Evidence<span class="tg">' + (ce.status === 'pass' ? ce.passed + ' of ' + ce.total : (ce.status === 'pending' ? 'partial' : 'unverified')) + '</span></button>';
      }
      setHtml(outline, '<p class="c14-ph">In this page</p><div class="c14-ol">' + rows + '</div><button type="button" class="c14-ol-add" data-c14="addblock">' + icon('plus', 14) + 'Add block <span class="c14-k">/</span></button>');
      markActive();
    }
    function renderRail() {
      var todo = MENU_ORDER.filter(function (t) { return !present(t); });
      setHtml(rail, '<p class="c14-ph">Blocks you can add</p>' + (todo.length ? todo.map(function (t) {
        var T = TYPES[t];
        return '<button type="button" class="c14-pal" data-c14="palette" data-type="' + t + '" style="--bc:' + T.c + '" title="Insert at the line you are on">' + icon(T.ic, 15) + '<span>' + T.label + '</span><span class="st">' + icon('plus', 12) + '</span></button>';
      }).join('') : '<p class="c14-fine" style="margin:0 0 0 12px">Every block is already in the page.</p>') +
        '<p class="c14-hint">On an empty line, type <span class="c14-k">/</span> and a name. Drag a grip to reorder the page. With a grip focused, <span style="white-space:nowrap"><span class="c14-k">↑</span> <span class="c14-k">↓</span> also move it.</span></p>');
    }
    function renderFoot() {
      setHtml(foot, '<button type="button" class="c14-btn" data-c14="addblock">' + icon('plus', 14) + 'Add block <span class="c14-k">/</span></button><button type="button" class="c14-btn" data-c14="askbtn">' + icon('chat', 14) + 'Ask RockFlow</button>' +
        '<span class="fine">Chat is closed by default. Ask puts a simulated reply into the page. Nothing here calls a model, saves a change or sends anything.</span>');
    }
    function markActive() {
      var bs = outline.querySelectorAll('[data-c14="outline"]');
      for (var i = 0; i < bs.length; i++) bs[i].classList.toggle('is-on', bs[i].getAttribute('data-id') === activeId);
    }
    function spy() {
      var top = ctx.rectOf(scroller).y + 130, cur = items.length ? items[0].id : '';
      items.forEach(function (it) { var e = els[it.id]; if (e && ctx.rectOf(e).y <= top) cur = it.id; });
      if (scroller.scrollTop + scroller.clientHeight >= scroller.scrollHeight - 4 && items.length) cur = items[items.length - 1].id;
      if (cur !== activeId) { activeId = cur; markActive(); }
    }
    scroller.addEventListener('scroll', spy);

    /* ---------- render ---------- */
    function render(v) {
      initBrief(v);
      if (lastScenario !== null && lastScenario !== v.scenario) items.forEach(function (it) { (it.ex || []).forEach(function (x) { if (!x.reply) x.lost = true; }); });
      lastScenario = v.scenario;
      var fresh = items.some(function (it) { return !els[it.id]; });
      items.forEach(function (it) { elFor(it); });
      if (fresh || !flow.firstChild) arrange();
      renderBar(v); renderTitle(v);
      items.forEach(function (it) { fillItem(it, v); });
      paintProse(); refreshDraft(); renderOutline(v); renderRail(); renderFoot();
      if (menu.open) paintMenu();
      spy();
    }

    /* ---------- moving around ---------- */
    function scrollToEl(el, offset) {
      var target = Math.max(0, scroller.scrollTop + ctx.rectOf(el).y - ctx.rectOf(scroller).y - (offset === undefined ? 84 : offset));
      var quiet = ctx.static || ctx.view().frozen || (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
      if (quiet) scroller.scrollTop = target; else scroller.scrollTo({ top: target, behavior: 'smooth' });
    }
    function flash(el) { el.classList.remove('is-flash'); void el.offsetWidth; el.classList.add('is-flash'); ctx.after(1400, function () { el.classList.remove('is-flash'); }); }
    function jumpTo(id, noFlash) {
      var el = els[id]; if (!el) return;
      scrollToEl(el); if (!noFlash && el.classList.contains('c14-block')) flash(el);
    }
    function openEvidence() {
      var it = firstOf('evidence');
      if (!it) { it = insertBlock('evidence', { open: true, quiet: true }); }
      it.open = true; fillItem(it, ctx.view()); jumpTo(it.id, true);
      var el = els[it.id]; if (el) { var cb = el.querySelector('.c14-open'); if (cb) cb.focus({ preventScroll: true }); }
    }
    function insertBlock(type, o) {
      o = o || {};
      var it = { id: type === 'ask' ? 'ask' + (uid++) : type, type: type, open: o.open === undefined ? true : o.open };
      if (type === 'ask') it.ex = [];
      var at = caretIdx(); items.splice(at, 0, it); caretAfter = it.id;
      elFor(it).classList.add('is-new'); arrange(); fillItem(it, ctx.view()); renderOutline(ctx.view()); renderRail();
      ctx.after(400, function () { if (els[it.id]) els[it.id].classList.remove('is-new'); });
      if (!o.quiet) { jumpTo(it.id, false); say(TYPES[type].label + ' block added to the page.'); }
      return it;
    }
    function removeItem(id) {
      var i = indexOf(id); if (i < 0) return; var it = items[i], el = els[id], label = it.type === 'para' ? 'Paragraph' : TYPES[it.type].label;
      if (caretAfter === id) caretAfter = i > 0 ? items[i - 1].id : '';
      items.splice(i, 1); delete els[id];
      if (el && !ctx.static && !ctx.view().frozen) { el.style.transition = 'opacity .16s, transform .16s'; el.style.opacity = '0'; el.style.transform = 'translateX(-10px)'; ctx.after(170, function () { arrange(); }); } else arrange();
      var v = ctx.view(); renderOutline(v); renderRail(); refreshDraft(); spy();
      ctx.toast(it.type === 'para' ? 'Paragraph removed.' : label + ' block removed. Type / and ' + label.toLowerCase() + ' on an empty line to bring it back.');
      say(label + ' removed from the page.');
    }
    function moveCaret(i) { caretAfter = i > 0 ? items[i - 1].id : ''; arrange(); focusLine(''); }
    function focusLine(val) {
      if (ctx.static) return; inp.value = val || ''; inp.focus({ preventScroll: true });
      if (val && val.charAt(0) === '/') openMenu(val.slice(1)); else closeMenu();
      scrollToEl(lineEl, Math.max(120, ctx.size().h - 380));
    }
    function addPara(text) {
      text = (text || '').replace(/\s+/g, ' ').trim(); if (!text) return;
      var it = { id: 'para' + (uid++), type: 'para', key: 'u' + uid }; CUR[it.key] = text;
      items.splice(caretIdx(), 0, it); caretAfter = it.id; arrange(); paintProse(); refreshDraft(); renderOutline(ctx.view()); renderRail(); inp.value = ''; closeMenu();
      ctx.after(60, function () { jumpTo(it.id, true); }); say('Paragraph added. Draft, not saved.');
    }

    /* FLIP: reorder, then slide every moved item from where it was to where it is now. */
    function flip(mutate, lifted) {
      var before = {}; items.forEach(function (i) { var e = els[i.id]; if (e) before[i.id] = e.getBoundingClientRect().top; });
      mutate(); if (lifted) { lifted.style.transform = ''; lifted.classList.remove('is-lifted'); } arrange();
      var s = ctx.scale(), moved = [];
      items.forEach(function (i) {
        var e = els[i.id]; if (!e || before[i.id] === undefined) return;
        var d = (before[i.id] - e.getBoundingClientRect().top) / s;
        if (Math.abs(d) > 1) { e.style.transition = 'none'; e.style.transform = 'translateY(' + d + 'px)'; moved.push(e); }
      });
      void flow.offsetHeight;
      moved.forEach(function (e) { e.style.transition = 'transform .3s cubic-bezier(.2,.8,.2,1)'; e.style.transform = ''; });
      ctx.after(340, function () { moved.forEach(function (e) { e.style.transition = ''; }); });
      renderOutline(ctx.view()); spy();
    }
    function moveBy(id, dir) {
      var i = indexOf(id), j = i + dir; if (i < 0 || j < 0 || j >= items.length) return;
      var it = items[i];
      flip(function () { items.splice(i, 1); items.splice(j, 0, it); });
      var g = els[id] && els[id].querySelector('.c14-grip'); if (g) g.focus({ preventScroll: true });
      say((it.type === 'para' ? 'Paragraph' : TYPES[it.type].label) + ' moved to position ' + (j + 1) + ' of ' + items.length + '.');
    }

    /* ---------- primary interaction 1: drag a block by its grip ---------- */
    var dg = null;
    function dragUpdate() {
      if (!dg || dg.cancel) return;
      var tot = dg.dy + (scroller.scrollTop - dg.s0), cy = dg.cy0 + tot;
      dg.el.style.transform = 'translateY(' + tot + 'px)';
      var others = items.filter(function (i) { return i !== dg.it; }), slot = 0;
      others.forEach(function (i) { var e = els[i.id]; if (e && e.offsetTop + e.offsetHeight / 2 < cy) slot++; });
      dg.slot = slot;
      var y, nx = others[slot] && els[others[slot].id], pv = slot > 0 && els[others[slot - 1].id];
      y = nx ? nx.offsetTop - 10 : (pv ? pv.offsetTop + pv.offsetHeight + 10 : 0);
      dropEl.style.top = y + 'px'; dropEl.classList.add('is-on');
    }
    function dragTick() {
      if (!dg) return;
      var sr = ctx.rectOf(scroller), y = dg.y - sr.y;
      if (y < 70) scroller.scrollTop -= Math.ceil((70 - y) / 5); else if (y > sr.h - 70) scroller.scrollTop += Math.ceil((y - (sr.h - 70)) / 5);
      dragUpdate();
    }
    ctx.drag(flow, {
      selector: '.c14-grip',
      start: function (e, p, target) {
        var el = target.closest('.c14-item'); if (!el) return false;
        var it = byId(el.getAttribute('data-id')); if (!it) return false;
        dg = { el: el, it: it, s0: scroller.scrollTop, cy0: el.offsetTop + el.offsetHeight / 2, dy: 0, y: ctx.rectOf(scroller).y + 200, slot: indexOf(it.id), off: null };
        el.classList.add('is-lifted'); flow.classList.add('is-sorting'); dg.cy0 = el.offsetTop + el.offsetHeight / 2; dg.off = ctx.every(16, dragTick);
        homeEl.style.top = el.offsetTop + 'px'; homeEl.style.height = el.offsetHeight + 'px'; homeEl.classList.add('is-on');
      },
      move: function (m) { if (!dg) return; dg.dy = m.dy; dg.y = m.y; dragUpdate(); },
      end: function (m) {
        if (!dg) return; var d = dg; dg = null; if (d.off) d.off();
        flow.classList.remove('is-sorting'); dropEl.classList.remove('is-on'); homeEl.classList.remove('is-on');
        var cur = indexOf(d.it.id), stay = !m.moved || d.cancel || d.slot === cur;
        flip(function () { if (!stay) { items.splice(cur, 1); items.splice(d.slot, 0, d.it); } }, d.el);
        if (stay) return;
        say((d.it.type === 'para' ? 'Paragraph' : TYPES[d.it.type].label) + ' moved to position ' + (d.slot + 1) + ' of ' + items.length + '.');
      }
    });

    /* ---------- primary interaction 2: the slash menu on the caret line ---------- */
    function slashRows(low) {
      if (!low) return MENU_ORDER.slice();
      var byLabel = MENU_ORDER.filter(function (t) { return TYPES[t].label.toLowerCase().indexOf(low) >= 0; });
      byLabel.sort(function (a, b) { return (TYPES[a].label.toLowerCase().indexOf(low) === 0 ? 0 : 1) - (TYPES[b].label.toLowerCase().indexOf(low) === 0 ? 0 : 1); });
      if (byLabel.length) return byLabel;
      return MENU_ORDER.filter(function (t) { return TYPES[t].kw.toLowerCase().indexOf(low) >= 0; });
    }
    function openMenu(q) {
      var low = q.toLowerCase().trim(), ask = /^ask(\s|$)/.test(low);
      if (menu.q !== q) { menu.sel = 0; }
      menu.q = q; menu.open = true;
      menu.rows = ask ? ['ask'] : slashRows(low);
      menu.sel = Math.min(menu.sel, Math.max(0, menu.rows.length - 1)); paintMenu();
      ctx.after(0, ensureMenuVisible);
    }
    function closeMenu() { menu.open = false; menu.q = null; menuEl.classList.remove('is-open'); inp.setAttribute('aria-expanded', 'false'); inp.removeAttribute('aria-activedescendant'); }
    function paintMenu() {
      var askText = /^ask\s+(.+)/i.exec((menu.q || '').trim());
      var html = '<div class="c14-mh">Insert a live block at this line</div>' + (menu.rows.length ? menu.rows.map(function (t, i) {
        var T = TYPES[t], on = present(t);
        return '<button type="button" class="c14-mi' + (i === menu.sel ? ' is-sel' : '') + '" role="option" id="c14-mi-' + t + '" aria-selected="' + (i === menu.sel) + '" data-c14="pick" data-type="' + t + '" style="--bc:' + T.c + '"><span class="ic">' + icon(T.ic, 15) + '</span><b>' + (t === 'ask' ? '/ask' : T.label) + '</b><span class="bl">' + esc(t === 'ask' && askText ? 'Send: ' + askText[1] : T.blurb) + '</span>' + (on ? '<span class="tg">in page</span>' : '') + '</button>';
      }).join('') : '<div class="c14-mn">No block called “' + esc(menu.q) + '”. Esc to cancel.</div>') +
        '<div class="c14-mf"><span class="c14-k">↑</span> <span class="c14-k">↓</span> choose <span class="c14-k">Enter</span> insert <span class="c14-k">Esc</span> cancel</div>';
      menuEl.innerHTML = html; menuEl.classList.add('is-open'); inp.setAttribute('aria-expanded', 'true');
      if (menu.rows.length) inp.setAttribute('aria-activedescendant', 'c14-mi-' + menu.rows[menu.sel]);
    }
    function ensureMenuVisible() {
      if (!menu.open) return;
      var mr = ctx.rectOf(menuEl), sr = ctx.rectOf(scroller), over = mr.y + mr.h - (sr.y + sr.h) + 16;
      if (over > 0) scroller.scrollTop += over;
    }
    function pick(type) {
      var q = (menu.q || ''), text = q.replace(/^ask\s*/i, '').trim();
      inp.value = ''; closeMenu();
      if (type === 'ask') { var it = insertBlock('ask'); if (text) sendAsk(it, text); else focusAskInput(it); return; }
      if (present(type)) { var ex = firstOf(type); if (type === 'evidence') openEvidence(); else { ex.open = true; fillItem(ex, ctx.view()); jumpTo(ex.id); } ctx.toast(TYPES[type].label + ' is already in the page, so you jumped to it.'); return; }
      insertBlock(type);
    }
    function focusAskInput(it) { ctx.after(60, function () { var i = els[it.id] && els[it.id].querySelector('.c14-askform input'); if (i && !ctx.static) i.focus({ preventScroll: true }); }); }
    function sendAsk(it, text) {
      var ex = ctx.view().chat.messages.filter(function (m) { return m.at === 'now'; });
      it.ex.push({ q: text, base: ex.length, reply: '' }); it.open = true; store.sendChat(text);
    }
    inp.addEventListener('input', function () { var v = inp.value; if (v.charAt(0) === '/') openMenu(v.slice(1)); else closeMenu(); });
    inp.addEventListener('blur', function () { closeMenu(); });
    inp.addEventListener('keydown', function (e) {
      if (e.isComposing) return;
      if (menu.open) {
        var n = menu.rows.length;
        if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); if (n) { menu.sel = (menu.sel + (e.key === 'ArrowDown' ? 1 : n - 1)) % n; paintMenu(); } }
        else if (e.key === 'Enter' || e.key === 'Tab') { e.preventDefault(); if (n) pick(menu.rows[menu.sel]); }
        else if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); inp.value = ''; closeMenu(); }
        return;
      }
      if (e.key === 'Enter') { e.preventDefault(); addPara(inp.value); }
      else if (e.key === 'Escape') { e.stopPropagation(); if (inp.value) inp.value = ''; else ctx.focus(); }
    });
    menuEl.addEventListener('mousedown', function (e) { e.preventDefault(); });
    menuEl.addEventListener('mousemove', function (e) {
      var b = e.target.closest && e.target.closest('.c14-mi'); if (!b) return;
      var i = menu.rows.indexOf(b.getAttribute('data-type'));
      if (i >= 0 && i !== menu.sel) { menu.sel = i; var all = menuEl.querySelectorAll('.c14-mi'); for (var k = 0; k < all.length; k++) all[k].classList.toggle('is-sel', k === i); }
    });

    /* ---------- prose editing ---------- */
    function proseOf(t) { return t && t.closest ? t.closest('[data-p]') : null; }
    function readText(p) { return p.textContent.replace(/\s+/g, ' '); }
    flow.addEventListener('focusin', function (e) { var p = proseOf(e.target); if (p) p.__start = CUR[p.getAttribute('data-p')]; });
    flow.addEventListener('input', function (e) {
      var p = proseOf(e.target); if (!p) return; var k = p.getAttribute('data-p');
      CUR[k] = readText(p); p.classList.toggle('is-edited', ORIG[k] !== undefined && CUR[k] !== ORIG[k]); refreshDraft();
    });
    flow.addEventListener('focusout', function (e) {
      var p = proseOf(e.target); if (!p) return; var k = p.getAttribute('data-p');
      if (p.__revert) {   /* Esc: put back what the paragraph said when it was focused, and do not read the edited DOM */
        p.__revert = false; CUR[k] = p.__start; p.classList.remove('is-edited'); p.__h = null; setHtml(p, markedHtml(k)); refreshDraft(); return;
      }
      var t = readText(p).trim();
      if (!t) { t = ORIG[k] !== undefined ? ORIG[k] : ''; if (t) ctx.toast('Left blank, so the original text is back.'); }
      CUR[k] = t; if (!t) { var it = items.filter(function (i) { return i.key === k; })[0]; if (it) { removeItem(it.id); return; } }
      p.classList.remove('is-edited'); p.__h = null; setHtml(p, markedHtml(k)); refreshDraft();
    });
    flow.addEventListener('keydown', function (e) {
      var p = proseOf(e.target);
      if (p) {
        if (e.key === 'Enter') { e.preventDefault(); p.blur(); ctx.focus(); }
        else if (e.key === 'Escape') { e.stopPropagation(); var was = CUR[p.getAttribute('data-p')] !== p.__start; p.__revert = true; p.blur(); ctx.focus(); say(was ? 'Edit cancelled. The paragraph is back as it was.' : 'Edit cancelled.'); }
        return;
      }
      var g = e.target.closest && e.target.closest('.c14-grip');
      if (g && (e.key === 'ArrowUp' || e.key === 'ArrowDown')) { e.preventDefault(); moveBy(g.closest('.c14-item').getAttribute('data-id'), e.key === 'ArrowUp' ? -1 : 1); }
    });
    flow.addEventListener('paste', function (e) {
      var p = proseOf(e.target); if (!p) return; e.preventDefault();
      var t = ((e.clipboardData || window.clipboardData).getData('text/plain') || '').replace(/\s+/g, ' ');
      if (doc.execCommand) doc.execCommand('insertText', false, t);
    });
    flow.addEventListener('submit', function (e) {
      var f = e.target.closest && e.target.closest('.c14-askform'); if (!f) return; e.preventDefault();
      var i = f.elements.msg, it = byId(f.closest('.c14-item').getAttribute('data-id'));
      if (it && i.value.trim()) { sendAsk(it, i.value.trim()); i.value = ''; }
    });

    /* ---------- clicks ---------- */
    root.addEventListener('click', function (e) {
      if (!e.target.closest || e.target.closest('[data-act]')) return;
      var t = e.target.closest('[data-c14]'); if (!t) return;
      var a = t.getAttribute('data-c14'), id = t.getAttribute('data-id'), it = id ? byId(id) : null, v = ctx.view();
      switch (a) {
        case 'toggle': if (it) { it.open = !it.open; fillItem(it, v); } break;
        case 'remove': removeItem(id); break;
        case 'open-evidence': openEvidence(); break;
        case 'tab': evTab = t.getAttribute('data-tab'); fillItem(firstOf('evidence'), v); break;
        case 'goto': if (!firstOf('decision')) insertBlock('decision', { quiet: true }); jumpTo(firstOf('decision').id); break;
        case 'outline': if (id === 'evidence') openEvidence(); else jumpTo(id); break;
        case 'palette': pick2(t.getAttribute('data-type')); break;
        case 'gap': moveCaret(parseInt(t.getAttribute('data-i'), 10)); break;
        case 'pick': pick(t.getAttribute('data-type')); break;
        case 'addblock': focusLine('/'); break;
        case 'askbtn': { var ai = insertBlock('ask'); focusAskInput(ai); break; }
        case 'file': { var p = t.getAttribute('data-path'); if (v.diff.files.some(function (f) { return f.path === p; })) { openFiles[p] = !openFiles[p]; fillItem(firstOf('files'), v); } break; }
        case 'fold': foldOpen = !foldOpen; fillItem(byId('brief'), v); break;
        case 'older-diff': olderDiff = !olderDiff; fillItem(firstOf('older'), v); break;
        case 'also': alsoOpen = !alsoOpen; fillItem(firstOf('decision'), v); break;
        case 'discard':
          Object.keys(ORIG).forEach(function (k) { CUR[k] = ORIG[k]; });
          items.filter(function (i) { return i.type === 'para'; }).forEach(function (i) { var ix = indexOf(i.id); if (caretAfter === i.id) caretAfter = ix > 0 ? items[ix - 1].id : ''; items.splice(ix, 1); delete els[i.id]; });
          arrange(); paintProse(); refreshDraft(); renderOutline(v); renderRail(); ctx.toast('Edits discarded. The page matches what the run was given.'); break;
        default: break;
      }
    });
    function pick2(type) {
      if (present(type)) { var ex = firstOf(type); if (type === 'evidence') openEvidence(); else { ex.open = true; fillItem(ex, ctx.view()); jumpTo(ex.id); } return; }
      var it = insertBlock(type); if (type === 'ask') focusAskInput(it);
    }
    ctx.onKey(function (e) {
      if (dg && e.key === 'Escape') { dg.cancel = true; dg.el.style.transform = ''; dropEl.classList.remove('is-on'); homeEl.classList.remove('is-on'); e.stopPropagation(); say('Move cancelled.'); return; }
      if (isEditing(e.target)) return;
      if (e.key === '/' && !e.metaKey && !e.ctrlKey && !e.altKey) { e.preventDefault(); focusLine('/'); return; }
      if (e.key === 'Escape') {
        var ev = e.target.closest && e.target.closest('.c14-block[data-type="evidence"]'), it = firstOf('evidence');
        if (ev && it && it.open) { it.open = false; fillItem(it, ctx.view()); var cb = els[it.id].querySelector('.c14-open'); if (cb) cb.focus({ preventScroll: true }); }
      }
    });
    ctx.subscribe(render);
  }
});
