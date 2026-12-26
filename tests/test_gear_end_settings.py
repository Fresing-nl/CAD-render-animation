"""Task 0604d (Lifting W3 P3; study 0504 picks 3 and 5, prep 0604): the settings of a "Round a part" end in the Lifting
gear window – hitch, wraps, the plane's turn (typed, ‹ 15° ›), the choke point, pads – each written into the set's text
through ``fresing.gear_end_set`` (one undo step each), Over the balance point, Pick the spot again, and the two cards.
Blender as a Python module on the invented ``tools/make_test_wrap.py`` pipe (written to a temporary folder until 0604f
commits it). The undo of each button is proved in the real app: ``tools/ui_test_gear_end.py``."""

from __future__ import annotations

import os
import subprocess
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import lifting_set as LS  # noqa: E402
from fresing_render.core import lifting_wrap as LWC  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture(scope="module")
def model(tmp_path_factory):
    out = tmp_path_factory.mktemp("wrap") / "test_wrap.step"
    subprocess.run([sys.executable, os.path.join(ROOT, "tools", "make_test_wrap.py"), str(out)], check=True,
                   capture_output=True)
    return str(out)


@pytest.fixture(scope="module", autouse=True)
def registered():
    os.environ["FRESING_LIFTING_UNDERSTOOD"] = "1"
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def _m():
    from fresing_render.blender import build, gear_nodes, gear_window, lifting, lifting_wrap, logic, ops_gear
    return build, gear_nodes, gear_window, lifting, lifting_wrap, logic, ops_gear


def _scene(tmp_path, step):
    _b, _GN, _GW, BL, _LW, _l, _o = _m()
    from fresing_render.blender import import_settings as IS, workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    IS.PENDING.clear()
    assert bpy.ops.fresing.import_step(filepath=step, quality="draft") == {"FINISHED"}
    BL.forget()
    bpy.context.view_layer.update()
    return sc


def _pipe_load(tmp_path, model, slings=1, xs=(0.0,), put=True):
    """A load = the pipe on a set of ``slings`` chokes; ``put``: every end clicked from above at the world x in ``xs``."""
    build, GN, _GW, BL, LW, logic, _o = _m()
    from mathutils import Vector
    sc = _scene(tmp_path, model)
    g = LS.round_part_set(slings, "round_sling", wll=2.0, length=4.0)
    pipe = next(o for r in build.model_roots(sc) for o in [r] + list(logic.descendants(r))
                if o.get(build.PROP_NAME) == "PIPE")
    ld = BL.new_load(sc, [pipe], "Pipe")
    ld.mass_mode, ld.mass_t, ld.source = "ENTERED", 1.15, "ESTIMATE"
    ld[GN.KEY] = g.to_json()
    bpy.context.view_layer.update()
    if put:
        bb = np.array([pipe.matrix_world @ Vector(c) for c in pipe.bound_box])
        y = float(bb[:, 1].mean())
        for nid, x in zip(LW.end_ids(g), xs):
            LW.pick_ray(sc, ld, nid, (x, y, float(bb[:, 2].max()) + 1.0), (0.0, 0.0, -1.0))
    return sc, ld, pipe, LW.end_ids(g)


def _node(ld, nid):
    return _m()[1].graph(ld).node(nid)


# ---------------------------------------------------------------------------------------------------------------------
# the settings

def test_each_setting_is_written_into_the_sets_text(tmp_path, model):
    sc, ld, _pipe, (a,) = _pipe_load(tmp_path, model, put=False)
    GN = _m()[1]
    f = bpy.ops.fresing.gear_end_set
    assert f(node=a, key="hitch", value="basket") == {"FINISHED"}
    assert _node(ld, a)["hitch"] == "basket" and '"hitch": "basket"' in ld[GN.KEY].replace("'", '"')
    assert f(node=a, key="wraps", value="2") == {"FINISHED"} and _node(ld, a)["wraps"] == 2
    assert f(node=a, key="turn", value="15") == {"FINISHED"} and _node(ld, a)["turn"] == 15.0
    assert f(node=a, key="turn", value="-30") == {"FINISHED"} and _node(ld, a)["turn"] == -30.0
    assert f(node=a, key="turn", value="375") == {"FINISHED"} and _node(ld, a)["turn"] == 15.0     # a full turn more
    assert f(node=a, key="choke_at", value="45") == {"FINISHED"} and _node(ld, a)["choke_at"] == 45.0
    assert f(node=a, key="choke_at", value="") == {"FINISHED"} and "choke_at" not in _node(ld, a)   # towards the hook
    assert f(node=a, key="pads", value="1") == {"FINISHED"} and _node(ld, a)["pads"] is True
    assert f(node=a, key="pads", value="0") == {"FINISHED"} and _node(ld, a)["pads"] is False
    # the set is still a good set: the core reads every choice
    assert LS.problems(_m()[1].graph(ld), solving=False) == []


