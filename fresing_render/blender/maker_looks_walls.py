"""Workshop looks, family "walls" (task 0621a: stubs; task 0621b: the looks that are meant to pass "must look real") –
sandwich panels, trapezoid and corrugated sheet, brick, painted blocks, precast concrete panels, timber boards, the
panel liner (the sandwich recipe seen from inside), the concrete plinth / dado and the flashings.

One owner per file (0585 rules): only 0621b changes this module. ``RECIPES`` = {recipe id: f(t, look, colour, numbers,
age) -> shader socket}; ``maker_looks.recipes()`` gathers the four families. The shared pieces (``T``, ``profile``,
``weather``, ``oil_canning``, ``far_fade``) are in ``maker_looks``.

Every pattern is drawn on the faces' UVs in metres (``core/workshop.py``: u along the wall, v = the height above the
floor), relief by one bump with the real sizes of ``core/workshop_looks.LOOKS`` (the numbers a recipe reads are in
``numbers``; a test reads the trapezoid's pitch back from the node labelled ``PITCH_LABEL``). What 0621b added to the
prep's recipes (DESIGN §4.2 items 1, 2, 4, 5):

- **not one even tone**: every panel / sheet / precast panel a shade of its own, and now and then a panel of "another
  batch" (a little warmer or cooler – a replaced one); a different draw per wall (``Object Info`` Random);
- **rows of fixings** in the bump (sandwich: two screws per panel on every column line, 6 m apart; sheet: a screw in the
  valleys on every rail, 1.8 m apart), **a dent or two** (more on an old wall), **streaks** running down from the top
  and from the fixings;
- **inside darker**: a lining's white is held to an albedo of ``INSIDE_WHITE`` (0.72) – the owner's pictures read as a
  render with 0.8+ –, and the dado carries a dark **kerb** at its foot (``KERB``);
- **brick far away**: the brick-to-brick tone fades first, the joints last (``BRICK_FADE``) – from 30 m the courses stay;
  the mortar uneven;
- **galvanised**: the spangle is small (~2–3 cm) and fades with the distance; white rust, and rust at the foot when old.

The time rule (≤ 1.3 x the plain colours, ``tasks/0621/look_sheet.py --time``): no pictures, at most two noises of its
own per look beside the shared weathering, one bump; the camera-ray gate of ``maker_looks`` does the rest. (The gate's
bounces see the look's own colour, not the darker inside white – ``maker_looks.material``, not this file.)
"""

from __future__ import annotations

from .maker_looks import far_fade, lin, metallic, oil_canning, weather
from ..core import workshop_looks as WL

INSIDE_WHITE = 0.72          # the brightest albedo a lining shows inside (the liner's white: 0.70–0.75, DESIGN §4.2)
KERB = 0.10                  # the dark band at the foot of a dado (m)
COLUMNS = 6.0                # the fixings' column lines on sandwich panels (m)
PANEL_LENGTH = 12.0          # a horizontal sandwich panel's length: a butt joint every 12 m (two bays)
RAILS = 1.8                  # the sheeting rails behind profiled sheet: a row of screws every 1.8 m up the wall
OTHER_BATCH = 0.06           # the share of panels / sheets from another batch
BRICK_FADE = (0.07, 0.16)    # the size (m) the brick tone / the joints fade at (``far_fade``): tone first, joints last
PITCH_LABEL = "FR pitch"     # the node that holds the trapezoid's pitch (tests read it back)
SPANGLE = 40.0               # galvanised spangle: the noise's scale (cells of ~2.5 cm)
DIRT = (0.30, 0.27, 0.23)    # the shared weathering's dirt colour (maker_looks.weather)


# ----------------------------------------------------------------------------------------------------------------------
# small pieces of this family
# ----------------------------------------------------------------------------------------------------------------------

def _seed(t):
    """0 … 1, one draw per object (each wall is an object of its own): two walls never share their panels' shades."""
    return t.n("ShaderNodeObjectInfo").outputs["Random"]


def _cell(t, a, b):
    """0 … 1, one draw per (a, b) cell and wall – a panel's or sheet's own number."""
    v = t.vec(a, b, t.m("MULTIPLY", _seed(t), 97.0))
    return t.n("ShaderNodeTexWhiteNoise", _noise_dimensions="3D", Vector=v).outputs["Value"]


