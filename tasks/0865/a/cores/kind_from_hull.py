"""A box jack-up 134 x 40 x 9 m, four 4 x 4 m legs; the legs' ends 3 m or 30 m under her bottom -> from_model -> save -> load.
By hand at 4 m draught: 134 x 40 x 4 x 1.025 = 21 976 t + legs 4 x 16 m2 x reach x 1.025. And a plain pontoon with a skeg."""
from _here import say
import contextlib, io, tempfile
import numpy as np
from fresing_render.core import vessel_kinds as vk
def box(x0, x1, y0, y1, z0, z1):
    v = np.array([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], float)
    return v, np.array([(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)])
def join(*q):
    v, f, n = [], [], 0
    for a, b in q: v.append(a); f.append(b + n); n += len(a)
    return np.vstack(v), np.vstack(f)
def go(tag, m, **kw):
    g = vk.from_model(*m, **kw); k = g.kind; say(f"{tag} {({q: w for q, w in kw.items() if q != 'key'})}: waterline z {g.z:.2f}, L {k.lwl:.1f}, draught {k.draught:.2f}, below {k.below:.1f}, weight {k.weight:.0f} t, fullness {k.block:.4f}; problems() {vk.problems(k)}")
    h, notes = vk.load(vk.save(tempfile.mkdtemp(), k)); say(f"    saved and loaded: below {h.below:.1f}, weight {h.weight:.0f}, fullness {h.block:.3f}; notes {notes}; problems() {vk.problems(h)}")
for reach in (0.0, 3.0, 30.0):
    m = join(box(-67, 67, -20, 20, 0, 9), *[box(x, x + 4, y, y + 4, -reach, 40) for x in (-55, 51) for y in (-18, 14)])
    go(f"jack-up, legs {reach:.0f} m under her", m, key="JACKUP")
    go(f"jack-up, legs {reach:.0f} m under her", m, key="JACKUP", z=4.0)
for top in (12.0, 20.0, 30.0, 40.0, 60.0):              # the same ship, only her legs' tops differ: at_draught halves its way to a draught
    m = join(box(-67, 67, -20, 20, 0, 9), *[box(x, x + 4, y, y + 4, -30.0, top) for x in (-55, 51) for y in (-18, 14)])
    g = vk.from_model(*m, key="JACKUP"); say(f"legs 30 m under her, their tops at {top:.0f} m, no weight typed: waterline z {g.z:.2f} (her bottom is 0), weight {g.kind.weight:.0f} t, draught {g.kind.draught:.2f}, below {g.kind.below:.1f}, problems() {vk.problems(g.kind)}, notes {len(g.notes)}")
go("pontoon 60 x 16 with a skeg", join(box(-30, 30, -8, 8, 0, 4), box(-29, -24, -.3, .3, -1.2, 1)), z=2.0, key="BARGE")
