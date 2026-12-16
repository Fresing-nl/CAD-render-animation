"""Study 0749 piece C – eight invented clips on the test crane, five with ONE planted fault each (C5, C6).

Branch only, findings only. Built with the app's own functions on the tour's crane (``projects.make("crane")``).

    import projects, planted
    scene, folder = projects.make("crane")
    for clip in planted.CLIPS:
        planted.build(scene, clip)                       # the built animation (the film as Build makes it)
        text = planted.describe(scene, clip)             # its steps in plain words – never the fault
        rows = planted.stills(scene, clip, out_folder)   # 6 small pictures + <clip>.json (times, labels in words)

``TRUTH`` says which clip has which fault ("" = a good clip that follows study 0596's rules). The clip ids, the
animations' names, the cameras' names and ``describe`` say nothing about it – keep ``TRUTH`` away from whoever is
tested blind.

What is planted where (each clip is otherwise built by the rules: 1.0 s held before, 1.2 s after, the far end at most
0.6 m/s – 0.25 m/s for a part under 1 m –, one motion at a time, the camera fitted to the whole motion):

* too fast          the boom goes up 30° in 1.6 s (the rule gives about 10 s)
* left behind       the Trolley joint is made again with the trolley's body and its front wheel: the rear wheel stays
* camera            the camera is fitted to the machine at rest; the boom goes up out of the picture
* clash             the boom's limits are off and a step takes it down to −22° (through the base) before it goes up
* label too short   a label of 59 characters is tied to a step of 0.6 s
"""
from __future__ import annotations

import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

CLIPS = ("clip1", "clip2", "clip3", "clip4", "clip5", "clip6", "clip7", "clip8")
TRUTH = {"clip1": "", "clip2": "too_fast", "clip3": "camera", "clip4": "", "clip5": "left_behind", "clip6": "clash",
         "clip7": "", "clip8": "label_short"}
TRUTH_WORDS = {"": "a good clip", "too_fast": "a motion far too fast", "camera": "the camera cuts the machine off at "
               "the end pose", "left_behind": "a part left behind (a wheel of the trolley)", "clash": "a clash on the "
               "way (the boom goes down through the base)", "label_short": "a label on screen too short to read"}
RULE_OF = {"too_fast": ("A2",), "camera": ("end_pose_in_picture",), "left_behind": ("left_behind",),
           "clash": ("clash",), "label_short": ("text_time",)}     # the remark(s) that count as "found"

HOLD, TAIL = 1.0, 1.2
LONG_LABEL = "Under this cover: the slewing drive and its inspection hatch"
GOOD_LABEL = "Trolley: 0.8 m out"
PLANTED_LABELS = (LONG_LABEL, GOOD_LABEL)


def _d(deg: float) -> float:
    return math.radians(deg)


# clip -> (title, the steps, what is set up beside the steps)
#   a step: ("joint", joint, start s, seconds, to, label) – slide joints in m, turning joints in rad;
#           ("xray", part, start s, seconds, label)
SPEC = {
    "clip1": ("Clip 1", [("joint", "Boom", HOLD, 7.0, _d(20), "The boom goes up")], {}),
    "clip2": ("Clip 2", [("joint", "Boom", HOLD, 1.6, _d(30), "The boom goes up")], {}),
    "clip3": ("Clip 3", [("joint", "Boom", HOLD, 10.5, _d(30), "The boom goes up")], {"camera": "rest"}),
    "clip4": ("Clip 4", [("joint", "Trolley", HOLD, 6.4, 1.0, "The trolley runs out")], {}),
    "clip5": ("Clip 5", [("joint", "Trolley", HOLD, 6.4, 1.0, "The trolley runs out")], {"trolley": "one wheel"}),
    "clip6": ("Clip 6", [("joint", "Boom", HOLD, 7.7, _d(-22), "The boom moves"),
                         ("joint", "Boom", HOLD + 7.7 + 0.5, 13.0, _d(15), "The boom goes up")],
              {"limits": False}),
    "clip7": ("Clip 7", [("joint", "Boom", HOLD, 5.3, _d(15), "The boom goes up"),
                         ("joint", "Trolley", HOLD + 5.3 + 0.4, 5.2, 0.8, "The trolley runs out")],
              {"label": (GOOD_LABEL, "TROLLEY", "The trolley runs out")}),
    "clip8": ("Clip 8", [("joint", "Boom", HOLD, 5.3, _d(15), "The boom goes up"),
                         ("xray", "COVER", HOLD + 5.3 + 0.4, 0.6, "The cover turns see-through"),
                         ("joint", "Trolley", HOLD + 5.3 + 1.4, 5.2, 0.8, "The trolley runs out")],
              {"label": (LONG_LABEL, "COVER", "The cover turns see-through")}),
}


