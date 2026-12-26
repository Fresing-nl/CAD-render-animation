"""Pieces more than one van uses, beside ``van_kit.py`` (task 0887c): lamps as flat guides of light, the rear lamps' chambers, one-piece mirrors, wipers,
tailgate things, load floor and seats. A file of its own because several vans are drawn at the same time. All numbers come from the van's own file."""
from __future__ import annotations

import math

import numpy as np

from .parts import facing, round_lamp
from .van_kit import (FRONT, SIDE, Cut, Part, bar, cross, cutter, dress, grown_cut, halves, join, lamp_box, lamp_over, m3, number_plate, prism, rbox, rect, resample, revolve, solid, tagged, through, tube)
from .van_people._seat import seats

GLIDE = [(-.010, -.010), (.004, -.009), (.007, 0), (.004, .009), (-.010, .010)]                              # a soft strip along a window's foot


def section(s, x):
    """The outside at x as an outline (y, z)."""
    M = s.S.whole.rotate((0.0, -90.0, 0.0)).slice(x).to_polygons()                                 # (x, y, z) -> (-z, y, x)
    o = max((np.asarray(q)[:, ::-1] * [1, -1] for q in M), key=lambda q: np.ptp(q[:, 0]) * np.ptp(q[:, 1]))
    o = resample(o, 72 if s.near else 20)
    return o if np.sum(o[:, 0] * np.roll(o[:, 1], -1) - o[:, 1] * np.roll(o[:, 0], -1)) > 0 else o[::-1]


def side_glass(s, outline, **kw):
    """A window behind the front door, left and right as pieces of their own."""
    n = len(s.out)
    s.pane("SIDE GLASS", "side", outline, **{**dict(band=.030, back=.006, gap=.006, dots=((.006, .0030), (.014, .0020))), **kw})
    new = s.out[n:]
    s.out[n:] = [q for p in new for q in (halves(p) if p.name == "SIDE GLASS" and p.V[:, 1].min() < 0 < p.V[:, 1].max() else [p])]


def load_floor(out, back, x_box, rear, z, high, half, between):
    """The floor things stand on and its two wheel boxes: ``x_box`` = (front, rear end of them), ``between`` = metres from the middle to a box."""
    c, d = x_box
    for x0, x1, w in ((back, c, half), (c, d, between), (d, rear, half - .10)):
        out.append(rbox("LOAD FLOOR", "wood", (x0 - x1, 2 * w, .02), ((x0 + x1) / 2, 0, z - .011), 0, 0))
    y, m = between + .012, (c + d) / 2
    for k in (1, -1):
        out += [rbox("WHEEL BOX", "grey", (c - d, .01, high), (m, k * y, z + high / 2 - .02), 0, 0), rbox("WHEEL BOX", "grey", (c - d, half - y, .01), (m, k * (half + y) / 2, z + high - .02), 0, 0)]
        out += [rbox("WHEEL BOX", "grey", (.01, half - y, high), (x, k * (half + y) / 2, z + high / 2 - .02), 0, 0) for x in (c, d)]


def lower_seats(out, z, share):
    """The seats lower: a van whose roof is not as high as a large one's."""
    for p in out:
        if p.name.startswith("SEAT"):
            p.V = np.where([False, False, True], z + (p.V - z) * share, p.V)
            n = p.N * [1, 1, 1 / share]
            p.N = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)


def clear_arch(out, x, y, z):
    """Floor and dashboard out of the front wheels' room: ahead of ``x``, outside ``y``, below ``z``."""
    for p in out:
        if p.name == "FLOOR":
            p.V = np.where([True, False, False], np.minimum(p.V, x), p.V)
        elif p.name == "DASHBOARD":
            a = p.V[p.T]
            p.T = p.T[~((a[:, :, 0].max(1) > x) & (np.abs(a[:, :, 1]).max(1) > y) & (a[:, :, 2].min(1) < z))]


def second_row(out, wall, back, z, top, half=.80):
    """A second row's seats between the front ones' backs (``wall``) and ``back``."""
    out += seats([back + .33], (-.5, 0, .5), z, top - .20 - z)
    out.append(rbox("FLOOR", "interior", (wall - back + .06, 2 * half, .02), ((wall + back) / 2, 0, z - .012), 0, 0))


