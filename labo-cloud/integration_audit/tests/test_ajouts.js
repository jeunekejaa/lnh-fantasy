// Mode ombre « ajouts-1.5 » : (1) ajRule_ (JS) = rule_moves de sim_ajouts.py (copie Python ref_ajouts.py) sur 400 cas aléatoires ;
// (2) capture du lundi : lignes ajouts-1.5 = règle sur les données de l'app (APP Data), ajout seulement, 2e passage rien ;
// (3) journalQfNote : la ★ de « Que faire ? » notée une fois le lundi, jamais les autres jours ; (4) crochet de la page : résultat de qfCore inchangé.
'use strict';
const fs = require('fs'), vm = require('vm'), cp = require('child_process');
const { makeGas, makeClock } = require('./gas_mock'), PJ = require('./projet');
let ko = 0; const t = (ok, s) => { if (!ok) ko++; console.log((ok ? 'ok    ' : 'ÉCHEC ') + s); };
let seed = 7; const rnd = () => (seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648;
const TEAMS = ['MTL', 'TOR', 'BOS', 'EDM', 'COL', 'NYR', 'TBL', 'VAN'];
const mkp = (id, grp) => ({ name: 'J' + id, id: id, grp: grp, nhl: TEAMS[Math.floor(rnd() * TEAMS.length)], proj: Math.round(rnd() * 400) / 100, active: rnd() > 0.12 });
const cases = [];
for (let k = 0; k < 400; k++) {
  let id = 1; const mine = [], free = [];
  ['F', 'F', 'F', 'F', 'F', 'F', 'F', 'F', 'F', 'F', 'F', 'F', 'D', 'D', 'D', 'D', 'D', 'D', 'D', 'G', 'G'].forEach(g => mine.push(mkp(id++, g)));
  for (let i = 0; i < 40; i++) free.push(mkp(id++, rnd() < 0.6 ? 'F' : rnd() < 0.8 ? 'D' : 'G'));
  const games = {}; TEAMS.forEach(tm => { games[tm] = Math.floor(rnd() * 5); });
  cases.push({ mine, free, games, left: 1 + Math.floor(rnd() * 7), c: 1.5 });
}
const py = JSON.parse(cp.execFileSync('python3', ['-I', __dirname + '/ref_ajouts.py'], { input: JSON.stringify(cases) }).toString());
// projet complet
const clock = makeClock(Date.parse('2027-01-04T09:50:00-05:00')), st = { props: { doc: {}, script: {}, user: {} } };
const { gas } = makeGas({ clock, router: () => null, state: st });
const g = vm.createContext(Object.assign({}, gas)); PJ.load(g, PJ.gsFiles(), 'this.__=({ajRule_,jnAjouts_,journalQfNote,journalCapture_,AJ,JN});');
const X = g.__;
let same = 0, nmv = 0;
cases.forEach((c, i) => { const js = X.ajRule_(c.mine, c.free, c.games, c.left, c.c).map(m => [m.add.id, m.drop.id]); nmv += js.length; if (JSON.stringify(js) === JSON.stringify(py[i])) same++; });
t(same === cases.length && nmv > 100, `règle JS = Python (rule_moves de sim_ajouts.py) : ${same}/${cases.length} cas identiques, ${nmv} ajouts au total`);
// (2) capture du lundi avec un snapshot de l'app
const C0 = cases[0], snap = { me: 'Moi', updated: '2027-01-04 09:30', weekEnd: '2027-01-10', espn: { acqUsed: 0 },
  teams: [{ team: 'Moi', players: C0.mine.map(p => ({ name: p.name, id: p.id, grp: p.grp, nhl: p.nhl, model: p.proj, perGame: p.proj, status: p.active ? '' : 'OUT' })) }],
  waivers: C0.free.map(p => ({ name: p.name, id: p.id, grp: p.grp, nhl: p.nhl, model: p.proj, perGame: p.proj, status: p.active ? '' : 'OUT' })) };
const js = JSON.stringify(snap), sh = st.ss.insertSheet('APP Data'), parts = []; for (let i = 0; i < js.length; i += 40000) parts.push([js.slice(i, i + 40000)]); sh.getRange(1, 1, parts.length, 1).setValues(parts);
// calendrier de la semaine du 4 janv. : 1 match par jour MTL-TOR, et BOS-EDM le mardi et le jeudi
const days = ['2027-01-04', '2027-01-05', '2027-01-06', '2027-01-07', '2027-01-08', '2027-01-09', '2027-01-10'];
const sch = { W: '2027-01-04', end: '2027-01-10', wk: days.map((d, i) => ({ id: i, d: d, home: 'MTL', away: 'TOR' })).concat([{ id: 90, d: days[1], home: 'BOS', away: 'EDM' }, { id: 91, d: days[3], home: 'BOS', away: 'EDM' }]) };
const r = X.jnAjouts_(st.ss, '2027-01-04', sch);
const games = { MTL: 6, TOR: 6, BOS: 2, EDM: 2 };
const ref = JSON.parse(cp.execFileSync('python3', ['-I', __dirname + '/ref_ajouts.py'], { input: JSON.stringify([{ mine: C0.mine, free: C0.free.filter(p => p.grp !== 'G'), games: games, left: 7, c: 1.5 }]) }).toString())[0];
t(JSON.stringify(r.rows.map(x => x.id)) === JSON.stringify(ref.map(m => m[0])) && r.rows.every((x, i) => x.choice.indexOf('retirer J' + ref[i][1]) > 0),
  `jnAjouts_ (matchs du mardi au dimanche, 7 acquisitions) : ${r.rows.length} ajouts = Python ; ${r.info.slice(0, 150)}…`);
// (2b) de bout en bout dans journalCapture_ (lundi 4 janv. 2027) : API stats en panne -> d-1.1/g-1.0 en trou, mais ajouts-1.5 écrit (ne dépend que de l'app et du calendrier)
{ const WEEKS = {}; ['2026-12-28', '2027-01-04', '2027-01-11'].forEach(w => { WEEKS[w] = w === '2027-01-04' ? sch.wk : []; });
  const router2 = u => { const m = u.match(/schedule\/(\d{4}-\d\d-\d\d)$/); if (m) { const d0 = m[1], L = WEEKS[d0] || [], byD = {};
      L.forEach(x => { (byD[x.d] = byD[x.d] || []).push({ id: 100 + x.id, gameType: 2, homeTeam: { abbrev: x.home }, awayTeam: { abbrev: x.away } }); });
      return [200, { gameWeek: Object.keys(byD).sort().map(d => ({ date: d, games: byD[d] })) }]; } return [403, '{}']; };
  const st2 = { props: { doc: {}, script: {}, user: {} } }; const G2 = makeGas({ clock, router: router2, state: st2 }).gas;
  const g2 = vm.createContext(Object.assign({}, G2)); PJ.load(g2, PJ.gsFiles(), 'this.__=({journalCapture_});');
  const sh2 = st2.ss.insertSheet('APP Data'); sh2.getRange(1, 1, parts.length, 1).setValues(parts);
  const rr = g2.__.journalCapture_({ monday: '2027-01-04', now: new Date('2027-01-04T14:50:00Z') }), JJ = st2.ss.getSheetByName('JOURNAL_SCELLÉ')._data.slice(1);
  const A = JJ.filter(x => x[4] === 'ajouts-1.5' && x[6] !== '');
  t(A.length === ref.length && A.every((x, i) => x[6] === ref[i][0] && /^ajouter /.test(x[11])) && JJ.some(x => x[0] === '2027-01-04-H-ajouts-1.5-info'), `journalCapture_ du 4 janv. : « ${rr} » ; ${A.length} lignes ajouts-1.5 = Python`);
  const n = JJ.length, rr2 = g2.__.journalCapture_({ monday: '2027-01-04', now: new Date('2027-01-04T14:55:00Z') });
  t(st2.ss.getSheetByName('JOURNAL_SCELLÉ')._data.length - 1 === n, `2e passage : « ${rr2} » (rien réécrit)`); }
// (3) journalQfNote
const noteJ = () => X.journalQfNote(JSON.stringify({ upd: 'x', h: 'best', star: 'mix', left: 7, week: 3.2, season: 12, steps: [{ add: 'A', addId: 1, addTeam: 'MTL', drop: 'B', dropId: 2, from: '2027-01-05' }] }));
const q1 = noteJ(), J = () => (st.ss.getSheetByName('JOURNAL_SCELLÉ') ? st.ss.getSheetByName('JOURNAL_SCELLÉ')._data.slice(1) : []), n1 = J().length;
const q2 = noteJ();
t(/notée/.test(q1) && n1 === 2 && J()[0][4] === 'que-faire' && /déjà/.test(q2) && J().length === n1, `★ de « Que faire ? » le lundi : « ${q1} » puis « ${q2} » (${n1} lignes, une seule fois)`);
clock.tick(86400000); const q3 = noteJ(); t(q3 === 'pas lundi' && J().length === n1, 'mardi : « pas lundi », rien écrit');
// (4) crochet de la page : qfCore renvoie le même objet, un seul envoi par jeu de données, rien hors lundi
const html = fs.readFileSync(PJ.SRC + '/Interface.html', 'utf8'), i0 = html.indexOf('<!-- 📓 JOURNAL');
const hook = html.slice(i0).match(/<script>([\s\S]*?)<\/script>/)[1];
const sent = [], RES = { H: 'best', star: 'mix', left: 3, plans: [{ key: 'mix', week: 2, season: 5, steps: [{ p: { name: 'A', id: 1, nhl: 'MTL' }, w: { name: 'B', id: 2 }, from: '2027-01-05' }] }] };
const RealDate = Date;
const pctx = vm.createContext({ D: { updated: 'u1' }, povOn: () => false, JSON, Date: class extends RealDate { constructor() { super('2027-01-04T15:00:00Z'); } },
  google: { script: { run: { withFailureHandler() { return this; }, journalQfNote: s => sent.push(JSON.parse(s)) } } } });
vm.runInContext('function qfCore(){ return RES; }', pctx); pctx.RES = RES; vm.runInContext(hook, pctx);
const a = vm.runInContext('qfCore()', pctx), b = vm.runInContext('qfCore()', pctx);
t(a === RES && b === RES && sent.length === 1 && sent[0].steps[0].add === 'A' && sent[0].star === 'mix', 'crochet : qfCore renvoie exactement son résultat, ★ envoyée une fois');
console.log(ko ? ko + ' ÉCHEC(S)' : 'RÉSULTAT : OK'); process.exit(ko ? 1 : 0);
