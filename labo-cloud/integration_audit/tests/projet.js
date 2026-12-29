// Charge TOUT le projet (src/*.gs + src/*.html côté serveur ignoré) dans UN espace global, comme Apps Script, et détecte les collisions de noms.
'use strict';
const fs = require('fs'), path = require('path'), vm = require('vm');
const SRC = process.env.SRC || '/home/claude/lnh-fantasy/src';
// ordre : celui du bundle (tools/build_bundle.py) : peu importe pour Apps Script (déclarations globales), mais on le garde
const ORDER = ['LNH_Live', 'App', 'Projection', 'Backtest', 'Updater', 'MlModel'];
function gsFiles() {
  const all = fs.readdirSync(SRC).filter(f => f.endsWith('.gs')).map(f => f.slice(0, -3));
  return ORDER.filter(n => all.includes(n)).concat(all.filter(n => !ORDER.includes(n)).sort()).map(n => path.join(SRC, n + '.gs'));
}
// noms déclarés au niveau global (function, const, let, var, class) : une collision = erreur en Apps Script (ou écrasement silencieux pour function)
function topNames(src) {
  const out = []; let depth = 0, i = 0, str = null, line = true;
  // analyse grossière mais suffisante : on ne compte que les déclarations en début de ligne à profondeur 0
  src.split('\n').forEach(l => {
    if (depth === 0) { const m = l.match(/^(?:async\s+)?(?:function\*?\s+([A-Za-z_$][\w$]*)|(?:const|let|var|class)\s+([A-Za-z_$][\w$]*))/); if (m) out.push(m[1] || m[2]);
      const md = l.match(/^(?:const|let|var)\s+([A-Za-z_$][\w$]*\s*=[^,;]*,\s*[A-Za-z_$][\w$]*.*)$/); if (md && !/[({\[]/.test(l.split('=')[1] || '')) { /* rare */ } }
    for (const ch of l.replace(/'(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*"|`(?:\\.|[^`\\])*`|\/\/.*$/g, '')) { if (ch === '{') depth++; else if (ch === '}') depth--; }
  });
  return out;
}
function collisions(files) {
  const seen = {}, dup = [];
  files.forEach(f => topNames(fs.readFileSync(f, 'utf8')).forEach(n => { if (seen[n] && seen[n] !== f) dup.push(n + ' (' + path.basename(seen[n]) + ' / ' + path.basename(f) + ')'); else seen[n] = f; }));
  return dup;
}
// charge les fichiers dans un contexte (une seule source concaténée : une redéclaration const/let lève une erreur, comme Apps Script)
function load(ctx, files, extra) {
  const code = files.map(f => fs.readFileSync(f, 'utf8')).join('\n;\n') + '\n;' + (extra || '');
  vm.runInContext(code, ctx, { filename: 'projet.gs' });
}
module.exports = { SRC, gsFiles, topNames, collisions, load };
