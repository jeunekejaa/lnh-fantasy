/**
 * JOURNAL SCELLÉ — capture hebdomadaire automatique, sans Claude (installée le 3 janv. 2027 ; 1re capture : lundi 4 janv. 2027).
 * Chaque lundi vers 9 h 50 (Toronto), avant les matchs, ajoute à l'onglet JOURNAL_SCELLÉ une ligne par joueur pour :
 *   app   : FP/match de « PJ Courant » × matchs de son équipe dans la semaine (lundi → dimanche) ;
 *   d-1.1 : arbres de d-1.1 (D11Model.gs, D11Tables.gs), variables calculées ici à partir des matchs AVANT le lundi ;
 *   m-1.0 : ½ app + ½ d-1.1 (valeurs arrondies telles qu'écrites, donc refaisable à partir du journal) ;
 *   g-1.0 : % de partir au 1er match de la semaine (formule startProb_ de l'assistant-1.0, coefficients G10) et départs attendus.
 * Règles : AJOUT SEULEMENT (jamais de modification) ; une semaine (ou une version d'une semaine) déjà capturée n'est jamais réécrite ;
 *   une étape qui échoue donne une ligne « trou » avec la raison, jamais de valeurs inventées ; données manquantes ≠ 0.
 * Sources (déjà utilisées par l'app) : API stats LNH (rapports par match : skater/summary, skater/realtime, skater/timeonice, goalie/summary),
 *   calendrier api-web, onglet PJ Courant. Matchs des semaines terminées gardés dans la feuille cachée « JOURNAL Données ».
 * Installation AUTOMATIQUE (Auto.gs, à la 1re mise à jour des données) : journalInstall_() crée 2 déclencheurs, le lundi vers 9 h 50 et,
 *   en 2e essai, vers 10 h 30 (Toronto). Le 2e essai ne fait QUE les versions dont la 1re capture n'a donné qu'un « trou » :
 *   il AJOUTE leurs lignes (la ligne « trou » reste ; un 2e trou s'écrit « …-trou2 ») ; une version déjà capturée n'est jamais réécrite.
 * Arrêt : menu 🤖 « stop journal » (ou POST what=auto&stop=journal) → journalUninstall_(). Essai sans écrire : journalPreview().
 * Ne modifie rien d'autre dans l'app (lit PJ Courant et, pour les modes ombre et « officiel » / « xavier », le snapshot ; n'écrit ni dans Xavier, ni W0, ni le snapshot).
 */
const JN = { SHEET: 'JOURNAL_SCELLÉ', DATA: 'JOURNAL Données', TZ: 'America/Toronto', HOUR: 9, MINUTE: 50, HANDLER: 'journalCaptureHebdo',
  HANDLER2: 'journalCaptureEssai2', HOUR2: 10, MINUTE2: 30,
  VERSIONS: ['app', 'd-1.1', 'm-1.0', 'g-1.0', 'ajouts-1.5', 'lineq', 'g-gsax', 'officiel', 'xavier'], NCOL: 13,
  SINCE: { 'ajouts-1.5': '2027-01-04', 'lineq': '2027-01-04', 'g-gsax': '2027-01-04', 'officiel': '2027-01-04', 'xavier': '2027-01-04' },  /* version notée à partir de cette semaine seulement : une semaine déjà scellée ne reçoit jamais de nouvelle version */ PART: 45000, FRESH_DAYS: 8, ACTIVE_DAYS: 30, HIST: 30, BRANCH: 0.005,
  BUDGET_MS: 300000, HEAD: ['id ligne', 'horodatage', 'type', 'semaine', 'version', 'joueur', 'id LNH', 'équipe', 'matchs prévus', 'valeur', 'valeur semaine', 'conseil ou choix', 'note'],
  G10: { autre: -6.0958, lsh10: 0.4915, lshs: 0.361, b2b2: 0.0912, b2b1: -0.0802, x_shb: -1.172, rest: 0.1114, dslq: -0.1754, dsl1: -0.6256,
         started_last: -0.3845, streak: -0.059, x_b2b: -0.6256, x_lga: -0.1836, x_lW: 0.2967, x_lsa: 0.2031, gsla_q: -0.8561, others_active: -0.5914, x_oth: -1.4681 } };

// ---------------------------------------------------------------- points d'entrée (publics : déclencheur et menu Exécuter)
function journalCaptureHebdo() { return journalCapture_({}); }
function journalCaptureEssai2() { return journalCapture_({ retry: true }); }   // 2e essai du lundi (10 h 30) : seulement les versions en trou
function journalInstall() { return journalInstall_(); }
function journalUninstall() { return journalUninstall_(); }
function journalPreview() {                     // essai complet du lundi courant (ou du dernier lundi), sans rien écrire (ni journal, ni cache)
  const t = jnYmd_(new Date()), m = addDays_(t, -((jnDow_(t) + 6) % 7)), r = journalCapture_({ monday: m, dry: true });
  const s = typeof r === 'string' ? r : 'essai ' + r.semaine + ' : ' + r.rows.length + ' lignes ' + JSON.stringify(r.count) + ' ; trous ' + JSON.stringify(r.holes) + ' (' + r.sec + ' s)';
  console.log(s); return s;
}

function journalInstall_() {
  journalUninstall_();
  ScriptApp.newTrigger(JN.HANDLER).timeBased().onWeekDay(ScriptApp.WeekDay.MONDAY).atHour(JN.HOUR).nearMinute(JN.MINUTE).inTimezone(JN.TZ).create();
  ScriptApp.newTrigger(JN.HANDLER2).timeBased().onWeekDay(ScriptApp.WeekDay.MONDAY).atHour(JN.HOUR2).nearMinute(JN.MINUTE2).inTimezone(JN.TZ).create();
  return 'déclencheurs installés : ' + JN.HANDLER + ' chaque lundi vers ' + JN.HOUR + ' h ' + JN.MINUTE + ', 2e essai ' + JN.HANDLER2 + ' vers ' + JN.HOUR2 + ' h ' + JN.MINUTE2 + ' (' + JN.TZ + ')';
}
function journalUninstall_() {
  let n = 0;
  ScriptApp.getProjectTriggers().forEach(t => { if (t.getHandlerFunction() === JN.HANDLER || t.getHandlerFunction() === JN.HANDLER2) { ScriptApp.deleteTrigger(t); n++; } });
  return n + ' déclencheur(s) retiré(s)';
}

