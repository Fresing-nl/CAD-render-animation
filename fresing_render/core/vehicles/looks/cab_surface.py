"""1017l · Procedural trim. Pass the app's small node builder. No Blender
import, textures, global node groups or changes to the six existing parts.
"""
import numpy as np

from .cab_materials import BOOK


def cuts(part, axes=(1, 2, 0)):
    """Rest coordinates per face corner, in metres. The first two axes
    follow the grain on the main face. Cut its returns separately to avoid
    stretching perforations into stripes at a right angle.
    """
    corners = part.V[:, axes][part.T]
    a, b, c = corners.transpose(1, 0, 2)
    axis = np.argmax(abs(np.cross(b - a, c - a)), axis=1)
    for i, order in enumerate(((2, 1, 0), (0, 2, 1))):
        corners[axis == i] = corners[axis == i][:, :, order]
    return corners


def touch(points, *patches):
    """Point weights from (centre, radii) pairs in the part's own metres.
    Give a radius of infinity along a direction with uniform contact.
    """
    weights = np.zeros(len(points))
    for centre, radii in patches:
        if not np.all(np.asarray(radii) > 0):
            raise ValueError("Contact radii must be positive.")
        distance = (points - np.asarray(centre)) / radii
        weights = np.maximum(weights, np.exp(-np.sum(distance**2, axis=1)))
    return weights


def _mix(b, f, x, y):
    node = b.new("ShaderNodeMix", data_type="RGBA")
    for i, v in ((0, f), (6, x), (7, y)):
        b.put(node.inputs[i], v)
    return node.outputs[2]


def _noise(b, vec, scale, detail=2.):
    node = b.new("ShaderNodeTexNoise")
    for k, v in (("Vector", vec), ("Scale", scale), ("Detail", detail)):
        b.put(node.inputs[k], v)
    return node.outputs[0]


def _relief(b, m, mm, footprint):
    """Return dye mask and height. Millimetres along/across the cut of the piece."""
    op = b.m
    u, v, _ = b.split(mm)
    k = m.kind
    x, y = (op("DIVIDE", c, m.grain) for c in (u, v))
    grain = _noise(b, mm, 1 / m.grain, 3.)

    def stripe(a):
        return op("MULTIPLY_ADD", op("COSINE", op("MULTIPLY", 6.2831853, a)), .5, .5)

    def half(a):
        return op("LESS_THAN", op("FRACT", a), .5)

    def filtered(value, mean, pitch=m.grain):
        # A periodic feature narrower than two pixels aliases into false stripes.
        # Blend to its area average over the last resolvable octave.
        if footprint is None:
            return value
        lost = b.step(footprint, pitch / 4, pitch / 1.65)
        return op("MULTIPLY_ADD", lost, op("SUBTRACT", mean, value), value)

    if m.family == "wood":
        # Slowly wandering growth rings crossed by finer, interrupted fibres.
        bend = _noise(b, b.v("MULTIPLY", mm, (.006, .018, .009)), 1.)
        fibres = _noise(b, b.v("MULTIPLY", mm, (.032, 1.5, .28)), 1.)
        waves = _noise(b, b.v("MULTIPLY", mm, (.009, .055, .006)), 1.)
        ring = stripe(op("MULTIPLY_ADD", bend, 9., op("MULTIPLY_ADD", waves, 1.4, y)))
        pores = op("MULTIPLY_ADD", filtered(op("POWER", ring, 3.), .3125), .43, op("MULTIPLY", fibres, .66))
        return pores, fibres
    if k == "perforated":
        # Recessed, dark backed holes, 1.4 mm across on a 4 mm repeat.
        dx, dy = [op("SUBTRACT", op("FRACT", a), .5) for a in (x, y)]
        hole = filtered(b.step(op("MULTIPLY_ADD", dx, dx, op("MULTIPLY", dy, dy)), .021, .046), .895)
        return op("SUBTRACT", 1., hole), op("MULTIPLY_ADD", grain, .24, hole)
    if m.family == "cloth" or k in ("carbon", "loop"):
        if k == "herringbone":
            x = op("MULTIPLY", x, op("MULTIPLY_ADD", half(op("DIVIDE", x, 6.)), 2., -1.))
        if k in ("twill", "carbon", "herringbone"):
            dye = half(op("ADD", x, y))
        elif k == "pinstripe":
            dye = op("GREATER_THAN", op("FRACT", y), .9)
        elif k == "check":
            dye = op("MULTIPLY_ADD", half(x), .46, op("MULTIPLY", half(y), .54))
        else:
            dye = op("ABSOLUTE", op("SUBTRACT", half(x), half(y)))
        dye = filtered(dye, .1 if k == "pinstripe" else .5)
        a, c = [stripe(op("MULTIPLY", t, 2. if k in ("basket", "plain", "loop") else m.grain / .74))
                for t in (x, y)]
        thread = op("MULTIPLY_ADD", dye, op("SUBTRACT", a, c), c)
        return op("MULTIPLY_ADD", dye, .78, op("MULTIPLY", grain, .22)), filtered(thread, .5, min(m.grain / 2, .74))
    if k in ("ribbed", "lined"):
        rib = filtered(stripe(y), .5)
        return op("MULTIPLY", rib, .55), rib
    if k == "brushed":
        lines = _noise(b, b.v("MULTIPLY", mm, (.035, 1., .6)), 1 / m.grain)
        return lines, lines
    if k in ("grained", "old", "embossed", "pebble"):
        cell = b.new("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE")
        hide = mm
        if k == "old":
            # Hairline splits run with the grain. Break up both the direction and depth.
            hide = b.v("MULTIPLY", mm, (.55, 1.65, 1.))
            hide = b.v("ADD", hide, b.v("SCALE", (1., 1., 0.), scale=op("MULTIPLY", grain, 3.)))
        b.put(cell.inputs["Vector"], hide)
        b.put(cell.inputs["Scale"], 1 / m.grain)
        raised = b.step(cell.outputs[0], .005, .058 if k == "old" else .125)
        ridge = op("MULTIPLY_ADD", raised, .63, op("MULTIPLY", grain, .37))
        if k == "old":
            patina = _noise(b, b.v("MULTIPLY", mm, (.024, .053, .014)), 1., 5.)
            cracks = op("MULTIPLY", op("SUBTRACT", 1., ridge), b.step(patina, .35, .63))
            tint = op("MULTIPLY_ADD", patina, .49, op("MULTIPLY", cracks, .43))
            return tint, op("SUBTRACT", grain, op("MULTIPLY", cracks, .56), clamp=True)
        return op("SUBTRACT", 1., ridge), ridge
    if m.nap:
        # Patches of pile combed in opposite directions.
        return _noise(b, b.v("MULTIPLY", mm, (.32, 1., .55)), .075), grain
    return op("MULTIPLY", grain, .55), grain


