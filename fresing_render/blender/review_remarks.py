"""Look through my film. The operator advances scan() on Blender's main thread, one slice at a time."""
from collections import defaultdict
from dataclasses import dataclass
import math
import os

import bpy
import numpy as np

from ..core import review_notes as N, review_remarks as R, review_store as S, review_things as T
from . import animation, callouts, clash, film_check, film_walk, joints
from . import review_notes as notes, review_things as things, review_try


def _limits(report, joint, values, start, end, index=None, gap=0):
    lo, hi = joints.limits(joint)
    excess = max((max(lo - v, v - hi) for v in values if joints.outside_limits(joint, v)), default=0)
    if excess:
        report.test("limit", start, joints.to_display(joint.kind, excess), joint.name,
                    end=end, subject=joint.name, step=index, gap=gap, unit=joints.unit_label(joint.kind))


def _steps(scene, a, report, length, clients):
    spans, captions = [], []
    texts = [a.fin_title, a.fin_subtitle, a.name]
    targets = defaultdict(list)
    windows, active = notes._windows(scene, a)
    for w, (i, b, _) in zip(windows, active):
        spans.append((w.start, w.end))
        texts.append(b.name)
        if b.name and a.fin_captions and w.end > w.start:
            captions.append((w.start, w.end, b.name, i))
        if b.kind == "JOINT":
            j = scene.fresing.joints.get(b.joint)
            if j:
                values = animation._block_values(j, b)
                _limits(report, j, values[1:] if b.use_from else values, w.start, w.end, i)
        if b.kind in {"CAMERA", "CAMERA_MOVE"}:
            targets["Camera"].append((w.start, w.end))
        if b.kind == "CAMERA" and b.camera_mode == "ORBIT" and w.end > w.start:
            report.test("fast", w.start, abs(math.degrees(b.orbit_angle)) / (w.end - w.start), end=w.end)
    for m in film_walk.walk(scene, a):
        j = scene.fresing.joints.get(m.joint)
        if not j:
            continue
        targets[m.joint].append((m.t0, m.t1))
        b = a.blocks[m.index]
        if b.kind != "JOINT":
            _limits(report, j, (m.low, m.high), m.t0, m.t1, m.index)
        if b.kind == "JOINT" and m.t1 > m.t0 and b.easing in {"LINEAR", "EASE_IN", "EASE_OUT"}:
            speed = joints.to_display(j.kind, abs(m.to - m.start)) / (m.t1 - m.t0)
            report.test("jerk", m.t0, speed, j.name, end=m.t1, subject=j.name, step=m.index,
                        unit=joints.unit_label(j.kind) + "/s")
    for name, intervals in targets.items():
        last = 0.
        for start, end in sorted(intervals):
            if last > start and end > start:
                report.test("overlap", start, min(last, end) - start, name, end=min(last, end), subject=name)
            last = max(end, last)
    if film_check.is_current(scene, a.name):
        length = min(length, (scene.frame_end - 1) / animation.fps_of(a))
    report.timing(spans, length)
    if a.fin_title_on:
        report.label(0, a.fin_title_seconds, a.fin_title + " " + a.fin_subtitle)
    for c in scene.fresing.callouts:
        texts.append(c.text)
        if scene.fresing.callouts_on and callouts.usable(c):
            start, end = callouts.window_for(a, c) or (0, length)
            report.label(start, min(end, length), c.text)
    for caption in captions:
        report.label(*caption)
    # Never copy a matched client name to the review folder.
    names = {x.strip().casefold() for x in clients.split(",") if x.strip()}
    if names:
        texts.extend(t.as_string() for t in bpy.data.texts)
        texts.extend(c.body for c in bpy.data.curves if isinstance(c, bpy.types.TextCurve))
        matches = sum(text.casefold().count(name) for name in names for text in texts)
        report.test("client", 0, matches)
    report.test("draft", 0, ("eevee", "draft", "preview", "final", "best").index(a.quality) + 1, a.quality)
    return {animation.frame_of(a, w.start) for w, (_, b, _) in zip(windows, active)
            if b.kind == "CAMERA" and b.camera_mode == "CUT"}


