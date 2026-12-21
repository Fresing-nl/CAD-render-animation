"""The Multi-crane lift window's strip (task 0611; study 0573 picks 2, 4, 6, 7) – an empty Text editor at the window's
bottom (0572c's way: its WINDOW region is our canvas, our press sits first in its "Text" keymap).

From the top (y counts up from the region's bottom, Blender's ``POST_PIXEL``):

* the **ruler** (0 – 100 % of the lift's slider) with the **events** of the last Check as ticks (pick 6; a click goes
  there, a double click renames it), their names in two rows just under it – a name that would sit on another one goes
  one row down, and with both rows taken only its tick shows (its name in the hover line; finding 2);
* the **curves**: each crane's share of the load over the whole slider – as played **solid**, as the plan has it
  **dashed** (pick 4), the plan's line only from the first lift-off on (before it the load lies on the ground and the
  plan's "if it hangs" says nothing – finding 3), the **hand-over band** shaded (pick 7); a press here drags Now;
* one **lane per crane**: its phases as 0572c's bars (``core/lead_strip``), which a drag touches up (pick 2): the
  master's rows change at once, the cranes follow, and at the release Check runs again and the lift says it was
  touched by hand (0610's fingerprint);
* the **gutter** on the left: Now, and per crane "t · use % · rope °" at Now from the lift's table ("working out…" until
  it is there);
* the **hint line**.

The layers are lists (``LAYERS``): a later task adds its own. Nothing here works a hang out: the curves and the gutter
read 0610's table (``lifting_multi_table.curves`` / ``readout``); the exact numbers at rest come from the release.
"""

from __future__ import annotations

import dataclasses
import math
import time

import bpy
import numpy as np

from ..core import lead_strip as S
from . import lifting_multi as ML
from . import lifting_multi_table as T
from . import multi_window as MW

GUTTER = 196          # px: Now and the cranes' numbers left of 0 %
NAMES_H = 30          # px: two rows of event names under the ruler
NAME_ROW = 14         # px: one row of names
CURVE_H = 96          # px: the share curves
GAP = 4
CRANE_COLOURS = ((0.95, 0.62, 0.20, 1.0), (0.30, 0.65, 0.95, 1.0), (0.55, 0.85, 0.40, 1.0))
EVENT_COLOUR = (0.98, 0.55, 0.15, 1.0)
BAND = (0.95, 0.45, 0.15, 0.18)
NOW = (0.95, 0.30, 0.25, 0.95)
CHIP_PX = 6           # px either side of an event's tick that a click takes
HINT = ("Drag Now (the red line) to try the lift. Solid: each crane's share as played, dashed: as planned. Shaded: a "
        "few cm of hook move tonnes. Drag a crane's bar to touch it up.")
STATE = {"hover": None, "said": "", "busy": None, "draw_ms": [], "drag_ms": [], "probe": None, "probed": None}
_H: list = []
_KEYS: list = []


def height_for(n_cranes: int) -> float:
    """The strip's height at UI scale 1 for this many cranes."""
    return S.RULER_H + NAMES_H + CURVE_H + GAP + n_cranes * (S.LANE_H + S.LANE_GAP) + S.HINT_H + 8


# --------------------------------------------------------------------------------------------------------------------
# where things are (pure numbers: the tests use it without a screen)

@dataclasses.dataclass
class Layout(S.Layout):
    """0572c's layout with a gutter left of 0 % and the curves' band; ``placed`` = the cranes' bars, one lane each."""
    gutter: float = GUTTER
    curve: tuple = (0.0, 0.0)              # (y0, y1)
    names_y: float = 0.0                   # the top of the names' rows
    lanes: dict = dataclasses.field(default_factory=dict)   # {crane: (y0, y1)}

    @property
    def left(self) -> float:
        return self.gutter * self.scale

    def y_of(self, frac: float) -> float:
        a, b = self.curve
        return a + (b - a) * min(max(frac, 0.0), 1.05) / 1.05


