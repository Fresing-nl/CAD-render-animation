"""The look of a water that is not the usual one (task 1035i): ``core/water_kinds.py``'s numbers on a material that
``surroundings._water_material`` made – its waves, foam and mirror stay, its colour, its depth and what lies on it are put on
here. Hand-over note ``tasks/1035/i-API.md``.

``dress(mat, pick)`` = the whole of it. What happens to the light: the surface mirrors the sky (Fresnel, as before); the water
throws back its own colour, the more the deeper it is; the rest of the picture is the bed itself, seen through the surface
(bent by the waves in Cycles) and faded by the length of the way through the water, colour by colour. Sunlight that goes down
to the bed is faded the same way and gathered into a net by the waves. Where no bed shows (murky or deep) no ray goes on.

A body whose water is not the same all over (two that meet, a river that clears, the lee of a bank) reads its numbers from two
small pictures laid over it (``put_field``), the same for every mesh and copy of the material there: falls, moving water.
Raise ``LOOK`` when anything here changes: a material made by an older one is then made again (``key``)."""

from __future__ import annotations

import math

import bpy
import numpy as np

from ..core import water_kinds as K

LOOK = 2
TAG = "fr_water_look"            # on a dressed material: ``key`` of what it wears
MAPS = "FR water map "           # the two small pictures of a body whose water changes over it
BENT = "FR water out Cycles"     # Cycles' own output beside the one both engines can use: its bed is bent by the waves
DEPTH = "FR water depth"
IOR = 1.333
MURKY = 0.012                    # less light than this back from the bed: not drawn at all
WET = 0.74                       # ground under water is darker than the dry ground beside it: the shore is a line, not a mist
NET = {"cell": 0.42, "line": 0.13, "floor": 0.66, "gain": 2.1, "drift": 0.16}       # the sun's net on the bed (m)


def key(p: K.Pick | None, field=None) -> str:
    """What a dressed material depends on ("" = nothing is put on)."""
    if p is None:
        return ""
    import hashlib
    more = "" if field is None else hashlib.sha1(np.ascontiguousarray(np.concatenate(
        [np.round(field.deep, 5).ravel(), np.round(field.down, 4).ravel(), np.round(field.wind, 3).ravel(),
         np.asarray(field.box, float)]))).hexdigest()[:12]
    q = K.Pick(p.kind, p.clear, p.cover, p.stops)
    return f"{LOOK} {q.text()} {more}"


# ----------------------------------------------------------------------------------------------------- the small pictures

def _image(name: str, a: np.ndarray):
    """A picture of plain numbers (rows from the south), kept in the project."""
    ny, nx = a.shape[:2]
    im = bpy.data.images.get(name)
    if im is not None and (tuple(im.size) != (nx, ny) or not im.is_float):
        bpy.data.images.remove(im)
        im = None
    if im is None:
        im = bpy.data.images.new(name, nx, ny, alpha=True, float_buffer=True, is_data=True)
    im.alpha_mode = "CHANNEL_PACKED"
    im.pixels.foreach_set(np.ascontiguousarray(a, np.float32).ravel())
    im.update()
    im.pack()
    return im


def put_field(name: str, f: K.Field) -> tuple:
    """The two pictures of a body: (its colour, the wind that reaches it) and (what a metre takes down and up, the way down's
    share of that)."""
    both = f.down + f.up
    part = np.clip((f.down / both).mean(axis=2), 0.0, 1.0)
    return (_image(MAPS + name + " a", np.dstack([f.deep, f.wind])), _image(MAPS + name + " b", np.dstack([both, part])))


# -------------------------------------------------------------------------------------------------------------- the nodes

def _colour(b, v):
    n = b.new("ShaderNodeCombineColor")
    for i, c in enumerate(v):
        b.put(n.inputs[i], c)
    return n.outputs[0]


def _mix(b, fac, one, two):
    n = b.new("ShaderNodeMix", data_type="RGBA")
    b.put(n.inputs[0], fac)
    for i, v in ((6, one), (7, two)):
        b.put(n.inputs[i], (*v[:3], 1.0) if isinstance(v, (tuple, list)) else v)
    return n.outputs[2]


def _shade(b, fac, one, two):
    n = b.new("ShaderNodeMixShader")
    b.put(n.inputs[0], fac)
    for i, v in ((1, one), (2, two)):
        if v is not None:
            b.put(n.inputs[i], v)
    return n.outputs[0]


