"""Trailers behind trucks (task 0884c): couple, drive, steer, reverse. The sums: ``core/drive_trailer.py`` (where every trailer goes),
``core/vehicle_combos.py`` (how it lies on the truck and on the ground).

*A pair* is one row of ``scene.fresing.combos``: the top object of what pulls, the trailer's top object, whether the two are coupled when the
film starts, and a small text. Both are **vehicles on their wheels** (``vehicle_rig.py``) whose text says where they hang: ``coupling`` on the
puller, ``hitch`` on the trailer. A second trailer is a pair whose puller is the first one.

*By hand:* a coupled trailer goes wherever its truck goes (``follow``, a function of the truck's place alone, so an undo needs nothing).

*Along a path:* ``bake_train`` is the last hook of the truck's drive (``drive.BAKE_HOOKS``). It reads the keys the drive and the ride made and
keys the trailer's top object, every wheel, its steering, its drawbar and its landing legs. The trailer's own place is kept while a
film is built and put back at Stop, as a thing that drives (``drive.home``). Nothing runs while it plays.

*What a path does with a trailer* lies in the drive's own text (``Drive.extra["combo"]``): ``{"events": [[seconds or "END", "PICK" | "PUT",
trailer]], "angles": […], "lands": [[seconds, […]]], "hand": {trailer: [[seconds, degrees, crab degrees]]}}`` – so a take keeps its own.
"""

from __future__ import annotations

import json
import math
import time
from dataclasses import fields, replace

import bpy
import numpy as np
from bpy.props import BoolProperty, CollectionProperty, EnumProperty, FloatProperty, PointerProperty, StringProperty
from mathutils import Matrix

from ..core import drive as D
from ..core import drive_trailer as T
from ..core import vehicle_combos as C
from ..core import vehicle_rig as V
from ..core import vehicle_roll as VL
from . import build, drive, hover, joints, logic
from . import vehicle_drive as VD
from . import vehicle_ride as RD
from . import vehicle_rig as VR
from .lamps import HELPER_KIND

_MADE: dict = {}                    # what a trailer was made from -> its Trailer, or why there is none
_ENDS: dict = {}                    # a rig's text -> (front, rear, width)
_SEEN: dict = {}                    # pair -> where its puller stood when the trailer was put behind it
STATS: dict = {}
LAST: dict = {}                     # trailer's name -> (first frame, core Ride) of the last Build, this session only

HOWS = [(C.OWN, "As it is built", "Its axles steer the way the trailer is made: stiff, by themselves, led by the king pin or every line", 0),
        (C.STIFF, "Held straight", "Its axles are locked straight ahead, whatever it is built for", 1),
        (C.LED, "By the king pin", "The more it stands bent to the truck, the more its axles turn: its rear follows the truck's way closer", 2),
        (C.HAND, "By hand only", "Its axles turn only as you say with the points under it, or while you drive with Q and E", 3)]


def _changed(self, context) -> None:
    _SEEN.pop(self.name, None)
    stale(self.id_data, self)


POINT: dict = {}                    # pair -> the picked point of its steering by hand, this session only


def picked(c) -> tuple:
    """(the drive, its points, the number of the picked one or -1)."""
    item = drive.active(c.id_data)
    rows = hand_rows(item, c) if item is not None else []
    return item, rows, min(POINT.get(c.name, 0), len(rows) - 1)


def _hand_prop(k: int):
    def get(self) -> float:
        _item, rows, i = picked(self)
        return rows[i][k] if i >= 0 else 0.0

    def set_(self, v) -> None:
        item, rows, i = picked(self)
        if i < 0:
            return
        q = list(rows[i])
        q[k] = max(float(v), 0.0) if k == 0 else float(v)
        rows = C.points([*rows[:i], *rows[i + 1:], q])
        POINT[self.name] = rows.index(C.points([q])[0])
        set_hand(self.id_data, item, self, rows)
    return {"get": get, "set": set_}


class FRCombo(bpy.types.PropertyGroup):
    puller: PointerProperty(type=bpy.types.Object, name="Pulls", description="The truck, the car or the trailer it hangs behind")
    trailer: PointerProperty(type=bpy.types.Object, name="Trailer", description="What hangs behind it")
    on: BoolProperty(name="Coupled", default=True, description="It hangs behind the truck when the film starts")
    steers: EnumProperty(name="Its axles", items=HOWS, default=C.OWN, update=_changed,
                         description="How the axles of this trailer steer. An axle that is built stiff stays stiff")
    data: StringProperty(name="How it stands", description="How it stands to the truck")
    home: StringProperty(name="Its own place", description="Where it stood before the film was built")
    hand_time: FloatProperty(name="At", min=0.0, soft_max=120.0, step=50, precision=1, **_hand_prop(0),
                             description="When its axles stand so: seconds from the start of this path")
    hand_angle: FloatProperty(name="Angle", min=-70.0, max=70.0, step=100, precision=0, **_hand_prop(1),
                              description="How its rear axle stands then, in degrees: + turns the wheels to the left. It goes softly from "
                                          "point to point")
    hand_crab: FloatProperty(name="All together", min=-20.0, max=20.0, step=100, precision=0, **_hand_prop(2),
                             description="How far every line of axles stands to the same side: the trailer goes sideways, like a crab")


# ------------------------------------------------------------------------------------------------ the pairs

def pairs(scene):
    return scene.fresing.combos


def living(scene) -> list:
    """The pairs whose two objects are still in this scene."""
    return [c for c in pairs(scene) if c.puller is not None and c.trailer is not None and scene.objects.get(c.puller.name) == c.puller
            and scene.objects.get(c.trailer.name) == c.trailer]


def behind(scene, ob):
    """The pair in which ``ob`` pulls (the coupled one first), or None."""
    got = [c for c in living(scene) if c.puller == ob]
    return next((c for c in got if c.on), got[0] if got else None)


def of_trailer(scene, ob):
    return next((c for c in living(scene) if c.trailer == ob), None)


def chain(scene, ob, on=None, mine=None) -> list:
    """The pairs behind ``ob``, front to rear. ``on`` = {pair: is it coupled} (default: as the film starts). ``mine``: ``living``, asked once."""
    out, at, mine = [], ob, living(scene) if mine is None else mine
    while at is not None and len(out) < 4:
        c = next((c for c in mine if c.puller == at and (c.on if on is None else on.get(c.name, c.on)) and c not in out), None)
        if c is None:
            break
        out.append(c)
        at = c.trailer
    return out


def lead_of(scene, ob, mine=None):
    """The vehicle in front that pulls ``ob`` in the end (itself when nothing pulls it)."""
    mine = living(scene) if mine is None else mine
    for _ in range(4):
        c = next((c for c in mine if c.trailer == ob and c.on), None)
        if c is None:
            return ob
        ob = c.puller
    return ob


def active(scene):
    """The pair the panel shows: of what is selected, else of the picked path's thing."""
    try:
        ob = bpy.context.view_layer.objects.active
        ob = ob if ob is not None and ob.select_get() else None
    except (AttributeError, RuntimeError):
        ob = None
    for o in (ob, drive.thing_of(scene, drive.active(scene)) if drive.active(scene) is not None else None):
        while o is not None:
            c = of_trailer(scene, o) or behind(scene, o)
            if c is not None:
                return c
            o = o.parent
    got = living(scene)
    return got[0] if len(got) == 1 else None


def get(scene, name: str):
    i = pairs(scene).find(name) if name else -1
    return pairs(scene)[i] if i >= 0 else None


def stale(scene, c) -> None:
    """A built film in which it is pulled is out of date."""
    from . import animation
    lead = lead_of(scene, c.puller) if c.puller is not None else None
    for item in drive.items(scene):
        if item.thing is not None and item.thing in (lead, c.puller):
            for a in scene.fresing.animations:
                for b in a.blocks:
                    if b.kind == "DRIVE" and b.drive == item.name:
                        animation.timing_changed(scene, b)


# ------------------------------------------------------------------------------------- the two vehicles and their words

def rig_of(scene, ob):
    rig = VR.of_top(scene, ob) if ob is not None else None
    return rig if rig is not None and VR.is_made(rig) else None


def coupling(rig) -> dict | None:
    q = VR.spec(rig).get("coupling")
    return q if isinstance(q, dict) and isinstance(q.get("at"), (list, tuple)) and len(q["at"]) == 3 else None


def hitch(rig) -> dict | None:
    q = VR.spec(rig).get("hitch")
    return q if isinstance(q, dict) and isinstance(q.get("at"), (list, tuple)) and len(q["at"]) == 3 else None


def set_hang(scene, rig, what: str, kind: str, at) -> None:
    """Where a vehicle of your own hangs: ``what`` "coupling" (it pulls there) or "hitch" (it is pulled there), ``at`` in the vehicle's frame. Into
    both texts: it changes nothing of the joints."""
    for name in ("data", "made"):
        if getattr(rig, name):
            sp = VR._load(getattr(rig, name))
            sp[what] = {"kind": kind, "at": [round(float(v), 4) for v in at]}
            setattr(rig, name, VR._text(sp))
    drive._PLANS.clear()
    for c in living(scene):
        if rig.top in (c.puller, c.trailer):
            put(scene, c)
            stale(scene, c)


