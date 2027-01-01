"""What the closed bodies share (task 0884e): walls with a thickness, doors in their frames, cloth that folds, floors, cargo.

x = 0 the bed's front edge, z = 0 the bed; places (d, y, z), d to the rear. Everything is made of pieces with a depth of their own: a joint is a groove or a
strip that stands proud, never a line of paint. What is seen only when a body is open is drawn plainer.
"""
from __future__ import annotations

import numpy as np

from .. import trailer_walls as TW
from ..kit import TOP as _TOP, Part, vertex_normals
from ..spec import Field, Option
from ..trailer_chassis._kit import FRONT, Bench, Door, plate, revolve            # noqa: F401
from ..trailer_frame import REAR_DOORS                                 # noqa: F401

ROUND = 268.0                            # degrees a rear door turns: flat beside the wall
PIN = (.060, .004)                       # its hinge's pin: behind the rear edge, beside the wall


def choice(i, label, *options, group="Look"):
    """A choice of one: ``options`` = (id, label, how often)."""
    return Field(i, label, tuple(Option(*o) for o in options), True, group)


LEVEL = (("level", "This body needs a level bed from its front to its rear"),)
GUARDED = {"left": ("side_guard",), "right": ("side_guard",)}
DOORS = choice("doors", "Rear doors", ("closed", "Closed", 6), ("open", "Open", 1))
OPEN = {"doors": {"open": {"door_rl": 1.0, "door_rr": 1.0, "tail_lift": 1.0}}}         # (a tail lift goes down first)
at_doors = lambda v: .16 if v.doors == "open" else 0.0                 # noqa: E731 – how far open doors stand out beside the wall


def shares(v, poses: dict) -> dict:
    out = {}
    for state, ways in poses.items():
        out.update(ways.get(v._got.get(state), {}))
    return out


def ready(s, v, w, boxes=(), poses=OPEN, low=-.14):
    """The finished body, its parts where the states have them."""
    return s.ready(list(boxes) or [(0, v.long, w, low, v.height)], (), shares(v, poses))


def lamps(s, v, y=1.12, front=.08, rear=.07, top=None):
    """The white and red lamps at the upper corners."""
    s.zone, H = 0, v.height if top is None else top
    s.lamp("END MARKER", "outline_front.L", "outline_front", (.02, .09, .04), (-.006, y, H - front), (1, 0, 0), .008, "lens_white", both=True)
    s.outline_high(v.long, y, H - rear)
    s.zone = 1


# --------------------------------------------------------------------------------------------- cloth
def sheet(s, name, P, mat="tarp", node="body", both=False, up=None):
    """A cloth over a grid of points (n, m, 3); ``up`` = where its outside looks."""
    n, m = P.shape[:2]
    V = P.reshape(-1, 3).astype(float)
    a = (np.arange(n - 1)[:, None] * m + np.arange(m - 1)[None]).ravel()
    T = np.concatenate([np.stack([a, a + 1, a + m + 1], 1), np.stack([a, a + m + 1, a + m], 1)])
    N = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]).sum(0)
    if up is not None and N @ np.asarray(up, float) < 0:
        T = T[:, ::-1]
    s.add(Part(name, mat, V, T, vertex_normals(V, T), node), both=both)


FOLDED = .95                             # metres a curtain or a cloth roof takes when it is pushed together


def along(u, d0, d1, away: bool, front=True):
    """Where a point of the cloth (u 0 … 1 from the front) is: spread out, or pushed together at one end."""
    if not away:
        return d0 + (d1 - d0) * u
    return d0 + FOLDED * u if front else d1 - FOLDED * (1 - u)


