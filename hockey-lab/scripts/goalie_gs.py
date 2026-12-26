"""Gardiens : mélange par MATCHS JOUÉS (app actuelle : n = gp, FP par apparition, part = gp / matchs d'équipe)
contre par DÉPARTS (n = départs, FP par départ, part = départs / matchs d'équipe, + FP moyens des apparitions en relève).
Cible : FP par match d'équipe sur le reste de la saison. Point de coupe : 20 et 40 matchs d'équipe. Base commune = moyenne de la ligue
des saisons antérieures (seule différence entre les deux : le traitement des relèves). Saisons 2016 à 2025."""
import numpy as np, pandas as pd
g = pd.read_pickle('/home/claude/lab/gl.pkl'); g = g[g.season.between(2012, 2025)].copy()
g['fp'] = 3 * g.wins - g.goalsAgainst + .2 * g.saves + 3 * g.shutouts + g.otLosses
g['d'] = pd.to_datetime(g.gameDate)
tg = g.groupby(['season', 'team', 'gameId']).d.first().reset_index().sort_values('d')
tg['k'] = tg.groupby(['season', 'team']).cumcount() + 1
g = g.merge(tg[['season', 'team', 'gameId', 'k']], on=['season', 'team', 'gameId'])
K = 80
out = []
for s in range(2016, 2026):
    pre = g[g.season < s]; st = pre[pre.gamesStarted == 1]; mu_start = st.fp.mean(); mu_app = pre.fp.mean()
    relief_fp = pre[pre.gamesStarted == 0].fp.mean()
    S = g[g.season == s]; ntm = S.groupby('team').k.max()
    for cut in (20, 40):
        for (gid, team), G in S.groupby(['gid', 'team']):
            a, b = G[G.k <= cut], G[G.k > cut]; rest = ntm[team] - cut
            if len(a) < 3 or rest < 20: continue
            y = b.fp.sum() / rest
            # A : comme l'app (apparitions)
            gp = len(a); fpa = a.fp.mean(); A = (K * mu_app + gp * fpa) / (K + gp) * gp / cut
            # B : départs + relèves
            gs = int(a.gamesStarted.sum()); rl = gp - gs
            fps = a[a.gamesStarted == 1].fp.mean() if gs else mu_start
            Bv = ((K * mu_start + gs * fps) / (K + gs)) * gs / cut + relief_fp * rl / cut
            out.append(dict(season=s, cut=cut, y=y, A=A, B=Bv, w=rest, relief=rl))
R = pd.DataFrame(out)
for cut in (20, 40):
    x = R[R.cut == cut]
    ea, eb = (np.abs(x.A - x.y) * x.w).groupby(x.season).sum() / x.w.groupby(x.season).sum(), (np.abs(x.B - x.y) * x.w).groupby(x.season).sum() / x.w.groupby(x.season).sum()
    print(f'{cut} matchs : n={len(x)} · erreur apparitions {ea.mean():.4f} · départs {eb.mean():.4f} FP par match d\'équipe · saisons gagnées par « départs » {(eb < ea).sum()}/{len(ea)}')
    y = x[x.relief > 0]; print(f'   gardiens avec au moins une relève (n={len(y)}) : apparitions {np.abs(y.A - y.y).mean():.4f} · départs {np.abs(y.B - y.y).mean():.4f}')
