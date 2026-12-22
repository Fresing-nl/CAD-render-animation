"""An invented truck tractor, cab over engine, high sleeper roof, 4 x 2 (way A – the same kit as the van).
6.1 m long, 2.50 m wide, 3.42 m high (sleeper), wheelbase 3.70 m (sizes: REFERENCES.md), 315/70 R 22.5 tyres."""
import math
import numpy as np
from kit import *
from common import *
import wheels
from wheels import fender_liner

WB, AZ, RT, WT = 3.70, .496, .507, .315
RX = -WB
ARCH = .61
BACK = -.86

TOPX = [-.88, -.80, -.30, .25, .50, .70, .84, .98, 1.22]
TOPZ = [3.48, 3.54, 3.55, 3.54, 3.52, 3.47, 3.42, 3.34, 3.20]
XS = [-.86, -.80, -.45, .0, .40, .68, .84, .98, 1.22]
YF = [0.0, .42, .76, .94, 1.0]
ROW = [.30, .36, .62, .95, 1.45, 2.03]
UP = [.14, .50, .84, .965, 1.0]


FLAT = [False]                                           # the "without body curve" test: straight panels


def half(x, z, zt):
    if FLAT[0]:
        return 1.24
    plan = float(np.interp(x, [-.86, -.80, -.4, .5, .84, .98, 1.22], [1.215, 1.24, 1.25, 1.25, 1.245, 1.235, 1.165]))
    s = float(np.interp(z, [.30, .36, .62, 2.03, 2.8, 3.1, 3.4, 3.6], [.975, .99, 1.0, 1.0, .975, .96, .925, .875]))
    return plan * s


def front_x(z):
    """How far the front stands forward, middle, by height: bumper, grille, screen leaning back."""
    return float(np.interp(z, [.30, .40, .66, .95, 1.45, 2.03, 2.30, 2.60, 3.02], [1.30, 1.35, 1.365, 1.362, 1.36, 1.352, 1.325, 1.283, 1.20])) - 1.34


def cage():
    J = [-f for f in YF[::-1]][:-1] + YF
    ni, nj, nk = len(XS), len(J), len(ROW) + len(UP)

    def pos(i, j, k):
        x, f = XS[i], J[j]
        a = 1.0 if FLAT[0] else abs(f)
        zt = float(np.interp(x, TOPX, TOPZ))
        z = ROW[k] if k < len(ROW) else ROW[-1] + (zt - ROW[-1]) * UP[k - len(ROW)]
        y = f * half(x, z, zt)
        if i == ni - 1:
            x = 1.22 + .12 * (1 - a ** 2.6) + front_x(z)
        elif i >= ni - 4 and k < nk - 1:
            x = x + front_x(z) * (i - (ni - 4)) / 3
        elif i == 0:
            x = BACK - .02 * (1 - a ** 4)
        if k == nk - 1:
            z += float(np.interp(XS[i], [-.86, .3, .8, 1.22], [.07, .09, .09, .04])) * (1 - a ** 2.4)
            if i == ni - 1:
                x = 1.22 + .12 * (1 - a ** 2.6) + front_x(z) - .03
            elif i > 0:
                x += float(np.interp(XS[i], [-.4, .3, .84, .98], [0, .07, .11, .11])) * (1 - a ** 2.2)
        return x, y, z
    V, F, idx = box_cage(ni, nj, nk, pos)
    return V, F, idx, (ni, nj, nk)


FOLDS = [(-.80, 2.12, -.10, 2.92), (-.70, 3.10, .30, 3.36)]


def height(P):
    h = np.zeros(len(P))
    side = np.abs(P[:, 1]) > .95
    for x0, z0, x1, z1 in FOLDS:
        d = rect_sd(P[:, 0], P[:, 2], x0, z0, x1, z1, .08)
        h -= np.where(side, .008 * smoothstep(-d / .035), 0)
    # the line along door and sleeper, and one over the front panel
    h += np.where(side, .008 * smoothstep((1.94 - P[:, 2]) / .04) * smoothstep((P[:, 2] - 1.25) / .35) * smoothstep((.98 - P[:, 0]) / .5), 0)
    return h


def scores():
    out = []
    for x0, z0, x1, z1 in FOLDS:
        o = rect(x0, z0, x1, z1, .08, 5)
        for off in (0, -.013, -.024, -.035):
            for s in (1, -1):
                out.append(cutter(o, SIDE, .9 if s > 0 else -1.4, 1.4 if s > 0 else -.9)(off))
    for z0, z1 in ((1.90, 1.94), (1.913, 1.927)):
        out.append(cutter(rect(-1.2, z0, 1.0, z1, 0), SIDE, -1.4, 1.4)(0))
    return out


def fr2(outline, w0=.75, w1=1.6):
    one = cutter(outline, FRONT, w0, w1)
    return lambda off=0.0: one(off) + one(off).mirror([0, 1, 0])


def build(near=True, **kw):
    LEVEL[0] = "near" if near else "light"
    out, S = make(near, **kw)
    LEVEL[0] = "near"
    return (within(out, 60000) if near else within(light_only(out), 6000)), S


# one cab, stretched in three places: where the back wall stands, the height of the roof, and the floor (a low cab sits deeper over its wheels)
CABS = {"distribution": (-.36, 2.90, -.26), "day": (-.36, 3.24, 0), "sleeper": (BACK, 3.42, 0), "high": (BACK, 3.85, 0)}
SPLIT, TOP0, LOW = 3.06, 3.62, (1.24, 1.80)


