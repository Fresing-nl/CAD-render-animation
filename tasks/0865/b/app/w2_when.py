"""0865b: the wrong sentences of w1 on three states of core/look_words.py: before 0835g, after 0835g, now (after 0852k).
argv: root of a checkout, name. Shows which of the invented parts get a look."""
import sys, importlib
sys.path.insert(0, sys.argv[1])
from fresing_render.core import look_words as L
N = ["BOOM", "MAIN FRAME", "PEDESTAL", "SIDE COVER", "BOOM COVER", "SKID", "BASE", "WINDOW", "ENGINE HATCH", "SLIDING DOOR", "HOOK"]
print("==", sys.argv[2])
for t in ("don't paint the boom, pedestal and hook red", "never paint the boom, the covers or the hook blue", "frame and window grey", "cover the boom in yellow",
          "cover the frame with blue paint", "paint the steel frame", "paint the steel frame, RAL 5010", "the frame is steel, paint it blue", "boom with a grey base coat",
          "hatch yellow", "skid yellow", "covers grey, hatch yellow", "boom but also pedestal yellow", "not only the boom but also the pedestal yellow"):
    g = L.plan(t, [L.Part(n, n, "") for n in N]); got = {}
    for ln in g.lines: got.setdefault((ln.material + " " + ln.colour).strip(), []).extend(ln.keys)
    print(f"{t!r:52}", got, "| said:", list(g.problems) + list(getattr(g, "notes", [])) + [ln.says for ln in g.lines if getattr(ln, "says", "")] or "NOTHING")
