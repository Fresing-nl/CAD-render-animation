"""2D drawings of a lift, step by step (task 0412, Lifting lane L7) – plain Python with NumPy, no Blender.

For one moment of the lift (``Step``: the crane's parts, the load, the obstacles near it, the pads, the zone – as
world points in metres, z up) this module draws two views to scale and measures them like a CAD drawing:

* **Plan view** (``plan_view``, seen from above, north = world +y up, the slew axis at 0, 0): the crane's outline at
  that step (carrier, outriggers, superstructure, counterweight, boom / jib, hook block – one outline per joint, the
  outline of its parts seen from above), the outrigger pads coloured by the ground check with their loads, the obstacles'
  outlines, the exclusion zone, the reach rings, the hook's path, the load's footprint, the tail swing circle, a north
  arrow. Measured: the working radius, the tail swing radius, the outrigger spread (or the track gauge and length),
  every pad's size, reaction and pressure, the clearance to the nearest obstacle.
* **Side view** (``side_view``, in the boom's plane seen from the side: across = along the boom's heading from the slew
  axis, up = height above the crane's ground): the crane, the load and its rigging, the hoist rope, the ground line, the
  slew axis, the nearest obstacle. Measured: the working radius, the hook height, the tip height, the clearance.

Both are ``Drawing``s: entities (lines, closed outlines, circles, arcs, text, filled arrow heads) on layers CRANE, LOAD,
OBSTACLES, ZONE, PADS, DIMENSIONS (+ PATH for the hook's path and the reach rings, NOTES for labels, the ground line
and the north arrow), and dimensions (``Dim``: the two points measured, where the line runs, the value in m). A drawing
picks its scale (1:N, ``SCALES``) for a box on paper; texts and arrows are sized for that paper.

``to_dxf`` writes a drawing as DXF (``core/dxf``: R12, mm, dimensions as lines + text), ``draw_pdf`` puts it on a
page of ``core/pdf``. ``measures`` = the numbers on their own (the sheet's table, the tests). Units: m and kg inside;
texts in m or mm (``units``) as the project's.

Task 0536k: ``units`` may also be a ``core.units.Choice`` – the project's Units for outputs: lengths in its Distances
unit, forces and pressures in its own, the DXF's coordinates in its **Sizes** unit (mm, cm, m, in or ft; feet + inches
draws in inches) with a header ``$INSUNITS`` / ``$MEASUREMENT`` that says so. "mm" / "m" (the plan's unit before 0536k)
and the Metric choice write exactly what they wrote before.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import dxf as D
from . import lifting_around as A
from . import lifting
from . import units as U
from . import units_text as UT

LAYERS = ("CRANE", "LOAD", "OBSTACLES", "ZONE", "SECTORS", "PADS", "PATH", "DIMENSIONS", "NOTES")
ACI = {"CRANE": 5, "LOAD": 30, "OBSTACLES": 8, "ZONE": 1, "SECTORS": 6, "PADS": 3, "PATH": 4, "DIMENSIONS": 7, "NOTES": 7}
RGB = {"CRANE": (0.13, 0.25, 0.45), "LOAD": (0.85, 0.42, 0.0), "OBSTACLES": (0.42, 0.47, 0.5), "ZONE": (0.78, 0.16, 0.16), "SECTORS": (0.60, 0.20, 0.55),
       "PADS": (0.2, 0.2, 0.2), "PATH": (0.08, 0.4, 0.75), "DIMENSIONS": (0.0, 0.0, 0.0), "NOTES": (0.2, 0.2, 0.2)}
STATUS_RGB = {lifting.OK: (0.30, 0.69, 0.31), lifting.AMBER: (0.98, 0.66, 0.15), lifting.RED: (0.90, 0.22, 0.21),
              lifting.NOT_CHECKED: (0.62, 0.62, 0.62)}
STATUS_ACI = {lifting.OK: 3, lifting.AMBER: 2, lifting.RED: 1, lifting.NOT_CHECKED: 8}
SCALES = (1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000, 2000, 2500, 5000, 10000, 20000, 50000)

CRANE_KINDS = ("carrier", "outrigger", "superstructure", "counterweight", "boom", "jib", "hook")
LOAD_KINDS = ("load", "rigging")
TAIL_KINDS = ("superstructure", "counterweight")
TIP_KINDS = ("boom", "jib")

# on paper, mm
TEXT = 2.0           # labels
DIM_TEXT = 2.5       # dimension values
TITLE = 3.5
ARROW = 2.5          # arrow head length
ARROW_W = 0.9        # … half width
ROW = 7.0            # dimension lines this far apart / from what they measure
EXT_GAP = 1.0        # an extension line starts this far from the point it measures
EXT_OVER = 1.5       # … and runs this far past the dimension line
MARGIN = 6.0         # round a drawing in its box
DIRECTIONS = 1440    # outlines: the furthest point in this many directions (every 0.25°)
EDGE_DOWN = 0.25     # m: the quay's edge is where a level cut this far under the ground meets its wall
OVERHEAD = 2.5       # m: an obstacle higher than this above the ground is drawn as an outline, not filled
DEPTH = 3.0          # m: the side view shows what stands lower than the ground down to this far under the lowest part
LABELS = 8           # obstacles named in the plan view at most (the nearest one always)


# ---------------------------------------------------------------------------------------------------------------------
# input

@dataclass
class Group:
    """Points of one outline (world m, z up): a crane joint's parts, the load, its rigging, an obstacle."""

    name: str
    kind: str                          # CRANE_KINDS, LOAD_KINDS or "obstacle"
    points: np.ndarray


@dataclass
class Cut:
    """Something that stands round the lift, as triangles (world m): drawn where a plane cuts it (task 0852l)."""

    name: str
    tris: object                       # (n, 3, 3)
    role: str = ""                     # "ground", "carrier" (a deck, a floor that carries), "" = it stands there


@dataclass
class Step:
    """One moment of the lift, everything in world metres (z up)."""

    title: str = "Now"
    frame: float | None = None
    slew: tuple = (0.0, 0.0)           # the slew axis (x, y)
    ground: float = 0.0                # the crane's ground (z)
    hook: tuple = (0.0, 0.0, 0.0)
    sheave: tuple | None = None        # where the hoist rope leaves the boom head
    heading: tuple | None = None       # the boom's heading on the ground (unit x, y); None: from the hook / the boom
    groups: list = field(default_factory=list)
    obstacles: list = field(default_factory=list)
    surround: list = field(default_factory=list)   # [Cut]
    nearest: dict | None = None        # {"distance", "a" (moving part's point), "b" (obstacle's point), "body", "obstacle"}
    required: float | None = None      # the clearance needed, m
    searched: float | None = None      # m: obstacles were looked for out to this far (no nearest = none within it)
    kind: str = "step"                 # "pick", "step" or "pose" (the pose shown, no path)
    pads: list = field(default_factory=list)       # core.lifting_zones.Patch dicts, corners world x-y
    zone: list = field(default_factory=list)       # [(x, y)]
    rings: list = field(default_factory=list)      # [(radius, status)]
    sectors: dict | None = None        # task 0858e: {"centre", "range" and "areas": outlines the boom may not point to}
    path: list = field(default_factory=list)       # [(x, y, z)] the hook's path
    readout: dict = field(default_factory=dict)    # radius, height, use, status, capacity, gross, boom, boom_angle


# ---------------------------------------------------------------------------------------------------------------------
# output

@dataclass
class Ent:
    """One thing drawn, in the drawing's own coordinates (m)."""

    kind: str                          # line | poly | circle | arc | text | solid
    layer: str
    pts: tuple = ()
    r: float = 0.0
    a0: float = 0.0
    a1: float = 360.0
    text: str = ""
    h: float = 0.0                     # text height, m in the drawing (paper mm x scale / 1000)
    align: str = "left"
    angle: float = 0.0
    status: str | None = None          # a pad's / ring's status: its colour
    fill: bool = False                 # an outline filled (light) on paper
    ltype: str = ""                    # "" = solid, "DASHED", "CENTER"
    name: str = ""                     # what it shows ("boom", "pad front left" …): tests, the PC check


