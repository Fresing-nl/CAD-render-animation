"""Workshop looks, family "openings" (task 0621a: stubs; task 0621d: the real looks) – the openings, columns and
lamps: steel doors, roller door slats, sectional panels, powder-coated frames / columns / lamp housings, glass,
galvanised hardware and plates, the lamps' glow.

One owner per file (0585 rules): only 0621d changes this module. ``RECIPES`` = {recipe id: f(t, look, colour, numbers,
age) -> shader socket}; ``maker_looks.recipes()`` gathers the four families. The shared pieces (``T``, ``weather``,
``far_fade``, ``lin``, ``metallic``) are in ``maker_looks``.

**Where a pattern is drawn.** A leaf moves (task 0622a: hinged leaves and the roller's bottom bar by their joints, a
roller curtain and sectional panels by Geometry Nodes that bend them round the roll / along the track). So a leaf's
pattern is drawn on its **UVs** (metres, ``v`` = up the leaf: the slats, the ribs, the foot's dirt), never on the
object's coordinates, which stay where the curtain was. A sectional panel's ribs count from the panel's own lower edge:
the moving door writes it on every point (``SECTION_LOW`` = ``fr_s0``, ``core/workshop_doors._sectional``); without it
(0618's still leaf) they count from the door's sill. Frames, columns, hardware and lamps never bend: their dirt reads
the object's height (``_height``), which is the floor's in the workshop and the sill's on a door.

**Far away** a groove or a rib finer than a few pixels would flicker (moiré): ``maker_looks.far_fade`` fades it to its
mean darkness and drops its relief. **The time rule** (≤ 1.3 x the plain colours): no images, at most two noises and
one bump per look; the camera-ray gate of ``maker_looks.material`` gives bounces the plain colour.
"""

from __future__ import annotations

from .maker_looks import far_fade, lin, metallic, weather

SECTION_LOW = "fr_s0"      # a sectional panel's lower edge on the moving door's points (core/workshop_doors._sectional)


# ----------------------------------------------------------------------------------------------------------------------
# small pieces of this family
# ----------------------------------------------------------------------------------------------------------------------

def _uvec(t, sx=1.0, sy=1.0):
    """The UV in metres as a vector for a noise (rides with a moving leaf), stretched by (sx, sy)."""
    u, v, _ = t.uv()
    return t.vec(t.m("MULTIPLY", u, sx), t.m("MULTIPLY", v, sy))


def _height(t):
    """Height over the object's floor (z of the object's coordinates): the workshop's floor, a door's sill."""
    return t.n("ShaderNodeSeparateXYZ", Vector=t.obj()).outputs["Z"]


def _groove(t, d, half, depth):
    """A V-groove ``half`` wide on each side of d = 0 (d = distance in metres): (relief in metres ≤ 0, 0 … 1 in it)."""
    inside = t.rng(d, half, 0.0, 0.0, 1.0, smooth=True)
    return t.m("MULTIPLY", inside, -depth), inside


def _darken(t, col, amount):
    """A colour darkened by ``amount`` (0 … 1 socket) – the shade in a groove the eye reads as depth."""
    return t.scale_col(col, t.m("SUBTRACT", 1.0, amount))


def _scuffs(t, col, age, top=0.35, strength=1.0, coord=None):
    """Dark rubber and boot scuffs low on a leaf (``v`` < ``top`` m): short horizontal smears, more with age."""
    if age <= 0:
        return col, None
    u, v, _ = t.uv()
    coord = coord if coord is not None else _uvec(t, 2.5, 22.0)
    n = t.noise(coord, 1.0, 2.0, 0.55)
    low = t.rng(v, top, 0.02, 0.0, 1.0, smooth=True)
    s = t.m("MULTIPLY", t.m("MULTIPLY", t.rng(n, 0.62, 0.72), low), min(1.0, 0.75 * age * strength))
    return t.mix(s, col, lin((0.10, 0.095, 0.09))), s


