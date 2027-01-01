"""Telehandlers (task 0891a): the boom beside the cab on a fixed frame, and those whose upper part turns. Sizes: ``tasks/0891/REF-machines.md`` b2 and d,
``tasks/0836/REFERENCES-f1.md``."""
from __future__ import annotations

from ..machine_frame import Klass, Machine
from ..machine_parts import tele_turning, telehandler_17


def n(wheelbase, width, top, face, rear, r, w, hinge, lift, tip, **more):
    return {"wheelbase": wheelbase, "width": width, "top": top, "face": face, "rear": rear, "r1": r, "w1": w, "r2": r, "w2": w, "hx": hinge[0], "hz": hinge[1], "lift": lift, "tip": tip, **more}


def site(width, top, face, lift, front, back):
    """One chassis under all three: the shorter booms bring the nose and the counterweight in. ``front`` / ``back`` = where it ends (metres from the front axle)."""
    return n(2.75, width, top, face, back, .645, .41, (-3.79, 2.0), lift, 0, front=front, back=back)


SITE = (Klass("3_5", "3.5 t, 12 m", 3.5, site(2.35, 2.59, 1.62, 12.3, .90, -4.225), 3), Klass("4_14", "4 t, 14 m", 4.0, site(2.35, 2.59, 1.94, 13.8, 1.0, -4.30), 4), Klass("4", "4 t, 17 m", 4.0, site(2.44, 2.69, 1.94, 16.7, 1.0, -4.325), 5))
def round_(wheelbase, width, top, face, rear, r, w, lift, feet, **more):
    """One whose upper part turns. ``feet`` = its outriggers' feet apart (their pins); the boom's numbers: ``machine_parts/booms.py``."""
    boom = dict(bh=.48, bw=.36, bstep=.044, blow=.31, bdown=-2.0, bup=80.0, bnose=.50, bpin=.33, bpz=.70, bhx=.39, bhz=.66, brams=1, bfx=1.60, bfz=-.775, btx=4.10, btz=-.68, br=.085, bneck=.92, btone=0, bpipes=-1, bcar=.62)
    return n(wheelbase, width, top, face, rear, r, w, (0, 0), lift, 0, feet=feet, **{**boom, **more})


TURNING = (Klass("4", "4.5 t, 16 m", 4.5, round_(2.43, 2.42, 3.04, 2.665, -3.715, .575, .445, 15.7, 3.70, bh=.46, bw=.35, btx=3.70), 2),
           Klass("5_21", "5 t, 21 m", 5.0, round_(3.05, 2.49, 3.05, 2.67, -4.20, .575, .445, 20.9, 5.14), 3),
           Klass("5", "5 t, 25 m", 5.0, round_(3.05, 2.49, 3.05, 3.135, -4.70, .575, .445, 24.7, 5.14), 4),
           Klass("6", "6 t, 30 m", 6.0, round_(3.30, 2.53, 3.12, 3.05, -4.75, .575, .445, 29.8, 5.50, bh=.54, bw=.40, bstep=.046, bfz=-.815, btz=-.71), 3))
TOOLS = ("forks", "forks_move", "forks_turn", "bucket", "clamp_bale", "bale_spikes", "pipe_grab", "jib", "hook", "winch", "basket", "broom", "plough")
MODULES = (
    Machine("telehandler", "Telehandler", None, version=2, kind=("telehandler", "Telehandler"), sizes=SITE, plan=telehandler_17.plan, steers=("all", "front", "crab"), tyres=("air", "foam"),
            has={"body": ("boom_carrier",), "drive": ("diesel", "electric"), "run": ("four",), "place": ("cabin", "canopy"), "arm": ("boom",), "coupler": ("", "quick"), "tool": TOOLS, "legs": ("", "fold")},
            usual={"size": "4", "things": ("beacon", "work_front", "work_rear")}, colour="RAL 5021", about="A forklift with a boom that slides out, for building sites.", often=2.0,
            starts={"site_17m": ("Building site, 4 t, 17 m", dict(size="4", arm_height=16.7, arm_sections="4", legs="fold", tool_long=1.20)), "site_14m": ("Building site, 4 t, 14 m", dict(size="4_14", arm_height=13.8, arm_sections="3", legs="fold", tool_long=1.20)),
                    "site_12m": ("Building site, 3.5 t, 12 m", dict(paint={"scheme": "one", "c1": "RAL 1028"}, size="3_5", arm_height=12.3, arm_sections="3", tool_long=1.20))}),
    Machine("telehandler_turning", "Telehandler that turns", None, version=2, kind=("telehandler", "Telehandler"), sizes=TURNING, plan=tele_turning.plan, steers=("all", "front", "crab"), tyres=("air", "foam"), gives=("turns",),
            has={"body": ("turret",), "drive": ("diesel", "electric"), "run": ("four",), "place": ("cabin",), "arm": ("boom",), "coupler": ("", "quick"), "tool": TOOLS, "legs": ("cross",)},
            usual={"size": "5", "things": ("beacon", "work_front")}, colour="RAL 3020", about="Its cab and boom turn all the way round on four crossed outriggers.", often=1.0,
            starts={"rotating_25m": ("Turning, 5 t, 25 m", dict(size="5", arm_height=24.7, tool_long=1.20)), "rotating_21m": ("Turning, 5 t, 21 m", dict(paint={"scheme": "one", "c1": "RAL 2004"}, size="5_21", arm_height=20.9, tool_long=1.20)), "rotating_30m": ("Turning, 6 t, 30 m", dict(paint={"scheme": "one", "c1": "RAL 1003"}, size="6", arm_height=29.8, tool_long=1.20)),
                    "rotating_16m": ("Turning, 4.5 t, 16 m", dict(paint={"scheme": "one", "c1": "RAL 6018"}, size="4", arm_height=15.7, tool_long=1.20))}))
