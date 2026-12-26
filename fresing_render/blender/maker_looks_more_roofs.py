"""Workshop looks, family "more roofs" (task 0820b): standing seam on a roof, clay tiles, a green roof of sedum, solar
modules, the boards under a tiled roof.

One owner per file (0585 rules). A roof's coordinates are ``maker_looks_roofs``'s: u along the ridge, v up the slope from
the eaves, in metres. The solar modules' UVs start at the corner of their own block (``core/workshop_fittings``), so whole
modules are drawn whatever the roof's shape. Cost rules as there: one bump, few noises, fine patterns fade with the distance.
"""

from __future__ import annotations

from .maker_looks import far_fade, lin
from .maker_looks_more_walls import _boards
from .maker_looks_roofs import _sheet_tone, liner_colour, roof_weather


def r_roof_standing_seam(t, lk, c, p, age):
    """Metal trays with upright seams up the slope: bright seams, the shadow beside them, waving sheet, a cloudy skin,
    dirt that runs down along the seams."""
    u, v, _ = t.uv()
    pitch, w = p["pitch"], p["width"]
    d = t.m("PINGPONG", u, pitch / 2)
    seam = t.rng(d, w / 2, w / 2 + 0.006, 1.0, 0.0, smooth=True)
    beside = t.rng(d, w / 2 + 0.002, w / 2 + 0.035, 1.0, 0.0)
    near = t.m("SUBTRACT", 1.0, far_fade(t, 0.06))
    col = _sheet_tone(t, lin(c), u, pitch, 0.05)
    cloud = t.noise(t.obj(), 0.8, 2.0, 0.55)
    col = t.scale_col(col, t.rng(cloud, 0.3, 0.7, 1.0 - 0.08 * age, 1.0 + 0.05 * age))
    col, dirt = roof_weather(t, col, age, valley=beside, chalk=False)
    col = t.mix(t.m("MULTIPLY", t.m("MULTIPLY", beside, t.m("SUBTRACT", 1.0, seam)), 0.45), col, t.scale_col(lin(c), 0.3))
    col = t.mix(t.m("MULTIPLY", seam, 0.4), col, t.scale_col(lin(c), 1.4))
    h = t.m("ADD", t.m("MULTIPLY", seam, p["seam"]), t.m("MULTIPLY", cloud, 0.004))
    rough = t.m("MULTIPLY_ADD", dirt, 0.3, 0.36 + 0.2 * age)
    return t.bsdf(col, rough, 0.35, t.bump(h, strength=t.m("MAXIMUM", near, 0.2)))


def r_tiles(t, lk, c, p, age):
    """Clay pan tiles: the wave across the slope, each course lying on the one below with its shadow line, every tile a
    shade of its own; moss and lichen near the eaves on an old roof."""
    u, v, _ = t.uv()
    w, course, depth = p["tile"], p["course"], p["depth"]
    x = t.m("FRACT", t.m("DIVIDE", u, w))
    y = t.m("FRACT", t.m("DIVIDE", v, course))
    # the pan: a wide hollow and a narrow roll that covers the next tile's edge
    wave = t.m("POWER", t.m("ABSOLUTE", t.m("SINE", t.m("MULTIPLY", x, 3.14159))), 1.6)
    roll = t.m("SUBTRACT", 1.0, wave)
    near = t.m("SUBTRACT", 1.0, far_fade(t, w))
    cell = t.n("ShaderNodeTexWhiteNoise", _noise_dimensions="2D",
               Vector=t.vec(t.m("FLOOR", t.m("DIVIDE", u, w)), t.m("FLOOR", t.m("DIVIDE", v, course)))).outputs["Value"]
    col = t.scale_col(lin(c), t.m("ADD", 1.0, t.m("MULTIPLY", t.rng(cell, 0.0, 1.0, -0.30, 0.22),
                                                  t.m("MAXIMUM", near, 0.35))))
    col, dirt = roof_weather(t, col, age, valley=wave, chalk=False)
    if age > 0:                                                        # soot and lichen in patches, tile by tile
        n = t.noise(t.obj(), 0.9, 3.0, 0.65)
        soot = t.m("MULTIPLY", t.rng(t.m("MULTIPLY_ADD", cell, 0.25, n), 0.55, 0.8), 0.6 * age)
        col = t.mix(soot, col, lin((0.20, 0.17, 0.14)))
    under = t.rng(y, 0.80, 0.97, 0.0, 1.0)                             # just under the next course's edge: in its shade
    edge = t.rng(y, 0.0, 0.05, 1.0, 0.0)                               # the tile's own lower edge, a dark line
    shade = t.m("MAXIMUM", t.m("MULTIPLY", under, 0.55), t.m("MULTIPLY", edge, 0.35))
    shade = t.m("MAXIMUM", shade, t.m("MULTIPLY", t.rng(wave, 0.55, 1.0), 0.18))
    shade = t.m("ADD", t.m("MULTIPLY", shade, near), t.m("MULTIPLY", t.m("SUBTRACT", 1.0, near), 0.16))
    col = t.mix(shade, col, t.scale_col(lin(c), 0.18))
    h = t.m("ADD", t.m("MULTIPLY", roll, depth), t.m("MULTIPLY", t.m("SUBTRACT", 1.0, y), 0.022))
    return t.bsdf(col, t.m("MULTIPLY_ADD", dirt, 0.1, 0.72), 0.0, t.bump(h, strength=near))


