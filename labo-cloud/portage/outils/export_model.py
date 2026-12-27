"""Exporte les 2 LightGBM du xG V4 (lab/xg_v4/modele_0.txt, modele_1.txt) en JSON compact pour Apps Script -> code/XgV4Model.gs
Seuils exacts (repr Python = aller-retour exact en double) ; feuilles a 12 chiffres significatifs.
Par arbre : f (variable), t (seuil, ou liste des categories qui vont a gauche), d (bits LightGBM : 1 categoriel, 2 defaut a gauche, (d>>2)&3 type de manquant 0 aucun 1 zero 2 NaN),
l / r (enfant : >= 0 noeud, < 0 feuille ~l), v (feuilles). cut = dernier match vu par le modele (jamais note par l'app)."""
import sys, json, re
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/labo-cloud-wt/labo-cloud/portage/code/XgV4Model.gs'
CUT = 2026020300
def parse(fn):
    txt = open(fn).read(); head, _, rest = txt.partition('\nTree=0\n'); trees = []
    feats = re.search(r'^feature_names=(.*)$', head, re.M).group(1).split()
    cats = json.loads(re.search(r'pandas_categorical:(.*)$', txt, re.M).group(1))
    for blk in ('Tree=0\n' + rest).split('\nend of trees')[0].split('Tree=')[1:]:
        kv = dict(l.split('=', 1) for l in blk.strip().split('\n')[1:] if '=' in l)
        nl = int(kv['num_leaves'])
        if nl == 1: trees.append(dict(f=[], t=[], d=[], l=[], r=[], v=[float(kv['leaf_value'])])); continue
        sf = list(map(int, kv['split_feature'].split())); th = kv['threshold'].split(); dt = list(map(int, kv['decision_type'].split()))
        cb = list(map(int, kv.get('cat_boundaries', '').split())); ct = list(map(int, kv.get('cat_threshold', '').split()))
        T = []
        for i, d in enumerate(dt):
            if d & 1:
                idx = int(float(th[i])); words = ct[cb[idx]:cb[idx + 1]]
                T.append([w * 32 + b for w, x in enumerate(words) for b in range(32) if (x >> b) & 1])
            else: T.append(float(th[i]))
        trees.append(dict(f=sf, t=T, d=dt, l=list(map(int, kv['left_child'].split())), r=list(map(int, kv['right_child'].split())),
                          v=[float('%.10g' % float(x)) for x in kv['leaf_value'].split()]))
    return feats, cats, trees
F0, C0, T0 = parse('/home/claude/lab/xg_v4/modele_0.txt'); F1, C1, T1 = parse('/home/claude/lab/xg_v4/modele_1.txt')
assert F0 == F1 and C0 == C1
M = dict(version='xG V4 (= v2.2), modeles du 27 dec. 2026 (passe + 1re moitie de 2026-27)', cut=CUT, F=F0, cats=C0[0], m=[T0, T1])
js = json.dumps(M, separators=(',', ':'))
open(OUT, 'w').write('// xG V4 : 2 LightGBM exportes du labo (portage/outils/export_model.py). Ne pas modifier a la main.\n'
                     '// cut = dernier match vu a l\'entrainement : l\'app ne note JAMAIS un match <= cut (garde-fou).\n'
                     'const XGV4_MODEL = ' + js + ';\n')
print(len(T0), len(T1), 'arbres ;', len(js) // 1024, 'Ko')
