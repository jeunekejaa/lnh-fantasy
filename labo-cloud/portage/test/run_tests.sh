#!/usr/bin/env bash
# Tous les tests Node du portage (données du labo dans /home/claude/lab ; tables de test au match 540 dans /tmp/t540).
# Préparation (une fois) : python3 ../outils/ref_xg_all.py (depuis chaine/xg_v4) ; export_strange.py [2026020540] ; export_g6.py [2026020540] ;
#   node ../outils/build_tables.js ; node ../outils/build_tables.js 2026020540 /tmp/t540 ; rapports HTML d'un match dans /tmp/html
set -e; cd "$(dirname "$0")"; rm -f resultat_g6.txt
node test_xg.js; node test_pg.js; node test_strange.js; node test_g6.js; node test_g6.js 2026020540
[ -f /tmp/html/py.json ] && node test_html.js /tmp/html 2026020600 /tmp/html/py.json
node test_j3.js; node test_tick.js
