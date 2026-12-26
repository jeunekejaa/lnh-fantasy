"""Reconstruction seconde par seconde à partir des présences : temps par situation et temps partagé entre coéquipiers."""
import json, numpy as np, pandas as pd
GOALIES = set(pd.read_pickle('/home/claude/lab/gl.pkl').gid.unique())
def sec(t):
    m, s = t.split(':'); return int(m) * 60 + int(s)
def game(path):
    d = [x for x in json.load(open(path)) if x[5] == 517 and x[2] <= 4 and x[3] and x[4]]
    if not d: return None
    teams = sorted({x[1] for x in d}); L = max((x[2] - 1) * 1200 + sec(x[4]) for x in d) + 1
    pl = {t: sorted({x[0] for x in d if x[1] == t}) for t in teams}
    M = {t: np.zeros((L, len(pl[t])), bool) for t in teams}; ix = {t: {p: i for i, p in enumerate(pl[t])} for t in teams}
    for p, t, per, a, b, _ in d:
        a = (per - 1) * 1200 + sec(a); b = (per - 1) * 1200 + sec(b)
        if b > a: M[t][a:b, ix[t][p]] = True
    sk_on = {t: M[t][:, [i for p, i in ix[t].items() if p not in GOALIES]].sum(1) for t in teams}
    g_on = {t: M[t][:, [i for p, i in ix[t].items() if p in GOALIES]].sum(1) for t in teams}
    out = {}
    for t in teams:
        o = [u for u in teams if u != t][0]
        ev = (sk_on[t] == 5) & (sk_on[o] == 5) & (g_on[t] == 1) & (g_on[o] == 1)
        pp = (sk_on[t] > sk_on[o]) & (g_on[t] == 1) & (g_on[o] == 1) & (sk_on[o] >= 3)
        A = M[t].astype(np.int32)
        out[t] = dict(players=pl[t], toi=A.sum(0), ev=A[ev].sum(0), pp=A[pp].sum(0),
                      share_ev=A[ev].T @ A[ev], share_pp=A[pp].T @ A[pp], pp_team=int(pp.sum()), ev_team=int(ev.sum()))
    return out
