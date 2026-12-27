"""v71ps.py (chaine) = strict_v71_honest.py + version PAR STAT : colonnes ps_g ... ps_blk (predictions stat par stat, bornees a 0), v6c, v7c.
Sortie : lab/honest_v71ps_parts/<saison>.pkl, saisons 2016-2026 (2026 = avant-saison 2026-27, comme strict_v71_2026.py).
Modifs vs l'original : (1) ps_* sauvegardees ; (2) lignes « admissibles a 0 match » jusqu'a 2026 ; (3) gafdiag.pkl facultatif (fusionne mais jamais utilise comme variable) ;
(4) chemins par LAB. Reprenable : saute les saisons deja faites. Usage : v71ps.py [saisons...]
Moteur v5 d'avant-saison, sans analystes. Validation : chaque saison test est prédite par un modèle entraîné sans elle.
Variantes (ablation) : A = v4 avec 2010-2025 ; B = A + postes libérés / rang dans l'équipe ; C = B en stat par stat ; E = moyenne de B et C.
"""
import sys, json, os; sys.path.insert(0, '/home/claude/scripts'); LABD = os.environ.get('LAB', '/home/claude/lab')
import numpy as np, pandas as pd, lab_eval as L
from sklearn.ensemble import HistGradientBoostingRegressor as HGB

SC = L.SC; ST = list(SC)
sk = pd.read_pickle(LABD + '/sk.pkl'); sk['ppsh'] = sk['ppsh'].clip(0, 1)   # = lab_eval.load(), chemin LAB
T = sk.groupby(['season', 'pid']).agg(gp=('fp', 'size'), fp=('fp', 'sum'), grp=('grp', 'first'), team0=('team', 'first'), team=('team', 'last'),
                                      **{c: (c, 'sum') for c in ST + ['toi', 'pptoi', 'tpp', 'att']}).reset_index()
T['fpg'] = T['fp'] / T['gp']; T['toig'] = T['toi'] / T['gp'] / 60; T['ppsh'] = (T['pptoi'] / T['tpp']).where(T['tpp'] > 0)
C = json.load(open(LABD + '/careers.json')); R = pd.read_pickle('/home/claude/lab/career_rows.pkl') if False else None
# lignes de carrière (toutes ligues) — reconstruites pour inclure les nouveaux joueurs
rows = [(int(p), int(str(s)[:4]), lg, gp, g, a) for p, v in C.items() for s, lg, gt, gp, g, a in v['st']]
R = pd.DataFrame(rows, columns=['pid', 'y', 'lg', 'gp', 'g', 'a']).groupby(['pid', 'y', 'lg'], as_index=False).sum()
NHL = R[R['lg'] == 'NHL'].set_index(['pid', 'y']); XR = R[R['lg'] != 'NHL']
XK = {k: d[['lg', 'gp', 'g', 'a']].values for k, d in XR.groupby(['pid', 'y'])}

# ---- variables LNH des 3 saisons passées
F = T[['season', 'pid', 'grp', 'gp', 'fpg', 'team0'] + ST].copy()
_last = T.sort_values('season').groupby('pid').apply(lambda d: d[['season', 'grp', 'team']].values.tolist()).to_dict()
_have = set(zip(T.season, T.pid)); _new = []
for p, lst in _last.items():
    for s_, g_, t_ in lst:
        for k in (1, 2):
            S_ = s_ + k
            if S_ <= 2026 and (S_, p) not in _have and not any(x[0] in (S_ - 1,) and k == 2 for x in lst):
                _new.append({'season': S_, 'pid': p, 'grp': g_, 'gp': 0, 'fpg': np.nan, 'team0': t_, **{c: 0 for c in ST}})
_new = pd.DataFrame(_new).drop_duplicates(['season', 'pid'])
F = pd.concat([F, _new], ignore_index=True)
print('lignes ajoutées (admissibles à 0 match) :', len(_new), flush=True)
for c in ST: F['y_' + c] = F[c] / F['gp']           # cibles stat par stat
F = F.drop(columns=ST).set_index(['season', 'pid'])
for k in (1, 2, 3):
    l = T.copy(); l['season'] += k; l = l.set_index(['season', 'pid'])
    F[f'gp{k}'] = l['gp']; F[f'fpg{k}'] = l['fpg']; F[f'toi{k}'] = l['toig']; F[f'pp{k}'] = l['ppsh']; F[f'att{k}'] = l['att'] / l['gp']
    for c in ST: F[f'{c}{k}'] = l[c] / l['gp']
    if k == 1: F['team1'] = l['team']
