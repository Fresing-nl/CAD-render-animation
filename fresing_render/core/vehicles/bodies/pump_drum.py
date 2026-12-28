"""The small pump that brings its own concrete (task 0894h): a mixer drum between turret and hopper, under the folded arm. With it the legs are of the third make, "slide": the
front ones come straight out from under the turret, the rear ones only go down. """
from __future__ import annotations

from types import SimpleNamespace

from . import pump_stand as PS
from ._works import Works, circle, math, np, onto, rounded, up_lathe

HEAD = 2.36                                     # where the drum begins, behind the body's front
CUBES = 4                                       # m3 of concrete


def shape(size=24, fold="roll"):
    """The drum as ``mixer.drum`` wants it: axis, cones, mouth."""
    L = PS.length(size, fold)
    t, R, mouth = math.radians(7.0), .94, L - 1.78
    T = (mouth - HEAD) / math.cos(t)
    s = np.array([0, .30, .52, .74, 1.0]) * T
    prof = list(zip(s, (.70, R, R, .74, .42)))
    z0 = .93
    e = np.array([-math.cos(t), 0, math.sin(t)])
    return SimpleNamespace(L=L, e=e, t=t, R=R, at=(HEAD, 0.0, z0), prof=prof, s=s, T=T, dm=mouth, zm=z0 + T * math.sin(t), ring=float(s[2] + .10), r=lambda q: float(np.interp(q, s, [p[1] for p in prof])))


TOP = 2.10                                      # nothing of it is higher above the frame


