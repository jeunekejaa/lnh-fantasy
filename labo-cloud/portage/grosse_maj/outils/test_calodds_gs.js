// calOdds_ / scriptPrincipal_ TELS QUE DANS src/App.gs (extraits du fichier, pas recopiés), évalués en Node avec un faux HtmlService.
// (1) page de la grosse mise à jour = mêmes chances que la page de référence 4a9af3c (avant les blocs de cartes d'équipes) ;
// (2) robustesse : bloc des équipes déplacé AVANT le script principal, balise <script type=…>, bloc leurre qui APPELLE duelOdds,
//     encore un bloc à la fin ; (3) aucun script ne définit duelOdds → erreur claire.
// node test_calodds_gs.js <App.gs> <Interface.html> <Interface.html de référence> <instantané.json>
'use strict';
const fs = require('fs');
{ const T0 = Date.parse(JSON.parse(require('fs').readFileSync(process.argv[5], 'utf8')).updated.replace(' ', 'T') + ':00-05:00'), RD = Date;   // horloge figée à l'heure de l'instantané
  function FD(...a) { if (!(this instanceof FD)) return new RD(T0).toString(); return a.length ? new RD(...a) : new RD(T0); } FD.prototype = RD.prototype; FD.now = () => T0; FD.parse = RD.parse; FD.UTC = RD.UTC; global.Date = FD; }
const [APP, HTML, REF, SNAP] = process.argv.slice(2);
const app = fs.readFileSync(APP, 'utf8');
const fn = name => { const i = app.indexOf('\nfunction ' + name + '('); if (i < 0) throw new Error(name + ' absent de App.gs');   // jusqu'à la « } » en début de ligne
  const j = app.indexOf('\n}', i + 1); return app.slice(i + 1, j + 2); };
let PAGE = '';
const mk = new Function('HtmlService', fn('scriptPrincipal_') + '\n' + fn('calOdds_') + '\nreturn { calOdds_, scriptPrincipal_ };');
const G = mk({ createHtmlOutputFromFile: () => ({ getContent: () => PAGE }) });
const snap = fs.readFileSync(SNAP, 'utf8');
const run = html => { PAGE = html; try { return JSON.stringify(G.calOdds_(JSON.parse(snap), 9, 0.5, 'test').map(x => [x.team, x.p, x.me, x.op, x.lo, x.hi])); } catch (e) { return 'ERREUR : ' + e.message; } };
let ko = 0; const t = (c, s) => { if (!c) ko++; console.log((c ? 'ok    ' : 'ÉCHEC ') + s); };
const live = fs.readFileSync(HTML, 'utf8'), ref = run(fs.readFileSync(REF, 'utf8')), now = run(live);
t(!/^ERREUR/.test(ref) && JSON.parse(ref).length > 0, 'référence : ' + (ref.startsWith('ERREUR') ? ref : JSON.parse(ref).length + ' duels notés'));
t(now === ref, 'page de la grosse mise à jour : mêmes chances que la référence (' + now.slice(0, 90) + '…)');
const blocks = [...live.matchAll(/<script>[\s\S]*?<\/script>/g)].map(m => m[0]);
const main = blocks.find(b => /function duelOdds\(/.test(b)), team = blocks.find(b => /openTeamCard/.test(b) && /equipeHtml/.test(b));
t(blocks.length >= 4 && main && team && blocks.indexOf(main) < blocks.indexOf(team) && blocks[blocks.length - 1] === team, live.match(/<script\b/g).length + ' <script> ; le dernier = cartes d’équipes (l’ancien choix « dernier script » aurait échoué)');
const rp = (s, a, b) => s.split(a).join(b);   // remplacement littéral (pas de motifs « $ » de String.replace)
const v1 = rp(rp(live, team, ''), main, team + '\n' + main);
t(run(v1) === ref, 'bloc des équipes placé AVANT le script principal : mêmes chances');
t(run(rp(live, main, '<script type="text/javascript">' + main.slice(8))) === ref, 'balise <script type="text/javascript"> : mêmes chances');
const leurre = '<script>/* appelle duelOdds sans le définir */ window.x = typeof duelOdds === "function" ? duelOdds(null) : 0; // function duelOdds( dans un commentaire ne compte pas\n</script>';
t(run(rp(live, main, leurre + '\n' + main)) === ref, 'bloc leurre AVANT (appelle duelOdds, « function duelOdds( » en commentaire en fin de ligne) : ignoré, mêmes chances');
t(run(live.replace('</body>', '<script>var fin = 1;</script>\n</body>')) === ref, 'un bloc de plus à la fin : mêmes chances');
const sans = run(live.replace(/function duelOdds\(/g, 'function duelOddsX('));
t(/^ERREUR : calOdds_ : aucun <script> de Interface.html ne définit duelOdds/.test(sans), 'aucun script ne définit duelOdds : « ' + sans + ' »');
console.log(ko ? ko + ' ÉCHEC(S)' : 'RÉSULTAT : OK'); process.exit(ko ? 1 : 0);
