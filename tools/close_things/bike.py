"""1034a - a Dutch city bike (gents' roadster), drive side to -y, riding to +x. Stands on its rear stand, the front wheel on z = 0. Sizes in mm.

The places of the frame's points were measured on a side photo (scale: the 40-635 tyre, 715 mm over all); tubes, threads and tyres are the
trade's own sizes. Sources and what is measured or guessed: tasks/1034/a/REF.md. Brake: a coaster hub - no cable, no rod; its arm is
clipped to the left chain stay. x and z in the frame's sheet: the rear axle is (0, 0).
"""
import math

import numpy as np

import cloth as C
import kit as K
import looks as L

# ------------------------------------------------------------ sizes
TYRE_R, TYRE_W, RIM_R = 357.5, 40., 317.5          # 40-635
BASE = 1122.                                       # rear to front axle
BB = (472., -59.)                                  # the crank axle
SEAT = (246., 459.)                                # top of the seat tube
HEAD = ((826., 492.), (890., 366.))                # the head tube's ends
TOPS = (((262., 420.), (836., 453.)), ((281., 377.), (856., 413.)))
DOWN = ((872., 392.), BB)
TUBE, TUBE2, HEAD_D, STAY, SEATSTAY = 28.6, 25.4, 34., 19., 14.
CRANK, CRANK_AT = 170., 161.                       # length, angle of the right crank
STAND_UP = 30.                                     # the stand lifts the rear tyre this far
GUARD_R, GUARD_W = 371., 57.                       # mudguards
SPOKES, SPOKE = 36, 2.
CASE_R, CASE_r, CASE_Y = 112., 47., (-29., -64.)   # the chain case
BAR = 22.2
CREAM, BLACK = (.56, .44, .27), (.0065, .0065, .007)


def p3(p, y=0.):
    return np.array((p[0], y, p[1]), float)


def polar(r, a, x0=0., y=0.):
    a = np.radians(a)
    return np.stack((x0 + r * np.cos(a), np.broadcast_to(y, np.shape(a)) + 0. * a, r * np.sin(a)), -1)


def round_y(profile, n, x0=0., **k):
    """Turned round the wheel's axle: profile = (radius, y)."""
    g = K.lathe(profile, n, **k)
    return K.Geo(np.c_[g.v[:, 0] + x0, -g.v[:, 2] * -1, g.v[:, 1]], [f[::-1] for f in g.f], g.r)


