"""Evenements bruts LNH par joueur-saison : passes par situation, tirs bloques, gestes par zone, punitions mineures."""
import gzip,json,time,collections,pandas as pd; from concurrent.futures import ProcessPoolExecutor; from paths import *
def ev(f):
    p=json.load(gzip.open(f,'rt',encoding='utf-8'))['pbp']; H=p['homeTeam']['id']; tm={r['playerId']:r['teamId'] for r in p['rosterSpots']}; c=collections.Counter(); y=p['id']//1000000
    for e in p['plays']:
        if e['periodDescriptor'].get('periodType')=='SO': continue
        k=e['typeDescKey']; d=e.get('details') or {}; s=str(e.get('situationCode') or '').zfill(4); sit=''
        if k=='goal':
            t=d.get('eventOwnerTeamId'); f,a=(int(s[2]),int(s[1])) if t==H else (int(s[1]),int(s[2])); vide=(s[0] if t==H else s[3])=='0'
            if vide: continue
            sit='ev' if f==a==5 else 'an' if f>a else 'x'
            for n in (1,2):
                q=d.get(f'assist{n}PlayerId')
                if q: c[y,q,f'p{n}_{sit}']+=1
        elif k=='blocked-shot':
            q=d.get('shootingPlayerId'); b=d.get('blockingPlayerId'); z=s in('1551',)
            if q and tm.get(q)!=tm.get(b): c[y,q,'tb']+=1; c[y,q,'tb_ev']+=z                      # son tir tente, bloque par l'adversaire
            if b and tm.get(q)!=tm.get(b): c[y,b,'bloque']+=z
        elif k in('takeaway','giveaway'):
            q=d.get('playerId'); z=d.get('zoneCode')
            if q and tm.get(q)==d.get('eventOwnerTeamId'): c[y,q,('vol_' if k[0]=='t' else 'perte_')+str(z)]+=1
        elif k=='hit' and d.get('zoneCode')=='O' and d.get('hittingPlayerId'): c[y,d['hittingPlayerId'],'mec_O']+=1
        elif k=='penalty' and d.get('typeCode')=='MIN':
            n=2 if d.get('duration')==4 else 1
            if d.get('committedByPlayerId'): c[y,d['committedByPlayerId'],'min_prise']+=n; c[y,d['committedByPlayerId'],'min_prise_O']+=n*(d.get('zoneCode')=='O')
            if d.get('drawnByPlayerId'): c[y,d['drawnByPlayerId'],'min_prov']+=n
    return c
if __name__=='__main__':
    t0=time.time(); F=[f for y in range(2012,2027) for f in sorted((LAB/f'nhl_raw/{y}').glob('*.json.gz'))]; T=collections.Counter()
    with ProcessPoolExecutor(7) as ex:
        for c in ex.map(ev,F,chunksize=40): T.update(c)
    R=pd.Series(T).unstack(fill_value=0); R.index.names=['season','pid']; R=R.drop(columns=[c for c in R if c.endswith('None')]).fillna(0).reset_index(); R.to_parquet(OUT/'bruts.parquet'); print(len(F),'matchs',R.shape,f'{time.time()-t0:.0f}s'); print(R.groupby('season').sum().drop(columns='pid').to_string()); print(R[(R.pid==8481540)&(R.season>=2025)].T.to_string())