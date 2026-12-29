#!/usr/bin/env bash
# Tests de la capture hebdomadaire (données du labo dans /home/claude/lab ; aucune requête réseau).
# Préparation (une fois, ou après un nouvel export) :
#   OMP_NUM_THREADS=1 python3 ../outils/export_d11.py 2026-12-28 --test   # D11Model.gs, D11Tables.gs + vecteurs de test
#   python3 ../outils/build_fixtures.py 2026-12-28                         # sources simulées de l'app
set -e; cd "$(dirname "$0")"
node test_d11.js "${1:-2026-12-28}"; node test_capture.js "${1:-2026-12-28}"
