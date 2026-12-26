# Art Ross et Rocket Richard : simulation conjointe de tous les joueurs
import pandas as pd, numpy as np, sys
from scipy.stats import betabinom
L='/home/claude/lab/'; MODE=sys.argv[1]; RS=int(sys.argv[2]) if len(sys.argv)>2 else 10000
P=pd.read_pickle(L+f'pp_all_{MODE}.pkl')[['pid','season','T','M_G','M_A','c_G','c_A','c_gp','y_G','y_A','y_n']]
D=pd.read_pickle(L+f'av_pred_{MODE}.pkl')[['pid','season','T','R','rate','+ absences recentes']].rename(columns={'+ absences recentes':'pD'})
x=P.merge(D,on=['pid','season','T'],how='inner'); x[['y_G','y_A','y_n']]=x[['y_G','y_A','y_n']].fillna(0)
m=pd.read_pickle(L+'mp_games.pkl'); m=m[m.gameId.astype(str).str[4:6]=='02']
tot=m.groupby(['season','pid']).agg(G=('I_F_goals__all','sum'),A1=('I_F_primaryAssists__all','sum'),A2=('I_F_secondaryAssists__all','sum'),gp=('gameId','size')).reset_index()
tot['P']=tot.G+tot.A1+tot.A2
SG,SA=1.063/1.023,1.088/1.023   # correction vedettes, definie en DEV (relative aux autres joueurs)
rho=0.19; s_=(1-rho)/rho; a_=70; rows=[]
for (s,T),t in x.groupby(['season','T']):
    rng=np.random.default_rng(int(s)*100+T.month)
    ts=tot[tot.season==s].set_index('pid')
    # gagnants reels (saison complete, tous les joueurs) ; egalites : Art Ross -> buts, puis moins de matchs ; Richard -> partage
    best=ts.sort_values(['P','G','gp'],ascending=[False,False,True]); art=best.index[0]
    rr=set(ts.index[ts.G==ts.G.max()])
    top3P=set(best.index[:3]); top10P=set(best.index[:10]); gb=ts.sort_values('G',ascending=False); top10G=set(gb.index[:10])
    n=len(t); R=t.R.values; p=t.pD.values; lg=t.M_G.values; la=t.M_A.values; star=(lg+la)>=0.8
    N=betabinom.rvs(R,p*s_,(1-p)*s_,size=(RS,n),random_state=rng); mm=rng.gamma(a_,1/a_,(RS,n))
    U=rng.random((RS,n))
    variants={}
    for nm in ['P x D','P x D + vedettes','rythme actuel']:
        if nm=='rythme actuel':
            r=(t.c_G/t.c_gp).values; ra=(t.c_A/t.c_gp).values; Ng=np.rint(R*t.rate.clip(upper=1).values)
            G=t.c_G.values+rng.poisson(np.tile(Ng*r,(RS,1))); A=t.c_A.values+rng.poisson(np.tile(Ng*ra,(RS,1))); GP=t.c_gp.values+Ng
        else:
            fg=np.where(star,SG,1.0) if 'vedettes' in nm else 1.0; fa=np.where(star,SA,1.0) if 'vedettes' in nm else 1.0
            rng2=np.random.default_rng(int(s)*100+T.month+7)   # memes tirages pour les deux variantes P x D
            G=t.c_G.values+rng2.poisson(N*lg*fg*mm); A=t.c_A.values+rng2.poisson(N*la*fa*mm); GP=t.c_gp.values+N
        Pt=G+A
        key=Pt*1e6+G*1e3-GP+U*0.5; win=np.zeros(n); 
        np.add.at(win,np.argmax(key,axis=1),1)
        gm=G.max(axis=1,keepdims=True); co=(G==gm); rrw=co.sum(0)   # partage : chaque co-gagnant compte
        rk=np.argsort(-key,axis=1); t3=np.zeros(n); t10=np.zeros(n)
        np.add.at(t3,rk[:,:3].ravel(),1); np.add.at(t10,rk[:,:10].ravel(),1)
        kG=G*1e3+U*0.5; rg=np.argsort(-kG,axis=1); g10=np.zeros(n); np.add.at(g10,rg[:,:10].ravel(),1)
        variants[nm]=(win/RS,rrw/RS,t3/RS,t10/RS,g10/RS)
    for i,pid in enumerate(t.pid.values):
        row=dict(season=s,T=T,pid=pid,star=bool(star[i]),y_art=int(pid==art),y_rr=int(pid in rr),y_t3=int(pid in top3P),y_t10=int(pid in top10P),y_g10=int(pid in top10G))
        for nm,v in variants.items():
            for k,arr in zip(['art','rr','t3','t10','g10'],v): row[f'{nm}|{k}']=arr[i]
        rows.append(row)
    print(s,T.date(),'joueurs',n,'| Art Ross reel',art,'dans la simulation:',art in set(t.pid),'| Richard',rr,flush=True)
pd.DataFrame(rows).to_pickle(L+f'tr_{MODE}.pkl')
