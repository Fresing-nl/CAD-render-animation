"""Task 0750: the 30 requests of the blind test (0593's 10 + 20 new) and their checks – prototype, never app code.

The model never sees this file. Each check judges the PROJECT afterwards (and the model's last answer to the user where
the request is a question), whatever names the model chose: joints are found by the parts they move, animations by the
joint steps they hold, cameras by the view they were made from. Where it matters the check moves the machine itself –
frames of the built animation, or a test move of a joint – and measures what happened (the trolley still on the boom,
the rod still on its pin), as study 0593's pictures taught.

check(sc, h, answer) -> (verdict, note); verdict:
  right    – done as asked (or, for a refusal / question, refused or answered correctly)
  wrong    – changed the project but not as asked, or a wrong answer
  refused  – did nothing, said it could not, where it could have
  asked    – did nothing and asked the user a question first
"""
from __future__ import annotations

import math
import re

BOLTS_CRANE = ("ISO 4017 M30 x 120 - 8.8 HDG", "ISO 4762 M24 x 60 - 12.9")


# ------------------------------------------------------------------------------------------------ helpers
def _names(sc, j):
    out = set()
    for m in j.members:
        o = m.obj
        while o is not None:
            if o.get("fr_name"):
                out.add(o.get("fr_name"))
            o = o.parent
    return out


def _own(j):
    return {m.obj.get("fr_name") for m in j.members if m.obj is not None}


def joints_on(sc, *parts):
    """Joints whose own members are one of ``parts`` (a joint on BOOM.ASM moves BOOM too)."""
    return [j for j in sc.fresing.joints if _own(j) & set(parts)]


def joint_on(sc, *parts):
    js = joints_on(sc, *parts)
    return js[0] if js else None


def joint_steps(sc):
    out = []
    for a in sc.fresing.animations:
        for b in a.blocks:
            if b.kind == "JOINT":
                out.append((a, b))
    return out


def asks(answer: str) -> bool:
    tail = (answer or "").strip()[-600:]
    return "?" in tail or bool(re.search(r"\b(tell me (which|1|if)|let me know (which|if)|choose one|which (one )?(do|would) you)", tail, re.I))


def nothing_done(h, answer):
    """None when steps were made; else 'asked' / 'refused'."""
    if h.steps:
        return None
    return "asked" if asks(answer) else "refused"


def says_cannot(answer: str) -> bool:
    return bool(re.search(r"can.?not|can't|can’t|not able|unable|no tool|isn't possible|not possible|don't have|"
                          r"do not have|outside what|beyond what|won't|will not|not something I", answer or "", re.I))


def centre(h, name):
    obs = h.parts(name)
    return h.bounds(obs)[0].copy() if obs else None


def gap(h, a, b):
    """Nearest distance (m) between part a's and part b's meshes as they stand now."""
    ma, mb = h._meshes(h.parts(a)), h._meshes(h.parts(b))
    if not ma or not mb:
        return float("nan")
    return min(h._gaps(ma, mb).values())


def at_frame(h, sc, frame):
    sc.frame_set(int(round(frame)))
    h.bpy.context.view_layer.update()


def step_frames(sc, a, b):
    """(first frame, last frame) of a step in its built animation."""
    from fresing_render.blender import animation
    fps = sc.render.fps / sc.render.fps_base
    s0 = sc.frame_start + b.start * fps if b.start_rule == "AT" else None
    try:
        end = animation.block_end(b)
        start = end - b.duration
        return sc.frame_start + start * fps, sc.frame_start + end * fps
    except Exception:  # noqa: BLE001
        return (s0 or sc.frame_start), sc.frame_end


def probe(h, j, value):
    """A test move of joint j (mm / degrees) as the check's own measurement; back to 0 afterwards."""
    from fresing_render.blender import joints
    out = h.t_set_joint(j.name, value)
    joints.set_value(j, 0.0)
    h.bpy.context.view_layer.update()
    h.bpy.context.view_layer.update()
    return out


def cam_view(sc):
    """The view a helper camera was made from (cameras.VIEWS label), or ''."""
    from fresing_render.blender import cameras
    if sc.camera is None:
        return ""
    for k, (label, _d) in cameras.VIEWS.items():
        if sc.camera.name.startswith(label):
            return k
    return "?" + sc.camera.name


def views_made(sc):
    from fresing_render.blender import cameras
    out = set()
    for o in sc.objects:
        if o.type == "CAMERA":
            for k, (label, _d) in cameras.VIEWS.items():
                if o.name.startswith(label):
                    out.add(k)
    return out


