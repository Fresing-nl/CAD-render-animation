"""Vessels that sail (task 0839b): several in one scene, each on its own line. How to use it from another module:
``tasks/0839/SCENE-API.md``.

* **The list** ``scene.fresing.vessel.ships`` (``props.FRShip``). Empty: one vessel that lies where it is, exactly as
  before (``vessel_motion.py`` alone; nothing here runs). With vessels in it ``vessel_motion`` asks this module what
  moves with what (``layout``) and to keep the rigs (``sync``).
* **What goes with whom** (``assign``): the user's own choice first (``belongs``: a model by its part id, any other
  object by its property ``fr_goes_with``), then a thing that stands on a vessel's hull where the vessels lie before the
  animation goes along with it, then ``others`` (stands still, or goes with the nearest vessel).
* **A rig per vessel**, small empties in "FR Vessel motion": the vessel's place, heave, heading, roll and pitch on one
  empty, what turns it about its own pivot on a second. Still / Level parts and loads on a hook need parts of that
  motion taken out again: short chains of empties that carry the SAME numbers with the other sign (``ROLES``).
* **Before Build** every vessel lies at its placed spot and moves on the waves there (sines on drivers, as before).
  **Build** (``bake``) keys the rig along the line: her way from ``core.vessel_track``, her motion on the waves she
  meets from ``core.vessel_motion.ride_trip``, thinned to 1 mm / 0.01° (``core.thin_keys``). Nothing runs in Python
  while it plays. After the camera has its keys, vessels far from it get the motion of the waves drawn there only
  (``refine``). Clear keys / Stop: every vessel lies at its placed spot again (``after_clear``).
* What is kept in the project are the vessels, their lines and the choices; rigs, keys and measures are worked out.
"""

from __future__ import annotations

import functools
import hashlib
import json
import math
import uuid
from dataclasses import dataclass

import bpy
import numpy as np
from mathutils import Matrix, Vector

from ..core import vessel_motion as core
from ..core import vessel_track as track_core
from ..core.thin_keys import thin
from . import live_made
from . import vessel_motion as VM

SHIP = "fr_goes_with"                   # on a prop, a box or any object the user gave to a vessel: its uid, or ASHORE
RIG = "fr_ship_rig"                # on a rig's empties: the vessel's uid
KEYED = "fr_ship_keyed"            # on a rig's first empty: Build keyed it
WAY = "fr_ship_way"                # on it: the fingerprint of the line it was keyed for
END = "fr_ship_end"                # on it: the film's last frame at Build
ASHORE = "ASHORE"
TOL_M, TOL_RAD = 0.001, math.radians(0.01)
MARGIN = 0.5                       # m: a thing this far over the hull's edge still stands on it
END_SHARE = 0.15                   # of the length: how wide an end is, is looked at over this much
KNOT = track_core.KNOT
QUIET = [0]                        # > 0: a caller updates the scene itself (Build)
STATS = {"measured": 0, "keyed": 0}

# What an empty's channels follow: (a constant, a sign, which value) – x, y, z = the pivot's place on her way with the
# heave, r, p, q = roll, pitch, turn from where the hull was drawn with the bow at -x. M = T(x y z) Rz(q) Ry(p) Rx(r) B
# is her whole motion, B = Rz(pi - psi0) T(-pivot) where she was put; S = M without heave, roll and pitch.
ROLES = ("pivot", "still_pivot", "level_pivot", "off", "off_still", "off_level")
CON_TO_ROLE = {VM.CON: "pivot", VM.CON_STILL: "still_pivot", VM.CON_LEVEL: "level_pivot"}


_READ: list = [0, {}]                # > 0: inside ``reading``; {uid: model root}


def reading(fn):
    """The models are looked up once while ``fn`` runs (a walk over every object: 15 ms at 11,000 parts)."""
    @functools.wraps(fn)
    def run(*a, **kw):
        if not _READ[0]:
            _READ[1] = {}
        _READ[0] += 1
        try:
            return fn(*a, **kw)
        finally:
            _READ[0] -= 1
            if not _READ[0]:
                _READ[1] = {}
    return run


# =============================================================================
# the vessels
# =============================================================================


def ships(scene) -> list:
    """The vessels of the list ([] = as before: one vessel that lies where it is)."""
    return list(VM.settings(scene).ships)


def ship(scene, uid: str):
    return next((sh for sh in VM.settings(scene).ships if sh.uid == uid), None) if uid else None


def own(scene):
    """The scene's own vessel (the Vessel deck is hers), or None."""
    return next((sh for sh in VM.settings(scene).ships if sh.own), None)


def has_line(sh) -> bool:
    from . import drive_sea
    return bool(sh.sails) and len(sh.points) > 1 or drive_sea.driven(sh)


@reading
def sailing(scene) -> list:
    """The vessels Build lets sail: they have a model, a line and vessel motion is on."""
    if not len(VM.settings(scene).ships) or not VM.effective(scene):
        return []
    return [sh for sh in ships(scene) if has_line(sh) and hull(scene, sh) is not None and trip(scene, sh)[0] is not None]


@dataclass
class Hull:
    """Where a vessel lies before the animation: ``mid`` = its middle at the water (world), ``psi`` = where the bow
    points (rad, from the scene's +x), length and beam as they are used, ``box`` = length and beam as measured."""
    mid: Vector
    psi: float
    length: float
    beam: float
    box: tuple
    pivot: Vector

    def inside(self, x: float, y: float) -> float:
        """How far (m) the place lies outside the hull's box; <= 0 inside."""
        c, s = math.cos(self.psi), math.sin(self.psi)
        dx, dy = x - self.mid.x, y - self.mid.y
        a, b = abs(dx * c + dy * s) - self.box[0] / 2, abs(dy * c - dx * s) - self.box[1] / 2
        return math.hypot(max(a, 0.0), max(b, 0.0)) if a > 0.0 or b > 0.0 else max(a, b)


def _roots(scene) -> dict:
    """{part id: model root}; the first of two with one id."""
    from . import build
    got = _READ[1].get(scene.name) if _READ[0] else None
    if got is None:
        got = {}
        for r in build.model_roots(scene):
            got.setdefault(str(r.get(build.PROP_UID, r.name)), r)
        if _READ[0]:
            _READ[1][scene.name] = got
    return got


def _members(scene, sh) -> list:
    """The models the user gave to ``sh``, in the order of the list."""
    by = _roots(scene)
    return [by[t.uid] for t in VM.settings(scene).belongs if t.ship == sh.uid and t.uid in by]


def _deck_hull(scene, sh) -> bool:
    return bool(sh.own) and scene.fresing.background == "DECK"


def hull(scene, sh) -> Hull | None:
    """Where ``sh`` lies and how big it is; None without a model on the water (or a sea)."""
    if _deck_hull(scene, sh):
        h = VM.hull(scene)
        if h is None:
            return None
        mid, psi = Vector((*h["middle"], h["water"])), math.radians(VM._bow(scene.fresing)) + sh.bow_turn
        box = (h["length"], h["beam"])
    else:
        if sh.m_length <= 0.0:
            return None
        lead = _roots(scene).get(sh.m_root)
        if lead is None:
            return None
        M = lead.matrix_basis
        mid = M @ Vector(sh.m_mid)
        d = M.to_3x3() @ Vector(sh.m_bow)
        psi, box = math.atan2(d.y, d.x) + sh.bow_turn, (sh.m_length, sh.m_beam)
    length, beam = box if sh.auto_size else (sh.length, sh.beam)
    if sh.auto_size and abs(math.cos(sh.bow_turn)) < 0.5:       # the bow is one of the long sides
        length, beam = beam, length
    low = core.SPEC_MIN if VM.spec(scene.fresing) is not None else (core.MIN_LENGTH, core.MIN_BEAM)
    v = VM.settings(scene)
    piv = Vector(v.pivot) if sh.own and v.pivot_mode == "PICK" else Vector(mid)
    if abs(math.cos(sh.bow_turn)) < 0.5:
        box = (box[1], box[0])
    return Hull(mid, math.atan2(math.sin(psi), math.cos(psi)) if abs(psi) > math.pi + 1e-9 else psi,
                max(float(length), low[0]), max(float(beam), low[1]), box, piv)


