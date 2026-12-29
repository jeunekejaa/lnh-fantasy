/**
 * 🏒 LNH LIVE — APP (fichier 2 du projet Apps Script)
 * Projection maison + stats avancées (MoneyPuck) + données de l'app web.
 *
 * À chaque mise à jour, run_() appelle buildAppSnapshot_() qui :
 *   1. lit les stats avancées MoneyPuck (1 fois par jour, gardées dans la feuille cachée « MP Cache ») ;
 *   2. calcule pour chaque joueur une « projection maison » (FP par match) stat par stat ;
 *   3. calcule un signal de chance (🟢 malchanceux / 🔴 chanceux / ⚪ normal) ;
 *   4. lit le calendrier LNH (matchs restants cette semaine, la semaine prochaine) ;
 *   5. simule le reste de la saison (chances de séries) ;
 *   6. range le tout dans la feuille cachée « APP Data », lue par l'app web (doGet).
 *
 * Données avancées : MoneyPuck.com (usage personnel, non commercial — source citée dans l'app).
 */

const APP = {
  MY_TEAM: 'dans mon inoxtag kaizen era',   // nom de TA feuille d'équipe
  DATA_SHEET: 'APP Data',
  MP_SHEET: 'MP Cache',
  SIMS: 2000,              // saisons simulées pour les chances de séries
  ML_W: 0.4,               // part de la correction apprise, une par stat (labo 5 saisons avec analystes : ×0,4 → +0,0026 FP/match, 5/5)
  GK_K: 80,                // gardiens : confiance dans la saison en cours (labo 5 saisons) ; null = valeur du backtest
  L30B: 0.25,              // rôle récent : (TJ 30 jours ÷ TJ saison)^0,25 (labo 5 saisons avec analystes : +0,0010, 4/5)
  WEEK_SD: 24,             // écart-type d'un pointage hebdomadaire (mesuré sur les semaines 1 à 3)
  GAMES_LEFT_DEFAULT: 3,   // matchs par semaine quand le calendrier est inconnu
  INJURY_FACTOR: 0.94,     // part des matchs réellement joués (blessures, repos)
  GOALIE_BIAS: -0.5,       // GAF surestime les gardiens (optimum du backtest 2025-26)
  // Vitesse de confiance dans la saison en cours, stat par stat : k = « matchs de projection » mélangés
  // aux matchs réels. Petit k = on croit vite la saison en cours.
  // Valeurs réglées par le backtest 2025-26 (561 patineurs, 35 gardiens) :
  //   g = buts réels (sans MoneyPuck) ; gx = buts attendus (MoneyPuck) — le backtest avec « tirs × % habituel »
  //   donne k = 15 : les chances de marquer sont fiables bien plus vite que les buts eux-mêmes (k = 60).
  K: { sog: 15, hit: 12, blk: 40, g: 60, gx: 15, a: 80, ppp: 50, shp: 60, gstart: 100 },
  LUCK: 0.5,               // écart (FP/match) au-delà duquel un joueur est déclaré chanceux / malchanceux
  // Rôle des gardiens que le modèle ne peut pas deviner (blessure du partant, échange…) :
  // part des départs à venir, de 0 à 1. Mets à jour au besoin ; laisse vide sinon.
  // ex. { 'Nom du gardien': 0.85 }
  GOALIE_ROLE: {
    // ex. 'Nom du gardien': 0.85   (aucun pour l'instant : la part vient des départs réels)
  }
};

// ---------------- App web ----------------
// ?k=<clé> donne accès aux données brutes (JSON) — pour que Claude puisse consulter l'app.
// La clé n'est PAS dans le code (le dépôt GitHub est public) : propriété du script « SHARE_KEY »
// (Éditeur Apps Script → Paramètres du projet → Propriétés du script). Absente ou trop courte (< 16 caractères) = accès coupé.
// Lecture : GET. Tout ce qui modifie des données ou lance un traitement : POST seulement (une adresse ouverte ne déclenche rien).
const API_WRITE = { pts: 1, start: 1, runbt: 1, caljournow: 1, hhtest: 1, txarch: 1, injarch: 1, regtick: 1, update: 1, refresh: 1, auto: 1 };
function shareKeyOk_(e) {
  let key = ''; try { key = PropertiesService.getScriptProperties().getProperty('SHARE_KEY') || ''; } catch (x) {}
  return !!(e && e.parameter && e.parameter.k && key.length >= 16 && e.parameter.k === key);
}
function doPost(e) {
  if (!shareKeyOk_(e)) return ContentService.createTextOutput('{"err":"clé"}').setMimeType(ContentService.MimeType.JSON);
  return api_(e, true);
}
function doGet(e) {
  if (shareKeyOk_(e)) return api_(e, false);
  return HtmlService.createTemplateFromFile('Interface').evaluate()
    .setTitle('LNH Fantasy')
    .addMetaTag('viewport', 'width=device-width, initial-scale=1, viewport-fit=cover');   // pas d'intégration dans d'autres sites (retirée le 18 déc. 2026)
}
function api_(e, post) {
  {
    const what = e.parameter.what;
    if (API_WRITE[what] && !post) return ContentService.createTextOutput('{"err":"POST requis pour cette action"}').setMimeType(ContentService.MimeType.JSON);
    if (what === 'pts' && e.parameter.n) {          // « Mon estimé » d'un joueur (total de points de la saison) ; pts vide = effacer
      const cur = getOverrides_()[e.parameter.n] || {};
      return ContentService.createTextOutput(saveOverride(e.parameter.n, Object.assign({}, cur, { pts: e.parameter.pts || '' }))).setMimeType(ContentService.MimeType.JSON);
    }
    if (what === 'start' && e.parameter.n) {        // « Partant confirmé le … » d'un gardien (d vide = effacer)
      const cur = getOverrides_()[e.parameter.n] || {};
      return ContentService.createTextOutput(saveOverride(e.parameter.n, Object.assign({}, cur, { start: e.parameter.d || '' }))).setMimeType(ContentService.MimeType.JSON);
    }
    if (what === 'runbt') {                          // relance le backtest 2025-26 (le même que le menu) et renvoie ses résultats
      const L = LockService.getScriptLock(); if (!L.tryLock(2000)) return ContentService.createTextOutput('{"err":"occupé"}');
      try { runBacktest(); } finally { L.releaseLock(); }
      return ContentService.createTextOutput(getBacktestData() || '{}').setMimeType(ContentService.MimeType.JSON);
    }
    if (what === 'caljournow') {                     // test : note tout de suite les chances du jour (ajoute 6 lignes)
      const sh = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(APP.DATA_SHEET), js = sh.getRange(1, 1, sh.getLastRow(), 1).getValues().map(r => r[0]).join('');
      let ok = false, err = null; try { ok = calDaily_(js, ymd_(fantasyNow_())); } catch (e) { err = e.message; }
      return ContentService.createTextOutput(JSON.stringify({ ok: ok, err: err })).setMimeType(ContentService.MimeType.JSON);
    }
    if (what === 'caljour') {                        // journal quotidien des chances (feuille « APP Cal jour »), pour l'analyse
      const sh = SpreadsheetApp.getActiveSpreadsheet().getSheetByName('APP Cal jour');
      return ContentService.createTextOutput(JSON.stringify(sh ? sh.getDataRange().getValues() : [])).setMimeType(ContentService.MimeType.JSON);
    }
    if (what === 'lunditest') {                      // essai sans rien enregistrer : le calcul du lundi sur les données actuelles
      const sh = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(APP.DATA_SHEET), js = sh.getRange(1, 1, sh.getLastRow(), 1).getValues().map(r => r[0]).join('');
      return ContentService.createTextOutput(JSON.stringify(calServerLog_(js, true) || [])).setMimeType(ContentService.MimeType.JSON);
    }
    if (what === 'hhtest') {                         // lance la photo HashtagHockey sur les données actuelles et renvoie le résumé
      const sh = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(APP.DATA_SHEET), js = sh.getRange(1, 1, sh.getLastRow(), 1).getValues().map(r => r[0]).join('');
      let err = null; try { hhLog_(js); } catch (e) { err = e.message; }
      return ContentService.createTextOutput(JSON.stringify({ err: err, hh: getHH_() })).setMimeType(ContentService.MimeType.JSON);
    }
    if (what === 'news') return ContentService.createTextOutput(playerNews(e.parameter.n || '')).setMimeType(ContentService.MimeType.JSON);
    if (what === 'z') { const t0 = Date.now(), z = getAppDataZ(); return ContentService.createTextOutput(JSON.stringify({ ms: Date.now() - t0, len: z.length, head: z.slice(0, 40) })).setMimeType(ContentService.MimeType.JSON); }
    if (what === 'recap') return ContentService.createTextOutput(getWeekRecap(+(e.parameter.p || 6))).setMimeType(ContentService.MimeType.JSON);
    if (what === 'st') {                              // diagnostic : statut ESPN brut d'un joueur (roster de la ligue)
      fetchEspnTeams_(); const n = e.parameter.n || '', raw = [];
      ((ESPN_DATA && ESPN_DATA.teams) || []).forEach(t => ((t.roster || {}).entries || []).forEach(x => { const p = x.playerPoolEntry && x.playerPoolEntry.player; if (p && norm_(p.fullName) === norm_(n)) raw.push({ injuryStatus: p.injuryStatus, injured: p.injured, slot: x.lineupSlotId, status: x.status }); }));
      return ContentService.createTextOutput(JSON.stringify({ raw: raw, map: ESPN_STATUS[norm_(n)], ovr: getOverrides_()[n] || null })).setMimeType(ContentService.MimeType.JSON);
    }
    if (what === 'sheetdump') { const OKS = { 'Prédiction 2026-27': 1, 'GAF - Player Values': 1, 'RÉSULTAT DRAFT': 1, 'Draft Order': 1 }; const nm = String(e.parameter.s || ''); if (!OKS[nm]) return ContentService.createTextOutput('[]'); const sh = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(nm); return ContentService.createTextOutput(JSON.stringify(sh ? sh.getDataRange().getDisplayValues() : [])).setMimeType(ContentService.MimeType.JSON); }
    if (what === 'txdump') { const sh = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(e.parameter.log === '1' ? TX_ARCH.LOG : TX_ARCH.SHEET); return ContentService.createTextOutput(JSON.stringify(sh ? sh.getDataRange().getDisplayValues() : [])).setMimeType(ContentService.MimeType.JSON); }
    if (what === 'txarch') { const L = LockService.getScriptLock(); if (!L.tryLock(20000)) return ContentService.createTextOutput('{"err":"occupé"}'); try { return ContentService.createTextOutput(JSON.stringify(archiveTx_(SpreadsheetApp.getActiveSpreadsheet(), e.parameter.imp === '1' ? 'import' : 'manuel'))).setMimeType(ContentService.MimeType.JSON); } finally { L.releaseLock(); } }
    if (what === 'lgstatus') { const r = UrlFetchApp.fetch(`https://${ESPN_HOSTS[0]}/apis/v3/games/fhl/seasons/${CONFIG.ESPN_SEASON}/segments/0/leagues/${CONFIG.ESPN_LEAGUE_ID}?view=mStatus&view=mSettings`, espnOptions_(true)); let j = {}; try { j = JSON.parse(r.getContentText()); } catch (x) {} const st = j.status || {}; return ContentService.createTextOutput(JSON.stringify({ http: r.getResponseCode(), previousSeasons: st.previousSeasons, created: (j.settings || {}).name ? st.createdAsLeagueType : null, firstScoringPeriod: st.firstScoringPeriod, latest: st.latestScoringPeriod, waiverProcess: ((j.settings || {}).acquisitionSettings || {}) })).setMimeType(ContentService.MimeType.JSON); }
    if (what === 'txprobe') return ContentService.createTextOutput(JSON.stringify(txProbe_(+e.parameter.season || CONFIG.ESPN_SEASON, +e.parameter.a || 1, +e.parameter.b || 30, e.parameter.h === '1'))).setMimeType(ContentService.MimeType.JSON);
    if (what === 'dfocmp') return ContentService.createTextOutput(JSON.stringify({ nouveau: dfoStarters_(), ancien: dfoStartersLegacy_() })).setMimeType(ContentService.MimeType.JSON);
    if (what === 'regtick') return ContentService.createTextOutput(JSON.stringify(regTick_(SpreadsheetApp.getActiveSpreadsheet(), true))).setMimeType(ContentService.MimeType.JSON);
    if (what === 'injarch') return ContentService.createTextOutput(JSON.stringify(archiveInjuries_(SpreadsheetApp.getActiveSpreadsheet(), e.parameter.f === '1'))).setMimeType(ContentService.MimeType.JSON);
    if (what === 'ver') return ContentService.createTextOutput(codeStatus_()).setMimeType(ContentService.MimeType.JSON);
    if (what === 'autostat' && typeof autoStatus_ === 'function') return ContentService.createTextOutput(JSON.stringify(autoStatus_())).setMimeType(ContentService.MimeType.JSON);
    if (what === 'auto' && typeof autoChange_ === 'function') return ContentService.createTextOutput(JSON.stringify(autoChange_(e.parameter.stop, e.parameter.start))).setMimeType(ContentService.MimeType.JSON);
    if (what === 'update') return ContentService.createTextOutput(checkCodeFromApp()).setMimeType(ContentService.MimeType.JSON);
    if (what === 'refresh') return ContentService.createTextOutput(refreshLocked_(false)).setMimeType(ContentService.MimeType.JSON);
    const body = what === 'bt' && typeof getBacktestData === 'function' ? getBacktestData()
      : what === 'pj' && typeof getProjectionResult === 'function' ? getProjectionResult()
      : what === 'pnews' && e.parameter.n ? playerNews(e.parameter.n)
      : what === 'mp' ? getMpProbe_()
      : getAppData();
    return ContentService.createTextOutput(body || '{}').setMimeType(ContentService.MimeType.JSON);
  }
}
// Appelée par la page (google.script.run.getAppData)
function getAppData() {
  if (LAST_JSON) return LAST_JSON;
  const sh = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(APP.DATA_SHEET);
  if (!sh || sh.getLastRow() < 1) return '';
  return sh.getRange(1, 1, sh.getLastRow(), 1).getValues().map(r => r[0]).join('');
}
// Données compressées (gzip, base64) : ~5 fois moins lourdes à transférer, et gardées en mémoire (cache) 6 h
// pour éviter de relire la feuille à chaque ouverture de l'app
let LAST_JSON = null;
let WARM_ = false;        // VITESSE : vrai pendant le préchauffage (Vitesse.gs) — les fonctions ignorent leur cache et le réécrivent
let FROM_APP_ = false;    // VITESSE : vrai pendant un clic sur « Mettre à jour » (refreshLocked_)
const SNAP_PART = 90000;
function snapPut_(json, z) {
  try {
    z = z || Utilities.base64Encode(Utilities.gzip(Utilities.newBlob(json, 'application/json')).getBytes());
    const c = CacheService.getScriptCache(), n = Math.ceil(z.length / SNAP_PART), o = {};
    if (n > 9) return z;                                           // trop gros pour le cache : on s'en passe
    for (let i = 0; i < n; i++) o['SNAP' + i] = z.slice(i * SNAP_PART, (i + 1) * SNAP_PART);
    o.SNAPN = String(n);
    c.putAll(o, 21600);
  } catch (e) {}
  return z;
}
function getAppDataZ() {
  if (LAST_JSON) return snapPut_(LAST_JSON);
  try {
    const c = CacheService.getScriptCache(), n = +(c.get('SNAPN') || 0);
    if (n) {
      const keys = []; for (let i = 0; i < n; i++) keys.push('SNAP' + i);
      const got = c.getAll(keys);
      if (keys.every(k => got[k])) return keys.map(k => got[k]).join('');
    }
  } catch (e) {}
  const json = getAppData();
  return json ? snapPut_(json) : '';
}
function refreshFromAppZ() { refreshLocked_(true); return getAppDataZ(); }
// Menu « 📱 Ouvrir l'app » : affiche le lien de l'app (une fois déployée)
function openApp() {
  let url = '';
  try { url = ScriptApp.getService().getUrl(); } catch (e) {}
  const html = url
    ? `<p style="font-family:sans-serif">Ton app : <a href="${url}" target="_blank">ouvrir LNH Fantasy</a></p><p style="font-family:sans-serif;color:#666;font-size:12px">${url}</p>`
    : '<p style="font-family:sans-serif">L’app n’est pas encore déployée : Extensions › Apps Script › Déployer › Nouveau déploiement › Application Web.</p>';
  SpreadsheetApp.getUi().showModalDialog(HtmlService.createHtmlOutput(html).setWidth(420).setHeight(140), '📱 LNH Fantasy');
}
// Progression d'une mise à jour (lue par l'app toutes les secondes pendant le chargement)
// Chronométrage de chaque étape d'une mise à jour (gardé dans LAST_TIMING, lu avec ?what=ver)
let TMARK = [];
function mark_(label) { TMARK.push([label, Date.now()]); }
function saveTiming_() {
  try {
    if (TMARK.length < 2) return;
    const out = { at: stamp_(), total: Math.round((TMARK[TMARK.length - 1][1] - TMARK[0][1]) / 100) / 10, steps: [] };
    for (let i = 0; i < TMARK.length - 1; i++) out.steps.push([TMARK[i][0], Math.round((TMARK[i + 1][1] - TMARK[i][1]) / 100) / 10]);
    PropertiesService.getScriptProperties().setProperty('LAST_TIMING', JSON.stringify(out));
  } catch (e) { /* rien */ }
}
function setProgress_(pct, label) {
  if (pct <= 3) TMARK = [];
  mark_(label);
  if (pct >= 100) saveTiming_();
  try { CacheService.getScriptCache().put('APP_PROGRESS', JSON.stringify({ pct: pct, label: label, t: Date.now() }), 600); } catch (e) { /* rien */ }
}
function getProgress() { return CacheService.getScriptCache().get('APP_PROGRESS') || ''; }
// Bouton « Mettre à jour » de l'app
function refreshFromApp() { refreshLocked_(true); return getAppData(); }
// Une seule mise à jour à la fois (bouton de l'app, ou ?what=refresh)
function refreshLocked_(wait) {
  const L = LockService.getScriptLock();
  if (!L.tryLock(wait ? 300000 : 2000)) return JSON.stringify({ ok: false, err: 'Une mise à jour est déjà en cours.' });
  RUN_HELD = true; FROM_APP_ = true;
  try { updateData(); } finally { RUN_HELD = false; FROM_APP_ = false; L.releaseLock(); }
  return codeStatus_();
}

function hiddenSheet_(ss, name) {
  let sh = ss.getSheetByName(name);
  if (!sh) { sh = ss.insertSheet(name); try { sh.hideSheet(); } catch (e) {} }
  return sh;
}

// ---------------- MoneyPuck ----------------
// Garde, par joueur (id LNH), quelques stats avancées de la saison en cours, situation « all » et « 5on4 ».
function moneyPuck_(ss) {
  const sh = hiddenSheet_(ss, APP.MP_SHEET);
  const today = ymd_(new Date());
  const NC = 14;
  const age = Date.now() - (+sh.getRange('B1').getValue() || 0);                     // relu au plus toutes les 3 h
  if (!WARM_ && String(sh.getRange('A1').getDisplayValue()) === today && age < 3 * 3600000 && sh.getLastRow() > 2 && sh.getLastColumn() >= NC) {   // texte : évite que Sheets en fasse une date
    const map = {};
    sh.getRange(3, 1, sh.getLastRow() - 2, NC).getValues().forEach(r => {
      map[r[0]] = { gp: r[1], toi: r[2], ixg: r[3], onxg: r[4], ong: r[5], pptoi: r[6], gxg: r[7], gga: r[8],
                    a1: +r[9] || 0, a2: +r[10] || 0, att: +r[11] || 0, ppatt: +r[12] || 0, sogm: +r[13] || 0 };
    });
    return map;
  }
  const year = String(CONFIG.SEASON).slice(0, 4);
  const base = `https://moneypuck.com/moneypuck/playerData/seasonSummary/${year}/regular/`;
  const res = UrlFetchApp.fetchAll([base + 'skaters.csv', base + 'goalies.csv'].map(u => ({ url: u, muteHttpExceptions: true })));
  if (res[0].getResponseCode() !== 200) throw new Error('MoneyPuck indisponible (code ' + res[0].getResponseCode() + ')');
  const map = {};
  const csv = t => Utilities.parseCsv(t);
  const col = (h, names) => { for (const n of names) { const i = h.indexOf(n); if (i >= 0) return i; } return -1; };

  const sk = csv(res[0].getContentText());
  const h = sk[0];
  const c = {
    id: col(h, ['playerId']), sit: col(h, ['situation']), gp: col(h, ['games_played']), toi: col(h, ['icetime']),
    ixg: col(h, ['I_F_xGoals']), onxg: col(h, ['OnIce_F_xGoals']), ong: col(h, ['OnIce_F_goals']),
    a1: col(h, ['I_F_primaryAssists']), a2: col(h, ['I_F_secondaryAssists']), att: col(h, ['I_F_shotAttempts']), sogm: col(h, ['I_F_shotsOnGoal'])
  };
  const num = (r, i) => (i >= 0 ? +r[i] || 0 : 0);
  if (c.id < 0 || c.sit < 0 || c.ixg < 0) throw new Error('format MoneyPuck inattendu (colonnes introuvables)');
  for (let i = 1; i < sk.length; i++) {
    const r = sk[i], id = +r[c.id];
    if (!id) continue;
    const m = map[id] = map[id] || { gp: 0, toi: 0, ixg: 0, onxg: 0, ong: 0, pptoi: 0, gxg: '', gga: '', a1: 0, a2: 0, att: 0, ppatt: 0, sogm: 0 };
    if (r[c.sit] === 'all') {
      m.gp = +r[c.gp] || 0; m.toi = +r[c.toi] || 0; m.ixg = +r[c.ixg] || 0;
      m.onxg = num(r, c.onxg); m.ong = num(r, c.ong); m.a1 = num(r, c.a1); m.a2 = num(r, c.a2); m.att = num(r, c.att); m.sogm = num(r, c.sogm);
    } else if (r[c.sit] === '5on4') { m.pptoi = +r[c.toi] || 0; m.ppatt = num(r, c.att); }
  }
  if (res[1].getResponseCode() === 200) {
    const gk = csv(res[1].getContentText()), g = gk[0];
    const gi = { id: col(g, ['playerId']), sit: col(g, ['situation']), gp: col(g, ['games_played']),
                 xg: col(g, ['xGoals']), ga: col(g, ['goals']) };
    for (let i = 1; i < gk.length; i++) {
      const r = gk[i], id = +r[gi.id];
      if (!id || r[gi.sit] !== 'all') continue;
      map[id] = { gp: +r[gi.gp] || 0, toi: 0, ixg: 0, onxg: 0, ong: 0, pptoi: 0, gxg: +r[gi.xg] || 0, gga: +r[gi.ga] || 0, a1: 0, a2: 0, att: 0, ppatt: 0, sogm: 0 };
    }
  }
  const rows = Object.keys(map).map(id => { const m = map[id]; return [+id, m.gp, m.toi, m.ixg, m.onxg, m.ong, m.pptoi, m.gxg, m.gga, m.a1, m.a2, m.att, m.ppatt, m.sogm]; });
  sh.clearContents();
  sh.getRange('A1').setValue("'" + today); sh.getRange('B1').setValue(Date.now());
  sh.getRange('A2').setValue('Source : MoneyPuck.com — playerId, MJ, temps de jeu (s), xG individuels, xG sur la glace, buts sur la glace, temps en AN 5c4 (s), xG contre (gardien), buts contre (gardien), passes primaires, passes secondaires, tentatives de tir, tentatives en AN 5c4, tirs cadrés');
  if (rows.length) sh.getRange(3, 1, rows.length, NC).setValues(rows);
  return map;
}

// ---------------- GAF : stats projetées par match ----------------
function gafStats_(ss) {
  const sh = ss.getSheetByName(CONFIG.GAF_SHEET);
  const out = {};
  if (!sh || sh.getLastRow() < 2) return out;
  const v = sh.getRange(1, 1, sh.getLastRow(), Math.min(sh.getLastColumn(), 27)).getValues();
  const h = v[0].map(x => String(x).trim());
  const i = n => h.indexOf(n);
  const I = { name: i('PLAYER'), pos: i('POS'), gp: i('GP'), fpg: i('FP/GP'), g: i('G'), a: i('A'), ppp: i('PPP'),
              shp: i('SHP'), sog: i('SOG'), hit: i('HIT'), blk: i('BLK'), w: i('W'), ga: i('GA'), sv: i('SV'), so: i('SO'), otl: i('OTL') };
  for (let r = 1; r < v.length; r++) {
    const row = v[r], name = row[I.name];
    if (!name) continue;
    const gp = +row[I.gp] || 0;
    if (gp <= 0) continue;   // aucun match projeté = pas de projection (sinon une base de 0 partout tirait sa projection vers 0)
    const per = k => (I[k] >= 0 && gp ? (+row[I[k]] || 0) / gp : 0);
    out[norm_(name)] = { pos: String(row[I.pos] || ''), fpg: +row[I.fpg] || 0, gp: gp,
      g: per('g'), a: per('a'), ppp: per('ppp'), shp: per('shp'), sog: per('sog'), hit: per('hit'), blk: per('blk'),
      w: per('w'), ga: per('ga'), sv: per('sv'), so: per('so'), otl: per('otl') };
  }
  return out;
}

// ---------------- Projection maison ----------------
// Valeurs de remplacement quand un joueur n'a pas de projection GAF (joueur de profondeur)
const DEPTH_PRIOR = {
  F: { g: 0.09, a: 0.12, ppp: 0.03, shp: 0, sog: 1.4, hit: 1.1, blk: 0.45 },
  D: { g: 0.03, a: 0.15, ppp: 0.03, shp: 0, sog: 1.2, hit: 1.2, blk: 1.3 }
};
const grp_ = pos => { const p = String(pos || ''); return p === 'G' ? 'G' : (p.split(/[,\/ ]/).indexOf('D') >= 0 ? 'D' : 'F'); };
// boni de la ligue : +1 par tour du chapeau. Attendu par match = P(3 buts ou plus) si ses buts suivent une loi de Poisson de moyenne g
const hat_ = g => g > 0 ? 1 - Math.exp(-g) * (1 + g + g * g / 2) : 0;
const fp_ = s => { const S = CONFIG.SCORING; return S.G * s.g + S.A * s.a + S.PPP * s.ppp + S.SHP * s.shp + S.SOG * s.sog + S.HIT * s.hit + S.BLK * s.blk + (S.HAT || 0) * hat_(s.g); };
const blend_ = (prior, obs, n, k) => (k * prior + n * obs) / (k + n);
// Idée 7 · part des matchs restants qu'il jouera (labo 10 saisons, joueurs de 15 min et plus) : base selon sa saison passée
// (0,70 + 0,12 × part des matchs joués), ramenée vers sa part de cette saison avec k = 20 matchs. L'ancienne formule surestimait
// de 6 % en moyenne ; celle-ci : erreur plus basse 10 saisons sur 10, biais ramené à +1,6 %.
function availFor_(p, pj) {
  const sg = typeof pjGames_ === 'function' ? pjGames_(String(CONFIG.SEASON)) : 82;
  const h0 = pj && pj.ly && pj.ly.gp ? pj.ly.gp / 82 : pj && pj.gp ? pj.gp / sg : null;
  const base = h0 != null ? Math.max(0.55, Math.min(0.95, 0.70 + 0.12 * Math.min(1, h0))) : 0.80;
  const n = p ? +p.gp || 0 : 0, tg0 = p ? TEAM_GP[p.team] || 0 : 0, gap = p && p.id ? longAbsence_(p.id, p.team) : 0;
  const tg = Math.max(n, tg0 - gap), cur = tg ? Math.min(1, n / tg) : null;      // revenu d'une longue absence : on ne compte pas ces matchs-là
  const v = cur != null ? (20 * base + n * cur) / (20 + n) : base;
  return Math.round(Math.max(0.5, Math.min(0.97, v)) * 1000) / 1000;
}
// Évalue les arbres de ML_MODEL (HistGradientBoosting exporté du labo) : base + somme des feuilles atteintes
function mlCorr_(x, T) {
  let s = T.b;
  for (let t = 0; t < T.t.length; t++) {
    const R = T.t[t]; let i = 0;
    while (!R[5][i]) i = x[R[0][i]] <= R[1][i] ? R[2][i] : R[3][i];
    s += R[4][i];
  }
  return s;
}

