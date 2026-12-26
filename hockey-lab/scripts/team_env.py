"""(a) Environnement offensif des équipes : l'erreur moyenne de v7.1 au sein d'une équipe est-elle prévisible avant la saison ?
Correction d'équipe (ridge, saisons passées seulement) appliquée à chaque joueur. Saisons jugées 2018-19 à 2025-26.
(b) Catalogue des plus grosses erreurs de v7.1 et leurs causes (mesurées après coup)."""
import glob, numpy as np, pandas as pd
from sklearn.linear_model import Ridge
A = pd.read_pickle('/home/claude/lab/strict_all.pkl')
C = pd.concat([pd.read_pickle(f) for f in sorted(glob.glob('/home/claude/lab/strict_c1_parts/*.pkl'))], ignore_index=True)[['season', 'pid', 'v7c']]
A = A.merge(C, on=['season', 'pid'], how='left'); A['v71'] = A.v7c.fillna(A.v7)
sk = pd.read_pickle('/home/claude/lab/sk.pkl'); sk = sk[sk.season.between(2014, 2025)]
W = pd.read_pickle('/home/claude/lab/mp_games.pkl')[['pid', 'gameId', 'I_F_xGoals__all', 'OnIce_F_goals__all', 'OnIce_F_xGoals__all']]
first = sk.sort_values('gameDate').groupby(['season', 'pid']).team.first().rename('team').reset_index()
A = A.merge(first, on=['season', 'pid'], how='left'); A['res'] = A.fpg - A.v71
# équipe : résidu moyen (pondéré matchs), FP, buts, xG
x = sk.merge(W, on=['pid', 'gameId'], how='left')
T = x.groupby(['season', 'team']).agg(fp=('fp', 'sum'), gf=('g', 'sum'), ixg=('I_F_xGoals__all', 'sum')).reset_index(); T['fin'] = T.gf / T.ixg
tr_ = A.dropna(subset=['team']).groupby(['season', 'team']).apply(lambda d: pd.Series({'tres': np.average(d.res, weights=d.gp.clip(lower=1)), 'proj': (d.v71 * 82).sum()})).reset_index()
T = T.merge(tr_, on=['season', 'team'], how='left')
L = T[['season', 'team', 'fp', 'fin', 'tres']].copy(); L['season'] += 1; L.columns = ['season', 'team', 'fp_ly', 'fin_ly', 'tres_ly']
T = T.merge(L, on=['season', 'team'], how='left')
# roulement : part des FP de l'an passé de l'équipe partis
ly = sk.groupby(['season', 'pid', 'team']).fp.sum().reset_index(); ly['season'] += 1
ly = ly.merge(first.rename(columns={'team': 'tnow'}), on=['season', 'pid'], how='left'); ly['left'] = ly.tnow != ly.team
to = ly.groupby(['season', 'team']).apply(lambda d: d[d.left].fp.sum() / max(d.fp.sum(), 1)).rename('turnover').reset_index()
T = T.merge(to, on=['season', 'team'], how='left'); T['proj_vs_ly'] = T.proj / T.fp_ly.replace(0, np.nan)
FE = ['tres_ly', 'fin_ly', 'turnover', 'proj_vs_ly']
print('persistance du résidu d\'équipe d\'une saison à l\'autre : corr', round(T[['tres', 'tres_ly']].dropna().corr().iloc[0, 1], 3))
print('corr. résidu d\'équipe ↔', {f: round(T[[f, 'tres']].dropna().corr().iloc[0, 1], 3) for f in FE})
out = []
for s in range(2018, 2026):
    tr = T[(T.season < s) & (T.season >= 2016)].dropna(subset=FE + ['tres']); te = T[T.season == s].copy()
    m = Ridge(alpha=1.0).fit((tr[FE] - tr[FE].mean()) / tr[FE].std(), tr.tres); te['corr'] = m.predict(((te[FE] - tr[FE].mean()) / tr[FE].std()).fillna(0)); out.append(te)
