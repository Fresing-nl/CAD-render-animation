"""PREP 0620 PROTOTYPE (branch prep/0620-workshop-tab only, never merged): the workshop in the scene.

The workshop's settings are ONE plain dict (``core/workshop.to_data``) kept as JSON text in the project
(``scene.fresing.maker.workshop``) – the saved choice. Everything else is made again from it: one object per part of
``core/workshop.parts`` in the collection "FR workshop", one material slot per (surface kind, material choice), real
lights at ``lamp_points``. A change rebuilds only the parts ``core/workshop.changes`` names (rebuild in place).

Big-model rules (0468 / 0498): nothing here walks ``scene.objects`` – the workshop's objects are found through its own
collection (a name map per call), the machine's roots through ``panel_cache.model_roots``.

Hooks for the tasks that follow (DESIGN.md §4):
- ``LOOKS``: 0621 puts a function ``(kind, choice) -> Material | None`` here (first that answers wins).
- ``LEAF_HOOKS``: 0622 claims an opening's leaf (``claims(ws, opening) -> bool``) and makes its moving door.
- ``AFTER``: 0623 (cranes on a runway) gets ``after(scene, ws, names)`` once a rebuild is done.
"""

from __future__ import annotations

import json
import time

import bpy
import numpy as np

from ..core import workshop as W

COLLECTION = "FR workshop"
LIGHTS = "FR workshop lamps"
TAG = "fr_ws_part"               # on each workshop object: its part name ("wall w1", "roof r1" …)
LAMP_TAG = "fr_ws_lamp"          # on each lamp light: its room id
PREFIX = "FR ws "                # object names: "FR ws wall w1"

LOOKS: list = []                 # 0621: [fn(kind, choice) -> Material | None]
LEAF_HOOKS: list = []            # 0622: [obj with .claims(ws, opening) -> bool and .make(scene, ws, oid, coll)]
AFTER: list = []                 # 0623: [fn(scene, ws, names)]

_CACHE = {"text": None, "ws": None}
TIMES: dict = {}                 # the last build's / rebuild's times (s) – tests and the PC check read them
SLOTS_CHANGED = [0]              # meshes whose material slots had to change (each costs a relations rebuild)


# ---------------------------------------------------------------------------------------------- the saved settings

def state(scene):
    return scene.fresing.maker


def has_workshop(scene) -> bool:
    return bool(state(scene).workshop)


def get(scene) -> W.Workshop | None:
    """The workshop of the project (read once per change of its text)."""
    text = state(scene).workshop
    if not text:
        return None
    if _CACHE["text"] is not text and _CACHE["text"] != text:
        _CACHE["ws"] = W.from_data(json.loads(text))
        _CACHE["text"] = text
    return _CACHE["ws"]


def put(scene, ws: W.Workshop) -> None:
    """Store the settings (one JSON text: the project's only saved workshop data)."""
    text = json.dumps(W.to_data(ws), separators=(",", ":"), sort_keys=True)
    st = state(scene)
    if st.workshop != text:
        st.workshop = text
    _CACHE.update(text=text, ws=ws)


def copy(scene) -> W.Workshop | None:
    """A copy to change (the cached one stays as stored until ``put``)."""
    ws = get(scene)
    return None if ws is None else W.from_data(W.to_data(ws))


# ---------------------------------------------------------------------------------------------- objects and meshes

def collection(scene, make: bool = True):
    st = state(scene)
    coll = st.collection
    if coll is not None:
        try:
            coll.name  # noqa: B018 – a removed collection raises
            return coll
        except ReferenceError:
            coll = None
    if not make:
        return None
    coll = bpy.data.collections.new(COLLECTION)
    scene.collection.children.link(coll)
    st.collection = coll
    return coll


def objects(scene) -> dict:
    """{part name: object} of the workshop – from its own collection, never the scene."""
    coll = collection(scene, make=False)
    if coll is None:
        return {}
    return {ob[TAG]: ob for ob in coll.objects if TAG in ob}


_MATS: dict = {}


def material(kind: str, choice: str):
    for fn in LOOKS:
        m = fn(kind, choice)
        if m is not None:
            return m
    name = f"FR ws {kind}" + (f" · {choice}" if choice else "")
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        r, g, b = W.KIND_COLOUR[kind]
        m.diffuse_color = (r, g, b, 1.0)
        m.use_nodes = True
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        if bsdf is not None:
            bsdf.inputs["Base Color"].default_value = (r, g, b, 1.0)
            if kind == "glass" or kind == "roof_light":
                bsdf.inputs["Alpha"].default_value = 0.3
            if kind == "lamp_glow":
                bsdf.inputs["Emission Color"].default_value = (1.0, 0.97, 0.9, 1.0)
                bsdf.inputs["Emission Strength"].default_value = 30.0
        m["fr_ws_kind"] = kind
    return m


