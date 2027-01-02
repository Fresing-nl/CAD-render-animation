"""Sales in one click (task 0517): brochure presets, a picture in each weather, a scheme from RAL numbers, what Use
sets. Numbers and words: ``core/sales.py``. Nothing new is stored in a project: a brochure sets existing settings and
makes an ordinary camera ("Brochure camera"), a RAL scheme is an ordinary paint scheme, a weather picture is a hidden
saved scene as Make's "Current view" makes one."""

from __future__ import annotations

import json

import bpy

from ..core import sales as core
from ..core import studio

CAMERA = "Brochure camera"
TAG = "fr_brochure"
TOOK_OFF = " The built animation was taken off (Ctrl+Z brings it back) – Build animation again for a film."


# ---------------------------------------------------------------------------------------------------------------
# S4: brochure presets
# ---------------------------------------------------------------------------------------------------------------

def _light_look(scene, look: str) -> None:
    from ..core import surroundings as env
    s = scene.fresing
    for k, v in studio.look_settings(look, s.background, env.SEA_KINDS).items():
        setattr(s, k, v)


def apply_brochure(scene, bid: str, camera: bool = True) -> dict:
    """Set the light and frame the selection or machine (``camera`` False: the light and
    weather only – the e-mail clip fits its own). Returns {"camera", "fitted"}. Raises RuntimeError in plain words."""
    from . import animation, cameras, props, view_colours, weather, world
    s = scene.fresing
    b = core.BROCHURES[bid]
    cleared = animation.has_keys(scene)
    if cleared:                                  # a built animation would put its own camera and weather back
        animation.clear_keys(scene)
    live = s.live_update
    s.live_update = False                        # one rebuild of the world, not one per setting
    keep = props.keep_look()                     # task 0834f: a sales picture never changes the outdoor Look
    keep.__enter__()
    try:
        if b.look:
            if s.weather.enabled:
                s.weather.enabled = False
            _light_look(scene, b.look)
        else:
            for k, v in core.brochure_settings(bid, s.background).items():
                setattr(s, k, v)
            if not s.weather.enabled:
                s.weather.enabled = True         # (switched: starts from the project's own sky)
            from . import place_sun
            place_sun.end(s.weather)             # task 0863e: a brochure's light has an hour of its own
            st = core.brochure_weather(bid, weather.state(scene), size=model_size(scene))
            weather.put_state(scene, st)
            w = s.weather
            w["_busy"] = True
            try:
                w.preset = core.brochure_preset_name(bid)
            finally:
                del w["_busy"]
            weather.write_channels(scene, weather.channels(scene))
        view_colours.by_the_app(s)               # task 0855a
    finally:
        keep.__exit__(None, None, None)
        s.live_update = live
    world.apply(scene, s)
    if not camera:
        s.last_message = f"Light: {b.label}" + (TOOK_OFF if cleared else "")
        return {"camera": None, "fitted": None}
    cam = cameras.turntable_camera(scene, 0.0, 20.0, lens=b.lens, tag=TAG, name=CAMERA)
    if s.model_count <= 0:
        scene.camera = cam
        s.last_message = f"Brochure picture: {b.label} – check the scene in camera view." + (TOOK_OFF if cleared else "")
        return {"camera": cam, "fitted": None}
    fitted, warning, selected = cameras.fit_brochure(cam, scene, b)
    scene.camera = cam
    subject = "selection" if selected else "machine"
    words = warning or f"Brochure picture: {b.label} – the {subject} in the picture. Now Make > Picture (or F12)"
    s.last_message = words + (TOOK_OFF if cleared else "")
    return {"camera": cam, "fitted": fitted}


def model_size(scene) -> float:
    """The diagonal of the shown model's box, metres."""
    import numpy as np

    from . import cameras
    pts = cameras._points(scene)
    return float(np.linalg.norm(pts.max(axis=0) - pts.min(axis=0)))


