// (copie de portage/grosse_maj/outils/stub_cartes.js ; ajouts onglet Cartes : réponse '__JAMAIS__' = le serveur ne répond jamais ;
//  {__ECHEC__: msg} = withFailureHandler ; window.__ACCEL : les délais de 60 s et plus passent à 1/600 pour tester l'abandon sans attendre)
// Injecté avant la page (evaluateOnNewDocument) : horloge figée, hasard à graine, faux google.script.run.
// window.__SNAPZ (gzip base64) et window.__SNAPZ2 (2e instantané, pour « Mettre à jour ») sont posés juste avant.
(() => {
  // --- horloge figée : la page voit toujours le même « maintenant » (même texte rendu avant/après)
  const T0 = window.__NOW || Date.parse('2026-11-26T15:30:00-05:00');
  const RD = Date;
  function FD(...a) { if (!(this instanceof FD)) return new RD(T0).toString(); return a.length ? new RD(...a) : new RD(T0); }
  FD.prototype = RD.prototype; FD.now = () => T0; FD.parse = RD.parse; FD.UTC = RD.UTC;
  window.Date = FD;
  // --- hasard à graine (mulberry32), remis à zéro par __seed(n)
  let s = 12345;
  window.__seed = n => { s = n >>> 0; };
  Math.random = () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  // --- journal de mesures
  const L = window.__LOG = { renders: [], calls: [], arrive: [] };
  let wrapped = false;
  const wrap = () => {
    if (wrapped || typeof window.render !== 'function') return; wrapped = true;
    const R = window.render;
    window.render = function () {
      // la mesure de l'image est programmée AVANT le rendu : un travail différé par la page (rAF + setTimeout) passe après elle
      const t0 = performance.now(), e = { tab: window.TAB, t0 };
      requestAnimationFrame(() => setTimeout(() => { e.frame = performance.now() - t0; }, 0));
      const r = R.apply(this, arguments); e.js = performance.now() - t0; L.renders.push(e);
      return r;
    };
  };
  const reply = (name, args) => {
    if (window.__REPLY) { const v = window.__REPLY(name, args); if (v !== undefined) return v; }   // grosse_maj : cartes servies depuis les JSON du dépôt
    if (name === 'getAppDataZ') return window.__SNAPZ;
    if (name === 'refreshFromAppZ') return window.__SNAPZ2;
    if (name === 'checkCodeFromApp' || name === 'codeVersion') return '{}';
    if (name === 'getUntouch') return 'null';
    if (name === 'getProgress') return null;
    if (name === 'playerNews') return '[]';
    if (name === 'playerGames') return '[]';
    return null;
  };
  const runner = (ok, ko) => new Proxy({}, { get: (_, k) => {
    if (k === 'withSuccessHandler') return f => runner(f, ko);
    if (k === 'withFailureHandler') return f => runner(ok, f);
    if (k === 'withUserObject') return () => runner(ok, ko);
    return (...args) => { wrap(); L.calls.push(String(k)); const v = reply(String(k), args); if (v === '__JAMAIS__') return;
      if (v && typeof v === 'object' && v.__ECHEC__) { if (ko) setTimeout(() => ko(new Error(v.__ECHEC__)), 50); return; }
      if (ok) setTimeout(() => { L.arrive.push({ k: String(k), t: performance.now() }); ok(v); }, 50); };
  } });
  window.google = { script: { run: runner(null, null), host: { close() {} } } };
  if (window.__ACCEL) { const ST = window.setTimeout; window.setTimeout = (f, ms, ...a) => ST(f, ms >= 60000 ? ms / 600 : ms, ...a); }
})();
