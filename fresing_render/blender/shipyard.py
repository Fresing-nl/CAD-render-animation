"""The yard in the scene (task 0900a): ``core/shipyard``'s model as objects, and its materials. For 0900b, the pictures and the tests; no button of its own.

    y = Yard(scene, model)                # an empty with one object per part; pieces share their meshes
    y.pose({"platform": -8.0})            # everything stands there: parts, ropes, water; y.boat = an empty for the hull

A material knows the water's height round its part (``fr_yard_water``) and up to where things grew (``fr_yard_grown``), both world heights: under water it goes
dark and murky, above it there is a wet band. Nothing is painted twice when the water moves."""
from __future__ import annotations

import bpy
import numpy as np
from mathutils import Matrix

from ..core.shipyard import looks
from . import build
from .lamps import _N

VERSION = 4                         # of the materials: raise it when they change
WATER, GROWN, TAG = "fr_yard_water", "fr_yard_grown", "fr_yard"
PAINTED = ("blue", "yellow", "red", "green", "grey", "white", "dock_wall", "dock_side", "orange")
MURK = (.010, .034, .036)


def _mix(b, f, x, y):
    nd = b.new("ShaderNodeMix", data_type="RGBA")
    for s, v in ((0, f), (6, x), (7, y)):
        b.put(nd.inputs[s], v)
    return nd.outputs[2]


def _noise(b, vec, scale, detail=4.0, rough=.6):
    nd = b.new("ShaderNodeTexNoise")
    for k, v in (("Vector", vec), ("Scale", scale), ("Detail", detail), ("Roughness", rough)):
        b.put(nd.inputs[k], v)
    return nd.outputs[0]


