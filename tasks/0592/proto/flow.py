"""Task 0592 prototype: "conveyor logic" in plain Python – products on lanes, accumulation, a stopper, a 90° transfer,
a pick-and-place gripper, a curve. No Blender (a candidate for ``core/conveyor.py``).

A **lane** is a path (straight pieces and arcs) with a speed. A product on a lane has a place ``s`` (metres of path,
its centre) and a speed; it never comes closer than ``gap`` to the product ahead, never passes a closed **stopper**
and stops at the lane's end. It speeds up and slows down at ``ACCEL`` (so a stop looks like a stop, not a jump).
Hand-overs between lanes are **stations**: the transfer (lift, carry sideways, lower – the product keeps its turn),
the gripper (down, take, up, across, down, let go, up, back), the end (the product falls into the bin and is gone).
On a lane that ``turns`` the product turns with the path (a curve); on the others it keeps its turn.

``run(n, fps, ...)`` -> ``Result``: per frame and product the place (x, y, z of the bottom's centre), the turn about
Z and whether it is there; per frame the gripper (pad x, pad z, holding), the stopper pin and the transfer lift.
Same input, same output (no randomness unless a seed is given). Units: metres, seconds, radians.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

ACCEL = 1.5            # m/s², products on rollers / belts
GAP = 0.010            # m between accumulated products


# ---------------------------------------------------------------------------------------------------------- paths
class Path:
    """Straight pieces and arcs in the plane, by arc length."""

    def __init__(self):
        self.pieces = []          # (kind, s0, length, data)
        self.length = 0.0

    def line(self, p0, p1):
        p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
        L = float(np.linalg.norm(p1 - p0))
        self.pieces.append(("line", self.length, L, (p0, (p1 - p0) / L)))
        self.length += L
        return self

    def arc(self, centre, r, a0, a1):
        L = abs(a1 - a0) * r
        self.pieces.append(("arc", self.length, L, (np.asarray(centre, float), r, a0, math.copysign(1, a1 - a0))))
        self.length += L
        return self

    def at(self, s):
        """(x, y, heading) at s (clamped to the path; past its end: straight on)."""
        for kind, s0, L, d in self.pieces:
            if s <= s0 + L or (kind, s0, L, d) == self.pieces[-1]:
                u = s - s0
                if kind == "line":
                    p, t = d
                    q = p + t * u
                    return q[0], q[1], math.atan2(t[1], t[0])
                c, r, a0, sg = d
                if u > L:                                    # past the end of a final arc: on along its tangent
                    a = a0 + sg * L / r
                    h = a + sg * math.pi / 2
                    return (c[0] + r * math.cos(a) + (u - L) * math.cos(h), c[1] + r * math.sin(a) +
                            (u - L) * math.sin(h), h)
                a = a0 + sg * max(u, 0.0) / r
                return c[0] + r * math.cos(a), c[1] + r * math.sin(a), a + sg * math.pi / 2
        raise ValueError("empty path")


@dataclass
class Lane:
    name: str
    path: Path
    speed: float
    z: float
    along: str = "x"                 # which product size lies along the travel: "x" (its length) or "y" (its width)
    turns: bool = False
    barrier: float | None = None     # a stopper: the front of an unreleased product stops here (metres of path)
    items: list = field(default_factory=list)


@dataclass
class Product:
    i: int
    state: str = "waiting"           # waiting, lane, xfer_up, xfer, xfer_down, held, falling, gone
    lane: Lane | None = None
    s: float = 0.0
    v: float = 0.0
    t0: float = 0.0
    yaw: float = 0.0
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    released: bool = False


def smooth(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


@dataclass
class Result:
    fps: int
    P: np.ndarray            # (frames, n, 3) float32: bottom centre
    yaw: np.ndarray          # (frames, n) float32
    alive: np.ndarray        # (frames, n) bool
    grip: np.ndarray         # (frames, 3): pad x, pad z (its face), holding 0/1
    pin: np.ndarray          # (frames,): stopper pin offset (0 up, -0.05 down)
    lift: np.ndarray         # (frames,): transfer strips offset (0 down, +0.025 up)
    spawn_t: np.ndarray      # (n,)
    gone_t: np.ndarray       # (n,)
    min_gap: float           # the smallest gap seen between two products on one lane (m)
    seconds: float           # the logic's own run time
    events: list = field(default_factory=list)   # (time, what, product): "B" onto B, "pin_down", "pin_up", "picked"


def line_layout(L):
    """The lanes of the test line (``make_conveyor.LINE``)."""
    top = L["top"]
    a = Lane("A belt", Path().line((L["spawn_x"], 0.0), L["transfer"]), 0.5, top, along="x")
    t = Lane("transfer", Path().line(L["transfer"], (L["b_x"], L["b_start_y"])), 0.5, top + 0.025, along="y")
    b = Lane("B rollers", Path().line((L["b_x"], L["b_start_y"]), (L["b_x"], L["pick_y"])), 0.4, top, along="y")
    b.barrier = L["stop_y"] - 0.015 - L["b_start_y"]
    cx, cy = L["curve_centre"]
    r = L["curve_r"]
    c = Lane("C outfeed", Path().line(L["place"], (L["c_straight_end_x"], L["place"][1]))
             .arc((cx, cy), r, -math.pi / 2, 0.0).line((cx + r, cy), (cx + r, L["c_end_y"])), 0.5, top,
             along="x", turns=True)
    return a, t, b, c


def run(L, n=200, fps=25, every=1.25, sub=4, gripper=None, max_s=None, seed=None):
    import time
    t_start = time.perf_counter()
    A, T, B, C = line_layout(L)
    lanes = (A, T, B, C)
    W, D, H = L["carton"]
    size = {"x": W, "y": D}
    g = dict(down=0.20, grip=0.06, up=0.20, across=0.35, release=0.06, back=0.35)
    g.update(gripper or {})
    rng = np.random.default_rng(seed) if seed is not None else None
    spawn_due = [0.5 + k * every + (rng.uniform(-0.3, 0.3) * every if rng is not None else 0.0) for k in range(n)]
    prods = [Product(k) for k in range(n)]
    dt = 1.0 / (fps * sub)
    pick = np.array([L["b_x"], L["pick_y"]])
    place = np.array(L["place"])
    z_up = L["gantry_z_up"]
    z_take = L["top"] + H
    grip = {"phase": "home", "t0": 0.0, "p": None, "x": pick[0], "z": z_up}
    pin = {"down": False, "t0": -10.0, "z": 0.0, "who": None}
    lift = {"z": 0.0}
    xfer = {"p": None}
    min_gap = 1e9
    events = []
    next_spawn = 0
    frames = []
    t = 0.0
    total = max_s or (0.5 + n * max(every, 2.5) + 60.0)

    def length(p, lane):
        return size[lane.along]

    def room_at_start(lane, need):
        if not lane.items:
            return True
        last = min(lane.items, key=lambda q: q.s)
        return last.s - length(last, lane) / 2 >= need

    def place_of(p):
        x, y, h = p.lane.path.at(p.s)
        p.x, p.y = x, y
        if p.lane.turns:
            p.yaw = h
        p.z = p.lane.z

    step = 0
    while t <= total + 1e-9:
        # --- spawn at the belt's start
        while next_spawn < n and spawn_due[next_spawn] <= t:
            if room_at_start(A, W + GAP):
                p = prods[next_spawn]
                p.state, p.lane, p.s, p.v, p.t0 = "lane", A, 0.0, A.speed, t
                A.items.append(p)
                place_of(p)
                next_spawn += 1
            else:
                break
        # --- every lane: front to back, keep the gap, the stopper, the end
        for lane in lanes:
            if lane is T:
                continue
            lane.items.sort(key=lambda q: -q.s)
            ahead = None
            for p in lane.items:
                Lp = length(p, lane)
                lim = lane.path.length
                if ahead is not None:
                    lim = min(lim, ahead.s - length(ahead, lane) / 2 - GAP - Lp / 2)
                if lane is A and xfer["p"] is not None and xfer["p"].s < D + GAP:
                    lim = min(lim, lane.path.length - W - GAP)       # the transfer is not clear yet
                if lane.barrier is not None and not p.released:
                    lim = min(lim, lane.barrier - Lp / 2) if p.s <= lane.barrier - Lp / 2 + 1e-6 else lim
                room = max(lim - p.s, 0.0)
                v = min(p.v + ACCEL * dt, lane.speed, math.sqrt(2 * ACCEL * room))
                p.s = min(p.s + v * dt, max(lim, p.s))
                p.v = v if p.s < lim - 1e-9 else 0.0
                if ahead is not None:
                    min_gap = min(min_gap, ahead.s - length(ahead, lane) / 2 - p.s - Lp / 2)
                place_of(p)
                ahead = p
        # --- A's end -> the transfer (one product at a time) -> B's start
        if xfer["p"] is None and A.items:
            front = max(A.items, key=lambda q: q.s)
            if front.s >= A.path.length - 1e-6 and front.v == 0.0:
                A.items.remove(front)
                front.state, front.t0, front.lane, front.s, front.v = "xfer_up", t, T, 0.0, 0.0
                xfer["p"] = front
        p = xfer["p"]
        if p is not None:
            if p.state == "xfer_up":
                lift["z"] = 0.025 * smooth((t - p.t0) / 0.2)
                if t - p.t0 >= 0.2:
                    p.state = "xfer"
            elif p.state == "xfer":
                room = T.path.length - p.s
                p.v = min(p.v + ACCEL * dt, T.speed, math.sqrt(2 * ACCEL * max(room, 0.0)))
                p.s = min(p.s + p.v * dt, T.path.length)
                if p.s >= T.path.length - 1e-6 and room_at_start(B, D + GAP):
                    p.state, p.t0 = "xfer_down", t
            elif p.state == "xfer_down":
                lift["z"] = 0.025 * (1 - smooth((t - p.t0) / 0.2))
                if t - p.t0 >= 0.2:
                    p.state, p.lane, p.s, p.v = "lane", B, 0.0, 0.0
                    B.items.append(p)
                    events.append((t, "B", p.i))
                    xfer["p"] = None
            if p.lane is T:
                x, y, _ = T.path.at(p.s)
                p.x, p.y, p.z = x, y, L["top"] + lift["z"]
            else:
                place_of(p)
        # --- the stopper: let the first product through when the pick place is free
        held = [q for q in B.items if not q.released and abs(q.s - (B.barrier - D / 2)) < 1e-6 and q.v == 0.0]
        free = all(not q.released for q in B.items) and grip["phase"] in ("home", "across", "place_down", "release",
                                                                            "place_up", "back")
        if held and free and not pin["down"]:
            q = held[0]
            q.released, pin["down"], pin["t0"], pin["who"] = True, True, t, q
            events.append((t, "pin_down", q.i))
        if pin["down"] and pin["who"] is not None:
            q = pin["who"]
            if q.s - D / 2 > B.barrier + 0.035:          # its back is past the pin: up again
                pin["down"], pin["t0"], pin["who"] = False, t, None
                events.append((t, "pin_up", q.i))
        u = smooth((t - pin["t0"]) / 0.12)
        pin["z"] = -0.05 * u if pin["down"] else -0.05 * (1 - u)
        # --- the gripper
        ph, gt = grip["phase"], t - grip["t0"]
        if ph == "home":
            at = [q for q in B.items if q.released and q.s >= B.path.length - 1e-6 and q.v == 0.0]
            if at:
                grip.update(phase="down", t0=t, p=at[0])
        elif ph == "down":
            grip["z"] = z_up + (z_take - z_up) * smooth(gt / g["down"])
            if gt >= g["down"]:
                grip.update(phase="grip", t0=t)
        elif ph == "grip":
            if gt >= g["grip"]:
                q = grip["p"]
                B.items.remove(q)
                q.state, q.lane = "held", None
                events.append((t, "picked", q.i))
                grip.update(phase="up", t0=t)
        elif ph == "up":
            grip["z"] = z_take + (z_up - z_take) * smooth(gt / g["up"])
            if gt >= g["up"]:
                grip.update(phase="across", t0=t)
        elif ph == "across":
            grip["x"] = pick[0] + (place[0] - pick[0]) * smooth(gt / g["across"])
            if gt >= g["across"] and room_at_start(C, W + GAP):
                grip.update(phase="place_down", t0=t)
        elif ph == "place_down":
            grip["z"] = z_up + (z_take - z_up) * smooth(gt / g["down"])
            if gt >= g["down"]:
                grip.update(phase="release", t0=t)
        elif ph == "release":
            if gt >= g["release"]:
                q = grip["p"]
                q.state, q.lane, q.s, q.v = "lane", C, 0.0, 0.0
                C.items.append(q)
                place_of(q)
                grip.update(phase="place_up", t0=t, p=None)
        elif ph == "place_up":
            grip["z"] = z_take + (z_up - z_take) * smooth(gt / g["up"])
            if gt >= g["up"]:
                grip.update(phase="back", t0=t)
        elif ph == "back":
            grip["x"] = place[0] + (pick[0] - place[0]) * smooth(gt / g["back"])
            if gt >= g["back"]:
                grip.update(phase="home", t0=t)
        q = grip["p"]
        if q is not None and q.state == "held":
            q.x, q.y, q.z = grip["x"], pick[1], grip["z"] - H
        # --- C's end: into the bin
        for q in list(C.items):
            if q.s >= C.path.length - 1e-6:
                C.items.remove(q)
                q.state, q.t0, q.v = "falling", t, C.speed
        for q in prods:
            if q.state == "falling":
                u = t - q.t0
                q.y = L["c_end_y"] + 0.5 * u - 0.0 * u
                q.z = L["top"] - 4.9 * u * u
                if q.z < 0.05:
                    q.state, q.t0 = "gone", t
        # --- one frame
        if step % sub == 0:
            frames.append([(q.x, q.y, q.z, q.yaw, q.state not in ("waiting", "gone")) for q in prods] +
                          [(grip["x"], grip["z"], float(grip["p"] is not None and grip["p"].state == "held"),
                            pin["z"], lift["z"])])
        if next_spawn >= n and all(q.state == "gone" for q in prods):
            if step % sub:
                frames.append([(q.x, q.y, q.z, q.yaw, False) for q in prods] + [frames[-1][n]])
            break
        t += dt
        step += 1
    F = len(frames)
    arr = np.array([[r[:5] for r in fr[:n]] for fr in frames], dtype=np.float64)
    tail = np.array([fr[n] for fr in frames], dtype=np.float64)
    spawn_t = np.array([q.t0 for q in prods])
    return Result(fps, arr[:, :, :3].astype(np.float32), arr[:, :, 3].astype(np.float32), arr[:, :, 4] > 0.5,
                  tail[:, :3].astype(np.float32), tail[:, 3].astype(np.float32), tail[:, 4].astype(np.float32),
                  spawn_t, np.zeros(n), float(min_gap), time.perf_counter() - t_start, events)


def overlaps(r, size, every=5):
    """The deepest overlap (m) of any two products drawn at the same frame (2-D boxes turned by their yaw, at the same
    height band), every ``every`` frames: 0 = never in each other."""
    W, D, H = size
    worst = 0.0
    hx, hy = W / 2, D / 2
    for f in range(0, r.alive.shape[0], every):
        idx = np.flatnonzero(r.alive[f])
        if len(idx) < 2:
            continue
        P = r.P[f, idx].astype(float)
        Y = r.yaw[f, idx].astype(float)
        for a in range(len(idx)):
            for b in range(a + 1, len(idx)):
                d = P[b] - P[a]
                if abs(d[2]) >= H or d[0] * d[0] + d[1] * d[1] > (W + D) ** 2:
                    continue
                axes = []
                for y in (Y[a], Y[b]):
                    axes += [(math.cos(y), math.sin(y)), (-math.sin(y), math.cos(y))]
                depth = 1e9
                for ax in axes:
                    def half(y):
                        return hx * abs(math.cos(y) * ax[0] + math.sin(y) * ax[1]) + \
                            hy * abs(-math.sin(y) * ax[0] + math.cos(y) * ax[1])
                    sep = abs(d[0] * ax[0] + d[1] * ax[1])
                    depth = min(depth, half(Y[a]) + half(Y[b]) - sep)
                worst = max(worst, depth)
    return worst


if __name__ == "__main__":
    import sys
    sys.path.insert(0, __file__.rsplit("/", 1)[0])
    from make_conveyor import LINE
    r = run(LINE, n=int(sys.argv[1]) if len(sys.argv) > 1 else 200)
    F, n = r.alive.shape
    print(f"{n} products, {F} frames ({F / r.fps:.0f} s), logic {r.seconds:.2f} s, min gap {r.min_gap * 1000:.1f} mm,"
          f" max on the line at once {int(r.alive.sum(1).max())}, all gone at the end: {not r.alive[-1].any()},"
          f" deepest overlap {overlaps(r, LINE['carton']) * 1000:.1f} mm")