def _rough(t, base, dirt, more=0.25):
    """The roughness: the paint's own, rougher where it is dirty."""
    return base if dirt is None else t.m("ADD", base, t.m("MULTIPLY", dirt, more))


# ----------------------------------------------------------------------------------------------------------------------
# the leaves
# ----------------------------------------------------------------------------------------------------------------------

def r_door_steel(t, lk, c, p, age):
    """A painted steel door or gate leaf: flat sheet in powder coat (a little orange peel, satin), the slow waviness
    of thin sheet in the reflections, a darker, scuffed foot, a faint grimy band where hands push it."""
    u, v, _ = t.uv()
    col = lin(c)
    col, dirt = weather(t, col, age * 0.55, top_streaks=False, foot=0.45, inside=True)
    col, sc = _scuffs(t, col, age)
    # hands: a faint darker band at handle height (0.9 … 1.25 m), patchy
    hand = t.m("MULTIPLY", t.rng(t.m("ABSOLUTE", t.m("SUBTRACT", v, 1.07)), 0.2, 0.05, 0.0, 1.0, smooth=True),
               t.rng(t.noise(_uvec(t, 3.0, 3.0), 1.0, 2.0, 0.5), 0.4, 0.7, 0.0, 0.35 * age))
    col = _darken(t, col, hand)
    wav = t.m("MULTIPLY", t.noise(_uvec(t, 0.9, 0.5), 1.0, 1.0, 0.4), 0.0012)        # thin sheet, oil canning
    peel = t.m("MULTIPLY", t.noise(_uvec(t, 90.0, 90.0), 1.0, 1.0, 0.5), 0.00025)    # powder coat's orange peel
    rough = _rough(t, t.m("ADD", 0.36, t.m("MULTIPLY", hand, 0.3)), dirt)
    return t.bsdf(col, rough, metallic(c), t.bump(t.m("ADD", wav, peel)))


def r_roller(t, lk, c, p, age):
    """Roller door slats (``slat`` m high, 100 mm): each slat bulges a little and hangs in the next by a hinge –
    a dark groove at every joint and a fine bead in the slat's middle; each slat a touch another tone (rolled from
    another coil); the joints' shade stays as a mean darkness far away, their relief goes."""
    u, v, _ = t.uv()
    pitch = float(p.get("slat", 0.1))
    d = t.m("PINGPONG", v, pitch / 2)                      # 0 at a joint … pitch / 2 in the slat's middle
    joint_h, joint = _groove(t, d, 0.009, 0.004)
    bead_h, bead = _groove(t, t.m("ABSOLUTE", t.m("SUBTRACT", d, pitch / 2)), 0.0025, 0.0008)
    bulge = t.m("MULTIPLY", t.rng(d, 0.0, pitch / 2, 0.0, 1.0, smooth=True), 0.0025)
    far = far_fade(t, pitch * 0.25)
    near = t.m("SUBTRACT", 1.0, far)
    h = t.m("MULTIPLY", t.m("ADD", t.m("ADD", joint_h, bead_h), bulge), near)
    shade = t.m("ADD", t.m("MULTIPLY", t.m("ADD", t.m("MULTIPLY", joint, 0.55), t.m("MULTIPLY", bead, 0.15)), near),
                t.m("MULTIPLY", far, 0.09))           # far: the grooves' mean shade over a slat
    tone = t.rng(t.white(t.m("FLOOR", t.m("DIVIDE", v, pitch))), 0.0, 1.0, 0.965, 1.03)
    col = _darken(t, t.scale_col(lin(c), tone), shade)
    col, dirt = weather(t, col, age * 0.7, top_streaks=False, foot=0.6, inside=True)
    col, sc = _scuffs(t, col, age * 0.6, top=0.25)
    rough = _rough(t, t.m("ADD", 0.32, t.m("MULTIPLY", joint, 0.2)), dirt)
    return t.bsdf(col, rough, metallic(c), t.bump(h))


