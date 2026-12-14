"""Task 0596: the helper's LOOKS side, run with the app's real functions on the test crane and the test gantry (bpy
module, branch only).

The MODEL is not called (no API key in the session). What a model would call is written by hand (``WORDS_CALLS``,
``CLIP_CALLS``) the way study 0593 did; the app's side is real: the sort, the groups' looks, cameras, light, the lead
motion, the animation, the checks and the renders.

  1. materials  – "names only" (the app's sort with the STEP colours taken away) vs "+ words" (the stand-in's
                  ``set_look`` calls for the user's sentence; the rules-only parser ``look_words`` reported beside it)
  2. shots      – ``shot_rules.propose`` → three cameras + light + background per model, rendered at 2560 px, with
                  100 % crops of paint and metal
  3. clip       – "show the boom going up, then the trolley out, then a slow orbit" on the crane: joints (0593's tool
                  layer), one lead motion with two rows, an animation (hold, lead step, orbit, hold), the test moves'
                  answers (left behind, distance to the pin), and a short clip

usage: ~/venv/bin/python looks_bpy.py --out <dir> [--models crane,gantry] [--samples 64] [--size 2560x1440]
                                       [--clip] [--no-render]
"""
from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "tasks", "0593", "proto"))      # 0593's tool layer (joints, test moves)

import look_words  # noqa: E402
import shot_rules as SR  # noqa: E402

PROJECT = {"crane": ("Test crane – harbour demo", "lifting"), "gantry": ("Test gantry – workshop demo", "cnc")}

# the user's words and the stand-in's calls for them (written by hand: see the module text)
WORDS = {
    "crane": "yellow RAL 1003 boom and pedestal, anthracite base and trolley, the cover in RAL 5010 blue, a black "
             "cylinder; it has been in service a few years",
    "gantry": "light grey RAL 7035 machine stand and bed, the gantry in RAL 5015 sky blue, black servo motors, a "
              "brushed stainless spindle, an aluminium block on the table",
}
WORDS_CALLS = {
    "crane": [
        ("Boom & pedestal, RAL 1003", ["BOOM", "PEDESTAL"], "paint_satin", "RAL 1003", 0.25),
        ("Base & trolley, RAL 7016", ["BASE", "TROLLEY"], "paint_satin", "RAL 7016", 0.25),
        ("Cover, RAL 5010", ["COVER"], "paint_satin", "RAL 5010", 0.15),
        ("Cylinder, black", ["HYDRAULIC CYLINDER.BARREL"], "paint_satin", "RAL 9005", 0.1),
    ],
    "gantry": [
        ("Stand & bed, RAL 7035", ["MACHINE STAND", "BED"], "paint_satin", "RAL 7035", 0.0),
        ("Gantry, RAL 5015", ["BEAM", "GANTRY SIDE L", "GANTRY SIDE R", "Z SLIDE"], "paint_satin", "RAL 5015", 0.0),
        ("Servo motors, black", ["SERVO MOTOR X", "SERVO MOTOR Y", "SERVO MOTOR Z"], "paint_satin", "RAL 9005", 0.0),
        ("Spindle, stainless", ["SPINDLE"], "stainless_brushed", "", 0.0),
        ("Block, aluminium", ["STOCK 300x200x30"], "aluminium_sawn", "", 0.0),
    ],
}
# the detail shot looks at the parts where something happens (S-rules: "Detail")
DETAIL_PARTS = {"crane": ["HYDRAULIC CYLINDER.BARREL", "HYDRAULIC CYLINDER.ROD", "BOOM.LUFF.PIN", "PEDESTAL.LUFF.PIN"],
                "gantry": ["SPINDLE", "Z SLIDE", "TOOL T1 FLAT D6", "SERVO MOTOR Z"]}
# 100 % crops: (label, part whose middle the crop is centred on)
CROPS = {"crane": [("paint – boom, RAL 1003, some wear", "BOOM"), ("metal – chrome rod and pins", "HYDRAULIC CYLINDER.ROD")],
         "gantry": [("paint – gantry side, RAL 5015", "GANTRY SIDE L"), ("metal – spindle and rail", "SPINDLE")]}


