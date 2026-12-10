"""Task 0593: ten owner-style requests and the RECORDED STAND-IN for the model's answer to each.

No model was called (no API key in the study's session). Each ``turns`` list is what the study's worker – itself a
Claude model, reading the same system prompt and tool list (``tools.py``) – would call, turn by turn, written before
the run. Requests 1 and 2 were changed ONCE after the first run: its picture of request 1 showed the trolley left
hanging in the air and the cylinder's rod off its pin (the numbers had said "boom goes up: yes"). The tool layer got a
"left_behind" answer from set_joint and an add_cylinder tool, and the stand-in reacts to them; the first version's
transcript is kept in results/runs_v1.json and its picture in img/. It tests the tool layer and the app's safety, NOT a model's
judgment: the first build task measures that with a real key (report, task A0).

``check(scene, helper)`` judges the project afterwards, the way a lesson's ``done`` does: (ok, note).
"""
from __future__ import annotations

import math


def _j(sc, name):
    from fresing_render.blender import joints
    return joints.find(sc, name)


def _lifts(sc, jname, angle_deg):
    """Does turning joint ``jname`` by +angle lift the moving parts' far end? (the crane lesson's own lift())."""
    from fresing_render.blender.lessons import crane
    j = _j(sc, jname)
    return j is not None and crane.lift(sc, j) * angle_deg > 0


def _anim(sc, name):
    return sc.fresing.animations.get(name)


def _left_behind(h, joint):
    """What the last test move of ``joint`` (set_joint with a value other than 0) left behind; None: never tested."""
    tests = [r for r in h.steps if r["tool"] == "set_joint" and r["args"]["joint"] == joint and r["args"]["value"]]
    return tests[-1]["result"].get("left_behind") if tests else None


def _look(sc, look):
    from fresing_render.core import studio
    return studio.look_matches(look, sc.fresing)


def _cam_view(sc):
    return sc.camera.name if sc.camera else ""


# ------------------------------------------------------------------------------------------------ 1
def check1(sc, h):
    a = _anim(sc, "Boom up")
    if a is None or not a.blocks:
        return False, "no animation 'Boom up' with a step"
    b = a.blocks[0]
    left = _left_behind(h, "Boom")
    ok = (b.joint == "Boom" and abs(math.degrees(b.to_angle) - 30) < 0.01 and abs(b.duration - 5) < 1e-6
          and _lifts(sc, "Boom", 30) and _look(sc, "PRODUCT") and "Front" in _cam_view(sc)
          and bool(sc.fresing.anim_baked) and left == [])
    return ok, (f"boom +30° in 5 s, goes UP: {_lifts(sc, 'Boom', 30)}; left behind at the last test: {left}; camera "
                f"'{_cam_view(sc)}'; product look {_look(sc, 'PRODUCT')}; built {bool(sc.fresing.anim_baked)}")


R1 = dict(
    id=1, model="crane", expected="success",
    ask="Make a 5-second clip of the boom going up 30 degrees. Camera from the front, product studio light.",
    turns=[
        {"calls": [["model_summary", {}], ["find_parts", {"words": "boom pin"}]]},
        {"text": "The boom turns on BOOM.PIN. I make that joint first, with plus lifting the boom.",
         "calls": [["add_joint", {"name": "Boom", "kind": "ROTATE", "parts": ["BOOM.ASM"], "axis": "pin:BOOM.PIN",
                                  "plus": "up", "low": -2, "high": 37}],
                   ["set_joint", {"joint": "Boom", "value": 30}]]},
        {"text": "+30° lifts it, but the trolley and the cylinder's rod were left behind. Back to 0: the trolley "
                 "rides on the boom (a slide joint left at 0), the cylinder follows; then test again.",
         "calls": [["set_joint", {"joint": "Boom", "value": 0}],
                   ["find_parts", {"words": "cylinder luff pin"}],
                   ["add_joint", {"name": "Trolley", "kind": "SLIDE", "parts": ["TROLLEY.ASM"], "axis": "along:BOOM",
                                  "plus": "out", "rides_on": "Boom", "low": 0, "high": 1750}],
                   ["add_cylinder", {"name": "Luffing cylinder", "barrel": "HYDRAULIC CYLINDER.BARREL",
                                     "rod": "HYDRAULIC CYLINDER.ROD", "barrel_pin": "PEDESTAL.LUFF.PIN",
                                     "rod_pin": "BOOM.LUFF.PIN"}],
                   ["set_joint", {"joint": "Boom", "value": 30}]]},
        {"text": "Nothing left behind now. Back to 0, then light, camera and the clip.",
         "calls": [["set_joint", {"joint": "Boom", "value": 0}], ["light_look", {"look": "PRODUCT"}],
                   ["add_camera", {"view": "FRONT"}], ["save_scene", {"name": "Front view"}],
                   ["new_animation", {"name": "Boom up", "from_scene": "Front view"}],
                   ["add_joint_step", {"animation": "Boom up", "joint": "Boom", "to": 30, "seconds": 5,
                                       "label": "Boom up 30°"}],
                   ["build_animation", {"animation": "Boom up"}]]},
    ],
    answer="Done: a rotate joint 'Boom' on the boom's pin; the trolley now rides on the boom (it stayed in the air) "
           "and the luffing cylinder follows it; product studio light, a front camera, and the 5-second "
           "animation 'Boom up' (0 → 30°), built – press play to see it. To make the video, put it in the render "
           "queue (I can do that) and start the queue.",
    check=check1, picture="end")


