#!/usr/bin/env node
/* Contract check for a concept (or all of them).
   node tools/check.js c05            human-readable report, exit 1 on any FAIL
   node tools/check.js c05 --json     machine-readable
   node tools/check.js all            every concept found in src/concepts
   It mounts the concept in every scenario at 1440x900 and 1100x720 and checks the contract in CONTRACT.md:
   no console errors; model, applied skills, decision and status visible at load; a skill opens its description;
   the evidence trigger opens an evidence view; scenario switching leaves no stale status; pop-out (when declared) opens a
   real window and also degrades to a labelled in-app window; static (thumbnail) mount works. */
'use strict';
const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');
const { chromium } = require('playwright');

const ROOT = path.resolve(__dirname, '..');
const VIEWPORTS = [[1440, 900], [1100, 720]];
const SCENARIOS = ['running', 'interrupted', 'ready'];
const STATUS = { running: 'Running', interrupted: 'Interrupted', ready: 'Candidate ready' };

const IN_PAGE = `
(() => {
  const L = window.__lab; const frame = L.frame; const sr = frame.shadowRoot; const shell = L.shell(); if (!shell) return false; const app = shell.querySelector('.rf-app');
  function vis(el) {
    const r = el.getBoundingClientRect(); if (r.width < 2 || r.height < 2) return false;
    let p = el;
    while (p && p !== shell) { const c = getComputedStyle(p); if (c.display === 'none' || c.visibility === 'hidden' || parseFloat(c.opacity) < 0.1) return false; p = p.parentElement || (p.getRootNode() && p.getRootNode().host); }
    const fr = frame.getBoundingClientRect();
    /* judge the part of the element that is inside the frame, so a tall scrolling view whose centre is below the fold still counts */
    const l = Math.max(r.left, fr.left), rt = Math.min(r.right, fr.right), t = Math.max(r.top, fr.top), bt = Math.min(r.bottom, fr.bottom);
    if (rt - l < 2 || bt - t < 2) return false;
    const cx = (l + rt) / 2, cy = (t + bt) / 2;
    const top = sr.elementFromPoint(cx, cy); return !!top && (el === top || el.contains(top) || top.contains(el));
  }
  function anyVis(sel) { return Array.from(sr.querySelectorAll(sel)).filter(vis); }
  window.__chk = { vis, anyVis, shell, app, sr, frame };
  return true;
})()`;

async function load(browser, built, id, s, w, h, extra, init) {
  const ctx = await browser.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: 1 });
  const page = await ctx.newPage();
  if (init) await page.addInitScript(init);
  const errs = [];
  page.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()); });
  page.on('pageerror', (e) => errs.push('pageerror: ' + e.message));
  await page.goto('file://' + built + '?c=' + id + '&s=' + s + '&w=' + w + '&h=' + h + '&frozen=1' + (extra || ''));
  await page.waitForFunction(() => window.__lab && window.__lab.ready);
  await page.waitForTimeout(200);
  await page.evaluate(IN_PAGE);
  return { ctx, page, errs };
}

