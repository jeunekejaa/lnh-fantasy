/**
 * xG V4 (= xG v2.2 du labo Claude Code) — portage Apps Script, MODE OMBRE (J3).
 * Recette : hockey-lab/xg_v2/feat.py + labo-cloud/chaine/xg_v4/{build,feat,train_v21,post,pg}.py.
 *  - xgv4ParseGame_(d)   : un match brut { pbp, shifts } -> lignes de tirs (build.parse) + points officiels
 *  - xgv4Feats_(rows, st): variables (feat.feats + prudent de train_v21), avec l'état de la saison (biais d'aréna)
 *  - xgv4Predict_(x)     : moyenne des 2 LightGBM (XgV4Model.gs), identique à Python à 1e-6 (test Node)
 *  - xgv4Game_(d, st)    : tout le match -> agrégats joueur × match (ixg, ongf, onxgf, …), xg_cal recalé (post.py), état mis à jour
 * Tirs ratés « short » retirés (k = « tir-court »). Rien ici ne modifie Xavier : seul J3Store.gs appelle ces fonctions.
 * Garde-fou : un match <= XGV4_MODEL.cut a servi à l'entraînement -> jamais noté (xgv4Game_ lève une erreur).
 */
const XGV4 = {
  SHOT: { 'shot-on-goal': 1, 'missed-shot': 1, 'goal': 1 },
  SKIP: { 'stoppage': 1, 'period-start': 1, 'period-end': 1, 'game-end': 1, 'delayed-penalty': 1, 'shootout-complete': 1, 'game-official': 1, 'early-intermission-start': 1, 'early-intermission-end': 1 },
  KT: { aucun: 0, faceoff: 1, hit: 2, giveaway: 3, takeaway: 4, 'shot-on-goal': 5, 'missed-shot': 6, 'blocked-shot': 7, penalty: 8, goal: 9, 'tir-court': 11 },
  NP: 4, KN: 1500
};
function xgv4Sec_(s) {
  if (typeof s !== 'string') throw new TypeError('temps');
  const m = parseInt(s.slice(0, -3), 10), x = parseInt(s.slice(-2), 10);
  if (isNaN(m) || isNaN(x)) throw new TypeError('temps');
  return m * 60 + x;
}
const xgv4Deg_ = r => r * 180 / Math.PI;   // (essayé : r * (180 / π) concorde moins souvent au dernier bit avec numpy)
const xgv4F32_ = v => (v == null || isNaN(v)) ? NaN : Math.fround(v);   // colonnes float32 du parquet Python
function xgv4Mean_(a) { let s = 0; for (let i = 0; i < a.length; i++) s += a[i]; return s / a.length; }
function xgv4Count_(arr, lo) { let n = 0; for (let i = arr.length - 1; i >= 0 && arr[i] >= lo; i--) n++; return n; }   // = len - bisect_left (liste croissante)

