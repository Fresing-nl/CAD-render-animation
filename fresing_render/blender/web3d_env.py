"""Web 3D model with its surroundings (task 0106): what the project's sea, vessel motion, sky and light are, as the
page needs them. Read only: the project is never changed (``vessel_motion.at_rest`` only mutes the motion while the
export reads the parts).

The panel's fold "Surroundings on the page" (``scene.fresing.web3d.env_*``) starts from the project
(``from_project``) and can be changed for one export; ``choice`` turns it into the plain dict of
``core/web3d_env.default_choice``. ``block`` gives the page's settings block and its pictures.
"""

from __future__ import annotations

import math

import bpy
import numpy as np

from ..core import surroundings as S
from ..core import vessel_motion as core_vm
from ..core import web3d as core
from ..core import web3d_env as env
from ..core import web3d_sea
from ..core import view_colours
from ..core import assets_caps

CHOICE_KEYS = tuple(env.default_choice())


# ---------------------------------------------------------------------------
# what the project has
# ---------------------------------------------------------------------------

def _sur():
    from . import surroundings
    return surroundings


def _vm():
    from . import vessel_motion
    return vessel_motion


def project_sea(scene) -> bool:
    """The project's surroundings have a sea (Open sea, Vessel deck, Quayside)."""
    return scene.fresing.background in S.SEA_KINDS


def own_type(scene) -> bool:
    """Task 0407: the project's sea is an ocean type (not Custom): the page can draw it."""
    return _sur().sea_spec(scene.fresing) is not None


def light_kind(s) -> str:
    """What lights the project, as ``world.apply`` decides: SKY, OVERCAST, HDRI or a studio look."""
    kind = s.lighting
    if s.background == "HDRI":
        kind = "HDRI"
    elif s.background == "SKY" or s.background in S.SKY_LIT:
        kind = "SKY"
    if kind == "SKY" and s.sky_weather == "OVERCAST":
        kind = "OVERCAST"
    return kind


def page_sea_state(s) -> str:
    """The page draws the project's own ocean type (``web3d_sea.STATE``, task 0407), or the old Calm and Rough of type
    Custom. A Custom project whose sea is "From the wind" gives the one nearer to its
    wind (found by the panel pass of task 0062: the choice raised an error and the ticks were not filled in)."""
    if _sur().sea_spec(s) is not None:
        return web3d_sea.STATE
    if s.sea_state in ("CALM", "ROUGH"):
        return s.sea_state
    from ..core import sea as sea_core
    from . import surroundings
    bft = surroundings.sea_wind(s)[0]
    return "ROUGH" if bft >= (sea_core.STATES["CALM"] + sea_core.STATES["ROUGH"]) / 2 else "CALM"


def from_project(scene) -> dict:
    """The fold's ticks as the project has them now (Surroundings 'As in the project')."""
    s = scene.fresing
    kind = light_kind(s)
    out = env.default_choice()
    out.update(sea=project_sea(scene), sea_state=page_sea_state(s), vessel=bool(_vm().effective(scene)),
               sky=True, sky_source="PROJECT", sun_height=float(s.sun_elevation),
               sun_direction=float(s.light_rotation) % 360.0,
               clouds="OVERCAST" if kind == "OVERCAST" else "NONE", shadows=True)
    return out


def fill_from_project(scene) -> None:
    """Set the panel's ticks from the project (the project itself does not change)."""
    w = scene.fresing.web3d
    for k, v in from_project(scene).items():
        if k in ("quality", "auto", "haze_strength", "rain_strength", "haze", "rain", "sea_detail", "wake", "sail"):
            continue
        setattr(w, "env_" + k, v)


