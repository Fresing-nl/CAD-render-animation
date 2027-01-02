"""Drawn buildings in Blender (task 1018c): what ``core/building_draw`` gives, as meshes, shared pieces and materials.

    obs = add(b, "full")                 one building: its own mesh and, as a child, the pieces it shares
    street(buildings, "light")           many of them
    place(ob, face)                      ("main/0/2/1", "glass"): which place of the building a face is

**The same window is one mesh for a whole street.** A building's own mesh holds its walls, roof and panes (1018b's looks read the
building's number from them); frames, doors, shutters, railings stand once in the hidden collection ``FR building pieces``
and a small mesh of points puts them there (Geometry Nodes, Instance on Points). ``joined=True`` = everything in one mesh, as a
town of thousands wants it for the houses far away.

Materials are 1018b's (``blender/building_looks.py``); without that file, and for the few fields it does not know (cloth,
leaves, dark, a far front's sheet of windows), the plain ones here.
"""

from __future__ import annotations

import math

import bpy
import numpy as np

from ..core import building_draw as D
from ..core.building_pieces import looks as LK
from .maker_looks import T, lin

LIBRARY = "FR building pieces"
GROUP = "FR building pieces put"
SLOT = "fr_slot"                         # face / point, integer: place * 64 + what (``place``)
AGE = {"new": "new", "lived in": "lived", "old": "old", "run down": "rundown", "renovated": "new"}
CLOTH = {"red": "#a63a30", "green": "#2f5a4a", "blue": "#35506e", "cream": "#e2d8c2", "yellow": "#c99a48", "white": "#e8e6e0"}


# ----------------------------------------------------------------------------------------------------------------------
# materials
# ----------------------------------------------------------------------------------------------------------------------

def _rgb(text: str) -> tuple:
    h = (LK.hex_of(text) or "#8c8a85")[1:]
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def material(field: str, choice: str, age: str = "lived"):
    """The material of a face: 1018b's look, or one of the plain ones."""
    if field not in LK.OWN:
        try:
            from . import building_looks as L
            return L.material(field, choice, age)
        except ImportError:
            pass
    name = f"FR building {field} {choice}"
    mat = bpy.data.materials.get(name)
    if mat is not None and mat.library is None:
        return mat
    mat = bpy.data.materials.new(name)
    t = T(mat)
    {"run": _run, "cloth": _cloth, "plant": _plant, "panel": _panel, "dark": _dark, "grid": _grid}.get(field, _plain)(t, mat, field, choice)
    return mat


def _show(mat, c) -> None:
    mat.diffuse_color = (*lin(c), 1.0)


def _plain(t, mat, field, choice) -> None:
    glass = field == "glass"
    c = (.09, .11, .13) if glass else _rgb(choice)
    t.out(t.bsdf(lin(c), .08 if glass else .75))
    _show(mat, c)


def _uv(t):
    s = t.n("ShaderNodeSeparateXYZ", Vector=t.n("ShaderNodeUVMap").outputs[0])
    return s.outputs[0], s.outputs[1]


def _cloth(t, mat, field, choice) -> None:
    words = choice.split()
    c = lin(_rgb(CLOTH.get(words[-1] if words else "", "#e2d8c2")))
    if "striped" in words:
        u, _v = _uv(t)
        s = t.m("GREATER_THAN", t.m("FRACT", t.m("MULTIPLY", u, 3.6)), .5)
        c = t.mix(s, c, lin(_rgb(CLOTH["cream"])))
    a = t.bsdf(c, .9)
    b = t.n("ShaderNodeBsdfTranslucent", Color=c).outputs[0]
    t.out(t.mix_shader(.35, a, b))
    _show(mat, _rgb(CLOTH.get(words[-1] if words else "", "#e2d8c2")))


def _plant(t, mat, field, choice) -> None:
    dark, light = ((.045, .085, .025), (.12, .19, .05)) if choice != "hedge" else ((.035, .07, .025), (.09, .15, .045))
    if choice.startswith("#"):
        base = lin(_rgb(choice))
        dark, light = tuple(x*.48 for x in base), tuple(x*1.35 for x in base)
    c = t.mix(t.rng(t.noise(t.obj(), 9.0, 3.0, .7), .3, .7), dark, light)
    t.out(t.mix_shader(.3, t.bsdf(c, .6), t.n("ShaderNodeBsdfTranslucent", Color=c).outputs[0]))
    mat.diffuse_color = (*light, 1.0)