def r_green_roof(t, lk, c, p, age):
    """A sedum roof: low cushions in green, yellow-green and red-brown, bare grit between them; drier with the years."""
    o = t.obj()
    big = t.noise(o, 0.35, 3.0, 0.62)                                 # which plant grows where
    mid = t.noise(o, 3.2, 3.0, 0.65)                                  # cushions of 20–40 cm
    fine = t.noise(o, 34.0, 2.0, 0.7)                                 # leaves, a few cm
    near = t.m("SUBTRACT", 1.0, far_fade(t, 0.06))
    g = lin(c)
    col = t.mix(t.rng(big, 0.42, 0.56), g, lin((0.56, 0.55, 0.26)))                      # yellow-green
    red = t.rng(t.m("MULTIPLY_ADD", mid, 0.6, t.m("MULTIPLY", big, 0.4)), 0.53 - 0.03 * age, 0.60 - 0.03 * age)
    col = t.mix(t.m("MULTIPLY", red, 0.85), col, lin((0.36, 0.20, 0.14)))                # red-brown
    grit = t.rng(mid, 0.36 + 0.03 * age, 0.30 + 0.03 * age)
    col = t.mix(t.m("MULTIPLY", grit, 0.8), col, lin((0.42, 0.37, 0.31)))
    col = t.scale_col(col, t.rng(mid, 0.3, 0.7, 0.70, 1.15))
    col = t.scale_col(col, t.m("ADD", 1.0, t.m("MULTIPLY", t.rng(fine, 0.3, 0.7, -0.45, 0.35), t.m("MAXIMUM", near, 0.25))))
    h = t.m("MULTIPLY", mid, 0.09)
    return t.bsdf(col, 0.95, 0.0, t.bump(h))


def r_solar(t, lk, c, p, age):
    """Solar modules 1134 x 1722 mm: dark blue-black half cells under glass, fine silver lines, a dark frame, 20 mm
    between two modules; the glass mirrors the sky, dust lies along each lower frame."""
    u, v, _ = t.uv()
    w, ht, gap, fr = p["module"], p["height"], p["gap"], p["frame"]
    du, dv = t.m("PINGPONG", u, w / 2), t.m("PINGPONG", v, ht / 2)
    d = t.m("MINIMUM", du, dv)
    open_ = t.m("LESS_THAN", d, gap / 2)
    frame = t.m("LESS_THAN", d, gap / 2 + fr)
    cu, cv = (w - gap - 2 * fr) / 6.0, (ht - gap - 2 * fr) / 18.0      # 6 x 18 half cells
    lu = t.m("SUBTRACT", t.m("MULTIPLY", t.m("FRACT", t.m("DIVIDE", u, w)), w), gap / 2 + fr)
    lv = t.m("SUBTRACT", t.m("MULTIPLY", t.m("FRACT", t.m("DIVIDE", v, ht)), ht), gap / 2 + fr)
    near = t.m("SUBTRACT", 1.0, far_fade(t, 0.03))
    line = t.m("MAXIMUM", t.m("LESS_THAN", t.m("PINGPONG", lu, cu / 2), 0.0015),
               t.m("LESS_THAN", t.m("PINGPONG", lv, cv / 2), 0.0012))
    bus = t.m("LESS_THAN", t.m("PINGPONG", lu, cu / 18), 0.0006)       # nine wires on a cell
    cell = t.n("ShaderNodeTexWhiteNoise", _noise_dimensions="2D",
               Vector=t.vec(t.m("FLOOR", t.m("DIVIDE", u, w)), t.m("FLOOR", t.m("DIVIDE", v, ht)))).outputs["Value"]
    col = t.scale_col(lin(c), t.rng(cell, 0.0, 1.0, 0.75, 1.35))
    lines = t.m("MULTIPLY", t.m("MAXIMUM", line, t.m("MULTIPLY", bus, 0.6)), t.m("MULTIPLY_ADD", near, 0.42, 0.03))
    col = t.mix(lines, col, (0.42, 0.44, 0.46))
    col = t.mix(frame, col, (0.035, 0.036, 0.04))
    col = t.mix(open_, col, (0.012, 0.012, 0.012))
    if age > 0:
        dust = t.m("MULTIPLY", t.rng(lv, 0.10, 0.0), 0.35 * age)
        film = t.m("MULTIPLY", t.rng(t.noise(t.obj(), 1.5, 2.0, 0.6), 0.35, 0.7), 0.08 * age)
        col = t.mix(t.m("MULTIPLY", t.m("MAXIMUM", dust, film), t.m("SUBTRACT", 1.0, frame)), col, lin((0.46, 0.43, 0.38)))
    rough = t.m("MULTIPLY_ADD", frame, 0.35, 0.07 + 0.05 * age)
    return t.bsdf(col, rough, 0.0)


def r_roof_boards(t, lk, c, p, age):
    """The boards under a roof, seen from inside: spruce, 140 mm wide along the ridge, darkened with the years."""
    u, v, _ = t.uv()
    base = lin(liner_colour(c))
    col, face, _r, _g = _boards(t, u, v, base, p["board"], 4.0, 0.004, spread=0.13)
    col = t.mix(t.m("SUBTRACT", 1.0, face), col, t.scale_col(base, 0.2))
    col = t.scale_col(col, 1.0 - 0.38 * age)
    return t.bsdf(col, 0.65, 0.0, t.bump(t.m("MULTIPLY", face, 0.004)))


RECIPES = {"roof_standing_seam": r_roof_standing_seam, "tiles": r_tiles, "green_roof": r_green_roof, "solar": r_solar,
           "roof_boards": r_roof_boards}
