"""Platforms on three or six cylinders with ball ends (task 0857e): a motion-compensated gangway, a tilting table.

The numbers are ``core/platform.py``; here:

- **finding** (``find``): the base and the platform were clicked, the cylinders between them are found from the shapes
  alone – a ball that sits in the platform, a round face whose line runs through it to a ball of another part that sits in
  the base. What is not certain gets no tick and a reason;
- **making** (``set_up``): each cylinder becomes an ordinary cylinder with ball ends (``cylinders.create``; one that is there
  already is used), the platform gets ordinary joints stacked on the base (``core.KEYS``; tag ``TAG`` on their motion). So
  poses, steps, lead motions, Build, copies and the queue need nothing new, and nothing runs while playing;
- **the sliders** (``set_value``): stop at the last place every cylinder reaches;
- **kept still at sea**: ``kept_still`` is asked by ``vessel_motion.marked``, ``share_of`` = how well (the influence of its
  constraint); the cylinders then follow the ship's motion under the platform;
- **the film** (``after_build``): every cylinder's length at every frame against its stroke.

The text of a platform (``data``, and ``made`` = what its joints were made from): {"legs": [{"name", "b", "r", "s" (part ids of
barrel, rod, stages), "on" [part in the base, part in the platform], "p" [the ball in each, in that part's coordinates],
"low" (the barrel stands on the base), "use", "why", "mine" (the app made its cylinder)}], "move" (ids of what moves),
"also" (ids the user added), "front", "notes"; made also "F" (the frame in the base's coordinates), "C" (the platform's
place on the base as drawn), "A", "B" (``core.Legs``)}."""

from __future__ import annotations

import copy
import json
import uuid

import bpy
import numpy as np
from mathutils import Matrix, Vector

from ..core import ball_ends as B
from ..core import platform as P
from ..core.words import plural
from . import ball_pick, build, cylinders, joints, logic

TAG = "fr_plat"                     # on a joint's motion: "<uid>:<key>"
SAID: dict = {}                     # uid -> why its slider stopped (until the next one that does not)
NEAR = 0.25                         # x the clicked platform's size: how far round it its cylinders are looked for
GONE = "The base or the platform is no longer in the model: click them again in step 1"


# ------------------------------------------------------------------------------------------------ the list

def platforms(scene):
    return scene.fresing.platforms


def active(scene):
    s = scene.fresing
    return s.platforms[s.platforms_index] if 0 <= s.platforms_index < len(s.platforms) else None


def by_uid(scene, uid: str):
    return next((i for i in platforms(scene) if i.uid == uid), None)


def empty() -> dict:
    return {"legs": [], "move": [], "also": [], "front": "+X", "notes": []}


def _load(text: str) -> dict:
    try:
        d = json.loads(text) if text else {}
    except ValueError:
        d = {}
    return {**empty(), **d} if isinstance(d, dict) else empty()


def _text(d: dict) -> str:
    return json.dumps(d, separators=(",", ":"))


def draft(item) -> dict:
    return _load(item.data)


def made(item) -> dict:
    return _load(item.made)


def is_made(item) -> bool:
    return bool(item.made)


def _core(d: dict) -> tuple:
    """What of a text the joints depend on."""
    return (tuple((tuple(g["b"]), tuple(g["r"]), tuple(g["s"])) for g in d["legs"] if g["use"]), tuple(d["move"]),
            tuple(d["also"]), d["front"])


def is_stale(item) -> bool:
    return is_made(item) and _core(draft(item)) != _core(made(item))


def _uid(ob) -> str:
    return str(ob.get(build.PROP_UID, ob.name))


def _label(ob) -> str:
    return str(ob.get(build.PROP_NAME, ob.name))


def unique_name(scene, base: str, skip=None) -> str:
    names = {r.name for r in platforms(scene) if skip is None or r != skip}
    n, out = 2, base
    while out in names:
        out, n = f"{base} {n}", n + 1
    return out


def renamed(item) -> None:
    want = unique_name(item.id_data, item.name.strip() or "Platform", skip=item)
    if want != item.name:
        item["name"] = want


# ------------------------------------------------------------------------------------------------ what belongs to one

def joints_of(scene, item) -> dict:
    """{key: joint} of this platform."""
    out, head = {}, item.uid + ":"
    for j in scene.fresing.joints:
        t = j.motion.get(TAG) if j.motion is not None else None
        if t and str(t).startswith(head):
            out[str(t)[len(head):]] = j
    return out


def of_joint(scene, j):
    """The platform the joint ``j`` moves, or None."""
    t = str(j.motion.get(TAG) or "") if j is not None and j.motion is not None else ""
    return by_uid(scene, t.partition(":")[0]) if t else None


def moved_objs(scene, item) -> list:
    """The objects its joints move (before Set it up: the clicked platform)."""
    if is_made(item):
        js = joints_of(scene, item)
        return [o for k in reversed(P.KEYS) if k in js for o in joints.members(js[k])][:200]
    return [item.plat] if item.plat is not None else []


def leg_cylinders(scene, item) -> list:
    """[the cylinder of each leg in use, or None], as ``made`` has them."""
    by = {}
    for c in scene.fresing.cylinders:
        if c.ends == "BALLS" and cylinders.is_valid(c):
            for o in cylinders.members(c):
                by[_uid(o)] = c
    return [next((by[u] for u in (*g["b"], *g["r"]) if u in by), None) for g in made(item)["legs"] if g["use"]]


def cylinders_of(scene, item) -> list:
    return [c for c in leg_cylinders(scene, item) if c is not None]


def problem(scene, item) -> str:
    """'' when its sliders work, else why not."""
    if item.base is None or item.plat is None:
        return GONE
    if not is_made(item):
        return "Not set up yet"
    if is_stale(item):
        return "Changed: press Set it up again"
    want = P.OF.get(len(made(item).get("A", ())), ())
    have = joints_of(scene, item)
    gone = [k for k in want if k not in have]
    if gone:
        return f"Its joint '{P.WORDS[gone[0]]}' is gone: press Set it up again"
    if any(c is None for c in leg_cylinders(scene, item)):
        return "One of its cylinders is gone: press Set it up again"
    held = next((j for j in have.values() if j.follows), None)
    if held is not None:
        return f"'{held.name}' follows '{held.follows}': move that joint"
    return ""


# ------------------------------------------------------------------------------------------------ finding the cylinders

def _axis_lines(ob) -> np.ndarray:
    """(n, 6): a point on and the direction of each round face's line, world."""
    axes = np.asarray(ob.data.get("fr_axes", ()), float).reshape(-1, 7)
    if not len(axes):
        return np.zeros((0, 6))
    M = np.array(logic.world(ob))
    p = axes[:, :3] @ M[:3, :3].T + M[:3, 3]
    d = axes[:, 3:6] @ M[:3, :3].T
    return np.hstack((p, d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-12)))