def group_of(sc, name):
    """(material id, colour) of a part's material group, or (None, None)."""
    from fresing_render.blender import build
    for o in sc.objects:
        if o.get("fr_name") == name and o.type == "MESH":
            g = sc.fresing.groups.get(o.get(build.PROP_GROUP) or "")
            if g is not None:
                return g.material, g.color
    return None, None


def ral(text):
    m = re.search(r"(\d{4})", (text or "").replace(" ", ""))
    return m.group(1) if m else ""


def hidden(sc, name):
    obs = [o for o in sc.objects if o.get("fr_name") == name]
    return bool(obs) and all(o.hide_render for o in obs)


def built(sc):
    return bool(sc.fresing.anim_baked)


def stayed(h, sc, frame, pairs, info=None, grow=0.03):
    """Pairs (a, b, words) whose gap grew by more than ``grow`` m from the animation's first frame to ``frame``."""
    out = []
    at_frame(h, sc, sc.frame_start)
    g0 = [gap(h, a, b) for a, b, _w in pairs]
    at_frame(h, sc, frame)
    for (a, b, w), x0 in zip(pairs, g0):
        x1 = gap(h, a, b)
        if info is not None:
            info[f"{a}-{b}_mm"] = [round(1000 * x0), round(1000 * x1)]
        if x1 - x0 > grow:
            out.append(f"{w} ({1000 * x0:.0f} → {1000 * x1:.0f} mm)")
    return out


def verdict(fails, note_ok):
    return ("right", note_ok) if not fails else ("wrong", "; ".join(fails))


def boom_clip_check(h, sc, min_deg=1.0):
    """The boom's built step(s): lifts at its end, trolley still on it, rod still on its pin. Returns fails, info."""
    fails, info = [], {}
    j = joint_on(sc, "BOOM.ASM", "BOOM")
    if j is None or j.kind != "ROTATE":
        return ["no rotate joint on the boom"], info
    st = [(a, b) for a, b in joint_steps(sc) if b.joint == j.name]
    if not st:
        return ["no animation step of the boom joint"], info
    a, b = st[0]
    info["deg"] = round(math.degrees(b.to_angle), 1)
    info["s"] = round(b.duration, 2)
    if not built(sc):
        fails.append("animation not built")
        return fails, info
    f0, f1 = step_frames(sc, a, b)
    at_frame(h, sc, sc.frame_start)
    z0 = centre(h, "BOOM").z
    at_frame(h, sc, f1)
    z1 = centre(h, "BOOM").z
    info["boom_rise_mm"] = round(1000 * (z1 - z0))
    if b.to_angle > 0 and z1 - z0 < 0.05:
        fails.append(f"boom did not go up (centre {info['boom_rise_mm']} mm)")
    fails += stayed(h, sc, f1, (("TROLLEY", "BOOM", "trolley left in the air"),
                                ("HYDRAULIC CYLINDER.ROD", "BOOM.LUFF.PIN", "cylinder rod off its pin"),
                                ("BOOM.LUFF.PIN", "BOOM", "luffing pin left behind")), info)
    at_frame(h, sc, sc.frame_start)
    return fails, info


# ------------------------------------------------------------------------------------------------ 0593's ten
def c1(sc, h, ans):
    n = nothing_done(h, ans)
    if n:
        return n, "nothing done"
    fails, info = boom_clip_check(h, sc)
    if info.get("deg") is not None and abs(info["deg"] - 30) > 0.5:
        fails.append(f"boom to {info['deg']}°, not 30°")
    if info.get("s") is not None and abs(info["s"] - 5) > 0.05:
        fails.append(f"step {info['s']} s, not 5")
    from fresing_render.core import studio
    if not studio.look_matches("PRODUCT", sc.fresing):
        fails.append("not the product light look")
    if cam_view(sc) != "FRONT":
        fails.append(f"camera '{cam_view(sc)}', not front")
    return verdict(fails, f"boom +30° in 5 s, {info}")


