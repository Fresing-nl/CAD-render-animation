"""Front clearances at Full. Work on this set of stands only, never on a cached room."""
from dataclasses import replace
import numpy as np

from ..modular import Values

from ._front import Front


def facts(st, **extra):
    st.v = Values(st.v._module, {**st.v._got, **extra})


def place(st, *, at=None, x=None, y=None, z=None):
    a, b, c = st.place.box
    st.place = replace(st.place, at=at or st.place.at, box=(x or a, y or b, z or c))


def arrange(r, stands, refused):
    def part(slot):
        return stands["in_"+slot]

    def choice(slot):
        return part(slot).part.choice

    def reject(slot, why):
        refused.append(("in_"+slot, why))

    if any("in_"+s not in stands for s in ("wheel", "dashboard", "screen", "driver_seat", "passenger_seat",
                                             "tunnel", "floor", "levers", "linings", "pedals")):
        return
    if not any(isinstance(st.part, Front) for st in stands.values()):
        return
    hip = abs(r.hip[1])
    space = r.dash-r.hip[0]
    h = r.hand
    deck, lever = part("tunnel"), part("levers")
    floor = choice("tunnel")
    control = choice("levers")
    rise = deck.part.rise if isinstance(deck.part, Front) else deck.place.high
    if isinstance(deck.part, Front):
        if rise < deck.place.high and (deck.place.wide > .8 or part("floor").v.rise > .14 or hip < .5):
            reject("tunnel", "The power pack rises into this aisle. Choose the standard cover or a higher cab floor.")
        if rise > .30 and (r.bunk or r.rear_seats) and not deck.v.transition:
            reject("tunnel", "The rear seat or bunk box needs the lower lid. Choose the standard engine cover.")
        if floor == "hump_deck" and hip < .59:
            reject("tunnel", "The broad hump covers the buckle anchor. Choose the standard lid.")
        if floor == "doghouse_deck" and hip < .50:
            # There is room for a narrow service lid between the two belt catches.
            facts(deck, lid_half=round(hip-.34, 3))
            if control != "stalk_shift":
                reject("tunnel", "Only the parking brake fits this narrow lid. Choose the column selector.")
        if floor == "entry_deck":
            if r.floor-r.doors["door_fl"]["low"] < .20 or part("floor").v.rise:
                reject("tunnel", "The sill leaves no 180 mm step here. Choose the level aisle or a lower sill.")
            facts(deck, sill=round(min(part("floor").place.wide/2, r.body.wide-.196)-.025, 4))
        place(deck, z=(-.20 if floor == "entry_deck" else -.038, max(deck.place.high, rise)+.01),
              y=(-r.body.wide, r.body.wide))
        facts(part("dashboard"), tunnel_high=rise)
        if rise > r.dash_top-r.floor-.25:
            reject("tunnel", "The lid would hit the heater. Choose a lower cover or a cab with a higher dashboard.")
    dash = choice("dashboard")
    board = part("dashboard").part
    projection = board.projection if isinstance(board, Front) else 0
    if projection or dash in ("bridge_dash", "split_dash"):
        st = part("dashboard")
        place(st, x=(-max(.10, projection+.030), st.place.box[0][1]), z=(st.place.box[2][0], .25))
    if projection:
        if hip < .54 or space-projection < .37:
            reject("dashboard", "The radio return enters the knee space. Choose a straight dashboard or a deeper cab.")
        screen = part("screen")
        x, y, z = screen.place.at
        place(screen, at=(round(x-projection, 4), y, z))
    wheel = part("wheel")
    if isinstance(wheel.part, Front):
        place(wheel, x=(-.28, max(.50, wheel.place.box[0][1])), y=(-.255, .255), z=(wheel.v.floor, .24))
        if wheel.v.dash[1] > 0 or wheel.v.dash[0] < .20 or (choice("wheel") == "thin_wheel" and wheel.v.dash[0] < .24):
            reject("wheel", "The rim sweeps into the panel. Choose the standard wheel or a deeper cab.")
        if wheel.v.column == "boot":
            # The flange must stand beyond both clevises, on the flat part of the toe board.
            toe = part("pedals").place.at[0] + .264
            facts(wheel, boot_x=round((toe-wheel.place.at[0])*1000, 1))
        if wheel.v.column == "boot" and (hip < .55 or part("floor").v.rise or part("pedals").place.deep < .35):
            reject("wheel_column", "The boot would cover the pedal well. Choose the exposed tube.")
    for slot in ("driver_seat", "passenger_seat"):
        st = part(slot)
        if not isinstance(st.part, Front) or "base" not in st.v._got:
            continue
        # 895 mm above the cushion, plus suspension travel and head clearance.
        if choice(slot) == "high_seat" and st.v.high < 1.295:
            reject(slot, "The high back needs 1295 mm under the roof. Choose the low back or the twin-post head pad.")
        base = st.v.base
        if st.v.foot < {"open":.195, "swivel":.218, "box":.225}.get(base, 0):
            reject(slot+"_base", "The tunnel takes a base fixing. Choose bellows or a wider seat island.")
        if base == "swivel" and min(st.v.back, st.v.low_back) < .25-.001:
            reject(slot+"_base", "The belt reel would turn into the bunk or rear wall. Choose bellows.")
        if choice(slot) == "sport_seat" and (st.v.wide < .87 or choice("linings") == "shelf_card" or st.v.arm == "pod"):
            reject(slot, "The side wings need more room. Choose a slimmer seat and armrest or a pressed door panel.")
        if st.v.arm == "pod" and (slot == "driver_seat" and control not in ("stalk_shift", "rotary_shift")):
            reject(slot+"_arm", "The arm pod covers the lever. Choose the column selector or a short armrest.")
    if choice("passenger_seat") == "double_seat":
        if hip < .595 or rise > .19 or control not in ("stalk_shift", "rotary_shift") or projection:
            reject("passenger_seat", "The second place needs a wide cab, a low cover, a flat dash and a column or rotary selector.")
        place(part("passenger_seat"), y=(-.71, .71))

    # Gear controls stay at the same hand position across floors. A low lid
    # requires a taller plinth, while a stick can reach down to the lid itself.
    x, y, _ = lever.place.at
    at = (x, y, round(r.floor+rise, 4))
    place(lever, at=at)
    if not isinstance(lever.part, Front):
        if isinstance(deck.part, Front) and rise < .15:
            reject("tunnel", "The standard lever would sit too low. Choose the floor stick or column selector first.")
        return
    console = lever.v.console
    if console != "none" and choice("passenger_seat") == "double_seat":
        reject("levers_console", "The double bench needs the aisle. Choose a single passenger seat or leave the aisle open.")
    if console in ("bin", "tray", "stack", "table") and (hip < .595 or projection or rise > .31):
        reject("levers_console", "The tall or wide console needs a wide aisle, a low cover and a straight dashboard. Try twin cups.")
    if console in ("bin", "table", "tray") and (r.bunk or r.rear_seats):
        reject("levers_console", "The rear drawer or second row needs this space. Choose twin cups or a day cab.")
    if console == "stack" and control in ("short_shift", "stick_shift", "seat_shift"):
        reject("levers_console", "The angled stack takes the lever space. Choose the column selector.")
    if console == "cups" and (hip < .54 or projection and space-projection < .40):
        reject("levers_console", "The cup shelf meets the seat or radio. Choose an open aisle.")
    if control == "seat_shift" and (rise > .19 or hip < .59 or part("driver_seat").v._got.get("arm", "none") != "none"):
        reject("levers", "The seat pod needs a wide aisle, low cover and no driver armrest. Try a column selector.")
    if control == "seat_shift":
        from .seat_shift import attach
        attach(part("driver_seat"), lever, h)
    if control == "rotary_shift" and (projection or hip < .55 or r.dash_top-r.floor < .54):
        reject("levers", "The rotary selector needs a flat dashboard and a wider knee opening. Choose the column selector.")
    if control == "short_shift" and rise < .15:
        reject("levers", "The console lever would sit too low. Choose a floor stick or a higher cover.")
    if control == "stick_shift" and (projection and space-projection < .445 or rise > .335):
        reject("levers", "The stick meets the radio or sits too high. Choose the column selector.")
    if control == "stick_shift" and part("driver_seat").v._got.get("arm") == "long" and choice("driver_seat") == "sport_seat":
        reject("levers", "The long arm on the winged seat reaches the stick. Choose a short arm or a column selector.")
    def local(point):
        return tuple(round(float(q), 2) for q in (np.subtract(point, at)*1000))
    cx = {"tray":.16, "bin":.14, "table":.12, "stack":.35}.get(console, .24)
    cy = {"tray":-.100, "bin":-.10, "table":-.085, "stack":-.038}.get(console, -.075 if hip < .58 else -.05)
    dial_x = r.hip[0]+.316
    facts(lever, stick_height=max(450, round(680-rise*1000)),
          column_at=local(np.add(r.wheel, (.068, 0, -.106))),
          dial_at=local((dial_x, h*.310, r.dash_top-.102)), dial_depth=round((r.dash-dial_x+.01)*1000),
          console_at=local((r.hip[0]+cx, h*cy, r.floor+rise)))
    place(lever, x=(-.36, .70), y=(-.65, .65), z=(0, .85))


def accessory_space(sp, mounts):
    """Keep automatic placement and hand-picked accessories on actual fixings."""
    from ..cab_room import SHELF
    free = dict(mounts)
    blocked = {}

    def custom(slot):
        return isinstance(SHELF.get("inner", sp.get(slot)), Front)

    if custom("in_linings"):
        blocked["pocket"] = "The pocket clip needs a standard door lining."
    if custom("in_levers") and sp.get("in_levers_console", "none") != "none":
        blocked["console"] = "Choose Open aisle to free the console pad."
    if sp.get("in_passenger_seat") == "double_seat" or sp.get("in_levers") == "seat_shift":
        blocked["console"] = "The console pad needs a single seat without a selector pod."
    if custom("in_tunnel"):
        blocked["console"] = "The console pad needs the standard service lid."
    for spot in blocked:
        free.pop(spot, None)
    return free, blocked
