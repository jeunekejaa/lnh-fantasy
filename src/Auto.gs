// =====================================================================================
// 🤖 Installations automatiques (sans ouvrir l'éditeur Apps Script)
// À la fin de chaque mise à jour des données (bouton ↻ de l'app, menu ou déclencheur), autoSetup_() vérifie,
// pour chaque fonction qui doit « s'installer une fois » (déclencheurs, import de données), si c'est fait.
//  - Rapide : une lecture de propriété ; les déclencheurs sont revérifiés au plus une fois par jour (recréés s'ils manquent).
//  - Idempotent : chaque installation retire d'abord ses propres déclencheurs avant de les recréer (jamais de doublon).
//  - Les travaux longs (import des cartes, reprise du mode ombre) ne ralentissent pas le bouton : ils passent dans un
//    déclencheur unique « autoTravail » lancé ~1 min plus tard, qui se retire lui-même.
// ARRÊTER : menu du classeur 🏒 LNH Live › « 🤖 Installations automatiques… » (écrire « tout » ou un nom : cartes, prechauffage, journal, ombre, …),
//   ou POST ?what=auto&stop=<nom|tout> (avec la clé), ou propriété du script AUTO_STOP = « tout » / « cartes,… ».
//   Une fonction arrêtée est aussi désinstallée (ses déclencheurs retirés) ; « reprendre » la réinstalle.
// =====================================================================================
const AUTO = { STOP: 'AUTO_STOP', STATE: 'AUTO_STATE', JOB: 'autoTravail', DELAY_MS: 60000, BUDGET_MS: 300000 };

// Liste des installations. need(st) : faut-il (ré)installer ? (rapide) ; run() : installe (idempotent) ; heavy : passe par autoTravail ;
// off() : désinstalle quand on l'arrête. rev : changer cette valeur force une réinstallation (nouvelle forme de déclencheur).
function autoItems_() {
  const P = PropertiesService.getScriptProperties(), sha = () => P.getProperty('CODE_SHA') || P.getProperty('CODE_VER') || '?';
  const L = [];
  if (typeof cartesImporter === 'function') L.push({ f: 'cartes', heavy: true,
    // onglet absent, vide ou incomplet (cartesValide_) = à réimporter, même si la version n'a pas changé
    need: st => !st.cartes || st.cartes !== sha() || !cartesValide_(SpreadsheetApp.getActiveSpreadsheet().getSheetByName(CARTES.SHEET), CARTES.N),
    run: () => { let x; try { x = cartesImporter(true); } catch (e) { if (e.occupe) return { v: null, msg: 'import des cartes déjà en cours ailleurs (clic) : revérifié à la prochaine mise à jour' }; throw e; }
      return { v: sha(), msg: x.skip ? 'cartes déjà à jour (' + x.fait + ')' : x.joueurs + ' cartes importées (' + x.fait + ')' }; },
    off: () => 'import automatique des cartes arrêté (onglet gardé)' });
  if (typeof warmCaches === 'function') L.push({ f: 'prechauffage',
    need: st => st.prechauffage !== 'w1', check: () => autoHasTrigger_('warmCaches'),
    run: () => { autoDropTriggers_('warmCaches'); ScriptApp.newTrigger('warmCaches').timeBased().everyMinutes(WARM.EVERY_MIN).create();
      return { v: 'w1', msg: 'déclencheur warmCaches installé (toutes les ' + WARM.EVERY_MIN + ' min)' }; },
    off: () => { warmUninstall(); return 'préchauffage retiré (le bouton refait tout lui-même, comme avant)'; } });
  if (typeof journalInstall_ === 'function') L.push({ f: 'journal',
    need: st => st.journal !== 'j2', check: () => autoHasTrigger_(JN.HANDLER) && autoHasTrigger_(JN.HANDLER2),
    run: () => ({ v: 'j2', msg: journalInstall_() }),
    off: () => 'capture du journal arrêtée : ' + journalUninstall_() });
  if (typeof j3Tick === 'function') L.push({ f: 'ombre', heavy: true,
    need: st => st.ombre !== 'o1',            // (retirer J3_ON à la main reste un arrêt immédiat respecté)
    check: () => autoHasTrigger_('j3Tick') && !!SpreadsheetApp.getActiveSpreadsheet().getSheetByName(J3.SHEET),
    run: () => {
      const msg = [];
      if (!j3Load_()) msg.push(j3Backfill());                                       // magasin absent : état du labo (une fois)
      P.setProperty(J3.PROP, '1');
      msg.push(j3Install());                                                        // déclencheur horaire : rattrape les matchs depuis le 23 déc.
      return { v: 'o1', msg: 'mode ombre (xG V4 + Strange) allumé : ' + msg.join(' ; ') };
    },
    // Strange officiel (Bascule.gs) : arrêter j3Tick le figerait → on revient d'abord à Xavier (MODEL_OFFICIEL = 'xavier'), puis on arrête
    off: () => { let x = '';
      if (typeof modelOfficiel_ === 'function' && modelOfficiel_() === 'strange') { P.setProperty(BASC.PROP, 'xavier'); x = 'Strange n’est plus officiel : MODEL_OFFICIEL = xavier (retour à Strange : « reprendre ombre » puis « passer à strange ») ; '; }
      P.deleteProperty(J3.PROP); return x + 'mode ombre éteint (J3_ON retiré) : ' + j3Uninstall(); } });
  return L;
}

