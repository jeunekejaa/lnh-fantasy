"""Reference Python pour le portage du xG V4 : variables (feat.feats + prudent) des tirs 2026, prediction des 2 modeles,
controle contre xg_2026.parquet, export des vecteurs de test (matchs choisis) -> lab/portage/ref_xg_*.json"""
import sys, json, numpy as np, pandas as pd, lightgbm as lgb
sys.path.insert(0, '/home/claude/labo-cloud-wt/labo-cloud/chaine/xg_v4')
import feat as f
from paths import OUT
F = [c for c in f.FULL if c != 'tstate'] + ['season']
def prudent(s): s['type']=s.type.astype(str).replace('inconnu','wrist').astype('category'); s['dt0']=s.dt0.clip(lower=1); s['v0']=s.d0/s.dt0; s['vang']=s.dang/s.dt0; return s
S = prudent(f.load([2026]))
M = [lgb.Booster(model_file=str(OUT/f'modele_{i}.txt')) for i in range(2)]
p = np.mean([m.predict(S[F]) for m in M], axis=0); S['xg_py'] = p
X = pd.read_parquet(OUT/'xg_2026.parquet')
g = sorted(X.game.unique()); mid = g[len(g)//2]
S = S.merge(X[['game','t','shooter','X','Y','ev','xg']], on=['game','t','shooter','X','Y','ev'], how='left')
post = S.game >= mid
print('tirs', len(S), 'apparies', S.xg.notna().mean().round(4), '| ecart max (matchs >= mid, modele final)', float((S.xg_py - S.xg)[post].abs().max()))
print('mid', mid, 'cut (dernier match vu par le modele)', max(x for x in g if x < mid))
tg = [int(x) for x in sys.argv[1:]] or [2026020301, 2026020450, 2026020598, 2026020599, 2026020600]
out = S[S.game.isin(tg)].copy()
cols = F + ['game', 't', 'shooter', 'goal', 'xg_py', 'arena']
out['type'] = out.type.astype(str)
json.dump(dict(cut=int(max(x for x in g if x < mid)), F=F, rows=out[cols].replace({np.nan: None}).to_dict('records')), open('/home/claude/lab/portage/ref_xg_tirs.json', 'w'))
print('vecteurs de test :', len(out), 'tirs dans', out.game.nunique(), 'matchs')