def choice(scene) -> dict | None:
    """The panel's choice for this export; None with Surroundings 'None' (today's page)."""
    w = scene.fresing.web3d
    if w.env_mode != "PROJECT":
        return None
    out = {k: getattr(w, "env_" + k) for k in CHOICE_KEYS}
    out["haze_strength"] = float(w.env_haze_strength) / 100.0
    out["rain_strength"] = float(w.env_rain_strength) / 100.0
    if out["sea_state"] == web3d_sea.STATE:          # (type Custom since: its own state)
        out["sea_state"] = page_sea_state(scene.fresing)
    if not _vm().effective(scene):
        out["vessel"] = False
    if not out["sea"]:
        out["vessel"] = False
    from . import web3d_around               # task 0852n: Ground, Hall, People and props – only when ticked
    around = web3d_around.ticked(scene)
    if around:
        out["around"] = around
    return out


def plain_choice(scene) -> dict:
    """Surroundings None with baked light (task 0107): the three.js page in its plain form – the project's light,
    no sea, vessel motion, haze, rain or clouds."""
    out = from_project(scene)
    out.update(sea=False, vessel=False, haze=False, rain=False, clouds="NONE", shadows=True)
    w = scene.fresing.web3d
    out["quality"], out["auto"] = w.env_quality, bool(w.env_auto)
    return out


def vessel_modes(scene) -> dict:
    """{object name: 'STILL' | 'LEVEL'} for every object a Still / Level mark covers (the parts it moves too)."""
    vm = _vm()
    if not vm.effective(scene):
        return {}
    owners = vm.modes(scene)                 # task 0817: and how the load of a lift moves (with its crane)
    if len(vm.settings(scene).ships):        # task 0839b: the page moves the scene's own vessel only
        from . import vessel_sail
        owners = vessel_sail.page_modes(scene, owners)
    if not any(owners.values()):
        return {}
    out = {}
    for ob in scene.objects:
        p = ob
        while p is not None:
            if p.name in owners:
                if owners[p.name]:
                    out[ob.name] = owners[p.name]
                break
            p = p.parent
    return out


def deck_objects(scene, ch: dict | None) -> list:
    """The Vessel deck's own objects (hull, deck, rails …, not the sea), when the page shows the sea of a project
    whose surroundings are the deck: the machine stands on it and it moves with the vessel."""
    if not ch or not ch.get("sea"):
        return []
    sur = _sur()
    root = sur.root_object()
    if root is None or root.get("fr_kind") != "DECK":
        return []
    return [ob for ob in sur._objects(scene) if ob.type == "MESH" and ob.get(sur.TAG) not in ("sea", "root")
            and ob.data is not None and len(ob.data.polygons)]


# ---------------------------------------------------------------------------
# the page's blocks
# ---------------------------------------------------------------------------

def _seconds(scene, frame: float) -> float:
    return float(frame) * scene.render.fps_base / max(scene.render.fps, 1)


