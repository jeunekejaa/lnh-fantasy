"""d-1.1 RECONSTRUIT (28 dec. 2026) : projection hebdomadaire des patineurs, FP par match pour la semaine lundi -> dimanche.
La definition d'origine (r6_d2026, ronde 6 du labo cloud) est PERDUE ; seuls restent : « instantanes du lundi, donnees < date », colonne fp_d11,
une fois par semaine, « lourd a porter » (donc probablement des arbres), melange Strange 75 % + d-1.1 25 % = 0,4137 au duel 20 matchs.
Reconstruction au plus pres : modele direct (d = direct) par arbres de gradient, une ligne = joueur x lundi, cible = FP moyens par match joue
dans la semaine (lundi-dimanche), poids = matchs joues. Variables : uniquement des matchs AVANT le lundi (saison en cours, 10 derniers matchs,
saison precedente, deux saisons avant), plus le calendrier connu de la semaine (matchs, domicile, dos-a-dos, defense adverse a ce jour).
Entrainement : instantanes du lundi des saisons 2012-2025 (toutes anterieures a 2026-27) ; le modele est mis en cache.
FP = 3 B + 2 A + 0,5 PPP + 0,5 SHP + 0,2 tirs + 0,2 mises en echec + 0,4 tirs bloques (meme formule que sk.pkl).
Usage : d11.py AAAA-MM-JJ (un lundi) [--retro]  ->  lab/journal_modeles/d11_<lundi>.csv
OMP_NUM_THREADS=1 conseille (un seul calcul a arbres a la fois)."""
import os, sys, json, pickle, datetime as dt
os.environ.setdefault('OMP_NUM_THREADS', '1')
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
L = '/home/claude/lab/'; J = L + 'journal_modeles/'
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
ST = ['g', 'a', 'ppp', 'shp', 'sog', 'hit', 'blk']
SC = dict(g=3, a=2, ppp=.5, shp=.5, sog=.2, hit=.2, blk=.4)
TRAIN = list(range(2012, 2026)); VERSION = 'd-1.1'

def load():
    sk = pd.read_pickle(L + 'sk.pkl')[['gameId', 'date', 'season', 'pid', 'name', 'team', 'opp', 'home', 'grp', 'toi', 'pptoi', 'fp'] + ST]
    ext = J + 'sk_ext.pkl'
    if os.path.exists(ext):
        e = pd.read_pickle(ext); e = e[~e.gameId.isin(sk.gameId)]
        e['pptoi'] = np.nan                                  # temps en AN absent des boxscores : manquant, jamais 0
        full = sk.drop_duplicates('pid', keep='last').set_index('pid').name
        e['name'] = e.pid.map(full).fillna(e.name)           # noms complets de sk.pkl quand le joueur y est
        sk = pd.concat([sk, e[sk.columns]], ignore_index=True)
    sk['date'] = pd.to_datetime(sk.date); sk['pptoi'] = sk.pptoi.astype(float)
    gl = pd.read_pickle(L + 'gl.pkl')[['gameId', 'date', 'season', 'team', 'opp', 'goalsAgainst']]
    if os.path.exists(J + 'gl_ext.pkl'):
        e = pd.read_pickle(J + 'gl_ext.pkl'); gl = pd.concat([gl, e[~e.gameId.isin(gl.gameId)][gl.columns]], ignore_index=True)
    tg = gl.groupby(['gameId', 'date', 'season', 'team', 'opp'], as_index=False).goalsAgainst.sum(); tg['date'] = pd.to_datetime(tg.date)
    return sk, tg

def season_of(d):
    d = pd.Timestamp(d); return d.year if d.month >= 8 else d.year - 1

def sched_week(monday, S_hist=None):
    """matchs de saison reguliere du lundi au dimanche : schedule.pkl pour le passe, api-web (maj_donnees) sinon."""
    m = pd.Timestamp(monday); e = m + pd.Timedelta(days=6)
    S = pd.read_pickle(L + 'schedule.pkl') if S_hist is None else S_hist
    S = S[(S.gameType == 2)].copy(); S['d'] = pd.to_datetime(S.date)
    w = S[(S.d >= m) & (S.d <= e)][['gameId', 'd', 'home', 'away']]
    if season_of(m) == 2026 and (len(w) == 0 or e > S.d.max()):
        import maj_donnees as MD
        A = MD.schedule(m.date().isoformat(), e.date().isoformat()); A['d'] = pd.to_datetime(A.date); w = A[['gameId', 'd', 'home', 'away']]
    rows = [dict(gameId=r.gameId, d=r.d, team=r.home, opp=r.away, home=1) for r in w.itertuples()] + \
           [dict(gameId=r.gameId, d=r.d, team=r.away, opp=r.home, home=0) for r in w.itertuples()]
    W = pd.DataFrame(rows)
    if len(W):
        W = W.sort_values(['team', 'd']); W['b2b'] = (W.groupby('team').d.diff().dt.days == 1).astype(int)
    return W

def agg(x, pre):
    g = x.groupby('pid'); o = pd.DataFrame({pre + 'gp': g.size(), pre + 'fp': g.fp.mean(), pre + 'toi': g.toi.mean() / 60, pre + 'pptoi': g.pptoi.mean() / 60})
    for c in ST: o[pre + c] = g[c].mean()
    return o

