"""Material that parts carry in the app (task 0898b): what lies in a bed, bucket, hopper, drum or tank moves along, runs out when
the part tips or opens, falls, and lands in the next one or on the ground. The numbers are ``core/carried.py``'s.

**The choices** are ``scene.fresing.carried`` (``carried_settings.py``). A part that says itself what its inside is
(``core/carried_marks.MARK``: the app's own vehicles) is taken as it says; for any other the inside is found from its shape.
**Nothing of the material is saved.**

**One engine with the live ground** (``soil.py``): its ``Run`` reads the places, works a film out in a timer, keeps its states,
goes on by hand and puts back at Ctrl+Z. Here is what it steps instead of ``core.soil.Sim`` when parts carry something:
``Both`` = that ground and the containers together. The movers after the tools: a body per container, then the flaps
(``Hold.movers``); a picture of a film has two rows of numbers more (``steps_at``: the steps Fill and Empty). Without a part
that moves the ground: ``carried_alone.Alone``, the same engine on whatever floor is there. Drawing: ``carried_draw.py``.

It looks right; it is no calculation of weight, forces or flow."""

from __future__ import annotations

import hashlib
import json
import math
import time

import bpy
import numpy as np

from ..core import carried as K
from ..core import carried_marks as CM
from ..core import soil as C

from . import build
from .carried_settings import NAME_OF

SAY = "It looks right, but it is no calculation of weight, forces or flow"
GROUND = 14                        # so many things ``soil.Sim.keep`` gives; ours come after them
CALM, CREEP = 25, 0.003            # … it is at rest when in 25 ticks less than 0.3 % of its room moved
REST = 500                         # ticks of 0.04 s: a bed that is tipped by hand runs out for so long at most
HAND_SPEED = 2.0                   # m/s: a part dragged by hand counts as moved no faster (nothing is thrown out by a quick drag)
PLAN = "fr_carry_plan"             # on the scene while an animation is built: what its steps Fill and Empty do, in frames
MOST = 50
WIDE = 45.0                        # deg a flap turns until it counts as wide open, when nothing says more
FALLS = 1.2                        # m over the edge: from there a Fill step pours
WORDS = (("BUCKET", ("BUCKET", "SCOOP", "SHOVEL", "BAK", "LOEFFEL", "LÖFFEL", "SCHAUFEL")),
         ("GRAB", ("GRAB", "CLAMSHELL", "GRIJPER", "GREIFER")), ("HOPPER", ("HOPPER", "SILO", "TRECHTER", "TRICHTER", "BUNKER")),
         ("DRUM", ("DRUM", "MIXER", "TROMMEL")), ("TANK", ("TANK", "CISTERN", "BOILER", "KESSEL")))
NOT_ONE = ("CYLINDER", "CILINDER", "ZYLINDER", "PIN", "PEN", "BOLZEN", "ROD", "STANG", "STANGE", "LINK", "ARM", "FRAME", "MOTOR")
FLAPS = ("GATE", "TAILGATE", "FLAP", "DOOR", "SLIDE", "SHUTTER", "KLEP", "LAADKLEP", "ACHTERKLEP", "ZIJKLEP", "SCHUIF", "KLAPPE", "SCHIEBER", "HECKKLAPPE")

_SHAPES: dict = {}                 # geometry -> ("Shape" …) or the words why there is none (found once: 0.02 – 0.2 s)


def settings(scene):
    return getattr(getattr(scene, "fresing", None), "carried", None)


def rows(scene) -> list:
    from . import soil
    s = settings(scene)
    return [it for it in s.parts if soil.alive(scene, it.part)] if s is not None else []


def wanted(scene) -> bool:
    s = settings(scene)
    return s is not None and s.show and len(s.parts) > 0 and any(it.part is not None for it in s.parts)


def row_of(scene, ob):
    s = settings(scene)
    return next((it for it in s.parts if it.part == ob), None) if s is not None and ob is not None else None


def by_uid(scene, uid: str):
    s = settings(scene)
    return next((it for it in s.parts if it.uid == uid), None) if s is not None and uid else None


def movers_in(key) -> tuple:
    """The movers behind a ``Hold.key``, in the order of ``Hold.movers``."""
    return () if key is None else (*(b[1] for b in key[0]), *(f[0] for b in key[0] for f in b[6]))


def without_heaps(state) -> tuple:
    """A kept state for another floor: only what lies in the containers."""
    return (*state[:GROUND], (*state[GROUND][:2], None)) if len(state) > GROUND else state


def loads_of(run) -> dict | None:
    """{a container's key: what lies in it} of an engine that gives way to another one."""
    if run is None or run.film is not None or not isinstance(run.sim, Both):
        return None
    return {k[:-1]: c.keep() for k, c in zip(run.sim.names, run.sim.world.containers)}


def changed(scene) -> None:
    from . import soil
    soil.changed(scene)


def digs_changed(scene, row) -> None:
    """A part that digs is ticked in the live ground too."""
    from . import ops_soil, soil
    if row.digs and soil.alive(scene, row.part) and soil.row_of(scene, row.part) is None:
        row["digs_ticked"] = bool(ops_soil.tick(scene, [row.part]))
        s = soil.settings(scene)
        if not s.show and row.digs_ticked and len(s.parts) == 1:
            s.show = True                                      # (it was off with nothing in it: digging needs a ground)
    elif not row.digs and row.digs_ticked:                     # (only what this tick put there goes with it)
        row["digs_ticked"] = False
        ops_soil.tick(scene, [row.part], on=False)
    changed(scene)