def crane_bars(master, cranes) -> dict:
    """{crane: [Bar]} – the master's rows that run a crane's lead motion ("<crane> · <phase>"), its index kept (a drag
    sets that row)."""
    out = {k: [] for k in cranes}
    for i, r in enumerate(master.rows if master is not None else ()):
        if r.kind != "LEAD":
            continue
        k = next((c for c in cranes if r.child.startswith(c + " · ")), None)
        if k is None:
            continue
        out[k].append(S.Bar(i, float(r.start), float(r.end), r.child.split(" · ", 1)[1], True))
    return out


def layout(width: float, height: float, scale: float, cranes, bars: dict, events=()) -> Layout:
    s = scale
    lay = Layout(width, height, s, S.LANE_H * s, stops=[(k, float(e[0])) for k, e in enumerate(events)])
    top = height - S.RULER_H * s
    lay.names_y = top
    lay.curve = (top - (NAMES_H + CURVE_H) * s, top - NAMES_H * s)
    y = lay.curve[0] - GAP * s
    for k in cranes:
        y0 = y - S.LANE_H * s
        lay.lanes[k] = (y0, y)
        for b in bars.get(k, ()):
            a, e = sorted((float(b.start), float(b.end)))
            x0, x1 = lay.x_of(a), lay.x_of(e)
            if x1 - x0 < S.MIN_PX * s:
                m = (x0 + x1) / 2
                x0, x1 = m - S.MIN_PX * s / 2, m + S.MIN_PX * s / 2
            lay.placed.append(S.Placed(b, x0, x1, y0, y))
        y = y0 - S.LANE_GAP * s
    return lay


def name_x(lay: Layout, at: float, w: float) -> float:
    """Where an event's name starts: right of its tick, or left of it when it would run past the strip's end."""
    x = lay.x_of(at) + 3 * lay.scale
    if x + w > lay.right:
        x = lay.x_of(at) - 3 * lay.scale - w
    return max(0.0, min(x, lay.width - w))       # a long name in a narrow strip: kept inside, from its left edge


def name_rows(lay: Layout, events, width_of) -> list:
    """Where each event's name goes: [(row 0 / 1, or None = only its tick)] – a name that would sit on the one before it
    in its row goes one row down (finding 2). ``width_of(text)`` = the name's width in px."""
    ends = [-1e9, -1e9]
    out = []
    for at, name, *_ in events:
        w = width_of(name)
        if w > lay.width:                         # wider than the strip: its tick only (the name: Events, the hint)
            out.append(None)
            continue
        x = name_x(lay, at, w)
        row = next((r for r in (0, 1) if x >= ends[r] + 4 * lay.scale), None)
        if row is not None:
            ends[row] = x + w
        out.append(row)
    return out


def hit(lay: Layout, x: float, y: float, events=(), rows=(), width_of=None):
    """What is under the mouse: ("chip", k) an event (its tick, or its name), ("ruler",) / ("curve",) = Now,
    ("bar", Placed, part) a crane's bar, or None."""
    if x < lay.left - S.END_PX * lay.scale or x > lay.right + S.END_PX * lay.scale:
        return None
    r0, r1 = lay.ruler
    if r0 <= y <= r1:
        best = None
        for k, (at, *_r) in enumerate(events):
            d = abs(lay.x_of(at) - x)
            if d <= CHIP_PX * lay.scale and (best is None or d < best[0]):
                best = (d, k)
        return ("chip", best[1]) if best is not None else ("ruler",)
    if lay.curve[1] < y < r0 and width_of is not None:            # the names' rows
        for k, ((at, name, *_r), row) in enumerate(zip(events, rows)):
            if row is None:
                continue
            ny = lay.names_y - (row + 1) * NAME_ROW * lay.scale
            w = width_of(name)
            x0 = min(lay.x_of(at), name_x(lay, at, w))
            if ny <= y <= ny + NAME_ROW * lay.scale and x0 - 2 <= x <= x0 + 3 * lay.scale + w:
                return ("chip", k)
        return ("curve",)
    if lay.curve[0] <= y <= lay.curve[1]:
        return ("curve",)
    h = S.hit(lay, x, y)
    if h is not None and h[0] is not None and h[1] in (S.BODY, S.START, S.END):
        return ("bar", h[0], h[1])
    return None


