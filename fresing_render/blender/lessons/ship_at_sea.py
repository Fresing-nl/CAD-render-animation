"""The lesson "The ship at sea" (task 0771): the sea cable test model (test_sea.step: a stern deck with rollers and a
horn) whose cable already hangs into the sea when the lesson starts (``arrange``: read and put into the sea as in the
lesson "Cable into the sea", 15 m of water, layback 20 m). 8 steps: an ocean type (Baltic), Vessel motion on, Vessel
at work Ahead at 4 knots (the wake), the lay built, the sea changed after Build (Shallow coast, with a current) – the
cable is worked out again, a job with Cancel that takes the Build off, and Build again –, a Draft picture and the
video put in the render queue.

The thrusters of Vessel at work are not taught: this model has none (the test tour's set "vessel_work" shows them on
the workboat). Each step's ``do`` is the button's own call. The test tour's set "ship_at_sea"
(``tour_sets/ship_at_sea.py``) runs ``arrange`` and these steps.
"""

from __future__ import annotations

import bpy

from ..lesson import Lesson, Step, lesson
from . import into_sea as S

FIRST, LATER = "BALTIC", "SHALLOW"      # the ocean type picked, and the one it changes to after Build
SPEED_KN = 4.0                          # knots: Vessel at work Ahead at the vessel speed of Weather & time
PAY, SECONDS = 60.0, 8.0                # m/min, s: the lay
ANIM = "At sea"


def arrange(scene) -> None:
    """The cable already on the ship: read from its part and hung into the sea (Open sea, water level 2 m, 15 m of
    water, layback 20 m) – once; a new project and the import step call it."""
    if S.cable(scene) is not None or scene.fresing.model_count == 0:
        return
    S._read(scene)
    S._sea(scene)


def _import(scene):
    from .. import tour
    if scene.fresing.model_count == 0:
        res = bpy.ops.fresing.import_step(filepath=tour.SETS["ship_at_sea"].models[0], quality="draft")
        if res != {"FINISHED"}:
            raise RuntimeError(f"Import STEP returned {res}")
    arrange(scene)


def _ready(scene) -> bool:
    return scene.fresing.model_count > 0 and S.in_sea(scene)


def _type(name: str):
    def do(scene):
        scene.fresing.sea.type = name
    return do


def _first_done(scene) -> bool:
    return scene.fresing.sea.type in (FIRST, LATER)


def _motion(scene):
    """5 Scene & Render > Vessel motion: tick it."""
    scene.fresing.vessel.enabled = True


def _moving(scene) -> bool:
    from .. import vessel_motion
    return vessel_motion.effective(scene)


def _motion_why(scene) -> str:
    s = scene.fresing
    if s.vessel.enabled and s.background not in ("SEA", "DECK"):
        return "the vessel moves only in Open sea or on a Vessel deck (5 Scene & Render > Background)"
    return ""


def _work(scene):
    """5 Scene & Render > Weather & time: Vessel speed 4 kn; Vessel at work: Ahead."""
    from .. import vessel_work
    scene.fresing.weather.vessel_speed = SPEED_KN
    vessel_work.settings(scene).mode = "AHEAD"


def _working(scene) -> bool:
    from .. import vessel_work
    return vessel_work.settings(scene).mode == "AHEAD" and float(scene.fresing.weather.vessel_speed) >= 1.0


def _work_why(scene) -> str:
    from .. import vessel_work
    if vessel_work.settings(scene).mode == "AHEAD" and float(scene.fresing.weather.vessel_speed) < 1.0:
        return f"Ahead at 0 knots leaves no wake: Speed {SPEED_KN:g} kn under Ahead (tick Weather & time if it is grey)"
    return ""


def lay_step(scene):
    it = S.cable(scene)
    if it is None or not it.joint:
        return None
    for a in scene.fresing.animations:
        for b in a.blocks:
            if b.kind == "MOTOR" and b.joint == it.joint and S._near(b.speed_mmin, PAY) \
                    and S._near(b.duration, SECONDS):
                return a, b
    return None