def _off(points, p, d) -> np.ndarray:
    v = np.atleast_2d(points) - p
    return np.linalg.norm(v - np.outer(v @ d, d), axis=1)


def _points(ob) -> np.ndarray:
    co = np.empty(3 * len(ob.data.vertices), np.float32)
    ob.data.vertices.foreach_get("co", co)
    M = np.array(logic.world(ob))
    return co.reshape(-1, 3).astype(float) @ M[:3, :3].T + M[:3, 3]


class Finder:
    """The shown parts, read once for one look."""

    def __init__(self, scene, base, plat):
        self.scene, self.base, self.plat = scene, base, plat
        self.tree = logic.Tree(scene)
        self.shown = ball_pick.Shown(scene)
        self.balls: dict = {}
        self.below: dict = {}
        self.plat_side = self.parts(self.climb(plat, {base.name}))
        self.base_side = self.parts(self.climb(base, {plat.name}))

    def parts(self, ob) -> set:
        """The names of the parts at or below ``ob``."""
        got = self.below.get(ob.name)
        if got is None:
            got = self.below[ob.name] = {d.name for d in (ob, *self.tree.descendants(ob)) if d.get(build.PROP_KIND) == "part"}
        return got

    def climb(self, ob, never: set):
        """The highest sub-assembly over ``ob`` that holds none of the parts ``never`` (never the whole model)."""
        up = build.logical_parent(ob)
        while up is not None and build.logical_parent(up) is not None and not self.parts(up) & never:
            ob, up = up, build.logical_parent(up)
        return ob

    def balls_of(self, ob) -> list:
        got = self.balls.get(ob.name)
        if got is None:
            got = self.balls[ob.name] = [b for b in ball_pick.of_part(ob) if b.sure]
        return got

    def seat(self, ball, never: list):
        """(the part a ball sits in, whether in a socket of its own size) or (None, False)."""
        p = np.asarray(ball.centre, float)
        near = [o for o in self.shown.at(p, [], movers=True) if o.name not in {n.name for n in never}]
        for o in near:
            if B.partner(p, ball.radius, self.balls_of(o)) >= 0:
                return o, True
        return ball_pick.sits_in(self.scene, p, ball.radius, never, self.shown), False

    def on_line(self, p, d) -> list:
        """The parts whose box the endless line meets."""
        lo, hi = self.shown.lo - 1e-3 - p, self.shown.hi + 1e-3 - p
        with np.errstate(divide="ignore", invalid="ignore"):
            t0, t1 = lo / d, hi / d
        flat = np.abs(d) < 1e-9
        a, b = np.where(flat, -np.inf, np.minimum(t0, t1)), np.where(flat, np.inf, np.maximum(t0, t1))
        ok = (a.max(1) <= b.min(1)) & np.all(~flat | ((lo <= 0) & (hi >= 0)), axis=1)
        return [self.shown.obs[i] for i in np.nonzero(ok)[0]]

    def cylinder(self, x, ball):
        """The cylinder whose one half is the part ``x`` with ``ball``: (the other half, its ball, the direction from
        ``ball`` to it) or None."""
        p = np.asarray(ball.centre, float)
        lines = _axis_lines(x)
        tol = max(2e-4, 0.01 * ball.radius)
        dirs = []
        for ln in lines:
            if _off(p, ln[:3], ln[3:])[0] < tol and all(abs(ln[3:] @ d) < 1 - 1e-7 for d in dirs):
                dirs.append(ln[3:])
        best = None
        for d in dirs:
            for w in self.on_line(p, d):
                if w == x:
                    continue
                for q in self.balls_of(w):
                    c = np.asarray(q.centre, float)
                    far = float(np.linalg.norm(c - p))
                    if far < 2.5 * ball.radius or _off(c, p, d)[0] > max(tol, 1e-4 * far):
                        continue
                    to = (c - p) / far
                    ax = _axis_lines(w)
                    if not np.any((np.abs(ax[:, 3:] @ to) > 1 - 1e-6) & (_off(ax[:, :3], p, to) < 2 * tol)):
                        continue
                    if not self._meet(x, w, p, to):
                        continue
                    if best is None or far < best[3]:
                        best = (w, q, to, far)
        return best[:3] if best else None

    def _meet(self, x, w, p, d) -> bool:
        """The two halves slide in each other: their lengths along the line overlap, or a tube on the line bridges them."""
        def span(o):
            t = (_points(o) - p) @ d
            return float(t.min()), float(t.max())
        (a0, a1), (b0, b1) = span(x), span(w)
        if a1 > b0 and b1 > a0:
            return True
        for o in self.on_line(p, d):
            ln = _axis_lines(o)
            if o not in (x, w) and np.any((np.abs(ln[:, 3:] @ d) > 1 - 1e-6) & (_off(ln[:, :3], p, d) < 5e-4)):
                c0, c1 = span(o)
                if c0 < min(a1, b1) and c1 > max(a0, b0):
                    return True
        return False

    def halves(self, x, w, p, q, never: set) -> tuple:
        """(barrel objects, rod objects, stages, whether ``x`` is on the barrel's side): the two halves with all that
        belongs to each. ``p``, ``q`` = the ball of ``x`` and of ``w``."""
        d = (q - p) / np.linalg.norm(q - p)
        L = float(np.linalg.norm(q - p))

        def wide(o) -> float:                              # beside its own ball (that is often the widest of both)
            pts = _points(o)
            t = (pts - p) @ d
            r = max((b.radius for b in self.balls_of(o)), default=0.0) * 1.5
            pts = pts[(t > r) & (t < L - r)]
            return float(_off(pts, p, d).max()) if len(pts) else 0.0
        first = wide(x) >= wide(w)                         # x is the barrel
        barrel, rod = (x, w) if first else (w, x)
        o0, d0 = (p, d) if first else (q, -d)              # from the barrel's ball to the rod's
        never = never | {x.name, w.name}
        up = build.logical_parent(x)
        while up is not None and w.name not in self.parts(up):
            up = build.logical_parent(up)
        shared = up if up is not None and build.logical_parent(up) is not None \
            and not self.parts(up) & (never - {x.name, w.name}) else None
        if shared is None:
            b = self.climb(barrel, never - {barrel.name})
            r = self.climb(rod, never - {rod.name})
            return [b, *cylinders.fixed_parts(self.scene, [b], [r])], [r], [], first
        along = lambda o: (_points(o) - o0) @ d0                                                      # noqa: E731
        tb, tr = along(barrel), along(rod)
        front, inner, rb = float(tb.max()), float(tr.min()), float(_off(_points(barrel), o0, d0).max())
        sets = {"b": {barrel.name}, "r": {rod.name}, "s": set()}
        for name in sorted(self.parts(shared) - {barrel.name, rod.name}):
            o = self.scene.objects.get(name)
            if o is None or o.type != "MESH":
                continue
            t = along(o)
            c, size = float(t.min() + t.max()) / 2, float(t.max() - t.min())
            ln = _axis_lines(o)
            inside = float(_off(_points(o), o0, d0).max()) <= rb * 1.001 and bool(
                np.any((np.abs(ln[:, 3:] @ d0) > 1 - 1e-6) & (_off(ln[:, :3], o0, d0) < 5e-4)))
            if inside and size > 0.2 * L:
                sets["s"].add(name)
            elif inside and abs(c - inner) < min(abs(c - front), abs(c)):          # the piston, a seal on it
                sets["r"].add(name)
            else:
                sets["b" if c < front + 0.02 * L else "r"].add(name)
        return (*(ball_pick._tops(shared, sets[k]) for k in ("b", "r", "s")), first)

    def leg(self, x, ball, sock, own_socket: bool) -> dict | None:
        """The leg whose half ``x`` has ``ball`` in the part ``sock``; {"rod": True} for a rod of one part."""
        got = self.cylinder(x, ball)
        if got is None:
            return None
        w, q, _d = got
        foot, foot_socket = self.seat(q, [x, w])
        if foot is None or foot.name == sock.name:
            return None
        return {"x": x, "w": w, "p": np.asarray(ball.centre, float), "q": np.asarray(q.centre, float), "sock": sock,
                "foot": foot, "loose": not (own_socket and foot_socket)}

    def write(self, g: dict, others: set) -> dict:
        """A found leg as its text."""
        b, r, s, x_is_barrel = self.halves(g["x"], g["w"], g["p"], g["q"], others)
        why = ""
        if not self._same_mover(g["foot"], self.base):
            why = f"It stands on '{_label(g['foot'])}', not on the base you clicked"
        elif g["loose"]:
            why = "One of its balls sits in a hole, not in a socket of its size"
        have = cylinders.cylinder_of_object(self.scene, b[0]) if b else None
        if have is not None and have.ends != "BALLS":
            why = f"'{have.name}' is a cylinder on pins: remove it in 4 Motion > Cylinders, then look again"
        elif have is None:
            bad = cylinders.check_parts(self.scene, b, r, s)
            why = bad or why
        name = have.name if have is not None else cylinders.default_name(b, r) if b and r else _label(g["x"])
        local = lambda ob, p: [round(float(v), 9) for v in logic.world(ob).inverted() @ Vector(p)]    # noqa: E731
        return {"name": name, "b": [_uid(o) for o in b], "r": [_uid(o) for o in r], "s": [_uid(o) for o in s],
                "on": [_uid(g["foot"]), _uid(g["sock"])], "p": [local(g["foot"], g["q"]), local(g["sock"], g["p"])],
                "low": not x_is_barrel, "use": not why, "why": why, "mine": False}

    @staticmethod
    def _same_mover(a, b) -> bool:
        def mover(o):
            while o is not None and not (o.get(build.PROP_KIND) in cylinders.MOVERS or o.get(build.PROP_ROOT)):
                o = o.parent
            return o
        return mover(a) == mover(b)