class _Draft:
    """A vehicle that is not on its wheels yet, read as a rig is: what it will be once ``_commit`` puts it on them. ``shape``: its moving parts – for one
    that is one mesh they are made already, beside it, and nothing of the user's knows them yet (``drop`` takes them away again)."""
    uid = ""

    def __init__(self, top, shape, text: dict):
        self.top, self.shape, self.name, self.text = top, shape, top.name, text
        self.data = self.made = VR._text(text)


def drop(scene, *rigs) -> None:
    """What was only looked at goes: the scene is as it was."""
    from . import vehicles
    for d in rigs:
        if isinstance(d, _Draft) and d.shape != d.top:
            vehicles.remove(scene, d.shape)
            logic.drop_tree_cache()


def look(scene, ob):
    """The vehicle on its wheels that ``ob`` is, or what one of the app's own will be on them (``_Draft``: ``drop`` or ``_commit`` it). Nothing of the
    scene is changed. RuntimeError in words."""
    from . import vehicles
    top = _top(scene, ob)
    rig = rig_of(scene, top)
    if rig is not None:
        return rig
    if top is None or not vehicles.is_vehicle(top):
        name = drive.shown_name(build.model_root_of(ob) or ob) if ob is not None else "This"
        raise RuntimeError(f"'{name}' does not stand on its wheels yet: press Set up a vehicle… in 4 Motion first")
    shape = top if top.type != "MESH" else vehicles.add(scene, vehicles.spec(top), name=top.name, parts=True)
    logic.drop_tree_cache()                                         # (as many objects as after the last one that was dropped: the kept tree would be believed)
    try:
        d = _Draft(top, shape, vehicles.rig(shape))
        _can_stand(scene, shape, d.text)
    except (KeyError, ValueError, RuntimeError) as exc:
        if shape != top:
            vehicles.remove(scene, shape)
            logic.drop_tree_cache()
        if isinstance(exc, KeyError):                               # (copied with Shift+D without its hidden joints: the wheels stayed with the first one)
            raise RuntimeError(f"'{drive.shown_name(top)}' is a copy without its wheels: delete it and put a new one down from the list of vehicles") from exc
        raise RuntimeError(str(exc)) from exc
    return d


def _top(scene, ob):
    from . import vehicles
    top = ob
    while top is not None and VR.of_top(scene, top) is None and not vehicles.is_vehicle(top) and top.parent is not None:
        top = top.parent
    return top


def _can_stand(scene, top, sp: dict) -> None:
    """RuntimeError when ``vehicle_rig.set_up`` would not take this text."""
    bad = V.problems(sp) or [n.text for n in V.check(sp) if n.bad]
    if bad:
        raise RuntimeError(bad[0])
    try:
        plan = V.tidy(V.plan(sp))
    except V.NoFit as exc:
        raise RuntimeError(str(exc)) from exc
    parts = {VR._uid(o): o for o in VR.parts_below(top)}
    if any(k not in parts for k in V.all_parts(sp)):
        raise KeyError("a wheel")
    why = V.unusable(plan) or next((VR._shared_words(n) for n in VR._shared(scene, top, sp)), "")
    for j in plan:
        why = why or joints.check_members(scene, [parts[k] for k in j.parts], top, allow_empty=True)
    if why:
        raise RuntimeError(why)


def _commit(scene, *rigs) -> list:
    """The drafts among them are put on their wheels. -> the top objects of all. RuntimeError: then each is as it was."""
    tops = {id(d): d.top for d in rigs}
    drafts, done = [d for d in rigs if isinstance(d, _Draft)], []
    try:
        for d in sorted(drafts, key=lambda d: d.shape != d.top):    # (one that is one mesh was tried on its parts: those come last)
            if d.shape != d.top:
                _swap(scene, d.top, d.shape)
                tops[id(d)] = d.top = d.shape
            VR.set_up(scene, d.shape, d.text, name=d.name)
            done.append(d.shape)
    except RuntimeError:
        for top in done:
            VR.take_off(scene, VR.of_top(scene, top))
        drop(scene, *drafts)
        raise
    return [tops[id(d)] for d in rigs]


def ready(scene, ob):
    """The vehicle on its wheels that ``ob`` is; one of the app's own is put on them. RuntimeError in words – then nothing was changed."""
    return VR.of_top(scene, _commit(scene, look(scene, ob))[0])


def _swap(scene, root, new) -> None:
    """One of the app's vehicles that is one mesh gives its place to ``new``, the same one in moving parts: on what it stands on, in its collections,
    with its keys. What the user put on it, what looks at it, follows it or names it goes over (task 0938)."""
    from . import vehicle_loads, vehicles
    W, name = root.matrix_world.copy(), root.name
    going = vehicle_loads.split(root)[0]
    cols = list(dict.fromkeys(root.users_collection))
    with vehicle_loads.aside(root) as instead:
        instead[name] = new
        _keys_over(root, new)
        for con in root.constraints:
            new.constraints.copy(con)
        for k in root.keys():
            if k != vehicles.TEXT and not k.startswith(("fr_v_", "fr_lamp", "fr_vehicle")) and k not in new:
                new[k] = root[k]
        for k in ("hide_select", "rotation_mode", "lock_location", "lock_rotation", "lock_scale", "delta_location", "delta_rotation_euler",
                  "delta_rotation_quaternion", "delta_scale"):
            setattr(new, k, getattr(root, k))
        if root.parent is not None:
            new.parent, new.parent_type, new.parent_bone = root.parent, root.parent_type, root.parent_bone
            new.parent_vertices = root.parent_vertices
            new.matrix_parent_inverse = root.matrix_parent_inverse
        new.matrix_basis = root.matrix_basis
        # An empty's visibility is not inherited by its meshes. Follow the animated
        # switch in both directions, including when we coupled on a hidden frame.
        animated = {path for path in ("hide_render", "hide_viewport") if vehicles._moves(root, path)}
        for o in vehicle_loads.split(new)[0]:
            for path in ("hide_render", "hide_viewport"):
                if o != new and path in animated and not vehicles._moves(o, path):
                    driver = o.driver_add(path).driver
                    driver.type = "AVERAGE"
                    target = driver.variables.new().targets[0]
                    target.id, target.data_path = new, path
                elif getattr(root, path):
                    setattr(o, path, True)
            for col in list(o.users_collection) if cols else ():
                col.objects.unlink(o)
            for col in cols if o != new else ():
                col.objects.link(o)
        root.user_remap(new)                                        # (into its collections and its selection too: linked there before, it would be in them twice)
        bpy.data.batch_remove(going)
        new.name = name
    vehicles.tidy()
    logic.drop_tree_cache()
    bpy.context.view_layer.update()
    if not np.allclose(np.array(new.matrix_world, float), np.array(W, float), atol=1e-4):
        new.matrix_world = W
        bpy.context.view_layer.update()


def _keys_over(old, new) -> None:
    """The keys, the drivers and the tracks of ``old`` on ``new`` too."""
    if old.animation_data is None:
        return
    # Blender copies the complete AnimData, including strip control curves, modifiers and drivers.
    with bpy.context.temp_override(active_object=old, selected_editable_objects=[old, new]):
        bpy.ops.object.make_links_data(type="ANIMATION")


def meshes(top) -> list:
    """[(mesh, 4 x 4 in the world)] of everything a vehicle shows."""
    from . import vehicles
    out = []
    for o in VR.parts_below(top):
        if o.type != "MESH" or o.get(build.PROP_KIND) == HELPER_KIND:
            continue
        got, W = vehicles.solid(o), np.array(logic.world(o), float)
        out += [(o.data, W)] if got is None else [(c.data, W @ M) for c, M in got]
    return [(me, W) for me, W in out if len(me.polygons)]


def corners(me) -> np.ndarray:
    """(8, 4): the corners of a mesh's own points."""
    lo, hi = hover._mesh_box(me)
    q = np.array(np.meshgrid([0, 1], [0, 1], [0, 1])).reshape(3, 8).T
    return np.c_[np.asarray(lo, float) + q * (np.asarray(hi, float) - lo), np.ones(8)]


def _ends(scene, rig) -> tuple:
    """(x of its front, of its rear, its width) in the vehicle's frame."""
    got = _ENDS.get(rig.made)
    if got is None:
        top = getattr(rig, "shape", rig.top)
        M = np.linalg.inv(np.array(logic.world(top), float) @ np.array(VR.frame(rig), float))
        lo, hi = np.full(3, np.inf), np.full(3, -np.inf)
        for me, W in meshes(top):
            P = corners(me) @ (M @ W).T
            lo, hi = np.minimum(lo, P[:, :3].min(0)), np.maximum(hi, P[:, :3].max(0))
        if not np.isfinite(lo).all():
            lo, hi = np.array([-6.0, -1.2, 0.0]), np.array([6.0, 1.2, 3.0])
        if len(_ENDS) > 40:
            _ENDS.clear()
        got = _ENDS[rig.made] = float(hi[0]), float(lo[0]), 2.0 * float(max(hi[1], -lo[1]))
    return got


