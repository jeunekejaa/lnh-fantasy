#!/usr/bin/env bash
# Cartes de joueurs : refait TOUT en une commande (une fois par mois).  bash cartes_lot.sh
# 1) dates de naissance / numéro / photo (API LNH, <= 4 req/s, reprend là où il s'est arrêté ; --force pour tout reprendre)
# 2) données de toutes les cartes (calculs de fiches_v1/fiche.py + volet fantasy) -> cartes_2026-27.json
# 3) test : la carte rendue pour Hutson a les mêmes chiffres que la fiche de référence
# Pré-requis : la chaîne du labo est à jour (hl/donnees_xg/*_2026-27.csv, cases, valeur globale, volet_2026-27.csv).
set -euo pipefail
ICI="$(cd "$(dirname "$0")" && pwd)"; SORTIE=/home/claude/lab/cartes/cartes_2026-27.json
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
cd /tmp
echo "== 1/3 naissances"; python3 -I "$ICI/cartes_naissances.py" ${FORCE:+--force}
echo "== 2/3 donnees";    nice -n 15 python3 "$ICI/cartes_donnees.py" --out "$SORTIE"
echo "== 3/3 test";       node "$ICI/../portage/cartes/test_cartes.js" "$SORTIE" "$ICI/fiche_lane_hutson.html" | tail -3
cp "$SORTIE" "$ICI/cartes_2026-27.json"
python3 -c "import json,sys;d=json.load(open(sys.argv[1]));print('joueurs',len(d['joueurs']),'| sans carte',len(d['rates']),'| octets',__import__('os').path.getsize(sys.argv[1]))" "$SORTIE"
echo "A deposer dans le depot de l'app : cartes/cartes_2026-27.json (puis menu 🏒 LNH Live > Importer les cartes)"
