"""1034a - a kettle barbecue of the 57 cm size. Front to -y, on its feet at z = 0. Sizes in mm; sources: tasks/1034/a/REF.md."""
import math

import numpy as np

import kit as K
import looks as L

# ------------------------------------------------------------ sizes
RIM = 570            # over the bowl's rolled rim (published width 570-571)
TOTAL = 995          # floor to the top of the lid's handle (published 1000)
SHEET = .8           # pressed steel, enamelled both sides
BOWL_DEEP = 246      # rim to the bottom, inside
LID_HIGH = 158       # rim to the crown
CURL = 4.2           # the rolled rim's radius
RIM_Z = 768          # height of the rim over the floor
LEG_D, LEG_T = 25.4, 1.2          # aluminium tube
SOCKET_D, SOCKET_L = 29.5, 74     # steel sockets, welded to the bowl
LEG_ANGLES = (-90, 30, 150)       # the front leg, the two wheel legs
FOOT_R = 292         # how far out the feet stand
WHEEL_D, WHEEL_B, AXLE_D = 152, 38, 9.5
PAN_D, PAN_Z = 350, 300           # the ash pan that hangs between the legs
GRATE_D, GRATE_GAP, GRATE_WIRE = 545, 14.2, 3.4
VENT_D, VENT_R = 92, 142          # the lid's damper and its place from the middle
GRIP_D, GRIP_L = 25, 128          # the wooden grips
BLUE, BLACK = (.010, .021, .115), (.006, .006, .007)


def bowl_line(n):
    """The bowl's inside line from the bottom to the rim: a deep drawn dish, a little flat below."""
    a = np.linspace(0, 1, n)
    t = a ** .8 * math.pi / 2
    e = 2 / 2.18
    r = (RIM / 2 - CURL * 1.6) * np.sin(t) ** e
    z = -BOWL_DEEP * np.cos(t) ** e
    return np.c_[r, z]


def lid_line(n):
    a = np.linspace(0, 1, n)
    t = a ** .8 * math.pi / 2
    e = 2 / 2.42
    r = (RIM / 2 - 1.5) * np.sin(t) ** e
    z = LID_HIGH * np.cos(t) ** e
    return np.c_[r, z]


def bowl_z(r):
    p = bowl_line(200)
    return np.interp(r, p[:, 0], p[:, 1])


def lid_z(r):
    p = lid_line(200)
    return np.interp(r, p[:, 0], p[:, 1])


def pressed(line, t):
    """A sheet's two faces from its one line."""
    d = np.gradient(line, axis=0)
    n = np.c_[d[:, 1], -d[:, 0]]
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    return np.vstack((line, (line - n * t)[::-1]))


def grip(length, d):
    """A turned wooden grip along x, a touch thicker in the middle."""
    s = np.linspace(-1, 1, K.level(17, 7, 3))
    r = d / 2 * (1 - .10 * s ** 2)
    line = [(0, -length / 2), (r[0] * .72, -length / 2)] + [(q, x * (length / 2 - 2)) for q, x in zip(r, s)] + [(r[-1] * .72, length / 2), (0, length / 2)]
    g = K.lathe(line, 28).turn("Y", 90)
    return g.grain((0, 1, 2))


def round_text(text, size, r, high):
    """Raised letters round a wheel, read from outside."""
    g = K.letters(text, size, high, bold=.05, spacing=1.15)
    w = g.v[:, 0].max() - g.v[:, 0].min()
    k = 2 * math.pi * .94 / w
    a, q = math.pi / 2 - g.v[:, 0] * k, r + g.v[:, 1]
    g.v[:, 0], g.v[:, 1] = np.cos(a) * q, np.sin(a) * q
    return g