def material(key: str):
    """The material of a key of ``looks.PLAIN``."""
    name = "FR yard " + key
    m = bpy.data.materials.get(name)
    if m is not None and m.get("fr_v") == VERSION:
        return m
    m = m or bpy.data.materials.new(name)
    m["fr_v"] = VERSION
    col, rough, metal, takes, pattern = looks.PLAIN[key]
    m.diffuse_color = (*col, 1.0)
    nt = m.node_tree
    nt.nodes.clear()
    b = _N(nt)
    out = b.new("ShaderNodeOutputMaterial")
    p = b.new("ShaderNodeBsdfPrincipled")
    b.put(out.inputs[0], p.outputs[0])
    if pattern == "water":
        return _water(b, m, out, p)
    geo = b.new("ShaderNodeNewGeometry")
    world, z = geo.outputs["Position"], None
    z = b.split(world)[2]
    grain = b.attr("GEOMETRY", "fr_grain", "Vector")
    info = b.new("ShaderNodeObjectInfo")
    dice = info.outputs["Random"]
    own = b.v("ADD", grain, b.v("SCALE", (17.0, 9.0, 23.0), scale=dice))
    flat = b.m("ABSOLUTE", b.split(geo.outputs["Normal"])[2])
    big, fine = _noise(b, own, .55, 5.0), _noise(b, own, 9.0, 5.0, .7)
    c = _mix(b, b.m("MULTIPLY", b.step(big, .3, .75), .45), col, tuple(v * .72 for v in col))
    r, bump = rough, None
    if pattern == "slabs":                                                                  # cast fields, 6 m, with a joint; stains
        x, y, _z = b.split(world)
        far = [b.m("ABSOLUTE", b.m("SUBTRACT", b.m("FRACT", b.m("DIVIDE", q, 6.0)), .5)) for q in (x, y)]
        joint = b.m("MULTIPLY", b.m("GREATER_THAN", b.m("MAXIMUM", *far), .4985), flat)
        cell = b.new("ShaderNodeTexWhiteNoise", noise_dimensions="2D")                      # no two fields were cast on the same day
        b.put(cell.inputs["Vector"], b.v("FLOOR", b.v("ADD", b.v("DIVIDE", world, (6.0, 6.0, 6.0)), (.5, .5, .5))))
        c = _mix(b, b.m("MULTIPLY", cell.outputs["Value"], .38), c, (.13, .125, .115))
        c = _mix(b, b.m("MULTIPLY", b.step(_noise(b, world, .035, 5.0, .6), .42, .62), .5), c, (.12, .113, .10))    # whole parts of the yard are dirtier
        c = _mix(b, b.m("MULTIPLY", b.step(_noise(b, world, .23, 6.0, .65), .42, .66), .5), c, (.20, .19, .175))
        c = _mix(b, b.m("MULTIPLY", b.step(_noise(b, world, 1.7, 6.0, .75), .56, .72), .35), c, (.11, .105, .10))
        c = _mix(b, b.m("MULTIPLY", b.step(_noise(b, world, .9, 7.0, .6), .60, .70), .45), c, (.52, .50, .46))      # worn pale where people drive
        c = _mix(b, b.m("MULTIPLY", b.step(_noise(b, world, 60.0, 2.0, .6), .58, .72), .30), c, (.13, .125, .12))    # its stones
        c = _mix(b, b.m("MULTIPLY", b.step(_noise(b, world, .37, 4.0, .55), .63, .68), .55), c, (.085, .070, .055))  # oil and old rust
        way = b.v("ADD", world, b.v("SCALE", _vec_noise(b, world, .8), scale=1.1))
        crack = _cracks(b, way, .11)
        crack = b.m("MULTIPLY", b.m("MULTIPLY", crack, b.step(_noise(b, world, .12, 3.0, .5), .46, .56)), flat)
        near = b.m("MULTIPLY", b.m("GREATER_THAN", b.m("MAXIMUM", *far), .487), flat)                              # damp and moss along the joints
        c = _mix(b, b.m("MULTIPLY", b.m("MULTIPLY", near, b.step(_noise(b, world, .8, 5.0, .7), .45, .60)), .7), c, (.10, .105, .06))
        joint = b.m("MAXIMUM", joint, crack)
        c = _mix(b, joint, c, (.05, .048, .045))
        bump = b.m("ADD", b.m("ADD", b.m("MULTIPLY", fine, .35), b.m("MULTIPLY", _noise(b, world, 45.0, 3.0, .7), .5)), b.m("MULTIPLY", joint, -2.0))
    elif pattern == "planks":
        g = _noise(b, b.v("MULTIPLY", own, (1.3, 26.0, 26.0)), 1.0, 7.0, .65)
        c = _mix(b, b.step(g, .35, .68), c, tuple(v * .52 for v in col))
        c = _mix(b, b.m("MULTIPLY", dice, .35), c, (.27, .255, .235))
        bump = b.m("MULTIPLY", g, .8)
    elif pattern == "sand":
        c = _mix(b, b.step(_noise(b, world, .5, 8.0, .7), .35, .7), c, tuple(v * .72 for v in col))
        bump = b.m("ADD", b.m("MULTIPLY", _noise(b, world, 2.4, 9.0, .72), 3.0), fine)
    elif pattern == "strands":
        bump = None
    if takes:                                                                               # rust and dirt: patches, and runs downwards on what stands
        runs = _noise(b, b.v("MULTIPLY", own, (5.5, 5.5, .35)), 1.0, 6.0, .7)
        patch = b.step(b.m("ADD", b.m("MULTIPLY", big, .55), b.m("MULTIPLY", fine, .45)), .60 - .05 * takes, .70 - .05 * takes)
        streak = b.m("MULTIPLY", b.step(runs, .56, .74), b.m("SUBTRACT", 1.0, flat))
        f = b.m("MULTIPLY", b.m("MAXIMUM", patch, b.m("MULTIPLY", streak, .75)), min(1.0, .42 * takes + .1), clamp=True)
        stone = pattern == "slabs" or key == "precast"
        dirt = (.12, .11, .095) if stone or key in ("cladding", "roof", "timber", "old_timber", "softwood", "asphalt", "rubber", "sling_pad", "airbag") else (.17, .065, .026)
        c = _mix(b, f, c, dirt)
        r = b.m("ADD", b.m("MULTIPLY", f, .85 - rough), rough)
        metal = b.m("MULTIPLY", b.m("SUBTRACT", 1.0, f), metal) if metal else 0
        if pattern == "plates":                                                             # welded plates: seams every 2.4 m
            x, y, zz = b.split(own)
            seam = b.m("GREATER_THAN", b.m("ABSOLUTE", b.m("SUBTRACT", b.m("FRACT", b.m("DIVIDE", x, 2.4)), .5)), .4965)
            bump = b.m("ADD", b.m("MULTIPLY", big, .7), b.m("MULTIPLY", seam, .8))
    if key in PAINTED:                                                                      # paint knocked off along the edges, down to primer and rust
        bv = b.new("ShaderNodeBevel", samples=3)
        b.put(bv.inputs["Radius"], .010)
        off = b.m("SUBTRACT", 1.0, b.v("DOT_PRODUCT", bv.outputs[0], geo.outputs["Normal"]))
        e = b.m("MULTIPLY", b.step(off, .015, .09), b.step(_noise(b, own, 7.0, 5.0, .7), .40, .56), clamp=True)
        c = _mix(b, e, c, (.15, .070, .038))
        r = _num(b, e, r, .8)
    if takes and key not in ("glass", "lamp"):                                              # dirt sits in the corners
        ao = b.new("ShaderNodeAmbientOcclusion", samples=3)
        b.put(ao.inputs["Distance"], .35)
        dirty = b.m("MULTIPLY", b.step(b.m("SUBTRACT", 1.0, ao.outputs["AO"]), .30, .85), b.m("ADD", b.m("MULTIPLY", fine, .8), .25), clamp=True)
        c = _mix(b, b.m("MULTIPLY", dirty, .7), c, (.055, .046, .036))
    # the water: growth below its line, a wet band, dark and murky underneath
    w, grown = b.attr("OBJECT", WATER), b.attr("OBJECT", GROWN)
    rag = b.m("MULTIPLY", b.m("SUBTRACT", _noise(b, world, 1.3, 6.0, .7), .5), .9)
    line = _noise(b, b.v("MULTIPLY", world, (1.0, 1.0, .25)), .55, 5.0, .65)                 # its edge wanders by a hand or two and frays
    over = b.m("SUBTRACT", z, grown)
    edge = b.m("ADD", b.m("ADD", over, b.m("MULTIPLY", rag, .55)), b.m("MULTIPLY", b.m("SUBTRACT", line, .5), 1.1))
    g = b.m("SUBTRACT", 1.0, b.step(edge, -.10, .10))
    g = b.m("MULTIPLY", g, b.m("SUBTRACT", 1.0, b.m("MULTIPLY", b.step(_noise(b, world, 5.5, 5.0, .7), .54, .62), b.step(over, -.45, .10))), clamp=True)    # thin and patchy at its top
    high = b.m("ADD", over, b.m("MULTIPLY", b.m("SUBTRACT", _noise(b, b.v("MULTIPLY", world, (1.0, 1.0, .3)), 1.1, 6.0, .7), .5), 1.5))
    dries = b.m("MULTIPLY", b.m("SUBTRACT", 1.0, b.step(high, .55, .95)), b.m("SUBTRACT", 1.0, flat))    # above it the wall dries in dark patches
    dries = b.m("MULTIPLY", dries, b.m("ADD", b.m("MULTIPLY", b.step(_noise(b, world, 2.2, 5.0, .65), .40, .60), .6), .35))
    c = _mix(b, b.m("MULTIPLY", dries, .55), c, (.060, .056, .044) if key in ("concrete", "precast") else (.085, .050, .028))
    r = _num(b, b.m("MULTIPLY", dries, .5), r, .45)
    slime = _mix(b, b.step(b.m("SUBTRACT", grown, z), .15, 1.5), (.050, .072, .022), (.046, .043, .026))
    slime = _mix(b, b.step(_noise(b, world, 38.0, 3.0, .6), .58, .66), slime, (.24, .23, .20))
    if key not in ("gel_white", "gel_navy", "antifoul", "antifoul_blue", "teak", "glass"):
        c = _mix(b, b.m("MULTIPLY", g, .30 if key in ("oak", "softwood", "timber", "old_timber") else .55 if key == "precast" else .88), c, slime)      # blocks are scrubbed and changed
        r = _num(b, g, r, .8)
        metal = b.m("MULTIPLY", b.m("SUBTRACT", 1.0, g), metal) if not isinstance(metal, (int, float)) or metal else 0
    wet = b.m("SUBTRACT", 1.0, b.step(b.m("ADD", b.m("SUBTRACT", z, w), b.m("MULTIPLY", rag, .3)), .05, .32))
    c = _mix(b, b.m("MULTIPLY", wet, .45), c, (0, 0, 0))
    r = _num(b, wet, r, .22)
    deep = b.m("SUBTRACT", 1.0, b.m("POWER", 2.718, b.m("MULTIPLY", b.m("MAXIMUM", b.m("SUBTRACT", w, z), 0.0), -.85)))
    c = _mix(b, deep, c, MURK)
    r = _num(b, deep, r, 1.0)
    b.put(p.inputs["Base Color"], c)
    b.put(p.inputs["Roughness"], r)
    b.put(p.inputs["Metallic"], metal)
    if key == "glass":
        b.put(p.inputs["Coat Weight"], 1.0)
    if key == "lamp":
        b.put(p.inputs["Emission Color"], (1, .93, .8))
        b.put(p.inputs["Emission Strength"], .6)
    if bump is not None:
        nd = b.new("ShaderNodeBump")
        b.put(nd.inputs["Strength"], .30)
        b.put(nd.inputs["Distance"], .012)
        b.put(nd.inputs["Height"], bump)
        b.put(p.inputs["Normal"], nd.outputs[0])
    return m