def _measure(scene, sh, water: float) -> bool:
    """The hull where it meets the water (``FRShip.m_*``), from the models given to ``sh``. False: it has none."""
    from . import build, logic, surroundings
    members = _members(scene, sh)
    if not members:
        sh.m_root, sh.m_length, sh.m_beam = "", 0.0, 0.0
        return False
    STATS["measured"] += 1
    names, memo = {r.name for r in members}, {}
    lead = members[0]
    pts, every, cache = [], [], {}
    with VM.at_rest(scene):
        mine = [ob for ob in build.iter_parts(scene) if ob.data is not None and not ob.get(build.PROP_EXCLUDED)
                and getattr(build.model_root_of(ob, memo), "name", None) in names]
        for ob in _fixed(scene, mine):
            mw = np.array(logic.world(ob), float)
            if ob.modifiers and not len(ob.data.vertices):
                continue
            box = cache.get((ob.data.name, "box"))
            if box is None:                        # (the part's own shape, not what a modifier draws)
                co = np.empty(len(ob.data.vertices) * 3, np.float32)
                ob.data.vertices.foreach_get("co", co)
                co = co.reshape(-1, 3).astype(float)
                if not len(co):
                    continue
                lo, hi = co.min(axis=0), co.max(axis=0)
                box = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
                cache[(ob.data.name, "box")] = box
            w = box @ mw[:3, :3].T + mw[:3, 3]
            every.append(w[:, :2])
            if w[:, 2].max() < water - 0.6 or w[:, 2].min() > water + 0.6:
                continue
            got = cache.get(ob.data.name)
            if got is None:
                me = ob.data
                co = np.empty(len(me.vertices) * 3, np.float32)
                me.vertices.foreach_get("co", co)
                ed = np.empty(len(me.edges) * 2, np.int32)
                me.edges.foreach_get("vertices", ed)
                got = cache[me.name] = (co.reshape(-1, 3).astype(float), ed.reshape(-1, 2))
            co, ed = got
            w = co @ mw[:3, :3].T + mw[:3, 3]
            near = w[np.abs(w[:, 2] - water) <= 0.6, :2]
            if len(near):
                pts.append(near)
            za, zb = w[ed[:, 0], 2] - water, w[ed[:, 1], 2] - water
            cut = za * zb < 0.0                    # where edges cross the water (a tall side has no point near it)
            if cut.any():
                a, b = w[ed[cut, 0]], w[ed[cut, 1]]
                f = (za[cut] / (za[cut] - zb[cut]))[:, None]
                pts.append((a + (b - a) * f)[:, :2])
    ring = surroundings._convex_hull(np.concatenate(pts)) if pts else np.zeros((0, 2))
    if len(ring) < 3 and every:                    # nothing of it at the water: its whole shape from above
        ring = surroundings._convex_hull(np.concatenate(every))
    if len(ring) < 3:
        sh.m_root, sh.m_length, sh.m_beam = "", 0.0, 0.0
        return False
    axes = []
    for i in range(2):
        d = lead.matrix_basis.to_3x3().col[i]
        if math.hypot(d.x, d.y) > 0.9 * d.length:
            axes.append(math.atan2(d.y, d.x))
    mid, psi, length, beam = outline_box(ring, axes)
    was = lead.matrix_basis.to_3x3() @ Vector(sh.m_bow)
    if was.length > 0.1 and was.x * math.cos(psi) + was.y * math.sin(psi) < -0.7 * was.length \
            and math.cos(outline_box(-ring, axes)[1] - psi) > 0.0:
        psi += math.pi                             # both ends alike: the bow stays the end it was
    inv = lead.matrix_basis.inverted()
    from . import build as B
    sh.m_root = str(lead.get(B.PROP_UID, lead.name))
    sh.m_mid = inv @ Vector((mid[0], mid[1], water))
    sh.m_bow = (inv.to_3x3() @ Vector((math.cos(psi), math.sin(psi), 0.0))).normalized()
    sh.m_length, sh.m_beam = float(length), float(beam)
    return True


def outline_box(ring: np.ndarray, axes=()) -> tuple:
    """((x, y) of the middle, where the bow points, length, beam) of a waterline (its convex outline). It lies along one
    of ``axes`` (the model's own, rad) unless another direction fits it clearly better; the bow is the narrower end, and
    with two ends alike the one towards the first axis' minus side (the app's own hulls have the bow at -x)."""
    ring = np.asarray(ring, float)

    def box(a):
        c, s = math.cos(a), math.sin(a)
        q = ring @ np.array([[c, -s], [s, c]])
        lo, hi = q.min(axis=0), q.max(axis=0)
        return q, lo, hi, float(np.prod(np.maximum(hi - lo, 1e-6)))

    e = np.roll(ring, -1, axis=0) - ring
    turn = np.arctan2(e[:, 1], e[:, 0])
    best = min((float(a) for a in turn), key=lambda a: box(a)[3])        # the smallest box has a side on an edge
    base = float(axes[0]) if len(axes) else math.pi * 0.0
    for a in axes:
        if box(float(a))[3] <= 1.15 * box(best)[3]:
            best = float(a)
            break
    _q, lo, hi, _area = box(best)
    if hi[1] - lo[1] > hi[0] - lo[0]:
        best += math.pi / 2
    q, lo, hi, _area = box(best)
    if math.cos(best - base) + 1e-6 * math.sin(best - base) < 0.0:       # one of the two ways round: +x with the axis
        best += math.pi
        q, lo, hi, _area = box(best)
    L = hi[0] - lo[0]

    def width(at_max: bool) -> float:
        """The outline's mean width over the end's stretch."""
        xs = np.linspace(0.02, 1.0, 12) * END_SHARE * L
        out = []
        for d in xs:
            x = hi[0] - d if at_max else lo[0] + d
            y = []
            for a, b in zip(q, np.roll(q, -1, axis=0)):
                if (a[0] - x) * (b[0] - x) <= 0.0 and a[0] != b[0]:
                    y.append(a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]))
            out.append(max(y) - min(y) if len(y) > 1 else 0.0)
        return float(np.mean(out))

    psi = best if width(True) < 0.9 * width(False) else best + math.pi        # the narrower end; alike: -x
    m = (lo + hi) / 2
    c, s = math.cos(best), math.sin(best)
    mid = (float(m[0] * c - m[1] * s), float(m[0] * s + m[1] * c))
    return mid, math.atan2(math.sin(psi), math.cos(psi)), float(L), float(hi[1] - lo[1])


def measure(scene, sh, water: float) -> None:
    """Measures ``sh`` again when it was never measured, its model is another one or the water stands at another
    height on it."""
    if _deck_hull(scene, sh):
        return
    h = hull(scene, sh)
    if h is None or abs(h.mid.z - water) > 0.01:
        _measure(scene, sh, water)


# =============================================================================
# what goes along with which vessel
# =============================================================================

_MID: dict = {}                    # a model's middle in its own coordinates, by its part id (worked out once)


def forget() -> None:
    _MID.clear()
    _TRIPS.clear()


def _fixed(scene, parts) -> list:
    """The ``parts`` no joint, cylinder or mechanism moves (all of them when each is moved): what a model is or stands on
    must not hang on where its boom points at this moment."""
    held = {o.name for j in scene.fresing.joints for o in (j.motion, j.frame) if o is not None}
    memo: dict = {}

    def moves(ob) -> bool:
        way = []
        while ob is not None and ob.name not in memo:
            way.append(ob.name)
            ad = ob.animation_data
            if ob.name in held or any(c.name not in VM.ORDER for c in ob.constraints) or (
                    ob.type == "EMPTY" and ad is not None and len(ad.drivers)):
                memo[ob.name] = True
                break
            ob = ob.parent
        got = memo[ob.name] if ob is not None else False
        memo.update((n, got) for n in way)
        return got
    out = [ob for ob in parts if not moves(ob)]
    return out or list(parts)


def _foot(scene, root) -> Vector:
    """The middle of what a model stands on: its lowest parts that no joint moves, where the vessels were put."""
    from . import build, logic
    key = (scene.name, root.name, str(root.get(build.PROP_UID, "")), str(root.get("fr_stats", "")))
    got = _MID.get(key)
    if got is None:
        memo: dict = {}
        with VM.at_rest(scene):
            parts = [ob for ob in build.iter_parts(scene) if build.model_root_of(ob, memo) == root]
            if parts:
                box = []
                for ob in _fixed(scene, parts):
                    M = logic.world(ob)
                    w = np.array([M @ Vector(c) for c in ob.bound_box])
                    box.append((w.min(axis=0), w.max(axis=0)))
                lo, hi = np.array([b[0] for b in box]), np.array([b[1] for b in box])
                low = lo[:, 2] <= lo[:, 2].min() + max(0.05, 0.05 * float(hi[:, 2].max() - lo[:, 2].min()))
                mid = (lo[low].min(axis=0) + hi[low].max(axis=0)) / 2
                got = root.matrix_basis.inverted() @ Vector(mid)
            else:
                got = Vector((0.0, 0.0, 0.0))
        if len(_MID) > 400:
            _MID.clear()
        _MID[key] = got
    return root.matrix_basis @ got


def _stands(ob) -> Vector:
    """Where a prop, a box, a mat or an empty stands when the vessels lie where they were put."""
    return Vector(ob.matrix_basis.translation) if ob.parent is None else \
        VM.moved(ob).inverted_safe() @ ob.matrix_world.translation


def _choices(scene) -> dict:
    """{part id of a model's root: vessel uid | ASHORE} – the user's own choices that still mean something."""
    v = VM.settings(scene)
    known = {sh.uid for sh in v.ships} | {ASHORE}
    return {t.uid: t.ship for t in v.belongs if t.ship in known}


@reading
def assign(scene) -> dict:
    """{object name: vessel uid | None (stands still)} of everything that can go along: the models, the Vessel deck's
    objects, props, load boxes, mats, and any object the user gave to a vessel himself."""
    from . import build
    sur = VM._surroundings()
    v = VM.settings(scene)
    fleet = [(sh, hull(scene, sh)) for sh in v.ships]
    known = {sh.uid for sh in v.ships}
    mine = own(scene)
    chosen = _choices(scene)
    out: dict = {}

    def at(p) -> str | None:
        on = _under(fleet, p)
        if on is not None:
            return on
        if v.others != "NEAREST":
            return None
        near = min(((h.inside(p.x, p.y), i, sh.uid) for i, (sh, h) in enumerate(fleet) if h is not None), default=None)
        return near[2] if near is not None else None

    floating = 0
    for ob in VM.followers(scene):
        tag = ob.get(sur.TAG)
        if ob.get(build.PROP_ROOT):
            c = chosen.get(ob.get(build.PROP_UID, ob.name))
            if c is None and ob.get(build.PROP_SCENERY):
                c = ASHORE
            uid = (None if c == ASHORE else c) if c is not None else at(_foot(scene, ob))
            floating += uid is None
        elif tag == "hull_foam" or _carried(ob, out):
            continue
        elif tag is not None and ob.get(SHIP) is None and not _is_prop(ob):
            uid = mine.uid if mine is not None else None            # the Vessel deck's own objects
        else:
            uid = _own_choice(ob, known) or at(_stands(ob))
            uid = None if uid == ASHORE else uid
        out[ob.name] = uid
    # the white water round the hulls is one object for all of them: it goes along when all of them do
    who = {u for n, u in out.items() if u is not None}
    for ob in VM.followers(scene):
        if ob.get(sur.TAG) == "hull_foam":
            out[ob.name] = next(iter(who)) if len(who) == 1 and not floating else None
    for ob in scene.objects:                       # a light, an empty … the user gave to a vessel himself
        if ob.name not in out and ob.get(SHIP) is not None and ob.get(VM.TAG) is None and not _carried(ob, out):
            c = _own_choice(ob, known)
            if c is not None:
                out[ob.name] = None if c == ASHORE else c
    return out


