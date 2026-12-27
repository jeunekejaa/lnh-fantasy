"""Variante CAUSALE de la correction des 127 matchs : situation des presences sur ]t-5, t] (passe seulement) au lieu de ]t-2, t+3].
Ecrit /home/claude/lab_audit_gx/xg_v4_causal/tirs_<y>.parquet et compare la force officielle des buts (landing) : pbp / correction actuelle / causale."""
import os, sys, json, gzip, numpy as np, pandas as pd, pathlib
sys.path.insert(0, '/home/claude/labo-cloud-wt/labo-cloud/chaine/xg_v4')
import build, sitlib
from concurrent.futures import ProcessPoolExecutor
L = '/home/claude/lab/'; A = '/home/claude/lab_audit_gx/xg_v4_causal/'; os.makedirs(A, exist_ok=True)
G = json.load(open(L + 'xg_v4/situation_corrigee.json'))
_orig = sitlib.code_at
def code_past(H, A_, cnt, T, t, w=3):
    lo = max(1, t - 5); hi = min(T, t)
    if hi < lo: return None
    f = lambda k: int(np.median(cnt[k][lo:hi + 1]))
    ag = min(f((A_, 1)), 1); hg = min(f((H, 1)), 1); ak = min(max(f((A_, 0)), 3), 6); hk = min(max(f((H, 0)), 3), 6)
    if ag == 1 and ak == 6: ak = 5
    if hg == 1 and hk == 6: hk = 5
    return f'{ag}{ak}{hk}{hg}'
f_of = lambda g: f'{L}nhl_raw/{g // 1000000}/{g}.json.gz'
def causal(g):
    sitlib.code_at = code_past; build.WHOLE = set(G); return build.parse(pathlib.Path(f_of(g)))
def strength(c, home_scored):
    if not c or len(c) != 4 or not c.isdigit(): return None
    ag, ak, hk, hg = map(int, c); fo, fa = (hk - (hg == 0), ak - (ag == 0)) if home_scored else (ak - (ag == 0), hk - (hg == 0))
    return 'pp' if fo > fa else 'sh' if fo < fa else 'ev'
def conc(g):
    d = json.load(gzip.open(f_of(g), 'rt')); y = g // 1000000
    try: ld = json.load(gzip.open(f'{L}nhl_landing/{y}/{g}.json.gz'))
    except Exception: return []
    off = {q.get('eventId'): q.get('strength') for per in ld['scoring'] if per['periodDescriptor'].get('periodType') != 'SO' for q in per['goals']}
    sitlib.code_at = _orig; fs, _ = sitlib.fix_codes(d, True); sitlib.code_at = code_past; fc, _ = sitlib.fix_codes(d, True); sitlib.code_at = _orig
    H = d['pbp']['homeTeam']['id']; out = []
    for e in d['pbp']['plays']:
        if e['typeDescKey'] != 'goal' or e['eventId'] not in off or e.get('periodDescriptor', {}).get('periodType') == 'SO': continue
        hs = (e.get('details') or {}).get('eventOwnerTeamId') == H; o = off[e['eventId']]
        out.append(dict(game=g, off=o, pbp=strength(str(e.get('situationCode') or '').zfill(4), hs) == o, sym=strength(fs.get(e['eventId']), hs) == o, causal=strength(fc.get(e['eventId']), hs) == o))
    return out
if __name__ == '__main__':
    with ProcessPoolExecutor(2) as ex: R = list(ex.map(causal, G)); C = pd.DataFrame([r for x in ex.map(conc, G) for r in x])
    s = pd.DataFrame([x for r in R for x in r[0]]); s['shooter'] = pd.to_numeric(s.shooter).fillna(0).astype('int64'); s['goalie'] = pd.to_numeric(s.goalie).fillna(0).astype('int64')
    for y in sorted(s.season.unique()):
        cur = pd.read_parquet(L + f'xg_v4/tirs_{y}.parquet'); new = s[s.season == y][list(cur.columns)]
        for c in cur.columns:
            try: new[c] = new[c].astype(cur[c].dtype)
            except Exception: pass
        pd.concat([cur[~cur.game.isin(G)], new], ignore_index=True).sort_values(['game', 't']).reset_index(drop=True).to_parquet(A + f'tirs_{y}.parquet'); print(y, len(new), 'tirs remplaces', flush=True)
    print('Buts des 127 matchs, force officielle retrouvee :', len(C)); print(C[['pbp', 'sym', 'causal']].mean().round(4).to_string())
    C.to_csv(A + 'concordance_buts.csv', index=False)