// Réglages appris par le backtest 2025-26 (🧪), sinon valeurs de base de APP.K
let GMOD = null, MPG = null, TSTR = null, WKROS = null, CUR_TEAMS = null, WEEKST = null, STARTERS = null, TX_SEEN = {}, OPP_ADJ = null, BT_P = undefined, PJ_GK = undefined, TX_CACHE = [], GK_RECENT = {}, GK_ARR = {}, JOURNAL = null, ROLES = null;
function inSeason_() {
  if (BT_P === undefined) { BT_P = null; try { if (typeof btParams_ === 'function') BT_P = btParams_(); } catch (e) { /* rien */ } }
  return BT_P;
}
// p = ligne de stats LNH de la saison (ou null), prior = base d'avant-saison (GAF + moteur, ou null),
// mp = MoneyPuck de la saison (ou null), pj = moteur maison du joueur (ou null) + ratios de la ligue (lg)
function modelSkater_(p, prior, mp, pos, pj, lg, gafP) {
  const g = grp_(pos), pr = Object.assign({}, prior || DEPTH_PRIOR[g]);
  const n = p ? p.gp || 0 : 0;
  const rate = k => (n ? (+p[k] || 0) / n : 0);
  const B = inSeason_();
  const K = Object.assign({}, APP.K, B ? Object.assign({}, B.K, { gx: B.kxg, g: B.gsrc === 'tirs' || B.gsrc === 'mix' ? B.K.g : B.kg }) : {});
  // Optimisation finale du backtest (seulement les leviers retenus) : k par position, k selon le nombre de matchs,
  // vitesse de confiance et correction selon la tendance du joueur (progression, chanceux, malchanceux, panne)
  const FN = B && B.final;
  const cls = FN && (FN.mult || FN.bias) ? trendClass_(p, gafP, pj && pj.ly, mp) : null;
  if (FN) {
    const kp = FN.kpos && FN.kpos[g];
    if (kp) Object.keys(kp).forEach(s => { K[s] = kp[s]; if (s === 'g' && B.gsrc === 'xg') K.gx = kp[s]; });
    const m = (FN.gamma && n ? Math.pow(Math.max(1, n) / 15, FN.gamma) : 1) * (cls && FN.mult && FN.mult[cls] != null ? FN.mult[cls] : 1)
            * (FN.alpha && pj && pj.kr ? Math.pow(pj.kr, FN.alpha) : 1);
    if (m !== 1) Object.keys(K).forEach(s => { K[s] *= m; });
  }
  // Joue blessé ? (retenu par le backtest) : temps de jeu des 3 derniers matchs ≤ 80 % de son temps d'avant, 8 matchs et plus
  const inj = FN && FN.inj ? playingInjured_(p, mp) : false;
  if (inj && FN.inj.m !== 1) Object.keys(K).forEach(s => { K[s] *= FN.inj.m; });
  // Rôle (retenu par le backtest, et confirmé sur 3 saisons au labo) : temps de jeu par match cette saison ÷ celui de la saison
  // passée, à la puissance toiB (0,5), appliqué à la base d'avant-saison — un joueur promu sur le 1er trio produit plus que sa base.
  // 5 matchs et plus cette saison, 15 et plus la saison passée ; facteur borné entre 0,6 et 1,6.
  let roleF = null, mlF = null;
  const toiNow = mp && mp.gp >= 5 && mp.toi > 0 ? mp.toi / mp.gp / 60 : null;
  if (FN && FN.toiB && pj && pj.ly && pj.ly.toi > 0 && pj.ly.gp >= 15 && n >= 5 && toiNow) {
    roleF = Math.max(0.6, Math.min(1.6, Math.pow(toiNow / pj.ly.toi, FN.toiB)));
    ['g', 'a', 'sog', 'hit', 'blk'].forEach(k => { if (pr[k] != null) pr[k] *= roleF; });
  }
  // Courbe d'âge (retenue par le backtest une fois les buts « moitié réels, moitié attendus » en place, et forte au labo 3 saisons) :
  // base offensive × (1 + yB × (27 − âge) ÷ 5) — les jeunes progressent plus que prévu, les vétérans déclinent
  if (FN && FN.yB && pj && pj.age) {
    const a = Math.max(19, Math.min(36, pj.age)), f = Math.max(0.7, 1 + FN.yB * (27 - a) / 5);
    ['g', 'a', 'ppp', 'sog'].forEach(k => { if (pr[k] != null) pr[k] *= f; });
  }
  // plancher : le backtest (5 matchs et plus) peut choisir k = 0 ; sur 1 à 4 matchs, ce serait croire le réel aveuglément
  Object.keys(K).forEach(s => { if (K[s] < 5) K[s] = 5; });
  const hasMp = mp && mp.gp > 0;
  // Buts : buts attendus (xG MoneyPuck) au lieu des buts réels ; sans MoneyPuck, tirs × % habituel si le backtest le préfère
  // (la source vient du backtest : buts attendus, tirs × % habituel ou buts réels — celle qui a le mieux prédit)
  let gObs = rate('g'), kG = K.g;
  const xgObs = hasMp ? mp.ixg / mp.gp : null;
  if (B && B.gsrc === 'mix') { if (hasMp) gObs = 0.5 * rate('g') + 0.5 * xgObs; }   // moitié buts réels, moitié buts attendus
  else if (B && B.gsrc && B.gsrc !== 'xg') { if (B.gsrc === 'tirs' && pr.sog > 0) gObs = rate('sog') * pr.g / pr.sog; }
  else if (hasMp) { gObs = xgObs; kG = K.gx; }
  else if (B && B.gsrc === 'tirs' && pr.sog > 0) gObs = rate('sog') * pr.g / pr.sog;
  // Passes : passes secondaires ramenées vers ce que ses passes primaires laissent attendre (poids appris lam)
  let aObs = rate('a'), pppObs = rate('ppp');
  if (B && hasMp && B.lam != null && B.lam < 1 && mp.a1 + mp.a2 > 0 && n) {
    const r21 = (B.r21 && B.r21[g]) || (lg && lg[g] && lg[g].r21) || 0.8;
    aObs = Math.max(0, (+p.a || 0) - (1 - B.lam) * (mp.a2 - mp.a1 * r21) * n / mp.gp) / n;
  }
  // … et corrigées de la chance de l'équipe sur la glace : la moitié de l'écart buts réels / attendus, bornée à ±25 %,
  // avec au moins 6 buts attendus sur la glace (sur quelques matchs, ce ratio est très bruité).
  if (hasMp && mp.ong > 0 && mp.onxg >= 6) {
    const f = Math.max(0.8, Math.min(1.25, 1 + 0.5 * (mp.onxg / mp.ong - 1)));
    aObs *= f; pppObs *= f;
  }
  // Tirs : en partie à partir des tentatives de tir × son % de tirs cadrés habituel (part apprise rho)
  let sogObs = rate('sog');
  if (B && B.rho && hasMp && mp.att > 0) {
    const sa = (pj && pj.sa) || (lg && lg[g] && lg[g].sa) || 0.52;
    sogObs = (1 - B.rho) * rate('sog') + B.rho * mp.att / mp.gp * sa;
  }
  // Pts AN : la base d'avant-saison suit le rôle en AN de cette saison vs la saison passée (poids appris ppb)
  let ppRole = null;
  if (B && B.ppb && hasMp && pj && n >= 3) {
    ppRole = B.ppMode === 'toi' && pj.ppt != null ? (mp.pptoi / mp.gp + 20) / (pj.ppt + 20)
           : pj.ppa != null ? (mp.ppatt / mp.gp + 0.2) / (pj.ppa + 0.2) : null;
    if (ppRole != null) pr.ppp *= Math.max(0.6, Math.min(1.6, Math.pow(ppRole, B.ppb)));
  }
  const proj = {
    g: blend_(pr.g, gObs, n, kG), a: blend_(pr.a, aObs, n, K.a), ppp: blend_(pr.ppp, pppObs, n, K.ppp),
    shp: blend_(pr.shp, rate('shp'), n, K.shp), sog: blend_(pr.sog, sogObs, n, K.sog),
    hit: blend_(pr.hit, rate('hit'), n, K.hit), blk: blend_(pr.blk, rate('blk'), n, K.blk)
  };
  // Correction par apprentissage automatique, une par stat (5 saisons AVEC analystes, chaque saison prédite par un modèle entraîné sans elle :
  // +0,0016 à +0,0020 FP/match, 5 saisons gagnées sur 5). Arbres entraînés au labo sur 10 saisons (fichier MlModel.gs),
  // appliqués à ML_W (prudent) de leur correction ; la correction est répartie sur toutes les stats du joueur.
  if (typeof ML_MODEL !== 'undefined' && APP.ML_W && n >= 5 && p) {
    try {
      const SCL = { g: 3, a: 2, ppp: 0.5, shp: 0.5, sog: 0.2, hit: 0.2, blk: 0.4 }, KS = ['g', 'a', 'ppp', 'shp', 'sog', 'hit', 'blk'];
      const hf = KS.reduce((t, k) => t + SCL[k] * (proj[k] || 0), 0);
      const x = [hf].concat(KS.map(k => proj[k] || 0), KS.map(k => rate(k)), [n, (pj && pj.age) || 27, toiNow || 0, hasMp ? mp.ixg / mp.gp : 0, g === 'D' ? 1 : 0,
        (pj && pj.t3) || 0, hasMp && mp.pptoi ? mp.pptoi / mp.gp / 60 : 0, (pj && pj.pt) || 0, (pj && pj.g3) || 0, (pj && pj.pl) || 0]);
      if (x.every(v => isFinite(v)) && hf > 0.3 && ML_MODEL.s) {
        // une correction par stat (taux par match), ajoutée à ML_W ; le total ne bouge jamais de plus de ±25 %
        const add = {}; KS.forEach(k => { add[k] = APP.ML_W * mlCorr_(x, ML_MODEL.s[k]); });
        const nf = KS.reduce((t, k) => t + SCL[k] * Math.max(0, (proj[k] || 0) + add[k]), 0);
        if (nf > 0.75 * hf && nf < 1.25 * hf) { KS.forEach(k => { if (proj[k] != null) proj[k] = Math.max(0, proj[k] + add[k]); }); mlF = Math.round(nf / hf * 1000) / 1000; }
      }
    } catch (e) { /* modèle absent ou invalide : on garde la projection */ }
  }
  // Idée 8 (5 saisons avec analystes : +0,0010 FP/match, 4 saisons sur 5) : rôle récent — temps de jeu des 30 derniers jours
  // ÷ temps de jeu de la saison, puissance 0,25, sur toutes les stats (5 matchs et plus dans les 30 jours)
  let rec = null;
  const l3 = p && L30TOI ? L30TOI[p.id] || L30TOI[String(p.id)] : null;
  if (APP.L30B && l3 && l3[1] >= 5 && toiNow > 0 && l3[0] > 0) {
    rec = Math.max(0.7, Math.min(1.4, Math.pow(l3[0] / toiNow, APP.L30B)));
    Object.keys(proj).forEach(k => { proj[k] *= rec; });
  }
  // Labo 2026-11 (10 saisons, hors échantillon, prédiction calibrée ; les deux ensemble : +0,0094 FP²/match, 10 saisons sur 10) :
  // a) rôle en AN : part du temps d'AN de son équipe (½ 3 derniers matchs + ½ saison) ÷ part déjà « contenue » dans sa projection
  //    (saisons passées ramenées vers cette saison, k = 50 matchs), puissance 0,75 ; l'AN en plus passe en PPP, buts (35 %) et passes (65 %)
  // b) temps de jeu de ses 3 derniers matchs ÷ son temps de jeu d'avant, puissance 0,3, sur tout (8 matchs et plus) —
  //    remplace le biais « joue blessé » (avec ce facteur, le labo ne trouve plus aucun biais à ajouter)
  let ppR = null, rt = null;
  const ro = p && ROLES ? ROLES[p.id] || ROLES[String(p.id)] : null;
  if (ro && ro.s && ro.gp >= 3) {
    const S4 = ro.s, ssh = S4[2] > 0 ? S4[1] / S4[2] : null;
    if (ssh != null && ro.share != null && n >= 5) {
      const ppNow = hasMp && mp.gp ? mp.pptoi / mp.gp : null;
      const hsh = pj && pj.ppt != null && ppNow != null ? ssh * (pj.ppt + 5) / (ppNow + 5) : ssh;
      const emb = (50 * hsh + n * ssh) / (50 + n);
      ppR = Math.max(0.4, Math.min(2.5, (0.5 * ro.share + 0.5 * ssh + 0.02) / (emb + 0.02)));
      const dP = (proj.ppp || 0) * (Math.pow(ppR, 0.75) - 1);
      proj.ppp = Math.max(0, proj.ppp + dP); proj.g = Math.max(0, proj.g + 0.35 * dP); proj.a = Math.max(0, proj.a + 0.65 * dP);
    }
    if (S4[3] >= 8 && S4[3] > ro.gp) {
      const before = (S4[0] - ro.toi * ro.gp) / (S4[3] - ro.gp);
      if (before > 0) { rt = Math.max(0.5, Math.min(1.5, ro.toi / before)); const f = Math.pow(rt, 0.3); Object.keys(proj).forEach(k => { proj[k] *= f; }); }
    }
  }
  // compagnons de trio (attaquants) : nouveau trio meilleur ou pire que d'habitude → attaque ±10 % au plus
  // RETIRÉ DES PROJECTIONS le 3 janv. 2027 (décision d'Ulysse) : toujours calculé, en MODE OMBRE seulement (projLq → champ mlq du snapshot,
  // ligne « lineq » de la capture du lundi). proj (donc model, perGame, Xavier) ne le contient plus.
  const lq = g === 'F' && p && LINEQ && LINEQ[p.id] != null ? LINEQ[p.id] : 0;
  const projLq = lq ? Object.assign({}, proj) : null;
  if (projLq) ['g', 'a', 'ppp', 'shp', 'sog'].forEach(k => { projLq[k] *= 1 + 0.1 * lq; });
  // correction selon la tendance (FP/match), répartie sur toutes les stats (appliquée aussi à la copie d'ombre, à l'identique)
  const bias = cls && FN && FN.bias && FN.bias[cls] ? FN.bias[cls] : 0;
  [proj, projLq].forEach(P => { if (!P) return;
    if (inj && FN.inj.b && rt == null) { const f0 = fp_(P), f = f0 > 0 ? Math.max(0, f0 + FN.inj.b) / f0 : 1; Object.keys(P).forEach(k => { P[k] *= f; }); }
    if (bias) { const f0 = fp_(P), f = f0 > 0 ? Math.max(0, f0 + bias) / f0 : 1; Object.keys(P).forEach(k => { P[k] *= f; }); } });
  // FP « mérités » cette saison (mêmes stats réelles, buts et passes corrigés de la chance)
  // (la chance compare toujours aux buts attendus MoneyPuck quand on les a)
  const deserved = n ? fp_({ g: xgObs != null ? xgObs : gObs, a: aObs, ppp: pppObs, shp: rate('shp'), sog: sogObs, hit: rate('hit'), blk: rate('blk') }) : null;
  const actual = n ? (p.fpg || 0) : null;
  return {
    model: fp_(proj), deserved: deserved, luck: n && hasMp ? actual - deserved : null,
    toi: hasMp && mp.gp ? mp.toi / mp.gp / 60 : null, pptoi: hasMp && mp.gp ? mp.pptoi / mp.gp / 60 : null, role: roleF != null ? Math.round(roleF * 100) / 100 : null, ml: mlF, ppR: ppR != null ? Math.round(ppR * 100) / 100 : undefined, rt: rt != null ? Math.round(rt * 100) / 100 : undefined, rec: rec != null ? Math.round(rec * 1000) / 1000 : null,
    // part des matchs restants qu'il jouera : voir availFor_ (0,70 + 0,12 × sa part de matchs joués la saison passée, ramenée vers cette saison)
    avail: availFor_(p, pj),
    ixg: hasMp && mp.gp ? mp.ixg / mp.gp : null, ppRole: ppRole, rates: proj, trend: cls, inj: inj || undefined, lq: lq || 0,
    mlq: projLq ? fp_(projLq) : undefined                     // ombre : ce que serait model AVEC les compagnons de trio
  };
}
// Même règle que le backtest : 3 derniers matchs (feuilles de présences) vs le reste de sa saison (MoneyPuck)
function playingInjured_(p, mp) {
  const r = ROLES && p && p.id != null ? ROLES[p.id] || ROLES[String(p.id)] : null, n = mp && mp.gp || 0;
  if (!r || r.gp < 3 || n < 8 || !mp.toi) return false;
  const before = (mp.toi - 3 * r.toi) / (n - 3);
  return before > 0 && r.toi <= 0.8 * before;
}
// Tendance d'un patineur (mêmes règles que le backtest et l'onglet Tendances) : son jeu (temps de jeu, tirs, buts attendus)
// vs sa saison passée (et les analystes pour les tirs), ses FP vs les analystes, sa chance (buts − buts attendus)
function trendClass_(p, G, ly, mp) {
  const n = p ? p.gp || 0 : 0;
  if (n < 5 || !G || !G.g && !G.sog) return null;
  const parts = [], add = (now, base, w) => { if (now != null && base > 0) parts.push({ r: now / base, w: w }); };
  const hasMp = mp && mp.gp > 0;
  if (ly && hasMp && ly.toi) add(mp.toi / mp.gp / 60, ly.toi, 0.25);
  add((+p.sog || 0) / n, ly && ly.sog && G.sog ? (ly.sog + G.sog) / 2 : ly && ly.sog ? ly.sog : G.sog, 0.3);
  if (ly && ly.xg > 0 && hasMp) add(mp.ixg / mp.gp, ly.xg, 0.3);
  if (!parts.length) return null;
  const ws = parts.reduce((t, q) => t + q.w, 0);
  const proc = Math.exp(parts.reduce((t, q) => t + q.w * Math.log(Math.max(0.2, Math.min(5, q.r))), 0) / ws) - 1;
  const fpG = fp_({ g: G.g || 0, a: G.a || 0, ppp: G.ppp || 0, shp: G.shp || 0, sog: G.sog || 0, hit: G.hit || 0, blk: G.blk || 0 });
  const perf = fpG > 0 ? (p.fpg || 0) / fpG - 1 : 0;
  const luck = hasMp ? CONFIG.SCORING.G * ((+p.g || 0) - mp.ixg * n / mp.gp) / n : 0;
  const z = Math.max(1, Math.min(1.6, 1.6 - (n - 5) * 0.06));
  if (perf >= 0.12 * z) return proc >= 0.08 * z ? 'progression' : 'chanceux';
  if (perf <= -0.12 * z) return proc <= -0.08 * z ? 'panne' : 'malchanceux';
  if (proc <= -0.15 * z && luck >= 0.4 * z) return 'panne';
  if (proc >= 0.15 * z && luck <= -0.4 * z) return 'progression';
  if (luck >= 0.7 * z) return 'chanceux';
  if (luck <= -0.7 * z) return 'malchanceux';
  return 'conforme';
}
// Gardien : FP par match (base d'avant-saison, mélangée à la saison) × part des départs de son équipe
// base = GAF (corrigé) combiné au moteur maison (FP/match + GSAx sur 3 saisons) ; k et biais appris par le backtest
function modelGoalie_(p, prior, mp, name, engFpg) {
  const n = p ? p.gp || 0 : 0, B = inSeason_();
  const gafF = prior && prior.fpg ? prior.fpg : null;
  let base, k;
  if (B && B.gk && (gafF != null || engFpg != null)) {
    if (PJ_GK === undefined) { PJ_GK = null; try { PJ_GK = typeof pjParams_ === 'function' ? pjParams_().gk || null : null; } catch (e) { /* rien */ } }
    const GK = PJ_GK || { gafW: 0.5, gafB: APP.GOALIE_BIAS };
    base = (gafF != null && engFpg != null ? GK.gafW * (gafF + GK.gafB) + (1 - GK.gafW) * engFpg
          : gafF != null ? gafF + GK.gafB : engFpg) + B.gk.b;
    k = APP.GK_K || B.gk.k;   // idée 4 : labo gardiens 5 saisons avec analystes → k 80 (+0,019 FP/match, 4 saisons sur 5) au lieu de 300
  } else { base = (gafF != null ? gafF : 3.6) + APP.GOALIE_BIAS; k = APP.K.gstart; }
  const perStart = blend_(base, n ? p.fpg || 0 : 0, n, k);
  const tg = p ? TEAM_GP[p.team] || 0 : 0;
  const fixed = APP.GOALIE_ROLE[name];
  let share = typeof fixed === 'number' ? fixed : (tg >= 3 && n ? Math.min(1, n / tg) : CONFIG.GOALIE_START_SHARE);
  // Peu de matchs (retour de blessure, échange, rappel) : « matchs joués ÷ matchs de l'équipe » le prend pour un auxiliaire.
  // Sous 5 matchs, on se fie surtout à son rôle prévu (matchs projetés par les analystes ÷ matchs de la saison).
  if (typeof fixed !== 'number' && n < 5 && prior && prior.gp > 0) {
    const season = typeof pjGames_ === 'function' ? pjGames_(String(CONFIG.SEASON)) : 82;
    const sp = Math.min(0.85, prior.gp / season), w = n / 5;
    share = w * share + (1 - w) * sp;
  }
  // Arrivé en cours de saison (échange, rappel, retour) : « matchs joués ÷ matchs de toute la saison » le prend pour un auxiliaire.
  // On compte plutôt ses départs depuis son 1er match avec son équipe actuelle, ramenés vers son rôle prévu avec 3 matchs.
  const ar = p && GK_ARR[p.id];
  if (typeof fixed !== 'number' && ar && ar[1] >= 3) {
    const season = typeof pjGames_ === 'function' ? pjGames_(String(CONFIG.SEASON)) : 82, role = prior && prior.gp > 0 ? Math.min(0.85, prior.gp / season) : CONFIG.GOALIE_START_SHARE;
    share = Math.min(0.9, (ar[0] + 3 * role) / (ar[1] + 3));
  }
  // part des 10 derniers matchs de son équipe, mélangée à la part de la saison (seulement si le backtest l'a retenue)
  const wR = B && B.gkRecent, rec = p && GK_RECENT[p.id];
  if (wR && rec != null && typeof fixed !== 'number' && n >= 5) share = wR * rec + (1 - wR) * share;
  // Chance : buts accordés vs attendus (MoneyPuck). Positif = il a accordé MOINS que prévu → chanceux… ou très bon
  const gsax = mp && mp.gp ? (mp.gxg - mp.gga) / mp.gp : null;
  return { model: perStart, share: share, shareFixed: typeof fixed === 'number', gsax: gsax, luck: null, deserved: null, base: base, k: k };
}

function signal_(m, gp) {
  if (m.luck === null || m.luck === undefined || gp < 5) return '';
  if (m.luck <= -APP.LUCK) return 'malchanceux';
  if (m.luck >= APP.LUCK) return 'chanceux';
  return 'normal';
}

