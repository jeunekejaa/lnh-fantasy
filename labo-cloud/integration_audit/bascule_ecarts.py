"""Écarts Xavier → Strange par patineur (bascule du 29 déc. 2026). Entrées : projections_2026-27.csv du labo (xavier_fp_match = Xavier du labo,
formule app + corrections Xavier), strange_ref.json (Strange du labo au match 2026020600 = ce que l'app calcule, écart ≤ 1e-15), alignement ESPN équipe 1 (JSON en argument)."""
import json, csv, sys, unicodedata
LC = '/home/claude/labo-cloud-wt/labo-cloud/'
P = list(csv.DictReader(open(LC + 'execution/sorties/projections_2026-27.csv', encoding='utf-8-sig')))
REF = json.load(open('/home/claude/lab/portage/strange_ref.json'))
norm = lambda s: ''.join(c for c in unicodedata.normalize('NFD', s.lower()) if unicodedata.category(c) != 'Mn').replace('.', '').replace('-', ' ').strip()
d = json.load(open(sys.argv[1])); t = [x for x in d['teams'] if x['id'] == 1][0]
mine = {norm(e['playerPoolEntry']['player']['fullName']) for e in t['roster']['entries'] if e['playerPoolEntry']['player'].get('defaultPositionId') != 5}
rows = []
for r in P:
    s = REF[r['pid']]['strange']; x = float(r['xavier_fp_match'])
    rows.append(dict(pid=r['pid'], nom=r['nom'], equipe_lnh=r['equipe'], poste=r['poste'], matchs_joues=r['matchs_joues'], xavier_fp_match=round(x, 3), strange_fp_match=round(s, 3),
                     ecart=round(s - x, 3), actif=r['actif'], blesse_longue_duree=r['blesse_longue_duree'], espn_statut=r['espn_statut'], equipe_ulysse='oui' if norm(r['nom']) in mine else '', liste=''))
ok = [r for r in rows if r['actif'] == 'oui' and r['blesse_longue_duree'] != 'oui']
for r in sorted(ok, key=lambda r: -r['ecart'])[:10]: r['liste'] = 'hausse'
for r in sorted(ok, key=lambda r: r['ecart'])[:10]: r['liste'] = 'baisse'
rows.sort(key=lambda r: (r['liste'] == '', r['liste'], -abs(r['ecart'])))
out = LC + 'integration_audit/bascule_ecarts.csv'
with open(out, 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
fmt = lambda r: f"{r['nom']} ({r['equipe_lnh']}, {r['poste']}) {r['xavier_fp_match']:.2f} → {r['strange_fp_match']:.2f} ({r['ecart']:+.2f})"
for L in ('hausse', 'baisse'): print(L.upper() + ' : ' + ' ; '.join(fmt(r) for r in sorted([r for r in rows if r['liste'] == L], key=lambda r: -abs(r['ecart']))))
print('ULYSSE : ' + ' ; '.join(fmt(r) for r in sorted([r for r in rows if r['equipe_ulysse']], key=lambda r: -r['ecart'])))
print(len(rows), 'patineurs ;', len(ok), 'actifs non blessés longue durée ; écart moyen', round(sum(r['ecart'] for r in rows) / len(rows), 3), '; |écart| moyen', round(sum(abs(r['ecart']) for r in rows) / len(rows), 3), '; Ulysse', sum(1 for r in rows if r['equipe_ulysse']), '/', len(mine))
