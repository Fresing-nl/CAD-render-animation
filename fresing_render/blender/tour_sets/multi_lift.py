"""Test tour set "multi_lift": a multi-crane lift on the web 3D page and in a video – its build and its stops (tasks 0613a, 0613d).

0610's lift: two AT-100s "West" and "East" from the lifting library and a 12 t beam 9 m long (a load box) on two lift
points, the lift proposed (lift 1.5 m, travel 3 m, set down 0.5 m). ``set_up_beam`` is shared by this set and the PC
check's lines ``lifting.multi_slider``, ``lifting.multi_sheet``, ``web3d.multi_lift`` and ``video.multi_lift`` (``pccheck.checks.
_tandem_beam``): the same steps everywhere.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and each stop
at their place in the tour."""

from __future__ import annotations

import math
import os
import time

from ..tour import (  # noqa: F401
    ALL, Build, DATA, LIFT_VIEW, MOTION, _camera, _check, _shot, _update, _yard, stop, tour_set)

BEAM_LIFT = "Beam in tandem"
FILM = "Beam in tandem film"
PAGE_PCT = 50.0                 # the slider's place in the stop (the beam half way along its travel)


def set_up_beam(scene, limit_by: str = "Test tour"):
    """Two AT-100s at (∓6, −10), back to back (an AT-100's cab end is 12 m long: both facing one way, West's driver's
    cab stood inside East), in 'Set up', the 12 t beam on two lift points 4 m either side of its middle (5 m
    legs), the lift 'Beam in tandem' (tandem limit 75 %, plumb 2°, entered by ``limit_by``), each crane holding one
    point, proposed. Returns (load, lift item, Propose's result, its seconds); ValueError with the plain reason."""
    import bpy
    import numpy as np
    from mathutils import Vector

    from .. import lifting, lifting_multi, lifting_rig
    from ...core import lifting_multi as MM
    lifting.forget()
    lib = os.path.join(DATA, "lifting", "AT-100")
    c1 = lifting.place(bpy.context, lib, (-6.0, -10.0, 0.0), math.pi, "West")
    c2 = lifting.place(bpy.context, lib, (6.0, -10.0, 0.0), 0.0, "East")
    for c in (c1, c2):
        lifting.apply_pose(scene, c, "Set up")
    ld = lifting.new_box(scene, (9.0, 0.6, 1.0), 12.0, location=(0.0, 0.0, 0.0), name="Beam")
    lifting._update()
    for x in (-4.0, 4.0):
        lifting_rig.add_point(scene, ld, ld.box, np.array(ld.box.matrix_world @ Vector((x, 0.0, 1.0))))
    for p in ld.points:
        p.length = 5.0
    it = lifting_multi.add(scene, ld, [c1, c2], BEAM_LIFT)
    for r in it.cranes:
        r.limit, r.limit_by = 75.0, limit_by
    it.plumb_limit, it.plumb_by = 2.0, limit_by
    lifting_multi.hold(it, ld.points[0].name, "West")
    lifting_multi.hold(it, ld.points[1].name, "East")
    lift = lifting_multi.core_lift(scene, it, with_motions=False)
    t0 = time.time()
    pr = lifting_multi.propose(scene, it, MM.tandem_poses(lift, lift_by=1.5, travel=(0.0, 3.0), set_down=0.5))
    seconds = time.time() - t0
    if pr.problems:
        raise ValueError("Propose: " + "; ".join(pr.problems[:2]))
    return ld, it, pr, seconds


def film(scene, it, name: str = FILM, fps: str = "25"):
    """A 10 s MP4 animation that plays the lift's slider 0 → 100 % from 1 s to 8 s (task 0613d; the set's film and the
    PC check's line video.multi_lift); returns the animation."""
    a = scene.fresing.animations.add()
    a.name, a.tail, a.fps, a.video = name, 2.0, fps, "MP4"
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"
    b = a.blocks.add()
    b.kind, b.lead, b.start, b.duration, b.easing = "LEAD", it.master, 1.0, 7.0, "LINEAR"
    b.lead_use_from, b.lead_from, b.lead_to = False, 0.0, 100.0
    b.label = "Two cranes, one beam"
    return a


def film_shares(scene, a, frame: int) -> list:
    """[(t, share %)] per crane as the film's panel writes them on ``frame``."""
    import re

    from .. import video_lift
    got = video_lift.track(scene, a, frame, frame, frame).get(1)
    _check(got, f"no panel on frame {frame} of the film")
    out = []
    for b in got[0].bars:
        m = re.search(r"([\d.]+) t · (\d+) %", b.text)
        _check(m is not None, f"the panel's line reads '{b.text}'")
        out.append((float(m.group(1)), int(m.group(2))))
    return out


