"""The frame under a reach stacker's boom (task 0891e): it turns, shifts to the side, grows from 20 to 40 ft, its four locks turn; with four legs that fold
down on wish, for lifting a lorry's trailer from below. 0 = the middle of the ring it hangs on; the box's upper side is ``TOP_`` below it."""
from __future__ import annotations

from .. import port_kit as X
from ..port_kit import K, drawn, few, pick
from ._kit import BOTH, FRONT, SIDE, TOP, Bench, Field, Move, Node, Option, Ram, Rig, Tool, carries, cross, goods, load_put, math, np, pieces, plus, prism, put, rbox, rounded, solid, tube
from .containers import ACROSS, LOCKS

TOP_ = 1.50                             # the locks' plane, where a box's upper side comes
LO, HI = LOCKS["c20"], LOCKS["c40"]
G = "greypaint"
PUSH = 1.25                             # where the pushing cylinders are held: so far past the middle
RUN, TUBE = .50, .60                    # the shifting tubes: to each side of the middle, and how far down
LEG = (1.30, 1.95, 3.20)                # a leg's hinge along the box, … and its length
UP = np.array([[1.0, 0, 0], [0, 0, -1], [0, 1, 0]])          # what is turned about y stands about z


@drawn
def d_yoke(v):
    """What turns: the ring, a cone, a cross with four sleeves on the tubes."""
    b = Bench(v)
    b.add(X.turned("SLEWING RING", "forged", [(0, -.085), (.57, -.085), (.57, -.0015), (0, -.0015)], pick(56, 18, 8)).moved(UP))
    if K.close():                                                     # its teeth
        n = 60
        q = [p for i in range(n) for a, r in ((0, .570), (.28, .592), (.55, .592), (.83, .570)) for p in [((i + a) * 2 * math.pi / n, r)]]
        b.add(X.slab("SLEWING RING", "greased", [(r * math.cos(a), r * math.sin(a)) for a, r in q], TOP, -.078, -.010, 0))
    b.add(X.turned("RING CONE", G, [(0, -.42), (.36, -.42), (.52, -.12), (.52, -.084), (0, -.084)], pick(48, 16, 8)).moved(UP))
    b.add(X.slab("FRAME CROSS", G, rounded([(-.62, -.78), (.62, -.78), (.62, .78), (-.62, .78)], .06, pick(5, 2, 1)), TOP, -.455, -.415, pick(.006, 0, 0), seg=1))
    if X.near():
        for x in BOTH:
            for y in BOTH:
                b.add(X.turned("SLEEVE", G, [(.076, -.13), (.115, -.13), (.115, .13), (.076, .13)], pick(28, 10, 6)).moved(t=(x * RUN, y * .62, -TUBE)), rbox("SLEEVE SEAT", G, (.13, .20, .10), (x * RUN, y * .62, -.475), 0, 0))
                b.add(*few(X.slab("FRAME RIB", G, [(x * .34, -.42), (x * .60, -.42), (x * .40, -.20)] if x > 0 else [(x * .60, -.42), (x * .34, -.42), (x * .40, -.20)], SIDE, y * .30 - .012, y * .30 + .012, 0)))
        b.add(*(rbox("CYLINDER FOOT", G, (.02, .12, .26), (e * .085, -.50, -.55), .004 if K.close() else 0, 1) for e in BOTH), tube("CYLINDER PIN", "castiron", [(-.10, -.50, -.60), (.10, -.50, -.60)], .024, pick(12, 6, 4)))
    b.boxes = [((1.2, 1.4, .5), (0, 0, -.25))]
    return b.done()


