"""Backtest des chances de victoire, soir par soir, semaines 1 à 9.
Pour chaque duel et chaque soir k : score réel jusqu'à k ; pour les soirs restants, l'alignement du soir k (roster figé, aligné
automatiquement selon qui joue), projections = FP/match de la saison AVANT le soir k+1 (ramenées vers la moyenne).
Chances = Φ((écart + μA − μB) / σ), σ² = Σ variance par match + (s × matchs du joueur)² (comme l'app).
"""
import json, re, unicodedata, math, collections, datetime as dt
import numpy as np, pandas as pd
norm = lambda x: re.sub(r'[^a-z]', '', unicodedata.normalize('NFD', str(x)).encode('ascii', 'ignore').decode().lower())
RAW = '/home/claude/lab/raw'
S = pd.DataFrame(json.load(open(f'{RAW}/skater_summary_20262027.json'))).merge(pd.DataFrame(json.load(open(f'{RAW}/skater_realtime_20262027.json'))), on=['gameId', 'playerId'])
S['fp'] = 3 * S['goals'] + 2 * S['assists'] + .5 * S['ppPoints'] + .5 * S['shPoints'] + .2 * S['shots'] + .2 * S['hits'].fillna(0) + .4 * S['blockedShots'].fillna(0) + (S['goals'] >= 3)
S['k'] = S['skaterFullName'].map(norm); S['pos'] = np.where(S['positionCode'] == 'D', 'D', 'F'); S['team'] = S['teamAbbrev']
G = pd.DataFrame(json.load(open(f'{RAW}/goalie_summary_20262027.json')))
for c in ['wins', 'goalsAgainst', 'saves', 'shutouts', 'otLosses', 'gamesStarted']: G[c] = pd.to_numeric(G[c], errors='coerce').fillna(0)
G['fp'] = 3 * G['wins'] - G['goalsAgainst'] + .2 * G['saves'] + 3 * G['shutouts'] + G['otLosses']; G['k'] = G['goalieFullName'].map(norm); G['pos'] = 'G'; G['team'] = G['teamAbbrev']
LOG = pd.concat([S[['k', 'gameDate', 'fp', 'pos', 'team']], G[['k', 'gameDate', 'fp', 'pos', 'team', 'gamesStarted']]]).sort_values('gameDate')
POS = LOG.groupby('k')['pos'].first().to_dict()
TEAM_DAYS = collections.defaultdict(set)
for t, d in zip(LOG['team'], LOG['gameDate']): TEAM_DAYS[t].add(d)
def team_of(k, day):   # équipe la plus récente du joueur avant ce jour
    x = LOG[(LOG['k'] == k) & (LOG['gameDate'] <= day)]
    return x['team'].iloc[-1] if len(x) else (LOG[LOG['k'] == k]['team'].iloc[0] if (LOG['k'] == k).any() else None)
TEAMC = {}
def tm(k, day):
    key = (k, day[:7]);  # approximation : équipe du mois
    if key not in TEAMC: TEAMC[key] = team_of(k, day)
    return TEAMC[key]
def proj(day):
    """FP/match (patineurs) ou FP attendus par match de l'équipe (gardiens : FP/départ × part des départs), avant `day`."""
    x = LOG[LOG['gameDate'] < day]; sk = x[x['pos'] != 'G'].groupby('k')['fp'].agg(['sum', 'size'])
    out = {k: (s + 10 * 1.8) / (n + 10) for k, s, n in zip(sk.index, sk['sum'], sk['size'])}
    g = x[x['pos'] == 'G']; st = g[g['gamesStarted'] == 1]
    fps = st.groupby('k')['fp'].agg(['sum', 'size']); tg = x[x['pos'] != 'G'].groupby('team')['gameDate'].nunique()
    for k, s, n in zip(fps.index, fps['sum'], fps['size']):
        t = st[st['k'] == k]['team'].iloc[-1]; share = min(1, n / max(1, tg.get(t, n)))
        out[k] = ((s + 3 * 3.5) / (n + 3), share)
    return out