def _check_pick(scene, base, plat) -> None:
    for o in (base, plat):
        if o.get(build.PROP_KIND) not in build.MODEL_KINDS:
            raise RuntimeError(f"'{o.name}' is not a part of the model")
        if build.logical_parent(o) is None:
            raise RuntimeError("That is the whole model: click one part of it")
    if base == plat:
        raise RuntimeError("The base and the platform are the same part: click the part the cylinders carry")
    for a, b in ((base, plat), (plat, base)):
        if joints._is_cad_ancestor(a, b):
            raise RuntimeError(f"'{_label(b)}' is inside '{_label(a)}': click single parts, not the sub-assembly that holds both")


def find(scene, item) -> dict:
    """Look for the cylinders between the base and the platform; writes the draft. Ticks the user changed stay."""
    if item.base is None or item.plat is None:
        raise RuntimeError(GONE)
    _check_pick(scene, item.base, item.plat)
    old = draft(item)
    F = Finder(scene, item.base, item.plat)
    lo, hi = (np.array(v, float) for v in build.world_bounds(ball_pick.parts_of([item.plat])))
    pad = NEAR * float(np.linalg.norm(hi - lo))
    near = np.nonzero(np.all((F.shown.lo <= hi + pad) & (F.shown.hi >= lo - pad), axis=1))[0]
    found, notes, seen = [], [], set()
    for i in near:
        x = F.shown.obs[i]
        if x == item.plat or x == item.base:
            continue
        for ball in F.balls_of(x):
            if np.any(ball.centre < lo - pad) or np.any(ball.centre > hi + pad):
                continue
            sock, own = F.seat(ball, [x])
            if sock is None or sock.name not in F.plat_side:
                continue
            g = F.leg(x, ball, sock, own)
            if g is None or g["foot"].name in F.plat_side and not (F.plat_side & F.base_side):
                other = [b for b in F.balls_of(x) if np.linalg.norm(b.centre - ball.centre) > 2.5 * ball.radius]
                if g is None and other and F.seat(other[0], [x])[0] is not None and x.name not in seen:
                    seen.add(x.name)
                    notes.append(f"'{_label(x)}' is a rod without a stroke: it carries no slider and is left out")
                continue
            key = frozenset((g["x"].name, g["w"].name))
            if key not in seen:
                seen.add(key)
                found.append(g)
    d = _write_legs(scene, item, F, found, old)
    d["notes"] = notes
    item.data = _text(d)
    return d


def _write_legs(scene, item, F: Finder, found: list, old: dict) -> dict:
    halves = {o.name for g in found for o in (g["x"], g["w"])}
    ends = {o.name for g in found for o in (g["sock"], g["foot"])} | {item.base.name, item.plat.name}
    was = {frozenset(g["b"] + g["r"]): g for g in old["legs"]}
    legs = []
    for g in found:
        t = F.write(g, (halves | ends) - {g["x"].name, g["w"].name})
        o = was.get(frozenset(t["b"] + t["r"]))
        if o is not None:
            t["mine"] = o.get("mine", False)
            t["use"] = o["use"] if o["why"] == t["why"] else t["use"]
        legs.append(t)
    legs.sort(key=lambda t: _natural(t["name"]))
    d = dict(old, legs=legs)
    top = F.climb(item.plat, {item.base.name} | halves | {g["foot"].name for g in found})
    d["move"] = [_uid(top)]
    here = F.parts(top)
    by = _objects(scene)
    d["also"] = [u for u in old["also"] if u in by and by[u].name not in here]
    for g in found:                                                # a bracket of its own under the platform rides with it
        if g["sock"].name not in here and _uid(g["sock"]) not in d["also"]:
            d["also"].append(_uid(g["sock"]))
    return d


def _natural(s: str) -> list:
    import re
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", s)]


def _objects(scene) -> dict:
    from . import states
    return states.by_uid(scene)