def _shade(t, col, r, spread):
    """A panel's own shade from its draw ``r``: ± ``spread``, and one in ``1 / OTHER_BATCH`` from another batch (a touch
    cooler and darker – a replaced panel)."""
    col = t.scale_col(col, t.rng(r, 0.0, 1.0, 1.0 - spread, 1.0 + spread))
    other = t.m("GREATER_THAN", r, 1.0 - OTHER_BATCH)
    cool = t.n("ShaderNodeMix", _data_type="RGBA", _blend_type="MULTIPLY")
    cool.inputs[0].default_value = 1.0
    t.put(cool.inputs[6], col)
    cool.inputs[7].default_value = (0.93, 0.95, 0.98, 1.0)
    return t.mix(other, col, cool.outputs[2])


def _dot(t, du, dv, radius):
    """1 inside a round screw head of ``radius`` at (du, dv) = 0, soft at its rim."""
    r = t.m("SQRT", t.m("ADD", t.m("MULTIPLY", du, du), t.m("MULTIPLY", dv, dv)))
    return t.rng(r, radius, radius * 0.55)


def _sheet_relief(t, age, scale, amount, dents=True):
    """Thin sheet's slow waviness (oil canning, ``maker_looks.oil_canning``'s look) and a dent or two (a pallet, a
    fork) from ONE noise – the bump works its height out three times, so every noise there costs thrice. A dent is a
    shallow hollow where the noise peaks; more and deeper on an old wall. Returns a height in metres."""
    n = t.noise(t.obj(), scale, 0.0, 0.5)
    h = t.m("MULTIPLY", n, amount)
    if not dents:
        return h
    lo = 0.74 - 0.05 * age
    return t.m("ADD", h, t.m("MULTIPLY", t.rng(n, lo, lo + 0.05, 0.0, 1.0, smooth=True), -0.004))


def _inside_colour(c, inside: bool):
    """The lining's colour inside: no brighter than ``INSIDE_WHITE``."""
    col = lin(c)
    if not inside:
        return col
    top = max(col)
    return tuple(x * INSIDE_WHITE / top for x in col) if top > INSIDE_WHITE else col


def _grime(t, col, age, streaks=1.0, band=1.0, start=None, shift=None):
    """The dirt the shared weathering does not give a wall outside (DESIGN §4.2 item 1): long thin **streaks** of rain
    run down it (thin, uneven, a few stronger ones), and a **splash band** that reaches 2 m up – so the cladding just
    above the plinth is darker whatever the plinth's height (the material is shared by every wall; it does not know
    it). ``start`` = 0 … 1, where a streak is strong (under a ledge it starts and fades down). Returns (colour, a
    0 … 1 amount for the roughness)."""
    u, v, _ = t.uv()
    a = age
    su = u if shift is None else t.m("ADD", u, shift)                           # a shift: each panel streaks elsewhere
    st = t.noise(t.vec(t.m("MULTIPLY", su, 4.0), t.m("MULTIPLY", v, 0.07)), 1.0, 1.0, 0.6)
    along = t.noise(t.vec(t.m("MULTIPLY", u, 0.7), 0.0), 1.0, 0.0, 0.55)        # slow along the wall: where it is dirty
    # only some places streak (a slow mask along the wall), so the streaks never read as a regular grid
    streak = t.m("MULTIPLY", t.rng(st, 0.48, 0.68, 0.0, 1.0, smooth=True), t.rng(along, 0.38, 0.62, 0.0, 1.0))
    streak = t.m("MULTIPLY", streak, 0.85 * a * streaks)
    if start is not None:
        streak = t.m("MULTIPLY", streak, start)
    foot = t.m("MULTIPLY", t.rng(v, 0.3, 2.2, 1.0, 0.0, smooth=True), t.rng(along, 0.3, 0.7, 0.35, 1.0))
    g = t.m("MINIMUM", t.m("ADD", streak, t.m("MULTIPLY", foot, 0.5 * a * band)), 0.85)
    return t.mix(g, col, t.scale_col(lin(DIRT), 0.8)), g


STREAK_CELL = 0.42           # sandwich panels: one place for a seam streak per 0.42 m of a panel's length (few used)
SEAM_SHARE = 0.07            # … of which about one in fourteen holds a streak
EAVES_CELL = 0.65            # places for a streak from the wall's top (under the eaves and their flashing)
EAVES_SHARE = 0.25           # … about one in four, more near the wall's ends (the corner flashings)
FIXING_SHARE = 0.30          # about one screw in three has a faint run under it
STREAK_MAX = 0.9             # the darkest a streak gets, times the weather's age: faint


