"""Saved states: poses, exploded views, visibility sets and scenes ("shots").

* Pose        joint values + free moves of subassemblies (by stable part ID)
* Visibility  which subassemblies / parts are hidden
* Scene       paint scheme + pose + visibility + camera + background + image size,
              switched in one click (stored as ``scene.fresing.shots``)

Free moves are stored as a matrix relative to the part's rest position, so they
survive re-parenting by joints and re-imports.
"""

from __future__ import annotations

import functools
import json
from types import SimpleNamespace

import bpy
from mathutils import Matrix, Vector

from . import build, joints, logic

_joints = joints        # (``capture_pose`` / ``save_pose`` take a ``joints`` argument, task 0686)
from ..core import sea_types as _sea_types
from ..core import surroundings as _env
from ..core import underwater as _under
from ..core import units
from ..core.view_colours import OLDER

# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------


def by_uid(scene) -> dict:
    out = {}
    for ob in scene.objects:
        if ob.get(build.PROP_KIND) in build.MODEL_KINDS:
            out.setdefault(ob.get(build.PROP_UID, ob.name), ob)
    return out


def _unique(collection, base: str) -> str:
    names = {x.name for x in collection}
    if base not in names:
        return base
    n = 2
    while f"{base} {n}" in names:
        n += 1
    return f"{base} {n}"


# ---------------------------------------------------------------------------
# poses
# ---------------------------------------------------------------------------


def capture_pose(scene, pose, joints=None, places: bool = True, objs=None) -> None:
    """Store the current joint values and free moves into a pose item.

    Only joints that move by themselves: a joint that follows another one gets its place from it. A joint that a closed ring
    works out is stored too (task 0857f): a ring can often be closed two ways, and the user may take that joint later.
    Task 0686: ``joints`` = the names of the joints to store (one crane's; None: every joint); ``places`` False = no
    free moves read (a model's own pose); ``objs`` = the free moves of these objects only."""
    want = None if joints is None else set(joints)
    pose.joints.clear()
    pose.places.clear()
    for j in scene.fresing.joints:
        if j.follows or (want is not None and j.name not in want):
            continue
        v = pose.joints.add()
        v.joint = j.name
        v.value = _joints.get_value(j)
    if not places:
        return
    if objs is not None:
        objs_by = {ob.name: ob for ob in objs if ob is not None}
    else:
        objs_by = {ob.name: ob for ob in scene.objects}      # one pass: objects.get() searches every time
    for name, delta in _joints.free_moves(scene, objs=None if objs is None else list(objs_by.values())).items():
        ob = objs_by.get(name)
        if ob is None:
            continue
        p = pose.places.add()
        p.uid = ob.get(build.PROP_UID, ob.name)
        p.matrix = build.mat_to_list(delta)


def save_pose(scene, name: str, joints=None, places: bool = True, objs=None):
    """Save (or overwrite) the pose ``name`` from the project as it stands. Task 0686: ``joints``, ``places``, ``objs``
    as ``capture_pose`` – ``places`` False makes it a joints-only pose (a crane's own, ``sheet.make_poses``)."""
    from . import sequence
    sequence.end_preview(scene)          # an Assembly sequence preview's places are not a pose (task 0140)
    s = scene.fresing
    pose = s.poses.get(name)
    if pose is None:
        pose = s.poses.add()
        pose.name = name
    capture_pose(scene, pose, joints=joints, places=places, objs=objs)
    pose.joints_only = not places                    # saved from the whole project: it holds the free moves too
    s.poses_index = list(s.poses).index(pose)
    return pose


def pose_targets(scene, pose) -> tuple[dict, dict]:
    """(joint name -> value, object name -> delta matrix) for a pose."""
    values = {v.joint: v.value for v in pose.joints}
    uids = by_uid(scene)
    deltas = {}
    for p in pose.places:
        ob = uids.get(p.uid)
        if ob is not None:
            deltas[ob.name] = build.list_to_mat(p.matrix)
    return values, deltas


def apply_pose_data(scene, pose, joints_only: bool = False) -> None:
    values, deltas = pose_targets(scene, pose)
    for j in scene.fresing.joints:
        if j.name in values and not j.follows:       # (a pose saved before it followed another; a ring that closes with
            joints.set_value(j, values[j.name])      # these values stands so, else its own joints are worked out again)
    from . import linkages
    linkages.refresh_all(scene)                     # mechanisms follow their drive joint (also with no 3D view)
    if not joints_only and not pose.joints_only:    # a crane's own pose leaves hand-moved parts (task 0214)
        joints.apply_free_moves(scene, deltas, reset_others=True)
    from . import flex
    flex.refresh(scene)                             # hoses and drag chains follow (task 0058; also with no 3D view)
    from . import paths
    paths.refresh(scene)                            # cables too (task 0078)
    scene.fresing.bounds_valid = False


def pose_leaves(scene, pose) -> list[str]:
    """Task 0866d, asked BEFORE the pose is put on: the vehicles on their wheels that are a whole model and were driven
    to another place since (or before) this pose was saved. A whole model stays where it stands (task 0093, as 2 Structure
    > Place has it), so its wheels turn as saved and it does not go along: said in words."""
    if pose is None or not len(scene.fresing.vehicle_rigs):
        return []
    from . import vehicle_rig
    saved = {v.joint: v.value for v in pose.joints}
    out = []
    for rig in scene.fresing.vehicle_rigs:
        if rig.top is None or not rig.top.get(build.PROP_ROOT):
            continue
        if any(k.endswith(".roll") and j.name in saved and abs(saved[j.name] - joints.get_value(j)) > 1e-3
               for k, j in vehicle_rig.joints_of(scene, rig).items()):
            out.append(f"'{rig.name}' stays where it stands: the place of a whole model is not part of a pose or a saved "
                       f"scene (Forward drives it there)")
    return out


def apply_pose(scene, name: str) -> bool:
    pose = scene.fresing.poses.get(name)
    if pose is None:
        return False
    apply_pose_data(scene, pose)
    return True


