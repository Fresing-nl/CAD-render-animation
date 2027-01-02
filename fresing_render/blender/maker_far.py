"""Buildings nobody stands in are ONE object each (task 0820c).

200 halls were 4,400 parts and 3,300 door objects: turning the view, saving and every change paid for all of them. On a site
of ``core/workshop_far.MANY`` buildings or more a building without a machine or a crane in it is one object, "FR ws building
<room>": the same faces with the same looks (``Piece`` by ``Piece`` from ``core/workshop.parts``), its doors drawn as they
stand (``core/workshop_doors.still``) instead of hung on joints. Nothing in the picture shows which of the two it is: what a
look reads from its object – Object Info's Random, the Generated and the Object coordinates – is written on the points
(``RND``, ``GEN``, ``OBJ``) and read there first (``maker_looks.T``).

- A building goes apart (``apart``) when a machine or a crane comes in, or its doors are to open (*Open the doors*); it stays
  apart then until *Rebuild all*. One the user put a material of his own on, or whose doors a film moves, stays apart too.
- Below ``MANY`` buildings, in the background hall and in a project made before nothing here happens.
"""

from __future__ import annotations

import json

import bpy
import numpy as np

from ..core import workshop as W
from ..core import workshop_doors as D
from ..core import workshop_far as F
from ..core import workshop_looks as WL
from . import idprops
from . import maker_workshop as MW

NAME = "building "                  # a joined building's part name: "building <its first room's id>"
ROOMS = "fr_ws_rooms"               # on its object: its rooms' ids (JSON)
DOORS = "fr_ws_door_box"            # on its object: the box of its doors (the surroundings and the model's size count doors)
PARTS = "fr_ws_faces"               # on its mesh: [[part name, its first face], …] (JSON)
RND, GEN, OBJ = "fr_ws_rnd", "fr_ws_gen", "fr_ws_obj"
READS_GEN = ("sandwich",)           # recipes that read the Generated coordinate


# ----------------------------------------------------------------------------------------------------------------------
# which buildings
# ----------------------------------------------------------------------------------------------------------------------

def name_of(piece: F.Piece) -> str:
    return NAME + min(r.id for r in piece.rooms)


def joined(scene) -> dict:
    """{room id: the joined building's part name} of what stands in the scene."""
    out = {}
    for name, ob in MW.objects(scene).items():
        if name.startswith(NAME):
            for rid in json.loads(ob.get(ROOMS, "[]")):
                out[rid] = name
    return out


def door_box(scene):
    """((x, y, z), (x, y, z)) of all doors that are only drawn, or None: what is made round "the whole model" (the
    surroundings' ground, the kept size) counts the doors that hang – their models are parts – and so these."""
    if MW.collection(scene, make=False) is None:
        return None
    boxes = [ob[DOORS] for ob in MW.collection(scene, make=False).objects if DOORS in ob and not ob.hide_render]
    if not boxes:
        return None
    b = np.array([list(x) for x in boxes], float)
    return b[:, :3].min(axis=0), b[:, 3:].max(axis=0)


def still(scene) -> set:
    """The ids of the openings of the joined buildings: their doors are drawn, not hung."""
    ws = MW.get(scene)
    if ws is None:
        return set()
    rooms = joined(scene)
    if not rooms:
        return set()
    site = MW.site(scene)
    return {o.id for p in site.pieces.values() if any(r.id in rooms for r in p.rooms) for o in p.openings}


def _held(scene, site: F.Site, only=None) -> set:
    """The pieces a machine stands in, or a crane."""
    from . import maker_site
    out = set()
    for e in site.ws.cranes or ():
        rid = e.get("room") if isinstance(e, dict) else None
        out.add(site.of.get(("rooms", rid)))
        if isinstance(e, dict) and not rid:                     # a jib or gantry crane on the floor: where it stands
            try:
                out |= site.near([(float(e["x"]), float(e["y"])) * 2], 0.0)
            except (KeyError, TypeError, ValueError):
                pass
    for _r, (x, y) in maker_site._machine_points(scene):
        out |= site.near([(x, y, x, y)], 0.0)
    return out


