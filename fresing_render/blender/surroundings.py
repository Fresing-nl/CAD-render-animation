"""Surroundings around the machine and props for scale (task 0016).

Built-in surroundings (sea, vessel deck, quayside, factory halls, warehouse) and the ground of a
360° photo live in the collection "FR Surroundings", under one empty that sits under the model:
the floor is at the model's lowest point (minus the floor gap), centred on it. The model itself is
never moved, so joints, poses, cameras and animations stay exactly as they are.

The layouts come from ``core/surroundings.py``; everything is made in code (no image files).
A surrounding is rebuilt only when its settings change, so a render in the background queue uses
what was saved with the project.

Halls are seen from inside: walls and the roof are see-through from outside (a camera outside the
hall looks in), do not block the light and cast no shadows, so a hall renders about as fast as
the studio. The sea (task 0109, ``core/sea.py``) is a sum of waves from a wind-wave spectrum: geometry near the
machine in "Detailed", the same waves' slopes in the material to the horizon, white caps where the foam field of
``core/sea.py`` is high (as many as Monahan's relation gives for the wind), foam round the hull and a wake, spray
in strong wind.

Props for scale (person, container, pallet, barrier) are ordinary objects in "FR Props": they can
be moved and are hidden or shown in one click.
"""

from __future__ import annotations

import contextlib
import dataclasses
import json
import math
import os
import random

import bpy
import numpy as np

from ..core import sea_order
from ..core import props_detail
from ..core import ral
from ..core import floor_wear
from ..core import sea as sea_core
from ..core import surroundings as S
from ..core import weather as weather_core
from . import floor_looks
from . import ocean_floor
from . import outdoor_looks
from . import sea_view_cut as view_cut
from . import ship_flood, underwater, wading, wading_look
from . import showroom_looks
from . import bg_workshop_looks

COLLECTION = "FR Surroundings"
ROOT = "FR Surroundings"
PROPS_COLLECTION = "FR Props"
MAT_PREFIX = "FR_env "
TAG = "fr_env"                     # on every object made here (value: its role)
PROP_TAG = "fr_prop"               # on props (value: prop kind)
HULL_FOAM_V = 4                    # of the hull foam's nodes; 2: ragged and narrow (task 0838c, the owner's pick)
HULL_FOAM = {"narrow": 1.7,        # x: the strip's own reach, so a belt this much narrower than the strip
             "lace": (0.55, 0.66), # noise scale 1/m, roughness: the holes in it
             "full": 0.9,          # the foam is this dense where the holes are fewest …
             "holes": (0.72, 0.30), "edge": (0.05, 0.07)}     # … the lace shows above a level from … to; how sharp
MAT_VERSION = 5                    # 4: the new sea (task 0109); 5: vessel at work (task 0154)
TRANSPARENT_STEPS = 128
# tests (task 0554): how many times the model was read for the waterline; seas set in place / made
STATS = {"waterline reads": 0, "in place": 0, "rebuilt": 0}
CUT_ROLES = ("structure", "high", "lights", "contents")   # halls: what may stand in the camera's way
# task 0362: the roles whose code shapes a pack environment's keyed materials may dress – never the walls and roof
# (one-sided: a hall is seen into from outside) nor what is cut away (the app's own nodes do both)
PACK_ROLES = ("floor",)
ONE_SIDED = ("wall_panel", "wall_dado", "roof", "door", "window", "skylight")
# materials of floors and walls: never between the camera and the machine (both are inside the hall,
# or the near wall is see-through from outside), so they get no cut-away nodes (they cost render time)
NEVER_IN_THE_WAY = ("floor_epoxy", "floor_epoxy_green", "floor_concrete", "concrete", "deck", "line_yellow",
                    "line_white", "rail_steel", "water", "wall_panel", "wall_panel_out", "wall_dado", "roof",
                    "door", "window", "skylight", "asphalt") + floor_looks.KEYS + outdoor_looks.KEYS + showroom_looks.KEYS
LOOK_VERSION = 2                   # task 0638: the REAL outdoor backgrounds' shapes; 2: task 0815
WAVES_GROUP = "FR_env waves"
PHOTO_DEFAULT_HEIGHT = 1.7

# ray visibility per role: camera, diffuse, glossy, transmission, shadow
_VISIBILITY = {
    "shell": (True, False, True, True, False),
    "lights": (True, False, True, True, False),
    "high": (True, True, True, True, False),
    "photo_dome": (True, False, True, True, False),
    "photo_ground": (True, True, True, True, False),
    "sea": (True, True, True, True, False),
}


# =============================================================================
# what is wanted now
# =============================================================================


def wanted(s) -> str:
    """'' (nothing), a built-in kind, 'PHOTO' (the ground of a 360° photo) or 'GROUND' (task 0638: the open ground under
    the sky, also under a 360° photo while none is picked; not where the place brings a ground of its own)."""
    if s.background in S.BUILT:
        return s.background
    if s.background == "HDRI" and _photo_path(s):
        return "PHOTO" if s.photo_ground else ""
    if s.background in GROUND_BACKGROUNDS and real_look(s) and not _own_ground(s.id_data):
        return "GROUND"
    return ""


GROUND_BACKGROUNDS = ("SKY", "HDRI")
LOOK_KINDS = GROUND_BACKGROUNDS + ("DECK", "QUAY")          # the backgrounds with the row Real / Plain (task 0638)
LOOKED = ("GROUND", "DECK", "QUAY")
SHIP_KINDS = ("DECK", "QUAY")                                # the backgrounds with the app's work vessel (task 0837b)


def real_look(s) -> bool:
    """Task 0638: the outdoor backgrounds as real places. A project saved before has no choice stored and keeps the
    plain shapes until a background is picked in it (``props._background_changed``)."""
    return s.env_look == "REAL"


def _own_ground(scene) -> bool:
    """A place of the user's own is the ground: an environment from the asset picker, a house with its plot."""
    from . import asset_use, house_import, place_far
    if place_far.stands(scene):                     # task 0863d
        return True
    col = bpy.data.collections.get(asset_use.ENV_COLLECTION)
    if col is not None and len(col.all_objects):
        return True
    try:
        return bool(house_import.settings(scene).scene_id)
    except AttributeError:
        return False


def _terrain(scene):
    """The Outdoor tab's terrain, or None."""
    from . import maker_terrain
    return maker_terrain.current(scene) if maker_terrain.collection(scene) is not None else None


def _hole_key(scene) -> list:
    """Where the terrain lies and how high its border is (a hash): the ground is made again when either changes."""
    import hashlib
    t = _terrain(scene)
    if t is None:
        return []
    h = t.h
    rim = np.concatenate([h[0], h[-1], h[:, 0], h[:, -1]]).astype(np.float32)
    return [round(float(v), 3) for v in t.rect] + [hashlib.md5(np.round(rim, 2).tobytes()).hexdigest()[:12],
                                                   _border_look(t)]


def _border_look(t) -> str:
    """The ground look that covers most of the terrain's border."""
    w = t.shares
    most = [float(v[0].sum() + v[-1].sum() + v[:, 0].sum() + v[:, -1].sum()) for v in w]
    return str(t.slots[int(np.argmax(most))].look)


def _border_colour(t) -> tuple | None:
    """Its colour (None: a photo ground, which has none): the open ground takes it on beside the terrain."""
    from ..core import ground_looks
    try:
        # (+ 0.06: the gloss the terrain has at a low angle; the open ground has none – judged on renders of both)
        return tuple(float(v) + 0.06 for v in ground_looks.swatch(_border_look(t)))
    except (KeyError, ValueError):
        return None


def _sinks(scene) -> list:
    """The workshop's box in world metres (its slab lies on the ground)."""
    from . import maker_workshop
    ws = maker_workshop.get(scene) if maker_workshop.has_workshop(scene) else None
    pts = list(ws.nodes.values()) if ws is not None else []
    if not pts:
        return []
    xs, ys = [float(q[0]) for q in pts], [float(q[1]) for q in pts]
    return [[round(min(xs) - 0.6, 2), round(min(ys) - 0.6, 2), round(max(xs) + 0.6, 2), round(max(ys) + 0.6, 2)]]


def refresh_ground(scene, _ids=None) -> bool:
    """Task 0638: the ground made again round a terrain or a workshop that was made, moved or removed
    (``maker_terrain.AFTER_UPDATE``, the workshop's ``AFTER``). Nothing while a brush stroke runs, nothing when its
    border did not change. True when it was made again."""
    root = root_object()
    if root is None or root.get("fr_kind") not in ("GROUND", "QUAY") or not scene.fresing.live_update:
        return False
    from . import maker_water
    if maker_water._stroking():
        return False
    try:
        old = json.loads(root.get("fr_key", "{}"))
    except (TypeError, ValueError):
        return False
    if "look" not in old or old.get("hole", []) == _hole_key(scene) and old.get("sinks", []) == _ground_sinks(scene, old):
        return False
    ensure(scene, scene.fresing)
    return True


def _workshop_after(scene, ws, _names) -> None:
    from . import bg_workshop
    refresh_ground(scene)
    bg_workshop.after(scene, ws)                    # task 0639a: what the crane hall's background adds follows it


def register() -> None:
    """The ground follows the terrain and the workshop (task 0638)."""
    from . import maker_terrain, maker_workshop, ops_maker_terrain
    for hooks, fn in ((maker_terrain.AFTER_UPDATE, refresh_ground), (ops_maker_terrain.STROKE_END, refresh_ground),
                      (maker_workshop.AFTER, _workshop_after)):
        if fn not in hooks:
            hooks.append(fn)
    from . import bg_workshop, maker_looks
    if bg_workshop.dressed not in maker_looks.DRESSED:      # task 0639a
        maker_looks.DRESSED.append(bg_workshop.dressed)


def unregister() -> None:
    from . import maker_terrain, maker_workshop, ops_maker_terrain
    for hooks, fn in ((maker_terrain.AFTER_UPDATE, refresh_ground), (ops_maker_terrain.STROKE_END, refresh_ground),
                      (maker_workshop.AFTER, _workshop_after)):
        while fn in hooks:
            hooks.remove(fn)
    from . import bg_workshop, maker_looks
    while bg_workshop.dressed in maker_looks.DRESSED:
        maker_looks.DRESSED.remove(bg_workshop.dressed)


def _ground_sinks(scene, key: dict) -> list:
    return _sinks(scene) if key.get("kind") == "GROUND" else []


def _layout_args(scene, s, kind: str, root) -> dict:
    """What ``core/surroundings.build`` needs beside the size: the look, and (in the frame of ``root``) what must stay
    free."""
    if kind == "SHOWROOM":                       # task 0643: the stand's style, its things, the logo's shape
        return showroom_looks.prepare(scene, root)
    if kind not in LOOKED or (kind != "GROUND" and not real_look(s)):
        return {}
    out = {"look": "REAL"}
    if kind in SHIP_KINDS:
        out["ship"] = _ship().current(s)          # task 0837b: how the ship is painted and set up
    if kind == "DECK":
        return out
    if kind == "QUAY":
        out["things"] = s.env_things / 100.0
        out["cars"] = bool(s.quay_cars)           # task 0836g: False once they became vehicles of the app
    x, y, z = root.location
    t = _terrain(scene)
    if t is not None:
        x0, y0, x1, y1 = t.rect
        out["hole"] = (x0 - x, y0 - y, x1 - x, y1 - y)
        out["rim"] = lambda X, Y: np.asarray(t.height(X + x, Y + y), float) - z
    if kind == "GROUND":
        out["sinks"] = [(a - x, b - y, c - x, d - y) for a, b, c, d in _sinks(scene)]
    return out


def _photo_path(s) -> str:
    from . import world
    if world.photo_id(s.hdri_path):              # the pack's 360° photo (task 0361): world.pack_photo finds it
        return s.hdri_path
    path = bpy.path.abspath(s.hdri_path) if s.hdri_path else ""
    return path if path and os.path.isfile(path) else ""


def _settings_key(s, kind: str) -> dict:
    key = {"kind": kind, "v": MAT_VERSION}
    if kind in S.BUILT:
        key["detail"] = s.env_detail
    if kind in S.INDOOR_KINDS and kind != "SHOWROOM":
        key["floor"] = s.env_floor               # task 0637: Floor: Used / Clean
    if kind == S.CRANE_HALL:                     # task 0639a: the workshop's floor lies there
        key["gap"] = round(float(s.floor_offset), 4)
        if s.env_workshop_size != "HALL":        # task 0639d (left out for the hall: one of before stands)
            key["size"] = s.env_workshop_size
    if kind == "SHOWROOM":                       # task 0643: the style, the things, the brand kit as it is now
        key["stand"] = showroom_looks.key_of(s.id_data)
    if kind in LOOKED and real_look(s):          # task 0638 (never in a plain one's key: an old project's stands)
        key["look"] = LOOK_VERSION
        key["detail"] = s.env_detail
        if kind == "QUAY":                       # task 0815: how much stands on it
            key["things"] = int(s.env_things)
            if not s.quay_cars:                  # (never in the key of a quay that has them: an older project's stands)
                key["cars"] = 0
        if kind in SHIP_KINDS:                   # task 0837b: her shape; her colours are set in place
            shape = _ship().shape_key(s)
            if shape:
                key["ship"] = shape
        if kind != "DECK":
            hole = _hole_key(s.id_data)
            if hole:
                key["hole"] = hole
                if abs(s.floor_offset) > 1e-6:   # task 0834f: the hole's rim is measured from the floor's height
                    key["gap"] = round(float(s.floor_offset), 4)
        if kind == "GROUND" and _sinks(s.id_data):
            key["sinks"] = _sinks(s.id_data)
    if kind in S.SEA_KINDS:
        key.update(sea=s.sea_state, foam=bool(s.sea_foam), moving=bool(s.sea_moving))
        if sea_spec(s) is not None:              # task 0401: a Spec's sea (only while one is drawn)
            key["spec"] = _spec_hash(sea_spec(s))
            fine = _fine(s)                      # task 0404: the finer sea's bake, while one is made for this sea
            if fine is not None:
                key["fine"] = fine["key"]
            fade = float(getattr(getattr(s, "sea", None), "foam_fade", WAKE_FADE))
            if abs(fade - WAKE_FADE) > 1e-6:     # task 0404: the wake's foam fades with the sea's Foam fade
                key["fade"] = round(fade, 2)
        if s.sea_state == "WIND":                # task 0109: the sea follows the wind of Weather & time
            bft, toward = sea_wind(s)
            key["wind"] = [round(bft, 2), round(toward, 1)]
        if _weather_on(s):                       # the white caps read the weather's foam channel; wake, spray
            key["wx"] = 1
            if getattr(s.weather, "bow", "AUTO") != "AUTO":
                key["bow"] = s.weather.bow           # task 0082: which way the wake and the bow spray go
            sw = _spray_wind(s)
            if sw is not None:
                key["spray"] = [round(sw[0], 2), round(sw[1][0], 3), round(sw[1][1], 3)]
        if _max_speed(s) > 0:                     # task 0154: the hull foam's reach (the speed itself: a channel)
            key["speed"] = round(_max_speed(s), 2)
            key["belt"] = 3                       # task 0804: the hull foam by the hull's size, no fine lines
        work = _work().sea_key(s.id_data)        # task 0154: the vessel sails / its thrusters run somewhere
        cur = {k: work.pop(k) for k in ("cur", "trail") if k in work}     # task 0403: the current turns the wake –
        if work:                                                          # only the water's material (in place)
            key["work"] = work
        if cur:
            key["wcur"] = cur
        if s.sea_foam and (work.get("ahead") or cur.get("trail") or sea_spec(s) is not None):
            key["wk"] = _wake().VERSION          # task 0838b: the water has the wake's group node (a sea of before:
            #                                      only its sea is made again)
        if _edge().wanted(s):
            key["edge"] = _edge().VERSION        # task 0864a (only when on: an older project keeps its sea)
        swell = _vessel().swell_key(s)        # vessel motion (task 0085): its swell; nothing when it is off
        if swell:
            key["swell"] = swell
    if kind != "PHOTO" and s.id_data.get("fr_sea_water"):      # task 1035i (only when picked: a project keeps its key)
        key["look"] = [s.id_data["fr_sea_water"], int(s.id_data.get("fr_sea_water_n", 0))]
    if kind == "SEA":
        key["water"] = round(s.water_level, 3)
        key["depth"] = round(float(s.sea_depth), 2)        # task 0081: the seabed (always on the open sea)
        if s.sea_cutaway:                                  # the cut-away's settings only when it is on
            key["cut"] = _cut_key(s)
        if ocean_floor.wanted(s):                          # task 0805 (only when on: an older project keeps its key)
            key["bed"] = ocean_floor.key_of(s)
    if kind == "PHOTO":
        key.update(photo=_photo_path(s), height=round(s.photo_height, 3))
    return key


def _ship():
    from . import ship
    return ship


def _vessel():
    from . import vessel_motion
    return vessel_motion


def _work():
    from . import vessel_work
    return vessel_work


def _shore():
    from . import shore
    return shore


def _edge():
    from . import water_edge              # the wet band and the foam round what stands in the sea (task 0864a)
    return water_edge


def _wake():
    from . import wake
    return wake


def _models_key(scene) -> list:
    """The project's models – without the workshop's own doors and cranes (task 0639a): a change in the Surroundings
    maker is no new model."""
    from . import build
    return [[r.name, r.get("fr_stats", "")] for r in build.model_roots(scene) if not _of_the_workshop(r)]


def _of_the_workshop(root) -> bool:
    from . import maker_workshop
    return any(t in root for t in maker_workshop.NOT_MACHINE)


def root_object():
    ob = bpy.data.objects.get(ROOT)
    return ob if ob is not None and ob.get(TAG) == "root" else None


def floor_height(scene) -> float:
    """World z of the floor the machine stands on (surroundings, else the model's lowest point)."""
    root = root_object()
    if root is not None and root.get("fr_kind"):
        return float(root.location.z)
    from . import logic
    mn, _mx = logic.cached_bounds(scene)
    return float(mn[2]) - scene.fresing.floor_offset


def far_clip(scene) -> float:
    """Camera clip distance the surroundings need (0 = nothing special)."""
    root = root_object()
    return float(root.get("fr_far", 0.0)) if root is not None and root.get("fr_kind") else 0.0


# =============================================================================
# entry point (called from world.apply)
# =============================================================================


def _far():
    from . import place_far
    return place_far


def ensure(scene, s, replace: bool = False) -> None:
    """Make the surroundings match the settings. Cheap when nothing changed.

    ``replace``: read the model's size and position again (button 'Fit surroundings to the model'). Without it a
    background that stands is made again where it is, wherever the model went since (task 0866b, ``_stands``)."""
    kind = wanted(s)
    root = root_object()
    if not kind:
        if root is not None and root.get("fr_kind"):
            clear(scene)
        _vessel().after_surroundings(scene)          # task 0085: no sea, no vessel motion
        _far().after_surroundings(scene)
        _edge().sync(scene)
        return
    key = json.dumps(_settings_key(s, kind), sort_keys=True)
    models = json.dumps(_models_key(scene))
    stale = (root is None or root.get("fr_key") != key or root.get("fr_models") != models or replace
             or not _objects(scene))
    if stale and _only_added(root, key, models, replace, scene):
        _note_misfit(scene, root, models)        # task 0043: a later import leaves the surroundings where they are
        stale = False
    if stale and not replace and _floor_only(root, key, models, scene):
        _swap_floor(scene, s, root, key)         # task 0702: Floor Used / Clean – the hall's materials swapped
        stale = False
    if stale and not replace and _sea_only(root, key, models, scene):
        if not _sea_values(scene, s, kind, root, key):   # task 0554: Hs, Tp, a type: the sea's numbers in place
            _rebuild_sea(scene, s, kind, root)   # task 0402: a new ocean type builds only the sea again
        stale = False
    if kind in SHIP_KINDS and not stale and _ship().paint_needs_build(scene, s, root):
        stale = True                             # task 0837b: her materials are from before they read a colour
    if stale:
        _build(scene, s, kind, key, models, replace)
        root = root_object()
    _update_live(scene, s, root)
    _vessel().after_surroundings(scene)              # task 0085: the deck (maybe new) moves with the vessel
    from . import marine_looks
    marine_looks.sync(scene)                         # task 0136: marine growth follows the sea (water level, deck)
    from . import shore_maps
    shore_maps.after_surroundings(scene)             # task 0842b: a sea that meets the terrain's ground
    _far().after_surroundings(scene)                 # task 0863d: the far shore stands at the sea's level
    ship_flood.sync(scene)                           # task 0890f: the sea over a big ship's deck, as Build worked it out
    _edge().sync(scene)                              # task 0864a: last, everything stands where it stands


SEA_ONLY_KEYS = ("belt", "sea", "spec", "wind", "foam", "moving", "depth", "cut",      # what the sea's own build reads
                 "fine", "fade", "wcur", "bed", "wk", "edge")
SEA_ROLES = ("sea", "hull_foam", "spray", "seabed", "stones", "soil", "sea_cut", "floor_ways",
             "shore_net")


def _sea_only(root, key: str, models: str, scene) -> bool:
    """Task 0402: the surroundings stand and only what the sea's own build reads changed (its waves, an ocean type,
    the water depth): then only the sea is built again, not the deck, the quay or the hall."""
    if root is None or not root.get("fr_kind") or root.get("fr_models") != models or not root.get("fr_key"):
        return False
    try:
        old, new = json.loads(root["fr_key"]), json.loads(key)
    except (TypeError, ValueError):
        return False
    if old.get("kind") != new.get("kind") or old.get("kind") not in S.SEA_KINDS:
        return False
    rest = lambda d: {k: v for k, v in d.items() if k not in SEA_ONLY_KEYS}
    if rest(old) != rest(new):
        return False
    return any(ob.get(TAG) == "sea" for ob in _objects(scene))


def _floor_only(root, key: str, models: str, scene) -> bool:
    """Task 0702 (review 0666): the hall stands and only its Floor (Used / Clean) changed: its floor and line
    materials are swapped in place – no new objects, no read of the model's box (3.3–3.7 s at 25k parts before).
    Not with the assets pack's hall (its modules may bring their own floor)."""
    if root is None or not root.get("fr_kind") or root.get("fr_env_pack") or root.get("fr_models") != models \
            or not root.get("fr_key"):
        return False
    try:
        old, new = json.loads(root["fr_key"]), json.loads(key)
    except (TypeError, ValueError):
        return False
    if old.get("kind") != new.get("kind") or new.get("kind") not in S.HALL_KINDS or old.get("floor") == new.get("floor"):
        return False
    rest = lambda d: {k: v for k, v in d.items() if k != "floor"}
    return rest(old) == rest(new) and bool(_objects(scene))


def _swap_floor(scene, s, root, key: str) -> None:
    """The used floor's and lines' materials (``floor_wear.USED``) for the clean ones, or back – on the meshes the
    hall's objects use, so the same objects stand (what a new build with that Floor gives, ``tests``)."""
    to = floor_wear.USED if s.env_floor == "USED" else floor_wear.CLEAN
    meshes = {ob.data for ob in _objects(scene) if ob.type == "MESH" and ob.data is not None}
    for me in meshes:
        for i, mat in enumerate(me.materials):
            k = mat.get("fr_env") if mat is not None else None
            if k in to:
                me.materials[i] = material(to[k])
    root["fr_key"] = key


def outline_again(scene) -> bool:
    """Task 0840b: what counts as the hull changed (a part floats by itself now, or no longer): the hull foam, the wake and
    the spray are made for the new waterline. True: the sea was built again."""
    s, root = scene.fresing, root_object()
    if root is None or root.get("fr_kind") != "SEA" or wanted(s) != "SEA" or not _wants_outline(s) or WL not in root:
        return False
    sea_ob = next((ob for ob in _objects(scene) if ob.get(TAG) == "sea"), None)
    if sea_ob is None:
        return False
    was = (np.asarray(root[WL], float), list(root.get(WL_N, [])))
    _waterlines(scene, s, "SEA", root, float(sea_ob.location.z))
    now = (np.asarray(root[WL], float), list(root.get(WL_N, [])))
    if was[1] == now[1] and was[0].shape == now[0].shape and np.allclose(was[0], now[0], atol=1e-4):
        return False
    _rebuild_sea(scene, s, "SEA", root)
    return True


def _rebuild_sea(scene, s, kind: str, root) -> None:
    """The sea's objects (the water, hull foam, spray, seabed, cut-away) made again where they were."""
    objs = [ob for ob in _objects(scene) if ob.get(TAG) in SEA_ROLES]
    sea_ob = next(ob for ob in objs if ob.get(TAG) == "sea")
    level = float(sea_ob.location.z)
    mn, mx = np.array(root["fr_min"], float), np.array(root["fr_max"], float)
    size = np.maximum(mx - mn, 0.05)
    meshes = {ob.data for ob in objs if ob.type == "MESH" and ob.data is not None}
    bpy.data.batch_remove(objs)
    orphans = [m for m in meshes if m.users == 0]
    if orphans:
        bpy.data.batch_remove(orphans)
    outline = _waterline(scene, s, kind, root, level) if _wants_outline(s) else None   # (kept: task 0554)
    _build_sea(s, _collection(scene), root, level, float(max(size[0], size[1])), kind, outline)
    root["fr_key"] = json.dumps(_settings_key(s, kind), sort_keys=True)
    _show_in_view(scene, s)


# task 0554: what the sea's objects keep when only these change – their material, node groups, meshes' points and
# numbers are set in place. A new object, a removed one or another material / node group on an object makes Blender
# rebuild its relations: 1.5–1.9 s at 25k objects, ~5 s at 100k (measured: tasks/0554), every time Hs was typed.
VALUE_KEYS = ("sea", "spec", "wind", "fine", "fade", "moving", "depth", "wcur", "wk")      # (wcur: task 0403's current)
_IN_PLACE: dict = {}                       # while the sea's numbers are set in place: env -> the ID the sea uses now


def _sea_values(scene, s, kind: str, root, key: str) -> bool:
    """Task 0554: only the sea's numbers changed (Hs, Tp, an ocean type, the swell, Moving, the water depth without the
    cut-away): the sea's objects stay and get the new numbers – their water material and node groups replayed in place
    (``_in_place``), the hull foam's points moved. False (nothing done) when another object is needed or one goes
    (foam on / off, spray from / below its wind, the cut-away): then the sea is built again (``_rebuild_sea``)."""
    try:
        old = json.loads(root["fr_key"])
        new = json.loads(key)
    except (KeyError, TypeError, ValueError):
        return False
    if any(old.get(k) != new.get(k) for k in set(old) | set(new) if k not in VALUE_KEYS):
        return False
    if old.get("depth") != new.get("depth") and (s.sea_cutaway or kind != "SEA"):
        return False
    have: dict = {}
    for ob in _objects(scene):
        role = ob.get(TAG)
        if role in SEA_ROLES:
            if role in have:
                return False
            have[role] = ob
    sea_ob = have.get("sea")
    if sea_ob is None or sea_ob.type != "MESH" or sea_ob.data is None or len(sea_ob.data.materials) != 1:
        return False
    outline = _waterline(scene, s, kind, root, float(sea_ob.location.z)) if _wants_outline(s) else None
    want = {"sea"}
    if s.sea_foam and outline is not None:
        want.add("hull_foam")
    if _spray_wind(s) is not None:
        want.add("spray")
    if set(have) - set(UNDER_ROLES) - {"shore_net"} != want:
        return False
    if kind == "SEA" and "seabed" not in have:
        return False
    mn, mx = np.array(root["fr_min"], float), np.array(root["fr_max"], float)
    size = np.maximum(mx - mn, 0.05)
    _build_sea(s, _collection(scene), root, float(sea_ob.location.z), float(max(size[0], size[1])), kind, outline,
               into=have)
    root["fr_key"] = json.dumps(_settings_key(s, kind), sort_keys=True)
    STATS["in place"] += 1
    return True


def _in_place(coll, name: str, env: str):
    """The material / node group of kind ``env`` that the sea uses now (``_IN_PLACE``), renamed to ``name`` – the
    caller replays its nodes with the new numbers – or None (not setting numbers in place). Another, unused one that
    has the name already is renamed aside; one that something uses keeps it (then the sea takes that one)."""
    old = _IN_PLACE.get(env)
    if old is None:
        return None
    try:
        if old.name == name:
            return old
    except ReferenceError:
        return None
    other = coll.get(name)
    if other is not None and other != old:
        if other.users:
            return None
        other.name = name + " (spare)"
    old.name = name
    return old


def _kept(env: str, found) -> bool:
    """A material / group found by its name may be used as it is: no numbers are being set in place, or it is the one
    the sea uses now."""
    return env not in _IN_PLACE or found == _IN_PLACE[env]


def _set(ob, attr: str, v) -> None:
    """``ob.attr = v`` only on a change (an object's visibility set again makes Blender rebuild its relations)."""
    if getattr(ob, attr) != v:
        setattr(ob, attr, v)


def _only_added(root, key: str, models: str, replace: bool, scene) -> bool:
    """True when the only change is that more models came in (every earlier model is as it was)."""
    if replace or root is None or not root.get("fr_kind") or root.get("fr_key") != key or not _objects(scene):
        return False
    try:
        old = json.loads(root.get("fr_models", "[]"))
        new = json.loads(models)
    except ValueError:
        return False
    return bool(old) and len(new) > len(old) and all(o in new for o in old)


def _note_misfit(scene, root, models: str) -> None:
    """Remember the new models and whether they stick out of the area the surroundings were laid for."""
    root["fr_models"] = models
    if _deck_of_cranes(scene, root.get("fr_kind", "")) is not None:       # task 0858b: they stand on the deck as it is
        root["fr_misfit"] = False
        return
    with _vessel().at_rest(scene):
        mn, mx = _model_box(scene)
    p0, p1 = np.array(root.get("fr_min", mn), float), np.array(root.get("fr_max", mx), float)
    pad = 0.1 * np.maximum(p1 - p0, 0.05)
    out = bool(np.any(mn < p0 - pad) or np.any(mx > p1 + pad))
    root["fr_misfit"] = out


def misfit(scene) -> bool:
    """A later import sticks out of the floor area / walls: the panel offers 'Fit surroundings to the model'."""
    root = root_object()
    return bool(root is not None and root.get("fr_kind") and root.get("fr_misfit"))


def clear(scene, kind: str = "") -> None:
    """Remove the surroundings (props stay). ``kind``: the one that comes next (task 0639a: the crane hall stands when
    it is only made again)."""
    if kind != S.CRANE_HALL and (root_object() or {}).get("fr_kind") == S.CRANE_HALL:
        from . import bg_workshop
        bg_workshop.leave(scene)
    objs = [ob for ob in bpy.data.objects if ob.get(TAG) and ob.get(TAG) != "root"]
    meshes = {ob.data for ob in objs if ob.type == "MESH" and ob.data is not None}
    if objs:
        bpy.data.batch_remove(objs)
    orphans = [m for m in meshes if m.users == 0]
    if orphans:
        bpy.data.batch_remove(orphans)
    # the spray (task 0109) is made only with weather: nothing of it stays when the weather goes. While a sea with
    # spray is wanted its group stays for the next build, which only sets its numbers (task 0375)
    keep = scene is not None and scene.fresing.background == "SEA" and _spray_wind(scene.fresing) is not None
    if not keep:
        groups = [g for g in bpy.data.node_groups if g.name.startswith(f"{WAVES_GROUP} spray") and g.users == 0]
        if groups:
            bpy.data.batch_remove(groups)
        spray = [m for m in bpy.data.materials if m.get("fr_env") == "spray" and m.users == 0]
        if spray:
            bpy.data.batch_remove(spray)
    root = root_object()
    if root is not None and root.get("fr_kind") == "SHOWROOM":
        showroom_looks.drop()
    if root is not None:
        for k in ("fr_kind", "fr_key", "fr_models", "fr_far", "fr_misfit", BOW_KEY, "fr_env_pack", "fr_ship_words",
                  "fr_ship_long"):
            if k in root:
                del root[k]


def _objects(scene) -> list:
    col = bpy.data.collections.get(COLLECTION)
    return [ob for ob in col.objects if ob.get(TAG) and ob.get(TAG) != "root"] if col is not None else []


