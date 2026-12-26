"""Ball ends read from the parts (task 0857a): the balls of a part, what a click hit, and the part a ball sits in.

The maths is ``core/ball_ends.py``; here the round faces come from an imported part's mesh (``fr_axis_faces``: first
triangle, count, axis; ``fr_axes``: the lines). Everything given back is in world coordinates of the pose shown."""

from __future__ import annotations

import math
from typing import NamedTuple

import numpy as np
from mathutils import Vector

from ..core import ball_ends as B
from . import build, logic

_KEPT: dict = {}                   # mesh session id -> (points, faces, its balls in the mesh's own coordinates)
KEEP = 400


class End(NamedTuple):
    """What one click on an end means."""
    kind: str                      # "BALL" · "PIN" · "UNSURE" (a small piece of a ball: a rounded corner or a ball?)
    point: Vector                  # the ball's centre; a hole's or pin's middle; else where it was clicked
    radius: float
    words: str                     # "a ball Ø40 mm"


def _faces(me, only: int = -1) -> list:
    if me is None or "fr_axis_faces" not in me or "fr_axes" not in me or not len(me.polygons):
        return []
    rows = np.asarray(me["fr_axis_faces"], int).reshape(-1, 3)
    axes = np.asarray(me["fr_axes"], float).reshape(-1, 7)
    n = len(me.vertices)
    co = np.empty(3 * n, np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3).astype(float)
    lv = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", lv)
    if len(lv) != 3 * len(me.polygons):                   # not an imported mesh of triangles any more
        return []
    out = []
    for k, (start, count, ax) in enumerate(rows):
        if (only >= 0 and k != only) or count < 1 or not 0 <= ax < len(axes) or 3 * (start + count) > len(lv):
            continue
        t = co[lv[3 * start:3 * (start + count)]].reshape(-1, 3, 3)
        area = 0.5 * float(np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1).sum())
        out.append(B.Face(t.reshape(-1, 3), axes[ax, 3:6], area, k))
    return out


def _own(me) -> list:
    """The balls of a mesh, in its own coordinates (kept: the hover asks at every mouse move)."""
    # (the axes' numbers too: a model update writes a changed part into the same mesh, often with the same counts)
    axes = me.get("fr_axes")
    sig = (len(me.vertices), len(me.polygons), len(me.get("fr_axis_faces", ())),
           hash(np.asarray(axes, float).tobytes()) if axes is not None else 0)
    got = _KEPT.get(me.session_uid)
    if got is None or got[0] != sig:
        if len(_KEPT) > KEEP:
            _KEPT.clear()
        got = _KEPT[me.session_uid] = (sig, B.balls(_faces(me)))
    return got[1]


def _scale(M) -> float:
    return abs(M.to_3x3().determinant()) ** (1.0 / 3.0)


def of_part(ob, M=None, own=None) -> list:
    """The balls of one part (``core.ball_ends.Ball``, world coordinates). ``own``: ``_own`` of its mesh, when it was read."""
    if ob is None or ob.type != "MESH" or ob.data is None:
        return []
    M = M if M is not None else logic.world(ob)
    k = _scale(M)
    return [b._replace(centre=np.array(M @ Vector(b.centre)), radius=b.radius * k) for b in (_own(ob.data) if own is None else own)]


def parts_of(objs) -> list:
    """The parts of ``objs`` (themselves, or everything below a sub-assembly)."""
    tree = logic.cached_tree()
    out, seen = [], set()
    for ob in objs:
        for d in [ob] + tree.descendants(ob):
            if d.name not in seen and d.type == "MESH" and d.get(build.PROP_KIND) == "part":
                seen.add(d.name)
                out.append(d)
    return out


def of_objs(objs) -> list:
    """The balls of all parts of ``objs``."""
    return [b for p in parts_of(objs) for b in of_part(p)]