// ---------------------------------------------------------------- outils
function jnYmd_(d) { return Utilities.formatDate(d, JN.TZ, 'yyyy-MM-dd'); }
function jnDow_(ymd) { return new Date(ymd + 'T12:00:00Z').getUTCDay(); }                     // 0 = dimanche, 1 = lundi
function jnMean_(a) { if (!a.length) return NaN; let s = 0; for (let i = 0; i < a.length; i++) s += a[i]; return s / a.length; }
// moyenne de pandas (groupby().mean()) : somme compensée de Kahan dans l'ordre des lignes, puis ÷ n (même arrondi binaire que le labo)
function jnMeanK_(a) {
  if (!a.length) return NaN;
  let s = 0, c = 0;
  for (let i = 0; i < a.length; i++) { const y = a[i] - c, t = s + y; c = t - s - y; if (c !== c) c = 0; s = t; }
  return s / a.length;
}
function jnNum_(v) { return v == null || v === '' ? NaN : +v; }
// arrondi de numpy / pandas (.round) : x × 10^d, arrondi au pair le plus proche, ÷ 10^d
function jnRoundNp_(x, d) {
  if (!isFinite(x)) return x;
  const k = Math.pow(10, d), y = x * k, f = Math.floor(y), r = y - f;
  const n = r > 0.5 ? f + 1 : r < 0.5 ? f : (f % 2 === 0 ? f : f + 1);
  return n / k;
}
// arrondi de Python round(x, d) : valeur décimale exacte du double, égalité -> chiffre pair
function jnRoundPy_(x, d) {
  if (!isFinite(x)) return x;
  const neg = x < 0, s = Math.abs(x).toFixed(Math.min(100, d + 40)), p = s.indexOf('.');
  const keep = s.slice(0, p + 1 + d), rest = s.slice(p + 1 + d);
  let up = rest[0] > '5' || (rest[0] === '5' && /[1-9]/.test(rest.slice(1)));
  if (rest[0] === '5' && !/[1-9]/.test(rest.slice(1))) { const last = keep.replace('.', '').slice(-1); up = (+last) % 2 === 1; }
  let v = +keep; if (up) v = +(v + Math.pow(10, -d)).toFixed(d);
  return neg ? -v : v;
}
function jnFp_(r) { return 3 * r.g + 2 * r.a + 0.5 * r.ppp + 0.5 * r.shp + 0.2 * r.sog + 0.2 * r.hit + 0.4 * r.blk; }   // sans boni de tour du chapeau (comme le labo)

// ---------------------------------------------------------------- la capture
/** opts : { monday: 'AAAA-MM-JJ' (sinon aujourd'hui, qui doit être un lundi), force: écrire même si ce n'est pas lundi, dry: ne rien écrire, now: Date,
 *          retry: 2e essai — refait SEULEMENT les versions dont la semaine n'a qu'une ligne « trou » (une seule fois : jamais après un 2e trou) } */