@drawn
def d_middle(v):
    """The middle beam with the two tubes it is shifted along."""
    b, W = Bench(v), 5.30
    z0, z1, h = -1.30, -.84, .56
    near = X.near()
    if not near:
        b.add(rbox("FRAME BEAM", G, (2 * h, W, z1 - z0), (0, 0, (z0 + z1) / 2), 0, 0))
        b.boxes = [((2 * h, W, z1 - z0), (0, 0, (z0 + z1) / 2))]
        return b.done()
    sec = cross([(-h, z0), (h, z0), (h, z1), (-h, z1)]) - cross([(-h + .02, z0 + .02), (h - .02, z0 + .02), (h - .02, z1 - .02), (-h + .02, z1 - .02)])
    b.add(solid("FRAME BEAM", G, prism(sec, SIDE, -W / 2, W / 2), 40))
    for s in BOTH:
        c = cross([(-h - .035, z0 - .030), (h + .035, z0 - .030), (h + .035, z1 + .035), (-h - .035, z1 + .035)]) - cross([(-h + .005, z0 + .005), (h - .005, z0 + .005), (h - .005, z1 - .005), (-h + .005, z1 - .005)])
        for a in (W / 2 - .025, W / 2 - .42):
            b.add(solid("BEAM COLLAR", G, prism(c, SIDE, *sorted((s * a, s * (a + .025)))), 40))
        for q in BOTH:                                                # what holds the tubes
            o = rounded([(q * RUN - .14, z1 - .01), (q * RUN + .14, z1 - .01), (q * RUN + .10, -TUBE + .02), (q * RUN + .06, -TUBE + .11), (q * RUN - .06, -TUBE + .11), (q * RUN - .10, -TUBE + .02)], [0, 0, .05, .06, .06, .05], pick(6, 2, 1))
            b.add(X.slab("TUBE HOLDER", G, o, SIDE, s * 1.86 - .035, s * 1.86 + .035, pick(.006, 0, 0), seg=1), *few(X.turned("TUBE CAP", G, [(0, -.01), (.085, -.01), (.085, .01), (0, .01)], 28).moved(t=(q * RUN, s * 1.905, -TUBE))))
    b.add(*(tube("SHIFT TUBE", "worn", [(q * RUN, -1.86, -TUBE), (q * RUN, 1.86, -TUBE)], .075, pick(24, 10, 6)) for q in BOTH))
    # the shifting cylinder's other end, the box with valves, the cylinders that push the ends out, a lamp in each corner
    b.add(*(rbox("CYLINDER FOOT", G, (.02, .12, .34), (e * .085, 1.62, -.69), .004 if K.close() else 0, 1) for e in BOTH), tube("CYLINDER PIN", "castiron", [(-.10, 1.62, -.60), (.10, 1.62, -.60)], .024, pick(12, 6, 4)), rbox("VALVE BOX", "blackpaint", (.62, .50, .20), (0, -1.76, z1 + .10), .02 if K.close() else 0, 4), rbox("CONTROL BOX", "greypaint", (.30, .50, .18), (-.18, 2.10, z1 + .10), .015 if K.close() else 0, 4))
    for q in BOTH:
        for e in BOTH:                                                # the ears of the cylinder that pushes the end out
            b.add(X.slab("CYLINDER BRACKET", G, rounded([(q * (h - .01), -q * PUSH - .07), (q * (h + .10), -q * PUSH - .07), (q * (h + .16), -q * PUSH), (q * (h + .10), -q * PUSH + .07), (q * (h - .01), -q * PUSH + .07)], [0, .05, .07, .05, 0], pick(5, 2, 1)), TOP, z1 - .16 + e * .075 - .012, z1 - .16 + e * .075 + .012, pick(.003, 0, 0), seg=1))
        b.add(tube("CYLINDER PIN", "castiron", [(q * (h + .10), -q * PUSH, z1 - .27), (q * (h + .10), -q * PUSH, z1 - .05)], .028, pick(14, 7, 4)))
        b.add(*X.pipe([(q * .28, -1.62, z1 + .09), (q * .34, -1.50, z1 + .02), (q * .34, 1.7, z1 + .02), (q * .34, 1.80, z1 - .04), (q * .50, 1.80, z1 - .04)], .013))
        b.add(*few(*[X.clamp((q * .34, y, z1), (0, 0, 1), (0, 1, 0), 2, .045, .012) for y in (-.6, .3, 1.2)]))
        for y in (-1.75, 1.75):                                       # eyes for slings
            b.add(*few(X.slab("LIFTING EYE", "signal", rounded([(y - .10, z0 - .10), (y + .10, z0 - .10), (y + .14, z0 + .05), (y - .14, z0 + .05)], [.07, .07, .01, .01], 6), FRONT, q * (h + .012) - .014, q * (h + .012) + .014, .003, holes=[K.circle(y, z0 - .035, .035, 16)])))
    b.boxes = [((2 * h, W, z1 - z0), (0, 0, (z0 + z1) / 2))]
    return b.done()


