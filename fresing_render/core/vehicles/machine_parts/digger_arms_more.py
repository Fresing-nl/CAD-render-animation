"""More arms for a digger (task 0908a): a boom that swings at its foot, one in three pieces, a long arm, a high one for demolition, a stick that slides out, a
telescopic boom, a front shovel. Joints, cylinders and limits; the shapes are plain ones and those of ``digger_arms``.

Every one ends in the same two pins as the plain arm (``digger_arms.bits``), so every tool, coupler and tiltrotator goes on it; the last node is always
"bucket", the one before it "stick". Sizes at scale 1 = 22 t: ``tasks/0908/REF-excavators.md`` part 1. Drawn lying forward in one line, joints at zero.
"""
from __future__ import annotations

from .. import excavator_kit as X
from ..kit import FRONT, m3
from . import digger_arms as D
from .digger_arms import CURL_RAM, MOVES, STICK_EAR, bits, scale
from .walker_frame import every, few
from ._kit import SIDE, TOP, Arm, Bench, Field, Model, Move, Node, Number, Option, Put, Ram, Rig, Shape, angle_xz, hose, linked, math, np, pinned, plate, rbox, rounded, tube

BOTH = (1, -1)
K = X.K
UPSIDE = (1.0, 0.0, 0.0, 0.0, -1.0, 0.0, 0.0, 0.0, -1.0)             # half round about x


class Made:
    """An arm being put together: its parts, and where its last pin is."""
    def __init__(self, v, base, s, w=None):
        self.v, self.base, self.s, (self.x, self.y, self.z) = v, base, s, v.arm
        self.w = round(.44 * s, 3) if w is None else w
        self.nodes, self.puts, self.rams, self.lines, self.marks, self.feels, self.last = [], [], [], [], [], [], base

    def at(self, x, z=0.0, y=0.0) -> tuple:
        return x, self.y + y, self.z + z

    def hinge(self, i, name, x, z, move, how="y", sign=1.0):
        self.nodes.append(Node(i, name, self.last, self.at(x, z), how, lambda p, _a: sign * p[move]))
        self.last = i

    def put(self, shape, sizes, x, z=0.0, on=None, y=0.0, **more):
        self.puts.append(Put(shape, {k: round(q, 4) if isinstance(q, float) else q for k, q in sizes.items()}, on or self.last, self.at(x, z, y), "arm", **more))

    def foot(self, r, x=None, z=None, w=None):
        """The two pins of the boom's cylinders before and under its foot -> (place of one, half the way between them)."""
        s, v = self.s, self.v
        yb = (w or self.w) / 2 + .06 * s + r * 1.2
        low = (self.x + .62 * s if x is None else x, -.40 * s if z is None else z)
        self.put("ram_feet", {"wide": 2 * yb, "r": r, "high": max(self.z + low[1] - v.floor, .02)}, low[0], low[1], self.base)
        return low, yb

    def pair(self, i, name, a, b, r, yb):
        """Two cylinders side by side with a pin through; ``a``, ``b`` = (node, x, z)."""
        for q, t in ((1, "left"), (-1, "right")):
            self.rams.append(Ram(f"{i}_{t}", f"{name}, {t}", (a[0], self.at(a[1], a[2], q * yb)), (b[0], self.at(b[1], b[2], q * yb)), r))
        self.put("cross_pin", {"wide": 2 * yb + 2.4 * r, "r": .05 * self.s}, b[1], b[2], b[0])

    def ram(self, i, name, a, b, r, ears=(None, None), y=0.0):
        """One cylinder in the middle; ``ears`` = how high the two ears on top of a beam are."""
        for (on, x, z), h in zip((a, b), ears):
            if h:
                self.put("boom_ears", {"r": r, "high": abs(h)}, x, z, on, y, **({"rot": UPSIDE} if h < 0 else {}))
        self.rams.append(Ram(i, name, (a[0], self.at(*a[1:], y)), (b[0], self.at(*b[1:], y)), r))

    def hoses(self, x0, z0, on, x1, z1, w=None, stick="stick", back=.14, up=.30, side=.22):
        """From the machine to the boom, and over the stick's pin."""
        s, w = self.s, w or self.w
        for j, q in enumerate(BOTH):
            self.lines.append(hose(f"boom_hose_{j + 1}", "Hose to the boom", self.base, (self.base, self.at(self.x - back * s - min(.08, .4 * max(s - 1, 0)), up * s + .08, q * w * side)), (.4, 0, 1), (on, self.at(x0, z0, q * w * side)), (-1, 0, .15), .020 * max(s, .5), 1.05))
            self.lines.append(hose(f"stick_hose_{j + 1}", "Hose to the stick", x1[0], (x1[0], self.at(x1[1] - .55 * s, .10 * s + z1, q * (w / 2 + .05 * s))), (1, 0, .5), (stick, self.at(x1[1] + .55 * s, .16 * s + z1, q * (w / 2 + .05 * s))), (-1, 0, 1), .016 * max(s, .5), 1.10))

    def tip(self, x, t, foot, turn=1, on="stick", ear=True, r=None):
        """The stick's end: the tool's pin at ``x`` with rocker, link and the bucket's cylinder from ``foot`` (node, x, z). ``turn`` -1 = all of it below the
        stick, the tool the other way up."""
        k, X = bits(t), lambda q: (x + q[0], turn * q[1])
        P = lambda q: self.at(*X(q))                                  # noqa: E731
        pin = "bucket" if turn > 0 else "bucket_pin"
        self.nodes.append(Node(pin, "Tool" if turn > 0 else "Tool's pin", on, self.at(x), "y", lambda p, _a: p["curl"]))
        if turn < 0:
            self.nodes.append(Node("bucket", "Tool, the other way up", pin, self.at(x), "x", lambda p, _a: 180.0))
        self.nodes.append(Node("rocker", "Rocker", on, P(k["rocker"]), "y", lambda p, a: linked(P(k["rocker"]), P(k["arm"]), a(pin, P(k["ear"]), on), k["bar"], turn)))
        self.nodes.append(Node("bar", "Link", "rocker", P(k["arm"]), "y", lambda p, a: angle_xz(a(pin, P(k["ear"]), "rocker") - np.array(P(k["arm"])))))
        ws, r0, up = .44 * .72 * t, .055 * t, {} if turn > 0 else {"rot": UPSIDE}
        self.put("rocker", {"long": k["arm"][1] - k["rocker"][1], "wide": ws + .02, "r": r0}, *X(k["rocker"]), "rocker", **up)
        self.put("link_bar", {"long": k["bar"], "wide": ws - .05 * t, "r": r0}, *X(k["arm"]), "bar")
        self.rams.append(Ram("curl", "Bucket cylinder", (foot[0], self.at(*foot[1:])), ("rocker", P(k["arm"])), r or .060 * t))
        self.marks += [("stick", self.at(x)), ("rocker", self.at(x + k["arm"][0] + .06 * t, turn * (k["arm"][1] + .06 * t))), (pin, self.at(x + k["ear"][0] + .06 * t, turn * k["ear"][1])), (pin, self.at(x + k["ear"][0], turn * (k["ear"][1] + .06 * t)))]
        self.head = ("bucket", self.at(x))

    def stick(self, x, S, t, name="Stick", turn=1, wide=None):
        """The plain stick's shape from its pin at ``x``, drawn at the size ``t``."""
        self.hinge("stick", name, x, 0.0, "stick")
        self.put("digger_stick", {"long": S, "high": .52 * t, "wide": .44 * .72 * t if wide is None else wide, "bend": .62 * t}, x, **({} if turn > 0 else {"rot": UPSIDE}))
        self.marks += [("stick", self.at(x + a * t, turn * c * t, q * .16 * t)) for a, c in ((-.90, .30), (-.86, .43), (-.70, .56)) for q in BOTH] + [("stick", self.at(x + CURL_RAM[0] * t, turn * .72 * t))]
        return ("stick", x + STICK_EAR[0] * t, turn * STICK_EAR[1] * t), ("stick", x + CURL_RAM[0] * t, turn * CURL_RAM[1] * t)

    def rig(self, moves) -> Rig:
        return Rig(moves, self.nodes, self.puts, self.rams, self.lines, self.head, self.marks, self.feels)


def sticks(v, lo, hi, usual, B, bad) -> float:
    lo, hi = round(lo * B, 1), round(hi * B, 1)
    if v.stick is None:
        return round(usual * B, 1)
    if not lo - 1e-6 <= v.stick <= hi + 1e-6:
        bad.append((f"To this boom goes a stick of {lo:g} to {hi:g} m, not {v.stick:g} m", ("stick",)))
    return min(hi, max(lo, v.stick))