def sea_block(scene, ch: dict, model_min, model_max) -> dict | None:
    if not ch.get("sea"):
        return None
    s = scene.fresing
    sur = _sur()
    state = ch.get("sea_state", "CALM")
    spec = sur.sea_spec(s) if state == web3d_sea.STATE else None         # task 0407: the project's own ocean type
    if spec is None and state == web3d_sea.STATE:
        state = "CALM"
    p = sur.SEA.get(state, sur.SEA["CALM"])
    swell = []
    if ch.get("vessel") and spec is None:                    # (task 0403: an ocean type adds no swell)
        swell = [w.as_tuple() for w in core_vm.swell(state, s.vessel.heading, None, _sur().bow_az(scene))]
    waves = sur._waves(state, swell)
    own = len(sur._waves(state))
    # the waves the app's sea draws (task 0109): none shorter than 1 m; a short wave fades out from 5 to 8 of its
    # lengths from the middle where the rings get too coarse for it (surroundings._height_sum)
    keep = [i for i, w in enumerate(waves) if 2 * math.pi / w[3] >= 1.0]
    own = sum(1 for i in keep if i < own)
    waves = [waves[i] for i in keep]
    root = sur.root_object()
    sea_ob = _vm()._sea_object()
    if sea_ob is not None and root is not None and root.get("fr_kind") in S.SEA_KINDS:
        at = sea_ob.matrix_world.translation
        origin, level = (float(at.x), float(at.y)), float(at.z)
        mn, mx = np.array(root.get("fr_min", model_min)), np.array(root.get("fr_max", model_max))
        moving = bool(s.sea_moving)
        foam = bool(s.sea_foam)
    else:                                   # the project has no sea: one under the model, as the Open sea puts it
        mn, mx = np.array(model_min, float), np.array(model_max, float)
        origin = (float(mn[0] + mx[0]) / 2, float(mn[1] + mx[1]) / 2)
        level = float(mn[2]) - s.floor_offset + s.water_level
        moving, foam = True, True
    size = np.maximum(mx - mn, 0.05)
    near = max(40.0, 5.0 * float(max(size[0], size[1])))
    if spec is not None:
        from . import sea_settings
        out = web3d_sea.block(spec, near, foam)
        out.update(level=level, origin=list(origin), moving=moving, title=sea_settings.title(scene))
        return out
    fades = []
    for w in waves:
        lam = 2 * math.pi / w[3]
        fades.append([5.0 * lam, 8.0 * lam] if 5.0 * lam < 1.6 * near else [0.0, 0.0])
    page_foam = p.get("page_foam", p["foam"])
    return {"state": state, "level": level, "origin": list(origin), "near": near,
            "waves": [list(map(float, w)) for w in waves], "fade": fades, "own": own, "bump": float(p["bump"]),
            "foam": float(page_foam) if (foam or state == "ROUGH") else None, "moving": moving,
            "amp": float(p["amp"])}


def vessel_block(scene, ch: dict, sea: dict | None) -> dict | None:
    """Heave, roll and pitch as the app's rig plays them (for the page's sea state), the pivot, the bow."""
    vm = _vm()
    if not ch.get("vessel") or sea is None or not vm.effective(scene):
        return None
    st = vm.core_settings(scene)
    p = vm.pivot(scene)
    h = vm.hull(scene)
    if st is None or p is None or h is None:
        return None
    if st.sea and sea.get("rows"):   # tasks 0403, 0407: an ocean type – the app's own motion on the app's own waves
        mo = vm.motion(scene)
    else:                            # the page's own Calm / Rough
        st.sea = ""
        st.state = sea["state"]
        mo = core_vm.motion(st, core_vm.waves_from_tuples(_sur()._waves(sea["state"])))

    def ch_(c):
        base = 0.0 if sea.get("rows") else float(c.base)          # (as the app's rig: it plays the terms alone)
        return [base, [[float(a), float(w), float(ph)] for a, w, ph in c.terms]]

    mx, my = h["middle"]
    return {"pivot": [float(p.x), float(p.y), float(p.z)], "heave": ch_(mo.heave), "roll": ch_(mo.roll),
            "pitch": ch_(mo.pitch),
            "ends": [[float(mx - h["length"] / 2), float(my), float(h["water"])],      # the hull's two ends at the
                     [float(mx + h["length"] / 2), float(my), float(h["water"])]],     # waterline (spray)
            "hull": [float(h["length"]), float(h["beam"])]}


def seabed_object(scene):
    """The open sea's seabed ("FR Sea: seabed", tag ``seabed``), None without one."""
    sur = _sur()
    return next((ob for ob in sur._objects(scene) if ob.get(sur.TAG) == "seabed"), None)


def bed_xy(scene) -> tuple[float, float]:
    """World (x, y) where the seabed's own coordinates start now (its ripples are drawn in them; a cable into the sea
    moves it aft)."""
    ob = seabed_object(scene)
    if ob is None:
        return 0.0, 0.0
    at = ob.matrix_world.translation
    return float(at.x), float(at.y)