def _noise(b, at, scale, detail=2.0, rough=0.5, dims="2D"):
    n = b.new("ShaderNodeTexNoise", noise_dimensions=dims)
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, n.inputs["Roughness"].default_value = scale, detail, rough
    b.put(n.inputs["Vector"], at)
    return n


def _cells(b, at, scale, feature="F1"):
    n = b.new("ShaderNodeTexVoronoi", voronoi_dimensions="2D", feature=feature)
    n.inputs["Scale"].default_value = scale
    b.put(n.inputs["Vector"], at)
    return n


def _exp(b, k, length):
    """e^(-k x length) for the three colours; ``k`` a colour (numbers or a socket)."""
    v = b.vec("SCALE", k, scale=b.math("MULTIPLY", length, -1.0))
    return b.vec("POWER", (math.e, math.e, math.e), v)


def _net(b, P, time, length, strong):
    """The net of light the waves throw on a bed: its mean is 1; it is sharpest some way down and gone where the way is long."""
    k = NET
    slow = b.math("MULTIPLY", time, k["drift"])
    bend = b.vec("SCALE", b.vec("SUBTRACT", _noise(b, P, 0.9, 1.0).outputs["Color"], (0.5, 0.5, 0.5)), scale=0.5)
    at = b.vec("ADD", b.vec("ADD", P, bend), b.comb(slow, b.math("MULTIPLY", slow, 0.6), 0.0))
    at2 = b.vec("SUBTRACT", b.vec("ADD", P, bend), b.comb(b.math("MULTIPLY", slow, 0.8), slow, 0.0))
    one = _cells(b, at, 1.0 / k["cell"], "DISTANCE_TO_EDGE").outputs["Distance"]
    two = _cells(b, at2, 1.45 / k["cell"], "DISTANCE_TO_EDGE").outputs["Distance"]
    line = b.math("MINIMUM", b.ramp(one, 0.0, k["line"] * 2, 1.0, 0.0), b.ramp(two, 0.0, k["line"] * 3, 1.0, 0.25))
    lit = b.math("MULTIPLY_ADD", b.math("MULTIPLY", line, line), k["gain"], k["floor"])
    much = b.math("MULTIPLY", b.math("MULTIPLY", b.ramp(length, 0.05, 0.5), b.ramp(length, 3.0, 14.0, 1.0, 0.0)), strong)
    return b.math("MULTIPLY_ADD", b.math("SUBTRACT", lit, 1.0), much, 1.0)


def _own_colour(nt, princ, deep, extra):
    """The water's own colour in the tree as ``surroundings._water_shader`` wrote it: ``deep`` (a socket) in place of its fixed
    one, and the light through a crest on top of it."""
    n = None
    todo, been = [ln.from_node for ln in princ.inputs["Base Color"].links], set()
    while todo:                                              # the first mix from the far end: deep -> lit by the crest
        k = todo.pop()
        if k in been:
            continue
        been.add(k)
        if k.bl_idname == "ShaderNodeMix" and k.data_type == "RGBA":
            if not k.inputs[6].links and not k.inputs[7].links:
                n = k
            else:
                todo += [ln.from_node for i in (6, 7) for ln in k.inputs[i].links]
    if n is None:
        nt.links.new(deep, princ.inputs["Base Color"])
        return
    nt.links.new(deep, n.inputs[6])
    nt.links.new(extra, n.inputs[7])


def _foam_of(princ):
    from . import underwater
    return underwater._foam_socket(princ)


