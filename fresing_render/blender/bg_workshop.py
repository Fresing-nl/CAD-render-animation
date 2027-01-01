"""The one-click background "Workshop with overhead crane" in the scene (task 0639a; 5 Scene & Render > Background &
surroundings).

**One hall, not two:** the background writes a **workshop of the Surroundings maker** – the same settings text,
objects, looks, doors and runway crane as the maker's Workshop tab – sized round the machine by
``core/bg_workshop.plan``. So the user can open the maker and change it. What only the background adds – the contents
(welding bays, racks, steel, bottles, benches) and the yard outside the open door – lies in the background's own
collection (``surroundings.COLLECTION``, roles "contents" and "yard") and is rebuilt from the choice like every other
background.

Who owns the hall (DESIGN §5): the hall carries a record (``core.KEY``) with an id, and the background's root the id
of the hall that goes with it (``HALL``). ``leave`` – from ``surroundings.clear`` – takes that hall away with its
crane, doors and *Lift and move*, unless the user changed it in the maker (``core.touched``) or an animation step
drives its crane. A workshop of the user's own stays as it is; it gets a crane when its room with the machine has none.

* ``build`` – from ``surroundings._build`` for this kind;
* ``leave(scene)`` – the background goes, or another one comes;
* ``after(scene, ws, names)`` – from ``surroundings._workshop_after``: the maker changed the workshop – the contents
  move with its walls and doors; it removed the workshop – the background goes back to the plain colour;
* ``dressed(scene, ws)`` – ``maker_looks.DRESSED``: the hall's own objects get the cut-away (below);
* ``line(scene)`` – the sentence the panel shows (task 0639c).

**The camera's side:** a camera outside the hall sees a cut model, the walls on its side left out
(``bg_workshop_view``, task 0639b); the looks of what stands in it are in ``bg_workshop_looks``.
"""

from __future__ import annotations

import hashlib
import math
import time
import uuid

import bpy
from bpy.props import EnumProperty
from mathutils import Vector

from ..core import bg_workshop as core
from ..core import bg_workshop_small as small
from ..core import workshop as W
from . import bg_workshop_view as VIEW

from ..core import workshop_small as SMALL
from .props import _world_changed

KIND = core.KIND
HALL = "fr_bg_hall"                 # on the background's root: the id of the hall that goes with it
LINE = "fr_bg_line"                 # … the panel's sentence
SHAPES = "fr_bg_shapes"             # on the contents' and the yard's object: what its mesh was made from
WEATHER = {"CLEAN": "new", "USED": "used"}       # the panel's Floor row -> the maker's weather
CHANGED = "Your workshop was changed in the Surroundings maker: it stays as you made it – make it bigger there."
OWN = "Your workshop from the Surroundings maker stays: the background adds what stands in it."
SCENE_PROPS = {                     # task 0639d (blender/module_props.py)
    "env_workshop_size": EnumProperty(
        name="Size", default="HALL", update=_world_changed,
        description="How big the workshop round the machine is made. Pick Small workshop for a machine on a bench or a "
                    "small mill: the room and its crane are made again at once",
        items=[("HALL", "Crane hall", "A hall of at least 30 by 15 m with an overhead crane, welding bays, steel racks and "
                                      "a yard outside its open door", 0),
               ("SMALL", "Small workshop", "A close room round a small machine: a workbench with its tools, a cabinet, a "
                                           "shelf and a light crane under the roof. For machines up to 6 m² of floor and "
                                           "3 m high; a bigger one gets the crane hall", 1)]),
}
_BUSY = [False]                     # the background itself writes the workshop
TIMES: dict = {}


def on(scene) -> bool:
    """This background stands in the scene."""
    from . import surroundings as SB
    root = SB.root_object()
    return root is not None and root.get("fr_kind") == KIND


def line(scene) -> str:
    """What the panel says about the hall ("" = this background does not stand)."""
    from . import surroundings as SB
    root = SB.root_object()
    return str(root.get(LINE, "")) if root is not None and on(scene) else ""


