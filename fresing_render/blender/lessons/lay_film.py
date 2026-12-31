"""The lesson "A lay as a client film" (task 0772): the lay line of the lesson "Lay vessel" turned into a film a client
can be sent – a lead motion that pays the cable out, its step in a new animation, a camera on the whole lay and then a
glide to the touch-down, the tensioner opening, captions and a label, the Fresing logo, the film built and queued as a
Draft video, and the 3D page with the Film.

``arrange`` runs the lay lesson's own steps first (up to its queued picture), so this lesson starts on the finished
lay. Each step's ``do`` is the button's own call, or what the button's clicks end in. The test tour's set "lay_film"
(``tour_sets/lay_film.py``) runs these steps.
"""

from __future__ import annotations

import os
from functools import lru_cache

import bpy

from ..lesson import LESSONS, Lesson, Step, import_model, lesson, run
from . import lay as L

SET = "lay_film"
LEAD = "Pay out"
ANIM = "Client film"
SECONDS = 10.0
PAY = 2.0                      # m of cable the lead motion pays out
MOVE_AT, MOVE_S = 4.0, 4.0     # the camera glides to the touch-down
OPEN_AT, OPEN_S = 2.0, 1.5     # the tensioner opens, while the whole lay is still in view
CAPTION = "The cable pays out into the sea"
LABEL = "Stern chute"


def arrange(scene) -> None:
    """The lay lesson's steps up to its queued picture (the lay built, its two cameras), once."""
    if scene.fresing.model_count == 0 or L.lay_step(scene) is not None and scene.fresing.anim_baked == L.ANIM:
        return
    les = LESSONS["lay"]
    run(scene, "lay", until=next(i for i, st in enumerate(les.steps) if st.function == "queue.still"))


def _import(scene):
    if scene.fresing.model_count == 0:
        import_model("lay")(scene)
    arrange(scene)


def _ready(scene) -> bool:
    return scene.fresing.model_count > 0 and L.lay_step(scene) is not None and L.WHOLE in scene.objects


# ---------------------------------------------------------------------------------------------------------------------
# the lead motion and the animation
# ---------------------------------------------------------------------------------------------------------------------

def _speed_joint(scene) -> str:
    it = L.cable(scene)
    return it.joint if it is not None else ""


def lead(scene):
    s = scene.fresing
    j = _speed_joint(scene)
    return next((lm for lm in s.lead_motions if any(r.joint == j and r.v1 - r.v0 > 0.5 for r in lm.rows)), None)


def _lead(scene):
    """Lead motions ▾ > New lead motion, Add joint: the cable's speed joint, its end value 2 m."""
    from .. import joints, lead_motions
    if lead(scene) is not None:
        return
    lm = lead_motions.add(scene, LEAD)
    lm.seconds = SECONDS
    r = lead_motions.add_row(scene, lm, _speed_joint(scene))
    r.v1 = joints.get_value(joints.find(scene, r.joint)) + PAY


def _lead_why(scene) -> str:
    return "" if lead(scene) is not None else f"give the lead motion the joint '{_speed_joint(scene)}' and {PAY * 1000:g} mm more at 100 % than at 0 %"


def anim(scene):
    """The film's animation: "Client film", else the one that holds the lead motion's step (a name of the user's own)."""
    s = scene.fresing
    a = s.animations.get(ANIM)
    if a is None:
        lm = lead(scene)
        a = next((x for x in s.animations if lm is not None
                  and any(b.kind == "LEAD" and b.lead == lm.name for b in x.blocks)), None)
    return a


def _blocks(scene):
    a = anim(scene)
    return list(a.blocks) if a is not None else []


def lead_step(scene):
    lm = lead(scene)
    return next((b for b in _blocks(scene) if lm is not None and b.kind == "LEAD" and b.lead == lm.name), None)


def _pick(scene, a) -> None:
    scene.fresing.animations_index = list(scene.fresing.animations).index(a)


