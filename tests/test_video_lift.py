"""Each crane's share over the clip (task 0613d): 0610's 12 t beam on two AT-100s in a 10 s film.

The numbers on a frame are the app's own (the rows under the lift's slider at the % Build keyed there), the panel
stands bottom left clear of the captions and a logo, a changed line makes a new strip and nothing else does, and the
finished MP4 really shows it – and without the tick it is the film as before."""

import json
import os
import re
import subprocess
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_lifting_multi_app as A  # noqa: E402

from fresing_render.core import brand  # noqa: E402
from fresing_render.core import finish_layout as FL  # noqa: E402
from fresing_render.core import lift_overlay as LO  # noqa: E402
from fresing_render.core import lifting_multi as MM  # noqa: E402

registered = A.registered
SIZE = (960, 540)
FPS, SECONDS = 25, 10.0


# ---- the layout, no Blender --------------------------------------------------------------------------------------

def _measure(text, px):
    return 0.55 * px * len(text)


def _groups(share=0.5, use=0.49, st="ok"):
    return (LO.group("Beam", [("West", 12 * share, share, use, 0.3, st), ("East", 12 * (1 - share), 1 - share, use, 0.3,
                                                                          "ok")]),)


def test_the_words_are_the_drop_downs():
    g = _groups()[0]
    assert g.bars[0].text == "West   6.0 t · 50 %   use 49 %   rope 0.3°"
    assert LO.bar(("West", 0.0, 0.0, float("nan"), -0.0, "ok")).text == "West   0.0 t · 0 %   use –   rope 0.0°"
    assert LO.bar(("West", 6.0, 0.5, 1.04, 0.3, "red")).status == 2
    assert LO.bar(("West", 6.001, 0.5001, 0.4901, 0.301, "ok")) == g.bars[0]        # nothing new on the screen


@pytest.mark.parametrize("size", [(1920, 1080), (3840, 2160), (1080, 1920), (1080, 1080), (480, 270), (320, 180)])
@pytest.mark.parametrize("n", [1, 2])
def test_the_panel_stays_in_the_picture(size, n):
    gs = _groups() * n
    px, w = LO.fit(size, gs, _measure)
    its = LO.items(brand.Finishing(), size, gs, px, w)
    box = its[0]
    assert box.x >= 0 and box.y >= 0 and box.y + box.h < 0.75 * size[1]
    if px > LO.MIN_PX:
        assert box.w <= LO.max_width(size) + 1
    for r in its[1:]:
        if r.kind == "rect":
            assert box.x < r.x and r.x + r.w <= box.x + box.w and box.y < r.y and r.y + r.h < box.y + box.h
        else:
            assert box.y < r.y - r.px / 2 and r.y + r.px / 2 < box.y + box.h
            assert r.x + _measure(r.text, r.px) <= box.x + box.w
    ys = [t.y for t in its if t.kind == "text"]
    assert ys == sorted(ys, reverse=True) and len(ys) == 3 * n


def test_clear_of_the_captions_and_the_logo():
    fin = brand.Finishing(captions_on=True)
    cap = FL.caption("A step", SIZE)
    assert LO.base(fin, SIZE) >= cap.y + cap.px / 2 + cap.margin
    fin = brand.Finishing(logo_corner="BL", logo_file="x.png", logo_size=0.2)
    _x, y, _w, h = brand.logo_box("BL", *SIZE, 300, 100, 0.2)
    assert LO.base(fin, SIZE, (300, 100)) > y + h
    assert LO.base(brand.Finishing(logo_corner="BR", logo_file="x.png"), SIZE, (300, 100)) == LO.base(
        brand.Finishing(), SIZE)


def test_the_bars_are_as_long_as_the_shares_and_red_over_the_limit():
    for st, colour in (("ok", None), ("amber", LO.AMBER), ("red", LO.RED)):
        its = LO.items(brand.Finishing(), SIZE, _groups(0.75, 1.1, st), 20, 400.0)
        rects = [r for r in its if r.kind == "rect"]
        assert abs(rects[2].w - 300.0) < 1e-6 and abs(rects[4].w - 100.0) < 1e-6
        assert colour is None or rects[2].rgb == colour
        img, (x, y, w, h) = LO.picture(rects)
        assert img.shape == (h, w, 4) and (x, y) == (round(rects[0].x), round(rects[0].y))
        row = img[int(rects[2].y - y + rects[2].h / 2)]
        full = np.flatnonzero(np.abs(row[:, :3] - np.array(rects[2].rgb)).max(axis=1) < 0.06)
        assert abs(len(full) - 300) <= 3


