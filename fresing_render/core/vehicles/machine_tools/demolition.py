"""Excavators' tools for demolition (task 0908e): pulverisers, one that turns and a fixed one. Hammer, shears and sorting grab: ``digger_tools.py``.
How each is built: ``_dig.py``; sizes: ``tasks/0908/REF-excavators.md`` part 3."""
from __future__ import annotations

from ._dig import BOTH, SIDE, T, TURN, WEAR, Bench, Move, Node, Ram, Rig, boxed, bright, by, dig_scale, fed, frame, front, lugs, math, mid, np, nut, pieces, pinned, plain, plate, plus, put, rbox, rounded, tube, turner

WIDE = ((6, .24), (14, .42), (22, .52), (35, .70), (50, .85))          # the crushing jaw, to both sides
PIN = (.70, .05)                        # the jaw's pin from where the tool begins: along the stick and across, metres at scale 1


def cone(name, mat, at, r, h, n):
    """A stubby tooth with a flat top, standing on +z."""
    from ._dig import revolve
    return revolve(name, mat, [(0, -.01), (r, -.01), (r, h * .25), (r * .45, h), (0, h)], n, "z", 35).moved(t=at)


def d_pulvbody(v):
    """0 = where the tool begins (its ring, or the head plate): two cheeks and the wide jaw that stands still, below (-z)."""
    b, (s, W, wear, fixed) = Bench(v), v.sizes
    y = .19 * s
    o = rounded([(0, -.25 * s), (.30 * s, -.32 * s), (.80 * s, -.44 * s), (1.50 * s, -.40 * s), (1.62 * s, -.27 * s), (1.58 * s, -.19 * s), (1.02 * s, -.22 * s), (.90 * s, -.08 * s), (.83 * s, .15 * s), (.66 * s, .20 * s), (.30 * s, .17 * s), (0, .25 * s)],
                [.03 * s, .1 * s, .15 * s, .06 * s, .03 * s, .02 * s, .06 * s, .1 * s, .06 * s, .1 * s, .1 * s, .03 * s], v.pick(6, 3, 1))
    b.add(*(plate("PULVERISER CHEEK", "body", o, SIDE, *sorted((q * y, q * (y + .045 * s))), .004 * s if v.near else 0) for q in BOTH))
    b.add(rbox("PULVERISER ROOT", "body", (.06 * s, 2 * y + .10 * s, .56 * s), (.03 * s, 0, 0), .010 * s, 1), rbox("PULVERISER FLOOR", "body", (.74 * s, 2 * y + .02 * s, .04 * s), (.44 * s, 0, -.30 * s), .006 * s, 1))
    # the wide bed with its teeth
    bed = [(.86 * s, -.40 * s), (1.50 * s, -.385 * s), (1.60 * s, -.26 * s), (1.57 * s, -.195 * s), (.98 * s, -.235 * s)]
    b.add(plate("CRUSHING BED", "body", rounded(bed, .02 * s, 2), SIDE, -W / 2, W / 2, .008 * s if v.near else 0))
    if v.near:
        m = bright(v, wear)
        h = (.035 if wear == "worn" else .065) * s
        k = max(2, round(W / (.17 * s)))
        for i, x in enumerate((1.06, 1.23, 1.40)):
            for f in np.linspace(-1, 1, k + i % 2):
                b.add(cone("CRUSHING TOOTH", m, (x * s, f * (W / 2 - .06 * s), (-.235 + (x - 1.0) * .066) * s), .050 * s, h, v.pick(10, 6, 4)))
        b.add(*(plate("BED TIP", m, [(1.53 * s, -.30 * s), (1.62 * s, -.27 * s), (1.60 * s, -.10 * s), (1.55 * s, -.14 * s)], SIDE, a, a + .10 * s, .004 * s) for a in np.linspace(-W / 2, W / 2 - .10 * s, 3)))
        b.add(*(rbox("BAR CUTTER", "steel", (.16 * s, .035 * s, .05 * s), (.97 * s, q * .145 * s, -.13 * s), .004, 1).moved(t=(0, 0, 0)) for q in BOTH))
        b.add(*(plate("CHEEK RIB", "body", [(.10 * s, -.03 * s), (.52 * s, -.12 * s), (.52 * s, -.09 * s), (.10 * s, .0)], SIDE, *sorted((q * (y + .04 * s), q * (y + .07 * s))), 0) for q in BOTH), *(plate("BED RIB", "body", [(.90 * s, -.45 * s), (1.36 * s, -.42 * s), (1.40 * s, -.38 * s), (.90 * s, -.39 * s)], SIDE, a - .015 * s, a + .015 * s, 0) for a in (-W * .36, W * .36)))
    P = (PIN[0] * s, 0, PIN[1] * s)
    b.add(pinned(v, "JAW PIN", P, y + .085 * s, .075 * s), *(tube("PIN COVER", "castiron", [(P[0], q * (y + .04 * s), P[2]), (P[0], q * (y + .07 * s), P[2])], .125 * s, v.pick(28, 16, 6)) for q in BOTH))
    if v.close:
        b.add(*(nut((P[0] + .10 * s * math.cos(a), q * (y + .07 * s) - (.010 * s if q < 0 else 0), P[2] + .10 * s * math.sin(a)), .012 * s, "y") for q in BOTH for a in np.radians(range(0, 360, 60))))
    b.add(tube("CYLINDER PIN", "castiron", [(.06 * s, -y - .06 * s, -.12 * s), (.06 * s, y + .06 * s, -.12 * s)], .045 * s, v.pick(16, 10, 5)))
    b.boxes += [((.9 * s, 2 * y, .5 * s), (.45 * s, 0, -.08 * s)), ((.65 * s, W, .15 * s), (1.25 * s, 0, -.31 * s))]
    return b.done()


