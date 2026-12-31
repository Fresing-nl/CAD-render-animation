"""Telehandlers on a fixed frame after real ones (task 0891d): compact, farm (today's and an old one) and heavy. Sizes and where they come from:
``tasks/0891/REF-telehandlers.md``; the boom's numbers: the table at the top of ``machine_parts/booms.py``."""
from __future__ import annotations

import math
from importlib import import_module
from types import SimpleNamespace

from ..machine_frame import Klass, Machine, Mount, Plan
from ..machine_parts.tele_small import steers_by

TOOLS = ("forks", "forks_move", "forks_turn", "bucket", "clamp_bale", "bale_spikes", "pipe_grab", "jib", "hook", "winch", "basket", "broom", "plough")


def numbers(wheelbase, width, top, rear, r, w, face, pin, lift, **more):
    """A size class's numbers: the machine's measures, its tyre, the forks' front face, the boom's pin (x, y, z), how high it lifts; the rest for the modules."""
    return {"wheelbase": wheelbase, "width": width, "top": top, "rear": rear, "r1": r, "w1": w, "r2": r, "w2": w, "face": face, "hx": pin[0], "hy": pin[1], "hz": pin[2], "lift": lift, "eye": .13, **more}


SMALL = Klass("1_8", "1.8 t, 4 m", 1.8, numbers(1.90, 1.56, 1.97, -2.52, .383, .264, .860, (-2.02, -.30, 1.135), 4.0, eye=.08, under=.27, floor=.40, deck=.95, seat=-.90,
                                               bh=.250, bw=.200, bstep=.040, bwall=.010, bform=0, bdown=-3.0, bup=62.0, bnose=.13, bpin=.36, bpz=.400, bhx=.32, bhz=.33, bback=20, bdump=115, btilt=2, btone=1, brams=1, br=.045, bfx=.45, bfz=-.62, btx=1.20, btz=-.165, bcar=.36, bmid=1, bhoses=0, bneck=1.25,
                                               ex=-1.36, ey=.62, ez=1.33), 2)

MIDDLE = Klass("2_5", "2.5 t, 6 m", 2.5, numbers(2.39, 1.84, 1.89, -2.995, .40, .305, 1.02, (-2.74, -.175, 1.055), 6.0, eye=.08, under=.22, floor=.29, deck=1.16, seat=-1.40, bh=.300, bw=.235, bstep=.045, bwall=.012, bform=0, bdown=-2.6, bup=67.0, bnose=.14, bpin=.24, bpz=.400,
                                                 bhx=.36, bhz=.33, bback=11, bdump=114, btilt=0, btone=1, brams=1, br=.055, bfx=.50, bfz=-.525, btx=1.55, btz=-.20, bcar=.42, bmid=1, bhoses=0, beside=1, bname=0, ex=-1.75, ey=-.70, ez=1.17), 2)
NARROW = Klass("3", "3 t, 7 m", 3.0, numbers(2.30, 2.00, 2.10, -2.92, .48, .325, 1.07, (-2.66, -.19, 1.19), 7.0, eye=.08, under=.33, floor=.36, deck=1.30, seat=-1.35, bh=.330, bw=.255, bstep=.045, bwall=.013, bform=0, bdown=-2.6, bup=68.0, bnose=.14, bpin=.26, bpz=.420,
                                             bhx=.36, bhz=.35, bback=11, bdump=114, btilt=0, btone=1, brams=1, br=.060, bfx=.50, bfz=-.56, btx=1.55, btz=-.215, bcar=.46, bmid=1, bhoses=0, beside=1, bname=0, ex=-1.70, ey=-.77, ez=1.31), 2)


