"""The loader crane cut into the pieces that move (task 0897b): the crane of ``_shape.py`` as it is drawn, sorted into bodies, each in its own axes, and
where every body stands for a state of the crane (``poses``). Nothing is drawn a second time: a better shape there is a better shape here.

**The crane's own axes** (``C``): x ahead of the truck, y left, z up from the frame's top, 0 on the slewing axis. The booms stand in an upright plane
through that axis: ``u`` = away from it, ``w`` = to the left of ``u`` (``_numbers.py``). The outer boom and all that hangs on it lies beside the
plane, at ``w = -off``.

**A state** (:class:`State`, arrays, one row per moment): ``slew`` (rad, 0 = ahead, + left), ``a`` / ``b`` (rad, the main and the outer boom above
the horizontal), ``ext`` (m, all extensions together), ``legs`` (0 … 1, the beams out), ``down`` (0 … 1, the legs swung down), ``feet`` (n, 2: m the
right and the left foot is pushed out), ``yaw`` (rad, how the hook is turned in ``C``), ``lean`` (n, 3: a turn vector in ``C``, what
hangs swings by it).

**Bodies** (names): ``base``; ``leg_r1``, ``leg_r2``, ``leg_r``, ``foot_r`` and the same with l; ``column``, ``main``, ``lift_barrel``, ``lift_rod``,
``link``, ``lever``, ``fold_barrel``, ``fold_rod``, ``outer``, ``ext1`` …, ``shackle``, ``hook``.
"""
from __future__ import annotations

import functools
import math
from dataclasses import dataclass, replace

import numpy as np

from . import _numbers as N
from . import _shape
from ._tools import LINKS
from .. import kit
from ..kit import revolve, tube

FLOP = (math.radians(-102), math.radians(-76))       # the outer boom's angle over which the hook leaves its peg and hangs, and back
LOWEST = math.radians(-74)               # the outer boom hangs down no steeper while it works
SPIN = math.pi / 2                       # stowed, the hook lies flat: a quarter turn about its own swivel


@dataclass(frozen=True)
class Hose:
    """Hoses between two bodies: ``lines`` (m, k, 3) = the points of each, in the axes of the body ``on[k]`` they are held by."""
    name: str
    mat: str
    r: float
    on: tuple
    lines: np.ndarray


@dataclass
class State:
    slew: np.ndarray
    a: np.ndarray
    b: np.ndarray
    ext: np.ndarray
    legs: np.ndarray
    down: np.ndarray
    feet: np.ndarray
    yaw: np.ndarray
    lean: np.ndarray

    def __len__(self):
        return len(self.slew)

    def row(self, i) -> "State":
        return State(*(np.atleast_1d(getattr(self, k)[i]) if getattr(self, k).ndim == 1 else getattr(self, k)[i][None] for k in FIELDS))

    @classmethod
    def joined(cls, parts) -> "State":
        return cls(*(np.concatenate([getattr(p, k) for p in parts]) for k in FIELDS))


FIELDS = ("slew", "a", "b", "ext", "legs", "down", "feet", "yaw", "lean")


