"""Yards, quays and fields in the scene (task 0860h): the ground's surfaces, quays and fences drawn (``core/area_pieces``),
changed and taken away; and a whole area put round the machine from its number (``core/area_gen``).

**The pieces.** They are stamps of the terrain and saved with it; what is drawn is worked out from them: one object per
piece in ``FR yards and quays`` (a child of the terrain's collection), its mesh written in place. ``KEY`` on the object says
what it was written from, so nothing is written twice – after an undo, an open, a brush stroke beside it. New objects are
made only with a change the user makes (``refresh(new=True)``); a hook only writes the ones that are there.

**A generated area** is nothing of its own: terrain, pads, surface, quay, fence, roads, pond, plants, workshop, car park and
things are the Outdoor tab's, the Workshop tab's and the props' own. Kept are the choices (``DATA`` on the terrain's
collection: kind, size, number, what was held, where) and how it was when it was made (``marks``), so that Again and Back
work and a change by hand is asked about before it goes.
"""

from __future__ import annotations

import json
import math
import time
import zlib

import bpy
import numpy as np

from ..core import area_gen as G
from ..core import area_pieces as A
from ..core import area_shapes as AS
from ..core import terrain as T
from ..core import workshop as W
from ..core import workshop_site as S
from ..core.words import plural
from . import maker_terrain as MT

COLL = "FR yards and quays"
TAG = "fr_area_piece"            # on the collection (""), on its objects: the piece's id
KEY = "fr_area_key"              # on an object: what its mesh was written from
DATA = "fr_area"                 # on the terrain's collection: the generated area's choices and marks
MINE = "fr_area_thing"           # on a prop the generator put down
VERSION = 1
TIMES: dict = {}
_CACHE: dict = {}                # terrain collection pointer -> (id(terrain), ``A.sync``'s cache)


# =====================================================================================================================
# looks
# =====================================================================================================================

def _lin(c) -> tuple:
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


class _Tree:
    """A few words for a node tree."""

    def __init__(self, mat):
        mat.use_nodes = True
        self.nt = mat.node_tree
        self.nt.nodes.clear()
        self.out = self.n("OutputMaterial")
        self.geo = self.n("NewGeometry")

    def n(self, kind, **kw):
        nd = self.nt.nodes.new("ShaderNode" + kind)
        for k, v in kw.items():
            setattr(nd, k, v)
        return nd

    def put(self, sock, v):
        if hasattr(v, "is_output"):
            self.nt.links.new(v, sock)
        elif isinstance(v, tuple) and len(v) == 3 and len(getattr(sock, "default_value", ())) == 4:
            sock.default_value = (*v, 1.0)
        else:
            sock.default_value = v

    def m(self, op, a, b=0.0, c=None):
        nd = self.n("Math", operation=op)
        for i, v in enumerate((a, b) if c is None else (a, b, c)):
            self.put(nd.inputs[i], v)
        return nd.outputs[0]

    def rng(self, v, a, b, lo=0.0, hi=1.0):
        nd = self.n("MapRange")
        for k, x in zip(("Value", "From Min", "From Max", "To Min", "To Max"), (v, a, b, lo, hi)):
            self.put(nd.inputs[k], x)
        return nd.outputs[0]

    def noise(self, scale, detail=5.0, rough=0.55, stretch=None):
        nd = self.n("TexNoise")
        co = self.geo.outputs["Position"]
        if stretch:
            mp = self.n("Mapping")
            mp.inputs["Scale"].default_value = stretch
            self.put(mp.inputs["Vector"], co)
            co = mp.outputs[0]
        self.put(nd.inputs["Vector"], co)
        nd.inputs["Scale"].default_value, nd.inputs["Detail"].default_value, nd.inputs["Roughness"].default_value = scale, detail, rough
        return nd.outputs[0]

    def mix(self, fac, a, b):
        nd = self.n("Mix", data_type="RGBA")
        self.put(nd.inputs[0], fac)
        self.put(nd.inputs[6], a)
        self.put(nd.inputs[7], b)
        return nd.outputs[2]

    def z(self):
        nd = self.n("SeparateXYZ")
        self.put(nd.inputs[0], self.geo.outputs["Position"])
        return nd.outputs[2]

    def attr(self, name):
        return self.n("Attribute", attribute_type="OBJECT", attribute_name=name).outputs["Fac"]

    def bsdf(self, col, rough, metal=0.0, height=None, depth=0.004):
        b = self.n("BsdfPrincipled")
        self.put(b.inputs["Base Color"], col)
        self.put(b.inputs["Roughness"], rough)
        self.put(b.inputs["Metallic"], metal)
        if height is not None:
            bp = self.n("Bump")
            bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.5, depth
            self.put(bp.inputs["Height"], height)
            self.put(b.inputs["Normal"], bp.outputs[0])
        return b.outputs[0]


