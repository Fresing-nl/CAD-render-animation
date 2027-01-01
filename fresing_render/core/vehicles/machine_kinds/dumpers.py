"""The dumpers (task 0891f): the big one that bends behind its cab, the small one of the building site, the one on rubber tracks.

Sizes: ``tasks/0891/REF-machines.md`` f. On the big one the driver sits on the front half: it ``gives`` "trails", so the still node "body" is the cab's half
and the half with the body is the node "tail" that turns.
"""
from __future__ import annotations

from ..machine_frame import Klass, Machine, Mount, Plan


# ------------------------------------------------------------------------------------------------- bent, six wheels
def big(wheelbase, pair, width, top, rear, nose, waist, bed, guard, r, w):
    return {"bed": bed, "guard": guard, "wheelbase": wheelbase, "pair": pair, "width": width, "top": top, "rear": -wheelbase - rear, "nose": nose, "hinge": waist, "r1": r, "w1": w, "r2": r, "w2": w}


BIG = (Klass("25", "25 t", 25.0, big(5.845, 1.67, 2.776, 3.356, 1.610, 2.762, 1.209, 2.817, 3.325, .80, .60), 4), Klass("29", "29 t", 29.0, big(5.845, 1.67, 2.976, 3.366, 1.688, 2.762, 1.209, 2.892, 3.352, .80, .70), 3), Klass("39", "39 t", 39.0, big(6.458, 1.94, 3.430, 3.599, 1.706, 3.100, 1.277, 3.162, 3.570, .94, .75), 2))


def big_plan(g) -> Plan:
    k = g.r1 / .81
    floor = 2 * g.r1 + (.09 if k < 1.05 else .04)
    room = (2.00 * k ** .4, min(1.57, g.width - 2 * g.w1 + .02))
    front = 1.140 * g.nose / 2.762
    seat = (front - room[0] / 2, 0.0)
    deck = floor + .40 * (g.top - floor)
    hinge = (-g.wheelbase - .609 * k ** .3, 0.0, 1.63 * k ** .8)
    return Plan(g.rear, g.nose, .46 * k, floor, deck, seat, room, hinge, g.width, 0.0, waist=-g.hinge,
                mounts={"hood": Mount((front + .55 * k, 0.0, deck - .09 * k), (0, 0, 1), .45 * k)}, exhaust=(front - room[0] - .20 * k, .52 * k, g.top - 1.0))


BENT = Machine("dumper", "Articulated dumper", None, kind=("dumper", "Articulated dumper"), sizes=BIG, plan=big_plan, steers=("bent",), tyres=("air",), gives=("trails",),
               has={"body": ("dumper", "dumper_old"), "drive": ("diesel",), "run": ("six_dumper",), "place": ("haul_cab", "haul_cab_old"), "arm": ("dumper_bed",)},
               usual={"size": "25", "things": ("beacon",)}, colour="RAL 1004", about="Carries earth over rough ground on six wheels; it bends behind the cab and tips to the back.",
               starts={"dumper_25t": ("Articulated dumper, 25 t", {}), "dumper_29t": ("Articulated dumper, 29 t", {"size": "29"}), "dumper_39t": ("Articulated dumper, 39 t", {"size": "39"}),
                       "dumper_old": ("Articulated dumper of the nineties, 25 t", {"body": "dumper_old", "place": "haul_cab_old"})})


# ------------------------------------------------------------------------------------------------- stiff, two axles
ROCK = (Klass("60", "60 t", 60.0, {"wheelbase": 4.30, "width": 4.605, "top": 4.105, "rear": -7.343, "nose": 3.310, "r1": 1.084, "w1": .650, "r2": 1.084, "w2": 1.448, "over1": 4.185, "over2": 4.605}),)


def rock_plan(g) -> Plan:
    k = g.r1 / 1.084
    floor, room = 2.545 * k, (2.02 * k, 1.60 * k)
    return Plan(g.rear, g.nose, .90 * k, floor, floor + .75 * k, (1.400 * k - room[0] / 2, 1.245 * k), room, (-4.870 * k, 0.0, 2.470 * k), g.width, 0.0,
                mounts={"hood": Mount((1.55 * k, -.35 * k, 2.910 * k), (0, 0, 1), .45 * k)}, exhaust=())


