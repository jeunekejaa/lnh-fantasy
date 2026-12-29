"""Construit les variables AVANT-MATCH pour toute paire (gardien, match, date de reference « asof ») : tout est calcule avec des matchs
de date < asof (merge_asof strict). asof = date du match (mode depart) ou lundi (mode semaine).
Equipe / adversaire : taux de la saison a date (xG V4 hors echantillon xg_<s>.parquet, tirs, buts, victoires), retrecis vers un a priori
(0,5 * equipe saison passee + 0,5 * ligue saison passee) avec K = 10 matchs ; xG manquant -> compte a part (n_xg), jamais 0.
Gardien : APP (formule de l'app, comme revalidation/g6_reval.py : moteur 6/3/1 + GAF 2021-2025, (80 base + FP)/(80 + MJ)) a date ;
% d'arrets retreci (G6 : 3 saisons 1/.5/.25 + saison a date, Kb = 16000 vers la ligue passee).
Match (calendrier, connu d'avance) : domicile, dos a dos, 3 en 4, deplacement (km), repos, pour l'equipe et l'adversaire."""
import os, re, unicodedata, numpy as np, pandas as pd
L = '/home/claude/lab/'; X = L + 'xg_v4/'; O = L + 'gardiens_A/'
gl = pd.read_pickle(L + 'gl.pkl'); gl['date'] = pd.to_datetime(gl.gameDate)
for c in ('wins', 'goalsAgainst', 'saves', 'shotsAgainst', 'shutouts', 'otLosses', 'gamesStarted', 'timeOnIce'): gl[c] = pd.to_numeric(gl[c], errors='coerce').fillna(0)
gl['fp'] = 3 * gl.wins - gl.goalsAgainst + .2 * gl.saves + 3 * gl.shutouts + gl.otLosses
gl['played'] = ((gl.timeOnIce > 0) | (gl.gamesStarted == 1)).astype(int)
gl = gl.sort_values(['date', 'gameId']).reset_index(drop=True)
tg = pd.read_pickle(L + 'tg.pkl'); tg['date'] = pd.to_datetime(tg.date)
# ---------- xG V4 par equipe-match (hors filet desert) ----------
eq = pd.read_csv(X + 'donnees_xg/equipes.csv', encoding='utf-8-sig'); MAP = {(r.season, r.team): r.equipe for r in eq.itertuples()}
xs = []
for s in range(2012, 2027):
    x = pd.read_parquet(X + f'xg_{s}.parquet', columns=['game', 'season', 'team', 'en', 'xg']); x = x[x.en == 0]
    a = x.groupby(['game', 'team']).xg.sum().reset_index(); a['season'] = s; xs.append(a)
xs = pd.concat(xs); xs['ab'] = [MAP.get((s, t)) for s, t in zip(xs.season, xs.team)]
print('xG sans abreviation :', xs.ab.isna().sum())
xf = xs.rename(columns={'game': 'gameId', 'ab': 'team_', 'xg': 'xgf'})[['gameId', 'team_', 'xgf']]
tg = tg.merge(xf.rename(columns={'team_': 'team'}), on=['gameId', 'team'], how='left').merge(xf.rename(columns={'team_': 'opp', 'xgf': 'xga'}), on=['gameId', 'opp'], how='left')
both = tg.xgf.notna() & tg.xga.notna(); tg.loc[~both, ['xgf', 'xga']] = np.nan
print('couverture xG par saison :', tg[tg.season >= 2012].groupby('season').xgf.apply(lambda v: round(v.notna().mean(), 3)).to_dict())
STATS = ['xgf', 'xga', 'sf', 'sa', 'gf', 'ga', 'wins']
tg = tg.sort_values(['team', 'date', 'gameId']).reset_index(drop=True)
LGs = tg.groupby('season')[STATS].mean(); lyT = tg.groupby(['season', 'team'])[STATS].mean()
TT = tg[['season', 'team', 'date'] + STATS].copy(); g = TT.groupby(['season', 'team'])
for c in STATS:
    TT['c_' + c] = g[c].cumsum(); TT['n_' + c] = g[c].transform(lambda v: v.notna().cumsum())
