"""The reach truck (task 0891c): legs with load wheels, the battery and the driver's place behind the mast, the driver sitting sideways; its mast slides
out between the legs. Sizes: ``tasks/0891/REF-trucks.md``."""
from __future__ import annotations

import numpy as np

from ..machine_frame import Arm, Body, Mount, Place, Run, Shape
from ..machine_arm import Move, Put, Ram
from . import _lift as L, _service, reach_service as service
from ._kit import Number
from ._lift import FLAT, FRONT, SIDE, TOP, K, ball_box, bolt, circle, drawn, few, pin, rbox, rect, revolve, rounded, shell, slab, soft, tube, turned
from .lift_mast import GAP, STAGES, Way, height, stand

ASKS = ("wheelbase", "width", "rear", "floor", "deck", "top", "under", "tyre_r", "tyre_w", "rear_r", "face", "lifts", "seat", "room", "nose")


def lines(v) -> dict:
    """x of its walls: the rear cover's front, the battery's back and front; the half width; the legs' inner side."""
    x1, l, y = v.seat[0], v.room[0], v.width / 2
    return {"rear": v.rear, "tower": x1 - l / 2, "battery": x1 + l / 2, "front": v.nose, "y": y, "leg": y - .175, "nose": v.tyre_r + .05}


def slide_y(width: float) -> float:
    """Half the distance between the two cylinders that slide the mast: beside the lifting cylinders, whatever the width."""
    return round(min(.30, (width - .47) / 2 - .10), 4)


