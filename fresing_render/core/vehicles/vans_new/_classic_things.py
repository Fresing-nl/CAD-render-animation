"""What stands on, in and under the classic van's sheet (task 0887i; no Blender): lamps, bumpers, badge, wipers, mirrors, inside, the engine at the rear, the camper's roof."""
from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

from ..kit import LEVEL, Part, bar, circle, plate, rbox, rect, revolve, rounded, tube
from ..parts import Lamp, dress, facing, fr_badge, lamp_over, number_plate, tagged
from ..van_kit import FRONT, PLAIN, SIDE, TOP, cross, grown, m3, part, prism, resample, soft_box, solid, sym, through


def turned(out):
    """The axes (x = out, y, z) of something round that looks along ``out``."""
    w = np.asarray(out, float) / np.linalg.norm(out)
    u = np.cross([0, 0, 1.0], w)
    u /= np.linalg.norm(u)
    return np.stack([w, u, np.cross(w, u)], 1)


# --------------------------------------------------------------------------------------------- round lamps
def round_head(at, r, names, deep=.10, housing=0.0, ring="chrome", look=(1, 0, .03), fine=True):
    """A round headlamp: domed ribbed glass, bright bowl and bulb, a bright ring; ``housing`` = metres of painted barrel behind it. ``at`` = the middle of the glass's rim."""
    light = LEVEL[0] == "light"
    n = 12 if light else 48 if fine else 32
    R, out = turned(look), []
    dome = [(r * math.sin(a), .030 * (math.cos(a) - math.cos(1.25)) / (1 - math.cos(1.25))) for a in [0]] + [(r * q, .030 * math.sqrt(max(0, 1 - q * q))) for q in ((.55, 1.0) if light else (.25, .5, .72, .88, .97, 1.0))]
    if light:
        out.append(tagged(revolve("HEAD LAMP REFLECTOR", "reflector", [(0, .018), (r, 0)], n, "x", 60), names[0], "face"))
    else:
        out.append(revolve("HEAD LAMP DOME", "clear", [(a, b + .002) for a, b in dome], n, "x", 60))
        bowl = [(0, -deep)] + [(r * .98 * q, -deep * (1 - q * q)) for q in (.2, .4, .6, .8, .95, 1.0)]
        out.append(tagged(revolve("HEAD LAMP REFLECTOR", "reflector", bowl, n, "x", 60), names[0], "reflector"))
        out.append(tagged(revolve("HEAD LAMP SOURCE", "white_lamp", [(0, -deep * .30), (.012, -deep * .34), (.013, -deep * .7), (0, -deep * .72)], 14, "x", 60), names[0], "source"))
        out.append(tagged(revolve("HEAD LAMP SOURCE", "white_lamp", [(0, -deep * .74), (.016, -deep * .76), (.014, -deep * .9)], 14, "x", 60), names[1], "source"))
        for k in (-2, -1, 0, 1, 2):                                                             # the upright flutes in the glass
            y = k * r * .30
            h = math.sqrt(max(r * r - y * y, 0)) * .84
            pts = [(.031 * math.sqrt(max(0, 1 - (y * y + z * z) / r / r)) + .001, y, z) for z in np.linspace(-h, h, 9)]
            out.append(bar("HEAD LAMP FLUTE", "clear", pts, [(0, -.004), (.0022, 0), (0, .004)], [1.0, 0, 0], caps=False))
    out.append(revolve("HEAD LAMP BEZEL", ring, [(r - .006, .002), (r + .001, .009), (r + .010, .007), (r + .016, -.004), (r + .017, -.020), (r + .012, -.030)], n, "x", 50))
    if housing:
        out.append(revolve("HEAD LAMP BARREL", "body", [(r + .011, -.016), (r + .016, -.024), (r + .019, -.045), (r + .021, -housing)], n, "x", 50))
    out = [facing(p, 1) if p.name in ("HEAD LAMP REFLECTOR", "HEAD LAMP DOME") else p for p in out]
    lamps = [Lamp(m, kind, tuple(float(q) for q in at), (1.0, 0.0, 0.0), 2 * r, 2 * r) for m, kind in zip(names, ("dipped", "main"))]
    return [p.moved(R, at) for p in out], lamps


def small_round(name, tag, kind, at, look, r, high=.028, mat="lens_amber", ring="chrome", tall=1.0, fine=True, **kw):
    """A small lamp with a domed glass in a bright ring; ``tall`` = how many times as high as wide."""
    n = 10 if LEVEL[0] == "light" else 36 if fine else 24
    S = np.diag([1.0, 1.0, tall])
    g = revolve(name + " DOME", mat, [(0, high), (r * .45, high * .93), (r * .80, high * .66), (r * .97, high * .22), (r, 0)], n, "x", 60)
    got = [tagged(g, tag, "face" if LEVEL[0] == "light" else "lens"), revolve(name + " BEZEL", ring, [(r - .002, .003), (r + .002, .007), (r + .006, .003), (r + .007, -.014)], n, "x", 50)]
    R = turned(look)
    for p in got:
        p.V = p.V @ S.T
    got = [p.moved(R, at) for p in got]
    return got, [lamp_over(tag, kind, got[:1], (1, 0, 0) if look[0] > .5 else (-1, 0, 0) if look[0] < -.5 else (0, 1, 0), **kw)]


def badge(P, N, r, mat="chrome", near=True, close=True):
    """Our own round badge: a ring, and in it the mark's letters cut from the same bright metal."""
    R = turned(N)
    out = [revolve("BADGE RING", mat, [(r * .86, -.004), (r * .865, .008), (r * .885, .012), (r * .975, .012), (r, .008), (r + .001, -.004)], 60 if close else 30 if near else 14, "x", 50).moved(R, P)]
    got = fr_badge(np.asarray(P, float) - turned(N)[:, 0] * .012, np.asarray(N, float), r * 1.22, near)
    if near:
        out += [replace(p, mat=mat if p.mat == "chrome" else p.mat) for p in got[2:]]
    else:
        out.append(replace(got[1], mat=mat, name="BADGE"))
    return out


