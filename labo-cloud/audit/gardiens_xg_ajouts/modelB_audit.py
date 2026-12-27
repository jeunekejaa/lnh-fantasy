"""Modèle B — FP fantasy de la SAISON SUIVANTE pour les espoirs (moins de 82 matchs LNH à la fin de la saison y). Validation chronologique stricte.
Univers : AHL/OHL/WHL/LHJMQ (tous, via HockeyTech) + toutes les autres ligues pour les joueurs repêchés ou passés par la LNH (fiches LNH : NCAA, KHL, SHL, Liiga, USHL…).
Saison y observée (ligue principale = plus de matchs) → cible : FP réels en y+1 (barème de la ligue), matchs LNH en y+1.
Rang de repêchage seulement s'il était connu (repêché en juin y ou avant). Cohorte y apprise sur les cohortes ≤ y − 1 (cible connue). Jugées : y = 2012 à 2024 (saisons cibles 2013-14 à 2025-26).
B0 âge + ligue + repêchage · B1 + production · B2 + progression, parcours et passé LNH · composantes : P(1+ match), P(40+ matchs)."""
import json, glob, re, unicodedata, numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor as HGBR, HistGradientBoostingClassifier as HGBC
def nk(s): s = unicodedata.normalize('NFD', str(s or '')).encode('ascii', 'ignore').decode().lower(); return re.sub(r'[^a-z]', '', s)
ALIAS = {'Sweden': 'SHL', 'SHL': 'SHL', 'SEL': 'SHL', 'Finland': 'Liiga', 'Liiga': 'Liiga', 'SM-liiga': 'Liiga', 'Russia': 'KHL', 'KHL': 'KHL', 'Rus-KHL': 'KHL',
         'NCAA': 'NCAA', 'WCHA': 'NCAA', 'H-East': 'NCAA', 'CCHA': 'NCAA', 'ECAC': 'NCAA', 'NCHC': 'NCAA', 'Big Ten': 'NCAA', 'Hockey East': 'NCAA', 'B1G': 'NCAA', 'Atlantic': 'NCAA',
         'CzRep': 'Tchéquie', 'Czechia': 'Tchéquie', 'Swiss': 'Suisse', 'NL': 'Suisse', 'Germany': 'DEL', 'DEL': 'DEL', 'Sweden-2': 'Allsv', 'HockeyAllsvenskan': 'Allsv',
         'Russia-2': 'VHL', 'VHL': 'VHL', 'USHL': 'USHL', 'ECHL': 'ECHL', 'Slovakia': 'Slovaquie', 'MHL': 'MHL', 'Swe-Jr.': 'Suède-jr', 'Fin-Jr.': 'Finlande-jr', 'BCHL': 'BCHL', 'USports': 'USports', 'EBEL': 'Autriche'}
HT = {'AHL', 'OHL', 'WHL', 'QMJHL'}
# --- HockeyTech (comme le modèle A)
src = open('/home/claude/lnh-fantasy/hockey-lab/scripts/modelA.py').read(); exec(src[:src.index("S['pts'] = S.g + S.a")])
ht = S[['person', 'year', 'lg', 'gp', 'g', 'a', 'pid', 'bd', 'pos']].copy()
# --- fiches LNH : autres ligues + passé LNH + repêchage
rows, nhl_rows, bio = [], [], {}
for f in glob.glob('/home/claude/lab/prospects/nhl/*.json'):
    d = json.load(open(f)); p = d['playerId']; bio[p] = (d.get('birthDate') or '', d.get('position') or '')
    for r in d.get('seasonTotals', []):
        if r.get('gameTypeId') != 2: continue
        y = int(str(r['season'])[:4]); la = r.get('leagueAbbrev')
        if la == 'NHL': continue
        if la in HT or (r.get('gamesPlayed') or 0) < 5: continue
        rows.append(dict(person='n' + str(p), year=y, lg=ALIAS.get(la, 'autre'), gp=r.get('gamesPlayed') or 0, g=r.get('goals') or 0, a=r.get('assists') or 0, pid=p, bd=bio[p][0], pos=bio[p][1]))
