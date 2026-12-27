const fs = require('fs'), src = fs.readFileSync('/home/claude/lnh-fantasy/src/App.gs', 'utf8');
eval(src.slice(src.indexOf('function iceGame_('), src.indexOf('function round_(')));
eval(src.slice(src.indexOf('function iceOk_('), src.indexOf('// Nombre de matchs consécutifs')));
const dir = '/home/claude/lab/pre', out = ['y,gid,team,pid,toi,pp,tpp,ok,g,a,sog'];
for (const f of fs.readdirSync(dir)) {
  const j = JSON.parse(fs.readFileSync(dir + '/' + f)); const gid = f.replace('.json', '');
  const box = {}; ['awayTeam', 'homeTeam'].forEach(s => { const t = j.box && j.box[s]; if (!t) return; ['forwards', 'defense'].forEach(k => (t[k] || []).forEach(p => { box[p.playerId] = p; })); });
  let G = null; try { if (j.sh.length) G = iceGame_(j.sh, j.pbp); } catch (e) { G = null; }
  const ok = G ? iceOk_(G) : false;
  if (G) Object.keys(G.teams).forEach(t => { const T = G.teams[t]; Object.keys(T.p).forEach(pid => { const r = T.p[pid], b = box[pid] || {}; out.push([j.y, gid, t, pid, r[0], r[1], T.pp, ok ? 1 : 0, b.goals || 0, b.assists || 0, b.sog || 0].join(',')); }); });
  else Object.keys(box).forEach(pid => { const b = box[pid], m = String(b.toi || '0:0').split(':'); out.push([j.y, gid, '', pid, (+m[0]) * 60 + (+m[1]), '', '', 0, b.goals || 0, b.assists || 0, b.sog || 0].join(',')); });
}
fs.writeFileSync('/home/claude/lab/pre_players.csv', out.join('\n')); console.log('lignes', out.length - 1);
