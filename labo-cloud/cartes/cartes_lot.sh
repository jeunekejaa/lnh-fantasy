#!/usr/bin/env bash
# Cartes de joueurs : refait TOUT en une commande (une fois par mois).  bash cartes_lot.sh
# 1) dates de naissance / numéro / photo (API LNH, <= 4 req/s, reprend là où il s'est arrêté ; --force pour tout reprendre)
# 1b) note défense « talent hors système » (defense_3ans/hors_systeme_2026.py -> note_hors_systeme_2026-27.csv ; lit defense_3ans/preds_mix.parquet,
#     à refaire avec defense_3ans/base_calc.py + evalue.py quand defense_v2.json change : le script s'arrête si les deux ne collent plus)
# 2) données de toutes les cartes (calculs de fiches_v1/fiche.py + volet fantasy) -> cartes_2026-27.json
# 3) test : la carte rendue pour Hutson a les mêmes chiffres que la fiche de référence
# Pré-requis : la chaîne du labo est à jour (hl/donnees_xg/*_2026-27.csv, cases, valeur globale, volet_2026-27.csv).
set -euo pipefail
ICI="$(cd "$(dirname "$0")" && pwd)"; SORTIE=/home/claude/lab/cartes/cartes_2026-27.json
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
cd /tmp
echo "== 1/3 naissances"; python3 -I "$ICI/cartes_naissances.py" ${FORCE:+--force}
echo "== 1b/3 hors systeme"; (cd "$ICI/defense_3ans" && nice -n 15 python3 hors_systeme_2026.py | sed -n 1,3p)
echo "== 2/3 donnees";    nice -n 15 python3 "$ICI/cartes_donnees.py" --out "$SORTIE"
echo "== 3/3 test";       node "$ICI/../portage/cartes/test_cartes.js" "$SORTIE" "$ICI/fiche_lane_hutson.html" | tail -3
cp "$SORTIE" "$ICI/cartes_2026-27.json"
python3 -c "import json,sys;d=json.load(open(sys.argv[1]));print('joueurs',len(d['joueurs']),'| sans carte',len(d['rates']),'| octets',__import__('os').path.getsize(sys.argv[1]))" "$SORTIE"
echo "A deposer dans le depot de l'app : cartes/cartes_2026-27.json (puis menu 🏒 LNH Live > Importer les cartes)"
# ---- Cartes d'EQUIPES (32) : memes donnees du labo, aucun nouveau calcul de modele ----
# 4) entrees manquantes de cartes.py (matchs_*.parquet + classement LNH a la date des donnees ; reprise, FORCE=1 pour refaire)
# 5) les 32 cartes HTML de reference (hl/cartes_equipes_html, copie de fiches_v1/cartes.py : les originaux ne sont pas touches)
# 6) donnees -> equipes_2026-27.json, puis test : chiffres du JSON rendu = HTML pour les 32 equipes + serveur (Cartes.gs)
EQH=/home/claude/hl/cartes_equipes_html; EQS=/home/claude/lab/cartes/equipes_2026-27.json; mkdir -p "$EQH"
echo "== 4/6 equipes : entrees"; python3 "$ICI/equipes_prep.py"
echo "== 5/6 equipes : 32 cartes HTML"; cp /home/claude/hl/fiches_v1/cartes.py /home/claude/hl/fiches_v1/paths.py "$EQH/"
ABRS=$(python3 -c "import json;print(' '.join(sorted(t['teamAbbrev'] for t in json.load(open('/home/claude/hl/donnees/nhl_stats/team_summary_2026.json')))))")
(cd "$EQH" && nice -n 15 python3 cartes.py E $ABRS | grep -c '^ecrit' | sed 's/^/cartes HTML ecrites : /')
echo "== 6/6 equipes : donnees + test"; nice -n 15 python3 "$ICI/equipes_donnees.py" --out "$EQS"
node "$ICI/../portage/cartes_equipes/test_equipes.js" "$EQS" "$EQH" | tail -4
cp "$EQS" "$ICI/equipes_2026-27.json"
echo "A deposer aussi : cartes/equipes_2026-27.json (importe avec les joueurs)"