F = F.reset_index()
# ---- v6 : carrière au-delà des 3 dernières saisons (saisons manquées, vedettes établies, expérience)
TT = T[T['gp'] >= 10].sort_values(['pid', 'season'])
car = {}
for p, g in TT.groupby('pid'):
    car[p] = (g['season'].values, g['gp'].values, g['fpg'].values, g[ST].values / g['gp'].values[:, None])
allT = T.groupby('pid')['season'].apply(lambda x: set(x)).to_dict(); gpT = T.set_index(['pid', 'season'])['gp'].to_dict()
cols = {k: [] for k in ['last_fpg', 'last_gap', 'car_best', 'n_elite', 'car_fpg6', 'car_gp'] + ['last_' + c for c in ST]}
for p, s in zip(F['pid'], F['season']):
    v = car.get(p); m = (v[0] < s) if v is not None else None
    if v is None or not m.any():
        for k in cols: cols[k].append(np.nan)
        continue
    se, gp, fp, rt = v[0][m], v[1][m], v[2][m], v[3][m]
    cols['last_fpg'].append(fp[-1]); cols['last_gap'].append(s - se[-1])
    big = gp >= 40; cols['car_best'].append(fp[big].max() if big.any() else np.nan); cols['n_elite'].append(int(((fp >= 3.0) & big).sum()))
    k6 = slice(-6, None); cols['car_fpg6'].append(np.average(fp[k6], weights=gp[k6]))
    cols['car_gp'].append(sum(gpT.get((p, y), 0) for y in allT.get(p, ()) if y < s))
    for i, c in enumerate(ST): cols['last_' + c].append(rt[-1, i])
for k, v in cols.items(): F[k] = v
V6 = list(cols)
F['D'] = (F['grp'] == 'D').astype(int); F['moved'] = (F['team1'].notna() & (F['team1'] != F['team0'])).astype(float)
def age(p, s):
    b = C.get(str(p), {}).get('b'); return (s - int(b[:4]) - (1 if b[5:7] >= '09' else 0) + 0.0) if b else np.nan
F['age'] = [age(p, s) for p, s in zip(F['pid'], F['season'])]
c_ = [C.get(str(p), {}) for p in F['pid']]
F['pick'] = [c.get('pick') or np.nan for c in c_]; F['dyrs'] = [s - c['dy'] if c.get('dy') else np.nan for s, c in zip(F['season'], c_)]
F['h'] = [c.get('h') or np.nan for c in c_]; F['wt'] = [c.get('w') or np.nan for c in c_]

# ---- postes libérés : joueurs de l'équipe la saison passée (20 MJ et plus avec elle) partis ; arrivées ; rang dans l'équipe
ly = T[T['gp'] >= 20][['season', 'pid', 'team', 'grp', 'toig', 'ppsh', 'fpg']].copy(); ly['season'] += 1   # « l'an passé » de la saison s
cur = T[['season', 'pid', 'team0']]
lyc = ly.merge(cur, on=['season', 'pid'], how='left')              # où est-il cette saison ? (NaN = plus dans la LNH)
dep = lyc[lyc['team0'] != lyc['team']]                               # parti de son équipe de l'an passé
V = dep.groupby(['season', 'team', 'grp']).agg(dep_toi=('toig', 'sum'), dep_pp=('ppsh', 'sum'), dep_fp=('fpg', 'sum')).reset_index()
arr = lyc[(lyc['team0'].notna()) & (lyc['team0'] != lyc['team'])]   # arrivé d'une autre équipe
A_ = arr.groupby(['season', 'team0', 'grp']).agg(arr_toi=('toig', 'sum'), arr_pp=('ppsh', 'sum'), arr_fp=('fpg', 'sum')).reset_index().rename(columns={'team0': 'team'})
F = F.merge(V.rename(columns={'team': 'team0'}), on=['season', 'team0', 'grp'], how='left').merge(A_.rename(columns={'team': 'team0'}), on=['season', 'team0', 'grp'], how='left')
for c in ['dep_toi', 'dep_pp', 'dep_fp', 'arr_toi', 'arr_pp', 'arr_fp']: F[c] = F[c].fillna(0)
F['net_toi'] = F['dep_toi'] - F['arr_toi']; F['net_pp'] = F['dep_pp'] - F['arr_pp']
# rang du joueur dans son équipe de cette saison (temps de jeu et part d'AN de l'an passé, joueurs connus de l'équipe)
rk = F[['season', 'pid', 'team0', 'grp', 'toi1', 'pp1']].copy()
rk['r_toi'] = rk.groupby(['season', 'team0', 'grp'])['toi1'].rank(ascending=False, method='min')
rk['r_pp'] = rk.groupby(['season', 'team0'])['pp1'].rank(ascending=False, method='min')
F = F.merge(rk[['season', 'pid', 'r_toi', 'r_pp']], on=['season', 'pid'], how='left')

