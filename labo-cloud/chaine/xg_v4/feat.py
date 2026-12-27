"""Variables du xG v2. Tout est connu AVANT le tir ; biais d'arena = matchs deja joues seulement."""
import json, numpy as np, pandas as pd
from paths import LAB, OUT, ROOT
KT={'aucun':0,'faceoff':1,'hit':2,'giveaway':3,'takeaway':4,'shot-on-goal':5,'missed-shot':6,'blocked-shot':7,'penalty':8,'goal':9,'tir-court':11}
def hands():
    p=OUT/'mains.json'; h=json.loads(p.read_text()) if p.exists() else {}
    if not h:
        for f in (ROOT/'donnees/bios3').glob('*.json'): h[f.stem]=json.loads(f.read_text()).get('hand')
    return h
def load(years):
    ok=[y for y in years if (OUT/f'tirs_{y}.parquet').exists()]; miss=sorted(set(years)-set(ok))
    if miss: print('ATTENTION feat.load : saisons de tirs absentes',miss,flush=True)   # (chaine) au lieu d'une erreur
    s=pd.concat([pd.read_parquet(OUT/f'tirs_{y}.parquet') for y in ok],ignore_index=True); return feats(s)
def feats(s):
    s=s.sort_values(['game','t'],kind='stable').reset_index(drop=True); n={}
    h=pd.Series({int(k):v for k,v in hands().items()}); hd=s.shooter.map(h).map({'R':1.,'L':-1.})
    s['main']=hd; s['ycote']=s.Y*hd                      # >0 / <0 : aile naturelle ou opposee, avec la profondeur
    s['type']=s.type.astype('category')
    for i in range(4):
        s[f'k{i}']=s[f'k{i}'].map(KT).fillna(10).astype('int8'); s[f'dt{i}']=s[f'dt{i}'].clip(upper=120)
    s['d0']=np.hypot(s.X-s.x0,s.Y-s.y0); s['v0']=s.d0/s.dt0.clip(lower=.5); s['dy0']=(s.Y-s.y0).abs()
    s['royal']=((s.Y*s.y0<0)&(s.x0>54)&(s.same0==1)&(s.dt0<=3)).astype('int8')     # traverse l'axe central
    a0=np.degrees(np.arctan2(s.y0,89-s.x0)); a=np.degrees(np.arctan2(s.Y,89-s.X)); s['dang']=(a-a0).abs(); s['vang']=s.dang/s.dt0.clip(lower=.5)
    s['d10']=np.hypot(s.x0-s.x1,s.y0-s.y1); s['v1']=s.d10/(s.dt1-s.dt0).clip(lower=.5)
    shot=s[['k0','k1','k2']].isin([5,6,7]).to_numpy()
    s['reb']=((shot[:,0])&(s.same0==1)&(s.dt0<=3)).astype('int8'); s['reb2']=(s.reb.eq(1)&shot[:,1]&(s.same1==1)&(s.dt1<=6)).astype('int8')
    s['vzone']=(s.X-s.zx)/s.tzone.clip(lower=.5); s['tzone']=s.tzone.clip(upper=120); s['tfo']=s.tfo.clip(upper=300); s['tstate']=s.tstate.clip(upper=300); s['glast']=s.glast.clip(upper=600)
    s['adv']=s.sk_for-s.sk_ag; s['long']=(s.per%2==0).astype('int8'); s['dage']=s.ageA-s.ageF; s['diffc']=s['diff'].clip(-4,4)
    s['cap']=np.degrees(np.arctan2(6*(89-s.X),(89-s.X)**2+s.Y**2-9)).where(s.X<89,0)   # ouverture du filet vue par le tireur
    # biais de saisie par arena et niveau de la ligue
    g=s.groupby(['season','game','arena'],observed=True).agg(n=('dist','size'),d=('dist','sum'),y=('Y',lambda v:v.abs().sum()),gl=('goal','sum'),ns=('en','sum')).reset_index().sort_values('game')
    for c,o in (('d','biais_d'),('y','biais_y')):
        cu=lambda k,v:g.groupby(k,observed=True)[v].cumsum()-g[v]
        an,ac,ln,lc=cu(['season','arena'],'n'),cu(['season','arena'],c),cu('season','n'),cu('season',c); lm=(lc/ln.clip(lower=1)); g[o]=((ac+2000*lm)/(an+2000)-lm).where(ln>=500,0)
    return s.merge(g[['game','biais_d','biais_y']],on='game',how='left')
BASE=['dist','ang','X','Y','type','sk_for','sk_ag','adv','en','own_en','diffc','per','ot','home','reb','k0','same0','dt0','x0','y0','d0','v0','dang','tfo','main','ycote']
SEQ=['k1','same1','dt1','x1','y1','k2','same2','dt2','x2','y2','k3','same3','dt3','v1','d10','royal','dy0','vang','reb2']
ZONE=['tzone','zx','zsame','vzone','fox','cap']
PRESS=['att5','att15','att40','gw60','gw300','gtot','glast']
FAT=['ageF','maxF','minF','ageA','maxA','minA','dage','sage','long','tper','tstate']
AREN=['biais_d','biais_y']
FULL=BASE+SEQ+ZONE+PRESS+FAT+AREN
ll=lambda p,y:-np.where(np.asarray(y)==1,np.log(np.clip(p,1e-6,1)),np.log(np.clip(1-p,1e-6,1)))