def r_sectional(t, lk, c, p, age):
    """Sectional door panels: insulated steel with a stucco-embossed face and shallow ribs every ``rib`` m from each
    panel's lower edge (the panels' joints are the moving door's own gaps); a darker line along the panel's edges where
    dirt sits, a dirty foot."""
    u, v, _ = t.uv()
    rib = float(p.get("rib", 0.125))
    low = t.n("ShaderNodeAttribute", _attribute_type="GEOMETRY", _attribute_name=SECTION_LOW).outputs["Fac"]
    local = t.m("SUBTRACT", v, low)                        # metres up from the panel's lower edge
    d = t.m("PINGPONG", local, rib / 2)
    rib_h, in_rib = _groove(t, d, 0.006, 0.0015)
    far = far_fade(t, rib * 0.3)
    near = t.m("SUBTRACT", 1.0, far)
    stucco = t.m("MULTIPLY", t.noise(_uvec(t, 140.0, 140.0), 1.0, 2.0, 0.65), 0.00035)
    h = t.m("ADD", t.m("MULTIPLY", rib_h, near), t.m("MULTIPLY", stucco, near))
    shade = t.m("ADD", t.m("MULTIPLY", in_rib, t.m("MULTIPLY", near, 0.3)), t.m("MULTIPLY", far, 0.035))
    edge = t.m("MULTIPLY", t.rng(local, 0.03, 0.0, 0.0, 1.0, smooth=True), 0.25 * max(age, 0.15))
    col = _darken(t, lin(c), t.m("ADD", shade, edge))
    col, dirt = weather(t, col, age * 0.6, top_streaks=False, foot=0.5, inside=True)
    col, sc = _scuffs(t, col, age * 0.5, top=0.3)
    return t.bsdf(col, _rough(t, 0.48, dirt), 0.0, t.bump(h))


# ----------------------------------------------------------------------------------------------------------------------
# frames, columns, lamp housings (powder coat) and galvanised steel
# ----------------------------------------------------------------------------------------------------------------------

def r_powder(t, lk, c, p, age):
    """Powder coat on aluminium frames, steel columns and lamp housings: satin with a little orange peel; a column's
    foot gets the knocks of trolleys and pallets (chips down to the dark primer, dirt); a lamp housing collects dust on
    what faces up; a frame's paint is a touch uneven."""
    o = t.obj()
    col = lin(c)
    met = metallic(c)
    peel = t.m("MULTIPLY", t.noise(o, 85.0, 1.0, 0.5), 0.0003)
    if lk.id == "column":
        z = _height(t)
        n = t.noise(o, 6.0, 3.0, 0.65)
        low = t.rng(z, 1.1, 0.1, 0.0, 1.0, smooth=True)                       # knocks: below ~1 m
        edge = 0.66 - 0.06 * age
        chip = t.m("MULTIPLY", t.rng(n, edge, edge + 0.02), t.m("MULTIPLY", low, min(1.0, 0.4 + age)))
        col = t.mix(t.m("MULTIPLY", t.rng(z, 0.45, 0.0, 0.0, 0.7 * age, smooth=True), t.rng(n, 0.3, 0.7, 0.5, 1.0)),
                    col, lin((0.30, 0.27, 0.23)))                             # dirt at the foot
        col = t.mix(chip, col, lin((0.17, 0.16, 0.16)))                       # chipped to the primer
        rough = t.m("ADD", 0.42, t.m("MULTIPLY", chip, 0.35))
        h = t.m("ADD", peel, t.m("MULTIPLY", chip, -0.0004))
        return t.bsdf(col, rough, met, t.bump(h))
    if lk.id == "lamp_body":
        top = t.n("ShaderNodeNewGeometry").outputs["Normal"]
        up = t.n("ShaderNodeSeparateXYZ", Vector=top).outputs["Z"]
        dust = t.m("MULTIPLY", t.rng(up, 0.3, 0.9, 0.0, 1.0), 0.5 * age)       # dust on what faces up
        col = t.mix(dust, col, lin((0.45, 0.43, 0.40)))
        return t.bsdf(col, t.m("ADD", 0.3, t.m("MULTIPLY", dust, 0.4)), met, t.bump(peel))
    # a frame: the paint a touch uneven
    tone = t.rng(t.noise(o, 1.5, 1.0, 0.5), 0.3, 0.7, 0.97, 1.03)
    return t.bsdf(t.scale_col(col, tone), 0.36, met, t.bump(peel))


