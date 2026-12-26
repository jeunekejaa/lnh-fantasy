"""Gestes, confiance de l'entraineur, contexte : une ligne par joueur-saison. 100 % donnees LNH + xG maison."""
import gzip,json,time,numpy as np,pandas as pd; from concurrent.futures import ProcessPoolExecutor; from paths import *
K={'takeaway':'playerId','giveaway':'playerId','hit':'hittingPlayerId','blocked-shot':'blockingPlayerId','faceoff':'winningPlayerId'}
def ev(f):
    p=json.load(gzip.open(f,'rt',encoding='utf-8'))['pbp']; H=p['homeTeam']['id']; tm={r['playerId']:int(r['teamId']==H) for r in p['rosterSpots']}; o=[]
    for e in p['plays']:
        k=e['typeDescKey']; d=e.get('details') or {}
        if k not in K or d.get(K[k]) not in tm: continue
        s=e['timeInPeriod']; a=d[K[k]]; b=d.get('hitteePlayerId') or d.get('losingPlayerId') or 0
        o.append((p['id'],(e['periodDescriptor']['number']-1)*1200+int(s[:-3])*60+int(s[-2:]),k[0],a,b,tm[a],d.get('zoneCode') or '',tm[a]==int(d.get('eventOwnerTeamId')==H)))
    return o
def saison(y):
    with ProcessPoolExecutor(7) as ex: E=pd.DataFrame([r for q in ex.map(ev,sorted((LAB/f'nhl_raw/{y}').glob('*.json.gz')),chunksize=25) for r in q],columns=['game','t','k','p','p2','home','zone','coh'])
    J=pd.read_parquet(XG/f'jm_{y}.parquet',columns=['game','pid','team','home','pos','toi','toi_ev']); J=J[J.pos!='G']; M=pd.read_parquet(MV/f'matchs_{y}.parquet')
    X=pd.read_parquet(XG/f'xg_final.parquet',columns=['season','game','t','home','xg_cal'],filters=[('season','==',y)])
    # --- gestes, corriges de la generosite du marqueur de chaque arena
    E=E.merge(M[['game','H']],on='game'); rk=E.groupby(['H','k']).size()/M.groupby('H').size().reindex(E.H.unique()).rename_axis('H'); rk=rk/rk.groupby('k').transform('mean'); E['w']=1/rk.reindex(pd.MultiIndex.from_frame(E[['H','k']])).values
    # xG de l'equipe moins celui de l'adversaire dans les 10 s qui suivent le geste
    X=X.sort_values(['game','t']); kx=X.game.values*100000+X.t.values; cs=np.r_[0,np.cumsum(X.xg_cal.values*np.where(X.home==1,1,-1))]; ke=E.game.values*100000+E.t.values; E['suite']=(cs[np.searchsorted(kx,ke+10,'right')]-cs[np.searchsorted(kx,ke,'right')])*np.where(E.home==1,1,-1)
    G=pd.DataFrame(index=np.unique(J.pid))
    for k,n in(('t','vol'),('g','perte'),('h','echec'),('b','bloc')): z=E[E.k==k]; G[n]=z.groupby('p').w.sum(); G['s_'+n]=z.groupby('p').suite.sum()
    G['recu']=E[E.k=='h'].groupby('p2').w.sum(); G['mg']=E[E.k=='f'].groupby('p').size(); G['mp']=E[E.k=='f'].groupby('p2').size()
    # --- qui est sur la glace, quand
    S=pd.read_parquet(MV/f'seq_{y}.parquet'); S=S[S.t0<3900].reset_index(drop=True); five=(S.nh==5)&(S.na==5)&(S.gh==1)&(S.ga==1); hc,ac=[f'h{i}' for i in range(6)],[f'a{i}' for i in range(6)]; tq=J.groupby('pid').toi_ev.mean()/60; q=lambda c:np.nanmean(np.where(S[c].values>0,tq.reindex(S[c].values.ravel()).values.reshape(len(S),-1),np.nan),axis=1); S['qh'],S['qa']=q(hc),q(ac)
    F=E[E.k=='f'].drop_duplicates(['game','t']); S=S.merge(F[['game','t','home','zone']].rename(columns={'home':'fo'}),left_on=['game','t0'],right_on=['game','t'],how='left'); assert len(S)==len(five) and S.index.equals(five.index); L=[]
    for hm,c,on,od,opp in((1,hc,'gh','ga','qa'),(0,ac,'ga','gh','qh')):
        dif=S.dif*(1 if hm else -1); oz=np.where(S.fo==hm,S.zone=='O',S.zone=='D'); dz=np.where(S.fo==hm,S.zone=='D',S.zone=='O'); ff=five.values&S.zone.notna().values; late=(S.t0>=3000)&(S.t0<3600)
        V=dict(d5=S.dur*five,dcle=S.dur*(five&late&(dif.abs()<=1)),dmene=S.dur*(late&five&(dif==1)),dtire=S.dur*(late&five&(dif==-1)),d6def=S.dur*(S[od]==0)*(S[on]==1),d6att=S.dur*(S[on]==0),dprol=S.dur*(S.t0>=3600),oz=oz*ff,dz=dz*ff,qopp=S[opp].fillna(0)*S.dur*five)
        W=pd.DataFrame(V).astype(float); W['game']=S.game.values; W['home']=hm; T=W.groupby(['game','home'])[list(V)].sum()
        for a in c: m=S[a].values>0; z=W[m].copy(); z['pid']=S[a].values[m]; L.append(z)
        L[-1].attrs={}; (TT:=globals().setdefault('TT',{}))[hm]=T
    P=pd.concat(L).groupby(['game','home','pid']).sum().reset_index().merge(pd.concat(TT.values()).add_prefix('T_'),left_on=['game','home'],right_index=True); C=list(V); A=P.groupby('pid')[C+['T_'+c for c in C]].sum(); G=G.join(A).join(J.groupby('pid')[['toi','toi_ev']].sum())
    r=J.sort_values('game').groupby('pid').toi; G['toi_fin']=r.apply(lambda s:s.tail(20).mean()/s.mean()-1); G['toi_var']=r.std()/r.mean(); G['season']=y
    print(y,len(E),'gestes',len(G),'joueurs | equipe du geste coherente',{k:round(v,3) for k,v in E.groupby('k').coh.mean().items()},'| presence cle',round(G.dcle.sum()/G.T_dcle.sum(),2),f'{time.time()-t0:.0f}s',flush=True); return G.rename_axis('pid').reset_index()
if __name__=='__main__': t0=time.time(); pd.concat([saison(y) for y in range(2012,2027)]).to_parquet(OUT/'gestes.parquet')