def _collection(scene, name: str = COLLECTION) -> bpy.types.Collection:
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
    if col.name not in scene.collection.children:
        scene.collection.children.link(col)
    return col


def _root(scene) -> bpy.types.Object:
    root = root_object()
    if root is None:
        root = bpy.data.objects.new(ROOT, None)
        root[TAG] = "root"
        root.empty_display_size = 0.3
        root.hide_select = True
    col = _collection(scene)
    if root.name not in col.objects:
        col.objects.link(root)
    return root



def _reads_hidden(fn):
    """Task 0381a: hidden parts count for the model box: read their places awake (logic.awake)."""
    import functools

    @functools.wraps(fn)
    def run(scene, *a, **kw):
        from . import logic
        with logic.awake(scene):
            return fn(scene, *a, **kw)
    return run


@_reads_hidden
def _model_box(scene) -> tuple[np.ndarray, np.ndarray]:
    """Size and place of the whole machine: every part except those removed in clean-up.

    Parts that are only hidden for now (Show only, a saved scene's visibility set) count too, so the
    floor stays where it is when a scene hides the machine's base or covers."""
    from . import build, logic
    try:
        bpy.context.view_layer.update()
    except Exception:
        pass
    parts = [ob for ob in build.iter_parts(scene) if not ob.get(build.PROP_EXCLUDED)]
    # task 0216 (bug hunt 7 row 10): a crane of a lifting plan (its model root has ``fr_lifting``) is not the machine
    # the sea and the deck are made round: one with its hook lowered beside the hull put the waterline 6.5 m lower and
    # the vessel's beam for the motion at 39 m instead of 27 m. (Load boxes are no parts.) Only cranes: they count.
    memo: dict = {}
    own = [ob for ob in parts if not _is_crane(build.model_root_of(ob, memo))]
    parts = own or parts
    from . import maker_far
    far = maker_far.door_box(scene)                       # task 0820c: the doors of buildings that are one object count
    if not parts:
        scene.fresing.bounds_valid = False
        return logic.cached_bounds(scene) if far is None else far
    mn, mx = _box_on_lowest(parts)
    return (mn, mx) if far is None else (np.minimum(mn, far[0]), np.maximum(mx, far[1]))


LOW_TOL = 1e-5             # m: a box this close to its part's lowest point is taken for it


def _box_on_lowest(parts) -> tuple[np.ndarray, np.ndarray]:
    """Task 0866b: ``build.world_bounds(parts)`` whose lowest z is that of the parts' own points. The box of a turned part
    reaches below the part (a rolled wheel's by up to 0.41 x its radius: a driven car stood 8 – 22 cm above the ground),
    so the points of a turned part are read – only where its box reaches below the lowest point found so far. (One pass
    for both: each part read twice cost 0.1 s more at 11,000 parts.)"""
    from . import build
    boxes: dict = {}
    points: dict = {}
    obs, boxed, mats = [], [], []
    for ob in build.without_scenery(parts):
        me = ob.data
        if ob.type != "MESH" or me is None:
            continue
        cad = bool(ob.get(build.BOUNDS_CAD)) and len(me.vertices) > 0
        key = (me.as_pointer(), cad) if cad or not ob.modifiers else None
        box = boxes.get(key) if key is not None else None
        if box is None:
            co = _mesh_points(me) if cad else np.array(ob.bound_box, dtype=np.float64).reshape(-1, 3)
            box = (co.min(axis=0), co.max(axis=0))
            if key is not None:
                boxes[key] = box
        obs.append((ob, key))
        boxed.append(box)
        mats.append(ob.matrix_world)
    if not obs:
        return np.zeros(3), np.ones(3)
    m = np.array(mats, dtype=np.float64).reshape(-1, 4, 4)
    b = np.array(boxed)
    centre = np.einsum("nij,nj->ni", m[:, :3, :3], b.sum(axis=1) / 2) + m[:, :3, 3]
    reach = np.abs(m[:, :3, :3]) * ((b[:, 1] - b[:, 0]) / 2)[:, None, :]
    half = reach.sum(axis=2)
    mn, mx = (centre - half).min(axis=0), (centre + half).max(axis=0)
    if not (np.isfinite(mn).all() and np.isfinite(mx).all()):
        return np.zeros(3), np.ones(3)
    low = centre[:, 2] - half[:, 2]
    # the face of the box that points down most holds a point of the part: it lies at most this much above the corner
    loose = 2.0 * (half[:, 2] - reach[:, 2].max(axis=1))
    found = float((low + loose).min())
    for i in np.argsort(low):
        if low[i] >= found - LOW_TOL:
            break
        z = float(low[i])
        if loose[i] > LOW_TOL:
            ob, key = obs[i]
            co = points.get(key) if key is not None else None
            if co is None:
                co = _drawn_points(ob) if key is None else _mesh_points(ob.data)
                if key is not None:
                    points[key] = co
            if co is not None and len(co):
                z = float((co @ m[i, 2, :3]).min() + m[i, 2, 3])
        found = min(found, z)
    mn[2] = max(float(mn[2]), found)
    return mn, mx


def _mesh_points(me) -> np.ndarray:
    co = np.empty(len(me.vertices) * 3, dtype=np.float32)
    me.vertices.foreach_get("co", co)
    return co.reshape(-1, 3).astype(np.float64)


def _drawn_points(ob) -> np.ndarray | None:
    """The points of an object with modifiers as it is drawn; None when they are not all of it (copies made by nodes)."""
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    try:
        co = _mesh_points(me) if me is not None and len(me.vertices) else None
    finally:
        ev.to_mesh_clear()
    if co is None:
        return None
    box = np.array(ob.bound_box, dtype=np.float64).reshape(-1, 3)
    same = np.allclose(co.min(axis=0), box.min(axis=0), atol=1e-4) and np.allclose(co.max(axis=0), box.max(axis=0), atol=1e-4)
    return co if same else None


def _stands(root, kind: str, models: str) -> tuple | None:
    """Task 0866b: the model's box the standing background of this kind was laid for. A change of a setting makes it
    again at that place, also when the model drove away since; it is worked out anew when a background is picked, when a
    model was changed or removed, and by 'Fit surroundings to the model'. None: work it out."""
    if root is None or root.get("fr_kind") != kind or root.get("fr_min") is None or root.get("fr_max") is None:
        return None
    try:
        old, new = json.loads(root.get("fr_models", "[]")), json.loads(models)
    except (TypeError, ValueError):
        return None
    if not old or any(o not in new for o in old):
        return None
    return np.array(root["fr_min"], float), np.array(root["fr_max"], float)


_CRANE_COMES = [False]


@contextlib.contextmanager
def a_crane_comes():
    """While a crane of the lifting plan is imported (its root is not marked as one yet): the vessel deck stays as it is."""
    was, _CRANE_COMES[0] = _CRANE_COMES[0], True
    try:
        yield
    finally:
        _CRANE_COMES[0] = was


def _deck_of_cranes(scene, kind: str):
    """Task 0858b: the box the vessel deck there was made round, when nothing but cranes of the lifting plan stands in the
    project – a crane put down on her stern does not make a new deck round itself. None in every other case."""
    from . import build
    root = root_object()
    if kind != "DECK" or root is None or root.get("fr_kind") != "DECK" or "fr_min" not in root:
        return None
    models = build.model_roots(scene)
    if not _CRANE_COMES[0] and not (any(r.get("fr_lifting") for r in models) and all(_is_crane(r) for r in models)):
        return None
    return np.array(root["fr_min"], float), np.array(root["fr_max"], float)


def _is_crane(root) -> bool:
    """A lifting plan's crane – or (task 0639a) the workshop's own crane or doors: none is the machine."""
    return root is not None and (bool(root.get("fr_lifting")) or _of_the_workshop(root))


def _build(scene, s, kind: str, key: str, models: str, replace: bool = False) -> None:
    root = root_object()
    stood = None if replace else _stands(root, kind, models)
    stays = _deck_of_cranes(scene, kind)            # task 0858b
    came = stood is not None and root.get("fr_models") != models          # (a model came in with this change)
    misfit_was = bool(stood is not None and root.get("fr_misfit"))
    clear(scene, kind)
    outline = None
    with _vessel().at_rest(scene):                  # task 0085: measured where it stands on a still sea
        mn, mx = stays or stood or _model_box(scene)
        size = np.maximum(mx - mn, 0.05)
        root = _root(scene)
        root["fr_min"] = [float(v) for v in mn]
        root["fr_max"] = [float(v) for v in mx]
        root.location = (float(mn[0] + mx[0]) / 2, float(mn[1] + mx[1]) / 2, float(mn[2]) - s.floor_offset)
        if kind not in ("PHOTO", S.CRANE_HALL):
            lay = S.build(kind, tuple(float(v) for v in size), s.env_detail, s.water_level, floor=s.env_floor,
                          **_layout_args(scene, s, kind, root))
            if lay.water_level is not None and _wants_outline(s):
                # (task 0202: in the same still moment as the model's box – each such moment updates the scene twice)
                outline = _waterline(scene, s, kind, root, lay.water_level)
    col = _collection(scene)
    if kind == "PHOTO":
        far = _build_photo(scene, s, root, col, size)
    elif kind == S.CRANE_HALL:                      # task 0639a: a workshop of the Surroundings maker, its crane, …
        from . import bg_workshop
        far = bg_workshop.build(scene, s, root, col, mn, mx)
    else:
        centre = (0.0, 0.0, s.floor_offset + float(size[2]) / 2)
        radius = float(np.linalg.norm(size)) / 2
        pack, used, skip = _pack_modules(scene, kind, lay)      # task 0362: the assets pack's modules, if any
        made = []
        for c in lay.copies:                    # task 0637: drawn as copies of their master, not shape by shape
            skip.setdefault(c.role, set()).update(range(c.first, c.first + c.count))
        for role, shapes in lay.parts.items():
            gone = skip.get(role)
            if gone:
                shapes = [sh for i, sh in enumerate(shapes) if i not in gone]
            if shapes:
                made.append(_shapes_object(f"FR {S.label(kind)}: {role}", role, shapes, col, root,
                                           of=pack if role in PACK_ROLES else ""))
        count: dict = {}
        for m, src in used:
            count[m.key] = count.get(m.key, 0) + 1
            made.append(_module_object(f"FR {S.label(kind)}: {m.key} {count[m.key]}", m, src, col, root))
        copies = _copy_objects(f"FR {S.label(kind)}", lay, col, root)
        hall = floor_wear.hall_of(lay)
        for ob in made + copies:
            role = ob[TAG]
            if hall is not None and role == "floor":        # task 0637: a used floor wears where this hall is used
                floor_looks.set_hall(ob, hall, floor_looks.HALL_SEEDS.get(kind, 0.0))
            if lay.hall is not None and role in CUT_ROLES:
                # (the cut-away works in the object's own coordinates: a copy stands moved, never turned)
                ob["fr_cut_c"] = tuple(c - v for c, v in zip(centre, ob.location))
                ob["fr_cut_r"] = radius
                if role in ("high", "lights") and lay.roof_z:
                    ob["fr_roof"] = lay.roof_z
            hull = lay.ship or lay.moored
            if hull is not None and role in ("structure", "contents"):      # task 0815: where its paint rusts
                ob[outdoor_looks.SHIP] = (float(hull.z), float(hull.world(hull.fore_s, 0.0, 0.0)[0]), float(hull.bow))
            if lay.quay is not None and role == "floor":
                q = lay.quay
                ob[outdoor_looks.QUAY] = (float(q.qx), float(q.edge), float(q.land))
                ob[outdoor_looks.QUAY + "_b"] = (float(q.road_x), float(q.ditch_y), float(q.drain_y))
                root["fr_quay_cars"] = json.dumps([[round(float(v), 3) for v in r[:3]] + [r[3]] for r in lay.cars])      # task 0836g
            if lay.pad is not None and role == "floor":     # task 0638: where the ground is gravel
                ob[outdoor_looks.PAD] = (float(lay.pad[2]), float(lay.pad[3]), 0.0)
                ob[outdoor_looks.PAD + "_at"] = (float(lay.pad[0]), float(lay.pad[1]), 0.0)
                ter = _terrain(scene)
                tint = _border_colour(ter) if ter is not None else None
                if tint is not None:                        # beside the terrain the ground has its colour
                    x0, y0, x1, y1 = (float(v) for v in ter.rect)
                    ob[outdoor_looks.HOLE] = ((x1 - x0) / 2, (y1 - y0) / 2, 0.0)
                    ob[outdoor_looks.HOLE + "_at"] = ((x0 + x1) / 2 - root.location.x, (y0 + y1) / 2 - root.location.y, 0.0)
                    ob[outdoor_looks.HOLE + "_tint"] = tint
        if lay.ship is not None or lay.moored is not None:       # task 0837b
            _ship().built(scene, s, lay, col, root)
        if lay.stand is not None:                # task 0643: the brand, its people and plants, each side's rule
            showroom_looks.finish(scene, lay, made, col, root)
        if pack:
            root["fr_env_pack"] = pack
        if lay.water_level is not None:
            _build_sea(s, col, root, lay.water_level, float(max(size[0], size[1])), kind, outline)
        far = lay.extent * 1.3
    root["fr_kind"] = kind
    # task 0125: the sea's build may have read the bow from the hull (the wind and the swell turn with it): the key of
    # what was built, so the next check does not build it again
    root["fr_key"] = json.dumps(_settings_key(s, kind), sort_keys=True) if root.get(BOW_KEY) is not None else key
    root["fr_models"] = models
    root["fr_far"] = far
    if came:
        _note_misfit(scene, root, models)
    elif misfit_was:
        root["fr_misfit"] = True
    _show_in_view(scene, s)


def _update_live(scene, s, root) -> None:
    """Settings that need no rebuild: floor gap, photo turn and strength, cameras' clip distance."""
    if root is None:
        return
    mn = root.get("fr_min")
    if mn is not None:
        z = float(mn[2]) - s.floor_offset
        if abs(root.location.z - z) > 1e-6:
            root.location.z = z
    if root.get("fr_kind") == "PHOTO":
        _photo_update(s)
    if root.get("fr_kind") in S.INDOOR_KINDS:
        # a view ray may pass many cut-away beams and see-through walls: each is a step through
        # something transparent, and Cycles shows black when it runs out of them (default 8)
        c = getattr(scene, "cycles", None)
        if c is not None and getattr(c, "transparent_max_bounces", 999) < TRANSPARENT_STEPS:
            from . import render
            render._set(c, "transparent_max_bounces", TRANSPARENT_STEPS)
    if root.get("fr_kind") == "SHOWROOM":
        showroom_looks.update(scene, s, root)      # task 0643: the walls' planes, the exposure, the light
    far = float(root.get("fr_far", 0.0))
    if far > 0:
        fix_clip(scene, far)
    if root.get("fr_kind") in SHIP_KINDS and real_look(s):
        _ship().paint(scene, s)                    # task 0837b: her colours, in place
    _update_under_water(scene, s, root)            # task 0081: the seabed's motion, the water's light
    if root.get("fr_kind") in S.SEA_KINDS:
        _work().sync(scene)                        # task 0154: the vessel's channels follow the panel
    _show_in_view(scene, s)


def scene_reach(scene) -> float:
    """How far what is drawn reaches from the origin (m): the surroundings' ``fr_far`` and the farthest object (the
    wind park too; task 0193). Not the cameras' clip ends (task 0216, bug hunt 7 row 31): the demo's cameras see 52 km
    while the farthest thing drawn is at 28 km, and the views' near clip came out 0.29 m – a close look was cut."""
    from . import place_far
    return max(far_clip(scene), _objects_reach(scene), place_far.reach(scene) / 2.0)      # task 0863d: to the far hills


def _objects_reach(scene) -> float:
    """The farthest shown object from the origin (m), kept per file state (``panel_cache``: the object count and the
    part tree's generation – task 0554: a pass over every object, 0.13 s at 100k, at every change of the sea)."""
    from . import panel_cache

    def walk():
        far = 0.0
        for ob in scene.objects:
            if ob.type in ("MESH", "EMPTY", "CURVE") and not ob.hide_viewport:
                p = ob.matrix_world.translation
                far = max(far, (float(p.x) ** 2 + float(p.y) ** 2 + float(p.z) ** 2) ** 0.5)
        return far
    return float(panel_cache._kept("fr_reach", scene, walk))


def view_clip_start(far: float) -> float:
    """The view's near clip for a scene of this reach: Blender's 0.01 m for ordinary scenes, 0.05 m
    from 10 km (end / start stays <= 200,000, no flicker between faces); never cuts a close look."""
    return 0.01 if far < 5000.0 else min(0.05 * far / 10000.0, 0.5)


def _app_start(sp) -> bool:
    """The view's near clip is one this app set for its far clip (``view_clip_start``), not the user's own."""
    want = view_clip_start(float(sp.clip_end))
    return want > 0.01 and abs(float(sp.clip_start) - want) < 1e-4 * max(1.0, want)


def fix_view_clip(scene=None, far: float | None = None) -> None:
    """Every 3D view (not camera views) sees as far as the scene reaches. Never lowers a larger far clip; a near clip
    is lowered only when the app set it for a farther reach (task 0216: 0.29 m on the demo, from its cameras)."""
    scene = scene or bpy.context.scene
    if scene is None:
        return
    far = scene_reach(scene) if far is None else far
    if far <= 0:
        return
    far = far * 1.1 + 10.0
    start = view_clip_start(far)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type != "VIEW_3D":
                continue
            for sp in area.spaces:
                if sp.type != "VIEW_3D":
                    continue
                lower = sp.clip_start > start and _app_start(sp)
                if sp.clip_end < far or lower:     # (an app-set pair is set again as a pair: no flicker)
                    sp.clip_end = far
                if sp.clip_start < start or lower:
                    sp.clip_start = start


def _terrain_reach(scene) -> float:
    """Twice the corner-to-corner length of the Surroundings maker's terrain (m); 0 without one."""
    from . import maker_terrain, place_far
    t = maker_terrain.current(scene) if maker_terrain.collection(scene) is not None else None
    if t is None:
        return 0.0
    x0, y0, x1, y1 = t.rect
    return place_far.reach(scene) or 2.0 * ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5


def fix_clip(scene, far: float | None = None) -> None:
    """Cameras must see as far as the surroundings reach (the sea goes to the horizon);
    the 3D views too (task 0193). Task 0630b: and across the maker's whole terrain, from anywhere on it."""
    far = max(far_clip(scene) if far is None else far, _terrain_reach(scene))
    if far <= 0:
        fix_view_clip(scene)
        return
    cams = [ob for ob in scene.objects if ob.type == "CAMERA"]
    for ob in cams:
        if ob.data.clip_end < far:
            ob.data.clip_end = far
    fix_view_clip(scene)


def _show_in_view(scene, s) -> None:
    hide = not s.env_show_in_view
    for ob in _objects(scene):
        if ob.hide_viewport != hide:
            ob.hide_viewport = hide
    from . import bg_workshop
    bg_workshop.show(scene, not hide)               # task 0639a: and the hall that goes with it


# =============================================================================
# meshes from shapes
# =============================================================================


def _frame(p0, p1):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    a = p1 - p0
    n = np.linalg.norm(a)
    a = a / n if n > 1e-9 else np.array([0.0, 0.0, 1.0])
    up = np.array([0.0, 0.0, 1.0]) if abs(a[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    side = np.cross(a, up)
    side /= np.linalg.norm(side)
    u = np.cross(a, side)                  # (side, u, a) is right-handed
    return p0, p1, side, u


_BOX_FACES = ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))


class _Mesh:
    def __init__(self):
        self.verts: list = []
        self.faces: list = []
        self.mats: list[int] = []
        self.smooth: list[bool] = []
        self.n = 0

    def _add(self, pts, faces, mat, smooth=False):
        base = self.n
        self.verts.append(np.asarray(pts, float))
        self.n += len(pts)
        if isinstance(faces, np.ndarray) and faces.ndim == 2:      # task 0202: many faces of one size at once
            self.faces.append(faces.astype(np.int64) + base)
            self.mats.extend([mat] * len(faces))
            self.smooth.extend([smooth] * len(faces))
            return
        for f in faces:
            self.faces.append(tuple(base + i for i in f))
            self.mats.append(mat)
            self.smooth.append(smooth)

    def box8(self, corners, mat):
        self._add(corners, _BOX_FACES, mat)

    def shape(self, sh, mat):
        if isinstance(sh, S.Box):
            c, sn = math.cos(sh.rot), math.sin(sh.rot)
            pts = []
            for z in (0.0, sh.sz):
                for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    lx, ly = x * sh.sx / 2, y * sh.sy / 2
                    pts.append((sh.x + lx * c - ly * sn, sh.y + lx * sn + ly * c, sh.z + z))
            self.box8(pts, mat)
        elif isinstance(sh, S.Beam):
            p0, p1, side, u = _frame(sh.p0, sh.p1)
            pts = []
            for p in (p0, p1):
                for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    pts.append(p + side * x * sh.w / 2 + u * y * sh.h / 2)
            self.box8(pts, mat)
        elif isinstance(sh, S.Tube):
            p0, p1, side, u = _frame(sh.p0, sh.p1)
            n = max(3, sh.seg)
            ang = np.linspace(0, 2 * math.pi, n, endpoint=False)
            ring = np.outer(np.cos(ang), side) + np.outer(np.sin(ang), u)
            pts = np.concatenate([p0 + ring * sh.r, p1 + ring * sh.r])
            faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
            self._add(pts, faces, mat, smooth=True)
            base = self.n - 2 * n
            for f in (tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))):     # caps: flat
                self.faces.append(tuple(base + i for i in f))
                self.mats.append(mat)
                self.smooth.append(False)
        elif isinstance(sh, S.Sphere):
            n, m = max(6, sh.seg), max(4, sh.seg // 2)
            c = np.asarray(sh.c, float)
            pts = [c + (0, 0, -sh.r)]
            for j in range(1, m):
                lat = -math.pi / 2 + math.pi * j / m
                for i in range(n):
                    lon = 2 * math.pi * i / n
                    pts.append(c + sh.r * np.array((math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon),
                                                     math.sin(lat))))
            pts.append(c + (0, 0, sh.r))
            top = len(pts) - 1
            faces = [(0, 1 + (i + 1) % n, 1 + i) for i in range(n)]
            for j in range(m - 2):
                a, b = 1 + j * n, 1 + (j + 1) * n
                faces += [(a + i, a + (i + 1) % n, b + (i + 1) % n, b + i) for i in range(n)]
            a = 1 + (m - 2) * n
            faces += [(a + i, a + (i + 1) % n, top) for i in range(n)]
            self._add(pts, faces, mat, smooth=True)
        elif isinstance(sh, S.Quad):
            self._add(sh.pts, [(0, 1, 2, 3)], mat)
        elif isinstance(sh, S.Patch):
            self._add(sh.pts, np.asarray(sh.faces), mat, smooth=sh.smooth)
        elif isinstance(sh, S.Loft):
            self.loft(sh, mat)

    def loft(self, sh, mat):
        """Rings stitched into quads (task 0155); closed rings get fan caps; faces turned to point outwards."""
        rings = np.asarray(sh.rings, float)
        m, n = rings.shape[0], rings.shape[1]
        if m < 2 or n < 2:
            return
        pts = rings.reshape(-1, 3)
        wrap = n if sh.closed else n - 1
        faces = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i)
                 for j in range(m - 1) for i in range(wrap)]
        caps = []
        if sh.closed and sh.caps:
            pts = np.concatenate([pts, rings[0].mean(0)[None], rings[-1].mean(0)[None]])
            c0, c1 = m * n, m * n + 1
            caps = [(c0, (i + 1) % n, i) for i in range(n)] + [(c1, (m - 1) * n + i, (m - 1) * n + (i + 1) % n)
                                                              for i in range(n)]
        if sh.closed:                       # outwards: the sum of (face centre - middle) · normal must be positive
            mid = pts[: m * n].mean(0)
            q = np.asarray(faces)
            a, b, c = pts[q[:, 0]], pts[q[:, 1]], pts[q[:, 2]]
            nrm = np.cross(b - a, c - b)
            if float(np.einsum("ij,ij->", nrm, (a + c) / 2 - mid)) < 0:
                faces = [f[::-1] for f in faces]
                caps = [f[::-1] for f in caps]
        base = self.n
        self.verts.append(pts)
        self.n += len(pts)
        for f in faces:
            self.faces.append(tuple(base + i for i in f))
            self.mats.append(mat)
            self.smooth.append(bool(sh.smooth))
        for f in caps:
            self.faces.append(tuple(base + i for i in f))
            self.mats.append(mat)
            self.smooth.append(bool(sh.smooth))

    def to_mesh(self, name: str, me=None) -> bpy.types.Mesh:
        """A new mesh, or (task 0639a) ``me`` written again in place."""
        if me is None:
            me = bpy.data.meshes.new(name)
        else:
            me.clear_geometry()
        verts = np.concatenate(self.verts) if self.verts else np.zeros((0, 3))
        me.vertices.add(len(verts))
        me.vertices.foreach_set("co", verts.astype(np.float32).ravel())
        sizes, loops, run = [], [], []

        def flush():
            if run:
                sizes.append(np.array([len(f) for f in run], dtype=np.int32))
                loops.append(np.fromiter((i for f in run for i in f), dtype=np.int32, count=int(sizes[-1].sum())))
                run.clear()
        for f in self.faces:
            if isinstance(f, np.ndarray):              # a block of faces of one size (``_add``)
                flush()
                sizes.append(np.full(len(f), f.shape[1], dtype=np.int32))
                loops.append(f.astype(np.int32).ravel())
            else:
                run.append(f)
        flush()
        sizes = np.concatenate(sizes) if sizes else np.zeros(0, np.int32)
        loops = np.concatenate(loops) if loops else np.zeros(0, np.int32)
        me.loops.add(len(loops))
        me.loops.foreach_set("vertex_index", loops)
        me.polygons.add(len(sizes))
        starts = np.concatenate([[0], np.cumsum(sizes)[:-1]]).astype(np.int32)[:len(sizes)]      # (0639a: or empty)
        me.polygons.foreach_set("loop_start", starts)
        me.polygons.foreach_set("material_index", np.array(self.mats, dtype=np.int32))
        me.update(calc_edges=True)
        me.polygons.foreach_set("use_smooth", np.array(self.smooth, dtype=bool))
        me.validate(clean_customdata=False)
        return me


def _new_object(name: str, me, role: str, col, parent) -> bpy.types.Object:
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    ob.parent = parent
    ob[TAG] = role
    ob.hide_select = True
    vis = _VISIBILITY.get(role)
    if vis is not None:
        (ob.visible_camera, ob.visible_diffuse, ob.visible_glossy, ob.visible_transmission,
         ob.visible_shadow) = vis
    if role in ("shell", "photo_dome"):
        ob.display_type = "WIRE"           # the view stays clear when you look from outside
    return ob


def _shapes_object(name, role, shapes, col, parent, of: str = "") -> bpy.types.Object:
    keys = sorted({sh.mat for sh in shapes})
    index = {k: i for i, k in enumerate(keys)}
    m = _Mesh()
    for sh in shapes:
        m.shape(sh, index[sh.mat])
    me = m.to_mesh(name)
    for k in keys:
        me.materials.append(material(k, of=of))
    return _new_object(name, me, role, col, parent)


def _rewrite_shapes(ob, shapes) -> None:
    """Task 0639a: other shapes in the same object and mesh (a new object costs a relations rebuild)."""
    me = ob.data
    index = {m.get("fr_env"): i for i, m in enumerate(me.materials) if m is not None}
    for k in sorted({sh.mat for sh in shapes} - set(index)):
        index[k] = len(me.materials)
        me.materials.append(material(k))
    m = _Mesh()
    for sh in shapes:
        m.shape(sh, index[sh.mat])
    m.to_mesh(me.name, me)


def _copy_objects(prefix: str, lay, col, parent) -> list:
    """Task 0637: the layout's copies (a warehouse's rack bays) – ONE mesh per master, and per copy an object on that
    mesh, moved to its spot and never turned (so the cut-away and the materials' coordinates stay right). Linked mesh
    data rather than Geometry Nodes instances: each copy stays an object with its own cut-away numbers, Cycles keeps
    one mesh per master in memory, and the view draws them as instances."""
    meshes: dict = {}
    out, count = [], {}
    for c in lay.copies:
        me = meshes.get(c.key)
        if me is None:
            shapes = lay.masters[c.key]
            keys = sorted({sh.mat for sh in shapes})
            index = {k: i for i, k in enumerate(keys)}
            m = _Mesh()
            for sh in shapes:
                m.shape(sh, index[sh.mat])
            me = meshes[c.key] = m.to_mesh(f"{prefix}: {c.key}")
            for k in keys:
                me.materials.append(material(k))
        count[c.key] = count.get(c.key, 0) + 1
        ob = _new_object(f"{prefix}: {c.key} · {count[c.key]}", me, c.role, col, parent)
        ob.location = (c.x, c.y, c.z)
        out.append(ob)
    return out


def _pack_modules(scene, kind: str, lay) -> tuple:
    """Task 0362 (0344 2.3): the assets pack's environment ``kind`` replaces the layout's modules under the same key
    (a floor, a bench) and its materials keyed like today's (``fr_env``) dress the code shapes. Returns (the pack
    item's id or "", [(module, pack object)], {role: shape indices left to the pack}). No pack: ("", [], {})."""
    from . import assets_scene
    col = assets_scene.environment(scene, kind)
    if col is None:
        return "", [], {}
    have = assets_scene.modules(col)
    used, skip = [], {}
    for m in lay.modules:
        ob = have.get(m.key)
        if ob is None:
            continue
        used.append((m, ob))
        skip.setdefault(m.role, set()).update(range(m.first, m.first + m.count))
    return assets_scene.item_id(col), used, skip


def _module_object(name: str, m, src, col, parent) -> bpy.types.Object:
    """A pack module where the code module stood: its mesh shared (never copied), turned and moved to the spot; a
    tiled module (a floor) repeated by two Array modifiers over the code module's size, each tile stretched a little
    so they fill it exactly."""
    ob = _new_object(name, src.data, m.role, col, parent)
    co = np.zeros(len(src.data.vertices) * 3, np.float32)
    src.data.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    lo, hi = co.min(axis=0), co.max(axis=0)
    if m.tile:
        tw = np.maximum(hi - lo, 1e-3)
        n = [max(1, int(round(m.size[i] / float(tw[i])))) for i in (0, 1)]
        sx, sy = (m.size[i] / (n[i] * float(tw[i])) for i in (0, 1))
        ob.scale = (sx, sy, 1.0)
        for axis, count in enumerate(n):
            if count > 1:
                mod = ob.modifiers.new(f"FR tile {'xy'[axis]}", "ARRAY")
                mod.count = count
                mod.use_relative_offset = True
                mod.relative_offset_displace = (1.0, 0.0, 0.0) if axis == 0 else (0.0, 1.0, 0.0)
                mod.use_merge_vertices = False
        # the first tile's low corner on the code module's low corner
        ob.location = (m.x - m.size[0] / 2 - float(lo[0]) * sx, m.y - m.size[1] / 2 - float(lo[1]) * sy, m.z)
    else:
        ob.location = (m.x, m.y, m.z)
        ob.rotation_euler = (0.0, 0.0, m.turn)
    return ob


# =============================================================================
# materials (procedural)
# =============================================================================


def _ral(code: str):
    parsed = ral.parse_colour(code)
    srgb = parsed[1] if parsed else (0.7, 0.7, 0.7)
    return tuple(ral.srgb_to_linear(c) for c in srgb)


def _srgb(*rgb):
    return tuple(ral.srgb_to_linear(c) for c in rgb)


class _Mismatch(Exception):
    """A tree built again does not have the nodes / links its last build had: it is made new."""


def _same_value(old, v) -> bool:
    """``v`` is what a socket / setting already holds (numbers compared as the float32 Blender stores)."""
    try:
        if isinstance(v, (int, float, tuple, list)) and not isinstance(v, bool):
            a, b = np.asarray(old, np.float32), np.asarray(v, np.float32)
            return a.shape == b.shape and bool(np.array_equal(a, b))
        return old == v
    except (TypeError, ValueError):
        return False


