// =====================================================================================
// 🃏 Cartes de joueurs du labo (installé le 3 janv. 2027)
// Les chiffres sont calculés une fois par mois hors de l'app (cartes_lot.sh -> cartes_2026-27.json).
// L'app ne calcule rien et n'appelle pas Claude : elle lit une ligne dans un onglet caché, à la demande.
//
// OÙ SONT LES DONNÉES (et pourquoi)
//  - Source : le fichier JSON (~2,8 Mo) déposé dans le dépôt GitHub, à côté de bundle.json
//    (cartes/cartes_2026-27.json). L'app sait déjà lire ce dépôt (UrlFetchApp, voir Updater.gs) :
//    aucune nouvelle autorisation Google à accepter (pas de DriveApp).
//  - Stockage : onglet caché « APP Cartes », UNE LIGNE PAR JOUEUR (pid, nom simplifié, équipe, JSON).
//    Une carte pèse ≤ 5 000 caractères : loin de la limite de 50 000 par cellule. Les données communes
//    (meta, ~37 000 car.) sont découpées en morceaux de 45 000 dans la ligne 1, au cas où elles grossiraient.
//  - Pourquoi pas les propriétés du script : 9 Ko par clé et 500 Ko au total, trop petit pour 2,8 Mo.
//  - Pourquoi pas tout lire à chaque clic : 2,8 Mo à analyser = 1-2 s. Ici on lit une seule ligne
//    (index nom -> ligne gardé 6 h dans CacheService, meta aussi : 37 Ko < 100 Ko par clé).
//  - Cartes d'ÉQUIPES (32) : cartes/equipes_2026-27.json (~45 Ko, equipes_donnees.py), importé AVEC les joueurs
//    (même commit, même déclencheur) dans un 2e onglet caché « APP Cartes équipes » : ligne 1 = meta, puis une ligne
//    par équipe (abréviation, JSON ≤ 3 000 car.). Lecture : getTeamCard(abr), tout l'onglet gardé 6 h en cache (< 100 Ko).
//  - ROBUSTESSE (29 déc. 2026, panne réelle : onglet « APP Cartes » créé mais VIDE -> « Pas de carte pour ce joueur ») :
//    1) écriture par paquets de 60 lignes dans un onglet temporaire « … ~import », vérifiée, puis bascule (l'ancien onglet
//       est supprimé, le nouveau renommé) SEULEMENT si tout est écrit : un import coupé laisse l'ancien onglet intact ;
//    2) un seul import à la fois : verrou du document (LockService) pris DANS l'import, donc partagé par Auto.gs, le menu et le clic ;
//    3) un onglet présent mais vide ou incomplet (lignes ≠ nombre attendu CARTES_N / CARTES_EQ_N, ou A1 ≠ « meta ») = absent : on réimporte ;
//       les caches (index, meta, liste) portent l'identifiant de l'onglet : un nouvel onglet ne lit jamais un vieux cache ;
//    4) la dernière erreur d'import (CARTES_ERR) et le dernier import réussi (CARTES_DERNIER) sont visibles dans ?what=ver (codeStatus_).
//  - Onglet « Cartes » de la page (menu Plus) : cartesListe() = liste légère (joueurs : pid, nom, équipe, poste, note, rang ;
//    équipes : note overall, rang, classement), lue une fois puis gardée 6 h en cache ; aucune carte complète n'est téléchargée.
// =====================================================================================
const CARTES = {
  SHEET: 'APP Cartes',
  FICHIER: 'cartes/cartes_2026-27.json',   // chemin dans le dépôt GitHub (CODE_REPO)
  PART: 45000,                               // morceau de meta par cellule (< 50 000)
  TTL: 21600,                                // 6 h de cache
  PAQUET: 60,                                // lignes par setValues (~300 Ko par appel au lieu de 2,8 Mo d'un coup)
  VERROU_MS: 45000,                          // attente maximale du verrou (la page abandonne à 60 s)
  N: 'CARTES_N', ERR: 'CARTES_ERR', OK: 'CARTES_DERNIER', TMP: ' ~import'
};
const CARTES_EQ = { SHEET: 'APP Cartes équipes', FICHIER: 'cartes/equipes_2026-27.json', CLE: 'CARTES_EQ', N: 'CARTES_EQ_N' };