def _under(fleet, p) -> str | None:
    """The vessel whose hull is under ``p``: of two the smaller (a tender on a ship's deck); beside them all, the nearest
    within ``MARGIN``."""
    best = None
    for sh, h in fleet:
        if h is not None:
            d = h.inside(p.x, p.y)
            if d <= MARGIN:
                key = (0, h.box[0] * h.box[1]) if d <= 0.0 else (1, d)
                if best is None or key < best[0]:
                    best = (key, sh.uid)
    return best[1] if best is not None else None


def _carried(ob, by) -> bool:
    """Something above ``ob`` in Blender's tree is in ``by``: it goes wherever that goes."""
    up = ob.parent
    while up is not None:
        if up.name in by:
            return True
        up = up.parent
    return False


def _is_prop(ob) -> bool:
    return bool(ob.get(VM._surroundings().PROP_TAG))


def _own_choice(ob, known: set) -> str | None:
    c = ob.get(SHIP)
    return c if isinstance(c, str) and (c in known or c == ASHORE) else None


def _above(ob, who: dict) -> str | None:
    """The vessel ``ob`` goes along with by what it hangs on in Blender's tree (itself too)."""
    while ob is not None:
        if ob.name in who:
            return who[ob.name]
        ob = ob.parent
    return None


def ship_of(scene, ob, who: dict | None = None):
    """The vessel ``ob`` goes along with (``FRShip``), or None."""
    if ob is None or not len(VM.settings(scene).ships):
        return None
    return ship(scene, _above(ob, assign(scene) if who is None else who) or "")


@reading
def layout(scene, owners: dict) -> tuple[dict, dict]:
    """``vessel_motion._layout`` with vessels in the list: ({object name: (object, [(constraint, (vessel uid, role))])},
    {object name: mode}). A mode "STILL" also stands for what goes with no vessel."""
    from . import lifting
    who = assign(scene)
    objs = {}
    want: dict[str, tuple] = {}
    con_of = {"STILL": VM.CON_STILL, "LEVEL": VM.CON_LEVEL}

    def add(ob, name, uid, role=None):
        want.setdefault(ob.name, (ob, []))[1].append((name, (uid, role or CON_TO_ROLE[name])))

    hung, free = VM._in_lifts(scene)
    moving = {n for n, uid in who.items() if uid is not None} - set(hung)
    for n in who:
        ob = bpy.data.objects.get(n) if n not in objs else objs[n]
        if ob is not None:
            objs[n] = ob
    modes = {n: m for n, m in owners.items()}
    # a mat moves like the crane on it
    for ob in list(objs.values()):
        if ob.get(lifting.MAT_TAG) and _own_choice(ob, {sh.uid for sh in ships(scene)}) is None:
            root = VM._nearest_crane(scene, ob)
            if root is not None:
                who[ob.name] = _above(root, who)
                (moving.add if who[ob.name] is not None else moving.discard)(ob.name)
                mode = VM._mode(root, moving, owners)
                if mode and who[ob.name] is not None:
                    modes[ob.name] = mode
    for n, ob in objs.items():
        if n in moving:
            add(ob, VM.CON, who[n])
            if n in modes and n not in owners:
                add(ob, con_of[modes[n]], who[n])
        elif n not in hung and n not in modes:
            modes[n] = "STILL"
    for emp, held in free:
        got = [(VM._mode(root, moving, owners), _above(root, who)) for root in held]
        if got:                                    # task 0858f: between two vessels, or one and a quay, nothing moves it but
            mode, uid = got[0] if len({(u, m if u else "") for m, u in got}) == 1 else ("", None)        # the lift's own curves
        else:
            mode, uid = str(emp.get(VM.ASHORE, "") or ""), _set_down_on(scene, emp, who)
        if uid is None:                            # it stands ashore: nothing moves it
            modes[emp.name] = "STILL"
            who[emp.name] = None
            continue
        who[emp.name] = uid
        moving.add(emp.name)
        add(emp, VM.CON, uid)
        if mode in con_of:
            modes[emp.name] = mode
            add(emp, con_of[mode], uid)
    for name, (ob, emp) in hung.items():
        uid = _above(ob.parent, who) if ob.parent is not None else None
        if uid is not None:
            under = VM._mode(ob.parent, moving, owners)
            add(ob, VM.CON_OFF, uid, {"": "off", "LEVEL": "off_level"}.get(under, "off_still"))
        if name not in owners:
            modes[name] = VM._mode(emp, moving, modes)
    for name, mode in owners.items():
        ob = bpy.data.objects.get(name)
        uid = _above(ob, who) if ob is not None else None
        if uid is not None:
            add(ob, con_of[mode], uid)
        elif ob is not None:
            modes[name] = "STILL"
    return want, modes


def _set_down_on(scene, emp, who: dict) -> str | None:
    """The vessel a load that was set down stands on: the one under it, else its crane's when it stands on what the crane
    stands on; None: ashore."""
    on = _under([(sh, hull(scene, sh)) for sh in ships(scene)], emp.matrix_basis.translation)
    if on is not None:
        return on
    if str(emp.get(VM.ASHORE, "") or ""):
        return None
    root = VM._nearest_crane(scene, emp)
    return _above(root, who) if root is not None else None


# =============================================================================
# the rigs
# =============================================================================


def _name(sh, node: str) -> str:
    if sh.own and node in ("vessel", "pivot"):
        return VM.NAMES[node]
    return f"FR Ship {sh.uid} {node}"


def _nodes(role: str, h: Hull) -> list:
    """The empties of one role, top first: (name, order of turning, [six channels: (constant, sign, value)]); the last one
    is what a constraint follows."""
    p, w0 = h.pivot, h.psi - math.pi
    x, y, z = (0.0, 1, "x"), (0.0, 1, "y"), (0.0, 1, "z")
    c = [(float(v), 0, "") for v in p]
    o = (0.0, 0, "")
    back = [o, o, o, o, o, (0.0, -1, "q")]
    if role == "pivot":                            # M = T(x y z) Rz(q) Ry(p) Rx(r) . B
        b = Matrix.Rotation(-w0, 3, "Z") @ Vector(p)
        return [("vessel", "XYZ", [x, y, z, (0.0, 1, "r"), (0.0, 1, "p"), (0.0, 1, "q")]),
                ("pivot", "XYZ", [(-b.x, 0, ""), (-b.y, 0, ""), (-b.z, 0, ""), o, o, (-w0, 0, "")])]
    mx, my, mz, flat = (0.0, -1, "x"), (0.0, -1, "y"), (0.0, -1, "z"), (-float(p.z), 0, "")
    tilt = [(0.0, -1, "r"), (0.0, -1, "p")]        # Rx(-r) Ry(-p): order YXZ
    if role in ("still_pivot", "level_pivot"):     # S . M^-1 (level: with the heave kept)
        n = role.split("_")[0]
        return [(f"{n} a", "YXZ", [x, y, z if n == "level" else c[2], *tilt, (0.0, 1, "q")]),
                (f"{n} b", "XYZ", back), (role.replace("_", " "), "XYZ", [mx, my, mz, o, o, o])]
    if role == "off":                              # M^-1
        return [("off a", "YXZ", [*c, *tilt, (w0, 0, "")]), ("off b", "XYZ", back),
                ("off", "XYZ", [mx, my, mz, o, o, o])]
    n = role.replace("_", " ")                     # S^-1, or with the heave: what stands on a Still / Level part
    return [(f"{n} a", "XYZ", [*c, o, o, (w0, -1, "q")]),
            (n, "XYZ", [mx, my, mz if role == "off_level" else flat, o, o, o])]


def _node(scene, sh, node: str, parent):
    name = _name(sh, node)
    ob = bpy.data.objects.get(name)
    if ob is None or ob.get(VM.TAG) != node or ob.library is not None:
        ob = live_made.made("objects", bpy.data.objects.new(name, None))
        ob[VM.TAG] = node
    if ob.get(RIG) != sh.uid:
        ob[RIG] = sh.uid
    col = VM._collection(scene)
    if ob.name not in col.objects:
        col.objects.link(ob)
        ob.empty_display_type = "PLAIN_AXES"
        ob.empty_display_size = 0.5
        ob.hide_render = True
        ob.hide_select = True
    if ob.parent != parent:
        ob.parent = parent
        ob.matrix_parent_inverse = Matrix.Identity(4)
    if any(ob.delta_location) or any(ob.delta_rotation_euler):      # (the rig of one vessel alone keeps a fast boat's trim
        ob.delta_location = ob.delta_rotation_euler = (0.0, 0.0, 0.0)            # there: ``vessel_motion._pose``)
    return ob


def _target(scene, sh, role: str):
    """The empty a constraint of ``role`` follows, or None when the rig has no such chain."""
    last = {"pivot": "pivot", "still_pivot": "still pivot", "level_pivot": "level pivot", "off": "off",
            "off_still": "off still", "off_level": "off level"}[role]
    ob = bpy.data.objects.get(_name(sh, last))
    return ob if ob is not None and ob.get(VM.TAG) == last else None


def _top(sh):
    ob = bpy.data.objects.get(_name(sh, "vessel"))
    return ob if ob is not None and ob.get(VM.TAG) == "vessel" else None


def is_keyed(sh) -> bool:
    top = _top(sh)
    return top is not None and bool(top.get(KEYED))


