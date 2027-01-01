"""Oil and current on their way up a boom (task 0891d, round 2), for boom lifts, spiders and trailer lifts: hoses with their pressed ends, the bundles in a sleeve over every joint, the fittings
they start and end at, steel pipes on what does not slide, and the cable tracks over every slide.

The way of every line, from the ground up: a block on the turntable – bundle – pipes along the lower arms, a bundle over each knee – the union at the boom's root, on its left – pipes along the
first section, over its top to the right – the cable track(s) – the tube on the last section, hollow – its end plate – bundle – level head – jib – the basket's head – loom – basket.
``layout(s)`` is that way along a boom of ``lift_turntable.LOOKS``: all its places, from which everything is drawn and tried."""
from __future__ import annotations

import math

import numpy as np

from ..kit import bar
from ..machine_arm import Line, Put, hose
from ..machine_frame import Shape
from ._lift import BOTH, K, bent, bolt, drawn, few, rbox, rounded, slab, tube

PIPE = .008                              # radius of the steel pipes on a boom
ACROSS = .024                            # between two lines side by side


# --------------------------------------------------------------------------------------------- hoses and fittings
def fitting(at, way, r, long=1.0) -> list:
    """A hose's pressed end with its nut at ``at``; ``way`` = from there into the hose."""
    a, t = np.asarray(at, float), np.asarray(way, float) / np.linalg.norm(way)
    if K.light():
        return []
    if not K.close():
        return [tube("HOSE END", "zinc", [a, a + t * 4.4 * r], r * 1.4, 6)]
    return [tube("HOSE END", "zinc", [a, a + t * 1.5 * r], r * 1.62, 6), tube("HOSE END", "zinc", [a + t * 1.5 * r, a + t * 2.2 * r], r * 1.05, 10), tube("HOSE END", "zinc", [a + t * 2.2 * r, a + t * (2.2 + 3.0 * long) * r], r * 1.32, 12)]


def run(pts, r=PIPE, mat="hose", bend=.05, ends=(True, True), name="HOSE") -> list:
    """A line that does not move, through its corners, with a fitting at each end."""
    if K.light():
        return []
    P = [np.asarray(p, float) for p in pts]
    W = bent([tuple(p) for p in P], bend, 5 if K.close() else 3) if len(P) > 2 and bend else P
    out = [tube(name, mat, W, r, 10 if K.close() else 5)]
    for e, p, q in ((ends[0], P[0], P[1]), (ends[1], P[-1], P[-2])):
        out += fitting(p, q - p, r) if e else []
    return out


def union(m, at, way, r=PIPE, n=2, along=(0, 1, 0), pitch=ACROSS, name="UNION"):
    """``n`` fittings side by side ``along``, their middle at ``at``: where lines are joined; ``way`` = the way they run through."""
    if m.light:
        return
    u, a = np.asarray(way, float) / np.linalg.norm(way), np.asarray(along, float) / np.linalg.norm(along)
    for k in range(n):
        c = np.asarray(at, float) + a * pitch * (k - (n - 1) / 2)
        m.add(tube(name, "zinc", [c - u * .012, c + u * .012], r * 1.7, 6))


def flat(P, wide, thick, k):
    """A flattened sleeve along ``P``, wide across the plane the hose moves in (y)."""
    a = np.linspace(0, 2 * math.pi, k, endpoint=False)
    o = np.stack([thick / 2 * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .7, wide / 2 * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .7], 1)
    P = np.asarray(P, float)
    way = np.gradient(P, axis=0)
    out = np.stack([way[:, 2], 0 * way[:, 0], -way[:, 0]], 1)
    n = np.linalg.norm(out, axis=1, keepdims=True)
    out = np.where(n > 1e-9, out / np.maximum(n, 1e-9), [0, 0, 1.0])
    for i in range(1, len(out)):                                              # it does not flip over
        if out[i] @ out[i - 1] < 0:
            out[i] = -out[i]
    return bar("HOSE SLEEVE", "hose", P, o, out)


def _part(P, a, b, n):
    """The stretch of a line from ``a`` to ``b`` metres along it, as ``n`` points."""
    P = np.asarray(P, float)
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    s = np.linspace(a, d[-1] - b, n)
    return np.stack([np.interp(s, d, P[:, k]) for k in range(3)], 1)


