"""Trains that drive on the tracks, in the project (task 0905e2). The rules: ``core/rail_drive.py`` (a trip through the net), ``core/rail_hand.py``
(driven by hand), ``core/rail_pose.py`` (how it stands on its rails); hand-over note ``tasks/0905/DRIVE-API.md``.

``FRTrain`` (``scene.fresing.trains``)
    the user's work: ``trip`` (where it stands, where it goes: ``rail_drive.to_text``), ``hand`` (the last drive by hand: ``rail_hand.take``) and
    ``plays`` (which of both), its vehicles (``cars``). Its places, turnouts and speeds are worked out again: ``ride_of``.
The app's own train
    vehicles in moving parts (``vehicles.add(…, parts=True)``), each with ``MARK`` = JSON [train, place in it, turned, set] as task 0905g writes it.
    What it is made of is read from the vehicles themselves, so another wagon or load counts at once.
The user's own model
    one object. Where its wheels are comes from its set-up in 4 Motion (task 0847a) or the finder, and is kept in ``own`` / ``fit``. Wheels with a
    joint turn.
Build (``prepare``, ``bake``, ``cleared``: the hooks of ``steps/rail_drive.py``)
    every vehicle's place, its beams, bogies and wheelsets as they hang on it, as few keys (``core/rail_keys.py``). Nothing runs while it plays.
    Stop puts the train at the start of its way.
"""

from __future__ import annotations

import json
import math
from dataclasses import replace

import bpy
import numpy as np
from bpy.props import BoolProperty, CollectionProperty, EnumProperty, FloatProperty, IntProperty, PointerProperty, StringProperty
from mathutils import Matrix, Quaternion

from ..core import rail_drive as R
from ..core import rail_hand as H
from ..core import rail_keys as K
from ..core import rail_pose as RP
from ..core.rail_net import Place
from ..core.words import plural
from . import build, rails, vehicle_rail, vehicles

MARK = vehicle_rail.TRAIN                    # on a vehicle: JSON [train, place in it, turned, set]
TOL = 0.0007                         # m between a keyed bogie or wheelset and where it really is, along each axis
TURN = 0.0003                        # … of its turn (half radians): under 1 mm at a wheel
BODY, NODS = 0.001, 0.0001           # the same of a vehicle's body: 2 mm at its ends. (Its bogies are keyed against the body as it is keyed)
ROLL = 0.006                         # rad of a wheel: 3 mm on its tread
SNAP = 0.35                          # m a wheel gauge may differ from the track's and still be meant for it
READY = (                            # what "Put a train on the track" offers; every one of them is drawn, none is a plain box
    ("GOODS", "Goods train", "An electric locomotive and container wagons", ("electric", ("container_60", 1))),
    ("GOODS_LONG", "Goods train, long wagons", "An electric locomotive and container wagons of 90 ft in two halves", ("electric", (("unit", "container_90"), 1))),
    ("REGIONAL", "Regional train", "A regional train with a cab at each end", (("unit", "regional"),)),
    ("INTERCITY", "Intercity train", "An intercity train with a cab at each end", (("unit", "intercity"),)),
    ("DOUBLE", "Double deck train", "A double deck intercity train", (("unit", "double_deck"),)),
    ("FAST", "High speed train", "A high speed train", (("unit", "fast"),)),
    ("LOCO", "Locomotive alone", "One electric locomotive", ("electric",)),
    ("SHUNTER", "Diesel shunter", "A short locomotive to fetch or leave wagons", ("shunter_new",)),
    ("FLAT", "Container wagon", "A 60 ft wagon with empty pins for a loose container", ("container_60",)),
    ("COILS", "Coil wagon", "An empty cradle with its hoods open at the front", ("coils",)),
    ("HOPPER", "Hopper", "A loaded hopper with discharge gates on both sides", ("hopper",)),
    ("TIPPING", "Tipping wagon", "Two tubs that empty to one side", ("tipping",)),
    ("SLIDING", "Sliding wall wagon", "Open its sliding wall on the loading side", ("sliding_four",)),
    ("METRO", "Metro", "A metro set with doors on both sides", (("unit", "metro"),)),
    ("TRAM", "Tram", "An articulated tram with low steps", (("unit", "tram"),)),
)
WAGONS = ("GOODS", "GOODS_LONG")     # those that get the number of wagons
_RIDES: dict = {}                    # item name -> (what it was made from, Ride or the words why not)
_TRIPS: dict = {}                    # text -> Trip
_TRAINS: dict = {}                   # what the vehicles are -> rail_pose.Train
_READY: dict = {}                    # step of a running Build -> (item name, Ride)
STATS: dict = {}
SAID = [""]                          # why the last typed value was not taken


# ------------------------------------------------------------------------------------------------- the settings

def _renamed(self, _context) -> None:
    old = self.get("_old_name", "")
    have = {x.name for i, x in enumerate(items(self.id_data)) if x != self}
    base = self.name.strip() or old or "Train"             # (a step finds its train by its name: never empty, never twice)
    new, n = base, 2
    while new in have:
        new, n = f"{base} {n}", n + 1
    if new != self.name:
        self["name"] = new
    self["_old_name"] = new
    if old and old != new:
        for a in getattr(self.id_data.fresing, "animations", ()):
            for b in a.blocks:
                if b.kind == "TRAIN" and b.train == old:
                    b.train = new
        _RIDES.pop(old, None)


def _plays_changed(self, _context) -> None:
    changed(self.id_data, self, stands=True)


def _of_trip(what: str, low: float = 0.0, high: float = 1e6):
    """get / set of a number of the trip."""
    def get(self):
        try:
            return float(getattr(read(self), what)) / (_unit()[0] if what == "speed" else 1.0)
        except ValueError:
            return 0.0

    def set_(self, v):
        v = min(max(float(v), low), high) * (_unit()[0] if what == "speed" else 1.0)
        _typed(self, lambda t: replace(t, **{what: 0.0 if what == "speed" and v < 0.1 else round(v, 4)}))
    return {"get": get, "set": set_}


def _of_goal(what: str):
    """get / set of a number of the picked stop."""
    def get(self):
        g = picked_goal(self)
        return float(getattr(g, what)) / (_unit()[0] if what == "speed" else 1.0) if g is not None else 0.0

    def set_(self, v):
        i = self.goal
        if picked_goal(self) is None:
            return
        v = max(float(v), 0.0) * (_unit()[0] if what == "speed" else 1.0)
        _typed(self, lambda t: with_goal(t, i, **{what: 0.0 if what == "speed" and v < 0.1 else round(v, 4)}))
    return {"get": get, "set": set_}


def _stops_get(self):
    g = picked_goal(self)
    return g is not None and not g.through


def _stops_set(self, on):
    i = self.goal
    if picked_goal(self) is not None:
        _typed(self, lambda t: with_goal(t, i, through=not on, **({} if on else {"wait": 0.0})))


def _typed(item, change) -> None:
    """A typed value: into the trip, or the words why not."""
    SAID[0] = ""
    try:
        write(item.id_data, item, change(read(item)))
    except ValueError as exc:
        SAID[0] = str(exc)


def _unit() -> tuple:
    """(km/h of one, its name) of the speeds the panel shows."""
    from . import drive
    one, name = drive.unit_for(None)
    return one * 3.6, name


