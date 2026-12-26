src=open(__file__.replace('totaux_controle','totaux'),encoding='utf-8-sig').read().split("for e in(0,.03")[0]; exec(src)
def taux(p,nm):
    po=1-poisson.cdf(np.floor(z.ligne),p); pu=poisson.cdf(np.ceil(z.ligne)-1,p); e=pd.Series(po/(po+pu)-.5,index=z.index); k=z.tot!=z.ligne; h=((z.tot>z.ligne)==(e>0))[k]; e=e[k]; print(f'{nm:34s}',*[f'>{c:.0%}: {h[e.abs()>c].mean():.3f} (n={int((e.abs()>c).sum())})' for c in(0,.03,.05,.08)])
print('par ligne : part de PLUS'); print(z[z.tot!=z.ligne].assign(o=lambda q:q.tot>q.ligne).groupby('ligne').o.agg(['size','mean']).round(3).query('size>50').T.to_string())
taux(z.p,'V3 totaux'); taux(z.niv,'regle bete : niveau de la ligue'); taux(z.niv+(z.p-z.p.groupby(z.season).transform('mean')),'niveau + ecarts V3')
# marche debiaise : ligne + correction moyenne apprise sur les saisons passees par valeur de ligne
z['deb']=np.nan
for s in range(2021,2027): a=z[z.season<s]; m=a.groupby('ligne').tot.mean(); n_=a.groupby('ligne').tot.size(); c_=((m*n_+a.tot.mean()*50)/(n_+50)); z.loc[z.season==s,'deb']=z.ligne.map(c_)
w=z[z.deb.notna()].copy(); lr=[]
for s in range(2022,2027):
    a,b=w[w.season<s],w.season==s; q=Ridge(alpha=1).fit(a[['deb','p']],a.tot); w.loc[b,'mel']=q.predict(w.loc[b,['deb','p']]); w.loc[b,'seul']=Ridge(alpha=1).fit(a[['deb']],a.tot).predict(w.loc[b,['deb']])
v=w[w.mel.notna()]; d=(v.mel-v.tot)**2-(v.seul-v.tot)**2; print('info ajoutee a la ligne debiaisee 2022-2026 : RMSE ligne',round(((v.seul-v.tot)**2).mean()**.5,4),'ligne+V3',round(((v.mel-v.tot)**2).mean()**.5,4),'gain EQM',round(d.mean(),4),'±',round(1.96*d.std()/len(d)**.5,4),'poids',q.coef_.round(2))
