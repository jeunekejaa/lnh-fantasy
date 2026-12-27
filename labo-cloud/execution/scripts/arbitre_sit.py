"""Arbitrage des matchs suspects : quand le play-by-play et les presences different sur la situation d'un tir,
lequel est coherent avec les penalites en cours (penalite mineure < 120 s, majeure < 300 s, sauf penalites coincidentes)
et avec la force officielle des buts (landing) ? -> lab/xg_v4/situation_corrigee.json (liste des matchs dont le situationCode est remplace)."""
import sys; sys.path.insert(0,'/home/claude/scripts/execution')
import json,gzip,pandas as pd,numpy as np
from concurrent.futures import ProcessPoolExecutor
from sitlib import arrays,code_at,sec
L='/home/claude/lab/'
def special(c):
    if not c or len(c)!=4: return None
    ag,ak,hk,hg=map(int,c); return ag==1 and hg==1 and ak!=hk
def one(a):
    g,y=a; d=json.load(gzip.open(f'{L}nhl_raw/{y}/{g}.json.gz','rt')); H,A,cnt,T=arrays(d); P=d['pbp']['plays']
    pen=[((e['periodDescriptor']['number']-1)*1200+sec(e['timeInPeriod']),(e.get('details') or {}).get('duration') or 2) for e in P if e['typeDescKey']=='penalty']
    def active(t): return any(0<=t-tp<=(60*du if du in(2,4,5) else 0) for tp,du in pen)
    np_=nb=dis=0
    for e in P:
        if e['typeDescKey'] in('shot-on-goal','missed-shot','goal','blocked-shot') and e['periodDescriptor'].get('periodType')!='SO':
            t=(e['periodDescriptor']['number']-1)*1200+sec(e['timeInPeriod']); c=code_at(H,A,cnt,T,t,3); pc=e.get('situationCode')
            if c!=pc and pc:
                dis+=1; act=active(t); sp,ss=special(pc),special(c)
                if sp!=ss:  # une seule source voit un AN
                    if (sp and act) or (ss and not act): np_+=1
                    else: nb+=1
    return dict(game=g,desaccords=dis,penal_pbp=np_,penal_pres=nb)
if __name__=='__main__':
    D=pd.read_csv(L+'xg_v4/scan_situation.csv')
    S=D[(D.accord<.95)|(D.buts_ok_pbp<D.buts_ok_pres)]
    with ProcessPoolExecutor(2) as ex: R=pd.DataFrame(list(ex.map(one,zip(S.game,S.season))))
    M=S.merge(R,on='game')
    # pbp faux : les presences expliquent mieux les penalites ET (ne font pas pire sur les buts officiels)
    M["pbp_faux"]=(M.penal_pres>=5)&(M.penal_pres>=3*M.penal_pbp)   # play-by-play grossierement faux : tout le match prend la situation des presences
    M.to_csv(L+'xg_v4/arbitrage_situation.csv',index=False)
    print(M.groupby('season').pbp_faux.agg(['size','sum']).T.to_string())
    print('buts officiels (matchs corriges) : pbp',int(M[M.pbp_faux].buts_ok_pbp.sum()),'presences',int(M[M.pbp_faux].buts_ok_pres.sum()),'sur',int(M[M.pbp_faux].n_buts.sum()))
    json.dump(sorted(int(g) for g in M[M.pbp_faux].game),open(L+'xg_v4/situation_corrigee.json','w'))
