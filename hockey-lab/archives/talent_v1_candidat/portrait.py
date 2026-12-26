"""Portrait de chaque joueur a la fin de chaque saison (et aujourd'hui), passe seulement ; puis ce qui arrive la saison SUIVANTE."""
import json,time,numpy as np,pandas as pd,scipy.sparse as sp; from scipy.linalg import cho_factor,cho_solve; from paths import *
Y=range(2012,2027); cat=lambda d,n:pd.concat([pd.read_parquet(d/f'{n}_{y}.parquet') for y in Y],ignore_index=True); t0=time.time(); HL=400
J=cat(XG,'jm'); J=J[J.pos!='G'].copy(); J['dt']=pd.to_datetime(J.date); X=pd.read_parquet(XG/'xg_final.parquet',columns=['game','shooter','goal','xg_cal','mult','sk_for','sk_ag','en','own_en'])
ev=(X.sk_for==5)&(X.sk_ag==5)&(X.en==0)&(X.own_en==0); X['xev']=X.xg_cal*ev; X['gev']=X.goal*ev; X['xpp']=X.xg_cal*(X.sk_for>X.sk_ag); X['ch']=(X.xg_cal>=.15)*1
J=J.merge(X.groupby(['game','shooter']).agg(xev=('xev','sum'),gev=('gev','sum'),xpp=('xpp','sum'),fen=('goal','size'),ch=('ch','sum'),mult=('mult','first')),left_on=['game','pid'],right_index=True,how='left')
S=cat(MV,'seq'); S=S[(S.gh==1)&(S.ga==1)&(S.nh==5)&(S.na==5)]; S['season']=S.game//1000000
L=[]
for p,a in(('h',('xh','xa','bh','ba')),('a',('xa','xh','ba','bh'))):
    for i in range(5): L.append(S[['game',f'{p}{i}','dur',*a]].set_axis(['game','pid','d5','xf','xa','bf','ba'],axis=1))
O=pd.concat(L).groupby(['game','pid'])[['d5','xf','xa','bf','ba']].sum(); J=J.merge(O,left_on=['game','pid'],right_index=True,how='left')
tt=J.groupby(['game','team'])[['d5','xf','xa']].sum()/5; J=J.merge(tt.add_prefix('t_'),left_on=['game','team'],right_index=True,how='left')
P=cat(MV,'pen'); J=J.merge(P.groupby(['game','com']).size().rename('pc'),left_on=['game','pid'],right_index=True,how='left').merge(P.groupby(['game','drw']).size().rename('pd'),left_on=['game','pid'],right_index=True,how='left')
m=pd.read_pickle(LAB/'mp_games.pkl'); print('situations MP',sorted({c.split('__')[1] for c in m if '__' in c})); m['game']=m.gameId.astype(int); s5='5on5' if 'OnIce_F_xGoals__5on5' in m else 'all'; mc={f'OnIce_F_xGoals__{s5}':'mf',f'OnIce_A_xGoals__{s5}':'ma',f'OffIce_F_xGoals__{s5}':'mof',f'OffIce_A_xGoals__{s5}':'moa','I_F_xGoals__all':'mix',f'icetime__{s5}':'mt'}; J=J.merge(m[['pid','game',*mc]].rename(columns=mc),on=['pid','game'],how='left')
C=['toi','toi_ev','toi_pp','toi_sh','G','A1','A2','xev','gev','xpp','fen','ch','d5','xf','xa','bf','ba','t_d5','t_xf','t_xa','pc','pd','mf','ma','mof','moa','mix','mt']; J[C]=J[C].fillna(0); J=J.sort_values(['dt','game']); J['mult']=J.groupby('pid').mult.ffill().fillna(1); J['un']=1
imp={k:{b:z.set_index('pid') for b,z in pd.read_parquet(MV/f'impact_{k}.parquet').fillna(0).groupby('bloc')} for k in('ev','pp')}; d0=J.dt.min(); born={}
for q in (ROOT/'donnees/bios3').glob('*.json'):
    b=json.loads(q.read_text()).get('b')
    if b: born[int(q.stem)]=pd.Timestamp(b)