class _Cut(_shape.Work):
    """Draws the folded crane and writes down which body each piece belongs to, by what draws it and by the piece's name."""

    def __init__(self, v, lean=0):
        super().__init__(v, lean)
        self.got: list = []                                             # (body, piece in the plane of the booms)
        self.runs: list = []                                            # hoses: (name, mat, r, bodies, points)
        self.heads: list = []

    # .......................................................................... drawing
    def cut(self):
        from . import moving_legs
        S, p, k = self.S, self.p, self.k
        A, B = _shape.Lay(p.p1, p.a), _shape.Lay(p.p2, p.b)
        self.take(self.column, "column")
        self.take(self.main_boom, "main")
        self.take(lambda: self.knuckle(A, S.main, B, p.rel, k, 0.0, self.half, self.past), "main", self._knuckle())
        self.take(self.outer_boom, "outer", self._outer())
        self.hangs(B)
        self.take({"remote": lambda: None, "levers": lambda: None, "seat": self.high_seat}[self.v.control], "column")
        moving_legs.cut(self)
        return self

    def take(self, draw, body, sort=None):
        i = len(self.arm)
        self.now = body
        draw()
        for q in self.arm[i:]:
            self.got.append((sort(q) if sort else getattr(q, "_body", body), q))

    def ram(self, a, b, r, w, shut, *args, **kw):
        i = len(self.arm)
        super().ram(a, b, r, w, shut, *args, **kw)
        kind = "lift" if self.now == "main" and not getattr(self, "_in_knuckle", False) else "fold"
        eyes = 0
        for q in self.arm[i:]:
            rod = q.name == "CYLINDER ROD"
            if q.name == "CYLINDER EYE":
                eyes += 1
                rod = eyes == 2
            q._body = f"{kind}_{'rod' if rod else 'barrel'}"

    def knuckle(self, *args, **kw):
        self._in_knuckle = True
        super().knuckle(*args, **kw)
        self._in_knuckle = False

    def _knuckle(self):
        """The pins in the order they are drawn: K, J, Q, the knuckle's own, the cylinder's foot."""
        n = [0]
        on = ("main", "link", "outer", "main", "main")

        def body(q):
            if q.name == "PIN":
                n[0] += 1
            if q.name in ("PIN", "PIN KEEPER", "PIN BOLT", "GREASE NIPPLE"):
                return on[max(0, min(n[0], 5) - 1)]
            return {"KNUCKLE FORK": "outer", "KNUCKLE LINK": "link", "KNUCKLE LEVER": "lever"}.get(q.name) or getattr(q, "_body", "main")
        return body

    def _outer(self):
        """The heads and the cylinders in the order they are drawn, the thickest first."""
        n = {"head": -1, "ram": -1}

        def body(q):
            if q.name == "BOOM HEAD":
                n["head"] += 1
            if q.name == "EXTENSION CYLINDER":
                n["ram"] += 1
            if q.name in ("BOOM HEAD", "HEAD PAD BOLT"):
                return self._ext(n["head"])
            if q.name == "EXTENSION CYLINDER":
                return self._ext(n["ram"])
            if q.name in ("CYLINDER ROD", "ROD NUT"):
                return self._ext(n["ram"] + 1)
            if q.name.startswith("EXTENSION "):
                return self._ext(int(q.name.split()[1]))
            if q.name == "BOOM TIP" or q.name in ("PIN", "PIN KEEPER", "PIN BOLT", "GREASE NIPPLE") and n["head"] >= self.p.n:
                return self._ext(self.p.n)
            return "outer"
        return body

    @staticmethod
    def _ext(q):
        return f"ext{q}" if q else "outer"

    def telescope(self, *args, **kw):
        got = super().telescope(*args, **kw)
        self.heads = got[0]
        self.hub = len(self.arm)
        return got

    def hose(self, pts, r=.012, mat="dark", spline=4, name="HOSE"):
        """A hose over a joint: kept as points, each held by the body it lies on."""
        if self.v.near:
            self.runs.append((name, mat, r, ("column",) * 5 + ("main",) * 2 if len(pts) == 7 else ("main", "main", "outer", "outer"), pts))

    def hangs(self, B):
        """The hook on the pin at the boom's end, drawn hanging straight down from it, and how it lies on the road."""
        v = self.v
        links = LINKS["hook"](self)
        i = len(self.arm)
        p2, tilt = self.stowed(links, "hook")
        at = self.last.pin
        self.stow = (math.atan2(at[1] - p2[1], at[0] - p2[0]), tilt)
        held = self.hung[-1][1]
        for q in self.arm[held:]:                                       # the peg stands on the head beside it
            x = float((B.R.T @ (q.V.mean(0) - [B.o[0], 0, B.o[1]]))[0])
            E = self.last
            j = min(range(len(E.heads)), key=lambda h: abs((E.heads[h][0] + E.heads[h][1]) / 2 - x)) if x > E.heads[0][0] else 0
            self.got.append((self._ext(j), q))
        out, z, body = links
        self.link = -z                                                  # from the pin down to where the second link hangs
        self.free_hung = [("shackle", q) for q in out]
        self.free_hung += [("hook", q) for q in body]
        V = np.concatenate([q.V for q in body])
        self.deep = self.link - float(V[:, 2].min())
        h = .28 * self.k + .06
        self.seat = self.link - .035 * self.k + .86 * h                 # where a ring hangs in the hook's bend
        self.eye = -.12 * .34 * h                                       # ... and how far beside its middle
        del self.arm[i:]


def still(v):
    """What does not move of a crane whose arm and legs are bodies: the part that is drawn with the truck."""
    from ..modular import Values
    w = _shape.Work(Values(v._module, {**v._got, "pose": "folded", "legs": "up", "jib": "none", "tool": "hook"}, "close" if v.close else "near" if v.near else "light", False))
    w.stand()
    w.supply()
    if v.control != "seat":
        {"remote": w.remote, "levers": w.levers}[v.control]()
    return w.finish()


