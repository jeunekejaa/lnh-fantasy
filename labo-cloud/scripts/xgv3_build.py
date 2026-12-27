# xG v3 : assemble lab/xg_v3/xg_by_season/{2013..2025}.pkl au format de lab/maison/xg_by_season (xg remplace par v3 w3 geo)
# 2013-2020 : lab/xg_v3/pred_geo_w3_early.pkl ; 2021-2025 : kodo_idees/07_xg_3saisons/pred_geo_w3.pkl ; 2026 : xgv3_s26.py
import pandas as pd, numpy as np
L='/home/claude/lab/'; O=L+'xg_v3/'; K=['game','per','t','shooter','x','y','goal']
P=pd.concat([pd.read_pickle(O+'pred_geo_w3_early.pkl'),pd.read_pickle(L+'kodo_idees/07_xg_3saisons/pred_geo_w3.pkl')])
for y in range(2013,2026):
    m=pd.read_pickle(L+f'maison/xg_by_season/{y}.pkl'); p=P[P.season==y]
    assert len(m)==len(p) and m.index.equals(p.index) and (m[K].values==p[K].values).all(), y
    out=m.copy(); out['xg']=p.p.values.astype('float32'); out.to_pickle(O+f'xg_by_season/{y}.pkl')
    print(y,len(out),'buts',int(out.goal.sum()),'xG v3/buts %.3f'%(out.xg.sum()/out.goal.sum()),'v1/buts %.3f'%(m.xg.sum()/m.goal.sum()))