def compact(g) -> Plan:
    N = {k.id: k.n for k in COMPACT}[g.id]
    dx, W = -(g.wheelbase - N["wheelbase"]), g.width
    k, rear = W / N["width"], g.rear + dx
    arm, wide = (g.hx + dx, g.hy * k, g.hz), g.bw + .034
    small = g.id == "1_8"
    y0, y1 = arm[1] + wide / 2 + (.10 if small else .07), W / 2 - (.07 if small else .01)
    top = g.top - .05
    return Plan(rear - g.eye, g.r1 + .02, g.under, g.floor, g.deck, (g.seat, (y0 + y1) / 2), (1.15 if small else 1.45, y1 - y0), arm, wide, g.face, exhaust=(g.ex + dx, g.ey * k - (.30 if small else 0), g.ez),
                mounts={"back": Mount((rear, 0.0, .93), (-1, 0, 0), W * .24), "hood": hood(g, rear, arm, wide, "tele_small", "small_spot" if small else "side_spot")}, tool_wide=(1.15 if small else 1.40) * k, carriage=2 * g.bcar, look="tele_" + g.id, link=steers_by("tele_" + g.id), angle={} if small else steers(abs(arm[1]) + wide / 2 + .066, W / 2 - g.w1 / 2, g.w1, g.r1, g.wheelbase, front=34.0),
                solids=((-g.wheelbase - g.r1, g.r1, W / 2, 0.0, 2 * g.r1, False), (g.seat - .58, g.seat + .55, W / 2, g.floor, top, False)))

FARM = (Klass("3_1", "3.1 t, 7 m", 3.1, numbers(2.75, 2.23, 2.49, -3.762, .617, .394, 1.228, (-3.42, -.055, 1.555), 7.0, under=.40, floor=1.00, deck=1.60, seat=-1.80, bh=.320, bw=.290, bstep=.050, bwall=.014, bform=0, bdown=-3.2, bup=70.0, bnose=.30, bpin=.56, bpz=.350,
                                               bhx=.24, bhz=.30, bback=12, bdump=120, btilt=1, btone=1, brams=1, br=.065, bfx=.66, bfz=-.64, btx=2.05, btz=-.21, bcar=.46, bmid=1, bhoses=0, bname=0, ex=-3.12, ey=-.42, ez=1.62), 3),
        Klass("4_2", "4.2 t, 7 m", 4.2, numbers(2.75, 2.34, 2.49, -3.762, .626, .460, 1.228, (-3.42, -.055, 1.555), 7.0, under=.40, floor=1.00, deck=1.60, seat=-1.80, bh=.350, bw=.310, bstep=.052, bwall=.016, bform=0, bdown=-3.2, bup=70.0, bnose=.30, bpin=.56, bpz=.350,
                                               bhx=.24, bhz=.30, bback=10, bdump=120, btilt=1, btone=1, brams=1, br=.075, bfx=.66, bfz=-.64, btx=2.05, btz=-.23, bcar=.50, bmid=1, bhoses=0, bname=0, ex=-3.12, ey=-.42, ez=1.62), 3),
        Klass("3_8", "3.8 t, 9.5 m", 3.8, numbers(2.75, 2.36, 2.49, -3.762, .626, .400, 1.45, (-3.42, -.055, 1.555), 9.5, under=.40, floor=1.00, deck=1.60, seat=-1.80, bh=.360, bw=.320, bstep=.052, bwall=.015, bform=0, bdown=-3.2, bup=70.0, bnose=.30, bpin=.56, bpz=.350,
                                                 bhx=.24, bhz=.30, bback=12, bdump=120, btilt=1, btone=1, brams=1, br=.075, bfx=.66, bfz=-.64, btx=2.05, btz=-.235, bcar=.50, bmid=1, bhoses=0, bname=0, ex=-3.12, ey=-.42, ez=1.62), 2))

