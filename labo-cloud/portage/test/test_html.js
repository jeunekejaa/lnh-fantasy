// Test Node du repli « rapports HTML » (xgv4HtmlShifts_) : même résultat que shifts_html.py (Python) et que l'API shiftcharts, sur un match.
// Usage : node test_html.js <dossier des .HTM> <gameId> <fichier json python>
const fs = require('fs'), zlib = require('zlib'), vm = require('vm'), path = require('path');
const ctx = { console, Math, JSON }; vm.createContext(ctx);
['XgV4Model.gs', 'XgV4.gs'].forEach(f => vm.runInContext(fs.readFileSync(path.join(__dirname, '..', 'code', f), 'utf8'), ctx));
const [dir, gid, pyf] = process.argv.slice(2), d = JSON.parse(zlib.gunzipSync(fs.readFileSync(`/home/claude/lab/nhl_raw/2026/${gid}.json.gz`)).toString());
const H = ctx.xgv4HtmlShifts_(+gid, d.pbp, u => { const f = path.join(dir, u.split('/').pop()); return fs.existsSync(f) ? fs.readFileSync(f, 'latin1') : null; });
const key = s => [s.playerId, s.period, s.startTime, s.endTime].join('|'), J = new Set(H.map(key)), P = new Set(JSON.parse(fs.readFileSync(pyf)).map(key));
const A = new Set(d.shifts.filter(s => (s.typeCode || 517) === 517).map(key));
const inter = (a, b) => [...a].filter(x => b.has(x)).length;
const out = `HTML ${gid} : JS ${J.size} présences, Python ${P.size}, communes ${inter(J, P)} ; vs API shiftcharts (${A.size}) : communes ${inter(J, A)}`;
console.log(out); fs.writeFileSync(path.join(__dirname, 'resultat_html.txt'), out + '\n');
// xG du match avec présences HTML vs API
const st = { arenas: {}, lg: [0, 0, 0, 0], b: 0, x: 0 };
const a = ctx.xgv4Feats_(ctx.xgv4ParseGame_(d).rows, st, {}).rows, b = ctx.xgv4Feats_(ctx.xgv4ParseGame_({ pbp: d.pbp, shifts: H }).rows, st, {}).rows;
const sa = a.reduce((s, r) => s + ctx.xgv4Predict_(r), 0), sb = b.reduce((s, r) => s + ctx.xgv4Predict_(r), 0);
const o2 = `   xG du match : présences API ${sa.toFixed(4)} ; présences HTML ${sb.toFixed(4)}`; console.log(o2); fs.appendFileSync(path.join(__dirname, 'resultat_html.txt'), o2 + '\n');
