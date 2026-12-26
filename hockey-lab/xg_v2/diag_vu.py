"""Un etalon FIXE (entraine 2007-2013, variables MoneyPuck sans fuite) juge MoneyPuck saison par saison.
Si l'avance de MoneyPuck chute d'un coup, c'est la qu'il cesse d'avoir deja vu les tirs. Aucun choix de modele n'est fait ici."""
import numpy as np, pandas as pd
src=open(__file__.replace('diag_vu','diag_mp'),encoding='utf-8-sig').read().split("print('saison")[0].replace('range(2007,2020)','range(2008,2027)')
exec(src)
F=[c for c in F if 'Penalty' not in c]; P.update(learning_rate=.1)
tr=d[d.season<2014]; m=lgb.train(P,lgb.Dataset(tr[F],tr.goal),150)
print('saison  tirs   etalon   MoneyPuck  ecart(MP-etalon) ±  AUC_etalon AUC_MP')
for y in range(2014,2027):
    te=d[(d.season==y)&(d.isPlayoffGame==0)]; Y=te.goal.values; p=np.clip(m.predict(te[F]),1e-6,1-1e-6); q=te.xGoal.clip(1e-6,1-1e-6).values
    # recalage du niveau (intercept) pour les deux, pour comparer la discrimination seulement
    from scipy.optimize import brentq
    def rec(p):
        l=np.log(p/(1-p)); a=brentq(lambda a:(1/(1+np.exp(-l-a))).sum()-Y.sum(),-2,2); return 1/(1+np.exp(-l-a))
    p,q=rec(p),rec(q); e=lambda p:-np.where(Y==1,np.log(p),np.log(1-p)); dd=e(q)-e(p); g=pd.Series(dd).groupby(te.game_id.values).sum()
    print(y,len(te),f'{e(p).mean():.5f} {e(q).mean():.5f} {dd.mean():+.5f} ±{1.96*g.std()*np.sqrt(len(g))/len(te):.5f} {roc_auc_score(Y,p):.4f} {roc_auc_score(Y,q):.4f}',flush=True)
