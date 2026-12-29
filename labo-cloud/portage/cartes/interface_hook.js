// --- 🃏 Carte du labo : bouton dans la fiche d'un patineur (pname -> openSheet), carte en fenêtre, chargée à la demande ---
(function () {
  var META = null, CACHE = {};
  function fen(html) {
    var m = document.getElementById('lcmod');
    if (!m) { m = document.createElement('div'); m.id = 'lcmod'; m.setAttribute('role', 'dialog'); m.setAttribute('aria-modal', 'true'); document.body.appendChild(m);
      m.addEventListener('click', function (e) { if (e.target === m || e.target.closest('.lc-x')) m.classList.remove('on'); }); }
    m.innerHTML = '<div class="lc-w"><button type="button" class="lc-x" aria-label="Fermer">✕</button>' + html + '</div>'; m.classList.add('on'); m.scrollTop = 0; lierCarte(m);
  }
  function ouvrir(p) {
    var k = p.name + '|' + p.nhl;
    if (CACHE[k]) return fen(carteHtml(CACHE[k], META));
    fen('<p class="lc-msg">Chargement de la carte…</p>');
    google.script.run.withSuccessHandler(function (s) {
      var r = JSON.parse(s); if (!r.ok) return fen('<p class="lc-msg">' + r.err + '</p>');
      if (r.meta) META = r.meta; CACHE[k] = r.c; fen(carteHtml(r.c, META));
    }).withFailureHandler(function (e) { fen('<p class="lc-msg">Carte indisponible : ' + (e && e.message || e) + '</p>'); }).carteJoueur(p.name, p.nhl, !META);
  }
  var st = document.createElement('style');
  st.textContent = CARTE_CSS + '#lcmod{position:fixed;inset:0;z-index:35;display:none;background:rgba(0,0,0,.7);overflow-y:auto;padding:12px 6px 90px}#lcmod.on{display:block}.lc-w{position:relative;max-width:760px;margin:auto}.lc-x{position:sticky;top:0;float:right;z-index:2;margin:4px 4px -40px 0;border:0;border-radius:50%;width:36px;height:36px;background:#fff;color:#111;font-size:18px;cursor:pointer}.lc-msg{background:#182030;color:#f4f6fa;border-radius:10px;padding:20px;text-align:center}';
  document.head.appendChild(st);
  var cur = null;                                  // patineur de la fiche ouverte
  function bouton(p) {
    if (!p || p.grp === 'G') return;               // cartes : patineurs seulement
    var hd = document.querySelector('#psheet .hd h2'); if (!hd || hd.querySelector('.lc-open')) return;
    var b = document.createElement('button'); b.className = 'btn lc-open'; b.type = 'button'; b.textContent = '🃏 Carte';
    b.style.cssText = 'min-height:30px;padding:0 10px;font-size:13px;vertical-align:middle;margin-left:4px'; b.title = 'Carte du labo (notes 0-100, projections, fantasy)';
    b.addEventListener('click', function (e) { e.stopPropagation(); ouvrir(p); }); hd.appendChild(b);
  }
  var os = openSheet;                              // on garde la fiche de l'app ; on ajoute seulement un bouton
  openSheet = function (p) { os(p); cur = p; bouton(p); };
  // la fiche se redessine (nouvelles et matchs reçus, Par match/saison/semaine, Suivre, Comparer…) : remettre le bouton
  if (typeof rerenderSheet === 'function') { var rs = rerenderSheet; rerenderSheet = function () { rs.apply(this, arguments); bouton(cur); }; }
})();