def trailers(scene, cs) -> list:
    """The trailers of these pairs for the sums, front to rear. A dolly with nothing on it is a small trailer like any other."""
    qs = [trailer_of(scene, c) for c in cs]
    return [*qs[:-1], replace(qs[-1], dolly=False)] if qs and qs[-1].dolly else qs


def trailer_of(scene, c) -> T.Trailer:
    """The trailer of a pair as the sums want it. ValueError in words."""
    rig, pull = rig_of(scene, c.trailer), rig_of(scene, c.puller)
    if rig is None or pull is None:
        raise ValueError(f"'{drive.shown_name(c.trailer if rig is None else c.puller)}' does not stand on its wheels any more: couple them again")
    return _hung(scene, pull, rig, c.steers)


def _hung(scene, pull, rig, steers: str) -> T.Trailer:
    """``rig`` behind ``pull`` for the sums, its axles steering as ``steers`` says. ValueError in words."""
    from . import vehicles
    have = coupling(pull)
    key = (rig.made, steers, have["kind"] if have else "")
    got = _MADE.get(key)
    if got is None:
        try:
            sp = vehicles.spec(rig.top) if vehicles.is_vehicle(rig.top) else None
            d = vehicles.SP.design_of(sp) if sp else None
            lay = d.frame.layout(sp) if d is not None and d.frame is not None else None
            if lay is not None and hasattr(lay, "drive"):
                got = C.trailer(lay.drive(), steers)
            else:
                got = C.of_rig(dict(VR.spec(rig), name=rig.name), bool(have and have["kind"] == C.FIFTH), _ends(scene, rig)[:2], _ends(scene, rig)[2], steers)
        except ValueError as exc:
            got = str(exc)
        if len(_MADE) > 60:
            _MADE.clear()
        _MADE[key] = got
    if isinstance(got, str):
        raise ValueError(got)
    return got


def why_not(scene, puller_rig, trailer_rig) -> str:
    """Why these two do not go together; "" = they do."""
    if puller_rig.top == trailer_rig.top:
        return "A vehicle cannot pull itself: click the trailer"
    if any(o == puller_rig.top for o in _up(scene, trailer_rig.top)):
        return f"'{puller_rig.name}' hangs behind '{trailer_rig.name}' itself"
    for rig in (puller_rig, trailer_rig):
        s = np.linalg.norm(np.array(logic.world(rig.top), float)[:3, :3] @ np.array(VR.frame(rig), float)[:3, :3], axis=0)
        if np.abs(s - 1.0).max() > 2e-3:
            return f"'{rig.name}' is scaled in the scene: two vehicles are coupled at their own size"
    why = C.meets(coupling(puller_rig), hitch(trailer_rig), puller_rig.name, trailer_rig.name)
    from . import vehicles
    from ..core.vehicles import trailer_space
    if not why and vehicles.is_vehicle(puller_rig.top) and vehicles.is_vehicle(trailer_rig.top):
        a, b = vehicles.spec(puller_rig.top), vehicles.spec(trailer_rig.top)
        da, db = vehicles.SP.design_of(a), vehicles.SP.design_of(b)
        if a["kind"] == "truck" and da and da.frame and db and db.frame and (vehicles.SP.trait(b, "hitch") or (None,))[0] == "fifth_wheel":
            return trailer_space.pin_limit(da.frame.layout(a), db.frame.layout(b))
    return why


def _up(scene, ob) -> list:
    """Everything that hangs behind ``ob``, itself too."""
    out, todo = [], [ob]
    while todo:
        o = todo.pop()
        if o not in out:
            out.append(o)
            todo += [c.trailer for c in living(scene) if c.puller == o]
    return out


# ----------------------------------------------------------------------------------------------- where it stands

def _frame(rig) -> np.ndarray:
    return np.array(logic.world(rig.top), float) @ np.array(VR.frame(rig), float)


def angle_now(scene, puller_rig, trailer_rig) -> float:
    A, B = _frame(puller_rig), _frame(trailer_rig)
    return C.wrap(math.atan2(B[1, 0], B[0, 0]) - math.atan2(A[1, 0], A[0, 0]))


def _skip(scene) -> set:
    from . import ground_drag as GD
    obs = [o for c in living(scene) for o in (c.puller, c.trailer)]
    return drive.moving(scene) | (set(GD.members(scene, obs)) if obs else set())


def _body(q: T.Trailer, B, i: int) -> tuple:
    """(number of its body's unit, of its turning front or None) of trailer ``i`` of a train."""
    mine = [j for j, o in enumerate(B.of) if o == i and B.units[j].on != "bogie"]
    return mine[-1], mine[0] if q.kind == "drawbar" else None


def _pose(scene, c, q, angles: list, ground=None) -> np.ndarray:
    """The trailer's frame in the world, still, behind its puller as that stands now. ``angles`` at its hitches (one, or two with a drawbar)."""
    from . import ground_drag as GD
    pull, rig = rig_of(scene, c.puller), rig_of(scene, c.trailer)
    A, sp = _frame(pull), VR.spec(rig)
    at = np.array(hitch(rig)["at"], float)
    pin = (A @ np.r_[np.array(coupling(pull)["at"], float), 1.0])[:3]
    h0 = math.atan2(A[1, 0], A[0, 0])
    h = h0 + sum(angles)
    ws = C.wheels_of(sp, RD.limits(VR.joints_of(scene, rig)))
    g = ground if ground is not None else GD.Ground(scene, _skip(scene))
    far = max(abs(w.x - at[0]) for w in ws) + 2.0
    ways = [(np.array([pin[:2] - [far * math.cos(h), far * math.sin(h)], pin[:2]]), np.full(2, pin[2] - at[2]))]
    fine = RD.fine(g, ways, max(abs(w.y) + w.r for w in ws) + 3.0, 0.5)
    r = C.ride(pin[None], at, np.array([h]), ws, fine, 25.0, np.array([-angles[-1]]) if q.kind == "drawbar" else None, _pivot(q, at), springs=False)
    for w in ws:                                                    # its wheels on the ground as it stands
        j = VR.joint(scene, rig, f"{w.key}.travel")
        if j is not None and not j.follows and abs(joints.get_value(j) - r.travel[w.key][0]) > 1e-5:
            joints.set_value(j, float(r.travel[w.key][0]))
    return r.place[0]


def _pivot(q: T.Trailer, at) -> float:
    return float(at[0]) - q.bar


def _set_world(ob, W: np.ndarray) -> bool:
    """Puts the object there; False = it stood there."""
    basis = np.linalg.inv(np.array(ob.matrix_parent_inverse, float)) if ob.parent is not None else np.eye(4)
    if ob.parent is not None:
        basis = basis @ np.linalg.inv(np.array(logic.world(ob.parent), float))
    M = basis @ W
    if np.abs(M - np.array(ob.matrix_basis, float)).max() < 2e-6 * max(1.0, np.abs(M[:3, 3]).max()):
        return False
    ob.matrix_basis = Matrix(M.tolist())
    return True


def put(scene, c, angles=None, ground=None) -> None:
    """The coupled trailer behind its puller, at ``angles`` (kept when None); what hangs behind it comes along."""
    q = trailer_of(scene, c)
    d = C.read(c.data)
    n = len(T.units(q))
    angles = list(d["angles"] if angles is None else angles)
    angles = (angles + [0.0, 0.0])[:n]
    rig, pull = rig_of(scene, c.trailer), rig_of(scene, c.puller)
    if not c.on:
        return
    G = _pose(scene, c, q, angles, ground)
    d["angles"], d["rel"] = angles, (np.linalg.inv(_frame(pull)) @ G).ravel().tolist()
    c.data = C.write(d)
    _set_world(c.trailer, G @ np.linalg.inv(np.array(VR.frame(rig), float)))
    if n == 2:
        j = VR.joint(scene, rig, "dolly")
        if j is not None:
            joints.set_value(j, -angles[1])
    st = _stands(q, angles)
    if st is not None and "steer" in VR.joints_of(scene, rig):
        joints.set_value(VR.joint(scene, rig, "steer"), float(np.clip(V.steer_of(VR.spec(rig), st), -V.largest_steer(VR.spec(rig)), V.largest_steer(VR.spec(rig)))))
    bpy.context.view_layer.update()
    _SEEN[c.name] = _key(c)
    nxt = next((x for x in living(scene) if x.puller == c.trailer and x.on), None)
    if nxt is not None:
        put(scene, nxt, ground=ground)


