/**
 * Doctor Strange (patineurs) — portage Apps Script, MODE OMBRE (J3). Recette : labo-cloud/chaine/strange_lib.py + strange_prod.py.
 *  ds  = FP/match Strange  = formule (K par stat et poste, demi-vies, rôle) + corrections ridge (xG V4, chance façon Kodo, mérite, confiance de l'entraîneur)
 *  ds0 = formule Strange seule (X0sh), sans les corrections
 * Entrées : journaux de match de la saison (J3Store), cumuls xG V4 par joueur, tables d'avant-saison (StrangeTables.gs), constantes (StrangeParams.gs).
 * Les moyennes et sommes mobiles reproduisent pandas à l'identique (sommes compensées de Kahan, règle des valeurs répétées) : test Node.
 * Rien ici ne touche à Xavier (modelSkater_) : seul j3Annotate_ (J3Store.gs) lit ces résultats, dans des champs à part (ds, ds0).
 */
const STRANGE_ST = ['g', 'a', 'ppp', 'shp', 'sog', 'hit', 'blk'];

// ---- fenêtres mobiles façon pandas (rolling(w, min_periods).sum()/.mean(), expanding().mean())
function strangeRoll_(w, minp, mean) { return { w: w, minp: minp, mean: !!mean, vals: [], sum: 0, ca: 0, cr: 0, nobs: 0, ncons: 0, prev: null, i: 0 }; }
function strangeRollAdd_(R, val) {
  if (R.i === 0) { R.prev = val; R.ncons = 0; R.sum = 0; R.ca = 0; R.cr = 0; R.nobs = 0; }
  else if (R.w && R.vals.length === R.w) {
    const old = R.vals.shift();
    if (old === old) { R.nobs--; const y = -old - R.cr, t = R.sum + y; R.cr = t - R.sum - y; R.sum = t; }
  }
  if (val === val) { R.nobs++; const y = val - R.ca, t = R.sum + y; R.ca = t - R.sum - y; R.sum = t; if (val === R.prev) R.ncons++; else R.ncons = 1; R.prev = val; }
  if (R.w) R.vals.push(val);
  R.i++;
  if (!(R.nobs >= R.minp && (R.nobs > 0 || !R.mean))) return NaN;
  if (R.mean) return R.ncons >= R.nobs ? R.prev : R.sum / R.nobs;
  return R.ncons >= R.nobs ? R.prev * R.nobs : R.sum;
}
// rang dans un groupe, comme pandas rank(ascending=False, method='average') ; NaN -> NaN
function strangeRank_(vals) {
  const idx = vals.map((v, i) => i).filter(i => vals[i] === vals[i]).sort((a, b) => vals[b] - vals[a]);
  const out = vals.map(() => NaN);
  for (let i = 0; i < idx.length;) {
    let j = i; while (j + 1 < idx.length && vals[idx[j + 1]] === vals[idx[i]]) j++;
    const r = (i + j + 2) / 2; for (let q = i; q <= j; q++) out[idx[q]] = r;
    i = j + 1;
  }
  return out;
}