OLD = (Klass("2_5", "2.5 t, 6.7 m", 2.5, numbers(2.54, 2.36, 2.62, -3.45, .617, .394, 1.20, (-2.985, -.075, 2.045), 6.7, under=.42, floor=1.03, deck=1.45, seat=-1.45, bh=.310, bw=.290, bstep=.050, bwall=.014, bform=0, bdown=-11.0, bup=68.0, bnose=.22, bpin=.30, bpz=.400,
                                                 bhx=.36, bhz=.34, bback=18, bdump=105, btilt=0, btone=1, brams=1, br=.062, bfx=.32, bfz=-1.13, btx=1.90, btz=-.205, bcar=.46, bmid=1, bhoses=1, bname=0, ex=-1.72, ey=-.52, ez=1.42, pipe=.036), 3),
       Klass("3", "3 t, 7 m", 3.0, numbers(2.54, 2.36, 2.62, -3.45, .617, .394, 1.24, (-2.985, -.075, 2.045), 7.0, under=.42, floor=1.03, deck=1.45, seat=-1.45, bh=.330, bw=.305, bstep=.050, bwall=.015, bform=0, bdown=-11.0, bup=68.0, bnose=.26, bpin=.30, bpz=.400,
                                           bhx=.36, bhz=.34, bback=18, bdump=105, btilt=0, btone=1, brams=1, br=.068, bfx=.32, bfz=-1.13, btx=1.90, btz=-.215, bcar=.48, bmid=1, bhoses=1, bname=0, ex=-1.72, ey=-.52, ez=1.42, pipe=.036), 2))



def hood(g, rear, arm, wide, module, name="spot") -> Mount:
    """The place on this machine's own hood for small things, as the module that draws it says."""
    v = SimpleNamespace(tyre_r=g.r1, rear_r=g.r2, rear=rear - g.eye, wheelbase=g.wheelbase, width=g.width, top=g.top, arm=arm, arm_wide=wide, n=(("eye", g.eye),))
    at, half = getattr(import_module(f"..machine_parts.{module}", __package__), name)(v)
    return Mount(at, (0, 0, 1), half)


def steers(half, y, w, r, base, most=30.0, front=30.0) -> dict:
    """How far it steers before a tyre comes into what stands ``half`` beside the middle: all wheels, or only the front ones. ``y`` = a wheel's middle."""
    k, turned = max(min((y - half) / math.hypot(r, w / 2), 1.0), 0.0), math.atan2(w / 2, r)
    inner = max(math.asin(k) - turned, math.radians(6.0))                # of the inner wheel, that turns more than the machine's middle does
    out = {}
    for name, far in (("all", base / 2), ("front", base)):
        out[name] = round(min(most if name == "all" else front, math.degrees(math.atan2(far, far / math.tan(inner) + y))), 1)
    return out


def big(i, label, t, wheelbase, width, top, rear, r, w, face, lift, often, k, **more):
    """A heavy one: its boom's numbers grow with ``k``, the 12 t one is 1."""
    return Klass(i, label, t, numbers(wheelbase, width, top, rear, r, w, face, (rear + .275 * k, 0.0, 0.0), lift, **{**dict(
        k=k, bh=round(.44 * k, 3), bw=round(.40 * k, 3), bstep=round(.070 * k, 3), bwall=round(.018 * k, 4), bform=0, bdown=-6.5, bup=62.0, bnose=.30, bneck=1.15, bpin=round(.36 * k, 3), bhx=round(.42 * k, 3), bhz=round(.46 * k, 3), bpz=round(.53 * k, 3), bback=14, bdump=105, btilt=0,
        btone=0, brams=1, br=round(.088 * k, 3), bfx=round(.67 * k, 3), bfz=round(-1.02 * k, 3), btx=round(2.35 * k, 3), btz=round(-.30 * k, 3), bcar=round(.75 * k, 3), bhoses=0, bname=0, eye=round(.15 * k, 3), pipe=round(.05 * k, 3)), **more}), often)


HEAVY = (big("12", "12 t, 9.6 m", 12.0, 3.30, 2.50, 2.90, -4.72, .745, .445, 1.22, 9.6, 3, 1.0, under=.44), big("18", "18 t, 9.7 m", 18.0, 3.65, 2.50, 2.93, -5.27, .745, .445, 1.33, 9.7, 2, 1.06, under=.44),
         big("23", "23 t, 9.7 m", 23.0, 3.65, 2.66, 2.96, -5.51, .780, .498, 1.35, 9.7, 2, 1.12, under=.47), big("30", "30 t, 11.4 m", 30.0, 4.80, 3.00, 3.61, -6.50, .940, .740, 1.45, 11.4, 1, 1.30, under=.56))


