"""0630b: a building typed / moved onto or against another one, and moved away again: is it still what it was?"""
from common import *
def names(sc): return [(b.id, b.name, round(b.area, 1), tuple(round(v, 1) for v in b.middle), len(b.doors), len(b.rooms)) for b in MS.buildings(sc)]
def rooms(sc): return [(r.id, r.name, r.roof, r.eaves, round(r.level, 2)) for r in MW.get(sc).rooms]
for what, d in (("half onto the hall", -14.0), ("wholly inside the hall", -30.0), ("wall against wall (shared)", -9.0), ("its corner just touching the hall's wall", None)):
    sc = scene(); hills(sc); h = MS.add(sc, "hall", 0., 0.); s = MS.add(sc, "store", 30., 0.)
    MS.set_level(sc, h, 1.0)
    a, ra = names(sc), rooms(sc); print("---", what); print("  before", a)
    if d is None: d = -9.0; e = 14.0 - 4.0 + 0.0
    else: e = 0.0
    try: w = MS.move(sc, s, d, e); print("  moved:", names(sc), "| said:", w, MS.problems(sc)[:2]); print("  rooms", rooms(sc))
    except Exception as x: print("  refused:", type(x).__name__, x, "| unchanged:", names(sc) == a); continue
    back = [b for b in MS.buildings(sc) if any(r in b.rooms for r in [s])]
    if not back: print("  the store cannot be picked any more"); continue
    MS.move(sc, back[0].id, -d, -e); print("  moved back:", names(sc), "SAME" if names(sc) == a else "NOT THE SAME"); print("  rooms", "same" if rooms(sc) == ra else rooms(sc))