def curve_points(lay: Layout, xs, ys, total: float, start=None) -> list:
    """Screen points of a share curve (kg -> share of the load), from ``start`` % on (None: all), NaN left out."""
    out = []
    for x, y in zip(xs, ys):
        if (start is not None and x < start - 1e-9) or not math.isfinite(float(y)):
            continue
        out.append((lay.x_of(float(x)), lay.y_of(float(y) / total)))
    return out


def dashed(points: list, dash: float = 6.0, gap: float = 4.0) -> list:
    """Segments of a dashed polyline."""
    out, on, left = [], True, dash
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        L = math.hypot(bx - ax, by - ay)
        t = 0.0
        while L > 1e-9 and t < L - 1e-9:
            step = min(left, L - t)
            if on:
                u0, u1 = t / L, (t + step) / L
                out.append(((ax + (bx - ax) * u0, ay + (by - ay) * u0), (ax + (bx - ax) * u1, ay + (by - ay) * u1)))
            t += step
            left -= step
            if left <= 1e-9:
                on = not on
                left = dash if on else gap
    return out


def total_of(per: dict) -> float:
    """The load as the curves are scaled: the most the shares add up to."""
    if not per:
        return 1.0
    s = np.nansum(np.stack([v[:, 0] for v in per.values()]), axis=0)
    return max(1.0, float(np.nanmax(s)) if len(s) else 1.0)


def picture(scene, it, width: int = 900, height: int = 0) -> np.ndarray:
    """The strip as an RGBA picture (rows bottom up, 0–1) drawn with NumPy – no graphics card: the PC check's picture
    and the tests. The same layout, curves (played solid, planned dashed), band, events and Now as the window's."""
    m = MW.master(scene, it)
    cranes = [r.crane for r in it.cranes]
    height = int(height or height_for(len(cranes)))
    bars = crane_bars(m, cranes) if m is not None else {}
    ev = MW.events_of(it)
    lay = layout(width, height, 1.0, cranes, bars, ev)
    px = np.zeros((height, width, 4), np.float32)
    px[...] = (0.16, 0.16, 0.16, 1.0)

    def box(x0, y0, x1, y1, c):
        a, b = max(0, int(round(y0))), min(height, int(round(y1)))
        l, r = max(0, int(round(x0))), min(width, int(round(x1)))
        if a < b and l < r:
            al = c[3]
            px[a:b, l:r, :3] = px[a:b, l:r, :3] * (1 - al) + np.asarray(c[:3]) * al

    def seg(p, q, c, w=1.0):
        n = int(max(abs(q[0] - p[0]), abs(q[1] - p[1]))) + 1
        for t in np.linspace(0.0, 1.0, n + 1):
            x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
            box(x - w / 2, y - w / 2, x + w / 2 + 0.5, y + w / 2 + 0.5, c)
    box(lay.left, lay.curve[0], lay.right, lay.curve[1], (1.0, 1.0, 1.0, 0.05))
    box(0, lay.ruler[0], width, lay.ruler[1], (0.0, 0.0, 0.0, 0.25))
    for a, b, _w in MW.bands_of(it):
        box(lay.x_of(a), lay.curve[0], max(lay.x_of(b), lay.x_of(a) + 2), lay.curve[1], BAND)
    for p in lay.placed:
        crane = next(c for c, (a, b) in lay.lanes.items() if abs(a - p.y0) < 0.5)
        col = CRANE_COLOURS[cranes.index(crane) % len(CRANE_COLOURS)]
        box(p.x0, p.y0, p.x1, p.y1, col[:3] + (0.55,))
    got = T.curves(it)
    if got is not None:
        xs, per = got
        total = total_of(per)
        start = MW.lift_off_at(it)
        for i, c in enumerate(cranes):
            if c not in per:
                continue
            col = CRANE_COLOURS[i % len(CRANE_COLOURS)]
            pts = curve_points(lay, xs, per[c][:, 0], total)
            for a, b in zip(pts, pts[1:]):
                seg(a, b, col, 2.0)
            plan = curve_points(lay, xs, per[c][:, 4], total, start=start if start is not None else xs[0])
            for a, b in dashed(plan):
                seg(a, b, col[:3] + (0.85,), 1.0)
    for at, _name, _id in ev:
        x = lay.x_of(at)
        box(x - 2, lay.ruler[0], x + 2, lay.ruler[0] + S.STOP_H, EVENT_COLOUR)
        seg((x, lay.curve[0]), (x, lay.curve[1]), EVENT_COLOUR[:3] + (0.35,))
    if m is not None:
        x = lay.x_of(float(m.position))
        seg((x, S.HINT_H), (x, lay.ruler[1]), NOW, 2.0)
    return np.clip(px, 0.0, 1.0)


