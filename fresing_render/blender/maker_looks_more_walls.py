"""Workshop looks, family "more walls" (task 0820b): flat and coloured metal panels, perforated panels, standing seam on a
wall, larch cladding, plaster, painted and whitewashed brick, concrete cast on site, the painted lower half of an old
factory, a boarded timber door, laminated timber.

One owner per file (0585 rules). ``RECIPES`` = {recipe id: f(t, look, colour, numbers, age) -> shader socket}. The rules of
the first families hold (``maker_looks_walls``): patterns on the UVs in metres, relief by one bump with the real sizes (a
noise in the bump costs three times), dirt and streaks by the workshop's age, a fine pattern fades to its mean where it is
under a few pixels (``far_fade``), at most ~1.3 x the plain colour (tasks/0820b's table).
"""

from __future__ import annotations

from .maker_looks import far_fade, lin, metallic, weather
from .maker_looks_walls import DIRT, _cell, _dot, _grime, _inside_colour, _rough, _shade, _sheet_relief

BRICK = (0.44, 0.21, 0.15)          # the brick under a coat of paint (sRGB)
MORTAR = (0.52, 0.50, 0.47)
SILVER = (0.52, 0.51, 0.48)         # timber after years of sun and rain (sRGB)
BEHIND = 0.035                      # what shows through a hole: a dark wall behind (linear)


# ----------------------------------------------------------------------------------------------------------------------
# metal
# ----------------------------------------------------------------------------------------------------------------------

def _panels(t, c, p, age):
    """The panels' joints and shades: (colour, 0 in a joint … 1 on a face, u, v, the panel's own number)."""
    u, v, _ = t.uv()
    pw, ph, j = p["panel"], p["height"], p["joint"]
    pu, pv = t.m("FLOOR", t.m("DIVIDE", u, pw)), t.m("FLOOR", t.m("DIVIDE", v, ph))
    r = _cell(t, pu, pv)
    base = lin(c)
    if p.get("mix"):                 # three shades of one colour: the darker, the colour, the lighter
        dark = tuple(x * 0.55 for x in base)
        light = tuple(0.62 * x + 0.38 * 0.72 for x in base)
        col = t.mix(t.m("GREATER_THAN", r, 0.42), base, light)
        col = t.mix(t.m("GREATER_THAN", r, 0.72), col, dark)
    else:
        col = _shade(t, base, r, 0.02)
    du = t.m("PINGPONG", u, pw / 2)
    dv = t.m("PINGPONG", v, ph / 2)
    d = t.m("MINIMUM", du, dv)
    face = t.rng(d, j / 2, j / 2 + 0.004, 0.0, 1.0, smooth=True)
    return col, face, u, v, r


def _worn_metal(t, col, face, age, c, h, rough=0.38):
    col = t.mix(t.m("SUBTRACT", 1.0, face), col, t.scale_col(lin(c), 0.18))        # the open joint: a dark shadow
    col, dirt = weather(t, col, age * 0.8, top_streaks=False)
    if dirt is not None:
        col, g = _grime(t, col, age * 0.75)
        dirt = t.m("MAXIMUM", dirt, g)
    return t.bsdf(col, _rough(t, rough, dirt), metallic(c), t.bump(h))


def r_cassette(t, lk, c, p, age):
    """Smooth metal panels with open shadow joints; ``mix`` = three shades of one colour. The sheet is thick and flat: only
    a slow waviness in the reflections, each panel hung a hair differently."""
    col, face, _u, _v, _r = _panels(t, c, p, age)
    h = t.m("ADD", t.m("MULTIPLY", face, 0.02), _sheet_relief(t, age, 0.7, 0.0012, dents=False))
    return _worn_metal(t, col, face, age, c, h)