def heavy(g) -> Plan:
    N = {k.id: k.n for k in HEAVY}[g.id]
    dx, W, r = -(g.wheelbase - N["wheelbase"]), g.width, g.r1
    rear = g.rear + dx
    up = lambda z: 2 * r + (z - 1.49) * (g.top - 2 * r) / (3.015 - 1.49) if z > 1.49 else z * r / .745                                          # noqa: E731
    at = lambda x: -r + (x + .745) * (g.wheelbase - 2 * r) / (3.30 - 2 * .745)                                                                  # noqa: E731 - between the wheels
    arm, wide = (g.hx + dx, 0.0, round(up(2.285), 4)), g.bw + .046
    y0, y1 = wide / 2 + .096, W / 2 - .018
    return Plan(rear - g.eye, r + .02, g.under, up(1.255), up(1.93), (at(-1.62), (y0 + y1) / 2), (1.85, y1 - y0), arm, wide, g.face, exhaust=(-g.wheelbase - .24 * r, -(wide / 2 + W / 2) / 2 - .02, up(1.665)),
                mounts={"back": Mount((rear, 0.0, up(1.7)), (-1, 0, 0), W * .18), "hood": hood(g, rear, arm, wide, "tele_heavy")}, tool_wide=W, carriage=2 * g.bcar, look="tele_h" + g.id, link=steers_by("tele_h" + g.id, 1.10), angle=steers(wide / 2 + .083, W / 2 - g.w1 / 2, g.w1, r, g.wheelbase),
                solids=((-g.wheelbase - r, r, W / 2, 0.0, 2 * r, False), (at(-2.4), at(-.55), W / 2, up(1.25), g.top - .05, False)))


def farm_old(g) -> Plan:
    N = {k.id: k.n for k in OLD}[g.id]
    dx, k = -(g.wheelbase - N["wheelbase"]), g.width / N["width"]
    W, rear, arm, wide = g.width, g.rear + dx, (g.hx + dx, g.hy * k, g.hz), g.bw + .034
    y0, y1 = arm[1] + wide / 2 + .09, W / 2 - .115
    return Plan(rear - g.eye, g.r1 + .02, g.under, g.floor, g.deck, (g.seat, (y0 + y1) / 2), (1.45, y1 - y0), arm, wide, g.face, exhaust=(g.ex + dx, g.ey * k, g.ez),
                mounts={"back": Mount((rear, 0.0, .95), (-1, 0, 0), W * .20), "hood": hood(g, rear, arm, wide, "tele_farm_old")}, tool_wide=2.30 * k, carriage=2 * g.bcar, look="tele_old_" + g.id, link=steers_by("tele_old_" + g.id), angle=steers(abs(arm[1]) + wide / 2 + .078, W / 2 - g.w1 / 2, g.w1, g.r1, g.wheelbase, front=34.0),
                solids=((-g.wheelbase - g.r1, g.r1, W / 2, 0.0, 2 * g.r1, False), (g.seat - .66, g.seat + .80, W / 2, g.floor, g.top - .05, False)))


def farm(g) -> Plan:
    N = {k.id: k.n for k in FARM}[g.id]
    dx, k = -(g.wheelbase - N["wheelbase"]), g.width / N["width"]
    W, rear, arm, wide = g.width, g.rear + dx, (g.hx + dx, g.hy * k, g.hz), g.bw + .034
    y0, y1 = arm[1] + wide / 2 + .085, W / 2 - .02
    return Plan(rear - g.eye, g.r1 + .02, g.under, g.floor, g.deck, (g.seat, (y0 + y1) / 2), (1.65, y1 - y0), arm, wide, g.face, exhaust=(g.ex + dx, g.ey * k, g.ez),
                mounts={"back": Mount((rear, 0.0, .95), (-1, 0, 0), W * .24), "hood": hood(g, rear, arm, wide, "tele_farm")}, tool_wide=2.30 * k, carriage=2 * g.bcar, look="tele_" + g.id, link=steers_by("tele_" + g.id), angle=steers(abs(arm[1]) + wide / 2 + .068, W / 2 - g.w1 / 2, g.w1, g.r1, g.wheelbase, front=34.0),
                solids=((-g.wheelbase - g.r1, g.r1, W / 2, 0.0, 2 * g.r1, False), (g.seat - .66, g.seat + 1.0, W / 2, g.floor, g.top - .05, False)))


