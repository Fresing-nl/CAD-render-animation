"""Hang it level (task 0852m): the leg lengths with which a load that hangs off level hangs level, written into Rigging's
legs and hung again, with one click.

Lift points alone: the legs are measured on the level load – its centre of gravity under the hook, their tops where they
hang now – at the height at which no leg gets longer than it is (a chain or a rope is shortened, not made longer), and
hung to be sure. Slings round a part with lift points: task 0656a's lengths (``core/lifting_mixed``)."""

from __future__ import annotations

import itertools

import bpy
import numpy as np

from ..core import lifting_landing as LD
from ..core import units_text as ut
from . import lifting

SAID = 1.0                   # degrees: further off level than this is said and can be levelled
SHORTEST = 0.25              # m


def tilt_of(load) -> float:
    from . import lifting_rig as RG
    r = RG.result(load) if load is not None and load.rig_state == "HUNG" else None
    return float((r or {}).get("tilt") or 0.0)


def _heights(tops, foot, now) -> float | None:
    """How far below the hook's level the level load must be (z shift of ``foot``) for the longest-needed leg to stay as it is."""
    over = np.sum((tops - foot)[:, :2] ** 2, axis=1)
    if (now ** 2 <= over).any():
        return None
    # each leg alone would allow its foot at most this low; the least of them binds
    low = tops[:, 2] - np.sqrt(now ** 2 - over) - foot[:, 2]
    return float(low.max())


def lengths(scene, crane, load) -> dict:
    """{index in ``load.points``: length (m)} with which the load hangs level; ValueError in words when no lengths do it."""
    from . import lifting_rig as RG
    from . import lifting_wrap as LW
    if RG.has_wraps(load):
        _h, used = RG.solve(scene, crane, load)
        mx = getattr(used["wrap"], "mixed", None)
        if mx is None:
            raise ValueError("The slings go round a part only: move a sling along the part to level the load.")
        if not mx.levels:
            raise ValueError(RG.off_level(mx) + "." if RG.off_level(mx) else "The load hangs level already.")
        have = {p.node: i for i, p in enumerate(load.points)}
        return {have[p.node]: float(mx.levels.get(p.name, p.length)) for p in mx.points if p.node in have}
    if len(load.points) < 2:
        raise ValueError("One sling cannot level the load: it hangs with its centre of gravity straight under the lift point.")
    sling = RG.sling_of(load)
    made = np.array(RG.lengths(load, sling), float)
    chain = 3.0 * float(sling.diameter) if sling is not None and getattr(sling, "material", "") == "chain" and \
        getattr(sling, "diameter", 0.0) else 0.0
    keep = [float(p.length) for p in load.points]
    try:
        h, used = RG.solve(scene, crane, load)
        start = float(h.tilts[0])
        want = made.copy()
        best = None
        for _ in range(4):
            by = {lg.name: lg for lg in h.legs}
            legs = [by[p.name] for p in load.points]
            tops = np.array([lg.top for lg in legs], float)
            E = np.asarray(h.poses[0], float)
            cog = np.asarray(used["cog"], float)
            c = LD.on(E, cog)
            level = LD.pose(LD.heading(E[:3, :3]), cog, c)
            foot = LD.on(level, np.array(used["points"], float))
            dz = _heights(tops, foot, made)
            if dz is None:
                break
            foot = foot + (0.0, 0.0, dz)
            want = np.minimum(np.linalg.norm(tops - foot, axis=1), made)
            if want.min() < SHORTEST:
                break
            h, used = _with(scene, crane, load, want)
            if h is None:
                break
            if best is None or h.tilts[0] < best[0]:
                best = (float(h.tilts[0]), want.copy())
            if h.tilts[0] < 0.1:
                break
        if best is not None and chain:                       # a chain is shortened by whole links: the best of the nearest
            got = None
            for ups in itertools.product((0.0, 1.0), repeat=len(made)):
                said = made - np.maximum(0.0, np.floor((made - best[1]) / chain + 1e-6) + ups) * chain
                h, _u = _with(scene, crane, load, said)
                if h is not None and (got is None or h.tilts[0] < got[0] - 1e-6):
                    got = (float(h.tilts[0]), said)
            if got is not None and (got[0] <= SAID or got[0] < 0.6 * start):
                return {i: float(x) for i, x in enumerate(got[1])}
            if got is not None:
                raise ValueError(f"Whole links of the chain do not bring {load.name} closer to level: use other legs or lift points.")
        elif best is not None:
            for said in (np.round(best[1], 2), np.round(best[1], 3)):
                h, _u = _with(scene, crane, load, said)
                if h is not None and h.tilts[0] <= SAID and h.tilts[0] < start:
                    return {i: float(x) for i, x in enumerate(said)}
    finally:
        for p, x in zip(load.points, keep):
            p["length"] = x
    raise ValueError(f"No leg lengths level {load.name}: its centre of gravity does not lie between its lift points, or the legs "
                     "would get too short. Use longer slings, or other lift points.")