def flat_end(p, q, r, y_flat=True, length=26., n=14, t=4.):
    """A tube with its end pressed flat and drilled, as rack legs and stays have."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    d = (q - p) / np.linalg.norm(q - p)
    le = np.linalg.norm(q - p)
    s = np.array((0, .5 * (le - length - 18), le - length - 18, le - length - 9, le - length, le + 9))
    kx = np.array((1, 1, 1, 1.18, 1.38, 1.38))
    ky = np.array((1, 1, 1, .72, t / 2 / r, t / 2 / r))
    return K.sweep(p + d * s[:, None], K.circle(r, n), up=(0, 1, 0), size=np.c_[kx, ky])


def wheel(x0, rear, mats, rng):
    """Tyre, rim, 36 spokes laced over three, hub, valve."""
    tyre, white, rim, bright, steel, rub = mats
    parts = []
    # tyre: a casing with a tread of slanted blocks
    a = np.radians(np.linspace(-42, 222, K.level(21, 13, 7)))
    sec = np.c_[RIM_R + 22 + 18 * np.sin(a), TYRE_W / 2 * np.cos(a)]
    sec[:, 0] += np.where(np.sin(a) > .75, (np.sin(a) - .75) * 1.6, 0)
    n = K.level(200, 90, 30)
    g = round_y(sec, n / (1, .45, .2)[K.LEVEL] + .01)
    m = len(sec)
    if K.LEVEL == 0:
        i, j = np.divmod(np.arange(len(g.v)), m)
        phase = (i + np.abs(j - m // 2) * .8) % 6
        s = np.sin(a)[j]
        groove = ((phase < 1.6) & (s > .45) & (s < .985)) * 1.25 + (np.abs(np.abs(j - m // 2) - 3) < .5) * (s > .9) * 1.0
        c = np.stack((np.cos(np.arctan2(g.v[:, 2], g.v[:, 0])) * (RIM_R + 22), np.zeros(len(g.v)), np.sin(np.arctan2(g.v[:, 2], g.v[:, 0])) * (RIM_R + 22)), 1)
        d = g.v - c
        g.v = c + d * (1 - groove / np.linalg.norm(d, axis=1))[:, None]
    K.add("tyre", g.move(x0), tyre, smooth=50)
    for s in (1, -1):                      # the reflecting line on each side
        q = np.radians(20)
        r0, y0 = RIM_R + 22 + 18 * math.sin(q), TYRE_W / 2 * math.cos(q)
        line = [(r0 - 1.7, s * (y0 + .85)), (r0 - .2, s * (y0 + .75)), (r0 + 1.5, s * (y0 - .1))]
        K.add("tyre line", round_y(line, 128).move(x0), white, smooth=180, solid=(.25, 0) if K.LEVEL < 2 else None)
        if K.LEVEL == 0:                   # moulded on the wall: two fine ribs and the size
            for deg in (-14, -9.5, 34):
                q = np.radians(deg)
                rr, yy = RIM_R + 22 + 18 * math.sin(q), TYRE_W / 2 * math.cos(q)
                K.add("tyre rib", round_y([(rr - .55, s * (yy - .3)), (rr - .3, s * (yy + .4)), (rr + .3, s * (yy + .4)), (rr + .55, s * (yy - .3))], 160).move(x0), tyre, smooth=180)
            for turn, words in ((90, "40-635  (28 x 1 1/2)"), (270, "INFLATE TO 3.5 - 5 BAR")):
                w = K.letters(words, 4.2, .5, bold=.04, spacing=1.12)
                q = np.radians(6)
                rr, yy = RIM_R + 22 + 18 * math.sin(q), TYRE_W / 2 * math.cos(q)
                a_ = np.radians(turn) + s * w.v[:, 0] / rr
                w.v = np.c_[np.cos(a_) * (rr + w.v[:, 1]), s * (yy - .25 + w.v[:, 2] - np.abs(w.v[:, 1]) * .1), np.sin(a_) * (rr + w.v[:, 1])]
                K.add("tyre letters", K.outward(w).move(x0), tyre, smooth=0)
    # rim: rolled steel, hollow edges, a well between them
    p = [(RIM_R - 7, 0), (RIM_R - 6.4, 7), (RIM_R - 1, 11.5), (RIM_R + 3, 15), (RIM_R + 7.5, 15.4), (RIM_R + 8.8, 17.4), (RIM_R + 7, 19.6), (RIM_R + 2.5, 19.4), (RIM_R - 3, 16.2), (RIM_R - 7.8, 11),
         (RIM_R - 9.6, 5), (RIM_R - 9.8, 0)]
    p = K.fillet(p, 2.4, K.level(30, 90, 90))
    q = np.array([(r, -y) for r, y in p[::-1][1:]])
    line = np.vstack((p, q))
    K.add("rim", round_y(line, 128).move(x0), rim, smooth=50)
    # hub
    if rear:
        h = [(6, -38), (13, -38), (15, -36), (15, -31), (33, -29.5), (34, -28), (33, -26.5), (22, -25), (20, -20), (20, 14), (24, 18), (29, 22), (30, 27), (38, 28.5), (39, 30), (38, 31.5), (31, 33), (31, 38), (27, 41), (12, 42), (6, 42)]
        fl = (33.5 - 3.5, -28.), (38.5 - 3.5, 30.)
    else:
        h = [(6, -37), (11, -37), (13, -35.5), (13, -32), (19.5, -31), (20.5, -29.8), (19.5, -28.5), (11.5, -27), (9.5, -23), (9.5, 23), (11.5, 27), (19.5, 28.5), (20.5, 29.8), (19.5, 31), (13, 32), (13, 35.5), (11, 37), (6, 37)]
        fl = (17., -29.8), (17., 29.8)
    line = K.fillet(h, .9, K.level(30, 90, 90))
    K.add("hub", round_y(line, 40).move(x0), bright, smooth=40)
    sp, ni = [], []
    if K.LEVEL < 2:
        for i in range(SPOKES):
            side = i % 2
            t = 1 if (i // 2) % 2 else -1
            ar = i * 360 / SPOKES + 5
            r0, y0 = fl[side]
            sy = -1 if side == 0 else 1
            q = polar(r0, ar + t * 62, x0, y0)
            e = polar(RIM_R - 9.5, ar, x0, sy * 3.5)
            y1 = y0 + (2.6 * t)
            d = (e - (q + (0, 2.6 * t, 0)))
            d /= np.linalg.norm(d)
            line = K.fillet([q - (0, 2.2 * t, 0), q + (0, 2.6 * t, 0), e], [0, 2.2, 0], 30)
            sp.append(K.tube(line, SPOKE / 2, 7))
            sp.append(K.lathe([(0, -1), (2, -.6), (2, 0), (0, .3)], 10).at(K.look((0, t, 0), q - (0, 2.2 * t, 0))))
            ni.append(K.lathe([(1.3, -11), (2., -10.6), (2., -3), (3.2, -1.5), (3.2, 1), (0, 1)], 10).at(K.look(d, e)))
        K.add("spokes", K.join(sp), steel, smooth=50)
        K.add("nipples", K.join(ni), bright, smooth=50)
        av = 218 if rear else 193             # valve: a rim nut, the stem, the milled cap nut, a dust cap
        d = polar(1, av)
        g = K.lathe([(4, 0), (4, 14), (2.7, 14.4), (2.7, 24), (5.2, 24.5), (5.2, 31), (4.2, 32), (3.6, 33), (3.6, 41), (2.4, 43), (0, 43)], 18) + K.hexa(12, 3.5)
        K.add("valve", g.at(K.look(-d, polar(RIM_R - 9.5, av, x0))), bright, smooth=35)
        ax = K.thread(9.5, 26)
        for s in (1, -1):
            at = np.array((x0, s * (54 if not rear else 60), 0.))
            K.add("axle end", ax.at(K.look((0, s, 0), at)), steel)
            nut = K.washer(10.5, 5, 1.8) + K.hexa(15, 9).move(z=1.8)
            K.add("axle nut", nut.at(K.look((0, s, 0), at + (0, s * 2, 0), spin=17)), bright)
            K.add("axle", K.tube([(x0, s * 36, 0), (x0, s * 56, 0)], 4.7, 14), steel)
            K.add("cone", K.lathe([(6, 0), (10.5, 1), (10.5, 6), (7.5, 9), (7.5, 14), (6, 14)], 24).at(K.look((0, s, 0), (x0, s * (37 if not rear else 41), 0))), bright, smooth=35)


def guard(x0, a0, a1, mat, name, tail=None):
    """A mudguard: rolled strip with a beaded edge."""
    n = K.level(80, 34, 14)
    a = np.linspace(a0, a1, n)
    path = polar(GUARD_R, a, x0)
    t = np.linspace(-1, 1, K.level(17, 9, 5))
    prof = np.c_[-t * GUARD_W / 2 * (1 - .0 * abs(t)), -17 * np.abs(t) ** 2.3]
    prof = np.vstack((prof, prof[::-1] - np.c_[np.zeros(len(t)), np.ones(len(t))] * 1.))
    k = np.clip(np.minimum(np.arange(n), np.arange(n)[::-1]) / K.level(3, 1, 1), 0, 1)
    k = .55 + .45 * np.sqrt(1 - (1 - k) ** 2)
    c = np.array((x0, 0, 0))
    up = path - c
    up /= np.linalg.norm(up, axis=1, keepdims=True)
    g = K.sweep(path, prof, up=up, size=np.c_[k, np.ones(n)])
    K.add(name, g, mat, smooth=50)
    if K.LEVEL == 0:
        for s in (1, -1):
            side = np.cross(up, np.gradient(path, axis=0))
            side /= np.linalg.norm(side, axis=1, keepdims=True)
            q = path + side * (s * GUARD_W / 2 * k)[:, None] - up * 17.4
            K.add(name + " bead", K.tube(q, 1.5, 8), mat, smooth=180)


def lug(p, q, r, le=34., points=2, peak=9.):
    """A socket the tube is brazed into: a thin sleeve cut to points."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    d = (q - p) / np.linalg.norm(q - p)
    m = K.level(32, 16, 8)
    a = np.arange(m) * 2 * math.pi / m
    rows = [(r + 1.7, 0.), (r + 1.7, .8), (r + 1.6, .97), (r - .2, 1.)]
    v = []
    for rr, k in rows:
        z = (le + peak * np.cos(points * a)) * k
        v.append(np.c_[rr * np.cos(a), rr * np.sin(a), z])
    f = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(3) for j in range(m)]
    return K.Geo(np.vstack(v), f).at(K.look(d, p))


