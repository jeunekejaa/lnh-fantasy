"""Duel v2. Arbitres : (a) xG RELATIF de MoneyPuck la saison suivante (son propre xG), (b) BUTS relatifs reels. « Relatif » = avec le joueur moins sans lui, meme equipe.
Usage : duel2.py dev  |  duel2.py conf <version>"""
import sys,base; from base import *
MODE=sys.argv[1]; YR=range(2015,2020) if MODE=='dev' else range(2020,2026); f=OUT/'cibles.parquet'
if not f.exists():
    Y=range(2014,2027); J=pd.concat([pd.read_parquet(XG/f'jm_{y}.parquet',columns=['game','season','pid','team','home','pos']) for y in Y]); J=J[J.pos!='G']; S=pd.concat([pd.read_parquet(MV/f'seq_{y}.parquet') for y in Y]); S=S[(S.gh==1)&(S.ga==1)&(S.nh==5)&(S.na==5)]; T=S.groupby('game')[['dur','bh','ba']].sum()
    L=pd.concat([S[['game',f'{p}{i}','dur',*c]].set_axis(['game','pid','d','bf','ba'],axis=1) for p,c in(('h',('bh','ba')),('a',('ba','bh'))) for i in range(5)]).groupby(['game','pid']).sum(); J=J.merge(L,left_on=['game','pid'],right_index=True).merge(T.add_prefix('T'),left_on='game',right_index=True); J['tf']=np.where(J.home==1,J.Tbh,J.Tba); J['ta']=np.where(J.home==1,J.Tba,J.Tbh)
    m=pd.read_pickle(LAB/'mp_games.pkl'); m['game']=m.gameId.astype(int); c={f'{o}_{k}_xGoals__5on5':f'{o[:2]}{k}' for o in('OnIce','OffIce') for k in 'FA'}; J=J.merge(m[['pid','game','icetime__5on5',*c]].rename(columns=c),on=['pid','game'],how='left'); g=J.groupby(['season','pid'])[['d','bf','ba','Tdur','tf','ta','icetime__5on5','OnF','OnA','OfF','OfA']].sum().reset_index()
    o=(g.Tdur-g.d); g['brel']=((g.bf-g.ba)/g.d-(g.tf-g.bf-g.ta+g.ba)/o)*3600; oi=(g.Tdur-g.icetime__5on5).clip(lower=600); g['mrel']=((g.OnF-g.OnA)/g.icetime__5on5.clip(lower=1)-(g.OfF-g.OfA)/oi)*3600; g.loc[g.icetime__5on5<600,'mrel']=np.nan; g['season']-=1; g[['season','pid','brel','mrel']].to_parquet(f)
D=D.merge(pd.read_parquet(f),on=['season','pid'],how='left'); base.D=D; IND=BOX+['xev_60','ch_60','fen_60','xpp_60','mult','pc_60','pd_60']; I=pd.concat([pd.read_parquet(OUT/f'imp2_{k}.parquet') for k in(0,1)]); K=['O','Df','Og','Dg']
def score(p,y,m): z=D[m]; return wr(p[m].values,z[y].values,z.n_d5.values)
SUB=lambda y:{'tous':D.season.isin(YR)&D[y].notna()&(D.n_d5>9000),'changent':D.season.isin(YR)&D[y].notna()&(D.n_d5>9000)&(D.n_team!=D.team)}
def feats(v): global D; D=D.drop(columns=[k for k in K if k in D]).merge(I[I.v==v].drop(columns='v'),on=['season','pid'],how='left'); D[K]=D[K].fillna(0); base.D=D
if MODE=='dev':
    ref={}
    for n,F in(('MoneyPuck',MP),('NOUS v1',NOUS),('individuel seul',IND)):
        o=[]; 
        for y in('mrel','brel'): p=pr(F,y,YR); o+=[score(p,y,m) for m in SUB(y).values()]
        print(f'{n:28s} xG de MP : tous {o[0]:.3f} changent {o[1]:.3f} | buts : tous {o[2]:.3f} changent {o[3]:.3f} | moyenne {np.mean(o):.4f}')
    R=[]
    for v in sorted(I.v.unique()):
        feats(v); o=[]
        for y in('mrel','brel'): p=pr(IND+K,y,YR); o+=[score(p,y,m) for m in SUB(y).values()]
        R.append((np.mean(o),v,o))
    for a,v,o in sorted(R,reverse=True): print(f'{v:28s} xG de MP : tous {o[0]:.3f} changent {o[1]:.3f} | buts : tous {o[2]:.3f} changent {o[3]:.3f} | moyenne {a:.4f}')
else:
    feats(sys.argv[2]); rng=np.random.default_rng(3)
    for y,n in(('mrel','xG relatif (chiffres de MoneyPuck)'),('brel','BUTS relatifs reels')):
        p={k:pr(F,y,YR) for k,F in(('visible',BOX),('MP',MP),('v1',NOUS),('v2',IND+K))}
        for s,m in SUB(y).items():
            z=D[m]; w=z.n_d5.values; ids,inv=np.unique(z.pid,return_inverse=True); g=[np.flatnonzero(inv==i) for i in range(len(ids))]; b=[]
            for _ in range(500): i=np.concatenate([g[k] for k in rng.integers(0,len(ids),len(ids))]); b.append(wr(p['v2'][m].values[i],z[y].values[i],w[i])-wr(p['MP'][m].values[i],z[y].values[i],w[i]))
            sc={k:round(score(v,y,m),3) for k,v in p.items()}; yrs=sum(score(p['v2'],y,m&(D.season==t))>score(p['MP'],y,m&(D.season==t)) for t in YR); print(f'{n:36s} {s:9s} n={len(z)} {sc} | v2-MP {sc["v2"]-sc["MP"]:+.3f} [{np.percentile(b,2.5):+.3f};{np.percentile(b,97.5):+.3f}] saisons {yrs}/{len(YR)}')