function autoStopList_() { return String(PropertiesService.getScriptProperties().getProperty(AUTO.STOP) || '').split(',').map(s => s.trim().toLowerCase()).filter(s => s); }
function autoStopped_(f) { const s = autoStopList_(); return s.indexOf('tout') >= 0 || s.indexOf(f) >= 0; }
function autoState_() { try { return JSON.parse(PropertiesService.getScriptProperties().getProperty(AUTO.STATE) || '{}'); } catch (e) { return {}; } }
function autoSave_(st) { try { PropertiesService.getScriptProperties().setProperty(AUTO.STATE, JSON.stringify(st)); } catch (e) { /* rien */ } }
function autoHasTrigger_(h) { return ScriptApp.getProjectTriggers().some(t => t.getHandlerFunction() === h); }
function autoDropTriggers_(h) { let n = 0; ScriptApp.getProjectTriggers().forEach(t => { if (t.getHandlerFunction() === h) { ScriptApp.deleteTrigger(t); n++; } }); return n; }

// Appelée à la fin de run_() (LNH_Live.gs). Ne lève jamais d'erreur : la mise à jour des données passe avant tout.
function autoSetup_() {
  const st = autoState_(), today = ymd_(new Date()), log = [];
  let heavy = false, changed = false;
  autoItems_().forEach(it => {
    try {
      if (autoStopped_(it.f)) {
        if (st[it.f] !== 'arrêté') { log.push(it.f + ' : ' + (it.off ? it.off() : 'arrêté')); st[it.f] = 'arrêté'; changed = true; }
        return;
      }
      if (st[it.f] === 'arrêté') { delete st[it.f]; changed = true; }
      if (st['err_' + it.f] && Date.now() - st['err_' + it.f] < 6 * 3600000) return;   // échec récent : on réessaie dans 6 h
      // revérification quotidienne (un déclencheur supprimé à la main est recréé), sinon seulement si la version change
      if (it.check && st['chk_' + it.f] !== today) { if (!it.check()) delete st[it.f]; st['chk_' + it.f] = today; changed = true; }
      if (!it.need(st)) return;
      if (it.heavy) { heavy = true; return; }
      const r = it.run(); st[it.f] = r.v; st['chk_' + it.f] = today; delete st['err_' + it.f]; changed = true; log.push(it.f + ' : ' + r.msg);
    } catch (e) { st['err_' + it.f] = Date.now(); changed = true; log.push(it.f + ' ✗ ' + e.message); }
  });
  if (heavy) {
    try { if (!autoHasTrigger_(AUTO.JOB)) { ScriptApp.newTrigger(AUTO.JOB).timeBased().after(AUTO.DELAY_MS).create(); log.push('travail en arrière-plan programmé'); } }
    catch (e) { log.push('autoTravail ✗ ' + e.message); }
  }
  if (changed) autoSave_(st);
  if (log.length) { console.log('Auto : ' + log.join(' · ')); autoLog_(log); }
  return log;
}
// Déclencheur unique : fait les travaux longs, puis se retire
function autoTravail() {
  const t0 = Date.now(), lock = LockService.getUserLock(), log = [];
  try { autoDropTriggers_(AUTO.JOB); } catch (e) { /* rien */ }
  if (!lock.tryLock(10000)) return 'autoTravail déjà en cours';
  try {
    const st = autoState_();
    autoItems_().forEach(it => {
      if (!it.heavy || autoStopped_(it.f)) return;
      if (Date.now() - t0 > AUTO.BUDGET_MS) { log.push(it.f + ' : reporté (temps)'); return; }
      try { if (!it.need(st)) return; const r = it.run(); st[it.f] = r.v; st['chk_' + it.f] = ymd_(new Date()); delete st['err_' + it.f]; log.push(it.f + ' : ' + r.msg); }
      catch (e) { st['err_' + it.f] = Date.now(); log.push(it.f + ' ✗ ' + e.message); }
    });
    autoSave_(st);
  } finally { lock.releaseLock(); }
  const s = 'autoTravail (' + Math.round((Date.now() - t0) / 1000) + ' s) : ' + (log.join(' · ') || 'rien à faire');
  console.log(s); autoLog_(log.length ? log : ['autoTravail : rien à faire']); return s;
}
function autoLog_(lines) {
  try {
    const P = PropertiesService.getScriptProperties(); let L = []; try { L = JSON.parse(P.getProperty('AUTO_LOG') || '[]'); } catch (e) { L = []; }
    const ts = Utilities.formatDate(new Date(), 'America/Toronto', 'yyyy-MM-dd HH:mm');
    lines.forEach(l => L.push(ts + ' ' + String(l).slice(0, 300)));
    P.setProperty('AUTO_LOG', JSON.stringify(L.slice(-40)));
  } catch (e) { /* rien */ }
}
// État (GET ?what=autostat) et arrêt / reprise (POST ?what=auto&stop=… ou &start=…)
function autoStatus_() {
  let log = []; try { log = JSON.parse(PropertiesService.getScriptProperties().getProperty('AUTO_LOG') || '[]'); } catch (e) { /* rien */ }
  let trig = []; try { trig = ScriptApp.getProjectTriggers().map(t => t.getHandlerFunction()); } catch (e) { /* rien */ }
  return { ok: true, items: autoItems_().map(it => it.f), arret: autoStopList_(), etat: autoState_(), declencheurs: trig, journal: log.slice(-15) };
}
function autoChange_(stop, start) {
  const P = PropertiesService.getScriptProperties(), names = autoItems_().map(it => it.f).concat(['tout']);
  let s = autoStopList_();
  const add = String(stop || '').toLowerCase().split(',').map(x => x.trim()).filter(x => names.indexOf(x) >= 0);
  const del = String(start || '').toLowerCase().split(',').map(x => x.trim()).filter(x => names.indexOf(x) >= 0);
  add.forEach(x => { if (s.indexOf(x) < 0) s.push(x); });
  s = s.filter(x => del.indexOf(x) < 0 && !(del.indexOf('tout') >= 0));
  if (s.length) P.setProperty(AUTO.STOP, s.join(',')); else P.deleteProperty(AUTO.STOP);
  const log = autoSetup_();                     // applique tout de suite (désinstalle ce qui est arrêté)
  return Object.assign(autoStatus_(), { fait: log });
}
// Menu du classeur
function autoMenu() {
  const ui = SpreadsheetApp.getUi(), names = autoItems_().map(it => it.f);
  const r = ui.prompt('🤖 Installations automatiques',
    'Actives : ' + names.filter(n => !autoStopped_(n)).join(', ') + '\nArrêtées : ' + (autoStopList_().join(', ') || 'aucune') +
    '\n\nÉcris « stop » ou « reprendre » suivi d’un nom (' + names.join(', ') + ') ou de « tout ». Ex. : stop journal' +
    (typeof modelOfficiel_ === 'function' ? '\nModèle officiel : ' + modelOfficiel_() + ' (écris « revenir à xavier » ou « passer à strange »)' : ''), ui.ButtonSet.OK_CANCEL);
  if (r.getSelectedButton() !== ui.Button.OK) return;
  const mo = r.getResponseText().trim().toLowerCase().match(/^(?:revenir (?:à|a) |passer (?:à|a) |mod[eè]le )(xavier|strange)$/);   // modèle officiel (Bascule.gs)
  if (mo && typeof modeleOfficiel === 'function') { ui.alert('🤖 Modèle officiel', modeleOfficiel(mo[1]), ui.ButtonSet.OK); return; }
  const m = r.getResponseText().trim().toLowerCase().match(/^(stop|arr[eê]ter|reprendre|start)\s+(.+)$/);
  if (!m) { ui.alert('Rien changé', 'Format : « stop nom » ou « reprendre nom ».', ui.ButtonSet.OK); return; }
  const x = /^(stop|arr)/.test(m[1]) ? autoChange_(m[2], '') : autoChange_('', m[2]);
  ui.alert('🤖 Installations automatiques', 'Arrêtées : ' + (x.arret.join(', ') || 'aucune') + (x.fait.length ? '\n\n' + x.fait.join('\n') : ''), ui.ButtonSet.OK);
}
