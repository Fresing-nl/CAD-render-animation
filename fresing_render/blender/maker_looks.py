"""The workshop maker's looks in Blender (task 0621a, the API; designed in prep P0621, ``tasks/0621_prep/DESIGN.md``).

``core/workshop_looks`` says which look a face of a maker workshop gets; this module builds one material per key and
weather (``FR_ws <key> <weather>``) from its **recipe** and puts the materials on the workshop's objects.

**How it plugs into 0620's build** (``blender/maker_workshop.py``, never edited here – lead's answer L2):

- ``look(kind, choice)`` sits in ``maker_workshop.LOOKS``: 0620's ``write_mesh`` asks it for every (kind, choice) slot
  of a part, so a workshop never shows the plain stand-ins. It knows only the face's own pair, so it gives the look as
  in a hall (the standards of the owner's answer Q1); a choice that names no look of ours is not answered (the stand-in
  shows – or a later hook's own material, Q4).
- ``after(scene, ws, names)`` sits in ``maker_workshop.AFTER``: after every build / rebuild it gives each face of the
  parts made its look **in its place** (``workshop_looks.Context``): a shed's walls, a flat roof's bitumen, a roller
  door's slats, a plinth that follows its wall, a gutter in the roof's colour, the workshop's weather. Only faces whose
  material differs are re-pointed; a material the mesh has no slot for yet is appended once (a relations rebuild –
  counted in ``SLOTS_CHANGED``), so a rebuild of geometry later re-points faces only.

**Recipes** live in five family modules, one owner each (0621b walls, 0621c roofs, 0621d openings, 0621e floors,
0624a steel):
each has ``RECIPES = {recipe id: f(t, look, colour, numbers, age) -> shader socket}``; ``recipes()`` gathers them. The
shared pieces are here: the node writer ``T``, ``profile``, ``weather``, ``oil_canning``, ``far_fade``, ``powder``.
Every pattern is drawn on the faces' UVs, which ``core/workshop.py`` gives in metres (u along a wall / along the ridge,
v up / up the slope); big-scale tone and dirt use the object's coordinates (the workshop sits at the origin).

**The time rule** (≤ 1.3 x the plain colours, DESIGN §5): the **camera-ray gate** – a ray from the camera sees the
full look, a bounce sees the look's plain colour (Cycles skips the branch of a Mix Shader whose weight is 0). Measured
in the prep: the insides 1.5–1.8 x without it, 1.04–1.30 x with it. Off for glass, roof lights, the lamps' glow and
markings (they let light through or are lights).

**A material once made stays as it is** (CLAUDE.md 6: a project never changes its look by itself): ``material`` makes
one only when its name is missing; ``fr_ws_version`` is a record, never a trigger. A changed choice or weather is a new
key, so a new material. Better recipes reach an older project only through "Use the new Fresing looks" (0359).
"""

from __future__ import annotations

import bpy
import numpy as np

from ..core import finishes as fin_core
from ..core import ral
from ..core import workshop as W
from ..core import workshop_looks as WL

PREFIX = "FR_ws "
VERSION = 1                         # the recipes' version, stored on each material as a record (never a trigger)
AGE = WL.AGE
FAMILIES = ("maker_looks_walls", "maker_looks_roofs", "maker_looks_openings", "maker_looks_floors",
            "maker_looks_steel",      # task 0624a: the chequer plate of mezzanines and stairs
            "maker_looks_yards",      # task 0630b: aprons and yards
            "maker_looks_more_walls", "maker_looks_more_roofs", "maker_looks_more_floors")          # task 0820b
GATE = True                         # the camera-ray gate (DESIGN §5)
UNGATED = ("glass", "glass_opal", "rooflight", "glow", "marking")
NO_SAMPLING = ("glow",)             # looks bright, lights nothing (0620's lamps light the room)
STAND_IN = {"brick": None, "concrete_panel": (0.58, 0.57, 0.54), "concrete_plinth": (0.58, 0.57, 0.54),
            "floor": None, "bitumen": (0.2, 0.2, 0.2), "fibre_cement": (0.52, 0.52, 0.49),
            "half_paint": (0.78, 0.78, 0.75)}
INSIDE = ("wall_in", "dado", "roof_in")             # no rain on these: only the foot gets dirty
LIGHT_KINDS = ("glass", "roof_light", "lamp_glow")     # kept real in the plain baseline (they let light in)
SLOTS_CHANGED = [0]                 # meshes that got a new material slot from ``after`` (each a relations rebuild)
TIMES: dict = {}                    # the last ``after``'s seconds and counts (tests, look_sheet.py)


