"""Capture hebdomadaire du journal scelle pour d-1.1, m-1.0 et g-1.0 (lundi 10 h).
Usage : capture.py AAAA-MM-JJ --pj <fichier PJ Courant> [--maj] [--test] [--out DOSSIER]
  --pj   export de l'onglet « PJ Courant » fourni par Ulysse (ce script ne lit JAMAIS la feuille) :
         JSON de la cellule (objet {id LNH: {fpg: ...}}, cles « _ » ignorees), ou CSV avec une colonne d'id (« id LNH », « id », « pid »)
         et une colonne de FP/match (« fpg », « FP/match », « valeur »), p. ex. le CSV « app » du journal.
  --maj  met d'abord a jour les donnees jusqu'a la veille (maj_donnees.py, api-web, sans retelecharger).
  --test marque chaque ligne « test, non scelle » (rejeu apres coup).
Lignes (13 colonnes, comme les lignes « app » du journal) : id ligne, horodatage, type « hebdo », semaine (lundi), version, joueur, id LNH,
equipe, matchs prevus, valeur, valeur semaine, conseil (vide), note.
  d-1.1 : valeur = FP/match, valeur semaine = FP/match x matchs prevus.
  m-1.0 : 50 % app + 50 % d-1.1 (joueurs presents dans les deux ; app absente -> pas de ligne, jamais 0).
  g-1.0 : valeur = % de partir au 1er match de l'equipe dans la semaine ; valeur semaine = departs attendus sur la semaine.
Sorties : <out>/<lundi>_hebdo_modeles.csv, .json et .csv.sha256."""
import os, sys, json, csv, hashlib, argparse, datetime as dt, subprocess
os.environ.setdefault('OMP_NUM_THREADS', '1')
import pandas as pd, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
COLS = ['id ligne', 'horodatage', 'type', 'semaine', 'version', 'joueur', 'id LNH', 'équipe', 'matchs prévus', 'valeur', 'valeur semaine', 'conseil', 'note']

def read_pj(path):
    if path.lower().endswith('.json'):
        d = json.load(open(path, encoding='utf-8'))
        if isinstance(d, dict):
            return {int(k): float(v['fpg']) for k, v in d.items() if k[:1] != '_' and isinstance(v, dict) and v.get('fpg') is not None}
        if isinstance(d, list):                                         # lignes du journal (liste de listes)
            return {int(r[6]): float(r[9]) for r in d if len(r) > 9 and r[4] == 'app' and r[6] not in ('', None) and r[9] not in ('', None)}
    P = pd.read_csv(path)
    ic = next(c for c in P.columns if c.strip().lower() in ('id lnh', 'id', 'pid', 'playerid'))
    vc = next(c for c in P.columns if c.strip().lower() in ('fpg', 'fp/match', 'valeur', 'fp_match'))
    P = P[[ic, vc]].dropna(); return dict(zip(P[ic].astype(int), P[vc].astype(float)))

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('lundi'); ap.add_argument('--pj'); ap.add_argument('--maj', action='store_true')
    ap.add_argument('--test', action='store_true'); ap.add_argument('--out', default=os.path.join(HERE, 'captures'))
    a = ap.parse_args(); m = pd.Timestamp(a.lundi); assert m.weekday() == 0, 'la date doit etre un lundi'
    if a.maj:
        subprocess.run([sys.executable, os.path.join(HERE, 'maj_donnees.py'), (m - pd.Timedelta(days=1)).date().isoformat()], check=True)
    import d11, g10
    from zoneinfo import ZoneInfo; ts = dt.datetime.now(ZoneInfo('America/Toronto')).strftime('%Y-%m-%d %H:%M')
    W = m.date().isoformat(); tag = ' ; test, non scellé' if a.test else ''
    rows = []
    def add(ver, name, pid, team, n, v, vs, note=''):
        rows.append([f'{W}-H-{ver}-{sum(1 for r in rows if r[4] == ver) + 1:04d}', ts, 'hebdo', W, ver, name, pid, team, n, v, vs, '', note])
    # d-1.1
    P = d11.project(m); P = P[P.w_n > 0].sort_values(['fp_sem', 'fp_d11'], ascending=False)
    for r in P.itertuples(): add('d-1.1', r.name, int(r.pid), r.team, int(r.w_n), float(r.fp_d11), float(r.fp_sem), f'voir {W}-H-d-1.1-info' + tag)
    # m-1.0
    if a.pj:
        app = read_pj(a.pj); M = P[P.pid.isin(app)].copy(); M['app'] = M.pid.map(app)
        M['fp_m'] = (.5 * M.app + .5 * M.fp_d11).round(3); M['sem'] = (M.fp_m * M.w_n).round(2); M = M.sort_values('sem', ascending=False)
        for r in M.itertuples(): add('m-1.0', r.name, int(r.pid), r.team, int(r.w_n), float(r.fp_m), float(r.sem), f'voir {W}-H-m-1.0-info' + tag)
        n_app, n_m = len(app), len(M)
    # g-1.0
    G = g10.week_probs(m); G = G.sort_values(['p_first'], ascending=False)
    for r in G.itertuples(): add('g-1.0', r.name, int(r.gid), r.team, int(r.n_games), round(100 * r.p_first, 1), round(float(r.exp_starts), 2), f'voir {W}-H-g-1.0-info' + tag)
    # lignes d'information
    info = {'d-1.1': f"d-1.1 RECONSTRUIT le 28 déc. 2026 (définition r6_d2026 perdue) : arbres de gradient appris sur les lundis 2012-2025, données < {W} ; "
                     f"{len(P)} patineurs avec ≥ 1 match prévu et un match dans les 30 jours ; équipe = dernier match joué ; blessures non appliquées ; valeur = FP/match",
            'g-1.0': f"g-1.0 = startProb_ de l'assistant-1.0 (coefficients G10), historique = 30 derniers matchs avant {W} ; valeur = % de partir au 1er match de la semaine ; "
                     "valeur semaine = départs attendus (suites de partants énumérées) ; confirmations Daily Faceoff non utilisées"}
    if a.pj: info['m-1.0'] = f"m-1.0 = 50 % app (PJ Courant fourni : {os.path.basename(a.pj)}, {n_app} joueurs) + 50 % d-1.1 ; {n_m} joueurs présents dans les deux"
    else: info['m-1.0'] = 'm-1.0 absent : export PJ Courant non fourni'
    for ver, txt in info.items():
        rows.append([f'{W}-H-{ver}-info', ts, 'hebdo', W, ver, '', '', '', '', '', '', '' if (ver != 'm-1.0' or a.pj) else 'trou', txt + tag])
    os.makedirs(a.out, exist_ok=True); base = os.path.join(a.out, f'{W}_hebdo_modeles')
    with open(base + '.csv', 'w', newline='', encoding='utf-8') as f: w = csv.writer(f); w.writerow(COLS); w.writerows(rows)
    json.dump(rows, open(base + '.json', 'w', encoding='utf-8'), ensure_ascii=False)
    h = hashlib.sha256(open(base + '.csv', 'rb').read()).hexdigest(); open(base + '.csv.sha256', 'w').write(f'{h}  {os.path.basename(base)}.csv\n')
    c = pd.Series([r[4] for r in rows]).value_counts().to_dict(); print('lignes', len(rows), c, '->', base + '.csv', 'sha256', h[:12])

if __name__ == '__main__':
    main()
