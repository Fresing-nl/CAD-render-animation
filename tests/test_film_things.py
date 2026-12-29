"""More on the time line (task 0856g): a saved scene and a visibility set as steps, labels during one step, picture cards,
the title and end card and the music – from the list "Add to the animation" and dragged on the time line.

The rows without Blender first; the rest without a window on the test crane: what a scene puts there and that the BUILT film
shows it, all or nothing, what is named because a film has it only once; the fewest Show / Hide steps against random sets
judged by the built film's own keys; labels, cards and music, their drags and what they refuse.
"""

from __future__ import annotations

import os
import random
import sys
import wave

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from fresing_render.core import anim_bars as C  # noqa: E402
from fresing_render.core import key_states as KS  # noqa: E402


# ---- the rows, without Blender ---------------------------------------------

def _bar(i, a, b, track=("motion",), role=KS.STATE, **kw):
    return C.Bar(i, a, b - a, role=role, track=track, **kw)


def _lay(bars, extras, height):
    return C.lay_out_states(bars, lambda t: 10 + 40 * t, height, 1.0, None, None, extras)


def test_extras_never_cost_a_step_its_name():
    steps = [_bar(0, 0, 2), _bar(1, 0, 3, ("camera",)), _bar(2, 1, 4, ("weather",))]
    extras = [C.Bar(C.EXTRA, 1, 2, "photo"), C.Bar(C.EXTRA - 1, 2, 3, "label"), C.Bar(C.EXTRA - 2, 0, 9, "Music")]
    for height in range(50, 160):
        with_, without = _lay(steps, extras, height), _lay(steps, [], height)
        assert len(with_.placed) == len(without.placed) and with_.hidden == without.hidden, height
        assert with_.text == without.text or without.row_h < C.ROW_TEXT, height
        assert len(with_.extras) + with_.unseen == 3
        low = min((p.y0 for p in with_.placed), default=0)
        assert all(p.y1 <= low and p.y0 >= C.BOTTOM - 1e-6 for p in with_.extras), height
    assert _lay(steps, extras, 71).unseen and not _lay(steps, extras, 120).unseen


def test_a_press_on_an_extra():
    extras = [C.Bar(C.EXTRA, 1, 2, "photo", grips=(C.END,)), C.Bar(C.EXTRA - 1, -1, 1, "title", grips=(C.START,))]
    lay = _lay([_bar(0, 0, 2)], extras, 120)
    photo, title = lay.extras
    y = (photo.y0 + photo.y1) / 2
    assert C.hit(lay, photo.x1 - 1, y) == (photo, C.END) and C.hit(lay, photo.x0 + 1, y) == (photo, C.BODY)
    assert C.hit(lay, title.x0 + 1, (title.y0 + title.y1) / 2) == (title, C.START)
    assert C.hit(lay, photo.x1 + 40, y) is None


# ---- on the crane ----------------------------------------------------------

bpy = pytest.importorskip("bpy")
import test_key_states as T  # noqa: E402
from fresing_render.blender import (anim_bars, animation, film_extras as X, joints, key_states as ks,  # noqa: E402
                                    ops_anim_bars as O, ops_key_states as K, scene_keys as S, states, tour)

addon = T.addon


@pytest.fixture
def crane(tmp_path):
    sc, a = T.make_crane(str(tmp_path))
    a.name = "Film"
    sc.fresing.bars_view = "STATES"
    K.forget()
    return sc


def film(sc):
    return animation.active(sc)


def at(sc, t):
    sc.frame_set(1 + round(t * 25))


def add(sc, kind, name="", more="", t=0.0):
    at(sc, t)
    return K.add(sc, kind, name, more)


def kinds(sc):
    return sorted(b.kind for b in film(sc).blocks)


def group(sc, key):
    return next(g for g in K.groups(sc) if g.key == key)


def hidden_now(sc):
    return {o.name for o in sc.objects if o.get("fr_kind") == "part" and o.hide_render}


def parts_under(sc, name):
    top = tour._ob(sc, name)
    return {o.name for o in (top, *top.children_recursive) if o.get("fr_kind") == "part"}