def _round_face(me, polygon: int) -> int:
    rows = me.get("fr_axis_faces")
    if rows is None:
        return -1
    rows = np.asarray(rows, int).reshape(-1, 3)
    hit = np.nonzero((rows[:, 0] <= polygon) & (polygon < rows[:, 0] + rows[:, 1]))[0]
    return int(hit[0]) if len(hit) else -1


def at(ob, polygon: int, loc) -> End:
    """What the click on face ``polygon`` of ``ob`` means for an end."""
    me = ob.data if ob is not None and ob.type == "MESH" else None
    k = _round_face(me, polygon) if me is not None else -1
    if k < 0:
        return End("PIN", Vector(loc), 0.0, "a flat face")
    M = logic.world(ob)
    for b in of_part(ob, M):
        if k in b.faces:
            words = f"a ball Ø{b.radius * 2000:.1f} mm"
            return End("BALL" if b.sure else "UNSURE", Vector(b.centre), b.radius,
                       words if b.sure else f"a small piece of {words}")
    f = _faces(me, k)
    a = np.asarray(me["fr_axes"], float).reshape(-1, 7)[int(me["fr_axis_faces"][3 * k + 2])]
    if not f:
        return End("PIN", Vector(loc), 0.0, "a round face")
    t = (f[0].points - a[:3]) @ a[3:6]                    # the middle of the hole or pin, on its line
    return End("PIN", M @ Vector(a[:3] + a[3:6] * (float(t.min()) + float(t.max())) / 2.0),
               float(np.linalg.norm(f[0].points[0] - a[:3] - t[0] * a[3:6])) * _scale(M), "a pin or a hole")


class Shown:
    """The shown parts with their boxes, read once: "which parts are at this point" for several points."""

    def __init__(self, scene):
        self.obs = [o for o in build.iter_parts(scene) if o.type == "MESH" and o.visible_get()]
        n = len(self.obs)
        self.lo, self.hi = np.zeros((n, 3)), np.zeros((n, 3))
        for i, ob in enumerate(self.obs):
            M = np.array(logic.world(ob))
            c = np.array([tuple(v) for v in ob.bound_box]) @ M[:3, :3].T + M[:3, 3]
            self.lo[i], self.hi[i] = c.min(0), c.max(0)

    def at(self, point, exclude, reach: float = 1e-4, movers: bool = False) -> list:
        """The parts whose box holds ``point``, the biggest first; none in ``exclude`` or on a cylinder's own barrel or
        rod (those move themselves; ``movers``: these too)."""
        from . import cylinders
        p = np.asarray(point, float)
        hit = np.nonzero(np.all((p >= self.lo - reach) & (p <= self.hi + reach), axis=1))[0]
        size = np.prod(self.hi - self.lo, axis=1)
        out = []
        for i in sorted(hit, key=lambda i: (-size[i], self.obs[i].name)):
            ob = self.obs[i]
            mover = None if movers else cylinders._mover_above(ob)
            if not cylinders._inside(ob, exclude) and (mover is None or mover.get(build.PROP_KIND) == "joint"):
                out.append(ob)
        return out


def sits_in(scene, point, radius: float, exclude, shown: Shown | None = None):
    """The part the ball at ``point`` sits in: one with a ball (its socket) at the same middle and of about the same
    size; else one with a hole or pin whose line runs through the middle and whose face is there. None: not certain."""
    near = (shown or Shown(scene)).at(point, exclude)
    p = np.asarray(point, float)
    for ob in near:
        if B.partner(p, radius, of_part(ob)) >= 0:
            return ob
    for ob in near:
        M = logic.world(ob)
        k = _scale(M)
        q = np.array(M.inverted() @ Vector(point))
        axes = np.asarray(ob.data.get("fr_axes", ()), float).reshape(-1, 7)
        for f in _faces(ob.data):
            a = axes[int(ob.data["fr_axis_faces"][3 * f.index + 2])]
            t = float((q - a[:3]) @ a[3:6])
            along = (f.points - a[:3]) @ a[3:6]
            if (np.linalg.norm(q - a[:3] - t * a[3:6]) * k < B.SAME and along.min() - 1e-4 < t < along.max() + 1e-4
                    and B.fit(f.points, f.axis) is None):
                return ob
    return None


