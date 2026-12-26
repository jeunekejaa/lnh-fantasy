from cible import *; import io,contextlib,re
ys=range(2010,2020); M=mesures(ys); I=pd.DataFrame({k:v for k,v in M.items() if 'brut' not in k and 'mises' not in k})
E=equipe(I,ys); [M.__setitem__(k,E[k]) for k in E]
f=LS/'iso_l25.parquet'
if not f.exists(): pd.concat([iso(y,.25) for y in range(2014,2020)]).to_parquet(f)
I4=pd.read_parquet(f); E4=equipe(I4[[k for k in I4 if k[:2]!='s_']],range(2014,2020)); M['dn_tirs_rel4']=E4.dn_tirs_rel
b=cum(pd.concat([brut(y,net=True) for y in ys])); M['dn_net_tir']=-(b.dn_tir-b.dn_sec*(b.dn_Ttir-b.dn_tir)/(b.dn_Tsec-b.dn_sec).clip(lower=600))/(b.dn_sec+3600)
N_=pd.concat([brut(y,net=True) for y in range(2015,2021)]).reset_index(); N_['season']-=1; v,s=rel(N_.set_index(['pid','season'])); T['dn_tir_net']=(pd.Series(v['tir'].reindex(key).values,D.index),pd.Series(s.reindex(key).values,D.index),MIN,1); T['dn_xg_net']=(pd.Series(v['xg'].reindex(key).values,D.index),)+T['dn_tir_net'][1:]
def ligne(noms,cas,B_=150):
    f=io.StringIO()
    with contextlib.redirect_stdout(f): juge({k:M[k] for k in noms},cas=cas,B_=B_)
    for l in f.getvalue().strip().split('\n'): print(re.sub(r'np\.float64\((.*?)\)',r'\1',l).replace('toutes nos stats','base').replace('nouvelle ',''))
C3=('dn_tir','dn_tir_net','dn_xg_net')
print('### relatif a l equipe'); 
for k in ('dn_tirs_rel','dn_tirs_rel4','dn_degage_rel','dn_zone_rel','dn_brut_tir','dn_net_tir'): ligne([k],C3)
for te in ('dn_brut_tir','dn_net_tir'):
    X0=temoin(M,[te]); print('### par-dessus',te); ligne(['dn_tirs_rel'],C3); ligne(['dn_degage_rel'],C3); banc.XT=X0
X0=temoin(M,['dn_tirs_rel4']); print('### par-dessus dn_tirs_rel4'); ligne(['dn_net_tir'],C3); banc.XT=X0
