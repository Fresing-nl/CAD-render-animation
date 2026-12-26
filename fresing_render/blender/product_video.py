"""One-click product video (task 0101).

Builds (or updates) the animation "Product video" from what the project already has, with ordinary steps the owner
can change in 6 Animation: title card -> one turn round the machine -> the machine's joints (each to its far limit and
back, a camera that watches the moving part) -> saved poses -> an Assembly sequence (take apart, hold, put together)
on one subassembly -> close-ups -> end card. After the saved poses a Back to CAD step brings the machine home (task
0129). Close-ups: the saved cameras; with none, spots the app picks (``pick_spots``: type plates and other decals,
then the moving parts round each joint), framed as 5 Scene & Render frames a selection. Pieces the project has no
material for are left out,
and the status line says which and why. The animation is tagged ``fr_product_video``; pressing again replaces its
steps (the operator asks first when the owner changed them: ``changed``). No other animation is touched.
"""

from __future__ import annotations

import math

import numpy as np

from ..core import presets, sequence as seq_core
from . import animation, build, cameras, joints, logic, sequence, states, steps

TAG = "fr_product_video"
NAME = "Product video"
CAM_TAG = "fr_product_video_cam"
SIG = "fr_pv_sig"

# task 0698 (0663 choice 1, owner's pick): a model's motions are its joints, made in Machine builder – never guessed
MOTIONS_FROM = ("the machine's motions – they come from Machine builder (its joints): ask who set up the model to add "
                "them, then make the video again")

LENGTHS = (20, 30, 60, 90)    # pv_seconds: 30, 60, 90 keep their stored numbers 0, 1, 2; 20 is 3 (task 0480a)
MIN_PARTS = 5                 # a subassembly worth taking apart
CARD_S = 3.0
HOLD_S = 1.5                  # the sequence stands apart this long
CLOSE_UPS = 2
SPOT_MARGIN = 1.6             # a close-up frames its spot this much larger (some of the machine round it shows)
SPOT_VIEWS = ("ISO", "ISO_LEFT", "ISO_BACK", "HIGH", "FRONT", "SIDE")    # tried in this order; the one that sees most


def find_animation(scene):
    return next((a for a in scene.fresing.animations if a.get(TAG)), None)


# ---------------------------------------------------------------------------
# what the project has
# ---------------------------------------------------------------------------

def _uid(ob) -> str:
    return ob.get(build.PROP_UID, ob.name)


def pick_subassembly(scene, tree=None):
    """The subassembly with the most parts (at least MIN_PARTS) that is not the whole model, else None."""
    tree = tree or logic.Tree(scene)
    roots = build.model_roots(scene)
    total = sum(logic.part_count(r, tree) for r in roots)
    skip = set()
    for r in roots:
        skip.add(r.name)
        skip.add(logic.top_level(r, tree).name)
    best, best_n = None, 0
    for ob in scene.objects:
        if ob.get(build.PROP_KIND) != "assembly" or ob.name in skip:
            continue
        n = logic.part_count(ob, tree)
        if n >= MIN_PARTS and n < total and n > best_n:
            best, best_n = ob, n
    return best


def chosen_subassembly(scene, tree=None):
    """(object or None, why not) for the option 'Take apart'."""
    s = scene.fresing
    if s.pv_sub == "NONE":
        return None, "you chose no subassembly to take apart"
    if s.pv_sub == "SELECTED":
        i = s.tree_index
        ob = s.tree[i].obj if 0 <= i < len(s.tree) else None
        if ob is None or ob.get(build.PROP_KIND) != "assembly":
            return None, "no subassembly is selected in the structure list"
        return ob, ""
    ob = pick_subassembly(scene, tree)
    if ob is None:
        return None, f"no subassembly with {MIN_PARTS} or more parts (apart from the whole model)"
    return ob, ""


def _span(j, diag: float) -> float:
    """How far a joint can travel, as a share of a full effort (to sort the longest first)."""
    lo, hi = joints.limits(j)
    if j.kind == "ROTATE":
        return (hi - lo) / math.pi if j.use_limits else 0.5
    return (hi - lo) / max(diag, 1e-6) if j.use_limits else 0.2