def brochure_matches(scene, bid: str) -> bool:
    """The button stays pressed while the brochure's camera is the scene's and its weather / look is on."""
    cam = scene.camera
    if cam is None or not cam.get(TAG):
        return False
    b = core.BROCHURES[bid]
    w = scene.fresing.weather
    if b.look:
        return not w.enabled and studio.look_matches(b.look, scene.fresing)
    if not w.enabled:
        return False
    want = core.brochure_preset_name(bid)
    if want != "CUSTOM":
        return w.preset == want
    st = core.brochure_weather(bid)
    return w.preset == "CUSTOM" and abs(w.hour - st.hour) < 1e-3 and abs(w.clouds - st.clouds) < 1e-3


# ---------------------------------------------------------------------------------------------------------------
# V6: a picture in each weather
# ---------------------------------------------------------------------------------------------------------------

def queue_weathers(scene, presets) -> list:
    """One picture per weather into the queue, from the active camera, as the view shows the model now – only the
    weather differs (a background without a sky becomes the plain sky). The open project is not changed. Returns
    the jobs."""
    from . import queue, states
    s = scene.fresing
    if scene.camera is None:
        raise RuntimeError("Add a camera first (5 Scene & Render > Cameras)")
    jobs = []
    keep_index = s.shots_index
    cam = queue.view_camera(scene)
    for name in presets:
        shot_name = states.unique_shot_name(scene, core.weather_shot_name(name))
        shot = states.save_shot(scene, shot_name, camera=cam)
        queue.mark_view(scene, shot)                  # hidden from the scene list, as Current view's
        shot.world = core.weather_world(shot.world, name)
        jobs.append(queue.add_job(scene, "STILL", shot=shot_name).job_id)
    s.shots_index = keep_index
    # the rows looked up again: a row held across later ``s.queue.add()`` can point at freed memory (read "" as its
    # shot when the queue held other jobs; found by task 0583a's cut test tour)
    by_id = {j.job_id: j for j in s.queue}
    return [by_id[i] for i in jobs]


# ---------------------------------------------------------------------------------------------------------------
# S5: a scheme from RAL numbers
# ---------------------------------------------------------------------------------------------------------------

def paint_groups(scene) -> list:
    """The groups whose material takes a colour (paint, powder coat, coloured plastic …)."""
    from ..core import materials_lib
    return [g for g in scene.fresing.groups if materials_lib.needs_color(g.material)]


def scheme_from_ral(scene, name: str, codes: dict):
    """Save a paint scheme ``name`` whose paint groups have the typed RAL numbers (the others keep their look). The
    project's own colours do not change. Returns the scheme; raises RuntimeError with the problems."""
    s = scene.fresing
    name = (name or "").strip()
    if not name:
        raise RuntimeError("Give the scheme a name")
    if not any((v or "").strip() for v in codes.values()):
        raise RuntimeError("Type at least one RAL number")
    looks, bad = core.ral_looks([(g.name, g.material, g.color, g.mat_key) for g in s.groups], codes)
    if bad:
        raise RuntimeError("; ".join(bad))
    sch = s.schemes.get(name) or s.schemes.add()
    sch.name = name
    sch.looks.clear()
    for group, material, colour, key in looks:
        look = sch.looks.add()
        look.group, look.material, look.color = group, material, colour
        look.key = key
    sch.queue_on = True                                # ready for Every paint scheme
    s.schemes_index = list(s.schemes).index(sch)
    return sch


# ---------------------------------------------------------------------------------------------------------------
# V7: what Use sets
# ---------------------------------------------------------------------------------------------------------------

def use_lines(scene, shot) -> list[str]:
    from . import states
    cuts = 0
    try:
        cuts = sum(1 for v in json.loads(shot.cuts or "{}").values() if v)
    except (ValueError, AttributeError):
        pass
    return core.use_lines(shot.scheme, shot.pose, shot.visibility,
                          states.shot_picture_words(shot), states.shot_weather_words(shot),
                          states.shot_view_words(shot), cuts)


def redraw() -> None:
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            area.tag_redraw()
