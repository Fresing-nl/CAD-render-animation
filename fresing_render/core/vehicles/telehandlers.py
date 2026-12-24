"""Telehandlers: the choices every design has, and the boom (task 0836f1; designs ``designs/telehandler_*.py``).

The front axle at x = 0. The boom is drawn lying level along x with its hinge at the origin and then turned about the hinge: parts
``boom`` (the outer section), ``boom_2`` … (the ones that slide out), ``forks`` (the head turns about the pin at the boom's nose).
"""
from __future__ import annotations

from .machines import *  # noqa: F401,F403
from .forklifts import driver
from .machines import near
from .spec import Field, Kind, Option

KINDS = (Kind(
    "telehandler", "Telehandler", "machine",
    (Field("boom", "Boom", (Option("low", "Low, as it drives", 4), Option("up", "Up and out", 1))),
     Field("load", "Load", (Option("none", "Empty", 3), Option("pallet", "A pallet with cartons", 1))),
     Field("extra", "Extras", (Option("beacon", "Beacon", 3), Option("none", "None", 1)))),
    weight=.4),)


def boom(m, hinge, angle, length, high, wide, sections, out_, nose, y=0.0, mat="body", inner="body", drop=.55, fork_z=.06, forks=None, load=False, taper=.86, head="chassis"):
    """The boom from ``hinge`` (x, z) at ``angle`` degrees above level. ``length`` = the outer section's, ``high`` x ``wide`` its size,
    ``sections`` in all, each slides out ``out_`` metres; ``nose`` = how far the last one sticks out when in; ``drop`` = how far the bent
    nose reaches down to the forks' pin. The forks always stand level. Returns the pin's place."""
    a = math.radians(angle)
    R = np.array([[math.cos(a), 0, -math.sin(a)], [0, 1, 0], [math.sin(a), 0, math.cos(a)]])
    at = np.array([hinge[0], y, hinge[1]], float)
    P, h, w, x0 = [], high, wide, -.12

    def tube_(nm, x0, x1, h, w, node, mt):
        o = rounded([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], min(h, w) * .16, 3)
        c = cross(o)
        if near():
            c = c - cross(o).offset(-.012, m3.JoinType.Round, 2.0, 12)
        return solid(nm, mt, prism(c, FRONT, x0, x1), 40, node)
    end = length
    for k in range(sections):
        node = "boom" if k == 0 else f"boom_{k + 1}"
        if k:
            h, w = h * taper, w * taper
            x0 = end - .5
            end = end + (nose if k == sections - 1 else .07) + out_
            x0 = x0 if near() else x0 + .3
        P.append(tube_("BOOM", x0 if k else -.12, end, h, w, node, mat if k == 0 else inner))
        if k < sections - 1:                                                      # the collar at a section's mouth, its wear pads
            c = rounded([(-w / 2 - .016, -h / 2 - .016), (w / 2 + .016, -h / 2 - .016), (w / 2 + .016, h / 2 + .016), (-w / 2 - .016, h / 2 + .016)], min(h, w) * .17, 3)
            hole = cross(c).offset(-.028, m3.JoinType.Round, 2.0, 12).to_polygons()[0]
            P.append(solid("BOOM COLLAR", mat if k == 0 else inner, prism(cross(c) - cross(hole), FRONT, end - .09, end), 40, node))
            if near():
                P += [rbox("WEAR PAD", "black", (.02, .07, .02), (end + .004, sy * w * .28, sz * (h / 2 - .02)), .003, 1, node) for sy in (1, -1) for sz in (1, -1)]
    if near():
        P += [tube("BOOM PIN", "castiron", [(0, -wide / 2 - .05, 0), (0, wide / 2 + .05, 0)], high * .16, 18, "boom")]
        for s in (.34, .44):                                                      # pipes along the boom
            P.append(rail("BOOM PIPE", "steel", [(.25, wide * .5 + .015, high * (s - .5)), (length - .25, wide * .5 + .015, high * (s - .5))], .010, node="boom"))
        P += [rbox("PIPE CLIP", "black", (.04, .03, high * .2), (x, wide * .5 + .012, -high * .11), .004, 1, "boom") for x in np.linspace(.4, length - .4, 5)]
    last = "boom" if sections == 1 else f"boom_{sections}"
    # the bent nose: a plate box curving down to the pin of the fork head
    n1 = rounded([(end - .10, h / 2), (end + .10, h / 2), (end + .34, h * .1), (end + .42, -drop + .07), (end + .34, -drop - .09), (end + .20, -drop - .05), (end + .10, -h * .5), (end - .10, -h / 2)],
                 [.01, .10, .16, .08, .06, .06, .14, .01], 5)
    P.append(plate("BOOM NOSE", inner, n1, SIDE, -w / 2 * .92, w / 2 * .92, .010 if near() else 0, last))
    pin = np.array([end + .31, 0, -drop])
    P = [p.moved(R, at) for p in P]
    pin = R @ pin + at
    m.parts += P
    tip = R @ np.array([end + .16, 0, -h * .1]) + at
    # the head stands level whatever the boom does
    F = dict(width=1.10, z=.46, high=1.0, length=1.2, wide=.125, thick=.045, gap=.62)
    F.update(forks or {})
    px, pz = pin[0], pin[2]
    x_f = px + .30
    z_f = pz - .30
    H = [plate("FORK HEAD", head, rounded([(px - .09, pz - .10), (px + .10, pz - .16), (x_f - .09, z_f + .06), (x_f - .09, z_f + .52), (px + .02, pz + .22), (px - .09, pz + .10)], .035, 3), SIDE, s - .02, s + .02, .004 if near() else 0, "forks")
         for s in (y - w * .62, y + w * .62)]
    H.append(tube("HEAD PIN", "castiron", [(px, y - w * .75, pz), (px, y + w * .75, pz)], .040, 14, "forks"))
    m.parts += H + cylinder("HEAD CYLINDER", tip + [0, 0, 0], (px + .02, y, pz + .16), .042, .6, "forks")
    m.parts += carriage(F["width"], F["z"], F["high"], F["length"], F["wide"], F["thick"], F["gap"], (x_f, y, z_f), mat=head, bars=F.get("bars", 6), tines=2)
    if load:
        m.parts += pallet_load((x_f, y, z_f + F["thick"]))
    return x_f, z_f, R, at