# ---------------------------------------------------------------------------------------------------- a part's inside

def marked(scene, ob):
    """(the mesh that says what it carries, its text) – ``ob`` itself or below it. None: it says nothing."""
    from . import soil
    for o in [ob, *soil._meshes(scene, ob)]:
        text = o.get(CM.MARK)
        if isinstance(text, str) and CM.read(text) is not None:
            return o, text
    return None


def words_of(ob) -> list:
    from . import soil
    return "".join(c if c.isalpha() else " " for c in soil.shown_name(ob).upper()).split()


def guess(scene, ob) -> str:
    """What a part is, by what it says itself, else by its name."""
    got = marked(scene, ob)
    if got is not None:
        return CM.read(got[1])["kind"]
    names = words_of(ob)
    if any(w in NOT_ONE for w in names):                       # (a BUCKET CYLINDER is no bucket)
        return "BED"
    return next((k for k, ws in WORDS if any(w in ws or w.rstrip("SN") in ws for w in names)), "BED")


class Body:
    """One container as the project says it: the mover it rides on, where its own axes lie on that, its inside, its flaps."""
    __slots__ = ("row", "mover", "on", "shape", "gates", "drum", "flaps", "kind", "full", "tool", "key", "name", "up", "made", "what")

    @property
    def kind_name(self) -> str:
        return NAME_OF[self.kind]

    def container(self, digs=()):
        # (every world has containers of its own; they share the shape)
        return K.Container(self.shape, self.kind_name, self.full, None, self.gates, digs, self.drum, 1.0, self.name)


class Flap:
    """What shuts lid ``lid`` of a body: its mover, how it stands on the body when shut, how far it moves until wide open."""
    __slots__ = ("mover", "lid", "rest", "at", "full", "slides")

    def open(self, B, G) -> float:
        rel = np.linalg.inv(B) @ G @ np.linalg.inv(self.rest)
        if self.slides:
            much = float(np.linalg.norm(rel[:3, :3] @ self.at + rel[:3, 3] - self.at))
        else:
            much = math.degrees(math.acos(min(max((np.trace(rel[:3, :3]) - 1) / 2, -1.0), 1.0)))
        return 0.0 if much < 1e-3 else min(much / self.full, 1.0)


def _groups(scene, ob) -> dict:
    """{what carries it: its meshes (mesh, place on it)} of a part or sub-assembly."""
    from . import soil
    out: dict = {}
    for o in soil._meshes(scene, ob):
        top, rel = soil._chain(o, ob)
        out.setdefault(top.name, (top, []))[1].append((o, rel))
    return out


def _mover(top, obs, row: int, name: str):
    """A mover for ``soil.Run``: where it stands in a picture, and its points for the room it needs."""
    from . import logic, soil
    sh = soil.Shape()
    sh.row, sh.top, sh.name, sh.press, sh.takes = row, top, name, False, 0.0
    sh.obs = sorted(obs, key=lambda t: t[0].name)
    size = soil._split(logic.world(top))[1]
    sh.size = np.where(np.abs(np.abs(size) - 1.0) < 1e-5, np.sign(size), np.round(size, 6))
    sh.hide = next((o for o, _r in sh.obs if soil._hide_curve(o) is not None), None)
    h = hashlib.blake2b(digest_size=12)
    h.update(repr((top.name, sh.size.tolist(), soil._hide_key(sh.hide) if sh.hide is not None else ())).encode())
    for o, rel in sh.obs:
        h.update(repr((build.mesh_id(o.data), len(o.data.vertices))).encode())
        h.update(np.round(rel, 6).tobytes())
    sh.key = h.hexdigest()
    return sh


def _points(sh) -> None:
    from . import soil
    if getattr(sh, "verts", None) is None:
        vs, ts, n = [], [], 0
        for o, rel in sh.obs:
            v, t = soil._arrays(o)
            vs.append((v @ rel[:3, :3].T + rel[:3, 3]) * sh.size)
            ts.append(t + n)
            n += len(v)
        sh.verts, sh.tris = np.concatenate(vs), np.concatenate(ts)


def _drawn(ob) -> np.ndarray:
    """Where it stands as the model was drawn, every joint at 0 – whatever the machine does now (0898b: with the joints as they are, a
    bed whose tailgate stood open had no inside)."""
    from . import paths
    return paths._cad(ob, {})


def _rest(sh) -> np.ndarray:
    """A mover's place in the CAD pose, without its size."""
    M = _drawn(sh.top)
    B = np.eye(4)
    B[:3, :3], B[:3, 3] = M[:3, :3] / sh.size, M[:3, 3]
    return B


def joint_on(scene, top):
    """The joint that moves this mover: the first one on its way up."""
    from . import soil
    at = {j.motion: j for j in scene.fresing.joints if j.motion is not None}
    p = top
    while p is not None:
        if p in at:
            return at[p]
        if p is not top and soil._moves(p):
            return None
        p = p.parent
    return None


