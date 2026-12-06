/* c01 Spines. Family 1, Expandable workspaces.
   Rule: exactly one module is open at a time. Every other module folds into a coloured spine that keeps showing its live fact.
   Return: Esc, the Fold button, or a click on any spine. The default is an overview where six modules share the room and Chat is a closed spine. */
RF.register({
  id: 'c01', n: 1, family: 'expand', name: 'Spines',
  oneLine: 'Click a module and it grows into the room; every other module folds into a labelled spine that still shows its live fact.',
  howItWorks: 'Seven modules sit side by side. The overview gives six of them an equal summary and keeps Chat as a closed spine. Click any module and it takes the room while the others fold to narrow spines that keep one live fact each: the clock, the check result, the number of decisions waiting. Esc or Fold returns to the overview.',
  tryThis: ['Click Active run. It grows, the others fold, and its spine neighbours keep ticking and counting.', 'Press 3, then 4: Evidence, then Decisions, without the mouse. Esc folds back to the overview.', 'Click a monogram on the Skills spine: its description opens without unfolding the module.'],
  bestFor: 'Keeping every module one click away while one of them gets the whole room.',
  tradeoff: 'Only one module is ever big, so reading the run and the diff together means flipping back and forth.',
  visual: 'Fog-grey ground. One book-spine colour per module, tall labels, a white reading surface for whichever module is open.',
  accent: '#1F4E79',
  modules: {
    chat: 'Closed spine at the far right. Opens like any module and shows its message count while closed.',
    model: 'Chip in the top bar, plus a Model column with the next-run picker.',
    skills: 'Monogram chips stay on its spine even when folded. Click one for its description.',
    project: 'Project column: the brief, constraints, notes and the files the run touches.',
    run: 'Status, step and clock in the top bar, plus the Active run column with steps, metrics and the older run.',
    evidence: 'Evidence column with Checks, Diff and Proof tabs. Its spine says what is still missing.',
    decisions: '"Needs you" button in the top bar, plus the Decisions column with the queue.'
  },
  css: `
.rf-root { --rf-bg: #dde3ea; --rf-surface: #fff; --rf-wash: #f1f4f7; --rf-wash2: #e3e8ee; --rf-fg: #14202b; --rf-muted: #556574; --rf-line: #c3cdd8; --rf-accent: #1f4e79;
  --rf-font: "Avenir Next", "Segoe UI", "Helvetica Neue", Inter, system-ui, sans-serif; }
.c01-top { position: absolute; left: 0; right: 0; top: 0; height: 60px; display: flex; align-items: center; gap: 16px; padding: 0 16px; background: #14202b; color: #fff; }
.c01-brand { font-weight: 700; letter-spacing: .01em; font-size: 15px; } .c01-brand small { display: block; font-weight: 400; font-size: 12px; color: #a9b8c6; }
.c01-mid { display: flex; align-items: center; gap: 14px; margin-left: 12px; font-size: 13px; } .c01-mid .rf-status { color: #fff; } .c01-mid .rf-dot.t-live { background: #6fb1ff; } .c01-mid .rf-dot.t-ok { background: #62d08c; } .c01-mid .rf-dot.t-stop { background: #ff8b7b; }
.c01-clock { font-variant-numeric: tabular-nums; font-weight: 700; font-size: 18px; letter-spacing: .02em; }
.c01-top .rf-model { background: #1f3345; border-color: #35506a; color: #fff; } .c01-top .rf-model-r { color: #a9b8c6; }
.c01-need { margin-left: auto; display: flex; align-items: center; gap: 10px; max-width: 520px; padding: 6px 12px 6px 10px; border-radius: 9px; background: #b0352b; color: #fff; text-align: left; line-height: 1.25; }
.c01-need.soon { background: #8a5a12; } .c01-need.done { background: #2d7a4d; }
.c01-need b { display: block; font-size: 12px; font-weight: 700; } .c01-need span { font-size: 12.5px; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.c01-need:hover { filter: brightness(1.08); }
.c01-cols { position: absolute; left: 0; right: 0; top: 60px; bottom: 0; display: flex; gap: 6px; padding: 8px; }
.c01-col { position: relative; min-width: 0; border-radius: 10px; overflow: hidden; background: var(--rf-surface); box-shadow: 0 1px 0 rgba(20, 32, 43, .08), 0 6px 18px rgba(20, 32, 43, .08); transition: flex .38s cubic-bezier(.3, .8, .2, 1); }
.c01-col[data-state="spine"] { flex: 0 0 66px; background: var(--mc); } .c01-col[data-state="summary"] { flex: 1 1 0; } .c01-col[data-state="open"] { flex: 6 1 0; }
.c01-spine, .c01-panel { position: absolute; inset: 0; transition: opacity .25s; }
.c01-col[data-state="spine"] .c01-panel, .c01-col:not([data-state="spine"]) .c01-spine { opacity: 0; visibility: hidden; pointer-events: none; }
.c01-spine { display: flex; flex-direction: column; align-items: center; gap: 10px; padding: 12px 0; color: #fff; width: 100%; text-align: center; }
.c01-spine:hover { background: rgba(255, 255, 255, .1); }
.c01-spine-l { writing-mode: vertical-rl; transform: rotate(180deg); font-weight: 700; font-size: 15px; letter-spacing: .03em; white-space: nowrap; }
.c01-spine-f { writing-mode: vertical-rl; transform: rotate(180deg); font-size: 12.5px; opacity: .92; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-height: 46%; margin-top: auto; padding-bottom: 4px; font-variant-numeric: tabular-nums; }
.c01-spine-b { min-width: 22px; height: 22px; padding: 0 6px; border-radius: 11px; background: #fff; color: var(--mc); font-weight: 800; font-size: 12px; display: grid; place-items: center; }
.c01-chipsrail { position: absolute; left: 0; right: 0; top: 118px; display: none; justify-content: center; z-index: 2; } .c01-col[data-state="spine"] .c01-chipsrail { display: flex; }
.c01-spine-chips { display: grid; gap: 6px; }
.c01-spine-chips .rf-skill-mono { background: #fff; color: var(--mc); width: 28px; height: 28px; font-size: 12px; } .c01-spine-chips .is-available .rf-skill-mono { background: transparent; color: #fff; box-shadow: inset 0 0 0 1.5px rgba(255, 255, 255, .7); }
.c01-panel { display: flex; flex-direction: column; min-width: 0; }
.c01-head { flex: none; display: flex; align-items: center; gap: 10px; padding: 0 12px; height: 46px; background: var(--mc); color: #fff; }
.c01-head h2 { font-size: 15px; font-weight: 700; flex: 1; text-align: left; } .c01-head button { display: inline-flex; align-items: center; gap: 6px; font-size: 12.5px; padding: 4px 9px; border-radius: 7px; background: rgba(255, 255, 255, .16); color: #fff; }
.c01-head button:hover { background: rgba(255, 255, 255, .28); } .c01-head .c01-title { flex: 1; display: flex; align-items: center; gap: 8px; font-size: 15px; font-weight: 700; text-align: left; background: none; padding: 0; }
.c01-head .c01-title:hover { background: none; text-decoration: underline; text-underline-offset: 3px; }
.c01-col[data-state="open"] .c01-sum, .c01-col[data-state="summary"] .c01-full { display: none; } .c01-col[data-state="summary"] [data-c01-fold] { display: none; }
.c01-sum, .c01-full { flex: 1; min-height: 0; overflow: auto; padding: 12px; font-size: 13px; }
.c01-full { padding: 18px 22px 24px; font-size: 14px; }
.c01-sum p { margin: 0 0 8px; } .c01-sum .muted, .c01-full .muted { color: var(--rf-muted); }
.c01-bar { display: flex; gap: 3px; margin: 8px 0; } .c01-bar i { flex: 1; height: 7px; border-radius: 2px; background: var(--rf-wash2); } .c01-bar i.done { background: #2d7a4d; } .c01-bar i.current { background: #2a62b0; } .c01-bar i.stopped { background: #b03a2b; }
.c01-mini { display: grid; gap: 6px; margin: 8px 0; } .c01-mini div { display: grid; gap: 1px; font-size: 12.5px; } .c01-mini b { font-size: 12px; color: var(--rf-muted); font-weight: 600; }
.c01-btn { display: inline-flex; align-items: center; gap: 6px; padding: 6px 11px; border-radius: 8px; background: var(--mc); color: #fff; font-weight: 600; font-size: 12.5px; }
.c01-btn:hover { filter: brightness(1.12); } .c01-btn.ghost { background: transparent; color: var(--mc); box-shadow: inset 0 0 0 1.5px var(--mc); }
.c01-chips { display: flex; flex-wrap: wrap; gap: 6px; } .c01-stack { display: grid; gap: 6px; justify-items: start; }
.c01-full h3 { font-size: 13px; margin: 18px 0 8px; color: var(--mc); letter-spacing: .02em; } .c01-full h3:first-child { margin-top: 0; }
.c01-full p { margin: 0 0 8px; max-width: 70ch; } .c01-full ul.dots { list-style: disc; padding-left: 20px; } .c01-full ul.dots li { margin: 2px 0; }
.c01-lead { font-size: 18px; line-height: 1.35; font-weight: 600; max-width: 60ch; margin-bottom: 12px; }
.c01-split { display: grid; grid-template-columns: minmax(0, 1.1fr) minmax(0, 1fr); gap: 28px; } .c01-split > div { min-width: 0; }
.c01-tabs { display: flex; gap: 4px; border-bottom: 2px solid var(--rf-line); margin-bottom: 14px; } .c01-tabs button { padding: 7px 14px; font-weight: 600; border-radius: 7px 7px 0 0; color: var(--rf-muted); }
.c01-tabs button[aria-selected="true"] { color: #fff; background: var(--mc); } .c01-tabs button:hover:not([aria-selected="true"]) { background: var(--rf-wash); }
.c01-card { border: 1px solid var(--rf-line); border-radius: 9px; padding: 12px 14px; margin: 0 0 10px; background: var(--rf-wash); } .c01-card.older { border-style: dashed; background: var(--rf-surface); }
.c01-row { display: grid; grid-template-columns: auto 1fr auto; gap: 12px; align-items: start; padding: 9px 0; border-bottom: 1px solid var(--rf-line); } .c01-row p { margin: 2px 0 0; font-size: 13px; color: var(--rf-muted); }
.c01-kind { display: inline-block; font-size: 11.5px; font-weight: 700; padding: 1px 7px; border-radius: 4px; background: var(--rf-wash2); margin-right: 6px; } .c01-kind.fact { background: #dcefe3; color: #1d5a37; } .c01-kind.hypothesis { background: #fff1cc; color: #5e4300; } .c01-kind.rejected { background: #f6dcd7; color: #7a2218; }
.c01-before-after { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; } .c01-ba { border: 1px solid var(--rf-line); border-radius: 9px; padding: 12px; } .c01-ba.bad { border-color: #e3a59d; background: #fdf1ef; } .c01-ba.good { border-color: #9fd2b1; background: #eef8f1; } .c01-ba b { display: block; margin-bottom: 4px; }
.c01-dec-q { font-size: 20px; line-height: 1.3; font-weight: 700; max-width: 40ch; margin: 4px 0 10px; }
.c01-tag { display: inline-block; padding: 2px 9px; border-radius: 999px; font-size: 12px; font-weight: 700; color: #fff; background: #b0352b; } .c01-tag.soon { background: #8a5a12; } .c01-tag.later { background: #556574; }
.c01-qrow { display: flex; gap: 10px; align-items: baseline; padding: 8px 0; border-top: 1px solid var(--rf-line); } .c01-qrow .c01-tag { flex: none; }
@container rf (max-width: 1250px) { .c01-need { max-width: 400px; } .c01-brand small { display: none; } .c01-split { grid-template-columns: 1fr; gap: 14px; } .c01-mid { gap: 10px; } .c01-col[data-state="spine"] { flex-basis: 58px; } }
`,
  mount: function (root, ctx) {
    var ORDER = ['project', 'run', 'evidence', 'decisions', 'model', 'skills', 'chat'];
    var META = {
      project: { label: 'Project', ic: 'project', c: '#2f5d50' }, run: { label: 'Active run', ic: 'play', c: '#1f4e79' }, evidence: { label: 'Evidence', ic: 'evidence', c: '#7a2e4d' },
      decisions: { label: 'Decisions', ic: 'decision', c: '#b0352b' }, model: { label: 'Model', ic: 'model', c: '#0e7c86' }, skills: { label: 'Skills', ic: 'skill', c: '#8a5a12' }, chat: { label: 'Chat', ic: 'chat', c: '#6b4c9a' }
    };
    var esc = ctx.esc, ui = ctx.ui, icon = ctx.icon;
    var open = null;       // id of the open module, or null for the overview
    var evTab = 'checks';  // evidence tab
    var skillFocus = '';   // skill whose hunks are highlighted in the diff

    root.innerHTML = '<div class="c01-top"></div><div class="c01-cols">' + ORDER.map(function (id) {
      var m = META[id];
      return '<section class="c01-col" data-mod="' + id + '" style="--mc:' + m.c + '">' +
        '<button type="button" class="c01-spine" data-c01-open="' + id + '"' + (id === 'evidence' ? ' data-rf-open="evidence"' : '') + ' aria-label="Open ' + m.label + '"></button>' + (id === 'skills' ? '<div class="c01-chipsrail"></div>' : '') +
        '<div class="c01-panel"><div class="c01-head"></div><div class="c01-sum"></div><div class="c01-full"></div></div></section>';
    }).join('') + '</div>';
    var top = root.querySelector('.c01-top');

    function stateOf(id) { return open ? (open === id ? 'open' : 'spine') : (id === 'chat' ? 'spine' : 'summary'); }
    function setOpen(id) {
      open = id === open ? null : id;
      applyStates();
      if (open) { var f = root.querySelector('.c01-col[data-mod="' + open + '"] .c01-full'); if (f) f.scrollTop = 0; }
    }
    function applyStates() {
      ORDER.forEach(function (id) {
        var col = root.querySelector('.c01-col[data-mod="' + id + '"]'); col.setAttribute('data-state', stateOf(id));
        col.querySelector('.c01-spine').tabIndex = stateOf(id) === 'spine' ? 0 : -1;
      });
    }

    function monoChips(v) {
      return '<div class="c01-spine-chips">' + v.skills.map(function (s) {
        return '<button type="button" class="rf-skill sm ' + (s.applied ? 'is-applied' : 'is-available') + '" data-rf="skill" data-act="skill-info" data-skill="' + esc(s.id) + '" aria-label="' + esc(s.name) + '"><span class="rf-skill-mono">' + esc(s.mono) + '</span></button>';
      }).join('') + '</div>';
    }
    function fact(id, v) {
      var cur = v.run.step;
      return {
        project: v.project.name + ' · ' + (v.diff.totals.files) + ' of 6 files written',
        run: v.run.statusLabel + ' · step ' + v.run.stepNo + ' of 7 · ',
        evidence: v.evidence.checks.candidate.status === 'pass' ? '52 of 52 checks pass' : (v.evidence.checks.candidate.status === 'pending' ? 'Checks not run yet' : 'Checks never finished'),
        decisions: v.pendingCount + ' waiting for you', model: v.models.active.name, skills: v.skills.filter(function (s) { return s.applied; }).length + ' applied · ' + v.skills.filter(function (s) { return !s.applied; }).length + ' available',
        chat: v.chat.messages.length + ' messages'
      }[id];
    }
    function spineHtml(id, v) {
      var m = META[id];
      var badge = id === 'decisions' ? '<span class="c01-spine-b">' + v.pendingCount + '</span>' : (id === 'chat' ? '<span class="c01-spine-b">' + v.chat.messages.length + '</span>' : '');
      var f = fact(id, v);
      var factHtml = id === 'run' ? esc(f) + '<span data-rf="elapsed">' + esc(v.run.elapsedText) + '</span>' : esc(f);
      return icon(m.ic, 20) + '<span class="c01-spine-l">' + m.label + '</span>' + badge + '<span class="c01-spine-f">' + factHtml + '</span>';
    }
    function headHtml(id, v) {
      var m = META[id];
      return '<button type="button" class="c01-title" data-c01-open="' + id + '">' + icon(m.ic, 18) + esc(m.label) + '</button>' +
        '<button type="button" data-c01-fold aria-label="Fold ' + m.label + ' back to the overview">' + icon('collapse', 14) + ' Fold</button>';
    }

    /* ---------- summaries (overview) ---------- */
    function sumHtml(id, v) {
      var open = '<button type="button" class="c01-btn" data-c01-open="' + id + '"' + (id === 'evidence' ? ' data-rf-open="evidence"' : '') + '>Open ' + esc(META[id].label.toLowerCase()) + icon('chevron-right', 14) + '</button>';
      if (id === 'project') return '<p><b>' + esc(v.project.name) + '</b></p><p class="muted">' + esc(v.brief.goal) + '</p><div class="c01-mini"><div><b>Asked for</b>' + esc(v.brief.request.slice(0, 74)) + '…</div><div><b>Base</b><code>main ' + esc(v.project.baseCommit) + '</code> · ' + v.project.baseChecks + ' checks pass</div></div>' + open;
      if (id === 'run') return '<p>' + ui.statusChip(v) + '</p><p class="muted">' + esc(v.run.sentence) + '</p><div class="c01-bar" aria-hidden="true">' + v.steps.map(function (s) { return '<i class="' + (s.state === 'done' ? 'done' : (s.state === 'current' ? 'current' : (s.state === 'stopped' ? 'stopped' : ''))) + '"></i>'; }).join('') + '</div><div class="c01-mini"><div><b>Older run ' + esc(v.older.num) + '</b>Interrupted ' + esc(v.older.stoppedAgo) + ' at step ' + v.older.stepNo + '</div></div>' + open;
      if (id === 'evidence') return '<p>' + esc(v.evidence.verdict.text) + '</p><div class="c01-mini"><div><b>Checks</b>' + esc(v.evidence.checks.candidate.label) + '</div><div><b>Proof of fix</b>' + esc(v.evidence.proof.statusLabel) + '</div><div><b>Review</b>' + esc(v.evidence.review.statusLabel) + '</div></div>' + open;
      if (id === 'decisions') { var d = v.decision; return '<p><span class="c01-tag ' + d.priority + '">' + (d.priority === 'now' ? 'Needs you now' : 'Needs you soon') + '</span></p><p><b>' + esc(d.question) + '</b></p><p class="muted">' + (v.decisions.length - 1) + ' more in the queue.</p>' + open; }
      if (id === 'model') return '<p><b>' + esc(v.models.active.name) + '</b> writes this run.</p><p class="muted">' + esc(v.models.note) + '</p><p class="muted">Reviewer: ' + esc(v.models.reviewer.name) + '</p>' + open;
      if (id === 'skills') return '<div class="c01-stack">' + ui.skillChips(v, 'applied') + '</div><p class="muted" style="margin:10px 0 6px">Available, not applied</p><div class="c01-stack">' + ui.skillChips(v, 'available') + '</div>';
      return '';
    }

    /* ---------- full views ---------- */
    function fullHtml(id, v) {
      var r = v.run;
      if (id === 'project') {
        return '<p class="c01-lead">' + esc(v.brief.request) + '</p><div class="c01-split"><div><h3>Goal</h3><p>' + esc(v.brief.goal) + '</p><h3>Constraints</h3><ul class="dots">' + v.brief.constraints.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul>' +
          '<h3>Definition of done</h3><ul class="dots">' + v.brief.done.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul></div><div><h3>Project notes</h3>' + v.notes.map(function (n) {
            return '<div class="c01-row" style="grid-template-columns:1fr"><div><span class="c01-kind ' + n.kind + '">' + n.kind + '</span>' + esc(n.text) + '<p>' + esc(n.source) + '</p></div></div>'; }).join('') +
          '<h3>Files this run touches</h3>' + v.files.filter(function (f) { return f.status; }).map(function (f) { return '<div class="c01-row" style="grid-template-columns:auto 1fr auto;padding:5px 0"><code>' + esc(f.path) + '</code><span></span><span class="muted">' + (f.status === 'planned' ? 'planned' : (f.status === 'older' ? 'run #41' : '+' + f.add + ' −' + f.del)) + '</span></div>'; }).join('') + '</div></div>';
      }
      if (id === 'run') {
        return '<div class="c01-split"><div><p class="c01-lead">' + ui.statusChip(v) + ' · <span data-rf="step">Step ' + r.stepNo + ' of 7: ' + esc(r.step.short) + '</span> · ' + ui.elapsed(v) + '</p><p>' + esc(r.sentence) + '</p>' + (r.cause ? '<p class="muted">' + esc(r.cause) + '</p>' : '') + '<h3>Steps</h3>' + ui.stepsList(v) + '</div>' +
          '<div><h3>Numbers</h3>' + ui.metrics(v) + '<h3>Older run</h3><div class="c01-card older"><b>' + esc(v.older.num) + ' ' + esc(v.older.title) + '</b><p class="muted">' + esc(v.older.statusLabel) + ' ' + esc(v.older.stoppedAgo) + ' · ' + esc(v.older.elapsedText) + ' elapsed · ' + esc(v.older.model.name) + '</p><p>Last recorded: ' + esc(v.older.lastRecorded) + '</p><p class="muted">' + esc(v.older.cause) + '</p></div></div></div>';
      }
      if (id === 'evidence') {
        var e = v.evidence, body = '';
        if (evTab === 'checks') body = '<p class="c01-lead">' + esc(e.verdict.text) + '</p><div class="c01-card"><b>Main</b> · ' + esc(e.checks.base.label) + '<br><b>Candidate</b> · ' + esc(e.checks.candidate.label) + '</div>' + ui.testRows(v) + '<p class="muted" style="margin-top:10px">Showing the 8 checks that matter for this change. ' + e.checks.candidate.total + ' run in full.</p>';
        else if (evTab === 'diff') body = '<p class="muted">' + esc(v.diff.note) + ' Click a skill to see which hunks it shaped.</p><div class="c01-chips" style="margin:8px 0 12px">' + v.skills.filter(function (s) { return s.applied; }).map(function (s) { return '<button type="button" class="rf-skill is-applied" data-c01-focus="' + esc(s.id) + '" aria-pressed="' + (skillFocus === s.id) + '"><span class="rf-skill-mono">' + esc(s.mono) + '</span>' + esc(s.name) + '</button>'; }).join('') + '</div>' + ui.diffAll(v, { why: true, highlight: skillFocus });
        else body = '<div class="c01-split"><div><h3>Proof of fix · ' + esc(e.proof.statusLabel) + '</h3><p><code>' + esc(e.proof.test) + '</code></p><p><b>On main:</b> ' + esc(e.proof.before.detail) + '</p><p><b>On the candidate:</b> ' + esc(e.proof.after.detail) + '</p><h3>Independent review · ' + esc(e.review.statusLabel) + '</h3><p>' + (e.review.caveat ? esc(e.review.caveat) : 'Review has not started.') + '</p><h3>Safety and scope</h3><p>' + esc(e.safety.label) + '</p><p>' + esc(e.scope.label) + '</p></div>' +
          '<div><h3>What a traveler sees</h3><p class="muted">' + esc(e.behavior.request) + '</p><div class="c01-before-after"><div class="c01-ba bad"><b>' + esc(e.behavior.before.label) + ': ' + esc(e.behavior.before.headline) + '</b>' + e.behavior.before.lines.map(function (x) { return '<div>' + esc(x) + '</div>'; }).join('') + '</div>' +
          (e.behavior.after ? '<div class="c01-ba good"><b>' + esc(e.behavior.after.label) + ': ' + esc(e.behavior.after.headline) + '</b>' + e.behavior.after.lines.map(function (x) { return '<div>' + esc(x) + '</div>'; }).join('') + '</div>' : '<div class="c01-ba"><b>On the candidate</b><div class="muted">' + ui.unavailable('Not recorded') + ' ' + esc(e.behavior.afterNote) + '</div></div>') + '</div></div></div>';
        return '<div data-rf="evidence-view"><div class="c01-tabs" role="tablist">' + [['checks', 'Checks'], ['diff', 'Diff (' + v.diff.totals.files + ' files)'], ['proof', 'Proof and review']].map(function (t) {
          return '<button type="button" role="tab" data-c01-tab="' + t[0] + '" aria-selected="' + (evTab === t[0]) + '">' + t[1] + '</button>'; }).join('') + '</div>' + body + '</div>';
      }
      if (id === 'decisions') {
        var d = v.decision;
        return '<div data-rf="decision-full"><span class="c01-tag ' + d.priority + '">' + (d.blocking ? 'Blocking: ' : 'Not blocking: ') + esc(d.due) + '</span><p class="c01-dec-q">' + esc(d.question) + '</p><p class="muted">' + esc(d.why) + '</p>' + ui.checklist(d) + ui.options(d) + '</div>' +
          '<h3 style="margin-top:26px">Also waiting</h3>' + v.decisions.slice(1).map(function (q) { return '<div class="c01-qrow"><span class="c01-tag ' + q.priority + '">' + (q.priority === 'later' ? 'Later' : 'Soon') + '</span><div><b>' + esc(q.question) + '</b><div class="muted">' + esc(q.why) + '</div>' + (q.answered ? '<div class="muted">' + esc(q.answeredOption.consequence) + '</div>' : '<div class="c01-chips" style="margin-top:6px">' + q.options.map(function (o) { return '<button type="button" class="rf-pop-btn sm" data-act="answer" data-decision="' + esc(q.id) + '" data-option="' + esc(o.id) + '">' + esc(o.label) + '</button>'; }).join('') + '</div>') + '</div></div>'; }).join('');
      }
      if (id === 'model') {
        var m = v.models;
        return '<p class="c01-lead">' + esc(m.note) + '</p>' + m.list.map(function (x) {
          return '<div class="c01-row"><div><b>' + esc(x.name) + '</b> <span class="muted">' + esc(x.size) + ' · ' + esc(x.context) + '</span>' + (x.id === m.active.id ? ' <span class="c01-tag">this run</span>' : '') + (x.id === m.reviewer.id ? ' <span class="c01-tag later">reviewer</span>' : '') + '<p>' + esc(x.blurb) + ' ' + esc(x.pace) + '</p><p>Speed ' + '●'.repeat(x.speed) + '○'.repeat(5 - x.speed) + ' · Depth ' + '●'.repeat(x.depth) + '○'.repeat(5 - x.depth) + '</p></div><span></span><button type="button" class="c01-btn ' + (x.id === m.next.id ? '' : 'ghost') + '" data-act="model-pick" data-model="' + esc(x.id) + '">' + (x.id === m.next.id ? 'Next run uses this' : 'Use for next run') + '</button></div>'; }).join('') + '<p class="muted" style="margin-top:12px">' + esc(m.reviewerRule) + ' Token use and cost: ' + ui.unavailable('This runner does not report token usage.') + '</p>';
      }
      if (id === 'skills') {
        function row(s) { return '<div class="c01-row"><span class="rf-skill-mono" style="background:' + (s.applied ? 'var(--mc)' : 'var(--rf-line)') + ';color:' + (s.applied ? '#fff' : 'var(--rf-muted)') + '">' + esc(s.mono) + '</span><div><button type="button" class="c01-title-link" data-rf="skill" data-act="skill-info" data-skill="' + esc(s.id) + '" style="font-weight:700;text-decoration:underline;text-underline-offset:3px">' + esc(s.name) + '</button><p>' + esc(s.applied ? s.did : s.contributes) + '</p></div><button type="button" class="c01-btn ghost" data-act="skill-queue" data-skill="' + esc(s.id) + '">' + (s.queued ? 'In next run' : 'Add to next run') + '</button></div>'; }
        return '<h3>Applied to run #42</h3>' + v.skills.filter(function (s) { return s.applied; }).map(row).join('') + '<h3>Available</h3>' + v.skills.filter(function (s) { return !s.applied; }).map(row).join('') + '<p class="muted" style="margin-top:12px">Changes here apply from the next run. Run #42 keeps the skills it started with.</p>';
      }
      if (id === 'chat') return '<div style="display:grid;grid-template-rows:1fr auto;height:100%;gap:10px">' + ui.chatThread(v) + ui.chatForm('Ask RockFlow about this run') + '</div>';
      return '';
    }

    function render(v) {
      top.innerHTML = '<div class="c01-brand">RockFlow<small>' + esc(v.project.name) + ' · main ' + esc(v.project.baseCommit) + '</small></div>' +
        '<div class="c01-mid">' + ui.statusChip(v) + '<span data-rf="step">Step ' + v.run.stepNo + ' of 7 · ' + esc(v.run.step.short) + '</span><span class="c01-clock" data-rf="elapsed">' + esc(v.run.elapsedText) + '</span></div>' +
        ui.modelChip(v) +
        '<button type="button" class="c01-need ' + (v.decision.answered ? 'done' : (v.decision.priority === 'soon' ? 'soon' : '')) + '" data-rf="decision" data-c01-open="decisions"><div><b>' + (v.decision.answered ? 'Answered' : (v.decision.priority === 'now' ? 'Needs you now' : 'Needs you soon')) + '</b><span>' + esc(v.decision.question) + '</span></div>' + icon('chevron-right', 16) + '</button>';
      ORDER.forEach(function (id) {
        var col = root.querySelector('.c01-col[data-mod="' + id + '"]');
        col.querySelector('.c01-spine').innerHTML = spineHtml(id, v);
        var rail = col.querySelector('.c01-chipsrail'); if (rail) rail.innerHTML = monoChips(v);
        col.querySelector('.c01-head').innerHTML = headHtml(id, v);
        col.querySelector('.c01-sum').innerHTML = sumHtml(id, v);
        var full = col.querySelector('.c01-full'), st = full.scrollTop;
        if (stateOf(id) === 'open' || !full.firstChild) full.innerHTML = fullHtml(id, v);
        full.scrollTop = st;
      });
      applyStates();
    }

    root.addEventListener('click', function (e) {
      if (e.target.closest && e.target.closest('[data-act]')) return;   // kernel actions (skill popover, answers) must not also open or fold a module
      var t = e.target.closest ? e.target.closest('[data-c01-open],[data-c01-fold],[data-c01-tab],[data-c01-focus]') : null;
      if (!t) return;
      if (t.hasAttribute('data-c01-open')) { var id = t.getAttribute('data-c01-open'); if (open !== id) setOpen(id); render(ctx.view()); }
      else if (t.hasAttribute('data-c01-fold')) { open = null; applyStates(); render(ctx.view()); }
      else if (t.hasAttribute('data-c01-tab')) { evTab = t.getAttribute('data-c01-tab'); render(ctx.view()); }
      else if (t.hasAttribute('data-c01-focus')) { var f = t.getAttribute('data-c01-focus'); skillFocus = skillFocus === f ? '' : f; render(ctx.view()); }
    });
    ctx.onKey(function (e) {
      if (e.target && /input|textarea/i.test(e.target.tagName)) return;
      if (e.key === 'Escape') { if (open) { open = null; applyStates(); render(ctx.view()); } }
      else if (/^[1-7]$/.test(e.key)) { var id = ORDER[parseInt(e.key, 10) - 1]; if (open !== id) { setOpen(id); render(ctx.view()); } }
    });
    ctx.subscribe(render);
  }
});
