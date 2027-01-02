"""Saved cameras: standard views fitted to the model or the selection, or the current view;
background blur with a sharp spot picked on the model; the turntable camera (task 0017)."""

from __future__ import annotations

import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from ..core import studio
from . import build

COLLECTION = "FR Cameras"
PROP_BLUR = "fr_blur"            # on a camera: NONE | LITTLE | STRONG (missing: made before task 0017)
PROP_FOCUS = "fr_focus"          # on the small marker of a camera's sharp spot
PROP_FOCUS_PART = "fr_focus_part"

# direction FROM the model centre TOWARDS the camera (front = -Y, right = +X)
VIEWS = {
    "ISOMETRIC": ("Isometric", (1.0, -1.0, 1.0)),
    "FRONT": ("Front", (0.0, -1.0, 0.12)),
    "SIDE": ("Side", (1.0, 0.0, 0.12)),
    "TOP": ("Top", (0.0, -0.0001, 1.0)),
    "LOW": ("3/4 hero, low", (1.0, -1.6, 0.25)),
    "HIGH": ("3/4 hero, high", (1.0, -1.6, 1.1)),
    "ISO": ("Iso front-right", (1.0, -1.0, 0.75)),
    "ISO_LEFT": ("Iso front-left", (-1.0, -1.0, 0.75)),
    "ISO_BACK": ("Iso back-right", (1.0, 1.0, 0.75)),
    "BACK": ("Back", (0.0, 1.0, 0.12)),
}
STANDARD_VIEWS = ("ISOMETRIC", "FRONT", "SIDE", "TOP", "LOW", "HIGH")     # the buttons in panel 5
ORTHO_VIEWS = ("ISOMETRIC",)     # no perspective: parallel lines stay parallel
VIEW_TIPS = {
    "ISOMETRIC": "The technical isometric view from the front right (35° from above), without perspective: "
                 "parallel edges stay parallel, like a CAD drawing",
    "FRONT": "Straight at the front of the machine, from a little above",
    "SIDE": "Straight at the right side of the machine, from a little above",
    "TOP": "Straight down from above: the layout of the machine",
    "LOW": "From the front right and low: the machine looks big and strong (hero shot)",
    "HIGH": "From the front right and higher up: shows the machine and its top (hero shot)",
    "ISO": "From the front right and above, with perspective (the camera of the import)",
    "ISO_LEFT": "From the front left and above, with perspective",
    "ISO_BACK": "From the back right and above, with perspective",
    "BACK": "Straight at the back of the machine, from a little above",
}
SPACE = {"TIGHT": 1.02, "NORMAL": 1.06, "ROOMY": 1.18}       # frame size around the model


def collection(scene) -> bpy.types.Collection:
    col = bpy.data.collections.get(COLLECTION)
    if col is None:
        col = bpy.data.collections.new(COLLECTION)
    if col.name not in scene.collection.children:
        scene.collection.children.link(col)
    return col


def fr_cameras(scene) -> list[bpy.types.Object]:
    col = bpy.data.collections.get(COLLECTION)   # cheap: no scan over every part
    if col is None:
        return []
    return [ob for ob in col.objects if ob.type == "CAMERA" and ob.get("fr_camera")]


# task 0698 (0665 #10): the building round the machine – the workshop's doors (``logic.APP_MADE_TAGS``) and a House
# Planner house – is no machine: "Whole model", the hero shots and Fit frame the machine without it. A workshop crane
# stays in: it moves, and the user shows it (tour set "workshop_crane")
SURROUNDINGS_TAGS = ("fr_ws_door_key",)
HOUSE_TAG = "fr_house"                 # house_import.TAG: "part" on every part of a house
WORKSHOP_TAG = "fr_ws_part"            # maker_workshop.TAG: on each workshop object (walls, roofs, floors …)


def is_surroundings(ob) -> bool:
    return ob.get(HOUSE_TAG) == "part" or any(t in ob for t in SURROUNDINGS_TAGS)


def machine_parts(scene) -> list:
    """The visible parts of the machine (every part when none is visible): the surroundings' parts left out, unless
    the project has nothing else."""
    parts = [ob for ob in build.iter_parts(scene) if ob.visible_get()] or list(build.iter_parts(scene))
    from . import samples
    own = [ob for ob in parts if not is_surroundings(ob) and samples.TAG not in ob]
    return own or parts


def _bounds(scene):
    return build.world_bounds(machine_parts(scene))


def look_at(ob: bpy.types.Object, target: Vector) -> None:
    direction = target - ob.location
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = direction.to_track_quat("-Z", "Y")


def _points(scene) -> np.ndarray:
    """World-space bounding-box corners of every visible part of the machine (tighter than one big box); task 0746:
    with no machine, the place (the workshop, else the terrain)."""
    from . import surroundings_first
    if surroundings_first.machine_count(scene) == 0:
        got = surroundings_first.place_points(scene)
        if got is not None:
            return got
    return _part_points(scene, machine_parts(scene))


def _part_points(scene, parts):
    pts = []
    for ob in parts:
        if ob.type != "MESH" or ob.data is None:
            continue
        mw = np.array(ob.matrix_world)
        bb = np.array([list(c) + [1.0] for c in ob.bound_box])
        pts.append((mw @ bb.T).T[:, :3])
    from . import pattern                     # task 0798: a pattern's light copies are in the picture too
    if pts and pattern.has_light(scene):
        pts.append(np.array([(x, y, z) for lo, hi in pattern.light_boxes(scene) for x in (lo.x, hi.x)
                             for y in (lo.y, hi.y) for z in (lo.z, hi.z)]).reshape(-1, 3))
    if not pts:
        return np.array([[-1.0, -1.0, 0.0], [1.0, 1.0, 1.0]])
    return np.concatenate(pts)


def points_over_frames(scene, frames) -> np.ndarray:
    """Model corners at several animation frames (to frame a camera on the whole motion)."""
    current = scene.frame_current
    out = []
    try:
        for f in frames:
            scene.frame_set(int(f))
            out.append(_points(scene))
    finally:
        scene.frame_set(current)
    return np.concatenate(out) if out else _points(scene)


