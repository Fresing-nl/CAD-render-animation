"""A digger's arm (task 0891a; its shapes and the 22 t's own pins 0908b): a boom in one or two pieces, an offset beside it, the stick, and the bucket
on its two links.

Drawn with everything lying forward in one line. Angles: the boom above level, the stick against the boom (0 = straight on, down is minus), the
tool against the stick. The bucket's cylinder pushes a rocker, a bar takes the rocker to the bucket: both are worked out from the bucket's angle.

Every number at scale 1 is a real 22 t machine's, read off its maker's side view (pins to 10 mm): a boom of 5.70 m between its pins, a stick of 2.88 m.
"""
from __future__ import annotations

import copy

from .. import excavator_kit as X
from ..excavator_kit import BOTH, K, box, drawn, ear, few, pick, tube
from ..kit import Model
from ..machines import bent
from ._kit import SIDE, Arm, Bench, Field, Move, Node, Number, Option, Put, Ram, Rig, Shape, angle_xz, hose, linked, math, np, pinned, plate, rbox, rounded  # noqa: F401

# the boom of one piece, from its foot's pin (0, 0) to the stick's (5.70, 0): the outer line above and below
TOP = [(.03, .175), (.193, .335), (.625, .650), (.913, .843), (1.104, .976), (1.392, 1.150), (1.587, 1.235), (1.784, 1.297), (2.082, 1.345), (2.383, 1.345), (2.585, 1.312), (2.79, 1.247), (3.201, 1.096), (3.612, .943), (4.126, .755), (4.640, .560), (5.19, .347)]
LOW = [(.09, -.075), (.215, .015), (.655, .200), (1.046, .356), (1.535, .537), (1.811, .605), (2.029, .635), (2.229, .640), (2.431, .621), (2.634, .580), (2.838, .530), (3.245, .440), (3.652, .352), (4.160, .238), (4.669, .118), (5.129, -.010), (5.19, -.028)]
NOSE = [(5.10, -.002), (5.283, -.062), (5.60, -.092), (5.700, -.104), (5.778, -.070), (5.806, .0), (5.770, .078), (5.640, .135), (5.38, .279), (5.185, .348), (5.10, .381)]
RAISE, FOOT = (2.253, 1.033), (.567, -.420)                          # the boom's cylinders: on the boom; on the machine, from the foot's pin
STICK_RAM = (3.17, 1.259)                                            # the stick's cylinder on the boom
# the stick from the boom's pin (0, 0) to the tool's (2.881, 0): its line on the cylinder's side and on the other one, from the tail
BACK = [(-.70, .573), (-.52, .630), (-.364, .652), (-.10, .610), (.212, .546), (.739, .446), (1.709, .282), (2.108, .212), (2.31, .180), (2.611, .134), (2.80, .108)]
FACE = [(-.60, .128), (-.42, .055), (-.25, -.050), (-.12, -.128), (.02, -.152), (.25, -.142), (.756, -.115), (1.57, -.112), (2.073, -.099), (2.744, -.088), (2.80, -.086)]
TAIL = [(-.42, .055), (-.60, .128), (-.846, .245), (-.925, .310), (-.918, .385), (-.862, .440), (-.70, .573), (-.52, .630), (-.42, .645)]
STICK_EAR, CURL_RAM = (-.836, .335), (.341, .643)                    # the stick cylinder's rod on the tail; the bucket cylinder on the stick
LONG = 2.881


def scale(v) -> float:
    """1 = a machine of 22 t: a boom of 5.70 m."""
    return dict(v.n).get("boom", 5.7) / 5.7


def work(v):
    bad, B = [], 5.7 * scale(v)
    lo, hi = round(.34 * B, 1), round(.62 * B, 1)
    stick = v.stick
    if stick is None:
        stick = round(.51 * B, 1)
    elif not lo - 1e-6 <= stick <= hi + 1e-6:
        bad.append((f"To this boom goes a stick of {lo:g} to {hi:g} m, not {stick:g} m", ("stick",)))
        stick = min(hi, max(lo, stick))
    if v.offset == "yes" and B > 5.0:
        bad.append(("A boom that swings beside the machine is made for diggers up to 10 t", ("offset",)))
    return {"stick": stick}, bad


def bits(s) -> dict:
    """The bucket's linkage, metres at scale 1: from the stick's end pin. ``arm`` = where the rocker's end is drawn, straight above its pin."""
    k = max(s, .30)
    return {"rocker": (-.44 * k, .043 * k), "arm": (-.44 * k, .650 * k), "ear": (.02 * k, .47 * k), "bar": .583 * k}


def along(L, s):
    """How far on a place of the 22 t's stick is on one ``L`` long: its tail and its tip keep their size, the straight piece between stretches."""
    a, b = .74, 2.10
    k = (L / s - (LONG - b) - a) / (b - a)
    return lambda x: s * (x if x <= a else a + (x - a) * k if x <= b else L / s - (LONG - x))


