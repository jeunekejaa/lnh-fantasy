import pandas as pd, numpy as np, json, glob, sys
from sklearn.linear_model import LogisticRegression
L='/home/claude/lab/'
t=pd.read_pickle(L+'gm_base.pkl'); gg=pd.read_pickle(L+'gm_goalie.pkl'); gg['gameId']=gg.gameId.astype(int)
ice=gg.groupby(['gameId','team']).icetime.sum().rename('ice').reset_index()
t=t.merge(ice,on=['gameId','team'],how='left')
oi=ice.rename(columns={'team':'opp','ice':'oice'}); t=t.merge(oi,on=['gameId','opp'],how='left')
ok=(t.ice>=3500)&(t.oice>=3500); t.loc[~ok,['xgf','xga']]=np.nan
gsx=gg.assign(v=gg.xGoals-gg.goals).set_index(['gameId','gid']).v.to_dict()
H=float(sys.argv[1]) if len(sys.argv)>1 else 30; C=float(sys.argv[2]) if len(sys.argv)>2 else 0.35; KG=float(sys.argv[3]) if len(sys.argv)>3 else 30
a=0.5**(1/H)
S={}; G={}; feats={}; prev_season={}
for r in t.itertuples():
    for side in (0,):
        pass
# boucle par match (deux lignes par match) : on calcule les features AVANT de mettre à jour
t=t.sort_values(['date','gameId','home']).reset_index(drop=True)
rows=[]
def st(team,season):
    s=S.get(team)
    if s is None: s=S[team]={'w':0,'xgf':0,'xga':0,'gf':0,'ga':0,'wx':0,'season':season}
    if s['season']!=season:
        for k in ('w','xgf','xga','gf','ga','wx'): s[k]*=C
        s['season']=season
    return s
LG=3.0
for gid_,grp in t.groupby('gameId',sort=False):
    if len(grp)!=2: continue
    recs=grp.to_dict('records'); out={}
    for r in recs:
        s=st(r['team'],r['season'])
        k=8.0  # pseudo-matchs a la moyenne
        out[r['team']]=dict(xgf=(s['xgf']+k*LG)/(s['wx']+k), xga=(s['xga']+k*LG)/(s['wx']+k),
            gf=(s['gf']+k*LG)/(s['w']+k), ga=(s['ga']+k*LG)/(s['w']+k), n=s['w'])
        g=G.get(r['gid'],[0,0]); out[r['team']]['gsax']=g[0]/(g[1]+KG)
    h=[r for r in recs if r['home']==1]; a_=[r for r in recs if r['home']==0]
    if not h or not a_: continue
    h=h[0]; aw=a_[0]; fh=out[h['team']]; fa=out[aw['team']]
    rows.append(dict(gameId=gid_,season=h['season'],date=h['date'],home=h['team'],away=aw['team'],
        win=int(h['wins']==1), d_xg=(fh['xgf']-fh['xga'])-(fa['xgf']-fa['xga']),
        d_g=(fh['gf']-fh['ga'])-(fa['gf']-fa['ga']), d_gsax=fh['gsax']-fa['gsax'],
        b2b_h=h['b2b'], b2b_a=aw['b2b'], rest_d=np.clip((h['rest'] or 3),1,4)-np.clip((aw['rest'] or 3),1,4) if pd.notna(h['rest']) and pd.notna(aw['rest']) else 0,
        n_h=fh['n'],n_a=fa['n'],hx=fh['xgf'],hxa=fh['xga'],hg=fh['gf'],hga=fh['ga'],ax=fa['xgf'],axa=fa['xga'],ag=fa['gf'],aga=fa['ga'],hgs=fh['gsax'],ags=fa['gsax']))
    for r in recs:
        s=S[r['team']]
        for k_ in ('w','xgf','xga','gf','ga','wx'): s[k_]*=a
        s['w']+=1; s['gf']+=r['gf']; s['ga']+=r['ga']
        if pd.notna(r['xgf']): s['wx']+=1; s['xgf']+=r['xgf']; s['xga']+=r['xga']
        else: s['wx']*=1
        v=gsx.get((gid_,r['gid']))
        if v is not None:
            g=G.setdefault(r['gid'],[0,0]); g[0]=g[0]*0.995+v; g[1]=g[1]*0.995+1
d=pd.DataFrame(rows); d.to_pickle(L+'gm_feat.pkl')
# cotes de fermeture
od=[]
for f in glob.glob(L+'odds/2*.json'):
    for x in json.load(open(f)):
        cl=x.get('closing_line') or {}
        if cl.get('home_ml') is None or cl.get('away_ml') is None: continue
        def ip(ml): return 100/(ml+100) if ml>0 else -ml/(-ml+100)
        ph,pa=ip(cl['home_ml']),ip(cl['away_ml']); od.append((int(x['id']),ph/(ph+pa)))
od=pd.DataFrame(od,columns=['gameId','p_mkt']); d=d.merge(od,on='gameId',how='left')
def bri(p,y): return np.mean((p-y)**2)
def ll(p,y): p=np.clip(p,1e-4,1-1e-4); return -np.mean(y*np.log(p)+(1-y)*np.log(1-p))
X=['d_xg','d_g','d_gsax','b2b_h','b2b_a','rest_d']
res=[]
for s in range(2014,2027):
    tr=d[(d.season<s)&(d.season>=2011)]; te=d[d.season==s]
    for name,cols in [('equipes',['d_xg','d_g']),('+gardien',['d_xg','d_g','d_gsax']),('complet',X)]:
        mdl=LogisticRegression(C=10).fit(tr[cols],tr.win); p=mdl.predict_proba(te[cols])[:,1]
        d.loc[te.index,'p_'+name]=p
    res.append(s)
for s in range(2014,2027):
    te=d[d.season==s]; y=te.win
    line=f"{s} n={len(te):4d} domicile={bri(np.full(len(te),y.mean() if False else d[d.season<s].win.mean()),y):.4f} equipes={bri(te.p_equipes,y):.4f} +gardien={bri(te['p_+gardien'],y):.4f} complet={bri(te.p_complet,y):.4f}"
    m_=te.p_mkt.notna()
    if m_.sum()>100: line+=f" | sur {m_.sum()} avec cotes: complet={bri(te.p_complet[m_],y[m_]):.4f} marche={bri(te.p_mkt[m_],y[m_]):.4f}"
    print(line)
te=d[(d.season>=2020)&d.p_mkt.notna()]; y=te.win
print('2020-2026 cumul n',len(te),'complet',round(bri(te.p_complet,y),4),round(ll(te.p_complet,y),4),'marche',round(bri(te.p_mkt,y),4),round(ll(te.p_mkt,y),4),'equipes',round(bri(te.p_equipes,y),4))
print('acc complet',((te.p_complet>.5)==y).mean().round(3),'marche',((te.p_mkt>.5)==y).mean().round(3))
d.to_pickle(L+'gm_pred.pkl')
