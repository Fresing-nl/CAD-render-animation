"""One local, explicitly released snapshot of the active film. No persistent permission."""
import base64
import os
from pathlib import Path
import tempfile
import uuid

import bpy

from ..core import helper_tools as H, review_ai as A, review_notes as N, review_remarks, review_store
from ..core.quick_look import png_bytes
from . import ai_level, animation, build, cameras, film_check, film_walk, helper, joints, quick_look
from . import review_notes as notes, review_remarks as scan, review_things, review_try, world_ai

CURRENT = {}


def available(scene):
    return bool(scene and not os.getenv("FRESING_DISABLE_FILM_AI") and not notes.locked(scene)
                and ai_level.of_project() in (H.TEXT, H.PICTURES))


def check(scene, pictures=False):
    if not available(scene) or scene != bpy.context.scene or not review_things.may_write():
        raise H.Refused("Film AI is unavailable here")
    if pictures and (ai_level.of_project() != H.PICTURES or
                     scene.fresing.world_hide_model and world_ai.available(scene)):
        raise H.Refused("Check the AI level and Hide my model before including pictures")
    if not bpy.data.filepath or not animation.active(scene):
        raise H.Refused("Save the project and choose an animation first")
    if review_try.blocked(scene):
        raise H.Refused(review_try.blocked(scene))
    return animation.active(scene)


def identity(scene, a):
    return helper._OPENED[0], bpy.data.filepath, scene.session_uid, a.name, a.as_pointer()


def signature(scene, a):
    return (film_check.steps_key(scene, a), tuple((ob.session_uid, ob.name) for ob in cameras.fr_cameras(scene)),
            tuple((ob.session_uid, ob.get(build.PROP_UID), ob.get(build.PROP_NAME)) for ob in build.iter_parts(scene)))


def current(scene):
    a = check(scene, bool(CURRENT.get("pictures")))
    if CURRENT.get("identity") != identity(scene, a) or CURRENT["signature"] != signature(scene, a):
        raise H.Refused("The film changed. Prepare another question")
    return CURRENT


def stills(scene, a, frames):
    job = quick_look.Job(bpy.context, a)
    size = quick_look.size_of(a)
    size = tuple(max(1, round(512 * n / max(size))) for n in size)
    before = scene.frame_current, scene.frame_subframe, scene.camera
    out = {}
    try:
        for frame in frames:
            scene.frame_set(frame)
            out[frame] = png_bytes(job._draw(size, "SOLID"))
    finally:
        scene.frame_set(before[0], subframe=before[1])
        scene.camera = before[2]
        if job._off is not None:
            job._off.free()
    return out


def sample(scene, a, windows, existing, last):
    from . import ui_review_remarks
    if not film_check.is_current(scene, a.name) or not scene.camera or not animation.shows_film_camera(scene, a):
        raise H.Refused("Build the film, pause and select its camera first")
    length = animation.length_seconds(a)
    report = review_remarks.Report(ui_review_remarks._limits())
    cuts = scan._steps(scene, a, report, length, "")
    scan._clashes(scene, a, report)
    for _ in scan._pictures(scene, a, report, length, cuts, "", []):
        pass
    cuts.update(m.frame for m in scene.timeline_markers if m.camera)
    def frame(t):
        return animation.frame_of(a, t)
    spans = [(frame(w.start), frame(w.end)) for w in windows]
    spans.extend((frame(m.t0), frame(m.t1)) for m in film_walk.walk(scene, a))
    odd = [frame(r.start) for r in report.top([])]
    odd.extend(frame(n["start"]) for n in existing if n["state"] in N.OPEN)
    return A.frames(last, cuts, spans, odd)


def prepare(scene, pictures=False):
    CURRENT.clear()
    a = check(scene, pictures)
    s = scene.fresing
    existing = scan._existing(scene, a)
    windows, active = notes._windows(scene, a)
    last = animation.frame_of(a, animation.length_seconds(a))
    frames = sample(scene, a, windows, existing, last) if pictures else []
    if len(frames) > 160:
        raise H.Refused("Over 160 stills. Choose a shorter animation or ask with text only")
    targets = {"film": dict(name=a.name)}
    for i, cam in enumerate(cameras.fr_cameras(scene), 1):
        targets[f"camera{i}"] = dict(name=cam.name)
    for w, (i, b, _) in zip(windows, active):
        fixes = []
        if b.length_rule == "OWN" and b.duration > 0 and w.end > w.start:
            fixes.extend(("longer", "slower"))
        if b.start_rule == "AT":
            fixes.append("later")
        if b.kind == "CAMERA" and b.camera_mode == "CUT" and b.camera:
            fixes.append("camera")
        row = dict(name=w.name, kind=b.kind, start=w.start, end=w.end, joint=b.joint, fixes=fixes)
        if b.kind == "CAMERA":
            row.update(mode=b.camera_mode, camera=b.camera.name if b.camera else "")
        if b.kind == "JOINT" and (j := s.joints.get(b.joint)):
            row.update(target=joints.to_display(j.kind, w.target), unit=joints.unit_label(j.kind), easing=b.easing)
        targets[f"step{i+1}"] = row
    for i, j in enumerate(s.joints, 1):
        targets[f"joint{i}"] = dict(name=j.name, kind=j.kind, unit=joints.unit_label(j.kind),
                                   limits=[joints.to_display(j.kind, n) for n in joints.limits(j)] if j.use_limits else [])
    for i, row in enumerate(helper._read_parts(scene)["rows"].values(), 1):
        if row["kind"] == "part" and row["copies"] == 1:
            targets[f"part{i}"] = dict(name=row["name"], fixes=["hide"])
    opened = {f"note{i}": n for i, n in enumerate(existing, 1) if n["state"] in N.OPEN}
    data = dict(request=uuid.uuid4().hex, instructions=A.ASK, film=a.name, fps=animation.fps_of(a), last=last,
                scenes=[dict(name=x.name, camera=x.camera.name if x.camera else "") for x in s.shots],
                captions=a.fin_captions, title=a.fin_title if a.fin_title_on else "", things=targets,
                notes={k: dict(seconds=n["start"], text=n["text"]) for k, n in opened.items()},
                frames=frames, view="Solid camera stills" if frames else "Text only")
    raw = A.encode(data)
    if len(raw) > 1_000_000:
        raise H.Refused("The film description exceeds 1 MB. Choose a smaller example")
    images = stills(scene, a, frames) if frames else {}
    CURRENT.update(identity=identity(scene, a), signature=signature(scene, a), data=data, raw=raw, pictures=images,
                   notes={k: n["id"] for k, n in opened.items()}, linked=False, folder="")
    return CURRENT


def folder(scene, directory):
    q = current(scene)
    root = Path(tempfile.mkdtemp(prefix="Film-", dir=directory))
    (root / "film.json").write_bytes(q["raw"])
    for frame, png in q["pictures"].items():
        (root / f"frame_{frame:04d}.png").write_bytes(png)
    q["folder"] = str(root)
    return root