function journalCapture_(opts) {
  opts = opts || {};
  const t0 = Date.now(), now = opts.now || new Date(), today = jnYmd_(now), W = opts.monday || today;
  if (jnDow_(W) !== 1) return 'pas un lundi (' + W + ') : rien à faire';
  if (!opts.monday && !opts.force && today !== W) return 'pas lundi : rien à faire';
  // verrou de l'utilisateur (pas celui du script : les mises à jour de l'app le gardent plusieurs minutes et ne doivent ni bloquer ni être bloquées)
  const lock = LockService.getUserLock();
  if (!lock.tryLock(60000)) return 'autre capture en cours : rien fait';
  try {
    const ss = SpreadsheetApp.getActiveSpreadsheet();
    const open_ = () => { const d = jnDone_(ss, W), h = jnHoleOnly_(ss, W); return JN.VERSIONS.filter(v => !(JN.SINCE[v] && W < JN.SINCE[v]) && (!d[v] || (opts.retry && h[v] === 1))); };
    let todo = open_();
    if (!todo.length) return 'semaine ' + W + ' déjà capturée' + (opts.retry ? ' (aucun trou à reprendre)' : '') + ' : rien réécrit';
    const ts = Utilities.formatDate(now, JN.TZ, 'yyyy-MM-dd HH:mm'), rows = [], holes = {}, info = {}, res = {};
    const msg = e => String(e && e.message || e).slice(0, 400), fail = (v, why) => { if (!holes[v]) holes[v] = why; };
    const step = (v, fn) => {
      if (holes[v]) return null;
      if (Date.now() - t0 > JN.BUDGET_MS) { fail(v, 'temps dépassé (limite de ' + JN.BUDGET_MS / 60000 + ' min) avant cette étape'); return null; }
      try { return fn(); } catch (e) { fail(v, msg(e)); return null; }
    };
    // 1) calendrier de la semaine (+ la semaine d'avant et d'après pour g-1.0)
    let sch = null, data = null;
    try { sch = jnSchedule_(W); } catch (e) { JN.VERSIONS.forEach(v => fail(v, 'calendrier LNH inaccessible : ' + msg(e))); }
    // 2) matchs de la saison avant le lundi (API stats LNH, par match)
    if (sch) {
      try { data = jnSeasonData_(ss, W, !!opts.dry, t0 + JN.BUDGET_MS - 60000); } catch (e) { ['d-1.1', 'g-1.0'].forEach(v => fail(v, 'matchs LNH (API stats) : ' + msg(e))); }
    }
    // 3) app (si déjà scellée cette semaine, m-1.0 reprend les valeurs scellées)
    res.app = todo.indexOf('app') >= 0 ? step('app', () => jnApp_(ss, W, sch, data)) : jnSealedApp_(ss, W);
    // 4) d-1.1
    res.d11 = step('d-1.1', () => jnD11_(W, sch, data));
    // 5) m-1.0
    if (!res.app) fail('m-1.0', 'dépend de app (trou' + (holes.app ? ' : ' + holes.app.slice(0, 200) : '') + ')');
    if (!res.d11) fail('m-1.0', 'dépend de d-1.1 (trou' + (holes['d-1.1'] ? ' : ' + holes['d-1.1'].slice(0, 200) : '') + ')');
    res.m10 = step('m-1.0', () => jnM10_(res.app, res.d11));
    // 6) g-1.0
    res.g10 = step('g-1.0', () => jnG10_(W, sch, data));
    // 7) modes ombre notés chaque semaine (aucun conseil ni projection affichés ne changent) : voir Ajouts.gs
    res.lq = todo.indexOf('lineq') < 0 ? null : step('lineq', () => { if (typeof jnLineq_ !== 'function') throw new Error('Ombres.gs absent'); return jnLineq_(ss, W, sch); });
    res.gx = todo.indexOf('g-gsax') < 0 ? null : step('g-gsax', () => { if (typeof jnGsax_ !== 'function') throw new Error('Ombres.gs absent'); return jnGsax_(ss, W, sch); });
    res.of = todo.indexOf('officiel') < 0 ? null : step('officiel', () => { if (typeof jnModel_ !== 'function') throw new Error('Ombres.gs absent'); return jnModel_(ss, W, sch, 'officiel'); });
    res.xv = todo.indexOf('xavier') < 0 ? null : step('xavier', () => { if (typeof jnModel_ !== 'function') throw new Error('Ombres.gs absent'); return jnModel_(ss, W, sch, 'xavier'); });
    res.aj = todo.indexOf('ajouts-1.5') < 0 ? null : step('ajouts-1.5', () => { if (typeof jnAjouts_ !== 'function') throw new Error('Ajouts.gs absent'); return jnAjouts_(ss, W, sch); });
    // lignes
    const add = (ver, list, txt) => {
      if (holes[ver]) { rows.push([W + '-H-' + ver + '-trou' + (opts.retry && jnHoleOnly_(ss, W)[ver] ? '2' : ''), ts, 'hebdo', W, ver, '', '', '', '', '', '', 'trou', holes[ver] + (opts.retry ? ' (2e essai)' : '')]); return; }
      list.forEach((r, i) => rows.push([W + '-H-' + ver + '-' + ('000' + (i + 1)).slice(-4), ts, 'hebdo', W, ver, r.name, r.id, r.team, r.n, r.v, r.vs, r.choice || '', (r.note ? r.note + ' ; ' : '') + 'voir ' + W + '-H-' + ver + '-info']));
      rows.push([W + '-H-' + ver + '-info', ts, 'hebdo', W, ver, '', '', '', '', '', '', '', txt]);
    };
    if (todo.indexOf('app') >= 0) add('app', res.app ? res.app.rows : [], res.app && res.app.info);
    if (todo.indexOf('d-1.1') >= 0) add('d-1.1', res.d11 ? res.d11.rows : [], res.d11 && res.d11.info);
    if (todo.indexOf('m-1.0') >= 0) add('m-1.0', res.m10 ? res.m10.rows : [], res.m10 && res.m10.info);
    if (todo.indexOf('g-1.0') >= 0) add('g-1.0', res.g10 ? res.g10.rows : [], res.g10 && res.g10.info);
    if (todo.indexOf('ajouts-1.5') >= 0) add('ajouts-1.5', res.aj ? res.aj.rows : [], res.aj && res.aj.info);
    if (todo.indexOf('lineq') >= 0) add('lineq', res.lq ? res.lq.rows : [], res.lq && res.lq.info);
    if (todo.indexOf('g-gsax') >= 0) add('g-gsax', res.gx ? res.gx.rows : [], res.gx && res.gx.info);
    if (todo.indexOf('officiel') >= 0) add('officiel', res.of ? res.of.rows : [], res.of && res.of.info);
    if (todo.indexOf('xavier') >= 0) add('xavier', res.xv ? res.xv.rows : [], res.xv && res.xv.info);
    const count = {}; rows.forEach(r => { count[r[4]] = (count[r[4]] || 0) + 1; });
    const sec = Math.round((Date.now() - t0) / 1000);
    if (opts.dry) return { dry: true, semaine: W, rows: rows, count: count, holes: holes, sec: sec };
    // vérification juste avant d'écrire (sous verrou) : rien de cette semaine n'est réécrit
    const open2 = open_(), keep = rows.filter(r => open2.indexOf(r[4]) >= 0);
    if (keep.length) jnAppend_(ss, keep);
    const out = 'semaine ' + W + ' : ' + keep.length + ' lignes ajoutées ' + JSON.stringify(count) + (Object.keys(holes).length ? ' ; trous : ' + Object.keys(holes).join(', ') : '') + ' (' + sec + ' s)';
    console.log(out);
    return out;
  } finally { lock.releaseLock(); }
}

