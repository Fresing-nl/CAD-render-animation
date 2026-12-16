"""Task 0572d: the Lead motions drop-down – only "Show in the menu" ones are listed (+ the "N more" line), ◆ on a
composite, stop chips that play to the stop (also in the Client view), Show every function skips hidden ones, a
multi-crane lift's master keeps its share bars and its event stops as chips, the draw reads only and is fast."""

import math
import os
import sys
import time

import pytest

import steady  # noqa: E402  (tests/steady.py, tasks 0745 / 0745b)

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import joints, lead_motions, tour, ui_lead_motions  # noqa: E402
from fresing_render.blender.lessons import crane  # noqa: E402
from fresing_render.core import lead_motions as core  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import steady  # noqa: E402  (task 0745)

HERE = os.path.dirname(__file__)
CRANE_A = os.path.join(HERE, "data", "test_crane_a.step")
DEG = math.radians


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture
def scene(tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft") == {"FINISHED"}
    tour._boom_joint(sc)
    crane._trolley(sc)
    return sc


class Lay:
    """A layout that writes down what was drawn: (call, args, kwargs, the returned Lay)."""

    def __init__(self, log):
        self.log = log
        self.ui_units_x = 0
        self.alignment = ""

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)

        def f(*a, **k):
            new = Lay(self.log)
            self.log.append((name, a, k, new))
            return new
        return f


def drawn(locked=False):
    log = []
    ui_lead_motions.draw_menu(Lay(log), bpy.context)
    return log


def labels(log):
    return [k.get("text", "") for n, a, k, _ in log if n == "label"]


def chips(log):
    return [(k.get("text"), o.index, o.stop, k.get("depress")) for n, a, k, o in log
            if n == "operator" and a and a[0] == "fresing.lead_play_to_stop"]


def family(sc):
    boom = lead_motions.add(sc, "Boom up", [core.Row("Boom", 0.0, DEG(30))])
    trol = lead_motions.add(sc, "Trolley out", [core.Row("Trolley", 0.0, 1.5, easing="LINEAR")])
    comp = lead_motions.add(sc, "Set up")
    lead_motions.add_child_row(sc, comp, "Boom up", 0.0, 60.0)
    lead_motions.add_child_row(sc, comp, "Trolley out", 40.0, 100.0)
    return boom, trol, comp


def test_only_show_in_the_menu_ones_are_listed_with_a_line_for_the_rest(scene):
    boom, trol, comp = family(scene)
    assert boom.in_menu and trol.in_menu and comp.in_menu               # a new lead motion is shown
    log = drawn()
    assert [t for t in labels(log) if t.endswith(("Boom up", "Trolley out", "Set up"))] == \
        ["Boom up", "Trolley out", "◆ Set up"]
    boom.in_menu = trol.in_menu = False
    log = drawn()
    names = labels(log)
    assert "Boom up" not in names and "Trolley out" not in names and "◆ Set up" in names
    assert "2 more not shown" in names
    assert any(n == "operator" and a[0] == "fresing.lead_edit" for n, a, _k, _ in log)


def test_the_diamond_marks_only_a_composite(scene):
    family(scene)
    names = labels(drawn())
    assert "◆ Set up" in names and "Boom up" in names and "◆ Boom up" not in names


def test_stop_chips_play_to_the_stop_and_the_pressed_one_is_where_the_slider_is(scene):
    boom, _t, _c = family(scene)
    lead_motions.set_stops(boom, [core.Stop("Stowed", 0.0), core.Stop("A very long stop name", 40.0)])
    i = list(scene.fresing.lead_motions).index(boom)
    c = chips(drawn())
    assert [x[0] for x in c] == ["Stowed", "A very long s…"]
    assert [x[2] for x in c] == ["Stowed", "A very long stop name"] and all(x[1] == i for x in c)
    assert [x[3] for x in c] == [True, False]
    assert bpy.ops.fresing.lead_play_to_stop(index=i, stop="A very long stop name") == {"FINISHED"}
    assert boom.position == pytest.approx(40.0)
    assert 0.0 < joints.get_value(joints.find(scene, "Boom")) < DEG(30)      # the model moved (its easing)
    assert [x[3] for x in chips(drawn())] == [False, True]
    assert bpy.ops.fresing.lead_play_to_stop(index=i, stop="gone") == {"CANCELLED"}


