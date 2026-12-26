import sys; sys.path.insert(0, '/home/claude/scripts')
import numpy as np, pandas as pd, lab_eval as L
d = pd.read_pickle('/home/claude/lab/base.pkl')
hs = (d['h_pptoi'] / d['h_tpp']).where(d['h_tpp'] > 0)                 # part d'AN des saisons passées
ss = (d['c_pptoi'] / d['c_tpp']).where(d['c_tpp'] > 0)                 # part cette saison (avant le match)
r3 = (d['l3_pptoi'] / d['l3_tpp']).where(d['l3_tpp'] > 30)             # part des 3 derniers matchs
grp_mean = ss.groupby(d['grp']).transform('mean')
emb = ((50 * hs.fillna(grp_mean) + d['n'] * ss.fillna(grp_mean)) / (50 + d['n']))   # part « contenue » dans la projection PPP
print('couverture 3 derniers matchs', round(r3.notna().mean(), 3))
def mk_ratio(new, PPV=2.85):
    R = ((new + 0.02) / (emb + 0.02)).fillna(1).clip(0.4, 2.5)
    return lambda dd, b: L.fp_of(dd) + PPV * dd['p_ppp'] * (R ** b - 1)
grid = [0, .25, .5, .75, 1, 1.25]
L.loso(d, mk_ratio(r3), grid, 'part d\'AN des 3 derniers matchs vs part contenue dans la projection')
L.loso(d, mk_ratio(0.5 * r3 + 0.5 * ss), grid, 'moitié 3 derniers matchs, moitié saison')
L.loso(d, mk_ratio(ss), grid, 'part de la saison (sans les 3 derniers en particulier)')
# même chose, mais le rôle d'AN ne touche que les PPP (pas de report sur buts/passes) — contrôle
L.loso(d, mk_ratio(r3, PPV=0.5), grid, 'contrôle : effet sur les PPP seulement (0,5 FP)')
pd.DataFrame({'r3': r3, 'ss': ss, 'emb': emb}).assign(season=d['season'], gameId=d['gameId'], pid=d['pid']).to_pickle('/home/claude/lab/idea3.pkl')