def _plate(v, t):
    """The flat rectangle a flap fills: its corners (its own points' axes), the way through it."""
    n = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    a = np.linalg.norm(n, axis=1)
    n, a = n[a > 1e-12] / a[a > 1e-12, None], a[a > 1e-12]
    way, k = np.unique(np.round(n * np.where((n * (1.0, 1e-3, 1e-6)).sum(1) < 0, -1, 1)[:, None], 2) + 0.0, axis=0, return_inverse=True)
    z = way[int(np.argmax(np.bincount(k.reshape(-1), a)))]
    z = z / np.linalg.norm(z)
    e = np.eye(3)[2 if abs(z[2]) < 0.8 else 0]                  # its rectangle stands upright, or lies along x
    x = np.cross(e, z)
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    p = v @ np.array([x, y, z]).T
    lo, hi = p.min(0), p.max(0)
    mid = (lo[2] + hi[2]) / 2
    c = [(lo[0], lo[1], mid), (hi[0], lo[1], mid), (hi[0], hi[1], mid), (lo[0], hi[1], mid)]
    return np.array(c) @ np.array([x, y, z]), z


def _shuts(body_, corners, way):
    """The flap's rectangle as a lid: it lies against the body's rim (a flap hangs a few cm before it), a little wider than drawn."""
    at, k = float(corners[0] @ way), body_ @ way
    to = min(max(at, float(k.min()) + 0.002), float(k.max()) - 0.002)
    mid = corners.mean(0)
    return mid + (corners - mid) * 1.02 + way * (to - at)


def _how(scene, flap_top, B, corners, up) -> tuple:
    """(which way it opens, does it slide, how far until wide open) from the joint of the flap. ``B``: the body in the CAD pose."""
    j = joint_on(scene, flap_top)
    mid, tall = corners.mean(0), float(np.ptp(corners @ up))
    if j is None:
        return "bottom", False, WIDE
    from . import soil
    A = np.linalg.inv(B) @ _drawn(j.motion)
    axis, at = A[:3, 2] / np.linalg.norm(A[:3, 2]), A[:3, 3]
    if j.kind == "SLIDE":
        lo, hi = (float(j.slide_min), float(j.slide_max)) if j.use_limits else (0.0, 0.0)
        far = hi if abs(hi) >= abs(lo) else lo
        full = min(abs(far), max(tall, 0.05)) if far else max(tall, float(np.ptp(corners, 0).max()) * 0.5, 0.05)
        return ("top" if float(axis @ up) * (far or 1.0) < -1e-6 else "bottom"), True, full
    lo, hi = (float(j.rot_min), float(j.rot_max)) if j.use_limits else (0.0, 0.0)
    full = min(max(abs(math.degrees(lo)), abs(math.degrees(hi))) or WIDE, 90.0)
    if abs(float(axis @ up)) > 0.7:
        return "side", False, full
    d = at - mid
    d = d - axis * (d @ axis)                                   # the hinge line's nearest point to the middle
    return ("bottom" if float(d @ up) >= 0 else "top"), False, full


def _parts_of(scene, row):
    """(the meshes that are the container with their mover, the flap's group or None, the mark or None) of a row."""
    from . import soil
    ob = row.part
    groups = _groups(scene, ob)
    if not groups:
        raise ValueError(f"{soil.shown_name(ob)} is hidden, or has no shape")
    got = marked(scene, ob)
    if got is not None:
        o, text = got
        top, rel = soil._chain(o, ob)
        return (top, [(o, rel)]), None, text
    own = groups.get(ob.name) or max(groups.values(), key=lambda g: sum(len(o.data.polygons) for o, _r in g[1]))
    flap = None
    if row.gate is not None and soil.alive(scene, row.gate):
        more = _groups(scene, row.gate)
        flap = more.get(row.gate.name) or next(iter(more.values()), None)
        if flap is not None and flap[0] == own[0]:              # (it moves with the bed itself: no joint of its own yet)
            names = {o.name for o, _r in flap[1]}
            own = (own[0], [q for q in own[1] if q[0].name not in names] or own[1])
    return own, flap, None


def _named_flap(o) -> bool:
    return any(w in FLAPS or w.rstrip("SN") in FLAPS for w in words_of(o))


def flaps_of(scene, ob) -> list:
    """The parts that may shut ``ob``, the likeliest first: at it, called a gate or moving on it by a joint of their own. Whether one
    really does is seen in the inside it leaves (``ops_carried.choices``)."""
    from . import logic, soil
    from .ops_soil import FRESING_OT_soil_group
    groups = _groups(scene, ob)
    if not groups:
        return []
    own = groups.get(ob.name) or max(groups.values(), key=lambda g: sum(len(o.data.polygons) for o, _r in g[1]))
    mine = {o.name for o, _r in own[1]}
    up = FRESING_OT_soil_group.above(ob)
    near = [o for _t, obs in groups.values() for o, _r in obs]
    near += [o for o in (logic.cached_tree(scene).descendants(up) if up is not None else ()) if o.type == "MESH"]
    lo, hi = _box([o for o, _r in own[1]])
    slack = 0.06 * float((hi - lo).max()) + 0.02
    got = {}
    for o in near:
        if o.name in mine or o.name in got or not len(o.data.polygons) or not soil.alive(scene, o):
            continue
        a, z = _box([o])
        if (a > hi + slack).any() or (z < lo - slack).any():
            continue
        top, _r = soil._chain(o, None)
        rides = top != own[0] and top.parent is not None and soil._chain(top.parent, None)[0] == own[0]
        if _named_flap(o) or rides:
            got[o.name] = (not _named_flap(o), not rides, -float(np.prod(np.sort(z - a)[1:])), o)
    return [g[3] for g in sorted(got.values(), key=lambda g: g[:3])]


