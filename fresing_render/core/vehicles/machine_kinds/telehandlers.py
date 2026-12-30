"""Telehandlers (task 0891a): the boom beside the cab on a fixed frame, and those whose upper part turns. Sizes: ``tasks/0891/REF-machines.md`` b2 and d,
``tasks/0836/REFERENCES-f1.md``."""
from __future__ import annotations

from ..machine_frame import Klass, Machine, Mount, Plan
from ..machine_parts import telehandler_17


def n(wheelbase, width, top, face, rear, r, w, hinge, lift, tip, **more):
    return {"wheelbase": wheelbase, "width": width, "top": top, "face": face, "rear": rear, "r1": r, "w1": w, "r2": r, "w2": w, "hx": hinge[0], "hz": hinge[1], "lift": lift, "tip": tip, **more}


def site(width, top, face, lift, front, back):
    """One chassis under all three: the shorter booms bring the nose and the counterweight in. ``front`` / ``back`` = where it ends (metres from the front axle)."""
    return n(2.75, width, top, face, back, .645, .41, (-3.79, 2.0), lift, 0, front=front, back=back)


SITE = (Klass("3_5", "3.5 t, 12 m", 3.5, site(2.35, 2.59, 1.62, 12.3, .90, -4.225), 3), Klass("4_14", "4 t, 14 m", 4.0, site(2.35, 2.59, 1.94, 13.8, 1.0, -4.30), 4), Klass("4", "4 t, 17 m", 4.0, site(2.44, 2.69, 1.94, 16.7, 1.0, -4.325), 5))
TURNING = (Klass("4", "4 t, 16 m", 4.0, n(2.60, 2.35, 2.90, 2.90, -3.50, .56, .40, (-2.85, 2.42), 16.0, 0), 2), Klass("5", "5 t, 25 m", 5.0, n(3.05, 2.48, 3.05, 3.8417, -4.07, .575, .43, (-3.38, 2.52), 25.0, 0), 3))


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
    return Plan(rear, r + .20, under, floor, deck, seat, room, (g.hx + dx, y, g.hz), bw + .02, g.face, ring=ring, legs=((r + .14, r + .52), (-wb - r - .39, -wb - r - .05)), leg_z=under + .16, mounts=mounts,
                flap=(x0, max(xh - .05, x0 + .3), W * .48, floor + .05, deck - .05), exhaust=(x0 + .15, -.32 * W, deck),
                solids=((-wb - r, r, W / 2, 0.0, ring[2] - .1, False), (rear, seat[0] + room[0] / 2, W / 2, floor, deck - .1, True), (seat[0] - room[0] / 2, seat[0] + room[0] / 2, W / 2, floor, g.top, True)))


BASE = {**{"t" + k.id: k.n["wheelbase"] for k in TURNING}}
TOOLS = ("forks", "forks_move", "forks_turn", "bucket", "clamp_bale", "bale_spikes", "pipe_grab", "jib", "hook", "winch", "basket", "broom", "plough")
MODULES = (
    Machine("telehandler", "Telehandler", None, version=2, kind=("telehandler", "Telehandler"), sizes=SITE, plan=telehandler_17.plan, steers=("all", "front", "crab"), tyres=("air", "foam"),
            has={"body": ("boom_carrier",), "drive": ("diesel", "electric"), "run": ("four",), "place": ("cabin", "canopy"), "arm": ("boom",), "coupler": ("", "quick"), "tool": TOOLS, "legs": ("", "fold")},
            usual={"size": "4", "things": ("beacon", "work_front", "work_rear")}, colour="RAL 5021", about="A forklift with a boom that slides out, for building sites.", often=2.0,
            starts={"site_17m": ("Building site, 4 t, 17 m", dict(size="4", arm_height=16.7, arm_sections="4", legs="fold", tool_long=1.20)), "site_14m": ("Building site, 4 t, 14 m", dict(size="4_14", arm_height=13.8, arm_sections="3", legs="fold", tool_long=1.20)),
                    "site_12m": ("Building site, 3.5 t, 12 m", dict(paint={"scheme": "one", "c1": "RAL 1028"}, size="3_5", arm_height=12.3, arm_sections="3", tool_long=1.20))}),
    Machine("telehandler_turning", "Telehandler that turns", None, kind=("telehandler", "Telehandler"), sizes=TURNING, plan=turning, steers=("all", "front"), tyres=("air", "foam"), gives=("turns",),
            has={"body": ("house",), "weight": ("block",), "drive": ("diesel", "electric"), "run": ("four",), "place": ("cabin",), "arm": ("boom",), "coupler": ("", "quick"), "tool": TOOLS, "legs": ("slide",)},
            usual={"size": "5", "things": ("beacon", "work_front", "mirror_l")}, colour="RAL 3020", about="Its cab and boom turn all the way round on four outriggers.", often=1.0,
            starts={"rotating_25m": ("Turning, 5 t, 25 m", dict(size="5", arm_height=25.0, tool_long=1.20, things=["beacon", "work_front", "mirror_l"]))}))
