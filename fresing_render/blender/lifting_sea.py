"""A lift on a moving ship: where the ship, and what moves otherwise than she does, is at every moment (task 0833d).

* ``Way(ob)``: what the vessel (each vessel's own rig, a Still / Level part, a platform, the water under a floating thing)
  adds to the place ``ob`` has on a still sea, at any frame: read from the rigs' own waves and keys, no frame is set. The
  same product as ``vessel_motion.moved``, which gives it at the frame shown.
* ``Clearance``: the clearance along the path at sea. Everything is read once as it stands on a still sea
  (``vessel_motion.at_rest``); what rides with the crane keeps its distance, what does not (a quay, another ship) is looked
  at with the two motions between them at each moment. ``stretch``: the waves go on after a short film – the closest poses
  over ``STRETCH`` seconds of them.
* ``rest_place`` / ``rest_root``: a thing's place without the ship's motion, the same number at every frame – what "the
  checks are out of date" compares (``lifting_path._key_now``).
"""

from __future__ import annotations

import contextlib

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

from ..core import lifting as core

STRETCH = 120.0                     # s: a full stretch of waves (as the Vessel motion panel's "Over 2 minutes")
STEP = 0.5                          # s: the waves are looked at this often in it …
FINE = 0.05                         # s: … and this often round the worst moment found
POSES = 3                           # of the path's poses, those closest to what does not ride along
CLOSE = 1e-3                        # m: a motion read here must give the place shown now this well
UNKNOWN = "what moves on the water in its own way (it counts as it lies now)"
WINCH = "the rope the winch pays out against the waves (the hook counts as with Winch at sea on Off)"      # task 0858d


def on(scene) -> bool:
    from . import vessel_motion as VM
    return VM.effective(scene)


def level(scene):
    """``with level(scene):`` everything stands as on a still sea (nothing is touched without vessel motion)."""
    from . import vessel_motion as VM
    return VM.at_rest(scene) if on(scene) else contextlib.nullcontext()


def said(scene) -> str:
    """The one line for the plan, the sheet and the gear list: what is left out at sea ("" without vessel motion)."""
    return core.AT_SEA if on(scene) else ""


# ---------------------------------------------------------------------------------------------------------------------
# a place without the ship

def _user_constraints(ob) -> list:
    return [c for c in ob.constraints if not c.name.startswith("FR ") and not c.mute]


def rest_place(ob, known: dict | None = None, _deep: int = 0) -> tuple:
    """(``ob``'s place through its own chain of parents, bytes for what the user's constraints on that chain follow): no
    number of it changes with the ship's motion."""
    known = {} if known is None else known
    got = known.get(ob.name)
    if got is not None:
        return got
    from . import build, winch_sea
    M, more = ob.matrix_basis.copy(), b""
    if winch_sea.KEY in ob and winch_sea.is_on(ob):            # (task 0858d: nor with the rope its winch pays out …)
        M.translation -= ob.delta_location
    elif winch_sea.turned_by(ob):                              # (… and the drum it comes from: it only follows the hoist)
        M = Matrix.Identity(4)
    up = ob.parent
    if up is not None:
        U, more = rest_place(up, known, _deep)
        M = U @ ob.matrix_parent_inverse @ M
    else:
        up = build.held_on(ob)
        if up is not None:
            U, more = rest_place(up, known, _deep)
            M = U @ ob.constraints[build.HOLD].inverse_matrix @ M
    if _deep < 8:
        for c in _user_constraints(ob):
            t = getattr(c, "target", None)
            more += f"{c.type}{c.influence:.4f}".encode()
            if t is not None:
                T, m = rest_place(t, {}, _deep + 1)
                more += (np.round(np.array(T), 5) + 0.0).tobytes() + m
    known[ob.name] = (M, more)
    return M, more


def rest_root(ob) -> tuple:
    M, more = rest_place(ob)
    return tuple((np.round(np.array(M), 5) + 0.0).ravel().tolist()) + ((more.hex(),) if more else ())