def made_for(lo, hi, what):
    """``work`` for an arm of machines from ``lo`` to ``hi`` t; ``sizes`` = (least, most, usual) stick as a share of the 5.70 m."""
    def with_stick(sizes=None):
        def work(v):
            bad = []
            if v.lifts < lo - 1e-6:
                bad.append((f"{what} is made for diggers from {lo:g} t, not for one of {v.lifts:g} t", ()))
            if v.lifts > hi + 1e-6:
                bad.append((f"{what} is made for diggers up to {hi:g} t, not for one of {v.lifts:g} t", ()))
            return ({"stick": sticks(v, *sizes, 5.7 * scale(v), bad)} if sizes else {}), bad
        return work
    return with_stick


def foot_top(m: Made, B, h) -> tuple:
    """Where the hoses reach a boom in one piece: at the pipes over its foot, as ``digger_arms.boom_pipes`` draws them."""
    steep = min(1, B / 5.7 / (h / .62))                               # a short high boom climbs faster: further back, clear of its top
    return m.x + .47 * B / 5.7 * steep, (.60 + .10 * (1 - steep)) * h / .62


def one_piece(m: Made, B, up, h, r, at=.43):
    """A boom in one piece with its two cylinders -> the pin at its end."""
    m.hinge("boom", "Boom", m.x, 0.0, "raise")
    m.put("digger_boom", {"long": B, "high": h, "wide": m.w, "part": 2, "bend": up}, m.x)
    low, yb = m.foot(r)
    m.pair("raise", "Boom cylinder", (m.base, *low), ("boom", m.x + at * B, .80 * up), r, yb)
    m.marks += [("boom", m.at(m.x + .30 * B, up + h * .5)), ("boom", m.at(m.x + B))]
    m.feels += [("boom", m.at(m.x + a * B, c * up - .55 * h, q * yb)) for a, c in ((.12, .2), (.20, .5), (.28, .75), (.36, .95), (.46, 1.0), (.56, 1.0), (.66, .92)) for q in BOTH]
    m.feels += [("boom", m.at(m.x + at * B, .80 * up - 2.2 * r, q * yb)) for q in BOTH]
    return m.x + B


# --------------------------------------------------------------------------------------------- the seven
def r_long(v, base) -> Rig:
    """A boom of 8.85 m and a stick of 6.25 m on a 22 t; it carries the tools of a much smaller one."""
    m = Made(v, base, scale(v))
    s = m.s
    t, B, up, h, r = .70 * s, 1.553 * 5.7 * s, .11 * 1.553 * 5.7 * s, .60 * s, .075 * s
    x = one_piece(m, B, up, h, r, .30)
    ear, foot = m.stick(x, v.stick, t, wide=.44 * .72 * s)
    m.ram("stick", "Stick cylinder", ("boom", x - .42 * B, up + .62 * h), ear, r * .9, (.40 * s, None))
    m.tip(x + v.stick, t, foot)
    m.hoses(*foot_top(m, B, h), "boom", ("boom", x), 0.0)
    return m.rig(LONG)


def r_three(v, base) -> Rig:
    """A boom in two pieces with a short third one between them."""
    m = Made(v, base, scale(v))
    s, w, x = m.s, m.w, m.x
    f, L2, L3, h, up, r = 2.15 * s, 1.0 * s, 2.65 * s, .62 * s, .90 * s, .070 * s
    m.hinge("boom", "Boom", x, 0.0, "raise")
    m.put("digger_boom", {"long": f, "high": h, "wide": w, "part": 0, "bend": up}, x)
    low, yb = m.foot(r)
    m.pair("raise", "Boom cylinder", (base, *low), ("boom", x + .84 * f, .72 * up), r, yb)
    m.hinge("boom_2", "Boom, middle piece", x + f, up, "knee")
    m.put("arm_beam", {"long": L2, "high": .56 * s, "wide": round(w * .92, 3), "fork": round(.72 * w + .024, 3)}, x + f, up)
    m.ram("knee", "Cylinder of the middle piece", ("boom", x + .20 * f, up * .30 + 1.0 * h), ("boom_2", x + f + .16 * s, up + 1.25 * h), r * .85, (.70 * h, .86 * h), .080 * s)
    m.hinge("boom_3", "Boom, front piece", x + f + L2, up, "knee_2")
    m.put("digger_boom", {"long": L3, "high": h, "wide": round(w * .92, 3), "part": 1, "bend": up}, x + f + L2, up)
    m.ram("knee_2", "Cylinder of the front piece", ("boom_2", x + f - .42 * s, up + .86 * h), ("boom_3", x + f + L2 + .10 * s, up + 1.45 * h), r * .85, (None, 1.12 * h), -.080 * s)
    m.put("knee_arm", {"long": .42 * s, "high": .86 * h, "wide": round(.452 * w, 3), "r": .05 * s}, x + f, up, "boom_2", -.080 * s)
    x3 = x + f + L2 + L3
    ear, foot = m.stick(x3, v.stick, s)
    m.ram("stick", "Stick cylinder", ("boom_3", x + f + L2 + .52 * s, up + .74 * h), ear, r, (.40 * h, None))
    m.tip(x3 + v.stick, s, foot)
    m.marks += [("boom", m.at(x + f + .2 * h, up + .1 * h)), ("boom_2", m.at(x + f + .16 * s, up + 1.4 * h)), ("boom_3", m.at(x + f + L2 + .1 * s, up + 1.6 * h)), ("boom_3", m.at(x3))]
    m.feels += [("boom", m.at(x + a * f, c * up - .55 * h, q * yb)) for a, c in ((.25, .2), (.5, .5), (.75, .78), (1.0, 1.0)) for q in BOTH]
    m.hoses(x + .42 * f, up * .35 + h * .42 + .235, "boom", ("boom_3", x3), 0.0, side=.44)
    return m.rig(THREE)


def r_high(v, base) -> Rig:
    """For demolition: a long straight boom, a middle arm, a front arm, a light tool."""
    m = Made(v, base, scale(v))
    s, x = m.s, m.x
    t, B, M, S, h, r = .62 * s, 10.24 * s, 2.04 * s, 5.45 * s, .74 * s, .085 * s
    w = m.w
    m.hinge("boom", "Boom", x, 0.0, "raise")
    m.put("arm_beam", {"long": B, "high": h, "wide": w, "fork": round(.72 * w + .024, 3)}, x)
    low, yb = m.foot(r)
    m.pair("raise", "Boom cylinder", (base, *low), ("boom", x + 2.05 * s, -.10 * s), r, yb)
    m.hinge("boom_2", "Middle arm", x + B, 0.0, "knee")
    m.put("arm_beam", {"long": M, "high": .60 * s, "wide": round(w * .92, 3), "fork": round(.66 * w + .02, 3)}, x + B)
    m.ram("knee", "Cylinder of the middle arm", ("boom", x + B - 2.0 * s, .58 * s), ("boom_2", x + B + .14 * s, .80 * s), r * .9, (.30 * s, .62 * s))
    ear, foot = m.stick(x + B + M, S, t, "Front arm", wide=.58 * w)
    m.ram("stick", "Cylinder of the front arm", ("boom_2", x + B + M - 1.45 * s, .62 * s), ear, r * .75, (.40 * s, None))
    m.tip(x + B + M + S, t, foot)
    m.marks += [("boom", m.at(x + B, .4 * s)), ("boom_2", m.at(x + B + .14 * s, .95 * s)), ("boom_2", m.at(x + B + M))]
    m.feels += [("boom", m.at(x + a * s, -.5 * h, q * yb)) for a in (.8, 1.4, 2.0, 2.8, 3.6, 4.4) for q in BOTH]
    m.hoses(x + 1.1 * s, .82 * s, "boom", ("boom_2", x + B + M), 0.0, back=.58, up=.60)
    return m.rig(HIGH)


def slider(m: Made, x, S, out, t, wide, on_name="Stick, slid out"):
    """A box open on top from ``x`` with another one in it that slides out ``out`` metres: it carries the tool's pin, the linkage and the bucket's cylinder, and is the
    node "stick"."""
    box = m.last
    wide = round(max(wide, .372 * t), 4)                              # (the tool's hose brackets sit on the inner one's sides)
    m.put("slide_box", {"long": S - .62 * t, "wide": wide, "scale": t}, x)
    m.nodes.append(Node("stick", on_name, box, m.at(x), "slide", lambda p, _a: p["out"], (1.0, 0.0, 0.0)))
    m.last = "stick"
    m.put("slide_beam", {"long": S, "wide": wide - .07 * t, "scale": t, "back": max(.12 * S, .50 * t)}, x)
    m.rams.append(Ram("out", "Cylinder that slides it out", (box, m.at(x + .10 * t, -.30 * t)), ("stick", m.at(x + S - .50 * t, -.30 * t)), .045 * t))
    m.marks += [(box, m.at(x, .3 * t))]
    return ("stick", x + max(.12 * S, .50 * t), .62 * t)