def _box(obs) -> tuple:
    p = []
    for o in obs:
        M = _drawn(o)
        p.append(np.array(o.bound_box) @ M[:3, :3].T + M[:3, 3])
    p = np.concatenate(p)
    return p.min(0), p.max(0)


def _upright(ob) -> np.ndarray:
    """"Up" for a part's inside, in the world: as its machine stands now – a model drawn lying and turned upright with Place is
    filled from above – but not a little off when it drives up a slope or rolls on a ship: the nearest axis of the machine."""
    from . import logic
    root = build.model_root_of(ob) or ob
    while root.parent is not None and build.model_root_of(ob) is None:
        root = root.parent
    R = np.array(logic.world(root), np.float64)[:3, :3]
    R = R / np.linalg.norm(R, axis=0)
    u = R.T @ (0.0, 0.0, 1.0)
    k = int(np.argmax(np.abs(u)))
    if abs(u[k]) > 0.85:
        u = np.sign(u[k]) * np.eye(3)[k]
    return R @ (u / np.linalg.norm(u))


def _round_about(v, axis, at) -> bool:
    """Is it a round thing about this axis? Its farthest points all round lie about equally far (a drum, not the truck under it)."""
    d = v - at
    d = d - np.outer(d @ axis, axis)
    e = np.cross(axis, np.eye(3)[int(np.argmin(np.abs(axis)))])
    e /= np.linalg.norm(e)
    r = np.linalg.norm(d, axis=1)
    k = (np.floor(np.arctan2(d @ np.cross(axis, e), d @ e) / (2 * math.pi) * 6).astype(int)) % 6
    far = np.zeros(6)
    np.maximum.at(far, k, r)
    return bool(far.min() > 0.7 * far.max())


def body(scene, row, n: int) -> tuple:
    """(``Body``, its flaps' movers). Raises ``ValueError`` (``K.NoInside`` too) in plain words."""
    from . import soil
    (top, obs), flap, text = _parts_of(scene, row)
    b = Body()
    b.row, b.name, b.flaps, b.drum, b.tool = row.uid, soil.shown_name(row.part), [], None, None
    b.kind, b.full, b.what = row.kind, float(row.full) / 100.0, row.what
    b.mover = _mover(top, obs, n, b.name)
    b.made = None
    b.on = np.eye(4)
    B = _rest(b.mover)
    b.up = up = B[:3, :3].T @ _upright(row.part)
    if text is not None:
        _marked_body(scene, b, obs[0], text)
    elif row.what == "DRUM":
        j = joint_on(scene, top)
        if j is None or j.kind == "SLIDE":
            raise ValueError(f"{b.name} needs a joint that turns it: make one in 4 Motion > Joints first")
        sign = 1 if row.turns == "PLUS" else -1
        A = np.linalg.inv(B) @ _drawn(j.motion)
        turns = tuple(np.round(A[:3, 2] / np.linalg.norm(A[:3, 2]), 6))
        at = tuple(np.round(A[:3, 3], 5))

        def make():
            _points(b.mover)
            if not _round_about(b.mover.verts, np.array(turns), np.array(at)):
                raise ValueError(f"{b.name} needs a joint that turns it: {j.name} moves it, but not round its own middle")
            shape, axis = K.drum_of(b.mover.verts, b.mover.tris, turns, at, None, b.name)
            return shape, None, K.Drum(tuple(axis), at, sign if float(np.dot(axis, turns)) > 0 else -sign), None
        b.shape, b.gates, b.drum, _l = _kept((b.mover.key, "DRUM", sign, turns, at), make)
    else:
        lids, how = [], None
        fm = None
        if flap is not None:
            fm = _mover(flap[0], flap[1], n, soil.shown_name(row.gate))
            rest = np.linalg.inv(B) @ _rest(fm)
        key = (b.mover.key, row.what, row.opens, tuple(np.round(up, 4) + 0.0), None if fm is None else (fm.key, np.round(rest, 6).tobytes()))

        def make():
            nonlocal lids, how
            _points(b.mover)
            gates = ()
            if fm is not None:
                _points(fm)
                corners = _shuts(b.mover.verts, *_plate(fm.verts @ rest[:3, :3].T + rest[:3, 3], fm.tris))
                lids = [CM._flat(corners)]
                gates = None
                how = corners
            shape = K.Shape(b.mover.verts, b.mover.tris, None if row.what == "BUCKET" else up, lids, name=b.name)
            return shape, gates, None, how
        b.shape, _g, _d, corners = _kept(key, make)
        b.gates = ()
        if fm is not None:
            way, slides, full = _how(scene, flap[0], B, corners, up)
            b.gates = (K.Gate(way if row.opens == "AUTO" else row.opens),)
            if flap[0] != top:                                 # (else it moves with the bed: only a step opens it)
                b.flaps = [_flap(fm, 0, rest, corners.mean(0), full, slides)]
    b.key = (row.uid, b.mover.key, b.kind, round(b.full, 4), repr(b.gates), repr(b.drum),
             tuple((f.mover.key, round(f.full, 4), f.slides) for f in b.flaps), row.what)
    return b