// ---------------- Calendrier ----------------
// Matchs restants cette semaine (lundi→dimanche, à partir d'aujourd'hui, matchs pas encore commencés)
// et matchs de la semaine prochaine, par équipe LNH.
// ---------- Le « jour fantasy » : celui d'ESPN, pas celui de l'horloge ----------
// Après minuit, ESPN reste sur la journée d'hier (la semaine du dimanche n'est pas finie chez lui) jusqu'à sa bascule
// de la nuit. On suit donc le jour de pointage d'ESPN (1 par jour) : repère connu id 27 = 2026-10-25, mis à jour ensuite.
let FNOW = null;
function fantasyNow_() {
  if (FNOW) return FNOW;
  const now = new Date(), real = ymd_(now);
  let fd = real;
  try {
    const id = ESPN_DATA && (ESPN_DATA.scoringPeriodId || (ESPN_DATA.status || {}).latestScoringPeriod);
    const props = PropertiesService.getScriptProperties();
    let map = null; try { map = JSON.parse(props.getProperty('ESPN_DAY') || 'null'); } catch (e) { map = null; }
    if (!map || !map.id) map = { id: 27, date: '2026-10-25' };
    if (id) {
      fd = addDays_(map.date, id - map.id);
      if (fd > real || fd < addDays_(real, -2)) fd = real;           // repère incohérent : on garde l'horloge
      else if (id !== map.id) props.setProperty('ESPN_DAY', JSON.stringify({ id: id, date: fd }));
    } else if (+Utilities.formatDate(now, 'America/Toronto', 'H') < 5) fd = addDays_(real, -1);   // ESPN muet : avant 5 h = hier
  } catch (e) { fd = real; }
  FNOW = fd === real ? now : new Date(fd + 'T16:00:00Z');            // midi à Toronto ce jour-là
  return FNOW;
}
// heure de début (UTC) de chaque match de la semaine : { date: { équipe: 'ISO' } } — sert au verrouillage de l'alignement
function gameTimes_(wg) {
  const out = {};
  wg.forEach(g => { if (!g.t) return; const o = out[g.date] = out[g.date] || {}; o[g.a] = g.t; o[g.h] = g.t; });
  return out;
}
function weekSchedule_() {
  const now = fantasyNow_();
  const dow = +Utilities.formatDate(now, 'America/Toronto', 'u');   // 1 = lundi … 7 = dimanche
  const today = ymd_(now);
  const sunday = ymd_(new Date(now.getTime() + (7 - dow) * 86400000));
  const nextMon = ymd_(new Date(now.getTime() + (8 - dow) * 86400000));
  const nextSun = ymd_(new Date(now.getTime() + (14 - dow) * 86400000));
  const j = fetchJsonAll_([`${WEB}/schedule/${today}`, `${WEB}/schedule/${nextMon}`]);
  const left = {}, next = {}, todayTeams = {}, liveTeams = {}, seen = {}, weekGames = [];
  const add = (m, t) => { m[t] = (m[t] || 0) + 1; };
  // Les deux calendriers (7 jours chacun, à partir d'aujourd'hui et du lundi suivant) se chevauchent :
  // on ne compte chaque match qu'une fois.
  j.forEach(w => (w.gameWeek || []).forEach(day => (day.games || []).forEach(g => {
    if (g.gameType !== CONFIG.GAME_TYPE || seen[g.id]) return;
    seen[g.id] = true;
    const teams = [g.awayTeam.abbrev, g.homeTeam.abbrev];
    if (day.date >= today && day.date <= sunday) weekGames.push({ id: g.id, date: day.date, a: g.awayTeam.abbrev, h: g.homeTeam.abbrev, t: g.startTimeUTC || '', st: g.gameState || '' });
    if (day.date === today && (g.gameState === 'LIVE' || g.gameState === 'CRIT')) teams.forEach(t => { liveTeams[t] = true; });   // match en cours
    if (day.date >= today && day.date <= sunday && (g.gameState === 'FUT' || g.gameState === 'PRE')) {
      teams.forEach(t => add(left, t));
      if (day.date === today) teams.forEach(t => { todayTeams[t] = true; });
    }
    if (day.date >= nextMon && day.date <= nextSun) teams.forEach(t => add(next, t));
  })));
  // Toutes les semaines (lundi → dimanche) jusqu'à la fin de la saison : matchs par équipe (fiche de joueur, « par semaine »)
  let weeks = [], games = {};
  // Calendrier de la saison (38 requêtes) : gardé 1 h, par semaine (clé = lundi). Les matchs de CE soir viennent d'en haut, toujours frais.
  const monK = ymd_(new Date(now.getTime() - (dow - 1) * 86400000)), cacheW = CacheService.getScriptCache(), hitW = cacheW.get('WEEKS_' + monK);
  if (hitW) { try { const o = JSON.parse(hitW); weeks = o.w; games = o.g; } catch (e) { weeks = []; games = {}; } }
  if (!weeks.length) try {
    // lundi de cette semaine ; on remonte 8 semaines pour couvrir le début de saison (les semaines sans match de saison régulière sont ignorées)
    const mon = monK, urls = [];
    for (let k = -8; k < 30; k++) urls.push(`${WEB}/schedule/${ymd_(new Date(new Date(mon + 'T12:00:00Z').getTime() + k * 7 * 86400000))}`);
    fetchJsonAll_(urls).forEach((w, k) => {
      const start = urls[k].split('/schedule/')[1], end = ymd_(new Date(new Date(start + 'T12:00:00Z').getTime() + 6 * 86400000)), n = {};
      let any = false;
      (w.gameWeek || []).forEach(day => {
        if (day.date < start || day.date > end) return;
        (day.games || []).forEach(g => {
          if (g.gameType !== CONFIG.GAME_TYPE) return;
          any = true; [g.awayTeam.abbrev, g.homeTeam.abbrev].forEach(t => add(n, t));
          // calendrier de chaque équipe (fiche de joueur) : [date, adversaire, 1 = à domicile]
          const a = g.awayTeam.abbrev, h = g.homeTeam.abbrev;
          (games[a] = games[a] || []).push([day.date, h, 0]); (games[h] = games[h] || []).push([day.date, a, 1]);
        });
      });
      if (any) weeks.push({ s: start, e: end, n: n });
    });
    try { const js = JSON.stringify({ w: weeks, g: games }); if (weeks.length && js.length < 95000) cacheW.put('WEEKS_' + monK, js, 3600); } catch (e) { /* trop gros : pas de cache */ }
  } catch (e) { WARN.push('Calendrier des semaines : ' + e.message); }
  // matchs en cours : part du match qui reste à jouer (période et horloge), pour compter la fin du match dans les projections
  const liveLeft = {};
  if (Object.keys(liveTeams).length) try {
    const sc = fetchJsonAll_([`${WEB}/score/${today}`])[0] || {};
    (sc.games || []).forEach(g => {
      if (g.gameState !== 'LIVE' && g.gameState !== 'CRIT') return;
      const per = (g.periodDescriptor && g.periodDescriptor.number) || 1, sec = g.clock && g.clock.secondsRemaining != null ? g.clock.secondsRemaining : 600;
      const inter = g.clock && g.clock.inIntermission;
      const elapsed = Math.min(3600, (per - 1) * 1200 + (inter ? 1200 : 1200 - sec));
      const f = per > 3 ? 0 : Math.max(0, Math.round((1 - elapsed / 3600) * 100) / 100);
      [g.awayTeam && g.awayTeam.abbrev, g.homeTeam && g.homeTeam.abbrev].forEach(t => { if (t) liveLeft[t] = f; });
    });
  } catch (e) { /* facultatif */ }
  return { left: left, next: next, today: todayTeams, live: liveTeams, liveLeft: liveLeft, weekGames: weekGames, weekEnd: sunday, weeks: weeks, games: games };
}

// ---------------- Simulation du reste de la saison ----------------
// avail (facultatif) : part de sa valeur selon son statut. Sans avail : un blessé ne compte pas (cette semaine).
// Pour le reste de la saison, on suppose qu'il revient : même règle que l'app (« long terme ») — LBP/absent 60 %, suspendu 50 %, incertain 95 %.
const AVAIL_LONG = { INJURY_RESERVE: 0.6, IR: 0.6, OUT: 0.6, SUSPENSION: 0.5, DAY_TO_DAY: 0.95 };
function lineupPower_(players, val0, avail) {
  const L = CONFIG.LINEUP;
  const val = avail ? p => val0(p) * (avail[p.status] == null ? 1 : avail[p.status]) : val0;
  const ok = avail ? players : players.filter(p => !OUT_STATUSES[p.status]);
  const by = (a, b) => val(b) - val(a);
  const F = ok.filter(p => p.grp === 'F').sort(by), D = ok.filter(p => p.grp === 'D').sort(by);
  const util = F.slice(L.F).concat(D.slice(L.D)).sort(by).slice(0, L.UTIL);
  const sk = F.slice(0, L.F).concat(D.slice(0, L.D), util).reduce((s, p) => s + val(p), 0) * CONFIG.GAMES_PER_WEEK * APP.INJURY_FACTOR;
  const g = ok.filter(p => p.grp === 'G').map(p => val(p) * (p.share || CONFIG.GOALIE_START_SHARE) * CONFIG.GAMES_PER_WEEK)
    .sort((a, b) => b - a).slice(0, L.G).reduce((s, x) => s + x, 0);
  return sk + g;
}
function gauss_() { let u = 0, v = 0; while (!u) u = Math.random(); while (!v) v = Math.random(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v); }

// Matchs restants du calendrier ESPN : [{period, a: sheetName, b: sheetName, liveA, liveB, frac}]
function remainingSchedule_() {
  const j = ESPN_DATA;
  if (!j || !j.schedule) return { games: [], playoffTeams: 0 };
  const cur = (j.status && j.status.currentMatchupPeriod) || 0;
  const name = id => ESPN_SHEET_OF[id] || '';
  const dow = +Utilities.formatDate(fantasyNow_(), 'America/Toronto', 'u');
  const games = [];
  j.schedule.forEach(m => {
    if (!m.home || !m.away || m.matchupPeriodId < cur) return;
    if (m.matchupPeriodId === cur && m.winner && m.winner !== 'UNDECIDED') return;
    const pts = s => typeof s.totalPointsLive === 'number' ? s.totalPointsLive : (s.totalPoints || 0);
    const a = name(m.home.teamId), b = name(m.away.teamId);
    if (!a || !b) return;
    const isCur = m.matchupPeriodId === cur;
    games.push({ period: m.matchupPeriodId, a: a, b: b, liveA: isCur ? pts(m.home) : 0, liveB: isCur ? pts(m.away) : 0,
                 frac: isCur ? Math.max(0, (8 - dow) / 7) : 1, cur: isCur });
  });
  const set = (j.settings && j.settings.scheduleSettings) || {};
  return { games: games, playoffTeams: set.playoffTeamCount || 8, current: cur };
}

function simulate_(teamsOut, sched) {
  const names = teamsOut.map(t => t.team);
  const idx = {}; names.forEach((n, i) => { idx[n] = i; });
  const N = APP.SIMS, T = names.length;
  const po = new Array(T).fill(0), first = new Array(T).fill(0), winsSum = new Array(T).fill(0), rankSum = new Array(T).fill(0);
  for (let s = 0; s < N; s++) {
    const w = teamsOut.map(t => t.record ? t.record.w + t.record.tie / 2 : 0);
    const pf = teamsOut.map(t => t.record ? t.record.pf : 0);
    sched.games.forEach(g => {
      const ia = idx[g.a], ib = idx[g.b];
      if (ia === undefined || ib === undefined) return;
      const pw = t => g.cur && t.powerNow != null ? t.powerNow : (t.powerBy && t.powerBy[g.period] != null ? t.powerBy[g.period] : t.power);
      const pa = pw(teamsOut[ia]), pb = pw(teamsOut[ib]);
      const sa = g.liveA + pa * g.frac + gauss_() * APP.WEEK_SD * Math.sqrt(g.frac);
      const sb = g.liveB + pb * g.frac + gauss_() * APP.WEEK_SD * Math.sqrt(g.frac);
      if (sa > sb) w[ia]++; else w[ib]++;
      pf[ia] += sa; pf[ib] += sb;
    });
    const order = names.map((n, i) => i).sort((x, y) => (w[y] - w[x]) || (pf[y] - pf[x]));
    order.forEach((i, r) => {
      rankSum[i] += r + 1; winsSum[i] += w[i];
      if (r < sched.playoffTeams) po[i]++;
      if (r === 0) first[i]++;
    });
  }
  teamsOut.forEach((t, i) => {
    t.sim = { playoffs: po[i] / N, first: first[i] / N, wins: winsSum[i] / N, rank: rankSum[i] / N };
  });
}