def r_slide(v, base) -> Rig:
    """The plain boom; the stick is a box in a box."""
    m = Made(v, base, scale(v))
    s = m.s
    B, S, r = 5.7 * s, v.stick, .075 * s
    x = one_piece(m, B, .16 * B, .62 * s, r)
    m.hinge("stick_box", "Stick", x, 0.0, "stick")
    m.put("slide_tail", {"scale": s, "wide": .44 * .72 * s}, x)
    m.ram("stick", "Stick cylinder", ("boom", m.x + .46 * B, .16 * B + .476 * s), ("stick_box", x - .48 * s, .40 * s), .93 * r, (.39 * s, None))
    foot = slider(m, x, S, slid(v), s, .44 * .72 * s)
    m.tip(x + S, s, foot)
    m.marks += [("stick_box", m.at(x + a * s, c * s, q * .16 * s)) for a, c in ((-.57, .36), (-.51, .48), (-.38, .50)) for q in BOTH]
    slide_oil(m, x, B, S)
    return m.rig(tuple(MOVES[k] for k in (0, 3, 4)) + (Move("out", "Stick slid out", 0.0, slid(v), "m", .05),))


def slide_oil(m, x, B, S):
    """The boom and the stick as they are drawn for real, with every pipe and hose: over the boom's foot and nose, in a loop to the inner box, to the bucket's cylinder."""
    s, k = m.s, B / 5.7
    i = next(i for i, p in enumerate(m.puts) if p.shape == "digger_boom")
    v = m.puts[i].v
    m.puts[i] = Put("slide_boom", {q: v[q] for q in ("long", "high", "wide")} | {"back": round(.43 * B, 4), "up": round(.80 * .16 * B, 4)}, m.puts[i].on, m.puts[i].at, "arm")
    m.put("slide_pipes", {q: v[q] for q in ("long", "high", "wide")} | {"back": round(.46 * B, 4)}, m.x, on="boom")
    box, beam = (next(p.v for p in m.puts if p.shape == q) for q in ("slide_box", "slide_beam"))
    L, w, back = box["long"], box["wide"], beam["back"]
    m.put("slide_lines", {"long": L, "wide": w, "scale": s, "back": back}, x, on="stick_box")
    m.put("slide_ends", {"long": S, "wide": beam["wide"], "scale": s, "back": back}, x, on="stick")
    a, b = loop_ends(L, back, s, w)
    if any(q in dict(m.v.n) for q in ("boom_wide", "leg")):           # from the block between the plates that hold the boom; on a plain one from the deck beside its foot
        start, way = lambda q: m.at(m.x - .32 * s, -.16 * s, q * .15 * s), (-.12, 0, 1)
        for c in [c for c in m.rams if c.id.startswith("raise")]:     # to both of the boom's own cylinders, from the valve before its foot
            r, on = c.r, 1 if c.a[1][1] > m.y else -1
            m.puts.append(Put("foot_pipes", {"r": round(r, 4), "side": on}, m.base, c.a[1], "arm"))
            for j, (u, t, w_) in enumerate(((3.3, .30, 1.0), (2.2, -.30, 1.0))):
                end = (c.a[1][0] + 2.2 * r, c.a[1][1] - on * D.PIPE_IN * r, c.a[1][2] - (1.70 - .84 * j) * r)
                m.lines.append(D.on_barrel(hose(f"ram_hose_{c.id}_{j + 1}", "Hose to the boom's cylinder", m.base, (m.base, end), (1, 0, -.15), (D.BARREL, (u * r, on * t * r, w_ * r)), (0, 0, 1), .0165 * s, 1.0, "walk_hose"), c))
    else:
        start, way = lambda q: m.at(m.x - .14 * s - min(.08, .4 * max(s - 1, 0)), .24 * s + .16, q * .10 * s), (.4, 0, 1)
    ram, over = (next(c for c in m.rams if c.id == i) for i in ("curl", "stick"))
    tap, up = cylinder_tap(.46 * B, B, s)
    for j, q in enumerate(BOTH):
        m.lines += [D.on_barrel(hose(f"stick_ram_hose_{j + 1}", "Hose to the stick's cylinder", "boom", ("boom", m.at(m.x + tap[0], tap[2], q * tap[1])), up, (D.BARREL, (1.9 * over.r, q * .30 * over.r, 1.0 * over.r)), (0, q * .5, 1), .0135 * max(s, .5), 1.10, "walk_hose"), over),
                    hose(f"boom_hose_{j + 1}", "Hose to the boom", m.base, (m.base, start(q)), way, ("boom", m.at(m.x + .47 * k, .584 * s, q * .15 * s)), (-1, 0, -.75), .020 * max(s, .5), 1.05, "walk_hose"),
                    hose(f"stick_hose_{j + 1}", "Hose to the stick", "boom", ("boom", m.at(x - .62 * s, .155 * s, q * (v["wide"] / 2 + .035 * s))), (1, 0, .35), ("stick_box", m.at(x + .445 * s, .26 * s, q * (w / 2 + .045 * s))), (-.25, 0, 1), .0195 * max(s, .5), 1.08, "walk_hose"),
                    hose(f"slide_hose_{j + 1}", "Hose to the stick's inner box", "stick_box", ("stick_box", m.at(x + a[0], a[2], q * a[1])), (0, q * .12, 1), ("stick", m.at(x + b[0], b[2], q * b[1])), (-.45, q * .15, 1), .0165 * max(s, .5), 1.0, "walk_hose"),
                    D.on_barrel(hose(f"curl_hose_{j + 1}", "Hose to the bucket's cylinder", "stick", ("stick", m.at(x + back + .085 * s, .590 * s, q * b[1])), (-.2, 0, 1), (D.BARREL, (1.9 * ram.r, q * .30 * ram.r, 1.0 * ram.r)), (0, q * .5, 1), .0135 * max(s, .5), 1.12, "walk_hose"), ram)]


def slid(v) -> float:
    """How far its stick comes out: what the box inside has to hold on to stays in."""
    return math.floor((v.stick - 1.12 * scale(v)) * .92 * 20) / 20


def r_tele(v, base) -> Rig:
    """A boom that slides out and turns about its own length; there is no stick."""
    m = Made(v, base, scale(v))
    s, x = m.s, m.x
    S, up, out = 4.7 * s, .52 * s, tele_out(v)
    w = .44 * .72 * s
    m.hinge("boom", "Boom", x, 0.0, "raise")
    m.put("tele_cradle", {"long": 2.35 * s, "up": up, "wide": m.w, "r": .47 * s}, x)
    r = .070 * s
    low, yb = m.foot(r)
    m.pair("raise", "Boom cylinder", (base, *low), ("boom", x + 1.95 * s, -.06 * s), r, yb)
    m.hinge("boom_roll", "Boom, turned about its length", x, up, "roll", "x")
    x0 = x + .10 * s
    z0, m.z = m.z, m.z + up                                           # everything from here on lies on the axis it turns about
    m.put("tele_rings", {"r": .47 * s, "wide": w}, x0)
    foot = slider(m, x0, S, out, s, w, "Boom, slid out")
    foot = ("stick", x0 + S - 2.25 * s, .62 * s)
    m.puts[-1].v["back"] = round(S - 2.25 * s, 4)
    m.tip(x0 + S, s, foot)
    m.z = z0
    m.marks += [("boom_roll", (x0 + S - .62 * s, m.y + q * .2 * s, z0 + up + e * .2 * s)) for q in BOTH for e in BOTH]
    m.feels += [("boom", m.at(x + a * s, -.10 * s, q * yb)) for a in (.8, 1.2, 1.6, 2.0, 2.4) for q in BOTH]
    m.lines += [hose(f"boom_hose_{j + 1}", "Hose to the boom", base, (base, m.at(x - .40 * s, .38 * s + .10, q * m.w * .22)), (.4, 0, 1), ("boom", m.at(x - .08 * s, .15 * s, q * m.w * .22)), (-1, 0, .6), .020 * max(s, .5), 1.05) for j, q in enumerate(BOTH)]
    return m.rig((*TELE[:2], Move("out", "Boom slid out", 0.0, out, "m", .05), TELE[3]))


def tele_out(v) -> float:
    return math.floor(3.3 * scale(v) * 20) / 20


