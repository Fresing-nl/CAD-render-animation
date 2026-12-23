"""Task 0629e, findings: five interchange shapes worked out as strips of road (line, heights, edges, which stretch is a
deck) and the ground round them. A prototype for the pictures and the numbers – no app code. Metres, right-hand traffic:
the east-bound carriageway lies south. Run: ~/venv/bin/python tasks/0629/motorway/layouts.py  -> a table."""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from fresing_render.core import path_c2 as C                          # noqa: E402

# half the motorway: reserve, inner strip, two lanes, hard shoulder
RES, STRIP, LANE, HARD = 2.0, 0.6, 3.6, 3.3
L1 = RES + STRIP                       # the inner lane's left edge
LE = L1 + 2 * LANE                     # the outer lane's right edge: a slip road's lane starts here
HALF = LE + HARD
RAMP_L, RAMP_R = 2.0, 3.6              # a slip road's edges from its lane's middle (left; right = lane + narrow shoulder)
AUX = LE + RAMP_L                      # the middle of the extra lane beside the motorway
UP = 6.9                               # m from road to road at a bridge: headroom + deck
R_LOOP = 75.0                          # CD 122 5.10: the least for a loop on to or off a motorway
FAR = 1500.0                           # the motorways run on this far, past the piece that is counted


def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def along(nodes, s):
    """Heights through (station, z) nodes, level at each."""
    out = np.full(np.shape(s), nodes[0][1], float)
    for (a, za), (b, zb) in zip(nodes, nodes[1:]):
        out = np.where(s > a, za + (zb - za) * smooth(a, b, s), out)
    return out


class Strip:
    def __init__(self, name, pts, z, left, right, kind, start=None, end=None, decks=(), line=None):
        ln = line or C.Line(pts, step=1.0, start_dir=start, end_dir=end)
        self.name, self.kind, self.xy, self.s, self.t = name, kind, ln.xy, ln.s, ln.t
        self.k = ln.k
        self.z = z(self) if callable(z) else np.full(len(self.s), float(z))
        self.left = np.broadcast_to(left(self) if callable(left) else left, self.s.shape).astype(float)
        self.right = np.broadcast_to(right(self) if callable(right) else right, self.s.shape).astype(float)
        self.deck = np.zeros(len(self.s), bool)
        for a, b in decks:
            self.deck |= (self.s >= a) & (self.s <= b)

    def at(self, o):
        """World points at offsets ``o`` (+ = left of the driving direction)."""
        o = np.broadcast_to(o, self.s.shape)
        return np.column_stack([self.xy[:, 0] - self.t[:, 1] * o, self.xy[:, 1] + self.t[:, 0] * o, self.z])

    @property
    def grade(self):
        return float(np.abs(np.diff(self.z) / np.maximum(np.diff(self.s), 1e-6)).max())

    @property
    def tightest(self):
        k = np.abs(self.k).max()
        return 1 / k if k > 1e-6 else math.inf


def rot(p, q):
    """Turned by q quarter turns anticlockwise."""
    p = np.asarray(p, float).reshape(-1, 2)
    for _ in range(q % 4):
        p = np.column_stack([-p[:, 1], p[:, 0]])
    return p


def motorway(name, a, b, z=0.0, decks=(), half=HALF):
    return Strip(name, [a, b], z, half, half, "motorway", decks=decks)


def ramp(name, pts, z, q=0, mains=(), decks=(), start=None, end=None):
    """A slip road; ``mains`` = the motorways (q of their axis) whose outer lane bounds its left edge at its ends."""
    P = rot(pts, q)
    d0 = rot([start], q)[0] if start else None
    d1 = rot([end], q)[0] if end else None

    def left(st):
        out = np.full(len(st.s), RAMP_L)
        for axis, near in mains:                       # axis 0: the motorway along x, 1: along y
            axis = (axis + q) % 2
            off = np.abs(st.xy[:, 1 - axis])
            par = np.abs(st.t[:, axis]) > 0.97
            half = st.s < st.s[-1] / 2 if near == 0 else st.s >= st.s[-1] / 2
            out = np.where(par & half & (off < LE + RAMP_L), off - LE, out)
        return out
    return Strip(name, P, z, left, RAMP_R, "ramp", d0, d1, decks)


def arc(cx, cy, r, a0, a1, n):
    a = np.radians(np.linspace(a0, a1, n))
    return list(zip(cx + r * np.cos(a), cy + r * np.sin(a)))


def ns_z(top=UP, far=290.0, near=45.0):
    return lambda st: top * smooth(far, near, np.abs(st.xy[:, 1]))