def stretch(parts, cab):
    """Doors, screen, front, lamps and steps are the same parts. Only what lies behind x = -.08, above the screen and between floor line and
    window sill changes its length."""
    b, top, low = CABS[cab]
    kx, kz, kl = (b + .08) / (BACK + .08), (top - low - SPLIT) / (TOP0 - SPLIT), 1 + low / (LOW[1] - LOW[0])
    for p in parts:
        V, N = p.V.copy(), p.N.copy()
        x, z, m = V[:, 0] < -.08, V[:, 2] > SPLIT, (V[:, 2] > LOW[0]) & (V[:, 2] < LOW[1])
        V[x, 0] = -.08 + (V[x, 0] + .08) * kx; V[z, 2] = SPLIT + (V[z, 2] - SPLIT) * kz
        N[x, 0] /= kx; N[z, 2] /= kz
        if low: V[:, 2] += np.clip((V[:, 2] - LOW[0]) / (LOW[1] - LOW[0]), 0, 1) * low; N[m, 2] /= kl
        p.V, p.N = V, N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    return parts


def make(near=True, plate="FR-826-T", light_bar_on=False, doors_open=False, cab="sleeper", body=None, wheelbase=None, box_paint="body_white"):
    global RX
    RX = -(wheelbase or (WB if body is None else 5.10))
    AXLES[2:] = [(RX, .92, RT), (RX, -.92, RT)]
    V, F, idx, n = cage()
    S = Skin(V, F, solid=3 if near else 2, master=4, tol=.003 if near else .012, height=height if near else None, scores=scores() if near else (), ratio=.75 if near else .25, lips=near)
    out, r = S.parts, .0025
    S.doors, S.door = doors_open, None
    ZB = 1.10                                                         # the cab's floor line behind the wheel
    a = np.radians(np.linspace(0, 180, 40))
    # open: the wheel, all below the floor line behind it
    arc = [(ARCH * math.cos(t), AZ + ARCH * math.sin(t)) for t in np.radians(np.linspace(0, 100, 26))]
    gone = np.array([(ARCH, .0)] + arc + [(-.30, ZB), (-1.2, ZB), (-1.2, .0)])
    S.cut("ARCH", cutter(gone, SIDE, -1.4, 1.4), "body", gap=0, keep=False, lip=False)
    ar2 = ARCH + .065
    arc2 = [(ar2 * math.cos(t), AZ + ar2 * math.sin(t)) for t in np.radians(np.linspace(0, 100, 26))]
    trim = np.array([(ar2, .0)] + arc2 + [(-.32, ZB + .065), (-1.2, ZB + .065), (-1.2, .0)])
    S.cut("ARCH TRIM", both(trim, SIDE, .8, 1.4), "black", gap=.003, r=.004, depth=.03, lift=.006)
    # ---- glass
    ws = rounded([(-1.10, 2.115), (0, 2.080), (1.10, 2.115), (1.085, 2.80), (.96, 2.92), (0, 2.950), (-.96, 2.92), (-1.085, 2.80)], [.07, 0, .07, .06, .10, 0, .10, .06], 6)
    wi = rounded([(-1.04, 2.21), (0, 2.18), (1.04, 2.21), (1.025, 2.76), (.90, 2.855), (0, 2.885), (-.90, 2.855), (-1.025, 2.76)], [.08, 0, .08, .06, .10, 0, .10, .06], 6)
    S.cut("WINDSCREEN", cutter(wi, FRONT, .6, 1.6), "glass", gap=0, lip=False, lift=-.003)
    S.cut("WINDSCREEN EDGE", cutter(ws, FRONT, .6, 1.6), "frit", gap=.006, r=.0014, depth=.005, lift=-.003)
    dg = rounded([(.06, 2.07), (.985, 1.98), (.98, 2.20), (.90, 2.80), (.06, 2.84)], [.05, .05, .15, .08, .06], 6)
    di = rounded([(.10, 2.11), (.94, 2.03), (.935, 2.20), (.865, 2.76), (.10, 2.80)], [.05, .05, .15, .08, .06], 6)
    S.cut("DOOR GLASS", both(di, SIDE, .8, 1.4), "glass", gap=0, lip=False, lift=-.003)
    S.cut("DOOR GLASS EDGE", both(dg, SIDE, .8, 1.4), "frit", gap=.005, r=.0014, depth=.005, lift=-.003)
    # ---- the way in: steps cut into the side ahead of the wheel; the door over them
    well = rounded([(.70, .40), (1.04, .40), (1.04, 1.27), (.56, 1.27), (.70, .95)], [.03, .03, .03, .03, .1], 4)
    S.cut("STEP WELL", both(well, SIDE, .8, 1.4), "black", gap=.0, r=.006, depth=.03, keep=False)
    t0 = np.radians(np.linspace(64, 95, 8))
    rr = ARCH + .10
    door = np.concatenate([rounded([(1.06, 1.30), (1.06, 2.06), (1.045, 2.26), (.955, 2.90), (-.005, 2.935), (-.005, ZB + .11)], [.03, 0, .1, .09, .07, .03], 6),
                           [(rr * math.cos(t), AZ + rr * math.sin(t)) for t in t0[::-1] if AZ + rr * math.sin(t) > 1.17 and rr * math.cos(t) > .0]])
    S.door = door
    S.cut("CAB DOOR", both(door, SIDE, .8, 1.4), "body", gap=.006, r=r, depth=.018)
    S.cut("LOCKER FLAP", both(rect(-.78, 1.32, -.10, 1.84, .035, 4), SIDE, .8, 1.4), "body", gap=.005, r=r, depth=.014)
    # ---- the front, top to bottom
    gp = rounded([(-.95, 1.80), (.95, 1.80), (.985, 2.045), (0, 2.03), (-.985, 2.045)], [.03, .03, .03, 0, .03], 5)
    S.cut("FRONT PANEL", cutter(gp, FRONT, .75, 1.6), "body", gap=.006, r=r, depth=.016)
    gr = rounded([(-.80, .965), (.80, .965), (.93, 1.755), (-.93, 1.755)], [.05, .05, .04, .04], 6)
    S.cut("GRILLE", cutter(gr, FRONT, .75, 1.6), "gloss", gap=.005, keep=False)
    hl = rounded([(.70, .615), (1.30, .635), (1.30, .860), (1.02, .905), (.76, .875)], [.05, 0, 0, .06, .05], 6)
    S.cut("HEAD LAMP COVER", fr2(hl, 1.00, 1.6), "clear", gap=.006, r=.002, depth=.010)
    lo = rounded([(-.60, .60), (.60, .60), (.66, .86), (-.66, .86)], .04, 5)
    S.cut("INTAKE", cutter(lo, FRONT, .75, 1.6), "gloss", gap=.005, keep=False)
    fg = rounded([(.80, .425), (1.02, .435), (1.02, .53), (.80, .53)], .03, 5)
    S.cut("FOG LAMP", fr2(fg, .75, 1.6), "gloss", gap=.004, keep=False)
    # corner panels beside the grille: dark, they lead the air past the doors
    cp = rounded([(.96, .955), (1.32, .955), (1.32, 2.04), (1.045, 2.04)], [.04, 0, 0, .04], 5)
    S.cut("CORNER PANEL", fr2(cp, 1.035, 1.6), "body", gap=.006, r=r, depth=.016)
    S.cut("LOWER BUMPER", cutter(np.array([(-1.4, .1), (1.4, .1), (1.4, .565), (-1.4, .565)]), FRONT, .55, 1.6), "black", gap=.006, r=.004, depth=.02, lift=.003)
    S.cut("BUMPER", cutter(np.array([(-1.4, .5), (1.4, .5), (1.4, .932), (-1.4, .932)]), FRONT, 1.035, 1.6), "body", gap=.006, r=r, depth=.02)
    S.rest("CAB", "body", r=r, depth=.022, ratio=.55)
    inside(S, out)
    front(S, out, near, gr, hl, lo, fg, plate)
    sides(S, out, near, well)
    stretch(out, cab)
    chassis(out, near, body)
    if body == "box": box_body(out, near, CABS[cab][0] - .14, RX - 2.15, {"distribution": 3.45, "day": 3.65}.get(cab, 3.98), box_paint, plate)
    out += wheels_of(near)
    if light_bar_on:
        for s in (1, -1):
            P, N = on_line(S, [(.30, s * .75, 5)], (0, 0, -1), 0)
            out += [revolve("BEACON", "black", [(0, 0), (.075, 0), (.075, .035), (0, .035)][::-1], 20, "z").moved(t=P[0]),
                    revolve("BEACON", "lens_amber", [(0, .15), (.05, .145), (.066, .12), (.07, .035)], 20, "z").moved(t=P[0])]
    if doors_open:
        out[:] = split_doors(out, DOORS)
    return out, S


