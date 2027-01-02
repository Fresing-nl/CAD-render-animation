"""The Basics chapter (task 0304; owner's list 23 Nov: "how the app works, how to move the view, moving and placing an
object, how to place camera views and animate them"): seven short lessons on the test crane, each Show me / Build it
yourself, first in the Learn window.

Each lesson starts from the plain import of the crane (``set=BASICS_SET``: the learning set "Basics" of the test tour,
whose build runs every lesson's recipe – View opens that project). Steps that are done by looking (a panel to read)
are read steps ("Got it", ``lesson.read_step``); a view move is checked by the view's own change since the step was
pointed at (``lesson.view_moved``), never by a key press – Show me moves the view itself.
"""

from __future__ import annotations

import os

import bpy

from .. import lesson as L
from ..lesson import BASICS, Lesson, Step, import_model, lesson, read_step, seen, view_moved, view_ref

BASICS_SET = "basics"                 # tour.SETS: the crane, every Basics lesson's recipe in one project
ROOT = "TEST.CRANE"
SAVED = "How the app works"           # the file the first lesson saves (in Documents\Fresing Render\Lessons)
MY_VIEW = "My view"                   # the saved scene of the camera lesson
ANIM = "Camera flight"                # the animation of the camera lesson
MOVE_MM = 1000.0                      # Place: 1 m along X ...
TURN_DEG = 90.0                       # ... and a quarter turn


def _tour():
    from .. import tour
    return tour


def _ok(res, what: str) -> None:
    if res != {"FINISHED"}:
        raise RuntimeError(f"{what} returned {res}")


def _ws(scene) -> str:
    from .. import workspaces
    return workspaces.name_of(scene)


def _cameras(scene) -> int:
    return sum(1 for o in scene.objects if o.get("fr_camera"))


IMPORT_MORE = ("In an empty project you can already set the light and camera in 5 Scene & Render. "
               "Try a box in 1 Import > Put in something to test with. For your own model, choose "
               "1 Import > Import STEP… or drop the file on the window.")


def _has_model(scene) -> bool:
    return scene.fresing.model_count > 0


# ---------------------------------------------------------------------------
# 1 How the app works
# ---------------------------------------------------------------------------

def _essentials(scene):
    _ok(bpy.ops.fresing.workspace_pick(name="Essentials"), "Workspace")


def _save(scene):
    folder = L.lessons_folder()
    os.makedirs(folder, exist_ok=True)
    n = 1
    while True:
        name = SAVED if n == 1 else f"{SAVED} ({n})"
        path = os.path.join(folder, name + ".blend")
        if not any(os.path.lexists(path + suffix) for suffix in ("", "1", "@")):
            break
        n += 1
    _ok(bpy.ops.wm.save_as_mainfile(filepath=path), "Save")


lesson(Lesson(
    "basics_app", "How the app works",
    "The left panel, the side panel's sections 1 to 8, workspaces, Make, saving and the backups",
    [
        Step("import.step", "The model is in",
             "The test crane is imported: every part in its CAD place, sorted into groups with a look each.",
             more=IMPORT_MORE, do=import_model(BASICS_SET), done=_has_model),
        Step("panel.left", "The left panel",
             "Look left: Live preview, Build & play, your Workspace, the Learning hub and What's next. They stay "
             "there whatever you do.",
             more="Live preview shows the render's light and materials in the view while you work. What's next says "
                  "the next useful step for this project. The arrow at the top folds the panel to a thin strip.",
             **read_step("basics_app.left")),
        Step("panel.sections", "The side panel: steps 1 to 8",
             "Look right: the work goes from top to bottom – 1 Import, 2 Structure, 3 Looks … 7 Render queue, 8 Lifting "
             "plan. Click a title to open it; the tabs All · 1 … 8 show one section.",
             more="Sections start folded, so the panel stays short. Ctrl+click a title keeps only that one open. Each "
                  "title says how far that step is (\"12 parts\", \"2 joints\").",
             **read_step("basics_app.sections")),
        Step("panel.workspace", "A workspace: only what your work needs",
             "Click Workspace (left panel) and pick Essentials: the side panel now shows what a first picture and a "
             "simple motion need.",
             more="Nothing is deleted: hidden functions keep their settings and keep working in renders. Pick All "
                  "functions to see everything again. The Workspaces chapter of the Learn window has a lesson for "
                  "each one.",
             do=_essentials, done=seen("basics_app.essentials", lambda sc: _ws(sc) == "Essentials")),
        Step("panel.make", "Make: pictures, videos, 3D pages",
             "Look at Make at the top of the side panel: every output – a picture, a turntable, a video, a 3D page – "
             "opens in a window of its own with its settings.",
             more="Render this view (under Make) renders exactly what the 3D view shows, without a camera: the "
                  "Basics lesson \"Render a picture\" shows it.",
             **read_step("basics_app.make")),
        Step("help.backups", "Save, and the backups",
             "Save the project: Ctrl+S (or File > Save). Every 5 minutes a backup is kept next to the project.",
             more="Fresing > Restore a backup… puts an earlier one back. Show me saves this lesson's project as "
                  f"\"{SAVED}\" in Documents\\Fresing Render\\Lessons.",
             do=_save, done=lambda sc: bool(bpy.data.filepath), view=False),
    ], set=BASICS_SET, chapter=BASICS))


