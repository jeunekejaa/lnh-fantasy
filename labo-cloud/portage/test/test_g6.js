// Test Node de G6 : journaux de la saison -> FP par départ, contre Python (export_g6.py). Usage : node test_g6.js [CUT]
const fs = require('fs'), vm = require('vm'), path = require('path');
const ctx = { console: console, Math: Math, JSON: JSON }; vm.createContext(ctx);
vm.runInContext(fs.readFileSync(path.join(__dirname, '..', 'code', 'G6.gs'), 'utf8'), ctx);
const CUT = process.argv[2] || '2026020600', L = '/home/claude/lab/portage/';
const E = JSON.parse(fs.readFileSync(L + `g6_etat_${CUT}.json`, 'utf8')), REF = JSON.parse(fs.readFileSync(L + `g6_ref_${CUT}.json`, 'utf8'));
const R = ctx.g6All_(E.gardiens, E.equipes, E); let mx = 0, n = 0;
Object.keys(REF).forEach(g => { n++; mx = Math.max(mx, R[g] ? Math.abs(R[g].g6 - REF[g]) : Infinity); });
const out = `G6 (${CUT}) : ${n} gardiens comparés (JS ${Object.keys(R).length}) ; écart max ${mx.toExponential(2)}`;
console.log(out); fs.appendFileSync(path.join(__dirname, 'resultat_g6.txt'), out + '\n');