def add_leg(scene, item, obs) -> str:
    """The cylinder one of the parts ``obs`` belongs to joins the list. RuntimeError in words."""
    if item.base is None or item.plat is None:
        raise RuntimeError(GONE)
    parts = ball_pick.parts_of(obs)
    if not parts:
        raise RuntimeError("Click the barrel or the rod of the cylinder in the main window first")
    F = Finder(scene, item.base, item.plat)
    old = draft(item)
    for x in parts:
        for ball in F.balls_of(x):
            sock, own = F.seat(ball, [x])
            g = F.leg(x, ball, sock, own) if sock is not None else None
            if g is None:
                continue
            on = lambda o: float(np.linalg.norm(_middle(o) - _middle(item.plat)))                     # noqa: E731
            if g["foot"].name in F.plat_side - F.base_side or (g["sock"].name not in F.plat_side and
                                                               on(g["foot"]) < on(g["sock"])):
                g = {**g, "x": g["w"], "w": g["x"], "p": g["q"], "q": g["p"], "sock": g["foot"], "foot": g["sock"]}
            t = F.write(g, {g["sock"].name, g["foot"].name, item.base.name, item.plat.name})
            hit = next((o for o in old["legs"] if set(o["b"] + o["r"]) & set(t["b"] + t["r"])), None)
            if hit is not None:
                hit["use"] = True
                item.data = _text(old)
                return hit["name"]
            if cylinders.check_parts(scene, *(_objs(scene, t[k]) for k in ("b", "r", "s"))) and \
                    cylinders.cylinder_of_object(scene, _objs(scene, t["b"])[0]) is None:
                raise RuntimeError(t["why"])
            t["use"] = True
            old["legs"] = sorted(old["legs"] + [t], key=lambda q: _natural(q["name"]))
            if g["sock"].name not in F.plat_side and _uid(g["sock"]) not in old["also"]:
                old["also"].append(_uid(g["sock"]))
            item.data = _text(old)
            return t["name"]
    raise RuntimeError(f"No cylinder with a ball at both ends was found at '{_label(parts[0])}': one ball sits in the base, "
                       "the other in the platform")


def _middle(ob) -> np.ndarray:
    lo, hi = build.world_bounds(ball_pick.parts_of([ob]))
    return (np.array(lo, float) + np.array(hi, float)) / 2


def _objs(scene, uids) -> list:
    by = _objects(scene)
    return [by[u] for u in uids if u in by]


def pick(scene, item, what: str, obs):
    """The clicked part is the base ("base") or the platform ("plat"). A new platform when ``item`` is None. With both
    known its cylinders are looked for at once."""
    obs = [o for o in obs if o.get(build.PROP_KIND) in build.MODEL_KINDS]
    if len(obs) != 1:
        raise RuntimeError("Click one part in the main window first, then press the button" if not obs else
                           "Click only one part: " + ("what the cylinders stand on" if what == "base" else "what they carry"))
    if build.logical_parent(obs[0]) is None:
        raise RuntimeError("That is the whole model: click one part of it")
    if item is not None and is_made(item):
        raise RuntimeError(f"'{item.name}' is set up already: remove its set-up first, or set up another platform")
    other = (item.plat if what == "base" else item.base) if item is not None else None
    if other is not None:
        _check_pick(scene, obs[0], other)
    if item is None:
        s = scene.fresing
        item = s.platforms.add()
        item.uid = uuid.uuid4().hex[:10]
        item["name"] = unique_name(scene, "Platform", skip=item)
        s.platforms_index = len(s.platforms) - 1
    setattr(item, what, obs[0])
    setattr(item, what + "_uid", _uid(obs[0]))
    if item.base is not None and item.plat is not None:
        find(scene, item)
    return item


def also(scene, item, obs) -> None:
    """These parts ride on the platform too."""
    d = draft(item)
    by = _objects(scene)
    mine = [by[u] for u in d["move"] + d["also"] if u in by]
    legs = {u for g in d["legs"] for k in ("b", "r", "s") for u in g[k]}
    new = []
    for o in obs:
        if o == item.base or build.logical_parent(o) is None or (item.base is not None and joints._is_cad_ancestor(o, item.base)):
            raise RuntimeError(f"'{_label(o)}' is or holds the base: it cannot ride on the platform")
        if _uid(o) in legs or any(joints._is_cad_ancestor(o, by[u]) for u in legs if u in by):
            raise RuntimeError(f"'{_label(o)}' belongs to a cylinder")
        if o not in mine and not any(joints._is_cad_ancestor(m, o) for m in mine):
            new.append(_uid(o))
    if not new:
        raise RuntimeError("Click the parts that ride on the platform in the main window first" if not obs else
                           "These parts ride on the platform already")
    d["also"] += new
    item.data = _text(d)


def not_also(item, uid: str) -> None:
    d = draft(item)
    d["also"] = [u for u in d["also"] if u != uid]
    item.data = _text(d)


def use(item, index: int, on: bool) -> None:
    d = draft(item)
    if 0 <= index < len(d["legs"]):
        d["legs"][index]["use"] = bool(on)
        item.data = _text(d)


def set_front(item, front: str) -> None:
    d = draft(item)
    d["front"] = front
    item.data = _text(d)


def notes(scene, item) -> list:
    """[(text, whether it stops Set it up)] for the last page."""
    d = draft(item)
    if item.base is None or item.plat is None:
        return [(GONE, True)]
    legs = [g for g in d["legs"] if g["use"]]
    out = []
    bad = P.count_problem(len(legs))
    if bad:
        out.append((bad, True))
    objs = _objs(scene, d["move"] + d["also"])
    own = {j.name for j in joints_of(scene, item).values()}
    for o in objs:
        j = joints.joint_of_object(scene, o)
        if j is not None and j.name not in own:
            out.append((f"'{_label(o)}' moves with the joint '{j.name}': remove that joint first, the platform gets its own", True))
    if not bad:
        try:
            g, _F = _measure(scene, item, d)
            if P.pull(g, P.OF[len(legs)]) < P.SHAKY:
                out.append(("As the cylinders stand, the platform can move a little although none of them does: on a real "
                            "machine something else would have to hold it", False))
        except (ValueError, KeyError) as exc:
            out.append((str(exc) if isinstance(exc, ValueError) else GONE, True))
        if len(legs) == 3:
            out.append(("Three cylinders hold the height and two tilts. What keeps the platform from sliding sideways is "
                        "something else on the real machine", False))
    return out + [(t, False) for t in d["notes"]]


# ------------------------------------------------------------------------------------------------ making it

