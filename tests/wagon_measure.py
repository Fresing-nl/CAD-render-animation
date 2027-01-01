"""What the drawn goods wagons really measure, and where their writing lies (task 0905c2; the real numbers: ``tasks/0905/REF-looks.md``).

    ~/venv/bin/python tests/wagon_measure.py [sort …]            sizes beside the real ones, writing that is off the metal"""
from __future__ import annotations

import os
import sys

sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]
import numpy as np  # noqa: E402
import train_measure as T  # noqa: E402

SORTS = ("open", "open_large", "hopper", "hopper_ballast", "hopper_grain", "us_hopper", "tank", "tank_gas", "us_tank", "silo", "coils", "flat_stakes", "timber", "flat_six", "sliding_four", "sliding_two", "box_two", "box_short", "box_four")
MINE = ("open", "hopper", "tank", "silo", "coils", "flat", "closed")
INK = ("LETTERS", "WAGON NUMBER", "WAGON NAME")
# a sort: length over buffers, bogie (or axle) middles, and one or two numbers of its own: (what, the parts' name, x y or z, "top" / "low" / "long", the real one in mm, from, how far ours may be off)
REAL = {
    "open": (14040, 9000, ("Floor above the rail", "WOOD FLOOR", 2, "top", 1235, "S", 5),),
    "hopper": (12540, 7500, ("Height", "TUB RIM", 2, "top", 4000, "S", 40),),
    "hopper_grain": (14800, 9800, ("Height", "ROOF HATCH", 2, "top", 4295, "S", 120),),
    "tank": (17000, 11460, ("Barrel across", "TANK SHELL", 1, "long", 2900, "P", 10),),
    "tank_gas": (18000, 12000, ("Barrel across", "TANK SHELL", 1, "long", 3110, "S", 10),),
    "silo": (16240, 11200, ("Barrel across", "TANK SHELL", 1, "long", 2800, "P", 10),),
    "coils": (12040, 7000, ("Frame between the buffer plates, length", "SOLE BAR", 0, "long", 10800, "S", 20), ("Middle of the frame above the rail", "SOLE BAR", 2, "low", 490, "P", 60)),
    "flat_stakes": (22350, 17000, ("Floor above the rail", "PLANK", 2, "top", 1250, "S", 20), ("Loading length", "PLANK", 0, "long", 21000, "S", 200)),
    "flat_six": (16400, 9150, ("Loading length", "PLANK", 0, "long", 15000, "S", 200),),
    "sliding_four": (23900, 18700, ("Width", "SLIDING WALL", 1, "long", 2900, "S", 40),),
    "sliding_two": (15500, 9000, ("Width", "SLIDING WALL", 1, "long", 2900, "S", 40),),
    "box_two": (14020, 8000, ("Door, width", "WAGON DOOR", 0, "long", 2500, "O", 150),),
}


def sizes(sort) -> list:
    """[(what, the real one, ours, off, from, good)] in millimetres."""
    lay, ps = T.loco(f"rail_{sort}")
    long, apart, *own = REAL[sort]
    ax = sorted({round(float(q.x), 3) for q in lay.axle_list()})
    half = len(ax) // 2
    buffers = T.box(ps, "BUFFER HEAD")
    rows = [("Length over buffers", long, buffers[1][0] - buffers[0][0], "S", 5), ("Bogie middles apart" if half > 1 else "Axles apart", apart, np.mean(ax[half:]) - np.mean(ax[:half]), "S", 2)]
    for what, name, i, how, real, src, most in own:
        lo, hi = T.box([(p, m) for p, m in ps if p.module.role == "body"], name, whole=True)
        rows.append((what, real, {"top": hi[i], "low": lo[i], "long": hi[i] - lo[i]}[how], src, most))
    return [(w, real, round(float(ours) * 1000), round(float(ours) * 1000) - real, src, abs(round(float(ours) * 1000) - real) <= most) for w, real, ours, src, most in rows]


def ink_off(sort, most=.006, **choices) -> list:
    """The owner's mark, the number and all small text of a wagon that do not lie on its metal: what stands before or behind them where one looks at the side square on. (He saw a mark that stood
    upright on a leaning flap, 28 Dec 2026.)"""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import modular, train_frame as F
    sp = V.new(F.module("start", sort).kind, design=f"rail_{sort}")
    sp = V.change(sp, **choices) if choices else sp
    sp = sp[0] if isinstance(sp, tuple) else sp
    p = next(q for q in F.FRAME.layout(sp).pieces() if q.module.role == "body")
    m = modular.model_of(p, "close", False, F.BUDGET)
    solid = [q for q in m.parts if q.name not in INK]
    off = np.cumsum([0] + [len(q.V) for q in solid[:-1]])
    tree = BVHTree.FromPolygons(np.concatenate([q.V for q in solid]).tolist(), np.concatenate([q.T + o for q, o in zip(solid, off)]).tolist())

    def skin(x, z, s):
        hit = tree.ray_cast(Vector((float(x), 3.0 * s, float(z))), Vector((0, -s, 0)))[0]
        return None if hit is None else hit.y * s
    bad = []
    for s, x, z, w, h, y in m.logo:
        got = [skin(x + a * w / 2, z + b * h / 2, s) for a in (-.9, -.45, 0, .45, .9) for b in (-.9, -.45, 0, .45, .9)]
        if None in got:
            bad.append(("mark", s, "reaches past the metal"))
        elif y is None:                                                            # it is laid on the skin where it is shown (``vehicles._logo_mesh``: up to 120 mm from its middle)
            if max(abs(q - np.median(got)) for q in got) > .12 or np.std(got) > .06:
                bad.append(("mark", s, "the skin bends too much under it"))
        elif min(y - q for q in got) < -.0005 or max(y - q for q in got) > most:
            bad.append(("mark", s, round((y - max(got)) * 1000, 1), round((y - min(got)) * 1000, 1)))
    strips = [q for q in m.parts if q.name in INK]
    for q in strips:
        c = q.V.mean(0)
        s = float(np.sign(c[1]))
        got = [(v[1] * s, skin(v[0], v[2], s)) for v in c + (q.V[::max(1, len(q.V) // 8)] - c) * [.97, 1, .97]]
        d = [a - b if b is not None else 9 for a, b in got]
        if min(d) < -.0003 or max(d) > most:
            bad.append((q.name, c.round(2).tolist(), round(min(d) * 1000, 1), round(max(d) * 1000, 1)))
    if sorted(q[0] for q in m.logo) != [-1, 1] or any(len([q for q in strips if q.name == n]) != 2 for n in INK[1:]):
        bad.append(("a side without mark, number or name",))
    return bad


if __name__ == "__main__":
    import bpy  # noqa: F401
    for sort in sys.argv[1:] or SORTS:
        for r in sizes(sort) if sort in REAL else ():
            print(f"{sort:15s}{r[0]:38s}{r[1]:7,d}{r[2]:8,d}{r[3]:+6d}  {r[4]}{'' if r[5] else '  !!'}")
        print(sort, "writing off the metal:", ink_off(sort) or "none")