def reset_pose(scene) -> None:
    """Everything back where the CAD file has it."""
    joints.reset_all(scene)
    from . import linkages
    linkages.refresh_all(scene)
    joints.apply_free_moves(scene, {}, reset_others=True)
    from . import flex
    flex.refresh(scene)
    from . import paths
    paths.refresh(scene)
    scene.fresing.bounds_valid = False


# ---------------------------------------------------------------------------
# exploded views
# ---------------------------------------------------------------------------


def _centre(objs) -> Vector:
    mn, mx = build.world_bounds(objs)
    return Vector(((mn + mx) / 2).tolist())


@logic.reads_hidden        # task 0381a: hidden parts' places too
def explode(scene, target, factor: float, direction: str = "RADIAL", level: str = "CHILDREN") -> int:
    """Move the pieces of ``target`` apart. Returns the number of pieces moved.

    level CHILDREN: the subassemblies/parts directly inside ``target``; PARTS: every part.
    direction RADIAL: away from the centre; X/Y/Z: only along that world axis.
    """
    tree = logic.Tree(scene)
    if level == "PARTS":
        pieces = [d for d in tree.descendants(target) if d.get(build.PROP_KIND) == "part"]
    else:
        pieces = [c for c in tree.children(target) if c.get(build.PROP_KIND) in build.MODEL_KINDS]
    pieces = [p for p in pieces if not p.get(build.PROP_EXCLUDED) and not logic.is_hidden(p)]
    if len(pieces) < 2:
        return 0
    bpy.context.view_layer.update()

    def parts_of(ob):
        if ob.get(build.PROP_KIND) == "part":
            return [ob]
        return [d for d in tree.descendants(ob) if d.get(build.PROP_KIND) == "part"]

    all_parts = [pt for p in pieces for pt in parts_of(p)]
    c0 = _centre(all_parts)
    moves = []
    for p in pieces:
        pts = parts_of(p)
        if not pts:
            continue
        off = (_centre(pts) - c0) * factor
        if direction in ("X", "Y", "Z"):
            axis = {"X": 0, "Y": 1, "Z": 2}[direction]
            off = Vector([off[i] if i == axis else 0.0 for i in range(3)])
        moves.append((p, Matrix.Translation(off) @ p.matrix_world))
    for p, world in moves:                         # all targets computed before anything moves
        parent_world = (p.parent.matrix_world @ p.matrix_parent_inverse) if p.parent else Matrix.Identity(4)
        p.matrix_basis = parent_world.inverted() @ world
    scene.fresing.bounds_valid = False
    return len(moves)


# ---------------------------------------------------------------------------
# visibility sets
# ---------------------------------------------------------------------------


def capture_visibility(scene, vis) -> None:
    """Store what is hidden now. In a built animation, Show/Hide steps hide parts by keys (``fr_anim_hide``), not
    by the ``fr_hidden`` flag: what the frame shows counts (bug hunt row 7). Only the top of a hidden branch is
    stored, as hiding it hides everything below."""
    vis.hidden.clear()
    hidden = []
    keyed = False
    for ob in scene.objects:
        if ob.get(build.PROP_KIND) not in build.MODEL_KINDS:
            continue
        if ob.get("fr_anim_hide"):
            keyed = True
            if ob.hide_render:
                hidden.append(ob)
        elif logic.is_hidden(ob):
            hidden.append(ob)
    if keyed:
        names = {ob.name for ob in hidden}

        def covered(ob) -> bool:
            p, n = ob.parent, 0
            while p is not None and n < 256:
                if p.name in names:
                    return True
                p, n = p.parent, n + 1
            return False

        hidden = [ob for ob in hidden if not covered(ob)]
    for ob in hidden:
        vis.hidden.add().uid = ob.get(build.PROP_UID, ob.name)


def save_visibility(scene, name: str):
    s = scene.fresing
    vis = s.visibility_sets.get(name)
    if vis is None:
        vis = s.visibility_sets.add()
        vis.name = name
    capture_visibility(scene, vis)
    s.visibility_index = list(s.visibility_sets).index(vis)
    return vis


def show_all(scene) -> None:
    logic.show_every(scene)
    scene.fresing.bounds_valid = False


def hidden_objects(scene, vis) -> list:
    uids = by_uid(scene)
    return [uids[h.uid] for h in vis.hidden if h.uid in uids]


def apply_visibility_data(scene, vis) -> None:
    show_all(scene)
    tree = logic.Tree(scene)
    logic.set_hidden_many(hidden_objects(scene, vis), True, tree)
    scene.fresing.bounds_valid = False


def apply_visibility(scene, name: str) -> bool:
    vis = scene.fresing.visibility_sets.get(name)
    if vis is None:
        return False
    apply_visibility_data(scene, vis)
    return True


# ---------------------------------------------------------------------------
# scenes ("shots")
# ---------------------------------------------------------------------------

WORLD_KEYS = ("background", "background_color", "lighting", "hdri_path", "light_hdri_path", "light_rotation",
              "light_strength", "sun_elevation", "exposure", "floor", "floor_offset", "floor_use_own_color",
              "floor_color",
              # surroundings and props (task 0016)
              "env_detail", "env_floor", "sea_state", "sea_foam", "sea_moving", "water_level", "sea_under_look", "sea_uw_sight", "sea_uw_bright", "sea_uw_contrast",
              "sea_uw_hue", "sea_uw_strong", "sea_uw_deep", "sea_uw_glow", "sea_uw_beams", "sea_uw_dance", "sea_uw_bits",
              "photo_ground", "photo_height",
              "props_visible", "operator_visible",
              # weather of the sky (task 0017)
              "sky_weather",
              # weather and time of day (task 0109): the whole Weather & time panel
              "weather",
              # what the vessel does (task 0154): Vessel at work's setting (not its thruster list)
              "vessel_work")