def curtain(s, v, d0, d1, y, z0, z1, away=(False, False), look="straps", node="body"):
    """Both side curtains. ``away`` = (left, right) pushed to the front. Spread out or folded they have the same points: a move can go from the
    one to the other. ``look``: "straps" (a buckle at every one), "clean" (a tensioning tube along the foot, no straps), "old" (straps close together, ratchets)."""
    n = max(4, round((d1 - d0) / {"straps": .62, "clean": .95, "old": .46}[look]))
    k = v.pick(8, 6, 1)
    u = np.linspace(0, 1, n * k + 1)
    w = np.array([0, .03, .3, .7, .97, 1.0]) if s.near else np.array([0, 1.0])
    U, W = np.meshgrid(u, w, indexing="ij")
    for side, gone in ((1, away[0]), (-1, away[1])):
        i = np.arange(len(u))[:, None]
        if gone:
            Y = y - .045 + .042 * np.sin(np.pi / 2 * i + .4) * (1 - .25 * W) * np.ones_like(W)
        else:
            Y = y + np.abs(np.sin(np.pi * U * n)) ** .7 * np.sin(np.pi * W) ** .5 * {"straps": .013, "clean": .008, "old": .019}[look] + (.003 * np.sin(23 * U * n + 5 * W) * (W < .5) if s.near else 0)
        P = np.stack([s.x(along(U, d0, d1, gone)), side * Y, z0 + (z1 - z0) * W], 2)
        sheet(s, "CURTAIN", P, node=node, up=(0, side, 0))
        yy = lambda a, b, off=0.0: (side * (y + off - (.03 if gone else 0) + a), side * (y + off - (.03 if gone else 0) + b))      # noqa: E731
        a, b = along(0, d0, d1, gone), along(1, d0, d1, gone)
        s.box("CURTAIN HEM", "tarp", (a + .01, b - .01), yy(-.003, .010), (z0 - .004, z0 + .045), .003, node=node)
        s.box("CURTAIN POLE", "alu", (b - .045, b - .005), yy(-.022, .014), (z0 + .02, z1), .008, node=node)
        if look == "clean":
            s.tube("CURTAIN TUBE", "alu", [(a + .02, side * (y + (0 if not gone else -.03)), z0 - .012), (b - .02, side * (y + (0 if not gone else -.03)), z0 - .012)], .014, 8, node=node)
            step = 2
        else:
            step = 1
        for q in range(1, n, step):
            d = along(q / n, d0, d1, gone)
            if look != "clean":
                s.box("STRAP", "black", (d - .022, d + .022), yy(-.001, .006), (z0 - .10, z0 + (.62 if look == "straps" else z1 - z0 - .05)), 0, 0, node=node)
            if s.near:
                if look == "old":
                    s.box("STRAP RATCHET", "galv", (d - .034, d + .034), yy(.002, .022), (z0 - .01, z0 + .10), .006, node=node)
                    s.tube("STRAP RATCHET", "steel", [(d - .040, yy(.016, 0)[0], z0 + .03), (d + .040, yy(.016, 0)[0], z0 + .03)], .009, 6, node=node)
                else:
                    s.box("STRAP BUCKLE", "steel", (d - .028, d + .028), yy(.003, .017), (z0 - .02, z0 + .075), .005, node=node)
                if look != "clean":
                    s.box("STRAP HOOK", "steel", (d - .024, d + .024), yy(-.026, .010), (z0 - .125, z0 - .100), .004, node=node)


def cloth_roof(s, v, d0, d1, top, w, away=False, node="body", mat="tarp"):
    """A cloth across on its bows; pushed together at the front it stands in folds between them. The bows go along."""
    n = max(3, round((d1 - d0) / .72))
    k = v.pick(4, 4, 2)
    u, y = np.linspace(0, 1, n * k + 1), np.linspace(-1, 1, 9 if s.near else 3)
    U, Y = np.meshgrid(u, y, indexing="ij")
    if away:
        Z = top - .012 - .085 * np.abs(np.sin(np.pi * U * n)) * (1 - .3 * Y ** 2)
    else:
        Z = top - .012 - .020 * np.abs(np.sin(np.pi * U * n)) * (1 - Y ** 2)
    sheet(s, "ROOF COVER", np.stack([s.x(along(U, d0, d1, away)), Y * w / 2, Z], 2), mat, node, up=(0, 0, 1))
    for q in range(1, n):
        d = along(q / n, d0, d1, away)
        s.box("ROOF BOW", "alu", (d - .018, d + .018) if not away else (d - .010, d + .010), (-w / 2 + .02, w / 2 - .02), (top - .062, top - .017), .004, node=node)


