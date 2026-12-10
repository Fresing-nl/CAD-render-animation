"""PREP 0620 PROTOTYPE (branch only): the "Draw walls" tool's logic without Blender.

A **chain** of clicks over the plan: each click is snapped (``workshop_trace.Snapper``), the chain is drawn as a
preview, and it becomes walls only when it is finished – closed on its first point, ended on a corner or a wall of the
workshop, or Enter. Then the clicked line is turned into the wall's centre line by the side the user picked
(``centre_points``: inside / centre / outside face), ends that landed on a corner join it, ends that landed on a wall
split it (a T-joint), and the rooms are synced once. One finished chain = one change = one undo step.

The modal operator (``ops_maker_workshop``) only turns mouse and keys into ``hover`` / ``click`` / ``back`` /
``finish`` and draws ``preview()``; every rule is here, tested without a window.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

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