def _run(t, dist, half, down, strength):
    """One soft streak: ``dist`` = metres from its middle line, ``half`` = its half width (the same all the way down –
    no pointed end), ``down`` = 1 where it starts … 0 at its foot (below 0 / above 1: none). Strongest at the top,
    a long gentle fade to nothing at the foot, soft edges (owner 14 Dec 13:4x)."""
    across = t.rng(t.m("DIVIDE", t.m("ABSOLUTE", dist), half), 0.45, 1.0, 1.0, 0.0, smooth=True)   # a flat core, soft edges
    fade = t.rng(down, 0.0, 0.75, 0.0, 1.0, smooth=True)                 # the lower three quarters fade out
    started = t.rng(t.m("SUBTRACT", 1.0, down), 0.0, 0.1, 0.0, 1.0, smooth=True)   # a soft start, no hard top edge
    return t.m("MULTIPLY", t.m("MULTIPLY", across, fade), t.m("MULTIPLY", started, strength))


def _sandwich_streaks(t, u, v, up, pv, gen, seed, amount, mod=1.0):
    """The rain streaks of a sandwich panel wall, few and faint (owner 14 Dec 2026: "only under some seams, below
    fixings, the eaves and the flashings"): (1) under about one 0.42 m place of a seam in fourteen, shifted per row, its own
    length, width and strength; (2) under about one screw in three on the column lines, narrow and short; (3) from the
    wall's top – under the eaves and their flashing – about one place in four, more near the wall's ends where the corner
    flashings shed their water. Each streak keeps its width, fades gently to nothing at its foot and is broken a little.
    ``up`` = 0 at a panel's foot … 1 under its top joint; ``pv`` = the row's number; ``gen`` = (x, y, z) 0 … 1 across the wall's own
    box (the Generated coordinate: z 1 at its top, x or y 0 / 1 at its ends); ``seed`` = 0 … 1 per wall (its object's random), so no two
    walls streak alike. Returns a 0 … ``STREAK_MAX * amount`` dirt amount."""
    # (1) under some seams
    w = STREAK_CELL
    pv = t.m("ADD", pv, t.m("MULTIPLY", seed, 101.0))                     # each wall its own rows
    row = t.white(t.m("ADD", t.m("MULTIPLY", pv, 1.731), 0.29))
    uu = t.m("ADD", u, t.m("MULTIPLY", row, w * 7.0))
    cell = t.m("FLOOR", t.m("DIVIDE", uu, w))
    key = t.m("ADD", t.m("MULTIPLY", cell, 0.917), t.m("MULTIPLY", pv, 13.37))
    centre = t.m("ADD", t.m("MULTIPLY", cell, w), t.rng(t.white(key), 0.0, 1.0, 0.2 * w, 0.8 * w))
    length = t.rng(t.white(t.m("ADD", key, 0.877)), 0.0, 1.0, 0.25, 0.9)
    down = t.m("DIVIDE", t.m("ADD", t.m("SUBTRACT", up, 1.0), length), length)
    half = t.rng(t.white(t.m("ADD", key, 0.311)), 0.0, 1.0, 0.07, 0.16)
    on = t.rng(t.white(t.m("ADD", key, 0.613)), 1.0 - SEAM_SHARE, 1.0 - SEAM_SHARE + 0.01)
    strength = t.m("MULTIPLY", on, t.rng(t.white(t.m("ADD", key, 0.151)), 0.0, 1.0, 0.45, 1.0))
    seams = _run(t, t.m("SUBTRACT", uu, centre), half, down, strength)
    # (2) below the fixings: a screw 50 mm under each top joint on every column line
    col_n = t.m("FLOOR", t.m("ADD", t.m("DIVIDE", u, COLUMNS), 0.5))
    fkey = t.m("ADD", t.m("MULTIPLY", col_n, 3.173), t.m("MULTIPLY", pv, 7.31))
    below = t.m("SUBTRACT", t.m("MULTIPLY", t.m("SUBTRACT", 1.0, up), mod), 0.05)    # metres under the screw
    flen = t.rng(t.white(t.m("ADD", fkey, 0.41)), 0.0, 1.0, 0.15, 0.55)
    fdown = t.m("SUBTRACT", 1.0, t.m("DIVIDE", below, flen))
    fon = t.rng(t.white(t.m("ADD", fkey, 0.73)), 1.0 - FIXING_SHARE, 1.0 - FIXING_SHARE + 0.01)
    fhalf = t.rng(t.white(t.m("ADD", fkey, 0.19)), 0.0, 1.0, 0.012, 0.02)
    fdist = t.m("SUBTRACT", u, t.m("MULTIPLY", col_n, COLUMNS))
    fix = _run(t, fdist, fhalf, fdown, t.m("MULTIPLY", fon, 0.7))
    # (3) from the wall's top: under the eaves and the flashings
    e = EAVES_CELL
    ecell = t.m("FLOOR", t.m("DIVIDE", t.m("ADD", u, 0.37), e))
    ekey = t.m("ADD", t.m("MULTIPLY", ecell, 1.377), t.m("MULTIPLY", seed, 57.3))
    gx, gy, gz = gen
    end = t.m("MAXIMUM", t.m("MINIMUM", gx, t.m("SUBTRACT", 1.0, gx)), t.m("MINIMUM", gy, t.m("SUBTRACT", 1.0, gy)))
    near_end = t.rng(end, 0.01, 0.03, 1.0, 0.0)                                      # the last ~2 % of a wall's length
    gzs = t.m("MAXIMUM", gz, 0.02)
    from_top = t.m("DIVIDE", t.m("MULTIPLY", v, t.m("SUBTRACT", 1.0, gzs)), gzs)      # metres under the wall's top
    elen = t.rng(t.white(t.m("ADD", ekey, 0.53)), 0.0, 1.0, 0.4, 2.2)
    edown = t.m("SUBTRACT", 1.0, t.m("DIVIDE", from_top, elen))
    ecentre = t.m("ADD", t.m("SUBTRACT", t.m("MULTIPLY", ecell, e), 0.37),
                  t.rng(t.white(t.m("ADD", ekey, 0.29)), 0.0, 1.0, 0.2 * e, 0.8 * e))
    ehalf = t.rng(t.white(t.m("ADD", ekey, 0.67)), 0.0, 1.0, 0.05, 0.12)
    r_eon = t.white(t.m("ADD", ekey, 0.83))
    eon = t.m("MAXIMUM", t.rng(r_eon, 1.0 - EAVES_SHARE, 1.0 - EAVES_SHARE + 0.01),
              t.m("MULTIPLY", t.rng(r_eon, 0.3, 0.31), near_end))               # by a corner flashing: most places
    estr = t.m("MULTIPLY", eon, t.rng(t.white(t.m("ADD", ekey, 0.97)), 0.0, 1.0, 0.5, 1.0))
    eaves = _run(t, t.m("SUBTRACT", u, ecentre), ehalf, edown, estr)
    s = t.m("MAXIMUM", t.m("MAXIMUM", seams, fix), eaves)
    breaks = t.rng(t.noise(t.vec(t.m("MULTIPLY", u, 5.0), t.m("MULTIPLY", v, 0.8)), 1.0, 1.0, 0.5), 0.3, 0.7, 0.7, 1.0)
    return t.m("MULTIPLY", t.m("MULTIPLY", s, breaks), STREAK_MAX * amount)