def _vec_noise(b, vec, scale):
    nd = b.new("ShaderNodeTexNoise")
    b.put(nd.inputs["Vector"], vec)
    b.put(nd.inputs["Scale"], scale)
    return nd.outputs[1]


def _cracks(b, vec, scale):
    nd = b.new("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE")
    b.put(nd.inputs["Vector"], vec)
    b.put(nd.inputs["Scale"], scale)
    return b.m("LESS_THAN", nd.outputs[0], .0011)


def _num(b, f, x, y):
    nd = b.new("ShaderNodeMix", data_type="FLOAT")
    for s, v in ((0, f), (2, x), (3, y)):
        b.put(nd.inputs[s], v)
    return nd.outputs[0]


def _water(b, m, out, p):
    """A sheet one looks through: its own colour comes from what lies under it (``MURK``)."""
    world = b.new("ShaderNodeNewGeometry").outputs["Position"]
    h = b.m("ADD", _noise(b, b.v("MULTIPLY", world, (.55, .9, 1.0)), 1.0, 3.0, .5), b.m("MULTIPLY", _noise(b, world, 4.2, 3.0, .55), .16))
    nd = b.new("ShaderNodeBump")
    b.put(nd.inputs["Strength"], .5)
    b.put(nd.inputs["Distance"], .16)
    b.put(nd.inputs["Height"], h)
    fr = b.new("ShaderNodeFresnel")
    b.put(fr.inputs[0], 1.33)
    b.put(fr.inputs["Normal"], nd.outputs[0])
    gl = b.new("ShaderNodeBsdfAnisotropic")
    b.put(gl.inputs["Roughness"], .06)
    b.put(gl.inputs["Normal"], nd.outputs[0])
    tr = b.new("ShaderNodeBsdfTransparent")
    b.put(tr.inputs[0], (.80, .90, .88))
    mx = b.new("ShaderNodeMixShader")
    b.put(mx.inputs[0], fr.outputs[0])
    b.put(mx.inputs[1], tr.outputs[0])
    b.put(mx.inputs[2], gl.outputs[0])
    b.put(out.inputs[0], mx.outputs[0])
    b.nt.nodes.remove(p)
    return m