// ---- build.parse : un match -> tirs non bloqués (sauf « short ») + points officiels
function xgv4ParseGame_(d) {
  const p = d.pbp, gid = p.id, H = p.homeTeam.id, A = p.awayTeam.id, season = Math.floor(gid / 1000000);
  const ab = {}; ab[p.homeTeam.abbrev] = H; ab[p.awayTeam.abbrev] = A;
  const pos = {}, tm = {};
  (p.rosterSpots || []).forEach(r => { pos[r.playerId] = r.positionCode; tm[r.playerId] = r.teamId; });
  const per = e => e.periodDescriptor.number;
  const plays = (p.plays || []).filter(e => (e.periodDescriptor || {}).periodType !== 'SO')
    .map((e, i) => ({ e: e, k: [per(e), xgv4Sec_(e.timeInPeriod), e.sortOrder || 0], i: i }))
    .sort((a, b) => a.k[0] - b.k[0] || a.k[1] - b.k[1] || a.k[2] - b.k[2] || a.i - b.i).map(o => o.e);
  const vote = {};
  plays.forEach(e => {
    const q = e.details || {}, x = q.xCoord, z = q.zoneCode, o = q.eventOwnerTeamId;
    if (x && (z === 'O' || z === 'D') && e.typeDescKey !== 'blocked-shot' && Math.abs(x) > 25) {
      const n = per(e); vote[n] = (vote[n] || 0) + (x > 0 ? 1 : -1) * (z === 'O' ? 1 : -1) * (o === H ? 1 : -1);
    }
  });
  const seen = {}, S = {}, G = {}; S[H] = []; S[A] = []; G[H] = []; G[A] = [];
  (d.shifts || []).forEach(s => {
    try {
      if ((s.typeCode == null ? 517 : s.typeCode) !== 517) return;
      if (s.playerId === undefined || s.period === undefined || s.startTime === undefined) return;
      const k = s.playerId + '|' + s.period + '|' + s.startTime;
      if (seen[k]) return;
      seen[k] = 1;
      const a = (s.period - 1) * 1200 + xgv4Sec_(s.startTime), b = (s.period - 1) * 1200 + xgv4Sec_(s.endTime);
      const t_ = tm[s.playerId] || ab[s.teamAbbrev];
      if (b > a && S[t_]) (pos[s.playerId] === 'G' ? G : S)[t_].push([a, b, s.playerId]);
    } catch (e) { /* présence illisible : ignorée (comme Python) */ }
  });
  const ice = (t_, t) => { const L = S[t_], out = []; for (let j = 0; j < L.length; j++) if (L[j][0] < t && L[j][1] >= t) out.push([t - L[j][0], L[j][2]]); return out; };
  const rows = [], hist = [], sa_t = {}, att = {}; sa_t[H] = []; sa_t[A] = []; att[H] = []; att[A] = [];
  let hs = 0, as_ = 0, lastfo = 0, fozone = 0, code0 = null, tcode = 0;
  plays.forEach(e => {
    const pdn = per(e), t = (pdn - 1) * 1200 + xgv4Sec_(e.timeInPeriod), q = e.details || {};
    let k = e.typeDescKey; if (k === 'missed-shot' && q.reason === 'short') k = 'tir-court';
    const o = q.eventOwnerTeamId, x = q.xCoord, y = q.yCoord;
    let c = String(e.situationCode || ''); while (c.length < 4) c = '0' + c;
    if (c !== '0000' && c.length === 4 && c !== code0) { code0 = c; tcode = hist.length ? hist[hist.length - 1].t : t; }
    const sgH = (vote[pdn] === undefined ? 1 : vote[pdn]) > 0 ? 1 : -1;
    if (XGV4.SHOT[k] && x != null && y != null && (o === H || o === A) && code0) {
      const home = o === H, opp = home ? A : H, sg = home ? sgH : -sgH, X = x * sg + 0, Y = y * sg + 0, dx = 89 - X;   // + 0 : pas de « −0 » (entiers Python)
      const ag = +code0[0], ak = +code0[1], hk = +code0[2], hg = +code0[3];
      const r = { game: gid, season: season, per: pdn, t: t, tper: t - (pdn - 1) * 1200, home: home ? 1 : 0, team: o, opp: opp,
        shooter: q.scoringPlayerId || q.shootingPlayerId || 0, goalie: q.goalieInNetId || 0, goal: k === 'goal' ? 1 : 0, ev: k,
        type: q.shotType || 'inconnu', X: X, Y: Y, dist: xgv4F32_(Math.hypot(dx, Y)), ang: xgv4F32_(xgv4Deg_(Math.atan2(Math.abs(Y), dx))),
        sk_for: home ? hk : ak, sk_ag: home ? ak : hk, en: (home ? ag : hg) === 0 ? 1 : 0, own_en: (home ? hg : ag) === 0 ? 1 : 0,
        diff: (hs - as_) * (home ? 1 : -1), ot: e.periodDescriptor.periodType === 'OT' ? 1 : 0, tfo: t - lastfo, fox: fozone * sg + 0, tstate: t - tcode,
        arena: p.homeTeam.abbrev };
      for (let i = 0; i < XGV4.NP; i++) {
        const h = i < hist.length ? hist[hist.length - 1 - i] : null;
        if (h && h.per === pdn) {
          r['k' + i] = h.k; r['same' + i] = h.o === o ? 1 : 0; r['dt' + i] = t - h.t;
          r['x' + i] = h.x != null ? xgv4F32_(h.x * sg + 0) : NaN; r['y' + i] = h.y != null ? xgv4F32_(h.y * sg + 0) : NaN;
        } else { r['k' + i] = 'aucun'; r['same' + i] = 0; r['dt' + i] = 999; r['x' + i] = NaN; r['y' + i] = NaN; }
      }
      let z = null;
      for (let j = hist.length - 1; j >= 0; j--) { const h = hist[j]; if (h.per === pdn && h.x != null && h.x * sg < 25) { z = h; break; } }
      r.tzone = z ? t - z.t : 999; r.zx = z ? z.x * sg + 0 : NaN; r.zsame = z ? (z.o === o ? 1 : 0) : 0;
      [5, 15, 40].forEach(w => { r['att' + w] = xgv4Count_(att[o], t - w); });
      const sa = sa_t[opp]; r.gw60 = xgv4Count_(sa, t - 60); r.gw300 = xgv4Count_(sa, t - 300); r.gtot = sa.length; r.glast = sa.length ? t - sa[sa.length - 1] : 999;
      [['F', o], ['A', opp]].forEach(nt => {
        const n = nt[0], L = ice(nt[1], t), ages = L.map(v => v[0]);
        r['n' + n] = L.length; r['nf' + n] = L.filter(v => pos[v[1]] !== 'D').length;
        r['age' + n] = ages.length ? xgv4F32_(xgv4Mean_(ages)) : NaN; r['max' + n] = ages.length ? Math.max.apply(null, ages) : NaN; r['min' + n] = ages.length ? Math.min.apply(null, ages) : NaN;
        if (n === 'F') { const sv = L.filter(v => v[1] === r.shooter)[0]; r.sage = sv ? xgv4F32_(sv[0]) : NaN; }
        for (let i = 0; i < 6; i++) r[n + i] = i < L.length ? L[i][1] : 0;
      });
      rows.push(r);
    }
    if (k === 'faceoff') { lastfo = t; fozone = x || 0; }
    if ((XGV4.SHOT[k] || k === 'blocked-shot') && att[o]) att[o].push(t);
    if ((k === 'shot-on-goal' || k === 'goal') && (o === H || o === A)) sa_t[o === H ? A : H].push(t);
    if (k === 'goal') { hs += o === H ? 1 : 0; as_ += o === A ? 1 : 0; }
    if (!XGV4.SKIP[k]) hist.push({ t: t, k: k, o: o, x: x, y: y, per: pdn });
  });
  const pts = {};
  plays.forEach(e => {
    if (e.typeDescKey !== 'goal') return;
    const q = e.details || {};
    [['G', 'scoringPlayerId'], ['A1', 'assist1PlayerId'], ['A2', 'assist2PlayerId']].forEach(nk => {
      const id = q[nk[1]]; if (id) { const o = pts[id] || (pts[id] = { G: 0, A1: 0, A2: 0 }); o[nk[0]]++; }
    });
  });
  const skaters = {};   // patineurs présents (présences) : pour distinguer « 0 » de « manquant »
  [H, A].forEach(t_ => S[t_].forEach(v => { skaters[v[2]] = t_; }));
  return { gid: gid, season: season, date: p.gameDate, H: H, A: A, home: p.homeTeam.abbrev, away: p.awayTeam.abbrev, rows: rows, pts: pts, pos: pos, tm: tm,
           skaters: skaters, nShifts: (d.shifts || []).length };
}

