"""Verifie les journaux reconstruits contre les journaux officiels par joueur (api-web /v1/player/<id>/game-log/<saison>/2).
Usage : verif_logs.py <saison> [n_matchs=20]. Tous les patineurs des n matchs tires au hasard."""
import json, sys, random, time, urllib.request, pandas as pd
from concurrent.futures import ThreadPoolExecutor
y = int(sys.argv[1]); n = int(sys.argv[2]) if len(sys.argv) > 2 else 20; L = '/home/claude/lab/raw/'
S = pd.DataFrame(json.load(open(f'{L}skater_summary_{y}{y+1}.json')))
random.seed(y); G = random.sample(sorted(S.gameId.unique()), n); sub = S[S.gameId.isin(G)]
def get(u):
    for k in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=40) as r: return json.load(r)
        except Exception: time.sleep(2 * (k + 1))
    return {}
def gl(p): return p, get(f'https://api-web.nhle.com/v1/player/{p}/game-log/{y}{y+1}/2').get('gameLog', [])
with ThreadPoolExecutor(8) as ex: O = dict(ex.map(gl, sorted(sub.playerId.unique())))
rows = []
for _, r in sub.iterrows():
    o = next((x for x in O[r.playerId] if x['gameId'] == r.gameId), None)
    if o is None: rows.append(dict(manque=1)); continue
    m, s_ = o['toi'].split(':')
    rows.append(dict(manque=0, g=r.goals == o['goals'], a=r.assists == o['assists'], ppp=r.ppPoints == o['powerPlayPoints'],
                     shp=r.shPoints == o['shorthandedPoints'], sog=r.shots == o['shots'], toi=abs(r.timeOnIcePerGame - (int(m) * 60 + int(s_))) <= 1,
                     ppg=r.powerPlayGoals_box == o['powerPlayGoals']))
D = pd.DataFrame(rows); print(y, n, 'matchs,', len(D), 'lignes joueur-match, sans journal officiel :', int(D.manque.sum()))
print('taux d\'accord :', D[D.manque == 0].drop(columns='manque').mean().round(4).to_dict())
bad = [(r.gameId, r.playerId, r.ppPoints, r.shPoints) for (_, r), d in zip(sub.iterrows(), rows) if d.get('manque') == 0 and not (d['ppp'] and d['shp'])]
print('desaccords PPP/SHP (match, joueur, ppp, shp) :', bad[:10])
