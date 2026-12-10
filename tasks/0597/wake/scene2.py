"""Study 0597, piece W – the scenes of the wake pictures (Blender as a Python module).

``open_project`` opens a project made by ``make_ship.py`` / ``make_boat.py``; ``prepare`` sets the app's own sea
(an ocean type, Detailed, foam, moving), Weather & time and Vessel at work (Ahead N kn) the way a user would;
``Ship`` moves the model along a ``wake2.Track`` (keys on one empty; the app itself cannot move a vessel yet) and
keys the channels of ``shader2``; ``render`` renders with Cycles on the processor and returns the seconds.
"""

from __future__ import annotations

import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
for p in (ROOT, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import bpy  # noqa: E402,I001
import addon_utils  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import fresing_render  # noqa: E402

import shader2  # noqa: E402
import wake2 as W  # noqa: E402

_REGISTERED = [False]


def start() -> None:
    if not _REGISTERED[0]:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        addon_utils.enable("cycles", default_set=True)
        fresing_render.register()
        _REGISTERED[0] = True


def open_project(path: str):
    start()
    bpy.ops.wm.open_mainfile(filepath=path)
    return bpy.context.scene


def prepared_ship(work: str):
    """The demo ship's project (``make_ship.py``) prepared once for trials and measurements: North Sea type, clear
    day, Ahead 10 kn, Low sea detail – kept as <work>/ship/prepared_low.blend."""
    path = os.path.join(work, "ship", "prepared_low.blend")
    if not os.path.isfile(path):
        with open(os.path.join(work, "ship", "ship.json"), encoding="utf-8") as fh:
            sc = open_project(json.load(fh)["path"])
        prepare(sc, cache=os.path.join(work, "cache"))
        bpy.ops.wm.save_as_mainfile(filepath=path)
    return open_project(path)


def prepare(scene, sea_type: str = "NORTH_SEA", weather: str = "CLEAR_DAY", knots: float = 10.0,
            quality: str = "LOW", cache: str | None = None, hour: float | None = None, mode: str = "AHEAD",
            overrides: dict | None = None) -> dict:
    """The app's own settings for a picture. ``weather``: a Weather & time preset, or "OVERCAST" (= Clear day with
    the sky closed: clouds 0.95, low clouds 0.3, no rain). Returns notes (the bake's time for Medium / High)."""
    from fresing_render.blender import ops_import, sea_detail, sea_settings, vessel_work, world
    s = scene.fresing
    notes = {}
    if cache:
        ops_import._ROOT_OVERRIDE[:] = [cache]
    if hasattr(s, "vessel"):
        s.vessel.enabled = False                  # (no heave / roll rig: the script moves the model itself)
    s.env_detail, s.background = "DETAILED", "SEA"
    s.sea_moving = s.sea_foam = True
    s.sea_cutaway = False
    s.use_gpu = False
    w = s.weather
    w.enabled = True
    w.preset = "CLEAR_DAY" if weather == "OVERCAST" else weather
    if weather == "OVERCAST":
        w.clouds, w.low_clouds, w.rain, w.wet = 0.95, 0.3, 0.0, 0.0
    if hour is not None:
        w.hour = hour
    for k, v in (overrides or {}).items():
        setattr(w, k, v)
    vessel_work.find(scene)
    w.vessel_speed = float(knots)
    s.vessel_work.mode = mode
    sea_settings.apply_type(scene, sea_type)
    s.sea.quality = quality
    world.apply(scene, s)
    if quality != "LOW":
        t0 = time.perf_counter()
        info = sea_detail.bake_now(scene)
        notes["bake_s"] = round(time.perf_counter() - t0, 1)
        notes["bake_mb"] = round(info["bytes"] / 1e6)
        world.apply(scene, s)
    vessel_work.sync(scene)
    bpy.context.view_layer.update()
    return notes


def cycles(scene, width: int, height: int, samples: int, threads: int = 0) -> None:
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.use_adaptive_sampling = False
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.resolution_percentage = 100
    scene.render.threads_mode = "FIXED" if threads else "AUTO"
    if threads:
        scene.render.threads = threads
    st = scene.render.image_settings
    st.file_format, st.quality = "JPEG", 92


def camera(scene, eye, at, lens: float = 35.0, name: str = "W camera"):
    from fresing_render.blender import cameras
    cam = scene.objects.get(name)
    if cam is None:
        cam = cameras.add_camera(scene, "ISO", lens, name)
    cam.data.lens = lens
    eye, at = Vector(eye), Vector(at)
    m = (at - eye).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    m.translation = eye
    cam.matrix_world = m
    cam.data.clip_end = 50000.0
    scene.camera = cam
    return cam


def render(scene, path: str) -> float:
    scene.render.filepath = path
    t0 = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    return round(time.perf_counter() - t0, 1)


def waterline(scene) -> float:
    from fresing_render.blender import surroundings
    return float(surroundings.waterline(scene) or 0.0)


def layout(scene) -> dict:
    """The app's own layout of the vessel as the sea was built (``vessel_work.layout``): mid, sign, hl, hb,
    thrusters [kind, u, v]."""
    from fresing_render.blender import vessel_work
    return vessel_work.stored_layout(scene) or vessel_work.layout(scene)


def hull_of(scene, prop_dia: float = 3.4, foam_fade: float | None = None) -> W.Hull:
    """The wake's numbers of the vessel in the scene, from the app's layout."""
    lay = layout(scene)
    hl, hb = float(lay["hl"]), float(lay["hb"])
    props = tuple((float(u) + hl, float(v), prop_dia) for kind, u, v in lay["thrusters"] if kind != "TUNNEL")
    fade = foam_fade if foam_fade is not None else float(scene.fresing.sea.foam_fade)
    return W.Hull(length=2.0 * hl, hb=hb, props=props, foam_fade=fade)


class Ship:
    """The model (and its hull foam) on an empty that follows a track. The track is in the WATER's frame; the model
    was built with its hull's middle at ``mid0`` (world) and its bow towards ``sign`` x."""

    def __init__(self, scene):
        from fresing_render.blender import surroundings
        self.scene = scene
        lay = layout(scene)
        sea = shader2.sea_object(scene)
        loc = sea.matrix_world.translation
        self.sea_origin = (float(loc.x), float(loc.y))
        self.sign = float(lay["sign"])
        self.hl, self.hb = float(lay["hl"]), float(lay["hb"])
        self.mid0 = (self.sea_origin[0] + float(lay["mid"][0]), self.sea_origin[1] + float(lay["mid"][1]))
        self.psi0 = 0.0 if self.sign > 0 else math.pi
        self.empty = scene.objects.get("W ship")
        if self.empty is None:
            self.empty = bpy.data.objects.new("W ship", None)
            scene.collection.objects.link(self.empty)
            self.empty.location = (self.mid0[0], self.mid0[1], 0.0)
            bpy.context.view_layer.update()
            env_root = surroundings.root_object()
            for ob in list(scene.objects):
                role = ob.get("fr_env")
                top = ob.parent is None and not role and ob is not self.empty and ob is not env_root \
                    and ob.type not in ("CAMERA", "LIGHT")
                if not (top or role == "hull_foam"):
                    continue
                mw = ob.matrix_world.copy()
                ob.parent = self.empty
                ob.matrix_parent_inverse = self.empty.matrix_world.inverted()
                ob.matrix_world = mw
        self.empty.rotation_mode = "XYZ"
        self.trim = 0.0                           # rad, bow up (a planing boat)
        self.rise = 0.0                           # m up

    def stern_now(self, track: W.Track, t: float):
        x, y, psi, u = track.at(t)
        return x - self.hl * math.cos(psi), y - self.hl * math.sin(psi)

    def pose(self, x: float, y: float, psi: float) -> None:
        """The hull's middle at (x, y), the bow towards ``psi`` (water frame = world)."""
        self.empty.location = (x, y, self.rise)
        self.empty.rotation_euler = (0.0, -self.sign * self.trim, psi - self.psi0)

    def today_channels(self, x: float, y: float, psi: float) -> dict:
        """The turn and shift from the sea object's coordinates into the frame the sea was built in (the vessel at
        ``mid0``, ``psi0``): what ``shader2``'s mode today_moving reads."""
        dpsi = psi - self.psi0
        c, s = math.cos(dpsi), math.sin(dpsi)
        ox, oy = self.sea_origin
        # world p = sea + o;  built-frame world q = mid0 + R(-dpsi) (p - (x, y));  built-frame sea = q - o
        tx = self.mid0[0] - ox + c * (ox - x) + s * (oy - y)
        ty = self.mid0[1] - oy - s * (ox - x) + c * (oy - y)
        return {"c": c, "s": s, "tx": tx, "ty": ty}

    def key(self, track: W.Track, m: W.PassageMap | None, frames, time_of) -> None:
        """Keys the empty and every channel at each of ``frames`` (``time_of(frame)`` = seconds on the track)."""
        sc = self.scene
        psi_u = np.unwrap(track.psi)
        for f in frames:
            t = float(time_of(f))
            x, y, u = (float(np.interp(t, track.t, v)) for v in (track.x, track.y, track.u))
            psi = float(np.interp(t, track.t, psi_u))
            self.pose(x, y, psi)
            self.empty.keyframe_insert("location", frame=f)
            self.empty.keyframe_insert("rotation_euler", frame=f)
            ch = self.today_channels(x, y, psi)
            if m is not None:
                ch["snow"] = float(m.s_at(t))
            shader2.key_channels(sc, f, **ch)
            sc["fr_vw_ahead"] = u / W.KNOT
            sc.keyframe_insert('["fr_vw_ahead"]', frame=f)
        for ob in (self.empty, sc):
            ad = ob.animation_data
            if ad is None or ad.action is None:
                continue
            for fc in _fcurves(ad):
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"

    def set(self, track: W.Track, m: W.PassageMap | None, t: float) -> None:
        """One moment, without keys (a still)."""
        sc = self.scene
        x, y, psi, u = track.at(t)
        self.pose(x, y, psi)
        ch = self.today_channels(x, y, psi)
        if m is not None:
            ch["snow"] = float(m.s_at(t))
        shader2.set_channels(sc, **ch)
        sc["fr_vw_ahead"] = u / W.KNOT
        bpy.context.view_layer.update()


def _fcurves(ad):
    act = ad.action
    try:
        return list(act.fcurves)
    except AttributeError:
        out = []
        for layer in act.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    out += list(bag.fcurves)
        return out


def set_time(scene, seconds: float, speed: float = 1.0) -> None:
    """The scene's frame so the water material's clock (frame x fps_base / fps) reads ``seconds``; ``speed`` > 1 =
    a time-lapse (each frame is speed / fps seconds)."""
    scene.render.fps = 24
    scene.render.fps_base = float(speed)
    scene.frame_set(int(round(seconds * 24.0 / speed)))


def round2_cfg(scene, m: W.PassageMap, folder: str, name: str = "map", **more) -> dict:
    paths = shader2.write_map(m, folder, name)
    imgs = shader2.load_images(paths)
    cfg = {"mode": "round2", "hull": hull_of(scene), "meta": shader2.map_meta(m), "images": imgs, "paths": paths}
    cfg.update(more)
    return cfg


def save_json(path: str, data) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1)