PATHS = (("location", 0), ("location", 1), ("location", 2), ("rotation_euler", 0), ("rotation_euler", 1),
         ("rotation_euler", 2))


def _drop_drivers(ob, keep=()) -> None:
    ad = ob.animation_data
    if ad is None:
        return
    for fc in list(ad.drivers):
        if (fc.data_path, fc.array_index) not in keep:
            ad.drivers.remove(fc)


def _sines(scene, ob, path: str, index: int, base: float, terms) -> None:
    """As ``vessel_motion._channel``; a driver that is there already only gets new numbers (Blender then keeps its
    relations: 1.7 s at 25,000 parts)."""
    ad = ob.animation_data
    fc = ad.drivers.find(path, index=index) if ad is not None else None
    mods = list(fc.modifiers) if fc is not None else []
    if fc is None or len(mods) != len(terms) + 1 or mods[0].type != "GENERATOR" \
            or any(v.targets[0].id != scene for v in fc.driver.variables):
        VM._channel(scene, ob, path, index, base, terms)
        return
    mods[0].coefficients = (float(base), 0.0)
    for m, (amp, omega, phase) in zip(mods[1:], terms):
        m.amplitude = float(amp)
        m.phase_multiplier = -float(omega)
        m.phase_offset = math.fmod(float(phase) + float(omega) * core.T0, 2 * math.pi)


def _drop_keys(ob) -> None:
    from . import animation
    if ob.get(animation.TAG):
        act = ob.animation_data.action if ob.animation_data is not None else None
        animation._drop_action(ob)
        del ob[animation.TAG]
        if act is not None and act.users == 0:
            bpy.data.actions.remove(act)


def _fast(scene, sh, h: Hull, frames=None) -> tuple:
    """(lift in m at her pivot, trim in rad, bow up) of the vessel with the sea's wake when she is a fast boat (``wake_fast``,
    task 0838d): now, or at ``frames`` – at the speed the sea draws her wake for (Speed, or its keyed steps), so that she lies in
    her own hollow. 0 for every other vessel."""
    from . import wake_fast
    if not wake_fast.hers(scene, sh):
        return 0.0, 0.0
    c, s = math.cos(h.psi), math.sin(h.psi)
    return wake_fast.lies(scene, (h.pivot.x - h.mid.x) * c + (h.pivot.y - h.mid.y) * s, frames)


def _live(scene, sh, h: Hull, roles) -> None:
    """The rig of a vessel that lies at its placed spot: heave, roll and pitch are sines on drivers."""
    mo = live_motion(scene, sh, h)
    lift, trim = _fast(scene, sh, h)
    at = {"x": h.pivot.x, "y": h.pivot.y, "z": h.pivot.z + lift, "r": 0.0, "p": trim, "q": h.psi - math.pi}
    terms = {"z": mo.heave.terms, "r": mo.roll.terms, "p": mo.pitch.terms}
    for role in roles:
        parent = None
        for node, order, ch in _nodes(role, h):
            ob = _node(scene, sh, node, parent)
            _drop_keys(ob)
            if ob.rotation_mode != order:
                ob.rotation_mode = order
            moving = [(PATHS[i], const + sign * at[src], [(sign * a, w, f) for a, w, f in terms[src]])
                      for i, (const, sign, src) in enumerate(ch) if src in terms]
            _drop_drivers(ob, {p for p, _b, _t in moving})
            v = [const + (sign * at[src] if src else 0.0) for const, sign, src in ch]
            ob.location, ob.rotation_euler = v[:3], v[3:]
            for (path, i), base, t in moving:
                _sines(scene, ob, path, i, base, t)
            parent = ob
    top = _top(sh)
    if KEYED in top:
        del top[KEYED]
    if WAY in top:
        del top[WAY]
    m = core.measure(mo, 120.0, 0.04)
    top["fr_peaks"] = json.dumps({c: round(m[c], 4) for c in m})


def _write_keys(scene, sh, h: Hull, roles, values: dict, only=None) -> None:
    """The rig of a vessel that sails: ``values`` = {x, y, z, r, p, q: (frames, values)} thinned; every chain gets the
    same keys, so what one takes out is exactly what the other put in. ``only``: just these values changed."""
    from . import animation
    for role in roles:
        parent = None
        for node, order, ch in _nodes(role, h):
            ob = _node(scene, sh, node, parent)
            parent = ob
            if only is not None and not any(src in only for _c, _s, src in ch):
                continue
            if ob.rotation_mode != order:
                ob.rotation_mode = order
            _drop_drivers(ob)
            if only is None:
                ob.location = [c for c, _s, _v in ch[:3]]
                ob.rotation_euler = [c for c, _s, _v in ch[3:]]
            if not any(src for _c, _s, src in ch):
                _drop_keys(ob)
                continue
            cb = animation._channelbag(ob, "OBJECT")
            for (path, i), (const, sign, src) in zip(PATHS, ch):
                if not src:
                    fc = cb.fcurves.find(path, index=i)
                    if fc is not None:
                        cb.fcurves.remove(fc)
                elif only is None or src in only:
                    f, v = values[src]
                    animation._write(cb, path, i, [(a, const + sign * b, "LINEAR", "AUTO")
                                                   for a, b in zip(f.tolist(), v.tolist())])
    STATS["keyed"] += 1


def remove_rigs(scene, keep=()) -> bool:
    """Takes the rigs of vessels that are no longer in the list out (``keep``: the uids that stay)."""
    keep = set(keep)
    for sc in bpy.data.scenes:                     # (a copied scene has the same vessels on the same rigs)
        if sc != scene and hasattr(sc, "fresing"):
            keep |= {sh.uid for sh in VM.settings(sc).ships}
    gone = [ob for ob in bpy.data.objects if ob.get(RIG) is not None and ob.get(RIG) not in keep]
    if scene is not None and any(ob.get(KEYED) for ob in gone):
        line_changed(scene)                        # she sails in the built film no more
    for ob in gone:
        _drop_keys(ob)
        bpy.data.objects.remove(ob)
    return bool(gone)


# =============================================================================
# the sea, the line, the trip
# =============================================================================


def _sea(scene) -> tuple:
    """(the rows a hull rides on, make(length, beam, roll period) -> its ``core.Response``, a key of both). The mean level
    of a sharpened sea is left out, as the vessel that lies still leaves it out (``vessel_motion._channel``)."""
    s = scene.fresing
    k = VM.settings(scene).strength / 100.0
    spec = VM.spec(s)
    if spec is not None:
        rows, _lam = VM._sea_rows(scene)
        from ..core import sea as sea_core
        return rows, (lambda L, B, T: core.response(L, B, T, k)), f"{sea_core.motion_key(spec)}|{k:.4f}"
    waves = VM._sea_waves(scene)
    v = VM.settings(scene)

    def st(L, B, T):
        return core.Settings(state=s.sea_state, heading=v.heading, strength=k, length=L, beam=B, roll_period=T,
                             bft=VM._bft(s), bow_az=VM._bow(s))
    base = st(*core.REFERENCE_SIZE, 11.0)
    return core.custom_rows(base, waves), (lambda L, B, T: core.response_custom(st(L, B, T), waves)), core.key(base)


def _sea_place(scene) -> tuple:
    h = VM.hull(scene)
    return h["sea_xy"] if h is not None else (0.0, 0.0)


def live_motion(scene, sh, h: Hull) -> core.Motion:
    """Heave, roll and pitch of ``sh`` at its placed spot, as sums of sines."""
    rows, make, _k = _sea(scene)
    ox, oy = _sea_place(scene)
    return core.steady(rows, make(h.length, h.beam, sh.roll_period), h.mid.x - ox, h.mid.y - oy, h.psi)[0]


def current(scene) -> tuple:
    from ..core import sea as sea_core
    spec = VM.spec(scene.fresing)
    return sea_core.current_vector(spec) if spec is not None else (0.0, 0.0)


_TRIPS: dict = {}                  # key -> (Trip | None, why not)


def _leaves(scene, sh, h: Hull):
    """The direction she leaves in when her line starts where she lies: as she points there, so the film starts with her
    lying exactly where she was put. None: the line's own."""
    a, b = Vector(sh.points[0].at), Vector(sh.points[1].at)
    way = h.psi + (math.pi if sh.points[0].astern else 0.0)
    d = Vector((math.cos(way), math.sin(way)))
    if (a - Vector(start_of(scene, sh))).length > 0.1 * h.length or (b - a).length < 1e-6 \
            or (b - a).normalized().dot(d) < 0.25:
        return None
    return d.x, d.y


def _line_key(scene, sh, h: Hull) -> str:
    from . import drive_sea
    driven = drive_sea.key(scene, sh)                 # task 0843b: the film's Drive steps
    if driven:
        return f"{driven} {h.length:.3f}"
    ox, oy = _sea_place(scene)
    pts = [[round(p.at[0], 4), round(p.at[1], 4), round(p.speed, 4) if p.use_speed else None,
            round(p.stop_time, 3) if p.stop else None, bool(p.astern)] for p in sh.points]
    c = current(scene)
    return json.dumps([pts, round(h.length, 3), round(sh.turn_radius, 3), round(sh.top_speed, 3), round(sh.spin, 6),
                       round(sh.speed, 4), sh.begins, sh.ends, round(sh.wait, 4), round(c[0], 5), round(c[1], 5),
                       round(ox, 4), round(oy, 4), round(_first_second(scene), 5), _leaves(scene, sh, h)])


def _film(scene):
    """The animation that is built (in a running Build: the one it builds), else the picked one, or None."""
    from . import animation
    s = scene.fresing
    if animation.BUILDS and s.animations.get(animation.BUILDS[-1]) is not None:
        return s.animations[animation.BUILDS[-1]]
    a = s.animations.get(s.anim_baked) if s.anim_baked else None
    if a is None and 0 <= s.animations_index < len(s.animations):
        a = s.animations[s.animations_index]
    return a