def ours(scene) -> bool:
    """The workshop in the scene is the hall that goes with the background."""
    from . import maker_workshop as MW
    from . import surroundings as SB
    root = SB.root_object()
    rec = core.record(MW.get(scene))
    return bool(root is not None and rec is not None and rec.get("id") and root.get(HALL) == rec["id"])


# ------------------------------------------------------------------------------------------------------- the build

def build(scene, s, root, col, lo, hi) -> float:
    """The background round the machine's box ``lo`` … ``hi`` (world); ``root`` stands on its floor. Returns how far
    it reaches (the cameras' clip)."""
    from . import maker_workshop as MW
    from . import surroundings as SB
    t0 = time.perf_counter()
    lo, hi = [float(v) for v in lo], [float(v) for v in hi]
    have = MW.get(scene)
    was = core.touched(have) if have is not None else None
    words = ""
    was_busy, _BUSY[0] = _BUSY[0], True
    try:
        show(scene, True)                                   # (nothing is worked out in a collection that is off)
        if (have is None and not MW.has_workshop(scene)) or was is False:
            ws, words = _hall(scene, s, root, lo, hi, have)
        elif was:
            ws, words = have, CHANGED
        else:
            ws = _crane_in(scene, have, lo, hi)
            words = OWN
    finally:
        _BUSY[0] = was_busy
    t1 = time.perf_counter()
    root[LINE] = words
    _furnish(scene, s, root, col, ws, lo, hi)
    out_there = _land(scene, s, root, col, ws)
    _keys(scene)
    TIMES.clear()
    TIMES.update(hall=t1 - t0, contents=time.perf_counter() - t1)
    reach = 0.0
    for x, y in (ws.nodes.values() if ws is not None else ()):
        reach = max(reach, abs(x - root.location.x), abs(y - root.location.y))
    return max(2.0 * reach + core.YARD + 20.0, out_there)


def _hall(scene, s, root, lo, hi, have) -> tuple:
    """The hall made round the machine, or the one that stands made to fit it again. (workshop, the panel's line)."""
    from . import maker_cranes as MC
    from . import maker_workshop as MW
    p = core.plan(lo, hi, {"size": s.env_workshop_size, "floor_gap": s.floor_offset, "weather": WEATHER.get(s.env_floor, "used")})
    old = core.record(have)
    p.ws.more[core.KEY]["id"] = (old or {}).get("id") or uuid.uuid4().hex[:12]
    mine = _lift_is_ours(scene, old) if old else True
    if have is None or not core.same(p.ws, have):
        MW.new_from(scene, p.ws)
        if old and old.get("size") != p.ws.more[core.KEY]["size"]:
            _doors_as_made(scene)
    elif have.weather != p.ws.weather:                      # only Floor: Used / Clean changed
        from . import maker_looks
        maker_looks.set_weather(scene, p.ws.weather)
        ws = MW.copy(scene)
        ws.more[core.KEY] = p.ws.more[core.KEY]
        MW.put(scene, ws)
    root[HALL] = p.ws.more[core.KEY]["id"]
    if mine and p.crane is not None:
        bpy.context.view_layer.update()
        cid = next(iter(MC.roots(scene)), "")
        if cid:
            _lift(scene, cid)                               # from inside the open door to over the machine, at 0 %
    from ..core import units
    close = p.ws.more[core.KEY]["size"] == "SMALL"
    size = f"A {units.show(p.hall[0], 'distance')} by {units.show(p.hall[1], 'distance')} {'workshop' if close else 'hall'}"
    words = [f"{size}, {p.capacity_t:g} t {'light ' if close else ''}crane." if p.crane is not None else f"{size}."] + p.notes
    if small.NEEDS_HALL in words:                           # (first what became of the choice)
        words.sort(key=lambda t: t != small.NEEDS_HALL)
    if close and p.crane is not None:
        words.append(SMALL.HANGS)
    return MW.get(scene), " ".join(words)