def build(colour=BLUE, lid="on", used=.5, seed=3):
    root = K.begin("Kettle barbecue")
    en = L.enamel("enamel", colour, dust=.10 + .12 * used, greasy=.35 * used)
    inner = L.enamel("enamel inside", (.012, .011, .010), dust=.75, greasy=.8)
    alu = L.metal("aluminium tube", (.72, .72, .71), .17, brushed=.0015, dust=.25, stain=.10 * used, uneven=.2)
    pan = L.metal("aluminium pressed", (.60, .60, .59), .36, brushed=.002, dust=.75, stain=.55 * used)
    plated = L.metal("plated wire", (.60, .59, .56), .20, pits=.35 * used, dust=.2)
    burnt = L.metal("burnt wire", (.20, .16, .125), .5, pits=.7, dust=.5, stain=.7)
    steel = L.zinc("zinc")
    ply = L.plastic("wheel", (.022, .022, .022), .62, grain=.8, depth=.02, shine=.15, dust=1., )
    cap = L.plastic("cap", (.025, .025, .026), .45, dust=.4)
    oak = L.wood("handle wood", (.37, .185, .075), (.17, .070, .025), ring=3.2, oil=.7, soil=.55)
    ash = L.rubber("ash", (.215, .205, .19), .95, dust=.4, grain=2.2, depth=.6)
    coal = L.rubber("charcoal", (.012, .011, .011), .8, dust=.55, tint=(.42, .41, .39), grain=1.8, depth=.5)
    rng = np.random.default_rng(seed)
    n = 96
    m = K.level(30, 14, 7)
    up = K.pivot("bowl", (0, 0, RIM_Z))

    # the bowl: one deep drawn pressing, its edge rolled outwards over a wire
    line = bowl_line(m)
    c = np.array((line[-1, 0] + CURL, line[-1, 1] + 1))
    a = np.radians(np.linspace(180, -120, K.level(12, 5, 3)))
    line = np.vstack((line, np.c_[c[0] + CURL * np.cos(a), c[1] + CURL * np.sin(a)]))
    body = K.lathe(line, n)
    body = K.Geo(body.v, body.f, body.v)
    ob = K.add("bowl, pressed steel", body, en, smooth=60, solid=(SHEET, 1) if K.LEVEL < 2 else None, parent=up)
    if K.LEVEL == 0:            # the inside is baked grey and greasy: its own faces
        ob.data.materials.append(inner)
        co = np.empty(len(ob.data.polygons) * 3)
        ob.data.polygons.foreach_get("center", co)
        no = np.empty_like(co)
        ob.data.polygons.foreach_get("normal", no)
        co, no = co.reshape(-1, 3), no.reshape(-1, 3)
        side = (co[:, 0] * no[:, 0] + co[:, 1] * no[:, 1] + (co[:, 2]) * no[:, 2]) < 0
        ob.data.polygons.foreach_set("material_index", (side & (co[:, 2] < -.004)).astype(np.int32))
        # three air slots in the bottom
        for q in (0, 120, 240):
            o = K.loop([(-48, -9), (48, -9), (48, 9), (-48, 9)], 8.9)
            K.cut(ob, K.plate([o], 60).move(82, 0, -BOWL_DEEP + 6).turn("Z", q + 30))

    # the lid: the same, its rim turned out and over, standing just inside the bowl's rim
    lid_at = K.pivot("lid", (0, 0, 0), up)
    line = lid_line(m)
    q = line[-1]
    line = np.vstack((line[:-1], K.fillet([line[-2], (q[0], 10), (q[0] + 1.5, 4), (q[0] + 11, 1.5), (q[0] + 11, -7)], [2, 5, 4, 0], 25)[1:]))
    line = line[::-1]
    cover = K.lathe(line, n)
    cover = K.Geo(cover.v, cover.f, cover.v.copy())
    va = math.radians(90)
    vent = np.array((VENT_R * math.cos(va), VENT_R * math.sin(va), 0))
    vent[2] = lid_z(VENT_R)
    slope = (lid_z(VENT_R + 1) - lid_z(VENT_R - 1)) / 2
    vn = np.array((-slope * math.cos(va), -slope * math.sin(va), 1))
    vn /= np.linalg.norm(vn)
    # a flat place is pressed for the damper
    d = np.linalg.norm((cover.v - vent) - np.outer((cover.v - vent) @ vn, vn), axis=1)
    k = np.clip((VENT_D * .95 - d) / (VENT_D * .42), 0, 1)
    k = k * k * (3 - 2 * k)
    cover.v -= np.outer(((cover.v - vent) @ vn + 1.) * k, vn)
    lo = K.add("lid, pressed steel", cover, en, smooth=60, solid=(SHEET, 1) if K.LEVEL < 2 else None, parent=lid_at)
    vm = K.look(vn, vent)
    holes = [(27 * math.cos(math.radians(45 + 90 * i)), 27 * math.sin(math.radians(45 + 90 * i))) for i in range(4)]
    if K.LEVEL == 0:
        for x, y in holes:
            K.cut(lo, K.lathe([(0, -20), (10.5, -20), (10.5, 20), (0, 20)], 24).move(x, y, 0).at(vm))
    # the damper: an aluminium disc on a rivet, its tab bent up, a rib pressed round
    disc = [(VENT_D / 2 * math.cos(t), VENT_D / 2 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, K.ring(64), endpoint=False)]
    hol = [[(x + 10.5 * math.cos(t), y + 10.5 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, K.ring(24), endpoint=False)] for x, y in holes]
    vt = K.pivot("damper", vent, lid_at)
    vt.rotation_mode = "QUATERNION"
    from mathutils import Matrix
    vt.matrix_local = Matrix(np.vstack((np.c_[vm[:3, :3], vent * .001], (0, 0, 0, 1))))
    d1 = K.plate([disc] + (hol if K.LEVEL < 2 else []), 1.2, .3, 2, z=1.4).turn("Z", 14)
    K.add("damper disc", d1, pan, parent=vt)
    if K.LEVEL < 2:
        w = np.linspace(-13, 13, 9)
        tab = K.sweep(K.fillet([(VENT_D / 2 - 6, 0, 1.4), (VENT_D / 2 + 7, 0, 1.4), (VENT_D / 2 + 15, 0, 17)], 4), K.rect(26, 1.2, .5), up=(0, 1, 0)).turn("Z", -38)
        tab = K.sweep(K.fillet([(VENT_D / 2 - 6, 0, 2.2), (VENT_D / 2 + 7, 0, 2.2), (VENT_D / 2 + 15, 0, 17)], 4), K.rect(1.2, 26, .5), up=(0, 1, 0)).turn("Z", -38)
        K.add("damper tab", tab, pan, parent=vt, bevel=None)
        K.add("damper rivet", K.rivet(6.5, 3.2).move(z=2), pan, parent=vt)
        bead_ = K.tube([(41 * math.cos(t), 41 * math.sin(t), 1.7) for t in np.linspace(0, 2 * math.pi, K.ring(64), endpoint=False)], 1.0, 8, closed=True)
        K.add("damper bead", bead_, pan, parent=vt, smooth=180)

    # handles: a bent steel strap, a turned grip held by a through bolt with dome nuts
    def handle(name, high, wide, foot, parent, along, base):
        """A strap bow along x standing on z = base(x)."""
        s = wide / 2
        path = K.fillet([(-s - foot, 0, base(-s - foot) + 1.6), (-s, 0, base(-s) + 1.8), (-s, 0, high + 13)], 6)
        for f in (1, -1):
            g = K.sweep(path * (f, 1, 1), K.rect(2.6, 20, .8), up=(0, 1, 0))
            K.add(name + " strap", g.turn("Z", along), blackst, parent=parent)
        g = grip(wide - 6, GRIP_D).shift(int(high)).move(z=high)
        K.add(name + " grip", g.turn("Z", along), oak, parent=parent, smooth=50)
        if K.LEVEL < 2:
            for f in (1, -1):
                nut = K.nut_on(6, dome=True).at(K.look((f, 0, 0), (f * (s + 1.4), 0, high)))
                K.add(name + " nut", nut.turn("Z", along), plated, parent=parent)
                for y in (-0., ):
                    p = np.array((f * (s + foot * .62), y, base(s + foot * .62) + 3))
                    K.add(name + " screw", K.screw(6, "pan").move(*p).turn("Z", along), plated, parent=parent)

    blackst = L.paint("black strap", (.012, .012, .012), .38, peel=.01, chips=.08, dust=.35)
    handle("lid handle", LID_HIGH + 52, GRIP_L, 26, lid_at, 0, lambda x: float(lid_z(abs(x))))
    if K.LEVEL < 2:             # a shield keeps the grip cool
        sh = K.plate([K.loop([(-58, -21), (58, -21), (58, 21), (-58, 21)], 12)], 1., .3).move(z=LID_HIGH + 24)
        sh.v[:, 2] -= (sh.v[:, 1] / 21) ** 2 * 2.5
        K.add("heat shield", sh, blackst, parent=lid_at)

    for f in (1, -1):           # the bowl's two handles: welded lugs, a bent rod, the same grip
        e = K.pivot("side handle", (0, 0, 0), up)
        e.rotation_euler[2] = math.radians(180 if f < 0 else 0)
        r0, z0, out = RIM / 2 - 8, -34, 47
        line = K.fillet([(-74, r0 - 6, z0), (-74, r0 + out, z0 + 4), (74, r0 + out, z0 + 4), (74, r0 - 6, z0)], 13)
        K.add("side handle rod", K.tube(line, 4, 12), blackst, parent=e, smooth=60)
        g = grip(118, GRIP_D).shift(7 + f).move(0, r0 + out, z0 + 4)
        K.add("side handle grip", g, oak, parent=e, smooth=50)
        if K.LEVEL < 2:
            for x in (-74, 74):
                rr = math.sqrt((r0 + 1) ** 2 - 74 ** 2)
                foot = K.block(17, 5, 26, 2).move(x, rr - 1, z0 - 1)
                K.add("side handle lug", foot, blackst, parent=e)
                y1 = r0 - 5
                K.add("side handle weld", K.bead([(x - 7, rr + 1.6, z0 + 12), (x + 7, rr + 1.6, z0 + 12)], 2.1), blackst, parent=e, smooth=60)

    # sockets, legs, foot
    rs = 128.
    zs = bowl_z(rs)
    tops, feet = [], []
    for i, q in enumerate(LEG_ANGLES):
        cq, sq = math.cos(math.radians(q)), math.sin(math.radians(q))
        low = 0 if i == 0 else WHEEL_D / 2 - 20
        rf = FOOT_R if i == 0 else FOOT_R - 14
        top = np.array((rs * cq, rs * sq, RIM_Z + zs + 14))
        foot = np.array((rf * cq, rf * sq, 0.))
        d_ = (foot - top) / np.linalg.norm(foot - top)
        end = top + d_ * ((top[2] - low) / -d_[2])
        a0 = top + d_ * SOCKET_L
        s_out = K.lathe([(0, -14), (SOCKET_D / 2, -14), (SOCKET_D / 2, SOCKET_L - 5), (SOCKET_D / 2 + 1.2, SOCKET_L - 3), (SOCKET_D / 2 + 1.2, SOCKET_L), (LEG_D / 2 + .3, SOCKET_L), (LEG_D / 2 + .3, SOCKET_L - 20)], 32)
        K.add("leg socket", s_out.at(K.look(d_, top)), en, smooth=40)
        if K.LEVEL < 2:         # brazed on, a spring button locks the leg
            t = np.linspace(0, 2 * math.pi, 40, endpoint=False)
            mm = K.look(d_, top)
            ringp = np.c_[np.cos(t) * SOCKET_D / 2, np.sin(t) * SOCKET_D / 2, np.zeros(40), np.ones(40)] @ mm.T
            ringp = ringp[:, :3]
            for _ in range(12):      # slide each point along the socket onto the bowl
                rr = np.hypot(ringp[:, 0], ringp[:, 1])
                gap = ringp[:, 2] - (RIM_Z + bowl_z(rr) - .5)
                ringp += np.outer(gap / 1.3, d_)
            K.add("socket weld", K.tube(ringp, 2.6, 8, closed=True), en, smooth=60)
            side = np.cross(d_, (cq, sq, 0))
            side /= np.linalg.norm(side)
            out = np.cross(side, d_)
            out = out if out @ (cq, sq, 0) > 0 else -out
            K.add("lock button", K.rivet(4.2, 3).at(K.look(out, top + d_ * 46 + out * SOCKET_D / 2)), plated)
        leg = [a0 - d_ * 18, end]
        K.add("leg", K.tube(np.array(leg), LEG_D / 2, 28), alu, smooth=40)
        tops.append(top), feet.append(end)
        if i == 0:
            g = K.lathe([(0, -3), (12.5, -3), (14.6, -1), (14.8, 24), (13.4, 27), (12.8, 27)], 28)
            K.add("foot cap", g.at(K.look(-d_, end + (0, 0, 3.2))), cap, smooth=40)
    # axle and wheels
    ax = np.array((0, (feet[1][1] + feet[2][1]) / 2, WHEEL_D / 2))
    ax[1] = feet[1][1] - 6
    wx = abs(feet[1][0]) + 26 + WHEEL_B / 2
    K.add("axle", K.tube([(-wx - 26, ax[1], ax[2]), (wx + 26, ax[1], ax[2])], AXLE_D / 2, 14), plated, smooth=50)
    ribs = K.level(56, 20, 0)
    prof = [(AXLE_D / 2 + 1, -14), (15, -14), (17, -11), (17, -7), (50, -4), (54, -9), (59, -WHEEL_B / 2 + 2), (66, -WHEEL_B / 2), (WHEEL_D / 2 - 5, -WHEEL_B / 2), (WHEEL_D / 2 - 1.2, -WHEEL_B / 2 + 4),
            (WHEEL_D / 2, -WHEEL_B / 2 + 8), (WHEEL_D / 2, 0)]
    prof = prof + [(r, -z) for r, z in prof[::-1][1:]]
    wheel = K.lathe(prof, max(ribs * 4, 1) / (1 if K.LEVEL == 0 else .45) if ribs else 48)
    if ribs:
        an = np.round(np.arctan2(wheel.v[:, 1], wheel.v[:, 0]) / (2 * math.pi) * ribs * 4).astype(int) % 4
        r = np.hypot(wheel.v[:, 0], wheel.v[:, 1])
        low = (an < 2) & (r > WHEEL_D / 2 - 3)
        f = np.where(low, (r - 2.4) / r, 1.)
        wheel.v[:, :2] *= f[:, None]
    wheel.v[:, 0:3] = wheel.v
    spokes = []
    if K.LEVEL < 2:
        for i in range(8):
            for s in (-1, 1):
                spokes.append(K.block(46, 4.5, 6, 1.2, 1, ).move(37, 0, s * 6.8).turn("Z", i * 45))
        if K.LEVEL == 0:                          # what the mould leaves: its parting line, raised letters, the ejector pins
            spokes.append(K.tube([(math.cos(q) * (WHEEL_D / 2 - 2.2), math.sin(q) * (WHEEL_D / 2 - 2.2), 0) for q in np.linspace(0, 2 * math.pi, 161)[:-1]], .5, 6, closed=True))
            for s in (-1, 1):
                spokes.append(round_text("OUTDOOR USE ONLY  -  MAX 30 KG  -  PP  ", 4.2, WHEEL_D / 2 - 10.5, .45).at(np.diag((1., s, s, 1.))).move(z=s * (WHEEL_B / 2 - .1)))
                spokes += [K.lathe([(0, .25), (2.2, .25), (2.4, 0)], 14).at(np.diag((1., s, s, 1.))).turn("Z", 22.5 + 90 * i).move(*(math.cos(math.radians(22.5 + 90 * i)) * 34, math.sin(math.radians(22.5 + 90 * i)) * 34, s * 5.6)) for i in range(4)]
    for f in (1, -1):
        w = (K.join([wheel] + spokes)).turn("Z", rng.uniform(0, 360)).turn("Y", 90).move(f * wx, ax[1], ax[2])
        K.add("wheel", w, ply, smooth=28)
        if K.LEVEL < 2:
            g = K.lathe([(0, 15.6), (6, 15.2), (11, 13.5), (13.5, 10), (13.8, 0), (12, 0)], 28).at(K.look((f, 0, 0), (f * (wx + 14), ax[1], ax[2])))
            K.add("hub cap", g, plated, smooth=50)
            K.add("spacer", K.tube([(f * (abs(feet[1][0]) + 11), ax[1], ax[2]), (f * (wx - 14), ax[1], ax[2])], 7.5, 16), cap)
    # the wire rack between the legs: welded where the wires cross
    y1, z1 = ax[1] - 4, ax[2] + 17
    front = feet[0] + (tops[0] - feet[0]) * (z1 / tops[0][2])
    x1 = abs(feet[1][0]) - 14
    wires = [K.fillet([(-x1, y1, z1), (-8, front[1] + 22, z1), (-8, front[1] + 13, z1), (8, front[1] + 13, z1), (8, front[1] + 22, z1), (x1, y1, z1)], 5),
             np.array([(-x1 - 6, y1, z1 + 4), (x1 + 6, y1, z1 + 4)])]
    if K.LEVEL < 2:
        for k in (.3, .55, .78):
            yy = y1 + (front[1] + 22 - y1) * k
            xx = x1 + (8 - x1) * k
            wires.append(np.array([(-xx - 3, yy, z1 + 4.2), (xx + 3, yy, z1 + 4.2)]))
        for x in (-60, 60):
            wires.append(np.array([(x, y1 + 2, z1 + 8), (x, front[1] + 22 + (y1 - front[1] - 22) * (abs(x) - 8) / (x1 - 8) + 4, z1 + 8)]))
    for w in wires:
        K.add("rack wire", K.wire_end(w, 2.4, 10), plated, smooth=60)
    if K.LEVEL < 2:             # collars on the legs carry the rack
        for i, (t, f_) in enumerate(zip(tops, feet)):
            d_ = (f_ - t) / np.linalg.norm(f_ - t)
            p = t + d_ * ((t[2] - z1 - 1) / -d_[2])
            K.add("leg collar", K.lathe([(LEG_D / 2, -7), (LEG_D / 2 + 1.6, -7), (LEG_D / 2 + 1.6, 7), (LEG_D / 2, 7)], 28).at(K.look(d_, p)), cap)

    # the ash pan: a spun dish on three wire clips
    line = K.fillet([(0, 3), (60, 3), (64, 0), (96, 0), (128, 4), (PAN_D / 2 - 5, 30), (PAN_D / 2, 30), (PAN_D / 2, 27.5)], [0, 4, 4, 30, 30, 2, 1, 0])
    K.add("ash pan", K.lathe(line, 72).move(z=PAN_Z), pan, smooth=50, solid=(1., -1) if K.LEVEL < 2 else None)
    if K.LEVEL < 2:
        for t, f_ in zip(tops, feet):
            d_ = (f_ - t) / np.linalg.norm(f_ - t)
            p = t + d_ * ((t[2] - PAN_Z - 27) / -d_[2])
            q_ = math.atan2(p[1], p[0])
            e_ = np.array((math.cos(q_), math.sin(q_), 0))
            s_ = np.array((-math.sin(q_), math.cos(q_), 0))
            r_ = LEG_D / 2 + 1.3
            c_ = [p + s_ * r_ * math.cos(a) + e_ * r_ * math.sin(a) for a in np.radians(np.linspace(-60, 240, 26))]
            line = [c_[0] - e_ * 14, *c_, c_[-1] - e_ * 14]
            hook = lambda s: K.fillet([c_[0 if s > 0 else -1], p + s_ * s * 7 - e_ * 22, p + s_ * s * 7 - e_ * (math.hypot(p[0], p[1]) - PAN_D / 2 + 3) - (0, 0, 2)], 4)
            K.add("pan clip", K.wire_end(np.array(c_), 1.3, 8), plated, smooth=60)
            for s in (1, -1):
                K.add("pan clip end", K.wire_end(hook(s), 1.3, 8), plated, smooth=60)
        # what fell through
        def heap(u, v):
            a, r = u * 2 * math.pi, np.sqrt(v)
            edge = 88 + 17 * np.sin(2 * a + 1.1) + 11 * np.sin(3 * a + .4) + 6 * np.sin(7 * a) + 4 * np.sin(13 * a + 2)
            x, y = edge * r * np.cos(a), edge * r * np.sin(a)
            z = 11 * np.exp(-((x + 22) ** 2 + (y - 10) ** 2) / 1500) + 7 * np.exp(-((x - 38) ** 2 + (y + 24) ** 2) / 700) + 3.4 * np.clip(1 - v, 0, 1) ** .5
            return np.stack((x, y, z + 1.1 * np.sin(x / 5.3) * np.sin(y / 4.1) * (1 - v) + .6), -1)
        g = K.grid(heap, K.level(90, 40, 16), K.level(26, 10, 4), True)
        g.v[:, 2] += rng.normal(0, .45, len(g.v)) * (g.v[:, 2] > 1.5)
        bits = []
        for _ in range(26):          # flakes of burnt coal in it
            a, r = rng.uniform(0, 6.28), 100 * math.sqrt(rng.uniform(.02, 1))
            q = K.block(*rng.uniform(2.5, 8, 3), 1).turn("X", rng.uniform(0, 90)).turn("Z", rng.uniform(0, 360))
            bits.append(q.move(r * math.cos(a), r * math.sin(a), 4 + 6 * (r < 50)))
        crumbs = []                  # and what lies thinly round it
        for _ in range(420):
            a, r = rng.uniform(0, 6.28), 84 + abs(rng.normal(0, 17))
            r = min(r, 134)
            s_ = rng.uniform(.8, 4.2)
            crumbs.append(K.block(s_, s_ * rng.uniform(.5, 1), s_ * .35, .1).turn("X", rng.normal(0, 12)).turn("Z", rng.uniform(0, 360)).move(r * math.cos(a), r * math.sin(a), 1.2 + max(0, r - 96) * .125))
        K.add("ash crumbs", K.join(crumbs).move(6, 4, PAN_Z + .4), ash, smooth=20)
        K.add("coal flakes", K.join(bits).move(12, 8, PAN_Z + .5), coal, smooth=20)
        K.add("ash", g.move(12, 8, PAN_Z + .8), ash, smooth=180)

    # the lever that opens the three air slots
    if K.LEVEL < 2:
        zb = RIM_Z - BOWL_DEEP
        K.add("vent hub", K.lathe([(0, -9), (13, -9), (14, -7), (14, 2), (9, 6)], 24).move(z=zb), pan, smooth=40)
        s = K.sweep(K.fillet([(0, 0, zb - 11), (0, -60, zb - 15), (0, -118, zb - 6), (0, -128, zb - 12), (0, -141, zb - 48)], [0, 14, 8, 8, 0]), K.rect(2.2, 13, .6), up=(1, 0, 0))
        K.add("vent lever", s.turn("Z", 34), pan)
        K.add("vent bolt", K.nut_on(6).at(K.look((0, 0, -1), (0, 0, zb - 12))), plated)
        for i in range(3):
            v = K.plate([K.loop([(18, -11), (142, -20), (142, 20), (18, 11)], 6)], 1.2, .3).move(z=0)
            v.v[:, 2] = bowl_z(np.hypot(v.v[:, 0], v.v[:, 1])) + 2.4 + (v.v[:, 2] > 0) * 1.2
            K.add("vent vane", v.turn("Z", 120 * i + 62), burnt, parent=up)

    # inside: the coal grate, coals, the cooking grate
    if K.LEVEL < 2:
        def grate(name, d, z, gap, wire, mat, cross):
            r = d / 2
            t = np.linspace(0, 2 * math.pi, K.ring(80), endpoint=False)
            parts = [K.tube(np.c_[r * np.cos(t), r * np.sin(t), np.zeros(len(t))], wire * .75, 8, closed=True)]
            for x in np.arange(-r + gap, r - gap * .5, gap):
                h = math.sqrt(r * r - x * x)
                if abs(x) < r:
                    parts.append(K.tube([(x, -h, wire * 1.1), (x, 0, wire * 1.1 + .1), (x, h, wire * 1.1)], wire / 2, 8, along=x * 31))
            for y in cross:
                h = math.sqrt(r * r - y * y)
                parts.append(K.tube([(-h, y, -.4), (h, y, -.4)], wire * .75, 8))
            g = K.join(parts)
            K.add(name, g.move(z=z), mat, parent=up, smooth=60)
        rc = 205.
        grate("coal grate", 2 * rc, bowl_z(rc) + 8, 19, 5.5, burnt, (-90, 90))
        grate("cooking grate", GRATE_D, -30, GRATE_GAP, GRATE_WIRE, burnt, (-130, 0, 130))
        for a in (0, 180):          # the grate's two lifting loops
            r = GRATE_D / 2
            K.add("grate loop", K.wire_end(K.fillet([(-38, r - 3, -29), (-38, r - 10, -12), (38, r - 10, -12), (38, r - 3, -29)], 9), 2.6, 8).turn("Z", a), burnt, parent=up, smooth=60)
        lumps = []
        for i in range(K.level(46, 14, 0)):
            b = K.block(*rng.uniform(26, 52, 3), 7, 2)
            b.v *= 1 + .16 * np.sin(b.v[:, [1, 2, 0]] * .13 + rng.uniform(0, 6, 3))
            a, r = rng.uniform(0, 6.28), 165 * math.sqrt(rng.uniform(0, 1))
            lumps.append(b.shift(i).turn((1, .3, .2), rng.uniform(0, 360)).turn("Z", rng.uniform(0, 360)).move(r * math.cos(a), r * math.sin(a), bowl_z(rc) + 34 + rng.uniform(0, 26) * (1 - r / 190)))
        if lumps:
            K.add("charcoal", K.join(lumps), coal, parent=up, smooth=50)

    if lid == "hung":           # the hook inside the lid hangs on the bowl's rim
        lid_at.location = (.0, .335, -.085)
        lid_at.rotation_euler = (math.radians(-104), 0, math.radians(0))
    return root
