"""Cranes on a ship's deck (task 0858b): 8 Lifting plan > Equipment > On deck. The sums: ``core/lifting_deck.py`` (angles,
no-go areas, Propose, the winch) and ``core/lifting_frame.py`` (an A-frame). For the next parts: ``tasks/0858/SETUP-API.md``.

* **Which vessel** a crane stands on is asked of the vessels (``on``), never kept a second time: ``vessel_sail`` says what goes
  along with whom (the user's own choice, else the hull under the crane's foot); with no vessel in the list the scene's one
  vessel is it. ``stand_on`` = the click that gives the crane to a vessel.
* **The slew range and the no-go areas** (``FRLiftCrane.use_range, range_*, areas``) are angles on that vessel: 0° to the stern,
  90° to starboard. ``areas_on`` remembers which vessel they were set on: on another one they mean something else, so the
  crane says so instead of judging. Nothing is blocked; the slew's line turns red and names what the boom points at.
* **An A-frame's payout joint** follows the tilt by a table (``write_payout``), so its hook moves right with scripts off.
* **A crane drawn in the ship's own model** (``adopt``): the joints are the ones set up there; the plan only gets their list.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import bpy
import numpy as np
from mathutils import Vector

from ..core import lifting_deck as D
from ..core import lifting_frame as F
from ..core import lifting_reach as LR
from ..core import lifting_ship as K
from ..core import units_text as ut
from . import build, joints, lifting, logic

OWNER = "lifting:payout"          # who writes the payout joint's table
OWN = "OWN"                       # the scene's one vessel, when no list of vessels is kept
GROUND = "GROUND"
ENV_TAG = "fr_env"                # surroundings.TAG
# what of the surroundings is never something a boom runs into
GROUND_ROLES = {"floor", "sea", "seabed", "stones", "soil", "floor_ways", "spray", "fast_spray", "hull_foam", "sea_cut", "photo_dome",
                "photo_ground", "root", "lights", "sky"}

_ON: dict = {}                    # crane name -> (key, On)


@dataclass(frozen=True)
class On:
    """What a crane stands on: ``key`` = a vessel's uid, ``OWN`` or ``GROUND``; ``bearing``: its angles on deck (None: its rig
    cannot be read); ``stern_yaw``: from her bow to her stern (rad, the world, as she was put), None on the ground."""
    key: str
    name: str
    stern_yaw: float | None
    bearing: object


def forget() -> None:
    _ON.clear()
    _BOW.clear()


def _ship_key(scene) -> tuple:
    """What decides which vessel lies where: cheap, asked at every redraw."""
    from . import vessel_motion as VM
    v = VM.settings(scene)
    out = [scene.fresing.background, VM.effective(scene), v.others, len(scene.objects), VM._bow(scene.fresing)]
    out += [(t.uid, t.ship) for t in v.belongs]
    out += [(m.uid, m.mode) for m in v.still]
    for sh in v.ships:
        out.append((sh.uid, sh.name, round(sh.bow_turn, 5), sh.m_root, tuple(round(x, 4) for x in sh.m_bow)))
    return tuple(out)


def on(scene, crane) -> On:
    """What the crane stands on, and how its angles read there (kept until the crane, a vessel or the list changes)."""
    leads = _ON.get("leads", ())
    key = (_ship_key(scene), _basis(crane.root), crane.item_path, crane.hold, crane.in_ship,
           (crane.deck.name, _basis(crane.deck)) if crane.deck is not None else "",
           tuple(_basis(bpy.data.objects.get(n)) for n in leads))
    got = _ON.get(crane.name)
    if got is not None and got[0] == key:
        return got[1]
    out = _on(scene, crane)
    from . import vessel_sail as VS
    fresh = tuple(r.name for r in VS._roots(scene).values() if any(
        sh.m_root == str(r.get(build.PROP_UID, r.name)) for sh in VS.ships(scene)))
    if fresh != leads:
        _ON.clear()
        _ON["leads"] = fresh
        key = key[:-1] + (tuple(_basis(bpy.data.objects.get(n)) for n in fresh),)
    _ON[crane.name] = (key, out)
    return out


def _basis(ob):
    return None if ob is None else tuple(round(x, 5) for row in ob.matrix_basis for x in row)


MODEL = "model:"                  # + the part id of the ship's model: the key of a vessel that is not in the list of vessels


def _model_key(root) -> str:
    return MODEL + str(root.get(build.PROP_UID, root.name))


def _on(scene, crane) -> On:
    from . import vessel_motion as VM
    from . import vessel_sail as VS
    key, name, yaw = GROUND, "the ground", None
    if crane.root is None:
        return On(key, name, None, None)
    ship = crane.root if crane.in_ship else (
        crane.deck if crane.deck is not None and crane.deck.name in scene.objects else None)
    if len(VS.ships(scene)):
        sh = VS.ship_of(scene, crane.root)
        if sh is not None:
            h = VS.hull(scene, sh)
            key, name, yaw = sh.uid, sh.name, None if h is None else h.psi + math.pi
    elif ship is not None:
        # one vessel, or no sea at all: the model it is drawn in, or was put down on (one deleted since: the ground)
        key, yaw = _model_key(ship), bow_of(scene, ship) + math.pi
        name = str(ship.get(build.PROP_NAME, ship.name))
    elif VM.hull(scene) is not None and not _ashore(scene, crane):
        key = OWN
        name = "the Vessel deck" if scene.fresing.background == "DECK" else "the vessel"
        yaw = math.radians(VM._bow(scene.fresing)) + math.pi
    return On(key, name, yaw, _bearing(crane, yaw))


def _ashore(scene, crane) -> bool:
    """The crane was put down beside the scene's one vessel: it stays still (Vessel motion's own list "Still")."""
    from . import vessel_motion as VM
    uid = crane.root.get(build.PROP_UID)
    return any(m.uid == uid and m.mode == "STILL" for m in VM.settings(scene).still)


_BOW: dict = {}                    # {(model, its cache, its objects): the bow's direction in the model's own space}


def bow_of(scene, root) -> float:
    """Where the bow of a ship's model points now (rad, the world), read from her shape: the narrower end, as the list of
    vessels reads it. Lying along the scene's x, as Weather & time > Bow counts, that setting (or what the sea read at the
    waterline) says which end it is."""
    from . import surroundings as SUR
    M = np.array(lifting._rest_matrix(root))[:3, :3]
    kids = [o for o in logic.descendants(root) if o.type == "MESH" and o.get(build.PROP_KIND) == "part"]
    k = (root.name, str(root.get("fr_cache", "")), len(kids))
    d = _BOW.get(k)
    if d is None:
        d = _BOW[k] = np.linalg.inv(M) @ _read_bow(scene, M, kids)
    w = M @ d
    psi = math.atan2(w[1], w[0])
    if abs(math.sin(psi)) < 0.5:
        env = SUR.root_object()
        known = getattr(scene.fresing.weather, "bow", "AUTO") != "AUTO" or (
            env is not None and env.get("fr_kind") in ("SEA", "DECK") and env.get(SUR.BOW_KEY) in (0.0, 180.0))
        if known and math.cos(psi) * math.cos(math.radians(SUR.bow_az(scene))) < 0.0:
            psi += math.pi
    return psi


def _read_bow(scene, M, parts) -> np.ndarray:
    """The bow's direction (the world, a unit vector) from the biggest parts no joint moves, seen from above."""
    from . import surroundings as SUR, vessel_sail as VS
    fixed = VS._fixed(scene, parts)
    size = {o.name: float(np.linalg.norm(np.array(o.dimensions, float)[:3])) for o in fixed}
    pts = []
    for ob in sorted(fixed, key=lambda o: -size[o.name])[:12]:
        co = np.empty(len(ob.data.vertices) * 3, np.float32)
        ob.data.vertices.foreach_get("co", co)
        mw = np.array(logic.world(ob), float)
        if len(co):
            pts.append((co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3])[:, :2])
    ring = SUR._convex_hull(np.concatenate(pts)) if pts else np.zeros((0, 2))
    if len(ring) < 3:
        return np.array([-1.0, 0.0, 0.0])
    axes = [math.atan2(M[1, i], M[0, i]) for i in range(2) if math.hypot(M[0, i], M[1, i]) > 0.9 * np.linalg.norm(M[:, i])]
    psi = VS.outline_box(ring, axes)[1]
    return np.array([math.cos(psi), math.sin(psi), 0.0])


