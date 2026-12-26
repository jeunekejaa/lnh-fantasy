"""Banc d'essai commun. Usage :  from banc import juge, D, cumul ;  juge({'ma_mesure':serie})
serie : pandas Series indexee par (pid, season) ; valeur connue A LA FIN de la saison `season` (jamais apres). La cible est la saison SUIVANTE.
juge compare 'toutes nos stats' (62 mesures + age + temps de glace, ridge refait chaque saison sur le passe) a 'toutes nos stats + la nouvelle'. Un gain ici = information VRAIMENT nouvelle.
Saisons 2016-2019 seulement. Les saisons 2020-2025 sont VERROUILLEES : une seule lecture, faite par le responsable."""
import sys,pathlib,os; _a=sys.argv; sys.argv=['x','dev']; R0=pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0,str(R0/'cases_v1'))
_s=(R0/'situations_v1/familles.py').read_text(encoding='utf-8').split("\nif QUAND=='dev'")[0]; _f=__file__; __file__=str(R0/'situations_v1/familles.py'); exec(_s); __file__=_f; sys.argv=_a
XT=pd.concat([F,D[['isD','age','toi_ev_m','toi_pp_m','toi_sh_m','pts','lcar']]],axis=1); T['net']=(D.y_net,D.n_d5,9000,1)
def cumul(num,den,k,oubli=.5):
    """num, den : Series (pid, season). Taux sur 3 saisons (poids 1, .5, .25), ramene vers la moyenne de la position avec k unites de prudence."""
    q=pd.DataFrame(dict(n=num,d=den)).fillna(0); q=q.groupby(level=[0,1]).sum(); q.index.names=['pid','season']; q=sum((q.reset_index().assign(season=lambda z:z.season+i).set_index(['pid','season'])*oubli**i).reindex(key).fillna(0) for i in(0,1,2)); q.index=D.index; o=tz(q.n,q.d,k); o.index=key; return o
def _col(s): v=s.reindex(key) if s.index.nlevels==2 else s; v=pd.Series(np.asarray(v,float),D.index); z=v.groupby(g); return ((v-z.transform('mean'))/z.transform('std')).fillna(0)
def juge(N_,cas=('chances','passes','avantage','attaque','defense','discipline','net'),yrs=range(2016,2020),B_=150,silence=False):
    if max(yrs)>2019 and os.environ.get('CONF')!='responsable': raise SystemExit('saisons 2020+ verrouillees')
    X2=pd.concat([XT]+[_col(s).rename('new_'+k) for k,s in N_.items()],axis=1); rng=np.random.default_rng(6); out={}
    for k in cas:
        y,w,mn,_=T[k]; ok=y.notna()&(w>mn)&(D.gp>=20); yc=y-y[ok].groupby(g).transform('mean'); P={}
        for nm,Z in(('avant',XT),('apres',X2)):
            r=pd.Series(np.nan,D.index)
            for s in yrs:
                for d in(0,1): tr=ok&(D.season<s)&(D.isD==d); te=(D.season==s)&(D.isD==d); r[te]=mk().fit(Z[tr],yc[tr],ridgecv__sample_weight=w[tr]/w[tr].mean()).predict(Z[te])
            P[nm]=r
        z=ok&D.season.isin(yrs); q={n:cw(v[z],y[z],w[z],D.isD[z]) for n,v in P.items()}; ids,inv=np.unique(D.pid[z],return_inverse=True); gr=[np.flatnonzero(inv==i) for i in range(len(ids))]
        e=[(lambda i:co(q['apres'],i)-co(q['avant'],i))(np.concatenate([gr[i] for i in rng.integers(0,len(ids),len(ids))])) for _ in range(B_)]; dd=co(q['apres'])-co(q['avant']); ps={d:co(q['apres'],(q['apres'].d==d).values)-co(q['avant'],(q['avant'].d==d).values) for d in(0,1)} if 'd' in q['avant'] else {0:0,1:0}
        ss=sum(co(q['apres'],(q['apres'].s==s).values)>co(q['avant'],(q['avant'].s==s).values) for s in yrs); al={n:round(co(cw(X2.loc[z,'new_'+n],y[z],w[z],D.isD[z])),3) for n in N_}; out[k]=dd
        if not silence: print(f"{k:10s} toutes nos stats {co(q['avant']):.4f} + nouvelle {co(q['apres']):.4f} gain {dd:+.4f} [{np.percentile(e,2.5):+.4f};{np.percentile(e,97.5):+.4f}] att {ps[0]:+.4f} def {ps[1]:+.4f} saisons {ss}/{len(yrs)} | seule {al}",flush=True)
    return out
if __name__=='__main__':
    rng=np.random.default_rng(0); print('controle : bruit pur (doit etre ~0)'); juge({'bruit':pd.Series(rng.normal(size=len(D)),key)})