// ---------------- Instantané pour l'app ----------------
function buildAppSnapshot_(ss, teams, players, index, aliases) {
  mark_('Équipes LNH actuelles');
  try { INJ = injuries_(); } catch (e) { INJ = null; WARN.push('Blessures (dates de retour) : ' + e.message); }
  try { INJ_FIRST = injFirstSeen_(); } catch (e) { INJ_FIRST = {}; }
  try { CUR_TEAMS = currentTeams_(); } catch (e) { CUR_TEAMS = null; WARN.push('Équipes LNH actuelles : ' + e.message); }
  // présences sur la glace d'abord : le drapeau « joue blessé » (temps de jeu −20 % sur 3 matchs) en a besoin
  mark_('Présences sur la glace');
  try { ROLES = typeof iceRoles_ === 'function' ? iceRoles_() : null; } catch (e) { WARN.push('Présences sur la glace : ' + e.message); }
  try { LINEQ = lineQuality_(players); } catch (e) { LINEQ = {}; WARN.push('Compagnons de trio : ' + e.message); }
  let mp = {};
  setProgress_(76, 'Stats avancées MoneyPuck…');
  try { mp = moneyPuck_(ss); } catch (e) { WARN.push('Stats avancées MoneyPuck : ' + e.message); }
  try {   // fraîcheur : matchs de retard de MoneyPuck sur la LNH (joueurs réguliers) ; Xavier utilise des taux par match MoneyPuck, mais un retard de 2 matchs ou plus mérite d'être signalé
    const lag = players.filter(p => p.pos !== 'G' && p.gp >= 10 && mp[p.id] && mp[p.id].gp > 0).map(p => p.gp - mp[p.id].gp).sort((a, b) => a - b);
    const med = lag.length ? lag[Math.floor(lag.length / 2)] : 0;
    if (med >= 2) WARN.push(`Stats avancées MoneyPuck en retard de ${med} matchs sur la LNH (mises à jour de MoneyPuck en attente)`);
  } catch (e) { /* rien */ }
  mark_('Projections GAF');
  const gaf = gafStats_(ss);
  setProgress_(82, 'Calendrier et moteur de projection…');
  let sch = { left: {}, next: {}, today: {}, weekEnd: '', weeks: [] };
  try { sch = weekSchedule_(); } catch (e) { WARN.push('Calendrier : ' + e.message); }

  mark_('Gardiens récents + moteur');
  try { const g2 = goalieRecentShares_(players, sch.games || {}); GK_RECENT = g2.rec || {}; GK_ARR = g2.arr || {}; } catch (e) { WARN.push('Gardiens récents : ' + e.message); }
  // Projection maison d'avant-saison (moteur réglé sur 4 saisons), combinée à GAF
  let pjPri = {}, gafW = 0.5;
  try { if (typeof pjCurrentPriors_ === 'function') { pjPri = pjCurrentPriors_(); gafW = pjParams_().gafW; if (gafW == null) gafW = 0.5;
    const Bf = inSeason_(); if (Bf && Bf.final && Bf.final.w != null) gafW = Bf.final.w; } }   // poids réglé en cours de saison, si retenu
  catch (e) { WARN.push('Moteur de projection : ' + e.message); }
  const combine = (g, m) => {
    if (!g) return m ? Object.assign({ pos: '' }, m) : null;
    if (!m) return g;
    const o = { pos: g.pos, gp: g.gp };
    ['g', 'a', 'ppp', 'shp', 'sog', 'hit', 'blk', 'fpg'].forEach(k => { o[k] = gafW * (g[k] || 0) + (1 - gafW) * (m[k] || 0); });
    return o;
  };
  const keyOf = n => { const k = norm_(n); return aliases[k] || k; };
  const OVR = getOverrides_();
  const rostered = {};
  // MODÈLE OFFICIEL (Bascule.gs) : Doctor Strange pour les patineurs, Xavier en ombre (mx) ; MODEL_OFFICIEL = 'xavier' : app d'avant, à l'identique
  let BSC = null; try { BSC = typeof basculePrep_ === 'function' ? basculePrep_() : null; } catch (e) { BSC = null; WARN.push('Doctor Strange : ' + e.message); }
  const enrich = (name, nhl, pos, status, p) => {
    const g = grp_(pos || (p && p.pos));
    const gafPrior = gaf[keyOf(name)] || gaf[norm_(name)] || null;
    const pjPrior = g !== 'G' && p ? pjPri[p.id] || null : null;
    const engG = g === 'G' && p && pjPri._gk && pjPri._gk[p.id] != null ? pjPri._gk[p.id] : null;
    const prior = g === 'G' ? gafPrior : combine(gafPrior, pjPrior);
    const m = g === 'G' ? modelGoalie_(p, prior, p ? mp[p.id] : null, name, engG)
                        : modelSkater_(p, prior, p ? mp[p.id] : null, g, pjPrior, pjPri._lg, gafPrior);
    const mx0 = m.model;   // Xavier avant « Mon info » (bascule Strange)
    let gsx = null;   // MODE OMBRE GSAx γ ≈ −1 (Ombres.gs) : calculé à côté, jamais lu par l'app
    if (g === 'G' && p && typeof gsxShadow_ === 'function') { try { gsx = gsxShadow_(m, p, mp[p.id], pjPri._gsx); } catch (e) { gsx = null; } }
    const team = (CUR_TEAMS && ((p && CUR_TEAMS.id[p.id]) || CUR_TEAMS.nom[norm_(name)])) || (p && p.team) || nhl || '';   // équipe actuelle (échanges compris)
    const ov = OVR[name];
    let st = ov && ov.out && ov.out >= ymd_(new Date()) ? 'OUT' : (status || '');
    // Filets de sécurité blessures : le statut fantasy d'ESPN est parfois vide (surtout chez les joueurs libres)
    // un statut ESPN explicite « ACTIVE » (joueur d'une équipe de la ligue) fait foi : on ne le remplace jamais
    // (sinon un joueur qui revient au jeu reste « absent » chez nous alors qu'ESPN l'a réactivé — Hagel, Barkov, 25 nov.)
    let absN = 0;
    if (!st) {
      const i0 = INJ ? INJ[norm_(name)] : null, td = ymd_(new Date());
      if (i0 && (!i0.r || i0.r > td)) {                       // 1) liste des blessés LNH d'ESPN
        if (/^IR/.test(i0.s) || /injured reserve/i.test(i0.s)) st = 'INJURY_RESERVE';
        else if (/^OUT$/i.test(i0.s) || /suspens/i.test(i0.s)) st = 'OUT';
        else if (/day/i.test(i0.s) && !st) st = 'DAY_TO_DAY';
      }
      if (!st && p && p.id && g !== 'G') {   // pas les gardiens : un auxiliaire manque des matchs normalement             // 2) absent des derniers matchs de son équipe
        absN = missedGames_(p.id, (CUR_TEAMS && CUR_TEAMS.id[p.id]) || p.team || nhl);
        if (absN >= 3) st = 'OUT';
      }
    }
    const ij = INJ && (OUT_STATUSES[st] || st === 'DAY_TO_DAY') ? INJ[norm_(name)] || null : null;
    // retour estimé (ESPN) ; date dépassée mais toujours blessé → on suppose dans 3 jours
    // « Mon info » : total de points visé sur la saison (ex. McDavid 175) — sa projection pour le reste de la saison suit
    if (ov && ov.pts > 0 && g !== 'G' && p && m.rates) {
      const season = typeof pjGames_ === 'function' ? pjGames_(String(CONFIG.SEASON)) : 82;
      const left = Math.max(1, season - (TEAM_GP[team] || p.gp || 0)), cur = (+p.g || 0) + (+p.a || 0);
      const R = m.rates, pg = (R.g || 0) + (R.a || 0), want = Math.max(0, (ov.pts - cur) / left), S = CONFIG.SCORING;
      if (pg > 0) {
        const f = want / pg;
        m.model += (f - 1) * (S.G * (R.g || 0) + S.A * (R.a || 0) + S.PPP * (R.ppp || 0) + S.SHP * (R.shp || 0));
        ['g', 'a', 'ppp', 'shp'].forEach(k => { R[k] = (R[k] || 0) * f; });
      }
    }
    if (BSC && g !== 'G') basculeApply_(BSC, p, m, mx0);   // patineurs : model = Strange (repli : Xavier, fb = 1) ; Xavier gardé dans m.mx
    const today0 = ymd_(new Date()), ret = ij && ij.r ? (ij.r >= today0 ? ij.r : addDays_(today0, 3))   // retour prévu aujourd'hui = aujourd'hui (une date déjà passée : dans 3 jours, par prudence)
       : (ov && ov.out && ov.out >= today0 ? addDays_(ov.out, 1) : null);
    return {
      name: name, pos: pos || (p && p.pos) || '', grp: g, nhl: team, status: st,
      gp: p ? p.gp : 0, fpg: p && p.gp ? round_(p.fpg) : null, gaf: gafPrior ? round_(gafPrior.fpg) : null,
      pj: pjPrior ? round_(pjPrior.fpg) : engG != null ? round_(engG) : null,
      model: round_(m.model), share: m.share !== undefined ? round_(m.share) : null,
      shareFixed: !!m.shareFixed, inj: m.inj ? 1 : 0,
      perGame: round_(g === 'G' ? m.model * (m.share || CONFIG.GOALIE_START_SHARE) : m.model),   // FP attendus par match de son équipe
      deserved: m.deserved === null ? null : round_(m.deserved), luck: m.luck === null ? null : round_(m.luck),
      signal: g === 'G' ? '' : signal_(m, p ? p.gp : 0),
      toi: m.toi ? round_(m.toi) : null, pptoi: m.pptoi ? round_(m.pptoi) : null, role: m.role != null ? m.role : undefined, ml: m.ml != null ? m.ml : undefined, rec: m.rec != null ? m.rec : undefined, ppR: m.ppR, rt: m.rt, avail: m.avail != null ? m.avail : undefined, gsax: m.gsax ? round_(m.gsax) : null,
      left: sch.left[team] || 0, next: sch.next[team] || 0, today: !!sch.today[team], live: !!(sch.live && sch.live[team]),
      liveLeft: sch.liveLeft && sch.liveLeft[team] != null ? sch.liveLeft[team] : null,
      id: p ? p.id : null,
      ret: ret, injT: ij ? ij.t : (absN >= 3 ? 'Absent' : null), injC: ij ? ij.c : (absN >= 3 ? 'N’a pas joué les ' + absN + ' derniers matchs de son équipe' : null), absN: absN || undefined, lq: m.lq || 0, mlq: m.mlq != null ? round_(m.mlq) : undefined, gsx: gsx != null ? round_(gsx) : undefined,
      injD: ij && ij.d ? ij.d : undefined, injL: ij && ij.l ? ij.l : undefined, injDet: ij && ij.dt ? ij.dt : undefined, injSide: ij && ij.sd ? ij.sd : undefined,
      injFirst: ij && INJ_FIRST[norm_(name)] ? INJ_FIRST[norm_(name)] : undefined,
      mx: m.mx != null ? round_(m.mx) : undefined, fb: m.fb ? 1 : undefined,
      x: playerSheet_(g, p, m, p ? mp[p.id] : null, gafPrior, pjPrior, team)
    };
  };

  mark_('Classement ESPN + modèle des joueurs');
  const st = espnStandings_();
  const sheetToId = {};
  Object.keys(ESPN_SHEET_OF).forEach(id => { sheetToId[ESPN_SHEET_OF[id]] = +id; });
  const teamsOut = teams.map(t => {
    const ps = t.players.map(x => {
      rostered[keyOf(x.name)] = true;
      const p = findPlayer_(x.name, x.nhl, x.pos, index, aliases);
      const q = enrich(x.name, x.nhl, x.pos, x.status, p);
      // case ESPN connue : 1 = case de la réserve des blessés (ne compte pas dans les 21 places), 0 = une des 21 places
      // (un joueur au statut IR peut occuper une des 21 places : sans ce 0, l'app le croyait dans une case IR)
      const sl = ESPN_SLOT[norm_(x.name)];
      if (sl === 8) q.ir = 1; else if (sl != null) q.ir = 0;
      return q;
    });
    const e = st ? st.byId[sheetToId[t.team]] : null;
    return {
      team: t.team, players: ps,
      record: e ? { w: e.w, l: e.l, tie: e.tie, pf: round_(e.pf), pa: round_(e.pa), apW: e.apW, apL: e.apL,
                    live: e.live === '' ? null : round_(e.live), opp: e.opp === '' ? null : (ESPN_SHEET_OF[e.opp] || ''),
                    oppLive: e.oppLive === '' ? null : round_(e.oppLive), wkW: e.wkW, wkL: e.wkL } : null,
      power: round_(lineupPower_(ps, p => p.model || 0, AVAIL_LONG)),        // remplacé par la moyenne semaine par semaine (powerByPeriod_)
      powerNow: round_(lineupPower_(ps, p => p.model || 0)),                  // cette semaine : les blessés ne jouent pas
      powerReal: round_(lineupPower_(ps, p => (p.gp ? p.fpg || 0 : 0)))
    };
  });

  // transactions de la ligue (14 jours) + sonde MoneyPuck (1 fois par jour)
  mark_('Transactions ESPN');
  try { TX_CACHE = espnTransactions_(); } catch (e) { TX_CACHE = []; WARN.push('Transactions ESPN : ' + e.message); }
  try { if (false) mpProbe_(); } catch (e) { /* sonde facultative */ }
  mark_('Stats de la semaine');
  try { WEEKST = weekStats_(sch.weekEnd); } catch (e) { WARN.push('Stats de la semaine : ' + e.message); }
  mark_('Force des équipes');
  try { TSTR = teamStrength_(); } catch (e) { WARN.push('Force des équipes : ' + e.message); }
  mark_('Duel ESPN jour par jour');
  try { WKROS = espnWeekRosters_(); } catch (e) { WARN.push('Duel ESPN jour par jour : ' + e.message); }
  mark_('Gardiens partants (DailyFaceoff)');
  try { MPG = mpGames_(sch.weekGames); } catch (e) { WARN.push('MoneyPuck (gardiens partants, chances de victoire) : ' + e.message); }
  try { STARTERS = dfoStarters_(); } catch (e) { WARN.push('Gardiens partants : ' + e.message); }
  try { GMOD = gameModel_(); } catch (e) { GMOD = null; WARN.push('Modèle de match : ' + e.message); }
  mark_('Arénas (mises en échec, tirs bloqués)');
  try { ARENA = arenaFactors_(); } catch (e) { WARN.push('Arénas : ' + e.message); }
  try { PEN = penFactors_(); } catch (e) { WARN.push('Discipline des équipes : ' + e.message); }
  mark_('Trios du jour (DailyFaceoff)');
  try { DFOL = dfoForApp_(dfoLines_()); } catch (e) { WARN.push('Trios du jour : ' + e.message); }
  try { CAL = calResolve_(); } catch (e) { CAL = getCal_(); WARN.push('Calibration : ' + e.message); }
  mark_('Défense adverse');
  try { OPP_ADJ = oppAdjust_(); } catch (e) { WARN.push('Adversaires : ' + e.message); }
  mark_('Journal ESPN');
  try { JOURNAL = espnJournal_(); } catch (e) { WARN.push('Journal ESPN : ' + e.message); }
  setProgress_(90, 'Simulation de 2 000 saisons…');
  const sched = remainingSchedule_();
  try { powerByPeriod_(teamsOut, sched, sch.weekEnd, sch.games && Object.keys(sch.games).length ? sch.games : null, sch.weeks); } catch (e) { WARN.push('Force par semaine : ' + e.message); }
  try { calWeekLog_(ss, teamsOut, sched, sch.games); } catch (e) { console.log('Journal calendrier : ' + e.message); }
  if (sched.games.length) simulate_(teamsOut, sched);

  // Joueurs libres : tous les joueurs LNH ayant joué cette saison, absents de tous les alignements
  // (l'onglet Ballotage en montre les meilleurs ; Chercher les couvre tous)
  mark_('Joueurs libres');
  const waivers = players.filter(p => p.gp >= 1 && !rostered[keyOf(p.name)])
    .map(p => enrich(p.name, p.team, p.pos, ESPN_STATUS[norm_(p.name)] || '', p))
    .sort((a, b) => b.perGame - a.perGame).slice(0, 900);

  // Propriété ESPN (toutes les ligues) des joueurs libres : % possédé et variation sur 7 jours — « course au ballotage »
  try { const OW = espnOwnership_(); waivers.forEach(p => { const o = OW[norm_(p.name)]; if (o) { p.own = o.o; p.ownChg = o.c; if (o.w) p.wv = o.w; } }); }
  catch (e) { WARN.push('Propriété ESPN : ' + e.message); }
  let myMoves = [];
  try { myMoves = myMoves_(teamsOut, waivers); } catch (e) { WARN.push('Bilan de tes moves : ' + e.message); }

  const snap = {
    v: 1, updated: stamp_(), fday: ymd_(fantasyNow_()), names: ESPN_NAME_OF, season: CONFIG.SEASON, me: APP.MY_TEAM, weekEnd: sch.weekEnd, weeks: sch.weeks || [], teamGames: sch.games || {}, gt: gameTimes_(sch.weekGames || []),
    playoffTeams: sched.playoffTeams || 8, currentPeriod: sched.current || null,
    config: { gpw: CONFIG.GAMES_PER_WEEK, lineup: CONFIG.LINEUP, sd: APP.WEEK_SD, injury: APP.INJURY_FACTOR,
              share: CONFIG.GOALIE_START_SHARE, sims: APP.SIMS, luck: APP.LUCK,
              k: inSeason_() ? Object.assign({}, APP.K, inSeason_().K, { gx: inSeason_().kxg, g: inSeason_().gsrc === 'tirs' || inSeason_().gsrc === 'mix' ? inSeason_().K.g : inSeason_().kg, gstart: inSeason_().gk ? inSeason_().gk.k : APP.K.gstart }) : APP.K,
              bt: inSeason_() },
    espn: espnLeagueInfo_(), tx: TX_CACHE, txSeen: TX_SEEN, ovr: getOverrides_(), watch: getWatch_(), untouch: getUntouch_(), rookies: rookies_(), lsv: LSV, odds: getOdds_(), moves: myMoves, journal: JOURNAL, roles: ROLES, gm: GMOD, opp: OPP_ADJ, starters: STARTERS, mpg: MPG, wk: WEEKST, tstr: TSTR, wkr: WKROS, lines: DFOL, cal: CAL, hh: getHH_(), arena: ARENA, pen: PEN,
    teams: teamsOut, waivers: waivers, schedule: sched.games, warn: (BSC && basculeWarn_(BSC, WARN), WARN.slice()), mo: BSC ? basculeSnap_(BSC) : undefined,
    sources: ['LNH (api-web.nhle.com)', 'ESPN Fantasy', 'GAF Aggregate Projections', 'MoneyPuck.com']
  };
  try { snap.w0 = w0Compute_(snap); w0Log_(snap.w0); } catch (e) { WARN.push('W0 : ' + e.message); }
  try { if (typeof j3Annotate_ === 'function') j3Annotate_(snap); } catch (e) { console.log('J3 : ' + e.message); }   // mode ombre (J3Store.gs) : nouveaux champs seulement, après W0
  setProgress_(96, 'Enregistrement…');
  mark_('Écriture des données');
  const json = JSON.stringify(snap);
  const sh = hiddenSheet_(ss, APP.DATA_SHEET);
  const chunks = [];
  for (let i = 0; i < json.length; i += 40000) chunks.push([json.slice(i, i + 40000)]);
  sh.clearContents();
  sh.getRange(1, 1, chunks.length, 1).setValues(chunks);
  LAST_JSON = json; snapPut_(json);
  try { calServerLog_(json); } catch (e) { console.log('Prédiction du lundi : ' + e.message); }
  try { hhLog_(json); } catch (e) { console.log('HashtagHockey : ' + e.message); }
}
// Fiche de joueur (onglets Équipes / Chercher / Ballotage) : stats de la saison, projection stat par stat, stats avancées
function playerSheet_(g, p, m, mp, gafPrior, pjPrior, team) {
  const r3 = x => (typeof x === 'number' && isFinite(x) ? Math.round(x * 1000) / 1000 : null);
  const season = typeof pjGames_ === 'function' ? pjGames_(String(CONFIG.SEASON)) : 82;
  const teamLeft = Math.max(0, season - (TEAM_GP[team] || (p ? p.gp : 0) || 0));
  const o = { tl: teamLeft };
  if (g === 'G') {
    o.s = p ? [p.w, p.ga, p.sv, p.so, p.otl].map(v => +v || 0) : null;
    o.base = r3(m.base); o.k = m.k;
    // Prévision stat par stat (par match joué) : GAF mélangé à la saison avec le même k que les FP,
    // puis ramenée au niveau réel de la ligue (2025-26) : les analystes donnent ~25,3 arrêts par match (réel 23,5),
    // 2,89 buts accordés (réel 2,74), 0,50 victoire (réel 0,47) : ils surestiment surtout les tirs reçus. On ne force PLUS cette ligne de stats à égaler les FP maison :
    // l'ancien forçage mettait l'écart sur les buts accordés et faisait tomber tous les % d'arrêts sous ,900.
    const GK = ['w', 'ga', 'sv', 'so', 'otl'], LG = [0.5, 2.9, 25.5, 0.06, 0.1], n = p ? p.gp || 0 : 0, S = CONFIG.SCORING;
    const gr = gafPrior && gafPrior.sv ? GK.map(k => gafPrior[k] || 0) : null;
    if (gr) o.gr = gr.map(r3);
    // Niveau de la ligue : les analystes supposent ~,8975 d'arrêts en moyenne ; la ligue est plus bas (tendance à la baisse
    // chaque année, et ,891 jusqu'ici cette saison). Backtest 2022-23 à 2025-26 : moitié saison passée − ,0025, moitié saison
    // en cours → erreur de ~,001 sur le niveau du reste de la saison. On décale la base de chaque gardien d'autant.
    const pr = (gr || LG).slice(), k = m.k || 100, L = leagueSv_();
    if (L && L.target) {
      const sh = pr[1] + pr[2], sp = sh ? pr[2] / sh : 0.8975, sp2 = Math.min(0.94, Math.max(0.85, sp + (L.target - 0.8975)));
      pr[2] = sh * sp2; pr[1] = sh * (1 - sp2);
    }
    const r = GK.map((key, i) => (k * pr[i] + n * (o.s ? o.s[i] / Math.max(1, n) : 0) * (n ? 1 : 0)) / (k + n));
    // moins de TIRS (arrêts ET buts × 0,93) : le % d'arrêts de chaque gardien reste celui des analystes mélangé à sa saison
    const CAL = [0.95, 0.93, 0.93, 0.85, 1];          // victoires, buts accordés, arrêts, blanchissages, défaites en prol.
    for (let i = 0; i < 5; i++) r[i] *= CAL[i];
    o.r = r.map(r3);
    if (mp && mp.gp) { o.xga = r3(mp.gxg); o.ga = mp.gga; o.mgp = mp.gp; }
    return o;
  }
  const K = ['g', 'a', 'ppp', 'shp', 'sog', 'hit', 'blk'];
  o.s = p ? K.map(k => +p[k] || 0) : null;
  o.r = m.rates ? K.map(k => r3(m.rates[k])) : null;
  if (gafPrior && gafPrior.g != null) o.gr = K.map(k => r3(gafPrior[k]));
  if (pjPrior && pjPrior.g != null) o.pr = K.map(k => r3(pjPrior[k]));
  if (pjPrior && pjPrior.ly) o.ly = pjPrior.ly;
  if (mp && mp.gp) o.adv = { gp: mp.gp, toi: Math.round(mp.toi), pptoi: Math.round(mp.pptoi), ixg: r3(mp.ixg), a1: mp.a1, a2: mp.a2,
                             att: mp.att, sogm: mp.sogm, ppatt: mp.ppatt, onxg: r3(mp.onxg), ong: mp.ong };
  return o;
}
// Fiche de joueur, vue « par semaine » : ses matchs de la saison, un par un (demandé par la page au besoin)
function playerGames(id, grp) {
  const cache = CacheService.getScriptCache(), key = 'PG2_' + id;
  const hit = cache.get(key);
  if (hit) return hit;
  // l'API stats LNH refuse maintenant le filtre par joueur : journal de matchs de api-web, plus les feuilles de match
  // (mises en échec et tirs bloqués, gardées 6 h par match pour servir à tous les joueurs)
  const r = UrlFetchApp.fetch(`${WEB}/player/${id}/game-log/${CONFIG.SEASON}/${CONFIG.GAME_TYPE}`, { muteHttpExceptions: true });
  const log = r.getResponseCode() === 200 ? (JSON.parse(r.getContentText()).gameLog || []) : [];
  let out;
  if (grp === 'G') {
    out = log.map(g => ({ d: String(g.gameDate || '').slice(0, 10), w: g.decision === 'W' ? 1 : 0, ga: g.goalsAgainst || 0,
      sv: Math.max(0, (g.shotsAgainst || 0) - (g.goalsAgainst || 0)), so: g.shutouts || 0, otl: g.decision === 'O' ? 1 : 0 }));
  } else {
    const hb = boxHitsBlocks_(log.map(g => g.gameId));
    out = log.map(g => { const x = (hb[g.gameId] || {})[id] || [0, 0];
      return { d: String(g.gameDate || '').slice(0, 10), g: g.goals || 0, a: g.assists || 0, ppp: g.powerPlayPoints || 0, shp: g.shorthandedPoints || 0,
               sog: g.shots || 0, hit: x[0], blk: x[1] }; });
  }
  const json = JSON.stringify(out.filter(g => g.d).sort((a, b) => (a.d < b.d ? -1 : 1)));
  try { cache.put(key, json, 1800); } catch (e) { /* rien */ }
  return json;
}
// Mises en échec et tirs bloqués de chaque joueur, par match : { gameId: { playerId: [mises en échec, tirs bloqués] } }
function boxHitsBlocks_(ids) {
  const cache = CacheService.getScriptCache(), out = {}, todo = [];
  ids.forEach(g => { const h = cache.get('BXHB_' + g); if (h) { try { out[g] = JSON.parse(h); return; } catch (e) {} } todo.push(g); });
  for (let k = 0; k < todo.length; k += 20) {
    const batch = todo.slice(k, k + 20);
    UrlFetchApp.fetchAll(batch.map(g => ({ url: `${WEB}/gamecenter/${g}/boxscore`, muteHttpExceptions: true }))).forEach((r, i) => {
      if (r.getResponseCode() !== 200) return;
      const b = JSON.parse(r.getContentText()).playerByGameStats || {}, m = {};
      ['awayTeam', 'homeTeam'].forEach(t => ['forwards', 'defense'].forEach(k2 => ((b[t] || {})[k2] || []).forEach(p => { m[p.playerId] = [p.hits || 0, p.blockedShots || 0]; })));
      out[batch[i]] = m;
      try { cache.put('BXHB_' + batch[i], JSON.stringify(m), 21600); } catch (e) { /* rien */ }
    });
  }
  return out;
}
// Infos de ligue ESPN pour l'app : limite d'acquisitions par duel (et ton total), calendrier des séries
function espnLeagueInfo_() {
  const j = ESPN_DATA;
  if (!j) return null;
  const set = j.settings || {}, acq = set.acquisitionSettings || {}, sch = set.scheduleSettings || {};
  const cur = (j.status && j.status.currentMatchupPeriod) || null;
  let used = null, total = null;
  (j.teams || []).forEach(t => {
    if (ESPN_SHEET_OF[t.id] !== APP.MY_TEAM) return;
    const tc = t.transactionCounter || {};
    total = tc.acquisitions != null ? tc.acquisitions : null;
    const m = tc.matchupAcquisitionTotals || {};
    used = cur != null && m[cur] != null ? m[cur] : (cur != null ? 0 : null);
  });
  // périodes de duel → jours (scoring periods) : pour situer les semaines de séries
  const mp = sch.matchupPeriods || {};
  return { cur: cur, regCount: sch.matchupPeriodCount || null, poLen: sch.playoffMatchupPeriodLength || 1,
           poTeams: sch.playoffTeamCount || null, periods: Object.keys(mp).length ? mp : null,
           firstScoringDay: (j.status && j.status.firstScoringPeriod) || 1, curScoringDay: j.scoringPeriodId || (j.status && j.status.latestScoringPeriod) || null,
           // « matchupLimitPerScoringPeriod » : la limite est donnée par jour de duel (1 × 7 jours = 7 par semaine),
           // mais elles s'utilisent quand on veut dans la semaine (toutes le même jour si on veut)
           gMax: set.rosterSettings && set.rosterSettings.positionLimits && +set.rosterSettings.positionLimits['5'] > 0 ? +set.rosterSettings.positionLimits['5'] : null,
           acqLimit: acq.matchupAcquisitionLimit != null && acq.matchupAcquisitionLimit >= 0 ? acq.matchupAcquisitionLimit * (acq.matchupLimitPerScoringPeriod ? 7 : 1) : null,
           acqUsed: used, acqSeason: total, acqSeasonLimit: acq.acquisitionLimit != null && acq.acquisitionLimit >= 0 ? acq.acquisitionLimit : null };
}
// Part des départs de chaque gardien sur les 10 derniers matchs de son équipe (matchs un par un, gardés 6 h)
function goalieRecentShares_(players, teamGames) {
  // rec : part des départs sur les 10 derniers matchs de son équipe
  // arr : depuis son arrivée dans son équipe actuelle (échange, rappel) → [départs, matchs de l'équipe depuis son 1er match avec elle]
  const cache = CacheService.getScriptCache(), hit = cache.get('GK_RECENT2');
  if (hit) return JSON.parse(hit);
  const gs = players.filter(p => p.pos === 'G' && p.gp >= 2), today = ymd_(new Date()), rec = {}, arr = {};
  // journal de matchs de api-web (l'API stats LNH refuse le filtre par joueur) : mêmes champs gameDate, gamesStarted, teamAbbrev
  const res = UrlFetchApp.fetchAll(gs.map(p => ({ url: `${WEB}/player/${p.id}/game-log/${CONFIG.SEASON}/${CONFIG.GAME_TYPE}`, muteHttpExceptions: true })));
  res.forEach((r, i) => {
    if (r.getResponseCode() !== 200) return;
    const p = gs[i], rows = JSON.parse(r.getContentText()).gameLog || [];
    const played = (teamGames[p.team] || []).map(g => g[0]).filter(d => d < today);
    const last10 = played.slice(-10);
    if (last10.length >= 5) rec[p.id] = Math.round(rows.filter(g => (g.gamesStarted || 0) > 0 && last10.indexOf(String(g.gameDate || '').slice(0, 10)) >= 0).length / last10.length * 100) / 100;
    const mine = rows.filter(g => g.teamAbbrev === p.team).map(g => String(g.gameDate || '').slice(0, 10)).sort();
    if (mine.length) { const since = played.filter(d => d >= mine[0]).length, st = rows.filter(g => g.teamAbbrev === p.team && (g.gamesStarted || 0) > 0).length;
      if (since < played.length) arr[p.id] = [st, since]; }
  });
  const out = { rec: rec, arr: arr };
  try { cache.put('GK_RECENT2', JSON.stringify(out), 21600); } catch (e) { /* rien */ }
  return out;
}
// Journal de bord : ton alignement ESPN jour par jour (actifs, banc, points de chaque joueur), 28 derniers jours, gardé jusqu'au lendemain
function espnJournal_() {
  if (!ESPN_DATA || !CONFIG.ESPN_LEAGUE_ID) return null;
  const sh = hiddenSheet_(SpreadsheetApp.getActiveSpreadsheet(), 'APP Journal'), today = ymd_(new Date());
  if (sh.getLastRow() && String(sh.getRange(1, 1).getDisplayValue()) === today) {
    try { return JSON.parse(sh.getRange(1, 2, 1, Math.max(1, sh.getLastColumn() - 1)).getValues()[0].join('')); } catch (e) { /* on relit */ }
  }
  const cur = ESPN_DATA.scoringPeriodId || (ESPN_DATA.status && ESPN_DATA.status.latestScoringPeriod);
  const myId = Object.keys(ESPN_SHEET_OF).find(id => ESPN_SHEET_OF[id] === APP.MY_TEAM);
  if (!cur || !myId) return null;
  const base = `https://${ESPN_HOSTS[0]}/apis/v3/games/fhl/seasons/${CONFIG.ESPN_SEASON}/segments/0/leagues/${CONFIG.ESPN_LEAGUE_ID}?view=mBoxscore&view=mMatchupScore&scoringPeriodId=`;
  const ids = []; for (let d = cur - 1; d >= Math.max(1, cur - 28); d--) ids.push(d);
  const res = UrlFetchApp.fetchAll(ids.map(d => Object.assign({ url: base + d }, espnOptions_(true))));
  const days = [];
  res.forEach((r, i) => {
    if (r.getResponseCode() !== 200) return;
    let j; try { j = JSON.parse(r.getContentText()); } catch (e) { return; }
    const d = ids[i], date = ymd_(new Date(Date.now() - (cur - d) * 86400000));
    (j.schedule || []).forEach(m => ['home', 'away'].forEach(side => {
      const t = m[side]; if (!t || String(t.teamId) !== String(myId) || !t.rosterForCurrentScoringPeriod) return;
      const rows = (t.rosterForCurrentScoringPeriod.entries || []).map(e => {
        const pe = e.playerPoolEntry || {}, pl = pe.player || {}, el = pl.eligibleSlots || [];
        return [pl.fullName || '', Math.round((pe.appliedStatTotal || 0) * 10) / 10, e.lineupSlotId,
                el.indexOf(5) >= 0 ? 'G' : el.indexOf(4) >= 0 && !(el.indexOf(0) >= 0 || el.indexOf(1) >= 0 || el.indexOf(2) >= 0 || el.indexOf(3) >= 0) ? 'D' : 'F'];
      });
      if (rows.length && !days.find(x => x.d === date)) days.push({ d: date, rows: rows });
    }));
  });
  const out = { days: days.sort((a, b) => (a.d < b.d ? -1 : 1)), bench: [7], ir: [8] };
  const json = JSON.stringify(out), parts = []; for (let i = 0; i < json.length; i += 45000) parts.push(json.slice(i, i + 45000));
  sh.clearContents(); sh.getRange(1, 1, 1, parts.length + 1).setValues([["'" + today].concat(parts)]);
  return out;
}
// Stats de la semaine en cours (lundi → aujourd'hui) pour TOUS les joueurs : id LNH → [matchs, FP]. Pour le duel de la semaine.
function weekStats_(weekEnd) {
  if (!weekEnd) return null;
  const mon = ymd_(new Date(new Date(weekEnd + 'T12:00:00Z').getTime() - 6 * 86400000)), today = ymd_(new Date());
  const cache = CacheService.getScriptCache(), ck = 'WKST_' + mon, hit = cache.get(ck);
  if (hit) return JSON.parse(hit);
  const url = (path, start) => nhlStatsUrl_(path, { agg: true, game: true, from: mon, to: today, start: start });
  const pages = (path, n) => { const L = []; for (let i = 0; i < n; i++) L.push({ url: url(path, i * 100), muteHttpExceptions: true, path: path }); return L; };
  const reqs = pages('skater/summary', 10).concat(pages('skater/realtime', 10), pages('goalie/summary', 2));
  const res = UrlFetchApp.fetchAll(reqs.map(r => ({ url: r.url, muteHttpExceptions: true })));
  const rows = { 'skater/summary': [], 'skater/realtime': [], 'goalie/summary': [] };
  res.forEach((r, i) => { if (r.getResponseCode() === 200) { try { rows[reqs[i].path] = rows[reqs[i].path].concat(JSON.parse(r.getContentText()).data || []); } catch (e) {} } });
  const S = CONFIG.SCORING, rt = {}, out = { from: mon, p: {} };
  rows['skater/realtime'].forEach(r => { rt[r.playerId] = r; });
  rows['skater/summary'].forEach(r => {
    const x = rt[r.playerId] || {};
    const fp = S.G * (r.goals || 0) + S.A * (r.assists || 0) + S.PPP * (r.ppPoints || 0) + S.SHP * (r.shPoints || 0) + S.SOG * (r.shots || 0) + S.HIT * (x.hits || 0) + S.BLK * (x.blockedShots || 0);
    out.p[r.playerId] = [r.gamesPlayed || 0, Math.round(fp * 10) / 10];
  });
  rows['goalie/summary'].forEach(r => {
    const fp = S.W * (r.wins || 0) + S.GA * (r.goalsAgainst || 0) + S.SV * (r.saves || 0) + S.SO * (r.shutouts || 0) + S.OTL * (r.otLosses || 0);
    out.p[r.playerId] = [r.gamesStarted != null ? r.gamesStarted : (r.gamesPlayed || 0), Math.round(fp * 10) / 10];
  });
  try { cache.put(ck, JSON.stringify(out), 600); } catch (e) {}
  return out;
}
// Force des équipes LNH (classement) : buts pour / contre par match → chances de victoire d'un match (gardiens)
function teamStrength_() {
  const cache = CacheService.getScriptCache(), hit = WARM_ ? null : cache.get('TSTR');
  if (hit) return JSON.parse(hit);
  const r = UrlFetchApp.fetch(`${WEB}/standings/now`, { muteHttpExceptions: true });
  if (r.getResponseCode() !== 200) return null;
  const out = {};
  (JSON.parse(r.getContentText()).standings || []).forEach(t => {
    const ab = t.teamAbbrev && (t.teamAbbrev.default || t.teamAbbrev); if (!ab) return;
    out[ab] = { gp: t.gamesPlayed || 0, gf: t.goalFor || 0, ga: t.goalAgainst || 0 };
  });
  try { cache.put('TSTR', JSON.stringify(out), 3 * 3600); } catch (e) {}
  return out;
}
// Le duel de la semaine selon ESPN, jour par jour : pour chaque équipe fantasy, les points de chaque joueur
// PENDANT qu'il était dans l'alignement (ajouts et retraits compris) — actifs (comptés) vs banc.
// { per, days, cur, teams: { feuille: { idESPN: [nom, FP comptés, FP banc, jours actifs joués, jours banc joués, jours dans l'équipe] } } }
function espnWeekRosters_() {
  if (!ESPN_DATA || !CONFIG.ESPN_LEAGUE_ID) return null;
  const st = ESPN_DATA.status || {}, per = st.currentMatchupPeriod, mp = ((ESPN_DATA.settings || {}).scheduleSettings || {}).matchupPeriods || {};
  const cur = ESPN_DATA.scoringPeriodId || st.latestScoringPeriod;
  // matchupPeriods donne des semaines, pas des jours : les jours de la semaine = du lundi (heure de l'Est) jusqu'à aujourd'hui
  const dow = +Utilities.formatDate(fantasyNow_(), 'America/Toronto', 'u');   // 1 = lundi … 7 = dimanche (jour fantasy)
  const ids = []; for (let d = Math.max(1, cur - (dow - 1)); d <= cur; d++) ids.push(d);
  if (!per || !ids.length) return null;
  const cache = CacheService.getScriptCache(), ck = 'WKR_' + per + '_' + ids.join('-') + '_' + Object.keys(ESPN_SHEET_OF).length, hit = cache.get(ck);
  if (hit) return JSON.parse(hit);
  const base = `https://${ESPN_HOSTS[0]}/apis/v3/games/fhl/seasons/${CONFIG.ESPN_SEASON}/segments/0/leagues/${CONFIG.ESPN_LEAGUE_ID}?view=mBoxscore&view=mMatchupScore&scoringPeriodId=`;
  const res = UrlFetchApp.fetchAll(ids.map(d => Object.assign({ url: base + d }, espnOptions_(true))));
  const out = { per: per, days: ids, cur: cur, teams: {} };
  res.forEach((r, ri) => {
    if (r.getResponseCode() !== 200) return;
    let j; try { j = JSON.parse(r.getContentText()); } catch (e) { return; }
    const day = ids[ri];
    (j.schedule || []).forEach(m => {
      if (m.matchupPeriodId !== per) return;
      ['home', 'away'].forEach(side => {
        const t = m[side]; if (!t || !t.rosterForCurrentScoringPeriod) return;
        const sheet = ESPN_SHEET_OF[t.teamId]; if (!sheet) return;
        const T = out.teams[sheet] || (out.teams[sheet] = {});
        (t.rosterForCurrentScoringPeriod.entries || []).forEach(e => {
          const pe = e.playerPoolEntry || {}, pl = pe.player || {}, pts = Math.round((pe.appliedStatTotal || 0) * 10) / 10;
          if (e.lineupSlotId === 8) return;                                     // réserve des blessés : ne compte pas
          // [nom, FP comptés, FP au banc, jours actifs avec un match, jours au banc avec un match, tous les jours dans l'équipe]
          const x = T[e.playerId] || (T[e.playerId] = [pl.fullName || '', 0, 0, [], [], []]);
          const st = (pl.stats || []).find(z => z.scoringPeriodId === day && z.statSourceId === 0 && z.stats && Object.keys(z.stats).length);
          const played = !!st || pts !== 0;
          x[5].push(day);
          if (e.lineupSlotId === 7) { x[2] += pts; if (played) x[4].push(day); } else { x[1] += pts; if (played) x[3].push(day); }
        });
      });
    });
  });
  Object.keys(out.teams).forEach(k => Object.keys(out.teams[k]).forEach(id => { const x = out.teams[k][id]; x[1] = Math.round(x[1] * 10) / 10; x[2] = Math.round(x[2] * 10) / 10; }));
  try { cache.put(ck, JSON.stringify(out), 600); } catch (e) {}
  return out;
}
// Blessures LNH (ESPN) : type, date de retour estimée, note. { nomnormalisé: { r: 'AAAA-MM-JJ', t, s, c } } — gardé 1 h.
let INJ = null;
const addDays_ = (d, n) => ymd_(new Date(new Date(d + 'T12:00:00Z').getTime() + n * 86400000));
const dayDiff_ = (a, b) => Math.round((new Date(b + 'T12:00:00Z') - new Date(a + 'T12:00:00Z')) / 86400000);
function injuries_() {
  const cache = CacheService.getScriptCache(), hit = WARM_ ? null : cache.get('INJ2');
  if (hit) return JSON.parse(hit);
  // site.web.api : site.api refuse les serveurs de Google (403)
  let r = UrlFetchApp.fetch('https://site.web.api.espn.com/apis/site/v2/sports/hockey/nhl/injuries', { muteHttpExceptions: true });
  if (r.getResponseCode() !== 200) r = UrlFetchApp.fetch('https://site.api.espn.com/apis/site/v2/sports/hockey/nhl/injuries', { muteHttpExceptions: true });
  if (r.getResponseCode() !== 200) throw new Error('ESPN ' + r.getResponseCode());
  const out = {};
  (JSON.parse(r.getContentText()).injuries || []).forEach(t => (t.injuries || []).forEach(i => {
    const a = i.athlete || {}, d = i.details || {}; if (!a.displayName) return;
    out[norm_(a.displayName)] = { r: d.returnDate ? String(d.returnDate).slice(0, 10) : '', t: d.type || '', s: (d.fantasyStatus && d.fantasyStatus.abbreviation) || i.status || '', c: String(i.shortComment || '').slice(0, 220),
      d: i.date ? String(i.date).slice(0, 10) : '', l: d.location || '', dt: d.detail || '', sd: d.side || '' };
  }));
  try { cache.put('INJ2', JSON.stringify(out), 3600); } catch (e) {}
  return out;
}
// Part d'une semaine (s → e) où un joueur est disponible, selon sa date de retour estimée
function availWeek_(p, s, e) {
  const out = OUT_STATUSES[p.status];
  if (!out && p.status !== 'DAY_TO_DAY') return 1;
  if (!p.ret) return out ? AVAIL_LONG[p.status] || 0.6 : 1;      // pas de date : règle générale
  if (p.ret <= s) return 1;
  if (p.ret > e) return 0;
  return (dayDiff_(p.ret, e) + 1) / 7;
}
// Force de chaque équipe semaine par semaine (période ESPN → FP attendus), blessés comptés selon leur retour
// Force d'une période avec le VRAI calendrier : chaque jour, meilleur alignement (10 A, 6 D, 2 UTIL) parmi les patineurs dont
// l'équipe joue ce jour-là, et les 2 meilleurs gardiens qui jouent (selon leur part de départs). Labo (18 déc. 2026, semaines 4 à 10 de la ligue,
// effectif du lundi, sans regarder les moves) : corrélation avec les points réels 0,43 contre 0,33 avec « × 3 matchs »,
// erreur 18,7 contre 20,0 FP, bon gagnant des duels 60 % contre 48 % (n = 42, petit échantillon).
function lineupPowerDays_(players, val, days, tg) {
  const L = CONFIG.LINEUP, by = (a, b) => val(b) - val(a), set = {};
  Object.keys(tg).forEach(t => { set[t] = {}; (tg[t] || []).forEach(g => { set[t][g[0]] = 1; }); });
  let tot = 0;
  days.forEach(d => {
    const on = players.filter(p => set[p.nhl] && set[p.nhl][d]);
    const F = on.filter(p => p.grp === 'F').sort(by), D = on.filter(p => p.grp === 'D').sort(by);
    const util = F.slice(L.F).concat(D.slice(L.D)).sort(by).slice(0, L.UTIL);
    tot += F.slice(0, L.F).concat(D.slice(0, L.D), util).reduce((s, p) => s + val(p), 0) * APP.INJURY_FACTOR;
    tot += on.filter(p => p.grp === 'G').map(p => val(p) * (p.share || CONFIG.GOALIE_START_SHARE)).sort((a, b) => b - a).slice(0, L.G).reduce((s, x) => s + x, 0);
  });
  return tot;
}
// Dates de chaque période ESPN (vérifiées le 18 déc. 2026 directement chez ESPN, jour de pointage → période) :
// période 1 = 29 sept.–4 oct. (6 jours), puis des semaines lundi–dimanche, SAUF la période 19 = 1er–14 févr. (2 semaines, pause LNH).
// Séries : 24 = 15–21 mars, 25 = 22–28 mars, 26 = 29 mars–4 avril (dernier jour de pointage : 188 = 4 avril).
const PERIODS = { DAY1: '2026-09-29', LONG: { 19: 14 } };
function periodRange_(per) {
  let start = 0;
  for (let p = 1; p < per; p++) start += p === 1 ? 6 : (PERIODS.LONG[p] || 7);
  const len = per === 1 ? 6 : (PERIODS.LONG[per] || 7);
  return [addDays_(PERIODS.DAY1, start), addDays_(PERIODS.DAY1, start + len - 1)];
}
// Journal LAB Calendrier (ajout seulement) : le LUNDI, jour 1 de chaque période, prévision de chaque équipe pour la semaine avec
// le vrai calendrier jour par jour et avec l'ancienne méthode (× 3 matchs), sur l'effectif du moment. Une seule fois par période.
// Les points réels viennent ensuite des récapitulatifs ESPN (audit) ; aucun paramètre n'est réglé à partir de ce journal.
function calWeekLog_(ss, teamsOut, sched, tg) {
  const P = sched.current; if (!P || !tg || !Object.keys(tg).length) return;
  const pr = periodRange_(P), today = ymd_(fantasyNow_());
  if (today !== pr[0]) return;                                          // seulement le premier jour de la période
  const props = PropertiesService.getDocumentProperties();
  if (props.getProperty('CAL_WEEK_LOG') === String(P)) return;
  const days = []; for (let d = pr[0], i = 0; d <= pr[1] && i < 21; d = addDays_(d, 1), i++) days.push(d);
  const opp = {}; sched.games.forEach(g => { if (g.period === P) { opp[g.a] = g.b; opp[g.b] = g.a; } });
  const cap = Utilities.formatDate(new Date(), 'America/Toronto', "yyyy-MM-dd'T'HH:mm:ss");
  const rows = teamsOut.map(t => {
    const v = p => (p.model || 0) * availWeek_(p, pr[0], pr[1]);
    return [P, pr[0], pr[1], cap, t.team, opp[t.team] || '', round_(lineupPowerDays_(t.players, v, days, tg)),
            round_(lineupPower_(t.players, v, {}) * days.length / 7)];
  });
  const sh = txSheet_(ss, 'LAB Calendrier', ['période', 'début', 'fin', 'capture (Toronto)', 'équipe', 'adversaire', 'prévision calendrier réel', 'prévision × 3 matchs']);
  sh.getRange(sh.getLastRow() + 1, 1, rows.length, 8).setValues(rows);
  props.setProperty('CAL_WEEK_LOG', String(P));
}
function powerByPeriod_(teamsOut, sched, weekEnd, tg, weeks) {
  if (!weekEnd || !sched.current) return;
  const pers = {}; sched.games.forEach(g => { if (g.period > sched.current) pers[g.period] = 1; });
  teamsOut.forEach(t => {
    const by = {}; let sum = 0, n = 0;
    Object.keys(pers).forEach(k => {
      const per = +k, pr = periodRange_(per), s = pr[0], e = pr[1], days = [];
      const wmap = new Map(t.players.map(p => [p, availWeek_(p, s, e)]));
      for (let d = pr[0], i = 0; d <= pr[1] && i < 21; d = addDays_(d, 1), i++) days.push(d);
      by[per] = round_(tg ? lineupPowerDays_(t.players, p => (p.model || 0) * wmap.get(p), days, tg)
                          : lineupPower_(t.players, p => (p.model || 0) * wmap.get(p), {}));
      sum += by[per]; n++;
    });
    t.powerBy = by;
    if (n) t.power = round_(sum / n);                                  // force moyenne du reste de la saison
  });
}
// MoneyPuck, match par match (d'ici dimanche) : chances de victoire de chaque équipe et probabilité de départ de chaque gardien.
// { 'AAAA-MM-JJ': { ÉQUIPE: { w: 0.48, g: { idLNH: 0.42, … } } } } — chaque match gardé 2 h.
function mpGames_(games) {
  if (!games || !games.length) return null;
  const cache = CacheService.getScriptCache(), out = {}, todo = [];
  games.forEach(g => { const hit = cache.get('MPG_' + g.id); if (hit) put_(out, g, JSON.parse(hit)); else todo.push(g); });
  if (todo.length) {
    const B = 'https://moneypuck.com/moneypuck/', reqs = [];
    todo.forEach(g => ['predictions/' + g.id + '.csv', 'start_predictions/' + g.id + 'A.csv', 'start_predictions/' + g.id + 'H.csv']
      .forEach(u => reqs.push({ url: B + u, muteHttpExceptions: true })));
    const res = UrlFetchApp.fetchAll(reqs);
    const csv = r => { if (r.getResponseCode() !== 200) return []; let L; try { L = Utilities.parseCsv(r.getContentText().trim()); } catch (e) { return []; }   // vrai lecteur CSV (champs entre guillemets)
      if (L.length < 2 || L[0].length < 2) return [];
      const H = L[0]; return L.slice(1).map(c => { const o = {}; H.forEach((h, i) => { o[h] = c[i]; }); return o; }); };
    todo.forEach((g, i) => {
      const pr = csv(res[3 * i])[0], ga = csv(res[3 * i + 1]), gh = csv(res[3 * i + 2]);
      const hw = pr ? +pr.preGameMoneyPuckHomeWinPrediction || +pr.preGameHomeTeamWinOverallScore : NaN;
      const v = { hw: isFinite(hw) && hw > 0 ? Math.round(hw * 1000) / 1000 : null, ga: {}, gh: {} };
      ga.forEach(x => { if (x.goalie_id) v.ga[x.goalie_id] = Math.round(+x.final_start_probability * 1000) / 1000; });
      gh.forEach(x => { if (x.goalie_id) v.gh[x.goalie_id] = Math.round(+x.final_start_probability * 1000) / 1000; });
      if (v.hw != null || ga.length || gh.length) { try { cache.put('MPG_' + g.id, JSON.stringify(v), 7200); } catch (e) {} }
      put_(out, g, v);
    });
  }
  return out;
  function put_(o, g, v) {
    const d = o[g.date] || (o[g.date] = {});
    if (v.hw != null || Object.keys(v.ga).length) d[g.a] = { w: v.hw != null ? Math.round((1 - v.hw) * 1000) / 1000 : null, g: v.ga };
    if (v.hw != null || Object.keys(v.gh).length) d[g.h] = { w: v.hw, g: v.gh };
  }
}
// Équipe LNH actuelle de chaque joueur (alignements officiels) : un joueur échangé change d'équipe tout de suite,
// même s'il n'a pas encore joué pour sa nouvelle équipe. Gardé 1 h. { id: { idLNH: 'ABC' }, nom: { nomnormalisé: 'ABC' } }
const NHL_TEAMS = ['ANA','BOS','BUF','CGY','CAR','CHI','COL','CBJ','DAL','DET','EDM','FLA','LAK','MIN','MTL','NSH','NJD','NYI','NYR','OTT','PHI','PIT','SJS','SEA','STL','TBL','TOR','UTA','VAN','VGK','WSH','WPG'];
function currentTeams_() {
  const cache = CacheService.getScriptCache(), hit = WARM_ ? null : cache.get('CUR_TEAMS');
  if (hit) return JSON.parse(hit);
  const res = UrlFetchApp.fetchAll(NHL_TEAMS.map(t => ({ url: `${WEB}/roster/${t}/current`, muteHttpExceptions: true })));
  const out = { id: {}, nom: {} };
  let ok = 0;
  res.forEach((r, i) => {
    if (r.getResponseCode() !== 200) return;
    let j; try { j = JSON.parse(r.getContentText()); } catch (e) { return; }
    ok++;
    ['forwards', 'defensemen', 'goalies'].forEach(k => (j[k] || []).forEach(p => {
      out.id[p.id] = NHL_TEAMS[i];
      const n = `${(p.firstName || {}).default || ''} ${(p.lastName || {}).default || ''}`;
      out.nom[norm_(n)] = NHL_TEAMS[i];
    }));
  });
  if (ok < 25) return out;                       // lecture incomplète : on ne la garde pas en cache
  try { cache.put('CUR_TEAMS', JSON.stringify(out), 3600); } catch (e) {}
  return out;
}
// Gardiens partants (DailyFaceoff, page « starting goalies » : statut Confirmed / Likely / non indiqué), aujourd'hui et demain.
// Résultat : { 'aaaa-mm-jj': { ÉQUIPE: { n: nom, s: statut, t: heure de l'annonce } } }. Gardé 20 min.
// Depuis le 22 déc. 2026 : l'équipe vient de l'ABRÉVIATION donnée par la source (normalisée vers la LNH), plus du nom du gardien
// retrouvé dans le cache (cette association ne trouvait plus aucun gardien). Abréviation absente, inconnue ou en double ce jour-là :
// le gardien n'est PAS deviné ; l'erreur est notée dans _err (et dans les avertissements de l'app).
const DFO2NHL = { TB: 'TBL', NJ: 'NJD', SJ: 'SJS', LA: 'LAK', UTAH: 'UTA', ARI: 'UTA', MON: 'MTL', NAS: 'NSH', WAS: 'WSH', VEG: 'VGK', CLB: 'CBJ', CAL: 'CGY' };
function dfoTeam_(a) { const x = String(a || '').trim().toUpperCase(); if (!x) return null; const t = DFO2NHL[x] || x; return NHL_TEAMS.indexOf(t) >= 0 ? t : null; }
function dfoStarters_() {
  const cache = CacheService.getScriptCache(), hit = cache.get('DFO_STARTERS2');
  if (hit) return JSON.parse(hit);
  const days = [ymd_(new Date()), ymd_(new Date(Date.now() + 86400000))], out = { _err: [] };
  const UA = { 'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36', 'Accept': 'text/html' };
  const res = UrlFetchApp.fetchAll(days.map(d => ({ url: 'https://www.dailyfaceoff.com/starting-goalies/' + d, muteHttpExceptions: true, followRedirects: true, headers: UA })));
  let complete = true;
  res.forEach((r, i) => {
    const day = out[days[i]] = {};
    if (r.getResponseCode() !== 200) { out._err.push(days[i] + ' : HTTP ' + r.getResponseCode()); complete = false; return; }
    const m = r.getContentText().match(/<script id="__NEXT_DATA__"[^>]*>([\s\S]*?)<\/script>/);
    if (!m) { out._err.push(days[i] + ' : page sans données'); complete = false; return; }
    let games; try { games = JSON.parse(m[1]).props.pageProps.data || []; } catch (e) { out._err.push(days[i] + ' : format inattendu'); complete = false; return; }
    const seen = {};
    games.forEach(g => ['home', 'away'].forEach(side => {
      const nm = g[side + 'GoalieName']; if (!nm) return;
      const raw = g[side + 'TeamAbbreviation'], tm = dfoTeam_(raw);
      if (!tm) { out._err.push(days[i] + ' : abréviation absente ou inconnue « ' + (raw || '') + ' » pour ' + nm + ' (non associé)'); return; }
      if (seen[tm]) { out._err.push(days[i] + ' : ' + tm + ' apparaît deux fois (' + seen[tm] + ', ' + nm + ') : aucun gardien retenu'); day[tm] = null; return; }
      seen[tm] = nm;
      const st = g[side + 'NewsStrengthName'];
      day[tm] = { n: nm, s: st == null ? 'non indiqué' : String(st), t: g[side + 'NewsCreatedAt'] || '' };
    }));
    Object.keys(day).forEach(t => { if (day[t] === null) delete day[t]; });
  });
  if (out._err.length) { try { WARN.push('Gardiens partants : ' + out._err.join(' · ')); } catch (e) {} }
  if (complete) { try { cache.put('DFO_STARTERS2', JSON.stringify(out), 1200); } catch (e) {} }
  return out;
}
function dfoStartersLegacy_() {   // ANCIEN comportement (association par nom via le cache LNH), gardé pour comparaison avant/après ; sans cache

  const ss = SpreadsheetApp.getActiveSpreadsheet(), teamOf = {}, map = readCache_(ss);
  Object.keys(map).forEach(id => { const l = map[id]; if (l.pos === 'G' && l.name) teamOf[norm_(l.name)] = l.team; });
  const days = [ymd_(new Date()), ymd_(new Date(Date.now() + 86400000))], out = {};
  const UA = { 'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36', 'Accept': 'text/html' };
  const res = UrlFetchApp.fetchAll(days.map(d => ({ url: 'https://www.dailyfaceoff.com/starting-goalies/' + d, muteHttpExceptions: true, followRedirects: true, headers: UA })));
  res.forEach((r, i) => {
    if (r.getResponseCode() !== 200) return;
    const m = r.getContentText().match(/<script id="__NEXT_DATA__"[^>]*>([\s\S]*?)<\/script>/);
    if (!m) return;
    let j; try { j = JSON.parse(m[1]); } catch (e) { return; }
    const games = [], walk = o => { if (!o || typeof o !== 'object') return; if (o.homeGoalieName || o.awayGoalieName) { games.push(o); return; } Object.keys(o).forEach(k => walk(o[k])); };
    walk(j);
    const day = out[days[i]] = {};
    games.forEach(g => ['home', 'away'].forEach(side => {
      const nm = g[side + 'GoalieName'], st = g[side + 'NewsStrengthName'];
      if (!nm || !st) return;
      const tm = teamOf[norm_(nm)]; if (!tm) return;
      day[tm] = { n: nm, s: String(st) };
    }));
  });
  return out;
}
// Adversaire du soir (retenu par le backtest par match) : défense adverse (buts et tirs accordés, ramenés vers la ligue avec 10 matchs)
// → multiplicateur de la partie offensive (buts, passes, pts AN, tirs) d'un patineur pour un match contre cette équipe.
function oppAdjust_() {
  const raw = PropertiesService.getDocumentProperties().getProperty('BT_MATCHUP');
  const B = raw ? JSON.parse(raw) : null;
  if (!B || !B.coef || !Object.keys(B.coef).length) return null;
  const cache = CacheService.getScriptCache(), hit = WARM_ ? null : cache.get('OPP_ADJ2');
  if (hit) return JSON.parse(hit);
  const res = UrlFetchApp.fetchAll([
    { url: nhlStatsUrl_('team/summary', { season: CONFIG.SEASON }), muteHttpExceptions: true },
    { url: 'https://api.nhle.com/stats/rest/en/team', muteHttpExceptions: true }]);
  if (res[0].getResponseCode() !== 200 || res[1].getResponseCode() !== 200) return null;
  const rows = JSON.parse(res[0].getContentText()).data || [], tri = {};
  (JSON.parse(res[1].getContentText()).data || []).forEach(t => { tri[t.id] = t.triCode; });
  let gp = 0, ga = 0, sa = 0;
  rows.forEach(r => { gp += r.gamesPlayed || 0; ga += (r.goalsAgainstPerGame || 0) * (r.gamesPlayed || 0); sa += (r.shotsAgainstPerGame || 0) * (r.gamesPlayed || 0); });
  if (!gp) return null;
  const mGA = ga / gp, mSA = sa / gp, K = 10, sh = (x, n, m) => (x + m * K) / (n + K) / m - 1, out = { coef: B.coef, t: {} };
  rows.forEach(r => {
    const n = r.gamesPlayed || 0, ab = tri[r.teamId]; if (!ab || n < 5) return;
    const f = { ga: sh((r.goalsAgainstPerGame || 0) * n, n, mGA), sa: sh((r.shotsAgainstPerGame || 0) * n, n, mSA) };
    let m = 1; Object.keys(B.coef).forEach(k => { if (f[k] != null) m += B.coef[k] * f[k]; });
    out.t[ab] = Math.round(Math.max(0.8, Math.min(1.25, m)) * 1000) / 1000;
  });
  try { cache.put('OPP_ADJ2', JSON.stringify(out), 6 * 3600); } catch (e) {}
  return out;
}
// Présences sur la glace (feuilles de présences LNH, après chaque match) : qui est sur la 1re vague d'AN, avec qui il joue à 5 c. 5.
// 6 derniers matchs de chaque équipe (3 récents vs 3 d'avant → promotions et changements de duo). Résumés gardés dans « APP Glace ».
const ICE = { GAMES_PER_TEAM: 6, MAX_NEW: 40, SHEET: 'APP Glace', TRIES: 6 };
// Présences complètes ? Par équipe, la somme des secondes de ses patineurs ≈ 4,9 × la durée du match (5 patineurs, moins les
// infériorités, plus le filet désert). Une feuille de présences à laquelle il manque une période tombe à ≈ 3,3 : seuil 4,5.
// (Avant ce contrôle, des matchs lus trop tôt restaient en mémoire incomplets : temps de jeu récent sous-estimé → « joue blessé »
// à tort, compagnons de trio et matchs manqués faussés.)
function iceOk_(G) {
  const T = G && G.teams, ks = T ? Object.keys(T) : [];
  if (ks.length !== 2) return false;
  const len = Math.max(3600, +G.len || 0);
  return ks.every(t => Object.keys(T[t].p || {}).reduce((s, pid) => s + (+T[t].p[pid][0] || 0), 0) >= 4.5 * len);
}
// Nombre de matchs consécutifs (les plus récents) de son équipe actuelle qu'un joueur a manqués, d'après les présences sur la glace
let ABS_IDX = null;
function missedGames_(pid, team) {
  if (!ABS_IDX) {
    const last = {}, tg = {}, seen = {}, tms = {};
    Object.keys(ICE_STORE).forEach(id => {
      const T = (ICE_STORE[id] || {}).teams || {};
      Object.keys(T).forEach(t => { (tg[t] = tg[t] || []).push(+id); Object.keys(T[t].p || {}).forEach(q => { if (!last[q] || last[q] < +id) last[q] = +id;
        (seen[q] = seen[q] || {})[id] = 1; (tms[q] = tms[q] || {})[t] = 1; }); });
    });
    Object.keys(tg).forEach(t => tg[t].sort((a, b) => a - b));
    const ab = {};                                                 // présences : clé = id d'équipe LNH → on passe par l'abréviation
    try {
      const c = CacheService.getScriptCache(), hit = c.get('TRI1');
      let tri = hit ? JSON.parse(hit) : null;
      if (!tri) { tri = {}; (JSON.parse(UrlFetchApp.fetch('https://api.nhle.com/stats/rest/en/team').getContentText()).data || []).forEach(t => { tri[t.id] = t.triCode; }); c.put('TRI1', JSON.stringify(tri), 21600); }
      Object.keys(tg).forEach(id => { if (tri[id]) ab[tri[id]] = tg[id]; });
    } catch (e) {}
    ABS_IDX = { last: last, tg: ab, seen: seen, tms: tms };
  }
  const L = ABS_IDX.last[pid], g = ABS_IDX.tg[team];
  if (!L || !g || g.length < 5) return 0;                      // jamais vu ou données insuffisantes : on ne conclut rien
  return g.filter(id => id > L).length;
}
// Joueur revenu d'une longue absence ? (labo, 10 saisons, 890 cas : 8 matchs manqués d'affilée ou plus, puis présent aux 3 derniers
// matchs de son équipe) → sa présence de la saison se calcule SANS la longue absence (erreur 0,223 → 0,158, 9 saisons sur 9).
// Retourne la longueur de l'absence (0 si le joueur n'est pas dans ce cas). Les joueurs échangés en cours de saison sont exclus.
function longAbsence_(pid, team) {
  try { missedGames_(pid, team); } catch (e) { return 0; }       // construit l'index des présences
  const X = ABS_IDX, g = X && X.tg[team], sn = X && X.seen[pid];
  if (!g || g.length < 10 || !sn || Object.keys(X.tms[pid] || {}).length !== 1) return 0;
  let streak = 0, best = 0; g.forEach(id => { streak = sn[id] ? 0 : streak + 1; best = Math.max(best, streak); });
  const healthy = g.slice(-3).every(id => sn[id]);
  return best >= 8 && healthy ? best : 0;
}
let ICE_STORE = {}, LINEQ = {}, DFOL = null, CAL = [], L30TOI = {}, ARENA = null, PEN = null;
// Compagnons de trio (retenu par le backtest par match 2025-26, coef 0,1) : qualité de ses 2 principaux coéquipiers à 5 c. 5
// au DERNIER match (FP d'attaque par match de la saison) vs la moyenne de ses coéquipiers sur toute la saison → −1 à +1
function lineQuality_(players) {
  const off = {};
  // attaquants seulement, avec leurs compagnons attaquants (comme le test du labo : pente +0,10 = ce réglage)
  const fwd = {}; players.forEach(p => { if (p.pos !== 'G' && p.pos !== 'D') fwd[p.id] = true; });
  players.forEach(p => { if (fwd[p.id] && p.gp >= 5) off[p.id] = (3 * (+p.g || 0) + 2 * (+p.a || 0) + 0.5 * (+p.ppp || 0) + 0.5 * (+p.shp || 0) + 0.2 * (+p.sog || 0)) / p.gp; });
  const hist = {};
  Object.keys(ICE_STORE).map(Number).sort((a, b) => a - b).forEach(id => {
    const T = (ICE_STORE[id] || {}).teams || {};
    Object.keys(T).forEach(t => Object.keys(T[t].p || {}).forEach(pid => {
      if (!fwd[pid]) return;
      const ms = (T[t].p[pid][3] || []).map(m => m[0]).filter(m => off[m] != null).slice(0, 2);
      if (ms.length === 2) (hist[pid] = hist[pid] || []).push((off[ms[0]] + off[ms[1]]) / 2);
    }));
  });
  const out = {};
  Object.keys(hist).forEach(pid => {
    const h = hist[pid]; if (h.length < 3) return;
    const avg = h.reduce((x, v) => x + v, 0) / h.length; if (avg <= 0) return;
    out[pid] = Math.round(Math.max(-1, Math.min(1, h[h.length - 1] / avg - 1)) * 100) / 100;
  });
  return out;
}
function iceRoles_() {
  const ss = SpreadsheetApp.getActiveSpreadsheet(), games = readGames_(ss);
  if (!games.length) return null;
  const byTeam = {};
  games.forEach(g => [g.away, g.home].forEach(t => { (byTeam[t] = byTeam[t] || []).push(+g.id); }));
  const want = {};
  Object.keys(byTeam).forEach(t => byTeam[t].sort((a, b) => b - a).forEach(id => { want[id] = true; }));   // toute la saison (compagnons de trio)
  const sh = hiddenSheet_(ss, ICE.SHEET), store = {};
  const raw = sh.getLastRow() ? sh.getRange(1, 1, sh.getLastRow(), 2).getValues() : [];   // VITESSE : gardé pour éviter une réécriture identique
  raw.forEach(r => { if (r[0]) { try { store[+r[0]] = JSON.parse(r[1]); } catch (e) {} } });
  // un match dont les présences sont incomplètes (feuille de la LNH pas encore finie au moment de la lecture) est relu,
  // au plus ICE.TRIES fois ; en attendant, il n'entre dans aucun calcul
  const todo = Object.keys(want).map(Number).filter(id => !store[id] || (!iceOk_(store[id]) && (store[id].tries || 0) < ICE.TRIES)).sort((a, b) => b - a).slice(0, ICE.MAX_NEW);
  for (let k = 0; k < todo.length; k += 10) {
    const batch = todo.slice(k, k + 10), urls = [];
    batch.forEach(id => { urls.push(`https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=${id}`, `${WEB}/gamecenter/${id}/play-by-play`); });
    const res = UrlFetchApp.fetchAll(urls.map(u => ({ url: u, muteHttpExceptions: true })));
    batch.forEach((id, i) => {
      const a = res[2 * i], b = res[2 * i + 1];
      if (a.getResponseCode() !== 200 || b.getResponseCode() !== 200) return;
      try { const old = store[id], G = iceGame_(JSON.parse(a.getContentText()).data || [], JSON.parse(b.getContentText()));
        if (!iceOk_(G)) G.tries = ((old && old.tries) || 0) + 1;
        store[id] = G; } catch (e) { /* match illisible : on réessaiera */ }
    });
  }
  // on ne garde que les matchs voulus
  const keep = Object.keys(want).filter(id => store[id]);
  const rows = keep.map(id => [+id, JSON.stringify(store[id])]);
  // VITESSE : la feuille contient déjà exactement ces lignes (rien de lu, rien d'écarté) → on ne la réécrit pas
  const same = rows.length === raw.length && rows.every((r, i) => r[0] === raw[i][0] && r[1] === raw[i][1]);
  if (!same) { sh.clearContents(); if (keep.length) sh.getRange(1, 1, keep.length, 2).setValues(rows); }
  ICE_STORE = {}; keep.forEach(id => { if (iceOk_(store[id])) ICE_STORE[id] = store[id]; });
  // par équipe : 3 derniers matchs vs 3 d'avant
  const out = {}, names = {}, goalie = {};
  // matchs déjà gardés avant le correctif : on écarte les gardiens (positions du cache LNH de la saison)
  const isD = {};
  try { const cm = readCache_(ss); Object.keys(cm).forEach(id => { if (cm[id].pos === 'G') goalie[id] = true; if (cm[id].pos === 'D') isD[id] = true; }); } catch (e) {}
  Object.keys(byTeam).forEach(t => {
    const ids = byTeam[t].sort((a, b) => b - a).filter(id => ICE_STORE[id]).slice(0, ICE.GAMES_PER_TEAM);
    if (ids.length < 3) return;
    const agg = list => {
      const pl = {}; let teamPP = 0;
      list.forEach(id => {
        const G = store[id], side = G.teams[t]; if (!side) return;
        teamPP += side.pp;
        Object.keys(side.p).forEach(pid => {
          if (goalie[pid]) return;
          const r = side.p[pid], o = pl[pid] || (pl[pid] = { pp: 0, es: 0, toi: 0, gp: 0, m: {} });
          o.pp += r[1]; o.es += r[2]; o.toi += r[0]; o.gp++; names[pid] = r[4] || names[pid];
          (r[3] || []).forEach(([mid, sec]) => { if (!goalie[mid]) o.m[mid] = (o.m[mid] || 0) + sec; });
        });
      });
      const rank = Object.keys(pl).sort((x, y) => pl[y].pp - pl[x].pp);
      rank.forEach((pid, i) => { pl[pid].rank = pl[pid].pp > 0 ? i + 1 : 99; });
      return { pl: pl, teamPP: teamPP, n: list.length };
    };
    const now = agg(ids.slice(0, 3)), prev = agg(ids.slice(3, 6));
    Object.keys(now.pl).forEach(pid => {
      const a = now.pl[pid], b = prev.pl[pid];
      // défenseur : son partenaire de paire (le défenseur avec qui il passe le plus de temps) ; attaquant : ses 2 compagnons de trio (attaquants)
      const mates = o => Object.keys(o.m).filter(m => !!isD[m] === !!isD[pid]).sort((x, y) => o.m[y] - o.m[x]).slice(0, isD[pid] ? 1 : 2);
      out[pid] = { pp: a.rank, ppPrev: b ? b.rank : null, ppm: Math.round(a.pp / Math.max(1, a.gp)), toi: Math.round(a.toi / Math.max(1, a.gp)),
                   share: now.teamPP ? Math.round(a.pp / now.teamPP * 100) / 100 : 0,
                   sharePrev: b && prev.teamPP ? Math.round(b.pp / prev.teamPP * 100) / 100 : (prev.n ? 0 : null),
                   mates: mates(a), matesPrev: b ? mates(b) : null, gp: a.gp, team: t };
    });
  });
  // saison complète avec son équipe actuelle (présences complètes seulement) : s = [temps de jeu, temps en AN, temps d'AN de l'équipe
  // dans ses matchs, matchs] — pour le rôle en AN (labo : 10 saisons sur 10) et le temps de jeu d'avant ses 3 derniers matchs
  Object.keys(byTeam).forEach(t => {
    const agg = {};
    byTeam[t].filter(id => ICE_STORE[id]).forEach(id => { const side = ICE_STORE[id].teams[t]; if (!side) return;
      Object.keys(side.p).forEach(pid => { const r = side.p[pid], o = agg[pid] || (agg[pid] = [0, 0, 0, 0]); o[0] += r[0]; o[1] += r[1]; o[2] += side.pp; o[3]++; }); });
    Object.keys(agg).forEach(pid => { if (out[pid] && out[pid].team === t) out[pid].s = agg[pid]; });
  });
  Object.keys(out).forEach(pid => { delete out[pid].team; });
  Object.keys(out).forEach(pid => { out[pid].mates = out[pid].mates.map(m => names[m] || m); if (out[pid].matesPrev) out[pid].matesPrev = out[pid].matesPrev.map(m => names[m] || m); });
  // Temps de jeu des 30 derniers jours (idée 8 : niveau qui évolue) : pid → [minutes par match, matchs]
  const lim = ymd_(new Date(Date.now() - 30 * 86400000)), l30 = {};
  games.forEach(g => { if (String(g.date) <= lim || !ICE_STORE[+g.id]) return;
    const T = ICE_STORE[+g.id].teams || {};
    Object.keys(T).forEach(t => Object.keys(T[t].p || {}).forEach(pid => { if (goalie[pid]) return; const o = l30[pid] || (l30[pid] = [0, 0]); o[0] += T[t].p[pid][0]; o[1]++; })); });
  L30TOI = {}; Object.keys(l30).forEach(pid => { L30TOI[pid] = [l30[pid][0] / l30[pid][1] / 60, l30[pid][1]]; });
  return out;
}
// Un match : par équipe, temps d'AN de l'équipe et, par joueur, [temps de jeu, temps en AN, temps à 5 c. 5, 3 meilleurs coéquipiers à 5 c. 5, nom]
function iceGame_(shifts, pbp) {
  const sec = t => { const m = String(t || '').split(':'); return m.length === 2 ? (+m[0]) * 60 + (+m[1]) : 0; };
  const awayId = pbp.awayTeam && pbp.awayTeam.id;
  // situation seconde par seconde (période × 1200 s ; prolongation comprise) à partir des codes de situation du déroulement
  const T = 1200 * 5, sit = new Array(T).fill('1551');
  const plays = (pbp.plays || []).filter(pl => pl.situationCode && pl.periodDescriptor && pl.periodDescriptor.periodType !== 'SO')
    .map(pl => ({ t: (pl.periodDescriptor.number - 1) * 1200 + sec(pl.timeInPeriod), c: String(pl.situationCode) })).sort((a, b) => a.t - b.t);
  for (let i = 0; i < plays.length; i++) { const end = i + 1 < plays.length ? plays[i + 1].t : T; for (let x = plays[i].t; x < Math.min(end, T); x++) sit[x] = plays[i].c; }
  const onIce = {}, info = {}, isG = {};
  (pbp.rosterSpots || []).forEach(r => { if (r.positionCode === 'G') isG[r.playerId] = true; });   // les gardiens ne sont pas des coéquipiers de trio
  shifts.filter(r => r.typeCode === 517 && r.period >= 1 && r.period <= 5 && !isG[r.playerId]).forEach(r => {
    const a = (r.period - 1) * 1200 + sec(r.startTime), b = (r.period - 1) * 1200 + sec(r.endTime);
    const tm = r.teamId; (onIce[tm] = onIce[tm] || []).push([r.playerId, a, Math.min(b, T)]);
    info[r.playerId] = (r.firstName || '') + ' ' + (r.lastName || '');
  });
  const out = { teams: {} };
  Object.keys(onIce).forEach(tm => {
    const isAway = +tm === awayId, perSec = Array.from({ length: T }, () => []);
    onIce[tm].forEach(([pid, a, b]) => { for (let x = a; x < b; x++) perSec[x].push(pid); });
    const P = {}; let teamPP = 0;
    const get = pid => P[pid] || (P[pid] = { toi: 0, pp: 0, es: 0, m: {} });
    for (let x = 0; x < T; x++) {
      const c = sit[x], ag = +c[0], as = +c[1], hs = +c[2], hg = +c[3];
      const my = isAway ? as : hs, opp = isAway ? hs : as, myG = isAway ? ag : hg, oppG = isAway ? hg : ag;
      const pp = my > opp && myG === 1 && oppG === 1, ev = my === 5 && opp === 5 && myG === 1 && oppG === 1;
      const L = perSec[x]; if (!L.length) continue;
      if (pp) teamPP++;
      L.forEach(pid => { const o = get(pid); o.toi++; if (pp) o.pp++; if (ev) o.es++; });
      if (ev) for (let i = 0; i < L.length; i++) for (let j = i + 1; j < L.length; j++) { get(L[i]).m[L[j]] = (get(L[i]).m[L[j]] || 0) + 1; get(L[j]).m[L[i]] = (get(L[j]).m[L[i]] || 0) + 1; }
    }
    const pl = {};
    Object.keys(P).forEach(pid => { const o = P[pid];
      pl[pid] = [o.toi, o.pp, o.es, Object.keys(o.m).sort((a, b) => o.m[b] - o.m[a]).slice(0, 3).map(m => [+m, o.m[m]]), info[pid] || ''];
    });
    out.teams[tm] = { pp: teamPP, p: pl };  // clé = id d'équipe LNH (comme « LNH Parties »)
  });
  out.len = plays.length ? Math.max(3600, plays[plays.length - 1].t) : 3600;   // durée du match (prolongation comprise), pour iceOk_
  return out;
}
function round_(x) { return typeof x === 'number' && isFinite(x) ? Math.round(x * 100) / 100 : null; }