def _bearing(crane, yaw):
    try:
        rig = lifting.rig_of(crane)
    except Exception:  # noqa: BLE001 - its file is gone or changed: said elsewhere
        return None
    if getattr(rig, "frame", False):
        d, sign = rig.out, 1.0
    else:
        pl = rig.plane({})
        d, sign = pl.ex, float(pl.sz)
    R = np.array(lifting._rest_matrix(crane.root))[:3, :3]
    return D.bearing(R @ d, yaw, sign)


# ---------------------------------------------------------------------------------------------------------------------
# where the boom points, and whether it may

def slewing(crane) -> K.Slewing:
    """The slew range and no-go areas typed for the crane (what cannot be read is left out: ``problems``)."""
    areas = tuple(K.Area(a.name, math.degrees(a.first), math.degrees(a.last)) for a in crane.areas
                  if abs(a.last - a.first) > 1e-6)
    first = last = None
    if crane.use_range and abs(crane.range_last - crane.range_first) > 1e-6:
        first, last = math.degrees(crane.range_first), math.degrees(crane.range_last)
    return K.Slewing(first, last, areas)


def has_limits(crane) -> bool:
    return bool(crane.use_range or len(crane.areas))


def moved_ship(scene, crane) -> str:
    """'' or why the range and the areas do not hold here: they were set on another vessel, or she is gone."""
    if not has_limits(crane) or not crane.areas_on:
        return ""
    from . import vessel_sail as VS
    key = on(scene, crane).key
    if crane.areas_on in _same(scene, key):
        return ""
    was = VS.ship(scene, crane.areas_on)
    root = VS._roots(scene).get(crane.areas_on[len(MODEL):]) if crane.areas_on.startswith(MODEL) else None
    what = f"on {was.name}" if was is not None else f"on {root.get(build.PROP_NAME, root.name)}" if root is not None else (
        "on the ground" if crane.areas_on == GROUND else "on another vessel")
    return f"The slew range and no-go areas were set {what}: propose them again, or press They hold here"