def write_mesh(me, part: W.Part) -> None:
    """A part into a mesh with foreach_set (CLAUDE.md 8: fast enough while the mouse moves)."""
    a = part.arrays()
    n = len(a["co"])
    me.clear_geometry()
    me.vertices.add(n)
    me.vertices.foreach_set("co", a["co"].ravel())
    me.loops.add(n)
    me.loops.foreach_set("vertex_index", np.arange(n, dtype=np.int32))
    me.polygons.add(len(a["loop_total"]))
    me.polygons.foreach_set("loop_start", a["loop_start"])
    uv = me.uv_layers.new(name="metres")
    uv.data.foreach_set("uv", a["uv"].ravel())
    want = [material(kind, choice) for kind, choice in a["slots"]]
    have = list(me.materials)
    if set(want) - set(have):                    # a new material: Blender rebuilds relations (~1.5 s at 25k objects)
        SLOTS_CHANGED[0] += 1                    # so every mesh holds a slot for every kind's default from the start
        base = [material(k, "") for k in W.KIND_IDS]
        extra = [m for m in dict.fromkeys(have + want) if m not in base]
        me.materials.clear()
        for m in base + extra:
            me.materials.append(m)
        have = base + extra
    where = {m: i for i, m in enumerate(have)}   # the same materials in another order: renumber the faces only
    remap = np.asarray([where[m] for m in want], np.int32)
    me.polygons.foreach_set("material_index", remap[a["slot"]] if len(a["slot"]) else a["slot"])
    me.update(calc_edges=True)
    me.validate(clean_customdata=False)


def _new_object(coll, name: str, part: W.Part):
    me = bpy.data.meshes.new(PREFIX + name)
    write_mesh(me, part)
    ob = bpy.data.objects.new(PREFIX + name, me)
    ob[TAG] = name
    coll.objects.link(ob)
    return ob


def _claimed(ws: W.Workshop) -> set:
    """Leaf parts a later task (0622) makes itself."""
    out = set()
    for o in ws.openings:
        if any(h.claims(ws, o) for h in LEAF_HOOKS):
            out.add(f"opening {o.id} leaf")
    return out


def _put_parts(scene, ws: W.Workshop, built: dict, have: dict) -> tuple:
    coll = collection(scene)
    made = changed = 0
    for name, part in built.items():
        ob = have.get(name)
        if ob is None:
            _new_object(coll, name, part)
            made += 1
        else:
            write_mesh(ob.data, part)
            changed += 1
    return made, changed


def build(scene, problems: list | None = None) -> dict:
    """Every part made again from the stored settings (Make / Rebuild all / after a load from a preset)."""
    ws = get(scene)
    t0 = time.perf_counter()
    if ws is None:
        remove(scene)
        return {}
    detail = state(scene).detail.lower()
    probs = [] if problems is None else problems
    built = W.parts(ws, detail=detail, problems=probs)
    for name in _claimed(ws):
        built.pop(name, None)
    t1 = time.perf_counter()
    have = objects(scene)
    for name in set(have) - set(built):
        _drop(have.pop(name))
    made, changed = _put_parts(scene, ws, built, have)
    t2 = time.perf_counter()
    lamps(scene, ws)
    t3 = time.perf_counter()
    for fn in AFTER:
        fn(scene, ws, set(built))
    TIMES.update(build_geometry=t1 - t0, build_meshes=t2 - t1, build_lamps=t3 - t2, parts=len(built),
                 made=made, changed=changed)
    return built


def rebuild(scene, ws: W.Workshop, names: set, was_names: set | None = None) -> dict:
    """Store ``ws`` and remake only ``names`` (from ``core/workshop.changes``); parts new or gone by the change are
    made / dropped (``was_names`` = ``part_names`` before the change)."""
    t0 = time.perf_counter()
    put(scene, ws)
    detail = state(scene).detail.lower()
    now = set(W.part_names(ws, detail=detail)) - _claimed(ws)
    names = set(names) & now
    if was_names is not None:
        names |= now - set(was_names)
    probs: list = []
    built = W.parts(ws, detail=detail, only=names, problems=probs)
    t1 = time.perf_counter()
    have = objects(scene)
    for name in set(have) - now:
        _drop(have.pop(name))
    made, changed = _put_parts(scene, ws, built, have)
    t2 = time.perf_counter()
    if any(n.startswith(("lamps ", "roof ", "wall ")) for n in names) or was_names is not None:
        lamps(scene, ws)
    for fn in AFTER:
        fn(scene, ws, names)
    TIMES.update(rebuild_geometry=t1 - t0, rebuild_meshes=t2 - t1, rebuilt=len(built), problems=probs)
    return built


def _drop(ob) -> None:
    me = ob.data
    bpy.data.objects.remove(ob)
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)


def remove(scene) -> None:
    """Take the workshop's objects and lights away (its settings stay unless cleared)."""
    coll = collection(scene, make=False)
    if coll is None:
        return
    for ob in list(coll.objects):
        data = ob.data
        bpy.data.objects.remove(ob)
        if data is not None and data.users == 0:
            (bpy.data.meshes if isinstance(data, bpy.types.Mesh) else bpy.data.lights).remove(data)
    bpy.data.collections.remove(coll)
    state(scene).collection = None


