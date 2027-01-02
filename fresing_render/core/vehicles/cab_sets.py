"""Whole interiors. Expand an order into the same editable choices as a hand-built cab.
Only the Full page asks for one. The cab survey decides which pieces can stand together.
"""
from dataclasses import dataclass, replace
import random
import re

from . import cab_room as room, cab_things, modular, spec

STEPS = ("As delivered", "Set up for work", "Retrimmed", "Built in", "Fully redone")
COLOURS = ("cab_main", "cab_second", "cab_accent", "cab_thread")
DEFAULT = ("#475263", "#252D36", "#9EABBA")


@dataclass(frozen=True)
class Interior:
    title: str
    step: int
    colours: str
    wheel: str
    dash: str
    gauges: str
    seat: str
    cover: str
    seam: str
    deck: str
    shift: str
    front: str
    rear: str


# Front and rear are the shelf's permanent choices. No cab ids or dimensions.
SETS = {
    "town": Interior("Town rounds", 1, "435773 222931 90A6BF", "padded", "straight", "pods", "low",
                     "twill", "plain", "crown", "stalk", "pressed_card", "roof_felt locker_open"),
    "night": Interior("Night trunk", 1, "414852 1D242F 95ADBD", "wing", "split", "glass", "high",
                      "herringbone", "plain", "crown", "stalk", "pull_card", "roof_tray locker_flap bed_fixed upper_fold cold_drawer curtain_pair"),
    "quarry": Interior("Quarry shift", 2, "58564D 282929 C8852B", "padded", "radio", "hybrid", "low",
                       "vinyl", "plain", "hump", "stick", "shelf_card", "roof_felt locker_open curtain_blind"),
    "crew": Interior("Crew van", 2, "445365 2A3040 F4B341", "padded", "straight", "pods", "head",
                     "basket", "plain", "level", "stalk", "pull_card double_seat", "roof_felt locker_pair curtain_blind"),
    "winter": Interior("Winter crossing", 3, "674433 21252A 9CD7ED", "wing", "split", "glass", "high",
                       "grained", "double", "level", "stalk", "padded_card", "roof_tray bed_fixed locker_shutter cold_drawer curtain_pair"),
    "market": Interior("Market nights", 3, "AD643E 502F24 FFE3AE", "padded", "modular", "rings", "head",
                       "velour", "pipes", "spine", "short", "padded_card", "roof_felt bed_fixed locker_flap curtain_scallop table_board"),
    "channel": Interior("Cross-channel", 4, "DBCAA9 4E302A AF8858", "wing", "bridge", "hybrid", "high",
                        "smooth", "double", "level", "stalk", "padded_card", "roof_tray bed_fixed locker_pair curtain_divide table_slide cold_drawer"),
    "bonnet": Interior("Long bonnet", 4, "AC663B 42291E F2D6A3", "slotted", "modular", "rings", "head",
                       "old", "pipes", "doghouse", "stick", "padded_card", "roof_button upper_shelf locker_flap cold_upright curtain_pair"),
    "pearl": Interior("Pearl room", 5, "F1E8CF 164F43 D3AF68", "flat", "split", "glass", "sport",
                      "perforated", "diamonds", "level", "stalk", "padded_card", "roof_button bed_split locker_curve curtain_pair cold_drawer"),
    "saloon": Interior("Curved saloon", 5, "882333 501B27 F8E1B9", "thin", "modular", "rings", "head",
                       "smooth", "piping", "crown", "stalk", "padded_card", "roof_roll locker_curve table_dinette"),
}
META = ("cab_interior", "cab_step", "cab_manual")
ACCESSORIES = ("cab_load", "cab_number", "cab_plates", "cab_items")
PREFIX = tuple(k+"_" for k in room.INSIDE)
HEX = re.compile("#[0-9A-Fa-f]{6}")


# Only offer colour channels used by that kind of trim. Switches, instruments,
# lamps, plates and cold storage keep the maker-independent hardware finishes.
CHANNELS = {
    "in_driver_seat": (0, 1, 2, 3), "in_passenger_seat": (0, 1, 2, 3),
    "in_dashboard": (0, 2), "in_wheel": (0, 2), "in_levers": (0,),
    "in_floor": (1,), "in_tunnel": (0, 1), "in_linings": (0, 2, 3),
    "in_roof": (0, 1, 2), "in_lockers_front": (0, 1), "in_lockers_rear": (0,),
    "in_bunk_low": (0, 2, 3), "in_bunk_high": (0, 2), "in_back_wall": (2,),
    "in_curtains": (0,), "in_table": (0,),
}
SUFFIX = ("_dye", "_second_dye", "_accent_dye", "_thread_dye")


