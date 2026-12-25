"""What stands on a cab's roof beside its lamps (task 0883f; no Blender): deflector, air horns, aerials, air conditioner, flags. z = 0 the roof
at the mount's middle; ``v.bend`` = how far it falls to the sides."""
from __future__ import annotations

import math

import numpy as np

from ..kit import part, plate, rbox, rounded, tube
from ..truck_frame import Field, Number, Option, Thing
from . import _kit as K
from ._kit import BUILD, LONG, OLD, TOWN, Bench, S, back


def shell(name, mat, fn, nu, nv, thick, angle=40):
    """A curved panel with a thickness: ``fn(u, v)`` -> points, u and v from 0 to 1; its back lies ``thick`` behind it."""
    u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing="ij")
    P = np.stack(np.broadcast_arrays(*fn(u, v)), -1).astype(float)
    n = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1))
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9)
    V = np.concatenate([P.reshape(-1, 3), (P - n * thick).reshape(-1, 3)])
    i = np.arange(nu * nv).reshape(nu, nv)
    a, b, c, d = (q.ravel() for q in (i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]))
    T = [np.stack([a, b, c], 1), np.stack([a, c, d], 1)]
    T += [t[:, ::-1] + nu * nv for t in T[:2]]
    for e in (i[:, 0], i[-1, :], i[::-1, -1], i[0, ::-1]):               # the edge all round
        p, q = e[:-1], e[1:]
        T += [np.stack([p, p + nu * nv, q], 1), np.stack([q, p + nu * nv, q + nu * nv], 1)]
    return part(name, mat, V, np.concatenate(T), angle)


def spoiler(v):
    """An air deflector: a shell with drawn-in sides on two rails, struts and a screw behind it to set its height."""
    b, h, d, w = Bench(v), v.height or .55, v.deep, min(v.half, 1.05)
    c, n = v.close, v.near
    b.boxes = [((1.6 * d, 2 * w, h * .8), (-.2 * d, 0, h * .4))]
    drop = lambda y: np.interp(np.abs(y), *np.asarray(v.bend, float).T) if v.bend else 0 * y              # noqa: E731
    z0 = .035

    def fn(u, q):                                                      # q: from the front lip up to the rear edge
        y = (u * 2 - 1)
        s = np.clip((np.abs(y) - .74) / .26, 0, 1)                     # the sides fold back
        x = d * .96 - 2 * d * .98 * q ** 1.15 * (1 - .10 * s) - .13 * d * s * (1 - q)
        z = z0 + h * (1 - (1 - q) ** 1.9) * (1 - .30 * s ** 2.2) + drop(y * w) * (1 - q) ** 2
        return x, y * w * (1 - .06 * q), z
    b.add(shell("ROOF DEFLECTOR", "body", fn, v.pick(33, 13, 5), v.pick(15, 7, 3), .012))
    if not n:
        return b.done()
    e = lambda u: [np.array(fn(np.array([u]), np.array([q]))).ravel() for q in np.linspace(0, 1, 11)]      # noqa: E731
    if v.sides == "panels":                                            # closed at the sides: a panel each, with a joint
        for s in (0.0, 1.0):
            P = np.array(e(s))
            y = P[:, 1].mean()
            o = [(p[0], p[2] - .010) for p in P] + [(P[-1][0], z0 + drop(np.array(w)) + .0), (P[0][0], z0 + drop(np.array(w)))]
            b.add(plate("ROOF DEFLECTOR SIDE", "body", o[::-1] if s else o, K.SIDE, *sorted((y * .985, y * .985 - .012 * np.sign(y))), .002 if c else 0))
    for y in (-.52 * w, .52 * w):
        z = float(drop(np.array(abs(y))))
        top = float(fn(np.array([.5 + y / w / 2]), np.array([.86]))[2][0])
        b.add(rbox("DEFLECTOR RAIL", "alu", (1.9 * d, .050, .028), (0, y, z + .006), .004, v.pick(2, 0, 0)))
        b.add(tube("DEFLECTOR STRUT", "steel", [(-d * .80, y, z + .02), (-d * .72, y, top - .02)], .014, v.pick(12, 5, 3)), tube("DEFLECTOR STRUT", "steel", [(d * .30, y, z + .02), (-d * .60, y, top - .06)], .011, v.pick(12, 5, 3)))
        if c:
            b.add(S.turned("DEFLECTOR SCREW", "stainless", [(.020, 0), (.020, .09), (.011, .10), (.011, .12), (0, .12)], (-d * .78, y, z + .10), (-d * .74, y, z + .9), 12))
            b.add(*[rbox("DEFLECTOR PAD", "rubber", (.09, .075, .016), (x, y, z - .012), .004, 1) for x in (-d * .82, 0, d * .8)], S.bolts("DEFLECTOR BOLT", "steel", [(x, y + .017, z + .021) for x in (-d * .82, 0, d * .8)], (0, 0, 1), .013, .008))
    return b.done()