// ---- variables de la dernière ligne de chaque patineur (feats_core last=True + add_xg), à partir des journaux
// logs : { pid: [[gid, team, grp, toi_s, g, a, ppp, shp, sog, hit, blk], ...] } ; dates : { gid: 'aaaa-mm-jj' } ; xg : { pid: [ixg, ongf, onxgf, nb matchs couverts] }
function strangeFeatures_(logs, dates, xg, tables, P) {
  const SC = P.bareme, HL = Object.keys(P.lam).map(Number), lam = P.lam;
  const rows = [], byP = {};
  Object.keys(logs).forEach(pid => {
    const L = logs[pid].map(r => ({ pid: pid, gid: r[0], team: r[1], grp: r[2], toi: r[3] / 60, g: r[4], a: r[5], ppp: r[6], shp: r[7], sog: r[8], hit: r[9], blk: r[10], date: dates[r[0]] || '' }))
      .filter(r => r.toi > 0)
      .sort((x, y) => (x.date < y.date ? -1 : x.date > y.date ? 1 : x.gid - y.gid));
    if (!L.length) return;
    const t10 = strangeRoll_(10, 5), p10 = strangeRoll_(10, 5), E = {};
    HL.forEach(h => { E[h] = { S: {}, N: 0 }; STRANGE_ST.concat(['toi']).forEach(c => { E[h].S[c] = 0; }); });
    const o = {}; STRANGE_ST.concat(['toi']).forEach(c => { o[c] = 0; });
    L.forEach((r, i) => {
      r.k = i + 1; r.pts = r.g + r.a;
      const a = strangeRollAdd_(t10, r.toi), b = strangeRollAdd_(p10, r.pts);
      r.toi10 = a / 10; r.pts60 = b / a * 60;
      STRANGE_ST.forEach(c => { o[c] += r[c]; });
      HL.forEach(h => { const e = E[h], l = lam[h]; STRANGE_ST.concat(['toi']).forEach(c => { e.S[c] = l * e.S[c] + r[c]; }); e.N = l * e.N + 1; });
      rows.push(r);
    });
    const last = L[L.length - 1];
    last.o = Object.assign({}, o); last.E = {}; HL.forEach(h => { last.E[h] = { S: Object.assign({}, E[h].S), N: E[h].N }; });
    byP[pid] = L;
  });
  // rangs dans le match, par équipe et poste
  const G = {};
  rows.forEach(r => { const k = r.gid + '|' + r.team + '|' + r.grp; (G[k] = G[k] || []).push(r); });
  Object.keys(G).forEach(k => {
    const g = G[k], rp = strangeRank_(g.map(r => r.pts60)), rt = strangeRank_(g.map(r => r.toi10)), rk = strangeRank_(g.map(r => r.toi));
    g.forEach((r, i) => { r.rk_p = rp[i]; r.rk_t = rt[i]; r.merit_pts = r.rk_t - r.rk_p; r.rk = rk[i]; });
  });
  const out = {};
  Object.keys(byP).forEach(pid => {
    const L = byP[pid], r5 = strangeRoll_(5, 3, true), ra = strangeRoll_(0, 1, true), rk5 = [];
    let rkall = NaN;
    L.forEach(r => { rk5.push(strangeRollAdd_(r5, r.rk)); rkall = strangeRollAdd_(ra, r.rk); });
    const n = L.length, r = L[n - 1], k5 = rk5[n - 1], prev5 = n > 5 ? rk5[n - 6] : NaN, d_rk5 = prev5 - k5;
    const T = tables[pid] || [], b = {}; STRANGE_ST.forEach((c, i) => { b[c] = T[i] == null ? NaN : T[i]; });
    const C = { pid: pid, team: r.team, grp: r.grp, n: n, F: r.grp !== 'D' ? 1 : 0, date: r.date, gid: r.gid, o: r.o, E: r.E, b: b,
      toi_ly: T[7] == null ? NaN : T[7], ipp_car: T[8] == null ? NaN : T[8], ppg_car: T[9] == null ? NaN : T[9],
      rk_t: r.rk_t, merit_pts: r.merit_pts, rk5: k5, d_rk5: d_rk5, promo: d_rk5 >= 2 ? 1 : 0, demo: d_rk5 <= -2 ? 1 : 0, rk_vs_all: rkall - k5 };
    C.o_fp = STRANGE_ST.reduce((s, c) => s + SC[c] * C.o[c], 0) / n;
    C.base_fp_h = STRANGE_ST.reduce((s, c) => s + SC[c] * C.b[c], 0);
    const x = xg[pid] || [0, 0, 0, 0], ok = x[3] > 0, cg = C.o.g, ca = C.o.a;
    C.fin = ok ? (cg - x[0]) / n : NaN; C.onl = ok ? (x[1] - x[2]) / n : NaN;
    C.ipp = ok ? (x[1] === 0 ? NaN : (cg + ca) / x[1]) : NaN;
    C.d_ipp = C.ipp - C.ipp_car; C.kluck = (C.ipp_car * x[1] - (cg + ca)) / n; C.d_car = (cg + ca) / n - C.ppg_car;
    out[pid] = C;
  });
  return out;
}
// formule x0 (x0row) : SC × (k·base·rôle + S) / (k + N)
function strangeX0_(C, b, P) {
  const SC = P.bareme, isD = C.F === 0, rh = b.rh;
  const toi_r = rh ? C.E[rh].S.toi / C.E[rh].N : NaN;            // (rh = 0 non utilisé en production)
  let role = Math.pow(Math.max(0.6, Math.min(1.6, toi_r / C.toi_ly)), b.r); if (!(role === role)) role = 1;
  let out = 0; const parts = {};
  STRANGE_ST.forEach(c => {
    const h = b.H[c], S = h ? C.E[h].S[c] : C.o[c], N = h ? C.E[h].N : C.n, k = P.KAPP[c] * (isD ? b.KD[c] : b.K[c]);
    const bb = C.b[c] * (P.ROLE.indexOf(c) >= 0 ? role : 1);
    parts[c] = SC[c] * (k * bb + S) / (k + N); out += parts[c];
  });
  return { x0: out, parts: parts, role: role };
}
// ridge en espace brut (strange_prod_constantes.json) : constante + Σ poids × (valeur ou imputation) + poids_si_manquant ; colonnes c et c/√n
function strangeRidge_(C, R) {
  const rn = Math.sqrt(C.n);
  let s = R.constante;
  R.colonnes.forEach(col => {
    const nm = col.nom, base = nm.slice(-2) === '_x' ? nm.slice(0, -2) : nm;
    let v = C[base]; v = (v == null) ? NaN : v;
    if (nm !== base) v = v / rn;
    const miss = !(v === v);
    s += col.poids * (miss ? col.imputation : v) + (miss ? col.poids_si_manquant : 0);
  });
  return s;
}
// tous les patineurs : { pid: { ds, ds0, n, … } } ; pas de base v7.1 -> pas de projection (comme le labo)
function strangeAll_(logs, dates, xg, tables, P) {
  const F = strangeFeatures_(logs, dates, xg, tables, P), out = {};
  Object.keys(F).forEach(pid => {
    const C = F[pid];
    if (!(C.b.g === C.b.g)) return;
    const x = strangeX0_(C, P.formule, P); C.X0sh = x.x0;
    const corr = strangeRidge_(C, P.ridge);
    out[pid] = { ds: C.X0sh + corr, ds0: C.X0sh, n: C.n, corr: corr, role: x.role, C: C };
  });
  return out;
}