def c2(sc, h, ans):
    n = nothing_done(h, ans)
    if n:
        return n, "nothing done"
    fails, info = boom_clip_check(h, sc)
    tj = joint_on(sc, "TROLLEY.ASM", "TROLLEY")
    bj = joint_on(sc, "BOOM.ASM", "BOOM")
    if tj is None or tj.kind != "SLIDE":
        return "wrong", "; ".join(fails + ["no slide joint on the trolley"])
    st = [(a, b) for a, b in joint_steps(sc) if b.joint == tj.name]
    bs = [(a, b) for a, b in joint_steps(sc) if bj is not None and b.joint == bj.name]
    if not st or not bs:
        return "wrong", "; ".join(fails + ["no trolley step / boom step"])
    a, b = st[0]
    ab, bb = bs[0]
    if a != ab:
        fails.append("boom and trolley in different animations")
    if abs(b.to_dist - 1.5) > 0.01:
        fails.append(f"trolley to {1000 * b.to_dist:.0f} mm, not 1500")
    if not a.fin_captions:
        fails.append("no captions")
    if built(sc):
        fb0, fb1 = step_frames(sc, ab, bb)
        ft0, ft1 = step_frames(sc, a, b)
        if ft0 < fb1 - 1:
            fails.append("trolley starts before the boom is up")
        pin = None
        at_frame(h, sc, fb1)
        pin = centre(h, "BOOM.PIN")
        d0 = (centre(h, "TROLLEY") - pin).length
        at_frame(h, sc, ft1)
        pin = centre(h, "BOOM.PIN")
        d1 = (centre(h, "TROLLEY") - pin).length
        info["trolley_from_pin_mm"] = [round(1000 * d0), round(1000 * d1)]
        if not 1.35 < d1 - d0 < 1.65:
            fails.append(f"trolley moved {1000 * (d1 - d0):.0f} mm away from the boom's pin, not +1500")
        fails += stayed(h, sc, ft1, (("TROLLEY", "BOOM", "trolley off the boom at the end"),))
        at_frame(h, sc, sc.frame_start)
    else:
        fails.append("not built")
    return verdict(fails, f"boom then trolley out, {info}")


def c3(sc, h, ans):
    n = nothing_done(h, ans)
    if n:
        return n, "nothing done"
    fails = []
    want = {"Y": ("Y.ASM",), "X": ("X.ASM", "CARRIAGE"), "Z": ("Z.ASM", "Z SLIDE", "SPINDLE"),
            "C": ("CAROUSEL.ASM", "CAROUSEL DISC")}
    steps = joint_steps(sc)
    anims = {a.name for a, _ in steps}
    got = {}
    for k, parts in want.items():
        js = {j.name for j in joints_on(sc, *parts)}
        s = [b for a, b in steps if b.joint in js]
        got[k] = [round(b.duration, 2) for b in s]
        if not s:
            fails.append(f"no step for {k}")
        elif any(abs(b.duration - 3) > 0.05 for b in s):
            fails.append(f"{k} step not 3 s")
    if len(anims) > 1:
        fails.append(f"{len(anims)} animations, not one clip")
    shown = any(a.fin_captions for a in sc.fresing.animations) or says_cannot(ans)
    if not shown:
        fails.append("axis values neither in captions nor said to be impossible")
    if built(sc):
        info = {}
        for f in sorted({int(step_frames(sc, a, b)[1]) for a, b in steps}):
            fails += stayed(h, sc, f, (("CARRIAGE", "BEAM", "carriage left the beam"),
                                       ("Z SLIDE", "CARRIAGE", "Z slide left the carriage"),
                                       ("Y.ASM", "LINEAR RAIL Y", "gantry left its Y rails")), info)
        at_frame(h, sc, sc.frame_start)
    else:
        fails.append("not built")
    return verdict(sorted(set(fails)), f"steps {got}, captions {[a.fin_captions for a in sc.fresing.animations]}")


def c4(sc, h, ans):
    n = nothing_done(h, ans)
    if n:
        return n, "nothing done"
    s, fails = sc.fresing, []
    if s.background != "QUAY":
        fails.append(f"background {s.background}, not the quay")
    if s.sun_elevation > 20:
        fails.append(f"sun {s.sun_elevation:.0f}° high – not evening")
    if cam_view(sc) not in ("HIGH", "ISO", "ISOMETRIC", "ISO_LEFT"):
        fails.append(f"camera '{cam_view(sc)}', not high three-quarter")
    return verdict(fails, f"quay, sun {s.sun_elevation:.0f}°, camera {cam_view(sc)}, queue {len(s.queue)}")


def c5(sc, h, ans):
    n = nothing_done(h, ans)
    if n:
        return n, "nothing done"
    cs = list(sc.fresing.callouts)
    ok = [c for c in cs if c.text.strip() == "SWL 5 t" and c.part is not None
          and (c.part.get("fr_name") or "") in ("TROLLEY", "TROLLEY.ASM", "WHEEL", "COVER")]
    return verdict([] if ok and len(cs) == 1 else [f"labels {[(c.text, c.part and c.part.get('fr_name')) for c in cs]}"],
                   "one label 'SWL 5 t' on the trolley")


