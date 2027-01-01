"""Full-only furniture. Reserve motion envelopes before drawing, without
changing the cached survey or adding empty parts to older trucks.
"""
from dataclasses import dataclass, replace

from ..cab_room import Inner, Place, SLOTS, SHELF
from ..looks.cab_materials import Piece
from ..spec import Field, Option

BASE = ("in_bunk_low", "in_under_bunk")
REAR = ("in_bunk_high", "in_lockers_rear")
REPLACE = {
    "locker_wardrobe": (*BASE, "in_bunk_high"),
    "locker_shutter": ("in_bunk_high",),
    "locker_curve": ("in_bunk_high",),
    "cold_twin": (*BASE, *REAR),
    "cold_upright": BASE,
    "cold_drawer": ("in_under_bunk",),
    "table_dinette": (*BASE, "in_curtains"),
    "bed_infill": ("in_under_bunk",),
}
FINISHES = {
    "roof": ("felt", "cloth", "leather", "suede", "imitation"),
    "bed": ("cloth", "suede", "imitation", "leather"),
    "upper": ("cloth", "imitation"),
    "curtain": ("velour", "cloth", "suede"),
    "locker": ("wood", "plastic", "metal", "lacquer"),
    "table": ("wood", "carbon", "lacquer"),
    "cold": ("plastic", "metal"),
}
ASK = {
    "roof": ("canopy", "vent", "anchor"),
    "upper": ("clearance",),
    "bed_infill": ("base",),
    "curtain": ("front", "half", "divider"),
    "cold": ("tunnel_high", "base"),
    "table": ("tunnel_high",),
    "locker_drawer": ("tunnel_high",),
}


@dataclass(frozen=True)
class Furniture(Inner):
    cover: Piece = None


def fitting(key, label, slot, make, standard):
    group = key.split("_")[0]
    cover = Piece(FINISHES[group], standard)
    choices = (standard, *(k for k in cover.options() if k != standard))
    material = Field("material", label + " material", tuple(
        Option(k, k[4:].replace("_", " ").capitalize(), float(k == standard)) for k in choices))
    taken = ("in_things",) if group == "table" and key != "table_dinette" else REPLACE.get(key, ())
    fields = (material,)
    if group in ("bed", "upper"):
        linen = (Option("none", "None", 1.), Option("rail_linen", "Ivory linen", 0.),
                 Option("cab_plain", "Plain cloth", 0.), Option("cab_twill", "Blue twill", 0.))
        fields += tuple(Field(name, name.capitalize(), linen) for name in ("sheet", "blanket", "pillow"))
    return Furniture(key, label, make, slot=slot, weight=0, cover=cover, fields=fields,
                     asks=("hand", *ASK.get(key, ASK.get(group, ()))), takes=taken)


