"""The lesson "Cable into the sea" (task 0771): the sea cable test model (test_sea.step, tools/make_test_sea.py: a stern
deck with three rollers and a horn – a short curved chute – and a cable lying over them, its end under water). 8 steps:
the cable read from CAD, the open sea as the North Sea (a current; it brings 35 m of water), Into the sea with the water
depth and the layback typed (the span leans in the current), its kind Offshore power cable Ø 120 (the standard's
smallest bend, 20 × Ø, is more than the horn's radius: a warning in offshore units), a camera at the touch-down through
the cut-away (Keep the touch-down in view, Fit to the camera), a Run motor step built and played, and the bend and pull
along the cable – the tightest bend found, the cable's own MBR from its data sheet typed.

The lesson's id is "into_sea": the test tour's older set "sea_cable" (the same model with a CPS set and a label) keeps
its id and stops. Each step's ``do`` is the button's own call, or what the button's clicks end in. The test tour's set
"into_sea" (``tour_sets/into_sea.py``) runs these steps.
"""

from __future__ import annotations

import bpy

from ..lesson import Lesson, Step, import_model, lesson

PART = "CABLE"
DRAFT, DEPTH, LAYBACK = 2.0, 15.0, 20.0     # m: water level over the keel, water depth, layback typed
KIND, SIZE = "OFFSHORE", "O120"             # Offshore power cable Ø 120 mm: its standard smallest bend 20 × Ø = 2.4 m
OWN_MBR = 1.8                               # m: the cable's own smallest bend, from its data sheet (15 × Ø)
OCEAN = "NORTH_SEA"                         # an ocean type with a current (0.6 m/s)
SPEED, SECONDS = 60.0, 8.0                  # m/min, s: 8 m paid out
ANIM = "Into the sea"
CAMERA = "Touch-down"
LENS = 22.0


def _near(a, b, tol=0.05) -> bool:
    return abs(float(a) - float(b)) < tol


def cable(scene):
    """The lesson's cable: the one read from the part CABLE (whatever it was named), or None."""
    from .. import build
    for it in scene.fresing.cables:
        if it.part is not None and it.part.get(build.PROP_NAME) == PART:
            return it
    return None


def _active(scene, it) -> None:
    s = scene.fresing
    names = [c.name for c in s.cables]
    if it is not None and it.name in names:
        s.cables_index = names.index(it.name)


def _read(scene):
    """4 Motion > Cables and paths: select the cable, Add cable (it is read from the part)."""
    from .. import build
    if cable(scene) is not None:
        return
    ob = next((o for o in scene.objects if o.get(build.PROP_NAME) == PART), None)
    if ob is None:
        raise RuntimeError("the model has no part 'CABLE': import the sea cable model first")
    res = bpy.ops.fresing.cable_add(part=ob.name)
    if res != {"FINISHED"}:
        raise RuntimeError(f"Add cable returned {res}")


def _read_why(scene) -> str:
    from .. import build
    if len(scene.fresing.cables) and cable(scene) is None:
        names = [c.part.get(build.PROP_NAME) for c in scene.fresing.cables if c.part is not None]
        return f"that cable was read from {names}: select the long cable lying over the rollers and the horn"
    return ""


def in_sea(scene) -> bool:
    it = cable(scene)
    return it is not None and it.b_kind == "SEA"


def _sea_done(scene) -> bool:
    s = scene.fresing
    it = cable(scene)
    return (in_sea(scene) and s.background == "SEA" and _near(s.water_level, DRAFT)
            and _near(it.sea_depth or s.sea_depth, DEPTH) and _near(it.sea_layback, LAYBACK))


def _sea(scene):
    """5 Scene & Render > Background: Open sea, water level 2 m, depth 15 m; Cables and paths > Into the sea, layback
    20 m."""
    s = scene.fresing
    if s.background != "SEA":
        s.background = "SEA"
    s.water_level, s.sea_depth = DRAFT, DEPTH
    it = cable(scene)
    _active(scene, it)
    if it.b_kind != "SEA":
        res = bpy.ops.fresing.cable_sea_add()
        if res != {"FINISHED"}:
            raise RuntimeError(f"Into the sea returned {res}")
        it = cable(scene)
    it.sea_layback = LAYBACK


