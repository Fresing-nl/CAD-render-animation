"""Task 0579d P1: the Screens window's "When" – the picked screen's Screen steps in the animation of 6 Animation.

Written from the brief (tasks/0579d-screen-step.md, P1): rows "When – in '<animation>'", "0:00  At the start: …", a row
per step (a time button m:ss that jumps there, its words, a remove X), the open step's fields under its row, "Add a step
at m:ss", "N more in other animations", a hint when nothing is built; add at the playhead in the active animation
(a new one when there is none); jump = the step's frame + picked in 6 Animation; remove = the steps after it move up,
the keys follow while built, the open step never points at another step. L3: no ``fr_client_view`` on the jump."""

import os
import types

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

import fresing_render  # noqa: E402
from fresing_render.blender import animation, build, ops_import, ops_screen_steps, props, screens  # noqa: E402
from fresing_render.core import screens as core  # noqa: E402

DECALS_A = os.path.join(HERE, "data", "test_decals_a.step")
VIDEO = os.path.join(ROOT, "tests", "data", "hmi_720p25.mp4")     # 300 frames, 25 fps
TOP = 5


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    ops_import._ROOT_OVERRIDE[:] = [str(tmp_path_factory.mktemp("cache"))]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()
    ops_import._ROOT_OVERRIDE[:] = []


@pytest.fixture(autouse=True)
def _clean():
    ops_screen_steps.OPEN.clear()
    ops_screen_steps.MARK[0] = None
    yield
    ops_screen_steps.OPEN.clear()
    ops_screen_steps.MARK[0] = None


def fresh(start="STANDBY"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=DECALS_A, quality="draft") == {"FINISHED"}
    sc = bpy.context.scene
    sc.render.fps, sc.render.fps_base = 25, 1.0
    p = sorted((o for o in build.iter_parts(sc) if o[build.PROP_NAME] == "PANEL"), key=lambda o: o[build.PROP_UID])[0]
    it = screens.add(p, TOP, (0.2, 0.15, 0.01), (0, 0, 1), video=VIDEO)
    it.start = start
    return sc, it


def anim_with(sc, name="Demo", steps=(), active=True):
    a = sc.fresing.animations.add()
    a.name, a.fps, a.tail = name, "25", 1.0
    if active:
        sc.fresing.animations_index = len(sc.fresing.animations) - 1
    for start, do, at, speed, key in steps:
        b = a.blocks.add()
        b.kind, b.start_rule, b.start, b.duration = "SCREEN", "AT", start, 0.0
        b.scr_key, b.scr_do, b.scr_at, b.scr_speed = key, do, at, speed
    return a


def curve(id_block, path):
    return next(fc for fc in screens._fcurves(id_block) if fc.data_path == path)


def state_at(it, f):
    ob = screens.objects_of(it)[0]
    return int(round(curve(ob, f'["{screens.STATE_PROP}"]').evaluate(f)))


class Rec:
    """A layout that records what is drawn, in order: ("label", text), ("op", idname, text, op), ("prop", name),
    ("hint", text) – ui.wrap / ui.hint draw labels too."""

    def __init__(self, out=None, alert=False):
        self.out = [] if out is None else out
        self.enabled = True
        self.active = True
        self.alert = alert
        self.scale_y = 1.0
        self.use_property_split = False
        self.use_property_decorate = False
        self.ui_units_x = 0

    def _child(self, *a, **kw):
        return Rec(self.out, self.alert)

    row = column = box = split = _child

    def label(self, text="", **kw):
        self.out.append(("label", text))

    def operator(self, idname, text="", **kw):
        op = types.SimpleNamespace()
        self.out.append(("op", idname, text, op, self.alert, kw.get("depress", False)))
        return op

    def prop(self, data, name, **kw):
        self.out.append(("prop", name))

    def separator(self, *a, **kw):
        pass

    def __getattr__(self, name):                                  # anything else a helper may call
        return lambda *a, **kw: Rec(self.out, self.alert)


def drawn(it):
    rec = Rec()
    ops_screen_steps.draw_when(rec, bpy.context, it)
    return rec.out


def labels(out):
    return [x[1] for x in out if x[0] == "label"]


def buttons(out, idname=None):
    return [x for x in out if x[0] == "op" and (idname is None or x[1] == idname)]