def _used_doors(scene) -> set:
    """The ids of the openings whose door a film, a lead motion or a coupling moves."""
    from . import animation, lead_motions, maker_doors
    if maker_doors.collection(scene, make=False) is None:
        return set()
    mine = {}
    for j in scene.fresing.joints:
        tag = j.motion.get(maker_doors.JOINT_TAG, "") if j.motion is not None else ""
        if tag:
            mine[j.name] = tag.split("/")[0]
    if not mine:
        return set()
    out = {mine[r.joint] for lm in scene.fresing.lead_motions for r in lm.rows if r.joint in mine}
    out |= {mine[j.follows] for j in scene.fresing.joints if j.name not in mine and getattr(j, "follows", "") in mine}
    for anim in scene.fresing.animations:
        text = _words_of(anim)
        out |= {oid for name, oid in mine.items() if name in text}
    if animation.has_keys(scene):
        out |= {mine[j.name] for j in scene.fresing.joints if j.name in mine and j.motion.animation_data is not None
                and j.motion.animation_data.action is not None}
    return out


def _words_of(group, depth: int = 3) -> set:
    """Every text a property group and its lists hold (a step names the joints it moves in one of them)."""
    out = set()
    for p in group.bl_rna.properties:
        if p.identifier in ("rna_type", "name"):
            continue
        try:
            v = getattr(group, p.identifier)
        except AttributeError:
            continue
        if p.type == "STRING" and v:
            out.add(v)
        elif p.type == "COLLECTION" and depth:
            for x in v:
                out |= _words_of(x, depth - 1) | ({x.name} if getattr(x, "name", "") else set())
    return out


def choose(scene, site: F.Site, whole: bool, before: F.Site | None = None, apart=()) -> set:
    """The pieces of ``site`` that are one object after this change. ``whole`` (a build): every building nobody stands in;
    else those that were (``joined``) and the new ones. ``apart``: room ids that go apart now."""
    from . import maker_site
    if not site.many or MW.detail(scene) not in W.DETAILS or maker_site._follows_the_machine(site.ws):
        return set()
    held = _held(scene, site)
    had = joined(scene)
    there = MW.objects(scene)
    out = {k for k, p in site.pieces.items() if p.rooms and k not in held and not any(r.id in apart for r in p.rooms)}
    out = {k for k in out if not any(o.more.get("fittings") for o in site.pieces[k].openings)}
    if whole:
        used = _used_doors(scene)
        mine = {}
        for name, ob in there.items():                         # the user's own material on a part of it: it stays apart
            if not name.startswith(NAME) and ob.type == "MESH" and (
                    ob.data.get(MW.HAND) or any(not MW.ours(m) for m in ob.data.materials)):
                mine[site.owner(name)] = name
        return {k for k in out if k not in mine and not any(o.id in used for o in site.pieces[k].openings)}
    old = {r.id for r in before.ws.rooms} if before is not None else set()
    return {k for k in out if any(r.id in had for r in site.pieces[k].rooms)
            or not any(r.id in old for r in site.pieces[k].rooms)}


# ----------------------------------------------------------------------------------------------------------------------
# the mesh
# ----------------------------------------------------------------------------------------------------------------------

def _string(name: str) -> int:
    h = 0
    for c in name.encode():
        h = (h * 37 + c) & 0xffffffff
    return h


def _rot(x: int, k: int) -> int:
    return ((x << k) | (x >> (32 - k))) & 0xffffffff


def random_of(name: str) -> float:
    """Object Info's Random of an object called ``name`` (Blender's hash of the name; a test compares it)."""
    M = 0xffffffff
    kx, ky = _string(name), 0
    a = b = c = (0xdeadbeef + (2 << 2) + 13) & M
    a, b = (a + kx) & M, (b + ky) & M
    c = ((c ^ b) - _rot(b, 14)) & M
    a = ((a ^ c) - _rot(c, 11)) & M
    b = ((b ^ a) - _rot(a, 25)) & M
    c = ((c ^ b) - _rot(b, 16)) & M
    a = ((a ^ c) - _rot(c, 4)) & M
    b = ((b ^ a) - _rot(a, 14)) & M
    c = ((c ^ b) - _rot(b, 24)) & M
    return float(np.float32(c) * np.float32(2.0 ** -32))          # as single precision gives it, to the last bit