def _stands(q, angles) -> float | None:
    """1 / m the axles of a trailer that is led stand for, at these angles."""
    if q.steering is None or q.steers not in ("led", "lines"):
        return None
    us = [u for u in T.units(q) if u.law is not None]
    return us[-1].law.bend(-angles[-1], 0.0, 0.0, 0.0)[0] if us else None


def _key(c) -> bytes:
    return np.round(np.array(c.puller.matrix_world, float), 6).tobytes()


def follow(scene) -> None:
    """Every coupled trailer where its truck has it: the truck's place times how it stood when it was coupled. No sums, no new data. Asked at every change
    of the scene: what stands still costs a look at two numbers per pair, whatever else is in the scene."""
    if not any(c.on and c.puller is not None and c.trailer is not None and (_SEEN.get(c.name) != _key(c) or _drifted(c)) for c in pairs(scene)):
        return
    mine = living(scene)
    for lead in {lead_of(scene, c.puller, mine).name for c in mine if c.on}:
        for c in chain(scene, scene.objects[lead], None, mine):
            if _SEEN.get(c.name) == _key(c) and not _drifted(c):
                continue
            rel = C.read(c.data)["rel"]
            rig, pull = rig_of(scene, c.trailer), rig_of(scene, c.puller)
            if rig is None or pull is None:
                continue
            if rel is None:                                         # (its text cannot be read: worked out anew)
                put(scene, c)
                _AT[c.name] = _place(c.trailer)
                continue
            W = np.array(c.puller.matrix_world, float) @ np.array(VR.frame(pull), float) @ np.reshape(rel, (4, 4)) @ np.linalg.inv(np.array(VR.frame(rig), float))
            if _set_world(c.trailer, W):
                c.trailer.update_tag(refresh={"OBJECT"})
                bpy.context.view_layer.update()
            _SEEN[c.name], _AT[c.name] = _key(c), _place(c.trailer)


_AT: dict = {}                      # pair -> where its trailer was put


def _place(ob) -> bytes:
    return np.round(np.array(ob.matrix_basis, float), 5).tobytes()


def _drifted(c) -> bool:
    return c.name in _AT and _AT[c.name] != _place(c.trailer)


# -------------------------------------------------------------------------------------------------- couple, uncouple

def couple(scene, puller, trailer, angle: float | None = None):
    """The trailer hangs behind the puller from now on: brought to it, its legs up, its hoses on. -> the pair. RuntimeError in words – then
    nothing was changed."""
    from . import combo_hoses

    def fits(a, b):
        was = next((c for c in living(scene) if c.puller == a.top and c.on and c.trailer != b.top), None)
        if was is not None:
            raise RuntimeError(f"'{a.name}' pulls '{drive.shown_name(was.trailer)}' already: uncouple that first")
        _train_fits(scene, a, b)
    a, b = _both(scene, puller, trailer, fits)
    drive.still(scene)
    puller, trailer = a.top, b.top
    alive = {c.name for c in living(scene)}
    for name in [c.name for c in pairs(scene) if c.trailer == trailer and c.puller != puller or c.name not in alive]:      # (by name: the list moves up)
        remove(scene, get(scene, name), legs=False)
    c = next((c for c in living(scene) if c.trailer == trailer), None)
    fresh = c is None
    if fresh:
        c = pairs(scene).add()
        c.name = _free(scene, drive.shown_name(trailer))
        c.puller, c.trailer = puller, trailer
    kept = (c.on, c.data)
    c.on = True
    try:
        q = trailer_of(scene, c)
        lead = lead_of(scene, puller)
        T._train(_model(scene, lead), trailers(scene, chain(scene, lead)))
        if angle is None:
            angle = angle_now(scene, a, b)
            angle = angle if abs(angle) < min(q.fold, math.radians(60.0)) else 0.0
        put(scene, c, [angle, 0.0])
    except ValueError as exc:
        if fresh:
            pairs(scene).remove(len(pairs(scene)) - 1)
        else:
            c.on, c.data = kept
        raise RuntimeError(str(exc)) from exc
    set_legs(scene, b, True)
    combo_hoses.make(scene, c)
    stale(scene, c)
    return c


def _both(scene, puller, trailer, fits=None, way=None) -> tuple:
    """(the rig that pulls, the trailer's), both on their wheels; RuntimeError in words when they do not go together – then nothing was changed.
    ``fits(a, b)`` looks at more before anything is changed, ``way(a, b)`` once a built animation is off; both may refuse."""
    a, b = _known(scene, puller), _known(scene, trailer)
    if a is not None and b is not None and a[0] != b[0]:
        why = C.meets(a[1], b[2], drive.shown_name(a[0]), drive.shown_name(b[0]))
        if why:
            raise RuntimeError(why)
    a = look(scene, puller)
    try:
        b = look(scene, trailer)
    except RuntimeError:
        drop(scene, a)
        raise
    try:
        why = why_not(scene, a, b)
        if why:
            raise RuntimeError(why)
        (fits or (lambda a, b: _train_fits(scene, a, b, alone=True)))(a, b)
        if way is not None or isinstance(a, _Draft) or isinstance(b, _Draft):
            drive.still(scene)
        if way is not None:
            way(a, b)
    except (RuntimeError, ValueError) as exc:
        drop(scene, a, b)
        raise RuntimeError(str(exc)) from exc
    a, b = _commit(scene, a, b)                                     # (objects: the second set-up moves the list of rigs in memory)
    return VR.of_top(scene, a), VR.of_top(scene, b)


def _train_fits(scene, a, b, alone: bool = False) -> None:
    """ValueError in words when ``b`` cannot hang behind ``a``, with what hangs before and behind them as the film starts (``alone``: only these two)."""
    lead = a.top if alone else lead_of(scene, a.top)
    front = []
    for c in chain(scene, lead) if lead != a.top else ():
        front.append(trailer_of(scene, c))
        if c.trailer == a.top:
            break
    c = next((c for c in living(scene) if c.trailer == b.top and c.puller == a.top), None)
    qs = [*front, _hung(scene, a, b, c.steers if c is not None else C.OWN), *(() if alone else (trailer_of(scene, c) for c in chain(scene, b.top)))]
    T._train(_model(scene, lead, a if lead == a.top else None), [*qs[:-1], replace(qs[-1], dolly=False)])


def _known(scene, ob):
    """(its top, where it pulls, where it is pulled) of a vehicle, also of one that is not on its wheels yet; None = to be seen."""
    from . import vehicles
    top = _top(scene, ob)
    rig = rig_of(scene, top)
    if rig is not None:
        return top, coupling(rig), hitch(rig)
    if top is None or not vehicles.is_vehicle(top):
        return None
    sp = vehicles.spec(top)
    pulls, hangs = vehicles.SP.trait(sp, "couplings") or {}, vehicles.SP.trait(sp, "hitch")
    return (top, next(({"kind": vehicles.HANGS[k], "at": list(at)} for k, at in reversed(list(pulls.items()))), None),
            {"kind": vehicles.HANGS[hangs[0]], "at": list(hangs[1])} if hangs is not None else None)


def _free(scene, base: str) -> str:
    """A name no pair has, nor a path that still speaks of one that is gone."""
    said = {name for it in drive.items(scene) for _t, _w, name in events(it)}
    n, name = 2, base
    while pairs(scene).find(name) >= 0 or name in said:
        name, n = f"{base} {n}", n + 1
    return name


def _model(scene, puller, rig=None):
    """What pulls, as a model: of its path, else of a truck made from its own wheels. ``rig``: when it is known, also one not on its wheels yet."""
    from ..core import drive_models
    item = next((it for it in drive.items(scene) if it.thing == puller), None) if not isinstance(rig, _Draft) else None
    if item is not None:
        m = drive.model_of(item)
        if hasattr(m, "hitch"):
            return m
    rig = rig if rig is not None else rig_of(scene, puller)
    if rig is None:
        raise ValueError(f"'{drive.shown_name(puller)}' does not stand on its wheels")
    if hitch(rig) is not None:                                      # a trailer that pulls the next one
        return _Pulls(coupling(rig)["at"][0])
    kind = VD.kind_of(rig) or "truck"
    sp = dict(VR.spec(rig), name=rig.name)
    ends = _ends(scene, rig)
    x0 = 0.5 * (ends[0] + ends[1])
    line = V.turn_line(sp)
    return VD._own(sp, rig.name, drive_models.make(kind, ""), {"size": (ends[0] - ends[1], ends[2], 3.0), "box": (x0 - line, 0.0)}, 1.0)


class _Pulls:
    """A trailer that pulls another one while the two stand: only where its coupling is counts."""

    def __init__(self, x: float):
        self.x = float(x)

    def hitch(self, _semi: bool = False) -> tuple:
        return self.x, 0.0

    def limits(self, _u=0.0):
        return D.Limits()


