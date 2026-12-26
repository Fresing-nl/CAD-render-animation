"""The looks of what lies outside the workshop's buildings (task 0630b): the aprons at the doors and the yards' slabs.

``core/workshop_looks.YARD`` names them (concrete, asphalt); they are no choice for a room's floor. One recipe,
``yard``, on the slab's UVs (metres on its own plane):

* **concrete** – brushed slabs with sawn joints every ``joint`` metres, each slab its own shade, a mottle and stains;
* **asphalt** – dark, a fine grain, big patches a little lighter where it is worn, no joints; its grain fades out with
  the distance (``far_fade``) so a yard seen from far does not sparkle.

One owner per file (0585 rules): ``RECIPES`` = {recipe id: f(t, look, colour, numbers, age) -> shader socket}.
"""

from __future__ import annotations

from .maker_looks import far_fade, lin


def r_yard(t, lk, c, p, age):
    u, v, uv = t.uv()
    base = lin(c)
    big = t.noise(uv, 0.12, 2.0, 0.6)                           # slow changes over metres
    joint = p.get("joint", 0.0)
    if joint:                                                    # concrete
        col = t.scale_col(base, t.rng(big, 0.3, 0.7, 0.9, 1.06))
        slab = t.white(t.m("ADD", t.m("FLOOR", t.m("DIVIDE", u, joint)),
                           t.m("MULTIPLY", t.m("FLOOR", t.m("DIVIDE", v, joint)), 57.0)))
        col = t.scale_col(col, t.rng(slab, 0.0, 1.0, 0.94, 1.05))
        spot = t.rng(t.noise(uv, 0.55, 3.0, 0.62), 0.56, 0.74)    # water marks and stains
        col = t.mix(t.m("MULTIPLY", spot, 0.32 * (0.3 + age)), col, t.scale_col(base, 0.6))
        d = t.m("MINIMUM", t.m("PINGPONG", u, joint / 2.0), t.m("PINGPONG", v, joint / 2.0))
        cut = t.rng(d, 0.004, 0.012, 1.0, 0.0)
        near = t.m("SUBTRACT", 1.0, far_fade(t, 0.05))
        cut = t.m("MULTIPLY", cut, t.rng(near, 0.0, 1.0, 0.35, 1.0))
        col = t.mix(cut, col, t.scale_col(base, 0.28))
        return t.bsdf(col, t.rng(big, 0.3, 0.7, 0.78, 0.92))
    grain = t.noise(uv, 90.0, 1.0, 0.6)
    near = t.m("SUBTRACT", 1.0, far_fade(t, 0.03))
    worn = t.rng(t.noise(uv, 0.35, 3.0, 0.6), 0.42, 0.72)
    col = t.scale_col(base, t.rng(big, 0.3, 0.7, 0.86, 1.1))
    col = t.mix(t.m("MULTIPLY", worn, 0.35 * (0.4 + age)), col, t.scale_col(base, 1.75))
    k = t.m("MULTIPLY", near, 0.45)
    col = t.scale_col(col, t.m("ADD", 1.0, t.m("MULTIPLY", t.m("SUBTRACT", grain, 0.5), t.m("MULTIPLY", k, 3.0))))
    bump = t.bump(t.m("MULTIPLY", grain, near), strength=0.35, distance=0.003)
    return t.bsdf(col, t.rng(worn, 0.0, 1.0, 0.72, 0.86), 0.0, bump)


RECIPES = {"yard": r_yard}
