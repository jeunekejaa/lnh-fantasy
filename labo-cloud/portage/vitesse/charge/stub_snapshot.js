// Instantané RÉALISTE (bouchons) avec la même forme que buildAppSnapshot_ (src/App.gs, 22 déc. 2026).
// Volumes : 12 équipes × 26 joueurs + ~600 joueurs libres (gp ≥ 1, plafond 900), 32 équipes LNH, mi-saison (fin déc.).
// Arrondis identiques au serveur : round_ = 2 décimales, r3 = 3 décimales, avail/ml = 3, role/ppR/rt = 2, rec = 3.
'use strict';
function rng(seed) { let s = seed >>> 0; return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }; }
function build(seed = 7, opt = {}) {
  const R = rng(seed), u = (a, b) => a + (b - a) * R(), pick = L => L[Math.floor(R() * L.length)], int = (a, b) => Math.floor(u(a, b + 1));
  const round_ = x => Math.round(x * 100) / 100, r3 = x => Math.round(x * 1000) / 1000;
  const NHL = 'ANA BOS BUF CAR CBJ CGY CHI COL DAL DET EDM FLA LAK MIN MTL NJD NSH NYI NYR OTT PHI PIT SEA SJS STL TBL TOR UTA VAN VGK WPG WSH'.split(' ');
  const FN = 'Connor Nathan Cole Nick Mitch Jack Quinn Auston Kirill Leon Sidney Brady Matthew Elias Mikko Jason Tage Clayton Dylan Adam Lane Logan Zach Ryan Kyle'.split(' ');
  const LN = 'McDavid MacKinnon Caufield Suzuki Marner Hughes Matthews Kaprizov Draisaitl Crosby Tkachuk Pettersson Rantanen Robertson Thompson Caufield Larkin Keller Hutson Slafkovsky Guhle Dobson Werenski Makar Hedman Fox Josi Sergachev Demidov Laine Dach Newhook Gallagher Anderson Evans Armia Barron Struble Xhekaj Carrier'.split(' ');
  let pid = 8470000;
  const ESPN_STATUS = ['', '', '', '', '', '', '', '', 'DAY_TO_DAY', 'OUT', 'INJURY_RESERVE'];
  const TEAMS = ['dans mon inoxtag kaizen era', 'Les Glorieux du Plateau', 'Rimouski Océanic Fan Club', 'Team Bergevin Regrets', 'Puck Daddies', 'Les Tabarnaks', 'Hab Lagoon', 'Sauce Bleue', 'Les Draveurs', 'Ice Ice Baby', 'Bad Bounces', 'Goalie Goalie'];
  const player = (grp, rostered) => {
    const id = pid++, gp = int(20, 38), isG = grp === 'G', name = pick(FN) + ' ' + pick(LN) + (R() < 0.5 ? '' : '-' + pick(LN).slice(0, 4));
    const nhl = pick(NHL), model = isG ? u(1.5, 4.5) : u(0.6, 3.6), status = rostered ? pick(ESPN_STATUS) : (R() < 0.1 ? 'OUT' : '');
    const inj = status && status !== '' && R() < 0.8;
    const p = {
      name, pos: isG ? 'G' : grp === 'D' ? 'D' : pick(['C', 'LW', 'RW', 'C, LW', 'RW, C']), grp, nhl, status,
      gp, fpg: round_(model * u(0.7, 1.3)), gaf: R() < 0.85 ? round_(model * u(0.8, 1.2)) : null,
      pj: R() < 0.8 ? round_(model * u(0.8, 1.2)) : null, model: round_(model), share: isG ? round_(u(0.2, 0.75)) : null,
      shareFixed: false, inj: inj ? 1 : 0, perGame: round_(isG ? model * 0.5 : model),
      deserved: isG ? null : round_(model * u(0.8, 1.2)), luck: isG ? null : round_(u(-1.2, 1.2)),
      signal: isG ? '' : pick(['', '', '🟢', '🔴', '⚪']), toi: isG ? null : round_(u(9, 24)), pptoi: isG ? null : (R() < 0.6 ? round_(u(0.2, 3.8)) : null),
      gsax: isG ? round_(u(-8, 12)) : null, left: int(0, 4), next: int(2, 4), today: R() < 0.4, live: R() < 0.05,
      liveLeft: null, id, ret: null, injT: null, injC: null, lq: 0,
      x: { tl: int(42, 50) }
    };
    if (!isG) {
      if (R() < 0.9) p.role = round_(u(0.8, 1.25)); if (R() < 0.85) p.ml = r3(u(0.85, 1.15));
      p.rec = R() < 0.5 ? r3(u(-0.2, 0.2)) : null; if (R() < 0.7) p.ppR = round_(u(0.4, 2.5)); if (R() < 0.7) p.rt = round_(u(0.5, 1.5));
      p.avail = r3(u(0.6, 0.97)); if (R() < 0.3) p.lq = round_(u(-1, 1));
      const s = [int(0, 25), int(0, 35), int(0, 20), int(0, 2), int(20, 140), int(5, 120), int(5, 80)];
      Object.assign(p.x, { s, r: s.map(v => r3(v / gp * u(0.8, 1.1))), gr: s.map(v => r3(v / gp * u(0.8, 1.2))) });
      if (R() < 0.8) p.x.pr = s.map(v => r3(v / gp * u(0.8, 1.2)));
      if (R() < 0.75) { const lgp = int(30, 82); p.x.ly = { gp: lgp, toi: round_(u(9, 24)), sog: round_(u(0.8, 4)), pts: round_(u(0.1, 1.5)), g: round_(u(0, 0.6)), xg: round_(u(0, 0.6)), att: round_(u(1, 7)), onxg: round_(u(0.4, 1.4)), ong: round_(u(0.3, 1.4)) }; }
      if (R() < 0.95) p.x.adv = { gp, toi: Math.round(gp * u(540, 1440)), pptoi: Math.round(gp * u(0, 230)), ixg: r3(u(0.5, 22)), a1: int(0, 20), a2: int(0, 15), att: int(20, 260), sogm: int(5, 60), ppatt: int(0, 50), onxg: r3(u(8, 45)), ong: int(5, 50) };
    } else {
      Object.assign(p, { avail: undefined });
      p.x.s = [int(3, 20), int(20, 90), int(300, 900), int(0, 3), int(0, 5)]; p.x.base = r3(u(1.5, 4.5)); p.x.k = 100;
      p.x.gr = [r3(u(0.3, 0.6)), r3(u(2.5, 3.2)), r3(u(23, 27)), r3(u(0.03, 0.1)), r3(u(0.05, 0.15))];
      p.x.r = p.x.gr.map(v => r3(v * 0.95)); if (R() < 0.9) { p.x.xga = r3(u(20, 90)); p.x.ga = int(20, 90); p.x.mgp = gp; }
    }
    if (inj) { p.ret = '2027-01-' + String(int(2, 28)).padStart(2, '0'); p.injT = pick(['Haut du corps', 'Bas du corps', 'Genou', 'Commotion']); p.injC = 'Jordan Dumais est absent depuis le match de mardi contre Boston et sera réévalué la semaine prochaine, selon l’entraîneur.';
      p.injD = '2026-12-' + String(int(1, 27)).padStart(2, '0'); p.injL = pick(['Day-To-Day', 'Out', 'IR']); if (R() < 0.5) p.injDet = 'Knee'; if (R() < 0.5) p.injSide = 'Left'; p.injFirst = '2026-12-' + String(int(1, 27)).padStart(2, '0'); }
    if (!rostered && R() < 0.25) { p.absN = int(3, 9); p.injT = 'Absent'; p.injC = 'N’a pas joué les ' + p.absN + ' derniers matchs de son équipe'; }
    if (!rostered) { p.own = round_(u(0, 60)); p.ownChg = round_(u(-5, 5)); if (R() < 0.1) p.wv = '2026-12-30'; }
    // clés à « undefined » disparaissent au JSON.stringify, comme sur le serveur
    return p;
  };
  const teams = TEAMS.map(t => {
    const ps = []; for (let i = 0; i < 14; i++) ps.push(player('F', true)); for (let i = 0; i < 9; i++) ps.push(player('D', true)); for (let i = 0; i < 3; i++) ps.push(player('G', true));
    ps.forEach(q => { if (R() < 0.9) q.ir = R() < 0.1 ? 1 : 0; });
    return { team: t, players: ps, record: { w: int(3, 10), l: int(3, 10), tie: 0, pf: round_(u(1300, 1900)), pa: round_(u(1300, 1900)), apW: int(20, 80), apL: int(20, 80), live: round_(u(0, 200)), opp: pick(TEAMS), oppLive: round_(u(0, 200)), wkW: 0, wkL: 0 },
      power: round_(u(140, 190)), powerNow: round_(u(120, 190)), powerReal: round_(u(130, 200)), powerBy: Object.fromEntries(Array.from({ length: 14 }, (_, i) => [12 + i, round_(u(140, 190))])),
      sim: { playoffs: R(), first: R() / 5, wins: u(8, 18), rank: u(1, 12) } };
  });
  const nW = opt.waivers || 600, waivers = [];
  for (let i = 0; i < nW; i++) waivers.push(player(i % 13 === 0 ? 'G' : i % 3 === 0 ? 'D' : 'F', false));
  waivers.sort((a, b) => b.perGame - a.perGame);
  const all = teams.flatMap(t => t.players).concat(waivers);
  const day = d => '2026-' + d;
  const dates = []; for (let k = 0; k < 190; k++) { const dt = new Date(Date.UTC(2026, 9, 7) + k * 86400000); dates.push(dt.toISOString().slice(0, 10)); }
  const teamGames = {}; NHL.forEach(t => { teamGames[t] = []; for (let g = 0; g < 82; g++) teamGames[t].push([dates[Math.floor(g * 2.3)], pick(NHL), int(0, 1)]); });
  const weeks = []; for (let w = 0; w < 27; w++) { const n = {}; NHL.forEach(t => { n[t] = int(2, 4); }); weeks.push({ s: dates[w * 7], e: dates[w * 7 + 6], n }); }
  const gt = {}; for (let d = 0; d < 7; d++) { const o = gt['2026-12-' + (28 + d > 31 ? '31' : 28 + d)] = {}; NHL.forEach(t => { if (R() < 0.45) o[t] = '2026-12-29T00:00:00Z'; }); }
  const roles = {}; all.filter(p => p.grp !== 'G').forEach(p => { roles[p.id] = { pp: int(1, 99), ppPrev: int(1, 99), ppm: int(0, 240), toi: int(500, 1500), share: round_(R()), sharePrev: round_(R()), mates: [pick(all).name, pick(all).name], matesPrev: [pick(all).name, pick(all).name], gp: 3, s: [int(10000, 40000), int(0, 5000), int(5000, 9000), int(20, 38)] }; });
  const journal = { days: Array.from({ length: 28 }, (_, d) => ({ d: dates[50 + d], rows: teams[0].players.map(p => [p.name, round_(u(0, 9)), pick([0, 1, 2, 3, 4, 5, 6, 7, 8]), p.grp]) })), bench: [7], ir: [8] };
  const wk = { from: '2026-12-28', p: Object.fromEntries(all.map(p => [p.id, [int(0, 2), Math.round(u(0, 12) * 10) / 10]])) };
  const wkr = { per: 12, days: [101, 102], cur: 102, teams: Object.fromEntries(TEAMS.map(t => [t, Object.fromEntries(Array.from({ length: 28 }, () => [int(3000000, 5000000), [pick(all).name, Math.round(u(0, 20) * 10) / 10, Math.round(u(0, 5) * 10) / 10, int(0, 2), int(0, 1), int(1, 2)]]))])) };
  const lines = { p: Object.fromEntries(all.filter(p => p.grp !== 'G').slice(0, 640).map(p => [p.name.toLowerCase(), [int(1, 4), int(0, 2), pick(NHL)]])), log: Array.from({ length: 120 }, () => ({ k: pick(all).name.toLowerCase(), t: pick(NHL), d: '2026-12-2' + int(0, 8), a: [int(1, 4), int(0, 2)], b: [int(1, 4), int(0, 2)] })), src: Object.fromEntries(NHL.map(t => [t, ['2026-12-28 17:00', 'dfo']])) };
  const cal = Array.from({ length: 12 * 11 }, (_, i) => ({ per: 1 + Math.floor(i / 12), team: TEAMS[i % 12], opp: pick(TEAMS), p: r3(R()), done: r3(R()), src: pick(['app', 'lundi']), at: '2026-12-01 10:00', win: R() < 0.5 ? 1 : 0, pf: round_(u(100, 200)), pa: round_(u(100, 200)) }));
  const odds = Array.from({ length: 14 }, (_, i) => ({ per: i + 1, d: dates[i * 7], p: r3(R()), q: r3(R()), w: R() < 0.5 ? 1 : 0 }));
  const tx = Array.from({ length: 70 }, (_, i) => ({ id: 'tx' + i, date: '2026-12-' + String(int(14, 28)).padStart(2, '0'), team: pick(TEAMS), type: pick(['add', 'drop', 'trade']), add: [pick(all).name], drop: [pick(all).name], trade: R() < 0.05 }));
  const gm = { lfp: 2.31, lg: 0.897, sv: Object.fromEntries(all.filter(p => p.grp === 'G').slice(0, 95).map(p => [p.name.toLowerCase(), Math.round(u(0.88, 0.92) * 10000) / 10000])), t: Object.fromEntries(NHL.map(t => [t, [r3(u(2.5, 3.6)), r3(u(2.5, 3.6)), r3(u(25, 33)), r3(u(25, 33))]])) };
  const mpg = Object.fromEntries(Array.from({ length: 48 }, (_, i) => [2026020500 + i, { h: pick(NHL), a: pick(NHL), ph: r3(R()), pa: r3(R()), gh: pick(all).name, ga: pick(all).name, cf: pick(['C', 'U', 'L']) }]));
  const starters = Object.fromEntries(Array.from({ length: 7 }, (_, d) => ['2026-12-' + (22 + d), Object.fromEntries(NHL.filter(() => R() < 0.45).map(t => [t, { n: pick(all).name, s: pick(['Confirmed', 'Likely', 'Unconfirmed']), at: '2026-12-28T15:00' }]))]));
  const snap = {
    v: 1, updated: '2026-12-28 21:30', fday: '2026-12-28', names: Object.fromEntries(TEAMS.map((t, i) => [i + 1, 'Proprio ' + (i + 1)])), season: '20262027', me: TEAMS[0], weekEnd: '2027-01-03', weeks, teamGames, gt,
    playoffTeams: 8, currentPeriod: 12,
    config: { gpw: 3, lineup: { F: 10, D: 6, UTIL: 2, G: 2 }, sd: 24, injury: 0.94, share: 0.55, sims: 2000, luck: 0.5, k: { sog: 15, hit: 12, blk: 40, g: 60, gx: 15, a: 80, ppp: 50, shp: 60, gstart: 100 },
      bt: { date: '2026-12-20', K: { sog: 15, hit: 12, blk: 40, g: 60, a: 80, ppp: 50, shp: 60 }, kxg: 15, kg: 60, gsrc: 'xg', lam: 0.4, rho: 0.2, ppMode: 'toi', ppb: 0.7, gk: { k: 100, b: -0.5 }, vol: { phi: 1.2, sm: 0.3 }, final: { w: 0.5, gamma: 0.1, alpha: 0.2, kpos: { F: { g: 55 }, D: { a: 70 } }, mult: { chanceux: 1.2 }, bias: { panne: -0.1 }, inj: { b: -0.05 } }, pad: 'x'.repeat(3000) } },
    espn: { cur: 12, regCount: 21, poLen: 2, acqLimit: 4, acqUsed: 2, lock: 'daily' }, tx, txSeen: '2026-12-27 10:00', ovr: Object.fromEntries(all.slice(0, 15).map(p => [p.name, { out: '2027-01-02' }])), watch: all.slice(400, 410).map(p => p.name),
    untouch: Object.fromEntries(TEAMS.map(t => [t, [pick(all).name, pick(all).name]])), rookies: all.filter(() => R() < 0.12).map(p => p.id),
    lsv: Object.fromEntries(all.map(p => [p.name.toLowerCase() + '|' + p.grp, [r3(u(0.5, 4)), int(10, 38)]])),
    odds, moves: Array.from({ length: 25 }, () => ({ k: 'k' + int(1, 1e6), s: 'espn', d: '2026-12-1' + int(0, 9), tr: false, late: false, i: [{ n: pick(all).name, id: pick(all).id, g: 'F', m: round_(u(1, 3)) }], o: [{ n: pick(all).name, id: pick(all).id, g: 'D', m: round_(u(1, 3)) }] })),
    journal, roles, gm, opp: { t: Object.fromEntries(NHL.map(t => [t, r3(u(0.8, 1.25))])) }, starters, mpg, wk, tstr: Object.fromEntries(NHL.map(t => [t, { gp: 38, gf: int(90, 140), ga: int(90, 140) }])), wkr, lines, cal,
    hh: { at: '2026-12-28', n: 640, top: Array.from({ length: 30 }, () => [pick(all).name, round_(u(1, 4))]) },
    arena: Object.fromEntries(NHL.map(t => [t, [r3(u(0.8, 1.3)), r3(u(0.8, 1.3)), r3(u(0.9, 1.1))]])), pen: Object.fromEntries(NHL.map(t => [t, r3(u(0.8, 1.2))])),
    teams, waivers, schedule: Array.from({ length: 6 * 10 }, (_, i) => ({ period: 12 + Math.floor(i / 6), a: pick(TEAMS), b: pick(TEAMS), liveA: round_(u(0, 200)), liveB: round_(u(0, 200)), frac: i < 6 ? 0.142857142857 : 1, cur: i < 6 })),
    warn: ['Stats avancées MoneyPuck en retard de 2 matchs sur la LNH (mises à jour de MoneyPuck en attente)'],
    sources: ['LNH (api-web.nhle.com)', 'ESPN Fantasy', 'GAF Aggregate Projections', 'MoneyPuck.com']
  };
  snap.w0 = { day: '2026-12-28', margin: 0.15, worst: { name: pick(all).name, x: 1.2 }, worstD: { name: pick(all).name, x: 0.9 }, left: 2, limit: 4, rows: Array.from({ length: 12 }, (_, i) => ({ name: pick(all).name, id: pick(all).id, grp: 'F', nhl: pick(NHL), rank: i + 1, out: pick(all).name, outX: 1.2, x: 1.9, gap: 0.7 })) };
  return snap;
}
module.exports = { build };
if (require.main === module) {
  const zlib = require('zlib'), s = build(), json = JSON.stringify(s), gz = zlib.gzipSync(Buffer.from(json));
  console.log('JSON', json.length, 'gzip', gz.length, 'base64', Math.ceil(gz.length / 3) * 4);
  const rows = Object.keys(s).map(k => { const j = JSON.stringify(s[k]) || ''; return [k, j.length, zlib.gzipSync(Buffer.from(j)).length]; }).sort((a, b) => b[1] - a[1]);
  rows.forEach(r => console.log(r[0].padEnd(14), String(r[1]).padStart(9), String(r[2]).padStart(8)));
}