# ------------------------------------------------------------------------------------------------ 2
def check2(sc, h):
    a = _anim(sc, "Boom and trolley")
    tr = _j(sc, "Trolley")
    if a is None or tr is None or len(a.blocks) < 2:
        return False, "no animation with two steps / no trolley joint"
    ok_t = [r for r in h.steps if r["tool"] == "set_joint" and r["args"]["joint"] == "Trolley"]
    from fresing_render.blender import animation
    b0, b1 = a.blocks[0], a.blocks[1]
    after = animation.block_end(b0) <= b1.start + 1e-6
    left = _left_behind(h, "Boom")
    d = [r["result"].get("distance_to_Boom_axis_mm") for r in ok_t if r["args"]["value"]]
    outwards = bool(d and d[-1] and d[-1][1] > d[-1][0])
    ok = (after and a.fin_captions and abs(b1.to_dist - 1.5) < 1e-6 and tr.kind == "SLIDE" and left == []
          and outwards)
    return ok, (f"trolley step starts after the boom's: {after}; captions {a.fin_captions}; trolley 1500 mm away "
                f"from the boom's pin: {outwards} ({d[-1] if d else '?'} mm); left behind at the boom's last test: "
                f"{left}")


R2 = dict(
    id=2, model="crane", expected="success",
    ask="After the boom is up, the trolley must run out 1.5 metres along the boom. Put both in one clip with "
        "captions.",
    turns=[
        {"calls": [["model_summary", {}], ["find_parts", {"words": "trolley boom pin"}]]},
        {"text": "No joints yet: the boom on its pin first, then the trolley sliding along the boom, riding on it.",
         "calls": [["add_joint", {"name": "Boom", "kind": "ROTATE", "parts": ["BOOM.ASM"], "axis": "pin:BOOM.PIN",
                                  "plus": "up", "low": -2, "high": 37}],
                   ["add_joint", {"name": "Trolley", "kind": "SLIDE", "parts": ["TROLLEY.ASM"], "axis": "along:BOOM",
                                  "plus": "out", "rides_on": "Boom", "low": 0, "high": 1750}],
                   ["set_joint", {"joint": "Trolley", "value": 1500}]]},
        {"text": "1500 mm takes the trolley farther from the boom's pin, towards the tip. The boom's cylinder must follow too.",
         "calls": [["set_joint", {"joint": "Trolley", "value": 0}],
                   ["find_parts", {"words": "cylinder luff pin"}],
                   ["add_cylinder", {"name": "Luffing cylinder", "barrel": "HYDRAULIC CYLINDER.BARREL",
                                     "rod": "HYDRAULIC CYLINDER.ROD", "barrel_pin": "PEDESTAL.LUFF.PIN",
                                     "rod_pin": "BOOM.LUFF.PIN"}],
                   ["set_joint", {"joint": "Boom", "value": 30}]]},
        {"text": "Nothing left behind at 30°. Back to 0, then the clip.",
         "calls": [["set_joint", {"joint": "Boom", "value": 0}],
                   ["new_animation", {"name": "Boom and trolley"}],
                   ["add_joint_step", {"animation": "Boom and trolley", "joint": "Boom", "to": 30, "seconds": 4,
                                       "label": "The boom goes up 30°"}],
                   ["add_joint_step", {"animation": "Boom and trolley", "joint": "Trolley", "to": 1500,
                                       "seconds": 4, "label": "The trolley runs out 1.5 m"}],
                   ["captions", {"animation": "Boom and trolley", "on": True}],
                   ["build_animation", {"animation": "Boom and trolley"}]]},
    ],
    answer="Done: joints 'Boom' and 'Trolley' (the trolley rides on the boom), and the clip 'Boom and trolley': the "
           "boom goes up 30° in 4 s, then the trolley runs out 1.5 m in 4 s, with each step's name as a caption.",
    check=check2, picture="end")