# --------------------------------------------------------------------------------------------- bumpers
def way_round(s, z, out, x0, back=False, n=61, near=None):
    """The line round the nose (or the rear) ``out`` metres before the sheet at height z, from x0 on the right round to x0 on the left -> points, normals (level)."""
    c = np.array([s.B.front - 1.05, 0.0]) if not back else np.array([s.B.rear + 1.05, 0.0])
    end = float(s.B.side(np.array([x0]), np.array([z]))[0])
    half = math.atan2(end, (x0 - c[0]) * (-1 if back else 1))
    a = np.linspace(-half, half, n if s.near else 13)
    d = np.stack([np.cos(a) * (-1 if back else 1), np.sin(a), 0 * a], 1)
    h, s.S.height = s.S.height, None
    P, N = s.S.on_many([c[0], c[1], z] + 4 * d, -d)
    s.S.height = h
    N = N * [1, 1, 0]
    N /= np.linalg.norm(N, axis=1, keepdims=True)
    k = np.array([.25, .5, .25])
    for _ in range(6):
        N[1:-1] = k[0] * N[:-2] + k[1] * N[1:-1] + k[2] * N[2:]
    N /= np.linalg.norm(N, axis=1, keepdims=True)
    near = near if near is not None else .010 if back else .020
    return P + N * (near + (out - near) * np.abs(N[:, :1]) ** 1.5), N                             # beside the wheels it lies close to the sheet


def bumper(s, name, z, x0, out, mat, back=False, high=.118, strip="", guards="", tube_r=.017, near=None):
    """A pressed bumper round the nose or the rear: C-shaped, its ends drawn in. ``strip`` = the material of a line along it; ``guards`` = ``posts`` or ``bar`` (posts with a rail above it)."""
    P, N = way_round(s, .56, out, x0, back, near=near)
    P[:, 2] = z
    return blade(P, N, name, mat, 2 if LEVEL[0] == "close" else int(s.near), "ends" if back else "all", high, strip, guards, tube_r)