def _same(scene, key: str) -> set:
    """The keys of the same vessel: one of the list also as what she was before she got into it."""
    from . import vessel_motion as VM
    from . import vessel_sail as VS
    out = {key}
    sh = VS.ship(scene, key)
    if sh is not None:
        out |= {MODEL + t.uid for t in VM.settings(scene).belongs if t.ship == sh.uid}
        if sh.own:
            out.add(OWN)
    return out


def angle(scene, crane, value: float | None = None) -> float | None:
    """Where the boom points on deck (degrees, 0 = the stern) at a slew value (the file's degrees; None: now)."""
    b = on(scene, crane).bearing
    if b is None:
        return None
    rig = lifting.rig_of(crane)
    slew = rig.role.get("slew")
    if slew is None:
        return b.angle(0.0)
    if value is None:
        value = lifting.values(scene, crane).get(slew, 0.0)
    return b.angle(value)


def state(scene, crane, value: float | None = None) -> str:
    """'' or why the boom should not point there: "in no-go area House" / "outside its slew range"."""
    if not has_limits(crane) or moved_ship(scene, crane):
        return ""
    a = angle(scene, crane, value)
    if a is None or lifting.rig_of(crane).role.get("slew") is None:
        return ""
    return D.state_words(slewing(crane), a)


def _crane_of_joint(scene, name: str):
    """(crane, True) when the joint is a placed crane's slew joint, else None."""
    if lifting.SEP not in name:
        return None
    c = lifting.crane_named(scene, name.split(lifting.SEP)[0])
    if c is None or c.root is None or not has_limits(c):
        return None
    try:
        rig = lifting.rig_of(c)
    except LR.ReachError:
        return None
    return c if lifting.prefix(c) + str(rig.role.get("slew")) == name else None


def joint_state(scene, name: str) -> str:
    """For the joint's own row (4 Motion > Joints): ``state`` when it is a crane's slew joint."""
    c = _crane_of_joint(scene, name)
    return state(scene, c) if c is not None else ""


def joint_way(scene, name: str, a: float | None, b: float) -> str:
    """For a Move joint step: what the boom passes from ``a`` (rad; None: only its end counts) to ``b``."""
    c = _crane_of_joint(scene, name)
    if c is None or moved_ship(scene, c):
        return ""
    bear = on(scene, c).bearing
    if bear is None:
        return ""
    end = bear.angle(math.degrees(b))
    if a is None:
        got = D.state_words(slewing(c), end)
        return f"ends {got}" if got else ""
    return D.way_words(slewing(c), bear.angle(math.degrees(a)), end)


def words(scene, crane) -> str:
    """The line in Equipment: 'Points 34° – between the stern and starboard'; an A-frame: which way it tilts."""
    o = on(scene, crane)
    a = angle(scene, crane)
    if a is None:
        return ""
    if getattr(lifting.rig_of(crane), "frame", False):
        return f"Tilts out {D.side_words(a)}" if o.stern_yaw is not None else "Tilts out over its hinges"
    text = f"Boom at {ut.deg(D.turn(a))}"
    return text + (f", {D.side_words(a)}" if o.stern_yaw is not None else " from slew 0°")


# ---------------------------------------------------------------------------------------------------------------------
# changes

def _touch(scene) -> None:
    from . import lifting_zones
    lifting_zones.changed(scene)


def area_typed(scene, item) -> None:
    """A range or an area was typed: it holds on the vessel the crane stands on now (when nothing was set before)."""
    c = _crane_of_item(scene, item)
    if c is not None and c.root is not None and not c.areas_on:
        c.areas_on = on(scene, c).key
    _touch(scene)


def _crane_of_item(scene, item):
    if isinstance(item, bpy.types.PropertyGroup) and hasattr(item, "areas"):
        return item
    try:
        path = item.path_from_id()
        i = int(path.split("cranes[")[1].split("]")[0])
        return lifting.plan(scene).cranes[i]
    except (ValueError, IndexError, AttributeError):
        return None


def add_area(scene, crane, name: str = "", first: float = 0.0, last: float = 30.0):
    """A no-go area (degrees on deck)."""
    if not has_limits(crane):
        crane.areas_on = on(scene, crane).key
    a = crane.areas.add()
    a.name = name or f"No-go area {len(crane.areas)}"
    a["first"], a["last"] = math.radians(first), math.radians(last)
    _touch(scene)
    return a


def they_hold(scene, crane) -> None:
    crane.areas_on = on(scene, crane).key
    _touch(scene)