@dataclass
class Dim:
    """A dimension: the distance between ``p1`` and ``p2`` measured along ``along`` (unit; None: straight from p1 to
    p2), its line through ``at``; ``text`` its words, ``value`` the number in m."""

    name: str
    p1: tuple
    p2: tuple
    at: tuple
    value: float
    text: str
    along: tuple | None = None
    arrows: int = 2                    # 1: a radius (an arrow at p2 only)

    def entities(self, scale: float) -> list:
        """The dimension as lines, arrow heads and its text, sized for paper at 1:``scale``."""
        k = scale / 1000.0                                   # paper mm -> drawing m
        p1, p2, at = (np.asarray(x, float) for x in (self.p1, self.p2, self.at))
        u = np.asarray(self.along, float) if self.along is not None else p2 - p1
        n = float(np.linalg.norm(u))
        if n < 1e-12:
            return []
        u = u / n
        nrm = np.array([-u[1], u[0]])
        off1 = float((at - p1) @ nrm)
        off2 = float((at - p2) @ nrm)
        q1 = p1 + off1 * nrm                                 # the dimension line's ends
        q2 = p2 + off2 * nrm
        out = []
        for p, off, q in ((p1, off1, q1), (p2, off2, q2)):
            if abs(off) > EXT_GAP * k * 1.5:
                s = 1.0 if off > 0 else -1.0
                out.append(Ent("line", "DIMENSIONS", (tuple(p + s * EXT_GAP * k * nrm), tuple(q + s * EXT_OVER * k * nrm)),
                               name=self.name))
        out.append(Ent("line", "DIMENSIONS", (tuple(q1), tuple(q2)), name=self.name))
        d = q2 - q1
        L = float(np.linalg.norm(d))
        if L > 1e-12:
            e = d / L
            ends = ((q2, e),) if self.arrows == 1 else ((q1, -e), (q2, e))
            for q, dirn in ends:
                if L < 2.2 * ARROW * k and self.arrows == 2:
                    dirn = -dirn                             # short: arrows from outside
                base = q - dirn * ARROW * k
                side = np.array([-dirn[1], dirn[0]]) * ARROW_W * k
                out.append(Ent("solid", "DIMENSIONS", (tuple(q), tuple(base + side), tuple(base - side)),
                               name=self.name))
        if self.arrows == 1:                                 # a radius: the words beyond its arrow, along it
            ang = math.degrees(math.atan2(u[1], u[0]))
            far = q2 + u * 1.2 * k
            al = "left"
            if ang > 90.0 + 1e-6 or ang <= -90.0 + 1e-6:
                ang, al = ang + 180.0, "right"
            ang = (ang + 180.0) % 360.0 - 180.0
            a = math.radians(ang)
            far = far - np.array([-math.sin(a), math.cos(a)]) * 0.35 * DIM_TEXT * k
            out.append(Ent("text", "DIMENSIONS", (tuple(far),), text=self.text, h=DIM_TEXT * k, align=al, angle=ang,
                           name=self.name))
            return out
        ang = math.degrees(math.atan2(u[1], u[0]))
        if ang > 90.0 + 1e-6 or ang <= -90.0 + 1e-6:          # always readable: from below or from the right
            ang += 180.0
        ang = (ang + 180.0) % 360.0 - 180.0
        mid = (q1 + q2) / 2.0
        a = math.radians(ang)
        up = np.array([-math.sin(a), math.cos(a)])
        tp = mid + up * 0.8 * k
        out.append(Ent("text", "DIMENSIONS", (tuple(tp),), text=self.text, h=DIM_TEXT * k, align="center", angle=ang,
                       name=self.name))
        return out


@dataclass
class Drawing:
    view: str                          # "plan" | "side"
    title: str
    ents: list = field(default_factory=list)
    dims: list = field(default_factory=list)
    scale: int = 100                   # 1:scale on paper
    box: tuple = (200.0, 150.0)        # the paper box (mm) the scale was picked for
    origin: tuple = (0.0, 0.0)         # world x-y of the drawing's 0, 0 (plan: the slew axis)
    measures: dict = field(default_factory=dict)
    units: object = "m"                # task 0536k: the texts' units (``sheet_units``) – the DXF's unit and scale bar

    def entities(self) -> list:
        """Every entity, the dimensions as lines and text."""
        out = list(self.ents)
        for d in self.dims:
            out += d.entities(self.scale)
        return out

    def bounds(self, texts: bool = True):
        pts = []
        for e in self.entities():
            if e.kind in ("circle", "arc"):
                c = e.pts[0]
                pts += [(c[0] - e.r, c[1] - e.r), (c[0] + e.r, c[1] + e.r)]
            elif e.kind == "text":
                if texts:
                    w = 0.55 * e.h * len(e.text)
                    x0 = {"left": 0.0, "center": -w / 2.0, "right": -w}.get(e.align, 0.0)
                    a = math.radians(e.angle)
                    u, v = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
                    c = np.asarray(e.pts[0], float)
                    pts += [tuple(c + u * x + v * y) for x in (x0, x0 + w) for y in (-0.3 * e.h, 1.1 * e.h)]
            else:
                pts += list(e.pts)
        if not pts:
            return np.zeros(2), np.ones(2)
        a = np.asarray(pts, float)
        return a.min(axis=0), a.max(axis=0)

    def find(self, name: str) -> list:
        return [e for e in self.ents if e.name == name]

    def dim(self, name: str):
        return next((d for d in self.dims if d.name == name), None)


# ---------------------------------------------------------------------------------------------------------------------
# helpers

# the plan's own unit before task 0536k (``fr_plan_length`` "mm"): Metric with its lengths in millimetres
MM_PLAN = U.Choice(U.METRIC.copy(name="Metric (plan in mm)", units={**U.METRIC.units, "distance": "mm"}), decimal=".")

# a DXF's length unit (task 0536k): Sizes key -> (drawing units per metre, $INSUNITS, $MEASUREMENT, word)
DXF_UNITS = {"mm": (1000.0, 4, 1, "mm"), "cm": (100.0, 5, 1, "cm"), "m": (1.0, 6, 1, "m"), "um": (1e6, 13, 1, "um"),
             "in": (1.0 / U.IN, 1, 0, "in"), "ft_in": (1.0 / U.IN, 1, 0, "in"), "ft": (1.0 / U.FT, 2, 0, "ft")}


def sheet_units(units) -> U.Choice:
    """The choice a sheet's texts are written in: ``units`` itself, or the old "mm" / "m" as a Metric choice."""
    if isinstance(units, U.Choice):
        return units
    return MM_PLAN if units == "mm" else U.METRIC_CHOICE


def _old_metric(ch: U.Choice) -> bool:
    """The choice writes lengths as the sheet always did (a point, the unit's own decimals)."""
    return not ch.plain and ch.sign == "." and "distance" not in ch.preset.decimals


def length_text(m: float | None, units="m") -> str:
    """A length as the project shows it: "12.35 m" or "12 350 mm" – or in the output units' Distances ("40.5 ft")."""
    if m is None or not math.isfinite(m):
        return "–"
    ch = sheet_units(units)
    key = ch.unit("distance").key
    if key == "mm" and _old_metric(ch):
        v = int(round(m * 1000.0))
        s = f"{abs(v):,}".replace(",", " ")
        return f"{'-' if v < 0 else ''}{s} mm"
    if key == "m" and _old_metric(ch):
        return f"{m:.2f} m"
    return U.show(m, "distance", choice=ch)


def force_text(kn: float | None, units="m") -> str:
    """A force written "220 kN" before task 0536k (a pad's reaction)."""
    return "–" if kn is None else UT.kn(kn, 0, choice=sheet_units(units))


def pressure_text(kpa: float | None, units="m") -> str:
    """A ground pressure written "121 kPa" before task 0536k."""
    return "–" if kpa is None else UT.kpa(kpa, 0, choice=sheet_units(units))


def mass_text(tonnes: float | None, units="m", decimals=2) -> str:
    """A mass written "12.35 t" before task 0536k."""
    return "–" if tonnes is None or not math.isfinite(tonnes) else UT.t(tonnes, decimals, choice=sheet_units(units))


def legend(units) -> str:
    """The sheet's unit line: "Lengths in m · masses in t · forces in kN · ground pressure in kPa"."""
    ch = sheet_units(units)
    w = {k: ch.unit(k).word for k in ("distance", "mass", "force", "pressure")}
    if ch.unit("distance").key == "ft_in":
        w["distance"] = "ft + in"
    return (f"Lengths in {w['distance']} · masses in {w['mass']} · forces in {w['force']} · "
            f"ground pressure in {w['pressure']}")


def dxf_unit(units) -> tuple:
    """(drawing units per metre, $INSUNITS, $MEASUREMENT, word) of a sheet's DXF: its Sizes unit."""
    return DXF_UNITS.get(sheet_units(units).unit("size").key, DXF_UNITS["mm"])