def make_scene(sc, name, boom=0.5, run=0.25, camera="Side", hidden=("TROLLEY.ASM",)):
    was = sc.camera
    T.put(sc, boom, run)
    states.show_all(sc)
    if hidden:
        states.logic.set_hidden_many([tour._ob(sc, n) for n in hidden], True)
    sc.camera = T.cam(sc, camera)
    shot = states.save_shot(sc, name)
    states.show_all(sc)
    T.put(sc, 0.0, 0.0)
    sc.camera = was
    return shot


def test_a_saved_scene_arrives_whole(crane):
    sc = crane
    make_scene(sc, "Reached out")
    n = len(sc.fresing.poses)
    ok, text = add(sc, "SCENE", "Reached out", t=4.0)
    assert ok, text
    assert kinds(sc) == ["CAMERA", "HIDE", "POSE"] and sc.frame_current == 101
    assert all(abs(b.start + b.duration - 4.0) < 1e-4 for b in film(sc).blocks)
    assert sc.fresing.anim_baked == "Film" and not animation.is_stale(sc)
    assert T.played(sc, 4.0) == pytest.approx((0.5, 0.25), abs=1e-5)
    assert T.played(sc, 0.0) == pytest.approx((0.0, 0.0), abs=1e-5)
    at(sc, 3.96)
    assert not hidden_now(sc)
    at(sc, 4.0)
    assert hidden_now(sc) == parts_under(sc, "TROLLEY.ASM")
    side = T.cam(sc, "Side").matrix_world
    assert (sc.camera.matrix_world.translation - side.translation).length < 1e-4
    # its own pose: one that is the same is used, not made again
    assert "Reached" in text and len(sc.fresing.poses) == n
    # again at 6 s: the same scene, what is shown is so already
    assert add(sc, "SCENE", "Reached out", t=6.0)[0]
    assert kinds(sc).count("HIDE") == 1


def test_a_scene_of_its_own_pose_makes_a_saved_pose_once(crane):
    sc = crane
    make_scene(sc, "Odd", 0.33, 0.11, hidden=())
    n, row = len(sc.fresing.poses), sc.fresing.poses_index
    ok, text = add(sc, "SCENE", "Odd", t=3.0)
    assert ok and "is now a saved pose, 'Odd'" in text and len(sc.fresing.poses) == n + 1
    assert sc.fresing.poses_index == row
    assert T.played(sc, 3.0) == pytest.approx((0.33, 0.11), abs=1e-5)
    ok, text = add(sc, "SCENE", "Odd", t=6.0)
    assert ok and "saved pose" not in text and len(sc.fresing.poses) == n + 1


def test_all_or_nothing(crane):
    sc = crane
    make_scene(sc, "Odd", 0.33, 0.11)
    at(sc, 2.0)
    assert ks.drop(sc, film(sc), ks.orbit(90.0, 3.0), 2.0).ok
    before = [(b.kind, b.start, b.duration) for b in film(sc).blocks]
    n = len(sc.fresing.poses)
    ok, text = add(sc, "SCENE", "Odd", t=3.0)                  # the camera orbits there: nothing of the scene goes in
    assert not ok and "plays from 2 s to 5 s" in text, text
    assert [(b.kind, b.start, b.duration) for b in film(sc).blocks] == before and len(sc.fresing.poses) == n
    assert K.said(sc)["ok"] is False


def test_at_the_start_it_is_the_start_scene(crane):
    sc = crane
    make_scene(sc, "Begin")
    make_scene(sc, "Other", 0.1, 0.0)
    ok, text = add(sc, "SCENE", "Begin", t=0.0)
    assert ok and film(sc).start_shot == "Begin" and not len(film(sc).blocks), text
    assert add(sc, "POSE", "Home", t=3.0)[0]
    assert T.played(sc, 0.0) == pytest.approx((0.5, 0.25), abs=1e-5) and hidden_now(sc)
    ok, text = add(sc, "SCENE", "Other", t=0.0)
    assert ok and "instead of 'Begin'" in text and film(sc).start_shot == "Other"
    assert not add(sc, "SCENE", "Other", t=0.0)[0]