def _film(scene):
    """6 Animation: a new animation "Client film", then the lead motion's Add to animation."""
    s = scene.fresing
    if anim(scene) is None:
        res = bpy.ops.fresing.anim_add()
        if res != {"FINISHED"}:
            raise RuntimeError(f"New animation returned {res}")
        s.animations[s.animations_index].name = ANIM
    a = anim(scene)
    a.tail, a.fps = 0.0, "25"
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"
    _pick(scene, a)
    if lead_step(scene) is None:
        res = bpy.ops.fresing.lead_add_step(index=list(s.lead_motions).index(lead(scene)))
        if res != {"FINISHED"}:
            raise RuntimeError(f"Add to animation returned {res}")
    b = lead_step(scene)
    b.start_rule, b.start, b.duration = "AT", 0.0, SECONDS


def _add(scene, kind: str):
    a = anim(scene)
    _pick(scene, a)
    a.blocks_index = len(a.blocks) - 1
    res = bpy.ops.fresing.block_add(kind=kind)
    if res != {"FINISHED"}:
        raise RuntimeError(f"Add step returned {res}")
    return a.blocks[len(a.blocks) - 1]


def camera_step(scene, mode: str, name: str):
    return next((b for b in _blocks(scene) if b.kind == "CAMERA" and b.camera_mode == mode and b.camera is not None
                 and b.camera.name == name), None)


def _camera(scene, mode: str, name: str, start: float, seconds: float, title: str):
    b = camera_step(scene, mode, name)
    if b is None:
        b = _add(scene, "CAMERA")
        b.camera_mode, b.camera, b.name = mode, bpy.data.objects[name], title
    b.start_rule, b.start = "AT", start
    if seconds:
        b.duration = seconds


def _whole(scene):
    _camera(scene, "CUT", L.WHOLE, 0.0, 0.0, "The whole lay")


def _whole_done(scene) -> bool:
    b = camera_step(scene, "CUT", L.WHOLE)
    return b is not None and b.start < 0.05


def _move(scene):
    _camera(scene, "MOVE", L.CAMERA, MOVE_AT, MOVE_S, "Down to the touch-down")


def _move_done(scene) -> bool:
    b = camera_step(scene, "MOVE", L.CAMERA)
    return b is not None and abs(b.start - MOVE_AT) < 0.3 and abs(b.duration - MOVE_S) < 0.3


def squeeze_joint(scene):
    """The squeeze joint of the first grip on the lay's cable, or None."""
    from .. import joints
    it = L.cable(scene)
    for c in (it.contacts if it is not None else ()):
        if c.kind == "GRIP" and c.squeeze:
            return joints.find(scene, c.squeeze.split("\n")[0].partition("|")[0])
    return None


def open_step(scene):
    j = squeeze_joint(scene)
    return next((b for b in _blocks(scene) if j is not None and b.kind == "JOINT" and b.joint == j.name), None)


def _open(scene):
    """Add step > Move joint, the first tensioner's squeeze joint, 0 mm (its pads stand open again), at 2 s."""
    j = squeeze_joint(scene)
    b = open_step(scene)
    if b is None:
        b = _add(scene, "JOINT")
        b.joint = j.name
    b.use_from, b.to_dist, b.easing = True, 0.0, "SMOOTH"
    b.start_rule, b.start, b.duration = "AT", OPEN_AT, OPEN_S
    b.name = "The tensioner opens"


def _open_done(scene) -> bool:
    b = open_step(scene)
    return (b is not None and abs(b.to_dist) < 1e-3 and abs(b.start - OPEN_AT) < 0.3
            and abs(b.duration - OPEN_S) < 0.3)


def _captions(scene):
    a = anim(scene)
    a.fin_captions = True
    lead_step(scene).name = CAPTION


def _captions_done(scene) -> bool:
    a, b = anim(scene), lead_step(scene)
    return a is not None and a.fin_captions and b is not None and bool(b.name.strip())


def labelled(scene):
    return next((c for c in scene.fresing.callouts if c.part is not None
                 and c.part.get("fr_name") == "STERN CHUTE"), None)


def _label(scene):
    """6 Animation > Labels: Add a label, click the stern chute, type its words."""
    from mathutils import Vector

    from .. import build, callouts
    if labelled(scene) is None:
        ob = next(o for o in scene.objects if o.get(build.PROP_NAME) == "STERN CHUTE")
        mid = sum((Vector(v) for v in ob.bound_box), Vector()) / 8.0
        callouts.add(scene, ob, ob.matrix_world @ mid, text=LABEL)
    scene.fresing.callouts_on = True