@drawn("line")
def bundle(m, v):
    """``count`` hoses side by side in one woven sleeve, their pressed ends bare at both ends of it."""
    P, n, r = np.asarray(v.points, float), v.count, v.r
    if m.light:
        if r > .0085:                                                        # (thinner ones are not seen from far)
            m.add(tube("HOSE", "hose", P[np.linspace(0, len(P) - 1, 4).round().astype(int)], r * 1.4, 4))
        return
    long = float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum())
    free = min(.075, long * .16)
    side = np.array([0, 1.0, 0]) * 2.25 * r
    for k in range(n):
        o = side * (k - (n - 1) / 2)
        for A in (P, P[::-1]):
            Q = _part(A, 0, 0, 40)[:max(3, int(40 * (free + .03) / long) + 2)] + o
            m.add(fitting(Q[0], Q[1] - Q[0], r), tube("HOSE", "hose", Q[::2] if m.close else Q[[0, -1]], r, 9 if m.close else 5))
    m.add(flat(_part(P, free, free, 26 if m.close else 13), 2.25 * r * n + .010, 2 * r + .008, 12 if m.close else 6))


def tied(id_, name, on, a, da, b, db, r=.010, slack=1.10, n=2) -> Line:
    """A bundle of ``n`` hoses from the fittings at ``a`` to those at ``b``, each (node, point); as ``machine_arm.hose``: it keeps its length."""
    q = hose(id_, name, on, a, da, b, db, r, slack, kind="lift_bundle")
    q.v = {"r": r, "count": n}
    return q


def saddle(m, x, y, z, wide=.05, foot=(0, 0, -.02), thick=.030):
    """A clamp over a bundle or a pair of pipes that runs along x; ``foot`` = from its middle to the steel it is bolted to."""
    if m.light:
        return
    m.add(rbox("HOSE SADDLE", "plastic", (.030, wide, thick), (x, y, z), .004, 1))
    if len(foot) == 2:                                                       # (how far in to the steel, how far below its middle): down first and in under what moves between
        y1, z1 = foot
        e = 1 if y1 > 0 else -1
        m.add(rbox("HOSE SADDLE FOOT", "zinc", (.026, .006, thick / 2 - z1 + .004), (x, y + e * (wide / 2 + .002), z + (thick / 2 + z1 - .004) / 2), .001, 0),
              rbox("HOSE SADDLE FOOT", "zinc", (.026, abs(y1) - wide / 2 + .001, .008), (x, y + e * (abs(y1) + wide / 2 - .001) / 2, z + z1), .001, 0))
        return
    f = np.asarray(foot, float)
    L = float(np.linalg.norm(f))
    if L > .002:
        d = np.abs(f / L)
        m.add(rbox("HOSE SADDLE FOOT", "zinc", tuple(np.where(d > .5, L + .004, [.026, min(wide * .8, .04), thick * .8])), (x + f[0] / 2, y + f[1] / 2, z + f[2] / 2), .001, 0))


# --------------------------------------------------------------------------------------------- the way along a boom
def small(s) -> bool:
    return s.h < .2