// ---- feat.feats + prudent (train_v21) ; st = état de la saison { arenas: {ab: [n, d, comp, y]}, lg: [n, d, comp, y], b, x } AVANT ce match
function xgv4Feats_(rows, st, hands) {
  const KT = XGV4.KT, H = hands || {};
  // biais de saisie par aréna (matchs déjà joués de la saison seulement). Python (pandas) somme et cumule les distances en float32
  // avec la compensation de Kahan : reproduit à l'identique (état [n, somme d, compensation, somme |Y|]).
  const f = Math.fround, kahan = (sc, v) => { const y = f(f(v) - sc[1]), t = f(sc[0] + y); return [t, f(f(t - sc[0]) - y)]; };
  let n = 0, kd = [0, 0], yy = 0;
  rows.forEach(r => { n++; kd = kahan(kd, r.dist); yy += Math.abs(r.Y); });
  const dd = kd[0], ar = rows.length ? rows[0].arena : null, A = st.arenas[ar] || [0, 0, 0, 0], L = st.lg;
  const ka = kahan([A[1], A[2]], dd), kl = kahan([L[1], L[2]], dd);
  const aIn = [A[0] + n, ka[0], ka[1], A[3] + yy], lIn = [L[0] + n, kl[0], kl[1], L[3] + yy];
  // cumul « avant » = (cumul incluant ce match) − ce match, comme groupby.cumsum() − valeur
  const an = aIn[0] - n, ac_d = f(aIn[1] - dd), ac_y = aIn[3] - yy, ln = lIn[0] - n, lc_d = f(lIn[1] - dd), lc_y = lIn[3] - yy;
  const bias = (ac, lc) => { const lm = lc / Math.max(ln, 1); return ln >= 500 ? (ac + 2000 * lm) / (an + 2000) - lm : 0; };
  const biais_d = bias(ac_d, lc_d), biais_y = bias(ac_y, lc_y);
  const clipU = (v, u) => (isNaN(v) ? v : Math.min(v, u)), clipL = (v, l) => (isNaN(v) ? v : Math.max(v, l));
  const out = rows.map(r0 => {
    const r = Object.assign({}, r0), hd = H[r.shooter] === 'R' ? 1 : H[r.shooter] === 'L' ? -1 : NaN;
    r.main = hd; r.ycote = r.Y * hd;
    for (let i = 0; i < 4; i++) { const v = KT[r['k' + i]]; r['k' + i] = v === undefined ? 10 : v; r['dt' + i] = clipU(r['dt' + i], 120); }
    r.d0 = Math.hypot(r.X - r.x0, r.Y - r.y0); r.dy0 = Math.abs(r.Y - r.y0);
    r.royal = (r.Y * r.y0 < 0 && r.x0 > 54 && r.same0 === 1 && r.dt0 <= 3) ? 1 : 0;
    const a0 = xgv4Deg_(Math.atan2(r.y0, 89 - r.x0)), a = xgv4Deg_(Math.atan2(r.Y, 89 - r.X)); r.dang = Math.abs(a - a0);
    r.d10 = Math.hypot(r.x0 - r.x1, r.y0 - r.y1); r.v1 = r.d10 / clipL(r.dt1 - r.dt0, 0.5);
    const sh = i => r['k' + i] === 5 || r['k' + i] === 6 || r['k' + i] === 7;
    r.reb = (sh(0) && r.same0 === 1 && r.dt0 <= 3) ? 1 : 0; r.reb2 = (r.reb === 1 && sh(1) && r.same1 === 1 && r.dt1 <= 6) ? 1 : 0;
    r.vzone = (r.X - r.zx) / clipL(r.tzone, 0.5); r.tzone = clipU(r.tzone, 120); r.tfo = clipU(r.tfo, 300); r.tstate = clipU(r.tstate, 300); r.glast = clipU(r.glast, 600);
    r.adv = r.sk_for - r.sk_ag; r.long = r.per % 2 === 0 ? 1 : 0; r.dage = Math.fround(r.ageA - r.ageF); r.diffc = Math.max(-4, Math.min(4, r.diff));
    r.cap = r.X < 89 ? xgv4Deg_(Math.atan2(6 * (89 - r.X), (89 - r.X) * (89 - r.X) + r.Y * r.Y - 9)) : 0;
    r.biais_d = biais_d; r.biais_y = biais_y;
    // prudent (train_v21)
    if (r.type === 'inconnu') r.type = 'wrist';
    r.dt0 = clipL(r.dt0, 1); r.v0 = r.d0 / r.dt0; r.vang = r.dang / r.dt0;
    return r;
  });
  const nst = { arenas: Object.assign({}, st.arenas), lg: lIn, b: st.b, x: st.x };
  if (ar) nst.arenas[ar] = aIn;
  return { rows: out, st: nst };
}