TT = pd.concat(out); R = A[A.season.between(2018, 2025)].merge(TT[['season', 'team', 'corr']], on=['season', 'team'], how='left'); R['corr'] = R['corr'].fillna(0)
R['v71t'] = R.v71 + R['corr']
mae = lambda d, v: np.average((d[v] - d.fpg).abs(), weights=d.gp.clip(lower=1))
print(f'MAE v7.1 {mae(R, "v71"):.4f} → avec correction d\'équipe {mae(R, "v71t"):.4f} · saisons gagnées {sum(mae(d, "v71t") < mae(d, "v71") for _, d in R.groupby("season"))}/8')
print('écart-type du résidu d\'équipe réel :', round(T.tres.std(), 3), '· de la correction prédite :', round(TT['corr'].std(), 3))
# ---------- (b) catalogue des grosses erreurs
P = A[A.gp >= 30].copy()
cur = sk.groupby(['season', 'pid']).agg(toi=('toi', 'mean'), pptoi=('pptoi', 'mean')).reset_index()
lyy = cur.copy(); lyy['season'] += 1; lyy.columns = ['season', 'pid', 'toi_ly', 'pptoi_ly']
ixg = x.groupby(['season', 'pid']).agg(g=('g', 'sum'), ixg=('I_F_xGoals__all', 'sum'), og=('OnIce_F_goals__all', 'sum'), oxg=('OnIce_F_xGoals__all', 'sum')).reset_index()
P = P.merge(cur, on=['season', 'pid']).merge(lyy, on=['season', 'pid'], how='left').merge(ixg, on=['season', 'pid'], how='left')
P['d_toi'] = (P.toi - P.toi_ly) / 60; P['d_pp'] = (P.pptoi - P.pptoi_ly) / 60; P['fin'] = P.g / P.ixg; P['oluck'] = P.og / P.oxg
P['err'] = P.res * P.gp
def tags(r):
    t = []
    if pd.isna(r.toi_ly): t.append('recrue/sans saison')
    if r.d_toi >= 2: t.append('glace +2 min')
    if r.d_toi <= -2: t.append('glace −2 min')
    if r.d_pp >= 1: t.append('AN +1 min')
    if r.d_pp <= -1: t.append('AN −1 min')
    if r.fin >= 1.35: t.append('finition chanceuse')
    if r.fin <= .7: t.append('finition malchanceuse')
    if r.oluck >= 1.2: t.append('chance sur la glace')
    if r.oluck <= .83: t.append('malchance sur la glace')
    if r.age <= 23: t.append('≤ 23 ans')
    if r.age >= 32: t.append('32 ans +')
    if r.moved == 1: t.append('nouvelle équipe')
    return t
P['tags'] = P.apply(tags, axis=1)
nm = sk.groupby('pid').name.first(); P['name'] = P.pid.map(nm)
U = P.sort_values('err', ascending=False).groupby('season').head(10); O_ = P.sort_values('err').groupby('season').head(10)
def freq(d): return pd.Series([t for ts in d.tags for t in ts]).value_counts() / len(d)
F = pd.DataFrame({'sous-estimés (top 10/saison)': freq(U), 'surestimés (top 10/saison)': freq(O_), 'tous (30+ matchs)': freq(P)}).fillna(0).round(2)
print(f'\n=== Causes (mesurées après coup) : fréquence chez les {len(U)} plus grosses sous-estimations, {len(O_)} surestimations, et chez tous ===')
print(F.sort_values('sous-estimés (top 10/saison)', ascending=False).to_string())
print('\nPlus grosses sous-estimations par saison (FP totaux manqués) :')
for s, d in U.groupby('season'): print(f'  {s}-{(s+1)%100:02d} : ' + ' · '.join(f'{r.name} {r.err:+.0f} ({", ".join(r.tags[:3]) or "—"})' for r in d.head(4).itertuples()))
print('\nPlus grosses surestimations par saison :')
for s, d in O_.groupby('season'): print(f'  {s}-{(s+1)%100:02d} : ' + ' · '.join(f'{r.name} {r.err:+.0f} ({", ".join(r.tags[:3]) or "—"})' for r in d.head(4).itertuples()))
P.to_pickle('/home/claude/lab/errors_v71.pkl')