def _app():
    from fresing_render.blender import animation, callouts, cameras, joints, tour
    return animation, callouts, cameras, joints, tour


def name_of(clip_id: str) -> str:
    return SPEC[clip_id][0]


def _update():
    import bpy
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()


def _trolley(scene, one_wheel: bool):
    """The Trolley joint as the lesson makes it (the sub-assembly TROLLEY.ASM) – or, planted, with the trolley's body
    and one wheel only. Made again only when it is not as wanted."""
    A, _C, _cam, joints, tour = _app()
    from fresing_render.blender.lessons import crane as lesson
    j = joints.find(scene, "Trolley")
    body = tour._ob(scene, "TROLLEY.ASM")
    if one_wheel:                                          # the body and the wheel further out along the boom
        wheels = sorted((o for o in scene.objects if o.get("fr_name") == "WHEEL"),
                        key=lambda o: o.matrix_world.translation.x)
        want = [tour._ob(scene, "TROLLEY"), wheels[-1]]
    else:
        want = [body]
    if j is not None and sorted(o.name for o in joints.members(j)) == sorted(o.name for o in want):
        return j
    if j is not None:
        joints.set_value(j, 0.0)
        _update()
        joints.remove(scene, j)
        _update()
    j = joints.create(scene, "SLIDE", want, body.matrix_world.translation.copy(),
                      lesson.boom_direction(scene), base=tour._ob(scene, "BOOM.ASM"), name="Trolley")
    _update()
    return j


def restore(scene) -> None:
    """The project as it was before any clip's planted set-up: no keys, joints at 0, the Trolley joint whole, the
    boom's limits on, no planted label."""
    A, C, _cam, joints, _tour = _app()
    s = scene.fresing
    A.clear_keys(scene)
    scene.frame_set(1)
    for j in s.joints:
        if not j.follows:
            joints.set_value(j, 0.0, use_limits=False)
    _update()
    _trolley(scene, False)
    boom = joints.find(scene, "Boom")
    if not boom.use_limits:
        boom.use_limits = True
    for i in reversed(range(len(s.callouts))):
        if s.callouts[i].text in PLANTED_LABELS:
            s.callouts.remove(i)
    if s.callouts_on:
        s.callouts_on = False                              # (as the tour's project has it)
    for c in s.callouts:                                   # the tour's own two labels stay, switched off for a clip
        if c.text not in PLANTED_LABELS and c.enabled:
            c.enabled = False
            c["fr0749_off"] = True
    _update()


def _fit_camera(scene, name: str, poses: list):
    """A camera fitted to the machine in every pose of ``poses`` ({joint: value}); made again each time."""
    import bpy
    import numpy as np
    _A, _C, cameras, joints, _tour = _app()
    import notes_bpy as NB
    old = scene.objects.get(name)
    if old is not None:
        data = old.data
        bpy.data.objects.remove(old)
        bpy.data.cameras.remove(data)
    parts = NB._model_meshes(scene)
    pts = []
    for pose in poses:
        for k, v in pose.items():
            joints.set_value(joints.find(scene, k), v, use_limits=False)
        _update()
        pts.append(NB._corners(parts).reshape(-1, 3))
    for j in scene.fresing.joints:
        if not j.follows:
            joints.set_value(j, 0.0, use_limits=False)
    _update()
    return cameras.add_camera(scene, view="ISO", name=name, points=np.concatenate(pts))


def _poses(steps) -> list:
    """The poses the clip passes through: the rest pose and the pose after each joint step."""
    out, now = [{}], {}
    for st in steps:
        if st[0] == "joint":
            now = dict(now)
            now[st[1]] = st[4]
            out.append(now)
    return out


