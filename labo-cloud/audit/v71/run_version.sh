#!/bin/bash
# run_version.sh <python> <tag> <saisons...> : relance chaine/v71ps.py tel quel dans un LAB temporaire (liens vers les vraies entrées)
PY=$1; TAG=$2; shift 2
D=/home/claude/lab/audit_v71_$TAG; mkdir -p $D
for f in sk.pkl careers.json pre_players.csv; do ln -sf /home/claude/lab/$f $D/$f; done
cd /tmp && LAB=$D nice -n 15 $PY /home/claude/labo-cloud-wt/labo-cloud/chaine/v71ps.py "$@" 2>&1 | grep -v -i warn
