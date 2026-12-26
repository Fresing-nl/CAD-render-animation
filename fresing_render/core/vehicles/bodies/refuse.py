"""Refuse collector: a round-sided body with pressed ribs, the tailgate with its hopper, packer plates and bin lift (task 0883i)."""
from __future__ import annotations

from ..truck_frame import Body, Field, Option
from ._special import SUB, Shop, loft, math, np, rounded

H = 2.24


def bin_(b, d, y, z, big=False, mat="mark_green"):
    """A wheeled bin, 240 l or 1100 l, its lid towards the truck."""
    w, dp, h = (1.36, 1.05, 1.18) if big else (.58, .72, .98)
    n = b.v.pick(1, 1, 1)
    ring = lambda q, e, zz: np.array([(-(d + dp / 2 + s * (dp / 2 - e)), y + t * (w / 2 - e) * q, zz) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))])     # noqa: E731
    b.add(loft("WASTE BIN", mat, [ring(1, .07, z + .10), ring(1, .015, z + h - .08), ring(1, -.02, z + h - .08), ring(1, -.02, z + h - .03), ring(1, .01, z + h - .03)], True, 30))
    b.box("BIN LID", mat, (d - .04, d + dp + .02), (y - w / 2 - .02, y + w / 2 + .02), (z + h - .025, z + h + .03), .02, 1)
    b.pipe("BIN GRIP", mat, [(d + dp + .01, y - w / 2 + .05, z + h - .04), (d + dp + .07, y - w / 2 + .05, z + h - .02), (d + dp + .07, y + w / 2 - .05, z + h - .02), (d + dp + .01, y + w / 2 - .05, z + h - .04)], .016, 8, bend=.03)
    for q in ((d + dp - .08, w / 2 - .02), (d + dp - .08, -w / 2 + .02)) if not big else ((d + .15, w / 2 - .12), (d + .15, -w / 2 + .12), (d + dp - .15, w / 2 - .12), (d + dp - .15, -w / 2 + .12)):
        b.lathe("BIN WHEEL", "rubber", [(0, -.025), (.10, -.025), (.10, .025), (0, .025)], (q[0], y + q[1], z + .10), "y", 14)
    del n