# ------------------------------------------------------------------------------------------------------------------
def test_add_puts_a_step_at_the_playhead_in_the_active_animation():
    sc, it = fresh()
    other = anim_with(sc, name="Other", active=False)
    a = anim_with(sc, steps=[(0.4, "PLAY", 0.0, 1.0, it.key)])
    sc.frame_set(1 + 37)                                          # 1.48 s
    n_other = len(other.blocks)
    assert bpy.ops.fresing.screen_step_add(key=it.key) == {"FINISHED"}
    assert len(a.blocks) == 2 and len(other.blocks) == n_other
    b = a.blocks[-1]
    assert b.kind == "SCREEN" and b.scr_key == it.key and b.start_rule == "AT"
    assert b.start == pytest.approx(1.48) and animation.frame_of(a, b.start) == 38
    assert a.blocks_index == 1
    assert ops_screen_steps.OPEN[it.key] == "Demo#1"              # its settings open under its row
    out = drawn(it)
    assert ("prop", "scr_do") in out


def test_add_makes_an_animation_when_there_is_none():
    sc, it = fresh()
    assert len(sc.fresing.animations) == 0
    out = drawn(it)
    assert "When" in labels(out) and "No animation yet: adding a step makes one" in labels(out)
    (add,) = buttons(out, "fresing.screen_step_add")
    assert add[2] == "Add a step at 0:00" and add[3].key == it.key
    sc.frame_set(51)
    assert bpy.ops.fresing.screen_step_add(key=it.key) == {"FINISHED"}
    assert len(sc.fresing.animations) == 1
    a = animation.active(sc)
    assert len(a.blocks) == 1 and a.blocks[0].kind == "SCREEN" and a.blocks[0].start == pytest.approx(2.0)
    assert a.blocks[0].scr_do == "PLAY" and a.blocks[0].scr_at == 0.0     # not built: play from 0:00


def test_add_while_built_moves_the_screen_at_once():
    sc, it = fresh()
    a = anim_with(sc, steps=[(0.4, "PLAY", 0.0, 1.0, it.key)])
    animation.bake(sc, a)
    assert sc.frame_end == 36 and state_at(it, 30) == core.VIDEO   # (0.4 s + 1 s tail: keys up to frame 36)
    sc.frame_set(26)                                              # playing here: the new step pauses
    assert bpy.ops.fresing.screen_step_add(key=it.key) == {"FINISHED"}
    assert a.blocks[-1].scr_do == "PAUSE"
    a.blocks[-1].scr_do = "OFF"
    assert state_at(it, 30) == core.OFF                           # the keys follow without a new Build
    assert state_at(it, 20) == core.VIDEO


def test_jump_moves_the_playhead_and_picks_the_step():
    sc, it = fresh()
    a = anim_with(sc, steps=[(2.0, "PAUSE", 0, 1, it.key), (1.0, "PLAY", 3.0, 1, it.key), (0.5, "OFF", 0, 1, "x")])
    other = anim_with(sc, name="Other")                          # the active one is another animation
    sc.fresing.animations_index = 1
    assert bpy.ops.fresing.screen_step_jump(anim=a.name, index=0, key=it.key) == {"FINISHED"}
    assert sc.frame_current == 51 and a.blocks_index == 0
    assert animation.active(sc) == a and other is not None        # picked in 6 Animation: its animation too
    assert ops_screen_steps.OPEN[it.key] == "Demo#0"
    assert bpy.ops.fresing.screen_step_jump(anim=a.name, index=1, key=it.key) == {"FINISHED"}
    assert sc.frame_current == 26 and a.blocks_index == 1
    assert bpy.ops.fresing.screen_step_jump(anim=a.name, index=9, key=it.key) == {"CANCELLED"}
    assert bpy.ops.fresing.screen_step_jump(anim="nope", index=0, key=it.key) == {"CANCELLED"}


def test_jump_is_not_in_the_client_view_and_moves_nothing_else():
    cls = bpy.types.FRESING_OT_screen_step_jump
    assert not hasattr(cls, "fr_client_view")                     # lead's L3
    assert "UNDO" not in cls.bl_options
    for name in ("FRESING_OT_screen_step_add", "FRESING_OT_screen_step_remove"):
        c = getattr(bpy.types, name)
        assert not hasattr(c, "fr_client_view") and "UNDO" in c.bl_options