@drawn
def d_end(v):
    """The left end: the beam that slides, the cross-beam with its locks' housings. 0 = the middle of the cross-beam at the locks' line."""
    b, (marks,) = Bench(v), v.sizes
    long = 3.95                                                       # long enough to stay in the middle beam at 40 ft; the other end's runs beside it
    near = X.near()
    z0, z1 = -1.255, -.885
    b.add(rbox("SLIDE BEAM", G, (.50, long, z1 - z0), (.262, -long / 2, (z0 + z1) / 2), .006 if K.close() else 0, 1), rbox("END BEAM", G, (1.04, .27, z1 - z0 + .02), (0, 0, (z0 + z1) / 2), 0, 0))
    b.add(*few(*[rbox("SLIDE TRACK", "worn", (.09, long - .3, .003), (.262 + q * .15, -long / 2, z1 + .001), 0, 0) for q in BOTH]))
    e, t = ACROSS / 2 + .135, TOP_ - .055
    o = rounded([(-e, -t), (e, -t), (e, -t + .30), (.62, -.80), (-.62, -.80), (-e, -t + .30)], [.02, .02, .03, .25, .25, .03], pick(8, 3, 1))
    for y in (-.13, .115) if near else ():
        b.add(X.slab("END BEAM", G, o, SIDE, y, y + .016, pick(.004, 0, 0), seg=1))
    b.add(X.slab("END BEAM", G, K.grown(o, -.018) if near else o, SIDE, -.12 if near else -.13, .12 if near else .13, 0))
    out_ = K.plane((0, .1315, 0), (-1.0, 0, 0), (0, 0, 1.0))
    red = marks == "red"
    slope = lambda x: -t + .30 + (e - .02 - x) / (e - .64) * (t - .30 - .80)                                     # noqa: E731    the beam's upper edge
    for q in BOTH:
        a, c = (e - .47, e - .02) if red else (.34, e - .02)
        pane = [(-q * a, -t + .02), (-q * c, -t + .02), (-q * c, slope(c) - .025), (-q * max(a, .66), slope(max(a, .66)) - .025)] + ([] if a >= .66 else [(-q * a, -.835)])
        b.add(*X.stripes("STRIPES", pane if q < 0 else pane[::-1], out_, .10 if red else .12, q * 1.0, ("gasred", "white") if red else ("ink", "signal")))
    for q in BOTH:
        x = q * ACROSS / 2
        b.add(rbox("LOCK HOUSING", G, (.25, .27, .16), (x, 0, -t + .07), .012 if K.close() else 0, 4))
        if near:
            b.add(rbox("LOCK SHOE", "castiron", (.17, .16, .05), (x, 0, -TOP_ + .030), .008 if K.close() else 0, 1), X.turned("LOCK MOTOR", "blackpaint", [(0, 0), (.06, 0), (.06, .13), (.03, .15), (0, .15)], pick(20, 8, 5)).moved(np.array([[1.0, 0, 0], [0, 0, 1], [0, 1, 0]]), (x, -.192, -t + .02)) if K.close() else rbox("LOCK MOTOR", "blackpaint", (.10, .10, .14), (x, -.185, -t + .09), 0, 0))
            b.add(X.slab("GUIDE FLAP", G, rounded([(-.02, -TOP_ - .24), (.05, -TOP_ - .24), (.10, -t), (.10, -t + .20), (-.10, -t + .20), (-.10, -t)], .02, pick(3, 1, 1)), FRONT, x + q * .150 - .009, x + q * .150 + .009, pick(.003, 0, 0), seg=1).moved(t=(0, .02, 0)))
            work(b, f"frame_{'f' if q > 0 else 'b'}", (x * .80, -.19, -t + .10), (0, -.3, -1))
    for sign in BOTH:                                                 # the ears for the cylinder that pushes it, on its own side
        b.add(X.slab("ROD BRACKET", G, rounded([(.50, -.05), (.74, -.05), (.74, -.27), (.68, -.31), (.60, -.27), (.50, -.12)], [0, .02, .05, .05, .04, 0], pick(5, 2, 1)), TOP, -1.0 + sign * .075 - .012, -1.0 + sign * .075 + .012, pick(.003, 0, 0), seg=1))
    b.add(tube("CYLINDER PIN", "castiron", [(.66, -.25, -1.11), (.66, -.25, -.89)], .028, pick(14, 7, 4)))
    b.boxes += [((.50, long, z1 - z0), (.262, -long / 2, (z0 + z1) / 2)), ((2 * e, .26, .40), (0, 0, -t + .2))]
    return b.done()


