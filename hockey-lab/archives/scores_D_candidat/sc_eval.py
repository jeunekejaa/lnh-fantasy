import pandas as pd, numpy as np, sys
L='/home/claude/lab/'; MODE=sys.argv[1] if len(sys.argv)>1 else 'dev'
o=pd.read_pickle(L+f'sc_{MODE}.pkl').dropna(subset=['P21'])
if MODE!='dev': o=o[o.p_mkt.notna()]
y=o.win.values; rng=np.random.default_rng(11); u,inv=np.unique(o.date.values,return_inverse=True)
def ci(v):
    S=np.bincount(inv,v); Nn=np.bincount(inv); bs=[S[i].sum()/Nn[i].sum() for i in (rng.integers(0,len(S),len(S)) for _ in range(2000))]
    return f"{v.mean():+.5f} [{np.percentile(bs,2.5):+.5f};{np.percentile(bs,97.5):+.5f}]"
def ll(p,y_): p=np.clip(p,1e-4,1-1e-4); return -(y_*np.log(p)+(1-y_)*np.log(1-p))
print(f'== {MODE}  matchs {len(o)}')
print('-- Buts par equipe (60 min) : MAE / RMSE')
e=np.r_[o.lh-o.rh,o.la-o.ra]; print('  MAE %.3f  RMSE %.3f | moyenne predite %.3f reelle %.3f'%(np.abs(e).mean(),np.sqrt((e**2).mean()),np.r_[o.lh,o.la].mean(),np.r_[o.rh,o.ra].mean()))
tot=o.rh+o.ra; print('-- Total (60 min) MAE %.3f'%np.abs(o.lh+o.la-tot).mean())
for nm in 'ABCD':
    print(f'  {nm}: P(total>=6) predit {o[nm+"_o55"].mean():.3f} reel {(tot>=6).mean():.3f} | P(total>=7) predit {o[nm+"_o65"].mean():.3f} reel {(tot>=7).mean():.3f}')
print('-- Log loss du score exact (plus bas = mieux), ecart vs A [IC95]')
for nm in 'ABCD': print(f'  {nm}: {o[nm+"_ll"].mean():.4f}  vs A {ci(o[nm+"_ll"].values-o.A_ll.values)}')
print('-- Prolongation (egalite a 60 min)')
t=(o.rh==o.ra).astype(int).values
for nm in 'ABCD': print(f'  {nm}: predit {o[nm+"_tie"].mean():.3f} reel {t.mean():.3f} | Brier {np.mean((o[nm+"_tie"]-t)**2):.4f}')
c=o.assign(b=pd.cut(o.D_tie,[0,.2,.22,.24,.26,.28,1]),t=t).groupby('b',observed=True).agg(n=('t','size'),predit=('D_tie','mean'),reel=('t','mean')).round(3); print('  calibration D:'); print(c.to_string())
tt=o[t==1]; print('  qui gagne la prolongation : Brier modele %.4f | taux constant %.4f | 50/50 %.4f (n=%d)'%(np.mean((tt.pot-tt.win)**2),np.mean((tt.potc-tt.win)**2),np.mean((0.5-tt.win)**2),len(tt)))
print('-- Victoire (Brier, logloss) vs V2.1 memes matchs')
print(f'  V2.1 {np.mean((o.P21-y)**2):.4f} {ll(o.P21.values,y).mean():.4f}')
for nm in 'ABCD':
    p=o[nm+'_win'].values; print(f'  {nm}: {np.mean((p-y)**2):.4f} {ll(p,y).mean():.4f}  ecart Brier vs V2.1 {ci((p-y)**2-(o.P21.values-y)**2)}')
if MODE!='dev': print(f'  marche {np.mean((o.p_mkt-y)**2):.4f} | D vs marche {ci((o.D_win.values-y)**2-(o.p_mkt.values-y)**2)}')
print('-- Points au classement (domicile)')
pts=np.where(o.win==1,2,np.where(o.fin!='REG',1,0))
for nm in 'ABCD': print(f'  {nm}: points attendus {o[nm+"_pts"].mean():.3f} reels {pts.mean():.3f} | MAE par match {np.abs(o[nm+"_pts"]-pts).mean():.3f}')
print('-- Scores exacts (D) : predit vs reel, frequence')
rows=[]
for k in [c_ for c_ in o.columns if c_.startswith('s') and '-' in c_]:
    i,j=map(int,k[1:].split('-')); rows.append((k[1:],o[k].mean(),((o.rh==i)&(o.ra==j)).mean(),((o.rh==i)&(o.ra==j)).sum()))
print(pd.DataFrame(rows,columns=['score','predit','reel','n']).round(4).to_string(index=False))
ad=(o.rh-o.ra).abs(); print('  ecart >=4 buts reel %.3f'%(ad>=4).mean())
