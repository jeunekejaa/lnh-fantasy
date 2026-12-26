"""Diagnostic : où notre projection d'avant-saison perd-elle contre GAF ? (2021-22 à 2025-26)"""
import sys, csv, re, json, unicodedata; sys.path.insert(0, '/home/claude/scripts')
import numpy as np, pandas as pd, lab_eval as L
def key(n):
    n = unicodedata.normalize('NFD', str(n)).encode('ascii', 'ignore').decode().lower(); n = re.sub(r'\(.*?\)', '', n); return re.sub(r'[^a-z]', '', n)
ALIAS = {'mackcelebrini': 'macklincelebrini', 'matthewboldy': 'mattboldy', 'mitchmarner': 'mitchellmarner'}
ST = ['g', 'a', 'ppp', 'shp', 'sog', 'hit', 'blk']; COL = dict(g='G', a='A', ppp='PPP', shp='SHP', sog='SOG', hit='HIT', blk='BLK')
def load(path, scaled):
    rows = list(csv.reader(open(path, encoding='utf-8-sig')))
    hi = next(i for i, r in enumerate(rows) if 'PLAYER' in r and 'GP' in r); h = rows[hi]; w = rows[hi - 1] if hi > 0 else None; out = {}
    for r in rows[hi + 1:]:
        d = dict(zip(h, r))
        try: gp = float(d.get('GP') or 0)
        except ValueError: continue
        if not gp or d.get('POS') == 'G' or not d.get('PLAYER'): continue
        o = {}
        for k in ST:
            v = float(d.get(COL[k]) or 0)
            if scaled: v /= float(w[h.index(COL[k])])
            o[k] = v / gp
        o['gp'] = gp; kk = key(d['PLAYER']); out[ALIAS.get(kk, kk)] = o
    return out
GAF = {2021: load('/home/claude/lab/gaf/gaf2122.csv', True)}
for y in (2022, 2023, 2024, 2025): GAF[y] = load(f'/home/claude/lab/gaf/gaf{y % 100:02d}{(y + 1) % 100:02d}.csv', False)
print('joueurs GAF par saison :', {y: len(g) for y, g in GAF.items()}, '· McDavid 21-22 buts/82 :', round(GAF[2021]['connormcdavid']['g'] * 82, 1))
sk = L.load(); H = L.history(sk)
tot = sk.groupby(['season', 'pid']).agg(name=('name', 'first'), team=('team', 'last'), team0=('team', 'first'), grp=('grp', 'first'), gp=('fp', 'size'),
      fp=('fp', 'sum'), toi=('toi', 'sum')).reset_index()
tot['fpg'] = tot['fp'] / tot['gp']; tot['k'] = tot['name'].map(key).map(lambda k: ALIAS.get(k, k))
lyT = tot[['season', 'pid', 'team', 'toi', 'gp']].copy(); lyT['season'] += 1; lyT = lyT.rename(columns={'team': 'ly_team', 'toi': 'ly2_toi', 'gp': 'ly_gp2'})
X = tot[tot['season'].between(2021, 2025)].merge(H, on=['pid', 'season'], how='left').merge(lyT, on=['season', 'pid'], how='left')
# notre projection d'avant-saison (version labo du moteur) : saisons passées (1 ; 0,5 ; 0,25) ramenées vers la profondeur, K = 20 matchs
hg = X['h_gp'].fillna(0)
X['mot'] = sum(L.SC[c] * (X['h_' + c].fillna(0) + L.KH * X['grp'].map(lambda g: L.DEPTH[g][c])) / (hg + L.KH) for c in ST)
X['gaf'] = [sum(L.SC[c] * GAF[s][k][c] for c in ST) if k in GAF[s] else np.nan for s, k in zip(X['season'], X['k'])]
bios = json.load(open('/home/claude/lab/bios.json'))
X['age'] = [s - int(str(bios.get(str(p)) or '0000')[:4]) if bios.get(str(p)) else np.nan for s, p in zip(X['season'], X['pid'])]
X = X[(X['gp'] >= 20) & X['gaf'].notna()].copy()
X['mix'] = 0.8 * X['gaf'] + 0.2 * X['mot']
for c in ['gaf', 'mot', 'mix']: X['e_' + c] = (X[c] - X['fpg']).abs()
print(f'\njoueurs (20 matchs et plus, projetés par GAF) : {len(X)}')
print('erreur moyenne (FP/match) par saison :'); print(X.groupby('season')[['e_gaf', 'e_mot', 'e_mix']].mean().round(3).T.to_string())
X['seg_hist'] = pd.cut(X['h_gp'].fillna(0), [-1, 0.5, 40, 100, 1000], labels=['recrue (0 match)', 'peu d\'historique (<40)', '40-100', '100+'])
X['seg_team'] = np.where(X['ly_team'].isna(), 'pas dans la LNH l\'an passé', np.where(X['ly_team'] != X['team0'], 'a changé d\'équipe', 'même équipe'))
X['seg_age'] = pd.cut(X['age'], [0, 22, 25, 29, 32, 50], labels=['≤22', '23-25', '26-29', '30-32', '33+'])
lyt = (X['ly2_toi'] / X['ly_gp2']); X['seg_role'] = pd.cut((X['toi'] / X['gp']) / lyt - 1, [-9, -0.15, -0.05, 0.05, 0.15, 9], labels=['TJ −15 % et plus', '−15 à −5 %', 'stable', '+5 à +15 %', '+15 % et plus'])
X['seg_lvl'] = pd.cut(X['gaf'], [0, 1.5, 2.2, 3, 9], labels=['GAF < 1,5', '1,5-2,2', '2,2-3', '3+'])
X['seg_pos'] = X['grp']
def seg(col, lab):
    t = X.groupby(col, observed=True).agg(n=('fpg', 'size'), gaf=('e_gaf', 'mean'), moteur=('e_mot', 'mean'), biais_moteur=('mot', lambda s: (s - X.loc[s.index, 'fpg']).mean()), biais_gaf=('gaf', lambda s: (s - X.loc[s.index, 'fpg']).mean()))
    t['écart (moteur − GAF)'] = t['moteur'] - t['gaf']; t['part de l\'écart total'] = (t['écart (moteur − GAF)'] * t['n'] / ((X['e_mot'] - X['e_gaf']).sum())).round(2)
    print(f'\n· {lab}'); print(t.round(3).to_string())
seg('seg_hist', 'historique LNH (matchs pondérés des 3 saisons passées)'); seg('seg_team', 'équipe'); seg('seg_age', 'âge'); seg('seg_role', 'changement de temps de jeu (constaté après coup)'); seg('seg_lvl', 'niveau projeté par GAF'); seg('seg_pos', 'position')
X.to_pickle('/home/claude/lab/gafdiag.pkl')
