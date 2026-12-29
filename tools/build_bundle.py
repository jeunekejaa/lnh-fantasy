#!/usr/bin/env python3
"""Construit bundle.json depuis src/ (format exact de l'Updater : {version, files:[{name,type,source}]}).
Usage : python3 tools/build_bundle.py [--version "AAAA-MM-JJ HH:MM:SS"] [--check]
 - sans --version : prend version.txt
 - @@VER@@ dans Interface.html est remplacé par la version (PAGE_VER)
 - --check : reconstruit en mémoire et compare octet par octet à bundle.json (aucune écriture)
Ordre des fichiers : ORDER puis tout autre fichier de src/ (ordre alphabétique)."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORDER = ['LNH_Live', 'App', 'Projection', 'Backtest', 'Updater', 'MlModel', 'Interface']

def build(version):
    src = os.path.join(ROOT, 'src')
    names = {}
    for fn in os.listdir(src):
        base, ext = os.path.splitext(fn)
        if ext == '.gs': names[base] = 'SERVER_JS'
        elif ext == '.html': names[base] = 'HTML'
    order = [n for n in ORDER if n in names] + sorted(n for n in names if n not in ORDER)
    files = []
    for n in order:
        ext = '.html' if names[n] == 'HTML' else '.gs'
        with open(os.path.join(src, n + ext), encoding='utf-8', newline='') as f:
            s = f.read()
        s = s.replace('@@VER@@', version)
        files.append({'name': n, 'type': names[n], 'source': s})
    return json.dumps({'version': version, 'files': files}, ensure_ascii=False)

def main():
    a = sys.argv[1:]
    if '--version' in a: ver = a[a.index('--version') + 1]
    else: ver = open(os.path.join(ROOT, 'version.txt'), encoding='utf-8').read().strip()
    out = build(ver)
    path = os.path.join(ROOT, 'bundle.json')
    if '--check' in a:
        cur = open(path, encoding='utf-8', newline='').read()
        print('IDENTIQUE' if cur == out else 'DIFFERENT (%d vs %d car.)' % (len(cur), len(out)))
        sys.exit(0 if cur == out else 1)
    with open(path, 'w', encoding='utf-8', newline='') as f: f.write(out)
    print('bundle.json : version %s, %d octets' % (ver, len(out.encode('utf-8'))))

if __name__ == '__main__': main()