def gutter_rows(scene, it, now: float) -> list:
    """The gutter's lines at Now: ["Now 60 %", (crane, words, status)…] – or "working out…" before the table."""
    rows = T.readout(scene, it, now)
    if not rows:
        w = T.working(scene, it)
        return [f"Now {now:.0f} %", ("", "working out…" if w is not None or it.made else "", "")]
    out = [f"Now {now:.0f} %"]
    for k, kg, use, deg, status in rows:
        use_t = "–" if not math.isfinite(use) else f"{use * 100:.0f} %"
        out.append((k, f"{k}: {kg / 1000:.1f} t · use {use_t} · {deg:.1f}°", status))
    return out


# --------------------------------------------------------------------------------------------------------------------
# drawing

def scale() -> float:
    return bpy.context.preferences.system.ui_scale or 1.0


def _width(size):
    import blf

    def w(text):
        blf.size(0, size)
        return blf.dimensions(0, text)[0]
    return w


def current(context):
    """(it, master, cranes, Layout, events, name rows) for the strip's region, or None."""
    sc = context.scene
    it = MW.the_lift(sc)
    m = MW.master(sc, it)
    if it is None or m is None:
        return None
    cranes = [r.crane for r in it.cranes]
    ev = MW.events_of(it)
    lay = layout(context.region.width, context.region.height, scale(), cranes, crane_bars(m, cranes), ev)
    try:
        rows = name_rows(lay, ev, _width(10 * scale()))
    except Exception:  # noqa: BLE001 - no font (a background run): every name in row 0
        rows = [0] * len(ev)
    return it, m, cranes, lay, ev, rows


def _draw() -> None:
    ctx = bpy.context
    if not MW.is_strip(ctx):
        return
    t0 = time.perf_counter()
    try:
        _draw_strip(ctx)
    except Exception as exc:  # noqa: BLE001 - a drawing never stops the window
        print("Fresing Render: multi-crane lift strip:", exc)
    ms = STATE["draw_ms"]
    ms.append((time.perf_counter() - t0) * 1000.0)
    del ms[:-50]
    probe = STATE.get("probe")                       # tests: the colour drawn at a point of the region
    if probe:
        try:
            import gpu
            fb = gpu.state.active_framebuffer_get()
            vp = gpu.state.viewport_get()
            px = fb.read_color(vp[0] + int(probe[0]), vp[1] + int(probe[1]), 1, 1, 4, 0, "FLOAT")
            px.dimensions = 4
            STATE["probed"] = tuple(float(v) for v in px)
        except Exception as exc:  # noqa: BLE001
            STATE["probed"] = str(exc)