def r_galvanised(t, lk, c, p, age):
    """Hot-dip galvanised steel (door guides, tracks, the roll's barrel and hood, handles, column base plates): a fine
    spangle of crystals a few centimetres across that dulls to a grey mottle far away, duller and patchier with age
    (white rust)."""
    o = t.obj()
    far = far_fade(t, 0.04)
    sp = t.noise(o, 28.0, 1.0, 0.4)                                            # the spangle, ~3–4 cm
    big = t.noise(o, 1.2, 2.0, 0.55)                                           # dull patches
    contrast = t.m("SUBTRACT", 1.0, far)
    spang = t.m("ADD", 0.5, t.m("MULTIPLY", t.m("SUBTRACT", sp, 0.5), contrast))
    dull = t.rng(big, 0.4, 0.75, 0.0, min(1.0, 0.25 + 0.6 * age))
    col = t.scale_col(lin((0.60, 0.62, 0.63)), t.rng(spang, 0.3, 0.7, 0.86, 1.06))
    col = t.mix(t.m("MULTIPLY", dull, 0.6), col, lin((0.56, 0.57, 0.56)))
    rough = t.m("ADD", t.rng(spang, 0.0, 1.0, 0.24, 0.42), t.m("MULTIPLY", dull, 0.3))
    return t.bsdf(col, rough, 1.0, None, Metallic=t.m("SUBTRACT", 1.0, t.m("MULTIPLY", dull, 0.35)))


# ----------------------------------------------------------------------------------------------------------------------
# glass and the lamps' glow (ungated: they let light through or are lights)
# ----------------------------------------------------------------------------------------------------------------------

def r_glass(t, lk, c, p, age, opal=False):
    """Glazing: reflects, shows what is behind it; shadow rays pass (daylight comes in) with a faint green. With age a
    thin film of dirt and old rain marks blurs the reflections a little."""
    rough = 0.35 if opal else 0.0
    if age > 0 and not opal:
        film = t.noise(_uvec(t, 4.0, 1.5), 1.0, 3.0, 0.6)
        rough = t.rng(film, 0.45, 0.8, 0.0, 0.06 * age)
    g = t.bsdf(lin((0.9, 0.95, 0.92)), rough, 0.0, None, Transmission_Weight=1.0, IOR=1.52)
    clear = t.n("ShaderNodeBsdfTransparent", Color=lin((0.82, 0.88, 0.85))).outputs[0]
    ls = t.n("ShaderNodeLightPath")
    return t.mix_shader(ls.outputs["Is Shadow Ray"], g, clear)


def r_glass_opal(t, lk, c, p, age):
    return r_glass(t, lk, c, p, age, opal=True)


def r_glow(t, lk, c, p, age):
    """The lamps' glow: bright, lights nothing (``maker_looks.NO_SAMPLING``; 0620's lamps light the room)."""
    return t.n("ShaderNodeEmission", Color=lin((1.0, 0.96, 0.9)), Strength=12.0).outputs[0]


RECIPES = {"door_steel": r_door_steel, "roller": r_roller, "sectional": r_sectional, "powder": r_powder,
           "galvanised": r_galvanised, "glass": r_glass, "glass_opal": r_glass_opal, "glow": r_glow}