def _stills(ws, site: F.Site, key) -> list:
    """[(object name, opening id, piece, its points in the world, its points as the hung door's object has them)]."""
    from . import maker_doors
    small = site.sub({key})
    topo = W._Topo(small)
    out = []
    for o in site.pieces[key].openings:
        if not D.opens(o):
            continue
        try:
            spec = W.opening_spec(small, o.id, topo, o)
            M = np.asarray(D.frame(spec), float)
            words = f"{D.words(o.kind)} {o.id}"
            for p, co in D.still(spec, D.door_of(o), o.open):
                own = np.asarray(p.part.V, float).reshape(-1, 3) if not p.travel else \
                    co - _at(spec, o, p)
                out.append((f"{words} {p.words.lower()}", o.id, p, co @ M[:3, :3].T + M[:3, 3], own))
        except Exception:  # noqa: BLE001 – an opening that cannot be built has no door (its problem says why)
            continue
    return out


def _at(spec, o, piece) -> np.ndarray:
    m = D.model(spec, D.door_of(o))
    return np.asarray(next((e.at for e in m.empties if e.key == piece.on), (0.0, 0.0, 0.0)), float)


def write(me, ws, site: F.Site, key, built: dict, ctx: WL.Context):
    """A building's parts (``built``: {part name: Part}, no hung leaves) and its doors into one mesh, looks and all.
    Returns the box of its doors (six numbers) or None."""
    from . import maker_looks as ML
    stood = len(me.polygons) > 0
    hand = MW.hand_materials(me) if stood else {}
    age = ws.weather if ws.weather in ML.AGE else "used"
    co, uv, total, slots, keys, rnd, gen, own, parts = [], [], [], [], [], [], [], [], []
    also: dict = {}                                       # a door piece's own values on its points (``Piece.attrs``)
    mats: list = []
    where: dict = {}
    key_at: dict = {}
    faces = 0
    doors = _stills(ws, site, key) if any(D.opens(o) for o in site.pieces[key].openings) else []
    rows = [(MW.PREFIX + n, n, p, None, None, None, {}) for n, p in built.items()] + \
           [(n, f"opening {oid} leaf", p.part, xyz, local, oid, p.attrs) for n, oid, p, xyz, local in doors]
    at = 0
    needs_gen = False
    for ob_name, name, part, xyz, local, oid, attrs in rows:
        a = part.arrays()
        if not len(a["loop_total"]):
            continue
        c = a["co"] if xyz is None else np.asarray(xyz, np.float32)
        if part.group == "floor":
            c = c + np.array((0.0, 0.0, MW.FLOOR_LIFT), np.float32)
        slot = np.empty(len(a["slots"]), np.int32)
        kk = np.empty(len(a["slots"]), np.int32)
        for i, (kind, choice) in enumerate(a["slots"]):
            m = hand.get((kind, choice)) or ML.of_face(ctx, name, kind, choice, age, door=oid is not None)
            if m not in where:
                where[m] = len(mats)
                mats.append(m)
            needs_gen |= str(m.get("fr_ws_key", "")).find("sandwich") >= 0
            slot[i] = where[m]
            kk[i] = key_at.setdefault((kind, choice), len(key_at))
        parts.append([name if oid is None else f"door {oid}", faces])
        faces += len(a["loop_total"])
        for k, v in attrs.items():
            also.setdefault(k, []).append((at, np.asarray(v, np.float32)))
        at += len(c)
        co.append(c)
        uv.append(a["uv"])
        total.append(a["loop_total"])
        slots.append(slot[a["slot"]])
        keys.append(kk[a["slot"]])
        rnd.append(np.full((len(a["loop_total"]), 3), (random_of(ob_name), 1.0, 0.0), np.float32))
        lo, hi = c.min(axis=0), c.max(axis=0)
        size = np.where(hi - lo > 0.0, hi - lo, 1.0)
        gen.append((c - lo) / size)
        own.append(c if local is None else np.asarray(local, np.float32))
    me.clear_geometry()
    if co:
        co = np.concatenate(co)
        n = len(co)
        total = np.concatenate(total)
        me.vertices.add(n)
        me.vertices.foreach_set("co", co.ravel())
        me.loops.add(n)
        me.loops.foreach_set("vertex_index", np.arange(n, dtype=np.int32))
        me.polygons.add(len(total))
        start = np.zeros(len(total), np.int32)
        np.cumsum(total[:-1], out=start[1:])
        me.polygons.foreach_set("loop_start", start)
        me.uv_layers.new(name="metres").data.foreach_set("uv", np.concatenate(uv).ravel())
        if list(me.materials) != mats:
            me.materials.clear()
            for m in mats:
                me.materials.append(m)
        me.polygons.foreach_set("material_index", np.concatenate(slots))
        me.attributes.new(MW.FACE_KEY, "INT", "FACE").data.foreach_set("value", np.concatenate(keys))
        me.attributes.new(RND, "FLOAT_VECTOR", "FACE").data.foreach_set("vector", np.concatenate(rnd).ravel())
        if needs_gen:
            me.attributes.new(GEN, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.concatenate(gen).ravel())
        for k, runs in also.items():
            v = np.zeros(n, np.float32)
            for i, some in runs:
                v[i:i + len(some)] = some
            me.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", v)
        if doors or any(k in ("leaf", "hardware") for k, _c in key_at):
            me.attributes.new(OBJ, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.concatenate(own).ravel())
    me[MW.FACE_KEYS] = json.dumps([list(k) for k in key_at])
    me[PARTS] = json.dumps(parts)
    me[MW.HAND] = json.dumps({f"{k}\t{c}": m.name for (k, c), m in sorted(hand.items())}) if hand else ""
    me.update(calc_edges=True)
    if not doors:
        return None
    pts = np.concatenate([d[3] for d in doors])
    return [float(v) for v in (*pts.min(axis=0), *pts.max(axis=0))]