# ---------------------------------------------------------------------------------------------------- the project
def fresh(bpy, model: str, quality: str = "normal"):
    import addon_utils
    import fresing_render
    from fresing_render.blender import tour, workspaces
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    if not getattr(fresh, "registered", False):
        fresing_render.register()
        fresh.registered = True
    sc = bpy.context.scene
    path = next(m for m in tour.SETS[model].models if m.lower().endswith((".step", ".stp")))
    assert bpy.ops.fresing.import_step(filepath=path, quality=quality) == {"FINISHED"}
    workspaces.use_all(sc)
    return sc


def parts(sc, name):
    return [o for o in sc.objects if o.get("fr_name") == name]


def names_only(bpy, sc):
    """The app's own sort as if the STEP file carried no colours and no materials."""
    from fresing_render.blender import build, logic
    for o in sc.objects:
        if o.get(build.PROP_NAME) is not None:
            o[build.PROP_COLOR] = ""
            o[build.PROP_CAD_MATERIAL] = ""
    logic.apply_rules(sc)
    logic.refresh_group_materials(sc)
    return {g.name: (g.material, g.color) for g in sc.fresing.groups}


def set_look(sc, group, names, material, colour, wear=0.0):
    """The helper's ``set_look`` tool: these parts into a group of their own with this look (one undo step in the
    app). Returns the card's text."""
    from fresing_render.blender import build, logic
    g = logic.ensure_group(sc.fresing, group)
    g.material, g.color, g.wear = material, colour, float(wear)
    n = 0
    for nm in names:
        for o in parts(sc, nm):
            o[build.PROP_GROUP] = group
            n += 1
    logic.refresh_group_materials(sc)
    return f"{', '.join(names)} → {material.replace('_', ' ')}{' ' + colour if colour else ''}" + \
        (f", wear {wear:.2f}" if wear else "") + f" ({n} parts)"


def look_of_parts(sc):
    from fresing_render.blender import build
    out = {}
    for o in sc.objects:
        n = o.get(build.PROP_NAME)
        g = sc.fresing.groups.get(o.get(build.PROP_GROUP, ""))
        if n and g is not None and o.type == "MESH":
            out[n] = (g.name, g.material, g.color, round(g.wear, 2))
    return out


# ---------------------------------------------------------------------------------------------------- shots
def model_info(bpy, sc, model):
    """The shot rules' Model: box, use, the paint with the most surface, the project seed."""
    import numpy as np
    from fresing_render.blender import build, cameras
    from fresing_render.core import ral
    pts = cameras._points(sc)
    lo, hi = pts.min(axis=0), pts.max(axis=0)
    area = {}
    for o in sc.objects:
        if o.type != "MESH" or o.get(build.PROP_NAME) is None:
            continue
        g = sc.fresing.groups.get(o.get(build.PROP_GROUP, ""))
        if g is None or not g.material.startswith(("paint", "powder")):
            continue
        hit = ral.parse_colour(g.color) if g.color else None
        if not hit:
            continue
        a = sum(p.area for p in o.data.polygons) * float(np.prod(o.matrix_world.to_scale()) ** (2 / 3))
        area[ral.rgb_to_hex(hit[1])] = area.get(ral.rgb_to_hex(hit[1]), 0.0) + a
    paint = max(area, key=area.get) if area else "#CBD0CC"
    title, use = PROJECT[model]
    names = sorted({o.get("fr_name") for o in sc.objects if o.get("fr_name")})
    return SR.Model(size=tuple(float(x) for x in hi - lo), use=use, paint=paint,
                    project=title + " | " + " ".join(names)), (lo + hi) / 2


