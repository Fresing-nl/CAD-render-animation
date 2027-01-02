"""1040f · film review by file, on top of the local 0776 review store."""
from collections import Counter

from ..core import review_intake as intake
from ..core import review_store as S
from ..core.words import plural
from . import animation, build, film_check
from . import review_notes as notes
from . import review_things as R


def _active(scene):
    if notes.locked(scene):
        raise S.Refused("Film notes are private in Client view")
    a = animation.active(scene)
    if a is None:
        raise S.Refused("Select the animation for this film first")
    return a


def film_stamp(scene):
    a = _active(scene)
    windows, on = notes._windows(scene, a, give=True)
    steps = [(w.id, b.kind, w.start, w.end, w.joint, w.target, b.easing,
              b.from_angle, b.from_dist, b.from_stroke, b.from_height, b.speed_rpm)
             for w, (_, b, _) in zip(windows, on)]
    return intake.digest([R.link_to(scene, "animation", a)["id"], animation.fps_of(a),
                          animation.length_seconds(a), steps])


def parts(scene):
    """Ambiguous names are never resolved by choosing the first copy."""
    result = {}
    for ob in build.iter_parts(scene):
        name = S.clean(ob.get(R.PART_NAME) or ob.name, 200)
        if name:
            result[name] = ob if name not in result else None
    return result


def _pointed_part(scene, a, t, arrow):
    """Propose the first local part under a page arrow on a built film."""
    import bpy
    from mathutils import Vector
    from . import hover, quick_look
    from ..core import review_things

    scene.frame_set(animation.frame_of(a, t))
    dg = bpy.context.evaluated_depsgraph_get()
    if not scene.camera:
        return None
    cam = scene.camera.evaluated_get(dg)
    if cam.data.type not in ("PERSP", "ORTHO"):
        return None
    w, h = quick_look.size_of(a)
    inverse = cam.calc_matrix_camera(dg, x=w, y=h).inverted_safe()
    x, y = 2 * arrow[2] - 1, 1 - 2 * arrow[3]

    def unproject(z):
        p = inverse @ Vector((x, y, z, 1))
        return cam.matrix_world.normalized() @ (p.xyz / p.w)

    origin = unproject(-1)
    hit, _, _, _, ob, _ = hover.ray(scene, dg, origin, (unproject(0) - origin).normalized())
    if hit and ob and ob.get(build.PROP_KIND) in review_things.PART_KINDS and ob.name in scene.objects:
        return ob
    return None


def take(scene, data):
    a = _active(scene)
    film, rows, refused = intake.read(data)
    store = notes._writer(scene)
    folder = intake.directory(store)
    stamp = film_stamp(scene)
    sid = notes.scene_key(scene, True)
    names = parts(scene) if any(row.get("part") for _, row in rows) else {}
    length = animation.length_seconds(a)
    results = Counter()
    saved = scene.frame_current, scene.frame_subframe
    built = film == stamp and film_check.is_current(scene, a.name)
    hits, anchors = {}, {}

    def make(row):
        t0, t1 = row["t0"], row["t1"]
        part = names.get(row.get("part"))
        if built and "arrow" in row and not row.get("part") and t0 <= length:
            point = (animation.frame_of(a, t0), *row["arrow"][2:])
            if point not in hits:
                hits[point] = _pointed_part(scene, a, t0, row["arrow"])
            part = hits[point]
        moment = (t0, t1, part)
        if moment not in anchors:
            anchors[moment] = notes._make(scene, t0, t1, part, from_page=True)
        at, links = anchors[moment]
        body = dict(scene=sid, scene_name=scene.name, at=at, links=links, page_film=film,
                    original_seconds=film != stamp, dated="when" in row)
        if "arrow" in row:
            body["arrow"] = row["arrow"]
        if row.get("part") and part is None:
            body["missing_part"] = row["part"]
        return body

    try:
        for key, row in rows:
            results[intake.put(folder, key, row, make)] += 1
    finally:
        if (scene.frame_current, scene.frame_subframe) != saved:
            scene.frame_set(saved[0], subframe=saved[1])
        notes.invalidate()
    summary = [f"{plural(n, 'note')} {what}" for what, n in results.items()]
    summary.extend(f"{n} left out ({why})" for why, n in refused.items())
    if not film:
        summary.append("unknown film, check the times")
    elif stamp != film:
        summary.append("film changed or older, kept the original seconds")
    if any(row["t1"] > length for _, row in rows):
        summary.append("check notes after the film’s end")
    return ", ".join(summary) + "."


def answers(scene, note_id):
    if notes.locked(scene):
        raise S.Refused("Film notes are private in Client view")
    return intake.replies(notes.read(scene), note_id)


def export(scene, source, width, include_parts=False):
    """Only newly encoded video goes out. Audio, file tags and other streams stay here."""
    import os
    import tempfile

    from ..core import picture_file, review_page, video_file
    from . import compat, review_try, screens

    a = _active(scene)
    why = compat.blocked(scene) or review_try.blocked(scene)
    if why:
        raise S.Refused(why)
    if not R.id_of("animation", a) or any(not w.id for w in notes._windows(scene, a)[0]):
        raise S.Refused("Save this film before making a page so the notes can find it again")
    if not source.lower().endswith(".mp4") or not os.path.isfile(source):
        raise S.Refused("Choose the full MP4 of the selected animation")
    fps, frames, sw, sh = screens.video_info(source)
    if min(fps, frames, sw, sh) <= 0 or width not in (640, 960, 1280, 1920):
        raise S.Refused("Check the MP4 and page size")
    if abs(frames / fps - animation.length_seconds(a)) > 1.5 / fps:
        raise S.Refused("The length differs. Choose the whole film without extra title or end frames.")
    stamp = film_stamp(scene)
    width = min(width, sw - sw % 2)
    height = max(2, round(sh * width / sw / 2) * 2)
    labels = sorted(name for name, ob in parts(scene).items() if ob is not None) if include_parts else []
    with tempfile.TemporaryDirectory() as work:
        mp4 = screens.lighter_copy(source, os.path.join(work, "film.mp4"), width)
        video_file.check(mp4, frames, fps, (width, height), sound=False)
        html = os.path.join(work, "review.html")
        with open(html, "wb") as out, open(mp4, "rb") as movie:
            review_page.write(out, movie, stamp, labels)
        return picture_file.put(html, os.path.join(os.path.dirname(source), "film-review.html"), move=True)