def dress(mat, p: K.Pick, field=None, depth: bool = True, name: str = "", crest: float = 0.1):
    """The water ``p`` on ``mat`` (made by ``surroundings._water_material``, not dressed yet). ``depth``: its mesh knows how deep
    the water is (``fr_depth``, m); False (the sea): the shader looks down itself for what lies under it. ``field`` = the
    ``water_kinds.Field`` of a body whose water changes over it, with ``name`` for its pictures. ``crest``: how much of the light
    through a wave's top shows."""
    from .surroundings import _NB
    nt = mat.node_tree
    out = next((n for n in nt.nodes if n.bl_idname == "ShaderNodeOutputMaterial" and n.is_active_output), None) \
        or next((n for n in nt.nodes if n.bl_idname == "ShaderNodeOutputMaterial"), None)
    princ = next((n for n in nt.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled"), None)
    if out is None or princ is None or not out.inputs["Surface"].links:
        return mat
    b = _NB(nt)
    o = p.optics()
    on = p.lies()
    geo = b.new("ShaderNodeNewGeometry").outputs
    P = geo["Position"]
    clock = nt.nodes.get("fr_time")
    time = clock.outputs[0] if clock is not None else 0.0
    top = out.inputs["Surface"].links[0].from_socket
    if field is not None:
        x0, y0, x1, y1 = field.box
        a, k = put_field(name or mat.name, field)
        ny, nx = field.wind.shape
        xy = b.sep(P)

        def across(v, lo, hi, n):                             # the first and last points lie in the middle of their pixels
            return b.math("MULTIPLY_ADD", v, (n - 1) / n / max(hi - lo, 1e-6), 0.5 / n - lo * (n - 1) / n / max(hi - lo, 1e-6))
        uv = b.comb(across(xy["X"], x0, x1, nx), across(xy["Y"], y0, y1, ny), 0.0)
        got = []
        for im in (a, k):
            t = b.new("ShaderNodeTexImage", interpolation="Linear", extension="EXTEND")
            t.image = im
            b.put(t.inputs["Vector"], uv)
            got.append(t)
        deep, wind, both, part = got[0].outputs["Color"], got[0].outputs["Alpha"], got[1].outputs["Color"], got[1].outputs["Alpha"]
        down = b.vec("SCALE", both, scale=part)
        up = b.vec("SCALE", both, scale=b.math("SUBTRACT", 1.0, part))
        clear = float(field.secchi.max())
        shows = max(K.bed_shows_to(o), 1.6 * clear)
    else:
        deep, down, up, wind = o.deep, o.down, o.up, 1.0
        clear, shows = o.secchi, K.bed_shows_to(o, MURKY)
    light = b.new("ShaderNodeLightPath").outputs

    # ---- the waves lie down in the lee, and under what floats
    calm, film = wind, None
    flat = geo["Normal"]
    normal = princ.inputs["Normal"].links[0].from_socket if princ.inputs["Normal"].links else flat
    if depth and not on.ice:                                                    # gusts: rough patches and smooth ones, tens of metres
        gust = b.ramp(_noise(b, P, 0.045, 2.0, 0.6).outputs["Fac"], 0.36, 0.60, 0.22, 1.0, smooth=True)
        calm = gust if calm == 1.0 and not isinstance(calm, bpy.types.NodeSocket) else b.math("MULTIPLY", calm, gust)
    if on.oil:                                                                  # drawn out in streaks, thin at the rim
        streak = b.vec("MULTIPLY", P, (0.10, 0.42, 1.0))
        film = b.ramp(_noise(b, streak, 1.0, 7.0, 0.66).outputs["Fac"], 0.60 - 0.36 * on.oil, 0.86 - 0.36 * on.oil, smooth=True)
        calm = b.math("MULTIPLY", calm, b.math("MULTIPLY_ADD", film, -0.35, 1.0))
    if on.duckweed or on.ice:
        calm = b.math("MULTIPLY", calm, 1.0 - 0.75 * on.duckweed if not on.ice else 0.0)
    if isinstance(calm, bpy.types.NodeSocket) or calm != 1.0:
        normal = b.vec("NORMALIZE", b.vec("ADD", flat, b.vec("SCALE", b.vec("SUBTRACT", normal, flat), scale=calm)))
        nt.links.new(normal, princ.inputs["Normal"])

    # ---- how far the light has to go through the water: ``slant`` = the cosine of the look once it is under water
    see = b.math("ABSOLUTE", b.vec("DOT_PRODUCT", geo["Incoming"], geo["True Normal"]))
    slant = b.math("SQRT", b.math("MULTIPLY_ADD", b.math("MULTIPLY_ADD", see, b.math("MULTIPLY", see, -1.0), 1.0),
                                  -1.0 / IOR ** 2, 1.0))
    if depth:
        at = b.new("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name="fr_depth")
        at.name = DEPTH
        way = b.math("DIVIDE", b.math("MAXIMUM", at.outputs["Fac"], 0.0), slant)
    else:
        # the sea has no bed of its own in its mesh: look down along the bent ray for one (3 x as deep as any would show)
        ahead = b.vec("SCALE", geo["Incoming"], scale=-1.0 / IOR)
        lean = b.math("SUBTRACT", b.math("DIVIDE", see, IOR), slant)
        ray = b.new("ShaderNodeRaycast")
        go = b.vec("ADD", ahead, b.vec("SCALE", geo["True Normal"], scale=lean))
        b.put(ray.inputs["Position"], b.vec("ADD", P, b.vec("SCALE", go, scale=0.002)))
        b.put(ray.inputs["Direction"], go)
        far = float(max(shows, 0.5))
        b.put(ray.inputs["Length"], far)
        way = b.math("ADD", b.math("MULTIPLY", ray.outputs["Is Hit"], ray.outputs["Hit Distance"]),
                     b.math("MULTIPLY", b.math("SUBTRACT", 1.0, ray.outputs["Is Hit"]), 1000.0))

    # ---- its own colour, and what is left of the bed
    there = b.vec("ADD", b.vec("SCALE", down, scale=slant), up)
    lost = b.vec("SUBTRACT", (1.0, 1.0, 1.0), _exp(b, there, way))
    if clear < 0.6 and depth:                                                   # mud and algae drift in clouds, metres wide
        warp = b.vec("SCALE", b.vec("SUBTRACT", _noise(b, P, 0.10, 1.0).outputs["Color"], (0.5, 0.5, 0.5)), scale=9.0)
        cloud = _noise(b, b.vec("ADD", P, warp), 0.22, 4.0, 0.55).outputs["Fac"]
        deep = b.vec("SCALE", deep, scale=b.ramp(cloud, 0.32, 0.68, 0.80, 1.16, smooth=True))
    own = b.vec("MULTIPLY", deep, lost)
    if p.kind == "PEAT" and depth:
        # The blue sky overwhelmed the weak brown return in shaded reaches.
        # Fit the unresolved stain to the shaded bank, letting the actual
        # reflection take over again at grazing angles.
        stain = b.ramp(see, .08, .58, smooth=True)
        b.put(princ.inputs["Specular Tint"], _mix(b, stain, (1., 1., 1.), (1., .84, .34)))
        own = b.vec("ADD", own, b.vec("MULTIPLY", lost, (.011, .0056, .0011)))
    glow = o.glow if field is None else b.vec("SCALE", deep, scale=2.6)
    if field is None:
        glow = tuple(c * crest for c in glow)
        lit = b.vec("ADD", own, b.vec("MULTIPLY", glow, lost))
    else:
        lit = b.vec("ADD", own, b.vec("MULTIPLY", b.vec("SCALE", glow, scale=crest), lost))
    foam = _foam_of(princ)
    _own_colour(nt, princ, own, lit)

    # ---- the bed through the surface
    back = _exp(b, up, way)
    mirror = b.new("ShaderNodeFresnel")
    mirror.inputs["IOR"].default_value = IOR
    nt.links.new(normal, mirror.inputs["Normal"])
    through = b.math("SUBTRACT", 1.0, mirror.outputs[0])
    if foam is not None:
        through = b.math("MULTIPLY", through, b.math("SUBTRACT", 1.0, foam))
    down_way = light["Ray Length"]
    below = _exp(b, down, down_way)                                             # light on its way down to the bed
    strong = 0.0 if on.ice or on.duckweed > 0.5 else 1.0
    if strong and shows > 0.8:
        lit_bed = b.vec("SCALE", below, scale=_net(b, P, time, down_way, calm if calm != 1.0 else 1.0))
    else:
        lit_bed = below
    layers = _cover(b, on, K.KINDS[p.kind].froth, P, time, normal, float(mat.get("fr_toward", 0.0)), princ, film)
    if p.kind == "PEAT" and on.foam and depth:
        # Detailed river sections carry travel time and lateral distance.
        # Zero on ordinary water meshes, which keep their own surface cover.
        from ..core import falls
        flow = b.sep(b.new("ShaderNodeAttribute", attribute_name="fr_c").outputs["Vector"])
        age = b.math("DIVIDE", flow["Y"], falls.RATE)
        at = b.comb(b.math("SUBTRACT", age, time), flow["Z"], 0.)
        eddy = _noise(b, at, .74, 4., .65).outputs["Fac"]
        bubbles = _noise(b, at, 29., 2.).outputs["Fac"]
        raft = b.math("MULTIPLY_ADD", bubbles, .15, eddy)
        edge = _over(on.foam, .1)
        cover = b.ramp(raft, edge+.115, edge+.18, smooth=True)
        mask = b.math("MULTIPLY", cover, b.ramp(age, 0., 1.))
        layers.append((mask, _solid(b, K.KINDS[p.kind].froth, .55, bubbles), False))
    under = b.math("MAXIMUM", light["Is Shadow Ray"], geo["Backfacing"])
    for engine in ("ALL", "CYCLES"):
        tint = b.vec("SCALE", back, scale=b.math("MULTIPLY", through, WET) if depth else through)
        bed = b.new("ShaderNodeBsdfTransparent")                                # from below, and for every shadow
        if engine == "CYCLES":
            bent = b.new("ShaderNodeBsdfRefraction")
            bent.inputs["Roughness"].default_value, bent.inputs["IOR"].default_value = 0.0, IOR
            nt.links.new(normal, bent.inputs["Normal"])
            nt.links.new(lit_bed, bed.inputs["Color"])
        else:                                                                   # EEVEE: its shadows keep no colour
            bent = b.new("ShaderNodeBsdfTransparent")
            tint = b.vec("MULTIPLY", tint, _exp(b, down, b.math("MULTIPLY", way, slant)))
        nt.links.new(tint, bent.inputs["Color"])
        s = b.new("ShaderNodeAddShader")
        nt.links.new(top, s.inputs[0])
        nt.links.new(bent.outputs[0], s.inputs[1])
        s = s.outputs[0]
        for mask, shader, _thick in (k for k in layers if not k[2]):            # foam, pollen, scum: worked out for the look only, not
            s = _shade(b, mask, s, shader)                                      # for every shadow on the bed (a sixth of the time)
        s = _shade(b, under, s, bed.outputs[0])
        for mask, shader, _thick in (k for k in layers if k[2]):
            s = _shade(b, mask, s, shader)
        o_ = out
        if engine == "CYCLES":
            o_ = nt.nodes.new("ShaderNodeOutputMaterial")
            o_.target, o_.name, o_.location = "CYCLES", BENT, (out.location.x, out.location.y - 250)
            o_.is_active_output = False
        b.put(o_.inputs["Surface"], s)
    out.is_active_output = True
    mat.surface_render_method = "BLENDED"                       # EEVEE's dithered see-through keeps no colour: a golden bed was grey
    mat[TAG] = key(p, field)
    mat["fr_deep"], mat["fr_scatter"] = list(o.deep), list(o.glow)
    return mat


# ------------------------------------------------------------------------------------------------- what lies on the water

def _over(share: float, spread: float) -> float:
    """The height a noise of this spread (standard deviation, middle 0.5) passes on ``share`` of the water."""
    from statistics import NormalDist
    return 0.5 - spread * NormalDist().inv_cdf(min(max(share, 0.002), 0.998))


def _solid(b, colour, rough, height=None, bump=0.002, **more):
    s = b.new("ShaderNodeBsdfPrincipled")
    b.put(s.inputs["Base Color"], (*colour, 1.0) if isinstance(colour, tuple) else colour)
    b.put(s.inputs["Roughness"], rough)
    for k, v in more.items():
        b.put(s.inputs[k.replace("_", " ")], v)
    if height is not None:
        n = b.new("ShaderNodeBump")
        n.inputs["Distance"].default_value = bump
        b.put(n.inputs["Height"], height)
        b.nt.links.new(n.outputs[0], s.inputs["Normal"])
    return s.outputs[0]


def _cover(b, on, froth, P, time, normal, toward, princ, film) -> list:
    """[(how much, its shader, does it throw a shadow), …] from below to above: pollen, foam, duckweed, ice, leaves; oil is a film on the water's own
    mirror. Sizes are the real ones: a frond of duckweed 4 mm, a leaf 7 cm."""
    out = []
    a = math.radians(toward)
    along = b.vec("DOT_PRODUCT", P, (math.cos(a), math.sin(a), 0.0))
    aside = b.vec("DOT_PRODUCT", P, (-math.sin(a), math.cos(a), 0.0))
    dist = b.new("ShaderNodeCameraData").outputs["View Distance"]
    if film is not None:
        thick = _noise(b, P, 0.5, 4.0, 0.6).outputs["Fac"]
        b.put(princ.inputs["Thin Film Thickness"], b.math("MULTIPLY", film, b.math("MULTIPLY_ADD", thick, 420.0, 90.0)))
        princ.inputs["Thin Film IOR"].default_value = 1.5
    if on.pollen:
        warp = b.vec("SCALE", b.vec("SUBTRACT", _noise(b, P, 0.35, 2.0).outputs["Color"], (0.5, 0.5, 0.5)), scale=2.2)
        at = b.vec("ADD", P, warp)
        t = _over(on.pollen, 0.10)
        veil = b.ramp(_noise(b, at, 0.7, 6.0, 0.62).outputs["Fac"], t, t + 0.16, smooth=True)
        grain = b.ramp(_noise(b, P, 160.0, 1.0).outputs["Fac"], 0.42, 0.62, 0.35, 0.8)
        out.append((b.math("MULTIPLY", veil, grain), _solid(b, (0.52, 0.42, 0.10), 0.6)))
    if on.scum:                                                                 # streaks and flakes of it, thick where they gather
        warp = b.vec("SCALE", b.vec("SUBTRACT", _noise(b, P, 0.5, 3.0).outputs["Color"], (0.5, 0.5, 0.5)), scale=3.0)
        at = b.vec("MULTIPLY", b.vec("ADD", b.comb(along, aside, 0.0), warp), (0.16, 0.75, 1.0))
        t = _over(on.scum, 0.10)
        veil = b.ramp(_noise(b, at, 1.0, 8.0, 0.66).outputs["Fac"], t + 0.02, t + 0.12, 0.0, 1.0, smooth=True)
        fleck = b.ramp(_noise(b, P, 22.0, 4.0, 0.6).outputs["Fac"], 0.36, 0.52, 0.55, 1.0)
        tone = _mix(b, _noise(b, P, 1.7, 4.0).outputs["Fac"], (0.130, 0.230, 0.014), (0.400, 0.440, 0.050))
        out.append((b.math("MULTIPLY", veil, fleck), _solid(b, tone, 0.6)))
    if on.foam:
        from .moving_water_look import FROTH, _pattern
        warp = b.vec("SCALE", b.vec("SUBTRACT", _noise(b, P, 0.22, 1.0).outputs["Color"], (0.5, 0.5, 0.5)), scale=5.0)
        way = b.vec("MULTIPLY", b.vec("ADD", b.comb(along, aside, 0.0), warp), (0.11, 0.55, 1.0))      # lanes that wander and break
        lane = _noise(b, way, 1.0, 3.0, 0.64).outputs["Fac"]
        t = _over(on.foam, 0.10)
        much = b.ramp(lane, t, t + 0.24, smooth=True)
        wall = _pattern(b, P, 5.0, {**FROTH, "small": (1.0, 0.0), "bubble": (1.0, 0.0)})       # (two sizes of holes: half the time)
        need = b.ramp(much, 0.0, 0.8, 1.0, 0.30)
        lace = b.math("MULTIPLY", b.ramp(b.math("SUBTRACT", wall, need), -0.10, 0.22, smooth=True), b.ramp(much, 0.0, 0.08))
        out.append((b.math("MULTIPLY", lace, b.ramp(_noise(b, P, 7.0, 1.0).outputs["Fac"], 0.35, 0.7, 0.25, 0.8)), _solid(b, tuple(froth), 0.55)))
    thin = len(out)                                                             # what throws no shadow worth its time ends here
    if on.duckweed:
        cell = _cells(b, P, 1.0 / 0.0065)
        chance = b.new("ShaderNodeSeparateColor")
        b.put(chance.inputs[0], cell.outputs["Color"])
        r1, r2 = chance.outputs[0], chance.outputs[1]
        t = _over(on.duckweed, 0.105)
        big = _noise(b, P, 0.42, 6.0, 0.62).outputs["Fac"]
        here = b.math("GREATER_THAN", b.math("MULTIPLY_ADD", r1, 0.10, big), t + 0.05)
        here = b.math("MAXIMUM", here, b.math("GREATER_THAN", r1, 1.0 - 0.015 * min(on.duckweed * 2.0, 1.0)))
        frond = b.ramp(cell.outputs["Distance"], 0.50, 0.62, 1.0, 0.0)          # at its rim the dark water shows between them
        frond = b.math("MAXIMUM", frond, b.ramp(dist, 4.0, 12.0, 0.0, 0.93))    # far off: what one sees of them together
        green = _mix(b, r2, (0.055, 0.125, 0.010), (0.150, 0.250, 0.028))
        green = _mix(b, b.ramp(_noise(b, P, 1.1, 3.0).outputs["Fac"], 0.35, 0.7), green, (0.115, 0.190, 0.016))
        green = _mix(b, b.math("GREATER_THAN", r1, 0.965), green, (0.26, 0.23, 0.06))
        crowd = b.ramp(_noise(b, P, 0.33, 7.0, 0.66).outputs["Fac"], 0.30, 0.70, 0.55, 1.25)        # thick heaps and thin places
        green = b.vec("SCALE", green, scale=crowd)
        green = b.vec("SCALE", green, scale=b.ramp(_noise(b, P, 26.0, 3.0, 0.7).outputs["Fac"], 0.34, 0.66, 0.55, 1.35))   # heaps, 4 cm
        out.append((b.math("MULTIPLY", here, frond),
                    _solid(b, green, 0.65, b.math("SUBTRACT", b.math("MULTIPLY", r2, 0.6), cell.outputs["Distance"]), 0.002,
                           Specular_IOR_Level=0.15)))                   # (a leaf of cells full of air: hardly a shine at a low look)
    if on.ice:
        snow = b.ramp(_noise(b, P, 0.22, 7.0, 0.62).outputs["Fac"], _over(0.62, 0.11), _over(0.62, 0.11) + 0.07, smooth=True)
        bend = b.vec("SCALE", b.vec("SUBTRACT", _noise(b, P, 0.5, 3.0).outputs["Color"], (0.5, 0.5, 0.5)), scale=1.1)
        at = b.vec("ADD", P, bend)
        crack = b.ramp(_cells(b, at, 0.22, "DISTANCE_TO_EDGE").outputs["Distance"], 0.0, 0.0032, 1.0, 0.0)
        fine = b.ramp(_cells(b, b.vec("ADD", at, (3.7, 1.9, 0.0)), 0.9, "DISTANCE_TO_EDGE").outputs["Distance"], 0.0, 0.0045, 0.45, 0.0)
        lines = b.math("MAXIMUM", crack, fine)
        bub = _cells(b, P, 14.0)
        chance = b.new("ShaderNodeSeparateColor")
        b.put(chance.inputs[0], bub.outputs["Color"])
        crowd = b.ramp(_noise(b, P, 0.8, 2.0).outputs["Fac"], 0.50, 0.66)
        disc = b.math("LESS_THAN", bub.outputs["Distance"], b.math("MULTIPLY", b.math("MULTIPLY", chance.outputs[0], 0.36), crowd))
        if on.ice > 0.5:
            body = _mix(b, _noise(b, P, 0.9, 5.0).outputs["Fac"], (0.20, 0.31, 0.34), (0.46, 0.55, 0.57))
            out.append((min(1.0, 0.5 + 0.5 * on.ice), _solid(b, body, 0.16, IOR=1.31)))
            out.append((b.math("MULTIPLY", lines, 0.8), _solid(b, (0.72, 0.78, 0.80), 0.4)))
            out.append((snow, _solid(b, (0.84, 0.86, 0.89), 0.75, _noise(b, P, 9.0, 5.0).outputs["Fac"], 0.02)))
        else:
            rime = b.math("MULTIPLY", snow, b.ramp(_noise(b, P, 38.0, 3.0).outputs["Fac"], 0.35, 0.75, 0.03, 0.42))
            out.append((rime, _solid(b, (0.70, 0.76, 0.80), 0.5)))
            out.append((b.math("MULTIPLY", b.math("MAXIMUM", lines, b.math("MULTIPLY", disc, 0.55)), 0.75),
                        _solid(b, (0.66, 0.73, 0.76), 0.35)))
    if on.leaves:
        for size, shift, share in ((0.19, 0.0, 1.0), (0.13, 37.3, 0.7)):
            at = b.vec("ADD", P, (shift, -shift * 0.6, 0.0))
            c = _cells(b, at, 1.0 / size)
            chance = b.new("ShaderNodeSeparateColor")
            b.put(chance.inputs[0], c.outputs["Color"])
            r1, r2, r3 = chance.outputs[0], chance.outputs[1], chance.outputs[2]
            lane = _noise(b, b.comb(b.math("MULTIPLY", along, 0.12), b.math("MULTIPLY", aside, 0.5), 9.0), 1.0, 3.0).outputs["Fac"]
            here = b.math("LESS_THAN", r1, b.math("MULTIPLY", b.ramp(lane, 0.35, 0.65, 0.35, 1.9), min(on.leaves * share, 1.0)))
            d = b.vec("SUBTRACT", at, b.vec("SCALE", c.outputs["Position"], scale=1.0))
            turn = b.math("MULTIPLY", r2, 2.0 * math.pi)
            u_ = b.vec("DOT_PRODUCT", d, b.comb(b.math("COSINE", turn), b.math("SINE", turn), 0.0))
            v_ = b.vec("DOT_PRODUCT", d, b.comb(b.math("MULTIPLY", b.math("SINE", turn), -1.0), b.math("COSINE", turn), 0.0))
            half = b.math("MULTIPLY_ADD", r3, 0.016, 0.024)                      # m: half its length, 2.4 … 4 cm
            u_ = b.math("DIVIDE", u_, half)
            v_ = b.math("ABSOLUTE", b.math("DIVIDE", v_, half))
            fat = b.math("MULTIPLY_ADD", b.math("FRACT", b.math("MULTIPLY", r3, 7.3)), 0.35, 0.34)
            belly = b.math("POWER", b.math("MAXIMUM", b.math("MULTIPLY_ADD", u_, b.math("MULTIPLY", u_, -1.0), 1.0), 0.0), 0.8)
            belly = b.math("MULTIPLY", b.math("MULTIPLY", belly, fat), b.math("MULTIPLY_ADD", u_, -0.35, 1.0))
            teeth = b.math("MULTIPLY", b.math("PINGPONG", b.math("MULTIPLY", u_, 9.0), 0.5), 0.10)
            leaf = b.math("GREATER_THAN", b.math("SUBTRACT", belly, teeth), v_)
            stalk = b.math("MULTIPLY", b.math("LESS_THAN", v_, 0.025), b.math("COMPARE", u_, 1.2, 0.28))
            leaf = b.math("MULTIPLY", b.math("MAXIMUM", leaf, stalk), here)
            hue = b.new("ShaderNodeValToRGB")
            hue.color_ramp.elements[0].color, hue.color_ramp.elements[1].color = (0.20, 0.075, 0.018, 1), (0.40, 0.27, 0.035, 1)
            for x, col in ((0.3, (0.10, 0.045, 0.018, 1)), (0.55, (0.34, 0.16, 0.022, 1)), (0.75, (0.16, 0.15, 0.03, 1))):
                hue.color_ramp.elements.new(x).color = col
            b.put(hue.inputs[0], b.math("FRACT", b.math("MULTIPLY", r1, 91.7)))
            rib = b.math("MAXIMUM", b.ramp(v_, 0.0, 0.05, 1.0, 0.0),
                         b.ramp(b.math("PINGPONG", b.math("MULTIPLY_ADD", v_, 0.9, u_), 0.13), 0.0, 0.03, 0.5, 0.0))
            tone = _mix(b, b.math("MULTIPLY", rib, 0.5), hue.outputs[0], (0.42, 0.30, 0.10))
            out.append((leaf, _solid(b, tone, 0.6, b.math("MULTIPLY", v_, 0.7), 0.008, Specular_IOR_Level=0.2)))
    return [(*k, i >= thin) for i, k in enumerate(out)]


# ------------------------------------------------------------------------------------------------------------- the sea

SEA = "fr_sea_water"             # on the scene: the pick's text of the sea and the quay's water ("" / none = as it always was)
SEA_N = "fr_sea_water_n"         # counts the picks, so that the same water is drawn again when the rivers into it changed


def sea_pick(scene) -> K.Pick | None:
    return K.read(scene.get(SEA, ""))


def set_sea(scene, p: K.Pick | None) -> None:
    """The water of the sea: ``p`` (None: as it always was). Its clarity goes into the project's Water clarity too, so a camera
    in it and the cut-away see as far. The caller builds the surroundings (``world.apply``) and pushes the undo step."""
    if p is None:
        for k in (SEA, SEA_N):
            if k in scene:
                del scene[k]
        return
    scene[SEA] = p.text()
    scene[SEA_N] = int(scene.get(SEA_N, 0)) + 1
    s = scene.fresing
    o = p.optics()
    rna = s.bl_rna.properties["sea_clarity"]
    s.sea_clarity = min(max(o.secchi, rna.hard_min), rna.hard_max)


def _sea_field(scene, p, level: float):
    """The rivers of the ground that end in the sea, mixed into it (None: there are none)."""
    from ..core import water_field
    from . import maker_terrain as MT
    t = MT.current(scene)
    if t is None or not any(getattr(q, "KIND", "") == "river" and getattr(q, "look", "") for q in t.stamps):
        return None
    return water_field.sea_field(t, p, level)


def sea(scene, mat, level: float, in_place: bool = False):
    """The sea's material ``mat`` (just written by ``surroundings._water_material``) as the water picked for it."""
    from . import surroundings as SU
    p = sea_pick(scene)
    if p is None:
        return mat
    f = _sea_field(scene, p, level)
    want = key(p, f)
    name = f"{mat.name} · {p.kind.lower()}"
    old = bpy.data.materials.get(name)
    if not in_place and old is not None and old.get(TAG) == want and old.get("fr_env_version") == mat.get("fr_env_version"):
        return old
    if mat.users and not in_place:
        mat = mat.copy()
    for k in (SU.ORDER_KEY, SU.EXTRA_KEY):                   # its nodes are not the sea's own any more: written new next time
        if k in mat:
            del mat[k]
    mat.name = name
    return dress(mat, p, f, depth=False, name="sea", crest=0.3)