// ---- évaluation des arbres LightGBM (règles de LightGBM : NumericalDecision / CategoricalDecision)
function xgv4Tree_(T, x) {
  if (!T.f.length) return T.v[0];
  let i = 0;
  for (;;) {
    let v = x[T.f[i]]; const d = T.d[i]; let left;
    if (d & 1) {                                          // catégoriel : NaN ou négatif -> droite
      left = !(v == null || isNaN(v) || v < 0) && T.t[i].indexOf(Math.floor(v)) >= 0;
    } else {
      const mt = (d >> 2) & 3;
      if (v == null) v = NaN;
      if (isNaN(v) && mt !== 2) v = 0;
      if ((mt === 1 && Math.abs(v) <= 1e-35) || (mt === 2 && isNaN(v))) left = !!(d & 2);
      else left = v <= T.t[i];
    }
    const nx = left ? T.l[i] : T.r[i];
    if (nx < 0) return T.v[~nx];
    i = nx;
  }
}
// x : objet de variables (noms de XGV4_MODEL.F) ; « type » en texte -> code de pandas_categorical
function xgv4Vector_(r) {
  const M = XGV4_MODEL;
  return M.F.map(f => {
    if (f === 'type') { const c = M.cats.indexOf(r.type); return c >= 0 ? c : NaN; }
    const v = r[f]; return v == null ? NaN : +v;
  });
}
function xgv4Predict_(r) {
  const x = xgv4Vector_(r), M = XGV4_MODEL.m;
  let p = 0;
  M.forEach(trees => { let s = 0; for (let t = 0; t < trees.length; t++) s += xgv4Tree_(trees[t], x); p += 1 / (1 + Math.exp(-s)); });
  return p / M.length;
}

