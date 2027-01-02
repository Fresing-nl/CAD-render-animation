"""Short clip for e-mail (task 0514, user tests V5): one button makes a 5 s video small enough to send.

It makes (or makes again) three ordinary things the user can also see and change:
* the animation "E-mail clip" (6 Animation): either the model turning once round in 5 s, or a copy of the user's film
  of which only the first 5 s are rendered (a piece that keeps its title and end card);
* the camera "E-mail clip camera", fitted to the WHOLE model with ``cameras.fit_whole_model`` – over the turn, or over
  the clip's frames, so a boom that swings up stays in the picture (a film whose own camera steps move the camera within
  the 5 s keeps its camera);
* the saved scene "E-mail clip": the look the clip starts from, seen from that camera.
Size 960 x 540, a fixed bit rate (the MB can be said before), the brand kit's title card, end card and logo. The queue
renders it like any animation. Numbers and words: ``core/email_clip.py``."""

from __future__ import annotations

import math

import bpy

from ..core import email_clip as EC
from ..core import presets, studio
from . import animation, cameras, logic, states, steps

CAMERA = "E-mail clip camera"


def find(scene):
    return next((a for a in scene.fresing.animations if a.get(EC.TAG)), None)


def pending(scene):
    a = find(scene)
    return a is not None and any(j.animation == a.name and j.status in ("WAITING", "RUNNING")
                                 for j in scene.fresing.queue)


def film_of(scene):
    """The film "Start of my film" takes: the animation selected in 6 Animation (not the clip itself), else the first
    one with steps. None when there is none."""
    a = animation.active(scene)
    if a is not None and not a.get(EC.TAG) and len(a.blocks):
        return a
    return next((x for x in scene.fresing.animations if not x.get(EC.TAG) and len(x.blocks)), None)


def project_name(scene) -> str:
    from . import video                    # task 0698: the project's name, else the machine's name made readable
    return video.project_title(scene) or "Fresing Render"


def _copy(src, dst, skip=()) -> None:
    """Every plain setting of ``src`` into ``dst`` (as Duplicate step copies a step); lists are left alone."""
    for key, p in src.bl_rna.properties.items():
        if key in ("rna_type", "name") or key in skip or p.type == "COLLECTION":
            continue
        if p.type == "POINTER" and not isinstance(getattr(src, key), (bpy.types.ID, type(None))):
            _copy(getattr(src, key), getattr(dst, key))
            continue
        try:
            setattr(dst, key, getattr(src, key))
        except (AttributeError, TypeError, ValueError):
            pass
    for key in src.keys():                         # the stored values once more, past what an update changed
        if key == "name":
            continue
        v = src[key]
        if hasattr(v, "to_list"):
            v = v.to_list()
        if isinstance(v, (int, float, str, list, bpy.types.ID)):
            try:
                dst[key] = v
            except (TypeError, ValueError, KeyError):
                pass


def _copy_list(src, dst, skip=()) -> None:
    dst.clear()
    for item in src:
        new = dst.add()
        _copy(item, new, skip)
        if "name" in item.bl_rna.properties:
            try:
                new.name = item.name
            except (AttributeError, TypeError):
                pass
        for k in item.keys():                      # the app's own tags on a step (fr_turntable …)
            if k.startswith("fr_") and k not in item.bl_rna.properties:
                new[k] = item[k]


def _camera(scene):
    ob = next((o for o in cameras.collection(scene).objects if o.get(EC.TAG) and o.type == "CAMERA"), None)
    if ob is None:
        ob = bpy.data.objects.new(CAMERA, bpy.data.cameras.new(CAMERA))
        ob["fr_camera"] = True
        ob[EC.TAG] = True
        cameras.collection(scene).objects.link(ob)
    ob.data.display_size = cameras.display_size(scene)
    return ob


def _title(scene, film):
    return (film.fin_title.strip() if film is not None else "") or project_name(scene)


def card_lines(scene, mode=EC.TURN, clip=None):
    """Before making the clip, or from the editable animation while it waits."""
    film = film_of(scene) if mode == EC.FILM else None
    if clip is None:
        title = _title(scene, film)
        subtitle = film.fin_subtitle if film is not None else ""
        contact = scene.fresing.brand_contact
    else:
        title = _title(scene, clip) if clip.fin_title_on else ""
        subtitle = clip.fin_subtitle if clip.fin_title_on else ""
        contact = scene.fresing.brand_contact if clip.fin_end_on else ""
    filename = bpy.path.display_name_from_filepath(bpy.data.filepath) if bpy.data.filepath else ""
    source = " (project file name)" if filename and title == filename else ""
    lines = [f"Title{source}: {title or '(none)'}"]
    if subtitle:
        lines.append(f"Subtitle: {subtitle}")
    lines.append(f"Contact: {contact if contact.strip() else '(none)'}")
    return lines