# Task 0866d: the sea's other choices (ocean type and its controls, depth, clarity, ocean floor, cut-away) are not named
# one by one: ``sea_names`` / ``sea_group`` read them from the settings themselves, so a later one comes along by itself.
# What a saved scene does not keep, with the reason (tests/test_saved_scene_sea.py fails on one with neither):
LEFT_OUT = {
    "water_suggested": "the app's note of the level it put in for a hull; the level itself is kept",
    "water_keel": "the same note: how much of that level lies under the keel",
    "vessel_work.thrusters_index": "which row of the thruster list is picked",
    "env_show_in_view": "how the window shows the project while you work, not the picture",
    "sea.state_code": "worked out from the wave height",
    "sea.bake_project": "the folder name of the project's own fine seas, the same for every scene",
    "weather.change_to": "what the next 'Change to' step gets, not the weather shown",
    "weather.change_seconds": "what the next 'Change to' step gets, not the weather shown",
    "weather.real_clock": "real_hour typed as a clock time",
    "weather.real_to_clock": "real_to_hour typed as a clock time",
    "weather.real_arrow": "the north arrow in the window, not in the picture",
}
OUTPUT_KEYS = ("out_format", "out_resolution", "out_orientation", "out_dpi", "out_use_bleed", "out_bleed_mm",
               "out_custom_w", "out_custom_h", "out_file_type", "quality")
OUTDOOR = ("SKY", "HDRI", "DECK", "QUAY")    # task 0638: the backgrounds that have a Look (Real / Plain)
CURRENT = "__current__"      # "use what the scene shows now" (stored inside the scene item)


def _plain(v):
    if isinstance(v, (int, float, str, bool)):
        return v
    try:
        return [float(x) for x in v]
    except TypeError:
        return str(v)


WEATHER_KEYS = ("enabled", "preset", "hour", "use_date", "day", "latitude", "north", "clouds", "low_clouds",
                "visibility", "rain", "drop_size", "wet", "snow", "snow_cover", "wind", "wind_from", "wind_ref",
                "floodlights", "flood_strength", "spray", "flag", "vessel_speed",
                "lightning", "flash_still", "mist", "hail", "heat", "bow",
                # task 0863e: the real sun for a place and a date
                "real_sun", "real_place", "real_known", "real_lat", "real_lon", "real_day", "real_month", "real_year",
                "real_hour", "real_zone", "real_offset", "real_north", "real_film", "real_to_hour", "real_took_on")
# task 0299: what a scene saved before these existed means by them (none of it): a start scene puts them back too
WEATHER_LATER = {"lightning": 0.0, "flash_still": False, "mist": 0.0, "hail": 0.0, "heat": 0.0, "real_sun": False}
REAL_SILENT = ("real_place", "real_known", "real_took_on")      # follow from the others: not named in a warning
VESSEL_WORK_NAMES = {"mode": "The vessel", "side": "Push / turn to", "thrust": "Thrust",
                     "trail": "Trail", "trail_from": "Trail from current"}    # (task 0154)


VESSEL_WORK_KEYS = ("mode", "side", "thrust", "trail", "trail_from")      # what the vessel does (task 0154): saved with the scene

# what Build puts back from the start scene and says so when it differs (task 0160, bug hunt 0147 row 12): the sea,
# the water and Weather & time (vessel speed included). Key -> its name in a warning.
BUILD_KEYS = {"sea_state": "Sea", "water_level": "Water level", "sea_foam": "Foam", "sea_moving": "Moving waves",
              "sea_under_look": "Look under water", **{k.prop: k.name for k in _under.SLIDERS},      # task 0841
              # task 0452 (B6 row 2): the background and the light look are put back too – and said so
              "background": "Background", "lighting": "Light", "sky_weather": "Sky"}
LOOK_KEYS = ("lighting", "sky_weather")        # what the Light look buttons set besides the background (task 0452)
LOOK_SETS = ("background", "background_color", "lighting", "sky_weather", "light_rotation", "light_strength",
             "sun_elevation", "exposure", "floor")      # everything a light look sets: saved into a start scene together
WEATHER_NAMES = {"enabled": "Weather", "preset": "Weather", "hour": "Time of day", "use_date": "Date", "day": "Day",
                 "latitude": "Latitude", "north": "North", "clouds": "Clouds", "low_clouds": "Low clouds",
                 "visibility": "Visibility", "rain": "Rain", "drop_size": "Drop size", "wet": "Wet surfaces",
                 "snow": "Snow", "snow_cover": "Snow cover", "wind": "Wind", "wind_from": "Wind from",
                 "wind_ref": "Wind measured", "floodlights": "Floodlights", "flood_strength": "Floodlight strength",
                 "spray": "Spray", "flag": "Flag", "vessel_speed": "Vessel speed", "lightning": "Lightning",
                 "flash_still": "Flash in the picture", "bow": "Bow points", "mist": "Sea mist", "hail": "Hail", "heat": "Heat",
                 "real_sun": "Real sun", "real_lat": "Place", "real_lon": "Place", "real_day": "Day",
                 "real_month": "Month", "real_year": "Year", "real_hour": "Clock time", "real_zone": "Clock",
                 "real_offset": "Hours ahead of UTC", "real_north": "North", "real_film": "Time runs in the film",
                 "real_to_hour": "Until"}


def _group(name: str = ""):
    """The settings of ``scene.fresing`` (or of its group ``name``) as Blender describes them."""
    top = bpy.types.Scene.bl_rna.properties["fresing"].fixed_type
    return (top.properties[name].fixed_type if name else top).properties


def _choices(name: str = "") -> list:
    """Those of them a project stores as a value: no lists, no groups, not the shown twins in the user's unit."""
    from . import units_fields
    top = bpy.types.Scene.bl_rna.properties["fresing"].fixed_type
    group = top.properties[name].fixed_type if name else top
    return [p for p in group.properties if p.identifier not in ("rna_type", "name") and not p.is_readonly
            and p.type not in ("POINTER", "COLLECTION") and not units_fields.is_twin(group.identifier, p.identifier)]


@functools.lru_cache(maxsize=1)
def sea_names() -> tuple:
    """The sea's settings on ``scene.fresing`` that ``WORLD_KEYS`` does not name (task 0866d), in their own order (the
    cut-away's ground after the cut-away, whose own update may switch it on)."""
    return tuple(p.identifier for p in _choices() if p.identifier.startswith(("sea_", "water_"))
                 and p.identifier not in WORLD_KEYS and p.identifier not in LEFT_OUT
                 and p.identifier != "water_edge")      # (task 0864a: ``settings_json`` keeps it, only once it was chosen)