@drawn("body")
def chassis(m, v):
    q = lines(v)
    X0, X1, X2, X3, y, u, f, D = q["rear"], q["tower"], q["battery"], q["front"], q["y"], v.under, v.floor, v.deck
    r = .15
    plan = soft([(X0, -y), (X3, -y), (X3, y), (X0, y)], [r, .03, .03, r])
    # ---- the frame all round, low, with the step cut in at the left
    step = [(soft([(X1 + .015, f - .17), (X2 - .015, f - .17), (X2 - .015, f + .5), (X1 + .015, f + .5)], .035), SIDE, y - .13, y + .1, .014), (circle(-v.wheelbase, 0, .205, 32), TOP, -.1, 2 * v.rear_r + .04)]
    c = slide_y(v.width)
    step += [(rect(s * c - .05, .125, s * c + .05, .26, .02, 3), FRONT, min(X1 - .02, X3 - .80), X3 + .1) for s in L.BOTH]              # the cylinders that slide the mast
    if v.full:
        step.append((rect(-.083, .09, .083, .38, .01, 3), FRONT, X3 - .23, X3 + .1))
    m.add(shell("CHASSIS", "greypaint", [(plan, TOP, u, 2.0), (soft([(X0, u + .03), (X0 + .06, u), (X3, u), (X3, f + .02), (X0, f + .02)], .025), SIDE, -y - .1, y + .1)], .018, holes=step))
    # Flat reduction stage below the floor, vertical motor behind the seat.
    if v.full:
        m.add(tube("REDUCTION GEAR", "castiron", [(-v.wheelbase, 0, .357), (-v.wheelbase, 0, .391)], .142, 36),
              tube("DRIVE MOTOR", "castiron", [(X0+.121, 0, .39), (X0+.121, 0, .747)], .087, 36))
    else:
        m.add(turned("DRIVE MOTOR", "castiron", [(0, 2 * v.rear_r - .003), (.075, 2 * v.rear_r - .003), (.110, 2 * v.rear_r + .03), (.110, f + .1), (0, f + .1)], 30 if m.near else 7).moved(L.UP, (-v.wheelbase, 0, 0)))
    if not v.full:
        # ---- the cover over the drive at the back, its top falling to the seat
        tower = soft([(X0, f + .010), (X1 - .002, f + .010), (X1 - .002, D - .03), (X1 - .055, D), (X0 + .10, D + .012), (X0 + .012, D - .10)], [.01, .01, .05, .05, .10, .12])
        m.add(shell("REAR COVER", "body", [(plan, TOP, 0, 3), (tower, SIDE, -y - .1, y + .1)], .035,
                    holes=[(rect(-y * .62, f + .20, y * .62, D - .17, .06, 5), FRONT, X0 - .05, X0 + .012, .012)]))
        if m.near:
            m.add(L.vents((X0 + .010, 0, (f + D) / 2 + .02), (-1, 0, 0), (0, -1, 0), y * 1.16, .16, 6))
            m.add(L.seam((X0 + .15, y + .0005, f + .17), (X1 - .02, y + .0005, f + .17), (0, 1, 0)))
            L.badge(m, (X0 - .001, 0, f + .125), (-1, 0, 0), .052)
        top = soft([(X0 + .10, -y + .10), (X1 - .05, -y + .06), (X1 - .05, y - .06), (X0 + .10, y - .10)], [.09, .03, .03, .09])
        m.add(slab("COVER TOP", "plastic", top, TOP, D - .01, D + .022, .008))
        # ---- the battery between the driver and the mast, on rollers, its cover
        m.add(shell("BATTERY COVER", "body", [(rect(X2, -y + .004, X3, y - .004, .02, 4), TOP, 0, 3), (soft([(X2, f + .010), (X3, f + .010), (X3, D - .05), (X3 - .04, D), (X2 + .03, D), (X2, D - .03)], [.01, .01, .04, .04, .03, .03]), SIDE, -2, 2)], .022,
                    holes=[(rect(X2 + .05, D - .20, X3 - .05, D - .13, .03, 5), SIDE, y - .02, y + .1, .006)], both_=True))
        m.add(slab("BATTERY LID", "plastic", rounded([(X2 + .025, -y + .03), (X3 - .035, -y + .03), (X3 - .035, y - .03), (X2 + .025, y - .03)], .03, 4), TOP, D - .008, D + .014, .007))
        if m.near:
            for s in L.BOTH:
                m.add(L.seam((X2 + .03, s * (y - .0035), f + .10), (X3 - .03, s * (y - .0035), f + .10), (0, s, 0)), slab("HANDLE POCKET", "dark", rect(X2 + .055, D - .195, X3 - .055, D - .135, .025, 4), SIDE, *sorted((s * (y - .021), s * (y - .019))), 0))
            L.signs(m, [("warn", .055, (X2 + .07, y - .003, f + .19), (0, 1, 0)), ("hook", .040, (X3 - .06, y - .003, f + .19), (0, 1, 0)), ("warn", .055, (X2 + .07, -y + .003, f + .19), (0, -1, 0))])
            n = "FR R%d" % round(v.lifts * 10)
            m.logo = []
            for s in L.BOTH:
                L.signs(m, [(n, .044, ((X2 + X3) / 2, s * (y - .0025), f + .32), (0, s, 0))])
    # ---- the wall behind the seat, on the right
    m.add(shell("SIDE PANEL", "body", [(soft([(X1 - .03, f), (X2 + .03, f), (X2 + .03, D - .02), (X2 - .08, D - .09), (X1 + .08, D - .09), (X1 - .03, D - .02)], [.01, .01, .02, .08, .08, .02]), SIDE, -y + .012, -y + .045)], .012))
    m.add(L.mat_of(X1 + .01, X2 - .01, -y + .05, y - .135, f + .012), rbox("STEP MAT", "rubber", (X2 - X1 - .06, .11, .010), ((X1 + X2) / 2, y - .072, f - .167), .003, 1))
    # ---- the legs with their load wheels
    n0, i = q["nose"], q["leg"]
    z1 = 2 * v.tyre_r + .035
    leg = soft([(X3 - .05, .075), (n0 - .10, .055), (n0 - .02, .070), (n0, .13), (n0 - .015, z1 - .05), (n0 - .09, z1 - .005), (X3 + .20, z1), (X3 + .02, z1 + .07), (X3 - .05, z1 + .07)], [.01, .04, .03, .05, .05, .06, .10, .06, .01])
    hole = (soft([(-v.tyre_r - .028, 0), (v.tyre_r + .028, 0), (v.tyre_r + .028, v.tyre_r * 1.5), (v.tyre_r * .5, 2 * v.tyre_r + .018), (-v.tyre_r * .5, 2 * v.tyre_r + .018), (-v.tyre_r - .028, v.tyre_r * 1.5)], .04), SIDE, i - .1, y - .028, .006)
    m.two(shell("LEG", "greypaint", [(leg, SIDE, i, y - .004)], .014, holes=[hole]))
    if m.near:
        yw = (i + y - .03) / 2
        start, stop = X3 - .04, n0 - .033
        m.two(slab("LEG RAIL", "greased", rect(start, .095, stop, .22, .004, 2), SIDE, i - .006, i + .002, .001),
              [rbox("LEG RAIL", "blackpaint", (stop-start, .046, .012), ((start+stop)/2, i-.025, z), .002, 1) for z in (.102, .215)],
              turned("AXLE CAP", "zinc", [(0, .012), (.020, .012), (.024, .008), (.024, 0), (0, 0)], 26).moved(t=(0, y - .004, v.tyre_r * .985)), pin((0, i + .01, v.tyre_r * .985), (0, y - .02, v.tyre_r * .985), .018), few(bolt((-.045, y - .004, v.tyre_r * .985 + .045), (0, 1, 0), .009)))
        m.two(rbox("REFLECTOR STRIP", "lens_amber", (.05, .004, .022), (n0 - .13, y - .003, z1 - .055), .002, 1))
        assert yw
    m.box(X0, X3, y, u, f), m.box(X0, X1, y, f, D), m.box(X2, X3, y, f, D)
    for s in L.BOTH:
        m.box(X3, n0, .085, .05, z1, s * (y - .0875))


