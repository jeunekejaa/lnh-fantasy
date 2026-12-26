"""Toutes les situations de jeu, par equipe et par joueur : temps, buts attendus, buts, pour et contre -> lab/situations_v1/{equipes,joueurs}.parquet
Situations vues par l'equipe : 5v5 5v4 4v5 5v3 3v5 4v4 4v3 3v4 3v3, FD+ (filet adverse desert), FD- (notre filet desert), FDP+ / FDP- (idem en prolongation)."""
import sys,pathlib; R0=pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0,str(R0/'talent_v1')); from paths import *; import numpy as np,pandas as pd; from concurrent.futures import ProcessPoolExecutor
H=[f'h{i}' for i in range(6)]; A=[f'a{i}' for i in range(6)]; C=['dur','xf','xa','bf','ba']; OK=['5v5','5v4','4v5','5v3','3v5','4v4','4v3','3v4','3v3']
def un(y):
    s=pd.read_parquet(MV/f'seq_{y}.parquet'); s=s[s.dur>0]; m=pd.read_parquet(MV/f'matchs_{y}.parquet').set_index('game'); s=s[s.game.isin(m.index)]; E,J=[],[]
    for n,o,gn,go,xf,xa,bf,ba,T,Pl in(('nh','na','gh','ga','xh','xa','bh','ba','H',H),('na','nh','ga','gh','xa','xh','ba','bh','A',A)):
        d=pd.DataFrame(dict(game=s.game,dur=s.dur,xf=s[xf],xa=s[xa],bf=s[bf],ba=s[ba])); d['team']=s.game.map(m[T]); k=s[n].astype(int).astype(str)+'v'+s[o].astype(int).astype(str); pr=s.t0>=3600; d['sit']=np.where(s[go]==0,np.where(pr,'FDP+','FD+'),np.where(s[gn]==0,np.where(pr,'FDP-','FD-'),np.where(k.isin(OK),k,'autre')))
        d['moitie']=(s.game%2).astype(int); E.append(d.groupby(['team','sit','moitie'])[C].sum()); v=s[Pl].values; r,c=np.nonzero(v>0); q=d.iloc[r].assign(pid=v[r,c].astype(int)); J.append(q.groupby(['pid','sit','moitie'])[C].sum())
    f=lambda L:pd.concat(L).groupby(level=[0,1,2]).sum().reset_index().assign(season=y); return f(E),f(J)
if __name__=='__main__':
    with ProcessPoolExecutor(3) as p: R=list(p.map(un,range(2012,2027)))
    O=R0/'lab/situations_v1'; e=pd.concat([a for a,_ in R]); j=pd.concat([b for _,b in R]); e.to_parquet(O/'equipes.parquet'); j.to_parquet(O/'joueurs.parquet'); print(e.shape,j.shape); F=['5v5','5v4','4v5','4v4','3v3','5v3','4v3','FD+','FD-']
    def lien(d,k,col,sit,mn):
        z=d[d.sit==sit].copy(); q=z.groupby([k,'season'])[C].sum(); q['v']=q[col]*3600/q.dur; q=q[q.dur>=mn*60].v.reset_index(); q['v']-=q.groupby('season').v.transform('mean'); n=q.assign(season=q.season-1); a=q.merge(n,on=[k,'season']); a=a[a.season!=2025]; return a.v_x.corr(a.v_y),len(a)
    print('LIEN AVEC LA SAISON SUIVANTE (0 = hasard)')
    for nm,d,k,M in(('equipe',e,'team',dict(zip(F,(500,100,100,15,10,3,3,8,8)))),('joueur',j,'pid',dict(zip(F,(400,60,60,15,15,5,5,8,8))))):
        for s in F: print(nm,f'{s:4s}',' '.join(f'{c} {lien(d,k,c,s,M[s])[0]:+.2f}' for c in('xf','xa','bf','ba')),'n',lien(d,k,'xf',s,M[s])[1])