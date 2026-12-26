import sys, csv, re, unicodedata; sys.path.insert(0, '/home/claude/scripts')
import numpy as np, pandas as pd
SC = dict(g=3, a=2, ppp=.5, shp=.5, sog=.2, hit=.2, blk=.4); ST = list(SC)
def key(n):
    n = unicodedata.normalize('NFD', str(n)).encode('ascii', 'ignore').decode().lower(); n = re.sub(r'\(.*?\)', '', n); return re.sub(r'[^a-z]', '', n)
COL = dict(g='G', a='A', ppp='PPP', shp='SHP', sog='SOG', hit='HIT', blk='BLK')
TEAMFIX = {'TB': 'TBL', 'NJ': 'NJD', 'SJ': 'SJS', 'LA': 'LAK', 'ARI': 'ARI', 'UTA': 'UTA', 'VGS': 'VGK', 'WAS': 'WSH', 'MON': 'MTL', 'CLB': 'CBJ', 'NAS': 'NSH', 'WIN': 'WPG', 'CAL': 'CGY'}
def load(path, scaled):
    rows = list(csv.reader(open(path, encoding='utf-8-sig')))
    hi = next(i for i, r in enumerate(rows) if 'PLAYER' in r and 'GP' in r); h = rows[hi]; w = rows[hi - 1] if hi > 0 else None; out = {}
    for r in rows[hi + 1:]:
        d = dict(zip(h, r))
        try: gp = float(d.get('GP') or 0)
        except ValueError: continue
        if not gp or d.get('POS') == 'G' or not d.get('PLAYER'): continue
        o = {'team': TEAMFIX.get(d.get('TEAM', '').strip(), d.get('TEAM', '').strip()), 'pos': d.get('POS', ''), 'gp': gp}
        for k in ST:
            v = float(d.get(COL[k]) or 0)
            if scaled: v /= float(w[h.index(COL[k])])
            o[k] = v / gp
        out.setdefault(key(d['PLAYER']), []).append(o)
    return out
GAF = {2021: load('/home/claude/lab/gaf/gaf2122.csv', True)}
for y in (2022, 2023, 2024, 2025): GAF[y] = load(f'/home/claude/lab/gaf/gaf{y % 100:02d}{(y + 1) % 100:02d}.csv', False)
ALIAS = {'mackcelebrini': 'macklincelebrini', 'matthewboldy': 'mattboldy', 'mitchmarner': 'mitchellmarner'}
O = pd.read_pickle('/home/claude/lab/ab_test.pkl'); d = O[O.n == 0].copy()
sk = pd.read_pickle('/home/claude/lab/sk.pkl')
T = sk.groupby(['season', 'pid']).agg(team0=('team', 'first'), team=('team', 'last'), toi=('toi', 'mean'), pp=('ppsh', 'mean'), gp=('fp', 'size'), g=('g', 'sum'), sog=('sog', 'sum'), fp=('fp', 'sum')).reset_index()
d = d.merge(T[['season', 'pid', 'team0', 'toi', 'pp']], on=['season', 'pid'], how='left')
ly = T.copy(); ly['season'] += 1; ly = ly.rename(columns={c: c + '_ly' for c in ['team0', 'team', 'toi', 'pp', 'gp', 'g', 'sog', 'fp']})
d = d.merge(ly, on=['season', 'pid'], how='left')
# GAF corrigé : homonymes départagés par l'équipe (cette saison, sinon l'an passé) et la position
nfix = 0
for c in ST: d['gaf_' + c] = np.nan
for i, r in d.iterrows():
    k = ALIAS.get(key(r['name']), key(r['name'])); L = GAF[r.season].get(k, [])
    if len(L) > 1:
        m = [o for o in L if o['team'] in (r.team0, r.team_ly)] or [o for o in L if (o['pos'].startswith('D')) == (r.grp == 'D')]; nfix += 1
        L = m[:1] if m else []
    if L:
        for c in ST: d.at[i, 'gaf_' + c] = L[0][c]