def uncouple(scene, c) -> None:
    """It stays where it stands, on its legs; its hoses are off. The pair stays, so a path can couple it again."""
    drive.still(scene)
    c.on = False
    rig = rig_of(scene, c.trailer)
    if rig is not None:
        set_legs(scene, rig, False)
    from . import combo_hoses
    combo_hoses.remove(scene, c)
    if not any(name == c.name for it in drive.items(scene) for _t, _w, name in events(it)):
        pairs(scene).remove(pairs(scene).find(c.name))


def remove(scene, c, legs: bool = True) -> None:
    from . import combo_hoses
    combo_hoses.remove(scene, c)
    rig = rig_of(scene, c.trailer) if c.trailer is not None else None
    if legs and rig is not None:
        set_legs(scene, rig, False)
    pairs(scene).remove(pairs(scene).find(c.name))


def legs_value(rig, up: bool) -> float | None:
    """What the joint of the landing legs stands at; None = it has none."""
    d = VR.spec(rig).get("legs") or {}
    if not d.get("way"):
        return None
    long = float(np.linalg.norm(d["way"]))
    return ((1.0 if up else 0.0) - float(d.get("now") or 0.0)) * long


def set_legs(scene, rig, up: bool) -> None:
    j, v = VR.joint(scene, rig, "legs"), legs_value(rig, up)
    if j is not None and v is not None and not j.follows:
        joints.set_value(j, v)


# ---------------------------------------------------------------------------------------- what a path does with a trailer

def extra(item) -> dict:
    try:
        return C.path_text(drive.read(item).extra.get("combo"))
    except ValueError:
        return {}


def set_extra(scene, item, d: dict) -> None:
    dr = drive.read(item)
    dr = replace(dr, extra=dict(dr.extra))
    dr.extra.pop("combo", None)
    if d:
        dr.extra["combo"] = d
    drive.write(scene, item, dr)


def events(item) -> list:
    """[(seconds or "END", "PICK" | "PUT", the pair's name)], in order."""
    return sorted((tuple(q) for q in extra(item).get("events") or ()), key=lambda q: math.inf if q[0] == "END" else q[0])


def _steps(scene) -> list:
    """The film's drives in the order they begin: [(step, its path)]."""
    from . import animation
    a = animation.active(scene)
    bs = sorted((b for b in a.blocks if b.enabled and b.kind == "DRIVE"), key=lambda b: b.start) if a is not None else ()
    return [(b, it) for b in bs for it in [drive.get(scene, b.drive)] if it is not None]


def _film(scene) -> list:
    """What happens to the trailers in the film, as time goes: [(seconds of the film, 0 let go | 1 coupled, number of its step, the pair)]. Where two paths
    go at the same time the moment counts, not which of them began first."""
    out = []
    for n, (b, it) in enumerate(_steps(scene)):
        for t, what, name in events(it):
            out.append((b.start + (b.duration if t == "END" else min(max(t, 0.0), b.duration)), int(what == C.PICK), n, name))
    return sorted(out)


def _state(scene, rows) -> dict:
    on = {c.name: c.on for c in living(scene)}
    for _t, picks, _n, name in rows:
        on[name] = bool(picks)
    return on


def coupled_at(scene, item, end: bool = False) -> dict:
    """{pair: is it coupled} where this path starts – or ends, but for what it does there itself – in the film. Not in the film: after all of it."""
    rows = _film(scene)
    n = next((n for n, (_b, it) in enumerate(_steps(scene)) if it == item), None)
    if n is None:
        return _state(scene, rows)
    b = _steps(scene)[n][0]
    t = b.start + (b.duration if end else 0.0)
    return _state(scene, [q for q in rows if q[0] < t - 1e-6 and (end or q[2] != n) or abs(q[0] - t) <= 1e-6 and q[2] < n])


def start_angles(scene, item) -> list | None:
    """How the train stands where this path starts: where the path before it left it."""
    own, last = extra(item).get("angles"), None
    for _b, it in _steps(scene):
        if it == item:
            break
        if it.thing == item.thing:
            last = it
    if last is not None:
        got = stretches(scene, last)
        if got and got[-1][3] is not None:
            return got[-1][3].angles[-1].tolist()
    if own is not None:
        return list(own)
    return [v for c in chain(scene, item.thing, coupled_at(scene, item)) for v in C.read(c.data)["angles"]] or None


def train(scene, item, fps: float = 25.0, track=None):
    """(the model, ``drive_trailer.Behind``, the pairs) of what this path pulls from its start on; None = nothing. ValueError in words."""
    ob = drive.thing_of(scene, item)
    cs = chain(scene, ob, coupled_at(scene, item)) if ob is not None else []
    if not cs:
        return None
    m = drive.model_of(item)
    if not hasattr(m, "hitch"):
        raise ValueError(f"'{drive.shown_name(ob)}' goes as something without a coupling: pick a truck or a car under Drives as")
    track = drive.track_of(scene, item, fps) if track is None else track
    qs = trailers(scene, cs)
    x = extra(item)
    return m, T.behind(m, track, qs, _fit(qs, start_angles(scene, item)), _hands(item, cs, qs), _lands(x, qs)), cs


def stretches(scene, item, fps: float = 25.0, track=None) -> list:
    """The path cut where a trailer is coupled or let go: [(first picture, last, the pairs that hang on, ``Behind`` or None)]. ValueError in words."""
    ob = drive.thing_of(scene, item)
    if ob is None:
        return []
    m = drive.model_of(item)
    track = drive.track_of(scene, item, fps) if track is None else track
    on, n, i, out = coupled_at(scene, item), len(track), 0, []
    left = {}                                                       # pair -> how it stands to what pulls it
    cs, own = chain(scene, ob, on), start_angles(scene, item)
    if cs and own:
        k = 0
        for c, q in zip(cs, trailers(scene, cs)):
            m_ = len(T.units(q))
            left[c.name], k = list(own[k:k + m_]), k + m_
    x = extra(item)
    for e, what, name in [*_frames(item, n, fps), (n - 1, "", "")]:
        cs = chain(scene, ob, on)
        if e > i:
            B = None
            if cs:
                if not hasattr(m, "hitch"):
                    raise ValueError(f"'{drive.shown_name(ob)}' goes as something without a coupling: pick a truck or a car under Drives as")
                qs, tr = trailers(scene, cs), _cut(track, i, e)
                ks = [len(T.units(q)) for q in qs]
                before = [v for c, k in zip(cs, ks) for v in (left.get(c.name, C.read(c.data)["angles"]) + [0.0, 0.0])[:k]]
                B = T.behind(m, tr, qs, before, _hands(item, cs, qs), _landing(x, qs, tr))
                k = 0
                for c, m_ in zip(cs, ks):
                    left[c.name], k = B.angles[-1][k:k + m_].tolist(), k + m_
            out.append((i, e, cs, B))
            i = e
        c = get(scene, name)
        if what == C.PICK and c is not None and c.puller == ob and c.trailer is not None and not on.get(name):
            on[name] = True
            G = _frame(rig_of(scene, c.trailer)) if rig_of(scene, c.trailer) is not None else np.eye(4)
            a = C.wrap(math.atan2(G[1, 0], G[0, 0]) - float(track.heading[e]))
            left[name] = [a if abs(a) < math.radians(80.0) else 0.0, 0.0]
        elif what == C.PUT and c is not None and c in cs:
            on[name] = False
    return out


def _frames(item, n: int, fps: float) -> list:
    """The events of a path of ``n`` pictures: [(picture, what, the pair)]."""
    return [(n - 1 if t == "END" else min(max(int(round(t * fps)), 0), n - 1), what, name) for t, what, name in events(item)]


def _landing(x: dict, qs, tr) -> list | None:
    return [q for q in _lands(x, qs) or () if tr.t[0] <= q[0] <= tr.t[-1] + 1e-6] or None


def _fit(qs, angles) -> list | None:
    n = sum(len(T.units(q)) for q in qs)
    return ([*angles] + [0.0] * n)[:n] if angles else None


def hand_rows(item, c) -> list:
    """The points of the steering by hand of one trailer on this path: [[s, degrees, crab degrees]]."""
    d = extra(item).get("hand")
    return C.points(d.get(c.name)) if isinstance(d, dict) else []


def set_hand(scene, item, c, rows) -> None:
    x = extra(item)
    d = {k: v for k, v in (x.get("hand") or {}).items() if k != c.name}
    if rows:
        d[c.name] = C.points(rows)
    x.pop("hand", None)
    set_extra(scene, item, {**x, **({"hand": d} if d else {})})


def _hands(item, cs, qs) -> list | None:
    out = [C.hand(hand_rows(item, c), q) if q.steering is not None and q.steering.handed else None for c, q in zip(cs, qs)]
    out = [h if h is None or not h.crab or q.steering.crab else replace(h, crab=()) for h, q in zip(out, qs)]
    return out if any(h is not None for h in out) else None


def _lands(x: dict, qs) -> list | None:
    n = sum(len(T.units(q)) for q in qs)
    return [(float(t), list(a)) for t, a in x.get("lands") or () if len(a) == n] or None


# -------------------------------------------------------------------------------------------------- Build: the train