def test_a_few_kilos_on_a_standing_load_are_no_share():
    g = LO.group("Beam", [("West", 0.003, 1.0, 0.04, 0.0, "ok"), ("East", 0.0, 0.0, 0.03, 0.0, "ok")])
    assert [b.share for b in g.bars] == [0.0, 0.0] and "0.0 t · 0 %" in g.bars[0].text


def test_runs():
    assert LO.runs({1: "a", 2: "a", 3: "b", 5: "b", 6: None}, lambda v: v) == [(1, 2, "a"), (3, 3, "b"), (5, 5, "b")]


# ---- the film -----------------------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def made(tmp_path_factory):
    from fresing_render.blender import animation, lead_motions, lifting_multi as ML
    sc, _c1, _c2, _ld, it = A._two_cranes_and_a_beam()
    lift = ML.core_lift(sc, it, with_motions=False)
    ML.propose(sc, it, MM.tandem_poses(lift, lift_by=1.5, travel=(0.0, 3.0), set_down=0.5))
    ck = ML.check(sc, it)
    a = sc.fresing.animations.add()
    a.name, a.fps, a.video, a.tail = "Beam film", str(FPS), "MP4", 2.0
    b = a.blocks.add()
    b.kind, b.lead, b.start, b.duration = "LEAD", it.master, 1.0, SECONDS - 3.0
    b.lead_use_from, b.lead_from, b.lead_to, b.easing = False, 0.0, 100.0, "LINEAR"
    info = animation.bake(sc, a)
    assert info["frames"] == int(FPS * SECONDS) + 1
    return {"sc": sc, "it": it, "a": a, "frames": info["frames"], "ck": ck, "ML": ML, "LM": lead_motions,
            "tmp": tmp_path_factory.mktemp("lift film")}


def _frame_at(pct):
    """The frame whose keyed slider position is nearest ``pct`` (linear, frames 26 … 201)."""
    return 1 + round(FPS * (1.0 + pct / 100.0 * (SECONDS - 3.0)))


def _numbers(group):
    out = []
    for b in group.bars:
        t, share = re.search(r"([\d.]+) t · (\d+) %", b.text).groups()
        out.append((float(t), int(share)))
    return out


def test_every_frame_has_the_rows_of_the_slider_there(made):
    from fresing_render.blender import joints, ui_lifting_multi, video_lift
    sc, it, a = made["sc"], made["it"], made["a"]
    tr = video_lift.track(sc, a, made["frames"])
    assert min(tr) == _frame_at(0)                                      # not before the lift starts
    assert max(tr) == made["frames"]                                    # the beam hangs 1 m up at the end: it stays
    j = made["ML"].slider_of(sc, it)
    window = video_lift._frames(a, 1.0, SECONDS - 2.0)
    assert window == (_frame_at(0), _frame_at(100), _frame_at(100) + FPS)
    assert video_lift._group(sc, it, window[2], window, 0.0) is not None      # standing on the ground at the end:
    assert video_lift._group(sc, it, window[2] + 1, window, 0.0) is None      # gone a second after the step
    assert _numbers(tr[_frame_at(0)][0]) == [(0.0, 0), (0.0, 0)]
    off = next(e.at for e in made["ck"].events if "ground" in (e.name or e.event).lower())
    for p in (off + 1.0, 50.0):                                         # just off the ground, and half way
        assert _numbers(tr[_frame_at(p)][0]) == [(6.0, 50), (6.0, 50)], p
    for f in range(_frame_at(0), _frame_at(100) + 1, 17):               # Blender's own value on that frame
        sc.frame_set(f)
        pct = 100.0 * joints.get_value(j)
        assert tr[f][0] == LO.group(it.name, ui_lifting_multi.rows(sc, it, pct))
        assert video_lift.now(sc, a) == tr[f]                           # the camera view shows the same
    # a piece counts from its own first frame
    p0 = _frame_at(50)
    piece = video_lift.track(sc, a, made["frames"], p0, p0 + 5)
    assert piece == {k: tr[p0 - 1 + k] for k in range(1, 7)}