# ------------------------------------------------------------------------------------------------------------- lamps

LAMP_POWER = {"highbay": 400.0, "line": 150.0}     # W per light (Cycles), a first guess for 0621 to set


def _lamp_tree():
    g = bpy.data.node_groups.get("FR ws lamps")
    if g is not None:
        return g
    g = bpy.data.node_groups.new("FR ws lamps", "GeometryNodeTree")
    g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    n = g.nodes
    gi, go = n.new("NodeGroupInput"), n.new("NodeGroupOutput")
    info = n.new("GeometryNodeCollectionInfo")    # lights come along only inside an instanced collection
    info.name = "light"
    inst = n.new("GeometryNodeInstanceOnPoints")
    g.links.new(gi.outputs[0], inst.inputs["Points"])
    g.links.new(info.outputs[0], inst.inputs["Instance"])
    g.links.new(inst.outputs[0], go.inputs[0])
    return g


def lamps(scene, ws: W.Workshop) -> int:
    """ONE object for all lamps: a mesh of points (one per lamp, from ``lamp_points``) whose Geometry Nodes put the
    light "FR ws lamp light" on every point. A change of their number is a change of geometry, never new objects
    (new / removed objects rebuild Blender's relations: ~1.5 s at 25,000 objects)."""
    coll = collection(scene)
    pts = []
    if state(scene).detail == "FULL":
        for info in W.layout(ws):
            if info.room.lamps != "none":
                pts += [(p[0], p[1], p[2] - 0.05) for p in W.lamp_points(ws, info.room.id)]
    ob = next((o for o in coll.objects if LAMP_TAG in o), None)
    if ob is None:
        lc = bpy.data.collections.get("FR ws lamp light")
        if lc is None:                                          # a collection of its own, not in the scene
            lc = bpy.data.collections.new("FR ws lamp light")
            data = bpy.data.lights.new("FR ws lamp", "POINT")
            data.energy = 400.0
            data.shadow_soft_size = 0.25
            lc.objects.link(bpy.data.objects.new("FR ws lamp light", data))
        light = lc
        me = bpy.data.meshes.new("FR ws lamps")
        ob = bpy.data.objects.new("FR ws lamps", me)
        ob[LAMP_TAG] = "all"
        coll.objects.link(ob)
        mod = ob.modifiers.new("FR lamps", "NODES")
        mod.node_group = _lamp_tree()
        mod.node_group.nodes["light"].inputs[0].default_value = light
    me = ob.data
    me.clear_geometry()
    if pts:
        me.vertices.add(len(pts))
        me.vertices.foreach_set("co", np.asarray(pts, np.float32).ravel())
    me.update()
    return len(pts)


# -------------------------------------------------------------------------------------------- changes the tab makes

def move_corner(scene, nid: str, x: float, y: float) -> dict:
    ws = copy(scene)
    was = W.topology(ws)
    was_names = set(W.part_names(ws, detail=state(scene).detail.lower()))
    ws.move_node(nid, x, y)
    names = W.changes(ws, node=nid, was=was, detail=state(scene).detail.lower())
    return rebuild(scene, ws, names, was_names)


def set_room(scene, rid: str, **settings) -> dict:
    ws = copy(scene)
    room = ws.room(rid)
    for k, v in settings.items():
        setattr(room, k, v)
    names = W.changes(ws, room=rid, detail=state(scene).detail.lower())
    was_names = set(W.part_names(get(scene), detail=state(scene).detail.lower()))
    return rebuild(scene, ws, names, was_names)


def add_opening(scene, wid: str, at: float, kind: str = "door", **settings):
    ws = copy(scene)
    was_names = set(W.part_names(ws, detail=state(scene).detail.lower()))
    o = ws.add_opening(wid, at, kind, **settings)
    names = W.changes(ws, opening=o.id, detail=state(scene).detail.lower())
    rebuild(scene, ws, names, was_names)
    return o.id


def new_from(scene, ws: W.Workshop) -> dict:
    """A whole new workshop (Simple page, walls from a layer, a preset): stored, then built whole."""
    put(scene, ws)
    return build(scene)


# ------------------------------------------------------------------------------------------------ Place the machine

def machine_roots(scene) -> list:
    from . import panel_cache
    return list(panel_cache.model_roots(scene))


def place_machine(scene, x: float, y: float, turn_deg: float | None = None) -> int:
    """Moves the model's root(s) only (0468: its parts are never touched); several roots move together, keeping
    their places to each other. Returns how many roots moved."""
    from mathutils import Matrix, Vector
    roots = machine_roots(scene)
    if not roots:
        return 0
    c = Vector((0.0, 0.0, 0.0))
    for r in roots:
        c += r.matrix_world.translation
    c /= len(roots)
    turn = Matrix.Identity(4)
    if turn_deg is not None:
        import math
        turn = Matrix.Rotation(math.radians(turn_deg), 4, "Z")
    to = Matrix.Translation(Vector((x, y, c.z))) @ turn @ Matrix.Translation(-c)
    for r in roots:
        r.matrix_world = to @ r.matrix_world
    return len(roots)