def r_shovel(v, base) -> Rig:
    """A front shovel: the stick hangs under the boom's end, its cylinders push it forwards; the tool sits the other way up."""
    m = Made(v, base, scale(v))
    s = m.s
    B, S, r = 4.05 * s, round(2.93 * s, 2), .085 * s
    x = one_piece(m, B, .10 * B, .66 * s, r, .52)
    m.hinge("stick", "Stick", x, 0.0, "stick")
    m.put("shovel_stick", {"long": S, "wide": .40 * .72 * s, "scale": s, "back": .16 * S}, x)
    foot = ("stick", x + .16 * S, -.62 * s)
    y2 = m.w / 2 + .05 * s + r * 1.1
    m.pair("stick", "Stick cylinder", ("boom", x - 2.85 * s, -.36 * s), ("stick", x + .95 * s, -.16 * s), r * .85, y2)
    m.put("cross_pin", {"wide": 2 * y2 + 2.4 * r, "r": .05 * s}, x - 2.85 * s, -.36 * s, "boom")
    m.put("shovel_lug", {"wide": round(m.w * .8, 3), "high": .24 * s, "r": .05 * s}, x - 2.85 * s, -.36 * s, "boom")
    m.tip(x + S, s, foot, -1)
    m.marks += [("stick", m.at(x - .18 * s, .22 * s)), ("boom", m.at(x, .22 * s))]
    m.hoses(*foot_top(m, B, .66 * s), "boom", ("boom", x), .10 * s)
    return m.rig(SHOVEL)


def r_swing(v, base) -> Rig:
    """A small machine's: the boom's foot stands on an upright pin before the frame, so the arm digs beside the machine; one boom cylinder in front."""
    m = Made(v, base, scale(v))
    s = m.s
    B, S, r, h = 5.7 * s * .96, v.stick, .075 * s, .56 * s
    up, xs = .16 * B, m.x + max(.85 * s, .62 * m.w + .45 + .20 * s)                                   # the upright pin
    m.put("swing_nose", {"long": xs - m.x, "high": 1.02 * s, "wide": m.w, "r": .07 * s}, xs, 0.0, base)
    m.hinge("swing", "Boom's foot", xs, 0.0, "swing", "z")
    m.put("swing_post", {"high": 1.02 * s, "wide": m.w, "r": .07 * s, "ahead": .24 * s, "lever": .34 * s}, xs)
    m.rams.append(Ram("swing", "Swing cylinder", (base, m.at(xs - 1.30 * s, -.86 * s, -.33 * s)), ("swing", m.at(xs, -.86 * s, -.34 * s)), .050 * s, (0.0, 0.0, 1.0)))
    m.put("swing_foot", {"r": .050 * s, "high": .20 * s}, xs - 1.30 * s, -.86 * s, base, y=-.33 * s)
    x0 = xs + .24 * s
    m.hinge("boom", "Boom", x0, 0.0, "raise")
    m.put("digger_boom", {"long": B, "high": h, "wide": m.w, "part": 2, "bend": up}, x0)
    m.ram("raise", "Boom cylinder", ("swing", x0 + .22 * s, -.66 * s), ("boom", x0 + .36 * B, up * .92 - .62 * h), r, (None, -.24 * s))
    x = x0 + B
    ear, foot = m.stick(x, S, s)
    m.ram("stick", "Stick cylinder", ("boom", x0 + .46 * B, up + .72 * h), ear, r * .95, (.36 * s, None))
    m.tip(x + S, s, foot)
    m.marks += [("boom", m.at(x0 + .30 * B, up + h * .5)), ("boom", m.at(x))]
    m.feels += [("boom", m.at(x0 + a * B, c * up - .55 * h, q * m.w / 2)) for a, c in ((.12, .2), (.20, .5), (.28, .75), (.36, .95), (.46, 1.0), (.56, 1.0), (.66, .92)) for q in BOTH]
    m.lines += [hose(f"boom_hose_{j + 1}", "Hose to the boom", base, (base, m.at(xs - .16 * s, .22 * s, q * .06 * s)), (.2, 0, 1), ("boom", m.at(x0 + .16 * B, .05 * B + .42 * s, q * .06 * s)), (-1, 0, .1), .018 * max(s, .5), 1.04) for j, q in enumerate(BOTH)]
    m.lines += [hose(f"stick_hose_{j + 1}", "Hose to the stick", "boom", ("boom", m.at(x - .55 * s, .10 * s, q * (m.w / 2 + .05 * s))), (1, 0, .5), ("stick", m.at(x + .55 * s, .16 * s, q * (m.w / 2 + .05 * s))), (-1, 0, 1), .016 * max(s, .5), 1.10) for j, q in enumerate(BOTH)]
    return m.rig(SWING)


# --------------------------------------------------------------------------------------------- their numbers
LONG = (Move("raise", "Boom at", -45.0, 55.0, "°", 1.0, 30.0), Move("stick", "Stick bent", -136.0, -32.0, "°", 1.0, -136.0), MOVES[4])
THREE = (Move("raise", "Boom at", -45.0, 55.0, "°", 1.0, 42.0), Move("knee", "Middle piece bent", -40.0, 5.0, "°", 1.0, -25.0), Move("knee_2", "Front piece bent", -40.0, 5.0, "°", 1.0, -20.0), MOVES[3], MOVES[4])
HIGH = (Move("raise", "Boom at", 15.0, 85.0, "°", 1.0, 60.0), Move("knee", "Middle arm bent", -55.0, 10.0, "°", 1.0, -55.0), Move("stick", "Front arm bent", -130.0, -28.0, "°", 1.0, -120.0), MOVES[4])
TELE = (Move("raise", "Boom at", -50.0, 30.0, "°", 1.0, 8.0), Move("roll", "Boom turned about its length", -110.0, 110.0), Move("out", "Boom slid out", 0.0, 5.0, "m", .05), Move("curl", "Bucket turned", -107.0, 15.0, "°", 1.0, -60.0))
SHOVEL = (Move("raise", "Boom at", -25.0, 55.0, "°", 1.0, 40.0), Move("stick", "Stick bent", -105.0, -25.0, "°", 1.0, -100.0), Move("curl", "Bucket turned", -25.0, 107.0, "°", 1.0, 80.0))
SWING = (Move("swing", "Boom to the left", -50.0, 60.0), *(MOVES[k] for k in (0, 3, 4)))
OUT = Move("out", "Stick slid out", 0.0, 3.0, "m", .05)


# --------------------------------------------------------------------------------------------- their own shapes
def cut_ends(p, L, w, h, tongue, fork, near):
    """A beam's plate with a tongue at its rear pin and a fork at its front one."""
    from ..kit import manifold
    from ._kit import block, solid
    if not near:
        return p
    M = manifold(p) - block(L - .62 * h, L + 2 * h, fork, -3 * h, 3 * h)
    for q in BOTH:
        M = M - block(-2 * h, .62 * h, w, -3 * h, 3 * h).translate((0, q * (w / 2 + tongue / 2), 0))
    return solid(p.name, p.mat, M, 40)


def arm_beam(v):
    """A straight piece from its pin at 0 to the one at ``long``."""
    b, L, h, w = Bench(v), v.long, v.high, v.wide
    o = [(-.24 * h, -.16 * h), (.10 * h, -.40 * h), (.8 * h, -.5 * h), (L - .7 * h, -.40 * h), (L - .02, -.24 * h), (L + .18 * h, 0), (L, .24 * h), (L - .7 * h, .36 * h), (.8 * h, .42 * h), (.10 * h, .34 * h), (-.20 * h, .18 * h)]
    p = plate("BOOM", "body", rounded(o, [min(.10 * h, .05)] * len(o), v.pick(6, 4, 1)), SIDE, -w / 2, w / 2, .010 * min(1, h) if v.near else 0)
    b.add(cut_ends(p, L, w, h, w * .6 / .92, v.fork, v.near), *(pinned(v, "BOOM PIN", (x, 0, 0), w / 2 + .05, .09 * h) for x in (0, L)))
    b.far = [plate("BOOM", "body", o[::2], SIDE, -w / 2, w / 2, 0)]
    return b.done()


def knee_arm(v):
    """Two ears that stand up and back from a hinge at 0: a cylinder's foot ``long`` behind it, ``high`` up."""
    b, L, h, y, r = Bench(v), v.long, v.high, v.wide / 2, v.r
    o = rounded([(.95 * L, .22 * h), (.60 * L, .72 * h), (-L + 1.3 * r, h + 1.5 * r), (-L - 1.5 * r, h + .6 * r), (-L - 1.2 * r, h - 1.6 * r), (-.05 * L, .68 * h), (.40 * L, .22 * h)], r, v.pick(5, 3, 1))
    b.add(*(plate("CYLINDER EAR", "body", o, SIDE, *sorted((q * .085 / .13 * y, q * (.085 / .13 * y + .5 * r))), 0) for q in BOTH), pinned(v, "CYLINDER PIN", (-L, 0, h), y * .95, .8 * r))
    return b.done()


