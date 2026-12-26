import json, unicodedata, re, numpy as np, pandas as pd
def nm(s): s=unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower(); return re.sub(r'[^a-z]','',s)
S=pd.DataFrame(json.load(open('dfo/sk_summary.json'))).set_index('playerId'); R=pd.DataFrame(json.load(open('dfo/sk_realtime.json'))).set_index('playerId')
A=pd.DataFrame({'name':S.skaterFullName,'team':S.teamAbbrevs,'gp':S.gamesPlayed,'pos':S.positionCode})
A['fp']=3*S.goals+2*S.assists+0.5*S.ppPoints+0.5*S.shPoints+0.2*S.shots+0.2*R.hits+0.4*R.blockedShots
A['fpg']=A.fp/A.gp; A['k']=A.name.map(nm)
D=json.load(open('/home/claude/ext/dfo/docs/players.json'))
rows=[]
for x in D:
    if x['isGoalie']: continue
    s=x['stats']; f=3*s['g']+2*s['a']+0.5*s['ppp']+0.2*s['sog']+0.2*s['hit']+0.4*s['blk']
    rows.append((x['name'],nm(x['name']),x['team'],x['posGroup'],f))
Q=pd.DataFrame(rows,columns=['dname','k','dteam','dpos','dfo'])
m=Q.merge(A.reset_index(),on='k',how='left')
dup=m.groupby('k').size(); m=m[~m.k.isin(dup[dup>1].index)|(pd.Series([str(a)[:2]==str(b)[:2] or str(b)[:2] in str(a) for a,b in zip(m.team,m.dteam)],index=m.index))]
m=m[m.pos.isna()|((m.dpos=='D')==(m.pos=='D'))]
print('DFO skaters',len(Q),'matched',m.playerId.notna().sum(),'unmatched:',list(m[m.playerId.isna()].dname))
V=pd.read_pickle('v5_now.pkl'); V=V[V.season==2026][['pid','v5','grp']].rename(columns={'pid':'playerId'})
m=m.dropna(subset=['playerId']).merge(V,on='playerId',how='left')
print('with v5',m.v5.notna().sum())
t=m[(m.gp>=10)&m.v5.notna()].copy(); t['dfog']=t.dfo/82
print('N test (>=10 MJ)',len(t),' MJ moyen',round(t.gp.mean(),1))
def ev(p,y): 
    a=np.polyfit(p,y,1); r=y-np.polyval(a,p)
    return np.corrcoef(p,y)[0,1], pd.Series(p).rank().corr(pd.Series(y).rank()), np.abs(r).mean()
y=t.fpg.values
for lab,p in [('Seguin (DFO)',t.dfog.values),('v5 maison',t.v5.values)]+[(f'mélange {w:.0%} DFO',w*t.dfog.values*(t.v5.mean()/t.dfog.mean())+(1-w)*t.v5.values) for w in (0.25,0.5,0.75)]:
    c,s,mae=ev(p,y); print(f'{lab:18s} r={c:.3f} rang={s:.3f} erreur moy={mae:.3f}')
# bootstrap: v5 vs DFO corr diff, and 50/50 blend vs v5
rng=np.random.default_rng(0); d1=[];d2=[]
b=0.5*t.dfog.values*(t.v5.mean()/t.dfog.mean())+0.5*t.v5.values
for _ in range(2000):
    i=rng.integers(0,len(t),len(t)); yy=y[i]
    cv=np.corrcoef(t.v5.values[i],yy)[0,1]; d1.append(np.corrcoef(t.dfog.values[i],yy)[0,1]-cv); d2.append(np.corrcoef(b[i],yy)[0,1]-cv)
for lab,d in [('DFO - v5',d1),('mélange - v5',d2)]: d=np.array(d); print(lab,'moy',round(d.mean(),3),'IC95',np.round(np.percentile(d,[2.5,97.5]),3),'P(>0)',round((d>0).mean(),2))
for g in ('F','D'):
    u=t[t.grp==g]; print(g,len(u),'DFO r',round(np.corrcoef(u.dfog,u.fpg)[0,1],3),'v5 r',round(np.corrcoef(u.v5,u.fpg)[0,1],3))
t['err_v5']=t.fpg-t.v5; t['diff']=t.dfog*(t.v5.mean()/t.dfog.mean())-t.v5
t.to_pickle('dfo/cmp.pkl')
print(t.sort_values('diff')[['dname','gp','fpg','v5','dfog']].head(6).round(2).to_string()); print(t.sort_values('diff')[['dname','gp','fpg','v5','dfog']].tail(6).round(2).to_string())
