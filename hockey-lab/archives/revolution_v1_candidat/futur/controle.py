import sys,pathlib,time; sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent)); sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent))
from mesure import *; from mesure import _c3; import banc; from banc import juge,D,key
ME=mesures(lam=1000); z=saisons(lam=1000)
def brut(y,mode):
    a=pd.read_parquet(O/f'act_{y}.parquet'); a=a[(a.sit=='1551')&a.s.ne(0)&a.beh.notna()&a.typ.isin(['faceoff','hit','giveaway','takeaway','shot-on-goal','missed-shot','blocked-shot'])]
    dv=((a.afh-a.afa)-(a.beh-a.bea))*a.s; f=a.typ.map({'faceoff':'mj','hit':'coup','giveaway':'rond','takeaway':'rond','shot-on-goal':'tir','missed-shot':'tir','blocked-shot':'tir'})
    if mode=='compte': dv=dv*0+1.; f=a.typ      # meme nombre de gestes, sans la valeur
    if mode=='moyen': dv=dv.groupby(a.typ).transform('mean')   # valeur moyenne du type : retire le lieu et le contexte
    if mode=='arena':                                         # retire la frequence de notation de l'arena : poids = moyenne ligue / arena
        n=a.groupby([a.own.where(a.s==-1),'typ']).size(); H=a.game.map(a.groupby('game').first().index.to_series()); 
        ar=a.game.map(HOME[y]); vis=a[a.s==-1]; 
        c=pd.DataFrame(dict(ar=ar,typ=a.typ)).value_counts().unstack(); nb=ar.groupby(ar).size()*0+a.groupby(ar).game.nunique(); ta=c.div(nb,axis=0); w=(ta.mean()/ta).stack(); dv=dv*w.reindex(pd.MultiIndex.from_arrays([ar,a.typ])).values
    vi=a.typ.isin(['faceoff','hit','blocked-shot']); q=pd.concat([pd.DataFrame(dict(pid=a.p1,f=f,v=dv)),pd.DataFrame(dict(pid=a.p2,f=f+'_v',v=dv if mode=='compte' else -dv))[vi]]); q=q[q.pid>0]
    q=q.groupby(['pid','f']).v.sum().unstack(fill_value=0); q['season']=y; return q.reset_index().set_index(['pid','season'])
HOME={y:pd.read_parquet(O.parent/f'ev_{y}.parquet',columns=['game','H']).drop_duplicates('game').set_index('game').H for y in range(2012,2020)}
def fam(mode):
    q=pd.concat([brut(y,mode) for y in range(2012,2020)]).fillna(0); zz=z.toi[z.index.get_level_values(1)<2020]; q=q.reindex(zz.index).fillna(0); return {c:_c3(q[c]*60,zz,300) for c in q}
g6={k[4:]:ME[k] for k in ME if k.startswith('fut_g_') and k!='fut_g_tot'}; rng=np.random.default_rng(3)
def pl(s):  # placebo : memes valeurs, joueurs melanges dans la saison
    s=s.copy(); y=s.index.get_level_values(1)
    for k in np.unique(y): i=np.flatnonzero(y==k); s.iloc[i]=s.values[rng.permutation(i)]
    return s
def J(n,d,cas=('defense','net')): print('##',n,flush=True); juge(d,cas=cas)
for i in (1,2): J(f'placebo {i}',{k:pl(v) for k,v in g6.items()})
for k in ('g_rond','g_tir','g_coup'): J(k,{k:g6[k]},('defense',))
J('gestes comptes',fam('compte')); J('valeur moyenne du type',fam('moyen')); J('arena corrigee',fam('arena'))
J('st placebo',{k:pl(ME['fut_'+k]) for k in ('o_st','d_st')})