DOOR = ["CAB DOOR", "DOOR GLASS", "DOOR HANDLE", "HANDLE POCKET", "MIRROR", "DOOR LINING"]
DOORS = {"door_fl": (DOOR, 1, (-.03, 2), (1.0, 1.19, 0), "z", 58), "door_fr": (DOOR, -1, (-.03, 2), (1.0, -1.19, 0), "z", -58)}


def inside(S, out):
    win = [both(rounded([(.03, 2.02), (1.01, 1.95), (1.0, 2.20), (.92, 2.83), (.03, 2.87)], .06), SIDE, .8, 1.4)(),
           cutter(rounded([(-1.12, 2.09), (1.12, 2.09), (1.05, 2.94), (-1.05, 2.94)], .06), FRONT, .5, 1.6)(),
           cutter(np.array([(-1.4, .1), (1.4, .1), (1.4, 1.78), (-1.4, 1.78)]), FRONT, .55, 1.6)(),
           cutter(np.array([(ARCH + .02, .0), (ARCH + .02, 1.14), (-1.2, 1.14), (-1.2, .0)]), SIDE, -1.4, 1.4)()]
    C = S.coarse(.012 if S.lips else .05)
    M = C.solid
    for w in win:
        M = M - w
    if S.doors:
        M, more = linings(C, M, {"door_fl": cutter(S.door, SIDE, .8, 1.4), "door_fr": cutter(S.door, SIDE, -1.4, -.8)}, .05)
        out += more
    V, T = C.surface(M)
    N = S.normals(V)
    out.append(Part("INNER SHELL", "interior", V - N * .028, T, N))
    out += [rbox("FLOOR", "interior", (1.85, 2.36, .04), (.08, 0, 1.40), .005, 1), rbox("ENGINE TUNNEL", "interior", (1.6, .80, .25), (.0, 0, 1.48), .04, 1),
            rbox("DASHBOARD", "interior", (.42, 1.96, .36), (.92, 0, 1.94), .07, 2), rbox("INSTRUMENTS", "dark", (.24, .55, .13), (.85, .62, 2.18), .05, 2),
            rbox("BUNK", "seat", (.60, 2.26, .16), (-.52, 0, 1.97), .05, 2), rbox("BUNK BASE", "interior", (.60, 2.26, .50), (-.52, 0, 1.65), .02, 1),
            rbox("ROOF LOCKERS", "interior", (.45, 2.05, .26), (.60, 0, 3.12), .05, 1), rbox("CURTAIN", "seat", (.03, 2.20, 1.1), (-.18, 0, 2.56), .01, 1)]
    for y in (.62, -.62):
        out += [p.moved(t=(.22, y, 1.46)) for p in seat(w=.52)]
    c, s = math.cos(-.95), math.sin(-.95)
    out += [p.moved([[c, 0, s], [0, 1, 0], [-s, 0, c]], (.66, .62, 2.09)) for p in steering(.225)]
    out.append(tube("STEERING COLUMN", "dark", [(.67, .62, 2.05), (.84, .62, 1.80)], .045, 8))