RIGID = Machine("rigid_dumper", "Rigid dump truck", None, kind=("rigid_dumper", "Rigid dump truck"), sizes=ROCK, plan=rock_plan, steers=("front",), tyres=("air",),
                has={"body": ("rock_truck",), "drive": ("diesel",), "run": ("four_rock",), "place": ("rock_cab",), "arm": ("rock_bed",)},
                usual={"size": "60"}, colour="RAL 1004", about="Carries rock in a quarry on two axles, twin tyres behind; the bed reaches over the cab and tips to the back.",
                starts={"rigid_dumper_60t": ("Rigid dump truck, 60 t", {})})


# ------------------------------------------------------------------------------------------------- the site's small one
def small(wheelbase, width, long, face, top, bar, tub, room, r, w):
    return {"wheelbase": wheelbase, "width": width, "top": top, "rear": face - long, "face": face, "bar": bar, "tub": tub, "room": room, "r1": r, "w1": w, "r2": r, "w2": w}


SITE = (Klass("1", "1 t", 1.0, small(1.50, .990, 3.10, .79, 2.40, 2.55, 1.115, .93, .36, .25), 2), Klass("1.5", "1.5 t", 1.5, small(1.65, 1.305, 3.30, .83, 2.40, 2.55, 1.335, .98, .3775, .28), 2),
        Klass("3", "3 t", 3.0, small(1.95, 1.73, 3.904, .97, 2.62, 2.778, 1.350, 1.08, .43, .33), 3),
        Klass("6", "6 t", 6.0, small(2.48, 2.28, 4.529, 1.091, 2.993, 3.39, 1.912, 1.20, .521, .42), 3), Klass("9", "9 t", 9.0, small(2.70, 2.463, 5.185, 1.193, 3.243, 3.353, 1.985, 1.24, .59, .50), 2))


def site_plan(g) -> Plan:
    k = g.r1 / .53
    waist = -.44 * g.wheelbase
    floor = 2 * g.r1 + .155 * k
    x1 = waist - {"1": .62, "1.5": .57, "3": .70, "6": .54}.get(g.id, .665) * k
    room = g.room
    seat = (x1 - room / 2, 0.0)
    deck = floor + (.30 + .10 * k if k < 1 else .40 * k)
    back = x1 - room
    on = (g.rear + back) / 2 + .02                                    # on the hood behind the seat
    # what a tub turned to the side while the machine is bent may not go into: the plate he stands on, and the leaning desk with him behind it, or the cab
    desk = tuple((x1 + a, x1 + c + .02, .26, floor + z0, floor + z1, False) for a, c, z0, z1 in ((-.27, -.11, .45, .88), (-.12, .04, .20, .72), (.0, .17, .0, .46), (.10, .23, .0, .24), (.20, .31, .0, .11)))
    him = (*desk, (back, x1 - .48, .45, floor, g.top, False)) if g.place == "roll_bar" else ((back, x1 + .095, g.width / 2, floor, g.top, False),)
    wide = min(g.width / 2 - .10 * k, .98 * k)                        # the platform, its front corners cut off
    solids = (*((g.rear, waist - (.18 + a) * k, half * wide, floor - .10 * k, floor + .03, False) for a, half in ((.0, .37), (.14, .58), (.29, .80), (.43, 1.0))), *him)
    return Plan(g.rear, g.face, .36 * k, floor, deck, seat, (room, min(g.width - .10, 1.70)), (.34 * k, 0.0, .80 * k), g.width, g.face, waist=waist, solids=solids, mounts={"hood": Mount((on, 0.0, deck - .02 * k), (0, 0, 1), .3 * k)},
                exhaust=(back - .10 * k, -.36 * k, deck - .03))


SMALL = Machine("site_dumper", "Site dumper", None, kind=("site_dumper", "Site dumper"), sizes=SITE, plan=site_plan, steers=("bent",), tyres=("air",),
                has={"body": ("site_dumper",), "drive": ("diesel", "electric"), "run": ("four_site",), "place": ("roll_bar", "site_cab", "round_cab"), "arm": ("site_tub", "site_turntable", "site_high")},
                usual={"size": "6", "things": ("beacon",)}, colour="RAL 1003", about="Carries earth over a building site; the tub is in front of the driver and tips forward.",
                starts={"site_dumper_6t": ("Site dumper, 6 t, the tub turns", {"arm": "site_turntable"}), "site_dumper_cab": ("Site dumper, 6 t, with a cab", {"place": "round_cab", "arm": "site_turntable"}), "site_dumper_1t": ("Site dumper, 1 t", {"size": "1"}), "site_dumper_high": ("Site dumper, 1.5 t, that tips high", {"size": "1.5", "arm": "site_high"}),
                        "site_dumper_3t": ("Site dumper, 3 t", {"size": "3"}), "site_dumper_9t": ("Site dumper, 9 t", {"size": "9", "arm": "site_turntable"})})
