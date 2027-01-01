"""1017m. Measured mounting strips, repeatable dressing and individual pieces at Full only.
See tasks/1017/THINGS-API.md. Places and clearance are in metres, product drawings in mm.
"""
from dataclasses import dataclass, replace
from functools import lru_cache
from math import cos, sin

import numpy as np

from . import kit, modular, spec
from .cab_things_list import catalogue
from .cab_things_list import _plates as plates
from .cab_things_list._draw import Drawing, cable
from .parts import opened

GROUP = "Inside the cab"
LABELS = {
    "dash": "Passenger dash", "centre": "Centre of dash", "outer": "Outer dash",
    "left": "Foot of windscreen, left", "middle": "Foot of windscreen, middle", "right": "Foot of windscreen, right",
    "visor": "Sun visor", "header": "Over windscreen", "pillar": "Mirror pillar",
    "console": "Centre console", "pocket": "Door pocket", "wall": "Back wall",
    "bunk": "Bunk shelf", "roof": "Under roof", "floor": "Passenger floor",
}
LOAD = {"standard": "Nothing", "few": "A few", "lived": "Lived in", "full": "Full"}
spec.AS_USUAL.add("cab_load")


@lru_cache(None)
def choices():
    opts = []
    for key, thing in catalogue().items():
        where = (spec.Option("auto", "Where it fits"), *(spec.Option(p, LABELS[p]) for p in thing.places.split()))
        opts.append(spec.Option(key, thing.label, fields=(spec.Field("place", "Place", where),
                                                         plates.pick("colour", "Colour", ("auto", *plates.COLOURS)))))
    return (spec.Field("cab_load", "Personal things", tuple(spec.Option(k, label) for k, label in LOAD.items()), group=GROUP),
            spec.Number("cab_number", "Arrangement number", 0, 99999, 1, "", group=GROUP),
            spec.Several("cab_plates", "Windscreen name plates", plates.OPTIONS, group=GROUP, most=4),
            spec.Several("cab_items", "Add accessories", tuple(opts), group=GROUP, most=64))


def without_names(sp):
    """Keep the mounts and finishes when a truck leaves the project. entry() copies the options."""
    if not choices()[2].takes(sp["cab_plates"]):
        return {k: v for k, v in sp.items() if k != "cab_plates"}
    items = []
    for e in sp["cab_plates"]:
        who, own = spec.entry(e)
        own.pop("name", None)
        items.append([who, own] if own else who)
    return {**sp, "cab_plates": items}


def fields(sp):
    if sp.get("quality") != "full" and not any(k in sp for k in ("cab_load", "cab_items", "cab_number", "cab_plates")):
        return ()
    return choices()


@dataclass(frozen=True)
class Place:
    name: str
    at: tuple
    size: tuple                  # available depth, width and height
    fixing: str
    on: str = "body"