def _master(scene):
    from .. import lead_motions, lifting_multi
    it = next((x for x in lifting_multi.lifts(scene) if x.name == BEAM_LIFT), None)
    _check(it is not None, f"no lift '{BEAM_LIFT}' in the project")
    m = lead_motions.find(scene, it.master)
    _check(m is not None, "the lift has no slider")
    return it, m


@tour_set("multi_lift", "Multi-crane lift on the web 3D page", added="0.2.575", changed="0.2.750", order=607)
def build_multi_lift(b: Build):
    """Task 0613a: 0610's tandem lift on the quayside yard, its slider at 50 % (the beam half way); the camera from
    the beam's side with both cranes in the picture."""
    import numpy as np

    sc = b.scene
    _yard(b)
    try:
        _ld, lift, _pr, _s = set_up_beam(sc)
        film(sc, lift)
    except ValueError as exc:
        _check(False, str(exc))
    _it, m = _master(sc)
    m.position = PAGE_PCT
    _update()
    pts = []
    for ob in sc.objects:
        if ob.type == "MESH" and ob.visible_get():
            M = np.array(ob.matrix_world)
            pts += [(M @ np.r_[np.asarray(c, float), 1.0])[:3] for c in ob.bound_box]
    _camera(b, LIFT_VIEW, "Tour multi-crane lift", lens=35.0, points=np.array(pts))
    _shot(b, "@multi_lift_page")
    m.position = 0.0                                     # the film starts with the slider at 0 %
    _update()
    sc.fresing.animations[FILM].start_shot = _shot(b, "Tour: beam lift, start").name


def _check_multi_lift_page(scene):
    """The page made as Export… makes it (Texture size 256 to keep it short, live light) in a folder of its own: the
    lift's slider on it, the beam and the hook blocks' sheaves, each crane's share; at 50 % every part within 0.5 mm of
    the app (a hoist drum 10 mm), both hoist ropes within 1 mm, the shares within 0.05 t of the drop-down's bars."""
    import tempfile

    import bpy
    import numpy as np

    from .. import lifting_rope, ui_lifting_multi, web3d, web3d_rope
    from ...core import web3d as core
    from ...core import web3d_env as env
    from ...core import web3d_lead as lead
    from ...core import web3d_rope as rope_core
    it, m = _master(scene)
    m.position = PAGE_PCT
    _update()
    folder = tempfile.mkdtemp(prefix="Fresing tour multi-lift ")
    job = web3d.Job(scene, os.path.join(folder, "Beam in tandem.glb"), size=256, animation=False, light="LIVE")
    out = job.run()
    doc, binary = core.read_glb(open(out["path"], "rb").read())
    with open(out["html"], encoding="utf-8") as fh:
        st = env.page_settings(fh.read())
    block = st.get("lead") or {}
    names = [x["name"] for x in block.get("motions", [])]
    _check(m.name in names, f"the lift's slider is not on the page ({names})")
    k = names.index(m.name)
    lifts = block.get("lifts") or []
    _check(len(lifts) == 1, "the page holds no share bars for the lift")
    nodes = list(job._nodes)
    have = {ob.name for ob, _n in nodes}
    boxes = [ob.name for ob in scene.objects if ob.get("fr_load_box") == it.load]
    _check(boxes and boxes[0] in have, f"the beam ({boxes}) is not on the page")
    _check(sum(1 for n in have if n.startswith("FR block sheaves")) == 2, "the hook blocks are not on the page")
    want = np.array([np.array(ob.matrix_world) for ob, _n in nodes], np.float64)
    got = lead.page_places(doc, binary, block, [n for _o, n in nodes], [(k, PAGE_PCT)])
    off = np.linalg.norm(got[:, :3, 3] - want[:, :3, 3], axis=1)
    worst = 0.0
    for (ob, _n), e in zip(nodes, off):
        lim = 0.01 if ob.name.startswith("FR drum") else 5e-4
        _check(e <= lim, f"the page's {ob.name} is {e * 1000:.2f} mm off the app's")
        if not ob.name.startswith("FR drum"):
            worst = max(worst, float(e))
    ropes, lines = st.get("ropes") or [], web3d_rope.ropes(scene)
    n = job.result["ropes"], job.result["slings"]        # task 0813: each crane's sling to the beam is a line too
    _check(n == (2, 2) and len(ropes) == 4 and len(lines) == 2,
           f"{n[0]} hoist ropes and {n[1]} slings on the page (want 2 and 2)")
    place = {n: g for (_o, n), g in zip(nodes, got)}
    for e, ob in zip(ropes, lines):
        d = float(np.linalg.norm(rope_core.points(e, [place[n] for n in e["nodes"]]) - lifting_rope.evaluated_line(ob),
                                 axis=1).max())
        _check(d <= 1e-3, f"the page's {ob.name} is {d * 1000:.2f} mm off the app's")
    bars = lead.lift_at(lifts[0], PAGE_PCT)
    for (c, t, _s, _u, _g, _st), (c2, t2, *_r) in zip(bars, ui_lifting_multi.rows(scene, it, PAGE_PCT)):
        _check(c == c2 and abs(t - t2) <= 0.05, f"the page's bar for {c} shows {t:.2f} t, the app's {t2:.2f} t")
    bpy.context.view_layer.update()
    shares = ", ".join(f"{c} {t:.1f} t" for c, t, *_r in bars)
    return f"{len(block['joints'])} joints on the page, worst {worst * 1000:.2f} mm off the app; shares {shares}"