def d_pulvjaw(v):
    """The jaw that moves, 0 = its pin, drawn closed: ears, a bent back, a wide block with teeth and a knife for the bars near its pin."""
    b, (s, W, wear) = Bench(v), v.sizes
    o = rounded([(-.27 * s, .20 * s), (-.12 * s, -.09 * s), (.03 * s, -.13 * s), (.20 * s, -.10 * s), (.34 * s, -.09 * s), (.84 * s, -.05 * s), (.93 * s, -.16 * s), (.97 * s, -.10 * s), (.90 * s, .14 * s), (.55 * s, .34 * s), (.10 * s, .36 * s), (-.22 * s, .30 * s)],
                [.05 * s, .06 * s, .08 * s, .04 * s, .03 * s, .03 * s, .01 * s, .02 * s, .1 * s, .2 * s, .15 * s, .05 * s], v.pick(7, 4, 1))
    b.add(*(plate("JAW EAR", "body", o, SIDE, *sorted((q * .105 * s, q * .150 * s)), .004 * s if v.near else 0) for q in BOTH))
    b.add(plate("JAW BACK", "body", rounded([(.10 * s, .12 * s), (.52 * s, .10 * s), (.88 * s, -.02 * s), (.88 * s, .10 * s), (.52 * s, .29 * s), (.14 * s, .31 * s)], .03 * s, 3), SIDE, -.110 * s, .110 * s, 0))
    block = [(.36 * s, .02 * s), (.38 * s, -.085 * s), (.84 * s, -.045 * s), (.90 * s, -.02 * s), (.88 * s, .06 * s)]
    b.add(plate("CRUSHING BLOCK", "body", rounded(block, .02 * s, 2), SIDE, -W * .47, W * .47, .008 * s if v.near else 0))
    if v.near:
        m = bright(v, wear)
        h = (.035 if wear == "worn" else .060) * s
        k = max(2, round(W / (.20 * s)))
        M = np.diag([1.0, 1.0, -1.0])
        for i, x in enumerate((.46, .62, .78)):
            for f in np.linspace(-1, 1, k + (i + 1) % 2):
                b.add(cone("CRUSHING TOOTH", m, (0, 0, 0), .048 * s, h, v.pick(10, 6, 4)).moved(M).moved(t=(x * s, f * (W * .47 - .07 * s), (-.080 + (x - .4) * .085) * s)))
        b.add(*(rbox("BAR CUTTER", "steel", (.22 * s, .020 * s, .05 * s), (.24 * s, q * .095 * s, -.10 * s), .004, 1) for q in BOTH))
        b.add(*(plate("JAW RIB", "body", [(.40 * s, .05 * s), (.86 * s, .05 * s), (.84 * s, .14 * s), (.56 * s, .22 * s)], SIDE, a - .015 * s, a + .015 * s, 0) for a in (-W * .36, W * .36)))
    b.add(tube("CYLINDER PIN", "castiron", [(-.20 * s, -.165 * s, .23 * s), (-.20 * s, .165 * s, .23 * s)], .045 * s, v.pick(16, 10, 5)))
    b.boxes.append(((1.1 * s, W * .8, .3 * s), (.4 * s, 0, .1 * s)))
    return b.done()


OPEN = Move("open", "Tool opened", 0.0, 45.0, "°", 1.0, 20.0)


def pulv(turns: bool):
    def rig(v, base, at):
        s, W = dig_scale(v), by(v, *WIDE)
        if turns:
            top, x = turner(s, base, at, .27)
            C = plus(at, x, 0, mid(s))
            N, on = [Node("tool_ring", "Pulveriser, turning", base, C, "x", lambda p, _a: p["turn"])], "tool_ring"
        else:
            top, C, N, on = plain(s, base, at), front(at, s, .01 * s), [], base
        P = plus(C, PIN[0] * s, 0, PIN[1] * s)
        N.append(Node("jaw", "Pulveriser's jaw", on, P, "y", lambda p, _a: p["open"]))
        Q = [top, put("demolition", "pulvbody", (s, W, v.wear, int(not turns)), on, C), put("demolition", "pulvjaw", (s, W, v.wear), "jaw", P)]
        return Rig([TURN, OPEN] if turns else [OPEN], N, Q, [Ram("jaw", "Pulveriser's cylinder", (on, plus(C, .06 * s, 0, -.12 * s)), ("jaw", plus(P, -.20 * s, 0, .23 * s)), (.055 if turns else .062) * s)])
    return rig


def box(x):
    return boxed(0, lambda v: (x + 1.64) * dig_scale(v), lambda v: by(v, *WIDE) / 2 + .02, lambda v: -.62 * dig_scale(v), lambda v: .62 * dig_scale(v))


MODULES = (
    pieces("demolition", "Tools for demolition", {"pulvbody": d_pulvbody, "pulvjaw": d_pulvjaw}),
    T("pulveriser", "Pulveriser that turns", fed(pulv(True), 4), box(.17), under=0, moves=(TURN, OPEN), fields=(WEAR,), takes=(5.0, 80.0), mass=lambda v: by(v, (6, .35), (14, .80), (22, 1.24), (30, 2.4), (50, 4.0))),
    T("pulveriser_fixed", "Pulveriser, fixed", fed(pulv(False), 2), box(0), under=0, moves=(OPEN,), fields=(WEAR,), takes=(5.0, 80.0), weight=.7, mass=lambda v: by(v, (6, .28), (14, .64), (22, 1.0), (30, 1.9), (50, 3.2))))