def usable_joints(scene, diag: float) -> list:
    """Joints worth showing: they move parts, are not followers, motors or cables; longest travel first."""
    from . import loops, paths
    out = []
    for j in scene.fresing.joints:
        if j.motion is None or j.follows or loops.is_worked(j) or joints.is_motor(j) or not len(j.members):
            continue
        if paths.is_cable_joint(scene, j) or j.get("fr_atc"):
            continue
        if not any(m.obj is not None for m in j.members):
            continue
        if j.use_limits and _span(j, diag) <= 1e-6:
            continue
        out.append(j)
    out.sort(key=lambda j: -_span(j, diag))
    return out


def saved_cameras(scene) -> list:
    return [c for c in cameras.fr_cameras(scene)
            if not c.get("fr_anim_camera") and not c.get(CAM_TAG) and not c.get("fr_turntable")]


def shows_whole_model(scene, cam) -> bool:
    """True when the camera has the whole model in its picture (the view the import makes, a beauty shot): not a
    close-up (task 0129)."""
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    pts = cameras._points(scene)                  # what a view of the model is fitted to: every part's box
    lo, hi = pts.min(axis=0), pts.max(axis=0)
    keep = [p for p in pts if np.any(np.isclose(p, lo, atol=1e-6) | np.isclose(p, hi, atol=1e-6))]   # the outside
    for p in keep or pts:
        v = world_to_camera_view(scene, cam, Vector(tuple(p)))
        if not (-0.02 <= v.x <= 1.02 and -0.02 <= v.y <= 1.02 and v.z > 0.0):
            return False
    return True


def closeup_cameras(scene) -> list:
    """The saved cameras that show a part of the machine close (not the whole model), at most CLOSE_UPS."""
    return [c for c in saved_cameras(scene) if not shows_whole_model(scene, c)][:CLOSE_UPS]


# ---------------------------------------------------------------------------
# the plan: a list of steps (plain dicts), made before anything is written
# ---------------------------------------------------------------------------