# --------------------------------------------------------------------------------------------- walls
def side_wall(s, v, o, y, thick=.055, style="smooth", mat="body", holes=(), side=0, edge=.10):
    """A wall seen from the side: ``o`` = its outline [(d, z)], ``y`` = its outer face, ``holes`` = outlines of doors and windows. ``style``: "smooth" (one glued
    skin), "panels" (strips over the joints), "posts" (sheet with an upright rib every 0.4 m, riveted), "ribbed" (pressed steel). ``side`` 1 / -1 = only that one."""
    both, k = side == 0, side or 1
    out = y - {"smooth": .003, "panels": .006, "posts": .026, "ribbed": .040}[style]
    ys = lambda a, b: (min(k * a, k * b), max(k * a, k * b))            # noqa: E731
    s.side_plate("BOX SIDE", mat, o, ys(y - thick, out), both=both, holes=holes)
    s.side_plate("BOX LINING", "plate_white", _in(o, .012), ys(y - thick - .006, y - thick + .001), both=both, holes=[_in(h, -.02) for h in holes])
    lo, hi = min(d for d, z in o), max(d for d, z in o)
    top = max(z for d, z in o)
    cuts = [(min(d for d, z in h) - .05, max(d for d, z in h) + .05, min(z for d, z in h) - .05, max(z for d, z in h) + .05) for h in holes]

    def strips(d, z0):
        """The free pieces of an upright line at ``d``, from its foot to the roof."""
        got, a = [], z0
        for c0, c1, e0, e1 in sorted((c for c in cuts if c[0] < d < c[1]), key=lambda c: c[2]):
            if e0 - a > .05:
                got.append((a, e0))
            a = max(a, e1)
        return got + ([(a, top - edge)] if top - edge - a > .05 else [])
    foot = lambda d: _foot(o, d) + edge                                # noqa: E731
    if style == "panels" and s.near:
        for d in np.arange(lo + 1.24, hi - .3, 1.24):
            for a, b in strips(d, foot(d)):
                s.box("PANEL JOINT", mat, (d - .026, d + .026), ys(out - .003, y), (a, b), .002, both=both)
                s.box("PANEL GROOVE", "dark", (d - .0035, d + .0035), ys(y - .003, y + .0006), (a, b), 0, 0, both=both)
    elif style == "posts":
        for d in np.arange(lo + .40, hi - .2, .405 if s.near else 1.62):
            for a, b in strips(d, foot(d)):
                s.box("WALL POST", mat, (d - .030, d + .030), ys(out - .003, y - .002), (a, b), .006 if not v.close else .008, 1 if v.close else 0, both=both)
                if v.close:
                    for z in np.arange(a + .10, b - .05, .30):
                        s.box("RIVET", "alu", (d - .007, d + .007), ys(y - .003, y + .001), (z - .007, z + .007), 0, 0, both=both)
    elif style == "ribbed":
        n = max(2, round((hi - lo) / .32))
        for d in np.linspace(lo, hi, n + 1)[:-1] + (hi - lo) / n / 2:
            for a, b in strips(d, foot(d)):
                p = (hi - lo) / n
                q = [(s.x(d - p * .36), out - .002), (s.x(d - p * .24), y - .004), (s.x(d + p * .24), y - .004), (s.x(d + p * .36), out - .002)]
                s.add(plate("WALL RIB", mat, [(x, k * e) for x, e in q], _TOP, a, b), both=both)




def _in(o, by):
    """The outline a little smaller (or larger)."""
    from ..kit import cross
    got = cross(o).offset(-by).to_polygons()
    return [tuple(p) for p in max(got, key=len)] if got else o


def _foot(o, d):
    """The lowest point of an outline at ``d``."""
    zs = []
    for (a, za), (b, zb) in zip(o, [*o[1:], o[0]]):
        if min(a, b) <= d <= max(a, b) and abs(b - a) > 1e-6:
            zs.append(za + (zb - za) * (d - a) / (b - a))
    return min(zs) if zs else min(z for q, z in o)