def like(f_main, z_free):
    return lambda st: z_free(st)


def loop(turn, r, lt=45.0, head=0.0, step=5.0):
    """A bend to the right over ``turn`` degrees with transition curves of ``lt`` m: points every ``step`` m from (0, 0)."""
    n = math.radians(turn) * r - lt                    # the round part
    L = n + 2 * lt
    m = int(L / 0.1)
    s = (np.arange(m) + 0.5) * L / m
    k = np.minimum(np.minimum(s / lt, 1), (L - s) / lt) / r
    h = math.radians(head) - np.cumsum(k) * L / m
    P = np.vstack([[0, 0], np.cumsum(np.column_stack([np.cos(h), np.sin(h)]), axis=0) * L / m])
    return P[np.linspace(0, m, int(round(L / step)) + 1).round().astype(int)]


def straight(a, b, step=5.0):
    n = max(1, int(round(math.dist(a, b) / step)))
    return [tuple(np.array(a) + (np.array(b) - np.array(a)) * i / n) for i in range(n)]


# ---- the shapes: each returns (strips, roundabouts [(x, y, z, r)], extent)

def diamond():
    yr, rr = 82.0, 20.0
    side = Strip("side road", [(0, -900), (0, 900)], ns_z(far=300, near=100), 3.75, 3.75, "road",
                 decks=[(900 - 24, 900 + 24)])
    S = [motorway("motorway", (-FAR, 0), (FAR, 0)), side]
    a = 0.35
    off = [(-500, -LE + 1.8), (-425, -AUX), (-330, -AUX), (-240, -20.5), (-130, -48),
           (-rr * math.cos(a), -yr + rr * math.sin(a))]
    on = [(x * -1, y) for x, y in off][::-1]
    zoff = lambda st: along([(130, 0), (st.s[-1] - 12, UP)], st.s)
    zon = lambda st: along([(12, UP), (st.s[-1] - 130, 0)], st.s)
    for q in (0, 2):
        S.append(ramp(f"off {q}", off, zoff, q, [(0, 0)], start=(1, 0)))
        S.append(ramp(f"on {q}", on, zon, q, [(0, 1)], end=(1, 0)))
    return S, [(0, -yr, UP, rr), (0, yr, UP, rr)], (560, 330)


def half_clover():
    r = R_LOOP
    yr, rr = AUX + 2 * r + 4, 20.0
    side = Strip("side road", [(0, -900), (0, 900)], ns_z(far=430, near=195), 3.75, 3.75, "road",
                 decks=[(900 - 24, 900 + 24)])
    S = [motorway("motorway", (-FAR, 0), (FAR, 0)), side]
    B = loop(180, r) + (62, -AUX)
    yr = -B[-1][1] + 5
    off = [(-150, -LE + 1.8), (-80, -AUX), (-40, -AUX)] + straight((-10, -AUX), B[0]) + [tuple(q) for q in B] + \
        [(38, -yr + 5), (rr * 0.97, -yr + 5)]
    on = [(rr * 0.9, -yr - 9), (95, -yr - 20), (180, -yr - 6), (270, -115), (355, -54), (430, -AUX - 5), (490, -AUX),
          (540, -AUX), (600, -LE + 1.8)]
    zoff = lambda st: along([(170, 0), (st.s[-1] - 12, UP)], st.s)
    zon = lambda st: along([(12, UP), (st.s[-1] - 170, 0)], st.s)
    for q in (0, 2):
        S.append(ramp(f"off {q}", off, zoff, q, [(0, 0)], start=(1, 0)))
        S.append(ramp(f"on {q}", on, zon, q, [(0, 1)], end=(1, 0)))
    return S, [(0, -yr, UP, rr), (0, yr, UP, rr)], (610, 440)


