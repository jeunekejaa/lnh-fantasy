s=open(__file__.replace('arena_st.py','controle.py'),encoding='utf-8-sig').read().split("def J(")[0]; exec(s)
L=[]
for y in range(2012,2020):
    g=lire(y); ar=g.game.map(HOME[y]); m=(g.jh+g.ja).groupby(ar).sum()/(2*g.w.groupby(ar).sum()); lg=(g.jh+g.ja).sum()/(2*g.w.sum()); c=(ar.map(m)-lg)*g.w
    g['jh']-=c; g['ja']-=c; d=rapm(g,(1000,))[1000]; d['season']=y; d.index.name='pid'; L.append(d.reset_index())
q=pd.concat(L).set_index(['pid','season']); print('ecart arena (part de la moyenne, 2019)',round(m.std()/lg,3))
A={c:_c3(q[c]*q.toi,q.toi) for c in ('o_st','d_st')}; print('## st arena corrigee',flush=True); juge(A,cas=('attaque','defense','net'))
print('## st, autres cases'); juge({k:ME['fut_'+k] for k in A},cas=('chances','passes','avantage','discipline'))
J_=pd.read_csv(banc.R0/'donnees_xg/joueurs.csv',encoding='utf-8-sig').drop_duplicates('pid',keep='last').set_index('pid').joueur
ok=D[D.season==2019].pid.values; tt=z.toi.xs(2019,level=1)
for nm in ('fut_net_st','fut_g_rond','fut_net_ch'):
    v=ME[nm].xs(2019,level=1); v=v[v.index.isin(ok)&(tt.reindex(v.index)>600)].sort_values(); n=lambda w:[(J_.get(i,i),round(a,3)) for i,a in w.items()]; print(nm,'ecart-type',round(v.std(),3),'HAUT',n(v[::-1][:5]),'BAS',n(v[:5]))
print({k:(v.index.get_level_values(1).min(),v.index.get_level_values(1).max(),int(v.isna().sum())) for k,v in list(mesures().items())[:2]})
