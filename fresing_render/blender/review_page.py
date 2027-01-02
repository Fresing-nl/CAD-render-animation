"""1040f · film review by file, on top of the local 0776 review store."""
from collections import Counter

from ..core import review_intake as intake
from ..core import review_store as S
from ..core.words import plural
from . import animation, build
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
    steps = [(w.id, b.kind, w.start, w.end, w.joint, w.target) for w, (_, b, _) in zip(windows, on)]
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

    def make(row):
        t0, t1 = row["t0"], row["t1"]
        part = names.get(row.get("part"))
        at, links = notes._make(scene, t0, t1, part)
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