def r_perforated(t, lk, c, p, age):
    """Panels full of round holes in staggered rows, a dark wall behind; far away the holes' mean darkness stays."""
    col, face, u, v, _r = _panels(t, c, p, age)
    pitch, hole = p["pitch"], p["hole"]
    row_h = pitch * 0.866
    row = t.m("FLOOR", t.m("DIVIDE", v, row_h))
    shift = t.m("MULTIPLY", t.m("PINGPONG", row, 1.0), pitch / 2)
    du = t.m("PINGPONG", t.m("ADD", u, shift), pitch / 2)                    # 0 … at a hole's middle
    dv = t.m("SUBTRACT", t.m("MULTIPLY", t.m("FRACT", t.m("DIVIDE", v, row_h)), row_h), row_h / 2)
    inside = _dot(t, du, dv, hole / 2)
    # a solid border of 50 mm round every panel
    bu = t.m("PINGPONG", u, p["panel"] / 2)
    bv = t.m("PINGPONG", v, p["height"] / 2)
    solid = t.m("LESS_THAN", t.m("MINIMUM", bu, bv), 0.05)
    inside = t.m("MULTIPLY", inside, t.m("SUBTRACT", 1.0, solid))
    far = far_fade(t, pitch)
    share = 0.9069 * (hole / pitch) ** 2                                     # how much of the sheet is hole
    mean = t.m("MULTIPLY", t.m("SUBTRACT", 1.0, solid), share)
    amount = t.m("ADD", t.m("MULTIPLY", inside, t.m("SUBTRACT", 1.0, far)), t.m("MULTIPLY", mean, far))
    col = t.mix(amount, col, (BEHIND, BEHIND, BEHIND * 1.05))
    h = t.m("MULTIPLY", face, 0.02)
    return _worn_metal(t, col, face, age, c, h, rough=0.42)


def r_standing_seam(t, lk, c, p, age):
    """Metal trays with an upright seam every ``pitch``: the seam's bright edge and the shadow line beside it, thin
    sheet that waves between the seams, each tray its own shade; zinc grows a dull, cloudy skin."""
    u, v, _ = t.uv()
    pitch, w = p["pitch"], p["width"]
    d = t.m("PINGPONG", u, pitch / 2)                                        # 0 on a seam
    seam = t.rng(d, w / 2, w / 2 + 0.005, 1.0, 0.0, smooth=True)
    shadow = t.rng(d, w / 2 + 0.002, w / 2 + 0.03, 1.0, 0.0)
    near = t.m("SUBTRACT", 1.0, far_fade(t, 0.05))
    tray = t.m("FLOOR", t.m("DIVIDE", u, pitch))
    col = t.scale_col(lin(c), t.rng(_cell(t, tray, t.m("FLOOR", t.m("DIVIDE", v, 6.0))), 0.0, 1.0, 0.94, 1.05))
    cloud = t.noise(t.obj(), 0.8, 2.0, 0.55)
    col = t.scale_col(col, t.rng(cloud, 0.3, 0.7, 1.0 - 0.08 * age, 1.0 + 0.05 * age))
    col = t.mix(t.m("MULTIPLY", t.m("MULTIPLY", shadow, t.m("SUBTRACT", 1.0, seam)), 0.45), col, t.scale_col(lin(c), 0.3))
    col = t.mix(t.m("MULTIPLY", seam, 0.35), col, t.scale_col(lin(c), 1.35))
    h = t.m("ADD", t.m("MULTIPLY", seam, p["seam"]), _sheet_relief(t, age, 1.1, 0.004, dents=False))
    col, dirt = weather(t, col, age * 0.7, top_streaks=False)
    if dirt is not None:
        col, g = _grime(t, col, age * 0.8)
        dirt = t.m("MAXIMUM", dirt, g)
    rough = _rough(t, t.rng(cloud, 0.0, 1.0, 0.36, 0.36 + 0.2 * age), dirt)
    return t.bsdf(col, rough, 0.35, t.bump(h, strength=t.m("MAXIMUM", near, 0.25)))


# ----------------------------------------------------------------------------------------------------------------------
# masonry
# ----------------------------------------------------------------------------------------------------------------------

def _plaster(t, c, age, inside):
    """Painted plaster: (colour, height, a slow noise 0 … 1)."""
    o = t.obj()
    base = _inside_colour(c, inside)
    n = t.noise(o, 0.55, 3.0, 0.6)
    col = t.scale_col(base, t.rng(n, 0.3, 0.7, 0.95 - 0.05 * age, 1.02))
    h = t.m("MULTIPLY", t.noise(o, 9.0, 1.0, 0.6), 0.0016)                   # the trowel's hand
    return col, h, n


def _hair_cracks(t, col, n, age):
    """A few hairline cracks on an old wall: thin level lines of the slow noise, only where it is steep enough."""
    if age < 0.5:
        return col
    d = t.m("ABSOLUTE", t.m("SUBTRACT", n, 0.56))
    crack = t.m("MULTIPLY", t.rng(d, 0.0, 0.0016, 1.0, 0.0), 0.5 * age)
    return t.mix(crack, col, t.scale_col(lin(DIRT), 0.7))


