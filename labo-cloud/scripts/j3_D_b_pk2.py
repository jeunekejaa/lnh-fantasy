# j3 (D_secondaires) (b) suite : en 2026-27 les PPP reels depassent les prevus d'environ 15 % (niveau), ce qui favorise tout facteur qui
# remonte les previsions. Comparaison NEUTRE AU NIVEAU : chaque modele est remis a l'echelle (somme prevue = somme reelle) sur la tranche jugee,
# puis deviance. Placebo : 200 brassages des xG DN entre equipes-matchs de 2026-27 (regle ^0,5 identique).
import numpy as np, pandas as pd
O = '/home/claude/lab/jan3/D_secondaires/'; CUT = 2026020399
d = pd.read_pickle(O + 'b_rows_2026.pkl').reset_index(drop=True)
A, B = 'AGC  app + gardien + cotes', 'AGC + DN^0,5 fixe'; A0, B0 = 'A  app (penalites^0,5)', 'A + DN^0,5 fixe'
def dev(y, mu): return 2 * (np.where(y > 0, y * np.log(np.where(y > 0, y, 1) / mu), 0) - (y - mu))
def ndev(y, mu): return dev(y, mu * y.sum() / mu.sum())
out = []
def P(*a): s = ' '.join(map(str, a)); print(s, flush=True); out.append(s)
tg = d[['gameId', 'opp', 'Lx']].drop_duplicates(['gameId', 'opp']).reset_index(drop=True)
rng = np.random.default_rng(11); PL = []
for k in range(200):
    sh = tg.assign(Lp=rng.permutation(tg.Lx.values)); PL.append(d[['gameId', 'opp']].merge(sh[['gameId', 'opp', 'Lp']], on=['gameId', 'opp'], how='left').Lp.values)
grp_rng = np.random.default_rng(5)
def boot(diff, pid, B_=1000):
    u, inv = np.unique(pid, return_inverse=True); S_ = np.bincount(inv, diff); N = np.bincount(inv)
    return np.percentile([S_[i].sum() / N[i].sum() for i in (grp_rng.integers(0, len(u), len(u)) for _ in range(B_))], [2.5, 97.5])
P('| tranche | n | niveau reel/prevu (AGC) | delta deviance neutre x1000 (DN vs sans DN) | IC 95 % joueurs | placebo moy. | rang vs 200 placebos | idem sans gardien ni cotes |')
P('|---|---|---|---|---|---|---|---|')
an1 = d.an1.values.astype(bool); neuf = d.gameId.values > CUT
for lab, m in (('2026-27 tous', np.ones(len(d), bool)), ('2026-27 AN1', an1), ('neuve tous', neuf), ('neuve AN1', neuf & an1), ('avant 26 nov. tous', ~neuf), ('avant 26 nov. AN1', ~neuf & an1)):
    y = d.ppp.values[m]; pa = d[A].values[m]; pb = d[B].values[m]
    dd = ndev(y, pb) - ndev(y, pa); ci = boot(dd, d.pid.values[m])
    pl = [(ndev(y, pb * np.exp(.5 * (Lp[m] - d.Lx.values[m]))) - ndev(y, pa)).mean() for Lp in PL]
    rank = np.mean(np.array(pl) <= dd.mean())
    d0 = (ndev(y, d[B0].values[m]) - ndev(y, d[A0].values[m])).mean()
    P(f'| {lab} | {m.sum()} | {y.sum() / pa.sum():.3f} | {1000*dd.mean():+.3f} | [{1000*ci[0]:+.3f} ; {1000*ci[1]:+.3f}] | {1000*np.mean(pl):+.3f} | {rank:.1%} des placebos font mieux | {1000*d0:+.3f} |')
# niveau des PPP 2026-27 : est-ce la ligue entiere ?
P(f'\nPPP reels / prevus (base app) 2026-27 : tous {d.ppp.sum() / d[A0].sum():.3f} ; avant 26 nov. {d.ppp[~neuf].sum() / d[A0][~neuf].sum():.3f} ; neuve {d.ppp[neuf].sum() / d[A0][neuf].sum():.3f}')
open(O + 'b_pk2.md', 'w').write('\n'.join(out))