def _driven(t: _Tree, base, slabs: bool):
    """A yard's concrete or asphalt after years of work, in the world's metres: slabs of their own tone, sawn joints, rain
    marks, the dark sweeps of tyres, oil, cracks, damp places."""
    big, mid, fine = t.noise(0.045, 3.0), t.noise(0.4, 5.0, 0.6), t.noise(16.0, 6.0, 0.65)
    col = t.mix(t.rng(big, 0.35, 0.68), tuple(c * 0.74 for c in base), tuple(c * 0.44 for c in base))
    col = t.mix(t.rng(mid, 0.46, 0.66, 0.0, 0.62), col, tuple(c * f for c, f in zip(base, (0.36, 0.34, 0.30))))
    joint = None
    if slabs:
        sep = t.n("SeparateXYZ")
        t.put(sep.inputs[0], t.n("UVMap").outputs[0])
        cells = t.n("CombineXYZ")
        lines = []
        for i, step in enumerate((5.0, 5.0)):
            v = t.m("DIVIDE", sep.outputs[i], step)
            t.put(cells.inputs[i], t.m("FLOOR", v))
            lines.append(t.m("MULTIPLY", t.m("PINGPONG", v, 0.5), step))
        tone = t.n("TexWhiteNoise")
        t.put(tone.inputs[0], cells.outputs[0])
        col = t.mix(t.rng(tone.outputs[0], 0.0, 1.0, 0.0, 0.5), col, tuple(c * 0.36 for c in base))
        d = t.m("MINIMUM", *lines)
        joint = t.rng(d, 0.006, 0.016, 1.0, 0.0)
        col = t.mix(t.rng(t.m("ADD", d, t.m("MULTIPLY", mid, 0.2)), 0.08, 0.42, 0.6, 0.0), col, tuple(c * 0.24 for c in base))   # dirt along them
    for turn, k in ((0.35, 0.62), (1.75, 0.5)):                 # tyres: long soft bands, two ways across
        mp, nz = t.n("Mapping"), t.n("TexNoise")
        mp.inputs["Rotation"].default_value, mp.inputs["Scale"].default_value = (0.0, 0.0, turn), (0.03, 0.9, 1.0)
        t.put(mp.inputs["Vector"], t.geo.outputs["Position"])
        t.put(nz.inputs["Vector"], mp.outputs[0])
        nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value, nz.inputs["Distortion"].default_value = 1.0, 4.0, 0.6
        band = t.m("MULTIPLY", t.rng(nz.outputs[0], 0.51, 0.64), t.rng(mid, 0.3, 0.65, 0.35, 1.0))
        col = t.mix(t.m("MULTIPLY", band, k), col, tuple(c * 0.17 for c in base))
    oil = t.n("TexVoronoi")                                      # drops and pools of oil, here and there
    t.put(oil.inputs["Vector"], t.geo.outputs["Position"])
    oil.inputs["Scale"].default_value = 0.42
    spot = t.m("MULTIPLY", t.rng(t.m("ADD", oil.outputs["Distance"], t.m("MULTIPLY", fine, 0.25)), 0.16, 0.34, 1.0, 0.0), t.rng(big, 0.46, 0.56))
    col = t.mix(t.m("MULTIPLY", spot, 0.8), col, (0.018, 0.016, 0.014))
    vor = t.n("TexVoronoi", feature="DISTANCE_TO_EDGE")          # cracks
    wob = t.n("VectorMath", operation="ADD")
    nz = t.n("TexNoise")
    t.put(nz.inputs["Vector"], t.geo.outputs["Position"])
    nz.inputs["Scale"].default_value = 1.3
    t.put(wob.inputs[0], t.geo.outputs["Position"])
    t.put(wob.inputs[1], nz.outputs[1])
    t.put(vor.inputs["Vector"], wob.outputs[0])
    vor.inputs["Scale"].default_value = 0.11
    crack = t.m("MULTIPLY", t.rng(vor.outputs[0], 0.0004, 0.0016, 1.0, 0.0), t.rng(t.noise(0.13, 2.0), 0.5, 0.56))
    col = t.mix(t.m("MULTIPLY", crack, 0.75), col, tuple(c * 0.12 for c in base))
    if joint is not None:
        col = t.mix(joint, col, tuple(c * 0.14 for c in base))
    col = t.mix(t.rng(fine, 0.35, 0.75, 0.0, 0.3), col, tuple(c * 0.4 for c in base))
    damp = t.rng(t.noise(0.11, 5.0, 0.6), 0.62, 0.68)
    col = t.mix(t.m("MULTIPLY", damp, 0.62), col, tuple(c * 0.2 for c in base))
    rough = t.m("SUBTRACT", 0.9, t.m("ADD", t.m("MULTIPLY", damp, 0.45), t.m("MULTIPLY", spot, 0.25)))
    return t.bsdf(col, rough, 0.0, fine, 0.0025)