# ---------------------------------------------------------------------------
# 2 Move the view
# ---------------------------------------------------------------------------

def _turn():
    bpy.ops.view3d.view_orbit(angle=0.7, type="ORBITRIGHT")


def _pan():
    rv3d = bpy.context.region_data
    from mathutils import Vector
    right = rv3d.view_rotation @ Vector((1.0, 0.0, 0.0))
    rv3d.view_location = rv3d.view_location + right * (0.25 * rv3d.view_distance)


def _zoom():
    rv3d = bpy.context.region_data
    rv3d.view_distance = rv3d.view_distance * 0.6


def _front():
    bpy.ops.view3d.view_axis(type="FRONT")


def _frame():
    bpy.ops.view3d.view_selected()


lesson(Lesson(
    "basics_view", "Move the view",
    "Turn, slide and zoom the view with the mouse or a touchpad, look from the front, frame what is selected",
    [
        Step("import.step", "The model is in",
             "The test crane is imported: every part in its CAD place, sorted into groups with a look each.",
             more=IMPORT_MORE, do=import_model(BASICS_SET), done=_has_model),
        Step("settings.keys", "Turn the view",
             "Hold the middle mouse button (the wheel) and drag in the 3D view. On a touchpad: drag with two fingers. "
             "Only your view turns – the model does not move.",
             more="Every key of the app is listed in Fresing > Keys…. Alt+left mouse turns the view too (Settings > "
                  "Keys: \"Emulate 3 button mouse\" for a mouse without a wheel).",
             ready=view_ref("basics_view.turn"), done=view_moved("basics_view.turn", "turn"),
             do=L.move_view("basics_view.turn", _turn)),
        Step("settings.keys", "Slide the view",
             "Hold Shift and the middle mouse button, then drag: the view slides sideways. Touchpad: Shift + two "
             "fingers.",
             more="Sliding (panning) moves the point the view turns about: slide the part you want to look at into "
                  "the middle first.",
             ready=view_ref("basics_view.pan"), done=view_moved("basics_view.pan", "pan"),
             do=L.move_view("basics_view.pan", _pan)),
        Step("settings.keys", "Zoom",
             "Roll the mouse wheel to come nearer or go farther. Touchpad: pinch with two fingers, or Ctrl + two "
             "fingers.",
             more="Zoom goes towards the middle of the view. Ctrl + middle mouse button, dragged up and down, zooms "
                  "smoothly.",
             ready=view_ref("basics_view.zoom"), done=view_moved("basics_view.zoom", "zoom"),
             do=L.move_view("basics_view.zoom", _zoom)),
        Step("settings.keys", "Look from the front",
             "In the 3D view's header open View > Viewpoint > Front (or click an axis on the small ball at "
             "the top right of the view): you look straight at the front.",
             more="With a number pad: 1 is the front, 3 the right side, 7 the top; Ctrl+1, Ctrl+3, Ctrl+7 the other "
                  "sides. 5 (or View > Perspective / Orthographic) switches between perspective and flat.",
             ready=view_ref("basics_view.axis"), done=view_moved("basics_view.axis", "axis"),
             do=L.move_view("basics_view.axis", _front)),
        Step("settings.keys", "Frame what is selected",
             "The boom is selected. In the 3D view's header open View > Frame Selected: the view comes round it.",
             more="With a number pad, . does the same. Home (or View > Frame All) shows the whole model again. Select a part first by clicking it – the "
                  "Basics lesson \"Select parts\" shows how.",
             select=("BOOM",), ready=view_ref("basics_view.frame"), done=view_moved("basics_view.frame", "frame"),
             do=L.move_view("basics_view.frame", _frame)),
    ], set=BASICS_SET, chapter=BASICS))