def mesh(name: str, parts: list):
    """Parts as one mesh: a slot per material, their own normals, and ``fr_grain`` = the place with each part's longest way as x."""
    keys = list(dict.fromkeys(p.mat for p in parts))
    n = np.cumsum([0] + [len(p.V) for p in parts])
    V, N = np.concatenate([p.V for p in parts]), np.concatenate([p.N for p in parts])
    T = np.concatenate([p.T + k for p, k in zip(parts, n)])
    me = build._new_mesh(name, V, N, T)
    me.materials.clear()
    for k in keys:
        me.materials.append(material(k))
    me.polygons.foreach_set("material_index", np.repeat([keys.index(p.mat) for p in parts], [len(p.T) for p in parts]).astype(np.int32))
    G = []
    for p in parts:
        size = np.ptp(p.V, 0)
        a = int(np.argmax(size)) if looks.PLAIN[p.mat][4] == "planks" else 0
        G.append(p.V[:, [a, (a + 1) % 3, (a + 2) % 3]])
    me.attributes.new("fr_grain", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.concatenate(G).astype(np.float32).reshape(-1))
    return me


def _unit_rope(mat):
    name = "FR yard rope " + mat
    me = bpy.data.meshes.get(name)
    if me is None or not me.vertices:
        from ..core.vehicles.kit import tube
        me = mesh(name, [tube("ROPE", mat, [(0, 0, 0), (0, 0, .5), (0, 0, 1)], 1.0, 8)])
        me.name = name
    return me