def _nearest(pts) -> float:
    """How near a camera may come to the middle of ``pts``: 10 cm, and nearer for a part smaller than 20 cm (task
    0835k: a part of 8 mm filled an eighth of the picture)."""
    size = float(np.ptp(pts, axis=0).max()) if len(pts) else 0.0
    return max(0.001, min(0.1, 0.5 * size))


def fit(ob: bpy.types.Object, scene, direction=None, margin: float = 1.06, points=None) -> None:
    """Aim the camera along its view direction so the visible model fills the frame."""
    pts = _points(scene) if points is None else points
    center = (pts.min(axis=0) + pts.max(axis=0)) / 2
    if direction is None:
        bpy.context.view_layer.update()
        d = (ob.matrix_world.to_quaternion() @ Vector((0, 0, 1))).normalized()
    else:
        d = Vector(direction).normalized()
    cam = ob.data
    rx = scene.render.resolution_x * scene.render.pixel_aspect_x
    ry = scene.render.resolution_y * scene.render.pixel_aspect_y
    aspect = rx / max(1, ry)

    rot = (-d).to_track_quat("-Z", "Y")
    R = np.array(rot.to_matrix())              # columns: camera x, y, z axes in world space
    dvec = np.array(d)

    def camera_coords(c):
        return (pts - c) @ R                    # (N, 3) in camera axes, z towards the camera

    if cam.type == "ORTHO":
        for _ in range(2):
            P = camera_coords(center)
            mid = (P.min(axis=0) + P.max(axis=0)) / 2
            center = center + R[:, 0] * mid[0] + R[:, 1] * mid[1]
        P = camera_coords(center)
        w = (P[:, 0].max() - P[:, 0].min())
        h = (P[:, 1].max() - P[:, 1].min())
        depth = float(np.ptp(P[:, 2])) + 1.0
        ob.location = Vector((center + dvec * (depth * 2)).tolist())
        ob.rotation_mode = "QUATERNION"
        ob.rotation_quaternion = rot
        # the ortho scale is the longer side of the picture: across for landscape, up for portrait
        cam.ortho_scale = (max(w, h * aspect) if aspect >= 1 else max(h, w / aspect)) * margin
        cam.clip_end = max(cam.clip_end, depth * 4)
        _after_move(ob, scene)
        return

    fov_long = 2 * math.atan(cam.sensor_width / (2 * cam.lens))
    if aspect >= 1:
        tx = math.tan(fov_long / 2)
        ty = tx / aspect
    else:
        ty = math.tan(fov_long / 2)
        tx = ty * aspect
    tx /= margin
    ty /= margin

    near = _nearest(pts)
    dist = 1.0
    for _ in range(3):
        P = camera_coords(center)
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        dist = float(max(np.max(np.abs(x) / tx + z), np.max(np.abs(y) / ty + z), near))
        # re-centre on the projected extents so the model sits in the middle of the frame
        depth = np.maximum(dist - z, 1e-6)
        u, v = x / depth, y / depth
        du = (u.max() + u.min()) / 2
        dv = (v.max() + v.min()) / 2
        center = center + R[:, 0] * du * dist + R[:, 1] * dv * dist
    P = camera_coords(center)
    dist = float(max(np.max(np.abs(P[:, 0]) / tx + P[:, 2]), np.max(np.abs(P[:, 1]) / ty + P[:, 2]), near))
    ob.location = Vector((center + dvec * dist).tolist())
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = rot
    cam.clip_start = max(0.001, dist * 0.002)
    cam.clip_end = max(100.0, dist * 10)
    if PROP_BLUR in ob:
        _after_move(ob, scene)
    elif cam.dof.use_dof:                      # a camera with blur from before task 0017
        cam.dof.focus_distance = dist


# ---------------------------------------------------------------------------
# task 0452 (B2 row 8): a new picture shape keeps the model in the picture
# ---------------------------------------------------------------------------

PROP_FITTED = "fr_fitted_at"     # on a camera: where keep_in_view put it (moved since: the user's place, kept)
_HOLD = [0]          # > 0: a saved scene puts back its own camera and size together – no fitting in between


class hold_still:
    """``with cameras.hold_still():`` – a change of the picture's shape inside it does not fit the camera."""

    def __enter__(self):
        _HOLD[0] += 1

    def __exit__(self, *_exc):
        _HOLD[0] -= 1


def reach(ob, aspect: float, points) -> float:
    """How far the model's corners ``points`` reach in the picture of camera ``ob`` when the picture's width / height
    is ``aspect``: the largest of |x| / half the width and |y| / half the height (1: on the picture's edge, above 1:
    cut off). Infinite when a corner lies behind the camera."""
    cd = ob.data
    pts = np.asarray(points, dtype=float)
    if not len(pts):
        return 0.0
    inv = np.array(ob.matrix_world.normalized().inverted())
    loc = pts @ inv[:3, :3].T + inv[:3, 3]
    if cd.type == "ORTHO":
        half_long = cd.ortho_scale / 2.0
        u, v = loc[:, 0], loc[:, 1]
    else:
        if (loc[:, 2] > -1e-6).any():
            return float("inf")
        u, v = loc[:, 0] / -loc[:, 2], loc[:, 1] / -loc[:, 2]
        fit_ = cd.sensor_fit
        if fit_ == "AUTO":
            half_long = cd.sensor_width / (2.0 * cd.lens)
        elif fit_ == "HORIZONTAL":
            half_long = cd.sensor_width / (2.0 * cd.lens) * (1.0 if aspect >= 1.0 else 1.0 / aspect)
        else:
            half_long = cd.sensor_height / (2.0 * cd.lens) * (aspect if aspect >= 1.0 else 1.0)
    hx, hy = (half_long, half_long / aspect) if aspect >= 1.0 else (half_long * aspect, half_long)
    cu, cv = cd.shift_x * 2.0 * half_long, cd.shift_y * 2.0 * half_long
    return float(max(np.max(np.abs(u - cu)) / hx, np.max(np.abs(v - cv)) / hy))


def aspect_of(scene) -> float:
    r = scene.render
    return r.resolution_x * r.pixel_aspect_x / max(1.0, r.resolution_y * r.pixel_aspect_y)


def can_refit(ob) -> bool:
    """A still camera of the user's: not the animation's, not moved by keys, a parent or a constraint."""
    if ob is None or ob.type != "CAMERA" or ob.get("fr_anim_camera") or ob.parent is not None or len(ob.constraints):
        return False
    ad = ob.animation_data
    return not (ad is not None and (ad.action is not None or len(ad.drivers)))


