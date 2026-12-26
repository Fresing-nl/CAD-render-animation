"""One plain machine for each other way of moving (task 0891a): a digger, a wheel loader that bends, a scissor lift, a crawler with a boom on ropes.

They prove the frame; 0891d, f and g make the real ones in files of their own and take these over. Sizes: ``tasks/0891/REF-machines.md`` d and f.
"""
from __future__ import annotations

from ..machine_frame import Klass, Machine, Mount, Plan


def d(wheelbase, width, top, rear, r, shoe, boom, floor, pin):
    return {"wheelbase": wheelbase, "width": width, "top": top, "rear": rear, "r1": r, "w1": shoe, "boom": boom, "floor": floor, "pin": pin}


DIGGERS = (Klass("8", "8 t", 8.0, d(2.20, 2.30, 2.60, -2.75, .33, .45, 3.7, .88, 1.38), 2), Klass("22", "22 t", 22.0, d(3.65, 2.99, 2.96, -4.65, .46, .60, 5.7, 1.10, 1.75), 4), Klass("50", "50 t", 50.0, d(4.40, 3.35, 3.40, -5.75, .56, .60, 7.0, 1.40, 2.15), 1))


def digger(g) -> Plan:
    wb, W, r = g.wheelbase, g.width, g.r1
    ring = (-wb / 2, 0.0, g.floor)
    k = g.boom / 5.7
    floor = g.floor + .12
    hw = .44 * k * (1 if g.arm.startswith("digger") else 1.4)
    room = (min(1.75, 1.45 * max(k, .85)), min(1.0, W * .48 - .20 * hw))
    seat = (ring[0] + .50 * k + .32, W * .48 - room[1] / 2)
    deck = g.floor + .55 + .55 * k
    mounts = {"back": Mount((g.rear - .002, 0.0, g.floor + .5 * (deck - g.floor)), (-1, 0, 0), W * .22), "hood": Mount((g.rear + 1.0 * k, 0.0, deck - .004), (0, 0, 1), W * .28)}
    xh = min(seat[0] - room[0] / 2 - .06, ring[0] + .16 * k - .78 * hw)
    x0 = g.rear + .9
    foot = ring[0] + .16 * k if g.arm != "digger_swing" else seat[0] + room[0] / 2 - .62 * hw - .30      # one that swings stands before the machine
    return Plan(g.rear, r, r * .9, floor, deck, seat, room, (foot, seat[1] - room[1] / 2 - 1.14 * hw - .02, g.pin), hw, 0.0, ring=ring, mounts=mounts, flap=(x0, max(xh - .05, x0 + .3), W * .48, floor + .10, deck - .06), exhaust=(g.rear + 1.0 * k, -.30 * W, deck),
                solids=((-wb - r, r, W / 2, 0.0, 2 * r, False), (g.rear, seat[0] + room[0] / 2, W / 2, g.floor, deck, True), (seat[0] - room[0] / 2, seat[0] + room[0] / 2, W / 2, floor, g.top, True)))


def w(wheelbase, width, top, rear, face, r, tw, ax, az):
    return {"wheelbase": wheelbase, "width": width, "top": top, "rear": rear, "face": face, "r1": r, "w1": tw, "r2": r, "w2": tw, "ax": ax, "az": az}


LOADERS = (Klass("5", "5 t", 5.0, w(2.10, 1.80, 2.50, -3.10, 1.35, .52, .38, -.42, 1.32), 2), Klass("12", "12 t", 12.0, w(3.00, 2.43, 3.27, -4.45, 1.80, .67, .50, -.62, 1.80), 3), Klass("20", "20 t", 20.0, w(3.20, 2.67, 3.38, -4.90, 2.02, .78, .60, -.70, 2.05), 3))


def loader(g) -> Plan:
    wb, W, r = g.wheelbase, g.width, g.r1
    s = r / .75
    under = .45 * s + .05
    floor = 2 * r + .16
    waist = -wb / 2
    room = (1.35 * min(1, s + .1), min(1.45, W * .62))
    seat = (waist - .12 - room[0] / 2, 0.0)
    deck = floor + .62 * s
    mounts = {"back": Mount((g.rear - .002, 0.0, floor + .05), (-1, 0, 0), W * .20), "hood": Mount((g.rear + .55, 0.0, deck - .10), (0, 0, 1), W * .20)}
    return Plan(g.rear, r + .10 * s, under, floor, deck, seat, room, (g.ax, 0.0, g.az), min(W - 2 * g.w1 - .20, 1.15 * s), g.face, waist=waist, mounts=mounts, flap=(-wb + r * .2 - .5, seat[0] - room[0] / 2 - .15, min(W / 2 - g.w2 - .10, .62 * s) + .02, floor, deck - .20),
                exhaust=(g.rear + .75, -.18 * W, deck - .06), solids=((-wb - r, r, W / 2, 0.0, 2 * r, False), (seat[0] - room[0] / 2, seat[0] + room[0] / 2, room[1] / 2, floor, g.top, False)))