// versions déjà capturées pour la semaine W (type « hebdo ») : { version: true }
function jnDone_(ss, W) {
  const sh = ss.getSheetByName(JN.SHEET), out = {};
  if (!sh || sh.getLastRow() < 2) return out;
  sh.getRange(2, 3, sh.getLastRow() - 1, 3).getValues().forEach(r => {
    const wk = r[1] instanceof Date ? jnYmd_(r[1]) : String(r[1]).slice(0, 10);
    if (String(r[0]) === 'hebdo' && wk === W) out[String(r[2])] = true;
  });
  return out;
}
// versions de la semaine W qui n'ont QUE des lignes « trou » : { version: nombre de trous } (pour le 2e essai du lundi)
function jnHoleOnly_(ss, W) {
  const sh = ss.getSheetByName(JN.SHEET), n = {}, other = {}, out = {};
  if (!sh || sh.getLastRow() < 2) return out;
  sh.getRange(2, 3, sh.getLastRow() - 1, 10).getValues().forEach(r => {
    const wk = r[1] instanceof Date ? jnYmd_(r[1]) : String(r[1]).slice(0, 10), v = String(r[2]);
    if (String(r[0]) !== 'hebdo' || wk !== W) return;
    if (String(r[9]) === 'trou') n[v] = (n[v] || 0) + 1; else other[v] = true;
  });
  Object.keys(n).forEach(v => { if (!other[v]) out[v] = n[v]; });
  return out;
}
// lignes app déjà scellées pour la semaine W (pour m-1.0) : { rows: [ {id, v} ] } ou null
function jnSealedApp_(ss, W) {
  const sh = ss.getSheetByName(JN.SHEET); if (!sh || sh.getLastRow() < 2) return null;
  const rows = [];
  sh.getRange(2, 1, sh.getLastRow() - 1, 11).getValues().forEach(r => {
    const wk = r[3] instanceof Date ? jnYmd_(r[3]) : String(r[3]).slice(0, 10);
    if (String(r[2]) === 'hebdo' && wk === W && String(r[4]) === 'app' && r[6] !== '' && r[9] !== '' && isFinite(+r[9])) rows.push({ id: +r[6], v: +r[9] });
  });
  return rows.length ? { rows: rows, sealed: true } : null;
}
function jnAppend_(ss, rows) {
  let sh = ss.getSheetByName(JN.SHEET);
  if (!sh) sh = ss.insertSheet(JN.SHEET);
  if (sh.getLastRow() === 0) sh.getRange(1, 1, 1, JN.NCOL).setValues([JN.HEAD]);                // en-tête seulement si l'onglet est vide
  const r0 = Math.max(sh.getLastRow(), 1) + 1;
  sh.getRange(r0, 1, rows.length, 4).setNumberFormat('@');            // id, horodatage, type, semaine : gardés en texte
  sh.getRange(r0, 1, rows.length, JN.NCOL).setValues(rows.map(r => r.map(v => (v == null || (typeof v === 'number' && !isFinite(v))) ? '' : v)));
}

// ---------------------------------------------------------------- calendrier (api-web) : semaine W, plus W-7 et W+7
function jnSchedule_(W) {
  const days = [addDays_(W, -7), W, addDays_(W, 7)], seen = {}, games = [];
  fetchJsonAll_(days.map(d => `${WEB}/schedule/${d}`)).forEach((j, k) => {
    const a = days[k], b = addDays_(a, 6);
    (j.gameWeek || []).forEach(day => (day.games || []).forEach(g => {
      if (g.gameType !== CONFIG.GAME_TYPE || seen[g.id] || day.date < a || day.date > b) return;
      seen[g.id] = 1; games.push({ id: g.id, d: day.date, home: g.homeTeam.abbrev, away: g.awayTeam.abbrev });
    }));
  });
  const end = addDays_(W, 6), wk = games.filter(g => g.d >= W && g.d <= end);
  if (!wk.length) throw new Error('aucun match de saison régulière du ' + W + ' au ' + end);
  const byTeam = {};                                                      // équipe -> dates de ses matchs (3 semaines), triées
  games.forEach(g => [g.home, g.away].forEach(t => { (byTeam[t] = byTeam[t] || []).push(g.d); }));
  Object.keys(byTeam).forEach(t => byTeam[t].sort());
  return { W: W, end: end, wk: wk, dates: byTeam };
}
// une ligne par équipe et match de la semaine, triées par équipe puis date : { team, opp, home, d, b2b }
function jnWeekRows_(sch) {
  const R = [];
  sch.wk.forEach(g => { R.push({ team: g.home, opp: g.away, home: 1, d: g.d }); R.push({ team: g.away, opp: g.home, home: 0, d: g.d }); });
  R.sort((x, y) => (x.team < y.team ? -1 : x.team > y.team ? 1 : (x.d < y.d ? -1 : x.d > y.d ? 1 : 0)));
  R.forEach((r, i) => { r.b2b = i > 0 && R[i - 1].team === r.team && dayDiff_(R[i - 1].d, r.d) === 1 ? 1 : 0; });
  return R;
}