stop("multi_lift_page", MOTION, "multi_lift", "Multi-crane lift on the 3D page",
     "Two AT-100s lift a 12 t beam together (8 Lifting plan > Multi-crane lift, 'Beam in tandem', proposed); the top "
     "bar's Lead motions slider 'Beam in tandem' stands at 50 %: the beam half way along its 3 m travel, both hooks "
     "plumb over its lift points. Make > Web 3D model… saves the page: in its Motions the one slider 'Beam in tandem' "
     "moves both cranes, the hook blocks and the beam as the app does (the cranes' own phases are not in the menu); "
      "the beam, the head and block sheaves, the drums and both hoist ropes in their falls are on the page – the falls "
      "get shorter as the hooks go up –, and a line for each sling to the beam; under it each crane's share of the load "
      "(a bar: 6.0 t · 50 % each with the beam level), its use and its rope angle.",
      where="5 Scene & Render > Web 3D model", since="0.2.575", changed="0.2.650", check=_check_multi_lift_page, setup=None,
     models=ALL, order=813)


def _check_multi_lift_film(scene):
    """The built film: at half way the panel says 6.0 t · 50 % for each crane, the camera view draws the same lines,
    before the lift nothing is shown, and with the tick off nothing at all."""
    from .. import animation, finish_view, video_lift
    a = scene.fresing.animations[FILM]
    mid = animation.frame_of(a, 4.5)
    got = film_shares(scene, a, mid)
    _check(all(abs(t - 6.0) <= 0.1 and abs(p - 50) <= 1 for t, p in got) and len(got) == 2,
           f"half way the panel says {got}, not 6.0 t · 50 % for each crane")
    _check(not video_lift.track(scene, a, 5, 5, 5), "the panel shows before the lift starts")
    was, shown = scene.frame_current, scene.fresing.finish_in_view
    try:
        scene.fresing.finish_in_view = True
        scene.frame_set(mid)
        texts = [t.text for t in finish_view.picture(scene).of("text")]
        _check(sum(" t · " in t for t in texts) == 2, f"the camera view shows {texts}")
        a.fin_lift = False
        _check(not video_lift.track(scene, a, mid, mid, mid), "the panel shows with its tick off")
    finally:
        a.fin_lift = True
        scene.fresing.finish_in_view = shown
        scene.frame_set(was)
    return "half way: " + ", ".join(f"{t:.1f} t · {p} %" for t, p in got)


def _film_in_view(scene):
    scene.fresing.finish_in_view, scene.fresing.finish_card_view = True, "NONE"


stop("multi_lift_film", MOTION, "multi_lift", "Each crane's share over a video",
     "The animation 'Beam in tandem film' plays the lift in 10 s. Look through its camera (Numpad 0) and press Space: "
     "from the moment the lift starts a panel at the bottom left shows each crane's share of the beam, the use of its "
     "limit and its rope off plumb, with a bar; half way both say 6.0 t · 50 %. The finished MP4 has the same panel. "
     "6 Animation > Finishing > 'Each crane's share (multi-crane lift)' switches it off.",
     where="6 Animation > Finishing", since="0.2.616", animation=FILM, at=0.45, check=_check_multi_lift_film,
     setup=_film_in_view, models=ALL, order=813.5)
