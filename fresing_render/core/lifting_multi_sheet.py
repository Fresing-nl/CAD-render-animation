"""The plan sheets of a multi-crane lift (task 0612, Lifting lane M4; study 0573 picks 5, 7, 12) – plain Python, no
Blender: ``core/pdf`` pages in the single sheet's family (``core/lifting_sheet``: its title block, tables and sign-off
boxes; ``core/lifting_drawing``: the views).

* **One sheet per crane** (pick 12): the crane's share of the load over the master slider 0–100 % (played solid, the
  plan's dashed) with the events as ticks and their names, its use of its chart against the **tandem limit** entered
  for it (red above it; "entered by <name>", pick 5 – none entered: "not entered" in red and the sheet says it cannot
  be signed), its rope off plumb against the limit entered, its worst moments (a table: the check, its worst value and
  limit, the moment %, the events before and after, the share, the use, the rope's angle, the distance to the other
  cranes) and the sign-off boxes.
* **One combined sheet**: the slider strip with the events under the user's names, every crane's share on one chart
  with the **band** where 10 cm of hook place moves more than 0.3 t (pick 7) shaded and its warning in words, the
  distance between the cranes over the slider with its minimum (and the distance entered), a table of the events
  (each crane's share and use there), the study's sentence on where the shares come from and who entered the limits,
  "A multi-crane lift is a planned, directed lift …" and **"Lift directed by: ____"**, the sign-off boxes.
* **The drawings per event** follow the combined sheet: the plan and side view of every crane, the load and its legs
  at that moment (``lifting_drawing.multi_plan_view`` / ``multi_side_view``).

The app computes; it never calls a lift safe, and it quotes no standard: the sentences are the app's own
(``core.lifting_multi.SHEET_*``) – task 0612 step 6, no source page could be read from the web session.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

import numpy as np

from . import lifting
from . import lifting_drawing as LD
from . import lifting_multi as MM
from . import lifting_path as P
from . import lifting_sheet as LS
from . import pdf
from . import units as U
from . import units_text as UT

CRANE_RGB = ((0.13, 0.25, 0.45), (0.0, 0.50, 0.50), (0.55, 0.22, 0.60))   # the cranes' curves (red is for "above")
RED = LS.RED_TEXT
BAND_RGB = (1.0, 0.91, 0.70)                     # the hand-over band (pick 7): light amber
AMBER_TEXT = (0.62, 0.40, 0.0)
GRID = (0.86, 0.86, 0.86)
NOT_LOOKED_AT = "Not checked here: the clearance to a ship, the quay or buildings."      # task 0852l: what is not looked at stands on the sheet
NOT_ENTERED = "not entered"
STILL_SEA = ("The curves, the events, the drawings and the other checks show the cranes and the load as on a still sea. Only the "
             "checks “The load at sea” and “Between the two sides” count the ship's motion.")                    # task 0936
CANNOT_SIGN = "This sheet cannot be signed: no tandem limit is entered for {crane}."


# ---------------------------------------------------------------------------------------------------------------------
# what the sheets show

@dataclass
class CraneSheet:
    """A crane of the lift as the sheets name it."""

    key: str
    words: str = ""                    # what it is: "AT-100 – boom 30.2 m, 8 falls"
    chart: str = ""                    # the chart line ("<chart> – boom …")
    limit: float | None = None         # the tandem limit entered (0.75 = 75 %), None = not entered
    limit_by: str = ""


@dataclass
class Data:
    """Everything the sheets print, worked out once (``gather``)."""

    info: LS.Info
    lift: str
    load: str
    mass_kg: float
    cranes: list                       # [CraneSheet]
    xs: list                           # slider % of the curves
    share: dict                        # {crane: [kg]} played
    plan_share: dict | None            # {crane: [kg]} by the plan (dashed)
    use: dict                          # {crane: [use of its chart 0–1, nan = not known]}
    angle: dict                        # {crane: [degrees off plumb]}
    apart: list                        # [m] the least distance between two cranes
    apart_between: list                # [words: which parts]
    plumb_limit: float | None = None
    plumb_by: str = ""
    apart_limit: float | None = None
    apart_by: str = ""
    events: list = field(default_factory=list)      # [(at %, name, id, text)]
    bands: list = field(default_factory=list)       # [(start %, end %, most kg, words)]
    worst: dict = field(default_factory=dict)       # {crane: [lifting_path.Row] in the table's order}
    at_worst: dict = field(default_factory=dict)    # {crane: {check id: {"share", "use", "angle", "apart"}}}
    problems: list = field(default_factory=list)
    notes: list = field(default_factory=list)
    words: list = field(default_factory=list)       # the study's sentences (``Lift.sheet_words``)
    moments: int = 0
    views: list = field(default_factory=list)       # [LD.MultiStep] one per event (the drawings)
    sea: bool = False                               # the lift moves in the sea: ``STILL_SEA`` stands on every sheet

    def crane(self, key: str) -> CraneSheet:
        return next(c for c in self.cranes if c.key == key)


def _use_of(m, k) -> float:
    r = m.row(k, "C1")
    return float(r.use) if r is not None and r.use is not None else float("nan")


def gather(lift: MM.Lift, info: LS.Info, cranes: list | None = None, n: int | None = None, *, hook_room=None) -> Data:
    """The sheets' data from a proposed core lift (``lift.plan`` set): the live moments along the slider (the curves),
    the events (under the user's names in ``lift.names``), the bands, each crane's worst moment per check (with the
    3-D hang, as ``Lift.check``), the words. ``cranes``: [CraneSheet] with the app's words (default: the keys)."""
    if lift.plan is None:
        raise MM.LiftError("Propose the lift first: there is nothing to put on a sheet yet.")
    planar = lift._pf is not None
    if n is None:
        n = 101 if planar else 51
    live = [lift.moment(100.0 * i / (n - 1)) for i in range(n)]
    # ``Lift.check``'s steps, the moments kept for the curves
    events = lift.find_events(exact=True, moments=live)
    bands = lift.bands(moments=live)
    cache: dict = {(round(m.p, 6), not planar): m for m in live}
    worst = lift.worst(exact=True, cache=cache)
    lift.add_sea(worst)                                    # task 0858f
    problems, notes = [], []
    for _k, f in worst.items():
        for r in f.worst.values():
            w = f"{r.words.rstrip('.')} (at {r.t:.0f} % of the slider)."
            if r.status == lifting.RED and w not in problems:
                problems.append(w)
    for m in list(cache.values()):
        for w in m.problems:
            if w not in problems:
                problems.append(w)
    lift.add_hook_room(hook_room, worst, problems)
    notes += [b.words for b in bands]
    keys = [c.key for c in lift.cranes]
    by = {c.key: c for c in (cranes or [])}
    cs = []
    for c in lift.cranes:
        got = by.get(c.key) or CraneSheet(c.key)
        got.limit = c.entered
        got.limit_by = c.limit_by
        cs.append(got)
    apart, between = [], []
    for m in live:
        best = min(m.apart.values(), key=lambda a: a.m) if m.apart else None
        apart.append(best.m if best is not None else math.inf)
        between.append(best.between if best is not None else "")
    at_worst: dict = {}
    for k, f in worst.items():
        at_worst[k] = {}
        for cid, r in f.worst.items():
            if r.t is None:
                continue
            m = cache.get((round(float(r.t), 6), True)) or cache.get((round(float(r.t), 6), False))
            if m is None:
                m = lift.moment(float(r.t), exact=True)
            ap = m.apart.get(k)
            at_worst[k][cid] = {"share": float(m.share[k]), "use": _use_of(m, k), "angle": float(m.angle[k]),
                                "apart": ap.m if ap is not None else None}
            if cid == "SEA" and r.measure is not None:     # task 0936: the numbers at sea, as in the row – none of a still sea
                at_worst[k][cid] = {"share": float(r.measure), "use": r.use}
            elif cid == "BETWEEN":
                at_worst[k][cid] = {}
    d = Data(info=info, lift=lift.name, load=lift.load.name, mass_kg=float(lift.mass), cranes=cs,
             xs=[m.p for m in live], share={k: [float(m.share[k]) for m in live] for k in keys},
             plan_share=({k: [float((m.plan_share or {}).get(k, 0.0)) for m in live] for k in keys}
                         if all(m.plan_share is not None for m in live) else None),
             use={k: [_use_of(m, k) for m in live] for k in keys},
             angle={k: [float(m.angle[k]) for m in live] for k in keys}, apart=apart, apart_between=between,
             plumb_limit=lift.plumb_limit if (lift.plumb_limit or 0) > 0 else None, plumb_by=lift.plumb_by,
             apart_limit=lift.apart_m if (lift.apart_m or 0) > 0 else None, apart_by=lift.apart_by,
             events=[(float(e.at), e.name, str(e.data.get("id", "")), str(e.data.get("text", ""))) for e in events],
             bands=[(b.start, b.end, b.most_kg, b.words) for b in bands],
             worst={k: MM.ordered(f.worst) for k, f in worst.items()}, at_worst=at_worst, problems=problems,
             notes=notes, words=list(lift.sheet_words()), moments=len(cache),
             sea=any(r.id in ("SEA", "BETWEEN") and r.measure is not None for f in worst.values() for r in f.worst.values()))
    return d


def event_views(lift: MM.Lift, events: list, groups=None, load=None) -> list:
    """[LD.MultiStep] at each event (``Data.events``; none: the start and the end of the slider): every crane at its
    joint values there (hook, sheave, slew axis, ground, centre lines; ``groups(crane key, values)`` -> [LD.Group] its
    parts' outlines, from the project), the load where the ropes hang it (``load``: per body [(name, kind, points at
    rest, world m)]; default: the load's supports as its outline) and each leg from its hook to its lift point."""
    marks = [(at, name) for at, name, _id, _t in events] or [(0.0, "Start"), (100.0, "End")]
    out = []
    for at, name in marks:
        m = lift.moment(float(at), exact=True)
        steps, segs = [], {}
        for c in lift.cranes:
            v = m.values[c.key]
            rig = c.rig
            sheave = c.to_world(rig.point(rig.role["hoist"], v)) if rig.role.get("hoist") else None
            slew = c.to_world(rig.slew_centre(v)) if rig.role.get("slew") else c.t
            gs = list(groups(c.key, v)) if groups is not None else []
            steps.append(LD.Step(title=c.key, frame=None, slew=tuple(map(float, slew[:2])), ground=float(c.t[2]),
                                 hook=tuple(map(float, m.hooks[c.key])),
                                 sheave=None if sheave is None else tuple(map(float, sheave)), groups=gs,
                                 kind="pose"))
            segs[c.key] = [(nm, tuple(map(float, p)), tuple(map(float, q))) for nm, p, q in c.segments(v)]
        bodies = load if load is not None else [[(lift.load.name, "load",
                                                  [s.point for s in lift.load.supports] or [lift.load.cog])]]
        ld = []
        for b, items in enumerate(bodies):
            M = m.poses[min(b, len(m.poses) - 1)]
            for nm, kind, pts in items:
                P = np.asarray(pts, float).reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
                ld.append(LD.Group(nm, kind, P))
        legs = []
        for h in lift.holds:
            M = m.poses[min(int(h.body), len(m.poses) - 1)]
            bot = M[:3, :3] @ np.asarray(h.point, float) + M[:3, 3]
            legs.append((h.crane, tuple(map(float, m.hooks[h.crane])), tuple(map(float, bot))))
        out.append(LD.MultiStep(title=name, at=float(at), cranes=steps, load=ld, legs=legs, segments=segs))
    return out


# ---------------------------------------------------------------------------------------------------------------------
# small words

def t_text(kg) -> str:
    # task 0536k: in the units the sheet is written in (``crane_pdf`` / ``combined_pdf`` run in ``units.using``)
    return "–" if kg is None or not math.isfinite(kg) else UT.t(kg / 1000.0, 2)


def mass_series(values, units) -> tuple:
    """(the values in the sheet's mass unit, its word) of a chart over kg."""
    mu = LD.sheet_units(units).unit("mass")
    if mu.key == "t":
        return [v / 1000.0 for v in values], "t"
    return [v * mu.scale for v in values], mu.word


def length_series(values, units) -> tuple:
    """(the values in the sheet's Distances unit, its word) of a chart over metres; feet + inches -> ft."""
    du = LD.sheet_units(units).unit("distance")
    if du.key == "m":
        return list(values), "m"
    if du.key == "ft_in":
        du = U.KINDS["distance"]["ft"]
    return [v * du.scale for v in values], du.word


def pct_text(u) -> str:
    return "–" if u is None or not math.isfinite(u) else f"{u * 100:.0f} %"


def deg_text(a) -> str:
    return "–" if a is None or not math.isfinite(a) else f"{a:.1f}°"


def limit_words(c: CraneSheet) -> str:
    """"75 % of its chart, entered by J. Smit" / "not entered"."""
    if c.limit is None:
        return NOT_ENTERED
    return f"{c.limit * 100:.0f} % of its chart, entered by {c.limit_by or '____'}"


def entered_words(value: str | None, by: str) -> str:
    return NOT_ENTERED if value is None else f"{value}, entered by {by or '____'}"


def events_around(d: Data, t: float) -> str:
    """"after Off the saddles, before Handed over to West" – the events either side of slider position ``t``."""
    before = [e for e in d.events if e[0] <= t + 1e-6]
    after = [e for e in d.events if e[0] > t + 1e-6]
    bits = []
    if before:
        bits.append(f"after {before[-1][1]}")
    if after:
        bits.append(f"before {after[0][1]}")
    return ", ".join(bits) or "–"


def worst_rows(d: Data, k: str, units: str = "m") -> list:
    """The crane's worst-moments table: one row per check, in the table's order."""
    out = []
    for r in d.worst.get(k, ()):
        at = d.at_worst.get(k, {}).get(r.id, {})
        out.append([r.title, P.COLOUR.get(r.status, r.status), r.value or "–", r.limit or "–",
                    "–" if r.t is None else f"{r.t:.0f} %", "–" if r.t is None else events_around(d, r.t),
                    t_text(at.get("share")), pct_text(at.get("use")), deg_text(at.get("angle")),
                    LD.length_text(at.get("apart"), units) if at.get("apart") is not None else "–"])
    return out


WORST_COLS = [("Check", 30.0), ("Status", 13.0), ("Worst value", 24.0), ("Limit", 28.0), ("Moment", 13.0),
              ("Between the events", 44.0), ("Share", 15.0), ("Use of chart", 15.0), ("Rope", 11.0),
              ("To the other cranes", 22.0)]


def event_rows(d: Data) -> tuple:
    """(columns, rows) of the combined sheet's events table: moment %, the event, each crane's share and use there."""
    cols = [("Moment", 14.0), ("Event", 44.0)] + [(c.key, 30.0) for c in d.cranes]
    rows = []
    for at, name, _id, _text in d.events:
        row = [f"{at:.1f} %", name]
        for c in d.cranes:
            s = _at(d.xs, d.share[c.key], at)
            u = _at(d.xs, d.use[c.key], at)
            row.append(f"{t_text(s)} · use {pct_text(u)}")
        rows.append(row)
    return cols, rows


def _at(xs, ys, x) -> float:
    """``ys`` at ``x`` on the straight line between the samples."""
    if not xs:
        return float("nan")
    if x <= xs[0]:
        return ys[0]
    for i in range(1, len(xs)):
        if x <= xs[i]:
            a, b = xs[i - 1], xs[i]
            u = 0.0 if b - a < 1e-12 else (x - a) / (b - a)
            return ys[i - 1] + (ys[i] - ys[i - 1]) * u
    return ys[-1]


# ---------------------------------------------------------------------------------------------------------------------
# a chart over the slider

def together(events, apart: float = 2.0) -> list:
    """[(at %, names)]: events closer than ``apart`` % of the slider share one tick, their names joined by " · " (a
    hand-over and the rope going slack often fall on the same moment)."""
    out: list = []
    for at, name, _id, _t in events:
        if out and at - out[-1][0] < apart:
            out[-1] = (out[-1][0], out[-1][1] + " · " + name)
        else:
            out.append((at, name))
    return out


def _nice(v: float) -> float:
    if v <= 0 or not math.isfinite(v):
        return 1.0
    e = 10 ** math.floor(math.log10(v))
    return next(s * e for s in (1, 2, 2.5, 5, 10) if s * e >= v - 1e-12)


def chart(page, box, xs, series, title: str, unit: str, d: Data, top: float | None = None, limit=None,
          red_above: bool = False, names: bool = False, band: bool = True, size: float = 6.0, mark_min=None) -> dict:
    """A chart over the slider 0–100 % in ``box`` (x, y, w, h mm): ``series`` [(name, ys, rgb, dashed)], the events
    as ticks (their names written along them with ``names``), the hand-over band shaded (``band``), ``limit`` (value,
    words) as a red dashed line – with ``red_above`` a curve above it is drawn red. ``mark_min``: (x, y, words) a dot
    and its words. Returns what it drew (tests): {"red": segments drawn red, "band": rectangles, "ticks": n}."""
    x0, y0, w, h = box
    lead = size * 1.25 / pdf.MM
    page.text(x0, y0 + h - lead * 0.8, f"{title} ({unit})" if unit else title, size + 1.0, bold=True)
    gx0, gy0 = x0 + 9.0, y0 + 5.0
    gw, gh = w - 11.0, h - 5.0 - lead * 1.6
    vals = [v for _n, ys, _c, _d in series for v in ys if v is not None and math.isfinite(v)]
    lim = limit[0] if limit else None
    hi = max(vals + ([lim * 1.15] if lim else []) + [1e-9])
    top = top if top is not None else 4.0 * _nice(hi * 1.05 / 4.0)          # 4 rows of a round step
    out = {"red": 0, "band": [], "ticks": 0, "top": top}
    if band:
        for a, b, _most, _w in d.bands:
            bx = gx0 + gw * a / 100.0
            bw = max(gw * (b - a) / 100.0, 0.6)
            page.rect(bx, gy0, bw, gh, stroke=None, fill=BAND_RGB)
            out["band"].append((a, b))
    for i in range(5):                                      # the grid: 0, 25 … 100 % of the slider, 4 rows
        gx = gx0 + gw * i / 4.0
        page.line((gx, gy0), (gx, gy0 + gh), stroke=GRID, width=0.15)
        page.text(gx, gy0 - 3.2, f"{25 * i} %", size - 1.0, align="center", colour=LS.GREY)
        gy = gy0 + gh * i / 4.0
        page.line((gx0, gy), (gx0 + gw, gy), stroke=GRID, width=0.15)
        v = round(top * i / 4.0, 6)
        page.text(gx0 - 1.0, gy - 0.8, f"{v:g}", size - 1.0, align="right", colour=LS.GREY)
    page.rect(gx0, gy0, gw, gh, stroke=(0.4, 0.4, 0.4), width=0.2)
    for at, name in together(d.events):                     # the events: ticks (names along them)
        ex = gx0 + gw * at / 100.0
        page.line((ex, gy0), (ex, gy0 + gh), stroke=(0.35, 0.35, 0.35), width=0.2, dash=(0.8, 0.8))
        out["ticks"] += 1
        if names:
            page.text(ex - 0.6, gy0 + gh - 1.0, pdf.wrap(name, gh - 2.0, size - 1.0)[0], size - 1.0, align="right",
                      angle=90.0, colour=(0.25, 0.25, 0.25))

    def to(x, y):
        return gx0 + gw * x / 100.0, gy0 + gh * min(max(y, 0.0), top * 1.02) / top

    if lim is not None:
        ly = to(0, lim)[1]
        page.line((gx0, ly), (gx0 + gw, ly), stroke=RED, width=0.3, dash=(2.0, 1.0))
        page.text(gx0 + gw - 1.0, ly + 1.0, limit[1], size - 1.0, align="right", colour=RED)
    for _name, ys, rgb, dashed in series:
        pts = [(x, y) for x, y in zip(xs, ys) if y is not None and math.isfinite(y)]
        if len(pts) < 2:
            continue
        if not (red_above and lim is not None):
            page.path([to(x, y) for x, y in pts], stroke=rgb, width=0.45, dash=(1.6, 1.0) if dashed else None)
            continue
        run, red = [to(*pts[0])], pts[0][1] > lim
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            above = yb > lim
            if above != red:                                  # the crossing: where the line meets the limit
                u = (lim - ya) / (yb - ya) if yb != ya else 0.0
                c = to(xa + (xb - xa) * u, lim)
                run.append(c)
                page.path(run, stroke=RED if red else rgb, width=0.7 if red else 0.45,
                          dash=(1.6, 1.0) if dashed and not red else None)
                out["red"] += 1 if red else 0
                run, red = [c], above
            run.append(to(xb, yb))
        page.path(run, stroke=RED if red else rgb, width=0.7 if red else 0.45,
                  dash=(1.6, 1.0) if dashed and not red else None)
        out["red"] += 1 if red else 0
    if mark_min is not None:
        mx, my, words = mark_min
        if math.isfinite(my):
            p = to(mx, my)
            page.circle(p, 0.9, stroke=None, fill=(0, 0, 0))
            page.text(p[0] + (1.5 if mx < 60 else -1.5), p[1] + 1.5, words, size - 1.0,
                      align="left" if mx < 60 else "right")
    return out


def strip(page, box, d: Data, size: float = 6.5) -> int:
    """The master slider as a strip 0–100 % with the events under their names (alternately above and below) and the
    band shaded. Returns the number of events drawn."""
    x0, y0, w, h = box
    sy = y0 + h / 2.0 - 1.5
    page.text(x0, y0 + h - 1.0, "The lift's slider (Lead motions) with its events", size + 1.0, bold=True)
    for a, b, _m, _w in d.bands:
        page.rect(x0 + w * a / 100.0, sy, max(w * (b - a) / 100.0, 0.6), 3.0, stroke=None, fill=BAND_RGB)
    page.rect(x0, sy, w, 3.0, stroke=(0.3, 0.3, 0.3), width=0.25)
    for i in range(5):
        page.text(x0 + w * i / 4.0, sy - 3.0, f"{25 * i} %", size - 1.0, align="center", colour=LS.GREY)
    for i, (at, name, _id, _t) in enumerate(d.events):
        ex = x0 + w * at / 100.0
        up = i % 2 == 0
        page.line((ex, sy - (0.0 if up else 4.5)), (ex, sy + 3.0 + (4.5 if up else 0.0)), stroke=(0, 0, 0), width=0.3)
        al = "left" if at < 70 else "right"
        dx = 0.8 if al == "left" else -0.8
        page.text(ex + dx, sy + 6.2 if up else sy - 6.8, f"{name} ({at:.0f} %)", size, align=al, bold=True)
    return len(d.events)


# ---------------------------------------------------------------------------------------------------------------------
# the pages

def _data_lines(page, x: float, y: float, width: float, items: list, fs: float) -> float:
    """Label / value pairs in two columns (as the single sheet's page 1); a value given as (text, rgb) is coloured.
    Returns the y under them."""
    half = width / 2.0
    lead = fs * 1.25 / pdf.MM
    for j in range(0, len(items), 2):
        tall = 1
        for c, (lab, val) in enumerate(items[j:j + 2]):
            colour, bold = (0, 0, 0), False
            if isinstance(val, tuple):
                val, colour = val
                bold = True
            cx = x + c * half
            page.text(cx, y, lab, fs - 1.0, colour=LS.GREY)
            rows = pdf.wrap(val, half - 34.0, fs, bold)
            page.lines(cx + 32.0, y, rows, fs, lead=lead, colour=colour, bold=bold)
            tall = max(tall, len(rows))
        y -= tall * lead + 0.6
    return y


def _paper(paper: str):
    return LS.PAPERS.get(paper, pdf.A4)


def _sheet_info(d: Data, title: str, crane: str) -> LS.Info:
    i = d.info
    return LS.Info(title=title, project=i.project, lift=d.lift, crane=crane, load=i.load or d.load,
                   rigging=i.rigging, date=i.date, version=i.version, sample=i.sample, units=i.units,
                   signoff=list(i.signoff))


def _new(doc, size, info, pages, head, sub):
    p = doc.page(size)
    pages.append(p)
    if info.sample:
        LS._sample(p)
    return p, LS._head(p, head, sub)


def crane_pdf(d: Data, key: str, paper: str = "A4") -> pdf.Document:
    """The sheet of crane ``key``: its share, its use against its tandem limit, its rope, its worst moments, sign-off."""
    with U.using(LD.sheet_units(d.info.units)):
        return _crane_pdf(d, key, paper)


def _crane_pdf(d: Data, key: str, paper: str) -> pdf.Document:
    size = _paper(paper)
    W, H = size
    fs = 8.0 if W > 400 else 7.0
    u = d.info.units
    i = [c.key for c in d.cranes].index(key)
    c = d.cranes[i]
    rgb = CRANE_RGB[i % len(CRANE_RGB)]
    of = f"Crane {i + 1} of {len(d.cranes)} – {c.key}"
    info = _sheet_info(d, f"Lift plan – {d.lift} – {c.key}", of)
    doc = pdf.Document(title=info.title, subject=d.lift)
    pages: list = []
    p, y = _new(doc, size, info, pages, info.title, f"{of} · multi-crane lift of {d.load}, {t_text(d.mass_kg)}")
    tb_top = 10.0 + 31.0 + 3.0
    share = d.share[key]
    j = max(range(len(share)), key=lambda q: share[q]) if share else 0
    items = [("Crane", c.words or c.key), ("Chart", c.chart or "–"),
             ("Load", f"{d.load}, {t_text(d.mass_kg)} on {len(d.cranes)} cranes"),
             ("Its share", f"up to {t_text(share[j])} ({share[j] / max(d.mass_kg, 1e-9) * 100:.0f} % of the load) "
                           f"at {d.xs[j]:.0f} % of the slider" if share else "–"),
             ("Tandem limit", (NOT_ENTERED, RED) if c.limit is None else limit_words(c)),
             ("Rope off plumb", (NOT_ENTERED, RED) if d.plumb_limit is None else
              entered_words(f"{d.plumb_limit:g}°", d.plumb_by)),
             ("Between the cranes", (NOT_ENTERED, RED) if d.apart_limit is None else
              entered_words(LD.length_text(d.apart_limit, u), d.apart_by)),
             ("Checked", f"along the lift's slider 0–100 % ({d.moments} moments)")]
    y = _data_lines(p, 10.0, y, W - 20.0, items, fs)
    y -= 2.0
    ch = 52.0 if W < 400 else 78.0
    cw = (W - 20.0 - 8.0) / 3.0
    by = y - ch
    lim = c.limit
    shown, mword = mass_series(share, u)
    chart(p, (10.0, by, cw, ch), d.xs,
          [("played", shown, rgb, False)]
          + ([("plan", mass_series(d.plan_share[key], u)[0], rgb, True)] if d.plan_share else []),
          "Its share of the load", mword, d, names=True, size=fs - 1.0)
    chart(p, (10.0 + cw + 4.0, by, cw, ch), d.xs, [("use", [v * 100.0 for v in d.use[key]], rgb, False)],
          "Its use of its chart", "%", d,
          limit=(lim * 100.0, f"tandem limit {lim * 100:.0f} %") if lim is not None else None, red_above=True,
          size=fs - 1.0)
    chart(p, (10.0 + 2 * (cw + 4.0), by, cw, ch), d.xs, [("rope", d.angle[key], rgb, False)],
          "Its rope off plumb", "°", d,
          limit=(d.plumb_limit, f"limit {d.plumb_limit:g}°") if d.plumb_limit else None, red_above=True,
          size=fs - 1.0)
    y = by - 4.0
    legend = "Solid: as played (the load hangs where the ropes put it); dashed: as planned. Dotted lines: the events."
    if d.bands:
        legend += " Shaded: the hand-over band (see the combined sheet)."
    p.text(10.0, y, legend, fs - 1.5, colour=LS.GREY)
    y -= 5.0
    p.text(10.0, y, "Worst moments (each check's worst over the slider)", fs + 2.0, bold=True)
    y -= 2.0
    full = W - 20.0
    cols = [(t, w * full / sum(w for _t, w in WORST_COLS)) for t, w in WORST_COLS]
    rows = worst_rows(d, key, u)
    dots = [r.status for r in d.worst.get(key, ())]
    if not rows:
        p.text(10.0, y - 4.0, "No checks: the lift has not been worked out.", fs, colour=LS.GREY)
        y -= 8.0
    while rows:
        y, left = LS.table(p, 10.0, y, cols, rows, fs - 0.5, bottom=tb_top, dots=dots)
        if left:
            dots = dots[len(dots) - len(left):]
            rows = left
            p, y = _new(doc, size, info, pages, info.title + " (continued)", "")
            continue
        rows = []
    y -= 3.0
    for n in [MM.SHEET_DIRECTED] + ([STILL_SEA] if d.sea else []) + [w for w in d.problems if key in w][:4]:
        lines = pdf.wrap(n, W - 20.0, fs - 0.5)
        if y - len(lines) * fs * 1.25 / pdf.MM < tb_top:
            p, y = _new(doc, size, info, pages, info.title + " (continued)", "")
        y = p.lines(10.0, y, lines, fs - 0.5, colour=RED if n in d.problems else LS.GREY) - 0.8
    _signoff(p, W, fs, [CANNOT_SIGN.format(crane=c.key)] if c.limit is None else [], info)
    _blocks(pages, info, paper)
    return doc


def _signoff(p, W, fs, red: list, info: LS.Info) -> None:
    """The sign-off boxes in page 1's bottom band (as the single sheet); ``red`` sentences above them."""
    tb_w = 130.0 if W < 400 else 160.0
    width = min(W - 20.0 - tb_w - 6.0, 150.0)
    p.text(10.0, 10.0 + 31.0 - 1.2, "Sign-off", fs, bold=True)
    LS.signoff_boxes(p, 10.0, 10.0 + 31.0 - 3.0, width, info.signoff, fs)
    for k, s in enumerate(red):
        p.text(10.0 + 14.0, 10.0 + 31.0 - 1.2 - k * 3.2, pdf.wrap(s, width - 16.0, fs - 0.5, True)[0], fs - 0.5,
               bold=True, colour=RED)


def _blocks(pages, info, paper, scales=None) -> None:
    n = len(pages)
    for k, pg in enumerate(pages):
        LS.title_block(pg, info, k + 1, n, (scales or {}).get(k, ""))


def combined_pdf(d: Data, paper: str = "A4") -> pdf.Document:
    """The combined sheet (every crane's share, the band, the distance between the cranes, the events, the sentences,
    "Lift directed by: ____") and after it the drawings per event (``d.views``)."""
    with U.using(LD.sheet_units(d.info.units)):
        return _combined_pdf(d, paper)


def _combined_pdf(d: Data, paper: str) -> pdf.Document:
    size = _paper(paper)
    W, H = size
    fs = 8.0 if W > 400 else 7.0
    u = d.info.units
    names = ", ".join(c.key for c in d.cranes)
    info = _sheet_info(d, f"Lift plan – {d.lift} – combined", names)
    doc = pdf.Document(title=info.title, subject=d.lift)
    pages: list = []
    p, y = _new(doc, size, info, pages, info.title,
                f"{len(d.cranes)} cranes: {names} · multi-crane lift of {d.load}, {t_text(d.mass_kg)}")
    tb_top = 10.0 + 31.0 + 3.0
    items = [("Load", f"{d.load}, {t_text(d.mass_kg)}")]
    for c in d.cranes:
        items.append((c.key, ((c.words or c.key) + " · tandem limit " + NOT_ENTERED, RED) if c.limit is None else
                      f"{c.words or c.key} · tandem limit {limit_words(c)}"))
    items += [("Rope off plumb", (NOT_ENTERED, RED) if d.plumb_limit is None else
               entered_words(f"{d.plumb_limit:g}°", d.plumb_by)),
              ("Between the cranes", (NOT_ENTERED, RED) if d.apart_limit is None else
               entered_words(LD.length_text(d.apart_limit, u), d.apart_by)),
              ("Checked", f"along the lift's slider 0–100 % ({d.moments} moments)")]
    y = _data_lines(p, 10.0, y, W - 20.0, items, fs)
    y -= 1.0
    sh = 22.0
    strip(p, (10.0, y - sh, W - 20.0, sh), d, fs - 0.5)
    y -= sh + 3.0
    ch = 50.0 if W < 400 else 80.0
    cw = (W - 20.0 - 4.0) / 2.0
    by = y - ch
    mword = mass_series([], u)[1]
    series = [(c.key, mass_series(d.share[c.key], u)[0], CRANE_RGB[i % 3], False) for i, c in enumerate(d.cranes)]
    if d.plan_share:
        series += [(c.key + " plan", mass_series(d.plan_share[c.key], u)[0], CRANE_RGB[i % 3], True)
                   for i, c in enumerate(d.cranes)]
    chart(p, (10.0, by, cw, ch), d.xs, series, "Each crane's share of the load", mword, d, size=fs - 1.0)
    lx = 10.0 + 12.0
    for i, c in enumerate(d.cranes):                       # the legend, in the chart's top left
        ly = by + ch - 9.0 - i * 3.2
        p.line((lx, ly + 0.8), (lx + 5.0, ly + 0.8), stroke=CRANE_RGB[i % 3], width=0.6)
        p.text(lx + 6.0, ly, c.key, fs - 1.5)
    ap = [a for a in d.apart if math.isfinite(a)]
    k = min(range(len(d.apart)), key=lambda q: d.apart[q]) if ap else None
    apart, lword = length_series(d.apart, u)
    lk = length_series([1.0], u)[0][0]                      # metres -> the chart's unit
    chart(p, (10.0 + cw + 4.0, by, cw, ch), d.xs, [("apart", apart, (0.2, 0.2, 0.2), False)],
          "Distance between the cranes (booms, ropes, hook blocks)", lword, d, band=False, size=fs - 1.0,
          limit=(d.apart_limit * lk, f"entered {LD.length_text(d.apart_limit, u)}") if d.apart_limit else None,
          mark_min=(d.xs[k], apart[k], f"least {LD.length_text(d.apart[k], u)} at {d.xs[k]:.0f} %")
          if k is not None else None)
    y = by - 3.0
    if k is not None:
        y = p.lines(10.0 + cw + 4.0, y, pdf.wrap(f"Least distance: {LD.length_text(d.apart[k], u)} between "
                                                f"{d.apart_between[k]}, at {d.xs[k]:.0f} % of the slider.",
                                                cw, fs - 1.0), fs - 1.0) + 0.0
    yb = by - 3.0
    if d.bands:
        for a, b, most, words in d.bands:
            yb = p.lines(10.0, yb, pdf.wrap("Hand-over band: " + words, cw, fs - 1.0, True), fs - 1.0, bold=True,
                         colour=AMBER_TEXT)
    else:
        yb = p.lines(10.0, yb, ["No hand-over band: nowhere along the slider do 10 cm of hook place move a share by "
                                f"more than {UT.t(MM.BAND_KG / 1000.0, 1)}."], fs - 1.0, colour=LS.GREY)
    y = min(y, yb) - 3.0
    # the events
    if y - 14.0 < tb_top:
        p, y = _new(doc, size, info, pages, info.title + " (continued)", "")
    p.text(10.0, y, "The events (found from the played slider; names as you gave them)", fs + 2.0, bold=True)
    y -= 2.0
    cols, rows = event_rows(d)
    scale = min(1.0, (W - 20.0) / sum(w for _t, w in cols))
    cols = [(t, w * scale) for t, w in cols]
    if not rows:
        p.text(10.0, y - 4.0, "No events: the load does not leave its supports along the slider.", fs, colour=LS.GREY)
        y -= 8.0
    while rows:
        y, left = LS.table(p, 10.0, y, cols, rows, fs - 0.5, bottom=tb_top)
        if left:
            rows = left
            p, y = _new(doc, size, info, pages, info.title + " (continued)", "")
            continue
        rows = []
    y -= 3.0
    # the sentences, then what is wrong
    said = list(d.words) or [MM.SHEET_STATICS + ".", MM.SHEET_DIRECTED, MM.SHEET_DIRECTOR_LINE]
    said[0] = f"{said[0]} {NOT_LOOKED_AT}"
    if d.sea:
        said.insert(1, STILL_SEA)
    for s in said + [f"Problem: {w}" for w in d.problems[:8]]:
        big = s == MM.SHEET_DIRECTOR_LINE
        sz = fs + 3.0 if big else fs - 0.5
        lines = pdf.wrap(s, W - 20.0, sz, big)
        need = len(lines) * sz * 1.25 / pdf.MM + 1.0
        if y - need < tb_top:
            p, y = _new(doc, size, info, pages, info.title + " (continued)", "")
        if big:
            y -= 1.5
        y = p.lines(10.0, y, lines, sz, bold=big, colour=RED if s.startswith("Problem: ") else (0, 0, 0)) - 0.8
    _signoff(pages[0], W, fs, [CANNOT_SIGN.format(crane=c.key) for c in d.cranes if c.limit is None][:2], info)
    # the drawings per event
    scales = {}
    band = 33.0
    vbox_h = H - 10.0 - band - 4.0 - 24.0
    plan_w = (W - 20.0) * 0.58
    side_w = (W - 20.0) - plan_w - 4.0
    for n, ms in enumerate(d.views):
        pv = LD.multi_plan_view(ms, (plan_w, vbox_h), u)
        sv = LD.multi_side_view(ms, (side_w, vbox_h), u)
        p, _y = _new(doc, size, info, pages, f"Event {n + 1} of {len(d.views)}: {ms.title}",
                     f"at {ms.at:.1f} % of the lift's slider")
        vy = 10.0 + band + 4.0
        for dr, bx, bw, cap in ((pv, 10.0, plan_w, "Plan view (north up)"),
                                (sv, 10.0 + plan_w + 4.0, side_w, "Side view (along the line between the cranes)")):
            p.rect(bx, vy, bw, vbox_h, stroke=LS.LINE, width=0.2)
            p.text(bx + 1.5, vy + vbox_h - 4.0, cap, fs, bold=True)
            LD.draw_pdf(p, dr, (bx, vy, bw, vbox_h))
        ny = 10.0 + band - 1.0
        for j, c in enumerate(d.cranes):
            m = pv.measures["cranes"].get(c.key, {})
            s = _at(d.xs, d.share[c.key], ms.at)
            uu = _at(d.xs, d.use[c.key], ms.at)
            p.text(10.0, ny - j * 3.7 - 2.0, c.key, fs - 1.5, colour=LS.GREY)
            p.text(30.0, ny - j * 3.7 - 2.0, f"radius {LD.length_text(m.get('radius'), u)} · hook "
                   f"{LD.length_text(m.get('hook_height'), u)} · share {t_text(s)} · use {pct_text(uu)}", fs - 0.5)
        a = pv.measures.get("apart")
        if a is not None:
            jy = ny - len(d.cranes) * 3.7 - 2.0
            p.text(10.0, jy, "Apart", fs - 1.5, colour=LS.GREY)
            p.text(30.0, jy, pdf.wrap(LD._apart_words(a, u), W - 200.0, fs - 0.5)[0], fs - 0.5)
        scales[len(pages) - 1] = f"plan 1:{pv.scale} · side 1:{sv.scale} on {paper}"
    _blocks(pages, info, paper, scales)
    return doc


# ---------------------------------------------------------------------------------------------------------------------
# reading a document back (tests, the PC check)

_TJ = re.compile(r"\((.*?)\) Tj$")


def texts(doc: pdf.Document, page: int | None = None) -> list:
    """The texts written on the document's pages (or one page), in drawing order."""
    out = []
    for i, pg in enumerate(doc.pages):
        if page is not None and i != page:
            continue
        for op in pg.ops:
            m = _TJ.search(op)
            if m:
                t = m.group(1).replace("\\(", "(").replace("\\)", ")").replace("\\\\", "\\")
                out.append(t.encode("latin-1").decode("cp1252", errors="replace"))
    return out