def _motor(scene):
    """Cables and paths: Add a Run motor step; in 6 Animation 60 m/min for 8 s; Build & play."""
    s = scene.fresing
    got = lay_step(scene)
    if got is None:
        mine = S._motor_step(scene)
        if mine is None:
            S._active(scene, S.cable(scene))
            res = bpy.ops.fresing.cable_motor_step()
            if res != {"FINISHED"}:
                raise RuntimeError(f"Add a Run motor step returned {res}")
            a = s.animations[s.animations_index]
            b = a.blocks[len(a.blocks) - 1]
        else:
            a, b = mine
        if s.animations.get(ANIM) is None:
            a.name = ANIM
        a.tail, a.fps = 0.0, "25"
        a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"
        b.start, b.duration, b.easing, b.speed_mmin = 0.0, SECONDS, "LINEAR", PAY
        got = lay_step(scene)
    _build(scene)


def _build(scene):
    s = scene.fresing
    got = lay_step(scene)
    if got is not None:
        s.animations_index = list(s.animations).index(got[0])
    res = bpy.ops.fresing.anim_build()
    if res != {"FINISHED"}:
        raise RuntimeError(f"Build & play returned {res}")


def built(scene) -> bool:
    got = lay_step(scene)
    return got is not None and scene.fresing.anim_baked == got[0].name


def _motor_why(scene) -> str:
    got = S._motor_step(scene)
    if got is None:
        return ""
    _a, b = got
    if not (S._near(b.speed_mmin, PAY) and S._near(b.duration, SECONDS)):
        return f"in 6 Animation: the step's Speed {PAY:g} m/min and Duration {SECONDS:g} s"
    return "now Build & play"


def _change(scene):
    """5 Scene & Render > Sea: Ocean type Shallow coast. In the window the cable is worked out again as a job (its
    progress under Cables and paths, Cancel beside it); in the background at once. Cancel: the Build comes off – then
    Build & play again."""
    s = scene.fresing
    if s.sea.type != LATER:
        s.sea.type = LATER
    bpy.context.view_layer.update()
    if not built(scene):
        _build(scene)


def _changed(scene) -> bool:
    from .. import rebake
    return scene.fresing.sea.type == LATER and built(scene) and not rebake.running(scene)


def _change_why(scene) -> str:
    from .. import rebake
    if scene.fresing.sea.type != LATER:
        return ""
    if rebake.running(scene):
        return "the cable is being worked out for the new sea: wait, or Cancel and Build & play again"
    if not built(scene):
        return "the Build came off (Cancel): press Build & play again"
    return ""


def _still(scene):
    """Make > Picture quality Draft, the playhead at the lay's end, then 7 Render queue > Add > Current view."""
    scene.fresing.quality = "draft"
    scene.frame_set(scene.frame_end)
    res = bpy.ops.fresing.queue_add(kind="STILL")
    if res != {"FINISHED"}:
        raise RuntimeError(f"Add to queue returned {res}")


def _still_queued(scene) -> bool:
    from ..lesson import own_jobs
    return any(j.kind == "STILL" and j.quality == "draft" for j in own_jobs(scene))


def _lay_anim(scene):
    """The animation with the lay's Run motor step – whatever the user named it (the lesson names it At sea)."""
    got = lay_step(scene) or S._motor_step(scene)
    return got[0] if got is not None else None


def _video(scene):
    """6 Animation: the lay's Quality Draft; 7 Render queue > Add > Animation (the lay's animation)."""
    a = _lay_anim(scene)
    if a is None:
        raise RuntimeError("no animation with the lay's Run motor step: build the lay first")
    a.quality = "draft"
    res = bpy.ops.fresing.queue_add(kind="ANIMATION", name=a.name, again=True)
    if res != {"FINISHED"}:
        raise RuntimeError(f"Render animation returned {res}")


def _video_queued(scene) -> bool:
    from ..lesson import own_jobs
    a = _lay_anim(scene)
    return a is not None and any(j.kind == "ANIMATION" and j.animation == a.name and j.quality == "draft"
                                 for j in own_jobs(scene))


def sea_words(scene) -> str:
    from .. import vessel_motion
    pk = vessel_motion.peaks(scene) if vessel_motion.effective(scene) else {}
    if not pk:
        return ""
    return (f"Roll ±{pk.get('roll', 0.0):.1f}°, pitch ±{pk.get('pitch', 0.0):.1f}°, "
            f"heave ±{pk.get('heave', 0.0):.2f} m")


