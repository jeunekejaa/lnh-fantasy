// Test Node du portage xG V4 : rejoue les 600 matchs bruts 2026-27 (lab/nhl_raw/2026) dans l'ordre, compare variables et xG à Python.
// Usage : node test_xg.js [nb_matchs]
const fs = require('fs'), zlib = require('zlib'), vm = require('vm'), path = require('path');
const CODE = path.join(__dirname, '..', 'code'), LAB = '/home/claude/lab';
const ctx = { console: console, Math: Math, JSON: JSON }; vm.createContext(ctx);
['XgV4Model.gs', 'XgV4.gs'].forEach(f => vm.runInContext(fs.readFileSync(path.join(CODE, f), 'utf8') + '\n;this.XGV4_MODEL=XGV4_MODEL;', ctx, { filename: f }));
const hands = JSON.parse(fs.readFileSync(LAB + '/xg_v4/mains.json', 'utf8'));
// référence Python
const lines = fs.readFileSync(LAB + '/portage/ref_xg_all.csv', 'utf8').trim().split('\n'), head = lines[0].split(',');
const ref = {}; for (let i = 1; i < lines.length; i++) { const v = lines[i].split(','), o = {}; head.forEach((h, j) => { o[h] = v[j]; }); const k = o.game + '|' + o.t + '|' + o.shooter + '|' + o.ev; (ref[k] = ref[k] || []).push(o); }
const files = fs.readdirSync(LAB + '/nhl_raw/2026').filter(f => f.endsWith('.json.gz')).sort();
const N = +process.argv[2] || files.length;
const BAD = {}; let maxEval = 0, sumJ = 0, sumP = 0; let nBadShow = 0;
let st = { arenas: {}, lg: [0, 0, 0, 0], b: 0, x: 0 };
const F = ctx.XGV4_MODEL.F; const maxd = {}; let nShots = 0, nMatch = 0, maxXg = 0, worst = null, miss = 0, t0 = Date.now();
for (const f of files.slice(0, N)) {
  const d = JSON.parse(zlib.gunzipSync(fs.readFileSync(LAB + '/nhl_raw/2026/' + f)).toString());
  const g = ctx.xgv4ParseGame_(d), r = ctx.xgv4Feats_(g.rows, st, hands);
  st = r.st;
  r.rows.forEach(x => {
    const k = x.game + '|' + x.t + '|' + x.shooter + '|' + x.ev, R = ref[k];
    if (!R) { miss++; return; }
    const y = R.shift(); nShots++;   // j-ième tir de même clé (même ordre dans les deux)
    F.forEach(c => {
      if (c === 'type') { if (y.type !== x.type) maxd.type = (maxd.type || 0) + 1; return; }
      const a = x[c], b = y[c] === '' ? NaN : +y[c];
      const dd = (isNaN(a) && isNaN(b)) ? 0 : (isNaN(a) || isNaN(b)) ? Infinity : Math.abs(a - b);
      if (!(dd <= (maxd[c] || 0))) maxd[c] = dd;
    });
    const p = ctx.xgv4Predict_(x), e = Math.abs(p - +y.xg_py); nMatch++;
    // évaluateur seul : mêmes variables que Python (lues dans le CSV)
    const yv = {}; F.forEach(c => { yv[c] = c === 'type' ? y.type : (y[c] === '' ? NaN : +y[c]); });
    const e2 = Math.abs(ctx.xgv4Predict_(yv) - +y.xg_py); if (e2 > maxEval) maxEval = e2;
    sumJ += p; sumP += +y.xg_py;
    if (e > maxXg) { maxXg = e; worst = k; }
    if (e > 1e-6) { BAD[x.game] = (BAD[x.game] || 0) + 1; if (process.env.DBG && nBadShow++ < 3) console.log(k, F.filter(c => c !== "type" && Math.abs(x[c] - (+y[c])) > 1e-9).map(c => c + ":" + x[c] + "/" + y[c]).join(" ")); }
  });
}
console.log("tirs > 1e-6 par match", JSON.stringify(BAD));
const bad = Object.keys(maxd).filter(c => maxd[c] > 0);
const out = [`matchs ${N}, tirs comparés ${nShots}, tirs JS absents de Python ${miss}, tirs Python ${lines.length - 1}`,
  `variables avec un écart (même 1 ulp) : ${bad.length ? bad.map(c => c + ' ' + maxd[c]).join(' ; ') : 'aucune'}`,
  `évaluateur seul (variables Python) : écart max ${maxEval.toExponential(2)}`,
  `xG de bout en bout : écart max ${maxXg.toExponential(2)} (${worst}) ; tirs > 1e-6 : ${Object.values(BAD).reduce((a, b) => a + b, 0)} sur ${nMatch} (matchs ${Object.keys(BAD).join(', ')})`,
  `somme des xG : JS ${sumJ.toFixed(6)} / Python ${sumP.toFixed(6)} (écart ${(sumJ - sumP).toExponential(2)})`, `temps ${((Date.now() - t0) / 1000).toFixed(1)} s`];
console.log(out.join('\n'));
fs.writeFileSync(path.join(__dirname, 'resultat_xg.txt'), out.join('\n') + '\n');
