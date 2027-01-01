"""Test tour set "vessel_work": Vessel at work – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

import math
import os

from ..tour import (
    Build, MOTION, OUT, VESSEL_ANIM, _animation, _camera, _check, _look, _shot, _update, files_dir, stop, tour_of_file,
    tour_set,
)


@tour_set("vessel_work", "Vessel at work", "test_thrusters.step", added="0.2.127", changed="0.2.730", order=230)
def build_vessel_work(b: Build):
    """Task 0154: a workboat with two azimuths and a bow thruster sails ahead at 8 knots, then pushes sideways."""
    from mathutils import Matrix, Vector

    from .. import vessel_work
    sc = b.scene
    _look("PRODUCT")
    vessel_work.set_up_test_model(sc)
    _update()
    cam = _camera(b, "ISO", "Tour view", lens=28.0)
    root = next(o for o in sc.objects if o.get("fr_uid") == "TEST.THRUSTERS#1")      # task 0234: from the port
    w = root.matrix_world                                                            # bow, closer: the hull, its
    at, look = w @ Vector((54.0, 30.0, 13.0)), w @ Vector((16.0, 2.0, -0.5))        # wake and the jets to port
    cam.matrix_world = Matrix.Translation(at) @ (look - at).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    cam.data.clip_end = 5000.0
    shot = _shot(b, "Tour: vessel at work")
    w3 = sc.fresing.web3d                                 # task 0844a: the 3D page with her wake
    w3.texture_size, w3.env_mode = "512", "PROJECT"
    from .. import web3d_env
    web3d_env.fill_from_project(sc)
    a = _animation(b, VESSEL_ANIM, shot.name)
    blk = a.blocks.add()
    blk.kind, blk.start, blk.duration, blk.easing = "VESSEL", 3.0, 3.0, "SMOOTH"
    blk.vw_mode, blk.vw_side, blk.vw_thrust = "DP", "STBD", 0.7
    blk = a.blocks.add()                                  # (a still moment at the end)
    blk.kind, blk.start, blk.duration, blk.easing = "VESSEL", 8.0, 2.0, "SMOOTH"
    blk.vw_mode, blk.vw_side, blk.vw_thrust = "DP", "STBD", 0.7


def _check_vessel_work(scene):
    """Along the built animation: the wake's speed channel goes from 8 knots to 0, the bow thruster's load up, the
    azimuths steer from 0 to -90° and every propeller turns."""
    import math

    from ...core import vessel_work as vw_core
    from .. import joints, vessel_work
    rows = list(scene.fresing.vessel_work.thrusters)
    _check([r.kind for r in rows] == ["AZIMUTH", "AZIMUTH", "TUNNEL"], "the three thrusters were not found")
    out = []
    for f in (scene.frame_start + 25, scene.frame_end):
        scene.frame_set(f)
        _update()
        out.append((float(scene.get(vw_core.prop("ahead"), -1)), float(scene.get(vw_core.prop("t2"), -1)),
                    joints.get_value(joints.find(scene, rows[0].steer)),
                    [joints.get_value(joints.find(scene, r.joint)) for r in rows]))
    (v0, t0, s0, p0), (v1, t1, s1, p1) = out
    _check(abs(v0 - 8.0) < 1e-3 and v1 == 0.0, f"the speed went from {v0:.1f} to {v1:.1f} knots, not 8 to 0")
    _check(t0 == 0.0 and abs(t1 - 0.7) < 1e-3, f"the bow thruster's load went from {t0:.2f} to {t1:.2f}, not 0 to 0.7")
    _check(abs(s0) < 1e-4 and abs(s1 + math.pi / 2) < 1e-3, f"the azimuth steered from {math.degrees(s0):.0f}° to "
           f"{math.degrees(s1):.0f}°, not 0 to -90°")
    _check(all(abs(b - a) > 1.0 for a, b in zip(p0, p1)), "a propeller did not turn")
    _check(vessel_work.stored_layout(scene) is not None, "the sea was built without the vessel's water")
    return "8 kn to 0, bow thruster to 70 %, azimuths steered to -90°, 3 propellers turning"


stop("vessel_work", MOTION, "vessel_work", "Vessel at work: wake and jets",
     "A blue workboat (a fine bow under a raised forecastle, a white wheelhouse) sails ahead, seen from close by off "
     "its port bow: a white wake trails behind its stern, a stream from each propeller, fading and breaking up; its waves fan out "
     "behind the bow in a wedge each side (about 20° to the track) and white water rolls off the bow. After 3 s it "
     "slows to a stop and pushes sideways: the azimuths under the stern swing round, the wake fades, and white, boiling "
     "jets stream out from the port side – the bow thruster's and the azimuths' – while the propellers turn. They "
     "spread, break up and turn milky; nothing jumps on the way.",
     where="5 Scene & Render > Vessel at work; 6 Animation: Vessel at work step", animation=VESSEL_ANIM, play=True,
     since="0.2.127", check=_check_vessel_work, auto="clip", changed="0.2.730", order=690)


def _wake_page(scene):
    """Task 0844a: the film's water on the page: the tick Wake on, with the animation."""
    from .. import web3d_env
    web3d_env.fill_from_project(scene)
    scene.fresing.web3d.env_wake = True
    scene.fresing.web3d.animation_shown = True


def _check_web3d_wake(scene):
    """The workboat saved as a page twice: with the wake (its picture read back) and without (nothing of it in the file)."""
    import tempfile

    from ...core import web3d_env as env
    from .. import web3d, web3d_env, web3d_wake
    folder, version = tour_of_file(scene)
    out_dir = files_dir(folder, version) if folder else tempfile.mkdtemp(prefix="fr_tour_web3d_wake_")
    os.makedirs(out_dir, exist_ok=True)
    _check(web3d_wake.has(scene), "the project's water shows no wake")
    size, page = {}, {}
    for on in (False, True):
        out = web3d.export(scene, os.path.join(out_dir, "Workboat web 3D.glb"), size=256, light="LIVE",
                           surroundings=dict(web3d_env.choice(scene), wake=on))
        with open(out["html"], encoding="utf-8") as fh:
            page[on] = fh.read()
        size[on] = os.path.getsize(out["html"])
    _check("FRWake" not in page[False] and "wake" not in env.page_settings(page[False]), "unticked, the page still holds the wake")
    wk = env.page_settings(page[True]).get("wake")
    _check(wk and wk["kind"] == "MAP" and 'id="fr-pic-wake"' in page[True], "the film's wake is not on the page")
    more = (size[True] - size[False]) / 1e6
    _check(more < 0.5, f"the wake adds {more:.2f} MB (at most 0.5)")
    return f"{out['text']}; the wake adds {more * 1000:.0f} kB (Open page in the panel)"


stop("web3d_wake", OUT, "vessel_work", "The wake on the 3D page",
     "Go saves the workboat with its film as a web 3D model (a few seconds). Press Open page in 5 Scene & Render > Web 3D "
     "model: the boat sails ahead with the wake of your project behind it – white behind the stern, turquoise further back, "
     "her waves fanning out from the bow, loose white patches along a line on each side of it. After 3 s she slows down, the white fades and the "
     "trail stops growing. In the page's settings (the gear) Wake stands beside Sea: switch it off and on. In Surroundings on the page "
     "the tick Wake decides whether it goes into the file.",
     where="5 Scene & Render > Web 3D model > Surroundings on the page", animation=VESSEL_ANIM, since="0.2.682", changed="0.2.730",
     check=_check_web3d_wake, setup=_wake_page, order=1486)
