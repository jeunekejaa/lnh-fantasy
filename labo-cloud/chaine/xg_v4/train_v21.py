"""xG v2.1 : predictions strictement hors echantillon. Chaque tir est predit par un modele entraine seulement sur des matchs anterieurs
(saisons passees, puis reentrainement a la mi-saison avec la 1re moitie). Usage : train.py annee [annee...]"""
import sys, time, numpy as np, pandas as pd, lightgbm as lgb
import feat as f
from paths import OUT, THREADS
F=[c for c in f.FULL if c!='tstate']+['season']; CFG=[(31,400),(63,300)]
def prudent(s): s['type']=s.type.astype(str).replace('inconnu','wrist').astype('category'); s['dt0']=s.dt0.clip(lower=1); s['v0']=s.d0/s.dt0; s['vang']=s.dang/s.dt0; return s
def fit(tr,y,save=None):
    out=[]
    for i,(l,n) in enumerate(CFG):
        P=dict(objective='binary',learning_rate=.05,num_leaves=l,min_child_samples=300,feature_fraction=.4,bagging_fraction=.8,bagging_freq=1,lambda_l2=20,verbose=-1,num_threads=THREADS,seed=1+i)
        m=lgb.train(P,lgb.Dataset(tr[F],tr.goal,weight=.5**(y-tr.season)),n); out.append(m)
        if save: m.save_model(str(OUT/f'{save}_{i}.txt'))
    return out
pred=lambda M,X:np.mean([m.predict(X[F]) for m in M],axis=0)
KEEP=['game','season','per','t','home','team','opp','shooter','goalie','goal','ev','type','X','Y','dist','ang','sk_for','sk_ag','en','own_en','diff','reb','royal','dt0']+[a+str(i) for a in 'FA' for i in range(6)]
if __name__=='__main__':
    ys=list(map(int,sys.argv[1:])); S=prudent(f.load(range(2014,max(ys)+1)))
    import os
    for y in ys:
        if (OUT/f'xg_{y}.parquet').exists() and not os.environ.get('FORCE'): print(y,'deja fait (FORCE=1 pour refaire)',flush=True); continue
        t0=time.time(); past=S[S.season<y]; cur=S[S.season==y]; mid=sorted(cur.game.unique())[cur.game.nunique()//2]; p=np.zeros(len(cur)); a=(cur.game<mid).values
        p[a]=pred(fit(past,y),cur[a]); p[~a]=pred(fit(pd.concat([past,cur[a]]),y,save='modele' if y==2026 else None),cur[~a])
        cur[KEEP].assign(xg=p).to_parquet(OUT/f'xg_{y}.parquet'); print(y,len(cur),f'{time.time()-t0:.0f}s',flush=True)