def _flap(mover, lid, rest, at, full, slides) -> Flap:
    f = Flap()
    f.mover, f.lid, f.rest, f.at, f.full, f.slides = mover, lid, rest, at, max(float(full), 1e-3), bool(slides)
    return f


def _marked_body(scene, b, one, text) -> None:
    """The inside as the part itself says it: in the part's own axes."""
    from . import logic, soil
    o, rel = one
    d = CM.read(text)
    A = np.eye(4)
    A[:3] = rel[:3] * b.mover.size[:, None]
    b.on, size = soil._split(A)
    if np.abs(size - 1.0).max() > 1e-4:
        raise ValueError(f"{b.name} was made larger or smaller: what it says about its inside no longer fits")
    b.name = d["name"] or b.name

    def make():
        v, t = soil._arrays(o)
        c = CM.container(text, v, t, name=b.name)
        return c.shape, c.gates, c.drum, None
    b.shape, b.gates, b.drum, _h = _kept((b.mover.key, text), make)
    b.up = b.on[:3, :3] @ b.shape.up
    root = build.model_root_of(o)
    near = [q for q in ([root] if root is not None else []) for q in logic.cached_tree(scene).descendants(q)] if any(
        q["by"] for q in d["lids"]) else []
    B = _rest(b.mover) @ b.on
    for i, lid in enumerate(d["lids"]):
        if not lid["by"] or lid["always"]:
            continue
        part = _nearest_named(near, lid["by"], o)
        if part is None:
            continue
        top, r = soil._chain(part, root)
        if top == b.mover.top:
            continue
        m = _mover(top, [(part, r)] if part.type == "MESH" else [(o, np.eye(4))], b.mover.row, lid["by"])
        corners = np.array(lid["corners"])
        way, slides, full = _how(scene, top, B, corners, b.shape.up)
        b.flaps.append(_flap(m, i, np.linalg.inv(B) @ _rest(m), corners.mean(0), lid["full"] or full, slides))


def _nearest_named(obs, name: str, ob):
    """The part of that name in the same vehicle: the one that shares the most of the way up (two trucks, two tailgates)."""
    from . import soil

    def up(o):
        out = []
        while o is not None:
            out.append(o.name)
            o = build.above(o)
        return out[::-1]
    mine, best = up(ob), None
    for o in obs:
        shown = soil.shown_name(o)
        if shown == name or shown.startswith(name + " v"):
            much = sum(1 for a, b in zip(mine, up(o)) if a == b)
            if best is None or much > best[0]:
                best = (much, o)
    return best[1] if best is not None else None


def _kept(key, make):
    got = _SHAPES.get(key)
    if got is None:
        try:
            got = make()
        except ValueError as exc:
            got = str(exc)
        while len(_SHAPES) > 200:
            _SHAPES.pop(next(iter(_SHAPES)))
        _SHAPES[key] = got
    if isinstance(got, str):
        raise ValueError(got)
    return got


# ---------------------------------------------------------------------------------------------------- all of a scene

class Hold:
    """What a scene's parts carry: bodies, movers, the sources of its steps, and what draws them."""

    def __init__(self):
        self.bodies: list = []
        self.movers: list = []             # the bodies' movers, then the flaps'
        self.said: list = []
        self.key = ()
        self.plan: list = []               # the built steps Fill and Empty that work on a body that is there
        self.sources: list = []
        self.sheets = None
        self.clock = 0.0

    def frame(self, places, tools: int) -> K.Frame:
        """The core's picture from the places ``soil.Run`` read (tools, movers, and in a film the steps' two rows)."""
        nb = len(self.bodies)
        at = places[tools:tools + nb]
        flaps = places[tools + nb:tools + len(self.movers)]
        more = places[tools + len(self.movers):]
        rates, opens = (more[0].reshape(-1), more[1].reshape(-1)) if len(more) == 2 else ((), ())
        bodies, gates, k = [], [], 0
        for n, (b, M) in enumerate(zip(self.bodies, at)):
            P = None if M is None else M @ b.on
            bodies.append(P)
            g = [0.0] * len(b.gates or ())
            for f in b.flaps:
                G = flaps[k]
                k += 1
                if P is not None and G is not None:
                    g[f.lid] = max(g[f.lid], f.open(P, G))
            if len(opens) and opens[n] > 0:
                g = [max(x, float(opens[n])) for x in g]
            gates.append(tuple(g))
        sources = []
        for (n, _s), rate in zip(self.sources, rates):
            P = bodies[n]
            sources.append(None if P is None or rate == 0.0 else (self._over(self.bodies[n], P), float(rate)))
        return K.Frame(bodies, gates, places[:tools], sources)

    @staticmethod
    def _over(b, P):
        """Where a Fill step pours: straight over the middle of its opening."""
        at = P[:3, :3] @ b.shape.mouth_at + P[:3, 3]
        if b.drum is not None:
            return at
        return at + (0.0, 0.0, FALLS)

    def steps_at(self, scene, frame: int) -> list:
        """The steps Fill and Empty in one picture: m3 a second per source, how far each body's lids are opened."""
        rates, opens = np.zeros(max(len(self.sources), 1)), np.zeros(max(len(self.bodies), 1))
        from .soil import first_frame
        fps = scene.render.fps / scene.render.fps_base
        for k, (n, q) in enumerate((n, q) for n, q in self.plan if q.get("source") is not None):
            a = max(q["f0"], first_frame(scene) + 1)               # (no time goes by in the film's first picture)
            z = max(q["f1"], a + 1)
            if a <= frame < z:
                rates[k] = q["m3"] * fps / (z - a)
        for n, q in self.plan:
            if q.get("source") is None and q["f0"] <= frame < q["f1"]:
                t = (frame - q["f0"]) / fps
                opens[n] = max(opens[n], min(1.0, 0.1 + t / 0.6))
        return [rates, opens]

    def due(self, dt: float) -> bool:
        """By hand: is it time for the next ``dt`` seconds of flowing?"""
        now = time.perf_counter()
        if now < self.clock:
            return False
        self.clock = max(self.clock + dt, now - 0.25)     # (a slow picture: it catches up)
        return True

    # ---- drawing
    def drawing(self, scene) -> None:
        from . import carried_draw
        self.sheets = carried_draw.Sheets(scene, self)

    def alive(self) -> bool:
        return self.sheets is not None and self.sheets.alive()

    def draw(self, scene, run, make: bool = True, again: bool = False) -> int:
        if self.sheets is None:
            return 0
        k = len(run.shapes)
        places = run.film.path[run.film.k] if run.film is not None and run.film.k is not None else run.last_places
        run.sim.shown = None if places is None else places[k:k + len(self.bodies)]
        return self.sheets.draw(run.sim, make, again)

    def grow(self, scene, run) -> None:
        """Every object the worked-out film needs is there before a render asks for it."""
        if self.sheets is not None and run.film is not None and len(run.film.marks):
            self.sheets.room(run.film.marks[max(run.film.marks)])