def swatches(slot):
    return [(slot+SUFFIX[i], i) for i in CHANNELS.get(slot, ())]


def piece_palette(sp, slot):
    colours = list(palette(sp))
    for k, i in swatches(slot):
        value = sp.get(k)
        if isinstance(value, str) and HEX.fullmatch(value):
            colours[i] = value
        elif i == 3 and not sp.get("cab_thread"):
            colours[i] = colours[2]
    return tuple(colours)


def fields(sp):
    """Optional fields in the vehicle text. An untouched truck writes none of these."""
    for k in META:
        if k in sp:
            yield spec.Text(k, "Interior choice", 4096, room.GROUP)
    for k in COLOURS:
        if k in sp or sp.get("quality") == "full":
            yield spec.Text(k, k[4:].capitalize(), 7, room.GROUP, shape=True, letters="#0123456789abcdefABCDEF")
    for slot in CHANNELS:
        for k, i in swatches(slot):
            if k in sp or sp.get(slot) not in (None, "standard"):
                yield spec.Text(k, COLOURS[i][4:].capitalize(), 7, room.GROUP, shape=True, letters="#0123456789abcdefABCDEF")


def palette(sp):
    colours = [sp.get(k) for k in COLOURS]
    out = tuple(c if isinstance(c, str) and HEX.fullmatch(c) else d for c, d in zip(colours, DEFAULT))
    thread = colours[-1]
    return (*out, thread if isinstance(thread, str) and HEX.fullmatch(thread) else out[-1])


def is_piece(k):
    return k in room.INSIDE or k.startswith(PREFIX)


def manual(sp):
    pins = set((sp.get("cab_manual") or "").split())
    if not sp.get("cab_interior"):
        pins.update(k for k in room.INSIDE if sp.get(k) not in (None, "standard"))
        pins.update(k for k in COLOURS if sp.get(k))
    return pins


def pin(sp, choices):
    """Selecting a finish keeps its parent as well, even after saving and reopening."""
    keep = manual(sp)
    for k, v in choices.items():
        slot = next((s for s in room.INSIDE if k == s or k.startswith(s+"_")), None)
        if slot:
            keep.add(slot)
        elif k in COLOURS:
            if v:
                keep.add(k)
            else:
                keep.discard(k)
    return " ".join(sorted(keep)) or None


