import sys,pathlib,time; sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent)); sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent))
from mesure import mesures; t0=time.time(); ME=mesures(lam=1000); print('rapm %.0fs'%(time.time()-t0))
import banc; from banc import *
print('seule, deja dans D :',{k:round(co(cw(_z(v) if 0 else banc._col(pd.Series(np.asarray(v,float),key))[z],T[c][0][z],T[c][1][z],D.isD[z])),3) for c,k,v in [('attaque','ev_o0',D.ev_o0),('defense','ev_d0',D.ev_d0),('net','ev_net',D.ev_o0+D.ev_d0)] for z in [T[c][0].notna()&(T[c][1]>T[c][2])&(D.gp>=20)&D.season.isin(range(2016,2020))]})
V={'1 xg temoin':['fut_o_xg','fut_d_xg'],'2 changement':['fut_o_ch','fut_d_ch'],'3 valeur moyenne':['fut_o_st','fut_d_st'],'4 ch+st':['fut_o_ch','fut_d_ch','fut_o_st','fut_d_st'],'5 gestes total':['fut_g_tot'],'6 gestes familles':[k for k in ME if k.startswith('fut_g_') and k!='fut_g_tot']}
for n,ks in V.items():
    if len(sys.argv)>1 and n[0] not in sys.argv[1]: continue
    print('##',n); juge({k[4:]:ME[k] for k in ks},cas=('attaque','defense','net') if len(sys.argv)<3 else ('chances','passes','avantage','discipline'))
z=pd.DataFrame(ME); print(time.time()-t0)
import json; nm=D[['pid','season']].copy(); print([c for c in D.columns if 'nom' in c.lower() or 'name' in c.lower()][:5])
