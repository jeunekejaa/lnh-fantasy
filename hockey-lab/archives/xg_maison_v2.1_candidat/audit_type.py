"""Fuite « type inconnu » : ampleur, et confirmation recalculee sans ces tirs ; derive de la saisie des tirs rapides."""
import numpy as np, pandas as pd; from explore_lib import pairs, ll, S
from sklearn.metrics import roc_auc_score
z=S[S.en==0]; u=z.type.astype(str)=='inconnu'; print('type inconnu : tirs / taux de but'); print(z[u].groupby('season').goal.agg(['size','mean']).round(3).T.to_string())
r=z[z.dt0<=1]; print('delai <=1 s : tirs / reel / predit'); print(r.groupby('season').agg(n=('goal','size'),reel=('goal','mean'),predit=('xg_cal','mean')).round(3).T.to_string())
q=pairs([2021,2022,2023,2024,2025]); q=q[(q.en==0)&(q.own_en==0)]; q=q[~(q.sk_for>q.sk_ag)]; k=q.type.astype(str)!='inconnu'; ev=(q.sk_for==5)&(q.sk_ag==5)
for n,m in(('sauf AN, filets gardes, tel quel',k|True),('sauf AN, filets gardes, SANS type inconnu',k),('5c5 tel quel',ev),('5c5 SANS type inconnu',ev&k)):
    d=ll(q.xg_cal[m],q.goal[m])-ll(q.mp[m],q.goal[m]); g=pd.Series(d).groupby(q.game[m].values).sum(); print(f'{n:44s} n={m.sum()} ecart {d.mean():+.5f} ±{1.96*g.std()*len(g)**.5/m.sum():.5f} AUC {roc_auc_score(q.goal[m],q.xg_cal[m]):.4f}/{roc_auc_score(q.goal[m],q.mp[m]):.4f}')