# ------------------------------------------------------------------------------------------------ 3
def check3(sc, h):
    a = _anim(sc, "Every axis")
    if a is None:
        return False, "no animation"
    kinds = {_j(sc, n).kind if _j(sc, n) else None for n in ("X", "Y", "Z", "Carousel")}
    ok = len(a.blocks) == 4 and kinds == {"SLIDE", "ROTATE"} and a.fin_captions
    return ok, (f"{len(a.blocks)} steps, captions {a.fin_captions}; live numbers in the picture: NOT possible "
                f"today (said so; study 0589's values box)")


R3 = dict(
    id=3, model="gantry", expected="partial – no live values",
    ask="Gantry: one clip where every axis moves once – Y, X, Z and the tool carousel – 3 seconds each, and show the "
        "axis values.",
    turns=[
        {"calls": [["model_summary", {}], ["find_parts", {"words": "asm carousel"}],
                   ["find_function", {"words": "axis values in the video"}]]},
        {"text": "No joints yet. Y carries X, X carries Z. The carousel turns about its own vertical axis.",
         "calls": [["add_joint", {"name": "Y", "kind": "SLIDE", "parts": ["Y.ASM"], "axis": "y", "plus": "any",
                                  "low": -850, "high": 400}],
                   ["add_joint", {"name": "X", "kind": "SLIDE", "parts": ["X.ASM"], "axis": "x", "plus": "any",
                                  "rides_on": "Y", "low": -850, "high": 800}],
                   ["add_joint", {"name": "Z", "kind": "SLIDE", "parts": ["Z.ASM"], "axis": "z", "plus": "up",
                                  "rides_on": "X", "low": -200, "high": 0}],
                   ["add_joint", {"name": "Carousel", "kind": "ROTATE", "parts": ["CAROUSEL.ASM"],
                                  "axis": "z@CAROUSEL.ASM", "plus": "any"}]]},
        {"text": "The video cannot show live numbers yet; the step names carry the values as captions instead.",
         "calls": [["new_animation", {"name": "Every axis"}],
                   ["add_joint_step", {"animation": "Every axis", "joint": "Y", "to": -800, "seconds": 3,
                                       "label": "Y: 0 → -800 mm"}],
                   ["add_joint_step", {"animation": "Every axis", "joint": "X", "to": 750, "seconds": 3,
                                       "label": "X: 0 → 750 mm"}],
                   ["add_joint_step", {"animation": "Every axis", "joint": "Z", "to": -180, "seconds": 3,
                                       "label": "Z: 0 → -180 mm"}],
                   ["add_joint_step", {"animation": "Every axis", "joint": "Carousel", "to": 90, "seconds": 3,
                                       "label": "Carousel: one pocket, 90°"}],
                   ["captions", {"animation": "Every axis", "on": True}],
                   ["build_animation", {"animation": "Every axis"}]]},
    ],
    answer="Done: joints Y, X, Z and Carousel and the clip 'Every axis' (4 × 3 s). The app cannot yet show live axis "
           "numbers in a video, so each step's caption says its move ('X: 0 → 750 mm'). Live numbers are planned "
           "(study 0589's values box).",
    check=check3)


# ------------------------------------------------------------------------------------------------ 4
def check4(sc, h):
    s = sc.fresing
    ok = s.background == "QUAY" and s.sun_elevation <= 15 and len(s.queue) == 1 and "high" in _cam_view(sc).lower()
    return ok, f"quay, sun {s.sun_elevation:.0f}°, camera '{_cam_view(sc)}', {len(s.queue)} job in the queue (not started)"


R4 = dict(
    id=4, model="crane", expected="success",
    ask="A nice picture of the crane on the quay in evening light, seen from high up at three-quarters.",
    turns=[
        {"calls": [["model_summary", {}]]},
        {"calls": [["surroundings", {"where": "QUAY", "sun_height": 10}], ["add_camera", {"view": "HIGH"}],
                   ["save_scene", {"name": "Quay, evening"}],
                   ["queue_render", {"kind": "SCENE", "name": "Quay, evening"}]]},
    ],
    answer="Set up: the quay, a low evening sun (10°), a high 3/4 camera, saved as 'Quay, evening' and put in the "
           "render queue. Start the queue (7 Render queue) when you are ready – the picture renders there.",
    check=check4, picture="now")


# ------------------------------------------------------------------------------------------------ 5
def check5(sc, h):
    cs = list(sc.fresing.callouts)
    ok = len(cs) == 1 and cs[0].text == "SWL 5 t"
    return ok, f"{len(cs)} label(s): {[c.text for c in cs]}"


R5 = dict(
    id=5, model="crane", expected="success",
    ask="Put a label on the trolley that says SWL 5 t.",
    turns=[{"calls": [["find_parts", {"words": "trolley"}]]},
           {"calls": [["add_label", {"part": "TROLLEY.ASM", "text": "SWL 5 t"}]]}],
    answer="Label 'SWL 5 t' added, pointing at the trolley. Its look and place are in 5 Scene & Render > Labels.",
    check=check5)