def rig(v, base) -> Rig:
    n = dict(v.n)
    s, (x, y, z), S = scale(v), v.arm, v.stick
    two, off = v.pieces == "2", v.offset == "yes" and s < .88
    B = 5.7 * s * (.70 if off else 1.0)                               # (with an offset piece the boom is shorter: a front piece comes after it)
    h = .62 * s
    nodes = [Node("boom", "Boom", base, (x, y, z), "y", lambda p, at: p["raise"])]
    puts, last, x1 = [], "boom", x
    w = round(n.get("boom_wide", .39 * s), 3)
    crook = .39 * B                                                   # the boom's highest point is this far on
    up = .16 * B if two else 1.347 * s - .5 * h
    at1 = lambda q: (x + q[0] * B / 5.7, z + q[1] * s)               # noqa: E731    a place of the one-piece boom
    r1, r2, r3 = .0775 * s, .0825 * s, .070 * s                       # half the barrels: the boom's, the stick's, the bucket's
    yb = n.get("ram_side", .28 * s + r1 * 1.2)                # beside the boom, outside the plates that hold it
    if two:
        f = .46 * B
        puts.append(Put("digger_boom", {"long": round(f, 3), "high": round(h, 3), "wide": w, "part": 0, "bend": round(up, 3)}, "boom", (x, y, z), "arm"))
        nodes.append(Node("boom_2", "Boom, front piece", "boom", (x + f, y, z + up), "y", lambda p, at: p["knee"]))
        puts.append(Put("digger_boom", {"long": round(B - f, 3), "high": round(h, 3), "wide": round(w * .92, 3), "part": 1, "bend": round(up, 3)}, "boom_2", (x + f, y, z + up), "arm"))
        last = "boom_2"
    else:
        puts.append(Put("digger_boom", {"long": round(B, 3), "high": round(h, 3), "wide": w, "part": 2, "bend": 0.0}, "boom", (x, y, z), "arm"))
        puts.append(Put("boom_pipes", {"long": round(B, 3), "high": round(h, 3), "wide": w}, "boom", (x, y, z), "arm"))
    x1 = x + B
    if off:                                                           # a piece that swings sideways, one after it that swings back
        q, F, p1 = .24 * B, .42 * B, x1 + .14 * s
        p2, hh, ww = p1 + q, round(h * .55, 3), round(w * .7, 3)
        nodes += [Node("offset", "Offset", last, (p1, y, z), "z", lambda p, at: p["offset"]), Node("offset_2", "Offset, front pin", "offset", (p2, y, z), "z", lambda p, at: -p["offset"])]
        puts += [Put("swing_link", {"long": round(q, 3), "high": hh, "wide": ww, "r": round(.05 * s, 3)}, "offset", (p1, y, z), "arm"), Put("swing_fork", {"long": round(.14 * s, 3), "high": hh, "wide": ww, "r": round(.05 * s, 3)}, last, (x1, y, z), "arm"),
                 Put("offset_beam", {"long": round(F, 3), "high": hh, "wide": ww, "bend": round(w * .72, 3)}, "offset_2", (p2, y, z), "arm")]
        x1, last = p2 + F, "offset_2"
    nodes.append(Node("stick", "Stick", last, (x1, y, z), "y", lambda p, at: p["stick"]))
    ws = round(w * .72 if off or two else w - 2 * .043 * s, 3)
    puts.append(Put("digger_stick", {"long": round(S, 3), "high": round(.52 * s, 3), "wide": ws, "bend": round(.62 * s, 3)}, "stick", (x1, y, z), "arm"))
    puts.append(Put("stick_lines", {"long": round(S, 3), "wide": ws, "bend": round(.62 * s, 3)}, "stick", (x1, y, z), "arm"))
    xe, on = x1 + S, along(S, s)
    k = bits(s)
    P = lambda q: (xe + q[0], y, z + q[1])                            # noqa: E731
    nodes.append(Node("bucket", "Tool", "stick", (xe, y, z), "y", lambda p, at: p["curl"]))
    nodes.append(Node("rocker", "Rocker", "stick", P(k["rocker"]), "y", lambda p, at: linked(P(k["rocker"]), P(k["arm"]), at("bucket", P(k["ear"]), "stick"), k["bar"], 1)))
    nodes.append(Node("bar", "Link", "rocker", P(k["arm"]), "y", lambda p, at: angle_xz(at("bucket", P(k["ear"]), "rocker") - np.array(P(k["arm"])))))
    puts += [Put("rocker", {"long": round(k["arm"][1] - k["rocker"][1], 4), "wide": round(ws + .010 * s, 3), "r": round(.060 * s, 3)}, "rocker", P(k["rocker"]), "arm"),
             Put("link_bar", {"long": round(k["bar"], 4), "wide": round(ws + .080 * s, 3), "r": round(.060 * s, 3)}, "bar", P(k["arm"]), "arm")]
    rams = []
    low = (x + FOOT[0] * s, z + FOOT[1] * s)
    puts.append(Put("ram_feet", {"wide": round(2 * yb, 3), "r": round(r1, 4), "high": round(max(low[1] - v.floor, .02), 3)}, base, (low[0], y, low[1]), "arm"))
    if two:
        for q, t in ((1, "left"), (-1, "right")):
            rams.append(Ram(f"raise_{t}", f"Boom cylinder, {t}", (base, (low[0], y + q * yb, low[1])), ("boom", (x + .32 * B, y + q * yb, z + .60 * up)), r1))
        knee = ("boom", (x + .12 * B, y, z + up * .35 + 1.0 * h)), ("boom_2", (x + .48 * B, y, z + up + 1.45 * h))
        rams.append(Ram("knee", "Cylinder of the front piece", *knee, r1))
        puts += [Put("boom_ears", {"r": round(r1, 4), "high": round(d, 3)}, *at_, "arm") for at_, d in zip(knee, (.72 * h, 1.12 * h))]
        stick_foot = ("boom_2", (x + .60 * B, y, z + up + h * .77))
        across = [("boom", x + .32 * B, z + .60 * up)]
        puts.append(Put("boom_ears", {"r": round(r2, 4), "high": round(.36 / .62 * h, 3)}, *stick_foot, "arm"))
    else:
        px, pz = at1(RAISE)
        for q, t in ((1, "left"), (-1, "right")):
            rams.append(Ram(f"raise_{t}", f"Boom cylinder, {t}", (base, (low[0], y + q * yb, low[1])), ("boom", (px, y + q * yb, pz)), r1, (0.0, -1.0 if "boom_wide" in n else 1.0, 0.0)))      # (its pipe on the side one sees)
        across = [("boom", px, pz)]
        fx, fz = at1(STICK_RAM)
        stick_foot = ("boom", (fx, y, fz))                            # (its ears are drawn with the boom)
    for nm, px, pz in across:
        puts.append(Put("cross_pin", {"wide": round(2 * yb + 2.2 * r1, 3), "r": round(.05 * s, 3)}, nm, (px, y, pz), "arm"))
    if off:
        stick_foot = ("offset_2", (p2 + .12 * s, y, z + .42 * s))
        puts.append(Put("boom_ears", {"r": round(r2, 4), "high": round(.24 * s, 3)}, *stick_foot, "arm"))
        lx, lz = x + .72 * B, z + (.40 if two else 0) * up + (0 if two else .60 * s)
        puts.append(Put("side_lug", {"long": round(.19 * s, 3), "r": round(.05 * s, 4)}, "boom", (lx, y - w * .5 - .19 * s, lz), "arm"))
        rams.append(Ram("offset", "Offset cylinder", ("boom", (lx, y - w * .5 - .19 * s, lz)), ("offset", (p1 + .25 * q, y - w * .35 - .33 * s, z)), .05 * s, (0.0, 0.0, 1.0)))
    tail = (x1 + STICK_EAR[0] * s, y, z + STICK_EAR[1] * s)
    rams.append(Ram("stick", "Stick cylinder", stick_foot, ("stick", tail), r2))
    rams.append(Ram("curl", "Bucket cylinder", ("stick", (x1 + CURL_RAM[0] * s, y, z + CURL_RAM[1] * s)), ("rocker", P(k["arm"])), r3))
    lines, deep = [], "boom_wide" in n
    for j, (q, a) in enumerate(((1, .15), (-1, .15), (1, .10), (-1, .10))[:4 if s > .8 and not two and not off else 2]):
        foot = ("boom", (x + .16 * B, y + q * w * .42, z + .066 * B + h * .42 + .06)) if two else ("boom", (*(c := at1((.47, .562))), )[0:1] + (y + q * a * s, c[1] + .034 * s))
        # (behind the boom's foot from the block between the plates; on a machine without them from the deck beside the foot)
        start = (base, (x - (.32 - .05 * (j > 1)) * s, y + q * a * s, z - .16 * s)) if deep else (base, (x - .14 * s - min(.08, .4 * max(s - 1, 0)), y + q * (a - .05) * s, z + .24 * s + .13))
        lines.append(hose(f"boom_hose_{j + 1}", "Hose to the boom", base, start, (-.24, 0, 1) if deep else (.15, 0, 1), foot, (-1, 0, .1) if two else (-1, 0, -.60) if deep else (-1, 0, .22), .020 * max(s, .5), 1.05))
        ya = (w / 2 + (.035 if j < 2 else .078) * s) if not off else ws / 2 + .10 * s
        lines.append(hose(f"stick_hose_{j + 1}", "Hose to the stick", last, (last, (x1 - (.62 if j < 2 else .54) * s, y + q * ya, z + (.155 if j < 2 else .10) * s)), (1, 0, .35 if j < 2 else -.35), ("stick", (x1 + (.44 if j < 2 else .54) * s, y + q * (ws / 2 + (.045 if j < 2 else .085) * s), z + (.26 if j < 2 else .20) * s)), (-.25, 0, 1), (.0195 if j < 2 else .014) * max(s, .5), 1.08 if j < 2 else 1.22))
    if deep:                                                          # to both cylinders of the boom, and to the bucket's
        for c in rams:
            if c.id.startswith("raise") and not two:                  # (under a boom in two pieces they lie too flat for these)
                m_ = 1 if c.a[1][1] > y else -1
                puts += [Put("foot_pipes", {"r": round(r1, 4), "side": m_}, base, c.a[1], "arm")] if s > .5 else []
                for j, (u, t, w_) in enumerate(((3.3, .30, 1.0), (2.2, -.30, 1.0))):
                    end = (base, (c.a[1][0] + 2.2 * r1, c.a[1][1] - m_ * PIPE_IN * r1, c.a[1][2] - (1.70 - .84 * j) * r1))
                    lines.append(on_barrel(hose(f"ram_hose_{c.id}_{j + 1}", "Hose to the boom's cylinder", base, end, (1, 0, -.15), (BARREL, (u * r1, m_ * t * r1, w_ * r1)), (0, 0, 1), .0165 * s, 1.0), c))
            elif c.id == "curl" and not off:
                for q in BOTH:
                    end = ("stick", (x1 + .42 * s, y + q * (ws / 2 - .012 * s + .035 * s), z + .60 * s))
                    lines.append(on_barrel(hose(f"curl_hose_{1 if q > 0 else 2}", "Hose to the bucket's cylinder", "stick", end, (-.2, 0, 1), (BARREL, (1.9 * r3, q * .30 * r3, 1.0 * r3)), (0, q * .5, 1), .0135 * s, 1.12), c))
    moves = [MOVES[0], *([MOVES[1]] if two else []), *([MOVES[2]] if off else []), MOVES[3], MOVES[4]]
    T = lambda q: ("stick", (x1 + q[0] * s, y, z + q[1] * s))         # noqa: E731
    marks = [("boom", (x + crook, y, z + up + h * .5)), (last, (x1, y, z)), ("stick", (xe, y, z)), T((-.92, .34)), T((-.70, .573)), T((-.364, .652)), T((CURL_RAM[0], CURL_RAM[1] + .08)), ("rocker", (P(k["arm"])[0] + .06 * s, y, P(k["arm"])[2] + .06 * s))]
    if two:
        marks += [("boom", (x + .46 * B + .2 * h, y, z + up + .1 * h)), ("boom_2", (x + .46 * B, y, z + up + .42 * h))]
        feels = [("boom", (x + a * B, y + q * yb, z + c * up - .55 * h)) for a, c in ((.10, .2), (.20, .45), (.30, .75), (.44, 1.0)) for q in (1, -1)]
        feels += [("boom", (x + .32 * B, y + q * yb, z + .60 * up - 2.2 * r1)) for q in (1, -1)]
    else:
        feels = [("boom", (at1(a)[0], y + q * yb, at1(a)[1])) for a in LOW[2:13:2] for q in (1, -1)]
        feels += [("boom", (across[0][1], y + q * yb, across[0][2] - 2.2 * r1)) for q in (1, -1)]
    return Rig(moves, nodes, puts, rams, lines, ("bucket", (xe, y, z)), marks, feels)


