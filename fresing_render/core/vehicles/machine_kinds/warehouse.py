"""What one walks or stands with in a warehouse (task 0891c). Sizes: ``tasks/0891/REF-machines.md`` c."""
from __future__ import annotations

from ..machine_frame import Klass, Machine, Mount, Plan                               # noqa: F401

FORKS = 1.15                                                   # the usual pallet fork


def n(l2, width, top, deck, r2, w2, over=.560):
    """``l2`` = without the forks; ``wheelbase`` = from the rollers in the forks to the drive wheel."""
    r = width / 2 - .004
    return {"wheelbase": round(l2 - r + FORKS - .17, 3), "width": width, "top": top, "l2": l2, "deck": deck, "r1": .041, "w1": .070, "r2": r2, "w2": w2, "over": over}


def walked(g) -> Plan:
    r = g.width / 2 - .004
    rear = -g.wheelbase - r
    face = rear + g.l2
    return Plan(rear, face - .20, .045, .10, g.deck, (rear, 0.0), (.3, .6), (0.0, 0.0, 0.0), g.over - .165, face, tool_wide=g.over, mounts={"side_l": Mount((face - .1, g.over / 2 + .01, .45), (0, 1, 0), .05)}, solids=((rear, face, g.width / 2, .04, g.deck, False),))


def ridden(g) -> Plan:
    rear = -g.wheelbase - .21 - .40
    face = rear + g.l2
    return Plan(rear, face - .28, .045, .215, g.deck, (rear + .2, 0.0), (.40, .6), (0.0, 0.0, 0.0), g.over - .165, face, tool_wide=g.over, solids=((rear, face, g.width / 2, .04, g.deck, False),))


def by_hand(g) -> Plan:
    rear = -g.wheelbase - .13
    face = rear + g.l2
    return Plan(rear, face - .1, .03, .10, .42, (rear, 0.0), (.3, .6), (0.0, 0.0, 0.0), g.over - .165, face, tool_wide=g.over, solids=((rear, face, .2, .04, .42, False),))


def stacker(g) -> Plan:
    rear = -g.wheelbase - .335
    face = rear + g.l2
    return Plan(rear, face - .30, .045, .10, g.deck, (rear, 0.0), (.3, .6), (0.0, 0.0, 0.0), g.over - .165, face, tool_wide=g.over, solids=((rear, face, g.width / 2, .04, g.deck, False),))


def driverless(g) -> Plan:
    rear = -g.wheelbase - .19
    face = rear + g.l2
    return Plan(rear, face - .30, .04, .10, g.deck, (rear, 0.0), (.3, .6), (0.0, 0.0, 0.0), g.over - .165, face, tool_wide=g.over, solids=((rear, face, g.width / 2, .04, g.deck, False),))


def st(l2, width, deck, back, r2=.115, w2=.080, top=2.0):
    return {**n(l2, width, top, deck, r2, w2), "wheelbase": round(l2 - back + FORKS - .17, 3)}


def r(l2, width, top, deck, r2, w2, long=FORKS):
    return {**n(l2, width, top, deck, r2, w2), "wheelbase": round(l2 - .61 + long - .17, 3)}


def h(l2, over, r2=.100, w2=.050):
    return {**n(l2, over, 1.22, .42, r2, w2, over), "wheelbase": round(l2 - .13 + FORKS - .17, 3)}


def tractor(g) -> Plan:
    rear = -g.wheelbase - .31
    return Plan(rear, .33, .15, .19, .645, (-.80, 0.0), (.9, .9), (rear, 0.0, .285), .8, rear, mounts={"side_l": Mount((-.05, g.width / 2 - .03, .80), (0, 1, 0), .08)})


def tt(width, wheelbase):
    return {"wheelbase": wheelbase, "width": width, "top": 1.915, "l2": wheelbase + .64, "r1": .127, "w1": .100, "r2": .203, "w2": .125}