@functools.lru_cache(maxsize=1)
def sea_group() -> tuple:
    """The settings of ``scene.fresing.sea`` (the ocean type and its controls)."""
    return tuple(p.identifier for p in _choices("sea") if "sea." + p.identifier not in LEFT_OUT)


def sea_data(s) -> dict:
    """Every choice of the sea and its floor that ``WORLD_KEYS`` does not name, as a saved scene and a template keep it."""
    return {**{k: _plain(getattr(s, k)) for k in sea_names()}, "sea": {k: _plain(getattr(s.sea, k)) for k in sea_group()}}


def put_sea_group(s, data) -> None:
    """The ocean type and its controls as saved, without one build per value (the caller builds the sea once)."""
    from . import sea_settings
    if not isinstance(data, dict):
        return
    with sea_settings.quiet():
        for k in sea_group():
            if k in data:
                try:
                    setattr(s.sea, k, data[k])
                except (TypeError, ValueError):
                    pass


def water_follows(scene) -> None:
    """After a saved sea was put in and built: a cable into the sea lies on the seabed as it is now."""
    if len(scene.fresing.cables):
        from . import paths_sea
        paths_sea.water_changed(scene)


def before_the_sea(data) -> bool:
    """A saved scene or a template that shows a sea but was saved before the sea was kept."""
    return data.get("background") in _env.SEA_KINDS and "sea" not in data


_TOLD: set = set()           # (file, scene, saved scene) whose missing sea was said, this session


def _enum_name(key: str, v) -> str:
    """The word the panel shows for a stored choice ('DECK' -> 'Vessel deck'); '' when ``key`` is no choice."""
    try:
        group = bpy.types.Scene.bl_rna.properties["fresing"].fixed_type
        *path, last = key.split(".")
        for p in path:
            group = group.properties[p].fixed_type
        prop = group.properties[last]
        return prop.enum_items[v].name if prop.type == "ENUM" else ""
    except (KeyError, AttributeError, TypeError):
        return ""


def distance_words(m: float) -> str:
    """'150 m', '1.5 km', '15 km' – never '1.5e+04' (task 0452)."""
    m = float(m)
    if m < 1000.0:
        return units.show(m, "distance", mdec=0, unit="m" if units.current().system == "metric" else None)
    if units.current().system != "metric":
        return units.show(m, "distance", mdec=1)
    return units.show(m, "distance", unit="km", mdec=1 if m < 10000.0 else 0)


def _shown_value(key: str, v) -> str:
    if key == "ship":
        from ..core import ship_setup
        return _ship().words(ship_setup.from_data(json.loads(v)))
    if isinstance(v, bool):
        return "on" if v else "off"
    if isinstance(v, str) and _enum_name(key, v):
        return _enum_name(key, v)
    if key in ("sea_depth", "sea_clarity") or key.startswith("sea_cut_"):
        return units.show(float(v), "distance", mdec=1)
    if key == "sea_floor_much":
        return f"{v:.0%}"
    if isinstance(v, float) and key == "weather.visibility":
        return distance_words(v)
    if isinstance(v, float):
        text = f"{v:.4g}" if abs(v) < 1e4 else f"{v:.0f}"
        return text + (" m" if key == "water_level" else " kn" if key == "weather.vessel_speed" else "")
    if isinstance(v, list):
        return ", ".join(f"{x:.3g}" for x in v)
    return str(v).replace("_", " ").title() if isinstance(v, str) and v.isupper() else str(v)


def _differs(a, b) -> bool:
    if isinstance(a, float) or isinstance(b, float):
        try:
            return abs(float(a) - float(b)) > 1e-5
        except (TypeError, ValueError):
            return True
    if isinstance(a, list) and isinstance(b, list):
        return len(a) != len(b) or any(abs(float(x) - float(y)) > 1e-5 for x, y in zip(a, b))
    return a != b


def start_scene_changes(scene, shot_name: str, keys=None) -> list[tuple]:
    """[(key, name, now, in the start scene)]: the sea, water and weather values that the start scene ``shot_name``
    would put back at Build because they differ from what is set now (task 0160). ``keys``: only these (``sea_state``,
    ``water_level``, ``weather`` or ``weather.<name>``); default: all of them. [] when the scene stores none."""
    s = scene.fresing
    shot = s.shots.get(shot_name) if shot_name else None
    if shot is None or not shot.world:
        return []
    try:
        data = json.loads(shot.world)
    except ValueError:
        return []
    out = []
    sky = {"SKY", "SEA", "DECK", "QUAY"}
    for k, name in BUILD_KEYS.items():
        if k == "sky_weather" and s.background not in sky and data.get("background") not in sky:
            continue                             # (no sky seen on either side: Sunny / Overcast changes nothing)
        if k in data and (keys is None or k in keys) and _differs(_plain(getattr(s, k)), data[k]):
            out.append((k, name, _plain(getattr(s, k)), data[k]))
    out += _sea_changes(s, data, keys)
    w = data.get("weather")
    if isinstance(w, dict):
        w = {**WEATHER_LATER, **w}
        now_on = bool(s.weather.enabled)
        then_on = bool(w.get("enabled", now_on))
        for k in WEATHER_KEYS:
            full = f"weather.{k}"
            if k not in w or (keys is not None and full not in keys and "weather" not in keys):
                continue
            if k != "enabled" and not (now_on and then_on):
                continue                         # (weather off on either side: its settings change nothing seen)
            if k in REAL_SILENT or k.startswith("real_") and k != "real_sun" and not (s.weather.real_sun and w["real_sun"]):
                continue                         # task 0863e: the same for the real sun
            now = _plain(getattr(s.weather, k))
            if _differs(now, w[k]):
                out.append((full, WEATHER_NAMES.get(k, k.replace("_", " ").capitalize()), now, w[k]))
    if _shows_ship(data) and _ship().shown(s) and (keys is None or "ship" in keys):     # task 0837b
        now, then = _ship().text_of(s), _ship_text(data.get("ship"))
        if now != then:
            out.append(("ship", "Ship", now, then))
    vw = data.get("vessel_work")                 # what the vessel does (task 0154)
    if isinstance(vw, dict):
        for k in VESSEL_WORK_KEYS:
            full = f"vessel_work.{k}"
            if k not in vw or (keys is not None and full not in keys and "vessel_work" not in keys):
                continue
            now = _plain(getattr(s.vessel_work, k))
            if _differs(now, vw[k]):
                out.append((full, VESSEL_WORK_NAMES[k], now, vw[k]))
    return out