def layout(s) -> dict:
    """Everything that stands or slides along a boom, with it level and all the way in; x from its pin, z from its middle line, y from its middle:
    ``root`` = the fittings on its left; ``pipe`` = the pipes' (y, z); ``over`` = where they cross; ``tracks`` = [dict(on, to = the sections its ends sit on, a = its moving end, fixed, r, z = its lower
    run's middle, y, long, tray = (x from, x to), tube = (x from, x to)), …]; ``last`` = the end plate's place, in front of the last tube."""
    from . import lift_turntable as T
    E, n = T.ends(s), s.n
    way = s.out / (n - 1)
    r0 = .030 if small(s) else .036 if s.h < .29 and n > 3 else round(.046 * min(1.0, (s.h / .25) ** .5) if s.h < .34 else .046 * max(1.0, s.q), 3)
    first = E[0][1] - (.10 if s.h > .2 else .07)                                  # where its collar begins
    y = round(-(s.w / 2 + .062), 4)
    out, k, room, least = [], 0, first - .085, .255 if small(s) else .30
    while k < n - 1:
        j = n - 1 - k
        while j > 1 and least + j * way / 2 > room:                          # as many slides with one track as have room for its half way
            j -= 1
        fixed = round(max(least + j * way / 2, min(room, room if not out else out[-1]["tube"][1] - .5)), 4)
        out.append(dict(on=k, to=k + j, a=round(fixed - j * way / 2, 4), fixed=fixed, way=j * way, r=r0, y=y, long=round(j * way / 2 + .14, 4), tube=(round(fixed - j * way / 2, 4), E[k + j][1])))
        k += j
        room = E[k][1] - .30
        least = max(least, out[-1]["a"] + .20)
    top = [4 * r0 + .046 if len(out) > 1 else 2 * r0 + .02][0]
    z = -s.h * .20 if len(out) == 1 else max(-s.h / 2 + .03, -top * .45)
    for t in out:
        t["z"] = round(z, 4)
        t["bed"] = round(z - .016, 4)                                        # the top of what it lies on
        t["tube_z"] = round(z + 2 * r0 + .004, 4)
        z = t["tube_z"] + .016 + .006 + .016
    out[0]["tray"] = (round(out[0]["a"] - .10, 4), round(out[0]["fixed"] + .03, 4))
    for t in out[1:]:
        t["tray"] = (round(t["a"] - .10, 4), round(t["fixed"] + .03, 4))
    back = (.07 if s.q < .95 else 0.0) + (0.0 if s.jib else .09)                                         # the hoses from it to the level head need room to bend: a small one's last tube ends before the section does
    out[-1]["tube"] = (out[-1]["tube"][0], round(E[-1][1] - back, 4))
    tb = side_of(s)
    return dict(root=(.30, tb, 0.0), pipe=(s.w / 2 + PIPE + .006, -s.h * .22), over=out[0]["fixed"] + .060, tracks=out, last=(round(E[-1][1] - back, 4), min(y, -round(.105 * s.q + .046, 4)), out[-1]["tube_z"]), first=first)


def side_of(s) -> float:
    """How far left of the boom's middle the lines come up to its root: clear of the plates that hold its pin."""
    a = s.arms
    if hasattr(s, "legs"):
        from .fold_lift import tb_of
        return round(tb_of(s) + .058, 4)
    if not a:
        return round(s.w / 2 + .034 + .014 + .062, 4)
    return a["y"] if a["kind"] == "one" else line_y(a)


def line_y(a) -> float:
    """The lines along a double riser's link bars: on their inner side, clear of the knuckle's plate."""
    return round(a["p0"] - .008 - .037, 4)


def tracks(s, at) -> tuple:
    """The cable tracks over all slides of the boom whose pin is at ``at``. -> (puts, lines)."""
    x, y, z = at
    puts, lines = [], []
    node = lambda k: "boom" if k == 0 else f"boom_{k + 1}"                                                                # noqa: E731
    L = layout(s)
    from . import lift_turntable as T
    for i, t in enumerate(L["tracks"]):
        yy, zz = y + t["y"], z + s.u
        a0, a1 = t["tray"]
        puts.append(Put("lift_track_tray", {"long": round(a1 - a0, 4), "wide": .066, "side": -1, "count": 0 if i == 0 else 2, "drop": 0.0, "ahead": round(t["fixed"] - a0, 4)}, node(t["on"]), (round(x + a0, 5), yy, round(zz + t["bed"], 5)), "arm"))
        b0, b1 = t["tube"]
        puts.append(Put("lift_track_tray", {"long": round(b1 - b0, 4), "wide": round(-t["y"] - T.of_section(s, t["to"])[1] / 2, 4), "side": -1, "count": 1, "ahead": round(1.0 + t["y"] - L["last"][1], 4) if i == len(L["tracks"]) - 1 else 0.0, "drop": round(max(0.0, t["tube_z"] + .035 - T.of_section(s, t["to"])[0] / 2), 4)}, node(t["to"]),
                        (round(x + b0, 5), yy, round(zz + t["tube_z"], 5)), "arm"))

        def path(at_, p, t=t, yy=yy, zz=zz):
            q = float(at_(node(t["to"]), (x + t["a"], yy, zz), node(t["on"]))[0]) - x
            r, lo = t["r"], zz + t["z"]
            xl = (q + t["fixed"] - t["long"]) / 2
            u = np.linspace(math.pi / 2, 3 * math.pi / 2, 9)
            return [(x + q, yy, lo + 2 * r), *[(x + xl + r * math.cos(k), yy, lo + r + r * math.sin(k)) for k in u], (x + t["fixed"], yy, lo)]
        lines.append(Line("cable_track" + (f"_{i + 1}" if i else ""), "Cable track" + (f" {i + 1}" if i else ""), node(t["on"]), path, "lift_track", {"wide": .046, "thick": .026}, True))
    return puts, lines


