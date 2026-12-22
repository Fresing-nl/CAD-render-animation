"""Study 0808: closed loops in 3D on top of the app's own joints. Plain Python + NumPy, no Blender.

The user makes ordinary joints (turn, slide, stacked on each other). A **tie** says what holds two parts together that the
joint tree does not know about: a rod with ball ends, a ball, a point that stays on a line or in a plane. The joints marked
"worked out" get the values that keep every tie closed; all the others stay the user's (sliders, poses, steps, motors).

    lp = Loops(joints, ties)          joints in the CAD pose (all 0): Joint(name, kind, on, o, d, free=True = worked out)
    lp.solve({"Height": 0.03, …})     -> {name: value} of every joint; raises Unreachable and keeps the last good position

How: the ties are split into the smallest groups that can be solved one after another (``blocks``; a pitch link and its
blade are a group of 1). Each group: a tangent step (the Jacobian), then Newton. **It never jumps to the other assembly:**
a step is taken only when Newton's correction is small next to the step itself and the sign of the Jacobian's determinant
has not changed; else the step is halved. A step that keeps failing is a dead point or the end of the reach: refused."""
import math
from dataclasses import dataclass

import numpy as np


class Unreachable(Exception):
    pass


class SetupError(ValueError):
    pass


@dataclass
class Joint:
    name: str
    kind: str                 # "turn" | "slide"
    on: str                   # the joint it rides on ("" = the base)
    o: tuple
    d: tuple
    free: bool = False        # worked out by the ties
    lo: float = -math.inf
    hi: float = math.inf


@dataclass
class Rod:                    # two points a fixed length apart (a rod with ball ends)
    name: str
    a: str
    pa: tuple
    b: str
    pb: tuple
    n = 1


@dataclass
class Ball:                   # two parts share a point
    name: str
    a: str
    b: str
    p: tuple
    n = 3


@dataclass
class OnPlane:                # point p of a stays in the plane (p, normal) of b: a pin in a slot
    name: str
    a: str
    b: str
    p: tuple
    normal: tuple
    n = 1


@dataclass
class OnLine:                 # point p of a stays on the line (p, d) of b: a ball in a tube, a pin in a track
    name: str
    a: str
    b: str
    p: tuple
    d: tuple
    n = 2


def _turn(d, v):
    x, y, z = d
    c, s = math.cos(v), math.sin(v)
    k = 1.0 - c
    return np.array([[c + x * x * k, x * y * k - z * s, x * z * k + y * s],
                     [y * x * k + z * s, c + y * y * k, y * z * k - x * s],
                     [z * x * k - y * s, z * y * k + x * s, c + z * z * k]])


def _cross(a, b):             # (np.cross costs 20 µs on three numbers)
    return np.array((a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]))


def _side(d):
    h = np.array([0, 0, 1.0]) if abs(d[2]) < 0.9 else np.array([1.0, 0, 0])
    u = _cross(h, d)
    u /= np.linalg.norm(u)
    return u, _cross(d, u)