def fork_x(hinge, angle, length, sections, out_, nose, drop):
    """Where the forks' front face ends up: what ``size`` needs."""
    a = math.radians(angle)
    end = length + sum((nose if k == sections - 1 else .07) + out_ for k in range(1, sections))
    return hinge[0] + (end + .31) * math.cos(a) + drop * math.sin(a) + .30


def sheet(name, path, y0, y1, mat="glass", node="body"):
    """One sheet of glass bent along ``path`` (x, z), from y0 to y1; it faces the way the path's left side looks."""
    P = np.array([(q[0], q[1]) for q in path], float)
    k = len(P)
    V = np.array([(x, y, z) for y in (y0, y1) for x, z in P])
    T = np.array([t for i in range(k - 1) for t in ((i, i + 1, k + i), (i + 1, k + i + 1, k + i))])
    d = P[1] - P[0]
    n = np.cross(V[T[0, 1]] - V[T[0, 0]], V[T[0, 2]] - V[T[0, 0]])
    if n @ [-d[1], 0, d[0]] < 0:
        T = T[:, ::-1]
    return part(name, mat, V, T, 60, node)


def cab(m, outline, radii, y0, y1, windows, front, wall=.045, mat="black", bars=(), node="body", r=.022, back=None):
    """A machine's cab as one hollow shell, its posts are what the windows leave. ``outline`` + ``radii`` = its side (x, z), first the
    points along the floor, going round over the front to the roof; ``windows`` = side windows (outline, radius); ``front`` = the glass that
    goes round the front and into the roof: (from, to) as shares of the outline's own corners, given as a (x, z) path ``front`` on the shell's
    outside, bottom to top; ``bars`` = roof bars' x; ``back`` = the rear window's (x, z) path, bottom to top."""
    o = rounded(outline, radii, 7 if near() else 3)
    ym, out = (y0 + y1) / 2, m.parts
    S = soft([(o, SIDE, y0, y1)], r)
    ins = cross(o).offset(-wall, m3.JoinType.Round, 2.0, 24)
    S = S - prism(ins, SIDE, y0 + wall, y1 - wall)
    for w, rr in windows:
        c = prism(cross(rounded(w, rr, 4)), SIDE, y0 - .1, y1 + .1)
        S = S - c
    F = np.array(front, float)
    dn = np.gradient(F, axis=0)
    N = np.stack([dn[:, 1], -dn[:, 0]], 1) / np.linalg.norm(dn, axis=1)[:, None]    # to the outside: the path's right side
    band = np.concatenate([F + N * .2, (F - N * wall * 2.2)[::-1]])
    S = S - prism(cross(band), SIDE, y0 + wall * 1.35, y1 - wall * 1.35)
    if back is not None:
        K = np.array(back, float)
        d = (K[1] - K[0]) / np.linalg.norm(K[1] - K[0])
        k = np.array([-d[1], d[0]])
        hole = rounded([(y0 + wall * 1.6, 0), (y1 - wall * 1.6, 0), (y1 - wall * 1.6, 1), (y0 + wall * 1.6, 1)] * np.array([1, np.linalg.norm(K[1] - K[0])]), .05, 4)
        S = S - prism(cross(hole), np.stack([[0, 1.0, 0], [d[0], 0, d[1]], [k[0], 0, k[1]]], 1), -wall * 2, .2).translate([K[0][0], 0, K[0][1]])
        out.append(sheet("REAR SCREEN", K - k * wall * .4, y0 + wall * 1.3, y1 - wall * 1.3, node=node))
    if near():                                                                       # a door's joint round the big side window
        w, _ = windows[0]
        S = groove(S, cross(w).offset(.040, m3.JoinType.Round, 2.0, 16).to_polygons()[0], SIDE, y1 - .012, y1 + .1, .007)
    out.append(solid("CAB", mat, S, 38, node))
    out.append(sheet("SCREEN", (F - N * wall * .4)[::-1], y0 + wall * 1.2, y1 - wall * 1.2, node=node))
    for w, rr in windows:
        g = cross(w).offset(.006).to_polygons()[0]
        for y in (y0 + wall * .45, y1 - wall * .45):
            q = pane("CAB GLASS", g, SIDE, y - ym, node=node)
            out.append(q.moved(t=(0, ym, 0)))
    for x, z in bars:
        out.append(rbox("GUARD BAR", mat, (.024, y1 - y0 - 2.4 * wall, .030), (x, ym, z), .004, 1, node))
    # floor, driver's place
    return ym