# ---- matchs préparatoires (2016+)
PR = pd.read_csv(LABD + '/pre_players.csv'); PR = PR[PR['toi'] > 0]
PA = PR.groupby(['y', 'pid']).agg(pre_gp=('toi', 'size'), pre_toi=('toi', 'mean'), pre_g=('g', 'sum'), pre_a=('a', 'sum'), pre_sog=('sog', 'sum')).reset_index()
PA['pre_pts'] = (PA['pre_g'] + PA['pre_a']) / PA['pre_gp']; PA['pre_sogpg'] = PA['pre_sog'] / PA['pre_gp']; PA['pre_toi'] /= 60
F = F.merge(PA.rename(columns={'y': 'season'})[['season', 'pid', 'pre_gp', 'pre_toi', 'pre_pts', 'pre_sogpg']], on=['season', 'pid'], how='left')
F['pre_ratio'] = F['pre_toi'] / F['toi1']

# ---- équivalents LNH (facteurs par ligue appris sans la saison test)
def factors(excl):
    x = XR[XR['gp'] >= 15].copy(); k = list(zip(x['pid'], x['y'] + 1)); m = np.array([q in NHL.index for q in k]) & (x['y'] + 1 < excl).values
    x = x[m].copy(); kk = list(zip(x['pid'], x['y'] + 1))
    x['n_gp'] = [NHL.loc[q, 'gp'] for q in kk]; x['n_p'] = [NHL.loc[q, 'g'] + NHL.loc[q, 'a'] for q in kk]; x = x[x['n_gp'] >= 20]
    return {lg: (d['n_p'] / d['n_gp']).sum() / ((d['g'] + d['a']) / d['gp']).sum() for lg, d in x.groupby('lg') if len(d) >= 25}
def nhle(Fr, fac):
    out = {f'{n}{k}': [] for k in (1, 2) for n in ('xgp', 'xp')}
    for p, s in zip(Fr['pid'], Fr['season']):
        for k in (1, 2):
            v = XK.get((p, s - k)); gp = pts = 0
            if v is not None:
                for lg, g_, g, a in v: gp += g_; pts += (g + a) * fac.get(lg, 0.2)
            out[f'xgp{k}'].append(gp); out[f'xp{k}'].append(pts / gp if gp >= 10 else np.nan)
    return pd.DataFrame(out, index=Fr.index)

D = F[(F['season'] >= 2011) & (F['season'] != 2012)].copy()      # 2012-13 : saison écourtée (lock-out), gardée comme historique seulement
if os.path.exists(LABD + '/gafdiag.pkl'):   # facultatif : 'gaf' n'est dans aucune liste de variables
    G = pd.read_pickle(LABD + '/gafdiag.pkl')[['season', 'pid', 'gaf']]; D = D.merge(G, on=['season', 'pid'], how='left')
BASE = ['D', 'age', 'moved', 'pick', 'dyrs', 'h', 'wt'] + [f'{n}{k}' for k in (1, 2, 3) for n in ['gp', 'fpg', 'toi', 'pp', 'att'] + ST] + \
       ['pre_gp', 'pre_toi', 'pre_pts', 'pre_sogpg', 'pre_ratio']
VAC = ['dep_toi', 'dep_pp', 'dep_fp', 'arr_toi', 'arr_pp', 'arr_fp', 'net_toi', 'net_pp', 'r_toi', 'r_pp']
mk = lambda loss='absolute_error', seed=0: HGB(max_iter=400, learning_rate=0.04, max_leaf_nodes=15, min_samples_leaf=40, loss=loss, random_state=seed)

import os
TEST = [int(a) for a in sys.argv[1:]] or list(range(2016, 2027))
num = sum(D[f'fpg{k}'].fillna(0) * D[f'gp{k}'].fillna(0) * w for k, w in ((1, 1), (2, .5), (3, .25)))
den = sum(D[f'gp{k}'].fillna(0) * w for k, w in ((1, 1), (2, .5), (3, .25)))
D['base'] = np.where(den >= 20, num / den.where(den > 0, 1), np.nan)
PRO = {'AHL', 'KHL', 'SHL', 'Liiga', 'SM-liiga', 'NL', 'DEL', 'Czech', 'Extraliga', 'SL', 'HockeyAllsvenskan', 'Allsvenskan', 'VHL', 'ICEHL', 'EBEL', 'Mestis'}
CAT = {}
def _rows(p, y):
    v = XK.get((p, y)); return [] if v is None else list(v)