def _doors_as_made(scene) -> None:
    """Every door as open as its size starts with (task 0639d): the hall's shut front door and the small workshop's
    open one share an id, and a door keeps its joint's value when the workshop is made again."""
    from . import joints
    from . import maker_doors as MD
    from . import maker_workshop as MW
    for o in MW.get(scene).openings:
        j = MD.joint(scene, o.id) if o.kind != "window" else None
        if j is not None:
            joints.set_value(j, min(max(o.open, 0.0), 1.0) * joints.limits(j)[1])


def _lift(scene, cid: str) -> None:
    """*Lift and move* for the hall's crane; none when a machine higher than the hook leaves it no place (task 0834b)."""
    from . import maker_cranes as MC
    try:
        MC.lift_and_move(scene, cid)
    except W.WorkshopError as exc:
        print("Fresing Render: Lift and move:", exc)


def _lift_is_ours(scene, rec: dict) -> bool:
    """*Lift and move* of the hall's crane is still as the background made it (or there is none): it is made again
    for a new fit. One the user changed stays, and no second one is made."""
    from . import maker_cranes as MC
    from . import workshop_crane as WC
    cid, croot = next(iter(MC.roots(scene).items()), ("", None))
    there = MC.motions_of(scene, cid) if croot is not None else []
    if not there:
        return True
    try:
        (x0, y0, _z0), (x1, y1, z1) = rec["box"]
        place = Vector(((x0 + x1) / 2.0, (y0 + y1) / 2.0, z1 + MC.PLACE_ABOVE))
        rows = WC.lift_rows(scene, croot, MC.lift_points(scene, cid)[0], place, clear=0.0)
        keys = MC._joint_keys(scene, croot)
        return any(MC._as_made(lm, rows, keys) for lm in there)
    except Exception:  # noqa: BLE001 – a record or a crane nobody can read: the user's motion is left alone
        return False


def _crane_in(scene, ws, lo, hi):
    """The user's own workshop: a crane in the room the machine stands in, when that room has none."""
    from . import maker_cranes as MC
    from . import maker_workshop as MW
    if ws is None:
        return None                                         # (settings nobody can read: left alone, the maker says why)
    room = core.room_with(ws, (lo[0] + hi[0]) / 2.0, (lo[1] + hi[1]) / 2.0)
    if room is None or any(isinstance(e, dict) and e.get("room") == room for e in ws.cranes or ()):
        return ws
    cap = core.capacity_for(hi[0] - lo[0], hi[1] - lo[1])
    runway = MC.add(scene, room, capacity_t=cap, girders=2, name=core.CRANE_NAME)
    p = next((q for q in MC.placed(scene) if q.runway == runway), None)
    if p is None or not p.made:                             # no crane fits this room: the workshop as it was
        MC.remove(scene, runway)
        return MW.get(scene)
    bpy.context.view_layer.update()
    _lift(scene, p.id)
    return MW.get(scene)


# ------------------------------------------------------------------------------------------ contents and yard

def _shapes(scene, s, root, ws, lo, hi) -> dict:
    """{role: shapes} of what the background itself adds, in its root's frame."""
    if ws is None:
        return {**{r: [] for r in core.ROLES}, "yard": []}
    at = tuple(float(v) for v in root.location)
    room = core.room_with(ws, (lo[0] + hi[0]) / 2.0, (lo[1] + hi[1]) / 2.0)
    out = {**core.by_side(ws, room, lo, hi, at, s.env_detail == "DETAILED"), "yard": []}
    if core.record(ws) is not None:
        try:
            out["yard"] = core.yard(ws, at)
        except W.WorkshopError:
            pass
    return out


def _print(shapes) -> str:
    return hashlib.sha1(repr(shapes).encode()).hexdigest()[:16]


def _furnish(scene, s, root, col, ws, lo, hi) -> None:
    from . import surroundings as SB
    for role, shapes in _shapes(scene, s, root, ws, lo, hi).items():
        ob = SB._shapes_object(f"FR Workshop: {role}", role, shapes, col, root)
        ob[SHAPES] = _print(shapes)