@drawn("cab")
def place(m, v):
    """The guard, the seat turned to the left, the small wheel on the cover at the driver's left hand, levers and screen at the right."""
    q = lines(v)
    X0, X1, X2, X3, y, f, D = q["rear"], q["tower"], q["battery"], q["front"], q["y"], v.floor, v.deck
    L.guard(m, [(X3 - .045, D + .012), (X3 - .045, v.top - .025)], [(X0 + .16, D + .02), (X0 + .11, v.top - .30), (X0 + .19, v.top - .025)], y - .035, v.top, .055, .050, 11, inset=.05, along=True)
    x, ys = v.seat
    if v.full:
        for sign, side in ((1, "L"), (-1, "R")):
            at = (X0+.087, sign*(y-.055), v.top-.203)
            K.work_lamp(m, "guard." + side, at, (-1, 0, -.26), (.115, .085, .054))
            m.add(rbox("LAMP BASE", "blackpaint", (.065, .128, .012), (X0+.122, at[1], at[2]-.06), .005, 1),
                  tube("LIGHT CABLE", "rubber", [(X0+.14, at[1], at[2]), (X0+.161, at[1], at[2]+.025), (X0+.158, at[1], at[2]+.08)], .005, 8))
        # Bring the belt anchors above the two decks. Leave room beside
        # the narrow squab for its buckle and suspension valves.
        m.add(rbox("SEAT PLINTH", "interior", (.386, .42, .25), (x, ys+.065, f+.144), .015, 3),
              _service.driver((x-.004, ys, f+.269), 90, .48, cushion_width=.390))
    else:
        m.add(L.seat((x, ys, f + .185), 90, .94), rbox("SEAT BOX", "plastic", (.40, .40, .19), (x, ys - .02, f + .10), .02, 4))
    if m.near:
        m.add(L.pedals((x, y - .30, f + .012), 90))
    # ---- the wheel on its cap
    c = np.array([X1 - .115, .13, D + .075])
    a = np.linspace(0, 2 * np.pi, 40 if m.close else 20 if m.near else 7, endpoint=False)
    R = L.turn_z(90) @ np.array([[.985, 0, -.17], [0, 1, 0], [.17, 0, .985]])
    m.add(tube("STEERING WHEEL", "rubber", np.stack([.115 * np.cos(a), .115 * np.sin(a), 0 * a], 1), .012, 10 if m.close else 6, closed=True).moved(R, c),
          turned("COLUMN", "plastic", [(0, .055), (.05, .055), (.062, .045), (.085, 0), (0, 0)], 26, 40).moved(L.UP, (c[0], c[1], D + .018)))
    m.steer = (tuple(c.tolist()), tuple(R[:, 2].tolist()))
    if m.light:
        return
    m.add([p.moved(R, c) for p in (slab("STEERING WHEEL", "plastic", rounded([(-.11, -.026), (.11, -.026), (.11, .026), (-.11, .026)], .02, 4), FLAT, -.012, .004, .005), revolve("STEERING KNOB", "plastic", [(0, .050), (.012, .049), (.020, .040), (.020, .030), (.010, .016), (.010, 0), (0, 0)], 20, "z").moved(t=(.07, .085, .008)))])
    # ---- the console at the right hand
    yc = y - .30
    m.add(shell("CONSOLE", "plastic", [(soft([(yc - .19, D + .005), (yc + .15, D + .005), (yc + .15, D + .035), (yc + .06, D + .085), (yc - .10, D + .095), (yc - .19, D + .06)], [.01, .01, .02, .05, .05, .03]), FRONT, X2 + .015, X2 + .165)], .016, h=.009),
          slab("ARMREST PAD", "vinyl", rounded([(X2 + .03, yc - .18), (X2 + .15, yc - .18), (X2 + .15, yc - .03), (X2 + .03, yc - .03)], .03, 5), TOP, D + .088, D + .112, .010))
    for k, xx in enumerate((X2 + .045, X2 + .080, X2 + .115)):
        m.add([p.moved(t=(xx, yc + .055, D + .080)) for p in (revolve("LEVER BOOT", "rubber", [(0, .020), (.009, .018), (.013, .006), (.014, 0)], 16, "z"), revolve("LEVER", ("plastic", "plastic", "gasred")[k], [(0, .062), (.008, .061), (.012, .054), (.011, .042), (.006, .030), (.005, .015)], 14, "z"))])
    m.add(few([revolve("SWITCH", "gasred", [(0, .020), (.015, .019), (.018, .014), (.012, .008), (.010, 0)], 20, "z").moved(t=(X2 + .10, yc + .125, D + .040))]))
    m.add(L.screen((X2 + .06, y - .10, D + .32), (-.75, -.55, .12), .17, .12, (X2 + .10, y - .075, D + .015)))
    m.add(L.grab(m, [(X1 - .05, y - .05, D + .02), (X1 - .05, y - .05, D + .14), (X1 - .17, y - .07, D + .16), (X1 - .19, y - .07, D + .02)], .011))