print('homonymes départagés :', nfix)
d = d.dropna(subset=['gaf_g'])
E = pd.read_pickle('/home/claude/lab/engine5.pkl')[['season', 'pid', 'moved', 'age', 'gp1', 'fpg1', 'fpg2', 'fpg3', 'toi1', 'pp1', 'pick', 'g1', 'sog1', 'g2', 'sog2', 'g3', 'sog3', 'gp2', 'gp3']]
d = d.merge(E, on=['season', 'pid'], how='left')
d['gaf'] = sum(SC[c] * d['gaf_' + c] for c in ST); d['v5'] = sum(SC[c] * d['v5_' + c] for c in ST)
d['eg'] = (d.gaf - d.r_fp).abs(); d['e5'] = (d.v5 - d.r_fp).abs()
d.to_pickle('/home/claude/lab/gaf_vs_v5.pkl')
def seg(name, x):
    if len(x) < 30: return
    best = min(np.linspace(0, 1, 11), key=lambda w: ((w * x.gaf + (1 - w) * x.v5 - x.r_fp).abs()).mean())
    bias_g = (x.gaf - x.r_fp).mean(); bias_5 = (x.v5 - x.r_fp).mean()
    print(f'{name:46s} n={len(x):4d} · erreur GAF {x.eg.mean():.3f} / v5 {x.e5.mean():.3f} · biais GAF {bias_g:+.2f} / v5 {bias_5:+.2f} · poids GAF idéal {best:.1f}')
print('\n=== TOUS (homonymes corrigés) ==='); seg('tous', d)
print('\n=== stat par stat : erreur sur le taux par match (pondérée par la valeur en FP) ===')
for c in ST:
    eg = (SC[c] * (d['gaf_' + c] - d['r_' + c]).abs()).mean(); e5 = (SC[c] * (d['v5_' + c] - d['r_' + c]).abs()).mean()
    w = min(np.linspace(0, 1, 11), key=lambda w: (SC[c] * (w * d['gaf_' + c] + (1 - w) * d['v5_' + c] - d['r_' + c]).abs()).mean())
    print(f'  {c:4s} GAF {eg:.4f} · v5 {e5:.4f} · {"GAF" if eg < e5 else "v5 "} meilleur · poids GAF idéal {w:.1f}')
print('\n=== position ==='); seg('attaquants', d[d.grp == 'F']); seg('défenseurs', d[d.grp == 'D'])
print('\n=== profil de la saison passée ===')
d['jump'] = d.fpg1 - d[['fpg2', 'fpg3']].mean(axis=1)
seg('gros bond l\'an passé (+0,5 FP/m vs avant)', d[d.jump >= .5]); seg('grosse chute l\'an passé (−0,5 FP/m)', d[d.jump <= -.5]); seg('stable', d[d.jump.abs() < .2])
d['sh1'] = d.g1 / d.sog1; d['shc'] = (d.g2.fillna(0) * d.gp2.fillna(0) + d.g3.fillna(0) * d.gp3.fillna(0)) / (d.sog2.fillna(0) * d.gp2.fillna(0) + d.sog3.fillna(0) * d.gp3.fillna(0))
seg('% de tirs l\'an passé ≥ 5 points au-dessus de sa carrière', d[d.sh1 - d.shc >= .05]); seg('% de tirs ≥ 5 points sous sa carrière', d[d.sh1 - d.shc <= -.05])
seg('blessé l\'an passé (20-60 matchs)', d[d.gp1.between(20, 60)])
seg('1re vague d\'AN l\'an passé (≥ 55 % du temps)', d[d.pp1 >= .55]); seg('peu d\'AN l\'an passé (< 20 %)', d[d.pp1 < .2])
print('\n=== jeunes ===')
seg('22 ans et moins, choix de 1re ronde (≤ 32)', d[(d.age <= 22) & (d.pick <= 32)]); seg('22 ans et moins, choix plus tardif', d[(d.age <= 22) & ((d.pick > 32) | d.pick.isna())])
print('\n=== niveau du joueur (selon la moyenne des deux) ===')
d['lvl'] = (d.gaf + d.v5) / 2
for a, b in [(0, 1.5), (1.5, 2.2), (2.2, 3), (3, 4), (4, 9)]: seg(f'projeté {a}-{b} FP/m', d[d.lvl.between(a, b)])
print('\n=== contexte d\'équipe (après coup : qui l\'a vu venir ?) ===')
TG = sk.groupby(['season', 'team']).agg(fpt=('fp', 'sum'), n=('gameId', 'nunique')).reset_index(); TG['tf'] = TG.fpt / TG.n
TGl = TG.copy(); TGl['season'] += 1
d = d.merge(TG[['season', 'team', 'tf']].rename(columns={'team': 'team0'}), on=['season', 'team0'], how='left').merge(TGl[['season', 'team', 'tf']].rename(columns={'team': 'team0', 'tf': 'tf_ly'}), on=['season', 'team0'], how='left')
d['dt'] = d.tf / d.tf_ly - 1
seg('équipe nettement meilleure (+10 % de FP)', d[d.dt >= .1]); seg('équipe nettement pire (−10 %)', d[d.dt <= -.1])
print('\n=== tendance de GAF par saison (les analystes s\'améliorent-ils ?) ===')
for s in sorted(d.season.unique()): seg(f'saison {s}-{(s+1)%100:02d}', d[d.season == s])