// Simplifie un nom comme cartes_donnees.py : sans accents, minuscules, lettres seulement
function carteNom_(s) { return String(s || '').normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z]/g, ''); }
function cartesHeure_() { return Utilities.formatDate(new Date(), 'America/Toronto', "yyyy-MM-dd HH:mm:ss"); }
// dernière erreur d'import (lue à distance par ?what=ver)
function cartesErr_(ou, e) {
  try { PropertiesService.getScriptProperties().setProperty(CARTES.ERR, JSON.stringify({ t: cartesHeure_(), ou: ou, err: String((e && e.message) || e).slice(0, 500) })); } catch (x) { /* rien */ }
}
// Un seul import à la fois (Auto.gs, menu, clic) : verrou du document, pris ici et seulement ici
function cartesVerrou_(fn) {
  const L = LockService.getDocumentLock();
  if (!L.tryLock(CARTES.VERROU_MS)) { const e = new Error('Import des cartes déjà en cours : réessaie dans une minute.'); e.occupe = true; throw e; }
  try { return fn(); } finally { L.releaseLock(); }
}
// Onglet complet ? (A1 = « meta » et lignes = nombre attendu ; sans nombre attendu connu : au moins une ligne de données)
function cartesValide_(sh, prop) {
  if (!sh) return false;
  const c = CacheService.getScriptCache(), k = 'CARTES_OK_' + sh.getSheetId();
  if (c.get(k)) return true;
  const n = sh.getLastRow(), att = +(PropertiesService.getScriptProperties().getProperty(prop) || 0);
  const ok = n >= 2 && (!att || n === att + 1) && String(sh.getRange(1, 1).getValue()) === 'meta';
  if (ok) { try { c.put(k, '1', CARTES.TTL); } catch (e) { /* rien */ } }
  return ok;
}
// Écrit out (lignes de W colonnes) dans un onglet temporaire, par paquets, vérifie, puis remplace l'onglet nom. Jamais d'onglet vide laissé derrière.
function cartesEcrire_(nom, out, W) {
  const ss = SpreadsheetApp.getActiveSpreadsheet(), tn = nom + CARTES.TMP;
  const vieux = ss.getSheetByName(tn); if (vieux) ss.deleteSheet(vieux);            // reste d'un import coupé
  const tmp = ss.insertSheet(tn); tmp.hideSheet();
  try {
    if (tmp.getMaxRows() < out.length) tmp.insertRowsAfter(tmp.getMaxRows(), out.length - tmp.getMaxRows());
    if (tmp.getMaxColumns() < W) tmp.insertColumnsAfter(tmp.getMaxColumns(), W - tmp.getMaxColumns());
    for (let i = 0; i < out.length; i += CARTES.PAQUET) {
      const part = out.slice(i, i + CARTES.PAQUET);
      tmp.getRange(i + 1, 1, part.length, W).setNumberFormat('@').setValues(part);   // texte brut : pas de conversion de nombres
    }
    SpreadsheetApp.flush();
    const n = tmp.getLastRow();
    if (n !== out.length || String(tmp.getRange(1, 1).getValue()) !== 'meta') throw new Error(`vérification : ${n} lignes écrites sur ${out.length}`);
  } catch (e) { try { ss.deleteSheet(tmp); } catch (x) { /* rien */ } throw e; }
  const avant = ss.getSheetByName(nom); if (avant) ss.deleteSheet(avant);
  tmp.setName(nom);
  return tmp;
}
function cartesViderCaches_() { try { CacheService.getScriptCache().removeAll(['CARTES_IDX', 'CARTES_META', 'CARTES_LISTE', CARTES_EQ.CLE]); } catch (e) { /* rien */ } }
function cartesFetch_(repo, ref, fichier) {
  const r = UrlFetchApp.fetch(`https://raw.githubusercontent.com/${repo}/${ref}/${fichier}?t=${Date.now()}`,
    { muteHttpExceptions: true, headers: { 'Cache-Control': 'no-cache', 'User-Agent': 'lnh-fantasy-cartes' } });
  if (r.getResponseCode() !== 200) throw new Error(`GitHub ${r.getResponseCode()} sur ${fichier}`);
  return JSON.parse(r.getContentText('UTF-8'));
}