def horns(v):
    """Air horns: long trumpets on a common foot, or two short ones, an air pipe to each."""
    b, n, c = Bench(v), int(v.number or 2), v.close
    long_ = {1: (.62,), 2: (.62, .52), 3: (.66, .56, .47), 4: (.70, .61, .53, .46)}[n]
    mat = {"chrome": "chrome", "black": "gloss"}[v.finish]
    ys = (.585, .470, -.585, -.470)[:n]                                   # beside the hatch: two on the left, the others on the right
    z0 = back(v.bend, .60)
    k0 = len(b.out)
    for L, y in zip(long_, ys):
        t = np.linspace(0, 1, v.pick(16, 7, 4))
        r = .013 + .010 * t + .050 * t ** 7
        x0 = -.30
        prof = [(0, x0)] + [(float(q), x0 + float(a) * L) for q, a in zip(r, t)]
        if v.near:
            prof += [(float(r[-1]) + .003, x0 + L + .002), (float(r[-1]) - .004, x0 + L + .001)] + [(float(q) - .004, x0 + float(a) * L) for q, a in list(zip(r, t))[::-1][1:6]]
        b.add(K.spin("AIR HORN", mat, prof, v.pick(28, 12, 6), "x", 40).moved(t=(0, y, .085)))
        if v.near:                                                     # the sound box behind it, its two feet
            b.add(S.turned("HORN BOX", mat, [(0, -.045), (.040, -.045), (.047, -.036), (.047, -.006), (.040, .004), (.018, .010), (0, .010)], (x0, y, .085), (x0 + 1, y, .085), v.pick(22, 8, 6)))
            b.add(rbox("HORN FOOT", mat, (.028, .016, .075), (x0 + .06, y, .042), .003, v.pick(1, 0, 0)), rbox("HORN FOOT", mat, (.020, .012, .065), (x0 + L * .66, y, .034), .003, v.pick(1, 0, 0)))
        if c:
            b.add(S.hose("HORN PIPE", "black", [(x0 - .040, y, .085), (x0 - .075, y, .075), (x0 - .085, y, .030), (x0 - .060, y * .9, .004)], .0045, 6, 4), S.bolts("HORN BOLT", "steel", [(x0 - .046, y + .026 * math.cos(a), .085 + .026 * math.sin(a)) for a in np.radians((45, 135, 225, 315))], (-1, 0, 0), .007, .004))
    if v.near:
        for q in (ys[:2], ys[2:]):
            if q:
                w, m = abs(q[0] - q[-1]) + .07, (q[0] + q[-1]) / 2
                b.add(rbox("HORN PLATE", "black", (.10, w, .012), (-.24, m, .002), .004, v.pick(2, 0, 0)), rbox("HORN PLATE", "black", (.08, w, .012), (.10, m, .002), .004, v.pick(2, 0, 0)))
    b.out[k0:] = [p.moved(t=(0, 0, z0)) for p in b.out[k0:]]
    return b.done()


def aerials(v):
    """Aerials: one long whip for the radio, one on each side, or a flat fin with a small dome beside it."""
    b, c = Bench(v), v.close

    def whip(y, L, lean=.10):
        z = back(v.bend, y)
        if v.near:
            b.add(S.turned("AERIAL FOOT", "black", [(0, -.02), (.026, -.02), (.026, .006), (.017, .018), (.012, .040), (0, .042)], (0, y, z), (0, y, z + 1), v.pick(16, 6, 4)))
            b.add(S.coil("AERIAL SPRING", "stainless", (0, y, z + .040), (-.002, y, z + .095), .0095, .0022, 9, 5, 10) if c else tube("AERIAL SPRING", "stainless", [(0, y, z + .04), (0, y, z + .095)], .010, 5))
        P = [(-lean * (t ** 2) * L, y, z + .09 + t * L) for t in np.linspace(0, 1, v.pick(9, 5, 3))]
        b.add(tube("AERIAL", "black", P, np.linspace(.0038, .0018, len(P)), v.pick(7, 4, 3)))
        if c:
            b.add(S.turned("AERIAL TIP", "chrome", [(0, -.004), (.004, -.002), (.004, .003), (0, .005)], P[-1], (P[-1][0], y, P[-1][2] + 1), 8))
    w = min(v.half - .10, .92)
    if v.shape in ("one", "two"):
        whip(w, 1.15)
        if v.shape == "two":
            whip(-w, 1.15)
    if v.shape == "fin":
        z = back(v.bend, .30)
        o = rounded([(-.085, 0), (.075, 0), (.020, .038), (-.060, .066), (-.082, .060)], .010, v.pick(4, 1, 1))
        b.add(plate("AERIAL FIN", "gloss", o, K.SIDE, .30 - .016, .30 + .016, .010 if c else 0).moved(t=(0, 0, z - .002)))
        if v.near:
            b.add(rbox("AERIAL FOOT", "rubber", (.18, .060, .008), (-.004, .30, z), .003, v.pick(1, 0, 0)))
        b.add(K.spin("GPS DOME", "plate_white", [(.046, -.004), (.046, .020), (.036, .034), (0, .040)], v.pick(24, 10, 6), "z", 45, open_to=(0, 0, 1.0)).moved(t=(0, -.30, back(v.bend, .30))))
    return b.done()


