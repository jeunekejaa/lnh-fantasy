// Carte de joueur, version légère pour l'app : rend le JSON de cartes_2026-27.json (cartes_donnees.py) en HTML.
// Mêmes chiffres et mêmes phrases que fiches_v1/fiche.py + j3_G_volet.py (arrondis comme Python : moitié vers le pair).
// carteHtml(joueur, meta) -> chaîne HTML (dans un <div class="lc">). CARTE_CSS : le style. Aucune dépendance.
(function (G) {
  // ---------- arrondis et formats identiques à Python ----------
  function pyFixed(x, n) {                        // format(x, f'.{n}f') de Python : valeur binaire exacte, égalité -> chiffre pair
    if (!isFinite(x)) return String(x);
    var e = Math.abs(x).toFixed(100).split('.'), ip = e[0], fr = e[1], keep = fr.slice(0, n), rest = fr.slice(n);
    var digs = (ip + keep).split('').map(Number), h = rest.charAt(0), up;
    if (h > '5') up = true; else if (h < '5') up = false; else up = /[1-9]/.test(rest.slice(1)) ? true : digs[digs.length - 1] % 2 === 1;
    if (up) { var k = digs.length - 1; while (k >= 0) { if (digs[k] === 9) { digs[k] = 0; k--; } else { digs[k]++; break; } } if (k < 0) digs.unshift(1); }
    var all = digs.join(''), I = all.slice(0, all.length - n) || '0', D = all.slice(all.length - n);
    return (x < 0 || Object.is(x, -0) ? '-' : '') + I + (n ? '.' + D : '');
  }
  function pyRound(x) { return +pyFixed(x, 0); }
  var f1 = function (x, n) { return pyFixed(x, n == null ? 1 : n).replace('.', ','); };
  var f0 = function (x) { return pyFixed(x, 0); };
  var nt = function (v) { return v >= 99.999 ? 100 : v <= 0.001 ? 0 : Math.min(99, Math.max(1, pyRound(v))); };
  var r99 = function (v) { return Math.min(99, Math.max(1, pyRound(v))); };
  var sg = function (v) { return Math.abs(v) < 0.05 ? '0,0' : (v > 0 ? '+' : '−') + f1(Math.abs(v)); };           // fiche.py
  var sgv = function (x, n) { n = n == null ? 2 : n; return Math.abs(x) < 0.005 ? '0,00' : (x > 0 ? '+' : '−') + f1(Math.abs(x), n); };   // volet (seuil fixe 0,005, comme j3_G_volet.py)
  var p3 = function (v) { return pyFixed(v, 3).replace('.', ','); };
  var ord1 = function (r) { return r === 1 ? '1er' : r + 'e'; };
  var P = function (v) { return v < 0.01 ? '&lt;1 %' : f0(100 * v) + ' %'; };
  var esc = function (s) { return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#x27;'); };
  var low1 = function (s) { return s.charAt(0).toLowerCase() + s.slice(1); };
  function coul(v) {                                // rouge (faible) - gris (moyen) - bleu (fort), comme la fiche
    var a = [184, 50, 62], m = [62, 68, 82], b = [28, 104, 204], t = (v - 50) / 50, f = t > 0 ? b : a; t = Math.min(1, Math.abs(t) * 1.15);
    return 'rgb(' + m.map(function (x, i) { return pyRound(x + (f[i] - x) * t); }).join(',') + ')';
  }
  var cc = function (v) { return coul(50 + (v - 50) * 1.45); };
  var POS = { L: 'Ailier gauche', R: 'Ailier droit', C: 'Centre', D: 'Défenseur' };
  var EQ = { ANA: ['Ducks d’Anaheim', '#F47A38'], BOS: ['Bruins de Boston', '#FFB81C'], BUF: ['Sabres de Buffalo', '#2A5FC4'], CAR: ['Hurricanes de la Caroline', '#CE1126'], CBJ: ['Blue Jackets de Columbus', '#2D5FA8'], CGY: ['Flames de Calgary', '#D2001C'], CHI: ['Blackhawks de Chicago', '#CF0A2C'], COL: ['Avalanche du Colorado', '#8A2B45'], DAL: ['Stars de Dallas', '#00875A'], DET: ['Red Wings de Detroit', '#CE1126'], EDM: ['Oilers d’Edmonton', '#FF4C00'], FLA: ['Panthers de la Floride', '#C8102E'], LAK: ['Kings de Los Angeles', '#8D969C'], MIN: ['Wild du Minnesota', '#1B7A4B'], MTL: ['Canadiens de Montréal', '#C41E32'], NJD: ['Devils du New Jersey', '#CE1126'], NSH: ['Predators de Nashville', '#FFB81C'], NYI: ['Islanders de New York', '#F47D30'], NYR: ['Rangers de New York', '#1F55C4'], OTT: ['Sénateurs d’Ottawa', '#C52032'], PHI: ['Flyers de Philadelphie', '#F74902'], PIT: ['Penguins de Pittsburgh', '#FCB514'], SEA: ['Kraken de Seattle', '#4FB3BF'], SJS: ['Sharks de San Jose', '#008C95'], STL: ['Blues de Saint-Louis', '#2560C4'], TBL: ['Lightning de Tampa Bay', '#2A66C8'], TOR: ['Maple Leafs de Toronto', '#2A5CC0'], UTA: ['Mammoth de l’Utah', '#5FA8DC'], VAN: ['Canucks de Vancouver', '#00843D'], VGK: ['Golden Knights de Vegas', '#B4975A'], WPG: ['Jets de Winnipeg', '#2F6FC0'], WSH: ['Capitals de Washington', '#C8102E'] };
  var COMPO = null;                                 // vient de meta.compo
  var sais = function (s) { return s + '-' + String((s + 1) % 100).padStart(2, '0'); };
  var sais2 = function (s) { return String(s % 100).padStart(2, '0') + '-' + String((s + 1) % 100).padStart(2, '0'); };
  // petite barre 0-100 colorée
  var barre = function (v) { return '<i class="lc-b"><i style="width:' + Math.min(100, Math.max(1.5, v)).toFixed(0) + '%;background:' + cc(v) + '"></i></i>'; };
  // distribution de la ligue (20 barres) + le joueur
  function cloche(h, v) {
    var H = h[0], m = Math.max.apply(null, H), W = 430, k = Math.min(Math.max(v, 0), 99.99), s = '';
    H.forEach(function (n, i) { if (n) s += '<rect x="' + (W * 5 * i / 100 + 1).toFixed(1) + '" y="' + (40 - 40 * n / m).toFixed(1) + '" width="' + (W / 20 - 2).toFixed(1) + '" height="' + (40 * n / m).toFixed(1) + '" fill="' + (5 * i <= k && k < 5 * i + 5 ? '#4ba0ff' : '#4a566e') + '"/>'; });
    return '<svg class="lc-cl" viewBox="0 0 430 44" role="img" aria-label="Distribution de la ligue">' + s + '</svg><p class="lc-nb">Chaque barre compte des joueurs. Le meilleur, à 100 : ' + esc(h[1]) + '. Le dernier, à 0 : ' + esc(h[2]) + '.</p>';
  }
  // ---------- panneaux (ce qui s'ouvre quand on touche une note) ----------
  function panOv(k, c, M, gr) {
    var O = { ov: ['Overall', 0, ['attaque', 'defense', 'pun']], ov_att: ['Attaque', 1, ['jo', 'finition', 'an']], ov_def: ['Défense', 2, ['jd', 'dn']] }[k], a = O[0], i = O[1], L = O[2], d = c.d, x = c.ov.t[i], tot = ['total', 'attaque', 'defense'][i], b = M.best[tot + d], g1 = gr.slice(0, -1);
    var val = function (p) { return p === 'attaque' ? c.ov.t[1] : p === 'defense' ? c.ov.t[2] : c.ov.c[p][0]; }, rang = function (p) { return p === 'attaque' ? c.ov.r[1] : p === 'defense' ? c.ov.r[2] : c.ov.c[p][1]; };
    var h = '<h3>' + a + ' : ' + nt(c.ov.n[i]) + '</h3><p class="lc-lead"><b>' + ord1(c.ov.r[i]) + ' sur ' + M.ng[d] + ' ' + gr + '.</b> En vrai, ' + (k === 'ov' ? 'son jeu complet' : 'cette partie de son jeu') + ' vaut ' + sg(x) + ' but' + (Math.abs(x) >= 1.95 ? 's' : '') + ' par 84 matchs, comparé à un ' + g1 + ' moyen de la ligue.</p>' + cloche(M.hist[k + d], c.ov.n[i]);
    h += '<p class="lc-pq"><b>1. On additionne des buts.</b> ' + L.map(function (p) { return COMPO[p][0]; }).join(' + ') + ' = ' + L.map(function (p, j) { var v = val(p); return (j === 0 && v >= 0 ? '' : v >= 0 ? '+ ' : j === 0 ? '−' : '− ') + f1(Math.abs(v)); }).join(' ') + ' = <b>' + sg(x) + '</b>. Pas de poids choisi à la main : tout est déjà en buts.</p>';
    h += '<p class="lc-pq"><b>2. On met ce total de 0 à 100.</b> Le meilleur des ' + gr + ', ' + esc(b[0]) + ' (' + sg(b[1]) + '), a 100. La moyenne a 50 et le dernier a 0.</p><div class="lc-t">';
    L.forEach(function (p) { h += '<div class="lc-r"><span>' + COMPO[p][0] + '<small>' + COMPO[p][1] + '</small></span><b>' + sg(val(p)) + '</b><em>' + ord1(rang(p)) + '</em></div>'; });
    return h + '</div>';
  }
  function panCase(k, a, c, M, gr) {
    var o = c.cases[k], d = c.d, h = '<h3>' + a + ' : ' + nt(o.n) + '</h3>';
    if (k === 'defense') {
      var pa = M.dpart[String(d)], FD = M.fd, ef = o.ef, e = o.mes.etouffe[0], s = o.mes.sortie[0];
      var O = FD.slice().sort(function (x, y) { return pa[y[0]] - pa[x[0]]; });
      var up = FD.slice().sort(function (x, y) { return ef[y[0]] - ef[x[0]]; }).filter(function (x) { return ef[x[0]] >= 1.5; }).slice(0, 3), dn = FD.slice().sort(function (x, y) { return ef[x[0]] - ef[y[0]]; }).filter(function (x) { return ef[x[0]] <= -1.5; }).slice(0, 3);
      var li = function (L) { return L.map(function (x) { return low1(x[1]) + ' (' + (ef[x[0]] > 0 ? '+' : '−') + f1(Math.abs(ef[x[0]]), 0) + ')'; }).join(', '); };
      h += '<p class="lc-lead"><b>' + ord1(o.rg) + ' sur ' + o.nn + ' ' + gr + '.</b> En vrai, chaque adversaire tire ' + f1(Math.abs(e)) + ' % ' + (e >= 0 ? 'de moins' : 'de plus') + ' contre lui, et la rondelle sort de sa zone ' + f1(Math.abs(s)) + ' % ' + (s >= 0 ? 'plus vite' : 'plus lentement') + ', comparé à la moyenne des ' + gr + '.</p>' + cloche(M.hist['defense' + d], o.n);
      if (o.hs) h += '<div class="lc-hsb"><p class="lc-pq"><b>Hors système : ' + nt(o.hs[0]) + ' (' + ord1(o.hs[1]) + ' sur ' + o.hs[2] + ' ' + gr + ').</b> La même note, mais on retire l’effet de la défense de son équipe. Une équipe qui défend bien fait paraître ses joueurs meilleurs, une équipe faible les fait paraître pires. On en enlève entre le quart et le tiers, la part qui marchait le mieux sur les joueurs du passé qui ont changé d’équipe.</p><p class="lc-pq"><b>À quoi elle sert :</b> juger le joueur lui-même, pas prévoir sa saison. Pour prévoir, garde l’Effet défense (' + nt(o.n) + ') : sur 2020-2025, il prévoit mieux la saison suivante (précision 0,448 contre 0,425). La note hors système prévoit un peu mieux les joueurs qui changent d’équipe (0,371 contre 0,353 ; 756 cas, gain à la limite du hasard).</p></div>';
      if (up.length) h += '<p class="lc-pq"><b>Ce qui le monte :</b> ' + li(up) + ', en points de note.</p>';
      if (dn.length) h += '<p class="lc-pq"><b>Ce qui le baisse :</b> ' + li(dn) + ', en points de note.</p>';
      h += '<p class="lc-pq"><b>Le calcul :</b> ' + O.map(function (x) { return '<b>' + f0(pa[x[0]]) + ' %</b> ' + esc(low1(x[1])); }).join(' + ') + '. Ces parts disent combien la note bouge, en moyenne, quand on enlève chaque famille.</p><div class="lc-t">';
      O.forEach(function (x) { var v = ef[x[0]]; h += '<div class="lc-r"><span>' + esc(x[1]) + '<small>' + esc(x[2]) + '</small></span><b>' + (Math.abs(v) < 0.5 ? '≈0' : (v > 0 ? '+' : '−') + f1(Math.abs(v), 0)) + '</b><em>' + f0(pa[x[0]]) + ' %</em></div>';
        (M.fdm[x[0]] || []).forEach(function (m) { var mv = o.mes[m[0]]; h += '<div class="lc-r lc-s"><span>' + esc(m[1]) + ' : ' + mesTxt(m[0], mv[0]) + '<small>' + esc(m[2]) + '</small></span>' + barre(mv[1]) + '<b>' + nt(mv[1]) + '</b></div>'; }); });
      return h + '</div><p class="lc-nb">Effet sur sa note en points ; à droite, la part de chaque famille. Trois recettes à parts égales (équation simple, équation complète, modèle qui apprend seul). Pour prévoir la défense de la saison suivante, la précision monte de 0,421 à 0,448 sur 2020-2025 (un devin parfait : environ 0,64). La rondelle reconstruite s’accorde avec le vrai suivi de la LNH à 0,86 sur 1 chez les attaquants, 0,71 chez les défenseurs.</p>';
    }
    var C = M.cases[k + d], lab = C.lab, li2 = function (L) { return L.map(function (i) { return esc(lab[i]) + ' (note ' + nt(o.det[i][1]) + ')'; }).join(', '); };
    h += '<p class="lc-lead"><b>' + ord1(o.rg) + ' sur ' + o.nn + ' ' + gr + '.</b> ' + esc(o.v) + '</p>' + cloche(M.hist[k + d], o.n);
    if (o.up.length) h += '<p class="lc-pq"><b>Ce qui le monte :</b> ' + li2(o.up) + '.</p>';
    if (o.dn.length) h += '<p class="lc-pq"><b>Ce qui le baisse :</b> ' + li2(o.dn) + '.</p>';
    h += '<p class="lc-pq"><b>Le calcul :</b> ' + C.fam.map(function (x) { return '<b>' + x.poids + ' %</b> ' + esc(low1(x.nom)); }).join(' + ') + '. Ces proportions prévoient le mieux ' + M.cible[k] + ', la saison suivante.</p><div class="lc-t">';
    C.fam.forEach(function (x) {
      var dd = x.avant - x.sans, pr = dd >= 0.002 ? 'Vérifié : sans cette famille, la précision baisse de ' + p3(x.avant) + ' à ' + p3(x.sans) + '.' : 'À noter : enlever cette famille ne change presque rien à la précision (' + p3(x.avant) + ').';
      h += '<div class="lc-r lc-f"><span>' + esc(x.nom) + '<small>' + esc(x.pourquoi) + ' ' + pr + '</small></span><b>' + x.poids + ' %</b></div>';
      x.stats.forEach(function (st) { var i = lab.indexOf(st[0]), dv = o.det[i], de = (o.de && o.de[i]) || C.de[i]; h += '<div class="lc-r lc-s"><span>' + esc(st[0]) + ' : ' + esc(dv[0]) + '<small>' + esc(de) + ' <i>Pourquoi ' + st[1] + ' % : ' + esc(st[2]) + '</i></small></span>' + barre(dv[1]) + '<b>' + nt(dv[1]) + '</b><em>' + C.w[i] + ' %</em></div>'; });
    });
    return h + '</div>' + (C.nul.length ? '<p class="lc-nb"><b>Aussi testé, poids de 0 :</b> ' + esc(C.nul.join(', ').toLowerCase().replace(/\.+$/, '')) + '.</p>' : '');
  }
  function mesTxt(k, x) {                          // mêmes libellés que FD dans fiche.py
    var a = Math.abs(x);
    if (k === 'etouffe') return f1(a) + ' % ' + (x >= 0 ? 'de moins' : 'de plus');
    if (k === 'tdef') return f1(a) + ' ' + (x >= 0 ? 'de moins' : 'de plus');
    if (k === 'sortie') return f1(a) + ' % ' + (x >= 0 ? 'plus vite' : 'plus lent');
    if (k === 'terr') return (x >= 0 ? '+' : '−') + f1(a);
    if (k === 'aide') return f1(a) + ' % ' + (x >= 0 ? 'de plus' : 'de moins');
    return f1(x);
  }
  function panAdv(c, gr) { return '<h3>Adversaires : ' + nt(c.adv[0]) + '</h3><p class="lc-lead">Il affronte des joueurs plus utilisés que ceux affrontés par ' + r99(c.adv[1]) + ' % des ' + gr + '.</p><p class="lc-pq">On prend le temps de jeu habituel de chaque adversaire, puis la moyenne quand il est sur la glace à 5 contre 5. <b>Ce n’est pas une qualité</b> : ça décrit la difficulté de son travail et ne compte dans aucune autre note.</p>'; }
  // ---------- projections ----------
  function plage(nomp, act, bas, mil, haut, mx) {
    var x = function (v) { return (100 * v / mx).toFixed(1); };
    return '<div class="lc-pl"><div class="lc-big">' + f0(mil) + '<small>' + nomp + '</small></div><div><div class="lc-rail"><i class="lc-deja" style="width:' + x(act) + '%"></i><i class="lc-bande" style="left:' + x(bas) + '%;width:' + x(haut - bas) + '%"></i><i class="lc-pt" style="left:' + x(mil) + '%"></i></div><div class="lc-st">' + f0(act) + ' déjà, entre ' + f0(bas) + ' et ' + f0(haut) + ' à la fin (8 chances sur 10)</div></div></div>';
  }
  // ---------- volet fantasy ----------
  var STATS = [['Buts', '×3', '#4ba0ff'], ['Passes', '×2', '#9cc9ff'], ['Points en AN', '×0,5', '#f0803c'], ['Tirs', '×0,2', '#7d8aa3'], ['Mises en échec', '×0,2', '#c08be0'], ['Tirs bloqués', '×0,4', '#45b58a'], ['Points en DN', '×0,5', '#e3c35a']];
  function fantasy(c, M, gr) {
    var v = c.fan; if (!v) return '';
    var moy = M.fan_moy[String(c.d)], h = '<section class="lc-bl"><h2>Fantasy : notre ligue ESPN à points</h2><p class="lc-st">But 3 · passe 2 · point en AN 0,5 · point en DN 0,5 · tir 0,2 · mise en échec 0,2 · tir bloqué 0,4</p>';
    if (v.theo) h += '<p class="lc-theo">🧪 Projection encore théorique : recrue, sa projection vient surtout de l’avant-saison (erreur typique 15 à 33 % plus grande).</p>';
    h += '<div class="lc-f3"><div><b class="lc-g">' + f1(v.x, 2) + '</b><span>FP par match prévus</span><span class="lc-chip" style="background:' + cc(v.nf) + '">Note fantasy ' + nt(v.nf) + '</span><small>' + ord1(v.rg) + ' sur ' + v.N + ' ' + gr + '. Cette saison : ' + f1(v.sai, 2) + ' par match. 100 = le meilleur des ' + gr + ' de 20 matchs et plus, 50 = la moyenne (' + f1(moy, 2) + ').</small></div>';
    if (v.act) {
      var pl = M.past[v.past] || ['?', '#596276', ''];
      h += '<div><b class="lc-g">' + f0(v.p[1]) + '</b><span>FP d’ici la fin</span><small>8 chances sur 10 entre ' + f0(v.p[0]) + ' et ' + f0(v.p[2]) + '. Déjà ' + f0(v.tot) + ' FP en ' + v.mjv + ' matchs. Saison complète : environ ' + f0(v.tot + v.p[1]) + '.</small></div>';
      h += '<div><b class="lc-g">' + f0(v.ma) + '</b><span>matchs attendus sur ' + v.R + '</span><span class="lc-chip" style="background:' + pl[1] + '">' + pl[0] + '</span><small>' + f0(100 * v.pd) + ' % de chances de jouer au moins 90 % des matchs qui restent à son équipe. ' + esc(pl[2]) + '</small></div>';
    } else h += '<div style="grid-column:span 2"><span><b>Blessé ou absent</b> (' + esc(v.st || 'absent depuis plusieurs matchs') + ').</span><small>Ni total d’ici la fin ni pastille : le modèle de durabilité ne vaut que pour un joueur qui joue. Le FP par match dit ce qu’il ferait à son retour.</small></div>';
    h += '</div><h3>D’où vient ce chiffre</h3><div class="lc-t">';
    var n = v.mjv, rk = v.rk5;
    var o = [['Avant la saison', v.base, 'Ce qu’on attendait de lui en septembre (modèle v7.1).'], ['Sa saison', v.sai, 'Ce qu’il produit vraiment cette année, en ' + n + ' matchs.'], ['Le mélange des deux', v.mel, 'Chaque stat a son dosage ; les matchs récents comptent plus.']];
    var cr = [['Ajustement du mélange', v.s[0], 'Appris sur 8 saisons quand la saison et l’avant-saison s’écartent.'],
      ['Buts attendus', v.s[1], 'Lui : ' + sgv(v.fin * n, 1) + ' but' + (Math.abs(v.fin * n) >= 2 ? 's' : '') + ' par rapport à ses chances. Son équipe, avec lui sur la glace : ' + sgv(v.onl * n, 1) + '. Au-dessus des chances, ça redescend souvent.'],
      ['Chance sur les points', v.s[2], v.ipp != null && v.ipc != null ? 'Il a un point sur ' + f0(100 * v.ipp) + ' % des buts de son équipe quand il est sur la glace, contre ' + f0(100 * v.ipc) + ' % en carrière. Un écart se corrige souvent.' : 'Pas assez de carrière pour comparer : effet presque nul.'],
      ['Mérite', v.s[3], 'Son temps de glace comparé à sa production, dans son équipe.'],
      ['Confiance de l’entraîneur', v.s[4], rk != null ? 'Son rang de temps de glace chez les ' + gr + ' de son équipe, sur ses 5 derniers matchs : ' + f1(rk, 1).replace(',0', '') + '.' : 'Pas assez de matchs récents pour le mesurer.']];
    o.forEach(function (x) { h += '<div class="lc-r lc-f"><span>' + x[0] + '<small>' + esc(x[2]) + '</small></span><b>' + f1(x[1], 2) + '</b></div>'; });
    cr.forEach(function (x) { h += '<div class="lc-r"><span>' + x[0] + '<small>' + esc(x[2]) + '</small></span><b>' + sgv(x[1]) + '</b></div>'; });
    var d = v.x - v.xav;
    h += '<div class="lc-r lc-f lc-fin"><span>Doctor Strange<small>Le mélange plus les cinq corrections. C’est le chiffre du haut.</small></span><b>' + f1(v.x, 2) + '</b></div></div>';
    h += '<p class="lc-nb"><b>Et Xavier ?</b> Le modèle de l’app prévoit ' + f1(v.xav, 2) + ' (' + sgv(d) + '). Sur cette saison, les deux sont à égalité : erreur de 0,3956 contre 0,3950 FP par match (1 168 cas). Sur 2018-2025, Strange était devant 6 saisons sur 8. Les deux battent nettement la formule brute de l’app (0,4042).</p>';
    var tot = v.pc.reduce(function (a, b) { return a + b; }, 0);
    h += '<h3>D’où viennent ses FP</h3><div class="lc-stk">' + STATS.map(function (s, i) { return v.pc[i] > 0 ? '<i style="width:' + (100 * v.pc[i] / tot).toFixed(2) + '%;background:' + s[2] + '"></i>' : ''; }).join('') + '</div><div class="lc-lg">' + STATS.map(function (s, i) { return '<span><i style="background:' + s[2] + '"></i>' + s[0] + ' ' + s[1] + ' : <b>' + f1(v.pc[i], 2) + '</b></span>'; }).join('') + '</div>';
    return h + '<p class="lc-nb"><b>Preuves :</b> total d’ici la fin = matchs attendus × FP par match ; sur 2018-2025, erreur de 21,3 FP contre 26,5 sans la durabilité. La bande vise 8 chances sur 10 et tombe juste 82 % du temps.</p></section>';
  }
  // ---------- la carte ----------
  function carteHtml(c, M) {
    COMPO = M.compo;
    var d = c.d, gr = d ? 'défenseurs' : 'attaquants', n = M.nb[d], eq = EQ[c.eq] || [c.eq, '#5b6b85'], mots = c.n.split(' '), pre = mots[0], fam = mots.length > 1 ? c.n.slice(pre.length + 1) : c.n;
    var rc = c.tal.cache, val = rc >= 90 ? ['SOUS-ESTIMÉ', 'Son talent dépasse ses points.', '#5aa9ff'] : rc <= 10 ? ['SURESTIMÉ', 'Ses points dépassent son talent.', '#ff8088'] : ['À SA JUSTE VALEUR', 'Ses points reflètent son talent.', '#c9ced8'];
    var h = '<div class="lc" style="--eq:' + eq[1] + '"><div class="lc-tete">' + (c.ph ? '<img src="' + esc(c.ph) + '" alt="" onerror="this.remove()">' : '') + '<div><h1><small>' + esc(pre) + '</small>' + esc(fam) + '</h1><p>' + esc(eq[0]) + (c.num != null ? ', n<sup>o</sup> ' + esc(c.num) : '') + '<br>' + POS[c.pos] + (c.age != null ? ', ' + c.age + ' ans' : '') + '</p></div></div>';
    h += '<div class="lc-sai"><div><b>' + c.mj + '</b>matchs</div><div><b>' + c.b + '</b>buts</div><div><b>' + c.a + '</b>passes</div><div><b>' + (c.b + c.a) + '</b>points</div><div><b>' + c.gl + '</b>par match</div></div>';
    // note globale : la note principale
    h += '<section class="lc-bl lc-tal"><button type="button" class="lc-note" data-k="ov" style="background:' + cc(c.ov.n[0]) + '"><b>' + nt(c.ov.n[0]) + '</b><span>Overall</span><em>' + (c.ov.rg > 1 ? c.ov.rg + 'e' : '1er') + ' sur ' + M.ng[d] + ' ' + gr + '</em></button>';
    h += '<div class="lc-ad"><button type="button" data-k="ov_att" style="background:' + cc(c.ov.n[1]) + '"><b>' + nt(c.ov.n[1]) + '</b>Attaque <em>' + ord1(c.ov.r[1]) + '</em></button><button type="button" data-k="ov_def" style="background:' + cc(c.ov.n[2]) + '"><b>' + nt(c.ov.n[2]) + '</b>Défense <em>' + ord1(c.ov.r[2]) + '</em></button></div>';
    h += '<p class="lc-ba"><b>' + sg(c.ov.t[0]) + '</b> buts ajoutés par saison <small>(tout compris, par 84 matchs, contre un ' + gr.slice(0, -1) + ' moyen)</small></p>';
    h += '<p class="lc-t5"><b style="background:' + cc(c.tal.c) + '">' + nt(c.tal.c) + '</b> Talent à 5 contre 5 · ' + (c.tal.rg === 1 ? '1er' : c.tal.rg + 'e') + ' sur ' + n + '<small>Devant ' + r99(c.tal.rt) + ' % des ' + gr + ' à 5 contre 5, sans la finition ni les unités spéciales. En points par match : devant ' + r99(c.tal.rp) + ' %.</small></p>';
    h += '<p class="lc-val" style="color:' + val[2] + '">' + val[0] + '</p><p class="lc-st">' + val[1] + '</p></section>';
    // les cases
    h += '<section class="lc-bl"><div class="lc-tus">' + M.ctx.map(function (x) { var v = c.cases[x[0]].n, hs = x[0] === 'defense' && c.cases.defense.hs; return '<button type="button" data-k="' + x[0] + '" style="background:' + cc(v) + '"><b>' + nt(v) + '</b>' + x[1] + (hs ? '<small class="lc-hs">Hors système : ' + nt(hs[0]) + ' (' + ord1(hs[1]) + ')</small>' : '') + '</button>'; }).join('') + '<button type="button" data-k="adv" class="lc-ctx"><b>' + nt(c.adv[0]) + '</b>Adversaires</button></div>';
    h += '<p class="lc-nb">Touche une note pour voir d’où elle vient. Chaque case combine plusieurs statistiques. 100 = le meilleur des ' + n + ' ' + gr + ' de 20 matchs et plus, 50 = la moyenne, 0 = le dernier ; les vrais écarts sont gardés.</p>';
    var pans = { ov: panOv('ov', c, M, gr), ov_att: panOv('ov_att', c, M, gr), ov_def: panOv('ov_def', c, M, gr), adv: panAdv(c, gr) };
    M.ctx.forEach(function (x) { pans[x[0]] = panCase(x[0], x[1], c, M, gr); });
    h += Object.keys(pans).map(function (k) { return '<div class="lc-eqn" data-eq="' + k + '"' + (k === 'ov' ? '' : ' hidden') + '>' + pans[k] + '</div>'; }).join('') + '</section>';
    // d'où viennent ses buts
    var L = [['Attaque à 5 c. 5', 'jo'], ['Défense à 5 c. 5', 'jd'], ['Finition', 'finition'], ['Avantage num.', 'an'], ['Désavantage num.', 'dn'], ['Punitions', 'pun']];
    var mx = Math.max(4, Math.max.apply(null, L.map(function (x) { return Math.abs(c.ov.c[x[1]][0]); })));
    h += '<section class="lc-bl"><h2>D’où viennent ses ' + sg(c.ov.t[0]) + ' buts</h2>' + L.map(function (x) { var v = c.ov.c[x[1]][0]; return '<div class="lc-cp"><span>' + x[0] + '</span><i class="lc-ax"><i class="' + (v >= 0 ? 'lc-pos' : 'lc-neg') + '" style="' + (v >= 0 ? 'left' : 'right') + ':50%;width:' + (50 * Math.abs(v) / mx).toFixed(1) + '%"></i></i><b>' + sg(v) + '</b></div>'; }).join('') + '<p class="lc-nb">En buts par 84 matchs, contre un ' + gr.slice(0, -1) + ' moyen. Tout est en buts, donc ça s’additionne.</p></section>';
    // projections
    var p = c.proj;
    h += '<section class="lc-bl"><h2>Fin de saison</h2>' + plage('buts', p[0], p[1], p[2], p[3], Math.max(60, p[3] * 1.12)) + plage('points', p[4], p[5], p[6], p[7], Math.max(110, p[7] * 1.12)) + '<p class="lc-pr"><span><b>' + P(p[8]) + '</b> 40 buts</span><span><b>' + P(p[9]) + '</b> 50 buts</span><span><b>' + P(p[10]) + '</b> 100 points</span></p><p class="lc-nb">Erreur moyenne de 2,5 buts et 5,4 points en 2021-2025, mais 4,4 buts chez les gros marqueurs. Les blessures en cours ne comptent pas.</p></section>';
    h += fantasy(c, M, gr);
    // historique (tableaux légers au lieu des graphiques)
    h += '<section class="lc-bl"><h2>Talent et points, par saison</h2><table class="lc-tb"><tr><th>Saison</th><th>Talent</th><th>Points</th></tr>' + c.hl.map(function (r) { return '<tr><td>' + sais(r[0]) + '</td><td>' + nt(r[1]) + '</td><td>' + nt(r[2]) + '</td></tr>'; }).join('') + '</table><p class="lc-nb">50 = moyenne. Talent au-dessus des points : valeur cachée.</p>';
    h += '<h3>Marque-t-il selon ses chances ?</h3><table class="lc-tb"><tr><th>Saison</th><th>Matchs</th><th>Buts</th><th>Attendus</th></tr>' + c.hb.map(function (r) { return '<tr><td>' + sais2(r[0]) + '</td><td>' + r[1] + '</td><td>' + f0(r[2]) + '</td><td>' + f1(r[3]) + '</td></tr>'; }).join('') + '</table></section>';
    var j = c.jum;
    h += '<details class="lc-bl"><summary>Joueurs qui lui ressemblaient</summary><p class="lc-pq">Dans leurs trois saisons suivantes : environ <b>' + f0(j.q[1]) + ' points</b> par 84 matchs, et 8 cas sur 10 entre ' + f0(j.q[0]) + ' et ' + f0(j.q[2]) + '. Ça sert à situer le joueur, pas à prédire.</p><table class="lc-tb"><tr><th>Joueur</th><th>Saison</th><th>Points/match</th><th>Ensuite</th></tr>' + j.t.map(function (r) { return '<tr><td>' + esc(r[0]) + '</td><td>' + r[1] + '</td><td>' + f1(r[2], 2) + '</td><td>' + f1(r[3], 2) + '</td></tr>'; }).join('') + '</table></details>';
    return h + '<p class="lc-pied">100 = le meilleur des ' + n + ' ' + gr + ' de 20 matchs et plus, 50 = la moyenne, 0 = le dernier. Labo d’Ulysse, données du ' + esc(M.date) + '.</p></div>';
  }
  // touche une note -> son panneau
  function lierCarte(root) {
    root.querySelectorAll('.lc button[data-k]').forEach(function (b) {
      b.addEventListener('click', function () { var k = b.dataset.k; root.querySelectorAll('.lc-eqn').forEach(function (e) { e.hidden = e.dataset.eq !== k; }); root.querySelectorAll('.lc button[data-k]').forEach(function (x) { x.setAttribute('aria-pressed', x === b); }); var e = root.querySelector('.lc-eqn[data-eq="' + k + '"]'); if (e && e.scrollIntoView) e.scrollIntoView({ block: 'nearest', behavior: 'smooth' }); });
    });
  }
  var CARTE_CSS = '.lc-hs{display:block;margin-top:3px;font-size:11px;opacity:.85;font-weight:400}.lc-hsb{margin:10px 0;padding:8px 10px;border-left:3px solid var(--b);background:#161c29;border-radius:6px}.lc{--b:#4ba0ff;color:#f4f6fa;background:#111621;border-radius:14px;overflow:hidden;font:15px/1.4 Bahnschrift,"Roboto Condensed","Segoe UI",sans-serif;max-width:760px;margin:auto}.lc h2{font-size:17px;margin:0 0 6px}.lc h3{font-size:18px;margin:14px 0 4px}'
    + '.lc-tete{display:flex;gap:12px;align-items:flex-end;min-height:120px;padding:0 14px;background:linear-gradient(100deg,var(--eq),#0b0f18 85%)}.lc-tete img{height:120px;width:120px;object-fit:cover}.lc-tete h1{margin:0;text-transform:uppercase;font-size:34px;line-height:.95}.lc-tete h1 small{display:block;font-size:17px;font-weight:400}.lc-tete p{margin:6px 0 12px}'
    + '.lc-sai{display:grid;grid-template-columns:repeat(5,1fr);background:#0c1019;text-align:center;font-size:13px;color:#a2adc0}.lc-sai div{padding:8px 2px}.lc-sai b{display:block;font-size:21px;color:#f4f6fa}'
    + '.lc-bl{display:block;background:#182030;border-radius:10px;padding:14px;margin:10px}.lc button{border:0;color:inherit;font:inherit;cursor:pointer;border-radius:10px}.lc button[aria-pressed=true]{outline:3px solid #fff;outline-offset:-3px}'
    + '.lc-tal{text-align:center}.lc-note{width:100%;padding:10px}.lc-note b{display:block;font-size:72px;line-height:.95}.lc-note span{font-size:18px}.lc-note em,.lc-ad em{display:block;font-style:normal;font-size:14px;opacity:.85}.lc-ad{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:8px}.lc-ad button{padding:8px 4px}.lc-ad b{display:block;font-size:36px;line-height:1}'
    + '.lc-ba{font-size:16px;margin:10px 0 0}.lc-ba b{font-size:20px}.lc-ba small,.lc-t5 small{display:block;color:#a2adc0;font-size:13px}.lc-t5{margin:10px 0 0}.lc-t5 b{border-radius:8px;font-size:26px;padding:4px 8px;margin-right:6px}.lc-val{font-size:21px;font-weight:700;margin:10px 0 0}'
    + '.lc-tus{display:grid;grid-template-columns:repeat(4,1fr);gap:6px}.lc-tus button{padding:10px 2px;font-size:13px}.lc-tus b{display:block;font-size:34px;line-height:1}.lc-ctx{background:none;box-shadow:inset 0 0 0 2px #273044}'
    + '.lc-eqn{margin-top:10px;border-top:2px solid var(--b);padding-top:4px}.lc-lead{font-size:16px;margin:4px 0}.lc-pq{margin:6px 0 0;color:#cbd2de}.lc-pq b,.lc-lead b{color:#f4f6fa}.lc-nb{margin:8px 0 0;color:#a2adc0;font-size:13px}.lc-st{color:#a2adc0;font-size:14px;margin:4px 0 0}'
    + '.lc-cl{width:100%;max-width:430px;display:block;margin-top:8px}.lc-t{margin-top:8px}.lc-r{display:grid;grid-template-columns:minmax(0,1fr) 70px 40px 40px;gap:8px;align-items:center;padding:6px 0;border-top:1px solid #273044}.lc-r span small{display:block;color:#a2adc0;font-size:13px}.lc-r>b{text-align:right;font-size:17px}.lc-r>em{font-style:normal;color:#a2adc0;font-size:13px;text-align:right}.lc-r:not(.lc-s)>span{grid-column:1/3}.lc-f{border-top:2px solid var(--b)}.lc-f span{font-weight:600}.lc-f span small{font-weight:400}.lc-s span{padding-left:10px}'
    + '.lc-b{display:block;height:9px;background:#0c1019;border-radius:3px;overflow:hidden}.lc-b i{display:block;height:9px;border-radius:3px}'
    + '.lc-cp{display:grid;grid-template-columns:120px 1fr 44px;gap:8px;align-items:center;padding:3px 0}.lc-cp b{text-align:right}.lc-ax{position:relative;display:block;height:12px;background:linear-gradient(90deg,transparent calc(50% - 1px),#a2adc0 calc(50% - 1px),#a2adc0 calc(50% + 1px),transparent calc(50% + 1px))}.lc-ax i{position:absolute;top:0;height:12px;border-radius:3px}.lc-pos{background:var(--b)}.lc-neg{background:#d9535f}'
    + '.lc-pl{display:grid;grid-template-columns:90px 1fr;gap:12px;align-items:center;margin:8px 0}.lc-big{font-size:46px;font-weight:700;line-height:.9;text-align:center}.lc-big small{display:block;font-size:14px;font-weight:400;color:#a2adc0}.lc-rail{position:relative;height:12px;background:#0c1019;border-radius:6px}.lc-rail i{position:absolute;top:0;height:12px;border-radius:6px}.lc-deja{left:0;background:#56627a}.lc-bande{background:#2a5f9e}.lc-pt{width:5px;height:20px!important;top:-4px!important;margin-left:-2px;background:#fff}.lc-pr{display:flex;gap:16px;flex-wrap:wrap}.lc-pr b{font-size:18px;margin-right:4px}'
    + '.lc-theo{display:inline-block;padding:4px 10px;border-radius:12px;background:#3a2f12;color:#ffd77a;font-size:13px}.lc-f3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin-top:10px}.lc-f3>div{background:#0c1019;border-radius:10px;padding:10px;text-align:center}.lc-f3 span{display:block}.lc-f3 small{display:block;color:#a2adc0;font-size:13px;margin-top:6px}.lc-g{display:block;font-size:38px;line-height:1}.lc-chip{display:inline-block!important;border-radius:8px;padding:2px 8px;font-weight:700;margin-top:6px}.lc-fin{border-top:2px solid var(--b)}'
    + '.lc-stk{display:flex;height:18px;border-radius:6px;overflow:hidden;margin-top:8px}.lc-stk i{display:block}.lc-lg{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:2px 12px;margin-top:6px;font-size:13px;color:#cbd2de}.lc-lg i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:5px}'
    + '.lc-tb{border-collapse:collapse;width:100%;font-size:14px}.lc-tb td,.lc-tb th{padding:4px;text-align:right;border-top:1px solid #273044}.lc-tb th{border:0;color:#a2adc0;font-weight:400}.lc-tb td:first-child,.lc-tb th:first-child{text-align:left}.lc summary{cursor:pointer}.lc-pied{color:#a2adc0;font-size:12px;padding:0 14px 12px}'
    + '@media(max-width:560px){.lc-f3{grid-template-columns:1fr}.lc-tus{grid-template-columns:repeat(2,1fr)}.lc-r{grid-template-columns:minmax(0,1fr) 56px 34px 36px}.lc-tete h1{font-size:28px}}';
  var X = { carteHtml: carteHtml, lierCarte: lierCarte, CARTE_CSS: CARTE_CSS, pyFixed: pyFixed };
  if (typeof module !== 'undefined' && module.exports) module.exports = X; else Object.assign(G, X);
})(typeof window !== 'undefined' ? window : this);
