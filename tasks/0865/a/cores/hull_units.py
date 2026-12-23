"""hull_read + from_model: a barge box and a V-hull with known numbers by hand; the same turned about z, moved, in mm, open-topped,
upside-down faces, as two touching halves; two hulls."""
from _here import say
import inspect, math
import numpy as np
from fresing_render.core import hull_read as H, vessel_kinds as vk
say(inspect.signature(vk.from_model), "|", inspect.signature(H.Hull.__init__))
def box(x0, x1, y0, y1, z0, z1):
    v = np.array([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], float)
    f = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]
    return v, np.array(f)
def join(*q):
    v, f, n = [], [], 0
    for a, b in q: v.append(a); f.append(b + n); n += len(a)
    return np.vstack(v), np.vstack(f)
def show(tag, v, f, T=2.0):
    try:
        w = H.Hull(v, f).at_draught(T); say(f"{tag}: weight {w.weight:.0f} t, lwl {w.length:.2f} bwl {w.beam:.2f}, KB {w.kb:.3f}, BM {w.bm:.3f}, hulls {w.hulls}, below {w.below:.2f}")
    except Exception as e: say(tag, "!!", type(e).__name__, e)
v, f = box(-40, 40, -10, 10, 5, 11)
say("by hand: 80 x 20 x 2 m x 1.025 = 3280 t, KB 1, BM 400/24 = 16.667")
show("box", v, f); show("faces turned", v, f[:, ::-1]); show("halves", *join(box(-40, 0, -10, 10, 5, 11), box(0, 40, -10, 10, 5, 11)))
show("overlapping", *join(box(-40, 5, -10, 10, 5, 11), box(-5, 40, -10, 10, 5, 11))); show("no lid", v, f[[i for i in range(12) if not (v[f[i]][:, 2] == 11).all()]])
show("two hulls 4 m wide", *join(box(-40, 40, -10, -6, 5, 11), box(-40, 40, 6, 10, 5, 11), box(-40, 40, -10, 10, 9, 11)))
say("two hulls by hand: 80x8x2x1.025 = 1312 t")
c, s = math.cos(.5), math.sin(.5); show("turned 28.6 deg", v @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]]), f)
show("mm", v * 1000, f, 2000.0)
for q in ("KINDS",):
    for tag, (a, b) in {"box": (v, f), "along y": (v[:, [1, 0, 2]] * [1, -1, 1], f), "mm": (v * 1000, f)}.items():
        try:
            r = vk.from_model(a, b); say(tag, r.kind.name, r.kind.length, r.kind.beam, round(r.kind.weight), "problems", vk.problems(r.kind))
        except Exception as e: say(tag, "from_model !!", type(e).__name__, e)
