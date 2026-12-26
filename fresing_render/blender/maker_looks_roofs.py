"""Workshop looks, family "roofs" (task 0621a: stubs; task 0621c: the real recipes) – the roofs: trapezoid and
corrugated sheet on a roof, roof sandwich panels (the trapezoid recipe with their own numbers), bitumen, corrugated
fibre cement, the liners seen from inside, the opal roof lights and the gutters with their downpipes.

One owner per file (0585 rules): only 0621c changes this module. ``RECIPES`` = {recipe id: f(t, look, colour, numbers,
age) -> shader socket}; ``maker_looks.recipes()`` gathers the four families. The shared pieces (``T``, ``profile``,
``far_fade``, ``lin``) are in ``maker_looks``.

**The roof's own coordinates** (``core/workshop.py``): u runs along the ridge, v up the slope in metres from the eaves
(v = 0 at the gutter, both slopes); a flat roof: u along the room's first side, v across it. So a recipe knows where
the water runs (down v), where it gathers (the valleys, the eaves) and where the sun bleaches (the whole top face).

What makes a roof look real (DESIGN §4.2 and the owner's bar "must look real"), in every recipe below:
- **the real profile** (35/207 trapezoid, 18/76 corrugated, 51/177 fibre cement) as a bump, faded out where a rib is
  under a few pixels (``far_fade``) so a drone view shows tone, not shimmer;
- **sheets** each a shade of their own, the side laps a line, the fixings a row of dots on every purlin (near only);
- **weather** (New · Used · Old = ``age`` 0.15 / 0.55 / 1.0): the paint chalks lighter in the sun, dirt runs down the
  valleys and gathers in a band at the eaves, moss / lichen there on an old roof, big slow patches over the roof;
- **inside** the liner is a little dark and grey (white 0.70–0.75, not 0.80+), dust lies on its lower ribs.

Cost: no images; every recipe ≤ 4 noises and at most one bump whose height is the profile alone (Cycles works a
bump's height out three times – the far fade goes into its strength); the camera-ray gate (``maker_looks.GATE``) keeps
the bounces on the plain colour. The roof light is ungated (it lets the daylight in) and stays cheap: one noise, no bump texture.
"""

from __future__ import annotations

from ..core import workshop_looks as WL
from .maker_looks import far_fade, lin, metallic, profile

PURLIN = 1.8                 # m between the purlins up the slope: a row of fixings on each (DESIGN §3.3)
FIX_R = 0.009                # a fixing's washer, radius in m
DIRT = (0.24, 0.22, 0.19)    # the dirt that runs down a roof (sRGB)
MOSS = (0.20, 0.24, 0.11)    # moss in the valleys at the eaves (sRGB)
LICHEN = (0.60, 0.60, 0.46)  # pale lichen spots on an old roof (sRGB)
CHALK = 0.06                 # how much lighter the paint is where the sun bleached it, at age 1
LINER_WHITE = 0.74           # the liner's white seen from inside (sRGB of RAL 9010 ~0.95 times this / its own)


def _galvanised(c) -> bool:
    return tuple(round(x, 3) for x in c[:3]) == tuple(round(x, 3) for x in WL.NAMED["galvanised"])


def fixings(t, u, v, pitch, along_valley=True):
    """0 … 1: a row of washers on every purlin, one per rib (in the valley, where a roof sheet is screwed)."""
    du = t.m("PINGPONG", t.m("ADD", u, pitch / 2) if along_valley else u, pitch / 2)
    dv = t.m("PINGPONG", t.m("SUBTRACT", v, PURLIN * 0.5), PURLIN / 2)
    r = t.n("ShaderNodeVectorMath", _operation="LENGTH")
    t.put(r.inputs[0], t.vec(du, dv))
    return t.rng(r.outputs["Value"], FIX_R * 0.7, FIX_R, 1.0, 0.0)