def _first_second(scene) -> float:
    """The sea's seconds at the animation's first frame (Build makes it frame 1)."""
    from . import animation
    a = _film(scene)
    return 1.0 / animation.fps_of(a) if a is not None else scene.render.fps_base / max(scene.render.fps, 1)


def trip(scene, sh) -> tuple:
    """(``core.vessel_track.Trip`` in the sea's coordinates | None, why she does not sail: "" or a sentence)."""
    if not has_line(sh):
        return None, ""
    h = hull(scene, sh)
    if h is None:
        return None, f"'{sh.name}' has no model on the water, so it does not sail"
    from . import drive_sea
    driven = drive_sea.trip(scene, sh)                # task 0843b
    if driven is not None:
        return driven
    key = _line_key(scene, sh, h)
    got = _TRIPS.get(key)
    if got is None:
        ox, oy = _sea_place(scene)
        pts = [track_core.Point(p.at[0] - ox, p.at[1] - oy, p.speed * KNOT if p.use_speed else None,
                                p.stop_time if p.stop else None, bool(p.astern)) for p in sh.points]
        try:
            who = track_core.Ship(length=h.length, turn_radius=sh.turn_radius, top_speed=sh.top_speed * KNOT,
                                  spin=sh.spin)
            got = (track_core.sail(pts, who, current=current(scene), begins=sh.begins.lower(), ends=sh.ends.lower(),
                                   t0=_first_second(scene) + sh.wait, cruise=sh.speed * KNOT,
                                   start_dir=_leaves(scene, sh, h)), "")
        except track_core.PathError as exc:
            got = (None, str(exc))
        if len(_TRIPS) > 200:
            _TRIPS.clear()
        _TRIPS[key] = got
    if got[0] is None:
        return None, f"'{sh.name}' stays where it lies: {got[1]}"
    return got


def _still_track(scene, h: Hull, times):
    ox, oy = _sea_place(scene)
    n = len(times)
    return track_core.from_places(times, np.full(n, h.mid.x - ox), np.full(n, h.mid.y - oy), np.full(n, h.psi),
                                  current(scene))


def _values(scene, sh, h: Hull, frames, eye=None, near=None) -> dict:
    """{x, y, z, r, p, q: one value per frame} of the rig along her line (or lying where she was put)."""
    t = frames * (scene.render.fps_base / scene.render.fps)
    rows, make, _k = _sea(scene)
    resp = make(h.length, h.beam, sh.roll_period)
    tr, _why = trip(scene, sh)
    if tr is not None:
        way, rd = core.ride_trip(rows, tr, t, resp, eye, near)
    else:
        way = _still_track(scene, h, t)
        rd = core.ride(rows, way, resp, None, eye, near)
    lift, trim = _fast(scene, sh, h, frames)
    up, tilt = rd.heave + lift, rd.pitch + trim
    push = tr.pushing(t) if hasattr(tr, "pushing") else None
    if push is not None:                           # task 0843c: her bow stays where it pushes, up to what the fender's grip takes
        from ..core import manoeuvres
        more, _slip = manoeuvres.held_bow(up + tilt * h.length / 2.0, push)
        dz, dp = manoeuvres.bow_to_motion(more, h.length)
        up, tilt = up + dz, tilt + dp
    ox, oy = _sea_place(scene)
    off = h.pivot - h.mid                          # (a pivot picked beside her middle goes round with her)
    a = way.psi - h.psi
    c, s = np.cos(a), np.sin(a)
    return {"x": way.x + ox + c * off.x - s * off.y, "y": way.y + oy + s * off.x + c * off.y,
            "z": h.pivot.z + up, "r": rd.roll, "p": tilt, "q": way.psi - math.pi}


def _thinned(frames, v: dict) -> dict:
    out = {}
    for k, a in v.items():
        keep = thin(frames, a, TOL_RAD if k in "rpq" else TOL_M)
        out[k] = (frames[keep], np.asarray(a)[keep])
    return out


def _frames(scene) -> np.ndarray:
    from . import animation
    end = int(scene.frame_end)
    if not animation._BAKING[0]:                   # (the scene's end set for a look since: the film stays whole)
        end = max([end] + [int(_top(sh).get(END, 0)) for sh in ships(scene) if is_keyed(sh)])
    return np.arange(0.0, float(end) + 2.0)        # one more at each end: motion blur looks past the film


# =============================================================================
# keeping the rigs in step (called by vessel_motion._sync)
# =============================================================================


def _keys(scene, sh, h: Hull) -> tuple:
    """(what decides her motion on this sea, where she was put) as text."""
    _rows, _make, sea = _sea(scene)
    ox, oy = _sea_place(scene)
    return (json.dumps([sea, round(h.length, 3), round(h.beam, 3), round(sh.roll_period, 3), round(ox, 4), round(oy, 4),
                        round(h.mid.z, 4)]),
            json.dumps([[round(c, 4) for c in (*h.mid, *h.pivot)], round(h.psi, 6), _leans(scene, sh)]))


def _fast_key(scene, sh, h: Hull) -> str:
    lies = _fast(scene, sh, h)
    return json.dumps([round(v, 5) for v in lies]) if any(lies) else ""


def _leans(scene, sh) -> list:
    """How her model was put (turned, tilted, scaled)."""
    lead = None if _deck_hull(scene, sh) else _roots(scene).get(sh.m_root)
    return [round(c, 4) for r in lead.matrix_basis.to_3x3() for c in r] if lead is not None else []


@reading
def sync(scene, owners: dict) -> bool:
    """The rigs and constraints as the list of vessels says. Cheap when nothing changed."""
    from . import animation
    v = VM.settings(scene)
    sea = VM.hull(scene)
    if sea is None:
        return False
    for sh in v.ships:
        measure(scene, sh, sea["water"])
    want, _modes = layout(scene, owners)
    need: dict[str, set] = {}
    for _ob, cons in want.values():
        for _name_, (uid, role) in cons:
            need.setdefault(uid, set()).add(role)
    changed = False
    built = animation._BAKING[0] or (bool(scene.fresing.anim_baked) and animation.has_keys(scene))
    keys, peaks, targets, rekeyed = [], None, {}, False
    for sh in v.ships:
        h = hull(scene, sh)
        if h is None:
            keys.append([sh.uid])
            continue
        roles = [r for r in ROLES if r == "pivot" or r in need.get(sh.uid, ())]
        k_sea, k_put = _keys(scene, sh, h)
        top = _top(sh)
        missing = [r for r in roles if _target(scene, sh, r) is None]
        if top is not None and top.get(KEYED) and built:
            if not animation._BAKING[0] and top.get(WAY) != _way_key(scene, sh, h):
                line_changed(scene)                # another line, or she was put elsewhere: the film stays as it was built
            elif top.get("fr_key") != k_sea or missing:
                key_ship(scene, sh, h, roles)      # the sea or a setting of her motion changed: along the same line
                refine(scene, [sh])
                changed = rekeyed = True
        else:
            key = k_sea + k_put + _fast_key(scene, sh, h)
            if top is None or top.get("fr_key") != key or missing or top.get(KEYED) or not _drives(top):
                _live(scene, sh, h, roles)
                _top(sh)["fr_key"] = key
                changed = True
                if built and has_line(sh) and not animation._BAKING[0] and not scene.get(animation.STALE):
                    scene[animation.STALE] = True
        top = _top(sh)
        keys.append([sh.uid, top.get("fr_key"), top.get(WAY, ""), roles])
        for r in roles:
            targets[(sh.uid, r)] = _target(scene, sh, r)
        if peaks is None or sh.own:
            peaks = top.get("fr_peaks", "{}")
    changed |= _still_rig(scene, sea, own(scene))
    for ob, con in list(VM._constraints(scene)):
        if con.name not in {name for name, _r in want.get(ob.name, (None, ()))[1]}:
            ob.constraints.remove(con)
            changed = True
    for ob, cons in want.values():
        for name, at in cons:
            if targets.get(at) is not None:
                changed |= VM._ensure_con(ob, name, targets[at])
        changed |= VM._put_in_order(ob)
    changed |= remove_rigs(scene, {sh.uid for sh in v.ships if hull(scene, sh) is not None})
    who = {n: uid for n, (_o, cons) in want.items() for name, (uid, _r) in cons if name == VM.CON
           and _o.get("fr_root")}
    top = VM.rig("vessel")
    text = "ships:" + hashlib.md5(json.dumps([keys, sorted(who.items()), sorted(owners.items())]).encode()).hexdigest()
    if top is not None:
        if own(scene) is None and top.get("fr_key") != text:
            top["fr_key"] = text
        if top.get("fr_ships") != text:
            top["fr_ships"] = text
        if peaks is not None and top.get("fr_peaks") != peaks:
            top["fr_peaks"] = peaks
    if rekeyed:
        _keys_are_built(scene)
    return changed


def _drives(top) -> bool:
    ad = top.animation_data
    return ad is not None and len(ad.drivers) >= 3


def _still_rig(scene, sea: dict, mine) -> bool:
    """``FR Vessel`` / ``FR Vessel pivot`` when they are no vessel's own: they stand still (the rest of the app asks them
    whether vessel motion is on). The other empties of the single vessel go."""
    changed = False
    for role in ("still_pivot", "level_pivot", "still_trim", "level_trim", "still", "level", "unheave"):
        ob = VM.rig(role)
        if ob is not None:
            bpy.data.objects.remove(ob)
            changed = True
    if mine is not None and hull(scene, mine) is not None:
        return changed
    top, piv = VM.rig("vessel"), VM.rig("pivot")
    if top is not None and piv is not None and top.get(RIG) is None and top.get("fr_ships") is not None:
        return changed
    if top is not None and top.get(KEYED):
        line_changed(scene)
    top = VM._empty(scene, "vessel")
    piv = VM._empty(scene, "pivot", top)
    for ob in (top, piv):
        _drop_keys(ob)
        VM._clear_drivers(ob)
        ob.delta_location = ob.delta_rotation_euler = (0.0, 0.0, 0.0)
        for k in (RIG, KEYED, WAY):
            if k in ob:
                del ob[k]
    top.location, top.rotation_euler = (*sea["middle"], sea["water"]), (0.0, 0.0, 0.0)
    piv.location, piv.rotation_euler = [-c for c in (*sea["middle"], sea["water"])], (0.0, 0.0, 0.0)
    top["fr_ships"] = ""
    return True


