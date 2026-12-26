"""Etat de chaque joueur a une date (passe seulement) + ce qu'il a fait ENSUITE jusqu'a la fin de la saison (la cible)."""
import json,time,numpy as np,pandas as pd; from paths import *
Y=range(2012,2027); cat=lambda d,n:pd.concat([pd.read_parquet(d/f'{n}_{y}.parquet') for y in Y],ignore_index=True); t0=time.time()
J=cat(XG,'jm'); J=J[J.pos!='G'].copy(); J['dt']=pd.to_datetime(J.date)
X=pd.read_parquet(XG/'xg_final.parquet',columns=['game','shooter','ev','en','sk_for','sk_ag','goal','xg_cal','mult','type']); X['sog']=X.ev.ne('missed-shot')*1; X['xpp']=X.xg_cal*(X.sk_for>X.sk_ag); X['gpp']=X.goal*(X.sk_for>X.sk_ag); X['xen']=X.xg_cal*X.en
a=X.groupby(['game','shooter']).agg(ix=('xg_cal','sum'),xpp=('xpp','sum'),gpp=('gpp','sum'),fen=('goal','size'),sog=('sog','sum'),mult=('mult','first')); J=J.merge(a,left_on=['game','pid'],right_index=True,how='left'); C=['G','A1','A2','ix','xpp','gpp','fen','sog','toi','toi_ev','toi_pp']; J[[c for c in C if c not in('G','A1','A2')]]=J[[c for c in C if c not in('G','A1','A2')]].fillna(0)
J=J.sort_values(['dt','game']).reset_index(drop=True); J['mult']=J.groupby('pid').mult.ffill().fillna(1); J[['toi','toi_ev','toi_pp']]/=60
M=cat(MV,'matchs'); M['season']=M.game//1000000; M['dt']=pd.to_datetime(M.date); TG=pd.concat([M[['season','game','dt','H','hs']].set_axis(['season','game','dt','team','gf'],axis=1),M[['season','game','dt','A','as_']].set_axis(['season','game','dt','team','gf'],axis=1)]).sort_values(['dt','game'])
imp={m:{b:z.set_index('pid') for b,z in pd.read_parquet(MV/f'impact_{m}.parquet').fillna(0).groupby('bloc')} for m in('ev','pp')}; d0=M.dt.min(); born={}
from pathlib import Path
for q in (ROOT/'donnees/bios3').glob('*.json'):
    b=json.loads(q.read_text()).get('b')
    if b: born[int(q.stem)]=pd.Timestamp(b)
R=[]
for y in range(2014,2027):
    cur=J[J.season==y]; tg=TG[TG.season==y]; per={k:J[J.season==y-k] for k in(1,2)}; tp={k:TG[TG.season==y-k].groupby('team').size().max() for k in(1,2)}; old=J[J.season<y].groupby('pid').size()
    P={k:v.groupby('pid')[C].sum().assign(gp=v.groupby('pid').size()) for k,v in per.items()}
    for n,T in enumerate([(y,11,1),(y,12,1),(y,12,22),(y+1,1,20),(y+1,3,1)]):
        T=pd.Timestamp(*T); 
        if y==2026: T=pd.Timestamp(2026,12,22) if n==2 else None
        if T is None: continue
        b=cur[cur.dt<T]; f=cur[cur.dt>=T]; ta,tz=tg[tg.dt<T],tg[tg.dt>=T]; 
        if len(b)<2000: continue
        z=b.groupby('pid')[C].sum(); z['gp']=b.groupby('pid').size(); z=z[z.gp>=3].add_prefix('c_'); L=b.groupby('pid').tail(10); z=z.join(L.groupby('pid')[C].sum().div(L.groupby('pid').size(),axis=0).add_prefix('l_')); la=b.groupby('pid').tail(1).set_index('pid'); z['team']=la.team; z['pos']=la.pos; z['mult']=la.mult
        for k in(1,2): z=z.join(P[k].add_prefix(f'p{k}_')); z[f'p{k}_pres']=z[f'p{k}_gp'].fillna(0)/tp[k]
        tj=ta.groupby('team').size(); z['tj']=z.team.map(tj); tot=tz.groupby('team').size() if y!=2026 else 84-tj; z['reste']=z.team.map(tot); z['pres']=(z.c_gp/z.tj).clip(upper=1); lastg=ta.groupby('team').game.apply(lambda s:list(s)[-15:]).to_dict(); pg=b[b.game.isin({g for v in lastg.values() for g in v})].groupby('pid').game.apply(set).to_dict()
        z['pres10']=[np.mean([g in pg.get(i,()) for g in lastg[t][-10:]]) for i,t in z.team.items()]; z['abs']=[next((k for k,g in enumerate(reversed(lastg[t])) if g in pg.get(i,())),15) for i,t in z.team.items()]
        j=(T-d0).days//10
        for m,cols in(('ev',['o0','d0']),('pp',['o0'])):
            bs=[k for k in imp[m] if k<=j]; q=imp[m][max(bs)]
            for c in cols: z[f'{m}_{c}']=q[c].reindex(z.index)
        z['age']=[(T-born[i]).days/365.25 if i in born else np.nan for i in z.index]; z['car']=old.reindex(z.index).fillna(0)+z.c_gp; z['isD']=(z.pos=='D')*1; z['niv']=ta.gf.mean(); tx=b.groupby('team').ix.sum()/tj; z['eqx']=z.team.map(tx); z['season']=y; z['T']=T; z['n']=n
        z['yG']=f.groupby('pid').G.sum(); z['yA']=f.groupby('pid')[['A1','A2']].sum().sum(axis=1); z['yN']=f.groupby('pid').size(); z[['yG','yA','yN']]=z[['yG','yA','yN']].fillna(0); R.append(z.reset_index())
D=pd.concat(R,ignore_index=True)
for p in('c_','p1_','p2_'):
    for c in C: D[p+c+'_m']=D[p+c]/D[p+'gp']
w=lambda c:(D['c_'+c]+.6*D['p1_'+c].fillna(0)+.35*D['p2_'+c].fillna(0)); gp=w('gp')
for c in C: mu=D.groupby(['season','isD'])['c_'+c].transform('sum')/D.groupby(['season','isD']).c_gp.transform('sum'); D['w_'+c]=(w(c)+12*mu)/(gp+12)
D['w_fin']=D.w_ix*D.mult; D['wt']=gp; D.to_parquet(OUT/'etat.parquet'); print(D.shape,f'{time.time()-t0:.0f}s'); print(D.groupby('season').size().to_dict())
q=D[(D.season==2025)&(D.n==2)].nlargest(5,'w_G'); print(q[['pid','c_gp','c_G','reste','yG','yN','w_G','w_ix','mult','abs']].round(2).to_string())
