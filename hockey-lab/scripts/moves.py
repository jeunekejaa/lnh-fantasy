"""Valeur des moves : (b) roster réel aligné automatiquement − (c) roster du lundi aligné automatiquement ; (a) = FP réels ESPN."""
import json, re, unicodedata, collections, pandas as pd, numpy as np
norm = lambda x: re.sub(r'[^a-z]', '', unicodedata.normalize('NFD', str(x)).encode('ascii', 'ignore').decode().lower())
S = pd.DataFrame(json.load(open('/home/claude/lab/raw/skater_summary_20262027.json'))).merge(pd.DataFrame(json.load(open('/home/claude/lab/raw/skater_realtime_20262027.json'))), on=['gameId', 'playerId'])
S['fp'] = 3 * S['goals'] + 2 * S['assists'] + .5 * S['ppPoints'] + .5 * S['shPoints'] + .2 * S['shots'] + .2 * S['hits'].fillna(0) + .4 * S['blockedShots'].fillna(0) + (S['goals'] >= 3)
S['k'] = S['skaterFullName'].map(norm); S['pos'] = np.where(S['positionCode'] == 'D', 'D', 'F')
G = pd.DataFrame(json.load(open('/home/claude/lab/raw/goalie_summary_20262027.json')))
for c in ['wins', 'goalsAgainst', 'saves', 'shutouts', 'otLosses']: G[c] = pd.to_numeric(G[c], errors='coerce').fillna(0)
G['fp'] = 3 * G['wins'] - G['goalsAgainst'] + .2 * G['saves'] + 3 * G['shutouts'] + G['otLosses']; G['k'] = G['goalieFullName'].map(norm); G['pos'] = 'G'
LOG = pd.concat([S[['k', 'gameDate', 'fp', 'pos']], G[['k', 'gameDate', 'fp', 'pos']]])
FP = {(k, d): f for k, d, f in zip(LOG['k'], LOG['gameDate'], LOG['fp'])}
POS = dict(zip(LOG['k'], LOG['pos']))
LOG = LOG.sort_values('gameDate')
def rate_before(day):   # FP/match de la saison avant ce jour (pour choisir l'alignement sans connaître l'avenir)
    x = LOG[LOG['gameDate'] < day].groupby('k')['fp'].agg(['mean', 'size']); return {k: (m * n + 1.8 * 5) / (n + 5) for k, m, n in zip(x.index, x['mean'], x['size'])}
def lineup(keys, day, rate):
    play = [k for k in keys if (k, day) in FP]
    by = lambda p: sorted([k for k in play if POS.get(k) == p], key=lambda k: -rate.get(k, 1.5))
    F, Dd, Gg = by('F'), by('D'), by('G')
    act = F[:10] + Dd[:6] + sorted(F[10:] + Dd[6:], key=lambda k: -rate.get(k, 1.5))[:2] + Gg[:2]
    return sum(FP[(k, day)] for k in act)
res = []
for per in range(1, 10):
    R = json.load(open(f'/home/claude/data/recap{per}.json')); days = R['days']; teams = R['teams']
    rate = rate_before(days[0]['d'])
    for tid, name in teams.items():
        d0 = days[0]['t'].get(tid, []); mon = [norm(n) for n, sl, f in d0 if sl != 8]
        a = b = c = 0; nmoves = set()
        for dd in days:
            ros = dd['t'].get(tid, []); keys = [norm(n) for n, sl, f in ros if sl != 8]
            a += sum(f for n, sl, f in ros if sl not in (7, 8) and f is not None)
            b += lineup(keys, dd['d'], rate); c += lineup(mon, dd['d'], rate)
            nmoves |= set(keys) - set(mon)
        res.append((per, name.strip(), round(a, 1), round(b, 1), round(c, 1), len(nmoves)))
X = pd.DataFrame(res, columns=['sem', 'équipe', 'réel ESPN', 'roster réel, aligné auto', 'roster du lundi, aligné auto', 'ajouts'])
X['valeur des moves'] = X['roster réel, aligné auto'] - X['roster du lundi, aligné auto']; X['alignements (réel − auto)'] = X['réel ESPN'] - X['roster réel, aligné auto']
me = X[X['équipe'].str.startswith('dans mon')]
print(me[['sem', 'ajouts', 'réel ESPN', 'roster du lundi, aligné auto', 'valeur des moves', 'alignements (réel − auto)']].to_string(index=False))
print('\nTOTAL par équipe (semaines 1 à 9, la 9 incomplète) :')
t = X.groupby('équipe')[['valeur des moves', 'alignements (réel − auto)', 'ajouts']].sum().sort_values('valeur des moves', ascending=False)
t['moves/sem.'] = (t['valeur des moves'] / 9).round(1); print(t.round(1).to_string())
X.to_pickle('/home/claude/lab/moves.pkl')
