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
// =====================================================================================
const CARTES = {
  SHEET: 'APP Cartes',
  FICHIER: 'cartes/cartes_2026-27.json',   // chemin dans le dépôt GitHub (CODE_REPO)
  PART: 45000,                               // morceau de meta par cellule (< 50 000)
  TTL: 21600                                 // 6 h de cache
};
const CARTES_EQ = { SHEET: 'APP Cartes équipes', FICHIER: 'cartes/equipes_2026-27.json', CLE: 'CARTES_EQ' };

// Simplifie un nom comme cartes_donnees.py : sans accents, minuscules, lettres seulement
function carteNom_(s) { return String(s || '').normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z]/g, ''); }

// 1) Import : GitHub -> onglet caché. AUTOMATIQUE (Auto.gs : après chaque nouveau commit installé, et au 1er clic sur « 🃏 Carte »
//    si l'onglet manque) ; aussi menu 🏒 LNH Live › « 🃏 Importer les cartes ». auto = true : ne réécrit pas si le calcul est le même.
function cartesImporter(auto) {
  const P = PropertiesService.getScriptProperties(), repo = P.getProperty(CODE.REPO_PROP);
  if (!repo) throw new Error('Dépôt GitHub pas encore choisi (fais d’abord « Mettre à jour le code »).');
  const ref = P.getProperty('CODE_SHA') || CODE.BRANCH;                     // le commit installé (sinon main)
  const r = UrlFetchApp.fetch(`https://raw.githubusercontent.com/${repo}/${ref}/${CARTES.FICHIER}?t=${Date.now()}`,
    { muteHttpExceptions: true, headers: { 'Cache-Control': 'no-cache', 'User-Agent': 'lnh-fantasy-cartes' } });
  if (r.getResponseCode() !== 200) throw new Error(`GitHub ${r.getResponseCode()} sur ${CARTES.FICHIER}`);
  const J = JSON.parse(r.getContentText('UTF-8'));
  if (J.v !== 1 || !J.meta || !J.joueurs) throw new Error('cartes : format inattendu');
  let eq; try { eq = cartesEquipesImporter_(repo, ref, auto); } catch (e) { eq = { err: e.message }; }   // une erreur ici ne bloque pas les joueurs
  const ss0 = SpreadsheetApp.getActiveSpreadsheet(), sh0 = ss0.getSheetByName(CARTES.SHEET);
  if (auto === true && sh0 && P.getProperty('CARTES_FAIT') === String(J.fait) && sh0.getLastRow() === Object.keys(J.joueurs).length + 1)
    return { skip: true, joueurs: sh0.getLastRow() - 1, fait: J.fait, equipes: eq };   // même calcul déjà importé : rien à réécrire
  const m = JSON.stringify(J.meta), parts = [];
  for (let i = 0; i < m.length; i += CARTES.PART) parts.push(m.slice(i, i + CARTES.PART));
  const rows = Object.keys(J.joueurs).map(p => { const c = J.joueurs[p], s = JSON.stringify(c); if (s.length > 49000) throw new Error('carte trop grosse : ' + p); return [p, carteNom_(c.n), c.eq, s]; });
  const W = Math.max(4, parts.length + 2), out = [['meta', J.fait, ...parts]].concat(rows).map(x => x.concat(Array(W - x.length).fill('')));
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sh = ss.getSheetByName(CARTES.SHEET);
  if (!sh) { sh = ss.insertSheet(CARTES.SHEET); sh.hideSheet(); }
  sh.clearContents();
  sh.getRange(1, 1, out.length, W).setNumberFormat('@').setValues(out);   // texte brut : pas de conversion de nombres
  const c = CacheService.getScriptCache(); c.removeAll(['CARTES_IDX', 'CARTES_META']);
  PropertiesService.getScriptProperties().setProperty('CARTES_FAIT', J.fait);
  return { joueurs: rows.length, rates: Object.keys(J.rates || {}).length, fait: J.fait, meta: m.length, equipes: eq };
}
// Cartes d'équipes : GitHub -> onglet caché « APP Cartes équipes ». auto = true : rien si le même calcul est déjà là.
function cartesEquipesImporter_(repo, ref, auto) {
  const P = PropertiesService.getScriptProperties();
  repo = repo || P.getProperty(CODE.REPO_PROP); ref = ref || P.getProperty('CODE_SHA') || CODE.BRANCH;
  if (!repo) throw new Error('Dépôt GitHub pas encore choisi (fais d’abord « Mettre à jour le code »).');
  const r = UrlFetchApp.fetch(`https://raw.githubusercontent.com/${repo}/${ref}/${CARTES_EQ.FICHIER}?t=${Date.now()}`,
    { muteHttpExceptions: true, headers: { 'Cache-Control': 'no-cache', 'User-Agent': 'lnh-fantasy-cartes' } });
  if (r.getResponseCode() !== 200) throw new Error(`GitHub ${r.getResponseCode()} sur ${CARTES_EQ.FICHIER}`);
  const J = JSON.parse(r.getContentText('UTF-8'));
  if (J.v !== 1 || !J.meta || !J.equipes) throw new Error('cartes d’équipes : format inattendu');
  const ab = Object.keys(J.equipes), ss = SpreadsheetApp.getActiveSpreadsheet();
  let sh = ss.getSheetByName(CARTES_EQ.SHEET);
  if (auto === true && sh && P.getProperty('CARTES_EQ_FAIT') === String(J.fait) && sh.getLastRow() === ab.length + 1) return { skip: true, equipes: ab.length, fait: J.fait };
  const out = [['meta', JSON.stringify(J.meta), J.fait]].concat(ab.map(k => { const x = JSON.stringify(J.equipes[k]); if (x.length > 49000) throw new Error('carte d’équipe trop grosse : ' + k); return [k, x, '']; }));
  if (!sh) { sh = ss.insertSheet(CARTES_EQ.SHEET); sh.hideSheet(); }
  sh.clearContents();
  sh.getRange(1, 1, out.length, 3).setNumberFormat('@').setValues(out);   // texte brut
  CacheService.getScriptCache().remove(CARTES_EQ.CLE);
  P.setProperty('CARTES_EQ_FAIT', J.fait);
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

// Index nom -> [ligne, équipe] (en cache 6 h)
function cartesIndex_(sh) {
  const c = CacheService.getScriptCache(), hit = c.get('CARTES_IDX');
  if (hit) return JSON.parse(hit);
  const n = sh.getLastRow(), idx = {};
  if (n >= 2) sh.getRange(2, 2, n - 1, 2).getValues().forEach((r, i) => { (idx[r[0]] = idx[r[0]] || []).push([i + 2, r[1]]); });
  try { c.put('CARTES_IDX', JSON.stringify(idx), CARTES.TTL); } catch (e) { /* trop gros : on relira */ }
  return idx;
}
function cartesMeta_(sh) {
  const c = CacheService.getScriptCache(), hit = c.get('CARTES_META');
  if (hit) return hit;
  const r = sh.getRange(1, 3, 1, Math.max(1, sh.getLastColumn() - 2)).getValues()[0].join('');
  try { c.put('CARTES_META', r, CARTES.TTL); } catch (e) { /* rien */ }
  return r;
}

// 2) Appelée par la page au clic : carte d'UN joueur (nom ESPN + équipe LNH). avecMeta = la page n'a pas encore la meta.
// Réponse : '{"ok":true,"c":{...},"meta":{...}}' ou '{"ok":false,"err":"..."}'
function carteJoueur(nom, equipe, avecMeta) {
  let sh = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(CARTES.SHEET);
  if (!sh && !(typeof autoStopped_ === 'function' && autoStopped_('cartes'))) {   // 1er besoin : on importe tout de suite (une fois, ~10-20 s)
    const L = LockService.getDocumentLock();
    if (L.tryLock(60000)) { try { if (!SpreadsheetApp.getActiveSpreadsheet().getSheetByName(CARTES.SHEET)) cartesImporter(); } catch (e) { return JSON.stringify({ ok: false, err: 'Import des cartes impossible : ' + e.message }); } finally { L.releaseLock(); } }
    sh = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(CARTES.SHEET);
  }
  if (!sh) return JSON.stringify({ ok: false, err: 'Cartes pas encore importées.' });
  const idx = cartesIndex_(sh), k = carteNom_(nom);
  let L = idx[k] || [];
  if (!L.length) {                       // nom ESPN différent (ex. « Alex » / « Alexander ») : même nom de famille + même équipe, si unique
    const fam = carteNom_(String(nom || '').split(' ').slice(1).join(' '));
    if (fam) Object.keys(idx).forEach(n => { if (n.endsWith(fam)) idx[n].forEach(x => { if (x[1] === equipe) L.push(x); }); });
  }
  if (L.length > 1) L = L.filter(x => x[1] === equipe);
  if (L.length !== 1) return JSON.stringify({ ok: false, err: L.length ? 'Plusieurs joueurs portent ce nom.' : 'Pas de carte pour ce joueur (moins de 20 matchs, gardien ou nom introuvable).' });
  const s = sh.getRange(L[0][0], 4).getValue();
  return '{"ok":true,"c":' + s + (avecMeta ? ',"meta":' + cartesMeta_(sh) : '') + '}';
}

// 3) Appelée par la page au clic : carte d'UNE équipe (abréviation LNH ou ESPN : MTL, TB, NJ, LA, SJ, UTAH...).
// Réponse : '{"ok":true,"c":{...},"meta":{...}}' ou '{"ok":false,"err":"..."}'. La meta (~1 Ko) vient toujours avec.
function getTeamCard(abr) {
  const AL = { TB: 'TBL', NJ: 'NJD', SJ: 'SJS', LA: 'LAK', UTAH: 'UTA', WAS: 'WSH', MON: 'MTL', NAS: 'NSH', ARI: 'UTA' };
  let k = String(abr || '').trim().toUpperCase(); k = AL[k] || k;
  const c = CacheService.getScriptCache();
  let T = null; const hit = c.get(CARTES_EQ.CLE);
  if (hit) T = JSON.parse(hit);
  else {
    let sh = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(CARTES_EQ.SHEET);
    if (!sh && !(typeof autoStopped_ === 'function' && autoStopped_('cartes'))) {   // 1er besoin : on importe les 32 équipes (~1 s)
      const L = LockService.getDocumentLock();
      if (L.tryLock(30000)) { try { if (!SpreadsheetApp.getActiveSpreadsheet().getSheetByName(CARTES_EQ.SHEET)) cartesEquipesImporter_(); } catch (e) { return JSON.stringify({ ok: false, err: 'Import des cartes d’équipes impossible : ' + e.message }); } finally { L.releaseLock(); } }
      sh = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(CARTES_EQ.SHEET);
    }
    if (!sh || sh.getLastRow() < 2) return JSON.stringify({ ok: false, err: 'Cartes d’équipes pas encore importées.' });
    T = {}; sh.getRange(1, 1, sh.getLastRow(), 2).getValues().forEach(r => { T[r[0]] = r[1]; });
    try { c.put(CARTES_EQ.CLE, JSON.stringify(T), CARTES.TTL); } catch (e) { /* trop gros : on relira */ }
  }
  if (!T[k] || k === 'meta') return JSON.stringify({ ok: false, err: 'Pas de carte pour l’équipe « ' + String(abr || '') + ' ».' });
  return '{"ok":true,"c":' + T[k] + ',"meta":' + T.meta + '}';
}