def keep_in_view(scene, old_aspect: float) -> str:
    """After the picture's shape changed from ``old_aspect`` (a new Format or Orientation): when the whole model was in
    the active camera's picture and now is not, move the camera back along its view (same direction and lens) until it
    is – a camera that showed only part of the model on purpose is left as it is. Returns the message ('' when
    nothing moved)."""
    if _HOLD[0]:
        return ""
    ob = scene.camera
    new_aspect = aspect_of(scene)
    if not can_refit(ob) or abs(new_aspect - old_aspect) < 1e-6 or not any(True for _ in build.iter_parts(scene)):
        return ""
    bpy.context.view_layer.update()
    pts = _points(scene)
    was = ob.get(PROP_FITTED)
    ours = was is not None and len(was) == 3 and (Vector(was) - ob.location).length < 1e-5
    if not ours and (reach(ob, old_aspect, pts) > 1.0 + 1e-3 or reach(ob, new_aspect, pts) <= 1.0 + 1e-3):
        return ""
    # (a camera this did fit and nobody moved since: fitted again for every new shape, closer or further – typing
    # a Custom width before its height made a picture 64 x 1080 for a moment)
    before = ob.location.copy()
    fit(ob, scene, points=pts)
    ob[PROP_FITTED] = list(ob.location)
    if (ob.location - before).length < 1e-6:
        return ""
    return f"Camera '{ob.name}' moved so the whole model fits the new picture shape"


def display_size(scene) -> float:
    """Camera gizmo size in the viewport: small next to the model (Blender's default is 1 m)."""
    pts = _points(scene)
    size = float(np.linalg.norm(pts.max(axis=0) - pts.min(axis=0))) if len(pts) else 1.0
    return max(0.02, min(1.0, size * 0.04))


def add_camera(scene, view: str = "ISO", lens: float = 50.0, name: str | None = None, points=None,
               margin: float = 1.06, blur: str = "NONE") -> bpy.types.Object:
    """A camera for a standard view, fitted to ``points`` (default: the visible model)."""
    label, direction = VIEWS.get(view, VIEWS["ISO"])
    cam_data = bpy.data.cameras.new(name or label)
    cam_data.lens = lens
    cam_data.display_size = display_size(scene)
    if view in ORTHO_VIEWS:
        cam_data.type = "ORTHO"
    ob = bpy.data.objects.new(name or label, cam_data)
    ob["fr_camera"] = True
    ob[PROP_BLUR] = blur if view not in ORTHO_VIEWS else "NONE"
    collection(scene).objects.link(ob)
    fit(ob, scene, direction, margin=margin, points=points)
    _see_far_enough(scene)
    scene.camera = ob
    return ob


def _see_far_enough(scene) -> None:
    """A new camera must see as far as the surroundings reach (the sea goes to the horizon)."""
    try:
        from . import surroundings
        surroundings.fix_clip(scene)
    except Exception as exc:                 # never stop adding a camera over this
        print("Fresing Render: camera clipping not set:", exc)


def selection_points(scene, *, brochure=False) -> np.ndarray | None:
    """Corners of the selected parts (a selected subassembly counts with all its parts), or None."""
    from . import logic
    selected = [ob for ob in scene.objects if ob.select_get() and ob.get(build.PROP_KIND) in build.MODEL_KINDS]
    if not selected:
        return None
    parts = {ob for ob in selected if ob.get(build.PROP_KIND) == "part"}
    if any(ob.get(build.PROP_KIND) == "assembly" for ob in selected):
        tree = logic.Tree(scene)
        for ob in selected:
            if ob.get(build.PROP_KIND) == "assembly":
                parts.update(d for d in logic.descendants(ob, tree) if d.get(build.PROP_KIND) == "part")
    pts = []
    for ob in parts:
        if brochure and not _brochure_part(ob):
            continue
        if ob.type != "MESH" or ob.data is None or not ob.visible_get():
            continue
        mw = np.array(ob.matrix_world)
        bb = np.array([list(c) + [1.0] for c in ob.bound_box])
        pts.append((mw @ bb.T).T[:, :3])
    return np.concatenate(pts) if pts else None


def prop_points(scene, *, people_only=False) -> np.ndarray:
    """Task 0362 (0440 row 9): box corners of the props for scale that are shown (Fit and a new camera count them)."""
    from . import surroundings
    pts = []
    for ob in surroundings.props(scene):
        if people_only and ob.get(surroundings.PROP_TAG) != "PERSON":
            continue
        if ob.type != "MESH" or ob.data is None or ob.hide_render or not ob.visible_get():
            continue
        mw = np.array(ob.matrix_world)
        bb = np.array([list(c) + [1.0] for c in ob.bound_box])
        pts.append((mw @ bb.T).T[:, :3])
    return np.concatenate(pts) if pts else np.zeros((0, 3))


def _brochure_part(ob):
    return not (ob.hide_render or is_surroundings(ob) or WORKSHOP_TAG in ob or "fr_wcrane_part" in ob)


def _inside_room(room, position):
    from ..core import workshop
    x, y, z = position
    return (room.level < z < room.level + room.under(room.uv(x, y)[1])
            and workshop._point_in(room.outline, x, y)
            and not any(workshop._point_in(hole, x, y) for hole in room.holes))


def _fit_people(cam, scene, direction, machine, people):
    """Expand only for people who could cross a frame edge. A distant bystander mustn't shrink the machine."""
    points = machine
    remaining = list(people)
    while True:
        fit(cam, scene, direction, points=points)
        bpy.context.view_layer.update()
        if not remaining:
            return points
        # A box wholly outside any one view plane cannot appear. Include all other boxes, then check again
        # because widening the picture can bring another person into it.
        inv = np.array(cam.matrix_world.inverted())
        frame = np.array(cam.data.view_frame(scene=scene))
        slopes = frame[:, :2] / -frame[:, 2:3]
        add, outside = [], []
        for box in remaining:
            local = box @ inv[:3, :3].T + inv[:3, 3]
            depth = -local[:, 2:3]
            if ((depth <= 0).all() or (local[:, :2] < depth * slopes.min(axis=0)).all(axis=0).any()
                    or (local[:, :2] > depth * slopes.max(axis=0)).all(axis=0).any()):
                outside.append(box)
            else:
                add.append(box)
        if not add:
            return points
        points = np.concatenate([points, *add])
        remaining = outside


