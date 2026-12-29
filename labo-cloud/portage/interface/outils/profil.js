// Profil CPU (ms, CPU ×4) d'une action : node profil.js <html> <snap> <action: cold|refresh|tab:NOM>
'use strict';
const fs = require('fs'), path = require('path'), zlib = require('zlib');
const puppeteer = require('/opt/npm-tools/node_modules/puppeteer');
const [HTML, SNAP, ACT] = process.argv.slice(2);
const snapTxt = fs.readFileSync(SNAP, 'utf8'), snap = JSON.parse(snapTxt), gz = t => zlib.gzipSync(Buffer.from(t, 'utf8')).toString('base64');
const STUB = fs.readFileSync(path.join(__dirname, 'stub.js'), 'utf8');
(async () => {
  const browser = await puppeteer.launch({ executablePath: '/usr/bin/google-chrome', headless: 'new', args: ['--no-sandbox', '--disable-dev-shm-usage'] });
  const page = await (await browser.createBrowserContext()).newPage(), cdp = await page.target().createCDPSession();
  await cdp.send('Emulation.setCPUThrottlingRate', { rate: 4 });
  await page.setViewport({ width: 390, height: 844, deviceScaleFactor: 3, isMobile: true, hasTouch: true });
  await page.evaluateOnNewDocument(`window.__SNAPZ=${JSON.stringify(gz(snapTxt))};window.__SNAPZ2=${JSON.stringify(gz(JSON.stringify(Object.assign({}, snap, { updated: snap.updated + ' (2)' }))))};window.__NOW=${Date.parse(snap.updated.replace(' ', 'T') + ':00-05:00')};`);
  await page.evaluateOnNewDocument(STUB);
  await cdp.send('Profiler.enable'); await cdp.send('Profiler.setSamplingInterval', { interval: 200 });
  const wait = n => page.waitForFunction(n => window.__LOG && window.__LOG.renders.length >= n && window.__LOG.renders.slice(-1)[0].frame != null, { timeout: 120000, polling: 50 }, n);
  if (ACT === 'cold') { await cdp.send('Profiler.start'); await page.goto('file://' + path.resolve(HTML)); await wait(1); await new Promise(r => setTimeout(r, 1500)); }
  else { await page.goto('file://' + path.resolve(HTML)); await wait(1); await new Promise(r => setTimeout(r, 1500)); await cdp.send('Profiler.start');
    if (ACT === 'refresh') { const n = await page.evaluate(() => window.__LOG.renders.length); await page.evaluate(() => document.getElementById('refresh').click()); await wait(n + 1); }
    else await page.evaluate(t => setTab(t), ACT.slice(4));
    await new Promise(r => setTimeout(r, 1500)); }
  const { profile: p } = await cdp.send('Profiler.stop');
  const byId = {}; p.nodes.forEach(n => byId[n.id] = n); const dt = {}; p.samples.forEach((s, i) => { dt[s] = (dt[s] || 0) + (p.timeDeltas[i + 1] || 0) / 1000; });
  const self = {}, tot = {}, parent = {}; p.nodes.forEach(n => (n.children || []).forEach(c => parent[c] = n.id));
  p.nodes.forEach(n => { const k = (n.callFrame.functionName || '(anon)') + ':' + (n.callFrame.lineNumber + 1); self[k] = (self[k] || 0) + (dt[n.id] || 0);
    const seen = new Set(); let x = n.id; while (x != null) { const c = byId[x].callFrame, kk = (c.functionName || '(anon)') + ':' + (c.lineNumber + 1); if (!seen.has(kk)) { tot[kk] = (tot[kk] || 0) + (dt[n.id] || 0); seen.add(kk); } x = parent[x]; } });
  const top = (o, n) => Object.entries(o).sort((a, b) => b[1] - a[1]).slice(0, n).map(([k, v]) => k + ' ' + v.toFixed(0)).join(' | ');
  console.log('TOTAL', top(tot, 45)); console.log('SELF', top(self, 20));
  await browser.close();
})();