def _rough(t, base, dirt, gain=0.35):
    return base if dirt is None else t.m("MULTIPLY_ADD", dirt, gain, base)


# ----------------------------------------------------------------------------------------------------------------------
# the recipes: (t, look, colour, numbers, age) -> shader socket
# ----------------------------------------------------------------------------------------------------------------------

def r_sandwich(t, lk, c, p, age):
    """Horizontal sandwich panels (and, inside, the panel liner): 1 m modules with a groove at each joint, a fine rib,
    butt joints every 12 m, two screw heads per panel on every column line (in colour: the bump is costly), a dent or two, oil canning."""
    u, v, _ = t.uv()
    inside = p.get("_inside", False)
    mod, rib, depth, joint = p["module"], p["rib"], p["rib_depth"], p["joint"]
    pv = t.m("FLOOR", t.m("DIVIDE", v, mod))
    pu = t.m("FLOOR", t.m("DIVIDE", u, PANEL_LENGTH))
    col = _shade(t, _inside_colour(c, inside), _cell(t, pu, pv), 0.025)
    dj = t.m("PINGPONG", v, mod / 2)                                         # 0 at a joint (along the wall)
    groove = t.rng(dj, joint / 2, joint / 2 + 0.004, 0.0, 1.0, smooth=True)  # 0 in the joint … 1 on the face
    du_b = t.m("PINGPONG", u, PANEL_LENGTH / 2)                              # 0 at a butt joint (up the wall)
    butt = t.rng(du_b, 0.004, 0.007, 0.0, 1.0)
    face = t.m("MULTIPLY", groove, butt)
    ribs = t.m("MULTIPLY", t.m("COSINE", t.m("MULTIPLY", v, 6.2832 / rib)), depth / 2)
    # the screws: on every column line, 50 mm inside each joint, a 16 mm head with its washer
    du = t.m("PINGPONG", u, COLUMNS / 2)
    dv = t.m("ABSOLUTE", t.m("SUBTRACT", dj, 0.05))
    screw = _dot(t, du, dv, 0.008)
    h = t.m("ADD", t.m("MULTIPLY", face, 0.008), t.m("MULTIPLY", ribs, face))
    h = t.m("ADD", h, _sheet_relief(t, age, 0.5, 0.002, dents=not inside))   # the screws in colour only (cost)
    col = t.mix(t.m("SUBTRACT", 1.0, face), col, t.scale_col(col, 0.4))
    col = t.mix(t.m("MULTIPLY", screw, 0.5), col, t.scale_col(col, 0.7))
    col, dirt = weather(t, col, age, top_streaks=False, inside=inside)    # the streaks are _grime's
    if dirt is not None and not inside:                                       # dirt lodges on the ledge of each joint
        ledge = t.m("MULTIPLY", t.rng(dj, 0.03, 0.006), age * 0.35)
        col = t.mix(ledge, col, lin(DIRT))
        up = t.m("FRACT", t.m("DIVIDE", v, mod))                           # 0 at a panel's foot … 1 under its top joint
        js = _sandwich_streaks(t, u, v, up, pv, t.generated(), t.obj_random(), age, mod)
        col = t.mix(js, col, t.scale_col(lin(DIRT), 0.8))
        col, g = _grime(t, col, age, streaks=0.0)                          # the splash band only
        dirt = t.m("MAXIMUM", dirt, t.m("MAXIMUM", g, js))
    return t.bsdf(col, _rough(t, 0.4 if not inside else 0.5, dirt), 0.0, t.bump(h))