def p(wheelbase, width, top, rear, r, tw, arms, lift):
    return {"wheelbase": wheelbase, "width": width, "top": top, "rear": rear, "r1": r, "w1": tw, "r2": r, "w2": tw, "arms": arms, "lift": lift}


SCISSORS = (Klass("6", "0.23 t, 5.6 m", .23, p(1.32, .81, .95, -1.58, .16, .12, 1.55, 5.6), 4), Klass("10", "0.25 t, 9.7 m", .25, p(1.85, 1.17, 1.05, -2.15, .19, .13, 2.10, 9.7), 2), Klass("12r", "0.45 t, 12 m, rough ground", .45, p(2.30, 1.80, 1.55, -2.85, .42, .28, 2.75, 12.0), 1))


def scissor(g) -> Plan:
    wb, W, r = g.wheelbase, g.width, g.r1
    under = max(.07, .5 * r)
    deck = 2 * r + .16
    mid = -wb / 2
    x0 = mid - g.arms / 2
    return Plan(g.rear, -g.rear - wb, under, deck, deck, (mid, 0.0), (g.arms, W), (x0, 0.0, deck + .055), W - .10, x0 + g.arms, flap=(), mounts={"back": Mount((g.rear - .002, 0.0, deck * .6), (-1, 0, 0), W * .3)})


MODULES = (
    Machine("digger", "Digger on tracks", None, kind=("digger", "Digger"), sizes=DIGGERS, plan=digger, gives=("turns",), steers=("skid",),
            has={"body": ("house",), "weight": ("block",), "drive": ("diesel", "electric"), "run": ("tracks",), "place": ("cabin", "canopy"), "arm": ("digger", "digger_swing", "digger_three", "digger_long", "digger_high", "digger_slide", "digger_tele", "digger_shovel"), "coupler": ("", "hitch"), "tilt": ("", "rotor_two", "rotor_one", "rotor_none", "tilt_only"), "under": ("", "low", "gripper"), "thumb": ("", "thumb"), "tool": ("digging", "ditch", "sorting", "hammer", "auger", "compactor", "shears", "magnet", "grab_sort", "grab_timber", "grab_clam", "grab_peel", "")},
            usual={"size": "22", "things": ("work_front", "mirror_l")}, colour="RAL 1003", about="Digs with a bucket on a boom and a stick; everything above the tracks turns.", starts={"digger_22t": ("Digger, 22 t", {})}),
    Machine("rope_crawler", "Crawler with a boom on ropes", None, kind=("rope_crawler", "Crawler with a boom on ropes"), sizes=(Klass("50", "50 t", 50.0, {**d(4.40, 3.35, 3.40, -5.35, .56, .70, 18.0, 1.40, 2.05), "k": 1.0}),), plan=lambda g: digger(_like(g)), gives=("turns",), steers=("skid",),
            has={"body": ("house",), "weight": ("block",), "drive": ("diesel",), "run": ("tracks",), "place": ("cabin",), "arm": ("lattice",)}, usual={"things": ("work_front",)}, colour="RAL 1007", about="A boom of lattice on ropes, for a grab or a hook.",
            starts={"rope_50t": ("Crawler on ropes, 50 t", {})}),
    Machine("wheel_loader", "Wheel loader", None, kind=("wheel_loader", "Wheel loader"), sizes=LOADERS, plan=loader, steers=("bent",), tyres=("air", "foam"),
            has={"body": ("loader",), "drive": ("diesel", "electric"), "run": ("four",), "place": ("cabin", "canopy"), "arm": ("loader",), "coupler": ("", "quick"), "tool": ("bucket", "forks", "forks_move", "forks_turn", "clamp_bale", "coil_ram", "bale_spikes", "pipe_grab", "jib", "hook", "container_frame", "broom", "plough")},
            usual={"size": "12", "things": ("beacon", "work_front", "work_rear")}, colour="RAL 1004", about="Scoops and carries; it bends in the middle to steer.", starts={"loader_12t": ("Wheel loader, 12 t", {})}),
    Machine("scissor", "Scissor lift", None, kind=("scissor", "Scissor lift"), sizes=SCISSORS, plan=scissor, steers=("front",), tyres=("solid", "foam"),
            has={"body": ("scissor",), "drive": ("electric", "diesel"), "run": ("four",), "arm": ("scissor",)}, usual={"size": "6", "things": ()}, colour="RAL 2004", about="A platform that goes straight up.", starts={"scissor_6m": ("Scissor lift, 5.6 m", {})}))


def _like(g):
    g.boom = 7.0
    return g
