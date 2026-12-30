"""Vessels that sail (0839) and things that float (0840) on the web 3D page (task 0844b): which group of the page each thing goes
in, and the groups' motion read while the export steps through the film. ``core/web3d_sail.py`` says what the page gets,
``web/fr_sail.js`` plays it.

``has`` = the tick "Sailing vessels" beside Export… shows; ``ticked`` = the panel's ticks take them along; ``goes`` = they are on the
page of the export that runs now, or would be on the panel's. Off means off: the page is then the one it was before.

The model is read at rest (``vessel_motion.at_rest``: every vessel where it was put, nothing held by the water); the page puts the
motion back on top. A vessel's is read from the empty her rig is driven by, a floating thing's is what the water adds to its
place (``web3d_ride.added``), so both are the app's own whatever worked them out."""

from __future__ import annotations

from contextlib import contextmanager

import numpy as np

from ..core import web3d_sail as core
from . import build

_STATE = {"job": None}               # True / False while an export runs: whether they are on its page


def has(scene) -> bool:
    """A vessel sails or something floats in a sea the page can show (cheap: asked at every redraw)."""
    from . import floaters, vessel_motion, vessel_sail
    if not vessel_motion.effective(scene):
        return False                     # (without vessel motion a floating thing moves on the page like any other part)
    return bool(vessel_sail.sailing(scene) or floaters.items(scene))


def title(scene) -> str:
    """What the tick and the page's switch say."""
    from . import vessel_sail
    return "Sailing vessels" if vessel_sail.sailing(scene) else "Floating things"


def ticked(scene) -> bool:
    if _STATE["job"] is not None:
        return _STATE["job"]
    w = scene.fresing.web3d
    return bool(w.env_mode == "PROJECT" and w.env_sea and w.env_vessel and w.env_sail and has(scene))


def goes(scene) -> bool:
    if _STATE["job"] is not None:
        return _STATE["job"]
    from . import animation, web3d
    return ticked(scene) and animation.has_keys(scene) and web3d.include_animation(scene)


def job(export) -> bool:
    """At the start of ``web3d.Job``: do they go along? Kept until ``job_done``."""
    from . import animation
    ch, scene = export.surroundings or {}, export.scene
    _STATE["job"] = bool(ch.get("sea") and ch.get("vessel") and ch.get("sail") and export.animation and has(scene)
                         and animation.has_keys(scene) and scene.frame_end > scene.frame_start)
    return _STATE["job"]


def job_done() -> None:
    _STATE["job"] = None


@contextmanager
def goes_as(yes: bool):
    was, _STATE["job"] = _STATE["job"], bool(yes)
    try:
        yield
    finally:
        _STATE["job"] = was


