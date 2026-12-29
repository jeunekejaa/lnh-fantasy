// Grosse mise à jour : la page complète (src/Interface.html) dans Chrome sans écran, téléphone 390×844.
// Vérifie de bout en bout : toucher une équipe LNH (« · MTL ») ouvre la carte d'équipe ; fiche de Lane Hutson → « 🃏 Carte » ouvre la carte
// (avec « Hors système ») ; menu Plus ; aucune erreur JavaScript. Les cartes sont servies depuis les JSON du dépôt (comme getTeamCard / carteJoueur).
// node e2e.js <Interface.html> <instantané.json> <dossier captures> <dépôt>
'use strict';
const fs = require('fs'), path = require('path'), zlib = require('zlib'), puppeteer = require('/opt/npm-tools/node_modules/puppeteer');
const [HTML, SNAP, CAP, REPO] = process.argv.slice(2);
const t = fs.readFileSync(SNAP, 'utf8'), gz = zlib.gzipSync(Buffer.from(t)).toString('base64');
const CJ = JSON.parse(fs.readFileSync(REPO + '/cartes/cartes_2026-27.json', 'utf8')), EQ = JSON.parse(fs.readFileSync(REPO + '/cartes/equipes_2026-27.json', 'utf8'));
const hut = CJ.joueurs['8483457'];
const REP = { carte: JSON.stringify({ ok: true, c: hut, meta: CJ.meta }), MTL: JSON.stringify({ ok: true, c: EQ.equipes.MTL, meta: EQ.meta }) };
let ko = 0; const ok = (c, s) => { if (!c) ko++; console.log((c ? 'ok    ' : 'ÉCHEC ') + s); };
(async () => {
  const b = await puppeteer.launch({ executablePath: '/usr/bin/google-chrome', headless: 'new', args: ['--no-sandbox'] }), p = await b.newPage();
  const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  await p.setViewport({ width: 390, height: 844, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
  await p.evaluateOnNewDocument(`window.__SNAPZ=${JSON.stringify(gz)};window.__SNAPZ2=window.__SNAPZ;window.__NOW=${Date.parse(JSON.parse(t).updated.replace(' ', 'T') + ':00-05:00')};
    window.__REP=${JSON.stringify(REP)};window.__ASKED=[];
    window.__REPLY=(n,a)=>{ if(n==='carteJoueur'){__ASKED.push(n+':'+a[0]);return __REP.carte;} if(n==='getTeamCard'){__ASKED.push(n+':'+a[0]);return __REP[a[0]]||JSON.stringify({ok:false,err:'test : seule MTL servie'});} };`);
  await p.evaluateOnNewDocument(fs.readFileSync(path.join(__dirname, 'stub_cartes.js'), 'utf8'));
  await p.goto('file://' + path.resolve(HTML)); await new Promise(r => setTimeout(r, 3000));
  const shot = async n => { await new Promise(r => setTimeout(r, 400)); await p.screenshot({ path: path.join(CAP, n + '.jpg'), type: 'jpeg', quality: 80 }); };
  const tap = async el => { const bx = await el.boundingBox(); await p.touchscreen.tap(bx.x + bx.width / 2, bx.y + bx.height / 2); };
  await p.evaluate(() => setTab('week')); await shot('semaine');
  await p.evaluate(() => setTab('todo')); await new Promise(r => setTimeout(r, 1500)); await shot('que_faire');
  // une équipe LNH « MTL » : cherchée dans les pages principales, touchée comme au doigt
  let where = null;
  for (const tab of ['team', 'week', 'todo', 'waivers', 'search']) {
    await p.evaluate(tb => { if (tb === 'search') SQ = 'MTL'; setTab(tb); }, tab); await new Promise(r => setTimeout(r, 500));
    const h = await p.evaluateHandle(() => [...document.querySelectorAll('#view .pos, #view [data-nhl]')].find(x => /\bMTL\b/.test(x.textContent) || x.dataset.nhl === 'MTL') || null);
    const el = h.asElement(); if (!el) continue;
    await el.scrollIntoView(); where = tab + ' « ' + (await p.evaluate(x => x.textContent.trim(), el)) + ' »'; await tap(el); break;
  }
  await new Promise(r => setTimeout(r, 800));
  const tc = await p.evaluate(() => { const m = document.getElementById('lemod'); return { on: !!(m && m.classList.contains('on')), txt: m ? m.innerText.slice(0, 4000) : '', asked: __ASKED.slice(), tcOn: document.body.classList.contains('tc-on'), ps: document.getElementById('ps').classList.contains('on') }; });
  ok(where && tc.on && tc.asked.includes('getTeamCard:MTL') && /Ses gardiens/.test(tc.txt) && /Fowler/.test(tc.txt) && !tc.ps, 'toucher une équipe (' + where + ') ouvre la carte d’équipe MTL (getTeamCard:MTL, « Ses gardiens », Fowler), pas la fiche joueur ; tc-on=' + tc.tcOn);
  await shot('carte_equipe_mtl');
  await p.evaluate(() => { const m = document.querySelector('#lemod'); if (m) m.scrollTop = 1e6; }); await shot('carte_equipe_mtl_bas');
  await p.evaluate(() => { const x = document.querySelector('#lemod .le-x'); if (x) x.click(); }); await new Promise(r => setTimeout(r, 300));
  ok(await p.evaluate(() => !!document.getElementById('lemod') && !document.getElementById('lemod').classList.contains('on')), 'bouton ✕ ferme la carte d’équipe');
  // fiche de Lane Hutson puis « 🃏 Carte »
  // recherche « Hutson », puis toucher son nom (comme au doigt)
  await p.evaluate(() => { SQ = 'Hutson'; setTab('search'); }); await new Promise(r => setTimeout(r, 500));
  const pn = (await p.evaluateHandle(() => [...document.querySelectorAll('#view [data-pi], #view [data-pn]')].find(x => x.textContent.trim() === 'Lane Hutson') || null)).asElement();
  ok(!!pn, 'Chercher « Hutson » : nom touchable');
  if (pn) await tap(pn); else await p.evaluate(() => openSheet(playerIndex().by['Lane Hutson']));
  await new Promise(r => setTimeout(r, 900));   // nouvelles et matchs reçus → la fiche se redessine
  await p.evaluate(() => { const b = [...document.querySelectorAll('#psmode button')].find(x => /saison/.test(x.textContent)); if (b) b.click(); }); await new Promise(r => setTimeout(r, 300));
  const btn = (await p.evaluateHandle(() => [...document.querySelectorAll('#psheet button')].find(x => /Carte/.test(x.textContent)) || null)).asElement();
  ok(!!btn, 'fiche de Lane Hutson : bouton « 🃏 Carte » toujours là après les redessins (nouvelles, matchs, « Par saison »)');
  if (btn) { await tap(btn); await new Promise(r => setTimeout(r, 800)); }
  const pc = await p.evaluate(() => { const m = document.getElementById('lcmod'); return { on: !!(m && m.classList.contains('on')), txt: m ? m.innerText : '', asked: __ASKED.slice() }; });
  ok(pc.on && /Hors système/.test(pc.txt) && /hutson/i.test(pc.txt), 'carte de Lane Hutson ouverte, avec « Hors système » (' + ((pc.txt.match(/Hors système : [^\n.]*/) || [''])[0]) + ')');
  await shot('carte_hutson');
  const hsb = await p.evaluate(() => { const m = document.getElementById('lcmod'), k = m.querySelector('.lc-tus button[data-k="defense"]'); if (k) { k.scrollIntoView({ block: 'start' }); k.click(); }
    const x = m.querySelector('.lc-hsb'); if (x) { x.scrollIntoView({ block: 'center' }); } return { petit: k ? k.innerText.replace(/\s+/g, ' ') : null, encadre: x ? x.innerText.slice(0, 120) : null }; });
  ok(hsb.petit && /Hors système/.test(hsb.petit) && hsb.encadre, 'case Défense (contexte) : « ' + hsb.petit + ' » ; encadré après toucher : « ' + hsb.encadre + '… »');
  await shot('carte_hutson_hors_systeme');
  await p.evaluate(() => { document.getElementById('lcmod').classList.remove('on'); document.getElementById('ps').classList.remove('on'); SQ = ''; setTab('plus'); });
  await new Promise(r => setTimeout(r, 400));
  const plus = await p.evaluate(() => document.querySelectorAll('#view .plus-it').length);
  ok(plus === 7, 'menu Plus (avec « Cartes », 29 déc.) : ' + plus + ' entrées'); await shot('menu_plus');
  // débordement horizontal (défaut d'affichage) sur chaque écran capturé
  const wide = await p.evaluate(() => document.documentElement.scrollWidth);
  ok(wide <= 390, 'pas de défilement horizontal (largeur du document ' + wide + ' px)');
  ok(!errs.length, 'aucune erreur JavaScript' + (errs.length ? ' : ' + errs.slice(0, 3).join(' | ') : ''));
  console.log(ko ? ko + ' ÉCHEC(S)' : 'RÉSULTAT : OK'); await b.close(); process.exit(ko ? 1 : 0);
})();
