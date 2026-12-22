"""0785: sentences a user types -> which parts are painted, and what is said. ~/venv/bin/python tasks/0829/c/review/words.py"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../.."))
from fresing_render.core import look_words as L
M = ["MAIN FRAME", "WINDOW FRAME", "BOOM", "BOOM COVER", "MOTOR", "MOTOR GUARD", "GEARBOX COVER", "WHEEL", "ADJUSTABLE FOOT",
     "COVER LEFT", "LADDER LEFT", "HYDRAULIC CYLINDER.BARREL", "HYDRAULIC CYLINDER.ROD", "PIN OF CYLINDER", "BASE", "HOSE", "HOSE REEL",
     "TABLE", "ISO 4017 M16 x 50", "LINEAR RAIL", "HANDRAIL"]
def go(t, rows=M):
    p = L.plan(t, [L.Part(n, n) for n in rows])
    print(f"\n> {t}")
    for l in p.lines: print("   ", l.subject, "|", L.look_label(l.material, l.colour), "|", ", ".join(l.names))
    for q in p.problems: print("    said:", q)
for t in sys.argv[1:] or ["window frames black", "boom cover red", "motor guard RAL 1023", "wheel nuts black", "cylinder pins black", "cover left yellow", "hose reel grey",
  "guards yellow, motors blue", "motors blue, guards yellow", "don't paint the covers red", "do n't", "never paint the covers red", "covers red instead of blue",
  "everything grey excluding the boom", "everything grey apart from the boom", "alles grijs uitgezonderd de boom", "alles grau bis auf boom", "alles blau ausgenommen boom",
  "everything grey, leave the boom", "leave the boom black", "covers unpainted", "tables yellow", "frame RAL 50100", "frame RAL 501", "frame RAL 5O10", "frame RAL5010", "frame RAL-5010", "frame RAL 9999 blue", "frame 5010",
  "all parts blue", "covers RAL 5010 boom", "frame, boom and covers RAL 5010", "frame blue. boom yellow", "frame blue / boom yellow", "frame: blue\nboom: yellow", "rails chrome", "frame blue, everything else white", "everything white, frame blue",
  "frame dark green", "frame zinc yellow", "frame rot", "Handlauf gelb", "leuningen geel", "covers glass black", "steel frame blue", "frame blue steel", "yellow parts black"]: go(t)