class FRTrainCar(bpy.types.PropertyGroup):
    thing: PointerProperty(type=bpy.types.Object)


class FRTrain(bpy.types.PropertyGroup):
    """Task 0905e2: a train, or a model of the user's own, on the scene's tracks."""
    name: StringProperty(name="Name", default="Train", update=_renamed,
                         description="The train's name, as the Train step shows it. Double-click to rename")
    trip: StringProperty()                   # rail_drive.to_text: where it stands, where it goes (the train itself only for an own model)
    hand: StringProperty()                   # rail_hand.take: the last drive by hand
    plays: EnumProperty(name="Drives", default="TRIP", update=_plays_changed,
                        items=[("TRIP", "Where you click", "It goes to the places you clicked, by itself", 0),
                               ("HAND", "As you drove it", "It repeats your last drive by hand", 1)],
                        description="What the animation plays")
    cars: CollectionProperty(type=FRTrainCar)
    own: StringProperty()                    # the user's own model: its axles (rail_drive.own as JSON)
    fit: StringProperty()                    # … and how it stands over them (JSON, 16 numbers: middle on the rails -> its own coordinates)
    home: BoolProperty()                     # while an animation is built that moves it
    goal: IntProperty(default=-1)            # the picked stop
    speed: FloatProperty(name="Speed", min=0.0, soft_max=160.0, step=500, precision=0, **_of_trip("speed", high=1000.0),
                         description="How fast it goes at most. 0: as fast as the train and its tracks allow. It speeds up and brakes as heavy as it is")
    wait: FloatProperty(name="Waits first", min=0.0, soft_max=60.0, step=100, precision=1, **_of_trip("wait"),
                        description="How long it stands before it leaves, in seconds")
    sway: FloatProperty(name="Sway", min=0.0, max=5.0, soft_max=2.0, step=10, precision=2, **_of_trip("sway", high=5.0),
                        description="How much the bodies sway and nod on their springs. 1: as usual, 0: not at all")
    goal_wait: FloatProperty(name="Stands here", min=0.0, soft_max=120.0, step=100, precision=1, **_of_goal("wait"),
                             description="How long it stands at the picked stop before it goes on, in seconds")
    goal_speed: FloatProperty(name="Speed to here", min=0.0, soft_max=160.0, step=500, precision=0, **_of_goal("speed"),
                              description="How fast it goes at most on the way to the picked stop. 0: as fast as it may")
    goal_stops: BoolProperty(name="Stops here", get=_stops_get, set=_stops_set,
                             description="Off: it runs on through this place without stopping")


SCENE_PROPS = {
    "trains": CollectionProperty(type=FRTrain),
    "trains_index": IntProperty(name="Selected train", description="Choose the train to edit or send along the track"),
    "train_kind": EnumProperty(name="Train", items=[(a, b, c, i) for i, (a, b, c, _d) in enumerate(READY)],
                               description="Which train is put on the track"),
    "train_wagons": IntProperty(name="Wagons", default=6, min=1, max=100, soft_max=40, description="How many wagons the goods train has"),
}


def _step_train(self, _context) -> None:
    """Another train in a step: the step is as long as its ride at once."""
    from . import animation
    scene = self.id_data
    a = animation.anim_of_block(scene, self)
    if a is not None and self.kind == "TRAIN":
        retime(scene, a, self)
        animation.timing_changed(scene, self)


STEP_PROPS = {
    "train": StringProperty(name="Train", description="The train this step drives", update=_step_train),
}


# ------------------------------------------------------------------------------------------------- the list

def items(scene):
    return scene.fresing.trains


def get(scene, name: str):
    i = items(scene).find(name) if name else -1
    return items(scene)[i] if i >= 0 else None


def active(scene):
    s = scene.fresing
    return s.trains[s.trains_index] if 0 <= s.trains_index < len(s.trains) else None


def pick(scene, item, goal: int = -1) -> None:
    scene.fresing.trains_index = items(scene).find(item.name)
    item.goal = goal


def cars(scene, item) -> list:
    """Its vehicles that are there, front to back."""
    out = []
    for c in item.cars:
        try:
            if c.thing is not None and scene.objects.get(c.thing.name) == c.thing:
                out.append(c.thing)
        except ReferenceError:
            pass
    return out


def of_object(scene, ob):
    """The train an object belongs to (a vehicle, one of its parts, or below a model that drives)."""
    if ob is None or not len(items(scene)):
        return None
    mine = {c.thing.name: it for it in items(scene) for c in it.cars if c.thing is not None}
    for up in (lambda o: o.parent, build.logical_parent):
        p, seen = ob, 0
        while p is not None and seen < 400:
            if p.name in mine:
                return mine[p.name]
            p, seen = up(p), seen + 1
    return None


def names(scene) -> set:
    """The names of everything that is a train's: it is no ground (``drive.MOVES``)."""
    out = set()
    if len(items(scene)):
        from . import ground_drag as GD
        obs = [o for it in items(scene) for o in cars(scene, it)]
        out = set(GD.members(scene, obs)) if obs else set()
    return out


def driven() -> set:
    """What a built animation carries along now (``drive.DRIVEN``)."""
    return {c.thing.name for sc in bpy.data.scenes for it in getattr(getattr(sc, "fresing", None), "trains", ()) if it.home
            for c in it.cars if c.thing is not None}


def mark(root) -> tuple:
    """(train, place, turned, set) of a vehicle; ("", 0, False, 0) when it is of none."""
    return vehicle_rail.mark(root) or ("", 0, False, 0)


def is_rail(ob) -> bool:
    """Is it one of the app's rail vehicles?"""
    sp = vehicles.spec(ob) if ob is not None and vehicles.is_vehicle(ob) else None
    return bool(sp) and str(sp.get("kind", "")).startswith("rail_")


# ------------------------------------------------------------------------------------------------- what it is

def train_of(scene, item) -> RP.Train:
    """The train as it runs. ValueError in words."""
    from ..core.vehicles import consist
    obs = cars(scene, item)
    if not obs:
        raise ValueError(f"The vehicles of '{item.name}' are no longer in the scene")
    if item.own:
        text = item.own
    else:
        rows = []
        for o in obs:
            _t, _i, turned, unit = mark(o)
            rows.append(f'{{"v":{o.get(vehicles.TEXT) or "{}"},"turned":{str(turned).lower()},"set":{unit}}}')
        text = f'{{"fmt":{consist.FORMAT},"cars":[{",".join(rows)}]}}'
    if text not in _TRAINS:
        if len(_TRAINS) > 20:
            _TRAINS.clear()
        _TRAINS[text] = R.train_of(text)
    return _TRAINS[text]


def read(item) -> R.Trip:
    got = _TRIPS.get(item.trip)
    if got is None:
        got = R.from_text(item.trip)
        if len(_TRIPS) > 60:
            _TRIPS.clear()
        _TRIPS[item.trip] = got
    return got


def worked(scene):
    w = rails.worked(scene)
    if w is None:
        raise ValueError("There are no tracks: draw some in Fresing > Surroundings maker… (Outdoor, step 10 Railway tracks)")
    return w


