"""Dump complet (tous les tirs 2026, variables + prediction Python) pour le test Node -> lab/portage/ref_xg_all.csv"""
import sys
sys.argv = ['x', '0']
exec(open('/home/claude/labo-cloud-wt/labo-cloud/portage/outils/ref_xg.py').read().split('X = pd.read_parquet')[0])
S['type'] = S.type.astype(str)
S[['game', 't', 'shooter', 'goal', 'ev'] + [c for c in F if c not in ('game',)] + ['xg_py']].to_csv('/home/claude/lab/portage/ref_xg_all.csv', index=False, float_format='%.17g')
print(len(S))