def test_the_chip_operator_is_allowed_in_the_client_view():
    from fresing_render.blender import lock
    assert "fresing.lead_play_to_stop" in lock.ALLOWED
    why = bpy.types.FRESING_OT_lead_play_to_stop.fr_client_view
    assert why and isinstance(why, str)


def test_show_every_function_skips_the_hidden_ones(scene):
    boom, trol, comp = family(scene)
    trol.in_menu = False
    assert bpy.ops.fresing.anim_add() == {"FINISHED"}
    anim = scene.fresing.animations[scene.fresing.animations_index]
    n = lead_motions.show_every_function(scene, anim)
    played = {b.lead for b in anim.blocks}
    assert n == 2 * 2 and played == {"Boom up", "Set up"}


def test_the_menu_draws_fast_with_many_lead_motions_and_reads_only(scene):
    boom, _t, _c = family(scene)
    for k in range(47):
        lm = lead_motions.add(scene, f"Extra {k}", [core.Row("Boom", 0.0, DEG(5))])
        lm.in_menu = k < 7                                               # 10 shown in all with the first three
    for lm in list(scene.fresing.lead_motions)[:5]:
        lead_motions.set_stops(lm, [core.Stop(f"Stop {j}", 10.0 * j) for j in range(6)])
    before = [(lm.name, lm.position, len(lm.stops), lm.in_menu) for lm in scene.fresing.lead_motions]
    drawn()
    got = {}

    def twenty():
        for _ in range(20):
            got["log"] = drawn()
    # task 0657a wrote it steady with processor time; task 0745b: this thread's processor time (Blender's idle threads
    # spin and count in process_time), best of 5 rounds of 20 draws, on the yardstick (0700's catch-up went
    # red 3 x at 5.6 – 6.0 ms clock on a busy runner; 1.0 ms here on 0.2.512 and on 15 Dec's main alike)
    took, y = steady.best(twenty, tries=5, clock=time.thread_time)
    ms = steady.scaled(took, y) / 20 * 1000.0
    log = got["log"]
    print(f"\nthe drop-down draws in {ms:.2f} ms (50 lead motions, 10 shown, 5 with 6 stops)")
    assert len(chips(log)) == 30
    assert ms < 5.0                                       # the brief's 1 ms is measured on the report's machine
    assert before == [(lm.name, lm.position, len(lm.stops), lm.in_menu) for lm in scene.fresing.lead_motions]


def test_a_lifts_master_keeps_its_share_bars_and_lists_its_event_stops_its_phases_hidden():
    from test_lifting_multi_app import _mods, _two_cranes_and_a_beam
    from fresing_render.core import lifting_multi as MM
    BL, RG, ML, LMA, _j = _mods()
    sc, c1, c2, ld, it = _two_cranes_and_a_beam()
    lift = ML.core_lift(sc, it, with_motions=False)
    pr = ML.propose(sc, it, MM.tandem_poses(lift, lift_by=1.5, travel=(0.0, 3.0), set_down=0.5))
    assert not pr.problems
    master = LMA.find(sc, it.master)
    log = drawn()
    names = labels(log)
    kids = [m for m in ML.generated(sc, it) if m.name != master.name]
    assert master.name in " ".join(names) and not any(k.name in names for k in kids)
    assert f"{len(kids)} more not shown" in names
    assert [x[2] for x in chips(log)] == [s.name for s in master.stops] and len(master.stops) >= 2
    assert any(n == "column" for n, *_ in log)                          # the share bars' column