def _clashes(scene, a, report):
    """Only the current Clash check knows the answer, including the cable hooks."""
    if not film_check.is_current(scene, a.name) or not clash.state(scene)["checked"]:
        return False
    result = clash.settings(scene)
    if result.anim != a.name:
        return False
    cables = {c.part.name for c in scene.fresing.cables if c.part}
    fps = animation.fps_of(a)
    for row in result.rows:
        if row.kind == "CLASH":
            pair = sorted([row.part_a, row.part_b])
            key = "cable" if cables.intersection(pair) else "clash"
            report.test(key, max(0, row.frame_from - 1) / fps, row.depth * 1000,
                        f"{row.label_a} / {row.label_b}", end=max(0, row.frame_to - 1) / fps,
                        subject=repr(pair), gap=1 / fps)
    return True


def _existing(scene, a):
    film = things.id_of("animation", a) if a else ""
    return notes.read(scene, film=film) if film else []


def show_fix(scene, key):
    """Only offer the fixed easing choice on a still matching move. Never interpret a note's words."""
    note = next((n for n in _existing(scene, animation.active(scene)) if n["id"] == key), None)
    if note and note["source"] == "app:jerk" and note["place"] == "ok" and not review_try.blocked(scene):
        for link, decision in zip(note["links"], note["decisions"]):
            if decision == "dropped" or link["kind"] != "step" or link["id"] != note["at"]["a"].get("step"):
                continue
            answer = things.resolve(scene, link, write=False)
            if T.writable(answer):
                thing = answer["thing"]
                b = thing.ref
                if b.enabled and b.kind == "JOINT" and b.easing in {"LINEAR", "EASE_IN", "EASE_OUT"}:
                    return review_try.open_try(scene, "step", b, "easing", "SMOOTH", thing.inside)
    raise S.Refused("Check this step again before trying a fix")


def scan(scene, limits=None, clients="", folder=""):
    """Yield progress lines. Closing before publication discards the measurements."""
    a = animation.active(scene)
    if not a:
        raise S.Refused("Pick an animation first")
    if notes.locked(scene) or not bpy.data.filepath or not things.may_write():
        raise S.Refused("Save an editable project first")
    if review_try.blocked(scene):
        raise S.Refused(review_try.blocked(scene))
    length = animation.length_seconds(a)
    report = R.Report(limits)
    signature = film_check.steps_key(scene, a)
    yield "Checking steps and words"
    cuts = _steps(scene, a, report, length, clients)
    skipped = []
    if not _clashes(scene, a, report) and film_check.matters(scene, a):
        skipped.append("run Clash check for intersections")
    yield "Checking pictures"
    yield from _pictures(scene, a, report, length, cuts, folder, skipped)
    if animation.active(scene) != a or notes.locked(scene) or film_check.steps_key(scene, a) != signature:
        raise S.Refused("The animation changed. Look through it again")
    existing = _existing(scene, a)
    report.test("open", 0, sum(n["state"] in N.OPEN and not n["source"].startswith("app:") for n in existing))
    found = report.top(existing, fps=animation.fps_of(a))
    for row in reversed(found):  # Film shows the latest note first.
        notes.add(scene, row.text, start=animation.frame_of(a, row.start), end=animation.frame_of(a, row.end),
                  source="app:" + row.rule, subject=row.subject, step=row.step)
    if found:
        notes.refresh(scene)
    from ..core.words import plural
    return " · ".join([plural(len(found), "new note"), *skipped])


def _labels(scene, a, boxes, size, t, gap, report):
    if not scene.fresing.callouts_on or not scene.fresing.callouts:
        return
    mat = callouts.camera_matrix(scene, size)
    for c in scene.fresing.callouts:
        if not callouts.usable(c) or callouts.is_hidden(c.part):
            continue
        win = callouts.window_for(a, c)
        if win and not win[0] <= t < win[1]:
            continue
        xy = callouts.anchor_pixel(scene, c, size, mat)
        outside = max(-xy[0], -xy[1], xy[0] - size[0], xy[1] - size[1]) if xy else max(size)
        report.test("outside", t, outside, c.text[:48], subject=c.text, gap=gap)
    draws = callouts.draws_at(scene, size, t, a, boxes=boxes)
    for i, d in enumerate(draws):
        box = d.box
        report.test("outside", t, max(-box.x, -box.y, box.x + box.w - size[0], box.y + box.h - size[1]),
                    d.text[:48], subject=d.text, gap=gap)
        for other in draws[:i]:
            share = box.overlap_area(other.box) / max(1, min(box.w * box.h, other.box.w * other.box.h))
            pair = " / ".join(sorted([d.text, other.text]))
            report.test("cover", t, 100 * share, pair[:60], subject=pair, gap=gap)