def plan(scene, seconds: int | None = None) -> dict:
    """Works out the steps. Returns {"steps": [...], "left_out": [reasons], "sub": object|None, "seconds": float}."""
    s = scene.fresing
    total = float(seconds or int(s.pv_seconds))
    cards = (CARD_S if s.pv_title_on else 0.0) + (CARD_S if s.pv_end_on else 0.0)
    body = max(6.0, total - cards)
    left: list[str] = []
    mn, mx = logic.update_bounds(scene)
    diag = float(math.dist(mn, mx)) or 1.0
    tree = logic.Tree(scene)

    js = usable_joints(scene, diag)[:max(0, s.pv_motions)] if s.pv_motions else []
    if not js:
        left.append(MOTIONS_FROM if s.pv_motions else "the machine's motions (you chose none)")
    poses = list(s.poses)[:max(0, s.pv_motions)] if s.pv_motions else []
    sub, why = chosen_subassembly(scene, tree)
    parts = []
    if sub is not None:
        parts = sequence.movers(scene, sub, tree).parts
        if len(parts) < 2:
            sub, why = None, "its parts would not move (hoses and chain links are drawn by the app)"
    if sub is None:
        left.append(f"the take-apart ({why})")
    closeups = closeup_cameras(scene)
    spots = [] if closeups else pick_spots(scene, usable_joints(scene, diag), tree)
    if not closeups and not spots:
        left.append("close-ups (no saved cameras, and no joint or decal to show close)")

    # shares of the body time, then re-scaled to the pieces that exist
    shares = {"orbit": 0.22}
    if js or poses:
        shares["motion"] = 0.36
    if sub is not None:
        shares["seq"] = 0.32
    if closeups or spots:
        shares["close"] = 0.10
    k = 1.0 / sum(shares.values())
    t = {name: body * v * k for name, v in shares.items()}

    steps: list[dict] = []
    clock = 0.0

    def add(**kw):
        kw.setdefault("start", clock)
        steps.append(kw)

    add(kind="CAMERA", label="Round the machine", camera_mode="ORBIT", angle=360.0, duration=t["orbit"],
        easing="LINEAR")
    clock += t["orbit"]

    if js or poses:
        n = len(js) + len(poses) + (1 if poses else 0)
        each = t["motion"] / n
        for j in js:
            lo, hi = joints.limits(j)
            now = joints.get_value(j)
            far = hi if (hi - now) >= (now - lo) else lo
            if not j.use_limits:
                far = now + (math.radians(45) if j.kind == "ROTATE" else 0.1 * diag)
            if abs(far - now) < 1e-6:
                continue
            half = each / 2
            # task 0698 (0663 #14): no camera that turns to watch the moving part – it put the machine half out of
            # the picture; the camera stays where the turn ended, fitted to the whole motion (``make``)
            for way, (a, b) in (("", (now, far)), (" back", (far, now))):
                add(kind="JOINT", label=f"{j.name}{way}", joint=j.name, from_value=a, to_value=b, duration=half,
                    easing="SMOOTH")
                clock += half
        for p in poses:
            add(kind="POSE", label=f"Pose {p.name}", pose=p.name, duration=each, easing="SMOOTH")
            clock += each
        if poses:                                   # a saved pose stays where it ends: home again (task 0129)
            add(kind="CAD", label="Back to CAD", duration=each, easing="SMOOTH")
            clock += each

    if sub is not None:
        n = len(parts)
        hold = min(HOLD_S, t["seq"] * 0.15)
        per_run = (t["seq"] - hold) / 2
        one = seq_core.duration(n, 1.0, 0.5)
        per_part = max(0.05, per_run / one) if one > 0 else 1.0
        add(kind="CAMERA", label="", camera_mode="MOVE", camera_for=sub.name, duration=min(2.0, per_run / 2),
            easing="SMOOTH")
        for mode, label in (("APART", f"Take {sub.get(build.PROP_NAME, sub.name)} apart"),
                            ("TOGETHER", "Put it together")):
            add(kind="SEQUENCE", label=label, seq_mode=mode, uid=_uid(sub), name=sub.get(build.PROP_NAME, sub.name),
                per_part=per_part, duration=per_run, easing="SMOOTH")
            clock += per_run + (hold if mode == "APART" else 0.0)

    if closeups:
        each = t["close"] / len(closeups)
        for c in closeups:
            add(kind="CAMERA", label=c.name, camera_mode="MOVE", camera_obj=c.name, duration=each, easing="SMOOTH")
            clock += each
    elif spots:
        each = t["close"] / len(spots)
        for k, sp in enumerate(spots):
            add(kind="CAMERA", label=f"Close-up: {sp['label']}", camera_mode="MOVE", spot=k, duration=each,
                easing="SMOOTH")
            clock += each

    return {"steps": steps, "left_out": left, "sub": sub, "seconds": clock + cards, "body": clock, "spots": spots}


# ---------------------------------------------------------------------------
# close-ups the app picks (task 0129)
# ---------------------------------------------------------------------------

def _box(objs) -> np.ndarray | None:
    pts = []
    for o in objs:
        if o.type != "MESH" or o.data is None:
            continue
        mw = np.array(o.matrix_world)
        bb = np.array([list(c) + [1.0] for c in o.bound_box])
        pts.append((mw @ bb.T).T[:, :3])
    return np.concatenate(pts) if pts else None


def moving_parts(scene, j, tree=None) -> list:
    """The parts a joint moves (its members and everything on them; visible, not left out)."""
    tree = tree or logic.Tree(scene)
    out = []
    for m in j.members:
        ob = m.obj
        if ob is None:
            continue
        for o in [ob] + list(tree.descendants(ob)):
            if (o.get(build.PROP_KIND) == "part" and o.type == "MESH" and not o.get(build.PROP_EXCLUDED)
                    and not o.hide_render and o not in out):
                out.append(o)
    return out