def outline(points2d) -> list:
    """The convex outline of 2-D points, counter-clockwise: the furthest point in ``DIRECTIONS`` directions, then their
    hull (exact for an outline whose corners turn by 0.25° or more; else a fraction of a mm inside it on a 60 m boom).
    Points that are not numbers are left out."""
    p = np.asarray(points2d, float).reshape(-1, 2)
    p = p[np.isfinite(p).all(axis=1)]
    if len(p) == 0:
        return []
    if len(p) > DIRECTIONS:                          # task 0661: a direction per row – its furthest point read in one
        a = np.linspace(0.0, 2.0 * math.pi, DIRECTIONS, endpoint=False)   # pass (the same points, ~20 x faster)
        d = np.stack([np.cos(a), np.sin(a)], axis=1)
        step = max(1, (1 << 22) // len(p))
        idx = np.concatenate([np.argmax(d[i:i + step] @ p.T, axis=1) for i in range(0, DIRECTIONS, step)])
        p = p[np.unique(idx)]
    pts = sorted({(float(x), float(y)) for x, y in p})
    if len(pts) <= 2:
        return pts

    def cross(o, a_, b):
        return (a_[0] - o[0]) * (b[1] - o[1]) - (a_[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for q in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], q) <= 0:
            lower.pop()
        lower.append(q)
    for q in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], q) <= 0:
            upper.pop()
        upper.append(q)
    return lower[:-1] + upper[:-1]


def _centre(corners) -> np.ndarray:
    return np.mean(np.asarray(corners, float), axis=0)


def _sizes(corners) -> tuple:
    c = np.asarray(corners, float)
    a = float(np.linalg.norm(c[1] - c[0]))
    b = float(np.linalg.norm(c[2] - c[1])) if len(c) > 2 else 0.0
    return a, b


def heading_of(step: Step) -> np.ndarray:
    """The boom's heading on the ground (unit x, y): given, else slew axis -> hook, else the boom's furthest point."""
    if step.heading is not None:
        h = np.asarray(step.heading, float)[:2]
        if np.linalg.norm(h) > 1e-9:
            return h / np.linalg.norm(h)
    s = np.asarray(step.slew, float)[:2]
    d = np.asarray(step.hook, float)[:2] - s
    if np.linalg.norm(d) > 1e-6:
        return d / np.linalg.norm(d)
    for g in step.groups:
        if g.kind in TIP_KINDS and len(g.points):
            q = np.asarray(g.points, float)[:, :2] - s
            far = q[np.argmax(np.linalg.norm(q, axis=1))]
            if np.linalg.norm(far) > 1e-6:
                return far / np.linalg.norm(far)
    return np.array([1.0, 0.0])


def _pts(g) -> np.ndarray:
    p = np.asarray(g.points, float).reshape(-1, 3)
    return p[np.isfinite(p).all(axis=1)]                # a broken point (NaN) is left out


def _layer(kind: str) -> str:
    if kind in LOAD_KINDS:
        return "LOAD"
    if kind == "obstacle":
        return "OBSTACLES"
    return "CRANE"


SHORT = {"front left": "FL", "front right": "FR", "rear left": "RL", "rear right": "RR"}


# ---------------------------------------------------------------------------------------------------------------------
# what is measured

def measures(step: Step) -> dict:
    """Every number the views measure (m, kN, kPa): radius, hook / tip height, tail swing, outrigger spread or track
    gauge / length, the pads, crane use, the clearance to the nearest obstacle."""
    s = np.asarray(step.slew, float)[:2]
    hook = np.asarray(step.hook, float)
    out: dict = {"title": step.title, "frame": step.frame}
    out["radius"] = float(np.linalg.norm(hook[:2] - s))
    out["hook_height"] = float(hook[2] - step.ground)
    tip = [_pts(g) for g in step.groups if g.kind in TIP_KINDS and len(g.points)]
    if not tip:
        tip = [_pts(g) for g in step.groups if g.kind in CRANE_KINDS and len(g.points)]
    if tip:
        allp = np.vstack(tip)
        k = int(np.argmax(allp[:, 2]))
        out["tip_height"] = float(allp[k, 2] - step.ground)
        out["tip_point"] = tuple(map(float, allp[k]))
    else:
        out["tip_height"], out["tip_point"] = None, None
    tail = [_pts(g) for g in step.groups if g.kind in TAIL_KINDS and len(g.points)]
    if tail:
        q = np.vstack(tail)[:, :2] - s
        r = np.linalg.norm(q, axis=1)
        k = int(np.argmax(r))
        out["tail_swing"] = float(r[k])
        out["tail_point"] = tuple(map(float, q[k] + s))
    else:
        out["tail_swing"], out["tail_point"] = None, None
    pads = []
    for p in step.pads:
        a, b = _sizes(p["corners"])
        f, pr = p.get("force"), p.get("pressure")
        pads.append({"name": p["name"], "kind": p.get("kind", "pad"), "centre": tuple(map(float, _centre(p["corners"]))),
                     "size": (round(a, 4), round(b, 4)), "force_kN": None if f is None else f / 1000.0,
                     "pressure_kPa": None if pr is None else pr / 1000.0, "use": p.get("use"),
                     "status": p.get("status", lifting.NOT_CHECKED), "lifted": bool(p.get("lifted"))})
    out["pads"] = pads
    by = {p["name"]: p for p in pads}
    out["spread_long"] = out["spread_trans"] = out["track_gauge"] = out["track_length"] = None
    out["spread_long_right"] = out["spread_trans_rear"] = None
    if all(n in by for n in ("front left", "front right", "rear left")):
        fl, fr, rl = (np.asarray(by[n]["centre"]) for n in ("front left", "front right", "rear left"))
        out["spread_long"] = float(np.linalg.norm(fl - rl))
        out["spread_trans"] = float(np.linalg.norm(fl - fr))
        if "rear right" in by:                          # outriggers not all out alike: the other two sides too
            rr = np.asarray(by["rear right"]["centre"])
            out["spread_long_right"] = float(np.linalg.norm(fr - rr))
            out["spread_trans_rear"] = float(np.linalg.norm(rl - rr))
    tracks = [p for p in pads if p["kind"] == "track"]
    if tracks:
        left = [p for p in tracks if p["name"].startswith("left")]
        right = [p for p in tracks if p["name"].startswith("right")]
        if left and right:
            cl = np.mean([p["centre"] for p in left], axis=0)
            cr = np.mean([p["centre"] for p in right], axis=0)
            out["track_gauge"] = float(np.linalg.norm(cl - cr))
            ends = np.asarray([c for p in left for c in step.pads[pads.index(p)]["corners"]], float)
            ax = cl - cr
            ax = np.array([-ax[1], ax[0]]) / max(np.linalg.norm(ax), 1e-12)
            t = ends @ ax
            out["track_length"] = float(t.max() - t.min())
    ro = step.readout or {}
    out["use"] = ro.get("use")
    out["status"] = ro.get("status", lifting.NOT_CHECKED)
    out["capacity_t"] = None if ro.get("capacity") is None else lifting.tonnes(ro["capacity"])
    out["gross_t"] = None if ro.get("gross") is None else lifting.tonnes(ro["gross"])
    out["boom"] = ro.get("boom")
    out["boom_angle"] = ro.get("boom_angle")
    n = step.nearest
    if n and n.get("distance") is not None and math.isfinite(n["distance"]) and n["distance"] < 1e8:
        out["clearance"] = float(n["distance"])
        out["nearest"] = n.get("obstacle", "")
    else:
        out["clearance"], out["nearest"] = None, ""
    out["required"] = step.required
    out["searched"] = step.searched
    out["kind"] = step.kind
    out["chart"] = ro.get("chart")
    out["row"] = ro.get("row")
    return out


# ---------------------------------------------------------------------------------------------------------------------
# the views

def _fit_scale(extent: np.ndarray, box) -> int:
    room = np.maximum(np.asarray(box, float) - 2 * MARGIN, 1.0)
    need = float(np.max(np.asarray(extent, float) * 1000.0 / room))
    return next((s for s in SCALES if s >= need * (1 - 1e-9)), SCALES[-1])


def _settle(make, box, units: str) -> Drawing:
    """Build a drawing at a guessed scale, then again at the scale its extent needs on ``box`` – the texts and the
    dimension rows are sized by the scale, so twice more at most."""
    scale = 100
    dr = None
    for _ in range(4):
        dr = make(scale)
        lo, hi = dr.bounds()
        s = _fit_scale(hi - lo, box)
        if s == scale:
            break
        scale = s
    dr.box = tuple(box)
    dr.units = units
    return dr