class Sail:
    """One export's vessels and floating things. ``read`` at every frame, ``matrix`` for that frame, ``block`` at the end."""

    def __init__(self, scene, hide_names: bool = False):
        from . import floaters, vessel_motion as VM, vessel_sail as VS
        self.scene = scene
        self.ships, self.frames, self.eyes = [], {}, {}
        self.now: dict = {}
        rows = [sh for sh in VS.ships(scene) if VS.hull(scene, sh) is not None and VS._top(sh) is not None]
        sailing = {sh.uid for sh in VS.sailing(scene)}
        mine = VS.own(scene)
        rows.sort(key=lambda sh: 0 if mine is not None and sh.uid == mine.uid else 1 if sh.uid in sailing else 2)
        for k, sh in enumerate(rows):
            self.ships.append({"uid": sh.uid, "name": f"vessel {k + 1}" if hide_names else sh.name, "sails": sh.uid in sailing,
                               "hull": VS.hull(scene, sh), "top": VS._top(sh), "live": VS.live_motion(scene, sh, VS.hull(scene, sh))})
        self.number = {s["uid"]: k for k, s in enumerate(self.ships)}
        if self.ships:
            self.want, self.modes = VS.layout(scene, VM._still_owners(scene, VM.marked(scene)))
        else:                                # one vessel that lies still, as the page always had it: its marks alone
            from . import web3d_env
            self.want, self.modes = {}, web3d_env.vessel_modes(scene)
        self.floats, self.held = [], {}
        for it in floaters.items(scene):
            cog = floaters.body_empty(it)
            if cog is None:
                continue
            names = {p.get("fr_float_ob") for p in cog.children if p.get(floaters.TAG) == "place"} | {it.obj.name}
            i = len(self.floats)
            for n in names:
                self.held.setdefault(n, i)
            at = np.array(cog.matrix_world.translation, np.float64)
            self.floats.append({"ob": it.obj, "centre": np.linalg.inv(np.array(it.obj.matrix_world)) @ [*at, 1.0],
                                "reach": _reach(it.obj), "moves": {}})
        self.groups: dict = {}
        for f in self.floats:
            f["with"] = self._group(f["ob"], water=False)

    # -- which group
    def group_of(self, ob) -> str:
        if ob is None:
            return "STILL"
        if ob.name not in self.groups:
            self.groups[ob.name] = self._group(ob)
        return self.groups[ob.name]

    def _group(self, ob, water: bool = True) -> str:
        from . import vessel_motion as VM, web3d_ride
        x = ob
        while x is not None:
            if water and x.name in self.held:
                return f"F{self.held[x.name]}"
            if not self.ships:
                if x.name in self.modes:
                    return self.modes[x.name]
            else:
                hook = next((c.target for c in x.constraints if c.type == "CHILD_OF" and c.name in VM.HANGS
                             and c.target is not None and not c.mute), None)
                if hook is not None:         # a load goes with the vessel its crane stands on
                    kind, k = core.read_group(self._group(hook, water))
                    if not kind or kind == "F":
                        return self._group(hook, water)
                    return core.group(k, self.modes.get(x.name) or "")
                if x.name in self.want:
                    k = self.number.get(self.want[x.name][1][0][1][0])
                    return "STILL" if k is None else core.group(k, self.modes.get(x.name) or "")
                if self.modes.get(x.name) == "STILL":
                    return "STILL"
            x = build.above(x)
        return "" if not self.ships and web3d_ride.carried(ob) else "STILL"

    # -- the motion
    def read(self, frame: int, kept: dict | None = None) -> None:
        """Everything's place at the frame the scene shows (the model at rest)."""
        import bpy
        from . import floaters, web3d_ride
        dg = bpy.context.evaluated_depsgraph_get()
        rides = []
        for s in self.ships:
            ev = s["top"].evaluated_get(dg)
            p, r = ev.location, ev.rotation_euler
            rides.append([p.x, p.y, r.z, p.z - s["hull"].pivot.z, r.x, r.y])
        self.frames[frame] = rides
        self.now = {"ships": rides, "floats": [], "frame": frame}
        for f in self.floats:
            con = f["ob"].constraints.get(floaters.CON)          # (muted while the model is at rest: its influence says it)
            on = con is not None and con.influence > 0.5
            M = web3d_ride.added(f["ob"], rested=True, kept=kept)
            if on:
                f["moves"][frame] = M
            self.now["floats"].append(M if on else None)
        cam = self.scene.camera
        if cam is not None:
            at = cam.evaluated_get(dg).matrix_world.translation
            self.eyes[frame] = (float(at.x), float(at.y))

    def on_page(self, vessel: dict | None, start: float) -> None:
        self._vessel, self._start = vessel, start

    def matrix(self, name: str) -> np.ndarray:
        """The group's matrix as the page has it at the frame read last (exactly, not thinned)."""
        kind, k = core.read_group(name)
        if not kind:
            return np.eye(4)
        if kind == "F":
            M = self.now["floats"][k]
            return M if M is not None else self.matrix(self.floats[k]["with"])
        if not self.ships:
            from ..core.web3d_env import vessel_matrix
            sc = self.scene
            t = self._start + (self.now["frame"] - sc.frame_start) * sc.render.fps_base / sc.render.fps
            return vessel_matrix(self._vessel, t, name) if self._vessel else np.eye(4)
        h, r = self.ships[k]["hull"], self.now["ships"][k]
        return core.ship_matrix(h.pivot, _turn(h), r[:3], r[3:], kind)

    # -- the page
    def vessel(self, block: dict | None) -> dict | None:
        """The page's one vessel (its Vessel motion switch, the spray at her ends): the main one of the list."""
        if not self.ships:
            return block
        s = self.ships[0]
        h = s["hull"]
        c, d = np.cos(h.psi) * h.length / 2, np.sin(h.psi) * h.length / 2
        z = float(h.mid.z)
        return {"pivot": [float(v) for v in h.pivot], **_live(s["live"]),
                "ends": [[float(h.mid.x - c), float(h.mid.y - d), z], [float(h.mid.x + c), float(h.mid.y + d), z]],
                "hull": [float(h.length), float(h.beam)]}

    def block(self, sea: dict, wake_sails: bool = False) -> dict:
        sc = self.scene
        order = [f for f in range(sc.frame_start, sc.frame_end + 1) if f in self.frames]
        ships = [core.ship(s["name"], s["sails"], s["hull"].pivot, _turn(s["hull"]), s["hull"].length, _live(s["live"]),
                           [self.frames[f][k] for f in order]) for k, s in enumerate(self.ships)]
        floats = []
        for f in self.floats:
            mine = [n for n in order if n in f["moves"]]
            if not mine:                     # (nothing of it in this film: it goes with what holds it)
                floats.append(core.floating(f["with"], len(order) + 1, (0.0, 0.0, 0.0), 1.0, [np.eye(4)]))
                continue
            c = (np.array(f["ob"].matrix_world) @ f["centre"])[:3]
            floats.append(core.floating(f["with"], mine[0] - order[0], c, f["reach"], [f["moves"][n] for n in mine]))
        out = {"fps": sc.render.fps / sc.render.fps_base, "n": len(order), "title": title(sc), "ships": ships, "floats": floats,
               "follow": next((k for k, s in enumerate(self.ships) if s["sails"]), -1)}
        out["far"] = core.far(out)
        if len(self.eyes) >= len(order) and sea.get("near"):
            o = np.asarray(sea.get("origin", (0.0, 0.0)), float)
            from . import vessel_sail
            mid = core.middle(np.array([self.eyes[f] for f in order]) - o, float(sea["near"]),
                              vessel_sail.along(sc, np.array(order, float)))
            if mid is not None:
                out["mid"] = mid
        return out


def _turn(h) -> float:
    import math
    return h.psi - math.pi


def _live(mo) -> dict:
    return {c: [0.0, [[float(a), float(w), float(p)] for a, w, p in getattr(mo, c).terms]] for c in ("heave", "roll", "pitch")}


def _reach(ob) -> float:
    """How far the thing's own box reaches (m)."""
    from mathutils import Vector
    obs = [ob, *ob.children_recursive]
    pts = [o.matrix_world @ Vector(c) for o in obs if o.type == "MESH" for c in o.bound_box]
    if not pts:
        return 1.0
    a = np.array(pts)
    return max(0.5, float(np.linalg.norm(a.max(axis=0) - a.min(axis=0))) / 2.0)