def _joint_spot(scene, j, tree, model_diag: float) -> dict | None:
    """The moving parts round the joint's axis: their boxes cut to a cube round the axis's origin (a boom is
    framed at its hinge, not as a whole), or their whole box when the axis lies away from them."""
    parts = moving_parts(scene, j, tree)
    pts = _box(parts)
    if pts is None or j.frame is None:
        return None
    origin = np.array(j.frame.matrix_world.translation)
    size = float(np.linalg.norm(pts.max(axis=0) - pts.min(axis=0)))
    r = min(max(0.3 * size, 0.05 * model_diag), 0.35 * model_diag)
    lo, hi = np.maximum(pts.min(axis=0), origin - r), np.minimum(pts.max(axis=0), origin + r)
    if np.any(hi <= lo):
        lo, hi = pts.min(axis=0), pts.max(axis=0)
    box = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    near = sorted(parts, key=lambda o: float(np.linalg.norm(np.array(o.matrix_world.translation) - origin)))
    return {"label": j.name, "points": box, "objects": parts, "focus": near[0] if near else None,
            "normal": None}


def _decal_spots(scene) -> list:
    """Type plates first, then other decals: their own box with some of the part round it."""
    from . import decals
    out = []
    for ob in scene.objects:
        if not decals.is_decal(ob) or ob.hide_render or ob.type != "MESH" or not len(ob.data.vertices):
            continue
        item = decals.find(ob.get(decals.PROP_KEY, ""))
        plate = item is not None and item.kind == "STICKER" and item.sticker == "TYPE_PLATE"
        pts = _box([ob])
        part = ob.parent
        n = np.zeros(3)
        mw3 = np.array(ob.matrix_world.to_3x3())
        for poly in ob.data.polygons[:64]:
            n += mw3 @ np.array(poly.normal) * poly.area
        n = n / (np.linalg.norm(n) or 1.0)
        label = (item.name if item is not None and item.name else "decal")
        out.append((0 if plate else 1, {"label": label, "points": pts, "objects": [part] if part else [ob],
                                        "focus": part, "normal": n}))
    out.sort(key=lambda x: x[0])
    return [d for _k, d in out]


def _visible_share(scene, points: np.ndarray, direction, objects) -> float:
    """How much of a spot a camera looking along -``direction`` sees: rays from 9 points of the spot towards the
    camera; a ray that reaches no part but the spot's own counts."""
    import bpy
    from mathutils import Vector
    deps = bpy.context.evaluated_depsgraph_get()
    own = {o.name for o in objects}
    lo, hi = points.min(axis=0), points.max(axis=0)
    mid = (lo + hi) / 2
    samples = [mid] + [mid + (hi - lo) * 0.35 * np.array(s) for s in
                       ((1, 1, 1), (-1, 1, 1), (1, -1, 1), (-1, -1, 1), (1, 1, -1), (-1, 1, -1), (1, -1, -1),
                        (-1, -1, -1))]
    d = Vector(tuple(direction)).normalized()
    reach = float(np.linalg.norm(hi - lo)) * 50 + 10.0
    seen = 0
    for p in samples:
        start = Vector(tuple(p)) + d * 1e-3
        hit, _loc, _n, _i, ob, _m = scene.ray_cast(deps, start, d, distance=reach)
        if not hit or ob is None or ob.name in own:
            seen += 1
    return seen / len(samples)


def pick_spots(scene, js: list | None = None, tree=None, n: int = CLOSE_UPS) -> list:
    """Up to ``n`` close-up spots when there are no saved cameras: a type plate (or another decal) first, then the
    moving parts round each joint (longest travel first). Each: {label, points (world box corners), objects (what it
    shows), focus (a part), direction (from the spot towards the camera)}."""
    tree = tree or logic.Tree(scene)
    mn, mx = logic.update_bounds(scene)
    model_diag = float(math.dist(mn, mx)) or 1.0
    if js is None:
        js = usable_joints(scene, model_diag)
    cands = _decal_spots(scene)[:1]
    for j in js:
        sp = _joint_spot(scene, j, tree, model_diag)
        if sp is not None:
            cands.append(sp)
    cands += _decal_spots(scene)[1:]
    out = []
    for sp in cands:
        if len(out) >= n:
            break
        views = [cameras.VIEWS[v][1] for v in SPOT_VIEWS]
        if sp["normal"] is not None:                   # a decal: from in front of it first, a little from above
            nv = np.asarray(sp["normal"], dtype=float) + np.array((0.0, 0.0, 0.35))
            views.insert(0, tuple(nv / (np.linalg.norm(nv) or 1.0)))
        best, best_share = None, -1.0
        for v in views:
            share = _visible_share(scene, sp["points"], v, sp["objects"])
            if share > best_share + 1e-9:
                best, best_share = v, share
            if share >= 0.999:
                break
        if best_share <= 0.0:
            continue
        sp["direction"] = best
        sp["seen"] = best_share
        out.append(sp)
    return out


