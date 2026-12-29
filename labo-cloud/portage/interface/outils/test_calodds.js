// calOdds_ (src/App.gs) reproduit en Node : node test_calodds.js <Interface.html> <instantané.json> [fix]
// sans « fix » = ancien choix du script (dernier <script>) ; avec « fix » = script principal (celui qui contient duelOdds). Horloge figée au 26 nov. 2026 15 h 30.
// Reproduit calOdds_ (src/App.gs) en Node : évalue le script de Interface.html avec les mêmes bouchons
const fs = require('fs');
{ const T0 = Date.parse('2026-11-26T15:30:00-05:00'), RD = Date; function FD(...a) { if (!(this instanceof FD)) return new RD(T0).toString(); return a.length ? new RD(...a) : new RD(T0); } FD.prototype = RD.prototype; FD.now = () => T0; FD.parse = RD.parse; FD.UTC = RD.UTC; global.Date = FD; }
const [HTML, SNAP, MODE] = process.argv.slice(2);
const html = fs.readFileSync(HTML, 'utf8');
let src;
if (MODE === 'fix') { const parts = html.split('<script>').slice(1).map(x => x.slice(0, x.indexOf('</script>'))); src = parts.find(x => x.indexOf('function duelOdds(') >= 0); }
else src = html.slice(html.lastIndexOf('<script>') + 8, html.lastIndexOf('</script>'));
const stub = () => { const f = function () { return P; }; const P = new Proxy(f, { get: (t, k) => k === Symbol.toPrimitive ? () => '' : k === 'then' ? undefined : P, set: () => true, apply: () => P, construct: () => P }); return P; };
const S = stub(), noop = () => 0;
try {
  const mk = new Function('document', 'window', 'google', 'localStorage', 'navigator', 'location', 'setTimeout', 'setInterval', 'clearInterval', 'clearTimeout', 'MutationObserver', 'requestAnimationFrame', 'alert',
    src + '\n;return { setD: x => { D = x; try { applyOvr(); } catch (e) {} }, odds: t => duelOdds(t) };');
  const api = mk(S, S, S, S, S, S, noop, noop, noop, noop, function () { return S; }, noop, noop);
  const D0 = JSON.parse(fs.readFileSync(SNAP, 'utf8')); api.setD(D0);
  const out = D0.teams.map(t => { const o = api.odds(t); return o ? t.team.slice(0, 12) + ' ' + Math.round(o.p * 1000) / 1000 + ' ' + Math.round(o.me * 10) / 10 : null; });
  console.log(JSON.stringify(out));
} catch (e) { console.log('ERREUR : ' + e.message); }