def _land(scene, s, root, col, ws) -> float:
    """The open ground round the hall, gravel along its walls; none where the Outdoor tab has a terrain (that is the
    ground). Returns how far it reaches."""
    from ..core import open_ground
    from . import outdoor_looks
    from . import surroundings as SB
    if ws is None or not ws.nodes or SB._terrain(scene) is not None:
        return 0.0
    xs, ys = [p[0] for p in ws.nodes.values()], [p[1] for p in ws.nodes.values()]
    half, mid = ((max(xs) - min(xs)) / 2.0, (max(ys) - min(ys)) / 2.0), ((max(xs) + min(xs)) / 2.0, (max(ys) + min(ys)) / 2.0)
    room = core.room_with(ws, *root.location[:2])
    ob = SB._shapes_object("FR Workshop: land", "land", core.land(*half, s.env_detail == "DETAILED"), col, root)
    level = W.room_level(ws, room) if room else float(root.location.z)
    ob.location = (mid[0] - root.location.x, mid[1] - root.location.y, level - root.location.z)
    ob[outdoor_looks.PAD] = (half[0] + 3.0, half[1] + 3.0, 0.0)
    ob[outdoor_looks.PAD + "_at"] = (0.0, 0.0, 0.0)
    return open_ground.RADIUS * 1.03


def _refurnish(scene, s, root, ws) -> int:
    """The same objects with what they hold now (the maker moved a wall or a door). Returns how many changed."""
    from . import surroundings as SB
    lo, hi = [float(v) for v in root["fr_min"]], [float(v) for v in root["fr_max"]]
    have = {ob.get(SB.TAG): ob for ob in SB._objects(scene)}
    n = 0
    for role, shapes in _shapes(scene, s, root, ws, lo, hi).items():
        ob = have.get(role)
        if ob is not None and ob.get(SHAPES) == _print(shapes):
            continue
        if ob is None:                                      # (a project from before task 0639b had one object for all)
            ob = SB._shapes_object(f"FR Workshop: {role}", role, shapes, root.users_collection[0], root)
        else:
            SB._rewrite_shapes(ob, shapes)
        ob[SHAPES] = _print(shapes)
        n += 1
    if n:
        _keys(scene)
    return n


# ------------------------------------------------------------------------------------- living with the maker

def after(scene, ws) -> None:
    """The maker made, changed or removed the workshop while this background is on."""
    if _BUSY[0] or not on(scene):
        return
    from . import surroundings as SB
    s, root = scene.fresing, SB.root_object()
    if ws is None:                                          # Remove the workshop: the background goes with it
        root.pop(HALL, None)
        s.background = "COLOR"
        return
    if root.get(HALL) and not ours(scene):                  # another workshop took its place (drawn, loaded)
        root.pop(HALL, None)
    _refurnish(scene, s, root, ws)
    changed = core.touched(ws)
    if changed is not False:
        root[LINE] = CHANGED if changed else OWN


def let_go(scene) -> None:
    """The hall no longer goes with the background (the maker's *Make the workshop* replaced it)."""
    from . import surroundings as SB
    root = SB.root_object()
    if root is not None:
        root.pop(HALL, None)


def in_use(scene) -> str:
    """The name of the animation with a step that drives the hall's crane or its *Lift and move* ("" = none): then
    the hall is part of the user's work and stays."""
    from . import maker_cranes as MC
    from . import workshop_crane as WC
    joints_, leads = set(), set()
    for cid, r in MC.roots(scene).items():
        joints_ |= {j.name for j in (WC.joint(scene, r, k) for k in WC.KEYS) if j is not None}
        leads |= {lm.name for lm in MC.motions_of(scene, cid)}
    for a in scene.fresing.animations:
        for b in a.blocks:
            if (b.joint and b.joint in joints_) or (b.lead and b.lead in leads):
                return a.name
    return ""