def plan_view(step: Step, box=(200.0, 150.0), units: str = "m") -> Drawing:
    """The plan view of ``step``, its scale picked for a paper box ``box`` (mm)."""
    return _settle(lambda sc: _plan(step, sc, units), box, units)


def side_view(step: Step, box=(200.0, 150.0), units: str = "m") -> Drawing:
    """The side view of ``step`` in the boom's plane, its scale picked for a paper box ``box`` (mm)."""
    return _settle(lambda sc: _side(step, sc, units), box, units)


def _box(e: Ent) -> tuple:
    """A text's box (x0, y0, x1, y1) in the drawing's metres, from its height and length (about 0.55 h a letter)."""
    x, y = e.pts[0]
    w = 0.55 * e.h * len(e.text)
    x0 = x - w / 2.0 if e.align == "center" else x - w if e.align == "right" else x
    return x0, y, x0 + w, y + e.h


def declutter(ents: list) -> None:
    """Labels that would sit on each other are moved up or down by a line each until they stand apart (0483 B7 row 6:
    the plan view's labels overlapped). The first label of a place keeps its spot; the order is the drawing order."""
    placed: list = []
    for e in ents:
        if e.kind != "text" or not e.pts or not e.text:
            continue
        x, y = e.pts[0]
        for step in [0.0] + [d * i * 1.25 * e.h for i in range(1, 9) for d in (1.0, -1.0)]:
            e.pts = ((x, y + step),) + tuple(e.pts[1:])
            x0, y0, x1, y1 = _box(e)
            if not any(x0 < b[2] and b[0] < x1 and y0 < b[3] and b[1] < y1 for b in placed):
                break
        placed.append(_box(e))


def _plan(step: Step, scale: int, units: str) -> Drawing:
    k = scale / 1000.0
    s = np.asarray(step.slew, float)[:2]
    m = measures(step)
    dr = Drawing("plan", f"{step.title} – plan view", scale=scale, origin=tuple(map(float, s)), measures=m)
    E = dr.ents

    def xy(p):
        return tuple(map(float, np.asarray(p, float)[:2] - s))

    near_name = (step.nearest or {}).get("obstacle")
    labelled = set()
    window = _window(step, s)
    round_it = {c.name for c in step.surround}
    for c in step.surround:                              # the quay's edge: its wall, cut a little below the ground
        if c.role == "ground" and c.name == A.QUAY:
            lines = [_clipped(xy(a), xy(b), *window)
                     for a, b in A.section(c.tris, (0.0, 0.0, step.ground - EDGE_DOWN), (0.0, 0.0, 1.0))]
            lines = [ln for ln in lines if ln]
            E += [Ent("line", "OBSTACLES", ln, name="quay edge") for ln in lines]
            if lines:
                far = max((p for ln in lines for p in ln), key=lambda p: (round(p[0], 1), p[1]))
                E.append(Ent("text", "OBSTACLES", ((far[0] - 1.0 * k, far[1] + 0.8 * k),), text="Quay edge", h=TEXT * k,
                             align="right", name="quay edge"))
    for g in step.obstacles:
        if getattr(g, "seen", None) is None:                 # it stands still: worked out once for every step
            g.seen = outline(_pts(g)[:, :2])
        o = [(x - float(s[0]), y - float(s[1])) for x, y in g.seen]
        if g.name in round_it:                               # the ship and the hall run on past the lift
            o = _between(_between(o, *window[0]), *window[1], axis=1)
        if len(o) >= 3:
            over = float(_pts(g)[:, 2].min()) > step.ground + OVERHEAD          # a roof: its outline only
            E.append(Ent("poly", "OBSTACLES", tuple(o), fill=not over and g.name != A.HULL, name=f"obstacle {g.name}"))
            span = np.ptp(np.asarray(o), axis=0)
            big = min(span) > 3 * TEXT * k and max(span) > 0.5 * TEXT * k * len(g.name)
            if g.name in labelled or not (g.name == near_name or big) or len(labelled) >= LABELS:
                continue                                 # small parts unnamed: their names would cover each other
            labelled.add(g.name)
            c = np.mean(np.asarray(o), axis=0)
            E.append(Ent("text", "OBSTACLES", (tuple(c),), text=g.name, h=TEXT * k, align="center",
                         name=f"obstacle {g.name}"))
    if len(step.zone) >= 3:
        z = [xy(p) for p in step.zone]
        E.append(Ent("poly", "ZONE", tuple(z), ltype="DASHED", name="exclusion zone"))
        top = max(z, key=lambda p: p[1])
        E.append(Ent("text", "ZONE", ((top[0], top[1] + 1.2 * k),), text="Exclusion zone", h=TEXT * k, align="center",
                     name="exclusion zone"))
    E += _sectors(step, m["radius"], xy, k)
    for r, st in step.rings:
        E.append(Ent("circle", "PATH", ((0.0, 0.0),), r=float(r), status=st, name=f"reach {st}"))
        E.append(Ent("text", "PATH", ((float(r) * 0.7071 + 1.0 * k, float(r) * 0.7071 + 1.0 * k),),
                     text=f"reach {length_text(float(r), units)}", h=TEXT * k, status=st, name=f"reach {st}"))
    for p in step.pads:
        c = [xy(q) for q in p["corners"]]
        E.append(Ent("poly", "PADS", tuple(c), status=p.get("status", lifting.NOT_CHECKED), fill=True,
                     name=f"pad {p['name']}"))
    order = {kd: i for i, kd in enumerate(CRANE_KINDS + LOAD_KINDS)}
    for g in sorted(step.groups, key=lambda g: order.get(g.kind, 99)):
        o = outline(_pts(g)[:, :2] - s)
        if len(o) >= 3:
            E.append(Ent("poly", _layer(g.kind), tuple(o), name=g.kind if g.kind in TIP_KINDS + LOAD_KINDS
                         else f"{g.kind} {g.name}"))
    if len(step.path) >= 2:
        E.append(Ent("line", "PATH", tuple(xy(p) for p in step.path), name="hook path"))
        for p, lab in ((step.path[0], "pick"), (step.path[-1], "set-down")):
            q = xy(p)
            E.append(Ent("circle", "PATH", (q,), r=0.8 * k, name=lab))
            E.append(Ent("text", "PATH", ((q[0] + 1.5 * k, q[1] - 0.7 * k),), text=lab, h=TEXT * k, name=lab))
    hk = xy(step.hook)
    E.append(Ent("circle", "LOAD", (hk,), r=1.0 * k, name="hook"))
    E.append(Ent("line", "NOTES", ((-3 * k, 0.0), (3 * k, 0.0)), name="slew axis"))
    E.append(Ent("line", "NOTES", ((0.0, -3 * k), (0.0, 3 * k)), name="slew axis"))
    if m["tail_swing"]:
        E.append(Ent("circle", "CRANE", ((0.0, 0.0),), r=m["tail_swing"], ltype="DASHED", name="tail swing"))

    # dimensions
    h = heading_of(step)
    nrm = np.array([-h[1], h[0]])
    if m["radius"] > 1e-3:
        at = np.asarray(hk) / 2.0 + nrm * ROW * k
        dr.dims.append(Dim("radius", (0.0, 0.0), hk, tuple(at), m["radius"],
                           f"radius {length_text(m['radius'], units)}"))
    if m["tail_swing"]:
        tp = np.asarray(m["tail_point"]) - s
        dr.dims.append(Dim("tail swing", (0.0, 0.0), tuple(tp), (0.0, 0.0), m["tail_swing"],
                           f"tail swing R {length_text(m['tail_swing'], units)}", arrows=1))
    pads = {p["name"]: p for p in m["pads"]}
    if m["spread_long"] is not None:
        mid = np.mean([np.asarray(p["centre"]) - s for p in m["pads"]], axis=0)
        fl, rl, fr = (np.asarray(pads[n]["centre"]) - s for n in ("front left", "rear left", "front right"))
        half = max(max(pads[n]["size"]) for n in ("front left", "rear left", "front right")) / 2.0
        out_l = (fl - fr) / max(np.linalg.norm(fl - fr), 1e-12)          # towards the left side
        out_f = (fl - rl) / max(np.linalg.norm(fl - rl), 1e-12)          # towards the front
        rr = (np.asarray(pads["rear right"]["centre"]) - s) if "rear right" in pads else rl + fr - fl
        long_pair, across_pair = (fl, rl), (fl, fr)
        if float(out_l @ h) > 1e-9 and "rear right" in pads:          # the boom points left: measure on the right
            out_l, long_pair = -out_l, (fr, rr)
        if float(out_f @ h) > 1e-9 and "rear right" in pads:          # the boom points forward: measure at the rear
            out_f, across_pair = -out_f, (rl, rr)
        for dname, (a_, b_), out in (("outrigger spread long", long_pair, out_l),
                                     ("outrigger spread across", across_pair, out_f)):
            v = float(np.linalg.norm(b_ - a_))
            dr.dims.append(Dim(dname, tuple(a_), tuple(b_), tuple((a_ + b_) / 2 + out * (half + ROW * k)), v,
                               f"spread {length_text(v, units)}"))
        for p in m["pads"]:
            c = np.asarray(p["centre"]) - s
            d = c - mid
            d = d / max(np.linalg.norm(d), 1e-12)
            q = c + d * (max(p["size"]) / 2.0 + 1.5 * k)
            al = "left" if d[0] >= 0 else "right"
            q = q + np.array([0.0, (0.2 if d[1] >= 0 else -1.0) * TEXT * k])
            E.append(Ent("text", "PADS", (tuple(map(float, q)),), text=pad_label(p, units), h=TEXT * k, align=al,
                         name=f"pad {p['name']}"))
    elif m["track_gauge"] is not None:
        left = [p for p in m["pads"] if p["name"].startswith("left")]
        right = [p for p in m["pads"] if p["name"].startswith("right")]
        cl = np.mean([p["centre"] for p in left], axis=0) - s
        cr = np.mean([p["centre"] for p in right], axis=0) - s
        across = (cl - cr) / max(np.linalg.norm(cl - cr), 1e-12)
        along = np.array([-across[1], across[0]])
        w = min(left[0]["size"])
        t = np.asarray([np.asarray(p["centre"]) - s for p in left]) @ along
        front = along * (t.max() + w / 2.0 + ROW * k)
        dr.dims.append(Dim("track gauge", tuple(cl), tuple(cr), tuple((cl + cr) / 2 + front), m["track_gauge"],
                           f"gauge {length_text(m['track_gauge'], units)}", along=tuple(across)))
        tc = np.asarray([np.asarray(q) - s for p in step.pads if p["name"].startswith("left")
                         for q in p["corners"]]) @ along
        a0, a1 = cl + along * (tc.min() - float(cl @ along)), cl + along * (tc.max() - float(cl @ along))
        dr.dims.append(Dim("track length", tuple(a0), tuple(a1), tuple(cl + across * (w / 2 + ROW * k)),
                           m["track_length"], f"track {length_text(m['track_length'], units)}", along=tuple(along)))
        worst = max(m["pads"], key=lambda p: p["pressure_kPa"] or 0.0)
        c = np.asarray(worst["centre"]) - s
        for i, line in enumerate(_pad_words(worst, units, track=True)):
            E.append(Ent("text", "PADS", ((float(c[0] + across[0] * (w / 2 + 2 * k)),
                                           float(c[1] + across[1] * (w / 2 + 2 * k) - i * TEXT * 1.4 * k)),),
                         text=line, h=TEXT * k, name=f"pad {worst['name']}"))
    n = step.nearest
    if m["clearance"] is not None and n.get("a") is not None:
        a = np.asarray(xy(n["a"]))
        b = np.asarray(xy(n["b"])) if n.get("b") is not None else a
        if np.linalg.norm(b - a) > 1e-6:
            dr.dims.append(Dim("clearance", tuple(a), tuple(b), tuple((a + b) / 2), m["clearance"],
                               _clear_text(m["clearance"], float(np.linalg.norm(b - a)), units)))
        else:
            E.append(Ent("circle", "DIMENSIONS", (tuple(a),), r=max(m["clearance"], 1.0 * k), ltype="DASHED",
                         name="clearance"))
            E.append(Ent("text", "DIMENSIONS", ((a[0] + 1.5 * k, a[1] + 1.5 * k),),
                         text=f"clear {length_text(m['clearance'], units)}", h=DIM_TEXT * k, name="clearance"))
    declutter(E)
    _north(dr, k)
    return dr


