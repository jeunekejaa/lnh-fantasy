# j3 (D_secondaires) (a) : verification 2026-27 (jamais vue) de l'idee 09 (durabilite + total de FP restant), jusqu'au 22 dec. 2026.
# Modeles appris sur 2016-2025 (U.pkl de l'idee 09, sans rien changer), appliques aux situations 2026-27 (n = 5, 10, 20, 30).
# La saison n'est pas finie : la cible est l'HORIZON OBSERVE (matchs d'equipe entre le n-ieme match et le 22 dec.), pas le reste de saison.
# B3 (disponibilite d'avant-saison) n'existe pas pour 2026 : variante D' = durabilite sans B3 (ablation 09 : B3 redondant avec l'historique).
import json, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
from sklearn.ensemble import HistGradientBoostingRegressor as HR, HistGradientBoostingClassifier as HC
from sklearn.metrics import roc_auc_score
L = '/home/claude/lab/'; O = L + 'jan3/D_secondaires/'
U = pd.read_pickle(L + 'kodo_idees/09_fourchettes/U.pkl')
BASEG = ['n', 'R', 'E', 'sh_cur', 'miss_so', 'gap_max', 'F']
DUR = ['sh1', 'sh2', 'sh3', 'car_sh', 'car_min', 'n_hist', 'age', 'wt', 'hit_g', 'blk_g', 'hit1', 'blk1', 'toi_g', 'o_fp']   # sans B3
for c in DUR: U[c + '__pl'] = U.groupby(['season', 'n'])[c].transform(lambda x: x.sample(frac=1, random_state=3).values)
VG = {'B': BASEG, 'D': BASEG + DUR, 'P': BASEG + [c + '__pl' for c in DUR]}
reg = lambda: HR(max_depth=3, learning_rate=.05, max_iter=250, min_samples_leaf=200, l2_regularization=5.0, random_state=0)
clf = lambda: HC(max_depth=3, learning_rate=.05, max_iter=250, min_samples_leaf=200, l2_regularization=5.0, random_state=0)
# --- situations 2026-27
sk = pd.read_pickle(L + 'sk.pkl'); sk = sk[(sk.season >= 2010) & (sk.season <= 2025)]
T = sk.groupby(['season', 'pid']).agg(gp=('fp', 'size'), fp=('fp', 'sum'), hit=('hit', 'sum'), blk=('blk', 'sum')).reset_index()
tgo = pd.read_pickle(L + 'tg.pkl'); tgo = tgo[(tgo.season >= 2010) & (tgo.season <= 2025)]
GSm = tgo.groupby(['season', 'team']).size().groupby('season').median(); T['share'] = (T.gp / T.season.map(GSm)).clip(0, 1); Ti = T.set_index(['pid', 'season'])
del sk
C = json.load(open(L + 'careers.json'))
s6 = pd.read_pickle(O + 'sk26x.pkl'); t6 = pd.read_pickle(O + 'tg26x.pkl'); t6['date'] = pd.to_datetime(t6.date)
t6 = t6.sort_values(['team', 'date']); t6['ti'] = t6.groupby('team').cumcount() + 1; GP_now = t6.groupby('team').ti.max()
s6 = s6.merge(t6[['gameId', 'team', 'ti']], on=['gameId', 'team'], how='left').sort_values(['pid', 'gameDate'])
rows = []
for p, g in s6.groupby('pid'):
    fp = g.fp.values; ti = g.ti.values; teams = g.team.values
    for n in (5, 10, 20, 30):
        if len(g) < n: continue
        tm = teams[n - 1]; E = ti[n - 1]; R = 82 - E
        Hh = GP_now[teams[-1]] - E if teams[-1] == tm else GP_now[tm] - E     # horizon observe (echange : equipe d'arrivee approx.)
        if R < 5 or Hh < 8: continue
        tiv = ti[:n]; gaps = np.diff(np.concatenate([[0], tiv])) - 1
        r = dict(season=2026, pid=p, n=n, E=E, R=R, Hh=Hh, m_h=len(g) - n, fp_h=fp[n:].sum(), o_fp=fp[:n].mean(), sh_cur=min(n / E, 1), miss_so=max(E - n, 0),
                 gap_max=max(gaps.max(), 0), hit_g=g.hit.values[:n].mean(), blk_g=g.blk.values[:n].mean(), toi_g=g.toi.values[:n].mean() / 60, F=int(g.grp.iloc[0] != 'D'))
        for k in (1, 2, 3): r[f'sh{k}'] = Ti.share.get((p, 2026 - k), np.nan)
        prev = [Ti.share.get((p, 2026 - k)) for k in range(1, 7) if (p, 2026 - k) in Ti.index]
        r['n_hist'] = len(prev); r['car_sh'] = np.mean(prev) if prev else np.nan; r['car_min'] = np.min(prev) if prev else np.nan
        if (p, 2025) in Ti.index:
            t1 = Ti.loc[(p, 2025)]; r['hit1'] = t1.hit / t1.gp; r['blk1'] = t1.blk / t1.gp; r['fpg1'] = t1.fp / t1.gp
        b = C.get(str(p), {}).get('b'); r['age'] = (2026 - int(b[:4]) - (1 if b[5:7] >= '09' else 0)) if b else np.nan
        r['wt'] = C.get(str(p), {}).get('w') or np.nan
        rows.append(r)
