// Compare le HTML rendu avant/après (sorties .html.json de mesure.js). Barre de sous-onglets (« seg mob ») retirée si --sansseg.
// node compare.js avant.html.json apres.html.json [--sansseg]
'use strict';
const fs = require('fs');
const [A, B] = process.argv.slice(2, 4).map(f => JSON.parse(fs.readFileSync(f, 'utf8')));
const sansSeg = process.argv.includes('--sansseg');
const clean = s => sansSeg ? s.replace(/<div class="seg mob" role="group"[^>]*>(?:<button[^>]*>[^<]*<\/button>)*<\/div>/, '') : s;
let ko = 0;
Object.keys(A).forEach(k => {
  if (!(k in B)) { console.log('ABSENT  ', k); ko++; return; }
  const a = clean(A[k]), b = clean(B[k]);
  if (a === b) { console.log('IDENTIQUE', k.padEnd(14), a.length, 'caractères'); return; }
  ko++; let i = 0; while (i < a.length && a[i] === b[i]) i++;
  console.log('DIFFÉRENT', k, 'à', i, '\n  avant : …' + a.slice(Math.max(0, i - 80), i + 120) + '\n  après : …' + b.slice(Math.max(0, i - 80), i + 120));
});
console.log(ko ? ko + ' différence(s)' : 'TOUT IDENTIQUE (' + Object.keys(A).length + ' rendus)');
process.exit(ko ? 1 : 0);
