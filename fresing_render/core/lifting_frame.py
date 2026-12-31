"""An A-frame on a ship's deck (task 0858b) – plain Python + NumPy, no Blender.

Two legs on hinges at the ship's edge, tilted by cylinders; a sheave at the top; the winch stands on deck, so its rope
runs up to the sheave and down to the hook. Such a frame has no slew and no boom: it **tilts**.

* ``FrameRig`` – the frame rigged from its equipment file (kind ``a_frame``: a joint with the role ``tilt``, the hook
  hanging plumb on ``swing`` / ``payout`` / ``hoist``). It answers what ``lifting_reach.Rig`` answers, so the lifting plan
  asks both the same (``lifting_reach.rig_for`` picks the right one): the "radius" is how far the hook hangs outside the
  hinges (the outreach), the "boom angle" the tilt from upright, + = outboard.
* **What the tilt does to the hook** (``payout``). The rope between the winch and the sheave gets longer as the frame tilts
  out. With the winch standing still that rope comes from the hook's side: the hook goes UP while the sheave goes down.
  ``hold`` = "Hold the hook's height": the winch pays out while the frame tilts, so the hook keeps its height. The joint with
  the role ``payout`` carries exactly that; the ``hoist`` joint stays the user's own. The rope is taken as a straight line
  from the winch to the sheave's axle (what it lies on round the sheave is left out: a few cm on a big one). A file that
  does not say where the winch stands: it is taken to ride on the frame, the hook goes with the sheave.
* **Rated by the tilt** (``Table``): one load per tilt angle, standing still and while tilting, one table per wave height
  when the maker gives them. Between two rows the lower load of the two counts; a gap or an angle past the table's
  ends has no load. Nothing is worked out in between and nothing is invented.

Units: the rig's mm and degrees inside, kg and m in what is given out.
"""

from __future__ import annotations

import csv
import io
import math
import re
from dataclasses import dataclass, field

import numpy as np

from . import lifting, lifting_reach as LR, units_text as ut

KIND = "a_frame"
STEP = 0.5                 # degrees between the keys of the payout's table (10 m legs: within 0.1 mm of the exact way)
AT = 0.05                  # degrees: a tilt this close to a row is that row
SIDE_MM = 50.0             # a point this far beside the frame's plane is still reached (the rope gives that much)


def is_frame(data) -> bool:
    return isinstance(data, dict) and data.get("kind") == KIND