def _brand(scene, a, film=None) -> None:
    """The brand kit's title card, end card and logo on the clip (the film's own texts when it has them)."""
    from . import video
    s = scene.fresing
    has_logo = bool(video._logo_path(s))
    a.fin_title_on = True
    a.fin_title = _title(scene, film)
    a.fin_subtitle = film.fin_subtitle if film is not None else ""
    a.fin_title_seconds = EC.TITLE_SECONDS
    a.fin_end_on = has_logo or bool(s.brand_contact.strip())
    a.fin_end_seconds = EC.END_SECONDS
    if has_logo and a.fin_logo == "NONE":
        a.fin_logo = "BR"
    a.fin_captions = False if film is None else film.fin_captions
    a.fin_lift = True if film is None else film.fin_lift


def _shot(scene, cam, film=None):
    """The saved scene "E-mail clip": the film's start scene (or the look now) seen from ``cam``."""
    s = scene.fresing
    keep = s.shots_index
    shot = next((x for x in s.shots if x.get(EC.TAG)), None)
    src = s.shots.get(film.start_shot) if film is not None and film.start_shot else None
    if src is not None and src != shot:
        if shot is None:
            shot = s.shots.add()
            shot.name = states.unique_shot_name(scene, EC.NAME)
            src = s.shots[film.start_shot]     # task 0809: add() may move the list, both are taken again
        _copy(src, shot)
        for sub in ("own_scheme", "own_pose", "own_visibility"):
            for key, p in getattr(src, sub).bl_rna.properties.items():
                if p.type == "COLLECTION":
                    _copy_list(getattr(getattr(src, sub), key), getattr(getattr(shot, sub), key))
        shot.camera = cam
    else:
        shot = states.save_shot(scene, shot.name if shot is not None else states.unique_shot_name(scene, EC.NAME),
                                camera=cam)
    shot[EC.TAG] = True
    s.shots_index = keep if keep < len(s.shots) else s.shots_index
    return shot


SIZE_KEY = "fr_email_res"        # task 0698 (0663 #7): on the scene – the clip's size the user took ("mail" = 480 x 270)


def size_of(scene) -> str:
    """The clip's size: 960 x 540 (``EC.RESOLUTION``), or 480 x 270 once "Half size" was taken on a slow PC."""
    v = scene.get(SIZE_KEY, "")
    return v if v in (EC.RESOLUTION, EC.SMALL) else EC.RESOLUTION


def set_size(scene, res: str) -> None:
    scene[SIZE_KEY] = res if res in (EC.RESOLUTION, EC.SMALL) else EC.RESOLUTION


def size_words(scene) -> str:
    """"960 × 540" / "480 × 270"."""
    size = presets.compute("presentation", size_of(scene), "auto", 300, 0.0, 1920, 1080)
    return f"{size.width} × {size.height}"


LOCKED_FILM = ("In the Client view the clip turns round the model – the start of the film needs the full app")


