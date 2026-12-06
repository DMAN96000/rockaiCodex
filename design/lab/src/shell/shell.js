/* RockFlow Design Lab gallery shell.
   Routes (hash):  #/                    gallery
                   #/c/c05               full-size interactive preview   ?vp=1440x900|1100x720|fill  ?s=running|interrupted|ready  ?info=0
                   #/ab/c05/c12          A/B side by side                ?vp=1440x900|1100x720
                   #/sheet               contact sheet of all 25         ?s=...  ?fit=0 (natural 3380px width, used by the export tool)
   Everything on screen is a simulation. No model is called and no project is changed. */
(function () {
  'use strict';
  var RF = window.RF, store = RF.store, esc = RF.esc;
  var D = RF.data;
  var VPS = { '1440x900': { w: 1440, h: 900, label: '1440 × 900' }, '1100x720': { w: 1100, h: 720, label: '1100 × 720' }, fill: { w: 0, h: 0, label: 'Fill window' } };
  var SCEN = ['running', 'interrupted', 'ready'];
  var els = {}, mounts = [], disposers = [], io = null, ro = null;
  var st = { vp: '1440x900', actual: false, info: true, pickA: null, pickB: null, route: null };

  function $(id) { return document.getElementById(id); }
  function h(tag, attrs, html) {
    var e = document.createElement(tag);
    if (attrs) Object.keys(attrs).forEach(function (k) { if (k === 'class') e.className = attrs[k]; else if (attrs[k] !== false && attrs[k] !== null && attrs[k] !== undefined) e.setAttribute(k, attrs[k] === true ? '' : attrs[k]); });
    if (html !== undefined) e.innerHTML = html;
    return e;
  }
  function famOf(id) { return RF.families.filter(function (f) { return f.id === id; })[0]; }
  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function cid(n) { return 'c' + pad(n); }
  function scLabel(sc) { return D.scenarios[sc].label; }

  /* ---------- hash routing ---------- */
  function parseHash() {
    var raw = (location.hash || '').replace(/^#/, ''), q = {}, qi = raw.indexOf('?');
    if (qi >= 0) { raw.slice(qi + 1).split('&').forEach(function (kv) { var p = kv.split('='); if (p[0]) q[decodeURIComponent(p[0])] = decodeURIComponent(p[1] || ''); }); raw = raw.slice(0, qi); }
    return { p: raw.split('/').filter(Boolean), q: q };
  }
  function setHash(path, q, replace) {
    var s = '#/' + path + (q && Object.keys(q).length ? '?' + Object.keys(q).map(function (k) { return k + '=' + encodeURIComponent(q[k]); }).join('&') : '');
    if (replace) history.replaceState(null, '', s); else location.hash = s;
  }
  function curQuery() { var o = {}; if (st.vp !== '1440x900') o.vp = st.vp; if (!st.info) o.info = '0'; return o; }

  /* ---------- mounting helpers ---------- */
  function clearMounts() {
    if (io) { io.disconnect(); io = null; }
    if (ro) { ro.disconnect(); ro = null; }
    mounts.forEach(function (m) { try { m.dispose(); } catch (e) { /* ignore */ } });
    mounts = [];
    disposers.forEach(function (f) { try { f(); } catch (e) { /* ignore */ } });
    disposers = [];
  }
  function mountInto(def, host, opts) {
    var m = RF.mount(def, host, opts);
    mounts.push(m);
    return m;
  }
  function hostBox(parent, w, h2, scale) {
    var host = h('div', { class: 'thumb-host' });
    host.style.width = w + 'px'; host.style.height = h2 + 'px';
    host.style.transform = 'scale(' + scale + ')';
    parent.appendChild(host);
    return host;
  }

  /* ---------- top bar ---------- */
  function buildBar() {
    var bar = els.bar;
    bar.innerHTML = '<a class="b-brand" href="#/" data-nav="gallery">RockFlow Design Lab<small>25 dashboard concepts · simulation only</small></a>' +
      '<a class="btn" href="#/" data-nav="gallery">Gallery</a>' +
      '<a class="btn" href="#/ab" data-nav="ab">Compare A/B</a>' +
      '<a class="btn" href="#/sheet" data-nav="sheet">Contact sheet</a>' +
      '<span class="b-sp"></span>' +
      '<span class="seg-l">Scenario</span>' +
      '<div class="seg" role="radiogroup" aria-label="Scenario for every concept">' + SCEN.map(function (s) { return '<button type="button" role="radio" data-sc="' + s + '" aria-checked="false">' + scLabel(s) + '</button>'; }).join('') + '</div>' +
      '<button type="button" class="btn" id="b-reset" title="Clear simulated answers, queued skills and chat messages">Reset demo</button>';
    bar.addEventListener('click', function (e) {
      var b = e.target.closest && e.target.closest('[data-sc]');
      if (b) { store.setScenario(b.getAttribute('data-sc')); return; }
      if (e.target.id === 'b-reset') { store.resetDemo(); return; }
    });
    syncBar();
    store.subscribe(syncBar);
  }
  function syncBar() {
    Array.prototype.forEach.call(els.bar.querySelectorAll('[data-sc]'), function (b) { b.setAttribute('aria-checked', b.getAttribute('data-sc') === store.scenario ? 'true' : 'false'); });
    var r = st.route && st.route.p[0];
    Array.prototype.forEach.call(els.bar.querySelectorAll('[data-nav]'), function (a) {
      var k = a.getAttribute('data-nav'), on = (k === 'gallery' && (!r || r === 'c')) && a.classList.contains('btn') || (k === r);
      a.classList.toggle('on', !!on && a.classList.contains('btn'));
    });
  }

  /* ---------- gallery ---------- */
  function cardHtml(def) {
    var fam = famOf(def.family);
    return '<article class="card" style="--acc:' + esc(def.accent) + '" data-id="' + def.id + '">' +
      '<a class="thumb" href="#/c/' + def.id + '" aria-label="Open ' + esc(def.name) + ' full size"><div class="thumb-in"><div class="thumb-ph">Loading preview…</div></div></a>' +
      '<div class="meta"><div class="meta-top"><span class="num">' + pad(def.n) + '</span><h3>' + esc(def.name) + '</h3>' + (def.popout ? '<span class="badge" title="Opens a real second browser window when the browser allows it">pop-out</span>' : '') + '</div>' +
      '<p class="one">' + esc(def.oneLine) + '</p>' +
      '<div class="acts"><a href="#/c/' + def.id + '">Open full size</a><span class="sp"></span><button type="button" data-pick="' + def.id + '" aria-pressed="false" title="Choose for A/B comparison">Compare</button></div></div></article>';
  }
  function stubHtml(n) {
    return '<article class="card stub"><div class="thumb"><div class="thumb-in">Concept ' + pad(n) + ' is not built</div></div><div class="meta"><div class="meta-top"><span class="num">' + pad(n) + '</span><h3>Not available</h3></div><p class="one">This concept did not register. See the notice at the top of the page.</p></div></article>';
  }
  function renderGallery() {
    var v = els.gallery; v.innerHTML = '';
    var wrap = h('div', { class: 'g-wrap' });
    var errs = RF.registerErrors.length ? '<p class="note" role="alert">Some concepts failed to register: ' + esc(RF.registerErrors.map(function (e) { return e.id + ' (' + e.problems.join(', ') + ')'; }).join('; ')) + '</p>' : '';
    wrap.innerHTML = '<div class="g-intro"><div><h1>Twenty-five ways RockFlow could be organised</h1>' +
      '<p>Every concept shows the same fictional project, the same run and the same pending decision, so you can compare how each one works, not only how it looks. Click a card to use it at full size.</p>' +
      '<p class="note">Everything here is simulated: no model is called, nothing is merged or saved. Metrics that were not recorded say so instead of showing zero.</p>' + errs + '</div>' +
      '<div class="g-how"><b>Things to try</b><ol><li>Switch <b>Running · Interrupted · Ready</b> at the top. Every thumbnail follows.</li><li>Open any concept and find the model, the applied skills, the evidence and the decision that needs you.</li><li>Press <b>Compare</b> on two cards, then <b>Open A/B</b>.</li><li>Concepts marked <b>pop-out</b> open a real second window when the browser allows it.</li></ol></div></div>';
    RF.families.forEach(function (f) {
      var sec = h('section', { class: 'g-fam', 'aria-label': f.name });
      sec.innerHTML = '<div class="g-fam-h"><span class="g-fam-n">' + f.n + '</span><div><h2>' + esc(f.name) + '</h2><p>' + esc(f.blurb) + '</p></div></div>';
      var grid = h('div', { class: 'g-grid' });
      for (var i = 0; i < 5; i++) {
        var n = (f.n - 1) * 5 + 1 + i, def = RF.byId[cid(n)];
        grid.insertAdjacentHTML('beforeend', def ? cardHtml(def) : stubHtml(n));
      }
      sec.appendChild(grid); wrap.appendChild(sec);
    });
    wrap.insertAdjacentHTML('beforeend', '<div class="g-foot">Thumbnails are live, frozen miniatures of each concept. Fonts are the system fonts of your machine, so spacing can differ slightly from the exported PNGs. The exported contact sheet and top-five screenshots are in the <code>exports</code> folder next to this file.</div>');
    v.appendChild(wrap);

    wrap.addEventListener('click', function (e) {
      var b = e.target.closest && e.target.closest('[data-pick]');
      if (!b) return;
      var id = b.getAttribute('data-pick');
      if (st.pickA === id) st.pickA = null; else if (st.pickB === id) st.pickB = null;
      else if (!st.pickA) st.pickA = id; else if (!st.pickB) st.pickB = id; else { st.pickA = st.pickB; st.pickB = id; }
      syncPicks();
    });

    var scaleEls = Array.prototype.slice.call(wrap.querySelectorAll('.thumb-in'));
    ro = new ResizeObserver(function () { scaleEls.forEach(function (el) { var host = el.querySelector('.thumb-host'); if (host) host.style.transform = 'scale(' + (el.clientWidth / 1440) + ')'; }); });
    scaleEls.forEach(function (el) { ro.observe(el); });
    io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (!en.isIntersecting) return;
        var card = en.target.closest('.card'), id = card && card.getAttribute('data-id'), def = id && RF.byId[id];
        io.unobserve(en.target);
        if (!def) return;
        var inner = en.target; inner.innerHTML = '';
        var host = hostBox(inner, 1440, 900, inner.clientWidth / 1440);
        mountInto(def, host, { static: true });
      });
    }, { rootMargin: '400px 0px' });
    scaleEls.forEach(function (el) { if (el.closest('.card') && el.closest('.card').getAttribute('data-id')) io.observe(el); });
    syncPicks();
  }
  function syncPicks() {
    Array.prototype.forEach.call(document.querySelectorAll('[data-pick]'), function (b) {
      var id = b.getAttribute('data-pick'), on = id === st.pickA || id === st.pickB;
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
      b.textContent = id === st.pickA ? 'Compare: A' : id === st.pickB ? 'Compare: B' : 'Compare';
    });
    var t = els.tray, a = st.pickA, b = st.pickB;
    if (!a && !b) { t.hidden = true; return; }
    t.hidden = false;
    var nm = function (id) { return id ? pad(RF.byId[id].n) + ' ' + esc(RF.byId[id].name) : 'pick a second concept'; };
    t.innerHTML = '<span><b>Compare</b></span><span class="slot ' + (a ? 'on' : '') + '">A: ' + nm(a) + '</span><span class="slot ' + (b ? 'on' : '') + '">B: ' + nm(b) + '</span>' +
      (a && b ? '<a class="btn on" href="#/ab/' + a + '/' + b + '">Open A/B</a>' : '') + '<button type="button" class="x" data-clear aria-label="Clear comparison">Clear</button>';
    t.querySelector('[data-clear]').onclick = function () { st.pickA = st.pickB = null; syncPicks(); };
  }

  /* ---------- preview ---------- */
  function neighbour(id, d) { var i = RF.concepts.map(function (c) { return c.id; }).indexOf(id); var n = RF.concepts.length; return RF.concepts[(i + d + n) % n].id; }
  function modulesHtml(def) {
    return '<table class="mod">' + RF.MODULE_KEYS.map(function (k) { return '<tr><th scope="row">' + esc(RF.MODULE_LABELS[k]) + '</th><td>' + esc(def.modules[k]) + '</td></tr>'; }).join('') + '</table>';
  }
  function aboutHtml(def) {
    var fam = famOf(def.family);
    return '<h2>' + pad(def.n) + ' · ' + esc(def.name) + '</h2><p class="note">' + esc(fam.name) + '</p><p>' + esc(def.oneLine) + '</p>' +
      '<h3>How it works</h3><p>' + esc(def.howItWorks) + '</p>' +
      '<h3>Try this</h3><ul>' + def.tryThis.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul>' +
      '<h3>Where each module lives</h3>' + modulesHtml(def) +
      '<h3>Makes easiest</h3><p>' + esc(def.bestFor) + '</p>' +
      '<h3>Tradeoff</h3><p>' + esc(def.tradeoff) + '</p>' +
      (def.popout ? '<h3>About the pop-out</h3><p>This concept can open a real second browser window from a click. Browsers and sandboxed viewers sometimes block that. When they do, an in-app window opens instead and says it is simulated.</p>' : '') +
      '<h3>Look</h3><div class="chips"><span>' + esc(def.visual) + '</span></div>';
  }
  function renderPreview(id, q) {
    var def = RF.byId[id], v = els.preview; v.innerHTML = '';
    if (!def) { v.innerHTML = '<div class="g-wrap"><p>Concept ' + esc(id) + ' is not available. <a href="#/">Back to the gallery</a>.</p></div>'; return; }
    if (q.vp && VPS[q.vp]) st.vp = q.vp;
    if (q.info === '0') st.info = false;
    var prev = neighbour(id, -1), next = neighbour(id, 1);
    var bar = h('div', { class: 'p-bar' });
    bar.innerHTML = '<a class="btn" href="#/">← Gallery</a>' +
      '<div class="p-title"><a class="nav" href="#/c/' + prev + '" title="Previous concept ( [ )" aria-label="Previous concept">‹</a><b>' + pad(def.n) + ' · ' + esc(def.name) + '</b><a class="nav" href="#/c/' + next + '" title="Next concept ( ] )" aria-label="Next concept">›</a></div>' +
      '<span class="rel"><button type="button" class="btn" id="p-sw" aria-expanded="false">Jump to…</button></span>' +
      '<span class="b-sp" style="flex:1"></span>' +
      '<div class="seg" role="radiogroup" aria-label="Window size">' + Object.keys(VPS).map(function (k) { return '<button type="button" role="radio" data-vp="' + k + '" aria-checked="' + (k === st.vp) + '">' + VPS[k].label + '</button>'; }).join('') + '</div>' +
      '<button type="button" class="btn" id="p-actual" aria-pressed="false">Actual size</button>' +
      '<button type="button" class="btn" id="p-clock" aria-pressed="false">Pause clock</button>' +
      '<a class="btn" href="#/ab/' + id + '/' + next + '">Compare with next</a>' +
      '<button type="button" class="btn" id="p-info" aria-pressed="' + st.info + '">About</button>';
    var one = h('div', { class: 'p-one' }, '<b>What is different:</b> ' + esc(def.oneLine));
    var body = h('div', { class: 'p-body' });
    var stage = h('div', { class: 'p-stage' });
    var box = h('div', { class: 'stage-box' }), host = h('div', { class: 'stage-host' }), cap = h('div', { class: 'stage-cap' });
    box.appendChild(host); stage.appendChild(box); stage.appendChild(cap);
    var about = h('aside', { class: 'p-about', 'aria-label': 'About this concept' }, aboutHtml(def)); about.hidden = !st.info;
    body.appendChild(stage); body.appendChild(about);
    v.appendChild(bar); v.appendChild(one); v.appendChild(body);

    store.setFrozen(false);
    var m = mountInto(def, host, { static: false });

    function layout() {
      var vp = VPS[st.vp], aw = stage.clientWidth - 28, ah = stage.clientHeight - 28 - 26;
      var w = vp.w || Math.max(640, Math.floor(aw)), hh = vp.h || Math.max(420, Math.floor(ah));
      var k = st.actual ? 1 : Math.min(1, aw / w, ah / hh);
      if (!st.actual && vp.w && k < 0.2) k = 0.2;
      host.style.width = w + 'px'; host.style.height = hh + 'px'; host.style.transform = 'scale(' + k + ')';
      box.style.width = Math.round(w * k) + 'px'; box.style.height = Math.round(hh * k) + 'px';
      cap.textContent = w + ' × ' + hh + (k < 0.995 ? ' shown at ' + Math.round(k * 100) + '%' : ' at actual size') + ' · simulation only';
    }
    layout();
    var r2 = new ResizeObserver(layout); r2.observe(stage); disposers.push(function () { r2.disconnect(); });

    bar.addEventListener('click', function (e) {
      var t = e.target, vpb = t.closest && t.closest('[data-vp]');
      if (vpb) { st.vp = vpb.getAttribute('data-vp'); Array.prototype.forEach.call(bar.querySelectorAll('[data-vp]'), function (b) { b.setAttribute('aria-checked', b === vpb ? 'true' : 'false'); }); layout(); setHash('c/' + id, curQuery(), true); return; }
      if (t.id === 'p-actual') { st.actual = !st.actual; t.setAttribute('aria-pressed', st.actual); layout(); return; }
      if (t.id === 'p-clock') { var fz = !store.frozen; store.setFrozen(fz); t.setAttribute('aria-pressed', fz); t.textContent = fz ? 'Resume clock' : 'Pause clock'; return; }
      if (t.id === 'p-info') { st.info = !st.info; about.hidden = !st.info; t.setAttribute('aria-pressed', st.info); layout(); setHash('c/' + id, curQuery(), true); return; }
      if (t.id === 'p-sw') { toggleSwitcher(t, id); return; }
    });
  }
  var swEl = null;
  function toggleSwitcher(btn, cur) {
    if (swEl) { swEl.remove(); swEl = null; btn.setAttribute('aria-expanded', 'false'); return; }
    swEl = h('div', { class: 'sw', role: 'menu' });
    var html = '';
    RF.families.forEach(function (f) {
      html += '<h4>' + f.n + ' · ' + esc(f.name) + '</h4>';
      RF.concepts.filter(function (c) { return c.family === f.id; }).forEach(function (c) { html += '<a role="menuitem" class="' + (c.id === cur ? 'cur' : '') + '" href="#/c/' + c.id + '">' + pad(c.n) + ' ' + esc(c.name) + '<small>' + esc(c.oneLine.length > 70 ? c.oneLine.slice(0, 68) + '…' : c.oneLine) + '</small></a>'; });
    });
    swEl.innerHTML = html; btn.parentNode.appendChild(swEl); btn.setAttribute('aria-expanded', 'true');
    var off = function (e) { if (swEl && !swEl.contains(e.target) && e.target !== btn) { swEl.remove(); swEl = null; btn.setAttribute('aria-expanded', 'false'); document.removeEventListener('pointerdown', off, true); } };
    document.addEventListener('pointerdown', off, true);
  }

  /* ---------- A/B ---------- */
  function renderAB(a, b, q) {
    var v = els.ab; v.innerHTML = '';
    if (q.vp && VPS[q.vp] && q.vp !== 'fill') st.vp = q.vp; if (st.vp === 'fill') st.vp = '1440x900';
    var ids = RF.concepts.map(function (c) { return c.id; });
    if (!RF.byId[a]) a = ids[0]; if (!RF.byId[b] || b === a) b = ids.filter(function (x) { return x !== a; })[0];
    if (!a || !b) { v.innerHTML = '<div class="g-wrap"><p>A/B needs two registered concepts. <a href="#/">Back to the gallery</a>.</p></div>'; return; }
    st.pickA = a; st.pickB = b;
    var wrap = h('div', { class: 'ab-wrap' });
    var opts = function (sel) { return RF.concepts.map(function (c) { return '<option value="' + c.id + '"' + (c.id === sel ? ' selected' : '') + '>' + pad(c.n) + ' ' + esc(c.name) + '</option>'; }).join(''); };
    wrap.innerHTML = '<div class="p-bar" style="margin:-16px -20px 14px;"><a class="btn" href="#/">← Gallery</a><b style="font-size:17px">Compare A and B</b><span style="flex:1"></span>' +
      '<div class="seg" role="radiogroup" aria-label="Window size">' + ['1440x900', '1100x720'].map(function (k) { return '<button type="button" role="radio" data-vp="' + k + '" aria-checked="' + (k === st.vp) + '">' + VPS[k].label + '</button>'; }).join('') + '</div>' +
      '<a class="btn" id="ab-swap" href="#/ab/' + b + '/' + a + '">Swap A and B</a></div>' +
      '<div class="ab-grid">' + [['A', a], ['B', b]].map(function (p) {
        return '<div class="ab-col" data-slot="' + p[0] + '"><div class="ab-head"><span class="slot">' + p[0] + '</span><select aria-label="Concept ' + p[0] + '" data-sel="' + p[0] + '">' + opts(p[1]) + '</select><a class="btn" style="background:var(--soft);color:var(--ink);border-color:var(--line)" href="#/c/' + p[1] + '">Full size</a></div>' +
          '<div class="ab-stage"><div class="ab-in"></div></div><div class="ab-meta"><p>' + esc(RF.byId[p[1]].oneLine) + '</p></div></div>';
      }).join('') + '</div>' + abTable(RF.byId[a], RF.byId[b]);
    v.appendChild(wrap);
    store.setFrozen(false);
    var hosts = [];
    Array.prototype.forEach.call(wrap.querySelectorAll('.ab-col'), function (col, i) {
      var def = RF.byId[i === 0 ? a : b], inner = col.querySelector('.ab-in'), stageEl = col.querySelector('.ab-stage');
      var host = h('div', { class: 'ab-host' }); inner.appendChild(host);
      mountInto(def, host, { static: false });
      hosts.push({ host: host, stage: stageEl });
    });
    function layout() {
      var vp = VPS[st.vp];
      hosts.forEach(function (o) {
        var cw = o.stage.parentNode.clientWidth, k = cw / vp.w;
        o.stage.style.width = cw + 'px'; o.stage.style.height = Math.round(vp.h * k) + 'px';
        o.host.style.width = vp.w + 'px'; o.host.style.height = vp.h + 'px'; o.host.style.transform = 'scale(' + k + ')';
      });
    }
    layout();
    var r2 = new ResizeObserver(layout); r2.observe(wrap); disposers.push(function () { r2.disconnect(); });
    wrap.addEventListener('change', function (e) {
      var s = e.target.getAttribute && e.target.getAttribute('data-sel');
      if (!s) return;
      var na = s === 'A' ? e.target.value : a, nb = s === 'B' ? e.target.value : b;
      if (na === nb) { e.target.value = s === 'A' ? a : b; return; }
      setHash('ab/' + na + '/' + nb, curQuery());
    });
    wrap.addEventListener('click', function (e) {
      var vpb = e.target.closest && e.target.closest('[data-vp]');
      if (vpb) { st.vp = vpb.getAttribute('data-vp'); Array.prototype.forEach.call(wrap.querySelectorAll('[data-vp]'), function (x) { x.setAttribute('aria-checked', x === vpb ? 'true' : 'false'); }); layout(); setHash('ab/' + a + '/' + b, curQuery(), true); }
    });
  }
  function abTable(A, B) {
    var rows = [['Family', famOf(A.family).name, famOf(B.family).name], ['What is different', A.oneLine, B.oneLine], ['How it works', A.howItWorks, B.howItWorks]]
      .concat(RF.MODULE_KEYS.map(function (k) { return [RF.MODULE_LABELS[k], A.modules[k], B.modules[k]]; }))
      .concat([['Makes easiest', A.bestFor, B.bestFor], ['Tradeoff', A.tradeoff, B.tradeoff]]);
    return '<table class="ab-table"><thead><tr><th></th><th>A · ' + pad(A.n) + ' ' + esc(A.name) + '</th><th>B · ' + pad(B.n) + ' ' + esc(B.name) + '</th></tr></thead><tbody>' +
      rows.map(function (r) { return '<tr><th scope="row">' + esc(r[0]) + '</th><td>' + esc(r[1]) + '</td><td>' + esc(r[2]) + '</td></tr>'; }).join('') + '</tbody></table>';
  }

  /* ---------- contact sheet ---------- */
  function renderSheet(q) {
    var v = els.sheet; v.innerHTML = '';
    store.setFrozen(true);
    var natural = q.fit === '0', W = 3380;
    if (natural) els.bar.hidden = true; /* the export tool wants the sheet alone, without the gallery bar */
    var vp = q.vp && VPS[q.vp] && q.vp !== 'fill' ? VPS[q.vp] : VPS['1440x900'], thH = Math.round(600 * vp.h / vp.w);
    var sizer = h('div', { class: 'sh-size' }), wrap = h('div', { class: 'sh-wrap', id: 'sheet' });
    var head = '<div class="sh-head"><h1>RockFlow Design Lab</h1><p>25 desktop dashboard concepts · same fictional project in all · scenario: <b>' + esc(scLabel(store.scenario)) + '</b> · laid out at ' + vp.w + ' × ' + vp.h + ' · simulation only</p></div>';
    var rows = RF.families.map(function (f) {
      var cells = '';
      for (var i = 0; i < 5; i++) {
        var n = (f.n - 1) * 5 + 1 + i, def = RF.byId[cid(n)];
        cells += def ? '<div class="sh-cell" data-id="' + def.id + '" style="--acc:' + esc(def.accent) + '"><div class="sh-thumb" style="height:' + thH + 'px"></div><div class="sh-cap"><span class="num">' + pad(def.n) + '</span><b>' + esc(def.name) + '</b><p>' + esc(def.oneLine) + '</p></div></div>' : '<div class="sh-cell"><div class="sh-thumb" style="height:' + thH + 'px"></div><div class="sh-cap"><b>' + pad(n) + ' not built</b></div></div>';
      }
      return '<div class="sh-row"><div class="sh-fam"><b>' + f.n + '</b><span>' + esc(f.name) + '</span><small>' + esc(f.blurb.split('.')[0]) + '.</small></div>' + cells + '</div>';
    }).join('');
    wrap.innerHTML = head + rows; sizer.appendChild(wrap); v.appendChild(sizer);
    Array.prototype.forEach.call(wrap.querySelectorAll('.sh-cell[data-id]'), function (cell) {
      var def = RF.byId[cell.getAttribute('data-id')], th = cell.querySelector('.sh-thumb');
      var host = h('div', { class: 'thumb-host' }); host.style.width = vp.w + 'px'; host.style.height = vp.h + 'px'; host.style.transform = 'scale(' + (600 / vp.w) + ')'; th.appendChild(host);
      mountInto(def, host, { static: true });
    });
    function fit() {
      var k = natural ? 1 : Math.min(1, (window.innerWidth - 4) / W);
      wrap.style.transformOrigin = '0 0'; wrap.style.transform = k === 1 ? 'none' : 'scale(' + k + ')';
      sizer.style.width = Math.round(W * k) + 'px'; sizer.style.height = Math.round(wrap.offsetHeight * k) + 'px';
    }
    fit();
    window.addEventListener('resize', fit); disposers.push(function () { window.removeEventListener('resize', fit); });
    window.__gallery.sheetReady = true;
  }

  /* ---------- router ---------- */
  function show(which) {
    ['gallery', 'preview', 'ab', 'sheet'].forEach(function (k) { els[k].hidden = k !== which; });
    els.tray.hidden = which !== 'gallery' || (!st.pickA && !st.pickB);
    els.bar.hidden = false;
    document.body.setAttribute('data-view', which);
  }
  function route() {
    var r = parseHash(); st.route = r;
    if (swEl) { swEl.remove(); swEl = null; }
    clearMounts();
    window.__gallery.sheetReady = false;
    if (r.q.s && D.scenarios[r.q.s]) store.setScenario(r.q.s);
    var p = r.p;
    if (p[0] === 'c' && p[1]) { show('preview'); renderPreview(p[1], r.q); window.scrollTo(0, 0); }
    else if (p[0] === 'ab') { show('ab'); renderAB(p[1] || st.pickA, p[2] || st.pickB, r.q); window.scrollTo(0, 0); }
    else if (p[0] === 'sheet') { show('sheet'); renderSheet(r.q); window.scrollTo(0, 0); }
    else { show('gallery'); store.setFrozen(true); renderGallery(); }
    syncBar();
    document.title = (p[0] === 'c' && RF.byId[p[1]] ? RF.byId[p[1]].name + ' · ' : '') + 'RockFlow Design Lab';
  }

  /* ---------- keyboard (only when focus is outside a concept) ---------- */
  document.addEventListener('keydown', function (e) {
    var ae = document.activeElement;
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    if (ae && (/^(INPUT|SELECT|TEXTAREA)$/.test(ae.tagName) || ae.classList.contains('stage-host') || ae.classList.contains('thumb-host') || ae.classList.contains('ab-in') || ae.closest && ae.closest('.stage-host,.ab-in'))) return;
    var r = st.route || parseHash(), p = r.p;
    if (e.key === '1' || e.key === '2' || e.key === '3') { store.setScenario(SCEN[+e.key - 1]); return; }
    if (p[0] === 'c' && p[1]) {
      if (e.key === '[') setHash('c/' + neighbour(p[1], -1), curQuery());
      else if (e.key === ']') setHash('c/' + neighbour(p[1], 1), curQuery());
      else if (e.key === 'Escape' || e.key === 'g') setHash('');
    } else if (p[0] && e.key === 'Escape') setHash('');
  });

  /* ---------- boot ---------- */
  window.__gallery = {
    sheetReady: false,
    go: function (hash) { location.hash = hash; },
    setScenario: function (s) { store.setScenario(s); },
    setFrozen: function (b) { store.setFrozen(b); },
    count: function () { return RF.concepts.length; }
  };
  els = { bar: $('bar'), gallery: $('view-gallery'), preview: $('view-preview'), ab: $('view-ab'), sheet: $('view-sheet'), tray: $('tray') };
  buildBar();
  window.addEventListener('hashchange', route);
  route();
})();