def fit_brochure(cam, scene, preset):
    """Keep the subject in view from inside its hall, even when the runway spans the building."""
    from ..core import workshop
    from . import maker_workshop
    bpy.context.view_layer.update()
    machine = selection_points(scene, brochure=True)
    selected = machine is not None
    if not selected:
        parts = [ob for ob in machine_parts(scene) if _brochure_part(ob)]
        if not parts:
            return None, "Select a visible machine for the brochure picture.", False
        machine = _part_points(scene, parts)
    target = (machine.min(axis=0) + machine.max(axis=0)) / 2
    people = prop_points(scene, people_only=True).reshape(-1, 8, 3)
    ws = maker_workshop.get(scene)
    rooms = workshop.room_frames(ws).values() if ws else ()
    rooms = [room for room in rooms if _inside_room(room, target)]
    x, y, z = preset.direction
    # Keep the chosen view first. Try a wider lens, then lower views from the other sides.
    directions = [preset.direction, (x, y, .2), (-x, y, .2), (x, -y, .2), (-x, -y, .2),
                  (1, 0, .15), (-1, 0, .15), (0, -1, .15), (0, 1, .15)]
    cam.data.type = "PERSP"
    cam.data.shift_x = cam.data.shift_y = 0
    warning = ""
    for direction in directions:
        for lens in (preset.lens, 35, 24, 18):
            cam.data.lens = lens
            points = _fit_people(cam, scene, direction, machine, people)
            position = cam.matrix_world.translation
            warning = blocked_words(scene, [position], target)
            if warning:
                continue
            if rooms and not any(_inside_room(room, position) for room in rooms):
                warning = "The camera is outside the workshop. Bring it inside or select a smaller part."
                continue
            fitted = reach(cam, aspect_of(scene), points)
            if fitted <= 1:
                return fitted, "", selected
            warning = "The picture cuts off the subject. Move the camera back or select a smaller part."
    return None, warning, selected


def frame_points(scene, frame: str = "MODEL"):
    """(points, framed the selection?) for the Frame setting: the whole model (and the props shown, task 0362) or
    the selection."""
    if frame == "SELECTION":
        pts = selection_points(scene)
        if pts is not None:
            return pts, True
    pts, props = _points(scene), prop_points(scene)
    return (np.concatenate([pts, props]) if len(props) else pts), False


# ---------------------------------------------------------------------------
# task 0767 (0757 point 7): a useful name at once, renamed in the list, every place that names it follows
# ---------------------------------------------------------------------------

NAME_DASH = " \u2013 "              # "Camera 3 – Crane"
WHAT_MAX = 40                       # characters of what it looks at (Blender names stop at 63 bytes)


def _model_children(maps, ob) -> list:
    """The parts and sub-assemblies right below ``ob`` in the CAD structure (through the empties a joint inserts)."""
    out, todo = [], list(maps.children(ob))
    while todo:
        c = todo.pop()
        kind = c.get(build.PROP_KIND)
        if kind in build.MODEL_KINDS:
            out.append(c)
        elif kind in build.JOINT_KINDS:
            todo.extend(maps.children(c))
    return out


def unit_of(part) -> str:
    """The name of the unit of the model ``part`` belongs to: going down from its model's root along the part's own
    chain, the first sub-assembly that has a neighbour (a level that holds only one thing says nothing). The part's own
    name when it sits right at that level. '' for no part."""
    if part is None or part.get(build.PROP_KIND) not in build.MODEL_KINDS:
        return ""
    chain = [part]
    p = build.logical_parent(part)
    while p is not None:
        chain.append(p)
        if p.get(build.PROP_ROOT):
            break
        p = build.logical_parent(p)
    chain.reverse()                                  # the root (or the topmost) first, the part last
    from . import tree_maps
    maps = tree_maps.Maps()
    pick = part
    for k, node in enumerate(chain[:-1]):
        below = _model_children(maps, node)
        if len(below) > 1:
            pick = chain[k + 1]
            break
    return str(pick.get(build.PROP_NAME, pick.name)).strip()


# where to look for a name, as shares of the picture's half-width and half-height: the middle first
_MIDDLE = [(0.0, 0.0)] + [(x * r, y * r) for r in (0.15, 0.3)
                          for x, y in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1))]
SMALL = 0.03          # a part smaller than this share of the biggest one names no camera (a bolt)


def _size(ob) -> float:
    return Vector(ob.dimensions).length


def _names_of(part) -> list:
    """What ``part`` can be called, the biggest first: its unit of the model, the sub-assemblies below that, itself."""
    unit = unit_of(part)
    chain = []
    p = part
    while p is not None:
        chain.append(str(p.get(build.PROP_NAME, p.name)).strip())
        if chain[-1] == unit:
            break
        p = build.logical_parent(p)
    return chain[::-1] if chain[-1] == unit else [unit]


def looked_at(context, matrix=None, view=None) -> str:
    """What a camera placed by ``matrix`` looks at in its middle ('' for nothing). ``view`` = its ``tan`` (perspective)
    or ``half`` (orthographic) half-sizes and ``shift``. Task 0851a: not the biggest part and not what a camera is
    named after already – then the next smaller thing in the middle of the picture; nothing else there: the first."""
    from . import hover
    scene = context.scene
    if matrix is None:
        return ""
    m = Matrix(matrix)
    view = view or {"tan": (0.36, 0.2)}
    persp = "half" not in view
    hx, hy = view["tan" if persp else "half"]
    long = max(hx, hy)
    cx, cy = (v * 2 * long for v in view.get("shift", (0.0, 0.0)))
    turn = m.to_3x3().normalized()
    parts = machine_parts(scene)
    biggest = max(parts, key=_size, default=None)
    big_names = set()
    if biggest is not None and len(parts) > 1:
        big_names = {unit_of(biggest), str(biggest.get(build.PROP_NAME, biggest.name)).strip()}
    used = {c.name.split(NAME_DASH, 1)[1] for c in fr_cameras(scene) if NAME_DASH in c.name}
    first = ""
    try:
        deps = context.evaluated_depsgraph_get()
        for u, v in _MIDDLE:
            x, y = cx + u * hx, cy + v * hy
            if persp:
                origin, direction = m.translation.copy(), (turn @ Vector((x, y, -1.0))).normalized()
            else:
                direction = (turn @ Vector((0.0, 0.0, -1.0))).normalized()
                origin = m.translation + turn @ Vector((x, y, 0.0)) - direction * 1.0e4
            part = hover.cast(scene, deps, origin, direction)[0]
            if part is None or part.get(build.PROP_KIND) != "part":
                continue
            names = _names_of(part)
            first = first or names[0]
            if biggest is not None and _size(part) < SMALL * _size(biggest):
                continue
            for name in names:
                if name not in big_names and name not in used:
                    return name
    except Exception as exc:                          # never stop adding a camera over its name
        print("Fresing Render: no name from the view:", exc)
    return first


