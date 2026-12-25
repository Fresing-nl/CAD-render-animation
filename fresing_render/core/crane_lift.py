"""Where the hook of a workshop crane can go for *Lift and move* (task 0834b; no Blender).

``ends(crane, pick, place, box)`` – all in the crane's own frame, ``box`` = the machine's (low, high) corners or None –
says where the hook really starts and ends: over the machine when it gets there, else as far towards it as nothing of the
moving crane (hook block, rope, trolley, bridge) comes into the machine's box, on the whole way of the four rows that
``blender/workshop_crane.lift_rows`` writes (``WINDOWS``: the two files use the same numbers). ``Ends.kind`` and its
numbers are what the words of the page are made from (``blender/maker_cranes.lift_points``)."""

from __future__ import annotations

import math
from dataclasses import dataclass

from . import workshop_crane as C
from .lead_motions import ease

GAP = 0.05                          # m kept free between the hook's underside and the machine's top
SIDE = 0.1                          # m kept free beside the hook block and the bridge
#: (start %, end %) of the rows: the hook up, the bridge, the trolley, the hook down
WINDOWS = {"up": (0.0, 28.0), "bridge": (24.0, 76.0), "trolley": (30.0, 76.0), "down": (72.0, 100.0)}
STEPS = 100                         # places looked at along the way


@dataclass
class Ends:
    start: tuple                    # the joints' values (bridge, trolley, hoist) where the hook starts …
    end: tuple                      # … and where it ends
    kind: str = "over"              # "over" the machine, "outside" the crane's reach, "low" = too low to pass over it,
    #                                 "" = no machine
    moved: bool = False             # the start is not where it was asked: the machine stands there
    above: float = 0.0              # the hook's seat over the machine's top at the end (m; "over")
    low: float = 0.0                # ("low") how much higher the hook would have to go (m)
    under: float = 0.0              # ("low") how far its highest point stays below the machine's top (0: it does not)
    bridge: bool = False            # the hook could pass, the bridge or the trolley would touch the machine


def _moving(c: C.Crane, s) -> list:
    """The boxes that travel, at the rig's zero: [(goes with "bridge" or "trolley", low corner, high corner)]."""
    if c.kind != "BRIDGE":
        return []                                                # (only the hook of a jib or gantry is looked at)
    from .workshop_runway import crane_room
    travel, reach = s.limits["bridge"][1], s.limits["trolley"][1]
    out = []
    for what, (x0, y0, z0), (x1, y1, z1) in crane_room(c):
        if what == "bridge":
            out.append(("bridge", (x0, y0, z0), (x1 - travel, y1, z1)))
        elif what == "trolley":
            out.append(("trolley", (x0, y0 + reach, z0), (x1 - travel, y1 - reach, z1)))
    return out


class _Way:
    """Does the crane come into the machine's box?"""

    def __init__(self, c: C.Crane, box):
        self.c, self.s = c, C.sizes(c)
        self.lo, self.hi = [float(v) for v in box[0]], [float(v) for v in box[1]]
        self.boxes = _moving(c, self.s)
        self.r = max(self.s.block_w / 2.0, self.s.block_r) + 0.03 + SIDE

    def hits(self, b: float, t: float, h: float) -> bool:
        lo, hi, r = self.lo, self.hi, self.r
        x, y, z = C.hook_point(self.c, b, t, h)
        if x + r > lo[0] and x - r < hi[0] and y + r > lo[1] and y - r < hi[1] \
                and z - self.s.hook_under - GAP < hi[2] and self.s.z_rope > lo[2]:
            return True
        for what, p, q in self.boxes:
            dy = t if what == "trolley" else 0.0
            if p[0] + b - SIDE < hi[0] and q[0] + b + SIDE > lo[0] and p[1] + dy - SIDE < hi[1] \
                    and q[1] + dy + SIDE > lo[1] and p[2] - GAP < hi[2] and q[2] > lo[2]:
                return True
        return False

    def free(self, a: tuple, e: tuple) -> bool:
        """Nothing is hit on the way from the joints' values ``a`` to ``e``, the hook travelling at its highest."""
        def at(key, v0, v1, u):
            w0, w1 = WINDOWS[key]
            return v0 + (v1 - v0) * ease("SMOOTH", min(max((u - w0) / (w1 - w0), 0.0), 1.0))
        for i in range(STEPS + 1):
            u = 100.0 * i / STEPS
            h = at("up", a[2], 0.0, u) if u < WINDOWS["down"][0] else at("down", 0.0, e[2], u)
            if self.hits(at("bridge", a[0], e[0], u), at("trolley", a[1], e[1], u), h):
                return False
        return True


def _nearest_start(way: _Way, a: tuple):
    """The joints' values nearest to ``a`` where the hook goes up and down beside the machine, or None."""
    lim = way.s.limits
    (b0, b1), (t0, t1) = lim["bridge"], lim["trolley"]
    x, y, _z = C.hook_point(way.c, *a)
    n = 40
    spots = []
    for i in range(n + 1):
        for k in range(n + 1):
            b, t = b0 + (b1 - b0) * i / n, t0 + (t1 - t0) * k / n
            px, py, _z = C.hook_point(way.c, b, t, 0.0)
            spots.append((math.hypot(px - x, py - y), b, t))
    for _d, b, t in sorted(spots):
        if not way.hits(b, t, 0.0) and not way.hits(b, t, a[2]):
            return b, t, a[2]
    return None


def ends(c: C.Crane, pick, place, box=None) -> Ends | None:
    """``Ends`` for a hook that should go from ``pick`` to ``place`` (over the middle of ``box``). None: the machine is
    too high to pass over and leaves the hook no place beside it."""
    a, e = C.joint_values(c, pick), C.joint_values(c, place)
    if box is None:
        return Ends(a, e, "")
    way = _Way(c, box)
    s, top = way.s, way.hi[2]
    least = max(0.0, s.hook_high - (top + s.hook_under + GAP + 0.01))   # as low as the hook may go over the machine
    moved = False
    if way.hits(*a):                                             # the pick is where the machine stands
        if not way.hits(a[0], a[1], min(a[2], least)):
            a = (a[0], a[1], min(a[2], least))
        else:
            a = _nearest_start(way, a)
            if a is None:
                return None
        moved = True
    if way.hits(*e):
        e = (e[0], e[1], min(e[2], least))                       # (a big hook block: a little higher over the top)

    def over(e):
        x, y, z = C.hook_point(c, *e)
        return way.lo[0] <= x <= way.hi[0] and way.lo[1] <= y <= way.hi[1], z - top
    if way.free(a, e):
        yes, above = over(e)
        return Ends(a, e, "over" if yes else "outside", moved, above=above)

    def part(f):
        return a[0] + f * (e[0] - a[0]), a[1] + f * (e[1] - a[1]), 0.0
    n = 50
    good = next((i / n for i in range(n, -1, -1) if way.free(a, part(i / n))), 0.0)
    bad = min(1.0, good + 1.0 / n)
    for _ in range(6):
        f = (good + bad) / 2.0
        good, bad = (f, bad) if way.free(a, part(f)) else (good, f)
    low = max(0.0, top + s.hook_under + GAP - s.hook_high)
    yes, above = over(part(good))
    return Ends(a, part(good), "over" if yes else "low", moved, above, low, max(0.0, top - s.hook_high), low == 0.0)