# ---------------------------------------------------------------------------
# 3 Select parts and subassemblies
# ---------------------------------------------------------------------------

def _in(ob, assembly: str) -> bool:
    from .. import build
    while ob is not None:
        if ob.get(build.PROP_NAME) == assembly:
            return True
        ob = ob.parent
    return False


def _active(scene):
    vl = bpy.context.view_layer
    ob = vl.objects.active
    return ob if ob is not None and ob.select_get() else None


def _click_trolley(scene):
    """What a click on the trolley ends in: that part selected and active (everything else not)."""
    t = _tour()._ob(scene, "TROLLEY")
    vl = bpy.context.view_layer
    for o in list(vl.objects.selected):
        o.select_set(False)
    t.select_set(True)
    vl.objects.active = t


def _row_boom(scene):
    _ok(bpy.ops.fresing.select_subassembly(name=_tour()._ob(scene, "BOOM.ASM").name), "Select subassembly")


def _hide(scene):
    _ok(bpy.ops.fresing.hide_selected(), "Hide")


def _trolley_hidden(scene) -> bool:
    t = _tour()._ob(scene, "TROLLEY")
    return t is not None and (bool(t.get("fr_hidden")) or not t.visible_get())


lesson(Lesson(
    "basics_select", "Select parts",
    "Click a part in the view, pick a subassembly in 2 Structure, hide what is in the way",
    [
        Step("import.step", "The model is in",
             "The test crane is imported: every part in its CAD place, sorted into groups with a look each.",
             more=IMPORT_MORE, do=import_model(BASICS_SET), done=_has_model),
        Step("structure.tree", "Click a part",
             "Click the trolley in the 3D view: it gets an orange outline – it is selected. Click empty space to "
             "select nothing.",
             more="Shift+click adds a part to what is selected (or takes it off again). Selected parts are what Place, "
                  "Hide and many buttons act on.",
             parts=("TROLLEY.ASM",), do=_click_trolley,
             done=seen("basics_select.click", lambda sc: _active(sc) is not None and _in(_active(sc), "TROLLEY.ASM"))),
        Step("structure.tree", "Pick a subassembly",
             "Open 2 Structure and click the row BOOM.ASM: the whole boom is selected – the boom and everything on it.",
             more="The list shows the model's tree as the CAD file has it. The search field above it finds parts by "
                  "name; the arrow opens a subassembly.",
             parts=("BOOM.ASM",), do=_row_boom,
             done=seen("basics_select.row", lambda sc: _active(sc) is not None
                       and _active(sc).get("fr_name") == "BOOM.ASM"),
             point={"panel": "FRESING_PT_structure"}),
        Step("structure.tree", "Hide what is in the way",
             "The trolley is selected: click Hide in 2 Structure (or press H): it is gone from the view and the pictures.",
             more="Show all (Alt+H) brings everything back. Visibility sets (2 Structure) remember which parts show.",
             parts=("TROLLEY.ASM",), select=("TROLLEY",), do=_hide, done=_trolley_hidden),
    ], set=BASICS_SET, chapter=BASICS))


# ---------------------------------------------------------------------------
# 4 Move and turn a model
# ---------------------------------------------------------------------------

def _root(scene):
    return _tour()._ob(scene, ROOT)


def _unlock(scene):
    _ok(bpy.ops.fresing.place_lock(name=_root(scene).name), "Locked in place")


def _numbers(scene):
    from .. import place
    return place.numbers(scene, _root(scene), "MODEL")