def roof_weather(t, col, age, valley=None, eaves=True, chalk=True):
    """The weather of a roof's top face: sun-bleached paint (lighter), big slow patches, dirt that runs down the
    valleys (``valley`` = 0 … 1, 1 in a valley) and gathers in a band at the eaves (v small), moss / lichen there when
    old. Returns (colour, dirt 0 … 1 for the roughness)."""
    u, v, _ = t.uv()
    o = t.obj()
    a = age
    big = t.noise(o, 0.05, 1.0, 0.5)                                   # slow patches over the whole roof
    col = t.scale_col(col, t.rng(big, 0.3, 0.7, 1.0 - 0.10 * a, 1.0 + 0.04 * a))
    if chalk:                                                          # chalking: the sun bleaches the paint
        col = t.mix(t.m("MULTIPLY", t.rng(big, 0.2, 0.8, 0.6, 1.0), CHALK * a), col, lin((0.78, 0.78, 0.76)))
    # runs down the slope: noise stretched along v, strongest in the valleys and towards the eaves
    st = t.noise(t.vec(t.m("MULTIPLY", u, 4.0), t.m("MULTIPLY", v, 0.15)), 1.0, 1.0, 0.5)
    run = t.rng(st, 0.5, 0.75)
    if valley is not None:
        run = t.m("MULTIPLY", run, t.m("MULTIPLY_ADD", valley, 0.8, 0.2))
    dirt = t.m("MULTIPLY", run, 0.4 * a)
    if eaves:                                                          # the band at the eaves: water slows, dirt stays
        band = t.m("MULTIPLY", t.rng(v, 1.6, 0.05, 0.0, 1.0, smooth=True), t.rng(st, 0.25, 0.6, 0.4, 1.0))
        if valley is not None:
            band = t.m("MULTIPLY", band, t.m("MULTIPLY_ADD", valley, 0.6, 0.4))
        dirt = t.m("ADD", dirt, t.m("MULTIPLY", band, 0.7 * a))
    dirt = t.m("MINIMUM", dirt, 1.0)
    col = t.mix(dirt, col, lin(DIRT))
    if eaves and a > 0.5:                                              # moss in the dirt band (old only)
        moss = t.m("MULTIPLY", t.rng(v, 0.9, 0.0, 0.0, 1.0, smooth=True), t.rng(big, 0.45, 0.65))
        if valley is not None:
            moss = t.m("MULTIPLY", moss, valley)
        col = t.mix(t.m("MULTIPLY", moss, 0.9 * (a - 0.5) * 2.0), col, lin(MOSS))
    return col, dirt


def _sheet_tone(t, col, u, width, spread=0.035):
    sheet = t.m("FLOOR", t.m("DIVIDE", u, width))
    return t.scale_col(col, t.rng(t.white(sheet), 0.0, 1.0, 1.0 - spread, 1.0 + spread))


def r_roof_trapezoid(t, lk, c, p, age):
    """Trapezoid sheet / roof sandwich panels on a roof: the profile across the slope, sheets each a shade of their
    own, a row of fixings on every purlin, dirt down the valleys, a band at the eaves, chalked paint."""
    u, v, _ = t.uv()
    pitch, depth = p["pitch"], p["depth"]
    prof = profile(t, u, pitch, p["crest"], p["valley"])
    far = far_fade(t, pitch)
    near = t.m("SUBTRACT", 1.0, far)
    fx = t.m("MULTIPLY", fixings(t, u, v, pitch), near)
    # the bump's height is the profile alone (Cycles works a bump's height out three times): the far fade goes into
    # its strength, the fixings are drawn in colour only (they are 2 px at most from a drone)
    h = t.m("MULTIPLY", prof, depth)
    col = _sheet_tone(t, lin(c), u, p["sheet"])
    col, dirt = roof_weather(t, col, age, valley=t.m("SUBTRACT", 1.0, prof))
    # the washers: a darker ring, their own little rust stain under them when old
    col = t.mix(t.m("MULTIPLY", fx, 0.6), col, t.scale_col(lin(c), 0.55))
    metal = 1.0 if _galvanised(c) else metallic(c)
    rough = t.m("MULTIPLY_ADD", dirt, 0.3, 0.42 + 0.15 * age)         # chalked paint is duller
    return t.bsdf(col, rough, metal, t.bump(h, strength=near))