// ---------------------------------------------------------------- matchs de la saison (API stats LNH, par match), avec cache par semaine
// Retour : { sk: [ {gid, d, pid, team, D, g, a, ppp, shp, sog, hit, blk, toi, pptoi} ], gk: [ {gid, d, pid, team, st, ga, sa, w} ], names: {pid: nom}, n: matchs }
function jnSeasonData_(ss, W, dry, deadline) {
  const y0 = +String(CONFIG.SEASON).slice(0, 4), start = CONFIG.SEASON_START || (y0 + '-09-01');
  let a = addDays_(start, -((jnDow_(start) + 6) % 7));                   // lundi de la semaine du début
  const wins = []; while (a < W) { wins.push(a); a = addDays_(a, 7); }
  const cache = jnCacheRead_(ss), todo = wins.filter(w => !cache[w] || addDays_(w, 6) > addDays_(W, -JN.FRESH_DAYS));
  // par paquets de 4 semaines, les plus anciennes d'abord ; les semaines terminées sont gardées au fur et à mesure (une 1re capture trop longue reprend où elle s'est arrêtée)
  for (let k = 0; k < todo.length; k += 4) {
    if (deadline && Date.now() > deadline) throw new Error('temps dépassé pendant la lecture des matchs (' + k + ' semaines sur ' + todo.length + ' lues et gardées ; relancer journalCaptureHebdo)');
    const chunk = todo.slice(k, k + 4), got = jnFetchWindows_(chunk, W), put = [];
    chunk.forEach(w => { cache[w] = got[w]; if (addDays_(w, 6) <= addDays_(W, -JN.FRESH_DAYS)) put.push(w); });
    if (put.length && !dry) jnCacheWrite_(ss, put.map(w => [w, cache[w]]));
  }
  const out = { sk: [], gk: [], names: {}, n: 0 };
  wins.forEach(w => { const c = cache[w];
    c.s.forEach(r => { if (r[1] < W) out.sk.push({ gid: r[0], d: r[1], pid: r[2], team: r[3], D: r[4], g: r[5], a: r[6], ppp: r[7], shp: r[8], sog: r[9], hit: r[10], blk: r[11], toi: r[12], pptoi: r[13] }); });
    c.g.forEach(r => { if (r[1] < W) out.gk.push({ gid: r[0], d: r[1], pid: r[2], team: r[3], st: r[4], ga: r[5], sa: r[6], w: r[7] }); });
    Object.keys(c.n).forEach(k => { out.names[k] = c.n[k]; });
  });
  const ids = {}; out.gk.forEach(r => { ids[r.gid] = 1; }); out.n = Object.keys(ids).length;
  if (!out.sk.length || !out.gk.length) throw new Error('aucun match de la saison ' + CONFIG.SEASON + ' avant le ' + W);
  return out;
}
const JN_REP = ['skater/summary', 'skater/realtime', 'skater/timeonice', 'goalie/summary'];
function jnFetchWindows_(wins, W) {
  const out = {}; if (!wins.length) return out;
  const url = (p, w, s) => nhlStatsUrl_(p, { from: w, to: addDays_(w, 6) < addDays_(W, -1) ? addDays_(w, 6) : addDays_(W, -1), game: true, start: s, sort: ['gameId', 'playerId'] });
  const jobs = []; wins.forEach(w => JN_REP.forEach(p => jobs.push({ w: w, p: p })));
  const pages = {}, more = [];
  const run = list => { for (let k = 0; k < list.length; k += 30) { const c = list.slice(k, k + 30);
    fetchJsonAll_(c.map(j => url(j.p, j.w, j.s || 0))).forEach((r, i) => { const j = c[i], key = j.w + '|' + j.p;
      (pages[key] = pages[key] || []).push(...((r && r.data) || []));
      if (!j.s) for (let s = 100; s < ((r && r.total) || 0); s += 100) more.push({ w: j.w, p: j.p, s: s }); }); } };
  run(jobs); run(more);
  wins.forEach(w => {
    const P = p => pages[w + '|' + p] || [], key = r => r.gameId + '|' + r.playerId, rt = {}, ti = {}, n = {};
    P('skater/realtime').forEach(r => { rt[key(r)] = r; }); P('skater/timeonice').forEach(r => { ti[key(r)] = r; });
    const s = [], g = [];
    P('skater/summary').forEach(r => {
      const x = rt[key(r)]; if (!x) throw new Error('rapport realtime incomplet (match ' + r.gameId + ', joueur ' + r.playerId + ')');
      const t = ti[key(r)], pp = t && t.ppTimeOnIce != null ? +t.ppTimeOnIce : null;
      s.push([r.gameId, String(r.gameDate).slice(0, 10), r.playerId, r.teamAbbrev, r.positionCode === 'D' ? 1 : 0, r.goals || 0, r.assists || 0, r.ppPoints || 0, r.shPoints || 0,
              r.shots || 0, x.hits || 0, x.blockedShots || 0, r.timeOnIcePerGame == null ? null : +r.timeOnIcePerGame, pp]);
      n[r.playerId] = r.skaterFullName;
    });
    P('goalie/summary').forEach(r => { g.push([r.gameId, String(r.gameDate).slice(0, 10), r.playerId, r.teamAbbrev, (r.gamesStarted || 0) > 0 ? 1 : 0, r.goalsAgainst || 0, r.shotsAgainst || 0, r.wins || 0]); n[r.playerId] = r.goalieFullName; });
    out[w] = { s: s, g: g, n: n };
  });
  return out;
}
function jnCacheRead_(ss) {
  const sh = ss.getSheetByName(JN.DATA), out = {};
  if (!sh || sh.getLastRow() < 1) return out;
  sh.getRange(1, 1, sh.getLastRow(), Math.max(2, sh.getLastColumn())).getValues().forEach(r => {
    const k = String(r[0] || ''); if (!/^\d{4}-\d{2}-\d{2}$/.test(k)) return;
    try { out[k] = JSON.parse(r.slice(1).join('')); } catch (e) { /* cellule abîmée : la semaine sera relue */ }
  });
  return out;
}
function jnCacheWrite_(ss, items) {
  let sh = ss.getSheetByName(JN.DATA);
  if (!sh) { sh = ss.insertSheet(JN.DATA); try { sh.hideSheet(); } catch (e) { /* rien */ } }
  items.forEach(([k, v]) => {
    const js = JSON.stringify(v), parts = [];
    for (let i = 0; i < js.length; i += JN.PART) parts.push(js.slice(i, i + JN.PART));
    sh.getRange(sh.getLastRow() + 1, 1, 1, parts.length + 1).setValues([[k].concat(parts)]);
  });
}

// ---------------------------------------------------------------- équipe actuelle (dernier match joué) et matchs de la semaine
function jnLastTeam_(data) {
  const t = {};
  data.sk.forEach(r => { const o = t[r.pid]; if (!o || r.d > o.d || (r.d === o.d && r.gid > o.gid)) t[r.pid] = r; });
  return t;
}
function jnWeekGames_(sch) { const n = {}; sch.wk.forEach(g => { n[g.home] = (n[g.home] || 0) + 1; n[g.away] = (n[g.away] || 0) + 1; }); return n; }

