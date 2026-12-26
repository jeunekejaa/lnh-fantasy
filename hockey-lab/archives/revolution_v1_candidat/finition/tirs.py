"""Table des tirs avec, pour chaque tir, le resultat MOINS l'attendu (lieu, type, situation, saison, puis patinoire). Aucune information posterieure a la saison du tir.
Ecrit lab/revolution_v1/finition/tirs.parquet"""
import pathlib,numpy as np,pandas as pd
R0=pathlib.Path(__file__).resolve().parents[2]; L=R0/'lab/revolution_v1'; OUT=L/'finition/tirs.parquet'
FLUX=['cadre','large','haut','poteau','gel','rebond','suite']
def lire():
    X=pd.read_parquet(R0/'lab/xg_v2/xg_final.parquet',columns=['game','season','t','home','team','shooter','goalie','goal','ev','type','X','Y','dist','ang','sk_for','sk_ag','en','own_en','reb','royal','dt0','xg_cal','isD'])
    return X[X.en==0].sort_values(['game','t'],kind='stable').reset_index(drop=True)
def attendu(X,v,sel):
    """moyenne par case fine (distance x angle x type x situation) de la saison, prudente vers la case grossiere"""
    q=X.loc[sel]; y=v[sel]; gr=q.groupby(['season','cb'])[v.name].transform('mean') if v.name in q else y.groupby([q.season,q.cb]).transform('mean')
    k=[q.season,q.cf]; s=y.groupby(k).transform('sum'); n=y.groupby(k).transform('size'); e=y-(s+30*gr)/(n+30)
    aw=X.loc[sel,'arene']; kk=[q.season,aw]; e=e-e.groupby(kk).transform('sum')/(e.groupby(kk).transform('size')+300); return e.reindex(X.index)
def construire():
    X=lire(); ra=[];ge=[];ho=[]
    for y in range(int(X.season.min()),int(X.season.max())+1):
        e=pd.read_parquet(L/f'ev_{y}.parquet',columns=['game','t','typ','p1','reason','H']); m=e[e.typ=='missed-shot']; ra.append(m[['game','t','p1','reason']].drop_duplicates(['game','t','p1'])); s=e[(e.typ=='stoppage')&e.reason.isin(['goalie-stopped-after-sog','puck-frozen'])]; ge.append((s.game.astype('int64')*10000+s.t).values); ho.append(e.groupby('game').H.first())
    X=X.merge(pd.concat(ra).rename(columns={'p1':'shooter'}),on=['game','t','shooter'],how='left'); X['reason']=X.reason.replace({'wide-left':'wide-of-net','wide-right':'wide-of-net','high-and-wide-right':'wide-of-net','high-and-wide-left':'wide-of-net','failed-bank-attempt':'wide-of-net','above-crossbar':'over-net','hit-right-post':'goalpost','hit-left-post':'goalpost'}); X['arene']=X.game.map(pd.concat(ho)).fillna(0).astype(int)
    k=(X.game*10000+X.t).values; G=np.sort(np.concatenate(ge)); i=np.searchsorted(G,k); X['gel']=((i<len(G))&(G[np.minimum(i,len(G)-1)]-k<=2)).astype(float)
    sui=np.zeros(len(X)); rb=np.zeros(len(X))
    for h in(0,1):
        ix=np.flatnonzero(X.home.values==h); kk=k[ix]; c=np.r_[0,np.cumsum(X.xg_cal.values[ix])]; a=np.searchsorted(kk,kk,'right'); sui[ix]=c[np.searchsorted(kk,kk+5,'right')]-c[a]; rb[ix]=np.searchsorted(kk,kk+3,'right')>a
    ok=X.goal==0; X['suite']=sui; X['rebond']=rb; mi=X.ev=='missed-shot'; X['cadre']=(~mi).astype(float); X['large']=(X.reason=='wide-of-net').astype(float); X['haut']=(X.reason=='over-net').astype(float); X['poteau']=X.reason.isin(['goalpost','hit-crossbar']).astype(float)
    d=np.digitize(X.dist,[8,13,18,24,30,37,45,55,65]); a=np.digitize(X.ang.abs(),[10,22,35,50,70]); ty=X.type.where(X.type.isin(['wrist','slap','snap','backhand','tip-in','deflected']),'autre').astype('category').cat.codes; si=np.sign(X.sk_for-X.sk_ag)+1
    X['cb']=d*10+ty; X['cf']=(d*10+a)*100+ty*10+si; X['tyc']=ty.astype('int8'); X['dc']=d.astype('int8')
    X['but']=(X.goal-X.xg_cal); tous=pd.Series(True,X.index); sog=(X.ev=='shot-on-goal')
    for n in('cadre','large','haut','poteau'): X['r_'+n]=attendu(X,X[n],tous)
    for n in('gel','rebond','suite'): X['r_'+n]=attendu(X,X[n],sog)
    # gardien : ce que ce gardien accorde de trop dans la saison, SANS les tirs de ce tireur, prudence 600 tirs
    g=X.groupby(['season','goalie']).but.agg(['sum','size']); sg=X.groupby(['season','goalie','shooter']).but.agg(['sum','size']); z=X[['season','goalie']].join(g,on=['season','goalie']); w=X[['season','goalie','shooter']].join(sg,on=['season','goalie','shooter']); X['r_butg']=X.but-((z['sum']-w['sum'])/(z['size']-w['size']+600)).values
    X.drop(columns=['reason','cb','cf','ev','home','own_en']).astype({c:'float32' for c in X if c.startswith('r_') or c in('but','suite')}).to_parquet(OUT); return X
if __name__=='__main__':
    X=construire(); print(len(X)); print(X[['cadre','large','haut','poteau','gel','rebond','suite','goal','xg_cal']].groupby(X.season).mean().round(4).to_string()); print(X.type.value_counts().to_dict(),'raison manquante',(X.ev.eq('missed-shot')&(X.large+X.haut+X.poteau==0)).mean())
