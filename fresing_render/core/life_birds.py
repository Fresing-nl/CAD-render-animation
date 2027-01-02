"""Bird rig, from our 0806 herring gull made by ourselves – plain numbers, no Blender, nothing copied from any model.

``mesh(pose)`` -> (points, faces, colours). x forward, y left, z up, metres. A pose is a dict:
``fold`` 0 open … 1 folded, ``inner`` / ``hand`` = the angle of arm and hand above the horizon (deg), ``sweep`` = how far
the wrist is bent back (0 … 1), ``twist`` (deg, the hand's nose-down turn on the downstroke), ``neck`` 0 stretched for
flight … 1 up for standing, ``look`` (deg, head to the left), ``legs`` 0 tucked … 1 standing, ``crouch`` 0 … 1.
Sizes: span 1.35 m, length 0.58 m (herring gull). ``lite`` = the far form (about 60 triangles)."""

import math

import numpy as np

WHITE, GREY, BLACK = (0.80, 0.80, 0.78), (0.33, 0.36, 0.40), (0.018, 0.018, 0.02)
BILL, RED, PINK, EYE = (0.72, 0.45, 0.05), (0.55, 0.03, 0.02), (0.60, 0.33, 0.28), (0.01, 0.01, 0.01)
STAND_Z = 0.235                                      # the body's origin above the ground when it stands

FLIGHT = [  # x, z, half width, half height
    (-0.200, 0.008, 0.012, 0.010), (-0.160, 0.004, 0.030, 0.022), (-0.105, -0.004, 0.050, 0.042),
    (-0.040, -0.010, 0.066, 0.060), (0.030, -0.010, 0.072, 0.066), (0.090, -0.004, 0.064, 0.060),
    (0.140, 0.006, 0.048, 0.047), (0.178, 0.014, 0.040, 0.040), (0.212, 0.020, 0.039, 0.040),
    (0.243, 0.020, 0.032, 0.033), (0.262, 0.015, 0.018, 0.021), (0.272, 0.012, 0.0095, 0.014),
    (0.300, 0.009, 0.0080, 0.0125), (0.318, 0.004, 0.0050, 0.0090), (0.325, -0.006, 0.0020, 0.0030)]
STAND = [
    (-0.200, 0.020, 0.012, 0.010), (-0.160, 0.016, 0.032, 0.024), (-0.105, 0.006, 0.054, 0.046),
    (-0.040, -0.002, 0.070, 0.066), (0.030, 0.004, 0.076, 0.074), (0.082, 0.030, 0.066, 0.068),
    (0.112, 0.078, 0.047, 0.050), (0.122, 0.122, 0.038, 0.040), (0.140, 0.158, 0.038, 0.039),
    (0.168, 0.168, 0.031, 0.032), (0.186, 0.163, 0.018, 0.021), (0.196, 0.160, 0.0095, 0.014),
    (0.223, 0.154, 0.0080, 0.0125), (0.241, 0.147, 0.0050, 0.0090), (0.247, 0.137, 0.0020, 0.0030)]


class Buf:
    def __init__(self):
        self.p, self.f, self.c, self.n = [], [], [], 0

    def add(self, pts, faces, cols):
        pts = np.asarray(pts, float)
        cols = np.broadcast_to(np.asarray(cols, float), (len(pts), 3))
        self.p.append(pts)
        self.c.append(cols)
        self.f += [tuple(i + self.n for i in q) for q in faces]
        self.n += len(pts)

    def out(self):
        return np.concatenate(self.p), self.f, np.concatenate(self.c)


def _grid(a, b, wrap=False):
    f = []
    for i in range(a - 1):
        for j in range(b if wrap else b - 1):
            f.append((i * b + j, i * b + (j + 1) % b, (i + 1) * b + (j + 1) % b, (i + 1) * b + j))
    return f


def _rot(axis, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    x, y, z = axis
    return np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s],
                     [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s],
                     [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])