def new_name(scene, what: str = "") -> str:
    """Task 0767: "Camera 3 – Crane" – the next number no camera of the scene has yet, then what it looks at."""
    what = " ".join(str(what or "").split())
    if len(what) > WHAT_MAX:
        what = what[:WHAT_MAX - 1].rstrip() + "\u2026"
    names = [ob.name for ob in fr_cameras(scene)]
    taken = set(bpy.data.objects.keys())
    n = len(names) + 1
    while True:
        base = f"Camera {n}"
        name = base + NAME_DASH + what if what else base
        used = any(x == base or x.startswith(base + " ") for x in names)
        if not used and name not in taken:
            return name
        n += 1


def renamed(scene, old: str, new: str) -> int:
    """A camera was renamed from ``old`` to ``new``: the places that keep a camera by its name follow (saved scenes and
    animation steps keep the camera itself and follow by themselves). Returns how many places changed."""
    if not old or old == new:
        return 0
    n = 0
    for sc in bpy.data.scenes:
        s = getattr(sc, "fresing", None)
        if s is None:
            continue
        for job in getattr(s, "queue", ()):
            if job.camera == old:
                job.camera = new
                n += 1
        ins = getattr(s, "instructions", None)
        if ins is not None and ins.camera == old:
            ins.camera = new
            n += 1
        if s.anim_restore_camera == old:
            s.anim_restore_camera = new
            n += 1
    return n


def list_index(scene) -> int:
    """The row of the scene's camera in the camera list (the cameras' collection), -1 for none."""
    col = bpy.data.collections.get(COLLECTION)
    cam = getattr(scene, "camera", None)
    if col is None or cam is None:
        return -1
    for i, ob in enumerate(col.objects):
        if ob == cam:
            return i
    return -1


def look_through(context, ob) -> None:
    """``ob`` becomes the scene's camera and the 3D view looks through it (Use camera's work)."""
    scene = context.scene
    scene.camera = ob
    from . import animation
    animation.camera_picked(scene, ob)             # task 0852b: the film uses the camera he picks
    screen = getattr(context, "screen", None)
    area = next((a for a in screen.areas if a.type == "VIEW_3D"), None) if screen else None
    if area is not None:
        area.spaces.active.region_3d.view_perspective = "CAMERA"


def use_row(scene, index: int) -> None:
    """A click on a row of the camera list: that camera is used and looked through."""
    col = bpy.data.collections.get(COLLECTION)
    if col is None or not (0 <= index < len(col.objects)):
        return
    ob = col.objects[index]
    if ob.type != "CAMERA" or not ob.get("fr_camera"):
        return
    try:
        look_through(bpy.context, ob)
    except Exception:  # noqa: BLE001                     (no window: the scene's camera only)
        scene.camera = ob


def rename(scene, ob, name: str) -> str:
    """Renames camera ``ob`` to ``name`` (trimmed; another object of that name: refused) and makes the places that
    name it follow. Returns '' or why not."""
    name = " ".join(str(name).split())
    if ob is None or not name or name == ob.name:
        return ""
    if len(name.encode("utf-8")) > 63:
        return "That name is too long (63 letters at most)"
    other = bpy.data.objects.get(name)
    if other is not None and other is not ob:
        return f"There is already something called '{name}'"
    old = ob.name
    ob.name = name
    if ob.data is not None and ob.data.users == 1:
        ob.data.name = name
    renamed(scene, old, ob.name)
    return ""


def frame_in_view(scene, cam_ob, rv3d) -> tuple:
    """The part of a camera view that is the camera's picture (x0, y0, x1, y1 in the view's -1 … 1): the frame, cut
    off where it is zoomed in beyond the view's edges. The whole view when the frame is not in it at all."""
    whole = (-1.0, -1.0, 1.0, 1.0)
    to_view = rv3d.view_matrix @ cam_ob.matrix_world.normalized()
    xs, ys = [], []
    for corner in cam_ob.data.view_frame(scene=scene):
        p = rv3d.window_matrix @ (to_view @ corner).to_4d()
        if p.w <= 0:
            return whole
        xs.append(p.x / p.w)
        ys.append(p.y / p.w)
    x0, y0, x1, y1 = max(min(xs), -1.0), max(min(ys), -1.0), min(max(xs), 1.0), min(max(ys), 1.0)
    return (x0, y0, x1, y1) if x1 - x0 > 1e-3 and y1 - y0 > 1e-3 else whole


def add_from_view(context, name: str = "") -> bpy.types.Object | None:
    """A camera that keeps what the main 3D view shows (task 0851a), seen as Render this view sees it: the same eye,
    the picture's shape fitted round the view. Looking through a camera (also zoomed or panned): what of that camera's
    picture is on screen. No ``name``: "Camera 3 – <what it looks at>" (task 0767)."""
    from . import ops_render_view
    area, _region, r3d = ops_render_view.the_view(context)
    if r3d is None:
        return None
    space = area.spaces.active
    scene = context.scene
    rect = (-1.0, -1.0, 1.0, 1.0)
    if r3d.view_perspective == "CAMERA":
        seen = space.camera if (space.use_local_camera and space.camera) else scene.camera
        if seen is not None and seen.type == "CAMERA":
            context.view_layer.update()
            rect = frame_in_view(scene, seen, r3d)
    cam_data = bpy.data.cameras.new(name or "Camera")
    cam_data.display_size = display_size(scene)
    ob = bpy.data.objects.new(name or "Camera", cam_data)
    ob["fr_camera"] = True
    spec = ops_render_view.place_camera(ob, space, r3d, *ops_render_view.picture_size(scene), keep=True, rect=rect)
    if not name:
        ob.name = new_name(scene, looked_at(context, ob.matrix_world, spec))
        cam_data.name = ob.name
    collection(scene).objects.link(ob)
    scene.camera = ob
    return ob