def draw(b: Works, v, size, fold):
    g = shape(size, fold)
    skin = "body"
    with b.move("drum", g.at, tuple(g.e), 360.0):
        b.drum("MIXER DRUM", g.prof, g.at, tuple(g.e), skin, 44)
        b.lathe("DRUM HEAD", skin, [(.69, 0), (.66, -.06), (.52, -.12), (.32, -.16), (0, -.16)], g.at, tuple(g.e), 36, angle=50)
        if b.near:
            b.round_seams("WELD SEAM", [(q, g.r(q)) for q in (.004, *g.s[1:4])], g.at, g.e, skin)
        r = g.r(g.ring) + .050
        b.lathe("RUNNING RING", "steel", [(r - .06, g.ring - .036), (r, g.ring - .032), (r, g.ring + .032), (r - .06, g.ring + .036)], g.at, tuple(g.e), 80 if b.close else 40, angle=30)
        b.lathe("DRUM MOUTH", "worn_steel", [(.42, g.T - .05), (.432, g.T - .05), (.432, g.T + .004), (.408, g.T + .004), (.408, g.T - .05), (.42, g.T - .05)], g.at, tuple(g.e), 36, angle=30)
        b.lathe("DRUM DEPTH", "dark", [(0, g.T - .10), (.415, g.T - .10), (.415, g.T - .11), (0, g.T - .11)], g.at, tuple(g.e), 20)
        Q = onto(g.e)
        for a in (.9, .9 + math.pi) if b.near else ():
            s = (g.s[1] + g.s[2]) / 2
            up = Q[:, 1] * math.sin(a) + Q[:, 2] * math.cos(a)
            F, n1 = np.column_stack([g.e, np.cross(up, g.e), up]), len(b.out)
            b.sheet("HATCH FRAME", skin, circle(0, 0, .19, 24 if b.close else 12), "top", -.03, .005, .002)
            b.sheet("HATCH LID", skin, circle(0, 0, .15, 24 if b.close else 12), "top", .005, .014, .002)
            o = np.array([-g.at[0], 0, g.at[2]])
            b.out[n1:] = [p.moved(F, o + g.e * s + up * (g.R - .004)) for p in b.out[n1:]]
        n = b.turned([(g.s[3], g.r(g.s[3])), (g.T - .055, g.r(g.T - .055))], g.at, g.e, 0, 2 * math.pi, 50)
        up = b.turned([(g.s[3], 9.0), (g.T - .055, 9.0)], g.at, g.e, 0, 2 * math.pi, 50) - n
        if v.used != "new":
            b.crust(n, up / np.linalg.norm(up, axis=2, keepdims=True), .26 if v.used == "worked" else .62, .004, 3, .05, where=lambda p, q: .05 + .95 * p ** 3)
    # gearbox and motor before the head, on a stand
    n1 = len(b.out)
    b.add(up_lathe("GEARBOX", "castiron", [(0, .0), (.25, .0), (.25, -.10), (.20, -.14), (.17, -.24), (.12, -.28), (0, -.28)], v.pick(32, 16, 8)),
          up_lathe("DRUM MOTOR", "black", [(0, -.28), (.09, -.28), (.09, -.40), (.07, -.44), (0, -.44)], v.pick(24, 12, 6)))
    f = np.array([-g.at[0], 0, g.at[2]]) + g.e * -.16
    b.out[n1:] = [p.moved(onto(g.e), f) for p in b.out[n1:]]
    b.sheet("DRUM STAND", "body", rounded([(HEAD - .56, .09), (HEAD - .04, .09), (HEAD - .10, .40), (HEAD - .22, .86), (HEAD - .38, .86), (HEAD - .48, .45)], .05, 5), "side", .27, .30, both=True)
    b.box("DRUM STAND", "body", (HEAD - .40, HEAD - .22), (-.30, .30), (.52, .62), .01)
    b.box("DRUM STAND", "body", (HEAD - .56, HEAD - .04), (-.44, .44), (.075, .10), .004)
    # the two rollers under the ring
    c = np.array([-g.at[0], 0, g.at[2]]) + g.e * g.ring
    a, rr, w = math.radians(34), .105, .05
    for s in (1, -1):
        y, z = s * math.sin(a) * (r + rr), c[2] - math.cos(a) * (r + rr)
        b.pipe("DRUM ROLLER", "steel", [(-c[0] - w, y, z), (-c[0] + w, y, z)], rr, 24)
        b.pipe("ROLLER PIN", "steel", [(-c[0] - .10, y, z), (-c[0] + .10, y, z)], .032, 12)
        for q in (-.085, .085):
            b.sheet("ROLLER BLOCK", "body", [(y - s * .17, .08), (y + s * .10, .08), (y + s * .07, z + .05), (y - s * .07, z + .05)] if s > 0 else [(y + .10 * s, .08), (y - .17 * s, .08), (y - .07 * s, z + .05), (y + .07 * s, z + .05)], "front",
                    -c[0] + q - .010, -c[0] + q + .010)
    # the hood round the mouth: from there the concrete slides into the hopper; the funnel it is filled through
    d, z, e = g.dm, g.zm, PS.length(size, fold) - 1.30
    for s in (1, -1):
        b.sheet("DISCHARGE HOOD", "body", rounded([(d - .04, z - .12), (d + .20, z + .10), (d + .30, z - .05), (e + .22, .62), (e + .02, .56), (d + .0, z - .50)], .03, 3), "side", s * .30, s * .312)
    line = [(d + .0, z - .47), (d + .10, z - .60), (e + .18, .565)]
    b.sheet("DISCHARGE CHUTE", "worn_steel", [*line, *[(p, q - .010) for p, q in line[::-1]]], "side", -.31, .31)
    b.sheet("DISCHARGE HOOD", "body", [(d + .20, z + .10), (d + .31, z - .05), (d + .31, z - .30), (d + .30, z - .30), (d + .30, z - .05), (d + .19, z + .10)], "side", -.31, .31)
    for s in (1, -1):
        b.beam("HOOD POST", "body", (d + .12, s * .33, .09), (d + .12, s * .33, z - .10), .06, .05)
    if b.near:
        G = np.array([[(-(d - .02) - q * math.sin(t), q * math.cos(t), h) for t in np.linspace(-1.5, 1.5, 13)] for q, h in ((.20, z + .24), (.33, z + .42))])
        b.bent_plate("INLET FUNNEL", G, .006, "body", "worn_steel", away=(-(d - .02), 0, z + 1.0), angle=30)
        for s in (1, -1):
            b.beam("FUNNEL STAY", "body", (d + .12, s * .33, z - .12), (d + .12, s * .27, z + .34), .035, .03)


def legs_slide(b: Works, g, node, foot, out, dn, fz, jack):
    """A straight beam out from under the turret; the left one lies under the right one."""
    s = g.side
    z0 = .135 if s > 0 else .455
    z1, (d, y) = z0 + .285, g.jack
    with b.move(node, (d, y, .5), "slide", (0, s * g.out, 0), out):
        b.box("LEG BEAM", "body", (d - .13, d + .13), tuple(sorted((-s * .98, y - s * .05))), (z0 + .012, z1 - .012), .012, 2)
        b.beam("LEG BEAM HEAD", "body", (d, y, (z0 + z1) / 2), (d, y, (z0 + z1) / 2 + .01), .2, .2)
        jack(b, g, dn, fz, foot, .86)
        PS.rides(b, foot, node)
    for z in ((z0 - .028, z0 - .002), (z1 + .002, z1 + .028)):
        b.box("LEG GUIDE", "body", (d - .17, d + .17), tuple(sorted((s * .55, s * .96))), z, .004)
    for q in (-.17, .15):
        b.box("LEG GUIDE", "body", (d + q, d + q + .02), tuple(sorted((s * .55, s * .96))), (z0 - .028, z1 + .028), 0)


__all__ = ["CUBES", "HEAD", "TOP", "draw", "legs_slide", "shape"]
