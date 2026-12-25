"""Task 0761: is a part round all the way about each of its axes – worked out once per mesh, in steps, and kept.

The answer only depends on the mesh's shape and its round face axes (``fr_axes``), so it is kept per mesh in memory
(never in the project): every copy of a part, every caller and every mouse move after the first look share it. It
is worked out in the part's own coordinates; a caller in the world (or the CAD pose) takes it as it is when its
matrix only turns, moves and scales evenly (``similar``) – the shape seen from the axis is the same then.

``of(me)`` works it out to the end (the buttons, a route's finish, a build); ``of(me, budget)`` works for at most
about ``budget`` seconds and gives ``WAIT`` when it is not done yet (a mouse move: the hover says nothing new, and
the pick goes on in steps on its timer). A mesh changed under it (other points, other axes) is looked at again."""

from __future__ import annotations

import numpy as np

from ..core import paths as P

WAIT = type("Wait", (), {"__repr__": lambda self: "WAIT", "__bool__": lambda self: False})()   # not worked out yet

_STORE: dict = {}                       # mesh session id -> Entry
SAMPLES = 12                            # points of a mesh read for its fingerprint (with the counts and the axes)


class Entry:
    """One mesh: its axes (the rows with a direction), round all the way about each, and what ``_axis_of`` asks."""

    def __init__(self, me, sig):
        from . import flex
        self.sig = sig
        a = np.array(me["fr_axes"], dtype=float).reshape(-1, 7) if "fr_axes" in me else np.zeros((0, 7))
        ok = np.linalg.norm(a[:, 3:6], axis=1) > 1e-9
        self.rows = np.flatnonzero(ok)              # their places in ``fr_axes``
        self.axes = a[ok]
        self.d = self.axes[:, 3:6] / np.linalg.norm(self.axes[:, 3:6], axis=1, keepdims=True) if len(self.axes) \
            else np.zeros((0, 3))
        self.verts, self.tris = flex._mesh_arrays(me) if len(self.axes) else (np.zeros((0, 3)), np.zeros((0, 3), int))
        self.job = P.RoundAxes(self.verts, self.tris, self.axes[:, :3], self.d)
        self.full = None                            # (A,) bool when done
        self.pool = self.size = None                # ``_axis_of``: the axes it chooses from and their sizes
        self.k0 = None                              # … the one it takes with nothing clicked
        self.about = None                           # (point at the part's middle along k0, reach about it), own units
        self.half = None                            # half the part's length along k0, own units (task 0851e)
        self.reach = None                           # how far the part reaches from each axis, own units (``reaches``)

    @property
    def done(self) -> bool:
        return self.full is not None

    def step(self, budget: float) -> bool:
        if self.full is None and self.job.step(budget):
            self._finish()
        return self.full is not None

    def _reach(self, k) -> float:
        rel = self.verts - self.axes[k, :3]
        if not len(rel):
            return 0.0
        return float(np.linalg.norm(rel - np.outer(rel @ self.d[k], self.d[k]), axis=1).max())

    def _finish(self) -> None:
        full = self.job.full.copy()
        if len(self.axes):
            self.pool = np.flatnonzero(full) if full.any() else np.arange(len(self.axes))
            self.size = np.array([self.axes[k, 6] if self.axes[k, 6] > 0.0 else self._reach(k) for k in self.pool])
            self.k0 = int(self.pool[int(np.argmax(self.size))])
            if len(self.verts):
                k = self.k0
                t = (self.verts - self.axes[k, :3]) @ self.d[k]
                self.half = float(0.5 * (t.max() - t.min()))
                self.about = (self.axes[k, :3] + self.d[k] * float(0.5 * (t.min() + t.max())), self._reach(k))
        self.full = full
        self.verts = self.tris = None               # (kept: the answers, not the mesh)
        self.job = None


def reaches(me, verts=None):
    """How far the mesh reaches from each of its axes (own units), worked out once for all axes (``_rounds`` asks it
    for every part the cable comes near). ``verts``: the mesh's points when the caller has them."""
    from . import flex
    e = of(me)
    if e.reach is None:
        v = flex._mesh_arrays(me)[0] if verts is None else verts
        e.reach = P.axis_reaches(v, e.axes[:, :3], e.d)
    return e.reach