# how steep (degrees) the outer boom may stand with the hook still clear of its end whichever way the hook is turned, by the number of extensions: measured on
# the drawn shapes, one degree less (task 0897b; a change of what is drawn at the boom's end: tests/test_loader_crane_move.py says so)
CLEAR = {"xs": (28, 21, 21, 27, 28, 28, 31, 31), "s": (29, 22, 28, 28, 29, 29, 32, 32), "m": (25, 24, 25, 25, 31, 31, 33, 33),
         "l": (27, 25, 27, 32, 32, 33, 33, 33), "xl": (28, 26, 28, 30, 30, 35, 35, 35)}


@dataclass(frozen=True)
class Crane:
    """What the solver and the drawing know of one crane; made by :func:`crane_of`."""
    S: object                           # its ``_numbers.Size``
    n: int                              # extensions, …
    pushed: int                         # … with a cylinder: the others stay in
    behind_cab: bool
    frame_z: float
    k: float
    p1: tuple
    off: float                          # the outer boom lies this far to the right of the booms' plane
    tz: float                           # the pin at the outer boom's end stands this far beside its axis (upwards)
    link: float                         # from that pin to the second link of what hangs
    seat: float                         # from that pin down to where the load hangs, everything plumb
    deep: float                         # … and to the lowest point
    eye: float                          # x of that place in the hook's own axes
    stow: tuple                         # how the two links lie on the road (rad, from the boom's own way back)
    fold: tuple                         # (a, b) folded
    axis: tuple                         # the slewing axis in the module's axes (x, y)
    front: float                        # x of the front beam of the legs before the axis
    zc: float                           # the legs' beams above the frame
    y_in: float
    y_out: float                        # the legs out: from the truck's middle
    y_mid: float                        # y of the slewing axis: the truck's middle lies at -y_mid
    foot: float                         # a leg's foot under the beam while its rod is in
    pad: float
    half: float                         # half the height of the outer boom's box, …
    wide: float                         # … half its width
    tonne_m: float
    two: bool                           # the legs' beams have two stages
    up: float                           # the outer boom stands no steeper with a hook on it

    @property
    def shortest(self) -> float:
        return self.S.outer

    @property
    def longest(self) -> float:
        return self.S.outer + self.S.step * self.pushed

    @property
    def low_rel(self) -> float:
        return math.radians(N.FOLD)

    @property
    def high_rel(self) -> float:
        return math.radians(N.OPEN)

    def capacity(self, reach) -> np.ndarray:
        """Kilogrammes a crane of this class lifts at a reach (m): its tonne-metres over the reach, less for the weight of a long boom. An
        estimate from the class, never a load chart."""
        r = np.maximum(np.asarray(reach, float), 1.5)
        return 1000 * self.tonne_m * np.clip(1.0 - .022 * np.maximum(r - 4.0, 0), .55, 1.0) / r


def _ready(v, level="close"):
    """The crane's choices as the moving one is drawn: folded, its legs in, with a hook whatever it carries otherwise, no small jib."""
    from ..modular import Values
    got = {**v._got, "pose": "folded", "legs": "out", "jib": "none", "tool": "hook"}
    return Values(v._module, got, level, False)


def key_of(v) -> str:
    return _ready(v).key()


CLASS = {"xs": 6, "s": 10, "m": 18, "l": 32, "xl": 70}


def _class(v) -> float:
    """Tonne-metres: they stand in the size's name."""
    import re
    m = re.search(r"(\d+) tm", N.of(v).label)
    return float(m.group(1)) if m else CLASS.get(v.size, 6)


_CRANES: dict = {}


def crane_of(v) -> Crane:
    key = key_of(v)
    if key not in _CRANES:
        with kit.at_level("light"):
            c = _Cut(_ready(v, "light")).cut()
        S, p = c.S, c.p
        long = .74 * c.k + .20
        top = .11 * c.k + .008
        _CRANES[key] = Crane(S, p.n, min(p.n, S.pushed), v.crane_at == "behind_cab", v.frame_z, c.k, p.p1, c.off, c.last.pin[1], c.link, c.seat, c.deep,
                             c.eye, c.stow, (p.a, p.b), (-c.ahead, p.side), c.front, c.zc, c.y_in, S.spread / 2, p.side, long - top + .05, c.pad, c.bh / 2,
                             c.bw / 2 + .02, _class(v), S.spread / 2 - c.y_in > 1.5, math.radians(CLEAR[v.size][max(1, min(p.n, 8)) - 1]))
        off = c.last.pin[0] - S.outer
        if abs(off) > 1e-6:
            raise RuntimeError(f"the boom's end lies {off:.3f} m from where its numbers say")
    return _CRANES[key]