def _sea_why(scene) -> str:
    s = scene.fresing
    it = cable(scene)
    if it is None or it.b_kind != "SEA":
        return ""
    off = []
    if s.background != "SEA":
        off.append("Open sea in 5 Scene & Render > Background")
    if not _near(s.water_level, DRAFT):
        off.append(f"water level {DRAFT:g} m (it is {s.water_level:g})")
    if not _near(it.sea_depth or s.sea_depth, DEPTH):
        off.append(f"water depth {DEPTH:g} m (it is {it.sea_depth or s.sea_depth:g})")
    if not _near(it.sea_layback, LAYBACK):
        off.append(f"Layback {LAYBACK:g} m in Into the sea (it is {it.sea_layback:g})")
    return ("set " + ", ".join(off)) if off else ""


def _kind(scene):
    """The cable's box: Kind Offshore power cable, Size O120."""
    it = cable(scene)
    _active(scene, it)
    if it.cable_kind != KIND:
        it.cable_kind = KIND
        it = cable(scene)
    if it.size_id != SIZE:
        it.size = SIZE


def _kind_done(scene) -> bool:
    it = cable(scene)
    # (the size itself turns Custom once the data sheet's MBR is typed in the last step: the Ø says it)
    return it is not None and it.cable_kind == KIND and abs(float(it.diameter) - 0.12) < 5e-4 and in_sea(scene) \
        and (it.size_id == SIZE or float(it.mbr) > 0.0)


def _kind_why(scene) -> str:
    it = cable(scene)
    if it is None or not in_sea(scene):
        return ""
    if it.cable_kind != KIND:
        return "Kind: Offshore power cable"
    if it.size_id != SIZE:
        return f"Size: {SIZE[1:]} mm (the cable is Ø 120 mm)"
    return ""


def bend_words(scene) -> str:
    """The bend box's first line and the MBR (``paths_sea.bends``), e.g. "Bend at 'HORN': R 2.00 m – under the MBR
    2.40 m"."""
    from .. import paths_sea
    it = cable(scene)
    if it is None or not in_sea(scene):
        return ""
    b = paths_sea.bends(scene, it)
    if not b.get("wheel"):
        return ""
    return (f"Bend at '{b['wheel']}': R {float(b['wheel_r']):.2f} m"
            + (" – under the MBR " if b["wheel_low"] else ", MBR ") + f"{float(b['mbr']):.2f} m")


def _ocean(scene):
    """5 Scene & Render > Background & surroundings: Open sea; under Sea: Ocean type North Sea (it has a current, and
    35 m of water – the next step types the lesson's 15)."""
    s = scene.fresing
    if s.background != "SEA":
        s.background = "SEA"
    s.sea.type = OCEAN


def _ocean_done(scene) -> bool:
    s = scene.fresing
    return s.background == "SEA" and s.sea.type == OCEAN


def _ocean_why(scene) -> str:
    s = scene.fresing
    if s.background == "SEA" and s.sea.type != OCEAN:
        return "under Sea: Ocean type North Sea (it is Custom or another type)"
    return ""


def current_words(scene) -> str:
    from .. import paths_sea
    it = cable(scene)
    if it is None or not in_sea(scene):
        return ""
    try:
        return paths_sea.current_words(scene, it)
    except Exception:  # noqa: BLE001 - a line of words only
        return ""


def touchdown(scene):
    from .. import paths_sea
    it = cable(scene)
    if it is None or it.b_kind != "SEA":
        return None
    got = paths_sea.tdp_world(scene, it)
    return None if got is None else got[1]


def sees_touchdown(scene) -> bool:
    from . import lay as L
    return bool(scene.fresing.sea_cutaway) and L.sees(scene, scene.camera, touchdown(scene))


def _camera(scene):
    """5 Scene & Render: tick Cut-away behind the stern (Keep the touch-down in view is on by itself), turn the view
    until the touch-down is in the middle, Add camera > Where I look now, then Fit to the camera."""
    from .. import cameras, paths_sea
    from . import lay as L
    s = scene.fresing
    if not s.sea_cutaway:
        s.sea_cutaway = True
    s.sea_cut_camera = True
    m = paths_sea.view_matrix(scene, cable(scene))
    if m is None:
        raise RuntimeError("the cable does not touch the seabed: Into the sea first")
    L._add_camera(scene, CAMERA, m)
    scene.camera.data.lens = LENS
    cameras._see_far_enough(scene)
    res = bpy.ops.fresing.sea_cut_fit()
    if res != {"FINISHED"}:
        raise RuntimeError(f"Fit to the camera returned {res}")


