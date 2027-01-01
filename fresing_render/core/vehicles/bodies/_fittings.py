"""The ironmongery of closed bodies (task 0893d; no Blender): hinges, lock bars with their cams and keepers, handles in their pans, latches, gas springs, seals, screws, buffers.

``Face`` = a wall one draws on: ``u`` along it, ``w`` out of it, ``z`` up. On a side (as if it were the left one) ``u`` = metres behind the front wall and ``w`` = y; ``rear`` = on the
rear, where ``u`` = y and ``w`` = metres behind the front wall. ``flip`` = u is counted from there backwards (a leaf with its hinges at the other edge). Everything here is drawn near
by or not at all: what traffic sees of a door is its leaf. Sizes: ``tasks/0893/REF-detail.md``.
"""
from __future__ import annotations

import math

import numpy as np

from ..kit import FRONT, SIDE, TOP, Part, part, plate, rect, tube

BAR, PAN, KEEPER = .0135, (.315, .145), (.130, .054)      # a lock bar's radius; a handle's pan; a keeper's plate


class Face:
    def __init__(self, b, node="body", rear=False, flip=None):
        self.b, self.node, self.rear, self.turn, self.close = b, node, rear, flip, b.v.close
        self.few, self.busy = getattr(b, "few", False), getattr(b, "busy", False)      # many things: fewer pieces each; the same close by

    def on(self, node="body"):
        return Face(self.b, node, self.rear, self.turn)

    def u(self, u):
        return u if self.turn is None else self.turn - u

    def n(self, close, near, few=None):
        """How many pieces a rounding gets."""
        return (max(2, close // 2) if self.busy else close) if self.close else near if few is None or not self.few else few

    def box(self, name, mat, u, w, z, r=.004, seg=1):
        u = self.u(u[0]), self.u(u[1])
        d, y = (w, u) if self.rear else (u, w)
        self.b.box(name, mat, d, y, z, r, both=True, node=self.node, seg=seg)

    def flat(self, name, mat, outline, w0, w1, holes=(), bevel=0.0):
        """A plate on the wall, its outline (u, z)."""
        f = (lambda o: [(self.u(u), z) for u, z in o]) if self.rear else (lambda o: [(-self.u(u), z) for u, z in o])
        frame, a, c = (FRONT, -w1, -w0) if self.rear else (SIDE, w0, w1)
        self.b.put(plate(name, mat, f(outline), frame, a, c, bevel if self.close and not self.busy else 0, self.node, tuple(f(h) for h in holes)), both=True)

    def ring(self, name, mat, a, e, z0, z1, wide, w0, w1, r=.02, seg=None, bevel=0.0):
        """A frame round (a … e, z0 … z1), ``wide`` = how far it reaches inwards."""
        seg = self.n(4, 2, 1) if seg is None else min(seg, 2) if self.busy else seg
        r, seg = (0, 1) if self.few and not self.close else (r, seg)
        self.flat(name, mat, rect(a, z0, e, z1, r, seg), w0, w1, (rect(a + wide, z0 + wide, e - wide, z1 - wide, max(.002, r - wide), seg),), bevel)

    def along(self, name, mat, section, u0, u1):
        """A profile along the wall, its section (w, z)."""
        a, c = sorted((self.u(u0), self.u(u1)))
        if self.rear:
            self.b.put(plate(name, mat, [(-w, z) for w, z in section], SIDE, a, c, 0, self.node), both=True)
        else:
            self.b.put(plate(name, mat, section, FRONT, -c, -a, 0, self.node), both=True)

    def upright(self, name, mat, section, z0, z1):
        """A profile standing on end, its section (u, w)."""
        self.b.put(plate(name, mat, [(-w, self.u(u)) if self.rear else (-self.u(u), w) for u, w in section], TOP, z0, z1, 0, self.node), both=True)

    def rod(self, name, mat, pts, r, n=8, near=6, **kw):
        """A bar along points (u, w, z)."""
        self.b.rod(name, mat, [(w, self.u(u), z) if self.rear else (self.u(u), w, z) for u, w, z in pts], r, n if self.close else near, both=True, node=self.node, **kw)

    def heads(self, places, r=.006, mat="stainless", kind="screw", name="SCREW HEADS", out=None, **kw):
        """Screw heads (``bolt``: with six sides) at (u, w, z), all of them one part; ``out`` = which way they look when not out of the wall: "in", "z" up, "z-" down."""
        P = [(-w, self.u(u), z) if self.rear else (-self.u(u), w, z) for u, w, z in places]
        if not P:
            return
        axis = {None: (-1, 0, 0) if self.rear else (0, 1, 0), "z": (0, 0, 1), "z-": (0, 0, -1), "in": (1, 0, 0) if self.rear else (0, -1, 0)}[out]
        self.b.put(heads(name, mat, P, axis, r, kind, self.close, self.node, **kw), both=True)


def heads(name, mat, places, axis, r=.006, kind="screw", close=True, node="body", long=0.0, along=(0, 0, 1)):
    """The same head at every place (x, y, z), looking along ``axis``: a low dome, a "bolt" with six sides, a "cap" of few triangles, a "dot" that lies flat (a hole one cannot see into; ``long`` = how much longer than wide,
    ``along`` which way). What is small gets few triangles: there are hundreds of them."""
    big = close and r > .0066
    n = 6 if kind in ("bolt", "cap") else (10 if close else 4) if kind == "dot" else 8 if big else 6 if close else 5
    prof = [(r, 0), (r, .62 * r), (.86 * r, .74 * r)] if kind == "bolt" and big else [(r, 0), (r, .7 * r)] if kind == "bolt" else [(r, 0), (.82 * r, .38 * r)] if big and kind == "screw" else [(r, 0)]
    tip = .0004 if kind == "dot" else (.74 if big else .7) * r if kind == "bolt" else .50 * r
    a = np.linspace(0, 2 * math.pi, n, endpoint=False) + (math.pi / 4 if n == 4 else .3 if kind != "dot" else 0)
    V = np.array([(q * math.cos(t), q * math.sin(t), h) for q, h in prof for t in a] + [(0, 0, tip)])
    if long:
        V[:, 0] += np.sign(np.round(V[:, 0], 6)) * long / 2
    T, k = [], len(prof)
    for j in range(k - 1):
        for i in range(n):
            T += [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n), (j * n + i, (j + 1) * n + (i + 1) % n, (j + 1) * n + i)]
    T += [((k - 1) * n + i, (k - 1) * n + (i + 1) % n, k * n) for i in range(n)]
    z = np.asarray(axis, float)
    x = np.array([0, 0, 1.0]) if abs(z[2]) < .9 else np.array([1.0, 0, 0])
    if long:
        x = np.asarray(along, float)
    one = part(name, mat, V @ np.stack([x, np.cross(z, x), z]), np.array(T), 40 if kind == "bolt" else 80)
    P = np.asarray(places, float).reshape(-1, 3)
    m = len(one.V)
    return Part(name, mat, (P[:, None] + one.V[None]).reshape(-1, 3), (one.T[None] + m * np.arange(len(P))[:, None, None]).reshape(-1, 3), np.tile(one.N, (len(P), 1)), node)


def arc(cu, cw, r, a0, a1, n):
    return [(cu + r * math.cos(t), cw + r * math.sin(t)) for t in np.radians(np.linspace(a0, a1, n))]


# --------------------------------------------------------------------------------------------- hinges
def knuckles(leaf: Face, fix: Face, name, mat, pin, z, tall, r=.0115):
    """A hinge's barrel: the middle knuckle goes with the leaf, the outer two stay; the pin's two heads."""
    u, w = pin
    if leaf.close:
        t = tall / 3
        for f, q in ((fix, z - t), (leaf, z), (fix, z + t)):
            f.rod(name, mat, [(u, w, q - t / 2 + .001), (u, w, q + t / 2 - .001)], r, 12)
        fix.rod(name, "steel", [(u, w, z - tall / 2 - .004), (u, w, z + tall / 2 + .004)], r * .66, 10)
    else:
        fix.rod(name, mat, [(u, w, z - tall / 2 - .003), (u, w, z + tall / 2 + .003)], r, 6, 4 if leaf.few else 6)


def hinge(leaf: Face, fix: Face, e, z, w, pin, mat="stainless", long=.115, tall=.080, name="SIDE DOOR HINGE", lean=.042):
    """A flat hinge on a wall: its blade on the leaf, which ends at ``u = e``, and the narrow one on the frame."""
    p, r, n = pin[0], .010, leaf.n(4, 1)
    leaf.flat(name, mat, [(p, z - tall * .30), (p, z + tall * .30), *_nose(e - long, z, e - .010, tall, r, n)], w, w + .0045, bevel=.001)
    knuckles(leaf, fix, name, mat, pin, z, tall)
    if leaf.few:
        return
    fix.box(name, mat, (p, p + lean), (w - .002, w + .0025), (z - tall / 2, z + tall / 2), .002)
    rows = [z + q * tall for q in (-.30, .30)]
    leaf.heads([(e - long * q, w + .0045, k) for q in ((.86, .50) if leaf.close else (.7,)) for k in rows], .0065)
    if leaf.close:
        fix.heads([(p + lean * .62, w + .0025, k) for k in rows], .0055)


def _nose(a, z, e, tall, r, n):
    """The free end of a blade, its corners round: from (e, z + tall/2) round to (e, z - tall/2)."""
    t = tall / 2
    return [(e, z + t), *arc(a + r, z + t - r, r, 90, 180, n + 1), *arc(a + r, z - t + r, r, 180, 270, n + 1), (e, z - t)]


def strap_hinge(leaf: Face, fix: Face, y1, side, face, post, pin, z, mat="alu", tall=.076):
    """A rear leaf's hinge: a wide blade on the leaf (its face at ``w = face``), bent round the post to a barrel beside the body. ``post`` = where the post's rear face lies, ``pin`` = (u, w)."""
    u, w, t = *pin, .008
    blade = [(y1 - .225, face), (y1 - .222, face + .005), (y1 - .19, face + t), (y1 - .02, face + t), (u - .020, w + .004), (u - .004, w + .0135), (u + .010, w + .010), (u + .012, w - .006), (u - .004, w - .008), (y1 - .004, face)]
    if not leaf.close:
        blade = [blade[k] for k in (0, 2, 3, 5, 7, 8, 9)]
    leaf.upright("BOX HINGE", mat, blade, z - tall / 2, z + tall / 2)
    knuckles(leaf, fix, "BOX HINGE", mat, pin, z, tall + (.056 if leaf.close else .040), .0135)
    fix.upright("BOX HINGE", mat, [(side - .001, post - .085), (side + .006, post - .082), (side + .007, w - .020), (u + .006, w - .004), (u - .004, w + .002), (side - .001, w - .012)] if leaf.close else
                [(side - .001, post - .085), (side + .007, post - .085), (side + .007, w), (side - .001, w)], z - tall / 2 - .026, z - tall / 2 - .002)
    if leaf.close:
        fix.upright("BOX HINGE", mat, [(side - .001, post - .085), (side + .006, post - .082), (side + .007, w - .020), (u + .006, w - .004), (u - .004, w + .002), (side - .001, w - .012)], z + tall / 2 + .002, z + tall / 2 + .026)
        for q in (-.022, 0, .022):                                           # the blade is an extrusion: ribs along it
            leaf.along("BOX HINGE", mat, [(face + t - .001, z + q - .003), (face + t + .0018, z + q - .002), (face + t + .0018, z + q + .002), (face + t - .001, z + q + .003)], y1 - .175, y1 - .03)
    leaf.heads([(y1 - q, face + t, z + s) for q in ((.055, .115, .175) if leaf.close else (.08, .17)) for s in ((-.028, .028) if leaf.close else (0,))], .0068 if leaf.close else .010, "steel")


# --------------------------------------------------------------------------------------------- locks
def lock_bar(leaf: Face, fix: Face, u, face, z0, z1, hand, mat="galv", keep=0.0, guides=(.30, .52, .78), way=1):
    """A bar on a leaf from below its lower edge to above its upper one: bearings, guides, a cam at each end in its keeper on the frame, the handle folded into its catch. ``keep`` = where the
    frame's face lies under the keepers (``w``)."""
    w, H = face + .027, z1 - z0
    leaf.rod("LOCK BAR", mat, [(u, w, z0 - .036), (u, w, z1 + .036)], BAR, 12, 6)
    for z in (z0 + .062, z1 - .062):
        bearing(leaf, u, face, w, z, .075, mat, 4)
    for q in guides if not leaf.few else guides[1:2]:
        if abs(z0 + q * H - hand) > .09:
            bearing(leaf, u, face, w, z0 + q * H, .038, mat, 2)
    for z in (z0 - .024, z1 + .024):
        cam(leaf, fix, u, w, z, keep, mat, way)
    handle(leaf, u, face, w, hand, mat, way)


def bearing(leaf: Face, u, face, w, z, tall, mat, holes):
    """What a lock bar turns in: a plate with a saddle over the bar, bolted to the leaf."""
    r, k = BAR + .0045, leaf.n(6, 3)
    saddle = [(u + .047, face), (u + .047, face + .004), (u + r + .006, face + .004), (u + r, face + .010), *arc(u, w, r, 0, 180, k), (u - r, face + .010), (u - r - .006, face + .004), (u - .047, face + .004), (u - .047, face)]
    if not leaf.close:
        saddle = [(u + .042, face), (u + r, face + .006), *arc(u, w, r, 20, 160, k), (u - r, face + .006), (u - .042, face)]
    leaf.upright("LOCK GUIDE", mat, saddle, z - tall / 2, z + tall / 2)
    up = (0,) if holes == 2 else (-.024, .024)
    if leaf.close:
        leaf.heads([(u + s * .035, face + .004, z + q) for s in (1, -1) for q in up], .0072, "steel", "bolt")


def cam(leaf: Face, fix: Face, u, w, z, keep, mat, way=1):
    """The forked nose at the bar's end, and the keeper on the frame it grips: a darker casting."""
    cast = "bar_cast" if mat == "bar_zinc" else mat
    s, t = way, .016 if leaf.close else .020
    p = u + s * .046                                                          # the keeper's bolt
    nose = [(u - s * .018, w - .004), (u - s * .012, w + .014), (u + s * .010, w + .017), (u + s * .052, w + .012), (u + s * .066, w + .002), (u + s * .064, w - .006), (p + s * .008, w - .003), (p, w + .003), (p - s * .010, w - .004), (u + s * .022, w - .016), (u - s * .008, w - .016)]
    if leaf.close:
        leaf.upright("LOCK CAM", mat, nose, z - t / 2, z + t / 2)
        fix.flat("LOCK KEEPER", cast, rect(p - KEEPER[0] / 2, z - KEEPER[1] / 2, p + KEEPER[0] / 2, z + KEEPER[1] / 2, .010, 3), keep, keep + .005, bevel=.001)
        for q in (-1, 1):                                                    # two ears and the bolt between them
            fix.upright("LOCK KEEPER", cast, [(p - .026, keep + .004), (p - .017, w + .006), (p - .008, w + .012), (p + .008, w + .012), (p + .017, w + .006), (p + .026, keep + .004)], *sorted((z + q * .012, z + q * .019)))
        fix.rod("LOCK KEEPER", mat, [(p, w - .002, z - .019), (p, w - .002, z + .019)], .0065, 8)
        fix.heads([(p + q * .050, keep + .005, z) for q in (-1, 1)], .0085, "steel", "bolt")
    else:
        leaf.box("LOCK CAM", mat, (u - s * .016, u + s * .060), (w - .014, w + .014), (z - t / 2, z + t / 2))
        fix.box("LOCK KEEPER", cast, (p - KEEPER[0] / 2, p + KEEPER[0] / 2), (keep, keep + .006), (z - KEEPER[1] / 2, z + KEEPER[1] / 2))
        fix.box("LOCK KEEPER", cast, (p - .018, p + .018), (keep + .004, w + .008), (z - .022, z + .022))


def handle(leaf: Face, u, face, w, z, mat, way=1):
    """It hangs in a hub on the bar, folds down against the leaf and lies in a catch one can lock."""
    s = way
    leaf.box("LOCK HANDLE", mat, (u - s * .024, u + s * .026), (w - .019, w + .021), (z - .024, z + .024), .006, 2)
    a = w + .006
    leaf.flat("LOCK HANDLE", mat, [(u + s * .010, z - .013), (u + s * .070, z - .0145), (u + s * .245, z - .011), (u + s * .245, z + .011), (u + s * .070, z + .0145), (u + s * .010, z + .013)], a, a + .010, bevel=.0025)
    grip = [(u + s * .235, a + .005, z), (u + s * .245, a + .005, z), (u + s * .355, a + .005, z), (u + s * .365, a + .005, z)]
    if leaf.close:
        leaf.rod("LOCK HANDLE", "black", grip, (.013, .0175, .0165, .011), 12)
        for q in np.arange(.258, .345, .014):
            leaf.rod("LOCK HANDLE", "black", [(u + s * q, a + .005, z), (u + s * (q + .006), a + .005, z)], .0188, 12)
        leaf.rod("LOCK HANDLE", "steel", [(u, w - .010, z + .024), (u, w - .010, z + .029)], .009, 8)
    else:
        leaf.box("LOCK HANDLE", "black", (u + s * .240, u + s * .365), (a - .009, a + .019), (z - .016, z + .016))
    c = u + s * .205                                                          # the catch
    out = a + .024
    leaf.along("HANDLE CATCH", mat, [(face, z - .034), (out, z - .034), (out + .003, z - .010), (out - .003, z - .008), (out - .006, z - .026), (face, z - .024)] if leaf.close else [(face, z - .036), (out, z - .036), (out, z - .012), (face, z - .020)], c - .017, c + .017)
    if leaf.close:
        leaf.flat("HANDLE CATCH", mat, rect(c - .024, z - .049, c + .024, z + .049, .008, 2), face, face + .004, bevel=.001)
        leaf.along("HANDLE CATCH", mat, [(face + .003, z + .018), (out - .002, z + .018), (out - .002, z + .024), (face + .003, z + .026)], c - .013, c + .013)      # the hasp that falls over it, its eye
        leaf.flat("HANDLE CATCH", mat, rect(c - .010, z + .000, c + .010, z + .024, .006, 2), out - .003, out + .001, (rect(c - .004, z + .004, c + .004, z + .012, .0039, 3),))
        leaf.heads([(c, face + .004, z + q) for q in (-.040, .040)], .0062, "steel", "bolt")
    else:
        leaf.box("HANDLE CATCH", mat, (c - .022, c + .022), (face, face + .005), (z - .046, z + .046))


def pan(leaf: Face, u, z, w, wide=PAN[0], tall=PAN[1], out=0.0, mat="stainless", deep=.029):
    """A handle that folds into a pan in the leaf (``pan_hole`` = its cut-out): rim, pan, the bar that goes through it, the handle with its grip, its lock. ``u`` = the pan's edge at the leaf's
    free side; ``out`` 0 … 1 = the handle folded out."""
    n = leaf.n(5, 2, 1)
    e, z0, z1 = u + wide, z - tall / 2, z + tall / 2
    leaf.ring("DOOR BOWL", mat, u, e, z0, z1, .016, w - .001, w + .0028, .024, n, bevel=.001)
    k = .006 if leaf.few else .0145                                          # (without its walls the pan's bottom reaches into the leaf)
    if not leaf.few:
        leaf.ring("DOOR BOWL", mat, u + .012, e - .012, z0 + .012, z1 - .012, .004, w - deep, w + .001, .014, n)
    leaf.flat("DOOR BOWL", mat, rect(u + k, z0 + k, e - k, z1 - k, .012, 1), w - deep - .002, w - deep)
    p = u + .052 if wide > .26 else u + .040                                  # the bar
    if not leaf.few:
        leaf.rod("DOOR BOWL", "galv", [(p, w - .018, z0 + .012), (p, w - .018, z1 - .012)], .008, 10, 5)
    leaf.box("DOOR CATCH", "galv", (p - .016, p + .018), (w - deep, w - .004), (z - .019, z + .019), .005, 2)
    long, h = e - .034 - p, z + .004
    tip = (p + long * math.cos(.9 * out), w - .012 + long * math.sin(.9 * out))
    at = lambda q, dz=0.0: (p + (tip[0] - p) * q, w - .012 + (tip[1] - w + .012) * q, h + dz)                                              # noqa: E731
    leaf.rod("DOOR CATCH", mat, [at(.02), at(.50)], .0095, 8, 4)
    leaf.rod("DOOR CATCH", "black", [at(.44), at(.48), at(.95), at(1.0)] if leaf.close else [at(.44), at(1.0)], (.012, .0165, .0165, .010) if leaf.close else .0165, 12, 5)
    if leaf.few or wide < .2:
        return
    q = p + long * .30                                                        # the lock over it: a lever that lies on the handle, its cylinder
    leaf.box("DOOR CATCH", "black", (q - .017, q + .017), (w - .012, w + .003), (h + .012, h + .046), .004, 2)
    leaf.rod("DOOR CATCH", "chrome" if leaf.close else mat, [(q, w - .002, h + .031), (q, w + .006, h + .031)], .0085, 12, 5)
    if leaf.close:
        leaf.box("DOOR CATCH", "dark", (q - .0012, q + .0012), (w + .005, w + .0064), (h + .026, h + .036), 0, 0)
        leaf.heads([(a, w + .0028, c) for a in np.linspace(u + .030, e - .030, 3) for c in (z0 + .0075, z1 - .0075)] + [(a, w + .0028, z) for a in (u + .0075, e - .0075)], .0042)


def pan_hole(u, z, wide=PAN[0], tall=PAN[1]):
    return rect(u + .010, z - tall / 2 + .010, u + wide - .010, z + tall / 2 - .010, .016, 2)


def bolt_ends(leaf: Face, fix: Face, u, z0, z1, w):
    """Where the bar inside a leaf comes out at its upper and lower edge: a cam in its recess, and the keeper on the frame."""
    if leaf.few:
        return
    for z, s in ((z0, 1), (z1, -1)):
        a, c = sorted((z + s * .012, z + s * .036))
        leaf.box("DOOR CATCH", "stainless", (u - .0305, u + .0305), (w - .010, w + .0022), (a, c), .003)
        if leaf.close:
            leaf.box("DOOR CATCH", "dark", (u - .024, u + .024), (w - .001, w + .0027), (a + .005, c - .005), 0, 0)
        leaf.box("DOOR CATCH", "galv", (u - .010, u + .018), (w - .008, w + .0055), tuple(sorted((z + s * .026, z - s * .020))), .003)
        fix.box("DOOR KEEPER", "stainless", (u - .040, u + .040), (w - .004, w + .0045), tuple(sorted((z - s * .010, z - s * .032))), .003)
        if leaf.close:
            fix.heads([(u + q, w + .0045, z - s * .021) for q in (-.030, .030)], .0045)


def paddle(leaf: Face, u, z, w, wide=.112, tall=.086, name="FLAP CATCH"):
    """A latch one presses: a dish, the paddle in it, the key's cylinder. ``u``, ``z`` = its middle."""
    n = leaf.n(4, 1)
    leaf.flat(name, "stainless", rect(u - wide / 2, z - tall / 2, u + wide / 2, z + tall / 2, .014, n), w - .001, w + .003, (rect(u - wide / 2 + .012, z - tall / 2 + .012, u + wide / 2 - .012, z + tall / 2 - .012, .008, n),) if not leaf.few else (), bevel=.001)
    leaf.box(name, "dark" if leaf.close else "black", (u - wide / 2 + .011, u + wide / 2 - .011), (w - .012 if not leaf.few else w, w - .002 if leaf.close else w + .005), (z - tall / 2 + .011, z + tall / 2 - .011), 0, 0)
    if leaf.close:
        leaf.along(name, "black", [(w - .006, z + tall * .22), (w + .001, z + tall * .22), (w + .0055, z - tall * .22), (w + .0035, z - tall * .28), (w - .006, z - tall * .12)], u - wide * .30, u + wide * .30)
        leaf.rod(name, "chrome", [(u + wide * .28, w - .002, z + tall * .20), (u + wide * .28, w + .004, z + tall * .20)], .0065, 10)
        leaf.heads([(u + q * (wide / 2 - .006), w + .003, z + s * (tall / 2 - .006)) for q in (-1, 1) for s in (-1, 1)], .0035)


# --------------------------------------------------------------------------------------------- what holds things open
def gas_spring(b, foot, head, out=(0, 0), r=.011):
    """A gas spring between two brackets, from ``foot`` (on the body) to ``head`` (on the flap), points (d, y, z): the cylinder below, its rod, a ball in a socket at each end."""
    P, Q = np.asarray(foot, float), np.asarray(head, float)
    long = np.linalg.norm(Q - P)
    if long < .04:
        return
    at = lambda q: tuple(P + (Q - P) * q)                                                                                                   # noqa: E731
    f = Face(b)
    f.rod("GAS STRUT", "black", [at(.04), at(.56)], r, 12, 5)
    f.rod("GAS STRUT", "chrome" if f.close else "stainless", [at(.55), at(.97)], r * .46, 8, 4)
    if f.close:
        f.rod("GAS STRUT", "steel", [at(.55), at(.565)], r * 1.04, 12)
        for q, s in ((at(0), 1), (at(1), -1)):
            a = tuple(np.asarray(q) + (Q - P) / long * s * .030)
            f.rod("GAS STRUT", "black", [q, a], .0085, 8)
            f.rod("GAS STRUT", "steel", [(q[0] - .016, q[1], q[2]), (q[0] + .012, q[1], q[2])], .0055, 8)


def holder(fix: Face, u, z, w, out=1.0, reach=.060, name="DOOR HOLDER"):
    """What catches an open leaf: a bent rod with a rubber foot on its plate. ``out`` 0: turned down, it lies along the side for the road."""
    fix.box(name, "galv", (u - .038, u + .038), (w - .004, w + .004), (z - .0225, z + .0225), .003)
    if out:
        fix.rod(name, "galv", [(u - .020, w + .002, z), (u - .020, w + reach * .7, z), (u + .030, w + reach * .8, z)] if fix.close else [(u - .020, w + .002, z), (u + .030, w + reach * .8, z)], .0065, 8, 4)
        foot = [(u + .026, w + reach * .79, z), (u + .052, w + reach * .82, z)]
    else:
        y = w + .0105
        fix.rod(name, "galv", [(u - .020, y, z), (u - .020 - reach * .7, y, z), (u - .020 - reach * .8, y, z + .050)] if fix.close else [(u - .020, y, z), (u - .020 - reach * .8, y, z + .050)], .0065, 8, 4)
        foot = [(u - .020 - reach * .79, y, z + .046), (u - .020 - reach * .82, y, z + .072)]
    if fix.close:
        fix.rod(name, "rubber", foot, .010, 10)
        fix.heads([(u + q, w + .004, z + .012) for q in (-.030, .006)] + [(u + .030, w + .004, z - .012)], .005, "steel", "bolt")


def grab(fix: Face, u, w, z0, z1, out=1.0, name="GRAB HANDLE", mat="stainless"):
    """A bar to pull oneself up by, on two feet. ``out`` 0: folded, it lies flat beside its feet for the road."""
    o, at = .048, (lambda q: (u, w + q)) if out else (lambda q: (u - q, w + min(q, .016)))
    q0 = 0 if fix.close else -.028
    pts = [(*at(q), z) for q, z in ([(q0, z0), (o * .7, z0 + .006), (o, z0 + .030), (o, z1 - .030), (o * .7, z1 - .006), (q0, z1)] if fix.close else [(q0, z0), (o, z0 + .02), (o, z1 - .02), (q0, z1)])]
    fix.rod(name, mat, pts, .0115, 12, 5)
    if fix.close:
        for z, s in ((z0, -1), (z1, 1)):
            fix.flat(name, mat, rect(u - .018, min(z - .018, z + s * .040), u + .018, max(z + .018, z + s * .040) if s > 0 else z + .018, .016, 4), w - .001, w + .005, bevel=.001)
            fix.heads([(u, w + .005, z + s * .027)], .0055)


# --------------------------------------------------------------------------------------------- buffers, lashing
def buffer(fix: Face, u, z, w, wide=.10, tall=.12, deep=.070, name="RUBBER BUFFER"):
    """A block of rubber on a steel plate, its two bolts sunk in."""
    fix.box(name, "chassis", (u - wide / 2 - .008, u + wide / 2 + .008), (w - .004, w + .006), (z - tall / 2 - .006, z + tall / 2 + .006), .003)
    fix.box(name, "rubber", (u - wide / 2, u + wide / 2), (w + .004, w + deep), (z - tall / 2, z + tall / 2), .016, 3 if fix.close else 0 if fix.few else 1)
    if fix.close:
        for q in (-.25, .25):
            fix.rod(name, "dark", [(u, w + deep - .004, z + q * tall), (u, w + deep + .0008, z + q * tall)], .013, 12)
            fix.heads([(u, w + deep + .0006, z + q * tall)], .008, "steel", "bolt")


def lashing(fix: Face, places, z):
    """Lashing points let into a floor at (d, y): a plate with a pan, its ring lying in it."""
    b, f = fix.b, fix
    for d, y in places:
        if not f.close:
            b.box("LASHING POINT", "galv", (d - .050, d + .050), (y - .048, y + .048), (z + .001, z + .006), 0, both=True, seg=0)
            if f.few:
                continue
            b.box("LASHING POINT", "dark", (d - .030, d + .030), (y - .030, y + .030), (z + .005, z + .0075), 0, both=True, seg=0)
            b.rod("LASHING RING", "steel", [(d - .026, y - .006, z + .011), (d, y + .024, z + .012), (d + .026, y - .006, z + .011)], .005, 4, both=True)
            continue
        hole = [(-d + u, y + w) for u, w in rect(-.029, -.032, .029, .032, .012, 4)]
        b.put(plate("LASHING POINT", "galv", [(-d + u, y + w) for u, w in rect(-.0475, -.0505, .0475, .0505, .010, 3)], TOP, z + .0005, z + .005, .001, "body", (hole,)), both=True)
        b.box("LASHING POINT", "dark", (d - .029, d + .029), (y - .032, y + .032), (z + .0006, z + .0016), 0, both=True, seg=0)
        a = np.radians(np.linspace(-200, 20, 12))
        b.rod("LASHING RING", "steel", [(d + .021 * math.cos(t), y - .003 - .023 * math.sin(t), z + .0065) for t in a], .0045, 8, both=True)
        b.box("LASHING RING", "galv", (d - .024, d + .024), (y - .031, y - .018), (z + .002, z + .011), .003, both=True)
        f.b.put(heads("SCREW HEADS", "steel", [(-d + p * .036, y + q * .039, z + .005) for p in (-1, 1) for q in (-1, 1)], (0, 0, 1), .0065), both=True)


def fan(b, d, y, z, r, way=1, guard=True, mat="black", blades=7):
    """A fan in its shroud, looking to the rear (``way`` 1) or to the front (-1), its front at ``d``: blades, hub, a guard of wires."""
    if not b.v.close:
        b.rod("FAN", "dark", [(d - way * .012, y, z), (d, y, z)], r, 12)
        b.rod("FAN", "grey", [(d - way * .004, y, z), (d + way * .004, y, z)], r * .30, 6)
        return
    b.rod("FAN", "dark", [(d - way * .034, y, z), (d - way * .030, y, z)], r, 28)
    t = np.linspace(0, 2 * math.pi, 33)
    ring = lambda q, w, o: b.put(tube_ring("FAN", mat, -d - way * o, y, z, q, w))                                                          # noqa: E731
    ring(r + .004, .0055, 0)
    for k in range(blades):
        a = 2 * math.pi * k / blades
        P = []
        for q, turn in ((.26, .55), (.95, .30)):
            for s in (-1, 1):
                g = a + s * turn * .55 + (q - .26) * .35
                P.append((-d + way * (.018 + s * .009), y + r * q * math.cos(g), z + r * q * math.sin(g)))
        V = np.array(P + [(x + .0012, u, w) for x, u, w in P])
        T = np.array([(0, 1, 3), (0, 3, 2), (4, 7, 5), (4, 6, 7), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)])
        if np.einsum("ij,ij->i", V[T[:, 0]] - V.mean(0), np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])).sum() < 0:
            T = T[:, ::-1]
        b.put(part("FAN", "grey", V, T, 30))
    b.rod("FAN", mat, [(d - way * .030, y, z), (d - way * .006, y, z), (d - way * .001, y, z)], (r * .27, r * .27, r * .18), 18)
    if guard:
        for q in np.linspace(.32, .86, 5):
            ring(r * q, .0016, .003)
        for a in t[:-1:4]:
            b.rod("FAN", mat, [(d + way * .004, y + r * .18 * math.cos(a), z + r * .18 * math.sin(a)), (d + way * .004, y + (r + .004) * math.cos(a), z + (r + .004) * math.sin(a))], .0018, 4)


def tube_ring(name, mat, x, y, z, r, w, n=32):
    """A ring of round wire that looks along x."""
    return tube(name, mat, [(x, y + r * math.cos(t), z + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)], w, 5, closed=True)