def places(r):
    """Keep the driver's side of the dash and both knee spaces empty. Only the sill has writing.
    Each hanging strip reserves the whole swing. The passenger mat and bunk carry soft things.
    """
    from . import cab_room
    if hasattr(r, "_thing_mounts"):
        return r._thing_mounts
    ps = cab_room.places(r)
    h, x, z = r.hand, r.dash, r.dash_top
    small = r.screen_half < .9
    out = {}

    def add(name, at, size, fixing, on="body"):
        out[name] = Place(name, tuple(round(float(a), 5) for a in at), size, fixing, on)

    # The outer boards face forward even in a right-hand drive cab. Short glass has a shallow
    # instrument hood below the first board. A second pair can share the middle strip.
    width = min(.40, (r.screen_half-.06)/2)
    for name, y, w in (("left", 1.5*width, width), ("middle", 0, 2*width), ("right", -1.5*width, width)):
        edge = float(r.ahead(abs(y)+w/2, z+.15))
        a = min(x+.236, edge-.017)
        if small:
            a = x + (.093 if name == "middle" else .075)
        add(name, (a, y, z-.002), (.024, w, .19), "Dash clips")

    # Three separate pad areas, outside the airbag lid, cowl and navigation display.
    for name, y, w in (("dash", -.445, .365), ("centre", -.148, .206), ("outer", -.78, .28)):
        front = min(out["middle"].at[0], out["right"].at[0]) - .025
        if small:
            front = x+.059
        add(name, ((x+.051+front)/2, h*y, z-.002), (max(0., front-x-.051), w, .143), "Non-slip pad")
    # Two strips below the brow and a short passenger-side return. Keep at least 60 mm
    # above the driver's horizontal sight line, including the lowest tip of any fringe.
    brow = r.screen_high-.012
    for name, y, w in (("visor", .46, .46), ("header", -.155, .75), ("pillar", -.84, .25)):
        y = y*h
        a = float(r.ahead(abs(y)+w/2, brow))-.05
        add(name, (a, y, brow), (.082, w, max(0., min(.186, brow-r.eye[2]-.06))), "Header clip")
    # The engine cover has a flat centre. The whole travel of both levers is on the other side.
    limit = min(.135, abs(ps["in_levers"].at[1])-.097)
    edge = min(.28, abs(r.passenger[1])-.284)
    length = min(.39, x-r.hip[0]-.15)
    add("console", (r.hip[0]+.09+length/2, h*(limit-edge)/2, r.floor+ps["in_tunnel"].high),
        (length, edge+limit, .31), "Console pad")
    floor = ps["in_floor"].says
    add("floor", (r.heel[0]-.046, -abs(floor["driver_y"])*h, r.floor+.011),
        (.22, min(.32, 2*(abs(floor["driver_y"])-r.tunnel_half-.02), .15 if floor["rise"] else .32), .14), "Mat grip")
    door = r.doors["door_fl"]
    dx = (door["front"]+door["rear"])/2+.05
    dz = r.floor+.235
    dy = float(r.across(dx, dz))-.068
    add("pocket", (dx, -h*dy, dz), (.25, .055, .113), "Pocket clip", "door_fr" if h > 0 else "door_fl")
    if not r.rear_seats:
        base = max(r.floor+.66, r.says.get("bunk_z", 0)+.16)
        top = min(r.says.get("bunk_high_z", 10)-.16, float(r.above(r.back+.16))-.12)
        add("wall", (r.back+.104, 0, base), (.10, min(.54, 2*edge), max(0., min(.32, top-base))), "Wall cleat")
    if r.bunk:
        bed = ps["in_bunk_low"]
        add("bunk", (r.back+bed.deep/2, -.24*h, bed.at[2]+.144),
            (bed.deep-.09, min(1.13, bed.wide-1.0), .20), "Bunk shelf mat", "in_bunk_low.lift")
    rx = r.hip[0]+.305
    from .cab_inside._trim import surface
    ceiling = ps["in_roof"]
    height = surface(ceiling.says["canopy"])
    low = min(height(rx + dx - ceiling.at[0], y) for dx in (-.056, 0., .056) for y in (0., .29))
    add("roof", (rx, 0, ceiling.at[2] + low - .030), (.112, .58, .08), "Roof screws")
    r._thing_mounts = out
    return out


@dataclass(frozen=True)
class Fit:
    key: str
    place: Place
    at: tuple
    size: tuple
    own: dict


def intersect(a, b):
    """The origin is on the bottom face. Leave three millimetres between products."""
    return all(abs(x-y+(.5*(u-v) if axis == 2 else 0)) < (u+v)/2+.003
               for axis, (x, y, u, v) in enumerate(zip(a.at, b.at, a.size, b.size)))


def boards_for(r, sp):
    """The plate list visible on the page, including a preset until the first manual edit."""
    if sp.get("cab_plates") is not None:
        return sp["cab_plates"]
    load = sp.get("cab_load")
    if load not in ("lived", "full"):
        return []
    boards = [["driver", {"form": "neon", "style": "round", "ink": "cab_sky"}]]
    if load == "full" and (r.screen_half >= .9 or sp.get("in_things", "standard") == "standard"):
        boards.append(["passenger", {"form": "backlit", "ink": "cab_ink", "ground": "cab_cream"}])
    return boards