def test_what_a_film_has_only_once_is_named(crane):
    sc = crane
    s = sc.fresing
    plain = make_scene(sc, "Plain", hidden=())
    assert S.only_once(sc, film(sc), plain) == []
    s.exposure = s.exposure + 0.7
    shot = make_scene(sc, "Bright", hidden=())
    s.exposure = s.exposure - 0.7
    assert S.only_once(sc, film(sc), shot) == ["light and background"]
    shot.own_scheme.looks[0].color = "RAL 3020" if shot.own_scheme.looks[0].color != "RAL 3020" else "RAL 5015"
    ok, text = add(sc, "SCENE", "Bright", t=2.0)
    assert ok and "its paint scheme and light and background" in text, text
    film(sc).start_shot = "Bright"                              # the film has them now
    assert S.only_once(sc, film(sc), shot) == []


@pytest.mark.parametrize("background", ["QUAY", "DECK", "SEA"])
def test_a_scene_names_the_water_left_out(crane, background):
    sc, s, a = crane, crane.fresing, film(crane)
    s.live_update = False
    s.background = background
    s.water_level, s.sea_depth = 0, 12
    make_scene(sc, "First", hidden=())
    s.water_level, s.sea_depth = -3, 30
    shot = make_scene(sc, "Second", hidden=())
    a.start_shot = "First"
    left = S.scene_plan(sc, a, shot, 9.0).left
    ok, text = S.put_scene(sc, a, "Second", 9.0)
    assert ok and "sea state" in " ".join(left) and "sea state" in text, (left, text)


def test_the_weather_and_the_vessel_come_along(crane):
    sc = crane
    w = sc.fresing.weather
    w.enabled, w.hour, w.rain, w.wind = True, 18.0, 0.6, 7.0
    sc.fresing.vessel_work.mode = "TURN"
    make_scene(sc, "Evening rain", hidden=())
    sc.fresing.vessel_work.mode = "STILL"
    w.hour, w.rain, w.wind = 11.0, 0.0, 3.0
    ok, text = add(sc, "SCENE", "Evening rain", t=4.0)
    assert ok and "weather" in text, text
    wx = next(b for b in film(sc).blocks if b.kind == "WEATHER")
    assert (round(wx.wx_hour, 3), round(wx.wx_rain, 3), round(wx.wx_wind, 3)) == (18.0, 0.6, 7.0)
    assert next(b for b in film(sc).blocks if b.kind == "VESSEL").vw_mode == "TURN"
    n = len(film(sc).blocks)
    assert add(sc, "SCENE", "Evening rain", t=8.0)[0]           # the same weather again: no second step
    assert [b.kind for b in film(sc).blocks].count("WEATHER") == 1 and len(film(sc).blocks) == n + 2


def test_a_visibility_set_against_the_built_film(crane):
    """Random sets one after another: at each moment the built film shows exactly the set."""
    sc = crane
    model = S.Model(sc)
    tops = [o for o in sc.objects if o.get("fr_kind") in states.build.MODEL_KINDS and model.under(o)
            and states.build.logical_parent(o) is not None]
    rng, want, steps = random.Random(5), {}, 0
    for n in range(5):
        vis = sc.fresing.visibility_sets.add()
        vis.name = f"Set {n}"
        those = rng.sample(tops, rng.randint(1, 4))
        for o in those:
            vis.hidden.add().uid = o.get(states.build.PROP_UID, o.name)
        want[2.0 * n + 1] = model.of(those)
        ok, text = add(sc, "SHOWN", vis.name, t=2.0 * n + 1)
        assert ok or "already" in text, text
    for t, names in want.items():
        at(sc, t)
        assert hidden_now(sc) == names, t
    steps = len(film(sc).blocks)
    ok, text = add(sc, "SHOWN", "", t=12.0)
    assert ok and len(film(sc).blocks) > steps
    at(sc, 12.0)
    assert not hidden_now(sc)
    ok, text = add(sc, "SHOWN", "", t=13.0)
    assert not ok and "already" in text