def slats(S, out, nm, o, zs, mat, sec, back=.012, n=11):
    if LEVEL[0] == "light":
        n, zs = 5, zs[::2]
    ins = cross(o)
    for z in zs:
        ys = [y for y in np.linspace(0, 1.2, 241) if not (ins ^ cross(rect(y - .001, z - .001, y + .001, z + .001, 0))).is_empty()]
        if not ys:
            continue
        P, N = front_line(S, [(y, z) for y in np.linspace(-ys[-1], ys[-1], n)])
        out.append(bar(nm, mat, P - N * back, sec, N))


def front(S, out, near, gr, hl, lo, fg, plate_text):
    big = [(-.05, -.030), (-.004, -.036), (.010, -.026), (.012, -.012), (.0, .020), (-.05, .032)]
    out.append(lamp_well(S, "GRILLE", gr, 1, .09, "dark", inset=0, back=.985))
    slats(S, out, "GRILLE SLAT", gr, np.linspace(1.02, 1.700, 8), "gloss", big, .010)
    slats(S, out, "GRILLE LINE", gr, np.linspace(1.02, 1.700, 8) - .018, "chrome", [(.0, -.003), (.008, -.003), (.008, .003), (.0, .003)], .0055)
    ring, nn = front_line(S, resample(inset_loop(gr, -.001), 84 if near else 24))
    out.append(bar("GRILLE FRAME", "gloss", ring, [(-.02, -.008), (.005, -.008), (.008, 0), (.003, .014), (-.02, .016)], nn, closed=True))
    out.append(lamp_well(S, "INTAKE", lo, 1, .08, "dark", inset=0, back=.985))
    slats(S, out, "INTAKE SLAT", lo, np.linspace(.645, .815, 4), "black", [(-.03, -.012), (.0, -.014), (.007, -.004), (.007, .004), (.0, .014), (-.03, .012)], .014)
    # ---- lamps
    L = [lamp_well(S, "HEAD LAMP", hl, 1, .12)]
    for y, z, rr in ((.835, .750, .062), (.985, .755, .062)):
        P, N = front_line(S, [(y, z)])
        L += bowl("HEAD LAMP", P[0] + [-.085, 0, 0], rr, .05, 1, True, near)
    P, N = front_line(S, [(1.09, .745)])
    L += [facing(p, 1) for p in bowl("INDICATOR", P[0] + [-.075, -.01, 0], .036, .035, 1, False, near)]
    L.append(light_bar(S, "DAY LIGHT", [(y, z) for y, z in [(.755, .80), (.79, .845), (.90, .862), (1.02, .872), (1.10, .858), (1.155, .84)]], .009, .018))
    L.append(light_bar(S, "DAY LIGHT", [(y, z) for y, z in [(.745, .655), (.90, .660), (1.06, .664)]], .006, .02, "chrome"))
    L.append(lamp_well(S, "FOG LAMP", fg, 1, .06, inset=.0))
    P, N = front_line(S, [(.905, .482)])
    L += bowl("FOG LAMP", P[0] + [-.035, 0, 0], .036, .04, 1, True, near)
    out += L + [p.mirrored() for p in L]
    # ---- name bar and mark, plate, step in the bumper
    P, N = front_line(S, [(0, 1.92)])
    y = np.array([0, 1., 0])
    z = np.cross(N[0], y)
    R = np.stack([y, z * np.sign(z[2]), N[0]], 1)
    o = rounded([(-.095, -.050), (.095, -.050), (.123, 0), (.095, .050), (-.095, .050), (-.123, 0)], .012, 3)
    out.append(plate("BADGE", "chrome", o, TOP, .0, .020, .004, holes=[rect(-.066, -.023, .066, -.005, .003, 2), rect(-.066, .005, .066, .023, .003, 2)]).moved(R, P[0]))
    out.append(plate("BADGE", "gloss", inset_loop(o, .003), TOP, -.004, .009).moved(R, P[0]))
    P, N = front_line(S, [(0, .47)])
    out += number_plate(P[0] + N[0] * .006, N[0], plate_text, near)
    # ---- sun visor: smoked, on three feet
    ys = np.linspace(-1.02, 1.02, 21 if near else 7)
    P, N = front_line(S, [(v, 2.965 - .03 * abs(v / 1.02) ** 2) for v in ys])
    d = np.array([1.0, 0, -.42]) / math.hypot(1, .42)
    a, b = P + N * .06, P + N * .07 + np.array([.17, 0, -.085])
    prof = np.array([(-.004, 0), (.004, 0)])
    V = np.concatenate([a, b, a + [0, 0, -.006], b + [0, 0, -.006]])
    k = len(P)
    i = np.arange(k - 1)
    quad = lambda p, q: [np.stack([p + i, q + i, q + i + 1], 1), np.stack([p + i, q + i + 1, p + i + 1], 1)]
    T = quad(0, k) + [t[:, ::-1] for t in quad(2 * k, 3 * k)] + quad(k, 3 * k) + [t[:, ::-1] for t in quad(0, 2 * k)]
    out.append(part("SUN VISOR", "smoke", V, np.concatenate(T), 40))
    for v in (-.95, -.32, .32, .95):
        P, N = front_line(S, [(v, 2.955)])
        out.append(tube("VISOR FOOT", "black", [P[0], P[0] + N[0] * .075 + [.02, 0, -.01]], .012, 6))
    # marker lamps over the screen
    for v in (-.80, .80):
        P, N = on_line(S, [(.93, v, 5)], (0, 0, -1), 0)
        out.append(rbox("MARKER LAMP", "lens_white", (.05, .13, .03), P[0] + [0, 0, .012], .012, 2))
    if near:
        for y0 in (.92, .28, -.36):
            out += wiper(S, (y0, 2.065), (y0 - .30, 2.235), ((y0 - .02, 2.225), (y0 - .60, 2.215 + (.015 if y0 < 0 else 0))))
        for s in (1, -1):                                             # grab bars for whoever cleans the screen
            P, N = front_line(S, [(s * .55, 1.815), (s * .80, 1.815)])
            out.append(tube("GRAB BAR", "black", [P[0], P[0] + N[0] * .045, P[1] + N[1] * .045, P[1]], .010, 8))


