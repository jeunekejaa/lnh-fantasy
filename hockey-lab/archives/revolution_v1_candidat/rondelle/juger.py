"""Passage au banc (2016-2019). Variantes comptees : 11 mesures seules + 2 ensembles."""
import sys,pathlib; H=pathlib.Path(__file__).resolve().parent; sys.path[:0]=[str(H),str(H.parent)]
import banc,mesure,pandas as pd,numpy as np
M=mesure.mesures(); M={k:v[v.index.get_level_values(1)<=2019] for k,v in M.items()}
cas=('defense','attaque','net')
if sys.argv[1]=='seules':
    for k in M: print('##',k); banc.juge({k:M[k]},cas=cas,B_=60)
else:
    print('## tout'); banc.juge(M)
    e=['territoire','sortie','retient','iso_terr','iso_sortie','iso_retient']; print('## zones seulement'); banc.juge({k:M[k] for k in e},cas=cas)
    q=pd.DataFrame(M).reset_index(); q=q.merge(banc.D[['pid','season','isD','toi_ev','gp']],on=['pid','season'])
    print('stabilite an a an (saison y mesure cumulee, y+1 ; se chevauche)')
    z=q[(q.gp>=40)]; n=q[q.gp>=40].assign(season=lambda d:d.season-1); m=z.merge(n,on=['pid','season'],suffixes=('','_n')); print({k:round(m[k].corr(m[k+'_n']),2) for k in M})