def fit(r, sp):
    """Manual choices first. Pack each strip from its middle out. A preset fills gaps only."""
    from .cab_inside._fit import accessory_space
    from .cab_inside._furniture import free_mounts
    spots, blocked = accessory_space(sp, free_mounts(sp, places(r)))
    done, refused = [], []
    seed = int(sp.get("cab_number") or 0)
    people = set()
    tray = sp.get("in_things", "standard") != "standard"
    load = sp.get("cab_load", "standard")
    for entry in boards_for(r, sp):
        who, own = spec.entry(entry)
        index = plates.PERSON.index(who)
        label = plates.OPTIONS[index].label
        if who in people:
            refused.append(("cab_plates", f"{label} already has a name plate."))
            continue
        people.add(who)
        if tray and r.screen_half < .9 and index in (1, 2):
            refused.append(("cab_plates", f"{label} needs the space taken by the dash tray. Set Small things to Standard."))
            continue
        data = plates.values(who, own, seed)
        if data["form"] not in ("engraved", "wood", "pennant") and data["ground"] == data["ink"]:
            refused.append(("cab_plates", "Choose different colours for the letters and background."))
            continue
        right = (index in (1, 2)) == (r.hand > 0)
        spot = spots["middle" if index >= 2 else "right" if right else "left"]
        lane = spots["left"].size[1]
        y = lane*(.5 if index >= 2 else 1.5)*(-1 if right else 1)
        w = plates.WIDTH[data["size"]]*.001
        on_hood = r.screen_half < .9 and index == 0
        # The shallow bonnet cab has no ledge ahead of its cowl.
        rise = 111 if not on_hood else 37
        a, _, z = spot.at
        # One leg of the inboard passenger board straddles the driver's hood.
        if r.screen_half < .9 and index == 3:
            data["step_side"] = r.hand
        if on_hood:
            z = r.dash_top+.072
        done.append(Fit("plate", spot, (a, y, z), (.024, w, .001*(rise+68)), dict(data, rise=rise)))

    def put(key, own):
        thing = catalogue()[key]
        requested = own.get("place", "auto")
        order = thing.places.split() if requested == "auto" else [requested]
        d, w, height = (a*.001 for a in thing.size)
        for name in order:
            if tray and name == "dash":
                continue
            p = spots.get(name)
            if p is None or any(a > b+1e-6 for a, b in zip((d, w, height), p.size)):
                continue
            above = p.fixing in ("Header clip", "Roof screws")
            x, y, z = p.at
            if above:
                z -= height
            # Re-centre a run when adding to it. Two halves fit even if the first
            # one started in the middle. Do not disturb neighbours on other mounts.
            used = [q for q in done if q.place == p]
            length = sum(q.size[1]+.006 for q in used)+w
            if length > p.size[1]+1e-7:
                continue
            colour = own.get("colour", "auto")
            if colour == "auto":
                colour = ("cab_ocean", "cab_claret", "cab_honey")[seed % 3]
            tilt = .018*(spec.draw(seed, key, len(done))-.5) if name in ("bunk", "console", "dash", "outer", "centre") else 0
            run = used+[Fit(key, p, (x, y, z), (d, w, height), dict(tint=colour, angle=tilt))]
            start = y-length/2
            moved = []
            for item in run:
                a, _, c = item.at
                moved.append(replace(item, at=(a, start+item.size[1]/2, c)))
                start += item.size[1]+.006
            others = [q for q in done if q.place != p]
            if not any(intersect(u, v) for u in moved for v in others):
                done[:] = others+moved
                return True
        return False

    for e in sp.get("cab_items") or ():
        key, own = spec.entry(e)
        if not put(key, own):
            label = LABELS.get(own.get("place"), "this cab")
            reason = blocked.get(own.get("place"), f"{catalogue()[key].label} needs more free room in {label}.")
            refused.append(("cab_items", reason))
    count = {"standard": 0, "few": 3, "lived": 8, "full": 64}[load]
    if count:
        for key in sorted(catalogue(), key=lambda k: spec.draw(seed, "cab", k)):
            if count and key not in {q.key for q in done} and put(key, {}):
                count -= 1
    return done, refused


def prepare(lay):
    """Called once on a new truck layout, after all ordinary choices have been checked."""
    if "cab_items" not in getattr(lay, "f", {}) or lay.sp.get("quality") != "full":
        return
    # A change of display quality leaves the truck's original choices intact. Resolve
    # the newly visible defaults here, only on the private layout used to draw the page.
    for f in lay.f.values():
        if f.group == GROUP and f.sort == "one":
            lay.sp.setdefault(f.id, modular.first(f))
    lay.said["cab_number"] = 0
    if not (lay.sp.get("cab_items") or lay.sp.get("cab_plates") or lay.one("cab_load") != "standard"):
        return
    if any(not f.takes(lay.sp.get(f.id, "standard" if f.id == "cab_load" else None)) for f in choices()):
        return
    # listed() works on this layout's private copy. Leave the automatic choice in
    # the saved vehicle so changing Personal things can still choose different boards.
    if lay.sp.get("cab_plates") is None:
        lay.sp["cab_plates"] = boards_for(lay.room, lay.sp)
    lay.cab_fittings, bad = fit(lay.room, lay.sp)
    for name, why in bad:
        lay.clash(why, name)