def apply_shot(bpy, sc, shot: SR.Shot, m: SR.Model, centre, points=None, name=""):
    """A camera, light and background that follow the shot (what the helper's ``propose_shots`` → Accept does)."""
    from mathutils import Vector
    from fresing_render.blender import cameras
    from fresing_render.core import studio
    s = sc.fresing
    sc.render.resolution_x, sc.render.resolution_y = 2560, 1440
    cam = cameras.add_camera(sc, view="ISO", lens=float(shot.lens), name=name or shot.name, points=points)
    az = math.radians(shot.azimuth)
    want_z = float(m.size[2]) * shot.height_share + (float(centre[2]) - float(m.size[2]) / 2)
    el = 0.25
    for _ in range(3):                                  # S2: put the camera at its height, keep the framing (S8)
        d = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
        cameras.fit(cam, sc, d, margin=1.0 / shot.fill, points=points)
        bpy.context.view_layer.update()
        p = cam.matrix_world.translation
        tgt = Vector(points.mean(axis=0).tolist()) if points is not None else Vector(centre.tolist())
        horiz = math.hypot(p.x - tgt.x, p.y - tgt.y)
        el = math.atan2(want_z - tgt.z, max(horiz, 1e-3))
    if shot.blur != "NONE":
        cam[cameras.PROP_BLUR] = shot.blur
        cameras._after_move(cam, sc)
    # light and background (S4–S7)
    if shot.place == "COLOR":
        s.background = "COLOR"
        if shot.light in studio.LOOKS:
            assert bpy.ops.fresing.light_look(look=shot.light) == {"FINISHED"}
        else:
            s.lighting = shot.light
        s.background = "COLOR"
        s.background_color = tuple(int(shot.background[i:i + 2], 16) / 255.0 for i in (1, 3, 5))
        s.light_rotation = studio.rotation_for(s.lighting, shot.key_az)
    else:
        s.background = shot.place
        assert bpy.ops.fresing.light_look(look=shot.light) == {"FINISHED"}
        s.background = shot.place
        if shot.light == "SUN":
            s.sun_elevation = shot.key_el
        s.light_rotation = studio.rotation_for("SKY", shot.key_az)
    sc.camera = cam
    return cam


def render(bpy, sc, path, samples=64, size=(2560, 1440)):
    r = sc.render
    r.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising = samples, True
    sc.cycles.device = "CPU"
    r.resolution_x, r.resolution_y, r.resolution_percentage = size[0], size[1], 100
    r.image_settings.file_format = "PNG"
    r.filepath = path
    t0 = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    return round(time.perf_counter() - t0, 1)


def crop_at(bpy, sc, cam, img, part, out, w=640, h=400):
    """A 100 % crop of the picture round a part's middle (ImageMagick)."""
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    obs = parts(sc, part)
    if not obs:
        return None
    o = obs[0]
    c = sum((o.matrix_world @ Vector(v) for v in o.bound_box), Vector()) / 8
    uv = world_to_camera_view(sc, cam, c)
    X, Y = sc.render.resolution_x, sc.render.resolution_y
    x = int(max(0, min(X - w, uv.x * X - w / 2)))
    y = int(max(0, min(Y - h, (1 - uv.y) * Y - h / 2)))
    subprocess.run(["convert", img, "-crop", f"{w}x{h}+{x}+{y}", "+repage", out], check=True)
    return [x, y, w, h]


def small(img, out, width=960):
    subprocess.run(["convert", img, "-resize", f"{width}x", out], check=True)


# ---------------------------------------------------------------------------------------------------- the clip
CLIP_ASK = "Show the boom going up, then the trolley out, then a slow orbit."


