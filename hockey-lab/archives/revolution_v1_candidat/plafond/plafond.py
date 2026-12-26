"""Le plafond : quelle correlation un devin parfait (qui connait le vrai talent de la saison suivante) obtiendrait-il ? = racine de la fiabilite de la cible (matchs pairs contre impairs, Spearman-Brown, par position). Saisons cibles 2017-2020."""
import sys,pathlib; sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent)); import banc; from banc import *
X=pd.read_parquet(R0/'lab/xg_v2/xg_final.parquet',columns=['season','game','team','opp','shooter','goal','sk_for','sk_ag','en','own_en','xg_cal']+[f'{c}{i}' for c in 'FA' for i in range(6)]); L=[]; X=X[X.season.between(2017,2020)]
E5=X[(X.sk_for==5)&(X.sk_ag==5)&(X.en==0)&(X.own_en==0)]
def par(df,cols,v,nm): return pd.concat([df[['game',c]+v].rename(columns={c:'pid'}) for c in cols]).query('pid>0').groupby(['game','pid'])[v].sum().add_prefix(nm)
f=par(E5,[f'F{i}' for i in range(6)],['xg_cal','goal'],'f_'); a=par(E5,[f'A{i}' for i in range(6)],['xg_cal','goal'],'a_'); s=E5.rename(columns={'shooter':'pid'}).groupby(['game','pid'])[['xg_cal']].sum().add_prefix('s_'); t=E5.groupby(['game','team'])[['xg_cal','goal']].sum()
J=pd.concat([pd.read_parquet(R0/f'lab/xg_v2/jm_{y}.parquet') for y in range(2017,2021)]); J=J[J.pos!='G'].set_index(['game','pid']); J=J.join(f).join(a).join(s).fillna({c:0 for c in('f_xg_cal','f_goal','a_xg_cal','a_goal','s_xg_cal')}); J=J.reset_index()
for c,q in(('tf','team'),('ta','opp')): J=J.merge(t.rename(columns={'xg_cal':c+'x','goal':c+'g'}).rename_axis(['game',q]).reset_index(),on=['game',q],how='left')
J=J.fillna(0); te=J.groupby(['game','team']).toi_ev.sum()/5; J['tt']=te.reindex(pd.MultiIndex.from_frame(J[['game','team']])).values
def mes(z):
    k=z.groupby(['season','pid']).agg(isD=('pos',lambda p:int(p.iloc[0]=='D')),gp=('game','size'),toi=('toi_ev','sum'),tt=('tt','sum'),**{c:(c,'sum') for c in('f_xg_cal','a_xg_cal','f_goal','a_goal','s_xg_cal','tfx','tax','tfg','tag','G','A1','toi_')} if 0 else {}) if 0 else z.assign(isD=(z.pos=='D').astype(int)).groupby(['season','pid']).agg(isD=('isD','first'),gp=('game','size'),toi=('toi_ev','sum'),tot=('toi','sum'),tt=('tt','sum'),fx=('f_xg_cal','sum'),ax=('a_xg_cal','sum'),fg=('f_goal','sum'),ag=('a_goal','sum'),sx=('s_xg_cal','sum'),tfx=('tfx','sum'),tax=('tax','sum'),tfg=('tfg','sum'),tag=('tag','sum'),A1=('A1','sum'))
    on=lambda n:k[n]/k.toi*3600; off=lambda n,m:(k[m]-k[n])/(k.tt-k.toi).clip(lower=1)*3600
    k['chances']=on('sx'); k['passes']=k.A1/k.tot*3600; k['attaque (xG rel.)']=on('fx')-off('fx','tfx'); k['defense (xG rel.)']=on('ax')-off('ax','tax'); k['defense (buts rel.)']=on('ag')-off('ag','tag'); k['net buts rel.']=on('fg')-off('fg','tfg')-k['defense (buts rel.)']; return k
J['n']=J.groupby(['season','pid']).game.rank().astype(int); p,i,z=(mes(q) for q in(J[J.n%2==0],J[J.n%2==1],J)); m=z.index[(z.gp>=20)&(z.toi>9000)]; m=m.intersection(p.index).intersection(i.index)
for c in p.columns[-6:]:
    h=[z.loc[m].reset_index().season,z.loc[m].isD.values]; ce=lambda q:q.loc[m,c].reset_index(drop=True).pipe(lambda v:(v-v.groupby(h).transform('mean'))/v.groupby(h).transform('std')); u_,v_=ce(p),ce(i); w=z.loc[m].toi.values; o=[]
    for d in(0,1): e=z.loc[m].isD.values==d; r=np.average(u_[e]*v_[e],weights=w[e])/np.sqrt(np.average(u_[e]**2,weights=w[e])*np.average(v_[e]**2,weights=w[e])); o.append(np.sqrt(max(0,2*r/(1+r))))
    print(f'{c:22s} plafond attaquants {o[0]:.3f} defenseurs {o[1]:.3f}')
print('n',len(m)); q=D[D.season.between(2016,2019)&(D.gp>=20)&(D.n_d5>9000)]; zz=z.swaplevel(); 
for a_,b_ in(('n_so','attaque (xG rel.)'),('n_sd','defense (xG rel.)'),('y_net','net buts rel.')): v=zz[b_].reindex(pd.MultiIndex.from_arrays([q.pid,q.season+1])).values; ok=~np.isnan(v)&q[a_].notna().values; print(a_,'contre',b_,round(np.corrcoef(q[a_].values[ok],v[ok])[0,1],3))