def r_plaster(t, lk, c, p, age):
    """Plaster with a coat of paint: a little cloudy, a trowel's hand in the light, streaks and a dirty foot outside."""
    inside = p.get("_inside", False)
    col, h, n = _plaster(t, c, age, inside)
    if not inside:
        col = _hair_cracks(t, col, n, age)
    col, dirt = weather(t, col, age, top_streaks=False, foot=0.9, inside=inside)
    if dirt is not None and not inside:
        col, g = _grime(t, col, age, streaks=1.1)
        dirt = t.m("MAXIMUM", dirt, g)
    return t.bsdf(col, _rough(t, 0.82, dirt, 0.1), 0.0, t.bump(h))


def r_half_paint(t, lk, c, p, age):
    """The inner wall of an old factory: white above, a satin coat of oil paint in the look's colour up to ``height``, a
    dark line between; the paint is chipped where carts hit it, the white above it greyed."""
    _u, v, _ = t.uv()
    top, line = p["height"], p["line"]
    white, h, n = _plaster(t, (0.93, 0.925, 0.90), age, True)
    low = t.rng(v, top - 0.002, top + 0.002, 1.0, 0.0)
    band = t.m("MULTIPLY", t.m("GREATER_THAN", v, top), t.m("LESS_THAN", v, top + line))
    paint = t.scale_col(_inside_colour(c, True), t.rng(n, 0.3, 0.7, 0.93, 1.04))
    col = t.mix(low, white, paint)
    col = t.mix(band, col, t.scale_col(lin(c), 0.25))
    chips = t.m("MULTIPLY", t.rng(t.noise(t.obj(), 6.0, 3.0, 0.7), 0.70 - 0.06 * age, 0.71 - 0.06 * age),
                t.rng(v, 1.1, 0.2))
    col = t.mix(t.m("MULTIPLY", chips, low), col, lin((0.62, 0.60, 0.56)))
    col, dirt = weather(t, col, age, top_streaks=False, foot=0.5, inside=True)
    rough = t.m("SUBTRACT", 0.82, t.m("MULTIPLY", low, 0.45))                # the oil paint shines a little
    return t.bsdf(col, _rough(t, rough, dirt, 0.15), 0.0, t.bump(h))


def r_brick_painted(t, lk, c, p, age):
    """Brickwork under a coat of paint. The bond shows through as soft grooves; ``flake`` = how much of the paint has come
    off (more with the age, most near the foot): there the brick and its joints show, with the coat's thin edge."""
    _u, v, uvv = t.uv()
    o = t.obj()
    inside = p.get("_inside", False)
    w, course, j = p["brick"] + p["joint"], p["course"], p["joint"]
    b = lin(BRICK)
    tex = t.n("ShaderNodeTexBrick", Vector=uvv, Scale=1.0, **{"Mortar Size": j, "Mortar Smooth": 0.35,
                                                              "Brick Width": w, "Row Height": course, "Bias": 0.0},
              Color1=tuple(x * 0.72 for x in b), Color2=tuple(min(1.0, x * 1.2) for x in b), Mortar=lin(MORTAR),
              _offset=0.5, _offset_frequency=2)
    mortar = tex.outputs["Fac"]
    near = t.m("SUBTRACT", 1.0, far_fade(t, 0.12))
    n = t.noise(o, 1.4, 5.0, 0.68)                                            # big islands with ragged edges
    paint = _inside_colour(c, inside)
    # the coat over the bond: a touch darker in the joints, the bricks' own tones just showing
    coat = t.scale_col(paint, t.rng(n, 0.3, 0.7, 0.92, 1.03))
    coat = t.mix(t.m("MULTIPLY", mortar, t.m("MULTIPLY", near, 0.28)), coat, t.scale_col(paint, 0.62))
    thin = 0.05 if not inside else t.rng(n, 0.55, 0.30, 0.03, 0.18)                # whitewash is thin: the brick glows through
    coat = t.mix(thin, coat, tex.outputs["Color"])
    gone_at = 0.72 - p["flake"] * (0.03 + 0.09 * age)
    low = t.m("MULTIPLY", t.rng(v, 1.6, 0.0), 0.05 * p["flake"])
    # whole stretches of a wall hold their paint, others lose it: a slow noise, metres wide
    where = t.rng(t.noise(o, 0.13, 0.0, 0.5), 0.35, 0.68, -0.09, 0.045)
    m = t.m("ADD", t.m("ADD", n, low), where)
    gone = t.rng(m, gone_at, gone_at + 0.012)
    rim = t.m("SUBTRACT", t.rng(m, gone_at - 0.02, gone_at), gone)           # the lifting edge: a thin shadow
    col = t.mix(t.m("MULTIPLY", t.m("MAXIMUM", rim, 0.0), 0.35), coat, t.scale_col(paint, 0.5))
    col = t.mix(gone, col, tex.outputs["Color"])
    col, dirt = weather(t, col, age, top_streaks=False, foot=1.0, inside=inside)
    if dirt is not None and not inside:
        col, g = _grime(t, col, age, streaks=0.9)
        dirt = t.m("MAXIMUM", dirt, g)
    h = t.m("MULTIPLY", t.m("SUBTRACT", 1.0, mortar), 0.004)
    rough = t.m("MULTIPLY_ADD", gone, 0.12, 0.76)
    return t.bsdf(col, _rough(t, rough, dirt, 0.1), 0.0, t.bump(h, strength=t.m("MAXIMUM", near, 0.2)))