def blade(P, N, name, mat, near=True, rail_on="all", high=.118, strip="", guards="", tube_r=.017):
    """The same along a line: ``P`` from the right end round to the left one, ``N`` its level normals. The parts of ``van_parts/classic.py`` draw it too.
    ``rail_on``: the rail runs between the guards ("mid"), outside them ("ends") or both ("all")."""
    e = np.minimum(np.arange(len(P)), np.arange(len(P))[::-1]) / max(1, len(P) - 1)
    P -= N * ((.030 if near else .010) * np.clip(1 - e / .035, 0, 1) ** 2)[:, None]                                  # the ends turn in
    b = high / 2
    sec = [(-.030, -b), (.004, -b - .001), (.021, -b + .005), (.0265, -b + .018), (.026, -b * .3), (.0235, b * .25), (.018, b - .020), (.009, b - .006), (-.006, b), (-.030, b - .002), (-.026, b - .012), (-.004, b - .014), (.006, 0), (-.026, -b + .010)]
    if not near:
        sec = [(-.030, -b), (.022, -b + .004), (.022, b - .012), (-.030, b)] if PLAIN[0] else [(-.030, -b), (.018, -b + .010), (.026, 0), (.018, b - .010), (-.030, b)]
        P, N = (P[::2], N[::2]) if PLAIN[0] and len(P) > 11 else (P, N)
    L = [bar(name, mat, P, sec, N, angle=50)]
    if strip:
        k = slice(3, -3) if near else slice(None)
        L.append(bar(name + " STRIP", strip, P[k] + N[k] * .024, [(-.004, -.014), (.004, -.014), (.008, -.006), (.008, .006), (.004, .014), (-.004, .014)], N[k], angle=40))
    if guards:
        for side in (1, -1):
            i = np.abs(P[:, 1] - side * .395).argmin()
            p, q = P[i], N[i]
            up, low = .118 if guards == "bar" else .092, .070
            sec2 = [(-.030, -.026), (.016, -.024), (.026, -.012), (.026, .012), (.016, .024), (-.030, .026)]
            zs = np.linspace(-low, up, 9 if near == 2 else 5 if near else 2)
            swell = .020 * np.sqrt(np.clip(1 - np.abs((zs - (up - low) / 2) / ((up + low) / 2)) ** 3, 0, 1))
            L.append(bar(name + " GUARD", mat, [p + q * (.010 + w) + [0, 0, h] for h, w in zip(zs, swell)], sec2, q, angle=50))
            if guards == "bar" and rail_on != "mid":
                on = P[:, 1] * side > .395
                way, wn = (P[on], N[on]) if side > 0 else (P[on][::-1], N[on][::-1])
                m = len(way)
                stop = max(1, min(int(m * .72), m - 3))
                rail = [a + b_ * .012 + [0, 0, .088] for a, b_ in zip(way[:stop], wn[:stop])]
                rail += [way[min(stop + 1, m - 1)] + wn[min(stop + 1, m - 1)] * .008 + [0, 0, .070], way[min(stop + 2, m - 1)] + [0, 0, .035]]
                L.append(tube(name + " RAIL", mat, rail if near == 2 else rail[:-1:2] + rail[-1:] if near else rail[::3] + rail[-1:], tube_r, 10 if near == 2 else 6 if near else 3))
        if guards == "bar":
            mid = [p_ + n_ * .012 + [0, 0, .088] for p_, n_ in zip(P, N) if abs(p_[1]) <= .40]
            if rail_on != "ends":
                L.append(tube(name + " RAIL", mat, mid if near == 2 else mid[:-1:max(1, len(mid) // 4)] + mid[-1:] if near else mid[::max(1, len(mid) - 1)], tube_r, 10 if near == 2 else 6 if near else 3))
    return L


# --------------------------------------------------------------------------------------------- on the sheet
def wipers(s, foot, z, span):
    """Two short wipers at rest: arm and blade in one line. ``foot`` = the height of their spindles under the glass, ``z`` = that of the blades' tips, ``span`` = [(y of the spindle, of the tip)]."""
    L = []
    for y, tip in span:
        at = lambda q: (y + (tip - y) * q, foot + (z - foot) * q)                                  # noqa: E731
        b, bn = s.line([at(q) for q in np.linspace(.30, 1.0, 11)], "front")
        L.append(bar("WIPER BLADE", "black", b + bn * .004, [(.006, -.005), (.006, .005), (.0, .006), (-.012, .0015), (-.012, -.0015), (.0, -.006)], bn))
        f, fn = s.line([at(0.0)], "front")
        L.append(revolve("WIPER FOOT", "chrome", [(0, .026), (.010, .024), (.013, .012), (.017, .004), (.018, -.004)], 18, "x").moved(turned(fn[0]), f[0]))
        L.append(bar("WIPER ARM", "chrome", through([f[0] + fn[0] * .020, b[1] + bn[1] * .020, b[5] + bn[5] * .013], .03), [(-.002, -.005), (.002, -.004), (.003, 0), (.002, .004), (-.002, .005)], fn[0]))
    return L


def arm_mirror(s, v, at, look, head, r=(.062, .092), mat="chrome"):
    """A mirror on a bent arm: ``at`` = its foot (x, z) on the side, ``head`` = the middle of its glass, ``r`` = half its width and height."""
    P, N = s.line([at], "side")
    return mirror(P[0], N[0], look, head, r, mat, s.near)


def mirror(P, N, look, head, r, mat="chrome", near=True):
    """The same from its foot ``P`` on the sheet, whose normal is ``N``."""
    c = np.asarray(head, float)
    L = [tube("MIRROR ARM", mat, [P - N * .004, P + N * .05, P * .35 + c * .65 + [.012, .01, -.03], c + [.022, 0, 0]], .0065, 10 if near else 5, spline=5 if near else 0),
         revolve("MIRROR FOOT", mat, [(0, .016), (.010, .015), (.017, .008), (.020, 0)], 18 if near else 6, "x").moved(turned(N), P)]
    o = rounded([(-r[0], -r[1]), (r[0], -r[1]), (r[0], r[1]), (-r[0], r[1])], min(r) * .92, 9 if near else 2)
    k, rows = len(o), [(0, 1.0), (.008, 1.0), (.018, .94), (.026, .74), (.029, .35)]
    V = np.concatenate([np.stack([np.full(k, d), o[:, 0] * q, o[:, 1] * q], 1) for d, q in rows])
    i, j = np.arange(k), (np.arange(k) + 1) % k
    T = np.concatenate([np.concatenate([np.stack([a * k + i, a * k + j, (a + 1) * k + j], 1), np.stack([a * k + i, (a + 1) * k + j, (a + 1) * k + i], 1)]) for a in range(len(rows) - 1)]
                       + [np.stack([np.full(k - 2, (len(rows) - 1) * k), (len(rows) - 1) * k + np.arange(1, k - 1), (len(rows) - 1) * k + np.arange(2, k)], 1)])
    shell = part("MIRROR SHELL", mat, V, T, 60)
    g = o * .95
    glass = Part("MIRROR GLASS", "mirror", np.stack([np.full(k, .002), g[:, 0], g[:, 1]], 1), np.stack([np.zeros(k - 2, int), np.arange(2, k), np.arange(1, k - 1)], 1), np.tile([-1.0, 0, 0], (k, 1)))
    back = Part("MIRROR", "black", glass.V + [-.0006 + .0012, 0, 0], glass.T.copy(), glass.N.copy())
    a = math.radians(look)
    R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.0]])
    return L + [p.moved(R, c) for p in (shell, glass, back)]


def lever_handle(s, x, z, look="side", way=1, mat="chrome"):
    """A bright handle: a round foot with the grip lying before the sheet, towards ``way``."""
    P, N = s.line([(x, z), (x + way * .135, z)], look)
    L = [revolve("DOOR HANDLE", mat, [(0, .030), (.011, .030), (.014, .022), (.014, .010), (.022, .006), (.024, 0)], 20 if s.near else 6, "x").moved(turned(N[0]), P[0])]
    q = [P[0] + N[0] * .026, P[0] * .5 + P[1] * .5 + (N[0] + N[1]) * .5 * .036, P[1] + N[1] * .030]
    L.append(tube("DOOR HANDLE", mat, q, .0095, 12 if s.near else 5, spline=5 if s.near else 0, flat=.8))
    return L


def hinge(s, P, N, tall=.066, mat="body"):
    """An outside hinge: a barrel and its two short leaves."""
    out = [tube("DOOR HINGE", mat, [P + N * .008 - [0, 0, tall / 2], P + N * .008 + [0, 0, tall / 2]], .0095, 12 if s.near else 5)]
    if s.near:
        out.append(dress(s.S, "DOOR HINGE", mat, P + N * .002, N, (.052, tall * .82, .010), .004))
    return out


# --------------------------------------------------------------------------------------------- inside
def cab_inside(v, s, face, wall, behind):
    """The driver's place: a painted dashboard with one round instrument, a big thin wheel lying nearly flat, a bench, the low wall behind it."""
    out, S, B, near, split = v.out, s.S, s.B, s.near, face.id == "split"
    wx, wz, lean, sy = (.20, 1.045, 1.02, .42) if split else (.27, 1.030, .98, .42)
    v.steer = ((wx, sy, wz), (-math.cos(lean), 0, math.sin(lean)))
    if not near:
        return
    floor = .600
    out += [rbox("FLOOR", "interior", (.30 - wall, .98, .03), ((.30 + wall) / 2, 0, floor), .005, 1), rbox("FLOOR", "interior", (.34, 1.16, .03), (.46, 0, floor), .005, 1)]
    top, w = .748, .30 - wall                                                                      # the wheels' boxes: one sits on them; hollow, the wheel turns in there
    for k in (1, -1):
        out += [rbox("WHEEL BOX", "grey", (w, .27, .012), ((.30 + wall) / 2, k * .621, top), 0, 0), rbox("WHEEL BOX", "grey", (w, .012, top - floor), ((.30 + wall) / 2, k * .489, (top + floor) / 2), 0, 0),
                rbox("WHEEL BOX", "grey", (.012, .27, top - floor), (.30, k * .621, (top + floor) / 2), 0, 0)]
    x, z = (.50, 1.150) if split else (.56, 1.135)
    ys = np.linspace(-.66, .66, 25)
    path = np.stack([x - .16 * (np.abs(ys) / .66) ** 2.2, ys, np.full(25, z)], 1)
    sec = [(-.10, .085), (-.02, .080), (.012, .060), (.018, .030), (.004, -.055), (-.014, -.075), (-.10, -.075)] if split else [(-.16, .070), (-.02, .070), (.030, .050), (.036, .010), (.020, -.070), (-.02, -.090), (-.16, -.090)]
    out.append(v.kept(S, bar("DASHBOARD", "body" if split else "black", path, sec, [-1.0, 0, 0], angle=40), .05))
    face_x = x - .016 if split else x - .034
    for y, r in (((sy, .062),) if split else ((sy, .060), (sy + .145, .056), (sy - .145, .056))):
        c = np.array([face_x - .16 * (abs(y) / .66) ** 2.2, y, z + .005])
        out += [revolve("INSTRUMENTS", "chrome", [(r * .93, .004), (r, .008), (r * 1.06, .002), (r * 1.07, -.03)], 32, "x").moved(np.diag([-1., -1., 1.]), c),
                revolve("INSTRUMENTS", "gloss", [(0, .003), (r * .95, .003)], 32, "x").moved(np.diag([-1., -1., 1.]), c)]
    c = np.array([face_x, 0, z])
    out += [rbox("INSTRUMENTS", "chrome", (.010, .19, .055), c + [-.002, 0, 0], .004, 1), rbox("INSTRUMENTS", "dark", (.012, .17, .036), c + [-.004, 0, 0], .003, 1)]
    out.append(rbox("GRAB HANDLE", "black", (.02, .24, .022), c + [-.035, -.44, .01], .009, 2))
    a = np.linspace(0, 2 * math.pi, 49)[:-1]                                                      # the wheel: a thin ring, two spokes, a round knob
    r = .205
    w = [tube("STEERING WHEEL", "cream" if split else "black", [(0, r * math.cos(q), r * math.sin(q)) for q in a], .0105, 8, closed=True),
         bar("STEERING WHEEL", "cream" if split else "black", [(.0 + .035 * (1 - abs(q)), r * q, -.012 * (1 - q * q)) for q in np.linspace(-1, 1, 13)], [(-.005, -.016), (.005, -.016), (.005, .016), (-.005, .016)], [1.0, 0, 0]),
         revolve("STEERING WHEEL", "cream" if split else "black", [(0, -.004), (.030, -.001), (.040, .012), (.042, .045)], 24, "x")]
    c_, d_ = math.cos(-lean), math.sin(-lean)
    out += [p.moved([[c_, 0, d_], [0, 1, 0], [-d_, 0, c_]], (wx, sy, wz)) for p in w]
    out.append(tube("STEERING COLUMN", "dark", [(wx + .012, sy, wz - .03), (wx + .30, sy, floor + .02)], .021, 10))
    out.append(tube("GEAR LEVER", "black", [(-.02, .05, floor), (.02, .05, floor + .22), (-.03, .05, floor + .42)], .007, 8, spline=5))
    out.append(revolve("GEAR LEVER", "black", [(0, .022), (.014, .016), (.017, .002), (.012, -.012), (0, -.016)], 14, "z").moved(t=(-.03, .05, floor + .43)))
    bench(out, -.115, 0, floor, 1.28, .80, 1.30, near, box=True)
    h = float(B.side(np.array([wall]), np.array([1.0]))[0]) - .055
    top = B.top - .10 if behind == "solid" else 1.16 if behind == "none" else B.top - .10
    zs = np.linspace(floor - .10, top, 14)
    yy = np.array([float(B.side(np.array([wall]), np.array([q]))[0]) for q in zs]) - .050
    o = np.concatenate([np.stack([yy, zs], 1), np.stack([-yy[::-1], zs[::-1]], 1)])
    hole = rect(-.50, 1.30, .50, 1.60, .05, 4)
    M = cross(o) - cross(hole) if behind == "window" else cross(o)
    out.append(solid("BULKHEAD", "cream", prism(M, FRONT, wall - .010, wall + .010), 30))
    if behind == "window":
        out.append(plate("BULKHEAD GLASS", "pane", hole, FRONT, wall - .003, wall + .003, 0))
    del h


def bench(out, x, y, floor, wide, seat, top, near=True, box=False, mat="cloth"):
    """A bench: cushion and back in cloth on a frame. ``seat`` / ``top`` = heights above the road, x = the middle of the cushion."""
    out.append(soft_box("SEAT", mat, (.46, wide, .13), (x, y, seat - .065), near, 0, .045))
    k = soft_box("SEAT", mat, (.12, wide, top - seat + .02), (0, 0, 0), near, 0, .045)
    a = math.radians(-9)
    out.append(k.moved(np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]]), (x - .235, y, (seat + top) / 2 + .01)))
    if box:
        out.append(rbox("SEAT BASE", "grey", (.44, wide - .04, seat - .13 - floor), (x, y, (seat - .13 + floor) / 2), .01, 1))
    elif near:
        for s_ in (1, -1):
            out.append(tube("SEAT LEG", "grey", [(x + .16, y + s_ * (wide / 2 - .05), floor), (x + .14, y + s_ * (wide / 2 - .05), seat - .12), (x - .16, y + s_ * (wide / 2 - .05), seat - .12), (x - .18, y + s_ * (wide / 2 - .05), floor)], .012, 7))