def test_remove_shifts_the_steps_after_it_and_the_keys_follow_while_built():
    sc, it = fresh()
    k = it.key
    a = anim_with(sc, steps=[(0.4, "PLAY", 0.0, 1.0, k), (1.0, "OFF", 0, 1, k), (2.0, "PLAY", 1.0, 1.0, k),
                             (3.0, "PAUSE", 0, 1, k)])
    animation.bake(sc, a)
    assert state_at(it, 30) == core.OFF                           # 1.16 s: off
    a.blocks_index = 3                                            # the Pause is picked in 6 Animation
    ops_screen_steps.OPEN[k] = "Demo#3"
    assert bpy.ops.fresing.screen_step_remove(anim=a.name, index=1) == {"FINISHED"}
    assert [b.scr_do for b in a.blocks] == ["PLAY", "PLAY", "PAUSE"]
    assert a.blocks_index == 2 and a.blocks[a.blocks_index].scr_do == "PAUSE"    # still the Pause
    assert ops_screen_steps.OPEN[k] == "Demo#2"                   # the open step moved up with it
    assert sc.fresing.anim_baked == "Demo"
    assert state_at(it, 30) == core.VIDEO                         # the Off is gone: it plays on, keys rewritten
    # removing the open step closes it – it never opens the fields of the step that took its place
    assert bpy.ops.fresing.screen_step_remove(anim=a.name, index=2) == {"FINISHED"}
    assert k not in ops_screen_steps.OPEN
    assert ("prop", "scr_do") not in drawn(it)
    assert bpy.ops.fresing.screen_step_remove(anim=a.name, index=5) == {"CANCELLED"}


def test_remove_refuses_a_step_of_another_kind():
    sc, it = fresh()
    a = anim_with(sc, steps=[(0.4, "PLAY", 0.0, 1.0, it.key)])
    b = a.blocks.add()
    b.kind = next(k for k, *_r in props.BLOCK_KINDS if k != "SCREEN")
    assert bpy.ops.fresing.screen_step_remove(anim=a.name, index=1) == {"CANCELLED"}
    assert len(a.blocks) == 2


def test_remove_while_not_built_leaves_the_start_keys():
    sc, it = fresh(start="VIDEO")
    a = anim_with(sc, steps=[(1.0, "OFF", 0, 1, it.key)])
    assert state_at(it, 40) == core.VIDEO                         # not built: the start state
    assert bpy.ops.fresing.screen_step_remove(anim=a.name, index=0) == {"FINISHED"}
    assert len(a.blocks) == 0 and a.blocks_index == 0
    assert state_at(it, 40) == core.VIDEO


def test_the_rows_of_when():
    sc, it = fresh(start="VIDEO")
    it.start_at = 2.0
    a = anim_with(sc, steps=[(2.0, "PAUSE", 0, 1, it.key), (1.0, "PLAY", 3.0, 2.0, it.key),
                             (0.5, "OFF", 0, 1, "another screen")])
    animation.bake(sc, a)
    sc.frame_set(76)
    out = drawn(it)
    ls = labels(out)
    assert ls[0] == "When – in 'Demo'"
    assert ls[1] == "0:00  At the start: plays from 0:02"
    jumps = buttons(out, "fresing.screen_step_jump")
    assert [j[2] for j in jumps] == ["0:01", "0:02"]               # in time order, the other screen's step left out
    assert [(j[3].anim, j[3].index, j[3].key) for j in jumps] == [("Demo", 1, it.key), ("Demo", 0, it.key)]
    assert "play from 0:03 × 2" in ls and "pause" in ls
    removes = buttons(out, "fresing.screen_step_remove")
    assert [(r[3].anim, r[3].index) for r in removes] == [("Demo", 1), ("Demo", 0)]
    (add,) = buttons(out, "fresing.screen_step_add")
    assert add[2] == "Add a step at 0:03" and add[3].key == it.key
    assert not any("more in other" in t for t in ls)
    assert not any("Build & play" in t for t in ls)                # built: no hint
    # order: the heading, the start, the rows, then Add, then what may come and go
    i_add = out.index(add)
    assert all(out.index(j) < i_add for j in jumps)
    # nothing open yet; a jump opens that step's settings under its row
    assert ("prop", "scr_do") not in out
    assert bpy.ops.fresing.screen_step_jump(anim="Demo", index=1, key=it.key) == {"FINISHED"}
    out = drawn(it)
    j = buttons(out, "fresing.screen_step_jump")
    assert j[0][5] and not j[1][5]                                # the open one is drawn pressed
    i_open = out.index(("prop", "scr_do"))
    assert out.index(j[0]) < i_open < out.index(j[1])
    assert ("prop", "scr_at") in out and ("prop", "scr_speed") in out and ("prop", "start") in out
    assert "Lasts until the screen's next step" in labels(out)
    # a step picked otherwise in 6 Animation closes it (never the fields of another step)
    a.blocks_index = 0
    assert ("prop", "scr_do") not in drawn(it)


