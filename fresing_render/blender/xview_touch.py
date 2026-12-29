"""Does a take-apart go through steel (task 1000a)? The pieces of a Realistic view tested along the way **as it is
played** – parents and children together, every piece's own part of the slider, the machine as it stands –, and every
pair that meets named with the moment: in the Exploded views window, at Build (with the frame) and in the form of the
assembly instructions, before the film or the PDF is made.

``core/freeways.py`` works the ways out in the CAD pose so that nothing meets (``core/freeways_played.arrange``). What it
cannot know is looked at here: a piece the user moved, a window typed by hand, a joint that does not stand at 0, the parts
round the sub-assembly that leaves. Nothing of that: the answer is known without a ray (``_proven``).

* ``of_view`` – over the slider, 0 … 1 (kept per plan and pose; the window asks for it with ``ask``, never in a draw);
* ``Film`` – over the frames of one Explode to view step, read when the film is built (``steps/xview.after``).
"""

from __future__ import annotations

import time
from typing import NamedTuple

import bpy
import numpy as np
from mathutils import Matrix, Vector

from ..core import fasteners
from ..core import freeways as F
from ..core import freeways_played as P
from . import build, joints, logic

STATS: dict = {}
LAST: list = []              # [Meet] of the last film looked at
NAMES = 3                    # so many pairs are named in one line, the rest counted
OFF = 1e-5                   # m / no unit: a piece stands elsewhere than in the CAD file
_KEPT: dict = {}             # what a film's pieces, places and moves were -> [Meet]
_C: dict = {"key": None, "touches": None, "asked": False}


class Meet(NamedTuple):
    """Two parts that go through each other on the way: names, the moment (0 … 1 of the slider, or the frame), whether
    the second one stands outside the view, their IDs."""
    a: str
    b: str
    t: float
    outside: bool
    uids: tuple


def forget() -> None:
    _C.update(key=None, touches=None)
    _KEPT.clear()


# ---------------------------------------------------------------------------
# what moves, and what stands round it
# ---------------------------------------------------------------------------

def _clean(scene, view) -> bool:
    """The kept take-apart was put right for this view as it is: no piece moved or timed by hand, a way for every
    piece."""
    from . import freeways
    if any((not r.order_only and not r.keep) or r.win_set for r in view.parts):
        return False
    res = freeways._C["result"]
    return res is not None and freeways.ready(scene, view) and not res.stats.get("met")


def _proven(scene, view, mdl) -> bool:
    """``_clean``, and every piece stands where the CAD file has it: nothing in the target can meet."""
    from . import freeways, xviews
    if not _clean(scene, view):
        return False
    meta = freeways._C["meta"]
    target = mdl.target(scene, view)
    home = logic.world(target)
    for uid, M in meta.frame.items():
        ob = mdl.by_uid.get(uid)
        if ob is None:
            continue
        want = home @ Matrix(M.tolist()) @ xviews.cad_local(ob)
        lp = build.logical_parent(ob)
        at = (logic.world(lp) if lp is not None else Matrix.Identity(4)) @ xviews.rest_local(ob)
        if any(abs(want[r][c] - at[r][c]) > OFF * (1.0 + abs(want[r][c])) for r in range(3) for c in range(4)):
            return False
    return True


def _round(mdl, target) -> bool:
    """Are there parts of the model outside ``target``?"""
    inside = {target.name} | {o.name for o in mdl.tree.descendants(target)}
    return any(o.type == "MESH" and o.name not in inside for o in mdl.by_uid.values())


