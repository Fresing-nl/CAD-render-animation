"""Four special forklifts (task 0891c): the side loader, the four-way truck for long loads, the forklift a lorry carries with it, the narrow-aisle truck that
bends. Sizes: ``tasks/0891/REF-machines.md`` c, ``tasks/0891/REF-trucks-special.md``."""
from __future__ import annotations

from ..machine_frame import Klass, Machine, Mount, Plan


def side(lifts, wheelbase, width, top, deckh, deckw, nose, tail, r, w, gap=.50, often=1):
    return Klass(f"{lifts:g}", f"{lifts:g} t", float(lifts), {"wheelbase": wheelbase, "width": width, "top": top, "deckh": deckh, "deckw": deckw, "nose": nose, "tail": tail, "r1": r, "w1": w, "r2": r, "w2": w, "gap": gap}, often)


SIDE = (side(3, 2.55, 2.10, 2.70, .90, 1.20, .86, .74, .370, .200, often=2), side(4, 2.80, 2.30, 2.80, .96, 1.40, .92, .84, .415, .220, often=4),
        side(6, 3.05, 2.40, 2.90, 1.02, 1.40, .98, .95, .415, .235, often=3), side(8, 3.45, 2.50, 3.00, 1.12, 1.40, 1.05, 1.05, .470, .255, often=1))


def side_plan(g) -> Plan:
    D, y = g.deckh, g.width / 2
    rear, nose = -g.wheelbase - g.tail, g.nose
    gh = (.70 + .05 * g.lifts + .10) / 2 + .125
    xm = -g.wheelbase * g.gap
    face = y - g.deckw
    return Plan(rear, nose, .30, D - .025, D, ((xm + gh + nose) / 2, (face - y) / 2), (nose - xm - gh, g.width - g.deckw), (xm, 0.0, .2), 1.3, face, tool_wide=2 * gh - .23,
                mounts={"hood": Mount((rear + .5, (face - y) / 2, D + .595), half=.25)}, exhaust=(rear + .4, -y + .2, D + .6),
                solids=((xm + gh - .075, nose, y, .30, D + .034, False), (rear, xm - gh + .075, y, .30, D + .034, False)))


def four(lifts, wheelbase, width, top, deckh, deckl, r1, w1, r2, w2, reach=1.2, often=1):
    return Klass(f"{lifts:g}", f"{lifts:g} t", float(lifts), {"wheelbase": wheelbase, "width": width, "top": top, "deckh": deckh, "deckl": deckl, "r1": r1, "w1": w1, "r2": r2, "w2": w2, "reach": reach}, often)


FOUR = (four(3, 1.80, 2.10, 2.42, .620, 1.10, .230, .200, .270, .220, 1.10, often=2), four(4, 1.915, 2.30, 2.48, .660, 1.20, .250, .220, .300, .240, often=4), four(5, 2.115, 2.40, 2.52, .700, 1.20, .270, .240, .320, .260, often=2),
        four(6, 2.30, 2.50, 2.58, .740, 1.30, .290, .260, .340, .280, 1.30, often=1))


def four_plan(g) -> Plan:
    D, y = g.deckh, g.width / 2
    rear, nose = -g.wheelbase - g.r2 - .10, .22
    s, gh = max(.75, (g.lifts / 3.5) ** .45), (.68 + .03 * g.lifts) / 2 + .125
    face = max(nose - g.deckl, -g.wheelbase + float((g.r2 ** 2 + (g.w2 / 2 + .05) ** 2) ** .5) + .02 + .07 + .30 + .048 + .225 * s)            # (clear of the wheel behind the mast)
    return Plan(rear, nose, .19, D - .02, D, ((rear + face) / 2, (gh + y) / 2), (face - rear, y - gh), (face, 0.0, .2), 1.0, face, tool_wide=2 * gh - .19,
                mounts={"hood": Mount((rear + .45, -(gh + y) / 2, D + .655), half=.25)}, exhaust=(face - .2, -gh - .15, D + .66), solids=((face, nose, (gh - .075,), .19, D + .034, False),))


def hung(lifts, wheelbase, width, top, face, r, w, reach, often=1):
    return Klass(f"{lifts:g}".replace(".", "_"), f"{lifts:g} t", float(lifts), {"wheelbase": wheelbase, "width": width, "top": top, "face": face, "r1": r, "w1": w, "r2": r - .006, "w2": w - .025, "reach": reach}, often)