def _sectors(step: Step, radius: float, xy, k: float) -> list:
    """Where the boom may not point (task 0858e): outside the slew range, over each no-go area – drawn a little further out
    than the hook, each with its words."""
    out, d = [], step.sectors or {}
    if not d:
        return out
    c = np.asarray(xy(d["centre"]))
    least = max(1.15 * float(radius), 25.0 * k)
    rows = [(a["name"] or "No-go area", a) for a in d.get("areas") or ()]
    if d.get("range"):
        rows.append(("Outside the slew range", d["range"]))
    for word, a in rows:
        p = np.array([xy(q) for q in a["outline"]]) - c
        if len(p) < 3:
            continue
        r = float(np.linalg.norm(p, axis=1).max())
        p = c + p * (least / r)
        out.append(Ent("poly", "SECTORS", tuple(map(tuple, p.tolist())), ltype="DASHED", name=f"sector {word}"))
        far = p[np.linalg.norm(p - c, axis=1) > 0.99 * least]
        at = far[len(far) // 2]
        text = f"{word}: boom {UT.deg(a['first'])} to {UT.deg(a['last'])}" if a is not d.get("range") else \
            f"{word} ({UT.deg(a['first'])} to {UT.deg(a['last'])})"
        out.append(Ent("text", "SECTORS", ((float(at[0]), float(at[1]) + 0.8 * k),), text=text, h=TEXT * k,
                       align="left" if at[0] >= c[0] else "right", name=f"sector {word}"))
    return out


def _clear_text(d: float, seen: float, units: str) -> str:
    """The clearance's words: "(3D)" when the view shows the gap shorter than it is (it runs partly towards you)."""
    t = f"clear {length_text(d, units)}"
    return t + " (3D)" if abs(seen - d) > 0.02 * max(d, 1e-9) + 1e-4 else t


def pad_label(p: dict, units="m") -> str:
    """A pad's short label on the drawing: "FL 220 kN" (its size and pressure are in the sheet's table)."""
    name = SHORT.get(p["name"], p["name"])
    if p["lifted"] and not p["force_kN"]:
        return f"{name} lifted off"
    return f"{name} {force_text(p['force_kN'], units)}" if p["force_kN"] is not None else name


def _pad_words(p: dict, units: str, track: bool = False) -> list:
    a, b = p["size"]
    name = SHORT.get(p["name"], p["name"])
    head = (f"{name} {length_text(a, units)} x {length_text(b, units)}" if not track
            else f"{p['name']} (most loaded)")
    if p["lifted"] and p["force_kN"] in (None, 0.0):
        return [head, "lifted off"]
    tail = []
    if p["force_kN"] is not None:
        tail.append(force_text(p["force_kN"], units))
    if p["pressure_kPa"] is not None:
        tail.append(pressure_text(p["pressure_kPa"], units))
    if p["use"] is not None:
        tail.append(f"{p['use'] * 100:.0f} %")
    return [head, " · ".join(tail)] if tail else [head]


def _north(dr: Drawing, k: float) -> None:
    lo, hi = dr.bounds()
    x, y = float(hi[0]) + 6 * k, float(hi[1]) - 12 * k
    dr.ents += [Ent("line", "NOTES", ((x, y), (x, y + 9 * k)), name="north"),
                Ent("solid", "NOTES", ((x, y + 10 * k), (x - 1.5 * k, y + 6 * k), (x + 1.5 * k, y + 6 * k)), name="north"),
                Ent("text", "NOTES", ((x, y + 11 * k),), text="N", h=TITLE * k, align="center", name="north")]


def _window(step: Step, s) -> tuple:
    """((x low, high), (y low, high)) of the plan view: the crane, the load, its path, the rings, the zone and the
    clearance looked for round them – what stands round the lift is drawn as far as that."""
    pts = [_pts(g)[:, :2] - s for g in step.groups if len(_pts(g))]
    pts += [np.array([(-r, -r), (r, r)], float) for r, _st in step.rings]
    pts += [np.asarray(p, float).reshape(len(p), -1)[:, :2] - s for p in (step.zone, step.path) if len(p)]
    p = np.vstack(pts) if pts else np.zeros((1, 2))
    more = float(step.required or 0.0) + 2.0
    (x0, y0), (x1, y1) = p.min(axis=0) - more, p.max(axis=0) + more
    return (float(x0), float(x1)), (float(y0), float(y1))


def _clipped(a, b, xs: tuple, ys: tuple) -> tuple | None:
    """The part of the line a – b inside the box ``xs`` x ``ys``, None: none."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    t0, t1 = 0.0, 1.0
    for v0, v1, lo, hi in ((a[0], b[0], *xs), (a[1], b[1], *ys)):
        d = v1 - v0
        if abs(d) < 1e-12:
            if not lo <= v0 <= hi:
                return None
            continue
        q = sorted(((lo - v0) / d, (hi - v0) / d))
        t0, t1 = max(t0, q[0]), min(t1, q[1])
    return (tuple(map(float, a + (b - a) * t0)), tuple(map(float, a + (b - a) * t1))) if t1 > t0 else None


def _between(poly, lo: float, hi: float, axis: int = 0) -> list:
    """The part of a convex outline with x (``axis`` 1: y) from ``lo`` to ``hi``."""
    for keep, x in ((1.0, lo), (-1.0, hi)):
        out = []
        for a, b in zip(poly, poly[1:] + poly[:1]):
            da, db = keep * (a[axis] - x), keep * (b[axis] - x)
            if da >= 0:
                out.append(a)
            if (da < 0) != (db < 0):
                t = da / (da - db)
                out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        poly = out
    return poly


def _cuts(step: Step, s, h, g0: float, xs: tuple, bottom: float) -> list:
    """[(role, name, [((x, z), (x, z))])]: where the boom's upright plane cuts what stands round the lift, in the side
    view's own coordinates, between ``xs`` and above ``bottom``."""
    out = []
    for c in step.surround:
        seg = A.section(c.tris, (s[0], s[1], 0.0), (-h[1], h[0], 0.0))
        if not len(seg):
            continue
        p = np.stack([(seg[:, :, :2] - s) @ h, seg[:, :, 2] - g0], axis=2)
        lines = [ln for ln in (_clipped(a, b, xs, (bottom, np.inf)) for a, b in p) if ln]
        if lines:
            out.append((c.role, c.name, lines))
    return out


def _height(lines, x: float) -> float | None:
    """The highest ground at ``x`` of a section's lines, None where there is none."""
    z = [a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]) for a, b in lines
         if min(a[0], b[0]) <= x <= max(a[0], b[0]) and abs(b[0] - a[0]) > 1e-9]
    return max(z) if z else None