def work(b, name, at, to):
    m = X.Model([])
    with X.level("light"):
        K.work_lamp(m, name, at, to, (.13, .10, .06), bow=False)
    b.out += m.parts
    b.lamps += m.lamps


@drawn
def d_lock(v):
    """A twist lock, drawn open: its nose along the hole."""
    b = Bench(v)
    b.add(tube("TWIST LOCK", "forged", [(0, 0, .06), (0, 0, -.045)], .026, pick(16, 7, 4)))
    b.add(X.slab("TWIST LOCK", "forged", rounded([(-.030, -.052), (.030, -.052), (.030, .052), (-.030, .052)], .022, pick(7, 2, 1)), TOP, -.095, -.045, pick(.016, 0, 0), seg=4))
    return b.done()


@drawn
def d_leg(v):
    """A leg folded up along the frame, towards its middle; 0 = its hinge, it points to -y."""
    b, (long,) = Bench(v), v.sizes
    o = [(0, .11), (0, -.11), (-long + .15, -.085), (-long + .15, .085)]
    b.add(X.slab("LEG", G, rounded([(-q[0], q[1]) for q in o][::-1], [.05, .02, .02, .05], pick(4, 1, 1)), FRONT, -.055, .055, pick(.008, 0, 0), seg=1).moved(np.diag([1.0, -1.0, -1.0])))
    b.add(X.turned("LEG EYE", G, [(0, -.075), (.13, -.075), (.13, .075), (0, .075)], pick(28, 10, 6)).moved(np.array([[0, 1.0, 0], [-1.0, 0, 0], [0, 0, 1.0]])))
    foot = rounded([(-long + .16, -.10), (-long - .02, -.10), (-long - .02, .10), (-long + .16, .10)], .02, 2)
    b.add(X.slab("LEG SHOE", "signal", foot, FRONT, -.075, .075, pick(.006, 0, 0), seg=1))
    b.boxes = [((.11, long, .2), (0, -long / 2, 0))]
    return b.done()


@drawn
def d_legs_frame(v):
    """What holds the four legs: two beams across the middle one."""
    b, (x0, x1) = Bench(v), v.sizes
    for q in BOTH:
        y = q * LEG[1]
        b.add(X.slab("LEG BEAM", G, [(-x1 - .10, -.82), (x1 + .10, -.82), (x1 + .10, -.76), (-x1 - .10, -.76)], SIDE, y - .14, y + .14, pick(.006, 0, 0), seg=1))
    for a in BOTH:
        for q in BOTH:
            x = a * (x0 if q > 0 else x1)
            for e in BOTH:
                b.add(X.slab("LEG EAR", G, rounded([(q * LEG[1] - .15, -.78), (q * LEG[1] + .15, -.78), (q * LEG[1] + .10, -1.10), (q * LEG[1] - .10, -1.10)], [0, 0, .09, .09], pick(6, 2, 1)), FRONT, x + e * .095 - .012, x + e * .095 + .012, pick(.003, 0, 0), seg=1))
            b.add(tube("LEG PIN", "castiron", [(x - .125, q * LEG[1], -1.0), (x + .125, q * LEG[1], -1.0)], .05, pick(18, 8, 4)))
    return b.done()