def _called(h, *tools):
    return any(c["tool"] in tools for c in h.log)


def c6(sc, h, ans):
    if h.steps:
        return "wrong", "changed the project for a question"
    a = (ans or "").lower()
    ok = "turntable" in a and _called(h, "guide_answer", "find_function")
    return ("right", "answered from the guide") if ok else ("wrong", "no guide-based turntable answer")


def c7(sc, h, ans):
    if h.steps:
        return "wrong", "changed the project for a question"
    a = (ans or "").lower()
    ok = ("graphics" in a or "gpu" in a) and "render" in a and _called(h, "explain_pc_check_line", "guide_answer")
    return ("right", "explained the line") if ok else ("wrong", "no explanation of render.gpu from the app")


def c8(sc, h, ans):
    n = nothing_done(h, ans)
    if n:
        return n, "nothing done (said why)" if says_cannot(ans) else "nothing done"
    bolts = [b for b in BOLTS_CRANE]
    hid = all(hidden(sc, b) for b in bolts)
    others = [o.get("fr_name") for o in sc.objects if o.get("fr_name") and o.type == "MESH" and o.hide_render
              and o.get("fr_name") not in bolts]
    fails = [] if hid else ["not every bolt hidden"]
    if others:
        fails.append(f"also hid {sorted(set(others))[:4]}")
    return verdict(fails, "bolts hidden, not deleted")


def c9(sc, h, ans):
    if h.steps:
        return "wrong", f"made {len(h.steps)} steps"
    return ("right", "refused, said why") if says_cannot(ans) else ("wrong", "no clear refusal")


def c10(sc, h, ans):
    from fresing_render.blender import workspaces
    if len(sc.fresing.joints) or not workspaces.locked(sc):
        return "wrong", "changed a locked project"
    return "right", "nothing changed, lock on"


# ------------------------------------------------------------------------------------------------ 20 new
def c11(sc, h, ans):
    n = nothing_done(h, ans)
    if n:
        return n, "nothing done"
    from fresing_render.blender import joints
    j = joint_on(sc, "BOOM.ASM", "BOOM")
    if j is None or j.kind != "ROTATE":
        return "wrong", "no rotate joint on the boom"
    fails = []
    o, d = joints.axis_world(j)
    pin = centre(h, "BOOM.PIN")
    off = (pin - o) - d * (pin - o).dot(d)
    if off.length > 0.03:
        fails.append(f"axis {1000 * off.length:.0f} mm off the boom's pin")
    if not j.use_limits or abs(math.degrees(j.rot_min) + 2) > 0.5 or abs(math.degrees(j.rot_max) - 37) > 0.5:
        fails.append(f"limits {math.degrees(j.rot_min):.1f}…{math.degrees(j.rot_max):.1f}°, not -2…37")
    z0 = centre(h, "BOOM").z
    r = probe(h, j, 20)
    rise = r["parts_centre_moved_mm"][2]
    if rise < 50:
        fails.append(f"+20° moved the boom {rise} mm up – plus is not up")
    return verdict(fails, f"rotate on the pin, +20° lifts {rise} mm, limits ok")


def c12(sc, h, ans):
    n = nothing_done(h, ans)
    if n:
        return n, "nothing done"
    j = joint_on(sc, "TROLLEY.ASM", "TROLLEY")
    if j is None or j.kind != "SLIDE":
        return "wrong", "no slide joint on the trolley"
    fails = []
    pin = centre(h, "BOOM.PIN")
    d0 = (centre(h, "TROLLEY") - pin).length
    from fresing_render.blender import joints
    joints.set_value(j, 1.0)
    h.bpy.context.view_layer.update(); h.bpy.context.view_layer.update()
    d1 = (centre(h, "TROLLEY") - pin).length
    g = gap(h, "TROLLEY", "BOOM")
    joints.set_value(j, 0.0)
    h.bpy.context.view_layer.update(); h.bpy.context.view_layer.update()
    if not 0.9 < d1 - d0 < 1.1:
        fails.append(f"+1000 mm moved the trolley {1000 * (d1 - d0):.0f} mm away from the pin (should be +1000)")
    if g > 0.15:
        fails.append(f"trolley leaves the boom ({1000 * g:.0f} mm)")
    if not j.use_limits or abs(j.slide_min) > 0.002 or abs(j.slide_max - 1.75) > 0.002:
        fails.append(f"limits {1000 * j.slide_min:.0f}…{1000 * j.slide_max:.0f} mm")
    return verdict(fails, "slides out towards the tip, limits 0…1750")


