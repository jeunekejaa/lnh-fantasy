# Strange (et Xavier + xG) avec trois sources d'xG : MoneyPuck (colonnes d'OF9_honnete), xG maison v1 (lab/xg_maison), xG v3 (lab/xg_v3)
# copie de xgm_strange.py : memes colonnes recalculees (fin, onl, ipp, ipp_car, d_ipp, kluck, d_car) ; ajoute v3 et le bloc 2023-2025
import numpy as np, pandas as pd, sys
sys.path.insert(0, '/home/claude/scripts'); from famtest import famtest
L = '/home/claude/lab/'
Q = pd.read_pickle(L + 'kodo12/OF9_honnete.pkl')
P0 = pd.read_pickle(L + 'kodo12/P.pkl')[['pid', 'season', 'gameId', 'k', 'g', 'a']]
COLS = ['fin', 'onl', 'ipp', 'ipp_car', 'd_ipp', 'kluck', 'd_car']
def build(path, lab):
    pg = pd.read_pickle(path)[['pid', 'gameId', 'ixg', 'ongf', 'onxgf', 'igoals', 'a1', 'a2']]
    P = P0.merge(pg, on=['pid', 'gameId'], how='left').sort_values(['pid', 'season', 'k'])
    print(lab, 'appariement', round(P.ixg.notna().mean(), 4))
    gb = P.groupby(['pid', 'season'])
    for c in ['g', 'a', 'ixg', 'ongf', 'onxgf']: P['c_' + c] = gb[c].transform(lambda x: x.fillna(0).cumsum())
    C = P[P.k.isin([5, 10, 20, 30, 50])].rename(columns={'k': 'n'}); n = C.n
    F = pd.DataFrame({'pid': C.pid, 'season': C.season, 'n': n, 'fin': (C.c_g - C.c_ixg) / n, 'onl': (C.c_ongf - C.c_onxgf) / n, 'ipp': (C.c_g + C.c_a) / C.c_ongf.replace(0, np.nan)})
    Wc = pg.merge(P[['pid', 'gameId', 'season']], on=['pid', 'gameId']).groupby(['pid', 'season']).agg(g=('igoals', 'sum'), a1=('a1', 'sum'), a2=('a2', 'sum'), ongf=('ongf', 'sum'), gp=('gameId', 'size')).reset_index()
    car = []
    for y in range(2016, 2026):
        w = Wc[Wc.season < y].groupby('pid')[['g', 'a1', 'a2', 'ongf', 'gp']].sum()
        car.append(pd.DataFrame({'pid': w.index.values, 'season': y, 'ipp_car': ((w.g + w.a1 + w.a2) / w.ongf.where(w.ongf >= 20)).values, 'ppg_car': ((w.g + w.a1 + w.a2) / w.gp).where(w.gp >= 40).values}))
    F = F.merge(pd.concat(car), on=['pid', 'season'], how='left'); C2 = C.set_index(['pid', 'season', 'n'])
    F['d_ipp'] = F.ipp - F.ipp_car
    cc = C2.loc[list(zip(F.pid, F.season, F.n))]
    F['kluck'] = (F.ipp_car * cc.c_ongf.values - (cc.c_g.values + cc.c_a.values)) / F.n; F['d_car'] = (cc.c_g.values + cc.c_a.values) / F.n - F.ppg_car
    for c in ['fin', 'onl']:
        m = Q[['pid', 'season', 'n', c]].merge(F[['pid', 'season', 'n', c]], on=['pid', 'season', 'n']); print(' ', c, f'corr MP vs {lab}', round(m[c + '_x'].corr(m[c + '_y']), 4))
    return Q.drop(columns=COLS).merge(F[['pid', 'season', 'n'] + COLS], on=['pid', 'season', 'n'], how='left'), pg
Qv1, pg1 = build(L + 'xg_maison/player_games.pkl', 'v1')
Qv3, pg3 = build(L + 'xg_v3/player_games.pkl', 'v3')
m = pg1.merge(pg3, on=['pid', 'gameId'], suffixes=('_1', '_3'))
print('controle table v3 vs v1 : lignes', len(pg1), len(pg3), 'appariees', len(m), '| igoals identiques', bool((m.igoals_1 == m.igoals_3).all()), '| ongf identiques', bool((m.ongf_1 == m.ongf_3).all()),
      '| corr ixg %.4f onxgf %.4f' % (m.ixg_1.corr(m.ixg_3), m.onxgf_1.corr(m.onxgf_3)))
NEW = ['ipp', 'ipp_car', 'd_ipp', 'kluck', 'd_car', 'merit_pts', 'rk_t', 'rk5', 'd_rk5', 'promo', 'demo', 'rk_vs_all']
res = {}
for lab, D_ in (('MP', Q), ('v1', Qv1), ('v3', Qv3)):
    _, RX = famtest(D_, ['fin', 'onl'], f'Xavier + xG {lab}', base=['X0h', 'base_fp_h', 'o_fp', 'n', 'F'], x0='X0h')
    _, RS = famtest(D_, NEW, f'Strange {lab}', base=['X0sh', 'base_fp_h', 'o_fp', 'n', 'F', 'fin', 'onl'], x0='X0sh')
    res[lab] = (RX, RS)
k = ['pid', 'season', 'n']
def cmp(nm, i, A, Bn, seasons=None):
    a, b = res[A][i], res[Bn][i]; m = a[k + ['rF', 'r_fp', 'm']].merge(b[k + ['rF']], on=k, suffixes=('_a', '_b'))
    if seasons is not None: m = m[m.season.isin(seasons)].reset_index(drop=True)
    ea = ((m.rF_a - m.r_fp).abs() * m.m).values; eb = ((m.rF_b - m.r_fp).abs() * m.m).values; d = eb - ea
    rng = np.random.default_rng(0); grp = [i_.values for _, i_ in m.groupby('pid').groups.items()]
    dd = [d[np.concatenate([grp[j] for j in rng.integers(0, len(grp), len(grp))])].mean() for _ in range(500)]
    ws = sum(d[m.season.values == s].mean() < 0 for s in sorted(m.season.unique()))
    print(f'{nm:12s} {"" if seasons is None else "2023-25 "}: {A} {ea.mean():.3f} | {Bn} {eb.mean():.3f} | {Bn}-{A} {d.mean():+.4f} [{np.percentile(dd,2.5):+.4f};{np.percentile(dd,97.5):+.4f}] | saisons gagnees par {Bn} {ws}/{m.season.nunique()}')
for seas in (None, [2023, 2024, 2025]):
    for i, nm in ((0, 'Xavier + xG'), (1, 'Strange')):
        for A, Bn in (('MP', 'v1'), ('MP', 'v3'), ('v1', 'v3')): cmp(nm, i, A, Bn, seas)
# erreur par saison (Strange)
a = res['MP'][1][k + ['rF', 'r_fp', 'm']]
for lab in ('v1', 'v3'): a = a.merge(res[lab][1][k + ['rF']].rename(columns={'rF': 'rF_' + lab}), on=k)
a = a.rename(columns={'rF': 'rF_MP'})
print('Strange erreur par saison :'); print(pd.DataFrame({lab: ((a['rF_' + lab] - a.r_fp).abs() * a.m).groupby(a.season).mean() for lab in ('MP', 'v1', 'v3')}).round(3).to_string())