def leave(scene) -> bool:
    """The background goes: its hall goes with it – with its crane, doors and *Lift and move* – unless the user changed
    it in the maker or an animation uses its crane. True when it went."""
    from . import maker_workshop as MW
    from . import surroundings as SB
    root = SB.root_object()
    if root is None:
        return False
    mine = ours(scene)
    root.pop(HALL, None)
    root.pop(LINE, None)
    show(scene, True)
    ws = MW.get(scene)
    if not mine or core.touched(ws) is not False or in_use(scene):
        _uncut(scene)
        return False
    was_busy, _BUSY[0] = _BUSY[0], True
    try:
        MW.remove(scene)
    finally:
        _BUSY[0] = was_busy
    return True


# ---------------------------------------------------------------------------------- the tour stop and the PC check

BESIDE = -0.65                      # m, where the small workshop's Lift and move ends beside the machine's middle
SMALL_AT = 45.0                     # … of the small workshop's
VIEW_AT = 67.0                      # % of Lift and move in the tour and the PC check's picture


def set_up_test(scene):
    """The background picked round the project's machine, its hook on the way to the machine (not over it: lowered
    there it would run into it, as Review says), and a camera at eye height
    in the load bay, looking past the machine at the welding bays."""
    from . import cameras
    from . import surroundings as SB
    scene.fresing.background = KIND
    if len(scene.fresing.lead_motions):
        scene.fresing.lead_motions[-1].position = VIEW_AT
    bpy.context.view_layer.update()
    root = SB.root_object()
    lo, hi = Vector(root["fr_min"]), Vector(root["fr_max"])
    mid, floor = (lo + hi) / 2.0, float(root.location.z)
    eye = Vector((lo.x - 8.5, max(mid.y - 5.0, lo.y - 5.0), floor + 1.8))
    cam = cameras.add_camera(scene, "ISO", 18.0, "Workshop with overhead crane")
    m = (Vector((hi.x, mid.y + 0.5, floor + 2.6)) - eye).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    m.translation = eye
    cam.matrix_world = m
    scene.camera = cam
    return cam


def set_up_small(scene):
    """The small workshop (Size) picked round the project's machine, the hook on its way there, and a camera at eye
    height in the front corner beside the open door: the machine, the bench wall and the light crane."""
    from . import cameras
    s = scene.fresing
    s.env_workshop_size, s.background = "SMALL", KIND
    if len(s.lead_motions):
        lm = s.lead_motions[-1]
        bridge = next((r for r in lm.rows if r.joint.endswith("bridge")), None)
        if bridge is not None:                              # beside the mill's column, as in the garage (0831b): over its
            bridge.v1 += BESIDE                             # middle the pendant, which hangs at the hoist, would be in it
        lm.position = SMALL_AT
    bpy.context.view_layer.update()
    cam = cameras.add_camera(scene, "ISO", 16.0, "Small workshop")
    cam.matrix_world = small_view(scene)
    scene.camera = cam
    return cam


def small_view(scene):
    """The camera's place in the small workshop: in the front corner at the far end from the shelf."""
    from . import maker_workshop as MW
    ws = MW.get(scene)
    sp = core.spot(ws, core.ROOM)
    c, n = math.cos(sp.turn), math.sin(sp.turn)

    def world(x, y, z):
        return Vector((sp.at[0] + c * x - n * y, sp.at[1] + n * x + c * y, W.room_level(ws, core.ROOM) + z))
    eye = world(sp.gap + 0.35, sp.gap + 0.35, 1.65)
    aim = world(sp.length * 0.62, sp.width * 0.62, min(1.55, 0.36 * ws.rooms[0].eaves))
    m = (aim - eye).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    m.translation = eye
    return m