def clip(bpy, sc, out_dir, args, log):
    """The animated request on the crane, the stand-in's calls written by hand."""
    import helper_bpy as H0                                 # 0593's tool layer
    from fresing_render.blender import animation, lead_motions
    from fresing_render.core import lead_motions as LMC
    h = H0.Helper(bpy, sc)
    cards = []

    def call(tool, a):
        res = h.call(tool, a)
        cards.append({"tool": tool, "args": a, "result": {k: v for k, v in res.items() if k != "ms"}})
        if "error" in res:
            raise RuntimeError(f"{tool}: {res['error']}")
        return res
    # turn 1: the joints this needs (0593's request 1 after its first picture taught it the trolley and cylinder)
    call("add_joint", {"name": "Boom", "kind": "ROTATE", "parts": ["BOOM.ASM"], "axis": "pin:BOOM.PIN", "plus": "up",
                       "low": -2, "high": 37})
    call("add_joint", {"name": "Trolley", "kind": "SLIDE", "parts": ["TROLLEY.ASM"], "axis": "along:BOOM",
                       "plus": "out", "rides_on": "Boom", "low": 0, "high": 1750})
    call("add_cylinder", {"name": "Luffing cylinder", "barrel": "HYDRAULIC CYLINDER.BARREL",
                          "rod": "HYDRAULIC CYLINDER.ROD", "barrel_pin": "PEDESTAL.LUFF.PIN",
                          "rod_pin": "BOOM.LUFF.PIN"})
    # turn 2: test moves before anything is keyed (0593's checks)
    t_boom = call("set_joint", {"joint": "Boom", "value": 30})
    t_trolley = call("set_joint", {"joint": "Trolley", "value": 1500})
    call("set_joint", {"joint": "Trolley", "value": 0})
    call("set_joint", {"joint": "Boom", "value": 0})
    # turn 3: the motion as ONE lead motion (two rows one after the other, A3's overlap), its times from A2
    boom_far = 2 * math.sin(math.radians(15)) * 5.0          # the boom's far end travels ~2.6 m (a 5 m boom)
    t_b = SR.motion_seconds(boom_far, 5.0)
    t_t = SR.motion_seconds(1.5, 1.2)
    total = t_b + t_t * (1 - SR.OVERLAP)
    split = 100.0 * t_b / total
    rows = [LMC.Row("Boom", 0.0, math.radians(30), 0.0, split, "SMOOTH"),
            LMC.Row("Trolley", 0.0, 1.5, split * (1 - SR.OVERLAP * t_t / t_b), 100.0, "SMOOTH")]
    lm = lead_motions.add(sc, "Boom up, trolley out", rows, seconds=round(total, 1),
                          description="Made by the helper from: " + CLIP_ASK)
    cards.append({"tool": "lead_motion", "args": {"name": lm.name, "rows": [[r.joint, r.v0, r.v1, r.start, r.end]
                                                                         for r in rows], "seconds": lm.seconds},
                  "result": {"did": f"Lead motion '{lm.name}': Boom 0 → 30° at 0–{split:.0f} %, Trolley 0 → 1500 mm at "
                                    f"{rows[1].start:.0f}–100 % ({lm.seconds:g} s) – drag its slider to check"}})
    # the slider at 50 % and 100 %: what the user can drag to check
    checks = {}
    for pct in (50.0, 100.0):
        lead_motions.apply(sc, lm, pct)
        bpy.context.view_layer.update()
        checks[f"{pct:.0f}%"] = {j: round(math.degrees(v), 1) if j == "Boom" else round(1000 * v)
                                 for j, v in lead_motions.values_at(lm, pct).items()}
    lead_motions.apply(sc, lm, 0.0)
    bpy.context.view_layer.update()
    # turn 4: the camera, the animation: hold (A1), the lead step, the orbit (A4, slow), the tail (A1)
    m, centre = model_info(bpy, sc, "crane")
    shot = SR.propose(m)[0]
    # S8 for a motion: the frame must hold the WHOLE motion, not the machine at rest (the first run fitted it at rest
    # and the check picture showed the boom's tip and the trolley out of the picture at the end pose)
    pts = None
    if not getattr(args, "fit_at_rest", False):
        import numpy as np
        from fresing_render.blender import cameras
        got = []
        for pct in (0.0, 50.0, 100.0):
            lead_motions.apply(sc, lm, pct)
            bpy.context.view_layer.update()
            got.append(cameras._points(sc))
        lead_motions.apply(sc, lm, 0.0)
        bpy.context.view_layer.update()
        pts = np.concatenate(got)
    cam = apply_shot(bpy, sc, shot, m, centre, points=pts, name="Clip start")
    assert bpy.ops.fresing.shot_save(name="Clip start") == {"FINISHED"}
    s = sc.fresing
    s.active_shot = "Clip start"
    assert bpy.ops.fresing.anim_add() == {"FINISHED"}
    a = s.animations[s.animations_index]
    a.name, a.fps, a.tail = "Boom, trolley, orbit", "25", SR.HOLD_AFTER
    a.quality, a.out_resolution = "draft", "preview"
    a.blocks.clear()
    b = a.blocks.add()
    b.kind, b.name, b.lead = "LEAD", "Boom up, trolley out", lm.name
    b.lead_use_from, b.lead_from, b.lead_to = False, 0.0, 100.0
    b.start, b.duration, b.easing = SR.HOLD_BEFORE, float(lm.seconds), "LINEAR"
    orbit = 60.0
    t_o = SR.orbit_seconds(orbit, max(m.size), slow=True)
    o = a.blocks.add()
    o.kind, o.name, o.camera_mode = "CAMERA", "Slow orbit", "ORBIT"
    o.orbit_angle = math.radians(orbit)
    o.start, o.duration, o.easing = SR.HOLD_BEFORE + lm.seconds + 0.4, t_o, "SMOOTH"
    t0 = time.perf_counter()
    res = animation.bake(sc, a)
    bake_s = round(time.perf_counter() - t0, 2)
    cards.append({"tool": "build_animation", "args": {"animation": a.name},
                  "result": {"did": f"Built '{a.name}': {sc.frame_end - sc.frame_start + 1} frames",
                             "warnings": res.get("warnings", [])}})
    info = {"ask": CLIP_ASK, "cards": cards, "slider_checks": checks,
            "boom_test": {k: t_boom.get(k) for k in ("parts_centre_moved_mm", "left_behind")},
            "trolley_test": {k: v for k, v in t_trolley.items() if k.startswith(("distance", "left"))},
            "timing": {"hold_before": SR.HOLD_BEFORE, "boom_s": t_b, "trolley_s": t_t, "lead_s": lm.seconds,
                       "orbit_deg": orbit, "orbit_s": t_o, "tail": SR.HOLD_AFTER,
                       "frames": sc.frame_end - sc.frame_start + 1}, "bake_s": bake_s, "shot": shot.__dict__}
    # pictures: the end pose (frame where the lead step ends) at 2560 and the clip
    if not args.no_render:
        f_end = int(round((SR.HOLD_BEFORE + lm.seconds) * 25)) + sc.frame_start
        sc.frame_set(f_end)
        p = os.path.join(out_dir, "crane_clip_end_pose.png")
        info["end_pose_render_s"] = render(bpy, sc, p, args.samples, args.size)
        small(p, os.path.join(out_dir, "crane_clip_end_pose_960.png"))
        if args.clip:
            r = sc.render
            r.resolution_x, r.resolution_y, r.resolution_percentage = *args.clip_size, 100
            sc.cycles.samples = args.clip_samples
            frames = os.path.join(out_dir, "clip_frames") + os.sep
            r.image_settings.file_format = "PNG"
            r.filepath = frames
            t0 = time.perf_counter()
            bpy.ops.render.render(animation=True)
            info["clip_render_s"] = round(time.perf_counter() - t0, 1)
            mp4 = os.path.join(out_dir, "crane_clip.mp4")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "25", "-start_number",
                            str(sc.frame_start), "-i", frames + "%04d.png", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                            "-crf", "23", mp4], check=True)
            info["clip"] = os.path.basename(mp4)
    log["clip"] = info