def _side(step: Step, scale: int, units: str) -> Drawing:
    k = scale / 1000.0
    s = np.asarray(step.slew, float)[:2]
    h = heading_of(step)
    g0 = float(step.ground)
    m = measures(step)
    dr = Drawing("side", f"{step.title} – side view", scale=scale, origin=tuple(map(float, s)), measures=m)
    E = dr.ents

    def sz(p):
        p = np.asarray(p, float).reshape(-1, 3)
        return np.stack([(p[:, :2] - s) @ h, p[:, 2] - g0], axis=1)

    allx, low = [0.0], 0.0
    for g in step.groups:
        q = sz(_pts(g))
        if len(q):
            allx += [float(q[:, 0].min()), float(q[:, 0].max())]
            low = min(low, float(q[:, 1].min()))
    room = float(step.required or 0.0) + 2.0
    span = (min(allx) - room, max(allx) + room)              # a rail as long as the ship: the piece beside the lift
    near_name = (step.nearest or {}).get("obstacle")
    for g in step.obstacles:
        if g.name != near_name:
            continue
        o = _between(outline(sz(_pts(g))), *span)
        if len(o) >= 3:
            E.append(Ent("poly", "OBSTACLES", tuple(o), fill=True, name=f"obstacle {g.name}"))
            c = np.mean(np.asarray(o), axis=0)
            E.append(Ent("text", "OBSTACLES", (tuple(c),), text=g.name, h=TEXT * k, align="center",
                         name=f"obstacle {g.name}"))
            allx += [p[0] for p in o]
    order = {kd: i for i, kd in enumerate(CRANE_KINDS + LOAD_KINDS)}
    for g in sorted(step.groups, key=lambda g: order.get(g.kind, 99)):
        o = outline(sz(_pts(g)))
        if len(o) >= 3:
            E.append(Ent("poly", _layer(g.kind), tuple(o), name=g.kind if g.kind in TIP_KINDS + LOAD_KINDS
                         else f"{g.kind} {g.name}"))
            allx += [p[0] for p in o]
    hk = tuple(map(float, sz(step.hook)[0]))
    if step.sheave is not None:
        E.append(Ent("line", "LOAD", (tuple(map(float, sz(step.sheave)[0])), hk), name="hoist rope"))
    E.append(Ent("circle", "LOAD", (hk,), r=1.0 * k, name="hook"))
    lo_x, hi_x = min(allx) - 8 * k, max(allx) + 8 * k
    cuts = _cuts(step, s, h, g0, (lo_x, hi_x), low - DEPTH)
    ground = [ln for role, _n, lines in cuts if role == "ground" for ln in lines]
    known = any(c.role == "ground" or c.name.startswith(A.DECK) for c in step.surround)      # else flat ground
    for role, name, lines in cuts:                           # the quay, the ship, the deck under the load, where the boom
        E += [Ent("line", "NOTES" if role == "ground" else "OBSTACLES", ln,          # points: task 0852l
                  name="ground" if role == "ground" else f"section {name}") for ln in lines]
    if not known:
        E.append(Ent("line", "NOTES", ((lo_x, 0.0), (hi_x, 0.0)), name="ground"))
    for i in range(int((hi_x - lo_x) / (4 * k))):            # hatch under the ground line
        x = lo_x + (i + 0.5) * 4 * k
        z = _height(ground, x) if known else 0.0
        if z is not None:
            E.append(Ent("line", "NOTES", ((x, z), (x - 2 * k, z - 2 * k)), name="ground"))
    top = max([m["tip_height"] or 0.0, hk[1]]) + 6 * k
    E.append(Ent("line", "NOTES", ((0.0, -4 * k), (0.0, top)), ltype="CENTER", name="slew axis"))

    # dimensions
    if abs(hk[0]) > 1e-3:
        dr.dims.append(Dim("radius", (0.0, 0.0), (hk[0], 0.0), (0.0, -ROW * k - 2 * k), m["radius"],
                           f"radius {length_text(m['radius'], units)}", along=(1.0, 0.0)))
    tipx = float(sz(m["tip_point"])[0][0]) if m["tip_point"] is not None else hk[0]
    right = 1.0 if (hk[0] >= 0) else -1.0
    edge = (max(allx) if right > 0 else min(allx))
    dr.dims.append(Dim("hook height", (hk[0], 0.0), hk, (edge + right * ROW * k, 0.0), m["hook_height"],
                       f"hook {length_text(m['hook_height'], units)}", along=(0.0, 1.0)))
    if m["tip_height"] is not None:
        dr.dims.append(Dim("tip height", (tipx, 0.0), (tipx, m["tip_height"]), (edge + right * 2 * ROW * k, 0.0),
                           m["tip_height"], f"tip {length_text(m['tip_height'], units)}", along=(0.0, 1.0)))
    n = step.nearest
    if m["clearance"] is not None and n.get("a") is not None:
        a = sz(n["a"])[0]
        b = sz(n["b"])[0] if n.get("b") is not None else a
        if np.linalg.norm(b - a) > 1e-6:
            dr.dims.append(Dim("clearance", tuple(map(float, a)), tuple(map(float, b)), tuple(map(float, (a + b) / 2)),
                               m["clearance"], _clear_text(m["clearance"], float(np.linalg.norm(b - a)), units)))
    return dr


# ---------------------------------------------------------------------------------------------------------------------
# DXF

def to_dxf(drawing: Drawing, title: str = "") -> str:
    """The drawing as a DXF file (R12, the drawing's 0, 0 at the DXF's origin): one layer per kind. Its coordinates are
    in the units' Sizes unit (mm for Metric and the old "mm" / "m"; task 0536k), and its header says which."""
    f, insunits, measurement, word = dxf_unit(drawing.units)     # m -> the drawing's unit
    w = D.Writer({ly: (ACI[ly], "CONTINUOUS") for ly in LAYERS}, ltscale=drawing.scale * f / 1000.0,
                 insunits=insunits, measurement=measurement)
    for e in drawing.entities():
        col = STATUS_ACI.get(e.status) if e.status else None
        lt = e.ltype or None
        pts = [(x * f, y * f) for x, y in e.pts]
        if e.kind == "line":
            if len(pts) == 2:
                w.line(pts[0], pts[1], e.layer, col, lt)
            else:
                w.polyline(pts, False, e.layer, col, lt)
        elif e.kind == "poly":
            w.polyline(pts, True, e.layer, col, lt)
        elif e.kind == "circle":
            w.circle(pts[0], e.r * f, e.layer, col, lt)
        elif e.kind == "arc":
            w.arc(pts[0], e.r * f, e.a0, e.a1, e.layer, col, lt)
        elif e.kind == "text":
            w.text(pts[0], e.text, e.h * f, e.layer, e.align, e.angle, col)
        elif e.kind == "solid":
            w.solid(pts, e.layer, col)
    lo, hi = drawing.bounds()
    k = drawing.scale / 1000.0
    for i, line in enumerate(t for t in (title or drawing.title, f"1:{drawing.scale} on paper, lengths in {word}") if t):
        w.text((lo[0] * f, (hi[1] + (2.6 - i * 1.6) * TITLE * k) * f), line, TITLE * k * f, "NOTES")
    return w.text_file()