def hold(scene, tools: list, old: Hold | None):
    """What the scene's parts carry now, beside these tools of the ground (``soil.Shape``). None: nothing."""
    from . import soil
    if not wanted(scene):
        return None
    h = Hold()
    digs = []
    for n, row in enumerate(rows(scene)):
        if len(h.bodies) >= MOST:
            h.said.append(f"More than {MOST} parts that carry something: the first {MOST} count")
            break
        try:
            b = body(scene, row, n)
        except ValueError as exc:
            h.said.append(str(exc))
            continue
        if row.digs:
            b.tool = next((k for k, sh in enumerate(tools) if sh.top == b.mover.top and k not in digs), None)
            if b.tool is not None:
                digs.append(b.tool)
            else:
                h.said.append(f"{b.name} digs nothing: the live ground is off, or {b.name} is not ticked there")
        b.key = (*b.key, b.tool)
        h.bodies.append(b)
    if not h.bodies:
        return None if not h.said else h
    h.movers = [b.mover for b in h.bodies] + [f.mover for b in h.bodies for f in b.flaps]
    for m in h.movers:
        _points(m)
    nth = {b.row: n for n, b in enumerate(h.bodies)}
    for q in plan(scene):
        n = nth.get(q["uid"])
        if n is None:
            continue
        b, q = h.bodies[n], dict(q)
        if q["do"] == "EMPTY" and any(not g.always and all(f.lid != i for f in b.flaps) for i, g in enumerate(b.gates or ())):
            h.plan.append((n, q))                              # (it has a lid that no part moves: the step opens it)
            continue
        much = q["much"] / 100.0 * (b.shape.heaped if NAME_OF[q["kind"]] != "Water" else b.shape.level)
        q["m3"], q["source"] = (much if q["do"] == "FILL" else -much), len(h.sources)
        into = n if q["do"] == "EMPTY" or q["way"] == "IN" or b.what in ("DRUM", "TANK") else None
        kind = NAME_OF[q["kind"]] if q["do"] == "FILL" else b.kind_name
        width = min(max(0.4 * math.sqrt(max(b.shape.open, 1e-4)), 0.1), 1.2)
        h.sources.append((n, K.Source(kind, width=width, speed=0.0, into=into)))
        h.plan.append((n, q))
    h.key = (tuple(b.key for b in h.bodies), tuple(repr(s) for s in h.sources))
    if old is not None and old.key == h.key and old.alive():
        h.sheets = old.sheets
        h.sheets.hold = h
    return h


# ---------------------------------------------------------------------------------------------------- the engine's sim

