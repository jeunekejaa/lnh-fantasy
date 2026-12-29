// Accroche des cartes d'équipes : sans openTeamCard rien ne se passe ; avec, toucher « C · MTL » ou une puce « vs TOR » l'appelle.
// node test_accroche.js <Interface.html> <instantané.json>
const fs = require('fs'), path = require('path'), zlib = require('zlib'), puppeteer = require('/opt/npm-tools/node_modules/puppeteer');
const [HTML, SNAP] = process.argv.slice(2), t = fs.readFileSync(SNAP, 'utf8'), gz = zlib.gzipSync(Buffer.from(t)).toString('base64');
(async () => {
  const b = await puppeteer.launch({ executablePath: '/usr/bin/google-chrome', headless: 'new', args: ['--no-sandbox'] }), p = await b.newPage();
  await p.setViewport({ width: 390, height: 844, isMobile: true, hasTouch: true });
  await p.evaluateOnNewDocument(`window.__SNAPZ=${JSON.stringify(gz)};window.__SNAPZ2=window.__SNAPZ;window.__NOW=${Date.parse(JSON.parse(t).updated.replace(' ', 'T') + ':00-05:00')};`);
  await p.evaluateOnNewDocument(fs.readFileSync(path.join(__dirname, 'stub.js'), 'utf8'));
  await p.goto('file://' + path.resolve(HTML)); await new Promise(r => setTimeout(r, 2500));
  const r = await p.evaluate(async () => {
    const fr = () => new Promise(r => setTimeout(r, 300)), out = {};
    setTab('team'); await fr();
    const pos = [...document.querySelectorAll('#view .pos')].find(x => /\b[A-Z]{3}\b/.test(x.textContent));
    const before = document.getElementById('view').innerHTML; pos.click(); await fr();
    out.sans = { tab: TAB, sheetOpen: document.getElementById('ps').classList.contains('on'), viewSame: document.getElementById('view').innerHTML === before };
    const got = []; window.openTeamCard = abr => got.push(abr); render(); await fr();
    const pos2 = [...document.querySelectorAll('#view .pos')].find(x => /\b[A-Z]{3}\b/.test(x.textContent));
    pos2.click(); out.avec = { appel: got.slice(), texte: pos2.textContent, souligne: document.body.classList.contains('tc-on') };
    const pn = document.querySelector('#view [data-pn]'); got.length = 0; if (pn) pn.click(); await fr();
    out.nomJoueur = { appelCarteEquipe: got.length, ficheOuverte: document.getElementById('ps').classList.contains('on') };
    return out;
  });
  console.log(JSON.stringify(r));
  const ok = !r.sans.sheetOpen && r.sans.viewSame && r.avec.appel.length === 1 && r.avec.texte.indexOf(r.avec.appel[0]) >= 0 && r.avec.souligne && r.nomJoueur.appelCarteEquipe === 0 && r.nomJoueur.ficheOuverte;
  console.log(ok ? 'RÉSULTAT : OK' : 'RÉSULTAT : ÉCHEC'); await b.close(); process.exit(ok ? 0 : 1);
})();