def test_the_fewest_steps_are_the_fewest():
    """The tree's answer against every way there is, on small random trees."""
    import itertools

    class Ob:
        def __init__(self, name, kids=()):
            self.name, self.kids = name, list(kids)

    class Tree:
        def children(self, ob):
            return ob.kids

    class Model:
        tree = Tree()

        def __init__(self, top, parts):
            self.tops, self.parts = [top], parts

        def under(self, ob):
            return ({ob.name} & self.parts).union(*(self.under(k) for k in ob.kids))

    def play(model, now, steps):
        out = set(now)
        for ob, gone in steps:
            out = out | model.under(ob) if gone else out - model.under(ob)
        return out

    rng = random.Random(2)
    for _ in range(60):
        parts = [Ob(f"p{i}") for i in range(rng.randint(3, 5))]
        cut = rng.randint(1, len(parts) - 1)
        subs = [Ob("a", parts[:cut]), Ob("b", parts[cut:])]
        top = Ob("top", subs)
        m = Model(top, {p.name for p in parts})
        now = {p.name for p in parts if rng.random() < 0.5}
        want = {p.name for p in parts if rng.random() < 0.5}
        got = S._fewest(m, now, want, set())
        assert play(m, now, got) == want
        nodes = [(o, g) for o in (top, *subs, *parts) for g in (True, False)]
        for k in range(len(got)):
            assert not any(play(m, now, x) == want for x in itertools.permutations(nodes, k)), (now, want, got)


def test_a_set_with_fades(crane):
    sc = crane
    vis = sc.fresing.visibility_sets.add()
    vis.name = "No trolley"
    vis.hidden.add().uid = tour._ob(sc, "TROLLEY.ASM").get(states.build.PROP_UID)
    ok, text = add(sc, "SHOWN", "No trolley", "fade", t=3.0)
    assert ok and kinds(sc) == ["FADE_OUT"] and "1 x Fade out" in text, text
    b = film(sc).blocks[0]
    assert (round(b.start, 2), round(b.duration, 2)) == (2.0, 1.0)
    # shown again without fading: what was faded away needs a Fade in, a Show would leave it see-through
    ok, text = add(sc, "SHOWN", "", t=6.0)
    assert ok and kinds(sc) == ["FADE_IN", "FADE_OUT"]
    trolley = parts_under(sc, "TROLLEY.ASM")
    for t, gone in ((1.0, False), (4.0, True), (6.5, False)):
        at(sc, t)
        assert (hidden_now(sc) == trolley) == gone and (gone or not hidden_now(sc)), t
        if t != 4.0:
            assert all(float(sc.objects[n].get("fr_fade", 0.0)) < 1e-6 for n in trolley if sc.objects[n].type == "MESH")


# ---- labels, cards, music --------------------------------------------------

