"""Telehandlers on a fixed frame after real ones (task 0891d): compact, farm (today's and an old one) and heavy. Sizes and where they come from:
``tasks/0891/REF-telehandlers.md``; the boom's numbers: the table at the top of ``machine_parts/booms.py``."""
from __future__ import annotations

from ..machine_frame import Klass, Machine, Mount, Plan

TOOLS = ("forks", "forks_move", "forks_turn", "bucket", "clamp_bale", "bale_spikes", "pipe_grab", "jib", "hook", "winch", "basket", "broom", "plough")


def numbers(wheelbase, width, top, rear, r, w, face, pin, lift, **more):
    """A size class's numbers: the machine's measures, its tyre, the forks' front face, the boom's pin (x, y, z), how high it lifts; the rest for the modules."""
    return {"wheelbase": wheelbase, "width": width, "top": top, "rear": rear, "r1": r, "w1": w, "r2": r, "w2": w, "face": face, "hx": pin[0], "hy": pin[1], "hz": pin[2], "lift": lift, **more}


SMALL = Klass("1_8", "1.8 t, 4 m", 1.8, numbers(1.90, 1.56, 1.97, -2.52, .383, .264, .860, (-2.02, -.30, 1.135), 4.0, under=.27, floor=.40, deck=.95, seat=-.90,
                                               bh=.250, bw=.200, bstep=.040, bwall=.010, bform=0, bdown=-3.0, bup=62.0, bnose=.13, bpin=.36, bpz=.400, bhx=.32, bhz=.33, bback=20, bdump=115, btilt=2, btone=1, brams=1, br=.045, bfx=.42, bfz=-.62, btx=1.20, btz=-.165, bcar=.36, bmid=1, bhoses=0, bneck=1.25,
                                               ex=-1.36, ey=.62, ez=1.33), 2)

MIDDLE = Klass("2_5", "2.5 t, 6 m", 2.5, numbers(2.39, 1.84, 1.89, -2.995, .40, .305, 1.02, (-2.74, -.175, 1.055), 6.0, under=.22, floor=.29, deck=1.16, seat=-1.40, bh=.300, bw=.235, bstep=.045, bwall=.012, bform=0, bdown=-2.6, bup=67.0, bnose=.14, bpin=.24, bpz=.400,
                                                 bhx=.36, bhz=.33, bback=11, bdump=114, btilt=0, btone=1, brams=1, br=.055, bfx=.62, bfz=-.525, btx=1.55, btz=-.20, bcar=.42, bmid=1, bhoses=0, bname=1, ex=-1.75, ey=-.70, ez=1.17), 2)
NARROW = Klass("3", "3 t, 7 m", 3.0, numbers(2.30, 2.00, 2.10, -2.92, .48, .325, 1.07, (-2.66, -.19, 1.19), 7.0, under=.33, floor=.36, deck=1.30, seat=-1.35, bh=.330, bw=.255, bstep=.045, bwall=.013, bform=0, bdown=-2.6, bup=68.0, bnose=.14, bpin=.26, bpz=.420,
                                             bhx=.36, bhz=.35, bback=11, bdump=114, btilt=0, btone=1, brams=1, br=.060, bfx=.62, bfz=-.56, btx=1.55, btz=-.215, bcar=.46, bmid=1, bhoses=0, bname=1, ex=-1.70, ey=-.77, ez=1.31), 2)


def compact(g) -> Plan:
    N = {k.id: k.n for k in COMPACT}[g.id]
    dx, W = -(g.wheelbase - N["wheelbase"]), g.width
    k, rear = W / N["width"], g.rear + dx
    arm, wide = (g.hx + dx, g.hy * k, g.hz), g.bw + .034
    small = g.id == "1_8"
    y0, y1 = arm[1] + wide / 2 + (.10 if small else .07), W / 2 - (.07 if small else .01)
    top = g.top - .05
    return Plan(rear, g.r1 + .02, g.under, g.floor, g.deck, (g.seat, (y0 + y1) / 2), (1.15 if small else 1.45, y1 - y0), arm, wide, g.face, exhaust=(g.ex + dx, g.ey * k - (.30 if small else 0), g.ez),
                mounts={"back": Mount((rear, 0.0, .93), (-1, 0, 0), W * .24), "hood": Mount((rear + .75, .25 if small else -.62 * k, g.hz + (.20 if small else .10)), (0, 0, 1), .22)}, tool_wide=(1.15 if small else 1.40) * k, look="tele_" + g.id,
                solids=((-g.wheelbase - g.r1, g.r1, W / 2, 0.0, 2 * g.r1, False), (g.seat - .58, g.seat + .55, W / 2, g.floor, top, False)))

