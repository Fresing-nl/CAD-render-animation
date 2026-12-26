"""What a thing is in the water (task 0840b, no Blender): from its parts' triangles and its material – or a typed weight –
to the box, weight, centre of gravity and inertia ``core/floaters.py`` takes; the known props; and the keys a floating
thing's motion is written with (``thin``). Metres, kilograms.

``of_parts(name, parts, …)`` → ``Body``: ``spec()`` is a row for ``floaters.Bodies``; ``turn`` (3, 3) turns the box's axes into
the axes the triangles were given in, ``mid`` / ``cog`` are points in those axes."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

RHO = 1025.0
GRID = 48                         # cells along the longest side when a hollow thing is filled (Watertight)
MIN_SIDE, MAX_SIDE = 0.05, 400.0
EPS_M, EPS_DEG = 0.001, 0.1       # how far the keys may be off: 1 mm, 0.1 degrees


@dataclass
class Part:
    """One part: points (n, 3), triangles (m, 3), density kg/m³."""
    points: np.ndarray
    triangles: np.ndarray
    density: float


@dataclass
class Body:
    name: str
    size: np.ndarray
    turn: np.ndarray              # box axes -> the axes the parts were given in
    mid: np.ndarray               # the box's middle, in the parts' axes
    cog: np.ndarray               # the centre of gravity, in the parts' axes
    mass: float
    volume: float                 # m³ that keep the water out
    inertia: np.ndarray           # about the centre of gravity, the box's axes
    open_parts: int = 0           # parts that are no closed solid (taken as their box)
    lo: np.ndarray = field(default_factory=lambda: np.zeros(3))     # the box round it, in the parts' axes
    hi: np.ndarray = field(default_factory=lambda: np.zeros(3))

    def spec(self) -> dict:
        return {"name": self.name, "size": tuple(self.size), "mass": self.mass, "volume": self.volume,
                "cg": tuple(self.turn.T @ (self.cog - self.mid)), "inertia": tuple(self.inertia)}

    def weighing(self, mass: float) -> "Body":
        """The same thing with a typed weight: heavier or lighter all over."""
        return Body(self.name, self.size, self.turn, self.mid, self.cog, float(mass), self.volume,
                    self.inertia * (mass / self.mass), self.open_parts, self.lo, self.hi)


# ---- volumes ---------------------------------------------------------------------------------------------------------

def shells(points, triangles) -> np.ndarray:
    """The number of the connected piece each triangle belongs to (points at one place count as one)."""
    P, T = np.asarray(points, float).reshape(-1, 3), np.asarray(triangles, np.int64).reshape(-1, 3)
    if not len(T):
        return np.zeros(0, np.int64)
    step = max(float(np.ptp(P, axis=0).max()), 1e-9) * 1e-5
    _, at = np.unique(np.round((P - P.min(axis=0)) / step).astype(np.int64), axis=0, return_inverse=True)
    T = at.reshape(-1)[T]
    label = np.arange(int(T.max()) + 1)
    while True:
        low = label[T].min(axis=1)
        new = label.copy()
        np.minimum.at(new, T.ravel(), np.repeat(low, 3))
        new = new[new]
        if np.array_equal(new, label):
            break
        label = new
    return np.unique(label[T[:, 0]], return_inverse=True)[1].reshape(-1)


def _sums(P, T, which=None, count: int = 1):
    """Per piece: the volume, ∫x and ∫x xᵀ of the tetrahedra from the origin."""
    a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
    v = np.einsum("ij,ij->i", a, np.cross(b, c)) / 6.0
    s = a + b + c
    second = np.einsum("i,ij,ik->ijk", v / 20.0, s, s)
    for q in (a, b, c):
        second += np.einsum("i,ij,ik->ijk", v / 20.0, q, q)
    first = v[:, None] * s / 4.0
    if which is None:
        return v.sum()[None], first.sum(0)[None], second.sum(0)[None]
    V, F, S = np.zeros(count), np.zeros((count, 3)), np.zeros((count, 3, 3))
    np.add.at(V, which, v)
    np.add.at(F, which, first)
    np.add.at(S, which, second)
    return V, F, S


def _box_sums(lo, hi):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    size, mid = np.maximum(hi - lo, 1e-4), (lo + hi) / 2.0
    v = float(size.prod())
    return v, v * mid, v * (np.outer(mid, mid) + np.diag(size * size / 12.0))


def _closed(P, T) -> bool:
    from . import lifting_load
    return lifting_load.solid(P, T).closed


def filled(parts, lo, hi) -> tuple:
    """(volume, ∫x, ∫x xᵀ) of what the parts close in, as if every gap smaller than a cell were shut: the water that
    cannot get in from outside. Cells of 1/48 of the longest side; a cell the skin runs through counts for half."""
    size = np.maximum(hi - lo, 1e-6)
    h = float(size.max()) / GRID
    n = np.maximum(np.ceil(size / h - 1e-9).astype(int), 1) + 2                     # one empty cell all round
    org = (lo + hi) / 2.0 - n * h / 2.0
    skin = np.zeros(tuple(n), bool)
    for p in parts:
        a, b, c = (p.points[p.triangles[:, k]] for k in range(3))
        long = np.maximum(np.linalg.norm(b - a, axis=1), np.maximum(np.linalg.norm(c - a, axis=1),
                                                                   np.linalg.norm(c - b, axis=1)))
        cut = np.ceil(long / (0.45 * h)).astype(int).clip(1, 400)
        for m in np.unique(cut):
            pick = np.flatnonzero(cut == m)
            i, j = np.meshgrid(np.arange(m + 1), np.arange(m + 1), indexing="ij")
            keep = i + j <= m
            u, w = i[keep] / m, j[keep] / m
            for at in range(0, len(pick), max(1, 2_000_000 // len(u))):
                k = pick[at:at + max(1, 2_000_000 // len(u))]
                q = (a[k, None] * (1 - u - w)[None, :, None] + b[k, None] * u[None, :, None]
                     + c[k, None] * w[None, :, None]).reshape(-1, 3)
                g = np.clip(((q - org) / h).astype(int), 0, n - 1)
                skin[g[:, 0], g[:, 1], g[:, 2]] = True
    out = np.zeros_like(skin)
    out[0], out[-1], out[:, 0], out[:, -1], out[:, :, 0], out[:, :, -1] = (True,) * 6
    out &= ~skin
    while True:
        new = out.copy()
        for ax in range(3):
            a, b = [slice(None)] * 3, [slice(None)] * 3
            a[ax], b[ax] = slice(1, None), slice(None, -1)
            new[tuple(a)] |= out[tuple(b)]
            new[tuple(b)] |= out[tuple(a)]
        new &= ~skin
        if np.array_equal(new, out):
            break
        out = new
    inside = ~out
    share = np.where(skin, 0.5, 1.0)[inside] * h ** 3
    x = org + (np.argwhere(inside) + 0.5) * h
    return float(share.sum()), share @ x, np.einsum("i,ij,ik->jk", share, x, x)


# ---- the body --------------------------------------------------------------------------------------------------------

def of_parts(name: str, parts, weight: float | None = None, watertight: bool = False) -> Body:
    """The thing made of ``parts``. Its weight is volume × density, or ``weight``. The water it pushes away: the volume
    of its solids as drawn (a cavity closed all round counts too), with ``watertight`` everything its skin closes in.
    ``ValueError`` in plain words when there is nothing to float."""
    parts = [p for p in parts if len(p.triangles)]
    if not parts:
        raise ValueError(f"{name}: it has no shape that could float")
    lo = np.min([p.points[p.triangles].reshape(-1, 3).min(axis=0) for p in parts], axis=0)
    hi = np.max([p.points[p.triangles].reshape(-1, 3).max(axis=0) for p in parts], axis=0)
    if float((hi - lo).max()) > MAX_SIDE:
        raise ValueError(f"{name}: it is longer than {MAX_SIDE:.0f} m")
    org = (lo + hi) / 2.0
    M, Mx, Mxx, V, Vx, Vxx = 0.0, np.zeros(3), np.zeros((3, 3)), 0.0, np.zeros(3), np.zeros((3, 3))
    open_parts = 0
    for p in parts:
        P, T = p.points - org, p.triangles
        if _closed(P, T):
            which = shells(P, T)
            v, x, xx = _sums(P, T, which, int(which.max()) + 1)
            side = 1.0 if v[np.abs(v).argmax()] > 0 else -1.0
            v, x, xx = v * side, x * side, xx * side
            solid = v.sum(), x.sum(0), xx.sum(0)
            skin = v > 0.0                                  # (a cavity's own skin counts the other way round)
            wet = v[skin].sum(), x[skin].sum(0), xx[skin].sum(0)
        else:
            open_parts += 1
            used = P[T].reshape(-1, 3)
            solid = wet = _box_sums(used.min(axis=0), used.max(axis=0))
        M, Mx, Mxx = M + p.density * solid[0], Mx + p.density * solid[1], Mxx + p.density * solid[2]
        V, Vx, Vxx = V + wet[0], Vx + wet[1], Vxx + wet[2]
    if watertight:
        got = filled([Part(p.points - org, p.triangles, p.density) for p in parts], lo - org, hi - org)
        if got[0] > V:
            V, Vx, Vxx = got
    if M <= 0.0 or V <= 0.0:
        raise ValueError(f"{name}: it has no volume")
    cog, mid = Mx / M, Vx / V
    var, turn = _axes(Vxx / V - np.outer(mid, mid))
    size = np.sqrt(np.maximum(12.0 * var, 0.0))
    if M > RHO * V and weight is None or weight is not None and weight > RHO * V:
        # it sinks: it lies on the ground on its real outline
        turn, size, mid = np.eye(3), hi - lo, np.zeros(3)
    size = np.maximum(size, MIN_SIDE)
    if size.prod() < V:
        size = size * (V / size.prod()) ** (1.0 / 3.0)
    size = np.maximum(size, MIN_SIDE)
    own = turn.T @ (Mxx / M - np.outer(cog, cog)) @ turn
    d = np.maximum(np.diag(own), (0.02 * size.max()) ** 2)
    inertia = M * (d.sum() - d)
    at = np.clip(turn.T @ (cog - mid), -0.49 * size, 0.49 * size)
    b = Body(name, size, turn, mid + org, mid + turn @ at + org, float(M), float(min(V, size.prod())), inertia, open_parts,
             lo, hi)
    return b if weight is None else b.weighing(weight)


def _axes(cov) -> tuple:
    """(the variances, the axes as columns): the given axes when the thing lies along them, else its own."""
    d = np.diag(cov)
    off = np.abs(cov - np.diag(d)).max()
    if off <= 0.03 * max(d.max(), 1e-12):
        return d.copy(), np.eye(3)
    w, U = np.linalg.eigh(cov)
    # the order and the signs nearest to the given axes
    order, left = [0, 0, 0], [0, 1, 2]
    for ax in range(3):
        k = max(left, key=lambda i: abs(U[ax, i]))
        order[ax] = k
        left.remove(k)
    U, w = U[:, order], w[order]
    U = U * np.where(np.diag(U) < 0.0, -1.0, 1.0)
    if np.linalg.det(U) < 0.0:
        U[:, 2] = -U[:, 2]
    return w, U


# ---- the props for scale: what the real ones weigh ----------------------------------------------------------------------

@dataclass(frozen=True)
class Known:
    mass: float                                   # kg
    volume: float = 1.0                           # share of its box that keeps the water out
    cg: float = 0.0                               # the centre of gravity over (+) or under the box's middle, share of the height
    says: str = ""


PROPS = {
    "CONTAINER": Known(12300.0, 1.0, -0.249, "a 20 ft container, half loaded, its doors tight"),
    "PALLET": Known(120.0, 0.8, -0.10, "a euro pallet with its boxes"),
    "IBC": Known(1000.0, 0.88, -0.05, "a tank that is nearly full of water, with some air on top"),
    "BARRIER": Known(35.0, 0.02, -0.2, "steel, about 35 kg"),
    "GAS_RACK": Known(420.0, 0.28, -0.1, "four full steel bottles in their rack"),
    "TOOL_TROLLEY": Known(90.0, 0.08, 0.0, "steel, full of tools; the water runs in"),
    "BUS_STOP": Known(17000.0, 0.10, -0.45, "mostly its pavement: it sinks"),
    "CHARGING_MAST": Known(3200.0, 0.03, -0.25, "steel on a concrete foot: it sinks"),
}


def of_prop(name: str, kind: str, lo, hi, weight: float | None = None) -> Body:
    """A prop for scale (box ``lo`` … ``hi``)."""
    k = PROPS.get(kind)
    if k is None:
        raise ValueError(f"{name}: this prop cannot float")
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    size = np.maximum(hi - lo, MIN_SIDE)
    mid = (lo + hi) / 2.0
    mass = k.mass if weight is None else float(weight)
    sq = size * size
    cog = mid + np.array([0.0, 0.0, k.cg * size[2]])
    return Body(name, size, np.eye(3), mid, cog, mass, float(size.prod() * k.volume), mass / 12.0 * (sq.sum() - sq), 0, lo, hi)


# ---- the keys --------------------------------------------------------------------------------------------------------

def quaternions(R) -> np.ndarray:
    """(n, 4) w x y z of (n, 3, 3), each the near one of the two to the one before it."""
    R = np.asarray(R, float).reshape(-1, 3, 3)
    m00, m11, m22 = R[:, 0, 0], R[:, 1, 1], R[:, 2, 2]
    q = np.stack([1 + m00 + m11 + m22, 1 + m00 - m11 - m22, 1 - m00 + m11 - m22, 1 - m00 - m11 + m22], -1)
    k = q.argmax(-1)
    a, b, c = R[:, 2, 1] - R[:, 1, 2], R[:, 0, 2] - R[:, 2, 0], R[:, 1, 0] - R[:, 0, 1]
    d, e, f = R[:, 1, 0] + R[:, 0, 1], R[:, 0, 2] + R[:, 2, 0], R[:, 2, 1] + R[:, 1, 2]
    rows = np.stack([np.stack([q[:, 0], a, b, c], -1), np.stack([a, q[:, 1], d, e], -1),
                     np.stack([b, d, q[:, 2], f], -1), np.stack([c, e, f, q[:, 3]], -1)], 1)
    out = rows[np.arange(len(R)), k]
    out /= np.linalg.norm(out, axis=1)[:, None]
    turn = np.sign(np.einsum("ij,ij->i", out[1:], out[:-1]))
    out[1:] *= np.cumprod(np.where(turn < 0, -1.0, 1.0))[:, None]
    return out


def slopes(v) -> np.ndarray:
    """(n, k) how fast each value changes per frame."""
    v = np.asarray(v, float)
    if len(v) < 3:
        return np.gradient(v, axis=0) if len(v) > 1 else np.zeros_like(v)
    return np.gradient(v, axis=0, edge_order=2)


def hermite(v, m, a: int, b: int) -> np.ndarray:
    """The curve from frame ``a`` to ``b`` at every frame in between, both ends included."""
    n = b - a
    s = (np.arange(n + 1) / n)[:, None]
    s2, s3 = s * s, s * s * s
    return ((2 * s3 - 3 * s2 + 1) * v[a] + (s3 - 2 * s2 + s) * n * m[a] + (3 * s2 - 2 * s3) * v[b] + (s3 - s2) * n * m[b])


def thin(pos, quat, jumps=(), eps_m: float = EPS_M, eps_deg: float = EPS_DEG) -> np.ndarray:
    """The frames that get a key: between them a smooth curve (``slopes``) is at most ``eps_m`` and ``eps_deg`` off at
    every frame. ``jumps``: frames that must have one (let go, a hit)."""
    pos, quat = np.asarray(pos, float), np.asarray(quat, float)
    n = len(pos)
    if n < 2:
        return np.arange(n)
    v = np.concatenate([pos, quat], axis=1)
    m = slopes(v)
    keys = {0, n - 1, *(int(j) for j in jumps if 0 < j < n - 1)}
    todo = list(zip(sorted(keys), sorted(keys)[1:]))
    eps_q = 2.0 * np.sin(np.radians(eps_deg) / 4.0)              # (|q - q'| of a turn of eps_deg)
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        h = hermite(v, m, a, b) - v[a:b + 1]
        off = np.maximum(np.linalg.norm(h[:, :3], axis=1) / eps_m, np.linalg.norm(h[:, 3:], axis=1) / eps_q)
        k = int(off.argmax())
        if off[k] <= 1.0:
            continue
        k = a + min(max(k, 1), b - a - 1)
        keys.add(k)
        todo += [(a, k), (k, b)]
    return np.array(sorted(keys))


def words(sinks: bool, draught: float, freeboard: float, tilt: float, length=None) -> str:
    """How it lies, for the panel."""
    f = length or (lambda v: f"{v:.2f} m")
    if sinks:
        return "Sinks: it weighs more than the water it pushes away"
    text = f"Lies {f(draught)} deep, {f(max(freeboard, 0.0))} above the water"
    if tilt > np.radians(20.0):
        text += "; it turns over" if tilt > np.radians(60.0) else "; it lies tilted"
    return text