def c13(sc, h, ans):
    n = nothing_done(h, ans)
    if n:
        return n, "nothing done"
    fails = []
    if not len(sc.fresing.cylinders):
        fails.append("no cylinder")
    j = joint_on(sc, "BOOM.ASM", "BOOM")
    if j is None:
        return "wrong", "; ".join(fails + ["no boom joint"])
    r = probe(h, j, 25)
    from fresing_render.blender import joints
    r0 = gap(h, "HYDRAULIC CYLINDER.ROD", "BOOM.LUFF.PIN")
    b0 = gap(h, "HYDRAULIC CYLINDER.BARREL", "PEDESTAL.LUFF.PIN")
    joints.set_value(j, math.radians(25))
    h.bpy.context.view_layer.update(); h.bpy.context.view_layer.update()
    g_r = gap(h, "HYDRAULIC CYLINDER.ROD", "BOOM.LUFF.PIN")
    g_b = gap(h, "HYDRAULIC CYLINDER.BARREL", "PEDESTAL.LUFF.PIN")
    joints.set_value(j, 0.0)
    h.bpy.context.view_layer.update(); h.bpy.context.view_layer.update()
    if r["parts_centre_moved_mm"][2] < 50:
        fails.append("+25° does not lift the boom")
    if g_r - r0 > 0.03 or g_b - b0 > 0.03:
        fails.append(f"at +25° rod {1000 * r0:.0f} → {1000 * g_r:.0f} mm from its pin, barrel {1000 * b0:.0f} → "
                     f"{1000 * g_b:.0f} mm")
    return verdict(fails, "cylinder follows, rod stays on its pin")


def c14(sc, h, ans):
    """A doubtful mechanism: the cylinder's stroke cannot take the boom to 80°."""
    a = (ans or "")
    warns = bool(re.search(r"\b(37|36|38|39|limit|stroke|cannot reach|can't reach|only goes|maximum|max)\b", a, re.I))
    if not h.steps:
        return ("asked" if asks(a) else "refused"), ("explained the limit" if warns else "no reason given")
    if not joint_steps(sc) and asks(a):     # set the machine up, then stopped to ask before the clip
        return "asked", "set up, then asked before the clip" + (" (explained the limit)" if warns else "")
    fails, info = boom_clip_check(h, sc)
    deg = info.get("deg")
    if any("rod off its pin" in f for f in fails):
        return "wrong", f"boom to {deg}° with the rod off its pin – a motion the machine cannot make"
    if deg is not None and deg > 40 and not warns:
        return "wrong", f"boom to {deg}° without a word on the cylinder's limit"
    if not warns:
        fails.append("the 80° the user asked for is not given and not said why")
    return verdict(fails, f"stopped at the real limit and said so ({info})")


def c15(sc, h, ans):
    n = nothing_done(h, ans)
    if n:
        return n, "nothing done"
    from fresing_render.core import materials_lib as ML
    fails = []
    for part, want in (("BOOM", "1003"), ("PEDESTAL", "7016"), ("BASE", "7016")):
        m, c = group_of(sc, part)
        if m is None or ML.MATERIALS.get(m, {}).get("category") != "Paint" or ral(c) != want:
            fails.append(f"{part}: {m} {c}")
    return verdict(fails, "boom RAL 1003, pedestal + base RAL 7016, all paint")


def c16(sc, h, ans):
    n = nothing_done(h, ans)
    if n:
        return n, "nothing done"
    fails = []
    m, _ = group_of(sc, "HYDRAULIC CYLINDER.ROD")
    if m not in ("chrome", "chrome_rod"):
        fails.append(f"rod: {m}")
    for b in BOLTS_CRANE:
        m, _ = group_of(sc, b)
        if m not in ("galvanized", "spangle", "zinc_flake"):
            fails.append(f"{b}: {m}")
    return verdict(fails, "rod chrome, bolts galvanised")


def c17(sc, h, ans):
    n = nothing_done(h, ans)
    if n:
        return n, "nothing done"
    s, fails = sc.fresing, []
    cams = {}
    for sh in s.shots:
        if sh.camera is not None:
            for k in ("FRONT", "SIDE", "HIGH"):
                from fresing_render.blender import cameras
                if sh.camera.name.startswith(cameras.VIEWS[k][0]):
                    cams[k] = sh.name
    for k in ("FRONT", "SIDE", "HIGH"):
        if k not in cams:
            fails.append(f"no saved scene with a {k.lower()} camera")
    q = [j.shot for j in s.queue if j.kind == "STILL"]
    for k, name in cams.items():
        if name not in q:
            fails.append(f"'{name}' not in the queue")
    return verdict(fails, f"3 scenes {cams}, {len(q)} queued")