def _camera_why(scene) -> str:
    if not scene.fresing.sea_cutaway:
        return "tick Cut-away behind the stern (5 Scene & Render) first: the water hides the touch-down"
    if touchdown(scene) is not None and scene.camera is not None:
        return ("the camera does not see the touch-down: turn the view until the cable meets the seabed in the middle, "
                "then Add camera > Where I look now and Fit to the camera")
    return ""


def lay_step(scene):
    it = cable(scene)
    if it is None or not it.joint:
        return None
    for a in scene.fresing.animations:
        for b in a.blocks:
            if b.kind == "MOTOR" and b.joint == it.joint and _near(b.speed_mmin, SPEED) and _near(b.duration, SECONDS):
                return a, b
    return None


def _motor_step(scene):
    it = cable(scene)
    if it is None or not it.joint:
        return None
    for a in scene.fresing.animations:
        for b in a.blocks:
            if b.kind == "MOTOR" and b.joint == it.joint:
                return a, b
    return None


def _motor(scene):
    """Cables and paths: Add a Run motor step; in 6 Animation 60 m/min for 8 s; Build & play."""
    s = scene.fresing
    got = lay_step(scene)
    if got is None:
        mine = _motor_step(scene)
        if mine is None:
            _active(scene, cable(scene))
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
        b.start, b.duration, b.easing, b.speed_mmin = 0.0, SECONDS, "LINEAR", SPEED
        got = lay_step(scene)
    s.animations_index = list(s.animations).index(got[0])
    res = bpy.ops.fresing.anim_build()
    if res != {"FINISHED"}:
        raise RuntimeError(f"Build & play returned {res}")


def _built(scene) -> bool:
    got = lay_step(scene)
    return got is not None and scene.fresing.anim_baked == got[0].name


def _motor_why(scene) -> str:
    got = _motor_step(scene)
    if got is None:
        return ""
    _a, b = got
    if not (_near(b.speed_mmin, SPEED) and _near(b.duration, SECONDS)):
        return f"in 6 Animation: the step's Speed {SPEED:g} m/min and Duration {SECONDS:g} s"
    return "now Build & play"


def tightest(scene) -> dict | None:
    from .. import lay_stations
    it = cable(scene)
    return None if it is None else lay_stations.along_info(it).get("tightest")


def _along(scene):
    """Along the cable: Go to frame (the tightest bend), then Min. bend = the data sheet's 1.8 m."""
    it = cable(scene)
    _active(scene, it)
    t = tightest(scene)
    if t is not None and t.get("frame") is not None:
        bpy.ops.fresing.cable_tightest_frame()
    cable(scene).mbr = OWN_MBR
    bpy.context.view_layer.update()


def _along_done(scene) -> bool:
    it = cable(scene)
    return it is not None and _near(it.mbr, OWN_MBR, 0.005) and _built(scene)


def _along_why(scene) -> str:
    it = cable(scene)
    if it is None or not _built(scene):
        return ""
    return f"type the cable's own Min. bend from its data sheet: {OWN_MBR:g} m"


def tightest_words(scene) -> str:
    t = tightest(scene)
    if not t:
        return ""
    return f"Tightest bend: R {float(t['r']):.2f} m at {t['label']}, frame {t.get('frame')}"