def _run(t, mat, field, choice):
    u, v = _uv(t)
    width = t.m("MULTIPLY", u, t.m("SUBTRACT", 1., u))
    grain = t.rng(t.noise(t.obj(), 65., 4.), .23, .72, .1, 1.6)
    weight = t.m("MULTIPLY", grain, t.m("MULTIPLY", width, t.m("SUBTRACT", 1., v)))
    colour = (.30, .078, .019) if choice == "oxide" else (.055, .045, .023)
    t.out(t.mix_shader(weight, t.n("ShaderNodeBsdfTransparent").outputs[0], t.bsdf(colour, .87)))
    mat.diffuse_color = (*colour, .32)


def _dark(t, mat, field, choice) -> None:
    t.out(t.bsdf((.012, .012, .013), .9))
    mat.diffuse_color = (.012, .012, .013, 1.0)


def _panel(t, mat, field, choice) -> None:
    if choice == "glass":
        g = t.n("ShaderNodeBsdfGlossy", Color=(.9, .95, .95, 1), Roughness=.03).outputs[0]
        clear = t.n("ShaderNodeBsdfTransparent", Color=(.82, .9, .88, 1)).outputs[0]
        t.out(t.mix_shader(t.n("ShaderNodeFresnel", IOR=1.45).outputs[0], clear, g))
        mat.diffuse_color = (.6, .7, .7, .4)
        return
    if choice == "solar":                                                 # cells with thin lines, 6 x 10
        u, v = _uv(t)
        line = None
        for x, k in ((u, 6.0), (v, 10.0)):
            f = t.m("ABSOLUTE", t.m("SUBTRACT", t.m("FRACT", t.m("MULTIPLY", x, k)), .5))
            a = t.m("GREATER_THAN", f, .484)
            line = a if line is None else t.m("MAXIMUM", line, a)
        t.out(t.bsdf(t.mix(line, (.010, .013, .026), (.16, .17, .18)), .12))
        mat.diffuse_color = (.02, .025, .05, 1.0)
        return
    if choice.startswith("bars"):                                         # upright bars 11 cm apart, nothing between them
        words = choice.split()[1:]
        c = _rgb(LK._colour(words, LK.WOOD if words[:1] == ["timber"] else LK.METAL, "black"))
        u, _v = _uv(t)
        f = t.m("ABSOLUTE", t.m("SUBTRACT", t.m("FRACT", t.m("DIVIDE", u, .11)), .5))
        clear = t.n("ShaderNodeBsdfTransparent").outputs[0]
        t.out(t.mix_shader(t.m("LESS_THAN", f, .085), clear, t.bsdf(c, .5)))
        mat.diffuse_color = (*c, .4)
        return
    t.out(t.bsdf((.62, .66, .68), .25))
    mat.diffuse_color = (.62, .66, .68, 1.0)


def _grid(t, mat, field, choice) -> None:
    """A sheet over a far front: glass where its windows are, nothing between them."""
    def attr(name):
        s = t.n("ShaderNodeSeparateXYZ", Vector=t.n("ShaderNodeAttribute", _attribute_name=name).outputs["Vector"])
        return s.outputs[0], s.outputs[1], s.outputs[2]
    x, y, _ = attr("fr_pane")
    w, h, num = attr("fr_window")
    fx = t.m("ABSOLUTE", t.m("SUBTRACT", t.m("FRACT", x), .5))
    on = t.m("MULTIPLY", t.m("LESS_THAN", fx, t.m("MULTIPLY", w, .5)), t.m("LESS_THAN", t.m("FRACT", y), h))
    cell = t.n("ShaderNodeCombineXYZ", X=t.m("FLOOR", x), Y=t.m("FLOOR", y), Z=t.m("MULTIPLY", num, 91.0)).outputs[0]
    r = t.n("ShaderNodeTexWhiteNoise", _noise_dimensions="3D", Vector=cell).outputs["Value"]
    glass = t.bsdf(t.mix(t.rng(r, .55, .95), (.022, .028, .034), (.20, .19, .17)), .1)
    use = {"home": 0, "office": 1, "shop": 2}.get(choice, 0)
    lit = t.n("ShaderNodeSeparateXYZ", Vector=t.n("ShaderNodeAttribute", _attribute_type="VIEW_LAYER", _attribute_name="fr_house_lit").outputs["Vector"]).outputs[use]
    glow = t.n("ShaderNodeEmission", Color=(1.0, .72, .42, 1), Strength=t.m("MULTIPLY", t.m("LESS_THAN", r, lit), .35)).outputs[0]
    both = t.n("ShaderNodeAddShader")
    t.put(both.inputs[0], glass)
    t.put(both.inputs[1], glow)
    t.out(t.mix_shader(on, t.n("ShaderNodeBsdfTransparent").outputs[0], both.outputs[0]))
    mat.diffuse_color = (.08, .09, .1, 1.0)
    for owner in (mat, getattr(mat, "cycles", None)):
        if owner is not None and hasattr(owner, "emission_sampling"):
            owner.emission_sampling = "NONE"
            break