# --------------------------------------------------------------------------------------------- lamps
def ribbon(s, L, lamps, nm, kind, pts, high, back, mat, fn="", tag="DAY LIGHT", look="front", frame="chrome", way=(1.0, 0, 0)):
    """A flat guide of light let into a lamp's trim ``back`` metres behind the sheet, in a thin frame, its ends closed. ``pts`` as for ``Sheet.line``."""
    near = s.near
    P, N = s.line(pts if near else pts[::max(1, len(pts) - 1)], look)
    b = high / 2 if near else max(high / 2, .010)
    if near and frame:
        L.append(bar("HEAD LAMP MASK", frame, P - N * back, [(-.010, -b - .003), (.0015, -b - .003), (.0015, b + .003), (-.010, b + .003)], N))
    g = tagged(bar(tag, mat, P - N * back, [(-.006, -b), (.004, -b), (.0055, -.5 * b), (.0055, .5 * b), (.004, b), (-.006, b)], N), nm, "source" if near else "face")
    L.append(g), lamps.append(lamp_over(nm, kind, [g], way, **({"function": fn} if fn else {})))
    return g


def lens_box(s, L, lamps, nm, kind, y, z, w, h, back, r=.008, mask="bezel", ring="chrome"):
    """A square projector: a deep box, a thick curved lens in it, a bright frame round it. Centre (y, z), ``w`` wide, ``h`` high, ``back`` behind the sheet."""
    P, _n = s.line([(y, z)], "front")
    c = P[0] - [back, 0, 0]
    near = s.near
    if near:
        o, i = rect(y - w / 2 - .010, z - h / 2 - .010, y + w / 2 + .010, z + h / 2 + .010, r + .008, 4), rect(y - w / 2, z - h / 2, y + w / 2, z + h / 2, r, 4)
        L.append(solid("HEAD LAMP MASK", mask, prism(cross(o) - cross(i), FRONT, c[0] - .030, c[0] + .012), 40))
        t = rect(y - w / 2 - .0035, z - h / 2 - .0035, y + w / 2 + .0035, z + h / 2 + .0035, r + .003, 4)
        L.append(solid("HEAD LAMP MASK", ring, prism(cross(t) - cross(i), FRONT, c[0] - .012, c[0] + .0145), 40))
    n = 9 if s.van.close else 5 if near else 2
    u = np.linspace(-1, 1, n)
    a, b = np.meshgrid(u, u, indexing="ij")
    x = c[0] - .004 + .010 * (1 - .5 * (a * a + b * b))                                      # a pillow
    V = np.stack([x, y + a * (w / 2 - .0005), z + b * (h / 2 - .0005)], 2).reshape(-1, 3)
    i = np.arange(n * n).reshape(n, n)
    q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], 2).reshape(-1, 4)
    T = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
    N = np.stack([np.ones(n * n), a.ravel() * .010 / (w / 2), b.ravel() * .010 / (h / 2)], 1)
    p = tagged(Part("HEAD LAMP", "white_lamp" if not near else "lens_white", V, T, N / np.linalg.norm(N, axis=1, keepdims=True)), nm, "source" if near else "face")
    L.append(p), lamps.append(lamp_over(nm, kind, [p], (1, 0, 0)))
    if near:
        L.append(tagged(rbox("HEAD LAMP REFLECTOR", "reflector", (.004, w * .92, h * .90), c - [.020, 0, 0], .002, 1), nm, "reflector"))
    return c


def spot(s, y, z, back):
    """A place ``back`` behind the front's sheet."""
    return s.line([(y, z)], "front")[0][0] - [back, 0, 0]


def mirror_lamp(s, L, lamps, nm, kind, y, z, r, back):
    """A round lamp with a bulb: a deep mirror, the bulb in it behind a small cap, a bright rim."""
    c, near, close = spot(s, y, z, back), s.near, s.van.close
    if not near:
        p = [tagged(facing(revolve("HEAD LAMP REFLECTOR", "reflector", [(0, 0), (r, 0)], 8, "x", 60), 1).moved(t=c), nm, "face")]
    else:
        n, t = 40 if close else 20, np.linspace(.12, 1, 14 if close else 6)
        p = [tagged(revolve("HEAD LAMP REFLECTOR", "reflector", [(r * q, -.8 * r * (1 - q * q)) for q in t] + [(r + .004, .002)], n, "x", 60), nm, "reflector"),
             tagged(revolve("HEAD LAMP SOURCE", "white_lamp", [(0, -.020), (.009, -.022), (.010, -.78 * r)], 12, "x", 50), nm, "source"),
             revolve("HEAD LAMP MASK", "chrome", [(0, -.007), (.010, -.009), (.014, -.017), (.015, -.032)], 16, "x", 50),
             revolve("HEAD LAMP MASK", "chrome", [(r + .001, -.010), (r + .002, .004), (r + .006, .005), (r + .008, -.010)], n, "x", 50)]
        p = [q.moved(t=c) for q in p]
    L.extend(p), lamps.append(round_lamp(nm, kind, c, r))