def trumpet():
    r, w = R_LOOP, 6.4
    n = FAR
    stem_z = lambda st: UP * smooth(300, 60, st.xy[:, 1])
    half = lambda st: w + (HALF - w) * smooth(150, 260, st.xy[:, 1])
    stem = Strip("motorway that ends here", [(0, n), (0, -34)], stem_z, half, half, "motorway", decks=[(n - 24, n + 24)])
    S = [motorway("motorway", (-FAR, 0), (FAR, 0)), stem]
    x0 = -(w - RAMP_R)
    cx, cy = x0 - r, -AUX - r - 6
    B = loop(270, r, head=-90.0)
    B = B + (x0, -AUX - B[-1][1])
    y0 = B[0][1]
    line = straight((x0, 10), (x0, y0)) + [tuple(q) for q in B] + straight(B[-1], (110, -AUX))[1:] + \
        [(120, -AUX), (155, -LE + 0.4), (190, -LE + 1.8)]
    zl = lambda st: along([(40, UP), (st.s[-1] - 215, 0)], st.s)
    S.append(ramp("loop: from the north to the east", line, zl, 0, [(0, 1)], start=(0, -1), end=(1, 0)))
    x1 = w - RAMP_R
    out = [(-560, -LE + 1.8), (-490, -AUX), (-410, -AUX), (-330, -26), (-248, -78), (-188, -150), (-105, -204), (-28, -182),
           (x1 - 1, -105), (x1, -40), (x1, -20)]
    zo = lambda st: along([(170, 0), (st.s[-1] - 22, UP)], st.s)
    S.append(ramp("round the loop: from the west to the north", out, zo, 0, [(0, 0)], start=(1, 0), end=(0, 1)))
    # right turns
    e = [(400, LE - 1.8), (330, AUX), (250, AUX), (160, 26), (80, 82), (34, 160), (AUX + 3, 250), (AUX, 310), (AUX, 360),
         (LE - 1.8, 420)]
    zz = lambda st: along([(150, 0), (st.s[-1] - 175, float(UP * smooth(300, 60, 250)))], st.s) * (st.xy[:, 1] < 250) + \
        UP * smooth(300, 60, st.xy[:, 1]) * (st.xy[:, 1] >= 250)
    S.append(ramp("from the east to the north", e, zz, 0, [(0, 0), (1, 1)], start=(-1, 0), end=(0, 1)))
    b = [(-x, y) for x, y in e][::-1]
    zb = lambda st: along([(175, float(UP * smooth(300, 60, 250))), (st.s[-1] - 150, 0)], st.s) * (st.xy[:, 1] < 250) + \
        UP * smooth(300, 60, st.xy[:, 1]) * (st.xy[:, 1] >= 250)
    S.append(ramp("from the north to the west", b, zb, 0, [(1, 0), (0, 1)], start=(0, -1), end=(-1, 0)))
    return S, [], (570, 540)


def _clover(loops, flyovers, n=660):
    z_ns = ns_z()
    main_z = lambda st: UP * smooth(290, 45, np.abs(st.xy[:, 1]))
    S = [motorway("motorway", (-FAR, 0), (FAR, 0)),
         Strip("second motorway", [(0, -FAR), (0, FAR)], z_ns, HALF, HALF, "motorway", decks=[(FAR - 24, FAR + 24)])]
    c = AUX + R_LOOP
    for q in loops:                                    # q 0: from the west to the north, south-east of the middle
        B = loop(270, R_LOOP)
        B = B + (AUX - B[-1][0], -AUX)                 # ends beside the second motorway, heading along it
        P = [(-250, -LE + 1.8), (-180, -AUX), (-120, -AUX)] + straight((-80, -AUX), B[0])[0:] + [tuple(q_) for q_ in B] + \
            straight(B[-1], (AUX, 80))[1:] + [(AUX, 120), (AUX, 180), (LE - 1.8, 250)]
        c = B[0][0]

        def z(st, q=q):
            m = main_z(st)
            s0, s1 = 250 + c, st.s[-1] - 250 - c
            z0, z1 = np.interp(s0, st.s, m), np.interp(s1, st.s, m)
            if q % 2 == 0:                             # leaves the level motorway, joins the one that rises
                return np.where(st.s < s0, 0.0, np.where(st.s > s1, m, z1 * smooth(s0, s1, st.s)))
            return np.where(st.s < s0, m, np.where(st.s > s1, 0.0, z0 * (1 - smooth(s0, s1, st.s))))
        # over the bridge itself the extra lane is part of the deck
        st = ramp(f"loop {q}", P, z, q, [(0, 0), (1, 1)], start=(1, 0), end=(0, 1))
        ns = np.abs(st.xy[:, 0]) < HALF + 3
        st.deck |= ns & (np.abs(st.xy[:, 1]) < 24) & (st.z > UP * 0.8)
        S.append(st)
    for q in range(4):                                 # the right turns
        P = [(-560, -LE + 1.8), (-490, -AUX), (-410, -AUX), (-330, -30), (-240, -110), (-175, -175), (-110, -240), (-30, -330),
             (-AUX, -410), (-AUX, -490), (-LE + 1.8, -560)]
        S.append(ramp(f"right {q}", P, lambda st: np.zeros(len(st.s)), q, [(0, 0), (1, 1)], start=(1, 0), end=(0, -1)))
    for q in flyovers:                                 # q 1: from the south to the west, over both, through the south-west
        P = [(-800, -LE + 1.8), (-730, -AUX), (-660, -AUX), (-580, -27), (-500, -33), (-420, -31), (-330, -6), (-225, 62),
             (-128, 128), (-62, 225), (6, 330), (31, 420), (33, 500), (27, 580), (AUX, 660), (AUX, 730), (LE - 1.8, 800)]
        top = UP + 1.3

        def z(st):
            n = st.s[-1]
            return along([(190, 0), (440, top), (n / 2, top + 0.6), (n - 440, top), (n - 190, 0)], st.s)
        st = ramp(f"flyover {q}", P, z, q, [(0, 0), (1, 1)], start=(1, 0), end=(0, 1))
        st.deck |= (st.z > 4.6)
        S.append(st)
    return S, [], (n, n)