def features(sk, tg, monday, W=None, universe='played'):
    """une ligne par patineur pour le lundi donne ; tout vient de matchs < lundi, sauf le calendrier de la semaine."""
    m = pd.Timestamp(monday); s = season_of(m); before = sk[sk.date < m]
    cur = before[before.season == s]; ly = before[before.season == s - 1]; l2 = before[before.season.isin([s - 2, s - 3])]
    F = agg(cur, 'c_').join(agg(cur.sort_values('date').groupby('pid').tail(10), 'r_'), how='outer')
    F = F.join(agg(ly, 'y_'), how='outer').join(agg(l2, 'z_')[['z_gp', 'z_fp', 'z_toi']], how='left')
    last = before.sort_values('date').groupby('pid').tail(1).set_index('pid')
    F = F.join(last[['team', 'grp', 'name', 'date']].rename(columns={'date': 'last'}), how='left')
    F['days_since'] = (m - F['last']).dt.days
    F['D'] = (F.grp == 'D').astype(int)
    for c in ['c_gp', 'r_gp', 'y_gp', 'z_gp']: F[c] = F[c].fillna(0)      # nombre de matchs : 0 = vraiment aucun match
    # defense adverse a ce jour (buts accordes par match, saison en cours ; avant 10 matchs, melange avec la saison precedente)
    t0 = tg[(tg.date < m) & (tg.season == s)].groupby('team').agg(ga=('goalsAgainst', 'mean'), n=('goalsAgainst', 'size'))
    t1 = tg[tg.season == s - 1].groupby('team').goalsAgainst.mean()
    lg = tg[tg.season == s - 1].goalsAgainst.mean()
    W = sched_week(m) if W is None else W
    if len(W):
        W = W.copy(); n = W.opp.map(t0.n).fillna(0); W['oga'] = ((W.opp.map(t0.ga).fillna(lg) * n + W.opp.map(t1).fillna(lg) * 10) / (n + 10)) / lg
        WT = W.groupby('team').agg(w_n=('gameId', 'size'), w_home=('home', 'mean'), w_b2b=('b2b', 'sum'), w_oga=('oga', 'mean'))
        F = F.join(WT, on='team')
    else:
        for c in ['w_n', 'w_home', 'w_b2b', 'w_oga']: F[c] = np.nan
    F['wk'] = (m - pd.Timestamp(f'{s}-10-01')).days / 7.0
    if universe == 'played':
        F = F[(F.c_gp > 0) | (F.y_gp >= 10)]
    F['monday'] = m; F['season'] = s
    return F.reset_index()

XC = ['c_gp', 'c_fp', 'c_toi', 'c_pptoi'] + ['c_' + c for c in ST] + ['r_gp', 'r_fp', 'r_toi', 'r_pptoi'] + \
     ['y_gp', 'y_fp', 'y_toi', 'y_pptoi'] + ['y_' + c for c in ST] + ['z_gp', 'z_fp', 'z_toi', 'days_since', 'D', 'w_n', 'w_home', 'w_b2b', 'w_oga', 'wk']

def target(sk, monday):
    m = pd.Timestamp(monday); w = sk[(sk.date >= m) & (sk.date < m + pd.Timedelta(days=7))]
    return w.groupby('pid').agg(y=('fp', 'mean'), n_wk=('fp', 'size'), y_sum=('fp', 'sum'))

def mondays(sk, s):
    d = sk[sk.season == s].date; a, b = d.min(), d.max()
    m0 = a + pd.Timedelta(days=(7 - a.weekday()) % 7)
    return [x for x in pd.date_range(m0, b, freq='7D')]

def training_set(sk, tg):
    f = J + 'd11_train.pkl'
    if os.path.exists(f): return pd.read_pickle(f)
    S = pd.read_pickle(L + 'schedule.pkl'); out = []
    for s in TRAIN:
        for m in mondays(sk, s):
            W = sched_week(m, S); F = features(sk, tg, m, W)
            T = target(sk, m); F = F.join(T, on='pid', how='inner'); out.append(F)
        print('saison', s, 'lignes', sum(len(x) for x in out), flush=True)
    D = pd.concat(out, ignore_index=True); D.to_pickle(f); return D

def model(sk, tg):
    f = J + 'd11_model.pkl'
    if os.path.exists(f): return pickle.load(open(f, 'rb'))
    D = training_set(sk, tg)
    m = HistGradientBoostingRegressor(max_iter=400, learning_rate=0.05, max_leaf_nodes=31, min_samples_leaf=200, l2_regularization=1.0, random_state=0)
    m.fit(D[XC], D.y, sample_weight=D.n_wk)
    pickle.dump(m, open(f, 'wb')); return m

def project(monday, sk=None, tg=None):
    """projection d-1.1 du lundi : toutes les donnees < lundi ; le modele n'a vu que les saisons 2012-2025."""
    m = pd.Timestamp(monday); assert m.weekday() == 0, 'la date doit etre un lundi'
    if sk is None: sk, tg = load()
    sk = sk[sk.date < m]; tg = tg[tg.date < m]          # garde-fou : rien du lundi ou apres
    M = model(sk, tg)                                   # appris sur 2012-2025 seulement (TRAIN)
    F = features(sk, tg, m); F = F[F.days_since <= 30]   # joueurs actifs : un match dans les 30 derniers jours
    F['fp_d11'] = M.predict(F[XC]).round(3)
    F['w_n'] = F.w_n.fillna(0).astype(int); F['fp_sem'] = (F.fp_d11 * F.w_n).round(2)
    return F[['pid', 'name', 'team', 'grp', 'w_n', 'fp_d11', 'fp_sem', 'c_gp', 'c_fp']].sort_values('fp_sem', ascending=False)

if __name__ == '__main__':
    d = sys.argv[1]; P = project(d)
    P.to_csv(f'{J}d11_{d}.csv', index=False); print(len(P), 'patineurs ->', f'{J}d11_{d}.csv'); print(P.head(10).to_string(index=False))