def _look(t: _Tree, kind: str, colour):
    """The shader of one kind of face."""
    base = _lin(colour)
    dark = tuple(c * 0.55 for c in base)
    if kind in ("quay_wall", "sheet_pile", "cope", "ladder", "fender"):      # what stands in the water: a tide line on it
        up = t.m("SUBTRACT", t.z(), t.attr("fr_area_water"))
        wave = t.rng(t.noise(0.9, 4.0), 0.3, 0.7, -0.25, 0.25)
        wet = t.rng(t.m("SUBTRACT", up, wave), 0.15, 0.75, 1.0, 0.0)
        green = t.m("MULTIPLY", t.rng(t.m("SUBTRACT", up, wave), -0.2, 0.55, 1.0, 0.0), t.rng(t.noise(3.0), 0.35, 0.65, 0.4, 1.0))
    else:
        wet = green = None
    if kind in ("concrete", "asphalt"):
        return _driven(t, base, kind == "concrete")
    if kind in ("quay_wall", "cope", "slab_edge", "kerb"):
        big, fine, run = t.noise(0.35), t.noise(24.0, 6.0), t.noise(1.0, 5.0, 0.6, (1.6, 1.6, 0.14))
        col = t.mix(t.rng(big, 0.35, 0.7), base, tuple(c * 0.74 for c in base))
        if kind == "quay_wall":                                              # rain and rust run down it
            col = t.mix(t.m("MULTIPLY", t.rng(run, 0.52, 0.72), 0.55), col, dark)
        col = t.mix(t.rng(fine, 0.3, 0.75, 0.0, 0.3), col, dark)
        rough = 0.86
        if wet is not None:
            col = t.mix(t.m("MULTIPLY", wet, 0.6), col, tuple(c * 0.4 for c in base))
            col = t.mix(t.m("MULTIPLY", green, 0.7), col, (0.022, 0.035, 0.014))
            rough = t.rng(wet, 0.0, 1.0, 0.86, 0.4)
        return t.bsdf(col, rough, 0.0, fine)
    if kind == "sheet_pile":
        big, fine = t.noise(0.8), t.noise(9.0, 7.0, 0.65)
        col = t.mix(t.rng(big, 0.35, 0.65), base, (0.13, 0.055, 0.025))
        col = t.mix(t.rng(fine, 0.45, 0.75, 0.0, 0.7), col, (0.045, 0.028, 0.018))
        col = t.mix(t.m("MULTIPLY", green, 0.75), col, (0.02, 0.032, 0.014))
        return t.bsdf(col, t.rng(wet, 0.0, 1.0, 0.8, 0.42), 0.15, fine, 0.006)
    if kind in ("quay_kerb", "ladder", "bollard"):                            # paint that is chipped and walked off
        chip, big = t.noise(7.0, 7.0, 0.65), t.noise(0.9)
        rust = (0.10, 0.045, 0.022)
        col = t.mix(t.rng(big, 0.3, 0.7, 0.0, 0.5), base, tuple(c * 0.7 for c in base))
        k = t.rng(chip, 0.52 if kind != "bollard" else 0.56, 0.6 if kind != "bollard" else 0.68)
        col = t.mix(k, col, rust)
        if green is not None:
            col = t.mix(t.m("MULTIPLY", green, 0.8), col, (0.02, 0.03, 0.013))
        return t.bsdf(col, t.rng(k, 0.0, 1.0, 0.45, 0.85), 0.0, chip, 0.002)
    if kind == "fender":
        fine = t.noise(12.0)
        col = t.mix(t.rng(fine, 0.35, 0.7, 0.0, 0.6), base, tuple(min(c * 2.4 + 0.01, 1.0) for c in base))
        col = t.mix(t.m("MULTIPLY", green, 0.6), col, (0.018, 0.028, 0.012))
        return t.bsdf(col, t.rng(wet, 0.0, 1.0, 0.75, 0.35), 0.0, fine)
    if kind == "drain":                                                       # a cast grating: slots across the channel
        sep = t.n("SeparateXYZ")
        t.put(sep.inputs[0], t.n("UVMap").outputs[0])
        gap = t.m("GREATER_THAN", t.m("FRACT", t.m("DIVIDE", sep.outputs[0], 0.045)), 0.5)
        col = t.mix(gap, t.mix(t.rng(t.noise(5.0), 0.35, 0.7), (0.06, 0.055, 0.05), (0.09, 0.05, 0.03)), (0.004, 0.004, 0.004))
        return t.bsdf(col, 0.6, 0.0)
    if kind in AS.SEE_THROUGH:
        sep = t.n("SeparateXYZ")
        t.put(sep.inputs[0], t.n("UVMap").outputs[0])
        if kind == "fence_wire":                                              # welded mesh, 50 x 200 mm, 5 and 6 mm wires
            a = t.m("LESS_THAN", t.m("FRACT", t.m("DIVIDE", sep.outputs[0], 0.05)), 0.10)
            b = t.m("LESS_THAN", t.m("FRACT", t.m("DIVIDE", sep.outputs[1], 0.20)), 0.03)
            on = t.m("MAXIMUM", a, b)
        else:
            on = t.m("LESS_THAN", t.m("FRACT", t.m("DIVIDE", sep.outputs[0], AS.PALE[0])), AS.PALE[1] / AS.PALE[0])
        mix = t.n("MixShader")
        t.put(mix.inputs[0], on)
        t.put(mix.inputs[1], t.n("BsdfTransparent").outputs[0])
        t.put(mix.inputs[2], t.bsdf(base, 0.5, 0.3))
        return mix.outputs[0]
    big = t.noise(1.4)                                                        # fence steel: powder-coated
    return t.bsdf(t.mix(t.rng(big, 0.35, 0.7, 0.0, 0.5), base, tuple(c * 0.75 for c in base)), 0.5, 0.3)