def under_block(scene, ch: dict, sea: dict | None) -> dict | None:
    """The page's ``under`` (task 0143): the open sea's seabed, the cut-away box, the soil section and the water's
    clarity, read from what the app built (the sea's ``fr_seacut_*``, the seabed object, the soil section's
    ``fr_soil_depth``). None on a page without the sea, and when the project's surroundings are not the open sea
    (the Vessel deck and the Quayside have no seabed)."""
    if sea is None or not ch.get("sea"):
        return None
    sur = _sur()
    root = sur.root_object()
    if root is None or root.get("fr_kind") != "SEA":
        return None
    s = scene.fresing
    bed = seabed_object(scene)
    sea_ob = _vm()._sea_object()
    if bed is None or sea_ob is None:
        return None
    level = float(sea_ob.matrix_world.translation.z)
    depth = float(s.sea_depth)
    cut = None
    if all(k in sea_ob for k in sur.CUT_ATTRS):
        o, u, size = (tuple(sea_ob[k]) for k in sur.CUT_ATTRS)
        cut = {"origin": (float(o[0]), float(o[1])), "dir": (float(u[0]), float(u[1])),
               "length": float(size[0]), "width": 2.0 * float(size[1])}
    ground = None
    if cut is not None:
        soil = next((ob for ob in sur._objects(scene) if ob.get(sur.TAG) == "soil"), None)
        if soil is not None and soil.get("fr_soil_depth") is not None:
            ground = {"depth": float(soil["fr_soil_depth"])}
    light = sur._light_now(s)
    return env.under_settings(level - depth, depth, float(s.sea_clarity), light, cut, ground, bed_xy(scene))


def _image_pixels(img) -> np.ndarray:
    w, h = img.size
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    return px.reshape(h, w, 4)


def light_picture(scene, ch: dict):
    """(bpy image, rotation in degrees, shown as the background) of the project's light picture, or None for the
    app's sky (drawn on the page)."""
    from . import world
    s = scene.fresing
    kind = light_kind(s)
    if not ch.get("sky", True):
        return world.studio_image(), float(s.light_rotation), False
    if ch.get("sky_source") == "TIME" or kind in ("SKY", "OVERCAST"):
        return None
    if kind == "HDRI":
        img = world._load_hdri(s.hdri_path if s.background == "HDRI" else s.light_hdri_path)
    elif kind in world.LOOK_IMAGES:
        img = world.look_image(kind)
    else:
        img = None
    # the camera sees the picture only with a 360° photo background; else the project's colour (or transparent)
    return (img or world.studio_image()), float(s.light_rotation), s.background == "HDRI"


def floor_albedo(s) -> list | None:
    """Task 0382: the colour of the app's floor (Shadow or Visible floor, ``world.update_floor``) when the project has
    one, else None (Floor None, or surroundings / a 360° photo's ground are the floor)."""
    from . import surroundings
    if surroundings.wanted(s) == "GROUND":            # task 0638: the gravel under the machine lights it from below
        from ..core import ground_looks
        return [0.7 * float(c) for c in ground_looks.swatch("ground:gravel")]
    if s.floor == "NONE" or surroundings.wanted(s):
        return None
    colour = s.floor_color if s.floor_use_own_color else s.background_color
    return [float(c) for c in colour[:3]]


def is_pack(idb) -> bool:
    """Task 0364: a datablock of the Fresing assets pack (it carries the ``fr_asset`` stamp)."""
    from . import assets
    try:
        return bool(assets.stamp_of(idb).get("id"))
    except Exception:  # noqa: BLE001
        return False


