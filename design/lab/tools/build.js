#!/usr/bin/env node
/* Build the RockFlow Design Lab.
     node tools/build.js                  -> index.html (the whole gallery, standalone, no network)
     node tools/build.js --dev c05        -> .dev/dev-c05.html (kernel + harness + only that concept; used by the tools)
     node tools/build.js --dev c05,c06    -> several concepts in one harness
   Each concept is its own <script>, so a syntax error in one file cannot stop the others. */
'use strict';
const fs = require('fs');
const path = require('path');

const ROOT = path.resolve(__dirname, '..');
const SRC = path.join(ROOT, 'src');
const read = (p) => fs.readFileSync(p, 'utf8');
const safe = (js) => js.replace(/<\/(script)/gi, '<\\/$1');

function kernel() {
  const dir = path.join(SRC, 'kernel');
  const files = fs.readdirSync(dir).filter((f) => f.endsWith('.js')).sort();
  const parts = [];
  parts.push('/* kernel/base.css */\n(function(g){g.RF=g.RF||{};g.RF.baseCss=' + JSON.stringify(read(path.join(dir, 'base.css'))) + ';})(window);');
  // base css must exist before anything mounts, but after the RF namespace: core runs first
  const core = files.filter((f) => f.startsWith('00-'));
  const rest = files.filter((f) => !f.startsWith('00-'));
  const ordered = core.concat(rest);
  const out = [];
  out.push('<script>/* ' + 'kernel/00-core.js' + ' */\n' + safe(read(path.join(dir, core[0]))) + '\n</script>');
  out.push('<script>' + safe(parts[0]) + '</script>');
  rest.forEach((f) => out.push('<script>/* kernel/' + f + ' */\n' + safe(read(path.join(dir, f))) + '\n</script>'));
  return out.join('\n');
}

function concepts(only) {
  const dir = path.join(SRC, 'concepts');
  if (!fs.existsSync(dir)) return '';
  let files = fs.readdirSync(dir).filter((f) => f.endsWith('.js')).sort();
  if (only) files = files.filter((f) => only.some((o) => f.startsWith(o + '-') || f === o + '.js'));
  return files.map((f) => '<script>/* concepts/' + f + ' */\n' + safe(read(path.join(dir, f))) + '\n</script>').join('\n');
}

function main() {
  const args = process.argv.slice(2);
  const devIdx = args.indexOf('--dev');
  if (devIdx >= 0) {
    const only = (args[devIdx + 1] || '').split(',').filter(Boolean);
    if (!only.length) { console.error('usage: build.js --dev c05[,c06]'); process.exit(2); }
    const h = read(path.join(SRC, 'shell', 'harness.js'));
    const html = '<!doctype html><html lang="en"><head><meta charset="utf-8"><title>harness ' + only.join(',') + '</title>' +
      '<style>html,body{margin:0;background:#8a8a8f;font:13px system-ui}#note{position:fixed;left:8px;bottom:6px;color:#fff;font:12px system-ui}#frame{position:absolute;left:0;top:0}</style></head><body>' +
      '<div id="frame"></div><div id="note"></div>\n' + kernel() + '\n' + concepts(only) + '\n<script>' + safe(h) + '</script></body></html>';
    const dir = path.join(ROOT, '.dev');
    fs.mkdirSync(dir, { recursive: true });
    const out = path.join(dir, 'dev-' + only.join('-') + '.html');
    fs.writeFileSync(out, html);
    console.log(out);
    return;
  }
  const shellJs = path.join(SRC, 'shell', 'shell.js');
  if (!fs.existsSync(shellJs)) { console.error('src/shell/shell.js is missing (gallery shell not built yet)'); process.exit(2); }
  const css = read(path.join(SRC, 'shell', 'shell.css'));
  const body = read(path.join(SRC, 'shell', 'shell.html'));
  const html = '<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">' +
    '<title>RockFlow Design Lab</title><style>' + css + '</style></head><body>\n' + body + '\n' + kernel() + '\n' + concepts(null) + '\n<script>' + safe(read(shellJs)) + '</script>\n</body></html>\n';
  const out = path.join(ROOT, 'index.html');
  fs.writeFileSync(out, html);
  console.log(out + '  (' + Math.round(html.length / 1024) + ' KB)');
}
main();
