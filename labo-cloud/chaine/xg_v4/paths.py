"""Chemins du xG V4 (= xg_v2.2 du labo Claude Code), adaptes au labo cloud. Le depot (ROOT) est en LECTURE SEULE."""
import os
from pathlib import Path
ROOT = Path(os.environ.get('HOCKEY_LAB', '/home/claude/lnh-fantasy/hockey-lab'))      # scripts/shifts_html.py (lecture)
LAB = Path(os.environ.get('LAB', '/home/claude/lab'))
OUT = LAB / 'xg_v4'; OUT.mkdir(parents=True, exist_ok=True)
THREADS = int(os.environ.get('XG_THREADS', '2'))