def behind_seats(v, van, face, wall, floor, camper):
    """The load floor with its step over the engine; benches, or a camper's cupboards and bed."""
    out, near = v.out, v.near
    shelf, end = -2.02 if face.id == "split" else -2.06, face.tail + .20
    if not near:
        return
    mat, x, top = "wood" if van.form == "closed" and not camper else "rubber", -1.975, floor + .285                # x: where the rear wheels' housings begin
    out += [rbox("LOAD FLOOR", mat, (wall - x, 1.52, .02), ((wall + x) / 2, 0, floor - .010), 0, 0), rbox("LOAD FLOOR", mat, (x - shelf, .97, .02), ((x + shelf) / 2, 0, floor - .010), 0, 0),
            rbox("LOAD FLOOR", "grey", (.012, .97, .285), (shelf, 0, floor + .1425), 0, 0), rbox("LOAD FLOOR", "grey", (.012, 1.52, .175), (shelf, 0, top + .0825), 0, 0),
            rbox("LOAD FLOOR", "grey", (shelf - end, 1.46, .02), ((shelf + end) / 2, 0, floor + .455), 0, 0)]
    for k in (1, -1):
        out += [rbox("WHEEL BOX", "grey", (.012, .28, .285), (x, k * .625, floor + .1425), 0, 0), rbox("WHEEL BOX", "grey", (x - shelf, .28, .012), ((x + shelf) / 2, k * .625, top), 0, 0),
                rbox("WHEEL BOX", "grey", (x - shelf, .012, .285), ((x + shelf) / 2, k * .489, floor + .1425), 0, 0)]
    if camper:
        z = floor
        out += [rbox("CUPBOARD", "birch", (.96, .40, .86), (-1.02, .575, z + .43), .006, 1), rbox("CUPBOARD TOP", "alu", (.98, .42, .024), (-1.02, .575, z + .872), .006, 1),
                rbox("CUPBOARD", "birch", (.46, .32, .62), (-2.34, .52, z + .77), .006, 1)]
        out += [rbox("CUPBOARD DOOR", "birch", (.29, .012, .60), (-1.02 + q, .369, z + .44), .004, 1) for q in (-.32, 0, .32)] + [rbox("CUPBOARD KNOB", "chrome", (.012, .014, .05), (-1.02 + q + .11, .356, z + .62), .004, 1) for q in (-.32, 0, .32)]
        out += [soft_box("BED CUSHION", "van_linen", (.56, 1.12, .13), (-1.76, -.12, z + .42), True, 0, .045), rbox("SEAT BASE", "birch", (.54, 1.10, .36), (-1.76, -.12, z + .18), .006, 1),
                soft_box("BED CUSHION", "van_linen", (.13, 1.12, .52), (-2.06, -.12, z + .72), True, 0, .045), soft_box("BED CUSHION", "van_linen", (shelf - end - .10, 1.30, .11), ((shelf + end) / 2 - .02, -.03, z + .52), True, 0, .04)]
        out += [soft_box("BED CUSHION", "van_linen", (.13, .74, .46), (wall - .085, -.34, z + .62), True, 0, .045), soft_box("BED CUSHION", "van_linen", (.42, .74, .12), (wall - .29, -.34, z + .42), True, 0, .04), rbox("SEAT BASE", "birch", (.40, .72, .36), (wall - .29, -.34, z + .18), .006, 1)]
        out.append(rbox("TABLE", "birch", (.52, .60, .024), (-1.20, -.10, z + .68), .008, 1))
    elif van.form in ("glazed", "half", "crew"):
        for x in {"glazed": (-1.02, -1.80), "half": (-1.02, -1.80), "crew": (-.86,)}[van.form]:
            bench(out, x, .0, floor, 1.36, floor + .44, floor + .92, near)