class FrameRig(LR.Kinematics):
    """An A-frame rigged from its equipment file. ``hold``: the winch pays out while it tilts (None: as the file says).
    ``role``: 'luff' = the tilt joint (what raises and lowers the head), 'tilt' the same, 'hoist', and 'payout' when the
    file has one. No 'slew'. Refusals in plain words (``ReachError``)."""

    frame = True
    mode = "tilt"
    fly = None
    jib_boom_angle = None

    def __init__(self, data: dict, hold: bool | None = None):
        super().__init__(data)
        self.kind = str(data.get("kind", ""))
        self.roles: dict = {}
        for j in self.joints:
            r = LR.role_of(j)
            if r:
                self.roles.setdefault(r, []).append(j["name"])
        hook = self.rig_data.get("hook") or {}
        hoists = [n for n in self.roles.get("hoist", []) if not self.by[n].get("follows")]
        if not hoists:
            raise LR.ReachError("The A-frame's file has no hoist joint (the hook's own way up and down).", "hoist")
        hj = hook.get("joint") if isinstance(hook, dict) else None
        hoist = hj if hj in hoists else hoists[0]
        if self.by[hoist]["kind"] != "SLIDE":
            raise LR.ReachError(f"The hoist joint '{hoist}' must slide (it lowers the hook).", "hoist")
        chain = self.chain(hoist)
        tilt = next((n for n in chain if LR.role_of(self.by[n]) == "tilt" and not self.by[n].get("follows")), None)
        if tilt is None:
            if self.roles.get("tilt"):
                raise LR.ReachError(f"The hoist does not ride on the tilt joint '{self.roles['tilt'][0]}'.", "hoist")
            raise LR.ReachError("The A-frame's file has no tilt joint: make it in the step 'Tilt'.", "tilt")
        if self.by[tilt]["kind"] != "ROTATE":
            raise LR.ReachError(f"The tilt joint '{tilt}' must turn (ROTATE).", "tilt")
        self.role = {"luff": tilt, "tilt": tilt, "hoist": hoist}
        self.payout_joint = next((n for n in chain if LR.role_of(self.by[n]) == "payout"), None)
        if self.payout_joint:
            self.role["payout"] = self.payout_joint
        if not isinstance(hook, dict) or LR._vec3(hook.get("point")) is None:
            raise LR.ReachError("The A-frame's file does not say where the hook is (rig > hook > point).", "hook_block")
        self.hook_cad = LR._vec3(hook["point"])
        lim = data.get("limits")
        self.limits_data = lim if isinstance(lim, dict) else {}
        self.model_boom = self.model_jib = None
        d = self._d[tilt]
        if abs(float(d @ self.up)) > LR.LEVEL:
            raise LR.ReachError(f"The tilt joint '{tilt}' does not turn about a level axis.", "tilt")
        self.n = d - (d @ self.up) * self.up
        self.n /= np.linalg.norm(self.n)
        self.out = np.cross(self.n, self.up)                    # where + tilts it to: outboard
        self.hinge = self._p[tilt]
        self.sheave_cad = self._p[hoist]                         # the rope hangs from here (CAD pose)
        v = self.sheave_cad - self.hinge
        self._v = np.array([v @ self.out, v @ self.up])         # hinge -> sheave in the frame's plane
        self.leg = float(np.hypot(*self._v))
        if self.leg < 1.0:
            raise LR.ReachError("The sheave lies on the hinges: pick the sheave at the top of the frame.", "hook_block")
        w = data.get("winch") if isinstance(data.get("winch"), dict) else {}
        self.lead = LR._vec3(w.get("lead"))
        self.hold = bool(w.get("hold", False)) if hold is None else bool(hold)
        self.falls = falls_of(data)
        ang = LR._pair(self.limits_data.get("tilt_angle"))
        jl = self.by[tilt].get("limits")
        self.th0 = float(ang[0]) - float(jl[0]) if ang and jl else math.degrees(math.atan2(self._v[0], self._v[1]))

    # -- the frame's own sums -------------------------------------------------------------------------------------
    def sheave(self, tilt) -> np.ndarray:
        """(outboard of the hinges, above them) of the sheave, mm, at a value of the tilt joint."""
        a = np.radians(np.asarray(tilt, float))
        s, c = np.sin(a), np.cos(a)
        return np.stack([self._v[0] * c + self._v[1] * s, self._v[1] * c - self._v[0] * s], axis=-1)

    def rope_to_sheave(self, tilt):
        """The rope from the winch to the sheave, mm (0 when the file does not say where the winch stands)."""
        if self.lead is None:
            return np.zeros(np.shape(tilt)) if np.ndim(tilt) else 0.0
        s = self.sheave(tilt)
        P = self.hinge + s[..., :1] * self.out + s[..., 1:] * self.up + ((self.sheave_cad - self.hinge) @ self.n) * self.n
        d = np.linalg.norm(P - self.lead, axis=-1)
        return d if np.ndim(tilt) else float(d)

    def payout(self, tilt, hold: bool | None = None):
        """How much farther under the sheave the hook hangs than in the CAD pose with the same hoist value, mm: what
        the tilt gives (winch standing still: less, the rope is needed on the winch's side) or the winch pays out."""
        hold = self.hold if hold is None else hold
        if hold:
            v = self.sheave(tilt)[..., 1] - self._v[1]
        else:
            v = -(self.rope_to_sheave(tilt) - self.rope_to_sheave(0.0)) / self.falls
        return v if np.ndim(tilt) else float(v)

    def payout_table(self) -> tuple:
        """(tilt values in degrees, payout in mm): what the payout joint follows, dense enough to be the exact way."""
        lo, hi = self.limits(self.role["tilt"]) if self.by[self.role["tilt"]].get("limits") else (0.0, 0.0)
        lo, hi = min(lo, -90.0), max(hi, 90.0)             # (past its limits too: they may be changed later)
        n = max(2, int(math.ceil((hi - lo) / STEP)) + 1)
        x = np.unique(np.r_[np.linspace(lo, hi, n), min(max(0.0, lo), hi)])
        return x, np.asarray(self.payout(x), float)

    def rope_for_hold(self, a: float, b: float) -> float:
        """The rope (m, + = off the drum) the winch pays out to keep the hook's height from tilt value a to b."""
        z = float(self.sheave(b)[1] - self.sheave(a)[1])
        return (self.falls * z + self.rope_to_sheave(b) - self.rope_to_sheave(a)) / 1000.0

    def hook_rise(self, a: float, b: float) -> float:
        """How far the hook goes up (m) from tilt value a to b as the frame is set (0 with ``hold``)."""
        z = float(self.sheave(b)[1] - self.sheave(a)[1])
        return (z - (self.payout(b) - self.payout(a))) / 1000.0

    def value_of(self, name: str, given: dict):
        if name == self.__dict__.get("payout_joint"):
            t = super().value_of(self.role["tilt"], given)
            return self.payout(t)
        return super().value_of(name, given)

    # -- what the lifting plan asks (as ``lifting_reach.Rig``) -----------------------------------------------------
    def name(self, role: str) -> str | None:
        return self.role.get(role)

    def solve_range(self, name: str):
        if self.by[name].get("limits"):
            return self.limits(name)
        if name == self.role["hoist"]:
            return 0.0, max(float(self.hook_cad @ self.up), 0.0) + 2.0 * self.leg + 3000.0
        return -90.0, 90.0

    def hook(self, given: dict) -> np.ndarray:
        return self.moved(self.role["hoist"], self.hook_cad, given)

    def hook_dir(self, given: dict) -> np.ndarray:
        return self.axis(self.role["hoist"], given)

    def slew_centre(self, given: dict) -> np.ndarray:
        """The middle of the hinges, under the sheave: where the frame stands (it does not slew)."""
        return self.hinge + ((self.sheave_cad - self.hinge) @ self.n) * self.n

    def radius_height(self, given: dict) -> tuple[float, float]:
        """(how far outboard of the hinges the hook hangs, its height above the model's ground), m; inboard: minus."""
        p = self.hook(given)
        return float((p - self.hinge) @ self.out) / 1000.0, float(p @ self.up) / 1000.0

    def boom_length(self, given: dict) -> float:
        return round(self.leg / 1000.0, 4)

    def boom_angle(self, given: dict) -> float:
        """The tilt from upright, degrees, + = outboard."""
        return self.th0 + float(super().value_of(self.role["tilt"], given))

    def second_angle(self, given: dict):
        return None

    def jib_length(self):
        return None

    def jib_angle_note(self, _angle) -> str:
        return ""

    def left_above(self, given: dict) -> float:
        """How far (m) the hook can still go up before its block meets the sheave: the hoist at its own top end with the
        frame as drawn is 0. Below 0: the tilt has pulled the block into the sheave."""
        lo, _hi = self.solve_range(self.role["hoist"])
        v = float(super().value_of(self.role["hoist"], given)) - lo
        if self.payout_joint:
            v += float(self.value_of(self.payout_joint, given))
        return v / 1000.0


    def hoist_range(self, given: dict) -> tuple:
        """The hoist's limits at the frame's tilt in ``given``: its top end is where the block meets the sheave, which moves as
        the winch pays out or the tilt takes rope."""
        lo, hi = self.solve_range(self.role["hoist"])
        if self.payout_joint:
            lo = max(lo, lo - float(self.value_of(self.payout_joint, given)))
        return lo, hi