class _ReplaySocket:
    """An input socket of a node of a tree built again: its value is written only when it differs (each write makes
    Blender look the whole project over: ~0.5 ms in the demo)."""

    __slots__ = ("_n",)

    def __init__(self, sock):
        object.__setattr__(self, "_n", sock)

    def __getattr__(self, k):
        return getattr(self._n, k)

    def __setattr__(self, k, v):
        if not _same_value(getattr(self._n, k), v):
            setattr(self._n, k, v)


class _ReplayInputs:
    __slots__ = ("_c",)

    def __init__(self, coll):
        self._c = coll

    def __getitem__(self, k):
        return _ReplaySocket(self._c[k])

    def __getattr__(self, k):
        return getattr(self._c, k)

    def __iter__(self):
        return (_ReplaySocket(s) for s in self._c)

    def __len__(self):
        return len(self._c)


class _ReplayNode:
    """A node of a tree built again (``_Replay``): reads go to the node; a setting (or an input's value) is written
    only when it differs; its place (``location``) is left where it is."""

    __slots__ = ("_n",)

    def __init__(self, node):
        object.__setattr__(self, "_n", node)

    def __getattr__(self, k):
        if k == "inputs":
            return _ReplayInputs(self._n.inputs)
        return getattr(self._n, k)

    def __setattr__(self, k, v):
        if k == "location":
            return
        if not _same_value(getattr(self._n, k), v):
            setattr(self._n, k, v)


class _Replay:
    """Stands in for a node tree while it is built (task 0202): the build code calls ``nt.nodes.new`` and
    ``nt.links.new`` as on a real tree.

    Record (``order`` None): the nodes are made as always, and the order they were made in is kept (``names``).
    Replay (``order`` = the names of the last build, in that order): no node is made – the n-th ``nodes.new`` hands out
    the n-th node of the last build (of the same kind, else ``_Mismatch``), and only the numbers the build writes
    into it change. The links are compared at the end (``finish``): the same links, no more, no fewer – else
    ``_Mismatch``, and the caller makes the tree new. Making ~700 shader nodes took ~4 s (the sea's water); writing
    their numbers takes a few hundredths of that.

    **Extra nodes** (``extra``, task 0842b): a part of the build that is there or not (the surf in the sea's water). Its
    nodes go in between the others of the last build, or out again, and only the links that differ are written."""

    def __init__(self, nt, order=None, extras=()):
        self.tree = nt
        self.old_extras = set(extras)        # names: the last build's extra nodes
        self.extras = []                     # this build's
        self.at = 0                          # how far ``order`` is used up
        self.unused = []                     # the last build's extra nodes this one has not
        self.changed = False
        self.made = []
        self.wanted = {}                     # input socket (pointer) -> (output socket, input socket): links asked for
        self.order = None
        if order is not None:
            by_name = {n.name: n for n in nt.nodes}
            try:
                self.order = [by_name[name] for name in order]
            except KeyError:
                raise _Mismatch("a node of the last build is gone") from None
            if len(self.order) != len(nt.nodes):
                raise _Mismatch("the tree has other nodes too")
        self.nodes = _ReplayNodes(self)
        self.links = _ReplayLinks(self)

    @property
    def replaying(self) -> bool:
        return self.order is not None

    def __getattr__(self, k):
        return getattr(self.tree, k)

    def linked_from(self, sock):
        """The output linked into ``sock`` as this build has it (in a replay the tree still has the last build's)."""
        if self.order is not None:
            got = self.wanted.get(sock.as_pointer())
            return got[0] if got else None
        return sock.links[0].from_socket if sock.links else None

    def take(self, kind, extra: bool = False):
        """The node for the next ``nodes.new(kind)`` of a replay."""
        if not extra:
            while self.at < len(self.order) and self.order[self.at].name in self.old_extras:
                self.unused.append(self.order[self.at])
                self.at += 1
        n = self.order[self.at] if self.at < len(self.order) else None
        if n is not None and n.bl_idname == kind and (n.name in self.old_extras) == extra:
            self.at += 1
            self.made.append(n)
            return _ReplayNode(n)
        if not extra:
            raise _Mismatch(f"node {len(self.made)} is not a {kind}")
        n = self.tree.nodes.new(kind)
        self.made.append(n)
        self.changed = True
        return n

    def finish(self) -> None:
        if self.order is None:
            return
        rest = self.order[self.at:]
        if any(n.name not in self.old_extras for n in rest):
            raise _Mismatch("fewer nodes than the last build")
        if self.changed or self.unused or rest:
            for n in self.unused + rest:
                self.tree.nodes.remove(n)
            have = {link.to_socket.as_pointer(): link for link in self.tree.links}
            for k in [k for k in have if k not in self.wanted]:
                self.tree.links.remove(have[k])
            have = {link.to_socket.as_pointer(): link.from_socket.as_pointer() for link in self.tree.links}
            for k, (a, b) in self.wanted.items():
                if have.get(k) != a.as_pointer():
                    self.tree.links.new(a, b)
            return
        have = {}
        for link in self.tree.links:
            have[link.to_socket.as_pointer()] = link.from_socket.as_pointer()
        want = {k: a.as_pointer() for k, (a, _b) in self.wanted.items()}
        if have != want:
            raise _Mismatch("other links than the last build")

    @property
    def names(self) -> list:
        return [n.name for n in self.made]


class _ReplayNodes:
    def __init__(self, rp: _Replay):
        self.rp = rp

    def new(self, kind):
        rp = self.rp
        if rp.order is None:
            n = rp.tree.nodes.new(kind)
            rp.made.append(n)
            return n
        return rp.take(kind)

    def clear(self):
        if self.rp.order is None:
            self.rp.tree.nodes.clear()

    def __getattr__(self, k):
        return getattr(self.rp.tree.nodes, k)

    def __iter__(self):
        return iter(self.rp.tree.nodes)


class _ExtraNodes:
    """``nt`` for the nodes of a part that is there or not (``_Replay``)."""

    def __init__(self, rp: _Replay):
        self.rp, self.nodes, self.links = rp, self, rp.links

    def new(self, kind):
        rp = self.rp
        if rp.order is not None:
            n = rp.take(kind, True)
        else:
            n = rp.tree.nodes.new(kind)
            rp.made.append(n)
        rp.extras.append(n.name)
        return n

    def linked_from(self, sock):
        return self.rp.linked_from(sock)


class _ReplayLinks:
    def __init__(self, rp: _Replay):
        self.rp = rp

    def new(self, a, b):
        a, b = getattr(a, "_n", a), getattr(b, "_n", b)
        if self.rp.order is None:
            return self.rp.tree.links.new(a, b)
        self.rp.wanted[b.as_pointer()] = (a, b)          # (a later link into the same input replaces it, as in Blender)
        return None

    def __getattr__(self, k):
        return getattr(self.rp.tree.links, k)


EXTRA_KEY = "fr_extra"              # … and the names of those of a part that is there or not (``_Replay``)
ORDER_KEY = "fr_order"              # on a material / node group: its nodes' names in the order the build made them


def _build_tree(owner, nt, build) -> bool:
    """``build(tree)`` writes the nodes of ``nt`` (``owner``: the material or node group that keeps the order).
    When ``nt`` still has the nodes of its last build, they are kept and only their numbers set (``_Replay``); when
    the build asks for other nodes or links, the tree is made new. True when it was kept."""
    order = owner.get(ORDER_KEY)
    if order is not None and len(nt.nodes):
        try:
            rp = _Replay(nt, list(order), list(owner.get(EXTRA_KEY) or ()))
            build(rp)
            rp.finish()
            if rp.names != list(order):
                owner[ORDER_KEY] = rp.names
                _keep_extras(owner, rp)
            return True
        except _Mismatch:
            pass
    nt.nodes.clear()
    rp = _Replay(nt)
    build(rp)
    owner[ORDER_KEY] = rp.names
    _keep_extras(owner, rp)
    return False


def _keep_extras(owner, rp: _Replay) -> None:
    if rp.extras:
        owner[EXTRA_KEY] = rp.extras
    elif EXTRA_KEY in owner:
        del owner[EXTRA_KEY]


class _NT:
    """Small helper to write node trees."""

    def __init__(self, mat, nt=None):
        self.nt = nt if nt is not None else mat.node_tree
        self.nt.nodes.clear()
        self.x = -1200

    def node(self, kind, **inputs):
        n = self.nt.nodes.new(kind)
        n.location = (self.x, 0)
        self.x += 180
        for k, v in inputs.items():
            if k.startswith("_"):
                setattr(n, k[1:], v)
            else:
                self.set(n, k, v)
        return n

    def set(self, n, name, v):
        if hasattr(v, "bl_idname") or isinstance(v, bpy.types.NodeSocket):
            self.link(v, n.inputs[name])
        else:
            n.inputs[name].default_value = v

    def link(self, a, b):
        self.nt.links.new(a, b)


def _coords(t: _NT, scale=1.0):
    tc = t.node("ShaderNodeTexCoord")
    if scale == 1.0:
        return tc.outputs["Object"]
    vm = t.node("ShaderNodeVectorMath", _operation="SCALE", Vector=tc.outputs["Object"], Scale=scale)
    return vm.outputs["Vector"]


def _noise(t: _NT, scale, detail=4.0, roughness=0.55, vec=None):
    n = t.node("ShaderNodeTexNoise", Scale=scale, Detail=detail, Roughness=roughness)
    if vec is not None:
        t.link(vec, n.inputs["Vector"])
    return n.outputs["Fac"]


def _ramp(t: _NT, fac, a, b, pa=0.3, pb=0.7):
    r = t.node("ShaderNodeMapRange", Value=fac, **{"From Min": pa, "From Max": pb, "To Min": a, "To Max": b})
    return r.outputs["Result"]


def _mix_color(t: _NT, fac, a, b):
    """Colour a where fac = 0, b where fac = 1 (a and b: colours or colour sockets)."""
    m = t.node("ShaderNodeMix", _data_type="RGBA")
    for i, v in ((0, fac), (6, a), (7, b)):            # 0 factor, 6 colour A, 7 colour B
        if isinstance(v, bpy.types.NodeSocket):
            t.link(v, m.inputs[i])
        elif isinstance(v, tuple):
            m.inputs[i].default_value = (*v[:3], 1.0)
        else:
            m.inputs[i].default_value = v
    return m.outputs[2]


def _lines(t: _NT, pitch_x=0.0, pitch_y=0.0, width=0.01, axis_z=0.0):
    """1 on thin lines every ``pitch`` metres (seams, joints) along object x and/or y, else 0."""
    tc = t.node("ShaderNodeTexCoord")
    sep = t.node("ShaderNodeSeparateXYZ", Vector=tc.outputs["Object"])
    result = None
    for comp, pitch in (("X", pitch_x), ("Y", pitch_y), ("Z", axis_z)):
        if pitch <= 0:
            continue
        d = t.node("ShaderNodeMath", _operation="DIVIDE", Value=sep.outputs[comp])
        d.inputs[1].default_value = pitch
        f = t.node("ShaderNodeMath", _operation="FRACT", Value=d.outputs[0])
        c = t.node("ShaderNodeMath", _operation="PINGPONG", Value=f.outputs[0])
        c.inputs[1].default_value = 0.5
        lt = t.node("ShaderNodeMath", _operation="LESS_THAN", Value=c.outputs[0])
        lt.inputs[1].default_value = width / pitch / 2
        if result is None:
            result = lt.outputs[0]
        else:
            mx = t.node("ShaderNodeMath", _operation="MAXIMUM", Value=result)
            t.link(lt.outputs[0], mx.inputs[1])
            result = mx.outputs[0]
    return result


def _bump(t: _NT, height, strength=0.3, distance=0.02):
    b = t.node("ShaderNodeBump", Strength=strength, Distance=distance, Height=height)
    return b.outputs["Normal"]


def _principled(t: _NT, color, rough, metal=0.0, normal=None, **extra):
    p = t.node("ShaderNodeBsdfPrincipled")
    t.set(p, "Base Color", color if not isinstance(color, tuple) else (*color[:3], 1.0))
    t.set(p, "Roughness", rough)
    p.inputs["Metallic"].default_value = metal
    if normal is not None:
        t.link(normal, p.inputs["Normal"])
    for k, v in extra.items():
        t.set(p, k.replace("_", " "), v)
    return p.outputs["BSDF"]


def _emission(t: _NT, color, strength):
    e = t.node("ShaderNodeEmission", Color=(*color, 1.0), Strength=strength)
    return e.outputs["Emission"]


def _cutaway(t: _NT):
    """1 where this surface must not be seen by the camera, else 0 (halls only: see CUT_ROLES).

    The camera always sees the machine: everything inside a cone from the camera around the
    machine, nearer than the machine, is left out of the picture; so is the roof structure when
    the camera is above the roof. Only camera rays: light, shadows and reflections stay as they
    are. Objects without the 'fr_cut_r' property are never cut."""
    def sock(n, i, v):
        if isinstance(v, bpy.types.NodeSocket):
            t.link(v, n.inputs[i])
        else:
            n.inputs[i].default_value = v

    def vec(op, a, b=None):
        n = t.node("ShaderNodeVectorMath", _operation=op)
        sock(n, 0, a)
        if b is not None:
            sock(n, 1, b)
        return n.outputs["Value"] if op in ("DOT_PRODUCT", "LENGTH") else n.outputs["Vector"]

    def scale(a, f):
        n = t.node("ShaderNodeVectorMath", _operation="SCALE")
        sock(n, 0, a)
        sock(n, "Scale", f)
        return n.outputs["Vector"]

    def math(op, a, b=None, c=None):
        n = t.node("ShaderNodeMath", _operation=op)
        for i, v in enumerate((a, b, c)):
            if v is not None:
                sock(n, i, v)
        return n.outputs[0]

    def attr(name, out):
        return t.node("ShaderNodeAttribute", _attribute_type="OBJECT", _attribute_name=name).outputs[out]

    centre = attr("fr_cut_c", "Vector")          # machine centre (object space)
    radius = attr("fr_cut_r", "Fac")             # machine radius; 0 = never cut
    roof = attr("fr_roof", "Fac")                # height of the roof structure; 0 = not roof structure
    p = t.node("ShaderNodeTexCoord").outputs["Object"]
    incoming = t.node("ShaderNodeNewGeometry").outputs["Incoming"]      # from the point to the camera
    dist = t.node("ShaderNodeCameraData").outputs["View Distance"]
    # the camera: back from the point along the view ray (also right after a see-through wall)
    c = vec("ADD", p, scale(incoming, dist))
    to_m = vec("SUBTRACT", centre, c)
    length = vec("LENGTH", to_m)
    # q = cos of the angle between the view ray and the line camera -> machine centre
    k = vec("DOT_PRODUCT", incoming, vec("NORMALIZE", to_m))         # = -q
    q = math("MULTIPLY", k, -1.0)
    sin = math("SQRT", math("MAXIMUM", math("MULTIPLY_ADD", q, k, 1.0), 0.0))
    # in the cone (half angle: atan((1.15 x radius + 0.3 m) / distance)) and nearer than the centre
    in_cone = math("LESS_THAN", math("MULTIPLY", sin, length),
                   math("MULTIPLY", math("MULTIPLY_ADD", radius, 1.15, 0.3), q))
    nearer = math("LESS_THAN", math("MULTIPLY", dist, q), length)
    sep = t.node("ShaderNodeSeparateXYZ")
    t.link(c, sep.inputs[0])
    above = math("MULTIPLY", math("GREATER_THAN", roof, 0.0), math("GREATER_THAN", sep.outputs["Z"], roof))
    cut = math("MAXIMUM", math("MULTIPLY", in_cone, nearer), above)
    camera_ray = t.node("ShaderNodeLightPath").outputs["Is Camera Ray"]
    return math("MULTIPLY", math("MULTIPLY", math("GREATER_THAN", radius, 0.0), camera_ray), cut)


def _output(t: _NT, shader, one_sided: bool = False, cutaway: bool = True):
    if one_sided:                   # seen from behind: see-through (halls seen from outside)
        geo = t.node("ShaderNodeNewGeometry")
        tr = t.node("ShaderNodeBsdfTransparent")
        mix = t.node("ShaderNodeMixShader", Fac=geo.outputs["Backfacing"])
        t.link(shader, mix.inputs[1])
        t.link(tr.outputs[0], mix.inputs[2])
        shader = mix.outputs[0]
    if cutaway:
        tr = t.node("ShaderNodeBsdfTransparent")
        mix = t.node("ShaderNodeMixShader", Fac=_cutaway(t))
        t.link(shader, mix.inputs[1])
        t.link(tr.outputs[0], mix.inputs[2])
        shader = mix.outputs[0]
    out = t.node("ShaderNodeOutputMaterial")
    t.link(shader, out.inputs["Surface"])


def _paint(t, color, rough=0.45, var=0.04, scale=3.0, normal=None):
    """Painted surface with a little colour and gloss variation."""
    n = _noise(t, scale, 3.0, 0.5, _coords(t))
    col = _mix_color(t, _ramp(t, n, 0.0, 1.0), tuple(c * (1 - var) for c in color), tuple(min(1.0, c * (1 + var)) for c in color))
    return _principled(t, col, _ramp(t, n, rough * 0.85, rough * 1.15), normal=normal)


def _make(key: str, mat, nt=None) -> None:
    t = _NT(mat, nt)
    one_sided = False
    emission = False
    cutaway = True
    if key in floor_looks.KEYS:                   # task 0637: the used hall floors and their scuffed lines
        shader = floor_looks.make(t, key)
    elif key in outdoor_looks.KEYS:               # task 0638: the ground, the ship's paint, the quay
        shader = outdoor_looks.make(t, key)
    elif key in showroom_looks.KEYS:              # task 0643: the exhibition stand
        shader = showroom_looks.make(t, key)
    elif key in bg_workshop_looks.KEYS:           # task 0639b: the crane hall's welding bays, steel, bottles, yard
        shader = bg_workshop_looks.make(t, key)
    elif key in ("floor_epoxy", "floor_epoxy_green"):
        base = _srgb(0.70, 0.71, 0.70) if key == "floor_epoxy" else _srgb(0.42, 0.52, 0.47)
        n = _noise(t, 0.6, 4.0, 0.6, _coords(t))
        col = _mix_color(t, _ramp(t, n, 0, 1), tuple(c * 0.93 for c in base), base)
        shader = _principled(t, col, _ramp(t, _noise(t, 2.0, 3.0, 0.5, _coords(t)), 0.14, 0.32),
                             Coat_Weight=0.3, Coat_Roughness=0.08)
    elif key in ("floor_concrete", "concrete"):
        base = _srgb(0.62, 0.61, 0.58) if key == "floor_concrete" else _srgb(0.6, 0.59, 0.56)
        n = _noise(t, 0.35, 6.0, 0.65, _coords(t))
        col = _mix_color(t, _ramp(t, n, 0, 1, 0.35, 0.65), tuple(c * 0.78 for c in base), base)
        joints = _lines(t, 6.0, 6.0, 0.012)
        col = _mix_color(t, joints, col, (0.12, 0.12, 0.12))
        if key == "concrete":            # wet and darker towards the water line
            sep = t.node("ShaderNodeSeparateXYZ", Vector=t.node("ShaderNodeTexCoord").outputs["Object"])
            wet = t.node("ShaderNodeMapRange", Value=sep.outputs["Z"], **{"From Min": -0.3, "From Max": -1.5,
                                                                          "To Min": 0.0, "To Max": 0.7})
            col = _mix_color(t, wet.outputs[0], col, (0.08, 0.085, 0.08))
        shader = _principled(t, col, _ramp(t, n, 0.55, 0.85), normal=_bump(t, joints, 0.4, 0.01))
    elif key == "deck":
        base = _srgb(0.33, 0.38, 0.36)
        n = _noise(t, 0.25, 6.0, 0.6, _coords(t))
        col = _mix_color(t, _ramp(t, n, 0, 1, 0.3, 0.75), tuple(c * 0.75 for c in base), base)
        seams = _lines(t, 6.0, 1.8, 0.02)
        grit = _noise(t, 60.0, 2.0, 0.5, _coords(t))
        h = t.node("ShaderNodeMath", _operation="MULTIPLY_ADD", Value=seams)
        h.inputs[1].default_value = 1.0
        t.link(grit, h.inputs[2])
        shader = _principled(t, col, 0.75, normal=_bump(t, h.outputs[0], 0.25, 0.01))
    elif key == "water":
        shader = _water_shader(t, mat)
        cutaway = False
    elif key in ("wall_panel", "wall_panel_out"):
        seams = _lines(t, 1.0, 1.0, 0.012)
        shader = _principled(t, _srgb(0.86, 0.87, 0.86), 0.5, normal=_bump(t, seams, 0.4, 0.01))
        one_sided = key == "wall_panel"
    elif key == "wall_dado":
        shader = _principled(t, _ral("RAL 7016"), 0.45)
        one_sided = True
    elif key == "roof":
        ribs = _lines(t, 0.0, 0.33, 0.06)
        shader = _principled(t, _srgb(0.7, 0.71, 0.71), 0.5, metal=0.5, normal=_bump(t, ribs, 0.5, 0.02))
        one_sided = True
    elif key == "door":
        slats = _lines(t, 0.0, 0.0, 0.015, axis_z=0.12)
        shader = _principled(t, _ral("RAL 9006"), 0.4, metal=0.6, normal=_bump(t, slats, 0.5, 0.01))
        one_sided = True
    elif key == "window":
        shader = _emission(t, (0.85, 0.92, 1.0), 1.6)
        one_sided = emission = True
    elif key == "skylight":
        shader = _emission(t, (0.95, 0.97, 1.0), 2.5)
        one_sided = emission = True
    elif key == "light":
        shader = _emission(t, (1.0, 0.97, 0.92), 6.0)
        emission = True
    elif key in ("galvanized", "rail_steel", "light_housing"):
        base = {"galvanized": (0.62, 0.64, 0.65), "rail_steel": (0.42, 0.42, 0.42),
                "light_housing": (0.8, 0.8, 0.8)}[key]
        n = _noise(t, 4.0, 4.0, 0.6, _coords(t))
        shader = _principled(t, base, _ramp(t, n, 0.25, 0.45), metal=1.0)
    elif key in ("container_blue", "container_red", "container_green", "container_white", "container_grey"):
        colour = {"container_blue": "RAL 5010", "container_red": "RAL 3009", "container_green": "RAL 6005",
                  "container_white": "RAL 9002", "container_grey": "RAL 7037"}[key]
        wave = t.node("ShaderNodeTexWave", _wave_type="BANDS", _bands_direction="X", _wave_profile="SIN",
                      Scale=3.6, Vector=_coords(t))
        shader = _paint(t, _ral(colour), 0.5, 0.06, 1.5, normal=_bump(t, wave.outputs["Fac"], 0.6, 0.03))
    elif key == "kerb" or key == "barrier":
        wave = t.node("ShaderNodeTexWave", _wave_type="BANDS",
                      _bands_direction="X" if key == "kerb" else "DIAGONAL", _wave_profile="SAW",
                      Scale=0.6 if key == "kerb" else 1.5, Vector=_coords(t))
        stripe = t.node("ShaderNodeMath", _operation="GREATER_THAN", Value=wave.outputs["Fac"])
        stripe.inputs[1].default_value = 0.5
        other = (0.02, 0.02, 0.02) if key == "kerb" else (0.85, 0.85, 0.85)
        first = _ral("RAL 1023") if key == "kerb" else _ral("RAL 3020")
        shader = _principled(t, _mix_color(t, stripe.outputs[0], first, other), 0.45)
    elif key == "wood":
        wave = t.node("ShaderNodeTexWave", _wave_type="BANDS", _bands_direction="X", Scale=6.0, Distortion=6.0,
                      Detail=3.0, Vector=_coords(t))
        col = _mix_color(t, _ramp(t, wave.outputs["Fac"], 0, 1, 0.2, 0.9), _srgb(0.56, 0.42, 0.26), _srgb(0.74, 0.6, 0.4))
        shader = _principled(t, col, 0.75)
    elif key == "hull":
        shader = _paint(t, _ral("RAL 5011"), 0.35)
    elif key == "hull_red":
        shader = _paint(t, _ral("RAL 3011"), 0.4)
    elif key == "glass_dark":
        shader = _principled(t, (0.01, 0.012, 0.014), 0.04, Specular_IOR_Level=0.6)
    elif key == "mannequin":
        shader = _principled(t, _srgb(0.68, 0.68, 0.69), 0.55)
    else:
        colours = {
            "steel_column": ("RAL 7035", 0.45), "crane_yellow": ("RAL 1003", 0.4), "rail_yellow": ("RAL 1003", 0.4),
            "line_yellow": ("RAL 1023", 0.5), "line_white": ("RAL 9016", 0.5), "bollard": ("RAL 9005", 0.5),
            "rubber": ("#1A1A1A", 0.85), "machine_body": ("RAL 7035", 0.35), "machine_dark": ("RAL 7016", 0.4),
            "machine_blue": ("RAL 5015", 0.35), "cabinet_grey": ("RAL 7035", 0.4), "cabinet_red": ("RAL 3000", 0.35),
            "rack_blue": ("RAL 5010", 0.4), "rack_orange": ("RAL 2004", 0.4), "cardboard": ("#A07A4E", 0.85),
            "wrap": ("#D8DCDF", 0.2), "bin_blue": ("RAL 5015", 0.35), "bench_top": ("#B08A5E", 0.5),
            "primer": ("RAL 3009", 0.6), "deckhouse": ("RAL 9010", 0.4), "lamp_head": ("RAL 7037", 0.45),
            "container_frame": ("RAL 7021", 0.5), "barrier_frame": ("RAL 1023", 0.4),
        }
        colour, rough = colours.get(key, ("RAL 7035", 0.5))
        shader = _paint(t, _ral(colour), rough)
    _output(t, shader, one_sided, cutaway and not one_sided and key not in NEVER_IN_THE_WAY)
    if key in outdoor_looks.KEYS:
        outdoor_looks.second_output(t)
    mat.use_backface_culling = one_sided
    if key in showroom_looks.KEYS:
        showroom_looks.second(mat, key)
    if emission:
        for owner in (mat, getattr(mat, "cycles", None)):
            if owner is not None and hasattr(owner, "emission_sampling"):
                owner.emission_sampling = "NONE"     # looks bright, but does not light the scene (no extra noise)
                break


def material(key: str, of: str = "") -> bpy.types.Material:
    """Today's ``FR_env <key>`` material; built from the assets pack's environment ``of`` (task 0362): that item's
    material keyed ``key`` (``fr_env``), when it has one – never for a one-sided key (``ONE_SIDED``)."""
    if of and key not in ONE_SIDED:
        from . import assets_scene
        for k in (key, floor_wear.CLEAN.get(key)):       # task 0637: a used floor's id, then its clean twin's
            pack = assets_scene.keyed_material(None, k, ("environment",), of=of) if k else None
            if pack is not None:
                return pack
    name = MAT_PREFIX + key
    mat = bpy.data.materials.get(name)
    outdoor = (outdoor_looks.VERSION if key in outdoor_looks.KEYS
               else showroom_looks.VERSION if key in showroom_looks.KEYS
               else bg_workshop_looks.VERSION if key in bg_workshop_looks.KEYS else 0)
    if mat is not None and mat.get("fr_env_version") == MAT_VERSION and mat.get("fr_out_v", 0) == outdoor:
        return mat
    if mat is None:
        mat = bpy.data.materials.new(name)
    try:
        mat.use_nodes = True
    except Exception:
        pass
    _make(key, mat)
    mat["fr_env_version"] = MAT_VERSION
    if outdoor:
        mat["fr_out_v"] = outdoor                # task 0815: these looks have a number of their own
    mat["fr_env"] = key
    return mat


# =============================================================================
# the sea (task 0109: built from core/sea.py – a wind-wave spectrum, white caps from the wind)
# =============================================================================


def _sea_numbers(state: str) -> dict:
    """Today's two quick choices in numbers (``SEA``; the Web 3D page reads them): Beaufort, the significant wave
    height, the waves' amplitude sum and longest wavelengths, the white-cap threshold of ``core/sea.py``."""
    bft = sea_core.STATES[state]
    comps = sea_core.components(bft)
    lengths = sorted((2 * math.pi / c[3] for c in comps), reverse=True)[:6]
    return dict(bft=bft, hs=round(sea_core.hs(comps), 3), amp=round(sum(c[0] for c in comps), 3),
                lengths=tuple(round(v, 2) for v in lengths), foam=round(sea_core.foam_threshold(bft), 4),
                coverage=round(sea_core.whitecap_coverage(sea_core.bft_to_ms(bft)), 5),
                bump=OLD_BUMP[state], chop=OLD_CHOP[state], page_foam=OLD_FOAM[state])


OLD_BUMP = {"CALM": 0.12, "ROUGH": 0.35}     # the ripple strength the Web 3D page (task 0106) still draws its sea with
OLD_CHOP = {"CALM": 0.6, "ROUGH": 1.6}
OLD_FOAM = {"CALM": 0.82, "ROUGH": 0.55}    # (the page's white caps still follow the crest rule of before)
SEA = {state: _sea_numbers(state) for state in sea_core.STATES}
SPRAY_FROM = 5.5                   # Beaufort: spray starts (full at 9)
HULL_FOAM_LIFT = 0.04              # m: the hull foam lies this much above the water (no flicker)
RIPPLE = 0.18                      # bump strength of the small ripples near the camera


_SPEC = [None]       # task 0401: a Spec drawn for a moment (tests, the PC check) – before the saved type (0402)


def sea_spec(s):
    """The :class:`core.sea.Spec` the scene's sea is drawn from, or None: today's Calm / Rough / From the wind (28
    waves). Task 0402: the scene's ocean type (``scene.fresing.sea``, ``sea_settings.spec``; type Custom = None);
    inside ``spec_sea`` the Spec given there (task 0401)."""
    if _SPEC[0] is not None:
        return _SPEC[0]
    from . import sea_settings
    try:
        spec = sea_settings.spec(s)
    except Exception:              # (an older project being read: no sea group yet)
        return None
    look = s.id_data.get("fr_sea_water") if spec is not None else None      # task 1035i: another water was picked for it
    if look:
        from ..core import water_kinds
        spec = dataclasses.replace(spec, colours=water_kinds.colours(look) or spec.colours)
    return spec


@contextlib.contextmanager
def spec_sea(spec):
    """Inside it, a sea that is built (``world.apply``) is drawn from ``spec`` (a ``core.sea.Spec``): its 64 rows, each
    with its own omega, and its crest push. The objects stay as built afterwards, until the sea is built again."""
    was = _SPEC[0]
    _SPEC[0] = spec
    try:
        yield spec
    finally:
        _SPEC[0] = was


def _spec_hash(spec) -> str:
    import hashlib
    return hashlib.md5(repr(spec).encode()).hexdigest()[:8]


def own_waves(s, wind=None) -> tuple[list, float]:
    """(rows, crest push lam) of the sea's own waves as drawn: a Spec's (``sea_spec``), else today's 28 of Calm /
    Rough / From the wind (``wind`` = (Beaufort, toward) when known) with no push."""
    spec = sea_spec(s)
    if spec is not None:
        d = sea_core.drawn(spec)
        return [tuple(r) for r in d.rows], float(d.lam)
    return _waves(s.sea_state, (), wind if wind is not None else sea_wind(s)), 0.0


def sea_wind(s) -> tuple[float, float]:
    """(Beaufort, degrees from +x the waves run towards) of the sea: Calm / Rough fixed, From the wind = the wind
    of Weather & time (its strength and direction); a Spec's sea (task 0401): its wind and direction."""
    spec = sea_spec(s)
    if spec is not None:
        return sea_core.spec_bft(spec), float(spec.toward)
    if s.sea_state == "WIND":
        st = _weather_state(s)
        if st is not None:
            wx, wy = weather_core.wind_vector(st)
            return float(st.wind), math.degrees(math.atan2(wy, wx))
    return sea_core.STATES.get(s.sea_state, sea_core.STATES["CALM"]), sea_core.DEFAULT_TOWARD