def shader(b, choice, *, role=0, coords=None, contact=None, sliders=None, footprint=None):
    """Output socket. coords = cut-space metres, contact = touch weight 0..1.
    If supplied, sliders is the r/e1/e2 triple from vehicle paint.numbers.
    footprint in mm/pixel (number or socket) for small previews.
    role 1 draws a welt or button, role 2 draws thread.
    """
    m = BOOK[choice.material]
    base, accent, thread = choice.palette()
    if coords is None:
        coords = b.attr("GEOMETRY", "rest", "Vector")
    if contact is None:
        contact = b.attr("GEOMETRY", "cab_touch")
    if sliders is None:
        sliders = [b.attr("INSTANCER", "fr_v_" + key, "Vector") for key in ("r", "e1", "e2")]
    dirt, weather, share = [b.split(s) for s in sliders]
    mud, salt, age = weather
    op = b.m
    cab = op("ADD", op("GREATER_THAN", .5, share[0]), op("MAXIMUM", 0., op("SUBTRACT", share[0], 1.)))
    mm = b.v("SCALE", coords, scale=1000.)
    mask, height = _relief(b, m, mm, footprint)
    if role:
        colour = (accent, thread)[role - 1]
    else:
        colour = _mix(b, mask, base, accent)
    if choice.pattern == "buttons" and not role:
        occlusion = b.new("ShaderNodeAmbientOcclusion", samples=4, only_local=True)
        b.put(occlusion.inputs["Distance"], .043)
        colour = _mix(b, occlusion.outputs["AO"], accent, colour)
    # Burnishing flattens peaks. Dust collects in the hollows and rubs off a grip.
    patch = _noise(b, mm, .036, 4.)
    touched = op("MULTIPLY", contact, op("MULTIPLY_ADD", patch, 1.2, .4), clamp=True)
    worn = op("MULTIPLY", op("MULTIPLY", age, cab), touched, clamp=True)
    soil = op("ADD", dirt[0], op("MULTIPLY_ADD", mud, .68, op("MULTIPLY", salt, .42)), clamp=True)
    recess = op("SUBTRACT", 1., op("MULTIPLY", height, .5))
    amount = op("MULTIPLY", op("MULTIPLY", soil, cab), op("MULTIPLY", recess, op("ADD", patch, .45)))
    dirty = op("MULTIPLY", amount, op("MULTIPLY_ADD", touched, -.55 * m.dirt, m.dirt), clamp=True)
    dust = _mix(b, mud, _mix(b, salt, (.24, .18, .115), (.54, .52, .47)), (.082, .045, .023))
    bare = (.38, .36, .34) if m.kind == "painted" else (.39, .32, .24)
    fade = op("MULTIPLY", worn, .46 if m.kind in ("old", "painted") else .13)
    colour = _mix(b, dirty, _mix(b, fade, colour, bare), dust)
    rough = .68 if role == 2 else m.rough
    gloss = op("MULTIPLY_ADD", worn, m.rubbed - rough, rough)
    bump = b.new("ShaderNodeBump")
    b.put(bump.inputs["Height"], height)
    b.put(bump.inputs["Distance"], m.depth / 1000)
    b.put(bump.inputs["Strength"], op("MULTIPLY_ADD", worn, -.49, .72))
    clean = op("SUBTRACT", 1., dirty)
    p = b.new("ShaderNodeBsdfPrincipled")
    for name, value in {
        "Base Color": colour, "Normal": bump.outputs[0],
        "Roughness": op("MULTIPLY_ADD", dirty, op("SUBTRACT", .9, gloss), gloss),
        "Metallic": op("MULTIPLY", clean, fade if m.kind == "painted" else m.metal),
        "Coat Weight": op("MULTIPLY", clean, m.coat),
        "Coat Roughness": op("MULTIPLY_ADD", worn, .29, .085),
        "Sheen Weight": op("MULTIPLY_ADD", worn, -.73 * m.nap, m.nap),
        "Transmission Weight": clean if m.family == "clear" else 0.,
        "IOR": 1.49 if m.family == "clear" else 1.46,
    }.items():
        b.put(p.inputs[name], value)
    if m.kind in ("brushed", "carbon"):
        b.put(p.inputs["Anisotropic"], .66)
    return p.outputs[0]