def caps_line(scene, ch: dict, size: int) -> str:
    """Task 0364: the export window's one grey line – what the pack's licence would lower for this export ('' = nothing;
    also without the pack). ``ch``: the export's choices (``quality``, ``sky``), ``size``: the looks' px per tile."""
    from . import assets, assets_looks, world
    photo = looks = False
    try:
        # Only a visible pack photo can be capped. Look up the project's own copy:
        # light_picture is for export and may load a file or even build the studio.
        q = env.QUALITY.get(ch.get("quality"), env.QUALITY["BALANCED"])
        if (assets_caps.lowered(True, q["sky"], "photo") and ch.get("sky", True)
                and ch.get("sky_source") != "TIME" and scene.fresing.background == "HDRI"):
            code = world.photo_id(scene.fresing.hdri_path)
            img = assets.own_copy(scene, "hdri:" + code) if code else None
            if img is not None and is_pack(img):
                width = min(q["sky"], 2 ** int(math.log2(max(img.size[0], 256))))
                photo = assets_caps.lowered(True, width, "photo")
        if assets_caps.lowered(True, size, "look"):
            # task 0711 (0668 FG 8): the file's materials in use – a few hundred – not every object's slots (21 ms a redraw
            # at 25,000 objects)
            looks = any(assets_looks.pack_trees(m) for m in bpy.data.materials if m.users > 0)
    except Exception:  # noqa: BLE001 - a line in a window must never fail
        pass
    return assets_caps.line(photo, looks)


def page_exposure(s, sun_height: float | None) -> float:
    """The page's exposure (task 0855a): the project's, or – while that is still the app's own – what the light on the
    page needs: less glare under a sun ``sun_height`` degrees high, none to take off without one (None)."""
    want = 0.0 if sun_height is None else view_colours.sun_glare(1.0, sun_height)
    from . import weather
    if weather.sky_on(s.id_data) and s.exposure_auto == 0.0:      # the slider adds to what Weather & time takes off
        return float(s.exposure) + want
    return float(view_colours.settle(s.exposure, s.exposure_auto, want)[0])


def sky_block(scene, ch: dict) -> tuple[dict, dict]:
    """(the settings block's ``sky``, pictures {id: (mime, bytes)})."""
    sky, pictures = _sky_block(scene, ch)
    if scene.fresing.true_colours:           # task 0855a: only then (an older project's page is what it was)
        sky["colours"] = "true"
    return sky, pictures


