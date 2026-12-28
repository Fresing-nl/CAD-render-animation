"""What a harbour tug pulls (task 0889b): a container, the tug itself with its wheels, the bend at its fifth wheel."""
from __future__ import annotations

from ..trailer_parts import Semi
from ..trailer_walls import container
from . import _head                                                                            # noqa: F401 – it brings the tug
from ._carrier import shape
from ._marks import lettering
from ._steel import Bench

BASE, FIFTH, R, W = 3.05, 1.22, .50, .30
JOINT = 2.80                                    # the fifth wheel behind the front axle
FT = {20: 6.058, 40: 12.192}


def box(v, d):
    """A container, its zero under its middle, the doors to the rear. ``mat`` = its paint."""
    L = FT[d.ft]
    s = Semi(L / 2, v.near)
    container(s, 0.0, L, 0.0, d.high)
    b = Bench(v)
    for p in s.m.parts:
        p.mat = d.mat if p.mat == "body" else p.mat
        p.zone = 0
        b.add(p)
    b.boxes = [((L, 2.438, d.high), (0, 0, d.high / 2))]
    for s_ in (1, -1):
        lettering(b, "889206", (s_ * -(L / 2 - 1.3), s_ * 1.226, d.high - .42), (0, s_, 0), .16)
    return b.done()


shape("load_container", "Container", box)


def tug(c, got):
    """Puts the tug: two wheels in front, twin wheels behind; what it pulls goes into "rear"."""
    c.put("tug", "head", (0, 0, 0), r=R, base=BASE, joint=JOINT, fifth=FIFTH, look=got["look"], text="7")
    for s, q in ((1, "l"), (-1, "r")):
        c.wheel(f"wheel_f{q}", 0.0, s * 1.02, R, W, driven=False)
        c.wheel(f"wheel_m{q}", -BASE, s * 1.08, R, W)
        c.wheel(f"wheel_m{q}2", -BASE, s * .74, R, W)
    c.bends = (-JOINT, got["bend"])
    c.turns("rear", (-JOINT, 0, FIFTH), "z", got["bend"], -40.0, 40.0)