// ---- un match complet : tirs -> xG -> recalage (post.py) -> agrégats joueur × match (pg.py). st = état de saison (copié, jamais modifié en place)
function xgv4Game_(d, st, hands) {
  const gid = d.pbp.id;
  if (gid <= XGV4_MODEL.cut) throw new Error('xG V4 : match ' + gid + ' déjà vu par le modèle (cut ' + XGV4_MODEL.cut + ') : jamais noté');
  const g = xgv4ParseGame_(d), f = xgv4Feats_(g.rows, st, hands);
  const lo = q => Math.log(q / (1 - q)), ex = z => 1 / (1 + Math.exp(-z));
  const niv = Math.log((st.b + XGV4.KN) / (st.x + XGV4.KN));     // niveau de la saison, matchs déjà joués
  let sb = 0, sx = 0;
  const shots = f.rows.map(r => {
    const xg = xgv4Predict_(r), cal = ex(lo(Math.max(1e-5, Math.min(1 - 1e-5, xg))) + niv);
    sb += r.goal; sx += xg;
    return { r: r, xg: xg, cal: cal };
  });
  f.st.b = st.b + sb; f.st.x = st.x + sx;
  const noPres = !shots.some(s => s.r.F0 > 0) && shots.length > 0;   // aucun patineur repéré : sur-glace manquant
  // une ligne par patineur présent dans les présences (comme jm_*.parquet -> pg.py) ; match sans présences : aucune ligne (Python : xG manquant)
  const P = {};
  Object.keys(g.skaters).forEach(id => { if (g.pos[id] !== 'G') P[id] = { ixg: 0, ishots: 0, ongf: 0, onga: 0, onxgf: 0, onxga: 0, g: 0, a1: 0, a2: 0 }; });
  shots.forEach(s => {
    const r = s.r;
    if (r.shooter > 0 && P[r.shooter]) { const o = P[r.shooter]; o.ixg += s.cal; o.ishots += 1; }
    for (let i = 0; i < 6; i++) {
      if (P[r['F' + i]]) { const o = P[r['F' + i]]; o.ongf += r.goal; o.onxgf += s.cal; }
      if (P[r['A' + i]]) { const o = P[r['A' + i]]; o.onga += r.goal; o.onxga += s.cal; }
    }
  });
  if (noPres) Object.keys(P).forEach(id => { ['ongf', 'onga', 'onxgf', 'onxga'].forEach(k => { P[id][k] = null; }); });
  Object.keys(g.pts).forEach(id => { if (P[id]) { P[id].g = g.pts[id].G; P[id].a1 = g.pts[id].A1; P[id].a2 = g.pts[id].A2; } });
  return { gid: gid, date: g.date, season: g.season, players: P, shots: shots, st: f.st, noPres: noPres, nShifts: g.nShifts, game: g };
}