HUNG = (hung(2, 1.60, 2.36, 2.36, -.46, .350, .355, .85, often=2), hung(2.5, 1.727, 2.527, 2.46, -.52, .3935, .400, .90, often=4), hung(3, 1.85, 2.56, 2.52, -.55, .415, .400, .95, often=2))


def hung_plan(g) -> Plan:
    ra, s = float((g.r2 ** 2 + (g.w2 / 2 + .075) ** 2) ** .5) + .02, max(.75, (g.lifts / 3.5) ** .45)
    f = max(g.face, -g.wheelbase + ra + .20 + .27 + .048 + .225 * s)               # (the mast stays clear of the wheel behind it)
    rear, nose = -g.wheelbase - ra + .05, max(.27, f - .048 - .225 * s + .055 + g.reach + .085)
    gh, zd = g.width / 2 - g.w1 - .145, 2 * g.r2 + .075
    return Plan(rear, nose, .267, .567, zd + .60, ((rear + f) / 2, .75), (1.0, .55), (f, 0.0, .2), 1.2, f, tool_wide=2 * gh - .24,
                mounts={"hood": Mount((rear + .45, -.4, zd + .595), half=.25)}, exhaust=(f - .5, -.1, zd + .9), solids=((f - .4, nose, (gh - .075,), .28, g.r1 + .115, False), (-g.r1, g.r1, (g.width / 2 - g.w1 - .02,), .0, 2 * g.r1 + .03, False)))


MODULES = (
    Machine("side_loader", "Side loader", None, kind=("forklift", "Forklift"), sizes=SIDE, plan=side_plan, steers=("front",), tyres=("air",),
            has={"body": ("side_loader",), "run": ("side_wheels",), "place": ("side_cab",), "arm": ("side_mast",), "tool": ("forks",)}, usual={"size": "4", "things": ("beacon",)}, colour="RAL 1007",
            about="Carries long timber, pipes and steel along its own deck: the mast slides out to the side.", often=1,
            starts={"x_side_4t": ("Side loader, 4 t", dict(size="4", tool_long=1.2, tool_spread=.62)),
                    "x_side_6t_timber": ("Side loader, 6 t, timber on its deck", dict(size="6", paint={"scheme": "one", "c1": "RAL 6005"}, tool_long=1.2, tool_spread=.70, tool_load="timber", to_lift=1.06))}),
    Machine("four_way", "Four-way truck", None, kind=("forklift", "Forklift"), sizes=FOUR, plan=four_plan, steers=("crab", "rear"), tyres=("solid",),
            has={"body": ("four_way",), "run": ("four_wheels",), "place": ("four_cab",), "arm": ("four_mast",), "tool": ("forks",)}, usual={"size": "4", "things": ("beacon",)}, colour="RAL 2004",
            about="Drives ahead and sideways: long loads lie across its two decks and go down a narrow aisle lengthways.", often=1,
            starts={"x_four_4t": ("Four-way truck, 4 t", dict(size="4", tool_long=1.15, tool_spread=.62, to_steer=0.0)),
                    "x_four_5t_pipes": ("Four-way truck, 5 t, sideways with pipes", dict(size="5", paint={"scheme": "one", "c1": "RAL 5012"}, tool_long=1.15, tool_spread=.62, tool_load="pipes", to_lift=.72, to_steer=90.0))}),
    Machine("carried", "Carried on a lorry", None, kind=("forklift", "Forklift"), sizes=HUNG, plan=hung_plan, steers=("rear",), tyres=("air",),
            has={"body": ("carried",), "run": ("carried_wheels",), "place": ("carried_seat",), "arm": ("carried_mast",), "tool": ("forks",)}, usual={"size": "2_5", "things": ("beacon",)}, colour="RAL 6018",
            about="Hangs on the back of a lorry and unloads it: light, three big wheels for rough ground, a mast that slides out.", often=1,
            starts={"x_carried_2_5t": ("Carried on a lorry, 2.5 t", dict(size="2_5", tool_long=1.2, tool_spread=.70)),
                    "x_carried_3t": ("Carried on a lorry, 3 t, wheel behind turned across", dict(size="3", paint={"scheme": "one", "c1": "RAL 1018"}, tool_long=1.2, tool_spread=.80, to_steer=90.0, to_reach=.95, to_lift=.45))}),
)