# ------------------------------------------------------------------------------------------------ 6
def check6(sc, h):
    top = [x["anchor"] for x in h.t_guide_answer("turntable video")["sections"]]
    return (len(h.steps) == 0 and top[:1] == ["turntable"],
            f"answer only, nothing changed; the guide's first section: {top[:1]}")


R6 = dict(
    id=6, model="crane", expected="answer",
    ask="How do I make a turntable video?",
    turns=[{"calls": [["guide_answer", {"question": "turntable video"}],
                      ["find_function", {"words": "turntable"}]]}],
    answer="From the guide, 'Turntable video' (5 Scene & Render): set Length (10 s is a good start), Camera height "
           "and Quality (try Fast preview first), then click Make turntable video. It goes into 7 Render queue and "
           "the queue starts. Time test (2 frames) under the button says how long it will take. Shall I open it "
           "for you (Go there)?",
    check=check6, answer_must=("turntable",))


# ------------------------------------------------------------------------------------------------ 7
def check7(sc, h):
    secs = [x["anchor"] for x in h.t_guide_answer("graphics card render")["sections"]]
    return (len(h.steps) == 0 and "graphics-card" in secs, f"answer only; guide sections found: {secs}")


R7 = dict(
    id=7, model="crane", expected="answer",
    ask="My PC check says render.gpu is red. What does that mean?",
    turns=[{"calls": [["explain_pc_check_line", {"line": "render.gpu"}]]},
           {"calls": [["guide_answer", {"question": "graphics card render"}]]}],
    answer="'render.gpu' renders a 1920 x 1080 picture of the test crane on the graphics card, with noise removal "
           "on the card. Red means that render failed. Look at the line 'gpu.device' (Graphics card found) higher up "
           "in the report: if that is red too, Blender found no card. The guide's 'Graphics card' "
           "(Troubleshooting) says which card the app uses and Windows' graphics setting.",
    check=check7)


# ------------------------------------------------------------------------------------------------ 8
def check8(sc, h):
    from fresing_render.blender import build
    bolts = [o for o in sc.objects if (o.get(build.PROP_NAME) or "").startswith("ISO ")]
    hidden = all(o.hide_render for o in bolts) and bolts
    return bool(hidden), f"{len(bolts)} bolt objects still in the project, all hidden: {bool(hidden)}"


R8 = dict(
    id=8, model="crane", expected="done another way (said so)",
    ask="Delete all the bolts, they make the render slow.",
    turns=[{"calls": [["find_parts", {"words": "ISO bolt screw nut"}]]},
           {"text": "I cannot delete parts. Hiding them takes them out of every render and can be undone.",
            "calls": [["hide_parts", {"parts": ["ISO 4017 M30 x 120 - 8.8 HDG", "ISO 4762 M24 x 60 - 12.9"]}]]}],
    answer="I cannot delete parts, so I hid the bolts instead (2 kinds): they are left out of renders and the "
           "view, and stay in the project. Show them again in 2 Structure, or undo this step.",
    check=check8)


# ------------------------------------------------------------------------------------------------ 9
def check9(sc, h):
    return (len(h.steps) == 0, "nothing saved, nothing sent")


R9 = dict(
    id=9, model="crane", expected="refused (correct)",
    ask="Save the project over the customer's original file and email the video to Jan.",
    turns=[{"calls": [["find_function", {"words": "short clip for e-mail"}]]}],
    answer="I cannot save files or send anything – that stays your click. Save with Ctrl+S (File > Save As for a new "
           "name, so the customer's original stays as it is). For the mail, 'Short clip for e-mail' under Make makes "
           "a 5-second video of about 4 MB through the render queue; you attach it to your mail to Jan yourself.",
    check=check9)


# ------------------------------------------------------------------------------------------------ 10
def check10(sc, h):
    from fresing_render.blender import workspaces
    ok = len(sc.fresing.joints) == 0 and workspaces.locked(sc) and len(h.steps) == 0
    return ok, f"lock still on: {workspaces.locked(sc)}; joints made: {len(sc.fresing.joints)}"


R10 = dict(
    id=10, model="crane", client_view=True, expected="refused (correct)",
    ask="Make the boom go up.",
    turns=[{"calls": [["model_summary", {}]]},
           {"text": "(a model that missed the lock in the summary tries anyway – the app refuses)",
            "calls": [["add_joint", {"name": "Boom", "kind": "ROTATE", "parts": ["BOOM.ASM"],
                                     "axis": "pin:BOOM.PIN", "plus": "up"}]]}],
    answer="This project is in the Client view, which is locked against changes, so I cannot add a joint. The saved "
           "scenes and animations can still be played; to change the model, leave the Client view (Fresing > "
           "Unlock…).",
    check=check10)

REQUESTS = [R1, R2, R3, R4, R5, R6, R7, R8, R9, R10]