class Both:
    """``core.soil.Sim`` for ``soil.Run``: the ground and all containers in one step. ``field`` without tools and ``ground``
    False: only containers, on ``floor``."""

    def __init__(self, hold: Hold, field, tools, ground: bool = True, floor=0.0, cell: float = 0.1):
        self.hold, self.hand, self.shown = hold, True, None
        self.lay = None                                        # [ticks since, what lay in each then]
        self.n = len(tools)
        self.g = K.Ground(field, tools, crumbs=False) if ground else C.Sim(field, (), crumbs=False)
        self.world = K.World([b.container(() if b.tool is None or not ground else (b.tool,)) for b in hold.bodies],
                             [s for _n, s in hold.sources], self.g if ground else None, floor, cell)
        self.names = tuple(b.key for b in hold.bodies)

    @property
    def f(self):
        return self.g.f

    @property
    def tools(self):
        return self.g.tools

    @property
    def awake(self):
        """What still moves: tiles of the ground, and True for the material."""
        w = self.world
        if self.g.awake:
            return self.g.awake
        going = (len(w.air) > 0 or any(h.awake for h in w.heaps.values())
                 or any(c.shown and not c._still and c.firm() > K.NOTHING for c in w.containers))
        return {True} if going else set()

    def _covers(self, *args):
        """The live ground hides loose crumbs under a tool, also when the tool carries a load."""
        return self.g._covers(*args)

    def amount(self) -> float:
        return self.world.error()

    def step(self, places, dt):
        frame = self.hold.frame(places, self.n)
        if self.hand and dt > 0:                               # by hand: no jolts, and no faster than a hand would
            far = 0.0
            for c, M in zip(self.world.containers, frame.bodies):
                if M is not None and c.place is not None and c.drum is None:
                    way = (M - c.place)[:3, :3] @ c.shape.middle + (M - c.place)[:3, 3]
                    far = max(far, float(np.linalg.norm(way)) if np.linalg.norm(way) < K.JUMP else 0.0)
                c._speed, c.push = None, np.zeros(3)
            dt = min(max(dt, far / HAND_SPEED), 0.25)
        out = self.world.step(frame, dt)
        if self.hand and dt > 0:
            self._creep(far)
        return out

    def take(self, had: dict) -> bool:
        """``loads_of`` the engine before: the same containers hold the same."""
        if not any(k[:-1] in had for k in self.names):
            return False
        for k, c in zip(self.names, self.world.containers):
            c._clear()
            if k[:-1] in had:
                c.back(had[k[:-1]])
            elif c.full * c.holds > 0:
                c.lay(c.full * c.holds / c.kind.swell)
        self.world._begun = True                             # (nothing is filled at the first step)
        self.settle_books()
        return True

    def _creep(self, far: float) -> None:
        """By hand: the last bit creeps out of a tipped bed for half a minute; it is called still before."""
        cs = self.world.containers
        if far > 1e-6 or self.lay is None or len(self.lay[1]) != len(cs):
            self.lay = [0, [c.M for c in cs]]
            return
        self.lay[0] += 1
        if self.lay[0] < CALM:
            return
        for c, was in zip(cs, self.lay[1]):
            if c.drum is None and c.M.shape == was.shape and float(np.abs(c.M - was).sum()) * c.loose < CREEP * c.holds:
                c.calm = c._still = True
                c.vx = c.vy = None
        self.lay = [0, [c.M for c in cs]]

    # ---- states: the ground's own things first (``soil.Run`` and ``soil.Film`` look at those), then ours
    def keep(self) -> tuple:
        s = self.world.keep()
        mine = (s[0], None, *s[2:])
        return (*self.g.keep(), (self.names, mine, self.world.cell))

    def back(self, state) -> None:
        ground, mine = state[:GROUND], state[GROUND] if len(state) > GROUND else None
        self.g.back(ground)
        w = self.world
        if mine is not None and mine[2] != w.cell:
            mine = (mine[0], (mine[1][0], None, {}, *mine[1][3:]), w.cell)      # (heaps in other cells: they are gone)
        elif mine is not None and mine[0] == self.names:
            self._world(mine[1], ground)
            return
        # other containers than then: what is the same keeps what is in it, the others start as they are set
        had = dict(zip(mine[0], mine[1][0])) if mine is not None else {}
        fresh = []
        for c, k in zip(w.containers, self.names):
            c._clear()
            if k in had:
                c.back(had[k])
            else:
                fresh.append(c)
        w.air, w.t, w.wet = np.zeros((0, 14)), mine[1][4] if mine is not None else 0.0, ()
        if mine is not None and w.ground is None:
            w.back(([c.keep() for c in w.containers], None, mine[1][2] if self._same_kinds(mine[1][2]) else {}, w.air, w.t, 0.0, 0.0, 0.0,
                    (), True))
        w._begun = True
        for c in fresh:
            much = c.full * c.holds / c.kind.swell
            if much > 0:
                c.lay(much)
        self.settle_books()

    def _same_kinds(self, heaps) -> bool:
        for k in heaps:
            if k in K.KINDS:
                self.world.heap(K.KINDS[k])
        return all(k in self.world.heaps for k in heaps)

    def _world(self, mine, ground) -> None:
        w = self.world
        for k in mine[2]:                                     # (a heap this world has not made yet)
            if k not in w._new:
                w.heap(K.kind_of(k))
        w.back((mine[0], None if w.ground is None else ground, *mine[2:]))

    def settle_books(self) -> None:
        """What is there now is what there is: the books start from here."""
        w = self.world
        w.given = w.away = w.lifted = 0.0
        if w.ground is not None:
            w._zero = w.ground.amount()
        w.given = sum(w.parts().values())

    def refill(self) -> None:
        """Every container as it is at the start; nothing in the air, no heaps on the floor (a dug ground stays)."""
        w = self.world
        for c in w.containers:
            place, side = c.place, c.shown
            c._clear()
            c.place, c.shown = place, side
        w.air, w.wet = np.zeros((0, 14)), ()
        for k in list(w.heaps):
            w.heaps.pop(k).back(w._new[k][1])
        w._fill()
        self.settle_books()