def lgfeat(Fr, fac):
    """Saison précédente hors LNH : ligue principale (code), points/match bruts, facteur ligue×âge, parcours."""
    o = {'lg1': [], 'ppg1': [], 'xpa1': [], 'ncaa': [], 'npro': [], 'age_arr': []}
    for p, s_, a in zip(Fr['pid'], Fr['season'], Fr['age']):
        v = XK.get((p, s_ - 1)); best = None
        if v is not None:
            for lg, g_, g, a_ in v:
                if g_ >= 10 and (best is None or g_ > best[1]): best = (lg, g_, g + a_)
        o['lg1'].append(CAT.setdefault(best[0], len(CAT)) if best else -1)
        o['ppg1'].append(best[2] / best[1] if best else np.nan)
        ab = 0 if (a != a or a <= 20) else (1 if a <= 23 else 2)
        o['xpa1'].append(best[2] / best[1] * FA.get((best[0], ab), FA.get((best[0], -1), 0.2)) if best else np.nan)
        hist = [(y, lg) for (pp, y), vv in [] ] if False else None
        o['ncaa'].append(int(any(lg == 'NCAA' for k in range(1, 5) for lg, *_ in _rows(p, s_ - k))))
        o['npro'].append(sum(1 for k in range(1, 8) if any(lg in PRO and float(g_) >= 20 for lg, g_, *_ in _rows(p, s_ - k))))
        o['age_arr'].append(a)
    return pd.DataFrame(o, index=Fr.index)

FA = {}
OUT = LABD + '/honest_v71ps_parts'; os.makedirs(OUT, exist_ok=True)
def mkc(loss, cat, seed=0): return HGB(max_iter=400, learning_rate=0.04, max_leaf_nodes=15, min_samples_leaf=40, loss=loss, random_state=seed, categorical_features=cat)
for s in TEST:
    if os.path.exists(f'{OUT}/{s}.pkl'): continue
    fac = factors(s); LF = lgfeat(D, fac)[['lg1', 'ppg1']]
    X = pd.concat([D, nhle(D, fac), LF], axis=1); XF = ['xgp1', 'xp1', 'xgp2', 'xp2']
    X['lg1'] = X['lg1'].where(X['lg1'] >= 0, np.nan)
    tr = ((D['season'] < s) & (D['gp'] >= 20)).values; te = (D['season'] == s).values; w = D.loc[tr, 'gp']
    usable = lambda fs: [f for f in fs if X.loc[tr, f].nunique(dropna=True) > 1]
    R = D.loc[te, ['season', 'pid', 'grp', 'gp', 'fpg', 'base', 'age', 'gp1', 'gp2', 'fpg1', 'car_gp']].copy()
    feats = usable(BASE + XF + VAC + V6 + ['lg1', 'ppg1']); cat = [feats.index('lg1')] if 'lg1' in feats else None
    m = mkc('absolute_error', cat); m.fit(X.loc[tr, feats], D.loc[tr, 'fpg'], sample_weight=w); pb = m.predict(X.loc[te, feats])
    pc = np.zeros(te.sum())
    for c_ in ST:
        m = mkc('squared_error', cat); m.fit(X.loc[tr, feats], D.loc[tr, 'y_' + c_], sample_weight=w); q_ = np.clip(m.predict(X.loc[te, feats]), 0, None); R['ps_' + c_] = q_; pc += SC[c_] * q_
    R['v6c'] = 0.5 * pb + 0.5 * pc
    X['base'] = D['base']; hb_ = D['base'].notna().values; fR = [f for f in usable(BASE + XF + VAC + V6 + ['lg1', 'ppg1', 'base']) if X.loc[tr & hb_, f].nunique(dropna=True) > 1];   # (chaine) variable constante sur ce sous-ensemble : retiree, aucun effet sur les arbres
    catR = [fR.index('lg1')] if 'lg1' in fR else None; hb = D['base'].notna().values
    m = mkc('squared_error', catR); m.fit(X.loc[tr & hb, fR], (D['fpg'] - D['base'])[tr & hb], sample_weight=D.loc[tr & hb, 'gp'])
    pr = R['v6c'].values.copy(); hte = hb[te]; pr[hte] = D.loc[te, 'base'].values[hte] + m.predict(X.loc[te, fR][hte])
    R['v7c'] = np.where(R['base'] >= 3.5, pr, R['v6c'])
    R.to_pickle(f'{OUT}/{s}.pkl'); print('saison', s, 'faite', flush=True)
print('ok')