// =====================================================================================
// LIGUE : transactions ESPN, corrections manuelles (« Mon info »),
// nouvelles des joueurs, sonde des gardiens partants MoneyPuck
// =====================================================================================
const LG = { TX_DAYS: 14, NAMES_PROP: 'ESPN_NAMES', OVR_PROP: 'MY_OVERRIDES' };

// Noms des joueurs ESPN (id → nom), gardés d'une mise à jour à l'autre pour nommer les joueurs libérés
function espnNames_() {
  const props = PropertiesService.getDocumentProperties();
  let map = {}; try { map = JSON.parse(props.getProperty(LG.NAMES_PROP) || '{}'); } catch (e) { map = {}; }
  ((ESPN_DATA && ESPN_DATA.teams) || []).forEach(t => (((t.roster || {}).entries) || []).forEach(e => {
    const p = e.playerPoolEntry && e.playerPoolEntry.player; if (p && p.id && p.fullName) map[p.id] = p.fullName;
  }));
  try { props.setProperty(LG.NAMES_PROP, JSON.stringify(map)); } catch (e) { /* trop gros : on garde en mémoire seulement */ }
  return map;
}
// Transactions des 14 derniers jours (échanges, ajouts, retraits) de TOUTE la ligue, de 2 sources :
//  1) ESPN (vue mTransactions2, jour par jour, avec un filtre de types — sans filtre, ESPN ne renvoie que tes transactions) ;
//     un échange accepté (TRADE_ACCEPT) ne contient souvent pas les joueurs : on les prend dans sa proposition liée.
//  2) le News Tracker du classeur (changements d'alignement détectés à chaque synchro ESPN) : rattrape ce qu'ESPN aurait raté.