def _reach_m(rig) -> float:
    """How far the boom's head can come from the slew axis, lying down with everything out (m)."""
    pl = rig.plane({})
    e = rig.limits(rig.role["tele"])[1] if "tele" in rig.role else 0.0
    return float(abs(pl.P1[0]) + np.linalg.norm(pl.P2 - pl.P1) + np.linalg.norm(pl.V0 + e * pl.w)) / 1000.0


def _name_groups(scene, roots) -> dict:
    """{object name: (group key, shown name)} of the models' parts: the sub-assembly nearest the model's top that is one of
    several there ("HOUSE", "MAST"), so a house of 300 parts is one thing."""
    tree = logic.cached_tree(scene)
    out = {}
    for root in roots:
        top = root
        while True:
            kids = tree.children(top)
            if len(kids) == 1 and kids[0].type != "MESH":
                top = kids[0]
                continue
            break
        for k in kids:
            name = str(k.get(build.PROP_NAME, k.name))
            for o in [k] + list(tree.descendants(k)):
                out[o.name] = (k.name, name)
    return out


def _triangles(ob) -> np.ndarray:
    me = ob.data
    me.calc_loop_triangles()
    n = len(me.loop_triangles)
    if not n:
        return np.zeros((0, 3, 3))
    t = np.empty(n * 3, np.int32)
    me.loop_triangles.foreach_get("vertices", t)
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    M = np.array(logic.world(ob), float)
    co = co.reshape(-1, 3).astype(float) @ M[:3, :3].T + M[:3, 3]
    return co[t].reshape(-1, 3, 3)


def own_names(scene, crane) -> set:
    return {o.name for o in lifting.crane_objects(scene, crane)}


def _other_crane(scene, c) -> tuple[list, set]:
    """(what of another crane keeps its place: its foot and what turns on it, without its boom; all its names)."""
    from . import lifting_zones as LZ
    objs = lifting.crane_objects(scene, c)
    names = {o.name for o in objs}
    try:
        rig = lifting.rig_of(c)
        role = rig.role.get("hoist") if getattr(rig, "frame", False) else rig.role["luff"]
    except LR.ReachError:
        return [o for o in objs if o.type == "MESH"], names
    pre, stay = lifting.prefix(c), []
    for o in objs:
        if o.type != "MESH" or not LZ._visible(o) or "ROPE" in str(o.get(build.PROP_NAME, o.name)).upper():
            continue
        j = LZ.carrier_joint(scene, o)
        n = j.name[len(pre):] if j is not None and j.name.startswith(pre) else None
        if n in rig.by and role in rig.chain(n):
            continue
        stay.append(o)
    return stay, names


def _tilts(scene, c, objs) -> list | None:
    """An A-frame's tilting parts where they stand at both ends of its tilt and half way (triangles, world); None: it is no
    A-frame."""
    from . import lifting_zones as LZ
    rig = lifting.rig_of(c)
    if not getattr(rig, "frame", False):
        return None
    tilt, vals = rig.role["tilt"], lifting.values(scene, c)
    lim = rig.by[tilt].get("limits")
    if not lim:
        return []
    name = lifting.prefix(c) + tilt
    R = np.array(logic.world(c.root))
    mm = np.diag([1000.0, 1000.0, 1000.0, 1.0])
    back = np.linalg.inv(rig.motion(tilt, vals))
    moving = [_triangles(x) for x in objs if getattr(LZ.carrier_joint(scene, x), "name", "") == name]
    out = []
    for v in (lim[0], 0.5 * (lim[0] + lim[1]), lim[1]):
        A = R @ np.linalg.inv(mm) @ rig.motion(tilt, {**vals, tilt: float(v)}) @ back @ mm @ np.linalg.inv(R)
        out += [t @ A[:3, :3].T + A[:3, 3] for t in moving]
    return out