def motion_text(top) -> str:
    """``vessel_motion.motion_key``'s part for the vessels (their rigs, who goes along), "" without a list."""
    return str(top.get("fr_ships", "")) if top is not None else ""


def _keys_are_built(scene) -> None:
    """Keys written again after Build (the sea changed) count as the built ones."""
    from . import animation, clash
    animation.refresh_prints(scene)
    clash.runtime(scene).pop("sig_key", None)


def _way_key(scene, sh, h: Hull) -> str:
    """What the keys of a built vessel were made from besides the sea: her line and where she was put."""
    line = _line_key(scene, sh, h) if has_line(sh) else ""
    return hashlib.md5((line + _keys(scene, sh, h)[1]).encode()).hexdigest()


@reading
def key_ship(scene, sh, h: Hull, roles) -> None:
    frames = _frames(scene)
    v = _values(scene, sh, h, frames)
    _write_keys(scene, sh, h, roles, _thinned(frames, v))
    top = _top(sh)
    top[KEYED] = 1
    top["fr_key"] = _keys(scene, sh, h)[0]
    top[WAY], top[END] = _way_key(scene, sh, h), int(frames[-1]) - 1
    dt = scene.render.fps_base / scene.render.fps
    deg = math.degrees
    lift, trim = _fast(scene, sh, h, frames)
    v = {**v, "z": v["z"] - lift, "p": v["p"] - trim}              # (what the waves do)
    top["fr_peaks"] = json.dumps(
        {"roll": round(deg(core.peak(v["r"])), 4), "pitch": round(deg(core.peak(v["p"])), 4),
         "heave": round(core.peak(v["z"]), 4), "roll_s": round(core.mean_period(v["r"], dt), 4),
         "pitch_s": round(core.mean_period(v["p"], dt), 4), "heave_s": round(core.mean_period(v["z"], dt), 4)})


def _roles(sh) -> list:
    return [r for r in ROLES if _target(None, sh, r) is not None]


# =============================================================================
# Build & play
# =============================================================================


@reading
def bake(scene) -> list[str]:
    """Build: every vessel with a line gets its keys (before the loads that swing, the camera, hoses and cables, which
    read where things are). Returns what the user should know."""
    if not len(VM.settings(scene).ships):
        return []
    if not VM.effective(scene):
        return problems(scene)
    QUIET[0] += 1
    try:
        VM.sync(scene)                             # who stands on whom now
    finally:
        QUIET[0] -= 1
    out = problems(scene)
    for sh in sailing(scene):
        key_ship(scene, sh, hull(scene, sh), _roles(sh))
    foam_follows(scene)
    QUIET[0] += 1
    try:
        VM.sync(scene)                             # (the key of the whole: hoses and cables remember it)
    finally:
        QUIET[0] -= 1
    return out


FOAM_HOOK = "FR ship "


def foam_follows(scene, ob=None) -> int:
    """The ring of foam round a vessel that sails goes with her (task 0843c: it stayed where she was put). The sea draws all rings as
    one object, made for vessels at rest: her points hang on her pivot empty, the nodes after that lay them on the water where she is.
    -> how many vessels have theirs."""
    if ob is None:
        root = VM._surroundings().root_object()
        ob = next((o for o in root.children if o.get(VM._surroundings().TAG) == "hull_foam"), None) if root is not None else None
    if ob is None or ob.type != "MESH":
        return 0
    want = {}
    if len(VM.settings(scene).ships) and VM.effective(scene):
        for sh in sailing(scene):
            h, end = hull(scene, sh), _target(scene, sh, "pivot")
            if h is not None and end is not None:
                want[FOAM_HOOK + sh.uid] = (h, end)
    for m in [m for m in ob.modifiers if m.type == "HOOK" and m.name.startswith(FOAM_HOOK) and m.name not in want]:
        ob.modifiers.remove(m)
    for g in [g for g in ob.vertex_groups if g.name.startswith(FOAM_HOOK) and g.name not in want]:
        ob.vertex_groups.remove(g)
    if not want:
        return 0
    from . import logic
    n = len(ob.data.vertices)
    co = np.empty(3 * n, np.float32)
    ob.data.vertices.foreach_get("co", co)
    M = logic.world(ob)
    p = co.reshape(-1, 3).astype(float) @ np.array(M.to_3x3()).T + np.array(M.translation)
    slack = 1.0 + 3.0 * float(ob.get("fr_foam_w", 1.0))
    for i, (name, (h, end)) in enumerate(want.items()):
        c, s = math.cos(h.psi), math.sin(h.psi)
        dx, dy = p[:, 0] - h.mid.x, p[:, 1] - h.mid.y
        mine = np.nonzero((np.abs(dx * c + dy * s) < h.length / 2.0 + slack) & (np.abs(dy * c - dx * s) < h.beam / 2.0 + slack))[0]
        g = ob.vertex_groups.get(name) or ob.vertex_groups.new(name=name)
        g.remove(range(n))
        g.add(mine.tolist(), 1.0, "REPLACE")
        m = ob.modifiers.get(name)
        if m is None:
            m = ob.modifiers.new(name, "HOOK")
            m.falloff_type = "NONE"
        m.vertex_group, m.object, m.matrix_inverse = name, end, M     # (at rest the empty stands at 0, unturned)
        ob.modifiers.move(ob.modifiers.find(name), i)
    return len(want)


def _eyes(scene, frames) -> np.ndarray | None:
    """(frames, 2) the scene camera's place (world x, y), None without a camera."""
    cam = scene.camera
    if cam is None:
        return None
    at = np.repeat(np.array(cam.matrix_world.translation[:2], float)[None], len(frames), axis=0)
    if cam.parent is None:
        from . import machining
        for fc in machining._fcurves(cam):
            if fc.data_path == "location" and fc.array_index < 2:
                at[:, fc.array_index] = [fc.evaluate(float(f)) for f in frames]
    return at


@reading
def refine(scene, only=None) -> bool:
    """After the camera has its keys: a vessel so far from it that the sea leaves waves out there rides on the waves that
    are drawn only (study 0597, choice 4: never bobbing on flat water). True: a vessel moves otherwise
    now."""
    if not len(VM.settings(scene).ships) or not VM.effective(scene):
        return False
    root = VM._surroundings().root_object()
    frames = _frames(scene)
    eyes = _eyes(scene, frames)
    if root is None or eyes is None:
        return False
    size = np.array(root.get("fr_max", (1.0, 1.0, 1.0)), float) - np.array(root.get("fr_min", (0.0, 0.0, 0.0)), float)
    near = max(40.0, 5.0 * float(max(size[0], size[1])))
    rows = _sea(scene)[0]
    from ..core.web3d_sail import drawn_round
    e = drawn_round(eyes - np.array(_sea_place(scene), float), near, along(scene, frames))
    done = False
    for sh in only if only is not None else ships(scene):
        h = hull(scene, sh)
        if h is None or not (is_keyed(sh) or only is None):
            continue
        way = _way(scene, sh, h, frames)
        far = float(np.hypot(way[0] - e[:, 0], way[1] - e[:, 1]).max())
        if np.allclose(core.drawn_share(rows, far, near), core.drawn_share(rows, 0.0, near), atol=0.02):
            continue
        roles = _roles(sh)
        v = _thinned(frames, _values(scene, sh, h, frames, e, near))
        if is_keyed(sh):
            _write_keys(scene, sh, h, roles, v, only=("z", "r", "p"))
        else:                                      # one that lies still far away: keyed too, where it lies
            _write_keys(scene, sh, h, roles, v)
            top = _top(sh)
            top[KEYED], top["fr_key"] = 1, _keys(scene, sh, h)[0]
            top[WAY], top[END] = _way_key(scene, sh, h), int(frames[-1]) - 1
        done = True
    if done and only is None:
        QUIET[0] += 1
        try:
            VM.sync(scene)
        finally:
            QUIET[0] -= 1
    return done


def along(scene, frames):
    """(frames, 2) the way (sea's x, y) of the vessel the sea's fine water goes along with (``surroundings.follow_her``), or
    None: it stays round the machine."""
    from . import wake_fast
    sh = wake_fast._driven(scene)
    h = hull(scene, sh) if sh is not None else None
    return np.stack(_way(scene, sh, h, frames), axis=1) if h is not None else None


def _way(scene, sh, h: Hull, frames) -> tuple:
    tr, _why = trip(scene, sh)
    if tr is None:
        ox, oy = _sea_place(scene)
        return np.full(len(frames), h.mid.x - ox), np.full(len(frames), h.mid.y - oy)
    way = tr.track(frames * (scene.render.fps_base / scene.render.fps))
    return way.x, way.y


@reading
def after_clear(scene, update: bool = True) -> None:
    """Clear keys / Stop: every vessel lies at its placed spot again. ``update`` False: the caller updates the scene."""
    if not len(VM.settings(scene).ships):
        return
    keyed = [sh for sh in ships(scene) if is_keyed(sh)]
    if not keyed:
        return
    for sh in keyed:
        top = _top(sh)
        del top[KEYED]
        top["fr_key"] = ""
    QUIET[0] += not update
    try:
        VM.sync(scene)
    finally:
        QUIET[0] -= not update