def _camera(scene, boxes, size, t, gap, report, previous, cut, obstacles):
    from ..core import shot_rules
    from . import place, shot_proposals, surroundings
    cam = scene.camera
    eye = cam.matrix_world.translation
    axes = cam.matrix_world.to_quaternion().to_matrix()
    direction = -axes.col[2]
    floor = surroundings.seabed_z(scene)
    if floor is None:
        floor = place.floor_z(scene)
    report.test("ground", t, (floor - eye.z) * 1000, gap=gap)
    if abs(direction.z) < .99:
        report.test("tilt", t, abs(math.degrees(math.atan2(axes[2][0], axes[2][1]))), gap=gap)
    world = boxes.world_corners(scene)
    width = cam.data.ortho_scale
    if len(world):
        depth = max(.001, (world.mean(axis=0) - np.array(eye)) @ np.array(direction))
        if cam.data.type == "PERSP":
            width = depth * cam.data.sensor_width / cam.data.lens
    if previous:
        old_dir, old_width, old_eye, old_cam = previous
        angle = math.degrees(direction.angle(old_dir, 0.0))
        if cut or old_cam != cam.name:
            if max(width, old_width) < shot_rules.DIFFER_WIDTH * min(width, old_width):
                report.test("jump", t, angle)
        elif gap:
            pan = math.degrees(math.atan2((eye - old_eye).length, max(.001, width))) if len(world) else 0
            report.test("fast", t, max(angle, pan) / gap, gap=gap)
    state = direction, width, eye, cam.name
    if not len(world):
        if len(boxes.idx):
            report.test("hidden", t, 100, gap=gap)
        return state
    # A back face in both directions is evidence of being inside a solid, unlike a bounding box.
    # Asking Blender for a ray builds a scene-wide acceleration structure. A camera
    # outside every part, with no possible foreground, needs no ray at all.
    hit = False
    if obstacles or (world.min(axis=0) <= eye).all() and (world.max(axis=0) >= eye).all():
        dg = bpy.context.evaluated_depsgraph_get()
        hit, p, normal, _, ob, _ = scene.ray_cast(dg, eye, direction)
    if hit and ob.get("fr_kind") == "part" and normal.dot(direction) > 0:
        back, q, n, _, other, _ = scene.ray_cast(dg, eye, -direction)
        if back and other == ob and n.dot(direction) < 0:
            report.test("inside", t, min((p - eye).length, (q - eye).length) * 1000, ob.name, subject=ob.name, gap=gap)
            return state
    if shot_proposals.kind_of(cam) == "detail":
        return state
    mat = callouts.camera_matrix(scene, size)
    px, front = callouts.project(mat, size, world)
    if front.any():
        lo = px[front].min(axis=0) / size
        hi = px[front].max(axis=0) / size
    if not front.any() or (hi < 0).any() or (lo > 1).any():
        report.test("hidden", t, 100, gap=gap)
        return state
    if hit and ob.name in obstacles and not ob.hide_render:
        # Confirm obstruction towards several different parts before calling a machine hidden.
        centres = world.reshape(-1, 8, 3).mean(axis=1)
        rays = centres[::max(1, len(centres) // 9)][:9]
        blocked = 0
        for point in rays:
            delta = point - np.array(eye)
            ok, _, _, _, cover, _ = scene.ray_cast(dg, eye, delta, distance=float(np.linalg.norm(delta)))
            blocked += int(ok and not cover.hide_render and cover.name in obstacles)
        report.test("hidden", t, 100 * blocked / len(rays), gap=gap)
    fill = max(hi - lo)
    report.test("small", t, 100 * fill, gap=gap)
    if fill < 1.8:  # an extreme close-up is unlikely to be a whole-machine shot
        report.test("edge", t, 100 * max(-min(lo), max(hi) - 1), gap=gap)
    return state


@dataclass
class Wheel:
    joint: object
    radius: float
    own: set
    top: object = None
    width: float = 0.
    frame: object = None


def _wheels(scene):
    from ..core import vehicle_rig as V
    from . import vehicle_rig
    for rig in vehicle_rig.rigs(scene):
        if vehicle_rig.is_made(rig):
            js = vehicle_rig.joints_of(scene, rig)
            own = {p.name for p in vehicle_rig.parts_below(rig.top, scene)} if rig.top else set()
            for i, side, data in V.stations(vehicle_rig.spec(rig)):
                joint = js.get(V.key(i, side, "roll"))
                if joint and joint.motion:
                    yield Wheel(joint, V.radius(data), own, rig.top, data["wheel"]["w"], vehicle_rig.frame(rig))


def _tyre_gap(scene, wheel, p, floor, threshold):
    """Check the shoulders and the arc too when the centre line goes into a rut."""
    from . import lifting_rig

    def clearance(xy, radius):
        ground, _ = lifting_rig.surface_at(scene, xy, p.z, ignore=wheel.own, ground=floor)
        return p.z - radius - ground

    gap = clearance(p.xy, wheel.radius)
    if gap < threshold or not wheel.top:
        return gap
    matrix = wheel.top.matrix_world
    if wheel.frame is not None:
        matrix = matrix @ wheel.frame
    ahead, left = matrix.col[0].xy, matrix.col[1].xy
    for part in (0., -.25, .25, -.5, .5):
        distance = part * wheel.radius
        reach = math.sqrt(wheel.radius ** 2 - distance ** 2)
        for side in (-.4, .4, 0.):
            xy = p.xy + ahead * distance + left * (side * wheel.width)
            gap = min(gap, clearance(xy, reach))
            if gap < threshold:
                return gap
    return gap


def _contact(scene, report, wheels, last, t, gap, view=None):
    from . import lifting, lifting_rig, place
    floor = place.floor_z(scene)
    for wheel in wheels:
        j, radius = wheel.joint, wheel.radius
        p = j.motion.matrix_world.translation
        if view is not None:
            xy, front = callouts.project(view, (1, 1), p)
            if not front[0] or np.any((xy < 0) | (xy > 1)):
                last.pop(j.name, None)
                continue
        angle = joints.get_value(j)
        if j.name in last:
            old, before = last[j.name]
            travel, roll = (p - old).length, abs(angle - before) * radius
            if travel > .05:
                report.test("wheel", t, abs(travel - roll) * 100 / travel, j.name, subject=j.name, gap=gap)
        last[j.name] = p, angle
        limit = report.limits["hang"]
        if limit is not None:
            clearance = _tyre_gap(scene, wheel, p, floor, limit / 1000)
            report.test("hang", t, clearance * 1000, j.name, subject=j.name, gap=gap)
    for load in lifting.plan(scene).loads:
        if load.rig_state == "DOWN" or (load.rig_state == "HUNG" and not load.hang):
            g = lifting_rig.ground_gap(scene, load)
            if g:
                report.test("load", t, g["gap"] * 1000, load.name, subject=load.name, gap=gap)


def _siblings(scene):
    """Small CAD subassemblies with a split parent chain. Exclude the root and unrelated assemblies."""
    from . import build
    groups = defaultdict(list)
    for ob in build.iter_parts(scene):
        parent = build.logical_parent(ob)
        if parent and not parent.get(build.PROP_ROOT) and not ob.hide_render:
            groups[parent.name].append(ob)
    for parts in groups.values():
        if 3 <= len(parts) <= 100 and len({ob.parent for ob in parts}) > 1:
            yield parts, np.array([ob.matrix_world.translation for ob in parts])


def _left_behind(groups, t, gap, report):
    for parts, initial in groups:
        points = np.array([ob.matrix_world.translation for ob in parts])
        moved = np.linalg.norm(points - initial, axis=1)
        still = np.flatnonzero(moved < .001)
        if len(still) != 1 or (moved > .1).sum() < len(parts) - 1:
            continue
        i = still[0]
        before = np.linalg.norm(initial - initial[i], axis=1)
        after = np.linalg.norm(points - points[i], axis=1)
        before[i] = after[i] = np.inf
        if before.min() < .15 and after.min() > 3 * before.min() + .1:
            report.test("behind", t, after.min() * 1000, parts[i].name, subject=parts[i].name, gap=gap)


def _exposure(path, report, t, gap):
    # Load a separate copy. Never scale or remove an image used by the project.
    image = bpy.data.images.load(path, check_existing=False)
    try:
        if not all(image.size):
            raise OSError("Unreadable frame")
        image.scale(96, 54)
        pixels = np.array(image.pixels[:]).reshape(-1, 4)
        shown = pixels[pixels[:, 3] > .5, :3]
        if len(shown):
            report.test("dark", t, 100 * np.mean(shown.max(axis=1) < .004), gap=gap)
            report.test("burnt", t, 100 * np.mean(shown.min(axis=1) > .98), gap=gap)
    finally:
        bpy.data.images.remove(image)


def _pictures(scene, a, report, length, cuts, folder, skipped):
    from ..core import presets
    size = presets.compute(a.out_format, a.out_resolution, "auto", 300, 0., 1920, 1080)
    size = size.width, size.height
    fps = animation.fps_of(a)
    built = film_check.is_current(scene, a.name)
    last = animation.frame_of(a, length)
    if built:
        last = max(last, scene.frame_end)
        length = (last - 1) / fps
    stride = max(1, round(fps / 2))
    frames = set(range(1, last + 1, stride)) | {last} | cuts | {f - 1 for f in cuts if f > 1}
    frames.update(m.frame for m in scene.timeline_markers if m.camera and 1 <= m.frame <= last)
    missing = []
    if folder:
        folder = bpy.path.abspath(folder)
        files = set(os.listdir(folder))
        missing = [f for f in range(1, last + 1) if f"frame_{f:04d}.png" not in files]
    else:
        skipped.append("choose a frame folder for exposure")
    images = [im for im in bpy.data.images if im.source == "FILE" and im.users and im.filepath and not im.packed_file]
    absent = [im for im in images if not os.path.isfile(bpy.path.abspath(im.filepath, library=im.library))]
    if absent:
        report.test("missing", 0, len(absent), "Linked pictures", subject="linked")
    if not built:
        skipped.append("Build for moving pictures")

    use_camera = scene.camera and (not built or animation.shows_film_camera(scene, a))
    if not use_camera:
        skipped.append("select the film camera" if scene.camera else "no camera")
    saved = scene.frame_current, scene.frame_subframe, scene.camera
    previous, wheels, positions, groups = None, list(_wheels(scene)), {}, []
    try:
        boxes = None
        obstacles = {ob.name for ob in scene.objects if ob.type == "MESH" and ob.get("fr_kind") != "part"
                     and not ob.is_shadow_catcher and ob.visible_camera and not ob.hide_render}
        before = 1
        for f in sorted(frames):
            t, gap = (f - 1) / fps, (f - before) / fps
            if built or f == 1:
                if built:
                    scene.frame_set(f)
                if boxes is None:
                    groups = list(_siblings(scene))
                    boxes = callouts.PartBoxes(scene)
                if not boxes.valid(scene):
                    raise S.Refused("The model changed during review. Look again")
                if use_camera and scene.camera:
                    previous = _camera(scene, boxes, size, t, gap, report, previous, f in cuts, obstacles)
                    _labels(scene, a, boxes, size, t, gap, report)
                view = callouts.camera_matrix(scene, size) if wheels and use_camera else None
                _contact(scene, report, wheels, positions, t, gap, view)
                _left_behind(groups, t, gap, report)
                for j in scene.fresing.joints:
                    if j.use_limits:
                        _limits(report, j, [joints.get_value(j)], t, t, gap=gap)
            if folder:
                name = f"frame_{f:04d}.png"
                if name in files:
                    try:
                        _exposure(os.path.join(folder, name), report, t, gap)
                    except (OSError, RuntimeError):
                        missing.append(f)
            before = f
            yield f"Looking at {t:.1f} of {length:.1f} s"
            if not built and not folder:
                break
    finally:
        if built:
            scene.frame_set(saved[0], subframe=saved[1])
            if scene.camera != saved[2]:
                scene.camera = saved[2]
    if missing:
        report.test("missing", (min(missing) - 1) / fps, len(missing), "Rendered frames",
                    end=(max(missing) - 1) / fps, subject="frames")