def propose(scene, crane) -> dict:
    """No-go areas from what stands within the boom's reach and higher than its foot, on the same vessel (on the ground:
    everything shown). They take the place of the areas there. {"areas": n, "among": [names], "reach": m}; ValueError in words."""
    from . import lifting_zones as LZ
    from . import vessel_motion as VM
    from . import vessel_sail as VS
    rig = lifting.rig_of(crane)
    if rig.role.get("slew") is None:
        raise ValueError(f"{crane.name} does not slew: it has no slew range or no-go areas")
    o = on(scene, crane)
    who = VS.assign(scene) if len(VS.ships(scene)) else {}
    skip = own_names(scene, crane)
    for ld in lifting.plan(scene).loads:
        skip |= {p.name for p in lifting.load_parts(ld)}
    things: dict = {}
    with VM.at_rest(scene):
        vals = lifting.values(scene, crane)
        c0 = lifting.to_world(crane, rig.slew_centre(vals))
        foot = lifting.to_world(crane, rig.point(rig.role["luff"], vals))
        foot = np.array([c0[0], c0[1], foot[2]])
        reach = _reach_m(rig)
        others = []
        for c in lifting.plan(scene).cranes:
            if c.name == crane.name or c.root is None:
                continue
            stay, names = _other_crane(scene, c)
            skip |= names
            if on(scene, c).key == o.key and stay:
                others.append((c.name, stay, _tilts(scene, c, stay)))
        groups = _name_groups(scene, build.model_roots(scene))
        lo, hi = foot[:2] - reach, foot[:2] + reach
        for ob in scene.objects:
            if ob.type != "MESH" or ob.name in skip or not LZ._visible(ob) or _drawn(ob) or \
                    ob.get(ENV_TAG) in GROUND_ROLES or ob.get(LZ.RIGGING_TAG) is not None or not len(ob.data.polygons):
                continue
            if who and VS._above(ob, who) != o.key and o.key != GROUND:
                continue
            b = np.array([logic.world(ob) @ Vector(v) for v in ob.bound_box])
            if b[:, 2].max() <= foot[2] or np.any(b[:, :2].max(axis=0) < lo) or np.any(b[:, :2].min(axis=0) > hi):
                continue
            k, name = groups.get(ob.name, (ob.name, _env_name(ob)))
            things.setdefault((k, name), []).append(_triangles(ob))
        areas, among = D.propose(foot, o.stern_yaw, reach, [(n, np.concatenate(t)) for (_k, n), t in things.items()],
                            zero_yaw=_zero_yaw(crane, rig), inner=_own_place(rig))
        for name, objs, tilts in others:
            tri = np.concatenate([_triangles(x) for x in objs])
            low = foot.copy()
            if tilts is None:                              # (a crane beside this one: its foot counts at any height)
                low[2] = float(tri[:, :, 2].min()) - 1.0
            else:                                          # (an A-frame: all the way it tilts; its winch is low)
                tri = np.concatenate([tri] + tilts)
            got, a1 = D.propose(low, o.stern_yaw, reach, [(name, tri)], zero_yaw=_zero_yaw(crane, rig))
            areas, among = areas + got, among + a1
    areas.sort(key=lambda a: a.first)
    crane.areas.clear()
    crane.areas_on = o.key
    for a in areas:
        it = crane.areas.add()
        it.name = a.name
        it["first"], it["last"] = math.radians(D.turn(a.first)), math.radians(D.turn(a.last))
    _touch(scene)
    return {"areas": len(areas), "among": among, "reach": reach}


def _own_place(rig) -> float:
    """What stands nearer than this (m) is the crane's own foot, drawn with the ship: the pedestal under the bearing."""
    return max(1.0, abs(float(rig.plane({}).P1[0])) / 1000.0)


def _zero_yaw(crane, rig) -> float:
    """On the ground: 0° is where the boom points with the slew at 0 (rad, the world)."""
    d = np.array(lifting._rest_matrix(crane.root))[:3, :3] @ rig.plane({}).ex
    return math.atan2(d[1], d[0])


def _drawn(ob) -> bool:
    """What the app makes for itself (a rope on a drum, cable shapes, terrain, roads): no thing on deck to keep clear of."""
    return (ob.name.startswith("FR ") and ob.get(ENV_TAG) is None and ob.get(build.PROP_KIND) != "part"
            and ob.get("fr_prop") is None)


def _env_name(ob) -> str:
    if ob.get(ENV_TAG) is not None:
        return "The ship" if "deck" in ob.name.lower() else ob.name.replace("FR ", "", 1)
    return str(ob.get(build.PROP_NAME, ob.name))


# ---------------------------------------------------------------------------------------------------------------------
# Stands on

def stand_on(scene, crane, ob=None) -> str:
    """The crane stands on what ``ob`` belongs to (the thing clicked; None: the ground or the sea): the vessel ``ob`` goes along
    with, else ashore. The place itself is the caller's. Returns the sentence about it."""
    from . import surroundings as SUR
    from . import vessel_motion as VM
    from . import vessel_sail as VS
    if crane.in_ship:
        return f"{crane.name} is part of {on(scene, crane).name}."
    if len(VS.ships(scene)):
        sh = VS.ship_of(scene, ob) if ob is not None else None
        VS.give(scene, [crane.root], sh.uid if sh is not None else VS.ASHORE)
        VM.changed(scene)
    elif VM.hull(scene) is not None:
        _stand_still(scene, crane, ob is None or ob.get(SUR.TAG) in SUR.SEA_ROLES)
    root = build.model_root_of(ob) if ob is not None else None
    if root is not None and (root.get("fr_lifting") or lifting.item_at(lifting.path_of(crane)).data.get("stands_on") != "vessel"):
        root = None                                          # another crane, or a crane made for the ground
    crane.deck = root
    forget()
    o = on(scene, crane)
    if o.key == GROUND:
        return f"{crane.name} stands on the ground."
    if not len(VS.ships(scene)) and VM.hull(scene) is None:
        return f"{crane.name} stands on {o.name}. It moves with her when a sea is on (5 Scene & Render)."
    return f"{crane.name} stands on {o.name} and moves with her."