class Machine:
    """The model as it stands and what a view moves in it. What a view moved already is taken off again: ``now(uid)`` = the
    share of its way a piece stands at (a film's frame), or ``off(object)`` = how far the window's view shows it away
    (``_shown``)."""

    def __init__(self, scene, view, plan: dict, now=None, off=None):
        from . import freeways, xview_places, xviews
        mdl = self.mdl = xviews.model(scene)
        by = mdl.by_uid
        self.way = {}                                  # uid -> its whole way in the world
        for uid, (d, _why) in plan.items():
            if uid in by and Vector(d).length > xview_places.TINY:
                self.way[uid] = np.array(xview_places.turn_of(view.kind, by[uid]) @ Vector(d))
        chain: dict = {}                               # object name -> the pieces it goes along with
        for uid in self.way:
            stack = [by[uid]]
            while stack:
                o = stack.pop()
                chain.setdefault(o.name, []).append(uid)
                if not xviews.is_merged(o):
                    stack.extend(mdl.kids(o))
        target = mdl.target(scene, view)
        inside = {target.name} | {o.name for o in mdl.tree.descendants(target)} if target is not None else set()
        objs = [o for o in by.values() if o.type == "MESH" and not o.get(build.PROP_EXCLUDED)]
        W, bb = mdl._read("matrix_world", 16), mdl.bound_boxes()
        if W is None or bb is None:
            W = np.array([np.array(o.matrix_world) for o in objs]).reshape(-1, 4, 4)
            bb = np.array([[c[:] for c in o.bound_box] for o in objs], float).reshape(-1, 8, 3)
        else:
            rows = np.array([mdl.row[o.name] for o in objs], int)
            W, bb = W.reshape(-1, 4, 4).transpose(0, 2, 1).astype(float)[rows], bb[rows]
        for k, o in enumerate(objs):                   # where each stands without the view
            for uid in chain.get(o.name, ()) if now is not None else ():
                W[k, :3, 3] -= self.way[uid] * now(uid)
            if off is not None:
                W[k, :3, 3] -= off(o)
        c = np.einsum("nij,nkj->nki", W[:, :3, :3], bb) + W[:, None, :3, 3]
        lo, hi = c.min(axis=1), c.max(axis=1)
        mine = np.array([o.name in chain for o in objs], bool)
        sel = mine.copy()
        if mine.any():                                 # the parts near enough to be in the way of any piece
            a, z = lo.copy(), hi.copy()
            for k in np.flatnonzero(mine).tolist():
                for uid in chain[objs[k].name]:
                    a[k] += np.minimum(self.way[uid], 0.0)
                    z[k] += np.maximum(self.way[uid], 0.0)
            whole = (a[mine].min(axis=0), z[mine].max(axis=0))
            sel |= np.all(lo <= whole[1], axis=1) & np.all(hi >= whole[0], axis=1)
        idx = [k for k in np.flatnonzero(sel).tolist() if freeways._visible(objs[k])]
        self.objs = [objs[k] for k in idx]
        self.W, self.chain = W[idx], [tuple(sorted(chain.get(objs[k].name, ()))) for k in idx]
        self.inside = [objs[k].name in inside for k in idx]
        self.mid = lo[idx].mean(axis=0) if idx else np.zeros(3)
        self.model = P.Placed(lo[idx] - self.mid, hi[idx] - self.mid, self._piece)
        num: dict = {}
        self.bodies = [[num.setdefault(c, len(num)) for c in self.chain]]
        self.group = self._as_cad(target) if target is not None else None
        if _clean(scene, view):                        # what stands to each other as in the CAD file: known not to meet
            self.bodies.append(self.group)
        self.cache: dict = {}

    def _as_cad(self, target) -> list:
        """A number per part: two of the target with the same one stand to each other as in the CAD file (a joint that
        moved carried both of them, or neither)."""
        from . import xviews
        frames = {target.name: np.eye(4)}

        def frame(ob):                                 # its CAD place in the target's frame
            todo = []
            while ob is not None and ob.name not in frames:
                todo.append(ob)
                ob = build.logical_parent(ob)
            M = frames[ob.name] if ob is not None else np.eye(4)
            for o in reversed(todo):
                M = frames[o.name] = M @ np.array(xviews.cad_local(o))
            return M
        out, seen = [], []
        for k, o in enumerate(self.objs):
            if not self.inside[k]:
                out.append(-1 - k)
                continue
            G = self.W[k] @ np.linalg.inv(frame(o))
            hit = next((n for n, H in enumerate(seen) if np.all(np.abs(G - H) <= OFF * (1.0 + np.abs(H)))), None)
            if hit is None:
                hit = len(seen)
                seen.append(G)
            out.append(hit)
        return out

    def _pressed(self, a: int, b: int) -> bool:
        """Do the two already stand in each other before the view plays, by a joint's pose (not as drawn in the CAD
        file)? Then it is the pose, not the take-apart (the clash check's work)."""
        if self.group is None or self.group[a] == self.group[b]:
            return False
        ma, mb = self.model.meshes[a], self.model.meshes[b]
        return P.inside(ma, mb) or P.inside(mb, ma)

    def key(self, moves, extra) -> int:
        """What the answer depends on, as one number."""
        return hash((self.mdl.sig(), (np.round(self.W, 6) + 0.0).tobytes(), tuple(self.chain), tuple(o.name for o in self.objs),
                     tuple(tuple((tuple(np.round(v, 6).tolist()), w) for v, w in m) for m in moves), extra))

    def _piece(self, i: int) -> F.Piece:
        from . import freeways, xviews
        ob, M = self.objs[i], self.W[i]
        arr = freeways._mesh_arrays(ob, self.cache)
        co, tri = arr if arr is not None else (np.zeros((0, 3)), np.zeros((0, 3), int))
        name = str(xviews.name_of(ob))
        fast = fasteners.parse(name) is not None
        axis = xviews.axis_of(ob) if fast else None
        if axis is not None:
            d = M[:3, :3] @ axis[1]
            axis = (M[:3, :3] @ axis[0] + M[:3, 3] - self.mid, d / (np.linalg.norm(d) or 1.0))
        return F.Piece(ob.name, co @ M[:3, :3].T + M[:3, 3] - self.mid, tri, axis=axis, fastener=fast, name=name)

    def moves(self, move) -> list:
        return [[(self.way[u] * s, w) for u in c for s, w in move(u)] for c in self.chain]

    def touches(self, moves, ease=None, span=(0.0, 1.0), steps=P.STEPS) -> list:
        """[``Meet``], earliest first. ``moves(move)``: ``move(uid)`` = that piece's part of the time line as [(share of
        its way, window)]."""
        from . import xviews
        out = []
        for t in P.touches(self.model, moves, ease, span, steps, self.bodies):
            a, b = (t.i, t.j) if self.inside[t.i] else (t.j, t.i)
            if self._pressed(a, b):
                continue
            out.append(Meet(self.model.pieces[a].name, self.model.pieces[b].name, t.t, not self.inside[b],
                            (xviews.uid_of(self.objs[a]), xviews.uid_of(self.objs[b]))))
        return out