def falls_of(data: dict) -> int:
    hb = data.get("hook_blocks")
    hb = hb[0] if isinstance(hb, list) and hb and isinstance(hb[0], dict) else {}
    hook = (data.get("rig") or {}).get("hook") if isinstance(data.get("rig"), dict) else None
    n = hb.get("falls") or (hook.get("falls") if isinstance(hook, dict) else None) or 1
    return max(1, int(n)) if LR._number(n) else 1


# ---------------------------------------------------------------------------------------------------------------------
# Hook to here

def hook_to(rig: FrameRig, target, given: dict, load_kg: float = 0.0, tables=(), moving: bool = True,
            hs: float | None = None, hook_block_kg: float = 0.0) -> LR.Answer:
    """The tilt and hoist that put the hook on ``target`` (model frame, mm). The frame reaches one line only: straight out
    from it. Of two tilts the one nearer to where it stands."""
    T = np.asarray(target, float)
    c = rig.slew_centre(given)
    side = float((T - c) @ rig.n)
    if abs(side) > SIDE_MM:
        return LR.Answer(False, reason=f"The A-frame does not slew: the point lies {ut.m(abs(side) / 1000.0, 2)} beside its "
                                       "line. Pick a point straight out from it, or move the frame.")
    x = float((T - rig.hinge) @ rig.out)
    # the hook hangs plumb under the sheave, beside it by what the CAD draws
    off = float((rig.hook_cad - rig.sheave_cad) @ rig.out)
    s = (x - off) / rig.leg
    if abs(s) > 1.0:
        return LR.Answer(False, reason=f"Out of reach: {ut.m((abs(x - off) - rig.leg) / 1000.0, 2)} farther than the frame "
                                       "reaches lying down.")
    base = math.degrees(math.atan2(rig._v[0], rig._v[1]))
    a = math.degrees(math.asin(max(-1.0, min(1.0, s))))
    tilt, hoist = rig.role["tilt"], rig.role["hoist"]
    lim = rig.solve_range(tilt)
    now = float(given.get(tilt, 0.0))
    got = [v for v in (LR._wrap_into(q - base, lim, now) for q in (a, 180.0 - a)) if v is not None]
    if not got:
        ends = [float(rig.sheave(v)[0]) + off for v in lim]
        far = x > max(ends)
        by = (x - max(ends)) if far else (min(ends) - x)
        return LR.Answer(False, reason=f"Out of reach: {ut.m(abs(by) / 1000.0, 2)} "
                                       f"{'farther out' if far else 'farther in'} than the frame tilts "
                                       f"({ut.angle(rig.th0 + lim[0])} to {ut.angle(rig.th0 + lim[1])}).")
    v = min(got, key=lambda q: abs(q - now))
    vals = dict(given)
    vals[tilt], vals[hoist] = v, 0.0
    lo, hi = rig.hoist_range(vals)
    dz = -float(rig.hook_dir(vals) @ rig.up)
    h = float((rig.hook(vals) - T) @ rig.up) / max(dz, 0.5)
    if h < lo - LR.HOIST_TOL or h > hi + LR.HOIST_TOL:
        by = lo - h if h < lo else h - hi
        return LR.Answer(False, reason=f"Out of reach: the hook comes {ut.m(by * dz / 1000.0, 2)} too "
                                       f"{'low' if h < lo else 'high'} at that tilt"
                                       f"{': its block is at the sheave' if h < lo else ''}.")
    vals[hoist] = min(max(h, lo), hi)
    p = rig.hook(vals)
    err = float(np.linalg.norm(p - T - ((p - T) @ rig.n) * rig.n))
    r, z = rig.radius_height(vals)
    ans = LR.Answer(True, {tilt: vals[tilt], hoist: vals[hoist]}, "", r, z, rig.boom_length(vals), error_mm=err,
                    candidates=len(got))
    ans.reason = f"The frame tilts to {ut.deg(rig.boom_angle(vals), 1)}."
    ro = rated(tables, rig.boom_angle(vals), moving, hs)
    if ro.capacity:
        ans.use = (load_kg + hook_block_kg) / ro.capacity
        ans.chart_note = ro.note
    return ans