SHIP_AT_SEA = lesson(Lesson(
    "ship_at_sea", "The ship at sea",
    "The stern with its cable already in the sea: an ocean type, vessel motion, the wake of a vessel at work, the lay "
    "built, the sea changed after Build (the cable worked out again, Cancel and Build again), a picture and a video",
    [
        Step("import.step", "A stern with its cable in the sea",
             "The stern deck is in, and its cable already hangs from the horn into the sea: 15 m of water, the "
             "touch-down 20 m behind the horn (as you made it in the lesson Cable into the sea).",
             more="The sea is a plain, calm one so far. This lesson makes it a real sea, moves the ship in it and "
                  "lets the cable follow.",
             do=_import, done=_ready),
        Step("scene.ocean_types", "An ocean type: Baltic",
             "5 Scene & Render > Background & surroundings > Sea: Ocean type Baltic – short, steep waves, Hs about "
             "1.4 m.",
             more="Each ocean type is a whole sea: waves, swell, current, foam. Simple shows its 7 main controls, More "
                  "all 18; a changed control says \"(changed)\" after the type's name.",
             do=_type(FIRST), done=_first_done, point={"panel": "FRESING_PT_scene", "prop": "type"}),
        Step("offshore.vessel_motion", "The ship moves with the waves",
             "5 Scene & Render > Vessel motion: tick Move with the sea. The ship heaves, pitches and rolls on the Baltic's own "
             "waves; the cable hangs from the moving horn.",
             more="The motion comes from the waves under the hull, with a long swell under them, and a roll at the "
                  "hull's own period. Heading turns the ship to the waves: beam seas roll it most.",
             do=_motion, done=_moving, why=_motion_why, told=sea_words,
             point={"panel": "FRESING_PT_vessel_motion", "prop": "enabled"}),
        Step("offshore.vessel_work", "Under way: the wake",
             f"5 Scene & Render > Vessel at work: Ahead, then its Speed {SPEED_KN:g} kn (it is the vessel speed of "
             "Weather & time: if Speed is grey, tick Weather & time first) – a white wake trails behind the stern and "
             "waves fan out from the hull.",
             more="Vessel at work also pushes sideways or holds its place on its thrusters (DP), with their jets in "
                  "the water; this stern has no thrusters – the workboat of the test tour has.",
             do=_work, done=_working, why=_work_why, point={"panel": "FRESING_PT_vessel_work", "prop": "mode"}),
        Step("animation.motor", "The lay at sea: built and played",
             "4 Motion > Cables and paths: Add a Run motor step – it comes with the cable's joint picked; in 6 "
             f"Animation {PAY:g} m/min for {SECONDS:g} s, then Build & play: the ship moves in the waves and the cable "
             "pays out from the moving horn into the sea.",
             do=_motor, done=built, why=_motor_why, play=True,
             point={"panel": "FRESING_PT_cables", "button": "fresing.cable_motor_step"}),
        Step("animation.build", "The sea changes after Build",
             "Ocean type Shallow coast. The built cable was worked out for the Baltic: it is worked out again by "
             "itself – on this small stern in a few seconds; on a big project a progress line under Cables and paths "
             "shows it, with Cancel (Cancel takes the Build off: then Build & play again). The cable follows the new "
             "sea, leaning in its current.",
             more="A change of the sea, the vessel motion, its speed or the water level after Build works the cables "
                  "and hoses out again by itself; on a big project that takes a while, so it runs as a job you can "
                  "stop. A cancelled job never leaves half-worked shapes: the Build comes off instead.",
             do=_change, done=_changed, why=_change_why, point={"panel": "FRESING_PT_scene", "prop": "type"}),
        Step("queue.still", "A picture at sea",
             "Make: Picture quality Draft, the playhead at the end of the lay, then 7 Render queue > Add > Current "
             "view: a picture of the ship at sea.",
             do=_still, done=_still_queued, point={"panel": "FRESING_PT_queue", "button": "fresing.queue_add"}),
        Step("queue.video", "A clip at sea",
             "In 6 Animation the lay's Quality: Draft; then 7 Render queue > Add > Animation (the lay's animation): "
             "the lay at sea as a Draft video. Start queue renders both – Draft on the processor still takes a while.",
             do=_video, done=_video_queued, point={"panel": "FRESING_PT_queue", "button": "fresing.queue_add"}),
    ], arrange=arrange))