def sides(S, out, near, well):
    side = []
    # steps: a dark well, three treads with a chequer edge
    o = rounded([(.70, .40), (1.04, .40), (1.04, 1.27), (.56, 1.27), (.70, .95)], [.03, .03, .03, .03, .1], 4)
    side.append(plate("STEP WELL", "dark", inset_loop(o, -.004), SIDE, .86, .88))
    w = cross(inset_loop(o, -.004)) - cross(inset_loop(o, .002))
    side.append(solid("STEP WELL", "black", prism(w, SIDE, .87, 1.215), 40))
    for z in (.43, .76, 1.09):
        side.append(rbox("STEP", "black", (.32, .30, .035), (.86, 1.055, z), .010, 1))
        if near:
            for q in range(3):
                side.append(rbox("STEP GRIP", "alu", (.27, .012, .006), (.86, 1.10 + q * .035, z + .019), 0, 0))
    # handle, grab rail
    P, N = side_line(S, [(.13, 1.66), (.06, 1.66), (.20, 1.66)])
    side.append(bar("DOOR HANDLE", "black", [P[1] + N[1] * .004, P[1] + N[1] * .03 + [.02, 0, 0], P[0] + N[0] * .042, P[2] + N[2] * .03 - [.02, 0, 0], P[2] + N[2] * .004], [(-.008, -.017), (.006, -.017), (.010, 0), (.006, .017), (-.008, .017)], N[0]))
    side.append(dress(S, "HANDLE POCKET", "gloss", P[0] - N[0] * .002, N[0], (.17, .062, .006), .003))
    P, N = side_line(S, [(-.052, 1.55), (-.052, 2.70)])
    side.append(tube("GRAB RAIL", "black", [P[0], P[0] + N[0] * .05, P[1] + N[1] * .05, P[1]], .014, 8))
    # side marker, indicator
    P, N = side_line(S, [(-.44, 1.26), (1.0, 1.86)])
    side.append(dress(S, "SIDE MARKER", "reflex_amber", P[0] + N[0] * .008, N[0], (.12, .035, .018), .006))
    # mirrors: two heads on one arm; a ramp mirror over the door
    big = [p.moved(t=(1.10, 1.30, 2.60)) for p in mirror(.44, .25, .16, "body", near)] + [p.moved(t=(1.10, 1.30, 2.24)) for p in mirror(.24, .25, .15, "body", near)]
    side += big
    for z in (2.76, 2.41, 2.20):
        side.append(tube("MIRROR ARM", "black", [(1.06, 1.12, z), (1.11, 1.24, z + .01), (1.13, 1.36, z + .01)], [.018, .018, .015], 8))
    side.append(tube("MIRROR ARM", "black", [(1.115, 1.29, 2.14), (1.115, 1.29, 2.82)], .016, 8))
    # air vanes behind the cab
    zz = np.linspace(0, 1, 7)
    ed = [(BACK - .02, 1.232, 1.18), (BACK - .02, 1.222, 2.4), (BACK - .02, 1.195, 3.0), (BACK - .02, 1.12, 3.44)]
    P = np.array([[np.interp(t, [0, .45, .75, 1], [e[c] for e in ed]) for c in range(3)] for t in np.linspace(0, 1, 9)])
    nrm = np.array([0, 1, .05])
    side.append(bar("AIR VANE", "body", P, rounded([(-.018, 0), (0, 0), (-.03, .36), (-.045, .36)], [.006, .003, .005, .005], 2) if False else [(-.020, .0), (.0, .0), (-.004, .10), (-.018, .25), (-.045, .37), (-.058, .365), (-.032, .24), (-.022, .10)], [nrm] * 9, angle=30))
    side.append(bar("AIR VANE EDGE", "black", P + [0, 0, 0], [(-.050, .366), (-.044, .372), (-.058, .43), (-.064, .425)], [nrm] * 9))
    out += side + [p.mirrored() for p in side]
    for x in (0,):
        for s in (1, -1):
            f = fender_liner(x, AZ, ARCH + .002, .80, 1.20, -5, 185, 28 if near else 10)
            out.append(f if s > 0 else f.mirrored())
            out.append(rbox("MUD FLAP", "black", (.012, .36, .50), (-ARCH - .005, s * 1.03, .46), .004, 1))
            out.append(rbox("CAB UNDERSIDE", "dark", (.36, .42, .04), (-.68, s * 1.0, 1.11), .005, 1))