def set_dof(ob: bpy.types.Object, scene, enabled: bool, fstop: float = 5.6) -> None:
    """Blur on ('A little') or off (the Blur button of before task 0017; kept for scripts)."""
    set_blur(ob, scene, "LITTLE" if enabled else "NONE")


# ---------------------------------------------------------------------------
# background blur and the sharp spot (task 0017)
# ---------------------------------------------------------------------------


def blur_level(ob) -> str:
    """NONE | LITTLE | STRONG. A camera from before task 0017 with its own f-stop counts as LITTLE."""
    if ob is None or ob.type != "CAMERA":
        return "NONE"
    level = ob.get(PROP_BLUR)
    if level in studio.BLUR:
        return level
    return "LITTLE" if ob.data.dof.use_dof else "NONE"


def can_blur(ob) -> bool:
    return ob is not None and ob.type == "CAMERA" and ob.data.type == "PERSP"


def focus_marker(ob):
    """The small marker of the camera's sharp spot (None: the middle of the machine is sharp)."""
    if ob is None or ob.type != "CAMERA":
        return None
    fo = ob.data.dof.focus_object
    return fo if fo is not None and fo.get(PROP_FOCUS) else None


def _forward(ob) -> Vector:
    return (ob.matrix_world.to_3x3() @ Vector((0.0, 0.0, -1.0))).normalized()


def _model_middle(scene) -> Vector:
    mn, mx = _bounds(scene)
    return Vector(((mn + mx) / 2).tolist())


def focus_distance(ob, scene) -> float:
    """Distance from the camera to the sharp spot along its view (the middle of the machine when
    no spot was picked): what Blender uses for the sharp plane."""
    bpy.context.view_layer.update()
    marker = focus_marker(ob)
    target = marker.matrix_world.translation if marker is not None else _model_middle(scene)
    d = (target - ob.matrix_world.translation).dot(_forward(ob))
    if d <= 0:                               # behind the camera: use the straight distance
        d = (target - ob.matrix_world.translation).length
    return max(0.001, float(d))


def update_blur(ob, scene) -> None:
    """Set the camera's sharp distance and f-stop from its blur level, lens and sharp spot.
    Call after the camera, its lens or its sharp spot changed (and before a render)."""
    if ob is None or ob.type != "CAMERA":
        return
    level = blur_level(ob)
    if PROP_BLUR not in ob:                  # a camera from before task 0017: keep its own f-stop
        return
    dof = ob.data.dof
    on = level != "NONE" and can_blur(ob)
    if dof.use_dof != on:
        dof.use_dof = on
    marker = focus_marker(ob)
    if marker is not None:
        try:
            marker.hide_set(not on)
        except RuntimeError:
            pass
    if not on:
        return
    dist = focus_distance(ob, scene)
    dof.focus_distance = dist                # also used by animations that start from this camera
    cam = ob.data
    sensor = cam.sensor_width if cam.sensor_fit != "VERTICAL" else cam.sensor_height
    dof.aperture_fstop = studio.blur_fstop(level, cam.lens, sensor, dist)


def set_blur(ob, scene, level: str) -> None:
    if ob is None or ob.type != "CAMERA":
        return
    ob[PROP_BLUR] = level if level in studio.BLUR else "NONE"
    update_blur(ob, scene)


def _after_move(ob, scene) -> None:
    if PROP_BLUR in ob:
        update_blur(ob, scene)


def _other_users(marker, ob) -> list:
    """Other cameras that use this marker (a camera copied with Shift+D shares it)."""
    return [o for o in bpy.data.objects if o is not ob and o.type == "CAMERA" and o.data is not None
            and o.data.dof.focus_object == marker]


def set_focus(ob, scene, part, point) -> bpy.types.Object:
    """Make ``point`` (a world position on ``part``) the sharp spot of camera ``ob``. In pictures the
    spot moves with the part (joints, poses); an animation keeps the distance its start camera has."""
    marker = focus_marker(ob)
    if marker is not None and _other_users(marker, ob):
        marker = None                        # shared with a copied camera: this camera gets its own
    if marker is None:
        marker = bpy.data.objects.new(f"{ob.name} – sharp spot", None)
        marker[PROP_FOCUS] = True
        marker["fr_helper"] = True
        marker.empty_display_type = "SPHERE"
        collection(scene).objects.link(marker)
        ob.data.dof.focus_object = marker
    marker.empty_display_size = display_size(scene) * 0.25
    marker.hide_select = True
    for con in list(marker.constraints):
        marker.constraints.remove(con)
    marker.matrix_world = Matrix.Translation(Vector(point))
    if part is not None:
        con = marker.constraints.new("CHILD_OF")
        con.name = "Follows the part"
        con.target = part
        con.inverse_matrix = part.matrix_world.inverted()
        marker[PROP_FOCUS_PART] = part.get("fr_name", part.name)
    if PROP_BLUR not in ob or blur_level(ob) == "NONE":
        ob[PROP_BLUR] = "LITTLE"             # picking a sharp spot means: blur the rest
    update_blur(ob, scene)
    return marker


def clear_focus(ob, scene) -> None:
    """Back to a sharp middle of the machine."""
    marker = focus_marker(ob)
    if marker is None:
        return
    ob.data.dof.focus_object = None
    if not _other_users(marker, ob):
        bpy.data.objects.remove(marker)
    update_blur(ob, scene)


def remove_camera(ob) -> None:
    """Delete a camera and the marker of its sharp spot."""
    marker = focus_marker(ob)
    others = _other_users(marker, ob) if marker is not None else []
    bpy.data.objects.remove(ob)
    if marker is not None and not others:
        bpy.data.objects.remove(marker)


def focus_label(ob) -> str:
    marker = focus_marker(ob)
    if marker is None:
        return "Middle of the machine"
    return marker.get(PROP_FOCUS_PART) or "Picked spot"