def shell(s, v, L, H, w, style="smooth", trim="alu", mat="body", thick=.055, low=.14, outline=None, holes=((), ()), roof="body", front_low=None, round_=.045, node="body"):
    """A closed box: two sides, front, roof, its rails and corners. ``outline`` = the side seen from the left when it is not a rectangle; ``holes`` = (left, right)."""
    y = w / 2
    o = outline or [(.03, -low), (L - .09, -low), (L - .09, H - .05), (.03, H - .05)]
    fl = -low if front_low is None else front_low
    if holes[0] or holes[1]:
        side_wall(s, v, o, y - .002, thick, style, mat, holes[0], 1)
        side_wall(s, v, o, y - .002, thick, style, mat, holes[1], -1)
    else:
        side_wall(s, v, o, y - .002, thick, style, mat)
    s.box("BOX FRONT", mat, (.004, thick), (-y + .03, y - .03), (fl, H - .04), .003)
    s.box("BOX LINING", "plate_white", (thick - .001, thick + .006), (-y + thick, y - thick), (fl + low + .02, H - .07), 0, 0)
    if style in ("posts", "ribbed") and s.near:
        for q in np.linspace(-y + .30, y - .30, 5):
            s.box("FRONT RIB", mat, (-.014, .008), (q - .035, q + .035), (fl + .14, H - .14), .006)
    # rails, corners
    feet = [(a, b) for a, b in zip(o, [*o[1:], o[0]]) if abs(a[1] - b[1]) < 1e-6 and a[1] < H - .5 and abs(a[0] - b[0]) > .25]
    for (a, z), (b, _z) in feet:
        a, b = min(a, b), max(a, b)
        s.box("SIDE SILL", trim, (a, b), (y - .030, y + .002), (z - .012, z + .085), .008, both=True)
        if s.near:
            s.box("SILL LIP", trim, (a, b), (y - .004, y + .008), (z + .070, z + .088), .003, both=True)
            s.box("SILL GROOVE", "dark", (a + .01, b - .01), (y - .006, y + .0028), (z + .030, z + .040), 0, 0, both=True)
    s.box("CORNER TRIM", trim, (0, .085), (y - .085, y), (fl, H - .001), round_, v.pick(4, 3, 1), both=True)
    s.box("ROOF RAIL", trim, (.001, L - .102), (y - .085, y - .001), (H - .10, H), round_, v.pick(4, 3, 1), both=True)
    s.box("ROOF RAIL", trim, (.0015, .085), (-y + .02, y - .02), (H - .10, H - .0005), round_, v.pick(4, 3, 1))
    if s.near:
        s.box("RAIL LIP", trim, (.09, L - .11), (y - .010, y + .004), (H - .112, H - .098), .003, both=True)
    s.box("BOX ROOF", "headliner" if roof == "clear" else mat, (.04, L - .06), (-y + .04, y - .04), (H - .040, H - .010), 0, 0)
    s.box("BOX LINING", "headliner" if roof == "clear" else "plate_white", (.06, L - .10), (-y + .06, y - .06), (H - .048, H - .038), 0, 0)
    if s.near:
        for d in np.arange(1.2, L - .4, 1.2):
            s.box("ROOF JOINT", trim, (d - .020, d + .020), (-y + .09, y - .09), (H - .012, H - .004), .002)
        for d in np.arange(.6, L - .3, .6 if roof == "clear" else 1.2):
            s.box("ROOF BOW", "galv", (d - .020, d + .020), (-y + .065, y - .065), (H - .090, H - .046), .003)


def inside(s, v, L, H, w, rails=(.90, 1.55), kick=.30, thick=.061, strips=True, d0=.07, foot=.07):
    """What is seen when the doors are open: a kick plate, rails with holes for the bars, lamps under the roof."""
    y = w / 2 - thick
    s.box("KICK PLATE", "alu", (foot, L - .12), (y - .010, y + .002), (.012, .012 + kick), .002, both=True)
    for z in rails:
        s.box("LOAD RAIL", "galv", (d0, L - .12), (y - .014, y + .002), (z - .035, z + .035), .004, both=True)
        if s.near:
            for d in np.arange(L - 2.4, L - .16, .10 if v.close else .20):
                s.box("LOAD RAIL HOLE", "dark", (d - .010, d + .010), (y - .0146, y - .010), (z - .020, z + .020), 0, 0, both=True)
    if strips:
        for q in (-.55, .55):
            s.box("LAMP STRIP", "white_lamp", (.5, L - .5), (q - .020, q + .020), (H - .108, H - .090), .003)