def _stand_still(scene, crane, ashore: bool) -> None:
    """Beside the scene's one vessel the crane does not go along with her: it gets Vessel motion's mark "Still"; back on her
    deck the mark goes."""
    from . import vessel_motion as VM
    was = _ashore(scene, crane)
    if ashore and not was:
        VM.add_marks(scene, [crane.root], "STILL")
    elif was and not ashore:
        still = VM.settings(scene).still
        uid = crane.root.get(build.PROP_UID)
        still.remove(next(i for i, m in enumerate(still) if m.uid == uid))
        VM.changed(scene)


# ---------------------------------------------------------------------------------------------------------------------
# the A-frame's payout

def write_payout(scene, name: str, tilt: str, rig) -> None:
    """The payout joint ``name`` follows the joint ``tilt`` by the rig's table (``FrameRig.payout_table``)."""
    j = joints.find(scene, name)
    if j is None:
        return
    x, y = rig.payout_table()
    joints.set_table(scene, j, tilt, np.radians(x), np.asarray(y) / 1000.0, OWNER)


def rig_payout(scene, crane) -> None:
    """A placed A-frame's payout as its tick Hold the hook's height says."""
    rig = lifting.rig_of(crane)
    if getattr(rig, "frame", False) and rig.payout_joint:
        p = lifting.prefix(crane)
        write_payout(scene, p + rig.payout_joint, p + rig.role["tilt"], rig)


def hold_changed(scene, crane) -> None:
    if crane.root is None:
        return
    try:
        rig_payout(scene, crane)
    except (LR.ReachError, RuntimeError) as exc:
        lifting.say(scene, str(exc), "equip", warn=True)
        return
    lifting.moved(scene, crane)
    _touch(scene)


# ---------------------------------------------------------------------------------------------------------------------
# the winch's numbers

def fill_winch(w, data: dict) -> None:
    """The panel's fields from a crane's file; what the file does not say stays "not known"."""
    n = D.winch_numbers(data)
    w["speed"], w["accel"] = n["speed"] or 0.0, n["accel"] or 0.0
    w["delay_known"], w["delay"] = n["delay"] is not None, n["delay"] or 0.0
    w.modes = set(n["modes"])
    w["off_lead"], w["side_lead"] = math.radians(n["off_lead"] or 0.0), math.radians(n["side_lead"] or 0.0)
    for key, k in PASSIVE.items():                       # task 0858d: its passive unit
        w[key] = n["passive"][k] or 0.0


PASSIVE = {"unit_stroke": "stroke", "unit_period": "period", "unit_min": "load_min", "unit_max": "load_max"}


def _r(v: float, d: int = 4):
    return round(float(v), d)


def winch_of(crane) -> K.Winch:
    """The hoist winch for ``core/lifting_ship.py``: numbers not entered are None."""
    from . import lifting_rope
    w = crane.winch
    falls = lifting_rope.falls_of(lifting.item_at(lifting.path_of(crane)).data)
    return K.Winch(_r(w.speed) or None, _r(w.accel) or None, _r(w.delay) if w.delay_known else None, falls)


def leads_of(crane) -> tuple:
    """(off-lead, side-lead) limits in degrees, None = not known."""
    w = crane.winch
    return (_r(math.degrees(w.off_lead), 3) or None, _r(math.degrees(w.side_lead), 3) or None)


def unknown(w, falls=1) -> str:
    """What of a ``FRCraneWinch`` is not entered ('' = all there)."""
    return D.unknown_words(w.speed or None, w.accel or None, w.delay if w.delay_known else None, falls,
                           w.off_lead or None, w.side_lead or None)


def winch_file(w, lead=None, hold=None) -> tuple[dict, dict]:
    """(the file's ``winch`` table, the limits it adds) from the panel's fields."""
    block = D.winch_block(_r(w.speed) or None, _r(w.accel) or None, _r(w.delay) if w.delay_known else None, w.modes, lead, hold,
                          {k: _r(getattr(w, key)) for key, k in PASSIVE.items()})
    lim = {}
    for k in ("off_lead", "side_lead"):
        v = _r(math.degrees(getattr(w, k)), 3)
        if v:
            lim[k] = v
    return block, lim


# ---------------------------------------------------------------------------------------------------------------------
# a crane drawn in the ship's own model

FOOT_GAP = 0.003                   # m: a standing part this near to a moving one is what it stands on or hinges in


def _assembly_of(root, moving, others) -> set:
    """The names of the parts in the smallest sub-assembly that holds every moving part – empty when that is the ship, when it
    holds another crane too, or when it is mostly other things (deck equipment in one folder)."""
    def above(ob):
        way = []
        while ob is not None and ob != root:
            ob = build.logical_parent(ob)
            if ob is not None and ob != root:
                way.append(ob)
        return way
    moving = [o for o in moving if o.get(build.PROP_KIND) == "part"]
    ways = [above(o) for o in moving]
    if not ways:
        return set()
    names = set.intersection(*({o.name for o in w} for w in ways))
    top = next((o for o in ways[0] if o.name in names), None)
    if top is None:
        return set()
    inside = {o.name for o in logic.descendants(top) if o.type == "MESH" and o.get(build.PROP_KIND) == "part"}
    return inside if not inside & others and len(inside) <= 3 * len(moving) else set()