# ---------------------------------------------------------------------------------------------------------------------
# on a PDF page

def _light(rgb, t: float = 0.55) -> tuple:
    return tuple(1.0 - (1.0 - c) * (1.0 - t) for c in rgb)


def draw_pdf(page, drawing: Drawing, box, scale_bar: bool = True) -> tuple:
    """Draw ``drawing`` at its scale, centred in ``box`` (x, y, w, h mm) of a ``core.pdf.Page``; a scale bar and
    "1:N" under it. Returns the function that puts a drawing point on the page."""
    x0, y0, bw, bh = box
    lo, hi = drawing.bounds()
    f = 1000.0 / drawing.scale                     # drawing m -> paper mm
    cx = x0 + bw / 2.0 - (lo[0] + hi[0]) / 2.0 * f
    cy = y0 + bh / 2.0 - (lo[1] + hi[1]) / 2.0 * f

    def to(p):
        return (cx + float(p[0]) * f, cy + float(p[1]) * f)

    dash = {"DASHED": (2.5, 1.2), "CENTER": (6.0, 1.0, 1.0, 1.0)}
    ents = drawing.entities()
    for e in ents:                                 # fills first, so every line stays on top
        if e.kind == "poly" and e.fill:
            base = STATUS_RGB.get(e.status) if e.status else RGB[e.layer]
            page.path([to(p) for p in e.pts], closed=True, stroke=None, fill=_light(base, 0.55 if e.status else 0.8))
    for e in ents:
        col = STATUS_RGB.get(e.status) if e.status and e.kind != "poly" else RGB[e.layer]
        width = 0.35 if e.layer in ("CRANE", "LOAD", "ZONE") else (0.18 if e.layer in ("DIMENSIONS", "NOTES") else 0.25)
        if e.kind in ("line", "poly"):
            page.path([to(p) for p in e.pts], closed=e.kind == "poly", stroke=col, width=width,
                      dash=dash.get(e.ltype))
        elif e.kind == "circle":
            page.circle(to(e.pts[0]), e.r * f, stroke=col, width=width, dash=dash.get(e.ltype))
        elif e.kind == "arc":
            page.arc(to(e.pts[0]), e.r * f, e.a0, e.a1, stroke=col, width=width, dash=dash.get(e.ltype))
        elif e.kind == "solid":
            page.path([to(p) for p in e.pts], closed=True, stroke=None, fill=col)
        elif e.kind == "text":
            from . import pdf
            x, y = to(e.pts[0])
            page.text(x, y, e.text, e.h * f * pdf.MM, align=e.align, angle=e.angle, colour=col)
    if scale_bar:
        from . import lifting_zones as Z
        ch = sheet_units(drawing.units)
        du = ch.unit("distance")
        if du.key in ("m", "mm", "km"):            # the bar in metres, as it always was
            bar = Z.nice(bw * 0.3 / f)            # m, about a third of the box wide
            words = length_text(bar, "m").replace(".00", "")
        else:                                      # feet: a round number of feet
            per = 1.0 / U.FT
            bar = Z.nice(bw * 0.3 / f * per) / per
            words = U.show(bar, "distance", unit="ft", choice=ch, trim=True)
        bx, by = x0 + 2.0, y0 + 2.5
        n = 4
        for i in range(n):
            page.rect(bx + i * bar * f / n, by, bar * f / n, 1.2, stroke=(0, 0, 0), width=0.15,
                      fill=(0, 0, 0) if i % 2 == 0 else (1, 1, 1))
        page.text(bx, by + 2.2, "0", 6.0)
        page.text(bx + bar * f, by + 2.2, words, 6.0, align="center")
        page.text(bx + bar * f + 6.0, by + 0.1, f"1:{drawing.scale}", 7.0, bold=True)
    return to


# ---------------------------------------------------------------------------------------------------------------------
# task 0612: a multi-crane lift at one event – two or three cranes, the load on all their hooks

@dataclass
class MultiStep:
    """One moment of a multi-crane lift (an event of the master slider), world metres (z up): one ``Step`` per crane
    (its title = the crane's name; its groups the crane's own parts, its hook, sheave, slew and ground), the load's
    and its rigging's outlines, the legs from each hook to its lift points, and each crane's centre lines (boom, rope,
    hook block – ``core.lifting_multi.Crane.segments``) the distance between the cranes is measured on."""

    title: str = "Event"
    at: float = 0.0                                   # the slider %
    cranes: list = field(default_factory=list)        # [Step] one per crane
    load: list = field(default_factory=list)          # [Group] kind "load" / "rigging"
    legs: list = field(default_factory=list)          # [(crane, top (x, y, z), bottom (x, y, z))]
    segments: dict = field(default_factory=dict)      # {crane: [(part, p (x, y, z), q (x, y, z))]}


def _closest(p1, q1, p2, q2) -> tuple:
    """The two nearest points of segments p1-q1 and p2-q2 (3-D) and their distance."""
    p1, q1, p2, q2 = (np.asarray(x, float) for x in (p1, q1, p2, q2))
    d1, d2, r = q1 - p1, q2 - p2, p1 - p2
    a, e, f = float(d1 @ d1), float(d2 @ d2), float(d2 @ r)
    if a < 1e-12 and e < 1e-12:
        s = t = 0.0
    elif a < 1e-12:
        s, t = 0.0, min(max(f / e, 0.0), 1.0)
    else:
        c = float(d1 @ r)
        if e < 1e-12:
            t, s = 0.0, min(max(-c / a, 0.0), 1.0)
        else:
            b = float(d1 @ d2)
            den = a * e - b * b
            s = min(max((b * f - c * e) / den, 0.0), 1.0) if den > 1e-12 else 0.0
            t = (b * s + f) / e
            if t < 0.0:
                t, s = 0.0, min(max(-c / a, 0.0), 1.0)
            elif t > 1.0:
                t, s = 1.0, min(max((b - c) / a, 0.0), 1.0)
    pa, pb = p1 + d1 * s, p2 + d2 * t
    return pa, pb, float(np.linalg.norm(pa - pb))


def multi_apart(ms: MultiStep) -> dict | None:
    """The least distance between two cranes' centre lines at ``ms``: {"m", "a", "b", "part_a", "part_b", "pa", "pb"}
    (the two nearest points, world m), or None with fewer than two cranes."""
    keys = list(ms.segments)
    best = None
    for i, ka in enumerate(keys):
        for kb in keys[i + 1:]:
            for na, p1, q1 in ms.segments[ka]:
                for nb, p2, q2 in ms.segments[kb]:
                    pa, pb, d = _closest(p1, q1, p2, q2)
                    if best is None or d < best["m"]:
                        best = {"m": d, "a": ka, "b": kb, "part_a": na, "part_b": nb, "pa": tuple(map(float, pa)),
                                "pb": tuple(map(float, pb))}
    return best


def multi_measures(ms: MultiStep) -> dict:
    """What a multi-crane drawing measures: per crane its radius and hook height (``measures``), the distance between
    the cranes."""
    return {"title": ms.title, "at": ms.at, "cranes": {s.title: measures(s) for s in ms.cranes},
            "apart": multi_apart(ms)}


def _multi_origin(ms: MultiStep) -> np.ndarray:
    return np.mean([np.asarray(s.slew, float)[:2] for s in ms.cranes], axis=0) if ms.cranes else np.zeros(2)


def _apart_words(ap: dict, units: str) -> str:
    return (f"{length_text(ap['m'], units)} between {ap['a']}'s {ap['part_a']} and {ap['b']}'s {ap['part_b']}")