def line_changed(scene) -> None:
    """A line or a speed was changed: the built animation is an older one ("changed – Build & play")."""
    from . import animation
    if scene.fresing.anim_baked and not animation._BAKING[0] and not scene.get(animation.STALE):
        scene[animation.STALE] = True


# =============================================================================
# what the user must know before Build
# =============================================================================


@reading
def notes(scene, sh) -> list[str]:
    """What ``sh`` does otherwise than its line asks (a turn too tight …), or why it does not sail."""
    tr, why = trip(scene, sh)
    if tr is None:
        return [why] if why else []
    out = [f"'{sh.name}': {n}" for n in tr.notes]
    h = hull(scene, sh)
    from . import drive_sea
    top = tr.fastest if isinstance(tr, drive_sea.Way) else max([p.speed for p in sh.points if p.use_speed] + [sh.speed]) * KNOT
    if h is not None and core.planing(top, h.length):
        out.append(f"'{sh.name}' is so fast for its length that it would rise onto the water: its motion on the waves "
                   "is a guess")
    return out


def _shown(ob) -> str:
    from . import build
    return str(ob.get(build.PROP_NAME, ob.name))


@reading
def cannot(scene) -> list[str]:
    """What cannot come along with a vessel that sails, by name: cables into the sea, hoses, cables and cylinders between
    a vessel and something else, a load that hangs on a crane of another vessel or ashore."""
    going = {sh.uid: sh.name for sh in sailing(scene)}
    if not going:
        return []
    s = scene.fresing
    who = assign(scene)
    want, _m = layout(scene, VM._still_owners(scene, VM.marked(scene)))
    for n, (_ob, cons) in want.items():            # (an empty that carries a load rides too)
        if n not in who:
            who[n] = next((uid for name, (uid, _r) in cons if name == VM.CON), None)

    def of(ob):
        return _above(ob, who)

    def apart(obs) -> str | None:
        """The name of a sailing vessel that takes only some of ``obs`` along."""
        got = {of(o) for o in obs if o is not None}
        return next((going[u] for u in got if u in going), None) if len(got) > 1 else None

    out = []
    for it in s.cables:
        if not it.enabled or it.part is None:
            continue
        ends = [sl.carrier for sl in it.contacts if getattr(sl, "carrier", None) is not None]
        if not it.drawn:
            ends.append(it.part)
        if it.b_kind == "SEA":
            u = next((of(o) for o in ends if of(o) in going), None)
            if u is not None:
                out.append(f"The cable '{it.name}' goes down into the sea and cannot follow '{going[u]}': its end on "
                           "the seabed stays behind. Switch the cable off, or let the vessel lie still")
                continue
        n = apart(ends)
        if n:
            out.append(f"The cable '{it.name}' runs from '{n}' to something that does not sail along: it would be pulled "
                       "out. Switch it off, or give both ends to the same vessel")
    for it in s.flex:
        if not it.enabled:
            continue
        n = apart([it.a_part, it.b_part] + [c.part for c in it.clips])
        if n:
            out.append(f"The hose '{it.name}' runs from '{n}' to something that does not sail along: it would be pulled "
                       "out. Switch it off, or give both ends to the same vessel")
    for it in s.cylinders:
        n = apart([it.frame, it.pin])
        if n:
            out.append(f"The cylinder '{it.name}' joins '{n}' to something that does not sail along")
    pl = s.lifting
    for ld in pl.loads:
        if ld.hang is None:
            continue
        from . import lifting_rig
        obs = lifting_rig.top_objects(ld)
        on = of(ld.hang)
        home = [_above(o.parent, who) for o in obs if o.parent is not None]
        if ld.hang.parent is not None:             # on the hook: it goes with the crane wherever that sails
            continue
        if on is None and any(u in going for u in home):
            u = next(u for u in home if u in going)
            out.append(f"The load '{ld.name}' of '{going[u]}' was set down ashore: it stays there when the vessel "
                       "sails away")
    roots = {c.name: c.root for c in pl.cranes if c.root is not None}
    for it in pl.multi_lifts:
        n = apart([roots.get(r.crane) for r in it.cranes])
        if n:
            out.append(f"The lift '{it.name}' has a crane on '{n}' and one that does not sail along: the load cannot "
                       "hang on both")
    from . import vessel_work, wake_fast
    mine = own(scene)
    if mine is not None and mine.uid in going and vessel_work.speed_now(scene) > 0.0 \
            and wake_fast._driven(scene) is None:         # (a drive's own speed counts, not the panel's: ``drive_sea.commands``)
        out.append(f"'{mine.name}' sails along its line, and Vessel at work lets the water run past it as well: set "
                   "Vessel at work to Still, or its speed to 0")
    return out


@reading
def meets(scene, step: float = 0.5) -> list[str]:
    """Vessels that run into each other along their lines (their outlines, not the parts: the clash check does those)."""
    from . import animation
    going = {sh.uid for sh in sailing(scene)}
    if not going:
        return []
    fleet = [(sh, hull(scene, sh)) for sh in ships(scene)]
    fleet = [(sh, h) for sh, h in fleet if h is not None]
    t0 = _first_second(scene)
    end = max(tr.t0 + tr.seconds for tr in (trip(scene, sh)[0] for sh, _h in fleet if sh.uid in going))
    a = _film(scene)
    if a is not None and len(a.blocks):            # (what comes after the film's end never shows)
        end = min(end, t0 + animation.length_seconds(a))
    t = np.arange(t0, min(end, t0 + 7200.0) + step, step)
    way = {}
    for sh, h in fleet:
        way[sh.uid] = trip(scene, sh)[0].track(t) if sh.uid in going else _still_track(scene, h, t)
    out = []
    for i, (a, ha) in enumerate(fleet):
        for b, hb in fleet[i + 1:]:
            if a.uid not in going and b.uid not in going:
                continue
            hit = _overlap(way[a.uid], ha, way[b.uid], hb)
            if hit.any():
                at = float(t[int(np.argmax(hit))] - t0)
                if at < step / 2:
                    out.append(f"'{a.name}' and '{b.name}' overlap where they were put: move one of them. A boat that "
                               "stands on the other's deck goes along when it is no vessel of its own")
                    continue
                out.append(f"'{a.name}' and '{b.name}' run into each other {at:.0f} s "
                           "after the start: give one another line, or let it start later")
    return out


def _overlap(ta, ha: Hull, tb, hb: Hull) -> np.ndarray:
    """Per time: do the two hulls' boxes overlap (a separating line along one of the four sides)?"""
    dx, dy = np.asarray(tb.x) - np.asarray(ta.x), np.asarray(tb.y) - np.asarray(ta.y)
    pa, pb = np.asarray(ta.psi), np.asarray(tb.psi)
    d = pb - pa
    c, s = np.abs(np.cos(d)), np.abs(np.sin(d))
    La, Ba, Lb, Bb = ha.length / 2, ha.beam / 2, hb.length / 2, hb.beam / 2
    hit = np.ones(len(dx), bool)
    for psi, L0, B0, L1, B1 in ((pa, La, Ba, Lb, Bb), (pb, Lb, Bb, La, Ba)):
        cc, ss = np.cos(psi), np.sin(psi)
        hit &= np.abs(dx * cc + dy * ss) < L0 + L1 * c + B1 * s
        hit &= np.abs(dy * cc - dx * ss) < B0 + L1 * s + B1 * c
    return hit


@reading
def problems(scene) -> list[str]:
    """Everything to say before Build (Build says it as well): each a sentence with the thing's name."""
    v = VM.settings(scene)
    if not len(v.ships):
        return []
    lines = [sh for sh in v.ships if sh.sails and len(sh.points)]
    if not VM.effective(scene):
        who = " and ".join(f"'{sh.name}'" for sh in lines[:3])
        if not lines:
            return []
        if scene.fresing.background not in VM.KINDS:
            return [f"{who} cannot sail without water: pick the Open sea or the Vessel deck under Background & "
                    "surroundings"]
        return [f"Vessel motion is off: {who} will not sail. Switch it on in 5 Scene & Render > Vessel motion"]
    out = [f"The line of '{sh.name}' has one point only: she stays where she lies until it has a second one"
           for sh in lines if len(sh.points) == 1]
    for sh in ships(scene):
        if has_line(sh) or hull(scene, sh) is None:
            got = notes(scene, sh)
            if not got and hull(scene, sh) is None:
                got = [f"'{sh.name}' has no model: give it one, or remove it from the list"]
            out += got
    from . import drive_sea
    return out + drive_sea.said(scene) + cannot(scene) + meets(scene)


@reading
def web_left_out(scene) -> list[str]:
    """What the 3D page says beside Export… (``web3d.hooks``) when the vessels lie still on it (task 0844b: they sail there
    with the tick Sailing vessels)."""
    from . import web3d_sail
    names = [sh.name for sh in sailing(scene)]
    if not names or web3d_sail.goes(scene):
        return []
    who = ", ".join(f"'{n}'" for n in names[:3]) + (" …" if len(names) > 3 else "")
    return [f"The way {who} {'sail' if len(names) > 1 else 'sails'}: on this page every vessel lies where it was put "
            "(tick Sea, Vessel motion, Sailing vessels and Animation to take it along)"]


WEB_LEFT = web_left_out


@reading
def page_modes(scene, modes: dict) -> dict:
    """``vessel_motion.modes`` for the 3D page: its one vessel is the scene's own, lying along x; what goes with another
    vessel stands still there."""
    mine = own(scene)
    h = hull(scene, mine) if mine is not None else None
    uid = mine.uid if h is not None and abs(math.sin(h.psi)) < 0.01 else None
    want, _m = layout(scene, VM._still_owners(scene, VM.marked(scene)))
    out = dict(modes)
    for name, (_ob, cons) in want.items():
        if any(c == VM.CON and at[0] != uid for c, at in cons):
            out[name] = "STILL"
    return out