def _draw_strip(ctx) -> None:
    import gpu
    from . import lead_strip as LS
    region, scene = ctx.region, ctx.scene
    sc = scale()
    k = LS.ink()                                      # the text colours on the Text editor's ground (ui_colours)
    gpu.state.blend_set("ALPHA")
    got = current(ctx)
    if got is None:
        it = MW.the_lift(scene)
        words = ("Make the lift on the page: New multi-crane lift." if it is None else
                 "Propose the lift on the page: its slider and each crane's share show here.")
        LS._text(S.PAD_X * sc, region.height / 2, words, 13 * sc, k["text"])
        return
    it, m, cranes, lay, ev, rows = got
    for layer in LAYERS:
        layer(lay, it, m, cranes, ev, rows, scene, region, k)
    gpu.state.blend_set("NONE")


def _layer_ground(lay, it, m, cranes, ev, rows, scene, region, k) -> None:
    from . import lead_strip as LS
    sc = lay.scale
    r0, r1 = lay.ruler
    boxes = [((0, r0, region.width, r1), (0.0, 0.0, 0.0, 0.25)),
             ((lay.left, lay.curve[0], lay.right, lay.curve[1]), (1.0, 1.0, 1.0, 0.03))]
    for a, b, _w in MW.bands_of(it):                                  # pick 7: the hand-over band
        boxes.append(((lay.x_of(a), lay.curve[0], max(lay.x_of(b), lay.x_of(a) + 2 * sc), lay.curve[1]), BAND))
    LS._boxes(boxes)
    LS._lines([((lay.x_of(q), S.HINT_H * sc), (lay.x_of(q), r0)) for q in (0, 25, 50, 75, 100)], k["outline"][:3] + (0.12,))
    for q in (0, 25, 50, 75, 100):
        LS._text(min(lay.x_of(q) + 3 * sc, region.width - 34 * sc), r0 + 7 * sc, f"{q} %", 10 * sc, k["scale"])


def _layer_bars(lay, it, m, cranes, ev, rows, scene, region, k) -> None:
    from . import lead_strip as LS
    sc = lay.scale
    boxes, outline = [], []
    hv = STATE["hover"]
    busy = STATE["busy"]
    for p in lay.placed:
        crane = next(c for c, (a, b) in lay.lanes.items() if abs(a - p.y0) < 0.5)
        col = CRANE_COLOURS[cranes.index(crane) % len(CRANE_COLOURS)]
        alpha = 0.85 if busy == p.bar.index else 0.55
        c = (col[0], col[1], col[2], alpha)
        boxes.append(((p.x0, p.y0, p.x1, p.y1), c))
        e = S.END_PX * sc
        if p.x1 - p.x0 >= 3 * e:
            d = (c[0] * 0.7, c[1] * 0.7, c[2] * 0.7, c[3])
            boxes += [((p.x0, p.y0, p.x0 + e, p.y1), d), ((p.x1 - e, p.y0, p.x1, p.y1), d)]
        if hv == ("bar", p.bar.index):
            outline += [((p.x0, p.y0), (p.x1, p.y0)), ((p.x1, p.y0), (p.x1, p.y1)), ((p.x1, p.y1), (p.x0, p.y1)),
                        ((p.x0, p.y1), (p.x0, p.y0))]
    LS._boxes(boxes)
    LS._lines(outline, k["outline"])
    for i, c in enumerate(cranes):
        a, b = lay.lanes[c]
        LS._text(S.PAD_X * sc, a + 5 * sc, c, 11 * sc, CRANE_COLOURS[i % len(CRANE_COLOURS)],
                 clip=(0, a, lay.left - 4 * sc, b))
    for p in lay.placed:
        if p.x1 - p.x0 > 40 * sc:
            LS._text(p.x0 + (S.END_PX + 3) * sc, p.y0 + 5 * sc, p.bar.label, 10 * sc,
                     clip=(p.x0 + 2 * sc, p.y0, p.x1 - 2 * sc, p.y1))