@drawn("line")
def links(m, v):
    """The track itself: a flat band of plastic links along its way."""
    w, t = v.wide / 2, v.thick / 2
    P = np.asarray(v.points, float)
    o = [(-t, -w), (t, -w), (t, w), (-t, w)]
    way = np.gradient(P, axis=0)
    out = np.stack([way[:, 2], 0 * way[:, 0], -way[:, 0]], 1)
    out = out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)
    m.add(bar("CABLE TRACK", "plastic", P, o, out))
    if m.close:
        long = float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum())
        Q = _part(P, 0, 0, max(4, int(long / max(.055, long / 130))))
        way = np.gradient(Q, axis=0)
        for c, d in zip(Q[1:-1], way[1:-1]):
            d = d / np.linalg.norm(d)
            m.add(rbox("TRACK LINK", "blackpaint", (.007, 2 * w + .006, 2 * t + .006), (0, 0, 0), 0, 0).moved(np.stack([d, [0, 1.0, 0], np.cross(d, [0, 1.0, 0])], 1), c))


@drawn("arm", limits=(4000, 700, 70))
def tray(m, v):
    """What a cable track lies on and hangs on. ``count`` 0: the folded channel on the first section, its polished bed's top at z = 0, x from 0, the track's fixed end clamped ``ahead`` along it;
    2: the same end on the tube of the track below, with only a bed under it; 1: the square tube the next section takes along, its foot at the far end ``wide`` further in; the lines run inside it; ``ahead`` = 1 + how far out of its middle the fittings at its end stand."""
    L, w, e = v.long, v.wide / 2, v.side
    if v.count == 1:
        m.add(rbox("TRACK TUBE", "galv", (L, .050, .032), (L / 2, 0, 0), .004, 1))
        m.add(rbox("TRACK TUBE FOOT", "chassis", (.09, v.wide + .030, .046), (L - .06, -e * (v.wide / 2 - .010), 0), .005, 1))
        if v.drop > .02:                                                     # it lies higher than the section's side: a plate goes down to it
            m.add(rbox("TRACK TUBE FOOT", "chassis", (.09, .012, .046 + v.drop), (L - .06, -e * (v.wide - .005), -v.drop / 2), .004, 1))
        clamp(m, .018, .017, e)
        if v.ahead:                                                          # the last one: its end plate with the fittings for the level head's hoses
            y = e * (v.ahead - 1)
            m.add(rbox("UNION PLATE", "zinc", (.006, .078, .048), (L + .003, y, 0), .002, 1))
            union(m, (L + .012, y, 0), (1, 0, 0), .010)
        return
    m.add(rbox("TRACK BED", "steel", (L, 2 * w - .012, .003), (L / 2, 0, -.0015), 0, 0))                   # the strip it runs on: it touches it
    if v.count == 0:
        o = [(-w, .034), (-w, -.007), (w, -.007), (w, .034), (w - .004, .034), (w - .004, -.003), (-w + .004, -.003), (-w + .004, .034)]
        from ._lift import FRONT
        m.add(slab("TRACK TRAY", "chassis", o, FRONT, 0, L, 0))
        if m.near:
            for x in np.linspace(.08, L - .12, max(2, round(L / .70) + 1)):         # steel saddles from the section's side
                m.add(rbox("TRACK TRAY FOOT", "chassis", (.045, w + .033, .006), (x, -e * (w + .029) / 2, -.010), .001, 0), rbox("TRACK TRAY FOOT", "chassis", (.045, .006, .044), (x, -e * (w + .026), .010), .001, 0))
                m.add(*few(bolt((x, -e * (w + .023), .018), (0, e, 0), .008)))
    else:
        m.add(rbox("TRACK BED FOOT", "plastic", (L, .046, .004), (L / 2, 0, -.005), 0, 0))
    clamp(m, v.ahead - .016, .017, e)
    if v.count and m.near:                                                   # out of the tube it lies on, up into the clamp
        for k in BOTH:
            m.add(tube("TRACK LEAD", "hose", bent([(v.ahead - .012, k * .011, .017), (v.ahead + .045, k * .011, .017), (v.ahead + .045, k * .011, -.012)], .02, 4), PIPE, 9 if m.close else 5))
        m.add(*few(rbox("TRACK LEAD GROMMET", "rubber", (.034, .046, .006), (v.ahead + .045, 0, -.004), .002, 1)))