def rigs() -> list:
    """The empties whose place is a vessel's motion."""
    from . import vessel_motion as VM
    col = bpy.data.collections.get(VM.COLLECTION)
    return [o for o in col.objects if o.get(VM.TAG) == "pivot"] if col is not None else []


def rigs_now() -> tuple:
    return tuple(x for o in rigs() for row in o.matrix_world for x in np.round(row, 5).tolist())


# ---------------------------------------------------------------------------------------------------------------------
# a place at any frame

class _Node:
    """An empty of a rig: its place at a frame from its keys (at the frame) and its waves (at the scene's seconds)."""

    def __init__(self, ob):
        from . import paths
        from ..core.vessel_motion import T0
        self.ob, self.up, self.t0 = ob, _Node(ob.parent) if ob.parent is not None else None, T0
        self.keys = [c for c in paths._fcurves(ob) if c.data_path in ("location", "rotation_euler")]
        ad = ob.animation_data
        self.waves = [c for c in (ad.drivers if ad is not None else ()) if len(c.modifiers)
                      and c.data_path in ("location", "rotation_euler")]
        self.inverse = ob.matrix_parent_inverse.copy()

    @property
    def keyed(self) -> bool:
        return bool(self.keys) or (self.up is not None and self.up.keyed)

    def at(self, frame: float, seconds: float) -> Matrix:
        v = {"location": list(self.ob.location), "rotation_euler": list(self.ob.rotation_euler)}
        for c in self.keys:
            v[c.data_path][c.array_index] = c.evaluate(frame)
        for c in self.waves:
            v[c.data_path][c.array_index] = c.evaluate(seconds + self.t0)
        M = Matrix.LocRotScale(Vector(v["location"]), Euler(v["rotation_euler"], self.ob.rotation_mode), self.ob.scale)
        return M if self.up is None else self.up.at(frame, seconds) @ self.inverse @ M


class Way:
    """What the vessel adds to ``ob``'s place, at any frame: ``at(frame, seconds)`` -> Matrix. ``key``: two things with
    the same key keep their places to each other. ``keyed``: a part of it is the film's (nothing is known after it)."""

    def __init__(self, ob):
        from . import build, floaters
        from . import vessel_motion as VM
        self.steps, names, self.keyed = [], [], False
        while ob is not None:
            if floaters.floating(ob):
                t = ob.constraints[floaters.CON].target
                rest = floaters.added(ob).inverted() @ t.matrix_world
                self._node(t, names, rest.inverted())
                break
            hung = next((c for c in ob.constraints if c.name in VM.HANGS and c.type == "CHILD_OF" and not c.mute
                         and c.target is not None), None)
            for c in reversed(ob.constraints):
                if c.type != "CHILD_OF" or c.target is None or c.mute or c.name not in VM.CONSTRAINTS:
                    continue
                if hung is not None and c.name in (VM.CON, VM.CON_OFF):
                    continue                              # what it stood on is taken out again: it goes with its hook
                if c.influence < 1.0:                     # a platform held only so well (task 0857e)
                    self._partly(ob, c, names)
                    ob = None
                    break
                self._node(c.target, names)
            if ob is not None:
                ob = hung.target if hung is not None else build.above(ob)
        self.key = tuple(names)

    def _node(self, target, names, after=None) -> None:
        n = _Node(target)
        self.keyed |= n.keyed
        names.append(target.name)
        self.steps.append(n.at if after is None else lambda f, s, n=n, A=after: n.at(f, s) @ A)

    def _partly(self, ob, c, names) -> None:
        from . import build, platforms
        from . import vessel_motion as VM
        up, n, share = Way(build.above(ob)), _Node(c.target), c.influence
        here = ob.matrix_world.translation.copy()
        U = VM.moved(build.above(ob)) if build.above(ob) is not None else Matrix.Identity(4)
        V = c.target.matrix_world @ U
        mix = Matrix([[(1 - share) * U[i][k] + share * V[i][k] for k in range(4)] for i in range(4)])
        rest = mix.inverted_safe() @ here

        def at(f, s):
            U_ = up.at(f, s)
            V_ = n.at(f, s) @ U_
            mix_ = Matrix([[(1 - share) * U_[i][k] + share * V_[i][k] for k in range(4)] for i in range(4)])
            return platforms.partly(U_, V_, share, mix_ @ rest)
        self.keyed |= up.keyed or n.keyed
        names += [c.target.name, ob.name, *up.key]
        self.steps.append(at)

    def at(self, frame: float, seconds: float) -> Matrix:
        M = Matrix.Identity(4)
        for s in self.steps:
            M = M @ s(frame, seconds)
        return M