def _layer_curves(lay, it, m, cranes, ev, rows, scene, region, k) -> None:
    from . import lead_strip as LS
    sc = lay.scale
    got = T.curves(it)
    if got is None:
        LS._text(lay.left + 8 * sc, lay.curve[0] + 40 * sc, "Working out the lift…", 12 * sc, k["text"])
        return
    xs, per = got
    total = total_of(per)
    start = MW.lift_off_at(it)
    for i, c in enumerate(cranes):
        if c not in per:
            continue
        col = CRANE_COLOURS[i % len(CRANE_COLOURS)]
        pts = curve_points(lay, xs, per[c][:, 0], total)
        _poly(list(zip(pts, pts[1:])), col, 2.0)                       # played: solid
        plan = curve_points(lay, xs, per[c][:, 4], total, start=start if start is not None else xs[0])
        _poly(dashed(plan, 6 * sc, 4 * sc), (col[0], col[1], col[2], 0.85), 1.4)   # planned: dashed


def _poly(segs, colour, width) -> None:
    """Lines of a width (the curves); 0572c's ``_lines`` draws them 1 px."""
    if not segs:
        return
    import gpu
    from gpu_extras.batch import batch_for_shader
    if "poly" not in _SH:
        _SH["poly"] = gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR")
    sh = _SH["poly"]
    batch = batch_for_shader(sh, "LINES", {"pos": [p for s in segs for p in s]})
    sh.uniform_float("viewportSize", gpu.state.viewport_get()[2:])
    sh.uniform_float("lineWidth", width)
    sh.uniform_float("color", colour)
    batch.draw(sh)


_SH: dict = {}


def _layer_events(lay, it, m, cranes, ev, rows, scene, region, k) -> None:
    from . import lead_strip as LS
    sc = lay.scale
    r0 = lay.ruler[0]
    ticks, lines = [], []
    for j, (at, name, _id) in enumerate(ev):                          # pick 6: the events as chips
        x = lay.x_of(at)
        w = 3.0 if STATE["hover"] == ("chip", j) else 2.0
        ticks.append(((x - w * sc, r0, x + w * sc, r0 + S.STOP_H * sc), EVENT_COLOUR))
        lines.append(((x, lay.curve[0]), (x, lay.curve[1])))
    LS._boxes(ticks)
    LS._lines(lines, (EVENT_COLOUR[0], EVENT_COLOUR[1], EVENT_COLOUR[2], 0.35))
    for (at, name, _id), row in zip(ev, rows):
        if row is None:
            continue
        LS._text(name_x(lay, at, _width(10 * sc)(name)), lay.names_y - (row + 1) * NAME_ROW * sc + 3 * sc, name,
                 10 * sc, EVENT_COLOUR)


def _layer_now(lay, it, m, cranes, ev, rows, scene, region, k) -> None:
    from . import lead_strip as LS
    sc = lay.scale
    now = float(m.position)
    x = lay.x_of(now)
    _poly([((x, S.HINT_H * sc), (x, lay.ruler[1]))], NOW, 2.0)
    y = lay.curve[1] - 12 * sc
    for line in gutter_rows(scene, it, now):
        if isinstance(line, str):
            LS._text(S.PAD_X * sc, y, line, 12 * sc, k["text"])
        else:
            c, words, status = line
            i = cranes.index(c) if c in cranes else 0
            colour = (0.95, 0.35, 0.3, 1.0) if status == "red" else CRANE_COLOURS[i % len(CRANE_COLOURS)]
            LS._text(S.PAD_X * sc, y, words, 11 * sc, colour if c else k["text"],
                     clip=(0, y - 4 * sc, lay.left - 4 * sc, y + 14 * sc))
        y -= 16 * sc


