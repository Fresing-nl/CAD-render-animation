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


def small(g) -> Plan:
    dx = -(g.wheelbase - {k.id: k.n["wheelbase"] for k in COMPACT}[g.id])
    k = g.top / {k.id: k.n["top"] for k in COMPACT}[g.id]
    rear, W = g.rear + dx, g.width
    arm = (g.hx + dx, g.hy * W / 1.56, g.hz)
    wide = g.bw + .034
    y0, y1 = arm[1] + wide / 2 + .10, W / 2 - .07
    return Plan(rear, g.r1 + .02, g.under, g.floor, g.deck, (g.seat, (y0 + y1) / 2), (1.15, y1 - y0), arm, wide, g.face, exhaust=(g.ex + dx, g.ey * W / 1.56 - .30, g.ez),
                mounts={"back": Mount((rear, 0.0, .93), (-1, 0, 0), W * .24), "hood": Mount((rear + .75, .25, g.hz + .20), (0, 0, 1), .22)}, tool_wide=1.15 * W / 1.56, look="tele_" + g.id,
                solids=((-g.wheelbase - g.r1, g.r1, W / 2, 0.0, 2 * g.r1, False), (g.seat - .58, g.seat + .55, W / 2, g.floor, g.top * k / k, False)))


COMPACT = (SMALL,)
MODULES = (
    Machine("telehandler_compact", "Compact telehandler", None, kind=("telehandler", "Telehandler"), sizes=COMPACT, plan=small, steers=("all", "front"), tyres=("air", "foam"),
            has={"body": ("tele_small_rear",), "drive": ("tele_diesel",), "run": ("tele_four",), "place": ("tele_small_cab",), "arm": ("boom",), "coupler": ("", "quick"), "tool": TOOLS},
            usual={"size": "1_8", "things": ("beacon",)}, colour="RAL 1003", about="Low and narrow, for sheds, farms and streets.", often=1.5,
            starts={"compact_4m": ("Compact, 1.8 t, 4 m", dict(size="1_8", arm_height=4.0, arm_sections="2", tool_long=1.10, things=["beacon"]))}),)
