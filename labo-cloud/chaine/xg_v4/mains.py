"""Main des tireurs (G/D) pour feat.hands() du xG V4 -> lab/xg_v4/mains.json {pid: 'L'|'R'}.
Source : api.nhle.com/stats/rest/en/skater/bios (champ shootsCatches), saisons 2010-2026. Reprenable, poli (1 requete a la fois, reessais)."""
import json, time, subprocess, urllib.parse, sys
from paths import OUT
B = 'https://api.nhle.com/stats/rest/en'; SORT = urllib.parse.quote('[{"property":"playerId","direction":"ASC"}]'); F = OUT / 'mains.json'; FS = OUT / 'mains_saisons_faites.json'
out = json.loads(F.read_text()) if F.exists() else {}; done = set(json.loads(FS.read_text())) if FS.exists() else set()
def get(u):
    for i in range(6):
        try: return json.loads(subprocess.run(['curl', '-sS', '--max-time', '60', u], capture_output=True, text=True).stdout)
        except Exception: time.sleep(2 + 3 * i)
    raise RuntimeError(u)
ys = list(map(int, sys.argv[1:])) or list(range(2010, 2027))
for y in ys:
    if y in done and y != 2026: continue
    e = urllib.parse.quote(f'gameTypeId=2 and seasonId<={y}{y+1} and seasonId>={y}{y+1}'); st = 0   # forme acceptee par l'API (dec. 2026)
    while True:
        d = get(f'{B}/skater/bios?isAggregate=false&isGame=false&sort={SORT}&start={st}&limit=100&cayenneExp={e}')
        if 'data' not in d: raise RuntimeError(f'reponse inattendue {y} : {str(d)[:200]}')
        for x in d.get('data', []):
            if x.get('shootsCatches') in ('L', 'R'): out[str(x['playerId'])] = x['shootsCatches']
        st += 100
        if st >= d.get('total', 0): break
        time.sleep(.3)
    done.add(y); F.write_text(json.dumps(out)); FS.write_text(json.dumps(sorted(done))); print(y, 'mains connues', len(out), flush=True)