def _weather_state(s):
    try:
        from . import weather
        return weather.state(s.id_data)
    except Exception:              # (an older project being read, or no weather settings)
        return None


def _weather_on(s) -> bool:
    w = getattr(s, "weather", None)
    return bool(w is not None and w.enabled)


def _spray_wind(s):
    """(Beaufort, unit wind x, y) when spray is wanted (Weather & time on, Spray ticked, Beaufort >= 5.5)."""
    if not _weather_on(s) or not s.weather.spray:
        return None
    st = _weather_state(s)
    if st is None or st.wind < SPRAY_FROM:
        return None
    return float(st.wind), weather_core.wind_vector(st)


def _speed(s) -> float:
    """Knots the vessel sails ahead (5 Scene & Render > Vessel at work, task 0154: the speed of Weather & time, also
    with Weather & time off)."""
    return _work().speed_now(s.id_data)


def _max_speed(s) -> float:
    """The fastest the vessel sails: now, or in a Vessel at work step of any animation (the hull foam's reach)."""
    v = _speed(s)
    for b in _work()._steps(s.id_data):
        if b.vw_mode == "AHEAD":
            v = max(v, float(b.vw_speed))
    from . import drive_sea
    return max(v, drive_sea.knots(s.id_data))             # task 0843b: a vessel that is driven


def _waves(state: str, swell=(), wind=None) -> list[tuple[float, float, float, float, float]]:
    """(amplitude, direction x, direction y, wave number, phase) of each wave of the sea (``core/sea.py``): Calm =
    Beaufort 3, Rough = Beaufort 6; WIND: ``wind`` = (Beaufort, degrees towards), or the current scene's wind.
    ``swell``: the long waves vessel motion adds (task 0085), after the sea's own."""
    if state == "WIND":
        if wind is None:
            scene = bpy.context.scene
            wind = sea_wind(scene.fresing) if scene is not None else (sea_core.STATES["CALM"], sea_core.DEFAULT_TOWARD)
        own = sea_core.components(*wind)
    else:
        own = sea_core.of_state(state)
    return list(own) + [tuple(float(v) for v in w) for w in swell]


def _sea_rings(detailed: bool, near: float) -> tuple[int, list[float]]:
    n = 256 if detailed else 48
    rings = []
    if detailed:
        r = 0.4
        step = 1 + 2 * math.pi / n
        while r < near * 1.6:
            rings.append(r)
            r *= step
    else:
        rings = [0.5]
    r = rings[-1]
    while r < S.SEA_RADIUS:
        r = min(S.SEA_RADIUS, r * 1.45)
        rings.append(r)
    return n, rings


def _sea_mesh(name: str, detailed: bool, near: float) -> bpy.types.Mesh:
    n, rings = _sea_rings(detailed, near)
    ang = np.linspace(0, 2 * math.pi, n, endpoint=False)
    R = np.array(rings)
    verts = [np.zeros((1, 3))]                     # flat: the Horizon group (task 0405) puts the rings in place
    for r in R:
        verts.append(np.stack([r * np.cos(ang), r * np.sin(ang), np.zeros(n)], axis=1))
    verts = np.concatenate(verts)
    i = np.arange(n)
    fan = np.stack([np.zeros(n, int), 1 + i, 1 + (i + 1) % n], axis=1)
    quads = np.concatenate([np.stack([1 + j * n + i, 1 + (j + 1) * n + i, 1 + (j + 1) * n + (i + 1) % n,
                                      1 + j * n + (i + 1) % n], axis=1) for j in range(len(rings) - 1)])
    m = _Mesh()
    m.verts.append(verts)                          # (the fan's triangles first, then the rings' quads, as before)
    m.n = len(verts)
    m.faces += [fan, quads]
    m.mats += [0] * (len(fan) + len(quads))
    m.smooth += [True] * (len(fan) + len(quads))
    return m.to_mesh(name)


# ---- the sea follows the camera; the far sea bends down with the earth (task 0405) -------------------------------

HORIZON_GROUP = "FR_env sea horizon"
RIM_TO_SKY = 0.97 * math.tan(math.asin(sea_core.SKY_BELOW))   # task 0702: the far edge just above where the sky ends


HER = "fr_her"                       # the nodes that know where the driven vessel is


def follow_her(scene, ob) -> None:
    """The sea's rings go with ``ob`` (the empty a driven vessel moves with; None: they stay round the machine)."""
    from . import tagged
    for sea in tagged.objects("sea_layout"):
        col = bpy.data.collections.get(COLLECTION)
        for o in (col.objects if col is not None else [sea]):
            for mod in o.modifiers:
                todo, seen = [mod.node_group] if mod.type == "NODES" and mod.node_group is not None else [], set()
                while todo:
                    ng = todo.pop()
                    if ng.name in seen:
                        continue
                    seen.add(ng.name)
                    for n in ng.nodes:
                        if n.bl_idname == "GeometryNodeGroup" and n.node_tree is not None:
                            todo.append(n.node_tree)
                        elif n.label == HER and n.inputs["Object"].default_value != ob:
                            n.inputs["Object"].default_value = ob
        return


def _camera_centre(b: _NB, to_sea=None, near: float | None = None):
    """(x, y, eye height, has a camera, camera x, camera y) sockets: the rings' centre on the water, the camera's eye
    height and its own place in the sea's frame, x and y snapped to ``core.sea.FOLLOW_SNAP``; no scene camera:
    (0, 0, 0, 0, 0, 0). ``to_sea``: a matrix socket from the world into the sea's frame (a tree of another object, the
    hull foam); without it the tree's own object is the sea (or lies as it does). Geometry Nodes only (the Active
    Camera node): nothing runs in Python while playing, scripts off.

    Task 0702 (the owner's pick, review 0666 choice 3): the centre is the camera's place kept within ``near`` / 2 of the
    machine (the sea's origin) – a camera far away (a long lens) still sees the waves round the vessel, and the water
    round the camera keeps its waves as long as it lies within the drawn waves too (up to ~1.5 x ``near`` away). Without
    ``near``: the camera's place, as before. Task 0838d: a vessel that is driven takes the place of the machine – the water
    round her keeps its waves however far she sails (the node ``HER``; empty: the sea's origin)."""
    cam = b.new("GeometryNodeInputActiveCamera")
    info = b.new("GeometryNodeObjectInfo", transform_space="ORIGINAL" if to_sea is not None else "RELATIVE")
    b.put(info.inputs["Object"], cam.outputs[0])
    loc = info.outputs["Location"]
    if to_sea is not None:
        tp = b.new("FunctionNodeTransformPoint")
        b.put(tp.inputs["Vector"], loc)
        b.put(tp.inputs["Transform"], to_sea)
        loc = tp.outputs[0]
    p = b.sep(loc)
    has = b.math("GREATER_THAN", b.math("ABSOLUTE", b.sep(info.outputs["Scale"])["Z"]), 1e-9)
    camx = b.math("MULTIPLY", b.math("SNAP", p["X"], sea_core.FOLLOW_SNAP), has)
    camy = b.math("MULTIPLY", b.math("SNAP", p["Y"], sea_core.FOLLOW_SNAP), has)
    cx, cy = camx, camy
    if near is not None:
        ship = b.new("GeometryNodeObjectInfo", transform_space=info.transform_space, name=HER, label=HER)
        her = ship.outputs["Location"]
        if to_sea is not None:                     # (no vessel: the origin of the world's matrix is not the sea's)
            tp = b.new("FunctionNodeTransformPoint")
            b.put(tp.inputs["Vector"], her)
            b.put(tp.inputs["Transform"], to_sea)
            her = b.vec("SCALE", tp.outputs[0], scale=b.math("GREATER_THAN", b.math(
                "ABSOLUTE", b.sep(ship.outputs["Scale"])["Z"]), 1e-9))
        q = b.sep(her)
        dx, dy = b.math("SUBTRACT", p["X"], q["X"]), b.math("SUBTRACT", p["Y"], q["Y"])
        keep = b.math("MINIMUM", b.math("DIVIDE", 0.5 * float(near),
                                        b.math("MAXIMUM", b.vec("LENGTH", b.comb(dx, dy, 0.0)), 1e-6)), 1.0)
        keep = b.math("MULTIPLY", keep, has)
        cx = b.math("SNAP", b.math("MULTIPLY_ADD", dx, keep, q["X"]), sea_core.FOLLOW_SNAP)
        cy = b.math("SNAP", b.math("MULTIPLY_ADD", dy, keep, q["Y"]), sea_core.FOLLOW_SNAP)
    return cx, cy, b.math("MAXIMUM", p["Z"], 0.0), has, camx, camy


def _horizon_group(near: float) -> bpy.types.NodeTree:
    """The sea's first modifier "Horizon": its rings (made round (0, 0), flat) go round the scene camera's place on
    the water (``_camera_centre``), and the far sea bends down by the earth's curve, flat out to the machine's waves
    and the camera (``core.sea``: EARTH_RADIUS). The world's sky reaches ``core.sea.SKY_BELOW`` under the horizontal,
    so the sky meets the curved sea at the true horizon; a camera so high that the far edge lies lower sees the edge
    raised to the sky's end (``RIM_TO_SKY``, task 0702). Without a scene camera the rings stay round the origin with
    the rim of before (rising ``SEA_RIM`` over the last quarter)."""
    flat = 1.6 * float(near)
    name = f"{HORIZON_GROUP} {flat:.0f}"
    ng = bpy.data.node_groups.get(name)
    if ng is None or ng.get("fr_env") != "horizon" or ng.library is not None:
        ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
        ng["fr_env"] = "horizon"
        ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    def build(nt):
        b = _NB(nt)
        gin, gout = b.new("NodeGroupInput"), b.new("NodeGroupOutput")
        xyz = b.sep(b.new("GeometryNodeInputPosition").outputs[0])
        d = b.vec("LENGTH", b.comb(xyz["X"], xyz["Y"], 0.0))
        cx, cy, h, has, camx, camy = _camera_centre(b, near=near)
        # the earth's curve from the camera (task 0702: the rings' centre may lie between it and the machine)
        dcam = b.vec("LENGTH", b.comb(b.math("SUBTRACT", b.math("ADD", xyz["X"], cx), camx),
                                      b.math("SUBTRACT", b.math("ADD", xyz["Y"], cy), camy), 0.0))
        beyond = b.math("MAXIMUM", b.math("SUBTRACT", dcam, b.math("ADD", b.vec("LENGTH", b.comb(camx, camy, 0.0)),
                                                                   flat)), 0.0)
        z_cam = b.math("MULTIPLY", b.math("MULTIPLY", beyond, beyond), -0.5 / sea_core.EARTH_RADIUS)
        # task 0702 (review 0666 C 4): seen from high up the far edge (``SEA_RADIUS``) lies more than SKY_BELOW under
        # the horizontal, and the world's ground showed between the sky and the sea: the edge rises to meet the sky
        sky = b.math("MULTIPLY_ADD", dcam, -RIM_TO_SKY, h)
        edge = b.math("GREATER_THAN", d, S.SEA_RADIUS - 1.0)
        z_cam = b.math("MULTIPLY_ADD", edge, b.math("MAXIMUM", b.math("SUBTRACT", sky, z_cam), 0.0), z_cam)
        rim = b.ramp(d, 0.75 * S.SEA_RADIUS, S.SEA_RADIUS)
        z_none = b.math("MULTIPLY", b.math("MULTIPLY", rim, rim), S.SEA_RIM)
        z = b.math("MULTIPLY_ADD", has, b.math("SUBTRACT", z_cam, z_none), z_none)
        setp = b.new("GeometryNodeSetPosition")
        b.put(setp.inputs["Geometry"], gin.outputs[0])
        b.put(setp.inputs["Position"], b.comb(b.math("ADD", xyz["X"], cx), b.math("ADD", xyz["Y"], cy), z))
        b.put(gout.inputs[0], setp.outputs[0])
    _build_tree(ng, ng, build)
    return ng


def _horizon_modifier(ob, near: float) -> None:
    """``ob`` (the sea) has "Horizon" as its first modifier, then its others in their order."""
    ng = _horizon_group(near)
    mod = ob.modifiers.get("Horizon") or ob.modifiers.new("Horizon", "NODES")
    if mod.node_group != ng:
        mod.node_group = ng
    sea_order.ensure(ob.modifiers)


def _time_driver(owner, path: str, scene, speed: float, index: int = -1) -> None:
    """``owner.path`` = the scene's time in seconds x ``speed`` (a simple expression: scripts off, any frame rate)."""
    expr = f"frame * b / max(fps, 1) * {speed:.5f}"
    if _has_time_driver(owner, path, scene, index, expr):      # task 0554: set again, Blender rebuilds its relations
        return
    fc = owner.driver_add(path, index) if index >= 0 else owner.driver_add(path)
    d = fc.driver
    d.type = "SCRIPTED"
    while d.variables:
        d.variables.remove(d.variables[0])
    for name, prop in (("fps", "render.fps"), ("b", "render.fps_base")):
        v = d.variables.new()
        v.name = name
        v.type = "SINGLE_PROP"
        v.targets[0].id_type = "SCENE"
        v.targets[0].id = scene
        v.targets[0].data_path = prop
    d.expression = expr


def _has_time_driver(owner, path: str, scene, index: int, expr: str) -> bool:
    ad = getattr(owner, "id_data", None)
    ad = getattr(ad, "animation_data", None)
    if ad is None:
        return False
    try:
        full = owner.path_from_id(path)
    except (ValueError, TypeError):
        return False
    fc = ad.drivers.find(full, index=max(index, 0))
    if fc is None:
        return False
    d = fc.driver
    if d.type != "SCRIPTED" or d.expression != expr or len(d.variables) != 2:
        return False
    want = {"fps": "render.fps", "b": "render.fps_base"}
    for v in d.variables:
        t = v.targets[0]
        if v.type != "SINGLE_PROP" or want.get(v.name) != t.data_path or t.id_type != "SCENE" or t.id != scene:
            return False
    return True


def _rows_hash(*parts) -> str:
    import hashlib
    text = repr([[round(float(v), 6) for v in row] if isinstance(row, (tuple, list)) else row
                 for part in parts for row in (part if isinstance(part, (list, tuple)) else [part])])
    return hashlib.md5(text.encode()).hexdigest()[:8]