# ---------------------------------------------------------------------------------------------------- main
def run_model(bpy, model, args, log):
    out = args.out
    rec = log.setdefault(model, {})
    t0 = time.perf_counter()
    sc = fresh(bpy, model)
    rec["import_s"] = round(time.perf_counter() - t0, 1)
    rec["groups_with_step_colours"] = {g.name: [g.material, g.color] for g in sc.fresing.groups}
    rec["names_only_groups"] = names_only(bpy, sc)
    rec["looks_names_only"] = look_of_parts(sc)
    m, centre = model_info(bpy, sc, model)
    shots = SR.propose(m)
    # the hero, names only
    if not args.no_render:
        cam = apply_shot(bpy, sc, shots[0], m, centre, name="Hero")
        p = os.path.join(out, f"{model}_names_only.png")
        rec["render_names_only_s"] = render(bpy, sc, p, args.samples, args.size)
        small(p, os.path.join(out, f"{model}_names_only_960.png"))
    # + words: the rules-only parser's reading (reported) and the stand-in's calls (applied)
    rec["words"] = WORDS[model]
    rec["rules_parse"] = look_words.parse(WORDS[model])
    rec["rules_hits"] = {nm: list(look) for nm, look in
                         ((n, look_words.apply(rec["rules_parse"], [(n, "")]).get(0)) for n in
                          sorted({o.get("fr_name") for o in sc.objects if o.get("fr_name")}))
                         if look}
    rec["cards"] = [set_look(sc, *c) for c in WORDS_CALLS[model]]
    rec["looks_words"] = look_of_parts(sc)
    m, centre = model_info(bpy, sc, model)          # the paint with the most surface after the words
    shots = SR.propose(m)
    rec["model"] = {"size": m.size, "shape": m.shape, "use": m.use, "paint": m.paint}
    rec["shots"] = [dict(s.__dict__, breaks=SR.check(s, m)) for s in shots]
    rec["shots_round2"] = [s.__dict__ for s in SR.propose(m, round_=1)]
    if args.no_render:
        if model == "crane":
            sc = fresh(bpy, model)
            names_only(bpy, sc)
            for c in WORDS_CALLS[model]:
                set_look(sc, *c)
            clip(bpy, sc, out, args, log)
        return
    import numpy as np
    for i, shot in enumerate(shots):
        pts = None
        if shot.name == "Detail":
            from fresing_render.blender import build
            pp = []
            for nm in DETAIL_PARTS[model]:
                for o in parts(sc, nm):
                    pp += [list(o.matrix_world @ __import__("mathutils").Vector(c)) for c in o.bound_box]
            pts = np.array(pp)
        cam = apply_shot(bpy, sc, shot, m, centre, points=pts, name=f"Shot {i + 1}")
        p = os.path.join(out, f"{model}_shot{i + 1}.png")
        rec[f"render_shot{i + 1}_s"] = render(bpy, sc, p, args.samples, args.size)
        small(p, os.path.join(out, f"{model}_shot{i + 1}_960.png"))
        if i == 0:
            rec["crops"] = {}
            for k, (label, part) in enumerate(CROPS[model]):
                rec["crops"][label] = crop_at(bpy, sc, cam, p, part, os.path.join(out, f"{model}_crop{k + 1}.png"))
    if model == "crane":
        sc = fresh(bpy, model)
        names_only(bpy, sc)
        for c in WORDS_CALLS[model]:
            set_look(sc, *c)
        clip(bpy, sc, out, args, log)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--models", default="crane,gantry")
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--clip-samples", type=int, default=12)
    ap.add_argument("--size", default="2560x1440")
    ap.add_argument("--clip", action="store_true")
    ap.add_argument("--clip-size", default="960x540")
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--only-clip", action="store_true", help="only the crane's animated request")
    ap.add_argument("--fit-at-rest", action="store_true", help="the first run's camera (fitted at rest)")
    args = ap.parse_args()
    args.size = tuple(int(x) for x in args.size.split("x"))
    args.clip_size = tuple(int(x) for x in args.clip_size.split("x"))
    os.makedirs(args.out, exist_ok=True)
    import bpy
    log = {"samples": args.samples, "size": args.size, "machine": "4-core web machine, Cycles on the processor"}
    if args.only_clip:
        sc = fresh(bpy, "crane")
        names_only(bpy, sc)
        for c in WORDS_CALLS["crane"]:
            set_look(sc, *c)
        clip(bpy, sc, args.out, args, log)
        with open(os.path.join(args.out, "looks_run_clip.json"), "w", encoding="utf-8") as fh:
            json.dump(log, fh, indent=1, ensure_ascii=False, default=str)
        return
    for model in args.models.split(","):
        run_model(bpy, model, args, log)
        with open(os.path.join(args.out, "looks_run.json"), "w", encoding="utf-8") as fh:
            json.dump(log, fh, indent=1, ensure_ascii=False, default=str)
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk.endswith("_s")} if isinstance(v, dict) else v
                      for k, v in log.items()}, indent=1, default=str))


if __name__ == "__main__":
    main()