def make(v):
    b, L = Shop(v), v.length
    gate = 1.62                                                            # the tailgate's length at its foot
    D, W, z0 = L - gate, 2.35, SUB + .02
    up = v.pose == "tipped"
    b.subframe(0, D)
    # ---- the body: a bent skin, ribs of pressed channel round it
    e = 3.2 if v.style == "round" else 9.0
    n = v.pick(64, 36, 14)

    def outline(k=0.0):
        t = np.linspace(0, 2 * math.pi, n, endpoint=False)
        c, s = np.cos(t), np.sin(t)
        return np.stack([(W / 2 - .05 + k) * np.sign(c) * np.abs(c) ** (2 / e), z0 + H / 2 + (H / 2 - .03 + k) * np.sign(s) * np.abs(s) ** (2 / max(e, 4.5))], 1)
    b.shell("REFUSE BODY", "body", [(.10, outline()), (D - .02, outline())], .03, .06)
    square = v.style == "square"                                           # flat sides with many deep channels, or bent sides with few flat ones
    N = max(4, round(D / (.44 if square else .95)))
    ds = np.linspace(.12, D - .08, N + 1)
    for k, d in enumerate(ds):
        end = k in (0, N)
        if b.near or end:
            b.hoop("BODY RIB", "body", d, outline(), .050 if end else .062 if square else .030, .13 if end else .11 if square else .07)
    if b.near and not square:
        for s in (1, -1):                                                 # lengthwise stiffeners between the ribs, the discharge rail
            for z in (z0 + .42, z0 + H * .72):
                y = float(np.interp(z, *zip(*sorted((float(q[1]), float(abs(q[0]))) for q in outline() if q[0] > 0))))
                for p, q in zip(ds, ds[1:]):
                    b.sheet("BODY CREASE", "body", rounded([(p + .10, z - .045), (q - .10, z - .045), (q - .10, z + .045), (p + .10, z + .045)], .03, 2), "side", s * (y - .03), s * (y + .016), .008 if b.close else 0)
    b.box("SIDE SILL", "body", (.05, D - .02), (W / 2 - .16, W / 2), (SUB - .04, SUB + .10), .014, both=True)
    b.sheet("FRONT WALL", "body", rounded([(-1.10, z0 + .1), (1.10, z0 + .1), (1.10, z0 + H - .15), (-1.10, z0 + H - .15)], .12, 4), "front", .02, .05)
    if b.near:
        for y in (-.62, .62):
            b.box("FRONT RIB", "body", (-.0, .03), (y - .05, y + .05), (z0 + .12, z0 + H - .2), .008)
        with b.move("side_door", (.42, W / 2 + .01, 1.0), "z", -110.0, -100.0 if v.doors == "open" else 0.0):       # the way in for service
            b.leaf("SERVICE DOOR", "body", ds[0] + .12, ds[1] - .10, z0 + .62, z0 + 1.42, W / 2 - .018, handle="mid")
    # ---- the tailgate on its hinges at the top
    zt = z0 + H
    gate_now = -78.0 if up else 0.0
    hinge = (D + .02, 0, zt - .02)
    cheek = [(D + .02, z0 - .02), (D + .80, -.44), (D + 1.18, -.52), (L - .06, -.22), (L - .02, .10), (L - .34, .52), (L - .42, 1.32), (D + .78, zt - .02), (D + .30, zt + .10), (D + .02, zt + .06)]
    with b.move("tailgate", hinge, "y", -85.0, gate_now):
        n1 = 4 if b.close else 2
        for s in (1, -1):
            y1, y0 = s * (W / 2 + .01), s * (W / 2 - .05)
            b.sheet("TAILGATE CHEEK", "body", rounded(cheek, [.02, .12, .15, .06, .06, .12, .15, .20, .10, .02], n1 + 1), "side", y0, y1, .010)
            if b.near:                                                    # the cheek's frame stands proud of its field
                inner = [(D + .16, z0 + .12), (D + .86, -.28), (D + 1.12, -.36), (L - .22, -.16), (L - .18, .06), (L - .48, .44), (L - .56, 1.24), (D + .74, zt - .16), (D + .32, zt - .06), (D + .16, zt - .08)]
                b.sheet("TAILGATE RIM", "body", rounded(cheek, [.02, .12, .15, .06, .06, .12, .15, .20, .10, .02], n1 + 1), "side", s * (W / 2 + .008), s * (W / 2 + .042), .008 if b.close else 0, holes=[rounded(inner, .10, n1 + 1)])
                b.beam("TAILGATE RIB", "body", (D + .20, s * (W / 2 + .02), .66), (L - .50, s * (W / 2 + .02), .90), .035, .08)
        # hopper: floor, the sill people load over, the packer behind it, all in the dark
        w = W / 2 - .06
        b.sheet("HOPPER FLOOR", "steel", [(D + .10, z0 + .02), (D + .82, -.40), (D + 1.18, -.48), (L - .08, -.20), (L - .05, .06), (L - .08, .06), (L - .11, -.17), (D + 1.18, -.44), (D + .84, -.36), (D + .12, z0 + .05)], "side", -w, w)
        b.sheet("GATE ROOF", "body", [(D + .02, zt + .05), (D + .30, zt + .09), (D + .78, zt - .03), (L - .43, 1.32), (L - .47, 1.31), (D + .76, zt - .07), (D + .30, zt + .05), (D + .02, zt + .01)], "side", -w, w)
        b.box("LOADING SILL", "rubber" if v.style != "round" else "steel", (L - .10, L - .01), (-w, w), (.02, .13), .02)
        b.sheet("PACKER SLIDE", "steel", [(D + .10, 1.95), (D + .55, 1.72), (D + .92, 1.02), (D + .84, .98), (D + .50, 1.62), (D + .10, 1.80)], "side", -w + .03, w - .03)
        with b.move("packer", (D + .88, 0, 1.0), "y", 90.0, -40.0 if up else 0.0):
            b.sheet("PACKER PLATE", "steel", [(D + .84, 1.05), (D + .94, 1.02), (L - .50, .46), (L - .34, .20), (L - .42, .18), (L - .58, .40)], "side", -w + .03, w - .03)
            for y in (-.8, -.27, .27, .8) if b.near else ():
                b.sheet("PACKER RIB", "steel", [(D + .90, 1.10), (D + 1.02, 1.04), (L - .44, .42), (L - .52, .44)], "side", y - .012, y + .012)
        b.box("HOPPER DARK", "dark", (D + .08, D + .10), (-w, w), (z0 + .05, zt - .1), 0)
        for s in (1, -1):                                                 # the rams that pack
            b.ram((D + .42, s * (W / 2 + .10), 1.95), (D + .95, s * (W / 2 + .10), .98), .045, .4)
            b.box("GRAB RAIL FOOT", "steel", (L - .40, L - .36), (s * (W / 2 + .02) - .02, s * (W / 2 + .02) + .02), (.72, .76), 0)
            b.pipe("GRAB RAIL", "yellow_hose", [(L - .40, s * (W / 2 + .02), .72), (L - .33, s * (W / 2 + .06), .72), (L - .33, s * (W / 2 + .06), 1.22), (L - .42, s * (W / 2 + .02), 1.22)], .018, 8, bend=.05)
            b.panel(L - .30, s * (W / 2 - .02), .58, "-x", .16, .26, "yellow_hose")
        # the bin lift: a comb on two arms
        lift = v.pose == "lift"
        with b.move("bin_lift", (L - .06, 0, .06), "y", 130.0, 0.0):
            with b.move("comb", (L - .02, 0, .10), "y", 130.0, 118.0 if lift else 0.0):
                b.box("LIFT PLATE", "yellow_hose", (L - .01, L + .03), (-1.08, 1.08), (-.40, .04), .006)
                for y in np.linspace(-1.0, 1.0, 15 if b.close else 9) if b.near else ():
                    b.box("LIFT TOOTH", "steel", (L - .005, L + .055), (y - .018, y + .018), (.02, .085), 0)
                for y in (-.55, .55):
                    b.box("LIFT PAD", "rubber", (L + .03, L + .05), (y - .35, y + .35), (-.38, -.30), .006)
                if lift:
                    bin_(b, L + .05, -.55, -.90, False)
                    bin_(b, L + .05, .55, -.90, False, "grey")
            for y in (-.98, .98):
                b.beam("LIFT ARM", "steel", (L - .30, y, -.30), (L - .02, y, .08), .04, .09)
        # lamps up high, the beacons, a camera
        b.box("LAMP BOARD", "body", (L - .46, L - .40), (-1.18, 1.18), (1.32, 1.50), .015)
        for y, nm, kind, mat, fn in ((1.04, "high_turn.L", "indicator", "lens_amber", "left"), (.90, "high_stop.L", "stop", "lens_red", "")):
            b.lamp("HIGH LAMP", nm, kind, (.03, .11, .09), (-(L - .385), y, 1.41), (-1, 0, 0), .01, mat, both=True, function=fn)
        b.work_lamp(L - .37, .30, 1.42, "hopper_work", (-1, 0, -.6))
        for s in (1, -1):
            b.box("STEP", "galv", (L - .10, L + .30), (s * 1.02 - .20, s * 1.02 + .20), (-.60, -.565), .008) if v.step == "yes" and not lift else None
            if v.step == "yes" and b.near and not lift:
                b.beam("STEP ARM", "steel", (L - .30, s * 1.05, -.34), (L + .02, s * 1.05, -.58), .04, .05)
        b.beacon(D + .55, .92, zt + .02, "body_beacon", both=True)
        b.tape_rear(L - .003, .3, 1.05, .05)
    for s in (1, -1):
        b.lathe("GATE HINGE", "steel", [(0, -.08), (.06, -.08), (.06, .08), (0, .08)], (hinge[0], s * .85, hinge[2] + .06), "y", 16)
        b.box("GATE HINGE EYE", "body", (D - .12, D + .06), (s * .85 - .05, s * .85 + .05), (zt - .08, zt + .06), .01)
        t = math.radians(gate_now)
        q = np.array([-(D + .62) + hinge[0], .72 * 0 + 1.55 - hinge[2]])
        f = (hinge[0] - (q[0] * math.cos(t) + q[1] * math.sin(t)), s * (W / 2 + .058), hinge[2] - q[0] * math.sin(t) + q[1] * math.cos(t))
        b.ram((D - .55, s * (W / 2 + .058), .55), f, .036, .6 if up else .35)
        b.box("RAM FOOT", "body", (D - .62, D - .48), (s * (W / 2 + .02) - .03, s * (W / 2 + .02) + .03), (.47, .63), .01)
    if up:                                                                # the plate that pushes the load out
        b.box("PUSH PLATE", "steel", (D - .20, D - .14), (-W / 2 + .15, W / 2 - .15), (z0 + .1, zt - .15), .03, 2)
    b.side_markers(W / 2 + .002, SUB + .02, .5, D - .3)
    b.tape(.3, D - .2, W / 2 + .002, SUB + .075, .03)
    b.boxes = [((D, W, H), (-D / 2, 0, z0 + H / 2)), ((gate * .8, W, 2.3), (-(D + gate * .4), 0, .9))]
    b.logo = [(s, -D / 2, z0 + H * .5, .7 * D, .45 * H, W / 2 - .008) for s in (1, -1)]
    return b.done(1)


def high(v):
    return SUB + .02 + H + .17


MODULE = Body("refuse", "Refuse collector", make, weight=0, hangs=1.45, length=(6.6, 7.8, .05, 7.0), high=high, gives=("closed", "refuse"), usual={"rear": ("lamps",)}, least=lambda v: 5.0,
              fields=(Field("style", "Shape", (Option("round", "Round sides", 6), Option("square", "Square with ribs", 4))),
                      Field("pose", "Stands", (Option("road", "On the road", 9), Option("lift", "Lifting bins", 0), Option("tipped", "Tailgate up", 0))),
                      Field("step", "Steps for the crew", (Option("yes", "Yes", 5), Option("no", "No", 5))), Field("doors", "Service door", (Option("shut", "Shut", 9), Option("open", "Open", 0)))),
              mass=lambda v: 3.0 + .55 * v.bed, asks=("bed",))