def curtains(v, s, windows, mat="van_linen"):
    """Cloth in waves behind the side windows, drawn a little open. ``windows`` = [(x front, x rear, z low, z high)]."""
    if not v.near:
        return
    L = []
    for x0, x1, z0, z1 in windows:
        wide = abs(x0 - x1)
        for a, b in ((x0 + .012, x0 - .27 * wide), (x1 + .24 * wide, x1 - .012)):
            n = max(9, int(abs(a - b) / .010))
            xs = np.linspace(a, b, n)
            rows = []
            for z in np.linspace(z0 - .03, z1 + .015, 5):
                y = s.B.side(xs, np.full(n, z)) - .062 + .010 * np.sin(np.arange(n) * 1.15 + x0 * 40)
                rows.append(np.stack([xs, y, np.full(n, z)], 1))
            V = np.concatenate(rows)
            i, r = np.meshgrid(np.arange(n - 1), np.arange(4))
            q = (r * n + i).ravel()
            T = np.concatenate([np.stack([q, q + 1, q + n + 1], 1), np.stack([q, q + n + 1, q + n], 1)])
            two = part("CURTAIN", mat, np.concatenate([V, V - [0, .001, 0]]), np.concatenate([T, T[:, ::-1] + len(V)]), 80)
            L.append(two)
        P = [(x, float(s.B.side(np.array([x]), np.array([z1 + .015]))[0]) - .062, z1 + .018) for x in np.linspace(x0, x1, 5)]
        L.append(tube("CURTAIN ROD", "alu", P, .003, 6))
    v.pair(L)