def make_ride(scene, item, trip: R.Trip | None = None) -> R.Ride:
    """Its ride worked out: ``trip``, else what it plays. ValueError in words."""
    w, train = worked(scene), train_of(scene, item)
    if trip is None and item.plays == "HAND" and item.hand:
        return H.ride_of(w, item.hand, train)
    return R.drive(w, trip or read(item), train)


def ride_of(scene, item) -> R.Ride:
    """Its ride, kept until something of it changes."""
    key = (rails.text(scene), item.trip, item.hand, item.plays, item.own, tuple((o.name, o.get(vehicles.TEXT, ""), o.get(MARK, "")) for o in cars(scene, item)))
    got = _RIDES.get(item.name)
    if got is None or got[0] != key:
        try:
            ride = make_ride(scene, item)
        except (ValueError, KeyError) as exc:              # (KeyError: a track or turnout that is gone, in words of its own)
            ride = str(exc.args[0]) if exc.args else str(exc)
        if len(_RIDES) > 40:
            _RIDES.clear()
        got = _RIDES[item.name] = (key, ride)
    if isinstance(got[1], str):
        raise ValueError(got[1])
    return got[1]


def problem(scene, item, name: str = "") -> str:
    """Why it cannot drive, or ""."""
    if item is None:
        return f"the train '{name}' is gone" if name else "pick a train"
    try:
        ride_of(scene, item)
    except ValueError as exc:
        return str(exc)
    return ""


def summary(scene, item) -> str:
    """"412 m · 48 s · 2 stops"."""
    ride = ride_of(scene, item)
    way = sum(abs(q.b - q.a) for q in ride.stretches)
    if way < 0.5:
        return "It stands: press Send it and click where it goes"
    n = sum(1 for g in read(item).goals if not g.through) if item.plays == "TRIP" or not item.hand else 0
    from ..core.drive import length_text
    return f"{length_text(way)} · {ride.seconds:.0f} s" + (f" · {plural(n, 'stop')}" if n else "")


# ------------------------------------------------------------------------------------------------- its trip

def with_goal(trip: R.Trip, i: int, **new) -> R.Trip:
    goals = list(trip.goals)
    goals[i] = replace(goals[i], **new)
    return replace(trip, goals=tuple(goals))


def picked_goal(item):
    try:
        goals = read(item).goals
    except ValueError:
        return None
    return goals[item.goal] if 0 <= item.goal < len(goals) else None


def write(scene, item, trip: R.Trip) -> None:
    """The changed trip is the project's now. ValueError in words when it cannot be driven: then nothing changed. (No undo step: the caller's.)"""
    trip = replace(trip, train="")
    ride = make_ride(scene, item, trip)
    text = R.to_text(trip)
    if text == item.trip and item.plays == "TRIP":
        return
    moved = not item.trip or read(item).at != trip.at or item.plays != "TRIP"
    item.trip = text
    if item.plays != "TRIP":
        item["plays"] = 0
    if item.goal >= len(trip.goals):
        item.goal = -1
    changed(scene, item, moved, ride)


def changed(scene, item, stands: bool = False, ride=None) -> None:
    """Its steps get its length, a built animation is out of date, it stands at its start."""
    from . import animation
    for a in scene.fresing.animations:
        for b in a.blocks:
            if b.kind == "TRAIN" and b.train == item.name:
                retime(scene, a, b)
                animation.timing_changed(scene, b)
    if stands and not item.home:
        try:
            stand(scene, item, ride)
        except ValueError:
            pass


def _follow(scene, new: bool) -> None:
    if new and len(getattr(scene.fresing, "trains", ())):
        tracks_changed(scene)


def tracks_changed(scene) -> None:
    """The tracks were changed (``rails.put``, ``rails.remove``): every train stands on them again, its steps are as long as its ride is now and a
    built animation is out of date. One that has no way any more stays where it is, and the panel says why."""
    from . import animation
    for a in scene.fresing.animations:
        for b in a.blocks:
            if b.kind == "RAIL_WORK":
                animation.timing_changed(scene, b)
    for it in items(scene):
        changed(scene, it, stands=True)


def retime(scene, a, b) -> None:
    item = get(scene, b.train)
    if item is None:
        return
    try:
        seconds = ride_of(scene, item).seconds
    except ValueError:
        return
    seconds = max(seconds, 1.0 / 25.0)
    if abs(b.duration - seconds) > 1e-4:
        b.duration = seconds


def add_step(scene, item) -> tuple:
    """A Train step at the end of the animation (a new animation when there is none); the one it has already stays."""
    from . import animation
    a = animation.active(scene)
    if a is None:
        a = scene.fresing.animations.add()
        a.name = animation.unique_name(scene)
        scene.fresing.animations_index = len(scene.fresing.animations) - 1
    for i, b in enumerate(a.blocks):
        if b.kind == "TRAIN" and b.train == item.name:
            retime(scene, a, b)
            return a, b
    others = [b for b in a.blocks if b.kind != "TRAIN"]
    trains = [b for b in a.blocks if b.kind == "TRAIN"]
    start = trains[-1].start if trains else max((animation.block_end(b) for b in others), default=0.0)
    beside = len(a.blocks) and a.blocks[-1].kind == "TRAIN"
    b = a.blocks.add()                                     # (several trains run side by side)
    b.kind, b.train = "TRAIN", item.name
    b.start, b.start_rule = round(start, 2), "WITH" if beside else "AT" if trains else "AFTER"
    a.blocks_index = len(a.blocks) - 1
    retime(scene, a, b)
    animation.resolve_times(a)
    return a, b


# ------------------------------------------------------------------------------------------------- putting it down

def ready_cars(kind: str, wagons: int) -> list:
    """The vehicles of a ready train."""
    from ..core.vehicles import consist
    row = next(r for r in READY if r[0] == kind)[3]
    if kind == "FLAT":
        return consist.new({**consist.vehicle(row[0]), "loads": []})["cars"]
    if kind == "COILS":
        return consist.new({**consist.vehicle(row[0]), "body_hoods": "front", "body_coils": "no"})["cars"]
    if kind in WAGONS:
        row = (row[0], (row[1][0], max(int(wagons), 1)))
    return consist.new(*row)["cars"]


def settled(w, train, place: Place) -> Place:
    """Where its front stands when ``place`` was clicked: there, or as far on as it needs to have track under all of it. ValueError in words."""
    laid = w.tracks[place.track]
    trip = R.Trip(at=place)
    try:
        R.drive(w, trip, train)
        return place
    except ValueError as exc:
        first = exc
    for far in (0.25, 0.5, 1.0):                           # (its rear would stand past the track's end: on, along its way)
        m = place.m + place.way * far * (train.length * 1.03 + 1.0)
        if laid.closed or 0.0 <= m <= laid.length:
            try:
                lo, hi = 0.0, far * (train.length * 1.03 + 1.0)
                R.drive(w, R.Trip(at=Place(place.track, m, place.way)), train)
                for _ in range(12):                        # no further than needed
                    mid = 0.5 * (lo + hi)
                    try:
                        R.drive(w, R.Trip(at=Place(place.track, place.m + place.way * mid, place.way)), train)
                        hi = mid
                    except ValueError:
                        lo = mid
                return Place(place.track, round(place.m + place.way * hi, 3), place.way)
            except ValueError:
                continue
    raise first