def lineup_exp(keys, day, P):
    """Alignement auto du soir (F10, D6, UTIL2, G2) parmi les joueurs dont l'équipe joue ; retourne (moyenne, variance par match, nb)."""
    play = [k for k in keys if tm(k, day) and day in TEAM_DAYS[tm(k, day)]]
    val = lambda k: (P.get(k, (3.0, .3))[0] * P.get(k, (3.0, .3))[1]) if POS.get(k) == 'G' else P.get(k, 1.6)
    by = lambda p: sorted([k for k in play if POS.get(k) == p], key=lambda k: -val(k))
    F, Dd, Gg = by('F'), by('D'), by('G')
    act = F[:10] + Dd[:6] + sorted(F[10:] + Dd[6:], key=lambda k: -val(k))[:2]
    mean = sum(val(k) for k in act); var_sk = len(act); gl = []
    for k in Gg[:2]:
        m, sh = P.get(k, (3.0, .3)); mean += m * sh; gl.append((m, sh))
    return mean, act, gl
rows = []
for per in range(1, 10):
    R = json.load(open(f'/home/claude/data/recap{per}.json')); days = R['days']
    for g in R['games']:
        a, b = str(g['a']), str(g['b']); fin = g['pa'] - g['pb']
        if g.get('w') not in ('HOME', 'AWAY') or abs(fin) < 1e-9: continue
        win_a = fin > 0; la = lb = 0
        for k in range(len(days)):       # après le soir k (k = −1 : avant la semaine)
            if k >= 0:
                la += sum(f for n, sl, f in days[k]['t'].get(a, []) if sl not in (7, 8) and f is not None)
                lb += sum(f for n, sl, f in days[k]['t'].get(b, []) if sl not in (7, 8) and f is not None)
            if k == len(days) - 1: break
            nxt = days[k + 1]['d']; P = PROJ.get(nxt) if 'PROJ' in globals() else None
            rows.append(dict(per=per, k=k + 1, n=len(days), a=a, b=b, lead=la - lb, win=win_a, day=nxt,
                             ra=[norm(x[0]) for x in days[k]['t'].get(a, []) if x[1] != 8], rb=[norm(x[0]) for x in days[k]['t'].get(b, []) if x[1] != 8],
                             rest=[d['d'] for d in days[k + 1:]]))
        # avant le 1er soir (lundi matin)
        rows.append(dict(per=per, k=0, n=len(days), a=a, b=b, lead=0.0, win=win_a, day=days[0]['d'],
                         ra=[norm(x[0]) for x in days[0]['t'].get(a, []) if x[1] != 8], rb=[norm(x[0]) for x in days[0]['t'].get(b, []) if x[1] != 8],
                         rest=[d['d'] for d in days]))
print('situations', len(rows), flush=True)
PC = {}
feat = []
for r in rows:
    if r['day'] not in PC: PC[r['day']] = proj(r['day'])
    P = PC[r['day']]
    out = {}
    for side in ('a', 'b'):
        mu = 0; nsk = collections.Counter(); gv = []
        for d in r['rest']:
            m, act, gl = lineup_exp(r['r' + side], d, P); mu += m
            for k in act: nsk[k] += 1
            gv += gl
        out[side] = (mu, nsk, gv)
    feat.append((r, out))
print('projections faites', flush=True)
def predict(fe, vsk, s, vg):
    r, o = fe; mu = r['lead'] + o['a'][0] - o['b'][0]; var = 0
    for side in ('a', 'b'):
        _, nsk, gv = o[side]
        var += sum(vsk * n + (s * n) ** 2 for n in nsk.values())
        var += sum(sh * (vg + m * m) - (sh * m) ** 2 for m, sh in gv)
    sd = math.sqrt(max(var, 1e-6)); return 0.5 * (1 + math.erf(mu / sd / math.sqrt(2)))