@X.drawn
def slide_tail(v):
    """The rear end of a stick that slides, 0 = its pin: two thick cheeks, the ear of its cylinder behind and above, the plate that closes them."""
    s, w, h = v.scale, v.wide, v.wide / 2
    o = [(-.535, .325), (-.565, .400), (-.490, .485), (-.380, .490), (.10, .262), (.40, .205), (.40, -.205), (.06, -.200), (-.09, -.150)]
    o = rounded(np.array(o) * s, [.07 * s, .07 * s, .07 * s, .10 * s, .3 * s, 0, 0, .16 * s, .10 * s], X.pick(7, 4, 1))
    if not X.near():
        return Model([X.slab("STICK", "body", o, SIDE, -h, h, 0)])
    out = []
    for q in BOTH:
        out.append(X.slab("STICK TAIL", "body", o, SIDE, *sorted((q * .128 * s, q * h)), .005, seg=1))
        for c, r in (((0, 0), .135), ((-.48, .40), .072)):
            prof = [(0, h - .001), (r * s, h - .001), (r * s, h + .008 * s), ((r - .008) * s, h + .014 * s), (0, h + .014 * s)]
            out.append(X.turned("STICK BOSS", "body", prof if q > 0 else [(a, -b) for a, b in prof[::-1]], X.pick(30, 12, 6)).moved(t=(c[0] * s, 0, c[1] * s)))
    out += X.pin("STICK PIN", (0, 0, 0), h + .034 * s, .055 * s, 1, 200) if K.close() else X.pin("STICK PIN", (0, 0, 0), h + .030 * s, .055 * s, 0)
    P = np.array([(-.115, -.105), (-.27, .064)]) * s     # what closes the box behind, between the cheeks
    out.append(X.slab("STICK", "body", np.concatenate([P, X.shifted(P, .014 * s)[::-1]]), SIDE, -.1285 * s, .1285 * s, 0))
    P = np.array([(-.02, .297), (.10, .240), (.215, .216)]) * s
    out.append(X.slab("STICK", "body", np.concatenate([P, X.shifted(P, .014 * s)[::-1]]), SIDE, -.1285 * s, .1285 * s, 0))
    for q in BOTH:                                                    # four grease points in a row, the weld to the box
        out += [X.revolve("GREASE NIPPLE", "brass", [(0, .015), (.003, .014), (.0045, .009), (.0033, .006), (.0055, .004), (.0055, 0)], 8, "z").moved(K._turn((0, q, 0)), ((.20 + .03 * i) * s, q * h, .06 * s)) for i in range(4) if K.close() and q > 0]
        out += X.seam((.385 * s, .200 * s), (.385 * s, -.200 * s), q * (h - .0006), q, .007 * s)
    return Model(every(out))


@X.drawn
def slide_box(v):
    """The outer box, open on top, from its pin at 0 to ``long``: two sides with a flange, a bottom, two collars round it with the pads the inner one slides on."""
    L, w, s = v.long, v.wide, v.scale
    h, x0, t = w / 2, .33 * s, .022 * s
    if not X.near():
        # Keep the channel open even at traffic detail. The inner beam and its cylinder ear slide through it.
        side = [(x0, -.198 * s), (L, -.198 * s), (L, .17 * s), (x0, .19 * s)]
        out = [X.slab("STICK", "body", side, SIDE, *sorted((q * (h - t), q * h)), 0) for q in BOTH]
        out.append(rbox("STICK", "body", (L - x0, w, t), ((L + x0) / 2, 0, -.209 * s), 0))
        m = Model(out)
        m.boxes.append(((L, w, .4 * s), (L / 2, 0, 0)))
        return m
    out, e = [], .0035 if K.close() else 0
    top = lambda x: (.190 - .020 * (x - x0) / (L - x0)) * s           # noqa: E731
    sides = [(x0, -.198 * s), (L, -.198 * s), (L, top(L)), (x0, top(x0))]
    slots = [rounded([(a * L, -.048 * s), (b * L, -.048 * s), (b * L, .048 * s), (a * L, .048 * s)], .0475 * s, X.pick(7, 3, 1)) for a, b in ((.50, .60), (.70, .80))]      # through them one sees the inner one
    for q in BOTH:
        out.append(X.slab("STICK", "body", sides, SIDE, *sorted((q * (h - t), q * h)), e, seg=1, holes=slots))
        a, b = sorted((q * (h - .050 * s), q * (h + .010 * s)))
        out.append(X.slab("STICK FLANGE", "body", [(x0 + .02 * s, top(x0) - .001), (L - .001, top(L) - .001), (L - .001, top(L) + .015 * s), (x0 + .02 * s, top(x0) + .015 * s)], SIDE, a, b, e and .0025, seg=1))
        for k in slots:                                               # a rim welded round each hole
            if K.close():
                out.append(X.slab("STICK", "body", K.grown(k, .012 * s), SIDE, *sorted((q * (h - .001), q * (h + .004))), .0015, seg=1, holes=[k]))
        out += X.bead(np.array([(x0 + .03 * s, top(x0)), (L - .05 * s, top(L))]), q * h, -1, q, .006 * s) + X.bead(np.array([(x0, -.198 * s), (L - .1 * s, -.198 * s)]), q * h, 1, q, .006 * s)
    out.append(X.slab("STICK", "body", [(x0 - .02 * s, -.218 * s), (L, -.218 * s), (L, -.196 * s), (x0 - .02 * s, -.196 * s)], SIDE, -h - .010 * s, h + .010 * s, e, seg=1))
    for x, wide in ((.40 * L, .070 * s), (L - .058 * s, .110 * s)):   # the collars: a band round three sides, turned in over the flange
        z1 = top(x) + .017 * s
        g = X.cross([(-h - .030 * s, -.236 * s), (h + .030 * s, -.236 * s), (h + .030 * s, z1 + .016 * s), (-h - .030 * s, z1 + .016 * s)]) - X.cross([(-h - .001, -.217 * s), (h + .001, -.217 * s), (h + .001, z1), (-h - .001, z1)]) - X.cross([(-h + .052 * s, 0), (h - .052 * s, 0), (h - .052 * s, 1), (-h + .052 * s, 1)])
        M = X.prism(g, FRONT, x - wide / 2, x + wide / 2) - m3.Manifold.batch_boolean([X.prism(X.cross(k), SIDE, -1, 1) for k in slots], m3.OpType.Add)
        out.append(X.solid("STICK COLLAR", "body", M, 35))
        for q in BOTH:
            for z in (-.15, -.02, .11):
                out += X.screw((x, q * (h + .030 * s), z * s), (0, q, 0), .016, "zinc") if K.close() else []
            if x > .6 * L:
                out += X.screw((x + .03 * s, q * (h - .030 * s), z1 + .016 * s), (0, 0, 1), .014, "zinc") if K.close() else []
    for q in BOTH:                                                    # the pads look out of the front end
        out.append(rbox("WEAR PAD", "brass", (.05 * s, .018 * s, .24 * s), (L - .016 * s, q * (h - .031 * s), 0), .002 if K.close() else 0, 1 if K.close() else 0))
    out.append(rbox("WEAR PAD", "brass", (.05 * s, .20 * s, .030 * s), (L - .016 * s, 0, -.172 * s), .002 if K.close() else 0, 1 if K.close() else 0))
    e_ = rounded(np.array([(-.02, -.215), (.27, -.215), (.165, -.325), (.125, -.350), (.075, -.350), (.040, -.320)]) * s, [0, 0, .04 * s, .035 * s, .035 * s, .05 * s], X.pick(5, 2, 1))
    out += X.ear("CYLINDER EAR", e_, .055 * s, .020 * s, r=.003, mat="body")
    out += X.pin("CYLINDER PIN", (.10 * s, 0, -.30 * s), .088 * s, .020 * s, 1, 90)
    m = Model(every(out))
    m.boxes.append(((L, w, .4 * s), (L / 2, 0, 0)))
    return m


