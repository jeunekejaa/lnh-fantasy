// Onglet « Cartes » (menu Plus) dans Chrome sans écran, téléphone 390×844 : la page complète (src/Interface.html) ; les réponses du serveur
// (cartesListe, carteParPid, getTeamCard) sont produites par le VRAI code de Cartes.gs (bouchons Apps Script), à partir des JSON du dépôt.
// Vérifie : rien demandé avant d'ouvrir l'onglet ; Équipes (32, tri note/classement, toucher = carte) ; Joueurs (recherche, équipe, poste,
// toucher = carte) ; Séries (16 qualifiées, 8 duels = format LNH recalculé ici) ; délai de 60 s + « Réessayer » (onglet et cartes) ; aucune erreur JS.
// node e2e_cartes.js <worktree> <instantané.json> <dossier captures>
'use strict';
const fs = require('fs'), path = require('path'), zlib = require('zlib'), vm = require('vm'), puppeteer = require('/opt/npm-tools/node_modules/puppeteer');
const [WT, SNAP, CAP] = process.argv.slice(2);
process.env.SRC = WT + '/src';
const IA = '/home/claude/labo-cloud-wt/labo-cloud/integration_audit/tests', { makeGas, makeClock } = require(IA + '/gas_mock'), PJ = require(IA + '/projet');
const JS = fs.readFileSync(WT + '/cartes/cartes_2026-27.json', 'utf8'), JE = fs.readFileSync(WT + '/cartes/equipes_2026-27.json', 'utf8'), CJ = JSON.parse(JS), EQ = JSON.parse(JE);
// --- réponses du serveur (vrai code)
const st = { props: { doc: {}, script: { CODE_REPO: 'x/y', CODE_SHA: 'a'.repeat(40) }, user: {} } };
const { gas } = makeGas({ clock: makeClock(Date.now()), router: u => /cartes_2026-27\.json/.test(u) ? [200, JS] : /equipes_2026-27\.json/.test(u) ? [200, JE] : null, state: st });
const g = vm.createContext(Object.assign({}, gas)); PJ.load(g, PJ.gsFiles(), 'this.__=({cartesListe,carteParPid,getTeamCard});'); const S = g.__;
const LISTE = S.cartesListe(), L = JSON.parse(LISTE);
const TEAM = {}; Object.keys(EQ.equipes).forEach(k => { TEAM[k] = S.getTeamCard(k); });
const PIDS = ['8483457', '8480018'].concat(L.joueurs.slice().sort((a, b) => b[5] - a[5]).slice(0, 3).map(x => x[0]));
const PC = {}; PIDS.forEach(p => { PC[p] = { m: S.carteParPid(p, true), s: S.carteParPid(p, false) }; });
// --- séries attendues, recalculées ici indépendamment (format LNH sur le classement des cartes)
const DIV = { A: ['BOS', 'BUF', 'DET', 'FLA', 'MTL', 'OTT', 'TBL', 'TOR'], M: ['CAR', 'CBJ', 'NJD', 'NYI', 'NYR', 'PHI', 'PIT', 'WSH'], C: ['CHI', 'COL', 'DAL', 'MIN', 'NSH', 'STL', 'UTA', 'WPG'], P: ['ANA', 'CGY', 'EDM', 'LAK', 'SEA', 'SJS', 'VAN', 'VGK'] };
const cl = ab => EQ.equipes[ab].cl, srt = a => a.slice().sort((x, y) => cl(x) - cl(y));
const attendu = [['A', 'M'], ['C', 'P']].map(([a, b]) => { const d1 = srt(DIV[a]), d2 = srt(DIV[b]), wc = srt(d1.slice(3).concat(d2.slice(3))).slice(0, 2), f = cl(d1[0]) < cl(d2[0]);
  return [[d1[0], f ? wc[1] : wc[0]], [d1[1], d1[2]], [d2[0], f ? wc[0] : wc[1]], [d2[1], d2[2]]]; });