@drawn("arm")
def sled(m, v):
    """What the mast stands on: a frame across between the legs, its rollers in their rails. x = 0 the mast's back."""
    w, d, s = v.wide / 2, v.long, v.r
    holes = [rect(-w * .40, .13, w * .40, .24, .03, 5), *[rect(q * slide_y(2 * w + .37) - .045, .135, q * slide_y(2 * w + .37) + .045, .245, .02, 3) for q in L.BOTH]]
    m.add(slab("MAST SLED", "blackpaint", rect(-w + .05, .085, w - .05, .285, .02, 4), FRONT, -d, -d + .014, .004, holes=holes if m.near else ()),
          *[rbox("MAST SLED", "blackpaint", (d - .034, 2 * w - .27, .018), (-d / 2 - .007, 0, z), .004, 1) for z in (.094, .276)])
    m.two(rbox("MAST SLED CHEEK", "blackpaint", (d + .15, .022, .17), (-d / 2 + .075, w - .046, .185), .006, 1))
    if m.near:
        for x in (-d + .035, .060):
            m.two(pin((x, w-.066, .158), (x, w+.002, .158), .012))
            m.two(turned("SLED ROLLER", "greased", [(0, -.015), (.046, -.015), (.050, -.013), (.050, .013), (.046, .015), (0, .015)], 30 if m.close else 14).moved(t=(x, w - .013, .158)))
    m.box(-d, 0, w, .08, .28)


