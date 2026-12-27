"""v6 des gardiens : départs prévus × FP par départ. Validation chronologique stricte, saisons jugées 2016-17 à 2025-26.
G0 = méthode actuelle (FP des 3 saisons passées, 1 ; 0,5 ; 0,25, ramenés à une saison complète — départs et performance mélangés)
G1 = départs : historique pondéré · G2 = départs : arbres (historique + âge + concurrence + équipe) · G3 = G2 réparti par équipe (somme = matchs de l'équipe)
FP par départ (identique pour G1-G3) : FP par départ des 3 saisons passées, ramenés vers la moyenne de la ligue (k = 25 départs).
Univers : gardiens avec 1 départ ou plus cette saison, ou 20 départs ou plus l'an passé. Équipe d'avant-saison = équipe de son 1er match (connue après l'été), sinon celle de l'an passé."""
import json, numpy as np, pandas as pd, csv, re, unicodedata
from sklearn.ensemble import HistGradientBoostingRegressor as HGB
gl = pd.read_pickle('/home/claude/lab/gl.pkl'); gl = gl[gl.season <= 2025].sort_values(['gid', 'gameDate'])
gl['fp'] = 3 * gl.wins - gl.goalsAgainst + 0.2 * gl.saves + 3 * gl.shutouts + gl.otLosses
tg = pd.read_pickle('/home/claude/lab/tg.pkl'); GS = tg.groupby(['season', 'team']).size().groupby('season').median().to_dict()
B = json.load(open('/home/claude/lab/goalie_bios.json'))
S = gl.groupby(['season', 'gid']).agg(name=('goalieFullName', 'first'), gs=('gamesStarted', 'sum'), gp=('gameId', 'size'), fp=('fp', 'sum'),
                                     team_first=('team', 'first'), team_last=('team', 'last'), sa=('shotsAgainst', 'sum'), ga=('goalsAgainst', 'sum')).reset_index()
S['G'] = S.season.map(GS); S['gs82'] = S.gs / S.G * 82; S['fp82'] = S.fp / S.G * 82; S['fps'] = S.fp / S.gs.where(S.gs > 0)
rows = []
for s in range(2011, 2026):
    cur = S[S.season == s].set_index('gid'); ly = S[S.season == s - 1].set_index('gid')
    ids = set(cur.index) | set(ly[ly.gs >= 20].index)
    for g in ids:
        r = dict(season=s, gid=g, G=GS[s])
        r['gs'] = cur.gs.get(g, 0); r['fp'] = cur.fp.get(g, 0.0); r['team'] = cur.team_first.get(g, ly.team_last.get(g))
        r['name'] = cur.name.get(g, ly.name.get(g) if g in ly.index else '')
        for k in (1, 2, 3):
            h = S[(S.season == s - k) & (S.gid == g)]
            r[f'gs{k}'] = h.gs82.iloc[0] if len(h) else np.nan; r[f'fp{k}'] = h.fp82.iloc[0] if len(h) else np.nan
            r[f'fps{k}'] = h.fps.iloc[0] if len(h) else np.nan; r[f'n{k}'] = h.gs.iloc[0] if len(h) else 0
            r[f'sv{k}'] = (1 - h.ga.iloc[0] / h.sa.iloc[0]) if len(h) and h.sa.iloc[0] > 0 else np.nan
        b = (B.get(str(g)) or {}).get('b'); r['age'] = (s - int(b[:4]) - (1 if b[5:7] >= '09' else 0)) if b else np.nan
        r['pick'] = (B.get(str(g)) or {}).get('pick'); r['car'] = S[(S.gid == g) & (S.season < s)].gs.sum()
        rows.append(r)
X = pd.DataFrame(rows)
# concurrence dans l'équipe d'avant-saison : départs de l'an passé des autres gardiens de la même équipe
X['team_gs1'] = X.groupby(['season', 'team']).gs1.transform(lambda v: v.fillna(0).sum()); X['rivals1'] = X.team_gs1 - X.gs1.fillna(0)
X['rank1'] = X.groupby(['season', 'team']).gs1.rank(ascending=False, method='min').fillna(9); X['n_team'] = X.groupby(['season', 'team']).gid.transform('size')
X['rival_best'] = X.groupby(['season', 'team']).gs1.transform(lambda v: v.fillna(0).max()); X.loc[X.rank1 == 1, 'rival_best'] = X.groupby(['season', 'team']).gs1.transform(lambda v: v.fillna(0).nlargest(2).min() if len(v) > 1 else 0)
# le partant de l'an passé de cette équipe est-il parti ? (place libre)
top_ly = S.sort_values('gs', ascending=False).groupby(['season', 'team_last']).head(1)[['season', 'team_last', 'gid']]; top_ly['season'] += 1
X = X.merge(top_ly.rename(columns={'team_last': 'team', 'gid': 'starter_ly'}), on=['season', 'team'], how='left')
here = X.groupby(['season', 'team']).gid.apply(set).to_dict()
X['vacant'] = [0 if pd.isna(st) else int(st not in here.get((s, t), set())) for s, t, st in zip(X.season, X.team, X.starter_ly)]
w = np.array([1, .5, .25])
def wavg(cols, df):
    v = df[cols].values; m = ~np.isnan(v); return np.where(m.any(1), np.nansum(v * w, 1) / np.where(m.any(1), (m * w).sum(1), 1), np.nan)