# --------------------------------------------------------------------------------------------- below
def below(v, s, face, wb, z, track):
    """What hangs under it: the flat floor, the front axle's two crosswise tubes with trailing arms, gearbox, swing axles, the engine with its cooling tins and the exhaust behind."""
    out, near, t = v.out, s.near, face.tail
    out += [rbox("UNDERSIDE", "dark", (wb - .92, 1.60, .02), (-wb / 2, 0, .405), .004, 0), rbox("UNDERSIDE", "dark", (.34, 1.04, .02), (.55, 0, .420), .004, 0), rbox("UNDERSIDE", "dark", (.90, 1.02, .02), (0, 0, .44), .004, 0),
            rbox("UNDERSIDE", "dark", (.92, 1.02, .02), (-wb, 0, .62), .004, 0)]
    out.append(rbox("ENGINE", "castiron", (.46, .62, .30), (-2.80, 0, .47), .05, 1 if near else 0))
    ex, low = t + .16, .335
    out.append(tube("SILENCER", "steel", [(ex, -.36, low + .06), (ex, .36, low + .06)], .062, 16 if near else 6))
    y = .34 if face.id == "split" else .50                                                       # the tail pipe comes out under the bumper on the left
    out.append(tube("TAIL PIPE", "steel", [(ex + .02, y - .04, low + .02), (ex - .06, y, low - .025), (ex - .28, y, low - .035)], .019, 16 if near else 5))
    if near:
        out.append(revolve("TAIL PIPE", "black", [(0, 0), (.0165, 0)], 16, "x").moved(np.diag([-1.0, -1.0, 1.0]), (ex - .2805, y, low - .035)))
    if not near:                                                                                 # from far away: what one sees between the wheels
        for size, at in (((.10, 1.16, .085), (-wb, 0, .345)), ((.50, .22, .24), (-2.30, 0, z + .05)), ((.06, 1.10, .15), (.145, 0, z + .005)), ((1.15, 1.42, .05), (-1.22, 0, .372)),
                         ((.05, .05, .24), (.145, .30, z)), ((.05, .05, .24), (.145, -.30, z))):
            out.append(rbox("UNDERSIDE", "dark", size, at, 0, 0))
        return
    for q in (z - .075, z + .055):
        out.append(tube("FRONT AXLE TUBE", "chassis", [(.145, -.50, q), (.145, .50, q)], .030, 12))
    L = [rbox("AXLE SHIELD", "chassis", (.05, .05, .24), (.145, .30, z), .012, 1), tube("DAMPER", "chassis", [(.165, .47, z + .05), (.10, .50, z + .26)], .022, 10)]
    L += [bar("CONTROL ARM", "castiron", [(.145, .53, q), (.06, .555, q), (0, .57, q)], [(-.010, -.024), (.010, -.024), (.010, .024), (-.010, .024)], [0, 1.0, 0]) for q in (z - .075, z + .055)]
    L += [rbox("KNUCKLE", "castiron", (.05, .05, .19), (0, track[0] - .13, z), .015, 1), tube("SWING AXLE", "castiron", [(-wb, .12, z + .045), (-wb, track[1] - .10, z)], [.045, .036], 12),
          bar("SPRING PLATE", "chassis", [(-wb + .43, .52, z + .06), (-wb + .02, .56, z)], [(-.004, -.045), (.004, -.045), (.004, .045), (-.004, .045)], [0, 1.0, 0]),
          tube("HEATER PIPE", "alu", [(-2.62, .24, .43), (-2.30, .20, .40), (-1.60, .16, .36), (-.8, .12, .36)], .030, 10), rbox("SILL RAIL", "chassis", (1.40, .06, .09), (-1.20, .62, .375), .012, 1),
          tube("ENGINE TIN", "black", [(-2.78, .22, .40), (-2.78, .38, .40)], .080, 14)]
    v.pair(L)
    out += [soft_box("GEARBOX", "castiron", (.52, .24, .24), (-2.30, 0, z + .05), r=.07), tube("GEAR ROD", "steel", [(-.2, .02, .365), (-2.05, .02, .365)], .010, 7), tube("TORSION TUBE", "chassis", [(-wb + .45, -.55, z + .06), (-wb + .45, .55, z + .06)], .045, 14),
            rbox("FUEL TANK", "black", (.36, .56, .20), (-2.40, 0, .80), .04, 1), rbox("ENGINE TIN", "black", (.44, .90, .008), (-2.80, 0, .615), 0, 0)]
    for x in (-.70, -1.25, -1.75):
        out.append(rbox("CROSS MEMBER", "chassis", (.07, 1.42, .05), (x, 0, .372), .010, 1))