# ------------------------------------------------------------------------------------------------ where the bodies stand
def _T(x, y, z):
    M = np.tile(np.eye(4), (np.broadcast(x, y, z).size, 1, 1))
    M[:, 0, 3], M[:, 1, 3], M[:, 2, 3] = x, y, z
    return M


def _tilt(a):
    """Turned in the plane of the booms by ``a`` (``_shape.rot``)."""
    a = np.atleast_1d(np.asarray(a, float))
    M = np.tile(np.eye(4), (len(a), 1, 1))
    c, s = np.cos(a), np.sin(a)
    M[:, 0, 0], M[:, 0, 2], M[:, 2, 0], M[:, 2, 2] = c, -s, s, c
    return M


def _turn(a):
    a = np.atleast_1d(np.asarray(a, float))
    M = np.tile(np.eye(4), (len(a), 1, 1))
    c, s = np.cos(a), np.sin(a)
    M[:, 0, 0], M[:, 0, 1], M[:, 1, 0], M[:, 1, 1] = c, -s, s, c
    return M


def _lay(o, a, w=0.0):
    """Axes laid on the plane of the booms: 0 at ``o`` (u, z), x along ``a``."""
    M = _tilt(a)
    M[:, 0, 3], M[:, 1, 3], M[:, 2, 3] = o[0], w, o[1]
    return M


def _between(p, q):
    """Axes at ``p`` that look at ``q`` (both (u, z), arrays)."""
    return np.arctan2(q[1] - p[1], q[0] - p[0])


def _smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def lying(b) -> np.ndarray:
    """1 = the hook lies on its peg, 0 = it hangs: by the outer boom's angle, the same on the way out and back."""
    return 1.0 - _smooth((np.asarray(b, float) - FLOP[0]) / (FLOP[1] - FLOP[0]))


def _links(k, rel):
    """``_numbers.links`` for arrays: K (fixed), Q, J in the main boom's axes from the knuckle."""
    ang = N.F2 + rel
    q = np.stack([k * N.R2 * np.cos(ang), k * N.R2 * np.sin(ang)])
    o = np.array([k * N.K1[0], k * N.K1[1]])[:, None]
    d = q - o
    D = np.hypot(*d)
    x = (D * D + (k * N.L1) ** 2 - (k * N.L2) ** 2) / (2 * D)
    h = np.sqrt(np.maximum(0.0, (k * N.L1) ** 2 - x * x))
    return np.broadcast_to(o, q.shape), q, np.stack([o[0] + x * d[0] / D + h * d[1] / D, o[1] + x * d[1] / D - h * d[0] / D])


def tips(c: Crane, st: State) -> np.ndarray:
    """(n, 3) in ``C``: the pin at the outer boom's end."""
    p2 = N_along(c.p1, st.a, c.S.main)
    u, z = N_along(p2, st.b, c.shortest + st.ext, c.tz)
    cs, sn = np.cos(st.slew), np.sin(st.slew)
    return np.stack([u * cs + c.off * sn, u * sn - c.off * cs, z], 1)


def N_along(p, a, d, up=0.0):
    c, s = np.cos(a), np.sin(a)
    return p[0] + d * c - up * s, p[1] + d * s + up * c


def seats(c: Crane, st: State) -> np.ndarray:
    """(n, 3) in ``C``: where the load hangs in the hook, or the middle of the fork's upper side, while it hangs free."""
    return tips(c, st) + np.einsum("nij,j->ni", rotations(st.lean), [0.0, 0.0, -c.seat])


def rotations(v) -> np.ndarray:
    from ...swing import matrices
    return matrices(np.atleast_2d(np.asarray(v, float)))