# ---------------------------------------------------------------------------
# writing it
# ---------------------------------------------------------------------------

SIG_SKIP = {"rna_type", "seq_id", "ramp_typed"}       # seq_id: a new id at every make, nothing the owner chose
SIG_NEW = {"machine_ramp": 0.0}         # a setting that came later counts once it is set: a video made before stays as made


def _value_text(v) -> str:
    if isinstance(v, float):
        return f"{v:.4f}"
    if hasattr(v, "name") and hasattr(v, "bl_rna") and isinstance(getattr(v, "name", None), str):
        return v.name                                      # an object, camera, material …: by its name
    if hasattr(v, "__len__") and not isinstance(v, str):
        try:
            return "(" + ",".join(_value_text(x) for x in v) + ")"
        except TypeError:
            pass
    return str(v)


def _block_sig(b) -> str:
    """Every setting of a step (task 0698, review 0667 #10: easing, an Assembly sequence's direction / order /
    distance, a camera's look, a fade colour … – not only the ones a first list named), its lists by their items."""
    out = []
    for key, p in b.bl_rna.properties.items():
        if key in SIG_SKIP:
            continue
        v = getattr(b, key, None)
        if key in SIG_NEW and v == SIG_NEW[key]:
            continue
        if p.type == "COLLECTION":
            out.append(f"{key}=[" + ";".join(_block_sig(x) for x in v) + "]")
        elif p.type == "POINTER" and v is not None and not hasattr(v, "users"):
            out.append(f"{key}={{{_block_sig(v)}}}")       # a nested settings group
        else:
            out.append(f"{key}={_value_text(v)}")
    return "|".join(out)


def _sig(a) -> str:
    return "\n".join(_block_sig(b) for b in a.blocks)


def changed(scene) -> bool:
    """True when the owner changed the steps of the existing Product video since it was made."""
    a = find_animation(scene)
    return a is not None and a.get(SIG) is not None and a.get(SIG) != _sig(a)


def _drop_old_cameras(scene) -> None:
    for c in list(cameras.fr_cameras(scene)):
        if c.get(CAM_TAG):
            data = c.data
            bpy_remove(c, data)


def bpy_remove(ob, data) -> None:
    import bpy
    bpy.data.objects.remove(ob, do_unlink=True)
    if data is not None and data.users == 0:
        bpy.data.cameras.remove(data)


def _frame_camera(scene, name: str, points, view: str = "ISO", margin: float = 1.5):
    cam = cameras.add_camera(scene, view, name=name, points=points, margin=margin)
    cam[CAM_TAG] = True
    cam.hide_viewport = False
    return cam


def _bounds_points(objs):
    import numpy as np
    mn, mx = build.world_bounds([o for o in objs if o.type == "MESH"])
    return np.array([mn, mx], dtype=float)


# the finishing choices a new product video takes from the animation the user was working on (task 0451). Title card,
# end card and captions come from the product video's own options; the cards' seconds are CARD_S.
FINISHING = ("fin_logo", "fin_logo_size", "fin_subtitle", "fin_lift", "shape_fit", "music_on", "music_file", "music_start",
             "music_volume", "music_fade_in", "music_fade_out")


def copy_finishing(src, dst) -> list:
    """Copies the music, logo and framing choices of ``src`` into ``dst``. Returns the names copied."""
    if src is None or src == dst:
        return []
    for k in FINISHING:
        setattr(dst, k, getattr(src, k))
    return list(FINISHING)