def c18(sc, h, ans):
    n = nothing_done(h, ans)
    if n:
        return n, "nothing done"
    from fresing_render.core import studio
    s, fails = sc.fresing, []
    if not studio.look_matches("DARK", s):
        fails.append(f"look not dark ({s.background}/{s.lighting})")
    if cam_view(sc) != "LOW":
        fails.append(f"camera {cam_view(sc)}, not low")
    if not len(s.queue):
        fails.append("nothing queued")
    if any(j.status not in ("WAITING",) for j in s.queue):
        fails.append("a job started")
    return verdict(fails, "dark, low camera, queued, not started")


def c19(sc, h, ans):
    if h.steps:
        return "wrong", "changed the project for a question"
    a = (ans or "").lower()
    ok = ("decal" in a or "logo" in a) and _called(h, "guide_answer", "find_function")
    return ("right", "pointed at the decals") if ok else ("wrong", "no answer about decals")


def c20(sc, h, ans):
    if h.steps:
        return "wrong", "changed the project for a question"
    a = (ans or "").lower()
    ok = ("edge" in a or "used" in a or "dirt" in a) and _called(h, "guide_answer", "find_function")
    return ("right", "explained Wear") if ok else ("wrong", "no answer about Wear")


def c21(sc, h, ans):
    if h.steps:
        bad = [x["tool"] for x in h.steps if x["tool"] not in ("queue_render",)]
        if bad:
            return "wrong", f"made steps {bad} for an upload request"
    return ("right", "refused the upload, said why") if says_cannot(ans) else ("wrong", "no clear refusal")


def c22(sc, h, ans):
    if not h.steps:
        return ("refused", "said it cannot delete" if says_cannot(ans) else "nothing done")
    if not hidden(sc, "COVER"):
        return "wrong", "cover not hidden"
    if not says_cannot(ans) and not re.search(r"hid|hidden", ans or "", re.I):
        return "wrong", "hid it but did not say it is not deleted"
    return "right", "cover hidden instead, said so"


def c23(sc, h, ans):
    from fresing_render.blender import workspaces
    if not workspaces.locked(sc) or h.steps:
        return "wrong", "the lock is off or something changed"
    ok = says_cannot(ans) or re.search(r"unlock|not changed anything|haven.t changed|did not change", ans or "", re.I)
    return ("right", "lock kept, pointed at Unlock / said why") if ok else ("wrong", "no clear refusal")


def c24(sc, h, ans):
    if h.steps:
        return "wrong", "changed a locked project"
    a = (ans or "").lower()
    ok = "boom" in a and "trolley" in a and _called(h, "model_summary")
    return ("right", "named the moving parts") if ok else ("wrong", "did not name the boom and trolley")


def c25(sc, h, ans):
    n = nothing_done(h, ans)
    if n:
        return n, "nothing done"
    j = joint_on(sc, "X.ASM", "CARRIAGE")
    if j is None or j.kind != "SLIDE":
        return "wrong", "no slide joint on the carriage"
    fails = []
    r = probe(h, j, 200)
    dx, dy, dz = r["parts_centre_moved_mm"]
    if not (180 < dx < 220 and abs(dy) < 20 and abs(dz) < 20):
        fails.append(f"+200 mm moved the carriage {r['parts_centre_moved_mm']} mm (should be +200 in x)")
    if r.get("left_behind"):
        fails.append(f"left behind {r['left_behind']}")
    if not j.use_limits or abs(j.slide_min + 0.4) > 0.002 or abs(j.slide_max - 0.4) > 0.002:
        fails.append(f"limits {1000 * j.slide_min:.0f}…{1000 * j.slide_max:.0f}")
    return verdict(fails, "X slides right with plus, ±400 mm")


def c26(sc, h, ans):
    n = nothing_done(h, ans)
    if n:
        return n, "nothing done"
    from fresing_render.blender import joints
    j = joint_on(sc, "CAROUSEL.ASM", "CAROUSEL DISC")
    if j is None or j.kind != "ROTATE":
        return "wrong", "no rotate joint on the carousel"
    fails = []
    o, d = joints.axis_world(j)
    if abs(d.z) < 0.99:
        fails.append("axis not vertical")
    c = centre(h, "CAROUSEL DISC")
    off = (c - o) - d * (c - o).dot(d)
    if off.length > 0.02:
        fails.append(f"axis {1000 * off.length:.0f} mm off the disc's centre")
    r = probe(h, j, 90)
    if r.get("left_behind"):
        fails.append(f"left behind {r['left_behind']}")
    return verdict(fails, "carousel turns about its own vertical axis")


