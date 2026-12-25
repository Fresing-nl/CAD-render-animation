"""Test tour set "vessel": Vessel motion – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

import math
import os

from ..tour import (  # noqa: F401
    Build, LOOK, OUT, VESSEL_ANIM, _animation, _boom_joint, _camera, _check, _joint_step, _look, _ob, _shot, _update,
    files_dir, stop, tour_of_file, tour_set)

VESSEL_PROPS = ("PERSON", "IBC")          # beside the 8 m test crane on the deck


@tour_set("vessel", "Vessel motion", "test_crane_a.step", added="0.2.65", changed="0.2.646", order=470)
def build_vessel(b: Build):
    from mathutils import Vector

    from .. import joints
    sc, s = b.scene, b.s
    _look("PRODUCT")
    _boom_joint(sc)
    trolley = _ob(sc, "TROLLEY.ASM")              # rides on the boom (else the boom turns through it)
    joints.create(sc, "SLIDE", [trolley], trolley.matrix_world.translation.copy(), Vector((1, 0, 0)),
                  base=_ob(sc, "BOOM.ASM"), name="Trolley")
    s.env_detail = "DETAILED"
    s.background = "DECK"
    s.sea_state = "CALM"
    s.vessel.heading = "BEAM"
    _update()
    import numpy as np

    from .. import build, props_scale, surroundings  # task 0234: a person and a tank on the deck give the scale
    props = [surroundings.add_prop(sc, kind) for kind in VESSEL_PROPS]
    mn, mx = build.world_bounds(list(build.iter_parts(sc)))
    for ob, (dx, dy) in zip(props, ((-0.2, 1.0), (1.2, 1.6))):      # behind the crane, seen from the camera
        ob.location.x, ob.location.y = float(mx[0]) + dx, float(mx[1]) + dy
    _update()
    crane = np.array([(x, y, z) for x in (mn[0], mx[0]) for y in (mn[1], mx[1]) for z in (mn[2], mx[2])], float)
    _camera(b, "ISO", "Tour deck", lens=24.0, points=np.vstack([crane, props_scale.corners(props)]))
    s.vessel.enabled = True
    _update()
    a = _animation(b, VESSEL_ANIM)
    _joint_step(a, "Boom", 1.0, 6.0, math.radians(20), label="Boom up at sea")
    a.start_shot = _shot(b, "@vessel").name
    # task 0106: the web page with its surroundings (stop "web3d_env"): the project's sea and motion, rain and haze
    from .. import web3d_env
    w = s.web3d
    w.texture_size = "512"
    w.env_mode = "PROJECT"
    web3d_env.fill_from_project(sc)
    w.env_haze = True
    w.env_haze_strength = 30.0
    w.env_rain = True
    w.env_clouds = "SOME"
    _shot(b, "@web3d_env")
    _shot(b, "@web3d_sea")                      # task 0407: the same place; Go puts the storm under it
    s.background = "QUAY"                       # task 0852n: the same crane on the quayside, for its page
    _update()
    _shot(b, "@web3d_quay")
    s.background = "DECK"
    _update()


def _check_vessel(scene):
    from .. import vessel_motion
    _check(vessel_motion.effective(scene), "vessel motion is off (or the surroundings are not the Vessel deck)")
    _check(vessel_motion.rig("pivot") is not None, "the vessel's rig is missing")
    sea = next((o for o in scene.objects if o.get("fr_env") == "sea"), None)
    _check(sea is not None and not sea.constraints, "the sea moves with the vessel")
    pk = vessel_motion.peaks(scene)
    _check(1.0 <= pk.get("roll", 0.0) <= 2.0, f"roll ±{pk.get('roll', 0.0):.2f}° is not a calm beam sea (1-2°)")
    _check(pk.get("roll", 0.0) > 2 * pk.get("pitch", 9.0), "in a beam sea the vessel should roll more than pitch")
    base = _ob(scene, "BASE")
    scene.frame_set(1)
    a = base.matrix_world.copy()
    scene.frame_set(max(2, scene.frame_end // 2))
    moved = (base.matrix_world.translation - a.translation).length
    _check(moved > 0.01, f"the crane's base moved only {moved * 1000:.0f} mm")
    from .. import surroundings
    props = sorted(p.get(surroundings.PROP_TAG) for p in surroundings.props(scene))
    _check(props == sorted(VESSEL_PROPS), f"the deck's props are {props}, not a person and an IBC tank")
    for p in surroundings.props(scene):
        _check(p.constraints.get(vessel_motion.CON) is not None, f"the {p.name} does not ride on the vessel")
    return vessel_motion.words(scene) + "; a person and an IBC tank ride on the deck"


def _custom_sea(scene):
    """The stop shows the older sea (Calm, beam sea): an ocean type picked at the next stop is put back (task 0403)."""
    from .. import sea_settings
    scene.fresing.web3d.env_people = False
    if scene.fresing.sea.type != "CUSTOM":
        sea_settings.apply_type(scene, "CUSTOM")


stop("vessel", LOOK, "vessel", "Vessel motion at sea",
     "The crane stands on the vessel deck in a calm beam sea, a person and an IBC tank beside it for scale: "
     "deck, containers, the person and the crane roll gently (about ±1.5°, once in 11 s), pitch a little and rise and "
     "fall with the long waves while the boom goes up. The sea, the sky and the camera stay put.",
     where="5 Scene & Render > Vessel motion; Props for scale", since="0.2.65", animation=VESSEL_ANIM,
     at=0.5, play=True, check=_check_vessel, auto="clip", changed="0.2.479", setup=_custom_sea, order=170)


def _north_sea(scene):
    """Task 0403: the North Sea type, its waves from the bow quarter."""
    from .. import sea_settings, vessel_motion
    sea_settings.apply_type(scene, "NORTH_SEA")
    vessel_motion.set_waves_from(scene, "BOW")
    _update()


def _check_vessel_type(scene):
    from .. import surroundings, vessel_motion
    from ...core import sea as sea_core
    _check(scene.fresing.sea.type == "NORTH_SEA", "the sea is not the North Sea type")
    _check(vessel_motion.effective(scene) and vessel_motion.rig("pivot") is not None, "vessel motion is not on")
    _check("|sea" in str(vessel_motion.rig("vessel").get("fr_key", "")), "the vessel does not move by the type's sea")
    _check(vessel_motion.swell_rows(scene.fresing) == [], "a swell was added to the type's sea")
    pk = vessel_motion.peaks(scene)
    roll, heave = pk.get("roll", 0.0), pk.get("heave", 0.0)
    _check(1.0 <= roll <= 5.0, f"roll ±{roll:.2f}° is not a North Sea at the bow quarter (1–5°)")
    _check(0.15 <= heave <= 1.2, f"heave ±{heave:.2f} m is not a North Sea's")
    _check(vessel_motion.waves_from(scene)[0] == "BOW", "the waves do not come from the bow quarter")
    spec = surroundings.sea_spec(scene.fresing)
    return (f"{vessel_motion.header(scene)}; Hs {sea_core.hs_total(spec):.1f} m; " + vessel_motion.words(scene))


stop("vessel_type", LOOK, "vessel", "Vessel motion: ocean type",
     "The sea is the North Sea type with its waves from the bow quarter: the deck, the person, the tank and the crane "
     "now roll about ±2–3° and heave about ±0.5 m with the North Sea's own waves and its old swell from the "
     "north-west – more than in the calm sea before, and in step with the waves you see. In Vessel motion the row "
     "'Waves from' says Bow quarter: it is the sea's own 'Waves from' (one direction for both).",
     where="5 Scene & Render > Vessel motion; Background & surroundings > Sea", since="0.2.479",
     animation=VESSEL_ANIM, at=0.5, play=True, check=_check_vessel_type, auto="clip", setup=_north_sea, order=175)


def _check_web3d_env(scene):
    """Web 3D model with surroundings (task 0106): export the crane on the deck with the sea, vessel motion, sky,
    haze and rain next to the tour and read the page's settings back."""
    import tempfile

    from ...core import web3d as core
    from ...core import web3d_env as env
    from .. import web3d, web3d_env
    folder, version = tour_of_file(scene)
    out_dir = files_dir(folder, version) if folder else tempfile.mkdtemp(prefix="fr_tour_web3d_env_")
    os.makedirs(out_dir, exist_ok=True)
    ch = web3d_env.choice(scene)
    _check(ch is not None and ch["sea"] and ch["vessel"], "Surroundings on the page is not 'As in the project' "
                                                          "with the sea and vessel motion")
    out = web3d.export(scene, os.path.join(out_dir, "Crane at sea web 3D.glb"), size=512, surroundings=ch, light="LIVE")
    with open(out["path"], "rb") as fh:
        bad = core.problems(fh.read())
    _check(not bad, f"the file is not valid glTF: {bad[:1]}")
    with open(out["html"], encoding="utf-8") as fh:
        st = env.page_settings(fh.read())
    _check(st["sea"] and st["vessel"] and st["haze"] and st["rain"], "the page lacks the sea, the motion, haze or rain")
    if ch["sea_state"] == "TYPE":                                # task 0407: the project's own ocean type
        _check(len(st["sea"].get("rows") or []) == 64, "the page's sea is not the project's ocean type")
        _check(bool(st["sea"].get("detail")), "the page has no short waves")
    else:
        _check(st["sea"]["state"] == scene.fresing.sea_state, "the page's sea is not the project's")
    return f"{out['text']}; on the page: {out.get('env_items', '')} (Open page in the panel)"


