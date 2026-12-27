"""Pour chaque match : accord (tirs) entre situationCode du play-by-play et situation tiree des presences ;
accord de la force officielle des buts (landing) avec chacune des deux. -> lab/xg_v4/scan_situation.csv"""
import sys; sys.path.insert(0,'/home/claude/scripts/execution')
import json,gzip,glob,pandas as pd
from concurrent.futures import ProcessPoolExecutor
from sitlib import arrays,code_at,sec
L='/home/claude/lab/'
def stren(c,home):
    if not c or len(c)!=4: return None
    ag,ak,hk,hg=map(int,c); m,n=(hk,ak) if home else (ak,hk); mg,ng=(hg,ag) if home else (ag,hg)
    if ng==0 or mg==0: return 'ev'   # filet desert : ni pp ni sh au sens officiel (approx.)
    return 'pp' if m>n else 'sh' if m<n else 'ev'
def one(f):
    g=int(f.split('/')[-1][:10]); y=f.split('/')[-2]
    try:
        d=json.load(gzip.open(f,'rt')); H,A,cnt,T=arrays(d); P=d['pbp']['plays']
        ok=n=0; gl={}
        for e in P:
            if e['typeDescKey'] in('shot-on-goal','missed-shot','goal') and e['periodDescriptor'].get('periodType')!='SO':
                t=(e['periodDescriptor']['number']-1)*1200+sec(e['timeInPeriod']); c=code_at(H,A,cnt,T,t,3)
                if e.get('situationCode'): n+=1; ok+=c==e['situationCode']
                if e['typeDescKey']=='goal': gl[e['eventId']]=(e.get('situationCode'),c,(e.get('details') or {}).get('eventOwnerTeamId')==H)
        lp=ls=nl=0; nonev=0
        try:
            ld=json.load(gzip.open(f'{L}nhl_landing/{y}/{g}.json.gz','rt'))
            for per in ld['scoring']:
                if per['periodDescriptor'].get('periodType')=='SO': continue
                for q in per['goals']:
                    if q.get('eventId') in gl:
                        pc,sc,home=gl[q['eventId']]; s=q.get('strength'); nl+=1; nonev+=s in('pp','sh')
                        lp+=stren(pc,home)==s; ls+=stren(sc,home)==s
        except FileNotFoundError: pass
        return dict(game=g,season=int(y),n_tirs=n,accord=ok/max(n,1),n_buts=nl,buts_nonev=nonev,buts_ok_pbp=lp,buts_ok_pres=ls,nshifts=len(d.get('shifts',[])))
    except Exception as ex: return dict(game=g,season=int(y),err=repr(ex))
if __name__=='__main__':
    fs=sorted(glob.glob(L+'nhl_raw/20*/*.json.gz'))
    with ProcessPoolExecutor(2) as ex: R=list(ex.map(one,fs,chunksize=40))
    D=pd.DataFrame(R); D.to_csv(L+'xg_v4/scan_situation.csv',index=False)
    print(D.groupby('season').accord.describe(percentiles=[.01,.05,.5]).round(3).to_string())