def _sig(me) -> tuple:
    """What tells a changed mesh: its counts, its axes and a few of its points."""
    nv = len(me.vertices)
    ax = me.get("fr_axes")
    axb = np.asarray(ax, dtype=float).tobytes() if ax is not None else b""
    pts = tuple(tuple(me.vertices[int(i)].co) for i in np.linspace(0, nv - 1, SAMPLES).astype(int)) if nv else ()
    return nv, len(me.polygons), hash(axb), pts


SMALL = 50_000                          # polygons: a mesh this small is read at once (a few ms); a bigger one met by a
#                                         mouse move is read at the pick's next timer step (600,000 triangles: 80 ms)
READ_AT = 0.1                           # s: a budget this big (a click) reads a big mesh at once


class _Later:
    """A big mesh a mouse move met: read at the next step (``advance``) or click."""

    def __init__(self, sig):
        self.sig = sig
        self.done = False


def of(me, budget: float | None = None):
    """The mesh's Entry, worked out (``budget`` None: to the end, else about that many seconds at most) – or WAIT."""
    sig = _sig(me)
    e = _STORE.get(me.session_uid)
    later = budget is not None and budget < READ_AT
    if e is None or e.sig != sig or isinstance(e, _Later):
        if later and (isinstance(e, _Later) and e.sig == sig or len(me.polygons) > SMALL):
            _STORE[me.session_uid] = _Later(sig)
            return WAIT
        e = _STORE[me.session_uid] = Entry(me, sig)
    if e.done:
        return e
    if budget is None:
        e.step(1e9)
        return e
    if later and len(me.polygons) > SMALL:
        return WAIT                             # a big part's looking goes on in the pick's timer steps, never in a move
    return e if e.step(budget) else WAIT


def advance(me, budget: float) -> bool:
    """A step of the pick's timer: read the mesh if it waits for that (that is the step), else work for ``budget``
    seconds. True when the answers are there."""
    sig = _sig(me)
    e = _STORE.get(me.session_uid)
    if e is None or e.sig != sig or isinstance(e, _Later):
        _STORE[me.session_uid] = Entry(me, sig)
        return False
    return e.done or e.step(budget)


def ready(me) -> bool:
    """Worked out already (nothing to do at a mouse move)?"""
    e = _STORE.get(me.session_uid)
    return e is not None and e.done and e.sig == _sig(me)


def similar(m) -> float:
    """The even scale of a world (or CAD pose) matrix that only turns, moves, mirrors and scales evenly; 0.0 otherwise
    (a part stretched one way: its roundness is looked at in that place)."""
    r = np.asarray(m, dtype=float)[:3, :3]
    g = r.T @ r
    s2 = float(np.trace(g)) / 3.0
    if not s2 > 0.0 or np.abs(g - np.eye(3) * s2).max() > 1e-6 * s2:
        return 0.0
    return float(np.sqrt(s2))


def full_about(ob, k: int, m, origin=None, axis=None) -> bool:
    """Round all the way about the Entry's axis ``k`` of ``ob`` placed by ``m`` (4 x 4): the kept answer when ``m``
    is ``similar``, else ``is_round`` in that place (``origin``, ``axis``: the axis there)."""
    from . import flex
    e = of(ob.data)
    if similar(m) > 0.0:
        return bool(e.full[k])
    m = np.asarray(m, dtype=float)
    verts, tris = flex._mesh_arrays(ob.data)
    vw = verts @ m[:3, :3].T + m[:3, 3]
    if origin is None:
        origin = m[:3, :3] @ e.axes[k, :3] + m[:3, 3]
        axis = m[:3, :3] @ e.d[k]
    return bool(P.is_round(vw, origin, axis, tris))


def has_axis(ob) -> bool:
    """The part has a round face axis (``paths._axis_of`` gives one) – without working anything out."""
    me = ob.data if ob is not None and ob.type == "MESH" else None
    if me is None or "fr_axes" not in me:
        return False
    a = np.asarray(me["fr_axes"], dtype=float).reshape(-1, 7)
    return bool((np.linalg.norm(a[:, 3:6], axis=1) > 1e-9).any())


def forget() -> None:
    """A file opened: the meshes are others."""
    _STORE.clear()