def put(scene, cars_: list, place: Place, name: str = ""):
    """A train of these vehicles with its front at ``place`` -> its item. ValueError in words: then nothing was made."""
    from ..core.vehicles import consist
    w = worked(scene)
    train = R.train_of(consist.write({"fmt": consist.FORMAT, "cars": cars_}))
    place = settled(w, train, place)
    f = R.drive(w, R.Trip(at=place), train).on([0.0])
    from . import lamps
    mine, tops = _free_mark(scene), []
    try:
        with vehicles.apart(scene, mine):
            for i, c in enumerate(cars_):
                root = vehicles.add(scene, c["v"], parts=True, lights=False)
                root.matrix_world = _matrix(*f.body(i))
                root[MARK] = json.dumps([mine, i, int(bool(c["turned"])), int(c["set"])])
                tops.append(root)
    except Exception:
        if tops:
            vehicles.remove(scene, *tops)
        raise
    _lit(tops, train)
    lamps.refresh(scene)
    return _new(scene, tops, place, name or _title(cars_))


def _title(cars_: list) -> str:
    kinds = {c["v"]["kind"] for c in cars_}
    return "Goods train" if "rail_wagon" in kinds else "Locomotive" if kinds == {"rail_loco"} else "Tram" if kinds == {"rail_tram"} else "Train"


def _lit(tops: list, train) -> None:
    """White in front, red at the rear, dark between."""
    from . import lamps
    if train.row is None:
        return
    for o, on in zip(tops, train.row.lamps(True)):
        for fn, level in on.items():
            try:
                lamps.set_function(o, fn, level)
            except ValueError:
                pass


def _free_mark(scene) -> str:
    have = {mark(o)[0] for o in scene.objects if MARK in o}
    return next(f"t{i}" for i in range(1, 100000) if f"t{i}" not in have)


def _new(scene, tops: list, place: Place, name: str, own: str = "", fit: str = ""):
    from . import drive
    drive.still(scene)
    have, n, free = {it.name for it in items(scene)}, 2, name
    while free in have:
        free, n = f"{name} {n}", n + 1
    it = items(scene).add()
    it.name, it.own, it.fit = free, own, fit
    for o in tops:
        it.cars.add().thing = o
    try:
        write(scene, it, R.Trip(at=place))
    except ValueError:
        items(scene).remove(len(items(scene)) - 1)
        raise
    it.goal = -1
    scene.fresing.trains_index = len(items(scene)) - 1
    return it


def remove(scene, item, vehicles_too: bool = False) -> None:
    """The train leaves the list; its vehicles stay where they stand, or go too."""
    from . import drive
    if item.home:
        drive.still(scene)
    tops, own = cars(scene, item), bool(item.own)
    _RIDES.pop(item.name, None)
    s = scene.fresing
    s.trains.remove(s.trains.find(item.name))
    s.trains_index = max(0, min(s.trains_index, len(s.trains) - 1))
    if vehicles_too and not own and tops:
        vehicles.remove(scene, *tops)


# ------------------------------------------------------------------------------------------------- taking what stands there

def take(scene, ob, place: Place | None = None):
    """What ``ob`` belongs to, as a train on the tracks: the train it is of already, a rail vehicle of the app (all that are coupled to it), or the
    user's own model. ``place``: where its front stands; None: the track it stands on. ValueError / RuntimeError in words."""
    it = of_object(scene, ob)
    if it is not None:
        if place is not None:
            write(scene, it, replace(read(it), at=settled(worked(scene), train_of(scene, it), place), goals=()))
        return it
    top = ob
    while top is not None and not vehicles.is_vehicle(top) and top.parent is not None and not is_rail(top):
        top = top.parent
    if is_rail(top):
        return _take_vehicles(scene, top, place)
    from . import drive
    top = build.model_root_of(ob) or ob
    if ob.get(build.PROP_KIND) in build.MODEL_KINDS and not ob.get(build.PROP_ROOT):
        from . import place as P                           # an unlocked sub-assembly runs by itself
        top = top if P.locked(ob) else ob
    why = drive.check_thing(scene, top)
    if why:
        raise RuntimeError(why)
    return _take_model(scene, top, place)


def _take_vehicles(scene, top, place):
    from ..core.vehicles import consist
    t = mark(top)[0]
    taken = {o.name for it in items(scene) for o in cars(scene, it)}
    same = [o for o in scene.objects if t and MARK in o and mark(o)[0] == t]
    available = [o for o in same if o.name not in taken and is_rail(o)]
    row = vehicle_rail.those(scene, top, available=available) if t else [top]
    if len(row) < len(same):                               # (a copy, or a part of a train: a mark of its own from now on)
        t_new = _free_mark(scene)
    else:
        t_new = t
    if place is None:
        place = _under(scene, row[0], _long(row[0]), mark(row[0])[2])
    mine, out = t_new or _free_mark(scene), []
    marks = [mark(o) if t else ("", 0, False, 0) for o in row]
    for i, o in enumerate(row):
        if o.type == "MESH":                               # one mesh (task 0905g): in moving parts from now on
            from . import vehicle_combos
            new = vehicles.add(scene, vehicles.spec(o), name=o.name, parts=True, lights=False)
            vehicle_combos._swap(scene, o, new)
            o = new
        _t, _i, turned, unit = marks[i]
        o[MARK] = json.dumps([mine, i, int(turned), unit])
        out.append(o)
    from . import lamps, logic
    logic.drop_tree_cache()
    lamps.refresh(scene)
    cs = [{"v": vehicles.spec(o), "turned": mark(o)[2], "set": mark(o)[3]} for o in out]
    train = R.train_of(consist.write({"fmt": consist.FORMAT, "cars": cs}))
    return _new(scene, out, settled(worked(scene), train, place), _title(cs))


def _long(top) -> float:
    from ..core.vehicles import spec as SP
    sp = vehicles.spec(top)
    return float(SP.design_of(sp).size(sp).length)


def _under(scene, ob, length: float, turned: bool = False, reach: float = 2.0) -> Place:
    """The place of its front on the track it stands on. ValueError when it stands on none."""
    M = np.array(ob.matrix_world, float)
    x = M[:3, 0] / max(np.linalg.norm(M[:3, 0]), 1e-9) * (-1.0 if turned else 1.0)
    p = M[:3, 3] + 0.5 * length * x
    got = hit(scene, M[0, 3], M[1, 3], reach)
    if got is None:
        raise ValueError("It stands on no track: click where its front stands")
    far = hit(scene, p[0], p[1], reach) or got
    laid = worked(scene).tracks[far.track]
    d = laid.line.at(np.array([far.m]))[1][0]
    way = 1 if float(d[0] * x[0] + d[1] * x[1]) >= 0.0 else -1
    return Place(far.track, round(float(far.m), 3), way)


def hit(scene, x: float, y: float, reach: float = 1.5):
    """The track at a place of the ground: (track, metre), or None."""
    from ..core import rail_draw
    w = rails.worked(scene)
    if w is None:
        return None
    got = rail_draw.hit(w, float(x), float(y), reach)
    if got is None or not got.end:
        return got
    laid = w.tracks[got.track]                             # (near a free end ``hit`` means the end itself: here the place counts)
    m = float(laid.line.locate(np.array([float(x)]), np.array([float(y)]))[0][0])
    return rail_draw.Hit(got.track, min(max(m, 0.0), laid.length))


# ------------------------------------------------------------------------------------------------- the user's own model

