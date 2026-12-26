"""Controle (rien n'est regle ici) : les moities attaque et defense du jeu 5c5 annoncent-elles la saison SUIVANTE ? Contre l'effet isole seul. Puis l'overall contre la diff. de buts."""
from note import *; rng=np.random.default_rng(6); print('reste non partage / ecart type du talent',round(D.reste.sub(D.reste.groupby([D.season,D.isD]).transform('mean')).std()/D.tal.std(),3))
D['ovt']=V.total/(D.toi_m.clip(lower=1)); X={'attaque 5c5':(D.tal_o+D.reste/2,D.ev_o0,D.n_so),'defense 5c5':(D.tal_d+D.reste/2,-D.ev_d0,-D.n_sd),'valeur par minute':(D.ovt,D.ev_o0-D.ev_d0,D.y_net)}
for nom_,Y in(('2017-2019',range(2017,2020)),('2020-2025',range(2020,2026))):
    for k,(a,b,y) in X.items():
        for d in(0,1):
            m=D.season.isin(Y)&(D.isD==d)&y.notna()&(D.n_d5>9000)&(D.gp>=20)&a.notna(); c=lambda s:(s-s[m].groupby(D.season).transform('mean'))[m].values; A_,B_,Y_,w=c(a),c(b),c(y),D.n_d5[m].values
            ids,inv=np.unique(D.pid[m],return_inverse=True); g_=[np.flatnonzero(inv==i) for i in range(len(ids))]; bo=[(lambda i:wr(A_[i],Y_[i],w[i])-wr(B_[i],Y_[i],w[i]))(np.concatenate([g_[i] for i in rng.integers(0,len(ids),len(ids))])) for _ in range(200)]
            print(f"{nom_} {k:18s} {'def.' if d else 'att.'} n={m.sum()} note {wr(A_,Y_,w):.3f} | effet isole seul {wr(B_,Y_,w):.3f} | ecart [{np.percentile(bo,2.5):+.3f};{np.percentile(bo,97.5):+.3f}]")