def clamp(m, x, z, e):
    """The steel plate over a track's end, screwed down on both sides of it."""
    if m.light:
        return
    m.add(rbox("TRACK CLAMP", "zinc", (.032, .062, .005), (x, 0, z + .0175), .001, 0), *(rbox("TRACK CLAMP", "zinc", (.032, .005, .035), (x, q * .0285, z), .001, 0) for q in BOTH))
    m.add(*few([p for q in BOTH for p in bolt((x, q * .014, z + .020), (0, 0, 1), .008)]))


def on_first(m, s, x0, w, h):
    """What the first section carries of it, drawn with x = ``x0`` at the boom's pin: the fittings at its root on their bracket, two pipes along its left side in clamps, over its top and down to
    the track's fixed end."""
    if m.light:
        return
    G = layout(s)
    (rx, ry, rz), (py, pz), t = G["root"], G["pipe"], G["tracks"][0]
    m.add(rbox("UNION BRACKET", "zinc", (.007, ry - w / 2 + .052, .064), (x0 + rx + .010, (ry + w / 2) / 2 + .024, rz), .002, 1))
    m.add(*few([p for k in BOTH for p in bolt((x0 + rx + .014, w / 2 + .012, rz + k * .02), (1, 0, 0), .008)]) if ry - w / 2 > .09 else ())
    union(m, (x0 + rx + .006, ry, rz), (1, 0, 0), .010)
    xo, top, zz = G["over"], h / 2 + PIPE + .003, t["z"]
    for k, e in enumerate(BOTH):
        r = PIPE
        u, zp = ACROSS * e / 2, pz - .021 * k
        P = [(x0 + rx + .014, ry + u, rz), (x0 + rx + .055 + .012 * k, ry + u, rz), (x0 + rx + .15 + .012 * k, py, zp), (x0 + xo + .021 * k, py, zp), (x0 + xo + .021 * k, py, top), (x0 + xo + .021 * k, -w / 2 - r - .005, top),
             (x0 + xo + .021 * k, -w / 2 - r - .005, zz), (x0 + xo + .021 * k, t["y"] + e * .011, zz), (x0 + t["fixed"] - .010, t["y"] + e * .011, zz)]
        m.add(tube("BOOM PIPE", "zinc", bent(P, .020 if small(s) else .026, 4 if m.close else 2), r, 9 if m.close else 5))
        m.add(fitting(P[0], np.subtract(P[1], P[0]), r) if m.close else None)
    n = max(3, round((xo - rx) / .7))
    for x in np.linspace(rx + .28, xo - .12, n):
        m.add(rbox("PIPE CLIP", "plastic", (.030, .026, .062), (x0 + x, w / 2 + .012, pz - .0105), .004, 1))
    m.add(rbox("PIPE CLIP", "plastic", (.056, .030, .024), (x0 + xo + .010, 0, h / 2 + .011), .004, 1))


def port(m, at, way, skin, r=PIPE, pitch=ACROSS, along=(0, 1, 0)):
    """Two fittings through a small bracket that stands on a plate whose face is at y = ``skin``: what comes from below ends here, what goes on begins here. ``way`` = the way the lines run through."""
    if m.light:
        return
    (x, y, z), e = at, 1 if at[1] > skin else -1
    u = np.abs(np.asarray(way, float))
    far = y + e * (pitch / 2 + r * 1.7 + .006)
    size = (.008 if u[0] > u[2] else .046, abs(far - skin) + .002, .046 if u[0] > u[2] else .008)
    m.add(rbox("UNION BRACKET", "zinc", size, (x, (far + skin) / 2, z), .002, 1), rbox("UNION BRACKET", "zinc", (.050, .006, .050), (x, skin + e * .003, z), .002, 0))
    union(m, at, way, r, 2, along, pitch)


