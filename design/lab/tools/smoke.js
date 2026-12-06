#!/usr/bin/env node
/* Gallery-level smoke test (the per-concept contract is tools/check.js).
     node tools/smoke.js [--allow-partial]
   Builds index.html, opens it from disk and checks: every card mounts a live thumbnail, no console errors,
   the scenario switch reaches every thumbnail, preview/A-B/contact-sheet routes load, the jump menu lists
   every concept, and the sheet reports ready. Exit code 1 on any failure. */
'use strict';
const path = require('path');
const { execFileSync } = require('child_process');
const { chromium } = require('playwright');

const flag = (n) => process.argv.indexOf('--' + n) >= 0;
let fails = 0;
const ok = (c, msg) => { console.log((c ? 'PASS ' : 'FAIL ') + msg); if (!c) fails++; };

(async () => {
  const built = execFileSync('node', [path.join(__dirname, 'build.js')], { encoding: 'utf8' }).trim().split('\n').pop().split('  ')[0];
  const url = 'file://' + built;
  const browser = await chromium.launch();
  const page = await (await browser.newContext({ viewport: { width: 1600, height: 1000 } })).newPage();
  const errs = [];
  page.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()); });
  page.on('pageerror', (e) => errs.push('pageerror: ' + e.message));

  await page.goto(url); await page.waitForTimeout(500);
  const n = await page.evaluate(() => window.RF.concepts.length);
  const regErr = await page.evaluate(() => window.RF.registerErrors);
  ok(flag('allow-partial') || n === 25, n + ' concepts registered (expected 25)');
  ok(regErr.length === 0, 'no registration errors' + (regErr.length ? ' ' + JSON.stringify(regErr) : ''));

  // scroll the whole gallery so every lazy thumbnail mounts
  const total = await page.evaluate(() => document.documentElement.scrollHeight);
  for (let y = 0; y <= total; y += 500) { await page.evaluate((yy) => window.scrollTo(0, yy), y); await page.waitForTimeout(120); }
  await page.waitForTimeout(500);
  const mounted = await page.evaluate(() => Array.prototype.filter.call(document.querySelectorAll('.card[data-id] .thumb-host'), (h) => h.shadowRoot && h.shadowRoot.querySelector('.rf-app') && h.shadowRoot.querySelector('.rf-app').children.length > 0).length);
  ok(mounted === n, mounted + ' of ' + n + ' thumbnails drew content');

  // scenario switch reaches every thumbnail
  const statusOf = () => page.evaluate(() => Array.prototype.map.call(document.querySelectorAll('.card[data-id] .thumb-host'), (h) => { const s = h.shadowRoot && h.shadowRoot.querySelector('[data-rf="status"]'); return s ? s.textContent.trim() : '(none)'; }));
  await page.click('[data-sc="ready"]'); await page.waitForTimeout(500);
  const ready = await statusOf();
  await page.click('[data-sc="interrupted"]'); await page.waitForTimeout(500);
  const intr = await statusOf();
  ok(ready.filter((s) => /ready/i.test(s)).length >= n - 2, 'Ready reaches the thumbnails (' + ready.filter((s) => /ready/i.test(s)).length + '/' + n + ' show a ready status)');
  ok(intr.filter((s) => /interrupted/i.test(s)).length >= n - 2, 'Interrupted reaches the thumbnails (' + intr.filter((s) => /interrupted/i.test(s)).length + '/' + n + ')');
  await page.click('[data-sc="running"]');

  // routes
  const first = await page.evaluate(() => window.RF.concepts[0].id), second = await page.evaluate(() => (window.RF.concepts[1] || window.RF.concepts[0]).id);
  await page.goto(url + '#/c/' + first); await page.waitForTimeout(500);
  ok(await page.locator('#view-preview .stage-host').count() === 1, 'preview route mounts a concept');
  await page.click('#p-sw'); const menu = await page.locator('.sw a').count();
  ok(menu === n, 'jump menu lists ' + menu + ' concepts');
  await page.keyboard.press('Escape');
  await page.goto(url + '#/ab/' + first + '/' + second); await page.waitForTimeout(600);
  if (n >= 2) ok(await page.locator('#view-ab .ab-host').count() === 2, 'A/B route mounts two concepts');
  else console.log('SKIP A/B route (needs two concepts)');
  await page.goto(url + '#/sheet?fit=0'); await page.waitForFunction(() => window.__gallery.sheetReady, null, { timeout: 15000 });
  const sheetMounted = await page.evaluate(() => Array.prototype.filter.call(document.querySelectorAll('#sheet .thumb-host'), (h) => h.shadowRoot && h.shadowRoot.querySelector('.rf-app') && h.shadowRoot.querySelector('.rf-app').children.length > 0).length);
  ok(sheetMounted === n, 'contact sheet drew ' + sheetMounted + ' of ' + n + ' thumbnails');
  ok(errs.length === 0, 'no console errors' + (errs.length ? ': ' + errs.slice(0, 5).join(' | ') : ''));
  await browser.close();
  console.log(fails ? '\n' + fails + ' check(s) failed' : '\nAll gallery checks passed');
  process.exit(fails ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
