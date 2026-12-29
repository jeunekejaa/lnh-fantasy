"""Dates de naissance (et numero, photo) via api-web LNH /player/<id>/landing, pour tous les pids des cartes.
Politesse : <= 4 requetes/s, 4 reprises avec attente. Reprend la ou il s'est arrete (cache par joueur).
Sorties : /home/claude/lab/cartes/landing/<pid>.json (champs utiles seulement) et hl/donnees/bios3/<pid>.json {"b": date} (jamais ecrase).
Donnee manquante = pas de fichier bios3 (jamais une date inventee)."""
import json, time, sys, pathlib, requests, pandas as pd
HL = pathlib.Path('/home/claude/hl'); C = pathlib.Path('/home/claude/lab/cartes/landing'); B = HL / 'donnees/bios3'; C.mkdir(parents=True, exist_ok=True); B.mkdir(parents=True, exist_ok=True)
V = pd.read_csv('/home/claude/labo-cloud-wt/labo-cloud/cartes/volet_2026-27.csv', encoding='utf-8-sig')
P = pd.read_csv(HL / 'donnees_xg/projection_2026-27.csv', encoding='utf-8-sig')
K = pd.read_csv(HL / 'donnees_xg/cases_2026-27.csv', encoding='utf-8-sig')
PIDS = sorted(set(V.pid) | set(P.pid) | set(K.pid)); force = '--force' in sys.argv
CH = ('birthDate', 'sweaterNumber', 'headshot', 'isActive', 'currentTeamAbbrev', 'position')
s = requests.Session(); s.headers['User-Agent'] = 'labo-cartes/1.0'; rate, last, ok, ko = .26, 0, 0, []
for pid in PIDS:
    f = C / f'{pid}.json'
    if f.exists() and not force: d = json.loads(f.read_text())
    else:
        d = None
        for k in range(5):
            time.sleep(max(0, last + rate - time.time())); last = time.time()
            try:
                r = s.get(f'https://api-web.nhle.com/v1/player/{pid}/landing', timeout=20)
                if r.status_code == 404: d = {'_absent': 404}; break
                r.raise_for_status(); w = r.json(); d = {k2: w.get(k2) for k2 in CH}; break
            except Exception as e: print(pid, 'essai', k + 1, e, flush=True); time.sleep(2 * 2 ** k)
        if d is None: ko.append(pid); continue
        f.write_text(json.dumps(d))
    b = B / f'{pid}.json'
    if d.get('birthDate') and not b.exists(): b.write_text(json.dumps({'b': d['birthDate']}))
    ok += 1
print('pids', len(PIDS), 'ok', ok, 'echecs reseau', ko, 'sans date', [p for p in PIDS if not (B / f'{p}.json').exists()])
