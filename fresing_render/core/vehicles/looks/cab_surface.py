"""1017l · Procedural trim. Pass the app's small node builder. No Blender
import, textures, global node groups or changes to the six existing parts.
"""
from zlib import crc32

import numpy as np

from .cab_materials import BOOK, FIBRES, WOOD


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
    if part.mat in BOOK and BOOK[part.mat].family == "wood":
        # A stable station on the log for each piece, independent of finish
        # and build order. Keep the centre of the crown on the trim.
        station = crc32(part.name.encode()) / 2**32
        corners[:, :, 0] += (station - .5) * 1.6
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


def _xy(b, x, y):
    pair = b.new("ShaderNodeCombineXYZ")
    b.put(pair.inputs[0], x)
    b.put(pair.inputs[1], y)
    return pair.outputs[0]


def _flecks(b, pos, length, width):
    """Break the grain into short, tapered fibres using a cut through the peaks."""
    peaks = _field(b, b.v("MULTIPLY", pos, (.55/length, .55/width, 1.)))
    return b.step(peaks, .54, .71)


def _field(b, vec, scale=1., detail=0.):
    """Planar noise in the unrolled cut, independent of the panel thickness."""
    n = b.new("ShaderNodeTexNoise", noise_dimensions="2D")
    b.put(n.inputs["Vector"], vec)
    b.put(n.inputs["Scale"], scale)
    b.put(n.inputs["Detail"], detail)
    return n.outputs[0]


def _board(b, m, mm, filtered):
    """An oblique plane through a tapered log. U runs along it, V across."""
    op = b.m
    w = WOOD[m.kind]
    u, v, _ = b.split(mm)
    # Different logs have different inclinations, pith depths and drift.
    sweep = _field(b, b.v("MULTIPLY", mm, (.006, .12/m.grain, 1.)))
    across = op("MULTIPLY_ADD", sweep, 7., op("SUBTRACT", v, 9.))
    # Distance to the pith in a cross section. The slope along the log
    # opens up the crowns at the centre, leaving straight grain at the sides.
    radius = b.v("LENGTH", _xy(b, across, 3.2*m.grain))
    radius = op("MULTIPLY_ADD", u, w.taper, radius)
    phase = op("MULTIPLY", radius, 1 / m.grain)
    drift = _field(b, b.v("MULTIPLY", mm, (.006, .047, 1.)))
    streak = _field(b, _xy(b, op("MULTIPLY", u, .024), op("MULTIPLY", across, .37)))
    phase = op("MULTIPLY_ADD", drift, .91, phase)
    phase = op("MULTIPLY_ADD", streak, .085, phase)
    # A narrow front and a wider shoulder on the earlywood. Keep a little
    # variation between annual increments, including in the quiet woods.
    front = op("PINGPONG", phase, .5)
    early = b.step(front, w.band, .018)
    edge = filtered(b.step(front, .072, .005), .077, m.grain * .15)
    # Centre the contributions about the original mean dye. Slow drift
    # gives different boards from the same log different colour.
    neutral = .464375 - .5*(.58 + .55 + w.streak) - (.077 + .62*(w.band+.018))*w.contrast
    if m.kind == "ebony":
        neutral += .27
    tone = op("MULTIPLY_ADD", drift, .58, neutral)
    fibre = _field(b, b.v("MULTIPLY", mm, (.145, 5., 1.)))
    tone = op("MULTIPLY_ADD", filtered(fibre, .5, .47), .55, tone)
    tone = op("MULTIPLY_ADD", streak, w.streak, tone)
    tone = op("MULTIPLY_ADD", edge, w.contrast, tone)
    tone = op("MULTIPLY_ADD", early, .62*w.contrast, tone)
    # Follow the local fibre direction. Ring porous woods have far fewer
    # open vessels in latewood. The figure itself is never tiled.
    along = _xy(b, u, op("MULTIPLY_ADD", sweep, 2.2, v))
    pore = filtered(_flecks(b, along, w.length, w.width), .25, w.width * 4.)
    field = op("MULTIPLY_ADD", early, 1.-w.diffuse, w.diffuse)
    hollow = op("MULTIPLY", field, op("SUBTRACT", pore, .25))
    tone = op("MULTIPLY_ADD", hollow, .92 if m.kind in ("ash", "oak") else .44, tone)
    if m.kind in ("oak", "maple"):
        oak = m.kind == "oak"
        rays = _flecks(b, _xy(b, u, across), 6. if oak else 1.7, .52 if oak else .19)
        rays = op("MULTIPLY", rays, b.step(sweep, .31, .54))
        tone = op("MULTIPLY_ADD", rays, -.44 if oak else -.34, tone)
    if m.kind == "cherry":
        gum = b.step(streak, .72, .82)
        tone = op("MULTIPLY_ADD", gum, .65, tone)
    # Bump differentiates the height graph three times per hit. Let the
    # local vessel mask set its strength instead of differentiating the log.
    return tone, fibre, filtered(op("MULTIPLY_ADD", hollow, .97, .43), 0., .47)