def poses(c: Crane, st: State) -> dict:
    """{body: (n, 4, 4)} in ``C``."""
    S, k, n = c.S, c.k, len(st)
    eye = np.tile(np.eye(4), (n, 1, 1))
    out = {"base": eye}
    # the legs: the right one runs in the front tube
    reach = c.y_out - c.y_in
    for i, (side, tag, x) in enumerate(((-1, "r", c.front), (1, "l", 0.0))):
        far = st.legs * reach
        out[f"leg_{tag}1"] = _T(0.0, side * far * (.5 if c.two else 1.0), 0.0)
        if c.two:
            out[f"leg_{tag}2"] = _T(0.0, side * far, 0.0)
        hang = _T(x, side * (c.y_in + far) - c.y_mid, c.zc) @ _tilt((1.0 - st.down) * math.pi)
        out[f"leg_{tag}"] = hang
        out[f"foot_{tag}"] = hang @ _T(0.0, 0.0, -st.feet[:, i])
    P = _turn(st.slew)
    out["column"] = P
    A = P @ _lay(c.p1, st.a)
    out["main"] = A
    foot, _head = N.lifting(S, 0.0)
    head = N_along(c.p1, st.a, *_lift_head(S))
    ang = _between(foot, head)
    out["lift_barrel"] = P @ _lay(foot, ang)
    out["lift_rod"] = P @ _lay(head, ang)
    rel = st.b - st.a
    K, Q, J = _links(k, rel)
    at = lambda p: (S.main + p[0], p[1])                                # noqa: E731
    out["link"] = A @ _lay(at(K), _between(K, J))
    out["lever"] = A @ _lay(at(Q), _between(Q, J))
    ff = (S.main + N.FOOT[0] * k, N.FOOT[1] * k)
    ang = _between(ff, at(J))
    out["fold_barrel"] = A @ _lay(ff, ang)
    out["fold_rod"] = A @ _lay(at(J), ang)
    p2 = N_along(c.p1, st.a, S.main)
    B = P @ _lay(p2, st.b)
    out["outer"] = B
    each = st.ext / max(c.pushed, 1)
    for q in range(1, c.n + 1):
        out[f"ext{q}"] = B @ _T(each * min(q, c.pushed), 0.0, 0.0)
        if q <= c.pushed:
            out[f"ram{q}"] = B @ _T(each * (q - .5), 0.0, 0.0)          # the middle stage of a cylinder too long for one
    # what hangs: stowed along the boom, or plumb with its swing
    lie = lying(st.b)
    tip = _T(*tips(c, st).T)
    turn = rotations(st.lean * (1 - lie)[:, None])
    R = np.tile(np.eye(4), (n, 1, 1))
    R[:, :3, :3] = turn
    plumb = math.pi / 2 - st.b                                          # plumb, measured from the boom's own way back through its free side
    for name, stow in (("shackle", c.stow[0]), ("hook", c.stow[1])):
        way = stow * lie + plumb * (1 - lie)
        lean = st.b + way - math.pi / 2
        yaw = SPIN * lie + (st.yaw - st.slew) * (1 - lie) if name == "hook" else np.zeros(n)
        hang = R @ P_only(st.slew) @ _tilt(lean) @ _turn(yaw)
        if name == "shackle":
            out[name] = first = tip @ hang
        else:
            out[name] = first @ _T(0.0, 0.0, -c.link) @ _loose(first) @ hang
    return out


def P_only(slew):
    return _turn(slew)


def _loose(M):
    """Takes the turn of a frame off again: the second link hangs in the first one, turned its own way."""
    out = np.tile(np.eye(4), (len(M), 1, 1))
    out[:, :3, :3] = np.swapaxes(M[:, :3, :3], 1, 2)
    return out


def _lift_head(S):
    """The lifting cylinder's upper pin in the main boom's axes."""
    p1 = N.pins(S)
    x, z = N.lifting(S, 0.0)[1]
    return x - p1[0], z - p1[1]


def folded(c: Crane, n: int = 1) -> State:
    """On the road, as the truck shows it when nothing moves."""
    z = np.zeros(n)
    return State(np.full(n, -math.pi / 2), np.full(n, c.fold[0]), np.full(n, c.fold[1]), z.copy(), z.copy(), z.copy(), np.zeros((n, 2)), np.full(n, -math.pi / 2), np.zeros((n, 3)))


