// Test Node de Doctor Strange : journaux de la saison (état du labo) -> variables et projections, contre Python (strange_ref.json).
// Usage : node test_strange.js [fichier_etat]   (défaut : lab/portage/strange_etat_2026020600.json)
const fs = require('fs'), vm = require('vm'), path = require('path');
const CODE = path.join(__dirname, '..', 'code'), LAB = '/home/claude/lab/portage/';
const ctx = { console: console, Math: Math, JSON: JSON }; vm.createContext(ctx);
vm.runInContext(fs.readFileSync(path.join(CODE, 'Strange.gs'), 'utf8'), ctx, { filename: 'Strange.gs' });
const E = JSON.parse(fs.readFileSync(process.argv[2] || LAB + 'strange_etat_2026020600.json', 'utf8')), REF = JSON.parse(fs.readFileSync(LAB + 'strange_ref.json', 'utf8'));
const P = { lam: E.lam, formule: E.formule, KAPP: E.KAPP, bareme: E.bareme, ROLE: E.ROLE, ridge: E.ridge };
const logs = {}; Object.keys(E.logs).forEach(p => { logs[p] = E.logs[p].map(r => [r[0] + E.base_gid].concat(r.slice(1))); });
const dates = {}; Object.keys(E.dates).forEach(g => { dates[+g + E.base_gid] = E.dates[g]; });
const t0 = Date.now(), R = ctx.strangeAll_(logs, dates, E.xg, E.tables, P), dt = Date.now() - t0;
const mx = {}; let n = 0, onlyJ = 0, onlyP = 0;
Object.keys(REF).forEach(pid => {
  const r = R[pid], y = REF[pid];
  if (!r) { onlyP++; return; }
  n++;
  Object.keys(y).forEach(k => {
    const a = k === 'strange' ? r.ds : k === 'X0sh' ? r.ds0 : r.C[k], b = y[k] == null ? NaN : y[k];
    const e = (a !== a && b !== b) ? 0 : (a !== a || b !== b) ? Infinity : Math.abs(a - b);
    if (!(e <= (mx[k] || 0))) mx[k] = e;
  });
});
Object.keys(R).forEach(p => { if (!REF[p]) onlyJ++; });
const out = [`Strange : ${n} patineurs comparés ; JS seulement ${onlyJ} ; Python seulement ${onlyP} ; calcul ${dt} ms`,
  `écart max ds (Strange) ${(mx.strange || 0).toExponential(2)} ; ds0 (formule) ${(mx.X0sh || 0).toExponential(2)}`,
  `variables avec écart > 1e-9 : ${Object.keys(mx).filter(k => mx[k] > 1e-9).map(k => k + ' ' + mx[k]).join(' ; ') || 'aucune'}`];
console.log(out.join('\n')); fs.writeFileSync(path.join(__dirname, 'resultat_strange.txt'), out.join('\n') + '\n');