def _pile(b, m, mm, filtered):
    op = b.m
    length, width, lay = FIBRES[m.kind]
    if m.kind != "felt":
        # The long-scale stroke bends the ends and turns patches of nap.
        comb = _field(b, b.v("MULTIPLY", mm, (.018/m.grain, .062, 1.)), 1., 1.)
    curl = _field(b, mm, .85 / length)
    clumped = m.kind in ("felt", "plush", "cut_pile")
    if clumped:
        # A local direction per lock. Rotate around its centre, keeping
        # the cut in rest space. The carpet has one lock per clipped crown.
        cell = b.new("ShaderNodeTexVoronoi", voronoi_dimensions="2D")
        b.put(cell.inputs["Vector"], mm)
        pitch = m.grain if m.kind == "cut_pile" else m.grain * .52
        b.put(cell.inputs["Scale"], 1 / pitch)
        direction, _, _ = b.split(cell.outputs["Color"])
        turn = b.new("ShaderNodeVectorRotate", rotation_type="Z_AXIS")
        b.put(turn.inputs["Vector"], mm)
        b.put(turn.inputs["Center"], cell.outputs["Position"])
        angle = 1.36 if m.kind == "plush" else np.pi
        b.put(turn.inputs["Angle"], op("MULTIPLY_ADD", direction, angle, -angle*.5))
        x, y, _ = b.split(turn.outputs[0])
        coords = _xy(b, x, op("MULTIPLY_ADD", curl, .45*length, y))
        strands = _flecks(b, coords, length, width*.76)
    else:
        u, v, _ = b.split(mm)
        bent = op("MULTIPLY_ADD", comb, 4., v)
        coords = _xy(b, u, op("MULTIPLY_ADD", curl, length * .82, bent))
        strands = _flecks(b, coords, length, width)
    if m.kind == "felt":
        web = _field(b, mm, 1.12, 1.)
        cross = b.step(op("ABSOLUTE", op("SUBTRACT", web, .48)), .09, .01)
        strands = op("MULTIPLY_ADD", strands, .60, op("MULTIPLY", cross, curl))
        under = _field(b, mm, 1 / (width*1.6), 1.)
        coarse = op("MULTIPLY_ADD", under, .74, .13)
        mean = .28
    else:
        under = _field(b, b.v("MULTIPLY", mm, (2.1/length, .76/width, 1.)))
        strands = op("MULTIPLY_ADD", strands, .72, under)
        if m.kind == "cut_pile":
            tufts = op("SUBTRACT", b.step(cell.outputs["Distance"], .26, .57), .47)
        else:
            tufts = op("SUBTRACT", b.step(_field(b, mm, 1/m.grain, 1.), .27, .73), .5)
        coarse = op("MULTIPLY_ADD", b.step(comb, .34, .66), .52, .24)
        coarse = op("MULTIPLY_ADD", tufts, lay, coarse)
        mean = .66
    fibre = op("SUBTRACT", filtered(strands, mean, width*5.5), mean)
    dye = op("MULTIPLY_ADD", fibre, -.88, coarse)
    return dye, under, filtered(min(.72, width/m.depth*.52), 0., width*5.5)


def _fine(b, m, mm, footprint):
    op = b.m
    geo = b.new("ShaderNodeNewGeometry")
    distance = b.new("ShaderNodeCameraData").outputs["View Distance"]
    if footprint is None:
        footprint = op("MULTIPLY", distance, .4)  # 50 mm lens, 1800 px
    facing = op("ABSOLUTE", b.v("DOT_PRODUCT", geo.outputs["Normal"], geo.outputs["Incoming"]))
    px = op("DIVIDE", footprint, op("MAXIMUM", facing, .12))

    def filtered(value, mean, pitch):
        fade = b.new("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
        for index, setting in enumerate((px, pitch*.24, pitch*.62, value, mean)):
            b.put(fade.inputs[index], setting)
        return fade.outputs["Result"]

    if m.family == "wood":
        dye, height, strength = _board(b, m, mm, filtered)
        mean = .464375  # 1017l: .43 * mean(cosine profile cubed) + .66 * .5
    elif m.kind == "grip":
        u, v, _ = b.split(mm)
        # One diamond per pair of diagonal grooves. Ease the moulded edges.
        a, c = [op("PINGPONG", op(axis, u, v), m.grain/2) for axis in ("ADD", "SUBTRACT")]
        land = b.step(op("MINIMUM", a, c), .045, .235)
        height = land
        dye = op("MULTIPLY_ADD", filtered(land, .64, m.grain*.65), -.62, .67)
        mean, strength = .275, filtered(.82, 0., m.grain*.65)
    else:
        dye, height, strength = _pile(b, m, mm, filtered)
        mean = .5
    # Return to the original area colour when the cab is small in frame.
    far = b.step(distance, .8, 3.)
    return (op("MULTIPLY_ADD", far, op("SUBTRACT", mean, dye), dye),
            height, op("MULTIPLY", op("SUBTRACT", 1., far), strength))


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
    if m.kind in FIBRES or m.family == "wood" or m.kind == "grip":
        mask, height, relief = _fine(b, m, mm, footprint)
    else:
        mask, height = _relief(b, m, mm, footprint)
        relief = None
    if role:
        colour = (accent, thread)[role - 1]
    else:
        colour = _mix(b, mask, base, accent)
    if choice.pattern == "buttons" and not role:
        occlusion = b.new("ShaderNodeAmbientOcclusion", samples=4, only_local=True)
        b.put(occlusion.inputs["Distance"], .043)
        colour = _mix(b, occlusion.outputs["AO"], accent, colour)
    # Burnishing flattens peaks. Dust collects in the hollows and rubs off a grip.
    patch = _noise(b, mm, .036, 4.) if relief is None else _field(b, mm, .036, 1.)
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
    strength = op("MULTIPLY_ADD", worn, -.49, .72)
    b.put(bump.inputs["Strength"], strength if relief is None else op("MULTIPLY", strength, relief))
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
    if m.family == "wood" and m.coat:
        # The clear film spans the pores. Its reflection follows the entire
        # panel, while the base layer underneath still catches the grain.
        b.put(p.inputs["Coat Normal"], b.new("ShaderNodeNewGeometry").outputs["Normal"])
    if m.kind in ("brushed", "carbon"):
        b.put(p.inputs["Anisotropic"], .66)
    return p.outputs[0]