def r_roof_corrugated(t, lk, c, p, age):
    """Corrugated sheet on a roof: the sine profile, galvanised spangle that fades with distance (a mottle, never a
    pattern), white rust in patches and rust at the laps and fixings on an old roof; painted: chalked paint."""
    u, v, _ = t.uv()
    o = t.obj()
    pitch = p["pitch"]
    wave = t.m("SINE", t.m("MULTIPLY", u, 6.2832 / pitch))
    far = far_fade(t, pitch)
    near = t.m("SUBTRACT", 1.0, far)
    fx = t.m("MULTIPLY", fixings(t, u, v, pitch, along_valley=False), near)
    h = t.m("MULTIPLY", wave, p["depth"] / 2)
    valley = t.rng(wave, 0.2, -0.8)
    galv = _galvanised(c)
    col = _sheet_tone(t, lin(c), u, p.get("sheet", 0.838), 0.05 if galv else 0.03)
    if galv:
        sp = t.noise(o, 70.0, 1.0, 0.5)                                # spangle ~1 cm, gone where it is sub-pixel
        sp_amt = t.m("MULTIPLY", t.m("SUBTRACT", 1.0, far_fade(t, 0.02)), t.rng(sp, 0.3, 0.7, -1.0, 1.0))
        col = t.scale_col(col, t.m("MULTIPLY_ADD", sp_amt, 0.08, 1.0))
        wr = t.rng(t.noise(o, 0.7, 3.0, 0.6), 0.5, 0.75)               # white rust: dull pale patches
        col = t.mix(t.m("MULTIPLY", wr, 0.7 * age), col, lin((0.74, 0.74, 0.71)))
        col, dirt = roof_weather(t, col, age, valley=valley, chalk=False)
        if age > 0.5:                                                  # red rust where water stands: laps, eaves
            rust = t.m("MULTIPLY", t.rng(v, 0.6, 0.0, 0.0, 1.0, smooth=True), t.rng(wr, 0.1, 0.9, 0.3, 1.0))
            rust = t.m("MAXIMUM", rust, fx)
            col = t.mix(t.m("MULTIPLY", rust, (age - 0.5) * 1.4), col, lin((0.38, 0.20, 0.10)))
        # zinc dulls with age: a new sheet mirrors the sky, a used one a soft sheen, an old one a matt grey patina
        rough = t.m("MULTIPLY_ADD", t.m("MAXIMUM", dirt, t.m("MULTIPLY", wr, age)), 0.35, 0.32 + 0.4 * age)
        metal = t.m("SUBTRACT", 1.0 - 0.3 * age, t.m("MULTIPLY", t.m("MAXIMUM", dirt, wr), 0.6))
        return t.bsdf(col, rough, 0.0, t.bump(h, strength=near), Metallic=metal)
    col, dirt = roof_weather(t, col, age, valley=valley)
    col = t.mix(t.m("MULTIPLY", fx, 0.6), col, t.scale_col(lin(c), 0.55))
    return t.bsdf(col, t.m("MULTIPLY_ADD", dirt, 0.3, 0.42 + 0.15 * age), metallic(c), t.bump(h, strength=near))


