"""Labo : prédiction de base match par match (comme l'app, sans les analystes) + protocole de validation.
Mesure : erreur quadratique moyenne (EQM) des FP d'un match. Gain = EQM(base) − EQM(idée), > 0 = mieux.
Validation : chaque saison est prédite avec le réglage choisi sur les AUTRES saisons (hors échantillon).
"""
import numpy as np, pandas as pd

SC = dict(g=3, a=2, ppp=0.5, shp=0.5, sog=0.2, hit=0.2, blk=0.4)
COMP = list(SC)
DEPTH = {'F': dict(g=0.09, a=0.12, ppp=0.03, shp=0.0, sog=1.4, hit=1.1, blk=0.45),
         'D': dict(g=0.03, a=0.15, ppp=0.03, shp=0.0, sog=1.2, hit=1.2, blk=1.3)}
K = dict(g=40, a=50, ppp=50, shp=60, sog=15, hit=12, blk=40)    # confiance dans la saison en cours (matchs)
KH = 20                                                           # historique ramené vers la base de profondeur
TEST = list(range(2016, 2026))


def load():
    sk = pd.read_pickle('/home/claude/lab/sk.pkl')
    sk['ppsh'] = sk['ppsh'].clip(0, 1)
    return sk


def history(sk):
    """Base d'avant-saison : saisons passées du joueur (poids 1 ; 0,5 ; 0,25 par match), ramenée vers la profondeur."""
    tot = sk.groupby(['pid', 'season'])[COMP + ['toi', 'pptoi', 'tpp']].sum()
    tot['gp'] = sk.groupby(['pid', 'season']).size()
    tot = tot.reset_index()
    out = []
    for y in sorted(sk['season'].unique()):
        parts = []
        for lag, w in ((1, 1.0), (2, 0.5), (3, 0.25)):
            x = tot[tot['season'] == y - lag].copy()
            x[COMP + ['toi', 'pptoi', 'tpp', 'gp']] *= w
            parts.append(x)
        h = pd.concat(parts).groupby('pid')[COMP + ['toi', 'pptoi', 'tpp', 'gp']].sum().reset_index()
        h['season'] = y
        ly = tot[tot['season'] == y - 1][['pid', 'gp', 'toi']].rename(columns={'gp': 'ly_gp', 'toi': 'ly_toi'})
        out.append(h.merge(ly, on='pid', how='left'))
    H = pd.concat(out, ignore_index=True)
    H = H.rename(columns={c: 'h_' + c for c in COMP + ['toi', 'pptoi', 'tpp', 'gp']})
    return H


def base(sk, H=None):
    """Prédiction de base de chaque composante, + contexte du match tel que l'app le fait déjà."""
    H = history(sk) if H is None else H
    d = sk.merge(H, on=['pid', 'season'], how='left')
    hg = d['h_gp'].fillna(0); n = d['n']
    for c in COMP:
        dp = d['grp'].map(lambda g: DEPTH[g][c])
        prior = (d['h_' + c].fillna(0) + KH * dp) / (hg + KH)
        cur = np.where(n > 0, d['c_' + c] / n.clip(lower=1), 0)
        d['p_' + c] = (K[c] * prior + n * cur) / (K[c] + n)
    # contexte déjà dans l'app : domicile, 2e soir, adversaire au 2e soir (buts ±4,4 %, −5 %, +4,4 % ; tirs ±2,2 %, −2,1 %, +2,9 %)
    hm = np.where(d['home'] == 1, 1, -1)
    fo = (1 + 0.044 * hm) * np.where(d['b2b'] == 1, 0.95, 1) * np.where(d['ob2b'] == 1, 1.044, 1)
    fs = (1 + 0.022 * hm) * np.where(d['b2b'] == 1, 0.979, 1) * np.where(d['ob2b'] == 1, 1.029, 1)
    # défense adverse (comme l'app : coef 0,15 sur les buts accordés, 0,6 sur les tirs accordés, ramenés avec K = 10 matchs)
    lgGA = d.groupby('season')['g'].transform('sum') / d.groupby('season')['gameId'].transform('nunique') / 2
    lgSA = d.groupby('season')['sog'].transform('sum') / d.groupby('season')['gameId'].transform('nunique') / 2
    on = d['c_n'].fillna(0)
    gaD = (d['c_ga'].fillna(0) + 10 * lgGA) / (on + 10) / lgGA - 1
    saD = (d['c_sa'].fillna(0) + 10 * lgSA) / (on + 10) / lgSA - 1
    m = np.clip(1 + 0.15 * gaD + 0.6 * saD, 0.8, 1.25)
    for c in ['g', 'a', 'ppp', 'shp']: d['p_' + c] *= fo * m
    d['p_sog'] *= fs * m
    d['pfp'] = sum(SC[c] * d['p_' + c] for c in COMP)
    return d