def mated(scene, ob, end: End) -> End:
    """A clicked ball is one for certain only when another part has a ball face of the same middle and size there: its
    socket, or the ball in the socket that was clicked. A round pin head, a domed end and a button knob are balls to
    the eye too, but hold nothing: UNSURE (it asks)."""
    if end.kind != "BALL":
        return end
    p = np.array(end.point)
    if any(B.partner(p, end.radius, of_part(o)) >= 0 for o in Shown(scene).at(p, [ob], movers=True)):
        return end
    return end._replace(kind="UNSURE", words=f"{end.words} with no socket round it")


def _along(ob, ends, own) -> bool:
    """Whether the part ``ob`` belongs to the rod between ``ends``: it holds one of its balls (``own``), or it sits round
    the rod's line between them (a nut, a sleeve, a label) – not beside it, not past its ends, and not round a ball (a
    keeper or liner belongs to the socket)."""
    if ob.name in own:
        return True
    (p, r, _a), (q, r2, _b) = ends
    r, d = max(r, r2), q - p
    L = float(np.linalg.norm(d))
    x, y, z = (np.array(v) for v in B.frame(p, q))
    M = logic.world(ob)

    def fits(pts) -> bool:
        c = (pts - p) @ np.column_stack((x, y, z))
        lo, hi = c.min(0), c.max(0)
        mid = (lo + hi) / 2.0
        return bool(np.hypot(mid[1], mid[2]) < 0.75 * r and max(hi[1] - lo[1], hi[2] - lo[2]) < 8 * r
                    and r < mid[0] < L - r and lo[0] > -2 * r and hi[0] < L + 2 * r)
    A = np.array(M)
    box = np.array([tuple(v) for v in ob.bound_box]) @ A[:3, :3].T + A[:3, 3]
    c = ((box.min(0) + box.max(0)) / 2.0 - p) @ np.column_stack((x, y, z))
    if np.hypot(c[1], c[2]) > 8 * r or not -L < c[0] < 2 * L:                 # far away: its points need not be read
        return False
    co = np.empty(3 * len(ob.data.vertices), np.float32)
    ob.data.vertices.foreach_get("co", co)
    return len(co) > 0 and fits(co.reshape(-1, 3).astype(float) @ A[:3, :3].T + A[:3, 3])


def _tops(ob, good: set) -> list:
    """The biggest nodes at or below ``ob`` whose parts are all in ``good`` (names)."""
    parts = [d.name for d in parts_of([ob])]
    if not parts or not good.intersection(parts):
        return []
    if good.issuperset(parts):
        return [ob]
    return [t for k in logic.cached_tree().children(ob) for t in _tops(k, good)]


def rod_ends(scene, ob, shown: Shown | None = None) -> tuple:
    """A rod of one part under the mouse: (what moves as the rod – a list, the one that was clicked first –, its two ends
    [(centre, radius, the part it sits in)]), or (None, why not). What moves is the part and what sits round its line in
    the same sub-assembly (its nuts, its screwed-on ends): the whole sub-assembly when that is all it holds, never its
    neighbours. ``shown``: the shown parts, when they were read already."""
    x, seen, best = ob, 0, None
    shown = shown or Shown(scene)
    name = ob.get(build.PROP_NAME, ob.name)
    while x is not None and build.logical_parent(x) is not None:
        found, own = [], set()
        parts = parts_of([x])
        for part in parts:
            for b in of_part(part):
                if not b.sure:
                    continue
                if any(np.linalg.norm(b.centre - c) < B.SAME for c, _r, _o in found):
                    own.add(part.name)
                    continue
                o = sits_in(scene, b.centre, b.radius, [x], shown)
                if o is not None:
                    found.append((b.centre, b.radius, o))
                    own.add(part.name)
        seen = max(seen, len(found))
        if len(found) == 2 and float(np.linalg.norm(found[1][0] - found[0][0])) > 1e-3:
            ends = sorted(found, key=lambda e: tuple(round(float(v), 5) for v in e[0]))
            good = {p.name for p in parts if _along(p, ends, own)}
            if ob.name in good or good.issuperset(p.name for p in parts_of([ob])):
                best = _tops(x, good), ends
            if len(good) < len(parts):
                break
        elif best is not None:
            break
        elif len(found) > 2:
            return None, f"'{name}' has {len(found)} balls that sit in other parts"
        x = build.logical_parent(x)
    if best is not None:
        mine = {ob.name} | {p.name for p in parts_of([ob])}
        return sorted(best[0], key=lambda t: not mine.intersection(p.name for p in parts_of([t]))), best[1]
    return None, (f"No ball of '{name}' sits in another part" if not seen else
                  f"Only one ball of '{name}' sits in another part")