// Sonde en lecture seule : historique des transactions d'une saison ESPN (toute la ligue), jours de pointage [a, b].
// Ne modifie rien. Sert au laboratoire (concurrence au ballottage). Saison ESPN : 2027 = 2026-27.
function txProbe_(season, a, b, hist) {
  const base = hist ? `https://${ESPN_HOSTS[0]}/apis/v3/games/fhl/leagueHistory/${CONFIG.ESPN_LEAGUE_ID}?seasonId=${season}&view=mTransactions2&view=mSettings&scoringPeriodId=`
                    : `https://${ESPN_HOSTS[0]}/apis/v3/games/fhl/seasons/${season}/segments/0/leagues/${CONFIG.ESPN_LEAGUE_ID}?view=mTransactions2&scoringPeriodId=`;
  const filt = JSON.stringify({ transactions: { filterType: { value: ['FREEAGENT', 'WAIVER', 'WAIVER_ERROR', 'TRADE_ACCEPT', 'TRADE_UPHOLD', 'TRADE_PROPOSAL', 'ROSTER'] } } });
  const reqs = [];
  for (let d = a; d <= b; d++) { const o = espnOptions_(true); o.headers = Object.assign({}, o.headers, { 'x-fantasy-filter': filt }); reqs.push(Object.assign({ url: base + d }, o)); }
  const codes = {}, all = {};
  UrlFetchApp.fetchAll(reqs).forEach(r => {
    const c = r.getResponseCode(); codes[c] = (codes[c] || 0) + 1; if (c !== 200) return;
    let j; try { j = JSON.parse(r.getContentText()); } catch (e) { return; }
    if (Array.isArray(j)) { codes.hist_rows = (codes.hist_rows || 0) + j.length; j = j[0] || {}; if (j.settings) codes.league = j.settings.name; }
    (j.transactions || []).forEach(t => { if (!all[t.id]) all[t.id] = t; });
  });
  const tx = Object.keys(all).map(id => { const t = all[id]; return { id: id, type: t.type, status: t.status, team: t.teamId, sp: t.scoringPeriodId,
    proc: t.processDate || null, prop: t.proposedDate || null, rel: t.relatedTransactionId || null,
    items: (t.items || []).map(i => [i.type, i.playerId, i.fromTeamId, i.toTeamId]) }; });
  return { season: season, from: a, to: b, http: codes, n: tx.length, tx: tx };
}
function espnTransactions_() {
  const out = [], seen = {}, nk = n => norm_(n);
  const itemKey = i => i.kind + '|' + nk(i.name) + '|' + i.from + '|' + i.to;
  const push = t => {
    const fresh = t.items.filter(i => !seen[itemKey(i)]);
    if (!fresh.length) return;
    t.items.forEach(i => { seen[itemKey(i)] = true; });
    out.push(t);
  };
  try { espnTxApi_().forEach(push); } catch (e) { TX_SEEN['ESPN : erreur ' + e.message] = 1; }
  try { newsTrackerTx_().forEach(push); } catch (e) { TX_SEEN['News Tracker : erreur ' + e.message] = 1; }
  return out.sort((a, b) => (a.date < b.date ? 1 : -1));
}
function espnTxApi_() {
  if (!ESPN_DATA || !CONFIG.ESPN_LEAGUE_ID) return [];
  // un ajout fait après le début des matchs (ou une réclamation au ballotage) compte pour le jour SUIVANT : on lit aussi 2 jours d'avance
  const st = ESPN_DATA.status || {}, cur = Math.max(ESPN_DATA.scoringPeriodId || 0, st.latestScoringPeriod || 0, st.currentScoringPeriod || 0) || null;
  if (!cur) return [];
  const names = espnNames_(), team = id => ESPN_SHEET_OF[id] || ('Équipe ' + id);
  const base = `https://${ESPN_HOSTS[0]}/apis/v3/games/fhl/seasons/${CONFIG.ESPN_SEASON}/segments/0/leagues/${CONFIG.ESPN_LEAGUE_ID}?view=mTransactions2&scoringPeriodId=`;
  const filt = JSON.stringify({ transactions: { filterType: { value: ['FREEAGENT', 'WAIVER', 'WAIVER_ERROR', 'TRADE_ACCEPT', 'TRADE_UPHOLD', 'TRADE_PROPOSAL', 'ROSTER'] } } });
  const opt = () => { const o = espnOptions_(true); o.headers = Object.assign({}, o.headers, { 'x-fantasy-filter': filt }); return o; };
  const reqs = [];
  for (let d = cur + 2; d > Math.max(0, cur - LG.TX_DAYS); d--) reqs.push(Object.assign({ url: base + d }, opt()));
  const all = {};
  UrlFetchApp.fetchAll(reqs).forEach(r => {
    if (r.getResponseCode() !== 200) return;
    let j; try { j = JSON.parse(r.getContentText()); } catch (e) { return; }
    (j.transactions || []).forEach(t => { if (!all[t.id]) all[t.id] = t; });
  });
  // joueurs absents des alignements actuels (retirés depuis) : on demande leur nom à ESPN, une fois pour toutes
  const miss = {};
  Object.keys(all).forEach(id => (all[id].items || []).forEach(i => { if (i.playerId > 0 && !names[i.playerId]) miss[i.playerId] = 1; }));
  const missIds = Object.keys(miss).map(Number).slice(0, 200);
  if (missIds.length) {
    try {
      const r = UrlFetchApp.fetch(`https://${ESPN_HOSTS[0]}/apis/v3/games/fhl/seasons/${CONFIG.ESPN_SEASON}/players?view=players_wl`,
        { muteHttpExceptions: true, headers: { 'x-fantasy-filter': JSON.stringify({ filterIds: { value: missIds } }) } });
      if (r.getResponseCode() === 200) {
        [].concat(JSON.parse(r.getContentText()) || []).forEach(x => { const q = x.player || x; if (q && q.id && q.fullName) names[q.id] = q.fullName; });
        try { PropertiesService.getDocumentProperties().setProperty(LG.NAMES_PROP, JSON.stringify(names)); } catch (e) { /* rien */ }
      }
    } catch (e) { TX_SEEN['ESPN noms : ' + e.message] = 1; }
  }
  const ids = Object.keys(all), out = [];
  ids.forEach(id => { const t = all[id], k = String(t.type || '') + ' ' + String(t.status || ''); TX_SEEN[k] = (TX_SEEN[k] || 0) + 1; });
  const mapItems = list => (list || []).filter(i => i.type === 'TRADE' || i.type === 'ADD' || i.type === 'DROP')
    .map(i => ({ name: names[i.playerId] || ('Joueur #' + i.playerId), kind: i.type, from: i.fromTeamId > 0 ? team(i.fromTeamId) : '', to: i.toTeamId > 0 ? team(i.toTeamId) : '' }));
  const used = {};
  ids.forEach(id => {
    const t = all[id], type = String(t.type || ''), status = String(t.status || '');
    if (status !== 'EXECUTED' || /DECLINE|VETO|ERROR/.test(type)) return;
    if (!/TRADE_ACCEPT|TRADE_UPHOLD|TRADE_PROPOSAL|FREEAGENT|WAIVER|ROSTER/.test(type)) return;
    let items = mapItems(t.items), src = t;
    if (/TRADE/.test(type) && !items.some(i => i.kind === 'TRADE')) {
      // les joueurs sont dans la proposition liée (dans un sens ou dans l'autre)
      const rel = all[t.relatedTransactionId] || ids.map(x => all[x]).find(x => x.relatedTransactionId === t.id && (x.items || []).length);
      if (rel) { items = mapItems(rel.items); src = rel; }
    }
    if (!items.length) return;
    const sig = items.map(i => i.kind + i.name + i.from + i.to).sort().join('|');
    if (used[sig]) return; used[sig] = true;
    const isTrade = /TRADE/.test(type) || items.some(i => i.kind === 'TRADE');
    if (isTrade) TX_SEEN['→ échanges trouvés'] = (TX_SEEN['→ échanges trouvés'] || 0) + 1;
    out.push({ id: String(t.id), date: Utilities.formatDate(new Date(t.processDate || src.processDate || t.proposedDate || Date.now()), 'America/Toronto', 'yyyy-MM-dd HH:mm'),
               trade: isTrade, team: isTrade ? '' : (t.teamId > 0 ? team(t.teamId) : ''), items: items });
  });
  return out;
}
// Lignes « Transactions récentes » du News Tracker (A:D) : Date, Type, Équipe(s), Détail
function newsTrackerTx_() {
  const sh = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(CONFIG.NEWS_SHEET);
  if (!sh || sh.getLastRow() < 5) return [];
  const since = ymd_(new Date(Date.now() - LG.TX_DAYS * 86400000)), out = [];
  const list = s => String(s || '').split(',').map(x => x.trim()).filter(Boolean);
  sh.getRange(5, 1, Math.min(CONFIG.NEWS_MAX_LOG || 200, sh.getLastRow() - 4), 4).getValues().forEach((r, n) => {
    if (!r[0]) return;
    const date = r[0] && typeof r[0].getTime === 'function' ? Utilities.formatDate(r[0], 'America/Toronto', 'yyyy-MM-dd HH:mm') : String(r[0]);
    if (date.slice(0, 10) < since) return;
    const type = String(r[1]), tm = String(r[2]), det = String(r[3]), items = [];
    let m;
    if (/Échange/.test(type) && (m = det.match(/^(.*) reçoit (.*) · (.*) reçoit (.*)$/))) {
      const a = m[1].trim(), b = m[3].trim();
      list(m[2]).forEach(x => items.push({ name: x, kind: 'TRADE', from: b, to: a }));
      list(m[4]).forEach(x => items.push({ name: x, kind: 'TRADE', from: a, to: b }));
    } else if (/Réclamation/.test(type) && (m = det.match(/réclame (.*) \(libéré par (.*)\)$/))) {
      items.push({ name: m[1].trim(), kind: 'ADD', from: '', to: tm }, { name: m[1].trim(), kind: 'DROP', from: m[2].trim(), to: '' });
    } else if ((m = det.match(/^drop (.*) pour ajouter (.*)$/))) {
      list(m[1]).forEach(x => items.push({ name: x, kind: 'DROP', from: tm, to: '' }));
      list(m[2]).forEach(x => items.push({ name: x, kind: 'ADD', from: '', to: tm }));
    } else if ((m = det.match(/^ajoute (.*)$/))) list(m[1]).forEach(x => items.push({ name: x, kind: 'ADD', from: '', to: tm }));
    else if ((m = det.match(/^drop (.*)$/))) list(m[1]).forEach(x => items.push({ name: x, kind: 'DROP', from: tm, to: '' }));
    if (!items.length) return;
    const trade = items.some(i => i.kind === 'TRADE');
    TX_SEEN['News Tracker ' + (trade ? 'échanges' : 'mouvements')] = (TX_SEEN['News Tracker ' + (trade ? 'échanges' : 'mouvements')] || 0) + 1;
    out.push({ id: 'nt' + n, date: date, trade: trade, team: trade ? '' : tm, items: items });
  });
  return out;
}