# ----------------------------------------------------------------------------------------------------------------------
# meshes
# ----------------------------------------------------------------------------------------------------------------------

def _attribute(me, name, kind, domain, values) -> None:
    a = me.attributes.new(name, kind, domain)
    a.data.foreach_set("vector" if kind == "FLOAT_VECTOR" else "value", np.ascontiguousarray(values).ravel())


def mesh(name: str, pack, number: float = 0.0, age: str = "lived"):
    """A Pack as a mesh: corners that lie on each other are one, so round things shade round."""
    _, first, at = np.unique(np.round(pack.V, 5), axis=0, return_index=True, return_inverse=True)
    at = at.ravel()
    me = bpy.data.meshes.new(name)
    n, c = len(pack.N), len(pack.V)
    me.vertices.add(len(first))
    me.vertices.foreach_set("co", pack.V[first].astype(np.float32).ravel())
    me.loops.add(c)
    me.loops.foreach_set("vertex_index", at.astype(np.int32))
    me.polygons.add(n)
    me.polygons.foreach_set("loop_start", (np.concatenate([[0], np.cumsum(pack.N)[:-1]]) if n else np.zeros(0)).astype(np.int32))
    where: dict = {}
    to = []
    for f, ch in pack.looks:                                              # two looks may come out as one material
        m = material(f, ch, age)
        if m.name not in where:
            where[m.name] = len(where)
            me.materials.append(m)
        to.append(where[m.name])
    if n:
        me.polygons.foreach_set("material_index", np.asarray(to, np.int32)[pack.look])
    me.update(calc_edges=True)
    sharp = me.attributes.get("sharp_face") or me.attributes.new("sharp_face", "BOOLEAN", "FACE")
    sharp.data.foreach_set("value", ~pack.smooth)
    if pack.smooth.any():
        me.set_sharp_from_angle(angle=math.radians(42))
    uv = me.uv_layers.new(name="UVMap", do_init=False)
    uv.uv.foreach_set("vector", pack.UV.ravel())
    house = np.zeros((n, 3), np.float32)
    house[:, 0], house[:, 1], house[:, 2] = number, pack.top, pack.own
    _attribute(me, "fr_house", "FLOAT_VECTOR", "FACE", house)
    if pack.W is not None:
        _attribute(me, "fr_window", "FLOAT_VECTOR", "FACE", pack.W)
    if pack.P is not None:
        _attribute(me, "fr_pane", "FLOAT_VECTOR", "CORNER", np.concatenate([pack.P, np.zeros((c, 1), np.float32)], 1))
    if pack.D is not None:
        _attribute(me, "fr_drip", "FLOAT_VECTOR", "CORNER", pack.D)
    _attribute(me, SLOT, "INT", "FACE", pack.tag.astype(np.int32))
    return me


# ----------------------------------------------------------------------------------------------------------------------
# shared pieces
# ----------------------------------------------------------------------------------------------------------------------

def library():
    """The hidden collection every shared piece stands in once."""
    c = bpy.data.collections.get(LIBRARY)
    if c is None:
        c = bpy.data.collections.new(LIBRARY)
    return c


def _piece(put, age, known) -> int:
    """The number of a piece in the library; made when it is new. Their names count up, so a number stays what it is."""
    key = f"{hash_of(put.key)}|{hash_of(tuple(put.looks))}|{age}"
    k = known.get(key)
    if k is None:
        lib = library()
        k = known[key] = len(lib.objects)
        me = mesh(f"FR piece {k:06d}", put.pack.moved((0, 0, 0), looks=put.looks), (int(hash_of(put.key), 16) % 997) / 997, age)
        ob = bpy.data.objects.new(f"FR piece {k:06d}", me)
        ob["fr_piece"] = key
        lib.objects.link(ob)
    return k


def hash_of(key) -> str:
    import hashlib
    return hashlib.md5(repr(key).encode()).hexdigest()[:16]


def _known() -> dict:
    return {ob.get("fr_piece"): k for k, ob in enumerate(sorted(library().objects, key=lambda o: o.name))}


