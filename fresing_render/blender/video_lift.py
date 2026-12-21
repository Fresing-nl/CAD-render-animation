"""Each crane's share over the video of a multi-crane lift (task 0613d; study 0573 pick 13, the owner's answer Q2).

A Lead motion step that moves a multi-crane lift's slider gives the film a panel at the bottom left: per crane its
share of the load, the use of its limit and its rope off plumb (``core/lift_overlay.py`` says how it looks). The
slider's % at a frame is read from the keys Build wrote on the lift's slider joint (never by stepping through the
frames), the numbers from the lift's table (``lifting_multi_table``) – made here when a reopened project has none yet
(the render queue's background Blender). It shows from the lift's first step on, and stays while the load hangs.

``track`` = every frame, for the MP4 and the quick look; ``now`` = the frame the camera view shows; ``add_strips`` =
the panel on the video's sequencer. The tick is ``FRAnimation.fin_lift`` (6 Animation > Finishing)."""

from __future__ import annotations

import os

from ..core import finish_layout as FL
from ..core import lift_overlay as LO
from ..core.words import plural

CH_BARS, CH_TEXT, TEXT_CHANNELS = 91, 92, 8      # between the labels (… 90) and the picture cards (100 …)
TIMING = {"strips": 0}                           # the last video's strips (tests, the report)


def steps_of(scene, anim) -> list:
    """[(lift item, slider joint, first step's start s, last step's end s)] of the multi-crane lifts whose slider a
    Lead motion step of this animation moves (its own slider, or a lead motion that runs it)."""
    from . import animation, lead_motions, joints
    from . import lifting_multi as ML
    lifts = [it for it in ML.lifts(scene) if it.made]
    blocks = [b for b in anim.blocks if b.enabled and b.kind == "LEAD" and b.lead] if lifts else []
    if not blocks:
        return []
    lib = lead_motions.lib_of(scene)
    moved = []
    for b in blocks:
        lm = lead_motions.find(scene, b.lead)
        if lm is not None:
            moved.append((b, set(lead_motions.leaf_joints(scene, lm, lib))))
    out = []
    for it in lifts:
        j = ML.slider_of(scene, it)
        if j is None or not joints.is_valid(j):
            continue
        mine = [b for b, names in moved if j.name in names]
        if mine:
            out.append((it, j, min(b.start for b in mine), max(animation.block_end(b) for b in mine)))
    return out


def has_lift(scene, anim) -> bool:
    """The tick is shown (and counts) only for a film with a multi-crane lift in it."""
    return bool(steps_of(scene, anim))


def _percent(scene, it, j):
    """value of the slider joint → the slider's % (the master's row of that joint, read backwards)."""
    from . import lifting_multi as ML
    m = ML.master_of(scene, it)
    r = next((r for r in m.rows if r.kind == "JOINT" and r.joint == j.name), None) if m is not None else None
    v0, v1, a, b = (float(r.v0), float(r.v1), float(r.start), float(r.end)) if r is not None else (0.0, 1.0, 0.0, 100.0)
    if abs(v1 - v0) < 1e-12:
        return lambda v: a
    return lambda v: min(100.0, max(0.0, a + (v - v0) / (v1 - v0) * (b - a)))


def _curve(j):
    """The keys Build wrote on the joint's value, or None (not built, or a slider that stands still)."""
    from . import joints, paths
    return next((fc for fc in paths._fcurves(j.motion) if fc.data_path == f'["{joints.VALUE}"]'), None)


def _frames(anim, first_s: float, last_s: float) -> tuple[int, int, int]:
    """(first frame, the last step's last frame, that plus the time a set-down lift stays)."""
    from . import animation
    end = animation.frame_of(anim, last_s)
    return animation.frame_of(anim, first_s), end, end + round(LO.HOLD_S * animation.fps_of(anim))


def _group(scene, it, frame: int, window, pct: float):
    """The lift's group on this frame, or None (before its first step; set down and over)."""
    from . import ui_lifting_multi
    first, end, hold = window
    if frame < first:
        return None
    rows = ui_lifting_multi.rows(scene, it, pct)
    if not rows or (frame > hold and not LO.hangs(rows)):
        return None
    return LO.group(it.name, rows)


