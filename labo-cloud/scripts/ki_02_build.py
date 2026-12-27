# Idée Kodo 02 : qualité des coéquipiers à 5 contre 5, construite des présences (stints), sans fuite.
# Pour chaque situation (joueur, saison, n = n-ième match) : partenaires de même poste ayant le plus de secondes communes à 5c5 sur les matchs 1..n
# (attaquant : 2 attaquants ; défenseur : 1 défenseur), qualité = base d'avant-saison v7.1 (base_fp_h) sinon FP/match de l'an passé (>= 10 matchs).
import numpy as np, pandas as pd, sys
L = '/home/claude/lab/'; OUT = L + 'kodo_idees/02_coequipiers/'
Q = pd.read_pickle(L + 'kodo12/OF9_honnete.pkl')
P = pd.read_pickle(L + 'kodo12/P.pkl')[['pid', 'season', 'gameId', 'grp', 'k', 'toi', 'g', 'a', 'fp']]
# qualité « avant-saison » de chaque joueur (aucune info de la saison jugée)
B = Q.groupby(['pid', 'season']).base_fp_h.first()
ly = P.groupby(['pid', 'season']).agg(f=('fp', 'mean'), n=('fp', 'size'), pts=('g', 'sum'), a=('a', 'sum'), t=('toi', 'sum')).reset_index()
ly['p60'] = (ly.pts + ly.a) / ly.t * 60; ly = ly[ly.n >= 10]; ly['season'] += 1
LYF = ly.set_index(['pid', 'season']).f; LYP = ly.set_index(['pid', 'season']).p60
POS = P.groupby('pid').grp.agg(lambda x: x.mode().iloc[0]).to_dict()
CUT = [5, 10, 20, 30, 50]
res = []
for y in range(2016, 2026):
    S = pd.read_pickle(L + f'kodo12/stints_{y}.pkl')
    S = S[(S.hp.map(len) == 5) & (S.ap.map(len) == 5)]
    rows = []
    for side in ('hp', 'ap'):
        A = np.array(S[side].tolist()); d = S.dur.values; g = S.gameId.values
        for i in range(5):
            for j in range(5):
                if i != j: rows.append(pd.DataFrame({'gameId': g, 'pid': A[:, i], 'mate': A[:, j], 'sec': d}))
    E = pd.concat(rows).groupby(['gameId', 'pid', 'mate'], sort=False).sec.sum().reset_index()
    del rows, S
    ev = E.groupby(['gameId', 'pid']).sec.sum()  # temps 5c5 x4 (chaque seconde comptée 4 fois)
    Py = P[P.season == y][['pid', 'gameId', 'k']]
    E = E.merge(Py, on=['gameId', 'pid'])
    E['pg'] = E.pid.map(POS); E['mg'] = E.mate.map(POS)
    key = pd.MultiIndex.from_arrays([E.mate.values, np.full(len(E), y)])
    qb = B.reindex(key).values; qf = LYF.reindex(key).values
    E['q'] = np.where(np.isnan(qb), qf, qb); E['qp60'] = LYP.reindex(key).values
    E['same'] = E.pg == E.mg
    def top(sub, tag):
        # sub : lignes (pid, mate, sec) d'une fenêtre ; partenaires de même poste les plus fréquents
        a = sub[sub.same].groupby(['pid', 'mate']).agg(sec=('sec', 'sum'), q=('q', 'first'), qp60=('qp60', 'first'), pg=('pg', 'first')).reset_index()
        a = a.sort_values(['pid', 'sec'], ascending=[True, False]); a['r'] = a.groupby('pid').cumcount()
        a = a[((a.pg == 'F') & (a.r < 2)) | ((a.pg == 'D') & (a.r < 1))]
        tot = sub[sub.same].groupby('pid').sec.sum()
        o = a.groupby('pid').agg(q=('q', 'mean'), qp60=('qp60', 'mean'), sh=('sec', 'sum'), m1=('mate', 'first'))
        o['sh'] = o.sh / tot.reindex(o.index) / np.where(o.index.map(POS) == 'F', 2 / 4, 1 / 4)  # part du temps passé avec ces partenaires
        o['mates'] = a.groupby('pid').mate.agg(frozenset)
        # tous les coéquipiers 5c5 (les deux postes), pondérés par secondes communes, connus seulement
        w = sub.dropna(subset=['q']); qa = (w.q * w.sec).groupby(w.pid).sum() / w.sec.groupby(w.pid).sum()
        unk = sub[sub.q.isna()].sec.groupby(sub[sub.q.isna()].pid).sum().reindex(o.index).fillna(0) / sub.sec.groupby(sub.pid).sum().reindex(o.index)
        o['qall'] = qa.reindex(o.index); o['unk'] = unk
        return o.add_prefix(tag)
    for n in CUT:
        A_ = top(E[E.k <= n], 'c_'); R5 = top(E[(E.k > n - 5) & (E.k <= n)], 'l5_'); BF = top(E[E.k <= n - 5], 'b5_') if n > 5 else None
        o = A_.join(R5, how='left')
        if BF is not None: o = o.join(BF, how='left')
        o['season'] = y; o['n'] = n; res.append(o.reset_index())
    print(y, len(E), flush=True)
F = pd.concat(res, ignore_index=True)
F['own'] = F.set_index(['pid', 'season']).index.map(B).values
F['tm_q'] = F.c_q; F['tm_q5'] = F.l5_q; F['tm_d5'] = F.l5_q - F.b5_q      # changement récent de qualité (5 derniers vs avant)
F['tm_new'] = [len(a - b) / max(len(a), 1) if isinstance(a, frozenset) and isinstance(b, frozenset) else np.nan for a, b in zip(F.l5_mates, F.b5_mates)]
F['tm_rel'] = F.c_q - F.own; F['tm_rel5'] = F.l5_q - F.own                 # « promu » avec des vedettes (partenaires meilleurs que lui)
F['tm_star5'] = (F.l5_q - F.own).clip(lower=0)
F['tm_all'] = F.c_qall; F['tm_all5'] = F.l5_qall; F['tm_p60'] = F.c_qp60; F['tm_sh'] = F.c_sh; F['tm_unk'] = F.c_unk
cols = ['pid', 'season', 'n'] + [c for c in F.columns if c.startswith('tm_')]
F[cols].to_pickle(OUT + 'tm_feat.pkl'); print(F[cols].describe().T.round(3))