stop("web3d_env", OUT, "vessel", "Web 3D model with surroundings",
     "Go saves the crane on the vessel deck as a web 3D model with its surroundings in the Learning hub's folder "
     "(about 20 s). Press "
     "Open page in 5 Scene & Render > Web 3D model: your browser shows the crane on the deck on a moving calm sea "
     "under a sky with some clouds; the deck rolls gently with the waves, it rains lightly and the horizon is hazy; "
     "the sun's shadows move with the boom. Drag to turn, scroll to zoom. The fold Surroundings on the page shows "
     "what was picked.", where="5 Scene & Render > Web 3D model > Surroundings on the page", since="0.2.86",
     check=_check_web3d_env, changed="0.2.370", setup=_custom_sea, order=1480)


def _storm_page(scene):
    """Task 0407: a storm under the crane, on the page as in the app."""
    from .. import sea_settings, web3d_env
    sea_settings.apply_type(scene, "STORM")
    _update()
    web3d_env.fill_from_project(scene)
    scene.fresing.web3d.env_sea_detail = True


stop("web3d_sea", OUT, "vessel", "Your own sea on the 3D page",
     "The sea is the Storm type now. Go saves the crane on the deck as a web 3D model again (about 20 s). Press Open "
     "page in 5 Scene & Render > Web 3D model: the page's sea is the storm of your project – high waves with sharp "
     "crests, its dark water and white caps on the steep ones, and the deck rolls and heaves as in the app. Seen "
     "close by, short waves run over the big ones (they appear about a second after the page); it still rains, now with "
     "spray at the bow. In Surroundings on "
     "the page the sea says Project's; Fine waves is the tick for the short ones.",
     where="5 Scene & Render > Web 3D model > Surroundings on the page", since="0.2.646", check=_check_web3d_env,
     setup=_storm_page, order=1485)