def _sheet_valleys(t, u, pitch, crest, valley):
    """(profile 0 … 1 with 1 on the crest, the distance from the nearest valley's middle) – ``maker_looks.profile``'s
    shape, with its distance kept for the screws. The pitch node carries ``PITCH_LABEL``."""
    half = t.n("ShaderNodeValue", _label=PITCH_LABEL)
    half.outputs[0].default_value = pitch
    hp = t.m("MULTIPLY", half.outputs[0], 0.5)
    d = t.m("PINGPONG", t.m("ADD", u, hp), hp)          # 0 at a valley's middle … pitch / 2 at a crest's
    slope = (pitch - crest - valley) / 2
    return t.rng(d, valley / 2, valley / 2 + slope, 0.0, 1.0, smooth=True), d


def r_trapezoid(t, lk, c, p, age):
    """Trapezoid sheet with upright ribs (35/207): the real profile in the bump, a shade per sheet and now and then one
    of another batch, a screw head in the valleys on every rail (in colour: the bump is costly), oil canning, a dent, dirt in the valleys and streaks."""
    u, v, _ = t.uv()
    inside = p.get("_inside", False)
    pitch = p["pitch"]
    prof, d = _sheet_valleys(t, u, pitch, p["crest"], p["valley"])
    sheet = t.m("FLOOR", t.m("DIVIDE", u, p["sheet"]))
    col = _shade(t, _inside_colour(c, inside), _cell(t, sheet, 0.0), 0.03)
    metal = 1.0 if tuple(c) == WL.NAMED["galvanised"] else metallic(c)
    dv = t.m("PINGPONG", t.m("ADD", v, RAILS / 2), RAILS / 2)               # 0 on a rail
    screw = _dot(t, d, dv, 0.0075)
    h = t.m("ADD", t.m("MULTIPLY", prof, p["depth"]), _sheet_relief(t, age, 0.4, 0.002, dents=not inside))
    col = t.mix(t.m("MULTIPLY", screw, 0.45), col, t.scale_col(col, 0.55))
    col, dirt = weather(t, col, age, top_streaks=False, inside=inside)
    if dirt is not None and not inside:
        col, g = _grime(t, col, age)
        dirt = t.m("MAXIMUM", dirt, g)
    if dirt is not None:
        # dirt gathers in the valleys and runs down them; below each screw a faint run of rust when old
        valley_dirt = t.m("MULTIPLY", t.m("SUBTRACT", 1.0, prof), t.m("MULTIPLY", dirt, 0.6))
        col = t.mix(valley_dirt, col, lin((0.25, 0.23, 0.2)))
        if age > 0.5 and not inside:
            below = t.m("PINGPONG", t.m("ADD", v, RAILS / 2), RAILS / 2)
            run = t.m("MULTIPLY", t.rng(d, 0.006, 0.002), t.rng(below, 0.35, 0.0))
            col = t.mix(t.m("MULTIPLY", run, 0.35 * age), col, lin((0.35, 0.22, 0.14)))
    return t.bsdf(col, _rough(t, 0.35, dirt, 0.4), metal, t.bump(h))