# --------------------------------------------------------------------------------------------- the camper
def camper_roof(v, s, kind, up):
    """``down`` / ``up``: a lifting roof hinged at the rear, a luggage tray before it; ``high``: a fixed high roof."""
    out, near, top = v.out, s.near, s.B.top
    if kind == "high":
        n = 9 if near else 4
        L = 2.95
        q = np.linspace(-1, 1, 25 if near else 9)
        rows = []
        for h in np.linspace(0, 1, n):
            w, l_ = .69 - .15 * h ** 2.2, L / 2 - .02 - .30 * h ** 1.6
            a = np.linspace(0, 2 * math.pi, 48 if near else 16, endpoint=False)
            e = 4.5
            c, d = np.cos(a), np.sin(a)
            rows.append(np.stack([-1.32 + l_ * np.sign(c) * np.abs(c) ** (2 / e) - .10 * h, w * np.sign(d) * np.abs(d) ** (2 / e), np.full(len(a), top - .175 + .52 * math.sin(h * math.pi / 2))], 1))
        k = len(rows[0])
        for f in (.80, .45):
            rows.append(np.stack([(rows[n - 1][:, 0] - rows[n - 1][:, 0].mean()) * f + rows[n - 1][:, 0].mean(), rows[n - 1][:, 1] * f, rows[n - 1][:, 2] + .012 + .010 * (1 - f)], 1))
        V = np.concatenate(rows)
        i, j = np.arange(k), (np.arange(k) + 1) % k
        T = [np.concatenate([np.stack([r * k + i, r * k + j, (r + 1) * k + j], 1), np.stack([r * k + i, (r + 1) * k + j, (r + 1) * k + i], 1)]) for r in range(len(rows) - 1)]
        m = (len(rows) - 1) * k
        T.append(np.stack([np.full(k - 2, m), m + np.arange(1, k - 1), m + np.arange(2, k)], 1))
        out.append(part("CAMPER ROOF", "cream", V, np.concatenate(T), 50))
        if near:                                                                                 # its small window in front, a strip along its foot
            out.append(bar("CAMPER ROOF SEAL", "rubber", rows[0] + [0, 0, .006], [(-.004, -.012), (.010, -.010), (.010, .004), (-.004, .010)], np.stack([np.cos(np.linspace(0, 2 * math.pi, k, endpoint=False)), np.sin(np.linspace(0, 2 * math.pi, k, endpoint=False)), np.zeros(k)], 1), closed=True))
        del q
        return
    x0, x1, half, z0 = -.60, -2.88, .585, top - .012
    tray = rounded([(x0 + .02, -half + .02), (.16, -half + .10), (.16, half - .10), (x0 + .02, half - .02)], [.03, .16, .16, .03], 6 if near else 2)
    z = lambda x: float(s.line([(x, 0)], "roof")[0][0][2])                                          # noqa: E731
    out.append(plate("LUGGAGE TRAY", "cream", tray, TOP, z(.05) - .03, top + .055, .018))
    if near:
        out.append(plate("LUGGAGE TRAY", "rubber", grown(tray, -.05), TOP, top + .054, top + .0565, 0))
        for y in (.38, .14, -.14, -.38):
            out.append(rbox("LUGGAGE RIB", "cream", (.56, .024, .014), (-.23, y, top + .060), .005, 1))
    lid = rounded([(x1, -half), (x0, -half), (x0, half), (x1, half)], .10, 6 if near else 2)
    a = math.radians(24.5) if kind == "up" else 0.0
    L = [plate("LIFTING ROOF", "cream", lid, TOP, 0, .070, .022), plate("LIFTING ROOF SEAL", "rubber", grown(lid, -.012), TOP, -.012, .002, 0)]
    if near:
        L += [rbox("LIFTING ROOF RIB", "cream", (x0 - x1 - .30, .05, .016), ((x0 + x1) / 2, y, .074), .007, 1) for y in (-.36, -.12, .12, .36)]
        L.append(rbox("ROOF VENT", "cream", (.40, .40, .045), (-1.7, 0, .085), .018, 2))
    c, d, h = math.cos(a), math.sin(a), np.array([x1, 0, 0])
    R = np.array([[c, 0, -d], [0, 1, 0], [d, 0, c]])
    out += [replace(p, V=(p.V - h) @ R.T + h + [0, 0, z0], N=p.N @ R.T) for p in L]
    if kind == "up":                                                                             # the cloth: two triangles and the front, with a net window in it
        P0, tip = np.array([x1 + .10, half - .035, z0]), (np.array([x0 - .03, half - .035, 0]) - h) @ R.T + h + [0, 0, z0]
        A, foot = [], np.array([x0 - .10, half - .035, z0])
        n, m = (17, 9) if near else (3, 2)
        for q in np.linspace(0, 1, n):
            lo, hi = P0 + (foot - P0) * q, P0 + (tip - P0) * q
            for r in np.linspace(0, 1, m):
                p = lo + (hi - lo) * r
                p = p + [0, -.045 * math.sin(math.pi * r) * q + .006 * math.sin(q * 38) * r * (1 - r) * 4, 0]
                A.append(p)
        V = np.array(A)
        T = [t for i in range(n - 1) for r in range(m - 1) for t in ((i * m + r, (i + 1) * m + r, (i + 1) * m + r + 1), (i * m + r, (i + 1) * m + r + 1, i * m + r + 1))]
        side = part("ROOF CLOTH", "canvas", np.concatenate([V, V - [0, .002, 0]]), np.concatenate([np.array(T), np.array(T)[:, ::-1] + len(V)]), 60)
        v.pair([side])
        F = []
        ny, nz = (21, 9) if near else (3, 2)
        for r in np.linspace(0, 1, nz):
            c0 = foot + (tip - foot) * r
            for y in np.linspace(-1, 1, ny):
                F.append([c0[0] - .05 * math.sin(math.pi * r) * (1 - y * y) + .006 * math.sin(y * 20) * r * (1 - r) * 4, y * (half - .035), c0[2]])
        T = [t for r in range(nz - 1) for i in range(ny - 1) for t in ((r * ny + i, r * ny + i + 1, (r + 1) * ny + i + 1), (r * ny + i, (r + 1) * ny + i + 1, (r + 1) * ny + i))]
        V = np.array(F)
        out.append(part("ROOF CLOTH", "canvas", np.concatenate([V, V - [.002, 0, 0]]), np.concatenate([np.array(T), np.array(T)[:, ::-1] + len(V)]), 60))
        if near:                                                                                 # a net in the front, its flap rolled up over it
            w = foot + (tip - foot) * .50
            G = np.array(F).reshape(nz, ny, 3)[2:7, 5:16] + [.016, 0, 0]
            q = np.array([(r * 11 + i, r * 11 + i + 1, (r + 1) * 11 + i + 1, (r + 1) * 11 + i) for r in range(4) for i in range(10)])
            out.append(part("ROOF CLOTH NET", "dark", G.reshape(-1, 3), np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]), 60))
            out.append(tube("ROOF CLOTH ROLL", "canvas", [(w[0] + .004, -.33, w[2] + .235), (w[0] + .004, .33, w[2] + .235)], .020, 10))
            L = [tube("ROOF STRUT", "alu", [foot + [-.12, -.11, 0], tip + [-.12, -.11, -.02]], .008, 8)]
            v.pair(L)
    del up