// ---- présences de secours : rapports HTML officiels (TH = domicile, TV = visiteur), même format que l'API shiftcharts (shifts_html.py)
function xgv4ParseHtmlShifts_(html) {
  const out = [], idx = [], re = /class="playerHeading/g; let m;
  while ((m = re.exec(html))) idx.push(m.index);
  idx.push(html.length);
  const ROW = /\|(\d+)\|(\d|OT)\|(\d+:\d\d) \/ \d+:\d\d\|(\d+:\d\d) \/ \d+:\d\d\|(\d+:\d\d)/g;
  const mmss = s => { const a = s.split(':'); return (+a[0]) * 60 + (+a[1]); };
  for (let i = 0; i + 1 < idx.length; i++) {
    const blk = html.slice(idx[i], idx[i + 1]).replace(/&nbsp;/g, ' ').replace(/<[^>]+>/g, '|').replace(/\|\s*(\|\s*)+/g, '|').replace(/\s+/g, ' ');
    let h = /^class="playerHeading[^>]*?>?\s*\|?\s*(?:[^>]*>)?\s*(\d+)\s+([^|]+)\|/.exec(blk) || />(\d+)\s+([^|]+)\|/.exec(blk);
    if (!h) continue;
    const num = +h[1]; let r; ROW.lastIndex = 0;
    while ((r = ROW.exec(blk))) out.push({ num: num, period: r[2] === 'OT' ? 4 : +r[2], start: mmss(r[3]), end: mmss(r[4]) });
  }
  return out;
}
function xgv4HtmlShifts_(gid, pbp, fetchText) {
  const s = Math.floor(gid / 1000000), code = String(gid).slice(4), fmt = v => ('0' + Math.floor(v / 60)).slice(-2) + ':' + ('0' + v % 60).slice(-2);
  const roster = {}; (pbp.rosterSpots || []).forEach(r => { if (r.sweaterNumber != null) roster[r.teamId + '|' + r.sweaterNumber] = r.playerId; });
  const res = [];
  for (const sp of [['homeTeam', 'TH'], ['awayTeam', 'TV']]) {
    const tid = pbp[sp[0]].id, ab = pbp[sp[0]].abbrev;
    const html = fetchText(`https://www.nhl.com/scores/htmlreports/${s}${s + 1}/${sp[1]}${code}.HTM`);
    if (!html) return null;
    xgv4ParseHtmlShifts_(html).forEach(r => {
      const pid = roster[tid + '|' + r.num];
      if (pid != null) res.push({ playerId: pid, teamAbbrev: ab, period: r.period, startTime: fmt(r.start), endTime: fmt(r.end) });
    });
  }
  return res;
}