def _move(scene):
    from .. import place
    place.field_set(0, MOVE_MM)                   # (what typing 1000 in Place's X does)


def _turn_it(scene):
    from .. import place
    place.field_set(5, TURN_DEG)


def _relock(scene):
    _ok(bpy.ops.fresing.place_lock(name=_root(scene).name), "Locked in place")


def _locked(scene) -> bool:
    from .. import place
    return place.locked(_root(scene))


lesson(Lesson(
    "basics_place", "Move and turn a model",
    "Unlock the crane, move it 1 m and turn it a quarter turn with 2 Structure > Place, lock it again",
    [
        Step("import.step", "The model is in",
             "The test crane is imported: every part in its CAD place, sorted into groups with a look each.",
             more=IMPORT_MORE, do=import_model(BASICS_SET), done=_has_model),
        Step("structure.move", "Unlock it",
             "The crane is selected. A model is locked in place after the import: click the lock beside its name in "
             "2 Structure > Place, so it can move.",
             more="Locked parts still move with their joints and with the subassembly they are in – the lock only "
                  "stops moving them by hand by mistake.",
             select=(ROOT,), do=_unlock, done=seen("basics_place.unlocked", lambda sc: not _locked(sc)),
             point={"panel": "FRESING_PT_place", "button": "fresing.place_lock"}),
        Step("structure.place", "Move it 1 m",
             "Type 1000 in X (mm) under Place: the crane stands 1 m to the side. Its joints go with it.",
             more="The arrows beside the fields move it one step; G moves it with the mouse (X, Y or Z keeps it on "
                  "one axis, type a number, click to place). Back to the CAD place puts it where the file has it. "
                  + L.METRIC_NOTE,
             select=(ROOT,), do=_move,
             # Turning about the box centre changes the X of the model origin.
             done=seen("basics_place.moved", lambda sc: abs(_numbers(sc)[0] - MOVE_MM) < 0.1),
             point={"panel": "FRESING_PT_place", "prop": "x"}),
        Step("structure.place", "Turn it a quarter turn",
             "Type 90 in Turn Z: the crane turns about the middle of its box.",
             more="R turns it with the mouse. Put on the floor sets its lowest point on the floor.",
             select=(ROOT,), do=_turn_it, done=lambda sc: abs(_numbers(sc)[5] - TURN_DEG) < 0.1,
             point={"panel": "FRESING_PT_place", "prop": "rz"}),
        Step("structure.move", "Lock it again",
             "Click the lock again: the crane stays where you put it.",
             more="Build, poses, saved scenes and a model update keep the place.",
             select=(ROOT,), do=_relock,
             done=lambda sc: L.marked(sc, "basics_place.unlocked") and _locked(sc),
             point={"panel": "FRESING_PT_place", "button": "fresing.place_lock"}),
    ], set=BASICS_SET, chapter=BASICS))


# ---------------------------------------------------------------------------
# 5 Place a camera and save a view
# ---------------------------------------------------------------------------

def _camera(scene):
    _ok(bpy.ops.fresing.camera_add(view="HIGH"), "Add camera")


def _save_view(scene):
    _ok(bpy.ops.fresing.shot_save(name=MY_VIEW), "Save scene")


lesson(Lesson(
    "basics_camera", "Place a camera and save a view",
    "A camera from a ready-made side or from where you look, then a saved scene to come back to",
    [
        Step("import.step", "The model is in",
             "The test crane is imported: every part in its CAD place, sorted into groups with a look each.",
             more=IMPORT_MORE, do=import_model(BASICS_SET), done=_has_model),
        Step("scene.camera", "A camera",
             "5 Scene & Render > Camera (scroll down to it): click 3/4 hero, high. The camera frames the whole crane "
             "and the view looks through it.",
             more="Where I look now puts a camera exactly where your view is: turn and zoom until it looks right, "
                  "then click it. Numpad 0 looks through the active camera; turn the view to leave it.",
             do=_camera, done=lambda sc: _cameras(sc) >= 2),
        Step("scene.save", "Save the view as a scene",
             f"Click the + beside the list in 5 Scene & Render > Saved scenes, type the name \"{MY_VIEW}\" over the "
             "one it suggests and click OK: the camera, the pose and the look are kept together.",
             more="Click a saved scene in the list to go back to it. Render image and the animations can start from "
                  "a saved scene.",
             do=_save_view, done=lambda sc: len(sc.fresing.shots) > 0),
        Step("scene.save", "Back to it later",
             f"Change something – hide a part or pick another camera – then click Use on \"{MY_VIEW}\" in Saved "
             "scenes: its camera, pose and look come back. View > Cameras > Active Camera looks through it.",
             more="Several saved scenes make a set of views for a customer – the Sales workspace shows them first.",
             **read_step("basics_camera.back")),
    ], set=BASICS_SET, chapter=BASICS))