def material(kind: str):
    """The look of one of ``area_shapes.KINDS``."""
    name = f"FR yard {kind}"
    mat = bpy.data.materials.get(name)
    if mat is not None and mat.library is None and mat.get("fr_area_version") == VERSION:
        return mat
    if mat is None or mat.library is not None:
        mat = bpy.data.materials.new(name)
    colour = next(k[2] for k in AS.KINDS if k[0] == kind)
    t = _Tree(mat)
    t.nt.links.new(_look(t, kind, colour), t.out.inputs[0])
    mat["fr_area_version"] = VERSION
    mat.diffuse_color = (*_lin(colour), 0.25 if kind in AS.SEE_THROUGH else 1.0)
    if kind in AS.SEE_THROUGH:
        mat.surface_render_method = "DITHERED"
    return mat


# =====================================================================================================================
# drawing the pieces
# =====================================================================================================================

def collection(scene, new: bool = False):
    tc = MT.collection(scene)
    if tc is None:
        return None
    c = next((c for c in tc.children if c.get(TAG) is not None), None)
    if c is None and new:
        c = bpy.data.collections.new(COLL)
        c[TAG] = ""
        tc.children.link(c)
    return c


def objects(scene) -> dict:
    """{piece id: its object}."""
    c = collection(scene)
    return {ob[TAG]: ob for ob in c.objects if ob.get(TAG)} if c is not None else {}


def _write(me, a: dict) -> None:
    n = len(a["loop_total"])
    co, back = np.unique(np.round(a["co"], 5), axis=0, return_inverse=True)
    verts = back.reshape(-1).astype(np.int32)
    me.clear_geometry()
    me.vertices.add(len(co))
    me.vertices.foreach_set("co", co.astype(np.float32).ravel())
    me.loops.add(len(verts))
    me.loops.foreach_set("vertex_index", verts)
    me.polygons.add(n)
    me.polygons.foreach_set("loop_start", a["loop_start"])
    mats = [material(k) for k, _c in a["slots"]]
    if [m for m in me.materials] != mats:
        me.materials.clear()
        for m in mats:
            me.materials.append(m)
    me.polygons.foreach_set("material_index", a["slot"])
    uv = me.uv_layers.new(name="UVMap")
    uv.data.foreach_set("uv", a["uv"].ravel())
    me.update(calc_edges=True)
    me.validate()
    me.set_sharp_from_angle(angle=math.radians(35.0))


def _drop(ob) -> None:
    me = ob.data
    bpy.data.objects.remove(ob)
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)


def refresh(scene, new: bool = False) -> int:
    """The drawn pieces as the terrain has them; returns how many meshes were written. ``new``: objects may be made and
    taken away – only with a change the user makes."""
    t = MT.current(scene)
    if t is None:
        return 0
    tc = MT.collection(scene)
    have = objects(scene)
    if not have and not (new and A.pieces(t)):
        return 0
    t0 = time.perf_counter()
    ptr = tc.as_pointer()
    kept = _CACHE.get(ptr)
    if kept is None or kept[0] is not t:
        kept = _CACHE[ptr] = (t, {})
    drawn = A.sync(t, kept[1])
    n = 0
    for pid, mesh in drawn.parts.items():
        ob = have.pop(pid, None)
        if ob is None:
            if not new:
                continue
            ob = bpy.data.objects.new(pid, bpy.data.meshes.new(pid))
            ob[TAG] = pid
            collection(scene, True).objects.link(ob)
        st = t.stamp(pid)
        if isinstance(st, A.Quay) and ob.get("fr_area_water") != st.level:
            ob["fr_area_water"] = float(st.level)
        a = mesh.arrays()
        key = f"{VERSION} {zlib.crc32(a['co'].tobytes() + a['kind'].tobytes()):08x}"
        if ob.get(KEY) == key and len(ob.data.polygons):
            continue
        _write(ob.data, a)
        ob[KEY] = key
        n += 1
    for ob in have.values():
        if new:
            _drop(ob)
        elif len(ob.data.polygons):
            ob.data.clear_geometry()
            ob[KEY] = ""
    TIMES["pieces"] = time.perf_counter() - t0
    return n


def _stroke() -> bool:
    from . import ops_maker_terrain
    return ops_maker_terrain.running()


def on_tiles(scene, ids) -> None:
    """``maker_terrain.AFTER_UPDATE``: a fence stands on the ground that was changed."""
    if ids and not _stroke() and objects(scene):
        refresh(scene)


def stroke_end(scene) -> None:
    if objects(scene):
        refresh(scene)


# =====================================================================================================================
# one piece added, changed, moved, taken away
# =====================================================================================================================

def terrain(scene) -> T.Terrain:
    t = MT.current(scene)
    if t is None:
        raise A.AreaError(MT.problem(scene) or "The surfaces, quays and fences need the ground: make the terrain first.")
    return t


def pieces(scene) -> list:
    t = MT.current(scene)
    return A.pieces(t) if t is not None else []


_PROBS: dict = {"key": None, "rows": []}


def problems(scene, pid: str) -> list:
    """What is wrong with a piece where it lies, in words (kept until the ground changes: the page asks at every redraw)."""
    t = MT.current(scene)
    if t is None or t.stamp(pid) is None:
        return []
    key = (id(t), t.version, pid)
    if _PROBS["key"] != key:
        _PROBS.update(key=key, rows=[str(p) for p in A.problems(t, pid)])
    return _PROBS["rows"]