FARM = (Klass("3_1", "3.1 t, 7 m", 3.1, numbers(2.75, 2.23, 2.49, -3.762, .617, .394, 1.228, (-3.42, -.055, 1.555), 7.0, under=.40, floor=1.00, deck=1.60, seat=-1.80, bh=.320, bw=.290, bstep=.050, bwall=.014, bform=0, bdown=-3.2, bup=70.0, bnose=.30, bpin=.56, bpz=.350,
                                               bhx=.24, bhz=.30, bback=15, bdump=120, btilt=1, btone=1, brams=1, br=.065, bfx=.80, bfz=-.74, btx=2.05, btz=-.21, bcar=.46, bmid=1, bhoses=0, bname=1, ex=-3.12, ey=-.42, ez=1.62), 3),
        Klass("4_2", "4.2 t, 7 m", 4.2, numbers(2.75, 2.34, 2.49, -3.762, .626, .460, 1.228, (-3.42, -.055, 1.555), 7.0, under=.40, floor=1.00, deck=1.60, seat=-1.80, bh=.350, bw=.310, bstep=.052, bwall=.016, bform=0, bdown=-3.2, bup=70.0, bnose=.30, bpin=.56, bpz=.350,
                                               bhx=.24, bhz=.30, bback=15, bdump=120, btilt=1, btone=1, brams=1, br=.075, bfx=.80, bfz=-.74, btx=2.05, btz=-.23, bcar=.50, bmid=1, bhoses=0, bname=1, ex=-3.12, ey=-.42, ez=1.62), 3),
        Klass("3_8", "3.8 t, 9.5 m", 3.8, numbers(2.75, 2.36, 2.49, -3.762, .626, .400, 1.45, (-3.42, -.055, 1.555), 9.5, under=.40, floor=1.00, deck=1.60, seat=-1.80, bh=.360, bw=.320, bstep=.052, bwall=.015, bform=0, bdown=-3.2, bup=70.0, bnose=.30, bpin=.56, bpz=.350,
                                                 bhx=.24, bhz=.30, bback=15, bdump=120, btilt=1, btone=1, brams=1, br=.075, bfx=.80, bfz=-.74, btx=2.05, btz=-.235, bcar=.50, bmid=1, bhoses=0, bname=1, ex=-3.12, ey=-.42, ez=1.62), 2))


def farm(g) -> Plan:
    N = {k.id: k.n for k in FARM}[g.id]
    dx, k = -(g.wheelbase - N["wheelbase"]), g.width / N["width"]
    W, rear, arm, wide = g.width, g.rear + dx, (g.hx + dx, g.hy * k, g.hz), g.bw + .034
    y0, y1 = arm[1] + wide / 2 + .085, W / 2 - .02
    return Plan(rear, g.r1 + .02, g.under, g.floor, g.deck, (g.seat, (y0 + y1) / 2), (1.65, y1 - y0), arm, wide, g.face, exhaust=(g.ex + dx, g.ey * k, g.ez),
                mounts={"back": Mount((rear, 0.0, .95), (-1, 0, 0), W * .24), "hood": Mount((-1.7, -.62 * k, 1.58), (0, 0, 1), .22)}, tool_wide=2.30 * k, look="tele_" + g.id,
                solids=((-g.wheelbase - g.r1, g.r1, W / 2, 0.0, 2 * g.r1, False), (g.seat - .66, g.seat + 1.0, W / 2, g.floor, g.top - .05, False)))


COMPACT = (SMALL, MIDDLE, NARROW)
MODULES = (
    Machine("telehandler_compact", "Compact telehandler", None, kind=("telehandler", "Telehandler"), sizes=COMPACT, plan=compact, steers=("all", "front"), tyres=("air", "foam"),
            has={"body": ("tele_small_rear", "tele_small_side"), "drive": ("tele_diesel",), "run": ("tele_four",), "place": ("tele_small_cab", "tele_side_cab"), "arm": ("boom",), "coupler": ("", "quick"), "tool": TOOLS},
            usual={"size": "1_8", "things": ("beacon",)}, colour="RAL 1003", about="Low and narrow, for sheds, farms and streets.", often=1.5,
            starts={"compact_4m": ("Compact, 1.8 t, 4 m", dict(size="1_8", arm_height=4.0, arm_sections="2", tool_long=1.10, things=["beacon"])),
                    "compact_6m": ("Compact, 2.5 t, 6 m", dict(size="2_5", body="tele_small_side", place="tele_side_cab", arm_height=6.0, tool_long=1.10, things=["beacon"]))}),
    Machine("telehandler_farm", "Farm telehandler", None, kind=("telehandler", "Telehandler"), sizes=FARM, plan=farm, steers=("all", "front"), tyres=("air", "foam"),
            has={"body": ("tele_farm",), "drive": ("tele_diesel",), "run": ("tele_four",), "place": ("tele_farm_cab",), "arm": ("boom",), "coupler": ("", "quick"), "tool": TOOLS},
            usual={"size": "3_1", "things": ("beacon", "work_front")}, colour="RAL 6018", about="Quick and strong, for bales, muck and grain.", often=2.0,
            starts={"farm_7m": ("Farm, 3.1 t, 7 m", dict(size="3_1", arm_height=7.0, tool_long=1.20, things=["beacon", "work_front"])),
                    "farm_9m": ("Farm, 3.8 t, 9.5 m", dict(size="3_8", arm_height=9.5, tool_long=1.20, things=["beacon", "work_front"]))}),
)
