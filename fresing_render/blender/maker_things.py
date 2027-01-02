"""The loose things of a real place in the scene (task 1031b): lamps, signs, cars, bollards, single trees and hedges
(``core/place_things.py``). One ordinary object per thing ("FR thing <id>", tag ``TAG`` = its id) in the collection "FR things"
inside the terrain's: it goes with the ground, can be picked, moved and deleted by hand, and ``place_changes`` counts such a
change before the place is made again. Things of the same shape share one mesh.

A plant's mesh carries ``maker_scatter.SHAPE_KEY``: it is emptied by a save and filled again like every other plant shape. The
rest is small and is saved as it is – no hook, nothing to refresh. Off by default; made only by Make."""

from __future__ import annotations

import math

import bpy
import numpy as np
from bpy.props import BoolProperty, EnumProperty
from mathutils import Matrix, Vector

from ..core import car_park_cars, car_park_shapes, place_catalogue, place_things
from ..core import road_look as RL
from . import garden_looks, garden_things
from .idprops import store_array
from . import maker_car_park as CP
from . import maker_roads as MR
from . import maker_scatter as MS
from . import maker_terrain as MT

COLL = "FR things"
COLL_TAG = "fr_things"
TAG = "fr_thing"
LOD = "LIGHT"                    # a tree stands there once in the view and in the picture: ~23,000 faces, shared by all of its shape
PAINT = "fr_cp_paint"            # the car paint's material reads the colour from the object

MAKER_PROPS = {
    "place_street": EnumProperty(
        name="Street things", default="OFF",
        items=[("OFF", "Off", "No lamps, signs, cars or trees along the streets"),
               ("FEW", "Few", "Lamps and signs as the streets need them, few parked cars, trees and bollards"),
               ("USUAL", "Usual", "Lamps and signs, and as many parked cars, trees and bollards as a street of its kind usually has"),
               ("MANY", "Many", "Lamps and signs, and many parked cars, trees and bollards")],
        description="Lamps, signs, parked cars, trees and bollards along the streets. A guess where the map does not say it. Each is an "
                    "object of its own you can move or delete. Counts at the next Make"),
    "place_land": BoolProperty(
        name="Land in detail", default=False,
        description="The land between the streets worked out: wheel tracks and ditches in the fields, fences and hedges round them, "
                    "orchards in rows, rides in the woods, paths and trees in the parks. A guess where the map does not say it. Counts at "
                    "the next Make"),
}


def collection(scene):
    tc = MT.collection(scene)
    return next((c for c in tc.children if c.get(COLL_TAG)), None) if tc is not None else None


def objects(scene) -> list:
    c = collection(scene)
    return [ob for ob in c.objects if ob.get(TAG) is not None] if c is not None else []


def for_web(scene) -> list:
    """Those a web page takes: not the trees (17 of them are all the faces the surroundings of a page may have)."""
    return [ob for ob in objects(scene) if ob.type == "MESH" and MS.SHAPE_KEY not in ob.data]


# ------------------------------------------------------------------------------------------------------------- shapes

def _solid(name: str, m) -> bpy.types.Mesh:
    me = bpy.data.meshes.new(name)
    a = m.arrays()
    CP._fill(me, a, [CP._material(k) if k not in ("surface", "deck") else None for k in car_park_shapes.KINDS])
    return me


def _sign(kind: str):
    th = RL.Things()
    high = place_things.SIGNS[kind]
    th.pole((0.0, 0.0), -0.1, high + 0.35, 0.038, RL.STEEL)
    th.plate((0.04, 0.0), high, (1.0, 0.0), RL._signs(kind, 1.0))
    V, F, C, _foot = th.arrays()
    me = bpy.data.meshes.new(f"FR thing sign {kind}")
    me.from_pydata(V.tolist(), [], F.tolist())
    a = me.attributes.new(MR.COLOUR, "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", np.column_stack([C, np.ones(len(C))]).astype(np.float32).ravel())
    me.materials.append(next(m for m in MR.look_materials() if m.name.startswith("FR road signs")))
    return me


def _mesh(shape: tuple):
    kind = shape[0]
    if kind == "street":
        return garden_things.mesh(place_catalogue.street(*shape[1:]), name=f"FR thing {shape[1]}")
    if kind == "plant":
        plant, v = shape[1:]
        me = MS.mesh_from(f"FR thing {plant} {v}", MS._buf(plant, v, LOD))
        me[MS.SHAPE_KEY] = f"{plant}:{LOD}:{v}"
        return me
    if kind == "sign":
        return _sign(shape[1])
    if kind == "paint":
        me = bpy.data.meshes.new("FR thing line")
        me.from_pydata([list(v) for v in shape[2]], [], [list(f) for f in shape[3]])
        me.materials.append(MR.white_material())
        return me
    if kind == "car":
        return _solid(f"FR thing {shape[1]}", car_park_cars.shape(shape[1], True))
    m = car_park_shapes.Mesh()
    if kind == "lamp":
        car_park_shapes._lamp(m, 0.0, 0.0, 0.0, shape[1], (0.0,))
        return _solid(f"FR thing lamp {shape[1]:g}", m)
    m.tube((0, 0, -0.1), (0, 0, shape[1]), 0.06, 0.06, "steel", 12)
    m.tube((0, 0, shape[1] - 0.22), (0, 0, shape[1] - 0.12), 0.063, 0.063, "white", 12)
    return _solid(f"FR thing bollard {shape[1]:g}", m)


def _high(shape: tuple) -> float:
    """How tall a plant's shape is as it was grown (from its numbers: its mesh may be empty)."""
    V = MS._buf(shape[1], shape[2], LOD).arrays()[0]
    return float(V[:, 2].max())


def matrix(th, high: float = 0.0) -> Matrix:
    up = Vector(th.lean)
    m = Matrix.Translation(th.at) @ Vector((0, 0, 1)).rotation_difference(up).to_matrix().to_4x4() @ Matrix.Rotation(th.turn, 4, "Z")
    return m @ Matrix.Scale(th.high / high, 4) if th.high and high else m


# ------------------------------------------------------------------------------------------------------------ putting

def put_steps(scene, things: list, coll=None):
    """The things made in ``scene`` (the one a place is built in): a mesh or up to 50 objects a step."""
    tc = MT.collection(scene)
    if not things or tc is None:
        return
    if coll is None:
        coll = bpy.data.collections.new(COLL)
        coll[COLL_TAG] = 1
        tc.children.link(coll)
    meshes: dict = {}
    for i, th in enumerate(things):
        if th.shape not in meshes:
            meshes[th.shape] = _mesh(th.shape), _high(th.shape) if th.shape[0] == "plant" else 0.0
            if th.shape[0] != "paint":
                yield
        me, high = meshes[th.shape]
        ob = bpy.data.objects.new(f"FR thing {th.id}", me)
        ob[TAG] = th.id
        ob.matrix_world = matrix(th, high)
        if th.shape[0] == "street":
            colour, wear = garden_things._numbers(place_catalogue.street(*th.shape[1:]))
            store_array(ob, garden_looks.COLOUR, colour)
            store_array(ob, garden_looks.WEAR, wear)
        if th.colour is not None:
            ob[PAINT] = [*CP._lin(th.colour)][:4]
        coll.objects.link(ob)
        if i % 50 == 49:
            yield
