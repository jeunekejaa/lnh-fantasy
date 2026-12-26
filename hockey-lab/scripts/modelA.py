"""Modèle A — probabilité de devenir régulier dans la LNH. Validation chronologique stricte.
Univers : patineurs de l'AHL, OHL, WHL, LHJMQ (HockeyTech), une observation par joueur et par saison y, « à la fin de la saison y » (avant le repêchage de juin).
Exclus : joueurs déjà établis (82 matchs LNH ou plus avant la fin de la saison y), gardiens.
Cible : matchs LNH dans les 5 saisons suivantes (y+1 à y+5) ≥ 82 (R82), ≥ 164 (R164, principale), ≥ 246 (R246).
Rang de repêchage utilisé seulement s'il était connu (repêché en juin y ou avant). Cohortes jugées 2008 à 2020 ; chaque cohorte y apprend seulement
sur les cohortes y' ≤ y − 5 (dont le résultat était connu au moment de projeter).
A0 taux moyen · A1 âge + ligue + repêchage · A2 + production · A3 + progression et parcours (logistique régularisée) · A3a arbres."""
import json, glob, re, unicodedata, numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.ensemble import HistGradientBoostingClassifier as HGBC
from sklearn.metrics import roc_auc_score, average_precision_score
def nk(s): s = unicodedata.normalize('NFD', str(s or '')).encode('ascii', 'ignore').decode().lower(); return re.sub(r'[^a-z]', '', s)
Pp = pd.read_pickle('/home/claude/lab/prospects/ht_players.pkl'); S = pd.read_pickle('/home/claude/lab/prospects/ht_stats.pkl'); L = pd.read_pickle('/home/claude/lab/prospects/links.pkl')
Pp = Pp[Pp.bd_ok & (Pp.pos != 'G')].merge(L, on=['lg', 'hid'], how='left')
Pp['person'] = np.where(Pp.pid.notna(), 'n' + Pp.pid.astype('Int64').astype(str), Pp.k_ln + '|' + Pp.bd)
# un même humain relié à la LNH dans une ligue mais pas dans l'autre : on propage l'identifiant par nom + naissance
key2pid = Pp.dropna(subset=['pid']).assign(k=lambda d: d.k_ln + '|' + d.bd).groupby('k').pid.first()
Pp['pid'] = Pp.pid.fillna((Pp.k_ln + '|' + Pp.bd).map(key2pid)); Pp['person'] = np.where(Pp.pid.notna(), 'n' + Pp.pid.astype('Int64').astype(str), Pp.k_ln + '|' + Pp.bd)
S = S.merge(Pp[['lg', 'hid', 'person', 'pid', 'bd', 'pos']], on=['lg', 'hid'])
S = S[S.year <= 2025].groupby(['person', 'year', 'lg'], as_index=False).agg(gp=('gp', 'sum'), g=('g', 'sum'), a=('a', 'sum'), ppg=('ppg', 'sum'), pid=('pid', 'first'), bd=('bd', 'first'), pos=('pos', 'first'))
S = S[S.gp > 0]
# LNH : matchs par saison et repêchage (fiches LNH)
nhl, draft = [], {}
for f in glob.glob('/home/claude/lab/prospects/nhl/*.json'):
    d = json.load(open(f)); dd = d.get('draftDetails') or {}
    if dd.get('year'): draft[d['playerId']] = (dd['year'], dd.get('overallPick'))
    for r in d.get('seasonTotals', []):
        if r.get('leagueAbbrev') == 'NHL' and r.get('gameTypeId') == 2: nhl.append((d['playerId'], int(str(r['season'])[:4]), r.get('gamesPlayed', 0)))
NH = pd.DataFrame(nhl, columns=['pid', 'year', 'ngp']).groupby(['pid', 'year']).ngp.sum()
NHd = NH.unstack(fill_value=0)
def nhl_between(pid, a, b):
    if pd.isna(pid) or pid not in NHd.index: return 0
    r = NHd.loc[pid]; return int(r[(r.index >= a) & (r.index <= b)].sum())
# observations personne × saison : ligue principale (plus de matchs), et indicateurs multi-ligues
S['pts'] = S.g + S.a
S = S.sort_values(['person', 'year', 'gp'], ascending=[True, True, False])
Y = S.groupby(['person', 'year']).agg(lg=('lg', 'first'), gp=('gp', 'first'), g=('g', 'first'), a=('a', 'first'), ppgl=('ppg', 'first'), pid=('pid', 'first'), bd=('bd', 'first'), pos=('pos', 'first'),
                                       n_lg=('lg', 'nunique'), ahl_gp=('gp', lambda x: 0)).reset_index()