# ------------------------------------------------------------------------------------------------ the shapes
def bodies(v, level: str = "close", most: int = 60000) -> tuple:
    """({body: [pieces in the body's own axes]}, [hoses], {body: 4 x 4 in ``C`` when folded})."""
    c = crane_of(v)
    with kit.at_level(level):
        for lean in (0, 1, 2):
            w = _Cut(_ready(v, level), lean).cut()
            if level != "close" or kit.triangles([q for _b, q in w.got + w.free_hung]) <= most:
                break
        rest = {n: M[0] for n, M in poses(c, folded(c)).items()}
        slew = _turn(-math.pi / 2)[0]
        out: dict = {}
        for body, q in w.got:
            M = np.linalg.inv(rest[body]) @ (np.eye(4) if body.startswith(("leg", "foot")) else slew)
            out.setdefault(body, []).append(q.moved(M[:3, :3], M[:3, 3]))
        for body, q in w.free_hung:
            out.setdefault(body, []).append(q)
        _long_rods(w, c, out)
        runs = []
        for name, mat, r, on, pts in w.runs:
            P = np.array([(np.linalg.inv(rest[b]) @ slew @ [*p, 1.0])[:3] for b, p in zip(on, pts)])
            same = next((h for h in runs if h[0] == name and h[3] == on), None)
            if same is None:
                runs.append((name, mat, r, on, [P]))
            else:
                same[4].append(P)
    for ps in out.values():
        for q in ps:
            q.zone, q.lamp = 3, ""
    return out, [Hose(*h[:4], np.array(h[4])) for h in runs], rest


def _long_rods(w, c, out):
    """The rods as long as they have to be: drawn folded, they end inside their barrels. Where one barrel is too short for that (the longest booms),
    the cylinder gets a middle stage, a body of its own that comes out half the way."""
    v = w.v
    n = v.pick(16, 6, 4)
    for q in range(1, c.pushed + 1):
        ps = out.get(f"ext{q}", [])
        barrel = next((p.V for p in out.get(_Cut._ext(q - 1), []) if p.name == "EXTENSION CYLINDER"), None)
        for i, r in enumerate(ps):
            if r.name == "CYLINDER ROD" and barrel is not None:
                V, step = r.V, c.S.step
                y, z, rad = (V[:, 1].min() + V[:, 1].max()) / 2, (V[:, 2].min() + V[:, 2].max()) / 2, (V[:, 1].max() - V[:, 1].min()) / 2
                b, lo, hi = float(V[:, 0].max()), float(barrel[:, 0].min()), float(barrel[:, 0].max())
                back = hi - step - .05
                if back < lo:
                    out[f"ram{q}"] = [tube("CYLINDER STAGE", r.mat, [(hi - step / 2 - .05, y, z), (hi + .015, y, z)], rad * 1.28, n)]
                    back = hi - step / 2 - .07
                ps[i] = tube(r.name, r.mat, [(back, y, z), (b, y, z)], rad, n)
    for name, r, (shut, far) in (("lift", .085 * c.k, _strokes(c)[0]), ("fold", .068 * c.k, _strokes(c)[1])):
        barrel = [q for q in out.get(f"{name}_barrel", []) if q.name != "CYLINDER EYE"]
        if not barrel:
            continue
        X = np.concatenate([q.V[:, 0] for q in barrel])
        lo, hi = float(X.min()), float(X.max())
        more = min(max(0.0, (far - hi + .06) - (shut - lo)), max(0.0, shut - hi - 1.25 * r))
        if more > 0:                                                    # a longer barrel, its fittings stay at its ends
            for q in barrel:
                q.V[:, 0] += np.where(q.V[:, 0] > (lo + hi) / 2, more, 0.0)
        back = far - hi - more + .06
        for i, q in enumerate(out.get(f"{name}_rod", [])):
            if q.name == "CYLINDER ROD":
                m = v.pick(32, 10, 6)
                out[f"{name}_rod"][i] = revolve(q.name, q.mat, [(0, -back), (r * .60, -back), (r * .60, -r * .6), (0, -r * .6)], m, "x", 30)


@functools.lru_cache(maxsize=64)
def _strokes(c) -> tuple:
    """((shut, out) of the lifting cylinder, the same of the folding one): pin to pin over all a crane may do."""
    S = c.S
    d = [math.dist(*N.lifting(S, x)) for x in np.linspace(c.fold[0], N.steepest(S), 60)]
    J = _links(c.k, np.linspace(min(c.low_rel, c.fold[1] - c.fold[0]), c.high_rel, 60))[2]
    e = np.hypot(J[0] - N.FOOT[0] * c.k, J[1] - N.FOOT[1] * c.k)
    return (min(d), max(d)), (float(e.min()), float(e.max()))