BARREL, PIPE_IN = "barrel", 1.45                                    # a place on a cylinder's barrel: (along it, across, out where its pipe runs)


def on_barrel(line, c):
    """A hose whose one end sits on the barrel of the cylinder ``c`` and turns with it."""
    A, side, run = np.array(c.a[1], float), np.array(c.axis, float), line.path

    def seen(at):
        def there(node, p, base=""):
            if node != BARREL:
                return at(node, p, base)
            d = at(*c.b, base) - A
            d = d / np.linalg.norm(d, axis=-1, keepdims=True)
            return A + d * p[0] + np.array([0, p[1], 0]) + np.cross(d, side) * p[2]
        return there

    def path(at, p):
        return run(seen(at), p)
    path.measure, path.kept = lambda at: run.measure(seen(at)), run.kept
    line.path = path
    return line


MOVES = (Move("raise", "Boom at", -45.0, 55.0, "°", 1.0, 38.0), Move("knee", "Front piece bent", -40.0, 0.0, "°", 1.0, -35.0), Move("offset", "Arm to the left", -30.0, 50.0, "°", 1.0),
         Move("stick", "Stick bent", -157.0, -34.0, "°", 1.0, -136.0), Move("curl", "Bucket turned", -117.0, 45.0, "°", 1.0, -95.0))


# --------------------------------------------------------------------------------------------- its shapes
def scaled(P, kx, kz=None) -> np.ndarray:
    return np.asarray(P, float) * [kx, kx if kz is None else kz]


def curve(P, step) -> np.ndarray:
    return X.through(P, step)


def straight(top, low, a, b) -> tuple:
    """Both lines cut off at x = ``a`` and ``b``."""
    def cut(P):
        P = np.asarray(P, float)
        z = lambda q: float(np.interp(q, P[:, 0], P[:, 1]))          # noqa: E731
        return np.concatenate([[[a, z(a)]], P[(P[:, 0] > a + 1e-4) & (P[:, 0] < b - 1e-4)], [[b, z(b)]]])
    return cut(top), cut(low)


@drawn
def boom(v):
    """From the pin at 0 to the one at (``long``, 0); ``part`` 2 = in one piece with its crook, 0 / 1 = the lower and the front of two."""
    return boom_one(v) if v.part == 2 else boom_two(v)


def boom_one(v):
    L, w, s = v.long, v.wide, v.high / .62
    kx = L / 5.7
    top, low = curve(scaled(TOP, kx, s), .10 * s), curve(scaled(LOW, kx, s), .10 * s)
    h, t, lip = w / 2, .012 * s, .015 * s
    out = box("BOOM", top, low, w, t, lip, .016 * s)
    A = lambda q: (q[0] * kx, 0, q[1] * s)                            # noqa: E731
    A2 = lambda q: (q[0] * kx, q[1] * s)                              # noqa: E731
    nose = scaled(NOSE, kx, s)
    nose = rounded(nose, [0, .3 * s, .4 * s, .05 * s, .06 * s, .06 * s, .06 * s, .10 * s, .3 * s, .3 * s, 0], pick(5, 3, 1))
    inner = h - .040 * s
    for q in BOTH:                                                    # the cast fork that holds the stick
        out.append(X.slab("BOOM NOSE", "body", nose, SIDE, *sorted((q * inner, q * (h + .003 * s))), .010 * s if X.near() else 0))
    out += X.boss("BOOM BOSS", A((0, 0)), h + min(.022 * s, .024), .148 * s, .0, collar=0)
    if X.near():
        c = A((5.7, 0))
        for q in BOTH:
            out.append(X.turned("BOOM BOSS", "body", [(0, 0), (.104 * s, 0), (.104 * s, .012 * s), (.098 * s, .018 * s), (0, .018 * s)] if q > 0 else [(0, -.018 * s), (.098 * s, -.018 * s), (.104 * s, -.012 * s), (.104 * s, 0), (0, 0)], pick(32, 12, 6)).moved(t=(c[0], q * h, c[2])))
        out += X.pin("BOOM PIN", c, h + .034 * s, .056 * s, 1, 200)
        # where the boom's cylinders push: a plate ring welded on, the tube through both sides
        c = A(RAISE)
        for q in BOTH:
            out.append(X.turned("BOOM RING", "body", [(0, h - lip - .002), (.175 * s, h - lip - .002), (.175 * s, h - lip + .008 * s), (.166 * s, h - lip + .016 * s), (0, h - lip + .016 * s)] if q > 0 else
                                  [(0, -h + lip - .016 * s), (.166 * s, -h + lip - .016 * s), (.175 * s, -h + lip - .008 * s), (.175 * s, -h + lip + .002), (0, -h + lip + .002)], pick(36, 10, 8)).moved(t=c))
        out += X.boss("BOOM BOSS", c, h + .012 * s, .098 * s)
        for q in BOTH:                                                # the welds where thicker plates meet thinner ones, square across the box
            out += X.seam(A2((5.215, .322)), A2((5.122, .022)), q * (h - lip), q, .009 * s)
            out += X.seam(A2((3.49, .965)), A2((3.32, .455)), q * (h - lip), q, .008 * s)
            out += X.seam(A2((1.02, .885)), A2((1.13, .425)), q * (h - lip), q, .008 * s)
            out += X.ring_weld(c, .175 * s, q * (h - lip), q, .013 * s) + X.ring_weld(c, .098 * s, q * (h - lip + .016 * s), q, .010 * s) + X.ring_weld(A((0, 0)), .148 * s, q * h, q, .012 * s)
            if s > .55 and X.K.close():                               # a hand hole over the tube inside, its cover bolted on; the plate that says what it is
                out += X.put(X.cover_plate(.26 * s, .15 * s, .008 * s, .045 * s, screws=(3, 2), d=.014), (A((1.60, .915))[0], q * (h - lip), .895 * s), (0, q, 0), (-math.sin(.42) * 1.0, 0, math.cos(.42)))
        if s > .4 and X.K.close():
            out += greased_boom(kx, s, h, lip, low, top)
        e = [(2.30, 1.335), (2.55, 1.352), (2.90, 1.345), (3.06, 1.352), (3.135, 1.338), (3.20, 1.325), (3.245, 1.270), (3.235, 1.205), (3.205, 1.150), (3.225, 1.080), (3.00, 1.160), (2.72, 1.262), (2.55, 1.305)]
        e = rounded(scaled(e, kx, s), [0, .3 * s, .2 * s, .05 * s, .04 * s, .05 * s, .05 * s, .05 * s, .04 * s, 0, .3 * s, .3 * s, .2 * s], pick(5, 2, 1))
        y0 = .0825 * .9 * s + .004
        out += ear("CYLINDER EAR", e, y0, .028 * s, r=.004 if X.K.close() else 0)
        c = A(STICK_RAM)
        for q in BOTH:
            out.append(X.turned("CYLINDER EAR", "body", [(0, 0), (.080 * s, 0), (.080 * s, .010 * s), (.074 * s, .015 * s), (0, .015 * s)] if q > 0 else [(0, -.015 * s), (.074 * s, -.015 * s), (.080 * s, -.010 * s), (.080 * s, 0), (0, 0)], pick(32, 16, 6)).moved(t=(c[0], q * (y0 + .028 * s), c[2])))
        out += X.pin("CYLINDER PIN", c, y0 + .052 * s, .045 * s, 1, 250)
        for q in BOTH:                                                # lamps' and rails' small lugs: lifting eyes on its top
            e = rounded(scaled([(4.24, .700), (4.46, .620), (4.455, .725), (4.36, .775)], kx, s), [0, 0, .035 * s, .045 * s], 4)
            out += few(X.slab("LIFTING EYE", "body", e, SIDE, q * h * .30 - .010 * s, q * h * .30 + .010 * s, .003, seg=1, holes=[X.circle(*scaled([(4.385, .718)], kx, s)[0], .021 * s, 16)]))
            g = scaled([(4.215, .7155), (4.30, .686), (4.48, .619)], kx, s)
            g[:, 1] = np.interp(g[:, 0], top[:, 0], top[:, 1])
            out += [p for d in BOTH for p in X.bead(g, q * h * .30 + d * .010 * s, 1, d, .011 * s)]
    else:
        c = A(STICK_RAM)
        out.append(X.slab("CYLINDER EAR", "body", scaled([(2.55, 1.30), (3.06, 1.345), (3.23, 1.29), (3.22, 1.09)], kx, s), SIDE, -.10 * s, .10 * s, 0))
    m = Model(out)
    m.far = [plate("BOOM", "body", np.concatenate([scaled(LOW[::4], kx, s), scaled(NOSE[2:9:3], kx, s), scaled(TOP[::-4], kx, s)]), SIDE, -w / 2, w / 2, 0)]
    return m


