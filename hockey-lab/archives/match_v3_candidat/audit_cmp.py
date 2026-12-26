import re; from paths import OUT; import pandas as pd,numpy as np
a=pd.read_parquet(OUT/'audit_full.parquet').set_index('game'); 
for c in ('audit_c1','audit_c2'):
    b=pd.read_parquet(OUT/f'{c}.parquet').set_index('game'); n=a.select_dtypes('number').columns; d=(a.loc[b.index,n]-b[n]).abs().max(); print(c,'matchs compares',len(b),'dernier',b.date.max(),'| ecart maximal toutes variables :',d.max(),d.idxmax())
src=open(__file__.replace('audit_cmp','marche'),encoding='utf-8-sig').read().replace("from dev import *;","from dev import *; D=diffs(pd.read_parquet(OUT/'audit_full.parquet')); D=D[D.season>=2013].reset_index(drop=True);").replace("pred_marche","pred_marche_audit"); exec(src.split("for s in T: q=x")[0])
# le hasard : memes variables, joueurs melanges -> doit s'effondrer ; et version sans aucun joueur
x2=x; base=SETS['equipe complet']
for s in T: k=D.season==s; D.loc[k,'equipe']=fp(D[D.season<s],D[k],base,'log',.003)
x=x.merge(D[['game','equipe']],on='game'); tab(x,['mkt','equipe','soir'],'mkt','controle : sans information joueurs')
