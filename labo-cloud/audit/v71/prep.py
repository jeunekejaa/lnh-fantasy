"""Prépare l'état de v71ps.py (tout jusqu'à la boucle), sans rien écrire. Usage : exec(open('prep.py').read())"""
import os, sys
src = open('/home/claude/labo-cloud-wt/labo-cloud/chaine/v71ps.py').read()
src = src.split('for s in TEST:')[0]
sys.argv = [sys.argv[0]]
exec(src)