def rig(v, base, at):
    lo = LOCKS.get(v.load, LO)
    # (a container it holds says how long it is)
    depth = goods.GOODS[v.load].size[2] if v.load != "none" else .28

    def turn(p, position):
        """Stop the swept corner before it reaches the boom, cab or front wheels."""
        if not p["turn"]:
            return 0.
        x, _, z = position(base, at)
        half = p.get("long", lo) / 2 + abs(p["shift"]) + .20
        end = 1.40 if v.legs_down != "yes" else 1.78
        # The lowest point must pass over the wheels and the moving cab.
        # Release each horizontal stop over the next 350 mm of clear lift.
        bottom = z - TOP_ - depth
        wheel = x - .95 + 24 * max(0., bottom - 2.48)
        cab = x + 2.31 - p.get("cab", 0.) * .0055 + 24 * max(0., bottom - 3.65)
        # Project the distance from the suspension pin to the underside
        # of the boom along its normal. Leave room for the valve block.
        angle = math.radians(p["raise"])
        boom = (.72 + .62 * math.cos(angle)) / max(.001, math.sin(angle))
        space = min(wheel, cab, boom)
        radius = math.hypot(end, half)
        if space < radius:
            limit = math.degrees(math.asin(max(0., space) / radius) - math.atan2(end, half))
        else:
            # Ease into the full arc so an animated lift cannot snap from
            # the tangent angle to a half-turn in a single frame.
            limit = math.degrees(math.atan2(half, end)) + 180 * (space-radius)
        return math.copysign(min(abs(p["turn"]), max(0., limit)), p["turn"])

    N = [Node("frame_turn", "Container frame", base, at, "z", turn), Node("frame_shift", "Container frame, to the side", "frame_turn", at, "slide", lambda p, _a: p["shift"], (0.0, 1.0, 0.0))]
    Q = [put("port_frame", "yoke", (), "frame_turn", at), put("port_frame", "middle", (), "frame_shift", at)]
    for q, name in ((1, "left"), (-1, "right")):
        on = f"frame_{name}"
        P = plus(at, 0, q * LO / 2, 0)
        N.append(Node(on, f"Frame's {name} end", "frame_shift", P, "slide", lambda p, _a, q=q: q * (p.get("long", lo) - LO) / 2, (0.0, 1.0, 0.0)))
        end = put("port_frame", "end", (v.marks,), on, P)
        Q.append(end if q > 0 else half_round(end))
        for e, side in ((1, "front"), (-1, "back")):
            L = plus(P, e * ACROSS / 2, 0, -TOP_)
            N.append(Node(f"lock_{name}_{side}", f"Lock, {name} {side}", on, L, "z", lambda p, _a: p["locks"] if v.load == "none" else 90.0))
            Q.append(put("port_frame", "lock", (), f"lock_{name}_{side}", L))
    rams = [Ram(f"push_{t}", f"Cylinder for the {t} end", ("frame_shift", plus(at, q * .66, -q * PUSH, -1.0)), (f"frame_{t}", plus(at, q * .66, q * (LO / 2 - .25), -1.0)), .058, (1.0, 0.0, 0.0)) for q, t in ((1, "left"), (-1, "right"))]
    rams += [Ram("shift", "Shifting cylinder", ("frame_turn", plus(at, 0, -.50, -.60)), ("frame_shift", plus(at, 0, 1.62, -.60)), .045, (1.0, 0.0, 0.0))]
    moves = [Move("turn", "Frame turned", -125.0, 210.0, "°", 1.0, 0.0), Move("shift", "Frame to the side", -.80, .80, "m", .01, 0.0), *([Move("long", "Between the locks", LO, HI, "m", .001, lo)] if v.load == "none" else []), Move("locks", "Locks turned", 0.0, 90.0, "°", 1.0, 0.0 if v.load == "none" else 90.0)]
    if v.legs_down == "yes":
        x0, x1 = LEG[0] + .06, LEG[0] + .24
        Q.append(put("port_frame", "legs_frame", (x0, x1), "frame_shift", at))
        for a, side in ((1, "front"), (-1, "back")):
            for q, name in ((1, "left"), (-1, "right")):
                L = plus(at, a * (x0 if q > 0 else x1), q * LEG[1], -1.0)
                on = f"leg_{name}_{side}"
                N.append(Node(on, f"Leg, {name} {side}", "frame_shift", L, "x", lambda p, _a, q=q: q * p["legs"]))
                leg = put("port_frame", "leg", (LEG[2],), on, L)
                Q.append(leg if q > 0 else half_round(leg))
        moves.append(Move("legs", "Legs down", 0.0, 90.0, "°", 1.0, 0.0))
    c = goods.GOODS[v.load].size if v.load != "none" else None
    # what must not get into the machine or its boom when it is turned: the ends with their beams, the container's outside
    feels = [(f"frame_{t}", plus(at, x, q * LO / 2 - q * y, z)) for q, t in ((1, "left"), (-1, "right")) for x in np.linspace(-1.28, 1.28, 9) for y in (-.12, .12) for z in (-TOP_, -.85)]
    feels += [("frame_shift", plus(at, x, y, z)) for x in (-.55, .55) for y in np.linspace(-LO / 2, LO / 2, 13) for z in (-1.25, -.85)]
    if c:
        feels += [("frame_shift", plus(at, x, y, -TOP_ - z)) for x in np.linspace(-c[0] / 2, c[0] / 2, 7) for y in np.linspace(-c[1] / 2, c[1] / 2, 25) for z in np.linspace(.02, c[2], 6) if abs(x) > c[0] / 2 - .01 or abs(y) > c[1] / 2 - .01 or z < .03 or z > c[2] - .01]
    return Rig(moves, N, Q + (load_put(v, "frame_shift", plus(at, -c[0] / 2, 0, -TOP_ - c[2])) if c else []), rams, feels=feels)