# --------------------------------------------------------------------------------------------- doors
def rear_frame(s, v, L, w, z0, z1, mat="alu", post=.075, sill=.13, head=.11, deep=.11):
    """The frame round the rear opening, with the step the leaves close against."""
    y = w / 2
    s.box("REAR SILL", mat, (L - deep, L - .002), (-y + post, y - post), (z0 - sill, z0 + .018), .010, v.pick(2, 1, 0))
    s.box("REAR HEAD", mat, (L - deep, L - .002), (-y + post, y - post), (z1 - head, z1), .012, v.pick(2, 1, 0))
    s.box("REAR POST", mat, (L - deep, L), (y - post, y), (z0 - sill, z1), .014, v.pick(3, 1, 0), both=True)
    s.box("DOOR STOP", "black", (L - .075, L - .052), (y - post - .020, y - post + .004), (z0 + .018, z1 - head), .002, both=True)


def rear_doors(s, v, L, w, z0, z1, mat="body", frame="alu", bars=2, post=.075, sill=.13, head=.11, hinges=4, zone=2, leaf=.045, lining="plate_white", low=.022, rim=True, stop=None):
    """Two leaves in their frame: a rim round a set-back field, a rubber lip, lock bars in cams and keepers, handles, hinges whose pin stands out so that
    a leaf comes to lie flat beside the wall. Parts ``door_rl`` / ``door_rr``."""
    rear_frame(s, v, L, w, z0, z1, frame, post, sill, head)
    y1, a, b, f = w / 2 - post, z0 + low, z1 - head - .004 if stop is None else stop, L + .004
    n = "door_rl"
    add = lambda name, m, d, y, z, r=.004, seg=1, zn=None: s.box(name, m, d, y, z, r, seg if s.near else 0, both=True, node=n, zone=zn)      # noqa: E731
    r = .055 if rim else 0.0
    add("BOX DOOR", mat, (f - leaf, f - (.007 if rim else 0)), (.006 + r * .5, y1 - .004 - r * .5), (a + r * .5, b - r * .5), .002, 0, zone)
    if rim:
        for y in ((.006, .006 + r), (y1 - .004 - r, y1 - .004)):
            add("DOOR RIM", frame if frame != "body" else mat, (f - leaf, f), y, (a, b), .005)
        for z in ((a, a + r), (b - r, b)):
            add("DOOR RIM", frame if frame != "body" else mat, (f - leaf, f), (.006 + r, y1 - .004 - r), z, .005)
    add("DOOR LINING", lining, (f - leaf - .004, f - leaf + .001), (.02, y1 - .02), (a + .02, b - .02), 0, 0)
    add("DOOR SEAL", "black", (f - .030, f + .006), (-.004, .008), (a, b), .002, 0)
    add("DOOR SEAL", "black", (f - .030, f + .003), (y1 - .006, y1 + .003), (a, b), .002, 0)
    for z in np.linspace(a + .20, b - .20, hinges):
        add("DOOR HINGE", "galv", (f - .001, f + .010), (y1 - .20, y1 + post * .55), (z - .026, z + .026), .003)
        add("DOOR HINGE", "galv", (f + .004, L + PIN[0] + .012), (y1 + post * .45, w / 2 + PIN[1] + .006), (z - .020, z + .020), .005)
        s.tube("HINGE PIN", "steel", [(L + PIN[0], w / 2 + PIN[1] - .006, z - .055), (L + PIN[0], w / 2 + PIN[1] - .006, z + .055)], .010, 8, both=True)
        for q in (-.042, .042):
            s.box("HINGE LUG", "galv", (L - .030, L + PIN[0] + .010), (w / 2 - .012, w / 2 + .006), (z + q - .012, z + q + .012), .003, both=True)
    ys = [y1 * q for q in ((.17, .66) if bars == 2 else (.34,))]
    for k, y in enumerate(ys):
        s.tube("LOCK BAR", "galv", [(f + .026, y, z0 - .055), (f + .026, y, z1 - head * .45 if stop is None else b + .05)], .0135, v.pick(12, 8, 5), both=True, node=n)
        h = z0 + .55 + (0 if k else .12)
        add("LOCK HANDLE", "galv", (f + .030, f + .042), (y - .02, y + .30), (h - .016, h + .016), .005)
        add("HANDLE HOLDER", "galv", (f, f + .046), (y + .235, y + .275), (h - .040, h + .030), .004)
        for z in (a + .05, a + (b - a) * .30, a + (b - a) * .55, a + (b - a) * .80, b - .06):
            add("LOCK GUIDE", "galv", (f - .001, f + .042), (y - .034, y + .034), (z - .020, z + .020), .004)
        if s.near:                                                    # cams on the bar's ends, keepers on the frame
            for z, up in ((z0 - .045, -1), ((z1 - head * .45 if stop is None else b + .04), 1)):
                add("LOCK CAM", "steel", (f + .004, f + .044), (y - .024, y + .024), (z - .018, z + .018), .004)
                s.box("LOCK KEEPER", "galv", (L - .004, L + .022), (y - .060, y - .030), (z - .030, z + .030), .003, both=True)
                s.box("LOCK KEEPER", "galv", (L - .004, L + .022), (y + .030, y + .060), (z - .030, z + .030), .003, both=True)
    s.m.doors["door_rl"] = Door((s.x(L + PIN[0]), w / 2 + PIN[1], 0.0), "z", -ROUND)
    s.m.doors["door_rr"] = Door((s.x(L + PIN[0]), -w / 2 - PIN[1], 0.0), "z", ROUND)