def make(v):
    thing = catalogue()[v.thing]
    d = Drawing(v.tint, getattr(v, "crowded", False))
    depth, width, height = thing.size
    thing.draw(d)
    d.node = "body"
    if thing.powered:
        if v.fixing in ("Header clip", "Roof screws"):
            d.box("POWER SOCKET", "bezel", (17, 16, 7), (0, 0, height-2))
            d.pipe("LAMP LEAD", "rubber", [(0, 0, height-5), (0, 15, height-11), (0, 29, height-6)], 1.6)
        elif v.fixing == "Wall cleat":
            d.box("WALL SOCKET", "bezel", (22, 38, 22), (-16, 35, 10))
            d.pipe("TV LEAD", "rubber", [(-11, 35, 12), (-12, 72, 7), (-9, 87, 12), (0, 91, 40)], 1.8)
        else:
            cable(d, depth, width, 16)
    if v.fixing == "Header clip":
        d.box("BROW BRACKET", "bezel", (v.reach, 14, 4), (v.reach/2, 0, height-3))
    elif v.fixing == "Roof screws":
        d.box("ROOF PAD", "rubber", (22, 38, 17), (0, 0, height+4))
    elif v.fixing == "Wall cleat":
        d.box("WALL CLEAT", "black", (v.reach, width*.6, 12), (-v.reach/2, 0, 6))
    elif v.fixing == "Pocket clip":
        d.box("POCKET CLIP", "bezel", (depth*.6, 84, 7), (0, v.side*42, 3.5))
    else:
        d.box("GRIP PAD", "rubber", (depth*.88, width*.88, 2), (0, 0, 1), .8)
        if v.fixing == "Mat grip":
            for y in (-40, 40):
                d.box("MAT GRIP", "rubber", (104, 8, 3), (0, y, -1.4))
    model = d.model()
    model.parts = [kit.true_sides(q) for q in model.parts]
    if v.angle:
        a, b = cos(v.angle), sin(v.angle)
        turn = np.array(((a, -b, 0), (b, a, 0), (0, 0, 1)))
        model.parts = [q.moved(turn) for q in model.parts]
        model.lamps = [replace(q, at=tuple(turn @ q.at), aim=tuple(turn @ q.aim)) for q in model.lamps]
    if v.door:
        node, pivot, how, far, fraction = v.door
        for q in model.parts:
            q.node = node
        model.doors[node] = kit.Door(pivot, how, far)
        if fraction and not v.split:
            share = {node: fraction}
            model.parts = opened(model.parts, model.doors, share)
            # Follow the same two points as a door lamp in slots._hung.
            aims = [kit.Part("p", "body", np.array([q.at, np.add(q.at, q.aim)]), np.zeros((0, 3), int),
                             np.zeros((2, 3)), node) for q in model.lamps]
            model.lamps = [replace(q, at=tuple(p.V[0]), aim=tuple(p.V[1]-p.V[0]))
                           for q, p in zip(model.lamps, opened(aims, model.doors, share))]
    return model


def pieces(lay, base):
    """Fit about the cab zero, including the drop of its suspension on this chassis."""
    from . import cab_move, slots
    cab = next(p for p in base if p.kind == "cab")
    mount = cab_move.of_slot(getattr(cab, "module", None), "cab", ())
    r = lay.room
    out = [q for q in base if not (q.prefix == "in_things." and lay.one("in_things") == "standard")]
    # Keep the fittings and all the names in a packed cab. Tiny lettering
    # and knurling then use the same face colours with fewer facets.
    crowded = len(lay.cab_fittings) > 16 or sum(len(q.own.get("glyphs", ())) for q in lay.cab_fittings) > 80
    for i, q in enumerate(lay.cab_fittings):
        data = dict(q.own, crowded=crowded)
        prefix = f"in_things_{i}."
        if q.key == "plate":
            module = modular.Module("cab_name_plate", "Windscreen name plate", plates.make, full=True)
        else:
            thing = catalogue()[q.key]
            module = modular.Module("cab_item_"+q.key, thing.label, make, full=True,
                                    moving={"pendant": thing.label} if thing.swings else {})
            x, y, z = q.at
            reach = 0
            if q.place.fixing == "Header clip":
                reach = (float(r.ahead(y, z+q.size[2]))-x+.019)*1000
            if q.place.name == "wall":
                reach = (x-float(r.behind(y, z))+.018)*1000
            data.update(thing=q.key, fixing=q.place.fixing, reach=round(reach, 2), door=(), side=-r.hand)
            if q.place.on.startswith("door_"):
                node, side = q.place.on, -r.hand
                info = r.doors["door_fl"]
                pivot = tuple(a*s-b for a,s,b in zip(info["hinge"], (1,side,1), q.at))
                fraction = slots.stands(lay.cab, lay.cab_values()).get(node, 0.)
                data["door"] = (node, pivot, info["how"], side*info["far"], fraction)
                prefix = ""
        at = tuple(a+b for a,b in zip(cab.at, q.at))
        out.append(modular.Piece(module, modular.Values(module, data), at, node=q.place.on if q.place.name == "bunk" else mount,
                                 kind="inside", prefix=prefix, shelf="truck"))
    return out