# ---------------------------------------------------------------------------
# 6 Animate a camera
# ---------------------------------------------------------------------------

def _two_cameras(scene):
    for view in ("FRONT", "SIDE"):
        if _cameras(scene) < 3:
            _ok(bpy.ops.fresing.camera_add(view=view), "Add camera")


def _side_why(scene) -> str:
    """After Front the glow moves to Side (task 0766, helper A: it stayed on 3/4 hero, high)."""
    return "Now click Side as well" if _cameras(scene) == 2 else ""


def _anim(scene):
    s = scene.fresing
    return s.animations.get(ANIM) or (s.animations[0] if len(s.animations) else None)


def _new_anim(scene):
    s = scene.fresing
    _ok(bpy.ops.fresing.anim_add(), "New animation")
    a = s.animations[s.animations_index]
    a.name = ANIM
    a.tail, a.fps = 0.0, "25"
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"


def _fly(scene):
    s = scene.fresing
    a = _anim(scene)
    s.animations_index = list(s.animations).index(a)
    _ok(bpy.ops.fresing.block_add(kind="CAMERA"), "Add step")
    b = a.blocks[len(a.blocks) - 1]
    a.blocks_index = len(a.blocks) - 1
    b.camera_mode, b.start, b.duration, b.easing = "PATH", 0.0, 4.0, "SMOOTH"
    b.path_look = "MODEL"                         # (Ahead looks along the path: between cameras, past the crane)
    b.name = "The camera flies past the crane"


def _fly_why(scene) -> str:
    """Task 0766 (helper A): Look stayed at Ahead and the flight left the crane out of the picture."""
    b = _path_step(scene)[1]
    if b is not None and b.path_look != "MODEL":
        return "Not yet: set Look to At the model in the camera step, or the crane leaves the picture"
    return ""


def _path_step(scene):
    for a in scene.fresing.animations:
        for b in a.blocks:
            if b.kind == "CAMERA" and b.camera_mode == "PATH":
                return a, b
    return None, None


def _through_cameras(scene):
    s = scene.fresing
    a, b = _path_step(scene)
    s.animations_index = list(s.animations).index(a)
    a.blocks_index = list(a.blocks).index(b)
    _ok(bpy.ops.fresing.path_from_cameras(), "Make path from saved cameras")


def _build(scene):
    s = scene.fresing
    s.animations_index = list(s.animations).index(_anim(scene))
    _ok(bpy.ops.fresing.anim_build(), "Build & play")