def coat_guard(side, mat, thread, hook):
    """The jacket guard: black vinyl sewn round a wire, hooked to the mudguard and stay; more cloth than wire, so it buckles."""
    nu, nv = K.level((54, 28), (30, 16), (12, 6))
    a0, a1 = 20., 114.
    def fn(u, v):
        a = a0 + (a1 - a0) * u
        # the lower edge: straight from the front corner to above the hub, then up along the rack's leg
        low = np.interp(u, (0, .16, .42, .72, .9, 1.), (300., 246., 205., 226., 283., 338.))
        r = low + (352. - low) * v
        p = polar(r, a, 0., 0.)
        return np.stack((p[..., 0], p[..., 1] + side * (31. + 3.2 * np.sin(v * math.pi)), p[..., 2]), -1)
    g = K.grid(fn, nu, nv)
    g.r = g.v[:, [0, 2, 1]].copy()
    rng = np.random.default_rng(4 + side)
    b = nv + 1
    i, j = np.divmod(np.arange(len(g.v)), b)
    pin = np.zeros(len(g.v))
    pin[(j == nv)] = 1
    pin[(i == 0) | (i == nu)] = 1
    pin[(j == 0) & (i % max(1, nu // 4) < 2)] = 1
    if K.LEVEL < 2:
        q = g.copy()
        q.v[:, 1] += side * np.abs(rng.normal(0, .3, len(q.v))) * (pin == 0)
        w = C.run(q, frames=34, pins=pin, stiff=40, shear=30, bend=7., mass=.5, shrink=-.022, pressure=0., gravity=1., quality=6)
        # it may not reach the wheel: pushed out, never in
        w.v[:, 1] = side * np.maximum(np.abs(w.v[:, 1]), 24.)
        g = w
    K.add("coat guard", g, mat, smooth=180, solid=(.9, 0, "plain"))
    if K.LEVEL == 0:
        v = g.v.reshape(nu + 1, b, 3)
        edge = np.vstack((v[:, 0], v[-1, 1:]))
        K.add("coat guard hem", K.tube(K.even(edge, 120), 1.7, 8), mat, smooth=180)
        line = K.even(v[:, 2] * .55 + v[:, 1] * .45, 90)
        K.add("coat guard seam", K.stitches(line, (0, side, 0), 4.2, 3.1, .33, .5), thread, smooth=180)


def saddle(mat, under, thread):
    """A sprung comfort saddle: vinyl drawn over foam on a plastic shell."""
    nu, nv = K.level((34, 24), (22, 16), (10, 8))
    x_back, x_front = 112., 367.

    def fn(u, v):
        s = u
        end = np.sqrt(np.clip(1 - (1 - np.minimum(1, s / .16)) ** 2, 0, 1)) * np.sqrt(np.clip(1 - np.maximum(0, (s - .90) / .10) ** 2, 0, 1))
        half = np.interp(s, (0, .12, .26, .42, .56, .72, 1.), (96, 105, 102, 74, 44, 28, 21))
        k = np.ones(7) / 7
        half = half * np.clip(end, .06, 1)
        top = np.interp(s, (0, .1, .22, .4, .6, .8, 1.), (560, 569, 570, 558, 548, 543, 528))
        drop = np.interp(s, (0, .1, .3, .6, 1.), (26, 44, 52, 42, 26)) * np.clip(end, .35, 1)
        t = v * math.pi
        y = half * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** .72
        z = top - drop + drop * np.abs(np.sin(t)) ** .62
        z = z - (1 - np.clip(end, 0, 1)) * 10
        # two seat bones' worth of padding, a slight hollow along the middle
        z = z - 3.4 * np.exp(-(y / 15) ** 2) * np.exp(-((s - .3) / .28) ** 2)
        z = z + 2.0 * np.exp(-((np.abs(y) - 52) / 24) ** 2) * np.exp(-((s - .2) / .14) ** 2)
        x = x_back + (x_front - x_back) * s
        return np.stack((x, y, z), -1)
    g = K.grid(fn, nu, nv)
    # smooth the control lines' corners along the length
    v = g.v.reshape(nu + 1, nv + 1, 3)
    for _ in range(K.level(5, 2, 0)):
        v[1:-1] = v[1:-1] * .5 + (v[:-2] + v[2:]) * .25
    g.v = v.reshape(-1, 3)
    g.r = np.c_[g.v[:, 0], g.v[:, 1] * 1.25, g.v[:, 2]]
    K.add("saddle cover", g, mat, smooth=180, solid=(2.2, -1), sub=K.level(1, 0, 0))
    rim = np.vstack((v[:, 0], v[-1, 1:-1], v[::-1, -1], v[0, 1:-1][::-1]))
    K.add("saddle edge", K.tube(K.even(rim, K.level(160, 60, 24), True), 2.3, 10, closed=True), mat, smooth=180)
    low = v[:, [0, -1]].copy()
    m = K.Geo(np.vstack((low[:, 0], low[:, 1])) + (0, 0, 4), [(i, i + 1, nu + 2 + i, nu + 1 + i) for i in range(nu)])
    K.add("saddle shell", m, under, smooth=60, solid=(2.5, 0))
    if K.LEVEL == 0:
        for q in (6, nv - 6):
            line = K.even(v[4:-3, q], 80)
            nrm = np.array((0, .72 if q < nv / 2 else -.72, .7))
            K.add("saddle seam", K.stitches(line, nrm, 3.6, 2.7, .36, .15), thread, smooth=180)


def build(tyres=CREAM, colour=BLACK, crank=CRANK_AT, seed=2):
    root = K.begin("Dutch city bike")
    rng = np.random.default_rng(seed)
    ink = L.paint("frame, stove enamel", colour, .11, peel=.016, chips=.25, dust=.5, coat=.8)
    rimink = L.paint("rim, enamel", colour, .16, peel=.01, chips=.2, dust=.45)
    chrome = L.chrome(wear=.22, dust=.3)
    steel = L.metal("steel, plated", (.58, .58, .57), .2, pits=.25, dust=.25)
    strapz = L.paint("bell strap, black", (.02, .02, .02), .3, chips=.35, dust=.3)
    alu = L.metal("aluminium, forged", (.60, .60, .60), .26, brushed=.001, dust=.25, stain=.2)
    tyre = L.rubber("tyre", tyres, .7, dust=.85, tint=(.25, .21, .15), grain=.8, depth=.02, size=40)
    white = L.ink("reflecting line", (.72, .73, .74), .35)
    rub = L.rubber("rubber black", (.016, .016, .017), .55, dust=.35)
    vinyl = L.leather("saddle vinyl", (.016, .016, .017), (.009, .009, .010), grain=.9, depth=.045, rough=.38, soil=.25, crease=.05, soil_colour=(.05, .045, .04))
    sheet = L.plastic("vinyl sheet", (.012, .012, .013), .16, grain=.55, depth=.006, shine=.2, dust=.55)
    plas = L.plastic("plastic black", (.017, .017, .018), .42, dust=.3)
    grey = L.plastic("band, reflecting grey", (.23, .225, .215), .45, grain=.4, depth=.02, dust=.2)
    whitep = L.paint("tail, white", (.68, .68, .66), .2, chips=.15, dust=.35)
    red = L.glass("lens red", (.75, .02, .015), .05)
    amber = L.glass("lens amber", (.9, .30, .02), .05)
    clear = L.glass("lens clear", (.98, .98, .97), .02)
    silver = L.metal("reflector", (.85, .85, .84), .03, dust=0)
    blackthread = L.thread("thread", (.02, .02, .021))
    lift = K.pivot("lift", (BASE, 0, 0))              # all that the stand lifts turns about the front axle
    K.ROOT = lift
    X = (BASE, 0, 0)

    wheel(0, True, (tyre, white, rimink, chrome, steel, rub), rng)
    wheel(BASE, False, (tyre, white, rimink, chrome, steel, rub), rng)

    # ---- the frame
    n = 24
    up = lambda a, b, r, **k: K.tube([a, b], r, n, **k)
    bb, seat = p3(BB), p3(SEAT)
    h0, h1 = p3(HEAD[0]), p3(HEAD[1])
    K.add("seat tube", up(bb, seat, TUBE / 2), ink)
    K.add("head tube", up(h0, h1, HEAD_D / 2), ink)
    for i, (a, b) in enumerate(TOPS):
        K.add("top tube", up(p3(a), p3(b), TUBE2 / 2), ink)
        a_, b_ = p3(a), p3(b)
        d = (b_ - a_) / np.linalg.norm(b_ - a_)
        for q, e in ((b_ - d * (HEAD_D / 2 - 2), -d), (a_ + d * (TUBE / 2 - 1), d)):
            K.add("lug", lug(q, q + e, TUBE2 / 2, 30 if i == 0 else 24), ink)
    K.add("down tube", up(p3(DOWN[0]), p3(DOWN[1]), TUBE / 2), ink)
    d = p3(DOWN[1]) - p3(DOWN[0])
    d /= np.linalg.norm(d)
    K.add("lug", lug(p3(DOWN[0]) + d * 13, p3(DOWN[1]), TUBE / 2, 34), ink)
    hd = (h1 - h0) / np.linalg.norm(h1 - h0)
    for q, e in ((h0, hd), (h1, -hd)):
        K.add("head lug", lug(q, q + e, HEAD_D / 2, 26, 2, 5), ink)
    for q, e in ((p3(TOPS[0][0]), 1), (p3(TOPS[1][0]), -1)):
        sd = (seat - bb) / np.linalg.norm(seat - bb)
        K.add("seat lug", lug(q - sd * e * 2, q + sd * e, TUBE / 2, 22 if e > 0 else 24, 2, 5), ink)
    K.add("bracket shell", K.tube([(BB[0], -36, BB[1]), (BB[0], 36, BB[1])], 21, 32), ink)
    for q in (seat, p3(DOWN[0])):
        dd = (q - bb) / np.linalg.norm(q - bb)
        K.add("lug", lug(bb + dd * 15, q, TUBE / 2, 26), ink)
    drop = np.array((0., 0., 0.))
    for s in (1, -1):
        # chain stay: oval by the tyre, round at the end
        path = K.fillet([(BB[0] - 10, s * 21, BB[1] + 1), (BB[0] - 90, s * 33, BB[1] * .82), (150, s * 46, -20), (26, s * 52, -4)], [0, 90, 160, 0], K.level(6, 20, 45))
        k = np.interp(K.lengths(path) / K.lengths(path)[-1], (0, .25, .6, 1), (1, .95, .85, .72))
        K.add("chain stay", K.tube(path, STAY / 2 * k, 18), ink, smooth=60)
        path = K.fillet([(SEAT[0] + 12, s * 13, SEAT[1] - 47), (212, s * 38, 346), (18, s * 51, 28)], [0, 70, 0], K.level(6, 20, 45))
        K.add("seat stay", K.tube(path, SEATSTAY / 2, 16), ink, smooth=60)
        o = K.loop([(34, -11), (22, 16), (4, 34), (-14, 22), (-20, -9), (-12, -14), (-4, -9), (8, -14)], [5, 8, 8, 8, 5, 3, 3, 4])
        g = K.plate([o], 5, .5, 2)
        g = K.Geo(np.c_[g.v[:, 0], g.v[:, 2] + s * 52.5, g.v[:, 1]], [f[::-1] for f in g.f], g.r)
        K.add("rear dropout", g, ink)
        K.add("brazing", K.bead([(27, s * 51, 32), (12, s * 51, 24)], 4.2), ink, smooth=60)
        K.add("brazing", K.bead([(36, s * 51.5, -5), (22, s * 51.5, -3)], 5.0), ink, smooth=60)
    for x, z, r_ in ((375 / 1.12, -44, 7), (228, 372, 6.5)):      # bridges carry the mudguard
        K.add("bridge", K.tube([(x, -36, z), (x, 36, z)], r_, 14), ink)

    # ---- fork, headset, stem, bars
    lh = np.linalg.norm(h1 - h0)
    crown = h1 + hd * 17
    K.add("lower head cup", K.lathe([(18, -5), (20.5, -4), (21.5, 2), (21.5, 6), (19.5, 8), (21.5, 9.5), (21.5, 13), (17, 14.5), (14, 14.5)], 40).at(K.look(hd, h1)), chrome, smooth=40)
    top = [(14, -14), (19, -13), (20.5, -11), (20.5, -4), (18, -2), (18, 5)]
    K.add("upper head cup", K.lathe([(18, -5), (20.5, -4), (21.5, 1), (21.5, 6), (20, 8), (20, 10), (22, 11), (22, 16), (18, 17), (14, 17)], 40).at(K.look(-hd, h0)), chrome, smooth=40)
    K.add("headset nut", K.hexa(36, 7).at(K.look(-hd, h0 - hd * 17.5, 12)), chrome)
    K.add("headset nut", K.hexa(36, 6).at(K.look(-hd, h0 - hd * 26, 31)), chrome)
    K.add("fork crown", K.tube([h1 + hd * 14, crown + hd * 12], 16.5, 28) + K.block(27, 82, 24, 7, 4).at(K.look(hd, crown + hd * 14)) if False else K.tube([h1 + hd * 14, crown + hd * 12], 16.5, 28), ink)
    side = np.array((0, 1, 0.))
    fwd = np.cross(side, hd) * -1
    fwd = fwd if fwd[0] > 0 else -fwd
    arch = [crown + hd * 26 + side * y - hd * z for y, z in ((-34, -6), (-31, 6), (-20, 15), (0, 18), (20, 15), (31, 6), (34, -6))]
    K.add("fork crown arch", K.sweep(K.curve(arch, K.level(24, 12, 6)), K.oval(15, 10, 18), up=fwd), ink, smooth=60)
    for s in (1, -1):
        a = crown + hd * 26
        line = [a + side * s * 34, a + hd * 90 + side * s * 36, a + hd * 185 + side * s * 40 + fwd * 1, np.array((1034, s * 46, 92)), np.array((1083, s * 50, 35)), np.array((BASE - 14, s * 52, 8.))]
        path = K.curve(line, K.level(30, 14, 7))
        k = np.interp(np.linspace(0, 1, len(path)), (0, .35, 1), (1, 1, .62))
        K.add("fork blade", K.sweep(path, K.oval(14.5, 9.5, 20), up=fwd, size=np.c_[k, np.interp(k, (.62, 1), (.78, 1))]), ink, smooth=60)
        o = K.loop([(-26, 6), (-14, 15), (6, 13), (13, 0), (6, -13), (-4, -13), (-14, -6)], [4, 6, 8, 8, 6, 3, 6])
        g = K.plate([o], 4.5, .5, 2)
        g = K.Geo(np.c_[g.v[:, 0] + BASE, g.v[:, 2] + s * 50, g.v[:, 1]], [f[::-1] for f in g.f], g.r)
        K.add("front dropout", g, ink)
    stem0, clamp = h0 - hd * 30, p3((784, 650))
    sd = (clamp - stem0) / np.linalg.norm(clamp - stem0)
    K.add("stem", K.tube([stem0, clamp - sd * 8], BAR / 2, 24), chrome)
    K.add("stem collar", K.lathe([(BAR / 2, 0), (14.5, 0), (15, 2), (15, 7), (14, 9), (BAR / 2, 9.5)], 32).at(K.look(sd, stem0 - sd * 1)), chrome)
    g = K.tube([clamp + (4, -21, 4), clamp + (4, 21, 4)], 17.5, 32)
    K.add("bar clamp", g, chrome, bevel=(2.5, 3, 40))
    K.add("bar clamp neck", K.lathe([(BAR / 2, -26), (13, -24), (14.5, -10), (15, 4)], 28).at(K.look(sd, clamp)), chrome)
    ear = K.block(24, 15, 12, 3, 3).turn("Y", 28).move(*(clamp + (-15, 0, -7)))
    K.add("clamp ear", ear, chrome)
    K.add("clamp bolt", (K.hexa(10, 6)).at(K.look((-.47, 0, -.88), clamp + (-18, 0, -13))), steel)
    c = clamp + (4, 0, 4)
    half = [c, c + (0, 32, 0), c + (13, 92, 19), c + (6, 170, 38), c + (-32, 236, 43), c + (-100, 268, 35), c + (-180, 280, 15), c + (-262, 288, -8)]
    h = K.curve(half, K.level(60, 26, 12))
    bar = np.vstack((h[::-1] * (1, -1, 1), h[1:]))
    K.add("handlebar", K.tube(bar, BAR / 2, 24), chrome, smooth=60)
    for s in (1, -1):
        q = h * (1, s, 1)
        sl = K.lengths(q)
        e = K.even(q[sl > sl[-1] - 122], K.level(90, 24, 8))
        t = np.linspace(0, 1, len(e))
        r = 15.2 + .8 * np.sin(t * math.pi) + (.75 * (np.sin(t * 122 / 6.2 * 2 * math.pi) > .25) * (t > .1) * (t < .9) if K.LEVEL == 0 else 0)
        r = np.where(t < .035, 17.4, r)
        r = np.where(t > .955, 18.6, r)
        r[0], r[-1] = 14, 13
        K.add("grip", K.tube(e, r, 24), rub, smooth=38)
    # bell: a spun dome with its thumb lever
    b = h[int(len(h) * .47)]
    if K.LEVEL < 2:
        bl = b + (0, 0, 17.5)
        K.add("bell dome", K.lathe(np.vstack(([(26.6, 0), (27.6, .8), (27.6, 2.2)], [(27. * math.cos(a) ** .82, 3.2 + 21. * math.sin(a) ** .92) for a in np.linspace(.02, math.pi / 2 - .02, K.level(26, 9, 5))], [(0, 24.2)])), 120).move(*bl), chrome, smooth=60, solid=(1.1, -1))
        K.add("bell base", K.lathe([(0, -1), (11, -1), (15, 1), (22.5, 2.2), (23, 3.2), (22, 3.4), (0, 3.4)], 60).move(*(bl + (0, 0, -3.6))), steel)
        along = h[int(len(h) * .47) + 1] - b
        along /= np.linalg.norm(along)
        K.add("bell strap", K.lathe([(BAR / 2, -6), (12.5, -6), (12.5, 6), (BAR / 2, 6)], 40).at(K.look(along, b)), strapz, bevel=(.3, 2, 40))
        # its two ears under the bar, drawn together by a screw
        side_ = np.cross(along, (0, 0, 1.))
        for o in (-2.2, 2.2):
            K.add("bell strap ear", K.sweep(np.array((b - (0, 0, 10.5), b - (0, 0, 21.))) + side_ * o, K.rect(12, 1.6, .5), up=side_), strapz, bevel=(.3, 2, 40))
        K.add("bell strap screw", K.screw(4, "pan", "slot").at(K.look(side_, b - (0, 0, 16.) + side_ * 3.)) + K.hexa(7, 3).at(K.look(-side_, b - (0, 0, 16.) - side_ * 3.)), steel)
        K.add("bell post", K.tube([b + (0, 0, 10), bl + (0, 0, 3)], 6.5, 20), steel)
        # the lever: pressed sheet on its own pin under the dome's rim, widening to a dished thumb plate
        lv = K.curve(np.array((bl + (-13, -8, -1.6), bl + (-24, -11, -1.6), bl + (-33, -13.5, 1.), bl + (-41, -15.5, 5.5), bl + (-46, -16.8, 6.4))), 28)
        k_ = np.linspace(0, 1, 28)
        K.add("bell lever", K.sweep(lv, K.rect(8, 1.6, .7, 30), up=(0, 0, 1), size=np.c_[np.interp(k_, (0, .35, .75, .93, 1), (1.05, .9, 1.7, 1.65, .9)), np.ones(28)]), chrome, smooth=60)
        K.add("bell lever pin", K.rivet(3.6, 1.6).move(*(bl + (-17, -9, -.6))), steel)
        K.add("bell screw", K.screw(5, "pan", "slot").move(*(bl + (0, 0, 24))), steel)

    # ---- seat post and saddle
    ax = (seat - bb) / np.linalg.norm(seat - bb)
    K.add("seat post", K.tube([seat - ax * 40, seat + ax * 52], 12.5, 24), chrome)
    K.add("seat clamp", K.lathe([(TUBE / 2, -15), (18, -15), (18.6, -13), (18.6, -1), (17.6, 0), (12.6, 0)], 32).at(K.look(ax, seat)), chrome, smooth=40)
    K.add("seat clamp bolt", K.tube([seat - ax * 8 + (-20, -13, -4), seat - ax * 8 + (-20, 13, -4)], 3, 12) + K.hexa(10, 5).at(K.look((0, -1, 0), seat - ax * 8 + (-20, -10, -4))), steel)
    K.add("clamp lug", K.block(13, 16, 14, 3).move(*(seat - ax * 8 + (-19, 0, -4))), chrome)
    st = seat + ax * 44
    K.add("saddle clip", K.tube([st + (0, -26, 3), st + (0, 26, 3)], 13, 28), steel, bevel=(2, 2))
    for s in (1, -1):
        K.add("saddle clip nut", K.nut_on(8).at(K.look((0, s, 0), st + (0, s * 26, 3))), steel)
        rail = K.fillet([(150, s * 58, 508), (176, s * 40, 506), st + (0, s * 20, 4), (300, s * 15, 510), (340, s * 9, 524)], [6, 20, 60, 30, 0])
        K.add("saddle rail", K.tube(rail, 3.5, 12), steel, smooth=60)
        if K.LEVEL < 2:
            axis = np.array([(150, s * 60, 472), (150, s * 60, 520)])
            axis = K.even(axis, 12)
            t = np.linspace(-1, 1, 12)
            line = K.coil(axis, 13 + 5.5 * t ** 2, 2.2, 9.5, per=16)
            K.add("saddle spring", K.wire_end(line, 2.3, 9), steel, smooth=180)
        K.add("spring yoke", K.sweep(K.fillet([(150, s * 74, 470), (150, 0, 470)], 0), K.rect(26, 3, 1), up=(0, 0, 1)), steel)
        K.add("spring strut", K.tube(K.fillet([(150, s * 30, 472), (168, s * 24, 480), st + (-4, s * 18, 0)], 14), 4, 12), steel, smooth=60)
    saddle(vinyl, plas, blackthread)

    # ---- mudguards, stays, lamps
    guard(0, 10, 138, ink, "rear mudguard")
    guard(0, 137, 186, whitep, "rear mudguard tail")
    guard(BASE, 92, 212, ink, "front mudguard")
    if K.LEVEL < 2:                      # the chromed tip
        a = np.linspace(91.2, 101, 14)
        q = polar(GUARD_R + .9, a, BASE)
        upv = q - np.array((BASE, 0, 0))
        upv /= np.linalg.norm(upv, axis=1, keepdims=True)
        t = np.linspace(-1, 1, 17)
        prof = np.c_[-t * (GUARD_W / 2 + 1), -17 * np.abs(t) ** 2.3 + .4]
        prof = np.vstack((prof, prof[::-1] - (0, .7)))
        k = np.r_[.5, .8, .95, np.ones(11)]
        K.add("mudguard tip", K.sweep(q, prof, up=upv, size=np.c_[k, np.ones(14)]), chrome, smooth=50)
    for x0, ang, wide in ((BASE, 190, 58), (0, 168, 64)):
        e = polar(GUARD_R - 14, ang, x0)
        for s in (1, -1):
            a = np.array((x0 + (-9 if x0 else -6), s * wide, 3 if x0 else 8))
            line = K.fillet([a, e + (0, s * (GUARD_W / 2 + 4), 0), e + (0, s * (GUARD_W / 2 + 4), 0) + polar(7, ang)], [0, 6, 0])
            K.add("mudguard stay", K.wire_end(line, 2.4, 10), ink, smooth=60)
            if K.LEVEL < 2:
                w = e + (0, s * (GUARD_W / 2 + 1), 0) + polar(4, ang)
                K.add("stay screw", K.rivet(4.5).at(K.look((0, s, 0), w + (0, s * 3, 0))), steel)
    # front lamp: a pressed bullet on a bracket from the headset
    lx = p3((929, 549))
    lamp = K.lathe([(0, -44), (10, -42), (22, -35), (31, -22), (35, -6), (36, 12), (36, 24), (34, 24)], 44).at(K.look((1, 0, -.04), lx))
    lampink = ink
    K.add("lamp shell", lamp, lampink, smooth=60)
    K.add("lamp ring", K.lathe([(35.5, 20), (37.5, 21), (38.2, 25), (38.2, 31), (36.6, 33.5), (33, 34), (33, 31)], 44).at(K.look((1, 0, -.04), lx)), chrome, smooth=40)
    K.add("lamp reflector", K.lathe([(4, 6), (14, 9), (24, 17), (32, 29)], 40).at(K.look((1, 0, -.04), lx)), silver, smooth=60)
    K.add("lamp glass", K.lathe([(33.5, 31), (26, 34), (14, 36.2), (0, 37), (0, 34.6), (14, 34), (26, 32), (33, 29.5)], 40).at(K.look((1, 0, -.04), lx)), clear, smooth=60)
    if K.LEVEL < 2:
        K.add("lamp bulb", K.lathe([(0, 24), (3, 23), (5, 19), (4, 14), (3, 10), (3, 6)], 16).at(K.look((1, 0, -.04), lx)), clear, smooth=60)
        K.add("lamp switch", K.lathe([(6, 0), (6, 3), (5, 5), (0, 5.4)], 20).at(K.look((0, 0, 1), lx + (4, 0, 35))), rub)
        br = K.fillet([h0 - hd * 24 + (14, 0, 4), h0 - hd * 24 + (52, 0, 6), lx + (-12, 0, -41), lx + (0, 0, -40), lx + (2, 0, -34)], [6, 14, 6, 1, 0])
        K.add("lamp bracket", K.sweep(br, K.rect(3, 18, 1), up=(0, 1, 0)) if False else K.sweep(br, K.rect(18, 3, 1), up=np.cross((0, 1, 0), (1, 0, .1))), chrome)
        K.add("lamp ears", K.block(16, 12, 16, 4).move(*(lx + (2, 0, -38))), chrome)
        K.add("lamp bolt", K.tube([lx + (2, -13, -38), lx + (2, 13, -38)], 3, 12) + K.hexa(10, 5).at(K.look((0, -1, 0), lx + (2, -9, -38))), steel)
    # rear reflector and lamp
    a = 151
    e = polar(GUARD_R + 1, a)
    o = polar(1, a)
    K.add("rear lamp foot", K.block(20, 34, 30, 5).at(K.look(o, e + o * 9)), plas)
    K.add("rear lamp glass", K.block(36, 46, 20, 8, 4).at(K.look(o, e + o * 27)), red, smooth=50)

    # ---- the rack
    rk = lambda s: K.fillet([(-236, s * 1, 441), (-236, s * 62, 441), (70, s * 62, 414), (196, s * 26, 366)], [0, 24, 60, 0], K.level(9, 20, 45))
    loop_ = np.vstack((rk(1)[::-1], rk(-1)[1:]))
    K.add("rack tube", K.tube(loop_, 6.5, 14), ink, smooth=60)
    zr = lambda x: 441 + (x + 236) * (414 - 441) / 306
    for x in (-150, -40, 60):
        K.add("rack bar", K.tube([(x, -60, zr(x)), (x, 60, zr(x))], 5, 12), ink)
    for y in (-21, 21):
        K.add("rack bar", K.tube([(-234, y, zr(-234) + 1), (60, y, zr(60) + 1)], 4, 12), ink)
    for s in (1, -1):
        K.add("rack leg", flat_end((-128, s * 63, 424), (-3, s * 66, 5), 8, t=5), ink, smooth=50)
        K.add("rack leg lug", K.block(30, 5, 24, 4).move(-128, s * 66, 424), ink)
        if K.LEVEL < 2:
            K.add("rack bolt", K.nut_on(5).at(K.look((0, s, 0), (-128, s * 68, 424))), steel)
            K.add("rack foot", flat_end((190, s * 30, 366), (205, s * 40, 340), 5.5, length=10, t=3), ink)
    if K.LEVEL < 2:                      # the three rubber straps every Dutch rack has
        for y in (-24, 0, 24):
            xs = np.linspace(-232, 60, 40)
            line = np.c_[xs, y + 2 * np.sin(xs * .02 + y), zr(xs) + 9.5 + 1.0 * np.sin((xs + 232) / 292 * math.pi)]
            line = np.vstack(((-243, y, zr(-236) - 12), (-246, y, zr(-236) + 2), (-239, y, zr(-236) + 9), line, (68, y, zr(60) + 7), (72, y, zr(60) - 4)))
            K.add("rack strap", K.sweep(K.even(line, 70), K.rect(11, 3.4, 1.2), up=(0, 0, 1)), rub, smooth=50)
        K.add("strap bar", K.sweep([(-244, -34, zr(-236) - 14), (-244, 34, zr(-236) - 14)], K.rect(5, 12, 1.5), up=(0, 0, 1)), steel)
        K.add("strap bar", K.sweep([(72, -34, zr(60) - 7), (72, 34, zr(60) - 7)], K.rect(5, 12, 1.5), up=(0, 0, 1)), steel)

    # ---- chain case, cranks, pedals
    big, small = np.array(BB), np.array((0., 0.))
    dl = np.linalg.norm(big - small)
    a0 = math.atan2(big[1], big[0])
    off = math.acos((CASE_R - CASE_r) / dl)
    arc1 = [big + CASE_R * np.array((math.cos(t), math.sin(t))) for t in np.linspace(a0 - off, a0 + off, K.level(60, 26, 12)) if True]
    arc1 = [big + CASE_R * np.array((math.cos(t), math.sin(t))) for t in np.linspace(a0 - (math.pi - off), a0 + (math.pi - off), K.level(60, 26, 12))]
    arc2 = [small + CASE_r * np.array((math.cos(t), math.sin(t))) for t in np.linspace(a0 + (math.pi - off), a0 + 2 * math.pi - (math.pi - off), K.level(28, 12, 6))]
    out = np.array(arc1 + arc2)
    yc, wd = sum(CASE_Y) / 2, CASE_Y[0] - CASE_Y[1]

    def side_on(g, y):
        """A plate drawn in the side view, its face to the rider's right."""
        return K.Geo(np.c_[g.v[:, 0], -g.v[:, 2] + y, g.v[:, 1]], g.f, g.r)
    K.add("chain case", side_on(K.plate([out], wd, 7, 4), yc), ink, smooth=50)
    yf = CASE_Y[1]
    ring = lambda r0, r1, h, x, z: round_y(K.fillet([(r0, 1), (r0, -h), (r1, -h), (r1, 1)], 1.2, 30), 80).move(x, yf, z)
    if K.LEVEL < 2:
        K.add("case band", ring(86.5, 90, .3, *BB), grey, smooth=40)
        K.add("case band", ring(58, 61.5, .3, *BB), grey, smooth=40)
        K.add("case dish", round_y(K.fillet([(24, 0), (24, -5), (36, -5), (43, 0), (43, 2)], 3, 20), 64).move(BB[0], yf, BB[1]), ink, smooth=50)
        # a pressed panel along the case, with the same grey inlay
        q0, q1 = small + (62, 0), big + (-122, 0)
        w0, w1 = 26, 56
        nrm = np.array((-math.sin(a0), math.cos(a0)))
        o = K.loop([q0 - nrm * w0, q1 - nrm * w1, q1 + nrm * w1, q0 + nrm * w0], [16, 26, 26, 16])
        i_ = K.loop([q0 - nrm * (w0 - 4) + (3.5, 0), q1 - nrm * (w1 - 4) - (4, 0), q1 + nrm * (w1 - 4) - (4, 0), q0 + nrm * (w0 - 4) + (3.5, 0)], [9, 18, 18, 9])
        K.add("case panel", side_on(K.plate([o, i_[::-1]], .8, .2, 1), yf), grey)
        # the bright edge that keeps the two halves together
        j = np.array(arc1)
        t = np.linspace(a0 - .5, a0 + (math.pi - off), 60)
        e = np.array([big + (CASE_R + .8) * np.array((math.cos(x), math.sin(x))) for x in t])
        tail = e[-1] + (small + CASE_r * (e[-1] - big) / CASE_R - e[-1]) * .78
        e = np.vstack((e, tail))
        line = np.c_[e[:, 0], np.full(len(e), yc), e[:, 1]]
        up_ = np.vstack([np.r_[(q - big)[0], 0, (q - big)[1]] for q in e[:-1]] + [np.r_[(e[-2] - big)[0], 0, (e[-2] - big)[1]]])
        up_ /= np.linalg.norm(up_, axis=1, keepdims=True)
        K.add("case edge", K.sweep(line, K.rect(16, 2.2, 1), up=up_), chrome, smooth=50)
        for x, z in ((BB[0] - 60, BB[1] + 78), (120, 34)):
            K.add("case screw", K.screw(5, "pan").at(K.look((0, -1, 0), (x, yf, z))), steel)
    for s, ang in ((-1, crank), (1, crank + 180)):
        y = (CASE_Y[1] - 12.5) if s < 0 else 62
        c_ = np.array((BB[0], y, BB[1]))
        d_ = np.array((math.cos(math.radians(ang)), 0, math.sin(math.radians(ang))))
        end = c_ + d_ * CRANK + (0, s * 12, 0)
        path = K.fillet([c_, c_ + d_ * 42, c_ + d_ * 105 + (0, s * 11, 0), end], [0, 60, 60, 0], 8)
        k = np.interp(K.lengths(path) / K.lengths(path)[-1], (0, .15, 1), (1.12, 1.05, .82))
        K.add("crank", K.sweep(path, K.rect(26, 14, 4.5), up=(0, 1, 0), size=np.c_[k, np.interp(k, (.82, 1.12), (.84, 1.1))]), alu, smooth=50)
        K.add("crank boss", K.lathe([(0, -10), (17, -10), (18.5, -8), (18.5, 7), (16.5, 9), (12.2, 9), (12.2, 7.4), (0, 7.4)], 36).at(K.look((0, s, 0), c_)), alu, smooth=40)
        K.add("crank cap", K.lathe([(12, 6), (12, 8), (9, 10), (0, 10.6)], 30).at(K.look((0, s, 0), c_)), plas, smooth=50)
        K.add("crank eye", K.lathe([(0, -7), (12.5, -7), (13.5, -5.5), (13.5, 5.5), (12.5, 7), (0, 7)], 32).at(K.look((0, s, 0), end)), alu, smooth=40)
        K.add("bracket axle", K.tube([(BB[0], s * 34, BB[1]), (BB[0], y, BB[1])], 9, 20), steel)
        K.add("bracket cup", K.lathe([(9, 0), (19, 0), (20.5, 1.5), (20.5, 5), (18, 7), (9, 7)], 32).at(K.look((0, s, 0), (BB[0], s * 35, BB[1]))), steel, smooth=40)
        # pedal: a steel frame round two rubber blocks, turning on its axle
        turn = 6 if s < 0 else -8
        L_ = 92
        g0 = K.pivot("pedal", end + (0, s * 7, 0), lift)
        g0.rotation_euler[1] = math.radians(turn)
        S = lambda g: g.at(np.diag((1, s, 1, 1)))
        K.add("pedal axle", S(K.tube([(0, 0, 0), (0, 8, 0), (0, 12, 0), (0, L_, 0)], np.array((7.5, 7.5, 5.5, 5)), 18)), steel, parent=g0, smooth=40)
        K.add("pedal barrel", S(K.tube([(0, 14, 0), (0, L_ + 6, 0)], 10, 22)), plas, parent=g0)
        for y_ in (13, L_ + 5):
            pl = K.sweep([(-39, y_, 0), (39, y_, 0)], K.rect(3, 21, 1), up=(0, 0, 1))
            K.add("pedal end", S(pl), steel, parent=g0)
        if K.LEVEL < 2:
            for x in (-28, 28):
                b_ = K.block(21, L_ - 14, 24, 3, 2).move(x, L_ / 2 + 9, 0)
                K.add("pedal rubber", S(b_), rub, parent=g0)
                ribs = [K.block(15, 3.6, 2.4, .8, 1).move(x, 18 + i * 8.4, z) for i in range(9) for z in (12.6, -12.6)]
                K.add("pedal ribs", S(K.join(ribs)), rub, parent=g0)
                xo = x + math.copysign(11.2, x)
                K.add("pedal reflector", S(K.block(3, 48, 14, 1, 1).move(xo, L_ / 2 + 9, 0)), amber, parent=g0)
                for y_ in (11, L_ + 7):
                    K.add("pedal nut", S(K.hexa(7, 3).at(K.look((0, 1 if y_ > 50 else -1, 0), (x, y_, 0)))), steel, parent=g0)
            K.add("pedal cap", S(K.lathe([(10, 0), (10, 3), (7, 6), (0, 6.5)], 24).at(K.look((0, 1, 0), (0, L_ + 6.5, 0)))), plas, parent=g0)

    # ---- the coaster brake's arm, clipped to the left chain stay
    if K.LEVEL < 2:
        path = K.fillet([(0, 46, 0), (70, 47, -16), (168, 47, -33)], [0, 60, 0], 8)
        K.add("brake arm", K.sweep(path, K.rect(20, 4, 1.4), up=(0, 1, 0), size=np.c_[np.interp(np.linspace(0, 1, len(path)), (0, .2, 1), (1.7, 1.2, .8)), np.ones(len(path))]), steel, smooth=40)
        K.add("brake arm boss", K.lathe([(6, 43), (20, 43), (20, 48), (6, 49)], 32).at(K.look((0, 1, 0))), steel, smooth=40)
        cs = np.array((160., 45.5, -21.))
        ring_ = [cs + (0, 11 * math.cos(t), 0) + np.array((0, 0, 1.)) * 11.5 * math.sin(t) for t in np.linspace(math.radians(-110), math.radians(250), 26)]
        K.add("brake arm clip", K.sweep(ring_, K.rect(13, 1.6, .5), up=(1, 0, 0)) if False else K.sweep(ring_, K.rect(1.6, 13, .5), up=(1, 0, 0)), steel, smooth=50)
        K.add("brake arm bolt", K.nut_on(6).at(K.look((0, 1, 0), (163, 49.5, -33))), steel)

    # ---- ring lock on the seat stays
    lc, ld = np.array((203., 0, 330.)), np.array((-.835, 0, .55))
    rad = np.array((.55, 0, .835))
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = (0, 1, 0), rad, np.cross((0, 1, 0), rad), polar(RIM_R + 22, math.degrees(math.atan2(.835, .55)))
    t = np.radians(np.linspace(-62, 242, K.level(48, 22, 10)))
    arc = np.c_[45 * np.cos(t), 45 * np.sin(t), np.zeros(len(t))]
    k = 1 + .34 * np.exp(-((np.degrees(t) - 10) / 42) ** 2)
    K.add("ring lock", K.sweep(arc, K.rect(19, 21, 5), up=(0, 0, 1), size=np.c_[k, np.ones(len(t))]).at(m), plas, smooth=50)
    if K.LEVEL < 2:
        K.add("lock cylinder", K.lathe([(0, 8), (2, 8), (2, 10.5), (9, 10.5), (9.5, 9), (9.5, 0)], 28).move(50, 2, 8).at(m), steel, smooth=40)
        K.add("lock key", K.plate([K.loop([(-9, 0), (9, 0), (11, 22), (-11, 22)], 7)], 5, 1.6, 2).turn("X", 90).move(50, 2, 20).at(m), plas)
        K.add("lock lever", K.block(16, 12, 20, 3).move(-46, 16, 0).at(m), plas)

    # ---- the coat guards
    for s in (1, -1):
        coat_guard(s, sheet, blackthread, steel)

    # ---- the stand: two legs on the rear axle, folded down
    low = -(TYRE_R + STAND_UP)
    for s in (1, -1):
        foot = np.array((52., s * 128, low + 6))
        a_ = np.array((2., s * 71, -14.))
        g = K.fillet([(0, s * 70, 4), a_, foot], [0, 30, 0])
        K.add("stand leg", K.tube(g, 8, 18), ink, smooth=50)
        K.add("stand plate", K.block(38, 5, 52, 6, 3).move(2, s * 66, 0), ink)
        K.add("stand foot", K.sweep([foot + (-22, 0, -2), foot + (24, 0, -2)], K.rect(20, 8, 3), up=(0, 0, 1)), rub, bevel=(2, 2, 40))
        if K.LEVEL < 2:
            K.add("stand spring", K.wire_end(K.coil([(20, s * 60, -20), (34, s * 82, -98)], 5, 1, 3.0, per=9), 1.2, 5), steel, smooth=180)
    if K.LEVEL < 2:                      # head badge without a name: an oval of brass
        fr = (h0 + h1) / 2 + fwd * HEAD_D / 2
        g = K.lathe([(0, 1.6), (.6, 1.5), (.92, 1.2), (1, 0)], 32).scale(11, 17, 1)
        a = np.abs(g.v[:, 0]) / 17
        g.v[:, 2] -= 17 * (1 - np.sqrt(1 - np.minimum(.99, a) ** 2))
        mm = np.eye(4)
        mm[:3, 0], mm[:3, 1], mm[:3, 2], mm[:3, 3] = side, -hd, fwd, fr
        K.add("head badge", g.at(mm), L.metal("brass", (.55, .38, .13), .22, stain=.3), smooth=60)

    lift.location = (BASE * .001, 0, TYRE_R * .001)
    for ob in lift.children:
        ob.location.x -= BASE * .001
    lift.rotation_euler[1] = math.asin(STAND_UP / BASE)
    K.ROOT = root
    # the middle of the wheelbase over the origin
    lift.location.x -= BASE * .0005
    return root
