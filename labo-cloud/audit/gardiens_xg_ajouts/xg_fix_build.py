"""Audit correction des 127 matchs : (1) reconstruit les tirs de ces matchs SANS la correction (play-by-play d'origine),
(2) diagnostic de fuite : la situation des presences utilise la fenetre ]t-2, t+3] ; compare a une fenetre passee seulement ]t-5, t], buts vs non-buts.
Ecrit dans /home/claude/lab_audit_gx/xg_v4/ (copie ; la chaine n'est pas touchee)."""
import os, sys, json, gzip, numpy as np, pandas as pd
sys.path.insert(0, '/home/claude/labo-cloud-wt/labo-cloud/chaine/xg_v4')
import build, sitlib
from concurrent.futures import ProcessPoolExecutor
L = '/home/claude/lab/'; A = '/home/claude/lab_audit_gx/xg_v4/'
G = json.load(open(L + 'xg_v4/situation_corrigee.json'))
def f_of(g): return f'{L}nhl_raw/{g // 1000000}/{g}.json.gz'
def unfixed(g):
    build.WHOLE = set(); return build.parse(build.Path(f_of(g)) if hasattr(build, 'Path') else __import__('pathlib').Path(f_of(g)))
def past_code(H, A_, cnt, T, t, w=6):
    lo = max(1, t - w + 1); hi = min(T, t)
    if hi < lo: return None
    f = lambda k: int(np.median(cnt[k][lo:hi + 1]))
    ag = min(f((A_, 1)), 1); hg = min(f((H, 1)), 1); ak = min(max(f((A_, 0)), 3), 6); hk = min(max(f((H, 0)), 3), 6)
    if ag == 1 and ak == 6: ak = 5
    if hg == 1 and hk == 6: hk = 5
    return f'{ag}{ak}{hk}{hg}'
def diag(g):
    d = json.load(gzip.open(f_of(g), 'rt')); fx, _ = sitlib.fix_codes(d, True); H, A_, cnt, T = sitlib.arrays(d); out = []
    for e in d['pbp']['plays']:
        if e['typeDescKey'] not in ('shot-on-goal', 'missed-shot', 'goal') or e.get('periodDescriptor', {}).get('periodType') == 'SO': continue
        t = (e['periodDescriptor']['number'] - 1) * 1200 + sitlib.sec(e['timeInPeriod'])
        out.append(dict(game=g, goal=int(e['typeDescKey'] == 'goal'), pbp=str(e.get('situationCode') or '').zfill(4), fix=fx.get(e['eventId']), past=past_code(H, A_, cnt, T, t)))
    return out
if __name__ == '__main__':
    with ProcessPoolExecutor(2) as ex: R = list(ex.map(unfixed, G)); D = pd.DataFrame([r for x in ex.map(diag, G) for r in x])
    s = pd.DataFrame([x for r in R for x in r[0]]); s['shooter'] = pd.to_numeric(s.shooter).fillna(0).astype('int64'); s['goalie'] = pd.to_numeric(s.goalie).fillna(0).astype('int64')
    for y in sorted(s.season.unique()):
        cur = pd.read_parquet(L + f'xg_v4/tirs_{y}.parquet'); keep = cur[~cur.game.isin(G)]; new = s[s.season == y]
        new = new[[c for c in cur.columns if c in new.columns]]
        for c in cur.columns:
            if c in new and cur[c].dtype != new[c].dtype:
                try: new[c] = new[c].astype(cur[c].dtype)
                except Exception: pass
        out = pd.concat([keep, new], ignore_index=True).sort_values(['game', 't']).reset_index(drop=True); out.to_parquet(A + f'tirs_{y}.parquet')
        old = cur[cur.game.isin(G)]; print(y, 'matchs', new.game.nunique(), 'tirs avec/sans', len(old), len(new), '| sk_for/sk_ag changes :',
              int((old.sort_values(['game','t']).sk_for.values[:len(new)] != new.sort_values(['game','t']).sk_for.values[:len(old)]).sum()) if len(old) == len(new) else 'longueurs differentes', flush=True)
    D['chg'] = D.fix.notna() & (D.fix != D.pbp); D['fix_vs_past'] = D.fix.notna() & D.past.notna() & (D.fix != D.past)
    D.to_pickle(A + 'diag_fenetre.pkl')
    print(D.groupby('goal')[['chg', 'fix_vs_past']].mean().round(4).to_string(), '\n n', D.groupby('goal').size().to_dict())
    # quand fenetre symetrique et fenetre passee different : dans quel sens pour les buts ?
    x = D[D.fix_vs_past]; print('desaccords fix/passe (buts) :'); print(x[x.goal == 1][['pbp', 'fix', 'past']].value_counts().head(10).to_string())