def read_foot(scene, crane) -> None:
    """The parts a crane of the ship's own model stands on or hinges in (``FRLiftCrane.foot``): the standing parts of its own
    sub-assembly, and the ship's that touch its moving ones in the CAD pose – the pedestal, the hinge and cylinder feet, the
    winch's frame. They belong to the crane: its clearance is not measured to them. A part bigger than the crane (a hull drawn in one piece with the pedestal) stays the
    ship's."""
    from . import clash
    from ..core import clash_pairs as CP
    crane.foot.clear()
    if crane.root is None:
        return
    with joints.cad_pose(scene):
        lifting._update()
        mine = {o.name: o for o in lifting.crane_objects(scene, crane)}
        rope = {r.obj.name for r in crane.rope_objects if r.obj is not None}
        taken = set(mine)
        for c in lifting.plan(scene).cranes:
            if c.in_ship and c.name != crane.name:
                taken |= {o.name for o in lifting.crane_objects(scene, c)}

        def box(ob):
            w = np.array([logic.world(ob) @ Vector(c) for c in ob.bound_box])
            return w.min(axis=0), w.max(axis=0)
        parts = [(o, *box(o)) for o in mine.values() if o.type == "MESH" and o.name not in rope and len(o.data.polygons)]
        if not parts:
            return
        lo, hi = np.min([p[1] for p in parts], axis=0), np.max([p[2] for p in parts], axis=0)
        size, meshes, found = float(np.linalg.norm(hi - lo)), {}, []

        def mesh(ob):
            if ob.data.name not in meshes:
                meshes[ob.data.name] = CP.Mesh(*clash._mesh_arrays(ob.data))
            return meshes[ob.data.name]
        whole = _assembly_of(crane.root, [o for o, _a, _b in parts], taken - set(mine))
        for ob in logic.descendants(crane.root):
            if ob.type != "MESH" or ob.name in taken or ob.get(build.PROP_KIND) != "part" or not len(ob.data.polygons):
                continue
            if ob.name in whole:
                found.append(ob)
                continue
            a, b = box(ob)
            if np.any(a > hi + FOOT_GAP) or np.any(b < lo - FOOT_GAP) or np.linalg.norm(b - a) > size:
                continue
            for o, c, d in parts:
                if np.any(a > d + FOOT_GAP) or np.any(b < c - FOOT_GAP):
                    continue
                rel = np.linalg.inv(np.array(logic.world(o), float)) @ np.array(logic.world(ob), float)
                k = float(np.linalg.norm(rel[:3, 0]))
                if abs(k - 1.0) > 1e-3 or CP.separation(mesh(o), mesh(ob), rel, FOOT_GAP) > FOOT_GAP:
                    continue
                depth, gap = CP.narrow(mesh(o), mesh(ob), rel, near=FOOT_GAP)[:2]
                if depth > 0.0 or gap <= FOOT_GAP:
                    found.append(ob)
                    break
    for ob in found:
        crane.foot.add().obj = ob


def adopt(scene, path: str, name: str = "", *, picked=None):
    """"This is a crane of this vessel": the crane just set up in the ship's model (its file at ``path``) goes into the plan with
    the joints it has. Its joints, cylinders and poses get the crane's name in front, as a placed crane's have. The crane item."""
    from . import cylinders, lifting_rig_out, setup_crane as SC
    item = lifting.item_at(path)
    if not item.ok:
        raise RuntimeError(item.problems[0])
    root = picked[0] if picked else SC.model_root(scene)
    if root is None:
        raise RuntimeError("The ship's model is gone")
    if root.get("fr_lifting"):
        raise RuntimeError("This model is a crane placed from the library, not a vessel")
    name = lifting.unique_name(scene, name or item.name)
    p = name + lifting.SEP
    data = item.data
    block = [picked[1]] if picked else SC.objects_of(scene, (data["rig"].get("hook") or {}).get("assembly", ""), many_ok=True)[0]
    with joints.cad_pose(scene):
        lifting._update()
        if block:
            R = np.array(root.matrix_world)
            block[0]["fr_lift_cad"] = (np.linalg.inv(R) @ np.array(logic.world(block[0]))).ravel().tolist()
    own = [j["name"] for j in data["rig"]["joints"]]
    for n in own:
        j = joints.find(scene, n)
        if j is not None:
            j.name = p + n
    for c in data["rig"].get("cylinders") or []:
        cy = cylinders.find(scene, c["name"])
        if cy is not None:
            cy.name = p + c["name"]
    poses = {q["name"] for q in data["rig"].get("poses") or []}
    for q in scene.fresing.poses:
        if q.name in poses:
            q.name = p + q.name
    L = lifting.plan(scene)
    c = L.cranes.add()
    c.name, c.item_path, c.item_name, c.root, c.in_ship = name, item.path or item.folder, item.name, root, True
    lifting.keep_file_marks(c, item)
    c.pose = ""
    L.crane_index = len(L.cranes) - 1
    read_foot(scene, c)
    rig_payout(scene, c)
    if not picked:
        lifting_rig_out.clear_setup(SC.settings(scene))
    lifting.forget()
    forget()
    lifting._update()
    if ((data.get("reeving") or {}).get("drum") or {}).get("own"):   # its drum was picked: the rope runs from there. (Without
        from . import lifting_rope                                   # one the app would draw a drum of its own on the ship.)
        try:
            lifting_rope.reeve(scene, lifting.crane_named(scene, name))
        except Exception as exc:  # noqa: BLE001 - the crane works without a drawn rope; Reeve the rope says why
            print("Fresing Render (lifting): no rope drawn:", exc)
    return lifting.crane_named(scene, name)


