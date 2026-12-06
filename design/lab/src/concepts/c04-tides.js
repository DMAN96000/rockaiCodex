/* c04 Tides. Family 1, Expandable workspaces.
   Rule: the run's state decides what is big. Every module is a tile whose rectangle comes from a weight per module (a small binary-split layout),
   tiles glide to new rectangles when the state changes, and each one explains its size. Grow a tile to pin it as the hero and lock it against the weights.
   Way back: the shrink button on a pinned tile, Esc (releases the newest pin) or Auto layout (releases all). Keys 1 to 7 pin or release a tile. */
RF.register({
  id: 'c04', n: 4, family: 'expand', name: 'Tides',
  oneLine: 'The run’s state decides what is big: tiles swell and shrink as it changes, each says why, and you can pin any tile to override.',
  howItWorks: 'Every module is a tile, and a weight per module, set by the run’s state, decides its size. When the run stops, finishes or you answer a decision, the tiles glide to new rectangles and each one says why it is that size. Grow any tile to pin it as the hero and ignore the weights; Auto layout hands the sizing back to the tide.',
  tryThis: [
    'Switch Running, Interrupted and Ready in the lab bar and watch Active run, Decisions and Evidence trade room. Read the “why” line at the foot of each tile.',
    'Click the grow button on Chat, or press 7. It takes the hero slot and shows a lock. Press Esc to release it, or the shrink button on the tile.',
    'Answer the decision in any scenario. Its tile shrinks because the question no longer blocks, and the run or the evidence takes the room.',
    'Pin two tiles (press 2 and 3) to read the diff beside the decision. Auto layout releases both and the tide takes over again.'
  ],
  bestFor: 'Letting the state of the run decide what you read next, with the reason shown and a manual override.',
  tradeoff: 'Tiles move when the state changes, so something you were reading can shrink under you unless you pin it.',
  visual: 'Deep indigo water, blue-teal tiles, a sand-coloured tile for whatever has grown, rounded heavy type and a slow wave line.',
  accent: '#2a4a7a',
  modules: {
    chat: 'A thin closed tile at the bottom of the tide. Grow or pin it (key 7) and it becomes the hero with the thread and the box.',
    model: 'Chip in the top strip, plus a small Model tile with writer, reviewer and the next-run picker; it opens up when grown.',
    skills: 'Monograms stay visible on the Skills tile at every size. Click one for its description; grow the tile for what each did.',
    project: 'Project tile: base and goal when small, the brief, notes and files when it grows or you pin it.',
    run: 'Status, step and clock in the top strip, plus the Active run tile. It is the hero while the run is live.',
    evidence: 'Evidence tile with a grow button that opens it. Large, it has Checks, Diff and Proof tabs. It grows when a candidate is ready.',
    decisions: '“Needs you” button in the top strip and a Decisions tile that grows when a decision blocks and shrinks once you answer.'
  },
  css: `
.rf-root { --rf-bg: #1b2150; --rf-surface: #2f5489; --rf-wash: #274472; --rf-wash2: #35588f; --rf-fg: #eef2ff; --rf-muted: #b7c3ee; --rf-line: #4f70ab;
  --rf-accent: #7fe0c9; --rf-on-accent: #0f2750; --rf-focus: #f3dcae; --rf-ok: #7fe0c9; --rf-warn: #f0c35a; --rf-bad: #ff9d86; --rf-live: #8fc3ff;
  --rf-warn-bg: #4f4524; --rf-warn-fg: #f6e2a0; --rf-add: rgba(127, 224, 201, .2); --rf-del: rgba(255, 157, 134, .22); --rf-pop-bg: #212c69;
  --rf-font: ui-rounded, "SF Pro Rounded", "Hiragino Maru Gothic ProN", "Avenir Next Rounded", Nunito, Inter, sans-serif;
  --c04-sand: #f3dcae; --c04-ink: #1b2150; --c04-now-bg: #ff9d86; --c04-now-fg: #2a1010; --c04-soon-bg: #f0c35a; --c04-soon-fg: #2b2100; --c04-done-bg: #7fe0c9; --c04-done-fg: #0f2750; --c04-later-bg: rgba(255, 255, 255, .16); --c04-later-fg: #eef2ff;
  background: linear-gradient(180deg, #222b6b 0%, #171c49 100%); }
/* kernel parts that default to 11 to 11.96px are lifted to 12px so nothing in this concept reads under 12 */
.c04-tile .rf-skill-mono, .c04-tile .rf-msg-w, .c04-tile .rf-msg-w time, .c04-tile .rf-diff-status, .c04-tile .rf-diff-partial, .c04-tile .rf-test-n, .c04-tile .rf-tag, .c04-tile code, .rf-pop .rf-skill-mono, .rf-pop em { font-size: 12px; }
.rf-pop { border-radius: 18px; } .rf-pop-btn, .rf-pop-x { border-radius: 999px; } .rf-model-row { border-radius: 14px; } .rf-toast { border-radius: 14px; }
.rf-status { font-weight: 800; }

/* wave line */
.c04-wave { position: absolute; left: 0; top: 57px; width: 100%; height: 26px; overflow: hidden; pointer-events: none; opacity: .36; }
.c04-wave svg { position: absolute; left: 0; top: 0; color: #7fe0c9; animation: c04-drift 48s linear infinite; }
.c04-wave svg + svg { top: 7px; color: #8fc3ff; opacity: .7; animation-duration: 76s; animation-direction: reverse; }
@keyframes c04-drift { to { transform: translateX(-640px); } }
@media (prefers-reduced-motion: reduce) { .c04-wave svg, .c04-tile[data-pulse]::after, .c04-b.is-in { animation: none !important; } }

/* top strip */
.c04-top { position: absolute; left: 0; right: 0; top: 0; height: 64px; z-index: 3; display: flex; align-items: center; gap: 14px; padding: 0 18px 2px; }
.c04-brand { display: flex; align-items: center; gap: 10px; flex: none; }
.c04-logo { width: 36px; height: 36px; border-radius: 50%; background: var(--c04-sand); color: var(--c04-ink); display: grid; place-items: center; }
.c04-brand b { display: block; font-size: 16px; font-weight: 800; line-height: 1.1; } .c04-brand small { display: block; font-size: 12px; color: var(--rf-muted); line-height: 1.2; }
.c04-top .rf-status { flex: none; padding: 6px 14px 6px 11px; border-radius: 999px; font-size: 14px; background: rgba(255, 255, 255, .1); }
.c04-top .rf-status.t-live { background: rgba(143, 195, 255, .17); } .c04-top .rf-status.t-ok { background: rgba(127, 224, 201, .17); } .c04-top .rf-status.t-stop { background: rgba(255, 157, 134, .17); }
.c04-step { display: grid; line-height: 1.15; flex: none; } .c04-step b { font-size: 15px; font-weight: 800; } .c04-step span { font-size: 12.5px; color: var(--rf-muted); }
.c04-clk { display: grid; line-height: 1.1; flex: none; } .c04-clk b { font-size: 24px; font-weight: 800; font-variant-numeric: tabular-nums; letter-spacing: .01em; } .c04-clk small { font-size: 12px; color: var(--rf-muted); }
.c04-top .rf-model { flex: none; background: rgba(255, 255, 255, .1); border-color: transparent; border-radius: 999px; padding: 7px 15px; }
.c04-top .rf-model:hover { background: rgba(255, 255, 255, .18); border-color: transparent; } .c04-top .rf-model-n { font-weight: 800; }
.c04-need { margin-left: auto; flex: 0 1 500px; min-width: 0; display: flex; align-items: center; gap: 10px; padding: 7px 12px 7px 18px; border-radius: 24px; text-align: left; line-height: 1.2; background: var(--c04-now-bg); color: var(--c04-now-fg); transition: filter .2s; }
.c04-need.soon { background: var(--c04-soon-bg); color: var(--c04-soon-fg); } .c04-need.done { background: var(--c04-done-bg); color: var(--c04-done-fg); }
.c04-need:hover { filter: brightness(1.07); } .c04-need-t { flex: 1; min-width: 0; font-size: 13px; line-height: 1.28; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; } .c04-need b { font-weight: 800; margin-right: 7px; }
.c04-na2 { display: none; } .c04-need-t.alt .c04-nq { display: none; } .c04-need-t.alt .c04-na2 { display: inline; }   /* when the question needs more than two lines, the strip names the choices instead (set by fitNeed) */
.c04-auto { flex: none; display: flex; align-items: center; gap: 10px; padding: 6px 14px 6px 8px; border-radius: 999px; background: rgba(255, 255, 255, .08); text-align: left; line-height: 1.15; }
.c04-auto:hover { background: rgba(255, 255, 255, .16); } .c04-auto b { display: block; font-size: 13.5px; font-weight: 800; } .c04-auto small { display: block; font-size: 12px; color: var(--rf-muted); }
.c04-sw { width: 38px; height: 22px; border-radius: 11px; background: rgba(255, 255, 255, .22); position: relative; flex: none; transition: background .25s; }
.c04-sw i { position: absolute; left: 3px; top: 3px; width: 16px; height: 16px; border-radius: 50%; background: #fff; transition: transform .25s; }
.c04-auto.on .c04-sw { background: #7fe0c9; } .c04-auto.on .c04-sw i { transform: translateX(16px); background: #0f2750; }

/* stage and tiles */
.c04-stage { position: absolute; inset: 0; pointer-events: none; }
.c04-tile { --ease: cubic-bezier(.22, .9, .28, 1); position: absolute; display: flex; flex-direction: column; padding: 16px 20px 13px; border-radius: 26px; pointer-events: auto; overflow: hidden; container-type: size; container-name: c04t;
  --c04-bg: #2a4a7a; color: var(--rf-fg); background: var(--c04-bg); box-shadow: inset 0 1px 0 rgba(255, 255, 255, .09), 0 12px 26px rgba(7, 9, 38, .38); font-size: 14px;
  transition: left .62s var(--ease), top .62s var(--ease), width .62s var(--ease), height .62s var(--ease), background-color .5s, box-shadow .5s; }
.c04-boot .c04-tile { transition: none !important; }
.c04-tile[data-tier="sm"] { --c04-bg: #27437a; font-size: 13.5px; } .c04-tile[data-tier="xs"] { --c04-bg: #243b73; font-size: 13px; padding: 10px 14px 8px; }
.c04-tile[data-tier="xs"], .c04-tile[data-tier="sm"] { cursor: pointer; } .c04-tile[data-tier="xs"]:hover, .c04-tile[data-tier="sm"]:hover { --c04-bg: #2d4c86; }
.c04-tile[data-tier="lg"] { --c04-bg: #f3dcae; color: var(--c04-ink); font-size: 14.5px; padding: 20px 24px 15px; box-shadow: 0 16px 36px rgba(7, 9, 38, .45);
  --rf-fg: #1b2150; --rf-muted: #58557a; --rf-surface: #fff8e6; --rf-wash: #f8e8c3; --rf-wash2: #ecd3a0; --rf-line: #d8bf88; --rf-accent: #243a8a; --rf-on-accent: #fff8e6; --rf-focus: #243a8a;
  --rf-ok: #17725a; --rf-warn: #8a5a00; --rf-bad: #ad3524; --rf-live: #2a5fc2; --rf-warn-bg: #f6dca0; --rf-warn-fg: #5e4300; --rf-add: #d9efd2; --rf-del: #f8d8cb;
  --c04-now-bg: #ad3524; --c04-now-fg: #fff; --c04-soon-bg: #8a5a00; --c04-soon-fg: #fff; --c04-done-bg: #17725a; --c04-done-fg: #fff; --c04-later-bg: #58557a; --c04-later-fg: #fff; }
.c04-tile[data-pinned="1"] { box-shadow: 0 0 0 3px #1b2150, 0 0 0 5px #f3dcae, 0 16px 36px rgba(7, 9, 38, .45); }
.c04-tile[data-pulse]::after { content: ""; position: absolute; inset: 0; border-radius: 26px; pointer-events: none; box-shadow: inset 0 0 0 2px rgba(240, 195, 90, .75); animation: c04-breathe 3.2s ease-in-out infinite; }
@keyframes c04-breathe { 0%, 100% { opacity: 0; } 50% { opacity: 1; } }

.c04-h { flex: none; display: flex; align-items: center; gap: 10px; min-height: 32px; }
.c04-ic { width: 32px; height: 32px; border-radius: 50%; flex: none; display: grid; place-items: center; background: rgba(255, 255, 255, .13); }
.c04-tile[data-tier="xs"] .c04-ic { width: 28px; height: 28px; } .c04-tile[data-tier="lg"] .c04-ic { background: var(--c04-ink); color: var(--c04-sand); width: 36px; height: 36px; }
.c04-h h2 { flex: 1; min-width: 0; font-size: 17px; font-weight: 800; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.c04-tile[data-tier="xs"] .c04-h h2 { font-size: 15px; } .c04-tile[data-tier="lg"] .c04-h h2 { font-size: 22px; letter-spacing: -.01em; }
.c04-badge { display: none; align-items: center; gap: 5px; padding: 3px 10px 3px 8px; border-radius: 999px; background: var(--c04-ink); color: var(--c04-sand); font-size: 12px; font-weight: 800; flex: none; }
@container c04t (max-width: 285px) { .c04-badge .t { display: none; } .c04-badge { padding: 0; width: 24px; height: 24px; justify-content: center; } }
.c04-tile[data-pinned="1"] .c04-badge { display: inline-flex; } .c04-tile[data-tier="xs"] .c04-badge, .c04-tile[data-tier="sm"] .c04-badge { display: none; }
.c04-tile:not([data-tier="lg"])[data-pinned="1"] .c04-badge { background: var(--c04-sand); color: var(--c04-ink); }
.c04-pin { width: 32px; height: 32px; border-radius: 50%; flex: none; display: grid; place-items: center; background: rgba(255, 255, 255, .13); transition: background .2s, transform .2s; }
.c04-pl { display: none; font-size: 13px; font-weight: 800; }
@container c04t (min-width: 236px) { .c04-tile[data-tier] .c04-pin.has-l { width: auto; padding: 0 13px 0 10px; gap: 6px; border-radius: 999px; grid-auto-flow: column; } .c04-pin.has-l .c04-pl { display: inline; } }
.c04-pin:hover { background: rgba(255, 255, 255, .28); transform: scale(1.08); } .c04-tile[data-tier="xs"] .c04-pin { width: 28px; height: 28px; }
.c04-tile[data-tier="lg"] .c04-pin { background: rgba(27, 33, 80, .13); } .c04-tile[data-tier="lg"] .c04-pin:hover { background: rgba(27, 33, 80, .26); }
.c04-tile[data-pinned="1"] .c04-pin { background: var(--c04-sand); color: var(--c04-ink); } .c04-tile[data-pinned="1"][data-tier="lg"] .c04-pin { background: var(--c04-ink); color: var(--c04-sand); }

.c04-b { flex: 1; min-height: 0; margin-top: 10px; display: flex; flex-direction: column; gap: 8px; overflow: hidden; position: relative; }
.c04-tile[data-tier="xs"] .c04-b { margin-top: 6px; gap: 4px; } .c04-tile[data-tier="md"] .c04-b { gap: 7px; } .c04-b > *:not(.c04-scroll):not(.c04-chat) { flex-shrink: 0; }
.c04-b[data-cut] [data-p="1"] { display: none !important; } .c04-b[data-cut="2"] [data-p="2"], .c04-b[data-cut="3"] [data-p="2"], .c04-b[data-cut="3"] [data-p="3"] { display: none !important; }
.c04-b.is-in { animation: c04-in .5s .14s both cubic-bezier(.2, .8, .3, 1); } @keyframes c04-in { from { opacity: 0; transform: translateY(8px); } }
.c04-scroll > * { flex-shrink: 0; }
/* Scrolling areas: the "More below" cue never floats over content. It lives in its own row under the scroll area (the row is reserved only while the content overflows),
   and the scroll area itself fades out toward the edge that has more, so a half-visible line reads as "this continues" rather than as a cut. */
.c04-scroll { --t1: 0px; --t2: 0px; --b1: 0px; --b2: 0px; flex: 1; min-height: 0; overflow: auto; margin-right: -10px; padding-right: 10px; display: flex; flex-direction: column; gap: 10px; }
.c04-scroll.ft, .c04-scroll.fb { -webkit-mask-image: linear-gradient(to bottom, transparent 0, rgba(0, 0, 0, .3) var(--t1), #000 var(--t2), #000 calc(100% - var(--b2)), rgba(0, 0, 0, .3) calc(100% - var(--b1)), transparent 100%);
  mask-image: linear-gradient(to bottom, transparent 0, rgba(0, 0, 0, .3) var(--t1), #000 var(--t2), #000 calc(100% - var(--b2)), rgba(0, 0, 0, .3) calc(100% - var(--b1)), transparent 100%); }
.c04-scroll.ft { --t1: 8px; --t2: 18px; } .c04-scroll.fb { --b1: 8px; --b2: 22px; }
.c04-cue { flex: none; display: none; align-items: center; justify-content: center; height: 26px; margin-top: -4px; } .c04-cue.has { display: flex; }
.c04-more { display: inline-flex; align-items: center; padding: 3px 12px 3px 14px; border-radius: 999px; background: var(--c04-sand); color: var(--c04-ink); font-size: 12px; font-weight: 800; line-height: 1.3; transition: filter .2s; }
.c04-more:hover { filter: brightness(1.06); } .c04-tile[data-tier="lg"] .c04-more { background: var(--c04-ink); color: var(--c04-sand); }
.c04-dn, .c04-up { display: inline-flex; align-items: center; gap: 5px; } .c04-up, .c04-cue.end .c04-dn { display: none; } .c04-cue.end .c04-up { display: inline-flex; }
.c04-why { flex: none; margin-top: 9px; padding-top: 9px; border-top: 1.5px dashed color-mix(in srgb, currentColor 28%, transparent); display: flex; gap: 8px; align-items: flex-start; font-size: 12.5px; line-height: 1.35; color: var(--rf-muted); }
.c04-why svg { flex: none; margin-top: 1px; } .c04-why b { color: var(--rf-fg); font-weight: 800; } .c04-why > span { display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; } .c04-why .s, .c04-why .x { display: none; }
@container c04t (max-height: 262px) or (max-width: 255px) { .c04-why .l { display: none; } .c04-why .s { display: inline; } .c04-why > span { -webkit-line-clamp: 2; } }
@container c04t (max-height: 122px) { .c04-why { display: none; } }
.c04-tile[data-why="1"] .c04-why > span { -webkit-line-clamp: 1 !important; } .c04-tile[data-why="1"] .c04-why .l, .c04-tile[data-why="1"] .c04-why .s { display: none; } .c04-tile[data-why="1"] .c04-why .x { display: inline; }   /* the one-line note uses its shortest form, so it is never cut with an ellipsis */ .c04-tile[data-why="0"] .c04-why { display: none; }
@container c04t (max-height: 169px) { .c04-ifh1 { display: none !important; } } @container c04t (max-height: 259px) { .c04-ifh2 { display: none !important; } } @container c04t (max-height: 399px) { .c04-ifh3 { display: none !important; } } @container c04t (max-height: 299px) { .c04-q.c04-c4 { -webkit-line-clamp: 3; } }
.c04-fl { display: -webkit-box; -webkit-box-orient: vertical; overflow: hidden; -webkit-line-clamp: 9; } .c04-b[data-tight="1"] .c04-fl { -webkit-line-clamp: 4; } .c04-b[data-tight="2"] .c04-fl { -webkit-line-clamp: 2; } .c04-b[data-tight] .c04-fl.c04-fq { -webkit-line-clamp: 4; } .c04-b[data-tight="2"] .c04-fl.c04-fq { -webkit-line-clamp: 3; }
.c04-cq { -webkit-line-clamp: 4; } @container c04t (max-height: 259px) { .c04-cq { -webkit-line-clamp: 3; } } @container c04t (max-height: 209px) { .c04-cq { -webkit-line-clamp: 2; } } @container c04t (max-height: 165px) { .c04-cq { -webkit-line-clamp: 1; } }
@container c04t (max-width: 215px) { .c04-ic { display: none; } .c04-h h2 { font-size: 16px; } }

/* type */
.c04-big { font-size: 28px; font-weight: 800; line-height: 1.05; letter-spacing: -.015em; } .c04-tile[data-tier="xs"] .c04-big { font-size: 20px; }
@container c04t (max-width: 200px) { .c04-big { font-size: 19px !important; } }
.c04-huge { font-size: 46px; font-weight: 800; line-height: 1; letter-spacing: -.025em; }
.c04-sub { font-size: 13.5px; line-height: 1.35; color: var(--rf-muted); } .c04-tile[data-tier="xs"] .c04-sub { font-size: 12.5px; }
.c04-lead { font-size: 17px; line-height: 1.35; font-weight: 700; max-width: 52ch; }
.c04-note { font-size: 13px; line-height: 1.4; color: var(--rf-muted); } .c04-note b { color: var(--rf-fg); font-weight: 800; }
.c04-clamp { display: -webkit-box; -webkit-box-orient: vertical; overflow: hidden; } .c04-c2 { -webkit-line-clamp: 2; } .c04-c3 { -webkit-line-clamp: 3; } .c04-c4 { -webkit-line-clamp: 4; }
.c04-scroll h3 { font-size: 15px; font-weight: 800; margin: 8px 0 -2px; letter-spacing: -.005em; } .c04-scroll h3:first-child { margin-top: 0; }
.c04-split.c04-base { align-items: baseline; } .c04-grow { flex: 1 1 220px; min-width: 0; }
.c04-split { display: flex; flex-wrap: wrap; align-items: flex-end; justify-content: space-between; gap: 6px 16px; } .c04-split > div:first-child { min-width: 0; }
.c04-clk2 { display: grid; line-height: 1.1; } .c04-clk2 b { font-size: 24px; font-weight: 800; font-variant-numeric: tabular-nums; } .c04-clk2 small { font-size: 12px; color: var(--rf-muted); }
.c04-tile[data-tier="xs"] .c04-clk2, .c04-tile[data-tier="sm"] .c04-clk2 { display: flex; align-items: baseline; gap: 8px; } .c04-tile[data-tier="xs"] .c04-clk2 b { font-size: 17px; } .c04-tile[data-tier="sm"] .c04-clk2 b { font-size: 20px; }
.c04-btn { align-self: flex-start; display: inline-flex; align-items: center; gap: 6px; padding: 6px 13px 6px 15px; border-radius: 999px; font-size: 13px; font-weight: 800; background: rgba(255, 255, 255, .15); transition: background .2s; }
.c04-btn:hover { background: rgba(255, 255, 255, .27); } .c04-tile[data-tier="lg"] .c04-btn { background: rgba(27, 33, 80, .12); } .c04-tile[data-tier="lg"] .c04-btn:hover { background: rgba(27, 33, 80, .22); }
.c04-btn.pri { background: var(--rf-accent); color: var(--rf-on-accent); } .c04-btn.pri:hover { filter: brightness(1.08); background: var(--rf-accent); } .c04-btn.on { background: var(--rf-accent); color: var(--rf-on-accent); }
.c04-tag { align-self: flex-start; display: inline-flex; align-items: center; gap: 5px; padding: 2px 11px; border-radius: 999px; font-size: 12px; font-weight: 800; background: var(--c04-later-bg); color: var(--c04-later-fg); }
.c04-tag.now { background: var(--c04-now-bg); color: var(--c04-now-fg); } .c04-tag.soon { background: var(--c04-soon-bg); color: var(--c04-soon-fg); } .c04-tag.done { background: var(--c04-done-bg); color: var(--c04-done-fg); }

/* run */
.c04-pips { display: flex; gap: 4px; } .c04-pips i { flex: 1; height: 9px; border-radius: 5px; background: color-mix(in srgb, currentColor 22%, transparent); }
.c04-pips i.s-done { background: var(--rf-ok); } .c04-pips i.s-current { background: var(--rf-live); } .c04-pips i.s-stopped { background: var(--rf-bad); }
.c04-hero { display: flex; justify-content: space-between; align-items: flex-start; gap: 16px; } .c04-hero .c04-clk2 b { font-size: 36px; letter-spacing: -.01em; }
.c04-cols { display: grid; grid-template-columns: 1fr; gap: 14px 30px; } .c04-cols > section { min-width: 0; display: flex; flex-direction: column; gap: 9px; }
@container c04t (min-width: 760px) { .c04-cols { grid-template-columns: minmax(0, 1.05fr) minmax(0, 1fr); } }
.c04-steps { display: grid; gap: 0; position: relative; } .c04-steps li { position: relative; display: grid; grid-template-columns: 30px 1fr; gap: 12px; padding: 0 0 5px; }
.c04-steps li::before { content: ""; position: absolute; left: 14px; top: 28px; bottom: -2px; width: 2px; background: color-mix(in srgb, currentColor 20%, transparent); } .c04-steps li:last-child { padding-bottom: 0; } .c04-steps li:last-child::before { display: none; }
.c04-sn { width: 30px; height: 30px; border-radius: 50%; display: grid; place-items: center; font-weight: 800; font-size: 13px; border: 2px solid color-mix(in srgb, currentColor 28%, transparent); background: var(--rf-surface); }
.c04-steps .s-done .c04-sn { background: var(--rf-ok); border-color: var(--rf-ok); color: #fff; } .c04-steps .s-current .c04-sn { background: var(--rf-live); border-color: var(--rf-live); color: #fff; box-shadow: 0 0 0 4px color-mix(in srgb, var(--rf-live) 28%, transparent); }
.c04-steps .s-stopped .c04-sn { background: var(--rf-bad); border-color: var(--rf-bad); color: #fff; }
.c04-steps li > div { min-width: 0; padding-top: 2px; } .c04-steps b { display: block; font-size: 14px; font-weight: 800; line-height: 1.25; } .c04-steps li div span { display: block; font-size: 12.5px; color: var(--rf-muted); line-height: 1.3; }
.c04-steps .s-pending b, .c04-steps .s-notreached b { color: var(--rf-muted); font-weight: 700; }
.c04-stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(110px, 1fr)); gap: 8px; } .c04-stats > div { background: var(--rf-surface); border-radius: 16px; padding: 8px 14px; display: grid; } .c04-stats b { font-size: 20px; font-weight: 800; font-variant-numeric: tabular-nums; } .c04-stats small { font-size: 12.5px; color: var(--rf-muted); }
.c04-nalist { display: grid; gap: 4px; } .c04-nalist li { display: flex; flex-wrap: wrap; align-items: baseline; gap: 2px 9px; font-size: 13px; line-height: 1.35; } .c04-nalist li b { font-weight: 800; } .c04-nalist li span:last-child { color: var(--rf-muted); font-size: 12.5px; }
.c04-metrics { display: grid; gap: 0; } .c04-metrics .rf-metric { padding: 5px 0; border-bottom: 1px dashed var(--rf-line); } .c04-metrics .rf-metric-l { font-size: 13px; }
.c04-older { border: 2px dashed var(--rf-line); border-radius: 18px; padding: 11px 14px; display: grid; gap: 4px; font-size: 13px; } .c04-older b { font-size: 14px; } .c04-older p { color: var(--rf-muted); line-height: 1.35; }

/* evidence */
.c04-gauge { display: grid; gap: 5px; } .c04-gauge li { display: flex; align-items: baseline; gap: 9px; font-size: 13.5px; line-height: 1.35; } .c04-gauge li > div { min-width: 0; }
.c04-gauge i { width: 11px; height: 11px; border-radius: 50%; background: color-mix(in srgb, currentColor 30%, transparent); align-self: flex-start; margin-top: 4px; flex: none; }
.c04-gauge li.t-ok i { background: var(--rf-ok); } .c04-gauge li.t-warn i { background: var(--rf-warn); } .c04-gauge li.t-bad i { background: var(--rf-bad); }
.c04-gauge span { color: var(--rf-muted); font-size: 13px; } .c04-gauge b { font-weight: 800; }
.c04-evmd { display: grid; gap: 8px; } .c04-evop, .c04-evba { min-width: 0; } .c04-evh { display: grid; gap: 6px; }
@container c04t (min-width: 640px) {
  .c04-evmd { grid-template-columns: minmax(0, 1fr) minmax(0, 1.3fr); grid-template-areas: "h ba" "op ba" "g g"; gap: 8px 22px; align-items: start; }
  .c04-evh { grid-area: h; } .c04-evba { grid-area: ba; } .c04-evop { grid-area: op; } .c04-evg { grid-area: g; } .c04-evh .c04-sub { display: none; }
  .c04-evg .c04-gauge { grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 4px 18px; }
}

.c04-ba { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; } .c04-ba > div { border-radius: 16px; padding: 8px 12px; display: grid; gap: 1px; background: rgba(255, 255, 255, .09); min-width: 0; }
.c04-ba small { font-size: 12px; color: var(--rf-muted); } .c04-ba .c04-bacap { grid-column: 1 / -1; font-size: 12.5px; font-weight: 800; color: var(--rf-fg); margin-bottom: -2px; } .c04-ba b { font-size: 13.5px; font-weight: 800; line-height: 1.25; } .c04-ba .bad { box-shadow: inset 0 0 0 2px color-mix(in srgb, var(--rf-bad) 60%, transparent); } .c04-ba .good { box-shadow: inset 0 0 0 2px color-mix(in srgb, var(--rf-ok) 60%, transparent); } .c04-ba .na { border: 2px dashed var(--rf-line); background: transparent; }
.c04-tile[data-tier="lg"] .c04-ba > div { background: var(--rf-surface); padding: 12px 14px; } .c04-ba p { font-size: 13px; line-height: 1.4; }
@container c04t (max-width: 319px) { .c04-tile[data-tier="md"] .c04-ba { grid-template-columns: 1fr; } }
.c04-tabs { flex: none; display: flex; gap: 6px; flex-wrap: wrap; } .c04-tab { padding: 6px 15px; border-radius: 999px; font-weight: 800; font-size: 13.5px; background: rgba(27, 33, 80, .1); } .c04-tab:hover { background: rgba(27, 33, 80, .2); }
.c04-tab[aria-selected="true"] { background: var(--c04-ink); color: var(--c04-sand); }
.c04-verdict { font-size: 17px; font-weight: 800; line-height: 1.3; padding-left: 14px; border-left: 5px solid var(--rf-line); } .c04-verdict.t-ok { border-color: var(--rf-ok); } .c04-verdict.t-stop { border-color: var(--rf-bad); } .c04-verdict.t-live { border-color: var(--rf-live); }
.c04-pair { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; } .c04-pair > div { background: var(--rf-surface); border-radius: 16px; padding: 10px 14px; display: grid; gap: 2px; align-content: start; } .c04-pair small { font-size: 12.5px; color: var(--rf-muted); } .c04-pair b { font-size: 19px; font-weight: 800; } .c04-pair span { font-size: 12.5px; color: var(--rf-muted); line-height: 1.3; }
.c04-pair .c04-na-b { font-size: 17px; color: var(--rf-muted); }
.c04-chips { display: flex; flex-wrap: wrap; gap: 6px; } .c04-fchip { display: inline-flex; align-items: center; gap: 6px; padding: 3px 11px 3px 4px; border-radius: 999px; background: rgba(27, 33, 80, .09); font-size: 12.5px; font-weight: 700; } .c04-fchip[aria-pressed="true"] { background: var(--c04-ink); color: var(--c04-sand); }
.c04-fchip .rf-skill-mono { width: 22px; height: 22px; }
.c04-tile[data-tier="lg"] .rf-diff { border-radius: 14px; } .c04-tile[data-tier="lg"] .rf-test { border-color: var(--rf-line); }

/* decisions */
.c04-q { font-size: 19px; font-weight: 800; line-height: 1.3; letter-spacing: -.005em; } .c04-tile[data-tier="md"] .c04-q { font-size: 16px; } .c04-tile[data-tier="lg"] .c04-q { font-size: 22px; max-width: 46ch; }
.c04-q .c04-tag { vertical-align: .18em; margin-right: 10px; }
.c04-opts { display: grid; gap: 4px; } .c04-opt { display: grid; gap: 1px; text-align: left; padding: 5px 12px; border-radius: 14px; font-weight: 800; font-size: 13.5px; line-height: 1.25; background: rgba(255, 255, 255, .12); transition: background .2s; }
.c04-ol { display: flex; flex-wrap: wrap; align-items: baseline; gap: 0 8px; } .c04-oh { font-size: 12.5px; font-weight: 600; line-height: 1.25; opacity: .88; }
.c04-opt:hover { background: rgba(255, 255, 255, .24); } .c04-opt em { font-style: normal; font-weight: 600; font-size: 12px; color: var(--rf-accent); } .c04-opt.on { background: var(--rf-accent); color: var(--rf-on-accent); } .c04-opt.on em { color: inherit; }
.c04-wide { display: none; } @container c04t (min-width: 380px) { .c04-wide { display: block; } }
.c04-tall { display: none; } @container c04t (min-height: 275px) or (min-width: 430px) { .c04-tall { display: grid; } .c04-short { display: none; } }
@container c04t (min-width: 430px) { .c04-opts.c04-tall { grid-template-columns: repeat(3, minmax(0, 1fr)); align-items: start; } }
.c04-opts.c04-force { display: grid; }
@container c04t (max-height: 300px) and (min-width: 250px) { .c04-opts.c04-tall { grid-template-columns: repeat(3, minmax(0, 1fr)); align-items: stretch; } .c04-opt { padding: 6px 9px; } .c04-opt .c04-oh { display: none; } }
.c04-tile[data-tier="lg"] .rf-checklist li { font-size: 13.5px; }
/* Large decisions: ONE column holds the question, the reason and the options together, so the choice sits right under what it answers and nothing floats apart.
   The checklist and the older questions sit beside it (wide tile) or under it (narrow tile) and scroll. */
.c04-dcols { flex: 1; min-height: 0; display: flex; flex-direction: column; gap: 12px; }
.c04-dl { flex: none; min-width: 0; display: flex; flex-direction: column; gap: 10px; } .c04-dr { flex: 1; min-height: 0; display: flex; flex-direction: column; gap: 6px; }
.c04-dwhy { font-size: 14px; line-height: 1.4; } .c04-dcols .rf-checklist { margin: 0; gap: 6px; align-content: start; } .c04-dcols .rf-answered { margin: 0; font-size: 14px; line-height: 1.4; color: var(--rf-fg); } .c04-dcols .rf-answered b { font-weight: 800; }
.c04-answers { flex: none; padding-top: 8px; } .c04-answers .rf-options { margin-top: 0; gap: 8px; }
.c04-tile[data-tier="lg"] .rf-opt { position: relative; align-content: start; gap: 3px; border-radius: 16px; padding: 12px 13px 10px; border-width: 1.5px; }
.c04-tile[data-tier="lg"] .rf-opt-l { font-weight: 800; font-size: 14.5px; line-height: 1.25; } .c04-tile[data-tier="lg"] .rf-opt-h { font-size: 12.5px; line-height: 1.35; }
.c04-tile[data-tier="lg"] .rf-opt-l em { position: absolute; top: -9px; right: 10px; margin: 0; padding: 0 9px; border-radius: 999px; background: var(--rf-accent); color: var(--rf-on-accent); font-size: 12px; font-weight: 800; line-height: 17px; }
.c04-tile[data-tier="lg"] .rf-opt.is-chosen .rf-opt-l em { background: var(--rf-on-accent); color: var(--rf-accent); }
@container c04t (min-width: 400px) { .c04-answers .rf-options { grid-template-columns: repeat(3, minmax(0, 1fr)); } }
@container c04t (max-width: 459px) { .c04-tile[data-tier="lg"] .c04-q { font-size: 20px; } .c04-tile[data-tier="lg"] .rf-opt { padding: 11px 10px 9px; } }
@container c04t (min-width: 640px) { .c04-dcols { display: grid; grid-template-columns: minmax(0, 1.5fr) minmax(0, 1fr); grid-template-rows: minmax(0, 1fr); gap: 0 26px; } .c04-dl { min-height: 0; }
  .c04-answers { flex: 1 1 auto; min-height: 0; display: flex; flex-direction: column; } .c04-answers .rf-options { align-content: start; } }
@container c04t (min-width: 640px) and (max-width: 811px) { .c04-tile[data-tier="lg"] .c04-q { font-size: 20px; } }
@container c04t (min-width: 760px) { .c04-dwhy { font-size: 14.5px; } .c04-tile[data-tier="lg"] .rf-opt { padding: 15px 15px 13px; gap: 4px; } .c04-tile[data-tier="lg"] .rf-opt-l { font-size: 15.5px; } .c04-tile[data-tier="lg"] .rf-opt-h { font-size: 13px; } }
/* a medium-wide tile (two pinned tiles side by side): three columns would squeeze each option into a sliver, so they stack */
@container c04t (min-width: 640px) and (max-width: 899px) and (min-height: 500px) { .c04-answers .rf-options { grid-template-columns: 1fr; grid-auto-rows: 1fr; align-content: stretch; flex: 1 1 auto; min-height: 0; max-height: 330px; gap: 12px; } .c04-tile[data-tier="lg"] .rf-opt { padding: 12px 18px 10px; align-content: center; } .c04-tile[data-tier="lg"] .rf-opt-l { font-size: 17px; } .c04-tile[data-tier="lg"] .rf-opt-h { font-size: 13.5px; } }
/* a tall (pinned) Decisions tile: the type steps up and the three options stack as equal bands that share the height left under the question, so the choice fills the tile instead of leaving it empty below */
@container c04t (min-width: 640px) and (min-height: 600px) {
  .c04-dcols { gap: 0 32px; } .c04-dl { gap: 14px; }
  .c04-answers { padding-top: 4px; } .c04-answers .rf-options { grid-template-columns: 1fr; grid-auto-rows: 1fr; align-content: stretch; flex: 1 1 auto; min-height: 0; max-height: 450px; gap: 14px; }
  .c04-tile[data-tier="lg"] .rf-opt { padding: 14px 22px 12px; align-content: center; gap: 4px; } .c04-tile[data-tier="lg"] .rf-opt-l { font-size: 20px; } .c04-tile[data-tier="lg"] .rf-opt-h { font-size: 15px; }
  .c04-tile[data-tier="lg"] .c04-q { font-size: 28px; } .c04-dwhy { font-size: 15.5px; }
  .c04-dr .c04-scroll { gap: 14px; } .c04-qrow { padding: 14px 18px; gap: 6px; } .c04-qrow b { font-size: 16px; } .c04-qrow .c04-sub { font-size: 14.5px; } .c04-qbtn { padding: 6px 14px; font-size: 13px; } .c04-dcols .rf-checklist { gap: 9px; } .c04-tile[data-tier="lg"] .rf-checklist li { font-size: 14.5px; }
}
@container c04t (max-height: 440px) { .c04-tile[data-tier="lg"] .c04-b { margin-top: 6px; } .c04-tile[data-tier="lg"] .c04-why { margin-top: 6px; padding-top: 6px; } }
/* a tile that is both narrow and short has no room for a second region: the question, the reason and the options stay, and a button grows the tile for the rest */
.c04-dlink { display: none; font-weight: 800; text-decoration: underline; text-underline-offset: 3px; text-decoration-thickness: 1.5px; }
@container c04t (max-width: 639px) and (max-height: 470px) { .c04-dr { display: none; } .c04-dlink { display: inline; } .c04-dcols, .c04-dl { gap: 8px; } .c04-answers { padding-top: 6px; } .c04-tile[data-tier="lg"] .rf-opt { padding: 11px 12px 9px; } .c04-tile[data-tier="lg"] .c04-q { font-size: 19px; }
  .c04-answers .rf-opt-h { display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 3; overflow: hidden; } }
.c04-done { display: grid; gap: 4px; font-size: 13px; line-height: 1.4; color: var(--rf-muted); }
.c04-qrow { display: grid; gap: 4px; padding: 10px 14px; border-radius: 16px; background: var(--rf-wash); } .c04-qrow b { font-size: 14px; line-height: 1.3; } .c04-qrow .c04-row { display: flex; flex-wrap: wrap; gap: 6px; }
.c04-qbtn { padding: 4px 12px; border-radius: 999px; background: rgba(27, 33, 80, .12); font-weight: 800; font-size: 12.5px; } .c04-qbtn:hover { background: rgba(27, 33, 80, .24); }

/* project, model, skills, chat */
.c04-facts { display: grid; gap: 3px; font-size: 13px; line-height: 1.35; } .c04-facts b { font-weight: 800; } .c04-facts code { font-size: 12.5px; }
.c04-list { display: grid; gap: 5px; padding-left: 0; } .c04-list li { position: relative; padding-left: 20px; font-size: 14px; line-height: 1.4; } .c04-list li::before { content: ""; position: absolute; left: 3px; top: .5em; width: 8px; height: 8px; border-radius: 50%; background: var(--rf-accent); }
.c04-note-row { display: grid; gap: 2px; padding: 8px 12px; border-radius: 14px; background: var(--rf-wash); font-size: 13.5px; line-height: 1.35; } .c04-note-row small { color: var(--rf-muted); font-size: 12.5px; }
.c04-kind { display: inline-block; font-size: 12px; font-weight: 800; padding: 0 9px; border-radius: 999px; margin-right: 6px; background: var(--rf-wash2); } .c04-kind.fact { background: #cfe9d6; color: #14502f; } .c04-kind.hypothesis { background: #f6dca0; color: #5e4300; } .c04-kind.rejected { background: #f3cfc4; color: #7a2218; }
.c04-frow { display: flex; gap: 10px; align-items: baseline; font-size: 13px; padding: 3px 0; border-bottom: 1px dashed var(--rf-line); } .c04-frow code { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; } .c04-frow span { color: var(--rf-muted); flex: none; }
.c04-monos { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; } .c04-monos .rf-skill-mono { width: 30px; height: 30px; font-size: 12.5px; transition: transform .15s; } .c04-monos .rf-skill:hover .rf-skill-mono { transform: scale(1.12); }
.c04-tile[data-tier="xs"] .c04-monos { gap: 4px; } .c04-tile[data-tier="xs"] .c04-monos .rf-skill-mono { width: 26px; height: 26px; font-size: 12px; min-width: 26px; }
.c04-monos .rf-skill-mono { min-width: 30px; }
@container c04t (max-width: 180px) { .c04-monos { flex-wrap: nowrap; gap: 3px; } .c04-tile[data-tier] .c04-monos .rf-skill-mono { width: 24px; height: 24px; min-width: 24px; font-size: 12px; } .c04-monos .rf-skill { flex: none; } } .c04-sep { width: 1px; height: 20px; background: color-mix(in srgb, currentColor 30%, transparent); margin: 0 3px; }
.c04-srow { display: grid; grid-template-columns: 34px 1fr auto; gap: 12px; align-items: start; padding: 10px 0; border-bottom: 1.5px dashed var(--rf-line); } .c04-srow p { font-size: 13px; line-height: 1.4; color: var(--rf-muted); margin-top: 2px; }
.c04-slink { font-weight: 800; font-size: 14.5px; text-decoration: underline; text-underline-offset: 3px; text-decoration-thickness: 1.5px; } .c04-srow .rf-skill-mono { width: 34px; height: 34px; }
.c04-srow .rf-skill-mono.off { background: transparent; color: var(--rf-muted); box-shadow: inset 0 0 0 2px var(--rf-line); }
.c04-mrow { display: grid; grid-template-columns: 1fr auto; gap: 4px 14px; padding: 12px 14px; border-radius: 18px; background: var(--rf-wash); } .c04-mrow p { font-size: 13px; color: var(--rf-muted); line-height: 1.35; } .c04-mrow.next { box-shadow: inset 0 0 0 2.5px var(--rf-accent); } .c04-mrow b { font-size: 16px; font-weight: 800; }
.c04-mrow em { font-style: normal; font-size: 12px; font-weight: 800; padding: 1px 9px; border-radius: 999px; background: var(--c04-ink); color: var(--c04-sand); margin-left: 6px; } .c04-mrow .rf-bars i { background: var(--rf-line); } .c04-mrow .rf-bars i.on { background: var(--rf-accent); }
.c04-picks { display: flex; flex-wrap: wrap; gap: 6px; }
.c04-chat { flex: 1; min-height: 0; display: flex; flex-direction: column; gap: 10px; } .c04-chat .c04-scroll { margin-right: -8px; padding-right: 8px; }
.c04-tile .rf-chatform input { border-radius: 999px; padding: 8px 14px; } .c04-tile .rf-sendbtn { border-radius: 50%; width: 36px; } .c04-tile .rf-msg p { border-radius: 16px; }
.c04-tile:not([data-tier="lg"]) .rf-chatform input { background: rgba(255, 255, 255, .12); border-color: transparent; }
.c04-preview { display: grid; gap: 2px; font-size: 13px; line-height: 1.35; color: var(--rf-muted); } .c04-preview b { color: var(--rf-fg); }

/* footer */
.c04-foot { position: absolute; left: 0; right: 0; bottom: 0; height: 30px; padding: 0 22px 4px; display: flex; align-items: center; gap: 18px; font-size: 12.5px; color: var(--rf-muted); }
.c04-tide { flex: 1; min-width: 0; display: flex; align-items: center; gap: 8px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; } .c04-tide svg { flex: none; color: #7fe0c9; }
.c04-keys { flex: none; display: flex; align-items: center; gap: 6px; } .c04-keys kbd { font: 800 12px/1 var(--rf-font); display: inline-grid; place-items: center; min-width: 20px; height: 20px; padding: 0 6px; border-radius: 7px; background: rgba(255, 255, 255, .14); color: var(--rf-fg); }
.c04-keys kbd + span { margin-right: 6px; } .c04-note-demo { flex: none; } .c04-ks { display: none; }
.c04-fna { flex: none; display: inline-flex; align-items: center; gap: 7px; cursor: help; } .c04-fna .rf-na { color: var(--rf-fg); border-color: var(--rf-muted); } .c04-fna .c04-fnr { display: inline; }
.c04-nal { display: flex; gap: 8px; align-items: baseline; font-size: 12.5px; line-height: 1.35; color: var(--rf-muted); } .c04-nal .rf-na { flex: none; }

@container rf (max-width: 1250px) {
  .c04-top { gap: 9px; padding: 0 14px 2px; } .c04-brand small, .c04-auto small, .c04-logo { display: none; } .c04-auto { padding-right: 12px; } .c04-brand b { font-size: 15px; } .c04-clk b { font-size: 21px; }
  .c04-need { flex-basis: 360px; }  .c04-note-demo { display: none; } .c04-huge { font-size: 38px; }
  .c04-kl, .c04-fna .c04-fnr { display: none; } .c04-ks { display: inline; } .c04-foot { gap: 14px; }
  .c04-top .rf-model { padding: 6px 12px; } .c04-top .rf-status { padding: 6px 12px 6px 10px; }
}
`,
  mount: function (root, ctx) {
    var esc = ctx.esc, ui = ctx.ui, icon = ctx.icon;
    var ORDER = ['run', 'evidence', 'decisions', 'project', 'skills', 'model', 'chat'];
    var META = {
      run: { label: 'Active run', ic: 'play' }, evidence: { label: 'Evidence', ic: 'evidence' }, decisions: { label: 'Decisions', ic: 'decision' }, project: { label: 'Project', ic: 'project' },
      skills: { label: 'Skills', ic: 'skill' }, model: { label: 'Model', ic: 'model' }, chat: { label: 'Chat', ic: 'chat' }
    };
    var PAD = 14, GAP = 12, TOP = 76, FOOT = 36, HERO_W = 16;
    var WAVE = '<svg class="c04-wv" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><path d="M2 9c2.5-3 5-3 7.5 0s5 3 7.5 0 3-2 5-1M2 16c2.5-3 5-3 7.5 0s5 3 7.5 0 3-2 5-1"/></svg>';
    var MORE = '<div class="c04-cue"><button type="button" class="c04-more" data-c04-more tabindex="-1"><span class="c04-dn">More below' + icon('chevron-down', 13) + '</span><span class="c04-up">Back to top' + icon('chevron-up', 13) + '</span></button></div>';   // its own row under a scroll area, reserved only while the area overflows
    /* keeps "step 5" and "run #42" in one piece, and the last two words of a label together, so a wrapped label never strands a number or one word on its own line */
    function nb(t) { return String(t).replace(/\b([Ss]tep|[Rr]un) (#?\d+)/g, '$1\u00a0$2').replace(/ (\S+)$/, '\u00a0$1'); }
    var pins = [];            // module ids the user has pinned, oldest first
    var evTab = 'checks';     // evidence tab
    var skillFocus = '';      // skill whose hunks stay lit in the diff
    var rects = {};
    var tiles = {};

    var long = 'M0 13q40 -12 80 0' + new Array(41).join('t80 0');
    function waveSvg() { return '<svg width="3240" height="26" viewBox="0 0 3240 26" fill="none" stroke="currentColor" stroke-width="2.2" aria-hidden="true"><path d="' + long + '"/></svg>'; }
    root.classList.add('c04-boot');
    root.innerHTML = '<div class="c04-wave">' + waveSvg() + waveSvg() + '</div><header class="c04-top"></header><main class="c04-stage"></main><footer class="c04-foot"></footer>';
    var top = root.querySelector('.c04-top'), stage = root.querySelector('.c04-stage'), foot = root.querySelector('.c04-foot');
    ORDER.forEach(function (id, i) {
      var m = META[id], el = ctx.doc.createElement('section');
      el.className = 'c04-tile'; el.setAttribute('data-mod', id); el.setAttribute('aria-label', m.label);
      el.innerHTML = '<div class="c04-h"><span class="c04-ic">' + icon(m.ic, 18) + '</span><h2 title="' + m.label + '">' + m.label + '</h2><span class="c04-badge" title="Pinned">' + icon('lock', 12) + '<span class="t">Pinned</span></span><button type="button" class="c04-pin" data-c04-pin="' + id + '" aria-label="Pin ' + m.label + ' as the hero tile"></button></div><div class="c04-b"></div><p class="c04-why"></p>';
      stage.appendChild(el);
      tiles[id] = { el: el, b: el.querySelector('.c04-b'), why: el.querySelector('.c04-why'), pin: el.querySelector('.c04-pin'), nk: '', tier: '', pinned: null, whyHtml: '', scrollKey: '', n: i + 1 };
    });

    /* ---------- layout: a binary split of the stage by weight, in a fixed order so tiles keep their neighbours ---------- */
    function weights(v) {
      var sc = v.scenario, ans = !!v.decision.answered;
      if (sc === 'running') return { run: 11.6, evidence: 5.2, decisions: ans ? 2.4 : 3.3, project: 2, skills: 2.2, model: 1.5, chat: 1 };
      if (sc === 'interrupted') return ans ? { run: 10.5, evidence: 2.6, decisions: 3.1, project: 2, skills: 2.2, model: 1.5, chat: 1 } : { run: 7.8, evidence: 3, decisions: 8.2, project: 2, skills: 2.2, model: 1.3, chat: .8 };
      return ans ? { run: 2.6, evidence: 10.4, decisions: 3.1, project: 1.7, skills: 1.9, model: 1.3, chat: .9 } : { run: 2.6, evidence: 8.4, decisions: 8.6, project: 1.7, skills: 1.9, model: 1.3, chat: .9 };
    }
    function effective(v) {
      var w = weights(v), out = {}, total = 0, any = pins.length > 0;
      ORDER.forEach(function (id) { out[id] = pins.indexOf(id) >= 0 ? HERO_W : w[id] * (any ? 0.5 : 1); total += out[id]; });
      ORDER.forEach(function (id) { out[id] = Math.max(out[id], total * 0.06); });
      return out;
    }
    /* Every binary split of the tile sequence is tried in both directions and the arrangement with the least awkward tile wins (a tile that is too
       long, or too narrow to hold its title, scores badly). Areas always follow the weights exactly; only the shapes are searched. */
    function badness(w, h) { var a = Math.max(w / h, h / w); return a + Math.max(0, (186 - w) / 9) + Math.max(0, (128 - h) / 9); }
    function best(items, x, y, w, h) {
      if (items.length === 1) { var bd = badness(w, h); return { r: [[items[0].id, x, y, w, h]], worst: bd, sum: bd * bd, score: bd * 9 + bd * bd }; }
      var total = 0, acc = 0, k, res = null;
      items.forEach(function (it) { total += it.w; });
      for (k = 1; k < items.length; k++) {
        acc += items[k - 1].w;
        var f = acc / total, a = items.slice(0, k), b = items.slice(k);
        for (var d = 0; d < 2; d++) {
          var vert = d === 0, r1 = vert ? best(a, x, y, w * f, h) : best(a, x, y, w, h * f);
          if (res && r1.worst * 9 > res.score) continue;
          var r2 = vert ? best(b, x + w * f, y, w * (1 - f), h) : best(b, x, y + h * f, w, h * (1 - f));
          var worst = Math.max(r1.worst, r2.worst), sum = r1.sum + r2.sum + (vert === (w >= h) ? 0 : 2.5) + Math.abs(f - 0.5) * 3, score = worst * 9 + sum;
          if (!res || score < res.score) res = { r: r1.r.concat(r2.r), worst: worst, sum: sum, score: score };
        }
      }
      return res;
    }
    var layKey = '', layVal = null;
    function layout(v) {
      var s = ctx.size(), W = s.w || 1440, H = s.h || 900;
      var w0 = W - 2 * PAD, h0 = H - TOP - FOOT, wts = effective(v);
      var seq = pins.concat(ORDER.filter(function (id) { return pins.indexOf(id) < 0; }));   // a pinned tile takes the first slot, the rest keep their order
      var key = W + 'x' + H + seq.map(function (id) { return id + wts[id].toFixed(2); }).join(',');
      if (key !== layKey) {
        var res = best(seq.map(function (id) { return { id: id, w: wts[id] }; }), PAD - GAP / 2, TOP - GAP / 2, w0 + GAP, h0 + GAP), out = {};
        res.r.forEach(function (q) { out[q[0]] = { x: q[1] + GAP / 2, y: q[2] + GAP / 2, w: q[3] - GAP, h: q[4] - GAP }; });
        ORDER.forEach(function (id) { out[id].f = (out[id].w * out[id].h) / (w0 * h0); });
        layKey = key; layVal = out;
      }
      return layVal;
    }
    function tierOf(r) {
      var m = Math.min(r.w, r.h);
      if (r.f >= 0.25 && m >= 300) return 'lg';
      if ((r.f >= 0.095 && m >= 190 && r.w >= 235) || (r.w >= 200 && r.h >= 260 && r.w * r.h >= 56000)) return 'md';
      if (r.f >= 0.04 && r.h >= 150 && r.w >= 170) return 'sm';
      return 'xs';
    }

    /* ---------- why this size ---------- */
    function why(id, v, pinned) {
      if (pinned) return ['Pinned', 'You hold this tile at hero size whatever the run does. Esc or the shrink button releases it.', 'Esc releases it.'];
      var sc = v.scenario, ans = !!v.decision.answered, acc = v.run.status === 'accepted';
      var small = { project: ['Small', 'The brief has not changed. Grow it to read it.', 'Unchanged.'], skills: ['Small', 'All five applied skills are in place.', 'All 5 in place.'], model: ['Small', 'Changes here apply from the next run.', 'Idle.'], chat: ['Small', 'Closed. Grow it when you want to talk.', 'Closed.'] };
      if (small[id]) return small[id];
      if (pins.length) {   // every unpinned tile has a smaller share of the stage than it has on auto (the pinned tile takes the hero weight, the rest are halved), so say that instead of the run-state reason
        var who = pins.map(function (p) { return META[p].label; }), names = who.length === 1 ? who[0] : who.slice(0, -1).join(', ') + ' and ' + who[who.length - 1];
        return ['Shrank', 'You pinned ' + names + ', so this tile gave up room. Auto layout gives it back.', 'Gave room to ' + (who.length === 1 ? names : 'your pins') + '.', 'Gave room.'];
      }
      if (sc === 'running') {
        if (id === 'run') return ['Grew', 'The run is live and the clock is moving.', 'The run is live.'];
        if (id === 'evidence') return ['Medium', 'Proof is half recorded. It grows once there is more to read.', 'Waiting on checks.'];
        return ans ? ['Shrank', 'You answered. Two older questions can wait.', 'You answered.'] : ['Small', 'One question, not blocking. It grows if that changes.', 'Not blocking.'];
      }
      if (sc === 'interrupted') {
        if (id === 'run') return ['Grew', ans ? '\u201c' + nb(v.decision.answeredOption.label) + '\u201d is simulated. The run itself has not restarted or changed.' : 'It stopped at step 5 and needs a look.', ans ? 'Simulated. Not restarted.' : 'It stopped here.'];
        if (id === 'evidence') return ['Slim', 'Nothing is verified. The checks never finished.', 'Nothing verified.'];
        return ans ? ['Shrank', 'You answered. The older questions can wait.', 'You answered.'] : ['Grew', 'One blocking decision: resume, restart or discard.', 'It blocks the run.'];
      }
      if (id === 'run') return ['Shrank', acc ? 'Accepted (simulated). Nothing left to watch.' : 'All seven steps are done. Nothing left to watch.', 'All steps done.'];
      if (id === 'evidence') return ['Grew', acc ? 'Accepted (simulated). The proof stays open for review.' : 'A candidate is ready. Read the proof and the review caveat.', 'Candidate ready.'];
      return ans ? ['Shrank', 'You answered. The older questions can wait.', 'You answered.'] : ['Grew', 'One blocking decision: accept into main?', 'Needs your yes.'];
    }
    function tideReport(v) {
      if (pins.length) return pins.length + (pins.length === 1 ? ' tile is' : ' tiles are') + ' pinned by you. The others yield around ' + (pins.length === 1 ? 'it' : 'them') + '. Auto layout hands the sizing back to the run.';
      var ans = !!v.decision.answered;
      if (v.scenario === 'running') return ans ? 'The run is live, so Active run keeps the room. Your answer let Decisions shrink.' : 'The run is live, so Active run has the room. Decisions will grow if a question starts to block.';
      if (v.scenario === 'interrupted') return ans ? 'The run stopped and you answered, so Active run takes the room. Evidence has nothing to show yet.' : 'The run stopped, so Active run and Decisions share the room. Evidence has nothing to show yet.';
      return ans ? 'A candidate is ready and you answered, so Evidence takes the room.' : 'A candidate is ready, so Evidence and Decisions share the room. The run has nothing left to watch.';
    }

    /* ---------- small helpers ---------- */
    function pipsHtml(v) { return '<div class="c04-pips" aria-hidden="true">' + v.steps.map(function (s) { return '<i class="s-' + s.state + '"></i>'; }).join('') + '</div>'; }
    function otherPending(v) { return v.decisions.filter(function (d) { return d.pending && !d.primary; }).length; }
    function evRows(v) {
      var e = v.evidence, sc = v.scenario, ok = sc === 'ready';
      return [
        ['Checks', ok ? '52 of 52 pass' : (sc === 'interrupted' ? 'Not run. Never finished.' : 'Not run yet'), ok ? 'ok' : (sc === 'interrupted' ? 'bad' : 'idle')],
        ['Proof of fix', e.proof.statusLabel + (ok ? '' : ': only the “before”'), ok ? 'ok' : 'warn'],
        ['Review by ' + v.models.reviewer.name, e.review.statusLabel, ok ? (e.review.caveat ? 'warn' : 'ok') : 'idle']
      ];
    }
    function btn(label, attrs, cls) { return '<button type="button" class="c04-btn ' + (cls || '') + '" ' + attrs + '>' + label + '</button>'; }

    /* ---------- tile bodies: small = the headline fact, medium = the summary, large = the full view ---------- */
    function numbers(v) {
      var av = v.metrics.filter(function (m) { return m.available && m.key !== 'elapsed'; }), na = v.metrics.filter(function (m) { return !m.available; });
      return '<div class="c04-stats">' + av.map(function (m) { return '<div data-rf="metric" data-key="' + esc(m.key) + '"><b>' + esc(m.value) + '</b><small>' + esc(m.label) + '</small></div>'; }).join('') + '</div>' +
        '<ul class="c04-nalist">' + na.map(function (m) { return '<li data-rf="metric" data-key="' + esc(m.key) + '">' + ui.metricValue(m) + '<b>' + esc(m.label) + '</b><span>' + esc(m.reason) + '</span></li>'; }).join('') + '</ul>';
    }
    function runBody(v, t) {
      var r = v.run, sc = v.scenario, acc = r.status === 'accepted';
      var head = sc === 'interrupted' ? 'Stopped at step ' + r.stepNo : (sc === 'ready' ? (acc ? 'Accepted (simulated)' : 'All 7 steps done') : 'Step ' + r.stepNo + ' of 7');
      var line = sc === 'running' ? 'Writing booking/waitlist.py' : (sc === 'interrupted' ? 'Stopped while the checks were starting' : (acc ? 'Nothing was merged. This is a simulation.' : 'Candidate waits for your decision'));
      var cap = sc === 'running' ? 'elapsed' : (sc === 'interrupted' ? 'stopped at' : 'finished in');
      var clock = '<div class="c04-clk2"><b data-rf="elapsed">' + esc(r.elapsedText) + '</b><small>' + cap + '</small></div>';
      var last = '<p class="c04-note"><b>Last recorded at ' + esc(r.lastRecorded.at) + '.</b> ' + esc(r.lastRecorded.text) + '</p>';
      var last2 = '<p class="c04-note"><b>' + esc(r.lastRecorded.at) + '</b> ' + esc(r.lastRecorded.text) + '</p>';
      var o = v.older;
      if (t === 'xs') return '<div class="c04-big">' + esc(head) + '</div>' + clock + '<div class="c04-wide">' + pipsHtml(v) + '</div>';
      if (t === 'sm') return '<div class="c04-split"><div><div class="c04-big">' + esc(head) + '</div><p class="c04-sub" data-p="1">' + esc(line) + '</p></div>' + clock + '</div><div data-p="2">' + pipsHtml(v) + '</div>';
      if (t === 'md') return '<div class="c04-split"><div><div class="c04-big">' + esc(head) + '</div><p class="c04-sub" data-p="3">' + esc(line) + '</p></div>' + clock + '</div>' + pipsHtml(v) + '<div data-p="2">' + last + '</div>' +
        '<p class="c04-note" data-p="1"><b>Older run ' + esc(o.num) + '.</b> ' + esc(o.title) + ', stopped ' + esc(o.stoppedAgo) + ' at step ' + o.stepNo + '.</p>';
      var lead = sc === 'running' ? 'Writing booking/waitlist.py. ' + v.diff.totals.files + ' of 6 planned files are written so far.' : (sc === 'interrupted' ? 'The checks were starting when the runner ended unexpectedly. ' + r.cause.replace('The runner process ended unexpectedly. ', '') : r.sentence);
      var steps = '<ol class="c04-steps">' + v.steps.map(function (s) {
        return '<li class="s-' + s.state + '"><span class="c04-sn">' + (s.state === 'stopped' ? icon('x', 14) : s.n) + '</span><div><b>' + esc(s.label) + '</b><span>' + esc(s.note) + '</span></div></li>';
      }).join('') + '</ol>';
      return '<div class="c04-scroll"><div class="c04-hero"><div><div class="c04-huge">' + esc(head) + '</div><p class="c04-lead" style="margin-top:8px">' + esc(lead) + '</p></div>' + clock + '</div>' + naLine(v) +
        '<div class="c04-cols"><section><h3>The seven steps</h3>' + steps + '</section><section><h3>Last recorded</h3>' + last2 +
        '<h3>Numbers</h3>' + numbers(v) +
        '<h3>Older run ' + esc(o.num) + '</h3><div class="c04-older"><b>' + esc(o.title) + '</b><p>' + esc(o.statusLabel) + ' ' + esc(o.stoppedAgo) + ' at step ' + o.stepNo + ', ' + esc(o.elapsedText) + ' elapsed, written by ' + esc(o.model.name) + '.</p><p>' + esc(o.cause) + ' Half a change to <code>' + esc(o.diff.path) + '</code> (' + ctx.fmt.signed(o.diff.add, o.diff.del) + ').</p></div></section></div></div>' + MORE;
    }

    function evBody(v, t) {
      var e = v.evidence, sc = v.scenario, rows = evRows(v);
      var head = sc === 'ready' ? '52 of 52 pass' : (sc === 'interrupted' ? 'Unverified' : 'Waiting for checks');
      var sub = sc === 'ready' ? 'Proof shown. Review passed with one caveat.' : (sc === 'interrupted' ? 'The checks never finished and the review has not started.' : 'Proof is half recorded. Checks start at step 5.');
      var gauge = '<ul class="c04-gauge">' + rows.map(function (r) { return '<li class="t-' + r[2] + '"><i></i><div><span>' + esc(r[0]) + '</span> <b>' + esc(r[1]) + '</b></div></li>'; }).join('') + '</ul>';
      var open = btn('Open evidence' + icon('chevron-right', 14), 'data-c04-grow="evidence"');
      if (t === 'xs') return '<div class="c04-big">' + esc(head) + '</div><p class="c04-sub c04-fl" data-p="1">' + esc(sub) + '</p><div data-p="3">' + open + '</div>';
      if (t === 'sm') return '<div class="c04-split c04-base"><div class="c04-big">' + esc(head) + '</div><p class="c04-sub c04-fl c04-grow" data-p="2">' + esc(sub) + '</p></div><div data-p="3">' + open + '</div>';
      if (t === 'md') {
        var ba = '<div class="c04-ba"><small class="c04-bacap">What a traveler sees</small><div class="bad"><small>On main</small><b>' + esc(e.behavior.before.headline) + '</b></div>' + (e.behavior.after ? '<div class="good"><small>On the candidate</small><b>' + esc(e.behavior.after.headline) + '</b></div>' : '<div class="na"><small>On the candidate</small><b>Not recorded</b></div>') + '</div>';
        return '<div class="c04-evmd"><div class="c04-evh"><div class="c04-big">' + esc(head) + '</div><p class="c04-sub">' + esc(sub) + '</p></div><div class="c04-evg" data-p="2">' + gauge + '</div><div class="c04-evop" data-p="3">' + open + '</div><div class="c04-evba" data-p="1">' + ba + '</div></div>';
      }
      var tabs = [['checks', 'Checks'], ['diff', 'Diff, ' + v.diff.totals.files + ' of 6 files'], ['proof', 'Proof and review']];
      var body = '', cand = e.checks.candidate;
      if (evTab === 'checks') {
        body = '<p class="c04-verdict t-' + e.verdict.tone + '">' + esc(e.verdict.text) + '</p><div class="c04-pair"><div><small>On main</small><b>' + e.checks.base.passed + ' of ' + e.checks.base.total + ' pass</b></div>' +
          '<div><small>On the candidate</small>' + (cand.status === 'pass' ? '<b>' + cand.passed + ' of ' + cand.total + ' pass</b>' : '<b class="c04-na-b">Not run</b><span>' + esc(cand.label) + '</span>') + '</div></div>' + ui.testRows(v) +
          '<p class="c04-note">The 8 checks that matter for this change. The full run is ' + cand.total + ' checks.</p><h3>What a traveler sees</h3><div class="c04-ba"><div class="bad"><small>On main</small><b>' + esc(e.behavior.before.headline) + '</b><p>' + esc(e.behavior.before.lines[0]) + '</p></div>' + (e.behavior.after ? '<div class="good"><small>On the candidate</small><b>' + esc(e.behavior.after.headline) + '</b><p>' + esc(e.behavior.after.lines[1]) + '</p></div>' : '<div class="na"><small>On the candidate</small><b>Not recorded</b><p>' + esc(e.behavior.afterNote) + '</p></div>') + '</div>';
      } else if (evTab === 'diff') {
        body = '<p class="c04-note">' + esc(v.diff.note) + ' Pick a skill to light the hunks it shaped.</p><div class="c04-chips">' + v.skills.filter(function (s) { return s.applied; }).map(function (s) {
          return '<button type="button" class="c04-fchip" data-c04-focus="' + esc(s.id) + '" aria-pressed="' + (skillFocus === s.id) + '"><span class="rf-skill-mono">' + esc(s.mono) + '</span>' + esc(s.name) + '</button>';
        }).join('') + '</div>' + ui.diffAll(v, { why: true, highlight: skillFocus });
      } else {
        var b = e.behavior;
        body = '<h3>What a traveler sees</h3><p class="c04-note">' + esc(b.request) + '</p><div class="c04-ba"><div class="bad"><small>' + esc(b.before.label) + '</small><b>' + esc(b.before.headline) + '</b>' + b.before.lines.map(function (x) { return '<p>' + esc(x) + '</p>'; }).join('') + '</div>' +
          (b.after ? '<div class="good"><small>' + esc(b.after.label) + '</small><b>' + esc(b.after.headline) + '</b>' + b.after.lines.map(function (x) { return '<p>' + esc(x) + '</p>'; }).join('') + '</div>' : '<div class="na"><small>On the candidate</small><b>Not recorded</b><p>' + esc(b.afterNote) + '</p></div>') + '</div>' +
          '<h3>Proof of fix: ' + esc(e.proof.statusLabel) + '</h3><p class="c04-note"><code>' + esc(e.proof.test) + '</code></p><p class="c04-note"><b>On main.</b> ' + esc(e.proof.before.detail) + '</p><p class="c04-note"><b>On the candidate.</b> ' + esc(e.proof.after.detail) + '</p>' +
          '<h3>Independent review by ' + esc(v.models.reviewer.name) + ': ' + esc(e.review.statusLabel) + '</h3><p class="c04-note">' + (e.review.caveat ? esc(e.review.caveat) : 'The review has not started, so there is no verdict yet.') + '</p>' +
          '<h3>Safety and scope</h3><p class="c04-note">' + esc(e.safety.label) + '. ' + esc(e.scope.label) + '.</p>';
      }
      return '<div class="c04-tabs" role="tablist">' + tabs.map(function (x) { return '<button type="button" class="c04-tab" role="tab" data-c04-tab="' + x[0] + '" aria-selected="' + (evTab === x[0]) + '">' + x[1] + '</button>'; }).join('') + '</div>' +
        '<div class="c04-scroll" data-rf="evidence-view">' + body + '</div>' + MORE;
    }

    function decBody(v, t) {
      var d = v.decision, n = otherPending(v), tc = d.answered ? 'done' : d.priority, pinned = pins.indexOf('decisions') >= 0;
      var tag = '<span class="c04-tag ' + tc + '">' + (d.answered ? 'Answered' : (d.blocking ? 'Blocking' : 'Not blocking')) + '</span>';
      var more = '<p class="c04-sub">' + (n ? n + (n === 1 ? ' older question' : ' older questions') + ' also waiting.' : 'Nothing else is waiting.') + '</p>';
      var done = d.answered ? '<div class="c04-done"><span>' + esc(d.answeredOption.consequence) + '</span><button type="button" class="c04-qbtn" style="justify-self:start" data-act="unanswer" data-decision="' + esc(d.id) + '">Undo</button></div>' : '';
      if (t === 'xs') return '<p class="c04-sub c04-clamp c04-c3" style="color:var(--rf-fg);font-weight:700">' + esc(nb(d.question)) + '</p>';
      if (t === 'sm') return tag + '<p class="c04-sub c04-clamp c04-cq" style="color:var(--rf-fg);font-weight:700;font-size:14.5px">' + esc(nb(d.question)) + '</p>' + (d.answered ? '<p class="c04-sub" data-p="1">' + esc(nb(d.answeredOption.label)) + ' chosen.</p>' : '<div data-p="1">' + btn('Answer' + icon('chevron-right', 14), 'data-c04-grow="decisions"') + '</div>');
      if (t === 'md') {
        // each option carries its consequence line; a pinned tile always shows them inline because the "See options" button would have nothing left to grow
        var opts = d.options.map(function (o) {
          return '<button type="button" class="c04-opt' + (d.answered === o.id ? ' on' : '') + '" data-rf="option" data-act="answer" data-decision="' + esc(d.id) + '" data-option="' + esc(o.id) + '" aria-pressed="' + (d.answered === o.id) + '" title="' + esc(o.hint) + '"><span class="c04-ol">' + esc(nb(o.label)) + (o.recommended ? '<em>recommended</em>' : '') + '</span><span class="c04-oh" data-p="2">' + esc(o.hint) + '</span></button>';
        }).join('');
        return tag + '<p class="c04-q c04-fl c04-fq">' + esc(nb(d.question)) + '</p><div class="c04-opts c04-tall' + (pinned ? ' c04-force' : '') + '">' + opts + '</div>' + (pinned ? '' : '<div class="c04-short" data-p="2">' + (d.answered ? '' : btn('See ' + d.options.length + ' options' + icon('chevron-right', 14), 'data-c04-grow="decisions"')) + '</div>') + done + '<div data-p="1">' + more + '</div>';
      }
      var queue = v.decisions.filter(function (x) { return !x.primary; }).map(function (q) {
        return '<div class="c04-qrow"><b>' + esc(nb(q.question)) + '</b><span class="c04-sub">' + esc(q.why) + '</span>' + (q.answered ? '<span class="c04-sub"><b>' + esc(nb(q.answeredOption.label)) + '.</b> ' + esc(q.answeredOption.consequence) + ' <button type="button" class="rf-linkbtn" data-act="unanswer" data-decision="' + esc(q.id) + '">Undo</button></span>'
          : '<div class="c04-row">' + q.options.map(function (o) { return '<button type="button" class="c04-qbtn" data-act="answer" data-decision="' + esc(q.id) + '" data-option="' + esc(o.id) + '" title="' + esc(o.hint) + '">' + esc(o.label) + '</button>'; }).join('') + '</div>') + '</div>';
      }).join('');
      // the options are built here (same hooks and classes as ui.options) so the label can use non-breaking spaces and the answered note can sit with the question
      var optsHtml = '<div class="rf-options" role="group" aria-label="Options">' + d.options.map(function (o) {
        var chosen = d.answered === o.id;
        return '<button type="button" class="rf-opt' + (o.recommended ? ' is-rec' : '') + (chosen ? ' is-chosen' : '') + '" data-rf="option" data-act="answer" data-decision="' + esc(d.id) + '" data-option="' + esc(o.id) + '" aria-pressed="' + chosen + '">' +
          '<span class="rf-opt-l">' + esc(nb(o.label)) + (o.recommended ? '<em>recommended</em>' : '') + '</span><span class="rf-opt-h">' + esc(o.hint) + '</span></button>';
      }).join('') + '</div>';
      var rest = [d.checklist ? 'the checklist' : '', n ? n + (n === 1 ? ' older question' : ' older questions') : ''].filter(Boolean).join(' and ');
      var link = rest && !pinned ? ' <button type="button" class="c04-dlink" data-c04-grow="decisions" title="Grow this tile and pin it as the hero">See ' + rest + '</button>' : '';   // shown only when the tile is too small for the second region
      var ans = d.answered ? '<p class="rf-answered" data-rf="answered"><b>' + esc(nb(d.answeredOption.label)) + '.</b> ' + esc(d.answeredOption.consequence) + ' <button type="button" class="rf-linkbtn" data-act="unanswer" data-decision="' + esc(d.id) + '">Undo</button>' + link + '</p>' : '';
      var whyText = '<b>' + esc(d.due) + '.</b> ' + esc(d.why);
      // left (or top): the question, the reason (or your answer) and the options. Right (or below): the checklist and the older questions, which scroll.
      return '<div class="c04-dcols"><div class="c04-dl"><p class="c04-q">' + tag + esc(nb(d.question)) + '</p>' + (d.answered ? ans : '<p class="c04-note c04-dwhy">' + whyText + link + '</p>') + '<div class="c04-answers">' + optsHtml + '</div></div>' +
        '<div class="c04-dr"><div class="c04-scroll">' + (d.answered ? '<p class="c04-note c04-dwhy">' + whyText + '</p>' : '') + ui.checklist(d) + '<h3>Also waiting</h3>' + queue + '</div>' + MORE + '</div></div>';
    }

    function projBody(v, t) {
      var p = v.project, b = v.brief;
      var base = '<code>' + esc(p.baseBranch + ' ' + p.baseCommit) + '</code>, ' + p.baseChecks + ' checks pass';
      if (t === 'xs') return '<div class="c04-big" style="font-size:18px">' + esc(p.name) + '</div><p class="c04-sub">' + base + '</p>';
      if (t === 'sm') return '<div class="c04-big" style="font-size:22px">' + esc(p.name) + '</div><p class="c04-sub c04-fl" data-p="2">' + esc(b.goal) + '</p><p class="c04-sub" data-p="1">' + base + '</p>';
      if (t === 'md') return '<div class="c04-big" style="font-size:24px">' + esc(p.name) + '</div><p class="c04-sub" data-p="3">' + esc(p.tagline) + '</p><p class="c04-note c04-fl" data-p="2"><b>Asked for.</b> ' + esc(b.request) + '</p><div class="c04-facts" data-p="1"><span><b>Base</b> ' + base + '</span><span><b>This run</b> ' + v.diff.totals.files + ' of 6 files written</span></div>';
      var notes = v.notes.map(function (n) { return '<div class="c04-note-row"><span><span class="c04-kind ' + n.kind + '">' + esc(n.kind) + '</span>' + esc(n.text) + '</span><small>' + esc(n.source) + '</small></div>'; }).join('');
      var files = v.files.filter(function (f) { return f.status; }).map(function (f) { return '<div class="c04-frow"><code>' + esc(f.path) + '</code><span>' + (f.status === 'planned' ? 'planned' : (f.status === 'older' ? 'run #41' : '+' + f.add + ' −' + f.del)) + '</span></div>'; }).join('');
      var li = function (a) { return '<ul class="c04-list">' + a.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul>'; };
      return '<div class="c04-scroll"><p class="c04-lead">' + esc(b.request) + '</p><div class="c04-cols"><section><h3>Goal</h3><p class="c04-note" style="font-size:14px">' + esc(b.goal) + '</p><h3>Constraints</h3>' + li(b.constraints) + '<h3>Done means</h3>' + li(b.done) + '</section>' +
        '<section><h3>Project notes</h3>' + notes + '<h3>Files this run touches</h3>' + files + '<p class="c04-note">Base: ' + base + '. ' + esc(p.checkCommand) + '</p></section></div></div>' + MORE;
    }

    function monoRow(v, which, cls) {
      return v.skills.filter(function (s) { return which === 'applied' ? s.applied : !s.applied; }).map(function (s) {
        return '<button type="button" class="rf-skill sm ' + (s.applied ? 'is-applied' : 'is-available') + (s.queued && !s.applied ? ' is-queued' : '') + '" data-rf="skill" data-act="skill-info" data-skill="' + esc(s.id) + '" aria-label="' + esc(s.name) + '" title="' + esc(s.name) + '"><span class="rf-skill-mono">' + esc(s.mono) + '</span></button>';
      }).join('');
    }
    function skillBody(v, t) {
      var na = v.skills.filter(function (s) { return s.applied; }).length, nv = v.skills.length - na;
      if (t === 'xs') return '<div class="c04-monos">' + monoRow(v, 'applied') + '</div><p class="c04-sub" data-p="1">' + na + ' applied, ' + nv + ' available</p>';
      if (t === 'sm') return '<div class="c04-monos">' + monoRow(v, 'applied') + '</div><div class="c04-monos" data-p="2">' + monoRow(v, 'available') + '</div><p class="c04-sub" data-p="1">' + na + ' applied, ' + nv + ' available</p>';
      if (t === 'md') return '<div class="c04-big" style="font-size:22px" data-p="3">' + na + ' applied</div><div class="c04-monos">' + monoRow(v, 'applied') + '</div><p class="c04-sub" data-p="2">' + nv + ' more available, not applied:</p><div class="c04-monos" data-p="2">' + monoRow(v, 'available') + '</div><p class="c04-sub" data-p="1">Click a monogram for what the skill contributes.</p>';
      var row = function (s) {
        return '<div class="c04-srow"><span class="rf-skill-mono' + (s.applied ? '' : ' off') + '">' + esc(s.mono) + '</span><div><button type="button" class="c04-slink" data-rf="skill" data-act="skill-info" data-skill="' + esc(s.id) + '">' + esc(s.name) + '</button><p>' + esc(s.applied ? s.did : s.contributes) + '</p></div>' +
          '<button type="button" class="c04-qbtn" data-act="skill-queue" data-skill="' + esc(s.id) + '">' + (s.queued ? 'In next run' : 'Add to next run') + '</button></div>';
      };
      return '<div class="c04-scroll"><h3>Applied to run ' + esc(v.run.num) + '</h3>' + v.skills.filter(function (s) { return s.applied; }).map(row).join('') + '<h3>Available</h3>' + v.skills.filter(function (s) { return !s.applied; }).map(row).join('') +
        '<p class="c04-note">Changes here apply from the next run. Run ' + esc(v.run.num) + ' keeps the skills it started with.</p></div>' + MORE;
    }

    function naLine(v, p) {
      var m = v.metrics.filter(function (x) { return !x.available && /^(tokens|cost|coverage)$/.test(x.key); });
      if (!m.length) return '';
      return '<p class="c04-nal"' + (p ? ' data-p="' + p + '"' : '') + ' title="' + esc(m.map(function (x) { return x.label + ': ' + x.reason; }).join(' ')) + '"><span class="rf-na">n/a</span><span>Tokens, cost and coverage are not reported.</span></p>';
    }
    function modelBody(v, t) {
      var m = v.models, next = m.changed ? 'Next run: ' + m.next.name : 'Next run: same model';
      if (t === 'xs') return '<div class="c04-big" style="font-size:19px;white-space:nowrap">' + esc(m.active.name) + '</div><p class="c04-sub">writes. ' + esc(m.reviewer.name) + ' reviews.</p>';
      if (t === 'sm') return '<div class="c04-big" style="font-size:24px">' + esc(m.active.name) + '</div><p class="c04-sub" data-p="3">writes this run. ' + esc(m.reviewer.name) + ' reviews it.</p>' + naLine(v, 2) + '<p class="c04-sub" data-p="1">' + esc(next) + '</p>';
      var picks = m.list.filter(function (x) { return x.roles.indexOf('implement') >= 0; }).map(function (x) {
        return '<button type="button" class="c04-btn' + (x.id === m.next.id ? ' on' : '') + '" data-act="model-pick" data-model="' + esc(x.id) + '" aria-pressed="' + (x.id === m.next.id) + '">' + esc(x.name) + '</button>';
      }).join('');
      if (t === 'md') return '<div class="c04-big" style="font-size:26px">' + esc(m.active.name) + '</div><p class="c04-sub">writes run ' + esc(v.run.num) + '. ' + esc(m.reviewer.name) + ' reviews it, never the same model.</p><p class="c04-sub" data-p="2">Use for the next run:</p><div class="c04-picks" data-p="1">' + picks + '</div>' + naLine(v, 3);
      var bars = function (n) { var o = ''; for (var i = 1; i <= 5; i++) o += '<i class="' + (i <= n ? 'on' : '') + '"></i>'; return '<span class="rf-bars">' + o + '</span>'; };
      return '<div class="c04-scroll"><p class="c04-lead">' + esc(m.note) + '</p>' + m.list.map(function (x) {
        var can = x.roles.indexOf('implement') >= 0;
        return '<div class="c04-mrow' + (x.id === m.next.id ? ' next' : '') + '"><div><b>' + esc(x.name) + '</b>' + (x.id === m.active.id ? '<em>writes #42</em>' : '') + (x.id === m.reviewer.id ? '<em>reviews #42</em>' : '') + '<p>' + esc(x.blurb) + ' ' + esc(x.pace) + '</p><p>Speed ' + bars(x.speed) + ' Depth ' + bars(x.depth) + ' ' + esc(x.context) + '</p></div>' +
          '<button type="button" class="c04-qbtn" style="align-self:start" data-act="model-pick" data-model="' + esc(x.id) + '"' + (can ? '' : ' aria-disabled="true"') + '>' + (x.id === m.next.id ? 'Next run uses this' : (can ? 'Use for next run' : 'Review only')) + '</button></div>';
      }).join('') + '<p class="c04-note">' + esc(m.reviewerRule) + '</p><div class="c04-metrics">' + ui.metrics(v, ['tokens', 'cost', 'coverage']) + '</div></div>' + MORE;
    }

    function chatBody(v, t) {
      var msgs = v.chat.messages, last = msgs[msgs.length - 1], n = msgs.length;
      var prev = '<div class="c04-preview"><b>' + (last.who === 'you' ? 'You' : 'RockFlow') + ' ' + esc(last.at) + '</b><span class="c04-fl">' + esc(last.text) + '</span></div>';
      if (t === 'xs') return '<p class="c04-sub">Closed. ' + n + ' messages.</p>';
      if (t === 'sm') return '<p class="c04-sub">Closed. ' + n + ' messages.</p><div data-p="1">' + prev + '</div>';
      return '<div class="c04-chat"><div class="c04-scroll" data-thread>' + ui.chatThread(v, t === 'md' ? { last: 2 } : null) + '</div>' + ui.chatForm('Ask RockFlow about this run') + '</div>';
    }
    var BODY = { run: runBody, evidence: evBody, decisions: decBody, project: projBody, skills: skillBody, model: modelBody, chat: chatBody };

    /* ---------- rendering ---------- */
    var topKey = '', footKey = '';
    function norm(h) { return h.replace(/(data-rf="elapsed">)[^<]*/g, '$1'); }
    function syncClock(el, text) { var c = el.querySelectorAll('[data-rf="elapsed"]'), i; for (i = 0; i < c.length; i++) if (c[i].textContent !== text) c[i].textContent = text; }
    function fkey(el) {
      var k = [], a = el.attributes, i, t = el.closest ? el.closest('[data-mod]') : null;
      for (i = 0; i < a.length; i++) if (/^data-|^name$/.test(a[i].name)) k.push(a[i].name + '=' + a[i].value);
      return (t ? t.getAttribute('data-mod') : 'top') + '|' + el.tagName + '|' + k.join('&');
    }
    function keepFocus(fn) {
      var ae = root.getRootNode().activeElement, key = ae && root.contains(ae) ? fkey(ae) : null;
      fn();
      if (!key) return;
      var cand = root.querySelectorAll('button, input, a, [tabindex]'), i;
      for (i = 0; i < cand.length; i++) if (fkey(cand[i]) === key) { if (cand[i] !== root.getRootNode().activeElement) { try { cand[i].focus({ preventScroll: true }); } catch (e) { /* ignore */ } } return; }
    }
    /* the options as one short sentence ("Waitlist, offer a refund or ask me at review?"), for the strip when the full question will not fit in two lines */
    function choices(d) {
      if (d.answered) return '';
      var l = d.options.map(function (o, i) { return i ? o.label.charAt(0).toLowerCase() + o.label.slice(1) : o.label; });
      return nb(l.length > 1 ? l.slice(0, -1).join(', ') + ' or ' + l[l.length - 1] + '?' : l[0] + '?');
    }
    function fitNeed() {
      var t = top.querySelector('.c04-need-t'); if (!t) return;
      t.classList.remove('alt');
      if (t.scrollHeight > t.clientHeight + 1) t.classList.add('alt');
    }
    function renderTop(v) {
      var d = v.decision, r = v.run, sc = v.scenario;
      var cls = d.answered ? 'done' : (d.priority === 'now' ? 'now' : 'soon');
      var kind = d.answered ? 'Answered: ' + nb(d.answeredOption.label) : (d.priority === 'now' ? 'Needs you now' : 'Needs you soon');
      var stepHead = sc === 'interrupted' ? 'Stopped at step ' + r.stepNo + ' of 7' : 'Step ' + r.stepNo + ' of 7';
      var cap = sc === 'running' ? 'elapsed' : (sc === 'interrupted' ? 'stopped at' : 'finished in');
      var n = pins.length;
      var h = '<div class="c04-brand"><span class="c04-logo">' + WAVE + '</span><div><b>RockFlow</b><small>' + esc(v.project.name) + '</small></div></div>' + ui.statusChip(v) +
        '<div class="c04-step" data-rf="step"><b>' + esc(stepHead) + '</b><span>' + esc(r.step.short) + '</span></div><div class="c04-clk"><b data-rf="elapsed">' + esc(r.elapsedText) + '</b><small>' + cap + '</small></div>' + ui.modelChip(v) +
        '<button type="button" class="c04-need ' + cls + '" data-rf="decision" data-c04-grow="decisions" title="Grow and pin the Decisions tile"><span class="c04-need-t"><b>' + esc(kind) + '</b><span class="c04-nq">' + esc(nb(d.question)) + '</span><span class="c04-na2">' + esc(choices(d)) + '</span></span>' + icon('chevron-right', 16) + '</button>' +
        '<button type="button" class="c04-auto' + (n ? '' : ' on') + '" role="switch" aria-checked="' + (!n) + '" data-c04-auto title="' + (n ? 'Release every pinned tile and let the run decide the sizes (A)' : 'The layout already follows the run. Grow a tile to pin it.') + '"><span class="c04-sw"><i></i></span><span><b>Auto layout</b><small>' + (n ? n + ' pinned' : 'following the run') + '</small></span></button>';
      var k = norm(h); if (k !== topKey) { top.innerHTML = h; topKey = k; }
      syncClock(top, r.elapsedText); fitNeed();
    }
    function renderFoot(v) {
      var na = v.metrics.filter(function (x) { return !x.available && /^(tokens|cost|coverage)$/.test(x.key); });
      var h = '<span class="c04-tide" title="' + esc(tideReport(v)) + '">' + WAVE + '<span>' + esc(tideReport(v)) + '</span></span>' +
        (na.length ? '<span class="c04-fna" title="' + esc(na.map(function (x) { return x.label + ': ' + x.reason; }).join(' ')) + '"><span class="rf-na">n/a</span><span>Tokens, cost, coverage<span class="c04-fnr"> not reported</span></span></span>' : '') +
        '<span class="c04-keys"><kbd>1\u20137</kbd><span><span class="c04-kl">pin a tile</span><span class="c04-ks">pin</span></span><kbd>Esc</kbd><span>release</span><kbd>A</kbd><span>auto</span></span><span class="c04-note-demo">Demo data. Nothing is saved or sent.</span>';
      if (h !== footKey) { foot.innerHTML = h; footKey = h; }
    }
    function setBody(T, id, html, tier, key) {
      var nk = norm(html);   // the clock text is left out of the comparison: the kernel ticker owns it
      if (id === 'chat' && T.tier === tier && T.b.querySelector('.c04-chat') && (tier === 'md' || tier === 'lg')) {
        var th = T.b.querySelector('[data-thread]'), tmp = ctx.doc.createElement('div'); tmp.innerHTML = html;
        var nt = tmp.querySelector('[data-thread]');
        if (th && nt && th.innerHTML !== nt.innerHTML) { th.innerHTML = nt.innerHTML; th.scrollTop = th.scrollHeight; }
        T.nk = nk; return;
      }
      if (T.nk === nk) return;
      var sc = T.b.querySelector('.c04-scroll'), keep = sc && T.scrollKey === key ? sc.scrollTop : 0;
      T.b.innerHTML = html; T.nk = nk; T.scrollKey = key;
      var s2 = T.b.querySelector('.c04-scroll'); if (s2) s2.scrollTop = id === 'chat' && !keep ? s2.scrollHeight : keep;
    }
    /* Content fit: when a small tile's body is taller than its room, drop its least important blocks (data-p 1 first) until it fits. Measured, so it holds for any font. */
    function fit(id) {
      var T = tiles[id], r = rects[id], b = T.b; if (!r) return;
      b.removeAttribute('data-cut'); b.removeAttribute('data-tight'); T.el.removeAttribute('data-why');
      if (T.tier === 'lg' || Math.abs(T.el.offsetHeight - r.h) > 2 || Math.abs(T.el.offsetWidth - r.w) > 2) return;   // measure only once the tile has settled
      var over = function () { return b.scrollHeight > b.clientHeight + 1; }, lvl;
      for (lvl = 1; lvl <= 2 && over() && b.querySelector('.c04-fl'); lvl++) b.setAttribute('data-tight', lvl);   // text blocks clamp only as far as the room demands
      if (over()) b.setAttribute('data-cut', 1);
      if (over()) T.el.setAttribute('data-why', '1');   // then the size note drops to one line before more content is cut
      for (lvl = 2; lvl <= 3 && over(); lvl++) b.setAttribute('data-cut', lvl);
      if (over()) T.el.setAttribute('data-why', '0');   // last resort in a very small tile: the content wins over the note (its text stays in the hover title)
    }
    /* Scroll areas. The cue row under a scroll area is reserved only while its content overflows (measured without the row, so the answer cannot flip-flop),
       and the cue and the edge fades then follow the scroll position: "More below" while there is more, "Back to top" at the end. */
    function cueOf(sc) { var n = sc.nextElementSibling; return n && n.classList.contains('c04-cue') ? n : null; }
    function mark(sc) {
      var cue = cueOf(sc), below = sc.scrollHeight - sc.clientHeight - sc.scrollTop > 6;
      sc.classList.toggle('fb', below && sc.scrollTop > 6); sc.classList.toggle('ft', sc.scrollTop > 6);   // at the top the cut is already on a line boundary (see snap), so the fades only appear once the content has moved
      if (cue) { cue.classList.toggle('end', !below); cue.firstChild.tabIndex = cue.classList.contains('has') ? 0 : -1; }
    }
    /* At the top of a scroll area, a line that would be cut by the bottom edge is moved out of view whole: the area is shortened to end just above that line, and the gap becomes
       the padding between the content and the cue. So a half line never shows in a default view. Text lines are found from the real line boxes, so it holds for any font. */
    function snap(sc) {
      var edge = sc.getBoundingClientRect().bottom, e = edge, tw = ctx.doc.createTreeWalker(sc, 4), rg = ctx.doc.createRange(), n, rs, i, all = [], deco = [], els = sc.getElementsByTagName('*'), cs, br, moved = true, guard = 0;
      while ((n = tw.nextNode())) {
        if (!/\S/.test(n.nodeValue)) continue;
        rg.selectNodeContents(n); rs = rg.getClientRects();
        for (i = 0; i < rs.length; i++) if (rs[i].height > 0) all.push(rs[i]);
      }
      /* boxes that draw something (a border or a fill) count too: a chip whose top edge sits a pixel or two above the line would otherwise leave a sliver of its border showing */
      for (i = 0; i < els.length; i++) {
        br = els[i].getBoundingClientRect(); if (br.height <= 0 || br.bottom < edge - 60 || br.top >= edge) continue;
        cs = (ctx.doc.defaultView || window).getComputedStyle(els[i]);
        if ((parseFloat(cs.borderTopWidth) > 0 && cs.borderTopStyle !== 'none') || (cs.backgroundColor !== 'rgba(0, 0, 0, 0)' && cs.backgroundColor !== 'transparent')) deco.push(br);
      }
      var heads = sc.getElementsByTagName('h3'), hd = [];   // a heading whose content starts below the edge would be left alone above the cue, so it goes below the edge with it
      for (i = 0; i < heads.length; i++) { br = heads[i].getBoundingClientRect(); n = heads[i].nextElementSibling; hd.push({ top: br.top, next: n ? n.getBoundingClientRect().top : edge + 1 }); }
      while (moved && guard++ < 12) {   // moving the edge up can put another line across it (a row of items with different baselines), so repeat until none crosses
        moved = false;
        for (i = 0; i < all.length; i++) if (all[i].top < e - 0.5 && all[i].bottom > e + 0.25) { e = all[i].top; moved = true; }
        for (i = 0; i < hd.length; i++) if (hd[i].top < e - 0.5 && hd[i].next >= e - 1) { e = hd[i].top; moved = true; }
        for (i = 0; i < deco.length; i++) if (deco[i].top < e - 0.25 && deco[i].top > e - 8 && deco[i].bottom > e + 0.5) { e = deco[i].top; moved = true; }   // only a sliver (under 8px) is hidden whole; a larger card is cut on a line as before
      }
      if (e < edge) sc.style.marginBottom = Math.ceil((edge - e) / (ctx.scale() || 1)) + 'px';
    }
    function cueEl(sc) {
      var cue = cueOf(sc), atTop = sc.scrollTop <= 2;
      sc.style.marginBottom = '';   // measure without any earlier snap; scrolled areas rely on the edge fades instead
      if (cue) {
        var has = cue.classList.contains('has'), taken = has ? cue.offsetTop + cue.offsetHeight - sc.offsetTop - sc.offsetHeight : 0;
        var over = sc.scrollHeight > sc.clientHeight + taken + 1;
        if (over !== has) cue.classList.toggle('has', over);
        if (over && atTop) snap(sc);
      }
      mark(sc);
    }
    var fitTimer = null;
    function fitAll() { ORDER.forEach(function (id) { fit(id); var sc = tiles[id].b.querySelector('.c04-scroll'); if (sc) cueEl(sc); }); }
    function updateTile(id, v) {
      var T = tiles[id], r = rects[id], tier = tierOf(r), pinned = pins.indexOf(id) >= 0, st = T.el.style, label = META[id].label;
      st.left = r.x + 'px'; st.top = r.y + 'px'; st.width = r.w + 'px'; st.height = r.h + 'px';
      var tierChanged = T.tier && T.tier !== tier;
      T.el.setAttribute('data-tier', tier); T.el.setAttribute('data-pinned', pinned ? '1' : '');
      var pulse = id === 'decisions' && v.scenario === 'running' && !v.decision.answered && !pinned && tier !== 'lg';
      if (pulse) T.el.setAttribute('data-pulse', '1'); else T.el.removeAttribute('data-pulse');
      if (T.pinned !== pinned) {
        T.pinned = pinned; T.pin.innerHTML = icon(pinned ? 'collapse' : 'expand', 16) + (id === 'evidence' && !pinned ? '<span class="c04-pl">Open</span>' : ''); T.pin.setAttribute('aria-pressed', pinned);
        T.pin.classList.toggle('has-l', id === 'evidence' && !pinned);
        T.pin.title = pinned ? 'Release ' + label + ' back to the automatic size (Esc)' : (id === 'evidence' ? 'Open evidence: grow this tile and pin it as the hero (key ' + T.n + ')' : 'Grow ' + label + ' and pin it as the hero (key ' + T.n + ')');
        T.pin.setAttribute('aria-label', pinned ? 'Release ' + label + ' to the automatic size' : (id === 'evidence' ? 'Open evidence (pins the Evidence tile as the hero)' : 'Pin ' + label + ' as the hero tile'));
      }
      if (id === 'evidence') { if (pinned) T.pin.removeAttribute('data-rf-open'); else T.pin.setAttribute('data-rf-open', 'evidence'); }
      if (tierChanged && !ctx.static) { T.b.classList.remove('is-in'); void T.b.offsetWidth; T.b.classList.add('is-in'); }
      setBody(T, id, BODY[id](v, tier), tier, tier + (id === 'evidence' ? evTab : ''));
      syncClock(T.b, v.run.elapsedText);
      T.tier = tier;
      var w = why(id, v, pinned), wh = WAVE + '<span><b>' + w[0] + '.</b> <span class="l">' + esc(w[1]) + '</span><span class="s">' + esc(w[2]) + '</span><span class="x">' + esc(w[3] || w[2]) + '</span></span>';
      if (T.whyHtml !== wh) { T.why.innerHTML = wh; T.whyHtml = wh; T.why.title = w[0] + '. ' + w[1]; }
    }
    function render(v) {
      keepFocus(function () {
        renderTop(v); rects = layout(v);
        ORDER.forEach(function (id) { updateTile(id, v); });
        renderFoot(v);
        fitAll();
      });
      if (!ctx.static) { if (fitTimer) clearTimeout(fitTimer); fitTimer = ctx.after(760, fitAll); }
    }
    function again() { render(ctx.view()); }

    /* ---------- pinning ---------- */
    function pin(id) { if (pins.indexOf(id) < 0) pins.push(id); again(); }
    function release(id) { pins = pins.filter(function (x) { return x !== id; }); again(); }
    function toggle(id) { if (pins.indexOf(id) >= 0) release(id); else pin(id); }
    function auto() {
      if (!pins.length) { ctx.toast('Already on auto. The layout follows the run. Grow any tile to pin it.'); return; }
      pins = []; again(); ctx.toast('Auto layout is back. The run decides the sizes again.');
    }

    root.addEventListener('click', function (e) {
      var tg = e.target; if (!tg.closest) return;
      if (tg.closest('[data-act]')) return;   // kernel actions (skills, answers, model picks, chat) must not also move tiles
      var a = tg.closest('[data-c04-pin],[data-c04-grow],[data-c04-auto],[data-c04-tab],[data-c04-focus],[data-c04-more]');
      if (a) {
        if (a.hasAttribute('data-c04-more')) { var cue = a.closest('.c04-cue'), box = cue && cue.previousElementSibling; if (box) { box.scrollTop = cue.classList.contains('end') ? 0 : box.scrollTop + Math.round(box.clientHeight * 0.8); mark(box); } }
        else if (a.hasAttribute('data-c04-pin')) toggle(a.getAttribute('data-c04-pin'));
        else if (a.hasAttribute('data-c04-grow')) pin(a.getAttribute('data-c04-grow'));
        else if (a.hasAttribute('data-c04-auto')) auto();
        else if (a.hasAttribute('data-c04-tab')) { evTab = a.getAttribute('data-c04-tab'); again(); }
        else { var f = a.getAttribute('data-c04-focus'); skillFocus = skillFocus === f ? '' : f; again(); }
        return;
      }
      var tile = tg.closest('.c04-tile');   // a small tile is one big grow target
      if (tile && /^(xs|sm)$/.test(tile.getAttribute('data-tier')) && !tg.closest('button, input, a, form')) pin(tile.getAttribute('data-mod'));
    });
    ctx.onKey(function (e) {
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      var typing = !!(e.target && /input|textarea/i.test(e.target.tagName));
      if (e.key === 'Escape') {   // Esc works from inside the chat box too: it leaves the box and releases the newest pin
        if (typing) { if (e.target.blur) e.target.blur(); var rr = root.closest ? root.closest('.rf-root') : null; if (rr && rr.focus) rr.focus({ preventScroll: true }); }   // keep keys flowing to the lab once the box goes away
        if (pins.length) release(pins[pins.length - 1]);
        return;
      }
      if (typing) return;   // digits and A stay typed text inside an input
      if (/^[1-7]$/.test(e.key)) toggle(ORDER[parseInt(e.key, 10) - 1]);
      else if (e.key === 'a' || e.key === 'A') auto();
    });
    stage.addEventListener('transitionend', function (e) {   // the tile has arrived at its size: fit its content then (the timer below is the backup)
      var t = e.target;
      if (t && t.classList && t.classList.contains('c04-tile') && (e.propertyName === 'width' || e.propertyName === 'height')) { var id = t.getAttribute('data-mod'); if (tiles[id]) { fit(id); var sc = tiles[id].b.querySelector('.c04-scroll'); if (sc) cueEl(sc); } }
    });
    root.addEventListener('scroll', function (e) { var t = e.target; if (t && t.classList && t.classList.contains('c04-scroll')) mark(t); }, true);
    if (typeof ResizeObserver !== 'undefined' && !ctx.static) {
      var ro = new ResizeObserver(function () { again(); }); ro.observe(root);
      ctx.onDispose(function () { ro.disconnect(); });
    }
    ctx.subscribe(render);
    ctx.after(80, function () { root.classList.remove('c04-boot'); });
  }
});