# ---------------------------------------------------------------------------------------------------------------------
# rated by the tilt

@dataclass
class Table:
    """One load table (kg): ``tilt`` in degrees from upright, + = outboard, rising; ``still`` / ``moving`` = what the frame may
    hold there standing still and while it tilts (None = nothing allowed or not given). ``hs``: the wave height it is
    for (m), None = still water / not named."""
    tilt: list = field(default_factory=list)
    still: list = field(default_factory=list)
    moving: list = field(default_factory=list)
    hs: float | None = None

    name = ""                 # (asked like a load chart: ``lifting_reach.setup_values``)
    sample = False

    @property
    def config(self) -> dict:
        return {} if self.hs is None else {"hs": self.hs}

    @property
    def has_moving(self) -> bool:
        return any(v is not None for v in self.moving)


@dataclass
class Rated:
    capacity: float | None = None      # kg
    row: float | None = None           # degrees: the row it comes from
    moving: bool = False               # the "while tilting" column
    table: Table | None = None
    note: str = ""                     # how it was read, or why there is none


def tables_of(data: dict) -> list:
    """The file's tables (``tilt_charts``) in kg; ReachError when they cannot be read."""
    from . import lifting_library as LL
    raw = data.get("tilt_charts")
    if not raw:
        return []
    bad = table_problems(data)
    if bad:
        raise LR.ReachError(bad[0], "tilt_chart")
    f = lifting.MASS_UNITS[LL.units_of(data)[0]]
    out = []
    for t in raw:
        n = len(t["tilt"])
        cols = [[None if v is None else float(v) * f for v in (t.get(k) or [None] * n)] for k in ("still", "moving")]
        out.append(Table([float(v) for v in t["tilt"]], cols[0], cols[1],
                         float(t["hs"]) if t.get("hs") is not None else None))
    return sorted(out, key=lambda t: -1.0 if t.hs is None else t.hs)


