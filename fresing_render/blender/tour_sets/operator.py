"""Test tour set "operator": A person changes the tool – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

from ..tour import Build, MACH, _look, _mill_with_cnc, _shot, stop, tour_set

OPERATOR_ANIM = "A person changes the tool"


@tour_set("operator", "A person changes the tool", "test_mill_cabinet.step", added="0.2.132", changed="0.2.553",
          order=500)
def build_operator(b: Build):
    """The test mill in its enclosure (tools/make_test_mill_cabinet.py; task 0249: the larger VMC): one manual change
    from T1 to T2 done by the operator, who walks up, opens the sliding doors, swaps the tools over the trolley, closes the door and walks
    away (task 0156; the set-up is shared with the PC check: ``tc_person.set_up_test_model``)."""
    from .. import cameras, tc_person
    sc = b.scene
    _look("PRODUCT")
    a = tc_person.set_up_test_model(sc, b.file("Tour operator.ngc"))
    _mill_with_cnc(sc)                             # task 0223: the program's two cuts take the block away
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"
    cam = cameras.add_camera(sc, "ISO", 40.0, "Tour operator", points=tc_person.test_camera_points())
    sc.camera = cam
    a.start_shot = _shot(b, "@operator").name
    _build_screen(b)


def _build_screen(b: Build):
    """Task 0579b4: a screen on the control panel's recessed face, playing the test video; its own camera + saved scene
    (the operator's camera and start scene were saved before, so that stop shows the same as ever)."""
    import numpy as np
    from .. import cameras, screens
    sc = b.scene
    before = sc.camera
    screens.set_up_test_model(sc)
    sc.frame_set(sc.frame_start)
    mid = np.array((1.52, -0.598, 1.565))
    pts = np.array([mid + (dx, dy, dz) for dx in (-0.2, 0.2) for dy in (-0.05, 0.4) for dz in (-0.17, 0.17)])
    cam = cameras.add_camera(sc, "FRONT", 50.0, "Tour screen", points=pts)
    sc.camera = cam
    _shot(b, "@screen")
    _add_screen_steps(sc)
    _build_ready_made(b)
    sc.camera = before


SCREEN_ANIM = "Screen steps"


def _add_screen_steps(sc):
    """Task 0579d: an animation of two Screen steps on the panel's screen (not built here – the stop's Go builds it):
    at 1 s it plays from 0:03, at 2 s it pauses. 25 fps, so 1 s is frame 26 and 2 s is frame 51."""
    from .. import screens
    _p, it = [h for h in screens.all_screens(sc) if not screens._ready_made(h[1])][0]
    keep = sc.fresing.animations_index
    a = sc.fresing.animations.add()
    a.name, a.fps, a.tail = SCREEN_ANIM, "25", 1.0
    for start, do, at in ((1.0, "PLAY", 3.0), (2.0, "PAUSE", 0.0)):
        blk = a.blocks.add()
        blk.kind, blk.start_rule, blk.start, blk.duration = "SCREEN", "AT", start, 0.0
        blk.scr_key, blk.scr_do, blk.scr_at, blk.scr_speed = it.key, do, at, 1.0
    sc.fresing.animations_index = keep


def _build_ready_made(b: Build):
    """Task 0579e: a ready-made 15.6″ HMI and a 2 × 2 video wall behind the machine, playing the test video; their own
    camera + saved scene."""
    from .. import cameras, screen_models
    sc = b.scene
    screen_models.set_up_test(sc)
    sc.frame_set(sc.frame_start)
    cam = cameras.add_camera(sc, "BACK", 50.0, "Tour ready-made screens", points=screen_models.test_camera_points(sc),
                             margin=1.25)
    sc.camera = cam
    _shot(b, "@screen_ready")


def _check_operator(scene):
    from .. import tc_person
    return tc_person.check_test_model(scene)


stop("operator", MACH, "operator", "A person changes the tool",
     "The test mill stands in its own enclosure. Before the tool change the operator walks up, opens the two sliding "
     "doors by the left door's handle (the right door slides the other way), leans in, presses the release button "
     "with the left hand and takes the end mill out by its BT40 holder, lays it on the tool trolley, takes the ball "
     "mill, puts it in, closes the doors and walks away after the program. "
     "The hands stay on the holder and the handle; the feet do not slide; nobody walks through the machine. Each "
     "tool cuts a shallow strip into the block.",
     where="6 Animation > Run G-code program > Lines, tool changes … (Changed by: Person); 4 Motion > CNC machine > "
           "Tool changes > Person at the machine", since="0.2.132", changed="0.2.205", animation=OPERATOR_ANIM,
     at=0.45, play=True,
     check=_check_operator, auto="clip", order=1050)


def _check_screen(scene):
    from .. import screens
    return screens.check_test_model(scene)


stop("screen", MACH, "operator", "A screen plays a video",
     "The operator's control panel carries a screen in its recess, playing a made-up machine display (two round "
     "gauges, a trend line, four buttons) from the animation's start. The 12 small black and white blocks along "
     "its bottom edge are the frame number: one second into the animation (frame 26) they read 25 or 26.",
     where="5 Scene & Render > Screens (Add screen…); Fresing > Screens…", since="0.2.515", shot="Tour screen",
     check=_check_screen, order=1051)


def _pause_screens(scene):
    """Task 0579f: at frame 30 every screen is paused (the Lead motions drop-down's "Pause the screens"), then the
    time line goes back to its first frame – the picture of frame 30 stays."""
    import bpy
    from .. import screens
    screens.go_on_all()
    scene.frame_set(30)
    bpy.ops.fresing.screen_pause_all()
    scene.frame_set(scene.frame_start)


def _check_screen_pause(scene):
    from .. import screens
    _p, it = [h for h in screens.all_screens(scene) if not screens._ready_made(h[1])][0]
    if not screens.paused():
        raise RuntimeError("the screens are not paused")
    held, want = screens.held_frame(it), screens.shows(scene, it, 30).video_frame
    if held != want:
        raise RuntimeError(f"the paused screen holds video frame {held}, frame 30 showed {want}")
    return f"every screen paused; at the first frame the panel's screen still shows video frame {held} (frame 30's)"


stop("screen_pause", MACH, "operator", "Pause all screens (Client view)",
     "The panel's screen paused at frame 30, then the time line put back to its first frame: the frame-number "
     "blocks along its bottom edge still read about 30, as they did at frame 30 (playing, they would read about 0). Step "
     "through the time line: the picture stays. Open Lead motions on the top bar: 'Play the screens' (▶) "
     "lets them play on with the animation, 'Pause the screens' (⏸) holds them again. It works in the Client view "
     "too, and a project saved while paused opens playing.",
     where="Lead motions (top bar) > Pause the screens", since="0.2.553", shot="Tour screen",
     setup=_pause_screens, check=_check_screen_pause, order=1051.2)


def _shape_screen(scene):
    """Task 0579c: the panel's screen fitted again, then its top-right corner pulled in with a free shape (what a drag
    with Shift held does) – the same every Go."""
    from .. import screens
    _p, it = [h for h in screens.all_screens(scene) if not screens._ready_made(h[1])][0]
    screens.refit(it)
    x0, y0, x1, y1 = it.rect
    import bpy
    bpy.ops.fresing.screen_drag(key=it.key, handle=2, to=(x0 + (x1 - x0) * 0.7, y0 + (y1 - y0) * 0.95), free=True)


def _check_screen_shape(scene):
    from .. import ops_screen_shape as shape
    from .. import screens
    from ...core import screens as core
    _p, it = [h for h in screens.all_screens(scene) if not screens._ready_made(h[1])][0]
    r = core.Rect(*it.rect)
    outer, holes = shape.outline(it)
    fit = screens.fit_rect(it)
    if not core.rect_in(r, outer, holes):
        raise RuntimeError("the shaped screen is not on its face")
    if it.shape != "OWN" or fit is None or abs(r.w - fit.w) < 1e-4 or r.w > 0.25:
        raise RuntimeError(f"the screen was not shaped ({core.shape_text(r)}, shape {it.shape})")
    return f"the screen shaped to {core.shape_text(r)}, on its face"


stop("screen_shape", MACH, "operator", "Shape a screen: drag its corners",
     "The same screen, its top-right corner pulled in with a free shape: about 210 x 160 mm, still in the panel's "
     "recess. Press 'Shape in the view' under its settings: handles show on its corners, edges and middle. Drag a "
     "corner (the shape is kept; Shift: any shape), an edge or the middle; it snaps to the recess's edges and middle "
     "lines (Ctrl: no snap) and stops at the recess's border. Ctrl+Z takes one drag back; F fits it again; Enter: done.",
     where="5 Scene & Render > Screens > (the screen) > Shape in the view", since="0.2.521", shot="Tour screen",
     setup=_shape_screen, check=_check_screen_shape, order=1052)


def _video_frame_by_keys(scene, it, f):
    """(state, video frame) at film frame f, read from the curves Blender plays."""
    import numpy as np
    from .. import screens
    ob = screens.objects_of(it)[0]
    tree = it.material.node_tree

    def curve(block, path):
        return next(fc for fc in screens._fcurves(block) if fc.data_path == path)
    state = int(round(curve(ob, f'["{screens.STATE_PROP}"]').evaluate(f)))
    off = int(np.floor(curve(tree, screens.OFFSET_PATH).evaluate(f) + 0.5))
    v = f - tree.nodes["Video"].image_user.frame_start + off
    return state, v


def _check_screen_step(scene):
    from .. import screens
    from ...core import screens as core
    if scene.fresing.anim_baked != SCREEN_ANIM:
        raise RuntimeError(f"the animation '{SCREEN_ANIM}' is not built")
    _p, it = [h for h in screens.all_screens(scene) if not screens._ready_made(h[1])][0]
    path = screens.video_path(it)
    got = []
    for f, want in ((36, 75 + 10), (70, 75 + 25)):             # playing 10 frames after 1 s; paused since 2 s
        state, v = _video_frame_by_keys(scene, it, f)
        if state != core.VIDEO or abs(v - want) > 1:
            raise RuntimeError(f"frame {f} shows video frame {v} (state {state}), expected {want}")
        code = core.frame_code(screens.frame_pixels(path, max(0, v))[:, :, :3])
        if abs(code - v) > 0:
            raise RuntimeError(f"frame {f}: the video's own code reads {code}, the keys say {v}")
        got.append(f"frame {f} shows video frame {v}")
    return "; ".join(got)


stop("screen_step", MACH, "operator", "Screen steps: play and pause",
     "The panel's screen, run by two steps of the animation 'Screen steps': at 1 s it plays the made-up display from "
     "0:03, at 2 s it pauses. Frame 36 (10 frames after the play step) shows the frame-number blocks at 85; frame 70 "
     "shows 100, and it stays at 100 until the end. Before 1 s the screen shows its own start picture. Step through "
     "the time line, or press Build & play.",
     where="6 Animation > Add step > Screen; 5 Scene & Render > Screens > Screens window > When", since="0.2.526",
     shot="Tour screen", animation=SCREEN_ANIM, at=0.0, check=_check_screen_step, order=1051.5)


def _check_screen_ready(scene):
    from .. import screen_models
    return screen_models.check_test(scene)


stop("screen_ready", MACH, "operator", "Ready-made HMI and video wall",
     "Behind the machine: a 15.6 inch HMI touch panel (dark grey frame, its back on an imagined wall) and a video wall "
     "of 2 x 2 wall TVs with thin black seams, one picture over the whole wall. Both play the made-up machine display "
     "from the animation's start; one second in (frame 26) the frame-number blocks read 25 or 26. Click the HMI: "
     "5 Scene & Render > Screens shows it as \"HMI touch panel 15.6″ · 396 mm\" with its size, frame shape and Turn.",
     where="5 Scene & Render > Screens (Add ready-made screen ▸)", since="0.2.520", shot="Tour ready-made screens",
     check=_check_screen_ready, order=1053)