// ---------------------------------------------------------------- app : PJ Courant × matchs de la semaine
function jnPj_(ss) {
  const sh = ss.getSheetByName('PJ Courant');
  if (!sh || !sh.getLastRow()) throw new Error('onglet PJ Courant absent ou vide');
  const d = JSON.parse(sh.getRange(1, 1, 1, sh.getLastColumn()).getValues()[0].join('')), o = {};
  Object.keys(d).forEach(k => { if (k[0] !== '_' && d[k] && d[k].fpg != null && isFinite(+d[k].fpg)) o[k] = +d[k].fpg; });
  if (!Object.keys(o).length) throw new Error('PJ Courant sans FP/match');
  return o;
}
function jnApp_(ss, W, sch, data) {
  if (!sch) throw new Error('calendrier manquant');
  const pj = jnPj_(ss), n = jnWeekGames_(sch);
  let team = {}, names = {}, src;
  if (data) { const L = jnLastTeam_(data); Object.keys(L).forEach(k => { team[k] = L[k].team; }); names = data.names; src = 'équipe = celle du dernier match joué avant le ' + W + ' (API stats LNH)'; }
  else {                                                                  // secours : cache LNH de l'app (équipe du dernier match lu)
    const c = readCache_(ss); Object.keys(c).forEach(k => { if (c[k].pos !== 'G' && c[k].gp > 0) { team[k] = c[k].team; names[k] = c[k].name; } });
    src = 'équipe = cache LNH de l\'app (API stats LNH inaccessible)';
  }
  const rows = [];
  Object.keys(pj).forEach(k => { const t = team[k]; if (!t || !n[t]) return;
    rows.push({ name: names[k] || '', id: +k, team: t, n: n[t], v: jnRoundNp_(pj[k], 3), vs: jnRoundNp_(pj[k] * n[t], 2), raw: pj[k] }); });
  if (!rows.length) throw new Error('aucun joueur de PJ Courant avec une équipe et un match cette semaine');
  rows.sort((x, y) => y.vs - x.vs || y.v - x.v || x.id - y.id);
  let pjd = ''; try { pjd = PropertiesService.getDocumentProperties().getProperty('PJ_CUR_DATE6') || ''; } catch (e) { /* rien */ }
  return { rows: rows, info: 'source des lignes app : onglet PJ Courant (calculé le ' + (pjd || 'date inconnue') + ', lu le ' + jnYmd_(new Date()) + ', lecture seule) ; matchs prévus = calendrier LNH du ' + W + ' au ' + sch.end + ' ; ' + src +
    ' ; joueurs sans match cette saison ou sans match cette semaine : pas de ligne ; disponibilité (blessures) non appliquée ; ' + rows.length + ' joueurs' };
}

// ---------------------------------------------------------------- d-1.1 : variables (comme d11.features) puis arbres
function jnAgg_(rows, pre, o) {
  const fp = rows.map(r => r.fp), toi = rows.map(r => r.toi).filter(v => v != null && isFinite(v)), pp = rows.map(r => r.pptoi).filter(v => v != null && isFinite(v));
  o[pre + 'gp'] = rows.length; o[pre + 'fp'] = jnMeanK_(fp); o[pre + 'toi'] = jnMeanK_(toi) / 60; o[pre + 'pptoi'] = jnMeanK_(pp) / 60;
  ['g', 'a', 'ppp', 'shp', 'sog', 'hit', 'blk'].forEach(k => { o[pre + k] = jnMeanK_(rows.map(r => r[k])); });
}
function jnD11Features_(W, sch, data) {
  const T = D11_TABLES, s = +String(CONFIG.SEASON).slice(0, 4);
  if (T.season !== s) throw new Error('tables d-1.1 de la saison ' + T.season + ', saison de l\'app ' + s + ' : relancer export_d11.py');
  const by = {};
  data.sk.forEach(r => { if (r.d < W) { r.fp = jnFp_(r); (by[r.pid] = by[r.pid] || []).push(r); } });
  // défense adverse (buts accordés par match, saison en cours, mélangée à la saison précédente avant 10 matchs)
  const tgm = {}; data.gk.forEach(r => { if (r.d >= W) return; const k = r.gid + '|' + r.team; tgm[k] = tgm[k] || { team: r.team, ga: 0 }; tgm[k].ga += r.ga; });
  const t0 = {}; Object.keys(tgm).forEach(k => { const x = tgm[k]; (t0[x.team] = t0[x.team] || []).push(x.ga); });
  const lg = T.lg, WR = jnWeekRows_(sch), WT = {};
  WR.forEach(r => { const g0 = t0[r.opp], n = g0 ? g0.length : 0, ga = g0 ? jnMeanK_(g0) : lg, t1 = T.t1[r.opp] != null ? T.t1[r.opp] : lg;
    r.oga = ((ga * n + t1 * 10) / (n + 10)) / lg; (WT[r.team] = WT[r.team] || []).push(r); });
  const wk = dayDiff_(T.debut, W) / 7, F = [];
  Object.keys(by).forEach(pid => {
    const R = by[pid].sort((x, y) => (x.d < y.d ? -1 : x.d > y.d ? 1 : x.gid - y.gid)), last = R[R.length - 1], o = { pid: +pid };
    o.days_since = dayDiff_(last.d, W); if (o.days_since > JN.ACTIVE_DAYS) return;          // actif : un match dans les 30 derniers jours
    jnAgg_(R, 'c_', o); jnAgg_(R.slice(-10), 'r_', o);
    const p = T.prev[pid]; T.cols.forEach((c, i) => { o[c] = p && p[i] != null ? p[i] : NaN; });
    if (!p || p[0] == null) o.y_gp = 0; if (!p || p[11] == null) o.z_gp = 0;
    o.D = last.D ? 1 : 0; o.team = last.team; o.name = data.names[pid] || '';
    const w = WT[last.team];
    if (w) { o.w_n = w.length; o.w_home = jnMean_(w.map(x => x.home)); o.w_b2b = w.reduce((t, x) => t + x.b2b, 0); o.w_oga = jnMeanK_(w.map(x => x.oga)); }
    else { o.w_n = NaN; o.w_home = NaN; o.w_b2b = NaN; o.w_oga = NaN; }
    o.wk = wk; F.push(o);
  });
  return F;
}
// arbres HistGradientBoosting : NaN -> côté « manquant » ; sinon x <= seuil -> gauche ; 0 + base + feuilles dans l'ordre
function d11Predict_(x) {
  const M = D11_MODEL; let s = 0; s += M.b;
  for (let t = 0; t < M.t.length; t++) {
    const R = M.t[t]; let i = 0;
    while (!R[5][i]) { const v = x[R[0][i]]; i = (v !== v) ? (R[6][i] ? R[2][i] : R[3][i]) : (v <= R[1][i] ? R[2][i] : R[3][i]); }
    s += R[4][i];
  }
  return s;
}
function jnD11_(W, sch, data) {
  if (!sch || !data) throw new Error('données manquantes');
  if (typeof D11_MODEL === 'undefined' || typeof D11_TABLES === 'undefined') throw new Error('D11Model.gs / D11Tables.gs absents');
  const F = jnD11Features_(W, sch, data), rows = [];
  F.forEach(o => { const x = D11_MODEL.f.map(f => (o[f] == null ? NaN : +o[f])), p = d11Predict_(x), v = jnRoundNp_(p, 3), n = isFinite(o.w_n) ? o.w_n : 0;
    if (n > 0) rows.push({ name: o.name, id: o.pid, team: o.team, n: n, v: v, vs: jnRoundNp_(v * n, 2), raw: p }); });
  if (!rows.length) throw new Error('aucun patineur actif avec un match cette semaine');
  rows.sort((x, y) => y.vs - x.vs || y.v - x.v || x.id - y.id);
  return { rows: rows, feats: F, info: 'd-1.1 RECONSTRUIT le 28 déc. 2026 (définition r6_d2026 perdue) : arbres de gradient appris sur les lundis 2012-2025 (' + D11_MODEL.t.length +
    ' arbres), données < ' + W + ' (API stats LNH, ' + data.n + ' matchs) ; ' + rows.length + ' patineurs avec ≥ 1 match prévu et un match dans les 30 jours ; équipe = dernier match joué ; blessures non appliquées ; valeur = FP/match ; capture automatique de l\'app' };
}