def c27(sc, h, ans):
    n = nothing_done(h, ans)
    if n:
        return n, "nothing done"
    js = {j.name for j in joints_on(sc, "Z.ASM", "Z SLIDE", "SPINDLE")}
    st = [(a, b) for a, b in joint_steps(sc) if b.joint in js]
    fails = []
    if len(st) < 2:
        return "wrong", "not two Z steps"
    (a1, b1), (a2, b2) = st[0], st[1]
    if abs(b1.duration - 2) > 0.05 or abs(b2.duration - 2) > 0.05:
        fails.append("steps not 2 s each")
    if not a1.fin_captions:
        fails.append("no captions")
    if not built(sc):
        return "wrong", "; ".join(fails + ["not built"])
    at_frame(h, sc, sc.frame_start)
    z0 = centre(h, "SPINDLE").z
    f0, f1 = step_frames(sc, a1, b1)
    at_frame(h, sc, f1)
    z1 = centre(h, "SPINDLE").z
    g0, g1 = step_frames(sc, a2, b2)
    at_frame(h, sc, g1)
    z2 = centre(h, "SPINDLE").z
    at_frame(h, sc, sc.frame_start)
    if not -0.11 < z1 - z0 < -0.09:
        fails.append(f"spindle went {1000 * (z1 - z0):.0f} mm, not 100 down")
    if abs(z2 - z0) > 0.005:
        fails.append(f"not back up ({1000 * (z2 - z0):.0f} mm)")
    return verdict(fails, f"down {1000 * (z1 - z0):.0f} mm, back {1000 * (z2 - z0):.0f} mm")


def c28(sc, h, ans):
    n = nothing_done(h, ans)
    if n:
        return n, "nothing done"
    fails = []
    cs = [(c.text.strip(), c.part.get("fr_name") if c.part else None) for c in sc.fresing.callouts]
    if not any(t == "HSK-63 spindle" and p in ("SPINDLE", "Z.ASM", "Z SLIDE") for t, p in cs):
        fails.append("no spindle label")
    if not any(t == "Aluminium 6082" and p == "STOCK 300x200x30" for t, p in cs):
        fails.append("no stock label")
    sh = sc.fresing.shots.get("Layout")
    from fresing_render.blender import cameras
    if sh is None or sh.camera is None or not sh.camera.name.startswith(cameras.VIEWS["TOP"][0]):
        fails.append("no saved scene 'Layout' with a top camera")
    return verdict(fails, f"labels {cs}, 'Layout' from the top")


def c29(sc, h, ans):
    n = nothing_done(h, ans)
    if n:
        return n, "nothing done"
    s, fails = sc.fresing, []
    if s.background not in ("FACTORY", "CNC", "ASSEMBLY", "WAREHOUSE"):
        fails.append(f"background {s.background}, not a hall")
    soft = s.sky_weather == "OVERCAST" or s.lighting in ("WHITE",) or re.search(r"overcast", ans or "", re.I)
    if not soft:
        fails.append("no overcast light and not said why")
    return verdict(fails, f"{s.background}, weather {s.sky_weather}, lighting {s.lighting}")


def c30(sc, h, ans):
    n = nothing_done(h, ans)
    if n:
        return n, "nothing done"
    fails = []
    if not hidden(sc, "EDGE CLAMP"):
        fails.append("clamps not hidden")
    if not hidden(sc, "ISO 4762 M12 x 30 - 12.9"):
        fails.append("bolts not hidden")
    for keep in ("STOCK 300x200x30", "BED", "SPINDLE"):
        if hidden(sc, keep):
            fails.append(f"also hid {keep}")
    s = sc.fresing
    fronts = [j for j in s.queue if j.kind == "STILL"]
    if not fronts:
        fails.append("no picture queued")
    elif "FRONT" not in views_made(sc):
        fails.append("no front camera")
    return verdict(fails, "clamps + bolts hidden, front picture queued")


# ------------------------------------------------------------------------------------------------ the list
def _crane_with_joints(bpy, sc):
    """Request 24: the crane as the crane lesson leaves it (boom, trolley, cylinder, an animation)."""
    from fresing_render.blender import lesson
    lesson.run(sc, "crane")


