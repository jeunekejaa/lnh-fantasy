"""Exporte d-1.1 (journal_modeles/d11.py) pour Apps Script -> portage/capture/code/D11Model.gs et D11Tables.gs.
- D11Model.gs  : arbres HistGradientBoosting (lab/journal_modeles/d11_model.pkl), seuils exacts (repr Python = aller-retour exact en double).
                 Par arbre : [variable, seuil, gauche, droite, valeur, feuille (1/0), manquant a gauche (1/0)] ; prediction = 0 + base + somme des feuilles,
                 dans l'ordre des arbres (meme ordre que sklearn _raw_predict). NaN : cote « manquant » ; sinon x <= seuil -> gauche.
- D11Tables.gs : constantes de la saison (fixes toute la saison) calculees avec le code de d11.py lui-meme :
                 y_* (saison precedente) et z_* (deux saisons avant) par patineur, defense adverse de la saison precedente (t1) et moyenne de ligue (lg).
Usage : OMP_NUM_THREADS=1 python3 export_d11.py [LUNDI_DE_LA_SAISON=2026-12-28] [--test]
  --test : ecrit aussi lab/journal_modeles/capture_test/d11_vecteurs_<lundi>.json (variables + prediction brute Python) pour test_d11.js.
A relancer : quand d11_model.pkl est reappris (nouveaux arbres) ; au debut de chaque saison (nouvelles tables y_/z_/t1)."""
import os, sys, json
os.environ.setdefault('OMP_NUM_THREADS', '1')
sys.path.insert(0, '/home/claude/labo-cloud-wt/labo-cloud/journal_modeles')
import numpy as np, pandas as pd
import d11
HERE = os.path.dirname(os.path.abspath(__file__)); CODE = os.path.join(HERE, '..', 'code')
args = [a for a in sys.argv[1:] if not a.startswith('--')]
MON = pd.Timestamp(args[0] if args else '2026-12-28'); TEST = '--test' in sys.argv
S = d11.season_of(MON)

def num(x):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else float(x)

sk, tg = d11.load(); skb = sk[sk.date < MON]; tgb = tg[tg.date < MON]
M = d11.model(skb, tgb)
# ---- arbres
trees = []
for it in M._predictors:
    n = it[0].nodes
    assert not n['is_categorical'].any()
    trees.append([[int(x) for x in n['feature_idx']], [float(x) for x in n['num_threshold']], [int(x) for x in n['left']], [int(x) for x in n['right']],
                  [float(x) for x in n['value']], [int(x) for x in n['is_leaf']], [int(x) for x in n['missing_go_to_left']]])
base = float(M._baseline_prediction.ravel()[0])
MOD = dict(version='d-1.1', note='d-1.1 RECONSTRUIT le 28 dec. 2026 : HistGradientBoosting appris sur les lundis 2012-2025 (d11.py)',
           f=d11.XC, b=base, n_iter=int(M.n_iter_), t=trees)
js = json.dumps(MOD, separators=(',', ':'))
open(os.path.join(CODE, 'D11Model.gs'), 'w').write(
    '// d-1.1 : arbres exportes du labo (portage/capture/outils/export_d11.py). Ne pas modifier a la main.\n'
    '// Variables dans l\'ordre de D11_MODEL.f ; arbre = [variable, seuil, gauche, droite, valeur, feuille, manquant a gauche].\n'
    'const D11_MODEL = ' + js + ';\n')
print('D11Model.gs :', len(trees), 'arbres,', len(js) // 1024, 'Ko')
# ---- tables de saison (memes calculs que d11.features : ly = saison s-1, l2 = s-2 et s-3)
ly = skb[skb.season == S - 1]; l2 = skb[skb.season.isin([S - 2, S - 3])]
Y = d11.agg(ly, 'y_'); Z = d11.agg(l2, 'z_')[['z_gp', 'z_fp', 'z_toi']]
YC = ['y_gp', 'y_fp', 'y_toi', 'y_pptoi'] + ['y_' + c for c in d11.ST]; ZC = ['z_gp', 'z_fp', 'z_toi']
P = Y[YC].join(Z, how='outer')
prev = {str(int(pid)): [num(r[c]) for c in YC + ZC] for pid, r in P.iterrows()}
t1 = tg[tg.season == S - 1].groupby('team').goalsAgainst.mean(); lg = float(tg[tg.season == S - 1].goalsAgainst.mean())
TAB = dict(season=S, debut=f'{S}-10-01', cols=YC + ZC, prev=prev, t1={k: float(v) for k, v in t1.items()}, lg=lg)
js2 = json.dumps(TAB, separators=(',', ':'))
open(os.path.join(CODE, 'D11Tables.gs'), 'w').write(
    f'// d-1.1 : constantes de la saison {S}-{S + 1 - 2000} (portage/capture/outils/export_d11.py). Ne pas modifier a la main.\n'
    '// prev : id LNH -> [y_gp, y_fp, y_toi, y_pptoi, y_g, y_a, y_ppp, y_shp, y_sog, y_hit, y_blk, z_gp, z_fp, z_toi] (null = manquant).\n'
    '// t1 : buts accordes par match de chaque equipe la saison precedente (gardiens) ; lg : moyenne de la ligue.\n'
    'const D11_TABLES = ' + js2 + ';\n')
print('D11Tables.gs :', len(prev), 'patineurs,', len(js2) // 1024, 'Ko ; lg', lg)
if TEST:
    F = d11.features(skb, tgb, MON); F = F[F.days_since <= 30]
    X = F[d11.XC].astype(float).values; raw = M.predict(F[d11.XC])
    out = dict(lundi=MON.date().isoformat(), f=d11.XC, pid=[int(x) for x in F.pid], X=[[num(v) for v in row] for row in X], py=[float(v) for v in raw])
    f = f'/home/claude/lab/journal_modeles/capture_test/d11_vecteurs_{MON.date().isoformat()}.json'
    json.dump(out, open(f, 'w')); print('vecteurs de test :', len(raw), '->', f)