def _sea_changes(s, data, keys=None) -> list[tuple]:
    """Task 0866d: the rows of ``start_scene_changes`` for the ocean type and its controls (``sea.<name>``), the ocean
    floor and the cut-away – only what is seen on either side. ``keys``: "sea" = all of them."""
    then = data.get("sea")
    grounds = {s.background, data.get("background")}
    if not isinstance(then, dict) or not grounds & set(_env.SEA_KINDS):
        return []
    out = []

    def row(k, name, now, was):
        if (keys is None or "sea" in keys or k in keys) and _differs(now, was):
            out.append((k, name, now, was))

    if s.sea.type != then.get("type", s.sea.type):
        row("sea.type", "Ocean type", s.sea.type, then["type"])      # (its controls go with it: not named one by one)
    elif s.sea.type != _sea_types.CUSTOM:
        for k in sea_group():
            if k in then:
                row(f"sea.{k}", _group("sea")[k].name, _plain(getattr(s.sea, k)), then[k])
    for k in sea_names():
        part = "sea_cutaway" if k.startswith("sea_cut_") else "sea_floor" if k.startswith("sea_floor_") else ""
        if k not in data or part and not (getattr(s, part) or data.get(part)) or k != "sea_clarity" and "SEA" not in grounds:
            continue
        name = _group()[k].name
        row(k, f"Cut-away, {name[0].lower()}{name[1:]}" if k.startswith("sea_cut_") else name, _plain(getattr(s, k)), data[k])
    return out


_SEEN: dict = {}             # (file, scene) -> the sea / weather values at the last Build or scene switch (task 0160;
#                              kept in this session only: switching a saved scene leaves no trace on the scene)


def _tracked(scene) -> dict:
    s = scene.fresing
    out = {k: _plain(getattr(s, k)) for k in BUILD_KEYS}
    out.update({f"weather.{k}": _plain(getattr(s.weather, k)) for k in WEATHER_KEYS})
    out.update({f"vessel_work.{k}": _plain(getattr(s.vessel_work, k)) for k in VESSEL_WORK_KEYS})
    out["ship"] = _ship().text_of(s)
    sea = sea_data(s)
    out.update({f"sea.{k}": v for k, v in sea.pop("sea").items()})
    out.update(sea)
    return out


def remember_seen(scene) -> None:
    """The sea and weather values now are not the owner's own changes (a Build, a saved scene switched to)."""
    try:
        _SEEN[(bpy.data.filepath, scene.name)] = _tracked(scene)
    except Exception:  # noqa: BLE001 - only a note for the next Build's warning
        pass


def set_since_seen(scene, changes) -> list[tuple]:
    """Of ``changes``, those the owner made since the last Build or scene switch (all when nothing is known)."""
    seen = _SEEN.get((bpy.data.filepath, scene.name))
    if seen is None:
        return list(changes)
    return [c for c in changes if c[0] not in seen or _differs(c[2], seen[c[0]])]


def start_scene_words(changes) -> str:
    """'Sea Rough → Calm, Vessel speed 6 kn → 3 kn'."""
    parts = [f"{name} {_shown_value(k, now)} → {_shown_value(k, then)}" for k, name, now, then in changes]
    if len(parts) > 4:
        parts = parts[:4] + [f"and {len(parts) - 4} more"]
    return ", ".join(parts)


def start_scene_note(shot_name: str, changes) -> str:
    """The Build warning when the start scene put back values set after the last Build (task 0160)."""
    return (f"Build put back from the start scene '{shot_name}': {start_scene_words(changes)}. To keep your values: "
            f"set them again and press 'Save into start scene' (where you set them), then Build again")


def save_into_start_scene(scene, shot_name: str, keys=None) -> list[str]:
    """Write the sea, water and weather values set now into the start scene ``shot_name`` (only those that differ;
    ``keys`` as in ``start_scene_changes``). Returns the names of what was saved."""
    s = scene.fresing
    shot = s.shots.get(shot_name) if shot_name else None
    if shot is None:
        return []
    changes = start_scene_changes(scene, shot_name, keys)
    if not changes:
        return []
    try:
        data = json.loads(shot.world) if shot.world else {}
    except ValueError:
        data = {}
    if any(k == "weather.enabled" for k, *_r in changes):  # (switched on: every weather value, not only the tick)
        data["weather"] = {w: _plain(getattr(s.weather, w)) for w in WEATHER_KEYS}
        changes = [c for c in changes if not c[0].startswith("weather.")] + \
            [c for c in changes if c[0] == "weather.enabled"]
    if any(k in ("background",) + LOOK_KEYS for k, *_r in changes):
        for k in LOOK_SETS:                  # (a light look sets these together: keep them together, task 0452)
            data[k] = _plain(getattr(s, k))
    if any(k.startswith("sea.") for k, *_r in changes):
        data.update(sea_data(s))             # (an ocean type and its controls are one choice: kept together)
        changes = [c for c in changes if not c[0].startswith("sea.")] + [c for c in changes if c[0].startswith("sea.")]
    for k, _name, now, _then in changes:
        if k.startswith("sea."):
            continue
        if k.startswith("weather."):
            data.setdefault("weather", {})[k.split(".", 1)[1]] = now
        elif k.startswith("vessel_work."):
            data.setdefault("vessel_work", {})[k.split(".", 1)[1]] = now
        elif k == "ship":
            data[k] = json.loads(now)
        else:
            data[k] = now
    shot.world = json.dumps(data)
    return [name for _k, name, _n, _t in changes]


STAND_KEYS = ("env_stand_style", "env_stand_kit", "env_stand_things")      # the exhibition stand's own (task 0643)


def _ship_text(data) -> str:
    """A stored ship as ``ship.text_of`` writes today's."""
    from ..core import ship_setup
    return json.dumps(ship_setup.to_data(ship_setup.from_data(data or {})), sort_keys=True)


def _ship():
    from . import ship
    return ship