def air_con(v):
    """An air conditioner for standing still: a low housing on the roof, grilles at its sides, two fans under round guards."""
    b, c = Bench(v), v.close
    L, W, H = min(.74, 2 * v.deep), .86, .185
    z = back(v.bend, W * .45) - .01
    if not v.near:
        b.block("AIR CONDITIONER", "plate_white", (L, W, H), (0, 0, z + H / 2 + .02), 0, 0, far=True)
        return b.done()

    def slope(V):
        V = V.copy()
        t = np.clip(V[:, 2] / H + .5, 0, 1)
        V[:, 0] = V[:, 0] * (1 - .20 * t) - .025 * t
        V[:, 1] *= 1 - .07 * t
        return V
    b.boxes.append(((L, W, H), (0, 0, z + H / 2 + .02)))
    b.add(rbox("AIR CONDITIONER SEAL", "rubber", (L * .96, W * .97, .030), (0, 0, z + .010), .006, v.pick(1, 0, 0)), rbox("AIR CONDITIONER", "plate_white", (L, W, H), (0, 0, z + H / 2 + .024), .035, v.pick(4, 1, 0), taper=slope))
    top = z + H + .024
    for y in (-.20, .20):
        x = -.045
        n = v.pick(28, 12, 6)
        b.add(S.turned("FAN WELL", "dark", [(0, .0005), (.118, .0005), (.118, .0015), (0, .0015)], (x, y, top), (x, y, top + 1), n))
        b.add(K.spin("FAN RING", "black", [(.116, 0), (.130, 0), (.128, .012), (.118, .012)], n, "z", 40, closed=True).moved(t=(x, y, top)))
        if c:
            for r in (.030, .055, .080, .102):
                a = np.linspace(0, 2 * math.pi, 28, endpoint=False)
                b.add(tube("FAN GUARD", "black", np.stack([x + r * np.cos(a), y + r * np.sin(a), np.full(28, top + .012)], 1), .0022, 4, closed=True))
            b.add(*[tube("FAN GUARD", "black", [(x, y, top + .014), (x + .122 * math.cos(q), y + .122 * math.sin(q), top + .010)], .0026, 4) for q in np.radians(np.arange(6) * 60)])
            for q in np.radians(np.arange(5) * 72):                    # its blades
                b.add(plate("FAN BLADE", "black", [(.022, -.012), (.100, -.030), (.108, .016), (.022, .012)], K.TOP, .0, .002).moved(K.rz(math.degrees(q)) @ np.array([[1, 0, 0], [0, .94, -.34], [0, .34, .94]]), (x, y, top + .005)))
    for s in (1, -1):                                                  # louvres in the sides
        for k in range(7 if c else 3):
            m = 7 if c else 3
            b.add(rbox("AIR CONDITIONER LOUVRE", "black", (L * .50, .010, .009), (-.02, s * (W / 2 * (1 - .07 * (.25 + .5 * k / m)) + .001), z + .055 + .100 * k / m), .002, 0))
    if c:
        b.add(S.bolts("AIR CONDITIONER BOLT", "steel", [(x, y, top - .001) for x in (-.29, .22) for y in (-.36, .36)], (0, 0, 1), .010, .003))
    return b.done()


FLAGS = {"red": ("lens_red",), "orange": ("orange_plate",), "white": ("plate_white",), "rwb": ("lens_red", "plate_white", "mark_blue"), "green": ("mark_green", "plate_white")}


