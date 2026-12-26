import pandas as pd, numpy as np, json
L='/home/claude/lab/'
x=pd.read_pickle(L+'ng_pred_conf.pkl')
x['pG']=1-np.exp(-x.lG); x['pA']=1-np.exp(-x.lA); x['pP']=1-np.exp(-(x.lG+x.lA))
x['yG']=(x.G>=1).astype(int); x['yA']=(x.A>=1).astype(int); x['yP']=((x.G+x.A)>=1).astype(int)
for nm,p,y,b in [('but','pG','yG',[0,.05,.1,.15,.2,.3,.4,1]),('passe','pA','yA',[0,.1,.2,.3,.4,.5,1]),('point','pP','yP',[0,.15,.25,.35,.45,.55,.65,1])]:
    c=x.groupby(pd.cut(x[p],b),observed=True).agg(n=(y,'size'),predit=(p,'mean'),reel=(y,'mean'))
    c['IC95']=['[%.3f;%.3f]'%(r-1.96*np.sqrt(r*(1-r)/n),r+1.96*np.sqrt(r*(1-r)/n)) for r,n in zip(c.reel,c.n)]
    print('calibration',nm); print(c.round(3).to_string())
print('par saison (point) predit/reel:',x.groupby('season').apply(lambda t:'%.3f/%.3f'%(t.pP.mean(),t.yP.mean())).to_dict())
# reference secondaire : cotes "au moins un point", ligne 0,5, saison 2025-26
pr=json.load(open(L+'odds/props_points.json'))
def ip(o): return 100/(o+100) if o>0 else -o/(-o+100)
rows=[]
for p in pr.values():
    for g in p['games']:
        if g['line']!=0.5 or g['actual'] is None or g['over_odds'] is None or g['under_odds'] is None: continue
        po,pu=ip(g['over_odds']),ip(g['under_odds']); rows.append(dict(pid=p['player_id'],gameId=int(g['game_id']),p_mkt=po/(po+pu),y=int(g['actual']>=1)))
o=pd.DataFrame(rows).merge(x[['pid','gameId','pP','yP']],on=['pid','gameId'],how='inner')
print('\\n== Cotes "au moins un point" (2025-26, 24 joueurs, sans horodatage, marge retiree) : matchs communs',len(o),'joueurs',o.pid.nunique(),'| accord resultat',(o.y==o.yP).mean())
def ll(p,y): p=np.clip(p,1e-5,1-1e-5); return -(y*np.log(p)+(1-y)*np.log(1-p))
rng=np.random.default_rng(3); u,inv=np.unique(o.pid.values,return_inverse=True)
for nm,a,b in [('Brier',(o.pP-o.yP)**2,(o.p_mkt-o.yP)**2),('logloss',ll(o.pP,o.yP),ll(o.p_mkt,o.yP))]:
    v=(a-b).values; S=np.bincount(inv,v); N=np.bincount(inv); bs=[S[i].sum()/N[i].sum() for i in (rng.integers(0,len(S),len(S)) for _ in range(3000))]
    print(f'  {nm}: modele {a.mean():.4f} marche {b.mean():.4f} | ecart {v.mean():+.4f} IC95 (bootstrap par joueur) [{np.percentile(bs,2.5):+.4f};{np.percentile(bs,97.5):+.4f}]')
print('  moyenne predite modele %.3f marche %.3f reel %.3f'%(o.pP.mean(),o.p_mkt.mean(),o.yP.mean()))