def greased_boom(kx, s, h, lip, low, top) -> list:
    """On the boom's left side: the block it is greased at, from which thin pipes run to the pins one cannot reach."""
    y = h - lip
    z_ = lambda P, x: float(np.interp(x * kx, P[:, 0], P[:, 1]))      # noqa: E731
    at = np.array([1.24 * kx, y, .655 * s])
    out = X.grease_block(at, (0, 1, 0), 4, (.86, 0, .51))
    a = np.array([.51, 0, -.86])                                      # out of its lower edge
    y0 = y + .0055
    p0 = [at + np.array([.86, 0, .51]) * (i - 1.5) * .022 + a * .016 + [0, .012, 0] for i in range(4)]
    run = lambda xs, P, d: [(x * kx, y0, z_(P, x) + d * s) for x in xs]      # noqa: E731
    # to the boom's cylinders; to the stick's pin along the lower edge; to the foot of the stick's cylinder along the upper one
    L1 = [p0[3], p0[3] + a * .03, (1.72 * kx, y0, z_(low, 1.72) + .130 * s), (2.02 * kx, y0, .870 * s), (2.16 * kx, y0 + .005 * s, .905 * s)]
    L2 = [p0[2], p0[2] + a * .05, *run(np.arange(1.62, 5.02, .28), low, .072), (5.06 * kx, y0, .062 * s), (5.17 * kx, h + .009 * s, .040 * s), (5.592 * kx, h + .009 * s, -.004 * s)]
    clips = [((x * kx, y, z_(low, x) + .072 * s), (0, 1, 0)) for x in (1.90, 2.46, 3.02, 3.58, 4.14, 4.70)]
    L3 = [p0[0], p0[0] + a * .025, (1.10 * kx, y0, .640 * s), (1.10 * kx, y0, z_(top, 1.10) - .085 * s), *run((1.35, 1.6, 1.9, 2.2, 2.5, 2.72), top, -.085), (2.96 * kx, y0, z_(top, 2.96) - .06 * s), (3.05 * kx, y0, z_(top, 3.05) - .038 * s)]
    clips3 = [((x * kx, y, z_(top, x) - .085 * s), (0, 1, 0)) for x in (1.46, 2.02, 2.55)]
    out += X.thin_line(L1, .004, .03) + X.thin_line(L2, .004, .03, clips) + X.thin_line(L3, .004, .03, clips3)
    return out


def boom_two(v):
    L, h, w, up, s = v.long, v.high, v.wide, v.bend, v.high / .62
    if v.part == 0:
        top = [(-.02 * h, .20 * h), (.10 * L, .32 * h), (.55 * L, up * .75 + .42 * h), (.86 * L, up + .32 * h), (L - .30 * s, up + .30 * h)]
        low = [(.10 * h, -.14 * h), (.25 * L, up * .10), (.62 * L, up * .55 - .10 * h), (L - .30 * s, up - .34 * h)]
        nose = [(L - .36 * s, up - .37 * h), (L - .04, up - .27 * h), (L + .20 * h, up), (L, up + .26 * h), (L - .36 * s, up + .30 * h)]
        ends, wide = ((0, 0), (L, up)), w * .36 + .012
    else:
        top = [(.22 * s, .38 * h), (.40 * L, .30 * h), (L - .50 * s, -up + .42 * h)]
        low = [(.22 * s, -.31 * h), (.30 * L, -.34 * h - up * .20), (L - .50 * s, -up - .20 * h)]
        nose = [(L - .56 * s, -up - .20 * h), (L - .02, -up - .20 * h), (L + .17 * h, -up), (L, -up + .22 * h), (L - .56 * s, -up + .44 * h)]
        ends, wide = ((0, 0), (L, -up)), w * .36 / .92 + .012
    out = box("BOOM", curve(top, .14 * s), curve(low, .14 * s), w, .012 * s, .013 * s, .014 * s)
    nose = rounded(nose, [0, .06 * s, .09 * s, .06 * s, 0], pick(6, 3, 1))
    for q in BOTH:
        out.append(X.slab("BOOM NOSE", "body", nose, SIDE, *sorted((q * wide, q * (w / 2 + .002))), .008 * s if X.near() else 0))
    if v.part == 1:                                                   # its rear end: a tongue in the lower piece's fork
        half = w / .92 * .36 - .003
        o = rounded([(.30 * s, -.31 * h), (.02 * s, -.24 * h), (-.20 * h, -.02 * h), (-.10 * h, .22 * h), (.06 * s, .34 * h), (.30 * s, .38 * h)], [0, .05 * s, .08 * s, .06 * s, .05 * s, 0], pick(6, 3, 1))
        out.append(X.slab("BOOM", "body", o, SIDE, -half, half, .008 * s if X.near() else 0))
        out += X.pin("BOOM PIN", (L, 0, -up), w / 2 + .030 * s, .056 * s, 1, 200)
        out += X.pin("BOOM PIN", (0, 0, 0), w / .92 / 2 + .034 * s, .060 * s, 1, 120)
    else:
        out += X.boss("BOOM BOSS", (0, 0, 0), w / 2 + .012 * s, .125 * s)
    del ends
    m = Model(out)
    m.far = [plate("BOOM", "body", [*low, *nose[1:4], *top[::-1]], SIDE, -w / 2, w / 2, 0)]
    return m