DUAL = (Klass("6", "6 t", 6.0, small(2.485, 2.23, 4.733, 1.091, 2.945, 3.39, 1.912, 1.55, .521, .42), 3), Klass("9", "9 t", 9.0, small(2.70, 2.42, 5.05, 1.193, 2.945, 3.353, 1.985, 1.55, .59, .50), 2))


def dual_plan(g) -> Plan:
    """The front half is the site dumper's; behind the waist an engine with the driver's place on top of it."""
    k, q = g.r1 / .53, g.r1 / .59
    waist, floor, deck = -.44 * g.wheelbase, 2 * g.r1 + .155 * k, 2 * g.r1 + .155 * k + .47
    x0, x1, w = g.rear + .055, waist - .80 * k, .745 * q + .02
    solids = ((g.rear, waist - .18 * k, .37 * min(g.width / 2 - .10 * k, .98 * k), floor - .10 * k, floor - .02, False), (x0, x1, w, floor - .03, deck, False), (x0 + .2 * q, x1, w - .05, deck, g.top, False),
              (-g.wheelbase - .66 * k, x1, g.width / 2 - .13 * q, floor - .20, floor - .03, False))
    return Plan(g.rear, g.face, .36 * k, floor, deck, ((x0 + .2 * q + x1 - .06) / 2, 0.0), (x1 - x0 - .3 * q, 2 * w - .13), (.34 * k, 0.0, .80 * k), g.width, g.face, waist=waist, solids=solids,
                mounts={"hood": Mount((x0 + .12 * q, 0.0, deck - .01), (0, 0, 1), .4 * k)}, exhaust=())


ROUND = Machine("site_dumper_dual", "Site dumper, the driver's place turns", None, kind=("site_dumper", "Site dumper"), sizes=DUAL, plan=dual_plan, steers=("bent",), tyres=("air",),
                has={"body": ("dual_body",), "drive": ("diesel",), "run": ("four_site",), "place": ("dual_frame", "dual_cab"), "arm": ("site_turntable_dual", "site_tub_dual")},
                usual={"size": "6", "things": ("beacon",)}, colour="RAL 1003", about="It drives with its engine first, like a small truck; seat, wheel and pedals turn round together when the driver tips the tub behind him.",
                starts={"site_dumper_dual_6t": ("Site dumper, 6 t, the driver's place turns", {}), "site_dumper_dual_9t": ("Site dumper, 9 t, the driver's place turns", {"size": "9", "arm": "site_tub_dual"}), "site_dumper_dual_cab": ("Site dumper, 9 t, the driver's place turns, with panes", {"size": "9", "place": "dual_cab"})})


# ------------------------------------------------------------------------------------------------- on rubber tracks
def tracked(gear, k, wheelbase, width, top, rear, face, hood, r, w):
    """``gear`` = whose tracks (``dumper_tracks.GEAR``), ``k`` = its size against the drawing, all else drawn there times ``k``."""
    return {"gear": gear, "k": k, "wheelbase": round(wheelbase * k, 4), "width": width, "top": top, "rear": round(rear * k, 4), "face": round(face * k, 4), "hood": round(hood * k, 4), "bar": top, "tub0": round(-.99 * k if not gear else -1.15 * k, 4),
            "r1": round(r * k, 4), "w1": w, "r2": round(r * k, 4), "w2": w}


WALKED = (Klass("0.7", "0.7 t", .7, tracked(0, .88, .832, .83, 1.20, -1.507, .324, .880, .2265, .180), 3), Klass("1.2", "1.2 t", 1.2, tracked(0, 1.0, .832, .86, 1.28, -1.507, .324, .880, .2265, .190), 3))
TURNED = (Klass("3.7", "3.7 t", 3.7, tracked(1, 1.2, 1.923, 2.00, 2.72, -2.658, 1.008, 1.290, .311, .40), 3),)