# ---------------------------------------------------------------------------
# over the slider (the window, the assembly instructions)
# ---------------------------------------------------------------------------

def _key(scene, view) -> tuple:
    from . import xviews
    mdl = xviews.model(scene)
    return (xviews._key(view, mdl, scene), tuple(round(joints.get_value(j), 6) for j in scene.fresing.joints))


def known(scene, view):
    """The kept answer of ``of_view``, or None (not looked at yet: ``ask``)."""
    try:
        return _C["touches"] if _C["key"] is not None and _C["key"] == _key(scene, view) else None
    except (ReferenceError, AttributeError):
        return None


def _shown(scene, mdl):
    """object -> the world vector the view shown in the window (whichever, with the rows it was shown with) holds it away
    from where it stands without, or None. A view moves by straight moves only, so they add up along the parents."""
    from . import xviews
    if not xviews.shown_now(scene):
        return None
    was = {}
    for uid, basis in xviews._S["touched"].items():
        ob = xviews._object(mdl, uid)
        if ob is not None and xviews._ours(ob, uid):
            was[ob.name] = basis
    got: dict = {}

    def off(ob) -> np.ndarray:
        if ob is None:
            return np.zeros(3)
        if ob.name not in got:
            d = off(ob.parent)
            if ob.name in was:
                m = ob.matrix_parent_inverse.to_3x3()
                if ob.parent is not None:
                    m = logic.world(ob.parent).to_3x3() @ m
                d = d + np.array(m @ (ob.matrix_basis.translation - was[ob.name].translation))
            got[ob.name] = d
        return got[ob.name]
    return off


def of_view(scene, view) -> list:
    """The pairs of a Realistic ``view`` that meet over the slider (``Machine.touches``); another kind: []."""
    from . import xviews
    if view is None or view.kind != "REALISTIC":
        return []
    got = known(scene, view)
    if got is not None:
        return got
    t0 = time.perf_counter()
    bpy.context.view_layer.update()                    # (what was placed a moment ago stands there only now)
    wins: dict = {}
    plan = xviews.plan_of(scene, view, wins)
    mdl = xviews.model(scene)
    out, rays = [], 0
    if _round(mdl, mdl.target(scene, view)) or not _proven(scene, view, mdl):
        m = Machine(scene, view, plan, off=_shown(scene, mdl))
        out = m.touches(m.moves(lambda uid: [(1.0, wins.get(uid))]))
        rays = m.model.tests
    _C["key"], _C["touches"] = _key(scene, view), out
    STATS.update(seconds=time.perf_counter() - t0, pairs=len(out), rays=rays)
    return out


def ask(scene, view) -> None:
    """The window's line wants to know: worked out a moment later (never in a draw), when nothing is dragged."""
    if _C["asked"] or bpy.app.background:
        return
    _C["asked"] = True
    name = view.name

    def later():
        from . import freeways, xviews
        try:
            sc = bpy.context.scene
            v = xviews.view_named(sc, name)
            if xviews._S["drag"] is not None or xviews._S["stand"] is not None:
                return 0.3
            if v is not None and freeways.ready(sc, v) and not freeways.running():
                of_view(sc, v)
                xviews.redraw()
        except Exception as exc:  # noqa: BLE001 - a timer never fails loudly
            print("Fresing Render (exploded views):", exc)
        _C["asked"] = False
        return None
    bpy.app.timers.register(later, first_interval=0.3)