@pytest.fixture
def media(crane, tmp_path):
    sc, a = crane, film(crane)
    for t, name in ((3.0, "Lifted"), (6.0, "Reached")):
        assert add(sc, "POSE", name, t=t)[0]
    img = bpy.data.images.new("card", 8, 8)
    img.filepath_raw, img.file_format = str(tmp_path / "photo.png"), "PNG"
    img.save()
    c = a.cards.add()
    c.path, c.name, c.duration, c.enabled = str(tmp_path / "photo.png"), "photo", 2.0, False
    with wave.open(str(tmp_path / "tune.wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(8000)
        w.writeframes(b"\0\0" * 8000 * 4)
    a.music_file = str(tmp_path / "tune.wav")
    for text in ("Boom", "Hook"):
        n = sc.fresing.callouts.add()
        n.text, n.part = text, next(o for o in sc.objects if o.type == "MESH" and o.get("fr_kind") == "part")
    return sc


class Region:
    """A time line region without a window: 40 px a second, 1 s at x 100."""
    type = "WINDOW"

    def __init__(self, height=140, width=1200):
        self.height, self.width = height, width
        self.view2d = self

    def view_to_region(self, x, y, clip=False):
        return 100 + (x - 1.0) / 25 * 40.0, 0.0


def extras(sc):
    a = film(sc)
    return {b.label: b for b in X.bars(sc, a, anim_bars.cached_bars(sc, a))}


def drag(sc, label, by, part=C.BODY, free=False):
    a, reg = film(sc), Region()
    lay, view, bars = anim_bars.layout(reg, sc, a)
    p = next(p for p in lay.extras if p.bar.label == label)
    d = X.ExtraDrag(sc, a, p, part, 1.0, view.px_per_s, lay.scale, bars, anim_bars.rows_now(reg, sc, a))
    d.to(1.0 + by, free=free)
    return d


def test_rows_of_the_list(media):
    sc = media
    assert [r.text for r in group(sc, "label").rows] == ["Boom", "Hook"]
    g = group(sc, "film")
    assert [r.kind for r in g.rows] == ["CARD", "TITLE", "ENDCARD", "MUSIC"] and not g.empty
    film(sc).music_file = ""
    assert "music" in group(sc, "film").empty and "pictures" not in group(sc, "film").empty
    sc.fresing.animations.clear()
    assert not group(sc, "film").rows and "first" in group(sc, "film").empty
    for kind in ("SCENE", "SHOWN", "LABEL", "CARD", "TITLE", "ENDCARD", "MUSIC"):
        for more in ("", "0", "0:always", "off", "fade"):
            p = type("P", (), {"kind": kind, "name": "N", "more": more, "at": -1.0})
            assert len(K.FRESING_OT_key_add.description(None, p)) > 20


def test_cards_and_music_at_the_playhead(media):
    sc, a = media, film(media)
    assert not extras(sc)
    assert add(sc, "CARD", "photo", "0", t=2.0) == (True, "photo from 2 s · 2 s")
    assert add(sc, "TITLE")[0] and add(sc, "ENDCARD")[0]
    ok, text = add(sc, "MUSIC", t=1.0)
    assert ok and a.music_on and a.music_start == pytest.approx(1.0 + a.fin_title_seconds)     # (s into the VIDEO)
    got = extras(sc)
    assert set(got) == {"Title card", "photo", "End card", "Music"}
    assert (got["Title card"].start, got["Title card"].end) == (-3.0, 0.0)
    assert (got["photo"].start, got["photo"].end) == (2.0, 4.0)
    assert got["End card"].start == pytest.approx(animation.length_seconds(a))
    assert (got["Music"].start, round(got["Music"].end, 2)) == (1.0, 5.0)                        # the file: 4 s
    a.video = "PNG"
    assert not extras(sc) and "only in MP4 videos" in add(sc, "CARD", "photo", "0", t=2.0)[1]
    a.video = "MP4"
    a.cards[0].path = "//gone.png"
    assert not add(sc, "CARD", "photo", "0", t=2.0)[0]
    assert add(sc, "TITLE", more="off")[0] and not a.fin_title_on
    assert not animation.is_stale(sc)                                                             # (no Build for any of it)


def test_a_label_during_one_step(media):
    sc, a = media, film(media)
    c = sc.fresing.callouts[1]
    ok, text = add(sc, "LABEL", "Hook", "1", t=4.0)
    assert ok and "only during" in text
    row = next(b for b in a.blocks if b.pose == "Reached")
    assert c.step == row.name == "Reached"
    from fresing_render.blender import callouts
    assert callouts.window_for(a, c) == pytest.approx((3.0, 6.0))
    assert (extras(sc)["Hook"].start, extras(sc)["Hook"].end) == (3.0, 6.0)
    ok, text = add(sc, "LABEL", "Hook", "1", t=9.0)
    assert not ok and "No step is at work at 9 s" in text and c.step == "Reached"
    assert add(sc, "LABEL", "Hook", "1:always", t=9.0)[0] and c.step == "" and "Hook" not in extras(sc)
    # two steps with one Label: a label could only find the first
    for b in a.blocks:
        b.name = "Same"
    a.blocks_index = 0
    ok, text = add(sc, "LABEL", "Hook", "1", t=4.0)
    assert not ok and "Two steps have the Label" in text


def test_drags(media):
    sc, a = media, film(media)
    add(sc, "CARD", "photo", "0", t=2.0)
    add(sc, "TITLE")
    add(sc, "ENDCARD")
    add(sc, "MUSIC", t=1.0)
    add(sc, "LABEL", "Hook", "1", t=4.0)
    d = drag(sc, "photo", 1.02)
    assert a.cards[0].start == 2.0 and d.ghost.ok                                 # nothing is written before the release
    assert next(b for b in d.ghost.extras if b.label == "photo").start == 3.0      # (lands on the key at 3 s)
    assert d.finish() == ("photo · 3 s – 5 s · 2 s", True) and a.cards[0].start == 3.0
    assert drag(sc, "photo", 1.5, C.END).finish()[1] and a.cards[0].duration == pytest.approx(3.5)
    drag(sc, "photo", -9.0, C.END).finish()
    assert a.cards[0].duration == pytest.approx(0.2)
    drag(sc, "photo", -9.0).finish()
    assert a.cards[0].start == 0.0
    assert drag(sc, "Title card", -2.0, C.START).finish()[1] and a.fin_title_seconds == pytest.approx(5.0)
    assert extras(sc)["Music"].start == pytest.approx(-1.0)                       # it starts 4 s into the video, as set
    drag(sc, "Title card", 9.0, C.START).finish()
    assert a.fin_title_seconds == pytest.approx(0.5)
    text, changed = drag(sc, "Title card", 1.0).finish()
    assert "drag its left end" in text and not changed
    drag(sc, "End card", 1.0, C.END).finish()
    assert a.fin_end_seconds == pytest.approx(4.0)
    drag(sc, "Music", -30.0).finish()
    assert a.music_start == 0.0
    d = drag(sc, "Hook", 1.0)                                                      # over the first pose's move
    assert "only during Lifted" in d.ghost.words and d.finish()[1] and sc.fresing.callouts[1].step == "Lifted"
    d = drag(sc, "Hook", 30.0)
    assert not d.ghost.ok and not d.finish()[1] and sc.fresing.callouts[1].step == "Lifted"
    d = drag(sc, "photo", 2.0)
    a.cards[0].duration = 1.0                                                      # (an undo, or typed meanwhile)
    assert d.finish() == (O.GONE, False)
    d = drag(sc, "photo", 2.0)
    d.cancel()
    assert a.cards[0].start == 0.0


def test_x_takes_it_off(media):
    sc, a = media, film(media)
    add(sc, "CARD", "photo", "0", t=2.0)
    add(sc, "TITLE")
    add(sc, "ENDCARD")
    add(sc, "MUSIC", t=1.0)
    add(sc, "LABEL", "Hook", "1", t=4.0)
    for label in ("photo", "Title card", "End card", "Music", "Hook"):
        ok, text = X.take_off(sc, a, extras(sc)[label].index)
        assert ok and text and label not in extras(sc)
        assert X.how({"photo": X.CARD, "Hook": X.LABEL, "Music": X.MUSIC}.get(label, X.TITLE))
    assert not (a.cards[0].enabled or a.fin_title_on or a.fin_end_on or a.music_on or sc.fresing.callouts[1].step)
    assert len(a.cards) == 1 and len(a.blocks) == 2


def test_the_time_line_draws_and_finds_them(media):
    sc, a = media, film(media)
    add(sc, "CARD", "photo", "0", t=2.0)
    reg = Region()
    lay, _view, _bars = anim_bars.layout(reg, sc, a)
    p = lay.extras[0]
    h = anim_bars.hit_at(reg, sc, p.x0 + 8, (p.y0 + p.y1) / 2)
    assert h[1].bar.label == "photo" and h[2] == C.BODY
    assert O._hover_why(sc, a, h[1].bar.index, C.BODY).startswith("drag it in time")
    small = anim_bars.layout(Region(height=60), sc, a)[0]
    assert small.unseen == 1 and not small.hidden
    sc.fresing.bars_view = "MOVES"
    assert not anim_bars.layout(reg, sc, a)[0].extras


def test_music_ghost_shrinks_and_grows_with_the_room_left(media):
    sc = media
    assert add(sc, "MUSIC", t=1.0)[0]
    for by, expected in ((4, (5, 6)), (-4, (1, 5))):
        d = drag(sc, "Music", by)
        bar = next(b for b in d.ghost.extras if b.label == "Music")
        assert d.finish()[1]
        saved = extras(sc)["Music"]
        assert (saved.start, saved.end) == pytest.approx(expected)
        assert (bar.start, bar.end) == pytest.approx(expected)
    assert add(sc, "ENDCARD")[0]
    d = drag(sc, "Music", 6)
    assert d.now.end == pytest.approx(9) and d.finish()[1]
    d = drag(sc, "Music", 3)
    assert all(b.label != "Music" for b in d.ghost.extras)
    assert d.finish()[1] and "Music" not in extras(sc)