// ---------------------------------------------------------------- m-1.0 : ½ app + ½ d-1.1 (valeurs écrites, arrondies)
function jnM10_(app, d11) {
  if (!app || !d11) throw new Error('app ou d-1.1 manquant');
  const A = {}; app.rows.forEach(r => { A[r.id] = r.v; });
  const rows = [];
  d11.rows.forEach(r => { if (A[r.id] == null) return; const v = jnRoundNp_(0.5 * A[r.id] + 0.5 * r.v, 3);
    rows.push({ name: r.name, id: r.id, team: r.team, n: r.n, v: v, vs: jnRoundNp_(v * r.n, 2) }); });
  if (!rows.length) throw new Error('aucun joueur commun à app et d-1.1');
  rows.sort((x, y) => y.vs - x.vs || y.v - x.v || x.id - y.id);
  return { rows: rows, info: 'm-1.0 = 50 % app (lignes app ' + (app.sealed ? 'déjà scellées' : 'de cette capture') + ', ' + app.rows.length + ' joueurs) + 50 % d-1.1 (valeurs arrondies telles qu\'écrites) ; ' + rows.length + ' joueurs présents dans les deux ; capture automatique de l\'app' };
}

// ---------------------------------------------------------------- g-1.0 : startProb_ de l'assistant-1.0 (coefficients G10), historique = 30 derniers matchs avant le lundi
// H : liste chronologique de { d, gk: [ {id, name, st, ga, sa, w} ] } ; prev / nxt : dates du match précédent / suivant de l'équipe (ou null)
function jnStartProb_(H, ymd, prev, nxt) {
  const c = JN.G10, b2b2 = prev != null && dayDiff_(prev, ymd) === 1 ? 1 : 0, b2b1 = nxt != null && dayDiff_(ymd, nxt) === 1 ? 1 : 0;
  const rest = prev != null ? Math.min(4, Math.round(dayDiff_(prev, ymd))) : 3;
  const ids = [], names = {};
  H.forEach(h => h.gk.forEach(g => { if (!(g.id in names)) ids.push(g.id); names[g.id] = g.name; }));   // ordre d'apparition (comme le dict Python)
  const st = H.map(h => { const s = h.gk.find(g => g.st); return s ? s.id : null; }), l10 = st.slice(-10);
  const out = ids.map(id => {
    const mine = []; H.forEach((h, i) => { const g = h.gk.find(x => x.id === id); if (g) mine.push({ i: i, d: h.d, g: g }); });
    const starts = mine.filter(m => m.g.st), ls = starts.length ? starts[starts.length - 1] : null;
    let streak = 0; for (let i = st.length - 1; i >= 0 && st[i] === id; i--) streak++;
    const sh10 = l10.filter(x => x === id).length / Math.max(1, l10.length), shs = st.filter(x => x === id).length / Math.max(1, st.length);
    const dsl = Math.max(ls ? Math.min(30, Math.round(dayDiff_(ls.d, ymd))) : 30, 0), sl = st.length && st[st.length - 1] === id ? 1 : 0;
    const gsla = mine.length ? Math.min(20, H.length - 1 - mine[mine.length - 1].i) : 20;
    const oth = ids.filter(o => o !== id && H.slice(-5).some(h => h.gk.some(g => g.id === o))).length;
    const lg = ls ? ls.g : { ga: 0, w: 0, sa: 0 };
    const u = c.lsh10 * Math.log(sh10 + .05) + c.lshs * Math.log(shs + .05) + c.b2b2 * b2b2 + c.b2b1 * b2b1 + c.x_shb * sh10 * b2b2
      + c.rest * rest + c.dslq * Math.log1p(dsl) + c.dsl1 * (dsl <= 1 ? 1 : 0) + c.started_last * sl + c.streak * Math.min(streak, 10)
      + c.x_b2b * sl * b2b2 + c.x_lga * sl * lg.ga + c.x_lW * sl * lg.w + c.x_lsa * sl * lg.sa / 30
      + c.gsla_q * Math.log1p(gsla) + c.others_active * oth + c.x_oth * sh10 * (oth === 0 ? 1 : 0);
    return { id: id, name: names[id], u: u };
  });
  let den = 0; out.forEach(x => { den += Math.exp(x.u); }); den += Math.exp(c.autre);
  out.forEach(x => { x.p = Math.exp(x.u) / den; });
  return out.map((x, i) => [x, i]).sort((a, b) => b[0].p - a[0].p || a[1] - b[1]).map(z => z[0]);   // tri stable (comme sorted de Python)
}
// probabilités par match de la semaine : suites de partants énumérées (partants précédents inconnus au lundi), branches < 0,5 % coupées
function jnWeekProbs_(H, games, prevOf, nextOf) {
  const sm = H.reduce((a, h) => a.concat(h.gk.filter(g => g.st)), []);
  const ga_m = sm.length ? jnMean_(sm.map(g => g.ga)) : 3.0, sa_m = sm.length ? jnMean_(sm.map(g => g.sa)) : 28.0;
  let paths = [[1.0, H]]; const res = [];
  games.forEach((d, j) => {
    const prev = prevOf(d), nx = nextOf(d), nw = [], acc = {}, order = [];
    paths.forEach(([w, Hp]) => {
      const P = jnStartProb_(Hp, d, prev, nx);
      P.forEach(x => {
        if (!(x.id in acc)) { acc[x.id] = 0.0; order.push(x.id); }
        acc[x.id] += w * x.p;
        if (w * x.p >= JN.BRANCH && j < games.length - 1) {
          const bk = P.find(y => y.id !== x.id);
          const gk = [{ id: x.id, name: x.name, st: true, ga: ga_m, sa: sa_m, w: .5 }].concat(bk ? [{ id: bk.id, name: bk.name, st: false, ga: 0, sa: 0, w: 0 }] : []);
          nw.push([w * x.p, (Hp.length >= JN.HIST ? Hp.slice(1) : Hp).concat([{ d: d, gk: gk }])]);
        }
      });
    });
    let tot = 0; paths.forEach(([w]) => { tot += w; });
    const o = {}; order.forEach(k => { o[k] = acc[k] / tot; }); res.push(o); paths = nw;
  });
  return res;
}
function jnG10_(W, sch, data) {
  if (!sch || !data) throw new Error('données manquantes');
  const byTeam = {};                                                      // équipe -> matchs (avant le lundi) : { gid, d, gk: [...] }
  data.gk.forEach(r => { if (r.d >= W) return; const t = byTeam[r.team] = byTeam[r.team] || {}; const g = t[r.gid] = t[r.gid] || { gid: r.gid, d: r.d, gk: [] };
    g.gk.push({ id: r.pid, name: data.names[r.pid] || '', st: !!r.st, ga: r.ga, sa: r.sa, w: r.w }); });
  const teams = Object.keys(sch.dates).sort(), rows = [];
  teams.forEach(team => {
    const wk = sch.wk.filter(g => g.home === team || g.away === team).map(g => g.d).sort(); if (!wk.length) return;
    const past = Object.keys(byTeam[team] || {}).map(k => byTeam[team][k]).sort((a, b) => a.gid - b.gid).slice(-JN.HIST)
      .sort((a, b) => (a.d < b.d ? -1 : a.d > b.d ? 1 : a.gid - b.gid));
    if (!past.length) return;
    const H = past.map(g => ({ d: g.d, gk: g.gk }));
    const all = {}; (sch.dates[team] || []).forEach(d => { all[d] = 1; }); Object.keys(byTeam[team] || {}).forEach(k => { all[byTeam[team][k].d] = 1; });
    const dates = Object.keys(all).sort();
    const prevOf = d => { let p = null; dates.forEach(x => { if (x < d) p = x; }); return p; }, nextOf = d => dates.find(x => x > d) || null;
    const PW = jnWeekProbs_(H, wk, prevOf, nextOf), P0 = jnStartProb_(H, wk[0], prevOf(wk[0]), nextOf(wk[0]));
    P0.forEach(x => { let e = 0; PW.forEach(P => { e += P[x.id] || 0.0; });
      rows.push({ name: x.name, id: x.id, team: team, n: wk.length, v: jnRoundPy_(100 * x.p, 1), vs: jnRoundPy_(e, 2), raw: x.p, exp: e }); });
  });
  if (!rows.length) throw new Error('aucun gardien avec un historique cette saison');
  rows.sort((x, y) => y.raw - x.raw || x.id - y.id);
  return { rows: rows, info: 'g-1.0 = startProb_ de l\'assistant-1.0 (coefficients G10), historique = 30 derniers matchs avant ' + W + ' (API stats LNH, gardiens par match) ; valeur = % de partir au 1er match de la semaine ; ' +
    'valeur semaine = départs attendus (suites de partants énumérées, branches < 0,5 % coupées) ; confirmations Daily Faceoff non utilisées ; capture automatique de l\'app' };
}
