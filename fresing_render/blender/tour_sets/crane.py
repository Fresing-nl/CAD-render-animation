"""Test tour set "crane": Crane – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

import json
import math
import os
import time

from ...core import places
from ..tour import (  # noqa: F401
    BASICS_LESSONS, Build, CRANE_PIVOT, HUB_SET, LOOK, LUFF_PIN_HALF, MOTION, OUT, _animation, _bake, _camera,
    _check, _check_add_own, _check_asset_picker, _joint_step, _look, _ob, _shot, _update, _xv_make, _xv_show,
    _xv_view, files_dir, find, shot_name, stop, tour_of_file, tour_set)

CRANE_BOOM = 7.5                       # the boom's length from the pin

TROLLEY_RUN = 1.75                     # the trolley's run out along the boom in the tour's animations

YELLOW = "Welded frames & structures #F9A800"       # the crane's yellow group: boom and pedestal (task 0122)

LUFF_ROD_EYE = (2.6, 1.5, 2.025)       # the rod eye's centre in the CAD pose, m (tools/make_test_crane.py luff_pins)


def _tip(scene):
    from mathutils import Vector
    return _ob(scene, "BOOM").matrix_world @ Vector((CRANE_BOOM, 0, 0))


def _logo(path: str) -> str:
    """A small generic two-colour logo picture (no brand: the tour's own)."""
    import numpy as np

    from ...pccheck import runner
    px = np.zeros((60, 160, 3), np.float32)
    px[...] = (0.05, 0.22, 0.55)
    px[12:48, 12:48] = (0.95, 0.55, 0.05)
    px[22:38, 60:150] = (0.95, 0.95, 0.95)
    runner.write_png(path, px)
    return path


def _music(path: str) -> str:
    """A few seconds of a soft made-up chord as a WAV file (no one's music: the tour's own)."""
    import wave

    import numpy as np
    rate = 22050
    t = np.arange(rate * 4) / rate
    tone = sum(np.sin(2 * np.pi * f * t) for f in (220.0, 277.2, 329.6)) / 3.0
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes((tone * 9000).astype("<i2").tobytes())
    return path


# task 0450: the crane is the project sales people copy for customers – plain camera names (the 3D page lists them)
CRANE_CAMERAS = {"view": "Three-quarter view", "explode": "Exploded", "blur": "Soft background", "upright": "Upright"}


@tour_set(HUB_SET, "Crane", "test_crane_a.step", added="0.2.47", changed="0.2.759", order=10)
def build_crane(b: Build):
    """The crane lesson's steps first (``lessons/crane.py``: View, Show me and Build it yourself make the same
    project, task 0230), then the tour's own extra shots."""
    import bpy

    from .. import animation, callouts, cameras, lesson, turntable
    sc, s = b.scene, b.s
    lesson.run(sc, HUB_SET)
    _bake(sc, s.animations["Boom up"])           # the lesson's animation builds without a warning
    animation.clear_keys(sc)                     # the tour's project opens unbuilt: Go builds what a stop shows
    view = _camera(b, "ISO", CRANE_CAMERAS["view"])
    _shot(b, "Tour view")
    s.animations["Boom up"].start_shot = "Tour view"
    s.env_detail = "SIMPLE"

    # Look: light looks
    s.background = "COLOR"
    _look("DARK")
    sc.camera = view
    _shot(b, "@looks")
    _look("PRODUCT")

    # Motion: joint, stack, exploded view
    a = _animation(b, "Boom and trolley", "Tour view")
    _joint_step(a, "Boom", 0.0, 3.0, math.radians(25))
    _joint_step(a, "Trolley", 0.0, 3.0, TROLLEY_RUN, slide=True)
    fade_and_trail(sc, _animation(b, FADE_ANIM, "Tour view"))
    camera_rides(sc, _animation(b, CAMERA_ANIM, "Tour view"))
    ride_whole(sc, _animation(b, RIDE_WHOLE_ANIM, "Tour view"))   # task 0480b
    step_bars(sc, _animation(b, BARS_ANIM, "Tour view"))         # task 0480d
    key_bars(sc, _animation(b, KEYS_ANIM, "Tour view"))          # task 0856c
    clicked(sc, _animation(b, CLICK_ANIM, "Tour view"))          # task 0856b
    real_speed_steps(sc, _animation(b, REAL_ANIM, "Tour view"))  # task 0856e
    from_scenes(b, _animation(b, SCENES_ANIM, "Tour view"))      # task 0856g
    hand_key(sc, _animation(b, HAND_ANIM, "Tour view"))          # task 0527
    camera_curve(sc, _animation(b, CURVE_ANIM, "Tour view"))    # task 0528: the path as a curve
    camera_moves_film(sc, _animation(b, MOVES_ANIM, "Tour view"))   # task 0854b: three ready-made moves in a row
    camera_more_moves_film(sc, _animation(b, MORE_MOVES_ANIM, "Tour view"))                    # task 0854e
    lead_set_up(sc, _animation(b, LEAD_ANIM, "Tour view"))    # task 0309: lead motions + every function
    lead_bars_set_up(sc)                                       # task 0572c: "Set up" = Boom up, then Trolley out
    _shot(b, "@lead_bars")
    from .. import build, states
    root = build.model_roots(sc)[0]
    states.explode(sc, root, 0.6)
    _update()
    _camera(b, "ISO", CRANE_CAMERAS["explode"], lens=40.0)
    _shot(b, "@explode")
    states.reset_pose(sc)
    from mathutils import Vector

    from .. import xviews                         # task 0480c: an exploded view, the trolley lifted by hand
    v = _xv_make(sc, XV_CRANE)
    tro = _ob(sc, "TROLLEY.ASM")
    xviews.forget()
    off = Vector(xviews.plan(sc, v)[tro["fr_uid"]][0]) + Vector((0.0, 0.0, XV_LIFT))
    r = v.parts.add()
    r.uid, r.offset = tro["fr_uid"], off
    xviews.forget()
    _shot(b, "@exploded_views")                  # the explode camera, CAD places: Go shows the view
    sc.camera = view

    # Output: still, blur, turntable, finished video, labels, queue, shapes
    _shot(b, "@still")
    cam = _camera(b, "ISO", CRANE_CAMERAS["blur"], lens=85.0)
    s.camera_blur = "LITTLE"
    t = _ob(sc, "TROLLEY")
    cameras.set_focus(cam, sc, t, t.matrix_world.translation.copy())
    _shot(b, "@blur")
    sc.camera = view

    s.turntable_seconds, s.turntable_quality = 4.0, "draft"
    tt = turntable.make(sc)["animation"]
    tt.out_resolution, tt.out_format = "preview", "presentation"
    sc.camera = view

    logo = _logo(b.file("Tour logo.png"))
    s.brand_logo = logo
    s.brand_contact = ""                         # task 0450: no placeholder on a customer video
    s.wm_kind, s.wm_text, s.wm_size, s.wm_opacity = "CUSTOM", "LEARNING HUB", 0.3, 0.5
    s.still_logo = "BR"          # the still's logo (a still with a logo was black off frame 1 until task 0060)
    a = _animation(b, "Finished video", "Tour view")
    _joint_step(a, "Boom", 0.0, 1.0, math.radians(30), label="The boom goes up")
    a.fin_logo, a.fin_title_on, a.fin_end_on, a.fin_captions = "BR", True, True, True
    a.fin_title, a.fin_subtitle = "Test crane", f"Fresing Render {b.version} Learning hub"
    a.fin_title_seconds = a.fin_end_seconds = 1.0
    a.video = "MP4"
    card = a.cards.add()                         # a picture card in a corner and music under it (task 0230)
    card.path, card.name, card.start, card.duration, card.mode = logo, "Tour logo", 0.3, 1.0, "CORNER"
    a.music_on, a.music_file, a.music_fade_in, a.music_fade_out = True, _music(b.file("Tour music.wav")), 0.2, 0.5

    callouts.add(sc, _ob(sc, "BOOM"), _ob(sc, "BOOM").matrix_world.translation.copy(), "Boom")
    callouts.add(sc, _ob(sc, "TROLLEY"), _ob(sc, "TROLLEY").matrix_world.translation.copy(), "Trolley")
    s.callouts_on = True
    _shot(b, "@labels")
    _shot(b, "@finishview")                      # task 0514: the labels and logo over the camera view
    s.callouts_on = False

    a = _animation(b, "Queue video", "Tour view")
    _joint_step(a, "Boom", 0.0, 0.4, math.radians(20))
    a.video = "MP4"
    from .. import queue as _queue                # task 0450: the project opens with an empty queue; the queue stop's
    _queue.remove_jobs(b.scene, [j.job_id for j in s.queue if _queue.is_own(b.scene, j)])   # Go adds its two jobs (task 0515:
    #                                               out of the PC's one queue too; other projects' jobs stay)
    _shot(b, "@queue")
    _shot(b, "@startlater")
    _shot(b, "@emailclip")                       # task 0514: Go makes the clip from here
    for sid in ("brochure", "ralscheme", "eachweather", "usebox", "jobcards"):   # task 0517: Go starts from here
        _shot(b, "@" + sid)
    from .. import logic                          # Every paint scheme (task 0074): two schemes to queue in
    logic.save_scheme(s, "Factory colours")
    g = s.groups.get(YELLOW) or (s.groups[0] if len(s.groups) else None)
    if g is not None:
        g.color = "RAL 5010"
        logic.save_scheme(s, "Blue")
        logic.apply_scheme(sc, "Factory colours")
    _shot(b, "@schemes")

    s.out_format = "social"
    from .. import render
    render.apply_output(sc, s)
    _camera(b, "FRONT", CRANE_CAMERAS["upright"])
    _shot(b, "@shapes")
    s.out_format = "presentation"
    render.apply_output(sc, s)
    sc.camera = view
    states.apply_shot(sc, "Tour view")
    bpy.context.view_layer.update()


FADE_ANIM = "Fade and trail"

LEAD_ANIM = "Every function"            # task 0309: Show every function of the crane's lead motions


def lead_set_up(scene, anim) -> None:
    """The crane's lead motions (task 0309): the lesson made 'Boom up and out' (two stages); here 'Boom up' and
    'Trolley out', and an animation made by Show every function (shared with the PC check)."""
    import math

    from ...core import lead_motions as core
    from .. import lead_motions
    s = scene.fresing
    if s.lead_motions.get("Boom up") is None:
        lead_motions.add(scene, "Boom up", [core.Row("Boom", 0.0, math.radians(35))], seconds=3.0,
                         description="The boom goes up to 35°")
    if s.lead_motions.get("Trolley out") is None:
        lead_motions.add(scene, "Trolley out", [core.Row("Trolley", 0.0, TROLLEY_RUN, easing="LINEAR")], seconds=3.0)
    s.lead_index = 0
    anim.fin_captions = True
    lead_motions.show_every_function(scene, anim)


BARS_LEAD = "Set up"                    # task 0572c: a lead motion made of lead motions (stop lead_bars)


def lead_bars_set_up(scene) -> None:
    """Task 0572c: 'Set up' runs 'Boom up', then 'Trolley out' – laid out One after another at each one's own pace
    (3 s and 3 s: 0–50 % and 50–100 %), as the window's button does. Made after 'Every function' was built, so that
    animation stays as it was."""
    from ...core import lead_motions as core
    from .. import lead_motions
    s = scene.fresing
    if s.lead_motions.get(BARS_LEAD) is not None:
        return
    keep = s.lead_index
    lm = lead_motions.add(scene, BARS_LEAD, description="The boom goes up, then the trolley runs out")
    for child in ("Boom up", "Trolley out"):
        lead_motions.add_child_row(scene, lm, child)
    c = lead_motions.to_core(lm)
    core.set_windows(c, core.one_after_another(c, lead_motions.lib_of(scene), by_time=True))
    lead_motions.set_rows(lm, c.rows)
    lead_motions.set_stops(lm, core.stops_at_bar_ends(c))
    lm.seconds = core.natural_seconds(c, lead_motions.lib_of(scene))
    lead_motions.apply(scene, lm, 0.0)
    s.lead_index = keep


def _check_lead_bars(scene):
    from ...core import lead_motions as core
    from ...core import lead_strip as S
    from .. import joints, lead_motions, lead_strip
    lm = scene.fresing.lead_motions.get(BARS_LEAD)
    _check(lm is not None and [r.child for r in lm.rows] == ["Boom up", "Trolley out"],
           f"no lead motion '{BARS_LEAD}' running Boom up, then Trolley out")
    wins = [(round(r.start, 1), round(r.end, 1)) for r in lm.rows]
    _check(wins == [(0.0, 50.0), (50.0, 100.0)], f"the bars are {wins}, not one after another (0–50 %, 50–100 %)")
    lay = S.layout(lead_strip.bars_of(scene, lm), 700, 230, 1.0, [st.at for st in lm.stops])
    _check(len(lay.placed) == 2 and lay.hidden == 0, "the strip does not show both bars")
    before = lm.position
    lm.position = 50.0
    want = core.values(lead_motions.to_core(lm), 50.0, lead_motions.lib_of(scene))
    err = max(abs(joints.get_value(joints.find(scene, n)) - v) for n, v in want.items())
    boom, trolley = joints.get_value(joints.find(scene, "Boom")), joints.get_value(joints.find(scene, "Trolley"))
    lm.position = before
    _check(err < 1e-5, f"at 50 % the joints are {err:.6f} off what the bars give")
    _check(abs(math.degrees(boom) - 35.0) < 0.01 and abs(trolley) < 1e-6,
           f"at 50 % the boom should be up (35°) and the trolley still in: {math.degrees(boom):.2f}°, {trolley:.3f} m")
    warn = lead_strip.warnings(scene, lm)
    _check(not warn, "warnings: " + "; ".join(warn))
    return (f"2 bars: Boom up 0–50 %, Trolley out 50–100 %; at 50 % the boom is at {math.degrees(boom):.0f}°, the "
            f"trolley in; {len(lm.stops)} stops; no warnings")


def _proposals_show(scene) -> None:
    """Task 0780: three example cards, opened at the first one."""
    import bpy
    from .. import panels
    from .. import review_proposals as P
    run = P.example(scene)
    bpy.ops.fresing.review_changes()
    P.open_card(scene, P.waiting(run)[0]["id"])
    panels.set_open("FRESING_PT_review", True)


def _check_proposals(scene):
    """Task 0780: the three cards wait, with what stands now, and the crane is as it was."""
    from .. import review_proposals as P
    cards = P.waiting()
    _check(len(cards) == 3, f"{len(cards)} proposed changes wait, not 3")
    _check(P.model() is not None and P.model()["waits"], "no card is open over the model")
    _check(not any(c.text == "Trolley 5 t" for c in scene.fresing.callouts), "a card was written before Accept")
    trolley = cards[2]["records"][0]
    return f"3 cards wait; the trolley's furthest position is {P.words('slide_max', trolley['before'])} now"


def _check_film_ai(scene):
    from .. import animation, review_notes
    from ...core import review_ai
    a = scene.fresing.animations["Boom up"]
    windows, _ = review_notes._windows(scene, a)
    spans = [(animation.frame_of(a, w.start), animation.frame_of(a, w.end)) for w in windows]
    last = animation.frame_of(a, animation.length_seconds(a))
    frames = review_ai.frames(last, [], spans, [])
    _check(spans and frames[0] == 1 and frames[-1] == last and len(frames) >= 2, "Missing boom pictures")
    return f"The film question covers frames 1 to {last}"


def _check_film_remarks(scene):
    from .. import animation, review_remarks
    from ...core.review_remarks import Report
    film = scene.fresing.animations["Boom up"]
    report = Report()
    review_remarks._steps(scene, film, report, animation.length_seconds(film), "")
    _check(any(r.rule == "end" for r in report.rows), "the short hold was missed")
    return "The boom reaches its last pose with no hold"


def _check_colleague_notes(scene):
    import json
    from ...core import review_intake
    from .. import animation, review_notes
    film = scene.fresing.animations["Boom up"]
    windows, _ = review_notes._windows(scene, film)
    t = .5
    row = dict(text="Check the boom", by="Zoë", stamp="a"*64, when="2027-01-01T10:00:00Z",
               t0=t, t1=t, arrow=[.4, .9, .3, .5])
    data = json.dumps(dict(version=1, film="b"*64, notes=[row])).encode()
    _, rows, refused = review_intake.read(data)
    note = rows[0][1]
    _check(not refused and note["arrow"] == row["arrow"] and any(w.start <= note["t0"] <= w.end for w in windows),
           "The returned note missed the lift")
    return f"Zoë’s arrow is at frame {animation.frame_of(film, note['t0'])}"


def _check_film_notes(scene):
    from .. import animation, review_notes
    from ...core import review_notes as notes
    a = scene.fresing.animations["Boom up"]
    windows, _ = review_notes._windows(scene, a)
    t = 1.0
    point = notes.anchor(windows, t, [w.id for w in windows if w.name == "Boom goes up"])
    _check(point.get("step") and notes.locate(point, windows)[:2] == (t, "ok"), "The note missed the lift")
    return f"A note at frame {animation.frame_of(a, t)} follows {point['name']}"


def _check_review(scene):
    """Task 0779: the review – the list, the Boom's card, a test move that leaves nothing behind."""
    import bpy

    from .. import joints
    from .. import review_marks as M
    M.refresh(scene)
    names = [r["name"] for r in M.S["rows"]]
    _check("Boom" in names and names.index("Boom") < names.index("Trolley"),
           "Review does not list the Boom before the Trolley that rides on it")
    row = next(r for r in M.S["rows"] if r["name"] == "Boom" and r["kind"] == "joint")
    M.go(bpy.context, row["key"])
    try:
        card = M.model(scene)
        _check(card is not None and card["title"] == "Boom", "no card opened for the Boom")
        if scene.fresing.anim_baked:
            _check("is built" in card["no_move"], "a built film moves the boom, but its card does not say so")
            return f"{len(names)} motions; the card says the built film holds the boom"
        before = joints.get_value(joints.find(scene, "Boom"))
        why = M.start_move(scene)
        _check(not why, f"Test move: {why}")
        mv = M.S["move"]
        mv.to(mv.m["hi"])
        there = joints.get_value(joints.find(scene, "Boom"))
        M.stop_move()
        _check(abs(there - before) > 0.1, "Test move did not move the boom")
        _check(abs(joints.get_value(joints.find(scene, "Boom")) - before) < 1e-6,
               "the boom is not back where it stood after Test move")
        return f"{len(names)} motions; Test move took the boom to {math.degrees(there):.0f}° and back"
    finally:
        M.close()


def _check_lead(scene):
    import bpy

    from ...core import lead_motions as core
    from .. import animation, joints, lead_motions, ui_topbar
    s = scene.fresing
    own = [m for m in s.lead_motions if m.name != BARS_LEAD]     # (task 0572c's 'Set up' is not in the animation)
    _check(len(own) >= 3, f"only {len(own)} lead motions (Boom up and out, Boom up, Trolley out)")
    bad = [f"{lm.name}: {r.joint}" for lm in s.lead_motions for r in lm.rows if lead_motions.row_problem(scene, r)]
    _check(not bad, "rows that cannot move: " + ", ".join(bad))
    _check(ui_topbar._draw_in_editor_menus in bpy.types.TOPBAR_MT_editor_menus._dyn_ui_initialize(),
           "the top bar has no Lead motions button")
    a = s.animations.get(LEAD_ANIM)
    _check(a is not None and len(a.blocks) == 2 * len(own), "the animation 'Every function' is missing a step")
    b = a.blocks[0]
    lm = s.lead_motions[b.lead]
    f0, f1 = animation.frame_of(a, b.start), animation.frame_of(a, b.start + b.duration)
    scene.frame_set((f0 + f1) // 2)
    want = core.values(lead_motions.to_core(lm), core.step_position(0, 100, b.easing, ((f0 + f1) // 2 - f0) / (f1 - f0)))
    err = max(abs(joints.get_value(joints.find(scene, n)) - v) for n, v in want.items())
    _check(err < 1e-4, f"half way through '{b.lead}' the joints are {err:.5f} off what its slider gives")
    return f"{len(own)} lead motions; '{lm.name}' half way = its slider at 50 %"


def fade_and_trail(scene, a) -> None:
    """Fade, X-ray and trail (task 0073): the boom turns up while the trolley runs out; the cover turns X-ray, a line
    draws the trolley's path. Also used by the PC check line motion.fade."""
    from .. import build, trails
    _joint_step(a, "Boom", 0.0, 3.0, math.radians(25), label="The boom goes up")
    _joint_step(a, "Trolley", 0.0, 3.0, TROLLEY_RUN, slide=True)
    cover = _ob(scene, "COVER")
    blk = a.blocks.add()
    blk.kind, blk.start, blk.duration, blk.easing = "FADE_OUT", 0.5, 1.5, "SMOOTH"
    blk.target_uid, blk.target_name = cover[build.PROP_UID], "COVER"
    blk.fade_xray = True
    blk.name = "The cover turns X-ray"
    trolley = _ob(scene, "TROLLEY")
    co = [v.co for v in trolley.data.vertices]
    centre = [(min(c[k] for c in co) + max(c[k] for c in co)) / 2 for k in range(3)]
    t = trails.add(scene, trolley, "CLICKED", centre)
    t.animation = a.name
    t.name = "Trolley path"
    t.color, t.thickness = (0.05, 0.85, 0.2), 0.04        # green: the crane is yellow


def _check_fade(scene):
    from mathutils import Vector

    from .. import fade, trails
    cover = _ob(scene, "COVER")
    end = scene.frame_end
    scene.frame_set(1)
    _check(float(cover.get(fade.FADE, 0.0)) == 0.0, "the cover is see-through at the start")
    scene.frame_set(end)
    _check(abs(float(cover.get(fade.FADE, 0.0)) - 1.0) < 1e-6 and cover.get(fade.XRAY) == 1.0,
           "the cover did not turn X-ray")
    _check(not cover.hide_render, "the cover is hidden instead of X-ray")
    t = next((x for x in scene.fresing.trails if x.animation == FADE_ANIM), None)
    _check(t is not None and t.obj is not None and not t.obj.hide_viewport, "the trolley's trail line is not drawn")
    fr, pts = trails.frame_points(scene, t)
    _check(len(fr) > 20, f"the trail line has only {len(fr)} points")
    want = t.part.matrix_world @ Vector(t.local)
    off = (Vector(pts[-1]) - want).length
    _check(off < 1e-5, f"the trail line ends {off * 1000:.3f} mm from the trolley")
    length = float(sum((Vector(pts[k + 1]) - Vector(pts[k])).length for k in range(len(pts) - 1)))
    return f"cover X-ray at frame {end}; trail {len(fr)} points, {length * 1000:.0f} mm long"


CAMERA_ANIM = "Camera rides and flies"

RIDE_END, PATH_END = 2.0, 4.0


def camera_rides(scene, a) -> None:
    """Camera that rides along and flies a path (task 0087): the boom turns up while the trolley runs out; for 2 s the
    camera rides on the boom, then it flies a path round the crane and keeps the trolley in the middle. Also used by
    the PC check line camera.path."""
    from mathutils import Vector

    from .. import build
    _joint_step(a, "Boom", 0.0, PATH_END, math.radians(30), label="The boom goes up")
    _joint_step(a, "Trolley", 0.0, PATH_END, TROLLEY_RUN, slide=True)
    boom, trolley = _ob(scene, "BOOM"), _ob(scene, "TROLLEY")
    ride = a.blocks.add()
    ride.kind, ride.camera_mode, ride.start, ride.duration, ride.cam_blend = "CAMERA", "RIDE", 0.0, RIDE_END, 0.0
    ride.target_uid, ride.target_name = boom[build.PROP_UID], "BOOM"
    ride.name = "The camera rides on the boom"
    fly = a.blocks.add()
    fly.kind, fly.camera_mode, fly.start, fly.duration = "CAMERA", "PATH", RIDE_END, PATH_END - RIDE_END
    fly.easing, fly.cam_blend, fly.path_look = "LINEAR", 0.5, "PART"
    fly.aim_uid, fly.aim_name = trolley[build.PROP_UID], "TROLLEY"
    fly.name = "The camera flies round, watching the trolley"
    s = scene.fresing
    mn, mx = Vector(s.bounds_min), Vector(s.bounds_max)
    c, size = (mn + mx) / 2, max((mx - mn).length, 0.5)
    for d in ((0.9, -1.1, 0.7), (-0.2, -1.4, 0.9), (-1.2, -0.6, 1.1)):
        fly.path_points.add().co = c + Vector(d) * size
    from .. import camera_path
    camera_path.show_path(scene, fly)


HAND_ANIM = "Your own key on the boom"

HAND_FRAME, HAND_ANGLE = 38, 8.0       # task 0527: halfway up, the boom dips back to 8° – a key set with I


def hand_key(scene, a) -> None:
    """Task 0527 (user tests M1): the boom goes up 30° in 3 s; while it is built, its value is dragged back to 8° at
    frame 38 and keyed (what I on the field does); then the Build comes off – the key stays with the animation."""
    from .. import animation, joints
    _joint_step(a, "Boom", 0.0, 3.0, math.radians(30), label="The boom goes up")
    _bake(scene, a)
    j = joints.find(scene, "Boom")
    scene.frame_set(HAND_FRAME)
    j.motion[joints.VALUE] = math.radians(HAND_ANGLE)
    ok, msg = animation.set_hand_key(scene, j)
    _check(ok, msg)
    animation.clear_keys(scene)
    scene.frame_set(1)


def _check_hand_key(scene):
    """The boom passes through the key of one's own (8° at frame 38) on its way up to 30°, smoothly."""
    from .. import animation, joints
    a = scene.fresing.animations.get(HAND_ANIM)
    _check(a is not None and scene.fresing.anim_baked == a.name, f"'{HAND_ANIM}' is not built")
    j = joints.find(scene, "Boom")
    vals = []
    for f in range(1, animation.frame_of(a, 3.0) + 1):
        scene.frame_set(f)
        vals.append(math.degrees(joints.get_value(j)))
    at = vals[HAND_FRAME - 1]
    _check(abs(at - HAND_ANGLE) < 0.01, f"the boom stands at {at:.2f}° at frame {HAND_FRAME}, not at your key's "
                                        f"{HAND_ANGLE:g}°")
    _check(abs(vals[-1] - 30.0) < 0.01, f"the boom ends at {vals[-1]:.2f}°, not 30°")
    jump = max(abs(x - y) for x, y in zip(vals, vals[1:]))
    _check(jump < 3.0, f"the boom jumps {jump:.1f}° in one frame")
    keys = animation.hand_keys_of(scene, a.name, j)
    return f"your key at frame {HAND_FRAME}: {at:.1f}°, end {vals[-1]:.1f}°, at most {jump:.2f}° a frame; " \
           f"{len(keys)} key of your own"


RIDE_WHOLE_ANIM = "The camera rides the whole lift"

RIDE_LIFT = 3.0                          # the lift, made longer than the 2 s a new step gets


def ride_whole(scene, a) -> None:
    """Task 0480b: the boom goes up after the one above (the first step: at 0 s), made 3 s long; a camera rides on the
    boom 'With the one above' and lasts 'To the end' – its times follow the lift by themselves."""
    from .. import animation, build
    lift = _joint_step(a, "Boom", 0.0, RIDE_LIFT, math.radians(30), label="The boom goes up")
    lift.start_rule = "AFTER"
    ride = a.blocks.add()
    ride.kind, ride.camera_mode, ride.cam_blend = "CAMERA", "RIDE", 0.0
    ride.start, ride.duration = 0.0, 2.0
    ride.target_uid, ride.target_name = _ob(scene, "BOOM")[build.PROP_UID], "BOOM"
    ride.name = "The camera rides on the boom to the end"
    ride.start_rule, ride.length_rule = "WITH", "WHOLE"
    animation.resolve_times(a)


REAL_ANIM = "As fast as the real crane"
REAL_BOOM, REAL_TROLLEY = 30.0, 12.0      # °/s, m/min: this small crane's joints


def real_speed_steps(scene, a) -> None:
    """Task 0856e: the boom goes up and the trolley runs out as fast as the crane can (Motion: Machine), then both go
    back in half a second – faster than it can, which the step says."""
    from .. import animation, joints
    joints.find(scene, "Boom").real_turn = REAL_BOOM
    joints.find(scene, "Trolley").real_slide = REAL_TROLLEY
    up = _joint_step(a, "Boom", 0.0, 1.0, math.radians(30), label="The boom at real speed")
    out = _joint_step(a, "Trolley", 0.0, 1.0, TROLLEY_RUN, slide=True, label="The trolley at real speed")
    for b in (up, out):
        b.easing, b.start_rule, b.length_rule = "MACHINE", "AFTER", "REAL"
    down = _joint_step(a, "Boom", 0.0, 0.5, 0.0, label="The boom back, too fast")
    down.easing, down.start_rule = "MACHINE", "STATE"
    animation.resolve_times(a)
    a.blocks_index = 0


def _check_real_speed(scene):
    """The boom needs its way / its speed + one ramp; in the built keys it is never faster than that; the step back says
    it is faster than the crane and starts where the boom's state before it ended."""
    from ...core import real_speed as core
    from .. import animation, joints, real_speed
    a = scene.fresing.animations.get(REAL_ANIM) or animation.active(scene)
    up, out, down = a.blocks
    need = 30.0 / REAL_BOOM / (1.0 - core.RAMP)
    _check(abs(up.duration - need) < 0.002, f"30° at {REAL_BOOM:.0f} °/s with ramps lasts {up.duration:.3f} s, not {need:.3f}")
    j = joints.find(scene, "Boom")
    fc = animation._bag(j.motion).fcurves.find(f'["{joints.VALUE}"]', index=0)
    n = int(up.duration * 200)
    v = [math.degrees(fc.evaluate(1 + i * up.duration * 25 / n)) for i in range(n + 1)]
    top = max(abs(q - p) for p, q in zip(v, v[1:])) * n / up.duration
    _check(0.95 * REAL_BOOM < top < 1.03 * REAL_BOOM, f"the boom's fastest moment is {top:.1f} °/s, not {REAL_BOOM:.0f}")
    text, fast = real_speed.note(scene, a, down)
    _check(fast and text.startswith("Faster than real: Boom needs"), f"the step back says '{text}'")
    _check(abs(down.start - (up.start + up.duration)) < 1e-3, f"the step back starts at {down.start:.2f} s, the boom's state "
           f"before it ends at {up.start + up.duration:.2f} s")
    return f"boom {up.duration:.2f} s, at most {top:.1f} °/s; trolley {out.duration:.2f} s; the step back: {text}"


BARS_ANIM = "Drag the boom step"


def step_bars(scene, a) -> None:
    """Task 0480d: the boom goes up (0–2 s), the trolley runs out after it – two bars in one row on the time line."""
    from .. import animation
    _joint_step(a, "Boom", 0.0, 2.0, math.radians(30), label="The boom goes up")
    out = _joint_step(a, "Trolley", 0.0, 2.0, TROLLEY_RUN, slide=True, label="The trolley runs out")
    out.start_rule = "AFTER"
    animation.resolve_times(a)
    a.blocks_index = 0


def _check_step_bars(scene):
    """The two steps are two bars in one row; the boom's bar dragged 1 s later takes the trolley's along (it starts
    after the one above), Esc puts both back; the trolley's scrub shows only its motion."""
    from ...core import anim_bars as core
    from .. import anim_bars, animation, ops_anim_bars
    a = scene.fresing.animations.get(BARS_ANIM) or animation.active(scene)
    lay = core.lay_out(anim_bars.bars_of(scene, a), lambda t: 40.0 + 50.0 * t, 71.0)
    _check(len(lay.placed) == 2 and lay.rows == 1, f"{len(lay.placed)} bars in {lay.rows} rows, not 2 in 1")
    stale = scene.get(animation.STALE)
    d = ops_anim_bars.Drag(scene, a, 0, core.BODY, 50.0)
    d.to(50.0)                                     # one second later
    moved = (round(a.blocks[0].start, 3), round(a.blocks[1].start, 3))
    d.cancel()
    if not stale and animation.STALE in scene:
        del scene[animation.STALE]                 # the tour's project as Go left it
    _check(moved == (1.0, 3.0), f"dragged 1 s: the boom starts at {moved[0]} s, the trolley at {moved[1]} s")
    back = (a.blocks[0].start, a.blocks[1].start)
    _check(back == (0.0, 2.0), f"Esc left the steps at {back}")
    scrub = anim_bars.Scrub(scene, a, 1)
    _check(scrub.mode == "motion", f"the trolley's scrub shows the plain frame ({scrub.mode})")
    scrub.end(keep=True)
    return f"2 bars in 1 row; dragged 1 s the trolley followed (3 s), Esc put both back; scrub '{scrub.mode}'"


def _as_moves(scene) -> None:
    scene.fresing.bars_view = "MOVES"


KEYS_ANIM = "Drag a pose on the time line"
KEYS_POSES = {"At rest": (0.0, 0.0), "Lifted": (30.0, 0.0), "Reached out": (30.0, TROLLEY_RUN)}


def key_bars(scene, a) -> None:
    """Task 0856c: three saved poses put on the time line at 1, 3 and 5 s, drawn as States."""
    from .. import joints, key_states, states
    for name, (boom, run) in KEYS_POSES.items():
        joints.set_value(joints.find(scene, "Boom"), math.radians(boom))
        joints.set_value(joints.find(scene, "Trolley"), run)
        states.save_pose(scene, name)
    states.reset_pose(scene)
    for name, t in (("Lifted", 1.0), ("Reached out", 3.0), ("At rest", 5.0)):
        got = key_states.drop(scene, a, key_states.pose(name), t)
        _check(got.ok, f"'{name}' did not go on the time line: {got.refused}")
    a.blocks_index = 1


CLICK_ANIM = "A film with six clicks"
CLICKS = (("POSE", "Lifted", 3.0), ("POSE", "Reached out", 5.0), ("POSE", "At rest", 8.0), ("HOME", "", 10.0))


def _two_cameras(scene) -> list:
    from ..steps import camera
    first = CRANE_CAMERAS["view"]
    return [first, next(c.name for c in camera._cameras(scene) if c.name != first)]


def clicked(scene, a) -> None:
    """Task 0856b: three poses, the CAD place and two cameras put on the time line by the rows of Add to the animation."""
    from .. import animation, ops_key_states
    s, cams = scene.fresing, _two_cameras(scene)
    was, s.animations_index = s.animations_index, list(s.animations).index(a)
    for kind, name, t in (*CLICKS, ("CAMERA", cams[0], 0.0), ("CAMERA", cams[1], 5.0)):
        ok, text = ops_key_states.add(scene, kind, name, at=t)
        _check(ok, f"'{name or kind}' did not go on the time line: {text}")
    animation.clear_keys(scene)                  # the tour's project opens unbuilt
    ops_key_states.forget()
    s.animations[CLICK_ANIM].blocks_index = 0
    s.animations_index = was


def _check_clicked(scene):
    """The list has the project's poses and cameras; the film has the six; one more row clicked where nothing is free
    is refused in words, one at 9 s goes in and is taken out again."""
    from .. import animation, key_states, ops_key_states as K
    a = scene.fresing.animations.get(CLICK_ANIM) or animation.active(scene)
    listed = {g.key: [r.text for r in g.rows] for g in K.groups(scene)}
    _check({"As in the CAD file", "Lifted", "Reached out", "At rest"} <= set(listed["pose"]),
           f"the poses listed are {listed['pose']}")
    _check(set(_two_cameras(scene)) <= set(listed["camera"]), f"the cameras listed are {listed['camera']}")

    def keys():
        return sorted((b.kind, round(b.start + b.duration, 2)) for b in a.blocks)
    want = [("CAD", 10.0), ("CAMERA", 0.0), ("CAMERA", 5.0), ("POSE", 3.0), ("POSE", 5.0), ("POSE", 8.0)]
    _check(keys() == want, f"the film is {keys()}")
    got = key_states.preview(scene, a, K.thing_of(scene, "POSE", "Lifted"), 9.0)
    _check(got.ok and got.end == 9.0 and keys() == want, f"a pose at 9 s: {got.refused or got.end}")
    ok, text = K.add(scene, "POSE", "Gone")
    _check(not ok and "not in the project" in text and keys() == want, f"a pose that is gone: {text!r}")
    K.forget()
    return f"{len(listed['pose'])} poses and {len(listed['camera'])} cameras listed; six keys, each at its moment"


def _check_dragged(scene):
    """A pose held over the film, not let go: the ghost says what it does and nothing is written; on a key it says what goes;
    off the time line nothing is left."""
    from .. import anim_bars, animation, ops_add_drag as D
    a = scene.fresing.animations.get(CLICK_ANIM) or animation.active(scene)
    s = scene.fresing
    was, s.animations_index = s.animations_index, list(s.animations).index(a)
    try:
        def keys():
            return [(b.kind, b.start, b.duration) for b in a.blocks]
        before, words = keys(), []
        for row, t, want in ((("POSE", "Lifted", ""), 9.0, "Lifted at 9 s"),
                             (("POSE", "Lifted", ""), 5.0, "instead of Reached out"),
                             (("TITLE", "", ""), 2.0, "before the film starts")):
            d = D.held(scene, row, t)
            _check(d.ghost is not None and d.ghost.ok and want in d.ghost.words, f"held at {t:g} s it says {d.ghost.words!r}")
            words.append(d.ghost.words)
            d.leave()
            _check(anim_bars.STATE["ghost"] is None and d.drop() == (False, ""), "something of the drag stayed")
        _check(keys() == before, "the drag wrote something before it was let go")
    finally:
        s.animations_index = was
    return " / ".join(words)


SCENES_ANIM = "A film from saved scenes"
SCENE_UP = "Arm up, trolley taken off"


def from_scenes(b: Build, a) -> None:
    """Task 0856g: a saved scene (its own pose and camera, the trolley hidden) and "Everything shown" put on the time line
    by the rows of Add to the animation, and a title card."""
    from .. import animation, joints, logic, ops_key_states as K, states
    sc, s = b.scene, b.s
    was, keep, view = s.animations_index, sc.camera, _two_cameras(sc)
    joints.set_value(joints.find(sc, "Boom"), math.radians(20))
    logic.set_hidden_many([_ob(sc, "TROLLEY.ASM")], True)
    sc.camera = sc.objects[view[1]]
    _shot(b, SCENE_UP)
    states.show_all(sc)
    states.reset_pose(sc)
    sc.camera = keep
    s.animations_index = list(s.animations).index(a)
    for kind, name, t in (("SCENE", SCENE_UP, 3.0), ("SHOWN", "", 5.0), ("HOME", "", 7.0), ("TITLE", "", 0.0)):
        ok, text = K.add(sc, kind, name, at=t)
        _check(ok, f"'{name or kind}' did not go on the time line: {text}")
    animation.clear_keys(sc)
    K.forget()
    s.animations[SCENES_ANIM].blocks_index = 0
    s.animations_index = was


def _check_from_scenes(scene):
    """The saved scene arrived whole at 3 s: pose, camera, the trolley hidden; everything is there again from 5 s; a label
    put on a step and taken off again; a scene that is gone is refused."""
    from .. import animation, film_extras, joints, ops_key_states as K
    a = scene.fresing.animations.get(SCENES_ANIM) or animation.active(scene)

    def keys():
        return sorted((b.kind, round(b.start + b.duration, 2)) for b in a.blocks)
    want = [("CAD", 7.0), ("CAMERA", 3.0), ("HIDE", 3.0), ("POSE", 3.0), ("SHOW", 5.0)]
    _check(keys() == want, f"the film is {keys()}")
    _check(a.fin_title_on, "the title card is not on")
    if scene.fresing.anim_baked == a.name:
        was, part = scene.frame_current, _ob(scene, "TROLLEY")
        for t, gone, boom in ((2.9, False, None), (3.0, True, 20.0), (5.0, False, None), (7.0, False, 0.0)):
            scene.frame_set(animation.frame_of(a, t))
            _check(part.hide_render == gone, f"at {t:g} s the trolley is {'there' if gone else 'gone'}")
            v = math.degrees(joints.get_value(joints.find(scene, "Boom")))
            _check(boom is None or abs(v - boom) < 0.01, f"at {t:g} s the boom stands at {v:.2f}°, not {boom}")
        scene.frame_set(was)
    label, step, on = scene.fresing.callouts[0], scene.fresing.callouts[0].step, scene.fresing.callouts_on
    names = [b.name for b in a.blocks]
    ok, text = film_extras.put_label(scene, a, 0, 2.0)
    _check(ok and label.step, f"a label during one step: {text}")
    label.step, scene.fresing.callouts_on = step, on
    for b, name in zip(a.blocks, names):
        b.name = name
    ok, text = K.add(scene, "SCENE", "Gone")
    _check(not ok and "not in the project" in text and keys() == want, f"a scene that is gone: {text!r}")
    K.forget()
    return "a saved scene at 3 s: pose, camera and what is shown; everything again at 5 s; a title card"


def _as_states(scene) -> None:
    scene.fresing.bars_view = "STATES"


def _check_key_bars(scene):
    """Three keys; the middle one dragged to 4 s: only a ghost before the release, then both moves beside it follow;
    dragged past its neighbour it stops one frame before it. Everything is put back."""
    from ...core import anim_bars as core
    from .. import anim_bars, animation, ops_anim_bars
    a = scene.fresing.animations.get(KEYS_ANIM) or animation.active(scene)
    stale = scene.get(animation.STALE)

    def ends():
        return [(round(b.start, 2), round(b.start + b.duration, 2)) for b in a.blocks]

    def drag(t):
        d = ops_anim_bars.KeyDrag(scene, a, 1, core.KEY, a.blocks[1].start + a.blocks[1].duration, 50.0)
        d.to(t, free=True)
        return d
    keys = [(b.label, round(b.end, 2)) for b in anim_bars.state_bars(scene, a)]
    _check(keys == [("Lifted", 1.0), ("Reached out", 3.0), ("At rest", 5.0)], f"the keys are {keys}")
    was = ends()
    d = drag(4.0)
    _check(ends() == was and d.ghost is not None and d.ghost.at == 4.0, "the drag wrote something before its release")
    d.finish(build=False)
    moved = ends()
    far = drag(9.0)
    drag(3.0).finish(build=False)
    if not stale and animation.STALE in scene:
        del scene[animation.STALE]                 # the tour's project as Go left it
    _check(moved == [(0.0, 1.0), (1.0, 4.0), (4.0, 5.0)], f"dragged to 4 s the steps are {moved}")
    _check(round(far.ghost.at, 2) == 4.96, f"dragged past its neighbour it stands at {far.ghost.at:.2f} s, not 4.96 s")
    _check(ends() == was, f"back at 3 s the steps are {ends()}")
    return "3 keys; the middle one dragged to 4 s took both moves along, past its neighbour it stopped at 4.96 s"


def _check_ride_whole(scene):
    """The riding camera's times follow the lift, it is keyed to the lift's last frame and stays on the boom."""
    from .. import animation, camera_path
    a = scene.fresing.animations.get(RIDE_WHOLE_ANIM) or animation.active(scene)
    lift, ride = a.blocks[0], a.blocks[1]
    _check((ride.start, ride.duration) == (lift.start, lift.duration),
           f"the camera runs {ride.start:.2f}–{ride.start + ride.duration:.2f} s, the lift "
           f"{lift.start:.2f}–{lift.start + lift.duration:.2f} s")
    f_end = animation.frame_of(a, lift.start + lift.duration)
    cam = scene.camera
    _check(cam is not None and cam.get("fr_anim_camera"), "the animation has no Animation camera")
    fc = animation._bag(cam).fcurves.find("location", index=0)
    last = fc.keyframe_points[-1].co[0] if fc is not None and len(fc.keyframe_points) else 0
    _check(last == f_end, f"the camera's last key is at frame {last:.0f}, the lift ends at {f_end}")
    boom = _ob(scene, "BOOM")
    scene.frame_set(1)
    offset = boom.matrix_world.inverted() @ cam.matrix_world
    ride_mm = 0.0
    for f in range(1, f_end + 1, 5):
        scene.frame_set(f)
        want = boom.matrix_world @ offset
        ride_mm = max(ride_mm, (cam.matrix_world.translation - want.translation).length * 1000)
    scene.frame_set(f_end)
    want = boom.matrix_world @ offset
    ride_mm = max(ride_mm, (cam.matrix_world.translation - want.translation).length * 1000)
    _check(ride_mm < 0.01, f"the riding camera is {ride_mm:.3f} mm off the boom")
    return f"camera {ride.start:.1f}–{ride.start + ride.duration:.1f} s with the lift, keyed to frame {last:.0f}, " \
           f"{ride_mm:.4f} mm off the boom"


MOVES_ANIM = "Three ready-made camera moves"


def camera_moves_film(scene, a):
    """Task 0854b: the boom goes up while the camera makes three ready-made moves in a row – it pushes in on the trolley,
    goes round the crane, and rises over it. Also used by the PC check line camera.moves. Returns the three steps."""
    from .. import animation, camera_moves
    from ...core import camera_moves as cm
    _joint_step(a, "Boom", 0.0, 6.0, math.radians(25), label="The boom goes up")
    first = len(a.blocks)
    for move, part, options in (("PUSH_IN", "TROLLEY", {}), ("ORBIT", None, {"height": "HIGH"}), ("CRANE_UP", None, {})):
        b = a.blocks.add()
        b.kind, b.camera_mode, b.start = "CAMERA", "CUT", (animation.block_end(a.blocks[-2])
                                                               if len(a.blocks) > first + 1 else 0.0)
        camera_moves.choose(scene, a, b, move, part=_ob(scene, part) if part else None)
        b.mv_pace = "QUICK"
        for k, v in options.items():
            setattr(b, "mv_" + k, v)
        b.name = f"{cm.KINDS[move].label}: the camera " + {"PUSH_IN": "goes in on the trolley", "ORBIT": "goes round",
                                                           "CRANE_UP": "rises over the crane"}[move]
    a.blocks_index = len(a.blocks) - 1
    return [x for x in a.blocks if x.kind == camera_moves.KIND]


def _check_camera_moves(scene):
    """The crane stays in the picture and the camera above the floor in all three; an option keys the camera at once."""
    import bpy
    import numpy as np

    from .. import animation, camera_moves, camera_path, cameras, logic
    a = scene.fresing.animations[MOVES_ANIM]
    moves = [b for b in a.blocks if b.kind == camera_moves.KIND]
    _check([b.mv_kind for b in moves] == ["PUSH_IN", "ORBIT", "CRANE_UP"], "the film has not its three ready-made moves")
    cam = scene.camera
    _check(cam is not None and cam.get("fr_anim_camera"), "the animation has no Animation camera")
    asp = camera_moves.aspect_of(a)
    floor = float(logic.cached_bounds(scene)[0][2])

    def look(b, share):
        f0, f1 = animation.frame_of(a, b.start), animation.frame_of(a, animation.block_end(b))
        scene.frame_set(round(f0 + (f1 - 1 - f0) * share))
        dg = bpy.context.evaluated_depsgraph_get()
        ev = cam.evaluated_get(dg)
        m, p = np.array(ev.matrix_world), np.array(ev.calc_matrix_camera(dg, x=round(900 * asp), y=900))
        pts = camera_path.corners_of(_ob(scene, "TROLLEY")) if b.mv_kind == "PUSH_IN" else cameras._points(scene)
        v = np.c_[pts, np.ones(len(pts))] @ np.linalg.inv(m).T @ p.T
        return m[:3, 3], float(np.abs(v[:, :2] / v[:, 3:]).max())
    reach, low = 0.0, 1e9
    for b in moves:
        for share in ((1.0,) if b.mv_kind == "PUSH_IN" else (0.0, 0.5, 1.0)):
            pos, most = look(b, share)
            reach, low = max(reach, most), min(low, float(pos[2]) - floor)
    _check(reach < 1.03, f"the machine reaches {reach * 100:.0f} % of the way to the picture's edge")
    _check(low > 0.0, f"the camera is {-low:.2f} m under the floor")
    orbit = moves[1]
    before = look(orbit, 0.5)[0]
    orbit.mv_height = "MIDDLE"                       # one option: the camera's keys only, no Build
    after = look(orbit, 0.5)[0]
    orbit.mv_height = "HIGH"
    back = look(orbit, 0.5)[0]
    _check(before[2] - after[2] > 0.5, "Height did not move the built camera")
    _check(float(np.abs(back - before).max()) < 1e-3 and not animation.is_stale(scene),
           "Height put back did not put the camera back without a Build")
    return f"three moves, the machine within {reach * 100:.0f} % of the picture, the camera {low:.1f} m and more above the " \
           f"floor, Height moved it by {before[2] - after[2]:.1f} m at once"


MORE_MOVES_ANIM = "Fly over, focus pull, follow"


def camera_more_moves_film(scene, a):
    """Task 0854e: the camera flies over the crane, changes the sharpness from the trolley to the pedestal, and goes along
    with the boom – hand-held – while that goes up. Also used by the PC check line camera.more_moves. Returns the
    three steps."""
    from .. import animation, camera_moves
    from ...core import camera_moves as cm
    first = len(a.blocks)
    for move, part, seconds, text in (("FLY_OVER", None, 4.0, "over the crane"),
                                      ("FOCUS_PULL", "TROLLEY", 4.0, "from the trolley to the pedestal"),
                                      ("FOLLOW", "BOOM", 4.0, "along with the boom, hand-held")):
        b = a.blocks.add()
        b.kind, b.camera_mode = "CAMERA", "CUT"
        b.start = animation.block_end(a.blocks[-2]) if len(a.blocks) > first + 1 else 0.0
        camera_moves.choose(scene, a, b, move, part=_ob(scene, part) if part else None)
        b.duration_typed = seconds
        b.name = f"{cm.KINDS[move].label}: {text}"
    ready = [x for x in a.blocks if x.kind == camera_moves.KIND]
    camera_moves.far_at(scene, ready[1], _ob(scene, "PEDESTAL"))
    ready[2].cam_shake = "HANDHELD"
    _joint_step(a, "Boom", 8.0, 4.0, math.radians(25), label="The boom goes up")
    a.blocks_index = next(i for i, x in enumerate(a.blocks) if x == ready[2])
    return [x for x in a.blocks if x.kind == camera_moves.KIND]


def _check_more_moves(scene):
    """Over the crane and never in it; sharp on the first part, then on the second; the boom in the picture and the
    camera hardly further than it; the shake goes on and off at once."""
    import numpy as np

    from .. import animation, camera_moves, camera_path, logic
    a = scene.fresing.animations[MORE_MOVES_ANIM]
    moves = [b for b in a.blocks if b.kind == camera_moves.KIND]
    _check([b.mv_kind for b in moves] == ["FLY_OVER", "FOCUS_PULL", "FOLLOW"], "the film has not its three camera moves")
    cam = scene.camera
    _check(cam is not None and cam.get("fr_anim_camera"), "the animation has no Animation camera")
    lo, hi = logic.cached_bounds(scene)
    boom, part, far = (_ob(scene, n) for n in ("BOOM", "TROLLEY", "PEDESTAL"))

    def middle(ob):
        c = camera_path.corners_of(ob)
        return (c.min(axis=0) + c.max(axis=0)) / 2

    def look(b, n):
        f0, f1 = animation.frame_of(a, b.start), animation.frame_of(a, animation.block_end(b)) - 1
        for f in np.linspace(f0, f1, n):
            scene.frame_set(int(round(f)))
            yield np.array(cam.matrix_world)
    over = [m[2, 3] for m in look(moves[0], 5)]
    _check(min(over) > hi[2], "the Fly-over goes lower than the crane's top")
    places, mids = [], []
    for m in look(moves[2], 9):
        places.append(m[:3, 3])
        mids.append(middle(boom))
        v = np.linalg.inv(m) @ np.append(mids[-1], 1.0)
        _check(v[2] < 0 and np.hypot(v[0], v[1]) < 0.35 * -v[2], "the boom leaves the picture of the Follow")
    went, gone = (float(np.linalg.norm(np.diff(np.array(p), axis=0), axis=1).sum()) for p in (places, mids))
    _check(gone > 0.3 and went < 1.2 * gone, f"the camera goes {went:.1f} m along with the boom's {gone:.1f} m")
    _check(min(p[2] for p in places) > lo[2], "the Follow is under the floor")
    sharp = []
    for m in look(moves[1], 2):
        inv, d = np.linalg.inv(m), cam.data.dof
        _check(d.use_dof, "the Focus pull has no blur")
        sharp.append((d.focus_distance, *(-(inv @ np.append(middle(o), 1.0))[2] for o in (part, far))))
    (s0, n0, _f0), (s1, _n1, f1) = sharp
    _check(abs(s0 - n0) < 0.02 * n0 and abs(s1 - f1) < 0.02 * f1, "the Focus pull is not sharp on its two parts")

    def half():
        b = moves[2]
        scene.frame_set(int(round((animation.frame_of(a, b.start) + animation.frame_of(a, animation.block_end(b))) / 2)))
        return np.array(cam.matrix_world)
    kind = moves[2].cam_shake
    shaken = half()
    moves[2].cam_shake = "NONE"
    calm = half()
    moves[2].cam_shake = kind
    back = half()
    _check(float(np.abs(shaken - calm).max()) > 1e-4 and float(np.abs(back - shaken).max()) < 1e-5
           and not animation.is_stale(scene), "Shake did not go off and on at once")
    return f"over the crane at {min(over) - lo[2]:.1f} m, {went:.1f} m along with the boom's {gone:.1f} m, sharp at " \
           f"{s0:.1f} m and then at {s1:.1f} m"


CURVE_ANIM = "The camera flies a curve"

CURVE_LIFT = 0.25                         # the middle point "dragged" up by this share of the model's size


def camera_curve(scene, a):
    """Task 0528: the boom goes up while the camera flies a path through three points round the crane, looking at it,
    at an even speed; the middle point was then dragged up (as Edit in the view does: ``camera_path.move_point``).
    Also used by the PC check line camera.curve and the real-app test ui_test_camera_curve.py. Returns the step."""
    from mathutils import Vector

    from .. import camera_path
    _joint_step(a, "Boom", 0.0, PATH_END, math.radians(30), label="The boom goes up")
    fly = a.blocks.add()
    fly.kind, fly.start, fly.duration = "CAMERA", 0.0, PATH_END
    fly.camera_mode = "PATH"                       # (a new path step: even speed)
    fly.path_from_here, fly.cam_blend, fly.path_look = False, 0.0, "MODEL"
    fly.name = "The camera flies a curve round the crane"
    s = scene.fresing
    mn, mx = Vector(s.bounds_min), Vector(s.bounds_max)
    c, size = (mn + mx) / 2, max((mx - mn).length, 0.5)
    for d in ((1.0, -1.2, 0.5), (-0.2, -1.5, 0.6), (-1.3, -0.4, 0.7)):
        fly.path_points.add().co = c + Vector(d) * size
    camera_path.show_path(scene, fly)
    up = Vector(fly.path_points[1].co) + Vector((0.0, 0.0, CURVE_LIFT * size))
    camera_path.move_point(scene, fly, 1, tuple(up))
    a.blocks_index = len(a.blocks) - 1
    return fly


def _to_line(track, p) -> float:
    """How close the polyline ``track`` (N x 3) comes to point ``p`` (m)."""
    import numpy as np
    q = np.asarray(track, dtype=float)
    a, b = q[:-1], q[1:]
    ab = b - a
    t = np.clip(np.einsum("ij,ij->i", np.asarray(p) - a, ab) / np.maximum(np.einsum("ij,ij->i", ab, ab), 1e-12), 0, 1)
    return float(np.linalg.norm(a + ab * t[:, None] - np.asarray(p), axis=1).min())


def _check_camera_curve(scene):
    """The camera flies through the dragged point, the line in the view goes through it, the speed is even, and a
    second drag moves the built camera at once (no Build)."""
    from mathutils import Vector

    from .. import animation, camera_path
    from ...core import camera_path as P
    a = scene.fresing.animations.get(CURVE_ANIM) or animation.active(scene)
    fly = next(b for b in a.blocks if b.kind == "CAMERA" and b.camera_mode == "PATH")
    _check(scene.fresing.anim_baked == a.name, f"'{a.name}' is not built")
    _check(not fly.path_slow_start and not fly.path_slow_stop, "the path step has Slow start / Slow stop ticked")
    cam = scene.camera
    _check(cam is not None and cam.get("fr_anim_camera"), "the animation has no Animation camera")
    f_end = animation.frame_of(a, PATH_END)

    def track():
        out = []
        for f in range(1, f_end + 1):
            scene.frame_set(f)
            out.append(tuple(cam.matrix_world.translation))
        return out

    mid = Vector(fly.path_points[1].co)
    pos = track()
    miss = _to_line(pos, tuple(mid))
    line = [Vector(tuple(p.co)[:3]) for p in fly.path_obj.data.splines[0].points] if fly.path_obj else []
    on_line = min(((p - mid).length for p in line), default=1e9)
    path = P.Path([tuple(p.co) for p in fly.path_points])
    along = [path.locate(p) for p in pos]
    steps = [along[i + 1] - along[i] for i in range(len(along) - 1)]
    even = (max(steps) / max(min(steps), 1e-9) - 1.0) * 100
    _check(miss < 0.02, f"the camera passes {miss * 1000:.0f} mm from the dragged point")
    _check(on_line < 1e-4, f"the line in the view passes {on_line * 1000:.1f} mm from the dragged point")
    _check(even < 2.0, f"the speed along the path changes by {even:.1f} %")
    snap = camera_path.snapshot(fly)                 # a second drag, as Edit in the view makes it: no Build
    again = mid + Vector((0.0, 0.0, -0.5)) * (mid - Vector(fly.path_points[0].co)).length * 0.2
    camera_path.move_point(scene, fly, 1, tuple(again))
    built = scene.fresing.anim_baked == a.name and not scene.get(animation.STALE)
    miss2 = _to_line(track(), tuple(again))
    camera_path.restore(scene, fly, snap)
    _check(built, "dragging a point took the Build off")
    _check(miss2 < 0.02, f"after a drag the camera passes {miss2 * 1000:.0f} mm from the point (it did not follow)")
    return (f"through the dragged point within {miss * 1000:.1f} mm, line {on_line * 1000:.2f} mm, speed even within "
            f"{even:.2f} %; a second drag followed within {miss2 * 1000:.1f} mm without a Build")


def _check_camera(scene):
    """The camera's error numbers: the ride against the boom, the path's end and speed, the trolley in the middle."""
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector

    from .. import animation, camera_path
    a = scene.fresing.animations.get(CAMERA_ANIM) or animation.active(scene)
    boom = _ob(scene, "BOOM")
    fps = animation.fps_of(a)
    f_ride, f_end = animation.frame_of(a, RIDE_END), animation.frame_of(a, PATH_END)
    scene.frame_set(1)
    cam = scene.camera
    _check(cam is not None and cam.get("fr_anim_camera"), "the animation has no Animation camera")
    offset = boom.matrix_world.inverted() @ cam.matrix_world
    ride_mm = ride_deg = 0.0
    for f in range(1, f_ride + 1):
        scene.frame_set(f)
        want = boom.matrix_world @ offset
        ride_mm = max(ride_mm, (cam.matrix_world.translation - want.translation).length * 1000)
        ride_deg = max(ride_deg, camera_path.angle_between(cam.matrix_world, want))
    _check(ride_mm < 0.01 and ride_deg < 0.01,
           f"the riding camera is {ride_mm:.3f} mm / {ride_deg:.3f}° off the boom")
    fly = next(b for b in a.blocks if b.kind == "CAMERA" and b.camera_mode == "PATH")
    last = Vector(fly.path_points[len(fly.path_points) - 1].co)
    start_blend = f_ride + int(round(fly.cam_blend * fps))
    pos, middle = [], 0.0
    trolley = _ob(scene, "TROLLEY")
    for f in range(f_ride, f_end + 1):
        scene.frame_set(f)
        pos.append(cam.matrix_world.translation.copy())
        if f >= start_blend:
            uv = world_to_camera_view(scene, cam, camera_path._middle(trolley))
            middle = max(middle, abs(uv.x - 0.5), abs(uv.y - 0.5))
    end_mm = (pos[-1] - last).length * 1000
    from ...core import camera_path as P                   # speed measured along the path (a bend is no slow-down)
    path = P.Path([tuple(pos[0])] + [tuple(p.co) for p in fly.path_points])
    along = [path.locate(tuple(p)) for p in pos]
    steps = [along[i + 1] - along[i] for i in range(len(along) - 1)]
    even = (max(steps) / max(min(steps), 1e-9) - 1.0) * 100
    _check(end_mm < 0.01, f"the path ends {end_mm:.3f} mm from its last point")
    _check(even < 2.0, f"the speed along the path changes by {even:.1f} %")
    _check(middle < 0.01, f"the trolley is {middle * 100:.1f} % off the middle of the picture")
    return (f"ride {ride_mm:.4f} mm / {ride_deg:.4f}° off the boom; path end {end_mm:.4f} mm, speed even within "
            f"{even:.2f} %; trolley {middle * 100:.2f} % off the middle")


def _looks() -> list:
    from ...core import studio
    return list(studio.LOOKS)


def _check_looks(scene):
    import bpy
    for look in _looks():
        res = bpy.ops.fresing.light_look(look=look)
        _check(res == {"FINISHED"}, f"light look {look} returned {res}")
    from .. import states
    states.apply_shot(scene, "Light looks")
    return f"{len(_looks())} looks apply"


def _check_boom(scene):
    from .. import joints
    j = joints.find(scene, "Boom")
    _check(j is not None, "the joint 'Boom' is missing")
    end = scene.frame_end
    scene.frame_set(1)
    a = _tip(scene).copy()
    scene.frame_set(end)
    moved = (_tip(scene) - a).length
    _check(moved > 2.5, f"the boom's tip moved only {moved * 1000:.0f} mm")
    off = luff_eye_off(scene)
    _check(off < 0.05, f"the luffing cylinder's rod eye is {off:.2f} mm off its pin under the boom")
    from .. import joint_show                                # task 0502: the clicked joint's arrow and its label
    joint_show.show(scene, "joint", j.name)
    try:
        sh = joint_show._arrow()
        _check(sh is not None and (sh.lines or sh.light), "the boom's arrow draws nothing")
        _check(joint_show.label().startswith(f"{j.name} · ") or joint_show.style()["label"] == "NONE",
               f"the label reads {joint_show.label()!r}")
    finally:
        joint_show.clear()
    return f"tip moved {moved * 1000:.0f} mm, {end} frames; rod eye on its pin to {off:.3f} mm"


def luff_eye_off(scene) -> float:
    """How far (mm) the luffing cylinder's rod eye sits from the pin under the boom, square to the pin."""
    from mathutils import Vector
    _update()
    rod, pin = _ob(scene, "HYDRAULIC CYLINDER.ROD"), _ob(scene, "BOOM.LUFF.PIN")
    pr = pin.matrix_world @ Vector((0, LUFF_PIN_HALF, 0))
    axis = (pin.matrix_world.to_3x3() @ Vector((0, 1, 0))).normalized()
    eye = rod.matrix_world @ Vector(LUFF_ROD_EYE)     # the rod's own coordinates are the crane's (its assembly sits at 0)
    v = eye - pr
    return (v - axis * v.dot(axis)).length * 1000.0


def _check_stack(scene):
    from mathutils import Matrix, Vector

    from .. import joints
    jb, jt = joints.find(scene, "Boom"), joints.find(scene, "Trolley")
    _check(jb is not None and jt is not None, "the joints 'Boom' and 'Trolley' are missing")
    trolley = _ob(scene, "TROLLEY.ASM")
    scene.frame_set(1)
    cad = trolley.matrix_world.translation.copy()
    scene.frame_set(scene.frame_end)
    sign = 1 if joints.axis_world(jb)[1].y > 0 else -1
    pivot = Vector(CRANE_PIVOT)
    a, d = joints.get_value(jb), joints.get_value(jt)
    want = pivot + Matrix.Rotation(sign * a, 3, "Y") @ (cad - pivot + Vector((d, 0, 0)))
    err = (trolley.matrix_world.translation - want).length
    _check(abs(math.degrees(a) - 25) < 0.01 and abs(d - TROLLEY_RUN) < 1e-5,
           f"at the end the boom is at {math.degrees(a):.1f}° and the trolley at {d * 1000:.0f} mm")
    _check(err < 1e-3, f"the trolley is {err * 1000:.1f} mm off where boom + slide put it")
    return f"boom 25° + trolley {TROLLEY_RUN * 1000:.0f} mm"


def _check_explode(scene):
    from .. import joints
    n = len(joints.free_moves(scene))
    _check(n >= 3, f"the exploded view moved only {n} subassemblies")
    return f"{n} subassemblies moved"


XV_CRANE = "Crane taken apart"           # task 0480c: the crane set's exploded view (the trolley lifted by hand)

XV_LIFT = 0.4                             # m the trolley is lifted above where Explode puts it


def _check_xviews_crane(scene):
    from mathutils import Vector

    from .. import xviews
    _i, v = _xv_view(scene, XV_CRANE)
    _check(xviews.shown_now(scene), "the exploded view is not shown")
    n = xviews.STATS.get("show_pieces", 0)
    _check(n >= 10, f"the exploded view moved only {n} pieces")
    tro = _ob(scene, "TROLLEY.ASM")
    r = xviews.row_of(v, tro.get("fr_uid"))
    _check(r is not None, "the trolley's own move is missing")
    _update()
    want = xviews.world_at(tro, Vector(r.offset), 1.0).translation
    d = (tro.matrix_world.translation - want).length
    _check(d < 1e-5, f"the trolley stands {d * 1000:.2f} mm from where it was put")
    return f"{n} pieces, the trolley {Vector(r.offset).length * 1000:.0f} mm out ({v.kind})"


def _check_still(scene):
    _check(scene.camera is not None, "no camera")
    return f"camera '{scene.camera.name}'"


def _check_blur(scene):
    from .. import cameras
    cam = scene.camera
    _check(cam is not None and cam.data.dof.use_dof, "the background blur is off")
    _check(cameras.focus_marker(cam) is not None, "no marker for the sharp spot")
    return f"focus {cam.data.dof.focus_distance:.2f} m"


def _check_turntable(scene):
    cam = scene.camera
    _check(cam is not None, "no camera")
    scene.frame_set(1)
    a = cam.matrix_world.translation.copy()
    scene.frame_set(max(2, scene.frame_end // 2))
    moved = (cam.matrix_world.translation - a).length
    _check(moved > 1.5, f"the turntable camera moved only {moved * 1000:.0f} mm in half the video")
    return f"{scene.frame_end} frames"


def _check_finishing(scene):
    a = scene.fresing.animations.get("Finished video")
    _check(a is not None and a.fin_title_on and a.fin_end_on and a.fin_captions and a.fin_logo != "NONE",
           "title card, end card, captions or logo are off")
    from .. import video
    _check(video.captions_of(a, scene), "no captions")
    _check(bool(video._logo_path(scene.fresing)), "the brand kit's logo file is missing")
    s = scene.fresing
    was = s.wm_kind
    try:                                      # task 0176: the Fresing logo is there as a watermark choice
        s.wm_kind = "FRESING_LOGO"
        fin = video.finishing_for_still(scene, True)
    finally:
        s.wm_kind = was
    _check(bool(fin.wm_logo_file) and not fin.watermark, "the Fresing logo watermark file is missing")
    import os
    cards = [c for c in a.cards if c.enabled and os.path.isfile(bpy_abspath(c.path))]
    _check(len(cards) == 1, f"{len(cards)} picture cards, not 1")
    _check(a.music_on and os.path.isfile(bpy_abspath(a.music_file)), "no music under the video")
    return "title, end card, captions, logo, Fresing logo watermark, a picture card, music"


def bpy_abspath(path: str) -> str:
    import bpy
    return bpy.path.abspath(path)


def _labels_on(scene):
    scene.fresing.callouts_on = True


def _check_labels(scene):
    from .. import callouts
    s = scene.fresing
    n = sum(1 for c in s.callouts if callouts.usable(c))
    _check(n == 2 and s.callouts_on, f"{n} labels, labels {'on' if s.callouts_on else 'off'}")
    return "2 labels"


def _queue_jobs(scene):
    """The queue stop's Go (task 0450): a picture and a short video wait, as the stop says – the project itself opens
    with an empty queue, so a copy shown to a customer holds nothing nobody asked for."""
    from .. import queue
    own = [j for j in scene.fresing.queue if queue.is_own(scene, j)]     # task 0515: this project's jobs
    if not any(j.kind == "STILL" for j in own):
        queue.add_job(scene, "STILL", shot="Still picture", quality="draft")
    if not any(j.kind == "ANIMATION" for j in own):
        queue.add_job(scene, "ANIMATION", animation="Queue video", quality="draft")


def _check_queue(scene):
    from .. import queue
    s = scene.fresing
    kinds = sorted(j.kind for j in s.queue if queue.is_own(scene, j))     # task 0515: other projects' jobs may wait too
    _check(kinds == ["ANIMATION", "STILL"], f"the queue holds {kinds}, not a picture and a video")
    _check(all(j.project for j in s.queue), "a job of the queue does not name its project")
    others = len(s.queue) - len(kinds)
    return "a picture and a video waiting" + (f" (+ {others} of other projects)" if others else "")


def _check_start_later(scene):
    from .. import queue
    try:
        queue.schedule(scene, 3600)              # the same call as the Start later button; then cancelled again
        _check(queue.delay_pending() and queue.describe_delay().startswith("Starts in"),
               "Start later did not set a delayed start")
        text = queue.describe_delay()
    finally:
        queue.cancel_delay()
    _check(not queue.delay_pending(), "Cancel did not stop the delayed start")
    return text


def _check_render_pace(scene):
    """Task 0567: the graphics card while rendering – the Settings section draws, the video job takes Quiet (its row
    says so), the question offers the choices, When done reads; the user's own standard is never changed here."""
    import bpy

    from ...core import render_pace as RP
    from .. import queue, render_pace, ui_settings
    ui_settings.draw_general(ui_settings._Any(), bpy.context)          # the Settings page with its new section
    _check(render_pace.ui_values() is not None, "Settings > Graphics card while rendering has no values")
    rows = [r[0] for r in render_pace.question_rows("VIDEO")]
    _check("QUIET" in rows, f"the question before a video offers {rows}, no Quiet")
    film = next((j for j in scene.fresing.queue if queue.is_own(scene, j) and j.kind == "ANIMATION"), None)
    _check(film is not None, "no video waits in the queue")
    before = queue.job_pace(film)
    try:
        queue.set_pace(scene, {film.job_id}, render_pace.choice_value("QUIET"))
        words = queue.row_words(scene, film)
        _check(words.endswith(RP.tiny(render_pace.choice_value("QUIET"))), f"the video's row says '{words}'")
    finally:
        queue.set_pace(scene, {film.job_id}, before if before is not None else RP.job_value({}))
    _check(queue.when_done() in RP.WHEN_DONE, "When done has no value")
    return f"video job: {words}; standard: {RP.short(render_pace.standard())}"


def _check_render_server(scene):
    """Task 0878b: the Settings section draws; without a server set up the queue has no "Render on", with one it has. The
    user's own server and key are only looked at, never changed."""
    import bpy

    from .. import ops_server, server_link, ui_server, ui_settings
    ui_settings.draw_general(ui_settings._Any(), bpy.context)
    v = ops_server.fields()
    _check(v is not None, "Settings > Render server has no fields")
    _check(not v.key or v.key == ops_server.DOTS, "the key field gives back more than dots")
    _check(v.render_on == ("SERVER" if server_link.is_on() else "PC"), f"Render on says {v.render_on}")
    ui_server.draw_render_on(ui_settings._Any(), bpy.context, scene, False)
    return "a server is set up: Render on is there" if server_link.is_set_up() else "no server set up: the queue is as before"


def _check_schemes(scene):
    from .. import queue
    s = scene.fresing
    names = queue.schemes_to_queue(scene, "ALL")
    _check(len(names) >= 2, f"{len(names)} paint schemes: the tour needs two")
    looks = [(g.name, g.color, g.material) for g in s.groups]
    before = len(s.queue)
    try:
        jobs = queue.add_in_schemes(scene, "ANIMATION", names, animation="Queue video")
        got = [(j.kind, j.scheme) for j in s.queue[before:]]
        _check(len(jobs) == len(names) and got == [("ANIMATION", n) for n in names],
               f"the queue got {got}, not one video per scheme")
        _check(all(j.label.endswith(f"in {j.scheme}") for j in s.queue[before:]), "a job does not name its scheme")
    finally:
        queue.remove_jobs(scene, [j.job_id for j in s.queue[before:]])
    _check([(g.name, g.color, g.material) for g in s.groups] == looks, "queueing changed the project's colours")
    return f"{len(names)} videos: " + ", ".join(names)


def _quick_look_piece(scene):
    """The quick-look stop's Go (task 0513): only the piece 0.1 – 0.3 s of the queue's video."""
    a = scene.fresing.animations.get("Queue video")
    if a is not None:
        a.piece_on = True
        a.piece_from, a.piece_to = 0.1, 0.3


def _check_quick_look(scene):
    """Task 0513: the piece From – to in frames and words, its time first, the 4:5 size, and – with the app's window –
    the quick look itself: an MP4 of exactly the piece's frames, in seconds."""
    import time

    import bpy

    from ...core import estimate as E
    from ...core import presets
    from .. import animation, quick_look, queue
    a = scene.fresing.animations.get("Queue video")
    _check(a is not None, "the animation 'Queue video' is missing")
    if not a.piece_on:
        _quick_look_piece(scene)
    first, last = queue.piece_of(a)
    frames = animation.frame_of(a, animation.length_seconds(a))
    _check(first > 1 and last < frames and last >= first, f"the piece is frames {first} – {last} of {frames}")
    words = E.piece_words(a.piece_from, a.piece_to, int(a.fps), frames)
    _check(words.startswith("Renders 0.1 – 0.3 s"), f"the piece says {words!r}")
    size = presets.compute("upright", "hd")
    _check((size.width, size.height) == (1080, 1350), f"Upright 4:5 is {size.width} x {size.height}")
    note = f"{words}; 4:5 = 1080 x 1350"
    if bpy.app.background:
        return note + "; quick look: no window in this run"
    t0 = time.time()
    out = quick_look.make(bpy.context, a)
    took = time.time() - t0
    clip = bpy.data.movieclips.load(out["path"])
    try:
        n = clip.frame_duration
    finally:
        bpy.data.movieclips.remove(clip)
    _check(n == last - first + 1, f"the quick look has {n} frames, the piece {last - first + 1}")
    return note + f"; quick look {n} frames in {took:.1f} s"


def _finish_view_on(scene):
    """The finishing stop's Go (task 0514, V4): the labels on, the logo in a corner of 'Queue video', the camera view."""
    import os

    import bpy

    from .. import video
    s = scene.fresing
    s.callouts_on = True
    if not s.brand_logo:
        s.brand_logo = os.path.join(video.brand_dir(), "fresing-logo_full_colour_2400px.png")
    a = s.animations.get("Queue video")
    if a is not None:
        s.animations_index = list(s.animations).index(a)
        a.fin_logo = "BR"
    s.finish_in_view, s.finish_card_view = True, "NONE"
    for win in getattr(bpy.context.window_manager, "windows", ()):
        for area in win.screen.areas:
            if area.type == "VIEW_3D":
                area.spaces.active.region_3d.view_perspective = "CAMERA"
                area.tag_redraw()


def _check_finish_view(scene):
    """Task 0514 (V4): the camera view's finishing is the video's – the logo in its box, both labels, the title card."""
    from ...core import brand
    from .. import finish_view
    s = scene.fresing
    if s.finish_card_view != "NONE" or not s.finish_in_view:
        _finish_view_on(scene)
    pic = finish_view.picture(scene)
    _check(pic is not None, "nothing is drawn over the camera view")
    fin, _a = finish_view.finishing(scene)
    img = pic.of("image")
    _check(img and fin.logo_on, "no logo over the camera view")
    lw = finish_view.logo_size(fin.logo_file)
    box = brand.logo_box(fin.logo_corner, *pic.size, *lw, fin.logo_size)
    _check((img[0].x, img[0].y, img[0].w, img[0].h) == box, f"the logo is not where the video has it: {box}")
    texts = {t.text for t in pic.of("text")}
    _check({"Boom", "Trolley"} <= texts, f"the labels over the camera view: {sorted(texts)}")
    s.finish_card_view = "TITLE"
    try:
        title = finish_view.picture(scene)
    finally:
        s.finish_card_view = "NONE"
    return f"logo at {box[0]}, {box[1]}; {len(texts)} labels; title card {'shown' if title and title.items else 'off'}"


def _check_email_clip(scene):
    """Task 0514 (V5): the clip turns round the crane with the whole crane in the picture, and says its size."""
    from ...core import email_clip as EC
    from .. import email_clip
    info = email_clip.make(scene, EC.TURN)
    a = info["animation"]
    _check(info["fitted"] is not None and info["fitted"] <= 1.0001, f"the crane reaches {info['fitted']} of the picture")
    _check(a.fin_title_on and a.out_resolution == EC.RESOLUTION, "the clip has no title card or is not 960 x 540")
    _check(info["megabytes"] <= EC.LIMIT_MB, f"{info['megabytes']:.1f} MB")
    return f"fits at {info['fitted']:.2f}; {EC.size_words(info['seconds'])}"


def _back_to(scene, stop_id: str) -> None:
    """Put the stop's own scene back after a check that changed the weather or the camera: the stops of one set share
    the open project, so the next stop's Go must find it as the tour left it (task 0517)."""
    import bpy

    from .. import sales, states
    for ob in [o for o in scene.objects if o.get(sales.TAG)]:
        bpy.data.objects.remove(ob, do_unlink=True)
    states.apply_shot(scene, shot_name(find(stop_id)))


def _nothing_selected(scene):
    """The brochure picture frames the selected parts (task 1000c); this stop shows the whole crane, also after a stop that left a part
    selected (found by task 0879b: 'joint' leaves one)."""
    for ob in [o for o in scene.objects if o.select_get()]:
        ob.select_set(False)


def _check_brochure(scene):
    """Task 0517 (S4): Brochure picture sets the weather and a camera that shows the whole crane."""
    import bpy

    from .. import cameras, sales
    try:
        _check(bpy.ops.fresing.brochure(preset="MORNING_MIST") == {"FINISHED"}, "Brochure picture did not run")
        w = scene.fresing.weather
        _check(w.enabled and abs(w.hour - 8.0) < 1e-3, "the weather is not the morning mist")
        cam = scene.camera
        _check(cam is not None and cam.name == sales.CAMERA, "the brochure camera is not the scene's camera")
        fitted = cameras.reach(cam, cameras.aspect_of(scene), cameras._points(scene))
        _check(0.7 < fitted <= 1.0001, f"the crane reaches {fitted:.2f} of the picture")
    finally:
        _back_to(scene, "brochure")
    return f"Morning mist, the crane at {fitted:.2f} of the picture"


def _check_ral_scheme(scene):
    """Task 0517 (S5): a paint scheme from typed RAL numbers; the project's colours stay."""
    from ...core import sales as core
    from .. import sales
    s = scene.fresing
    paint = sales.paint_groups(scene)
    _check(paint, "no painted group")
    before = [g.color for g in s.groups]
    _check(core.ral_words("5015") == "RAL 5015 Sky blue", "5015 is not shown as Sky blue")
    sch = sales.scheme_from_ral(scene, "Customer RAL", {paint[0].name: "5015"})
    _check([g.color for g in s.groups] == before, "the project's colours changed")
    return f"'{sch.name}': {paint[0].name} RAL 5015 Sky blue; {len(s.schemes)} schemes"


def _check_each_weather(scene):
    """Task 0517 (V6): one picture per weather into the queue, the project's own weather unchanged (taken out again,
    so the queue stop still holds its two jobs)."""
    import json

    from .. import queue, sales
    s = scene.fresing
    was = (s.weather.enabled, s.background)
    jobs = sales.queue_weathers(scene, ["SUNRISE", "STORM", "NIGHT_SHIFT"])
    try:
        got = [json.loads(s.shots[j.shot].world)["weather"]["preset"] for j in jobs]
        _check(got == ["SUNRISE", "STORM", "NIGHT_SHIFT"], f"the pictures' weathers: {got}")
        _check((s.weather.enabled, s.background) == was, "the project's own weather changed")
    finally:
        queue.remove_jobs(scene, [j.job_id for j in jobs])
    return f"{len(jobs)} pictures, one per weather"


def _check_use_box(scene):
    """Task 0517 (V7): the box under Saved scenes lists everything Use sets."""
    from .. import sales, states
    s = scene.fresing
    keep = s.shots_index
    shot = states.save_shot(scene, "What Use sets")
    s.shots_index = keep if keep < len(s.shots) else s.shots_index
    lines = sales.use_lines(scene, shot)
    _check(any(x.startswith("Picture: ") for x in lines), f"no Picture line: {lines}")
    _check(any(x.startswith("Background, weather: ") for x in lines), f"no weather line: {lines}")
    _check("Colours / Pose / Visibility: as saved" in lines, f"no Colours / Pose / Visibility line: {lines}")
    return " · ".join(lines)


def _check_job_cards(scene):
    """Task 0517 (S7): the What's next card shows three jobs; each answers (the picture's one waits in the queue and
    is taken out again)."""
    import bpy

    from .. import queue
    from ..ops_sales import JOB_ORDER, JOBS
    s = scene.fresing
    _check(len(JOB_ORDER) == 3 and all(JOBS[j][0] for j in JOB_ORDER), "the job cards are not three")
    before = {j.job_id for j in s.queue}
    try:
        res = bpy.ops.fresing.job_card("EXEC_DEFAULT", job="PICTURE", light="CLEAR_NOON", when="LATER")
    finally:
        new = [j.job_id for j in s.queue if j.job_id not in before]
        queue.remove_jobs(scene, new)
        _back_to(scene, "jobcards")
    _check(res == {"FINISHED"} and len(new) == 1, f"'A picture in morning light' gave {res}, {len(new)} jobs")
    for ob in bpy.context.selected_objects:
        ob.select_set(False)
    res = bpy.ops.fresing.job_card("EXEC_DEFAULT", job="MOVE")
    _check(res == {"CANCELLED"}, "'Make a part move' ran with nothing selected")
    return "3 job cards; a picture queued; a part move asks for the part first"


def _check_shapes(scene):
    r = scene.render
    _check(r.resolution_y > r.resolution_x, f"the picture is {r.resolution_x} x {r.resolution_y}: not upright")
    return f"{r.resolution_x} x {r.resolution_y}"


stop("looks", LOOK, HUB_SET, "Light looks",
     "The Dark studio look: a dark background with rim lights. The other looks are one click each in 5 Scene & Render > Light look.",
     where="5 Scene & Render > Light look", check=_check_looks, since="0.2.47", order=300)


def _check_own_material(scene):
    """Task 0526: reads only – the app's materials never count as own, a made-up one does (made and removed here), and
    the button is there."""
    import bpy

    from .. import build, materials
    _check(hasattr(bpy.ops.fresing, "let_group_set"), "the button Let Sort parts set it is missing")
    own = [o.name for o in build.iter_parts(scene) if o.type == "MESH" and materials.own_material_of(o) is not None]
    _check(not own, f"parts of the test project have a material counted as their own: {own[:3]}")
    probe = bpy.data.materials.new("Tour own probe")
    try:
        _check(materials.is_own_material(probe), "a material made in Blender is not counted as own")
    finally:
        bpy.data.materials.remove(probe)
    return "no part of the tour's project has an own material; a made-up one counts as own"


stop("own_material", LOOK, HUB_SET, "Your own Blender material stays",
     "A part you gave a material of your own in Blender (not one of the app's looks) is left alone by Sort parts into "
     "groups: the line under the button says \"3 parts kept their own material\". Click such a part: its box in 3 Looks "
     "says \"Own material: Red_cast (made in Blender)\" with the button Let Sort parts set it, which gives the "
     "material up. The tour's own project has none, so here only the button is there.",
     where="3 Looks > Sort parts (the line under it); the part box (click a part)", since="0.2.390", shot="Tour view",
     check=_check_own_material, order=310)

stop("ralscheme", LOOK, HUB_SET, "Paint scheme from RAL numbers",
     "3 Looks > Paint schemes & templates, New scheme from RAL numbers…: one field per painted group; type 5015 and "
     "'Sky blue' shows beside it. Save: the scheme 'Customer RAL' is in the list (and in 7 Render queue > Every paint "
     "scheme); the crane keeps its own colours until you click Use scheme.",
     where=places.where("schemes"), check=_check_ral_scheme, since="0.2.443", order=360)

stop("usebox", LOOK, HUB_SET, "What Use sets",
     "5 Scene & Render > Saved scenes, the scene 'What Use sets' selected: the box under the list starts 'Use sets:' "
     "and lists the picture (size, quality), the background and weather, and 'Colours / Pose / Visibility: as saved'.",
     where=places.where("shots"), check=_check_use_box, since="0.2.443", order=370)

stop("joint", MOTION, HUB_SET, "Joint: the boom turns",
     "The boom turns up 35° about its pin and stops smoothly; everything on the boom goes with it. The luffing "
     "cylinder under it follows: its rod slides out and its eye stays on the pin under the boom. Click Boom in 4 "
     "Motion > Joints: a curved yellow arrow round the pin with a dark edge, a see-through wedge for its range, a line "
     "at the angle now and the label \"Boom · …°\" beside it; where the column is in front, the arrow is fainter. "
     "The boom's parts are tinted with their edges round them, the edges fainter behind the column, and the label "
     "\"Boom · … parts\" sits at the top of the view; Esc clears it. Fresing > Settings… > Colours > Joint arrows: "
     "switch Rotate joint to Solid curved arrow; Show a row's parts: Joints → Rest faded.",
     where="4 Motion > Joints; 6 Animation; Fresing > Settings… > Colours > Joint arrows", animation="Boom up",
     play=True, select=("BOOM",), check=_check_boom, auto="clip", since="0.2.47", changed="0.2.404", order=380)

stop("stack", MOTION, HUB_SET, "Stacked joints: boom + trolley",
     "The boom turns up while the trolley slides out along it: the two moves add up, the trolley stays on the "
     "boom.", where="4 Motion > Joints (the trolley's joint rides on the boom)", animation="Boom and trolley",
     play=True, select=("TROLLEY",), check=_check_stack, auto="clip", since="0.2.47", changed="0.2.224", order=390)

stop("fade", MOTION, HUB_SET, "Fade, X-ray and trail",
     "The boom turns up while the trolley runs out along it; meanwhile the cover fades into a light-blue X-ray "
     "(see-through, glowing edges) and a green line draws the path of the trolley's centre behind it. Look in "
     "rendered view: the solid view shows no see-through.", where="6 Animation (Fade out step), 6 Animation > Trail "
     "lines, 3 Looks > X-ray look", since="0.2.59", animation=FADE_ANIM, at=1.0, play=True, check=_check_fade,
     auto="clip", order=400)

stop("camera", MOTION, HUB_SET, "Camera rides and flies",
     "The boom turns up while the trolley runs out. For two seconds the camera rides on the boom: the boom stays put "
     "in the picture while the base turns away below it. Then the camera flies round the crane on a smooth path, "
     "keeping the trolley in the middle of the picture. The thin line in the view is the path (never in renders).",
     where="6 Animation (Camera step: Ride along, Fly a path, Watch part)", since="0.2.62", animation=CAMERA_ANIM,
     play=True, check=_check_camera, auto="clip", order=410)

stop("ride_whole", MOTION, HUB_SET, "The camera rides the whole lift",
     "The boom goes up for 3 seconds and the camera rides on it all the way: the boom stays put in the picture while "
     "the base turns away below it, to the last frame. In 6 Animation the camera step says Starts 'With above' and "
     "Lasts 'To the end' – its times are greyed: they follow the lift by themselves.",
     where="6 Animation (a step's Starts / Lasts)", since="0.2.375", animation=RIDE_WHOLE_ANIM, play=True,
     check=_check_ride_whole, auto="clip", order=420)

stop("real_speed", MOTION, HUB_SET, "Steps as fast as the machine",
     "The boom goes up as fast as this crane can – it speeds up evenly, keeps its speed and slows down evenly –, and the "
     "trolley runs out at its own speed. In 6 Animation both steps say Lasts 'At real speed' and Motion 'Machine'; the "
     "line under them names the seconds and the joint. While the trolley still runs, the boom goes back in half a second: "
     "that step says, in amber, 'Faster than real'. The speeds are in 4 Motion > Joints: Real speed.",
     where="6 Animation (a step's Lasts / Motion), 4 Motion > Joints (Real speed)", since="0.2.684", animation=REAL_ANIM,
     play=True, check=_check_real_speed, auto="clip", order=425)

stop("step_bars", MOTION, HUB_SET, "Steps as bars on the time line",
     "The boom goes up, then the trolley runs out. On the time line under the 3D view each step is a bar: 'The boom "
     "goes up' from 0 to 2 s (in the app colour: the selected step), 'The trolley runs out' after it, grey, in the same "
     "row. Try it: drag the boom's bar to the right – the trolley's bar follows (it starts after the one above) and "
     "the animation is built again at once; drag a bar's right end to make it last longer; drag the small light "
     "handle at a bar's left end to play only that step under the mouse. Ctrl+Z puts a move back.",
     where="the time line (6 Animation > Steps on the time line, Drawn as: Moves)", since="0.2.401", animation=BARS_ANIM,
     play=True, setup=_as_moves, check=_check_step_bars, auto="clip", order=430)

stop("key_bars", MOTION, HUB_SET, "Drag a pose on the time line",
     "The boom goes up, the trolley runs out, then both go back. On the time line each saved pose is a key with its name "
     "at the moment the crane is there; the bar before it is the move to it. Try it: drag the key 'Reached out' to "
     "the right – the move to it gets longer, the way back shorter, and the words beside the mouse say the time. It "
     "lands on half seconds (Shift: free) and stops at its neighbours. Ctrl + drag puts the same pose there once "
     "more; X with the mouse over a key takes it away; Ctrl+Z puts it back. Moves / States at the right end of the time "
     "line's header changes the drawing.",
     where="the time line (6 Animation > Steps on the time line, Drawn as: States)", since="0.2.660", animation=KEYS_ANIM,
     play=True, setup=_as_states, check=_check_key_bars, auto="clip", order=435)

stop("add_list", MOTION, HUB_SET, "A film from plain clicks",
     "The boom goes up, the trolley runs out, both go back, while the camera flies to another place. Every one of the six "
     "was one click in Add to the animation in the left panel, no number was typed. Try it: open Add to the animation, "
     "click in the frame numbers of the time line at 9 seconds (frame 226), then click the pose Lifted in the list – it "
     "stands on the time line at 9 s and the film is built again at once; Ctrl+Z takes it off. A right click on the time "
     "line, Add here, puts it at the mouse. Behind the end of the film there is free room for what comes next.",
     where="the left panel > Add to the animation; Add in the time line's header", since="0.2.671", animation=CLICK_ANIM,
     play=True, setup=_as_states, check=_check_clicked, auto="clip", order=437)

stop("film_things", MOTION, HUB_SET, "A film from saved scenes",
     "Two clicks: the saved scene 'Arm up, trolley taken off' arrives whole at 3 seconds – the boom goes up, the camera flies "
     "to its place, and there the trolley is gone; 'Everything shown' brings it back at 5 seconds. Try it: open Add to the "
     "animation in the left panel, then Cards and music, and click Title card – with the time line pulled taller, it stands "
     "there as a bar before 0 s, in a row under the keys. Picture cards, music and labels stand there too: drag "
     "one, or press X over it to switch it off.",
     where="the left panel > Add to the animation: Saved scenes, Visibility sets, Labels, Cards and music", since="0.2.681",
     animation=SCENES_ANIM, play=True, setup=_as_states, check=_check_from_scenes, auto="clip", order=438)

stop("add_drag", MOTION, HUB_SET, "Drag a pose onto the time line",
     "The film from plain clicks once more: a row of the list can also be dragged to its moment. Try it: open "
     "Add to the animation in the left panel, press the pose Lifted, hold the button and pull it down onto the time line. A "
     "see-through bar shows where it lands and how the moves beside it change, the words beside the mouse say the time. Let "
     "go at 9 seconds: it stands there and the film is built again. It lands on half seconds (Shift: any frame); on a key "
     "it takes that key's place. Esc, or letting go anywhere else, changes nothing; Ctrl+Z takes it off. Is the time line too "
     "low to see it? More rows in its header makes it high enough for a row per track; Fewer rows puts its height back.",
     where="the left panel > Add to the animation, down to the time line", since="0.2.688", animation=CLICK_ANIM,
     play=True, setup=_as_states, check=_check_dragged, auto="clip", order=439)

stop("hand_key", MOTION, HUB_SET, "Your own key with I",
     f"The boom goes up to 30°, but at frame {HAND_FRAME} it dips back to {HAND_ANGLE:g}° and then goes on – smoothly, no "
     "jump: a key of your own. In 4 Motion > Joints pick Boom: Key sets one at the playhead with the value you dragged "
     "(or I over the value), × takes it away, and Show its keys opens the Graph Editor on the boom's curve (Esc goes "
     "back). Build & play keeps your key on top of the steps' keys.",
     where="4 Motion > Joints (Key, Show its keys)", since="0.2.385", animation=HAND_ANIM, play=True,
     select=("BOOM",), check=_check_hand_key, auto="clip", order=440)

stop("camera_curve", MOTION, HUB_SET, "The camera flies a curve",
     "The boom goes up while the camera flies round the crane at an even speed, looking at it. The thin line in the "
     "view is the path: its middle point was dragged up, and the camera flies through it. Try it: in 6 Animation "
     "pick the step 'The camera flies a curve round the crane' and click Edit in the view – white dots show the "
     "path's points. Drag one: the line and the camera follow at once (look through the camera, or play). Click on "
     "the line to add a point, X over a dot to remove it, Enter when done, Esc to put it back.",
     where="6 Animation (Camera step: Fly a path > Edit in the view)", since="0.2.388", animation=CURVE_ANIM,
     play=True, check=_check_camera_curve, auto="clip", order=450)

stop("camera_moves", MOTION, HUB_SET, "Three ready-made camera moves",
     "The boom goes up while the camera makes three moves you can pick by name: it pushes in on the trolley, goes round "
     "the crane, then rises over it. Each fits itself to the machine. Try it: in 6 Animation pick the step 'Orbit: the "
     "camera goes round' and drag Height or Distance – the camera follows at once, without a new Build. Ready-made on top of "
     "the step's box shows all of them as pictures; + > Camera moves adds one at the playhead, and a right-click on a part "
     "has Fly around this, Push in to this and Follow this.", where="6 Animation (Ready-made move step)", since="0.2.664",
     animation=MOVES_ANIM, play=True, check=_check_camera_moves, auto="clip", order=455, changed="0.2.695")

stop("camera_more_moves", MOTION, HUB_SET, "Fly over, focus pull, follow",
     "The camera flies over the crane from end to end. Then the trolley is sharp first and the pedestal after it: the "
     "blur shows in a render, or with Rendered in the view. At last it goes along with the boom while that goes up, a little "
     "late, as if somebody holds it. Try it: pick 'Follow: along with the boom, hand-held' in 6 Animation and "
     "drag Lag, Strength or Shake speed: the camera follows at once. Shake is on every camera step.",
     where="6 Animation (Ready-made move step, Shake)", since="0.2.695", animation=MORE_MOVES_ANIM, play=True,
     check=_check_more_moves, auto="clip", order=456)

stop("lead_motions", MOTION, HUB_SET, "Lead motions: a slider each",
     "The crane shows every function: 'Boom up and out' (the boom goes up, then the trolley runs out), 'Boom up' and "
     "'Trolley out', each out and back, its name as a caption. Then click Lead motions on the top bar (right of the "
     "Fresing menu): one slider per function. Drag 'Boom up and out' – the boom goes up first, the trolley follows; "
     "▶ plays it, ▶ again plays it back; Back to start puts all at 0 %.", where="Top bar > Lead motions; 6 Animation "
     "(Lead motion step)", since="0.2.236", changed="0.2.512", animation=LEAD_ANIM, play=True, check=_check_lead, auto="clip", order=460)

stop("review", MOTION, HUB_SET, "Review the motions",
     "In the left panel open Review: every motion of the crane, from the base outwards. Click Boom: its parts light up, "
     "its row in 4 Motion is picked and its card opens over the model. Press Test move – the boom goes through its "
     "whole motion and back. Click 'highest angle', type 20 and press Enter: the value is tried, Reset puts it back. "
     "Checked – next marks the boom and opens the next motion; change the boom's limit in 4 Motion > Joints and the "
     "mark falls off and says why.",
     where="Left panel > Review; the card over the 3D view", since="0.2.631", shot="Tour view", check=_check_review,
     order=462)

stop("film_notes", MOTION, HUB_SET, "Notes on the film",
     "Press N while the boom rises. Write ‘Too fast here’ and click Keep note. In Review > Film click the step "
     "under the note. The time line returns to this moment and the step opens on the right.",
     where="Left panel > Review > Film", since="0.2.759", animation="Boom up", at=0.5, play=True, select=("BOOM",),
     check=_check_film_notes, order=464)

stop("film_remarks", MOTION, HUB_SET, "Look through my film",
     "Save a practice copy. In Review > Film, click Look through my film. Open End cut short to see where "
     "the boom stops. Increase Hold at end if you want time to see the last pose.",
     where="Left panel > Review > Film", since="0.2.759", animation="Boom up", at=0.5, play=True, select=("BOOM",),
     check=_check_film_remarks, order=464.5)

stop("colleague_notes", MOTION, HUB_SET, "A colleague’s notes",
     "Save the film. In Review > Film click For a colleague or client… and check what the page includes. "
     "Part names start off. On the page pause at the boom, draw an arrow and save the notes.",
     where="Left panel > Review > Film", since="next", animation="Boom up", at=0.5, play=True, select=("BOOM",),
     check=_check_colleague_notes, order=464.75)
stop("film_ai", MOTION, HUB_SET, "Ask my AI to look",
     "Save the practice crane. In Review > Film, open Ask my AI to look and click Prepare question. "
     "Read the size and the list. End request clears the question without sharing it.",
     where="Left panel > Review > Film", since="next", animation="Boom up", at=0.5, play=True, select=("BOOM",),
     check=_check_film_ai, order=464.6)

stop("proposals", MOTION, HUB_SET, "Proposed changes on cards",
     "In the left panel open Review > Changes and look at Proposed: three changes wait, and nothing is changed yet. "
     "Click 'Hide COVER': the cover lights up and the card over the model says what would change. Press Accept – the "
     "cover goes, and Ctrl+Z brings it and the card back. Skip leaves the crane as it is; Accept all takes the rest one "
     "by one.", where="Left panel > Review > Changes > Proposed; the card over the 3D view", since="0.2.636", shot="Tour view",
     setup=_proposals_show, check=_check_proposals, order=463)

def _show_changes(scene):
    import bpy
    from .. import panels, review_proposals as P, ui_review_changes as tab
    run = P.example(scene, limit=1.8)
    card = P.waiting(run)[-1]
    P.accept(scene, card["id"])
    panels.set_open("FRESING_PT_review", True)
    bpy.ops.fresing.review_changes()
    i = next(i for i, group in enumerate(tab.S["groups"]) if group[2][0]["run"] == run)
    bpy.ops.fresing.review_changes(action="group", key=str(i))
    bpy.ops.fresing.review_changes(action="detail", key=card["records"][0]["id"])


def _check_changes(scene):
    from .. import ui_review_changes as tab
    _check(scene.fresing.joints["Trolley"].slide_max >= TROLLEY_RUN, "The new limit cuts the tour movement short")
    item = tab.S["items"][tab.S["detail"]]
    _check(item["status"] == "stands" and abs(item["now"] - 1.8) < 1e-6,
           "The change list did not find the trolley's new limit")
    return "The trolley's limit is 1800 mm. Two other cards wait"


stop("review_changes", MOTION, HUB_SET, "Take back a change",
     "In Review > Changes the app has set the trolley's limit to 1800 mm. Click Before, then Back to now. "
     "Press Take back and read what will change. Confirm, then Put back to return to 1800 mm.",
     where="Left panel > Review > Changes", since="0.2.759", shot="Tour view",
     setup=_show_changes, check=_check_changes, order=464.5)

stop("lead_bars", MOTION, HUB_SET, "Lead motions: bars on the slider",
     "'Set up' is a lead motion made of lead motions: it runs 'Boom up', then 'Trolley out', one after another at each "
     "one's own pace. Open Lead motions on the top bar > Edit lead motions… and pick 'Set up': its two bars are in the "
     "strip at the bottom of the window, end to end. Drag a bar or its ends, drag the ruler – the crane follows; the "
     "line under the buttons says 'No warnings'.", where="Top bar > Lead motions > Edit lead motions…",
     since="0.2.478", check=_check_lead_bars, order=465)

stop("explode", MOTION, HUB_SET, "Exploded view",
     "A scene saved with the crane's subassemblies pulled apart outwards (the older Explode: moves of a pose); "
     "Reset pose puts them back. In 4 Motion > Poses & exploded views, Exploded views… opens the window, and a pose "
     "saved like this becomes a view with Make an exploded view from this pose.",
     where="4 Motion > Poses & exploded views", check=_check_explode, since="0.2.47", changed="0.2.380", order=470)

stop("exploded_views", MOTION, HUB_SET, "Exploded views window",
     "The crane taken apart by assembly level: the base stays, the boom, the column and the trolley move out, and the "
     "trolley's wheels and the pins come off inside their sub-assemblies. The trolley stands 400 mm higher than "
     "Explode put it – moved by hand. Open Fresing > Exploded views…: the view 'Crane taken apart' in the list; click "
     "a wheel in the 3D view: the whole trolley turns green and its row shows in the window; Drag in the view moves it.",
     where="Fresing > Exploded views…", setup=_xv_show(XV_CRANE), check=_check_xviews_crane, since="0.2.380", order=480)

stop("still", OUT, HUB_SET, "Still picture",
     "The crane in the Product studio look from the stop's camera. Render picture (F12) makes it in full quality.",
     where="5 Scene & Render > Image size & render", check=_check_still, since="0.2.47", changed="0.2.370", order=1310)

stop("blur", OUT, HUB_SET, "Camera views and blur",
     "A long lens close on the crane; the trolley is sharp, the background softly blurred (in the camera view and "
     "the rendered picture).", where="5 Scene & Render > Camera", check=_check_blur, since="0.2.47", order=1320)

stop("turntable", OUT, HUB_SET, "Turntable video",
     "The camera goes once round the crane in 4 seconds, at the same height.", where="5 Scene & Render > "
     "Turntable video", animation="Turntable", play=True, check=_check_turntable, auto="clip", since="0.2.47",
     order=1330)

stop("finishing", OUT, HUB_SET, "Finished video: cards, captions",
     "The animation 'Finished video' has a title card, an end card, a caption 'The boom goes up', the brand kit's "
     "logo, the logo as a picture card in a corner and a soft chord as music (no watermark: Watermark says off). They "
     "are put on in the rendered MP4 video: render it with the queue (Render queue stop).",
     where=f"{places.where('finishing')}; {places.where('brand')}; {places.where('cards')}; {places.where('music')}",
     animation="Finished video", check=_check_finishing, since="0.2.47", changed="0.2.370", order=1340)

stop("labels", OUT, HUB_SET, "Labels with lines",
     "Two labels, 'Boom' and 'Trolley', with lines to their parts. Labels are drawn in rendered pictures and "
     "videos: press Render picture to see them.", where=places.where("labels"), check=_check_labels,
     setup=_labels_on, since="0.2.47", changed="0.2.152", order=1350)

stop("queue", OUT, HUB_SET, "Render queue: picture + video",
     "7 Render queue holds a picture and a short video, both waiting. Start queue renders them in the background "
     "while you keep working; the finished files open from the list. It is one queue for the whole PC: jobs you "
     "added in other projects wait in the same list, each row named after its project. Stop now stops only the job that "
     "renders: its row gets a round arrow, Render again, and Start queue leaves it out until you press it.",
     where="7 Render queue", check=_check_queue, setup=_queue_jobs, since="0.2.47", changed="0.2.670", order=1360)

stop("startlater", OUT, HUB_SET, "Render queue: start later",
     "Under the queue's list, Start later with 'In …' (hours and minutes) or 'At …' (a clock time). Click it: the panel "
     "shows 'Starts in … - at …' with Start now and Cancel. Click Cancel. Opening another project keeps a later start; "
     "closing the app with Ctrl+Q or File > Quit asks whether to keep it.",
     where="7 Render queue > Start later", check=_check_start_later, setup=_queue_jobs, since="0.2.49", changed="0.2.378",
     order=1370)

stop("render_pace", OUT, HUB_SET, "Graphics card while rendering",
     "Fresing > Settings > General, at the bottom: Graphics card while rendering – Load, Max temperature, Quiet hours "
     "(e.g. 22:00 – 07:00) with their own Load and Max temperature, and When the queue is done. In 7 Render queue the "
     "video's box says 'Graphics card: …' with Change (pick Quiet: the box says 'Graphics card: 60 % · 70 °C' – your "
     "quiet hours' values – and the row ends in '60 %'), and under the list "
     "When done: Nothing, Sleep or Shut down. A long render's question offers the same choices with their times.",
     where="Fresing > Settings > General; 7 Render queue (a job's Change, When done)", shot="Render queue: start later",
     check=_check_render_pace, setup=_queue_jobs, since="0.2.435", order=1380)

stop("renderserver", OUT, HUB_SET, "Render on a server of your own",
     "Fresing > Settings > General, near the bottom: Render server with Address, Key and Test the connection. Without a server "
     "it says 'None: everything renders on this PC' and 7 Render queue is as before. With one set up the queue has a row "
     "'Render on: This PC / The server'; pick The server and a line says how much goes there and when it is deleted "
     "there. Leave it on This PC to go on with the tour.",
     where="Fresing > Settings > General (Render server); 7 Render queue (Render on)",
     shot="Render queue: start later", check=_check_render_server,
     setup=_queue_jobs, since="0.2.689", order=1385)

stop("schemes", OUT, HUB_SET, "Render queue: every paint scheme",
     "7 Render queue > Every paint scheme lists the schemes 'Factory colours' and 'Blue', both ticked. Animation "
     "queues the selected animation once per ticked scheme (files named after the scheme); Current view does the same "
     "for a picture. Your own colours stay as they are.",
     where="7 Render queue > Every paint scheme", check=_check_schemes, since="0.2.60", order=1390)

stop("shapes", OUT, HUB_SET, "Upright 9:16 and square 1:1",
     "The camera frame is upright (9:16, for phones). Switch Shape to 1:1 to see the square frame; Format also has "
     "Upright 4:5 (LinkedIn, Instagram), 1080 x 1350.",
     where="5 Scene & Render > Image size & render (Shape)", check=_check_shapes, since="0.2.47", changed="0.2.371",
     order=1400)

stop("quicklook", OUT, HUB_SET, "Quick look and a piece of film",
     "Make > Animation, the animation 'Queue video': 'Only a piece of the film' is on, From 0.1 s To 0.3 s, and the line "
     "under them says 'Renders 0.1 – 0.3 s' and how many frames. Press Quick look (MP4, …; the two buttons under it pick Solid or Material preview): an MP4 of only that piece, "
     "drawn as the 3D view draws it, is in the Renders folder a little later (Open beside the button plays it). Meanwhile "
     "the row says 'Quick look 3 of 6, about 5 s left' and Cancel (or Esc) stops it. "
     "Render animation says 'about … on this PC' when it starts.",
     where="Make > Animation", animation="Queue video", setup=_quick_look_piece, check=_check_quick_look,
     since="0.2.371", order=1410)

stop("finishview", OUT, HUB_SET, "Labels and logo in camera view",
     "The 3D view looks through the camera and shows the labels 'Boom' and 'Trolley' and the Fresing logo in the bottom "
     "right corner, where and how big the finished video has them. In 6 Animation > Finishing, 'Show in the camera "
     "view': pick Title card to see the title card over the view, Film to go back.",
     where=places.where("finishing"), setup=_finish_view_on, check=_check_finish_view, since="0.2.384", order=1420)

stop("emailclip", OUT, HUB_SET, "Short clip for e-mail",
     "Make > Animation, Short clip for e-mail: it asks 'Turn round the model' or 'Start of my film'. The animation "
     "'E-mail clip' (6 Animation) turns once round the crane in 5 s with the whole crane in the picture, between a title "
     "card and an end card; the message says how many MB it will be (about 4).",
     where="Make > Animation", check=_check_email_clip, since="0.2.384", order=1430)

stop("brochure", OUT, HUB_SET, "Brochure picture",
     "5 Scene & Render, under Light look: four Brochure picture buttons. Morning mist is pressed: a soft early light "
     "through a thin mist, and the camera 'Brochure camera' shows the whole crane from the front left, a little low. "
     "Make > Picture (or F12) renders it.", where=places.where("scene"), check=_check_brochure, setup=_nothing_selected,
     since="0.2.443", order=1440)

stop("eachweather", OUT, HUB_SET, "A picture in each weather",
     "5 Scene & Render > Weather & time, Queue a picture in each weather…: tick the weathers, Queue: one picture each "
     "goes into 7 Render queue (named 'Queue weather Storm' …). The crane's own weather stays as it is.",
     where=places.where("weather"), check=_check_each_weather, since="0.2.443", order=1450)

stop("jobcards", OUT, HUB_SET, "Job cards in What's next",
     "The What's next card (left panel) ends with 'Or a ready job': A picture in morning light, A short turntable "
     "video, Make a part move. Each opens a small window with one or two questions, then does the whole job.",
     where="Left panel > What's next", check=_check_job_cards, since="0.2.443", order=1460)


def _check_web3d(scene):
    """Web 3D model (task 0099): export the crane next to the tour (512 px, quick) and read the file back."""
    import tempfile

    from ...core import web3d as core
    from .. import web3d
    folder, version = tour_of_file(scene)
    out_dir = files_dir(folder, version) if folder else tempfile.mkdtemp(prefix="fr_tour_web3d_")
    os.makedirs(out_dir, exist_ok=True)
    scene.fresing.web3d.texture_size = "512"
    from .. import web3d_film                             # task 0252: the built camera animation gives the page a Film
    film = web3d_film.camera(scene) is not None
    _check(web3d.include_animation(scene) == film,       # task 0516 (S3): Animation ticks itself when the camera moves
           "Animation did not tick itself (the built animation's camera moves)")
    out = web3d.export(scene, os.path.join(out_dir, "Crane web 3D.glb"), size=512,
                       animation=web3d.include_animation(scene), light="LIVE")
    with open(out["path"], "rb") as fh:
        data = fh.read()
    bad = core.problems(data)
    _check(not bad, f"the file is not valid glTF: {bad[:1]}")
    info = core.summary(data)
    _check(info["parts"] == out["parts"] > 0, f"{info['parts']} parts in the file, {out['parts']} shown")
    _check(os.path.exists(out["html"]), "the viewer page was not written")
    w = scene.fresing.web3d                              # task 0165: Marine detail starts at Normal (the crane has no marine look)
    _check(w.marine_detail == "NORMAL" and web3d.marine_estimate(scene) is None, "Marine detail is not Normal")
    _check(info["names"][1:3] == ["Part 1", "Part 2"], "the part names are not hidden")
    from ...core import web3d_env as env                 # task 0134: the player is in the page, with the saved views
    with open(out["html"], encoding="utf-8") as fh:
        text = fh.read()
    st = env.page_settings(text)
    _check(env.page_glb(text) == data, "the page does not hold the model (it must be one file)")   # task 0516 (S2)
    _check(out.get("send") == out["html"], "the page is not the one file to send")
    _check(st.get("plain") and isinstance(st.get("views"), list), "the page has no player settings or no views")
    _check(film and len(st.get("films") or []) == 1, "the page has no Film (the camera animation is built)")
    lead = st.get("lead") or {}                         # task 0310: the crane's lead motions as sliders
    want = [lm.name for lm in scene.fresing.lead_motions]
    views = [v.name for v in scene.fresing.exploded_views]  # task 0480g: the exploded views as sliders after them
    _check([m["name"] for m in lead.get("motions", [])] == want + views,
           f"the page's Motions are {[m['name'] for m in lead.get('motions', [])]}, not {want + views}")
    _check(len(lead.get("joints", [])) == 2 + len(views), "the page has no clip for the boom and the trolley")
    from ...core import web3d_faces as wf                # task 0135: the faces for measuring (the boom pin Ø100)
    faces = wf.read(data)
    _check(faces and out.get("face_bytes", 0) > 0, "the file has no faces for measuring")
    edges = wf.read_edges(data)                         # task 0219: the straight and round edges
    _check(sum(len(e) for e in edges.values()) > 0, "the file has no edges for measuring")
    _check("fr_tools" in open(out["html"], encoding="utf-8").read() or "partTools" in
           open(out["html"], encoding="utf-8").read(), "the page has no part tools")
    return (f"{out['text']}; the page: {os.path.basename(out['html'])} (Open page in the panel); "
            f"{len(st['views'])} saved views; Film {out.get('film_keys', 0)} of {out.get('film_frames', 0)} frames; "
            f"Motions: {len(lead['motions'])} sliders; "
            f"faces for measuring in {len(faces)} meshes, "
            f"{sum(len(e) for e in edges.values())} edges")


def _check_web3d_light(scene):
    """Web 3D model with baked light (task 0107): the crane with Soft light baked, sun live (Draft, few samples, so
    the tour stays quick), read back: every shown part carries its own baked light."""
    import tempfile

    from ...core import web3d as core
    from ...core import web3d_env as env
    from .. import web3d
    folder, version = tour_of_file(scene)
    out_dir = files_dir(folder, version) if folder else tempfile.mkdtemp(prefix="fr_tour_web3d_light_")
    os.makedirs(out_dir, exist_ok=True)
    w = scene.fresing.web3d
    w.light, w.light_quality = "SOFT", "DRAFT"
    out = web3d.export(scene, os.path.join(out_dir, "Crane baked light web 3D.glb"), size=512, light="SOFT",
                       light_quality="DRAFT", light_samples=8)
    with open(out["path"], "rb") as fh:
        data = fh.read()
    bad = core.problems(data)
    _check(not bad, f"the file is not valid glTF: {bad[:1]}")
    doc, _bin = core.read_glb(data)
    lit = sum(1 for m in doc["meshes"] for p in m["primitives"][:1]
              if "TEXCOORD_1" in p["attributes"] or "_FR_LIGHT" in p["attributes"])
    _check(lit >= out["parts"] > 0, f"{lit} parts carry baked light, {out['parts']} are shown")
    with open(out["html"], encoding="utf-8") as fh:
        st = env.page_settings(fh.read())
    _check((st.get("light") or {}).get("light") == "SOFT", "the page does not use the baked light")
    return f"{out['text']} (Open page in the panel)"


def _check_demo(scene):
    """The demo project (task 0077): never made inside the tour (it takes minutes); read its summary if it is there."""
    from ... import __version__
    from .. import demo
    folder = demo.default_folder()
    if not demo.exists(folder, __version__):
        return "No demo project for this version yet: Help > Make demo project first"
    info = demo.read_summary(folder, __version__)
    _check(info.get("joints", 0) >= demo.MIN_JOINTS,
           f"the demo project has {info.get('joints', 0)} joints, not {demo.MIN_JOINTS}")
    _check(50.0 <= info.get("seconds", 0) <= 80.0, f"its animation lasts {info.get('seconds', 0):.0f} s")
    with open(demo.project_path(folder, __version__), "rb") as fh:
        head = fh.read(7)
    _check(head == b"BLENDER" or head[:4] == b"\x28\xb5\x2f\xfd", "the demo project file is not a Blender file")
    return (f"demo project {__version__}: {info['joints']} joints, '{demo.ANIM}' {info['seconds']:.0f} s "
            f"({info['frames']} frames)")


stop("web3d", OUT, HUB_SET, "Web 3D model",
     "Go saves the crane as a web 3D model in the Learning hub's folder (about 10 s; the line at the bottom says "
     "where). Press Open page in 5 Scene & Render > Web 3D model: your web browser shows the crane on a light background with its colours and shine; drag to turn it, "
     "scroll to zoom. The page is one file with the model inside – the one to send; it opens by double-click and also "
     "works without internet. On the right: the gear opens the "
     "settings (quality, live pictures a second, your graphics card's name, auto-turn, sun; give the crane a quick flick with the mouse and let go: it keeps turning), then Fullscreen, Reset "
     "view, Screenshot, Copy link, keys (?) and the eye that hides every control; bottom left one button per saved "
     "camera. A still crane draws nothing while you do not touch it. A red bar at the top only when the browser "
     "draws without the graphics card. On the left the part tools: Part info (click a part: a card with its group, "
     "and Round face Ø … for a pin or a hole), Measure (click the boom pin: Ø 100.0 mm; two flat faces: the distance "
     "between them; move the pointer close to an edge – it lights up orange – and click it: a straight edge gives its "
     "length, a hole's rim its Ø; two edges: the distance between them; the numbers never cover each other), Slice (C: Add slice, then click a face or X / Y / Z – the near side of the crane is cut away, the cut "
     "faces red; add a second slice, Edit one and drag its arrow or a yellow knob, Delete it with the ×) and Fade the "
     "rest (click a part: the rest goes see-through). The animation 'Camera rides and flies' is built and its camera "
     "moves, so Animation in the panel ticked itself and the page plays it with a Film button (a film camera) at the end of the play bar: pressed, the page shows the motion through "
     "the video's camera – it rides on the boom, then flies round the crane watching the trolley; drag to leave the "
     "Film (the motion plays on, the button gets an orange ring), press it again to glide back. Bottom left, above the "
     "views: Motions (3) opens a slider per lead motion – 'Boom up and out', 'Boom up', 'Trolley out' – with ▶ and Back "
     "to start: drag 'Boom up and out' and the boom goes up, then the trolley runs out; then drag 'Boom up' – the boom "
     "follows and the trolley stays out. A slider pauses the animation; Play gives it back.",
     where="5 Scene & Render > Web 3D model", since="0.2.77", shot="Tour view", animation=CAMERA_ANIM,
     check=_check_web3d, changed="0.2.400", order=1470)

stop("web3d_light", OUT, HUB_SET, "Web 3D model with baked light",
     "Go saves the crane as a web 3D model with Light: Soft light baked, sun live (Bake quality Draft; about 40 s) in "
     "the Learning hub's folder. "
     "Press Open page in 5 Scene & Render > Web 3D model: the crane has soft shadows under the boom and the cab, "
     "darker corners and inside edges, and a little coloured light bounced from the yellow parts; turn it – the "
     "sun's sharp shadows still move with the view as before. The fold Light shows the choice, the bake quality and "
     "the estimate.", where="5 Scene & Render > Web 3D model > Light", since="0.2.89", shot="Tour view",
     check=_check_web3d_light, changed="0.2.370", order=1490)


def _check_workspace(scene):
    """Workspaces and the function families (task 0062): hide, show, lock and unlock – the project stays as it was."""
    import bpy

    from ...core import workspaces as W
    from .. import lock, panels, workspaces
    s = scene.fresing
    was = (workspaces.name_of(scene), s.ws_data, s.ws_ticks)
    before = (len(scene.objects), len(s.joints), len(s.animations))
    state = {ob.name: (ob.hide_select, tuple(ob.lock_location)) for ob in scene.objects}
    try:
        workspaces.switch(scene, "CNC & machining")
        _check(workspaces.panel_hidden(scene, "FRESING_PT_cables") and not workspaces.panel_hidden(scene, "FRESING_PT_cnc"),
               "the workspace CNC & machining does not hide Cables and paths and show the CNC machine")
        workspaces.set_tick(scene, "milling", False)
        _check(not bpy.types.FRESING_PT_milling.poll(bpy.context), "Milling is still drawn after its family was ticked off")
        used = workspaces.in_use(scene)
        _check("motion" in used and "animation" in used, "the crane's joints and animations are not seen as in use")
        workspaces.switch(scene, "Client view")
        _check(lock.ON[0] and all(ob.hide_select for ob in scene.objects), "the Client view did not lock the parts")
        workspaces.switch(scene, "Full access")
        _check(not lock.ON[0] and lock.marked() == 0
               and state == {ob.name: (ob.hide_select, tuple(ob.lock_location)) for ob in scene.objects},
               "Full access did not put the parts back as they were")
        # task 0294: Essentials first, the task workspaces, a star on every row of the list
        _check(workspaces.names()[0][0] == "Essentials", "Essentials is not first in the Workspace list")
        workspaces.switch(scene, "Sales")
        # task 0321: Sales moves joints (4 Motion > Joints shows) but does not add them; the project is not locked
        _check(not workspaces.panel_hidden(scene, "FRESING_PT_joints") and not workspaces.shows(scene, "joints.rotate")
               and workspaces.panel_hidden(scene, "FRESING_PT_structure")
               and not workspaces.panel_hidden(scene, "FRESING_PT_shots") and not lock.ON[0],
               "Sales does not show moving joints without adding them, saved scenes, an unlocked project")
        _check(hasattr(bpy.types, "FRESING_MT_workspaces") and hasattr(bpy.ops.fresing, "workspace_star"),
               "the Workspace list with its stars is missing")
    finally:
        s.ws_name, s.ws_data, s.ws_ticks = was
        workspaces.apply(scene)
    _check((len(scene.objects), len(s.joints), len(s.animations)) == before, "hiding or locking changed the project")
    _check(set(panels.SECTIONS) <= set(panels.PARENT), "the sections have no title rows of their own")
    return f"{len(W.BUILTIN)} workspaces, {len(W.tickable())} families; hidden, locked and back"


def _workspace_open(scene):
    from .. import panels
    panels.set_open("FRESING_PT_workspace", True)


def _check_make(scene):
    """The Make list (task 0062): every output with its own settings panel, in the side panel and the view's header."""
    import bpy

    from .. import ui_top
    outs = ui_top._outputs(scene)
    _check(len(outs) == len(ui_top.OUTPUTS) == 6, f"the Make list has {len(outs)} of 6 outputs")
    for _key, text, _icon, panel, _fid, op, _optext in outs:
        _check(hasattr(bpy.types, panel), f"Make > {text}: its settings panel is missing")
        _check(not op or hasattr(bpy.ops.fresing, op.split(".")[1]), f"Make > {text}: its button is missing")
    _check(ui_top._draw_view_header in bpy.types.VIEW3D_HT_header.draw._draw_funcs,
           "Make is not in the 3D view's header")
    return "6 outputs, each with its settings; also in the 3D view's header"


stop("workspace", OUT, HUB_SET, "Functions in this project",
     "On the left panel (left of the 3D view) the row under Live preview says 'All functions': the workspace. Its "
     "small arrow is open here: under "
     "'Functions in this project' every family of functions has a tick. Untick 'CNC machine' and 'Milling': their "
     "panels leave 4 Motion, the project stays as it is; tick them again and they are back. Pick 'Client view' in the "
     "list: only looking and rendering are left, no part can be clicked or deleted and the list is locked; "
     "Fresing > Unlock… goes back to the workspace you came from. "
     "The list starts with Essentials (where a new user starts) and has Sales, Quick render, Animator, Reviewer, Welding, "
     "Machine builder, Video producer and Houses for "
     "one job each; the star beside a workspace puts it on top of the list, above a line (click it again to take it "
     "away). "
     f"Sections 1 to {len(places.SECTIONS)} start folded: click a title to open it, Ctrl+click keeps only that one open, the tabs "
     "All · 1 … 8 under Make show one section at a time.",
     where="The Workspace row on the left panel", since="0.2.152", changed="0.2.439", shot="Tour view",
     check=_check_workspace, setup=_workspace_open, auto=lambda ctx, scene, st: "", order=1520)

stop("make", OUT, HUB_SET, "Make: each output in a window",
     "At the top of the Fresing panel is Make: one row of six large icons – Picture, Product video, Turntable, 3D page, "
     "Animation and Queue (rest the mouse on one for its name; click Make for the list with names). Click Picture: a "
     "small window opens with the settings of 5 Scene & Render > Image size & render and a blue Render image button. "
     "On its left is a strip with the same six icons, Picture pressed: click 3D page and the same window shows the 3D "
     "page's settings. Drag the strip's right edge wider: the names show beside the icons. Drag the window anywhere, "
     "click in the 3D view: it stays open until you close it (× at its top). Click Picture again: no second window. "
     "The same list is under Make in the header of the 3D view.",
     where="Make, at the top of the Fresing panel; Make in the 3D view's header", since="0.2.152", changed="0.2.223",
     shot="Tour view", check=_check_make, auto=lambda ctx, scene, st: "", order=1530)


def _check_render_view(scene):
    """Render this view (task 0308): a camera made where the view's eye is and taken away again – the scene's camera
    and everything else as before."""
    import bpy

    from .. import ops_render_view
    _check(hasattr(bpy.ops.fresing, "render_view"), "the button Render this view is missing")
    cam = scene.camera
    _check(cam is not None and cam.type == "CAMERA", "the crane set has no camera to stand in for the view")
    before = (scene.camera, len(bpy.data.objects), len(bpy.data.cameras))
    aspect = scene.render.resolution_x / max(1, scene.render.resolution_y)
    state = ops_render_view.setup(scene, bpy.context, view=ops_render_view.stand_in(cam, aspect))
    try:
        made = scene.camera
        _check(made != cam and made.get(ops_render_view.VIEW_MARK), "no camera was made for the view")
        off = (made.matrix_world.translation - cam.matrix_world.translation).length
        _check(off < 1e-4, f"the view's camera stands {off * 1000:.1f} mm from the view's eye")
        lens = made.data.lens
    finally:
        ops_render_view.undo(scene, state)
    _check((scene.camera, len(bpy.data.objects), len(bpy.data.cameras)) == before,
           "Render this view left a camera behind or changed the active camera")
    from .. import render_view_settings as rvs        # task 0467: its window starts from the Picture's settings
    first = rvs.last_choice(scene)
    _check(first["quality"] == scene.fresing.quality and first["file_type"] == scene.fresing.out_file_type,
           f"the settings window does not start from the Picture's settings: {first}")
    return f"lens {lens:.1f} mm, nothing left behind; window starts at {first['quality']}"


stop("render_view", OUT, HUB_SET, "Render this view",
     "Under the Make row: Render this view. Turn and zoom the 3D view to any angle you like (no camera needed) and "
     "click it: a small window 'Render this view' opens with Quality, Size, Shape, Light, Denoise, File and Save to – "
     "the first time with your Picture's settings. Pick Draft and click Render: the render window shows exactly what "
     "the view showed (Shape 'Same shape as the view'), and the picture is saved as <project>_View_<date>_<time>. "
     "Click Render this view again: the window shows Draft (the last choice is kept). Make > Picture still shows its "
     "own size and quality, the active camera in 5 Scene & Render is the same as before and no new camera is in the "
     "list. Shift-click renders at once. In camera view (Numpad 0) it renders that camera.",
     where="Make, at the top of the Fresing panel (under the icons); Make in the 3D view's header", since="0.2.223",
     changed="0.2.340", shot="Tour view", check=_check_render_view, auto=lambda ctx, scene, st: "", order=1540)


def _check_parts_list(scene):
    """Task 0568: Make > Parts list (CSV)… on the crane – saved, read back, every placed part counted once."""
    import csv
    import tempfile

    import bpy

    from .. import build
    from .. import parts_list as pl
    _check(hasattr(bpy.ops.fresing, "parts_list"), "the button Parts list (CSV)… is missing")
    n = sum(1 for ob in build.iter_parts(scene) if not pl.is_hidden(ob))
    with tempfile.TemporaryDirectory() as d:
        r = pl.export(scene, os.path.join(d, "crane parts list.csv"), sep=";")
        with open(r["path"], encoding="utf-8-sig", newline="") as f:
            rows = list(csv.reader(f, delimiter=";"))
    _check(rows and rows[0] and rows[0][0].startswith("Parts list"), "the file has no title line")
    _check(rows[1][:3] == ["Name", "File", "Count"], f"the column titles are wrong: {rows[1]}")
    body = rows[2:-2]
    counted = sum(int(x[2]) for x in body)
    _check(counted == n and rows[-1][0] == "Total", f"the list counts {counted} parts, the crane shows {n}")
    known = sum(1 for x in body if x[6])
    return f"{len(body)} rows, {counted} parts, mass known for {known}"


stop("parts_list", OUT, HUB_SET, "Parts list (CSV)",
     "Under the Make row: Parts list (CSV)…. Click it: a file window opens in the project's folder with the name "
     "'<project> parts list.csv'; on its right Whole model / Selected sub-assembly (greyed while nothing is selected) "
     "and Hidden parts too. Click Save the parts list: a small box says 'Saved: 13 rows, 20 parts' with Open it. Open "
     "it in Excel: the columns are split (Name, File, Count, Group, Material, Mass each, Mass total, Mass from), the "
     "four ISO 4017 bolts are one row with Count 4, the masses say 'estimate (volume x density)', the last line has "
     "the totals. Select the boom in 2 Structure and save again with Selected sub-assembly: only its parts.",
     where="Make, at the top of the Fresing panel (under Render this view); Make in the 3D view's header",
     since="0.2.430", shot="Tour view", check=_check_parts_list, auto=lambda ctx, scene, st: "", order=1550)

stop("demo", OUT, HUB_SET, "Demo: Vessel in a wind park",
     "Help > Make demo project… opens a small window of its own; Make it there makes the demo 'Vessel in a wind park' "
     "in the background (a minute or two on your PC; "
     "the status bar shows how far). Then Help > Open demo project: an invented ship on the open sea in a wind park "
     "of nine turbines; 4 Motion lists 33 joints (the ship's thrusters, propellers, radars and deck crane, the park's "
     "turbines), 5 Scene & Render has the saved scene 'At the quay' and the saved cameras 'Stern thrusters' (under "
     "water: two azimuth thrusters, their propellers in nozzles), 'Hull side' (the bow with its name, draft marks and "
     "the black boot top), 'Deck crane' and 'At the seabed' (the power cable on the seabed, through the cut-away), and "
     "6 Animation > 'What it can do today' plays a video of about a minute (Build & play): the ship sails in and holds "
     "her place, her crane slews and lowers its hook, the rotors turn, night falls. Her crane has a ladder, a cab, a "
     "ball hook and two luffing cylinders: move 'DECK CRANE: Luff' in 4 Motion > Joints and they follow the boom. This "
     "stop only checks that the demo is there.",
     where="Help menu (Make demo project…, Open demo project)", since="0.2.68", changed="0.2.685", shot="Tour view", check=_check_demo,
     auto=lambda ctx, scene, st: "", order=1560)


def _check_panel_back(scene):
    """The header button and its operator (task 0198)."""
    import bpy

    from .. import ui_header
    _check(hasattr(bpy.ops.fresing, "show_panel"), "the operator 'Show the Fresing panel' is missing")
    _check(ui_header._draw_header in bpy.types.VIEW3D_HT_header.draw._draw_funcs,
           "the Fresing button is not in the 3D view's header")
    return "the Fresing button and its operator are there"


stop("panel_back", OUT, HUB_SET, "Fresing panel always back",
     "Move the mouse over the 3D view and press N: the side panel goes away, and a small Fresing button appears at "
     "the right end of the 3D view's header. Click it: the side panel is back on the Fresing tab and the button "
     "disappears. Opening any project (this Learning hub, the demo, your own) always shows the Fresing tab and the left panel "
     "(Live preview, Workspace, Learning hub …) at the left of the view. Live preview stays on or off as you left it when you go to another Learning hub project.",
     where="The 3D view's header (right end) while the side panel is hidden", since="0.2.150", changed="0.2.197",
     shot="Tour view", check=_check_panel_back, auto=lambda ctx, scene, st: "", order=1570)


def _check_whole_model(scene):
    """Task 0519 (P11, P10): Show the whole model frames the model and leaves the surroundings out."""
    import bpy

    from .. import ui_header
    _check(hasattr(bpy.ops.fresing, "view_whole"), "the button Show the whole model is missing")
    _check(ui_header._draw_header in bpy.types.VIEW3D_HT_header._dyn_ui_initialize(),
           "the 3D view's header has no Show the whole model")
    objs = ui_header.whole_model_objects(scene)
    _check(bool(objs), "the crane's parts are not found")
    _check(not any(o.name.startswith("FR ") for o in objs), "the surroundings are framed with the model")
    lo, hi = ui_header.frame_box(objs)
    size = max(hi - lo)
    _check(0.5 < size < 200, f"the crane's box is {size:.1f} m")
    # task 0564: the wheel zooms into the part under the pointer without stalling, a turn goes about it
    from .. import view_nav
    try:
        got = view_nav.check_on(scene)
    except RuntimeError as exc:
        _check(False, f"zoom / turn where the pointer is: {exc}")
    return (f"{len(objs)} parts framed, {size:.1f} m across; the wheel reached {got['closest'] * 1000:.0f} mm from "
            f"a part")


stop("whole_model", OUT, HUB_SET, "Show the whole model",
     "Turn and zoom the view far away from the crane, then double-click the middle mouse button (or press Home, or "
     "click the magnifier at the right end of the 3D view's header): the view looks at the whole crane again, "
     "filling the view – the floor and props around it are left out. Put the mouse on the tip of the boom and roll "
     "the wheel forward: the view zooms into the boom tip and keeps going in right up to it (it never stops in front "
     "of it). Drag with the middle mouse button there: the view turns about the boom tip, which stays under the "
     "mouse.",
     where="The 3D view: the middle mouse button and the wheel; the header's right end", since="0.2.368",
     changed="0.2.424", shot="Tour view", check=_check_whole_model, auto=lambda ctx, scene, st: "", order=1580)


def _check_blender_switch(scene):
    """Task 0647: the pill at the top right (shown for this stop only), both ways, the filled half does nothing."""
    import bpy

    from .. import blender_switch, workspaces
    _check(blender_switch.shown_setting() and blender_switch.drawn_in_bar(), "the pill is not in the top bar")
    was = workspaces.name_of(scene)
    _check(bpy.ops.fresing.blender_switch(to="blender") == {"FINISHED"} and blender_switch.where(scene) == "blender",
           "a click on Blender did not show all of Blender")
    _check(bpy.ops.fresing.blender_switch(to="fresing") == {"FINISHED"} and workspaces.name_of(scene) == was,
           f"the click on Fresing Render went to {workspaces.name_of(scene)}, not {was}")
    _check(bpy.ops.fresing.blender_switch(to="fresing") == {"CANCELLED"}, "the filled half switched")
    return "the pill is drawn; Blender and back to the Fresing window work, the filled half does nothing"


def _setup_blender_switch(scene):
    from .. import blender_switch
    blender_switch.show_for_a_while()      # your own choice comes back at the next stop and when the project closes


stop("blender_switch", OUT, HUB_SET, "The Blender switch",
     "At the right end of the top bar there is a pill: Fresing Render | Blender (this stop shows it; for yourself turn "
     "it on in Fresing Settings > Colours > Show the Blender switch). The green half is where you are. Click Blender: "
     "the green slides across, and Blender's own menus, workspace tabs and the Scene / View Layer fields appear. Click "
     "Fresing Render: the green slides back and the Fresing window returns, in the workspace you were in. The model "
     "is not changed.",
     where="The top bar's right end", since="0.2.472", shot="Tour view", check=_check_blender_switch,
     setup=_setup_blender_switch, auto=lambda ctx, scene, st: "", order=1585)


def _check_start_here(scene):
    import bpy

    from ...core import functions, start
    from .. import ui_topbar, welcome
    _check(ui_topbar._draw_in_editor_menus in bpy.types.TOPBAR_MT_editor_menus._dyn_ui_initialize(),
           "the Fresing menu is not in the top bar")
    for idname in ui_topbar.entries():
        if idname == "fresing.user_guide":
            continue                                   # the app template's (not there in a bare extension)
        _check(ui_topbar._has(idname), f"the Fresing menu's operator {idname} is missing")
    prev = welcome.previous_version()
    rows = start.new_functions(functions.FUNCTIONS, prev or "0.2.0", welcome.version())
    if not rows:            # (task 0202: a release that brings no new function – What's new can still list functions)
        rows = start.new_functions(functions.FUNCTIONS, "0.2.0", welcome.version())
    _check(bool(rows), "What's new lists no function")
    return f"the Fresing menu has {len(ui_topbar.entries())} entries; What's new since {prev or '-'} lists {len(rows)}"


stop("start_here", OUT, HUB_SET, "Start here: the Fresing menu",
     "At the top of the window, after Help, there is a menu Fresing: Open the Learning hub, What's new in this version, "
     "Show the Fresing panel, the demo project, the user guide, the PC check, Check for updates and the Welcome "
     "screen. What's new lists the new functions with Show in guide, and the new and changed lesson models and "
     "Update the Learning hub, which makes only those. In the Learning hub stops on the left panel new stops say \"New\" and changed ones \"Changed\" "
     "after an update.",
     where="The Fresing menu in the top bar (after Help)", since="0.2.155", shot="Tour view",
     check=_check_start_here, auto=lambda ctx, scene, st: "", order=1590)


def _check_keys(scene):
    """Task 0253: Blender's keys swallowed outside Full access, F12 bound to the app, the right-click menu's entries."""
    import bpy

    from .. import context_menu, lock
    _check(hasattr(bpy.ops.fresing, "blender_key") and hasattr(bpy.ops.fresing, "view_menu"),
           "the operators of the keys and the right-click menu are missing")
    _check(lock.keys_quiet(), "the tour project is in Full access: Blender's keys are not swallowed")
    _check(bpy.ops.fresing.blender_key.poll() and bpy.ops.fresing.key_render.poll(),
           "Blender's keys are not swallowed here")
    part = next((o for o in scene.objects if o.get("fr_name") == "BOOM"), None)
    _check(part is not None, "the boom is missing")
    target = context_menu.target_of(scene, part)
    return f"{len(lock.BLENDER_KEYS)} Blender keys swallowed; right-click on the boom: menu for {target.get('fr_name')}"


stop("keys", OUT, HUB_SET, "Keys and the right-click menu",
     "Click the boom, then press Delete, X, Shift+D or Ctrl+J: nothing happens to the crane, and the status bar at the "
     "bottom says \"That is a Blender key – Fresing > Show all of Blender gives you Blender's keys\". H still hides the "
     "boom, Alt+H shows it again. Right-click on the boom: a short menu – Find in, Zoom to it, Hide, Show only this, Add "
     "a label here, Add joint here… – try Zoom to it and Show only this (Show all brings the crane back). "
     "Right-click on empty space: Zoom to all, Show all. F12 renders a picture with the app (as Render image). Fresing > "
     "Show all of Blender: Delete deletes again and the right-click shows Blender's own menu; Back to the Fresing "
     "window takes them away again.",
     where="The 3D view (keys and right-click); Fresing > Show all of Blender", since="0.2.202", changed="0.2.484",
     shot="Tour view", check=_check_keys, auto=lambda ctx, scene, st: "", order=1600)


def _check_find_in(scene):
    """Task 0658: right-click on the boom > Find in lists Structure, its paint group and the joint that moves it; the
    joint's line picks "Boom" in 4 Motion > Joints (put back afterwards)."""
    import bpy

    from ...core import find_in as F
    from .. import context_menu, find_in, joint_show, part_rows
    boom = next((o for o in scene.objects if o.get("fr_name") == "BOOM"), None)
    _check(boom is not None, "the boom is missing")
    scans = part_rows.GROUP_SCANS[0]
    context_menu.OPENED[0] += 1
    got = find_in.places(scene, boom)
    lines = [F.line(p) for p in got]
    keys = {p.key for p in got}
    _check("tree" in keys and "groups" in keys, f"Find in of the boom lacks Structure or its paint group: {lines}")
    jp = next((p for p in got if p.key == "joints" and p.label == "Boom"), None)
    _check(jp is not None and jp.how == F.MOVES, f"Find in of the boom does not say 'Boom – moves it': {lines}")
    _check(part_rows.GROUP_SCANS[0] == scans, "the right-click passed over every part")
    s = scene.fresing
    was = s.joints_index
    try:
        ok, text = find_in.go(bpy.context, jp.path, part=jp.part)
        _check(ok and s.joints[s.joints_index].name == "Boom", f"the joint's line did not pick Boom: {text}")
    finally:
        joint_show.clear()
        s.joints_index = was
    return f"{len(got)} places ({', '.join(sorted(keys))}); the joint's line picks Boom"


stop("find_in", OUT, HUB_SET, "Right-click > Find in",
     "Right-click on the boom: the first line under its name is Find in ›. Point at it: a short list shows every place "
     "the app knows the boom – Structure (its sub-assembly and the boom itself), its paint group, Joints (\"Boom – "
     "moves it\"), the animation steps, labels and lead motions it is in. Click \"Boom – moves it\": the side panel "
     "opens 4 Motion > Joints with Boom picked and the boom tinted in the view. Click its paint group: 3 Looks opens "
     "with that group picked. Right-click on empty space: no Find in.",
     where="The 3D view: right-click on a part > Find in", since="0.2.484", shot="Tour view",
     check=_check_find_in, auto=lambda ctx, scene, st: "", order=1605)


def _check_click_pick(scene):
    """Task 0553a: a click on the trolley's wheel picks its sub-assembly, the same spot again the wheel, once more the
    sub-assembly again (the click's work without a window: ``pick.click``; the selection is put back)."""
    import bpy

    from .. import logic, pick
    wheel = next((o for o in scene.objects if o.get("fr_name") == "WHEEL"), None)
    _check(wheel is not None, "the trolley's wheel is missing")
    _check(hasattr(bpy.ops.fresing, "click_pick"), "the app's click is missing")
    ctx = bpy.context
    vl = ctx.view_layer
    before = [o for o in ctx.selected_objects]
    act = vl.objects.active
    old = pick.row_id()
    try:
        pick.set_row("L1", create=True)
        pick.forget()
        got = [pick.click(ctx, wheel, 400, 300).get("fr_name") for _k in range(3)]
        n = len(ctx.selected_objects)
    finally:
        pick.set_row(old, create=True)
        pick.forget()
        for o in ctx.selected_objects:
            o.select_set(False)
        for o in before:
            o.select_set(True)
        vl.objects.active = act
    sub = logic.node_at(wheel, 1).get("fr_name")
    _check(got == [sub, "WHEEL", sub], f"click, again, again picked {got} (wanted {sub}, WHEEL, {sub})")
    return f"click: {got[0]} ({n} objects), again: {got[1]}, again: {got[2]}"


stop("click_pick", OUT, HUB_SET, "What a click picks",
     "Click the trolley's wheel: the whole trolley turns orange (the row Pick in the 3D view's header says 1) and the wheel "
     "is the active part. Click the same spot again: only the wheel. Once more: the whole trolley again. Click many "
     "times on a spot where one part is in front of another: always the front one, never the part behind. Shift+click "
     "the boom adds it; a drag on empty space is a box select.",
     where="The 3D view and its header (Pick row)", since="0.2.423", shot="Tour view",
     check=_check_click_pick, auto=lambda ctx, scene, st: "", order=1610)


def _check_pick_row(scene):
    """Task 0553b: the header's row Part · Sub · 1 · 2 · 3 · Top – Top, then Page Down twice, then a crumb (the clicks'
    own work without a window: ``pick.click``, the operators the keys and the crumbs run; the row is put back)."""
    import bpy

    from .. import build, logic, pick, pick_header
    wheel = next((o for o in scene.objects if o.get("fr_name") == "WHEEL"), None)
    _check(wheel is not None, "the trolley's wheel is missing")
    _check(hasattr(bpy.ops.fresing, "pick_step") and hasattr(bpy.types, "FRESING_MT_pick_folded"),
           "the level row's key operator or the folded-crumbs menu is missing")
    ctx = bpy.context
    vl = ctx.view_layer
    before = [o for o in ctx.selected_objects]
    act = vl.objects.active
    old = pick.row_id()
    try:
        pick.set_row("TOP", create=True)
        pick.forget()
        top = pick.click(ctx, wheel, 400, 300)
        chain = logic.chain_of(wheel, logic.cached_tree(scene))
        _check(top == chain[0], f"with the row on Top a click picked {top.get('fr_name')}, not the whole model")
        names = []
        steps = min(2, len(chain) - 1)
        for _k in range(steps):
            _check(bpy.ops.fresing.pick_step(up=False) == {"FINISHED"}, "Page Down did nothing")
            got = pick.picked_depth(ctx)
            names.append(got[1][got[2]].get(build.PROP_NAME))
            _check(got[1][got[2]] == chain[_k + 1], f"Page Down {_k + 1} picked {names[-1]}")
        _check(pick.row_id() == core_id(len(chain), steps), f"the row says {pick.row_id()} after {steps} steps down")
        _check(bpy.ops.fresing.pick_crumb(depth=len(chain) - 1) == {"FINISHED"}
               and [o.name for o in ctx.selected_objects] == [wheel.name] and pick.row_id() == "PART",
               "a crumb on the part did not select only the part, or the row did not follow")
        shown, folded = pick_header.core.plan(["MODEL", "DECK", "ROOM", "LINEUP", "CABINET", "BODY"], 5, 40)
        _check(bool(folded) and shown[0][0] == 0 and 5 in [i for i, _t in shown], "a narrow header does not fold the crumbs into the '…' menu")
    finally:
        pick.set_row(old, create=True)
        pick.forget()
        for o in ctx.selected_objects:
            o.select_set(False)
        for o in before:
            o.select_set(True)
        vl.objects.active = act
    return f"Top: {top.get('fr_name')}, Page Down: {', '.join(names)}, then the part"


def core_id(n: int, depth: int) -> str:
    from ...core import pick as core
    return core.id_of_depth(depth, n)


stop("pick_row", OUT, HUB_SET, "Level row and Page Up / Down",
     "In the 3D view's header: Pick: Part · Sub · 1 · 2 · 3 · Top – the choice stays after a restart. Put it on Top and "
     "click the trolley's wheel: the whole crane turns orange, the breadcrumb right of the row shows the chain from the "
     "model to the wheel with the model pressed in. Press Page Down twice (Fn + Down on a compact keyboard): one level "
     "down each time, the row follows. Click a name in the breadcrumb: that level is picked.",
     where="The 3D view's header (Pick row); Page Up / Page Down", since="0.2.481", shot="Tour view",
     check=_check_pick_row, auto=lambda ctx, scene, st: "", order=1615)


def _check_pick_list(scene):
    """Task 0553c: Alt+click the boom's luff pin – the list (the levels, the parts behind), level 1 shown, a part
    behind picked alone (the list's own work without a window: ``pick_list.open_at`` / ``show_row`` / ``pick_row``;
    the selection is put back)."""
    import bpy

    from .. import pick_list
    pin = next((o for o in scene.objects if o.get("fr_name") == "BOOM.LUFF.PIN"), None)
    _check(pin is not None, "the boom's luff pin is missing")
    _check(hasattr(bpy.ops.fresing, "pick_from_list"), "Pick from list is missing")
    ray = pick_list.aim(scene, pin)
    _check(ray is not None, "no ray meets the luff pin first with a part behind it")
    ctx = bpy.context
    vl = ctx.view_layer
    before = [o for o in ctx.selected_objects]
    act = vl.objects.active
    try:
        _check(pick_list.open_at(ctx, None, (400, 300), ray[0], ray[1]), "the list did not open on the pin")
        rows = pick_list._S["rows"]
        levels = [r.text for r in rows if r.kind == "level"]
        behind = list(pick_list._S["behind"])
        _check(levels[-1] == "BOOM.LUFF.PIN" and len(levels) >= 2 and behind, f"rows: {levels} behind {behind}")
        l1 = next(i for i, r in enumerate(rows) if r.kind == "level" and r.depth == 1)
        shown = pick_list.show_row(l1)["parts"]
        i = next(i for i, r in enumerate(rows) if r.kind == "behind")
        n = pick_list.pick_row(ctx, i)
        got = [o.name for o in ctx.selected_objects]
        _check(n == 1 and got == [behind[0]], f"the part behind picked {got}, not {behind[0]} alone")
    finally:
        pick_list.close()
        for o in ctx.selected_objects:
            o.select_set(False)
        for o in before:
            o.select_set(True)
        vl.objects.active = act
    name = bpy.data.objects[behind[0]].get("fr_name", behind[0])
    return f"levels {' > '.join(levels)}; {len(behind)} behind; level 1 shows {shown} parts; picked {name} alone"


stop("pick_list", OUT, HUB_SET, "Pick from list (Alt+click)",
     "Alt+click the boom's luff pin (the pin at the boom's foot): a small list opens by the pointer – the levels from "
     "TEST.CRANE (the whole model) down to the pin, then the parts behind it, front to back. Rest the pointer on "
     "BOOM.ASM: the boom's parts light up and a label says how many. Rest on a part behind: only that part lights up. "
     "Click the part behind: it alone is selected. Alt+click again and press Esc: the list closes, nothing changes. "
     "Right-click the pin: Pick from list… opens the same list.",
     where="The 3D view: Alt+click a part (or right-click > Pick from list…)", since="0.2.581", shot="Tour view",
     check=_check_pick_list, auto=lambda ctx, scene, st: "", order=1617)


def _check_usage(scene):
    """The usage tracker (task 0181): its panel, buttons and menu lines, and its rules on a made-up state (the
    user's own usage file is never touched by the tour)."""
    import bpy

    from ...core import places
    from ...core import usage as core
    from .. import ui_topbar
    _check(hasattr(bpy.types, "FRESING_PT_favourites"), "the favourites bar's panel is missing")
    for op in ("usage_go", "usage_pin", "usage_declutter", "usage_reset", "usage_clear", "usage_window",
               "usage_export", "usage_import"):
        _check(hasattr(bpy.ops.fresing, op), f"the button fresing.{op} is missing")
    _check("fresing.usage_window" in ui_topbar.entries(), "My usage… is not in the Fresing menu")
    s = core.fresh()
    for op, n in (("fresing.turntable", 5), ("fresing.render", 3), ("fresing.decal_add", 2)):
        for _ in range(n):
            core.count_click(s, op, core.function_for(op))
    core.start_session(s)
    _check(s["bar"]["order"] == ["scene.turntable", "scene.still", "looks.decals"],
           f"the bar of a made-up user is {s['bar']['order']}")
    s["sessions"] = core.THRESHOLD_DEFAULT
    panel = core.declutter_candidate(s, set(core.F.FUNCTIONS), set(), titles=set(places.PLACES))
    _check(bool(panel), f"no unused panel is offered after {core.THRESHOLD_DEFAULT} starts")
    _check(hasattr(bpy.ops.fresing, "usage_tidy"), "Hide what I don't use… is missing")          # task 0519 (P3)
    tidy = core.tidy_candidates(s, set(core.F.FUNCTIONS), set(), titles=list(places.PLACES))
    _check(panel in tidy, "Hide what I don't use… does not list the panel the question asks about")
    return (f"bar of 3 favourites; after {core.THRESHOLD_DEFAULT} starts '{places.PLACES[panel][1]}' would be offered "
            f"for hiding; Hide what I don't use… lists {len(tidy)} panels")


stop("usage", OUT, HUB_SET, "Favourites bar and My usage",
     "Fresing > My usage… (also at the end of Help) opens Fresing Settings on its tab My usage: what the app counted "
     "on this PC – nothing is sent anywhere: your most used functions with a pin each, where your time goes per stage "
     "(bars; only while you use the app – a played animation with nobody at the mouse adds nothing), and the "
     "time saved, marked as an estimate with how it is worked out. Use a button a few times (for example Render image "
     "twice): at the next start of the app it is on the favourites bar on the left panel; a click on it opens "
     "its section and points at the button. After 3 starts a panel you never used gets one quiet question at the "
     "top: Hide / Not now / Don't ask again. Any time: Workspace (open it) > Hide what I don't use… lists the panels "
     "you did not use in your last 3 starts, all ticked – untick what you keep, press Hide.",
     where="Fresing menu > My usage…; the favourites bar on the left panel; Workspace > Hide what I don't use…",
     since="0.2.158", changed="0.2.368",
     shot="Tour view", check=_check_usage, auto=lambda ctx, scene, st: "", order=1620)


def _check_settings(scene):
    """Fresing Settings (task 0271): its ways in and every tab drawn (no window opens in the check)."""
    import bpy

    from .. import ui_settings, ui_topbar
    _check("fresing.settings" in ui_topbar.entries(), "Settings… is not in the Fresing menu")
    _check(hasattr(bpy.ops.fresing, "settings_tab"), "the tab button is missing")
    drawn = ui_settings.draw_all(bpy.context)
    _check(drawn == list(ui_settings.KEYS), f"only these tabs draw: {', '.join(drawn)}")
    return f"{len(drawn)} tabs: " + ", ".join(t[1] for t in ui_settings.TABS)


stop("settings", OUT, HUB_SET, "Fresing Settings",
     "Fresing > Settings… (or the gear at the top of the left panel) opens one window with a row of tabs along its "
     "top: General, Locations, Exports, Materials, Assets, Side panel, Keys, Lessons, Backups, Updates, My usage, "
     "About. Click a tab: its page shows. Close the "
     "window with its X and open it again: it opens on the same tab. Drag it elsewhere, click in the main window: it "
     "stays open.",
     where="Fresing menu > Settings…; the gear on the left panel", since="0.2.201", changed="0.2.370",
     shot="Tour view", check=_check_settings, auto=lambda ctx, scene, st: "", order=1630)


def _check_keys_tab(scene):
    """Task 0295: Settings > Keys – the list from the live key lists, every group, a change and Reset (the user's own
    changed keys are put back as they were)."""
    import bpy

    from ...core import keys as core
    from .. import keys, lock, prefs, ui_settings, ui_topbar
    _check("fresing.keys" in ui_topbar.entries(), "Keys… is not in the Fresing menu")
    _check("keys" in ui_settings.draw_all(bpy.context), "the tab Keys does not draw")
    rows = keys.rows()
    _check({r.group for r in rows} == set(core.GROUP_KEYS), "a group of keys is missing")
    p = prefs.get()
    if p is None:                     # no preferences (Blender as a module): the rules only, nothing stored
        _check(not core.check_new("copy", "M", {}, keys.own_now({}), []).ok, "a clash was not refused")
    else:
        was = p.key_changes
        try:
            keys.reset()
            _check(keys.change("measure_all", "K", {"ctrl": True, "alt": True}).ok,
                   "Ctrl+Alt+K for Measure was refused")
            _check(not keys.change("copy", "K", {"ctrl": True, "alt": True}).ok, "a clash was not refused")
            keys.reset()
        finally:
            p.key_changes = was
            lock.refresh_keys()
    own = sum(1 for r in rows if r.group == "own")
    return f"{len(rows)} keys in {len(core.GROUPS)} groups, {own} of them Fresing's own"


stop("keys_tab", OUT, HUB_SET, "All keys in one list",
     "Fresing > Keys… opens Fresing Settings on its tab Keys: the keys in groups – Move the view, Select, Fresing's "
     "own keys, Blender keys that still work and, greyed, Blender keys that do nothing outside Full access. Type "
     "render in the search field: only the render keys stay. Click F12 (Render the picture), press F9: the line under "
     "the title says it is now F9, F9 renders, F12 no longer does; close the app and start it again: still F9. Click "
     "Measure's M and press F9: refused, \"already Fresing's key for: Render the picture\". Reset all puts F12 back. Print key sheet "
     "opens one A4 page in the browser.",
     where="Fresing menu > Keys… (also Help > Keys…); Fresing Settings > Keys", since="0.2.256",
     shot="Tour view", check=_check_keys_tab, auto=lambda ctx, scene, st: "", order=1640)


def _check_units_tab(scene):
    """Task 0536b: Fresing > Units and Settings > Units – on a units file and a scene of their own (a Learning hub
    project draws Metric; the user's own file is never left changed)."""
    from .. import units_choice
    return units_choice.check()


stop("units_tab", OUT, HUB_SET, "Units: Metric or Imperial",
     "The Fresing menu says \"Units: Metric (Learning hub)\" – a Learning hub project always shows Metric. Close the "
     "Learning hub project (File > New project) and open Fresing > Units ▸ Imperial: the side panel's slide-joint limits read "
     "in inches, and Blender's own fields too. Fresing > Units > Per kind… opens Fresing Settings on its tab Units: "
     "In use: Imperial, Decimal sign, Knot symbol, the 13 kinds in the fold Per kind of measurement. Change Distances to "
     "m: In use: Imperial (changed). Save as… a name: it shows beside Metric and Imperial with a pencil (rename) and × "
     "(delete). Fresing > Units > Metric puts everything back.",
     where="Fresing menu > Units ▸; Fresing Settings > Units", since="0.2.480",
     shot="Tour view", check=_check_units_tab, auto=lambda ctx, scene, st: "", order=1645)


def _check_search(scene):
    """Task 0537c: Fresing > Search… – the menu line, the index (functions, the guide's sections, the lessons' steps),
    a typing slip finding the Turntable's row with Go there / Guide, a reading section first, the window's draw (no
    window opens in the check)."""
    import bpy

    from ...core import app_search as A
    from .. import search_window, ui_topbar
    _check("fresing.search" in ui_topbar.entries(), "Search… is not in the Fresing menu")
    idx = search_window.index()
    rows = idx.find("turntabel")
    _check(bool(rows) and rows[0].kind == "function" and rows[0].guide == "turntable" and rows[0].typo,
           f"\"turntabel\" did not find the Turntable first ({rows[0].title if rows else 'nothing'})")
    if idx.sections:
        first = idx.find("where are my renders")
        _check(first and first[0].kind == "guide", "\"where are my renders\" did not give the guide's section first")
    _check(any(s.lesson for s in idx.steps), "no lesson steps in the search")

    class _Lay:
        def __getattr__(self, name):
            return lambda *a, **k: self

        def __setattr__(self, name, value):
            pass
    search_window.draw_window(_Lay(), bpy.context, "hose")
    groups = [t for t, _r in A.groups(idx.find("joint"))]
    return (f"{len(idx.functions)} functions, {len([e for e in idx.sections if 'alias' not in e])} guide sections, "
            f"{len(idx.steps)} lesson steps; \"joint\" gives " + ", ".join(groups))


stop("search", OUT, HUB_SET, "Search the app",
     "Fresing > Search… opens a small window with one field. Type turntabel (with the slip): the row Turntable shows "
     "under Functions with Go there and Guide, and the line above says \"Nothing exact – close to: turntable\". Press Go "
     "there: 5 Scene & Render opens at Turntable and its button is pointed at. Type where are my renders: the User "
     "guide group comes first. Press Return, then ↓ and Return: the second row opens. Type the boom turns: a Lessons "
     "row with Show me. The Learning hub's field on the left panel opens the same window with what you typed.",
     where="Fresing menu > Search…; the Learning hub's field on the left panel", since="0.2.428",
     shot="Tour view", check=_check_search, auto=lambda ctx, scene, st: "", order=1650)


def _check_colours(scene):
    """Task 0477a: Settings > Colours – each of the four colours picked and read back (the joint display and the lesson
    highlight follow; Blender's accent too in the real app), Back to the start colour (the user's own colours are put
    back as they were)."""
    import bpy

    from ...core import colours as C
    from .. import app_colour, highlight, joint_show, prefs, ui_settings
    _check("colours" in ui_settings.draw_all(bpy.context), "the tab Colours does not draw")
    p = prefs.get()
    if p is None:                     # no preferences (Blender as a module): the shades only
        bad = [k for k, _t, h, _tip in C.PRESETS if not C.is_safe(C.shades(h).fill)]
        _check(not bad, f"these colours' button shades look like a marker: {bad}")
        return f"{len(C.PRESETS)} colours"
    was = (tuple(p.app_colour), p.highlight_same, tuple(p.lesson_colour))
    try:
        for key, title, hexc, _tip in C.PRESETS:
            app_colour.set_preset("app", key, p)
            _check(app_colour.app(p) == hexc, f"{title} picked, the app colour is {app_colour.app(p)}")
            _check(C.same(joint_show.colours()[0], hexc) and C.same(highlight.colour(), hexc),
                   f"{title}: the joint display or the lesson highlight is not in it")
            if not bpy.app.background:
                _check(app_colour.theme_colour() == C.shades(hexc).fill, f"{title}: Blender's accent is not set")
        app_colour.back(p)
        _check(app_colour.is_back(p), "Back did not put the start colour back")
    finally:
        with app_colour.quiet():
            p.app_colour, p.highlight_same, p.lesson_colour = was
        app_colour.apply(p, force=True)
    return f"{len(C.PRESETS)} colours read back, Back"


stop("colours", OUT, HUB_SET, "Colours: app and highlight",
     "Fresing > Settings… > Colours. Click Blue: the picked rows, the ticks and the main buttons turn blue. Click the "
     "Boom in 4 Motion > Joints: the boom and its pins are tinted whole in blue – no stripes – and the column in front "
     "of the boom stays as it is. Untick Highlight in the app colour and click Violet under it: the boom turns violet, "
     "the buttons stay blue. Back to Fresing Green puts both back.",
     where="Fresing menu > Settings… > Colours; 4 Motion > Joints", since="0.2.367",
     shot="Tour view", check=_check_colours, auto=lambda ctx, scene, st: "", order=1660)


def _check_look(scene):
    """Task 0549b: Settings > Look – the three choices drawn, Fresing Light put on and read back from the theme (the
    side panel #C4C4C4, black text), then Dark again: the tour stays Dark."""
    import bpy

    from ...core import colours as C
    from ...core import modes as M
    from .. import modes, ui_colours, ui_settings
    _check(ui_settings.tab("colours")[1] == "Look" and "colours" in ui_settings.draw_all(bpy.context),
           "the tab Look does not draw")
    _check([k for k, _t, _d in M.CHOICES] == [M.DARK_KEY, M.LIGHT_KEY, M.FOLLOW_KEY], "the three looks are not offered")
    try:
        modes.apply(M.LIGHT_KEY)
        g = ui_colours.ground()
        _check(g.panel == "#C4C4C4" and g.text == "#000000", f"Fresing Light shows {g.panel} with {g.text} text")
        light = C.contrast(g.text, g.panel)
    finally:
        modes.apply(M.DARK_KEY)
    g = ui_colours.ground()
    _check(g.panel == "#303030", f"Dark did not come back: the side panel is {g.panel}")
    return f"Fresing Light {light:.1f} : 1, Dark again"


stop("look", OUT, HUB_SET, "Look: Dark and Fresing Light",
     "Fresing > Look shows three choices with a dot on the one in use. Click Fresing Light: the panels turn light grey "
     "with black text, Make's icons get dark ink and the Fr mark its colours. Click Dark: everything is as before. "
     "Follow Windows takes Windows' own light / dark setting and looks again every 10 seconds. The same three are on "
     "top of Fresing Settings > Look.",
     where="Fresing menu > Look; Fresing menu > Settings… > Look", since="0.2.513",
     shot="Tour view", check=_check_look, auto=lambda ctx, scene, st: "", order=1665)


def _side_look_open(scene):
    """Task 0481a: 4 Motion open with Joints in it (the rows, the frame and its green line show)."""
    from .. import panels
    panels.open_to("FRESING_PT_joints")


def _check_side_look(scene):
    """Task 0481a: one function open at a time (opening Cylinders folds Joints, the step stays open), with the setting
    off both stay open; the look's shades differ from the theme's ground; in a window the look found its markers."""
    from .. import panels, prefs, side_look
    lk = side_look.current()
    _check(lk.bar != 0 and lk.row != 0 and lk.bar != lk.row, f"the rows have no shade of their own: {lk}")
    p = prefs.get()
    kept, was = set(panels.OPEN), (p.side_one_open if p is not None else None)
    try:
        if p is not None:
            p.side_one_open = True
        panels.OPEN.clear()
        panels.open_to("FRESING_PT_joints")
        panels.set_open("FRESING_PT_cylinders")
        _check("FRESING_PT_cylinders" in panels.OPEN and "FRESING_PT_joints" not in panels.OPEN
               and "FRESING_PT_motion" in panels.OPEN, "opening Cylinders did not fold Joints")
        if p is not None:
            p.side_one_open = False
            panels.set_open("FRESING_PT_joints")
            _check({"FRESING_PT_joints", "FRESING_PT_cylinders"} <= panels.OPEN, "with the setting off one folded")
    finally:
        if p is not None:
            p.side_one_open = was
        panels.OPEN.clear()
        panels.OPEN.update(kept)
    st = side_look.stats()
    return ("look off: " + str(side_look._S["off"])) if side_look.is_off() else \
        f"one open at a time; {st['found']} markers at the last draw"


stop("side_look", OUT, HUB_SET, "Side panel: bars and rows",
     "4 Motion is a lighter bar with a green edge; its functions are darker rows, set in, each with a green ›. Joints "
     "is open: a frame with a green line down its left and a green ⌄. Click Cylinders: it opens and Joints folds. Open "
     "Cylinders' How it works: a dashed line runs down the fold and stops where it ends. No coloured dot shows on any "
     "row. Fresing > Settings… > Side panel: untick Lines and shaded rows – plain boxes; tick it again.",
     where="the side panel, 4 Motion; Fresing menu > Settings… > Side panel", since="0.2.440", shot="Tour view",
     setup=_side_look_open, check=_check_side_look, auto=lambda ctx, scene, st: "", order=1670)


def _check_assets_update(scene):
    """Task 0358: Settings > Updates – the pack's lines (reads only: the tour never checks, downloads or moves a pack):
    the tab draws, the buttons are there, and what the lines say on this PC."""
    import bpy

    from .. import assets_install, ui_settings
    _check("updates" in ui_settings.draw_all(bpy.context), "the tab Updates does not draw")
    _check(hasattr(bpy.ops.fresing, "assets_download") and hasattr(bpy.ops.fresing, "assets_update_check"),
           "the buttons Download / Look for a pack update are missing")
    have = assets_install.installed()
    st = assets_install.STATE["check"]
    why = assets_install.blocked()
    return (f"pack {have or 'not installed'}; " + (why or st.get("line") or "not looked for yet"))[:120]


stop("assets_update", OUT, HUB_SET, "Settings: a newer assets pack",
     "Fresing > Settings… > the tab Updates has a box \"Fresing assets pack – installed 1.0.0\" (or \"not "
     "installed\"). When a newer pack is out, it says so with its size and a Download button; Download shows its "
     "progress, checks every file and then says it is put in place when you start Fresing Render again – nothing "
     "changes before that, and your projects keep their looks. Look for a pack update asks again. On a company PC whose "
     "set-up brings the pack, the box says so instead. Help > About names the pack in use.",
     where="Fresing menu > Settings… > Updates", since="0.2.304",
     shot="Tour view", check=_check_assets_update, auto=lambda ctx, scene, st: "", order=1680)


def _update_window_example(scene):
    """Task 0520: Go shows the update window on a made-up update (nothing is downloaded or installed): a timer moves it
    through its steps; it closes by itself after about 10 s. Not in the background (tests read the check only)."""
    import tempfile

    import bpy

    from .. import updates
    if bpy.app.background:
        return
    try:
        ex = updates.example_window(tempfile.mkdtemp(prefix="fresing-update-window-"))
    except Exception as exc:  # noqa: BLE001 - the stop's text says what to see; Go goes on
        print("Fresing Render: the example update window could not start:", exc)
        return

    def step():
        return 0.2 if updates.example_step(ex) else None
    bpy.app.timers.register(step, first_interval=0.2)


def _check_update_window_online(scene):
    """Task 0520: Settings > Updates draws, the button Allow online access is there (its row shows only while online
    access is off), the update window's program and texts are there. Reads only: the tour never switches online access."""
    import bpy

    from ... import update_window as W
    from .. import online, ui_settings
    _check("updates" in ui_settings.draw_all(bpy.context), "the tab Updates does not draw")
    _check(hasattr(bpy.ops.fresing, "allow_online"), "the button Allow online access is missing")
    _check(os.path.isfile(W.__file__), "the update window's program is missing")
    v = W.view({"stage": "installing", "to": "9.9.9", "since": 0.0, "t": 10.0}, 10.0, 0.0)
    _check(v["line"].startswith("Installing 9.9.9"), f"the update window says: {v['line']}")
    s = online.state()
    return ("online access on" if not s["show"] else
            "online access off: " + ("button shown" if s["button"] else "no button – " + s["lines"][0][:60]))


stop("update_window", OUT, HUB_SET, "Update window, online access",
     "Go opens a small window \"Fresing Render update\" on a made-up update (nothing is downloaded or installed): "
     "Downloading … 34 of 120 MB with a bar, Fresing Render closes to install …, Installing … (s), Starting … again, "
     "open again – then it closes by itself (Windows; on Linux there is none). Fresing > Settings… > Updates: while "
     "Blender's online access is off, a line \"Online access is off\" with the button Allow online access and what it "
     "means; with online access on the row is not there.",
     where="Fresing menu > Settings… > Updates", since="0.2.446", shot="Tour view",
     setup=_update_window_example, check=_check_update_window_online, auto=lambda ctx, scene, st: "", order=1690)


def _check_assets_tab(scene):
    """Task 0357: Settings > Assets – reads only (the user's pack, switch and projects are never changed by the tour):
    the tab draws, the check button and the switch are there, the page says whether a pack is on this PC, and what the
    switch would decide for a new project."""
    import bpy

    from ...core import assets_view as view
    from .. import assets, ops_assets, prefs, ui_settings
    _check("assets" in ui_settings.draw_all(bpy.context), "the tab Assets does not draw")
    _check(hasattr(bpy.ops.fresing, "assets_check"), "the button Check the pack is missing")
    p = prefs.get()
    _check(p is None or hasattr(p, "assets_use"), "the switch for new projects is missing")
    found = assets.registry().found
    if found.pack is None:
        _check(not view.facts(found) and view.state_text(found), "no pack, but the page has facts")
        _check(assets.new_source() == "code", "with no pack a new project does not use the built-in looks")
        return "no Fresing assets pack on this PC: the page says so; new projects use the built-in looks"
    rows = dict(view.facts(found))
    _check(rows["Version"] and rows["Place"], f"the pack's facts are incomplete: {rows}")
    return f"pack {rows['Version']}, {rows['Size']}: " + view.switch_note(True, assets.use_pack())


stop("assets_tab", OUT, HUB_SET, "Settings: the assets pack",
     "Fresing > Settings… > the tab Assets says whether the Fresing assets pack is on this PC. With a pack: its version, "
     "its number of looks, its size, its place and its licence, with Open the folder and Open the licence. Check the "
     "pack reads every file and says \"all there and unchanged\". Under New projects the switch \"Use the Fresing "
     "assets pack for new projects\" is ticked (untick it for a slow PC or for testing: new projects then use the app's "
     "built-in looks; projects you open keep the looks they were made with). With no pack the page says so and "
     "everything else works as before.",
     where="Fresing menu > Settings… > Assets", since="0.2.294",
     shot="Tour view", check=_check_assets_tab, auto=lambda ctx, scene, st: "", order=1700)


def _check_libraries_tab(scene):
    """Task 0506: Settings > Assets > Libraries by address – reads only (the tour never adds, removes or switches a
    library): the box draws, its buttons are there, each row has its text, and Blender's Online Essentials is off – or
    the user switched it back on."""
    import bpy

    from .. import libraries, ui_settings
    _check("assets" in ui_settings.draw_all(bpy.context), "the tab Assets does not draw")
    for op in ("library_add", "library_remove", "library_switch"):
        _check(hasattr(bpy.ops.fresing, op), f"the button fresing.{op} is missing")
    rows = libraries.rows()
    _check(all(r["text"] for r in rows), f"a row without its text: {rows}")
    ess = libraries.essentials_on()
    if ess:
        _check("essentials_off" in libraries.state() or bpy.app.background,
               "Blender's Online Essentials is on and the app never switched it off")
    return (f"{len(rows)} librar{'y' if len(rows) == 1 else 'ies'} by address; Online Essentials "
            + ("on (switched back on by you)" if ess else "off"))


stop("libraries_tab", OUT, HUB_SET, "Settings: libraries by address",
     "Fresing > Settings… > the tab Assets has a box Libraries by address under the assets pack. With none yet it "
     "says so and offers + Add a library…, which asks for a name and the address a company, a supplier or a partner "
     "gave you; the app checks the address before it adds it (a wrong one gives one plain line, nothing is added). "
     "Each library shows its name, its address and \"N assets, listing of <date>\" – or \"offline – N on this PC\" "
     "without internet – with a switch and an X to remove it (it asks once). Blender's own \"Online Essentials\" "
     "is off, so a start without internet shows no red line.",
     where="Fresing menu > Settings… > Assets > Libraries by address", since="0.2.377",
     shot="Tour view", check=_check_libraries_tab, auto=lambda ctx, scene, st: "", order=1710)

stop("add_own", OUT, HUB_SET, "+ Add my own 360° photo",
     "5 Scene & Render > Background & surroundings, Background \"360° photo\": beside the library button next to "
     "Photo is a + button. It opens a file window (.exr / .hdr / .blend) with \"Put it in: Mine\" (or your "
     "department's or company's folder when you may write to it). A photo shows in the photo list at once with the "
     "badge Mine; a .blend goes to Environments or Props (when it fits both, it asks which). Each item gets a folder of "
     "its own with an asset.json beside it. Fresing Settings > Locations lists the two new kinds Environments and "
     "Props. Nothing is ever overwritten: the same name twice becomes \"name (2)\".",
     where="5 Scene & Render > Background & surroundings > Photo (the + beside the library button)", since="0.2.389",
     shot="Tour view", check=_check_add_own, auto=lambda ctx, scene, st: "", order=1720)

stop("asset_picker", OUT, HUB_SET, "Assets window",
     "5 Scene & Render > Background & surroundings: under Environment a strip of small pictures – Factory, Sea, Quay "
     "and the last ones you used – and More…, which opens the Assets window. Its tabs along the top: Materials · "
     "Environments · 360° photos · Props. On the left the sources (Fresing first, then libraries by address, "
     "Company, Department, Mine), Show All / On this PC, a search, + Add my own…; in the middle a picture per item with "
     "its source and licence badge (FAL, CC0, RF, GPL, own) and a download mark when it is not on this PC yet; on the right the picked "
     "item large with its source, licence, real size, May travel and On this PC, and Use / Keep…. A second click on a "
     "picture uses it. Props for scale has a strip of its own.",
     where="5 Scene & Render > Background & surroundings > More… (the Assets window)", since="0.2.425",
     shot="Tour view", check=_check_asset_picker, auto=lambda ctx, scene, st: "", order=1730)


def _check_poly_haven(scene):
    """Task 0509: Poly Haven in the Assets window and "A texture folder…" – reads only and asks the network nothing
    (the tour may run offline): the source is registered, its tabs draw without a request, and a made-up texture
    folder on disk is recognised and turned into a material that is removed again."""
    import tempfile

    import bpy

    from ...core import texture_maps as TM
    from .. import libraries, lib_polyhaven, texture_material
    _check(libraries.can_download("polyhaven"), "Poly Haven is not a source of the Assets window")
    for op in ("library_add_texture", "library_add_texture_size", "polyhaven_resolution"):
        _check(hasattr(bpy.ops.fresing, op), f"the button fresing.{op} is missing")
    old = lib_polyhaven.OPENER
    asked = []
    lib_polyhaven.OPENER = lambda *a, **k: asked.append(a) or (_ for _ in ()).throw(OSError("the tour asks nothing"))
    try:
        for kind in ("hdri", "material", "prop"):
            lib_polyhaven.entries(kind)
    finally:
        lib_polyhaven.OPENER = old
    _check(not asked, "drawing the Poly Haven lists asked the network outside the Assets window")
    with tempfile.TemporaryDirectory() as tmp:
        folder = os.path.join(tmp, "Oak planks 2 m")
        os.makedirs(folder)
        for n in ("oak_planks_diff_2k.png", "oak_planks_rough_2k.png", "oak_planks_disp_2k.png"):
            img = bpy.data.images.new("fr tour tex", 4, 4)
            img.filepath_raw = os.path.join(folder, n)
            img.file_format = "PNG"
            img.save()
            bpy.data.images.remove(img)
        maps = TM.recognise(TM.folder_files(folder))
        _check(not TM.usable(maps), f"the made-up texture folder was not usable: {TM.usable(maps)}")
        size = TM.guess_size(os.path.basename(folder))
        _check(abs(size - 2.0) < 1e-6, f"the real size read from the folder's name is {size} m, not 2 m")
        n_mat = len(bpy.data.materials)
        mat = texture_material.build("fr tour texture", maps, size, pack=False)
        try:
            kinds = sorted({n.bl_idname for n in mat.node_tree.nodes})
            _check("ShaderNodeTexImage" in kinds and "ShaderNodeBump" in kinds, f"the texture's nodes are {kinds}")
        finally:
            for im in [n.image for n in mat.node_tree.nodes if n.bl_idname == "ShaderNodeTexImage" and n.image]:
                bpy.data.images.remove(im)
            bpy.data.materials.remove(mat)
        _check(len(bpy.data.materials) == n_mat, "the tour's test material stayed in the project")
    return f"Poly Haven registered, no request outside the window; {TM.summary(maps)} at {size:g} m"


stop("poly_haven", OUT, HUB_SET, "Poly Haven + texture folders",
     "The Assets window (5 Scene & Render > Background & surroundings > More…) lists Poly Haven as a source on the "
     "360° photos, Materials and Props tabs, each tile labelled \"from Poly Haven\" with the badge CC0. With "
     "Blender's online access off, or a company set-up that switches online sources off, it shows one grey line and "
     "asks nothing. A sky picked there shows 1k · 2k · 4k (2k is set); Use downloads only that one file. On the "
     "Materials tab \"Add my own: a texture folder…\" asks for a folder of pictures (…_diff, …_rough, …_nor_gl …), then "
     "its real size (read from the folder's name, else 1 m) and puts the material in Mine.",
     where="5 Scene & Render > Background & surroundings > More… (Assets window: 360° photos, Materials, Props)",
     since="0.2.433", shot="Tour view", check=_check_poly_haven, auto=lambda ctx, scene, st: "", order=1740)


def _check_use_new_looks(scene):
    """Task 0359: Use the new Fresing looks – reads only (the tour never changes the user's project): the button is
    there, the window's list and its one line why not are worked out, and nothing in the project changed doing so."""
    import bpy

    from ...core import assets_use as use
    from .. import assets, ops_assets
    _check(hasattr(bpy.ops.fresing, "assets_use_new"), "the button Use the new Fresing looks is missing")
    before = (assets.source(scene), assets.version(scene), len(bpy.data.materials), len(bpy.data.node_groups))
    why = ops_assets.why_not(bpy.context)
    rows = use.rows(ops_assets.changes(scene)) if not why else []
    after = (assets.source(scene), assets.version(scene), len(bpy.data.materials), len(bpy.data.node_groups))
    _check(before == after, f"asking what changes changed the project: {before} -> {after}")
    if why:
        return f"not offered here: {why}"
    return "; ".join(r.text for r in rows) or "nothing to change in this project"


stop("assets_use_new", OUT, HUB_SET, "Use the new Fresing looks",
     "Fresing > Use the new Fresing looks… opens a window with two small pictures from the camera – Now and With the "
     "new looks – and the list of what changes (groups, world, environment, props, or \"3 looks have a newer "
     "version\"). Cancel: nothing in the project changed. OK: a backup is saved first, then the project takes the "
     "pack's looks; every group keeps its own colour, wear and rust. Ctrl+Z brings the old looks back. With no pack on "
     "this PC the button is greyed and says why; in the Client view it is not offered.",
     where="Fresing menu > Use the new Fresing looks…; Fresing Settings > Assets; 3 Looks (a one-line hint)",
     since="0.2.307", shot="Tour view", check=_check_use_new_looks, auto=lambda ctx, scene, st: "", order=1750)


def _check_locations(scene):
    """Task 0272: Locations and Exports in Fresing Settings – what the tour reads only (the user's own folders and
    set-ups are never changed by the tour): both tabs draw, every kind has its folders, every output has its folder,
    and a set-up file made in a temporary folder reads back with its change list."""
    import bpy
    import tempfile

    from ...core import locations as L
    from .. import locations, ui_settings
    drawn = ui_settings.draw_all(bpy.context)
    _check("locations" in drawn and "exports" in drawn, f"only these tabs draw: {', '.join(drawn)}")
    for op in ("loc_setup_add", "loc_setup_save", "loc_folder_add", "loc_place_add", "out_place"):
        _check(hasattr(bpy.ops.fresing, op), f"the button fresing.{op} is missing")
    folders = {k.key: locations.folders(k.key, include_off=True) for k in L.KINDS}
    _check(all(folders.values()), "a kind has no folder: " + ", ".join(k for k, v in folders.items() if not v))
    _check(bool(locations.output_dir(scene)), "the outputs have no folder")
    with tempfile.TemporaryDirectory(prefix="fr_tour_setup ") as tmp:
        a, b = os.path.join(tmp, "Ours.frsetup"), os.path.join(tmp, "Ours renamed.frsetup")
        L.write_setup(a, L.Setup(id="tour", name="Ours", version=1))
        L.write_setup(b, L.Setup(id="tour", name="Ours", version=2, locations={"logos": ["\\\\server\\Logos"]}))
        lines = L.changes(L.read_setup(a), L.read_setup(b))
    _check("Version 1 → 2" in lines, f"a renamed newer set-up gave {lines}")
    return (f"{len(L.KINDS)} kinds, {sum(len(v) for v in folders.values())} folders; "
            f"{len(locations.places())} export places; {len(locations.setups())} set-ups")


stop("locations", OUT, HUB_SET, "Locations and Exports",
     "Fresing > Settings…, the tabs Locations and Exports. Locations: Set-up files at the top (Add a set-up file…, "
     "Save as a set-up file…), Different from standard, then a fold per kind (STEP models, Materials, Logos …) with "
     "its folders – each with its badge (Company, Department, Mine). Exports: the export places, the default one "
     "ticked, Also save a copy to. 5 Scene & Render > Render image > Files: Save to shows the project's place.",
     where="Fresing menu > Settings… > Locations, Exports", since="0.2.210",
     shot="Tour view", check=_check_locations, auto=lambda ctx, scene, st: "", order=1760)


def _check_fr_mark(scene):
    """Task 0279: the Fr mark in place of Blender's logo, its menu's lines."""
    from .. import ui_topbar
    _check(ui_topbar.mark_shown(), "Blender's logo is still drawn at the left of the top bar")
    e = ui_topbar.mark_entries()
    _check(e == ["fresing.about", "fresing.settings", "TOPBAR_MT_blender"], f"the Fr menu's lines: {e}")
    for idname in e[:2]:
        _check(ui_topbar._has(idname), f"the operator {idname} is missing")
    return "Fr mark; menu: About Fresing Render…, Fresing Settings…, Blender"


stop("fr_mark", OUT, HUB_SET, "The Fr mark in the top bar",
     "At the far left of the top bar stands the green and white Fr mark (no Blender logo). Click it: a short menu "
     "with About Fresing Render…, Fresing Settings… and, under a line, Blender with Blender's own menu (Splash Screen, "
     "About Blender …). Switch the workspace (Full access, the Client view): the Fr mark stays.",
     where="the top bar, far left", since="0.2.209",
     shot="Tour view", check=_check_fr_mark, auto=lambda ctx, scene, st: "", order=1770)


def _check_learn(scene):
    """Learn as you go (task 0208): its buttons, the menu line, and its rules on a made-up user (the user's own usage
    file is never touched by the tour)."""
    import bpy

    from ...core import learning as L
    from ...core import places
    from ...core import usage as core
    from .. import ui_topbar
    for op in ("learn_show", "learn_add", "learn_add_new", "learn_done", "learn_remove", "learn_next", "learn_window"):
        _check(hasattr(bpy.ops.fresing, op), f"the button fresing.{op} is missing")
    _check("fresing.learn_window" in ui_topbar.entries(), "My learning list… is not in the Fresing menu")
    s = core.fresh()
    for _ in range(3):
        core.count_click(s, "fresing.turntable", core.function_for("fresing.turntable"), today="2026-11-01")
    s["sessions"] = core.THRESHOLD_DEFAULT
    panel = core.declutter_candidate(s, set(core.F.FUNCTIONS), set(), titles=set(places.PLACES))
    fid = L.target_of_panel(panel)
    _check(bool(fid), f"the question about '{panel}' has nothing to teach")
    _check(L.add(s, fid), "a function does not go on the learning list")
    got = []
    for day in ("2026-11-02", "2026-11-03", "2026-11-04"):
        got += core.count_click(s, "x", fid, today=day)
    _check(got == [fid] and L.find(s, fid)["done"], "a function used on 3 days is not ticked by itself")
    nxt = L.candidates(s, set(core.F.FUNCTIONS), set())
    _check(bool(nxt), "no 'next to learn' for a user of the turntable")
    return f"'{L.one_line(fid)}' taught, listed and ticked after 3 days; next to learn: '{L.one_line(nxt[0][0])}'"


stop("learn", OUT, HUB_SET, "Learn as you go",
     "An unused panel's question (after 10 starts) offers Show me in the guide, Show me in the Learning hub and Add to my "
     "learning list beside Hide it (the Show me buttons leave the question open, with a tick, and do not list the function). Fresing > My learning list… shows the list: Guide, Tour, Done and a cross for each "
     "function, ticked by itself after you used it on 3 days. Right-click a button of any function > Add to my "
     "learning list. After an update, What's new has Add the new functions to my learning list. The What's next card "
     "may have one quiet line \"Next to learn: …\" with Learn and Not interested. My learning list opens in a window "
     "of its own that stays open beside your work; Esc with the mouse over it closes it.",
     where="Fresing menu > My learning list…; the question and the What's next card on the left panel",
     since="0.2.160", changed="0.2.232", shot="Tour view", check=_check_learn, auto=lambda ctx, scene, st: "",
     order=1780)


def _check_lessons(scene):
    """Lessons (task 0230): the Learn window, the two lessons, and the hub made of the crane lesson's steps."""
    import bpy

    from ...core import functions
    from .. import lesson, ui_topbar
    for op in ("learn_lessons", "lesson_start", "lesson_next", "lesson_do", "lesson_back", "lesson_stop"):
        _check(hasattr(bpy.ops.fresing, op), f"the button fresing.{op} is missing")
    _check("fresing.learn_lessons" in ui_topbar.entries(), "Learn… is not in the Fresing menu")
    for lid in ("crane", "mill", "weather"):
        les = lesson.LESSONS.get(lid)
        _check(les is not None, f"the {lid} lesson is missing")
        for k, st in enumerate(les.steps, 1):
            _check(st.function in functions.FUNCTIONS, f"{lid} step {k}: unknown function {st.function}")
    les = lesson.LESSONS[HUB_SET]
    # Task 0450: the hub opens with an empty queue (the queue stop adds its jobs at Go), so the lesson's queue step is
    # not "done" in it by design; the animation Build is the one other step the tour leaves open.
    steps = [st for st in les.steps if st.function != "queue.still"]
    done = sum(1 for st in steps if lesson.is_done(scene, st))
    _check(done >= len(steps) - 1, f"only {done} of the crane lesson's {len(steps)} steps are in this project")
    basics = lesson.in_chapter(lesson.BASICS)
    _check(len(basics) == len(BASICS_LESSONS), f"the Basics chapter has {len(basics)} lessons, not {len(BASICS_LESSONS)}")
    ws = lesson.in_chapter(lesson.WORKSPACES)
    return (f"crane lesson {len(les.steps)} steps ({done} done in this project), mill lesson "
            f"{len(lesson.LESSONS['mill'].steps)} steps, weather lesson {len(lesson.LESSONS['weather'].steps)} steps, "
            f"Basics {len(basics)} lessons, Workspaces {len(ws)} lessons")


stop("lessons", OUT, HUB_SET, "Learn: Show me, Build it",
     "Fresing > Learn… starts with Basics – seven short lessons on the test crane: how the app works, move the view, "
     "select, move and turn a model, a camera and a saved view, animate the camera, render a picture – then the sample "
     "projects, then Workspaces (one short lesson each). Crane, Milling a slot and Weather have three buttons: View "
     "opens this Learning hub at the set, Show me opens a new project with the plain model and the app does each step "
     "itself – the "
     "button glows, a card beside the part says what happens, Next goes on (or tick Play on) – and Build it yourself "
     "lets you do each step: it goes on by itself once the project shows the step done. The other sets say 'Lesson "
     "coming'. Learn… is a window of its own: click in the main window and it stays open, drag it onto another "
     "screen, close it with Close or its X.",
     where="Fresing menu > Learn…; the Learning hub switch and the Lesson panel on the left panel",
     since="0.2.189", changed="0.2.349", shot="Tour view", check=_check_lessons, auto=lambda ctx, scene, st: "",
     order=1790)