def walked_plan(g) -> Plan:
    k = g.k
    return Plan(g.rear, .131 * k, .19 * k, 0.0, g.hood, (g.rear - .10, 0.0), (.50, .60), (.095 * k, 0.0, .480 * k), g.width, g.face, mounts={"hood": Mount((-1.38 * k, .06 * k, g.hood - .008 * k), (0, 0, 1), .25)},
                solids=((-1.505 * k, -1.03 * k, g.width / 2 - .06, .30 * k, .86 * k, False), (-1.0 * k, .10 * k, g.width / 2 - .02, 0.0, .44 * k, False)))


def turned_plan(g) -> Plan:
    k = g.k
    room, x1, floor = (1.25, 1.10), -1.29 * k, .97
    zr = .735 * k
    return Plan(g.rear, g.r1, .35 * k, floor, g.hood, (x1 - room[0] / 2, g.width / 2 - .035 - room[1] / 2), room, (.654 * k, 0.0, .800 * k), g.width, g.face, ring=(-.94 * k, 0.0, zr), mounts={"hood": Mount((x1 - room[0] - .16 * k, -.30 * k, g.hood - .002), (0, 0, 1), .3 * k)},
                exhaust=(x1 - room[0] - .14 * k, -.52 * k, g.hood - .03), solids=((g.rear, x1 - .02, g.width / 2 - .03, zr, g.hood - .03, True), (-2.19 * k, .26 * k, g.width / 2 - .02, 0.0, .66 * k, False)))


TRACKS = (
    Machine("track_dumper", "Tracked dumper", None, kind=("track_dumper", "Tracked dumper"), sizes=WALKED, plan=walked_plan, steers=("skid",),
            has={"body": ("track_small",), "drive": ("diesel", "electric"), "run": ("rubber_tracks",), "place": ("walk_bars",), "arm": ("track_tub", "track_flat")},
            usual={"size": "0.7"}, colour="RAL 2011", about="A small tub on rubber tracks for narrow gates and soft ground; one walks behind it.",
            starts={"track_dumper_07t": ("Tracked dumper, 0.7 t, walked behind", {}), "track_dumper_flat": ("Tracked dumper, 0.7 t, flat bed", {"arm": "track_flat"}), "track_dumper_12t": ("Tracked dumper, 1.2 t, with a step", {"size": "1.2", "place_step": "step"})}),
    Machine("track_dumper_turning", "Tracked dumper that turns", None, kind=("track_dumper", "Tracked dumper"), sizes=TURNED, plan=turned_plan, steers=("skid",), gives=("turns",),
            has={"body": ("track_upper",), "drive": ("diesel",), "run": ("rubber_tracks",), "place": ("track_roof", "roll_bar", "site_cab", "round_cab"), "arm": ("track_tub", "track_flat")},
            usual={"size": "3.7", "things": ("beacon",)}, colour="RAL 2011", about="Carries earth over soft ground on rubber tracks; everything above them turns, so it tips to any side.",
            starts={"track_dumper_37t": ("Tracked dumper, 3.7 t, its top turns", {}), "track_dumper_cab": ("Tracked dumper, 3.7 t, with a cab", {"place": "site_cab"})}))

GREAT = (Klass("10", "10 t", 10.0, tracked(2, 1.0, 3.764, 2.90, 3.036, -4.481, 1.472, 2.395, .530, .75), 3),)


def great_plan(g) -> Plan:
    k = g.k
    return Plan(g.rear, 1.472 * k, .613 * k, 1.281 * k, g.hood, (.6045 * k, .61 * k), (1.735 * k, 1.61 * k), (-3.7715 * k, 0.0, 1.2355 * k), g.width, 0.0,
                mounts={"hood": Mount((.55 * k, -.84 * k, g.hood - .004), (0, 0, 1), .3 * k)}, exhaust=())


HAULED = Machine("track_dumper_cab_10t", "Tracked dumper with a cab", None, kind=("track_dumper", "Tracked dumper"), sizes=GREAT, plan=great_plan, steers=("skid",),
                 has={"body": ("track_haul",), "drive": ("diesel",), "run": ("rubber_tracks",), "place": ("track_cab",), "arm": ("track_bed_back",)},
                 usual={"size": "10", "things": ("beacon",)}, colour="RAL 1007", about="Carries ten tonnes over soft ground: a cab beside the engine in front, a bed behind that tips to the back.",
                 starts={"track_dumper_10t": ("Tracked dumper with a cab, 10 t", {})})

MODULES = (BENT, RIGID, SMALL, ROUND, *TRACKS, HAULED)
