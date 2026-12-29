// ======================= VITESSE DU BOUTON « Mettre à jour » (installé le 3 janv. 2027) =======================
// 1) Préchauffage : un déclencheur (toutes les 30 min) recalcule, AVANT leur expiration, les caches que le bouton lit déjà
//    (arénas, discipline, modèle de match, blessures, équipes LNH, MoneyPuck, trios DFO…). Le bouton garde EXACTEMENT
//    le même code : il trouve le cache plein au lieu de payer le téléchargement quand l'entrée vient d'expirer.
//    Repli : cache vide (éviction, déclencheur absent) → le bouton calcule comme avant.
// 2) Fin de mise à jour (nouvelles du jour, archives blessures/transactions, registre des cotes) : faite APRÈS l'écriture
//    des données, elle ne change rien à ce que l'app reçoit. Depuis l'app, elle passe au déclencheur — seulement s'il tourne.
// Installation : AUTOMATIQUE (Auto.gs, à la 1re mise à jour des données ; revérifiée chaque jour). Arrêt : menu 🤖 « stop prechauffage »
// (ou POST what=auto&stop=prechauffage) → warmUninstall(). Les transactions ESPN ne sont PAS mises en cache (toujours en direct).
// (WARM_ et FROM_APP_ sont déclarées dans App.gs : App.gs fonctionne même sans ce fichier)
const WARM = {
  EVERY_MIN: 30,          // fréquence du déclencheur
  MARGIN_MIN: 45,         // on recalcule une entrée quand il lui reste moins de 45 min (déclencheur ± 15 min)
  ALIVE_MIN: 75,          // le bouton ne saute la fin de mise à jour que si le déclencheur a tourné depuis 75 min
  PROP: 'WARM_AT'
};
// [clé, durée du cache existant (s), fonction, borne de jour, écrit une feuille (→ sous verrou)] — durées = celles déjà écrites dans App.gs (inchangées)
function warmItems_(ss) {
  return [
    ['ARENA2', 12 * 3600, () => arenaFactors_()],
    ['PEN1', 12 * 3600, () => penFactors_()],
    ['GMODEL2', 6 * 3600, () => gameModel_()],
    ['OPP_ADJ2', 6 * 3600, () => oppAdjust_()],
    ['ROOKIES', 12 * 3600, () => rookies_()],
    ['LSV', 12 * 3600, () => leagueSv_()],
    ['TSTR', 3 * 3600, () => teamStrength_()],
    ['OWN3', 3 * 3600, () => (CONFIG.ESPN_LEAGUE_ID ? espnOwnership_() : null)],
    ['CUR_TEAMS', 3600, () => currentTeams_()],
    ['INJ2', 3600, () => injuries_()],
    ['MP_SHEET', 3 * 3600, () => moneyPuck_(ss), true, true],     // feuille cachée : relue au plus toutes les 3 h ET le même jour
    ['DFO_TRIOS', 3 * 3600, () => dfoLines_(), false, true]
  ];
}
function warmCaches() {
  const ss = SpreadsheetApp.getActiveSpreadsheet(), SP = PropertiesService.getScriptProperties();
  let at = {}; try { at = JSON.parse(SP.getProperty(WARM.PROP) || '{}'); } catch (e) { at = {}; }
  const now = Date.now(), today = ymd_(new Date()), log = [];
  // les entrées qui écrivent une feuille (et la fin de mise à jour) passent sous le verrou de run_ : jamais en même temps
  // qu'un clic (il lirait une feuille à moitié réécrite). Les caches simples n'en ont pas besoin (écriture atomique).
  const L = LockService.getScriptLock(), held = L.tryLock(5000);
  WARM_ = true;
  try {
    warmItems_(ss).forEach(([k, ttl, fn, dayBound, sheet]) => {
      if (sheet && !held) { log.push(k + ' reporté (mise à jour en cours)'); return; }
      const a = at[k] || { t: 0, d: '' };
      const due = now - a.t > (ttl - WARM.MARGIN_MIN * 60) * 1000 || (dayBound && a.d !== today);
      if (!due) return;
      const t0 = Date.now();
      try { fn(); at[k] = { t: now, d: today }; log.push(k + ' ' + (Date.now() - t0) + ' ms'); }
      catch (e) { log.push(k + ' ✗ ' + e.message); }
    });
  } finally { WARM_ = false; }
  // fin de mise à jour sortie du bouton (mêmes appels, mêmes garde-fous de fréquence qu'avant)
  try { if (held) tailJobs_(ss); else log.push('fin de mise à jour reportée (mise à jour en cours)'); }
  finally { if (held) L.releaseLock(); }
  at._last = now;
  try { SP.setProperty(WARM.PROP, JSON.stringify(at)); } catch (e) { /* rien */ }
  console.log('Préchauffage : ' + (log.join(' · ') || 'rien à faire'));
  return log;
}
// les 4 appels de la fin de run_(), tels quels
function tailJobs_(ss) {
  maybeDailyNews_(ss);
  try { archiveInjuries_(ss, false); } catch (e) { console.log('Archive blessures : ' + e.message); }
  try { archiveTx_(ss, 'auto'); } catch (e) { console.log('Archive transactions : ' + e.message); }
  try { regTick_(ss, false); } catch (e) { console.log('Registre : ' + e.message); }
}
// Le bouton saute la fin de mise à jour seulement si le déclencheur de préchauffage est vivant
function tailDeferred_() {
  if (!FROM_APP_) return false;
  try {
    const at = JSON.parse(PropertiesService.getScriptProperties().getProperty(WARM.PROP) || '{}');
    return !!at._last && Date.now() - at._last < WARM.ALIVE_MIN * 60000;
  } catch (e) { return false; }
}
function warmInstall() {
  warmUninstall();
  ScriptApp.newTrigger('warmCaches').timeBased().everyMinutes(WARM.EVERY_MIN).create();
  warmCaches();
}
function warmUninstall() {
  ScriptApp.getProjectTriggers().filter(t => t.getHandlerFunction() === 'warmCaches').forEach(t => ScriptApp.deleteTrigger(t));
  PropertiesService.getScriptProperties().deleteProperty(WARM.PROP);    // le bouton refait aussitôt la fin de mise à jour
}