def _shows_ship(data) -> bool:
    return data.get("background") in ("DECK", "QUAY") and data.get("env_look") == "REAL"


def settings_json(s, keys) -> str:
    if "background" in keys and s.is_property_set("env_look"):
        keys = tuple(keys) + ("env_look",)       # task 0638: only once it was chosen (a new project's stays open)
    if "exposure" in keys and s.exposure_auto != OLDER:
        keys = tuple(keys) + ("exposure_auto",)  # task 0855a: is the Exposure the app's own (a new project)
    if "background" in keys and s.is_property_set("water_edge"):
        keys = tuple(keys) + ("water_edge",)     # task 0864a: the same
    if "background" in keys and s.background == "QUAY" and s.env_look == "REAL":
        keys = tuple(keys) + ("env_things",)     # task 0815
    if "background" in keys and s.background in ("DECK", "QUAY") and s.env_look == "REAL":
        keys = tuple(keys) + ("ship",)           # task 0837b
    if "background" in keys and s.background == "SHOWROOM":
        keys = tuple(keys) + STAND_KEYS          # task 0643
    if "background" in keys and s.background == "WORKSHOP_CRANE":
        keys = tuple(keys) + ("env_workshop_size",)      # task 0639d
    sea = sea_data(s) if "background" in keys else {}      # task 0866d
    return json.dumps({**sea, **{k: _ship().data_of(s) if k == "ship" else ({w: _plain(getattr(s.weather, w)) for w in WEATHER_KEYS} if k == "weather"
                           else {w: _plain(getattr(s.vessel_work, w)) for w in VESSEL_WORK_KEYS}
                           if k == "vessel_work" else _plain(getattr(s, k))) for k in keys}})


def _apply_weather(w, data) -> None:
    """A saved scene's Weather & time (task 0109), set without one rebuild per control."""
    if not isinstance(data, dict):
        return
    data = {**WEATHER_LATER, **data}
    w["_busy"] = True
    try:
        for k, v in data.items():
            if k in WEATHER_KEYS:
                try:
                    setattr(w, k, v)
                except (TypeError, ValueError):
                    pass
        w["fr_started"] = True
    finally:
        del w["_busy"]


def apply_settings_json(scene, text: str) -> None:
    from . import render, world
    s = scene.fresing
    try:
        data = json.loads(text or "{}")
    except ValueError:
        return
    if "background" in data and "sky_weather" not in data:
        data["sky_weather"] = "SUN"          # saved before the weather existed (task 0017): a sunny sky
    if "background" in data and "weather" not in data:
        data["weather"] = {"enabled": False}  # saved before Weather & time (task 0109): no weather
    if data.get("background") in OUTDOOR and "env_look" not in data:
        data["env_look"] = "PLAIN"           # saved before the real grounds, ship and quay (task 0638)
    if "exposure" in data and "exposure_auto" not in data and s.exposure_auto != OLDER:
        data["exposure_auto"] = OLDER        # saved in an older project (task 0855a): as it was seen there
    if data.get("background") in ("SEA", "DECK", "QUAY") and "water_edge" not in data:
        data["water_edge"] = False           # … before the wet edges (task 0864a): its picture stays
    live = s.live_update
    s.live_update = False                    # one world rebuild, not one per setting
    from . import props
    keep, props.KEEP_LOOK[0] = props.KEEP_LOOK[0], True      # task 0638: a saved scene never changes Look by itself
    from . import cameras
    level, props.QUIET_LEVEL[0] = props.QUIET_LEVEL[0], True      # (cables into the sea: once, on the new seabed)
    hold = cameras.hold_still()              # (the scene's own camera goes with its own size: no fitting, task 0452)
    hold.__enter__()
    try:
        for k, v in data.items():
            if k == "weather":
                _apply_weather(s.weather, v)
                continue
            if k == "ship":
                continue
            if k == "sea":
                put_sea_group(s, v)
                continue
            if k == "vessel_work":
                if isinstance(v, dict):
                    for w, x in v.items():
                        if w in VESSEL_WORK_KEYS:
                            try:
                                s.vessel_work[w] = s.vessel_work.bl_rna.properties[w].enum_items[x].value \
                                    if w in ("mode", "side") else float(x)
                            except (KeyError, TypeError, ValueError):
                                pass
                    from . import vessel_work
                    vessel_work.sync(scene)
                    vessel_work.pose(scene)
                continue
            if hasattr(s, k):
                try:
                    setattr(s, k, v)
                except (TypeError, ValueError):
                    pass
        if _shows_ship(data):                    # task 0837b: none stored = saved before: today's ship
            _ship().from_saved(scene, data.get("ship"))
    finally:
        s.live_update = live
        props.KEEP_LOOK[0] = keep
        props.QUIET_LEVEL[0] = level
        hold.__exit__(None, None, None)
    render.apply_output(scene, s)
    if any(k in data for k in WORLD_KEYS):
        from . import rebake
        with rebake.gathered():
            world.apply(scene, s)
            if "water_level" in data or "sea_depth" in data:
                water_follows(scene)
    if "props_visible" in data:
        from . import surroundings
        surroundings.set_props_visible(scene, s.props_visible)
    if "operator_visible" in data:
        from . import tc_person
        tc_person.apply_visible(scene)