def wheels_of(scene, top) -> tuple:
    """(its spec with axles, 4 x 4: the spec's frame -> its own coordinates, does it come from its set-up?). Without wheels ``axles`` is empty."""
    from ..core import vehicle_find as F
    from . import vehicle_rig as VR
    rig = VR.of_top(scene, top)
    if rig is not None and VR.spec(rig)["axles"]:
        return VR.spec(rig), np.array(VR.frame(rig), float), True
    parts, trees, T = VR.read(top)
    found = F.look(parts, trees)
    return F.spec_of(found, VR._name(top)), np.linalg.inv(T) @ found.frame, False


def _box(top, frame) -> np.ndarray:
    """(2, 3): the least and most of its parts in ``frame`` (its own coordinates -> there)."""
    from . import vehicle_rig as VR
    inv = np.linalg.inv(np.array(top.matrix_world, float) @ frame)
    lo, hi = np.full(3, np.inf), np.full(3, -np.inf)
    for o in VR.parts_below(top):
        P = np.c_[np.array(o.bound_box, float), np.ones(8)] @ (inv @ np.array(o.matrix_world, float)).T
        lo, hi = np.minimum(lo, P[:, :3].min(0)), np.maximum(hi, P[:, :3].max(0))
    if not np.isfinite(lo).all():
        raise RuntimeError(f"'{top.name}' holds no parts")
    return np.array([lo, hi])


def measure(scene, top, gauge: float = 1.435) -> tuple:
    """(``own`` text, ``fit`` text, words) of the user's model for a track of ``gauge`` metres."""
    spec, frame, _made = wheels_of(scene, top)
    said = ""
    box = _box(top, frame)
    length, middle = float(box[1][0] - box[0][0]), float(0.5 * (box[0][0] + box[1][0]))
    wheels = [q["wheel"] for a in spec["axles"] for q in a.get("sides", {}).values() if q.get("wheel")]
    if wheels:
        left = [q["at"][1] for q in wheels if q["at"][1] > 0.02]
        right = [q["at"][1] for q in wheels if q["at"][1] < -0.02]
        wide = np.mean(left) - np.mean(right) if left and right else gauge
        y = 0.5 * (np.mean(left) + np.mean(right)) if left and right else float(np.mean([q["at"][1] for q in wheels]))
        z = float(np.median([q["at"][2] - q["r"] for q in wheels])) + R.FLANGE
        text = R.own(spec, length, middle, gauge=gauge if abs(wide - gauge) < SNAP else round(float(wide), 3))
    else:                                                  # nothing round under it: it stands on its length
        y, z = float(0.5 * (box[0][1] + box[1][1])), float(box[0][2])
        rows = [[round(middle + s * 0.35 * length, 6), 0.1, ""] for s in (1, -1)]
        text = json.dumps({"axles": rows, "length": length, "middle": middle, "gauge": gauge, "name": vehicles_name(top)}, sort_keys=True,
                          separators=(",", ":"), ensure_ascii=False)
        said = "No wheels were found under it: it stands on the rails with its lowest place, and nothing under it turns"
    F = frame @ np.array(Matrix.Translation((middle, y, z)), float)
    S = np.array(top.matrix_world, float) @ F              # (a model with a size of its own: the frame has to be metres)
    size = np.linalg.norm(S[:3, :3], axis=0)
    F = F @ np.diag([1.0 / size[0], 1.0 / size[1], 1.0 / size[2], 1.0])
    return text, json.dumps([round(float(v), 9) for v in F.ravel()]), said


def vehicles_name(ob) -> str:
    return str(ob.get(build.PROP_NAME) or ob.name)


NOTE = [""]                          # what ``take`` found out about the last own model


def _take_model(scene, top, place):
    from . import drive
    drive.still(scene)
    w = worked(scene)
    if drive.drive_of(scene, top) is not None:
        raise RuntimeError(f"'{vehicles_name(top)}' drives along a path already: remove that drive first")
    if place is None:
        near = hit(scene, *top.matrix_world.translation[:2], 3.0)
        g = w.tracks[near.track].gauge if near is not None else 1.435
    else:
        g = w.tracks[place.track].gauge
    text, fit, NOTE[0] = measure(scene, top, g)
    if place is None:
        N = np.array(json.loads(fit), float).reshape(4, 4)
        at = bpy.data.objects.new("FR rail place", None)   # (only its matrix is asked for; never linked)
        try:
            at.matrix_world = Matrix((np.array(top.matrix_world, float) @ N).tolist())
            place = _under(scene, at, json.loads(text)["length"])
        finally:
            bpy.data.objects.remove(at)
    it = _new(scene, [top], settled(w, R.train_of(text), place), vehicles_name(top), text, fit)
    if not NOTE[0]:
        NOTE[0] = _set_up_wheels(scene, top)
        it = items(scene)[len(items(scene)) - 1]
    return it


def _set_up_wheels(scene, top) -> str:
    """The wheels that were found get their joints (4 Motion > On its wheels), so that they turn. What the user set up stays. The words why not, or ""."""
    from . import vehicle_rig as VR
    rig = VR.of_top(scene, top)
    if rig is not None and VR.is_made(rig):
        return ""
    fresh = rig is None
    try:
        if fresh:
            rig = VR._add(scene, top)
            VR.find(scene, rig)
        VR.set_up(scene, top, rig=rig)
        return ""
    except (RuntimeError, ValueError) as exc:
        if fresh:
            i = next((i for i, r in enumerate(VR.rigs(scene)) if r.top == top), -1)
            if i >= 0:
                VR.rigs(scene).remove(i)
                scene.fresing.vehicle_rigs_index = max(0, len(VR.rigs(scene)) - 1)
        return f"It drives, but its wheels do not turn: {exc}. Set them in 4 Motion > On its wheels"


def turn_round(scene, item) -> None:
    """It looks the other way from now on, on the same place; where it goes stays."""
    trip, w, train = read(item), worked(scene), train_of(scene, item)
    rear = R.drive(w, R.Trip(at=trip.at), train).stretches[0].line.place(-train.length)
    write(scene, item, replace(trip, at=settled(w, train, Place(rear.track, round(rear.m, 3), -rear.way))))


# ------------------------------------------------------------------------------------------------- standing

def _matrix(p, axes, i: int = 0) -> Matrix:
    M = np.eye(4)
    M[:3, :3], M[:3, 3] = axes[i], p[i]
    return Matrix(M.tolist())


def _nodes(scene, tops: list) -> dict:
    """{top's name: {part: object}} in one pass over the scene."""
    out = {o.name: {} for o in tops}
    for o in scene.objects:
        n = o.get(vehicles.PART)
        if n is not None:
            up = o.parent
            while up is not None and up.name not in out:
                up = up.parent
            if up is not None:
                out[up.name][str(n)] = o
    return out


def _carrier(ob) -> np.ndarray:
    """What its own place counts from: the world of what it hangs on."""
    if ob.parent is None and not len(ob.constraints):      # (its ``matrix_world`` may be of an earlier moment: Stop has just put it back)
        return np.eye(4)
    from . import drive
    return drive._parent_world(ob)