@X.drawn
def slide_beam(v):
    """The inner one: a square box, bright where the pads run; the tool's pin at ``long``, the rocker's before it, a bracket for the bucket's cylinder at ``back``."""
    L, w, s, xf = v.long, v.wide, v.scale, v.back
    x0, h, k = min(xf - .10 * s, .39 * s), w / 2, "greypaint"
    top = rounded(np.array([(x0 / s, -.155), (L / s - .62, -.155), (L / s - .06, -.080), (L / s + .072, -.055), (L / s + .072, .055), (L / s - .06, .080), (L / s - .36, .150), (x0 / s, .150)]) * s, [0, .3 * s, .05 * s, .055 * s, .055 * s, .05 * s, .3 * s, 0], X.pick(6, 3, 1))
    if not X.near():
        m = Model([X.slab("STICK", k, top[::1], SIDE, -h, h, 0), X.slab("CYLINDER EAR", k, np.array([(xf / s - .24, .14), (xf / s, .66), (xf / s + .24, .14)]) * s, SIDE, -.09 * s, .09 * s, 0), X.tube("TOOL PIN", "castiron", [(L, -h * 1.3, 0), (L, h * 1.3, 0)], .042 * s, 5)])
        m.boxes.append(((L, w, .3 * s), (L / 2, 0, 0)))
        return m
    out, e = [], .004 if K.close() else 0
    out.append(X.slab("STICK", k, top, SIDE, -h, h, .006 * s if K.close() else .004, seg=X.pick(2, 1, 1)))
    a, b = x0 + .03 * s, L - .66 * s                                  # where the pads run it is bright: a band at the top and at the bottom of both sides, two below
    for q in BOTH:
        for z0, z1 in ((-.138, -.050), (.050, .134)):
            out.append(X.slab("SLIDE TRACK", "worn", [(a, z0 * s), (b, z0 * s), (b, z1 * s), (a, z1 * s)], SIDE, *sorted((q * (h - .002), q * (h + .0008))), 0))
        out.append(X.slab("SLIDE TRACK", "worn", [(a, q * .030 * s), (b, q * .030 * s), (b, q * .125 * s), (a, q * .125 * s)][::q], TOP, -.1558 * s, -.150 * s, 0))
    # the tip: a cast eye wider than the box, the rocker's eye, their pins
    c = D.bits(s)
    out += X.boss("STICK BOSS", (L, 0, 0), h + .040 * s, .082 * s, mat=k) + X.boss("STICK BOSS", (L + c["rocker"][0], 0, c["rocker"][1]), h + .012 * s, .074 * s, mat=k)
    out += X.shim((L, 0, 0), .044 * s, .076 * s, h + .040 * s, h + .046 * s) + X.shim((L, 0, 0), .044 * s, .076 * s, -h - .046 * s, -h - .040 * s)
    out += X.pin("TOOL PIN", (L, 0, 0), h + .098 * s, .042 * s, 1, 90)
    for q in BOTH:
        out += X.seam((L - .20 * s, .112 * s), (L - .20 * s, -.098 * s), q * h, q, .007 * s, k)
    # the bracket: two plates up to the cylinder's pin, a web between them, the edge strip down its back
    p = np.array([(-.25, .145), (-.115, .47), (-.070, .655), (-.035, .690), (.035, .690), (.072, .640), (.090, .50), (.27, .145)]) * s + [xf, 0]
    o = rounded(p, [0, .25 * s, .06 * s, .05 * s, .05 * s, .07 * s, .25 * s, 0], X.pick(6, 3, 1))
    out += X.ear("CYLINDER EAR", o, .073 * s, .024 * s, r=e, mat=k)
    for u, z, r in ((0, .62, .062),):
        for q in BOTH:
            y0 = .096 * s
            prof = [(0, y0), (r * s, y0), (r * s, y0 + .006 * s), ((r - .005) * s, y0 + .010 * s), (0, y0 + .010 * s)]
            out.append(X.turned("CYLINDER EAR", k, prof if q > 0 else [(m_, -n_) for m_, n_ in prof[::-1]], X.pick(26, 10, 6)).moved(t=(xf + u * s, 0, z * s)))
    out += X.pin("CYLINDER PIN", (xf, 0, .62 * s), .122 * s, .026 * s, 1, 300)
    out.append(X.slab("CYLINDER EAR", k, np.array([(-.205, .15), (-.100, .435), (-.088, .430), (-.190, .15)]) * s + [xf, 0], SIDE, -.074 * s, .074 * s, 0))
    out.append(X.slab("CYLINDER EAR", k, np.array([(.075, .36), (.180, .15), (.195, .15), (.088, .365)]) * s + [xf, 0], SIDE, -.074 * s, .074 * s, 0))
    for q in BOTH:
        out += X.bead(np.array([(xf - .24 * s, .1505 * s), (xf + .26 * s, .1505 * s)]), q * .097 * s, 1, q, .006 * s, k)
    # below: the ears of the cylinder that slides it
    xe = L - .50 * s
    o = rounded(np.array([(-.095, -.15), (.15, -.13), (.052, -.32), (.022, -.350), (-.022, -.350), (-.055, -.32)]) * s + [xe, 0], [0, 0, .04 * s, .032 * s, .032 * s, .04 * s], X.pick(5, 2, 1))
    out += X.ear("CYLINDER EAR", o, .055 * s, .020 * s, r=e, mat=k)
    out += X.pin("CYLINDER PIN", (xe, 0, -.30 * s), .088 * s, .020 * s, 1, 90)
    m = Model(every(out))
    m.boxes.append(((L, w, .3 * s), (L / 2, 0, 0)))
    return m


@X.drawn
def slide_boom(v):
    """The excavator's boom in one piece, with the eye of its two cylinders at (``back``, ``up``) and nothing where that one's stick cylinder stands."""
    s, h, lip = v.high / .62, v.wide / 2, .015 * v.high / .62
    kx = v.long / 5.7
    ram, eye = np.array([D.STICK_RAM[0] * kx, D.STICK_RAM[1] * s]), np.array([D.RAISE[0] * kx, D.RAISE[1] * s])

    def gone(p):
        c = (p.V.min(0) + p.V.max(0))[[0, 2]] / 2
        size = np.ptp(p.V, axis=0)[[0, 2]].max()
        return p.name in ("CYLINDER EAR", "BOOM RING") or size < .5 * s and np.linalg.norm(c - ram) < .16 * s and "LIFTING" not in p.name or size < .4 * s and np.linalg.norm(c - eye) < .05 * s
    got = D.boom_one(v)
    out = [p for p in got.parts if not gone(p)]
    if X.near():
        c = (v.back, 0, v.up)
        o = rounded(np.array([(-.17, .20), (-.125, -.050), (-.055, -.108), (.055, -.108), (.125, -.050), (.17, .20), (.09, .245), (-.09, .245)]) * s + [v.back, v.up], [.05 * s, .10 * s, .07 * s, .07 * s, .10 * s, .05 * s, .06 * s, .06 * s], X.pick(6, 3, 1))
        for q in BOTH:                                                # a thick plate on each side with the eye in it, welded round
            out.append(X.slab("BOOM PLATE", "body", o, SIDE, *sorted((q * (h - lip - .004), q * (h - lip + .016 * s))), .005 if K.close() else .003, seg=1))
        out += X.boss("BOOM BOSS", c, h + .012 * s, .092 * s)
    m = Model(out)
    m.boxes, m.far = got.boxes, got.far
    return m


def cylinder_tap(x, long, s) -> tuple:
    """Where the hoses to the stick's cylinder begin on the boom's back, the cylinder's foot ``x`` from the boom's pin: ((x, y, z), the way they go)."""
    kx = long / 5.7
    if s > .8:                                                        # (the large ones have pipes of their own for them)
        return (3.42 * kx + .07 * s, .098 * s, float(np.interp(3.42, *np.array(D.TOP).T)) * s + .092 * s), (0, 0, 1)
    x = x - .26 * s
    return (x, .118 * s, float(np.interp(x / kx, *np.array(D.TOP).T)) * s + .066 * s), (.25, 0, 1)


@X.drawn
def slide_pipes(v):
    """The pipes over the boom's back, with a tap on both for the stick's cylinder, ``back`` from the boom's pin."""
    s = v.high / .62
    got = D.pipes(v)
    out = [p for p in got.parts if not (p.name.startswith("HOSE") and p.name != "HOSE BLOCK" and np.abs(p.V[:, 1]).max() < .14 * s)]
    if X.near() and s <= .8:
        (x, y, z), _way = cylinder_tap(v.back, v.long, s)
        out += every([rbox("VALVE BLOCK", "blackpaint", (.060 * s, .075 * s, .074 * s), (x, q * (y + .012 * s), z - .042 * s), .004 if K.close() else 0, 1 if K.close() else 0) for q in BOTH] + [few(X.tube("HOSE NUT", "zinc", [(x, q * y, z - .010 * s), (x + .004 * s, q * y, z + .010 * s)], .021 * s, 6)) for q in BOTH])
    m = Model(out)
    m.boxes, m.far = got.boxes, got.far
    return m


def loop_ends(v_long, back, s, w) -> tuple:
    """Where the hoses from the outer to the inner box begin and end: ((x, y, z) on the box, on the bracket)."""
    return (.60 * v_long, w / 2 + .048 * s, .235 * s), (back - .055 * s, .122 * s, .40 * s)