def _recipe(key, step):
    s = SETS[key]
    colours = s.colours.split() if step >= min(3, s.step) else [c[1:] for c in DEFAULT]
    out = dict(zip(COLOURS, ("#"+c for c in colours)))
    out.update(cab_interior=key, cab_step=str(step))
    stock = step < min(s.step, 3)
    built = step >= 4
    retrim = step >= 3
    seat = s.seat if step >= min(4, s.step) else "head"
    out.update(in_driver_seat=seat+"_seat", in_passenger_seat=seat+"_seat",
               in_wheel=("padded" if stock else s.wheel)+"_wheel",
               in_dashboard=("straight" if step < min(s.step, 5) else s.dash)+"_dash",
               in_instruments=("pods" if stock else s.gauges)+"_gauges",
               in_levers=("stalk" if stock else s.shift)+"_shift",
               in_tunnel=("crown" if stock else s.deck)+"_deck",
               in_floor="show_floor" if step == 5 else "comfort_floor" if retrim else "work_floor",
               in_roof="roof_felt", in_linings="pressed_card")
    if step >= 2 or key == "night":
        out["in_levers_console"] = "none" if key == "crew" else "cups"
    if step >= min(s.step, 3):
        for part in s.front.split():
            out[room.SHELF.get("inner", part).slot] = part
    if step == 5:
        out["in_linings"] = "padded_card"
    for part in s.rear.split():
        if step < min(s.step, 4) and part.startswith(("table_", "cold_", "locker_", "roof_")):
            continue
        if step < min(s.step, 2) and part.startswith("curtain_"):
            continue
        out[room.SHELF.get("inner", part).slot] = part
    if step >= 2:
        if step == 2:
            out["in_things"] = "work_things"
        out.setdefault("in_lockers_front", "locker_open")
        if "table_dinette" not in s.rear:
            out.setdefault("in_curtains", "curtain_pair")
    if built:
        out.update(in_wheel_column="lift", in_driver_seat_arm="short", in_passenger_seat_arm="short")
        if out.get("in_table") != "table_dinette":
            out.setdefault("in_cold", "cold_drawer")
        if step == 5:
            out.update(in_lamps="show_lamps", in_back_wall="back_wall_show")
            if key == "pearl":
                out["in_back_wall_colour"] = "bunk_ivory"
            if s.step < 4:
                out.update(in_roof="roof_audio", in_dashboard="bridge_dash")
    if retrim:
        out.update(in_wheel_material="cab_smooth", in_tunnel_material="cab_cut_pile" if step == 5 else "cab_loop",
                   in_curtains_material="cab_plush", in_roof_material="cab_suede")
        out["in_dashboard_fascia"] = "cab_walnut_lacquered" if key == "bonnet" else "cab_painted" if step == 5 else "cab_fine"
    cover = ("grained" if retrim else "twill") if stock or retrim and s.step < 3 else s.cover
    for slot in ("in_driver_seat", "in_passenger_seat", "in_linings"):
        out[slot+"_material"] = "cab_"+cover
        out[slot+"_sewing"] = s.seam if retrim and s.step >= 3 else "double" if retrim else "plain"
    return out


# A shorter relative before the cab's own standard. Omitting optional furniture
# leaves the original support or sleeping place in the cab.
NEAR = {"sport_seat": "head_seat", "high_seat": "head_seat", "double_seat": "head_seat",
        "radio_dash": "straight_dash", "wrap_dash": "bridge_dash", "locker_flap": "locker_open",
        "locker_pair": "locker_open", "curtain_scallop": "curtain_band", "curtain_band": "curtain_wings",
        "curtain_blind": "curtain_wings", "curtain_divide": "curtain_pair",
        "cold_upright": "cold_drawer", "cold_drawer": "cold_portable", "bed_split": "bed_waist",
        "stick_shift": "stalk_shift", "short_shift": "stalk_shift", "rotary_shift": "stalk_shift",
        "doghouse_deck": "hump_deck", "hump_deck": "spine_deck", "level_deck": "crown_deck",
        "roof_audio": "roof_felt", "upper_shelf": "upper_fold"}


def _belongs(key, slot):
    return key == slot or key.startswith(slot+"_")


def _hand(key, pins):
    return any(_belongs(key, slot) for slot in pins)