def wiper(m, foot, up, side=(0, 1, 0), size=.55, out_=(1, 0, 0), node="body"):
    if not near():
        return
    f, u, s, o = (np.asarray(v, float) for v in (foot, up, side, out_))
    m.parts += [tube("WIPER", "black", [f, f + u * size * .5 + s * .05 + o * .02, f + u * size * .9 + s * .08], .008, 6, node),
                tube("WIPER BLADE", "black", [f + u * size * .4 + s * .05, f + u * size * 1.35 + s * .12], .009, 5, node)]


def stabiliser(m, x, side, out_, z, down, name, reach=.95, mat="body"):
    """An A-leg in front: hinged on the frame at (x, ``out_``, z), its foot plate at the end; ``down`` = on the ground, else swung up."""
    a = -math.asin(min(.95, (z - .07) / reach)) if down else math.radians(33)
    P = lambda u, v: np.array([x, side * (out_ + u * math.cos(a) - v * math.sin(a)), z + u * math.sin(a) + v * math.cos(a)])
    for d in (-.075, .075):
        o = rounded([(0, -.09), (reach * .5, -.10), (reach, -.05), (reach, .05), (reach * .45, .10), (0, .10)], [.08, .05, .05, .05, .08, .08], 4)
        w = np.array([(side * (out_ + u * math.cos(a) - v * math.sin(a)), z + u * math.sin(a) + v * math.cos(a)) for u, v in o])
        m.parts.append(plate("STABILISER", mat, w if side > 0 else w[::-1], FRONT, x + d - .015, x + d + .015, .003 if near() else 0, name))
    foot = P(reach, 0)
    m.parts += [tube("STABILISER PIN", "castiron", [foot - [.12, 0, 0], foot + [.12, 0, 0]], .030, 12, name), tube("STABILISER PIN", "castiron", [P(0, 0) - [.13, 0, 0], P(0, 0) + [.13, 0, 0]], .036, 12, name),
                rbox("FOOT PLATE", "chassis", (.40, .34, .03), foot + [0, 0, -.05], .008, 1, name), rbox("FOOT PLATE", "chassis", (.20, .10, .05), foot + [0, 0, -.02], .008, 1, name)]
    m.parts += cylinder("STABILISER CYLINDER", (x, side * (out_ - .02), z + .42), P(reach * .55, .02), .042, .6, name)


def outrigger(m, x, side, z, down, name, tucked=1.02, reach=1.30, mat="body"):
    """An outrigger: a beam that slides out of the frame's cross box with an upright leg and its foot plate at the end."""
    y = tucked + (reach if down else 0)
    foot = .02 if down else .30
    q = [rbox("OUTRIGGER BEAM", "chassis", (.20, reach + .30, .20), (x, y - (reach + .30) / 2, z), .012, 1, name),
         tube("OUTRIGGER LEG", mat, [(x, y + .03, z - .26), (x, y + .03, z + .42)], .085, 18, name),
         tube("OUTRIGGER ROD", "chrome", [(x, y + .03, foot + .05), (x, y + .03, z - .20)], .055, 14, name),
         revolve("FOOT PLATE", "chassis", [(0, 0), (.20, 0), (.20, .025), (.09, .05), (.07, .10), (0, .10)], 28, "z", node=name).moved(t=(x, y + .03, foot)),
         tube("OUTRIGGER CAP", "chassis", [(x, y + .03, z + .42), (x, y + .03, z + .46)], .095, 18, name)]
    m.parts += q if side > 0 else [p.mirrored(node=name) for p in q]