TT = TT[['season', 'team', 'date'] + ['c_' + c for c in STATS] + ['n_' + c for c in STATS]]
def team_asof(P, side):
    """P : colonnes season, <side>, asof -> taux retrecis de <side> a date (strictement avant asof)."""
    q = P[['season', side, 'asof']].drop_duplicates().rename(columns={side: 'team'}).sort_values('asof')
    t = TT.sort_values('date'); m = pd.merge_asof(q, t, left_on='asof', right_on='date', by=['season', 'team'], allow_exact_matches=False)
    pre = 'o_' if side == 'opp' else 't_'
    for c in STATS:
        lg = m.season.map(lambda s: LGs.loc[s - 1, c] if s - 1 in LGs.index else np.nan)
        ly = pd.Series([lyT.loc[(s - 1, tm), c] if (s - 1, tm) in lyT.index else np.nan for s, tm in zip(m.season, m.team)], index=m.index)
        prior = (.5 * ly.fillna(lg) + .5 * lg); n = m['n_' + c].fillna(0); cs = m['c_' + c].fillna(0)
        m[pre + c] = (10 * prior + cs) / (10 + n) - lg
    m[pre + 'n'] = m.n_wins.fillna(0)
    return P.merge(m[['season', 'team', 'asof'] + [pre + c for c in STATS] + [pre + 'n']].rename(columns={'team': side}), on=['season', side, 'asof'], how='left')
# ---------- gardien : APP et % d'arrets a date ----------
def norm(s): s = unicodedata.normalize('NFKD', str(s)).encode('ascii', 'ignore').decode().lower(); return re.sub(r'[^a-z]', '', s)
GAF = {}
for f in sorted(os.listdir(L + 'gaf')):
    yy = int(f[3:5]) + 2000; raw = open(L + 'gaf/' + f, encoding='utf-8-sig').read().splitlines()
    i0 = next(i for i, l in enumerate(raw) if l.replace('"', '').startswith('ADP'))
    d = pd.read_csv(L + 'gaf/' + f, skiprows=i0); d = d[d.POS == 'G']; so = 'SO' if 'SO' in d else 'SHO'
    for c in ('GP', 'W', 'GA', 'SV', so, 'OTL'): d[c] = pd.to_numeric(d[c], errors='coerce')
    if i0 > 0 and d.GA.median() < 0:
        hdr = list(d.columns); w0 = pd.read_csv(L + 'gaf/' + f, nrows=1, header=None).iloc[0].tolist()
        for c in ('W', 'GA', 'SV', so, 'OTL'): d[c] = d[c] / float(w0[hdr.index(c)])
    d = d[d.GP > 0]; GAF[yy] = dict(zip(d.PLAYER.map(norm), (3 * d.W - d.GA + .2 * d.SV + 3 * d[so] + d.OTL) / d.GP))
GS = gl.groupby(['gid', 'season']).agg(sa=('shotsAgainst', 'sum'), sv=('saves', 'sum'), fp=('fp', 'sum'), gp=('played', 'sum'))
GSs = GS.reset_index(); lgfp = GSs[GSs.gp >= 20].groupby('season').apply(lambda x: x.fp.sum() / x.gp.sum(), include_groups=False)
lgsv = 1 - gl.groupby('season').goalsAgainst.sum() / gl.groupby('season').shotsAgainst.sum()
NAME = gl.groupby('gid').goalieFullName.last().map(norm).to_dict()
def gbase(gg, s):
    lg = lgfp.get(s - 1, np.nan); num, den, has = 50 * lg, 50, False; hs = hv = 0.0
    for w, ws, k_ in ((6, 1, 1), (3, .5, 2), (1, .25, 3)):
        if (gg, s - k_) in GS.index:
            r = GS.loc[(gg, s - k_)]; hs += ws * r.sa; hv += ws * r.sv
            if r.gp: num += w * r.fp; den += w * r.gp; has = True
    eng = num / den if has else lg; gaf = GAF.get(s, {}).get(NAME.get(gg), np.nan)
    return (.5 * (gaf - .5) + .5 * eng if gaf == gaf else eng), hs, hv