@X.drawn
def slide_lines(v):
    """The oil's way on the outer box, 0 = its pin: from the hoses over the boom's nose along both sides to the loops that follow the inner one."""
    L, w, s = v.long, v.wide, v.scale
    h, out = w / 2, []
    if not X.near():
        return Model([])
    a, _b = loop_ends(L, v.back, s, w)
    for q in BOTH:
        y = q * (h + .045 * s)
        out += few(rbox("HOSE BLOCK", "blackpaint", (.075 * s, .050 * s, .060 * s), (.445 * s, q * (h + .024 * s), .225 * s), .004, 1), X.slab("HOSE BLOCK", "blackpaint", np.array([(.41, .10), (.48, .10), (.48, .245), (.41, .245)]) * s, SIDE, *sorted((q * (h - .0005), q * (h + .006))), .002, seg=1))
        out += X.pipe([(.445 * s, y, .195 * s), (.445 * s, y, .125 * s), (a[0], y, .125 * s), (a[0], y, .225 * s)], .0125 * s, .045 * s)
        z = .125 * s
        for x in (.62 * s, .47 * L):
            out += X.clamp((x, q * h, z), (0, q, 0), (1, 0, 0), 1, .03, .0125 * s)
        out += few(rbox("HOSE BLOCK", "blackpaint", (.060 * s, .042 * s, .034 * s), (a[0], q * (h + .034 * s), .205 * s), .003, 1), X.tube("HOSE NUT", "zinc", [(a[0], y, .218 * s), (a[0], y, .238 * s)], .021 * s, 6))
    # the work lamp under the box and its name plate
    out += few(p.moved(*K.against((.88 * L, q * (h + .0006), .03 * s), (0, q, 0))) for q in BOTH for p in K.sticker("load", .13 * s))
    return Model(every(out))


@X.drawn
def slide_ends(v):
    """The oil's way on the inner box, 0 = the stick's pin: from the loops up the bracket to the bucket's cylinder, and along it to the couplings for a tool."""
    L, w, s, xf = v.long, v.wide, v.scale, v.back
    h, out = w / 2, []
    if not X.near():
        return Model([])
    _a, b = loop_ends(L, xf, s, w)
    for q in BOTH:
        y = q * b[1]
        out.append(rbox("HOSE BLOCK", "blackpaint", (.052 * s, .040 * s, .060 * s), (b[0], q * .115 * s, b[2] - .025 * s), .004 if K.close() else 0, 1 if K.close() else 0))
        out += X.pipe([(b[0] + .025 * s, y, b[2] - .03 * s), (b[0] + .10 * s, y, b[2] - .03 * s), (xf + .075 * s, y, .50 * s), (xf + .085 * s, y, .585 * s)], .011 * s, .035 * s)
        x, z = L - .535 * s, -.055 * s                                       # two couplings with their caps, a tap before them
        out.append(rbox("VALVE BLOCK", "blackpaint", (.100 * s, .042 * s, .066 * s), (x, q * (h + .021 * s), z), .004 if K.close() else 0, 1 if K.close() else 0))
        for dz in (-.018, .018):
            a = np.array([x + .050 * s, q * (h + .023 * s), z + dz * s])
            out += [X.tube("COUPLING", "zinc", [a, a + [.022 * s, 0, 0], a + [.023 * s, 0, 0], a + [.044 * s, 0, 0]], [.0115 * s, .0115 * s, .0145 * s, .0145 * s], X.pick(10, 5, 3)), X.tube("COUPLING", "rubber", [a + [.044 * s, 0, 0], a + [.055 * s, 0, 0]], .0155 * s, X.pick(10, 5, 3))]
        out += few(X.tube("TAP", "zinc", [(x, q * (h + .040 * s), z), (x, q * (h + .058 * s), z)], .010 * s, 8), rbox("TAP", "lens_red", (.060 * s, .006 * s, .014 * s), (x + .018 * s, q * (h + .060 * s), z), .002, 1))
    return Model(every(out))


def tele_cradle(v):
    """What the telescopic boom lies and turns in: from the boom's pin at 0 to ``long``; its axis ``up`` above the pin."""
    b, L, up, w, r = Bench(v), v.long, v.up, v.wide, v.r
    o = [(-.10 * L, -.05 * L), (.10 * L, -.11 * L), (.86 * L, -.09 * L), (L, .0), (L, up - r + .02), (.80 * L, up - r + .015), (.72 * L, .0), (.42 * L, .0), (.34 * L, up - r + .015), (.10 * L, up - r + .015), (-.06 * L, .06 * L)]
    b.add(plate("BOOM", "body", rounded(o, .02, v.pick(4, 2, 1)), SIDE, -w / 2, w / 2, .006 if v.near else 0), pinned(v, "BOOM PIN", (0, 0, 0), w / 2 + .05, .06))
    n = v.pick(40, 24, 10)
    for x in (.22 * L, .90 * L):
        b.add(ring_of("BOOM RING", "body", r, r + .07 * r / .47, .16 * r / .47, n).moved(t=(x, 0, up)))
    b.boxes.append(((L, w, .3 * L), (L / 2, 0, 0)))
    return b.done()


def ring_of(name, mat, r0, r1, long, n):
    from ..kit import revolve
    return revolve(name, mat, [(r0, -long / 2), (r1, -long / 2), (r1, long / 2), (r0, long / 2)], n, "x", closed=True)


def tele_rings(v):
    """The two discs round the boom that turn in the cradle; 0 = the box' rear end on the axis."""
    b, r, w = Bench(v), v.r, v.wide
    s = r / .47
    n = v.pick(40, 24, 10)
    for x in (.417 * s, 2.015 * s):
        b.add(ring_of("BOOM DISC", "steel", r - .07 * s, r - .003, .10 * s, n).moved(t=(x, 0, 0)), *(rbox("BOOM RIB", "body", (.05 * s, r - .05 * s - w / 2 + .02 * s, .05 * s), (x, q * (r - .05 * s + w / 2) / 2, 0), .003, 1) for q in BOTH))
    return b.done()


def shovel_stick(v):
    """A front shovel's stick: its pin at 0, the tool's at ``long``; the bucket's cylinder hangs under it from ``back``."""
    from ..kit import manifold
    from ._kit import block, solid
    b, L, w, s, xf = Bench(v), v.long, v.wide, v.scale, v.back
    o = [(-.16 * s, -.12 * s), (.70 * s, -.26 * s), (1.20 * s, -.26 * s), (L * .66, -.16 * s), (L + .02 * s, -.075 * s), (L + .08 * s, 0), (L + .02 * s, .075 * s), (.55 * L, .15 * s), (.10 * L, .18 * s), (-.16 * s, .12 * s)]
    p = plate("STICK", "body", rounded(o, [.04 * s] * len(o), v.pick(8, 5, 1)), SIDE, -w / 2, w / 2, .010 * min(1, s) if v.near else 0)
    if v.near:
        M = manifold(p)
        for q in BOTH:
            M = M - block(L - .56 * s, L + s, (q * .10 * s, q * w) if q > 0 else (-w, -.10 * s), -s, s)
        p = solid("STICK", "body", M, 40)
    b.add(p, pinned(v, "STICK PIN", (0, 0, 0), w / 2 + .07 * s, .055 * s), pinned(v, "TOOL PIN", (L, 0, 0), w / 2 + .07 * s, .042 * s))
    e = rounded([(xf - .14 * s, -.12 * s), (xf - .06 * s, -.68 * s), (xf + .06 * s, -.68 * s), (xf + .20 * s, -.16 * s)], .03 * s, 3)
    b.add(*(plate("CYLINDER EAR", "body", e, SIDE, q * .085 * s - .012 * s, q * .085 * s + .012 * s, 0) for q in BOTH))
    b.far = [plate("STICK", "body", o[::2], SIDE, -w / 2, w / 2, 0)]
    return b.done()


def shovel_lug(v):
    """Under a boom: a plate each side of the middle down to a pin across at 0."""
    b, r, h = Bench(v), v.r, v.high
    b.add(plate("CYLINDER EAR", "body", rounded([(-1.6 * r, -.8 * r), (1.6 * r, -.8 * r), (3.2 * r, h), (-3.2 * r, h)], r * .7, v.pick(5, 3, 1)), SIDE, -v.wide / 2, v.wide / 2, 0))
    return b.done()


def swing_nose(v):
    """Before the frame: what holds the upright pin (0 = the pin at the boom's height), ``long`` back to the machine's own two foot plates."""
    b, L, h, w, r = Bench(v), v.long, v.high, v.wide, v.r
    for z in (-.16 * h, -.84 * h):
        b.add(plate("SWING NOSE", "chassis", rounded([(-L, -w * .55), (-.42 * L, -w * .34), (.5 * r, -2.0 * r), (2.0 * r, 0), (.5 * r, 2.0 * r), (-.42 * L, w * .34), (-L, w * .55)], r, v.pick(6, 4, 1)), TOP, z - .05 * h, z + .05 * h, .003 if v.near else 0))
    b.add(rbox("HOSE BRACKET", "chassis", (.05 * L, .30 * h, .36 * h), (-.20 * h, 0, .05 * h), .003, 1), plate("SWING NOSE", "chassis", [(-1.12 * L, -.89 * h), (-.45 * L, -.89 * h), (-.45 * L, -.11 * h), (-1.12 * L, -.11 * h)], SIDE, -w * .50, w * .50, 0))
    b.boxes.append(((L, w, .8 * h), (-L / 2, 0, -.5 * h)))
    return b.done()