COMPACT = (SMALL, MIDDLE, NARROW)
MODULES = (
    Machine("telehandler_compact", "Compact telehandler", None, kind=("telehandler", "Telehandler"), sizes=COMPACT, plan=compact, steers=("all", "front"), tyres=("air", "foam"),
            has={"body": ("tele_small",), "drive": ("tele_diesel",), "run": ("tele_four",), "place": ("tele_small_cab",), "arm": ("boom",), "coupler": ("", "quick"), "tool": TOOLS},
            usual={"size": "1_8", "things": ("beacon",)}, colour="RAL 1003", about="Low and narrow, for sheds, farms and streets.", often=1.5,
            starts={"compact_4m": ("Compact, 1.8 t, 4 m", dict(size="1_8", arm_height=4.0, arm_sections="2", tool_long=1.10, things=["beacon"])),
                    "compact_6m": ("Compact, 2.5 t, 6 m", dict(size="2_5", arm_height=6.0, tool_long=1.10, things=["beacon"]))}),
    Machine("telehandler_farm", "Farm telehandler", None, kind=("telehandler", "Telehandler"), sizes=FARM, plan=farm, steers=("all", "front"), tyres=("air", "foam"),
            has={"body": ("tele_farm",), "drive": ("tele_diesel",), "run": ("tele_four",), "place": ("tele_farm_cab",), "arm": ("boom",), "coupler": ("", "quick"), "tool": TOOLS},
            usual={"size": "3_1", "things": ("beacon", "work_front")}, colour="RAL 6018", about="Quick and strong, for bales, muck and grain.", often=2.0,
            starts={"farm_7m": ("Farm, 3.1 t, 7 m", dict(size="3_1", arm_height=7.0, tool_long=1.20, things=["beacon", "work_front"])),
                    "farm_9m": ("Farm, 3.8 t, 9.5 m", dict(size="3_8", arm_height=9.5, tool_long=1.20, things=["beacon", "work_front"]))}),
    Machine("telehandler_farm_old", "Farm telehandler, old", None, kind=("telehandler", "Telehandler"), sizes=OLD, plan=farm_old, steers=("front", "all"), tyres=("air", "foam"),
            has={"body": ("tele_farm_old",), "drive": ("tele_stack",), "run": ("tele_four",), "place": ("tele_old_cab",), "arm": ("boom",), "coupler": ("", "quick"), "tool": TOOLS},
            usual={"size": "2_5", "things": ("beacon",)}, colour="RAL 1007", about="From about 1985 to 1995: square, simple, still on many farms.", often=.8,
            starts={"farm_old_6m": ("Farm, old, 2.5 t, 6.7 m", dict(size="2_5", arm_height=6.7, tool_long=1.10, things=["beacon"]))}),
    Machine("telehandler_heavy", "Heavy telehandler", None, kind=("telehandler", "Telehandler"), sizes=HEAVY, plan=heavy, steers=("all", "front"), tyres=("air", "foam"),
            has={"body": ("tele_heavy",), "drive": ("tele_stack",), "run": ("tele_four",), "place": ("tele_heavy_cab",), "arm": ("boom",), "coupler": ("", "quick"), "tool": TOOLS},
            usual={"size": "12", "things": ("beacon", "work_front")}, colour="RAL 3020", about="For mines, ports and yards: tyres, containers, machine parts.", often=1.0,
            starts={"heavy_12t": ("Heavy, 12 t, 10 m", dict(size="12", arm_height=9.6, tool_long=1.80, things=["beacon", "work_front"])),
                    "heavy_23t": ("Heavy, 23 t, 10 m", dict(size="23", arm_height=9.7, tool_long=1.80, things=["beacon", "work_front"]))}),
)