def test_the_open_step_always_has_its_one_line():
    """The panel stays still: the line under the open step is there with or without a problem."""
    sc, it = fresh()
    a = anim_with(sc, steps=[(1.0, "PICTURE", 0, 1, it.key)])
    animation.bake(sc, a)
    bpy.ops.fresing.screen_step_jump(anim="Demo", index=0, key=it.key)
    ls = labels(drawn(it))
    assert "has no still picture yet: it shows its standby picture" in ls     # one line (the screen is this one)
    a.blocks[0].scr_do = "PAUSE"
    ls2 = labels(drawn(it))
    assert "Lasts until the screen's next step" in ls2 and len(ls2) == len(ls)


def test_more_in_other_animations_and_the_hint_when_not_built():
    sc, it = fresh()
    a = anim_with(sc, steps=[(1.0, "PLAY", 0.0, 1.0, it.key)])
    other = anim_with(sc, name="Other", steps=[(0.2, "OFF", 0, 1, it.key), (0.4, "STANDBY", 0, 1, it.key)],
                      active=False)
    ls = labels(drawn(it))
    assert "2 more in other animations" in ls
    assert "Build & play to see these steps" in " ".join(ls)
    animation.bake(sc, other)
    ls = labels(drawn(it))
    assert "'Other' is built: the screen follows its steps." in " ".join(ls)
    animation.bake(sc, a)
    ls = labels(drawn(it))
    assert not any("Build & play" in t for t in ls) and "2 more in other animations" in ls


def test_no_steps_line_and_no_hint_without_steps():
    sc, it = fresh()
    anim_with(sc)
    ls = labels(drawn(it))
    assert "No steps: it shows its start the whole animation" in ls
    assert not any("Build & play" in t for t in ls)
    assert "0:00  At the start: standby" in ls


def test_a_disabled_step_says_so():
    sc, it = fresh()
    a = anim_with(sc, steps=[(1.0, "PAUSE", 0, 1, it.key)])
    a.blocks[0].enabled = False
    ls = labels(drawn(it))
    assert "pause (off)" in ls


def test_draw_when_makes_no_pass_over_the_files_screens(monkeypatch):
    """A redraw must never call screens.all_screens / find (227 / 109 ms at 100,000 objects)."""
    sc, it = fresh()
    a = anim_with(sc, steps=[(1.0, "PLAY", 0.0, 1.0, it.key), (2.0, "PAUSE", 0, 1, it.key)])
    animation.bake(sc, a)
    bpy.ops.fresing.screen_step_jump(anim="Demo", index=0, key=it.key)
    drawn(it)                                                     # (the kept maps filled once)

    def no(*a, **kw):
        raise AssertionError("a pass over the file's screens at a redraw")

    monkeypatch.setattr(screens, "all_screens", no)
    monkeypatch.setattr(screens, "find", no)
    for _ in range(3):
        out = drawn(it)
    assert len(buttons(out, "fresing.screen_step_jump")) == 2


def test_the_mark_draws_one_button_red():
    sc, it = fresh()
    anim_with(sc, steps=[(1.0, "PLAY", 0.0, 1.0, it.key), (2.0, "PAUSE", 0, 1, it.key)])
    ops_screen_steps.MARK[0] = 1
    out = drawn(it)
    red = [x for x in buttons(out) if x[4]]
    assert [(x[1], x[3].index) for x in red] == [("fresing.screen_step_jump", 1)]
    ops_screen_steps.MARK[0] = "add"
    red = [x for x in buttons(drawn(it)) if x[4]]
    assert [x[1] for x in red] == ["fresing.screen_step_add"]


def test_the_tooltips_say_what_it_does_first():
    for name in ("screen_step_add", "screen_step_jump", "screen_step_remove"):
        d = getattr(bpy.ops.fresing, name).get_rna_type().description
        assert d and "\n" not in d and d[0].isupper(), name
    assert bpy.ops.fresing.screen_step_jump.get_rna_type().description.startswith("Moves the playhead")
