// Test Node : évaluateur JS des arbres de d-1.1 (d11Predict_, Capture.gs + D11Model.gs) = sklearn (Python), mêmes variables.
// Vecteurs : lab/journal_modeles/capture_test/d11_vecteurs_<lundi>.json (export_d11.py --test). Usage : node test_d11.js [lundi=2026-12-28]
const fs = require('fs'), vm = require('vm'), path = require('path');
const CODE = path.join(__dirname, '..', 'code'), LUNDI = process.argv[2] || '2026-12-28';
const V = JSON.parse(fs.readFileSync(`/home/claude/lab/journal_modeles/capture_test/d11_vecteurs_${LUNDI}.json`, 'utf8'));
const ctx = { console, Math, JSON, Object, Array, String, Number, isNaN, isFinite }; vm.createContext(ctx);
vm.runInContext(['D11Model.gs', 'D11Tables.gs', 'Capture.gs'].map(f => fs.readFileSync(path.join(CODE, f), 'utf8')).join('\n;\n') + '\n;this.__P = d11Predict_; this.__M = D11_MODEL;', ctx);
if (JSON.stringify(ctx.__M.f) !== JSON.stringify(V.f)) { console.log('ÉCHEC : ordre des variables différent'); process.exit(1); }
let mx = 0, same = 0, nan = 0;
V.X.forEach((row, i) => { const x = row.map(v => (v == null ? NaN : v)); nan += x.filter(v => v !== v).length;
  const d = Math.abs(ctx.__P(x) - V.py[i]); if (d === 0) same++; mx = Math.max(mx, d); });
const msg = `d-1.1 ${LUNDI} : ${V.X.length} patineurs, ${ctx.__M.t.length} arbres, ${nan} valeurs manquantes (NaN) ; |JS − Python| max ${mx.toExponential(2)} ; identiques au bit près ${same}/${V.X.length} ; ` + (mx <= 1e-6 ? 'OK (≤ 1e-6)' : 'ÉCHEC');
console.log(msg); fs.writeFileSync(path.join(__dirname, 'resultat_d11.txt'), msg + '\n'); process.exit(mx <= 1e-6 ? 0 : 1);