def group():
    """Geometry Nodes: at every point the piece with its number, turned and stretched."""
    g = bpy.data.node_groups.get(GROUP)
    if g is not None and g.library is None:
        return g
    g = bpy.data.node_groups.new(GROUP, "GeometryNodeTree")
    g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    n, k = g.nodes, g.links
    a, z = n.new("NodeGroupInput"), n.new("NodeGroupOutput")
    c = n.new("GeometryNodeCollectionInfo")
    c.inputs["Collection"].default_value = library()
    c.inputs["Separate Children"].default_value = True
    c.inputs["Reset Children"].default_value = True
    put = n.new("GeometryNodeInstanceOnPoints")
    put.inputs["Pick Instance"].default_value = True

    def read(name, kind):
        x = n.new("GeometryNodeInputNamedAttribute")
        x.data_type = kind
        x.inputs["Name"].default_value = name
        return x.outputs["Attribute"]
    rot = n.new("FunctionNodeEulerToRotation")
    k.new(read("rot", "FLOAT_VECTOR"), rot.inputs[0])
    k.new(a.outputs[0], put.inputs["Points"])
    k.new(c.outputs[0], put.inputs["Instance"])
    k.new(read("piece", "INT"), put.inputs["Instance Index"])
    k.new(rot.outputs[0], put.inputs["Rotation"])
    k.new(read("scale", "FLOAT_VECTOR"), put.inputs["Scale"])
    k.new(put.outputs[0], z.inputs[0])
    for i, x in enumerate(n):
        x.location = (i * 200, 0)
    return g


def _points(name, puts, age, known):
    me = bpy.data.meshes.new(name)
    n = len(puts)
    me.vertices.add(n)
    me.vertices.foreach_set("co", np.asarray([p.at for p in puts], np.float32).ravel())
    _attribute(me, "rot", "FLOAT_VECTOR", "POINT", np.asarray([(0, 0, math.atan2(p.d[1], p.d[0])) for p in puts], np.float32))
    _attribute(me, "scale", "FLOAT_VECTOR", "POINT", np.asarray([p.scale for p in puts], np.float32))
    _attribute(me, "piece", "INT", "POINT", np.asarray([_piece(p, age, known) for p in puts], np.int32))
    _attribute(me, SLOT, "INT", "POINT", np.asarray([p.tag for p in puts], np.int32))
    me.update()
    return me


# ----------------------------------------------------------------------------------------------------------------------
# buildings
# ----------------------------------------------------------------------------------------------------------------------

def add(b, level="full", name: str = "", collection=None, joined: bool = False, known: dict | None = None) -> list:
    """A building as objects, at its place in the world: [its mesh, its shared pieces]. ``level``: "block", "light", "full", "close"."""
    if D.LEVELS.get(level, level) == D.CLOSE:
        from .building_looks import add_close
        return add_close(b, name, collection)
    return _add(b, level, name, collection, joined, known)


def _add(b, level, name, collection, joined, known=None):
    d = D.draw(b, level)
    age = AGE.get(b.care, "lived")
    name = name or f"Building {b.name or b.kind}"
    collection = collection or bpy.context.scene.collection
    me = mesh(name, d.whole() if joined else d.mesh, d.number, age)
    ob = bpy.data.objects.new(name, me)
    ob.location = (b.at[0], b.at[1], b.level)
    ob.rotation_euler = (0, 0, math.radians(b.turn))
    ob["fr_slots"] = "\n".join(d.slots)
    collection.objects.link(ob)
    out = [ob]
    if d.puts and not joined:
        g = group()
        pts = bpy.data.objects.new(f"{name} pieces", _points(f"{name} pieces", d.puts, age, _known() if known is None else known))
        pts.parent = ob
        pts["fr_slots"] = ob["fr_slots"]
        collection.objects.link(pts)
        pts.modifiers.new("Pieces", "NODES").node_group = g
        out.append(pts)
    return out


def level_at(metres: float, close: float = 0.0, full: float = 16.0, light: float = 70.0) -> str:
    """The level for a building so far from the camera. ``close`` = from where on it is drawn for 1 m (0 = never, 6 is plenty)."""
    return "close" if metres < close else "full" if metres < full else "light" if metres < light else "block"


def street(buildings, level="light", name: str = "Building", collection=None, joined: bool = False) -> list:
    """Many buildings: [their objects], every shared piece made once. ``level`` = one for all, or a function of the building (``level_at``)."""
    known = {} if joined else _known()
    out = []
    for k, b in enumerate(buildings):
        out += add(b, level if isinstance(level, (str, int)) else level(b), f"{name} {k:03d}", collection, joined, known)
    return out


def place(ob, index: int) -> tuple:
    """(the place, what it is) of a face of the building's mesh, or of a point of its pieces: ("main/0/2/1", "glass")."""
    tag = ob.data.attributes[SLOT].data[index].value
    slots = str(ob["fr_slots"]).split("\n")
    return slots[tag // D.STEP], D.WHATS[tag % D.STEP]


__all__ = ("add", "street", "level_at", "place", "material", "mesh", "library", "group")