def fp_of(d, pref='p_'):
    return sum(SC[c] * d[pref + c] for c in COMP)


def mse_by_season(d, pred, mask=None):
    m = (d['season'].isin(TEST)) & (d['n'] >= 5) if mask is None else mask
    e = (d.loc[m, 'fp'] - pred[m]) ** 2
    return e.groupby(d.loc[m, 'season']).mean()


def _agg(d, pred, m):
    x = pd.DataFrame({'s': d.loc[m, 'season'], 'f': d.loc[m, 'fp'], 'p': pred[m]})
    x['ff'] = x['f'] ** 2; x['fp'] = x['f'] * x['p']; x['pp'] = x['p'] ** 2
    return x.groupby('s')[['f', 'p', 'ff', 'fp', 'pp']].sum().assign(N=x.groupby('s').size())


def _cal_mse(A):
    """EQM par saison après calibration : la prédiction est multipliée par c = Σréel/Σprévu des AUTRES saisons."""
    out = {}
    for s in A.index:
        o = A.drop(s); c = o['f'].sum() / o['p'].sum(); r = A.loc[s]
        out[s] = (r['ff'] - 2 * c * r['fp'] + c * c * r['pp']) / r['N']
    return pd.Series(out)


def loso(d, make, grid, label, mask=None, show=True):
    """make(d, theta) → prédiction FP. Pour chaque saison test : theta (et la calibration globale) choisis sur les autres saisons."""
    m = (d['season'].isin(TEST)) & (d['n'] >= 5) if mask is None else mask
    Ab = _agg(d, d['pfp'], m); b = _cal_mse(Ab)
    tabA = {th: _agg(d, make(d, th), m) for th in grid}
    tab = {th: _cal_mse(A) for th, A in tabA.items()}
    # erreur sur les autres saisons pour choisir theta (avec leur propre calibration)
    gains, picks = {}, {}
    for s in b.index:
        best = min(grid, key=lambda th: sum(tab[th][x] for x in b.index if x != s))
        picks[s] = best; gains[s] = b[s] - tab[best][s]
    g = pd.Series(gains)
    full = min(grid, key=lambda th: tab[th].sum())
    if show:
        print(f'— {label}')
        print('   gain hors échantillon (EQM, FP²/match) par saison :', ' '.join(f'{s % 100:02d}:{v:+.4f}' for s, v in g.items()))
        print(f'   saisons gagnées {int((g > 0).sum())}/{len(g)} · gain moyen {g.mean():+.4f} · réglage sur tout : {full}'
              f' · EQM base {b.mean():.4f}')
    return g, full, tab


def roles(d, sk=None):
    """Ajoute à la base les deux ajustements de rôle que l'app fait déjà :
    1) rôle de la saison : (temps de jeu cette saison ÷ saison passée)^0,5 sur la base d'avant-saison (buts, passes, tirs, MÉ, TB),
       5 matchs et plus, 15 matchs et plus la saison passée, borné 0,6–1,6 ;
    2) rôle récent : (temps de jeu des 10 derniers matchs ÷ saison)^0,25 sur tout, borné 0,7–1,4."""
    d = d.copy()
    toiN = (d['c_toi'] / d['n'].clip(lower=1)).where(d['n'] >= 5)
    lyt = (d['ly_toi'] / d['ly_gp']).where(d['ly_gp'] >= 15)
    rf = (toiN / lyt).pow(0.5).clip(0.6, 1.6).fillna(1)
    w = K.copy()
    for c in ['g', 'a', 'sog', 'hit', 'blk']:
        # la part « base d'avant-saison » de la projection est k/(k+n) : on la multiplie par rf
        part = w[c] / (w[c] + d['n'])
        d['p_' + c] = d['p_' + c] * (1 + part * (rf - 1))
    if 'l10_toi' in d:
        rec = ((d['l10_toi'] / 10) / toiN).pow(0.25).clip(0.7, 1.4).fillna(1)
        for c in COMP: d['p_' + c] *= rec
    d['pfp'] = fp_of(d)
    return d