@drawn
def pipes(v):
    """The steel pipes on a boom of one piece: from the hoses at its foot over its back to the stick's cylinder and on to its nose."""
    L, w, s = v.long, v.wide, v.high / .62
    if not X.near():
        return Model([])
    kx = L / 5.7
    top = curve(scaled(TOP, kx, s), .05 * s)
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(top, axis=0), axis=1))])
    at = lambda q: np.array([np.interp(q, top[:, 0], top[:, 1])])      # noqa: E731
    out = []
    r = .0145 * s
    line = lambda a, b, y, lift, step: [(x, y, float(at(x)[0]) + lift) for x in np.arange(a * kx, b * kx + 1e-6, step * kx)]    # noqa: E731
    lift, step = .022 * s, pick(.135, .24, 1)
    n = pick(7, 4, 3)
    for q in BOTH:
        ends = ((4.98, .10, .150), (4.98, .10, .110)) if s > .8 else ((4.98, .10, .150),)
        for k, (_e, _z, y) in enumerate(ends):
            P = line(.47, min(5.02, (L - .72 * s) / kx) if k == 0 else 3.42, q * y * s, lift, step)
            if k == 0:                                                # over the edge to the side, where the hose to the stick begins
                a = np.array(P[-1])
                side = q * (w / 2 + .036 * s)
                P = P[:-1] + [tuple(a), (a[0] + .03 * s, q * (w / 2 + .010 * s), a[2] - .010 * s), (a[0] + .035 * s, side, a[2] - .060 * s), (a[0] + .035 * s, side, .200 * s), (L - .65 * s, side, .155 * s)]
            else:                                                     # to the stick's cylinder: beside its foot
                a = np.array(P[-1])
                P = P[:-1] + [tuple(a), (a[0] + .05 * s, a[1] - q * .004 * s, a[2] + .02 * s), (a[0] + .07 * s, a[1] - q * .012 * s, a[2] + .07 * s)]
            m_ = 5 if k == 0 else 3                                   # its last corners are bent round
            P = P[:-m_] + [tuple(p) for p in bent(P[-m_:], .045 * s, pick(5, 2, 1))]
            out.append(tube("PIPE", "blackpaint", P, r, n))
            if k == 0:                                                # the block on the boom's side both hoses begin at
                b, c = L - .616 * s, L - .536 * s                     # its two faces, where they begin (see ``lines`` of the arm)
                out.append(X.slab("HOSE BLOCK", "blackpaint", rounded([(b - .060 * s, .188 * s), (b, .188 * s), (b, .126 * s), (c, .126 * s), (c, .070 * s), (b - .010 * s, .070 * s), (b - .060 * s, .125 * s)], .012 * s, 2), SIDE, *sorted((q * (w / 2 - .016 * s), q * (w / 2 + (.095 if s > .8 else .055) * s))), .004 if K.close() else 0))
            for i, j in ((0, 1), (-1, -2)):
                e, f = np.array(P[i]), np.array(P[j])
                t = (f - e) / np.linalg.norm(f - e)
                out += few(tube("PIPE NUT", "zinc", [e - t * .004, e + t * r * 2.0], r * 1.55, 6))
        for x in np.array([.80, 1.38, 1.95, 2.42, 2.90, 3.62, 4.20, 4.76]) * kx:
            i = min(int(np.searchsorted(top[:, 0], x)), len(top) - 1)
            t = top[i] - top[i - 1]
            t /= np.linalg.norm(t)
            two = len(ends) > 1 and x < 3.4 * kx
            z = float(at(x)[0])
            out += X.clamp((x, q * (.130 if two else .150) * s, z - .001), (-t[1], 0, t[0]), (t[0], 0, t[1]), 2 if two else 1, .040 * s, r)
    # rubber from the pipes' ends to the foot of the stick's cylinder, one each side of its ears
    if s > .8:
        for q in BOTH:
            e = np.array([3.42 * kx + .07 * s, q * .098 * s, float(at(3.42 * kx)[0]) + lift + .07 * s])
            c = np.array([STICK_RAM[0] * kx, 0, STICK_RAM[1] * s])
            out += short_hose([e, e + [.012 * s, 0, .085 * s], c + [.255 * s, q * .100 * s, .125 * s], c + [.160 * s, q * .070 * s, .128 * s], c + [.115 * s, q * .040 * s, .098 * s]], .014 * s)
    out += lamp_on(A3(L, s, 2.70, .800), w / 2 - .015 * s, s, float(at(2.70 * kx)[0]))
    # whose it is, along both sides
    lay = -math.atan2(.30 * s, kx)
    for q in BOTH:
        c, n_ = np.array([4.12 * kx, q * (w / 2 - .0148 * s), .500 * s]), (0, q, 0)
        wh = K.against(c, n_, (math.sin(-lay), 0, math.cos(lay)))
        out += [p.moved(t=(-X.bold_wide("FRESING", .25 * s) / 2, -.125 * s, 0)).moved(*wh) for p in X.bold("FRESING", .25 * s)]
    del d
    return Model(out)


def A3(L, s, x, z) -> np.ndarray:
    """A point of the boom as it is drawn for 5.7 m, on this one."""
    return np.array([x * L / 5.7, 0, z * s])


def short_hose(pts, r) -> list:
    """A hose that begins and ends on the same piece."""
    P = K.through(np.array(pts), pick(.03, .09, .3))
    out = [tube("HOSE", "hose", P, r, pick(9, 4, 3)), *X.sleeve(P, r, .22, .78)]
    for a, c in ((P[0], P[1]), (P[-1], P[-2])):
        e = (c - a) / np.linalg.norm(c - a)
        out += few(tube("HOSE END", "zinc", [a - e * r * .9, a + e * r * 2.6], r * 1.35, 8))
    return out


def lamp_on(c, h, s, top) -> list:
    """The work lamp on the boom's left side: a bracket, the lamp in its bow, the cable up to the pipes."""
    if not X.near():
        return []
    y = h + .080 * s
    out = [X.slab("LAMP BRACKET", "blackpaint", rounded([(c[0] - .050 * s, c[2] - .035 * s), (c[0] + .050 * s, c[2] - .035 * s), (c[0] + .050 * s, c[2] + .035 * s), (c[0] - .050 * s, c[2] + .035 * s)], .010, 2), SIDE, h - .001, h + .006, 0),
           rbox("LAMP BRACKET", "blackpaint", (.040 * s, .060 * s, .006), (c[0], h + .032 * s, c[2] - .030 * s), 0, 0)]
    R = K._turn((.94, 0, -.34))                                     # it looks forward and down at the bucket
    o = rounded([(-.052, -.042), (.052, -.042), (.052, .042), (-.052, .042)], .014, pick(5, 2, 1))
    at = np.array([c[0], y, c[2] + .012 * s])
    out += [p.moved(R, at) for p in (X.slab("WORK LAMP", "blackpaint", o, K.FLAT, -.045, .018, .008, seg=pick(3, 1, 1)), X.slab("WORK LAMP", "lens_white", K.grown(o, -.008), K.FLAT, .016, .0195, 0))]
    out += few(tube("LAMP CABLE", "rubber", K.through(np.array([at + [-.045, 0, 0], at + [-.09, -.02, .05], [c[0] - .10, h + .008, c[2] + .10 * s], [c[0] - .10, h + .008, top - .06 * s], [c[0] - .10, h - .02, top + .015 * s], [c[0] - .10, h - .05 * s, top + .02 * s]]), .05), .005, 5))
    return out


@drawn
def stick_lines(v):
    """What carries the oil along the stick (0 = its pin): hoses to its bucket cylinder, and at the lower ends of the pipes the couplings for a tool."""
    L, w, s = v.long, v.wide, v.bend / .62
    if not X.near():
        return Model([])
    on, h, lip, out = along(L, s), w / 2, .012 * s, []
    for q in BOTH:
        y = q * (h - lip + .001)
        x, z = on(1.80), .092 * s
        out += [rbox("VALVE BLOCK", "blackpaint", (.100 * s, .050 * s, .072 * s), (x, y + q * .025 * s, z), .004, pick(1, 0, 0)), X.slab("VALVE BLOCK", "body", rounded([(x - .075 * s, z - .055 * s), (x + .080 * s, z - .055 * s), (x + .080 * s, z + .055 * s), (x - .075 * s, z + .055 * s)], .015, 2), SIDE, *sorted((y, y + q * .006)), 0)]
        big = np.array([x + .050 * s, y + q * .030 * s, z])           # for a hammer: a ball valve with its handle, the coupling with its cap on a chain
        k_, u = pick(12, 6, 3), 1.25 * s
        out += [tube("TAP", "zinc", [big, big + [.030 * u, 0, 0]], .015 * u, 6), rbox("TAP", "zinc", (.046 * u, .040 * u, .040 * u), big + [.050 * u, 0, 0], .004 if X.K.close() else 0, pick(1, 0, 0)), tube("COUPLING", "zinc", [big + [.070 * u, 0, 0], big + [.105 * u, 0, 0], big + [.106 * u, 0, 0], big + [.140 * u, 0, 0]], [.015 * u, .015 * u, .020 * u, .020 * u], k_),
                tube("COUPLING", "lens_red" if q > 0 else "lit_blue", [big + [.140 * u, 0, 0], big + [.162 * u, 0, 0]], .0215 * u, k_)]
        out += few(tube("TAP", "zinc", [big + [.050 * u, q * .018 * u, 0], big + [.050 * u, q * .034 * u, 0]], .006 * u, 6), *[p for p in X.screw(big + [.050 * u, q * .037 * u, 0], (0, q, 0), .010 * u, "zinc", washer=False)],
                   X.slab("TAP HANDLE", "gasred", rounded([(-.012 * u, -.010 * u), (.110 * u, -.008 * u), (.110 * u, .008 * u), (-.012 * u, .010 * u)], .006 * u, 3), K.FLAT, 0, .004 * u, .001, seg=1).moved(*K.against(big + [.050 * u, q * .032 * u, 0], (0, q, 0), (0, 0, 1))),
                   tube("COUPLING", "zinc", K.through(np.array([big + [.150 * u, q * .018 * u, -.012 * u], big + [.120 * u, q * .022 * u, -.045 * u], big + [.060 * u, q * .016 * u, -.040 * u], big + [.020 * u, q * .010 * u, -.012 * u]]), .02), .0016 * u, 3))
        if q > 0:                                                     # for a rotator: two small ones above it
            for dz in (.050, .078):
                a = np.array([x + .010 * s, y + q * .018 * s, z + dz * s])
                out += [tube("COUPLING", "zinc", [a, a + [.050 * s, 0, 0], a + [.051 * s, 0, 0], a + [.080 * s, 0, 0]], [.0085 * s, .0085 * s, .012 * s, .012 * s], pick(10, 5, 3)), tube("COUPLING", "rubber", [a + [.080 * s, 0, 0], a + [.094 * s, 0, 0]], .0128 * s, pick(10, 5, 3))]
                out += X.pipe([a + [.004 * s, 0, 0], (on(1.60), y + q * .014 * s, z + (dz + .016) * s), (on(1.30), y + q * .014 * s, z + (dz + .034) * s), (.62 * s, y + q * .014 * s, z + (dz + .080) * s), (.52 * s, y + q * .014 * s, z + (dz + .150) * s)], .0065 * s, .04 * s)
            for k_ in (.90, 1.36):
                out += X.clamp((on(k_), y, z + (.064 + .034 + (1.30 - k_) * .068) * s), (0, q, 0), (1, 0, -.06), 2, .028 * s, .0065 * s)
        if q < 0:                                                     # the pipe on its right side, from the block the hose comes to
            out += X.pipe([(.445 * s, y + q * .044 * s, .195 * s), (.445 * s, y + q * .044 * s, .150 * s), (.62 * s, y + q * .026 * s, .150 * s), (on(1.55), y + q * .022 * s, .110 * s), (on(1.75), y + q * .022 * s, .095 * s)], .012 * s, .04 * s)
            for k in (.80, 1.40):
                out += X.clamp((on(k), y, (.150 - (k - .62) * .040 / .93) * s), (0, q, 0), (1, 0, -.04), 1, .03, .012 * s)
        if q > 0:                                                     # up to the bucket's cylinder, as on the other side
            out += X.pipe([(.445 * s, y + q * .044 * s, .255 * s), (.445 * s, y + q * .044 * s, .33 * s), (.445 * s, y + q * .030 * s, .50 * s), (.42 * s, y + q * .034 * s, .60 * s)], .012 * s, .04 * s)
        # what every one carries: keep away from under it
        wh = K.against((on(1.02), y + q * .0005, .02 * s), (0, q, 0), (-1.0, 0, 0))
        o = rounded([(-.075, -.110), (.075, -.110), (.075, .110), (-.075, .110)], .008, 2)
        out += [p.moved(*wh) for p in (X.slab("STICKER", "signal", o, K.FLAT, 0, .0006, 0), *[p.moved(t=(0, .035, .0006)) for p in K.sticker("warn", .115)], *few(X.slab("STICKER", "ink", [(-.055, -.090), (.055, -.090), (.055, -.078), (-.055, -.078)], K.FLAT, .0006, .0010, 0), X.slab("STICKER", "ink", [(-.055, -.066), (.040, -.066), (.040, -.054), (-.055, -.054)], K.FLAT, .0006, .0010, 0)))]
    return Model(out)