def hint_words(scene, it, ev) -> str:
    """The hint line: what is being done, the hovered thing, the exact numbers at rest, or the help."""
    if STATE["said"]:
        return STATE["said"]
    hv = STATE["hover"]
    if hv is not None and hv[0] == "chip" and 0 <= hv[1] < len(ev):
        at, name, _id = ev[hv[1]]
        return f"{name} at {at:.1f} % – click: go there · double-click: rename it"
    if hv is not None and hv[0] == "bar":
        m = MW.master(scene, it)
        if m is not None and 0 <= hv[1] < len(m.rows):
            r = m.rows[hv[1]]
            return f"{r.child}   runs {r.start:.0f}–{r.end:.0f} % of the slider – drag it, or its ends, to touch it up"
    ex = MW.W["exact"]
    m = MW.master(scene, it)
    if ex is not None and m is not None and MW.W["exact_at"] is not None and abs(MW.W["exact_at"] - m.position) < 1e-6:
        parts = ", ".join(f"{c} {kg / 1000:.2f} t" for c, kg in ex.share.items())
        return f"Exact at {m.position:.1f} % (the load hanging at rest): {parts}"
    if MW.W["said"]:
        return MW.W["said"]
    return HINT


def _layer_hint(lay, it, m, cranes, ev, rows, scene, region, k) -> None:
    from . import lead_strip as LS
    sc = lay.scale
    LS._text(S.PAD_X * sc, 6 * sc, hint_words(scene, it, ev), 11 * sc, k["text"])


# the strip's layers in drawing order – a later task appends its own (same arguments)
LAYERS = [_layer_ground, _layer_bars, _layer_curves, _layer_events, _layer_now, _layer_hint]


def redraw() -> None:
    MW.redraw()


# --------------------------------------------------------------------------------------------------------------------
# the press: Now, a chip, a crane's bar

class FRESING_OT_multi_strip_press(bpy.types.Operator):
    """Drag Now along the lift's slider (the cranes and the load follow; let go for the exact numbers), click an event to
    go there (double-click: rename it), or drag a crane's bar – or its ends – to touch up when that phase runs. Esc
    puts it back"""

    bl_idname = "fresing.multi_strip_press"
    bl_label = "Multi-crane lift strip"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    @classmethod
    def poll(cls, context):
        return MW.is_strip(context) and context.region is not None and context.region.type == "WINDOW"

    def invoke(self, context, event):
        from . import ops_lead_strip as OLS
        got = current(context)
        if got is None:
            return {"PASS_THROUGH"}
        it, m, _cranes, lay, ev, rows = got
        x, y = event.mouse_region_x, event.mouse_region_y
        h = hit(lay, x, y, ev, rows, _width(10 * scale()))
        if h is None:
            return {"PASS_THROUGH"}
        sc = context.scene
        if h[0] == "chip":
            at, _name, eid = ev[h[1]]
            if event.value == "DOUBLE_CLICK":
                bpy.ops.fresing.multi_event_name("INVOKE_DEFAULT", event=eid)
                return {"CANCELLED"}
            MW.set_now(sc, it, at)
            STATE["said"] = ""
            redraw()
            return {"FINISHED"}
        self._lift = it.name
        if h[0] == "bar":
            p, part = h[1], h[2]
            self._drag = OLS.Drag(sc, m, lay, x, part, p.bar.index)
        else:
            self._drag = OLS.Drag(sc, m, lay, x, S.RULER, -1)
        self._bar = h[0] == "bar"
        t0 = time.perf_counter()
        self._drag.start()
        STATE.update(busy=self._drag.index if self._bar else -1, said="")
        STATE["drag_ms"] = [(time.perf_counter() - t0) * 1000.0]
        MW.W["exact"] = None
        from . import hover
        hover.watch(self)                          # an undo while dragging ends the drag (CLAUDE.md 8, task 0565)
        context.window_manager.modal_handler_add(self)
        redraw()
        return {"RUNNING_MODAL"}

    def modal(self, context, event):
        from . import hover
        asked = hover.undo_asked(self, event)
        if asked:
            if asked == "key":
                self._end(context)
            else:
                STATE.update(busy=None, said="")
            return hover.passed(asked, changed=True)
        if event.type == "MOUSEMOVE":
            t0 = time.perf_counter()
            STATE["said"] = self._drag.move(event.mouse_region_x, event.shift)
            STATE["drag_ms"].append((time.perf_counter() - t0) * 1000.0)
            redraw()
            return {"RUNNING_MODAL"}
        if event.type == "LEFTMOUSE" and event.value == "RELEASE":
            self._end(context)
            return {"FINISHED"}
        if event.type in {"ESC", "RIGHTMOUSE"} and event.value == "PRESS":
            self._drag.cancel()
            STATE.update(busy=None, said="")
            redraw()
            return {"CANCELLED"}
        return {"RUNNING_MODAL"}

    def _end(self, context) -> None:
        """The release: a bar – Check again for the new rows (the lift now says it was touched by hand); Now – the
        exact numbers at rest."""
        STATE.update(busy=None, said="")
        sc = context.scene
        it = ML.find(sc, self._lift)
        if it is None:
            return
        try:
            if self._bar:
                MW.say(MW.touched_up(sc, it))
            else:
                MW.exact_now(sc, it)
        except Exception as exc:  # noqa: BLE001 - say it: the window stays
            MW.say(str(exc), True)
        redraw()