def table_problems(data: dict) -> list:
    """What is wrong with the file's ``tilt_charts``, in plain words ([] = nothing, or no table)."""
    raw = data.get("tilt_charts")
    if raw is None:
        return []
    if not isinstance(raw, list):
        return ["'tilt_charts' must be a list of tables (a load per tilt angle)."]
    out, seen = [], set()
    for i, t in enumerate(raw):
        w = f"Tilt table {i + 1}"
        if not isinstance(t, dict) or not isinstance(t.get("tilt"), list) or not t["tilt"]:
            out.append(f"{w}: it needs its tilt angles.")
            continue
        x = t["tilt"]
        if not all(LR._number(v) and -90.0 <= v <= 90.0 for v in x):
            out.append(f"{w}: the tilt angles must be numbers from -90° to 90° (0° = upright, + = outboard).")
            continue
        if any(b <= a for a, b in zip(x, x[1:])):
            out.append(f"{w}: the tilt angles must rise from row to row.")
            continue
        hs = t.get("hs")
        if hs is not None and not (LR._number(hs) and hs >= 0):
            out.append(f"{w}: the wave height must be a number of 0 or more (m).")
            continue
        if hs in seen:
            out.append(f"{w}: there are two tables for " + ("still water." if hs is None else f"Hs {ut.dist(hs)}."))
            continue
        seen.add(hs)
        cols = {}
        for k, word in (("still", "standing still"), ("moving", "while tilting")):
            c = t.get(k)
            if c is None:
                cols[k] = [None] * len(x)
            elif not isinstance(c, list) or len(c) != len(x) or not all(v is None or (LR._number(v) and v > 0) for v in c):
                out.append(f"{w}: the loads {word} must be one number above 0 per angle (or empty).")
            else:
                cols[k] = c
        if len(cols) == 2:
            if all(v is None for v in cols["still"]):
                out.append(f"{w}: it has no load standing still.")
            for a, s, m in zip(x, cols["still"], cols["moving"]):
                if m is not None and (s is None or m > s + 1e-9):
                    out.append(f"{w}: at {ut.angle(a)} the frame would hold more while tilting than standing still.")
                    break
    if not out:
        ok = sorted((t for t in raw), key=lambda t: -1.0 if t.get("hs") is None else t["hs"])
        for a, b in zip(ok, ok[1:]):
            for k in ("still", "moving"):
                A = dict(zip(a["tilt"], a.get(k) or []))
                for x, v in zip(b["tilt"], b.get(k) or []):
                    if v is not None and A.get(x) is not None and v > A[x] + 1e-9:
                        out.append(f"At {ut.angle(x)} the table for Hs {ut.dist(b['hs'])} holds more than the calmer one.")
                        return out
    return out


def rated(tables, tilt: float, moving: bool = False, hs: float | None = None) -> Rated:
    """What the frame may hold at ``tilt`` (degrees from upright). Between two rows: the lower load of the two."""
    tables = list(tables or ())
    if not tables:
        return Rated(moving=moving, note="The A-frame's file has no load per tilt angle.")
    notes = []
    named = [t for t in tables if t.hs is not None]
    if hs is not None and named:
        fits = [t for t in named if t.hs >= hs - 1e-9]
        if not fits:
            return Rated(moving=moving, note=f"No table for waves of Hs {ut.dist(hs)}: they end at "
                                             f"{ut.dist(max(t.hs for t in named))}.")
        t = min(fits, key=lambda q: q.hs)
        notes.append(f"the table for Hs {ut.dist(t.hs)}")
    else:
        t = next((q for q in tables if q.hs is None), None) or min(named, key=lambda q: q.hs)
        if t.hs is not None:
            notes.append(f"the calmest table, Hs {ut.dist(t.hs)} (no wave height is given)")
    if moving and not t.has_moving:
        return Rated(moving=True, table=t, note="The table has no loads while tilting: only standing still.")
    col = t.moving if moving else t.still
    x = np.asarray(t.tilt, float)
    k = int(np.argmin(np.abs(x - tilt)))
    if abs(x[k] - tilt) <= AT:
        rows = [k]
    elif tilt < x[0] or tilt > x[-1]:
        end = x[0] if tilt < x[0] else x[-1]
        return Rated(moving=moving, table=t, note=f"The frame stands at {ut.deg(tilt, 1)}: the table ends at "
                                                  f"{ut.angle(end)}.")
    else:
        i = int(np.searchsorted(x, tilt))
        rows = [i - 1, i]
    vals = [col[i] for i in rows]
    if any(v is None for v in vals):
        i = rows[vals.index(None)]
        return Rated(moving=moving, table=t, note=f"No load is allowed at {ut.angle(x[i])}"
                                                  f"{' while tilting' if moving else ''}.")
    j = rows[int(np.argmin(vals))]
    if len(rows) > 1:
        notes.append(f"between two rows: the lower load, at {ut.angle(x[j])}")
    text = "; ".join(notes)
    return Rated(float(min(vals)), float(x[j]), moving, t, (text[:1].upper() + text[1:] + ".") if text else "")