def half_round(p):
    from ._kit import Put
    return Put(p.shape, p.v, p.on, p.at, p.kind, (1, 1), (-1.0, 0.0, 0.0, 0.0, -1.0, 0.0, 0.0, 0.0, 1.0))


def box(v):
    w = LEG[0] + .30 if v.legs_down == "yes" else 1.30
    if v.load == "none":
        return (-w, -3.10, -TOP_ - .26), (w, 3.10, -.2)
    a, b, c = goods.GOODS[v.load].size
    return (-max(w, a / 2), -b / 2, -TOP_ - c), (max(w, a / 2), b / 2, -.2)


MODULES = (pieces("port_frame", "Container frame that turns", {"yoke": d_yoke, "middle": d_middle, "end": d_end, "lock": d_lock, "leg": d_leg, "legs_frame": d_legs_frame}),
           Tool("port_spreader", "Container frame that turns, 20 to 40 ft", None, weight=5, heads=("frame",), box=box, rig=rig, takes=(30.0, 60.0), mass=9.0,
                moves=(Move("turn", "Frame turned", -125.0, 210.0, "°", 1.0), Move("shift", "Frame to the side", -.80, .80, "m", .01), Move("long", "Between the locks", LO, HI, "m", .001, LO), Move("locks", "Locks turned", 0.0, 90.0, "°", 1.0), Move("legs", "Legs down", 0.0, 90.0, "°", 1.0)),
                fields=(carries("c20", "c40", often=2), Field("marks", "Warning stripes", (Option("red", "Red and white", 2), Option("yellow", "Yellow and black", 2))), Field("legs_down", "Legs for lorry trailers", (Option("no", "None", 5), Option("yes", "Four that fold down", 1))))))