def ring_lamp(s, L, lamps, nm, kind, y, z, r, back):
    """A round projector: a glass ball in a dark tube with a bright rim."""
    c, near, close = spot(s, y, z, back), s.near, s.van.close
    if not near:
        p = [tagged(facing(revolve("HEAD LAMP REFLECTOR", "reflector", [(0, 0), (r, 0)], 8, "x", 60), 1).moved(t=c), nm, "face")]
    else:
        n, t = 36 if close else 18, np.linspace(0, 1, 9 if close else 4)
        p = [tagged(revolve("HEAD LAMP LENS", "lens_glass", [(r * q, .55 * r * np.sqrt(1.0001 - q * q)) for q in t], n, "x", 60), nm, "lens"),
             tagged(revolve("HEAD LAMP SOURCE", "white_lamp", [(0, 0), (.62 * r, -.001)], 16, "x", 50), nm, "source").moved(t=[-.006, 0, 0]),
             revolve("HEAD LAMP MASK", "chrome", [(r - .001, -.010), (r + .0005, .006), (r + .003, .007), (r + .004, -.010)], n, "x", 50),
             revolve("HEAD LAMP MASK", "gloss", [(r + .003, -.010), (r + .005, .003), (r + .013, .002), (r + .014, -.020)], n, "x", 50)]
        p = [q.moved(t=c) for q in p]
    L.extend(p), lamps.append(round_lamp(nm, kind, c, r))


def round_fog(s, L, lamps, y, z, r, tag="BUMPER FOG LAMP"):
    """A round fog lamp in a plate of the bumper's plastic."""
    c = spot(s, y, z, .040)
    if not s.near:
        p = [tagged(facing(revolve(tag, "lens_white", [(0, 0), (r, 0)], 8, "x", 60), 1).moved(t=c), "fog.L", "face")]
    else:
        n = 36 if s.van.close else 18
        p = [tagged(revolve(tag, "lens_white", [(0, .008), (.6 * r, .005), (r, 0)], n, "x", 50), "fog.L", "face"),
             revolve(tag + " RING", "bumper_black", [(r - .001, -.004), (r + .001, .010), (r + .008, .012), (r + .030, -.004), (r + .032, -.030)], n, "x", 50)]
        p = [q.moved(t=c) for q in p]
    L.extend(p), lamps.append(round_lamp("fog.L", "front_fog", c, r))


def chambers(s, v, c, rows, bowl=.060, deep=.0, way=(1, -.55, 0), frame="gloss", look=("back", .84), guide=None, split="z"):
    """The rear lamps: chambers behind one cover round each corner. ``c`` = the lamp's outline as a ``Cut``; ``rows`` = ((from, to, name, kind, material), …)
    by height, or by |y| with ``split`` = "y"; ``look`` = (seen from, y) where each one's bright bowl sits; ``guide`` = the name of the one with a guide of light."""
    lens, lamps = [], []
    a = grown_cut(c, -.011)
    for z0, z1, nm, kind, mat in rows:
        band = (cutter(rect(-30, z0 + .0015, 30, z1 - .0015, 0, 1), SIDE, -1.7, 1.7) if split == "z" else cutter(rect(z0 + .0015, -5, z1 - .0015, 5, 0, 1), FRONT, -30, 30))(0)
        p = s.S.cut("TAIL LAMP " + nm.upper(), Cut(lambda off=0.0, b=band: a.one(min(off, 0)) ^ b, True), mat, gap=0, r=.0015, depth=.006, lift=.004)
        p.name = "TAIL LAMP LENS"
        lens.append((p, nm, kind, (z0 + z1) / 2, z1 - z0))
    if v.near:
        s.cut("TAIL LAMP FRAME", c, frame, gap=.005, r=.002, depth=.014)
    s.sunk("TAIL LAMP BOWL", grown_cut(c, -.008), bowl, "bezel", "bezel", way, .90, cut=False)
    for p, nm, kind, m, h in lens:
        v.out.remove(p)
        glow = []
        if v.near:
            P, N = s.line([(look[1], m) if split == "z" else (m, look[1])], look[0])
            n = N[0]
            size = (.048, h * .62, .012) if split == "z" else (h * .80, .050, .012)
            glow.append(tagged(dress(s.S, "TAIL LAMP REFLECTOR", "reflector", P[0] - n * .036, n, size, .010), nm + ".L", "reflector"))
            if guide and nm == guide[0]:
                q = s.line(through(guide[1], .012), look[0])
                glow.append(tagged(tube("TAIL LAMP GUIDE", "white_lamp", q[0] - q[1] * .012, .0055, 8), nm + ".L", "source"))
        for q, k, fn in zip(halves(p), "LR", ("left", "right")):
            mine = [tagged(q, f"{nm}.{k}", "lens" if v.near else "face")]
            mine += glow if k == "L" else [tagged(g.mirrored(), f"{nm}.R") for g in glow]
            v.out += mine
            lamps.append(lamp_over(f"{nm}.{k}", kind, mine[:1], (-1, 0, 0), **({"function": fn} if kind == "indicator" else {})))
    v.lamps += lamps