def test_a_lead_motion_that_runs_the_lift_shows_it_too(made):
    from fresing_render.blender import animation, video_lift
    sc, a, it = made["sc"], made["a"], made["it"]
    lm = sc.fresing.lead_motions.add()
    lm.name = "Whole day"
    r = lm.rows.add()
    r.kind, r.child, r.start, r.end, r.child_from, r.child_to = "LEAD", it.master, 0.0, 100.0, 0.0, 100.0
    a.blocks[0].lead = lm.name
    try:
        assert [x[0].name for x in video_lift.steps_of(sc, a)] == [it.name]
        a.blocks[0].enabled = False
        assert not video_lift.has_lift(sc, a)
    finally:
        a.blocks[0].enabled = True
        a.blocks[0].lead = it.master
        sc.fresing.lead_motions.remove(len(sc.fresing.lead_motions) - 1)
        animation.bake(sc, a)                       # an edited lead motion takes the built animation off


def _clip(made, name, on, tmp):
    """The 10 s film with grey pictures, finished by the queue's own encoder; [frame 50 %, a frame before the lift]."""
    from fresing_render.blender import queue, video, video_lift
    sc, a = made["sc"], made["a"]
    a.fin_lift = on
    fin = video.finishing_for_animation(sc, a)
    fin.lift_track = video_lift.track(sc, a, made["frames"])
    assert fin.active is on
    folder = tmp / name
    folder.mkdir()
    grey = np.full((SIZE[1], SIZE[0], 4), 0.5, np.float32)
    grey[..., 3] = 1.0
    first = str(folder / "frame_0001.png")
    video._save_rgba(first, grey)
    for f in range(2, made["frames"] + 1):
        os.link(first, folder / f"frame_{f:04d}.png")
    out = str(tmp / f"{name}.mp4")
    queue.encode_mp4(str(folder), out, *SIZE, FPS, finishing=fin, last=made["frames"])
    a.fin_lift = True
    return out


def _read(path, frames, tmp):
    """The film's frames as pictures (h, w, 3), row 0 = bottom, read by Blender in a scene of its own."""
    from fresing_render.blender import video
    out = []
    sc = bpy.data.scenes.new("read")
    try:
        se = sc.sequence_editor_create()
        st = se.strips.new_movie(name="m", filepath=path, channel=1, frame_start=1)
        assert abs(int(st.frame_final_duration) - int(FPS * SECONDS + 1)) <= 1
        r = sc.render
        r.resolution_x, r.resolution_y, r.resolution_percentage = *SIZE, 100
        r.fps = FPS
        sc.view_settings.view_transform = "Standard"
        r.image_settings.file_format = "PNG"
        for f in frames:
            sc.frame_start = sc.frame_end = f
            sc.frame_set(f)
            r.filepath = str(tmp / f"read_{os.path.basename(path)}_{f}.png")
            with bpy.context.temp_override(scene=sc):
                bpy.ops.render.render(write_still=True, scene=sc.name)
            out.append(video._load_rgba(r.filepath)[::-1, :, :3])
    finally:
        bpy.data.scenes.remove(sc)
    return out


def test_the_clip_shows_the_panel_and_without_the_tick_it_does_not(made):
    from fresing_render.blender import video_lift
    tmp = made["tmp"]
    mid, before = _frame_at(50), 5
    on = _clip(made, "on", True, tmp)
    strips = video_lift.TIMING["strips"]
    print(f"\n{strips} strips for the {SECONDS:.0f} s film")
    assert 6 <= strips <= 400
    off = _clip(made, "off", False, tmp)
    a_mid, a_before = _read(on, [mid, before], tmp)
    b_mid, b_before = _read(off, [mid, before], tmp)
    assert np.abs(a_before - b_before).max() < 0.02                     # before the lift: the film as before
    assert np.abs(b_mid - b_before).max() < 0.02                        # the tick off: nothing on it at all
    sc, a = made["sc"], made["a"]
    from fresing_render.blender import video
    fin = video.finishing_for_animation(sc, a)
    gs = video_lift.track(sc, a, made["frames"])[mid]
    rects = [r for r in video_lift.view_items(fin, SIZE, gs) if r.kind == "rect"]
    box = rects[0]
    d = np.abs(a_mid - b_mid).max(axis=2) > 0.08
    ys, xs = np.nonzero(d)
    assert abs(xs.min() - box.x) <= 2 and abs(xs.max() + 1 - box.x - box.w) <= 2         # exactly the panel's box
    assert abs(ys.min() - box.y) <= 2 and abs(ys.max() + 1 - box.y - box.h) <= 2
    for ground, bar in ((rects[1], rects[2]), (rects[3], rects[4])):    # both bars half full
        row = a_mid[int(ground.y + ground.h / 2), int(ground.x):int(ground.x + ground.w)]
        full = (np.abs(row - np.array(bar.rgb)).max(axis=1) < 0.2).mean()
        assert abs(full - 0.5) < 0.02 and abs(bar.w / ground.w - 0.5) < 1e-6
    a_words = a_mid[:, int(box.x + box.w) + 2:int(box.x + box.w) + 60]
    assert np.abs(a_words - b_mid[:, int(box.x + box.w) + 2:int(box.x + box.w) + 60]).max() < 0.08
    ink = a_mid[int(box.y):int(box.y + box.h), int(box.x):int(box.x + box.w)].mean(axis=2) > 0.65
    assert ink.mean() > 0.03                                            # and words on it