def _multi_plan(ms: MultiStep, scale: int, units: str) -> Drawing:
    k = scale / 1000.0
    o = _multi_origin(ms)
    mm = multi_measures(ms)
    dr = Drawing("plan", f"{ms.title} – plan view", scale=scale, origin=tuple(map(float, o)), measures=mm)
    E = dr.ents

    def xy(p):
        return tuple(map(float, np.asarray(p, float)[:2] - o))

    order = {kd: i for i, kd in enumerate(CRANE_KINDS)}
    for st in ms.cranes:
        for g in sorted(st.groups, key=lambda g: order.get(g.kind, 99)):
            ol = outline(_pts(g)[:, :2] - o)
            if len(ol) >= 3:
                E.append(Ent("poly", "CRANE", tuple(ol), name=f"{st.title} {g.kind}"))
        s = xy(st.slew)
        E.append(Ent("line", "NOTES", ((s[0] - 3 * k, s[1]), (s[0] + 3 * k, s[1])), name=f"{st.title} slew axis"))
        E.append(Ent("line", "NOTES", ((s[0], s[1] - 3 * k), (s[0], s[1] + 3 * k)), name=f"{st.title} slew axis"))
        hk = xy(st.hook)
        E.append(Ent("circle", "LOAD", (hk,), r=1.0 * k, name=f"{st.title} hook"))
        d = np.asarray(hk) - np.asarray(s)
        L = float(np.linalg.norm(d))
        u = d / L if L > 1e-9 else np.array([1.0, 0.0])
        lab = np.asarray(s) - u * 4 * k
        E.append(Ent("text", "CRANE", (tuple(map(float, lab)),), text=st.title, h=TITLE * k, align="center",
                     name=f"{st.title} name"))
        m = mm["cranes"][st.title]
        if m["radius"] > 1e-3:
            nrm = np.array([-u[1], u[0]])
            dr.dims.append(Dim(f"{st.title} radius", s, hk, tuple(map(float, (np.asarray(s) + np.asarray(hk)) / 2
                                                                         + nrm * ROW * k)),
                               m["radius"], f"{st.title}: radius {length_text(m['radius'], units)}"))
    for g in ms.load:
        ol = outline(_pts(g)[:, :2] - o)
        if len(ol) >= 3:
            E.append(Ent("poly", "LOAD", tuple(ol), fill=g.kind == "load", name=g.kind))
    for crane, top, bot in ms.legs:
        E.append(Ent("line", "LOAD", (xy(top), xy(bot)), name=f"{crane} leg"))
    ap = mm["apart"]
    if ap is not None:
        a, b = np.asarray(xy(ap["pa"])), np.asarray(xy(ap["pb"]))
        if np.linalg.norm(b - a) > 1e-6:
            dr.dims.append(Dim("between the cranes", tuple(a), tuple(b), tuple((a + b) / 2), ap["m"],
                               f"apart {length_text(ap['m'], units)}"))
        else:
            E.append(Ent("circle", "DIMENSIONS", (tuple(a),), r=max(ap["m"], 1.0 * k), ltype="DASHED",
                         name="between the cranes"))
            E.append(Ent("text", "DIMENSIONS", ((a[0] + 1.5 * k, a[1] + 1.5 * k),), text="apart " +
                         _apart_words(ap, units), h=DIM_TEXT * k, name="between the cranes"))
    declutter(E)
    _north(dr, k)
    return dr


def multi_axis(ms: MultiStep) -> np.ndarray:
    """The side view's direction on the ground (unit x, y): from the first crane's slew axis to the second's (with
    one crane: its boom's heading)."""
    if len(ms.cranes) >= 2:
        d = np.asarray(ms.cranes[1].slew, float)[:2] - np.asarray(ms.cranes[0].slew, float)[:2]
        if np.linalg.norm(d) > 1e-6:
            return d / np.linalg.norm(d)
    return heading_of(ms.cranes[0]) if ms.cranes else np.array([1.0, 0.0])


def _multi_side(ms: MultiStep, scale: int, units: str) -> Drawing:
    k = scale / 1000.0
    o = _multi_origin(ms)
    h = multi_axis(ms)
    g0 = min(float(s.ground) for s in ms.cranes) if ms.cranes else 0.0
    mm = multi_measures(ms)
    dr = Drawing("side", f"{ms.title} – side view", scale=scale, origin=tuple(map(float, o)), measures=mm)
    E = dr.ents

    def sz(p):
        p = np.asarray(p, float).reshape(-1, 3)
        return np.stack([(p[:, :2] - o) @ h, p[:, 2] - g0], axis=1)

    allx = [0.0]
    order = {kd: i for i, kd in enumerate(CRANE_KINDS)}
    for st in ms.cranes:
        for g in sorted(st.groups, key=lambda g: order.get(g.kind, 99)):
            ol = outline(sz(_pts(g)))
            if len(ol) >= 3:
                E.append(Ent("poly", "CRANE", tuple(ol), name=f"{st.title} {g.kind}"))
                allx += [p[0] for p in ol]
        hk = tuple(map(float, sz(st.hook)[0]))
        if st.sheave is not None:
            E.append(Ent("line", "LOAD", (tuple(map(float, sz(st.sheave)[0])), hk), name=f"{st.title} hoist rope"))
        E.append(Ent("circle", "LOAD", (hk,), r=1.0 * k, name=f"{st.title} hook"))
        sx = float(sz((*np.asarray(st.slew, float)[:2], g0))[0][0])
        allx.append(sx)
        m = mm["cranes"][st.title]
        top = max([m["tip_height"] or 0.0, hk[1]]) + 6 * k
        E.append(Ent("line", "NOTES", ((sx, -4 * k), (sx, top)), ltype="CENTER", name=f"{st.title} slew axis"))
        E.append(Ent("text", "CRANE", ((sx, top + 1.0 * k),), text=st.title, h=TITLE * k, align="center",
                     name=f"{st.title} name"))
    for g in ms.load:
        ol = outline(sz(_pts(g)))
        if len(ol) >= 3:
            E.append(Ent("poly", "LOAD", tuple(ol), fill=g.kind == "load", name=g.kind))
            allx += [p[0] for p in ol]
    for crane, top, bot in ms.legs:
        E.append(Ent("line", "LOAD", (tuple(map(float, sz(top)[0])), tuple(map(float, sz(bot)[0]))),
                     name=f"{crane} leg"))
    lo_x, hi_x = min(allx) - 8 * k, max(allx) + 8 * k
    E.append(Ent("line", "NOTES", ((lo_x, 0.0), (hi_x, 0.0)), name="ground"))
    for i in range(int((hi_x - lo_x) / (4 * k))):
        x = lo_x + (i + 0.5) * 4 * k
        E.append(Ent("line", "NOTES", ((x, 0.0), (x - 2 * k, -2 * k)), name="ground"))
    for i, st in enumerate(ms.cranes):            # hook heights, the first crane's on the left, the others' on the right
        m = mm["cranes"][st.title]
        hk = sz(st.hook)[0]
        left = i == 0 and len(ms.cranes) > 1
        x = lo_x if left else hi_x + ROW * k * max(0, i - 1)
        dr.dims.append(Dim(f"{st.title} hook height", (float(hk[0]), 0.0), tuple(map(float, hk)), (x, 0.0),
                           m["hook_height"], f"{st.title}: hook {length_text(m['hook_height'], units)}",
                           along=(0.0, 1.0)))
    ap = mm["apart"]
    if ap is not None:
        a, b = sz(ap["pa"])[0], sz(ap["pb"])[0]
        if np.linalg.norm(b - a) > 1e-6:
            seen = float(np.linalg.norm(b - a))
            words = f"apart {length_text(ap['m'], units)}" + (" (3D)" if ap["m"] > seen * 1.02 + 1e-3 else "")
            dr.dims.append(Dim("between the cranes", tuple(map(float, a)), tuple(map(float, b)),
                               tuple(map(float, (a + b) / 2)), ap["m"], words))
    return dr


def multi_plan_view(ms: MultiStep, box=(200.0, 150.0), units: str = "m") -> Drawing:
    """The plan view of a multi-crane lift at one event: every crane, the load on its legs, each crane's radius and the
    distance between the cranes; its scale picked for a paper box ``box`` (mm)."""
    return _settle(lambda sc: _multi_plan(ms, sc, units), box, units)


def multi_side_view(ms: MultiStep, box=(200.0, 150.0), units: str = "m") -> Drawing:
    """The side view along the line between the first two cranes: their booms, ropes and hook heights, the load and
    the distance between the cranes ("(3D)" when the view shows it shorter than it is)."""
    return _settle(lambda sc: _multi_side(ms, sc, units), box, units)