def pair(m, pts, r=PIPE, mat="zinc", bend=.05, name="PIPE", pitch=ACROSS):
    """Two lines side by side (across y) through the same corners, with their fittings at both ends."""
    for e in BOTH:
        m.add(run([(p[0], p[1] + e * pitch / 2, p[2]) for p in pts], r, mat, bend, name=name))


def flank(m, x0, x1, w, y0, y1, z, every=.55):
    """Two pipes along a bar's or arm's side (its half width ``w``, the side the sign of ``y0``), from the fittings at ``x0``, ``y0`` out to those at ``x1``, ``y1`` (None = they go on), in clamps."""
    if m.light:
        return
    e = 1 if y0 > 0 else -1
    yp = e * (w + .014)
    ends = [(x0, y0, 1)] + ([(x1, y1, -1)] if y1 is not None else [])
    for k, s in enumerate(BOTH):
        zz = z + s * .0105
        P = [(x0, y0 + s * ACROSS / 2, z), (x0 + .05, y0 + s * ACROSS / 2, z), (x0 + .15, yp, zz)] if abs(y0 - yp) > .02 else [(x0, y0 + s * ACROSS / 2, z), (x0 + .09, yp, zz)]
        if y1 is not None:
            P += [(x1 - .15, yp, zz), (x1 - .05, y1 + s * ACROSS / 2, z), (x1, y1 + s * ACROSS / 2, z)]
        else:
            P += [(x1, yp, zz)]
        m.add(run(P, PIPE, "zinc", .04, (True, y1 is not None), "PIPE"))
    for x, y, g in ends:
        port(m, (x - g * .010, y, z), (1, 0, 0), e * w)
    n = max(2, round((x1 - x0 - .4) / every) + 1)
    m.add(*(rbox("PIPE CLIP", "plastic", (.030, .028, .052), (x, e * (w + .013), z), .003, 1) for x in np.linspace(x0 + .22, x1 - (.22 if y1 is not None else .10), n)))


def under_bar(m, x0, x1, skin, y, z, every=.55):
    """Two pipes beside a link bar whose face is at y = ``skin``, on stand-off saddles; the bundles over the joints begin at their ends."""
    if m.light:
        return
    pair(m, [(x0, y, z), (x1, y, z)], pitch=.018)
    for x, e in ((x0, -1), (x1, 1)):
        union(m, (x + e * .011, y, z), (1, 0, 0), PIPE, pitch=.018)
    for x in np.linspace(x0 + .16, x1 - .16, max(2, round((x1 - x0) / every) + 1)):
        saddle(m, x, y, z, .046, (0, skin - y, 0), .026)


def guides(m, s, k, x1, w):
    """On the mouth of section ``k``, ending at ``x1``: the eyes the tubes of the sections beyond it slide through. Drawn about the section's middle line."""
    if m.light:
        return
    for t in layout(s)["tracks"]:
        if t["on"] < k < t["to"] or k == t["on"] and k + 1 < t["to"] and k == 0:
            y, z = t["y"], t["tube_z"]
            o = [(y - .034, z - .024), (y + .034, z - .024), (y + .034, z + .024), (y - .034, z + .024)]
            i = [(y - .0265, z - .0175), (y + .0265, z - .0175), (y + .0265, z + .0175), (y - .0265, z + .0175)]
            from ._lift import FRONT
            m.add(slab("TRACK GUIDE", "plastic", rounded(o, .006, 3), FRONT, x1 - .046, x1 - .016, .001, holes=[i]))
            m.add(rbox("TRACK GUIDE FOOT", "chassis", (.026, abs(y) - .034 - w / 2 + .012, .034), (x1 - .031, (y + .034 - w / 2) / 2 + .003, z), .002, 0))


MODULES = (
    Shape("lift_bundle", "Hoses in a sleeve", bundle, asks=("points", "r", "count")),
    Shape("lift_track", "Cable track", links, asks=("points", "wide", "thick")),
    Shape("lift_track_tray", "Cable track's tray", tray, asks=("long", "wide", "side", "count", "ahead", "drop"), budget=(4000, 700, 70)))