lesson(Lesson(
    "basics_animate", "Animate a camera",
    "Two more cameras, an animation whose camera flies a path through them, Build & play; the turntable",
    [
        Step("import.step", "The model is in",
             "The test crane is imported: every part in its CAD place, sorted into groups with a look each.",
             more=IMPORT_MORE, do=import_model(BASICS_SET), done=_has_model),
        Step("scene.camera", "Two more cameras",
             "5 Scene & Render > Camera (scroll down to it): click Front, then Side. Each is a place the camera "
             "will fly through.",
             more="The path goes through the cameras in the order of the list. Any camera works, also one made with "
                  "Where I look now.",
             do=_two_cameras, done=lambda sc: _cameras(sc) >= 3, why=_side_why,
             point={"panel": "FRESING_PT_camera", "button": "fresing.camera_add", "text": "Front"}),
        Step("animation.add", "An animation",
             "6 Animation: click + beside the animations. A new animation is the list of steps a video plays.",
             more="An animation can hold joint motion, camera moves, labels and more – each a step on its own row.",
             do=_new_anim, done=lambda sc: len(sc.fresing.animations) > 0),
        Step("animation.camera_path", "A camera step: fly a path",
             "Add step > Camera, set it to Fly a path, then set Look to At the model (it starts at Ahead): the camera "
             "will travel along points you give it and keep the crane in the picture.",
             more="Ride along puts the camera on a moving part; Watch a part keeps a part in the middle while the "
                  "camera stands still.",
             do=_fly, done=lambda sc: _path_step(sc)[1] is not None and _path_step(sc)[1].path_look == "MODEL",
             why=_fly_why),
        Step("animation.camera_path", "Through your cameras",
             "Click Make path from saved cameras: the path goes through the cameras you made.",
             more="Add this view adds where you look now as the next point; Remove last point and Clear path start "
                  "over.",
             do=_through_cameras, done=lambda sc: _path_step(sc)[1] is not None and len(_path_step(sc)[1].path_points) >= 2,
             point={"panel": "FRESING_PT_animation", "button": "fresing.path_from_cameras"}),
        Step("animation.build", "Build & play",
             "Click Build & play (left panel): the camera flies past the crane.",
             more="Change a step and Build again. Make > Video renders it as a film.",
             # task 0766 (helper A): the turntable after it builds its own animation – once built counts
             do=_build, done=seen("basics_animate.built", lambda sc: bool(sc.fresing.anim_baked)), play=True),
        Step("scene.turntable", "A turntable in one click",
             "For a camera that goes once round the model: Make > Turntable – one click makes the animation and "
             "renders it in the background.",
             more="The turntable has its own animation \"Turntable\": change its length, size and shape there.",
             **read_step("basics_animate.turntable")),
    ], set=BASICS_SET, chapter=BASICS))


# ---------------------------------------------------------------------------
# 7 Render a picture
# ---------------------------------------------------------------------------

def _render_view(scene):
    """Render this view at Draft, small (the window's Render with its quickest choice). Without a 3D view (background)
    the active camera stands in for the view, as in the PC check."""
    from .. import ops_render_view
    why = ops_render_view.busy_line(scene)
    if why:                                           # task 0766 (helper A): the card said "{'CANCELLED'}"
        raise L.Refused(why)
    real = ops_render_view.the_view
    if L.main_view() is None and scene.camera is not None:
        stand = ops_render_view.stand_in(scene.camera, 16 / 9)
        ops_render_view.the_view = lambda context: (stand[0], None, stand[1])
    try:
        _ok(bpy.ops.fresing.render_view(quality="draft", size=_smallest_size(), shape="VIEW", light="SCENE",
                                        denoise=False, file_type="JPEG"), "Render this view")
    finally:
        ops_render_view.the_view = real


def _smallest_size() -> str:
    from ...core import view_render as vr
    sizes = [k for k, *_r in vr.SIZE_ITEMS if k != vr.PICTURE]
    return sizes[0] if sizes else vr.PICTURE


def _rendered(scene) -> bool:
    path = scene.fresing.last_render
    return bool(path) and os.path.isfile(bpy.path.abspath(path))


lesson(Lesson(
    "basics_render", "Render a picture",
    "Render this view: the picture of what the 3D view shows, with its own small settings window",
    [
        Step("import.step", "The model is in",
             "The test crane is imported: every part in its CAD place, sorted into groups with a look each.",
             more=IMPORT_MORE, do=import_model(BASICS_SET), done=_has_model),
        Step("scene.render_view", "Render this view",
             "Turn the view until the crane looks right, then Make > Render this view. In its window pick Draft (quick) "
             "and click Render: the picture is saved.",
             more="No camera is needed: it renders exactly what the view shows. Final and Best are cleaner but take "
                  "longer; the window keeps your choice for the next time. Esc stops a render.",
             do=_render_view, done=_rendered, view=False),
        Step("scene.still", "Where the picture is",
             "The picture is in the folder Renders next to the project. Make > Picture sets the size, the shape and "
             "the quality of Render image, which renders the active camera.",
             more="F12 renders the active camera too. 7 Render queue renders many pictures and videos one after the "
                  "other, also later or overnight.",
             **read_step("basics_render.where")),
    ], set=BASICS_SET, chapter=BASICS))