def _changed(scene, t) -> None:
    """After a change of the pieces: saved, the ground written, the things on it drawn."""
    from . import maker_roads
    MT._put_meta(MT.collection(scene), t)
    MT.update(scene)
    refresh(scene, new=True)
    maker_roads.write(scene, new=False)


def add(scene, st) -> str:
    t = terrain(scene)
    A.add(t, st)
    _changed(scene, t)
    return st.id


def change(scene, pid: str, **settings) -> None:
    t = terrain(scene)
    A.change(t, pid, **settings)
    _changed(scene, t)


def move(scene, pid: str, dx: float, dy: float, turn: float = 0.0) -> None:
    t = terrain(scene)
    A.move(t, pid, dx, dy, turn)
    _changed(scene, t)


def remove(scene, pid: str) -> None:
    t = terrain(scene)
    A.remove(t, pid)
    _changed(scene, t)


# =====================================================================================================================
# a generated area
# =====================================================================================================================

def record(scene) -> dict | None:
    """{"rules", "kind", "size", "number", "fixed", "own"} of the area that stands, with "at", "spot", "marks" … ; None."""
    tc = MT.collection(scene)
    try:
        d = json.loads(tc.get(DATA, "")) if tc is not None and tc.get(DATA) else None
    except (TypeError, ValueError):
        return None
    return d if isinstance(d, dict) and d.get("kind") in G.KINDS else None


def _machine(scene) -> tuple | None:
    """The machines' rectangle on the ground and the height they stand on, or None."""
    rect = MT._pad_rect(scene, MT._measure(scene))
    return None if rect is None else (tuple(map(float, rect)), float(MT._pad_z(scene, None)))


def _things(scene) -> list:
    from . import surroundings as SU
    return [ob for ob in SU.props(scene) if ob.get(MINE)] + _driven_in(scene)


def _driven_in(scene) -> list:
    """The vehicles and the ship of the area (their top objects): they are no props."""
    from . import boats, vehicles
    own = [vehicles._collection(scene), boats._collection(scene)] if bpy.data.collections else []
    return [ob for c in own for ob in c.objects if ob.get(MINE) and ob.parent is None]


def _marks(scene) -> dict:
    """How the area is now, in a few numbers per part: what differs from the marks kept was changed by hand."""
    from . import maker_car_park, maker_workshop as MW
    t = MT.current(scene)

    def crc(*parts):
        c = 0
        for q in parts:
            c = zlib.crc32(q if isinstance(q, bytes) else str(q).encode(), c)
        return c
    ws = MW.get(scene)
    own = [json.dumps(s.to_data(), sort_keys=True, default=T._plain) for s in t.stamps if s.KIND not in ("building", "yard", "pad", "road", "crossing", "roundabout")
           and not s.id.startswith("car park")]
    roads = [json.dumps({k: v for k, v in s.to_data().items() if k in ("points", "kind", "width", "joins")}, sort_keys=True, default=T._plain)
             for s in t.stamps if s.KIND == "road"]
    return {"ground": crc(np.round(t.base, 3).tobytes(), np.round(t.paint, 3).tobytes()), "pieces": crc(*sorted(own)), "roads": crc(*sorted(roads)),
            "plants": crc(*[np.round(v, 3).tobytes() for _k, v in sorted(t.channels.items())]),
            "workshop": crc(json.dumps(W.to_data(ws), sort_keys=True, default=str)) if ws is not None else 0,
            "things": crc(*sorted(f"{ob.get('fr_prop')} {ob.location.x:.2f} {ob.location.y:.2f} {ob.location.z:.2f} {ob.rotation_euler.z:.3f}" for ob in _things(scene))),
            "parking": crc(json.dumps(maker_car_park.parks(scene), sort_keys=True, default=str))}


_WORDS = {"ground": "the shape or paint of the ground", "pieces": "the surfaces, quay, fence or water", "roads": "the roads", "plants": "the plants",
          "workshop": "the buildings", "things": "the things that stand there", "parking": "the car park"}


def by_hand(scene) -> list:
    """What was changed by hand since the area was made, in words."""
    r = record(scene)
    if r is None or MT.current(scene) is None:
        return []
    now = _marks(scene)
    return [_WORDS[k] for k, v in (r.get("marks") or {}).items() if k in _WORDS and now.get(k) != v]


def own_buildings(scene) -> list:
    """The buildings that no area made."""
    from . import maker_site, maker_workshop as MW
    if MW.get(scene) is None:
        return []
    ours = set((record(scene) or {}).get("buildings", []))
    return [b for b in maker_site.buildings(scene) if b.id not in ours]


def would_lose(scene, keep_workshop: bool = False) -> tuple:
    """(title, sentence) of the question before an area takes the place of what is there; ("", "") = nothing is lost."""
    from . import maker_workshop as MW
    r, t = record(scene), MT.current(scene)
    rows = []
    if t is not None and r is None:
        rows.append("the ground that is there, with its roads, water and plants")
    elif r is not None:
        rows += by_hand(scene)
    changed, rows = (rows, []) if r is not None else ([], rows)
    if own_buildings(scene) and not keep_workshop or MW.has_workshop(scene) and MW.get(scene) is None:
        names = [b.name for b in own_buildings(scene)] or ["the workshop"]
        rows.append(" and ".join(names[:3]) + (" and more" if len(names) > 3 else ""))
    if changed:
        also = f" It takes the place of {_and(rows)} too." if rows else ""
        return "Replace your changes?", f"You changed {_and(changed)}. The new area would not have that.{also}"
    if rows:
        stay = " Your buildings stay." if keep_workshop else ""
        return "Replace what is there?", f"The new area takes the place of {_and(rows)}.{stay}"
    return "", ""


