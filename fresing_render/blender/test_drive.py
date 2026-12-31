"""Test drive (task 0916a): a vehicle on a drive ground with one click – a new project, the ground, the vehicle on its wheels at the start,
and one sits at the wheel (``ops_drive_live``: the keys, the controllers and the view are its own).

* **Which vehicles**: every module of ``blender/`` that has a line ``TEST_VEHICLES = (Vehicle(…), …)`` adds its own to the window, found by
  name like the panels (``registry.declaring``). ``make(scene, at)`` brings it in through its preset and puts it on the ground at
  ``at`` = (x, y, heading); it returns the object that is driven. Its picture: ``data/test_drive/<key>.png``.
* **Which grounds**: ``GROUNDS``; the numbers are ``core/drive_ground.py``'s, the ground itself the terrain maker's (one can go on
  changing it there). The deck is a mesh of its own. Paint and cones are named "FR …": wheels do not climb them.
* ``new(…)`` makes the project (no window needed: tests, tour, PC check); ``now(scene)`` = which vehicle and ground this project has.
"""

from __future__ import annotations

import importlib
import json
import math
import os
import time
from dataclasses import dataclass

import bpy
import numpy as np
from mathutils import Matrix

from ..core import drive_ground as G

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
PICTURES = os.path.join(DATA, "test_drive")
KEY = "fr_test_drive"                    # on the scene: "<vehicle>|<ground>"
THING = "fr_test_drive_thing"               # … the object that is driven
HOME = "fr_test_drive_at"                 # … its place at the start (JSON)
DECK, PAINT, CONES = "Plank deck", "FR drive ground lines", "FR drive ground cones"
STATS: dict = {}


@dataclass(frozen=True)
class Vehicle:
    """One vehicle of the window. ``kind`` and ``preset`` = how it drives, where it does not say so itself."""
    key: str
    title: str
    about: str
    make: object
    kind: str = ""
    preset: str = ""
    order: int = 100


# ------------------------------------------------------------------------------------------------ the vehicles

def vehicles() -> list:
    """Every module's, in their order."""
    from . import registry
    out = {}
    for name in registry.declaring(r"^TEST_VEHICLES\s*[:=]", word="TEST_VEHICLES"):
        for v in importlib.import_module(f"{__package__}.{name}").TEST_VEHICLES:
            if v.key in out:
                raise RuntimeError(f"Two test-drive vehicles are called '{v.key}'")
            out[v.key] = v
    return sorted(out.values(), key=lambda v: (v.order, v.title))


def vehicle(key: str) -> Vehicle:
    got = next((v for v in vehicles() if v.key == key), None)
    if got is None:
        raise RuntimeError(f"There is no test-drive vehicle '{key}'")
    return got


def stand(ob, at) -> None:
    """A thing drawn at 0, 0, 0 with its front along x, put on the flat start."""
    x, y, heading = at
    ob.matrix_basis = Matrix.LocRotScale((x, y, 0.0), None, None) @ Matrix.Rotation(heading, 4, "Z") @ ob.matrix_basis
    bpy.context.view_layer.update()


def bring_in(scene, step: str):
    """One of the app's own test models in the project: its root."""
    from . import build
    had = {r.name for r in build.model_roots(scene)}
    if bpy.ops.fresing.import_step(filepath=os.path.join(DATA, step), quality="draft") != {"FINISHED"}:
        raise RuntimeError(f"{step} could not be imported: {scene.fresing.last_message}")
    return next(r for r in build.model_roots(scene) if r.name not in had)


def by_preset(scene, step: str, preset: str, at):
    """A model put on its wheels by the preset the app brings, as Use a preset does."""
    from . import vehicle_presets as VP
    root = bring_in(scene, step)
    path = next(p for n, p, where in VP.presets() if n == preset and where == "Fresing Render")
    rig, _notes = VP.use(scene, VP.look(root, VP.load(path)))
    rig.name = preset
    top = rig.top
    stand(top, at)
    return top


def _car(scene, at):
    return by_preset(scene, "test_car.step", "Test car", at)


def _truck(scene, at):
    return by_preset(scene, "test_truck.step", "Test truck", at)


def _crane(scene, at):
    from . import lifting, vehicle_presets as VP
    crane = lifting.place(bpy.context, os.path.join(DATA, "lifting", "AT-40"), location=(at[0], at[1], 0.0), heading=at[2])
    return VP.ready(scene, crane).top


def _tracks(scene, at):
    from . import ops_track_ride
    rig = ops_track_ride.example(scene, bring_in(scene, "test_tracksets.step"))
    top = rig.top
    stand(top, at)
    return top


