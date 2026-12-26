from cible import *
M=mesures(range(2010,2020)); W=I55(); M['def55']=W.def55; M['off55']=W.off55
def ligne(noms,cas,B_=150):
    import io,contextlib,re
    f=io.StringIO()
    with contextlib.redirect_stdout(f): juge({k:M[k] for k in noms},cas=cas,B_=B_)
    for l in f.getvalue().strip().split('\n'): print(re.sub(r'np\.float64\((.*?)\)',r'\1',l).replace('toutes nos stats','base').replace('nouvelle ','') if len(noms)<4 else l.split('| seule')[0].replace('toutes nos stats','base')+f'| {len(noms)} mesures')
print('### PK, une a la fois')
for k in [k for k in M if k[:2]=='dn']+['def55','off55']: ligne([k],CD)
ISO=['dn_tirs','dn_xg','dn_zone','dn_refuse','dn_degage','dn_contre','dn_mises']
print('### PK, ensemble'); ligne(ISO,CD)
X0=temoin(M,['dn_brut_tir','dn_brut_xg']); print('### par-dessus le temoin brut'); ligne(['dn_tirs'],CD); ligne(ISO,CD); ligne(['def55'],CD); ligne(['dn_zone','dn_refuse','dn_degage'],CD); banc.XT=X0
X0=temoin(M,['dn_tirs']); print('### 5c5 et brut par-dessus dn_tirs'); ligne(['def55'],CD); ligne(['dn_brut_tir'],CD); banc.XT=X0
X0=temoin(M,['an_propre']); print('### avantage : mult par-dessus an_propre'); ligne(['an_mult'],('avantage',),300); banc.XT=X0
z=pd.DataFrame({k:M[k] for k in ('an_mult','an_propre','an_tirs','dn_tirs','dn_brut_tir','dn_degage','dn_zone','def55')}).reindex(key); z.index=D.index; ok=D.season.isin(range(2016,2020))&(D.pp_sec>3600)
print(z[ok].corr().round(2).to_string()); print('D.pp_sec med',D.pp_sec.median())