def track(scene, anim, frames: int, first: int = 1, last: int | None = None, say=None) -> dict:
    """{frame of the piece (1 = ``first``): (Group, …)} of the built animation's frames ``first`` … ``last``; {} when
    the tick is off or no lift is in the film. ``say(text)``: a lift that cannot play is told, never an error."""
    from . import joints
    from . import lifting_multi_table as T
    if not anim.fin_lift:
        return {}
    out: dict = {}
    for it, j, a, b in steps_of(scene, anim)[:LO.MAX_LIFTS]:
        name, uid, jname = it.name, it.uid, j.name
        if not T.ready(it):
            T.remake(scene, it)                          # a scene update: the items are looked up again
            from . import lifting_multi as ML
            it, j = ML.by_uid(scene, uid), joints.find(scene, jname)
        if it is None or j is None or not T.ready(it):
            if say is not None:
                say(f"The cranes' shares of '{name}' are left out of the video: the lift cannot be worked out "
                    "(Lead motions says why)")
            continue
        fc, to_pct, window = _curve(j), _percent(scene, it, j), _frames(anim, a, b)
        still = joints.get_value(j)
        for f in range(max(first, window[0]), (frames if last is None else last) + 1):
            g = _group(scene, it, f, window, to_pct(fc.evaluate(f) if fc is not None else still))
            if g is not None:
                out.setdefault(f - first + 1, []).append(g)
    return {f: tuple(v) for f, v in out.items()}


def now(scene, anim) -> tuple:
    """The groups on the frame the scene shows (the camera view of a built film) – nothing is worked out: () while a
    lift's table is still being made."""
    from . import joints
    from . import lifting_multi_table as T
    if not anim.fin_lift:
        return ()
    out = []
    for it, j, a, b in steps_of(scene, anim)[:LO.MAX_LIFTS]:
        if T.ready(it):
            g = _group(scene, it, scene.frame_current, _frames(anim, a, b), _percent(scene, it, j)(joints.get_value(j)))
            if g is not None:
                out.append(g)
    return tuple(out)


def _measure(font_path: str):
    """(text, px) → its width as the video draws it: a text strip without a font of the brand kit is drawn in Blender's
    fixed-width font (blf font 1), wider than the interface font labels are measured in."""
    from . import callouts

    def width(text, px):
        w = callouts.measure(text, px, font_path)[0]
        if not font_path or not os.path.isfile(font_path):
            try:
                import blf
                blf.size(1, px)
                w = max(w, blf.dimensions(1, text)[0])
            except Exception:  # noqa: BLE001 - no text drawing here: the estimate stands
                pass
        return w
    return width


def view_items(fin, size, groups, logo_wh=None) -> list:
    """The camera view's items of ``groups`` (``finish_view.picture``)."""
    if not groups:
        return []
    px, width = LO.fit(size, groups, _measure(fin.font))
    return LO.items(fin, size, groups, px, width, logo_wh)


def add_strips(strips, fin, pl, size, font, work_dir: str, logo_wh=None) -> int:
    """The panel on the video's sequencer: a picture of the bars and a text strip per line, each as long as what it
    shows stays the same. Returns the number of strips."""
    from . import video
    got = fin.lift_track
    every = list(dict.fromkeys(got[f] for f in sorted(got)))
    if not every:
        return 0
    measure = _measure(fin.font)
    # one size for the whole film: the widest the panel gets
    px, width = LO.fit(size, [g for gs in {tuple((g.title, g.widest) for g in gs): gs for gs in every}.values()
                              for g in gs], measure)
    laid = {gs: LO.items(fin, size, gs, px, width, logo_wh) for gs in every}
    os.makedirs(work_dir, exist_ok=True)
    offset, made, saved = pl.body_start - 1, 0, {}

    def rects(gs):
        return tuple((r.x, r.y, r.w, r.h, r.rgb, r.alpha) for r in laid[gs] if r.kind == "rect")

    for a, b, key in LO.runs(got, rects):
        if key not in saved:
            img, box = LO.picture([FL.Rect(*r) for r in key])
            path = os.path.join(work_dir, f"shares_{len(saved):05d}.png")
            video._save_rgba(path, img)
            saved[key] = (path, box)
        path, box = saved[key]
        video._image(strips, f"crane shares {a}", path, (offset + a, offset + b), CH_BARS, box, size)
        made += 1

    def text(i):
        def key(gs):
            ts = [t for t in laid[gs] if t.kind == "text"]
            return (ts[i].text, ts[i].x, ts[i].y, ts[i].px, ts[i].rgb, ts[i].alpha) if i < len(ts) else None
        return key

    for i in range(TEXT_CHANNELS):
        for a, b, (words, x, y, tpx, rgb, alpha) in LO.runs(got, text(i)):
            st = video._text(strips, f"crane share {i}.{a}", words, (offset + a, offset + b), CH_TEXT + i, tpx, rgb,
                             (x / size[0], y / size[1]), font=font)
            st.anchor_x = st.alignment_x = "LEFT"
            st.blend_alpha = alpha
            made += 1
    TIMING["strips"] = made
    print(f"Crane shares: {plural(made, 'strip')} over {plural(len(got), 'frame')}", flush=True)
    return made