ahl = S[S.lg == 'AHL'].groupby(['person', 'year']).gp.sum().rename('ahl_gp'); Y = Y.drop(columns='ahl_gp').merge(ahl, on=['person', 'year'], how='left').fillna({'ahl_gp': 0})
Y['ppg'] = (Y.g + Y.a) / Y.gp; Y['gpg'] = Y.g / Y.gp; Y['apg'] = Y.a / Y.gp; Y['pppg'] = Y.ppgl / Y.gp
bd = pd.to_datetime(Y.bd, errors='coerce'); Y['age'] = (pd.to_datetime((Y.year + 1).astype(str) + '-01-01') - bd).dt.days / 365.25   # âge au 1er janvier de la saison
Y['D'] = Y.pos.isin(['D', 'LD', 'RD']).astype(int)
Y = Y.sort_values(['person', 'year'])
g = Y.groupby('person')
Y['ppg_prev'] = g.ppg.shift(1); Y['lg_prev'] = g.lg.shift(1); Y['yr_prev'] = g.year.shift(1)
Y['d_ppg'] = np.where((Y.lg_prev == Y.lg) & (Y.yr_prev == Y.year - 1), Y.ppg - Y.ppg_prev, np.nan)
Y['n_seas_lg'] = Y.groupby(['person', 'lg']).cumcount() + 1; Y['n_pro'] = g.ahl_gp.transform(lambda x: (x > 0).cumsum())
Y['chl_to_ahl'] = ((Y.lg == 'AHL') & Y.lg_prev.isin(['OHL', 'WHL', 'QMJHL'])).astype(int)
Y['ppg_best_prev'] = g.ppg.transform(lambda x: x.shift(1).cummax())
Y['nhl_todate'] = [nhl_between(p, 1900, y) for p, y in zip(Y.pid, Y.year)]
Y['nhl_next5'] = [nhl_between(p, y + 1, y + 5) for p, y in zip(Y.pid, Y.year)]
dk = [draft.get(int(p)) if pd.notna(p) else None for p in Y.pid]
Y['pick'] = [d[1] if d and d[0] <= y else np.nan for d, y in zip(dk, Y.year)]
Y['drafted_known'] = Y.pick.notna().astype(int)
Y['passed_over'] = ((Y.pick.isna()) & (Y.age >= 19.5)).astype(int)                  # a passé l'âge du repêchage sans être choisi (à ce moment-là)
Y['log_pick'] = np.log(Y.pick)
for c in ['AHL', 'OHL', 'WHL', 'QMJHL']: Y['lg_' + c] = (Y.lg == c).astype(int)
Y = Y[(Y.nhl_todate < 82) & Y.age.between(15.5, 30)]
for k in (82, 164, 246): Y[f'R{k}'] = (Y.nhl_next5 >= k).astype(int)
print('observations (joueur × saison) :', len(Y), '· personnes :', Y.person.nunique())
print('taux R82 / R164 / R246 :', ' / '.join(f'{Y[f"R{k}"].mean():.1%}' for k in (82, 164, 246)), '(cohortes ≤ 2020)')
LGS = ['lg_AHL', 'lg_OHL', 'lg_WHL', 'lg_QMJHL']
F1 = ['age', 'D'] + LGS + ['log_pick', 'drafted_known', 'passed_over']
F2 = F1 + ['ppg', 'gpg', 'apg', 'pppg', 'gp']
F3 = F2 + ['d_ppg', 'ppg_prev', 'ppg_best_prev', 'n_seas_lg', 'n_pro', 'chl_to_ahl', 'n_lg', 'nhl_todate', 'ahl_gp']
def inter(d, cols):
    cols = [c for c in cols if c in d]                                            # la production n'a pas le même sens selon la ligue et l'âge : interactions simples
    X = d[cols].copy()
    for c in [c for c in ('ppg', 'gpg', 'ppg_prev', 'd_ppg') if c in cols]:
        for l in LGS: X[c + '_' + l] = d[c] * d[l]
        X[c + '_age'] = d[c] * d.age
    if 'age' in cols: X['age2'] = d.age ** 2; X['age_ahl'] = d.age * d.lg_AHL
    return X
def logit(): return make_pipeline(SimpleImputer(add_indicator=True), StandardScaler(), LogisticRegression(C=0.3, max_iter=3000))
TEST = range(2008, 2021); out = []
for y in TEST:
    tr = Y[Y.year <= y - 5]; te = Y[Y.year == y].copy()
    for T in ('R82', 'R164', 'R246'):
        te[f'A0_{T}'] = tr[T].mean()
        for nm, F in (('A1', F1), ('A2', F2), ('A3', F3)):
            m = logit().fit(inter(tr, F), tr[T]); te[f'{nm}_{T}'] = m.predict_proba(inter(te, F))[:, 1]
        Fh = [c for c in F3 if tr[c].notna().any() and tr[c].nunique() > 1]
        h = HGBC(max_iter=300, learning_rate=.04, max_leaf_nodes=15, min_samples_leaf=40, l2_regularization=1.0, random_state=0).fit(tr[Fh], tr[T])
        te[f'A3a_{T}'] = h.predict_proba(te[Fh])[:, 1]
        # population « repêchés seulement » : apprise et jugée sur les joueurs dont le repêchage est connu
        trd = tr[tr.drafted_known == 1]; m = logit().fit(inter(trd, F3), trd[T]); te[f'A3d_{T}'] = np.where(te.drafted_known == 1, m.predict_proba(inter(te, F3))[:, 1], np.nan)
    out.append(te); print(y, 'appris sur', len(tr), flush=True)
R = pd.concat(out, ignore_index=True); R.to_pickle('/home/claude/lab/modelA.pkl')