GB = {k: gbase(*k) for k in GS.index}
GC = gl[['gid', 'season', 'date', 'played', 'fp', 'shotsAgainst', 'saves', 'gamesStarted']].copy(); g = GC.groupby(['gid', 'season'])
for c, o in (('played', 'c_gp'), ('fp', 'c_fp'), ('shotsAgainst', 'c_sa'), ('saves', 'c_sv'), ('gamesStarted', 'c_st')): GC[o] = g[c].cumsum()
GC = GC[['gid', 'season', 'date', 'c_gp', 'c_fp', 'c_sa', 'c_sv', 'c_st']]
def goalie_asof(P):
    q = P[['gid', 'season', 'asof']].drop_duplicates().sort_values('asof')
    m = pd.merge_asof(q, GC.sort_values('date'), left_on='asof', right_on='date', by=['gid', 'season'], allow_exact_matches=False)
    for c in ('c_gp', 'c_fp', 'c_sa', 'c_sv', 'c_st'): m[c] = m[c].fillna(0)
    B = np.array([GB.get((gg, s), (np.nan, 0, 0)) if (gg, s) in GB else gbase(gg, s) for gg, s in zip(m.gid, m.season)], dtype=float)
    lg = m.season.map(lambda s: lgfp.get(s - 1, np.nan)).values; base = np.where(np.isnan(B[:, 0]), lg, B[:, 0])
    m['APP'] = (80 * base + m.c_fp) / (80 + m.c_gp)
    ls = m.season.map(lambda s: lgsv.get(s - 1, np.nan)).values; bs = B[:, 1] + m.c_sa; bv = B[:, 2] + m.c_sv
    m['g_sv'] = (bv + 16000 * ls) / (bs + 16000) - ls; m['g_st'] = m.c_st
    return P.merge(m[['gid', 'season', 'asof', 'APP', 'g_sv', 'g_st']], on=['gid', 'season', 'asof'], how='left')
def _lgapp(s):
    """APP moyen d'avant-saison : moyenne des bases (moteur + GAF) des gardiens de la saison s-1, ponderee par leurs matchs joues en s-1."""
    x = GSs[(GSs.season == s - 1) & (GSs.gp > 0)]
    if not len(x): return np.nan
    b = np.array([gbase(g_, s)[0] for g_ in x.gid]); w = x.gp.values; ok = ~np.isnan(b); return (b[ok] * w[ok]).sum() / w[ok].sum()
LGAPP = {s: _lgapp(s) for s in range(2011, 2028)}
SCH = tg[['season', 'gameId', 'team', 'opp', 'home', 'b2b', 'three4', 'travel', 'rest']].copy()
SCH['travel'] = SCH.travel.fillna(0) / 1000; SCH['rest'] = SCH.rest.clip(1, 4).fillna(3)
LGT = gl[gl.gamesStarted == 1].groupby(['season', 'date']).agg(f=('fp', 'sum'), n=('fp', 'size')).groupby(level=0).cumsum().reset_index()
LGT0 = gl[gl.gamesStarted == 1].groupby('season').fp.mean()
def league_asof(P):
    """niveau de la ligue a date : FP par depart de la saison en cours (avant asof), retreci vers la saison passee (K = 300 departs), moins la saison passee."""
    q = P[['season', 'asof']].drop_duplicates().sort_values('asof')
    m = pd.merge_asof(q, LGT.sort_values('date'), left_on='asof', right_on='date', by='season', allow_exact_matches=False)
    lp = m.season.map(lambda s: LGT0.get(s - 1, np.nan)); m['lg_dev'] = (300 * lp + m.f.fillna(0)) / (300 + m.n.fillna(0)) - lp; m['lg_prev'] = lp
    P = P.merge(m[['season', 'asof', 'lg_dev', 'lg_prev']], on=['season', 'asof'], how='left')
    if 'APP' in P: P['APP_rel'] = P.APP - P.season.map(LGAPP)   # APP relatif a l'APP moyen d'avant-saison (meme echelle que l'APP, connu avant la saison)
    return P
def features(P):
    """P : gid, season, team, gameId, asof -> + opp, variables."""
    P = P.merge(SCH, on=['season', 'gameId', 'team'], how='left')
    o = SCH.rename(columns={'team': 'opp', 'opp': 'team', 'b2b': 'o_b2b', 'three4': 'o_three4', 'travel': 'o_travel', 'rest': 'o_rest'})[['gameId', 'team', 'opp', 'o_b2b', 'o_three4', 'o_travel', 'o_rest']]
    P = P.merge(o, on=['gameId', 'team', 'opp'], how='left')
    P = team_asof(P, 'team'); P = team_asof(P, 'opp'); return league_asof(goalie_asof(P))
if __name__ == '__main__':
    st = gl[(gl.gamesStarted == 1) & (gl.season >= 2013)][['gid', 'season', 'team', 'gameId', 'date', 'fp', 'wins', 'saves', 'goalsAgainst', 'shotsAgainst', 'shutouts', 'otLosses']].copy()
    st['asof'] = st.date; F = features(st); F.to_pickle(O + 'departs.pkl'); print('departs', F.shape, F.isna().mean().round(3)[F.isna().mean() > 0].to_dict())