def _cut(track, a: int, b: int):
    """The frames ``a`` … ``b`` of a track, as a track."""
    n = len(track)
    return replace(track, notes=[], **{f.name: getattr(track, f.name)[a:b + 1] for f in fields(track)
                                       if isinstance(getattr(track, f.name), np.ndarray) and getattr(track, f.name).shape[:1] == (n,)})


def bake_train(k, b, item, ob, track, f0: int) -> None:
    """The hook of the truck's drive, after its wheels: what hangs behind it is worked out when every drive of the film has its keys."""
    if len(track) and rig_of(k.scene, ob) is not None:
        k.__dict__.setdefault("combos_jobs", []).append((b, item, ob, track, f0))


def bake_trains(k) -> None:
    """The hook of ``drive.BAKED``: the trailers of the whole film, from event to event as time goes – one truck may bring a trailer while another, whose
    path began earlier, comes to fetch it."""
    from . import animation
    scene, jobs = k.scene, k.__dict__.pop("combos_jobs", [])
    mine = living(scene)
    if not mine or not jobs:
        return
    t0, fps, frames, todo = time.perf_counter(), animation.fps_of(k.anim), 0, []
    on = {c.name: c.on for c in mine}
    k.__dict__["combos_starts"] = sorted((f0, ob.name) for _b, _i, ob, _t, f0 in jobs)
    for job in jobs:
        _b, item, _ob, track, f0 = job
        done, n = [0], len(track)                                   # the picture its trailers have keys up to
        frames += n
        for r, (e, what, name) in enumerate([*_frames(item, n, fps), (n - 1, "", "")]):
            todo.append(((f0 + e, 0 if what == C.PUT else 1, f0, r), job, done, e, what, name))
    for _key_, (b, item, ob, track, f0), done, e, what, name in sorted(todo, key=lambda q: q[0]):
        label, n, i = animation.block_label(b), len(track), done[0]
        c = get(scene, name)
        cs = chain(scene, ob, on, mine)
        if cs and e > i:                                            # (coupled at its last picture: the next path takes it along)
            _run(k, item, ob, track, f0, i, e, cs, label, end=not what or e == n - 1)
        done[0] = max(e, i)
        if what == C.PICK:
            if c is None or c not in mine:
                k.warnings.append(f"'{label}': the trailer '{name}' it couples is gone")
            elif not on.get(name) and c.puller == ob:
                other = next((x for x in mine if x.trailer == c.trailer and x != c and on.get(x.name)), None)
                if other is not None:
                    k.warnings.append(f"'{label}': '{drive.shown_name(c.trailer)}' still hangs behind '{drive.shown_name(other.puller)}' then: it is not coupled")
                    continue
                _catch(k, c, ob, float(track.heading[e]), f0 + e, label)
                on[name] = True
                _legs(k, c, f0 + e, True, label, fps)
                _hoses(k, c, f0 + e, True)
        elif what == C.PUT and c is not None and c in cs:
            on[name] = False
            _legs(k, c, f0 + e, False, label, fps)
            _hoses(k, c, f0 + e, False)
    STATS.update(seconds=time.perf_counter() - t0, frames=frames)


def _keep_home(c) -> None:
    if not c.home:
        c.home = json.dumps([v for row in c.trailer.matrix_basis for v in row] + [c.trailer.rotation_mode])


def _hitch_way(k, ob, rig, frames) -> np.ndarray:
    G = VD._places(k, ob, rig, frames)
    return (G @ np.r_[np.array(coupling(rig)["at"], float), 1.0])[:, :3]


def _place_at(k, c, frame: int) -> np.ndarray:
    """The trailer's frame at one picture: from its keys, else where it stands."""
    rig = rig_of(k.scene, c.trailer)
    if c.trailer.name in k.okeys:
        return VD._places(k, c.trailer, rig, np.array([frame]))[0]
    return _frame(rig)


def _catch(k, c, ob, heading: float, frame: int, label: str) -> None:
    """Driven under it: the king pin slides into the fifth wheel. Too far beside it is said."""
    A = _hitch_way(k, ob, rig_of(k.scene, ob), np.array([frame]))[0]
    G = _place_at(k, c, frame)
    P = (G @ np.r_[np.array(hitch(rig_of(k.scene, c.trailer))["at"], float), 1.0])[:3]
    far = float(math.hypot(*(P - A)[:2]))
    if far > C.CATCH + 0.1:
        k.warnings.append(f"'{label}': the truck stops {D.length_text(far)} beside the king pin of '{c.name}': the trailer is pulled over. Press "
                          "Couple at the end again, it puts the path's end right")
    k.__dict__.setdefault("combos_off", {})[c.name] = P - A
    k.__dict__.setdefault("combos_angles", {})[c.name] = [C.wrap(math.atan2(G[1, 0], G[0, 0]) - heading), 0.0]


def _run(k, item, ob, track, f0: int, a: int, e: int, cs: list, label: str, end: bool) -> None:
    """The trailers ``cs`` behind the truck over the frames ``a`` … ``e`` of its drive (and while its body comes to rest after it)."""
    from . import animation, vessel_motion
    scene, fps = k.scene, animation.fps_of(k.anim)
    m = drive.model_of(item)
    if not hasattr(m, "hitch"):
        k.warnings.append(f"'{label}': '{drive.shown_name(ob)}' goes as something without a coupling, its trailer stays behind. Pick a truck or a car "
                          "under Drives as")
        return
    try:
        qs = trailers(scene, cs)
        for c in cs:
            why = why_not(scene, rig_of(scene, c.puller), rig_of(scene, c.trailer))
            if why:
                raise ValueError(why)
        kept = k.__dict__.setdefault("combos_angles", {})
        before = [v for c, q in zip(cs, qs) for v in ((list(kept[c.name]) if c.name in kept else C.read(c.data)["angles"]) + [0.0, 0.0])[:len(T.units(q))]]
        x = extra(item)
        if a == 0 and not any(c.name in kept for c in cs) and x.get("angles") and len(x["angles"]) == len(before):
            before = list(x["angles"])
        tr = _cut(track, a, e)
        hands = _hands(item, cs, qs)
        B = T.behind(m, tr, qs, before, hands, _landing(x, qs, tr))
    except ValueError as exc:
        k.warnings.append(f"'{label}': {exc}")
        return
    k.warnings += [f"'{label}': {t}" for t in B.notes]
    n = e - a + 1
    first = f0 + a
    more = max(int(k.okeys[ob.name][-1][0]) - (f0 + e), 0) if end and f0 + e >= f0 + len(track) - 1 else 0
    after = next((f for f, name in k.__dict__.get("combos_starts", ()) if name == ob.name and f > f0), None)       # (only while it comes to rest: its next path is
    more = more if after is None else min(more, max(after - 1 - (f0 + e), 0))                                      # not this one's, a trailer put down stays there)
    frames = np.arange(first, first + n + more)
    off = k.__dict__.setdefault("combos_off", {})
    pull, pull_rig = ob, rig_of(scene, ob)
    ang = 0
    with vessel_motion.at_rest(scene):
        for i, (c, q) in enumerate(zip(cs, qs)):
            rig = rig_of(scene, c.trailer)
            body, front = _body(q, B, i)
            sp, js = VR.spec(rig), VR.joints_of(scene, rig)
            pin = _hitch_way(k, pull, pull_rig, frames)
            if c.name in off:                                       # it was just driven under: the pin slides in
                w = np.clip(np.arange(len(frames)) / (0.6 * fps), 0.0, 1.0)
                pin = pin + off.pop(c.name)[None] * (1.0 - w * w * (3.0 - 2.0 * w))[:, None]
            at = np.array(hitch(rig)["at"], float)
            hold = lambda v: np.r_[v, np.repeat(v[-1:], more)]     # noqa: E731
            h = hold(np.asarray(B.tracks[body].heading, float))
            turn = hold(np.asarray(B.tracks[front].heading, float)) - h if front is not None else None
            ws = C.wheels_of(sp, RD.limits(js))
            ground = RD.fine(drive._ground(scene, item), _ways(ws, at, pin, h), max(abs(w.y) + w.w / 2 + w.r for w in ws) + 0.3, drive._climb(3.0))
            state = k.__dict__.setdefault("combos_ride", {}).get(c.name)
            state = state[1] if state is not None and first <= state[0] + 1 else None
            r = C.ride(pin, at, h, ws, ground, fps, turn, _pivot(q, at), state)
            k.combos_ride[c.name] = (int(frames[-1]), r.state)
            _keys(k, c, rig, r.place, frames, label)
            _joints(k, c, q, rig, sp, js, B.units[body], r, turn, first, n, more, label)
            _plate(k, pull, pull_rig, frames, r.place, first, n, label)
            m_ = len(T.units(q))
            kept[c.name] = [C.wrap(v) for v in B.angles[-1][ang:ang + m_].tolist()]
            ang += sum(1 for o in B.of if o == i)
            if r.gap.max() > 0.08:
                k.warnings.append(f"'{label}': a wheel of '{rig.name}' would have to go {D.length_text(float(r.gap.max()))} further up or down than it can "
                                  "there: the ground is too uneven for it")
            LAST[c.trailer.name] = (first, r)
            pull, pull_rig = c.trailer, rig
    k.last_key = max(k.last_key, f0 + e)


