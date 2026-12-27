"""Validation durabilite (idee 09) et fourchettes : total FP restant durabilite - base par saison 2018-2025 (IC par joueur), couverture P10-P90."""
import numpy as np, pandas as pd, sys
sys.path.insert(0,'/home/claude/scripts/chaine'); from famtest import boot
L='/home/claude/lab/kodo_idees/09_fourchettes/'
RE=pd.read_pickle(L+'R_eval.pkl'); R=RE[RE.season.between(2018,2025)]
eB=np.abs(R.sh_B*R.R*R.c-R.fp_rest).values; eD=np.abs(R.sh_D*R.R*R.c-R.fp_rest).values; e1=np.abs(R.R*R.c-R.fp_rest).values
for nm,a in (('durabilite - base',eD-eB),('durabilite - part=1',eD-e1)):
    lo,hi=boot(a,R.pid.values,1000); w=sum(a[R.season.values==s].mean()<0 for s in range(2018,2026))
    print(f'{nm} : {a.mean():+.3f} [{lo:+.3f} ; {hi:+.3f}] saisons gagnees {w}/8 | MAE base {eB.mean():.3f} durabilite {eD.mean():.3f}')
T=pd.read_pickle(L+'T_ranges.pkl')
cov=lambda d,f:((d.y>=d['Q2_0.5']-f*(d['Q2_0.5']-d['Q2_0.1']))&(d.y<=d['Q2_0.5']+f*(d['Q2_0.9']-d['Q2_0.5'])))
wid=lambda d,f:(f*(d['Q2_0.9']-d['Q2_0.1'])).mean()
print(f"brut : couverture {cov(T,1).mean():.3f} largeur {wid(T,1):.1f}")
out=[]
for s in range(2019,2026):
    tr=T[T.season<s]; f=next((f for f in np.arange(1,1.5,.01) if cov(tr,f).mean()>=.8),1.5); te=T[T.season==s]; out.append((s,f,cov(te,f).mean(),wid(te,f),len(te)))
O=pd.DataFrame(out,columns=['saison','facteur','couverture','largeur','n']); print(O.round(3).to_string(index=False))
print(f"chronologique 2019-2025 : couverture {np.average(O.couverture,weights=O.n):.3f} largeur {np.average(O.largeur,weights=O.n):.1f}")
f=next(f for f in np.arange(1,1.5,.01) if cov(T,f).mean()>=.8); print(f'facteur 2018-2025 {f:.2f} : couverture {cov(T,f).mean():.3f} largeur {wid(T,f):.1f}')