def r_bitumen(t, lk, c, p, age):
    """Bitumen sheets on a flat roof: 1 m rolls with their welded laps (a raised bead), mineral granules, the light
    rings of dried puddles, darker repair patches on an old roof."""
    u, v, _ = t.uv()
    o = t.obj()
    roll = p.get("roll", 1.0)
    row = t.m("FLOOR", t.m("DIVIDE", v, roll))
    col = t.scale_col(lin(c), t.rng(t.white(row), 0.0, 1.0, 0.88, 1.10))
    far = far_fade(t, 0.01)
    gran = t.noise(o, 260.0, 1.0, 0.5)                                 # granules, a grey speckle near only
    col = t.scale_col(col, t.m("MULTIPLY_ADD", t.m("SUBTRACT", 1.0, far), t.rng(gran, 0.3, 0.7, -0.18, 0.18), 1.0))
    d = t.m("PINGPONG", v, roll / 2)                                   # 0 at a lap
    lap = t.rng(d, 0.0, 0.012, 1.0, 0.0)
    bead = t.rng(d, 0.01, 0.025, 1.0, 0.0)                             # the bitumen that bled out of the weld
    col = t.mix(t.m("MULTIPLY", bead, 0.8), col, t.scale_col(lin(c), 0.55))
    big = t.noise(o, 0.12, 3.0, 0.6)
    pond = t.rng(big, 0.58, 0.68)                                      # dried puddles: lighter, smoother, a dirty rim
    rim = t.m("SUBTRACT", t.rng(big, 0.55, 0.6), pond)
    col = t.mix(t.m("MULTIPLY", pond, 0.75 * max(age, 0.2)), col, lin((0.37, 0.36, 0.34)))
    col = t.mix(t.m("MULTIPLY", t.m("MAXIMUM", rim, 0.0), 0.8 * age), col, lin((0.18, 0.16, 0.13)))
    if age > 0.5:                                                      # repairs: a newer, blacker piece here and there
        cell = t.white(t.m("ADD", t.m("FLOOR", t.m("DIVIDE", u, 2.3)), t.m("MULTIPLY", row, 37.0)))
        patch = t.m("MULTIPLY", t.m("GREATER_THAN", cell, 0.93), t.rng(t.m("FRACT", t.m("DIVIDE", u, 2.3)), 0.15, 0.2))
        patch = t.m("MULTIPLY", patch, t.rng(t.m("FRACT", t.m("DIVIDE", u, 2.3)), 0.75, 0.7))
        col = t.mix(patch, col, lin((0.10, 0.10, 0.11)))
    # the bump: the laps' beads and the sheets' slow waves (never quite flat); the granules are colour only
    hgt = t.m("ADD", t.m("MULTIPLY", t.m("MAXIMUM", lap, bead), 0.004), t.m("MULTIPLY", t.noise(o, 1.5, 1.0, 0.5), 0.004))
    return t.bsdf(col, t.rng(pond, 0.0, 1.0, 0.88, 0.62), 0.0, t.bump(hgt))