y = np.array([fe[0]['win'] for fe in feat]); K = np.array([fe[0]['k'] for fe in feat]); W = np.array([fe[0]['per'] for fe in feat])
def brier(params, mask=None):
    p = np.array([predict(fe, *params) for fe in feat]); m = np.ones(len(p), bool) if mask is None else mask
    return np.mean((p[m] - y[m]) ** 2), p
grid = [(v, s, g) for v in (4, 6, 9, 13) for s in (0.0, 0.3, 0.6, 1.0) for g in (8, 14, 20)]
tab = {th: brier(th)[1] for th in grid}
# réglage hors échantillon : chaque semaine prédite avec le réglage choisi sur les 8 autres
P_oos = np.zeros(len(y))
for w in range(1, 10):
    m = W != w; best = min(grid, key=lambda th: np.mean((tab[th][m] - y[m]) ** 2)); P_oos[W == w] = tab[best][W == w]
full = min(grid, key=lambda th: np.mean((tab[th] - y) ** 2)); print('meilleur réglage (tout) : variance/match patineur', full[0], '· erreur de modèle s', full[1], '· variance gardien', full[2])
# réglage « app actuelle » approximatif : variance ≈ 6,5/match, s ≈ 0,35, gardien 14
app = (6.6, 0.0, 14); P_app = np.array([predict(fe, *app) for fe in feat])
print('\nBrier par soir (plus bas = mieux) — semaines de 7 jours :')
print(' soir   n   app-like  réglé(hors éch.)  le meneur gagne')
lab = ['avant lun', 'après lun', 'après mar', 'après mer', 'après jeu', 'après ven', 'après sam']
for k in range(0, 7):
    m = (K == k) & (np.array([fe[0]['n'] for fe in feat]) == 7)
    if m.sum(): print(f' {lab[k]:10s} {m.sum():3d}   {np.mean((P_app[m] - y[m]) ** 2):.3f}     {np.mean((P_oos[m] - y[m]) ** 2):.3f}')
print(f' TOUT       {len(y)}   {np.mean((P_app - y) ** 2):.3f}     {np.mean((P_oos - y) ** 2):.3f}')
print('\ncalibration (réglé, hors échantillon) :')
for lo, hi in [(0, .1), (.1, .3), (.3, .5), (.5, .7), (.7, .9), (.9, 1.01)]:
    m = (P_oos >= lo) & (P_oos < hi)
    if m.sum(): print(f'  prévu {lo:.0%}-{hi:.0%} : n={m.sum():3d} · prévu {P_oos[m].mean():.0%} · gagné {y[m].mean():.0%}')
print('\ncalibration (app-like) :')
for lo, hi in [(0, .1), (.1, .3), (.3, .5), (.5, .7), (.7, .9), (.9, 1.01)]:
    m = (P_app >= lo) & (P_app < hi)
    if m.sum(): print(f'  prévu {lo:.0%}-{hi:.0%} : n={m.sum():3d} · prévu {P_app[m].mean():.0%} · gagné {y[m].mean():.0%}')
json.dump({'full': full}, open('/home/claude/lab/duel_bt.json', 'w'))
m = (K == 4) & (np.array([fe[0]['n'] for fe in feat]) == 7)
print(f"\naprès jeudi : le favori de l'app gagne {np.mean((P_app[m] > .5) == y[m]):.0%} (n={m.sum()}) · le meneur au score gagne {np.mean([(fe[0]['lead'] > 0) == fe[0]['win'] for fe, mm in zip(feat, m) if mm and fe[0]['lead'] != 0]):.0%}")
for lo, hi in [(.5, .7), (.7, .9), (.9, 1.01)]:
    q = m & (np.maximum(P_app, 1 - P_app) >= lo) & (np.maximum(P_app, 1 - P_app) < hi)
    if q.sum(): print(f"  favori à {lo:.0%}-{hi:.0%} : n={q.sum()} · il gagne {np.mean((P_app[q] > .5) == y[q]):.0%}")