// 1) Import : GitHub -> onglet caché. AUTOMATIQUE (Auto.gs : après chaque nouveau commit installé ; et au 1er clic sur « 🃏 Carte »
//    ou sur l'onglet Cartes si l'onglet manque ou est incomplet) ; aussi menu 🏒 LNH Live › « 🃏 Importer les cartes ».
//    auto = true : ne réécrit pas si le même calcul est déjà là, complet. Si un autre import tourne : erreur avec e.occupe = true.
function cartesImporter(auto) {
  try { return cartesVerrou_(() => cartesImporterSV_(auto)); }
  catch (e) { if (!e.occupe) cartesErr_('joueurs', e); throw e; }
}
function cartesImporterSV_(auto) {                      // sans verrou : l'appelant le tient
  const P = PropertiesService.getScriptProperties(), repo = P.getProperty(CODE.REPO_PROP);
  if (!repo) throw new Error('Dépôt GitHub pas encore choisi (fais d’abord « Mettre à jour le code »).');
  const ref = P.getProperty('CODE_SHA') || CODE.BRANCH;                     // le commit installé (sinon main)
  const J = cartesFetch_(repo, ref, CARTES.FICHIER);
  if (J.v !== 1 || !J.meta || !J.joueurs) throw new Error('cartes : format inattendu');
  let eq; try { eq = cartesEquipesImporter_(repo, ref, auto); } catch (e) { cartesErr_('équipes', e); eq = { err: e.message }; }   // une erreur ici ne bloque pas les joueurs
  const pids = Object.keys(J.joueurs), sh0 = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(CARTES.SHEET);
  if (auto === true && sh0 && P.getProperty('CARTES_FAIT') === String(J.fait) && sh0.getLastRow() === pids.length + 1 && cartesValide_(sh0, CARTES.N))
    return { skip: true, joueurs: sh0.getLastRow() - 1, fait: J.fait, equipes: eq };   // même calcul déjà importé, complet : rien à réécrire
  const m = JSON.stringify(J.meta), parts = [];
  for (let i = 0; i < m.length; i += CARTES.PART) parts.push(m.slice(i, i + CARTES.PART));
  // colonnes : pid, nom simplifié, équipe, carte (JSON), liste (JSON léger pour l'onglet Cartes : nom, poste, groupe, note, rang)
  const rows = pids.map(p => { const c = J.joueurs[p], s = JSON.stringify(c); if (s.length > 49000) throw new Error('carte trop grosse : ' + p);
    const ov = c.ov || {}; return [p, carteNom_(c.n), c.eq, s, JSON.stringify([c.n, c.pos || '', c.d, ov.n ? ov.n[0] : null, ov.r ? ov.r[0] : null])]; });
  const W = Math.max(5, parts.length + 2), out = [['meta', J.fait, ...parts]].concat(rows).map(x => x.concat(Array(W - x.length).fill('')));
  cartesEcrire_(CARTES.SHEET, out, W);
  P.setProperty(CARTES.N, String(rows.length)); P.setProperty('CARTES_FAIT', J.fait);
  cartesViderCaches_();
  P.setProperty(CARTES.OK, JSON.stringify({ t: cartesHeure_(), joueurs: rows.length, fait: J.fait, equipes: eq && eq.err ? 'erreur' : (eq && eq.equipes) || null }));
  return { joueurs: rows.length, rates: Object.keys(J.rates || {}).length, fait: J.fait, meta: m.length, equipes: eq };
}
// Cartes d'équipes : GitHub -> onglet caché « APP Cartes équipes » (sans verrou : l'appelant le tient). auto = true : rien si le même calcul est déjà là.
function cartesEquipesImporter_(repo, ref, auto) {
  const P = PropertiesService.getScriptProperties();
  repo = repo || P.getProperty(CODE.REPO_PROP); ref = ref || P.getProperty('CODE_SHA') || CODE.BRANCH;
  if (!repo) throw new Error('Dépôt GitHub pas encore choisi (fais d’abord « Mettre à jour le code »).');
  const J = cartesFetch_(repo, ref, CARTES_EQ.FICHIER);
  if (J.v !== 1 || !J.meta || !J.equipes) throw new Error('cartes d’équipes : format inattendu');
  const ab = Object.keys(J.equipes), sh = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(CARTES_EQ.SHEET);
  if (auto === true && sh && P.getProperty('CARTES_EQ_FAIT') === String(J.fait) && sh.getLastRow() === ab.length + 1 && cartesValide_(sh, CARTES_EQ.N)) return { skip: true, equipes: ab.length, fait: J.fait };
  const out = [['meta', JSON.stringify(J.meta), J.fait]].concat(ab.map(k => { const x = JSON.stringify(J.equipes[k]); if (x.length > 49000) throw new Error('carte d’équipe trop grosse : ' + k); return [k, x, '']; }));
  cartesEcrire_(CARTES_EQ.SHEET, out, 3);
  P.setProperty(CARTES_EQ.N, String(ab.length)); P.setProperty('CARTES_EQ_FAIT', J.fait);
  CacheService.getScriptCache().remove(CARTES_EQ.CLE);
  return { equipes: ab.length, fait: J.fait };
}
function cartesImporterMenu() {   // version avec fenêtre, pour le menu du classeur
  const ui = SpreadsheetApp.getUi();
  try { const x = cartesImporter(), e = x.equipes || {}; ui.alert('🃏 Cartes importées', `${x.joueurs} joueurs (calcul du ${x.fait}). ${x.rates} patineurs sans carte (moins de 20 matchs). ` + (e.err ? `Équipes : ${e.err}` : `${e.equipes} équipes.`), ui.ButtonSet.OK); }
  catch (e) { ui.alert('🃏 Import impossible', e.message, ui.ButtonSet.OK); }
}
// Plus nécessaire (l'import suit chaque nouveau commit, voir Auto.gs) ; gardé pour mémoire
function cartesInstallerMensuel() {
  ScriptApp.getProjectTriggers().filter(t => t.getHandlerFunction() === 'cartesImporter').forEach(t => ScriptApp.deleteTrigger(t));
  ScriptApp.newTrigger('cartesImporter').timeBased().onMonthDay(2).atHour(6).create();
}
// État lisible à distance (?what=ver) : dernière erreur, dernier import réussi, lignes des onglets
function cartesEtat_() {
  const P = PropertiesService.getScriptProperties(), js = k => { try { return JSON.parse(P.getProperty(k) || 'null'); } catch (e) { return P.getProperty(k); } };
  const o = { err: js(CARTES.ERR), dernier: js(CARTES.OK) };
  try {
    const ss = SpreadsheetApp.getActiveSpreadsheet();
    [['joueurs', CARTES.SHEET, CARTES.N], ['equipes', CARTES_EQ.SHEET, CARTES_EQ.N]].forEach(([k, nom, n]) => {
      const sh = ss.getSheetByName(nom); o[k] = { lignes: sh ? sh.getLastRow() : null, attendu: +(P.getProperty(n) || 0) ? +P.getProperty(n) + 1 : null, temporaire: !!ss.getSheetByName(nom + CARTES.TMP) };
    });
  } catch (e) { o.lecture = e.message; }
  return o;
}