def _measure(scene, item, d: dict, strokes=None) -> tuple:
    """(``core.Legs`` in the platform's frame, the frame in world coordinates) from where the balls are now."""
    by = _objects(scene)
    legs = [g for g in d["legs"] if g["use"]]
    W = {u: logic.world(by[u]) for g in legs for u in g["on"]}
    a = np.array([W[g["on"][0]] @ Vector(g["p"][0]) for g in legs])
    b = np.array([W[g["on"][1]] @ Vector(g["p"][1]) for g in legs])
    mid, R = P.axes(b, a, d["front"])
    F = np.eye(4)
    F[:3, :3], F[:3, 3] = R, mid
    n = len(legs)
    closed, full = strokes if strokes is not None else (np.zeros(n), np.ones(n))
    return P.legs(P.to_frame(a, mid, R), P.to_frame(b, mid, R), closed, full), F


def _strokes(cs) -> tuple:
    return np.array([c.closed_length for c in cs]), np.array([c.full_stroke for c in cs])


def set_up(scene, item):
    """Make its cylinders and joints from the draft; made before: the joints are made again, names kept. RuntimeError in
    words – then no half set-up stays."""
    from . import animation, vessel_motion
    bad = [t for t, stops in notes(scene, item) if stops]
    if bad:
        raise RuntimeError(bad[0])
    if animation.has_keys(scene):
        animation.clear_keys(scene)
    uid = item.uid
    before = made(item) if is_made(item) else None
    names = {k: j.name for k, j in joints_of(scene, item).items()}
    d = copy.deepcopy(draft(item))
    with vessel_motion.at_rest(scene):
        _drop_joints(scene, item)
        item = by_uid(scene, uid)
        if before is not None:                                      # a cylinder of ours that is not used any more
            keep = {u for g in d["legs"] if g["use"] for u in g["b"]}
            for g in before["legs"]:
                if g.get("mine") and not keep & set(g["b"]):
                    _drop_cylinder(scene, g)
                    for h in d["legs"]:
                        if set(h["b"]) & set(g["b"]):
                            h["mine"] = False
        new = []
        try:
            _make_cylinders(scene, d, new)
            _make_joints(scene, by_uid(scene, uid), d, names)
        except Exception as exc:  # noqa: BLE001 - whatever stops it, no half set-up stays
            _drop_joints(scene, by_uid(scene, uid))
            for n in new:
                if cylinders.find(scene, n) is not None:
                    cylinders.remove(scene, cylinders.find(scene, n))
            by_uid(scene, uid).made = ""
            raise RuntimeError(f"The platform could not be set up: {exc}") from exc
    item = by_uid(scene, uid)
    item.data = item.made = _text(d)
    item.last = ""
    SAID.pop(uid, None)
    joints._update(scene)
    vessel_motion.changed(scene) if len(scene.fresing.flex) or len(scene.fresing.cables) else vessel_motion.sync(scene)
    return by_uid(scene, uid)


def _make_cylinders(scene, d: dict, new: list) -> None:
    by = _objects(scene)
    for g in d["legs"]:
        if not g["use"]:
            continue
        b, r, s = ([by[u] for u in g[k] if u in by] for k in ("b", "r", "s"))
        if not b or not r:
            raise RuntimeError(f"the barrel or rod of '{g['name']}' is no longer in the model")
        if cylinders.cylinder_of_object(scene, b[0]) is not None:
            continue
        ends = [(Vector(logic.world(by[u]) @ Vector(p)), Vector((0, 0, 1)), by[u]) for u, p in zip(g["on"], g["p"])]
        if not g["low"]:
            ends.reverse()
        c, _n = cylinders.create(scene, b, r, *ends, name=g["name"], stages=s, ends="BALLS", barrel_carrier=ends[0][2],
                                 rod_carrier=ends[1][2])
        g["mine"] = True
        new.append(c.name)


def _make_joints(scene, item, d: dict, names: dict) -> None:
    by = _objects(scene)
    base = item.base
    objs = [by[u] for u in d["move"] + d["also"] if u in by]
    joints._update(scene)
    cs = []
    for g in d["legs"]:
        if g["use"]:
            cs.append(cylinders.cylinder_of_object(scene, by[g["b"][0]]))
    g, F = _measure(scene, item, d, _strokes(cs))
    Wb = np.array(logic.world(base))
    d["F"] = (np.linalg.inv(Wb) @ F).ravel().tolist()
    d["C"] = (np.linalg.inv(Wb) @ np.array(logic.world(objs[0]))).ravel().tolist()
    d["A"], d["B"] = g.A.tolist(), g.B.tolist()
    keys = P.OF[len(g.A)]
    limits = _limits(g, keys)
    name, uid = item.name, item.uid
    at, (x, y, z) = Vector(F[:3, 3]), (Vector(F[:3, k]) for k in range(3))
    way = {"height": z, "shift_x": x, "shift_y": y, "tilt_x": x, "tilt_y": y, "turn": z}
    with joints._batch(scene, objs=[base, *objs]):
        on = base
        for k in keys:
            kind = "SLIDE" if k in P.SLIDES else "ROTATE"
            j = joints.create(scene, kind, objs if k == keys[-1] else [], at, way[k], base=on, ref=on, stack=False,
                              allow_empty=True, name=names.get(k) or f"{name} {P.WORDS[k]}")
            _set_limits(scene, j, *limits[k])
            j.motion[TAG] = f"{uid}:{k}"
            on = j.motion


def _limits(g: P.Legs, keys) -> dict:
    """How far each value ever goes: the height by itself, the others at the height that lets them go furthest (a model
    is often drawn with its cylinders fully in: nothing tilts there)."""
    lo, hi = P.ranges(g, ("height",))["height"]
    out = {"height": (lo, hi)}
    at = [{"height": lo + (hi - lo) * t} for t in (0.0, 0.25, 0.5, 0.75, 1.0)] + [{}]
    for k in keys[1:]:
        far = P.ranges(P.legs(g.A, g.B, np.zeros(len(g.A)), g.full * 0 + 1e3), (k,))[k]
        ends = [(P.stop(g, v, k, far[0]), P.stop(g, v, k, far[1])) for v in at]
        out[k] = (min(e[0] for e in ends), max(e[1] for e in ends))
    return out


def _set_limits(scene, j, lo: float, hi: float) -> None:
    if j.kind == "ROTATE":
        joints._set_raw(j, use_limits=True, rot_min=lo, rot_max=hi)
    else:
        joints._set_raw(j, use_limits=True, slide_min=lo, slide_max=hi)
    joints.apply_limits(j, 10.0, clamp=False)


def _drop_joints(scene, item) -> None:
    js = joints_of(scene, item)
    names = [js[k].name for k in reversed(P.KEYS) if k in js]
    if names:
        joints.remove_many(scene, names)


def _drop_cylinder(scene, g: dict) -> None:
    obs = _objs(scene, g["b"])
    c = cylinders.cylinder_of_object(scene, obs[0]) if obs else None
    if c is not None:
        cylinders.remove(scene, c)