class Loops:
    TOL = 1e-11               # m x size: Newton stops here
    DEAD = 0.02               # stop about 1 degree before a dead point: behind it lies the other assembly

    def __init__(self, joints, ties, max_turn=math.radians(4.0)):
        self.J = {j.name: j for j in joints}
        self.order = [j.name for j in joints]
        self.ties = list(ties)
        for j in joints:
            j.o, j.d = np.asarray(j.o, float), np.asarray(j.d, float) / np.linalg.norm(j.d)
        self.chain = {"": ()}
        for j in joints:                                       # a joint after the one it rides on
            if j.on not in self.chain:
                raise SetupError(f"'{j.name}' rides on '{j.on}', which is not there")
            self.chain[j.name] = self.chain[j.on] + (j.name,)
        pts = [np.asarray(p, float) for t in ties for p in ((t.pa, t.pb) if isinstance(t, Rod) else (t.p,))]
        self.size = max(1e-3, float(max(np.linalg.norm(p - q) for p in pts for q in pts))) if pts else 1.0
        for t in ties:
            if isinstance(t, Rod):
                t.pa, t.pb = np.asarray(t.pa, float), np.asarray(t.pb, float)
                t.L = float(np.linalg.norm(t.pa - t.pb))
            else:
                t.p = np.asarray(t.p, float)
                if isinstance(t, OnPlane):
                    t.normal = np.asarray(t.normal, float) / np.linalg.norm(t.normal)
                if isinstance(t, OnLine):
                    t.d = np.asarray(t.d, float) / np.linalg.norm(t.d)
                    t.u, t.v = _side(t.d)
        self.max_turn = max_turn
        self.v = {n: 0.0 for n in self.order}
        self.steps = self.newtons = 0
        self.blocks = self._blocks()
        self.sign = {}
        P = self._places(self.v, set(self.order))
        for k, (free, ties_) in enumerate(self.blocks):
            _r, A, arm = self._system(free, ties_, P)
            self.sign[k] = self._det(A, arm)
            if abs(self.sign[k]) < self.DEAD:
                raise SetupError(f"{self._words(ties_)} stands at a dead point as drawn: it could go either way")

    # -- which ties fix which joints --------------------------------------------------------------------------------
    def _free_of(self, t):
        a, b = self.chain[t.a], self.chain[t.b]
        return [n for n in a + b if self.J[n].free and not (n in a and n in b)]

    def _blocks(self):
        """Equations matched to worked-out joints, then the strongly connected groups in the order they can be solved."""
        rows = [(i, k) for i, t in enumerate(self.ties) for k in range(t.n)]
        deps = [self._free_of(self.ties[i]) for i, _k in rows]
        owner = {}

        def give(r, seen):
            for n in deps[r]:
                if n in seen:
                    continue
                seen.add(n)
                if n not in owner or give(owner[n], seen):
                    owner[n] = r
                    return True
            return False
        spare = [rows[r][0] for r in range(len(rows)) if not give(r, set())]
        loose = [n for n in self.order if self.J[n].free and n not in owner]
        if loose:
            raise SetupError("Nothing says where " + ", ".join(f"'{n}'" for n in loose) + " must be: one more rod, ball or "
                             "slot is missing, or make it a joint you move yourself")
        if spare:
            names = sorted({self.ties[i].name for i in spare})
            raise SetupError("Too much holds it: " + ", ".join(f"'{n}'" for n in names) + " would lock it. Let one more joint "
                             "be worked out, or take one away")
        tie_of = {n: rows[r][0] for n, r in owner.items()}
        group = {}                                            # joints fixed by one tie belong together
        for n, i in tie_of.items():
            group.setdefault(i, set()).add(n)
        need = {i: {tie_of[n] for n in self._free_of(self.ties[i])} | {i} for i in group}
        reach = {i: set(s) for i, s in need.items()}
        for _ in reach:                                       # (a handful of ties: plain closure)
            for i in reach:
                reach[i] = set().union(*(reach[j] for j in reach[i]))
        out, done = [], set()
        for i in sorted(reach, key=lambda i: len(reach[i])):
            if i in done:
                continue
            comp = [j for j in reach if j in reach[i] and i in reach[j]]
            done |= set(comp)
            out.append(([n for n in self.order if tie_of.get(n) in comp], [self.ties[j] for j in sorted(comp)]))
        return out

    # -- places and equations ----------------------------------------------------------------------------------------
    def _places(self, v, names):
        """{joint: (R, t)}: where what hangs on it is now, x -> R x + t (CAD coordinates)."""
        P = {"": (np.eye(3), np.zeros(3))}
        for n in self.order:
            if n in names:
                self._place(P, n, v[n])
        return P

    def _place(self, P, n, val):
        j = self.J[n]
        R, t = P[j.on]
        if j.kind == "slide":
            P[n] = (R, t + R @ (j.d * val))
        else:
            q = _turn(j.d, val)
            P[n] = (R @ q, t + R @ (j.o - q @ j.o))

    @staticmethod
    def _at(P, n, p):
        R, t = P[n]
        return R @ p + t

    def _move(self, P, n, chain, x):
        """How the point x (now), carried by ``chain``, moves per unit of joint n."""
        if n not in chain:
            return None
        j = self.J[n]
        R, t = P[j.on]
        d = R @ j.d
        return d if j.kind == "slide" else _cross(d, x - (R @ j.o + t))

    def _rows(self, t, free, P):
        ca, cb = self.chain[t.a], self.chain[t.b]
        if isinstance(t, Rod):
            xa, xb = self._at(P, t.a, t.pa), self._at(P, t.b, t.pb)
            e = xa - xb
            L = math.sqrt(e @ e)
            E = (e / L)[None]
            r = np.array([L - t.L])
        else:
            xa, xb = self._at(P, t.a, t.p), self._at(P, t.b, t.p)
            Rb = P[t.b][0]
            E = {Ball: lambda: np.eye(3), OnPlane: lambda: (Rb @ t.normal)[None],
                 OnLine: lambda: np.array([Rb @ t.u, Rb @ t.v])}[type(t)]()
            r = E @ (xa - xb)
        A = np.zeros((len(r), len(free)))
        arm = np.zeros(len(free))                              # how far the point travels per unit: the lever
        both = isinstance(t, (Rod, Ball))
        for k, n in enumerate(free):
            ma, mb = self._move(P, n, ca, xa), self._move(P, n, cb, xb if both else xa)   # (a plane carried along)
            if ma is not None and mb is not None:
                continue                                       # both sides ride on it
            if ma is not None:
                A[:, k], arm[k] = E @ ma, ma @ ma
            elif mb is not None:
                A[:, k], arm[k] = -(E @ mb), mb @ mb
        return r, A, arm

    def _system(self, free, ties, P):
        got = [self._rows(t, free, P) for t in ties]
        return np.concatenate([g[0] for g in got]), np.vstack([g[1] for g in got]), np.sqrt(sum(g[2] for g in got))

    def _det(self, A, arm):
        """The sine of the angle at which the tie holds (1 = square on, 0 = a dead point), with its side as the sign."""
        if np.any(arm < 1e-9 * self.size):
            return 0.0
        return float(A[0, 0] / arm[0]) if len(arm) == 1 else float(np.linalg.det(A / arm))

    # -- moving --------------------------------------------------------------------------------------------------------
    def solve(self, want: dict) -> dict:
        """Walk every named joint to its value; the worked-out ones follow."""
        for n in want:
            if self.J[n].free:
                raise SetupError(f"'{n}' is worked out by the rods: move another joint")
        start = dict(self.v)
        goal = {n: float(want.get(n, start[n])) for n in self.order if not self.J[n].free}
        big = max((abs(goal[n] - start[n]) / (self.max_turn if self.J[n].kind == "turn" else 0.02 * self.size)
                   for n in goal), default=0.0)
        at, h = 0.0, 1.0 / max(1.0, big)
        speed = None
        while at < 1.0:
            h = min(h, 1.0 - at)
            v = dict(self.v)
            for n, g in goal.items():
                v[n] = g if at + h >= 1.0 - 1e-12 else start[n] + (g - start[n]) * (at + h)
            got = self._one(v)
            if isinstance(got, str):
                h /= 2.0
                speed = got
                if h < 1e-5:
                    raise Unreachable(f"{speed} stops it at {100 * at:.0f} % of the way")
                continue
            self.v = got
            at += h
            h *= 2.0
            h = min(h, 1.0 / max(1.0, big))
            self.steps += 1
        return self.v

    def _one(self, v):
        """The worked-out joints for the driven values in v, from the last position. Or the name of the tie in the way."""
        P0 = self._places(self.v, set(self.order))
        P = {"": P0[""]}
        old = self.v
        new = dict(v)

        def fill(upto):                                       # places of everything that hangs on settled joints
            for n in self.order:
                if n not in P and n in upto and self.J[n].on in P:
                    self._place(P, n, new[n])
        settled = {n for n in self.order if not self.J[n].free}
        fill(settled)
        signs = {}
        for k, (free, ties) in enumerate(self.blocks):
            for n in free:
                new[n] = old[n]
            names = settled | set(free)
            fill(names)
            r, A, arm = self._system(free, ties, P)
            guess = None
            for it in range(12):
                try:
                    dx = np.linalg.solve(A, -r)
                except np.linalg.LinAlgError:
                    return self._words(ties)
                w = self._weight(free, dx)
                if it == 0:
                    guess = w
                    if w > 0.6:
                        return self._words(ties)
                elif it == 1 and w > 0.35 * guess + 1e-9:
                    return self._words(ties)
                for n, x in zip(free, dx):
                    new[n] += float(x)
                for n in self.order:                          # only what hangs on the group's joints
                    if n in names and any(m in self.chain[n] for m in free):
                        self._place(P, n, new[n])
                self.newtons += 1
                r, A, arm = self._system(free, ties, P)
                if np.abs(r).max() < self.TOL * self.size:
                    break
            else:
                return self._words(ties)
            d = self._det(A, arm)
            if d * self.sign[k] <= 0.0 or abs(d) < self.DEAD:
                return self._words(ties)
            for n in free:
                if not self.J[n].lo - 1e-9 <= new[n] <= self.J[n].hi + 1e-9:
                    return f"'{n}' at its limit"
            signs[k] = d
            settled |= set(free)
            fill(settled)
        return new

    def _weight(self, free, dx):
        return max(abs(x) if self.J[n].kind == "turn" else abs(x) / self.size for n, x in zip(free, dx))

    @staticmethod
    def _words(ties):
        return " + ".join(f"'{t.name}'" for t in ties[:3])

    # -- checks ----------------------------------------------------------------------------------------------------------
    def places(self):
        return self._places(self.v, set(self.order))

    def errors(self, v=None):
        """{tie: how far it is open now, m}."""
        P = self._places(v or self.v, set(self.order))
        return {t.name: float(np.abs(self._rows(t, [], P)[0]).max()) for t in self.ties}

    def margin(self):
        """How far the nearest dead point is: 1 = as good as it can be, 0 = there."""
        P = self.places()
        return min((abs(self._det(*self._system(f, t, P)[1:])) for f, t in self.blocks), default=1.0)