// Onglet des joueurs prêt à lire : { sh } ou { err }. Absent, vide ou incomplet : import tout de suite (une fois, ~10-30 s), sous verrou.
function cartesFeuille_(nomOnglet, prop, importer, quoi) {
  const get = () => SpreadsheetApp.getActiveSpreadsheet().getSheetByName(nomOnglet);
  let sh = get();
  if (cartesValide_(sh, prop)) return { sh: sh };
  if (typeof autoStopped_ === 'function' && autoStopped_('cartes')) return { err: (quoi === 'équipes' ? 'Cartes d’équipes' : 'Cartes') + ' pas encore importées.' };
  try { cartesVerrou_(() => { if (!cartesValide_(get(), prop)) importer(); }); }   // un autre import vient peut-être de finir : on revérifie sous verrou
  catch (e) { if (!e.occupe) cartesErr_(quoi, e); return { err: e.occupe ? e.message : 'Import des ' + (quoi === 'équipes' ? 'cartes d’équipes' : 'cartes') + ' impossible : ' + e.message, reessayer: true }; }
  cartesViderCaches_();
  sh = get();
  return cartesValide_(sh, prop) ? { sh: sh } : { err: 'Import des cartes incomplet (voir ?what=ver).', reessayer: true };
}
const cartesJoueursFeuille_ = () => cartesFeuille_(CARTES.SHEET, CARTES.N, () => cartesImporterSV_(false), 'joueurs');