X['g0'] = wavg(['fp1', 'fp2', 'fp3'], X); X['g0'] = X.g0.fillna(60.0) * X.G / 82
X['st_w'] = wavg(['gs1', 'gs2', 'gs3'], X)
num = sum(X[f'fps{k}'].fillna(0) * X[f'n{k}'] * wk for k, wk in zip((1, 2, 3), w)); den = sum(X[f'n{k}'] * wk for k, wk in zip((1, 2, 3), w))
FEAT = ['gs1', 'gs2', 'gs3', 'st_w', 'age', 'pick', 'car', 'rivals1', 'rank1', 'n_team', 'rival_best', 'vacant', 'sv1', 'sv2', 'fps1']
out = []
for s in range(2016, 2026):
    tr = X[(X.season < s) & (X.season != 2012)]; te = X[X.season == s].copy()
    lg = (tr[tr.season >= s - 3].fp.sum() / tr[tr.season >= s - 3].gs.sum())                       # FP moyen par départ (ligue, 3 saisons passées)
    tnum = sum(te[f'fps{k}'].fillna(0) * te[f'n{k}'] * wk for k, wk in zip((1, 2, 3), w)); tden = sum(te[f'n{k}'] * wk for k, wk in zip((1, 2, 3), w))
    te['fps_p'] = (tnum + 25 * lg) / (tden + 25)
    te['st1'] = (te.st_w.fillna(8.0) * te.G / 82).clip(0, te.G)
    m = HGB(max_iter=300, learning_rate=.04, max_leaf_nodes=15, min_samples_leaf=30, random_state=0)
    m.fit(tr[FEAT], tr.gs / tr.G); te['st2'] = np.clip(m.predict(te[FEAT]), 0, 1) * te.G
    tot = te.groupby('team').st2.transform('sum'); te['st3'] = np.where(tot > te.G * 1.02, te.st2 * te.G * 1.02 / tot, te.st2)   # une équipe ne peut pas dépasser ses matchs
    for k in ('1', '2', '3'): te['g' + k] = te['st' + k] * te.fps_p
    out.append(te)
R = pd.concat(out, ignore_index=True)
R['grp'] = np.where(R.n1 >= 50, 'n° 1 établi (50+ départs)', np.where(R.n1 >= 25, 'tandem (25-49)', 'auxiliaire / recrue (< 25)'))
print('gardiens-saisons :', len(R))
print('\n=== Départs : erreur moyenne (départs) ===')
for k, lab in (('st1', 'G1 historique'), ('st2', 'G2 arbres'), ('st3', 'G3 réparti par équipe')):
    print(f'  {lab:22s} tous {(R[k] - R.gs).abs().mean():5.2f} · ' + ' · '.join(f'{g} {(d[k] - d.gs).abs().mean():5.2f}' for g, d in R.groupby('grp')))
print('\n=== FP totaux de la saison : erreur moyenne ===')
for k, lab in (('g0', 'G0 actuel'), ('g1', 'G1'), ('g2', 'G2'), ('g3', 'G3')):
    wins = R.groupby('season').apply(lambda d: (d[k] - d.fp).abs().mean() < (d.g0 - d.fp).abs().mean()).sum()
    print(f'  {lab:10s} tous {(R[k] - R.fp).abs().mean():6.1f} · corr {R[k].corr(R.fp):.3f} · bat G0 {wins}/10 saisons · ' + ' · '.join(f'{g} {(d[k] - d.fp).abs().mean():5.1f}' for g, d in R.groupby('grp')))
# GAF (2021-2025)
def key(n): n = unicodedata.normalize('NFD', str(n)).encode('ascii', 'ignore').decode().lower(); return re.sub(r'[^a-z]', '', n)
exec(open('/home/claude/scripts/draft_g.py').read().split("def gload")[1].split("GG = ")[0].join(["def gload", ""]) if False else '')
import importlib.util
src = open('/home/claude/scripts/draft_g.py').read(); i = src.index('def gload'); j = src.index('gl = pd.read_pickle')
exec(src[i:j])
R['gaf'] = [GG.get(s, {}).get(key(n), np.nan) * (82 / 82) for s, n in zip(R.season, R.name)]
x = R[R.season >= 2021].dropna(subset=['gaf'])
print(f'\n=== 2021-2025, gardiens que GAF projette (n={len(x)}) : erreur FP totaux ===')
for k in ('g0', 'g2', 'g3', 'gaf'): print(f'  {k:4s} {(x[k] - x.fp).abs().mean():6.1f} · corr {x[k].corr(x.fp):.3f}')
for wg in (.25, .5): p = wg * x.gaf + (1 - wg) * x.g3; print(f'  {int(wg*100)} % GAF + G3 : {(p - x.fp).abs().mean():6.1f}')
print('\nPlus grosses erreurs de G3 :'); print(R.assign(e=(R.g3 - R.fp).abs()).nlargest(8, 'e')[['season', 'name', 'team', 'n1', 'gs', 'st3', 'fp', 'g0', 'g3', 'vacant']].round(0).to_string())
R.to_pickle('/home/claude/lab/goalie_v6.pkl')