def part_at(me, face: int) -> str:
    """The part a face of a joined building belongs to."""
    rows = _faces(me)
    i = int(np.searchsorted([r[1] for r in rows], face, side="right")) - 1
    return rows[i][0] if i >= 0 else ""


_FACES: dict = {"text": None, "rows": []}


def _faces(me) -> list:
    text = me.get(PARTS, "[]")
    if _FACES["text"] != text:
        _FACES.update(text=text, rows=json.loads(text))
    return _FACES["rows"]


def ray_to_wall(ob, origin, direction):
    """Where the ray first meets a wall of a joined building (its roof does not hide them): (hit, normal) or None."""
    o, d = origin.copy(), direction.normalized()
    for _ in range(200):
        ok, hit, normal, face = ob.ray_cast(o, d)
        if not ok:
            return None
        if part_at(ob.data, face).startswith("wall "):
            return hit, normal
        o = hit + d * 1e-4
    return None


# ----------------------------------------------------------------------------------------------------------------------
# into and out of the scene
# ----------------------------------------------------------------------------------------------------------------------

def put(scene, ws, site: F.Site, keys: set, built: dict, have: dict) -> tuple:
    """The buildings ``keys`` made or written again from ``built`` (all of their parts, taken out of it). ``have``: the
    objects there ({part name: object}). Returns (made, changed, {names})."""
    made = changed = 0
    names = set()
    if not keys:
        return made, changed, names
    coll = MW.collection(scene)
    mine: dict = {k: {} for k in keys}
    for n in list(built):
        k = site.owner(n)
        if k in mine:
            mine[k][n] = built.pop(n)
    for k, parts in mine.items():
        ctx = WL.Context(site.sub({k}))
        name = name_of(site.pieces[k])
        names.add(name)
        ob = have.get(name)
        if ob is None:
            me = bpy.data.meshes.new(MW.PREFIX + name)
            box = write(me, ws, site, k, parts, ctx)
            ob = bpy.data.objects.new(MW.PREFIX + name, me)
            ob[MW.TAG] = name
            coll.objects.link(ob)
            MW.MADE_OR_DROPPED[0] += 1
            made += 1
        else:
            box = write(ob.data, ws, site, k, parts, ctx)
            changed += 1
        if box is not None:
            idprops.store_array(ob, DOORS, box)
        elif DOORS in ob:
            del ob[DOORS]
        rooms = json.dumps(sorted(r.id for r in site.pieces[k].rooms))
        if ob.get(ROOMS) != rooms:
            ob[ROOMS] = rooms
    return made, changed, names