// Index nom -> [ligne, équipe] (en cache 6 h, lié à l'onglet : un nouvel onglet = nouvel index)
function cartesIndex_(sh) {
  const c = CacheService.getScriptCache(), hit = c.get('CARTES_IDX'), id = sh.getSheetId();
  if (hit) { try { const o = JSON.parse(hit); if (o && o.id === id && o.idx) return o.idx; } catch (e) { /* relire */ } }
  const n = sh.getLastRow(), idx = {};
  if (n >= 2) sh.getRange(2, 2, n - 1, 2).getValues().forEach((r, i) => { (idx[r[0]] = idx[r[0]] || []).push([i + 2, r[1]]); });
  if (Object.keys(idx).length) { try { c.put('CARTES_IDX', JSON.stringify({ id: id, idx: idx }), CARTES.TTL); } catch (e) { /* trop gros : on relira */ } }
  return idx;
}
function cartesMeta_(sh) {
  const c = CacheService.getScriptCache(), hit = c.get('CARTES_META'), id = String(sh.getSheetId()) + '|';
  if (hit && hit.indexOf(id) === 0) return hit.slice(id.length);
  const r = sh.getRange(1, 3, 1, Math.max(1, sh.getLastColumn() - 2)).getValues()[0].join('');
  try { c.put('CARTES_META', id + r, CARTES.TTL); } catch (e) { /* rien */ }
  return r;
}
const cartesRep_ = (err, plus) => JSON.stringify(Object.assign({ ok: false, err: err }, plus || {}));

// 2) Appelée par la page au clic : carte d'UN joueur (nom ESPN + équipe LNH). avecMeta = la page n'a pas encore la meta.
// Réponse : '{"ok":true,"c":{...},"meta":{...}}' ou '{"ok":false,"err":"...","absent":true|"reessayer":true}'
function carteJoueur(nom, equipe, avecMeta) {
  const F = cartesJoueursFeuille_(); if (F.err) return cartesRep_(F.err, { reessayer: !!F.reessayer || /en cours/.test(F.err) });
  const sh = F.sh, idx = cartesIndex_(sh), k = carteNom_(nom);
  let L = idx[k] || [];
  if (!L.length) {                       // nom ESPN différent (ex. « Alex » / « Alexander ») : même nom de famille + même équipe, si unique
    const fam = carteNom_(String(nom || '').split(' ').slice(1).join(' '));
    if (fam) Object.keys(idx).forEach(n => { if (n.endsWith(fam)) idx[n].forEach(x => { if (x[1] === equipe) L.push(x); }); });
  }
  if (L.length > 1) L = L.filter(x => x[1] === equipe);
  if (L.length !== 1) return cartesRep_(L.length ? 'Plusieurs joueurs portent ce nom.' : 'Pas de carte pour ce joueur (moins de 20 matchs, gardien ou nom introuvable).', { absent: true });
  const s = sh.getRange(L[0][0], 4).getValue();
  return '{"ok":true,"c":' + s + (avecMeta ? ',"meta":' + cartesMeta_(sh) : '') + '}';
}
// Même chose par identifiant LNH (onglet Cartes : la liste donne le pid)
function carteParPid(pid, avecMeta) {
  const F = cartesJoueursFeuille_(); if (F.err) return cartesRep_(F.err, { reessayer: !!F.reessayer || /en cours/.test(F.err) });
  const sh = F.sh, n = sh.getLastRow(), p = String(pid || '').trim();
  const ids = n >= 2 ? sh.getRange(2, 1, n - 1, 1).getValues() : [];
  for (let i = 0; i < ids.length; i++) if (String(ids[i][0]) === p) return '{"ok":true,"c":' + sh.getRange(i + 2, 4).getValue() + (avecMeta ? ',"meta":' + cartesMeta_(sh) : '') + '}';
  return cartesRep_('Pas de carte pour ce joueur.', { absent: true });
}

