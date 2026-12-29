"""Lamps that work, in Blender (task 0836a): what ``core/lamps.py`` describes, drawn and lit.

* **The lamp itself** is faces of the model's own mesh. ``dress`` gives them their materials ("FR lamp <kind> …") and
  writes per face which lamp they belong to (``fr_lamp_o`` its middle, ``fr_lamp_d`` its direction, ``fr_lamp_i`` =
  number, radius). A material works out from the vehicle's custom properties (``fr_lamp_low`` …), the sun's height and
  the frame whether its lamp is on now: no driver, no Python per frame, right in the render queue. Equal vehicles
  share one mesh and still each have their own state; a vehicle drawn as an instance takes the state from its
  instancer's attributes.
* **The glow** round a lit lamp lies on a thin tent before it, in an object of its own (camera rays only: no shadow, no
  noise). Its size follows the distance, so a lamp far away stays a point of light.
* **Real light** (``refresh``): a spot lamp for the lamps that matter, dark when the lamp is off or the camera is far
  (a simple-expression driver on its power; Cycles and EEVEE skip a lamp without power). How many: the scene's
  setting Few / Normal / All (``core.REAL``).
* **The beam in the air** (``fr_lamp_beam``): a cone in front of a real light that shows only in fog, mist or rain.

What a lamp looks like when lit is given as it looks in the picture: the night's exposure (``fr_wx_exposure``) is
taken off again, so a tail lamp stays red and a headlamp does not burn out to a white square.
"""

from __future__ import annotations

import json
import math

import bpy
from mathutils import Matrix, Vector

from ..core import lamps as core
from ..core import weather as weather_core

LAMPS = "fr_lamps"                  # on a mesh: its lamps (JSON)
GLOW = "fr_lamp_glow"               # on a glow object
LIGHT = "fr_lamp_light"             # on a real light: the numbers of its lamps
EYE = "fr_lamp_eye"                 # on the empty that stands where the scene's camera is
BEAM = "fr_lamp_beam"               # on a beam in the air
STATE = "fr_lamp_state"             # on a vehicle's root: the state picked last
AIR = "fr_lamp_air"                 # Cycles' extra pass with the light of glows and beams (``after_weather``)
SCENE = "fr_lamps_here"             # on a scene with lamps
HELPER_KIND = "cnc"                 # fr_kind: not a part of the CAD tree (logic.Tree leaves it out)
COLLECTION = "FR Lamps"
VERSION = 2                         # raise when a material here changes: an older project's lamps are drawn anew
WATT = 0.03                         # a real light's power per candela of its beam (tried at night beside the floodlights)
HALO = 0.0021                       # the glow's radius per metre of distance (about 6 pixels in a 1920 picture)
BEAM_LIGHT = 0.12                   # how strongly a beam shows in the air
BEAM_FOG = 0.45                     # fog per km from which beams show
BEAM_LONG = 26.0                    # m: how far a beam shows in the air
TRANSPARENT_STEPS = 48              # Cycles: glass and glow behind each other (8, its own number, turns black)


# ---------------------------------------------------------------------------
# shader nodes
# ---------------------------------------------------------------------------

