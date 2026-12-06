/* RockFlow Design Lab: shared drawing helpers. They return HTML strings that inherit the concept's CSS variables.
   They are deliberately unopinionated: layout and chrome belong to each concept. */
(function (g) {
  'use strict';
  var RF = g.RF;
  var esc = RF.esc;

  /* ---------- icons (24px grid, stroke = currentColor) ---------- */
  var P = {
    'chevron-right': 'M9 6l6 6-6 6', 'chevron-left': 'M15 6l-6 6 6 6', 'chevron-down': 'M6 9l6 6 6-6', 'chevron-up': 'M6 15l6-6 6 6',
    x: 'M6 6l12 12M18 6L6 18', check: 'M5 12.5l4.5 4.5L19 7.5', alert: 'M12 4l9 16H3zM12 10v4M12 17.2v.1',
    clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    branch: '<circle cx="7" cy="6" r="2.2"/><circle cx="7" cy="18" r="2.2"/><circle cx="17" cy="8" r="2.2"/><path d="M7 8.2v7.6M17 10.2c0 4-10 2.6-10 5.6"/>',
    file: 'M7 3h7l5 5v13H7zM14 3v5h5', folder: 'M3 7a2 2 0 012-2h4l2 2h8a2 2 0 012 2v8a2 2 0 01-2 2H5a2 2 0 01-2-2z',
    skill: 'M12 3l2.2 5.8L20 11l-5.8 2.2L12 19l-2.2-5.8L4 11l5.8-2.2z',
    model: '<rect x="7" y="7" width="10" height="10" rx="2"/><path d="M9 3v3M15 3v3M9 18v3M15 18v3M3 9h3M3 15h3M18 9h3M18 15h3"/>',
    chat: 'M4 5h16v11H9l-5 4z', project: 'M4 8h16v11H4zM9 8V5h6v3', play: 'M8 5l11 7-11 7z', pause: 'M8 5v14M16 5v14',
    stop: '<rect x="6" y="6" width="12" height="12" rx="1.5"/>',
    evidence: 'M9 3h6M10 3v6L5 19a1.5 1.5 0 001.3 2h11.4A1.5 1.5 0 0019 19l-5-10V3M7.5 15h9',
    decision: 'M6 21V4M6 5h11l-2 4 2 4H6',
    popout: 'M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 01-1 1H5a1 1 0 01-1-1V7a1 1 0 011-1h5',
    dock: 'M20 4l-9 9M11 7v6h6M4 9v10a1 1 0 001 1h10',
    pin: 'M9 4h6l-1 6 3 3H7l3-3zM12 13v8', plus: 'M12 5v14M5 12h14', minus: 'M5 12h14',
    search: '<circle cx="11" cy="11" r="6"/><path d="M16 16l4 4"/>', grid: 'M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z',
    expand: 'M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5', collapse: 'M9 4v5H4M15 4v5h5M9 20v-5H4M15 20v-5h5',
    eye: '<path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
    lock: '<rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 018 0v3"/>',
    refresh: 'M20 11a8 8 0 10-2.3 5.7M20 5v6h-6', send: 'M4 12l16-8-6 17-3-7z',
    info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8v.1"/>',
    dashed: '<circle cx="12" cy="12" r="8" stroke-dasharray="3 3"/>', diff: 'M5 5h6v14H5zM13 5h6v14h-6z',
    link: 'M10 14a4 4 0 005.7 0l3-3a4 4 0 00-5.7-5.7l-1 1M14 10a4 4 0 00-5.7 0l-3 3a4 4 0 005.7 5.7l1-1',
    layers: 'M12 3l9 5-9 5-9-5zM3 13l9 5 9-5', sliders: '<path d="M4 7h10M18 7h2M4 17h2M10 17h10"/><circle cx="16" cy="7" r="2"/><circle cx="8" cy="17" r="2"/>',
    history: 'M3 12a9 9 0 109-9 9 9 0 00-7 3.5M3 4v4h4M12 8v5l3 2', home: 'M4 11l8-7 8 7v9H4z',
    grip: '<circle cx="9" cy="6" r="1.4" fill="currentColor" stroke="none"/><circle cx="15" cy="6" r="1.4" fill="currentColor" stroke="none"/><circle cx="9" cy="12" r="1.4" fill="currentColor" stroke="none"/><circle cx="15" cy="12" r="1.4" fill="currentColor" stroke="none"/><circle cx="9" cy="18" r="1.4" fill="currentColor" stroke="none"/><circle cx="15" cy="18" r="1.4" fill="currentColor" stroke="none"/>'
  };
  RF.icon = function (name, size, cls) {
    var body = P[name];
    if (!body) return '';
    if (body.charAt(0) !== '<') body = '<path d="' + body + '"/>';
    size = size || 16;
    return '<svg class="rf-ic ' + (cls || '') + '" width="' + size + '" height="' + size + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + body + '</svg>';
  };

  var ui = RF.ui = {};

  ui.dot = function (tone) { return '<span class="rf-dot t-' + esc(tone || 'idle') + '" aria-hidden="true"></span>'; };

  /* A metric value. Unavailable metrics never show a number: they show "n/a" and say why. */
  ui.metricValue = function (m) {
    if (m.available) return '<span class="rf-mv" data-key="' + esc(m.key) + '">' + esc(m.value) + '</span>';
    return '<span class="rf-na" data-key="' + esc(m.key) + '" title="' + esc(m.reason) + '" aria-label="Not available. ' + esc(m.reason) + '">n/a</span>';
  };
  ui.metricRow = function (m) {
    return '<div class="rf-metric' + (m.available ? '' : ' is-na') + '" data-rf="metric" data-key="' + esc(m.key) + '"><span class="rf-metric-l">' + esc(m.label) + '</span>' +
      (m.key === 'elapsed' ? '<span class="rf-mv" data-rf="elapsed" data-key="elapsed">' + esc(m.value) + '</span>' : ui.metricValue(m)) +
      (m.available ? (m.note ? '<span class="rf-metric-why">' + esc(m.note) + '</span>' : '') : '<span class="rf-metric-why">' + esc(m.reason) + '</span>') + '</div>';
  };
  ui.metrics = function (view, keys) {
    return view.metrics.filter(function (m) { return !keys || keys.indexOf(m.key) >= 0; }).map(ui.metricRow).join('');
  };

  /* A skill chip. Click opens the standard description popover (data-act="skill-info"). */
  ui.skillChip = function (s, o) {
    o = o || {};
    return '<button type="button" class="rf-skill' + (s.applied ? ' is-applied' : ' is-available') + (s.queued && !s.applied ? ' is-queued' : '') + '" data-rf="skill" data-act="skill-info" data-skill="' + esc(s.id) + '" aria-haspopup="dialog">' +
      (o.mono === false ? '' : '<span class="rf-skill-mono">' + esc(s.mono) + '</span>') + '<span class="rf-skill-name">' + esc(s.name) + '</span></button>';
  };
  ui.skillChips = function (view, which) {
    return view.skills.filter(function (s) { return which === 'applied' ? s.applied : (which === 'available' ? !s.applied : true); }).map(function (s) { return ui.skillChip(s); }).join('');
  };

  ui.modelChip = function (view) {
    var m = view.models;
    return '<button type="button" class="rf-model" data-rf="model" data-act="model-info" aria-haspopup="dialog"><span class="rf-model-n">' + esc(m.active.name) + '</span><span class="rf-model-r">writes</span></button>';
  };

  /* ---------- diffs ---------- */
  /* Long diff lines are clipped with an ellipsis; the full line stays available as a tooltip. */
  function tip(t) { return t && t.length > 52 ? ' title="' + esc(t) + '"' : ''; }
  function splitRows(lines) {
    var rows = [], i = 0;
    while (i < lines.length) {
      var k = lines[i][0];
      if (k === ' ') { rows.push([lines[i], lines[i]]); i++; continue; }
      var dels = [], adds = [];
      while (i < lines.length && lines[i][0] === '-') { dels.push(lines[i]); i++; }
      while (i < lines.length && lines[i][0] === '+') { adds.push(lines[i]); i++; }
      var n = Math.max(dels.length, adds.length);
      for (var j = 0; j < n; j++) rows.push([dels[j] || null, adds[j] || null]);
    }
    return rows;
  }
  /* opts: split (side by side), why (show the reason and skill chips), highlight (skill id: dim hunks that skill did not touch), only (hunk id) */
  ui.diff = function (file, opts) {
    opts = opts || {};
    var hl = opts.highlight || '';
    var out = '<div class="rf-diff' + (opts.split ? ' is-split' : '') + '" data-rf="diff" data-path="' + esc(file.path) + '">';
    out += '<div class="rf-diff-head"><span class="rf-diff-status s-' + esc(file.status) + '">' + (file.status === 'A' ? 'New' : 'Edited') + '</span><code>' + esc(file.path) + '</code>' +
      '<span class="rf-diff-stat"><b class="a">+' + file.add + '</b> <b class="d">−' + file.del + '</b></span>' + (file.complete === false ? '<span class="rf-diff-partial">unfinished</span>' : '') + '</div>';
    file.hunks.forEach(function (h) {
      if (opts.only && opts.only !== h.id) return;
      var on = hl && h.skills.indexOf(hl) >= 0, off = hl && !on;
      out += '<div class="rf-hunk' + (on ? ' is-hl' : '') + (off ? ' is-dim' : '') + '" data-hunk="' + esc(h.id) + '" data-skills="' + esc(h.skills.join(' ')) + '">';
      out += '<div class="rf-hunk-head">@@ line ' + h.start + ' · ' + esc(h.header) + '</div>';
      var o = h.start, n = h.start;
      if (opts.split) {
        out += '<div class="rf-split">';
        splitRows(h.lines).forEach(function (r) {
          var a = r[0], b = r[1];
          var ao = a ? (file.status === 'A' ? '' : o++) : '', bo = b ? n++ : '';
          if (a && a[0] === ' ') { /* context counts on both sides */ }
          out += '<div class="rf-sl ' + (a && a[0] === '-' ? 'del' : '') + '"><i>' + ao + '</i><code' + tip(a && a[1]) + '>' + esc(a ? a[1] : '') + '</code></div>';
          out += '<div class="rf-sl ' + (b && b[0] === '+' ? 'add' : '') + '"><i>' + bo + '</i><code' + tip(b && b[1]) + '>' + esc(b ? b[1] : '') + '</code></div>';
        });
        out += '</div>';
      } else {
        h.lines.forEach(function (l) {
          var kind = l[0] === '+' ? 'add' : (l[0] === '-' ? 'del' : 'ctx');
          var num = l[0] === '+' ? n++ : (l[0] === '-' ? o++ : (o++, n++));
          out += '<div class="rf-dl ' + kind + '"><i>' + (l[0] === '-' && file.status === 'A' ? '' : num) + '</i><b>' + (l[0] === ' ' ? '' : l[0]) + '</b><code' + tip(l[1]) + '>' + esc(l[1]) + '</code></div>';
        });
      }
      if (opts.why) {
        out += '<div class="rf-hunk-why"><span>' + esc(h.why) + '</span><span class="rf-hunk-skills">' + h.skills.map(function (id) {
          var s = (opts.view ? opts.view.skills : []).filter(function (x) { return x.id === id; })[0];
          return s ? '<button type="button" class="rf-skill is-applied sm" data-rf="skill" data-act="skill-info" data-skill="' + esc(s.id) + '"><span class="rf-skill-mono">' + esc(s.mono) + '</span></button>' : '';
        }).join('') + '</span></div>';
      }
      out += '</div>';
    });
    return out + '</div>';
  };
  ui.diffAll = function (view, opts) {
    opts = Object.assign({ view: view }, opts || {});
    var html = view.diff.files.map(function (f) { return ui.diff(f, opts); }).join('');
    if (view.diff.planned.length) html += '<div class="rf-diff-planned" data-rf="diff-planned">Planned, not written yet: ' + view.diff.planned.map(function (p) { return '<code>' + esc(p.path) + '</code>'; }).join(', ') + '</div>';
    return html;
  };

  /* ---------- checks ---------- */
  var CAND = { pass: 'Pass', fail: 'Fail', pending: 'Not run yet', not_run: 'Not run', na: 'n/a' };
  ui.testRows = function (view) {
    return '<div class="rf-tests" data-rf="tests">' + view.evidence.tests.map(function (t) {
      return '<div class="rf-test' + (t.proof ? ' is-proof' : '') + '"><code class="rf-test-n">' + esc(t.name) + '</code>' + (t.isNew ? '<span class="rf-tag">new</span>' : '') +
        '<span class="rf-test-b s-' + esc(t.base) + '" title="' + esc(t.baseMessage) + '">main: ' + esc(t.base === 'na' ? 'did not exist' : CAND[t.base] || t.base) + '</span>' +
        '<span class="rf-test-c s-' + esc(t.candidate) + '">candidate: ' + esc(CAND[t.candidate]) + '</span></div>';
    }).join('') + '</div>';
  };

  ui.checklist = function (d) {
    if (!d.checklist) return '';
    return '<ul class="rf-checklist" data-rf="checklist">' + d.checklist.map(function (c) {
      return '<li class="' + (c.ok ? 'ok' : 'no') + '">' + RF.icon(c.ok ? 'check' : 'x', 14) + '<b>' + esc(c.label) + '</b><span>' + esc(c.detail) + '</span></li>';
    }).join('') + '</ul>';
  };

  /* Decision options as buttons. data-act="answer" is handled by the kernel. */
  ui.options = function (d) {
    return '<div class="rf-options" role="group" aria-label="Options">' + d.options.map(function (o) {
      var chosen = d.answered === o.id;
      return '<button type="button" class="rf-opt' + (o.recommended ? ' is-rec' : '') + (chosen ? ' is-chosen' : '') + '" data-rf="option" data-act="answer" data-decision="' + esc(d.id) + '" data-option="' + esc(o.id) + '" aria-pressed="' + chosen + '">' +
        '<span class="rf-opt-l">' + esc(o.label) + (o.recommended ? '<em>recommended</em>' : '') + '</span><span class="rf-opt-h">' + esc(o.hint) + '</span></button>';
    }).join('') + '</div>' + (d.answered ? '<p class="rf-answered" data-rf="answered">' + esc(d.answeredOption.consequence) + ' <button type="button" class="rf-linkbtn" data-act="unanswer" data-decision="' + esc(d.id) + '">Undo</button></p>' : '');
  };

  ui.stepsList = function (view) {
    return '<ol class="rf-steps" data-rf="steps">' + view.steps.map(function (s) {
      return '<li class="s-' + s.state + '" data-step="' + s.n + '"><span class="rf-step-n">' + s.n + '</span><span class="rf-step-l">' + esc(s.label) + '</span><span class="rf-step-note">' + esc(s.note) + '</span></li>';
    }).join('') + '</ol>';
  };

  ui.chatThread = function (view, o) {
    o = o || {};
    var msgs = o.last ? view.chat.messages.slice(-o.last) : view.chat.messages;
    return '<div class="rf-thread" data-rf="chat-thread">' + msgs.map(function (m) {
      return '<div class="rf-msg from-' + m.who + '"><span class="rf-msg-w">' + (m.who === 'you' ? 'You' : 'RockFlow') + ' <time>' + esc(m.at) + '</time></span><p>' + esc(m.text) + '</p></div>';
    }).join('') + '</div>';
  };
  ui.chatForm = function (placeholder) {
    return '<form class="rf-chatform" data-act="chat-form" autocomplete="off"><input name="msg" type="text" placeholder="' + esc(placeholder || 'Ask or tell RockFlow something') + '" aria-label="Message"><button type="submit" class="rf-sendbtn" aria-label="Send">' + RF.icon('send', 15) + '</button></form>';
  };

  ui.statusChip = function (view) {
    return '<span class="rf-status t-' + view.tone + '" data-rf="status">' + ui.dot(view.tone) + esc(view.run.statusLabel) + '</span>';
  };
  ui.elapsed = function (view) { return '<span data-rf="elapsed">' + esc(view.run.elapsedText) + '</span>'; };
  ui.unavailable = function (reason) { return '<span class="rf-na" title="' + esc(reason) + '">n/a</span>'; };
})(typeof window !== 'undefined' ? window : globalThis);