def r_corrugated(t, lk, c, p, age):
    """Corrugated sheet (18/76): galvanised – a fine spangle that fades with the distance, white rust in patches, rust
    at the foot when old – or painted. A shade per sheet, screws on the crests every rail."""
    u, v, _ = t.uv()
    inside = p.get("_inside", False)
    pitch = p["pitch"]
    wave = t.m("SINE", t.m("MULTIPLY", u, 6.2832 / pitch))
    h = t.m("MULTIPLY", wave, p["depth"] / 2)
    galv = tuple(c) == WL.NAMED["galvanised"]
    o = t.obj()
    sheet = t.m("FLOOR", t.m("DIVIDE", u, p["sheet"]))
    col = _shade(t, _inside_colour(c, inside), _cell(t, sheet, 0.0), 0.04 if galv else 0.03)
    dc = t.m("PINGPONG", t.m("ADD", u, pitch * 0.75), pitch / 2)             # 0 on a crest
    dv = t.m("PINGPONG", t.m("ADD", v, RAILS / 2), RAILS / 2)
    screw = _dot(t, dc, dv, 0.007)
    h = t.m("ADD", h, t.m("MULTIPLY", screw, 0.0015))
    if galv:
        sp = t.noise(o, SPANGLE, 1.0, 0.5)
        near = t.m("SUBTRACT", 1.0, far_fade(t, 0.025))                        # the spangle only where it is ~4 px+
        col = t.scale_col(col, t.m("ADD", 1.0, t.m("MULTIPLY", t.rng(sp, 0.25, 0.75, -0.09, 0.05), near)))
        wr = t.rng(t.noise(o, 0.9, 4.0, 0.6), 0.55, 0.75)                     # white rust in patches
        col = t.mix(t.m("MULTIPLY", wr, 0.15 + 0.5 * age), col, lin((0.74, 0.74, 0.72)))
        rough = t.m("ADD", t.rng(sp, 0.2, 0.8, 0.26, 0.42), t.m("MULTIPLY", wr, 0.25 * age))
        metal = 1.0
    else:
        rough, metal = 0.4, metallic(c)
    col, dirt = weather(t, col, age, top_streaks=False, inside=inside)
    if dirt is not None and not inside:
        col, g = _grime(t, col, age)
        dirt = t.m("MAXIMUM", dirt, g)
    if galv and age > 0.7 and not inside:                                       # red rust creeping up from the foot
        rust = t.m("MULTIPLY", t.rng(v, 0.6, 0.05, 0.0, 1.0, smooth=True), t.rng(wave, -0.2, -0.9))
        col = t.mix(t.m("MULTIPLY", rust, 0.6), col, lin((0.36, 0.20, 0.11)))
    if dirt is not None:
        rough = t.m("MULTIPLY_ADD", dirt, 0.3, rough)
    return t.bsdf(col, rough, metal, t.bump(h))


def r_brick(t, lk, c, p, age):
    """Brick in stretcher bond: courses and recessed joints in the bump, a tone per brick, uneven mortar, speckles; far
    away the brick-to-brick tone fades first and the joints last (``BRICK_FADE``); efflorescence low on an old wall."""
    _u, v, uvv = t.uv()
    o = t.obj()
    inside = p.get("_inside", False)
    w, h, j = p["brick"] + p["joint"], p["course"], p["joint"]
    base = _inside_colour(c, inside)
    mortar_c = lin((0.52, 0.50, 0.47))
    b = t.n("ShaderNodeTexBrick", Vector=uvv, Scale=1.0, **{"Mortar Size": j, "Mortar Smooth": 0.2,
                                                             "Brick Width": w, "Row Height": h, "Bias": 0.0},
            Color1=tuple(x * 0.74 for x in base), Color2=tuple(min(1.0, x * 1.2) for x in base),
            Mortar=mortar_c, _offset=0.5, _offset_frequency=2)
    mortar = b.outputs["Fac"]
    spk = t.noise(o, 55.0, 1.0, 0.6)                                           # speckles on the face, unevenness of the mortar
    far_tone = far_fade(t, BRICK_FADE[0])                                  # the pixel's foot, worked out once:
    foot = far_tone.node.inputs["Value"].links[0].from_socket                # both fades read it
    far_joint = t.rng(foot, BRICK_FADE[1] / 4, BRICK_FADE[1] / 2)
    mean = tuple(x * 0.97 for x in base)
    brick = t.mix(far_tone, b.outputs["Color"], mean)                          # each brick's tone, gone first
    brick = t.scale_col(brick, t.rng(spk, 0.3, 0.7, 0.88, 1.06))
    mort = t.scale_col(mortar_c, t.rng(spk, 0.2, 0.8, 0.82, 1.1))              # mortar not one grey
    mfac = t.m("MULTIPLY", mortar, t.m("SUBTRACT", 1.0, far_joint))
    col = t.mix(mfac, brick, mort)
    # beyond the joints' fade: the wall's mean with a share of mortar (it reads as brickwork, not paint)
    col = t.mix(t.m("MULTIPLY", far_joint, 0.24), col, mortar_c)
    col, dirt = weather(t, col, age, top_streaks=False, foot=1.2, inside=inside)
    if age > 0 and not inside:
        col, _g = _grime(t, col, age, streaks=0.6, band=0.8)                                                  # white salt low on the wall
        ef = t.m("MULTIPLY", t.rng(t.noise(o, 0.7, 4.0, 0.65), 0.6, 0.8), t.rng(v, 1.4, 0.2))
        col = t.mix(t.m("MULTIPLY", ef, 0.35 * age), col, lin((0.75, 0.73, 0.68)))
    hgt = t.m("MULTIPLY", t.m("SUBTRACT", 1.0, mfac), 0.006)                   # the joints 6 mm back
    return t.bsdf(col, t.rng(spk, 0.0, 1.0, 0.78, 0.95), 0.0, t.bump(hgt))