@drawn
def stick(v):
    """The stick; one that is wide for its height (a long reach, a front arm) narrows towards its end, so its tip fits between the rocker's arms as on any other."""
    w0 = .3168 * v.bend / .62
    if v.wide <= w0 * 1.02:
        return stick_even(v)
    thin = copy.copy(v)
    thin.wide = w0
    m, a, b = stick_even(thin), v.long * .12, v.long - 1.0 * v.bend / .62
    for p in [*m.parts, *m.far]:
        V = np.array(p.V, float)
        V[:, 1] *= v.wide / w0 + (1 - v.wide / w0) * np.clip((V[:, 0] - a) / (b - a), 0, 1)
        p.V = V
    return m


def stick_even(v):
    """From its pin at 0 to the tool's at (``long``, 0), its tail with the cylinder's ear behind the pin."""
    L, w, s = v.long, v.wide, v.bend / .62
    on = along(L, s)
    P = lambda Q: np.array([(on(q[0]), q[1] * s) for q in Q])         # noqa: E731
    h, t, lip = w / 2, .010 * s, .012 * s
    back, face = curve(P(BACK), .12 * s), curve(P(FACE), .10 * s)
    if not X.near():
        m = Model([X.slab("STICK", "body", np.concatenate([P(TAIL)[1:5], P(BACK)[[0, 2, 5]], [(L, .08 * s), (L + .07 * s, 0), (L, -.08 * s)], P(FACE)[[6, 4, 2]]]), SIDE, -h, h, 0)])
        m.parts.append(tube("TOOL PIN", "castiron", [(L, -h * 1.3, 0), (L, h * 1.3, 0)], .042 * s, 5))
        m.far = [plate("STICK", "body", np.concatenate([P(TAIL)[2:4], P(BACK)[[2]], [(L, 0)], P(FACE)[[4]]]), SIDE, -h, h, 0)]
        return m
    a, b = -.52 * s, L - .10 * s
    T, F = straight(back, face, a, b)
    out = box("STICK", T, F, w, t, lip, .014 * s, ends=False)
    tail = rounded(P(TAIL), [0, .2 * s, .06 * s, .07 * s, .07 * s, .07 * s, .14 * s, .2 * s, 0], pick(7, 3, 1))
    for q in BOTH:                                                    # the tail: two thicker cheeks, the cylinder's rod between them
        out.append(X.slab("STICK TAIL", "body", tail, SIDE, *sorted((q * (h - .040 * s), q * (h - .001))), .008 * s))
        out += X.seam((-.418 * s, .600 * s), (-.418 * s, .095 * s), q * (h - lip), q, .008 * s)
        for c, r0 in ((STICK_EAR, .078), ((0, 0), .165)):
            y0 = h - .002 if c is STICK_EAR else h - lip - .001
            y1 = h + .010 * s if c is STICK_EAR else h - .001
            prof = [(0, y0), (r0 * s, y0), (r0 * s, y1 - .005 * s), ((r0 - .006) * s, y1), (0, y1)]
            out.append(X.turned("STICK BOSS", "body", prof if q > 0 else [(r, -y) for r, y in prof[::-1]], pick(30, 12, 6)).moved(t=(c[0] * s, 0, c[1] * s)))
            out += X.ring_weld((c[0] * s, 0, c[1] * s), r0 * s, q * (y0 + (.002 if c is STICK_EAR else .001)), q, .009 * s)
        out += X.ring_weld((L - .44 * s, 0, .043 * s), .074 * s, q * (h - .010 * s), q, .008 * s) if s > .5 else []
        out += X.seam((L - .30 * s, .120 * s), (L - .30 * s, -.080 * s), q * (h - .010 * s), q, .007 * s)
        for f in (.72, 2.09):
            z = [float(np.interp(on(f), T[:, 0], T[:, 1])), float(np.interp(on(f), F[:, 0], F[:, 1]))]
            out += X.seam((on(f), z[0] - .02 * s), (on(f) + .012 * s, z[1] + .02 * s), q * (h - lip), q, .007 * s)
    inner = X.shifted(curve(np.array([(-.44, .065), (-.60, .165), (-.695, .30), (-.665, .47), (-.50, .620)]) * s, .06 * s), 0)
    out.append(X.slab("STICK", "body", np.concatenate([inner, X.shifted(inner, -.012 * s)[::-1]]), SIDE, -h + .030 * s, h - .030 * s, 0))      # the plate that closes the box there
    out += X.pin("CYLINDER PIN", (STICK_EAR[0] * s, 0, STICK_EAR[1] * s), h + .022 * s, .045 * s, 1, 150)
    # the bucket cylinder's ears on its back
    zz = lambda q: float(np.interp(q, back[:, 0], back[:, 1]))        # noqa: E731
    cx, cz = CURL_RAM[0] * s, CURL_RAM[1] * s
    e = rounded([(cx - .30 * s, zz(cx - .30 * s) - .004), (cx - .075 * s, cz + .020 * s), (cx - .03 * s, cz + .078 * s), (cx + .055 * s, cz + .060 * s), (cx + .078 * s, cz - .02 * s), (cx + .12 * s, zz(cx + .12 * s) - .004)], [0, .06 * s, .05 * s, .05 * s, .05 * s, 0], pick(6, 3, 1))
    y0 = .070 * .9 * s + .004
    out += ear("CYLINDER EAR", e, y0, .025 * s)
    out += X.pin("CYLINDER PIN", (cx, 0, cz), y0 + .040 * s, .040 * s, 1, 300)
    if s > .4:                                                        # an eye to lift it by, on its back
        x0, w0 = on(1.32), .085 * s
        o = rounded([(x0 - w0, zz(x0 - w0) - .003), (x0 + w0, zz(x0 + w0) - .003), (x0 + .045 * s, zz(x0) + .085 * s), (x0 - .035 * s, zz(x0) + .092 * s)], [0, 0, .04 * s, .04 * s], 5)
        out += few(X.slab("LIFTING EYE", "body", o, SIDE, -.010 * s, .010 * s, .003, seg=1, holes=[X.circle(x0 + .003 * s, zz(x0) + .050 * s, .021 * s, 16)]))
        out += [p for d in BOTH for p in X.bead([(x0 + g * w0 * 1.08, zz(x0 + g * w0 * 1.08)) for g in (-1, 0, 1)], d * .010 * s, 1, d, .011 * s)]
    for d in BOTH:                                                    # the welds of the cylinder's ears
        g = [(x_, zz(x_)) for x_ in np.linspace(cx - .30 * s, cx + .125 * s, 6)]
        out += X.bead(g, d * (y0 + .025 * s), 1, d, .012 * s)
    # its tip: a cast eye wider than the box, the rocker's eye through it
    tip = rounded([(L - .30 * s, .128 * s), (L - .06 * s, .086 * s), (L + .075 * s, .060 * s), (L + .075 * s, -.060 * s), (L - .06 * s, -.084 * s), (L - .30 * s, -.086 * s)], [0, .06 * s, .055 * s, .055 * s, .06 * s, 0], pick(7, 3, 1))
    out.append(X.slab("STICK TIP", "body", tip, SIDE, -h + .010 * s, h - .010 * s, .008 * s))
    out += X.boss("STICK BOSS", (L, 0, 0), h + .040 * s, .082 * s)
    out += X.shim((L, 0, 0), .044 * s, .076 * s, h + .040 * s, h + .046 * s) + X.shim((L, 0, 0), .044 * s, .076 * s, -h - .046 * s, -h - .040 * s)
    k = bits(s)
    out += X.boss("STICK BOSS", (L + k["rocker"][0], 0, k["rocker"][1]), h + .002, .074 * s)
    out += X.pin("TOOL PIN", (L, 0, 0), h + .085 * s, .042 * s, 1, 90)
    # the pipes to the bucket's cylinder, and the block where the hoses end
    for q in BOTH:
        y = q * (h - lip + .001)
        out += few(rbox("HOSE BLOCK", "blackpaint", (.075 * s, .046 * s, .060 * s), (.445 * s, y + q * .022 * s, .225 * s), .004, 1))
        out += X.pipe([(.445 * s, y + q * .044 * s, .195 * s), (.445 * s, y + q * .044 * s, .150 * s), (.62 * s, y + q * .026 * s, .150 * s), (on(1.55), y + q * .022 * s, .110 * s), (on(1.75), y + q * .022 * s, .095 * s)] if q > 0 else
                      [(.445 * s, y + q * .044 * s, .255 * s), (.445 * s, y + q * .044 * s, .33 * s), (.445 * s, y + q * .030 * s, .50 * s), (.42 * s, y + q * .034 * s, .60 * s)], .012 * s, .04 * s)
        if q > 0:
            for x in (.80, 1.40):
                out += X.clamp((on(x), y, (.150 - (x - .62) * .040 / .93) * s), (0, q, 0), (1, 0, -.04), 1, .03, .012 * s)
        if q > 0 and X.K.close() and s > .4:                          # the block it is greased at, its lines to the pins at the tip and to the one at 0
            c, y1 = np.array([.36 * s, q * (h - lip), .015 * s]), h - lip + .0055
            out += X.grease_block(c, (0, 1, 0), 4, (1.0, 0, 0))
            p0 = [c + [(i - 1.5) * .022, .012, -.016] for i in range(4)]
            z1, z2 = -.050 * s, -.072 * s
            clips = [(( on(x), h - lip, z1 - .011 * s), (0, 1, 0)) for x in (.80, 1.32, 1.62, 2.02)]
            out += X.thin_line([p0[2], (p0[2][0], y1, -.03 * s), (p0[2][0] + .05 * s, y1, z1), (L - .62 * s, y1, z1), (L - .52 * s, y1 + .002, -.020 * s), (L - .515 * s, y1 + .002, .020 * s)], .004, .02, clips)
            out += X.thin_line([p0[1], (p0[1][0], y1, -.05 * s), (p0[1][0] + .05 * s, y1, z2), (L - .40 * s, y1, z2 * .92), (L - .28 * s, h - .004 * s, -.052 * s), (L - .083 * s, h - .004 * s, -.030 * s)], .004, .02)
            out += X.thin_line([p0[0], (p0[0][0], y1, -.03 * s), (p0[0][0] - .03 * s, y1, -.045 * s), (.205 * s, y1, -.045 * s), (.168 * s, y1, -.030 * s)], .004, .015)
    m = Model(out)
    m.far = [plate("STICK", "body", np.concatenate([P(TAIL)[2:4], P(BACK)[[2]], [(L, 0)], P(FACE)[[4]]]), SIDE, -h, h, 0)]
    return m


