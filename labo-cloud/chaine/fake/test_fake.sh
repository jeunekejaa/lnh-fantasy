#!/usr/bin/env bash
# Test de bout en bout de la chaine (etapes 11-18) sur des donnees FACTICES, sans toucher a /home/claude/lab.
set -euo pipefail; HERE="$(cd "$(dirname "$0")/.." && pwd)"; export LAB=/tmp/fakelab_test
rm -rf "$LAB"; mkdir -p "$LAB"; python3 "$HERE/fake/make_fake.py"
bash "$HERE/run_all.sh" 11 18
echo "TEST FACTICE OK : $LAB/chaine_resultats/"