# --------------------------------------------------------------------------------------------- mirrors
def mirror(s, v, x, y, z, foot, r=(.05, .035, .065, .03), lean=.30, skin="black", indicator=None, foot_size=(.13, .10, .034), under=None, sail=.30):
    """A mirror in one housing: ``x`` = (rear edge, nose), ``y``, ``z`` = its box, ``foot`` = (x, z) on the door where its arm stands. ``indicator`` = height of the
    lamp in its front, ``under`` = colour of the lower part (the upper one is ``skin``). -> pieces, lamps of the left one."""
    near, L, lamps = v.near, [], []
    shell, rim = v.mirror_shell("MIRROR", skin, x, y, z, lean, r)
    L.append(shell)
    if under:
        L.append(v.mirror_shell("MIRROR", under, (x[0] - .002, x[1] + .003), (y[0] - .003, y[1] + .003), (z[0] - .003, z[0] + (z[1] - z[0]) * sail), lean, (r[0], r[1], .008, .008))[0])
    if indicator:
        from mathutils.bvhtree import BVHTree
        tree = BVHTree.FromPolygons(shell.V.tolist(), shell.T.tolist())
        hits = [h for h in (tree.ray_cast((1.4, q, indicator), (-1, 0, 0)) for q in np.linspace(y[0] + (y[1] - y[0]) * .42, y[1] - .010, 9 if near else 3)) if h[0] is not None]
        N = [tuple(h[1]) if h[1].x > 0 else tuple(-h[1]) for h in hits]
        band = bar("MIRROR INDICATOR", "lens_white", [tuple(np.asarray(h[0]) + (.0 if near else .010) * np.asarray(n)) for h, n in zip(hits, N)], [(-.010, -.007), (.001, -.007), (.0025, -.004), (.0025, .004), (.001, .007), (-.010, .007)], N)
        band = tagged(band, "turn_mirror.L", "face")
        L.append(band), lamps.append(lamp_over("turn_mirror.L", "indicator", [band], (1, 0, 0), function="left"))
    L += v.glass_in(rim, .011, .006)
    P, N = s.line([foot], "side")
    P, N = P[0], N[0]
    m = np.array([x[0] + (x[1] - x[0]) * .42 - lean * .02, y[0] + .030, max(z[0] + .022, foot[1] - .02)])
    L.append(bar("MIRROR ARM", skin if not under else under, through([P - N * .01, P + N * .030, (P + N * .05 + m) / 2, m], .02), [(-.045, -.012), (-.034, -.020), (.030, -.020), (.045, -.008), (.045, .010), (.030, .020), (-.034, .020), (-.045, .012)], np.array([0, 0, 1.0])))
    L.append(dress(s.S, "MIRROR FOOT", "black", P + N * .008, N, foot_size, .014))
    return L, lamps