def length_text(a) -> str:
    """'31 s with title and end card' - the length of the whole video, cards included (task 0451)."""
    from . import video
    cards = [n for n, on in (("title", a.fin_title_on), ("end", a.fin_end_on)) if on and a.video == "MP4"]
    total = video.film_length(a)[0]
    if not cards:
        return f"{total:.0f} s"
    names = " and ".join(cards)
    return f"{total:.0f} s with {names} card"


def make(scene) -> dict:
    """Make or update the animation. Returns {animation, plan, seconds, left_out}."""
    s = scene.fresing
    from . import sequence
    sequence.end_preview(scene)          # a sequence preview's places would be stored in the start scene (task 0140)
    if animation.has_keys(scene):
        animation.clear_keys(scene)
    info = plan(scene)
    tree = logic.Tree(scene)

    a = find_animation(scene)
    new = a is None
    if a is None:
        a = s.animations.add()
        a.name = animation.unique_name(scene, NAME)
        a[TAG] = True
        # task 0451: from the animation the user set music and a logo on (still the active one; taken after add(), 0809)
        copy_finishing(animation.active(scene), a)
    _drop_old_cameras(scene)

    # the start: the machine as it is, seen from a camera that frames all of it
    model_pts = cameras._points(scene)
    r = scene.render
    size = presets.compute(a.out_format, a.out_resolution, "auto", 300, 0.0, 1920, 1080)
    r.resolution_x, r.resolution_y = size.width, size.height
    r.pixel_aspect_x = r.pixel_aspect_y = 1.0
    from . import render
    try:
        cam0 = _frame_camera(scene, f"{NAME} start", model_pts, "ISO", cameras.SPACE.get(s.view_space, 1.06) + 0.1)
        cam_sub = None
        if info["sub"] is not None:
            sub_objs = logic.descendants(info["sub"], tree)
            cam_sub = _frame_camera(scene, f"{NAME} {info['sub'].name}", _bounds_points(sub_objs), "ISO", 1.9)
        spot_cams = []
        for sp in info.get("spots", []):
            cam = _frame_camera(scene, f"{NAME} close-up {sp['label']}", sp["points"], "ISO", SPOT_MARGIN)
            cameras.fit(cam, scene, sp["direction"], margin=SPOT_MARGIN, points=sp["points"])
            spot_cams.append(cam)
    finally:
        render.apply_output(scene, s)

    keep = s.shots_index
    shot = next((x for x in s.shots if x.get(TAG)), None)
    shot = states.save_shot(scene, shot.name if shot is not None else states.unique_shot_name(scene, NAME),
                            camera=cam0)
    shot[TAG] = True
    s.shots_index = keep if keep < len(s.shots) else s.shots_index

    a.start_shot = shot.name
    a.tail = 1.0
    a.blocks.clear()
    fps = float(animation.fps_of(a))
    for st in info["steps"]:
        b = a.blocks.add()
        b.kind = st["kind"]
        b.name = st["label"]
        # on whole frames: a step that starts where the one before ends must not land a frame inside it through
        # float32 rounding at a half frame (task 0129: "Two steps move 'Carriage' at the same time")
        f0, f1 = round(st["start"] * fps), round((st["start"] + st["duration"]) * fps)
        b.start, b.duration = f0 / fps, (f1 - f0) / fps
        b.easing = st.get("easing", "SMOOTH")
        if st["kind"] == "JOINT":
            j = s.joints[st["joint"]]
            b.joint = j.name
            b.use_from = False
            if j.kind == "ROTATE":
                b.from_angle, b.to_angle = st["from_value"], st["to_value"]
            else:
                b.from_dist, b.to_dist = st["from_value"], st["to_value"]
        elif st["kind"] == "POSE":
            b.pose = st["pose"]
        elif st["kind"] == "CAD":
            b.cad_whole = True
        elif st["kind"] == "SEQUENCE":
            b.target_uid, b.target_name = st["uid"], st["name"]
            b.seq_id = __import__("uuid").uuid4().hex[:12]
            b.seq_mode = st["seq_mode"]
            b.seq_part_time = st["per_part"]
            b.seq_overlap = 50.0
            b.duration = st["duration"]
        elif st["kind"] == "CAMERA":
            b.camera_mode = st["camera_mode"]
            if st["camera_mode"] == "ORBIT":
                b.orbit_angle = math.radians(st["angle"])
            elif st["camera_mode"] == "AIM":
                b.aim_uid, b.aim_name = st["aim_uid"], st["aim_name"]
            elif st.get("camera_for"):
                b.camera = cam_sub
            elif "spot" in st:
                b.camera = spot_cams[st["spot"]]
            else:
                b.camera = scene.objects.get(st["camera_obj"])
    # the sequence steps' length follows from their parts: keep what the plan set (count() would re-set it)
    for b in a.blocks:
        if b.kind == "SEQUENCE":
            sequence.count(scene, b)

    # cards and captions
    a.fin_title_on = bool(s.pv_title_on)
    a.fin_title = s.pv_title.strip() or _project_name(scene)
    a.fin_title_seconds = CARD_S
    a.fin_end_on = bool(s.pv_end_on)
    a.fin_end_seconds = CARD_S
    a.fin_captions = bool(s.pv_captions)
    if new and a.fin_logo == "NONE" and video_logo(scene):       # task 0698 (0663 #19): the brand kit's logo
        a.fin_logo = "BR"
    info["note"] = _fit_start(scene, a, cam0, size, cameras.SPACE.get(s.view_space, 1.06) + 0.1)
    a[SIG] = _sig(a)
    s.animations_index = list(s.animations).index(a)
    info["animation"] = a
    from . import video
    info["seconds"] = video.film_length(a)[0]
    return info


