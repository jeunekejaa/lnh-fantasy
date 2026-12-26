"""Faits de ligue + stabilite, 2012-2019 seulement (rien apres)."""
import pathlib,numpy as np,pandas as pd
R=pathlib.Path(__file__).resolve().parents[2]; O=R/'lab/revolution_v1/heritage'; Y=range(2012,2020)
m=pd.concat([pd.read_parquet(O/f'm_{y}.parquet') for y in Y]); rng=np.random.default_rng(0); n=len(m); BW=rng.multinomial(n,np.ones(n)/n,300)
def ic(f,nm):
    c=sorted({k for k in m.columns if k in f.__code__.co_consts} ) or list(m.columns); V=m[c].values.astype(float); tot=dict(zip(c,V.sum(0))); bs=BW@V; b=f({k:bs[:,i] for i,k in enumerate(c)}); print(f'{nm:62s} {f(tot):+.4f} [{np.percentile(b,2.5):+.4f};{np.percentile(b,97.5):+.4f}]')
print('matchs',n)
print('courbe endurance : age, residu pour/60, contre/60, net/60 | brut pour, contre (xG/60)')
S=m.sum(numeric_only=True)
for i in range(0,90,5): e=S[f'age{i}_e']/3600; print(i,round(e),*(round(S[f'age{i}_{k}']/e,2) for k in 'fg'),round((S[f'age{i}_f']-S[f'age{i}_g'])/e,2),'|',*(round(S[f'age{i}_{k}']/e,2) for k in ('xf','xg')))
def tr(d,L,k): return sum(d[f'age{i}_{k}'] for i in L)/sum(d[f'age{i}_e'] for i in L)*3600
M=list(m.columns)
def icg(f,nm):
    V=m[M].values.astype(float); global _bs; _bs=globals().get('_bs') if globals().get('_bs') is not None else BW@V
    b=f({k:_bs[:,i] for i,k in enumerate(M)}); t=f(dict(zip(M,V.sum(0)))); print(f'{nm:64s} {t:+.4f} [{np.percentile(b,2.5):+.4f};{np.percentile(b,97.5):+.4f}]',flush=True)
new,old=range(20,40,5),range(60,90,5)
icg(lambda d:tr(d,old,'g')-tr(d,new,'g'),'xG contre/60 : 60-90 s moins 20-40 s'); icg(lambda d:tr(d,old,'f')-tr(d,new,'f'),'xG pour/60 : 60-90 s moins 20-40 s')
icg(lambda d:(d['lg_f']-d['lg_g'])/d['lg_n'],'net xG par presence 60 s+, pendant les secondes au dela de 60'); icg(lambda d:(d['lga_f']-d['lga_g'])/d['lg_n'],'net xG par presence 60 s+, 30 s apres la sortie')
icg(lambda d:d['lg_n']/n,'presences-joueur de 60 s+ (par match, 2 equipes)')
N=['mise au jeu zone def','mise au jeu neutre','mise au jeu zone off','mj ?','vol, rondelle zone def','vol, neutre','vol, zone off','vol, inconnue']
for k in range(8):
    if S[f'c{k}_n']>1000: icg(lambda d:(d[f'c{k}_f']-d[f'c{k}_g'])/d[f'c{k}_e']*3600,f'{N[k]} : net xG/60, 30 s apres (n={S[f"c{k}_n"]:.0f})')
r=lambda d,z,c,k:d[f'd{z}_{c}_{k}']/d[f'd{z}_{c}_e']*3600
for z,nz in ((-1,'def'),(0,'neutre'),(1,'off')):
    print(nz,'changer',int(S[f'd{z}_1_n']),'rester',int(S[f'd{z}_0_n']))
    for k in 'fg': icg(lambda d:r(d,z,1,k)-r(d,z,0,k),f'  {"pour" if k=="f" else "contre"}/60, changer moins rester, zone {nz}')
icg(lambda d:((r(d,1,1,'f')-r(d,1,1,'g'))-(r(d,-1,1,'f')-r(d,-1,1,'g')))/120,'changement en zone off moins zone def, net xG par changement (30 s)')
icg(lambda d:((r(d,1,0,'f')-r(d,1,0,'g'))-(r(d,-1,0,'f')-r(d,-1,0,'g')))/120,'  meme ecart SANS changement')
# --- stabilite
j=pd.concat([pd.read_parquet(O/f'j_{y}.parquet') for y in Y])
def corr(num,den,kmin):
    q=j.copy(); q['v']=num(q); q['d']=den(q); h=q.groupby(['pid','season','moitie','pos'])[['v','d']].sum().unstack('moitie'); g=q.groupby(['pid','season','pos'])[['v','d']].sum().reset_index()
    ok=(h['d'][0]>kmin/2)&(h['d'][1]>kmin/2); a=h['v'][0]/h['d'][0]; b=h['v'][1]/h['d'][1]; g=g[g.d>kmin]; g['r']=g.v/g.d; g['r']-=g.groupby(['season','pos']).r.transform('mean'); n=g.merge(g.assign(season=g.season-1),on=['pid','season'])
    a,b=a[ok],b[ok]; z=lambda v:v-v.groupby(level=['season','pos']).transform('mean'); return round(np.corrcoef(z(a),z(b))[0,1],3),round(np.corrcoef(n.r_x,n.r_y)[0,1],3),len(n),round(g.r.std()*3600,3)
print('STABILITE : moitie/moitie, saison/saison suivante, n, ecart-type')
C={}
for W in (10,20,30,45): C[f'net {W}s']=(lambda q,W=W:q[f'tf{W}']-q[f'tg{W}'],f'e{W}')
C|={'pour 30':(lambda q:q.tf30,'e30'),'contre 30':(lambda q:q.tg30,'e30'),'net 30 sans centrer equipe':(lambda q:q.f30-q.g30,'e30'),'net 30 etat controle':(lambda q:q.tcf30-q.tcg30,'e30'),'net 30 au vol':(lambda q:q.tff30-q.tfg30,'fe30'),
 'TEMOIN net 30 s AVANT arrivee':(lambda q:q.tbf-q.tbg,'be')}
for k,(f,d) in C.items(): print(f'{k:32s}',*corr(f,lambda q:q[d],15000 if d!='fe30' else 7500))
print(f'{"etat laisse":32s}',*corr(lambda q:q.laisse,lambda q:q.n,800)); print(f'{"etat recu":32s}',*corr(lambda q:q.recu,lambda q:q.na,800))
q=j.groupby(['pid','season','pos','moitie'])[['laisse','n','recu','na']].sum(); q['v']=q.laisse/q.n-q.recu/q.na; j=j.merge(q.v.reset_index(),on=['pid','season','pos','moitie']); print(f'{"etat laisse - recu":32s}',*corr(lambda q:q.v*q.n,lambda q:q.n,800))
print(f'{"fatigue net (40 s+ moins 0-40)":32s}',*corr(lambda q:((q.af40+q.af60-q.ag40-q.ag60)/(q.ae40+q.ae60).clip(lower=1)-(q.af0+q.af20-q.ag0-q.ag20)/(q.ae0+q.ae20).clip(lower=1))*q.e30,lambda q:q.e30,15000))
print(f'{"part des secondes a 60 s+":32s}',*corr(lambda q:q.ae60,lambda q:q.ae0+q.ae20+q.ae40+q.ae60,20000))
print(f'{"xG contre apres 40 s /60":32s}',*corr(lambda q:q.ag40+q.ag60,lambda q:q.ae40+q.ae60,5000))
