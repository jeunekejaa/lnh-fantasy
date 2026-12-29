// Mode ombre GSAx (γ = −1, wc = 3, Kg = 10) : gsxShadow_ (Ombres.gs) = formule de gardiens_B/b3_formule.py (ref_gsax.py) ; le _gsx de PJ Courant = Σ poids 6/3/1 ;
// capture « g-gsax » ; aucun champ existant du gardien ne change (model, perGame : voir harnais).
'use strict';
const vm = require('vm'), cp = require('child_process');
const { makeGas, makeClock } = require('./gas_mock'), PJ = require('./projet');
let ko = 0; const t = (ok, s) => { if (!ok) ko++; console.log((ok ? 'ok    ' : 'ÉCHEC ') + s); };
const st = { props: { doc: {}, script: {}, user: {} } }, { gas } = makeGas({ clock: makeClock(Date.parse('2027-01-04T09:50:00-05:00')), router: () => null, state: st });
const g = vm.createContext(Object.assign({}, gas)); PJ.load(g, PJ.gsFiles(), 'this.__ = { gsxShadow_, jnGsax_, GSX };'); const X = g.__;
let seed = 11; const r = () => (seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648;
const cases = [];
for (let i = 0; i < 500; i++) {
  const seasons = [0, 1, 2].map(() => r() < 0.8 ? [Math.round((r() * 40 - 20) * 100) / 100, Math.floor(r() * 60)] : [0, 0]);
  const cur = r() < 0.9 ? [Math.round((r() * 20 - 10) * 100) / 100, Math.floor(r() * 30)] : [0, 0];
  [...seasons, cur].forEach(x => { if (!x[1]) x[0] = 0; });   // pas de GSAx sans match (donnée réelle)
  cases.push({ base: 2.5 + r() * 2, k: 80, n: Math.floor(r() * 30), fpg: 2 + r() * 3, past: seasons, cur });
}
const py = JSON.parse(cp.execFileSync('python3', ['-I', __dirname + '/ref_gsax.py'], { input: JSON.stringify(cases) }).toString());
let ok = 0;
cases.forEach((c, i) => {
  const sx = 6 * c.past[0][0] + 3 * c.past[1][0] + c.past[2][0], sw = 6 * c.past[0][1] + 3 * c.past[1][1] + c.past[2][1];
  const v = X.gsxShadow_({ base: c.base, k: c.k }, { id: 1, gp: c.n, fpg: c.fpg }, c.cur[1] ? { gp: c.cur[1], gxg: c.cur[0], gga: 0 } : null, sw ? { 1: [sx, sw] } : {});
  if (Math.abs(v - py[i]) < 1e-12) ok++;
});
t(ok === cases.length, `gsxShadow_ = formule du labo (b3_formule.py, γ ${X.GSX.GAMMA}, wc ${X.GSX.WC}, Kg ${X.GSX.KG}) : ${ok}/${cases.length}`);
// capture g-gsax
const snap = { updated: 'u', teams: [{ team: 'A', players: [{ name: 'G1', id: 1, grp: 'G', nhl: 'MTL', model: 3.5, gsx: 3.4, share: 0.6 }, { name: 'S', id: 2, grp: 'F', nhl: 'MTL', model: 2 }] }], waivers: [{ name: 'G2', id: 3, grp: 'G', nhl: 'TOR', model: 3.0, gsx: 3.1, share: 0.4 }] };
st.ss.insertSheet('APP Data').getRange(1, 1, 1, 1).setValues([[JSON.stringify(snap)]]);
const rr = X.jnGsax_(st.ss, '2027-01-04', { end: '2027-01-10', wk: [{ d: '2027-01-05', home: 'MTL', away: 'TOR' }, { d: '2027-01-07', home: 'MTL', away: 'BOS' }] });
t(rr.rows.length === 2 && rr.rows[0].id === 1 && rr.rows[0].vs === Math.round(3.4 * 0.6 * 2 * 100) / 100 && rr.rows[1].vs === 1.24, 'jnGsax_ : ' + JSON.stringify(rr.rows.map(x => [x.id, x.v, x.vs])));
console.log(ko ? ko + ' ÉCHEC(S)' : 'RÉSULTAT : OK'); process.exit(ko ? 1 : 0);