async function checkConcept(browser, id) {
  const results = [];
  const add = (name, ok, detail, sev) => results.push({ name, ok: !!ok, detail: detail || '', severity: ok ? 'pass' : (sev || 'error') });
  const built = execFileSync('node', [path.join(__dirname, 'build.js'), '--dev', id], { encoding: 'utf8' }).trim().split('\n').pop();
  let def = null; let missing = false;
  for (const [w, h] of VIEWPORTS) {
    for (const s of SCENARIOS) {
      const tag = `[${w}x${h} ${s}] `;
      const { ctx, page, errs } = await load(browser, built, id, s, w, h);
      try {
        const reg = await page.evaluate((i) => ({ ok: !!window.RF.byId[i], errors: window.RF.registerErrors }), id);
        if (!reg.ok) { add(tag + 'registered', false, 'not registered. ' + JSON.stringify(reg.errors)); missing = true; await ctx.close(); continue; }
        if (!def) def = await page.evaluate((i) => { const d = window.RF.byId[i]; return { popout: !!d.popout, name: d.name }; }, id);
        const v = await page.evaluate(() => { const v = window.RF.store.view(); return { question: v.decision.question, options: v.decision.options.map((o) => o.label), contributes: v.skills[0].contributes, status: v.run.statusLabel }; });
        const probe = await page.evaluate(() => {
          const { anyVis } = window.__chk;
          const text = (els) => els.map((e) => e.textContent || '').join(' ').replace(/\s+/g, ' ');
          return {
            model: anyVis('[data-rf="model"]').length, skills: anyVis('[data-rf="skill"]').length, decision: anyVis('[data-rf="decision"]').length, decisionText: text(anyVis('[data-rf="decision"]')),
            status: anyVis('[data-rf="status"]').length, statusText: text(anyVis('[data-rf="status"]')), evidence: anyVis('[data-rf-open="evidence"]').length,
            elapsed: anyVis('[data-rf="elapsed"]').length, step: anyVis('[data-rf="step"]').length, modelText: text(anyVis('[data-rf="model"]'))
          };
        });
        add(tag + 'model visible at load', probe.model > 0 && /Meridian|Ember|Quill/.test(probe.modelText), probe.model ? 'text: ' + probe.modelText.slice(0, 60) : 'no visible [data-rf="model"]');
        add(tag + 'applied skills visible at load', probe.skills > 0, 'visible [data-rf="skill"]: ' + probe.skills);
        add(tag + 'decision visible at load', probe.decision > 0, 'no visible [data-rf="decision"]');
        const dt = probe.decisionText.toLowerCase();
        const dOk = dt.includes(v.question.slice(0, 18).toLowerCase()) || v.options.some((o) => dt.includes(o.toLowerCase()));
        add(tag + 'decision names what needs me', probe.decision > 0 && dOk, 'text: ' + probe.decisionText.slice(0, 90), 'warn');
        add(tag + 'status visible and correct', probe.status > 0 && probe.statusText.includes(v.status), 'wanted "' + v.status + '", saw "' + probe.statusText.slice(0, 50) + '"');
        add(tag + 'evidence trigger visible at load', probe.evidence > 0, 'no visible [data-rf-open="evidence"]');
        add(tag + 'elapsed time shown', probe.elapsed > 0, 'no visible [data-rf="elapsed"]', 'warn');
        add(tag + 'current/last step shown', probe.step > 0, 'no visible [data-rf="step"]', 'warn');

        // skill description
        const sk = page.locator('[data-act="skill-info"]:visible').first();
        if (await sk.count()) {
          await sk.click({ timeout: 3000 }).catch(() => {});
          await page.waitForTimeout(200);
          const d = await page.evaluate((c) => { const { anyVis } = window.__chk; const els = anyVis('[data-rf="skill-desc"]'); return { n: els.length, txt: els.map((e) => e.textContent).join(' ').replace(/\s+/g, ' ') }; }, v.contributes);
          add(tag + 'skill opens its description', d.n > 0 && d.txt.includes(v.contributes.slice(0, 24)), d.n ? 'description lacks the contributes text' : 'no visible [data-rf="skill-desc"] after click');
          await page.keyboard.press('Escape'); await page.waitForTimeout(100);
        } else add(tag + 'skill opens its description', false, 'no visible [data-act="skill-info"] to click');

        // evidence
        const ev = page.locator('[data-rf-open="evidence"]:visible').first();
        if (await ev.count()) {
          await ev.click({ timeout: 3000 }).catch(() => {});
          await page.waitForTimeout(350);
          const e = await page.evaluate(() => { const { anyVis } = window.__chk; const els = anyVis('[data-rf="evidence-view"]'); return { n: els.length, txt: els.map((x) => x.textContent).join(' ').replace(/\s+/g, ' ') }; });
          add(tag + 'evidence opens', e.n > 0 && /rebook|waitlist|check|test/i.test(e.txt), e.n ? 'evidence text has no recognisable content: ' + e.txt.slice(0, 80) : 'no visible [data-rf="evidence-view"] after click');
          if (s !== 'ready') add(tag + 'evidence is honest about what is missing', /not run|not yet|n\/a|unavailable|pending|unfinished|partial|half|not recorded|never|stopped|waiting|no result/i.test(e.txt), 'no wording that admits missing/partial results', 'warn');
        } else add(tag + 'evidence opens', false, 'no visible [data-rf-open="evidence"] to click');

        // layout sanity
        const lay = await page.evaluate(() => {
          const { app, shell, sr } = window.__chk;
          let small = 0, total = 0, sample = [];
          const walker = document.createTreeWalker(app, NodeFilter.SHOW_TEXT);
          let n; while ((n = walker.nextNode())) {
            if (!n.textContent.trim()) continue; const el = n.parentElement; if (!el) continue; const r = el.getBoundingClientRect(); if (r.width < 2) continue;
            const c = getComputedStyle(el); if (c.visibility === 'hidden' || c.display === 'none') continue; total++;
            if (parseFloat(c.fontSize) < 11) { small++; if (sample.length < 3) sample.push(n.textContent.trim().slice(0, 24) + ' ' + c.fontSize); }
          }
          return { sw: app.scrollWidth - app.clientWidth, sh: app.scrollHeight - app.clientHeight, small, total, sample };
        });
        add(tag + 'content fits the frame (no clipped overflow)', lay.sw <= 2 && lay.sh <= 2, 'app overflows by ' + lay.sw + 'px wide, ' + lay.sh + 'px tall', 'warn');
        add(tag + 'text is at least 11px', lay.small === 0, lay.small + ' of ' + lay.total + ' text nodes under 11px, e.g. ' + lay.sample.join(' | '), 'warn');

        // scenario switching leaves nothing stale
        const other = SCENARIOS[(SCENARIOS.indexOf(s) + 1) % 3];
        await page.keyboard.press('Escape');
        await page.evaluate((o) => window.__lab.setScenario(o), other);
        await page.waitForTimeout(200);
        const st = await page.evaluate(() => { const { anyVis } = window.__chk; return anyVis('[data-rf="status"]').map((e) => e.textContent).join(' '); });
        add(tag + 'switching to ' + other + ' updates the status', st.includes(STATUS[other]), 'saw "' + st.slice(0, 50) + '"');

        // pop-out: real window and in-app fallback
        if (def && def.popout && s === 'ready' && w === 1440) {
          const trig = page.locator('[data-rf-open="popout"]:visible').first();
          if (!(await trig.count())) add(tag + 'pop-out trigger visible', false, 'concept declares popout:true but shows no [data-rf-open="popout"]');
          else {
            const pp = ctx.waitForEvent('page', { timeout: 4000 }).catch(() => null);
            await trig.click({ timeout: 3000 }).catch(() => {});
            const popup = await pp;
            if (!popup) add(tag + 'pop-out opens a real window', false, 'no second browser window opened');
            else {
              await popup.waitForTimeout(400);
              const info = await popup.evaluate(() => { const h = document.body.firstElementChild; const sr = h && h.shadowRoot; const t = sr ? sr.textContent.replace(/\s+/g, ' ') : ''; return { t, label: !!(sr && sr.querySelector('[data-rf="popout-label"]')) }; });
              add(tag + 'pop-out opens a real window', info.label && /rebook|waitlist|check|test/i.test(info.t), 'popup text: ' + info.t.slice(0, 100));
              await popup.close().catch(() => {});
            }
          }
        }
      } catch (e) {
        add(tag + 'ran without throwing', false, String(e && e.message || e).slice(0, 200));
      }
      const real = errs.filter((e) => !/Failed to load resource/.test(e));
      add(tag + 'no console or page errors', real.length === 0, real.slice(0, 3).join(' || '));
      await ctx.close();
    }
  }
  if (missing) return results;
  // pop-out fallback (window.open blocked) at one setting
  if (def && def.popout) {
    const { ctx, page, errs } = await load(browser, built, id, 'ready', 1440, 900, '', 'window.open = () => null;');
    try {
      const trig = page.locator('[data-rf-open="popout"]:visible').first();
      if (await trig.count()) {
        await trig.click({ timeout: 3000 }).catch(() => {}); await page.waitForTimeout(400);
        const f = await page.evaluate(() => { const { anyVis } = window.__chk; const l = anyVis('[data-rf="popout-fallback-label"]'); return { n: l.length, t: l.map((x) => x.textContent).join(' ') }; });
        add('[fallback] blocked pop-out falls back to a labelled in-app window', f.n > 0 && /simulated/i.test(f.t), f.n ? 'label: ' + f.t : 'no visible [data-rf="popout-fallback-label"]');
      } else add('[fallback] blocked pop-out falls back to a labelled in-app window', false, 'trigger not visible');
    } catch (e) { add('[fallback] ran', false, String(e.message).slice(0, 160)); }
    await ctx.close();
  }
  // static (thumbnail) mount
  {
    const { ctx, page, errs } = await load(browser, built, id, 'running', 1440, 900, '&static=1');
    const real = errs.filter((e) => !/Failed to load resource/.test(e));
    const filled = await page.evaluate(() => window.__chk.app.children.length > 0 && window.__chk.app.getBoundingClientRect().width > 100);
    add('[static] thumbnail mode mounts without errors', real.length === 0 && filled, real.join(' || ') || (filled ? '' : 'app is empty'));
    await ctx.close();
  }
  // live clock ticks while running (unfrozen)
  {
    const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    const page = await ctx.newPage();
    await page.goto('file://' + built + '?c=' + id + '&s=running&w=1440&h=900&frozen=0');
    await page.waitForFunction(() => window.__lab && window.__lab.ready);
    await page.evaluate(IN_PAGE);
    const t0 = await page.evaluate(() => window.__chk.anyVis('[data-rf="elapsed"]').map((e) => e.textContent).join('|'));
    await page.waitForTimeout(2300);
    const t1 = await page.evaluate(() => window.__chk.anyVis('[data-rf="elapsed"]').map((e) => e.textContent).join('|'));
    add('[live] the running clock ticks', !!t0 && t0 !== t1, t0 + ' -> ' + t1, 'warn');
    await ctx.close();
  }
  return results;
}