def _trolley(scene, at):
    from . import surroundings
    ob = surroundings.add_prop(scene, "TOOL_TROLLEY")
    ob.location = (0.0, 0.0, ob.location.z)
    stand(ob, at)
    return ob


TEST_VEHICLES = (
    Vehicle("car", "Test car", "A car with sprung wheels: quick, and it leans in a bend", _car, order=10),
    Vehicle("truck", "Test truck", "A truck with two axles: heavy, wide bends", _truck, order=20),
    Vehicle("crane", "AT-40 crane", "A crane on three axles, legs in and boom down, ready for the road", _crane, order=30),
    Vehicle("tracks", "Machine on tracks", "A machine on four sets of tracks: slow, and it turns on the spot", _tracks, kind="tracked",
            preset="Excavator", order=40),
    Vehicle("trolley", "Tool trolley", "A small trolley without a motor of its own: it goes where you steer", _trolley, kind="glide", order=50),
)


# ------------------------------------------------------------------------------------------------- the grounds

def _colour(name: str, rgb, rough: float = 0.8):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1.0)
    b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if m.node_tree is not None else None
    if b is not None:
        b.inputs["Base Color"].default_value = (*rgb, 1.0)
        b.inputs["Roughness"].default_value = rough
    return m


def _mesh(scene, name: str, pts, faces, mats, white: int = 0):
    """An object of its own; the last ``white`` faces take the second material."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, p)) for p in pts], [], faces)
    for m in mats:
        me.materials.append(m)
    if white:
        at = np.zeros(len(faces), np.int32)
        at[-white:] = 1
        me.polygons.foreach_set("material_index", at)
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    return ob


def _paint_and_cones(scene, eight, bay) -> None:
    white = _colour("FR drive ground paint", (0.75, 0.75, 0.72))
    pts, faces = G.lines(eight, bay)
    _mesh(scene, PAINT, np.column_stack([pts, np.full(len(pts), 0.006)]), faces, [white])
    cp, cf, band = G.cone()
    pts, sides, bands = [], [], []
    for x, y in G.cones(bay):
        n = len(pts)
        pts += [(x + a, y + b, c) for a, b, c in cp]
        sides += [tuple(i + n for i in f) for f in cf[:-band]]
        bands += [tuple(i + n for i in f) for f in cf[-band:]]
    _mesh(scene, CONES, pts, sides + bands, [_colour("FR drive ground cone", (0.85, 0.16, 0.02), 0.5), white], len(bands))


def _terrain(scene, size: float, step: float, heights, shares) -> None:
    from . import maker_terrain as MT
    t = MT.T.Terrain.new(size, size, step)
    win = t.whole()
    X, Y = t.grid(win)
    t.base[win] = heights(X, Y)
    t.paint[:, win[0], win[1]] = shares(X, Y)
    t._changed(win)
    MT.make(scene, made=t)
    MT.take_the_floor(scene)


def _drive_ground(scene) -> None:
    _terrain(scene, G.SIZE, 0.5, G.heights, G.shares)
    _paint_and_cones(scene, G.EIGHT, G.BAY)
    _mesh(scene, DECK, *G.deck(), [_colour("Plank deck", (0.42, 0.27, 0.15))])


def _yard(scene) -> None:
    def asphalt(x, _y):
        out = np.zeros((len(G.KINDS), *np.shape(x)))
        out[list(G.KINDS).index("asphalt")] = 1.0
        return out
    _terrain(scene, G.YARD, 2.0, lambda x, _y: np.zeros(np.shape(x)), asphalt)
    _paint_and_cones(scene, G.YARD_EIGHT, G.YARD_BAY)


GROUNDS = {                               # key: (title, what is on it, how it is made)
    "drive": ("Drive ground", "A figure of eight, a parking bay, a hill with a gravel road, a plank deck, a wavy field, a side slope", _drive_ground),
    "yard": ("Flat yard", "Flat asphalt with the eight and the bay: for a slow PC", _yard),
}


# ------------------------------------------------------------------------------------------------- the project

def now(scene) -> tuple:
    """(vehicle, ground) of a test-drive project, ("", "") of any other."""
    v, _bar, g = str(scene.get(KEY, "") if scene is not None else "").partition("|")
    return (v, g) if g in GROUNDS else ("", "")


def driven(scene):
    """The vehicle of this test drive, or None (it was removed)."""
    ob = scene.get(THING) if scene is not None else None
    return ob if isinstance(ob, bpy.types.Object) and scene.objects.get(ob.name) == ob else None


def new(vehicle_key: str, ground_key: str = "drive"):
    """A new, unsaved project with the ground and the vehicle at its start. Returns the scene. RuntimeError in words."""
    from . import tour
    _look_up(vehicle_key, ground_key)
    t0 = time.perf_counter()
    scene = tour._fresh((), "")
    t1 = time.perf_counter()
    furnish(scene, vehicle_key, ground_key)
    STATS.update(project=t1 - t0, all=time.perf_counter() - t0)
    return scene


def _look_up(vehicle_key: str, ground_key: str) -> tuple:
    if ground_key not in GROUNDS:
        raise RuntimeError(f"There is no drive ground '{ground_key}'")
    return vehicle(vehicle_key), GROUNDS[ground_key][2]


def furnish(scene, vehicle_key: str, ground_key: str):
    """The vehicle and the ground in an empty project (``new``, the test tour, the PC check). Returns the vehicle."""
    from . import tour
    v, lay = _look_up(vehicle_key, ground_key)
    t1 = time.perf_counter()
    top = v.make(scene, G.START)
    t2 = time.perf_counter()
    lay(scene)
    tour._look("SUN")
    _far_away(scene)
    for ob in list(bpy.context.view_layer.objects.selected):
        ob.select_set(False)
    top.select_set(True)
    bpy.context.view_layer.objects.active = top
    bpy.context.view_layer.update()
    scene[KEY] = f"{vehicle_key}|{ground_key}"
    scene[THING] = top
    scene[HOME] = json.dumps([list(r) for r in top.matrix_basis])
    STATS.update(vehicle=t2 - t1, ground=time.perf_counter() - t2)
    return top


def _far_away(scene) -> None:
    """The land round the ground is grey in the plain view one drives in: green near by, bluish hills. Renders do not change."""
    for ob in scene.objects:
        colour = {"floor": (0.17, 0.24, 0.20, 1.0), "contents": (0.10, 0.17, 0.08, 1.0)}.get(ob.get("fr_env"))
        if colour and ob.type == "MESH":
            for m in ob.data.materials:
                if m is not None:
                    m.diffuse_color = colour


def to_start(scene) -> bool:
    """The vehicle stands at the start again. True when it was not there."""
    ob = driven(scene)
    if ob is None:
        raise RuntimeError("The vehicle of this test drive is no longer in the project")
    home = Matrix(json.loads(scene[HOME]))
    if max(abs(a - b) for p, q in zip(home, ob.matrix_basis) for a, b in zip(p, q)) < 1e-5:
        return False
    ob.matrix_basis = home
    bpy.context.view_layer.update()
    return True


def test_check(scene, metres: float = 20.0) -> dict:
    """Made keys and a made-up controller drive the vehicle of this project from its start; then it stands there again (the test
    tour, the PC check). The user's own controller stays out of it."""
    from ..core import gamepad
    from . import devices, drive_live as L
    ob = driven(scene)
    v = vehicle(now(scene)[0])
    to_start(scene)
    dev = devices.DD.MadeUp(gamepad.PARTS, {})
    dev.raw = still = {p.name: 0.0 for p in dev.parts}
    live = L.Live(scene, ob, kind=v.kind, preset=v.preset, real=True)
    got = {"title": v.title}
    try:
        live.device = devices.DD.Devices([dev.look])
        z = live.G[2, 3]
        for held, raw, key in ((("UP",), still, "keys"), ((), {**still, "right_trigger": 1.0}, "controller")):
            dev.raw = raw
            t0, m0 = live.seconds, live.metres
            while live.metres - m0 < metres / 2 and live.seconds - t0 < 30.0:
                live.tick(held, (), 1.0 / 60.0)
            got[key] = live.metres - m0
        got.update(high=float(abs(live.G[2, 3] - z)), seconds=live.seconds)
        return got
    finally:
        live.close()


def picture(key: str) -> int:
    """The icon number of a vehicle's or a ground's picture; 0 = there is none."""
    path = os.path.join(PICTURES, key + ".png")
    if bpy.app.background or not os.path.isfile(path):
        return 0
    from bpy.utils import previews
    if _ICONS["c"] is None:
        _ICONS["c"] = previews.new()
    got = _ICONS["c"].get(key) or _ICONS["c"].load(key, path, "IMAGE")
    return got.icon_id


_ICONS: dict = {"c": None}


def unregister() -> None:
    if _ICONS["c"] is not None:
        from bpy.utils import previews
        previews.remove(_ICONS["c"])
        _ICONS["c"] = None