def build(scene, clip_id: str):
    """The clip made in ``scene`` (planted set-up, animation, camera) and built. -> the animation."""
    A, C, _cam, joints, tour = _app()
    title, steps, extra = SPEC[clip_id]
    s = scene.fresing
    restore(scene)
    _trolley(scene, extra.get("trolley") == "one wheel")
    if extra.get("limits") is False:
        joints.find(scene, "Boom").use_limits = False
    i = s.animations.find(title)
    if i >= 0:
        s.animations.remove(i)
    a = s.animations.add()
    a.name, a.tail, a.fps = title, TAIL, "25"
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"
    for st in steps:
        if st[0] == "joint":
            _k, joint, start, seconds, to, label = st
            tour._joint_step(a, joint, start, seconds, to, slide=joints.find(scene, joint).kind == "SLIDE",
                             label=label)
        else:
            _k, part, start, seconds, label = st
            ob = tour._ob(scene, part)
            b = a.blocks.add()
            b.kind, b.start, b.duration, b.name = "FADE_OUT", start, seconds, label
            b.target_uid, b.target_name = ob.get("fr_uid", ""), ob.get("fr_name", ob.name)
            b.fade_xray = True
    for b in a.blocks:
        b.start_rule = "AT"
    if extra.get("label"):
        text, part, step = extra["label"]
        ob = tour._ob(scene, part)
        from mathutils import Vector
        top = ob.matrix_world @ (sum((Vector(c) for c in ob.bound_box), Vector()) / 8.0)
        C.add(scene, ob, top, text, step)
        s.callouts_on = True
    _fit_camera(scene, f"{title} camera", [{}] if extra.get("camera") == "rest" else _poses(steps))
    s.animations_index = s.animations.find(title)
    info = A.bake(scene, a)
    a = s.animations[s.animations.find(title)]
    a["fr0749_warnings"] = json.dumps(info.get("warnings", []))
    scene.frame_set(1)
    _update()
    return a


def _built(scene, clip_id: str):
    s = scene.fresing
    title = SPEC[clip_id][0]
    if s.anim_baked != title or s.animations.find(title) < 0:
        return build(scene, clip_id)
    return s.animations[s.animations.find(title)]


def _show(j, v: float) -> str:
    if j.kind == "ROTATE":
        return f"{math.degrees(v):.1f}".rstrip("0").rstrip(".").replace("-", "−") + "°"
    return f"{v * 1000:.0f} mm"


def describe(scene, clip_id: str) -> str:
    """The clip's steps in plain words, as a helper would be given them: names, from -> to, seconds, the camera and
    the labels. Read from the built film – it never names a fault and never judges."""
    A, C, _cam, joints, _tour = _app()
    a = _built(scene, clip_id)
    s = scene.fresing
    fps = A.fps_of(a)
    total = A.length_seconds(a)
    lines = [f'Animation "{a.name}" on the test crane: {total:.1f} s at {fps:g} frames a second, '
             f'camera "{scene.camera.name if scene.camera else "-"}".', "Steps:"]
    was = scene.frame_current
    for i, (b, t) in enumerate(zip(a.blocks, A.step_times_of(a)), 1):
        if not b.enabled:
            continue
        head = f"{i}. {t.start:.1f} s to {t.start + t.duration:.1f} s ({t.duration:.1f} s)"
        if b.kind == "JOINT":
            j = joints.find(scene, b.joint)
            scene.frame_set(A.frame_of(a, t.start))
            v0 = joints.get_value(j)
            scene.frame_set(A.frame_of(a, t.start + t.duration))
            v1 = joints.get_value(j)
            moved = ", ".join(sorted(o.get("fr_name") or o.name for o in joints.members(j)))
            kind = "turns" if j.kind == "ROTATE" else "slides"
            lines.append(f'{head}: "{b.name}" – the joint "{j.name}" {kind} from {_show(j, v0)} to {_show(j, v1)}, '
                         f'easing {b.easing.lower().replace("_", " ")}. The joint moves: {moved}.')
        elif b.kind == "FADE_OUT":
            lines.append(f'{head}: "{b.name}" – {b.target_name} fades to '
                         f'{"see-through (X-ray)" if b.fade_xray else "nothing"}.')
        else:
            lines.append(f'{head}: "{b.name}" – {A.block_label(b)}.')
    scene.frame_set(was)
    labels = [c for c in s.callouts if C.usable(c)]
    if labels and s.callouts_on:
        lines.append("Labels:")
        for c in labels:
            when = f'shown with the step "{c.step}"' if c.step else "shown all the time"
            lines.append(f'- "{c.text}" on {c.part.get("fr_name") or c.part.name}, {when}.')
    else:
        lines.append("Labels: none.")
    lines.append("Limits of the joints: " + "; ".join(
        f'{j.name} {_show(j, joints.limits(j)[0])} to {_show(j, joints.limits(j)[1])}' if j.use_limits
        else f"{j.name} no limits set" for j in s.joints) + ".")
    return "\n".join(lines)


