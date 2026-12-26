"""Combien de matchs notes faut-il ? Substitut : gestes deja comptes par la LNH, de frequence connue. N matchs au hasard contre TOUS les autres matchs de la saison (2025-26)."""
import gzip,json,numpy as np,pandas as pd; from concurrent.futures import ProcessPoolExecutor; from paths import *
def f(p):
    d=json.load(gzip.open(p,'rt',encoding='utf-8'))['pbp']; o=[]
    for e in d['plays']:
        x=e.get('details') or {}; k=e['typeDescKey']
        if k in('shot-on-goal','missed-shot','goal','blocked-shot'): o.append((d['id'],x.get('shootingPlayerId') or x.get('scoringPlayerId'),'tir'))
        if k=='takeaway': o.append((d['id'],x.get('playerId'),'vol'))
        if k=='hit': o.append((d['id'],x.get('hittingPlayerId'),'echec'))
    return o
if __name__=='__main__':
    with ProcessPoolExecutor(7) as ex: E=pd.DataFrame([r for q in ex.map(f,sorted((LAB/'nhl_raw/2025').glob('*.json.gz')),chunksize=25) for r in q],columns=['game','pid','k'])
    J=pd.read_parquet(XG/'jm_2025.parquet',columns=['game','pid','pos','toi']); J=J[J.pos!='G']; c=E.groupby(['game','pid','k']).size().unstack(fill_value=0); J=J.merge(c,left_on=['game','pid'],right_index=True,how='left').fillna(0); J=J[J.groupby('pid').game.transform('size')>=50]; J['D']=J.pos=='D'; rng=np.random.default_rng(0)
    for k,n in(('tir','tentatives de tir'),('echec','mises en echec'),('vol','rondelles volees')):
        o=[]
        for N in(1,3,5,10,20):
            r=[]
            for _ in range(20):
                q=J.assign(u=rng.random(len(J))).sort_values(['pid','u']); q['i']=q.groupby('pid').cumcount(); a=q[q.i<N].groupby('pid')[[k,'toi']].sum(); b=q[q.i>=N].groupby('pid')[[k,'toi']].sum(); d=q.groupby('pid').D.first(); x,y=a[k]/a.toi,b[k]/b.toi; r+= [np.corrcoef(x[d==v],y[d==v])[0,1] for v in(False,True)]
            o.append(f'{N} m: {np.mean(r):.2f}')
        print(f'{n:20s} {J[k].mean():.2f}/match |',' '.join(o))
    # numeros et alignements recents, pour l'outil
    M=pd.read_parquet(MV/'matchs_2026.parquet').sort_values(['date','game']); T={}
    for g in M.game:
        d=json.load(gzip.open(LAB/f'nhl_raw/2026/{g}.json.gz','rt',encoding='utf-8'))['pbp']
        for s in('homeTeam','awayTeam'):
            t=d[s]; z=T.setdefault(t['abbrev'],{'g':[]}); z['g']=(z['g']+[{r['sweaterNumber']:(r['playerId'],r['firstName']['default']+' '+r['lastName']['default'],r['positionCode']) for r in d['rosterSpots'] if r['teamId']==t['id']}])[-10:]
    A={}
    for a,z in T.items():
        q={}; [q.update(g) for g in z['g']]; A[a]=[[int(n),*v] for n,v in sorted(q.items())]
    (OUT).mkdir(exist_ok=True); (OUT/'alignements.json').write_text(json.dumps(A,ensure_ascii=False),encoding='utf-8'); print(len(A),'equipes',sum(map(len,A.values())),'joueurs, jusqu au',M.date.max())