def let_go(scene, crane) -> dict:
    """Remove for a crane drawn in the ship's model: the plan forgets it, its joints and poses lose the crane's name in front;
    every part of the ship stays."""
    from . import animation, cylinders, lifting_multi, lifting_rig, lifting_rope, winch_sea
    gone = {"cables": 0, "tracks": 0, "cylinders": 0, "poses": 0, "joints": 0, "objects": 0, "animations": 0}
    if animation.has_keys(scene):
        animation.clear_keys(scene)
    winch_sea.let_go(scene, crane)                                  # (its hoist joint stays: without the winch's curve)
    gone["animations"] = lifting._remove_lift_paths(scene, crane)
    with lifting.on_still_sea(scene):
        lifting_rig.on_crane_removed(scene, crane)
    lifting_multi.crane_removed(scene, crane)
    if len(crane.rope_objects):
        gone["objects"] = lifting_rope.unreeve(scene, crane)
    p, name = lifting.prefix(crane), crane.name
    s = scene.fresing
    for n in [j.name for j in s.joints if j.name.startswith(p)]:
        joints.find(scene, n).name = joints.unique_name(scene, n[len(p):])
    for n in [c.name for c in s.cylinders if c.name.startswith(p)]:
        cylinders.find(scene, n).name = cylinders.unique_name(scene, n[len(p):])
    for q in s.poses:
        if q.name.startswith(p):
            q.name = q.name[len(p):]
    L = lifting.plan(scene)
    L.cranes.remove(next(i for i, c in enumerate(L.cranes) if c.name == name))
    L.crane_index = max(0, min(L.crane_index, len(L.cranes) - 1))
    lifting.forget()
    forget()
    lifting._update()
    return gone


# ---------------------------------------------------------------------------------------------------------------------
# drawing

def view(scene, crane, vals=None) -> dict | None:
    """The range and areas seen from above for the 3D view and the plan sheet: world outlines (x, y), the boom's line, the
    angles' words; None when there is nothing to draw."""
    if not has_limits(crane) or moved_ship(scene, crane):
        return None
    rig = lifting.rig_of(crane)
    if rig.role.get("slew") is None:
        return None
    o = on(scene, crane)
    if o.bearing is None:
        return None
    vals = vals if vals is not None else lifting.values(scene, crane)
    c = lifting.to_world(crane, rig.slew_centre(vals))
    foot = lifting.to_world(crane, rig.point(rig.role["luff"], vals))
    a = o.bearing.angle(float(vals.get(rig.role["slew"], 0.0)))
    # the direction of 0° in the world now, from where the boom points (the ship may lie another way by now)
    pl = rig.plane({})
    d = rig.transforms(rig.role["slew"], vals)[0] @ pl.ex
    d = np.array(crane.root.matrix_world)[:3, :3] @ d
    yaw = math.atan2(d[1], d[0]) - math.radians(a)
    r = _reach_m(rig)
    s = slewing(crane)
    out = {"centre": (float(c[0]), float(c[1])), "z": float(foot[2]), "radius": r, "areas": [], "range": None,
           "boom": [(float(c[0]), float(c[1])), (float(c[0] + r * math.cos(math.radians(a) + yaw)),
                                                  float(c[1] + r * math.sin(math.radians(a) + yaw)))],
           "blocked": bool(D.state_words(s, a)), "ship": o.stern_yaw is not None, "zero": yaw}
    for x in s.areas:
        out["areas"].append({"name": x.name, "first": D.turn(x.first), "last": D.turn(x.last),
                             "outline": D.sector(c, yaw, x.first, x.last, r)})
    rest = D.outside(s)
    if rest is not None:
        out["range"] = {"first": D.turn(s.first), "last": D.turn(s.last), "outline": D.sector(c, yaw, *rest, r)}
    return out


def key(crane) -> tuple:
    """What of these settings the live readout and drawing hang on."""
    return (round(crane.hs, 4), crane.hold, crane.tilting, crane.use_range, round(crane.range_first, 5),
            round(crane.range_last, 5), tuple((a.name, round(a.first, 5), round(a.last, 5)) for a in crane.areas),
            crane.areas_on)