def apart(scene, rooms) -> int:
    """The buildings of these rooms as single parts again, their doors hung (a machine comes in, a door is to open).
    Returns how many buildings went apart."""
    had = joined(scene)
    rooms = {r for r in rooms if r in had}
    if not rooms or MW.locked(scene):
        return 0
    MW.rebuild(scene, MW.get(scene), set(), apart=rooms)
    return len({had[r] for r in rooms})


def follow(scene) -> int:
    """A machine was put down or dragged: the building it stands in – or on – goes apart."""
    if not joined(scene):
        return 0
    site = MW.site(scene)
    rooms = {r.id for k in _held(scene, site) if k is not None for r in site.pieces[k].rooms}
    stood = _stood_on(scene)
    n = apart(scene, rooms)
    for root, was, part in stood if n else ():           # what a drag stood it on has a name of its own now
        from . import ground_drag
        now = MW.objects(scene).get(part)
        d = ground_drag.stored(root)
        d["on"] = sorted({(now.name if now is not None else "") if x == was else x for x in d.get("on", [])})
        ground_drag._store(root, d)
    return n


def _stood_on(scene) -> list:
    """[(machine, the joined building's object a drag stood it on, the part of it right under it)]."""
    from . import ground_drag, machine_floor, maker_site
    out = []
    for root, (x, y) in maker_site._machine_points(scene):
        for name in ground_drag.stored(root).get("on", []):
            ob = bpy.data.objects.get(name) if name else None
            if ob is None or not str(ob.get(MW.TAG) or "").startswith(NAME):
                continue
            z = machine_floor.heights(scene, [root]).get(root.name, root.matrix_world.translation.z)
            ok, _p, _n, face = ob.ray_cast((x, y, z + 0.05), (0.0, 0.0, -1.0))
            out.append((root, name, part_at(ob.data, face) if ok else ""))
    return out


def open_up(scene) -> int:
    """*Open the doors*: the building of what is picked on the page goes apart."""
    kind, ident, _item = MW.picked(scene)
    what = {"room": "rooms", "wall": "walls", "opening": "openings"}.get(kind)
    had = joined(scene)
    if not had or what is None:
        return 0
    site = MW.site(scene)
    piece = site.pieces.get(site.of.get((what, ident)))
    return apart(scene, {r.id for r in piece.rooms}) if piece is not None else 0


def restyled(scene, ws, names=None) -> None:
    """The looks of joined buildings changed (a weather, a wall's look; ``ws`` is stored): those that hold one of the parts
    ``names`` (None: all) are written again."""
    had = joined(scene)
    if not had:
        return
    site = MW.site(scene)
    keys = {k for k, p in site.pieces.items() if any(r.id in had for r in p.rooms)}
    if names is not None:
        keys &= {site.owner(n) for n in names}
    if not keys:
        return
    small = site.sub(keys)
    built = W.parts(small, detail=MW.detail(scene))
    for n in MW._leaf_names({o.id: 1 for k in keys for o in site.pieces[k].openings if D.opens(o)}):
        built.pop(n, None)
    built = {n: p for n, p in built.items() if site.owner(n) in keys}
    put(scene, ws, site, keys, built, MW.objects(scene))
