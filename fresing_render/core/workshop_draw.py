"""The Workshop tab's drawing rules without Blender (task 0620a; designed in prep P0620).

**Draw walls** – the tool's logic.

A **chain** of clicks over the plan: each click is snapped (``workshop_trace.Snapper``), the chain is drawn as a
preview, and it becomes walls only when it is finished – closed on its first point, ended on a corner or a wall of the
workshop, or Enter. Then the clicked line is turned into the wall's centre line by the side the user picked
(``centre_points``: inside / centre / outside face), ends that landed on a corner join it, ends that landed on a wall
split it (a T-joint), and the rooms are synced once. One finished chain = one change = one undo step.

The modal operator (``ops_maker_workshop``) only turns mouse and keys into ``hover`` / ``click`` / ``back`` /
``finish`` and draws ``preview()``; every rule is here, tested without a window.

**Pick** – what a click on the floor picks: a corner, an opening, a wall or the room it lies in (``pick``).

**Doors from a layer** (owner's Q6, 11 Dec 2026) – many company drawings draw a door on a layer of its own (A-DOOR) with
no gap in the wall's lines: ``doors_from_layer`` turns such lines into openings of the workshop's walls – a line along
a wall gives an opening of its length, a line across a wall (an open leaf drawn from its hinge) an opening as wide as
the line is long, beside its hinge on the side its swing is drawn.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from . import words
from . import workshop as W
from . import workshop_trace as T

CLOSE_PX = 1.0               # a click within the snap radius of the chain's first point closes it


@dataclass
class Click:
    point: tuple
    kind: str = "none"       # the snap's kind
    ref: object = None       # corner id / wall id / plan line index


@dataclass
class Chain:
    ws: W.Workshop
    segments: list = field(default_factory=list)        # the plan's lines on the floor (layer, x0, y0, x1, y1)
    thickness: float = 0.30
    side: str = "centre"                                  # what the clicked line is: inside / centre / outside face
    clicks: list = field(default_factory=list)
    closed: bool = False

    def __post_init__(self):
        self.snapper = T.Snapper(self.segments, self.ws)

    # ---- while the mouse moves

    def hover(self, p, radius: float) -> T.Snap:
        """Where a click at ``p`` would land (for the preview and the help line's snap words)."""
        if len(self.clicks) >= 3:
            a = self.clicks[0].point
            if math.hypot(p[0] - a[0], p[1] - a[1]) <= radius * CLOSE_PX:
                return T.Snap("close", a)
        last = self.clicks[-1].point if self.clicks else None
        along = None
        if len(self.clicks) >= 2:
            p0, p1 = self.clicks[-2].point, self.clicks[-1].point
            along = (p1[0] - p0[0], p1[1] - p0[1])
        return self.snapper.snap(p, radius, last=last, along=along)

    def preview(self, p=None, radius: float = 0.2) -> list:
        """The chain's points as they would be built (centre line), with the hovered point last."""
        pts = [c.point for c in self.clicks]
        if p is not None and not self.closed:
            pts.append(self.hover(p, radius).point)
        if len(pts) < 2:
            return pts
        return T.centre_points(pts, self.thickness, self.side, closed=self.closed)

    # ---- clicks and keys

    def click(self, p, radius: float) -> str:
        """'added', 'closed' (back on its first point) or 'ended' (on a corner / wall of the workshop: the chain is
        done), or 'refused: <why>' for a point that makes no wall."""
        s = self.hover(p, radius)
        if s.kind == "close":
            self.closed = True
            return "closed"
        if self.clicks:
            q = self.clicks[-1].point
            if math.hypot(s.point[0] - q[0], s.point[1] - q[1]) < W.MIN_WALL:
                return "refused: that point is too close to the last one"
        self.clicks.append(Click(tuple(s.point), s.kind, s.ref))
        if len(self.clicks) >= 2 and s.kind in ("corner", "wall", "square+wall"):
            return "ended"
        return "added"

    def back(self) -> bool:
        """Backspace: the last point goes (False when there was none)."""
        if self.closed:
            self.closed = False
            return True
        if self.clicks:
            self.clicks.pop()
            return True
        return False

    # ---- the walls

    def finish(self) -> tuple:
        """Apply the chain to the workshop: (new wall ids, corners touched). Raises WorkshopError in words."""
        if len(self.clicks) < 2:
            raise W.WorkshopError("A wall needs two points: click where it starts and where it ends.")
        ws = self.ws
        pts = T.centre_points([c.point for c in self.clicks], self.thickness, self.side, closed=self.closed)
        ends = (0, len(self.clicks) - 1)
        ids = []
        for i, (c, q) in enumerate(zip(self.clicks, pts)):
            joined = (not self.closed) and i in ends
            if joined and c.kind == "corner" and c.ref in ws.nodes:
                ids.append(c.ref)                         # joins that corner as it is
            elif joined and c.kind in ("wall", "square+wall") and c.ref is not None:
                ids.append(_split_at(ws, c.ref, c.point))
            else:
                ids.append(ws.node_at(q[0], q[1], reach=0.02))
        if self.closed:
            ids.append(ids[0])
        made = []
        for a, b in zip(ids[:-1], ids[1:]):
            if a == b or ws.wall_between(a, b) is not None:
                continue
            made.append(ws.add_wall(a, b, self.thickness, sync=False).id)
        ws.sync_rooms()
        return made, set(ids)


def _split_at(ws: W.Workshop, wid: str, p) -> str:
    w = ws.wall(wid)
    (ax, ay), (bx, by) = ws.nodes[w.a], ws.nodes[w.b]
    L = math.hypot(bx - ax, by - ay)
    at = ((p[0] - ax) * (bx - ax) + (p[1] - ay) * (by - ay)) / max(L, 1e-9)
    if at <= W.MIN_WALL:
        return w.a
    if at >= L - W.MIN_WALL:
        return w.b
    return ws.split_wall(wid, at)


def pick(ws: W.Workshop, p, radius: float) -> tuple:
    """What a click in the view picks on the Workshop tab: ('corner', id) / ('opening', id) / ('wall', id) /
    ('room', id) / ('', '') – the nearest within ``radius``, a room by the point inside it."""
    best = None
    for k, (x, y) in ws.nodes.items():
        d = math.hypot(x - p[0], y - p[1])
        if d <= radius and (best is None or d < best[0]):
            best = (d, "corner", k)
    if best:
        return best[1:]
    for o in ws.openings:
        spec = W.opening_spec(ws, o.id)
        c = spec["centre"]
        ax, ay = spec["along"]
        dx, dy = p[0] - c[0], p[1] - c[1]
        if abs(dx * ax + dy * ay) <= spec["width"] / 2 and abs(-dx * ay + dy * ax) <= spec["thickness"] / 2 + radius:
            return ("opening", o.id)
    for w in ws.walls:
        (ax, ay), (bx, by) = ws.nodes[w.a], ws.nodes[w.b]
        d = W._seg_dist(p[0], p[1], ax, ay, bx, by)
        if d <= w.thickness / 2 + radius and (best is None or d < best[0]):
            best = (d, "wall", w.id)
    if best:
        return best[1:]
    hit = None
    for info in W.layout(ws):
        if W._point_in(info.outline, p[0], p[1]) and (hit is None or info.area < hit.area):
            hit = info
    return ("room", hit.room.id) if hit is not None else ("", "")


# ---------------------------------------------------------------------------------------------- doors from a layer

ALONG = 15.0                 # a door line within this many degrees of its wall lies along it; of the wall's normal, across
REACH = 0.30                 # … and within this of the wall's face (beyond half its thickness)
SHORTEST = 0.40              # a shorter line is a jamb, a handle or a chord of a swing – never a door on its own
JOIN = 0.05                  # two door lines along one wall this close (or overlapping) are one opening


def door_kind(width: float) -> str:
    """The opening kind a door of this width is taken for (as ``workshop_trace`` does for a gap in a wall)."""
    return "door" if width <= 1.3 else "double" if width <= 2.6 else "roller"


@dataclass
class Doors:
    """Openings read from a door layer: ``found`` = [(wall id, middle from its corner a, width, kind)], ``refused`` =
    [sentence] for a door that did not fit, ``lines`` = the layer's lines, ``unused`` = those that gave no door."""
    found: list = field(default_factory=list)
    refused: list = field(default_factory=list)
    lines: int = 0
    unused: int = 0
    added: int | None = None                             # how many ``apply`` added (None: not applied yet)

    def words(self) -> str:
        """One plain line for the window."""
        if not self.lines:
            return "There are no lines on this layer."
        n = len(self.found) if self.added is None else self.added
        if not self.found:
            text = ("No doors found on this layer: a door is a line along a wall or across it (an open leaf), "
                    "on the wall's centre line or one of its faces.")
        else:
            text = f"{words.plural(n, 'door')} found."
        if self.refused:
            text += " " + self.refused[0] + (f" And {words.plural(len(self.refused) - 1, 'more')}."
                                             if len(self.refused) > 1 else "")
        return text

    def apply(self, ws: W.Workshop) -> list:
        """Add the doors found to ``ws``; one that ``add_opening`` refuses, or that brings a problem that stops the
        workshop (it overlaps a door that is there, it reaches past its wall …), is left out and its sentence goes to
        ``refused``. Returns the new opening ids."""
        made = []
        before = {p.sentence() for p in W.check(ws) if p.stops}
        for wid, at, width, kind in self.found:
            try:
                o = ws.add_opening(wid, at, kind, width=width,
                                   height=min(W.OPENINGS[kind].height, max(1.0, _wall_height(ws, wid) - 0.5)))
            except W.WorkshopError as e:
                self.refused.append(str(e))
                continue
            new = [p.sentence() for p in W.check(ws) if p.stops and p.sentence() not in before]
            if new:
                ws.openings.remove(o)
                self.refused.append(new[0])
                continue
            made.append(o.id)
        self.added = len(made)
        return made


def _wall_height(ws: W.Workshop, wid: str) -> float:
    try:
        return float(W.wall_heights(ws).get(wid, W.FREE_WALL))
    except Exception:  # noqa: BLE001 – a workshop with a broken setting: a plain door height
        return W.FREE_WALL


def _walls_geom(ws: W.Workshop) -> list:
    """[(wall, a, unit along, length, half thickness)] of the straight walls."""
    out = []
    for w in ws.walls:
        try:
            (ax, ay), (bx, by) = ws.nodes[w.a], ws.nodes[w.b]
            if abs(float(w.bulge)) > W.EPS:
                continue
            L = math.hypot(bx - ax, by - ay)
            t = float(w.thickness)
        except (KeyError, TypeError, ValueError):
            continue
        if L > W.EPS and math.isfinite(L) and math.isfinite(t):
            out.append((w, (ax, ay), ((bx - ax) / L, (by - ay) / L), L, t / 2))
    return out


def _on_wall(geom, x: float, y: float):
    """(s along, off) of a point against one wall's centre line (s may be outside 0 … L)."""
    _w, (ax, ay), (ux, uy), _L, _h = geom
    dx, dy = x - ax, y - ay
    return dx * ux + dy * uy, -dx * uy + dy * ux


def doors_from_layer(ws: W.Workshop, segments, layer=None) -> Doors:
    """The doors drawn on ``layer`` of the plan's lines (``(layer, x0, y0, x1, y1)`` in metres) as openings of
    ``ws``'s straight walls. A line along a wall (within ``ALONG`` degrees, on its centre line or a face within
    ``REACH``) is an opening from one end to the other (lines that overlap or touch on one wall are one opening); a
    line across a wall with one end on it is a leaf drawn open: an opening as wide as the line is long, from its hinge
    to the side where the layer's other lines (the swing) lie, else towards the wall's longer side. A line across a
    wall at a door already found along it is that door's leaf. Nothing is changed – ``apply`` adds them."""
    out = Doors()
    rows = []
    for s in segments or ():
        try:
            if layer is not None and s[0] != layer:
                continue
            x0, y0, x1, y1 = (float(v) for v in s[1:5])
        except (TypeError, ValueError, IndexError):
            continue
        if all(math.isfinite(v) for v in (x0, y0, x1, y1)):
            rows.append((x0, y0, x1, y1))
    out.lines = len(rows)
    walls = _walls_geom(ws)
    cos_al = math.cos(math.radians(ALONG))
    spans: dict = {}                                     # wall id -> [[s0, s1], …]
    across = []
    used = [False] * len(rows)
    for i, (x0, y0, x1, y1) in enumerate(rows):
        n = math.hypot(x1 - x0, y1 - y0)
        if n < SHORTEST:
            continue
        lx, ly = (x1 - x0) / n, (y1 - y0) / n
        best = None
        for g in walls:
            _w, _a, (ux, uy), L, h = g
            c = abs(lx * ux + ly * uy)
            if c >= cos_al:                              # along: both ends near the centre line, overlapping the wall
                s0, o0 = _on_wall(g, x0, y0)
                s1, o1 = _on_wall(g, x1, y1)
                off = max(abs(o0), abs(o1))
                lo, hi = sorted((s0, s1))
                if off <= h + REACH and hi > 0.0 and lo < L:
                    if best is None or off < best[0]:
                        best = (off, "along", g, (max(lo, 0.0), min(hi, L)))
            elif c <= math.sin(math.radians(ALONG)):     # across: one end on the wall
                for (px, py), (qx, qy) in (((x0, y0), (x1, y1)), ((x1, y1), (x0, y0))):
                    s, o = _on_wall(g, px, py)
                    if abs(o) <= h + REACH and -REACH <= s <= L + REACH:
                        if best is None or abs(o) < best[0]:
                            best = (abs(o), "across", g, (min(max(s, 0.0), L), n, (qx, qy)))
        if best is None:
            continue
        used[i] = True
        if best[1] == "along":
            spans.setdefault(best[2][0].id, []).append(list(best[3]))
        else:
            across.append((i, best[2], best[3]))
    merged = {}
    for wid, ss in spans.items():
        ss.sort()
        m = [ss[0]]
        for s0, s1 in ss[1:]:
            if s0 <= m[-1][1] + JOIN:
                m[-1][1] = max(m[-1][1], s1)
            else:
                m.append([s0, s1])
        merged[wid] = m
    for i, g, (s, width, _tip) in across:
        w, _a, (ux, uy), L, _h = g
        if any(s0 - REACH <= s <= s1 + REACH for s0, s1 in merged.get(w.id, ())):
            continue                                     # the leaf of a door already found along this wall
        side = _swing_side(rows, i, g, s, width)
        if side == 0:
            side = 1 if L - s >= s else -1
        s0, s1 = sorted((s, s + side * width))
        merged.setdefault(w.id, []).append([max(s0, 0.0), min(s1, L)])
    for g in walls:
        w = g[0]
        for s0, s1 in sorted(merged.get(w.id, ())):
            width = s1 - s0
            if width < SHORTEST:
                continue
            out.found.append((w.id, (s0 + s1) / 2, width, door_kind(width)))
    out.unused = sum(1 for u in used if not u)
    return out


def _swing_side(rows, skip: int, g, s: float, width: float) -> int:
    """+1 / −1: on which side of the hinge (along the wall) the layer's other lines near the leaf lie; 0 = none."""
    plus = minus = 0.0
    for k, (x0, y0, x1, y1) in enumerate(rows):
        if k == skip:
            continue
        for x, y in ((x0, y0), (x1, y1)):
            t, o = _on_wall(g, x, y)
            d = t - s
            if math.hypot(d, o) <= width * 1.05 and abs(d) > 0.05:
                if d > 0:
                    plus += 1
                else:
                    minus += 1
    return 0 if plus == minus else (1 if plus > minus else -1)