def _seconds(scene, frame: float) -> float:
    return float(frame) * float(scene.render.fps_base) / float(scene.render.fps)


def now(scene) -> tuple:
    """(the frame shown, its seconds)."""
    f = float(scene.frame_current) + float(scene.frame_subframe)
    return f, _seconds(scene, f)


# ---------------------------------------------------------------------------------------------------------------------
# the clearance along the path

class Clearance:
    """The lift's clearance at sea: ``row(values, frame)``."""

    def __init__(self, scene, crane, load, frames):
        from . import lifting_zones as LZ
        from . import vessel_motion as VM
        self.scene = scene
        self.frame, self.seconds = float(frames[0]), _seconds(scene, frames[0])
        ways: dict = {}                                    # source name -> Way
        mine = Way(crane.root)
        more = self._sway(crane, mine, frames)
        before = {}
        with VM.at_rest(scene):
            clr = LZ.clearance_for(scene, crane, load, more=more)
            sources = {p.source: scene.objects.get(p.source) for p in clr.pieces}
            rest = {n: ob.matrix_world.copy() for n, ob in sources.items() if ob is not None}
            root = crane.root.matrix_world.copy()
        self.still, lost = clr, False

        def known(way, ob, at_rest) -> bool:
            """The motion read gives the place shown now (else it is not trusted)."""
            D = np.array(way.at(*now(scene)) @ at_rest) - np.array(ob.matrix_world)
            return float(np.abs(D).max()) <= CLOSE
        ok = known(mine, crane.root, root)
        for n, ob in sources.items():
            if ob is None:
                continue
            w = Way(ob)
            if w.key not in before:
                before[w.key] = w
            if w.key != mine.key and not known(w, ob, rest[n]):
                lost, w = True, None
            ways[n] = w
        groups = [None if ways.get(p.source) is None or ways[p.source].key == mine.key or not ok
                  else ways[p.source].key for p in clr.pieces]
        self.others = [i for i, g in enumerate(groups) if g is not None]
        self.mine, self.ways = mine, {g: before[g] for g in groups if g is not None}
        self.keyed = mine.keyed or any(w.keyed for w in self.ways.values())
        against = {g: (lambda g=g: self._between(g)) for g in self.ways}
        self.clr = clr.moving(groups, against) if self.others else clr
        self.only = clr.moving(groups, against, keep=self.others) if self.others else None
        self.only_still = clr.moving(groups, {}, keep=self.others) if self.others else None
        if lost or not ok:
            for c in (self.clr, self.only):
                if c is not None and UNKNOWN not in c.unseen:
                    c.unseen = [*c.unseen, UNKNOWN]
        if crane.sea_mode != "OFF":
            for c in {id(c): c for c in (self.clr, self.only) if c is not None}.values():
                c.unseen = [*c.unseen, WINCH]
        self._at: dict = {}

    def _between(self, g) -> np.ndarray:
        """The crane's motion as seen from group ``g`` now."""
        k = (g, self.frame, self.seconds)
        got = self._at.get(k)
        if got is None:
            if len(self._at) > 5000:
                self._at.clear()
            got = self._at[k] = np.array(self.ways[g].at(self.frame, self.seconds).inverted()
                                         @ self.mine.at(self.frame, self.seconds))
        return got

    def _sway(self, crane, mine, frames) -> float:
        """How much further than on a still sea something can come within reach (level, m): what is read reaches so much
        further."""
        from . import lifting
        nodes = [_Node(o) for o in rigs()]
        if not nodes:
            return 0.0
        f0, f1 = frames
        if mine.keyed or any(n.keyed for n in nodes):
            times = [(float(f), _seconds(self.scene, f)) for f in np.linspace(f0, f1, 121)]
        else:
            times = [(0.0, float(s)) for s in np.arange(0.0, STRETCH, 0.5)]
        box = [ob.matrix_world @ Vector(c) for ob in lifting.crane_objects(self.scene, crane) if ob.type == "MESH"
               for c in ob.bound_box]
        if not box:
            return 0.0
        p = np.array(box)
        lo, hi = p.min(axis=0), p.max(axis=0)
        pts = np.array([[x, y, z, 1.0] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]).T
        most = 0.0
        for f, s in times:
            C = np.array(mine.at(f, s))
            for W in [np.eye(4)] + [np.array(n.at(f, s)) for n in nodes]:
                d = np.linalg.inv(W) @ C @ pts - pts
                most = max(most, float(np.linalg.norm(d[:2], axis=0).max()))
        return most

    def row(self, values, frame: float):
        self.frame, self.seconds = float(frame), _seconds(self.scene, frame)
        return self.clr.row(values)

    def stretch(self, at_vals, found) -> dict | None:
        """The waves after the film: the poses of the path closest to what does not ride along, each over ``STRETCH``
        seconds of waves from the film's start. None: everything rides along, a ship that sails (her motion is the
        film's), or the film itself is that long."""
        times = [t for t, _s in found.moments]
        if self.only is None or self.keyed or not times:
            return None
        if _seconds(self.scene, times[-1] - times[0]) >= STRETCH:
            return None
        fps = 1.0 / _seconds(self.scene, 1.0)
        near = sorted(((self.only_still.row(at_vals(t)).key, t) for t in times), reverse=True)
        poses: list = []
        for _k, t in near:
            if all(abs(t - p) >= fps for p in poses):
                poses.append(t)
            if len(poses) >= POSES:
                break
        start = _seconds(self.scene, times[0])

        def worst(t, seconds) -> tuple:
            vals, self.frame, best = at_vals(t), float(t), None
            for s in seconds:
                self.seconds = float(s)
                r = self.only.row(vals)
                if best is None or r.key > best[0].key:
                    best = (r, t, self.seconds)
            return best
        best = max((worst(t, np.arange(start, start + STRETCH, STEP)) for t in poses), key=lambda b: b[0].key)
        s0 = best[2]
        fine = worst(best[1], np.arange(max(start, s0 - STEP), min(start + STRETCH, s0 + STEP), FINE))
        best = max((best, fine), key=lambda b: b[0].key)
        return {"row": best[0], "t": best[1], "poses": len(poses)}


def after_film(row, got: dict | None):
    """The path's clearance row with what the waves after the film make of it: said in its words; a worse colour is the
    row's (its value and the pose's frame with it)."""
    if got is None or got["row"].key <= row.key:
        return row
    r = got["row"]
    long = f"{STRETCH / 60.0:.0f} minutes"
    if core.worst_status([r.status, row.status]) == r.status != row.status:
        was, at = row.value, row.t
        for k in ("status", "use", "value", "limit", "measure"):
            setattr(row, k, getattr(r, k))
        row.t = got["t"]
        row.words = (f"{r.words} That is the pose of frame {got['t']:.0f} within {long} of these waves; in the film itself "
                     f"the least is {was}, at frame {at:.0f}.")
    else:
        row.words += f" Within {long} of these waves it comes to {r.value} (the pose of frame {got['t']:.0f})."
    return row