def r_cast_concrete(t, lk, c, p, age):
    """Concrete cast in board shuttering: the boards' level marks (each its own tone, a fine ridge between two), a pour
    joint every ``lift`` up and ``width`` along the wall, tie holes, clouds, air holes; dark streaks when old."""
    u, v, _ = t.uv()
    o = t.obj()
    inside = p.get("_inside", False)
    base = _inside_colour(c, inside)
    bd = p["board"]
    row = t.m("FLOOR", t.m("DIVIDE", v, bd))
    length = t.m("FLOOR", t.m("DIVIDE", t.m("ADD", u, t.m("MULTIPLY", t.white(row), 3.0)), 3.0))
    r = _cell(t, length, row)
    near = t.m("SUBTRACT", 1.0, far_fade(t, bd))
    col = t.scale_col(base, t.m("ADD", 1.0, t.m("MULTIPLY", t.rng(r, 0.0, 1.0, -0.10, 0.07), near)))
    cloud = t.noise(o, 0.5, 3.0, 0.6)
    col = t.scale_col(col, t.rng(cloud, 0.3, 0.7, 0.84, 1.08))
    grain = t.noise(t.vec(t.m("MULTIPLY", u, 2.0), t.m("MULTIPLY", v, 60.0)), 1.0, 1.0, 0.6)      # the wood's grain
    col = t.scale_col(col, t.m("ADD", 1.0, t.m("MULTIPLY", t.rng(grain, 0.3, 0.7, -0.06, 0.05), near)))
    ridge = t.rng(t.m("PINGPONG", v, bd / 2), 0.0, 0.004, 1.0, 0.0)
    dl = t.m("MINIMUM", t.m("PINGPONG", v, p["lift"] / 2), t.m("PINGPONG", u, p["width"] / 2))
    joint = t.rng(dl, 0.006, 0.011, 1.0, 0.0)
    tie = p["tie"]
    hole = _dot(t, t.m("PINGPONG", t.m("ADD", u, tie / 2), tie / 2), t.m("PINGPONG", t.m("ADD", v, tie / 2), tie / 2),
                0.018)
    dark = t.m("MAXIMUM", t.m("MULTIPLY", joint, 0.7), t.m("MULTIPLY", hole, 0.85))
    col = t.mix(dark, col, t.scale_col(base, 0.3))
    h = t.m("SUBTRACT", t.m("MULTIPLY", ridge, 0.0025), t.m("MULTIPLY", t.m("MAXIMUM", joint, hole), 0.012))
    col, dirt = weather(t, col, age, top_streaks=False, foot=0.9, strength=1.2, inside=inside)
    if dirt is not None and not inside and p.get("_kind") not in ("steel", "column"):
        col, g = _grime(t, col, age, streaks=0.7)
        dirt = t.m("MAXIMUM", dirt, g)
    return t.bsdf(col, _rough(t, t.rng(cloud, 0.0, 1.0, 0.78, 0.94), dirt, 0.05), 0.0, t.bump(h))


# ----------------------------------------------------------------------------------------------------------------------
# timber
# ----------------------------------------------------------------------------------------------------------------------