def _and(rows) -> str:
    return rows[0] if len(rows) == 1 else ", ".join(rows[:-1]) + " and " + rows[-1]


def _clear_plants(scene) -> None:
    """Every layer of plants and rocks with its object: a terrain made again would keep them (its own Make does, so that they
    can be painted anew) and they pile up to the most a terrain holds."""
    from . import maker_scatter as MS
    coll = MS.collection(scene)
    if coll is None:
        return
    for ob in list(coll.objects):
        _drop(ob)
    bpy.data.collections.remove(coll)
    MS.forget()


def _clear(scene, keep_workshop: bool) -> None:
    """What the last area put down and the terrain does not take along: its things, its car park, its workshop."""
    from . import maker_car_park, maker_workshop as MW
    r = record(scene) or {}
    _clear_plants(scene)
    _clear_things(scene)
    for pid in r.get("parks", []):
        if maker_car_park.park(scene, pid) is not None:
            maker_car_park.remove(scene, pid)
    if keep_workshop:
        ours = [b for b in r.get("buildings", [])]
        from . import maker_site
        for bid in ours:
            if maker_site.building(scene, bid) is not None:
                maker_site.remove(scene, bid)
    elif MW.has_workshop(scene):
        MW.remove(scene)


def _clear_things(scene) -> None:
    """The stores, people, vehicles and the ship."""
    from . import boats, maker_area_use, vehicles, yard_goods
    out = _driven_in(scene)
    ships = [ob for ob in out if ob.get(maker_area_use.BOAT)]
    for ob in ships:
        boats.remove(scene, ob)
    if len(out) > len(ships):
        vehicles.remove(scene, *[ob for ob in out if ob not in ships], shapes=False)
    obs = _things(scene)
    shapes = {ob.data for ob in obs if ob.data is not None}
    bpy.data.batch_remove(obs)                             # (one by one each of them looks through the whole project)
    bpy.data.batch_remove([me for me in shapes if me.users == 0 and not me.get(yard_goods.STAMP)])     # (the next place shows many of them again)


def _with_the_ground(scene, put_back: bool) -> None:
    """``maker_terrain.BEFORE_REMOVE``: with Remove what stood on the place goes too, nothing is left in the air."""
    from . import vehicles, yard_goods
    if put_back and record(scene) is not None:
        _clear_things(scene)
        yard_goods.tidy()
        vehicles.tidy()


