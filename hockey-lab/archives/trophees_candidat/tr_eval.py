import pandas as pd, numpy as np, sys
L='/home/claude/lab/'; MODE=sys.argv[1]; r=pd.read_pickle(L+f'tr_{MODE}.pkl')
V=['P x D','P x D + vedettes','rythme actuel']
def ll(p,y): p=np.clip(p,1e-4,1-1e-4); return -(y*np.log(p)+(1-y)*np.log(1-p))
r['race']=r.season.astype(str)+'_'+r['T'].astype(str)
print(f'== {MODE} : {r.race.nunique()} courses (saison x date), {r.season.nunique()} saisons')
for k,y,lab in [('art','y_art','Art Ross (1er)'),('rr','y_rr','Rocket Richard (1er)'),('t3','y_t3','Top 3 points'),('t10','y_t10','Top 10 points'),('g10','y_g10','Top 10 buts')]:
    print(f'-- {lab}')
    for v in V:
        p=r[f'{v}|{k}']; yy=r[y]
        # logloss du vrai gagnant par course (k = 1er seulement), et Brier sur tous les joueurs
        s=f'   {v:18s} Brier(x1000) {1000*np.mean((p-yy)**2):.3f}  logloss {ll(p,yy).mean():.4f}'
        if k in ('art','rr'):
            pw=r[yy==1].groupby('race')[f'{v}|{k}'].sum()
            rank=r.assign(rk=r.groupby('race')[f'{v}|{k}'].rank(ascending=False,method='min'))
            wr=rank[rank[y]==1].groupby('race').rk.min()
            s+=f' | proba moyenne donnee au vrai gagnant {pw.mean():.3f} | vrai gagnant = favori {np.mean(wr==1):.2f}, dans le top 3 {np.mean(wr<=3):.2f}, top 5 {np.mean(wr<=5):.2f}'
            # par saison (bootstrap impossible avec si peu de saisons : on montre chaque saison)
            s+=' | par saison: '+' '.join(f"{a}:{b:.2f}" for a,b in r[yy==1].groupby('season')[f'{v}|{k}'].mean().items())
        else:
            s+=f' | attendu {p.groupby(r.race).sum().mean():.2f} vs reel {yy.groupby(r.race).sum().mean():.2f} par course'
        print(s)
    for v in V[:2]:
        p=r[f'{v}|{k}']; c=r.groupby(pd.cut(p,[0,.01,.05,.15,.3,.5,.7,1.0001],right=False),observed=True).agg(n=(y,'size'),predit=(f'{v}|{k}','mean'),reel=(y,'mean'))
        if k in ('art','rr','t3'): print(f'     calibration {v}:'); print('     '+c.round(3).to_string().replace('\n','\n     '))
print('-- Vedettes (>=0,8 pt/match a la date) : probabilite totale attendue vs gagnants reels, par course')
for k,y in [('art','y_art'),('rr','y_rr'),('t10','y_t10')]:
    for g,lab in [(True,'vedettes'),(False,'autres')]:
        t=r[r.star==g]; print(f'   {k:4s} {lab:9s} n={len(t):5d} reel {t[y].groupby(t.race).sum().mean():.2f} | '+' | '.join(f"{v} {t[f'{v}|{k}'].groupby(t.race).sum().mean():.2f}" for v in V))