def save_shot(scene, name: str, scheme: str = CURRENT, pose: str = CURRENT, visibility: str = CURRENT,
              camera=None):
    """Save the current look as a scene. CURRENT stores a copy inside the scene item.

    In a built animation the pose and visibility are those of the frame shown; the camera is the static one the
    animation started from (pass ``camera`` to store another, e.g. the queue's copy of the animation camera)."""
    from . import sequence, xviews
    sequence.end_preview(scene)          # an Assembly sequence preview's places are not stored (task 0140)
    # task 0480f: an exploded view shown now is stored as its name and %, never as places (0480c open point 4)
    xv = xviews.shown_view(scene)
    if xv is not None:
        xviews.reset(scene)
    s = scene.fresing
    shot = s.shots.get(name)
    if shot is None:
        shot = s.shots.add()
        shot.name = name
    shot.scheme = scheme
    shot.pose = pose
    shot.visibility = visibility
    cam = camera if camera is not None else scene.camera
    if camera is None and cam is not None and cam.get("fr_anim_camera"):   # never the camera an animation moves
        cam = bpy.data.objects.get(s.anim_restore_camera) or cam
    shot.camera = cam
    if scheme == CURRENT:
        shot.own_scheme.looks.clear()
        for g in s.groups:
            look = shot.own_scheme.looks.add()
            look.group, look.material, look.color, look.key = g.name, g.material, g.color, g.mat_key
    if pose == CURRENT:
        capture_pose(scene, shot.own_pose)
    if visibility == CURRENT:
        capture_visibility(scene, shot.own_visibility)
    shot.world = settings_json(s, WORLD_KEYS)
    from . import section
    shot.cuts = section.capture(scene)              # which cuts are on (task 0086)
    shot.output = settings_json(s, OUTPUT_KEYS)
    shot.xview, shot.xview_shown = (xv[0].name, xv[1] * 100.0) if xv is not None else ("", 100.0)
    if xv is not None:
        xviews.show_view(scene, xv[0], xv[1])          # (as it was: the saving changed nothing on screen)
    s.shots_index = list(s.shots).index(shot)
    return shot


def show_shot_view(scene, shot) -> list[str]:
    """Task 0480f: the exploded view a saved scene shows, at its % (worked out again from the view's choices, on top of
    the scene's pose). Returns warnings: a view that is gone is said."""
    from . import xviews
    if not shot.xview:
        return []
    from ..core import xview_play
    view = xviews.views(scene).get(shot.xview)
    if view is None:
        return [f"Scene '{shot.name}': " + xview_play.gone_words(shot.xview)]
    xviews.show_view(scene, view, xview_play.share(shot.xview_shown))
    return []


def shot_view_words(shot) -> str:
    """'Crane taken apart at 60 %' (task 0480f); '' when the scene shows no exploded view."""
    if not shot.xview:
        return ""
    from ..core import xview_play
    return xview_play.shown_words(shot.xview, shot.xview_shown)


def shot_picture_words(shot) -> str:
    """What 'Use' sets of the picture (task 0452, B2 row 11): 'Presentation 16:9, HD (1080p), Final'; '' when the
    scene stores no picture settings."""
    from ..core import presets
    try:
        data = json.loads(shot.output or "{}")
    except ValueError:
        return ""
    if not data:
        return ""
    try:
        size = presets.compute(data.get("out_format", "presentation"), data.get("out_resolution", "hd"),
                               data.get("out_orientation", "auto"), int(data.get("out_dpi", 300)),
                               float(data.get("out_bleed_mm", 0.0)) if data.get("out_use_bleed") else 0.0,
                               int(data.get("out_custom_w", 1920)), int(data.get("out_custom_h", 1080)))
        words = size.note
    except (KeyError, TypeError, ValueError):
        words = f"{data.get('out_format', '')}"
    if data.get("out_orientation") in ("landscape", "portrait"):
        words += f", {data['out_orientation']}"
    quality = _enum_name("quality", data.get("quality", "")) if data.get("quality") else ""
    return words + (f", {quality}" if quality else "")


def shot_weather_words(shot) -> str:
    """What 'Use' sets of the weather and the background: 'Vessel deck · weather off' or 'Open sea · Sea mist, 09:00'
    (task 0452); '' when the scene stores none."""
    from ..core import weather as wcore
    try:
        data = json.loads(shot.world or "{}")
    except ValueError:
        return ""
    bits = []
    if data.get("background"):
        bits.append(_enum_name("background", data["background"]) or str(data["background"]))
        sea = data.get("sea")                    # task 0866d
        if data["background"] in _env.SEA_KINDS and isinstance(sea, dict) and sea.get("type") in _sea_types.TYPES:
            bits.append(_sea_types.title(sea["type"], {**_sea_types.DEFAULTS, **{k: data[k] for k in _sea_types.SHARED
                                                                                 if k in data}, **sea}))
    w = data.get("weather")
    if isinstance(w, dict):
        if not w.get("enabled"):
            bits.append("weather off")
        else:
            name = wcore.PRESETS[w["preset"]][0] if w.get("preset") in wcore.PRESETS else "own weather"
            hour = w.get("real_hour", 12.0) if w.get("real_sun") and w.get("real_known") else w.get("hour", 12.0)
            bits.append(f"{name}, {wcore.clock(float(hour))}")
    elif data:
        bits.append("weather off")
    return " · ".join(bits)


def _no_sea_kept(scene, shot) -> list[str]:
    """Said once: this saved scene is older than task 0866d, so the sea stayed as it was."""
    try:
        data = json.loads(shot.world or "{}")
    except ValueError:
        return []
    key = (bpy.data.filepath, scene.name, shot.name)
    if not before_the_sea(data) or key in _TOLD:
        return []
    _TOLD.add(key)
    return [f"Scene '{shot.name}' was saved before the sea was kept: update it to keep the sea too"]


def apply_shot(scene, name: str, output: bool = True) -> list[str]:
    """Switch to a saved scene. Returns warnings (missing pose, camera...). ``output`` False (an animation's start
    scene at Build): the Picture settings – Quality, Size, Shape … – stay as they are (0380 row 7: Build put Draft
    back to Final, and the next F12 took 30 min)."""
    from . import animation
    from . import logic as L
    s = scene.fresing
    shot = s.shots.get(name)
    warnings: list[str] = []
    if shot is None:
        return [f"No scene called '{name}'"]
    animation.clear_keys(scene)            # animation keys would override the scene's pose and visibility
    # looks
    if shot.scheme == CURRENT:
        from .props import held_looks
        with held_looks():
            L._scheme_looks(scene, s, shot.own_scheme)
        L.refresh_group_materials(scene)
    elif shot.scheme:
        if not L.apply_scheme(scene, shot.scheme):
            warnings.append(f"Paint scheme '{shot.scheme}' not found")
    # pose
    pose = shot.own_pose if shot.pose == CURRENT else s.poses.get(shot.pose) if shot.pose else None
    warnings += pose_leaves(scene, pose)
    if shot.pose == CURRENT:
        apply_pose_data(scene, shot.own_pose)
    elif shot.pose:
        if not apply_pose(scene, shot.pose):
            warnings.append(f"Pose '{shot.pose}' not found")
    # visibility
    if shot.visibility == CURRENT:
        apply_visibility_data(scene, shot.own_visibility)
    elif shot.visibility:
        if not apply_visibility(scene, shot.visibility):
            warnings.append(f"Visibility set '{shot.visibility}' not found")
    warnings += show_shot_view(scene, shot)
    # camera, background, size
    if shot.camera is not None and shot.camera.name in scene.objects:
        scene.camera = shot.camera
    elif shot.camera is None:
        warnings.append("This scene has no camera")
    else:
        warnings.append("The camera of this scene was deleted")
    if output:
        apply_settings_json(scene, shot.output)
    apply_settings_json(scene, shot.world)
    warnings += _no_sea_kept(scene, shot)
    from . import section
    section.apply_saved(scene, shot.cuts)           # cuts on/off (task 0086); where they are is the pose
    s.active_shot = shot.name
    s.bounds_valid = False
    remember_seen(scene)                            # (the scene's values: not the owner's own change, task 0160)
    return warnings