def body(b: Buf, neck, look, sides=14):
    A = np.array(FLIGHT) * (1 - neck) + np.array(STAND) * neck
    c = A[:, :2]
    t = np.gradient(c, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    pts, cols = [], []
    H = _rot((0, 0, 1), look)
    piv = np.array([A[7, 0], 0, A[7, 1]])
    for i, (x, z, w, h) in enumerate(A):
        nx, nz = -t[i, 1], t[i, 0]
        ring = np.stack([x + nx * h * np.sin(a), w * np.cos(a), z + nz * h * np.sin(a)], 1)
        if i >= 7:
            k = min((i - 6) / 2.0, 1.0)
            R = _rot((0, 0, 1), look * k) if k < 1 else H
            ring = (ring - piv) @ R.T + piv
        pts.append(ring)
        for s in np.sin(a):
            if i >= 11:
                cols.append(RED if i == 12 and s < -0.5 else BILL)
            elif 1 < i < 6 and s > 0.15:
                cols.append(GREY)
            else:
                cols.append(WHITE)
    b.add(np.concatenate(pts), _grid(len(A), sides, True), cols)
    # eyes
    for sy in (1, -1):
        e = np.array([A[9, 0] - 0.002, sy * A[9, 2] * 0.93, A[9, 1] + 0.010])
        e = (e - piv) @ H.T + piv
        q = [e + 0.0055 * np.array(d) for d in ((1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
        b.add(q, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 0, 5), (2, 1, 5), (3, 2, 5), (0, 3, 5)], EYE)


def feather(b: Buf, root, d, w, n, L, W, cols, droop=0.0):
    """One feather: a strip of 5 x 3 points along ``d``, ``w`` = across, ``n`` = up; cols = (shaft, tip) pairs."""
    s = np.array([0.0, 0.3, 0.62, 0.86, 1.0])
    half = W * np.array([0.35, 0.5, 0.5, 0.38, 0.08])
    pts, c = [], []
    for k in range(5):
        mid = root + d * L * s[k] - n * droop * L * s[k] ** 2
        for e in (-1, 0, 1):
            pts.append(mid + w * half[k] * e + n * (0.0025 if e == 0 else 0.0))
            c.append(cols[k])
    b.add(pts, _grid(5, 3), c)


def wing(b: Buf, side, pose):
    fold = pose["fold"]
    f = max(fold, 0.55 * pose.get("sweep", 0.0) * (1 - fold))
    # the wing's flat picture: (forward, outward) of shoulder, elbow, wrist, tip; angles measured from outward to forward
    def ang(open_deg, closed_deg):
        return math.radians(open_deg + (closed_deg - open_deg) * f)
    aH, aF, aT = ang(-20, -84), ang(27, 80), ang(-13, -86)
    lH, lF, lT = 0.135, 0.180, 0.140
    P = [np.zeros(2)]
    for a, L in ((aH, lH), (aF, lF * (1 - 0.35 * fold)), (aT, lT)):
        P.append(P[-1] + L * np.array([math.sin(a), math.cos(a)]))
    # planes: folded = against the body's side
    def plane(deg):
        q = math.radians(deg)
        out = np.array([0, side * math.cos(q), math.sin(q)])
        up = np.array([0, -side * math.sin(q), math.cos(q)])
        return out, up
    inner = pose["inner"] * (1 - fold) - 62 * fold
    hand = pose["hand"] * (1 - fold) - 66 * fold
    fwd0 = np.array([1.0, 0, 0])
    S0 = np.array([0.075, side * (0.046 + 0.012 * fold), 0.036 + 0.022 * fold]) + np.array([0.0, 0, 0.012]) * pose["neck"]
    o1, u1 = plane(inner)
    o2, u2 = plane(hand)

    def at(j, k):                                   # a point on bone j (0 upper arm, 1 forearm, 2 hand) at share k
        p = P[j] * (1 - k) + P[j + 1] * k
        wr = P[2]
        if j < 2:
            q = S0 + fwd0 * p[0] + o1 * p[1]
            m = max(0.0, (j + k - 1.4) / 1.2)
        else:
            q = S0 + fwd0 * wr[0] + o1 * wr[1] + fwd0 * (p[0] - wr[0]) + o2 * (p[1] - wr[1])
            m = min(1.0, 0.5 + k)
        o = o1 * (1 - m) + o2 * m
        o = o / np.linalg.norm(o)
        up = u1 * (1 - m) + u2 * m
        return q, o, up / np.linalg.norm(up), m

    tw = pose.get("twist", 0.0)
    # stations: (bone, share, open angle back->out (deg), feather length, width, kind)
    st = []
    for k in np.linspace(0.15, 0.95, 5):
        st.append((0, k, -6 + 6 * k, 0.150 + 0.02 * k, 0.050, "T"))
    for i, k in enumerate(np.linspace(0.05, 0.97, 13)):
        st.append((1, k, 2 + 8 * k, 0.172 - 0.018 * k, 0.034, "S"))
    prim = np.linspace(0, 1, 10)
    for i, k in enumerate(prim):
        st.append((2, 0.05 + 0.95 * k, 14 + 60 * k ** 0.9, 0.165 + 0.115 * k ** 0.8 - 0.03 * k ** 8, 0.068 - 0.026 * k, "P%d" % i))
    lead = []
    for i, (j, k, a, L, W, kind) in enumerate(st):
        q, o, up, m = at(j, k)
        a = math.radians(a * (1 - f) + (-3 if kind[0] != "P" else 2 + 3 * k) * f)
        d = -fwd0 * math.cos(a) + o * math.sin(a)
        wv = fwd0 * math.sin(a) + o * math.cos(a)
        if tw:
            R = _rot(o, side * tw * m)
            d, up2 = R @ d, R @ up
            wv = R @ wv
        else:
            up2 = up
        if kind[0] == "P":
            n = int(kind[1])
            LL = L * (1.0 if fold < 0.5 else 1.0)
            if n >= 5:
                dark = 0.62 if n == 5 else (0.4 if n == 6 else 0.2)
                cs = [GREY if s < dark else BLACK for s in (0.0, 0.3, 0.62, 0.86)] + [WHITE]
                if n == 9:
                    cs[3] = WHITE
            else:
                cs = [GREY, GREY, GREY, WHITE, WHITE]
        else:
            LL = L
            cs = [GREY, GREY, GREY, WHITE, WHITE]
        z = up2 * (-0.00027 * i + 0.009 if fold < 0.5 else 0.0009 * (len(st) - i) + 0.004)
        feather(b, q + z - up2 * 0.004, d, wv, up2, LL, W, cs, droop=0.05 - pose.get("load", 0.0) * 0.09 * m)
        lead.append((q, up2, d, L, i))
    # the covered front part: an aerofoil shell over the feather roots
    ch = np.array([0.0, 0.10, 0.35, 0.70, 1.0])
    th = np.array([0.0, 0.010, 0.016, 0.009, 0.0012])
    rings, cols = [], []
    for q, up2, d, L, i in lead:
        e = i / (len(lead) - 1)
        C = (0.140 - 0.025 * e) * (1 - 0.25 * fold)
        thick = 1.0 - 0.72 * e
        nose = q - d * 0.022 * (1 - 0.6 * e)
        top = [nose + d * C * x + up2 * t * thick for x, t in zip(ch, th)]
        bot = [nose + d * C * x - up2 * t * thick * 0.8 for x, t in zip(ch[::-1][1:-1], th[::-1][1:-1])]
        rings += top + bot
        tip = i >= 26
        cols += [WHITE if x < 0.05 else (BLACK if tip and x > 0.5 else GREY) for x in ch] + [WHITE] * 3
    b.add(rings, _grid(len(lead), 8, True), cols)


def closed_wing(b: Buf, s, neck=1.0):
    """The wing of a standing gull: a grey shell over the side and the back, the black tips crossed over the tail."""
    A = np.array(STAND)
    xs = np.linspace(0.088, -0.175, 11)
    rows, cols = [], []
    for i, x in enumerate(xs):
        k = i / 10.0
        z, w, h = (np.interp(x, A[:7, 0], A[:7, j]) for j in (1, 2, 3))
        lo = -28 + 40 * k ** 1.5 + 45 * (1 - k) ** 6                     # the lower edge climbs to the tail
        grow = 1.0 + 0.16 * math.sin(math.pi * min(1.0, 0.12 + k))
        out = 0.004 + 0.007 * math.sin(math.pi * k)
        for j, a in enumerate(np.linspace(lo, 91 - 8 * k, 9)):
            a = math.radians(a)
            rows.append((x - 0.010 * (1 - abs(j - 3) / 5.0), s * (w * grow + out) * math.cos(a) + s * 0.001, z + (h * grow + out) * math.sin(a)))
            cols.append(WHITE if (j == 0 and k > 0.15) or i == 10 else GREY)
    b.add(rows, _grid(11, 9), cols)
    for i in range(5):                               # the long tips
        d = np.array([-1.0, -s * (0.10 + 0.035 * i), 0.02 + 0.03 * i])
        d /= np.linalg.norm(d)
        w = np.array([0.0, s * 0.75, 0.66])
        feather(b, np.array([-0.120, s * (0.040 - 0.004 * i), 0.034 + 0.005 * i]), d, w, np.array([0, s * 0.66, 0.75]), 0.175 - 0.022 * i,
                0.026, [GREY, BLACK, BLACK, BLACK, WHITE], droop=0.02)


def tail(b: Buf, spread, neck):
    r = np.array([-0.150, 0, 0.004 + 0.012 * neck])
    for i in range(10):
        a = math.radians((i - 4.5) * (2.0 + 5.0 * spread))
        d = np.array([-math.cos(a), math.sin(a), 0.03])
        w = np.array([math.sin(a), math.cos(a), 0])
        feather(b, r + np.array([0, (i - 4.5) * 0.004, 0.0006 * abs(i - 4.5)]), d, w, np.array([0, 0, 1.0]), 0.135, 0.032,
                [WHITE] * 5)


def tube(b, a, c, r, col, n=6):
    a, c = np.asarray(a, float), np.asarray(c, float)
    d = (c - a) / np.linalg.norm(c - a)
    u = np.cross(d, (0.0, 1.0, 0.0) if abs(d[1]) < 0.9 else (1.0, 0, 0))
    u /= np.linalg.norm(u)
    v = np.cross(d, u)
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    ring = np.outer(np.cos(t), u) + np.outer(np.sin(t), v)
    b.add(np.concatenate([a + ring * r, c + ring * r]), _grid(2, n, True), col)


def legs(b, legs, crouch):
    for s in (1, -1):
        if legs <= 0.0:                               # tucked under the tail
            tube(b, (-0.05, s * 0.025, -0.055), (-0.175, s * 0.022, -0.018), 0.005, PINK)
            b.add([(-0.17, s * 0.022, -0.018), (-0.215, s * 0.034, -0.012), (-0.22, s * 0.012, -0.012)], [(0, 1, 2)], PINK)
            continue
        z0 = -STAND_Z + crouch * 0.085                 # crouching lowers the body: the feet come nearer
        z0 = z0 * legs - 0.10 * (1 - legs)
        x0 = 0.010 - 0.10 * (1 - legs)
        hip, ankle = (0.0, s * 0.032, -0.055), (-0.028 - 0.04 * crouch, s * 0.034, (z0 - 0.055) / 2 + 0.005)
        foot = (x0, s * 0.036, z0 + 0.006)
        tube(b, hip, ankle, 0.0085, PINK)
        tube(b, ankle, foot, 0.0048, PINK)
        fx = np.array(foot)
        web = [fx, fx + (0.050, s * 0.024, -0.005), fx + (0.058, s * 0.002, -0.005), fx + (0.050, -s * 0.020, -0.005)]
        b.add(web, [(0, 1, 2), (0, 2, 3)], PINK)


def mesh(pose):
    p = dict(fold=0.0, inner=14.0, hand=-6.0, sweep=0.0, twist=0.0, neck=0.0, look=0.0, legs=0.0, crouch=0.0, load=0.0,
             spread=0.35)
    p.update(pose)
    b = Buf()
    body(b, p["neck"], p["look"])
    tail(b, p["spread"], p["neck"])
    for s in (1, -1):
        closed_wing(b, s) if p["fold"] >= 1.0 else wing(b, s, p)
    legs(b, p["legs"], p["crouch"])
    return b.out()


def lite(pose):
    """The far form: a body of 8 faces, wings of four flat pieces each."""
    p = dict(inner=14.0, hand=-6.0)
    p.update(pose)
    b = Buf()
    b.add([(0.32, 0, 0), (0.05, 0.07, 0), (0.05, 0, 0.065), (0.05, -0.07, 0), (0.05, 0, -0.07), (-0.27, 0.05, 0.005),
           (-0.27, -0.05, 0.005)],
          [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1), (1, 5, 2), (2, 5, 6), (2, 6, 3), (3, 6, 4), (4, 6, 5), (4, 5, 1)],
          WHITE)
    for s in (1, -1):
        a, h = math.radians(p["inner"]), math.radians(p["hand"])
        w = np.array([0.03 + 0.0, s * (0.04 + 0.29 * math.cos(a)), 0.03 + 0.29 * math.sin(a)])
        t = w + np.array([-0.17, s * 0.33 * math.cos(h), 0.33 * math.sin(h)])
        m = (w * 0.45 + t * 0.55)
        q = [(0.09, s * 0.04, 0.03), (-0.09, s * 0.04, 0.03), w + (0.08, 0, 0), w + (-0.12, 0, 0), m + (0.045, 0, 0),
             m + (-0.055, 0, 0), t]
        b.add(q, [(0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 6)], [GREY, GREY, GREY, GREY, GREY, GREY, BLACK])
    return b.out()


def flap(ph, amp=1.0):
    """The wing at ``ph`` (0 … 1, 0 = top of the stroke): down for the first 55 %, the hand trails the arm, the wrist
    bends on the way up. ``amp`` 0 = the glide, 1 = steady flapping, 1.6 = taking off."""
    g = 0.55
    q = ph / g * 0.5 if ph < g else 0.5 + (ph - g) / (1 - g) * 0.5      # the down stroke takes longer
    c = math.cos(2 * math.pi * q)
    c2 = math.cos(2 * math.pi * (q - 0.13))
    up = max(0.0, math.sin(2 * math.pi * (q - 0.5))) if q > 0.5 else 0.0
    dn = max(0.0, math.sin(2 * math.pi * q))
    a = min(amp, 1.0)
    return dict(inner=14 * (1 - a) + a * 8 + 27 * amp * c, hand=-6 * (1 - a) + a * -4 + 41 * amp * c2 - 10 * up * a,
                sweep=0.75 * up * a, twist=(12 * dn - 10 * up) * a, load=(dn - 0.6 * up) * a)


PH = 24                                              # pictures of one wing beat


GLIDE, STAND, UP = 72, 77, 85


def shape(index, far):
    if index < GLIDE:
        pose = flap(index % PH / PH, (1., .48, 1.32)[index // PH])
        if index >= PH * 2:
            pose.update(legs=.55, neck=.25, spread=.9)
    else:
        d = (index - GLIDE - 2) * 2
        pose = dict(inner=14 + d, hand=-6 + .6 * d, sweep=.025 * abs(d))
    return lite(pose) if far else mesh(pose)


def beats(t, rng):
    phase = (rng.random() + rng.uniform(2.5, 3.1) * t) % 1
    cycle = np.sin(2 * np.pi * t / rng.uniform(4., 7.) + rng.uniform(0, 6.28))
    glide = GLIDE + np.rint(2 + 2 * np.sin(3 * t + rng.random())).astype(int)
    return np.where(cycle < -.15, glide, (phase * PH).astype(int) + PH * (cycle < .35))