def bone(L, r0, r1, waist, n) -> np.ndarray:
    """A plate between two round ends at (0, 0) and (``L``, 0), thinner between them."""
    k = math.degrees(math.asin(min(.9, (r0 - waist) / (.30 * L))))
    a, b = X.arc(0, 0, r0, 90 - k, 270 + k, n), X.arc(L, 0, r1, -90 - k, 90 + k, n)
    return np.concatenate([a, [(.30 * L, -waist), (.70 * L, -waist)], b, [(.70 * L, waist), (.30 * L, waist)]])


UPRIGHT = np.array([[0, 0, -1.0], [0, 1, 0], [1, 0, 0]])             # what is drawn along x stands up


@drawn
def rocker(v):
    """Two arms from the pin at 0 up to the one at (0, ``long``); ``wide`` = between them."""
    L, y, r = v.long, v.wide / 2, v.r
    t, o = .62 * r, bone(L, 1.28 * r, 1.22 * r, .98 * r, pick(16, 8, 4))
    out = []
    for q in BOTH:
        out.append(X.slab("ROCKER", "body", o, SIDE, *sorted((q * y, q * (y + t))), .10 * r if X.near() else 0).moved(UPRIGHT))
        if X.near():
            for z in (0, L):
                out.append(X.turned("ROCKER BOSS", "body", [(0, 0), (1.12 * r, 0), (1.12 * r, .10 * r), (1.02 * r, .17 * r), (0, .17 * r)] if q > 0 else [(0, -.17 * r), (1.02 * r, -.17 * r), (1.12 * r, -.10 * r), (1.12 * r, 0), (0, 0)], pick(32, 16, 6)).moved(t=(0, q * (y + t), z)))
    out += X.pin("ROCKER PIN", (0, 0, 0), y + t + .32 * r, .66 * r, 1, 90) + X.pin("ROCKER PIN", (0, 0, L), y + t + .32 * r, .66 * r, 1, 90)
    return Model(out)


@drawn
def link_bar(v):
    """The cast link from the rocker's end at 0 to the tool's ear at (``long``, 0): a fork round the rod's eye, one wide eye at the tool."""
    L, r, h = v.long, v.r, v.wide / 2
    if not X.near():
        return Model([rbox("LINK", "body", (L, .8 * v.wide, 1.6 * r), (L / 2, 0, 0), 0, 0)])
    y0, t = .070 * .9 * r / .060 + .006, .74 * r                      # beside the rod's eye
    o = bone(L, 1.22 * r, 1.12 * r, .92 * r, pick(16, 8, 4))
    out = ear("LINK", o, y0, t, r=.12 * r)
    web = rounded([(.34 * L, -.55 * r), (L, -.62 * r), (L, .62 * r), (.34 * L, .55 * r)], .3 * r, 4)
    out.append(X.slab("LINK", "body", web, SIDE, -y0 - .002, y0 + .002, .06 * r))
    out += X.boss("LINK BOSS", (L, 0, 0), h, 1.22 * r)
    for q in BOTH:
        out.append(X.turned("LINK BOSS", "body", [(0, 0), (1.10 * r, 0), (1.10 * r, .14 * r), (1.0 * r, .22 * r), (0, .22 * r)] if q > 0 else [(0, -.22 * r), (1.0 * r, -.22 * r), (1.10 * r, -.14 * r), (1.10 * r, 0), (0, 0)], pick(32, 16, 6)).moved(t=(0, q * (y0 + t), 0)))
    return Model(out)