def side_door(s, v, d0, wide, z0, z1, y, side=-1, node="door_side", mat="body", front=True, steps=0, window=False):
    """A door in the side wall (its hole: ``door_hole``): frame, leaf a little set back, hinges at its front edge, a sunk handle. ``steps`` = rungs below it."""
    d1, k = d0 + wide, side
    ys = lambda a, b: (min(k * (y + a), k * (y + b)), max(k * (y + a), k * (y + b)))           # noqa: E731
    for a, b in ((d0 - .045, d0 + .002), (d1 - .002, d1 + .045)):
        s.box("SIDE DOOR FRAME", "alu", (a, b), ys(-.060, .004), (z0 - .045, z1 + .045), .005)
    for a, b in ((z0 - .045, z0), (z1, z1 + .045)):
        s.box("SIDE DOOR FRAME", "alu", (d0, d1), ys(-.060, .0035), (a, b), .005)
    s.box("SIDE DOOR", mat, (d0 + .008, d1 - .008), ys(-.050, -.006), (z0 + .006, z1 - .006), .004, node=node)
    s.box("DOOR LINING", "plate_white", (d0 + .03, d1 - .03), ys(-.055, -.049), (z0 + .03, z1 - .03), 0, 0, node=node)
    h, e = z0 + min(1.0, (z1 - z0) * .5), 1 if front else -1
    a = d1 - .16 if front else d0 + .16
    s.box("HANDLE CUP", "black", (a - .07, a + .07), ys(-.010, -.0045), (h - .05, h + .05), .003, node=node)
    s.box("DOOR HANDLE", "stainless", (a - .055, a + .055), ys(-.006, .010), (h - .012, h + .016), .005, node=node)
    hinge = d0 if front else d1
    for z in np.linspace(z0 + .18, z1 - .18, 3):
        s.box("DOOR HINGE", "galv", (hinge - .03, hinge + .03), ys(-.004, .016), (z - .045, z + .045), .006)
    if window:
        s.box("DOOR WINDOW", "glass", (d0 + wide * .25, d1 - wide * .25), ys(-.008, -.003), (z1 - .75, z1 - .25), .004, node=node)
    s.m.doors[node] = Door((s.x(hinge), k * (y + .012), 0.0), "z", -105.0 * k * e if k > 0 else 105.0 * e)
    for q in range(steps):
        z = z0 - .13 - .30 * (q + 1)
        s.box("STEP", "galv", (d0 + .10, d1 - .10), ys(-.24, -.04), (z - .012, z + .012), .003)
        if q == 0:
            for d in (d0 + .11, d1 - .11):
                s.box("STEP HANGER", "galv", (d - .015, d + .015), ys(-.10, -.07), (z0 - .13 - .30 * steps, z0 - .12), .003)


def door_hole(d0, wide, z0, z1):
    return [(d0 - .02, z0 - .02), (d0 + wide + .02, z0 - .02), (d0 + wide + .02, z1 + .02), (d0 - .02, z1 + .02)]


# --------------------------------------------------------------------------------------------- what it carries
CARGO = choice("cargo", "Inside", ("none", "Empty", 2), ("half", "Half full, pallets", 1), ("pallets", "Full, pallets", 2), group="Load")
_rand = lambda i: (np.sin(i * 12.9898) * 43758.5453) % 1.0             # noqa: E731