def leg_lengths(A, B, R, t, centre=(0, 0, 0)):
    """A platform on n cylinders: the lengths for a platform turned by R about ``centre`` and moved by t. Closed form."""
    c = np.asarray(centre, float)
    return np.linalg.norm((np.asarray(B) - c) @ np.asarray(R).T + c + t - np.asarray(A), axis=1)


def swash(geo) -> Loops:
    """The swashplate of make_models.py (mm in geo -> m)."""
    m = lambda p: tuple(1e-3 * float(c) for c in p)                              # noqa: E731
    c, z, x, y = m(geo["centre"]), (0, 0, 1), (1, 0, 0), (0, 1, 0)
    J = [Joint("Height", "slide", "", c, z), Joint("Tilt X", "turn", "Height", c, x), Joint("Tilt Y", "turn", "Tilt X", c, y),
         Joint("Ring twist", "turn", "Tilt Y", c, z, free=True), Joint("Ring turn", "turn", "Ring twist", c, z, free=True),
         Joint("Rotor", "turn", "", c, z),
         Joint("Scissor upper", "turn", "Rotor", m(geo["sc_hub"]), geo["sc_axis"], free=True),
         Joint("Scissor lower", "turn", "Scissor upper", m(geo["sc_elbow"]), geo["sc_axis"], free=True)]
    hub = (0, 0, 1e-3 * geo["hub_z"])
    J += [Joint(f"Blade {k + 1}", "turn", "Rotor", hub, f, free=True) for k, f in enumerate(geo["feather"])]
    T = [OnPlane("Slot pin", "Ring twist", "", m(geo["pin"]), y), Ball("Scissor", "Scissor lower", "Ring turn", m(geo["sc_ring"]))]
    T += [Rod(f"Pitch link {k + 1}", "Ring turn", m(a), f"Blade {k + 1}", m(b))
          for k, (a, b) in enumerate(zip(geo["link_a"], geo["link_b"]))]
    return Loops(J, T)