# ---------------------------------------------------------------------------
# a picture of a built film's frame (task 0952)
# ---------------------------------------------------------------------------

POSE_SAME = 1e-4             # rad, m: a joint or a place this near is the same (a film built again: the last digits differ)


class _Rows(list):
    """Stands in for a list of a pose or a visibility set, so what stands now is read by the same code that saves it."""

    def add(self):
        self.append(SimpleNamespace())
        return self[-1]


def _same_pose(scene, pose) -> bool:
    """Do the parts stand as ``pose`` says?"""
    now = SimpleNamespace(joints=_Rows(), places=_Rows())
    capture_pose(scene, now)

    def near(a, b):
        return len(a) == len(b) and all(abs(x - y) <= POSE_SAME + 2e-6 * abs(y) for x, y in zip(a, b))
    for mine, want in ((({v.joint: (v.value,) for v in now.joints}), {v.joint: (v.value,) for v in pose.joints}),
                       ({p.uid: p.matrix for p in now.places}, {p.uid: tuple(p.matrix) for p in pose.places})):
        if set(mine) != set(want) or not all(near(mine[k], want[k]) for k in want):
            return False
    return True


def _put_the_rest(scene, shot) -> None:
    """What the user changed since the picture was added is put back as it was then: looks, hidden parts, cuts, weather,
    background and size. What is still the same is left alone – setting it would work the film's things out again."""
    from . import section
    from .props import held_looks
    s = scene.fresing
    changed = [k for k in shot.own_scheme.looks if (g := s.groups.get(k.group)) is not None
               and (g.material, tuple(g.color), g.mat_key) != (k.material, tuple(k.color), k.key)]
    if changed:
        with held_looks():
            logic._scheme_looks(scene, s, SimpleNamespace(looks=changed))
        logic.refresh_group_materials(scene)
    now = SimpleNamespace(hidden=_Rows())
    capture_visibility(scene, now)
    if {h.uid for h in now.hidden} != {h.uid for h in shot.own_visibility.hidden}:
        apply_visibility_data(scene, shot.own_visibility)
    if shot.cuts != section.capture(scene):
        section.apply_saved(scene, shot.cuts)
    for text, keys in ((shot.output, OUTPUT_KEYS), (shot.world, WORLD_KEYS)):
        if text != settings_json(s, keys):
            apply_settings_json(scene, text)


def show_film_frame(scene, name: str, film: str, frame: int, say=None) -> bool:
    """The hidden scene ``name`` that "Current view" stored at ``frame`` of the built animation ``film``: shown as that
    film's own frame, with its keys. ``apply_shot`` takes the keys off, and what Build made then stands for the pose alone: a
    cable in the ground, tracks, the ground dug so far, a load that swings. An animation taken off since is built again.
    False: its parts do not stand as they did then (its steps were changed, or a part was moved by hand)."""
    from . import animation
    s = scene.fresing
    there = s.animations.get(film)
    again = there is not None and s.anim_baked != film       # (built, and not known by that name: it was renamed)
    if again:
        if say is not None:
            say(f"Building '{film}' again for this picture")
        animation.bake(scene, there)
    elif not s.anim_baked:
        return False
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    if not _same_pose(scene, s.shots[name].own_pose):
        return False
    _put_the_rest(scene, s.shots[name])
    scene.frame_set(1)                                        # the film's floor: under the model as it starts (task 0060)
    logic.update_bounds(scene)
    scene.frame_set(frame)                                    # (a part shown again: its keys say whether it is there now)
    shot = s.shots[name]
    show_shot_view(scene, shot)
    if shot.camera is not None and shot.camera.name in scene.objects:
        scene.camera = shot.camera
    s.active_shot = name
    return True


def remap_uids(scene, mapping: dict) -> None:
    """After a re-import: point poses, visibility sets and scenes at the new part IDs."""
    s = scene.fresing

    def fix_pose(pose):
        for p in pose.places:
            if p.uid in mapping:
                p.uid = mapping[p.uid]

    def fix_vis(vis):
        for h in vis.hidden:
            if h.uid in mapping:
                h.uid = mapping[h.uid]

    for pose in s.poses:
        fix_pose(pose)
    for vis in s.visibility_sets:
        fix_vis(vis)
    for shot in s.shots:
        fix_pose(shot.own_pose)
        fix_vis(shot.own_visibility)
    for anim in s.animations:
        for b in anim.blocks:
            if b.target_uid in mapping:
                b.target_uid = mapping[b.target_uid]
            if b.aim_uid in mapping:                  # a camera step's part to keep in the middle (task 0087)
                b.aim_uid = mapping[b.aim_uid]
            if b.far_uid in mapping:                  # … and a Focus pull's far part (task 0854e)
                b.far_uid = mapping[b.far_uid]


def unique_pose_name(scene, base="Pose") -> str:
    return _unique(scene.fresing.poses, base)


def unique_visibility_name(scene, base="Visibility") -> str:
    return _unique(scene.fresing.visibility_sets, base)


def unique_shot_name(scene, base="Scene") -> str:
    return _unique(scene.fresing.shots, base)