def stills(scene, clip_id: str, folder: str, n: int = 6, size=(640, 360), samples: int = 12,
           only: tuple | None = None) -> list:
    """``n`` stills evenly through the clip (the first and the last frame included), rendered small and quick with
    Cycles on the processor. -> [{"file", "frame", "seconds", "labels": the labels on screen then, in words}], also
    written as ``<clip>.json`` beside the pictures. A label's box is drawn by the finished video's text strips, not
    by a plain render: a still carries its labels as words (text, the part, where its point is in the picture).

    ``only``: the numbers (0 … n-1) of the stills to render – the others are listed without a picture."""
    import bpy
    A, C, _cam, _joints, _tour = _app()
    a = _built(scene, clip_id)
    s = scene.fresing
    fps = A.fps_of(a)
    end = A.frame_of(a, A.length_seconds(a))
    os.makedirs(folder, exist_ok=True)
    r = scene.render
    keep = (r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath,
            r.image_settings.file_format, scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.device,
            scene.frame_current)
    out = []
    try:
        if r.engine != "CYCLES":
            r.engine = "CYCLES"
        scene.cycles.device = "CPU"
        scene.cycles.samples = samples
        try:
            scene.cycles.use_denoising = True
        except Exception:                                  # (a build of Cycles without a denoiser)
            pass
        r.resolution_x, r.resolution_y, r.resolution_percentage = size[0], size[1], 100
        r.image_settings.file_format = "PNG"
        for k in range(n):
            frame = 1 + round(k * (end - 1) / max(1, n - 1))
            scene.frame_set(frame)
            bpy.context.view_layer.update()
            seconds = (frame - 1) / fps
            words = []
            mat = C.camera_matrix(scene, size)
            for c in s.callouts:
                if not C.usable(c) or not s.callouts_on:
                    continue
                win = C.window_for(a, c)
                if win is not None and not (win[0] - 1e-6 <= seconds <= win[1] + 1e-6):
                    continue
                px, front = C.project(mat, size, [list(c.part.matrix_world @ c.local)])
                words.append({"text": c.text, "on": c.part.get("fr_name") or c.part.name,
                              "at_px": [round(float(px[0][0])), round(float(px[0][1]))] if bool(front[0]) else None})
            row = {"file": "", "frame": frame, "seconds": round(seconds, 2), "labels": words, "render_s": None}
            if only is None or k in only:
                path = os.path.join(folder, f"{clip_id}_{k + 1}.png")
                r.filepath = path
                t = time.perf_counter()
                bpy.ops.render.render(write_still=True)
                row["file"], row["render_s"] = os.path.basename(path), round(time.perf_counter() - t, 1)
            out.append(row)
    finally:
        (r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath) = keep[:5]
        r.image_settings.file_format = keep[5]
        scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.device = keep[6], keep[7], keep[8]
        scene.frame_set(keep[9])
    with open(os.path.join(folder, f"{clip_id}.json"), "w", encoding="utf-8") as fh:
        json.dump({"clip": clip_id, "animation": a.name, "seconds": round(A.length_seconds(a), 2), "size": list(size),
                   "stills": out}, fh, indent=1)
    return out


if __name__ == "__main__":                                 # all stills of all clips: python planted.py <folder>
    import projects
    folder = sys.argv[1]
    scene, _f = projects.make("crane")
    for clip in (sys.argv[2:] or CLIPS):
        t0 = time.perf_counter()
        build(scene, clip)
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, f"{clip}.txt"), "w", encoding="utf-8") as fh:
            fh.write(describe(scene, clip) + "\n")
        rows = stills(scene, clip, folder)
        print(clip, [r["file"] for r in rows], round(time.perf_counter() - t0, 1), "s")