def arrange(r, places, want):
    chosen = {slot: m for slot, key in want.items()
              if isinstance(m := SHELF.get("inner", key), Furniture) and m.slot == slot}
    if not chosen:
        return places, want, []
    ps, want, refused = places.copy(), want.copy(), []
    wall = ps["in_back_wall"]
    hip = r.hip[0] - wall.at[0]
    head = ps["in_lamps"].says["anchor"]
    vent = ps["behind_roof"].says["vent"]
    roof = ps["in_roof"]
    tunnel = ps["in_tunnel"].high
    low = ps.get("in_bunk_low")
    # Keep a seat back, its belt reel and the carriage at the rear stop.
    seat_end = hip - ps["in_driver_seat"].says["back"]
    # Two conversions must not silently remove the same supporting unit.
    reserved = {}
    for slot in sorted(chosen):
        m = chosen[slot]
        key = m.id

        def reject(reason):
            refused.append((slot, f"{m.label} – {reason}"))
            want.pop(slot)

        other = next((s for s in m.takes if s in want), None)
        if other:
            reject(f"it replaces {SLOTS[other].lower()}. Set {SLOTS[other]} to Standard first.")
            continue
        common = next((s for s in m.takes if s in reserved), None)
        if common:
            reject(f"it needs the same space as {reserved[common]}. Set that choice to Standard.")
            continue
        if key in ("cold_portable", "cold_chest") and (
                want.get("in_bunk_low") in ("bed_slide", "bed_waist", "bed_lift")
                or "in_under_bunk" in want or want.get("in_table") == "table_dinette"):
            reject("the extended bunk or drawer needs the aisle. Keep a fixed bed and standard storage.")
            continue
        if key == "curtain_blind" and ("in_lockers_rear" in want or "in_lockers_rear" in ps):
            reject("the roller runs behind the rear cupboard. Choose side wings.")
            continue
        if key in ("cold_twin", "cold_upright") and seat_end < (.728 if key == "cold_twin" else .671):
            reject("the open door would catch the passenger seat. Choose a longer sleeper.")
            continue
        if key == "roof_audio" and roof.deep < 1.1:
            reject("the 900 mm speaker console reaches the windscreen. Choose a deeper cab.")
            continue
        if key == "curtain_divide" and "in_bunk_high" in ps:
            # Measured from the rear bow to the leading edge, plus the rail return.
            reach = {"upper_fold": .75, "upper_shelf": .87}.get(want.get("in_bunk_high"), .68)
            if ps["in_curtains"].at[0]-wall.at[0] < reach:
                reject("the divider rail crosses the upper bunk. Choose side wings.")
                continue
        if key == "bed_split" and "in_curtains" in want and want["in_curtains"] not in (
                "curtain_pair", "curtain_wings", "curtain_band", "curtain_scallop"):
            reject("the head section needs the divider space. Choose side wings.")
            continue
        if slot == "in_roof":
            ps[slot] = replace(roof, says={**roof.says, "anchor": head, "vent": vent})
        elif slot == "in_lockers_front":
            depth, height = {"locker_open": (.245, .16), "locker_flap": (.34, .32),
                             "locker_pair": (.315, .30)}[key]
            if slot not in ps or ps[slot].high < height+.012 or ps[slot].deep < depth+.04:
                reject("the header would cover the windscreen. Choose a higher roof.")
        elif slot == "in_curtains":
            if slot not in ps or ps[slot].wide < 2.06:
                reject("the rail ends meet the pillars. Choose a wider cab.")
            elif key in ("curtain_divide", "curtain_blind") and not low:
                reject("the rear seats or front seats occupy this rail. Choose a sleeper.")
            elif key in ("curtain_scallop", "curtain_band") and ps[slot].at[2]-r.eye[2] < (
                    .272 if key == "curtain_scallop" else .165):
                reject("the hem would cross the driver's view. Choose side wings.")
        elif slot == "in_table" and key != "table_dinette":
            if ps["in_dashboard"].wide < 2 or r.dash-r.hip[0] < .69 or r.dash_top-r.floor < .46:
                reject("the door shelf or passenger knee is in the way. Choose a longer, wider cab.")
            else:
                ps[slot] = Place(slot, (r.dash, 0, r.dash_top), 2., .77, .49,
                                 ((-.60, .17), (-1., 1.), (0, .49)), {"tunnel_high": tunnel})
        elif not low or low.wide < 2.08:
            reject("choose a wide sleeper with space behind the seats.")
        elif slot == "in_bunk_high":
            if slot not in ps or ps[slot].says["clearance"] < (.72 if key == "upper_shelf" else .61):
                reject("there is too little space above the mattress. Choose a higher sleeper.")
            else:
                p = ps[slot]
                ps[slot] = replace(p, deep=.86, box=((0, .86), p.box[1], (-.09, p.box[2][1])))
        elif slot == "in_bunk_low":
            if seat_end < (.733 if key in ("bed_fixed", "bed_split") else .722):
                reject("the seat backs need this space at the rear stop. Choose a longer sleeper.")
            else:
                bottom = -low.says["base"] if key == "bed_infill" else 0
                ps[slot] = replace(low, deep=.855, box=((0, .855), low.box[1], (bottom, .31)))
        elif slot == "in_under_bunk":
            if low.deep < .68 or ps[slot].high < .29:
                reject("the slide would hit the seat base. Choose a longer sleeper.")
            else:
                p = ps[slot]
                base = tunnel+.31
                ps[slot] = replace(p, high=base, box=(*p.box[:2], (0, base)),
                                   says={**p.says, "tunnel_high": tunnel})
                p = ps["in_bunk_low"]
                ps["in_bunk_low"] = replace(p, at=(*p.at[:2], r.floor+base))
        elif slot == "in_lockers_rear":
            h = wall.high - .10
            if h < 1.53 or seat_end < .64:
                reject("the door or the lowered bed needs this space. Choose a high sleeper.")
            else:
                ps[slot] = Place(slot, wall.at, 2., .625, h, ((0, .625), (-1., 1.), (0, h)))
        else:
            if key == "cold_drawer" and (seat_end < .73 or want.get("in_bunk_low") == "bed_infill"):
                reject("the drawer needs a long sleeper and a raised bed. Remove the dinette infill.")
                continue
            if key == "table_dinette" and seat_end < .71:
                reject("the pedestal and benches need a longer sleeper.")
                continue
            if key in ("cold_chest", "cold_portable") and seat_end < .695:
                reject("the lid needs a longer aisle behind the gear controls. Choose a longer sleeper.")
                continue
            base = low.at[2]-r.floor
            if key == "cold_drawer":
                base = tunnel + .29
                p = ps["in_bunk_low"]
                ps["in_bunk_low"] = replace(p, at=(*p.at[:2], r.floor+base))
            ps[slot] = Place(slot, wall.at, 2., 1.42, 1.32, ((0, 1.42), (-1., 1.), (0, 1.32)),
                             {"tunnel_high": tunnel, "base": base})
        if slot in want:
            reserved.update(dict.fromkeys(m.takes, m.label))
    # Short runners leave the pull behind the tunnel chest even at full extension.
    if want.get("in_cold") in ("cold_portable", "cold_chest") and "in_under_bunk" in ps:
        ps["in_under_bunk"] = replace(ps["in_under_bunk"], deep=.49)
    # Omit the stock divider beside a raised headrest or tall fridge.
    if "in_curtains" not in want and "in_curtains" in ps and (
            want.get("in_bunk_low") == "bed_split" or want.get("in_cold") == "cold_twin"):
        p = ps["in_curtains"]
        ps["in_curtains"] = replace(p, says={**p.says, "divider": 0.})
    return ps, want, refused


def free_mounts(sp, mounts):
    """No load or loose accessories on a removed deck, hinge or pad."""
    blocked = set()
    for slot in SLOTS:
        m = SHELF.get("inner", sp.get(slot))
        if not isinstance(m, Furniture) or m.slot != slot:
            continue
        if "in_bunk_low" in (slot, *m.takes) or m.id in ("locker_drawer", "cold_drawer"):
            blocked.update(("bunk", "wall"))
        if slot == "in_cold":
            blocked.add("console")
        if "in_things" in m.takes:
            blocked.update(("dash", "outer", "centre"))
        if slot == "in_curtains":
            blocked.update(("visor", "header", "pillar"))
        if slot == "in_roof":
            blocked.add("roof")
    return {k: v for k, v in mounts.items() if k not in blocked}