def _quay_page(scene):
    """Task 0852n: the quayside with the person and the tank, on the page."""
    from .. import web3d_env
    _custom_sea(scene)
    w = scene.fresing.web3d
    w.env_mode = "PROJECT"
    web3d_env.fill_from_project(scene)
    w.env_haze = w.env_rain = False
    w.env_people = True


def _check_web3d_quay(scene):
    """The page has the quay, the ship and the props; the lines before Export say what it takes."""
    import tempfile

    from ...core import web3d as core
    from .. import web3d, web3d_around, web3d_env
    folder, version = tour_of_file(scene)
    out_dir = files_dir(folder, version) if folder else tempfile.mkdtemp(prefix="web3d_quay_")
    os.makedirs(out_dir, exist_ok=True)
    _check(scene.fresing.background == "QUAY", "the crane does not stand on the quayside")
    est = web3d_around.estimate(scene)
    _check(est["people"] is not None, "the tick People and props finds no person")
    lo, hi, _known = web3d_around.time_of(scene)
    _check(0 < lo <= hi, "the time before Export is missing")
    out = web3d.export(scene, os.path.join(out_dir, "Crane on the quay web 3D.glb"), size=512,
                       surroundings=web3d_env.choice(scene), light="LIVE")
    with open(out["path"], "rb") as fh:
        doc, _bin = core.read_glb(fh.read())
    kinds = [n["extras"]["fr_ar"] for n in doc["nodes"] if "fr_ar" in n.get("extras", {})]
    _check(len(kinds) >= 3, f"only {len(kinds)} pieces of the quay and its ship are on the page")
    _check("the quay and the ship" in out.get("env_items", "") and "people and props" in out["env_items"],
           f"on the page: {out.get('env_items', '')}")
    return f"{out['text']}; on the page: {out['env_items']} (Open page in the panel)"


stop("web3d_quay", OUT, "vessel", "The quay and the ship on the 3D page",
     "The crane stands on the quayside now. Go saves it as a web 3D model (about a minute). Press Open page in 5 Scene & "
     "Render > Web 3D model: the crane stands on the quay with the ship alongside, the person and the tank beside it, "
     "the sea behind and the land round it; drag to turn, scroll out to see it all. In Surroundings on the page the "
     "ticks Ground, Hall and People and props each say what they add in MB and in time; a tick with nothing in this "
     "project is grey. Under Export… two lines say how long the export takes on this PC and what will not be on the "
     "page.", where="5 Scene & Render > Web 3D model > Surroundings on the page", since="next",
     check=_check_web3d_quay, setup=_quay_page, order=1487)