def _fit(sp, order, pins, transfer=False):
    """Consult the same front and rear clearance checks as individual edits.
    Retry one rejected field at a time so another fitting can become legal again.
    """
    frame = spec.design_of(sp).frame
    base = {k: v for k, v in sp.items() if not is_piece(k) and k not in (*COLOURS, *META)}
    said = {}
    while True:
        candidate = {**base, **order}
        fs = {f.id: f for f in room.fields(candidate)}
        for k in list(order):
            if k not in fs or not fs[k].takes(order[k]):
                order.pop(k)
                candidate.pop(k, None)
        new = frame.read(candidate)
        lay = frame.layout(new)
        bad = list(lay.inner[1])
        bad.extend((c.fields[0], c.text) for c in lay.clashes if c.fields and c.fields[0] in ACCESSORIES)
        if not bad:
            break
        k, why = next(((k, reason) for k, reason in bad if not _hand(k, pins) and k not in ACCESSORIES), bad[0])
        if _hand(k, pins) or k in ACCESSORIES:
            # Restore just the interfering automatic choice. A console or arm
            # belongs to its parent even when the refusal names only the child.
            restored = False
            for other in room.INSIDE:
                if other in pins or other not in order:
                    continue
                trial = {n: v for n, v in new.items() if not _belongs(n, other)}
                trial.update({n: v for n, v in sp.items() if _belongs(n, other)})
                tested = frame.layout(frame.read(trial))
                if not any(k in c.fields for c in tested.clashes):
                    said.setdefault(other, (next(o.label for o in fs[other].options if o.id == order[other]), why))
                    order = {n: v for n, v in order.items() if not _belongs(n, other)}
                    order.update({n: v for n, v in sp.items() if _belongs(n, other)})
                    restored = True
                    pins = pins | {other}
                    break
            else:
                if not transfer:
                    return _keep_compatible(sp, order, pins, why)
                if k in ACCESSORIES:
                    # An item may have no mount in a shorter cab. Keep the others.
                    items = list(order.get(k) or ())
                    if not items:
                        raise ValueError(why)
                    for i in range(len(items)):
                        trial = {**new, k: items[:i]+items[i+1:]}
                        if len(frame.layout(trial).clashes) < len(lay.clashes):
                            break
                    order[k] = items[:i]+items[i+1:]
                    said[k] = (fs[k].label, why)
                    continue
            if restored:
                continue
        if k not in order:
            raise ValueError(why)
        old = order.pop(k)
        replacement = NEAR.get(old, "standard")
        if replacement != "standard":
            order[k] = replacement
        field = fs[k]
        label = next(o.label for o in field.options if o.id == old)
        first, reason = said.get(k, (label, why))
        said[k] = (first, reason)
    notes = []
    for k, (label, reason) in said.items():
        f = fs.get(k)
        if k in ACCESSORIES:
            notes.append(f"{label} changed. {reason}")
            continue
        alt = next((o for o in f.options if o.id == new.get(k)), None) if f else None
        name = alt.label if alt and alt.id != "standard" else "cab standard" if k in room.places(lay.room) else "left out"
        notes.append(f"{label} → {name}. {reason}")
    if lay.clashes:
        raise ValueError(lay.clashes[0].text)
    return new, notes


def _keep_compatible(sp, order, pins, why):
    """Several simultaneous conflicts. Start with the known working cab."""
    frame = spec.design_of(sp).frame
    new = {**sp, **{k: v for k, v in order.items() if not is_piece(k)}}
    notes = []
    for slot, title in room.INSIDE.items():
        if slot in pins:
            continue
        trial = {k: v for k, v in new.items() if not _belongs(k, slot)}
        trial.update({k: v for k, v in order.items() if _belongs(k, slot)})
        trial = frame.read(trial)
        if frame.layout(trial).clashes:
            notes.append(f"{title} kept to fit your choices. {why}")
        else:
            new = trial
    return new, notes


def _transfer(sp, saved):
    if saved.get("kind") != "truck":
        raise ValueError("Choose a saved truck.")
    if saved.get("cab_plates"):
        saved = cab_things.without_names(saved)
    order = {k: v for k, v in saved.items() if (is_piece(k) or k in (*COLOURS, *META, *ACCESSORIES))
             and v is not None and v != "standard"}
    # A saved truck with nothing on the dash also clears a previous load.
    sp = {k: v for k, v in sp.items() if k not in ACCESSORIES}
    return _fit(sp, order, manual(saved), transfer=True)


def apply(sp, key="", step=None, *, seed=None, saved=None, reset=False):
    if sp.get("kind") != "truck" or not spec.is_full(sp):
        raise ValueError("Choose Full detail on a truck first.")
    if saved is not None:
        return _transfer(sp, saved)
    key = key or sp.get("cab_interior") or "town"
    if key not in SETS:
        raise ValueError("Choose an interior from the list.")
    if seed is not None and step is None:
        step = current_step(sp)
    step = step or SETS[key].step
    if step not in range(1, 6):
        raise ValueError("Choose a step from 1 to 5.")
    order = _recipe(key, step)
    pins = set() if reset else manual(sp)
    if sp.get("cab_items") or sp.get("cab_plates") or sp.get("cab_load") not in (None, "standard"):
        order.pop("in_things", None)
    for k in pins:
        if k in COLOURS or k in room.INSIDE:
            order = {a: b for a, b in order.items() if a != k and not a.startswith(k+"_")}
            order.update({a: b for a, b in sp.items() if (a == k or a.startswith(k+"_")) and b is not None})
    order["cab_manual"] = " ".join(sorted(pins)) or None
    if seed is not None:
        rng = random.Random(seed)
        for seat in ("in_driver_seat", "in_passenger_seat"):
            if seat not in pins:
                order[seat+"_material"] = rng.choice(("cab_check", "cab_twill", "cab_basket") if step < 3 else
                                                     ("cab_grained", "cab_smooth", "cab_perforated"))
        order["cab_number"] = rng.randrange(100000)
        if sp.get("cab_plates"):
            sp = cab_things.without_names(sp)
    return _fit(sp, order, pins)