def pallet(s, d, y, long, wide, z, high, i=0, plain=False):
    """Boards on blocks, boxes in layers; every third one is wrapped."""
    h = .144
    if plain or not s.near:
        s.box("PALLET", "wood", (d, d + long), (y - wide / 2, y + wide / 2), (z, z + h), 0, 0)
        s.box("CARTON", "carton", (d + .02, d + long - .02), (y - wide / 2 + .02, y + wide / 2 - .02), (z + h, z + high), 0, 0)
        return
    s.box("PALLET", "wood", (d, d + long), (y - wide / 2, y + wide / 2), (z + .100, z + h), 0, 0)
    for q in (-1, 0, 1):
        s.box("PALLET RUNNER", "wood", (d, d + long), (y + q * (wide / 2 - .05) - .05, y + q * (wide / 2 - .05) + .05), (z, z + .078), 0, 0)
    n = max(1, round((high - h) / .42))
    e = (high - h) / n
    for k in range(n):
        g, j = .012 * _rand(i * 7 + k), z + h + k * e
        m = 2 if (i + k) % 2 else 3
        for c in range(m):
            a = y - wide / 2 + .015 + (wide - .03) * c / m
            s.box("CARTON", "plate_white" if i % 3 == 2 else "carton", (d + .015 + g, d + long - .015 - g), (a + .003, a + (wide - .03) / m - .003), (j + .002, j + e - .003), 0, 0)
        if i % 3 != 2:
            s.box("CARTON TAPE", "tape", (d + .013 + g, d + long - .013 - g), (y - .025, y + .025), (j + e - .004, j + e - .001), 0, 0)