ot = pd.DataFrame(rows).groupby(['person', 'year', 'lg'], as_index=False).agg(gp=('gp', 'sum'), g=('g', 'sum'), a=('a', 'sum'), pid=('pid', 'first'), bd=('bd', 'first'), pos=('pos', 'first'))
A = pd.concat([ht, ot], ignore_index=True); A = A[(A.gp > 0) & (A.pos != 'G') & (A.year <= 2024)]
A = A.sort_values(['person', 'year', 'gp'], ascending=[True, True, False])
Y = A.groupby(['person', 'year']).agg(lg=('lg', 'first'), gp=('gp', 'first'), g=('g', 'first'), a=('a', 'first'), pid=('pid', 'first'), bd=('bd', 'first'), pos=('pos', 'first'), n_lg=('lg', 'nunique')).reset_index()
ahl = A[A.lg == 'AHL'].groupby(['person', 'year']).gp.sum().rename('ahl_gp'); Y = Y.merge(ahl, on=['person', 'year'], how='left').fillna({'ahl_gp': 0})
Y['ppg'] = (Y.g + Y.a) / Y.gp; Y['gpg'] = Y.g / Y.gp; Y['apg'] = Y.a / Y.gp
Y['age'] = (pd.to_datetime((Y.year + 1).astype(str) + '-01-01') - pd.to_datetime(Y.bd, errors='coerce')).dt.days / 365.25
Y['D'] = Y.pos.isin(['D', 'LD', 'RD']).astype(int)
Y = Y.sort_values(['person', 'year']); g = Y.groupby('person')
Y['ppg_prev'] = g.ppg.shift(1); Y['lg_prev'] = g.lg.shift(1)
Y['d_ppg'] = np.where((Y.lg_prev == Y.lg) & (g.year.shift(1) == Y.year - 1), Y.ppg - Y.ppg_prev, np.nan)
Y['n_pro'] = g.ahl_gp.transform(lambda x: (x > 0).cumsum()); Y['n_seas'] = g.cumcount() + 1
# LNH : FP et matchs par saison (barème de la ligue, journaux de matchs 2010+), carrière LNH (fiches)
sk = pd.read_pickle('/home/claude/lab/sk.pkl'); NF = sk.groupby(['pid', 'season']).agg(nfp=('fp', 'sum'), ngp=('gameId', 'size'))
nfp = NF.nfp.to_dict(); ngp = NF.ngp.to_dict()
pidf = lambda p: int(p) if pd.notna(p) else None
Y['fp_next'] = [nfp.get((pidf(p), y + 1), 0.0) if pidf(p) else 0.0 for p, y in zip(Y.pid, Y.year)]
Y['gp_next'] = [ngp.get((pidf(p), y + 1), 0) if pidf(p) else 0 for p, y in zip(Y.pid, Y.year)]
Y['nhl_todate'] = [nhl_between(p, 1900, y) for p, y in zip(Y.pid, Y.year)]
Y['nhl_fp_todate'] = [sum(v for (q, s), v in [] ) for _ in range(len(Y))] if False else 0.0
cum = NF.reset_index().sort_values('season'); cum['cfp'] = cum.groupby('pid').nfp.cumsum(); cum['cgp'] = cum.groupby('pid').ngp.cumsum()
cf_ = {(p, s): (a, b) for p, s, a, b in zip(cum.pid, cum.season, cum.cfp, cum.cgp)}
def lastcum(p, y):
    if not pidf(p): return (0.0, 0)
    for s in range(y, 2009, -1):
        if (pidf(p), s) in cf_: return cf_[(pidf(p), s)]
    return (0.0, 0)
cc = [lastcum(p, y) for p, y in zip(Y.pid, Y.year)]
Y['nhl_fpg'] = [a / b if b else np.nan for a, b in cc]
dk = [draft.get(pidf(p)) if pidf(p) else None for p in Y.pid]
Y['pick'] = [d[1] if d and d[0] <= y else np.nan for d, y in zip(dk, Y.year)]; Y['log_pick'] = np.log(Y.pick)
Y['drafted_known'] = Y.pick.notna().astype(int); Y['passed_over'] = ((Y.pick.isna()) & (Y.age >= 19.5)).astype(int)
LGS = sorted(Y.lg.unique()); Y['lgc'] = Y.lg.map({l: i for i, l in enumerate(LGS)})
Y = Y[(Y.nhl_todate < 82) & Y.age.between(16, 30) & (Y.year >= 2010)]
_tot = sk.groupby(['season', 'pid']).fp.sum().reset_index(); _TH = {t: d.fp.nlargest(228).min() for t, d in _tot.groupby('season')}
Y['rel'] = (Y.fp_next >= (Y.year + 1).map(_TH)).astype(int)
Y['play'] = (Y.gp_next >= 1).astype(int); Y['g40'] = (Y.gp_next >= 40).astype(int)
print('observations :', len(Y), '· personnes :', Y.person.nunique(), '· ligues :', len(LGS))
print('saison suivante : 1+ match LNH', f'{Y.play.mean():.1%}', '· 40+ matchs', f'{Y.g40.mean():.1%}', '· FP moyens', f'{Y.fp_next.mean():.1f}')
F0 = ['age', 'D', 'lgc', 'log_pick', 'drafted_known', 'passed_over']; F1 = F0 + ['gp', 'ppg', 'gpg', 'apg']
F2 = F1 + ['ppg_prev', 'd_ppg', 'n_pro', 'n_seas', 'ahl_gp', 'n_lg', 'nhl_todate', 'nhl_fpg']
def reg(): return HGBR(loss='poisson', max_iter=400, learning_rate=.04, max_leaf_nodes=15, min_samples_leaf=40, l2_regularization=1.0, categorical_features=[2], random_state=0)
def clf(): return HGBC(max_iter=300, learning_rate=.04, max_leaf_nodes=15, min_samples_leaf=40, l2_regularization=1.0, categorical_features=[2], random_state=0)
out = []
for y in range(2012, 2025):
    tr = Y[Y.year <= y - 1]; te = Y[Y.year == y].copy()
    for nm, F in (('B0', F0), ('B1', F1), ('B2', F2)): te[nm] = reg().fit(tr[F], tr.fp_next).predict(te[F])
    te['p_play'] = clf().fit(tr[F2], tr.play).predict_proba(te[F2])[:, 1]; te['p_g40'] = clf().fit(tr[F2], tr.g40).predict_proba(te[F2])[:, 1]; te['p_rel'] = clf().fit(tr[F2], tr.rel).predict_proba(te[F2])[:, 1]
    te['fp_if_rel'] = tr[tr.rel == 1].fp_next.mean()
    tq = tr[tr.gp_next >= 10]; te['fpg_if'] = HGBR(max_iter=300, learning_rate=.04, max_leaf_nodes=15, min_samples_leaf=40, l2_regularization=1.0, categorical_features=[2], random_state=0).fit(tq[F2], tq.fp_next / tq.gp_next).predict(te[F2])
    out.append(te); print(y, flush=True)
R = pd.concat(out, ignore_index=True); R.to_pickle('/home/claude/labo-cloud-wt/labo-cloud/audit/gardiens_xg_ajouts/wsim/modelB.pkl')