def r_fibre_cement(t, lk, c, p, age):
    """Corrugated fibre cement: the big sine, sheets 1.1 m wide and 2.5 m long with their laps, a mottled grey, lichen
    spots, moss in the troughs at the eaves and along the end laps."""
    u, v, _ = t.uv()
    o = t.obj()
    pitch = p["pitch"]
    wave = t.m("SINE", t.m("MULTIPLY", u, 6.2832 / pitch))
    far = far_fade(t, pitch)
    near = t.m("SUBTRACT", 1.0, far)
    trough = t.rng(wave, 0.2, -0.8)
    end = t.rng(t.m("PINGPONG", t.m("SUBTRACT", v, 0.02), 1.25), 0.0, 0.03, 1.0, 0.0)   # an end lap every 2.5 m
    h = t.m("ADD", t.m("MULTIPLY", wave, p["depth"] / 2), t.m("MULTIPLY", end, 0.006))
    col = _sheet_tone(t, lin(c), u, p.get("sheet", 1.097), 0.05)
    mott = t.noise(o, 1.2, 5.0, 0.65)
    col = t.scale_col(col, t.rng(mott, 0.3, 0.7, 1.0 - 0.3 * max(age, 0.3), 1.0 - 0.08 * age))   # darkens with age
    col = t.mix(t.m("MULTIPLY", end, 0.6), col, t.scale_col(lin(c), 0.62))           # the lap's shadow line
    li = t.rng(t.noise(o, 3.5, 4.0, 0.7), 0.6, 0.65)                   # lichen: pale spots
    col = t.mix(t.m("MULTIPLY", li, 0.85 * age), col, lin(LICHEN))
    # moss: in the troughs, towards the eaves and along each end lap, where the water stays
    wet = t.m("MAXIMUM", t.rng(v, 2.0, 0.0, 0.0, 1.0, smooth=True), t.m("MULTIPLY", end, 0.7))
    moss = t.m("MULTIPLY", t.m("MULTIPLY", wet, t.m("MULTIPLY_ADD", trough, 0.7, 0.3)), t.rng(mott, 0.4, 0.65))
    col = t.mix(t.m("MULTIPLY", moss, 0.95 * age), col, lin(MOSS))
    st = t.noise(t.vec(t.m("MULTIPLY", u, 5.0), t.m("MULTIPLY", v, 0.2)), 1.0, 2.0, 0.55)   # black streaks down
    col = t.mix(t.m("MULTIPLY", t.rng(st, 0.5, 0.72), 0.6 * age), col, lin((0.16, 0.16, 0.15)))
    return t.bsdf(col, 0.9, 0.0, t.bump(h, strength=near))


def liner_colour(c) -> tuple:
    """The liner's colour as it reads inside (sRGB): a white no lighter than ``LINER_WHITE`` (DESIGN §4.2 item 2: inside
    too bright and white), a darker colour as it is."""
    top = max(c[:3])
    return tuple(x * LINER_WHITE / top for x in c[:3]) if top > LINER_WHITE else tuple(c[:3])


def r_roof_liner(t, lk, c, p, age):
    """The roof seen from inside: the liner's (or steel deck's) profile, a little grey (white 0.70–0.75), sheets a
    shade of their own, the purlin lines and dust that settled on the lower ribs."""
    u, v, _ = t.uv()
    pitch = p.get("pitch", 0.207)
    prof = profile(t, u, pitch, 0.04, pitch * 0.45)
    far = far_fade(t, pitch)
    h = t.m("MULTIPLY", prof, 0.035)
    base = liner_colour(c)
    col = _sheet_tone(t, lin(base), u, 1.0, 0.025)
    # the purlins' shadow lines (seen from below the liner shows where it is screwed): a soft darker band
    pur = t.rng(t.m("PINGPONG", t.m("SUBTRACT", v, PURLIN * 0.5), PURLIN / 2), 0.0, 0.06, 1.0, 0.0)
    col = t.mix(t.m("MULTIPLY", pur, 0.25), col, t.scale_col(lin(base), 0.7))
    # dust and soot: on the ribs that hang lowest, more where the roof is low (near the eaves), patchy
    dust = t.m("MULTIPLY", t.m("MULTIPLY", prof, t.rng(v, 0.0, 6.0, 1.0, 0.4)),
               t.rng(t.noise(t.obj(), 0.3, 2.0, 0.5), 0.3, 0.7, 0.3, 1.0))
    col = t.mix(t.m("MULTIPLY", dust, 0.35 * max(age, 0.15)), col, lin((0.50, 0.48, 0.44)))
    return t.bsdf(col, 0.5, 0.0, t.bump(h, strength=t.m("SUBTRACT", 1.0, far)))