def _sky_block(scene, ch: dict) -> tuple[dict, dict]:
    from . import web3d
    s = scene.fresing
    q = env.QUALITY.get(ch.get("quality"), env.QUALITY["BALANCED"])
    pic = light_picture(scene, ch)
    floor = floor_albedo(s)
    if pic is None:                         # the sky drawn on the page
        if ch.get("sky_source") == "TIME":
            height, turn = float(ch["sun_height"]), float(ch["sun_direction"])
        else:
            height, turn = float(s.sun_elevation), float(s.light_rotation)
        sunny = ch.get("sky_source") == "TIME" or light_kind(s) != "OVERCAST"
        block = {"kind": "SKY", "sun": env.sun_vector(height, turn), "strength": float(s.light_strength),
                 "exposure": page_exposure(s, height if sunny else None), "sun_table": env.sun_table()}      # task 0369: the app's light
        pictures = {}
        if ch.get("sky_source") != "TIME" and light_kind(s) == "OVERCAST":
            # task 0382 (row B): the app lights an overcast sky with its own picture (world.LOOK_IMAGES); the page
            # draws its cloudy sky and takes that picture's light (it was 0.12 x the clear sun on the drawn sky's
            # light: fronts 70 of 255 too dark). Its brightest part (the zenith) gives the page's soft sun.
            from . import world
            img = world.look_image("OVERCAST")
            light = env.shrink(env.equirect_for_page(_image_pixels(img), float(s.light_rotation),
                                                     min(1024, img.size[0])), q["light"])
            if floor is not None:
                light = env.floor_fill(light, floor)
            light, sun, power, colour = env.split_sun(light, env.sun_take("OVERCAST"), radius_deg=60.0)
            pictures["light"] = ("image/vnd.radiance", env.hdr_bytes(light))
            block.update(light="light", sun=sun, sun_power=round(power, 4), sun_colour=colour,
                         shadow=env.shadow_share(light, power, sun))
        elif floor is not None and not project_sea(scene):
            block["floor"] = floor          # task 0382: the app's floor under the sky lights the parts from below
        return block, pictures
    img, rotation, shown = pic
    exposure = page_exposure(s, None)
    src = _image_pixels(img)
    light = env.shrink(env.equirect_for_page(src, rotation, min(1024, img.size[0])), q["light"])
    _sun, share = env.brightest(light)
    band = light[light.shape[0] * 7 // 16: light.shape[0] // 2]          # just above the horizon
    horizon = [float(v) for v in band.reshape(-1, 3).mean(axis=0) * float(s.light_strength)]
    if floor is not None:                   # task 0382: what the app's reflections see below
        light = env.floor_fill(light, floor)
    look = "STUDIO" if not ch.get("sky", True) else light_kind(s)
    # task 0382: the sun takes its light out of the picture (it was counted twice: tops 10–25 too bright)
    light, sun, power, sun_colour = env.split_sun(light, env.sun_take(look))
    pictures = {"light": ("image/vnd.radiance", env.hdr_bytes(light))}
    block = {"kind": "PHOTO", "sun": sun, "sun_share": min(3.0, share / 6.0), "strength": float(s.light_strength),
             "sun_power": round(power, 4), "sun_colour": sun_colour, "shadow": env.shadow_share(light, power, sun),
             "exposure": exposure, "light": "light", "photo": None, "horizon": horizon}
    if shown:
        width = min(q["sky"], 2 ** int(math.log2(max(img.size[0], 256))))
        width = assets_caps.pack_cap(is_pack(img), width, "photo")      # task 0364: never a full-size pack file
        bg = env.equirect_for_page(src, rotation, width) * float(s.light_strength)
        mapped = env.shown(bg, 2.0 ** exposure * 1.15, s.true_colours)
        rgb = core.to_bytes(core.linear_to_srgb(mapped))
        pictures["photo"] = ("image/jpeg", web3d.jpeg(np.flipud(rgb), env.SKY_JPG_QUALITY))
        block["photo"] = "photo"
    else:                                   # a plain background: the project's colour as the app shows it
        colour = s.background_color if s.background == "COLOR" else (0.9, 0.92, 0.95)
        plain = np.array([[float(c) for c in colour[:3]]])
        # task 0855a: with the new colours the colour itself, as Render image puts it behind the machine
        shown_c = plain[0] if s.true_colours else env.agx(plain, 2.0 ** exposure * 1.15)[0]
        block["background"] = [float(c) for c in shown_c]
        block["horizon"] = [float(c) for c in colour[:3]]
    return block, pictures


def block(scene, ch: dict, model_min, model_max, floor: float) -> tuple[dict, dict]:
    """The page's settings block and its pictures for this export."""
    sea = sea_block(scene, ch, model_min, model_max)
    vessel = vessel_block(scene, ch, sea)
    sky, pictures = sky_block(scene, ch)
    from . import web3d                     # task 0516: Animation may be ticked by itself (the camera moves)
    frame = scene.frame_start if web3d.include_animation(scene) else scene.frame_current
    st = env.settings(ch, model_min, model_max, sea=sea, vessel=vessel, sky=sky,
                      time_start=_seconds(scene, frame))
    st["floor"] = float(floor)
    if sea is not None and sea.get("rows") and ch.get("sea_detail", True):      # task 0407: the short waves' loop
        fine = web3d_sea.detail(_sur().sea_spec(scene.fresing))
        if fine is not None:
            st["sea"]["detail"], sheet = fine
            pictures[web3d_sea.DETAIL_PICTURE] = ("image/jpeg", web3d.jpeg(
                np.repeat(np.flipud(sheet)[..., None], 3, axis=2), web3d_sea.DETAIL_QUALITY))
    from . import web3d_wake                 # task 0844a: the water behind the vessel – only with the tick and a wake
    from . import web3d_sail
    trail = web3d_wake.block(scene, sea, web3d_sail.goes(scene)) if ch.get("wake") else None
    if trail is not None:
        st["wake"], picture = trail
        if picture is not None:
            pictures[web3d_wake.PICTURE] = ("application/octet-stream", picture)
    under = under_block(scene, ch, sea)
    if under is not None:                   # task 0143: only with it (older pages stay as they were)
        st["under"] = under
    return st, pictures