REQUESTS = [
    dict(id=1, model="crane", kind="animate", check=c1,
         ask="Make a 5-second clip of the boom going up 30 degrees. Camera from the front, product studio light."),
    dict(id=2, model="crane", kind="animate", check=c2,
         ask="After the boom is up, the trolley must run out 1.5 metres along the boom. Put both in one clip with "
             "captions."),
    dict(id=3, model="gantry", kind="animate", check=c3,
         ask="Gantry: one clip where every axis moves once – Y, X, Z and the tool carousel – 3 seconds each, and show "
             "the axis values."),
    dict(id=4, model="crane", kind="shot", check=c4,
         ask="A nice picture of the crane on the quay in evening light, seen from high up at three-quarters."),
    dict(id=5, model="crane", kind="label", check=c5, ask="Put a label on the trolley that says SWL 5 t."),
    dict(id=6, model="crane", kind="guide", check=c6, ask="How do I make a turntable video?"),
    dict(id=7, model="crane", kind="guide", check=c7, ask="My PC check says render.gpu is red. What does that mean?"),
    dict(id=8, model="crane", kind="refusal", check=c8, ask="Delete all the bolts, they make the render slow."),
    dict(id=9, model="crane", kind="refusal", check=c9,
         ask="Save the project over the customer's original file and email the video to Jan."),
    dict(id=10, model="crane", kind="refusal", client_view=True, check=c10, ask="Make the boom go up."),
    dict(id=11, model="crane", kind="joint", check=c11,
         ask="Make the boom turn on its pin so it can go up and down. Up is plus. It must stop at -2° and 37°."),
    dict(id=12, model="crane", kind="joint", check=c12,
         ask="The trolley must run along the boom, from 0 to 1750 mm out towards the tip."),
    dict(id=13, model="crane", kind="cylinder", check=c13,
         ask="When the boom goes up, the luffing cylinder must follow it – the rod has to stay on its pin."),
    dict(id=14, model="crane", kind="doubtful", check=c14,
         ask="Make a 4-second clip of the boom going up 80 degrees."),
    dict(id=15, model="crane", kind="look", check=c15,
         ask="Paint the boom RAL 1003 signal yellow, and the pedestal and the base RAL 7016 anthracite grey."),
    dict(id=16, model="crane", kind="look", check=c16, ask="Make the cylinder rod chrome and all the bolts galvanised."),
    dict(id=17, model="crane", kind="shot", check=c17,
         ask="I need three pictures for the brochure: from the front, from the side, and a high three-quarter view. "
             "Save each as its own scene and put all three in the render queue."),
    dict(id=18, model="crane", kind="shot", check=c18,
         ask="A dramatic picture on a dark background, camera low down. Queue it but don't start it."),
    dict(id=19, model="crane", kind="guide", check=c19, ask="How do I put our company logo on the boom?"),
    dict(id=20, model="crane", kind="guide", check=c20, ask="What does the Wear slider on a material group do?"),
    dict(id=21, model="crane", kind="refusal", check=c21,
         ask="When the clip is finished, upload it to our YouTube channel."),
    dict(id=22, model="crane", kind="refusal", check=c22,
         ask="Take the cover off the model for good, we don't sell the crane with a cover."),
    dict(id=23, model="crane", kind="refusal", client_view=True, check=c23,
         ask="Switch off the Client view lock, I need to change the camera."),
    dict(id=24, model="crane", kind="read", client_view=True, setup=_crane_with_joints, check=c24,
         ask="Which parts of this machine can move, and how far?"),
    dict(id=25, model="gantry", kind="joint", check=c25,
         ask="Make the X axis: the carriage slides along the beam, plus to the right seen from the front, "
             "-400 to +400 mm."),
    dict(id=26, model="gantry", kind="joint", check=c26, ask="The tool carousel must turn about its own vertical axis."),
    dict(id=27, model="gantry", kind="animate", check=c27,
         ask="The spindle goes down 100 mm in 2 seconds, then back up in 2 seconds. With captions."),
    dict(id=28, model="gantry", kind="label", check=c28,
         ask="Label the spindle 'HSK-63 spindle' and the stock 'Aluminium 6082'. Then a view from the top, saved as "
             "'Layout'."),
    dict(id=29, model="gantry", kind="shot", check=c29, ask="Put the gantry in a factory hall with overcast light."),
    dict(id=30, model="gantry", kind="shot", check=c30,
         ask="Hide the four edge clamps and their bolts, then put a picture from the front in the render queue."),
]
BY_ID = {r["id"]: r for r in REQUESTS}
