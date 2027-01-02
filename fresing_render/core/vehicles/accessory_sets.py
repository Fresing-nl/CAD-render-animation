"""1017f. A set is one edit of the ordinary lists. There is no saved preset
to reapply behind the driver's back. Keep working equipment and locked rows.
"""
from . import spec

# Label, roof in fitting order, front, sides, mirrors, visor.
SETS = {
    "distance": ("Long distance", ("brow_rail", "cb_whips"), (), (), "painted_mirrors", "visor_tinted"),
    "site": ("Building site", ("beacons", "oval_floods"), ("bull_bar",), (), "mirror_guard", "visor_flat"),
    "heavy": ("Heavy haulage", ("beacons", "light_bar", "rear_floods"), ("boards_front",), (), "mirror_long", "visor_deep"),
    "timber": ("Timber", ("round_spots", "rear_floods"), ("bull_bar",), ("ladder",), "mirror_guard", "visor_deep"),
    "milk": ("Milk", ("roof_sign", "rear_floods"), ("pin_lights",), (), "painted_mirrors", "visor_flat"),
    "night": ("Night", ("led_rail",), ("low_spots", "pin_lights"), (), "mirror_two", "visor_lamps"),
    "classic": ("Classic", ("show_sign", "horns"), ("low_spots",), (), "frame_mirrors", "short_visor"),
    "fleet": ("Plain fleet", (), (), (), "standard", "standard"),
}
KEEP = {"blue_beacons", "blue_bar", "blue_grille", "plough", "sight_arm"}
WARNING = {"beacons", "front_beacons"}
WORK = set("""builder sand skips concrete refuse food_waste glass sweeping sewer suction_dig watering
              council roadworks reach gritting recovery timber machines wind_parts heavy cable""".split())


def warning(sp):
    """Only add a warning light automatically for work that calls for one."""
    return (sp.get("permit") == "yes" or sp.get("use") in WORK
            or sp.get("crane", "none") != "none" or sp.get("body") in {
                "tipper", "tipper_three", "gritter", "mixer", "road_works", "recovery", "sweeper",
                "hook_lift", "skip_loader", "timber", "cherry_picker", "road_marking"})


def fit(sp, key, locks=()):
    from .truck_frame import FRAME

    _, roof, front, side, mirrors, visor = SETS[key]
    new, said = dict(sp), []
    for field in ("roof", "front", "side"):
        if field not in locks:
            new[field] = [e for e in spec.listed(sp, field) if spec.entry(e)[0] in KEEP]
    for field, part in (("mirrors", mirrors), ("visor", visor)):
        if field in locks or not FRAME.field(sp, field):
            continue
        options = FRAME.field(sp, field).ids()
        if part not in options:
            said.append(f"{SETS[key][0]}: using the usual {field} on this cab.")
            part = "standard"
        why = FRAME.why_not(new, field, part)
        if why:
            said.append(why)
        else:
            new[field] = part
    for field, items in (("roof", roof), ("front", front), ("side", side)):
        if field in locks:
            continue
        for item in items:
            why = FRAME.why_not(new, field, item)
            if why and item == "beacons":
                item = "front_beacons"
                why = FRAME.why_not(new, field, item)
            if not why and field == "roof" and sp.get("permit") == "yes":
                roof = FRAME.value({**new, field: new[field]+[item]}, field)
                if not any(spec.entry(e)[0] in WARNING for e in roof):
                    why = "Keep the roof clear for the permit beacons."
            if why:
                said.append(why)
            else:
                new[field].append(item)
    return {k: v for k, v in new.items() if v != sp.get(k)}, said


def chances(sp, use, fleet=False):
    """Independent probabilities for Random. Earlier options have first call on space."""
    if fleet:
        return {"roof": {}, "front": {}, "side": {}}
    if use in ("showman", "veteran") or sp.get("cab_set") == "show":
        return {"roof": {"show_sign": .68, "round_spots": .85, "horns": .85, "cb_whips": .55},
                "front": {"low_spots": .65, "pin_lights": .75}, "side": {"ladder": .12}}
    if warning({**sp, "use": use}):
        return {"roof": {"rear_floods": .38, "oval_floods": .23}, "front": {"pin_lights": .05},
                "side": {"ladder": .14}}
    return {"roof": {"roof_sign": .42 if use == "milk" else .05, "brow_rail": .08, "led_rail": .04,
                     "cb_whips": .06}, "front": {"pin_lights": .04}, "side": {}}


def random_list(sp, field, seed):
    """Random for Things alone keeps the body's equipment and its beacon rules."""
    use = sp.get("use", "")
    weights = chances(sp, use)[field].copy()
    if field == "roof" and warning(sp) and sp.get("permit") != "yes":
        weights = {"beacons": .8, **weights}
    selected = [e for e in spec.listed(sp, field) if spec.entry(e)[0] in KEEP]
    for key, chance in weights.items():
        if spec.draw(seed, field, key) < chance and not spec.why_not({**sp, field: selected}, field, key):
            selected.append(key)
    return selected