def check_test(scene) -> str:
    """What the tour stop and the PC check look at; raises ``ValueError`` with a plain reason."""
    from . import joints
    from . import maker_cranes as MC
    from . import maker_doors as MD
    from . import maker_workshop as MW
    from . import surroundings as SB
    from . import workshop_crane as WC

    def need(ok, why):
        if not ok:
            raise ValueError(why)
    need(on(scene) and ours(scene), "the background is not the workshop with an overhead crane")
    ws, root = MW.get(scene), SB.root_object()
    bad = [p.sentence() for p in W.check(ws) if p.stops]
    need(not bad, f"the hall has a fault: {bad[:1]}")
    lo, hi = Vector(root["fr_min"]), Vector(root["fr_max"])
    level = W.room_level(ws, core.ROOM)
    need(abs(level - lo.z) < 0.01, f"the hall's floor is {level - lo.z:.2f} m off the machine's lowest point")
    cranes = MC.roots(scene)
    need(len(cranes) == 1, f"{len(cranes)} cranes in the hall, not 1")
    c = WC.crane_of(next(iter(cranes.values())))
    from ..core import workshop_crane as K
    hook = K.sizes(c).hook_high
    close = core.record(ws).get("size") == "SMALL"
    over = small.CLEAR_OVER if close else core.CLEAR_OVER
    need((c.kind == "LIGHT") == close, f"the crane is of another kind ({c.kind})")
    need(hook >= hi.z - lo.z + over - 0.01, f"the hook comes only {hook:.1f} m high")
    door = next((o for o in ws.openings if o.wall == core.END_WALL), None)
    j = MD.joint(scene, door.id) if door is not None else None
    need(j is not None and joints.get_value(j) > 0.95 * joints.limits(j)[1], "the end door is not open")
    parts = {ob.get(SB.TAG): len(ob.data.polygons) for ob in SB._objects(scene)}
    need(sum(parts.get(r, 0) for r in core.ROLES) > 100 and parts.get("yard", 0) > 0, "no welding bays, racks or yard")
    need(len(scene.fresing.lead_motions) >= 1, "no Lift and move for the crane")
    xs, ys = [p[0] for p in ws.nodes.values()], [p[1] for p in ws.nodes.values()]
    return (f"{'small workshop' if close else 'hall'} {max(xs) - min(xs):.1f} x {max(ys) - min(ys):.1f} m, eaves {ws.rooms[0].eaves:g} m; {c.capacity_t:g} t "
            f"crane, hook up to {hook:.1f} m; floor at {level:.2f} m")


# ----------------------------------------------------------------------------------------- shown in the view, cut

def _collections(scene) -> list:
    from . import maker_cranes as MC
    from . import maker_doors as MD
    from . import maker_workshop as MW
    cols = [MW.collection(scene, make=False), MD.collection(scene, make=False)]
    placed = {p.id for p in MC.placed(scene) if p.made}     # (a crane that cannot stand is hidden by the maker)
    cols += [c for cid, r in MC.roots(scene).items() if cid in placed for c in r.users_collection]
    return [c for c in cols if c is not None]


def show(scene, visible: bool) -> None:
    """*Show in the view* for the hall that goes with the background (pictures always have it)."""
    if not ours(scene):
        return
    for c in _collections(scene):
        if c.hide_viewport == visible:
            c.hide_viewport = not visible


def _keys(scene) -> None:
    """The doll's house (``bg_workshop_view``): each thing of the hall and each tall thing in it with its wall."""
    from . import surroundings as SB
    from . import maker_workshop as MW
    root = SB.root_object()
    ws = MW.get(scene)
    if root is None or ws is None or not ours(scene):
        return
    lo, hi = [float(v) for v in root["fr_min"]], [float(v) for v in root["fr_max"]]
    centre = tuple((a + b) / 2.0 for a, b in zip(lo, hi))
    room = core.room_with(ws, centre[0], centre[1])
    if room is None:
        return
    for ob, v in VIEW.planes(scene, ws, room, centre).items():
        VIEW.carry(ob, centre, v)
    along = core.sides(ws, room, centre)
    for ob in SB._objects(scene):
        if ob.get(SB.TAG) in along:
            VIEW.carry(ob, centre, along[ob[SB.TAG]], whole=True)


def dressed(scene, _ws=None) -> None:
    """``maker_looks.DRESSED``: the parts just made, or in other looks, know their walls again."""
    _keys(scene)


def _uncut(scene) -> None:
    """The hall stays without its background: nothing of it is cut any more."""
    from . import maker_looks
    from . import maker_workshop as MW
    for ob in list(MW.objects(scene).values()) + maker_looks.door_pieces(scene):
        VIEW.let_go(ob)