def _boards(t, along, across, c, board, length, gap, spread=0.16):
    """Boards: (colour, 0 in a gap … 1 on a board, the board's own number 0 … 1). ``along`` / ``across`` in metres."""
    row = t.m("FLOOR", t.m("DIVIDE", across, board))
    shift = t.m("MULTIPLY", t.white(t.m("ADD", row, 0.37)), length)
    piece = t.m("FLOOR", t.m("DIVIDE", t.m("ADD", along, shift), length))
    r = _cell(t, piece, row)
    dg = t.m("PINGPONG", across, board / 2)
    de = t.m("PINGPONG", t.m("ADD", along, shift), length / 2)
    face = t.m("MULTIPLY", t.rng(dg, gap / 2, gap / 2 + 0.004, 0.0, 1.0, smooth=True), t.rng(de, 0.001, 0.003))
    # the grain: long narrow streaks, each board from another place of the tree
    g = t.noise(t.vec(t.m("MULTIPLY_ADD", along, 1.1, t.m("MULTIPLY", r, 57.0)),
                      t.m("MULTIPLY_ADD", across, 42.0, t.m("MULTIPLY", r, 91.0))), 1.0, 3.0, 0.62)
    col = t.scale_col(c, t.rng(r, 0.0, 1.0, 1.0 - spread, 1.0 + spread))
    near = t.m("SUBTRACT", 1.0, far_fade(t, 0.05))
    col = t.scale_col(col, t.m("ADD", 1.0, t.m("MULTIPLY", t.rng(g, 0.3, 0.7, -0.28, 0.14), t.m("MAXIMUM", near, 0.3))))
    return col, face, r, g


def r_larch(t, lk, c, p, age):
    """Larch boards laid flat: each board its own tone and grain, an open gap with its shadow, butt ends at random
    places. Outside the sun and the rain turn them silver, unevenly – board by board and in streaks."""
    u, v, _ = t.uv()
    inside = p.get("_inside", False)
    col, face, r, g = _boards(t, u, v, _inside_colour(c, inside), p["board"], p["length"], p["gap"])
    if not inside and age > 0:
        patch = t.noise(t.obj(), 0.35, 2.0, 0.6)
        grey = t.m("ADD", t.rng(patch, 0.3, 0.7, 0.0, 0.7), t.m("MULTIPLY", r, 0.3))
        grey = t.m("MULTIPLY", t.m("ADD", grey, 0.12), 0.95 * age * age + 0.12 * age, clamp=True)
        col = t.mix(grey, col, t.scale_col(lin(SILVER), t.rng(g, 0.3, 0.7, 0.75, 1.1)))
    col = t.mix(t.m("SUBTRACT", 1.0, face), col, t.scale_col(lin(c), 0.12))
    col, dirt = weather(t, col, age * 0.8, top_streaks=False, inside=inside)
    if dirt is not None and not inside:
        col, dg = _grime(t, col, age * 0.7)
        dirt = t.m("MAXIMUM", dirt, dg)
    h = t.m("MULTIPLY", face, 0.012)
    return t.bsdf(col, _rough(t, 0.62 if not inside else 0.5, dirt, 0.2), 0.0, t.bump(h))


def r_door_timber(t, lk, c, p, age):
    """A door or gate of upright boards, oiled or painted: gaps, grain, a kick-worn foot; old paint thin at the edges."""
    u, v, _ = t.uv()
    base = lin(c)
    col, face, r, g = _boards(t, v, u, base, p["board"], 6.0, p["gap"], spread=0.10)
    worn = t.m("MULTIPLY", t.rng(g, 0.60, 0.70), t.rng(v, 1.4, 0.0, 0.25, 1.0))
    col = t.mix(t.m("MULTIPLY", worn, 0.6 * age), col, lin((0.42, 0.36, 0.29)))
    col = t.mix(t.m("SUBTRACT", 1.0, face), col, t.scale_col(base, 0.15))
    col, dirt = weather(t, col, age * 0.7, top_streaks=False, foot=0.5, inside=True)
    return t.bsdf(col, _rough(t, 0.52, dirt, 0.25), 0.0, t.bump(t.m("MULTIPLY", face, 0.006)))


def r_glulam(t, lk, c, p, age):
    """Laminated timber: 40 mm lamellas along the member, each its own tone, a satin varnish."""
    u, v, _ = t.uv()
    col, face, _r, _g = _boards(t, u, v, lin(c), p["lamella"], 3.0, 0.0012, spread=0.09)
    col = t.mix(t.m("MULTIPLY", t.m("SUBTRACT", 1.0, face), 0.5), col, t.scale_col(lin(c), 0.4))
    return t.bsdf(t.scale_col(col, 1.0 - 0.12 * age), 0.45, 0.0)


RECIPES = {
    "cassette": r_cassette, "perforated": r_perforated, "standing_seam": r_standing_seam, "plaster": r_plaster,
    "half_paint": r_half_paint, "brick_painted": r_brick_painted, "cast_concrete": r_cast_concrete, "larch": r_larch,
    "door_timber": r_door_timber, "glulam": r_glulam,
}