@drawn
def ram_feet(v):
    """What the boom's two cylinders stand on: a pair of plates each, from the pins at 0 down to the floor."""
    r, h, out = v.r, v.high, []
    gap = .9 * r + .003
    for s in BOTH:
        c = s * v.wide / 2
        o = rounded([(-2.3 * r, -h - .01), (2.5 * r, -h - .01), (1.02 * r, .30 * r), (.62 * r, 1.0 * r), (-.62 * r, 1.0 * r), (-1.02 * r, .30 * r)], [0, 0, .5 * r, .7 * r, .7 * r, .5 * r], pick(6, 3, 1))
        out += [p.moved(t=(0, c, 0)) for p in ear("CYLINDER FOOT", o, gap, .30 * r, r=.05 * r, mat="chassis")]
        out += [p.moved(t=(0, c, 0)) for p in X.pin("CYLINDER PIN", (0, 0, 0), 1.50 * r, .56 * r, s, 90, side=(s,))]
    return Model(out)


@drawn
def foot_pipes(v):
    """Two pipes beside the turning motor from under the boom's foot to the hoses of one of its cylinders (0 = that one's lower pin)."""
    r, q = v.r, v.side
    if not X.near():
        return Model([])
    y, out = -q * PIPE_IN * r, []
    for z in (-1.70, -.86):
        P = [(-11.6 * r, y + q * .2 * r, z * r), (-4.5 * r, y, z * r), (2.2 * r, y, z * r)]
        out += [tube("PIPE", "blackpaint", P, .19 * r, pick(8, 4, 3)), *few(tube("PIPE NUT", "zinc", [(1.85 * r, y, z * r), (2.2 * r, y, z * r)], .30 * r, 6))]
    out += few(rbox("PIPE CLAMP", "blackpaint", (.40 * r, .46 * r, 1.45 * r), (1.1 * r, y, -1.28 * r), .003, 1))
    return Model(out)


@drawn
def cross_pin(v):
    """The pin through the boom that its two cylinders push on, a round cap on both ends."""
    h, r, out = v.wide / 2, v.r, []
    out += X.pin("CYLINDER PIN", (0, 0, 0), h - .012, r, 0)
    if X.near():
        for q in BOTH:
            prof = [(0, h - .012), (1.62 * r, h - .012), (1.62 * r, h - .003), (1.54 * r, h + .004), (.60 * r, h + .004), (.52 * r, h - .001), (0, h - .001)]
            out.append(X.turned("PIN CAP", "castiron", prof if q > 0 else [(a, -b) for a, b in prof[::-1]], pick(36, 18, 6)))
            for a in (30, 150, 270):
                out += X.screw((1.12 * r * math.cos(math.radians(a)), q * (h + .004), 1.12 * r * math.sin(math.radians(a))), (0, q, 0), .012, "zinc")
    return Model(out)


def swing_link(v):
    b, L, h, w = Bench(v), v.long, v.high, v.wide
    b.add(rbox("OFFSET", "body", (L - .10 * w, w * .55, h * .62), (L / 2, 0, 0), .02 if v.near else 0, 2 if v.near else 0))
    for x in (0, L):
        b.add(tube("OFFSET BOSS", "body", [(x, 0, -h * .32), (x, 0, h * .32)], w * .36, v.pick(24, 14, 6)), tube("OFFSET PIN", "castiron", [(x, 0, -h * .56), (x, 0, h * .56)], v.r, v.pick(18, 12, 6)))
    b.add(rbox("CYLINDER EAR", "body", (.45 * w, .40 * w + .22, h * .16), (.25 * L, -.38 * w - .11, 0), .006, 1))
    return b.done()


def swing_fork(v):
    """What holds an offset pin: a fork from x = 0 forward (or, ``long`` < 0, back) to the upright pin."""
    b, L, h, w = Bench(v), v.long, v.high, v.wide
    x0, x1 = sorted((0.0 if L > 0 else .10 * abs(L), L))
    for s in (1, -1):
        b.add(rbox("OFFSET FORK", "body", (x1 - x0 + .5 * w, w * .62, h * .14), ((x0 + x1) / 2, 0, s * h * .44), .01, 1))
    return b.done()


def offset_beam(v):
    """The front piece of a boom with an offset: from its upright pin at 0 to the stick's pin at ``long``, there two cheeks ``bend`` apart round the stick."""
    b, L, h, w, y = Bench(v), v.long, v.high, v.wide, v.bend / 2
    s = h / .341
    for q in (1, -1):
        b.add(rbox("OFFSET FORK", "body", (.62 * w, w * .62, h * .14), (.10 * w, 0, q * h * .44), .01, 1), plate("OFFSET CHEEK", "body", rounded([(L - .84 * s, -h / 2), (L - .30 * s, -h / 2), (L + .10 * s, -.10 * s), (L + .10 * s, .10 * s), (L - .30 * s, h / 2), (L - .84 * s, h / 2)], .03 * s, 3), SIDE, q * (y + .035 * s) - .018 * s, q * (y + .035 * s) + .018 * s, 0))
    x0, x1 = .36 * w, L - .72 * s
    b.add(rbox("OFFSET BEAM", "body", (x1 - x0, 2 * y + .04 * s, h), ((x0 + x1) / 2, 0, 0), .02 if v.near else 0, 1), pinned(v, "STICK PIN", (L, 0, 0), y + .07 * s, .055 * s))
    return b.done()


def side_lug(v):
    """Two plates on the boom's right side, the cylinder's upright pin at 0, the boom ``long`` to the left."""
    b, r = Bench(v), v.r
    b.add(*(rbox("CYLINDER EAR", "body", (2.4 * r, v.long + 1.1 * r, .3 * r), (0, (v.long - 1.1 * r) / 2 + .005, q * 1.3 * r), .003, 1) for q in (1, -1)), tube("CYLINDER PIN", "castiron", [(0, 0, -1.7 * r), (0, 0, 1.7 * r)], .45 * r, v.pick(14, 10, 5)))
    return b.done()


@drawn
def boom_ears(v):
    """Two ears on top of a boom, the cylinder's pin at 0, ``high`` down to the boom."""
    r, gap = v.r, .9 * v.r + .004
    o = rounded([(-2.4 * r, -v.high - .02), (2.0 * r, -v.high - .02), (1.0 * r, .30 * r), (.6 * r, 1.0 * r), (-.6 * r, 1.0 * r), (-1.0 * r, .30 * r)], [0, 0, .5 * r, .7 * r, .7 * r, .5 * r], pick(6, 3, 1))
    return Model(ear("CYLINDER EAR", o, gap, .32 * r, r=.05 * r) + X.pin("CYLINDER PIN", (0, 0, 0), 1.45 * r, .52 * r, 1, 250))


MODULES = (
    Arm("digger", "Digger arm", None, asks=("n", "arm", "floor", "lifts"), work=work, rig=rig, moves=MOVES, head="pins", gives=("digs",), stands={"half": {"raise": (30.0,), "stick": (-95.0,), "curl": (-60.0,)}, "up": {"raise": (50.0,), "stick": (-60.0,), "curl": (-60.0,), "knee": (-20.0,)}, "out": {"raise": (15.0,), "stick": (-50.0,), "curl": (-50.0,), "knee": (-25.0,)}},
        fields=(Field("pieces", "Boom", (Option("1", "In one piece", 4), Option("2", "In two pieces", 1))), Number("stick", "Stick", .8, 4.5, .1), Field("offset", "Swings beside the machine", (Option("no", "No", 4), Option("yes", "Yes", 1))))),
    Shape("digger_boom", "Digger's boom", boom, version=2, asks=("long", "high", "wide", "part", "bend")), Shape("boom_pipes", "Pipes on the boom", pipes, asks=("long", "high", "wide")), Shape("stick_lines", "Oil lines on the stick", stick_lines, asks=("long", "wide", "bend")), Shape("digger_stick", "Digger's stick", stick, version=2, asks=("long", "high", "wide", "bend")),
    Shape("rocker", "Rocker", rocker, version=2, asks=("long", "wide", "r")), Shape("link_bar", "Link", link_bar, version=2, asks=("long", "wide", "r")), Shape("ram_feet", "Cylinder feet", ram_feet, version=2, asks=("wide", "r", "high")), Shape("foot_pipes", "Pipes to the boom's cylinders", foot_pipes, asks=("r", "side")), Shape("cross_pin", "Cylinder pin", cross_pin, version=2, asks=("wide", "r")),
    Shape("swing_link", "Offset piece", swing_link, asks=("long", "high", "wide", "r")), Shape("swing_fork", "Offset fork", swing_fork, asks=("long", "high", "wide", "r")), Shape("offset_beam", "Offset, front piece", offset_beam, asks=("long", "high", "wide", "bend")), Shape("side_lug", "Cylinder ears at the side", side_lug, asks=("long", "r")), Shape("boom_ears", "Cylinder ears", boom_ears, version=2, asks=("r", "high")))