def _plate(k, pull, pull_rig, frames, place, first: int, n: int, label: str) -> None:
    """The fifth wheel's plate lies against the trailer: it rocks with it where the road bends up or down (task 0896b)."""
    j = VR.joint(k.scene, pull_rig, "plate")
    if j is None or j.follows:
        return
    up = np.einsum("nji,nj->ni", np.asarray(VD._places(k, pull, pull_rig, frames), float)[:, :3, :3], np.asarray(place, float)[:, :3, 2])      # the trailer's up, seen from the truck
    most = float((VR.spec(pull_rig).get("plate") or {}).get("most") or .26)
    drive.joint_keys(k, j, label, first, np.clip(np.arctan2(up[:, 0], up[:, 2]), -most, most)[:n])


def _ways(ws, at, pin, h) -> list:
    out = []
    for x in sorted({round(w.x, 3) for w in ws}):
        d = x - at[0]
        out.append((np.stack([pin[:, 0] + d * np.cos(h), pin[:, 1] + d * np.sin(h)], -1), pin[:, 2] - at[2]))
    return out


def _keys(k, c, rig, G, frames, label: str) -> None:
    """The trailer's top object at every frame."""
    ob = c.trailer
    first, last = int(frames[0]), int(frames[-1])
    driven = k.driven.setdefault(ob.name, [])
    if ob.name in k.okeys and not driven:
        k.warnings.append(f"'{label}': another step moves '{drive.shown_name(ob)}' too; the truck takes it along")
        k.okeys.pop(ob.name)
    _keep_home(c)
    P = drive._parent_world(ob)
    inv = np.linalg.inv(np.linalg.inv(np.array(logic.world(ob), float)) @ np.array(logic.world(rig.top), float) @ np.array(VR.frame(rig), float))
    rest = np.array(build.rest_basis(ob), float)
    rows = [Matrix(q) for q in drive._as_keyed(ob, rest, np.linalg.inv(P @ rest) @ G @ inv).tolist()]
    keys = k.okeys.setdefault(ob.name, [])
    keys[:] = [q for q in keys if q[0] < first]
    if not keys and first > 1:
        keys.append((1, rows[0] if c.on else k.place_now(ob), "CONSTANT", "AUTO"))      # (one that is fetched stands where it stands)
    keys += [(first + i, q, "LINEAR", "AUTO") for i, q in enumerate(rows)]
    keys[-1] = (last, rows[-1], "CONSTANT", "AUTO")
    driven.append((first, last, label, G[-1, :3, 3], G[-1, :2, 0]))


def _joints(k, c, q, rig, sp, js, unit, r, turn, first: int, n: int, more: int, label: str) -> None:
    """Its steering, drawbar, every wheel's height and turning."""
    full = n + more
    values = {f"{w}.travel": v for w, v in r.travel.items()}
    for w, v in r.travel.items():
        if f"{w}.travel" in js and not js[f"{w}.travel"].follows:
            RD._travel_keys(k, js[f"{w}.travel"], label, first, v, n, more)
    if unit.stands is not None and len(unit.stands) and "steer" in js and not js["steer"].follows:
        steer, crab = C.steering(unit, sp)
        steer, crab = (np.r_[v, np.repeat(v[-1:], more)] for v in (steer, crab))
        values["steer"] = steer
        drive.joint_keys(k, js["steer"], label, first, steer[:n])
        if "crab" in js:
            values["crab"] = crab
            drive.joint_keys(k, js["crab"], label, first, crab[:n])
    elif "steer" in js:                                             # held straight
        now = float(k.jstate.get(js["steer"].name, joints.get_value(js["steer"])))
        if abs(now) > 1e-6 and not js["steer"].follows:
            drive.joint_keys(k, js["steer"], label, first, np.zeros(n))
    if turn is not None and "dolly" in js:
        most = float((sp.get("dolly") or {}).get("most") or 2.0)
        dolly = np.clip(turn, -most, most)
        values.update(dolly=dolly)
        drive.joint_keys(k, js["dolly"], label, first, dolly[:n])
    plan = VD._plan(rig)
    for i, s, d in V.stations(sp):
        key = V.key(i, s, "roll")
        j = js.get(key)
        if j is None or j.follows:
            continue
        v = VL.rolled(r.place, plan, key, values, V.radius(d)) * VR.roll_sign(j) + k.jstate.get(j.name, 0.0)
        RD._travel_keys(k, j, label, first, v, n, more)
    assert full == len(r.place)


def _legs(k, c, frame: int, up: bool, label: str, fps: float) -> None:
    rig = rig_of(k.scene, c.trailer)
    j, v = VR.joint(k.scene, rig, "legs"), legs_value(rig, up)
    if j is None or v is None or j.follows:
        return
    now, n = float(k.jstate.get(j.name, joints.get_value(j))), max(int(C.LEGS_S * fps), 2)
    f = np.linspace(0.0, 1.0, n)
    drive.joint_keys(k, j, label, frame, now + (v - now) * f * f * (3.0 - 2.0 * f))
    k.last_key = max(k.last_key, frame + n)


def _hoses(k, c, frame: int, on: bool) -> None:
    from . import combo_hoses
    ob = combo_hoses.of(k.scene, c)
    if ob is None:
        return
    keys = k.vkeys.setdefault(ob.name, [(1, on, "CONSTANT", "AUTO")])
    keys[:] = [q for q in keys if q[0] < frame] or [(1, on, "CONSTANT", "AUTO")]
    keys.append((frame, not on, "CONSTANT", "AUTO"))


def cleared(scene) -> None:
    """Stop, or Build's own clear: every trailer stands where it stood."""
    for c in pairs(scene):
        if not c.home:
            continue
        try:
            v = json.loads(c.home)
            m, mode = Matrix(np.reshape([float(x) for x in v[:16]], (4, 4)).tolist()), str(v[16])
        except (ValueError, TypeError, IndexError):
            m, mode = None, ""
        if c.trailer is not None and m is not None:
            if mode:
                c.trailer.rotation_mode = mode
            c.trailer.matrix_basis = m
        c.home = ""
    _SEEN.clear()


def moves(scene) -> set:
    """For ``drive.MOVES``: what hangs behind is no ground either."""
    from . import ground_drag as GD
    from .combo_hoses import TAG
    obs = [c.trailer for c in living(scene)]
    return set(GD.members(scene, obs)) | {o.name for o in scene.objects if o.get(TAG)} if obs else set()


# ------------------------------------------------------------------------------------------------- handlers

_BUSY = [False]


@bpy.app.handlers.persistent
def _on_update(scene, _depsgraph=None) -> None:
    if _BUSY[0] or getattr(scene, "fresing", None) is None or not len(scene.fresing.combos):
        return
    from . import animation, combo_hoses, combo_live, live_made
    if combo_live.ACTIVE[0] is not None or live_made.undoing() or bpy.context.screen is not None and bpy.context.screen.is_animation_playing:
        return
    _BUSY[0] = True
    try:
        combo_hoses.seen(scene)
        if not animation.has_keys(scene):
            follow(scene)
    except (ReferenceError, ValueError, TypeError, np.linalg.LinAlgError) as exc:
        print("Fresing Render (trailer):", exc)
    finally:
        _BUSY[0] = False


@bpy.app.handlers.persistent
def _on_load(_d=None) -> None:
    for d in (_MADE, _ENDS, _SEEN, _AT, LAST):
        d.clear()
    from . import combo_live
    combo_live.ACTIVE[0] = None


def carry_over(scene, ob_old, ob_new) -> None:
    """A model update: the new object is coupled as the old one was."""
    for c in pairs(scene):
        if c.puller == ob_old:
            c.puller = ob_new
        if c.trailer == ob_old:
            c.trailer = ob_new


SCENE_PROPS = {"combos": CollectionProperty(type=FRCombo)}


# ------------------------------------------------------------------------------------- fetch it, back it in

def stands_at(scene, ob, rig=None) -> tuple:
    """(x, y, heading, angles) of what pulls where the last path of the film leaves it – or where it stands (``rig``: as in ``_model``)."""
    last = next((it for _b, it in reversed(_steps(scene)) if it.thing == ob), None)
    if last is None:
        rig = rig if rig is not None else rig_of(scene, ob)
        A, line = _frame(rig), V.turn_line(VR.spec(rig))
        p = A @ np.array([line, 0.0, 0.0, 1.0])
        return float(p[0]), float(p[1]), math.atan2(A[1, 0], A[0, 0]), [v for c in chain(scene, ob) for v in C.read(c.data)["angles"]]
    t = drive.track_of(scene, last)
    got = stretches(scene, last, 25.0)
    return float(t.x[-1]), float(t.y[-1]), float(t.heading[-1]), got[-1][3].angles[-1].tolist() if got and got[-1][3] is not None else []