def chassis(out, near, body=None):
    E = RX - (.98 if body is None else 2.12)                          # the frame's end
    C = [(-.0, -.135), (.075, -.135), (.075, -.127), (.008, -.127), (.008, .127), (.075, .127), (.075, .135), (.0, .135)]
    for s in (1, -1):
        out.append(bar("CHASSIS RAIL", "chassis", [(1.0, s * .425, .90), (E + .04, s * .425, .90)], [(a * -1, b) for a, b in C], [0, float(s), 0]))
    for x in (-.95, -2.2, -2.95, RX - .65, E + .06):
        out.append(rbox("CROSS MEMBER", "chassis", (.10 if x > E + .1 else .03, .85, .20), (x, 0, .90), .01, 1))
    # catwalk
    cat = len(out)
    out.append(rbox("CATWALK", "alu", (.90, 1.55, .025), (-1.52, 0, 1.055), .004, 1))
    if near:
        out += [rbox("CATWALK RIB", "alu", (.80, .012, .008), (-1.52, y, 1.070), 0, 0) for y in np.linspace(-.72, .72, 17)]
    if body: del out[cat:]
    # fuel tanks, battery box, air dryer
    for s in (1, -1):
        L, x0 = (1.15, -1.62) if s > 0 else (.80, -1.95)
        out.append(rbox("FUEL TANK", "alu", (L, .64, .62), (x0, s * .86, .68), .13, 3))
        for q in (-.32, .32):
            out.append(rbox("TANK STRAP", "steel", (.045, .655, .635), (x0 + q * L, s * .86, .68), .135, 2))
        out.append(revolve("TANK CAP", "black", [(0, .035), (.048, .035), (.055, .028), (.055, -.01)], 20, "z").moved(t=(x0 + .22, s * 1.02, .99)))
        out.append(rbox("STEP", "black", (.40, .10, .03), (x0 - .1, s * 1.20, .42), .008, 1))
        out.append(rbox("STEP", "black", (.40, .10, .03), (x0 - .1, s * 1.205, .72), .008, 1))
    out.append(rbox("BATTERY BOX", "black", (.60, .60, .46), (-1.15, -.88, .72), .03, 2))
    for q in range(3):
        out.append(rbox("BATTERY BOX RIB", "black", (.54, .02, .05), (-1.15, -1.185, .60 + .12 * q), .01, 1))
    for y in (-.18, .18):
        out.append(tube("AIR TANK", "chassis", [(-2.55, y - .0, .66), (-3.15, y, .66)], .115, 16))
    out.append(rbox("SILENCER", "steel", (.62, .60, .52), (-2.72, -.86, .70), .08, 3) if False else rbox("SILENCER", "steel", (.50, .56, .50), (-2.67, -.87, .70), .08, 3))
    # rear axle, bags, springs, shaft
    out.append(tube("REAR AXLE", "castiron", [(RX, -.78, AZ), (RX, .78, AZ)], .085, 14))
    out.append(revolve("DIFFERENTIAL", "castiron", [(0, -.17), (.10, -.16), (.19, -.05), (.20, .05), (.12, .17), (0, .19)], 20).moved(t=(RX, 0, AZ + .01)))
    out.append(tube("DRIVE SHAFT", "chassis", [(-.6, 0, .78), (RX + .22, 0, AZ + .03)], .055, 12))
    out.append(tube("FRONT AXLE", "castiron", [(0, -.80, AZ - .05), (0, -.55, AZ - .13), (0, .55, AZ - .13), (0, .80, AZ - .05)], .06, 10))
    for s in (1, -1):
        for d in (-.42, .42):
            out.append(revolve("AIR SPRING", "rubber", [(0, .15), (.11, .15), (.135, .10), (.125, .03), (.14, -.03), (.115, -.09), (.08, -.10), (.08, -.14), (0, -.14)], 20, "z").moved(t=(RX + d, s * .50, .66)))
        out.append(bar("SPRING BEAM", "chassis", [(RX + d, s * .50, AZ + .02 - .05 * abs(d) / .5) for d in np.linspace(-.55, .55, 7)], [(-.025, -.05), (.025, -.05), (.025, .05), (-.025, .05)], [0, 0, 1.0]))
        out.append(tube("SHOCK", "chassis", [(RX + .18, s * .60, .95), (RX + .24, s * .62, .42)], .035, 10))
        # mudguards over the twins, in three pieces as on real tractors, with a rolled edge
        for a0, a1, m in ((8, 58, "black"), (62, 118, "black"), (122, 176, "black")):
            a = np.radians(np.linspace(a0, a1, 12 if near else 5))
            path = np.stack([RX + .60 * np.cos(a), np.full(len(a), s * .925), AZ + .60 * np.sin(a)], 1)
            up = np.stack([np.cos(a), 0 * a, np.sin(a)], 1)
            sec = [(0, -.325), (.0, -.315), (.012, -.300), (.012, .300), (.0, .315), (0, .325), (-.030, .325), (-.030, .319), (-.006, .305), (.004, .295), (.004, -.295), (-.006, -.305), (-.030, -.319), (-.030, -.325)]
            out.append(bar("MUDGUARD", m, path, sec, up, angle=30))
        out.append(rbox("MUD FLAP", "black", (.012, .62, .42), (RX - .615, s * .925, .42), .004, 1))
        out.append(tube("MUDGUARD ARM", "chassis", [(RX - .05, s * .42, 1.02), (RX - .05, s * 1.10, 1.085)], .022, 8))
    if body is None: fifth_wheel(out)
    back(out, near, E, body)
    out.append(rbox("ENGINE", "castiron", (1.7, .78, .62), (.0, 0, .84), .08, 1))