# --------------------------------------------------------------------------------------------- wipers, rear
def wipers(s, v, blades, foot_at, mat="black"):
    """Wipers at rest: ``blades`` = ((points (y, z) on the glass, foot (y, z)), …); ``foot_at(y)`` = x of a foot."""
    L = []
    for line, (fy, fz) in blades:
        b, bn = s.line(through(line, .06), "front")
        b = b - bn * .010
        L.append(bar("WIPER BLADE", mat, b + bn * .013, [(.008, -.006), (.008, .006), (.000, .008), (-.012, .0015), (-.012, -.0015), (.000, -.008)], bn))
        k = len(b) // 2
        f = np.array([foot_at(fy), fy, fz])
        L.append(revolve("WIPER FOOT", mat, [(0, .028), (.012, .027), (.017, .018), (.018, 0)], 18, "z").moved(t=f))
        c, e = b[k] + bn[k] * .022, b[k // 2 if abs(b[0][1] - fy) < abs(b[-1][1] - fy) else (k + len(b)) // 2]
        e = e + bn[k] * .026
        L.append(bar("WIPER ARM", mat, through([f + [0, 0, .018], f + (e - f) * .35 + [0, 0, .012], e, c], .03), [(-.004, -.008), (.003, -.007), (.0045, 0), (.003, .007), (-.004, .008)], [.7, 0, .7]))
    v.out += L


def rear_wiper(s, v, foot, tip, look="back"):
    """The one on a tailgate's glass."""
    P, N = s.line(through([foot, tip], .06), look)
    v.out += [bar("REAR WIPER BLADE", "black", P + N * .010, [(-.012, -.004), (.004, -.007), (.008, 0), (.004, .007), (-.012, .004)], N),
              bar("REAR WIPER ARM", "black", P[: max(3, int(len(P) * .62))] + N[: max(3, int(len(P) * .62))] * .024, [(-.005, -.010), (.004, -.007), (.004, .007), (-.005, .010)], N[: max(3, int(len(P) * .62))]),
              revolve("REAR WIPER FOOT", "black", [(0, .030), (.018, .028), (.024, .016), (.025, 0)], 18, "x").moved([[-1, 0, 0], [0, 1, 0], [0, 0, -1]], P[0] + N[0] * .002)]


def rear_plate(s, v, y, z, back=.0, look="back", holder=(.535, .124), lamps=(.12, -.12), lamp_z=.090, way=(.36, 0, -.93)):
    """A number plate upright on its holder ``back`` behind the sheet, two small lamps over it."""
    P, _n = s.line([(y, z)], look)
    p = P[0] + [back, 0, 0]
    v.out.append(rbox("PLATE HOLDER", "black", (.010, *holder), p + [.0, 0, 0], .003, 1))
    v.out.extend(number_plate(p + [-.0065, 0, 0], np.array([-1.0, 0, 0])))
    for tag, dy in zip("LR", lamps):
        a, lamp = lamp_box("PLATE LAMP", f"plate.{tag}", "plate", (.014, .06, .006), (p[0] - .030, y + dy, z + lamp_z), way, .002, "white_lamp")
        v.out.append(a), v.lamps.append(lamp)


def hinges(s, L, edge, zs, near, wide=0.0, tail=0.0, mat="body", drop=()):
    """The outside hinges of rear doors on the left edge: a leaf on the door, one on the post, the pin between. ``edge(z)`` = y of the joint; ``wide`` = the long arm
    round the corner of doors that open to the side (metres along the side, from x = ``tail``)."""
    for z in zs:
        e = edge(z)
        P, N = s.line([(e - .050, z)], "back")
        Q, M = s.line([(e + .028, z)], "back")
        m = np.array([(P[0][0] + Q[0][0]) / 2, e + .003, z])
        nn = np.array([-1.0, .18, 0]) / math.hypot(1, .18)
        L += [dress(s.S, "REAR DOOR HINGE", mat, P[0] + N[0] * .003, N[0], (.082, .066, .012), .004), *([] if z in drop else [dress(s.S, "HINGE PLATE", mat, Q[0] + M[0] * .004, M[0], (.036, .066, .012), .004)]),
              tube("HINGE PIN", "black", [m + nn * .016 - [0, 0, .040], m + nn * .016 + [0, 0, .040]], .0085, 12)]
        if near:
            L += [revolve("HINGE BOLT", "alu", [(0, .006), (.007, .0055), (.0085, 0)], 10, "x").moved([[-1, 0, 0], [0, 1, 0], [0, 0, -1]], P[0] + np.array([-.008, -.018, h])) for h in (-.017, .017)]
        if wide:
            a, b = s.line([(e + .010, z), (e + .030, z)], "back"), s.line([(tail + .16, z), (tail + .16 + wide, z)], "side")
            L.append(bar("HINGE ARM", mat, np.concatenate([a[0] + a[1] * .016, b[0] + b[1] * .014]), [(-.004, -.026), (.004, -.026), (.004, .026), (-.004, .026)], np.concatenate([a[1], b[1]])))


def treads(s, z, half, off, n=30):
    """Ribs on a bumper's step."""
    P, _n = s.line([(y, z) for y in np.linspace(-half, half, n)], "back")
    s.out.append(join([rbox("STEP TREAD", "black", (.050, .012, .005), p + [off, 0, 0], .002, 0) for p in P]))


def sensors(s, L, pts, look="front", lift=.0, mat="gloss"):
    """Parking sensors: small round caps."""
    P, N = s.line(pts, look)
    for p, w in zip(P, N):
        u = np.cross([0, 0, 1.0], w)
        u = u / np.linalg.norm(u)
        L.append(revolve("PARK SENSOR", mat, [(0, .004), (.0105, .003), (.0125, -.006)], 18, "x").moved(np.stack([w, u, np.cross(w, u)], 1), p + w * lift))