def test_a_setting_that_does_not_change_says_nothing_and_a_wrong_one_says_why(tmp_path, model):
    sc, ld, _pipe, (a,) = _pipe_load(tmp_path, model, put=False)
    GN, GW, ops = _m()[1], _m()[2], _m()[6]
    text = ld[GN.KEY]
    assert ops.set_end(ld, a, "hitch", "choke") == "" and ld[GN.KEY] == text            # already choke
    assert ops.set_end(ld, a, "choke_at", "") == "" and ld[GN.KEY] == text            # no choke place to take away
    f = bpy.ops.fresing.gear_end_set
    for key, value, words in (("hitch", "cradle", "choke or basket"), ("wraps", "3", "1 or 2"),
                              ("turn", "a bit", "number of degrees"), ("pads", "maybe", "yes or no"),
                              ("colour", "red", "no setting")):
        assert f(node=a, key=key, value=value) == {"CANCELLED"}
        assert words in GW.W["msg"] and GW.W["bad"], (key, GW.W["msg"])
    assert ld[GN.KEY] == text                                                         # nothing written
    assert f(node="n999", key="hitch", value="basket") == {"CANCELLED"}
    assert "not a sling round a part" in GW.W["msg"]
    hook = next(n["id"] for n in _m()[1].graph(ld).nodes if n["kind"] == "crane_hook")
    assert f(node=hook, key="hitch", value="basket") == {"CANCELLED"}                   # a hook has no hitch


def test_a_setting_changes_the_words_and_takes_a_put_on_away(tmp_path, model):
    sc, ld, _pipe, (a,) = _pipe_load(tmp_path, model)
    _b, GN, GW, _BL, LW, _l, _o = _m()
    LW.put_on(sc, ld)
    assert len(ld.rig_objects) >= 1                                                    # the sling is drawn
    assert bpy.ops.fresing.gear_end_set(node=a, key="wraps", value="2") == {"FINISHED"}
    assert len(ld.rig_objects) == 0, "a changed setting leaves the old drawing behind"
    assert "twice" in GW.W["msg"] and "Put on the load" in GW.W["msg"]
    assert not GW.W["bad"]


def test_the_basket_of_a_chain_is_said_by_the_sets_own_words(tmp_path, model):
    """The window does not refuse a choice the core can say in words: the words page shows the core's problem."""
    sc, ld, _pipe, (a,) = _pipe_load(tmp_path, model, put=False)
    GN = _m()[1]
    g = GN.graph(ld)
    chain = g.parent(a)
    g.node(chain).update(kind="chain", diameter=10, grade=8, length=3.0)
    g.node(chain).pop("wll", None)
    GN.set_graph(ld, g, "test")
    assert bpy.ops.fresing.gear_end_set(node=a, key="hitch", value="basket") == {"FINISHED"}
    assert any("chain sling is not used in a basket" in p for p in LS.problems(GN.graph(ld), solving=False))


def test_the_buttons_are_refused_in_the_client_view(tmp_path, model):
    sc, ld, _pipe, (a,) = _pipe_load(tmp_path, model)
    GN = _m()[1]
    was, text = GN.lock_on, ld[GN.KEY]
    GN.lock_on = lambda: True
    try:
        for name, kw in (("gear_end_set", dict(node=a, key="hitch", value="basket")), ("gear_end_balance", dict(node=a)),
                         ("gear_end_repick", dict(node=a))):
            assert not getattr(bpy.ops.fresing, name).poll(), name
            with pytest.raises(RuntimeError):
                getattr(bpy.ops.fresing, name)(**kw)
        assert ld[GN.KEY] == text and len(ld.wraps) == 1
    finally:
        GN.lock_on = was


def test_every_button_is_one_undo_step_with_a_tooltip(tmp_path, model):
    for name in ("gear_end_set", "gear_end_balance", "gear_end_repick"):
        rna = getattr(bpy.ops.fresing, name).get_rna_type()
        assert rna.description and len(rna.description) > 40, name
    for cls in _m()[6].CLASSES:
        if cls.bl_idname.startswith("fresing.gear_end_"):
            assert "UNDO" in cls.bl_options, cls.bl_idname
    ops = _m()[6]
    for key, value in (("hitch", "basket"), ("wraps", "2"), ("turn", "-15"), ("turn", "0"), ("choke_at", ""),
                       ("choke_at", "30"), ("pads", "1"), ("pads", "0")):
        d = ops.FRESING_OT_gear_end_set.description(None, type("P", (), {"key": key, "value": value})())
        assert d and "{" not in d and not d.endswith("."), (key, value, d)


