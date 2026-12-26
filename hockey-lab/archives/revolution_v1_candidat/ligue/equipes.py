"""Etape 2 : table equipe-saison (cibles 2016..2020). -> lab/revolution_v1/ligue/equipes.parquet (+ alignements.parquet)
Glace reelle (r) : minutes vraiment jouees en y. Glace prevue (p) : joueurs vus dans les 5 premiers matchs de l'equipe, minutes par match de la saison d'avant.
Joueur sans note : 25e percentile de sa position (taux par heure). impairs/pairs : matchs 1,3,5.. contre 2,4,6.. de chaque equipe."""
import sys,pathlib,numpy as np,pandas as pd; R0=pathlib.Path(__file__).resolve().parent.parent.parent; L=R0/'lab'; O=L/'revolution_v1/ligue'; XG=L/'xg_v2'; MV=L/'match_v3'
N=pd.read_parquet(O/'notes.parquet'); N['cible']=N.season+1; Z=[c for c in N if c.startswith('z_')]
CO=['jo_b','jd_b','jo_n','jd_n','tir','an','tan','dn','pun']; EX=dict(jo_b='ev',jd_b='ev',jo_n='ev',jd_n='ev',tir='ev',an='pp',tan='pp',dn='sh',pun='toi',**{c:'ev' for c in Z}); CO=CO+Z
X=pd.read_parquet(XG/'xg_final.parquet',columns=['season','game','team','opp','goal','xg_cal','en']); X=X[X.season.between(2015,2020)]
FR=lambda t:t.replace({53:59,68:59}); T=[]; AL=[]
for y in range(2015,2021):
    m=pd.read_parquet(MV/f'matchs_{y}.parquet'); m=m[m.game//10000%100==2]; hw=m.hs>m.as_
    l=pd.concat([pd.DataFrame(dict(game=m.game,date=m.date,team=m.H,opp=m.A,dom=1,gfT=m.hs,gaT=m.as_,fin=m.fin,w=hw)),pd.DataFrame(dict(game=m.game,date=m.date,team=m.A,opp=m.H,dom=0,gfT=m.as_,gaT=m.hs,fin=m.fin,w=~hw))]).sort_values(['team','date','game'])
    l['pts']=np.where(l.w,2,(l.fin!='REG')*1); l['k']=l.groupby('team').cumcount(); x=X[(X.season==y)&(X.game.isin(m.game))]; x0=x[x.en==0]
    a=x0.groupby(['game','team'])[['goal','xg_cal']].sum().rename(columns=dict(goal='gf',xg_cal='xgf')); b=x0.groupby(['game','opp'])[['goal','xg_cal']].sum().rename(columns=dict(goal='ga',xg_cal='xga')); b.index.names=['game','team']; ef=x[x.en==1].groupby(['game','team']).goal.sum().rename('enf'); ea=x[x.en==1].groupby(['game','opp']).goal.sum().rename('ena'); ea.index.names=['game','team']
    l=l.set_index(['game','team']).join([a,b,ef,ea]).fillna(0).reset_index(); l['so']=(l.fin=='SO')*1.; l['ot']=(l.fin=='OT')*1.; l['sow']=l.so*l.w; l['otw']=l.ot*l.w; l['season']=y; l['reg_dg']=np.where(l.fin=='REG',l.gfT-l.gaT,0); l['un']=((l.gfT-l.gaT).abs()==1)&(l.fin=='REG'); l['unw']=l.un&l.w; AL.append(l)
    c=['pts','gf','ga','xgf','xga','enf','ena','so','sow','ot','otw','un','unw']; g=l.groupby('team'); t=g[c].mean(); t['n']=g.size()
    for h in(0,1): t=t.join(l[l.k%2==h].groupby('team')[c].mean().add_suffix(f'_{h}')); t=t.join(l[(l.k<l.groupby('team').k.transform('max')/2)==(h==0)].groupby('team')[['pts','gf','ga','xgf','xga']].mean().add_suffix(f'_m{h}'))
    if y>=2016:
        j=pd.read_parquet(XG/f'jm_{y}.parquet'); j=j[j.game.isin(m.game)]; j=j[j.pos!='G'].rename(columns=dict(toi_ev='ev',toi_pp='pp',toi_sh='sh')); j['isD']=(j.pos=='D')*1; nn=N[N.cible==y].drop(columns=['isD','season','team','cible']); j=j.merge(l[['game','team','k']],on=['game','team'])
        qt=N[(N.cible==y)&(N.gp>=1)].groupby('isD')[CO].quantile(.25)
        r=j.groupby(['team','pid','isD'])[['toi','ev','pp','sh']].sum().reset_index(); r=r.merge(t.n.rename('nm'),left_on='team',right_index=True); r[['toi','ev','pp','sh']]=r[['toi','ev','pp','sh']].div(r.nm,axis=0)
        p=j[j.k<5].groupby(['team','pid','isD']).size().rename('g5').reset_index().sort_values('g5').drop_duplicates('pid',keep='last')
        out={}
        for nm,f in(('r',r),('p',p)):
            f=f.merge(nn,on='pid',how='left'); f['sans']=f.jo_b.isna()
            for c_ in CO: f[c_]=f[c_].where(~f.sans,f.isD.map(qt[c_]))
            if nm=='p':
                for u,v in(('toi','toi_m'),('ev','toi_ev_m'),('pp','toi_pp_m'),('sh','toi_sh_m')): f[u]=f[v].where(~f.sans,f.isD.map(nn.merge(N[['pid','isD']].drop_duplicates('pid'),on='pid').groupby('isD')[v].quantile(.25)))*60   # minutes -> secondes
                for u in('toi','ev','pp','sh'):                                                                                       # memes minutes totales pour toutes les equipes, par position
                    s=f.groupby(['team','isD'])[u].transform('sum'); f[u]=f[u]/s.clip(lower=1)*f.isD.map(r.groupby(['team','isD'])[u].sum().groupby('isD').mean())
            for c_ in CO: t[c_+'_'+nm]=(f[c_]*f[EX[c_]]/3600).groupby(f.team).sum()
            t['sans_'+nm]=(f.toi*f.sans).groupby(f.team).sum()/f.toi.groupby(f.team).sum()
            f['nt']=f.jo_b+f.jd_b+f.tir; f['nt']-=(f.nt*f.ev).groupby(f.isD).transform('sum')/f.ev.groupby(f.isD).transform('sum'); f['sq']=f.nt**2
            w=f.ev/f.groupby('team').ev.transform('sum'); mu=(w*f.nt).groupby(f.team).sum(); t['disp_'+nm]=(w*f.sq).groupby(f.team).sum()-mu**2                      # ecart entre vedettes et maillons faibles
    t['season']=y; T.append(t.reset_index())
E=pd.concat(T,ignore_index=True); E['fr']=FR(E.team); E.to_parquet(O/'equipes.parquet'); pd.concat(AL).to_parquet(O/'matchs_equipe.parquet'); e=E[E.season>=2016]; print(E.groupby('season').agg(n=('team','size'),m=('n','mean'),pts=('pts','mean'),gf=('gf','mean'),xgf=('xgf','mean'),sr=('sans_r','mean'),sp=('sans_p','mean')).round(3)); print(e[[c for c in e if c.endswith(('_p','_r')) and not c.startswith('z')]].std().round(3).to_dict())