def _label_done(scene) -> bool:
    return labelled(scene) is not None and scene.fresing.callouts_on


def _label_why(scene) -> str:
    if not scene.fresing.callouts or labelled(scene) is not None:
        return "" if labelled(scene) is None or scene.fresing.callouts_on else "tick the labels on"
    return "that label points at another part: remove it, Add a label and click the stern chute (the glowing part)"


def _logo(scene):
    """6 Animation > Brand kit & logo: Load a kit > Fresing; 6 Animation > Finishing: Logo Top right."""
    from .. import video
    from ...core import brand
    kit, folder = next((k, f) for k, f, _badge in video.all_kits() if brand.is_shipped(k.name))
    res = bpy.ops.fresing.brand_load(name=kit.name, folder=folder)
    if res != {"FINISHED"}:
        raise RuntimeError(f"Load a kit returned {res}")
    anim(scene).fin_logo = "TR"


def _logo_done(scene) -> bool:
    a = anim(scene)
    return a is not None and a.fin_logo != "NONE" and bool(scene.fresing.brand_logo)


def _build(scene):
    _pick(scene, anim(scene))
    res = bpy.ops.fresing.anim_build()
    if res != {"FINISHED"}:
        raise RuntimeError(f"Build & play returned {res}")


def _built(scene) -> bool:
    a = anim(scene)
    return a is not None and scene.fresing.anim_baked == a.name and _open_done(scene)


def _queue(scene):
    a = anim(scene)
    a.quality = "draft"
    _pick(scene, a)
    res = bpy.ops.fresing.queue_add(kind="ANIMATION", name=a.name, again=True)
    if res != {"FINISHED"}:
        raise RuntimeError(f"Render animation returned {res}")


def _queued(scene) -> bool:
    from ..lesson import own_jobs
    a = anim(scene)
    return a is not None and any(j.kind == "ANIMATION" and j.animation == a.name and j.quality == "draft"
                                 for j in own_jobs(scene))


def _page(scene):
    """5 Scene & Render > Web 3D model: tick Film captions and labels, Export…"""
    from .. import web3d
    w = web3d.settings(scene)
    w.film_captions, w.film_labels, w.light = True, True, "LIVE"
    # The exporter also writes the working model and may replace an older zip.
    stem, ext = os.path.splitext(web3d.default_page_path(scene))
    n = 1
    while True:
        base = stem if n == 1 else f"{stem} ({n})"
        page = base + ext
        if not any(os.path.lexists(p) for p in (page, base + ".zip", web3d.glb_for_page(scene, page))):
            break
        n += 1
    # Hide part names also strips Film text. Include names only for this sample export.
    hide_names = w.hide_names
    try:
        w.hide_names = False
        res = bpy.ops.fresing.web3d_export(filepath=page, asked=True)
    finally:
        w.hide_names = hide_names
    if res != {"FINISHED"}:
        raise RuntimeError(f"Export returned {res}")


@lru_cache(maxsize=1)
def _film_on_page(path, stamp):
    """The card checks several times a second. Read each export just once."""
    from ...core import web3d_env
    try:
        with open(path, encoding="utf-8") as page:
            films = web3d_env.page_settings(page.read()).get("films", [])
        return any(f.get("captions") and f.get("labels") for f in films)
    except (ValueError, TypeError, AttributeError):
        return False


def _page_done(scene) -> bool:
    from .. import web3d
    path = web3d.settings(scene).last_html
    try:
        info = os.stat(path)
        return _film_on_page(path, (info.st_ino, info.st_size, info.st_mtime_ns))
    except OSError:
        return False