def awning(v, s, face, kind):
    """A roller along the right side under the drip rail (Ø 100, 2.50 m); ``out``: its cloth on two poles."""
    out, near = v.out, s.near
    x0, x1, z = -.22, -2.72, face.rail + .055
    y = -(face.rail_half + .062)
    out.append(tube("AWNING", "canvas", [(x0, y, z), (x1, y, z)], .046 if kind == "rolled" else .036, 18 if near else 6))
    for x in (x0 - .30, x1 + .30):
        if near:
            out.append(rbox("AWNING BRACKET", "alu", (.03, .11, .016), (x, y + .055, z - .046), .004, 1))
    if kind == "rolled":
        if near:
            out += [tube("AWNING STRAP", "black", [(x + .001, y + .048 * math.cos(q), z + .048 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 17)[:-1]], .006, 5, closed=True) for x in (x0 - .5, (x0 + x1) / 2, x1 + .5)]
        return
    far, low = y - 2.05, 1.95
    n, m = (14, 9) if near else (4, 2)
    for i in range(n):                                                                           # broad stripes
        a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        V, T = [], []
        for r in np.linspace(0, 1, m):
            sag = -.05 * math.sin(math.pi * r)
            V += [(a, y + (far - y) * r, z + .03 + (low - z) * r + sag), (b, y + (far - y) * r, z + .03 + (low - z) * r + sag)]
        V += [(a, far - .004, low - .16), (b, far - .004, low - .16)]
        for r in range(m):
            q = 2 * r
            T += [(q, q + 1, q + 3), (q, q + 3, q + 2)]
        V, T = np.array(V), np.array(T)
        out.append(part("AWNING CLOTH", "van_linen" if i % 2 else "canvas", np.concatenate([V, V - [0, -.001, .002]]), np.concatenate([T[:, ::-1], T + len(V)]), 30))
    for x in (x0 - .03, x1 + .03):
        out.append(tube("AWNING POLE", "alu", [(x, far + .03, 0.0), (x, far + .03, low + .05)], .012, 8 if near else 4))
    out.append(tube("AWNING POLE", "alu", [(x0 - .03, far + .03, low + .02), (x1 + .03, far + .03, low + .02)], .010, 8 if near else 4))
    if near:
        out += [tube("AWNING LINE", "white_lamp", [(x, far + .03, low), (x + q * .35, far - .75, .01)], .003, 4) for x, q in ((x0 - .03, 1), (x1 + .03, -1))]


__all__ = [n for n in dir() if not n.startswith("_")]
_USED = (SIDE, circle, m3, number_plate, resample, sym)


# --------------------------------------------------------------------------------------------- the wheels
class With:
    """The same settings but for some of them."""
    def __init__(self, v, **other):
        self.__dict__.update(other)
        self._v = v

    def __getattr__(self, name):
        return getattr(self._v, name)


def painted_wheel(v, usual):
    """A steel wheel painted in a light colour with a large domed bright cap, as these vans left the works; ``whitewall`` = with a white band on the tyre."""
    r, w, rim, n = v.tyre_r, v.tyre_w, v.rim_r, 56 if v.close else 32
    b = w / 2 * .80
    if not v.near:
        got = usual(With(v, rim="cover"))
        for p in got:
            if p.name == "RIM":
                p.name, p.mat = ("RIM", "cream") if np.ptp(p.V[:, 0]) > .2 else ("HUB CAP", "chrome")
    else:
        got = [p for p in usual(With(v, rim="steel_old")) if p.name not in ("RIM", "HUB CAP", "WHEEL BOLTS", "BRAKE DISC")]
        got.append(revolve("BRAKE DRUM", "castiron", [(0, -.047), (.125, -.047), (.132, -.053), (.132, -.092), (0, -.092)], n))
        got.append(revolve("RIM", "cream", [(rim + .010, b), (rim + .004, b + .003), (rim - .010, b - .008), (rim - .016, b - .024), (rim - .030, b - .036), (rim - .040, b - .030), (.140, b - .024), (.110, b - .030), (.0, b - .030)], n, angle=45))
        got.append(revolve("RIM", "cream", [(rim - .045, b - .040), (rim - .045, -b)], n))
        got.append(revolve("HUB CAP", "chrome", [(0, b + .012), (.033, b + .0115), (.066, b + .008), (.097, b + .001), (.121, b - .009), (.136, b - .018), (.141, b - .026)], n, angle=60))
    if v.rim == "whitewall":
        h = r - rim - .012
        got.append(revolve("TYRE WALL", "cream", [(rim + .012 + .62 * h, w / 2 * .985 + .0012), (rim + .012 + .45 * h, w / 2 + .0012), (rim + .012 + .22 * h, w / 2 * .965 + .0012)], n if v.near else 20, angle=60))
    return got