def take_off(scene, item) -> None:
    """Its joints, the cylinders the app made for it and its row go; the parts stand as drawn again."""
    from . import animation, vessel_motion
    if animation.has_keys(scene):
        animation.clear_keys(scene)
    uid, d = item.uid, made(item)
    _drop_joints(scene, item)
    for g in d["legs"]:
        if g.get("mine"):
            _drop_cylinder(scene, g)
    s = scene.fresing
    s.platforms.remove(list(platforms(scene)).index(by_uid(scene, uid)))
    s.platforms_index = max(0, min(s.platforms_index, len(s.platforms) - 1))
    SAID.pop(uid, None)
    vessel_motion.sync(scene)


# ------------------------------------------------------------------------------------------------ the sliders

def _geometry(scene, item) -> tuple:
    """(``core.Legs`` with the strokes the cylinders have now, their names) or (None, []) when one is missing."""
    d = made(item)
    cs = leg_cylinders(scene, item)
    if not d.get("A") or len(cs) != len(d["A"]) or any(c is None for c in cs):
        return None, []
    return P.legs(d["A"], d["B"], *_strokes(cs)), [c.name for c in cs]


def values(scene, item) -> dict:
    return {k: joints.get_value(j) for k, j in joints_of(scene, item).items()}


def _beside(scene, item, now: dict):
    """What else moves the platform against its base (4 x 4 in its frame): the sea while it is kept still. None: nothing."""
    from . import vessel_motion
    if not item.still or not vessel_motion.effective(scene):
        return None
    bpy.context.view_layer.update()
    d = made(item)
    objs = moved_objs(scene, item)
    if not objs or item.base is None:
        return None
    F, C = (np.array(d[k], float).reshape(4, 4) for k in ("F", "C"))
    rel = np.linalg.inv(np.array(logic.world(item.base))) @ np.array(logic.world(objs[0]))
    return np.linalg.inv(F) @ rel @ np.linalg.inv(C) @ F @ np.linalg.inv(P.place(now))


def set_value(scene, item, key: str, want: float) -> float:
    """A slider: the value, or the last one every cylinder reaches."""
    j = joints_of(scene, item).get(key)
    if j is None or j.follows:
        return 0.0
    g, names = _geometry(scene, item)
    if g is None:
        return joints.set_value(j, want)
    _refresh(scene, item, g)
    now = values(scene, item)
    asked, want = want, joints.clamp(j, want)
    D = _beside(scene, item, now)
    v = P.stop(g, now, key, want, D)
    SAID.pop(item.uid, None)
    if abs(v - asked) > 1e-6:
        L = g.lengths(dict(now, **{key: v + (1e-3 if asked > v else -1e-3)}), D)
        o = P.over(L, g.closed, g.full)
        k = int(np.abs(o).argmax())
        SAID[item.uid] = f"Stops here: '{names[k]}' is at the end of its stroke"
    return joints.set_value(j, v)


def get_value(scene, item, key: str) -> float:
    j = joints_of(scene, item).get(key)
    return joints.get_value(j) if j is not None else 0.0


def _refresh(scene, item, g: P.Legs) -> None:
    """A stroke was typed in 4 Motion > Cylinders since: the joints' limits follow."""
    sig = _text([[round(float(v), 6) for v in g.closed], [round(float(v), 6) for v in g.full]])
    if item.strokes == sig:
        return
    if item.strokes:
        js = joints_of(scene, item)
        for k, (lo, hi) in _limits(g, [k for k in P.KEYS if k in js]).items():
            if k in js:
                _set_limits(scene, js[k], lo, hi)
    item.strokes = sig


def back_to_start(scene, item) -> None:
    for j in joints_of(scene, item).values():
        if not j.follows:
            joints.set_value(j, 0.0)
    SAID.pop(item.uid, None)


def reach_now(scene, j):
    """(least, most) value of a platform's joint from where the platform stands now – None for any other joint (Review's
    test move: all cylinders go along, none is asked for more than its stroke)."""
    item = of_joint(scene, j)
    if item is None or j.follows:
        return None
    g, _names = _geometry(scene, item)
    if g is None:
        return None
    now, key = values(scene, item), str(j.motion[TAG]).partition(":")[2]
    D = _beside(scene, item, now)
    lo, hi = joints.limits(j)
    v = now[key]
    return min(v, P.stop(g, now, key, lo, D)), max(v, P.stop(g, now, key, hi, D))


def margin(scene, item) -> tuple:
    """(how far the cylinder that is nearest to an end of its stroke still can go – m, below 0: past it –, its name)."""
    best = None
    for c in cylinders_of(scene, item):
        out = cylinders.length_now(c) - c.closed_length
        m = min(out, c.full_stroke - out)
        if best is None or m < best[0]:
            best = (m, c.name)
    return best or (0.0, "")


def state_words(scene, item) -> tuple:
    """(text, whether it is a problem): the two rows under the sliders, always there."""
    why = problem(scene, item)
    if why:
        return why, True
    m, name = margin(scene, item)
    if m < -4 * P.TOL:                                      # a slider stops within TOL of the end: rounding is not a problem
        return f"'{name}' is {P.mm(-m)} past the end of its stroke", True
    if item.uid in SAID:
        return SAID[item.uid], False
    return f"Nearest to its end: '{name}', {P.mm(max(0.0, m))} left", False


# ------------------------------------------------------------------------------------------------ still at sea

def kept_still(scene) -> dict:
    """{object name: 0 … 1} of the platforms kept still at sea (asked by ``vessel_motion.marked``)."""
    out = {}
    if not hasattr(scene.fresing, "platforms"):
        return out
    for item in scene.fresing.platforms:
        if item.still and item.made:
            for o in moved_objs(scene, item):
                out[o.name] = item.good / 100.0
    return out


def share_of(ob) -> float:
    """How well the thing ``ob`` is kept still: the influence of its Still constraint (1 for anything but a platform)."""
    p = ob.parent
    if p is None or TAG not in p:
        return 1.0
    uid = str(p[TAG]).partition(":")[0]
    for sc in bpy.data.scenes:
        item = by_uid(sc, uid) if hasattr(sc, "fresing") else None
        if item is not None:
            return min(1.0, max(0.0, item.good / 100.0)) if item.still else 1.0
    return 1.0


def still_key(scene) -> str:
    """'' without one kept still."""
    got = kept_still(scene) if len(scene.fresing.platforms) else {}
    return json.dumps(sorted(got.items())) if got else ""


def still_changed(item, _context=None) -> None:
    """Keep still or how well was changed."""
    from . import vessel_motion
    scene = item.id_data
    SAID.pop(item.uid, None)
    if is_made(item):
        item.last = ""
        vessel_motion.changed(scene)