def turned_now(c) -> float:
    """How far the cylinder ``c`` has turned from how it was drawn on its first part (rad)."""
    if c.frame is None or c.pin is None:
        return 0.0
    M = c.frame.matrix_world
    d = c.pin.matrix_world.translation - M.translation
    return B.turned(tuple(M.to_3x3().col[0]), tuple(d)) if d.length > 1e-9 else math.pi


def forget() -> None:
    _KEPT.clear()


# ---------------------------------------------------------------------------------------------------------------------
# the test model (tests, the PC check, the tour): tools/make_test_ball_ends.py
# ---------------------------------------------------------------------------------------------------------------------

STEER, TILT = math.radians(25.0), math.radians(14.0)


def _named(scene, name: str):
    ob = next((o for o in scene.objects if o.get(build.PROP_NAME) == name), None)
    if ob is None:
        raise RuntimeError(f"the test model has no part '{name}'")
    return ob


def _steering(pitman: float, n) -> tuple[float, float]:
    """The two knuckles' angles (rad) that keep both rods of the test model at their own length."""
    m = {k: np.asarray(n[k], float) for k in ("pitman_axis", "pitman_ball", "king_l", "king_r", "drag_ball", "tie_l", "tie_r")}

    def spun(p, about, a):
        d = p - about
        c, s = math.cos(a), math.sin(a)
        return about + np.array((c * d[0] - s * d[1], s * d[0] + c * d[1], d[2]))

    def solve(fixed, ball, king, length):
        def f(a):
            return float(np.linalg.norm(spun(ball, king, a) - fixed)) - length
        lo, hi = -1.0, 1.0
        if f(lo) * f(hi) > 0:
            raise RuntimeError("the test model's steering is out of reach")
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            lo, hi = (mid, hi) if f(lo) * f(mid) > 0 else (lo, mid)
        return 0.5 * (lo + hi)

    d = m["pitman_ball"] - m["pitman_axis"]
    c, s = math.cos(pitman), math.sin(pitman)
    ball = m["pitman_axis"] + np.array((c * d[0] + s * d[2], d[1], -s * d[0] + c * d[2]))
    left = solve(ball, m["drag_ball"], m["king_l"], float(np.linalg.norm(m["drag_ball"] - m["pitman_ball"])))
    right = solve(spun(m["tie_l"], m["king_l"], left), m["tie_r"], m["king_r"],
                  float(np.linalg.norm(m["tie_r"] - m["tie_l"])))
    return left, right


TEST = {"cross": (0.0, 0.0, 1200.0), "pitman_axis": (1500.0, -550.0, 700.0), "pitman_ball": (1500.0, -550.0, 420.0),
        "king_l": (2400.0, -300.0, 0.0), "king_r": (2400.0, 700.0, 0.0), "drag_ball": (2400.0, -550.0, 420.0),
        "tie_l": (2640.0, -250.0, 320.0), "tie_r": (2640.0, 650.0, 320.0),
        "low": ((800.0, 150.0), (560.0, 1230.0)), "at": (30.0, 150.0, 270.0)}       # mm (make_test_ball_ends.NUMBERS)