class _N:
    """A small builder: every method returns an output socket; numbers and sockets go in alike."""

    def __init__(self, nt):
        self.nt, self.n = nt, 0

    def new(self, kind: str, **kw):
        nd = self.nt.nodes.new(kind)
        nd.location = (180 * (self.n // 6) - 2600, -170 * (self.n % 6))
        self.n += 1
        for k, v in kw.items():
            setattr(nd, k, v)
        return nd

    def put(self, sock, v) -> None:
        if hasattr(v, "node"):
            self.nt.links.new(v, sock)
        elif isinstance(v, (tuple, list)) and len(v) == 3 and len(getattr(sock, "default_value", (0, 0, 0))) == 4:
            sock.default_value = (*v, 1.0)
        else:
            sock.default_value = v

    def m(self, op: str, a, b=None, c=None, clamp: bool = False):
        nd = self.new("ShaderNodeMath", operation=op, use_clamp=clamp)
        for s, v in zip(nd.inputs, (a, b, c)):
            if v is not None:
                self.put(s, v)
        return nd.outputs[0]

    def v(self, op: str, a, b=None, scale=None):
        nd = self.new("ShaderNodeVectorMath", operation=op)
        self.put(nd.inputs[0], a)
        if b is not None:
            self.put(nd.inputs[1], b)
        if scale is not None:
            self.put(nd.inputs["Scale"], scale)
        return nd.outputs["Value" if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else "Vector"]

    def step(self, x, a: float, b: float):
        """``core.smoothstep(a, b, x)``."""
        nd = self.new("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
        self.put(nd.inputs["Value"], x)
        self.put(nd.inputs["From Min"], a)
        self.put(nd.inputs["From Max"], b)
        return nd.outputs["Result"]

    def attr(self, kind: str, name: str, out: str = "Fac"):
        nd = self.new("ShaderNodeAttribute", attribute_type=kind, attribute_name=name)
        return nd.outputs[out]

    def split(self, v):
        nd = self.new("ShaderNodeSeparateXYZ")
        self.put(nd.inputs[0], v)
        return nd.outputs


def _wx(name: str) -> str:
    return weather_core.prop(name)


def _seconds(b: _N):
    f = b.attr("VIEW_LAYER", "frame_current")
    return b.m("DIVIDE", b.m("MULTIPLY", f, b.attr("VIEW_LAYER", "render.fps_base")),
               b.attr("VIEW_LAYER", "render.fps"))


def _dusk(b: _N):
    """``core.dusk``: the weather's sun (without weather there is none: day)."""
    nd = b.new("ShaderNodeAttribute", attribute_type="VIEW_LAYER", attribute_name=_wx("sun_el"))
    return b.m("MULTIPLY", nd.outputs["Alpha"], b.m("SUBTRACT", 1.0, b.step(nd.outputs["Fac"], *core.DUSK_EL)))


def _across(b: _N, q, aim, strip):
    """``q`` less its way along a strip lamp's middle line (``core.Lamp.strip``)."""
    x, y, _z = b.split(aim)
    c = b.new("ShaderNodeCombineXYZ")
    b.put(c.inputs[0], b.m("MULTIPLY", y, -1.0))
    b.put(c.inputs[1], x)
    left = b.v("NORMALIZE", c.outputs[0])
    up = b.v("CROSS_PRODUCT", aim, left)
    wide = b.m("GREATER_THAN", strip, 0.0)
    axis = b.v("ADD", b.v("SCALE", left, scale=wide), b.v("SCALE", up, scale=b.m("SUBTRACT", 1.0, wide)))
    long = b.m("ABSOLUTE", strip)
    t = b.m("MAXIMUM", b.m("MINIMUM", b.v("DOT_PRODUCT", q, axis), long), b.m("MULTIPLY", long, -1.0))
    return b.v("SUBTRACT", q, b.v("SCALE", axis, scale=t))


def _number(b: _N, own):
    """The lamp's number on the vehicle: its number in the shape, after the lamps of the shapes before it (``vehicle_pieces.py``)."""
    return b.m("ADD", own, b.attr("INSTANCER", "fr_lamp_n0"))


def _bit(b: _N, prop: str, number):
    """1 when the lamp ``number`` is in the object's mask ``prop``."""
    x, y, z = b.split(b.attr("INSTANCER", prop, "Vector"))
    word = b.m("FLOOR", b.m("DIVIDE", number, float(core.BITS)))
    in_ = b.m("SUBTRACT", number, b.m("MULTIPLY", word, float(core.BITS)))
    first = b.m("COMPARE", word, 0.0, 0.1)
    second = b.m("COMPARE", word, 1.0, 0.1)
    third = b.m("COMPARE", word, 2.0, 0.1)
    v = b.m("ADD", b.m("ADD", b.m("MULTIPLY", x, first), b.m("MULTIPLY", y, second)), b.m("MULTIPLY", z, third))
    return b.m("MODULO", b.m("FLOOR", b.m("ADD", b.m("DIVIDE", v, b.m("POWER", 2.0, in_)), 1.0e-4)), 2.0)


def _group(kind: str, function: str):
    """The node group "FR lamp <kind> <function>": On = how brightly the lamp shines towards the viewer now (0 … 1),
    Lit = the same without the direction, Out = how far from the lamp's middle (0 … 1 at its rim), Dim = the
    exposure taken off."""
    name = f"FR lamp {kind} {function}"
    ng = bpy.data.node_groups.get(name)
    if ng is not None and ng.get("fr_v") == VERSION:
        return ng
    k = core.KINDS[kind]
    if ng is None:
        ng = bpy.data.node_groups.new(name, "ShaderNodeTree")
        for s in ("On", "Lit", "Out", "Dim"):
            ng.interface.new_socket(s, in_out="OUTPUT", socket_type="NodeSocketFloat")
    ng.nodes.clear()
    ng["fr_v"] = VERSION
    b = _N(ng)
    number, radius, strip = b.split(b.attr("GEOMETRY", "fr_lamp_i", "Vector"))
    number = _number(b, number)
    mid, aim = b.attr("GEOMETRY", "fr_lamp_o", "Vector"), b.attr("GEOMETRY", "fr_lamp_d", "Vector")
    # -- the level of its function, by hand first
    lv = b.attr("INSTANCER", core.prop(function))
    dusk = _dusk(b) if kind not in core.ALL_DAY else 1.0
    auto = b.m("GREATER_THAN", lv, -1.5) if kind not in core.ALL_DAY else 1.0
    dark = b.m("ADD", b.m("MULTIPLY", auto, dusk),
               b.m("MULTIPLY", b.m("SUBTRACT", 1.0, auto), b.m("SUBTRACT", 1.0, dusk)))
    fixed = b.m("LESS_THAN", -0.5, lv)
    lit = b.m("ADD", b.m("MULTIPLY", fixed, b.m("MAXIMUM", lv, 0.0)),
              b.m("MULTIPLY", b.m("SUBTRACT", 1.0, fixed), dark))
    lit = b.m("MULTIPLY", b.m("MAXIMUM", lit, _bit(b, core.HAND_ON, number)),
              b.m("SUBTRACT", 1.0, _bit(b, core.HAND_OFF, number)), clamp=True)
    # -- where the viewer is, in the model's coordinates
    geo = b.new("ShaderNodeNewGeometry")
    tr = b.new("ShaderNodeVectorTransform", vector_type="VECTOR", convert_from="WORLD", convert_to="OBJECT")
    b.put(tr.inputs[0], geo.outputs["Incoming"])
    to = b.v("NORMALIZE", tr.outputs[0])
    if k.blink:
        lo, hi, on = core.BLINK[k.blink]
        seed = b.attr("INSTANCER", core.SEED)
        turns = b.m("ADD", b.m("MULTIPLY", _seconds(b), b.m("ADD", lo, b.m("MULTIPLY", seed, hi - lo))),
                    b.m("MULTIPLY", seed, core.PHASE))
        u = b.m("FRACT", turns)
        if k.blink == "INDICATOR":
            e = core.BLINK_EDGE
            lit = b.m("MULTIPLY", lit, b.m("MULTIPLY", b.step(u, 0.0, e), b.m("SUBTRACT", 1.0, b.step(u, on, on + e))))
    if k.arc is None:
        look = b.m("POWER", b.m("MAXIMUM", b.v("DOT_PRODUCT", to, aim), 0.0), k.facing)
    else:
        ax, ay, _az = b.split(aim)
        tx, ty, _tz = b.split(to)
        turn = b.m("SUBTRACT", b.m("ARCTAN2", ay, ax), b.m("ARCTAN2", ty, tx))     # + to its right (core.bearing)
        if k.blink == "BEACON":                                    # the reflector turns, clockwise from above: a flash as it passes
            c = b.m("COSINE", b.m("SUBTRACT", turn, b.m("MULTIPLY", u, 2.0 * math.pi)))
            look = b.m("ADD", 0.16, b.m("MULTIPLY", b.m("POWER", b.m("MAXIMUM", c, 0.0), 14.0), 1.5))
        elif k.arc[1] - k.arc[0] >= 360.0:
            look = 1.0
        else:
            half = math.radians(k.arc[1] - k.arc[0]) / 2.0
            off = b.m("WRAP", b.m("SUBTRACT", turn, math.radians(k.arc[0] + k.arc[1]) / 2.0), math.pi, -math.pi)
            look = b.m("SUBTRACT", 1.0, b.step(b.m("ABSOLUTE", off), half, half + math.radians(core.ARC_EDGE)))
    seen = b.m("MULTIPLY", lit, look)
    # -- how far this point lies from the lamp's axis
    pos = b.new("ShaderNodeTexCoord").outputs["Object"]
    q = b.v("SUBTRACT", pos, mid)
    if k.arc is None:
        q = _across(b, q, aim, strip)
        along = b.v("DOT_PRODUCT", q, aim)
        out = b.v("LENGTH", b.v("SUBTRACT", q, b.v("SCALE", aim, scale=along)))
    else:                                                         # all round: from the line of sight to its middle
        out = b.v("LENGTH", b.v("SUBTRACT", q, b.v("SCALE", to, scale=b.v("DOT_PRODUCT", q, to))))
    out = b.m("DIVIDE", out, b.m("MAXIMUM", radius, 0.001))
    ev = b.attr("VIEW_LAYER", _wx("exposure"))
    end = b.new("NodeGroupOutput")
    for s, v in zip(end.inputs, (seen, lit, out, b.m("POWER", 2.0, b.m("MULTIPLY", ev, -1.0)))):
        b.put(s, v)
    return ng


def _principled(b: _N, **kw):
    p = b.new("ShaderNodeBsdfPrincipled")
    for name, v in kw.items():
        b.put(p.inputs[name.replace("_", " ")], v)
    return p


def _camera_only(b: _N, v, k):
    """Light a lamp's own face gives to the camera and to mirrors only – the real lights do the lighting, and a small
    bright face would add noise. A light with an arc is not mirrored in its own glass: it would be seen from the wrong
    side."""
    lp = b.new("ShaderNodeLightPath")
    v = b.m("MULTIPLY", v, b.m("SUBTRACT", 1.0, lp.outputs["Is Diffuse Ray"]))
    if k.arc is not None:
        inside = b.m("MULTIPLY", lp.outputs["Is Glossy Ray"], b.m("LESS_THAN", lp.outputs["Ray Length"], 0.6))
        v = b.m("MULTIPLY", v, b.m("SUBTRACT", 1.0, inside))
    return v


def material(kind: str, role: str, function: str = "", colour=None):
    """The material of a lamp's faces of ``role`` (core.ROLES, or 'glow' / 'beam')."""
    k = core.KINDS[kind]
    fn = function or k.function
    tint = tuple(colour or k.colour)
    if role == "housing":
        name = "FR lamp housing"
    else:
        name = f"FR lamp {kind} {fn} {role}"
        if colour is not None and tint != tuple(k.colour):
            name += " " + "".join(f"{int(round(255 * c)):02x}" for c in tint)
    m = bpy.data.materials.get(name)
    if m is not None and m.get("fr_v") == VERSION:
        return m
    if m is None:
        m = bpy.data.materials.new(name)
    m["fr_v"] = VERSION
    m["fr_lamp"] = json.dumps({"kind": kind, "role": role, "function": fn, "colour": tint})
    nt = m.node_tree
    nt.nodes.clear()
    b = _N(nt)
    out = b.new("ShaderNodeOutputMaterial")
    m.cycles.emission_sampling = "NONE"
    m.diffuse_color = (*(k.lens or (0.7, 0.72, 0.74)), 1.0) if role != "housing" else (0.02, 0.02, 0.022, 1.0)
    if role in ("glow", "beam"):
        m.diffuse_color = (*m.diffuse_color[:3], 0.0)                    # the solid view knows no light: nothing hangs before the lamps there
    if role == "housing":
        p = _principled(b, Base_Color=(0.016, 0.017, 0.018), Roughness=0.45)
        nt.links.new(p.outputs[0], out.inputs[0])
        return m
    if k.retro:
        nt.links.new(_retro(b, k, tint), out.inputs[0])
        return m
    g = b.new("ShaderNodeGroup")
    g.node_tree = _group(kind, fn)
    on, lit, far, dim = (g.outputs[s] for s in ("On", "Lit", "Out", "Dim"))
    if role in ("glow", "beam"):
        m.surface_render_method = "BLENDED"
        m.use_backface_culling = False
        sh = _glow(b, k, tint, on, dim) if role == "glow" else _beam(b, k, tint, lit)
        nt.links.new(sh, out.inputs[0])
        return m
    # the light on the glass: bright in the middle, its own colour towards the rim, never one flat patch
    core_ = b.m("EXPONENT", b.m("MULTIPLY", b.m("MULTIPLY", far, far), -5.0 if k.lens is None else -3.0))
    if kind == "window":
        nt.links.new(_window(b, k, tint, lit, dim), out.inputs[0])
        return m
    if kind in core.ALL_DAY:                                         # a long strip that lights the room round it by itself (task 0905d1): no real light to count
        m.cycles.emission_sampling = "FRONT"
        p = _principled(b, Base_Color=(0.82, 0.82, 0.80) if kind == "inside" else (0.62, 0.20, 0.03), Roughness=0.4, Emission_Color=tint, Emission_Strength=b.m("MULTIPLY", b.m("MULTIPLY", lit, dim), k.bright))
        nt.links.new(p.outputs[0], out.inputs[0])
        return m
    veil = b.m("MULTIPLY", b.m("MULTIPLY", on, dim), b.m("ADD", 0.22 * k.bright, b.m("MULTIPLY", core_, 1.5 * k.bright)))
    veil = _camera_only(b, veil, k)
    if role == "source":
        p = _principled(b, Base_Color=(0.82, 0.82, 0.80), Roughness=0.18, Emission_Color=tint,
                        Emission_Strength=_camera_only(b, b.m("MULTIPLY", b.m("MULTIPLY", on, dim), 5.0 * k.bright), k))
        nt.links.new(p.outputs[0], out.inputs[0])
    elif role == "reflector":
        p = _principled(b, Base_Color=(0.86, 0.87, 0.88), Metallic=1.0, Roughness=0.10, Emission_Color=tint,
                        Emission_Strength=b.m("MULTIPLY", veil, 0.8))
        nt.links.new(p.outputs[0], out.inputs[0])
    elif role == "lens":
        glass = k.lens or (0.97, 0.98, 0.99)
        fr = b.new("ShaderNodeFresnel")
        fr.inputs["IOR"].default_value = 1.5
        gl = b.new("ShaderNodeBsdfAnisotropic")
        gl.inputs["Roughness"].default_value = 0.02
        t = b.new("ShaderNodeBsdfTransparent")
        b.put(t.inputs["Color"], tuple(c ** 0.6 for c in glass) if k.lens else glass)
        mix = b.new("ShaderNodeMixShader")
        b.put(mix.inputs[0], b.m("MULTIPLY", fr.outputs[0], 1.3, clamp=True))
        nt.links.new(t.outputs[0], mix.inputs[1])
        nt.links.new(gl.outputs[0], mix.inputs[2])
        body = mix.outputs[0]
        if k.lens:                                               # coloured plastic has a body of its own
            d = _principled(b, Base_Color=glass, Roughness=0.08)
            mb = b.new("ShaderNodeMixShader")
            mb.inputs[0].default_value = 0.35
            nt.links.new(body, mb.inputs[1])
            nt.links.new(d.outputs[0], mb.inputs[2])
            body = mb.outputs[0]
        em = b.new("ShaderNodeEmission")
        b.put(em.inputs["Color"], tint)
        b.put(em.inputs["Strength"], veil if k.lens else b.m("MULTIPLY", veil, 0.35))
        add = b.new("ShaderNodeAddShader")
        nt.links.new(body, add.inputs[0])
        nt.links.new(em.outputs[0], add.inputs[1])
        nt.links.new(add.outputs[0], out.inputs[0])
    else:                                                        # 'face': glass and reflector drawn on one face
        ring = b.m("SINE", b.m("MULTIPLY", far, 26.0))
        bump = b.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.25
        bump.inputs["Distance"].default_value = 0.002
        b.put(bump.inputs["Height"], ring)
        p = _principled(b, Base_Color=k.lens or (0.66, 0.68, 0.70), Metallic=0.0 if k.lens else 0.85,
                        Roughness=0.16, Coat_Weight=1.0, Coat_Roughness=0.03, Emission_Color=tint,
                        Emission_Strength=veil, Normal=bump.outputs[0])
        nt.links.new(p.outputs[0], out.inputs[0])
    return m


def _retro(b: _N, k, tint):
    """A reflector: glass beads or prisms throw light back where it came from. A mirror whose normal looks at the
    viewer does that: it is bright only when the light comes from beside the viewer."""
    geo = b.new("ShaderNodeNewGeometry")
    p = _principled(b, Base_Color=tuple(0.45 * c + 0.01 for c in tint), Roughness=0.25, Coat_Weight=0.6)
    back = b.new("ShaderNodeBsdfAnisotropic")
    b.put(back.inputs["Color"], tint)
    back.inputs["Roughness"].default_value = 0.22
    b.put(back.inputs["Normal"], geo.outputs["Incoming"])
    facing = b.m("MAXIMUM", b.v("DOT_PRODUCT", geo.outputs["Incoming"], geo.outputs["Normal"]), 0.0)
    mix = b.new("ShaderNodeMixShader")
    b.put(mix.inputs[0], b.m("MULTIPLY", b.step(facing, 0.35, 0.8), 0.8))
    b.nt.links.new(p.outputs[0], mix.inputs[1])
    b.nt.links.new(back.outputs[0], mix.inputs[2])
    return mix.outputs[0]


def _window(b: _N, k, tint, lit, dim):
    """A lit room behind glass: each window a little different, brighter at its top where the lamps are."""
    number = _number(b, b.split(b.attr("GEOMETRY", "fr_lamp_i", "Vector"))[0])
    wn = b.new("ShaderNodeTexWhiteNoise", noise_dimensions="2D")
    c = b.new("ShaderNodeCombineXYZ")
    b.put(c.inputs[0], number)
    b.put(c.inputs[1], b.attr("INSTANCER", core.SEED))
    b.put(wn.inputs["Vector"], c.outputs[0])
    own = b.m("ADD", 0.45, b.m("MULTIPLY", wn.outputs["Value"], 0.75))
    q = b.v("SUBTRACT", b.new("ShaderNodeTexCoord").outputs["Object"], b.attr("GEOMETRY", "fr_lamp_o", "Vector"))
    up = b.m("ADD", 0.75, b.m("MULTIPLY", b.split(q)[2], 0.6), clamp=True)
    s = b.m("MULTIPLY", b.m("MULTIPLY", b.m("MULTIPLY", lit, dim), k.bright), b.m("MULTIPLY", own, up))
    p = _principled(b, Base_Color=(0.02, 0.024, 0.027), Roughness=0.05, Emission_Color=tint, Emission_Strength=s)
    return p.outputs[0]


def _sight(b: _N):
    """(from the lamp's middle to this point, the direction to the viewer), both in the model's coordinates."""
    geo = b.new("ShaderNodeNewGeometry")
    tr = b.new("ShaderNodeVectorTransform", vector_type="VECTOR", convert_from="WORLD", convert_to="OBJECT")
    b.put(tr.inputs[0], geo.outputs["Incoming"])
    q = b.v("SUBTRACT", b.new("ShaderNodeTexCoord").outputs["Object"], b.attr("GEOMETRY", "fr_lamp_o", "Vector"))
    return q, b.v("NORMALIZE", tr.outputs[0]), geo


def _light_in_air(b: _N, tint, strength, geo, inside=0.0):
    """Transparent plus light for the camera's rays only, once: on the side that faces the viewer, or on the far side
    when the viewer stands ``inside``."""
    lp = b.new("ShaderNodeLightPath")
    side = b.m("MAXIMUM", b.m("SUBTRACT", 1.0, geo.outputs["Backfacing"]), inside)
    s = b.m("MULTIPLY", strength, b.m("MULTIPLY", side, lp.outputs["Is Camera Ray"]))
    em = b.new("ShaderNodeEmission")
    b.put(em.inputs["Color"], tint)
    b.put(em.inputs["Strength"], s)
    # the same light once more as a pass of its own, for the fog (``after_weather``), less what the way to it takes
    per_km = b.m("ADD", b.m("MAXIMUM", b.m("SUBTRACT", b.attr("VIEW_LAYER", _wx("fog")), weather_core.CLEAR_FOG), 0.0),
                 b.m("MULTIPLY", b.attr("VIEW_LAYER", _wx("mist")), 0.7))
    way = b.m("EXPONENT", b.m("MULTIPLY", b.m("MULTIPLY", per_km, -0.001),
                              b.new("ShaderNodeCameraData").outputs["View Distance"]))
    av = b.new("ShaderNodeOutputAOV")
    av.aov_name = AIR
    b.put(av.inputs["Color"], b.v("SCALE", tint, scale=b.m("MULTIPLY", s, way)))
    t = b.new("ShaderNodeBsdfTransparent")
    add = b.new("ShaderNodeAddShader")
    b.nt.links.new(em.outputs[0], add.inputs[0])
    b.nt.links.new(t.outputs[0], add.inputs[1])
    return add.outputs[0]


def _glow(b: _N, k, tint, on, dim):
    q, to, geo = _sight(b)
    _n, radius, strip = b.split(b.attr("GEOMETRY", "fr_lamp_i", "Vector"))
    if k.arc is None:
        # where the line of sight passes the lamp's glass, then the way along a strip taken off
        aim = b.attr("GEOMETRY", "fr_lamp_d", "Vector")
        t = b.m("DIVIDE", b.v("DOT_PRODUCT", q, aim), b.m("MAXIMUM", b.v("DOT_PRODUCT", to, aim), 0.15))
        q = _across(b, b.v("SUBTRACT", q, b.v("SCALE", to, scale=t)), aim, strip)
    miss = b.v("LENGTH", b.v("SUBTRACT", q, b.v("SCALE", to, scale=b.v("DOT_PRODUCT", q, to))))
    cam = b.new("ShaderNodeCameraData").outputs["View Distance"]
    size = b.m("MINIMUM", b.m("ADD", b.m("MULTIPLY", radius, 1.7), b.m("MULTIPLY", cam, HALO)), k.glow)
    x = b.m("DIVIDE", miss, size)
    edge = b.m("SUBTRACT", 1.0, b.m("MULTIPLY", x, x), clamp=True)
    peak = b.m("DIVIDE", 1.0, b.m("ADD", 1.0, b.m("MULTIPLY", b.m("MULTIPLY", x, x), 22.0)))
    # by day a glow is hardly seen; far away it stands for the lamp itself, which is smaller than a pixel
    night = b.m("ADD", 0.08, b.m("MULTIPLY", b.attr("VIEW_LAYER", _wx("night")), 0.92))
    away = b.m("ADD", 0.35, b.m("MULTIPLY", b.step(cam, 15.0, 90.0), 0.9))
    s = b.m("MULTIPLY", b.m("MULTIPLY", on, dim), b.m("MULTIPLY", b.m("MULTIPLY", edge, edge), peak))
    s = b.m("MULTIPLY", s, b.m("MULTIPLY", b.m("MULTIPLY", night, away), 0.55 * k.bright ** 0.75))
    return _light_in_air(b, tint, s, geo)


def _beam_half(k) -> float:
    """Half the angle of a beam in the air: rounder than the light on the road."""
    return min(k.beam.half_h * 1.6 + 5.0, 32.0)


def _beam(b: _N, k, tint, lit):
    """Light scattered on its way by fog, mist or rain, added up along the line of sight. A point of that line at the
    angle ``a`` seen from the lamp (0 where the line passes it nearest, at the distance ``d``) gets light / r2, and dr =
    r2 / d da: the sum is the integral of the beam's profile over the angle, divided by d. The profile is a bell curve
    of the angle to the beam's axis, so the integral is an error function: exact, no steps, no noise."""
    q, to, geo = _sight(b)
    aim = b.attr("GEOMETRY", "fr_lamp_d", "Vector")
    far = b.new("ShaderNodeCameraData").outputs["View Distance"]
    eye = b.v("ADD", q, b.v("SCALE", to, scale=far))             # the viewer, from the lamp
    tc = b.v("DOT_PRODUCT", eye, to)                              # metres to the nearest point (looking along -to)
    near = b.v("SUBTRACT", eye, b.v("SCALE", to, scale=tc))
    d = b.m("MAXIMUM", b.v("LENGTH", near), 0.001)
    cx = b.m("DIVIDE", b.v("DOT_PRODUCT", near, aim), d)          # the beam's axis in the plane of lamp and line
    sx = b.m("MULTIPLY", b.v("DOT_PRODUCT", to, aim), -1.0)
    a0 = b.m("ARCTAN2", sx, cx)
    r = b.m("SQRT", b.m("ADD", b.m("MULTIPLY", cx, cx), b.m("MULTIPLY", sx, sx)))
    off = b.m("ARCCOSINE", b.m("MINIMUM", r, 1.0))                # how far the axis leans out of that plane
    w = 0.62 * math.radians(_beam_half(k))
    start = b.m("ARCTANGENT", b.m("DIVIDE", b.m("MULTIPLY", tc, -1.0), d))

    def erf(x):
        return b.m("TANH", b.m("MULTIPLY", x, 1.2 / w))
    end = math.pi / 2.0
    if k.group == "road":                                         # a road lamp's light ends on the road (z = 0)
        ez, tz = b.split(b.v("ADD", eye, b.attr("GEOMETRY", "fr_lamp_o", "Vector")))[2], b.split(to)[2]
        down = b.m("SUBTRACT", b.m("DIVIDE", ez, b.m("MAXIMUM", tz, 1.0e-4)), tc)
        end = b.m("ARCTANGENT", b.m("DIVIDE", down, d))
    part = b.m("SUBTRACT", erf(b.m("SUBTRACT", end, a0)), erf(b.m("SUBTRACT", start, a0)))
    bell = b.m("EXPONENT", b.m("MULTIPLY", b.m("POWER", b.m("DIVIDE", off, w), 2.0), -1.0))
    v = b.m("DIVIDE", b.m("MULTIPLY", part, bell), b.m("ADD", d, 0.35))
    ahead = b.v("DOT_PRODUCT", eye, aim)
    beside = b.v("LENGTH", b.v("SUBTRACT", eye, b.v("SCALE", aim, scale=ahead)))
    in_it = b.m("MULTIPLY", b.m("LESS_THAN", beside, b.m("MULTIPLY", ahead, 1.485 * math.tan(math.radians(_beam_half(k))))),
                b.m("LESS_THAN", ahead, BEAM_LONG))
    # it ends before the cone does
    enter = b.m("MAXIMUM", start, b.m("SUBTRACT", a0, w))
    away = b.m("DIVIDE", d, b.m("MAXIMUM", b.m("COSINE", enter), 0.01))
    v = b.m("MULTIPLY", v, b.m("SUBTRACT", 1.0, b.step(away, 0.2 * BEAM_LONG, 0.85 * BEAM_LONG)), clamp=False)
    v = b.m("MAXIMUM", v, 0.0)
    air = b.m("ADD", b.m("MULTIPLY", b.m("MAXIMUM", b.m("SUBTRACT", b.attr("VIEW_LAYER", _wx("fog")), BEAM_FOG), 0.0), 0.10),
              b.m("ADD", b.m("MULTIPLY", b.attr("VIEW_LAYER", _wx("mist")), 0.045),
                  b.m("MULTIPLY", b.attr("VIEW_LAYER", _wx("rain")), 0.22)), clamp=True)
    dim = b.m("POWER", 2.0, b.m("MULTIPLY", b.attr("VIEW_LAYER", _wx("exposure")), -1.0))
    dark = b.m("ADD", 0.06, b.m("MULTIPLY", b.attr("VIEW_LAYER", _wx("night")), 0.94))
    v = b.m("MULTIPLY", b.m("MULTIPLY", v, air), b.m("MULTIPLY", b.m("MULTIPLY", lit, dim), dark))
    return _light_in_air(b, tint, b.m("MULTIPLY", v, BEAM_LIGHT * k.bright), geo, in_it)


# ---------------------------------------------------------------------------
# a model's lamps
# ---------------------------------------------------------------------------

def lamps_of(ob) -> list:
    """The lamps of a mesh object ([] = none)."""
    me = getattr(ob, "data", None)
    text = me.get(LAMPS) if isinstance(me, bpy.types.Mesh) else None
    if not text:
        return []
    return [core.Lamp(**{k: tuple(v) if isinstance(v, list) else v for k, v in d.items()}) for d in json.loads(text)]


def _store(me, lamps) -> None:
    from dataclasses import asdict
    me[LAMPS] = json.dumps([asdict(p) for p in lamps])


def _write(me, rows: list) -> None:
    """Per face: ``rows[i]`` = (lamp, its number) or None."""
    import numpy as np
    n = len(me.polygons)
    data = {"fr_lamp_o": np.zeros((n, 3), "f"), "fr_lamp_d": np.zeros((n, 3), "f"), "fr_lamp_i": np.zeros((n, 3), "f")}
    for i, row in enumerate(rows):
        if row is None:
            continue
        p, number = row
        data["fr_lamp_o"][i] = p.at
        data["fr_lamp_d"][i] = core.frame(p.aim)[0]
        data["fr_lamp_i"][i] = (number, p.radius, p.strip)
    for name, a in data.items():
        at = me.attributes.get(name)
        if at is not None and (at.domain != "FACE" or at.data_type != "FLOAT_VECTOR"):
            me.attributes.remove(at)
            at = None
        if at is None:
            at = me.attributes.new(name, "FLOAT_VECTOR", "FACE")
        at.data.foreach_set("vector", a.ravel())


def dress(me, lamps, keys) -> None:
    """Make faces of the mesh ``me`` lamps. ``lamps`` = the model's ``core.Lamp`` list; ``keys`` = one text per face:
    ``core.key(lamp name, role)`` ('dipped.L:source') or '' for a face that is no lamp. The other faces keep their
    material slots."""
    lamps = list(lamps)
    bad = core.check(lamps)
    if bad:
        raise ValueError("; ".join(bad))
    if len(keys) != len(me.polygons):
        raise ValueError(f"{len(keys)} names for {len(me.polygons)} faces")
    by = {p.name: (p, i) for i, p in enumerate(lamps)}
    slots: dict = {}
    for i, m in enumerate(me.materials):
        if m is not None:
            slots.setdefault(m.name, i)
    index = [p.material_index for p in me.polygons]
    rows: list = [None] * len(keys)
    cache: dict = {}
    for i, text in enumerate(keys):
        if not text:
            continue
        got = cache.get(text)
        if got is None:
            name, _, role = text.rpartition(":")
            if name not in by:
                raise ValueError(f"face {i} belongs to a lamp '{name}' that is not in the list")
            p, number = by[name]
            if role not in core.ROLES:
                raise ValueError(f"face {i}: no lamp role '{role}'")
            m = material(p.kind, role, p.fn, p.colour)
            if m.name not in slots:
                me.materials.append(m)
                slots[m.name] = len(me.materials) - 1
            got = cache[text] = (slots[m.name], (p, number))
        index[i], rows[i] = got
    me.polygons.foreach_set("material_index", index)
    _write(me, rows)
    _store(me, lamps)
    me.update()


def mesh_of(name: str, lamps, level: str = "near"):
    """A mesh with complete lamps (``core.shape``): for a model that draws none of its own."""
    pts, faces, keys = [], [], []
    for p in lamps:
        a, f, k = core.shape(p, level)
        o = len(pts)
        pts += a
        faces += [tuple(o + i for i in q) for q in f]
        keys += k
    me = bpy.data.meshes.new(name)
    me.from_pydata(pts, [], faces)
    dress(me, lamps, keys)
    return me


def _glow_mesh(me, lamps):
    """The glow of a mesh's lamps (kept with the mesh: equal vehicles share it)."""
    old = bpy.data.meshes.get(str(me.get(GLOW, "")))
    if old is not None and old.get(LAMPS) == me[LAMPS] and old.get("fr_v") == VERSION:
        return old
    pts, faces, rows, mats = [], [], [], []
    for i, p in enumerate(lamps):
        a, f = core.glow_shape(p)
        o = len(pts)
        pts += a
        faces += [tuple(o + j for j in q) for q in f]
        rows += [(p, i)] * len(f)
        mats += [material(p.kind, "glow", p.fn, p.colour)] * len(f) if f else []
    if not faces:
        return None
    gm = bpy.data.meshes.new(f"FR lamp glow {me.name}")
    gm.from_pydata(pts, [], faces)
    names: dict = {}
    for m in mats:
        if m.name not in names:
            names[m.name] = len(names)
            gm.materials.append(m)
    gm.polygons.foreach_set("material_index", [names[m.name] for m in mats])
    _write(gm, rows)
    gm[LAMPS] = me[LAMPS]
    gm["fr_v"] = VERSION
    me[GLOW] = gm.name
    return gm


LOOSE: dict = {}                     # "col": where new glows, lights and beams go while many are made (``vehicles.apart``)


def _collection(scene):
    if LOOSE:
        return LOOSE["col"]
    col = bpy.data.collections.get(COLLECTION)
    if col is None:
        col = bpy.data.collections.new(COLLECTION)
    if col.name not in scene.collection.children:
        scene.collection.children.link(col)
    return col


def _helper(ob, parent) -> None:
    ob["fr_kind"] = HELPER_KIND
    ob.hide_select = True
    ob.parent = parent
    ob.matrix_parent_inverse = Matrix.Identity(4)


def _rays(ob) -> None:
    """Seen by the camera only (also through glass): no shadow, nothing in mirrors, no light on other things."""
    ob.visible_diffuse = ob.visible_glossy = ob.visible_volume_scatter = ob.visible_shadow = False


def _family(ob) -> list:
    """``ob`` and everything below it."""
    from . import tree_maps
    out, todo, maps = [], [ob], tree_maps.reading()                    # (one map for many, inside ``operation(reads=True)``)
    while todo:
        o = todo.pop()
        out.append(o)
        todo += maps.children(o)
    return out


def carriers(root) -> list:
    """The mesh objects with lamps at and below ``root``."""
    return [o for o in _family(root) if o.type == "MESH" and o.data.get(LAMPS) and GLOW not in o]


def _with_glow(root) -> list:
    return [o for o in _family(root) if o.type == "MESH" and o.data.get(LAMPS)]


def add(scene, root, state: str = "AUTO", sea: bool = False, seed: float | None = None, lights: bool = True, family=None) -> list:
    """Bring the lamps at and below ``root`` to life in ``scene``: their glow, their state, their real light. Call it
    once after the model stands there (its meshes went through ``dress`` or ``mesh_of``). ``lights`` False: call
    ``refresh(scene)`` yourself after the last of many. ``family``: ``root`` and all below it, when the caller knows (one look through the
    whole project less for each of many). Returns the objects with lamps."""
    col = _collection(scene)
    family = list(family or _family(root))
    got = [o for o in family if o.type == "MESH" and o.data.get(LAMPS) and GLOW not in o]
    have = {o.parent for o in family if GLOW in o}
    for ob in got:
        if ob in have:
            continue
        gm = _glow_mesh(ob.data, lamps_of(ob))
        if gm is None:
            continue
        g = bpy.data.objects.new(f"FR lamp glow {ob.name}", gm)
        g[GLOW] = 1
        _helper(g, ob)
        _rays(g)
        g.hide_viewport, g.hide_render = ob.hide_viewport, ob.hide_render
        col.objects.link(g)
        family.append(g)
    if seed is None:
        import zlib
        seed = (zlib.crc32(root.name.encode()) % 997) / 997.0
    lit = [o for o in family if o.type == "MESH" and o.data.get(LAMPS)]
    for o in lit:
        o[core.SEED] = float(seed)
    set_state(root, state, sea, lit)
    scene[SCENE] = 1
    _steps(scene)
    if lights:
        refresh(scene, got)
    return got


def _steps(scene) -> None:
    from . import render
    c = getattr(scene, "cycles", None)
    if c is not None and getattr(c, "transparent_max_bounces", 999) < TRANSPARENT_STEPS:
        render._set(c, "transparent_max_bounces", TRANSPARENT_STEPS)


def after_weather(scene) -> None:
    """The weather's fog is laid over the finished picture by how far away the surface behind each pixel is – it would
    take a beam out where a far hill is behind it. The light of glows and beams comes as a pass of its own (Cycles)
    and is put back there. ``weather.after_world`` and ``refresh`` call this; without fog there is nothing to do."""
    from . import weather_sky
    ng = getattr(scene, "compositing_node_group", None)
    if not scene.get(SCENE) or ng is None or ng.name != weather_sky.FOG_GROUP or not scene.view_layers:
        return
    vl = scene.view_layers[0]
    if AIR not in {a.name for a in vl.aovs}:
        a = vl.aovs.add()
        a.name, a.type = AIR, "COLOR"
    if ng.nodes.get(AIR) is not None:
        return
    layers = next((n for n in ng.nodes if n.bl_idname == "CompositorNodeRLayers"), None)
    mix = next((n for n in ng.nodes if n.bl_idname == "ShaderNodeMix" and n.data_type == "RGBA"), None)
    light = layers.outputs.get(AIR) if layers is not None else None
    if mix is None or light is None:
        return
    keep = next(s for s in mix.inputs if s.name == "Factor" and s.enabled and s.type == "VALUE")
    done = next(s for s in mix.outputs if s.type == "RGBA")
    to = [k.to_socket for k in done.links]
    gone = ng.nodes.new("ShaderNodeMath")
    gone.operation, gone.location = "SUBTRACT", (300, -250)
    gone.inputs[0].default_value = 1.0
    ng.links.new(keep.links[0].from_socket, gone.inputs[1])
    add = ng.nodes.new("ShaderNodeMix")
    add.name, add.data_type, add.blend_type, add.location = AIR, "RGBA", "ADD", (380, -60)
    add.clamp_factor, add.clamp_result = True, False
    ins = {s.name: s for s in add.inputs if s.enabled}
    ng.links.new(gone.outputs[0], ins["Factor"])
    ng.links.new(done, ins["A"])
    ng.links.new(light, ins["B"])
    for s in to:
        ng.links.new(next(o for o in add.outputs if o.type == "RGBA"), s)


# ---------------------------------------------------------------------------
# states
# ---------------------------------------------------------------------------

def set_state(root, state: str, sea: bool = False, lit=None) -> None:
    """Put a vehicle (everything below ``root``) in a state: ``core.STATES``, or ``core.SEA_STATES`` for a ship."""
    levels = core.state_levels(state, sea)
    root[STATE] = state
    for o in _with_glow(root) if lit is None else lit:
        used = {p.fn for p in lamps_of(o)}
        for fn, v in levels.items():
            if fn in used:
                o[core.prop(fn)] = v
        o.update_tag()


def state_of(root) -> str:
    return str(root.get(STATE, ""))


def set_function(root, function: str, level: float) -> None:
    """One function on top of the state: the main beam, the reversing lamps."""
    if function not in core.FUNCTIONS:
        raise ValueError(f"no lamp function '{function}'")
    for o in _with_glow(root):
        if any(p.fn == function for p in lamps_of(o)):
            o[core.prop(function)] = float(level)
            o.update_tag()


def key_state(root, state: str, frame: float, sea: bool = False) -> None:
    """The state from ``frame`` on, as keys (a switch: nothing between two keys)."""
    set_state(root, state, sea)
    for o in _with_glow(root):
        for fn in sorted({p.fn for p in lamps_of(o)}):
            path = f'["{core.prop(fn)}"]'
            o.keyframe_insert(path, frame=frame)
            for fc in _curves(o):
                if fc.data_path == path:
                    for kp in fc.keyframe_points:
                        kp.interpolation = "CONSTANT"


def _curves(ob) -> list:
    ad = ob.animation_data
    if ad is None or ad.action is None:
        return []
    from bpy_extras import anim_utils
    bag = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
    return list(bag.fcurves) if bag is not None else []


def set_lamp(root, name: str, on: bool | None) -> int:
    """One lamp by hand, on top of any state: True on, False off, None back to the state. Returns how many lamps of
    that name there were."""
    hits = 0
    for o in _with_glow(root):
        lamps = lamps_of(o)
        numbers = {i for i, p in enumerate(lamps) if p.name == name}
        if not numbers:
            continue
        hits += 0 if GLOW in o else len(numbers)
        a = core.unmask(o.get(core.HAND_ON, (0, 0, 0))) - numbers
        z = core.unmask(o.get(core.HAND_OFF, (0, 0, 0))) - numbers
        if on is True:
            a |= numbers
        elif on is False:
            z |= numbers
        o[core.HAND_ON], o[core.HAND_OFF] = core.masks(a), core.masks(z)
        o.update_tag()
        for c in list(o.children):
            if LIGHT in c:
                _drive(c, o)
            elif BEAM in c:
                _follow(c, o)
    return hits


# ---------------------------------------------------------------------------
# real light
# ---------------------------------------------------------------------------

def setting(scene) -> str:
    return str(scene.fresing.lamp_lights)


def _scene_carriers(scene) -> list:
    return [o for o in scene.objects if o.type == "MESH" and GLOW not in o and o.data.get(LAMPS)]


def clear_lights(scene, only=None) -> None:
    """Take every real light and beam of the lamps away (the lamps themselves stay); ``only`` = those of these objects."""
    if only is None:
        gone = [o for o in scene.objects if LIGHT in o or BEAM in o]
    else:
        from . import tree_maps
        with tree_maps.operation(reads=True):
            gone = [o for ob in only for o in _family(ob) if LIGHT in o or BEAM in o]
    data = {o.data for o in gone}
    if gone:
        bpy.data.batch_remove(gone)
    data = [d for d in data if d.users == 0]
    if data:
        bpy.data.batch_remove(data)


def refresh(scene, only=None) -> int:
    """Make the real lights anew for every lamp in the scene at its setting; ``only`` = for these objects with lamps, the others keep theirs
    (one truck among 200: 0.1 s instead of 17). Returns how many were made."""
    clear_lights(scene, only)
    for m in [m for m in bpy.data.materials if m.get("fr_lamp") and m.get("fr_v") != VERSION]:
        d = json.loads(m["fr_lamp"])                              # a project from before a change here
        material(d["kind"], d["role"], d["function"], d["colour"])
    obs = _scene_carriers(scene) if only is None else only
    if not obs and only is None:
        scene.pop(SCENE, None)
        return 0
    scene[SCENE] = 1
    col, n = _collection(scene), 0
    plans: dict = {}
    HERE.update(scene=scene, eye=_eye(scene))
    try:
        for ob in obs:
            if ob.hide_render:
                continue
            reals = plans.get(ob.data.name)
            if reals is None:
                lamps = lamps_of(ob)
                reals = plans[ob.data.name] = [(r, lamps) for r in core.real_lights(lamps, setting(scene))]
            for r, lamps in reals:
                n += 1
                _light(scene, col, ob, r, lamps)
    finally:
        HERE.clear()
    after_weather(scene)
    return n


def power_now(scene) -> list:
    """[(name, power now)] of the real lights, with what flashes, dusk and the distance worked in."""
    dg = bpy.context.evaluated_depsgraph_get()
    return [(o.name, float(o.evaluated_get(dg).data.energy)) for o in scene.objects if LIGHT in o]


def _light(scene, col, ob, r, lamps) -> None:
    k, bm = core.KINDS[r.kind], r.beam
    light = bpy.data.lights.new(f"FR lamp light {k.label}", "SPOT")
    light.color = r.colour
    wide = max(bm.half_w, bm.half_h)
    light.spot_size = math.radians(min(2.0 * wide, 178.0))
    light.spot_blend = bm.edge
    light.shadow_soft_size = bm.size
    lob = bpy.data.objects.new(light.name, light)
    lob[LIGHT] = list(r.lamps)
    lob["fr_lamp_power"] = float(WATT * bm.candela * r.power)
    lob["fr_lamp_reach"] = float(r.reach)
    _helper(lob, ob)
    X, Y, _Z = (Vector(v) for v in core.frame(r.aim))
    ahead = max(0.04 + 0.25 * lamps[r.lamps[0]].radius, *(lamps[i].ahead for i in r.lamps))
    if k.blink == "BEACON":
        # it turns about the lamp's own upright line, clockwise seen from above (R65 5.4); its middle points a little down
        rot = Matrix.Rotation(math.radians(90.0 + bm.tilt), 4, "X")
        lob.matrix_basis = Matrix.Translation(Vector(r.at)) @ rot
        lob.rotation_mode = "XYZ"
        lob.location, lob.rotation_euler = Vector(r.at), (math.radians(90.0 + bm.tilt), 0.0, 0.0)
        start = math.atan2(r.aim[1], r.aim[0]) - math.pi / 2.0
        lo, hi, _on = core.BLINK["BEACON"]
        fc = lob.driver_add("rotation_euler", 2)
        _expr(fc, f"{start:.4f}-6.283185*fmod(frame*b/f*({lo:g}+{hi - lo:g}*s)+{core.PHASE:g}*s,1)", scene, ob, "")
    else:
        d = (X * math.cos(math.radians(bm.tilt)) + X.cross(Y) * math.sin(math.radians(bm.tilt))).normalized()
        z = -d
        x = -Y if abs(z.dot(Y)) < 0.99 else X
        y = z.cross(x).normalized()
        x = y.cross(z).normalized()
        rot = Matrix((x, y, z)).transposed().to_4x4()
        lob.matrix_basis = Matrix.Translation(Vector(r.at) + X * ahead) @ rot
    tw, th = math.tan(math.radians(min(bm.half_w, 89.0))), math.tan(math.radians(min(bm.half_h, 89.0)))
    # as small as this Blender draws no cone of lines in the view; both engines light the same (measured, task 0836g)
    lob.scale = (.001 * tw / max(tw, th), .001 * th / max(tw, th), .001)
    col.objects.link(lob)
    _drive(lob, ob)
    if r.cone and k.beam.candela >= 3000.0:
        _cone(scene, col, ob, r, lamps)


HERE: dict = {}                      # while ``refresh`` runs: its scene and that scene's "FR lamp eye" (else looked for at every light)


def _eye(scene):
    """An empty that stands where the scene's camera is, whichever camera that is: what lamps measure their distance
    to."""
    if HERE.get("scene") == scene and HERE.get("eye") is not None:
        return HERE["eye"]
    old = next((o for o in scene.objects if EYE in o), None)
    if old is not None:
        return old
    e = bpy.data.objects.new("FR lamp eye", None)
    e[EYE], e["fr_kind"] = 1, HELPER_KIND
    e.hide_select = e.hide_render = True
    e.empty_display_size = 0.001
    _collection(scene).objects.link(e)
    for i in range(3):
        d = e.driver_add("location", i).driver
        d.type, d.expression = "SCRIPTED", "c"
        v = d.variables.new()
        v.name, t = "c", v.targets[0]
        t.id_type, t.id, t.data_path = "SCENE", scene, f"camera.matrix_world[3][{i}]"
        t.use_fallback_value, t.fallback_value = True, 0.0
    return e


def _scene_of(ob):
    if HERE:
        return HERE["scene"]
    for s in ob.users_scene:
        return s
    return bpy.context.scene


def _expr(fc, expr: str, scene, ob, function: str) -> None:
    for m in list(fc.modifiers):
        fc.modifiers.remove(m)
    d = fc.driver
    d.type = "SCRIPTED"
    for v in list(d.variables):
        d.variables.remove(v)

    def var(name, kind, owner, path, fallback=None):
        v = d.variables.new()
        v.name, v.type = name, "SINGLE_PROP"
        t = v.targets[0]
        t.id_type, t.id, t.data_path = kind, owner, path
        if fallback is not None:
            t.use_fallback_value, t.fallback_value = True, fallback

    from .weather_sky import _uses
    if function and _uses(expr, "l"):
        var("l", "OBJECT", ob, f'["{core.prop(function)}"]', 0.0)
    if _uses(expr, "s"):
        var("s", "OBJECT", ob, f'["{core.SEED}"]', 0.0)
    if _uses(expr, "e"):
        var("e", "SCENE", scene, f'["{_wx("sun_el")}"]', 45.0)
    for name in ("fog", "mist", "rain"):
        if _uses(expr, name):
            var(name, "SCENE", scene, f'["{_wx(name)}"]', 0.0)
    if _uses(expr, "f"):
        var("f", "SCENE", scene, "render.fps")
        var("b", "SCENE", scene, "render.fps_base")
    if _uses(expr, "d"):
        v = d.variables.new()
        v.name, v.type = "d", "LOC_DIFF"
        v.targets[0].id, v.targets[1].id = _eye(scene), ob
    d.expression = expr


def _now() -> str:
    """The level of a function now, as a driver's expression (``core.level_now``)."""
    lo, hi = core.DUSK_EL
    return f"(l if l>-.5 else 1-smoothstep({lo:g},{hi:g},e) if l>-1.5 else smoothstep({lo:g},{hi:g},e))"


def _drive(lob, ob) -> None:
    """The power of a real light: its lamps' level now × flashing × near enough to the camera."""
    lamps = lamps_of(ob)
    mine = [int(i) for i in lob[LIGHT]]
    hand, off = core.unmask(ob.get(core.HAND_ON, (0, 0, 0))), core.unmask(ob.get(core.HAND_OFF, (0, 0, 0)))
    on = sum(1 for i in mine if i in hand) / len(mine)
    auto = sum(1 for i in mine if i not in hand and i not in off) / len(mine)
    watt, reach = float(lob["fr_lamp_power"]), float(lob["fr_lamp_reach"])
    fn, scene = lamps[mine[0]].fn, _scene_of(lob)
    now = _now()
    part = f"({auto:.4g}*{now}+{on:.4g})" if auto and on else now if auto else f"{on:.4g}"
    expr = f"{watt * (auto if auto and not on else 1.0):.5g}*{part}"
    if lamps[mine[0]].spec.blink == "INDICATOR":
        r0, r1, share = core.BLINK["INDICATOR"]
        e = core.BLINK_EDGE
        mid, a, z = (share + e) / 2.0, (share - e) / 2.0, (share + e) / 2.0
        expr += f"*(1-smoothstep({a:.4g},{z:.4g},abs(fmod(frame*b/f*({r0:g}+{r1 - r0:g}*s)+{core.PHASE:g}*s,1)-{mid:.4g})))"
    if reach < 1.0e5:
        expr += f"*(1-smoothstep({0.8 * reach:g},{reach:g},d))"
    lob.data.driver_remove("energy")
    _expr(lob.data.driver_add("energy"), expr, scene, ob, fn)


def _cone(scene, col, ob, r, lamps) -> None:
    """The beams in the air before a real light, one for each of its lamps (a plain cone: the material does the rest)."""
    from dataclasses import replace
    k = core.KINDS[r.kind]
    name = f"FR lamp beam {k.id} {r.function} {ob.data.name} {r.lamps[0]}"
    me = bpy.data.meshes.get(name)
    if me is None or me.get("fr_v") != VERSION or list(me.get(LIGHT, ())) != list(r.lamps):
        t, n = math.radians(k.beam.tilt), 16
        wide = BEAM_LONG * math.tan(math.radians(_beam_half(k))) * 1.5
        pts, faces, rows = [], [], []        # (16 sides: "inside" in ``_beam`` is a round cone)
        for i in r.lamps:
            p = lamps[i]
            X, Y, Z = (Vector(v) for v in core.frame(p.aim))
            d, up, at, o = X * math.cos(t) + Z * math.sin(t), Z * math.cos(t) - X * math.sin(t), Vector(p.at), len(pts)
            pts += [at - d * 0.02] + [at + d * BEAM_LONG + (Y * math.cos(2 * math.pi * j / n) +
                                                            up * math.sin(2 * math.pi * j / n)) * wide for j in range(n)]
            faces += [(o + 1 + (j + 1) % n, o + 1 + j, o) for j in range(n)] + [tuple(range(o + 1, o + 1 + n))]
            rows += [(replace(p, aim=tuple(d)), i)] * (n + 1)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
        if k.group == "road":
            pts, faces, rows = _above_road(pts, faces, rows)
        me = bpy.data.meshes.new(name)
        me.from_pydata(pts, [], faces)
        me.materials.append(material(k.id, "beam", r.function, r.colour))
        _write(me, rows)
        me["fr_v"], me[LIGHT] = VERSION, list(r.lamps)
    c = bpy.data.objects.new(name, me)
    c[BEAM] = r.function
    _helper(c, ob)
    _rays(c)
    col.objects.link(c)
    c["fr_lamp_reach"] = float(r.reach)
    _follow(c, ob)


def _above_road(pts, faces, rows, z: float = 0.05) -> tuple:
    """The cones cut off just above the road, or the road would hide their lower side from a viewer who stands in one."""
    import bmesh
    out, n = ([], [], []), 17
    for a in range(0, len(faces), n):
        bm = bmesh.new()
        ids = sorted({i for f in faces[a:a + n] for i in f})
        vs = {i: bm.verts.new(pts[i]) for i in ids}
        for f in faces[a:a + n]:
            bm.faces.new([vs[i] for i in f])
        if pts[ids[0]][2] > z:
            geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
            cut = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, z), plane_no=(0, 0, 1), clear_inner=True)
            edges = [e for e in cut["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
            if edges:
                bmesh.ops.contextual_create(bm, geom=edges)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        o = len(out[0])
        bm.verts.index_update()
        out[0].extend(tuple(v.co) for v in bm.verts)
        out[1].extend(tuple(o + v.index for v in f.verts) for f in bm.faces)
        out[2].extend([rows[a]] * len(bm.faces))
        bm.free()
    return out


def _follow(c, ob) -> None:
    """A beam in the air takes its lamps' level from the vehicle (a plain driver: also when that is keyed)."""
    c[core.SEED] = float(ob.get(core.SEED, 0.0))
    for h in (core.HAND_ON, core.HAND_OFF):
        c[h] = [float(v) for v in ob.get(h, (0, 0, 0))]
    p = core.prop(c[BEAM])
    c[p] = float(ob.get(p, 0.0))
    path = f'["{p}"]'
    c.driver_remove(path)
    d = c.driver_add(path).driver
    d.type = "AVERAGE"
    v = d.variables.new()
    v.targets[0].id, v.targets[0].data_path = ob, path
    # Cycles works the cones out for every ray that passes them: none in clear air, with the lamp off or far away
    air = f"max(fog-{BEAM_FOG:g},0)+mist+rain"
    expr = f"({air})<.001" if any(ob.get(core.HAND_ON, (0, 0, 0))) else f"({air})*{_now()}<.001"
    if float(c.get("fr_lamp_reach", 1.0e6)) < 1.0e5:
        expr += f" or d>{float(c['fr_lamp_reach']):g}"
    for path in ("hide_render", "hide_viewport"):
        c.driver_remove(path)
        _expr(c.driver_add(path), expr, _scene_of(c), ob, c[BEAM])
    c.update_tag()


# ---------------------------------------------------------------------------
# the 3D page
# ---------------------------------------------------------------------------

def web_level(ob, mat) -> float | None:
    """How far the lamps with this material are on, on this object, at the frame shown (for the 3D page: a flashing
    lamp counts as on). None: no lamp material."""
    text = mat.get("fr_lamp") if mat is not None else None
    if not text:
        return None
    d = json.loads(text)
    k = core.KINDS[d["kind"]]
    if d["role"] == "housing" or k.retro:
        return 0.0
    mine = {i for i, p in enumerate(lamps_of(ob)) if p.kind == d["kind"] and p.fn == d["function"]}
    on, off = core.unmask(ob.get(core.HAND_ON, (0, 0, 0))), core.unmask(ob.get(core.HAND_OFF, (0, 0, 0)))
    if mine & on:
        return 1.0
    if mine and mine <= off:
        return 0.0
    scene = _scene_of(ob)
    el = scene.get(_wx("sun_el"))
    return round(core.level_now(float(ob.get(core.prop(d["function"]), 0.0)), None if el is None else float(el)), 2)


def web_numbers(mat, level: float) -> dict:
    """A lamp's look as plain numbers for the 3D page: it glows, it lights nothing."""
    d = json.loads(mat["fr_lamp"])
    k, role, tint = core.KINDS[d["kind"]], d["role"], tuple(d["colour"])
    if role == "housing":
        return {"color": (0.016, 0.017, 0.018), "rough": 0.45}
    if k.retro:
        return {"color": tuple(0.8 * c + 0.02 for c in tint), "rough": 0.3}
    out = {"color": k.lens or (0.66, 0.68, 0.70), "rough": 0.12, "metal": 0.0, "emission": tint,
           "emission_strength": round(0.8 * k.bright * level, 3)}
    if k.id == "window":
        out["color"] = (0.02, 0.024, 0.027)
    elif role == "reflector":
        out.update(color=(0.86, 0.87, 0.88), metal=1.0)
    elif role == "lens" and not k.lens:                           # clear glass before its bulb
        out.update(color=(0.97, 0.98, 0.99), alpha=0.22, emission_strength=round(0.3 * k.bright * level, 3))
    return out