def readout(rig: FrameRig, values: dict, tables=(), load_kg: float = 0.0, contingency: float = 1.0,
            hook_block_kg: float = 0.0, rigging_kg: float = 0.0, moving: bool = True, hs: float | None = None,
            limits: lifting.Limits = lifting.DEFAULT_LIMITS) -> LR.Readout:
    """``lifting_reach.readout`` for an A-frame: the use = the gross load against the load at this tilt (``row`` = the
    tilt row, degrees; ``tilt`` True says so). ``moving``: judged by the "while tilting" loads when the table has them."""
    r, z = rig.radius_height(values)
    a = rig.boom_angle(values)
    out = LR.Readout(radius=r, height=z, boom=rig.boom_length(values), boom_angle=a, tilt=True)
    out.load = max(0.0, load_kg) * max(contingency, 0.0)
    out.hook_block, out.rigging = hook_block_kg, rigging_kg
    out.gross = out.load + rigging_kg + hook_block_kg
    tables = list(tables or ())
    if not tables:
        out.status, out.words = lifting.NOT_CHECKED, "Not checked – no loads"
        out.reason = out.chart_note = "The A-frame's file has no load per tilt angle: its use is not checked."
        return out
    got = rated(tables, a, moving, hs)
    still = False
    if moving and got.table is not None and not got.table.has_moving:
        got, still = rated(tables, a, False, hs), True
    out.chart_note, out.row, out.capacity = got.note, got.row, got.capacity
    if got.capacity is None:
        out.status, out.words, out.reason = lifting.RED, lifting.STATUS_WORDS[lifting.RED], got.note
        return out
    out.use = out.gross / got.capacity
    out.status = lifting.status_of(out.use, limits.crane)
    out.words = lifting.STATUS_WORDS[out.status]
    if still:
        out.reason = "The table has no loads while tilting: judged standing still."
        if out.status == lifting.OK:                     # never green for a tilt nobody rated
            out.status, out.words = lifting.AMBER, lifting.STATUS_WORDS[lifting.AMBER]
    left = rig.left_above(values)
    if left < -1e-3:
        out.status, out.words = lifting.RED, lifting.STATUS_WORDS[lifting.RED]
        out.reason = (f"The hook is {ut.m(-left, 2)} into the sheave: lower the hook first" if rig.hold else
                      f"The tilt pulls the hook {ut.m(-left, 2)} into the sheave: lower the hook first, or tick Hold the "
                      "hook's height") + "."
    return out


# ---------------------------------------------------------------------------------------------------------------------
# a pasted table

FORMAT_LINES = ("One row per tilt angle: 'tilt (°); standing still (t); while tilting (t)'. A first line with the columns' names is "
                "followed: 'tilt; still water; Hs 1.0 m' = two wave heights.",
                "0° = upright, + = outboard, - = over the deck; the angles rise from row to row.",
                "Leave a load empty where nothing is allowed; leave the third column out when it is not given.",
                "A row 'Hs 1.5 m' starts the table for that wave height.")


_STILL_WATER = re.compile(r"still water|calm|harbou?r|no waves", re.I)
_WAVES = re.compile(r"(?:\bhs\b|wave height|waves)\s*[=:]?\s*([\d.,]+)\s*(m|ft)?", re.I)