def end_on(scene, _ob=None) -> dict:
    """{pair: is it coupled} when the film is over."""
    return _state(scene, _film(scene))


def _elsewhere(scene, trailer, puller, on: dict) -> str:
    """Why ``puller`` cannot take this trailer then; "" = it stands by itself."""
    c = next((c for c in living(scene) if c.trailer == trailer and c.puller != puller and on.get(c.name)), None)
    return f"'{drive.shown_name(trailer)}' hangs behind '{drive.shown_name(c.puller)}' then: uncouple it, or let that path put it down first" if c is not None else ""


def _new_path(scene, ob, d, extra_: dict):
    """A path of its own behind what the film has, as a step. -> (item, animation, step)."""
    at = [tuple(p) for p in d.pieces[0].points[:2]]
    item = drive.add(scene, ob, at, _frame(rig_of(scene, ob))[2, 3])
    old = drive.read(item)
    drive.write(scene, item, replace(old, pieces=d.pieces, made=d.made, extra={**old.extra, **({"combo": extra_} if extra_ else {})}))
    return (item, *drive.add_step(scene, item))


def back_in(scene, ob, dock=None, way=None):
    """The truck ``ob`` puts its trailer's rear at ``dock`` (x, y, the way out of it) or drives it along ``way``: a new path behind
    the film's last one, backwards. -> (item, words). RuntimeError in words when it cannot be; nothing was changed then."""
    from ..core import drive_back
    rig = rig_of(scene, ob)
    cs = chain(scene, ob, end_on(scene, ob)) if rig is not None else []
    if not cs:
        raise RuntimeError("Couple a trailer first: there is nothing to back in")
    if len(cs) > 1:
        raise RuntimeError("Two trailers cannot be backed in by themselves: uncouple the last one first")
    drive.still(scene)
    try:
        q = trailer_of(scene, cs[0])
        m = _model(scene, ob)
        x, y, h, angles = stands_at(scene, ob)
        angle = angles[0] if angles else 0.0
        got = drive_back.back_in(m, q, x, y, h, angle, dock=dock, way=way)
        if not got.ok and got.ahead:
            got = drive_back.back_in(m, q, x, y, h, angle, dock=dock, way=way, first=got.ahead)
    except ValueError as exc:
        raise RuntimeError(str(exc)) from exc
    if not got.ok:
        raise RuntimeError(got.why)
    extra_ = {"angles": [float(a) for a in got.angles], "lands": [[float(t), [float(a) for a in v]] for t, v in got.lands or ()]}
    item, _a, _b = _new_path(scene, ob, got.drive, extra_)
    return item, got.why


def fetch(scene, ob, trailer, ahead: float = 12.0):
    """The truck drives to the front of a standing trailer, backs under it and couples: one path. -> (item, pair)."""
    on = end_on(scene)
    got = _known(scene, trailer)
    why = _elsewhere(scene, got[0], ob, on) if got is not None else ""
    if why:
        raise RuntimeError(why)
    found: list = []

    def fits(a, b):
        if chain(scene, a.top, on):
            raise RuntimeError(f"'{a.name}' pulls a trailer already: uncouple that first")
        _train_fits(scene, a, b, alone=True)

    def way(a, b):
        B, sp = _frame(b), VR.spec(a)
        h = math.atan2(B[1, 0], B[0, 0])
        pin = (B @ np.r_[np.array(hitch(b)["at"], float), 1.0])[:2]
        e = np.array([math.cos(h), math.sin(h)])
        end = pin - e * (coupling(a)["at"][0] - V.turn_line(sp))
        x, y, _h, _angles = stands_at(scene, a.top, a)
        there = [(x, y), tuple(end + e * ahead)]
        d = D.drawn(VD.kind_of(a) or "truck", there, end_dir=tuple(e))
        back = D.drawn(d.kind, [there[-1], tuple(end)], start_dir=tuple(-e), end_dir=tuple(-e)).pieces[0]
        found.append(replace(d, pieces=[*d.pieces, replace(back, reverse=True)]))
    a, b = _both(scene, ob, trailer, fits, way)
    d = found[0]
    c = pair_for(scene, a.top, b.top)
    c.on = False
    item, _a, _b = _new_path(scene, a.top, d, {"events": [["END", C.PICK, c.name]]})
    if not any(x.on and x.trailer == b.top for x in living(scene)):      # (it hangs behind another truck when the film starts: its legs stay up)
        set_legs(scene, b, False)
    from . import combo_hoses
    combo_hoses.make(scene, c)
    return item, c


def pair_for(scene, puller, trailer):
    """The pair of these two, made (not coupled) when there is none."""
    c = next((c for c in living(scene) if c.trailer == trailer and c.puller == puller), None)
    if c is None:
        c = pairs(scene).add()
        c.name, c.puller, c.trailer, c.on = _free(scene, drive.shown_name(trailer)), puller, trailer, False
    return c


def at_end(scene, item, what: str, trailer=None) -> None:
    """What this path does with a trailer where it ends: "" nothing, PUT puts the last one down, PICK couples ``trailer``."""
    from . import combo_hoses
    x = extra(item)
    keep = [list(q) for q in events(item) if q[0] != "END"]
    x.pop("events", None)
    if what:
        on = coupled_at(scene, item)
        for _t, w, name in keep:
            on[name] = w == C.PICK
        cs = chain(scene, item.thing, on)
        if what == C.PUT:
            if not cs:
                raise RuntimeError("Nothing hangs behind it where this path ends")
            c = cs[-1]
        else:
            if trailer is None:
                raise RuntimeError("Click the trailer it is to pick up")
            got = _known(scene, trailer)
            why = _elsewhere(scene, got[0], item.thing, coupled_at(scene, item, end=True)) if got is not None else ""
            if why:
                raise RuntimeError(why)
            a, b = _both(scene, item.thing, trailer)
            c = pair_for(scene, a.top, b.top)
        if combo_hoses.of(scene, c) is None:
            combo_hoses.make(scene, c)
        keep.append(["END", what, c.name])
    set_extra(scene, item, {**x, **({"events": keep} if keep else {})})


def standing(scene, puller) -> list:
    """The trailers that fit this truck and hang behind nothing, the nearest first: [(object, metres from coupling to king pin)]."""
    from . import vehicles
    rig = rig_of(scene, puller)
    if rig is None or coupling(rig) is None:
        return []
    at = (_frame(rig) @ np.r_[np.array(coupling(rig)["at"], float), 1.0])[:3]
    out = []
    for ob, F, h in hitches(scene):
        if of_trailer(scene, ob) is not None and of_trailer(scene, ob).on or ob == puller:
            continue
        if C.meets(coupling(rig), h, "", ""):
            continue
        out.append((ob, float(np.linalg.norm(((F @ np.r_[np.array(h["at"], float), 1.0])[:3] - at)[:2]))))
    return sorted(out, key=lambda q: q[1])


def hitches(scene) -> list:
    """[(top object, its frame in the world, its hitch)] of every vehicle with a king pin or an eye, on its wheels or not yet."""
    from . import vehicles
    out = [(r.top, _frame(r), hitch(r)) for r in scene.fresing.vehicle_rigs if VR.is_made(r) and r.top is not None and hitch(r) is not None]
    have = {o.name for o, _f, _h in out}
    kinds = {"fifth_wheel": C.FIFTH, "ball": C.BALL, "drawbar": C.EYE}
    for ob in vehicles.vehicles(scene):
        if ob.name not in have:
            got = vehicles.SP.trait(vehicles.spec(ob), "hitch")
            if got is not None:
                out.append((ob, np.array(ob.matrix_world, float), {"kind": kinds[got[0]], "at": list(got[1])}))
    return out


def register() -> None:
    for kind in VD.KINDS:
        fns = drive.BAKE_HOOKS.setdefault(kind, [])
        if bake_train not in fns:
            fns.append(bake_train)
    from . import combo_room
    combo_room.register()
    for lst, fn in ((drive.CLEARED, cleared), (drive.MOVES, moves), (drive.BAKED, bake_trains), (bpy.app.handlers.depsgraph_update_post, _on_update), (bpy.app.handlers.load_post, _on_load)):
        if fn not in lst:
            lst.append(fn)


def unregister() -> None:
    from . import combo_room
    combo_room.unregister()
    for kind in VD.KINDS:
        if bake_train in drive.BAKE_HOOKS.get(kind, ()):
            drive.BAKE_HOOKS[kind].remove(bake_train)
    for lst, fn in ((drive.CLEARED, cleared), (drive.MOVES, moves), (drive.BAKED, bake_trains), (bpy.app.handlers.depsgraph_update_post, _on_update), (bpy.app.handlers.load_post, _on_load)):
        if fn in lst:
            lst.remove(fn)
    _on_load()