class FRESING_OT_multi_strip_hover(bpy.types.Operator):
    """Shows what is under the mouse in the strip"""

    bl_idname = "fresing.multi_strip_hover"
    bl_label = "Multi-crane lift strip: under the mouse"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        return STATE["busy"] is None and MW.is_strip(context)

    def invoke(self, context, event):
        got = current(context) if context.region is not None and context.region.type == "WINDOW" else None
        new = None
        if got is not None:
            _it, _m, _c, lay, ev, rows = got
            h = hit(lay, event.mouse_region_x, event.mouse_region_y, ev, rows, _width(10 * scale()))
            if h is not None and h[0] == "chip":
                new = ("chip", h[1])
            elif h is not None and h[0] == "bar":
                new = ("bar", h[1].bar.index)
        if new != STATE["hover"]:
            STATE["hover"] = new
            context.area.tag_redraw()
        return {"PASS_THROUGH"}


CLASSES = (FRESING_OT_multi_strip_press, FRESING_OT_multi_strip_hover)


def register() -> None:
    """The strip's draw handler and its keys (the classes are registered by ``registry``)."""
    if bpy.app.background:
        return
    _H.append(bpy.types.SpaceTextEditor.draw_handler_add(_draw, (), "WINDOW", "POST_PIXEL"))
    wm = bpy.context.window_manager
    kc = wm.keyconfigs.addon if wm is not None else None
    if kc is None:
        return
    km = kc.keymaps.new(name="Text", space_type="TEXT_EDITOR")
    for value in ("PRESS", "DOUBLE_CLICK"):
        _KEYS.append((km, km.keymap_items.new(FRESING_OT_multi_strip_press.bl_idname, "LEFTMOUSE", value, head=True)))
    _KEYS.append((km, km.keymap_items.new(FRESING_OT_multi_strip_hover.bl_idname, "MOUSEMOVE", "ANY", head=True)))


def unregister() -> None:
    while _KEYS:
        km, kmi = _KEYS.pop()
        try:
            km.keymap_items.remove(kmi)
        except (RuntimeError, ReferenceError):
            pass
    while _H:
        h = _H.pop()
        try:
            bpy.types.SpaceTextEditor.draw_handler_remove(h, "WINDOW")
        except (ValueError, RuntimeError):
            pass
    _SH.clear()