def to_rest(scene, point) -> Vector:
    """A point clicked on a vessel or beside it: where it is when every vessel lies where it was put."""
    p = Vector(point)
    for sh in ships(scene):
        h, piv = hull(scene, sh), _target(scene, sh, "pivot")
        if h is None or piv is None:
            continue
        r = piv.matrix_world.inverted_safe() @ p
        if h.inside(r.x, r.y) <= MARGIN:
            return r
    return p


# =============================================================================
# the list: adding, removing, who goes along (the operators and the panel call these)
# =============================================================================


def _new_uid(scene) -> str:
    known = {sh.uid for sh in VM.settings(scene).ships}
    while True:
        u = uuid.uuid4().hex[:8]
        if u not in known:
            return u


def _row(scene, name: str):
    v = VM.settings(scene)
    names = {sh.name for sh in v.ships}
    base, n = name, 2
    while name in names:
        name, n = f"{base} {n}", n + 1
    sh = v.ships.add()
    sh.uid, sh.name = _new_uid(scene), name
    v.ships_index = len(v.ships) - 1
    return sh


def give(scene, objs, to: str) -> int:
    """``objs`` go along with the vessel ``to`` (its uid), stand still (ASHORE) or have no choice of their own again ("").
    A part stands for its whole model. Returns how many changed. The caller syncs (``VM.changed``)."""
    from . import build
    v = VM.settings(scene)
    n, seen, other = 0, set(), {to}
    for ob in objs:
        root = build.model_root_of(ob) if ob.get(build.PROP_KIND) else None
        ob = root or ob
        if ob.name in seen or ob.get(VM.TAG) is not None or (root is None and hangs_on(ob) is not None):
            continue
        seen.add(ob.name)
        if root is None:
            if str(ob.get(SHIP, "")) != to:
                n += 1
                if to:
                    ob[SHIP] = to
                else:
                    del ob[SHIP]
            continue
        uid = str(ob.get(build.PROP_UID, ob.name))
        i = next((i for i, t in enumerate(v.belongs) if t.uid == uid), None)
        if to == (v.belongs[i].ship if i is not None else ""):
            continue
        n += 1
        other.add(v.belongs[i].ship if i is not None else "")
        if i is not None and not to:
            v.belongs.remove(i)
            continue
        t = v.belongs[i] if i is not None else v.belongs.add()
        t.uid, t.label, t.ship = uid, _shown(ob), to
    if n:
        for sh in v.ships:                         # (its hull is made of other models now)
            if len(other) > 1 and sh.uid in other:
                sh.m_length = 0.0
        if sailing(scene):
            line_changed(scene)
    return n


def hangs_on(ob):
    """The model that ``ob`` (a light, a prop) hangs on in Blender's tree: it goes wherever that goes. Else None."""
    from . import build
    up = ob.parent
    while up is not None:
        if up.get(build.PROP_KIND):
            return build.model_root_of(up)
        up = up.parent
    return None


def add(scene, objs=(), name: str = ""):
    """A new vessel made of the models of ``objs``; with the Vessel deck under them (or no ``objs``) the scene's own vessel
    becomes one of the list. What moved with the scene's vessel until now goes on doing so. Returns the ``FRShip``."""
    from . import build
    v, s = VM.settings(scene), scene.fresing
    if s.background not in VM.KINDS:
        raise ValueError("Vessels sail on the Open sea or the Vessel deck: pick one under Background & surroundings first")
    roots = []
    for ob in objs:
        r = build.model_root_of(ob) if ob.get(build.PROP_KIND) else None
        if r is not None and r not in roots:
            roots.append(r)
    deck = s.background == "DECK"
    h = VM.hull(scene) if deck else None
    on_deck = [r for r in roots if h is not None and _on(h, _foot(scene, r))]
    if not roots and not deck:
        raise ValueError("Select the vessel's model first: click it in the view or in 2 Structure")
    was_on = VM.effective(scene)
    mine = own(scene)
    there = {sh.uid: sh for sh in v.ships for r in roots if sh.m_root == str(r.get(build.PROP_UID, r.name))
             and not _deck_hull(scene, sh)}
    if len(there) == 1 and all(t in there for t in _given(scene, roots)):
        sh = next(iter(there.values()))
        v.ships_index = list(v.ships).index(sh)
        return sh
    if there:
        raise ValueError(f"'{next(iter(there.values())).name}' is a vessel already: select only models that are none yet, "
                         "or remove it from the list first")
    others = [r for r in build.model_roots(scene) if r not in roots]
    if mine is None and (deck and (not roots or on_deck) or (was_on and not len(v.ships))):
        alone = not deck and not others            # what moved until now is just what was picked: that one it is
        mine = _row(scene, name if name and (not roots or on_deck or alone) else
                    _shown(roots[0]) if alone else ("Vessel" if deck else "My vessel"))
        mine.own = True
        mine.auto_size, mine.length, mine.beam, mine.roll_period = v.auto_size, v.length, v.beam, v.roll_period
        if was_on:
            give(scene, others, mine.uid)
    if on_deck or not roots or (mine is not None and not deck and not others):
        give(scene, roots, mine.uid)
        sh = mine
    else:
        sh = _row(scene, name or _shown(roots[0]))
        give(scene, roots, sh.uid)
    uid = sh.uid
    if not v.enabled:
        v.enabled = True                           # (makes the sea's swell and the rigs)
    else:
        VM.changed(scene)
    return ship(scene, uid)


def _given(scene, roots) -> list:
    """Per root the vessel the user gave it to ("" = none)."""
    from . import build
    by = {t.uid: t.ship for t in VM.settings(scene).belongs}
    return [by.get(str(r.get(build.PROP_UID, r.name)), "") for r in roots]


def _on(h: dict, p) -> bool:
    return abs(p.x - h["middle"][0]) <= h["length"] / 2 + MARGIN and abs(p.y - h["middle"][1]) <= h["beam"] / 2 + MARGIN


def remove(scene, uid: str) -> None:
    """Takes a vessel off the list; its model stays where it is. With only the scene's own vessel left, and no line, the
    list is empty again: vessel motion as before."""
    v = VM.settings(scene)
    i = next((i for i, sh in enumerate(v.ships) if sh.uid == uid), None)
    if i is None:
        return
    was_own = v.ships[i].own
    v.ships.remove(i)
    rest = v.ships[0] if len(v.ships) == 1 else None
    if rest is not None and rest.own and not len(rest.points):
        v.ships.clear()
        was_own = True
    known = {sh.uid for sh in v.ships}
    for i in reversed(range(len(v.belongs))):
        if v.belongs[i].ship not in known and (v.belongs[i].ship != ASHORE or not known):
            v.belongs.remove(i)
    for ob in scene.objects:
        c = ob.get(SHIP)
        if c is not None and c not in known and (c != ASHORE or not known):
            del ob[SHIP]
    v.ships_index = max(0, min(v.ships_index, len(v.ships) - 1))
    if not len(v.ships) and not was_own:
        v.enabled = False                          # (it was switched on for the vessel that is gone)
    else:
        VM.changed(scene)


def set_line(sh, points) -> None:
    """The line of ``sh``: (x, y) places in the scene (m), or dicts with ``at`` and any of ``speed`` (knots), ``stop``
    (seconds), ``astern``."""
    sh.points.clear()
    for q in points:
        p = sh.points.add()
        d = q if isinstance(q, dict) else {"at": q}
        p.at = [float(c) for c in d["at"][:2]]
        if d.get("speed") is not None:
            p.use_speed, p.speed = True, float(d["speed"])
        if d.get("stop") is not None:
            p.stop, p.stop_time = True, float(d["stop"])
        p.astern = bool(d.get("astern", False))
    sh.points_index = 0


def start_of(scene, sh) -> tuple | None:
    """(x, y) in the scene where a line that begins where ``sh`` lies must start: the point of the hull that follows the
    line (``core.vessel_track.PIVOT``: ahead of her middle)."""
    h = hull(scene, sh)
    if h is None:
        return None
    d = track_core.Ship(length=h.length).ahead
    return h.mid.x + d * math.cos(h.psi), h.mid.y + d * math.sin(h.psi)


def after_model_update(scene, mapping: dict) -> list[str]:
    """A model was updated or removed: the vessels keep their models by the new part ids."""
    v = VM.settings(scene)
    out = []
    if not len(v.ships):
        return out
    for i in reversed(range(len(v.belongs))):
        t = v.belongs[i]
        new = mapping.get(t.uid)
        if new is None:
            continue
        if new.startswith("gone:"):
            sh = ship(scene, t.ship)
            if sh is not None:
                left = any(x.ship == sh.uid and x.uid != t.uid for x in v.belongs)
                if not left and not _deck_hull(scene, sh):
                    out.append(f"The vessel '{sh.name}' has lost its model '{t.label}': give it another one, or remove it "
                               "from the list (5 Scene & Render > Vessel motion)")
            v.belongs.remove(i)
        else:
            t.uid = new
    for sh in v.ships:
        sh.m_length = 0.0
    _MID.clear()
    return out


def signature(scene) -> tuple:
    """What decides who goes along, cheap enough for every scene update: the choices and where things stand."""
    from . import panel_cache
    v = VM.settings(scene)
    if not len(v.ships):
        return ()
    col = bpy.data.collections.get(VM._surroundings().PROPS_COLLECTION)

    def at(ob):
        m = ob.matrix_basis
        return (ob.name, round(m[0][3], 3), round(m[1][3], 3), round(m[2][3], 3),
                *(round(m[i][j], 4) for i in range(3) for j in range(3)))
    return (len(v.ships), len(v.belongs), tuple(at(r) for r in panel_cache.model_roots(scene)),
            tuple(at(o) for o in col.objects) if col is not None else ())
