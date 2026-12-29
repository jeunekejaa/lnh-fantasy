"""Verification retrospective de d-1.1 (reconstruit) et g-1.0 sur 2026-27.
(1) d-1.1 hebdo : chaque lundi depuis le debut de la saison, projection (donnees < lundi) vs FP reels de la semaine ;
    erreur abs. moyenne par match (ponderee par matchs joues) ; reperes : moyenne saison en cours (repli saison precedente), 10 derniers matchs.
(2) duel « matchs suivants » de j3_A_2026.py (verif_2026.pkl, 1168 projections) : Strange, Xavier, d-1.1 (instantane du lundi le plus recent
    <= date du match suivant, comme r6_d2026) et melange Strange 75 % + d-1.1 25 %, pour comparer aux chiffres d'avant l'effacement.
(3) g-1.0 : log loss des departs de chaque match de chaque semaine (historique < lundi) vs repli simple (part des departs sur 10 matchs).
Sortie : lab/journal_modeles/retro_*.csv et resume imprime."""
import os, sys
os.environ.setdefault('OMP_NUM_THREADS', '1')
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import d11, g10
J = d11.J; L = d11.L
sk, tg = d11.load(); END = sk.date.max()
mons = [m for m in d11.mondays(sk, 2026) if m + pd.Timedelta(days=6) <= END]
print('lundis testes :', [m.date().isoformat() for m in mons])
rows = []
for m in mons:
    P = d11.project(m, sk, tg).set_index('pid'); F = d11.features(sk[sk.date < m], tg[tg.date < m], m).set_index('pid')
    P['naif'] = F.c_fp.where(F.c_gp >= 1, F.y_fp).reindex(P.index); P['r10'] = F.r_fp.where(F.r_gp >= 1, F.y_fp).reindex(P.index)
    T = d11.target(sk, m); X = P.join(T, how='inner'); X['monday'] = m; rows.append(X.reset_index())
R = pd.concat(rows, ignore_index=True); R.to_csv(J + 'retro_d11_hebdo.csv', index=False)
def mae(c, X=R): x = X[X[c].notna()]; return (np.abs(x[c] - x.y) * x.n_wk).sum() / x.n_wk.sum()
print(f'\n(1) d-1.1 hebdo, {len(R)} joueurs-semaines, {R.n_wk.sum()} matchs')
ok = R.naif.notna() & R.r10.notna(); X = R[ok]
for c in ['fp_d11', 'naif', 'r10']: print(f'   {c:8s} {mae(c, X):.4f}')
print('   par semaine :'); print(X.groupby('monday').apply(lambda x: pd.Series({c: mae(c, x) for c in ['fp_d11', 'naif', 'r10']} | {'n': len(x)})).round(4).to_string())
# bootstrap par joueur, ecart d-1.1 - naif
rng = np.random.default_rng(0); g = [i.values for _, i in X.reset_index(drop=True).groupby('pid').groups.items()]; Xr = X.reset_index(drop=True)
e1 = np.abs(Xr.fp_d11 - Xr.y) * Xr.n_wk; e0 = np.abs(Xr.naif - Xr.y) * Xr.n_wk; W = Xr.n_wk.values; d = (e1 - e0).values
bs = [d[idx].sum() / W[idx].sum() for idx in (np.concatenate([g[j] for j in rng.integers(0, len(g), len(g))]) for _ in range(1000))]
print(f'   d-1.1 - naif : {d.sum()/W.sum():+.4f} [{np.percentile(bs,2.5):+.4f} ; {np.percentile(bs,97.5):+.4f}]')

# (2) duel matchs suivants
V = pd.read_pickle(L + 'jan3/A_strange_prod/verif_2026.pkl'); S = sk.sort_values('date')
ys = []
for r in V.itertuples():
    x = S[(S.pid == r.pid) & (S.date > pd.Timestamp(r.gameDate))].head(int(r.m)); ys.append(x.fp.mean() if len(x) == r.m else np.nan)
V['y'] = ys; V = V[V.y.notna()].copy()
D = R[['pid', 'monday', 'fp_d11']].copy()
allp = pd.concat([d11.project(m, sk, tg).assign(monday=m)[['pid', 'monday', 'fp_d11']] for m in d11.mondays(sk, 2026) if m <= END], ignore_index=True)
V['next_dt'] = pd.to_datetime(V.next_date); V = V.sort_values('next_dt')
V = pd.merge_asof(V, allp.sort_values('monday'), left_on='next_dt', right_on='monday', by='pid', direction='backward')
V['mix'] = .75 * V.strange + .25 * V.fp_d11
def m2(c, X): return (np.abs(X[c] - X.y) * X.m).sum() / X.m.sum()
print(f'\n(2) duel matchs suivants 2026-27 : {len(V)} projections (chiffres d\'avant : Strange 0,3956, Xavier 0,3950, formule app 0,4042)')
for c in ['strange', 'xavier', 'X0h']: print(f'   {c:8s} {m2(c, V):.4f}')
Vd = V[V.fp_d11.notna()]
print(f'   sous-ensemble avec d-1.1 ({len(Vd)}) : ' + ', '.join(f'{c} {m2(c, Vd):.4f}' for c in ['strange', 'xavier', 'fp_d11', 'mix']) + '  (avant : melange −0,003 vs Strange, IC touchant zero)')
V.to_csv(J + 'retro_duel.csv', index=False)

# (3) g-1.0 : log loss multinomial = -log p(partant reel), par match-equipe ; binaire = sur chaque gardien
G = g10.retro(mons); G.to_csv(J + 'retro_g10.csv', index=False)
def ml(x, c): t = x[x.started == 1]; return -np.log(t[c].clip(1e-4)).mean()
def bl(x, c): p = x[c].clip(1e-4, 1 - 1e-4); return -(x.started * np.log(p) + (1 - x.started) * np.log(1 - p)).mean()
print(f"\n(3) g-1.0 : {int(G.started.sum())} departs (matchs-equipes) ; partant absent de l'historique {1 - G.groupby(['gameId', 'team']).starter_known.first().mean():.3f}")
for nm, x in [('1er match de la semaine', G[G.j == 0]), ('matchs 2 a 4 (semaine figee)', G[G.j > 0]), ('tous', G)]:
    print(f"   {nm:30s} multinomial g-1.0 {ml(x, 'p_g10'):.4f} repli {ml(x, 'p_repli'):.4f} | binaire g-1.0 {bl(x, 'p_g10'):.4f} repli {bl(x, 'p_repli'):.4f} | jour meme g-1.0 {ml(x, 'p_jour'):.4f} repli {ml(x, 'p_repli_jour'):.4f}")