(async () => {
  const target = process.argv[2];
  if (!target) { console.error('usage: check.js <conceptId|all> [--json]'); process.exit(2); }
  let ids = [target];
  if (target === 'all') ids = fs.readdirSync(path.join(ROOT, 'src', 'concepts')).filter((f) => /^c\d\d-.*\.js$/.test(f)).map((f) => f.slice(0, 3));
  const json = process.argv.includes('--json');
  const browser = await chromium.launch();
  const all = {}; let fail = 0, warn = 0;
  for (const id of ids) {
    const r = await checkConcept(browser, id); all[id] = r;
    const f = r.filter((x) => x.severity === 'error'), w = r.filter((x) => x.severity === 'warn');
    fail += f.length; warn += w.length;
    if (!json) {
      console.log('== ' + id + ': ' + r.filter((x) => x.ok).length + ' pass, ' + w.length + ' warn, ' + f.length + ' FAIL');
      const seen = new Set();
      r.filter((x) => !x.ok).forEach((x) => { const k = x.name.replace(/^\[[^\]]*\]\s*/, '') + x.detail; if (seen.has(k)) return; seen.add(k); console.log('  ' + (x.severity === 'error' ? 'FAIL ' : 'warn ') + x.name + (x.detail ? ' :: ' + x.detail : '')); });
    }
  }
  await browser.close();
  if (json) console.log(JSON.stringify({ results: all, fail, warn }, null, 1));
  else console.log('\nTOTAL: ' + fail + ' FAIL, ' + warn + ' warn');
  process.exit(fail ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