def flag(b, x, y, z, stripes, W=.42, H=.30, seed=0.0, pole=.78):
    """A flag in the wind of driving: it streams back from its staff in waves."""
    v = b.v
    b.add(tube("FLAG STAFF", "stainless", [(x, y, z), (x - .02, y, z + pole)], .007, v.pick(10, 5, 3)))
    if v.close:
        b.add(S.turned("FLAG STAFF TIP", "chrome", [(0, -.006), (.011, -.004), (.013, .006), (.008, .016), (0, .019)], (x - .02, y, z + pole), (x - .02, y, z + 9), 12))
    k = len(stripes)
    for i, m in enumerate(stripes):
        lo, hi = 1 - (i + 1) / k, 1 - i / k

        def fn(u, q, lo=lo, hi=hi):
            h = lo + (hi - lo) * q
            return (x - .010 - W * u * (1 - .05 * np.sin(5 * u + seed)), y + .045 * u ** .8 * np.sin(8.5 * u + seed + .8 * h) + .018 * np.sin(15 * u + 2 * h), z + pole - .03 - H + H * h - .07 * u ** 1.6 * (1.2 - .4 * h))
        b.add(shell("FLAG", m, fn, v.pick(19, 9, 3), v.pick(5, 3, 2), .0016, 60))


def flags(v):
    """A flag on each side of the roof."""
    b = Bench(v)
    y = min(.82, v.half - .12)
    z = back(v.bend, y)
    st = FLAGS[v.colour]
    for s in (1, -1):
        if v.near:
            b.add(S.turned("FLAG FOOT", "black", [(0, -.02), (.030, -.02), (.030, .008), (.014, .020), (.014, .060), (0, .062)], (0, s * y, z), (0, s * y, z + 1), v.pick(16, 6, 4)))
        flag(b, 0.0, s * y, z + .02, st, seed=.6 * s + .7)
    return b.done()


MODULES = (
    Thing("spoiler", "Roof deflector", spoiler, version=2, weight=2, where="roof", mount="roof_rear", asks=("half", "deep", "bend"), grow="height", likes=.55, types=(*LONG, *TOWN), uses=("curtain", "cold", "parcels", "shops", "furniture"),
          fields=(Number("height", "Height", .20, 1.10, .05), Field("sides", "Sides", (Option("panels", "Closed", 3), Option("open", "Open", 2)))), high=lambda v: (v.height or .55) + .04, area=lambda v: ((-v.half, v.half, -v.deep, v.deep),)),
    Thing("horns", "Air horns", horns, version=2, weight=1, where="roof", mount="roof_rear", asks=("bend",), fields=(Number("number", "How many", 1, 4, 1, ""), Field("finish", "Finish", (Option("chrome", "Chrome", 5), Option("black", "Black", 1)))), high=lambda v: .16,
          area=lambda v: ((.395, .645, -.25, .25), (-.645, -.395, -.25, .25))[:1 if (v.number or 2) < 3 else 2], types=(*LONG, *OLD), uses=("curtain", "cold", "animals", "steel", "container")),
    Thing("aerials", "Aerials", aerials, weight=2, where="roof", mount="roof_rear", asks=("half", "bend"), fields=(Field("shape", "Shape", (Option("one", "One long aerial", 4), Option("two", "Two long aerials", 2), Option("fin", "Flat fin and dome", 4))),), high=lambda v: .12, layer=1,
          area=lambda v: ((-.35, -.24, -.10, .10), (.24, .36, -.10, .10)) if v.shape == "fin" else ((min(v.half - .10, .92) - .04, min(v.half - .10, .92) + .04, -.04, .04),) + (((-min(v.half - .10, .92) - .04, -min(v.half - .10, .92) + .04, -.04, .04),) if v.shape == "two" else ()), types=(), uses=()),
    Thing("air_con", "Air conditioner on the roof", air_con, weight=1.5, where="roof", mount="roof_rear", asks=("deep", "bend"), high=lambda v: .22, mass=.03, area=lambda v: ((-.45, .45, -min(.37, v.deep), min(.37, v.deep)),), types=("site", "town", *LONG), uses=(*BUILD, "container", "heavy")),
    Thing("flags_roof", "Flags on the roof", flags, weight=.3, where="roof", mount="roof_rear", asks=("half", "bend"), fields=(Field("colour", "Colour", (Option("rwb", "Red, white, blue", 3), Option("orange", "Orange", 2), Option("red", "Red", 1), Option("green", "Green and white", 1), Option("white", "White", 1))),),
          high=lambda v: .86, area=lambda v: ((-min(.90, v.half), -min(.76, v.half - .18), -.05, .05), (min(.76, v.half - .18), min(.90, v.half), -.05, .05)), show="Flags on the roof are for a parade or a wedding: at speed they tear off", types=(*LONG, *OLD), uses=()),
)