def fifth_wheel(out):
    hor = [(-.42, -.46), (-.20, -.46), (.18, -.40), (.44, -.24), (.44, .24), (.18, .40), (-.20, .46), (-.42, .46), (-.55, .33), (-.52, .16), (-.30, .055), (-.02, .055), (.02, .0), (-.02, -.055), (-.30, -.055), (-.52, -.16), (-.55, -.33)]
    fx = RX + .45
    fw = plate("FIFTH WHEEL", "grease", rounded(hor, .035, 4), TOP, 1.165, 1.215, .008)
    out.append(fw.moved(t=(fx, 0, 0)))
    for s in (1, -1):
        out.append(rbox("FIFTH WHEEL STAND", "chassis", (.30, .12, .16), (fx - .05, s * .37, 1.095), .02, 1))
    out.append(rbox("MOUNTING PLATE", "chassis", (.95, .98, .02), (fx - .05, 0, 1.045), .004, 1))


def back(out, near, E, body):
    """The back: lamp bar, lamps, plate, tow coupling, the hoses of a tractor."""
    out.append(rbox("REAR BEAM", "chassis", (.06, 2.10, .16), (E, 0, .70), .015, 1))
    for s in (1, -1):
        out.append(rbox("REAR LAMP", "black", (.09, .43, .15), (E - .04, s * .80, .70), .025, 1))
        for y, m in ((.64, "lens_red"), (.76, "lens_white"), (.86, "lens_amber"), (.96, "lens_red")):
            out.append(rbox("REAR LAMP", m, (.03, .095, .115), (E - .078, s * y, .70), .010, 1))
    out += number_plate(np.array([E - .035, 0, .70]), np.array([-1.0, 0, 0]), "FR-826-T", near)
    out.append(rbox("TOW COUPLING", "castiron", (.16, .20, .14), (E - .02, 0, .90), .03, 1))
    # the curly hoses
    if near and body is None:
        for y, m in ((-.26, "red_hose"), (-.12, "yellow_hose"), (.04, "black"), (.18, "black")):
            t = np.linspace(0, 1, 92)
            axis = np.stack([-.94 - .42 * t, y + .04 * np.sin(3 * t), 1.95 - .55 * t - .28 * np.sin(math.pi * t)], 1)
            ang = 2 * math.pi * 11 * t
            w = np.clip(np.minimum(t, 1 - t) / .06, 0, 1) * .036
            out.append(tube("AIR HOSE", m, axis + np.stack([w * np.cos(ang) * .5, w * np.cos(ang + 1.57), w * np.sin(ang)], 1), .0065, 4))
        out.append(rbox("HOSE PANEL", "black", (.05, .62, .16), (BACK - .045, -.04, 1.95), .015, 1))
        out.append(tube("HOSE POST", "chassis", [(-1.40, -.36, 1.06), (-1.40, -.36, 1.44), (-1.40, .28, 1.44), (-1.40, .28, 1.06)], .018, 8))