def swing_post(v):
    """The upright part that turns: the boom's pin ``ahead`` of the upright one (0), a lever ``lever`` to the right for its cylinder below."""
    b, h, w, r, a, q = Bench(v), v.high, v.wide, v.r, v.ahead, v.lever
    b.add(tube("SWING PIN", "castiron", [(0, 0, -.93 * h), (0, 0, -.06 * h)], r * .8, v.pick(20, 12, 5)), tube("SWING BOSS", "body", [(0, 0, -.78 * h), (0, 0, -.22 * h)], 1.7 * r, v.pick(24, 14, 6)))
    b.add(plate("SWING POST", "body", rounded([(0, -.77 * h), (a + .04 * h, -.77 * h), (a + .04 * h, -.30 * h), (0, -.24 * h)], .03 * h, v.pick(5, 3, 1)), SIDE, -w * .30, w * .30, .004 if v.near else 0))
    for s in BOTH:
        b.add(plate("SWING CHEEK", "body", rounded([(-.02 * h, -.75 * h), (a + .27 * h, -.75 * h), (a + .31 * h, -.62 * h), (a + .24 * h, -.54 * h), (a + .13 * h, -.20 * h), (a + .13 * h, .04 * h), (a, .12 * h), (a - .12 * h, .05 * h), (-.02 * h, -.24 * h)], .05 * h, v.pick(5, 3, 1)), SIDE, *sorted((s * (w / 2 + .012), s * (w / 2 + .045))), 0), rbox("SWING WEB", "body", (a, w * .24, .40 * h), (a / 2 + .02 * h, s * w * .40, -.52 * h), .003, 1))
    b.add(plate("SWING LEVER", "body", rounded([(-1.6 * r, 0), (-1.0 * r, -q - r), (1.0 * r, -q - r), (1.6 * r, 0)], .8 * r, v.pick(5, 3, 1)), TOP, -.955 * h, -.905 * h, 0), pinned(v, "CYLINDER PIN", (a + .22 / 1.02 * h, 0, -.66 / 1.02 * h), w / 2 + .05, .03 * h), tube("CYLINDER PIN", "castiron", [(0, -q, -.96 * h), (0, -q, -.75 * h)], .35 * r, v.pick(14, 8, 5)), tube("SWING PIN", "castiron", [(0, 0, -.955 * h), (0, 0, -.88 * h)], r, v.pick(20, 12, 5)))
    b.boxes.append(((.4 * h, w, h), (a / 2, 0, -.45 * h)))
    return b.done()


def swing_foot(v):
    """Under the frame: the rear pin of the swing cylinder at 0, ``high`` up to the frame."""
    b, r, h = Bench(v), v.r, v.high
    b.add(*(rbox("CYLINDER EAR", "chassis", (3.2 * r, 2.6 * r, .4 * r), (0, 0, q * 1.35 * r), .003, 1) for q in BOTH), rbox("CYLINDER EAR", "chassis", (.5 * r, 2.6 * r, h + 1.5 * r), (-1.8 * r, 0, (h - 1.5 * r) / 2), .003, 1), tube("CYLINDER PIN", "castiron", [(0, 0, -1.7 * r), (0, 0, 1.7 * r)], .45 * r, v.pick(14, 8, 5)))
    return b.done()


# --------------------------------------------------------------------------------------------- the modules
ASKS = ("n", "arm", "floor", "lifts")
STICK = Number("stick", "Stick", .8, 9.0, .1)
OUTWARDS = {"half": {"raise": (25.0,), "stick": (-90.0,), "curl": (-60.0,)}, "up": {"raise": (50.0,), "stick": (-60.0,), "curl": (-60.0,)}, "out": {"raise": (12.0,), "stick": (-45.0,), "curl": (-50.0,)}}


NO_OIL = tuple(("-tool:" + i, f"A front shovel has no oil pipes along its stick: {what} goes on a digger's plain arm") for i, what in (
    ("hammer", "a hammer"), ("auger", "an auger"), ("compactor", "a compactor"), ("shears", "a pair of shears"), ("grab_sort", "a grab"), ("grab_timber", "a grab"), ("grab_clam", "a grab"), ("grab_peel", "a grab")))


def arm(i, label, rig, moves, work, stands=OUTWARDS, fields=(), often=1.0, **more) -> Arm:
    return Arm(i, label, None, 1, often, ASKS, fields, work=work, rig=rig, moves=moves, head="pins", gives=("digs",), stands=stands, **more)


def shape(i, label, make, *asks) -> Shape:
    return Shape(i, label, make, asks=asks)


MODULES = (
    arm("digger_swing", "Digger arm that swings at its foot", r_swing, SWING, made_for(0, 10.0, "A boom that swings at its foot")((.30, .62, .48)), fields=(STICK,)),
    arm("digger_three", "Digger arm, boom in three pieces", r_three, THREE, made_for(12.0, 40.0, "A boom in three pieces")((.34, .62, .48)), {k: {**q, "knee": (-15.0,), "knee_2": (-15.0,)} for k, q in OUTWARDS.items()}, (STICK,)),
    arm("digger_long", "Long digger arm", r_long, LONG, made_for(14.0, 100.0, "A long arm")((.90, 1.35, 1.10)), {**OUTWARDS, "out": {"raise": (20.0,), "stick": (-45.0,), "curl": (-50.0,)}}, (STICK,), tools=lambda v: .70),
    arm("digger_high", "High arm for demolition", r_high, HIGH, made_for(35.0, 100.0, "A high arm")(), {"half": {"raise": (62.0,), "knee": (-40.0,), "stick": (-90.0,), "curl": (-30.0,)}, "up": {"raise": (82.0,), "knee": (0.0,), "stick": (-30.0,), "curl": (-20.0,)}, "out": {"raise": (62.0,), "knee": (-30.0,), "stick": (-45.0,), "curl": (-30.0,)}}, tools=lambda v: .62),
    arm("digger_slide", "Digger arm, stick slides out", r_slide, (*(MOVES[k] for k in (0, 3, 4)), OUT), made_for(2.0, 40.0, "A stick that slides out")((.44, .62, .50)), fields=(STICK,)),
    arm("digger_tele", "Telescopic boom", r_tele, TELE, made_for(12.0, 40.0, "A telescopic boom")(), {"half": {"raise": (10.0,), "curl": (-60.0,)}, "up": {"raise": (30.0,), "curl": (-60.0,)}, "out": {"raise": (5.0,), "curl": (-60.0,), "out": (2.0,)}}),
    arm("digger_shovel", "Front shovel", r_shovel, SHOVEL, made_for(45.0, 400.0, "A front shovel")(), needs=NO_OIL, stands= {"half": {"raise": (30.0,), "stick": (-80.0,), "curl": (50.0,)}, "up": {"raise": (55.0,), "stick": (-40.0,), "curl": (0.0,)}, "out": {"raise": (15.0,), "stick": (-40.0,), "curl": (25.0,)}}),
    shape("arm_beam", "Straight piece of an arm", arm_beam, "long", "high", "wide", "fork"), shape("knee_arm", "Ears behind a hinge", knee_arm, "long", "high", "wide", "r"), shape("slide_tail", "Rear end of a stick that slides", slide_tail, "scale", "wide"),
    shape("slide_box", "Outer box of a stick", slide_box, "long", "wide", "scale"), shape("slide_beam", "Inner box of a stick", slide_beam, "long", "wide", "scale", "back"), shape("slide_boom", "Boom of a stick that slides", slide_boom, "long", "high", "wide", "back", "up"), shape("slide_pipes", "Pipes on the boom", slide_pipes, "long", "high", "wide", "back"), shape("slide_lines", "Pipes on the outer box", slide_lines, "long", "wide", "scale", "back"),
    shape("slide_ends", "Pipes on the inner box", slide_ends, "long", "wide", "scale", "back"), shape("tele_cradle", "Cradle of a telescopic boom", tele_cradle, "long", "up", "wide", "r"),
    shape("tele_rings", "Discs of a telescopic boom", tele_rings, "r", "wide"), shape("shovel_stick", "Stick of a front shovel", shovel_stick, "long", "wide", "scale", "back"), shape("shovel_lug", "Lug under a boom", shovel_lug, "wide", "high", "r"), shape("swing_nose", "Nose with an upright pin", swing_nose, "long", "high", "wide", "r"),
    shape("swing_post", "Foot of a boom that swings", swing_post, "high", "wide", "r", "ahead", "lever"), shape("swing_foot", "Foot of the swing cylinder", swing_foot, "r", "high"))