def _pairs(touches: list, at) -> str:
    """"PISTON and TUBE at 45 %, …": the first pairs in words, each pair of names once."""
    seen: dict = {}
    for t in touches:
        seen.setdefault((t.a, t.b), t.t)
    said = [f"{a} and {b} {at(t)}" for (a, b), t in list(seen.items())[:NAMES]]
    more = len(seen) - len(said)
    return ", ".join(said) + (f" and {more} more" if more > 0 else "")


def words(touches: list, at=lambda t: f"at {t * 100:.0f} %") -> str:
    """The pairs that meet, in one line ("" = none)."""
    own, round_it = [t for t in touches if not t.outside], [t for t in touches if t.outside]
    out = []
    if own:
        out.append("Goes through each other: " + _pairs(own, at))
    if round_it:
        out.append("Goes through a part outside the view: " + _pairs(round_it, at))
    return ". ".join(out)


# ---------------------------------------------------------------------------
# over the frames of a film (Build)
# ---------------------------------------------------------------------------

class Film:
    """One Explode to view step of a Realistic view: kept while the steps are built, looked at when the film is there
    (``check``: the machine as it stands at the step's first frame)."""

    def __init__(self, view, label: str, plan: dict, wins: dict, frames: dict, a: float, z: float, f0, f1, go,
                 posed: bool):
        """``frames``: window -> its first and last frame; ``go(share of the time) -> share of the way`` (the step's
        easing); ``posed``: earlier steps moved something – the machine is read at ``f0``, once it is built."""
        self.view, self.label, self.plan, self.wins, self.frames = view.name, label, plan, wins, frames
        self.a, self.z, self.f0, self.f1, self.go, self.posed = a, z, f0, f1, go, posed

    def check(self, scene) -> list:
        """[``Meet``] with the frame, of the pairs that meet."""
        from ..core import xviews as X
        from . import xviews
        view = xviews.view_named(scene, self.view)
        if view is None or abs(self.a - self.z) < 1e-9:
            return []
        now = None
        if self.posed:                                 # (earlier steps moved joints: the machine stands otherwise)
            scene.frame_set(int(self.f0))

            def now(uid):
                return X.share_at(self.wins.get(uid), self.a)
        mdl = xviews.model(scene)
        if not self.posed and not _round(mdl, mdl.target(scene, view)) and _proven(scene, view, mdl):
            STATS.update(film_rays=0)
            return []
        m = Machine(scene, view, self.plan, now)
        # tested the way the pieces leave, also when the step puts them together: a screw's thread is drawn into its
        # hole, and only a way out says which end leads
        back = self.z < self.a
        lo, hi = min(self.a, self.z), max(self.a, self.z)

        def moment(f):
            return self.f0 + self.f1 - f if back else f

        def move(uid):
            w = self.wins.get(uid)
            s0, s1 = X.share_at(w, lo), X.share_at(w, hi)
            p, q = sorted(moment(f) for f in self.frames.get(w, (self.f0, self.f1)))
            return [(s0, (self.f0 - 2.0, self.f0 - 1.0)), (s1 - s0, (p, q))]
        ease = (lambda s: 1.0 - self.go(1.0 - s)) if back else self.go
        moves = m.moves(move)
        key = m.key(moves, (self.f0, self.f1, tuple(round(float(ease(k / 16.0)), 9) for k in range(17))))
        got = _KEPT.get(key)
        if got is None:                                # (the same film built again: nothing is tested twice)
            got = m.touches(moves, ease, (float(self.f0), float(self.f1)), 2.0)
            while len(_KEPT) >= 16:
                _KEPT.pop(next(iter(_KEPT)))
            _KEPT[key] = got
        STATS.update(film_rays=m.model.tests)
        out = []
        for m_ in got:                                 # the first whole frame that shows it
            t = min(float(self.f1), np.ceil(m_.t - 1e-6))
            out.append(m_._replace(t=int(round(moment(t)))))
        return out

    def words(self, scene) -> list:
        """The step's warnings: the pairs that meet, with the frame."""
        t0 = time.perf_counter()
        try:
            LAST[:] = self.check(scene)
            got = words(LAST, lambda f: f"at frame {f}")
        except Exception as exc:  # noqa: BLE001 - the check never stops a Build
            import traceback
            traceback.print_exc()
            got = f"could not be checked along the way ({exc})"
        STATS["film_s"] = time.perf_counter() - t0
        return [f"'{self.label}': {got[:1].lower() + got[1:]}"] if got else []