def clover():
    return _clover((0, 1, 2, 3), ())


def clover_flyovers():
    return _clover((1, 3), (0, 2), 820)


SHAPES = {"diamond": diamond, "half_clover": half_clover, "trumpet": trumpet, "clover": clover,
          "clover_flyovers": clover_flyovers}


def ground(strips, rounds, X, Y):
    """The ground: flat land with a little swell, banks 1 : 2 up to every road that is not on a deck, kept 12 cm under it."""
    H = -0.5 + 0.35 * np.sin(X / 90.0 + 1) * np.cos(Y / 70.0)
    P = np.column_stack([X.ravel(), Y.ravel()])
    out = H.ravel().astype(float)
    order = sorted(strips, key=lambda s: {"road": 0, "ramp": 1, "motorway": 2}[s.kind])
    big = np.full(len(P), -1e9)
    cut = np.full(len(P), 1e9)
    cover = np.full(len(P), np.inf)
    for r in rounds:
        d = np.hypot(P[:, 0] - r[0], P[:, 1] - r[1]) - (r[3] + 2.5)
        big = np.maximum(big, r[2] - np.maximum(d, 0) / 2)
        cover = np.where(d < 0, np.minimum(cover, r[2]), cover)
    for st in order:
        keep = ~st.deck
        idx = np.flatnonzero(keep)
        for i0 in range(0, len(idx), 24):              # pieces of 24 m: only the points near each
            i = idx[i0:i0 + 25]
            if i[-1] - i[0] != len(i) - 1:
                i = i[:np.flatnonzero(np.diff(i) > 1)[0] + 1]
            q = st.xy[i]
            m = ((P[:, 0] > q[:, 0].min() - 40) & (P[:, 0] < q[:, 0].max() + 40) & (P[:, 1] > q[:, 1].min() - 40)
                 & (P[:, 1] < q[:, 1].max() + 40))
            n = np.flatnonzero(m)
            if not len(n):
                continue
            V = P[n][:, None, :] - q[None]
            j = np.argmin((V ** 2).sum(-1), axis=1)
            v = V[np.arange(len(n)), j]
            t = st.t[i][j]
            o = t[:, 0] * v[:, 1] - t[:, 1] * v[:, 0]
            a = np.abs(t[:, 0] * v[:, 0] + t[:, 1] * v[:, 1])
            side = np.where(o > 0, st.left[i][j], st.right[i][j])
            d = np.hypot(np.maximum(np.abs(o) - side - 1.2, 0), np.maximum(a - 0.6, 0))
            z = st.z[i][j]
            big[n] = np.maximum(big[n], z - d / 2)
            cut[n] = np.minimum(cut[n], z + d / 1.5)
            cover[n] = np.where(d <= 0, np.minimum(cover[n], z), cover[n])
    out = np.minimum(np.maximum(out, big), cut)
    out = np.where(np.isfinite(cover), np.minimum(out, cover) - 0.14, out)
    return out.reshape(X.shape)


if __name__ == "__main__":
    print(f"motorway {2 * HALF:.1f} m wide; slip road {RAMP_L + RAMP_R:.1f} m")
    for k, f in SHAPES.items():
        S, rd, ext = f()
        rs = [s for s in S if s.kind == "ramp"]
        print(f"{k:16s} {2 * ext[0]:.0f} x {2 * ext[1]:.0f} m drawn; slip roads {len(rs)}, {sum(s.s[-1] for s in rs):.0f} m; "
              f"deck {sum(s.deck.sum() for s in S)} m; steepest {max(s.grade for s in S) * 100:.1f} %; "
              f"tightest {min(s.tightest for s in rs):.0f} m")
        for s in rs[:9]:
            print(f"      {s.name:44s} {s.s[-1]:5.0f} m  R {s.tightest:5.0f}  {s.grade * 100:4.1f} %  deck {s.deck.sum()}")