# impact isole d'UNE saison (cible) : ridge independant par saison
def saison(y):
    z=S[S.season==y]; h=z[[f'h{i}' for i in range(5)]].to_numpy(); a=z[[f'a{i}' for i in range(5)]].to_numpy(); ids=np.unique(np.r_[h.ravel(),a.ravel()]); n,p=len(z),len(ids); r=np.repeat(np.arange(n),5); o=np.ones(5*n); hi,ai=np.searchsorted(ids,h.ravel()),np.searchsorted(ids,a.ravel()); ds=z.dif.clip(-2,2).values
    def M(u,v,home,d): c=np.c_[np.ones(n),np.full(n,home),d==-2,d==-1,d==1,d==2]; return sp.hstack([sp.csr_matrix((o,(r,u)),(n,p)),sp.csr_matrix((o,(r,v)),(n,p)),sp.csr_matrix(c.astype(float))]).tocsr()
    A=sp.vstack([M(hi,ai,1,ds),M(ai,hi,0,-ds)]).tocsr(); w=np.r_[z.dur,z.dur].astype(float); yv=np.r_[z.xh,z.xa]*3600/w; W=A.multiply(w[:,None]).tocsr(); G=(A.T@W).toarray(); G[np.arange(2*p),np.arange(2*p)]+=60e3; G[-6:,-6:]+=np.eye(6)*10; b=cho_solve(cho_factor(G),A.T@(yv*w)); return pd.DataFrame(dict(pid=ids,so=b[:p],sd=b[p:2*p])).set_index('pid')
R=[]
for y in range(2014,2027):
    T=J[J.season==y].dt.max()+pd.Timedelta(days=1); b=J[J.dt<T]; b=b[b.dt>T-pd.Timedelta(days=1500)]; w=.5**((T-b.dt).dt.days/HL); z=b[C+['un']].mul(w,axis=0).groupby(b.pid).sum(); c=b[b.season==y].groupby('pid').agg(gp=('un','size'),cG=('G','sum'),cA1=('A1','sum'),cA2=('A2','sum'),ctoi=('toi','sum'),team=('team','last'),pos=('pos','last'),mult=('mult','last')); z=z.join(c,how='inner'); z=z[z.gp>=15]
    j=(T-d0).days//10+1; 
    for k in('ev','pp'): bs=[q for q in imp[k] if q<=j]; q=imp[k][max(bs)].add_prefix(k+'_'); z=z.join(q)
    z['age']=[(T-born[i]).days/365.25 if i in born else np.nan for i in z.index]; z['season']=y; z['car']=J[J.dt<T].groupby('pid').size().reindex(z.index)
    if y<2026:
        n=J[J.season==y+1]; g=n.groupby('pid'); f=g[['un','toi','toi_pp','G','A1','A2','d5','xf','xa','bf','ba','xev']].sum().add_prefix('n_'); f['n_team']=g.team.first(); z=z.join(f).join(saison(y+1).add_prefix('n_'))
    R.append(z.reset_index().rename(columns={'index':'pid'}))
D=pd.concat(R,ignore_index=True); h=3600.
for c in('xev','gev','fen','ch'): D[c+'_60']=D[c]*h/D.toi_ev.clip(lower=1)
for c in('G','A1','A2','pc','pd','mix'): D[c+'_60']=D[c]*h/D.toi
D['xpp_60']=D.xpp*h/D.toi_pp.clip(lower=1800)
for c in('toi','toi_ev','toi_pp','toi_sh'): D[c+'_m']=D[c]/D.un/60
D['of']=D.xf*h/D.d5.clip(lower=1); D['oa']=D.xa*h/D.d5.clip(lower=1); od=(D.t_d5-D.d5).clip(lower=600); D['rf']=D.of-(D.t_xf-D.xf)*h/od; D['ra']=D.oa-(D.t_xa-D.xa)*h/od; D['obf']=D.bf*h/D.d5.clip(lower=1); D['oba']=D.ba*h/D.d5.clip(lower=1)
D['mpF']=D.mf*h/D.mt.clip(lower=1); D['mpA']=D.ma*h/D.mt.clip(lower=1); D['mpPct']=D.mf/(D.mf+D.ma).clip(lower=.1); D['mpOff']=D.mof/(D.mof+D.moa).clip(lower=.1); D['mpRel']=D.mpPct-D.mpOff; D['isD']=(D.pos=='D')*1; D['pts']=(D.cG+D.cA1+D.cA2)/D.gp
D.to_parquet(OUT/'portrait.parquet'); print(D.shape,s5,f'{time.time()-t0:.0f}s',D.groupby('season').size().to_dict())