def partly(U, V, share: float, at) -> Matrix:
    """A Child Of of influence ``share`` as one matrix in front: ``U`` what moves the thing without it, ``V`` with all of
    it, ``at`` where the thing is now. (Blender mixes the two places in a straight line and turns the shortest way.)"""
    mix = Matrix([[(1 - share) * U[i][k] + share * V[i][k] for k in range(4)] for i in range(4)])
    rest = mix.inverted_safe() @ Vector(at)
    R = U.to_quaternion().slerp(V.to_quaternion(), share).to_matrix().to_4x4()
    R.translation = Vector(at) - R @ rest
    return R


# ------------------------------------------------------------------------------------------------ the film

def after_build(scene, frames: int) -> list[str]:
    """What the film asks of each platform's cylinders, every frame looked at; the words also stay on the platform."""
    items = [i for i in platforms(scene) if is_made(i)]
    if not items or frames < 1:
        return []
    from . import flex
    todo = []
    for item in items:
        cs = cylinders_of(scene, item)
        todo.append((item.uid, [(c.name, c.frame, c.pin, c.closed_length, c.full_stroke) for c in cs]))
    try:
        W = flex.read_places(scene, [o for _u, cs in todo for c in cs for o in c[1:3]], 1, frames)
    except Exception as exc:  # noqa: BLE001 - a Build never stops at this look
        return [f"The strokes of the platform's cylinders could not be checked: {exc}"]
    fps = scene.render.fps / scene.render.fps_base
    out = []
    for uid, cs in todo:
        item = by_uid(scene, uid)
        if not cs:
            continue
        L = np.column_stack([np.linalg.norm(W[a.name][:, :3, 3] - W[b.name][:, :3, 3], axis=1) for _n, a, b, _c, _f in cs])
        closed, full = np.array([c[3] for c in cs]), np.array([c[4] for c in cs])
        lines = P.film_lines(P.film(L, closed, full, [c[0] for c in cs]), fps)
        left = np.minimum(L - closed, closed + full - L).min(0)
        k = int(left.argmin())
        item.last = _text({"bad": lines, "good": "" if lines else
                           f"All cylinders reach through the film; '{cs[k][0]}' has {P.mm(max(0.0, float(left[k])))} left"})
        out += lines
    return out


def less_twice(scene, lines: list) -> list:
    """``cylinders.after_build``'s sentences without those about a platform's strokes (said by ``after_build``)."""
    mine = tuple(f"'{c.name}' is " for i in platforms(scene) if is_made(i) for c in cylinders_of(scene, i))
    return [t for t in lines if not (mine and t.startswith(mine) and " too " in t)]


def after_clear(scene) -> None:
    for i in platforms(scene):
        if i.last:
            i.last = ""


def film_words(item) -> tuple:
    """([what is wrong in the built film], the line when nothing is)."""
    try:
        d = json.loads(item.last) if item.last else {}
    except ValueError:
        d = {}
    return list(d.get("bad", ())), str(d.get("good", ""))


def said_by_the_film(scene, j) -> list:
    """For Review: the built film's words, at the platform's first joint only."""
    item = of_joint(scene, j)
    if item is None or not str(j.motion[TAG]).endswith(":height"):
        return []
    return film_words(item)[0]


# ------------------------------------------------------------------------------------------------ copies, removal, update

def _part_ids(d: dict) -> set:
    return {u for g in d["legs"] if g["use"] for k in ("b", "r", "s", "on") for u in g[k]} | set(d["move"]) | set(d["also"])


def _mapped(d: dict, to) -> dict:
    """The text with other part ids (``to(id)`` -> id or None: gone); a leg that lost its barrel, rod or a socket goes."""
    out = copy.deepcopy(d)
    legs = []
    for g in out["legs"]:
        for k in ("b", "r", "s"):
            g[k] = [n for n in (to(u) for u in g[k]) if n]
        g["on"] = [to(u) for u in g["on"]]
        if g["b"] and g["r"] and all(g["on"]):
            legs.append(g)
    out["legs"] = legs
    for k in ("move", "also"):
        out[k] = [n for n in (to(u) for u in out[k]) if n]
    return out


def for_copy(scene, names: set, joint_names: list, left: list) -> list:
    """The platforms whose base, platform and cylinders are all among the copied objects ``names``, as plain data; the
    joints of any other one stay behind."""
    out = []
    by = _objects(scene) if len(platforms(scene)) else {}
    for item in platforms(scene):
        if not is_made(item) or item.base is None or item.plat is None:
            continue
        mine = [j.name for j in joints_of(scene, item).values()]
        obs = {by[u].name for u in _part_ids(made(item)) if u in by} | {item.base.name, item.plat.name}
        if obs <= names and not problem(scene, item):
            joint_names += [n for n in mine if n not in joint_names]
            out.append({"uid": item.uid, "name": item.name, "base": _uid(item.base), "plat": _uid(item.plat),
                        "data": item.data, "made": item.made, "still": item.still, "good": item.good})
        elif obs & names - {item.base.name}:
            joint_names[:] = [n for n in joint_names if n not in mine]
            left.append(f"Platform '{item.name}' is only partly in the copy: its sliders stay behind")
    return out


def copy_to(scene, one: list, uids: dict, by_uid_new: dict, names_j: dict) -> None:
    for r in one:
        base, plat = (by_uid_new.get(uids.get(r[k], "")) for k in ("base", "plat"))
        if base is None or plat is None:
            continue
        s = scene.fresing
        item = s.platforms.add()
        item.uid = uuid.uuid4().hex[:10]
        item["name"] = unique_name(scene, r["name"], skip=item)
        item.base, item.plat, item.base_uid, item.plat_uid = base, plat, _uid(base), _uid(plat)
        for key in ("data", "made"):
            item[key] = _text(_mapped(_load(r[key]), uids.get))
        item["still"], item["good"] = r["still"], r["good"]
        for n in names_j.values():
            j = joints.find(scene, n)
            t = str(j.motion.get(TAG) or "") if j is not None and j.motion is not None else ""
            if t.startswith(r["uid"] + ":"):
                j.motion[TAG] = f"{item.uid}:{t.partition(':')[2]}"
        s.platforms_index = len(s.platforms) - 1


def going(scene, names: set) -> list:
    """The platforms that lose their base, platform or a cylinder's part with the objects ``names`` (a Remove)."""
    out = []
    by = _objects(scene) if len(platforms(scene)) else {}
    for item in platforms(scene):
        obs = {o.name for o in (item.base, item.plat) if o is not None}
        if is_made(item):
            obs |= {by[u].name for u in _part_ids(made(item)) if u in by}
        if obs & names:
            out.append(item)
    return out


def after_model_update(scene, by_uid_new: dict, mapping: dict) -> list[str]:
    """Every platform finds its parts again; one whose balls moved gets its joints again where they are now. (Its joints
    and cylinders were built again by their own modules before this.)"""
    out: list = []
    for uid in [i.uid for i in platforms(scene)]:
        item = by_uid(scene, uid)
        name = item.name
        try:
            out += _update_one(scene, item, by_uid_new, mapping)
        except Exception as exc:  # noqa: BLE001 - a model update never stops at a platform
            out.append(f"Platform '{name}' could not be fitted to the new model: {exc}. Look at it in the Set-up window")
    return out