def way(v) -> Way:
    s = .80 + .12 * (v.lifts - 1.4)
    return Way(3, "full", v.height or 6.2, s, .115 + .015 * (v.lifts - 1.4), .050 + .004 * (v.lifts - 1.4), min(v.arm_wide - .10, .84), min(.746, v.arm_wide - .145), tilt=(), reach=True, nod=True)


def work(v):
    bad = []
    if v.height and v.lifts < 1.5 and v.height > 8.6:
        bad.append(("The lightest reach truck lifts to 8.6 m", ("height",)))
    return {"height": round(float(v.height or 6.2), 3)}, bad


def rig(v, base):
    o = way(v)
    r = stand(v, base, o)
    x0 = r.nodes["mast"].at[0]
    out = .577 if v.lifts == 1.6 else .57 + .065 * (v.lifts - 1.4)
    r.puts.insert(0, Put("reach_sled", {"wide": round(v.arm_wide, 3), "long": .095, "r": round(o.s, 3)}, "reach", (x0, 0.0, 0.0), "arm"))
    c = slide_y(v.arm_wide + .37)
    r.rams += [Ram(f"reach_{t}", f"Cylinder that slides the mast, {t}", (base, (x0 - .88, q * c, .19)), ("reach", (x0 - .053, q * c, .19)), .026) for q, t in ((1, "left"), (-1, "right"))]
    r.moves = [Move("lift", "Forks at", 0.0, o.lift, "m", .01, .08), Move("reach", "Mast slid out", 0.0, round(out, 3), "m", .001), MOVES[2], MOVES[3]]
    service.fit(r, v, base, lines(v))
    return r


MOVES = (Move("lift", "Forks at", 0.0, 10.5, "m", .01, .08), Move("reach", "Mast slid out", 0.0, .70, "m", .01), Move("tilt", "Forks tilted back", -2.0, 4.0, "°", .5), Move("side", "Forks to the left", -.05, .05, "m", .01))


def wheels(v):
    y = v.width / 2
    return [(0.0, y - .098, True, False, False, False), (-v.wheelbase, .0, False, True, True, False)]


MODULES = (
    Body("reach", "Reach truck", chassis, full=True, asks=ASKS), Shape("reach_sled", "Mast's sled", sled, asks=("wide", "long", "r")),
    Place("reach_seat", "Sitting sideways, a guard over it", place, full=True, asks=ASKS, mounts=lambda v: {"roof_rear": Mount((v.rear + .19, 0.0, v.top), half=v.width / 2 - .12), "roof_front": Mount((lines(v)["front"] - .045, 0.0, v.top), half=v.width / 2 - .12)}),
    Run("reach_wheels", "One wheel that drives and steers, load wheels in the legs", asks=("wheelbase", "width"), wheels=wheels, steers=("rear",), angle={"rear": 85.0}, wheel="poly_wheel", beam=False),
    Arm("reach_mast", "Mast that slides out", None, asks=(*ASKS, "arm_wide"), work=work, rig=rig, moves=MOVES + service.MOVES, high=lambda v: height(way(v)), wide=.70, gives=("lifts_forks",),
        stands={"half": {"lift": .5, "reach": 1.0}, "up": {"lift": 1.0}, "out": {"reach": 1.0, "lift": .4}}, fields=(Number("height", "Lifts to", 4.5, 10.5, .05),)))
assert GAP and STAGES and ball_box and circle
