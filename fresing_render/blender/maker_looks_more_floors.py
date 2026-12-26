"""Workshop looks, family "more floors" (task 0820b): industrial tiles and end-grain wood blocks – small pieces in running
bond, worn where the workshop's own traffic goes (the wear map of task 0621e, ``floor_looks.map_nodes``: the same lanes,
dust and stains the concrete shows). The worn, stained and patched concrete are the ``floor`` recipe's with other numbers.

One owner per file (0585 rules).
"""

from __future__ import annotations

from . import floor_looks as FL
from .maker_looks import far_fade, lin
from .maker_looks_floors import DARKER, DIRT, WEAR, _curve, _NT

OIL = (0.035, 0.030, 0.026)


def _pieces(t, p):
    """The bond: (0 on a piece … 1 in a joint, the piece's own number, near 1 … 0 far)."""
    u, v, _ = t.uv()
    w, h, j = p["tile"], p["row"], p["joint"]
    row = t.m("FLOOR", t.m("DIVIDE", v, h))
    x = t.m("ADD", u, t.m("MULTIPLY", t.m("PINGPONG", row, 1.0), w / 2))
    d = t.m("MINIMUM", t.m("PINGPONG", x, w / 2), t.m("PINGPONG", v, h / 2))
    joint = t.rng(d, j / 2, j / 2 + 0.0015, 1.0, 0.0)
    r = t.n("ShaderNodeTexWhiteNoise", _noise_dimensions="2D",
            Vector=t.vec(t.m("FLOOR", t.m("DIVIDE", x, w)), row)).outputs["Value"]
    return joint, r, t.m("SUBTRACT", 1.0, far_fade(t, h))


def _traffic(t):
    _u, _v, uv = t.uv()
    return FL.map_nodes(_NT(t), uv, FL.WEAR_IMAGE)


def _dirty(t, col, rough, m, n, wear, dirt):
    """Stains where the map says, dust along the walls, grime in the lanes."""
    stain = t.m("MULTIPLY", t.rng(t.m("MULTIPLY_ADD", m["spill"], 0.35, n), 0.78, 0.90), 0.55 * min(dirt, 1.2))
    col = t.mix(stain, col, OIL)
    dust = t.m("MULTIPLY", t.rng(t.m("MULTIPLY_ADD", n, 0.5, m["dust"]), 0.5, 1.1), 0.45)
    col = t.mix(dust, col, (0.30, 0.28, 0.25))
    return col, t.m("ADD", rough, t.m("MULTIPLY", dust, 0.4))


def r_floor_tiles(t, lk, c, p, age):
    """Hard-fired tiles: each a shade of its own, dark joints, a dull shine that is polished in the lanes."""
    wear, dirt = _curve(WEAR, age), _curve(DIRT, age)
    base = tuple(DARKER * x for x in lin(c))
    joint, r, near = _pieces(t, p)
    m = _traffic(t)
    n = t.noise(t.obj(), 0.9, 4.0, 0.62)
    col = t.scale_col(base, t.m("ADD", 1.0, t.m("MULTIPLY", t.rng(r, 0.0, 1.0, -0.22, 0.18), t.m("MAXIMUM", near, 0.2))))
    col = t.scale_col(col, t.rng(n, 0.3, 0.7, 0.82, 1.06))
    lane = t.m("MULTIPLY", t.rng(t.m("MULTIPLY_ADD", n, 0.5, m["traffic"]), 0.45, 1.05), min(1.0, 0.55 * wear))
    col = t.mix(lane, col, t.scale_col(base, 0.45))
    amount = t.m("ADD", t.m("MULTIPLY", joint, near), t.m("MULTIPLY", t.m("SUBTRACT", 1.0, near), 0.10))
    col = t.mix(t.m("MULTIPLY", amount, 0.8), col, (0.055, 0.050, 0.046))
    rough = t.m("SUBTRACT", t.rng(n, 0.3, 0.7, 0.42, 0.62), t.m("MULTIPLY", lane, 0.12))
    rough = t.m("ADD", rough, t.m("MULTIPLY", amount, 0.3))
    col, rough = _dirty(t, col, rough, m, n, wear, dirt)
    h = t.m("MULTIPLY", joint, -0.002)
    return t.bsdf(col, rough, 0.0, t.bump(h, strength=near))


def r_wood_blocks(t, lk, c, p, age):
    """End-grain blocks: their rings near by, every block its own brown from oil and wear, some sunk a little, the lanes
    dark and smooth."""
    wear, dirt = _curve(WEAR, age), _curve(DIRT, age)
    u, v, uv = t.uv()
    base = tuple(DARKER * x for x in lin(c))
    joint, r, near = _pieces(t, p)
    m = _traffic(t)
    n = t.noise(t.obj(), 0.9, 4.0, 0.62)
    col = t.scale_col(base, t.m("ADD", 1.0, t.m("MULTIPLY", t.rng(r, 0.0, 1.0, -0.42, 0.34), t.m("MAXIMUM", near, 0.25))))
    # the rings: arcs round a middle that lies beside each block
    cx = t.m("SUBTRACT", t.m("PINGPONG", u, 0.35), t.m("MULTIPLY", r, 0.25))
    cy = t.m("ADD", t.m("PINGPONG", v, 0.27), t.m("MULTIPLY", r, 0.12))
    ring = t.m("SQRT", t.m("ADD", t.m("MULTIPLY", cx, cx), t.m("MULTIPLY", cy, cy)))
    ring = t.m("SINE", t.m("MULTIPLY", ring, 1400.0))
    fine = t.m("SUBTRACT", 1.0, far_fade(t, 0.006))
    col = t.scale_col(col, t.m("ADD", 1.0, t.m("MULTIPLY", t.m("MULTIPLY", ring, 0.12), fine)))
    col = t.scale_col(col, t.rng(n, 0.3, 0.7, 0.75, 1.1))
    lane = t.m("MULTIPLY", t.rng(t.m("MULTIPLY_ADD", n, 0.5, m["traffic"]), 0.45, 1.05), min(1.0, 0.6 * wear))
    col = t.mix(lane, col, t.scale_col(base, 0.32))
    amount = t.m("ADD", t.m("MULTIPLY", joint, near), t.m("MULTIPLY", t.m("SUBTRACT", 1.0, near), 0.08))
    col = t.mix(t.m("MULTIPLY", amount, 0.85), col, (0.020, 0.016, 0.013))
    rough = t.m("SUBTRACT", t.rng(n, 0.3, 0.7, 0.55, 0.75), t.m("MULTIPLY", lane, 0.2))
    col, rough = _dirty(t, col, rough, m, n, wear, dirt)
    h = t.m("SUBTRACT", t.m("MULTIPLY", r, 0.0012), t.m("MULTIPLY", joint, 0.002))
    return t.bsdf(col, rough, 0.0, t.bump(h, strength=near))


RECIPES = {"floor_tiles": r_floor_tiles, "wood_blocks": r_wood_blocks}