def pose(scene, item, frames, i: int = 0, nodes: dict | None = None) -> None:
    """The train where ``frames`` (a ride's ``on``, or a ``rail_pose.Stood``) has it at its ``i``-th moment."""
    tops = cars(scene, item)
    if item.own:
        N = np.linalg.inv(np.array(json.loads(item.fit), float).reshape(4, 4))
        tops[0].matrix_basis = Matrix((np.linalg.inv(_carrier(tops[0])) @ np.array(_matrix(*frames.body(0), i)) @ N).tolist())
        _roll_joints(scene, item, {k: float(v[i]) for k, v in frames.roll(0).items()})
        return
    nodes = nodes if nodes is not None else _nodes(scene, tops)
    for k, ob in enumerate(tops):
        W = _matrix(*frames.body(k), i)
        ob.matrix_basis = Matrix(np.linalg.inv(_carrier(ob)).tolist()) @ W
        back, roll, mine = W.inverted(), frames.roll(k), nodes.get(ob.name, {})
        for n, (p, R_) in frames.under(k).items():
            part = mine.get(n)
            if part is None:
                continue
            L = back @ _matrix(p, R_, i)
            part.location = L.translation
            if n in roll:
                part.rotation_mode = "YXZ"
                part.rotation_euler = K.wheel(np.array(L.to_3x3())[None], roll[n][i:i + 1])[0].tolist()
            else:
                part.rotation_mode = "QUATERNION"
                part.rotation_quaternion = L.to_quaternion()


def _wheel_joints(scene, item) -> dict:
    """{node of the ride: [(joint, its sense)]} of an own model that is set up on its wheels."""
    from ..core import vehicle_rig as V
    from . import vehicle_rig as VR
    rig = VR.of_top(scene, item.cars[0].thing) if item.own and len(item.cars) else None
    if rig is None or not VR.is_made(rig):
        return {}
    js, out = VR.joints_of(scene, rig), {}
    for i, a in enumerate(VR.spec(rig)["axles"]):
        for s in V.sides_of(a):
            j = js.get(V.key(i, s, "roll"))
            if j is not None and not j.follows:
                out.setdefault(f"axle_{i + 1}", []).append((j, VR.roll_sign(j)))
    return out


def _roll_joints(scene, item, roll: dict) -> None:
    from . import joints
    for n, js in _wheel_joints(scene, item).items():
        for j, sign in js:
            if n in roll:
                joints.set_value(j, sign * roll[n])


def stand(scene, item, ride=None) -> None:
    """At the start of its way."""
    ride = ride or ride_of(scene, item)
    pose(scene, item, ride.on([0.0]))


# ------------------------------------------------------------------------------------------------- Build

def step_label(b) -> str:
    return f"Train: {b.train}" if b.train else "Train"


def prepare(scene, anim, b, warnings) -> None:
    from . import animation
    _READY.pop(b.as_pointer(), None)
    item = get(scene, b.train)
    why = problem(scene, item, b.train)
    if why:
        warnings.append(f"'{animation.block_label(b)}': {why}")
        return
    ride = ride_of(scene, item)
    b.duration = max(ride.seconds, 1.0 / animation.fps_of(anim))
    _READY[b.as_pointer()] = (item.name, ride)
    warnings += [f"'{item.name}': {t}" for t in ride.notes]


def bake(k, b, f0: int, _f1: int) -> None:
    """The keys of every vehicle and of what stands under it, from frame ``f0`` on."""
    import time
    from . import animation, vehicle_blur
    got = _READY.pop(b.as_pointer(), None)
    if got is None:
        return
    t0 = time.perf_counter()
    name, ride = got
    item, scene, label = get(k.scene, name), k.scene, animation.block_label(b)
    fps = animation.fps_of(k.anim)
    n = max(int(math.ceil(ride.seconds * fps - 1e-6)), 1) + 1
    at = f0 + np.arange(n)
    f = ride.on(np.arange(n) / fps)
    tops, mine_ = cars(scene, item), set()
    STATS.update(frames=n, core_s=0.0, keys=0)
    rows = k.__dict__.setdefault("rail_keys", {})          # (object, path) -> [(frames, values)] of every step so far
    both, other = [], ""
    for ob in tops:
        mine = k.driven.setdefault(ob.name, [])
        if ob.name in k.okeys and not mine:
            k.warnings.append(f"'{label}': another step moves '{vehicles_name(ob)}' too; the train takes over")
            k.okeys.pop(ob.name)
        if mine and mine[-1][1] > f0 + 1:                  # (a ride ends on the frame after its last moment)
            both, other = [*both, ob], mine[-1][2]
    if both:
        k.warnings.append(f"'{other}' and '{label}' both drive '{item.name if len(both) > 1 else vehicles_name(both[0])}' at the same time; '{label}' takes over")
    _meet(k, item, ride, f0 / fps, label)
    last = f0 + n - 1
    if item.own:
        _bake_own(k, item, tops[0], f, f0, label)
    else:
        nodes = _nodes(scene, tops)
        for v, ob in enumerate(tops):
            p, A = f.body(v)
            mine_.add(ob.name)
            back = np.linalg.inv(_carrier(ob))
            q, Q = _keep(rows, ob, "QUATERNION", at, *_seen(back, p, A), BODY, NODS)
            q, B0 = _seen_back(back, q, Q)                 # (where its keys have it)
            roll, mine = f.roll(v), nodes[ob.name]
            for node, (g, B) in f.under(v).items():
                part = mine.get(node)
                if part is None:
                    continue
                mine_.add(part.name)
                g, B = np.einsum("nji,nj->ni", B0, g - q), np.einsum("nji,njk->nik", B0, B)
                if node in roll:
                    _keep(rows, part, "YXZ", at, g, K.wheel(B, roll[node]))
                else:
                    _keep(rows, part, "QUATERNION", at, g, RP.quats(B))
            k.driven[ob.name].append((f0, last, label, p[-1], A[-1, :2, 0] * ride.train.vehicles[v].way))
    from . import rail_work
    rail_work.light(tops, ride, f0, fps)
    from . import rail_work_parts
    rail_work_parts.pantographs(k, ride, tops, f0, fps)
    item.home = True
    k.last_key = max(k.last_key, last)
    vehicle_blur.note(k, b, f0, last)
    _lay({q: v for q, v in rows.items() if q[0] in mine_})
    STATS["bake_s"] = time.perf_counter() - t0


def _seen(back, p, A) -> tuple:
    """Places and turns (quaternions) seen from a carrier."""
    if np.abs(back - np.eye(4)).max() > 1e-12:
        size = np.linalg.norm(back[:3, :3], axis=0)
        p, A = p @ back[:3, :3].T + back[:3, 3], (back[:3, :3] / size) @ A
    return p, RP.quats(A)


def _seen_back(back, p, q) -> tuple:
    """The other way: places and quaternions of a carrier's child in the world, as Blender has them -> (places, axes)."""
    q = q / np.linalg.norm(q, axis=1)[:, None]
    w, x, y, z = q.T
    A = np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y), 2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x),
                  2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], 1).reshape(-1, 3, 3)
    if np.abs(back - np.eye(4)).max() > 1e-12:
        W = np.linalg.inv(back)
        p, A = p @ W[:3, :3].T + W[:3, 3], (W[:3, :3] / np.linalg.norm(W[:3, :3], axis=0)) @ A
    return p, A