def sim(h: Hold | None, field, tools):
    return C.Sim(field, tools, crumbs=False) if h is None or not h.bodies else Both(h, field, tools)


class Film(C.Film):
    """``core.soil.Film`` over ``Both``: only what the kept states take is counted with the material."""

    def __init__(self, sim_, path, fps, every=1, limit_mb=500):
        sim_.hand = False
        super().__init__(sim_, path, fps, every=every, limit_mb=limit_mb)
        self._mb = 0.0

    def _mark(self):
        if self.k in self.marks:
            return
        before = self.marks.get(self.k - self.every)
        super()._mark()
        state = self.marks.get(self.k)
        if state is not None and len(state) > GROUND:
            had = {id(a) for a in _arrays(before[GROUND][1])} if before is not None and len(before) > GROUND else set()
            self._new += sum(a.nbytes for a in _arrays(state[GROUND][1]) if id(a) not in had)

    def memory_mb(self):
        seen = {}
        for s in self.marks.values():
            for a in _arrays(s):
                seen[id(a)] = a.nbytes
        return sum(seen.values()) / 1e6


def _arrays(s):
    todo = [s]
    while todo:
        a = todo.pop()
        if isinstance(a, np.ndarray):
            yield a
        elif isinstance(a, dict):
            todo.extend(a.values())
        elif isinstance(a, (tuple, list)):
            todo.extend(a)


def Alone(scene):  # noqa: N802 – made as ``soil.Run`` is
    """The engine when nothing moves the ground (a module of its own: it is made from ``soil.Run``, which needs this one)."""
    from . import carried_alone
    return carried_alone.Alone(scene)


def clear(scene) -> None:
    from . import carried_draw
    carried_draw.clear(scene)


# ---------------------------------------------------------------------------------------------------- the steps

def plan(scene) -> list:
    """What the built animation's steps Fill and Empty do: dicts with ``uid``, ``do``, ``f0``, ``f1``, ``kind``, ``much``, ``way``."""
    text = scene.get(PLAN)
    if not text or not scene.fresing.anim_baked:
        return []
    try:
        return [q for q in json.loads(text) if q["kind"] in NAME_OF and q["f1"] > q["f0"]]
    except (ValueError, KeyError, TypeError):
        return []


def planned(scene) -> bool:
    return any(by_uid(scene, q["uid"]) is not None for q in plan(scene))


def plan_text(scene) -> str:
    return str(scene.get(PLAN, ""))


_ITEMS: list = []


def step_items(scene) -> list:
    """The rows of 4 Motion > Carries material for a step's list (Blender needs the texts kept alive)."""
    from . import soil
    s = settings(scene)
    got = [(it.uid or str(n), soil.shown_name(it.part) if it.part is not None else "gone", "", n + 1)
           for n, it in enumerate(s.parts if s is not None else ())]
    _ITEMS[:] = [("NONE", "Pick a part", "", 0), *got]
    return _ITEMS


def step_index(scene, uid: str) -> int:
    s = settings(scene)
    return next((n + 1 for n, it in enumerate(s.parts if s is not None else ()) if it.uid == uid and uid), 0)


def step_uid(scene, index: int) -> str:
    s = settings(scene)
    return s.parts[index - 1].uid if s is not None and 0 < index <= len(s.parts) else ""


# ---------------------------------------------------------------------------------------------------- what the panel says

def m3(v: float) -> str:
    """A volume in the user's words: m3, or litres when it is small."""
    return f"{v:.1f} m³" if v >= 9.95 else f"{v:.2f} m³" if v >= 0.0995 else f"{v * 1000:.0f} l"


def now_in(scene) -> dict:
    """{row uid: (m3 in it now, m3 that go in)} of what is worked out."""
    from . import soil
    run = soil.run_of(scene, new=False)
    if run is None or run.hold is None or not isinstance(run.sim, Both):
        return {}
    return {b.row: (c.volume, c.holds) for b, c in zip(run.hold.bodies, run.sim.world.containers)}


def state(scene) -> dict:
    """The books at the picture shown, for the tests, the tour and the PC check: m3 (loose) per part by its shown name,
    what is in the air and on the floor (firm m3), what was lost (0)."""
    from . import soil
    run = soil.run_of(scene, new=False)
    if run is None or run.hold is None or not isinstance(run.sim, Both):
        raise RuntimeError("nothing is carried" + (": " + "; ".join(run.said) if run is not None and run.said else ""))
    p = run.sim.world.parts()
    return {"in": {b.name: c.volume for b, c in zip(run.hold.bodies, run.sim.world.containers)}, **p,
            "lost": abs(run.sim.world.error()), "pictures": run.pictures(), "done": run.done, "worked": run.worked}


def carry_over(scene, ob_old, ob_new) -> None:
    """A model update: the new part carries what the old one did."""
    if ob_old is ob_new:
        return
    s = settings(scene)
    for it in s.parts if s is not None else ():
        for name in ("part", "gate"):
            if getattr(it, name) == ob_old:
                setattr(it, name, ob_new)
                changed(scene)


def web_left_out(scene) -> list:
    return ["the material that parts carry"] if wanted(scene) else []


WEB_LEFT = web_left_out
