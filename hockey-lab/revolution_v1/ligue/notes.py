"""Etape 1 : notes de joueur connues a la fin de la saison s=2015..2019 (cibles 2016..2020 ; le portrait commence en 2014). Memes formules que valeur_v1/note.py.
b = notes actuelles ; n = meme apprentissage + nouvelles mesures. -> lab/revolution_v1/ligue/notes.parquet"""
import sys,pathlib; R0=pathlib.Path(__file__).resolve().parent.parent.parent; sys.path.insert(0,str(R0/'talent_v1')); from duel import *
D=D[D.season<=2019].reset_index(drop=True); import duel; duel.D=D; print('saisons',D.groupby('season').size().to_dict())   # rien apres : verrou
t=pd.read_parquet(R0/'lab/revolution_v1/synthese/table.parquet')
NV=['t_def','t_off','iso_sortie','iso_terr','iso_retient','c_etouffe_tirs','c_etouffe_xg','c_etouffe_qual','c_mult_tirs','c_mult_xg','h_etat_laisse_centre','h_herit_net10','f_fut_g_coup','f_fut_g_mj','f_fut_g_rond','f_fut_g_tir']
print(t.loc[t.index.get_level_values(1)<=2019,['t_def','c_etouffe_xg','h_herit_net10','f_fut_g_tir']].notna().groupby(level=1).sum().T.to_string())
q=t[NV].reindex(pd.MultiIndex.from_arrays([D.pid,D.season])); q.index=D.index; g=q.groupby([D.season,D.isD]); q=((q-g.transform('mean'))/g.transform('std')).fillna(0).clip(-4,4); D[NV]=q
YS=range(2015,2020); PEN,K=.22,20; f=D.mult-1; z=D.toi/3600; n=D.pd_60-D.pc_60; n=n-n.groupby([D.season,D.isD]).transform('mean')
def notes(F):
    o=duel.pr(F,'n_so',YS); d=-duel.pr(F,'n_sd',YS); re=duel.pr(F,'y_iso',YS)-o-d; return dict(jo=o+re/2,jd=d+re/2)
O=D[['pid','season','isD','team','gp','toi_m','toi_ev_m','toi_pp_m','toi_sh_m','age']].copy(); M=dict(tir='toi_ev_m',an='toi_pp_m',tan='toi_pp_m',dn='toi_sh_m',pun='toi_m')
C=dict(tir=f*D.xev_60,an=D.pp_o0,tan=f*D.xpp_60,dn=-D.pp_d0,pun=PEN*n*z/(z+K))
for nm,F in(('b',NOUS),('n',NOUS+NV)):
    for k,v in notes(F).items(): C[k+'_'+nm]=v; M[k+'_'+nm]='toi_ev_m'
for c,v in C.items(): w=D[M[c]]*D.gp; g=[D.season,D.isD]; O[c]=v-(v*w).groupby(g).transform('sum')/w.groupby(g).transform('sum').clip(lower=1e-9)
for k in NV: O['z_'+k]=D[k]
O=O[O.season.between(2015,2019)]; O.to_parquet(R0/'lab/revolution_v1/ligue/notes.parquet'); c=['jo_b','jd_b','jo_n','jd_n','tir','an','tan','dn','pun']; print(O.groupby('season')[c].std().round(3).T.to_string())