def _keep(rows: dict, ob, mode: str, at, p, turn, tol: float = TOL, nods: float = TURN) -> tuple:
    """One object's places and turns of one step as few keys: ``at`` frames, metres, quaternions or angles -> both as the keys give them back."""
    quat = mode == "QUATERNION"
    path = "rotation_quaternion" if quat else "rotation_euler"
    ob.rotation_mode = mode
    have = [rows.get((ob.name, path, i)) for i in range(4)] if quat else ()
    if quat and have[0] and float(sum(h[1][-1] * turn[0, i] for i, h in enumerate(have))) < 0.0:
        turn = -turn
    out = []
    for what, v, near in (("location", p, (tol,) * 3), (path, turn, (nods,) * 4 if quat else (2.0 * nods, ROLL, 2.0 * nods))):
        got = np.empty_like(v)
        for c in range(v.shape[1]):
            i = K.curve(v[:, c], near[c])
            f, x = at[i], v[i, c]
            got[:, c] = np.interp(at, f, x)
            old = rows.get((ob.name, what, c))
            if old is not None:                            # an earlier step of this film: held until this one begins
                m = old[0] < at[0]
                f0, x0 = old[0][m], old[1][m]
                if len(f0):
                    held, there = at[0] - 1 > f0[-1], np.interp(at[0] - 1, old[0], old[1])      # (where it was then, also when its last key falls away)
                    f, x = np.concatenate([f0, [at[0] - 1] if held else [], f]), np.concatenate([x0, [there] if held else [], x])
            rows[(ob.name, what, c)] = (f, x, ob)
        out.append(got)
    return tuple(out)


def _lay(rows: dict) -> None:
    """The collected keys become curves, whole arrays at a time."""
    from . import animation
    line, auto = animation._INTERP["LINEAR"], animation._AUTO_CLAMPED
    bags: dict = {}
    for (name, path, i), (f, x, ob) in rows.items():
        if name not in bags:
            bags[name] = animation._channelbag(ob, "OBJECT").fcurves
        curves = bags[name]
        n = len(f)
        STATS["keys"] += n
        co = np.empty(2 * n, np.float32)
        co[0::2], co[1::2] = f, x
        old = curves.find(path, index=i)
        if old is not None:
            curves.remove(old)
        pts = curves.new(path, index=i).keyframe_points
        pts.add(n)
        pts.foreach_set("co", co)
        pts.foreach_set("interpolation", np.full(n, line, np.int32))
        handle = np.full(n, auto, np.int32)
        pts.foreach_set("handle_left_type", handle)
        pts.foreach_set("handle_right_type", handle)
        pts.handles_recalc()


def _bake_own(k, item, ob, f, f0: int, label: str) -> None:
    """The user's own model: its place among the parts' keys (Stop puts it back as any part), its wheels through their joints."""
    from . import drive
    p, A = f.body(0)
    G = np.tile(np.eye(4), (len(p), 1, 1))
    G[:, :3, :3], G[:, :3, 3] = A, p
    W = G @ np.linalg.inv(np.array(json.loads(item.fit), float).reshape(4, 4))
    rest = np.array(build.rest_basis(ob), float)
    delta = drive._as_keyed(ob, rest, np.linalg.inv(_carrier(ob) @ rest) @ W)
    q = RP.quats(A)
    few = np.unique(np.concatenate([K.curve(p[:, i], TOL) for i in range(3)] + [K.curve(q[:, i], NODS / 2.0) for i in range(4)]))
    keys = k.okeys.setdefault(ob.name, [])
    late = next((q for q in keys if q[0] >= f0), None)
    keys[:] = [q for q in keys if q[0] < f0]
    if late is not None and keys and keys[-1][0] < f0 - 1:  # its last key falls away: where it was then, held until this step begins
        f1, m1 = keys[-1][:2]
        keys.append((f0 - 1, m1.lerp(late[1], (f0 - 1 - f1) / (late[0] - f1)), "LINEAR", "AUTO"))
    rows = [(f0 + int(i), Matrix(delta[i].tolist()), "LINEAR", "AUTO") for i in few]
    if not keys and f0 > 1:
        keys.append((1, rows[0][1], "CONSTANT", "AUTO"))
    keys += rows
    keys[-1] = (rows[-1][0], rows[-1][1], "CONSTANT", "AUTO")
    k.ostate[ob.name] = rows[-1][1]
    k.driven[ob.name].append((f0, rows[-1][0], label, p[-1], A[-1, :2, 0]))
    roll = f.roll(0)
    for n, js in _wheel_joints(k.scene, item).items():
        for j, sign in js:
            if n in roll:
                drive.joint_keys(k, j, label, f0, sign * roll[n])


WIDE = 2.7                           # m between the middles of two tracks: nearer, and two trains on them touch


def _meet(k, item, ride, t0: float, label: str) -> None:
    """Two trains do not see each other: said when both are in one place at one time, on one track, at a turnout or on a crossing. Those without a
    step stand where they are."""
    if any(b.enabled and b.kind == "RAIL_WORK" for b in k.anim.blocks):
        return  # The yard check includes the times a train splits and comes together.
    seen = k.__dict__.setdefault("rail_rides", {})
    w = worked(k.scene)
    if not seen:
        plays = {x.train for x in k.anim.blocks if x.enabled and x.kind == "TRAIN"}
        for q in items(k.scene):
            if q.name not in plays:
                try:
                    seen[q.name] = _room(w, ride_of(k.scene, q), 0.0, stands=True)
                except ValueError:
                    pass
    mine = _room(w, ride, t0)
    for other, rows in seen.items():
        if other == item.name or not rows:
            continue
        lo, hi = np.array([b[0] for b in rows]), np.array([b[1] for b in rows])
        t = next((max(a[0], b[0], 0.0) for a in mine for b in (rows[i] for i in np.nonzero((lo < a[1]) & (a[0] < hi))[0]) if _near(a[2], b[2])), None)
        if t is not None:
            k.warnings.append(f"'{item.name}' and '{other}' are in each other's way at {t:.0f} s: they do not see each other. Let one wait, or send it another way")
            from . import rail_work
            k.warnings[-1] = rail_work.meeting(w, item.name, other, ride, t0, t)
    seen[item.name] = [*seen.get(item.name, ()), *mine]


def _room(w, ride, t0: float, stands: bool = False, every: float = 1.0) -> list:
    """[(from, to, (n, 3) places along the train's middle, about 4 m apart)] second by second. Before its ride it stands at its start, after it at its end."""
    L, out, lines = ride.train.length, [], {}
    end = min(0.5 * WIDE + 0.1, 0.25 * L)                  # (two that stand buffer to buffer do not touch)
    ts = np.array([0.0]) if stands else np.append(np.arange(0.0, ride.seconds, every), ride.seconds)
    for i, t in enumerate(ts):
        n = next((n for n, q in enumerate(ride.stretches) if q.t0 <= t <= q.t1), len(ride.stretches) - 1)
        q = ride.stretches[n]
        s = float(q.at(np.array([t]))[0][0]) if q.move is None else q.a
        if n not in lines:
            at, S, P = float(q.line.first), [], []
            for tid, a, b, _d in q.line.cut(q.line.first, q.line.last):
                m = np.linspace(a, b, int(abs(b - a) / 4.0) + 2)
                S.append(at + np.abs(m - a))
                P.append(np.asarray(w.tracks[tid].at(m).mid, float))
                at += abs(b - a)
            lines[n] = np.concatenate(S), np.concatenate(P)
        S, P = lines[n]
        g = np.linspace(max(s - L, q.line.first) + end, min(s, q.line.last) - end, max(int(L / 4.0), 2))
        lo, hi = t0 + t - 0.5 * every if i else -math.inf, t0 + t + 0.5 * every if i < len(ts) - 1 else math.inf
        out.append((lo, hi, np.stack([np.interp(g, S, P[:, c]) for c in range(3)], 1)))
    return out


