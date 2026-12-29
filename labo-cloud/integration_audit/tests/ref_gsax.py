"""Référence : formule de gardiens_B/b3_formule.py (Gs puis pred), γ = −1, Kg = 10, wc = 3, avec la base et le k de l'app.
Entrée : liste de {base, k, n, fpg, past: [[X, n] × 3 saisons -1,-2,-3] , cur: [X, n]} ; sortie : FP/départ d'ombre."""
import sys, json, numpy as np
out = []
for c in json.load(sys.stdin):
    (x1, n1), (x2, n2), (x3, n3) = c['past']; xc, nc = c['cur']; Kg, wc, g = 10, 3, -1
    num = 6 * x1 + 3 * x2 + x3 + wc * xc; den = Kg + 6 * n1 + 3 * n2 + n3 + wc * nc
    Gs = num / den if den != 0 else 0.0
    b = c['base'] + g * Gs
    out.append((c['k'] * b + c['n'] * c['fpg']) / (c['k'] + c['n']))
print(json.dumps(out))