def dressed(sp, pieces):
    """Put the dye on the individual Full shape key, including the trim on the door leaf."""
    if not any(sp.get(k) for k in COLOURS) and not any(k.endswith("_dye") and v for k, v in sp.items()):
        return pieces
    out = []
    for p in pieces:
        slot = "in_linings" if p.kind == "cab" else getattr(p.module, "slot", "")
        if slot in room.INSIDE:
            dyes = piece_palette(sp, slot)
            p = replace(p, v=modular.Values(p.module, {**p.v._got, "cab_dyes": dyes}))
        out.append(p)
    return out


def finish(part):
    """Swatch and dye channel. Hardware, labels, lights and restraints keep their own materials."""
    from .looks.cab_materials import BOOK
    name = part.name
    if name.endswith(" THREAD"):
        return part.mat, 4
    if name.endswith((" WELT", " PIPING", " BINDING")) or " BUTTON " in name and part.mat in BOOK:
        return "cab_smooth", 3
    if name.startswith(("SIDE TRIM ", "DASH RETURN", "KNEE BOLSTER")) and part.mat in ("black", "trim", "rail_linen", "interior"):
        return "cab_fine", 1
    if name in ("FLOOR COVER", "CLIPPED MAT"):
        return "cab_loop" if part.mat == "seat" else "cab_ribbed", 2
    if part.mat not in BOOK or part.mat in ("cab_brushed", "cab_polished"):
        return part.mat, 0
    second = name.startswith(("BACK ROLL", "SPORT WING", "CUSHION LEFT", "CUSHION RIGHT", "BACK SHELL",
                              "LINER", "COLUMN", "CURTAIN", "LID", "DECK", "CARPET", "GRIP"))
    return part.mat, 2 if second else 1


def dress_mesh(data, parts, dyes):
    """Per-face channel, per-corner grain coordinates and per-point contact mask.
    These optional arrays travel through the existing piece cache, including split doors.
    """
    import numpy as np
    from . import looks
    from .looks import cab_surface
    tags = [finish(q) for q in parts]
    if not any(role for _, role in tags):
        return
    count = [len(q.T) for q in parts]
    data["mat"] = np.repeat([looks.KEYS.index(k) for k, _ in tags], count).astype("i2")
    data["dye"] = np.repeat([role for _, role in tags], count).astype("i1")
    data["palette"] = np.array([int(c[1:], 16) for c in dyes], "i4")
    cuts = np.zeros((sum(count), 3, 3), "f4")
    touched = np.zeros(len(data["V"]), "f4")
    i = j = 0
    for part, (_, role) in zip(parts, tags):
        if role:
            cuts[i:i+len(part.T)] = cab_surface.cuts(part, (1, 0, 2) if "CUSHION" in part.name else (1, 2, 0))
            if part.name.startswith(("STEERING RIM", "CUSHION", "MAT", "ARM PAD", "BACK INLAY", "GRIP", "CLIPPED MAT")):
                centre = (part.V.max(0)+part.V.min(0))/2
                radii = np.maximum(.035, np.ptp(part.V, axis=0)*.44)
                touched[j:j+len(part.V)] = cab_surface.touch(part.V, (centre, radii))
        i += len(part.T)
        j += len(part.V)
    data.update(cab_cut=cuts, cab_touch=touched)


def current_step(sp):
    step = sp.get("cab_step")
    return int(step) if step in ("1", "2", "3", "4", "5") else 1


def finishes(sp, kind):
    """Offer one material or seam to every fitting that declares it compatible."""
    out = {}
    for f in room.fields(sp):
        if not is_piece(f.id) or f.sort != "one":
            continue
        if kind == "sewing" and not f.id.endswith("_sewing"):
            continue
        for opt in f.options:
            if kind == "sewing" or opt.id.startswith("cab_"):
                out.setdefault(opt.id, (opt.label, {}))[1][f.id] = opt.id
    return out