def make(scene, mode: str, keep_build: bool = False) -> dict:
    """Make or update the clip. ``mode``: TURN (the model turns once round) or FILM (the first 5 s of the film).
    Returns {"animation", "camera", "fitted" (how far the model reaches in the picture, 1 = its edge; None when the
    film's own camera moves), "seconds" (the whole clip), "megabytes", "film"}. Raises RuntimeError in plain words.
    ``keep_build`` (the Client view, task 0551e): the film's Build stays as it is – only the clip's own animation,
    camera and saved scene are made, the model is fitted as it stands; the start of the film needs the Build taken
    off and is refused."""
    s = scene.fresing
    if s.model_count <= 0 and mode != EC.FILM:
        raise RuntimeError("Import a model first")
    if keep_build and mode == EC.FILM:
        raise RuntimeError(LOCKED_FILM)
    film = film_of(scene) if mode == EC.FILM else None
    if mode == EC.FILM and film is None:
        raise RuntimeError("There is no film yet: make one in 6 Animation, or choose Turn round the model")
    if animation.has_keys(scene) and not keep_build:     # a built animation: back to the model as it was
        animation.clear_keys(scene)
    a = find(scene)
    if a is None:
        a = s.animations.add()
        a.name = animation.unique_name(scene, EC.NAME)
        a[EC.TAG] = True
        if film is not None:
            film = film_of(scene)  # animations.add() can move the source too
    src = scene.camera if scene.camera is not None and scene.camera.type == "CAMERA" else None
    cam = _camera(scene)
    if film is not None:
        _copy(film, a, skip=("piece_on", "piece_from", "piece_to", "out_resolution", "video", "start_shot"))
        _copy_list(film.blocks, a.blocks)
        from . import camera_path
        for b_src, b in zip(film.blocks, a.blocks):
            if b.kind == "CAMERA" and b.camera_mode == "PATH":
                camera_path.copy_path(scene, b_src, b)
        _copy_list(film.cards, a.cards)
    else:
        a.blocks.clear()
        a.cards.clear()
        a.tail = 0.0
        a.quality = s.turntable_quality
        a.music_on = False
    a.out_resolution = size_of(scene)
    a.video = "MP4"
    _brand(scene, a, film)

    # the camera, fitted to the whole model
    fitted = None
    size = presets.compute(a.out_format, a.out_resolution, "auto", 300, 0.0, 1920, 1080)
    r = scene.render
    old = (r.resolution_x, r.resolution_y)
    r.resolution_x, r.resolution_y = size.width, size.height
    r.pixel_aspect_x = r.pixel_aspect_y = 1.0
    try:
        cam.data.lens = src.data.lens if src is not None and src.data.type == "PERSP" else 50.0
        if film is None:
            mn, mx = logic.update_bounds(scene)
            az = -45.0                                  # front right, or where the camera looks from
            if src is not None:
                p = src.matrix_world.translation
                dx, dy = p.x - (mn[0] + mx[0]) / 2, p.y - (mn[1] + mx[1]) / 2
                if math.hypot(dx, dy) > 1e-6:
                    az = math.degrees(math.atan2(dy, dx))
            el = studio.TURNTABLE_HEIGHTS.get(s.turntable_height, studio.TURNTABLE_HEIGHTS["MIDDLE"])
            fitted = cameras.fit_whole_model(cam, scene, turn=(az, el))
        else:
            moves = EC.camera_moves([("CAMERA" if steps.camera_mode(b) else b.kind, b.enabled, b.start)
                                      for b in film.blocks])
            if moves:
                cam = None                              # the film's own camera: its steps move it
            else:
                info = animation.bake(scene, a)
                last = min(info["frames"], animation.frame_of(a, EC.SECONDS))
                frames = sorted(set(list(range(1, last + 1, max(1, last // 12))) + [last]))
                direction = None
                if src is not None:
                    from mathutils import Vector
                    direction = src.matrix_world.to_quaternion() @ Vector((0.0, 0.0, 1.0))
                fitted = cameras.fit_whole_model(cam, scene, frames=frames, direction=direction)
                animation.clear_keys(scene)
    finally:
        r.resolution_x, r.resolution_y = old
    shot = _shot(scene, cam if cam is not None else (film_shot_camera(scene, film) or src), film)
    a.start_shot = shot.name
    if film is None:
        fps = int(a.fps)
        _frames, duration, angle = studio.turntable_timing(EC.SECONDS, fps)
        b = a.blocks.add()
        b.name = "Once round the model"
        b.kind = "CAMERA"
        b.camera_mode = "ORBIT"
        b.orbit_angle = math.radians(angle)
        b.start = 0.0
        b.duration = duration
        b.easing = "LINEAR"
        a.piece_on = False
    else:
        cut = EC.piece(animation.length_seconds(a))
        a.piece_on = cut is not None
        if cut is not None:
            a.piece_from, a.piece_to = cut
    total = EC.total_seconds(a.fin_title_on, a.fin_end_on,
                             min(EC.SECONDS, animation.length_seconds(a)))
    return {"animation": a, "camera": cam, "fitted": fitted, "seconds": total, "megabytes": EC.megabytes(total),
            "film": film.name if film is not None else ""}


def film_shot_camera(scene, film):
    shot = scene.fresing.shots.get(film.start_shot) if film is not None and film.start_shot else None
    return shot.camera if shot is not None else None


def summary(info: dict) -> str:
    """What the button says when the clip is in the queue."""
    what = f"the first {EC.SECONDS:.0f} s of {info['film']}" if info["film"] else "the model turning once round"
    text = f"E-mail clip in 7 Render queue: {what}, {info['seconds']:.1f} s, {EC.size_words(info['seconds'])}"
    if info["fitted"] is None and info["film"]:
        text += ". Your film's own camera is used (its steps move it)"
    return text