// Toutes les cartes d'équipes { ab: json, meta: json } (cache 6 h) ou { err }
function cartesEquipesTable_() {
  const c = CacheService.getScriptCache(), hit = c.get(CARTES_EQ.CLE);
  if (hit) { try { const T = JSON.parse(hit); if (T && T.meta) return { T: T }; } catch (e) { /* relire */ } }
  const F = cartesFeuille_(CARTES_EQ.SHEET, CARTES_EQ.N, () => cartesEquipesImporter_(), 'équipes');
  if (F.err) return F;
  const T = {}; F.sh.getRange(1, 1, F.sh.getLastRow(), 2).getValues().forEach(r => { T[r[0]] = r[1]; });
  try { c.put(CARTES_EQ.CLE, JSON.stringify(T), CARTES.TTL); } catch (e) { /* trop gros : on relira */ }
  return { T: T };
}
// 3) Appelée par la page au clic : carte d'UNE équipe (abréviation LNH ou ESPN : MTL, TB, NJ, LA, SJ, UTAH...).
// Réponse : '{"ok":true,"c":{...},"meta":{...}}' ou '{"ok":false,"err":"..."}'. La meta (~1 Ko) vient toujours avec.
function getTeamCard(abr) {
  const AL = { TB: 'TBL', NJ: 'NJD', SJ: 'SJS', LA: 'LAK', UTAH: 'UTA', WAS: 'WSH', MON: 'MTL', NAS: 'NSH', ARI: 'UTA' };
  let k = String(abr || '').trim().toUpperCase(); k = AL[k] || k;
  const R = cartesEquipesTable_(); if (R.err) return cartesRep_(R.err, { reessayer: !!R.reessayer || /en cours/.test(R.err) });
  const T = R.T;
  if (!T[k] || k === 'meta') return cartesRep_('Pas de carte pour l’équipe « ' + String(abr || '') + ' ».', { absent: true });
  return '{"ok":true,"c":' + T[k] + ',"meta":' + T.meta + '}';
}

// 4) Onglet « Cartes » de la page : liste légère (une lecture de l'onglet, puis cache 6 h lié à l'onglet).
// Réponse : {ok, fait, date, ng:{0,1}, joueurs:[[pid, nom, équipe, poste, groupe 0/1, note, rang]], equipes:[[ab, nom, couleur, note, rang note, classement, pts, mj, [V,D,DP]]], dateEq, errEq}
function cartesListe() {
  const F = cartesJoueursFeuille_(); if (F.err) return cartesRep_(F.err, { reessayer: !!F.reessayer || /en cours/.test(F.err) });
  const sh = F.sh, c = CacheService.getScriptCache(), id = sh.getSheetId(), hit = c.get('CARTES_LISTE');
  let o = null;
  if (hit) { try { const x = JSON.parse(hit); if (x.id === id) o = x; } catch (e) { /* relire */ } }
  if (!o) {
    const n = sh.getLastRow(), A = sh.getRange(2, 1, n - 1, 3).getValues(), W = sh.getLastColumn();
    const Lc = W >= 5 ? sh.getRange(2, 5, n - 1, 1).getValues() : [];               // colonne « liste » (légère) ; sans elle : on lit les cartes
    const Cc = Lc.length && Lc.every(r => r[0]) ? null : sh.getRange(2, 4, n - 1, 1).getValues();
    let meta = {}; try { meta = JSON.parse(cartesMeta_(sh)); } catch (e) { meta = {}; }
    const J = A.map((r, i) => {
      let l = null; if (Lc[i] && Lc[i][0]) { try { l = JSON.parse(Lc[i][0]); } catch (e) { l = null; } }
      if (!l && Cc) { try { const cc = JSON.parse(Cc[i][0]), ov = cc.ov || {}; l = [cc.n, cc.pos || '', cc.d, ov.n ? ov.n[0] : null, ov.r ? ov.r[0] : null]; } catch (e) { l = null; } }
      return l ? [String(r[0]), l[0], r[2], l[1], l[2], l[3], l[4]] : null;
    }).filter(x => x);
    const fait = String(sh.getRange(1, 2).getValue() || '');
    o = { id: id, fait: fait, date: meta.date || '', ng: meta.ng || null, joueurs: J };
    try { c.put('CARTES_LISTE', JSON.stringify(o), CARTES.TTL); } catch (e) { /* trop gros : on relira */ }
  }
  const out = { ok: true, fait: o.fait, date: o.date, ng: o.ng, joueurs: o.joueurs, equipes: [] };
  const E = cartesEquipesTable_();
  if (E.err) out.errEq = E.err;
  else {
    Object.keys(E.T).forEach(k => { if (k === 'meta') return; try { const t = JSON.parse(E.T[k]); out.equipes.push([t.ab, t.n, t.coul, t.ov ? t.ov[0] : null, t.ov ? t.ov[1] : null, t.cl, t.pts, t.mj, t.f || null]); } catch (e) { /* carte illisible : ignorée */ } });
    try { const m = JSON.parse(E.T.meta); out.dateEq = m.date || ''; out.finEq = m.fin || ''; } catch (e) { /* rien */ }
  }
  return JSON.stringify(out);
}