def _with(scene, crane, load, want):
    from . import lifting_rig as RG
    for p, x in zip(load.points, want):
        p["length"] = float(x)
    try:
        h, used = RG.solve(scene, crane, load)
    except (ValueError, RuntimeError):
        return None, None
    return (h, used) if h.ok else (None, None)


def level(scene, crane, load) -> str:
    """Write the lengths and hang the load again: what was done, in words. ValueError: nothing is changed."""
    from . import lifting_rig as RG
    if tilt_of(load) <= SAID:
        raise ValueError(f"{load.name} hangs level already.")
    was, tilt = [float(p.length) for p in load.points], tilt_of(load)
    from . import animation
    if animation.has_keys(scene):
        animation.clear_keys(scene)
    said = lengths(scene, crane, load)
    for i, x in said.items():
        load.points[i].length = x
    try:
        h = RG.hang(scene, crane, load)
    except (ValueError, RuntimeError):
        for p, x in zip(load.points, was):
            p.length = x
        raise
    rows = [f"{load.points[i].name} {ut.m(x, 3 if abs(x - round(x, 2)) > 1e-6 else 2)}" for i, x in sorted(said.items())]
    return f"{load.name} hangs {ut.deg(h.tilts[0], 1)} off level now, not {ut.deg(tilt, 1)}: legs " + ", ".join(rows) + "."


class FRESING_OT_lifting_level(bpy.types.Operator):
    """Gives the legs the lengths with which the load hangs level and hangs it again; no leg between hook and lift points
    gets longer. A proposed lift is proposed again with it. You find the lengths under Rigging > Lift points"""
    bl_idname = "fresing.lifting_level"
    bl_label = "Hang it level"
    bl_options = {"REGISTER", "UNDO"}

    where: bpy.props.StringProperty(default="rig", options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def poll(cls, context):
        from .ops_lifting import _ok
        load = lifting.active_load(context.scene) if _ok(context) else None
        if load is None or load.rig_state != "HUNG":
            cls.poll_message_set("Hang the load on the hook first")
            return False
        if tilt_of(load) <= SAID:
            cls.poll_message_set("The load hangs level already")
            return False
        return True

    def execute(self, context):
        from . import lifting_path as LP
        from .ops_lifting import _redraw
        scene = context.scene
        load = lifting.active_load(scene)
        crane = next((c for c in lifting.plan(scene).cranes if c.name == load.hung_on), None)
        proposed = LP.is_proposed(LP.path_anim(scene)) and lifting.plan(scene).has_set_down
        try:
            if crane is None:
                raise ValueError("Its crane is gone: Hang on the hook again.")
            words = level(scene, crane, load)
        except (ValueError, RuntimeError, lifting.LR.ReachError) as exc:
            lifting.say(scene, str(exc), self.where, warn=True)
            self.report({"WARNING"}, str(exc))
            _redraw()
            return {"CANCELLED"}
        if proposed:
            pr = LP.propose(scene, crane, load)
            words += " The lift is proposed again with it." if pr.ok else f" The lift could not be proposed again: {pr.reason}"
        lifting.say(scene, words, self.where)
        self.report({"INFO"}, words)
        _redraw()
        return {"FINISHED"}


CLASSES = (FRESING_OT_lifting_level,)
