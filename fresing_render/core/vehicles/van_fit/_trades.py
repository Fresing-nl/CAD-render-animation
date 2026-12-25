"""A look per trade (task 0887f): one click sets what such a van has in, on and round it. No real company. Lettering: task 0883k.

``trade(sp, "electrician")`` -> (the van's text with it, sentences for what does not fit this van). A trade changes the lists, the paint and a few
choices; the van's type, length and roof stay as they are.
"""
from __future__ import annotations

import copy
from dataclasses import dataclass, field

LISTS = ("left", "right", "floor", "inside", "on_roof", "at_rear", "at_front", "outside")


@dataclass(frozen=True)
class Trade:
    id: str
    label: str
    about: str
    colour: str
    lists: dict = field(default_factory=dict)
    more: dict = field(default_factory=dict)        # other choices, only taken when the van has them: {"rear_doors": "glass"}


def _t(i, label, about, colour, more=None, **lists):
    return Trade(i, label, about, colour, lists, more or {})


SHELVES = lambda kind="workshop", fill="full", h=1.25, d=.35: ("shelves", {"kind": kind, "fill": fill, "height": h, "depth": d})       # noqa: E731
TRADES = {t.id: t for t in (
    _t("parcel", "Parcel service", "Shelves for parcels on both walls, a cage by the door, a lit step", "RAL 5018", {"wall": "none"},
       left=["parcel_shelves"], right=[("parcel_shelves", {"fill": "half"})], floor=[("roll_cage", {"fill": "half"})], inside=[("lining", {"kind": "plastic"}), "load_light"], at_rear=[("step", {"style": "wide"}), "sensors"], outside=["side_step"]),
    _t("builder", "Builder", "Sacks on a pallet, a generator, a ladder and pipes on the rack, a tow bar", "RAL 9016", {"rear_doors": "doors"},
       left=[SHELVES("open", "half")], floor=[("pallet", {"kind": "sacks", "fill": "half"}), "generator"], inside=["lining", "lashing_rails"], on_roof=[("rack", {"metal": "black"}), ("ladder", {"metres": 3.0}), "pipe_tube"],
       at_rear=["towbar", "step", "work_rear"], at_front=[("bar_low", {"finish": "black"})], outside=["mud_flaps", ("side_bars", {"finish": "black"})]),
    _t("electrician", "Electrician", "Drawers and bins on both walls, reels of cable, a ladder and a tube on the bars", "RAL 5010", {"rear_doors": "glass"},
       left=[SHELVES(), "reels"], right=[SHELVES("bins")], floor=["cases"], inside=["lining", "load_light"], on_roof=["roof_bars", ("ladder", {"metres": 3.0}), "pipe_tube"], at_rear=["towbar", "grilles", "sensors"], outside=["door_lamp"]),
    _t("plumber", "Plumber and welder", "A bench with a vice, gas bottles in their holder, a welding machine, long pipes on the roof", "RAL 6005", {"rear_doors": "doors"},
       left=["bench", SHELVES("bins")], right=["bottles"], floor=["welder"], inside=["lining", "load_light"], on_roof=["roof_bars", ("pipe_tube", {"metres": 3.0}), ("ladder", {"metres": 2.5})],
       at_rear=["towbar", "step", "work_rear"], outside=["door_lamp"]),
    _t("painter", "Painter", "Buckets, open shelves, two ladders' room on the roof", "RAL 9016", {"rear_doors": "glass"},
       left=[SHELVES("open")], right=["hooks"], floor=["paint", "paint"], inside=[("lining", {"kind": "plastic"})], on_roof=["rack", ("ladder", {"metres": 3.0})], at_rear=[("step", {"style": "tube"})]),
    _t("gardener", "Gardener", "A mower, tools on the board, a tow bar for the trailer", "RAL 6018", {"rear_doors": "doors"},
       left=["tool_board", SHELVES("open", "half")], floor=["mower", "sacks"], inside=["lining", "lashing_rails"], on_roof=[("rack", {"metal": "black"}), "walkway"], at_rear=["towbar", ("rear_ladder", {"metal": "black"})],
       at_front=[("bar", {"finish": "black", "lamps": "none"})], outside=["mud_flaps"]),
    _t("cleaner", "Cleaner", "A water tank with a pressure washer, shelves for what cleans, a ventilator", "RAL 5012", {"rear_doors": "glass"},
       left=[SHELVES("open")], floor=["water_tank"], inside=[("lining", {"kind": "plastic"}), "load_light"], on_roof=["roof_bars", ("ladder", {"metres": 2.5}), "vent"], at_rear=["step", "sensors"], outside=["side_step"]),
    _t("port", "Port service", "Seen from afar: amber bar, orange bands, work lamps all round, a drum of cable", "RAL 1007", {"rear_doors": "doors"},
       left=[SHELVES("bins")], right=["tool_board"], floor=["cable_drum", "cases"], inside=["lining", "lashing_rails", "load_light"], on_roof=["amber_bar", ("rack", {"metal": "black"}), "aerials"],
       at_rear=["towbar", "step", ("work_rear", {"count": "two"}), ("rear_marks", {"style": "orange"})], at_front=["bar", "flash_front"], outside=["side_lamps", ("side_marks", {"style": "orange"}), "mud_flaps"]),
    _t("offshore", "Offshore and wind-turbine crew", "Harnesses and ropes, tool cases, a guard with lamps, room for long things on the roof", "RAL 5011", {"rear_doors": "doors", "drive": "four"},
       left=[SHELVES(), "hooks"], right=["hooks"], floor=["cases", ("cases", {"fill": "half"})], inside=["lining", "lashing_rails", "load_light"], on_roof=[("light_bar", {"style": "round"}), ("rack", {"metal": "black"}), "pipe_tube", "walkway"],
       at_rear=["towbar", "step", "work_rear", ("rear_ladder", {"metal": "black"})], at_front=["guard"], outside=[("side_bars", {"finish": "black"}), "mud_flaps", "side_lamps"]),
    _t("road", "Road works", "Red and yellow marks, long amber bars front and rear, cones and signs", "RAL 2011", {"rear_doors": "doors"},
       left=[SHELVES("open", "half")], floor=["cones", "cones", "generator"], inside=["lining", "lashing_rails"], on_roof=["amber_bar", "amber_bar_rear"], at_rear=["towbar", "step", "flash_rear", "rear_marks"], at_front=["flash_front"],
       outside=["side_marks", "mud_flaps", "side_lamps"]),
)}


def listed(entries) -> list:
    """As a list of the van's text has it: an id, or [id, its own choices]."""
    return [e if isinstance(e, str) else [e[0], dict(e[1])] for e in entries]


def trade(sp: dict, i: str) -> tuple:
    """The van's text as this trade has it, and what does not fit this van, one sentence each."""
    from .. import van_frame as F
    t, out = TRADES[i], copy.deepcopy(sp)
    have = {f.id: f for f in F.fields(out)}
    for n, v in t.more.items():
        if n in have and have[n].takes(v):
            old = out.get(n)
            out[n] = v
            if any(n in c.fields for c in F.FRAME.layout({**out, **{q: [] for q in LISTS if q in have}}).clashes):
                out[n] = old
    for n in LISTS:
        if n in have:
            out[n] = []
    out["paint"] = {**out.get("paint", {}), "scheme": "one", "c1": t.colour}
    said, before = [], {c.text for c in F.FRAME.layout(out).clashes}
    for n in LISTS:
        for e in listed(t.lists.get(n, ())) if n in have else ():
            new = {**out, n: [*out[n], e]}
            bad = [c.text for c in F.FRAME.layout(new).clashes if c.text not in before]
            if bad:
                said.append(bad[0])
            else:
                out = new
    return out, said