def lin(c):
    return tuple(ral.srgb_to_linear(x) for x in c[:3])


def metallic(c) -> float:
    """Metallic paint (RAL 9006 / 9007, white and grey aluminium) shines like metal; other paint does not."""
    for code in ("RAL 9006", "RAL 9007"):
        p = ral.parse_colour(code)
        if p and all(abs(a - b) < 0.01 for a, b in zip(p[1], c)):
            return 0.6
    return 0.0


# ----------------------------------------------------------------------------------------------------------------------
# the node writer and the shared pieces
# ----------------------------------------------------------------------------------------------------------------------

class T:
    """A small node-tree writer: ``T.n(kind, **inputs)``; an input is a value or a socket; ``_name=value`` sets a
    property of the node."""

    def __init__(self, mat):
        mat.use_nodes = True
        self.nt = mat.node_tree
        self.nt.nodes.clear()
        self.x = -1600
        self._uv = None
        self._obj = None
        self.of_door = False          # task 0820c: a look doors wear – they had places of their own

    def n(self, kind, **inputs):
        node = self.nt.nodes.new(kind)
        node.location = (self.x, 0)
        self.x += 160
        for k, v in inputs.items():
            if k.startswith("_"):
                setattr(node, k[1:], v)
        for k, v in inputs.items():
            if not k.startswith("_"):
                self.put(node.inputs[k], v)
        return node

    def put(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.nt.links.new(v, sock)
        elif isinstance(v, tuple) and len(v) == 3 and sock.type == "RGBA":
            sock.default_value = (*v, 1.0)
        else:
            sock.default_value = v

    # -- coordinates -------------------------------------------------------------------------------------------------
    def uv(self):
        """(u, v, the UV vector) in metres."""
        if self._uv is None:
            tc = self.n("ShaderNodeTexCoord")
            sep = self.n("ShaderNodeSeparateXYZ", Vector=tc.outputs["UV"])
            self._uv = (sep.outputs["X"], sep.outputs["Y"], tc.outputs["UV"])
            self._obj = tc.outputs["Object"]
        return self._uv

    def obj(self):
        """The Object coordinate; on a building that is one object (task 0820c) what each part's own object had."""
        if getattr(self, "_own_obj", None) is None:
            self.uv()
            self._own_obj = self._kept("fr_ws_obj", self._obj) if self.of_door else self._obj
        return self._own_obj

    def _joined(self):
        """(1 on a building that is one object, else 0; its part's Random) – written on its faces (``maker_far``). Not a bit
        of the Random may change, white noise reads it: "Fac" is the mean of three and rounds. ("Alpha" says 1 on a mesh
        without the attribute too: the flag is written beside it.)"""
        if getattr(self, "_far", None) is None:
            a = self.n("ShaderNodeAttribute", _attribute_type="GEOMETRY", _attribute_name="fr_ws_rnd")
            sep = self.n("ShaderNodeSeparateXYZ", Vector=a.outputs["Vector"])
            self._far = (sep.outputs["Y"], sep.outputs["X"])
        return self._far

    def _kept(self, name, live):
        """The vector ``name`` on a joined building's points, elsewhere ``live``."""
        a = self.n("ShaderNodeAttribute", _attribute_type="GEOMETRY", _attribute_name=name)
        node = self.n("ShaderNodeMix", _data_type="VECTOR")
        for i, v in ((0, self._joined()[0]), (4, live), (5, a.outputs["Vector"])):
            self.put(node.inputs[i], v)
        return node.outputs[1]

    def generated(self):
        """(x, y, z) of the Generated coordinate: 0 … 1 across the object's own box (task 0621f: a wall's top and ends)."""
        if getattr(self, "_gen", None) is None:
            tc = self.n("ShaderNodeTexCoord")
            sep = self.n("ShaderNodeSeparateXYZ", Vector=self._kept("fr_ws_gen", tc.outputs["Generated"]))
            self._gen = (sep.outputs["X"], sep.outputs["Y"], sep.outputs["Z"])
        return self._gen

    def obj_random(self):
        """0 … 1, one value per object (Object Info's Random; task 0621f: each wall streaks at other places)."""
        if getattr(self, "_orand", None) is None:
            far, kept = self._joined()
            live = self.n("ShaderNodeObjectInfo").outputs["Random"]
            self._orand = self.m("ADD", self.m("MULTIPLY", live, self.m("SUBTRACT", 1.0, far)), self.m("MULTIPLY", kept, far))
        return self._orand

    def vec(self, x, y, z=0.0):
        return self.n("ShaderNodeCombineXYZ", X=x, Y=y, Z=z).outputs[0]

    # -- maths -------------------------------------------------------------------------------------------------------
    def m(self, op, a, b=None, c=None, clamp=False):
        node = self.n("ShaderNodeMath", _operation=op, _use_clamp=clamp)
        for i, v in enumerate((a, b, c)):
            if v is not None:
                self.put(node.inputs[i], v)
        return node.outputs[0]

    def rng(self, v, a, b, lo=0.0, hi=1.0, smooth=False):
        node = self.n("ShaderNodeMapRange", Value=v, **{"From Min": a, "From Max": b, "To Min": lo, "To Max": hi})
        if smooth:
            node.interpolation_type = "SMOOTHSTEP"
        return node.outputs["Result"]

    def noise(self, vec, scale, detail=3.0, rough=0.55):
        return self.n("ShaderNodeTexNoise", Vector=vec, Scale=scale, Detail=detail, Roughness=rough).outputs["Fac"]

    def white(self, value):
        return self.n("ShaderNodeTexWhiteNoise", _noise_dimensions="1D", W=value).outputs["Value"]

    def mix(self, f, a, b):
        node = self.n("ShaderNodeMix", _data_type="RGBA")
        for i, v in ((0, f), (6, a), (7, b)):
            self.put(node.inputs[i], v)
        return node.outputs[2]

    def scale_col(self, col, f):
        """A colour times a factor (socket or number)."""
        node = self.n("ShaderNodeMix", _data_type="RGBA", _blend_type="MULTIPLY")
        node.inputs[0].default_value = 1.0
        self.put(node.inputs[6], col)
        g = self.n("ShaderNodeCombineColor", Red=f, Green=f, Blue=f).outputs[0] \
            if isinstance(f, bpy.types.NodeSocket) else (f, f, f)
        self.put(node.inputs[7], g)
        return node.outputs[2]

    def bump(self, height, strength=1.0, distance=1.0, normal=None):
        """Relief in metres (UV = metres, so the distance is 1)."""
        b = self.n("ShaderNodeBump", Strength=strength, Distance=distance, Height=height)
        if normal is not None:
            self.put(b.inputs["Normal"], normal)
        return b.outputs["Normal"]

    def bsdf(self, col, rough, metal=0.0, normal=None, **extra):
        p = self.n("ShaderNodeBsdfPrincipled")
        self.put(p.inputs["Base Color"], col)
        self.put(p.inputs["Roughness"], rough)
        p.inputs["Metallic"].default_value = metal
        if normal is not None:
            self.put(p.inputs["Normal"], normal)
        for k, v in extra.items():
            self.put(p.inputs[k.replace("_", " ")], v)
        return p.outputs["BSDF"]

    def mix_shader(self, f, a, b):
        node = self.n("ShaderNodeMixShader", Fac=f)
        self.put(node.inputs[1], a)
        self.put(node.inputs[2], b)
        return node.outputs[0]

    def out(self, shader):
        o = self.n("ShaderNodeOutputMaterial")
        self.put(o.inputs["Surface"], shader)
        return o


def powder(t: T, c, rough: float = 0.4, metal: float | None = None):
    """Plain paint in the look's colour – the stub every family starts from (0621a)."""
    return t.bsdf(lin(c), rough, metallic(c) if metal is None else metal)


def profile(t: T, coord, pitch, crest, valley):
    """0 … 1 trapezoid profile across the ribs (1 on the crest) – the real shape, in metres along ``coord``."""
    d = t.m("PINGPONG", t.m("ADD", coord, pitch / 2), pitch / 2)      # 0 at a valley's middle … pitch / 2 at a crest's
    slope = (pitch - crest - valley) / 2
    return t.rng(d, valley / 2, valley / 2 + slope, 0.0, 1.0, smooth=True)


def weather(t: T, col, age: float, top_streaks=True, foot=0.8, strength=1.0, inside=False):
    """Dirt and tone that make a wall used: a darker, browner foot (splash), rain streaks from above (not inside), big
    faded patches. ``age`` = ``AGE[weather]``. Returns (colour, a 0 … 1 dirt amount for the roughness, or None)."""
    if age <= 0:
        return col, None
    u, v, _ = t.uv()
    o = t.obj()
    a = age * strength
    big = t.noise(o, 0.08, 1.0, 0.5)                    # big, slow tone changes over the building
    col = t.scale_col(col, t.rng(big, 0.3, 0.7, 1.0 - 0.07 * a, 1.0 + 0.03 * a))
    foot_n = t.noise(t.vec(t.m("MULTIPLY", u, 1.5), t.m("MULTIPLY", v, 6.0)), 1.0, 2.0, 0.6)
    footf = t.m("MULTIPLY", t.rng(v, foot, 0.0, 0.0, 1.0, smooth=True), t.rng(foot_n, 0.25, 0.7, 0.35, 1.0))
    dirt = t.m("MULTIPLY", footf, 0.55 * a)
    if top_streaks and not inside:                      # rain streaks: noise stretched up the wall
        st = t.noise(t.vec(t.m("MULTIPLY", u, 5.0), t.m("MULTIPLY", v, 0.12)), 1.0, 1.0, 0.5)
        dirt = t.m("ADD", dirt, t.m("MULTIPLY", t.rng(st, 0.55, 0.75), 0.25 * a))
    dirt = t.m("MINIMUM", dirt, 1.0)
    col = t.mix(dirt, col, lin((0.30, 0.27, 0.23)))
    return col, dirt


def far_fade(t: T, size: float):
    """0 near … 1 where a pattern of ``size`` metres is under ~2–4 pixels: the distance along the surface a pixel
    covers, from the camera's distance x the scene's pixel angle (``fr_pixel_angle``, kept up by
    ``cameras.update_pixel_angle`` as the finishes' far fade reads it) / the cosine of the view angle."""
    a = t.n("ShaderNodeAttribute", _attribute_type="VIEW_LAYER", _attribute_name=fin_core.PIXEL_PROP)
    pix = a.outputs["Fac"]
    pix = t.m("ADD", pix, t.m("MULTIPLY", t.m("LESS_THAN", pix, 1e-12), fin_core.PIXEL_ANGLE))
    dist = t.n("ShaderNodeCameraData").outputs["View Distance"]
    geo = t.n("ShaderNodeNewGeometry")
    dot = t.n("ShaderNodeVectorMath", _operation="DOT_PRODUCT")
    t.put(dot.inputs[0], geo.outputs["Normal"])
    t.put(dot.inputs[1], geo.outputs["Incoming"])
    cos = t.m("MAXIMUM", t.m("ABSOLUTE", dot.outputs["Value"]), 0.12)
    foot = t.m("DIVIDE", t.m("MULTIPLY", dist, pix), cos)          # metres a pixel covers along the surface
    return t.rng(foot, size / 4, size / 2)


def oil_canning(t: T, scale=0.6, amount=0.0015):
    """The slow waviness of thin sheet that makes reflections wobble – the cue that sells metal cladding."""
    return t.m("MULTIPLY", t.noise(t.obj(), scale, 1.0, 0.5), amount)


# ----------------------------------------------------------------------------------------------------------------------
# the recipes (five family modules) and the materials
# ----------------------------------------------------------------------------------------------------------------------

_RECIPES: dict = {}


def recipes() -> dict:
    """Every recipe of the family modules: {recipe id: f(t, look, colour, numbers, age) -> shader socket}. A
    recipe id two families give is a fault (one owner per recipe)."""
    if not _RECIPES:
        import importlib
        got: dict = {}
        for fam in FAMILIES:
            mod = importlib.import_module(f"{__package__}.{fam}")
            for rid, fn in mod.RECIPES.items():
                if rid in got:
                    raise RuntimeError(f"the recipe {rid!r} is in {got[rid]} and {fam}")
                got[rid] = fam
                _RECIPES[rid] = fn
    return _RECIPES


def name_of(res: "WL.Resolved", age: str = "used", plain: bool = False) -> str:
    return f"{PREFIX}{'plain ' + res.kind if plain else res.key + ' ' + age}"


def material(res: "WL.Resolved", age: str = "used", plain: bool = False):
    """The material of a resolved look, made once per key and weather (``age`` = a ``W.WEATHERS`` word) and then kept
    as it is. ``plain`` = the kind's plain colour only – the baseline the time rule is measured against (glass, roof
    lights and the glow stay as in the looks: they let the same light in)."""
    if age not in AGE:
        age = "used"
    name = name_of(res, age, plain)
    mat = bpy.data.materials.get(name)
    if mat is not None and mat.library is None:
        return mat
    mat = bpy.data.materials.new(name)
    t = T(mat)
    t.of_door = res.kind in ("leaf", "hardware")
    if plain and res.kind not in LIGHT_KINDS:
        t.out(t.bsdf(lin(W.KIND_COLOUR[res.kind]), 0.5))
    else:
        lk = res.look
        nums = dict(lk.numbers)
        nums["_inside"] = res.kind in INSIDE
        nums["_kind"] = res.kind
        colour = res.colour or STAND_IN.get(res.recipe) or W.KIND_COLOUR[res.kind]
        shader = recipes()[res.recipe](t, lk, colour, nums, AGE[age])
        if GATE and res.recipe not in UNGATED:
            # full detail for what the camera sees; a ray that bounces sees the look's plain colour
            flat = t.bsdf(lin(STAND_IN.get(res.recipe) or colour), 0.6)
            cam = t.n("ShaderNodeLightPath").outputs["Is Camera Ray"]
            shader = t.mix_shader(cam, flat, shader)
            shader.node.name = shader.node.label = "FR gate"
        t.out(shader)
        if res.recipe in NO_SAMPLING:
            for owner in (mat, getattr(mat, "cycles", None)):
                if owner is not None and hasattr(owner, "emission_sampling"):
                    owner.emission_sampling = "NONE"
                    break
    r, g, b = colour_for_view(res, plain)
    mat.diffuse_color = (r, g, b, 1.0)
    mat["fr_ws_key"] = "plain " + res.kind if plain else res.key
    mat["fr_ws_age"] = age
    mat["fr_ws_version"] = VERSION
    from . import maker_cleanup
    return maker_cleanup.made(mat, "workshop")


def colour_for_view(res, plain=False) -> tuple:
    """The colour Blender's solid view shows (``diffuse_color``)."""
    c = W.KIND_COLOUR[res.kind] if plain else (res.colour or STAND_IN.get(res.recipe) or W.KIND_COLOUR[res.kind])
    return lin(c)


# ----------------------------------------------------------------------------------------------------------------------
# the hooks into 0620's build
# ----------------------------------------------------------------------------------------------------------------------

def _weather_now() -> str:
    try:
        from . import maker_workshop as MW
        ws = MW.get(bpy.context.scene)
    except Exception:                                    # no scene now (a background read): the standard
        return "used"
    w = getattr(ws, "weather", "used")
    return w if w in AGE else "used"


def ours(choice: str) -> bool:
    """A choice this module answers: the standard ("") or one that names a look of ours (its colour may not read –
    then the look's own colour, with a note)."""
    lid, _c = WL.parse(choice)
    return not lid or lid in WL.LOOK


def look(kind: str, choice: str):
    """``maker_workshop.LOOKS``'s hook: the material of a (kind, choice) slot as in a hall (``after`` then gives each
    face the look of its place). None for a choice that names no look of ours."""
    if kind in ("floor", "slab") and choice in WL.YARD and choice not in WL.LOOK:   # task 0630b: an asphalt yard
        return material(WL.outside(kind, choice), _weather_now())
    if kind not in W.KIND_INDEX or not ours(choice):
        return None
    return material(WL.resolve(kind, choice), _weather_now())


def part_look(name: str, kind: str, choice: str):
    """``maker_workshop.PART_LOOKS``'s hook (task 0630b): the look of an apron or a yard – what ``after`` would give.
    Task 0820b: also of a part of a building with looks of its own (a set), and of the solar panels."""
    if name.startswith(("yard ", "apron ")):
        return material(WL.outside(kind, choice), _weather_now())
    ctx = _context()
    if ctx is not None and kind in W.KIND_INDEX and ours(choice) and (name.startswith("solar ") or ctx.own_of(name)):
        r = ctx.face(name, kind, choice)
        return material(r, r.age or _weather_now())
    return None


_CTX: dict = {"ws": None, "ctx": None}


def _context():
    """The ``WL.Context`` of the scene's workshop, made once per stored workshop (every slot of every part asks it)."""
    try:
        from . import maker_workshop as MW
        ws = MW.get(bpy.context.scene)
    except Exception:                                    # no scene now
        return None
    if ws is None:
        return None
    if _CTX["ws"] is not ws:
        _CTX.update(ws=ws, ctx=WL.Context(ws))
    return _CTX["ctx"]


def _ours_or_stand_in(m) -> bool:
    """A material of these looks or 0620's plain stand-in – which ``after`` may replace on a face."""
    from . import maker_workshop as MW
    return m is None or "fr_ws_key" in m or MW.KIND_TAG in m


def _face_materials(part_name, slots, ctx, age):
    out = part_name.startswith(("yard ", "apron "))      # task 0630b: their surfaces are no floor's choice
    faces = [ctx.face(part_name, k, m) if out or ours(m) else None for k, m in slots]
    return [material(r, r.age or age) if r is not None else None for r in faces]     # task 0820b: a building's own age


def put_shell(coll, copies, repeats, name, part, ctx, age):
    """Reuse an identical wall or roof only inside the private builder. Each copy stays independently editable."""
    from . import maker_workshop as MW
    if name.startswith("yard "):
        ob = MW._new_object(coll, name, part)
        apply(ob, name, part, ctx, age)
        return
    base = [MW._kept_look(k, "") for k in MW.W.KIND_IDS]
    slots = list(dict.fromkeys(zip(part.K, part.M)))
    want = [MW._look_of_part(part.name, k, c) or MW._kept_look(k, c) for k, c in slots]
    want.extend(_face_materials(name, slots, ctx, age))
    key = None
    if 0 < len(part.V) <= 512 and type(part) is MW.W.Part:
        co = np.asarray(part.V, np.float32)
        if part.group == "floor":
            co = co + np.array((0., 0., MW.FLOOR_LIFT), np.float32)
        # Compare actual mesh positions up to translation, with no rounding tolerance.
        local = co.astype(float) - co[0]
        key = (part.group, tuple(part.N), tuple(part.K), tuple(part.M), tuple(want),
               local.tobytes(), np.asarray(part.UV, np.float32).tobytes())
        if key in repeats:
            me = repeats[key].copy()
            me.name = MW.PREFIX + name
            me.vertices.foreach_set("co", co.ravel())
            me.update()
            MW._link_part(coll, name, me)
            return
    extra = [m for m in dict.fromkeys(want) if m is not None and m not in base]
    mesh = copies.mesh(MW.PREFIX + name, base + extra)
    ob = MW._new_object(coll, name, part, mesh=mesh)
    apply(ob, name, part, ctx, age)
    if key is not None and len(repeats) < 512 and len(mesh.vertices) == len(part.V) and len(mesh.polygons) == len(part.N):
        repeats[key] = mesh


def apply(ob, part_name: str, part: "W.Part", ctx: "WL.Context", age: str = "used") -> bool:
    """Give every face of a workshop object the look of its place. ``part`` = the core's part the object was made from
    (face for face). Faces whose choice is not ours keep what they have. True when a slot had to be added."""
    me = ob.data
    n = len(part.N)
    if len(me.polygons) != n or n == 0:
        return False
    pairs = list(zip(part.K, part.M))
    slots = list(dict.fromkeys(pairs))
    want = _face_materials(part_name, slots, ctx, age)
    have = list(me.materials)
    new = [m for m in dict.fromkeys(w for w in want if w is not None) if m not in have]
    for m in new:                                     # a slot of its own: Blender rebuilds relations once
        me.materials.append(m)
    if new:
        SLOTS_CHANGED[0] += 1
    index = {}
    for i, m in enumerate(me.materials):
        index.setdefault(m, i)
    slot_of = {km: i for i, km in enumerate(slots)}
    face_slot = np.fromiter((slot_of[km] for km in pairs), np.int32, n)
    cur = np.empty(n, np.int32)
    me.polygons.foreach_get("material_index", cur)
    mats = list(me.materials)
    # a face another hook dressed (it answered before us in LOOKS: an own material) keeps its material
    foreign = np.asarray([not _ours_or_stand_in(m) for m in mats] or [False], bool)
    target = np.asarray([index[w] if w is not None else -1 for w in want], np.int32)[face_slot]
    target = np.where((target < 0) | foreign[np.clip(cur, 0, max(len(mats) - 1, 0))], cur, target)
    if not np.array_equal(cur, target):
        me.polygons.foreach_set("material_index", target)
        me.update()
    return bool(new)


def of_face(ctx: "WL.Context", part_name: str, kind: str, choice: str, age: str, door: bool = False):
    """Task 0820c: the material a face of ``part_name`` ends up with – ``apply``'s, for a ``door`` ``dress``' – in one go."""
    if not door and part_name.startswith(("yard ", "apron ")):
        return material(WL.outside(kind, choice), age)
    if kind not in W.KIND_INDEX or not ours(choice):
        from . import maker_workshop as MW
        return MW._look_for(kind, choice)
    if door:
        own = ctx.own_of(part_name)
        return material(WL.dress(WL.resolve(kind, choice), own, choice), own.get("age") or age)
    r = ctx.face(part_name, kind, choice)
    return material(r, r.age or age)


def door_pieces(scene) -> list:
    """Task 0725: the mesh objects of the workshop's doors (``maker_doors``: models of their own – leaves, frames,
    slats, curtains), found through the doors' own collection."""
    from . import maker_doors
    col = maker_doors.collection(scene, make=False)
    if col is None:
        return []
    return [ob for ob in col.objects if ob.type == "MESH" and ob.data is not None and maker_doors.KEY_TAG in ob]


def _keys_of(me) -> list:
    import json
    from . import maker_workshop as MW
    try:
        return [tuple(k) for k in json.loads(me.get(MW.FACE_KEYS, "") or "[]")]
    except (TypeError, ValueError):
        return []


def dress(ob, age: str, own: dict | None = None) -> bool:
    """Task 0725 (0666 B 0621a-1 / -2): a door piece in the weather ``age`` – each face the look of its (kind, choice)
    as ``maker_workshop.write_mesh`` stored them (``FACE_KEYS``, ``FACE_KEY``), at this weather. A face the user gave
    a material of their own keeps it. ``own`` (task 0820b): what the door's building says of its own (its frames' colour). True when a slot had to be added."""
    from . import maker_workshop as MW
    me = ob.data
    n = len(me.polygons)
    keys = _keys_of(me)
    att = me.attributes.get(MW.FACE_KEY)
    if not n or not keys or att is None or att.domain != "FACE":
        return False
    k = np.empty(n, np.int32)
    att.data.foreach_get("value", k)
    if k.min() < 0 or k.max() >= len(keys):
        return False
    want = [material(WL.dress(WL.resolve(kind, choice), own or {}, choice), age)
            if kind in W.KIND_INDEX and ours(choice) else None for kind, choice in keys]
    have = list(me.materials)
    new = [m for m in dict.fromkeys(w for w in want if w is not None) if m not in have]
    for m in new:
        me.materials.append(m)
    index = {}
    for i, m in enumerate(me.materials):
        index.setdefault(m, i)
    cur = np.empty(n, np.int32)
    me.polygons.foreach_get("material_index", cur)
    mats = list(me.materials)
    foreign = np.asarray([not _ours_or_stand_in(m) for m in mats] or [False], bool)
    target = np.asarray([index[w] if w is not None else -1 for w in want], np.int32)[k]
    target = np.where((target < 0) | foreign[np.clip(cur, 0, max(len(mats) - 1, 0))], cur, target)
    if not np.array_equal(cur, target):
        me.polygons.foreach_set("material_index", target)
        me.update()
    return bool(new)


def _worn(ob, age: str) -> bool:
    """True when a face of ``ob`` wears a look of ours in another weather than ``age``."""
    me = ob.data
    mats = list(me.materials)
    if not mats:
        return False
    if not any(m is not None and "fr_ws_key" in m and m.get("fr_ws_age") != age for m in mats):
        return False
    mi = np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get("material_index", mi)
    used = set(np.clip(mi, 0, len(mats) - 1).tolist())
    return any(mats[i] is not None and "fr_ws_key" in mats[i] and mats[i].get("fr_ws_age") != age for i in used)


def doors_follow(scene, age: str, ctx: "WL.Context | None" = None) -> int:
    """Task 0725: every door of the workshop in its weather – also a door made later (the hook runs after every
    build). Only a piece that wears another weather is touched – or one whose building has looks of its own (task
    0820b: ``ctx``). Returns how many pieces changed."""
    from . import maker_doors
    n = 0
    for ob in door_pieces(scene):
        oid = str(ob.get(maker_doors.KEY_TAG, "")).partition("/")[0]
        own = ctx.own_of(f"opening {oid} leaf") if ctx is not None else {}
        a = own.get("age") or age
        if own or _worn(ob, a):
            dress(ob, a, own)
            n += 1
    return n


DRESSED: list = []                  # task 0639a: [fn(scene, ws)] – run when the parts and doors have their looks


def after(scene, ws, names) -> None:
    _after(scene, ws, names)
    if ws is not None:
        for fn in DRESSED:
            fn(scene, ws)


def _after(scene, ws, names) -> None:
    """``maker_workshop.AFTER``'s hook: the parts just made get the looks of their places (and the weather); the
    doors follow the weather (task 0725)."""
    import time
    from . import maker_workshop as MW
    t0 = time.perf_counter()
    ctx = WL.Context(ws) if ws is not None else None
    if ws is not None:
        doors_follow(scene, ws.weather if ws.weather in AGE else "used", ctx)
    obs = MW.objects(scene)
    names = {n for n in set(names) & set(obs) if not n.startswith("building ")}    # (one object: dressed as it is written)
    if not names or ws is None:
        return
    built = MW.BUILT[0] or {}                             # task 0820c: just made, not worked out a second time
    parts = built if names <= set(built) else W.parts(ws, detail=MW.detail(scene), only=names)
    t1 = time.perf_counter()
    age = ws.weather if ws.weather in AGE else "used"
    added = 0
    for name, part in parts.items():
        if name in names:
            added += apply(obs[name], name, part, ctx, age)
    TIMES.clear()
    TIMES.update(parts=t1 - t0, looks=time.perf_counter() - t1, objects=len(parts), slots_added=added)


def restyle(scene) -> None:
    """Every part of the workshop gets its looks again (after a change of the weather; no mesh is made again)."""
    from . import maker_workshop as MW
    from . import maker_far
    ws = MW.get(scene)
    if ws is not None:
        maker_far.restyled(scene, ws)
        after(scene, ws, set(MW.objects(scene)))
        from . import maker_looks_small
        maker_looks_small.restyle(scene, ws)             # task 0860c: the small things outside in the new weather


def set_weather(scene, weather: str) -> None:
    """The workshop's one weather setting (New · Used · Old): stored with the settings, every look follows."""
    from . import maker_workshop as MW
    if weather not in W.WEATHERS:
        raise MW.WorkshopError(f"The weather is one of {', '.join(W.WEATHERS)}, not \"{weather}\".")
    ws = MW.copy(scene)
    if not WL.forget_ages(ws) and ws.weather == weather:       # task 0820b: every building follows the one setting
        return
    ws.weather = weather
    MW.put(scene, ws)
    restyle(scene)


# ----------------------------------------------------------------------------------------------------------------------
# sets of looks (task 0820b, core/workshop_sets.py)
# ----------------------------------------------------------------------------------------------------------------------

def put_set(scene, set_id: str, number: int = 0, rooms=None) -> dict:
    """Give the workshop – or one building of it, ``rooms`` = its room ids – a set of looks: walls, roof, floor, doors,
    steel colour, lamps and age in one change. Returns the ``core/workshop_sets.variant`` used. One undo step is the
    caller's (a button's)."""
    from ..core import workshop_sets as WS
    from . import maker_workshop as MW
    ws = MW.copy(scene)
    was = set(W.part_names(ws, detail=MW.detail(scene)))
    v = WS.apply(ws, set_id, number, rooms)
    _rebuild(scene, ws, was, rooms)
    return v


def shuffle_set(scene, rooms=None) -> int:
    """Another hall of the same set (``core/workshop_sets.shuffle``): the next number. Returns it."""
    from ..core import workshop_sets as WS
    from . import maker_workshop as MW
    ws = MW.copy(scene)
    was = set(W.part_names(ws, detail=MW.detail(scene)))
    n = WS.shuffle(ws, rooms)
    _rebuild(scene, ws, was, rooms)
    return n


def _rebuild(scene, ws, was: set, rooms) -> None:
    """The parts of the dressed rooms made again (sheet or brick: other flashings; other lamps; rails, solar panels)."""
    from . import maker_workshop as MW
    det = MW.detail(scene)
    names = set()
    for r in ws.rooms if rooms is None else [ws.room(i) for i in rooms]:
        names |= W.changes(ws, detail=det, room=r.id)
    MW.rebuild(scene, ws, names, was)


def hook() -> None:
    """Put ``look`` and ``after`` into 0620's hooks (once)."""
    from . import maker_workshop as MW
    if look not in MW.LOOKS:
        MW.LOOKS.append(look)
    if part_look not in MW.PART_LOOKS:
        MW.PART_LOOKS.append(part_look)
    if after not in MW.AFTER:
        MW.AFTER.append(after)
    from . import maker_looks_floors                     # task 0621e: the floors' wear map at every build
    maker_looks_floors.hook()
    from . import maker_looks_small                      # task 0860c: the small things outside, their lamps
    maker_looks_small.hook()


def register():
    hook()


def unregister():
    from . import maker_workshop as MW
    for lst, fn in ((MW.LOOKS, look), (MW.PART_LOOKS, part_look), (MW.AFTER, after)):
        while fn in lst:
            lst.remove(fn)
    from . import maker_looks_floors
    maker_looks_floors.unhook()
    from . import maker_looks_small
    maker_looks_small.unhook()