V = pd.DataFrame(rows); V['share_h'] = (V.m_h / V.Hh).clip(0, 1); V['dur_h'] = (V.m_h >= 0.9 * V.Hh).astype(int)
for c in DUR: V[c + '__pl'] = V.groupby('n')[c].transform(lambda x: x.sample(frac=1, random_state=3).values)
print('situations 2026-27', len(V), V.groupby('n').size().to_dict(), '| horizon moyen', V.Hh.mean().round(1), 'matchs | part jouee', V.share_h.mean().round(3), '| >=90 %', V.dur_h.mean().round(3))
for k_, cols in VG.items():
    m = reg().fit(U[cols], U.share_r); V['sh_' + k_] = np.clip(m.predict(V[cols]), 0, 1)
    c = clf().fit(U[cols], U.dur); V['pd_' + k_] = c.predict_proba(V[cols])[:, 1]
V['sh_C'] = V.n.map(U.groupby('n').share_r.mean()); V['sh_1'] = 1.0; V['sh_pace'] = V.sh_cur; V['pd_C'] = V.n.map(U.groupby('n').dur.mean())
# FP/match central (identique pour toutes les variantes) : rythme ramene vers l'an passe (K = 10), sinon rythme seul
V['c'] = np.where(V.fpg1.notna(), (V.n * V.o_fp + 10 * V.fpg1.fillna(0)) / (V.n + 10), V.o_fp)
grp = {p: i.values for p, i in V.groupby('pid').groups.items()}; keys = list(grp); rng = np.random.default_rng(0)
BS = [np.concatenate([grp[keys[i]] for i in rng.integers(0, len(keys), len(keys))]) for _ in range(1000)]
def ci(d): dd = [d[i].mean() for i in BS]; return f"{d.mean():+.4f} [{np.percentile(dd,2.5):+.4f} ; {np.percentile(dd,97.5):+.4f}]"
out = []
P = lambda *a: (print(*a), out.append(' '.join(map(str, a))))
P('\n## A. Durabilite sur l horizon observe (P(jouer >= 90 % des matchs) ; la cible du modele est le reste de saison, d ou un decalage de niveau)')
for k_ in 'CBDP':
    p_ = V['pd_' + k_].clip(1e-4, 1 - 1e-4); P(f"  {k_}: Brier {((p_ - V.dur_h) ** 2).mean():.4f}  AUC {roc_auc_score(V.dur_h, p_):.3f}  P moy {p_.mean():.3f}")
bD = ((V.pd_D - V.dur_h) ** 2).values - ((V.pd_B - V.dur_h) ** 2).values; P('  Brier D - B :', ci(bD))
bP = ((V.pd_P - V.dur_h) ** 2).values - ((V.pd_B - V.dur_h) ** 2).values; P('  Brier placebo - B :', ci(bP))
V['dbin'] = pd.cut(V.pd_D, [-1, .4, .65, 2], labels=['fragile', 'moyen', 'solide'])
for k, d in V.groupby('dbin', observed=True): P(f"  {k:8s} n={len(d):4d} P moy {d.pd_D.mean():.2f} | reel >=90 % {d.dur_h.mean():.2f} | part jouee {d.share_h.mean():.2f} | rate >= 25 % {(d.share_h < .75).mean():.2f}")
P('\n## B. Total de FP sur l horizon = part prevue x matchs d equipe x FP/match (|erreur| en FP)')
e = {k_: np.abs(V['sh_' + k_].values * V.Hh.values * V.c.values - V.fp_h.values) for k_ in ('1', 'pace', 'C', 'B', 'D', 'P')}
e['oracle'] = np.abs(V.m_h.values * V.c.values - V.fp_h.values)
for k_, x in e.items(): P(f"  {k_:6s} MAE {x.mean():.3f}")
for a, b in (('D', 'B'), ('D', '1'), ('P', 'B'), ('D', 'C')): P(f'  {a} vs {b} :', ci(e[a] - e[b]))
for n, d in V.groupby('n'):
    i = d.index.values; P(f"  n={n}: D-B {(e['D'][i]-e['B'][i]).mean():+.3f} | D-1 {(e['D'][i]-e['1'][i]).mean():+.3f} (n={len(d)}, horizon {d.Hh.mean():.0f})")
P('\n## C. Part des matchs jouee (MAE)')
for k_ in ('1', 'C', 'B', 'D', 'P'): P(f"  {k_}: {np.abs(V['sh_' + k_] - V.share_h).mean():.4f}")
P('  D - B :', ci(np.abs(V.sh_D - V.share_h).values - np.abs(V.sh_B - V.share_h).values))
# controle historique : D sans B3 vs D avec B3 (idee 09) sur 2018-2025, pour s assurer que retirer B3 ne change rien
R9 = pd.read_pickle(L + 'kodo_idees/09_fourchettes/R_eval.pkl'); R9 = R9[R9.season >= 2018]
out2 = []
for s in range(2018, 2026):
    tr = U[U.season < s]; te = R9[R9.season == s].copy(); m = reg().fit(tr[VG['D']], tr.share_r); te['sh_D2'] = np.clip(m.predict(te[VG['D']]), 0, 1); out2.append(te)
R9 = pd.concat(out2)
eD = np.abs(R9.sh_D * R9.R * R9.c - R9.fp_rest); eD2 = np.abs(R9.sh_D2 * R9.R * R9.c - R9.fp_rest); eB = np.abs(R9.sh_B * R9.R * R9.c - R9.fp_rest)
P(f'\n## Controle 2018-2025 : MAE total restant base {eB.mean():.3f} | D (avec B3) {eD.mean():.3f} | D\' (sans B3) {eD2.mean():.3f}')
V.to_pickle(O + 'a_dur_2026.pkl'); open(O + 'a_dur.txt', 'w').write('\n'.join(out))