def _box_of(scene, machine, keep: bool) -> tuple:
    """((length, width) of what the area is laid round, its middle, the height it stands on) – the machines, with
    ``keep`` the user's own buildings too."""
    rect, z = machine if machine is not None else (None, None)
    if keep:
        for b in own_buildings(scene):
            pts = [p for poly in b.polys for p in poly] + [c for a in S.aprons(b) for c in a.corners()]
            q = (min(p[0] for p in pts) - 0.5, min(p[1] for p in pts) - 0.5, max(p[0] for p in pts) + 0.5, max(p[1] for p in pts) + 0.5)
            inside = rect is not None and q[0] <= (rect[0] + rect[2]) / 2 <= q[2] and q[1] <= (rect[1] + rect[3]) / 2 <= q[3]
            if rect is None or inside:
                z = b.level - G.FLOOR
            rect = q if rect is None else (min(rect[0], q[0]), min(rect[1], q[1]), max(rect[2], q[2]), max(rect[3], q[3]))
    if rect is None:
        return None, None, None
    return (rect[2] - rect[0], rect[3] - rect[1]), ((rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2), z


_NEXT: dict = {"key": None, "plan": None}


def planned(scene, kind: str, size: str, number: int, fixed=None, keep_workshop: bool = False, rules: int = G.RULES) -> tuple:
    """(the plan ``generate`` would lay out now, the middle of the machine's place, its height). The last one is kept: the vehicles' shapes are
    asked for before the place is made."""
    was = record(scene)
    box, at, z = _box_of(scene, _machine(scene), keep_workshop)
    if at is None:
        at, z = (was["at"][:2], was["at"][2]) if was is not None else ((0.0, 0.0), 0.0)
    spot = G.spot_for(size, box)
    key = json.dumps([kind, size, number, spot, fixed or {}, rules])
    if _NEXT["key"] != key:
        _NEXT.update(plan=G.make(kind, size, number, spot, fixed, rules), key=key)
    plan = _NEXT["plan"]
    return G.Plan(json.loads(json.dumps(plan.data)), list(plan.left_out)), at, z


def generate(scene, kind: str, size: str, number: int, fixed: dict | None = None, keep_workshop: bool = False, rules: int = G.RULES) -> dict:
    """The area round the machine: {"said": words, "left_out": …}. Everything of the last one goes, what the user has and
    ``keep_workshop`` names stays. Nothing is changed when it cannot be made (``AreaGenError``)."""
    from . import maker_area_use, maker_car_park, maker_coast, maker_roads, maker_scatter as MS, maker_workshop as MW, vehicles, yard_goods
    t0 = time.perf_counter()
    was = record(scene)
    plan, at, z = planned(scene, kind, size, number, fixed, keep_workshop, rules)
    p = plan.data
    place = (round(float(at[0]), 4), round(float(at[1]), 4), round(float(z), 6))
    b = G.build(p, place, workshop=False)
    TIMES["core"] = time.perf_counter() - t0
    t1 = time.perf_counter()
    sea_was = maker_coast._data(scene).get("sea_was")
    _clear(scene, keep_workshop)
    if b.shore is None and sea_was:                        # from a quay to a yard: the background from before the sea
        MT.remove(scene, put_back=True)
        sea_was = None
    t = b.t
    layers, ids = [w for w in G.PLANTS if w in b.plants and float(b.plants[w].max()) > 0], []
    ids = maker_coast._free_ids(_NoLayers, scene, len(layers))
    for what, lid in zip(layers, ids):
        t.channel(MS.S.PREFIX + lid)[...] = T.snap_channel(b.plants[what])
    MT.make(scene, made=t)
    coll = MT.collection(scene)
    TIMES["ground"] = time.perf_counter() - t1
    t1 = time.perf_counter()
    said = list(b.said)
    MS.set_region(scene, "dunes" if kind == "quay" else "temperate")
    for what, lid in zip(layers, ids):
        k, name, where = G.PLANTS[what]
        more = {"place": where} if where else {}
        MS.add_layer(scene, k, name=name, seed=number % 100000 + 1, **more)
    MS._drop_unused()                                      # (only now: the next area mostly shows the same plants)
    TIMES["plants"] = time.perf_counter() - t1
    t1 = time.perf_counter()
    if p["halls"]:
        ws = None
        for d in p["halls"]:
            one = G.hall_workshop(d, place)
            ws = one if ws is None else G.H.put(ws, one)[0]
        before = MW.get(scene)
        had = {q.id for q in S.buildings(before)} if before is not None else set()
        if before is None:
            MW.new_from(scene, ws)
        else:
            _add_halls(scene, before, p, place)
        built = [q.id for q in S.buildings(MW.get(scene)) if q.id not in had]
    TIMES["workshop"] = time.perf_counter() - t1
    t1 = time.perf_counter()
    parks = []
    if b.parking:
        try:
            parks.append(_park(scene, b.parking))
        except maker_car_park.C.ParkError as e:
            said.append(f"There is no car park: {e}")
    _put_things(scene, b.things)
    refresh(scene, new=True)
    maker_roads.write(scene)
    maker_roads.holes(scene, MT.current(scene).tile_ids())
    live, scene.fresing.live_update = scene.fresing.live_update, b.shore is None and scene.fresing.live_update   # (a quay: the sea builds it once, below)
    try:
        MT.take_the_floor(scene)
    finally:
        scene.fresing.live_update = live
    if b.shore is not None:
        maker_coast.take_shore(scene, b.shore, sea_was)
    TIMES["things"] = time.perf_counter() - t1
    TIMES.update(maker_area_use.put(scene, p, place, _ground_at(scene, kind, place)))
    yard_goods.tidy()
    vehicles.tidy()
    coll = MT.collection(scene)
    rec = {"rules": rules, "kind": kind, "size": size, "number": number, "fixed": p["fixed"], "own": bool(keep_workshop), "at": list(place),
           "spot": p["spot"], "buildings": built if p["halls"] else [], "parks": parks}
    coll[DATA] = json.dumps(rec)
    rec["marks"] = _marks(scene)
    coll[DATA] = json.dumps(rec)
    MT._see_all(scene)
    TIMES["generate"] = time.perf_counter() - t0
    return {"said": said, "left_out": plan.left_out, "record": rec}


def place(scene):
    """((x, y), (x, y)): the box of the generated place – its pads, slab, quay and buildings with some room; None: none."""
    from . import maker_site
    if record(scene) is None:
        return None
    P = [p[:2] for s in pieces(scene) for p in (getattr(s, "outline", None) or s.points)]
    P += [p[:2] for b in maker_site.buildings(scene) for q in b.polys for p in q]
    if not P:
        return None
    x, y = [p[0] for p in P], [p[1] for p in P]
    return (min(x) - 12.0, min(y) - 12.0), (max(x) + 12.0, max(y) + 12.0)


def _in_the_way(scene) -> list:
    """What a new road goes round besides the buildings: the car parks, as outlines in the world."""
    from . import maker_car_park as MCP
    out = []
    for s in MCP.parks(scene):
        c, d = math.cos(s["turn"]), math.sin(s["turn"])
        out.append([(s["x"] + c * p[0] - d * p[1], s["y"] + d * p[0] + c * p[1]) for p in MCP.plan(s).outline])
    return out


def workshop_down(scene, bid: str | None = None) -> str:
    """"Put this workshop on my terrain": level ground of its own under the building (None: the biggest) and a road to its
    main door, meeting the apron at its height. Done again it lays both anew. In words."""
    from ..core import roads as R
    from . import maker_roads, maker_site
    t = terrain(scene)
    bs = maker_site.buildings(scene)
    if not bs:
        raise G.AreaGenError("There is no workshop yet: make one on the Workshop tab, or with Add building.")
    b = next((q for q in bs if q.id == bid), None) or max(bs, key=lambda q: q.area)
    pid, rid = f"pad {b.id}", f"way {b.id}"
    old = t.stamp(pid)
    off = [p for q in bs if q.id != b.id for p in q.polys] + _in_the_way(scene)
    way = G.way_to_door(t, b, rid, off)                     # refused before anything is changed
    if old is not None:
        A.remove(t, pid)
    A.add(t, A.pad_under(t, b, pid=pid))
    if any(r.id == rid for r in R.roads(t)):
        R.remove(t, rid)

    def lay(terr):
        return R.add(terr, R.new(way["kind"], way["points"], id=rid, joins=way["joins"], pins=way["pins"], follow=False))
    maker_roads._change(scene, lay, (rid,))
    refresh(scene, new=True)
    to = "the nearest road" if way["joins"][0] else "the edge of the ground"
    return f"{b.name} stands on level ground of its own, with a road from {to} to its main door"


class _NoLayers:
    """(a new terrain has no plant layers yet)"""

    @staticmethod
    def layers(_scene):
        return []


def _add_halls(scene, before, p, place) -> None:
    """The area's halls beside the user's own buildings: each its own row of ``workshop_halls``."""
    from . import maker_workshop as MW
    ws = MW.copy(scene)
    for d in p["halls"]:
        ws = G.H.put(ws, G.hall_workshop(d, place))[0]
    MW.new_from(scene, ws, before=before)


def _park(scene, c: dict) -> str:
    """The car park of the plan, on the app's own car parks: gravel, cars, no lamps and trees of its own."""
    from . import maker_car_park as MCP
    wide = {"length": c["length"], "width": c["width"]}
    turn = 0.0
    gate = [-c["length"] / 2 if c["way_in"][0] < c["x"] else c["length"] / 2, 0.0]
    pick = scene.fresing.maker.car_park_pick
    pid = MCP.add(scene, **wide, x=c["x"], y=c["y"], turn=turn, gate=gate, surface="gravel", trees=False, lamps=False, barriers=False, arrows=False,
                  accessible=0, charging=0, fill=c["fill"], seed=c["seed"], name="Parking")
    scene.fresing.maker.car_park_pick = pick or pid
    return pid


def _put_things(scene, rows) -> None:
    """Containers, masts, pallets: ordinary props; those of one kind and colour share one mesh."""
    from . import props_scale, surroundings as SU
    if not rows:
        return
    coll = SU._collection(scene, SU.PROPS_COLLECTION)
    show, meshes = scene.fresing.props_visible, {}
    for q in rows:
        k = (q["kind"], q["look"])
        label = SU.S.PROPS[q["kind"]][0]
        me = meshes.get(k)
        if me is None:
            me = meshes[k] = props_scale.make_mesh(q["kind"], label, {}, scene=scene)
            props_scale.recolour(me, q["look"])
        ob = bpy.data.objects.new(label, me)
        coll.objects.link(ob)
        ob[SU.PROP_TAG] = q["kind"]
        ob[MINE] = 1
        if q["look"]:
            ob[props_scale.LOOK_KEY] = q["look"]
        props_scale.ensure_modifier(ob, scene)
        ob.location = (q["x"], q["y"], q["z"])
        ob.rotation_euler = (0.0, 0.0, math.radians(q["turn"]))
        ob.hide_render = ob.hide_viewport = not show


def _ground_at(scene, kind: str, at):
    """z(x, y) of what one stands on there: the slab is level, a field's gravel lies on its ground."""
    if kind != "field":
        return lambda x, y: np.full(np.shape(x), at[2] + G.TOP)
    t = MT.current(scene)
    return lambda x, y: np.array([t.height(float(a), float(b)) for a, b in zip(np.ravel(x), np.ravel(y))])


def words(scene, out: dict) -> str:
    """The page's line after Generate."""
    r = out["record"]
    n = len(_things(scene))
    text = f"{G.WORDS[r['kind']]}, number {r['number']}: {plural(len(r['buildings']), 'building')}, {plural(n, 'thing')}."
    more = [q.sentence() for q in out["left_out"]] + out["said"]
    return " ".join([text] + [m if m.endswith(".") else m + "." for m in more])


# =====================================================================================================================
# registering
# =====================================================================================================================

def forget(*_args) -> None:
    _CACHE.clear()


@bpy.app.handlers.persistent
def _on_load(*_args) -> None:
    from . import ops_maker_area
    forget()
    ops_maker_area.forget()


def _hooks():
    from . import ops_maker_terrain
    return ((MT.AFTER_UPDATE, on_tiles), (MT.BEFORE_REMOVE, _with_the_ground), (ops_maker_terrain.STROKE_END, stroke_end), (bpy.app.handlers.load_post, _on_load))


def register():
    for lst, fn in _hooks():
        if fn not in lst:
            lst.append(fn)


def unregister():
    for lst, fn in _hooks():
        while fn in lst:
            lst.remove(fn)
    _CACHE.clear()
    from . import ui_maker_area
    ui_maker_area.free_pictures()