# ---------------------------------------------------------------------------------------------------------------------
# over the balance point, pick again, the cards

def test_over_the_balance_point_levels_the_two_chokes_through_the_button(tmp_path, model):
    sc, ld, pipe, (a, b) = _pipe_load(tmp_path, model, slings=2, xs=(-1.5, 1.2))      # B 0.3 m off the balance line
    _b, GN, GW, _BL, LW, _l, _o = _m()
    axis = np.array([1.0, 0.0, 0.0])
    before = abs(LWC.pitch_of(LW.solve(sc, ld).hang.poses[0], axis))
    co_a = tuple(ld.wraps[0].co)
    assert before > 1.0
    assert bpy.ops.fresing.gear_end_balance(node=b) == {"FINISHED"}
    after = abs(LWC.pitch_of(LW.solve(sc, ld).hang.poses[0], axis))
    assert after < 0.1, (before, after)                                                # within 0.1°
    assert tuple(ld.wraps[0].co) == co_a                                                 # only B moved
    assert "balance point" in GW.W["msg"] and "off level" in GW.W["msg"] and not GW.W["bad"]


def test_over_the_balance_point_says_why_it_cannot(tmp_path, model):
    sc, ld, pipe, (a,) = _pipe_load(tmp_path, model, put=False)
    GW = _m()[2]
    assert bpy.ops.fresing.gear_end_balance(node=a) == {"CANCELLED"}                    # no spot picked yet
    assert "Pick the spot" in GW.W["msg"] and GW.W["bad"]
    sc, ld, pipe, (a, b) = _pipe_load(tmp_path, model, slings=2, xs=(-1.5, 1.2))
    LW = _m()[4]
    assert bpy.ops.fresing.gear_end_balance(node="n404") == {"CANCELLED"}
    assert "Pick the spot" in GW.W["msg"]


def test_pick_the_spot_again_forgets_the_spot_and_keeps_the_settings(tmp_path, model):
    sc, ld, pipe, (a, b) = _pipe_load(tmp_path, model, slings=2, xs=(-1.5, 1.2))
    _b, GN, GW, _BL, LW, _l, _o = _m()
    assert bpy.ops.fresing.gear_end_set(node=b, key="hitch", value="basket") == {"FINISHED"}
    assert bpy.ops.fresing.gear_end_repick(node=b) == {"FINISHED"}
    assert LW.point_of(ld, b) is None and LW.point_of(ld, a) is not None and len(ld.wraps) == 1
    assert _node(ld, b)["hitch"] == "basket"
    assert GW.W["lit"] == b and "click the part" in GW.W["msg"]
    assert bpy.ops.fresing.gear_end_repick(node=ld.name) == {"CANCELLED"}                 # not an end


@pytest.mark.parametrize("card,n", (("round part", 1), ("2 round part", 2)))
def test_the_two_cards_start_a_set_of_slings_round_a_part(tmp_path, model, card, n):
    sc, ld, _pipe, _ids = _pipe_load(tmp_path, model, put=False)
    _b, GN, GW, _BL, LW, _l, ops = _m()
    titles = {c[0]: c[1] for c in ops.CARDS}
    assert titles[card] == ("Sling round a part" if n == 1 else "2 slings round a part")
    kind, node = ops.card_picture(card)                       # a picture for the strip (the stand-in or its own)
    assert kind and isinstance(node, dict)
    assert bpy.ops.fresing.gear_card(card=card) == {"FINISHED"}
    g = GN.graph(ld)
    ends = [x for x in g.nodes if x["kind"] == LS.ROUND_PART]
    slings = [x for x in g.nodes if x["kind"] == "round_sling"]
    assert len(ends) == n and len(slings) == n and (n == 1 or any(x["kind"] == "master_link" for x in g.nodes))
    assert all(e["hitch"] == "choke" and e["wraps"] == 1 and e["turn"] == 0.0 and e["pads"] is False for e in ends)
    assert LS.problems(g, solving=False) == []
    said = GN.STATE["msg"]
    assert "click the part" in said and "hole" not in said        # not the lift points' words
    # the cards' own Ctrl+Z is the card operator's step; the set's ends are the ones LW reads
    assert LW.end_ids(g) == [e["id"] for e in ends]
