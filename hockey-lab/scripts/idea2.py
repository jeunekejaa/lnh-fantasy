import sys; sys.path.insert(0, '/home/claude/scripts')
import numpy as np, pandas as pd, lab_eval as L
d = pd.read_pickle('/home/claude/lab/base.pkl'); gl = pd.read_pickle('/home/claude/lab/gl.pkl')
gl = gl.sort_values(['gid', 'date', 'gameId']).copy()
for c in ['saves', 'shotsAgainst', 'goalsAgainst']: gl[c] = pd.to_numeric(gl[c], errors='coerce').fillna(0)
gb = gl.groupby(['season', 'gid']); gl['c_sv'] = gb['saves'].cumsum() - gl['saves']; gl['c_sh'] = gb['shotsAgainst'].cumsum() - gl['shotsAgainst']
tot = gl.groupby(['gid', 'season'])[['saves', 'shotsAgainst']].sum().reset_index()
lg = gl.groupby('season').apply(lambda x: x['saves'].sum() / x['shotsAgainst'].sum()).to_dict()
H = []
for y in sorted(gl['season'].unique()):
    p = []
    for lag, w in ((1, 1), (2, .6), (3, .35)):
        x = tot[tot['season'] == y - lag].copy(); x[['saves', 'shotsAgainst']] *= w; p.append(x)
    h = pd.concat(p).groupby('gid')[['saves', 'shotsAgainst']].sum().reset_index(); h['season'] = y; H.append(h)
H = pd.concat(H).rename(columns={'saves': 'h_sv', 'shotsAgainst': 'h_sh'})
gl = gl.merge(H, on=['gid', 'season'], how='left').fillna({'h_sv': 0, 'h_sh': 0})
def svq(KS):
    lgs = gl['season'].map(lg)
    return (gl['h_sv'] + gl['c_sv'] + KS * (lgs - 0.006)) / (gl['h_sh'] + gl['c_sh'] + KS)   # inconnu : un peu sous la moyenne
st = gl[gl['gamesStarted'] == 1][['season', 'gameId', 'team', 'gid']].copy()
for KS in (1500, 3000):
    st['sv%d' % KS] = svq(KS)[gl['gamesStarted'] == 1].values
# moyenne de son équipe : moyenne des départs de la saison jusqu'ici (ramenée vers son historique) — via le cumul des départs passés
st = st.sort_values(['team', 'season', 'gameId'])
for KS in (1500, 3000):
    c = 'sv%d' % KS
    st['tm' + c] = st.groupby(['season', 'team'])[c].transform(lambda x: x.shift(1).expanding().mean())
    st['tm' + c] = st['tm' + c].fillna(st[c])
st = st.rename(columns={'team': 'opp', 'gid': 'ogid'})
d = d.merge(st, on=['season', 'gameId', 'opp'], how='left')
print('couverture gardien adverse', round(d['sv1500'].notna().mean(), 3))
OFF = ['g', 'a', 'ppp', 'shp']
def make(KS, rel):
    sv = d['sv%d' % KS]; ref = d['tmsv%d' % KS] if rel else d['season'].map(lg)
    f = ((1 - sv) / (1 - ref)).fillna(1).clip(0.6, 1.5)
    def mk(dd, beta):
        mult = f ** beta
        return L.fp_of(dd) + sum(L.SC[c] * dd['p_' + c] * (mult - 1) for c in OFF)
    return mk, f
for KS in (1500, 3000):
    for rel in (True, False):
        mk, f = make(KS, rel)
        L.loso(d, mk, [0, 0.25, 0.5, 0.75, 1.0, 1.25], f'gardien adverse · K={KS} tirs · {"vs son équipe" if rel else "vs la ligue"} (écart-type du facteur {f.std():.3f})')
d[['season', 'gameId', 'pid', 'sv1500', 'tmsv1500', 'sv3000', 'tmsv3000']].to_pickle('/home/claude/lab/idea2.pkl')