def box_body(out, near, x1, x0, top, paint, plate_text):
    """A dry-freight box: smooth walls in a metal frame, two rear doors with their lock bars, side guards, lamps, contour tape."""
    L, cx, z0, w = x1 - x0, (x0 + x1) / 2, 1.13, 2.55
    H, cz = top - z0, (top + z0) / 2
    g = 1 if not near else 2
    out.append(rbox("BOX WALL", paint, (L - .06, w - .02, H - .06), (cx, 0, cz), .012, g))
    t = .075
    for s in (1, -1):
        for z in (z0 + t / 2, top - t / 2): out.append(rbox("BOX FRAME", "alu", (L, .06, t), (cx, s * (w / 2 - .028), z), .012, g))
        for x in (x0 + .05, x1 - .05): out.append(rbox("BOX POST", "alu", (.10, .10, H), (x, s * (w / 2 - .047), cz), .03, g))
        out.append(rbox("CONTOUR TAPE", "tape_white", (L - .3, .002, .05), (cx, s * (w / 2 - .009), z0 + .16), 0, 0))
        out.append(rbox("SIDE GUARD", "alu", (abs(RX) - 3.55, .03, .10), ((RX + .72 - 2.83) / 2, s * 1.21, .55), .008, 1))
        out.append(rbox("SIDE GUARD", "alu", (abs(RX) - 3.55, .03, .10), ((RX + .72 - 2.83) / 2, s * 1.21, .82), .008, 1))
        for x in np.linspace(RX + .85, -2.95, 3): out.append(rbox("GUARD POST", "chassis", (.05, .03, .62), (x, s * 1.185, .80), .004, 1))
        for x in np.linspace(x0 + .6, x1 - .6, 4): out.append(rbox("SIDE MARKER", "reflex_amber", (.11, .016, .035), (x, s * (w / 2 + .002), z0 + .035), .005, 1))
        out.append(rbox("END MARKER", "lens_red", (.03, .05, .10), (x0 - .005, s * (w / 2 - .05), top - .05), .008, 1))
        out.append(rbox("END MARKER", "lens_white", (.03, .05, .10), (x1 + .005, s * (w / 2 - .05), top - .05), .008, 1))
        # rear: a door leaf, its seal, hinges, two lock bars with handles
        out.append(rbox("BOX DOOR", paint, (.03, w / 2 - .115, H - .17), (x0 - .006, s * (w / 4 - .05), cz), .008, g))
        for z in np.linspace(z0 + .25, top - .25, 4): out.append(rbox("BOX HINGE", "steel", (.03, .16, .07), (x0 - .024, s * (w / 2 - .13), z), .008, 1))
        for y in (.16, .52):
            out.append(tube("LOCK BAR", "steel", [(x0 - .045, s * y, z0 + .05), (x0 - .045, s * y, top - .05)], .014, 8))
            out.append(rbox("LOCK HANDLE", "steel", (.018, .30, .035), (x0 - .062, s * (y + .13), 1.72), .006, 1))
            for z in np.linspace(z0 + .12, top - .12, 4): out.append(rbox("LOCK GUIDE", "steel", (.03, .07, .045), (x0 - .038, s * y, z), .006, 1))
        out.append(rbox("CONTOUR TAPE", "tape_red", (.002, w / 2 - .25, .05), (x0 - .0225, s * (w / 4 - .03), z0 + .13), 0, 0))
    out.append(rbox("BOX FRAME", "alu", (.08, w - .04, .11), (x0 + .03, 0, z0 + .03), .012, g))
    out.append(rbox("BOX FRAME", "alu", (.08, w - .04, .09), (x0 + .03, 0, top - .045), .012, g))
    for x in np.arange(x0 + .4, x1 - .3, .62): out.append(rbox("CROSS BEARER", "chassis", (.05, 2.4, .09), (x, 0, z0 - .05), .004, 1))
    out.append(rbox("UNDERRUN BAR", "chassis", (.10, 2.36, .12), (x0 + .12, 0, .50), .015, 1))
    for s in (1, -1): out.append(rbox("UNDERRUN ARM", "chassis", (.08, .06, .45), (x0 + .16, s * .48, .72), .006, 1))
    if near:
        for y in np.linspace(-1.0, 1.0, 9)[:0]: pass


def wheels_of(near):
    tb = wheels.tyre(RT, WT, .2858 + .016, 32 if near else 12, near, truck=True, block=.010)
    fr, rr = wheels.steel_truck(.2858, WT, near), wheels.steel_truck(.2858, WT, near, rear=True)
    ti = wheels.tyre(RT, WT, .2858 + .016, 24 if near else 10, False)
    turn = np.diag([-1., -1., 1.])
    out = []
    for nm, x, s in (("wheel_fl", 0, 1), ("wheel_fr", 0, -1), ("wheel_rl", RX, 1), ("wheel_rr", RX, -1)):
        if x == 0:
            ps = [p.moved(t=(0, 1.04, AZ)) for p in [tb] + fr]
        else:
            inner = [ti, fr[0]]
            ps = [p.moved(t=(RX, 1.085, AZ)) for p in [tb] + rr] + [p.moved(turn, (RX, .74, AZ)) for p in (inner if near else [])]
        out += [p.moved(node=nm) if s > 0 else p.mirrored(node=nm) for p in ps]
    return out


AXLES = [(0, 1.04, RT), (0, -1.04, RT), (RX, .92, RT), (RX, -.92, RT)]
VIEWS = {"c": ((3.6, 2.4, 2.2), (1.0, .75, 2.0), 45), "q": ((5.6, 4.4, 1.7), (-.7, .15, 1.62), 30), "s": ((-1.7, 14, 1.7), (-1.7, 0, 1.75), 60), "f": ((11, .8, 1.7), (0, 0, 1.8), 80),
         "r": ((-8.6, 4.6, 2.3), (-2.4, 0, 1.45), 32), "lamp": ((3.2, 2.1, 1.1), (1.15, .82, .85), 45), "t": ((-6.5, -4.5, 4.6), (-2.2, 0, 1.2), 34)}
FAR = ([((3.95, .95, .30), (-2.8, 0, .90)), ((1.75, 2.36, .62), (-1.75, 0, .68)), ((1.0, 2.4, .10), (RX, 0, 1.06))], [(0, 1.04, RT, .3), (0, -1.04, RT, .3), (RX, .92, RT, .62), (RX, -.92, RT, .62)])
