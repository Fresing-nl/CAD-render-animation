"""Telehandlers (task 0891a): the boom beside the cab on a fixed frame, and those whose upper part turns. Sizes: ``tasks/0891/REF-machines.md`` b2 and d,
``tasks/0836/REFERENCES-f1.md``."""
from __future__ import annotations

from ..machine_frame import Klass, Machine, Mount, Plan


def n(wheelbase, width, top, face, rear, r, w, hinge, lift, tip):
    return {"wheelbase": wheelbase, "width": width, "top": top, "face": face, "rear": rear, "r1": r, "w1": w, "r2": r, "w2": w, "hx": hinge[0], "hz": hinge[1], "lift": lift, "tip": tip}


FIXED = (Klass("2_5", "2.5 t, 6 m", 2.5, n(2.30, 1.81, 1.92, .9877, -2.92, .42, .30, (-2.50, 1.46), 6.0, 0), 3), Klass("3_5", "3.5 t, 7 m", 3.5, n(2.75, 2.30, 2.30, 1.75, -3.60, .58, .40, (-3.25, 1.75), 7.0, 0), 4),
         Klass("4", "4 t, 14 – 18 m", 4.0, n(2.85, 2.38, 2.52, 2.2501, -3.85, .615, .40, (-3.42, 1.90), 17.0, 0), 4))
TURNING = (Klass("4", "4 t, 16 m", 4.0, n(2.60, 2.35, 2.90, 2.90, -3.50, .56, .40, (-2.85, 2.42), 16.0, 0), 2), Klass("5", "5 t, 25 m", 5.0, n(3.05, 2.48, 3.05, 3.8417, -4.07, .575, .43, (-3.38, 2.52), 25.0, 0), 3))


def fixed(g) -> Plan:
    wb, W, s, r = g.wheelbase, g.width, g.r1 / .6, g.r1
    dx = -(wb - BASE[g.id])                                           # a longer wheelbase moves the back
    under = .62 * r + .10
    y = -.02 * W / 2.38
    rear = g.rear + dx
    room = (min(wb - 2 * r - .16, 1.60), .37 * W)
    seat = (-r - .10 - room[0] / 2, W / 2 - room[1] / 2 - .02)
    floor = under + .16
    deck = under + .54 * s
    face = g.face
    nose = min(r + .42, max(face - .30 - .20, r + .05))                    # the boom's head comes down in front of it
    bw = .32 * max(.75, min(1.7, (g.lifts / 4.0) ** .4))
    y = min(y, seat[1] - room[1] / 2 - bw / 2 - .10)
    y1 = -W / 2 + .03
    mounts = {"back": Mount((rear + .10, 0.0, under + .56 * s), (-1, 0, 0), W * .26), "hood": Mount((rear + .35, 0.0, under + .77 * s), (0, 0, 1), W * .24)}
    flap = (-wb + r + .12, -r - .14, y1, under + .04, min(g.hz - .35, under + 1.0 * s))
    return Plan(rear, nose, under, floor, deck, seat, room, (g.hx + dx, y, g.hz), bw + .02, face, legs=((r + .10, min(r + .55, nose + .13)),), leg_z=under + .30 * s, mounts=mounts, flap=flap,
                exhaust=(flap[0] + .16, (y1 + y) / 2 - .12, flap[4]), solids=((rear, nose, .42 * W / 2.38, under, deck, False), (-wb - r, r, W / 2, 0.0, 2 * r, False), (seat[0] - room[0] / 2, seat[0] + room[0] / 2, W / 2, floor, g.top, False)))


def turning(g) -> Plan:
    wb, W, r = g.wheelbase, g.width, g.r1
    dx = -(wb - BASE["t" + g.id])
    under = .62 * r + .10
    ring = (round(-.53 * wb, 3), 0.0, round(2 * r + .06, 3))
    floor, deck = ring[2] + .12, ring[2] + .72
    rear = g.rear + dx
    room = (1.45, .38 * W)
    seat = (ring[0] + .55, W / 2 - room[1] / 2 - .03)
    bw = .32 * max(.75, min(1.7, (g.lifts / 4.0) ** .4))
    y = min(0.0, seat[1] - room[1] / 2 - bw / 2 - .16)
    mounts = {"back": Mount((rear - .002, 0.0, floor + .30), (-1, 0, 0), W * .22), "hood": Mount((rear + .45, 0.0, deck - .04), (0, 0, 1), W * .30)}
    xh = seat[0] - room[0] / 2 - .06
    x0 = rear + .8
    return Plan(rear, r + .20, under, floor, deck, seat, room, (g.hx + dx, y, g.hz), bw + .02, g.face, ring=ring, legs=((r + .14, r + .52), (-wb - r - .45, -wb - r - .07)), leg_z=under + .16, mounts=mounts,
                flap=(x0, max(xh - .05, x0 + .3), W * .48, floor + .05, deck - .05), exhaust=(x0 + .15, -.32 * W, deck),
                solids=((-wb - r, r, W / 2, 0.0, ring[2] - .1, False), (rear, seat[0] + room[0] / 2, W / 2, floor, deck - .1, True), (seat[0] - room[0] / 2, seat[0] + room[0] / 2, W / 2, floor, g.top, True)))


BASE = {**{k.id: k.n["wheelbase"] for k in FIXED}, **{"t" + k.id: k.n["wheelbase"] for k in TURNING}}
MODULES = (
    Machine("telehandler", "Telehandler", None, kind=("telehandler", "Telehandler"), sizes=FIXED, plan=fixed, steers=("all", "front"), tyres=("air", "foam"),
            has={"body": ("boom_carrier",), "drive": ("diesel", "electric"), "run": ("four",), "place": ("cabin", "canopy"), "arm": ("boom",), "coupler": ("", "quick"), "tool": ("forks", "forks_move", "forks_turn", "bucket", "clamp_bale", "bale_spikes", "pipe_grab", "jib", "hook", "winch", "basket", "broom", "plough"), "legs": ("", "fold")},
            usual={"size": "4", "things": ("beacon", "work_front", "mirror_l")}, colour="RAL 1007", about="A forklift with a boom that slides out, for rough ground.", often=2.0,
            starts={"compact_6m": ("Compact, 2.5 t, 6 m", dict(paint={"scheme": "one", "c1": "RAL 5012"}, size="2_5", arm_height=6.0, arm_sections="2", tool_long=1.20, things=["beacon", "work_front", "mirror_l"])),
                    "site_17m": ("Building site, 4 t, 17 m", dict(size="4", arm_height=17.0, arm_sections="4", legs="fold", tool_long=1.20, things=["beacon", "work_front", "mirror_l"]))}),
    Machine("telehandler_turning", "Telehandler that turns", None, kind=("telehandler", "Telehandler"), sizes=TURNING, plan=turning, steers=("all", "front"), tyres=("air", "foam"), gives=("turns",),
            has={"body": ("house",), "weight": ("block",), "drive": ("diesel", "electric"), "run": ("four",), "place": ("cabin",), "arm": ("boom",), "coupler": ("", "quick"), "tool": ("forks", "forks_move", "forks_turn", "bucket", "clamp_bale", "bale_spikes", "pipe_grab", "jib", "hook", "winch", "basket", "broom", "plough"), "legs": ("slide",)},
            usual={"size": "5", "things": ("beacon", "work_front", "mirror_l")}, colour="RAL 3020", about="Its cab and boom turn all the way round on four outriggers.", often=1.0,
            starts={"rotating_25m": ("Turning, 5 t, 25 m", dict(size="5", arm_height=25.0, tool_long=1.20, things=["beacon", "work_front", "mirror_l"]))}))