def _project_name(scene) -> str:
    from . import video
    return video.project_title(scene) or "Product video"


def video_logo(scene) -> str:
    from . import video
    return video._logo_path(scene.fresing)


def _whole_frames(a) -> int:
    """The last frame that shows the whole machine: before the first step whose camera moves to a closer view (the
    subassembly's camera, the close-ups)."""
    starts = [b.start for b in a.blocks if steps.camera_mode(b) in ("MOVE", "CUT", "READY") and b.enabled]
    end = min(starts) if starts else animation.length_seconds(a)
    return max(1, animation.frame_of(a, end))


def _fit_start(scene, a, cam, size, margin: float) -> str:
    """Task 0698 (0663 #14): the start camera keeps the whole machine in the picture through the turn round it and
    the motions after it – fitted as the turntable is (every angle of the turn) to the machine's place at moments of
    those steps. Returns a line when that camera looks through the workshop's roof or a wall ('' when not)."""
    d = cameras.VIEWS["ISO"][1]
    az = math.degrees(math.atan2(d[1], d[0]))
    el = math.degrees(math.atan2(d[2], math.hypot(d[0], d[1])))
    r = scene.render
    old = (r.resolution_x, r.resolution_y, r.pixel_aspect_x, r.pixel_aspect_y)
    r.resolution_x, r.resolution_y = size.width, size.height
    r.pixel_aspect_x = r.pixel_aspect_y = 1.0
    try:
        moves = any(b.enabled and not steps.camera_mode(b) for b in a.blocks)
        pts = None
        if moves:
            built = animation.bake(scene, a)
            last = min(int(built.get("frames", 1)), _whole_frames(a))
            frames = sorted({1, last} | {1 + round(k * (last - 1) / 23) for k in range(24)})
            pts = cameras.points_over_frames(scene, frames)
            animation.clear_keys(scene)
        cameras.fit_turntable(cam, scene, az, el, margin, points=pts)
    finally:
        r.resolution_x, r.resolution_y, r.pixel_aspect_x, r.pixel_aspect_y = old
    bpy_update()
    turn = next((b.orbit_angle for b in a.blocks if b.kind == "CAMERA" and b.camera_mode == "ORBIT"), 0.0)
    return cameras.blocked_words(scene, cameras.orbit_positions(scene, cam, turn or 0.0, 12 if turn else 0))


def bpy_update() -> None:
    import bpy
    bpy.context.view_layer.update()


def status(info: dict) -> str:
    text = f"{length_text(info['animation'])}, {len(info['animation'].blocks)} steps."
    if info["left_out"]:
        text += " Left out: " + "; ".join(info["left_out"]) + "."
    if info.get("note"):
        text += " " + info["note"] + "."
    return text