class _NB:
    """Writes math into a shader or a geometry node tree (the same Math / Vector Math nodes in both)."""

    def __init__(self, nt):
        self.nt = nt
        self.i = 0

    def new(self, kind, **props):
        n = self.nt.nodes.new(kind)
        for k, v in props.items():
            setattr(n, k, v)
        n.location = (-2400 + 200 * (self.i // 40), 300 - 40 * (self.i % 40))
        self.i += 1
        return n

    def put(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.nt.links.new(v, sock)
        elif v is not None:
            sock.default_value = v

    def math(self, op, a, b=None, c=None):
        n = self.new("ShaderNodeMath", operation=op)
        for i, v in enumerate((a, b, c)):
            self.put(n.inputs[i], v)
        return n.outputs[0]

    def vec(self, op, a, b=None, c=None, scale=None):
        n = self.new("ShaderNodeVectorMath", operation=op)
        for i, v in enumerate((a, b, c)):
            self.put(n.inputs[i], v)
        if scale is not None:
            self.put(n.inputs["Scale"], scale)
        return n.outputs["Value"] if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else n.outputs["Vector"]

    def comb(self, x, y, z):
        n = self.new("ShaderNodeCombineXYZ")
        for i, v in enumerate((x, y, z)):
            self.put(n.inputs[i], v)
        return n.outputs[0]

    def sep(self, v):
        n = self.new("ShaderNodeSeparateXYZ")
        self.put(n.inputs[0], v)
        return n.outputs

    def ramp(self, x, a, b, lo=0.0, hi=1.0, smooth=False):
        """lo at x <= a … hi at x >= b (a, b, lo, hi: numbers or sockets)."""
        n = self.new("ShaderNodeMapRange")
        if smooth:
            n.interpolation_type = "SMOOTHSTEP"
        n.clamp = True
        self.put(n.inputs["Value"], x)
        self.put(n.inputs["From Min"], a)
        self.put(n.inputs["From Max"], b)
        self.put(n.inputs["To Min"], lo)
        self.put(n.inputs["To Max"], hi)
        return n.outputs["Result"]

    def acc(self, total, v, f):
        """total + v * f (total None: v * f)."""
        return self.math("MULTIPLY", v, f) if total is None else self.math("MULTIPLY_ADD", v, f, total)

    def phase(self, P, kx, ky, wt, ph):
        return self.math("ADD", self.vec("DOT_PRODUCT", P, (kx, ky, wt)), ph)

    def term(self, P, tm):
        """cos of a foam-field term's angle (``core/sea.Term.angle``: with a streak's meander)."""
        p = self.phase(P, tm.kx, tm.ky, tm.wt, tm.phase)
        if tm.m_amp:
            p = self.math("MULTIPLY_ADD", self.math("SINE", self.phase(P, tm.m_kx, tm.m_ky, tm.m_wt, tm.m_phase)),
                          tm.m_amp, p)
        return self.math("COSINE", p)


def _height_sig(rows, near: float) -> str:
    """Which nodes ``_height_sum`` makes for these waves (task 0202: a kept node group is only given new numbers when
    its nodes are the same kind): per wave whether it is drawn and whether it fades out early."""
    flags = "".join("-" if 2 * math.pi / r[3] < sea_core.DRAWN_FROM else
                    ("f" if 10 * math.pi / r[3] < 1.6 * near else "w") for r in rows)
    return _rows_hash(flags)


def _row_phase(b: _NB, P, row):
    """A row's phase k (dx x + dy y) + phase - omega t (task 0401: the row's own omega; today's rows sqrt(g k))."""
    a, dx, dy, k, ph = row[:5]
    return b.phase(P, k * dx, k * dy, -sea_core.row_omega(row), ph)


def _surface_sum(b: _NB, x, y, t, rows, near: float, chop: float = 0.0, centre=None):
    """(height, push x, push y) of the sea at the rest point (x, y) and time t (sockets): every wave of 1 m or longer
    (``core.sea.DRAWN_FROM``), each faded out where the rings get too coarse for it, the whole faded out between
    ``near`` and 1.6 x near (the material's normals carry the waves on to the horizon). The push (task 0401,
    ``core.sea.push``: +chop sum amp d cos(phase), towards the crests – task 0404 turned its sign) only when ``chop``;
    else (height, None, None).

    With the push each wave is one vector: sin((p + pi/2, p + pi/2, p)) = (cos p, cos p, sin p) times
    (chop amp dx, chop amp dy, amp) added up – four nodes a wave (``_surface_group`` holds them once).

    Task 0405: the fades go by the distance from the rings' centre – the scene camera's place on the water
    (``_camera_centre``; ``centre``: its (x, y) sockets when the caller has them), or the origin without a camera."""
    P = b.comb(x, y, t)
    if centre is None:
        centre = _camera_centre(b, near=near)[:2]
    r = b.vec("LENGTH", b.comb(b.math("SUBTRACT", x, centre[0]), b.math("SUBTRACT", y, centre[1]), 0.0))
    total = None
    for row in rows:
        a, dx, dy, k, ph = row[:5]
        lam = 2 * math.pi / k
        if lam < sea_core.DRAWN_FROM:
            continue
        faded = 5.0 * lam < 1.6 * near
        if not chop:                         # (the nodes in today's order: a kept group gets new numbers, task 0202)
            h = b.math("SINE", _row_phase(b, P, row))
            if faded:
                h = b.math("MULTIPLY", h, b.ramp(r, 5.0 * lam, 8.0 * lam, 1.0, 0.0))
            total = b.acc(total, h, a)
            continue
        dot = b.vec("DOT_PRODUCT", P, (k * dx, k * dy, -sea_core.row_omega(row)))
        q = b.vec("SINE", b.vec("ADD", dot, (ph + math.pi / 2, ph + math.pi / 2, ph)))
        if faded:
            q = b.vec("SCALE", q, None, None, scale=b.ramp(r, 5.0 * lam, 8.0 * lam, 1.0, 0.0))
        w = (chop * a * dx, chop * a * dy, a)
        total = b.vec("MULTIPLY", q, w) if total is None else b.vec("MULTIPLY_ADD", q, w, total)
    if total is None:
        return 0.0, None, None
    whole = b.ramp(r, near, 1.6 * near, 1.0, 0.0, smooth=True)
    if not chop:
        return b.math("MULTIPLY", total, whole), None, None
    out = b.sep(b.vec("SCALE", total, None, None, scale=whole))
    return out["Z"], out["X"], out["Y"]


def _height_sum(b: _NB, x, y, t, rows, near: float, centre=None):
    """Height of the sea at (x, y) and time t (sockets), no crest push (``_surface_sum``)."""
    return _surface_sum(b, x, y, t, rows, near, centre=centre)[0]


def _surface_group(rows, chop: float, near: float) -> bpy.types.NodeTree:
    """A node group "(X, Y, T) -> (Height, Push X, Push Y)" of a sea drawn with the crest push (``_surface_sum``),
    made once and called by the sea's and the cut-away water's waves (task 0401)."""
    rows = [tuple(float(v) for v in r) for r in rows]
    name = f"{WAVES_GROUP} surface {near:.0f} {_rows_hash(rows)} chop {chop:.4f} p2 cam2"  # p2: 0404, cam2: 0405/0702
    ng = bpy.data.node_groups.get(name)
    if (ng is not None and ng.get("fr_env") == "surface" and ng.library is None and ng.get(ORDER_KEY) is not None
            and _kept("surface", ng)):
        return ng
    sig = f"{_height_sig(rows, near)} push2 cam2"
    ng = _in_place(bpy.data.node_groups, name, "surface")             # task 0554: the sea's own, new numbers
    if ng is None:
        ng = next((g for g in bpy.data.node_groups if g.get("fr_env") == "surface" and not g.users
                   and g.library is None and g.get(ORDER_KEY) is not None and g.get("fr_sig") == sig), None)
    if ng is not None:
        ng.name = name
    else:
        ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
        ng["fr_env"] = "surface"
        for sock in ("X", "Y", "T"):
            ng.interface.new_socket(sock, in_out="INPUT", socket_type="NodeSocketFloat")
        for sock in ("Height", "Push X", "Push Y"):
            ng.interface.new_socket(sock, in_out="OUTPUT", socket_type="NodeSocketFloat")
    ng["fr_sig"] = sig

    def build(nt):
        b = _NB(nt)
        gin, gout = b.new("NodeGroupInput"), b.new("NodeGroupOutput")
        h, px, py = _surface_sum(b, gin.outputs[0], gin.outputs[1], gin.outputs[2], rows, near, chop)
        for i, v in enumerate((h, px if px is not None else 0.0, py if py is not None else 0.0)):
            b.put(gout.inputs[i], v)
    _build_tree(ng, ng, build)
    return ng


def _surface_call(b: _NB, x, y, t, rows, near: float, chop: float):
    """(height, push x, push y) sockets: the crest-push sea's ``_surface_group`` called at (x, y, t)."""
    g = b.new("GeometryNodeGroup")
    g.node_tree = _surface_group(rows, chop, near)
    for i, v in enumerate((x, y, t)):
        b.put(g.inputs[i], v)
    return g.outputs[0], g.outputs[1], g.outputs[2]


def _scene_seconds(b: _NB, moving: bool):
    if moving:
        return b.new("GeometryNodeInputSceneTime").outputs["Seconds"]
    return 0.0


def _waves_group(label: str, rows, chop: float, moving: bool, near: float, fine: dict | None = None
                 ) -> bpy.types.NodeTree:
    """Geometry nodes: the waves (a sum of travelling sine waves, ``core/sea.py``) near the machine, flat far
    away. ``rows``: the sea's own waves and the long waves of vessel motion (task 0085; they lift the sea but make no
    foam). ``chop`` (task 0401): the crest push – each point moves sideways towards the crests and keeps its rest
    place in the attribute ``fr_rest`` (``fr_pushed`` = 1) for the water's shader. ``fine`` (task 0404, ``_fine``): the
    big FFT tile's height and push added where the rings are fine enough for its waves (``_fine_geometry``)."""
    rows = [tuple(float(v) for v in r) for r in rows]
    name = (f"{WAVES_GROUP} {label}{' moving' if moving else ''} {near:.0f} {_rows_hash(rows)}"
            f"{f' chop {chop:.4f} p2' if chop else ''} cam2"     # p2: 0404's push; cam2: 0405 / 0702's centre
            f"{' fine ' + fine['key'] if fine else ''}")
    ng = bpy.data.node_groups.get(name)
    if ng is not None and _kept("waves", ng):
        return ng
    # task 0202: a waves group no object uses any more (the sea was just made again) keeps its nodes, new numbers
    sig = (f"{'m' if moving else 's'} {_height_sig(rows, near)}{' push2' if chop else ''}{' fine' if fine else ''}"
           " cam2")
    ng = _in_place(bpy.data.node_groups, name, "waves")               # task 0554: the sea's own, new numbers
    if ng is None:
        ng = next((g for g in bpy.data.node_groups if g.get("fr_env") == "waves" and not g.users
                   and g.library is None and g.get(ORDER_KEY) is not None and g.get("fr_sig") == sig), None)
    if ng is not None:
        ng.name = name
    else:
        ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
        ng["fr_env"] = "waves"
        ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    ng["fr_sig"] = sig

    def build(nt):
        b = _NB(nt)
        gin, gout = b.new("NodeGroupInput"), b.new("NodeGroupOutput")
        pos = b.new("GeometryNodeInputPosition").outputs[0]
        xyz = b.sep(pos)
        centre = _camera_centre(b, near=near)[:2] if (fine or not chop) else None   # (the surface group finds its own)
        if chop:
            h, px, py = _surface_call(b, xyz["X"], xyz["Y"], _scene_seconds(b, moving), rows, near, chop)
        else:
            h, px, py = _surface_sum(b, xyz["X"], xyz["Y"], _scene_seconds(b, moving), rows, near, centre=centre)
        if fine:
            h, px, py = _fine_geometry(b, xyz["X"], xyz["Y"], h, px, py, fine, moving, centre)
        geo = gin.outputs[0]
        if px is not None:               # task 0401: the rest place for the shader (exact normals, foam on the crest)
            for attr, kind, value in (("fr_rest", "FLOAT_VECTOR", pos), ("fr_pushed", "FLOAT", 1.0)):
                st = b.new("GeometryNodeStoreNamedAttribute", data_type=kind, domain="POINT")
                b.put(st.inputs["Geometry"], geo)
                b.put(st.inputs["Name"], attr)
                b.put(st.inputs["Value"], value)
                geo = st.outputs[0]
        setp = b.new("GeometryNodeSetPosition")
        b.put(setp.inputs["Geometry"], geo)
        b.put(setp.inputs["Offset"], b.comb(px if px is not None else 0.0, py if py is not None else 0.0, h))
        b.put(gout.inputs[0], setp.outputs[0])
    _build_tree(ng, ng, build)
    return ng


# ---- the finer sea (task 0404): FFT detail tiles read from their bake -----------------------------------------

FINE_IMAGE = "FR sea fine"
FINE_GEOMETRY = (6.8, 13.6)      # the big tile's waves are drawn by the rings out to this x its longest wave (fading)
FINE_NEAR = 1.2                  # the tiles' squeezed foam shows where the foam field is this close below a cap
FINE_SHADED = (7.5, 50.0)        # a tile's slopes fade out between these x its size of camera distance (no sparkle)
WAKE_FADE = 4.0                  # s: the foam fade at which the wake is as long as before task 0404


def _fine(s) -> dict | None:
    """The finer sea the scene's sea draws (``sea_detail.in_use``) as the numbers the nodes need, or None (Low,
    Custom, no bake for this sea, or a Spec drawn for a moment by ``spec_sea``)."""
    if _SPEC[0] is not None or sea_spec(s) is None:
        return None
    from . import sea_detail
    from ..core import sea_detail as D
    try:
        use = sea_detail.in_use(s.id_data)
    except Exception:              # (an older project being read)
        return None
    if use is None:
        return None
    p, path = use
    lam_cut = 2.0 * math.pi / p.k_from
    return {"key": p.key, "dir": path, "sizes": [float(v) for v in p.sizes], "frames": int(p.frames),
            "push": float(p.spec.chop) * D.TILE_PUSH, "lam_cut": float(lam_cut), "fade": float(p.foam_fade)}


def _fine_images(fine: dict) -> list:
    """The two tiles' image sequences (channel-packed data, never packed into the project: files in the cache)."""
    from ..core import sea_detail as D
    out = []
    for i in range(2):
        name = f"{FINE_IMAGE} {fine['key']} t{i}"
        path = os.path.join(fine["dir"], D.FILE.format(tile=i, frame=1))
        img = bpy.data.images.get(name)
        if img is None or os.path.normcase(bpy.path.abspath(img.filepath)) != os.path.normcase(path):
            img = bpy.data.images.load(path, check_existing=False)
            img.name = name
        img.source = "SEQUENCE"
        img.colorspace_settings.is_data = True
        img.alpha_mode = "CHANNEL_PACKED"
        img[TAG] = "sea_fine"
        out.append(img)
    return out


def drop_fine_images() -> int:
    """Removes the finer sea's images no material or node group uses any more."""
    old = [im for im in bpy.data.images if im.get(TAG) == "sea_fine" and im.users == 0]
    if old:
        bpy.data.batch_remove(old)
    return len(old)


def _fine_frame_gn(b: _NB, frames: int, moving: bool):
    """The image sequence's frame in Geometry Nodes: ((frame - 1) mod N) + 1 (file k = time k / fps), the last one
    while the sea stands still (time 0 = the end of the loop)."""
    if not moving:
        return float(frames)
    f = b.new("GeometryNodeInputSceneTime").outputs["Frame"]
    return b.math("ADD", b.math("FLOORED_MODULO", b.math("SUBTRACT", f, 1.0), float(frames)), 1.0)


def fine_user(user, frames: int, moving: bool) -> None:
    """A shader Image Texture's sequence settings: scene frame f shows file ((f - 1) mod N) + 1 (no driver: scripts
    off); standing still: the last file."""
    user.frame_start = 1
    if moving:
        user.frame_duration = int(frames)
        user.frame_offset = 0
        user.use_cyclic = True
        user.use_auto_refresh = True
    else:
        user.frame_duration = 1
        user.frame_offset = int(frames) - 1
        user.use_cyclic = False
        user.use_auto_refresh = False


def _fine_geometry(b: _NB, x, y, h, px, py, fine: dict, moving: bool, centre=None):
    """(height, push x, push y) with the big tile's added (the small tile's waves are shorter than the rings: the
    shader draws them). Faded out where the rings get too coarse for its longest wave (``FINE_GEOMETRY``), measured
    from the rings' centre (task 0405: the camera's place; the tile's own coordinates stay the world's)."""
    img = _fine_images(fine)[0]
    L = fine["sizes"][0]
    tex = b.new("GeometryNodeImageTexture", interpolation="Linear", extension="REPEAT")
    tex.inputs["Image"].default_value = img
    b.put(tex.inputs["Vector"], b.comb(b.math("DIVIDE", x, L), b.math("DIVIDE", y, L), 0.0))
    b.put(tex.inputs["Frame"], _fine_frame_gn(b, fine["frames"], moving))
    c = b.sep(tex.outputs["Color"])
    if centre is None:
        centre = _camera_centre(b)[:2]
    r = b.vec("LENGTH", b.comb(b.math("SUBTRACT", x, centre[0]), b.math("SUBTRACT", y, centre[1]), 0.0))
    lc = fine["lam_cut"]
    fade = b.ramp(r, FINE_GEOMETRY[0] * lc, FINE_GEOMETRY[1] * lc, 1.0, 0.0, smooth=True)
    h = b.math("MULTIPLY_ADD", c["Z"], fade, h) if not isinstance(h, float) else b.math("MULTIPLY", c["Z"], fade)
    push = b.math("MULTIPLY", fade, fine["push"])
    px = b.math("MULTIPLY_ADD", c["X"], push, px if px is not None else 0.0)
    py = b.math("MULTIPLY_ADD", c["Y"], push, py if py is not None else 0.0)
    return h, px, py


# ---- the water's material ----------------------------------------------------


def _foam_threshold_socket(b: _NB, bft: float, weather: bool, own_th=None):
    """The white caps' threshold: the weather's ``foam`` channel (a View Layer attribute, so a Weather & time step
    can key it) when Weather & time is on, else the sea state's own (``core/sea.foam_threshold``). An ocean type's
    ``own_th`` (calibrated on its own sea – task 0402) always: a storm keeps its white caps under a calm weather."""
    if own_th is not None:            # an ocean type's caps follow its own sea, Weather & time on or off (0402)
        return float(own_th)
    const = sea_core.foam_threshold(bft)
    if not weather:
        return const
    at = b.new("ShaderNodeAttribute", attribute_type="VIEW_LAYER", attribute_name=weather_core.prop("foam"))
    v = at.outputs["Fac"]
    missing = b.math("COMPARE", v, 0.0, 1e-7)           # no channel (yet): the sea state's own threshold
    return b.math("MULTIPLY_ADD", missing, const, v)


def _water_shader(t: _NT, mat):
    """Deep-water colour, Fresnel reflection of the sky (IOR 1.333), the waves' normals worked out from their
    slopes (no repeat, faded with distance where a wave is smaller than a pixel), small ripples near the camera,
    light through the crests, white caps from ``core/sea.py`` and the wake."""
    b = _NB(t.nt)
    rows = [tuple(r) for r in json.loads(mat.get("fr_waves", "[]"))]
    n_own = int(mat.get("fr_n_own", len(rows)))
    own, swell = rows[:n_own], rows[n_own:]
    bft = float(mat.get("fr_bft", 3.0))
    toward = float(mat.get("fr_toward", sea_core.DEFAULT_TOWARD))
    chop = float(mat.get("fr_chop", 0.0))
    foam_on, weather, wake = bool(mat.get("fr_foam")), bool(mat.get("fr_sea_weather")), bool(mat.get("fr_wake"))
    co = b.new("ShaderNodeTexCoord").outputs["Object"]
    xyz = b.sep(co)
    x, y = xyz["X"], xyz["Y"]
    tv = b.new("ShaderNodeValue")
    tv.name = "fr_time"
    tv.outputs[0].default_value = 0.0
    time = tv.outputs[0]
    fine = json.loads(mat.get("fr_fine", "") or "{}")
    xr, yr = x, y
    if chop or fine:               # task 0401: the waves are read at the rest point the geometry pushed from
        rest = b.sep(b.new("ShaderNodeAttribute", attribute_type="GEOMETRY",
                           attribute_name="fr_rest").outputs["Vector"])
        pushed = b.new("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name="fr_pushed").outputs["Fac"]
        xr = b.math("MULTIPLY_ADD", pushed, b.math("SUBTRACT", rest["X"], x), x)
        yr = b.math("MULTIPLY_ADD", pushed, b.math("SUBTRACT", rest["Y"], y), y)
    P = b.comb(xr, yr, time)
    dist = b.new("ShaderNodeCameraData").outputs["View Distance"]
    work = json.loads(mat.get("fr_vw", "") or "{}")
    # task 0838b: the water behind the vessel – ONE group node (a still vessel: four zeros, the shader leaves it out)
    wk = _wake().call(b, x, y, time, dist, work, float(mat.get("fr_foam_fade", WAKE_FADE))) if wake and foam_on else None
    calm = wk["Calm"] if wk else None

    no_caps = b.ramp(calm, *_wake().CAPS_GONE, 1.0, 0.0, smooth=True) if wk else 1.0

    def lie(share):                   # what the calm lane leaves of something
        return b.math("MULTIPLY_ADD", calm, -share, 1.0)

    def fade(lam):                    # a wave smaller than about a pixel: its slope fades out (no sparkle, no moiré)
        # (one ramp per wave, task 0202: the same nodes whatever the sea, so a new sea state only sets numbers)
        lb = 2.0 ** (round(math.log2(max(lam, 0.05)) * 2) / 2)
        return b.ramp(dist, 150.0 * lb, 400.0 * lb, 1.0, 0.0)

    field = sea_core.foam_field(own, bft, toward) if (foam_on and own) else None
    height, F = None, None
    damp = _wake().damping(own + swell) if wk else [(0, 0.0)] * len(rows)
    sh = _shore().Shade(_NB(_ExtraNodes(t.nt)), json.loads(mat["fr_shore"]), rows) if mat.get("fr_shore") else None       # task 0842b: the surf
    grads, strain = {}, None          # (task 0838b: one sum per group of rows: the calm lane damps the short waves)
    for i, row in enumerate(own + swell):
        a, dx, dy, k, ph = row[:5]
        p = _row_phase(b, P, row)
        c = b.math("COSINE", p)
        f = fade(2 * math.pi / k)
        if sh is not None:
            f = sh.slope(i, f)
        g = b.vec("MULTIPLY", (a * k * dx, a * k * dy, 0.0), b.math("MULTIPLY", c, f))
        grp = damp[i][0]
        grads[grp] = g if grp not in grads else b.vec("ADD", grads[grp], g)
        s = b.math("SINE", p) if (i < n_own or chop) else None
        if i < n_own:
            height = b.acc(height, s, a)
            if field is not None:
                F = b.acc(F, s, field.terms[i].c_sin)
        if chop:                   # the push's strain: -lam a k sin(phase) (dx dx, dx dy, dy dy) (task 0404's sign)
            j = b.vec("MULTIPLY", (-chop * a * k * dx * dx, -chop * a * k * dx * dy, -chop * a * k * dy * dy),
                      b.math("MULTIPLY", s, f))
            strain = j if strain is None else b.vec("ADD", strain, j)
    grad, much = None, dict(damp)
    for grp, g in grads.items():
        g = b.vec("SCALE", g, scale=lie(much[grp])) if wk else g
        grad = g if grad is None else b.vec("ADD", grad, g)
    if wk:                            # her own waves
        g = b.comb(wk["Slope X"], wk["Slope Y"], 0.0)
        grad = g if grad is None else b.vec("ADD", grad, g)
    if field is not None:
        for tm in field.terms[n_own:]:
            F = b.acc(F, b.term(P, tm), tm.c_cos)
    if grad is not None and strain is not None:
        # the drawn surface's normal: the cross product of its two tangents (1 + jxx, jxy, sx) and (jxy, 1 + jyy, sy)
        gs, js = b.sep(grad), b.sep(strain)
        tx = b.comb(b.math("ADD", js["X"], 1.0), js["Y"], gs["X"])
        ty = b.comb(js["Y"], b.math("ADD", js["Z"], 1.0), gs["Y"])
        normal = b.vec("NORMALIZE", b.vec("CROSS_PRODUCT", tx, ty))
    else:
        normal = b.vec("NORMALIZE", b.vec("SUBTRACT", (0.0, 0.0, 1.0), grad)) if grad is not None else None
    if sh is not None and normal is not None:
        normal = sh.normal(normal)
    tile_foam = None
    if fine:
        # task 0404: the short waves are the FFT tiles' (their heights as a bump; the noise ripples are not drawn)
        hd = None
        for img, L in zip(_fine_images(fine), fine["sizes"]):
            tex = b.new("ShaderNodeTexImage", interpolation="Cubic", extension="REPEAT")
            tex.image = img
            fine_user(tex.image_user, fine["frames"], bool(mat.get("fr_moving")))
            b.put(tex.inputs["Vector"], b.comb(b.math("DIVIDE", xr, L), b.math("DIVIDE", yr, L), 0.0))
            fi = b.ramp(dist, FINE_SHADED[0] * L, FINE_SHADED[1] * L, 1.0, 0.0)
            hd = b.acc(hd, b.sep(tex.outputs["Color"])["Z"], fi)
            a = b.math("MULTIPLY", tex.outputs["Alpha"], fi)
            tile_foam = a if tile_foam is None else b.math("MAXIMUM", tile_foam, a)
        bump = b.new("ShaderNodeBump")
        bump.inputs["Distance"].default_value = 1.0
        st = min(float(mat.get("fr_ripples", 1.0)), 1.0)
        b.put(bump.inputs["Strength"], b.math("MULTIPLY", lie(_wake().CALM["tiles"]), st) if wk else st)
        if wk:
            tile_foam = b.math("MULTIPLY", tile_foam, no_caps)
        b.put(bump.inputs["Height"], hd)
    else:
        # small ripples near the camera (shorter than the waves above; Blender noise: only the look, never the foam)
        rip = b.new("ShaderNodeTexNoise", noise_dimensions="4D")
        rip.inputs["Scale"].default_value = 1.3
        rip.inputs["Detail"].default_value = 4.0
        rip.inputs["Roughness"].default_value = 0.6
        b.put(rip.inputs["Vector"], co)
        b.put(rip.inputs["W"], b.math("MULTIPLY", time, 0.45))
        bump = b.new("ShaderNodeBump")
        bump.inputs["Distance"].default_value = 0.06
        st = b.ramp(dist, 25.0, 250.0, RIPPLE * float(mat.get("fr_ripples", 1.0)), 0.0)
        b.put(bump.inputs["Strength"], b.math("MULTIPLY", st, lie(_wake().CALM["ripples"])) if wk else st)
        b.put(bump.inputs["Height"], rip.outputs["Fac"])
    if normal is not None:
        b.put(bump.inputs["Normal"], normal)
    normal = bump.outputs["Normal"]
    # light through the thin top of a crest
    sig = math.sqrt(sum(r[0] ** 2 for r in own) / 2.0) if own else 1.0
    crest = b.ramp(height, 1.0 * sig, 3.0 * sig, 0.0, 0.55, smooth=True) if height is not None else 0.0
    if sh is not None:
        crest = sh.b.math("MULTIPLY", crest, sh.open)
    deep = tuple(mat.get("fr_deep", sea_core.DEEP))          # task 0402: an ocean type's water colour
    glow = tuple(mat.get("fr_scatter", sea_core.SCATTER))
    lit = tuple(d + s for d, s in zip(deep, glow))
    col = _mix_color(t, crest, deep, lit)
    # tasks 0154, 0838c: the propellers' streams (white, the boil's height, the milky water round them)
    wf, hj, hs, wm = _work().water_nodes(b, x, y, time, work, float(mat.get("fr_foam_fade", WAKE_FADE))) \
        if work and foam_on else (None, None, None, None)
    if wk or wm is not None:          # task 0838b: the calm lane's tone, the milky turquoise of the bubbles
        milky, lane = _wake().lane_colours(deep, glow)
        much = wm if not wk else wk["Turquoise"] if wm is None else b.math("MAXIMUM", wk["Turquoise"], wm)
        col = _mix_color(t, much, _mix_color(t, calm, col, lane) if wk else col, milky)
    foam = None
    if F is not None:
        th = _foam_threshold_socket(b, bft, weather, mat.get("fr_foam_th"))
        caps = b.ramp(F, th, b.math("ADD", th, sea_core.EDGE), 0.0, 1.0, smooth=True)
        if wk:
            caps = b.math("MULTIPLY", caps, no_caps)
        if tile_foam is not None:
            # task 0404: white caps from the squeezed water – inside a cap the tiles' foam draws its lace, and near
            # the caps (where the big waves are about to break) the squeezed short waves are white and fade slowly
            near = b.ramp(F, b.math("SUBTRACT", th, FINE_NEAR), b.math("ADD", th, sea_core.EDGE), 0.0, 1.0)
            foam = b.math("MAXIMUM", b.math("MULTIPLY", caps, b.ramp(tile_foam, 0.0, 0.6, 0.55, 1.0)),
                          b.math("MULTIPLY", b.ramp(tile_foam, 0.2, 0.7, 0.0, 1.0), near))
        else:
            n = b.new("ShaderNodeTexNoise", noise_dimensions="4D")
            n.inputs["Scale"].default_value = 0.45
            n.inputs["Detail"].default_value = 6.0
            n.inputs["Roughness"].default_value = 0.65
            b.put(n.inputs["Vector"], co)
            b.put(n.inputs["W"], b.math("MULTIPLY", time, 0.25))
            foam = b.math("MULTIPLY", caps, b.ramp(n.outputs["Fac"], 0.32, 0.68, 0.45, 1.0))
            if mat.get("fr_edge"):       # task 0864a: near the camera a cap is torn foam, not a smooth white oval
                foam = _edge().caps(_NB(_ExtraNodes(t.nt)), caps, foam, co, time, dist)
    if sh is not None:                   # task 0842b: white caps out at sea, breakers on the shore
        surf = sh.foam(co, time)
        foam = surf if foam is None else sh.b.math("MAXIMUM", sh.b.math("MULTIPLY", foam, sh.open), surf)
        col, normal = sh.colour(col, lit), sh.lumpy(normal)
    if mat.get("fr_edge"):               # task 0864a: the lace round what stands in the water
        eb = _NB(_ExtraNodes(t.nt))
        lace = _edge().foam(eb, mat["fr_edge"], x, y, time, height, sig)
        foam = lace if foam is None else eb.math("MAXIMUM", foam, lace)
    if wk:
        foam = wk["White"] if foam is None else b.math("MAXIMUM", foam, wk["White"])
    if wf is not None:
        foam = wf if foam is None else b.math("MAXIMUM", foam, wf)
        bump2 = b.new("ShaderNodeBump")
        bump2.inputs["Distance"].default_value = 1.0
        b.put(bump2.inputs["Strength"], hs)
        b.put(bump2.inputs["Height"], hj)
        b.put(bump2.inputs["Normal"], normal)
        normal = bump2.outputs["Normal"]
    rough = b.ramp(dist, 20.0, 3000.0, *sea_core.ROUGHNESS)
    if wk:
        rough = b.math("MULTIPLY", rough, lie(_wake().CALM["gloss"]))
    if foam is not None:
        col = _mix_color(t, foam, col, sea_core.FOAM if sh is None else sh.white(sea_core.FOAM))
        rough = b.ramp(foam, 0.0, 1.0, rough, 0.6)
    p = _principled(t, col, rough, normal=normal, IOR=1.333)
    if sh is not None:
        p = sh.clear(p, foam)
    return p


def _water_sig(own, swell, bft: float, toward: float, foam: bool, chop: float = 0.0, fine: bool = False) -> str:
    """The kind of nodes the water's shader has for these waves (``_water_shader``): counts of waves, swell rows and
    white-cap terms (with a meander from about Beaufort 7), and whether the crests are pushed (task 0401)."""
    field = sea_core.foam_field(own, bft, toward) if (foam and own) else None
    terms = (len(field.terms), sum(1 for tm in field.terms if tm.m_amp)) if field is not None else (0, 0)
    return f"{len(own)} {len(swell)} {terms[0]} {terms[1]}{' push2' if chop else ''}{' fine' if fine else ''}"


def _spare_water(foam: bool, moving: bool, weather: bool, wake: bool, cut: bool, work: bool, sig: str):
    """A water material no object uses any more (the sea it was made for was just made again) with the same kind of
    nodes: kept and given the new numbers (task 0202), instead of making ~700 nodes again. None: none to spare."""
    want = (foam, moving, weather, wake, cut, work, sig)
    for mat in bpy.data.materials:
        if (mat.get("fr_env") != "water" or mat.users or mat.get(ORDER_KEY) is None
                or mat.get("fr_env_version") != MAT_VERSION or mat.library is not None):
            continue
        has = (bool(mat.get("fr_foam")), bool(mat.get("fr_moving")), bool(mat.get("fr_sea_weather")),
               bool(mat.get("fr_wake")), bool(mat.get("fr_seacut")), bool(mat.get("fr_vw")), mat.get("fr_sig"))
        if has == want:
            return mat
    return None


def _water_material(scene, state: str, foam: bool, moving: bool, wind=None, swell=(), weather: bool = False,
                    wake: bool = False, cut: bool = False, work: dict | None = None, own=None, chop: float = 0.0,
                    spec_key: str = "", spec=None, fine: dict | None = None,
                    foam_fade: float = WAKE_FADE, shore: str = "", edge: str = "") -> bpy.types.Material:
    """``own`` / ``chop`` / ``spec_key`` (task 0401): a Spec's rows, crest push and hash; None = the sea state's.
    ``spec`` (task 0402): its colours, ripples and its own white caps' threshold. ``fine`` (task 0404, ``_fine``): the
    FFT tiles' bake; ``foam_fade``: the sea's Foam fade (s; the wake's foam fades with it)."""
    bft, toward = wind if wind is not None else (sea_core.STATES.get(state, 3.0), sea_core.DEFAULT_TOWARD)
    own = _waves(state, (), (bft, toward)) if own is None else [tuple(float(v) for v in r) for r in own]
    rows = own + [tuple(float(v) for v in w) for w in swell]
    label = f"spec {spec_key}{' p2' if chop else ''}" if spec_key else state.lower()     # p2: task 0404's push sign
    name = (f"{MAT_PREFIX}water {label}{f' b{bft:.1f} d{toward:.0f}' if state == 'WIND' and not spec_key else ''}"
            f"{' foam' if foam else ''}{' moving' if moving else ''}{' weather' if weather else ''}"
            f"{' wake2' if wake else ''}{' swell ' + _rows_hash(swell) if swell else ''}"
            f"{' work ' + _rows_hash(_work().layout_json(work)) if work else ''}{' cut' if cut else ''}{' edge ' + _rows_hash(edge) if edge else ''}"
            f"{' fine ' + fine['key'] if fine else ''}"
            f"{f' fade {foam_fade:.1f}' if abs(foam_fade - WAKE_FADE) > 1e-6 else ''}"
            f"{' shore ' + _rows_hash(shore) if shore else ''}")
    mat = bpy.data.materials.get(name)
    if mat is not None and mat.get("fr_env_version") == MAT_VERSION and _kept("water", mat):
        return mat
    taken = _in_place(bpy.data.materials, name, "water")        # task 0554: the sea's own material, new numbers
    if taken is not None:
        mat = taken
    elif mat is None:
        sig = _water_sig(own, swell, bft, toward, foam, chop, bool(fine)) + (" shore" if shore else "") + (" edge" if edge else "")
        mat = _spare_water(foam, moving, weather, wake, cut, bool(work), sig)
        if mat is not None:
            mat.name = name
        else:
            mat = bpy.data.materials.new(name)
    mat["fr_sea_state"] = state
    mat["fr_foam"] = foam
    mat["fr_bft"] = float(bft)
    mat["fr_toward"] = float(toward)
    mat["fr_sea_weather"] = bool(weather)
    mat["fr_wake"] = bool(wake)
    mat["fr_vw"] = _work().layout_json(work) if work else ""
    mat["fr_waves"] = json.dumps([[round(float(v), 7) for v in r] for r in rows])
    mat["fr_n_own"] = len(own)
    mat["fr_chop"] = float(chop)
    mat["fr_moving"] = bool(moving)
    mat["fr_sig"] = (_water_sig(own, swell, bft, toward, foam, chop, bool(fine)) + (" shore" if shore else "")
                     + (" edge" if edge else ""))
    if edge:
        mat["fr_edge"] = edge                                   # task 0864a
    elif "fr_edge" in mat:
        del mat["fr_edge"]
    if shore:
        mat["fr_shore"] = shore                                 # task 0842b
    elif "fr_shore" in mat:
        del mat["fr_shore"]
    mat["fr_fine"] = json.dumps(fine) if fine else ""           # task 0404
    mat["fr_foam_fade"] = float(foam_fade)
    for k in ("fr_deep", "fr_scatter", "fr_ripples", "fr_foam_th"):      # task 0402: an ocean type's look
        if k in mat:
            del mat[k]
    if spec is not None:
        if spec.colours is not None:
            mat["fr_deep"], mat["fr_scatter"] = [list(c) for c in spec.colours]
        mat["fr_ripples"] = float(spec.ripples)
        if foam:
            from ..core import sea_types
            mat["fr_foam_th"] = float(sea_types.foam_threshold(spec, own))
    try:
        mat.use_nodes = True
    except Exception:
        pass

    def build(nt):
        _make("water", mat, nt)
        if cut:                                    # task 0081: see-through inside the cut-away box
            _add_box_cut(mat, from_below=True, nt=nt)
    underwater.detach(mat)                         # task 0841: its look from inside is put back by underwater.sync
    ship_flood.detach(mat)                         # task 0890f: the water over a big ship's deck (put back by its sync)
    wading_look.detach(mat)                        # task 0874: the foam round machines (put back with the next picture)
    mat["fr_replayed"] = _build_tree(mat, mat.node_tree, build)
    mat["fr_env_version"] = MAT_VERSION
    mat["fr_env"] = "water"
    node = mat.node_tree.nodes.get("fr_time")
    if node is not None:
        if moving:
            _time_driver(node.outputs[0], "default_value", scene, 1.0)
        else:
            node.outputs[0].default_value = 0.0
    return mat


# ---- hull foam ---------------------------------------------------------------


def _convex_hull(pts: np.ndarray) -> np.ndarray:
    """Corners of the convex hull of 2D points, anticlockwise (Andrew's monotone chain)."""
    pts = np.unique(np.round(pts, 2), axis=0)
    if len(pts) < 3:
        return pts
    order = np.lexsort((pts[:, 1], pts[:, 0]))
    p = pts[order]

    def half(seq):
        out = []
        for q in seq:
            while len(out) >= 2 and ((out[-1][0] - out[-2][0]) * (q[1] - out[-2][1])
                                     - (out[-1][1] - out[-2][1]) * (q[0] - out[-2][0])) <= 0:
                out.pop()
            out.append(tuple(q))
        return out
    lower, upper = half(p), half(p[::-1])
    return np.array(lower[:-1] + upper[:-1], float)


def _resample(poly: np.ndarray, step: float = 1.0) -> np.ndarray:
    """A closed polygon with points about ``step`` apart."""
    closed = np.vstack([poly, poly[:1]])
    seg = np.linalg.norm(np.diff(closed, axis=0), axis=1)
    total = float(seg.sum())
    if total <= 1e-6:
        return poly
    n = max(16, int(total / step))
    s = np.concatenate([[0.0], np.cumsum(seg)])
    u = np.linspace(0.0, total, n, endpoint=False)
    return np.stack([np.interp(u, s, closed[:, 0]), np.interp(u, s, closed[:, 1])], axis=1)


WL_KEY, WL = "fr_wl_key", "fr_wl"     # task 0554: the kept waterline (on the surroundings' root) and what it was for
WL_N = "fr_wl_n"                       # task 0578: the number of points of each kept outline (the first = the main hull)
WL_RULE = 2                            # task 0578: one outline per floating model (1 = one hull round all, before)
FOAM_GAP = 5.0                         # m: parts of one model whose waterlines lie closer than this float as one hull
PILE_DEPTH = 1.5                       # a group of parts reaching deeper under the water than this x its own width: fixed
HULL_MAX = 500.0                       # m: no hull is longer (the largest ships ~460 m); a larger outline gets no foam


def _waterline_key(scene, s, kind: str, root, level: float) -> str:
    """What the open sea's waterline depends on (task 0554): the models (names, their size stamp, their own place –
    ``matrix_basis``, so vessel motion does not count), every joint's value, the frame, the number of objects (an
    import or a removed part), the surroundings' place and the water level. Not the sea's own numbers: the waterline
    is measured on a still sea, so Hs, Tp, the ocean type or the swell never change it. Task 0578: the models the user
    marked Still (vessel motion) count too – they get no hull foam. Task 0702: and every part's own place and whether it
    renders (``_parts_stamp``) – a part moved inside a model or a model hidden measures the waterline again."""
    from . import joints, panel_cache, vessel_motion
    roots = []
    for r in panel_cache.model_roots(scene):
        try:
            roots.append([r.name, str(r.get("fr_stats", "")), r.parent.name if r.parent else "",
                          [round(float(v), 4) for row in r.matrix_basis for v in row]])
        except ReferenceError:
            return ""
    vals = []
    for j in scene.fresing.joints:
        try:
            vals.append(round(float(joints.get_value(j)), 5))
        except Exception:
            vals.append(None)
    try:
        still = sorted([m.uid, m.mode] for m in vessel_motion.settings(scene).still)
        still += [["float", it.uid] for it in scene.fresing.floating.items if it.uid]         # task 0840b
        still += [["wades", n] for n in sorted(wading.names(scene))]                          # task 0874
    except Exception:
        still = []
    return json.dumps({"kind": kind, "level": round(float(level), 4), "frame": int(scene.frame_current),
                       "at": [round(float(v), 4) for v in root.location], "objects": _model_object_count(),
                       "roots": roots, "joints": vals, "still": still, "rule": WL_RULE,
                       "parts": _parts_stamp(scene)}, sort_keys=True)


def _parts_stamp(scene) -> str:
    """Task 0702 (review 0666 C 6): a hash of what the waterline's measure reads of each part – its own place
    (``matrix_basis``: vessel motion and the joints move parts through their parents, and the joints' values are in the
    key), whether it renders and whether it was removed in clean-up. Read with ``foreach_get``: ~25 ms at 25,000
    objects, where measuring the waterline again took 2 s."""
    import hashlib

    from . import build
    objs = scene.objects
    n = len(objs)
    mb = np.empty(n * 16, np.float32)
    objs.foreach_get("matrix_basis", mb)
    hide = np.empty(n, bool)
    objs.foreach_get("hide_render", hide)
    part = np.fromiter((o.get(build.PROP_KIND) == "part" and not o.get(build.PROP_EXCLUDED) for o in objs), bool, n)
    places = np.round(mb.reshape(n, 16)[part], 4) + 0.0          # (+ 0.0: no -0.0 beside 0.0)
    return hashlib.md5(places.tobytes() + hide[part].tobytes() + np.packbits(part).tobytes()).hexdigest()


def _model_object_count() -> int:
    """The file's objects less the surroundings' own (made and removed with the sea) – cheap at any size."""
    col = bpy.data.collections.get(COLLECTION)
    return len(bpy.data.objects) - (len(col.objects) if col is not None else 0)


def _waterline(scene, s, kind: str, root, level: float):
    """The outline (x, y in the surroundings' frame, anticlockwise) where the hull meets the water: the Vessel
    deck's hull, or on the open sea the main floating model's hull (the largest of :func:`_waterlines`). None:
    nothing floats on the water. The wake, the bow spray, the bow's direction and the vessel's work read this one."""
    rings = _waterlines(scene, s, kind, root, level)
    return rings[0] if rings else None


def _waterlines(scene, s, kind: str, root, level: float) -> list:
    """Every floating model's outline (task 0578), the main hull first; the hull foam goes round each.

    Task 0554: the open sea's outlines are kept on the surroundings' root (``WL`` + ``WL_N``, with ``WL_KEY`` =
    :func:`_waterline_key`): typing a sea's Hs or Tp read every part's box and the points of those near the water again
    – 1.6 / 2.1 / 7.2 s at 11k / 25k / 100k parts (task 0552) – for the same outline."""
    if kind != "SEA":
        return _measure_waterlines(scene, s, kind, root, level)
    key = _waterline_key(scene, s, kind, root, level)
    if key and root.get(WL_KEY) == key and WL in root:
        flat = np.asarray(root[WL], float).reshape(-1, 2)
        counts = [int(n) for n in root.get(WL_N, [len(flat)] if len(flat) else [])]
        if sum(counts) == len(flat):
            out, at = [], 0
            for n in counts:
                out.append(flat[at:at + n].copy())
                at += n
            return out
    out = _measure_waterlines(scene, s, kind, root, level)
    if key:
        from . import idprops
        idprops.store_array(root, WL, np.concatenate([r.ravel() for r in out]) if out else np.zeros(0))
        idprops.store_array(root, WL_N, np.array([len(r) for r in out], np.int32))
        root[WL_KEY] = key
    return out


def _still_names(scene) -> set:
    """Objects that keep their place in the world while the vessel moves (vessel motion's Still marks, with
    everything under them in the CAD structure): they do not float."""
    from . import floaters, vessel_motion
    try:
        marks = floaters.names(scene) | wading.names(scene)        # task 0874: what drives through the sea; task 0840b: what floats by itself has its own ring of foam
        if len(vessel_motion.settings(scene).still):
            marks |= {n for n, mode in vessel_motion.marked(scene).items() if mode == "STILL"}
    except Exception:
        return set()
    return marks


def _is_still(ob, still: set, memo: dict) -> bool:
    from . import build
    chain, p, found = [], ob, False
    while p is not None:
        if p.name in memo:
            found = memo[p.name]
            break
        chain.append(p.name)
        if p.name in still:
            found = True
            break
        p = build.logical_parent(p)
    for n in chain:
        memo[n] = found
    return found


def _measure_waterlines(scene, s, kind: str, root, level: float) -> list:
    """The outlines where floating models meet the water, the largest first (x, y in the surroundings' frame,
    anticlockwise). Task 0578: on the open sea the points of every part within 0.6 m of the still water are grouped
    per model, and within a model into groups of parts whose waterlines lie within ``FOAM_GAP`` of each other (a
    part's own points always stay together: a hull side drawn as one long face). A group is left out when it does not
    float: scenery (``build.PROP_SCENERY``, the demo's wind park), a model or subassembly marked Still in vessel
    motion, a group whose widest part reaches deeper under the water than ``PILE_DEPTH`` x its own width (a monopile,
    a jacket's leg, a wire going down) or one longer than ``HULL_MAX``. Each group left gets its own convex hull."""
    if kind == "DECK":
        mn, mx = np.array(root["fr_min"]), np.array(root["fr_max"])
        lay = S.build("DECK", tuple(float(v) for v in np.maximum(mx - mn, 0.05)), s.env_detail, s.water_level,
                      look=s.env_look, ship=_ship().current(s))
        if lay.ship is not None:                       # task 0638: the real hull's own waterline
            return [np.array(lay.ship.outline(), float)]
        box = next((bx for bx in lay.parts.get("structure", []) if isinstance(bx, S.Box) and bx.mat == "hull"), None)
        if box is None:
            return []
        hx, hy = box.sx / 2, box.sy / 2
        return [np.array([(box.x - hx, -hy), (box.x + hx, -hy), (box.x + hx, hy), (box.x - hx, hy)], float)]
    if kind != "SEA":
        return []
    from . import build
    STATS["waterline reads"] += 1
    still, still_memo, root_memo = _still_names(scene), {}, {}
    with _vessel().at_rest(scene):
        try:
            bpy.context.view_layer.update()
        except Exception:
            pass
        water = float(root.location.z) + level
        z0, z1 = water - 0.6, water + 0.6
        found, cache = [], {}                   # found: (model key, points xy, depth under the water)
        for ob in build.iter_parts(scene):
            if ob.get(build.PROP_EXCLUDED) or ob.hide_render or ob.data is None:
                continue
            mw = np.array(ob.matrix_world)
            bb = np.array([list(c) + [1.0] for c in ob.bound_box]) @ mw.T
            if bb[:, 2].max() < z0 or bb[:, 2].min() > z1:
                continue
            if ob.get(build.PROP_SCENERY) or (still and _is_still(ob, still, still_memo)):
                continue
            model = build.model_root_of(ob, root_memo)
            if model is not None and model.get(build.PROP_SCENERY):
                continue
            got = cache.get(ob.data.name)
            if got is None:
                me = ob.data
                co = np.empty(len(me.vertices) * 3, np.float32)
                me.vertices.foreach_get("co", co)
                ed = np.empty(len(me.edges) * 2, np.int32)
                me.edges.foreach_get("vertices", ed)
                got = cache[me.name] = (co.reshape(-1, 3).astype(float), ed.reshape(-1, 2))
            co, ed = got
            w = co @ mw[:3, :3].T + mw[:3, 3]
            near = w[(w[:, 2] >= z0) & (w[:, 2] <= z1)]
            pts = [near[:, :2]] if len(near) else []
            # where edges cross the water (a hull side drawn as one tall face has no point near it)
            za, zb = w[ed[:, 0], 2], w[ed[:, 1], 2]
            cross = (za - water) * (zb - water) < 0.0
            if np.any(cross):
                a, b = w[ed[cross, 0]], w[ed[cross, 1]]
                f = ((water - a[:, 2]) / (b[:, 2] - a[:, 2]))[:, None]
                pts.append((a + (b - a) * f)[:, :2])
            if pts:
                found.append((model.name if model is not None else "", np.concatenate(pts),
                              water - float(bb[:, 2].min())))
    if not found:
        return []
    at = np.array(root.location)[:2]
    return _floating_hulls([(m, p - at, d) for m, p, d in found])


def _floating_hulls(found: list) -> list:
    """``found``: (model, points xy, depth under the water) per part. The convex hulls of the floating groups, the
    largest first (see :func:`_measure_waterlines`)."""
    n = len(found)
    up = list(range(n))

    def top(i):
        while up[i] != i:
            up[i] = up[up[i]]
            i = up[i]
        return i

    models = {m: k for k, m in enumerate(sorted({f[0] for f in found}))}
    rows = np.concatenate([np.column_stack([np.full(len(p), models[m]), np.floor(p / FOAM_GAP), np.full(len(p), i)])
                           for i, (m, p, _d) in enumerate(found)]).astype(np.int64)
    cells: dict = {}
    for m, cx, cy, i in np.unique(rows, axis=0).tolist():
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                j = cells.get((m, cx + dx, cy + dy))
                if j is not None:
                    a, b = top(i), top(j)
                    if a != b:
                        up[a] = b
        cells.setdefault((m, cx, cy), i)
    groups: dict = {}
    for i in range(n):
        groups.setdefault(top(i), []).append(i)
    span = [float(max(np.ptp(f[1][:, 0]), np.ptp(f[1][:, 1]))) for f in found]
    out = []
    for members in groups.values():
        # the widest part of the group (by its own waterline) says whether it floats or stands on the seabed
        wide = max(members, key=lambda i: span[i])
        if found[wide][2] > PILE_DEPTH * max(span[wide], 0.3):
            continue
        pts = np.concatenate([found[i][1] for i in members])
        if max(np.ptp(pts[:, 0]), np.ptp(pts[:, 1])) > HULL_MAX:
            continue
        hull = _convex_hull(pts)
        if len(hull) < 3 or np.ptp(hull[:, 0]) < 0.3 or np.ptp(hull[:, 1]) < 0.3:
            continue
        x, y = hull[:, 0], hull[:, 1]
        out.append((float(0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))), hull))
    out.sort(key=lambda a: -a[0])
    return [h for _a, h in out]


def _hull_foam_mesh(name: str, outline, width: float, bow_sign: float = -1.0) -> bpy.types.Mesh:
    """A strip round the waterline from 0.8 m inside the hull out to 1.8 x the foam's reach, with the point
    attribute ``fr_d`` = distance from the hull / the reach there (wider at the bow and the stern). ``outline``: one
    outline, or a list of them (task 0578: one strip round each floating model, in one mesh)."""
    verts, faces, d, u = _hull_foam_rings(outline, width, bow_sign)
    m = _Mesh()
    m._add(verts, faces, 0, smooth=True)
    me = m.to_mesh(name)
    at = me.attributes.new("fr_d", "FLOAT", "POINT")
    at.data.foreach_set("value", d)
    # task 0154: along the hull, 0 at the stern … 1 at the bow (the bow wave)
    at = me.attributes.new("fr_u", "FLOAT", "POINT")
    at.data.foreach_set("value", u)
    return me


def _hull_foam_points(me, outline, width: float, bow_sign: float) -> bool:
    """Task 0554: the hull foam strip's points (and ``fr_u``) set in its own mesh for a new foam reach; False when the
    strip needs another number of points (then a new mesh is made)."""
    verts, _faces, _d, u = _hull_foam_rings(outline, width, bow_sign)
    at = me.attributes.get("fr_u")
    if len(me.vertices) != len(verts) or at is None or me.attributes.get("fr_d") is None:
        return False
    co = np.empty(len(verts) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    new = np.asarray(verts, np.float32).ravel()
    if not np.array_equal(co, new):
        me.vertices.foreach_set("co", new)
        me.update()
    old = np.empty(len(u), np.float32)
    at.data.foreach_get("value", old)
    if not np.array_equal(old, u):
        at.data.foreach_set("value", u)
        me.update()
    return True


def _hull_foam_rings(outlines, width: float, bow_sign: float = -1.0) -> tuple:
    """:func:`_hull_foam_arrays` of each outline (one array, or a list of them), joined into one strip mesh's arrays;
    one outline gives exactly its own arrays."""
    if isinstance(outlines, np.ndarray):
        outlines = [outlines]
    parts = [_hull_foam_arrays(o, width, bow_sign) for o in outlines]
    if len(parts) == 1:
        return parts[0]
    verts, faces, at = [], [], 0
    for v, f, _d, _u in parts:
        verts.append(v)
        faces.append(f + at)
        at += len(v)
    return (np.concatenate(verts), np.concatenate(faces), np.concatenate([p[2] for p in parts]),
            np.concatenate([p[3] for p in parts]))


FAN = math.radians(15.0)            # the hull foam strip turns round a hull's corner in steps of at most this


def _fan(ring: np.ndarray, out: np.ndarray) -> tuple:
    """(ring, outward directions) with points added where the direction turns by more than ``FAN`` from one point to the
    next (task 0838b): at a stern's corners the strip's outer points stood 10 m apart, too far to follow the waves – the
    water came through the foam with a hard, ragged edge. By the angle alone: the same count at every speed."""
    nxt = np.roll(out, -1, axis=0)
    turn = np.arctan2(out[:, 0] * nxt[:, 1] - out[:, 1] * nxt[:, 0], np.sum(out * nxt, axis=1))
    parts = np.maximum(np.ceil(np.abs(turn) / FAN - 1e-6), 1.0).astype(int)
    if parts.max() == 1:
        return ring, out
    i = np.repeat(np.arange(len(ring)), parts)
    f = (np.arange(len(i)) - np.repeat(np.cumsum(parts) - parts, parts)) / parts[i]
    a = f * turn[i]
    c, s = np.cos(a), np.sin(a)
    return (ring[i] + (np.roll(ring, -1, axis=0)[i] - ring[i]) * f[:, None],
            np.column_stack([out[i, 0] * c - out[i, 1] * s, out[i, 0] * s + out[i, 1] * c]))


def _long_axis(outline: np.ndarray) -> np.ndarray:
    """Which way a hull lies (a unit vector, x >= 0): the long axis of the area its waterline encloses, or – a hull about as
    wide as long – the side of the smallest rectangle round it. Within half a degree of x: x itself, so a hull that
    lies along it keeps its numbers to the bit."""
    p = np.asarray(outline, float) - np.mean(outline, axis=0)
    q = np.roll(p, -1, axis=0)
    k = p[:, 0] * q[:, 1] - q[:, 0] * p[:, 1]
    area = k.sum() / 2.0
    if abs(area) < 1e-6:
        return np.array([1.0, 0.0])
    c = ((p + q) * k[:, None]).sum(axis=0) / (6.0 * area)
    xx, yy = (((p * p + p * q + q * q) * k[:, None]).sum(axis=0) / 12.0) / area - c * c
    xy = ((p[:, 0] * q[:, 1] + 2 * p[:, 0] * p[:, 1] + 2 * q[:, 0] * q[:, 1] + q[:, 0] * p[:, 1]) * k).sum() / 24.0 / area - c[0] * c[1]
    split = math.hypot(xx - yy, 2.0 * xy)
    a = 0.5 * math.atan2(2.0 * xy, xx - yy)
    if split < 0.12 * (xx + yy):
        hull = _convex_hull(p)
        edges = np.roll(hull, -1, axis=0) - hull
        turn = np.mod(np.arctan2(edges[:, 1], edges[:, 0]), math.pi / 2)
        turn = np.concatenate([[0.0], np.where(turn > math.pi / 4, turn - math.pi / 2, turn)])
        co, si = np.cos(turn)[:, None], np.sin(turn)[:, None]
        box = np.ptp(p[None, :, 0] * co + p[None, :, 1] * si, axis=1) * np.ptp(p[None, :, 1] * co - p[None, :, 0] * si, axis=1)
        a = float(turn[np.argmin(np.where(np.arange(len(turn)) == 0, 0.999, 1.0) * box)])
    if abs(math.sin(a)) < math.sin(math.radians(0.5)) and math.cos(a) > 0.0:
        return np.array([1.0, 0.0])
    out = np.array([math.cos(a), math.sin(a)])
    return out if out[0] >= 0.0 else -out


def _hull_foam_arrays(outline: np.ndarray, width: float, bow_sign: float = -1.0) -> tuple:
    """(points, quads, ``fr_d``, ``fr_u``) of the hull foam strip (``_hull_foam_mesh``)."""
    ax = _long_axis(outline)                                        # task 0838c: along the hull, however she lies
    along = outline @ ax if ax[1] else outline[:, 0]
    length, beam = float(np.ptp(along)), float(np.ptp(outline @ (-ax[1], ax[0]) if ax[1] else outline[:, 1]))
    width = width * sea_core.hull_foam_share(length, beam)          # task 0804: each hull's own size (the shader only
    ring = _resample(outline, min(1.0, max(length, beam) / 40.0))   # reads the share of the reach, the same for all)
    n = len(ring)
    nxt, prv = np.roll(ring, -1, axis=0), np.roll(ring, 1, axis=0)
    tang = nxt - prv
    out = np.stack([tang[:, 1], -tang[:, 0]], axis=1)              # anticlockwise: the right of the way is out
    out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)
    ring, out = _fan(ring, out)
    n = len(ring)
    along = ring @ ax if ax[1] else ring[:, 0]
    cx = (along.min() + along.max()) / 2
    half = max((along.max() - along.min()) / 2, 1.0)
    end = np.abs(along - cx) / half
    reach = width * (0.75 + 0.7 * end ** 6)
    rows = np.array([-0.8, -0.3, 0.0, 0.15, 0.32, 0.5, 0.7, 0.95, 1.25, 1.55, 1.8])
    verts, dvals = [], []
    for r in rows:
        off = np.where(r < 0, r, r * reach)
        verts.append(np.column_stack([ring + out * off[:, None], np.zeros(n)]))
        dvals.append(np.where(r < 0, r, r) * np.ones(n))
    verts = np.concatenate(verts)
    i = np.arange(n)
    faces = np.concatenate([np.stack([j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i],
                                     axis=1) for j in range(len(rows) - 1)])
    u = np.clip((along - cx) / half * bow_sign * 0.5 + 0.5, 0.0, 1.0)
    return (verts, faces, np.concatenate(dvals).astype(np.float32), np.tile(u, len(rows)).astype(np.float32))


def _hull_foam_material(cut: bool = False) -> bpy.types.Material:
    """White foam where ``fr_d`` is small, broken up and moving; see-through elsewhere (and inside the cut-away box
    with ``cut``, task 0081)."""
    name = MAT_PREFIX + "hull foam" + (" cut" if cut else "")
    mat = bpy.data.materials.get(name)
    if mat is not None and mat.get("fr_env_version") == MAT_VERSION and mat.get("fr_foam_v") == HULL_FOAM_V:
        return mat
    if mat is None:
        mat = bpy.data.materials.new(name)
    try:
        mat.use_nodes = True
    except Exception:
        pass
    t = _NT(mat)
    b = _NB(t.nt)
    tv = b.new("ShaderNodeValue")
    tv.name = "fr_time"
    co = b.new("ShaderNodeTexCoord").outputs["Object"]
    d = b.new("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name="fr_d").outputs["Fac"]
    edge = b.new("ShaderNodeTexNoise", noise_dimensions="4D")
    edge.inputs["Scale"].default_value = 0.28
    edge.inputs["Detail"].default_value = 3.0
    b.put(edge.inputs["Vector"], co)
    b.put(edge.inputs["W"], b.math("MULTIPLY", tv.outputs[0], 0.35))
    reach = b.math("MULTIPLY_ADD", b.math("SUBTRACT", edge.outputs["Fac"], 0.5), 0.9, d)
    lace = b.new("ShaderNodeTexNoise", noise_dimensions="4D")
    lace.inputs["Scale"].default_value = HULL_FOAM["lace"][0]
    lace.inputs["Detail"].default_value = 6.0
    lace.inputs["Roughness"].default_value = HULL_FOAM["lace"][1]
    b.put(lace.inputs["Vector"], co)
    b.put(lace.inputs["W"], b.math("MULTIPLY", tv.outputs[0], 0.6))
    k = b.new("ShaderNodeAttribute", attribute_type="OBJECT", attribute_name="fr_foam_k").outputs["Fac"]
    # task 0154: the bow wave and the wash along the sides grow with the speed (a channel); the strip was made for the
    # fastest speed (fr_foam_w), the foam reaches as far as the speed now makes it
    u = b.new("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name="fr_u").outputs["Fac"]
    k, more = _work().hull_nodes(b, u, k)
    w0 = b.new("ShaderNodeAttribute", attribute_type="OBJECT", attribute_name="fr_foam_w0").outputs["Fac"]
    wb = b.new("ShaderNodeAttribute", attribute_type="OBJECT", attribute_name="fr_foam_w").outputs["Fac"]
    w_now = b.math("MULTIPLY_ADD", _work().speed_socket(b), 0.35, w0)
    scale = b.math("DIVIDE", wb, b.math("MAXIMUM", b.math("MULTIPLY", w_now, more), 0.1))
    has = b.math("GREATER_THAN", wb, 0.0)                     # (a strip without the numbers: as before)
    reach = b.math("MULTIPLY", reach, b.math("MULTIPLY_ADD", has, b.math("SUBTRACT", scale, 1.0), 1.0))
    # task 0838c: solid white with holes that open towards its edge (never a see-through grey), as foam lies on water
    H = HULL_FOAM
    have = b.math("MULTIPLY", b.ramp(b.math("MULTIPLY", reach, H["narrow"]), 0.0, 1.15, 1.0, 0.0), k)
    level = b.ramp(have, 0.0, H["full"], *H["holes"])
    alpha = b.math("MULTIPLY", b.ramp(lace.outputs["Fac"], b.math("SUBTRACT", level, H["edge"][0]),
                                      b.math("ADD", level, H["edge"][1]), 0.0, 1.0), b.ramp(have, 0.0, 0.35, 0.0, 1.0))
    # task 0838d: a boat that planes has no belt of foam (driven; not there on any other: 0)
    off = b.new("ShaderNodeAttribute", attribute_type="OBJECT", attribute_name="fr_foam_off").outputs["Fac"]
    alpha = b.math("MULTIPLY", alpha, b.math("SUBTRACT", 1.0, off))
    foam = _principled(t, sea_core.FOAM, 0.6)
    clear = t.node("ShaderNodeBsdfTransparent")
    mix = t.node("ShaderNodeMixShader", Fac=alpha)
    t.link(clear.outputs[0], mix.inputs[1])
    t.link(foam, mix.inputs[2])
    out = t.node("ShaderNodeOutputMaterial")
    t.link(mix.outputs[0], out.inputs["Surface"])
    if cut:
        _add_box_cut(mat)
    mat["fr_env_version"] = MAT_VERSION
    mat["fr_foam_v"] = HULL_FOAM_V
    mat["fr_env"] = "hull_foam"
    return mat


RAY_FROM = 500.0                   # m above the still water a hull foam point looks down at a pushed sea from


def _hull_foam_group(name: str, sea_ob, rows, moving: bool, near: float, chop: float = 0.0) -> bpy.types.NodeTree:
    """Geometry nodes of the hull foam: each point of the strip goes onto the water (the sea's own waves), wherever
    vessel motion has carried the strip; z in the sea's frame = the waves' height + HULL_FOAM_LIFT."""
    ng = bpy.data.node_groups.get(name)
    if ng is not None and not _kept("hull_foam", ng):
        ng = None
    if ng is None:
        ng = _in_place(bpy.data.node_groups, name, "hull_foam")       # task 0554
    if ng is None or ng.get("fr_env") != "hull_foam" or ng.library is not None:
        ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
        ng["fr_env"] = "hull_foam"
        ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    # task 0202: the group is kept (its nodes get the new numbers) instead of made again at every new sea
    _build_tree(ng, ng, lambda nt: _hull_foam_nodes(nt, sea_ob, rows, moving, near, chop))
    return ng


def _hull_foam_nodes(nt, sea_ob, rows, moving: bool, near: float, chop: float = 0.0) -> None:
    b = _NB(nt)
    gin, gout = b.new("NodeGroupInput"), b.new("NodeGroupOutput")
    me = b.new("GeometryNodeSelfObject")
    own = b.new("GeometryNodeObjectInfo", transform_space="ORIGINAL")
    b.put(own.inputs["Object"], me.outputs[0])
    sea_info = b.new("GeometryNodeObjectInfo", transform_space="ORIGINAL")
    sea_info.inputs["Object"].default_value = sea_ob
    inv_sea = b.new("FunctionNodeInvertMatrix")
    b.put(inv_sea.inputs[0], sea_info.outputs["Transform"])
    inv_own = b.new("FunctionNodeInvertMatrix")
    b.put(inv_own.inputs[0], own.outputs["Transform"])
    to_sea = b.new("FunctionNodeMatrixMultiply")
    b.put(to_sea.inputs[0], inv_sea.outputs["Matrix"])
    b.put(to_sea.inputs[1], own.outputs["Transform"])
    back = b.new("FunctionNodeMatrixMultiply")
    b.put(back.inputs[0], inv_own.outputs["Matrix"])
    b.put(back.inputs[1], sea_info.outputs["Transform"])
    p_sea = b.new("FunctionNodeTransformPoint")
    b.put(p_sea.inputs["Vector"], b.new("GeometryNodeInputPosition").outputs[0])
    b.put(p_sea.inputs["Transform"], to_sea.outputs[0])
    xyz = b.sep(p_sea.outputs[0])
    foam = gin.outputs[0]
    if chop:
        # task 0401: with the crest push the water under a foam point is read from the sea's own drawn mesh, by a ray
        # straight down – exactly what is drawn there. Writing the waves out per foam point (three steps to its rest
        # point and its height) cost 0.23 s a frame on the demo's 119,000 foam points (round the ship and every
        # turbine), the ray 0.1 s; two steps still missed by 17 cm in a storm, a box grid cannot cover a wind park.
        ray = b.new("GeometryNodeRaycast")
        b.put(ray.inputs["Target Geometry"], sea_info.outputs["Geometry"])
        b.put(ray.inputs["Source Position"], b.comb(xyz["X"], xyz["Y"], RAY_FROM))
        b.put(ray.inputs["Ray Direction"], (0.0, 0.0, -1.0))
        b.put(ray.inputs["Ray Length"], 2.0 * RAY_FROM)
        h = b.math("MULTIPLY", b.sep(ray.outputs["Hit Position"])["Z"], ray.outputs["Is Hit"])
    else:                          # (task 0405: the waves' fades from the camera's place in the sea's frame)
        h = _height_sum(b, xyz["X"], xyz["Y"], _scene_seconds(b, moving), rows, near,
                        centre=_camera_centre(b, inv_sea.outputs["Matrix"], near=near)[:2])
    on_water = b.comb(xyz["X"], xyz["Y"], b.math("ADD", h, HULL_FOAM_LIFT) if not isinstance(h, float)
                      else HULL_FOAM_LIFT)
    p_own = b.new("FunctionNodeTransformPoint")
    b.put(p_own.inputs["Vector"], on_water)
    b.put(p_own.inputs["Transform"], back.outputs[0])
    setp = b.new("GeometryNodeSetPosition")
    b.put(setp.inputs["Geometry"], foam)
    b.put(setp.inputs["Position"], p_own.outputs[0])
    b.put(gout.inputs[0], setp.outputs[0])


def _build_hull_foam(scene, s, col, root, sea_ob, outline, bft: float, rows, near: float, detailed: bool,
                     cut: bool = False, chop: float = 0.0, into=None, rings=None):
    """``into`` (task 0554): the hull foam object, given the new numbers in place. ``rings`` (task 0578): every
    floating model's outline, ``outline`` (the main hull) first; None = only ``outline``."""
    width = sea_core.hull_foam_width(bft, _max_speed(s))
    bow = -float(stern_side(s, outline))
    mat = _hull_foam_material(cut)
    outline = rings if rings else outline
    if into is not None and into.type == "MESH" and into.data is not None \
            and _hull_foam_points(into.data, outline, width, bow):
        ob = into
        if len(ob.data.materials) != 1 or ob.data.materials[0] != mat:
            ob.data.materials.clear()
            ob.data.materials.append(mat)
    else:
        me = _hull_foam_mesh("FR Sea: hull foam", outline, width, bow_sign=bow)
        me.materials.append(mat)
        if into is not None:
            into.data = me
            ob = into
        else:
            ob = _new_object("FR Sea: hull foam", me, "hull_foam", col, root)
    ob["fr_foam_k"] = sea_core.hull_foam_strength(bft, 0.0)    # task 0154: the speed's share is a channel
    if _edge().wanted(s):
        ob["fr_foam_k"] = 0.0                                   # task 0864a: the lace takes a still hull's place
    ob["fr_foam_w"] = float(width)
    ob["fr_foam_w0"] = float(sea_core.hull_foam_width(bft, 0.0))
    if tuple(ob.location) != tuple(sea_ob.location):
        ob.location = sea_ob.location
    for attr in ("visible_diffuse", "visible_shadow", "visible_transmission"):
        _set(ob, attr, False)
    _drive_time(mat, scene, bool(s.sea_moving))
    mod = ob.modifiers.get("On the water") if into is not None else None
    if mod is None:
        mod = ob.modifiers.new("On the water", "NODES")
    rows = rows if detailed else []
    chop = chop if detailed else 0.0
    # (one group per kind of nodes, task 0202: a new sea state finds the one it had and only sets its numbers)
    ng = _hull_foam_group(f"{WAVES_GROUP} hull foam {_height_sig(rows, near)}{' push' if chop else ' cam2'}",
                          sea_ob, rows, bool(s.sea_moving), near, chop)
    if mod.node_group != ng:
        mod.node_group = ng
    from . import vessel_sail
    vessel_sail.foam_follows(scene, ob)                       # task 0843c: a vessel that sails takes hers along
    return ob


def _drive_time(mat, scene, moving: bool) -> None:
    node = mat.node_tree.nodes.get("fr_time")
    if node is None:
        return
    if moving:
        _time_driver(node.outputs[0], "default_value", scene, 1.0)
    else:
        ad = mat.node_tree.animation_data
        if ad is not None and ad.drivers.find(node.outputs[0].path_from_id("default_value")) is not None:
            try:
                node.outputs[0].driver_remove("default_value")
            except Exception:
                pass
        if node.outputs[0].default_value != 0.0:
            node.outputs[0].default_value = 0.0


# ---- spray -------------------------------------------------------------------


def _spray_material() -> bpy.types.Material:
    name = MAT_PREFIX + "spray"
    mat = bpy.data.materials.get(name)
    if mat is not None and mat.get("fr_env_version") == MAT_VERSION:
        return mat
    if mat is None:
        mat = bpy.data.materials.new(name)
    try:
        mat.use_nodes = True
    except Exception:
        pass
    t = _NT(mat)
    shader = _principled(t, sea_core.FOAM, 0.35, Alpha=0.75)
    out = t.node("ShaderNodeOutputMaterial")
    t.link(shader, out.inputs["Surface"])
    mat["fr_env_version"] = MAT_VERSION
    mat["fr_env"] = "spray"
    return mat


def _random(b: _NB, kind: str, lo, hi, seed, ident=None):
    n = b.new("FunctionNodeRandomValue", data_type=kind)
    b.put(n.inputs["Min"], lo)                     # (Blender 5.2: one Min / Max / Value of the node's type)
    b.put(n.inputs["Max"], hi)
    b.put(n.inputs["Seed"], seed)
    b.put(n.inputs["ID"], ident if ident is not None else b.new("GeometryNodeInputIndex").outputs[0])
    return n.outputs["Value"]


def _spray_points(b: _NB, count: int, seed: int, life: tuple, t, spawn, velocity, size: float):
    """``count`` drops, each living ``life`` seconds again and again: ``spawn(b, cycle_seed, t0)`` gives its start
    (x, y, z sockets) and whether it flies this time (0/1), ``velocity(b, cycle_seed)`` its speed."""
    pts = b.new("GeometryNodePoints")
    pts.inputs["Count"].default_value = int(count)
    L = _random(b, "FLOAT", life[0], life[1], seed)
    o = b.math("MULTIPLY", _random(b, "FLOAT", 0.0, 1.0, seed + 1), L)
    tt = b.math("ADD", t, o)
    cycle = b.math("FLOOR", b.math("DIVIDE", tt, L))
    age = b.math("SUBTRACT", tt, b.math("MULTIPLY", cycle, L))
    t0 = b.math("SUBTRACT", t, age)
    cyc_seed = b.new("FunctionNodeFloatToInt")
    b.put(cyc_seed.inputs[0], b.math("MULTIPLY_ADD", cycle, 7.0, float(seed)))
    x0, y0, z0, keep = spawn(b, cyc_seed.outputs[0], t0)
    vx, vy, vz = velocity(b, cyc_seed.outputs[0])
    x = b.math("MULTIPLY_ADD", vx, age, x0)
    y = b.math("MULTIPLY_ADD", vy, age, y0)
    z = b.math("SUBTRACT", b.math("MULTIPLY_ADD", vz, age, z0), b.math("MULTIPLY", b.math("MULTIPLY", age, age), 4.905))
    setp = b.new("GeometryNodeSetPosition")
    b.put(setp.inputs["Geometry"], pts.outputs[0])
    b.put(setp.inputs["Position"], b.comb(x, y, z))
    alive = b.math("MULTIPLY", keep, b.math("GREATER_THAN", z, b.math("SUBTRACT", z0, 0.3)))
    rad = b.math("MULTIPLY", b.ramp(age, 0.0, b.math("MULTIPLY", L, 0.9), 1.0, 0.25), size)
    radius = b.new("GeometryNodeSetPointRadius")
    b.put(radius.inputs["Points"], setp.outputs[0])
    b.put(radius.inputs["Radius"], rad)
    drop = b.new("GeometryNodeDeleteGeometry", domain="POINT")
    b.put(drop.inputs["Geometry"], radius.outputs[0])
    b.put(drop.inputs["Selection"], b.math("LESS_THAN", alive, 0.5))
    return drop.outputs[0]


def _spray_group(name: str, own, bft_sea: float, toward: float, wind, outline, radius: float,
                 moving: bool, detailed: bool, mat, fwd: int = -1) -> bpy.types.NodeTree:
    """Spray (task 0109): drops blown off the white caps (where the foam field is high, ``core/sea.py``) and thrown
    up at the bow, seeded, the same at every frame of every render. From Beaufort 5.5, full at 9. Task 0375: the group
    is kept at a sea change and only its numbers are set (``_build_tree``; ~0.5 s of a ~1 s change on the test vessel);
    a build that needs other nodes (bow spray on or off, another number of waves) makes it new."""
    ng = bpy.data.node_groups.get(name)
    if ng is None or ng.get("fr_env") != "spray" or ng.library is not None:
        ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
        ng["fr_env"] = "spray"
        ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    ng["fr_replayed"] = _build_tree(ng, ng, lambda nt: _spray_nodes(nt, own, bft_sea, toward, wind, outline, radius,
                                                                    moving, detailed, mat, fwd))
    return ng


def _spray_nodes(nt, own, bft_sea: float, toward: float, wind, outline, radius: float, moving: bool, detailed: bool,
                 mat, fwd: int) -> None:
    b = _NB(nt)
    gout = b.new("NodeGroupOutput")
    bft, (wx, wy) = wind
    u = sea_core.bft_to_ms(bft)
    amount = float(sea_core.smoothstep(SPRAY_FROM, 9.0, bft))
    t = _scene_seconds(b, moving)
    field = sea_core.foam_field(own, bft_sea, toward)
    th = sea_core.foam_threshold(bft) - 0.25

    def height_and_foam(b, x, y, tt):
        P = b.comb(x, y, tt)
        h, F = None, None
        for i, row in enumerate(own):
            s = b.math("SINE", _row_phase(b, P, row))
            h = b.acc(h, s, row[0])
            F = b.acc(F, s, field.terms[i].c_sin)
        for tm in field.terms[len(own):]:
            F = b.acc(F, b.term(P, tm), tm.c_cos)
        return h, F

    cache = {}

    def crest_spawn(b, cs, t0):
        xyz = b.sep(_random(b, "FLOAT_VECTOR", (-radius, -radius, 0.0), (radius, radius, 1.0), cs))
        h, F = height_and_foam(b, xyz["X"], xyz["Y"], t0)
        z0 = b.math("ADD", h, 0.15) if detailed and h is not None else 0.15
        return xyz["X"], xyz["Y"], z0, b.math("GREATER_THAN", F, th)

    def crest_velocity(b, cs):
        v = _random(b, "FLOAT_VECTOR", (0.25 * u, -0.6, 1.0), (0.55 * u, 0.6, 3.5), b.math("ADD", cs, 3.0))
        xyz = b.sep(v)
        along, side = xyz["X"], xyz["Y"]
        vx = b.math("SUBTRACT", b.math("MULTIPLY", along, wx), b.math("MULTIPLY", side, wy))
        vy = b.math("MULTIPLY_ADD", along, wy, b.math("MULTIPLY", side, wx))
        return vx, vy, xyz["Z"]

    parts = []
    n_crest = int(round(40000 * amount))
    if n_crest > 0 and own:
        parts.append(_spray_points(b, n_crest, 11, (0.8, 1.8), t, crest_spawn, crest_velocity, 0.08))
    if outline is not None and amount > 0:
        # task 0082: ``fwd`` is the bow's side (-1: at min x, as before)
        bow_x = float(outline[:, 0].min()) if fwd < 0 else float(outline[:, 0].max())
        at_bow = outline[np.abs(outline[:, 0] - bow_x) < 4.0]
        y_lo, y_hi = float(at_bow[:, 1].min()), float(at_bow[:, 1].max())
        tp = 2 * math.pi / math.sqrt(sea_core.G * 2 * math.pi / max(sea_core.peak_wavelength(own), 1.0))

        def bow_spawn(b, cs, t0):          # the bow digs into a wave: a burst once per wave period
            x0, x1 = (bow_x - 1.0, bow_x + 9.0) if fwd < 0 else (bow_x - 9.0, bow_x + 1.0)
            xyz = b.sep(_random(b, "FLOAT_VECTOR", (x0, y_lo - 0.5, 0.0), (x1, y_hi + 0.5, 1.0), cs))
            cache["bow"] = xyz["Y"]
            beat = b.math("SINE", b.math("MULTIPLY", t0, 2 * math.pi / max(tp * 0.85, 1.0)))
            return xyz["X"], xyz["Y"], 0.5, b.math("GREATER_THAN", beat, 0.55)

        def bow_velocity(b, cs):
            v = _random(b, "FLOAT_VECTOR", (-1.5, 2.0, 3.0), (0.5, 6.0, 4.0 + 6.0 * amount), b.math("ADD", cs, 5.0))
            xyz = b.sep(v)
            side = b.math("SIGN", b.math("SUBTRACT", cache["bow"], (y_lo + y_hi) / 2))
            vx = b.math("MULTIPLY_ADD", wx, 0.35 * u, xyz["X"])
            vy = b.math("MULTIPLY_ADD", side, xyz["Y"], wy * 0.35 * u)
            return vx, vy, xyz["Z"]

        bow = _spray_points(b, int(3000 * amount) + 200, 23, (0.9, 1.6), t, bow_spawn, bow_velocity, 0.1)
        mark = b.new("GeometryNodeStoreNamedAttribute", domain="POINT", data_type="BOOLEAN")
        b.put(mark.inputs["Geometry"], bow)
        b.put(mark.inputs["Name"], "bow_drop")
        b.put(mark.inputs["Value"], True)
        parts.append(mark.outputs[0])
    if not parts:
        geo = b.new("GeometryNodePoints").outputs[0]
    elif len(parts) == 1:
        geo = parts[0]
    else:
        join = b.new("GeometryNodeJoinGeometry")
        for p in reversed(parts):
            b.put(join.inputs[0], p)
        geo = join.outputs[0]
    ico = b.new("GeometryNodeMeshIcoSphere")
    ico.inputs["Radius"].default_value = 1.0
    ico.inputs["Subdivisions"].default_value = 1
    inst = b.new("GeometryNodeInstanceOnPoints")
    b.put(inst.inputs["Points"], geo)
    b.put(inst.inputs["Instance"], ico.outputs["Mesh"])
    b.put(inst.inputs["Scale"], b.new("GeometryNodeInputRadius").outputs[0])
    setm = b.new("GeometryNodeSetMaterial")
    b.put(setm.inputs["Geometry"], inst.outputs[0])
    setm.inputs["Material"].default_value = mat
    b.put(gout.inputs[0], setm.outputs[0])


def _build_spray(s, col, root, sea_ob, own, bft_sea, toward, outline, near, detailed, into=None):
    """``into`` (task 0554): the spray object, given the new numbers in place."""
    sw = _spray_wind(s)
    if sw is None:
        return None
    mat = _spray_material()
    if into is not None and into.type == "MESH" and into.data is not None:
        ob = into
        if len(ob.data.materials) != 1 or ob.data.materials[0] != mat:
            ob.data.materials.clear()
            ob.data.materials.append(mat)
    else:
        me = bpy.data.meshes.new("FR Sea: spray")
        me.materials.append(mat)
        ob = _new_object("FR Sea: spray", me, "spray", col, root)
    if tuple(ob.location) != tuple(sea_ob.location):
        ob.location = sea_ob.location
    _set(ob, "visible_shadow", False)
    mod = ob.modifiers.get("Spray") if into is not None else None
    if mod is None:
        mod = ob.modifiers.new("Spray", "NODES")
    reach = min(max(near, 60.0), 160.0)
    ng = _spray_group(f"{WAVES_GROUP} spray", own, bft_sea, toward, sw, outline, reach,
                      bool(s.sea_moving), detailed, mat, fwd=-stern_side(s, outline))
    if mod.node_group != ng:
        mod.node_group = ng
    return ob


# ---- the sea itself ----------------------------------------------------------


def _shoulders(outline: np.ndarray, at_max: bool) -> float:
    """The mean width of a (convex) waterline from 10 to 35 % of its length in from one end (task 0804)."""
    x, y = outline[:, 0], outline[:, 1]
    lo, hi = float(x.min()), float(x.max())
    share = np.linspace(0.10, 0.35, 26)
    at = hi - share * (hi - lo) if at_max else lo + share * (hi - lo)
    x2, y2 = np.roll(x, -1), np.roll(y, -1)
    out = []
    for v in at:
        cross = (x - v) * (x2 - v) <= 0.0
        cross &= x != x2
        ys = y[cross] + (v - x[cross]) / (x2[cross] - x[cross]) * (y2[cross] - y[cross])
        out.append(float(np.ptp(ys)) if len(ys) else 0.0)
    return float(np.mean(out))


def _end_width(outline: np.ndarray, at_max: bool, reach: float = 3.0) -> float:
    """How wide the waterline is near one end (within ``reach`` m of its lowest or highest x)."""
    xs = outline[:, 0]
    end = xs.max() if at_max else xs.min()
    near = outline[np.abs(xs - end) <= reach]
    if len(near) < 2:
        return 0.0
    return float(near[:, 1].max() - near[:, 1].min())


SHOULDER = 1.04                     # this much wider in from one end: that end is the stern
BOW_KEY = "fr_bow_az"               # on the surroundings' root: the bow's azimuth read from the hull at the sea's build


def bow_az(scene) -> float:
    """Scene azimuth the vessel's bow points to (task 0125: one source for wind 'from the bow', the wake, the bow spray
    and the swell): Weather & time > Bow +x / -x as set; From the hull: what the sea's last build read from the
    waterline (``stern_side``); nothing read yet (an older project, no sea): -x, as before."""
    s = scene.fresing
    bow = getattr(getattr(s, "weather", None), "bow", "AUTO")
    if bow != "AUTO":
        return weather_core.bow_az(bow)
    root = root_object()
    v = root.get(BOW_KEY) if root is not None and root.get("fr_kind") in ("SEA", "DECK") else None
    return float(v) if v in (0.0, 180.0) else weather_core.BOW_AZ


def _need_bow(s) -> bool:
    """The bow must be read from the hull now: From the hull, and something the sea build uses depends on it (wind
    'from the bow', the swell of vessel motion)."""
    w = getattr(s, "weather", None)
    if getattr(w, "bow", "AUTO") != "AUTO":
        return False
    if (_weather_on(s) and w.wind_ref == "BOW") or (s.vessel.enabled and s.background in ("SEA", "DECK")):
        return True
    sea = getattr(s, "sea", None)     # task 0403: an ocean type's directions are seen from the bow
    return bool(sea is not None and getattr(sea, "type", "CUSTOM") != "CUSTOM" and s.background in ("SEA", "DECK"))


def stern_side(s, outline) -> int:
    """+1: the stern is the waterline's end at the highest x (the wake trails to +x, the bow at -x – as before task
    0082); -1: the stern is at the lowest x. Weather & time > Bow: +x / -x as set; From the hull: the wider end is the
    stern (a bow narrows). Ends about as wide – task 0804: a small boat, whose outboards make the stern's end narrow
    too – are told apart by the fuller shoulder further in (``_shoulders``); a hull alike there too keeps +1."""
    bow = getattr(getattr(s, "weather", None), "bow", "AUTO")
    if bow == "POS_X":
        return -1
    if bow == "NEG_X" or outline is None or len(outline) < 3:
        return 1
    lo, hi = _end_width(outline, False), _end_width(outline, True)
    if lo > 1.15 * hi:
        return -1
    if hi > 1.15 * lo:
        return 1
    return -1 if _shoulders(outline, False) > SHOULDER * _shoulders(outline, True) else 1


def _foam_rings(scene, s, kind: str, root, level: float, outline) -> list:
    """Task 0578: the outlines the hull foam goes round – every floating model's (kept with the main one), or only
    ``outline`` when that is not the kept main outline (the Vessel deck, a caller's own)."""
    if kind != "SEA":
        return [outline]
    rings = _waterlines(scene, s, kind, root, level)
    return rings if rings and np.array_equal(rings[0], outline) else [outline]


def _wants_outline(s) -> bool:
    """The sea needs the hull's waterline: hull foam, the bow spray, or the bow's direction."""
    return bool(s.sea_foam) or _spray_wind(s) is not None or _need_bow(s)


_UNSET = object()


def _build_sea(s, col, root, level: float, machine_size: float, kind: str, outline=_UNSET,
               into: dict | None = None) -> bpy.types.Object:
    """``outline``: the hull's waterline when the caller measured it already (``_waterline``). ``into`` (task 0554):
    the sea's objects by role, given the new numbers in place (``_sea_values``) instead of made."""
    if into is not None:
        sea_ob = into["sea"]
        _IN_PLACE.clear()
        _IN_PLACE["water"] = sea_ob.data.materials[0]
        for role, mod_name, env in (("sea", "Waves", "waves"), ("hull_foam", "On the water", "hull_foam")):
            mod = into[role].modifiers.get(mod_name) if role in into else None
            if mod is not None and mod.node_group is not None:
                _IN_PLACE[env] = mod.node_group
                if env == "waves":
                    sub = next((n.node_tree for n in mod.node_group.nodes if n.bl_idname == "GeometryNodeGroup"
                                and n.node_tree is not None and n.node_tree.get("fr_env") == "surface"), None)
                    if sub is not None:
                        _IN_PLACE["surface"] = sub
        try:
            return _make_sea(s, col, root, level, machine_size, kind, outline, into)
        finally:
            _IN_PLACE.clear()
    STATS["rebuilt"] += 1
    return _make_sea(s, col, root, level, machine_size, kind, outline, None)


def _make_sea(s, col, root, level: float, machine_size: float, kind: str, outline, into) -> bpy.types.Object:
    scene = s.id_data
    detailed = s.env_detail == "DETAILED"
    near = max(40.0, 5.0 * machine_size)
    foam, moving, weather = bool(s.sea_foam), bool(s.sea_moving), _weather_on(s)
    speed = _speed(s)
    if outline is _UNSET:
        outline = _waterline(scene, s, kind, root, level) if _wants_outline(s) else None
    if outline is not None:                        # task 0125: the bow read once, for the wind, the wake and the swell
        az = weather_core.bow_az(getattr(s.weather, "bow", "AUTO"), stern_side(s, outline))
        if root.get(BOW_KEY) != az:
            root[BOW_KEY] = az
            root["fr_kind"] = kind                 # (read by bow_az while the rest is built)
    bft, toward = sea_wind(s)
    swell = _vessel().swell_rows(s)
    cut = kind == "SEA" and bool(s.sea_cutaway)          # task 0081: the cut-away behind the stern
    me = into["sea"].data if into else _sea_mesh("FR Sea", detailed, near)
    sail = _work().sea_key(scene)                         # task 0154: the vessel sails / its thrusters run somewhere
    work = None
    if foam and outline is not None and sail:
        work = _work().layout(scene, outline, bow_sign=-float(stern_side(s, outline)), level=level)
        work["ahead"] = bool(sail.get("ahead"))
        if not sail.get("thr"):
            work["thrusters"] = []
    own, chop = own_waves(s, (bft, toward))           # task 0401: a Spec's 64 rows and crest push, or today's
    spec_key = _spec_hash(sea_spec(s)) if sea_spec(s) is not None else ""
    fine = _fine(s)                                    # task 0404: the FFT detail tiles, when made for this sea
    fade = float(s.sea.foam_fade) if spec_key and hasattr(s, "sea") else WAKE_FADE
    mat = _water_material(scene, s.sea_state, foam, moving, (bft, toward), swell, weather,
                          # task 0702: on an ocean type's sea the wake is always there (still and no current:
                          # it draws nothing), so a type with a current and one without keep the same nodes
                          wake=foam and bool(sail.get("ahead") or sail.get("trail") or spec_key)
                          and outline is not None,
                          cut=cut,
                          work=work, own=own, chop=chop, spec_key=spec_key, spec=sea_spec(s),
                          fine=fine, foam_fade=fade, shore=_shore().about(scene) if detailed else "",
                          edge=_edge().about(s))
    if scene.get("fr_sea_water") and not cut:          # task 1035i: seen through to its bed
        from . import water_look
        mat = water_look.sea(scene, mat, level, bool(into))
    if into:
        ob = into["sea"]
        if me.materials[0] != mat:
            me.materials[0] = mat
    else:
        me.materials.append(mat)
        ob = _new_object("FR Sea", me, "sea", col, root)
    if work:
        ob[_work().LAYOUT_KEY] = _work().layout_json(work)
    elif _work().LAYOUT_KEY in ob:
        del ob[_work().LAYOUT_KEY]
    from . import tagged, wake_fast
    tagged.bump()
    with wake_fast.held():                         # (task 0838d: at the end, when the sea is whole)
        _work().sync(scene)
    if abs(ob.location.z - level) > 1e-9:
        ob.location.z = level
    if kind == "QUAY" and ob.location.y != 0.0:
        ob.location.y = 0.0
    label = f"spec {spec_key}" if spec_key else s.sea_state.lower()
    swell_rows = [tuple(float(v) for v in w) for w in swell]
    _horizon_modifier(ob, near)                    # task 0405: round the camera, the far sea bent down
    if detailed:
        mod = ob.modifiers.get("Waves") if into else None
        if mod is None:
            mod = ob.modifiers.new("Waves", "NODES")
        ng = _waves_group(label, own + swell_rows, chop, moving, near, fine)
        if mod.node_group != ng:
            mod.node_group = ng
    _shore().put_on(scene, ob, col, root, {"rows": own + swell_rows, "near": near, "chop": chop, "moving": moving,
                                           "fine": fine, "detailed": detailed})      # task 0842b
    sea_order.ensure(ob.modifiers)
    from . import wake_waves
    wake_waves.sync(scene)                         # her waves' height, after the sea's own
    wake_fast.sync(scene, moves=False)             # the hollow behind a fast boat, after the waves
    if outline is None:
        for k in ("fr_wake", "fr_wake_flip", "fr_wake_v"):
            if k in ob:
                del ob[k]
    if outline is not None:
        xs, ys = outline[:, 0], outline[:, 1]
        side = stern_side(s, outline)          # task 0082: +1 stern at max x (as before), -1 at min x
        stern = xs.max() if side > 0 else xs.min()
        aft = outline[np.abs(xs - stern) < 3.0]
        ob["fr_wake"] = (float(stern * side), float((aft[:, 1].min() + aft[:, 1].max()) / 2),
                         float(max((ys.max() - ys.min()) / 2, 0.5)))
        ob["fr_wake_flip"] = 0.0 if side > 0 else 1.0
        ob["fr_wake_v"] = float(speed)
        if foam:
            _build_hull_foam(scene, s, col, root, ob, outline, bft, own + swell_rows, near, detailed, cut,
                             chop if not fine else max(chop, 1.0),    # (task 0404: on the drawn mesh, tiles and all)
                             into=(into or {}).get("hull_foam"), rings=_foam_rings(scene, s, kind, root, level, outline))
    _build_spray(s, col, root, ob, own, bft, toward, outline, near, detailed, into=(into or {}).get("spray"))
    if kind == "SEA" and into:                     # task 0554: the seabed where the water depth puts it now
        _under_water_values(s, into, level, detailed, near, swell, (bft, toward))
    elif kind == "SEA":                            # task 0081: the seabed, the cut-away's water
        _build_under_water(s, col, root, ob, level, detailed, near, swell, (bft, toward))
    return ob


# =============================================================================
# under the water (task 0081): the seabed, the cut-away behind the stern, the water's clarity
# =============================================================================
#
# Only on the open sea (Background "Open sea"). The seabed is always there, ``sea_depth`` under the water: under
# the opaque water it is never seen, so a sea without the cut-away renders as before. With the cut-away a box of
# water behind the stern is taken away: the sea's surface, white caps, wake and hull foam are see-through inside it
# (their materials test the box, read from the object attributes ``fr_seacut_o`` (front middle, world), ``fr_seacut_u``
# (unit aft) and ``fr_seacut_s`` (length, half width) – no attribute: no cut), and a ring of water round the box (a
# volume that absorbs and glows in the water's colour, ``core/sea.py``) fades whatever is seen through its walls.

SEABED_MOTION = "FR seabed motion"         # the empty the seabed follows (made and driven by the sea cables: paths_sea)
UNDER_ROLES = ("seabed", "stones", "sea_cut", "soil", "floor_ways")
CUT_ATTRS = ("fr_seacut_o", "fr_seacut_u", "fr_seacut_s")
STONES = 420
STONES_NEAR = 0.6                          # share of the stones within 12 m of the box (the rest within 250 m)
PATCH_MARGIN = 20.0                        # m: the rippled patch reaches this far round the box (Detailed)
PATCH_STEP = 0.3                           # m between its points
PATCH_MAX_POINTS = 250_000


def follow_seabed_motion(ob) -> bool:
    """``ob`` moves with the seabed: a Copy Location constraint "FR seabed motion" (offset, x and y only) on the empty
    of that name, which the sea cables drive (the vessel's advance). No empty: no constraint. True when it follows."""
    empty = bpy.data.objects.get(SEABED_MOTION)
    con = ob.constraints.get(SEABED_MOTION)
    if empty is None or empty == ob:
        if con is not None:
            ob.constraints.remove(con)
        return False
    if con is not None and con.type != "COPY_LOCATION":
        ob.constraints.remove(con)
        con = None
    if con is None:
        con = ob.constraints.new("COPY_LOCATION")
        con.name = SEABED_MOTION
    if con.target != empty:
        con.target = empty
    con.use_x, con.use_y, con.use_z = True, True, False
    con.use_offset = True
    con.target_space = con.owner_space = "WORLD"
    return True


def seabed_objects() -> list:
    """The seabed and its stones (they follow "FR seabed motion"); made in the surroundings' collection, so only that
    is looked through (task 0554: not every object of the file – 0.09 s at 100k, at every change of the sea)."""
    col = bpy.data.collections.get(COLLECTION)
    return [ob for ob in col.objects if ob.get(TAG) in ("seabed", "stones")] if col is not None else []


def refresh_seabed_motion() -> None:
    """Every seabed object follows "FR seabed motion" (made or removed since the seabed was built)."""
    for ob in seabed_objects():
        follow_seabed_motion(ob)


def waterline(scene=None) -> float | None:
    """World z of the water's surface (the "FR Sea" object), None without a sea."""
    for ob in bpy.data.objects:
        if ob.get(TAG) == "sea":
            return float(ob.matrix_world.translation.z)
    return None


def seabed_z(scene) -> float | None:
    """World z of the seabed (the water's surface minus the water depth), None without the open sea."""
    root = root_object()
    if root is None or root.get("fr_kind") != "SEA":
        return None
    w = waterline(scene)
    return None if w is None else w - float(scene.fresing.sea_depth)


def _cable_box(scene):
    """The box the sea cables ask for (``paths_sea.cut_box``), checked, or None. Task 0532d: while "Keep the touch-down
    in view" is on, the box fitted to the camera (``sea_cut.fitted``) when one was fitted for it."""
    try:
        from . import paths_sea, sea_cut
        box = paths_sea.cut_box(scene)
        box = sea_cut.fitted(scene, box) or box
    except Exception as exc:                  # never stop the surroundings over this
        print("Fresing Render: cut-away box of the sea cable not read:", exc)
        return None
    if not box:
        return None
    try:
        ox, oy = (float(v) for v in tuple(box["origin"])[:2])
        ux, uy = (float(v) for v in tuple(box["dir"])[:2])
        length, width = float(box["length"]), float(box["width"])
    except (KeyError, TypeError, ValueError):
        return None
    n = math.hypot(ux, uy)
    if n < 1e-9 or length <= 0.0 or width <= 0.0 or not all(map(math.isfinite, (ox, oy, length, width))):
        return None
    return {"origin": (ox, oy), "dir": (ux / n, uy / n), "length": length, "width": width}


def _manual_box(s, mn, mx) -> dict:
    """The box from the panel's numbers: from the stern (the model's lowest x) backwards (-x)."""
    return {"origin": (float(mn[0]) - float(s.sea_cut_start), float(mn[1] + mx[1]) / 2 + float(s.sea_cut_side)),
            "dir": (-1.0, 0.0), "length": float(s.sea_cut_length), "width": float(s.sea_cut_width)}


def sea_cut_box(scene, cable: bool = True) -> dict | None:
    """Where the cut-away box is, in world: {"origin": front middle (x, y), "dir": unit aft (x, y), "length", "width"}
    – placed by the sea cable (``paths_sea.cut_box``) when "Place it by the cable" is on and a cable gives one, else
    from the panel's numbers. None when the open sea has no cut-away."""
    s = scene.fresing
    root = root_object()
    if not s.sea_cutaway or root is None or root.get("fr_kind") != "SEA":
        return None
    return _box_for(scene, s, root, cable)


def _box_for(scene, s, root, cable: bool = True) -> dict:
    box = _cable_box(scene) if (cable and s.sea_cut_auto) else None
    if box is None:
        mn, mx = root.get("fr_min"), root.get("fr_max")
        if mn is None or mx is None:
            mn, mx = _model_box(scene)
        box = _manual_box(s, mn, mx)
    return box


def ground_wanted(s) -> bool:
    """The cut-away also cuts the ground (task 0148): the soil section shows and the seabed is open in the box."""
    return bool(s.sea_cutaway) and bool(s.sea_cut_ground)


def ground_depth_now(root, level: float, depth: float) -> float:
    """How deep the soil section goes: ``core.sea.ground_depth`` from the model's lowest point and the seabed. ``level``
    is the water's height in the root's frame, whose z 0 lies ``floor_offset`` under the model's lowest point."""
    mn = root.get("fr_min")
    low = float(mn[2]) - float(root.location.z) if mn is not None else float(level) - float(depth)
    return sea_core.ground_depth(low, float(level) - float(depth))


def _cut_key(s) -> dict:
    """What decides the cut-away (only when it is on: a sea without it keeps its key). The cable's box is the one
    drawn – fitted to the camera when it is (task 0532d): a new fit builds the sea again."""
    key = {"clarity": round(float(s.sea_clarity), 2), "light": 1}       # light: task 0805, the bed's light by its depth
    if s.sea_cut_ground:                     # task 0148 (only when on: an old project keeps its key)
        key["ground"] = 1
    box = _cable_box(s.id_data) if s.sea_cut_auto else None
    if box is not None:
        key["box"] = [round(v, 2) for v in (*box["origin"], *box["dir"], box["length"], box["width"])]
    else:
        key["manual"] = [round(float(v), 2) for v in (s.sea_cut_length, s.sea_cut_width, s.sea_cut_start,
                                                      s.sea_cut_side)]
    return key


VIEW_CUT = view_cut.MOD                    # task 0196 / 0202: the modifier that opens the box in the 3D view


def _set_cut_attrs(ob, box) -> None:
    """The box test's numbers on an object whose material is cut (world coordinates)."""
    if box is None:
        for k in CUT_ATTRS:
            if k in ob:
                del ob[k]
        return
    ob["fr_seacut_o"] = (float(box["origin"][0]), float(box["origin"][1]), 0.0)
    ob["fr_seacut_u"] = (float(box["dir"][0]), float(box["dir"][1]), 0.0)
    ob["fr_seacut_s"] = (float(box["length"]), float(box["width"]) / 2.0, 0.0)


def _view_cuts(col, box, depth: float, pit: float | None, detailed: bool) -> None:
    """The box cut out of the meshes in the 3D view (``sea_view_cut``), on everything the render cuts: the sea and
    its hull foam; with the ground cut the seabed and its stones. What lies inside goes down under the bottom of what
    is seen there: the seabed (no ground cut) or the soil section's pit."""
    below = float(pit) + 1.0 if pit is not None else 1.0
    for ob in list(col.objects):
        role = ob.get(TAG)
        if ob.type != "MESH" or not all(k in ob for k in CUT_ATTRS):
            continue
        # band: about one face (the sea's rings ~0.025 x the distance from its middle; the hull foam's rows up to
        # 0.3 x its reach, the reach up to 1.45 x its width; the seabed's patch 0.3 m and more; stones ~1 m)
        # stored band: about one face (the sea's rings ~0.025 x the distance from its middle; the hull foam's rows up
        # to 0.3 x its reach, the reach up to 1.45 x its width)
        if role == "sea":
            view_cut.set_cut(ob, box, drop=depth + below, way=view_cut.STORED if detailed else view_cut.EXACT,
                             band=(1.0, 0.04))
        elif role == "hull_foam":
            view_cut.set_cut(ob, box, drop=depth + below, band=0.5 * float(ob.get("fr_foam_w", 4.0)) + 1.5)
        elif role == "seabed":                     # (it slides aft with the lay: worked out where it is now)
            # (Detailed: its plain square has a hole that follows the box; task 0375)
            hole = ob.type == "MESH" and ob.data.attributes.get(view_cut.PLAIN) is not None
            way = (view_cut.HOLE if hole else view_cut.LIVE) if detailed else view_cut.EXACT
            view_cut.set_cut(ob, box, drop=below, way=way)
        elif role == "stones":
            view_cut.set_cut(ob, box, drop=below, way=view_cut.LIVE)


def _box_test(b: _NB):
    """1 inside the cut-away box (from above: the box reaches from the sky to the seabed), else 0."""
    def attr(name):
        return b.new("ShaderNodeAttribute", attribute_type="OBJECT", attribute_name=name).outputs["Vector"]
    p = b.new("ShaderNodeNewGeometry").outputs["Position"]           # world
    o, u, size = attr("fr_seacut_o"), attr("fr_seacut_u"), b.sep(attr("fr_seacut_s"))
    d = b.vec("SUBTRACT", p, o)
    along = b.vec("DOT_PRODUCT", d, u)
    side = b.math("ABSOLUTE", b.vec("DOT_PRODUCT", d, b.vec("CROSS_PRODUCT", u, (0.0, 0.0, 1.0))))
    inside = b.math("MULTIPLY", b.math("GREATER_THAN", along, 0.0), b.math("LESS_THAN", along, size["X"]))
    return b.math("MULTIPLY", inside, b.math("LESS_THAN", side, size["Y"]))


def _add_box_cut(mat, from_below: bool = False, nt=None) -> None:
    """The material is see-through inside the cut-away box (the shader before it is kept as it is). ``from_below``:
    also for light from under the water (the sea's surface: the seabed in the box gets the sky's light, as through
    real water, and its bounces skip the water's shader); the camera's own rays from below are never let through.
    ``nt``: the tree being built (a ``_Replay``, task 0202), else the material's own."""
    nt = nt if nt is not None else mat.node_tree
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if out is None:
        return
    sock = out.inputs["Surface"]
    shader = nt.linked_from(sock) if isinstance(nt, _Replay) else (sock.links[0].from_socket if sock.links else None)
    if shader is None:
        return
    b = _NB(nt)
    clear = b.new("ShaderNodeBsdfTransparent")
    mix = b.new("ShaderNodeMixShader")
    fac = _box_test(b)
    if from_below:
        lp = b.new("ShaderNodeLightPath")
        below = b.math("MULTIPLY", b.new("ShaderNodeNewGeometry").outputs["Backfacing"],
                       b.math("SUBTRACT", 1.0, lp.outputs["Is Camera Ray"]))
        fac = b.math("MAXIMUM", fac, below)
    b.put(mix.inputs["Fac"], fac)
    nt.links.new(shader, mix.inputs[1])
    nt.links.new(clear.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    mat["fr_seacut"] = True


# ---- the seabed --------------------------------------------------------------


def _ripples_socket(b: _NB, x, y):
    """``core.sea.seabed_ripples`` in nodes: (height, the ripple's sine)."""
    k = 2 * math.pi / sea_core.RIPPLE_LENGTH
    bend = b.math("MULTIPLY_ADD", b.math("SINE", b.math("MULTIPLY_ADD", y, 0.21, 0.4)), 0.9,
                  b.math("MULTIPLY", b.math("SINE", b.math("SUBTRACT", b.math("MULTIPLY", x, 0.13),
                                                           b.math("MULTIPLY", y, 0.07))), 0.5))
    ph = b.math("ADD", b.math("MULTIPLY", b.math("MULTIPLY_ADD", x, 0.96, b.math("MULTIPLY", y, 0.28)), k), bend)
    r = b.math("SINE", ph)
    swell = b.math("MULTIPLY", b.math("MULTIPLY", b.math("SINE", b.math("MULTIPLY_ADD", x, 0.23, 0.9)),
                                      b.math("SINE", b.math("MULTIPLY_ADD", y, 0.17, 0.3))), 0.12)
    return b.math("MULTIPLY_ADD", r, sea_core.RIPPLE_HEIGHT, swell), r


def _seabed_material(ground: bool = False) -> bpy.types.Material:
    """Sand and silt: patches of colour, silt in the ripples' troughs, the ripples (shading only where the mesh is
    flat: object attribute ``fr_seabed_bump`` 1) and a fine grain. ``ground`` (task 0148): see-through inside the
    cut-away box, where the soil section shows instead."""
    name = MAT_PREFIX + "seabed" + (" ground cut" if ground else "")
    mat = bpy.data.materials.get(name)
    if mat is not None and mat.get("fr_env_version") == MAT_VERSION and mat.get("fr_bed_light"):
        return mat
    if mat is None:
        mat = bpy.data.materials.new(name)
    try:
        mat.use_nodes = True
    except Exception:
        pass
    t = _NT(mat)
    b = _NB(t.nt)
    co = b.new("ShaderNodeTexCoord").outputs["Object"]
    xyz = b.sep(co)
    h, r = _ripples_socket(b, xyz["X"], xyz["Y"])
    on = b.new("ShaderNodeAttribute", attribute_type="OBJECT", attribute_name="fr_seabed_bump").outputs["Fac"]
    patches = _noise(t, 0.04, 4.0, 0.6, co)
    grain = _noise(t, 9.0, 3.0, 0.6, co)
    sand, silt = sea_core.SAND
    col = _mix_color(t, b.ramp(patches, 0.35, 0.7, 0.0, 1.0), silt, sand)
    col = _mix_color(t, b.ramp(r, -1.0, 0.2, 0.35, 0.0), col, tuple(c * 0.7 for c in silt))
    col = _mix_color(t, b.ramp(grain, 0.3, 0.7, 0.0, 0.25), col, tuple(c * 0.75 for c in sand))
    bump = b.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 1.0
    b.put(bump.inputs["Strength"], on)
    b.put(bump.inputs["Height"], h)
    fine = b.new("ShaderNodeBump")
    fine.inputs["Strength"].default_value = 0.12
    fine.inputs["Distance"].default_value = 0.01
    b.put(fine.inputs["Height"], grain)
    b.put(fine.inputs["Normal"], bump.outputs["Normal"])
    shader = _principled(t, ocean_floor.lit(b, col), 0.92, normal=fine.outputs["Normal"])
    out = t.node("ShaderNodeOutputMaterial")
    t.link(shader, out.inputs["Surface"])
    mat["fr_env_version"] = MAT_VERSION
    mat["fr_env"] = "seabed"
    mat["fr_bed_light"] = 1
    if ground:
        _add_box_cut(mat)
    return mat


def _stone_material(ground: bool = False) -> bpy.types.Material:
    name = MAT_PREFIX + "seabed stones" + (" ground cut" if ground else "")
    mat = bpy.data.materials.get(name)
    if mat is not None and mat.get("fr_env_version") == MAT_VERSION and mat.get("fr_bed_light"):
        return mat
    if mat is None:
        mat = bpy.data.materials.new(name)
    try:
        mat.use_nodes = True
    except Exception:
        pass
    t = _NT(mat)
    co = _coords(t)
    n = _noise(t, 2.5, 5.0, 0.6, co)
    col = _mix_color(t, _ramp(t, n, 0.0, 1.0, 0.3, 0.7), _srgb(0.30, 0.29, 0.26), _srgb(0.48, 0.45, 0.39))
    col = _mix_color(t, _ramp(t, _noise(t, 0.3, 2.0, 0.5, co), 0.0, 0.6), col, _srgb(0.36, 0.33, 0.27))
    shader = _principled(t, ocean_floor.lit(_NB(t.nt), col), _ramp(t, n, 0.6, 0.9), normal=_bump(t, _noise(t, 6.0, 4.0, 0.6, co), 0.5, 0.02))
    out = t.node("ShaderNodeOutputMaterial")
    t.link(shader, out.inputs["Surface"])
    mat["fr_env_version"] = MAT_VERSION
    mat["fr_env"] = "stones"
    mat["fr_bed_light"] = 1
    if ground:
        _add_box_cut(mat)
    return mat


def _soil_material() -> bpy.types.Material:
    """The soil section the cut-away shows under the seabed (task 0148): layers from sand to clay by the depth under
    the seabed (``core.sea.SOIL_LAYERS``, boundaries wandering by ``SOIL_WOBBLE`` with a noise), a grain and a
    little bump. The seabed's world height comes from the object's property ``fr_soil_top``."""
    name = MAT_PREFIX + "soil section"
    mat = bpy.data.materials.get(name)
    if mat is not None and mat.get("fr_env_version") == MAT_VERSION:
        return mat
    if mat is None:
        mat = bpy.data.materials.new(name)
    try:
        mat.use_nodes = True
    except Exception:
        pass
    t = _NT(mat)
    b = _NB(t.nt)
    pos = b.new("ShaderNodeNewGeometry").outputs["Position"]               # world
    top = b.new("ShaderNodeAttribute", attribute_type="OBJECT", attribute_name="fr_soil_top").outputs["Fac"]
    depth = b.math("SUBTRACT", top, b.sep(pos)["Z"])
    wob = b.math("MULTIPLY", b.math("SUBTRACT", _noise(t, 0.12, 3.0, 0.5, pos), 0.5), 2.0 * sea_core.SOIL_WOBBLE)
    d = b.math("ADD", depth, wob)
    col = sea_core.SOIL_LAYERS[0][1]
    for start, c in sea_core.SOIL_LAYERS[1:]:
        col = _mix_color(t, b.ramp(d, start - 0.12, start + 0.12), col, c)
    grain = _noise(t, 7.0, 4.0, 0.6, pos)
    col = _mix_color(t, b.ramp(grain, 0.3, 0.7, 0.0, 0.2), col, (0.0, 0.0, 0.0))
    shader = _principled(t, col, 0.95, normal=_bump(t, grain, 0.25, 0.05))
    out = t.node("ShaderNodeOutputMaterial")
    t.link(shader, out.inputs["Surface"])
    mat["fr_env_version"] = MAT_VERSION
    mat["fr_env"] = "soil"
    return mat


def _box_frame(box, offset_xy) -> tuple:
    """The box in the surroundings' frame: front middle o, unit aft u, unit side v (left of aft)."""
    o = np.array(box["origin"][:2], float) - np.asarray(offset_xy, float)[:2]
    u = np.array(box["dir"][:2], float)
    u /= max(float(np.linalg.norm(u)), 1e-9)
    v = np.array((-u[1], u[0]))
    return o, u, v


def _seabed_mesh(name: str, box, offset_xy, detailed: bool) -> bpy.types.Mesh:
    """A plain square ±``SEABED_EXTENT`` round the model; in Detailed (with the cut-away) also a rippled patch round
    the box (``core.sea.seabed_ripples``), the plain square ``SEABED_SINK`` under it. There the plain square is a ring
    round a middle piece the box's shape (task 0375): in the 3D view the ring's hole follows the box
    (``sea_view_cut.HOLE``, point attribute ``fr_plain``), in a render the middle piece fills it."""
    e = sea_core.SEABED_EXTENT
    z0 = -sea_core.SEABED_SINK if detailed else 0.0
    m = _Mesh()
    outer = [(-e, -e, z0), (e, -e, z0), (e, e, z0), (-e, e, z0)]
    plain = None
    if not (detailed and box is not None):
        m._add(outer, [(0, 1, 2, 3)], 0)
    else:
        o, u, v = _box_frame(box, offset_xy)
        length, width = float(box["length"]), float(box["width"])
        ends = [(-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0)]            # (end, side), counter-clockwise
        inner = [o + (en + 1.0) / 2 * length * u + sd * width / 2 * v for en, sd in ends]
        mid = sum(inner) / 4
        ang = [math.atan2(p[1] - mid[1], p[0] - mid[0]) for p in inner]
        k = min(range(4), key=lambda i: abs(math.remainder(ang[i] - math.atan2(-e - mid[1], -e - mid[0]), 2 * math.pi)))
        ring = outer + [(*inner[(k + j) % 4], z0) for j in range(4)]
        m._add(ring, [(j, (j + 1) % 4, 4 + (j + 1) % 4, 4 + j) for j in range(4)], 0)
        m._add([(*p, z0) for p in inner], [(0, 1, 2, 3)], 0)
        plain = np.zeros((12, 3))
        for j in range(4):
            plain[4 + j] = (*ends[(k + j) % 4], 1.0)
            plain[8 + j] = (*ends[j], 2.0)
    if detailed and box is not None:
        o, u, v = _box_frame(box, offset_xy)
        length, width = float(box["length"]), float(box["width"])
        a0, a1 = -PATCH_MARGIN, length + PATCH_MARGIN
        b0, b1 = -width / 2 - PATCH_MARGIN, width / 2 + PATCH_MARGIN
        step = PATCH_STEP
        while ((a1 - a0) / step + 1) * ((b1 - b0) / step + 1) > PATCH_MAX_POINTS:
            step *= 1.25
        na, nb = int(math.ceil((a1 - a0) / step)) + 1, int(math.ceil((b1 - b0) / step)) + 1
        A, B = np.meshgrid(np.linspace(a0, a1, na), np.linspace(b0, b1, nb), indexing="ij")
        x = o[0] + A * u[0] + B * v[0]
        y = o[1] + A * u[1] + B * v[1]
        # the ripples, sinking to under the plain square over the patch's last 3 m (no seam)
        edge = np.minimum.reduce([A - a0, a1 - A, B - b0, b1 - B])
        keep = np.clip(edge / 3.0, 0.0, 1.0)
        z = sea_core.seabed_ripples(x, y) * keep - (1.0 - keep) * (sea_core.SEABED_SINK + 0.03)
        pts = np.stack([x, y, z], axis=-1).reshape(-1, 3)
        idx = np.arange(na * nb).reshape(na, nb)
        q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], axis=-1).reshape(-1, 4)
        if (u[0] * v[1] - u[1] * v[0]) < 0:                 # faces up
            q = q[:, ::-1]
        m._add(pts, q, 0, smooth=True)
    me = m.to_mesh(name)
    if plain is not None:
        full = np.zeros((len(me.vertices), 3), np.float32)
        full[:len(plain)] = plain
        at = me.attributes.new(view_cut.PLAIN, "FLOAT_VECTOR", "POINT")
        at.data.foreach_set("vector", full.ravel())
    return me


def _stones_mesh(name: str, box, offset_xy, seed: int = 81) -> bpy.types.Mesh:
    """A few hundred low stones on the sand round the box (most of them near it), a third sunk in."""
    rng = np.random.default_rng(seed)
    o, u, v = _box_frame(box, offset_xy)
    length, width = float(box["length"]), float(box["width"])
    n_near = int(STONES * STONES_NEAR)
    a = np.concatenate([rng.uniform(-12.0, length + 12.0, n_near),
                        rng.uniform(-250.0, length + 250.0, STONES - n_near)])
    b = np.concatenate([rng.uniform(-width / 2 - 12.0, width / 2 + 12.0, n_near),
                        rng.uniform(-width / 2 - 250.0, width / 2 + 250.0, STONES - n_near)])
    cx, cy = o[0] + a * u[0] + b * v[0], o[1] + a * u[1] + b * v[1]
    size = np.exp(rng.uniform(math.log(0.06), math.log(0.42), STONES))
    seg, rows = 8, 4
    lon = np.linspace(0, 2 * math.pi, seg, endpoint=False)
    lat = np.linspace(-math.pi / 2, math.pi / 2, rows + 1)[1:-1]
    unit = np.array([(0.0, 0.0, -1.0)] + [(math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la))
                                          for la in lat for lo in lon] + [(0.0, 0.0, 1.0)])
    top = len(unit) - 1
    faces = [(0, 1 + (i + 1) % seg, 1 + i) for i in range(seg)]
    for j in range(rows - 2):
        p, q = 1 + j * seg, 1 + (j + 1) * seg
        faces += [(p + i, p + (i + 1) % seg, q + (i + 1) % seg, q + i) for i in range(seg)]
    p = 1 + (rows - 2) * seg
    faces += [(p + i, p + (i + 1) % seg, top) for i in range(seg)]
    ground = sea_core.seabed_ripples(cx, cy)
    m = _Mesh()
    for i in range(STONES):
        sx, sy = size[i] * rng.uniform(0.8, 1.3), size[i] * rng.uniform(0.6, 1.0)
        sz = size[i] * rng.uniform(0.3, 0.55)
        rot = rng.uniform(0, 2 * math.pi)
        c, sn = math.cos(rot), math.sin(rot)
        lump = 1.0 + rng.uniform(-0.18, 0.18, len(unit))[:, None]
        pts = unit * lump * (sx, sy, sz)
        pts = np.column_stack([pts[:, 0] * c - pts[:, 1] * sn, pts[:, 0] * sn + pts[:, 1] * c, pts[:, 2]])
        pts += (cx[i], cy[i], float(ground[i]) - 0.35 * sz)
        m._add(pts, faces, 0, smooth=True)
    return m.to_mesh(name)


# ---- the ring of water round the box -----------------------------------------


def _rect(o, u, v, length: float, width: float) -> list:
    """The four corners of a rectangle from o along u (``length``), ±width/2 along v, anticlockwise from above."""
    corners = [o - v * width / 2, o + u * length - v * width / 2, o + u * length + v * width / 2, o + v * width / 2]
    if (u[0] * v[1] - u[1] * v[0]) < 0:
        corners = corners[::-1]
    return corners


def _ring_mesh(name: str, box, offset_xy, clarity: float, depth: float, detailed: bool,
               under: float = 2.0, along: float = 1.0) -> bpy.types.Mesh:
    """The water round the box: a closed ring (outer box = the box grown by ``CUT_GROW`` x the clarity, the box as
    its hole) from ``under`` m under the seabed to ``CUT_TOP`` under the water, normals out of the water. Point attribute
    ``fr_dtop`` = metres under the ring's top, face attribute ``fr_inner`` = 1 on the box's walls."""
    o, u, v = _box_frame(box, offset_xy)
    length, width = float(box["length"]), float(box["width"])
    g = sea_core.CUT_GROW * max(float(clarity), 0.5)
    inner = _rect(o, u, v, length, width)
    outer = _rect(o - u * g, u, v, length + 2 * g, width + 2 * g)
    loops_i, loops_o = [], []
    for k in range(4):                      # Detailed: a point every metre, so the top can follow the waves
        a, b = inner[k], inner[(k + 1) % 4]
        n = max(1, int(math.ceil(np.linalg.norm(b - a) / along))) if detailed else 1
        f = np.linspace(0.0, 1.0, n, endpoint=False)[:, None]
        loops_i.append(a + (b - a) * f)
        a2, b2 = outer[k], outer[(k + 1) % 4]
        loops_o.append(a2 + (b2 - a2) * f)
    ri, ro = np.concatenate(loops_i), np.concatenate(loops_o)
    n = len(ri)
    top, bot = -sea_core.CUT_TOP, -float(depth) - under
    pts = np.concatenate([np.column_stack([ro, np.full(n, top)]), np.column_stack([ri, np.full(n, top)]),
                          np.column_stack([ro, np.full(n, bot)]), np.column_stack([ri, np.full(n, bot)])])
    OT, IT, OB, IB = 0, n, 2 * n, 3 * n
    faces, inner_flag = [], []
    for i in range(n):
        j = (i + 1) % n
        faces += [(OB + i, OB + j, OT + j, OT + i),        # outer wall: out
                  (IB + i, IT + i, IT + j, IB + j),        # the box's wall: into the box
                  (OT + i, OT + j, IT + j, IT + i),        # top: up
                  (OB + i, IB + i, IB + j, OB + j)]        # bottom: down
        inner_flag += [0.0, 1.0, 0.0, 0.0]
    m = _Mesh()
    m._add(pts, faces, 0)
    me = m.to_mesh(name)
    at = me.attributes.new("fr_dtop", "FLOAT", "POINT")
    at.data.foreach_set("value", np.concatenate([np.zeros(2 * n), np.full(2 * n, top - bot)]).astype(np.float32))
    fa = me.attributes.new("fr_inner", "FLOAT", "FACE")
    fa.data.foreach_set("value", np.array(inner_flag, np.float32))
    return me


def _soil_mesh(name: str, box, offset_xy, depth: float, pit: float, along: float = 0.0) -> bpy.types.Mesh:
    """The soil section (task 0148): the box's four walls from ``GROUND_TOP`` over the seabed (its ripples) down to
    ``pit`` m under it and its floor, faces into the box. In the water ring's frame (z 0 = the water's surface).
    ``along``: a point every so many metres, so the top edge can follow the detailed floor (task 0805)."""
    o, u, v = _box_frame(box, offset_xy)
    length, width = float(box["length"]), float(box["width"])
    c = _rect(o, u, v, length, width)
    if along > 0.0:
        c = np.concatenate([a + (b - a) * np.linspace(0.0, 1.0, max(1, int(math.ceil(np.linalg.norm(b - a) / along))),
                                                      endpoint=False)[:, None]
                            for a, b in zip(np.array(c), np.roll(np.array(c), -1, 0))])
    n = len(c)
    z0, z1 = -float(depth) + sea_core.GROUND_TOP, -float(depth) - float(pit)
    pts = np.array([(*p, z) for z in (z0, z1) for p in c], float)            # 0..n-1 top, then the bottom
    faces = [(n + i, i, (i + 1) % n, n + (i + 1) % n) for i in range(n)]       # walls: into the box
    faces.append(tuple(range(n, 2 * n)))                                        # floor: up (corners go anticlockwise)
    m = _Mesh()
    m._add(pts, faces, 0)
    return m.to_mesh(name)


def _cut_water_material(clarity: float, weather: bool) -> bpy.types.Material:
    """The ring's water: see-through surface with a thin bright line along the top of the box's walls; inside a
    homogeneous volume that absorbs (sigma = 3 / clarity) and glows in the water's colour x the light (so whatever
    lies behind a wall fades into the water's colour, ``core.sea.seen_through``). The light: Weather & time's
    ``day`` and ``clouds`` channels, else the Value node ``fr_light`` (set from the sky settings)."""
    sigma = sea_core.absorption(clarity)
    name = f"{MAT_PREFIX}sea cut water {float(clarity):.2f}{' weather' if weather else ''}"
    mat = bpy.data.materials.get(name)
    if mat is not None and mat.get("fr_env_version") == MAT_VERSION:
        return mat
    if mat is None:
        mat = bpy.data.materials.new(name)
    try:
        mat.use_nodes = True
    except Exception:
        pass
    t = _NT(mat)
    b = _NB(t.nt)
    if weather:
        def channel(n):
            return b.new("ShaderNodeAttribute", attribute_type="VIEW_LAYER",
                         attribute_name=weather_core.prop(n)).outputs["Fac"]
        day = b.math("MINIMUM", b.math("MAXIMUM", channel("day"), 0.0), 1.0)
        clouds = b.math("MINIMUM", b.math("MAXIMUM", channel("clouds"), 0.0), 1.0)
        light = b.math("MULTIPLY_ADD", day, b.math("MULTIPLY_ADD", clouds, -(1.0 - sea_core.OVERCAST_LIGHT), 1.0),
                       sea_core.NIGHT_LIGHT)
    else:
        lv = b.new("ShaderNodeValue")
        lv.name = "fr_light"
        lv.outputs[0].default_value = 1.0
        light = lv.outputs[0]
    # volume: absorption + glow (strength sigma x light): seen = behind T + colour (1 - T)
    absorb = b.new("ShaderNodeVolumeAbsorption")
    absorb.inputs["Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    absorb.inputs["Density"].default_value = sigma
    glow = b.new("ShaderNodeEmission")
    glow.inputs["Color"].default_value = (*sea_core.UNDERWATER, 1.0)
    b.put(glow.inputs["Strength"], b.math("MULTIPLY", light, sigma))
    add = b.new("ShaderNodeAddShader")
    b.put(add.inputs[0], absorb.outputs[0])
    b.put(add.inputs[1], glow.outputs[0])
    # surface: clear, a thin bright line along the top of the box's walls (where the water was cut)
    dtop = b.new("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name="fr_dtop").outputs["Fac"]
    inner = b.new("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name="fr_inner").outputs["Fac"]
    line = b.math("MULTIPLY", b.ramp(dtop, 0.0, sea_core.CUT_EDGE, 0.85, 0.0, smooth=True),
                  b.math("GREATER_THAN", inner, 0.5))
    edge = b.new("ShaderNodeEmission")
    edge.inputs["Color"].default_value = (0.55, 0.80, 0.78, 1.0)
    b.put(edge.inputs["Strength"], b.math("MULTIPLY", light, 1.4))
    clear = b.new("ShaderNodeBsdfTransparent")
    # the walls darken with depth (less light down there): what lies behind them shows through, dimmer
    dark_k, dark_d = sea_core.CUT_DARK
    dim = b.math("MULTIPLY", b.ramp(dtop, 0.0, dark_d, 0.0, dark_k, smooth=True), b.math("GREATER_THAN", inner, 0.5))
    shade = b.new("ShaderNodeEmission")
    shade.inputs["Color"].default_value = (*(c * 0.25 for c in sea_core.UNDERWATER), 1.0)
    b.put(shade.inputs["Strength"], light)
    wall = b.new("ShaderNodeMixShader")
    b.put(wall.inputs["Fac"], dim)
    b.put(wall.inputs[1], clear.outputs[0])
    b.put(wall.inputs[2], shade.outputs[0])
    mix = b.new("ShaderNodeMixShader")
    b.put(mix.inputs["Fac"], line)
    b.put(mix.inputs[1], wall.outputs[0])
    b.put(mix.inputs[2], edge.outputs[0])
    out = b.new("ShaderNodeOutputMaterial")
    b.put(out.inputs["Surface"], mix.outputs[0])
    b.put(out.inputs["Volume"], add.outputs[0])
    try:
        mat.volume_intersection_method = "ACCURATE"          # EEVEE: the ring is not convex (it has a hole)
    except (AttributeError, TypeError):
        pass
    for owner in (mat, getattr(mat, "cycles", None)):
        if owner is not None and hasattr(owner, "emission_sampling"):
            owner.emission_sampling = "NONE"         # the glow is the water's colour, it lights nothing
            break
    mat["fr_env_version"] = MAT_VERSION
    mat["fr_env"] = "sea_cut"
    mat["fr_clarity"] = float(clarity)
    mat["fr_sigma"] = float(sigma)
    return mat


def _light_now(s) -> float:
    """The light under water without Weather & time (``core.sea.sky_light``)."""
    return sea_core.sky_light(float(s.light_strength), s.sky_weather == "OVERCAST", float(s.sun_elevation))


def _build_under_water(s, col, root, sea_ob, level: float, detailed: bool, near: float, swell, wind) -> None:
    """The seabed (always), with the cut-away the ring of water round the box (and in Detailed the rippled patch and
    the stones). Called at the end of ``_build_sea`` on the open sea."""
    scene = s.id_data
    depth = float(s.sea_depth)
    cut = bool(s.sea_cutaway)
    box = _box_for(scene, s, root) if cut else None
    offset = (float(root.location.x), float(root.location.y))
    rich = detailed and cut
    ground = ground_wanted(s) and cut
    floor = ocean_floor.make(s, col, root, level, box, ground) if ocean_floor.wanted(s) else None     # task 0805
    st = floor.get("stones") if floor else None
    if floor:
        bed = floor["bed"]
    else:
        ocean_floor.drop_shapes()
        me = _seabed_mesh("FR Sea: seabed", box, offset, rich)
        me.materials.append(_seabed_material(ground))
        bed = _new_object("FR Sea: seabed", me, "seabed", col, root)
        bed.location.z = level - depth
        bed["fr_seabed_bump"] = 0.0 if rich else 1.0
        ocean_floor.set_light(bed, s, box)
        follow_seabed_motion(bed)
    if rich and not floor:
        st = _new_object("FR Sea: stones", _stones_mesh("FR Sea: stones", box, offset), "stones", col, root)
        st.data.materials.append(_stone_material(ground))
        st.location.z = level - depth
        ocean_floor.set_light(st, s, box)
        follow_seabed_motion(st)
    if not cut:
        return
    _set_cut_attrs(sea_ob, box)
    pit = ground_depth_now(root, level, depth) if ground else None
    if ground:                                    # task 0148: the cut goes on into the ground
        _set_cut_attrs(bed, box)
        if st is not None:
            _set_cut_attrs(st, box)
        sm = _soil_mesh("FR Sea: soil section", box, offset, depth, pit, ocean_floor.RIM_STEP if floor else 0.0)
        sm.materials.append(_soil_material())
        soil = _new_object("FR Sea: soil section", sm, "soil", col, root)
        soil.location = sea_ob.location
        soil["fr_soil_top"] = float(root.location.z + level - depth)      # world z of the seabed
        soil["fr_soil_depth"] = float(pit)
        if floor:
            ocean_floor.rim(soil, floor, -depth + sea_core.GROUND_TOP, 0.02)
    for ob in col.objects:
        if ob.get(TAG) == "hull_foam":
            _set_cut_attrs(ob, box)
    _view_cuts(col, box, depth, pit, detailed)
    ring = _new_object("FR Sea: cut-away water", _ring_mesh("FR Sea: cut-away water", box, offset, s.sea_clarity,
                                                            depth, detailed or bool(floor and ground),
                                                            -sea_core.GROUND_TOP if ground else 2.0,
                                                            ocean_floor.RIM_STEP if floor and ground else 1.0),
                       "sea_cut", col, root)
    ring.data.materials.append(_cut_water_material(s.sea_clarity, _weather_on(s)))
    ring.location = sea_ob.location
    # only what the camera sees through the walls: no shadows, no light bounced off it
    (ring.visible_camera, ring.visible_diffuse, ring.visible_glossy, ring.visible_transmission,
     ring.visible_shadow) = (True, False, False, True, False)
    if hasattr(ring, "visible_volume_scatter"):
        ring.visible_volume_scatter = False
    if detailed:                                   # the walls' top follows the waves (the sea's own modifier)
        mod = ring.modifiers.new("Waves", "NODES")
        own, chop = own_waves(s, wind)
        label = f"spec {_spec_hash(sea_spec(s))}" if sea_spec(s) is not None else s.sea_state.lower()
        mod.node_group = _waves_group(label, own + [tuple(float(v) for v in w) for w in swell], chop,
                                      bool(s.sea_moving), near, _fine(s))
    if floor and ground:                           # its lower edge follows the detailed floor
        ocean_floor.rim(ring, floor, -depth + sea_core.GROUND_TOP, 0.0)
    root["fr_seacut_box"] = json.dumps(box)


def _under_water_values(s, into: dict, level: float, detailed: bool, near: float, swell, wind) -> None:
    """Task 0554 (``_sea_values``): the seabed and its stones at the water depth now; with the cut-away (Detailed) its
    ring's waves get the sea's new numbers (the same group as the sea's own, ``_waves_group``)."""
    z = level - float(s.sea_depth)
    for role in ("seabed", "stones"):
        ob = into.get(role)
        if ob is not None and abs(ob.location.z - z) > 1e-9:
            ob.location.z = z
            ob[ocean_floor.LIGHT] = ocean_floor.light_of(s)      # (only without the cut-away)
    ring = into.get("sea_cut")
    mod = ring.modifiers.get("Waves") if ring is not None and detailed else None
    if mod is not None:
        own, chop = own_waves(s, wind)
        label = f"spec {_spec_hash(sea_spec(s))}" if sea_spec(s) is not None else s.sea_state.lower()
        ng = _waves_group(label, own + [tuple(float(v) for v in w) for w in swell], chop, bool(s.sea_moving), near,
                          _fine(s))
        if mod.node_group != ng:
            mod.node_group = ng


def _update_under_water(scene, s, root) -> None:
    """Live (no rebuild): the seabed follows "FR seabed motion"; the water's light follows the sky settings."""
    if root is None or root.get("fr_kind") != "SEA":
        return
    refresh_seabed_motion()
    if ocean_floor.wanted(s):
        ocean_floor.refresh_ways(scene)          # task 0805: a cable placed or built since
    light = _light_now(s)
    for ob in _objects(scene):
        if ob.get(TAG) != "sea_cut" or ob.type != "MESH":
            continue
        for mat in ob.data.materials:
            node = mat.node_tree.nodes.get("fr_light") if mat is not None and mat.node_tree else None
            if node is not None and abs(node.outputs[0].default_value - light) > 1e-6:
                node.outputs[0].default_value = light


# =============================================================================
# the ground of a 360° photo
# =============================================================================


def _irradiance(img) -> tuple[float, float, float]:
    """Light falling on flat ground from the photo's upper half (per colour), at strength 1.

    The photo's ground is shown as a matte floor whose colour is photo × π / this, so where no
    shadow falls it looks exactly like the photo, and the machine's shadow darkens it."""
    key = f"{bpy.path.abspath(img.filepath)}|{img.size[0]}x{img.size[1]}"
    if img.get("fr_irr_key") == key:
        return tuple(img["fr_irr"])
    w, h = img.size
    work = img
    if w > 1024:
        work = img.copy()
        work.scale(1024, 512)
        w, h = 1024, 512
    px = np.empty(w * h * 4, dtype=np.float32)
    work.pixels.foreach_get(px)
    if work is not img:
        bpy.data.images.remove(work)
    px = px.reshape(h, w, 4)[:, :, :3].astype(np.float64)
    v = (np.arange(h) + 0.5) / h
    lat = (v - 0.5) * math.pi
    weight = np.where(lat > 0, np.sin(lat) * np.cos(lat), 0.0) * (math.pi / h) * (2 * math.pi / w)
    e = (px * weight[:, None, None]).sum(axis=(0, 1))
    e = tuple(float(max(x, 1e-4)) for x in e)
    img["fr_irr"] = e
    img["fr_irr_key"] = key
    return e


def _photo_direction(t: _NT, origin_z: float):
    """Direction from the photo's camera point (above the floor centre) to the shaded point."""
    geo = t.node("ShaderNodeNewGeometry")
    sub = t.node("ShaderNodeVectorMath", _operation="SUBTRACT", Vector=geo.outputs["Position"])
    sub.name = "fr_origin"
    sub.inputs[1].default_value = (0.0, 0.0, origin_z)
    norm = t.node("ShaderNodeVectorMath", _operation="NORMALIZE", Vector=sub.outputs["Vector"])
    mapping = t.node("ShaderNodeMapping", Vector=norm.outputs["Vector"])
    mapping.name = "fr_turn"
    env = t.node("ShaderNodeTexEnvironment")
    env.name = "fr_photo"
    t.link(mapping.outputs["Vector"], env.inputs["Vector"])
    return env


def _photo_materials(s, img):
    dome = bpy.data.materials.get(MAT_PREFIX + "photo dome") or bpy.data.materials.new(MAT_PREFIX + "photo dome")
    ground = bpy.data.materials.get(MAT_PREFIX + "photo ground") or bpy.data.materials.new(MAT_PREFIX + "photo ground")
    for mat in (dome, ground):
        try:
            mat.use_nodes = True
        except Exception:
            pass
    t = _NT(dome)
    env = _photo_direction(t, 0.0)
    em = t.node("ShaderNodeEmission")
    em.name = "fr_strength"
    t.link(env.outputs["Color"], em.inputs["Color"])
    _output(t, em.outputs[0], one_sided=True, cutaway=False)
    dome.use_backface_culling = True
    t = _NT(ground)
    env = _photo_direction(t, 0.0)
    scale = t.node("ShaderNodeVectorMath", _operation="MULTIPLY", Vector=env.outputs["Color"])
    scale.name = "fr_albedo"
    diff = t.node("ShaderNodeBsdfDiffuse")
    t.link(scale.outputs["Vector"], diff.inputs["Color"])
    _output(t, diff.outputs[0], cutaway=False)
    for mat in (dome, ground):
        mat["fr_env"] = "photo"
    return dome, ground


def _photo_update(s) -> None:
    """Photo, turn, strength and height in the dome and ground materials (no rebuild)."""
    path = _photo_path(s)
    if not path:
        return
    from . import world
    img = world._load_hdri(path)
    if img is None:
        return
    e = _irradiance(img)
    for name in ("photo dome", "photo ground"):
        mat = bpy.data.materials.get(MAT_PREFIX + name)
        if mat is None:
            continue
        nodes = mat.node_tree.nodes
        if nodes["fr_photo"].image != img:
            nodes["fr_photo"].image = img
        turn = (0.0, 0.0, math.radians(s.light_rotation))
        if tuple(nodes["fr_turn"].inputs["Rotation"].default_value) != turn:
            nodes["fr_turn"].inputs["Rotation"].default_value = turn
        origin = (0.0, 0.0, s.photo_height)
        if tuple(nodes["fr_origin"].inputs[1].default_value) != origin:
            nodes["fr_origin"].inputs[1].default_value = origin
        if "fr_strength" in nodes and nodes["fr_strength"].inputs["Strength"].default_value != s.light_strength:
            nodes["fr_strength"].inputs["Strength"].default_value = s.light_strength
        if "fr_albedo" in nodes:
            alb = tuple(math.pi / x for x in e)
            if tuple(nodes["fr_albedo"].inputs[1].default_value) != alb:
                nodes["fr_albedo"].inputs[1].default_value = alb


def _build_photo(scene, s, root, col, size) -> float:
    """A dome around the scene with the photo on it, its lower part flattened onto the floor."""
    from . import world
    img = world._load_hdri(_photo_path(s))
    radius = max(40.0, 3.0 * float(max(size)))
    h = max(0.05, s.photo_height)
    dome_mat, ground_mat = _photo_materials(s, img)
    # dome: the part of a sphere around the photo's camera point that is above the floor
    n, m = 64, 24
    c = np.array([0.0, 0.0, h])
    lat0 = math.asin(-h / radius)
    pts, faces = [], []
    for j in range(m + 1):
        lat = lat0 + (math.pi / 2 - lat0) * j / m
        for i in range(n):
            lon = 2 * math.pi * i / n
            pts.append(c + radius * np.array((math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon),
                                               math.sin(lat))))
    for j in range(m):
        a, b = j * n, (j + 1) * n
        faces += [(a + i, b + i, b + (i + 1) % n, a + (i + 1) % n) for i in range(n)]   # normals inwards
    mesh = _Mesh()
    mesh._add(pts, faces, 0, smooth=True)
    me = mesh.to_mesh("FR Photo dome")
    me.materials.append(dome_mat)
    _new_object("FR Photo dome", me, "photo_dome", col, root)
    # ground: a disc on the floor, out to where the dome meets it
    rg = radius * math.cos(lat0)
    rings = [0.0] + list(np.geomspace(0.5, rg, 24))
    pts = [np.zeros(3)]
    for r in rings[1:]:
        for i in range(n):
            lon = 2 * math.pi * i / n
            pts.append(np.array((r * math.cos(lon), r * math.sin(lon), 0.0)))
    faces = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
    for j in range(len(rings) - 2):
        a, b = 1 + j * n, 1 + (j + 1) * n
        faces += [(a + i, b + i, b + (i + 1) % n, a + (i + 1) % n) for i in range(n)]
    mesh = _Mesh()
    mesh._add(pts, faces, 0)
    me = mesh.to_mesh("FR Photo ground")
    me.materials.append(ground_mat)
    _new_object("FR Photo ground", me, "photo_ground", col, root)
    _photo_update(s)
    return radius * 2.5


# =============================================================================
# props for scale
# =============================================================================


def props(scene=None) -> list:
    col = bpy.data.collections.get(PROPS_COLLECTION)
    if col is None:
        return []
    return [ob for ob in col.objects if ob.get(PROP_TAG)]


def add_prop(scene, kind: str, at=None) -> bpy.types.Object:
    """Put a prop next to the machine (in a row along its right-hand side, on the floor), or at ``at`` (a matrix, task 0927: nothing of
    the machine is measured for that)."""
    from . import logic, props_scale
    label = S.PROPS[kind][0]
    me = props_scale.make_mesh(kind, label, dict(props_detail.PERSON_DEFAULTS) if kind == "PERSON" else {},
                               scene=scene)
    ob = bpy.data.objects.new(label, me)
    _collection(scene, PROPS_COLLECTION).objects.link(ob)
    ob[PROP_TAG] = kind
    props_scale.ensure_modifier(ob, scene)      # task 0155: detailed near the camera, light far away
    if at is not None:
        ob.matrix_world = at
        ob.hide_render = ob.hide_viewport = not scene.fresing.props_visible
        return ob
    mn, mx = logic.cached_bounds(scene)
    existing = props(scene)
    sizes = []
    for p in existing:
        sx, sy, _sz = _prop_size(p[PROP_TAG]) if p.get(PROP_TAG) in S.PROPS else (1.0, 1.0, 1.0)
        sizes.append((sx, sy))
    index_new = existing.index(ob)
    x, y = S.prop_spot(index_new, (float(mn[0]), float(mx[0]), float(mn[1]), float(mx[1])), sizes)
    ob.location = (x, y, floor_height(scene))
    show = scene.fresing.props_visible
    ob.hide_render = not show
    ob.hide_viewport = not show
    return ob


_SIZES: dict = {}


def _prop_size(kind):
    if kind not in _SIZES:
        _SIZES[kind] = S.prop_size(kind)
    return _SIZES[kind]


def set_props_visible(scene, visible: bool) -> None:
    for ob in props(scene):
        if ob.hide_render == visible:
            ob.hide_render = not visible
        if ob.hide_viewport == visible:
            ob.hide_viewport = not visible


def remove_props(scene) -> int:
    objs = props(scene)
    meshes = {ob.data for ob in objs if ob.data is not None}
    n = len(objs)
    if objs:
        bpy.data.batch_remove(objs)
    orphans = [me for me in meshes if me.users == 0]
    if orphans:
        bpy.data.batch_remove(orphans)
    return n


def put_props_on_floor(scene) -> None:
    z = floor_height(scene)
    for ob in props(scene):
        ob.location.z = z