# ---------------------------------------------------------------------------
# turntable camera (task 0017)
# ---------------------------------------------------------------------------

TURNTABLE_CAMERA = "Turntable camera"


def _turned(points: np.ndarray, centre_xy, angle: float) -> np.ndarray:
    c, s = math.cos(angle), math.sin(angle)
    out = points.copy()
    x = points[:, 0] - centre_xy[0]
    y = points[:, 1] - centre_xy[1]
    out[:, 0] = centre_xy[0] + c * x - s * y
    out[:, 1] = centre_xy[1] + s * x + c * y
    return out


def fit_turntable(ob, scene, az_deg: float, el_deg: float, margin: float = 1.06, points=None) -> float:
    """Aim the camera at a point on the upright axis through the middle of the machine (the axis
    an Orbit step turns around) from azimuth ``az_deg`` and height ``el_deg``, as close as possible
    with the whole machine in the picture at every angle of the turn. Returns the distance."""
    from . import logic
    mn, mx = logic.update_bounds(scene)          # the centre the Orbit step turns around
    cxy = ((mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2)
    base = _points(scene) if points is None else np.asarray(points, dtype=float)
    pts = np.concatenate([_turned(base, cxy, math.radians(a)) for a in range(0, 360, 15)])
    az, el = math.radians(az_deg), math.radians(el_deg)
    d = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
    cam = ob.data
    cam.type = "PERSP"
    rx = scene.render.resolution_x * scene.render.pixel_aspect_x
    ry = scene.render.resolution_y * scene.render.pixel_aspect_y
    aspect = rx / max(1, ry)
    rot = (-d).to_track_quat("-Z", "Y")
    R = np.array(rot.to_matrix())
    fov_long = 2 * math.atan(cam.sensor_width / (2 * cam.lens))
    if aspect >= 1:
        tx = math.tan(fov_long / 2)
        ty = tx / aspect
    else:
        ty = math.tan(fov_long / 2)
        tx = ty * aspect
    tx /= margin
    ty /= margin
    aim = np.array([cxy[0], cxy[1], (mn[2] + mx[2]) / 2])
    dist = 1.0
    for _ in range(6):
        P = (pts - aim) @ R
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        dist = float(max(np.max(np.abs(x) / tx + z), np.max(np.abs(y) / ty + z), _nearest(pts)))
        depth = np.maximum(dist - z, 1e-6)
        v = y / depth
        dv = (v.max() + v.min()) / 2
        if abs(R[2, 1]) > 1e-3:                  # slide the aim point up or down the axis only
            aim = aim + np.array([0.0, 0.0, dv * dist / R[2, 1]])
    P = (pts - aim) @ R
    dist = float(max(np.max(np.abs(P[:, 0]) / tx + P[:, 2]), np.max(np.abs(P[:, 1]) / ty + P[:, 2]), _nearest(pts)))
    ob.location = Vector((aim + np.array(d) * dist).tolist())
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = rot
    cam.clip_start = max(0.001, dist * 0.002)
    cam.clip_end = max(cam.clip_end, 100.0, dist * 10)
    # the sharp plane: the middle of the turn (the same distance at every angle)
    level = blur_level(ob)
    on = level != "NONE"
    cam.dof.use_dof = on
    cam.dof.focus_object = None
    if on:
        cam.dof.focus_distance = dist
        cam.dof.aperture_fstop = studio.blur_fstop(level, cam.lens, cam.sensor_width, dist)
    return dist


def turntable_camera(scene, az_deg: float, el_deg: float, lens: float = 50.0, blur: str = "NONE",
                     margin: float = 1.06, tag: str = "fr_turntable", name: str = "") -> bpy.types.Object:
    """The camera of the turntable video (made once, aimed again every time). ``tag`` / ``name``: another app-made
    turning camera (task 0514: the e-mail clip's)."""
    ob = next((o for o in collection(scene).objects if o.get(tag) and o.type == "CAMERA"), None)
    if ob is None:
        data = bpy.data.cameras.new(name or TURNTABLE_CAMERA)
        ob = bpy.data.objects.new(name or TURNTABLE_CAMERA, data)
        ob["fr_camera"] = True
        ob[tag] = True
        collection(scene).objects.link(ob)
    ob.data.lens = lens
    ob.data.display_size = display_size(scene)
    ob[PROP_BLUR] = blur if blur in studio.BLUR else "NONE"
    fit_turntable(ob, scene, az_deg, el_deg, margin)
    _see_far_enough(scene)
    return ob


def fit_whole_model(ob, scene, frames=None, turn=None, margin: float = 1.06, direction=None) -> float:
    """Task 0514 (user tests V5; 0517 reuses it): fit camera ``ob`` to the WHOLE model – every visible part's box at
    each of ``frames`` (so a boom that swings up later stays in the picture), seen along the camera's own direction
    (or ``direction``), or turning round it (``turn`` = (azimuth, height) in degrees, as the turntable). Returns how
    far the corners reach in the picture afterwards (1.0 = on its edge; ``reach``)."""
    frames = [int(f) for f in (frames or ())]
    pts = points_over_frames(scene, frames) if frames else _points(scene)
    if turn is not None:
        fit_turntable(ob, scene, turn[0], turn[1], margin, points=pts)
    else:
        fit(ob, scene, direction, margin, points=pts)
    bpy.context.view_layer.update()
    if turn is not None:
        from . import logic
        mn, mx = logic.update_bounds(scene)
        cxy = ((mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2)
        pts = np.concatenate([_turned(pts, cxy, math.radians(a)) for a in range(0, 360, 15)])
    return reach(ob, aspect_of(scene), pts)


# ---------------------------------------------------------------------------
# task 0698 (0665 #9): a camera above the workshop's roof or inside a wall says so
# ---------------------------------------------------------------------------

def _surroundings_shell(ob) -> bool:
    """A workshop or house object a camera may sit behind: walls, roofs, floors, doors, a house's parts."""
    return bool(ob.get(WORKSHOP_TAG)) or is_surroundings(ob)


def has_shell(scene) -> bool:
    return any(_surroundings_shell(ob) for ob in scene.objects)


def camera_positions(scene, cam, frames) -> list:
    """Where ``cam`` is at each of ``frames`` (a built animation moves it); the frame shown is put back."""
    current = scene.frame_current
    out = []
    try:
        for f in frames:
            scene.frame_set(int(f))
            out.append(tuple(cam.matrix_world.translation))
    finally:
        scene.frame_set(current)
    return out


def orbit_positions(scene, cam, angle: float = 2 * math.pi, steps: int = 12) -> list:
    """Where ``cam`` goes on an Orbit step of ``angle`` round the upright axis through the model's middle."""
    from . import logic
    mn, mx = logic.cached_bounds(scene)
    c = np.array([(mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2])
    p = np.array(cam.matrix_world.translation)
    out = []
    for k in range(steps + 1):
        a = angle * k / steps
        q = _turned(p[None, :], c, a)[0]
        out.append(tuple(q))
    return out


def blocked(scene, positions, target=None) -> dict:
    """How many of ``positions`` see the machine's middle (``target``) through the workshop / house: {"roof": n,
    "wall": n, "of": len(positions)}. A ray from the camera to the middle that meets a roof (a face that lies flat,
    the camera above it) counts as "roof", any other face of the workshop as "wall" (inside or behind one)."""
    out = {"roof": 0, "wall": 0, "of": len(positions)}
    if not positions or not has_shell(scene):
        return out
    if target is None:
        pts = _points(scene)
        target = (pts.min(axis=0) + pts.max(axis=0)) / 2
    t = Vector(tuple(float(x) for x in target))
    deps = bpy.context.evaluated_depsgraph_get()
    for p in positions:
        o = Vector(tuple(float(x) for x in p))
        d = t - o
        dist = d.length
        if dist < 1e-6:
            continue
        hit, loc, normal, _i, ob, _m = scene.ray_cast(deps, o, d.normalized(), distance=dist)
        while hit and ob is not None and not _surroundings_shell(ob):
            if ob.get(build.PROP_KIND) in build.MODEL_KINDS:       # the machine itself comes first: it is seen
                hit = False
                break
            o2 = loc + d.normalized() * 1e-4                       # a prop or the floor: look on past it
            rest = (t - o2).length
            if rest < 1e-6:
                hit = False
                break
            hit, loc, normal, _i, ob, _m = scene.ray_cast(deps, o2, d.normalized(), distance=rest)
        if not hit or ob is None:
            continue
        if abs(normal.z) > 0.6 and o.z > loc.z:
            out["roof"] += 1
        else:
            out["wall"] += 1
    return out


def blocked_words(scene, positions, target=None) -> str:
    """'' when the camera sees the machine from every place; else one plain line of where it is."""
    b = blocked(scene, positions, target)
    n = b["roof"] + b["wall"]
    if not n:
        return ""
    where = "above the roof" if b["roof"] >= b["wall"] else "inside or behind a wall"
    part = "" if n == b["of"] else f" for {n} of {b['of']} moments"
    return (f"The camera is {where} of the workshop{part}: the picture shows the "
            f"{'roof' if where.startswith('above') else 'wall'}, not the machine – lower the camera or bring it "
            "closer, inside the workshop")


def frame_matrix_for_view(direction) -> Matrix:
    q = Vector(direction).normalized()
    return (-q).to_track_quat("-Z", "Y").to_matrix().to_4x4()


# ---------------------------------------------------------------------------------------------------------------
# task 0274: the picture's pixel angle for the finishes' far-away fade
# ---------------------------------------------------------------------------------------------------------------

def pixel_angle(scene) -> float:
    """The angle one pixel of the picture covers through the scene's camera (rad): the finishes fade a pattern whose
    period covers fewer than ~2 pixels (``core.finishes.shown``). An orthographic camera: its pixel size over the
    distance to the model's middle. No camera: the default (1920 px, 50 mm lens)."""
    from ..core import finishes as fin_core
    cam = scene.camera
    if cam is None or cam.type != "CAMERA":
        return fin_core.PIXEL_ANGLE
    cd = cam.data
    r = scene.render
    w = max(1.0, r.resolution_x * r.resolution_percentage / 100.0)
    h = max(1.0, r.resolution_y * r.resolution_percentage / 100.0)
    fit = cd.sensor_fit if cd.sensor_fit != "AUTO" else ("HORIZONTAL" if w >= h else "VERTICAL")
    px = w if fit == "HORIZONTAL" else h
    if cd.type == "ORTHO":
        try:
            dist = max((cam.matrix_world.translation - _model_middle(scene)).length, 1e-3)
        except Exception:
            dist = 10.0
        return float(cd.ortho_scale) / px / dist
    if cd.type != "PERSP":
        return fin_core.PIXEL_ANGLE
    sensor = cd.sensor_width if (cd.sensor_fit == "AUTO" or fit == "HORIZONTAL") else cd.sensor_height
    return fin_core.pixel_angle(int(px), cd.lens, sensor)


def update_pixel_angle(scene) -> bool:
    """Keep the scene's ``fr_pixel_angle`` (read by every finish material) at the camera's pixel angle. Set only when
    it changed by more than 1 % (a set redraws the materials). True when it was set."""
    from ..core import finishes as fin_core
    if scene is None:
        return False
    try:
        a = float(f"{pixel_angle(scene):.3g}")
    except Exception:
        return False
    old = scene.get(fin_core.PIXEL_PROP)
    if isinstance(old, (int, float)) and old > 0 and abs(old - a) <= 0.01 * a:
        return False
    try:
        scene[fin_core.PIXEL_PROP] = a
    except (AttributeError, TypeError, RuntimeError):     # a scene that cannot be written now (drawing, rendering)
        return False
    return True


@bpy.app.handlers.persistent
def _pixel_angle_handler(scene, *_args):
    try:
        update_pixel_angle(scene)
    except Exception:
        pass


@bpy.app.handlers.persistent
def _pixel_angle_on_load(*_args):
    for sc in bpy.data.scenes:
        _pixel_angle_handler(sc)


_PIXEL_HANDLERS = (("render_init", _pixel_angle_handler), ("depsgraph_update_post", _pixel_angle_handler),
                   ("load_post", _pixel_angle_on_load))


def register_pixel_angle() -> None:
    for name, fn in _PIXEL_HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        if fn not in lst:
            lst.append(fn)


def unregister_pixel_angle() -> None:
    for name, fn in _PIXEL_HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        while fn in lst:
            lst.remove(fn)