let ko = 0; const ok = (c, s) => { if (!c) ko++; console.log((c ? 'ok    ' : 'ÉCHEC ') + s); };
const t = fs.readFileSync(SNAP, 'utf8'), gz = zlib.gzipSync(Buffer.from(t)).toString('base64'), NOW = Date.parse(JSON.parse(t).updated.replace(' ', 'T') + ':00-05:00');
const pause = ms => new Promise(r => setTimeout(r, ms));
async function page(b, opts) {
  const p = await b.newPage(), errs = [];
  p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error' && !/Failed to load resource/.test(m.text())) errs.push(m.text()); });
  await p.setViewport({ width: 390, height: 844, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
  await p.evaluateOnNewDocument(`window.__SNAPZ=${JSON.stringify(gz)};window.__SNAPZ2=window.__SNAPZ;window.__NOW=${NOW};window.__ACCEL=${!!opts.accel};
    window.__R=${JSON.stringify({ LISTE, TEAM, PC })};window.__ASKED=[];window.__MODE=${JSON.stringify(opts.mode || {})};
    window.__REPLY=(n,a)=>{ if(['cartesListe','carteParPid','getTeamCard','carteJoueur'].indexOf(n)<0) return undefined; __ASKED.push(n+':'+(a[0]==null?'':a[0]));
      const m=__MODE[n]; if(m&&m.length){ const x=m.shift(); if(x) return x; }
      if(n==='cartesListe') return __R.LISTE; if(n==='getTeamCard') return __R.TEAM[a[0]]||JSON.stringify({ok:false,err:'?',absent:true});
      if(n==='carteParPid'){ const c=__R.PC[a[0]]; return c ? (a[1]?c.m:c.s) : JSON.stringify({ok:false,err:'Pas de carte pour ce joueur.',absent:true}); } };`);
  await p.evaluateOnNewDocument(fs.readFileSync(path.join(__dirname, 'stub_onglet.js'), 'utf8'));
  await p.goto('file://' + path.resolve(WT + '/src/Interface.html')); await pause(2500);
  return { p, errs };
}
const tap = async (p, el) => { await el.evaluate(x => x.scrollIntoView({ block: 'center' })); await pause(150); const bx = await el.boundingBox(); await p.touchscreen.tap(bx.x + bx.width / 2, bx.y + bx.height / 2); };
const el = async (p, fn, arg) => (await p.evaluateHandle(fn, arg)).asElement();
(async () => {
  const b = await puppeteer.launch({ executablePath: '/usr/bin/google-chrome', headless: 'new', args: ['--no-sandbox'] });
  const shot = async (p, n, full, garde) => { if (!garde) await p.evaluate(() => window.scrollTo(0, 0)); await pause(350); await p.screenshot({ path: path.join(CAP, n + '.jpg'), type: 'jpeg', quality: 80, fullPage: !!full }); };
  // ===== 1) parcours normal
  const { p, errs } = await page(b, {});
  await p.evaluate(() => setTab('week')); await pause(400);
  ok(!(await p.evaluate(() => __ASKED.length)), 'avant d’ouvrir l’onglet : aucun appel aux cartes');
  await p.evaluate(() => setTab('plus')); await pause(300);
  const it = await el(p, () => [...document.querySelectorAll('#view .plus-it')].find(x => /Cartes/.test(x.textContent)) || null);
  ok(!!it, 'menu Plus : entrée « 🃏 Cartes »');
  await tap(p, it); await pause(900);
  const eq = await p.evaluate(() => ({ tiles: [...document.querySelectorAll('#view .cv-t')].map(x => x.dataset.cvtc), n: [...document.querySelectorAll('#view .cv-t .cv-n')].map(x => +x.textContent), asked: __ASKED.slice(), h: document.getElementById('htitle').textContent, src: (document.querySelector('#view .cv-src') || {}).textContent }));
  const parNote = L.equipes.slice().sort((a, b) => b[3] - a[3]).map(x => x[0]);
  ok(eq.asked.join() === 'cartesListe:' && eq.tiles.length === 32 && eq.tiles.join() === parNote.join(), 'Équipes : 1 appel (cartesListe), 32 équipes triées par note : ' + eq.tiles.slice(0, 4).join(', ') + '…');
  ok(eq.n[eq.tiles.indexOf('MTL')] === 60 && eq.n[0] === 100 && /Données du 22 décembre 2026/.test(eq.src), 'notes affichées = cartes (DAL 100, MTL 60) ; source citée : « ' + eq.src.slice(0, 80) + '… »');
  await shot(p, 'cartes_equipes');
  await p.evaluate(() => document.querySelector('#view [data-cvt="cl"]').click()); await pause(300);
  const parCl = await p.evaluate(() => [...document.querySelectorAll('#view .cv-t')].map(x => x.dataset.cvtc));
  ok(parCl.join() === L.equipes.slice().sort((a, b) => a[5] - b[5]).map(x => x[0]).join() && (await p.evaluate(() => __ASKED.length)) === 1, 'tri par classement LNH : ' + parCl.slice(0, 4).join(', ') + '… (sans nouvel appel)');
  await shot(p, 'cartes_equipes_classement');
  await tap(p, await el(p, () => document.querySelector('#view [data-cvtc="MTL"]'))); await pause(700);
  const tc = await p.evaluate(() => { const m = document.getElementById('lemod'); return { on: !!(m && m.classList.contains('on')), txt: m ? m.innerText : '', ps: document.getElementById('ps').classList.contains('on') }; });
  ok(tc.on && /Canadiens de Montréal/i.test(tc.txt) && /Ses gardiens/.test(tc.txt) && !tc.ps, 'toucher MTL : carte d’équipe (getTeamCard), pas la fiche joueur');
  await p.evaluate(() => document.querySelector('#lemod .le-x').click()); await pause(200);
  // Joueurs
  await p.evaluate(() => document.querySelector('#view [data-cvm="j"]').click()); await pause(400);
  const j0 = await p.evaluate(() => ({ rows: document.querySelectorAll('#view .cv-j').length, first: (document.querySelector('#view .cv-j b') || {}).textContent, info: document.querySelector('#cvlist .small').textContent }));
  const top = L.joueurs.slice().sort((a, b) => b[5] - a[5] || String(a[1]).localeCompare(String(b[1])))[0];
  ok(j0.rows === 80 && j0.first === top[1] && /582 joueurs/.test(j0.info), 'Joueurs : ' + j0.info + ' ; 1er : ' + j0.first);
  await shot(p, 'cartes_joueurs');
  const inp = await el(p, () => document.getElementById('cvq')); await tap(p, inp); await p.keyboard.type('hutson'); await pause(300);
  const j1 = await p.evaluate(() => ({ names: [...document.querySelectorAll('#view .cv-j b')].map(x => x.textContent), sub: [...document.querySelectorAll('#view .cv-j small')].map(x => x.textContent), focus: document.activeElement && document.activeElement.id }));
  const hut = L.joueurs.filter(x => /hutson/i.test(x[1])).sort((a, b) => b[5] - a[5]).map(x => x[1]);
  ok(j1.names.join() === hut.join() && j1.names[0] === 'Lane Hutson' && /D · MTL · 5e sur 197 défenseurs/.test(j1.sub[0]) && j1.focus === 'cvq', 'recherche « hutson » : ' + j1.names.join() + ' (' + j1.sub[0] + '), le clavier reste dans le champ');
  await p.evaluate(() => { const q = document.getElementById('cvq'); q.value = ''; q.dispatchEvent(new Event('input')); const s = document.getElementById('cveq'); s.value = 'MTL'; s.dispatchEvent(new Event('change')); document.querySelector('#view [data-cvp="D"]').click(); }); await pause(300);
  const j2 = await p.evaluate(() => [...document.querySelectorAll('#view .cv-j')].map(x => x.querySelector('b').textContent + '|' + x.querySelector('small').textContent));
  const att = L.joueurs.filter(x => x[2] === 'MTL' && x[4] === 1).sort((a, b) => b[5] - a[5]).map(x => x[1]);
  ok(j2.length === att.length && j2.every((x, i) => x.split('|')[0] === att[i] && /· MTL ·/.test(x)), 'filtre MTL + Défenseurs : ' + j2.map(x => x.split('|')[0]).join(', '));
  await shot(p, 'cartes_joueurs_mtl_def');
  await tap(p, await el(p, () => document.querySelector('#view [data-cvpid="8483457"]'))); await pause(700);
  const pc = await p.evaluate(() => { const m = document.getElementById('lcmod'); return { on: !!(m && m.classList.contains('on')), txt: m ? m.innerText : '', asked: __ASKED.filter(x => /carteParPid/.test(x)) }; });
  ok(pc.on && /Hors système/.test(pc.txt) && /hutson/i.test(pc.txt) && pc.asked.join() === 'carteParPid:8483457', 'toucher Lane Hutson : sa carte (carteParPid:8483457)');
  await shot(p, 'cartes_joueur_hutson', false, true);
  await p.evaluate(() => document.getElementById('lcmod').classList.remove('on'));
  // Séries
  await p.evaluate(() => document.querySelector('#view [data-cvm="po"]').click()); await pause(400);
  const po = await p.evaluate(() => ({ duels: [...document.querySelectorAll('#view .cv-d')].map(d => [...d.querySelectorAll('[data-cvtc]')].map(x => x.dataset.cvtc)), intro: document.querySelector('#view .cv-intro').innerText, pct: /\d\s?%/.test(document.querySelector('#view').innerText) }));
  const flat = po.duels.flat(), exp = attendu.flat();
  ok(po.duels.length === 8 && new Set(flat).size === 16 && JSON.stringify(po.duels) === JSON.stringify(exp), 'Séries : 8 duels, 16 équipes, = format LNH recalculé : ' + po.duels.map(d => d.join('-')).join(' · '));
  ok(/D’où viennent les chiffres/.test(po.intro) && /aucune probabilité/.test(po.intro) && !po.pct, 'phrase sur la source ; aucun pourcentage affiché');
  await shot(p, 'cartes_series'); await shot(p, 'cartes_series_page', true);
  await tap(p, await el(p, () => document.querySelector('#view .cv-d [data-cvtc]'))); await pause(600);
  ok(await p.evaluate(() => document.getElementById('lemod').classList.contains('on')), 'toucher une équipe des séries : sa carte');
  await p.evaluate(() => document.querySelector('#lemod .le-x').click());
  const wide = await p.evaluate(() => document.documentElement.scrollWidth);
  ok(wide <= 390, 'pas de défilement horizontal (' + wide + ' px)');
  ok(!errs.length, 'aucune erreur JavaScript' + (errs.length ? ' : ' + errs.slice(0, 3).join(' | ') : ''));
  // ===== 2) le serveur ne répond pas (60 s, accéléré ×600) puis « Réessayer » ; échec serveur ; carte qui ne vient pas
  const A = await page(b, { accel: true, mode: { cartesListe: ['__JAMAIS__', { __ECHEC__: 'Exception: Service Spreadsheets timed out' }], carteParPid: ['__JAMAIS__'], getTeamCard: [JSON.stringify({ ok: false, err: 'Import des cartes déjà en cours : réessaie dans une minute.', reessayer: true })] } });
  await A.p.evaluate(() => setTab('cartes')); await pause(30);
  const enc = await A.p.evaluate(() => document.querySelector('#view').innerText);
  await pause(250);
  const s1 = await A.p.evaluate(() => ({ t: document.querySelector('#view').innerText, re: !!document.querySelector('#view [data-cvre]') }));
  ok(/Chargement des cartes/.test(enc) && /plus de 60 s/.test(s1.t) && s1.re, 'cartesListe sans réponse : « Chargement… » puis, après 60 s, message + « Réessayer »');
  await shot(A.p, 'cartes_delai_depasse');
  await tap(A.p, await el(A.p, () => document.querySelector('#view [data-cvre]'))); await pause(300);
  const s2 = await A.p.evaluate(() => ({ t: document.querySelector('#view').innerText, re: !!document.querySelector('#view [data-cvre]') }));
  ok(/timed out/.test(s2.t) && s2.re, 'Réessayer → échec serveur (withFailureHandler) : « ' + s2.t.split('\n').filter(x => /timed/.test(x))[0] + ' » + Réessayer');
  await tap(A.p, await el(A.p, () => document.querySelector('#view [data-cvre]'))); await pause(400);
  ok((await A.p.evaluate(() => document.querySelectorAll('#view .cv-t').length)) === 32, '3e essai : les 32 équipes');
  await tap(A.p, await el(A.p, () => document.querySelector('#view [data-cvtc="MTL"]'))); await pause(300);
  const te = await A.p.evaluate(() => ({ t: document.getElementById('lemod').innerText, re: !!document.querySelector('#lemod .le-re') }));
  ok(/déjà en cours/.test(te.t) && te.re, 'carte d’équipe « import déjà en cours » : message + Réessayer');
  await tap(A.p, await el(A.p, () => document.querySelector('#lemod .le-re'))); await pause(400);
  ok(/Ses gardiens/.test(await A.p.evaluate(() => document.getElementById('lemod').innerText)), 'Réessayer : carte d’équipe affichée');
  await A.p.evaluate(() => document.querySelector('#lemod .le-x').click());
  await A.p.evaluate(() => document.querySelector('#view [data-cvm="j"]').click()); await pause(200);
  await A.p.evaluate(() => document.querySelector('#view [data-cvpid="8483457"]').click()); await pause(30);
  const c0 = await A.p.evaluate(() => document.getElementById('lcmod').innerText); await pause(250);
  const c1 = await A.p.evaluate(() => ({ t: document.getElementById('lcmod').innerText, re: !!document.querySelector('#lcmod .lc-re') }));
  ok(/Chargement de la carte/.test(c0) && /plus de 60 s/.test(c1.t) && c1.re, 'carte de joueur sans réponse : message après 60 s + Réessayer (plus de chargement infini)');
  await shot(A.p, 'carte_joueur_delai_depasse');
  await tap(A.p, await el(A.p, () => document.querySelector('#lcmod .lc-re'))); await pause(400);
  ok(/Hors système/.test(await A.p.evaluate(() => document.getElementById('lcmod').innerText)), 'Réessayer : carte de Lane Hutson affichée');
  ok(!A.errs.length, 'aucune erreur JavaScript (2e page)' + (A.errs.length ? ' : ' + A.errs.slice(0, 3).join(' | ') : ''));
  console.log(ko ? ko + ' ÉCHEC(S)' : 'RÉSULTAT : OK'); await b.close(); process.exit(ko ? 1 : 0);
})().catch(e => { console.error(e); process.exit(2); });
