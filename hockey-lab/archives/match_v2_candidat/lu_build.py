import pandas as pd, numpy as np
L='/home/claude/lab/'
m=pd.read_pickle(L+'mp_games.pkl'); m=m[m.season>=2014].copy(); m['gameId']=m.gameId.astype(int)
b=pd.read_pickle(L+'gm_base.pkl')[['gameId','team','opp','date','xgf','xga','home','season']]
m['TF']=(m.OnIce_F_xGoals__all+m.OffIce_F_xGoals__all).round(2)
m['TA']=(m.OnIce_A_xGoals__all+m.OffIce_A_xGoals__all).round(2)
# 1) grappes dans chaque match : TF identique entre coequipiers
m['cl']=m.groupby('gameId').TF.transform(lambda s: (s>s.median()).astype(int) if s.nunique()>1 else 0)
# grappes robustes : regrouper par valeur TF arrondie
m['clk']=m.gameId.astype(str)+'_'+m.TF.round(1).astype(str)
# 2) attribution directe la ou l'xG equipe est connu
bb=b.dropna(subset=['xgf'])
x=m[['pid','gameId','TF','TA','clk']].merge(bb[['gameId','team','xgf','xga']],on='gameId')
x['err']=(x.TF-x.xgf).abs()+(x.TA-x.xga).abs()
x=x.sort_values('err').drop_duplicates(['pid','gameId']); x=x[x.err<0.15]
m=m.merge(x[['pid','gameId','team']],on=['pid','gameId'],how='left')
d=b.set_index(['gameId']).date.groupby(level=0).first(); m['date']=pd.to_datetime(m.gameId.map(d))
m=m.dropna(subset=['date']).sort_values(['date','gameId']).reset_index(drop=True)
# 3) sinon : equipe la plus proche dans le temps du joueur, vote par grappe, verifiee contre les 2 equipes du match
known=m.dropna(subset=['team'])[['pid','date','team']].sort_values('date')
miss=m[m.team.isna()][['pid','date','gameId','clk']].reset_index()
miss=miss.sort_values('date')
p1=pd.merge_asof(miss,known.rename(columns={'team':'tb'}),on='date',by='pid',direction='backward')
p2=pd.merge_asof(miss,known.rename(columns={'team':'tf'}),on='date',by='pid',direction='forward')
miss=miss.assign(g=p1.set_index('index').tb.reindex(miss['index']).values)
miss['g']=miss.g.fillna(pd.Series(p2.set_index('index').tf.reindex(miss['index']).values,index=miss.index))
teams=b.groupby('gameId').team.apply(set).to_dict()
vote=miss.dropna(subset=['g']).groupby('clk').g.agg(lambda s:s.value_counts().index[0])
miss['team2']=miss.clk.map(vote)
miss['okk']=[t2 in teams.get(g,()) for t2,g in zip(miss.team2,miss.gameId)]
m.loc[miss[miss.okk]['index'],'team']=miss[miss.okk].team2.values
m=m.dropna(subset=['team'])
sz=m.groupby(['gameId','team']).size(); print('equipe-matchs',len(sz),'taille',sz.describe().round(1).to_dict())
good=sz[(sz>=16)&(sz<=20)].index; m=m.set_index(['gameId','team']).loc[good].reset_index()
print('gardes',len(good),'matchs complets',(pd.Series([g for g,_ in good]).value_counts()==2).sum())
m.to_pickle(L+'lu_games.pkl')
