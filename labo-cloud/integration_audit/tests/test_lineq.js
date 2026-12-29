// LINEQ retiré des projections (App.gs, modelSkater_) : sur 3 000 joueurs synthétiques, comparé à l'AVANT (commit 0cf74cb) :
//  - sans LINEQ (lq = 0) : model identique à l'avant ;  - avec LINEQ : model = avant calculé SANS lq, et mlq (ombre) = model de l'avant AVEC lq.
'use strict';
const fs = require('fs'), vm = require('vm');
const { makeGas, makeClock } = require('./gas_mock'), PJ = require('./projet');
let ko = 0; const t = (ok, s) => { if (!ok) ko++; console.log((ok ? 'ok    ' : 'ÉCHEC ') + s); };
const ctxOf = dir => { const st = { props: { doc: {}, script: {}, user: {} } }, { gas } = makeGas({ clock: makeClock(Date.parse('2027-01-03T12:00:00-05:00')), router: () => null, state: st });
  const g = vm.createContext(Object.assign({}, gas)); const files = fs.readdirSync(dir).filter(f => f.endsWith('.gs')).map(f => dir + '/' + f);
  PJ.load(g, files, 'this.__ = { run: (lqmap, args) => { LINEQ = lqmap; return modelSkater_.apply(null, args); } };'); return g.__; };
const A = ctxOf(process.env.AVANT || '/tmp/src_0cf74cb/src'), N = ctxOf(PJ.SRC);
let seed = 3; const r = () => (seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648;
let same0 = 0, n0 = 0, okNo = 0, okSh = 0, n1 = 0, dmax = 0, dsum = 0;
for (let i = 0; i < 3000; i++) {
  const gp = 1 + Math.floor(r() * 40), pos = r() < 0.7 ? 'F' : 'D';
  const p = { id: 1000 + i, gp: gp, g: Math.floor(r() * gp * 0.6), a: Math.floor(r() * gp * 0.8), ppp: Math.floor(r() * gp * 0.3), shp: 0, sog: Math.floor(r() * gp * 3), hit: Math.floor(r() * gp * 2), blk: Math.floor(r() * gp), pos: pos, team: 'MTL' };
  p.fpg = (3 * p.g + 2 * p.a + .5 * p.ppp + .2 * p.sog + .2 * p.hit + .4 * p.blk) / gp;
  const prior = { pos: pos, gp: 70, g: r() * 0.5, a: r() * 0.7, ppp: r() * 0.3, shp: 0.01, sog: 1 + r() * 3, hit: r() * 2, blk: r() * 1.5, fpg: 1 + r() * 2 };
  const args = [p, prior, null, pos, null, null, prior], lq = pos === 'F' && r() < 0.6 ? Math.round((r() * 2 - 1) * 100) / 100 : 0, L = lq ? { [p.id]: lq } : {};
  const a0 = A.run({}, args), aL = A.run(L, args), nL = N.run(L, args);
  if (!lq) { n0++; if (a0.model === nL.model && nL.mlq === undefined) same0++; continue; }
  n1++; if (nL.model === a0.model) okNo++; if (Math.abs(nL.mlq - aL.model) < 1e-12) okSh++;
  const d = Math.abs(aL.model - a0.model); dmax = Math.max(dmax, d); dsum += d;
}
t(same0 === n0, `sans compagnons de trio (lq = 0) : model identique à l'avant pour ${same0}/${n0} joueurs, pas de champ mlq`);
t(okNo === n1, `avec lq ≠ 0 : model = celui de l'avant SANS lq pour ${okNo}/${n1} joueurs (LINEQ ne touche plus la projection)`);
t(okSh === n1, `mode ombre : mlq = model de l'avant AVEC lq pour ${okSh}/${n1} joueurs (écart avant/après synthétique : max ${dmax.toFixed(3)}, moyen ${(dsum / n1).toFixed(3)} FP/match)`);
// capture du lundi : version « lineq »
{ const st = { props: { doc: {}, script: {}, user: {} } }, { gas } = makeGas({ clock: makeClock(Date.parse('2027-01-04T09:50:00-05:00')), router: () => null, state: st });
  const g = vm.createContext(Object.assign({}, gas)); PJ.load(g, PJ.gsFiles(), 'this.__ = { jnLineq_ };');
  const snap = { updated: 'u', teams: [{ team: 'A', players: [{ name: 'X', id: 1, nhl: 'MTL', model: 2.1, mlq: 2.3, lq: 0.95 }, { name: 'Y', id: 2, nhl: 'TOR', model: 1.5, lq: 0 }] }], waivers: [{ name: 'Z', id: 3, nhl: 'BOS', model: 1.0, mlq: 0.9, lq: -1 }, { name: 'X', id: 1, nhl: 'MTL', model: 2.1, mlq: 2.3, lq: 0.95 }] };
  const js = JSON.stringify(snap); st.ss.insertSheet('APP Data').getRange(1, 1, 1, 1).setValues([[js]]);
  const sch = { end: '2027-01-10', wk: [{ d: '2027-01-05', home: 'MTL', away: 'TOR' }, { d: '2027-01-06', home: 'MTL', away: 'BOS' }] };
  const r = g.__.jnLineq_(st.ss, '2027-01-04', sch);
  t(r.rows.length === 2 && r.rows[0].id === 1 && r.rows[0].vs === 4.6 && r.rows[1].id === 3 && r.rows[1].n === 1, 'jnLineq_ : 2 lignes (lq ≠ 0, sans doublon), valeur semaine = mlq × matchs : ' + JSON.stringify(r.rows.map(x => [x.id, x.v, x.vs]))); }
console.log(ko ? ko + ' ÉCHEC(S)' : 'RÉSULTAT : OK'); process.exit(ko ? 1 : 0);