def pallets(s, d0, d1, w, high, amount="pallets", z=0.0):
    """Euro pallets three across (0.8 x 1.2 m, long side along the trailer's side), from the front wall on; "half" = half of them, and lower."""
    n = int((d1 - d0) / .81) if w < 2.4 else int((d1 - d0) / 1.21)
    across = 2 if w < 2.4 else 3
    long, wide = (.80, 1.20) if across == 2 else (1.20, .80)
    if across == 2 and w < 2.42:
        long, wide = .80, min(1.20, w / 2 - .01)
    rows = n if amount == "pallets" else max(1, n // 2)
    for r in range(rows):
        for c in range(across):
            i = r * across + c
            top = high * (1 - .22 * _rand(i + 3)) if amount == "pallets" else high * (.45 + .3 * _rand(i + 5))
            pallet(s, d0 + r * (long + .012), (c - (across - 1) / 2) * (wide + .010), long, wide, z, top, i, plain=across == 3 and c == 1 and 0 < r < rows - 1)


def rolls(s, d0, d1, w, high, z=0.0):
    """Paper rolls standing on end, two high."""
    r, h = .60, min(1.25, high / 2 - .01)
    n = int((d1 - d0) / (2 * r + .01))
    for k in range(2 * n):
        d, y = d0 + r + (k // 2) * (2 * r + .01), (r + .006) * (1 if k % 2 else -1)
        for j in range(2):
            p = revolve("PAPER ROLL", "headliner", [(.05, h - .004), (r - .012, h - .004), (r, h - .016), (r, .016), (r - .012, .004), (.05, .004)], 32 if s.near else 10, "z", closed=True, angle=40)
            s.add(p.moved(t=(s.x(d), y, z + j * h)))


def coils(s, places, z, r=.80, wide=1.35):
    """Steel coils lying across, their eye to the side, on two timbers; a strap round each."""
    for i, d in enumerate(places):
        q = r * (1 - .14 * _rand(i + 2))
        b = wide / 2 * (1 - .2 * _rand(i + 7))
        n = 48 if s.near else 14
        s.add(revolve("STEEL COIL", "steel", [(.25, -b), (q - .01, -b), (q, -b + .01), (q, b - .01), (q - .01, b), (.25, b)], n, "y", closed=True, angle=40).moved(t=(s.x(d), 0, z + q)))
        if s.near:
            for t in np.linspace(.30, q - .05, 6):                     # its windings on the face
                for e in (-1, 1):
                    s.add(revolve("COIL WINDING", "castiron", [(t, e * (b - .002)), (t + .006, e * (b - .002)), (t + .006, e * (b + .0015)), (t, e * (b + .0015))], 40, "y", closed=True, angle=40).moved(t=(s.x(d), 0, z + q)))
            for y in (-b * .55, b * .55):
                s.add(revolve("COIL STRAP", "galv", [(q - .002, y - .016), (q + .002, y - .016), (q + .002, y + .016), (q - .002, y + .016)], n, "y", closed=True, angle=40).moved(t=(s.x(d), 0, z + q)))
        for e in (-.42, .42):
            s.side_plate("COIL TIMBER", "wood", [(d + e * q * 1.05 - .07, z), (d + e * q * 1.05 + .07, z), (d + e * q * 1.05 + (.07 if e > 0 else -.02), z + .13), (d + e * q * 1.05 + (.02 if e > 0 else -.07), z + .13)], (-b - .08, b + .08), both=False)


def mound(s, v, d0, d1, w, high, mat="wood", name="CHIPS"):
    """Loose load, higher in the middle, uneven."""
    n, m = v.pick(200, 110, 12), v.pick(40, 22, 5)
    U, W = np.meshgrid(np.linspace(0, 1, n), np.linspace(-1, 1, m), indexing="ij")
    rough = .05 * np.sin(37 * U + 5 * W) + .04 * np.sin(71 * U - 9 * W) + .03 * np.sin(23 * W + 113 * U)
    Z = high * (.80 + .20 * (1 - W ** 2)) + ((rough + .035 * (_rand(U * 917 + W * 131 + 3) - .5)) if s.near else 0) - .25 * high * np.clip((U - .93) / .07, 0, 1)
    sheet(s, name, np.stack([s.x(d0 + (d1 - d0) * U), W * w / 2, Z], 2), mat, up=(0, 0, 1))
    y = np.linspace(-w / 2, w / 2, m)
    for e, look in ((0, 1), (-1, -1)):
        P = np.stack([np.stack([np.full(m, s.x(d1 if e else d0)), y, np.zeros(m)], 1), np.stack([np.full(m, s.x(d1 if e else d0)), y, Z[e]], 1)])
        sheet(s, name, P, mat, up=(look, 0, 0))


buffers = TW.buffers


# --------------------------------------------------------------------------------------------- on a bed behind a neck
STEP = ("floor", "neck", "neck_z", "ahead")


def step_of(v) -> tuple:
    """(where the neck ends, its deck above the low bed) of a frame with a step; (0, 0) on a level one."""
    return (round(v.neck + v.ahead, 4), round(v.neck_z - v.floor, 4)) if v.neck and v.neck_z > v.floor + .05 else (0.0, 0.0)


def outline(v, L, H, low=.14, a=.03, b=.09):
    """The side of a box from the left: a rectangle, or with the step of its bed."""
    e, up = step_of(v)
    foot = [(a, up - low), (e + .02, up - low), (e + .02, -low)] if up else [(a, -low)]
    return [*foot, (L - b, -low), (L - b, H - .05), (a, H - .05)]


# --------------------------------------------------------------------------------------------- a door that rolls up
def roller(s, v, L, w, z0, z1, away: bool, mat="body", frame="alu", head=.11):
    """Slats in rails: closed across the rear, or under the roof."""
    rear_frame(s, v, L, w, z0, z1, frame, .09, .13, head)
    y, h = w / 2 - .085, z1 - head - z0 - .02
    n = max(6, round(h / .115)) if s.near else 4
    e = h / n
    for k in range(n):
        if away:
            d = L - .16 - e * (n - k)
            s.box("ROLLER SLAT", mat, (d + .004, d + e - .004), (-y, y), (z1 - head - .050, z1 - head - .028), .003)
        else:
            s.box("ROLLER SLAT", mat, (L - .050, L - .026), (-y, y), (z0 + .02 + k * e + .004, z0 + .02 + (k + 1) * e - .004), .003)
    if not away:
        s.box("ROLLER JOINT", "black", (L - .046, L - .036), (-y, y), (z0 + .02, z1 - head), 0, 0)
        s.box("LOCK PLATE", "galv", (L - .028, L - .006), (-.10, .10), (z0 + .035, z0 + .16), .005)
        s.tube("DOOR HANDLE", "stainless", [(L - .012, -.07, z0 + .10), (L + .012, -.05, z0 + .10), (L + .012, .05, z0 + .10), (L - .012, .07, z0 + .10)], .008, 6)
    s.box("ROLLER RAIL", "galv", (L - h * 1.02 - .16, L - .10), (y - .01, y + .025), (z1 - head - .060, z1 - head - .018), .004, both=True)