def r_block(t, lk, c, p, age):
    """Painted concrete blocks (440 x 215): the joints show through the paint as shallow grooves, the paint not one
    tone, scuffs and dirt at the foot."""
    _u, v, uvv = t.uv()
    o = t.obj()
    inside = p.get("_inside", False)
    base = _inside_colour(c, inside)
    b = t.n("ShaderNodeTexBrick", Vector=uvv, Scale=1.0, **{"Mortar Size": p["joint"], "Mortar Smooth": 0.4,
                                                             "Brick Width": p["block"] + p["joint"],
                                                             "Row Height": p["course"], "Bias": 0.0},
            Color1=base, Color2=tuple(x * 0.965 for x in base), Mortar=tuple(x * 0.9 for x in base),
            _offset=0.5, _offset_frequency=2)
    pores = t.noise(o, 120.0, 1.0, 0.5)
    col = t.scale_col(b.outputs["Color"], t.rng(pores, 0.3, 0.7, 0.95, 1.02))
    col, dirt = weather(t, col, age * 0.8, top_streaks=False, foot=0.6, inside=inside)
    hgt = t.m("MULTIPLY", t.m("SUBTRACT", 1.0, b.outputs["Fac"]), 0.003)
    return t.bsdf(col, _rough(t, 0.72, dirt, 0.15), 0.0, t.bump(hgt))


def r_concrete_panel(t, lk, c, p, age, plinth=False):
    """Precast concrete panels 3 m wide: each panel its own shade (warmer or cooler), mottle, small air holes, the
    formwork's tie holes, grey sealant in the open joints; on the plinth / dado: no joints, and inside a dark kerb."""
    u, v, _ = t.uv()
    o = t.obj()
    inside = p.get("_inside", False)
    base = _inside_colour(c, inside) if c else lin((0.60, 0.59, 0.56))
    panel_w = p.get("panel", 3.0)
    pid = t.m("FLOOR", t.m("DIVIDE", u, panel_w))
    r = _cell(t, pid, 0.0)
    col = t.scale_col(base, t.rng(r, 0.0, 1.0, 0.88, 1.07))
    warm = t.n("ShaderNodeCombineColor", Red=t.rng(r, 0.0, 1.0, 0.97, 1.03), Green=1.0,
               Blue=t.rng(r, 0.0, 1.0, 1.03, 0.96)).outputs[0]
    tint = t.n("ShaderNodeMix", _data_type="RGBA", _blend_type="MULTIPLY")
    tint.inputs[0].default_value = 1.0
    t.put(tint.inputs[6], col)
    t.put(tint.inputs[7], warm)
    col = tint.outputs[2]
    mott = t.noise(o, 0.9, 2.0, 0.62)
    col = t.scale_col(col, t.rng(mott, 0.3, 0.7, 0.86, 1.06))
    bug = t.rng(t.noise(o, 45.0, 0.0, 0.5), 0.72, 0.78)                       # small air holes
    col = t.mix(t.m("MULTIPLY", bug, 0.6), col, t.scale_col(base, 0.45))
    hgt = 0.0                                    # the air holes in colour only (a noise in the bump costs 3 x)
    if not plinth:
        d = t.m("PINGPONG", u, panel_w / 2)
        joint = t.rng(d, p["joint"] / 2, p["joint"] / 2 + 0.004, 1.0, 0.0)
        col = t.mix(joint, col, lin((0.22, 0.22, 0.22)))                       # grey sealant, a little glossy
        tie = p["tie"]
        du = t.m("PINGPONG", t.m("ADD", u, tie / 2), tie / 2)
        dv = t.m("PINGPONG", t.m("ADD", v, tie / 2), tie / 2)
        hole = _dot(t, du, dv, 0.014)
        col = t.mix(hole, col, t.scale_col(base, 0.55))
        hgt = t.m("MULTIPLY", t.m("ADD", t.m("MULTIPLY", joint, 0.012), t.m("MULTIPLY", hole, 0.004)), -1.0)
        rough = t.m("SUBTRACT", t.rng(mott, 0.0, 1.0, 0.8, 0.95), t.m("MULTIPLY", joint, 0.35))
    else:
        rough = t.rng(mott, 0.0, 1.0, 0.8, 0.95)
    col, dirt = weather(t, col, age, top_streaks=False, foot=0.9 if not plinth else 0.6, strength=1.2, inside=inside)
    if dirt is not None and not inside and not plinth:
        col, g = _grime(t, col, age, streaks=1.2)
        dirt = t.m("MAXIMUM", dirt, g)
    if plinth and inside:                                                       # the dado's dark kerb at the floor
        kerb = t.rng(v, KERB, KERB - 0.015, 0.0, 1.0)
        col = t.mix(kerb, col, t.scale_col(col, 0.35 + 0.15 * (1.0 - age)))
    elif plinth and age > 0.5:                                                  # green algae low on an old plinth
        alg = t.m("MULTIPLY", t.rng(v, 0.35, 0.0), t.rng(mott, 0.4, 0.7))
        col = t.mix(t.m("MULTIPLY", alg, 0.45 * age), col, lin((0.24, 0.27, 0.18)))
    return t.bsdf(col, _rough(t, rough, dirt, 0.05), 0.0, t.bump(hgt) if not isinstance(hgt, float) else None)