def _update_one(scene, item, by_uid_new, mapping) -> list[str]:
    from . import vessel_motion
    here = _objects(scene)
    d, m, uid, name = draft(item), made(item), item.uid, item.name
    olds = _part_ids(d) | _part_ids(m)
    if all(u in here and u not in mapping for u in olds) and item.base is not None and item.plat is not None \
            and not any(u in by_uid_new for u in olds):
        return []                                                   # another model was updated

    def to(u):
        n = str(mapping.get(u, u))
        return n if n in here else None
    base = here.get(to(item.base_uid) or "") if item.base_uid else item.base
    plat = here.get(to(item.plat_uid) or "") if item.plat_uid else item.plat
    if base is None or plat is None:
        gone = "base" if base is None else "platform"
        if is_made(item):
            _drop_joints(scene, item)
        s = scene.fresing
        s.platforms.remove(list(platforms(scene)).index(by_uid(scene, uid)))
        s.platforms_index = max(0, min(s.platforms_index, len(s.platforms) - 1))
        return [f"Platform '{name}' removed: its {gone} is no longer in the model"]
    item.base, item.plat, item.base_uid, item.plat_uid = base, plat, _uid(base), _uid(plat)
    new_d, new_m = _mapped(d, to), _mapped(m, to)
    if not is_made(item):
        item.data = _text(new_d)
        return []
    lost = sum(g["use"] for g in m["legs"]) - sum(g["use"] for g in new_m["legs"])
    item.data, item.made = _text(new_d), _text(new_m)
    if lost:
        return [f"Platform '{name}': {plural(lost, 'cylinder')} no longer in the model. Look for them again in the Set-up window"]
    with vessel_motion.at_rest(scene), joints.cad_pose(scene):
        cs = leg_cylinders(scene, item)
        if any(c is None for c in cs):
            return [f"Platform '{name}': one of its cylinders was not built again. Press Set it up again in the Set-up window"]
        moved = False
        for g, c in zip([g for g in new_m["legs"] if g["use"]], cs):
            low, high = (c.frame, c.pin) if g["low"] else (c.pin, c.frame)
            for k, e in enumerate((low, high)):
                at = logic.world(here[g["on"][k]]).inverted() @ logic.world(e).translation
                if (at - Vector(g["p"][k])).length > 1e-5:
                    moved = True
                g["p"][k] = [round(float(v), 9) for v in at]
            if c.measured:
                cylinders.estimate(scene, c)                        # its shapes may be new: the stroke is read again
        if not moved:
            _g, F = _measure(scene, item, new_m)
            was = np.array(logic.world(base)) @ np.array(m["F"]).reshape(4, 4)
            moved = bool(np.abs(F - was).max() > 1e-4)
    if not moved:
        item.data = item.made = _text(new_m) if _core(new_d) == _core(new_m) else item.made
        return []
    now = values(scene, item)
    item.data = _text(new_m)
    item = set_up(scene, item)
    for k in P.KEYS:                                                # it stands as high and tilted as before
        if k in now:
            set_value(scene, item, k, now[k])
    return [f"Platform '{name}': the balls of its cylinders moved: its joints turn about the new middle now"]


# ------------------------------------------------------------------------------------------------ the test model

def example(scene, base: str = "GANGWAY.BASE", plat: str = "PLATFORM", name: str = "Gangway platform"):
    """One of the two platforms of tools/make_test_platforms.py as the buttons set it up (tour, PC check, tests, guide)."""
    named = lambda n: ball_pick._named(scene, n)                                                      # noqa: E731
    scene.fresing.platforms_index = -1
    item = pick(scene, None, "base", [named(base)])
    item = pick(scene, item, "plat", [named(plat)])
    item.name = name
    return set_up(scene, item)


def set_up_test(scene):
    """The gangway kept still in a rough sea and the table tilting beside it, with the animation "Still at sea" (not built).
    Shared by the tour, the PC check, the tests and the guide."""
    from . import vessel_motion
    example(scene)
    example(scene, "TABLE.BASE", "TABLE", "Table")
    s = scene.fresing
    s.sea.type = "CUSTOM"                                    # the plain rough sea, also where a new project has another type
    s.background, s.sea_state = "SEA", "ROUGH"
    s.sea.type = "CUSTOM"
    s.vessel.heading, s.vessel.enabled = "BEAM", True
    platforms(scene)[0].still = True
    vessel_motion.sync(scene)
    js = [joints_of(scene, i) for i in platforms(scene)]
    names = [{k: j.name for k, j in q.items()} for q in js]
    a = s.animations.add()
    a.name, a.fps = "Still at sea", "25"
    s.animations_index = len(s.animations) - 1
    for joint, start, seconds, to in ((names[1]["height"], 0.0, 1.5, 0.12), (names[1]["tilt_x"], 1.5, 1.5, 0.08),
                                      (names[1]["tilt_y"], 2.5, 1.5, -0.08), (names[1]["tilt_x"], 4.0, 2.0, -0.08),
                                      (names[1]["tilt_y"], 5.5, 2.0, 0.0), (names[1]["tilt_x"], 7.5, 1.5, 0.0),
                                      (names[1]["height"], 8.5, 1.5, 0.0),
                                      (names[0]["turn"], 5.0, 2.5, 0.14), (names[0]["turn"], 7.5, 2.5, 0.0)):
        b = a.blocks.add()
        b.kind, b.joint, b.start, b.duration = "JOINT", joint, start, seconds
        b.use_from = False
        if joint.endswith(P.WORDS["height"]):
            b.to_dist = to
        else:
            b.to_angle = to
    return a


def test_check(scene, looks: int = 25) -> dict:
    """mm: "ball" = the worst ball beside its socket, "still" = how far the gangway platform leaves its height and place
    before it turns, "ship" = how far the ship moves it would have taken along."""
    plat, hull = ball_pick._named(scene, "PLATFORM"), ball_pick._named(scene, "HULL")
    keep, last = scene.frame_current, scene.frame_end
    ball, at, ship = 0.0, [], []
    try:
        for f in np.linspace(1, last, looks).round().astype(int):
            scene.frame_set(int(f))
            bpy.context.view_layer.update()
            ball = max(ball, max(ball_pick.test_errors(scene).values()))
            ship.append(np.array(hull.matrix_world.translation))
            at.append(np.array(moved_objs(scene, platforms(scene)[0])[0].matrix_world)[2, 3])
            assert plat is not None
    finally:
        scene.frame_set(keep)
    ship = np.array(ship)
    return {"ball": ball, "still": float(np.ptp(at)) * 1000.0,
            "ship": float(np.linalg.norm(ship[:, None] - ship[None], axis=2).max()) * 1000.0}