def _columns(cells: list, where: str, errors: list, hs) -> list:
    """What each load column of a table is, from its names: [('still' or 'moving', wave height, unit or None)]. A column with
    no known name is what its place says (the first standing still, the second while tilting); two for one thing: an error."""
    from . import lifting_library as LL
    names = cells[1:]
    while names and not names[-1]:
        names.pop()
    if not names:                                        # ("Tilt" alone: nothing said about the loads)
        return []
    out = []
    waves = any(_STILL_WATER.search(c) or _WAVES.search(c) for c in names)
    for i, c in enumerate(names):
        at, rest = hs, c
        m = _WAVES.search(c)
        if m:
            at = float(m.group(1).replace(",", ".")) * (0.3048 if (m.group(2) or "").lower() == "ft" else 1.0)
            rest = c[:m.start()] + c[m.end():]
        elif _STILL_WATER.search(c):
            at, rest = None, _STILL_WATER.sub("", c)
        elif re.search(r"\bhs\b|wave|sea state", c, re.I):
            errors.append(f"{where}: cannot read the wave height in '{c}' (write it like 'Hs 1.5 m').")
            return []
        try:
            u = LL._column_unit(rest)
        except LL.UnitConflict as exc:
            errors.append(f"{where}: {exc}")
            return []
        if u is not None and u not in lifting.MASS_UNITS:
            errors.append(f"{where}: unknown mass unit '{u}' (use t, kg or lb).")
            u = None
        if re.search(r"tilting|moving|motion|dynamic|luffing|operat", rest, re.I):
            role = "moving"
        elif re.search(r"still|static|stand|fixed|parked", rest, re.I) or waves:
            role = "still"
        elif len(names) <= 2 and (re.search(r"load|capacity|swl|wll", rest, re.I) or not re.sub(r"[^A-Za-z]", "", rest)
                                  or u is not None):
            role = ("still", "moving")[i]
            if i == 0 and len(names) == 2 and re.search(r"still|static|stand", names[1], re.I):
                role = "moving"
        else:
            errors.append(f"{where}: cannot tell what the column '{c}' is (standing still, while tilting, or a wave height like "
                          "'Hs 1.5 m').")
            return []
        out.append((role, at, u))
    if len({(r, h) for r, h, _u in out}) < len(out):
        errors.append(f"{where}: two columns are for the same thing ({', '.join(names)}).")
        return []
    return out


def csv_tables(text: str, mass_unit: str = "t") -> tuple[list, list]:
    """(tables as the file holds them, in ``mass_unit``; errors) from pasted rows (``FORMAT_LINES``)."""
    from . import lifting_library as LL
    lines = [ln for ln in (text or "").lstrip("\ufeff").splitlines()]
    body = [ln for ln in lines if ln.strip() and not ln.strip().startswith("//")]
    if not body:
        return [], ["The table is empty."]
    delim = ";" if any(";" in ln for ln in body) else ("\t" if any("\t" in ln for ln in body) else ",")
    out, errors, hs, cols = {}, [], None, []
    names = None                                         # the line with the columns' names (read again after a wave height row)
    for n, raw in enumerate(lines, 1):
        s = raw.strip()
        if not s or s.startswith("//"):
            continue
        cells = [c.strip() for c in next(csv.reader(io.StringIO(raw.strip("\r\n") if delim == "\t" else s), delimiter=delim))]
        if not re.match(r"[-+–−]?\s*[\d.,]", cells[0]):
            m = re.match(r"#?\s*(?:hs|wave height)\s*[=:]?\s*([\d.,]+)\s*(m|ft)?\s*$", s.rstrip(";,\t "), re.I)
            if m:
                hs = float(m.group(1).replace(",", ".")) * (0.3048 if (m.group(2) or "").lower() == "ft" else 1.0)
                if names is not None:
                    cols = _columns(names, f"Line {n}", errors, hs)
            elif re.search(r"tilt|angle|still|load|capacity|\bhs\b|wave", s, re.I):
                names, bad = cells, len(errors)
                cols = _columns(cells, f"Line {n}", errors, hs)
                if len(errors) > bad:
                    return [], errors                    # (the rows below cannot be read without knowing the columns)
            else:
                errors.append(f"Line {n}: cannot read '{s}'.")
            continue
        want = cols or [("still", hs, None), ("moving", hs, None)]
        while len(cells) > max(3, len(want) + 1) and not cells[-1]:
            cells.pop()
        if len(cells) < 2 or len(cells) > len(want) + 1:
            errors.append(f"Line {n}: the tilt, the load standing still and the load while tilting expected, found "
                          f"{len(cells)} columns." if not cols else
                          f"Line {n}: {len(want) + 1} columns expected, as the first line names them, found {len(cells)}.")
            continue
        try:
            a = float(cells[0].replace("–", "-").replace("−", "-").replace("°", "").replace(" ", "").replace(",", "."))
            vals = [LL._parse_number(c, delim != ",") for c in cells[1:]]
        except ValueError:
            errors.append(f"Line {n}: these must be numbers: {', '.join(cells)}.")
            continue
        if any(u in lifting.LENGTH_UNITS for _v, u in vals):
            errors.append(f"Line {n}: the loads are masses, not lengths.")
            continue
        for h in dict.fromkeys(h for _r, h, _u in want):
            t = out.setdefault(h, {"tilt": [], "still": [], "moving": []})
            t["tilt"].append(a)
            t["still"].append(None)
            t["moving"].append(None)
        first = next((u for _r, _h, u in want if u is not None), None)          # (one unit named: it holds for all)
        for (role, h, u), (v, own) in zip(want, vals):
            f = lifting.MASS_UNITS[own or u or first or mass_unit] / lifting.MASS_UNITS[mass_unit]
            out[h][role][-1] = None if v is None else round(v * f, 6)
    got = [dict(t, **({} if k is None else {"hs": round(k, 4)})) for k, t in out.items()]
    if not got and not errors:
        errors.append("The table has no rows.")
    return got, errors or table_problems({"tilt_charts": got})