def r_concrete_plinth(t, lk, c, p, age):
    return r_concrete_panel(t, lk, c, {"panel": 6.0, "_inside": p.get("_inside", False)}, age, plinth=True)


def r_timber(t, lk, c, p, age):
    """Upright stained boards with open gaps: a shade per board, grain, the stain greying with age, dark at the foot."""
    u, v, _ = t.uv()
    inside = p.get("_inside", False)
    board = t.m("FLOOR", t.m("DIVIDE", u, p["board"]))
    col = _shade(t, lin(c), _cell(t, board, 0.0), 0.15)
    grain = t.n("ShaderNodeTexWave", Vector=t.vec(t.m("ADD", u, t.m("MULTIPLY", board, 3.7)), t.m("MULTIPLY", v, 0.05)),
                _wave_type="BANDS", _bands_direction="X", Scale=40.0, Distortion=4.0, Detail=3.0).outputs["Fac"]
    col = t.scale_col(col, t.rng(grain, 0.0, 1.0, 0.85, 1.05))
    if age > 0 and not inside:                                                  # weathered timber turns silver-grey
        grey = t.rng(t.noise(t.obj(), 1.2, 2.0, 0.5), 0.3, 0.7, 0.15, 0.45)
        col = t.mix(t.m("MULTIPLY", grey, age), col, lin((0.42, 0.40, 0.37)))
    d = t.m("PINGPONG", u, p["board"] / 2)
    gap = t.rng(d, p["gap"] / 2, p["gap"] / 2 + 0.003, 1.0, 0.0)
    col = t.mix(gap, col, lin((0.03, 0.025, 0.02)))
    col, dirt = weather(t, col, age, foot=0.5, inside=inside)
    return t.bsdf(col, 0.8, 0.0, t.bump(t.m("ADD", t.m("MULTIPLY", gap, -0.006), t.m("MULTIPLY", grain, 0.0008))))


def r_flashing(t, lk, c, p, age):
    """Flashings, reveals, the corner trims and the plinth drip: folded sheet in the cladding's colour, a little
    waviness, the dirt of its weather."""
    col, dirt = weather(t, lin(c), age * 0.6, foot=0.2, inside=p.get("_inside", False))
    return t.bsdf(col, _rough(t, 0.35, dirt, 0.3), metallic(c), t.bump(oil_canning(t, 2.0, 0.0006)))


RECIPES = {
    "sandwich": r_sandwich, "trapezoid": r_trapezoid, "corrugated": r_corrugated, "brick": r_brick,
    "block": r_block, "concrete_panel": r_concrete_panel, "concrete_plinth": r_concrete_plinth, "timber": r_timber,
    "flashing": r_flashing,
}