def picker(g) -> Plan:
    rear = -g.wheelbase - .24
    face = rear + g.l2
    return Plan(rear, face - .15, .045, .14, g.deck, (rear + .75, 0.0), (.5, .7), (0.0, 0.0, 0.0), g.over - .165, face, tool_wide=g.over, solids=((rear, face, g.width / 2, .04, g.deck, False),))


def pk(l2, r2, w2, long=FORKS):
    return {**n(l2, .80, 1.42, 1.13, r2, w2), "wheelbase": round(l2 - .24 + long - .17, 3)}


WALK = (Klass("1_6", "1.6 t", 1.6, n(.72, .70, 1.35, .72, .115, .075), 4), Klass("2", "2 t", 2.0, n(.76, .72, 1.35, .76, .115, .080), 3), Klass("2_5", "2.5 t", 2.5, n(.80, .74, 1.35, .80, .125, .085), 1))
STEERS = dict(steers=("rear",), tyres=("poly",))
MODULES = (
    Machine("pallet_walk", "Pallet truck, walked", None, kind=("forklift", "Forklift"), sizes=WALK, plan=walked, **STEERS,
            has={"body": ("pallet_walk",), "run": ("pallet_wheels",), "arm": ("pallet_lift",), "tool": ("pallet_forks",)}, usual={"size": "1_6", "things": ()}, colour="RAL 3020", about="Carries a pallet a hand's width above the floor; one walks before it with the tiller.", often=3.0,
            starts={"pallet_walk_1_6t": ("Pallet truck, walked, 1.6 t", dict(size="1_6")), "pallet_walk_2t": ("Pallet truck, walked, 2 t, with boxes", dict(paint={"scheme": "one", "c1": "RAL 1003"}, size="2", tool_load="cartons"))}),
    Machine("pallet_ride", "Pallet truck to ride on", None, kind=("forklift", "Forklift"), sizes=(Klass("2", "2 t", 2.0, r(1.126, .79, 1.35, 1.02, .125, .090), 3), Klass("2_5", "2.5 t, two pallets long", 2.5, r(1.126, .79, 1.35, 1.02, .125, .100, 2.40), 1)), plan=ridden, **STEERS,
            has={"body": ("pallet_ride",), "run": ("pallet_wheels",), "arm": ("pallet_ride_lift",), "tool": ("pallet_forks",)}, usual={"size": "2", "things": ()}, colour="RAL 5015", about="Carries one or two pallets; the driver stands on a platform that folds up.", often=2.5,
            starts={"pallet_ride_2t": ("Pallet truck to ride on, 2 t", dict(size="2")), "pallet_ride_2_5t": ("Pallet truck to ride on, 2.5 t, long forks", dict(paint={"scheme": "one", "c1": "RAL 6018"}, size="2_5"))}),
    Machine("pallet_hand", "Pallet truck by hand", None, kind=("forklift", "Forklift"), sizes=(Klass("2_5", "2.5 t", 2.5, h(.40, .540), 5), Klass("2", "2 t, narrow", 2.0, h(.40, .450), 1), Klass("3", "3 t", 3.0, h(.41, .550), 1)), plan=by_hand, **STEERS,
            has={"body": ("pallet_hand",), "run": ("hand_wheels",), "arm": ("hand_lift",), "tool": ("pallet_forks",)}, usual={"size": "2_5", "things": ()}, colour="RAL 1028", about="Pumped up with its handle, pulled by hand.", often=5.0,
            starts={"pallet_hand_2_5t": ("Pallet truck by hand, 2.5 t", dict(size="2_5")), "pallet_hand_2t": ("Pallet truck by hand, narrow, with bags", dict(paint={"scheme": "one", "c1": "RAL 3020"}, size="2", tool_load="cartons"))}),
    Machine("stacker", "Stacker, walked", None, kind=("forklift", "Forklift"), sizes=(Klass("1_4", "1.4 t", 1.4, st(.80, .80, .86, .335), 4), Klass("1_6", "1.6 t", 1.6, st(.82, .80, .90, .335), 3), Klass("2", "2 t", 2.0, st(.85, .82, .92, .335, .125, .085), 1)), plan=stacker, **STEERS,
            has={"body": ("stacker",), "run": ("pallet_wheels",), "arm": ("stacker_mast",), "tool": ("pallet_forks",)}, usual={"size": "1_4", "things": ()}, colour="RAL 1028", about="Stacks pallets up to 5 m; one walks behind it with the tiller.", often=3.0,
            starts={"stacker_1_4t": ("Stacker, walked, 1.4 t", dict(size="1_4")), "stacker_2t": ("Stacker, walked, 2 t, high, with a pallet of bags", dict(paint={"scheme": "one", "c1": "RAL 5015"}, size="2", arm_stages="3", arm_height=4.7, tool_load="bags"))}),
    Machine("stacker_agv", "Stacker without a driver", None, kind=("forklift", "Forklift"), sizes=(Klass("1_2", "1.2 t", 1.2, st(.76, .887, 1.05, .19, top=2.2), 3), Klass("1_6", "1.6 t", 1.6, st(.80, .90, 1.10, .19, top=2.2), 1)), plan=driverless, **STEERS,
            has={"body": ("stacker_auto",), "run": ("pallet_wheels",), "arm": ("auto_mast",), "tool": ("pallet_forks",)}, usual={"size": "1_2", "things": ()}, colour="RAL 9016", about="Drives itself: a laser on top finds the way, scanners at the corners stop it for people.", often=1.5,
            starts={"stacker_agv_1_2t": ("Stacker without a driver, 1.2 t", dict(size="1_2", arm_height=1.85)), "stacker_agv_1_6t": ("Stacker without a driver, 1.6 t, with boxes", dict(paint={"scheme": "one", "c1": "RAL 2004"}, size="1_6", tool_load="cartons"))}),
    Machine("tow_tractor", "Tow tractor with trolleys", None, kind=("forklift", "Forklift"), sizes=(Klass("6", "pulls 6 t", 6.0, tt(.996, 1.19), 3), Klass("8", "pulls 8 t", 8.0, tt(1.05, 1.26), 1)), plan=tractor, steers=("front",), tyres=("solid",),
            has={"body": ("tractor",), "run": ("tractor_wheels",), "place": ("tractor_seat",), "arm": ("trolleys",)}, usual={"size": "6", "things": ()}, colour="RAL 5015", about="Pulls trolleys through a factory; a deck behind the driver carries a box or two.", often=2.0,
            starts={"tow_tractor_6t": ("Tow tractor with three trolleys", dict(size="6", arm_count_=3, arm_load="cartons")), "tow_tractor_8t": ("Tow tractor, 8 t, alone", dict(paint={"scheme": "one", "c1": "RAL 1003"}, size="8", arm_count_=0, things=("beacon",)))}),
    Machine("order_picker", "Order picker", None, kind=("forklift", "Forklift"), sizes=(Klass("1_6", "1.6 t", 1.6, pk(1.50, .125, .090), 3), Klass("2_5", "2.5 t, two pallets long", 2.5, pk(1.50, .125, .100, 2.40), 2)), plan=picker, **STEERS,
            has={"body": ("picker",), "run": ("pallet_wheels",), "arm": ("picker_lift",), "tool": ("pallet_forks",)}, usual={"size": "1_6", "things": ()}, colour="RAL 3020", about="One stands on it along the shelves and fills pallets by hand; its step goes up to the second shelf.", often=2.5,
            starts={"order_picker_1_6t": ("Order picker, 1.6 t", dict(size="1_6")), "order_picker_2_5t": ("Order picker, 2.5 t, long forks", dict(paint={"scheme": "one", "c1": "RAL 1028"}, size="2_5", tool_load="pallet"))}),
)