def sheet(name, outlines, z=0.0, mat="water"):
    """A flat face with holes."""
    from ..core.vehicles.kit import TOP, plate
    q = plate(name, mat, outlines[0], TOP, z - .001, z, 0.0, holes=outlines[1:])
    keep = q.N[q.T][:, :, 2].mean(1) > .5
    q.T = q.T[keep]
    return mesh(name, [q])


def _person(pose, outfit, look, height):
    """Somebody of the app's people, standing still; one mesh for all who look the same."""
    from . import props_scale
    name = f"FR yard person {pose} {outfit} {look} {height}"
    me = bpy.data.meshes.get(name)
    return me or props_scale.make_mesh("PERSON", name, {"height": height, "pose": pose, "outfit": outfit, "helmet": True, "gloves": pose in ("KNEELING", "PANEL"), "look": look})


class Yard:
    def __init__(self, scene, model, at=(0, 0, 0), sea=True):
        self.model, self.objects, self.nodes = model, [], {}
        self.col = bpy.data.collections.new("FR yard")
        scene.collection.children.link(self.col)
        self.root = self._object("FR yard " + model.spec.get("kind", ""), None)
        self.root.location = at
        self.z = float(at[2])
        meshes = {k: mesh("FR yard " + k, ps) for k, ps in model.pieces.items()}
        for node in dict.fromkeys(["", *(p[1] for p in model.places), *(m.node for m in model.motions)]):
            self.nodes[node] = self._object("FR yard " + (node or "still"), None, self.root)
        self.placed = []
        for key, node, M in model.places:
            ob = self._object(key, meshes[key], self.nodes[node])
            ob.matrix_basis = Matrix(M.tolist())
            ob[TAG] = node
            self.placed.append(ob)
        self.ropes = [self._object("FR yard rope", _unit_rope(r.mat), self.root) for r in model.ropes]
        self.water = self._object("FR yard water", sheet("FR yard water", model.sea), self.root) if sea and model.sea else None
        self.basin = self._object("FR yard dock water", sheet("FR yard dock water", [model.sea[1]]), self.root) if model.rest.water else None
        self.boat = self._object("FR yard boat", None, self.root)
        self.others = []
        for i, (pose, node, M, outfit, look) in enumerate(model.people):
            ob = self._object("FR yard person", _person(pose, outfit, look, (1.75, 1.82, 1.70, 1.78)[i % 4]), self.nodes[node])
            ob.matrix_basis = Matrix(M.tolist())
            self.others.append(ob)
        for choices, node, M in model.rides:
            self._ride(scene, dict(choices), self.nodes[node], M)
        self.pose({})

    def _object(self, name, data, parent=None):
        ob = bpy.data.objects.new(name, data)
        self.col.objects.link(ob)
        ob.parent = parent
        self.objects.append(ob)
        return ob

    def _ride(self, scene, choices, node, M):
        from ..core import vehicles
        from . import vehicles as V
        had = set(scene.objects)
        root = V.add(scene, vehicles.new(choices.pop("kind"), **choices), lights=False)
        root.parent, root.matrix_parent_inverse = node, Matrix()
        root.matrix_basis = Matrix(M.tolist())
        for ob in [o for o in scene.objects if o not in had]:
            for c in list(ob.users_collection):
                c.objects.unlink(ob)
            self.col.objects.link(ob)
            self.objects.append(ob)
            self.others.append(ob)

    def carry(self, *objs):
        """These objects are the boat."""
        for ob in objs:
            ob.parent = self.boat
        self.pose(self.at)

    def pose(self, values: dict):
        m, self.at = self.model, dict(values)
        P = m.pose(values)
        for n, ob in self.nodes.items():
            ob.matrix_basis = Matrix(P.get(n, np.eye(4)).tolist())
        for ob, r, (a, b) in zip(self.ropes, m.ropes, m.rope_ends(values)):
            d = b - a
            L = float(np.linalg.norm(d))
            R = Matrix([v.tolist() for v in _frame(d / max(L, 1e-9)).T]).to_4x4()
            ob.matrix_basis = Matrix.Translation(a.tolist()) @ R @ Matrix.Diagonal((r.r, r.r, max(L, 1e-4), 1))
        level = m.level(values)
        M, _floats = m.boat_at(values)
        self.boat.matrix_basis = Matrix(M.tolist())
        if self.water:
            self.water.location.z = m.water
        if self.basin:
            self.basin.location.z = level
            self.basin.hide_render = self.basin.hide_viewport = level <= m.controls[m.rest.water].lo + .02
        for ob in self.objects:
            node = ob.get(TAG, "")
            inside = m.rest.water and node in m.inside
            ob[WATER] = self.z + (level if inside else m.water)
            g = m.grown.get(node, m.water + .12 if node in ("", "body", "ground") else None)
            ob[GROWN] = -1e4 if g is None else self.z + g + float((P.get(node, np.eye(4)) @ [0, 0, 0, 1])[2])
        gone, off = m.cleared(values)
        for ob, hide in (*((self.others[i], i in gone) for i in range(len(m.people))), *((ob, i in off) for i, ob in enumerate(self.placed))):
            ob.hide_render = ob.hide_viewport = hide
        for ob in self.others:                                                      # nobody and no vehicle grows weed
            ob[GROWN] = -1e4
        for ob in self.boat.children_recursive:
            ob[WATER], ob[GROWN] = self.z + level, -1e4

    def remove(self):
        for ob in self.objects:
            bpy.data.objects.remove(ob)
        bpy.data.collections.remove(self.col)


def _frame(k):
    u = np.cross((0, 0, 1) if abs(k[2]) < .9 else (1, 0, 0), k)
    u /= np.linalg.norm(u)
    return np.stack([u, np.cross(k, u), k])


__all__ = ["Yard", "material", "mesh", "sheet"]