def test_the_time_test_picture_and_the_camera_view(made):
    from fresing_render.blender import finish_view, video
    sc, a = made["sc"], made["a"]
    mid = _frame_at(50)
    grey = np.full((SIZE[1], SIZE[0], 4), 0.5, np.float32)
    grey[..., 3] = 1.0
    path = str(made["tmp"] / "test.png")
    video._save_rgba(path, grey)
    assert video.finish_test_frame(sc, a, mid, path, SIZE)
    px = video._load_rgba(path)[::-1, :, :3]
    changed = np.abs(px - px[-1, -1]).max(axis=2) > 0.08
    assert changed[:SIZE[1] // 2, :int(SIZE[0] * 0.6)].any() and not changed[SIZE[1] // 2:].any()
    assert not video.finish_test_frame(sc, a, 3, path, SIZE)            # before the lift: nothing to put on
    if sc.camera is None:
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        sc.collection.objects.link(cam)
        sc.camera = cam
    sc.fresing.finish_in_view, sc.fresing.finish_card_view = True, "NONE"
    sc.frame_set(mid)
    texts = [t.text for t in finish_view.picture(sc).of("text")]
    assert sum("6.0 t · 50 %" in t for t in texts) == 2
    a.fin_lift = False
    try:
        assert not finish_view.picture(sc).items
    finally:
        a.fin_lift = True


def test_a_reopened_project_makes_the_table_itself(made):
    """The render queue's background Blender opens the project: no table there yet."""
    path = str(made["tmp"] / "beam film.blend")
    want = {f: [b.text for b in g[0].bars] for f, g in _track(made).items() if f % 25 == 1}
    bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
    code = f"""
import sys, json
sys.path.insert(0, {os.path.dirname(os.path.dirname(os.path.abspath(__file__)))!r})
import bpy, fresing_render
fresing_render.register()
bpy.ops.wm.open_mainfile(filepath={path!r})
from fresing_render.blender import video_lift, lifting_multi_table as T
sc = bpy.context.scene
T.forget()
a = sc.fresing.animations["Beam film"]
tr = video_lift.track(sc, a, {made['frames']})
print("GOT " + json.dumps({{f: [b.text for b in g[0].bars] for f, g in tr.items() if f % 25 == 1}}))
"""
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=300)
    line = next((x for x in r.stdout.splitlines() if x.startswith("GOT ")), "")
    assert line, r.stdout[-2000:] + r.stderr[-2000:]
    assert {int(k): v for k, v in json.loads(line[4:]).items()} == want


def _track(made):
    from fresing_render.blender import video_lift
    return video_lift.track(made["sc"], made["a"], made["frames"])


def test_a_lift_that_cannot_play_is_said_and_left_out(made):
    from fresing_render.blender import lifting_multi_table as T, video_lift
    sc, a, it = made["sc"], made["a"], made["it"]
    poses, said = it.poses, []
    T.forget()
    it.poses = ""
    try:
        got = video_lift.track(sc, a, made["frames"], say=said.append)
    finally:
        it.poses = poses
        T.remake(sc, it)
    assert got == {} and len(said) == 1 and it.name in said[0]