# ---------------------------------------------------------------------------------------------------------------------
# the lift's way: out, over, down

def propose(rig: FrameRig, values: dict, target, clearance_mm: float = 2000.0, speeds: dict | None = None,
            least_mm: float | None = None):
    """The steps from the hook where it is to ``target`` for a frame: up clear, tilt, down (``lifting_path.Proposal``;
    ``least_mm`` as there).
    ``speeds`` as in ``lifting_path.propose``; the winch's own, when known, holds for the rope it pays out while tilting."""
    from . import lifting_path as P
    cur = {k: float(v) for k, v in values.items()}
    T, up = np.asarray(target, float), rig.up
    tilt, hoist = rig.role["tilt"], rig.role["hoist"]
    end = hook_to(rig, T, cur)
    if not end.ok:
        return P.Proposal(False, reason=end.reason)
    steps, now, notes = [], dict(cur), []

    def height(v, z):
        """The hoist value that puts the hook at height z with the other joints as in v."""
        v0 = dict(v)
        v0[hoist] = 0.0
        return float(rig.hook(v0) @ up) - z

    def add(kind, label, nxt, secs=None, ease=None):
        nxt = {n: v for n, v in nxt.items() if abs(v - now.get(n, 0.0)) > (1.0 if n == hoist else 0.05)}
        if nxt:
            t = secs if secs else P._seconds(rig, now, nxt, speeds)
            pay = rig.payout_joint
            if pay and tilt in nxt:                          # (it follows the tilt: no value of the step, but its speed counts)
                t = P._known(dict(now, **{pay: rig.value_of(pay, now)}), dict(nxt, **{pay: rig.value_of(pay, dict(now, **nxt))}),
                             speeds, ease or "SMOOTH", t)
            elif secs:
                t = P._known(now, nxt, speeds, ease or "SMOOTH", t)
            steps.append(P.Step(kind, label, nxt, t, *([ease] if ease else [])))
            now.update(nxt)

    a0, a1 = cur.get(tilt, 0.0), end.values[tilt]
    if abs(a1 - a0) > 0.05:
        z = max(float(rig.hook(cur) @ up), float(T @ up)) + max(clearance_mm, 0.0)
        if least_mm is not None:
            z = max(z, float(least_mm))
        ks = [a0 + (a1 - a0) * k / P.SUB for k in range(P.SUB + 1)]
        # as high as the rope lets it on the whole way
        def room(v):
            return rig.hoist_range(v)

        top = min(float(rig.hook(dict(cur, **{tilt: a, hoist: room(dict(cur, **{tilt: a}))[0]})) @ up) for a in ks)
        if z > top + 1.0:
            notes.append(f"The hook goes up only {ut.m(max(top - float(rig.hook(cur) @ up), 0.0) / 1000.0, 2)}: the block is at "
                         "the sheave.")
            z = top
        if z < float(T @ up) - 1.0:
            return P.Proposal(False, reason="The set-down point lies higher than the frame can carry the load over.",
                              notes=notes)
        lo, hi = room(now)
        add("hoist", "Hoist clear", {hoist: min(max(height(now, z), lo), hi)})
        total = P._seconds(rig, now, {tilt: a1}, speeds)
        for k in range(1, P.SUB + 1):
            q = dict(now, **{tilt: ks[k]})
            lo, hi = room(q)
            ease = "EASE_IN" if k == 1 else ("EASE_OUT" if k == P.SUB else "LINEAR")
            add("luff", f"Tilt {k}/{P.SUB}", {tilt: ks[k], hoist: min(max(height(q, z), lo), hi)},
                round(max(total / P.SUB, 0.3), 2), ease)
    down = float(T @ up) <= float(rig.hook(now) @ up)
    add("lower" if down else "hoist", "Lower" if down else "Hoist", {hoist: end.values[hoist]})
    return P.Proposal(True, steps, end.reason, notes, now)