LAY_FILM = lesson(Lesson(
    "lay_film", "A lay as a client film",
    "The finished lay line as a film a client can be sent: a lead motion that pays the cable out, the whole lay and "
    "the tensioner opening, then the touch-down, captions, a label and the logo, a Draft video and the 3D page",
    [
        Step("import.step", "The lay is built",
             "The lay line of the lesson Lay vessel is in: one cable from the carousel through both tensioners into the "
             "sea, the cameras Touch-down and Whole lay, the lay built.",
             more="Do the lesson Lay vessel first if you have not: it makes all of this.", do=_import, done=_ready),
        Step("motion.lead_motions", "A lead motion for the lay",
             f"Lead motions ▾ (top bar) > Edit lead motions…: + for a new one, name it {LEAD}, then the + beside its "
             f"rows: the cable's own joint. At 100 % type {PAY * 1000:g} mm more than at 0 %; Seconds {SECONDS:g}. "
             "Close the window.",
             more="One slider now plays the whole lay; the same slider goes into films and the 3D page.",
             do=_lead, done=lambda sc: lead(sc) is not None, why=_lead_why),
        Step("animation.lead_motion_step", "The film",
             f"6 Animation: + beside the animations (call it {ANIM}, or keep its name). Then Lead motions ▾: the + "
             f"beside {LEAD} puts it in the animation: the lay runs for {SECONDS:g} s.",
             do=_film, done=lambda sc: lead_step(sc) is not None),
        Step("animation.camera_path", "Open on the whole lay",
             f"Add step > Camera, Cut to, To camera {L.WHOLE}, Starts At 0 s.",
             do=_whole, done=_whole_done, point={"panel": "FRESING_PT_animation", "button": "fresing.block_add"}),
        Step("animation.starts_with", "Glide to the touch-down",
             f"Add step > Camera, Move to {L.CAMERA}, Starts At {MOVE_AT:g} s, {MOVE_S:g} s: it moves while the cable "
             "keeps running.",
             do=_move, done=_move_done, point={"panel": "FRESING_PT_animation", "button": "fresing.block_add"}),
        Step("machines.tracks", "The tensioner opens",
             f"Add step > Move joint, the first tensioner's squeeze joint, 0 mm, Starts At {OPEN_AT:g} s, {OPEN_S:g} s: "
             "its pads stand open again.",
             do=_open, done=_open_done, point={"panel": "FRESING_PT_animation", "button": "fresing.block_add"}),
        Step("animation.finishing", "Captions",
             f"6 Animation > Finishing: tick Captions from the step labels; name the lead motion's step \"{CAPTION}\" – it shows as "
             "the caption.",
             do=_captions, done=_captions_done,
             point={"panel": "FRESING_PT_finishing", "prop": "fin_captions"}),
        Step("animation.labels", "A label on the chute",
             f"6 Animation > Labels: Add a label, click the stern chute, type \"{LABEL}\".",
             parts=("STERN CHUTE",), do=_label, done=_label_done, why=_label_why,
             point={"panel": "FRESING_PT_labels", "button": "fresing.callout_add"}),
        Step("animation.brand", "The logo",
             "6 Animation > Brand kit & logo: in the Kit list pick Fresing; then 6 Animation > Finishing: Logo "
             "Top right.",
             more="Your own company's kit is made the same way: a logo, two colours, Save kit.",
             do=_logo, done=_logo_done, point={"panel": "FRESING_PT_finishing", "prop": "fin_logo"}),
        Step("animation.build", "Build & play",
             "Build & play: the whole lay with the first tensioner opening, then the camera glides down to the "
             "touch-down while the cable runs. The video in the next step shows it through the film's camera.",
             parts=("TEST.LAY",), do=_build, done=_built, play=True),
        Step("queue.video", "The film in the queue",
             f"Set the film's Quality to Draft (6 Animation), then 7 Render queue > Animation '{ANIM}': Start queue "
             "renders the MP4 you can send.",
             do=_queue, done=_queued,
             point={"panel": "FRESING_PT_queue", "button": "fresing.queue_add", "text": f"Animation '{ANIM}'"}),
        Step("web.film", "The 3D page with the Film",
             "5 Scene & Render > Web 3D model: for this sample, untick Hide part names so the Film keeps its text. "
             "Tick Film: captions and Film: labels, then Export. Baked light: Live is the quickest.",
             do=_page, done=_page_done, view=False,
             point={"panel": "FRESING_PT_web3d", "button": "fresing.web3d_export"}),
    ], arrange=arrange))