def r_rooflight(t, lk, c, p, age):
    """Opal polycarbonate in the roof's profile: light and milky from inside, lets daylight in (shadow and diffuse rays
    pass, tinted) – kept cheap: ungated, one noise, no image. Dirt and algae on the outer face (more towards the eaves)
    dim it from inside and grey it from outside; the glazing bars every sheet width a dark line."""
    u, v, _ = t.uv()
    pitch = p.get("pitch", 0.25)
    ribs = profile(t, u, pitch, pitch * 0.2, pitch * 0.45)
    bar = t.rng(t.m("PINGPONG", u, 0.5), 0.0, 0.025, 1.0, 0.0)        # a joining bar every 1 m
    dirt = t.m("MULTIPLY", t.rng(t.noise(t.obj(), 0.8, 2.0, 0.6), 0.3, 0.75, 0.2, 1.0),
               t.m("MULTIPLY_ADD", t.rng(v, 0.0, 4.0, 1.0, 0.35), 0.8 * age, 0.0))
    dirt = t.m("MINIMUM", t.m("ADD", dirt, t.m("MULTIPLY", t.m("SUBTRACT", 1.0, ribs), 0.15 * age)), 0.85)
    milky_col = t.mix(dirt, lin((0.86, 0.87, 0.83)), lin((0.46, 0.47, 0.40)))
    milky = t.n("ShaderNodeBsdfTranslucent", Color=milky_col).outputs[0]
    surf_col = t.mix(bar, t.mix(dirt, lin((0.78, 0.79, 0.76)), lin((0.42, 0.43, 0.38))), lin((0.30, 0.31, 0.32)))
    surf = t.bsdf(surf_col, t.m("MULTIPLY_ADD", dirt, 0.4, 0.25), 0.0,
                  t.bump(t.m("MULTIPLY", ribs, 0.03)))
    mixed = t.mix_shader(t.m("MULTIPLY", t.m("SUBTRACT", 1.0, bar), 0.5), surf, milky)
    clear_col = t.mix(t.m("MAXIMUM", dirt, bar), lin((0.62, 0.63, 0.60)), lin((0.20, 0.20, 0.18)))
    clear = t.n("ShaderNodeBsdfTransparent", Color=clear_col).outputs[0]
    ls = t.n("ShaderNodeLightPath")
    through = t.m("MAXIMUM", ls.outputs["Is Shadow Ray"], ls.outputs["Is Diffuse Ray"])
    return t.mix_shader(through, mixed, clear)


def r_gutter(t, lk, c, p, age):
    """Gutters and downpipes: the roof's colour (or plain aluminium-grey), a soft sheen, dirt that runs down from the
    seams and gathers on the underside, white bloom on an old one."""
    o = t.obj()
    geo = t.n("ShaderNodeNewGeometry")
    nz = t.n("ShaderNodeSeparateXYZ", Vector=geo.outputs["Normal"]).outputs["Z"]
    st = t.noise(t.vec(t.m("MULTIPLY", t.n("ShaderNodeSeparateXYZ", Vector=o).outputs["X"], 3.0),
                       t.m("MULTIPLY", t.n("ShaderNodeSeparateXYZ", Vector=o).outputs["Y"], 3.0),
                       t.m("MULTIPLY", t.n("ShaderNodeSeparateXYZ", Vector=o).outputs["Z"], 0.4)), 1.0, 2.0, 0.55)
    dirt = t.m("MULTIPLY", t.m("ADD", t.rng(st, 0.45, 0.75), t.rng(nz, 0.0, -1.0, 0.0, 0.6)), 0.6 * age)
    dirt = t.m("MINIMUM", dirt, 1.0)
    col = t.mix(dirt, lin(c), lin(DIRT))
    col = t.mix(t.m("MULTIPLY", t.rng(st, 0.2, 0.35, 1.0, 0.0), 0.25 * age), col, lin((0.80, 0.80, 0.78)))
    metal = 1.0 if _galvanised(c) else metallic(c)
    return t.bsdf(col, t.m("MULTIPLY_ADD", dirt, 0.35, 0.32), metal)            # small on screen: no bump


RECIPES = {
    "roof_trapezoid": r_roof_trapezoid, "roof_corrugated": r_roof_corrugated, "bitumen": r_bitumen,
    "fibre_cement": r_fibre_cement, "roof_liner": r_roof_liner, "rooflight": r_rooflight, "gutter": r_gutter,
}