def set_up_test_model(scene, exact: bool = True) -> dict:
    """``test_ball_ends_a.step`` as the owner would set it up: the platform's two tilts, its three cylinders with ball
    ends (the third telescopic), the steering with its two rods of one part. ``exact``: the knuckles follow the pitman
    arm so that both rods keep their length (False: one to one – the tie rod is then a little too long or too short)."""
    from . import cylinders, joints
    V = lambda p: Vector(p) / 1000.0                                                                  # noqa: E731
    N = lambda name: _named(scene, name)                                                              # noqa: E731
    made = {}
    joints.create(scene, "ROTATE", [N("CROSS.ASM")], V(TEST["cross"]), Vector((1, 0, 0)), name="Tilt sideways")
    joints.create(scene, "ROTATE", [N("PLATFORM.ASM")], V(TEST["cross"]), Vector((0, 1, 0)), name="Tilt forward",
                  base=N("CROSS.ASM"))
    joints.create(scene, "ROTATE", [N("PITMAN.ASM")], V(TEST["pitman_axis"]), Vector((0, 1, 0)), name="Steer")
    for side, key in (("left", "king_l"), ("right", "king_r")):
        joints.create(scene, "ROTATE", [N(f"KNUCKLE.{side[0].upper()}.ASM")], V(TEST[key]), Vector((0, 0, 1)),
                      name=f"Knuckle {side}")
    for name, most in (("Tilt sideways", TILT), ("Tilt forward", TILT), ("Steer", STEER)):
        j = joints.find(scene, name)
        j.rot_min, j.rot_max, j.use_limits = -most, most, True
        joints.apply_limits(j, joints._model_size(scene))
    xs = np.linspace(-STEER, STEER, 401)
    ys = np.array([_steering(x, TEST) for x in xs]) if exact else np.column_stack([-xs, -xs])
    for k, side in enumerate(("left", "right")):
        joints.set_table(scene, joints.find(scene, f"Knuckle {side}"), "Steer", xs, ys[:, k], "test")
    (r0, z0), (r1, z1) = TEST["low"]
    for k, deg in enumerate(TEST["at"], 1):
        u = Vector((math.cos(math.radians(deg)), math.sin(math.radians(deg)), 0.0))
        a, b = u * r0 + Vector((0, 0, z0)), u * r1 + Vector((0, 0, z1))
        c, _notes = cylinders.create(scene, [N(f"CYL.{k}.BARREL")], [N(f"CYL.{k}.ROD")], (V(a), u, N("BASE")),
                                     (V(b), u, N("PLATFORM")), name=f"Cylinder {k}",
                                     stages=[N("CYL.3.STAGE")] if k == 3 else (), ends="BALLS")
        made[c.name] = c.name
    for name in ("DRAG LINK", "TIE ROD"):
        objs, ends = rod_ends(scene, N(name))
        if objs is None:
            raise RuntimeError(ends)
        cylinders.create_rod(scene, objs, *[(c, on) for c, _r, on in ends], name=name.capitalize())
    return made


def test_errors(scene) -> dict:
    """Pose shown: {cylinder: how far its two own balls are from the balls they sit in (mm, the worst of the two)} –
    each ball fitted from the parts' own points, nothing of the cylinder's markers."""
    from . import cylinders
    out = {}
    for c in scene.fresing.cylinders:
        objs = cylinders.barrel_objs(c), cylinders.rod_objs(c) or cylinders.barrel_objs(c)
        worst = 0.0
        for e, mine in zip((c.frame, c.pin), objs):
            on = [b for b in of_objs([e.parent] if e.parent.get(build.PROP_KIND) == "part" else [e.parent])]
            seat = min(on, key=lambda b: float(np.linalg.norm(b.centre - np.array(e.matrix_world.translation))))
            ball = min(of_objs(mine), key=lambda b: float(np.linalg.norm(b.centre - seat.centre)))
            worst = max(worst, float(np.linalg.norm(ball.centre - seat.centre)))
        out[c.name] = worst * 1000.0
    return out