def _near(a, b) -> bool:
    """Do two lines of places come nearer than ``WIDE``?"""
    if (a.min(0) - WIDE > b.max(0)).any() or (b.min(0) - WIDE > a.max(0)).any():
        return False
    for p, q in ((a, b), (b, a)):                          # the places of one against the pieces of the other
        d = q[1:] - q[:-1]
        r = p[:, None] - q[None, :-1]
        u = np.clip((r * d).sum(2) / np.maximum((d * d).sum(1), 1e-12), 0.0, 1.0)
        if float(((r - u[..., None] * d) ** 2).sum(2).min()) < WIDE * WIDE:
            return True
    return False


def _at_start(scene, item) -> bool:
    """Does the user's own model stand where its way begins?"""
    try:
        p, A = ride_of(scene, item).on([0.0]).body(0)
        top = item.cars[0].thing
        N = np.linalg.inv(np.array(json.loads(item.fit), float).reshape(4, 4))
        return float(np.abs(np.linalg.inv(_carrier(top)) @ np.array(_matrix(p, A)) @ N - np.array(top.matrix_basis)).max()) < 1e-3
    except (ValueError, IndexError, AttributeError):
        return True


def cleared(scene) -> None:
    """Stop, or Build's own clear: every train stands at the start of its way."""
    for it in items(scene):
        if not it.home:
            continue
        it.home = False
        if it.own and len(it.cars) and it.cars[0].thing is not None and it.cars[0].thing.parent is not None:
            bpy.context.view_layer.update()                # (what it hangs on was put back a moment ago)
        if it.own and _at_start(scene, it):                # (Build's record put it back; its wheels are joints)
            continue
        try:
            stand(scene, it)
        except (ValueError, IndexError):                   # (its tracks are gone meanwhile: it stays where it is)
            pass


# ------------------------------------------------------------------------------------------------- the example

def set_up_test(scene, wagons: int = 3, away: float = 0.0):
    """For the test tour, the PC check, the guide: a line of 420 m with a yard of three tracks beside it, a goods train that goes into the yard, stands
    there and comes out again. (item, animation, step). ``away``: how far beside the scene's middle the line lies."""
    from ..core import rail_make as M
    from ..core import rail_net as N
    if not rails.text(scene):
        net = N.Net("NL", (N.Track("t1", ((-170.0, away), (250.0, away)), use="side"),))
        net = M.yard(net, "t1", 105.0, 3, 90.0)[0]
        rails.put(scene, net)
    w = worked(scene)
    far = [i for i, t in w.tracks.items() if "/" not in i and i != "t1"][-1]
    it = put(scene, ready_cars("GOODS", wagons), Place("t1", 98.0, 1))
    write(scene, it, R.Trip(at=read(it).at, goals=(R.Goal(far, w.tracks[far].length - 12.0, wait=2.0), R.Goal("t1", 60.0))))
    a, b = add_step(scene, it)
    return it, a, b


def test_check(scene, item, frames: int = 12) -> dict:
    """A built film looked at: the farthest any wheel stands beside its rail and over it (m), how far the rolling is from the way (rad), the wheels
    looked at. Measured on the objects Blender moves, against the net's own rails."""
    from . import animation
    a = animation.active(scene)
    b = next(x for x in a.blocks if x.kind == "TRAIN" and x.train == item.name)
    ride, w, fps = ride_of(scene, item), worked(scene), animation.fps_of(a)
    tracks = {}
    for tid in {g[0] for q in ride.stretches if q.move is None for g in q.line.legs}:
        at = w.tracks[tid].at(np.linspace(0.0, w.tracks[tid].length, int(w.tracks[tid].length / 0.1) + 2))
        tracks[tid] = (at.left_rail, at.right_rail, w.tracks[tid].apart)
    nodes, out = _nodes(scene, cars(scene, item)), {"beside": 0.0, "over": 0.0, "rolled": 0.0, "wheels": 0}
    f0 = animation.frame_of(a, b.start)
    for f in np.unique(np.linspace(f0, f0 + int(ride.seconds * fps), frames).astype(int)):
        scene.frame_set(int(f))
        now = ride.on([(f - f0) / fps])
        for k, ob in enumerate(cars(scene, item)):
            v, roll = ride.train.vehicles[k], now.roll(k)
            radius = {n: r for u in v.unders for n, r in zip(u.sets, u.r)}
            for n, turned in roll.items():
                part = nodes[ob.name].get(n)
                if part is None or n not in radius:
                    continue
                M = np.array(part.matrix_world, float)
                y = M[:3, 1] / np.linalg.norm(M[:3, 1])
                up = np.array([0.0, 0.0, 1.0]) - y * y[2]
                up /= np.linalg.norm(up)
                spin = math.atan2(-float(M[:3, 0] @ up), float(np.cross(y, up) @ M[:3, 0]))
                out["rolled"] = max(out["rolled"], abs((spin - float(turned[0]) + math.pi) % (2.0 * math.pi) - math.pi))
                for side in (1.0, -1.0):
                    best = (9.0, 9.0)
                    for left, right, apart in tracks.values():
                        p = M[:3, 3] - radius[n] * up + side * 0.5 * apart * y
                        for rail in (left, right):
                            best = min(best, _beside(rail, p))
                    out["beside"], out["over"], out["wheels"] = max(out["beside"], best[0]), max(out["over"], best[1]), out["wheels"] + 1
    return out


def _beside(rail, p) -> tuple:
    """(m beside, m over or under) of a place against a line."""
    i = int(((rail[:, :2] - p[:2]) ** 2).sum(1).argmin())
    best = (9.0, 9.0)
    for a, b in ((rail[max(i - 1, 0)], rail[i]), (rail[i], rail[min(i + 1, len(rail) - 1)])):
        e = b - a
        c = p - a - min(max(float((p - a) @ e / max(float(e @ e), 1e-12)), 0.0), 1.0) * e
        best = min(best, (math.hypot(c[0], c[1]), abs(float(c[2]))))
    return best


@bpy.app.handlers.persistent
def _forget(_d=None) -> None:
    _RIDES.clear()


_HOOKS = (("MOVES", names), ("DRIVEN", driven))


def register():
    from . import drive, rails
    if _follow not in rails.FOLLOW:
        rails.FOLLOW.append(_follow)
    for k, fn in _HOOKS:
        if fn not in getattr(drive, k):
            getattr(drive, k).append(fn)
    if _forget not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_forget)


def unregister():
    from . import drive, rails
    if _follow in rails.FOLLOW:
        rails.FOLLOW.remove(_follow)
    for k, fn in _HOOKS:
        if fn in getattr(drive, k):
            getattr(drive, k).remove(fn)
    if _forget in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_forget)
