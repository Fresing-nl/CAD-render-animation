"""Full interiors for the low-floor bus and touring coach. Only these pieces need new meshes."""
from dataclasses import replace

from .. import modular
from ..spec import Number, entry
from ..parts import opened

# A control operates all instances, but each hinge has its own node in a split bus.
MOVES = {
    "driver": ("cab_gate", "Driver's door"),
    "ramp": ("access_ramp", "Wheelchair ramp"),
    "wheelchair": ("tip_seat", "Folding seat"),
    "rack": ("bin_lid", "Overhead bins"),
    "travel": ("tray", "Seat tables"),
    "toilet": ("wc_door", "Toilet door"),
    "kitchen": ("galley", "Kitchen cupboard"),
}


def controls(sp):
    city = sp["design"] == "bus_city"
    fittings = {entry(e)[0] for e in (sp["inside"] if sp.get("inside") is not None else ("wheelchair",) if city else ("toilet",))}
    if city:
        fittings.add("driver")
        if (sp.get("doors") or "front_middle") in ("front_middle", "three") and (sp.get("door_more") or "double") == "double":
            fittings.add("ramp")
    else:
        fittings.add("rack")
        if (sp.get("seat") or "travel") == "travel":
            fittings.add("travel")
    return tuple(Number(key, label + " open", 0, 100, 5, "%", True, "What stands open")
                 for name, (key, label) in MOVES.items() if name in fittings)


def fit(lay, pieces, split):
    """Retain the real floor under each piece. The roof edge is lower than the coach ceiling."""
    out, L = [], lay.level
    coach = lay.bus.id == "coach"
    ceiling = round(min(L.roof - .035, L.floor + L.ceiling) if coach else L.edge - .004, 4)
    on_box = {(r.x, r.side, r.z) for r in lay.rows if r.stand < 0}
    middle = next((g for g in lay.gaps if g.slot == "middle" and g.leaves == 2), None)
    if not coach and middle:
        from ..bus_frame import Shape
        from ._access import ramp
        x = (middle.x0 + middle.x1) / 2
        m = Shape("ramp", "Boarding ramp", ramp, full=True)
        v = modular.Values(m, {"floor_z": lay.floor_at(x)})
        pieces.append(modular.Piece(m, v, (x, 0, 0), (1, lay.s), kind="inside"))
    berth = next((p for p in pieces if coach and p.module.id == "luggage_room"
                  and p.v.room[1] - p.v.room[0] >= 1.95 and p.v.room[5] - p.v.room[4] >= .78), None)
    for i, p in enumerate(pieces):
        if p is berth:
            m = replace(p.module, full=True)
            out.append(replace(p, module=m, v=modular.Values(m, dict(p.v._got, berth=True))))
            continue
        if p.module.id == "sill_room" and not coach:
            m = replace(p.module, full=True)
            out.append(replace(p, module=m, v=modular.Values(m, dict(p.v._got, low="low" in L.tags))))
            continue
        if p.kind not in ("seat", "inside", "roof", "floor", "person"):
            out.append(p)
            continue
        m, got = p.module, dict(p.v._got)
        if "ceiling" in got:
            got["ceiling"] = round(ceiling - got["floor_z"], 4)
        if p.kind == "roof":
            got["lining"] = ceiling
        if p.kind == "person":
            got["box_row"] = (p.at[0], p.turn[1], p.at[2]) in on_box
            got["touring"] = coach
            if coach and got["who"] < 8 and abs(p.at[1]) > .9:
                p = replace(p, at=(p.at[0], p.turn[1] * .957, p.at[2]))
            if 10 <= got["who"] < 20:
                # Keep shoes and the strap clear of the stowed ramp.
                if middle and middle.x1 < p.at[0] < middle.x0:
                    p = replace(p, at=(p.at[0], -.085 * lay.s, p.at[2]))
                got["grip_y"] = .40 - p.turn[1] * p.at[1]
                got["rail"] = min(1.95, ceiling - p.at[2] - .20)
        if m.id == "pole":
            got["side"] = p.turn[1]
            got["bar_z"] = min(ceiling - .20, L.floor + 1.95)
            got["reach"] = round(.4 - abs(p.at[1]), 3)
        if m.id == "aisle":
            got["standing"] = lay.one("people") == "full"
        if p.kind == "person" and got["who"] == 20:
            p = replace(p, at=(*p.at[:2], max(L.driver, lay.floor_at(lay.driver_x))))
        if m.id == "driver":
            m = replace(m, budget=(85000, 900, 60))
            got["floor_z"] = lay.floor_at(lay.driver_x)
            got["driver_z"] = max(L.driver, got["floor_z"])
            got["ceiling"] = round(ceiling - got["floor_z"], 4)
        if p.kind == "seat":
            # Behind a rear-facing dinette seat is the cab partition.
            got["has_trays"] = m.id == "travel" and p.turn[0] == 1
            # Never thin away buckles or thread to meet the distance-level limit.
            m = replace(m, budget=(24000, 420, 36))
        if m.id in MOVES:
            key, label = MOVES[m.id]
            got["fraction"] = 0 if split else (lay.num(key) or 0) / 100
            p = replace(p, tag="" if m.id == "driver" else f"_in_{i}")
        m = replace(m, full=True)
        out.append(replace(p, module=m, v=modular.Values(m, got)))
    return out


def swing(b, v, nodes=None):
    if v.fraction and not v.split:
        b.out = opened(b.out, b.doors, {n: v.fraction for n in nodes or b.doors})


def poses(lay):
    result = {}
    for p in lay.full_pieces(True):
        if p.module.id not in MOVES or not p.module.full:
            continue
        key = MOVES[p.module.id][0]
        if key == "tray" and not p.v.has_trays:
            continue
        if f := lay.num(key):
            nodes = ("tray_0", "tray_1") if key == "tray" else (key,)
            for node in nodes:
                result[p.prefix + node + p.tag] = f / 100
    return result