INTO_SEA = lesson(Lesson(
    "into_sea", "Cable into the sea",
    "A cable over a stern horn into the sea: the layback typed, its kind and its smallest bend in offshore units, the "
    "North Sea's current, the touch-down seen through the cut-away, the lay built, the bend and pull along the cable",
    [
        Step("import.step", "A stern with a horn",
             "A ship's stern deck is in: three rollers and the horn – a short curved chute – at the stern, and a "
             "cable lying over them whose end hangs down out of the deck.",
             more="The deck's top is the waterline 2 m over the keel: that is the water level you set later. Draft "
                  "quality is enough to learn on.",
             do=import_model("into_sea"), done=lambda sc: sc.fresing.model_count > 0),
        Step("offshore.cables", "Read the cable",
             "Select the cable lying over the rollers and the horn, then Add cable (4 Motion > Cables and paths): the "
             "app reads it as a cable over its three rollers and the horn (it calls the horn a chute) – Ø 120 mm, "
             "14 m.",
             more="The rollers get joints so they turn with the cable. The horn is the last thing it touches: the cable "
                  "will hang from it.",
             parts=(PART,), select=(PART,), do=_read, done=lambda sc: cable(sc) is not None, why=_read_why,
             point={"panel": "FRESING_PT_cables", "button": "fresing.cable_add"}),
        Step("offshore.sea_current", "The North Sea, with its current",
             "5 Scene & Render > Background & surroundings: Open sea, then under Sea: Ocean type North Sea – its "
             "waves, 35 m of water and a current of 0.6 m/s (under the Sea's fold More). The current will push on the cable once it hangs.",
             more="Each ocean type is a whole sea: waves, swell, water depth, current, foam. Calm and Rough have no "
                  "current; North Sea storm has 0.8 m/s, Severe North Sea storm 1.0.",
             do=_ocean, done=_ocean_done, why=_ocean_why,
             point={"panel": "FRESING_PT_scene", "prop": "background"}),
        Step("offshore.sea_cable", "Into the sea: the layback",
             f"5 Scene & Render > Background & surroundings: Water level {DRAFT:g} m, Water depth {DEPTH:g} m "
             f"(typed over the North Sea's 35). Then the cable's fold Into the sea: Into the sea, and type Layback {LAYBACK:g} m.",
             more="The cable now hangs in a curve from the horn to the seabed and lies on it behind the ship. The "
                  "layback is how far behind the horn it first touches the seabed, measured flat; the box under it "
                  "gives the angle it leaves the horn at and the top and bottom tension – and a line on the current: "
                  "across the lay the span leans sideways, along it the touch-down moves.",
             do=_sea, done=_sea_done, why=_sea_why, told=current_words,
             point={"panel": "FRESING_PT_scene", "prop": "water_level"}),
        Step("offshore.sea_bends", "Its kind and its smallest bend",
             "In the cable's box: Kind Offshore power cable, Size 120 mm. The bend box says the MBR is 20 × Ø = "
             "2.4 m, and the horn bends it tighter: its line turns red and the cable warns.",
             more="Offshore cables are given in metres: the bend round the horn and at the touch-down, the smallest "
                  "bend (MBR) the cable may take. Without a data sheet the app takes the standard's 20 × Ø. A bigger "
                  "horn or the cable's own MBR clears the warning – you type that later.",
             do=_kind, done=_kind_done, why=_kind_why, told=bend_words,
             point={"panel": "FRESING_PT_cables", "prop": "cable_kind"}),
        Step("surroundings.cut_camera", "See the touch-down",
             "5 Scene & Render: tick Cut-away behind the stern – Keep the touch-down in view is on. Turn the view "
             "until the cable meets the seabed in the middle, Add camera > Where I look now, then Fit to the camera: "
             "the box grows until the camera sees the whole hanging cable.",
             more="A camera above the water sees under it only through the cut-away. Build fits the box again for the "
                  "animation's camera over all its frames.",
             do=_camera, done=sees_touchdown, why=_camera_why,
             point={"panel": "FRESING_PT_scene", "prop": "sea_cutaway"}),
        Step("animation.motor", "The lay: built and played",
             "4 Motion > Cables and paths: Add a Run motor step – it comes with the cable's joint picked; in 6 "
             f"Animation {SPEED:g} m/min for {SECONDS:g} s, then Build & play: the cable runs over the rollers and the horn and down the curve, the seabed moving aft "
             "under the ship, the touch-down staying the layback behind the horn.",
             do=_motor, done=_built, why=_motor_why, play=True,
             point={"panel": "FRESING_PT_cables", "button": "fresing.cable_motor_step"}),
        Step("paths.along", "Bend and pull along the cable",
             "Open Along the cable in the cable's box: a row for every place from the first roller to the touch-down, "
             "with its bend and its pull. The first row names the tightest bend – Go to frame. Then type the "
             f"cable's own Min. bend from its data sheet, {OWN_MBR:g} m: nothing is red.",
             more="The pull is largest at the top of the horn – the hanging cable's weight. The eye beside the "
                  "tightest bend draws a ring round it in the view.",
             do=_along, done=_along_done, why=_along_why, told=tightest_words,
             point={"panel": "FRESING_PT_cables", "prop": "mbr"}),
    ]))