// Corrections manuelles (« Mon info ») : { nom: { out: 'aaaa-mm-jj' (absent jusqu'au), start: 'aaaa-mm-jj' (partant confirmé), role: 'pp1' | 'top' | 'down', note, t } }
function getOverrides_() {
  try { return JSON.parse(PropertiesService.getDocumentProperties().getProperty(LG.OVR_PROP) || '{}'); } catch (e) { return {}; }
}
// Liste de surveillance (gardée sur le serveur : suit sur téléphone et ordi)
// Bilan de tes moves : chaque ajout, retrait ou échange de ton équipe est gardé (au-delà des 14 jours d'ESPN)
// avec la projection maison (FP/match) des joueurs AU MOMENT où l'app l'a vu passer — pour juger la décision plus tard.
function myMoves_(teamsOut, waivers) {
  const props = PropertiesService.getDocumentProperties();
  let list = []; try { list = JSON.parse(props.getProperty('MYMOVES2') || '[]'); } catch (e) { list = []; }
  // 2 sources : l'API ESPN (exacte : heure réelle, moves intermédiaires) et le News Tracker du classeur (approximatif :
  // heure de la synchro, plusieurs moves fusionnés). Quand ESPN répond, on ignore le News Tracker sur la période qu'ESPN couvre.
  const espnTx = (TX_CACHE || []).filter(t => !/^nt/.test(t.id));
  const espnFrom = espnTx.length ? espnTx.map(t => t.date).reduce((a, b) => (a < b ? a : b)) : null;
  if (espnFrom) list = list.filter(m => m.s !== 'nt' || m.d < espnFrom);
  list = list.filter(m => !/Joueur #/.test(m.k));            // nom inconnu à l'époque : on le reprend avec le bon nom
  const first = props.getProperty('MYMOVES_SINCE') || stamp_();
  if (!props.getProperty('MYMOVES_SINCE')) props.setProperty('MYMOVES_SINCE', first);
  const idx = {}; teamsOut.forEach(t => t.players.forEach(p => { idx[p.name] = p; })); waivers.forEach(p => { if (!idx[p.name]) idx[p.name] = p; });
  const have = {}; list.forEach(m => { have[m.k] = true; });
  const r2 = x => Math.round((+x || 0) * 100) / 100;
  const pl = n => { const p = idx[n]; return p ? { n: n, id: p.id || null, g: p.grp, m: r2(p.model) } : { n: n, id: null, g: null, m: null }; };
  let added = 0;
  (TX_CACHE || []).forEach(t => {
    if (espnFrom && /^nt/.test(t.id) && t.date >= espnFrom) return;
    const mine = t.items.filter(i => i.to === APP.MY_TEAM || i.from === APP.MY_TEAM);
    if (!mine.length) return;
    const ins = mine.filter(i => i.to === APP.MY_TEAM).map(i => i.name), outs = mine.filter(i => i.from === APP.MY_TEAM).map(i => i.name);
    // ESPN montre parfois un échange comme des retraits + ajouts au même moment : on ignore un move dont les ajoutés
    // sont les joueurs reçus dans un échange du même jour (déjà compté comme échange)
    const k = t.date + '|' + ins.slice().sort().join(',') + '|' + outs.slice().sort().join(',');
    if (have[k]) return;
    have[k] = true; added++;
    list.push({ k: k, s: /^nt/.test(t.id) ? 'nt' : 'espn', d: t.date, tr: !!t.trade, late: t.date < first, i: ins.map(pl), o: outs.map(pl) });
  });
  list.sort((a, b) => (a.d < b.d ? 1 : -1));
  list = list.slice(0, 45);
  if (added || espnFrom) { try { props.setProperty('MYMOVES2', JSON.stringify(list)); } catch (e) { WARN.push('Bilan de tes moves : trop gros pour être gardé'); } }
  return list;
}
// Recrues de la saison (définition LNH : filtre isRookie des stats officielles), gardées 12 h — onglet Prédictions
// % d'arrêts attendu de la ligue pour le reste de la saison (gardé 12 h)
let LSV = null;
function leagueSv_() {
  if (LSV && !WARM_) return LSV;
  const cache = CacheService.getScriptCache(), hit = WARM_ ? null : cache.get('LSV');
  if (hit) { try { LSV = JSON.parse(hit); return LSV; } catch (e) { /* on refait */ } }
  try {
    const cur = String(CONFIG.SEASON), prev = String(+cur.slice(0, 4) - 1) + String(+cur.slice(4) - 1);
    const url = sid => ({ data: nhlStatsAll_('goalie/summary', { season: sid }) });
    const tot = j => { let sv = 0, sa = 0; ((j && j.data) || []).forEach(x => { sv += x.saves || 0; sa += x.shotsAgainst || 0; }); return { p: sa ? sv / sa : null, sa: sa }; };
    const [c, pv] = [url(cur), url(prev)].map(tot);
    if (!pv.p) return null;
    const w = c.p ? c.sa / (c.sa + 10000) : 0, target = w * (c.p || 0) + (1 - w) * (pv.p - 0.0025);
    LSV = { target: Math.round(target * 10000) / 10000, cur: c.p, prev: pv.p, w: Math.round(w * 100) / 100 };
    cache.put('LSV', JSON.stringify(LSV), 43200);
    return LSV;
  } catch (e) { return null; }
}
// Modèle de match (labo, 10 saisons, hors échantillon) : % de victoire (force de la saison passée, gardiens partants, 2e soir)
// et FP d'un gardien partant (par le match : victoire, tirs attendus, buts attendus). Gardé 6 h.
//   sv : nom normalisé → % d'arrêts ramené (3 saisons passées, poids 1 ; 0,6 ; 0,35, + cette saison ; K = 3000 tirs vers la ligue − 0,006)
//   t  : abréviation → [buts pour/match saison passée, buts contre/match saison passée, tirs pour, tirs contre, matchs cette saison]
function gameModel_() {
  const cache = CacheService.getScriptCache(), hit = WARM_ ? null : cache.get('GMODEL2');
  if (hit) { try { return JSON.parse(hit); } catch (e) { /* on refait */ } }
  const cur = +String(CONFIG.SEASON).slice(0, 4), sid = y => `${y}${y + 1}`;
  const B = 'https://api.nhle.com/stats/rest/en';
  const gUrl = (y, st) => nhlStatsUrl_('goalie/summary', { season: sid(y), start: st });
  const tUrl = y => nhlStatsUrl_('team/summary', { season: sid(y) });
  const urls = [], W = [[cur, 1], [cur - 1, 1], [cur - 2, 0.6], [cur - 3, 0.35]];
  W.forEach(([y]) => [0, 100, 200].forEach(st => urls.push(gUrl(y, st))));
  urls.push(tUrl(cur), tUrl(cur - 1), `${B}/team`);
  const R = fetchJsonAll_(urls);
  const sv = {}, sh = {}, LF = [[0, 0], [0, 0]]; let lsv = 0, lsa = 0;   // LF : FP des gardiens et départs (cette saison, saison passée)
  W.forEach(([y, w], i) => [0, 1, 2].forEach(k => ((R[3 * i + k] || {}).data || []).forEach(x => {
    const n = norm_(x.goalieFullName || ''); if (!n) return;
    sv[n] = (sv[n] || 0) + w * (x.saves || 0); sh[n] = (sh[n] || 0) + w * (x.shotsAgainst || 0);
    if (i === 1) { lsv += x.saves || 0; lsa += x.shotsAgainst || 0; }
    if (i <= 1) { LF[i][0] += 3 * (x.wins || 0) - (x.goalsAgainst || 0) + 0.2 * (x.saves || 0) + 3 * (x.shutouts || 0) + (x.otLosses || 0); LF[i][1] += x.gamesStarted || 0; }
  })));
  const lg = lsa ? lsv / lsa : 0.9, out = { lgsv: Math.round((lg - 0.006) * 10000) / 10000, sv: {}, t: {} };
  // niveau de la ligue : FP par départ cette saison (ramené vers la saison passée avec 300 départs)
  const prevFp = LF[1][1] ? LF[1][0] / LF[1][1] : 3.8;
  out.lfp = Math.round((LF[0][0] + 300 * prevFp) / (LF[0][1] + 300) * 1000) / 1000;
  Object.keys(sv).forEach(n => { out.sv[n] = Math.round((sv[n] + 3000 * (lg - 0.006)) / (sh[n] + 3000) * 10000) / 10000; });
  const tri = {}; ((R[R.length - 1] || {}).data || []).forEach(t => { tri[t.id] = t.triCode; });
  const ly = {}; ((R[R.length - 2] || {}).data || []).forEach(t => { ly[t.teamId] = [t.goalsForPerGame, t.goalsAgainstPerGame]; });
  ((R[R.length - 3] || {}).data || []).forEach(t => {
    const ab = tri[t.teamId]; if (!ab) return;
    const l = ly[t.teamId] || [null, null];
    out.t[ab] = [l[0] != null ? Math.round(l[0] * 1000) / 1000 : null, l[1] != null ? Math.round(l[1] * 1000) / 1000 : null,
                 Math.round((t.shotsForPerGame || 0) * 100) / 100, Math.round((t.shotsAgainstPerGame || 0) * 100) / 100, t.gamesPlayed || 0];
  });
  try { cache.put('GMODEL2', JSON.stringify(out), 21600); } catch (e) {}
  return out;
}
function espnOwnership_() {
  const cache = CacheService.getScriptCache(), hit = WARM_ ? null : cache.get('OWN3');
  if (hit) { try { return JSON.parse(hit); } catch (e) { /* on refait */ } }
  const filt = JSON.stringify({ players: { filterStatus: { value: ['FREEAGENT', 'WAIVERS'] }, limit: 400, sortPercOwned: { sortPriority: 1, sortAsc: false } } });
  const r = UrlFetchApp.fetch(`https://${ESPN_HOSTS[0]}/apis/v3/games/fhl/seasons/${CONFIG.ESPN_SEASON}/segments/0/leagues/${CONFIG.ESPN_LEAGUE_ID}?view=kona_player_info`,
    { muteHttpExceptions: true, headers: { 'x-fantasy-filter': filt } });
  if (r.getResponseCode() !== 200) throw new Error('code ' + r.getResponseCode());
  const out = {};
  (JSON.parse(r.getContentText()).players || []).forEach(x => { const p = x.player || {}, o = p.ownership || {};
    if (p.fullName) out[norm_(p.fullName)] = { o: Math.round((o.percentOwned || 0) * 10) / 10, c: Math.round((o.percentChange || 0) * 100) / 100,
      // au ballotage (retiré récemment) : réclamation traitée seulement à cette date (ex. le lendemain 8 h), pas d'ajout immédiat
      w: x.status === 'WAIVERS' && x.waiverProcessDate ? ymd_(new Date(x.waiverProcessDate)) : null }; });
  try { cache.put('OWN3', JSON.stringify(out), 3 * 3600); } catch (e) { /* rien */ }
  return out;
}
// ---------------- Biais des marqueurs par aréna (idée 5) ----------------
// Les mises en échec et tirs bloqués sont comptés par l'équipe locale : certains arénas en comptent beaucoup plus.
// Labo, 13 saisons : facteur d'aréna stable (1re moitié → 2e moitié : corrélation 0,81 pour les mises en échec, 0,72 pour
// les tirs bloqués), et il améliore la prédiction de chaque match 13 saisons sur 13. Modèle : stat d'une équipe dans un match
// = moyenne × force de l'équipe × facteur de l'aréna (10 itérations), sur la saison passée + la saison en cours (comptée double).
function arenaFactors_() {
  const cache = CacheService.getScriptCache(), hit = WARM_ ? null : cache.get('ARENA2');
  if (hit) { try { return JSON.parse(hit); } catch (e) { /* on refait */ } }
  const seasons = [String(CONFIG.SEASON), pjPrev_(String(CONFIG.SEASON), 1)];
  const res = seasons.map(s => ({ data: nhlStatsAll_('team/realtime', { season: s, game: true, gameType: 2, sort: ['gameId', 'teamId'] }) })), rows = [];
  res.forEach((j, si) => {
    const L = (j && j.data) || [], byG = {};
    L.forEach(x => { (byG[x.gameId] = byG[x.gameId] || []).push(x); });
    Object.keys(byG).forEach(g => { const P = byG[g]; if (P.length !== 2) return;
      P.forEach((x, i) => { const o = P[1 - i], me = o.opponentTeamAbbrev, arena = x.homeRoad === 'H' ? me : x.opponentTeamAbbrev;
        rows.push({ t: me, a: arena, w: si === 0 ? 2 : 1, hit: +x.hits || 0, blk: +x.blockedShots || 0, sog: +x.shots || 0 }); }); });
  });
  if (rows.length < 200) return null;
  const fit = k => {
    const W = rows.reduce((t, r) => t + r.w, 0), mu = rows.reduce((t, r) => t + r.w * r[k], 0) / W;
    let tm = {}, ar = {};
    for (let it = 0; it < 10; it++) {
      const a = {}, b = {};
      rows.forEach(r => { const x = a[r.t] || (a[r.t] = [0, 0]); x[0] += r.w * r[k] / (mu * (ar[r.a] || 1)); x[1] += r.w; });
      tm = {}; Object.keys(a).forEach(t => { tm[t] = a[t][0] / a[t][1]; });
      rows.forEach(r => { const x = b[r.a] || (b[r.a] = [0, 0]); x[0] += r.w * r[k] / (mu * (tm[r.t] || 1)); x[1] += r.w; });
      ar = {}; Object.keys(b).forEach(t => { ar[t] = b[t][0] / b[t][1]; });
    }
    return ar;
  };
  const H = fit('hit'), B = fit('blk'), G = fit('sog'), out = {};
  Object.keys(H).forEach(t => { out[t] = [Math.round(H[t] * 1000) / 1000, Math.round((B[t] || 1) * 1000) / 1000, Math.round((1 + 0.5 * ((G[t] || 1) - 1)) * 1000) / 1000]; });
  try { cache.put('ARENA2', JSON.stringify(out), 12 * 3600); } catch (e) { /* rien */ }
  return out;
}
// ---------------- Discipline de l'adversaire (essai du 3 nov., idée 3) ----------------
// Labo, 14 saisons : contre une équipe qui prend 10 % de pénalités de plus que la moyenne, une équipe obtient nettement plus
// d'avantages numériques (14 saisons sur 14) ; prédire les buts en AN avec ce facteur^0,5 fait mieux 10 saisons sur 14.
// Facteur = pénalités prises par match (saison en cours, ramenée vers la moyenne avec 20 matchs) ÷ moyenne de la ligue.
function penFactors_() {
  const cache = CacheService.getScriptCache(), hit = WARM_ ? null : cache.get('PEN1');
  if (hit) { try { return JSON.parse(hit); } catch (e) { /* on refait */ } }
  const L = nhlStatsAll_('team/penalties', { season: CONFIG.SEASON, gameType: 2 });
  const names = {}; Object.keys(DFO_SLUG).forEach(ab => { names[DFO_SLUG[ab]] = ab; });
  const rows = L.filter(x => x.gamesPlayed > 0).map(x => ({ ab: names[String(x.teamFullName || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9 ]/g, '').replace(/ +/g, '-')], gp: x.gamesPlayed, pen: x.penalties || 0 }));
  if (rows.length < 20) return null;
  const lg = rows.reduce((t, r) => t + r.pen, 0) / rows.reduce((t, r) => t + r.gp, 0), out = {};
  rows.forEach(r => { if (r.ab) out[r.ab] = Math.round((r.pen + 20 * lg) / (r.gp + 20) / lg * 1000) / 1000; });
  try { cache.put('PEN1', JSON.stringify(out), 12 * 3600); } catch (e) { /* rien */ }
  return out;
}
// ---------------- Projections « reste de la saison » de HashtagHockey (essai, 10 nov.) ----------------
// Une source d'analystes mise à jour EN COURS de saison (GAF date d'avant la saison). Pas d'historique pour valider au labo :
// on enregistre donc une photo par semaine (leur projection, la nôtre, GAF, MJ et FP réels du moment), puis on compare
// chaque photo à ce que les joueurs ont réellement produit DEPUIS. Rien n'entre dans le modèle tant que ce n'est pas jugé.
const HH_URL = 'https://hashtaghockey.com/fantasy-hockey-projections';
function hhParse_(html) {          // → { clé (nom normalisé|F,D,G) : [FP/match selon ton barème, MJ projetés] }
  const out = {}, rows = html.split('ContentPlaceHolder1_GridView1_Label2_').slice(1);
  rows.forEach(r => {
    const i = (r.match(/^(\d+)"/) || [])[1], nm = (r.match(/^\d+"[^>]*>([^<]+)</) || [])[1];
    const m = r.match(/<td>([A-Z,\/ ]{1,9})<\/td><td>([A-Z]{2,3})<\/td><td>(\d+)<\/td>/);
    if (i == null || !nm || !m) return;
    const v = k => { const x = r.match(new RegExp('GridView1_L' + k + '_' + i + '"[^>]*>([^<]*)<')); return x && x[1] !== '' ? +x[1] || 0 : 0; };
    const pos = m[1].trim(), grp = pos === 'G' ? 'G' : pos === 'D' ? 'D' : 'F';
    const fp = grp === 'G' ? 3 * v('HWIN') - v('GOALS_AGAINST') + 0.2 * v('SAVES') + 3 * v('SHUTOUT')
      : 3 * v('GOALS') + 2 * v('ASSISTS') + 0.5 * v('PP_POINTS') + 0.5 * v('SH_POINTS') + 0.2 * v('SHOTS_ON_GOAL') + 0.2 * v('HITS') + 0.4 * v('BLOCKS');
    if (fp > 0) out[norm_(nm.replace(/&#39;/g, "'").replace(/&amp;/g, '&')) + '|' + grp] = [Math.round(fp * 1000) / 1000, +m[3]];
  });
  return out;
}
function hhFetch_() {
  const UA = { 'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36' };
  const h = UrlFetchApp.fetch(HH_URL, { muteHttpExceptions: true, headers: UA }).getContentText();
  const dec = s => s.replace(/&#39;/g, "'").replace(/&quot;/g, '"').replace(/&amp;/g, '&'), form = {};
  let m; const reH = /<input type="hidden" name="(__[A-Z]+)" id="[^"]*" value="([^"]*)"/g;
  while ((m = reH.exec(h))) form[m[1]] = dec(m[2]);
  const reS = /<select name="([^"]+)"([\s\S]*?)<\/select>/g;
  while ((m = reS.exec(h))) { const v = m[2].match(/<option selected="selected" value="([^"]*)"/); if (v && m[2].slice(0, 200).indexOf('disabled="disabled"') < 0) form[dec(m[1])] = dec(v[1]); }
  const reC = /<input id="[^"]*" type="checkbox" name="([^"]+)"( checked="checked")?/g;
  while ((m = reC.exec(h))) if (m[2]) form[dec(m[1])] = 'on';
  const P = 'ctl00$ContentPlaceHolder1$';
  ['CBBLOCKS', 'CBSAVES', 'CBSH_POINTS'].forEach(k => { form[P + k] = 'on'; });
  form[P + 'DDSHOW'] = '900'; form.__EVENTTARGET = P + 'DDSHOW'; form.__EVENTARGUMENT = ''; form.__LASTFOCUS = '';
  if (!form.__VIEWSTATE) throw new Error('page HashtagHockey illisible');
  const r = UrlFetchApp.fetch(HH_URL, { method: 'post', payload: form, muteHttpExceptions: true, headers: UA });
  const out = hhParse_(r.getContentText());
  if (Object.keys(out).length < 300) throw new Error('HashtagHockey : ' + Object.keys(out).length + ' joueurs seulement');
  return out;
}
function hhStore_(write) {         // feuille cachée : une ligne par photo → [date, json en morceaux…]
  const sh = hiddenSheet_(SpreadsheetApp.getActiveSpreadsheet(), 'HH Photos');
  if (write) { const ch = [write.d]; const js = JSON.stringify(write.p); for (let i = 0; i < js.length; i += 40000) ch.push(js.slice(i, i + 40000));
    const rg = sh.getRange(sh.getLastRow() + 1, 1, 1, ch.length); rg.setNumberFormat('@'); rg.setValues([ch]); return; }
  if (!sh.getLastRow()) return [];
  const byD = {};     // Sheets peut convertir la date en objet Date ; une seule photo par date
  sh.getRange(1, 1, sh.getLastRow(), Math.max(2, sh.getLastColumn())).getValues().forEach(r => { try { const d = r[0] instanceof Date ? Utilities.formatDate(r[0], 'America/Toronto', 'yyyy-MM-dd') : String(r[0]).slice(0, 10);
    if (/^\d{4}-\d\d-\d\d$/.test(d) && !byD[d]) byD[d] = { d: d, p: JSON.parse(r.slice(1).join('')) }; } catch (e) { /* ligne illisible */ } });
  return Object.keys(byD).sort().map(d => byD[d]);
}
function hhLog_(json) {            // appelée à la fin de chaque actualisation
  const props = PropertiesService.getDocumentProperties(), D0 = JSON.parse(json), today = D0.fday;
  const players = []; (D0.teams || []).forEach(t => t.players.forEach(p => players.push([p, t.team]))); (D0.waivers || []).forEach(p => players.push([p, null]));
  const key = p => norm_(p.name) + '|' + (p.grp === 'G' ? 'G' : p.grp === 'D' ? 'D' : 'F');
  const snaps = hhStore_(), last = snaps.length ? snaps[snaps.length - 1].d : null;
  let cur = null;
  if (!last || (Date.parse(today) - Date.parse(last)) / 86400000 >= 7) {       // une photo par semaine
    const hh = hhFetch_(), p = {};
    players.forEach(([q]) => { const h = hh[key(q)]; if (!h || !(q.model > 0)) return;
      p[key(q)] = [h[0], Math.round(q.model * 1000) / 1000, q.gaf != null ? q.gaf : null, q.gp || 0, q.fpg != null ? Math.round(q.fpg * (q.gp || 0) * 10) / 10 : null]; });
    hhStore_({ d: today, p: p }); snaps.push({ d: today, p: p }); cur = p;
  } else cur = snaps[snaps.length - 1].p;
  // jugement : pour chaque photo assez vieille, erreur sur les FP/match réels DEPUIS la photo (4 matchs et plus)
  const now = {}; players.forEach(([q]) => { if (q.fpg != null && q.gp) now[key(q)] = [q.gp, q.fpg * q.gp, q.grp]; });
  const ev = snaps.map(s => { const e = { hh: 0, mod: 0, gaf: 0, mix: 0 }; let n = 0, ng = 0;
    Object.keys(s.p).forEach(k => { const a = s.p[k], b = now[k]; if (!b || a[4] == null || k.slice(-1) === 'G') return; const g = b[0] - a[3]; if (g < 4) return;
      const act = (b[1] - a[4]) / g; n++; e.hh += Math.abs(a[0] - act); e.mod += Math.abs(a[1] - act); e.mix += Math.abs((a[0] + a[1]) / 2 - act);
      if (a[2] != null) { ng++; e.gaf += Math.abs(a[2] - act); } });
    return n >= 50 ? { d: s.d, n: n, hh: e.hh / n, mod: e.mod / n, mix: e.mix / n, gaf: ng ? e.gaf / ng : null } : { d: s.d, n: n }; });
  // plus gros désaccords actuels (joueurs détenus et bons joueurs libres)
  const dis = []; players.forEach(([q, team]) => { const a = cur[key(q)]; if (!a || q.grp === 'G' || (q.gp || 0) < 8 || (!team && Math.max(q.model, a[0]) < 2.3)) return;
    dis.push({ n: q.name, t: team, g: q.grp, hh: a[0], m: Math.round(q.model * 100) / 100, f: q.fpg != null ? Math.round(q.fpg * 100) / 100 : null }); });
  dis.sort((x, y) => Math.abs(y.hh - y.m) - Math.abs(x.hh - x.m));
  const mine = dis.filter(x => x.t === D0.me);
  props.setProperty('HHSUM', JSON.stringify({ at: snaps[snaps.length - 1].d, n: Object.keys(cur).length, snaps: snaps.length, ev: ev.slice(-8), dis: dis.slice(0, 16), mine: mine }));
}
function getHH_() { try { return JSON.parse(PropertiesService.getDocumentProperties().getProperty('HHSUM') || 'null'); } catch (e) { return null; } }
// ---------------- « Qu'est-ce qui s'est passé ? » : le détail jour par jour d'une semaine de duels (ESPN) ----------------
// Pour chaque jour de la semaine : l'alignement de chaque équipe (case : 3 att., 4 déf., 5 gardien, 6 UTIL, 7 banc, 8 blessés)
// et les FP réels de chaque joueur ce jour-là (null = pas de match). Les jours terminés sont gardés dans une feuille cachée.
function getWeekRecap(per) {
  per = +per;
  const base = `https://${ESPN_HOSTS[0]}/apis/v3/games/fhl/seasons/${CONFIG.ESPN_SEASON}/segments/0/leagues/${CONFIG.ESPN_LEAGUE_ID}`;
  const j = JSON.parse(UrlFetchApp.fetch(base + '?view=mMatchupScore&view=mTeam', { muteHttpExceptions: true }).getContentText());
  const curSP = j.scoringPeriodId, teams = {};
  (j.teams || []).forEach(t => { teams[t.id] = t.name || ((t.location || '') + ' ' + (t.nickname || '')).trim(); });
  const games = [], sps = {};
  (j.schedule || []).filter(m => m.matchupPeriodId === per && m.home && m.away).forEach(m => {
    games.push({ a: m.home.teamId, b: m.away.teamId, pa: m.home.totalPoints || 0, pb: m.away.totalPoints || 0, w: m.winner || 'UNDECIDED' });
    [m.home, m.away].forEach(x => Object.keys(x.pointsByScoringPeriod || {}).forEach(k => { if (+k <= curSP) sps[+k] = 1; })); });
  const list = Object.keys(sps).map(Number).sort((a, b) => a - b);
  const sh = hiddenSheet_(SpreadsheetApp.getActiveSpreadsheet(), 'Recap jours'), have = {};
  if (sh.getLastRow()) sh.getRange(1, 1, sh.getLastRow(), 2).getValues().forEach(r => { if (r[0]) have[+r[0]] = r[1]; });
  const need = list.filter(sp => sp >= curSP || !have[sp]);
  for (let i = 0; i < need.length; i += 4) {
    const part = need.slice(i, i + 4);
    UrlFetchApp.fetchAll(part.map(sp => ({ url: base + '?view=mRoster&scoringPeriodId=' + sp, muteHttpExceptions: true }))).forEach((r, k) => {
      if (r.getResponseCode() !== 200) return;
      const sp = part[k], out = {};
      (JSON.parse(r.getContentText()).teams || []).forEach(t => {
        out[t.id] = ((t.roster || {}).entries || []).map(e => { const p = e.playerPoolEntry.player;
          const st = (p.stats || []).find(x => x.scoringPeriodId === sp && x.statSourceId === 0 && x.statSplitTypeId === 5);
          return [p.fullName, e.lineupSlotId, st ? Math.round(st.appliedTotal * 10) / 10 : null]; }); });
      const js = JSON.stringify(out);
      if (sp < curSP && !have[sp]) sh.appendRow([sp, js]);
      have[sp] = js;
    });
  }
  const today = ymd_(fantasyNow_());
  const days = list.filter(sp => have[sp]).map(sp => ({ sp: sp, d: ymd_(new Date(Date.parse(today + 'T12:00:00Z') - (curSP - sp) * 86400000)), t: JSON.parse(have[sp]) }));
  return JSON.stringify({ per: per, cur: (j.status || {}).currentMatchupPeriod, teams: teams, games: games, days: days, at: new Date().toISOString() });
}
// ---------------- Trios du jour (idée 3) : DailyFaceoff, page « line-combinations » de chaque équipe ----------------
// Pas de validation historique possible (DailyFaceoff ne garde pas l'historique) : information seulement, aucun effet sur le modèle.
// Rafraîchi au plus toutes les 3 h ; garde les changements (promotions / rétrogradations) des 7 derniers jours.
const DFO_SLUG = { ANA: 'anaheim-ducks', BOS: 'boston-bruins', BUF: 'buffalo-sabres', CGY: 'calgary-flames', CAR: 'carolina-hurricanes', CHI: 'chicago-blackhawks',
  COL: 'colorado-avalanche', CBJ: 'columbus-blue-jackets', DAL: 'dallas-stars', DET: 'detroit-red-wings', EDM: 'edmonton-oilers', FLA: 'florida-panthers',
  LAK: 'los-angeles-kings', MIN: 'minnesota-wild', MTL: 'montreal-canadiens', NSH: 'nashville-predators', NJD: 'new-jersey-devils', NYI: 'new-york-islanders',
  NYR: 'new-york-rangers', OTT: 'ottawa-senators', PHI: 'philadelphia-flyers', PIT: 'pittsburgh-penguins', SJS: 'san-jose-sharks', SEA: 'seattle-kraken',
  STL: 'st-louis-blues', TBL: 'tampa-bay-lightning', TOR: 'toronto-maple-leafs', UTA: 'utah-mammoth', VAN: 'vancouver-canucks', VGK: 'vegas-golden-knights',
  WSH: 'washington-capitals', WPG: 'winnipeg-jets' };
function dfoLines_() {
  const ss = SpreadsheetApp.getActiveSpreadsheet(), sh = hiddenSheet_(ss, 'DFO Trios');
  let st = { at: 0, cur: {}, log: [] };
  try { const v = sh.getRange(1, 1, Math.max(1, sh.getLastRow()), 1).getValues().map(r => r[0]).join(''); if (v) st = JSON.parse(v); } catch (e) { /* vide */ }
  if (!WARM_ && Date.now() - (st.at || 0) < 3 * 3600 * 1000) return st;
  const UA = { 'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36', 'Accept': 'text/html' };
  const T = Object.keys(DFO_SLUG), today = Utilities.formatDate(new Date(), CONFIG.TZ || 'America/Toronto', 'yyyy-MM-dd');
  const rank = g => g ? (g[0] === 'f' ? +g[1] : g[0] === 'd' ? +g[1] : 9) : 9;
  for (let b = 0; b < T.length; b += 8) {
    const part = T.slice(b, b + 8);
    const res = UrlFetchApp.fetchAll(part.map(t => ({ url: 'https://www.dailyfaceoff.com/teams/' + DFO_SLUG[t] + '/line-combinations', muteHttpExceptions: true, followRedirects: true, headers: UA })));
    res.forEach((r, i) => {
      const t = part[i]; if (r.getResponseCode() !== 200) return;
      const m = r.getContentText().match(/<script id="__NEXT_DATA__"[^>]*>([\s\S]*?)<\/script>/); if (!m) return;
      let c; try { c = JSON.parse(m[1]).props.pageProps.combinations; } catch (e) { return; }
      if (!c || !c.players) return;
      const p = {};
      c.players.forEach(x => { const k = norm_(x.name); if (!k) return; p[k] = p[k] || ['', '', x.name];
        if (x.categoryIdentifier === 'ev' && /^[fd]\d$/.test(x.groupIdentifier)) p[k][0] = x.groupIdentifier;
        if (x.categoryIdentifier === 'pp') p[k][1] = x.groupIdentifier; });
      const old = st.cur[t];
      if (old && old.u !== c.updatedAt) Object.keys(p).forEach(k => {
        const o = old.p[k], n = p[k]; if (!o) { if (n[0]) st.log.push({ d: today, t: t, n: n[2], k: k, a: '', b: n[0], pa: '', pb: n[1] }); return; }
        const evUp = n[0] && o[0] && n[0][0] === o[0][0] && rank(n[0]) !== rank(o[0]), ppCh = (n[1] || '') !== (o[1] || '');
        if (evUp || ppCh) st.log.push({ d: today, t: t, n: n[2], k: k, a: o[0], b: n[0], pa: o[1] || '', pb: n[1] || '' });
      });
      st.cur[t] = { u: c.updatedAt, s: c.sourceName || '', p: p };
    });
  }
  const lim = Utilities.formatDate(new Date(Date.now() - 7 * 86400000), CONFIG.TZ || 'America/Toronto', 'yyyy-MM-dd');
  st.log = st.log.filter(x => x.d >= lim).slice(-150); st.at = Date.now();
  const json = JSON.stringify(st), ch = [];
  for (let i = 0; i < json.length; i += 40000) ch.push([json.slice(i, i + 40000)]);
  sh.clearContents(); sh.getRange(1, 1, ch.length, 1).setValues(ch);
  return st;
}
function dfoForApp_(st) {      // version compacte pour l'app : nom normalisé → [trio, AN, équipe] + changements récents
  const out = {}; Object.keys(st.cur || {}).forEach(t => { const T = st.cur[t]; Object.keys(T.p).forEach(k => { out[k] = [T.p[k][0], T.p[k][1], t]; }); });
  return { p: out, log: st.log || [], src: Object.keys(st.cur || {}).reduce((o, t) => { o[t] = [st.cur[t].u, st.cur[t].s]; return o; }, {}) };
}
// ---------------- Calibration des chances de victoire (idée 9) ----------------
// L'app note, une fois par semaine et par duel, la probabilité calculée (et la part de la semaine déjà jouée) ; le serveur
// ajoute le résultat ESPN quand le duel est terminé. Avec le temps : « quand l'app dit 70 %, gagne-t-on 7 fois sur 10 ? »
function getCal_() { try { return JSON.parse(PropertiesService.getDocumentProperties().getProperty('CAL2') || '[]'); } catch (e) { return []; } }
function saveCal(list) {           // appelée par l'app : ajoute les entrées absentes (période + équipe)
  const cur = getCal_(), have = {};
  cur.forEach(x => { have[x.per + '|' + x.team] = true; });
  (Array.isArray(list) ? list : []).forEach(x => { if (x && x.per && x.team && !have[x.per + '|' + x.team]) { cur.push(x); have[x.per + '|' + x.team] = true; } });
  const keep = cur.slice(-400);
  PropertiesService.getDocumentProperties().setProperty('CAL2', JSON.stringify(keep));
  return JSON.stringify(keep);
}
// Prédiction du lundi (demande d'Ulysse) : à la première actualisation de chaque semaine de duels (normalement le lundi,
// avant les matchs), le serveur calcule les chances des 6 duels avec EXACTEMENT le code de l'app (Interface.html, évalué
// ici avec des bouchons à la place du navigateur) et les note dans le journal de calibration. Dimanche soir, le résultat ESPN
// s'ajoute tout seul (calResolve_) : on peut juger la prédiction du lundi contre le pointage final.
function calServerLog_(json, dry) {
  const fd = ymd_(fantasyNow_()), props = PropertiesService.getDocumentProperties();
  // chaque jour, une fois (1re mise à jour de la journée fantasy, normalement avant les matchs) : feuille « APP Cal jour »,
  // pour juger les chances soir par soir (le backtest de 9 semaines : réglage actuel déjà le meilleur, Brier 0,160)
  if (!dry && props.getProperty('CAL_JOUR') !== fd) {
    try { if (calDaily_(json, fd)) props.setProperty('CAL_JOUR', fd); } catch (e) { console.log('Calibration quotidienne : ' + e.message); }
  }
  if (!dry && (new Date(fd + 'T12:00:00Z').getUTCDay() !== 1 || props.getProperty('CAL_LUNDI') === fd)) return;   // lundi seulement, une fois
  const D0 = JSON.parse(json), per = D0.espn && D0.espn.cur;
  if (!per || !D0.teams || !D0.teams.length) return;
  const cal = getCal_();
  if (!dry && cal.some(x => x.per === per && x.src === 'lundi')) return;
  const wk = (D0.weeks || []).find(w => D0.fday >= w.s && D0.fday <= w.e);
  const frac = wk ? Math.max(0, Math.round((Date.parse(D0.fday) - Date.parse(wk.s)) / 86400000 / 7 * 100) / 100) : null;
  if (!dry && (frac == null || frac > 0.15)) return;             // seulement le premier jour de la semaine
  const add = calOdds_(D0, per, frac, 'lundi');
  if (dry) return add;
  if (!add.length) return;
  // la prédiction du lundi remplace une entrée notée plus tard dans la semaine pour le même duel
  const keep = cal.filter(x => !(x.per === per && add.some(a => a.team === x.team)));
  props.setProperty('CAL2', JSON.stringify(keep.concat(add).slice(-400)));
  props.setProperty('CAL_LUNDI', fd);
}
// le <script> de Interface.html qui DÉFINIT duelOdds (le script principal), quel que soit l'ordre des blocs en fin de page
// (cartes de joueurs, journal, cartes d'équipes…). Avant 9d10af5, calOdds_ prenait le dernier <script> → « duelOdds is not defined ».
// Introuvable → erreur claire (plutôt qu'évaluer un autre bloc en silence).
function scriptPrincipal_(html) {
  const re = /<script\b[^>]*>([\s\S]*?)<\/script>/gi, def = /(^|[\n;}])\s*(?:function\s+duelOdds\s*\(|(?:const|let|var)\s+duelOdds\s*=)/;
  let m;
  while ((m = re.exec(html))) if (def.test(m[1])) return m[1];
  throw new Error('calOdds_ : aucun <script> de Interface.html ne définit duelOdds');
}
// chances de chaque duel avec EXACTEMENT le code de l'app (Interface.html évalué ici avec des bouchons)
function calOdds_(D0, per, frac, kind) {
  const html = HtmlService.createHtmlOutputFromFile('Interface').getContent();
  const src = scriptPrincipal_(html);
  const stub = () => { const f = function () { return P; }; const P = new Proxy(f, { get: (t, k) => k === Symbol.toPrimitive ? () => '' : k === 'then' ? undefined : P, set: () => true, apply: () => P, construct: () => P }); return P; };
  const S = stub(), noop = () => 0;
  const mk = new Function('document', 'window', 'google', 'localStorage', 'navigator', 'location', 'setTimeout', 'setInterval', 'clearInterval', 'clearTimeout', 'MutationObserver', 'requestAnimationFrame', 'alert',
    src + '\n;return { setD: x => { D = x; try { applyOvr(); } catch (e) {} }, odds: t => duelOdds(t) };');
  const api = mk(S, S, S, S, S, S, noop, noop, noop, noop, function () { return S; }, noop, noop);
  api.setD(D0);
  const r1 = x => Math.round(x * 10) / 10, add = [];
  D0.teams.forEach(t => { const o = api.odds(t); if (!o) return;
    add.push({ per: per, team: t.team, espn: (D0.names || {})[t.team] || t.team, opp: o.oppName, p: Math.round(o.p * 1000) / 1000, me: r1(o.me), op: r1(o.opp),
               lo: r1(o.lo), hi: r1(o.hi), olo: r1(o.olo), ohi: r1(o.ohi), frac: frac, at: D0.fday, src: kind,
               live: t.record && t.record.live != null ? r1(t.record.live) : null, oppLive: t.record && t.record.oppLive != null ? r1(t.record.oppLive) : null }); });
  return add;
}
function calDaily_(json, fd) {
  const D0 = JSON.parse(json), per = D0.espn && D0.espn.cur; if (!per || !D0.teams || !D0.teams.length) return;
  const wk = (D0.weeks || []).find(w => D0.fday >= w.s && D0.fday <= w.e);
  const frac = wk ? Math.max(0, Math.round((Date.parse(D0.fday) - Date.parse(wk.s)) / 86400000 / 7 * 100) / 100) : null;
  const add = calOdds_(D0, per, frac, 'jour'); if (!add.length) return false;
  const ss = SpreadsheetApp.getActiveSpreadsheet(); let sh = ss.getSheetByName('APP Cal jour');
  if (!sh) { sh = ss.insertSheet('APP Cal jour'); try { sh.hideSheet(); } catch (e) {} }
  if (sh.getLastRow() === 0) sh.getRange(1, 1, 1, 11).setValues([['jour', 'période', 'part de la semaine', 'équipe', 'adversaire', 'chances', 'projeté', 'projeté adv.', 'actuel', 'actuel adv.', 'noté le']]);
  const now = Utilities.formatDate(new Date(), 'America/Toronto', 'yyyy-MM-dd HH:mm');
  sh.getRange(sh.getLastRow() + 1, 1, add.length, 11).setValues(add.map(x => [fd, per, x.frac, x.team, x.opp, x.p, x.me, x.op, x.live, x.oppLive, now]));
  return true;
}
function calResolve_() {           // résultats ESPN des duels terminés
  const cal = getCal_(); if (!cal.length || !CONFIG.ESPN_LEAGUE_ID) return cal;
  if (!cal.some(x => x.win == null)) return cal;
  // ESPN a parfois des pannes réseau passagères (« Address unavailable ») : on essaie les deux adresses, deux fois ;
  // en cas d'échec, rien de grave — les résultats seront ajoutés au prochain rafraîchissement
  let r = null;
  for (let k = 0; k < 4 && !r; k++) {
    try {
      const x = UrlFetchApp.fetch(`https://${ESPN_HOSTS[k % ESPN_HOSTS.length]}/apis/v3/games/fhl/seasons/${CONFIG.ESPN_SEASON}/segments/0/leagues/${CONFIG.ESPN_LEAGUE_ID}?view=mMatchupScore&view=mTeam`, espnOptions_(true));
      if (x.getResponseCode() === 200) r = x;
    } catch (e) { if (k < 3) Utilities.sleep(400); }
  }
  if (!r) return cal;
  const j = JSON.parse(r.getContentText()), name = {};
  (j.teams || []).forEach(t => { name[t.id] = t.name || ((t.location || '') + ' ' + (t.nickname || '')).trim(); });
  const res = {};
  (j.schedule || []).forEach(m => { if (!m.winner || m.winner === 'UNDECIDED' || !m.home || !m.away) return;
    const h = name[m.home.teamId], a = name[m.away.teamId];
    res[m.matchupPeriodId + '|' + h] = { win: m.winner === 'HOME' ? 1 : m.winner === 'AWAY' ? 0 : 0.5, pf: m.home.totalPoints, pa: m.away.totalPoints };
    res[m.matchupPeriodId + '|' + a] = { win: m.winner === 'AWAY' ? 1 : m.winner === 'HOME' ? 0 : 0.5, pf: m.away.totalPoints, pa: m.home.totalPoints }; });
  let ch = false;
  cal.forEach(x => { const z = res[x.per + '|' + (x.espn || x.team)] || res[x.per + '|' + x.team]; if (x.win == null && z) { Object.assign(x, z); ch = true; } });
  if (ch) PropertiesService.getDocumentProperties().setProperty('CAL2', JSON.stringify(cal));
  return cal;
}
// Journal des cotes (idée 5) : lignes de paris notées par Ulysse, avec la probabilité du modèle au moment de l'entrée
function getOdds_() { try { return JSON.parse(PropertiesService.getDocumentProperties().getProperty('ODDS') || '[]'); } catch (e) { return []; } }
function saveOdds(list) {          // appelée par l'app
  const clean = (Array.isArray(list) ? list : []).slice(-150);
  PropertiesService.getDocumentProperties().setProperty('ODDS', JSON.stringify(clean));
  return JSON.stringify(clean);
}
function rookies_() {
  const cache = CacheService.getScriptCache(), hit = WARM_ ? null : cache.get('ROOKIES');
  if (hit) { try { return JSON.parse(hit); } catch (e) { /* on refait */ } }
  try {
    const ids = [];
    ['skater', 'goalie'].forEach(k => nhlStatsAll_(k + '/summary', { season: CONFIG.SEASON, extra: ['isRookie="1"'] }).forEach(r => { if (r.playerId) ids.push(r.playerId); }));
    if (ids.length) cache.put('ROOKIES', JSON.stringify(ids), 43200);
    return ids;
  } catch (e) { WARN.push('Recrues : ' + e.message); return []; }
}
// Intouchables par équipe (les joueurs qu'un gérant ne veut ni retirer ni échanger) : { équipe: [noms] }, gardés sur le serveur
const UNTOUCH_DEFAULT = { 'dans mon inoxtag kaizen era': ['Jimmy Snuggerud'], 'cest quoi les dark patterns': ['Zack Bolduc'] };
function getUntouch_() {
  try { const t = PropertiesService.getDocumentProperties().getProperty('UNTOUCH'); return t ? JSON.parse(t) : UNTOUCH_DEFAULT; } catch (e) { return UNTOUCH_DEFAULT; }
}
function getUntouch() { return JSON.stringify(getUntouch_()); }       // appelée par l'app à l'ouverture (la copie en cache peut être plus vieille)
function saveUntouch(obj) {           // appelée par l'app
  const clean = {};
  Object.keys(obj || {}).forEach(t => { const l = (obj[t] || []).filter(n => typeof n === 'string' && n.length < 80).slice(0, 25); if (l.length) clean[String(t).slice(0, 80)] = l; });
  PropertiesService.getDocumentProperties().setProperty('UNTOUCH', JSON.stringify(clean));
  return JSON.stringify(clean);
}
function getWatch_() { try { return JSON.parse(PropertiesService.getDocumentProperties().getProperty('WATCH') || '[]'); } catch (e) { return []; } }
function saveWatch(list) {          // appelée par l'app
  const clean = (Array.isArray(list) ? list : []).map(String).filter(Boolean).slice(0, 60);
  PropertiesService.getDocumentProperties().setProperty('WATCH', JSON.stringify(clean));
  return JSON.stringify(clean);
}
function saveOverride(name, obj) {          // appelée par l'app (fiche de joueur)
  const all = getOverrides_();
  if (obj && obj.pts) obj.pts = Math.round(+obj.pts) || '';
  if (!obj || (!obj.out && !obj.start && !obj.role && !obj.note && !obj.pts)) delete all[name];
  else all[name] = Object.assign({}, obj, { t: ymd_(new Date()) });
  // ménage : on oublie les corrections expirées depuis plus de 7 jours
  const old = ymd_(new Date(Date.now() - 7 * 86400000));
  Object.keys(all).forEach(n => { const o = all[n]; if (o.pts) return; if ((o.out && o.out < old && !o.role && !o.note) || (o.start && o.start < old && !o.out && !o.role && !o.note)) delete all[n]; });
  PropertiesService.getDocumentProperties().setProperty(LG.OVR_PROP, JSON.stringify(all));
  return JSON.stringify(all);
}

// Nouvelles d'un joueur (fil public d'ESPN LNH, gardé 30 min) — demandé par la fiche au besoin
// Nouvelles d'un joueur : 1) notes fantasy ESPN (Rotowire) du joueur, 2) articles ESPN qui le concernent,
// 3) en dernier recours, le fil général de la LNH. L'identifiant ESPN du joueur est trouvé par la recherche ESPN (gardé 7 jours).
function espnIdOf_(name) {
  const c = CacheService.getScriptCache(), k = 'EID_' + norm_(name).replace(/[^a-z0-9]/g, '').slice(0, 200), hit = c.get(k);
  if (hit) return hit === '-' ? null : hit;
  let id = null;
  try {
    const r = UrlFetchApp.fetch('https://site.web.api.espn.com/apis/common/v3/search?limit=8&type=player&query=' + encodeURIComponent(name), { muteHttpExceptions: true });
    if (r.getResponseCode() === 200) {
      const items = (JSON.parse(r.getContentText()).items || []).filter(x => x.league === 'nhl' || /hockey/.test(x.sport || ''));
      const exact = items.find(x => norm_(x.displayName || '') === norm_(name)) || items[0];
      id = exact ? String(exact.id) : null;
    }
  } catch (e) { id = null; }
  c.put(k, id || '-', id ? 604800 : 3600);
  return id;
}
function playerNews(name) {
  const out = [], seen = {};
  // on écarte les vidéos et faits saillants (« Game Highlights », « X scores 1st goal », etc.) : rien de neuf pour le fantasy
  const clip = x => x && (x.type === 'Media' || /highlights|scores (his )?\d|scores .*goal|extends the lead|goal for the|ties (it|the game)|opens the scoring|buries|rips|snipes|wrister|one-timer/i.test(x.headline || '') || (x.description || '').trim() === (x.headline || '').trim());
  // ESPN glisse des nouvelles générales de la ligue dans la fiche d'un joueur : on garde seulement celles qui parlent de lui
  const last = norm_(String(name).trim().split(/\s+/).slice(-1)[0] || '');
  const about = x => ((x.categories || []).some(c => c && String(c.athleteId || (c.athlete && c.athlete.id) || '') === String(id))) ||
    (last.length > 2 && norm_((x.headline || '') + ' ' + (x.description || '')).indexOf(last) >= 0);
  const add = a => { const key = (a.h || '').slice(0, 60); if (!a.h || seen[key]) return; seen[key] = 1; out.push(a); };
  const get = u => { try { const r = UrlFetchApp.fetch(u, { muteHttpExceptions: true }); return r.getResponseCode() === 200 ? JSON.parse(r.getContentText()) : null; } catch (e) { return null; } };
  const id = espnIdOf_(name);
  if (id) {
    // (les notes fantasy, refusées aux serveurs de Google, sont lues directement par l'app)
    const o = get('https://site.web.api.espn.com/apis/common/v3/sports/hockey/nhl/athletes/' + id + '/overview');
    ((o && o.news) || []).filter(a => !clip(a) && about(a)).slice(0, 5).forEach(a => add({ h: a.headline || '', d: a.description || '', t: String(a.published || '').slice(0, 16).replace('T', ' '), u: a.links && a.links.web && a.links.web.href || '', k: 'article' }));
  }
  if (!out.length) {   // dernier recours : le fil général
    const cache = CacheService.getScriptCache(), key = 'NEWS_FEED';
    let feed = cache.get(key);
    if (!feed) {
      const r = UrlFetchApp.fetch('https://site.api.espn.com/apis/site/v2/sports/hockey/nhl/news?limit=100', { muteHttpExceptions: true });
      feed = r.getResponseCode() === 200 ? r.getContentText() : '{}';
      try { cache.put(key, feed.length < 95000 ? feed : JSON.stringify({ articles: (JSON.parse(feed).articles || []).slice(0, 60) }), 1800); } catch (e) { /* rien */ }
    }
    let arts = []; try { arts = JSON.parse(feed).articles || []; } catch (e) { arts = []; }
    const n = norm_(name);
    arts.filter(a => !clip(a) && norm_((a.headline || '') + ' ' + (a.description || '')).indexOf(n) >= 0).slice(0, 5)
      .forEach(a => add({ h: a.headline || '', d: a.description || '', t: String(a.published || '').slice(0, 16).replace('T', ' '), u: a.links && a.links.web && a.links.web.href || '', k: 'article' }));
  }
  let ext = []; try { ext = newsExt_(name); } catch (e) { ext = []; }
  return JSON.stringify(out.sort((a, b) => (b.t > a.t ? 1 : b.t < a.t ? -1 : 0)).slice(0, 8).concat(ext));
}
// Articles de TSN, Sportsnet, NHL.com (anglais) et RDS, La Presse (français) qui nomment le joueur, via la recherche Bing Actualités
// (lien direct, source et extrait public). 21 derniers jours, gardé 30 min par joueur.
const NEWS_SRC = [{ q: 'site:tsn.ca OR site:sportsnet.ca OR site:nhl.com', l: '' }, { q: 'site:rds.ca OR site:lapresse.ca', l: '&setlang=fr&cc=CA' }];
function newsExt_(name) {
  const cache = CacheService.getScriptCache(), ck = 'NX_' + norm_(name).slice(0, 40), hit = cache.get(ck);
  if (hit) return JSON.parse(hit);
  const H = { 'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36' };
  const res = UrlFetchApp.fetchAll(NEWS_SRC.map(s => ({ url: 'https://www.bing.com/news/search?format=rss&q=' + encodeURIComponent('"' + name + '" (' + s.q + ')') + s.l, muteHttpExceptions: true, headers: H })));
  const ent = t => String(t || '').replace(/<!\[CDATA\[|\]\]>/g, '').replace(/&#(\d+);/g, (m, n) => String.fromCharCode(+n)).replace(/&quot;/g, '"').replace(/&apos;|&#39;/g, "'")
    .replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&nbsp;/g, ' ').replace(/&amp;/g, '&').replace(/<[^>]*>/g, '').trim();
  const tag = (x, k) => { const m = x.match(new RegExp('<' + k + '>([\\s\\S]*?)</' + k + '>')); return m ? ent(m[1]) : ''; };
  const ok = /(^|\.)(tsn\.ca|sportsnet\.ca|nhl\.com|rds\.ca|lapresse\.ca)$/i, last = norm_(String(name).trim().split(/\s+/).slice(-1)[0] || ''), lim = Date.now() - 21 * 86400000;
  const out = [], seen = {};
  res.forEach(r => { if (r.getResponseCode() !== 200) return;
    (r.getContentText().match(/<item>[\s\S]*?<\/item>/g) || []).forEach(x => {
      let u = tag(x, 'link'); const m = u.match(/[?&]url=([^&]+)/); if (m) u = decodeURIComponent(m[1]);
      let host = ''; try { host = u.match(/^https?:\/\/([^\/]+)/)[1].replace(/^www\./, ''); } catch (e) { return; }
      if (!ok.test(host) || seen[u]) return;
      const h = tag(x, 'title'), d = tag(x, 'description'), when = Date.parse(tag(x, 'pubDate'));
      if (!h || !(when > lim) || norm_(h + ' ' + d).indexOf(last) < 0) return;
      seen[u] = 1;
      out.push({ h: h, d: d, t: Utilities.formatDate(new Date(when), 'America/Toronto', 'yyyy-MM-dd HH:mm'), u: u, k: 'ext', s: (tag(x, 'News:Source') || host).replace(/^National Hockey League$/, 'NHL.com') });
    }); });
  out.sort((a, b) => (b.t > a.t ? 1 : -1));
  const keep = out.slice(0, 12);
  try { cache.put(ck, JSON.stringify(keep), 1800); } catch (e) {}
  return keep;
}
// Sonde MoneyPuck (1 fois par jour) : où sont les gardiens partants probables / confirmés ? (résultat lisible par Claude : ?what=mp)
function mpProbe_() {
  // Sonde v2 : où MoneyPuck (et DailyFaceoff) mettent-ils les gardiens partants ? Une fois par jour, résultat dans « MP Sonde »
  const props = PropertiesService.getDocumentProperties(), today = ymd_(new Date());
  if (props.getProperty('MP_PROBE_DATE2') === today) return;
  props.setProperty('MP_PROBE_DATE2', today);
  const UA = { 'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36', 'Accept': 'text/html,application/json,*/*' };
  const get = u => { try { const r = UrlFetchApp.fetch(u, { muteHttpExceptions: true, followRedirects: true, headers: UA }); return { code: r.getResponseCode(), t: r.getContentText() }; } catch (e) { return { code: 0, t: '', err: e.message }; } };
  const out = { v: 2, date: today, mp: {}, dfo: {}, tries: [] };
  try {
    const h = get('https://moneypuck.com/index.html');
    out.mp.code = h.code; out.mp.size = h.t.length;
    // scripts « en ligne » (sans src) : c'est là que la page va chercher ses données
    out.mp.inline = (h.t.match(/<script(?![^>]*src)[^>]*>[\s\S]*?<\/script>/gi) || []).map(x => x.replace(/\s+/g, ' ').slice(0, 1500)).slice(0, 8);
    out.mp.strings = []; (h.t.match(/["'][^"'\s]+\.(?:csv|json|txt|htm|html|js)(?:\?[^"']*)?["']/gi) || []).forEach(x => { if (out.mp.strings.indexOf(x) < 0) out.mp.strings.push(x); });
    out.mp.iframes = h.t.match(/<iframe[^>]*>/gi) || [];
    out.mp.cloudflare = /challenge-platform|cf-chl/i.test(h.t);
  } catch (e) { out.mp.err = e.message; }
  // essais directs (noms de fichiers plausibles)
  ['https://moneypuck.com/moneypuck/startingGoalies.csv', 'https://moneypuck.com/startingGoalies.htm', 'https://moneypuck.com/moneypuck/predictions/startingGoalies.csv',
   'https://moneypuck.com/moneypuck/todaysGames.csv', 'https://moneypuck.com/moneypuck/tweets/todaysGames.csv'].forEach(u => {
    const r = get(u); out.tries.push({ url: u, code: r.code, size: r.t.length, goalie: (r.t.match(/goalie/gi) || []).length, head: r.t.slice(0, 160) });
  });
  // DailyFaceoff : page « starting goalies » (site Next.js : données dans __NEXT_DATA__)
  try {
    const d = get('https://www.dailyfaceoff.com/starting-goalies/');
    out.dfo.code = d.code; out.dfo.size = d.t.length; out.dfo.err = d.err;
    const nd = d.t.match(/<script id="__NEXT_DATA__"[^>]*>([\s\S]*?)<\/script>/);
    out.dfo.nextData = !!nd;
    if (nd) {
      const txt = nd[1];
      out.dfo.nextSize = txt.length;
      out.dfo.keys = (txt.match(/"[a-zA-Z]*(?:[Gg]oalie|[Ss]trength|[Cc]onfirm|[Ss]tatus)[a-zA-Z]*"/g) || []).filter((x, i, a) => a.indexOf(x) === i).slice(0, 40);
      const k = txt.search(/[Cc]onfirmed|[Ll]ikely|[Uu]nconfirmed/);
      out.dfo.sample = k >= 0 ? txt.slice(Math.max(0, k - 900), k + 600) : txt.slice(0, 1500);
    } else out.dfo.head = d.t.slice(0, 400);
  } catch (e) { out.dfo.err = e.message; }
  const sh = hiddenSheet_(SpreadsheetApp.getActiveSpreadsheet(), 'MP Sonde');
  sh.clearContents();
  const json = JSON.stringify(out), parts = []; for (let i = 0; i < json.length; i += 45000) parts.push(json.slice(i, i + 45000));
  sh.getRange(1, 1, 1, parts.length).setValues([parts]);
}
function getMpProbe_() {
  const sh = SpreadsheetApp.getActiveSpreadsheet().getSheetByName('MP Sonde');
  return sh && sh.getLastRow() ? sh.getRange(1, 1, 1, sh.getLastColumn()).getValues()[0].join('') : '';
}



// ---------- W0 : règle d'ajout validée au laboratoire (simulateur honnête, 2016-2026) ----------
// Ajouter un patineur libre si sa projection Xavier (FP/match) dépasse celle de ton pire patineur de plus de 0,15.
// Pire patineur : le plus bas en projection parmi tes patineurs en santé, hors intouchables (on ne propose jamais de les retirer).
// Trois niveaux : RECOMMANDÉ (dépasse le seuil) · DISPONIBLE (encore libre ; agent libre ou au ballottage) · ACTIONNABLE (en santé et une acquisition restante).
// Aucune transaction n'est faite par l'app : c'est une indication.
const W0 = { MARGIN: 0.15, MIN_GP: 3, AVOID: { 'Carter Hart': 1 }, INJ: /^(OUT|INJURY_RESERVE|IR|SUSPENSION)$/, LOG: 'LAB W0' };
function w0Compute_(snap) {
  const me = (snap.teams || []).find(t => t.team === snap.me); if (!me) return null;
  const unt = ((snap.untouch || {})[snap.me]) || [], pg = p => (p.perGame != null ? p.perGame : p.model);
  const mine = me.players.filter(p => p.grp !== 'G' && pg(p) != null && unt.indexOf(p.name) < 0 && !W0.INJ.test(p.status || ''));
  if (!mine.length) return null;
  // par position : un attaquant libre remplace ton pire attaquant, un défenseur ton pire défenseur (ta ligue exige 10 A et 6 D)
  const worstOf = g => { const L = mine.filter(p => p.grp === g); return L.length ? L.reduce((a, b) => (pg(b) < pg(a) ? b : a)) : null; };
  const WG = { F: worstOf('F'), D: worstOf('D') };
  const acq = snap.espn || {};
  let left = acq.acqLimit != null && acq.acqUsed != null ? Math.max(0, acq.acqLimit - acq.acqUsed) : null;
  // limite pour toute la saison, si la ligue en a une (aucune en 2026-27 : ESPN renvoie null) : jamais d'ajout « actionnable » au-delà
  if (acq.acqSeasonLimit != null && acq.acqSeason != null) { const ls = Math.max(0, acq.acqSeasonLimit - acq.acqSeason); left = left == null ? ls : Math.min(left, ls); }
  const fa = (snap.waivers || []).filter(p => p.grp !== 'G' && !W0.AVOID[p.name] && pg(p) != null && (p.gp || 0) >= W0.MIN_GP).sort((x, y) => pg(y) - pg(x));
  const rows = [];
  fa.forEach((p, i) => {
    const worst = WG[p.grp]; if (!worst) return;
    const gap = pg(p) - pg(worst); if (gap <= W0.MARGIN) return;
    const inj = W0.INJ.test(p.status || ''), dtd = p.status === 'DAY_TO_DAY';
    const dispo = p.wv ? 'ballottage' : 'libre';
    const act = !inj && (left == null || left > 0);
    rows.push({ name: p.name, id: p.id, grp: p.grp, nhl: p.nhl, rank: i + 1, out: worst.name, outX: Math.round(pg(worst) * 100) / 100, x: Math.round(pg(p) * 100) / 100, gap: Math.round(gap * 100) / 100,
                dispo: dispo, wv: p.wv || null, inj: inj, dtd: dtd, status: p.status || '', act: act, own: p.own != null ? p.own : null });
  });
  const wo = g => WG[g] ? { name: WG[g].name, id: WG[g].id, x: Math.round(pg(WG[g]) * 100) / 100 } : null;
  return { day: snap.fday, margin: W0.MARGIN, worst: wo('F'), worstD: wo('D'), left: left, limit: acq.acqLimit != null ? acq.acqLimit : null,
           rows: rows.slice(0, 12), nRec: rows.length };
}
// Journal d'observation : une fois par jour (le premier rafraîchissement du jour fantasy), en ajout seulement.
// Sert à comparer plus tard les recommandations aux ajouts réels de la ligue et aux FP produits ensuite.
function w0Log_(w) {
  if (!w) return;
  const props = PropertiesService.getDocumentProperties(); if (props.getProperty('W0_LOG_DAY') === w.day) return;
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const sh = txSheet_(ss, W0.LOG, ['jour fantasy', 'capture (Toronto)', 'joueur à remplacer', 'FP/m à remplacer', 'acquisitions restantes', 'rang agents libres', 'joueur recommandé', 'id LNH', 'FP/m Xavier', 'écart', 'disponibilité', 'traité le', 'statut ESPN', 'actionnable']);
  const cap = Utilities.formatDate(new Date(), 'America/Toronto', "yyyy-MM-dd'T'HH:mm:ss");
  const rows = w.rows.length ? w.rows.map(r => [w.day, cap, r.out, r.outX, w.left == null ? '' : w.left, r.rank, r.name, r.id, r.x, r.gap, r.dispo, r.wv || '', r.status, r.act ? 'oui' : 'non'])
                             : [[w.day, cap, (w.worst || {}).name || '', (w.worst || {}).x || '', w.left == null ? '' : w.left, '', '(aucune recommandation)', '', '', '', '', '', '', '']];
  sh.getRange(sh.getLastRow() + 1, 1, rows.length, 14).setValues(rows);
  props.setProperty('W0_LOG_DAY', w.day);
}


// Date d'annonce d'une blessure : moment où elle est apparue chez ESPN, selon le journal LAB Blessures (dernier « nouveau » pour ce joueur).
// Les blessés déjà présents au premier passage du journal (10 déc. 2026) n'ont pas de date d'annonce connue : on ne l'invente pas.
let INJ_FIRST = {};
function injFirstSeen_() {
  const sh = SpreadsheetApp.getActiveSpreadsheet().getSheetByName('LAB Blessures'); if (!sh || sh.getLastRow() < 3) return {};
  const v = sh.getRange(2, 1, sh.getLastRow() - 1, 4).getDisplayValues();
  const first = v.reduce((m, r) => (r[0] && (!m || r[0] < m) ? r[0] : m), '');
  const out = {};
  v.forEach(r => { if (r[1] === 'nouveau' && r[0] > first && r[3]) { const k = norm_(r[3]); if (!out[k] || r[0] > out[k]) out[k] = r[0]; } });
  Object.keys(out).forEach(k => { out[k] = out[k].slice(0, 10); });
  return out;
}
