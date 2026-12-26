"""Task 0655e (Lifting W4 P4) in the app: the box beam (0.85 t) under the built-in SB-10 in ONE web sling whose two ends
hang from the spreader's two padeyes – the button on the end's page, Put on the load (one wrap drawn up to both padeyes,
the beam level, both legs within 2 %), Take off, save and reopen, Rigging's Hang on the hook, the gear list; an old set's
text is not touched. Blender as a Python module on the invented ``tools/make_test_wrap.py`` model. The click and the undo
in the real app: ``tools/ui_test_gear_across.py``."""

from __future__ import annotations

import os
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_lifting_wrap_app as A  # noqa: E402
import test_lifting_wrap_rigging as R  # noqa: E402

from fresing_render.core import lifting as core  # noqa: E402
from fresing_render.core import lifting_gear_list as LIST  # noqa: E402
from fresing_render.core import lifting_set as LS  # noqa: E402

registered = A.registered
model = A.model


def one_sling(shackle=False, length=6.0):
    g = LS.Graph()
    sp = g.add("spreader", ref="builtin:SB-10")
    g.link(g.add("crane_hook"), sp)
    under = sp
    if shackle:
        under = g.add("shackle", wll=3.25, style="bow", pin="safety")
        g.link(sp, under, 0)
    leg = g.add("web_sling", wll=2.0, length=length)
    g.link(under, leg, None if shackle else 0)
    g.link(leg, g.add(LS.ROUND_PART, name="A", hitch="choke", wraps=1, turn=0.0, pads=True))
    return g


def _beam(tmp_path, model, shackle=False, x=0.0):
    sc = A._scene(tmp_path, model)
    g = one_sling(shackle)
    ld, beam = A._load(sc, "BOX BEAM", 0.85, g)
    _b, _GN, _BL, _RG, LW, _l = A._m()
    (nid,) = LW.end_ids(g)
    A._click_top(sc, ld, nid, beam, x)
    return sc, ld, beam, nid


def _press(nid, value):
    return bpy.ops.fresing.gear_end_set(node=nid, key="hitch", value=value)


def _legs(res):
    return [lg for lg in res.hang.legs if lg.name not in res.spreader.top_legs]


@pytest.mark.parametrize("shackle", (False, True))
def test_the_button_and_put_on_the_beam_hangs_level_from_both_padeyes(tmp_path, model, shackle):
    from fresing_render.blender import gear_window as GW
    sc, ld, beam, nid = _beam(tmp_path, model, shackle)
    _b, GN, _BL, _RG, LW, _l = A._m()
    text = ld[GN.KEY]
    assert _press(nid, "across") == {"FINISHED"} and "two padeyes" in GW.W["msg"], GW.W["msg"]
    g = GN.graph(ld)
    assert LS.across(g, nid) and LS.problems(LW.filled(g, ld)) == []
    again = ld[GN.KEY]
    assert _press(nid, "across") in ({"FINISHED"}, {"CANCELLED"}) and ld[GN.KEY] == again      # already so: nothing
    put = LW.put_on(sc, ld)
    res = put["result"]
    assert not put["blocked"], put["words"]
    a, b = _legs(res)
    assert res.hang.tilts[0] < 0.1 and abs(a.force - b.force) <= 0.02 * max(a.force, b.force)
    assert len(put["objects"]) == 1 and len(LW.drawn(ld)) == 1 and put["objects"][0].parent == beam
    assert sorted(o.name.removeprefix(f"FR gear {ld.name} ") for o in put["spreader"]) == \
        ["Link", "Spreader", "Top leg 1", "Top leg 2"]
    # each end at its own padeye, and the drawn sling reaches them both
    pe = A._padeyes_rest(res)
    tops = [np.asarray(t["point_rest"], float) for t in res.paths[0].tops]
    off = 0.0 if not shackle else res.plan["extra"][nid]
    for p in pe:
        assert min(np.linalg.norm(p - q) for q in tops) == pytest.approx(off, abs=0.002)
    ob = put["objects"][0]
    V = np.empty(len(ob.data.vertices) * 3, np.float32)
    ob.data.vertices.foreach_get("co", V)
    M = np.array(beam.matrix_world.inverted() @ ob.matrix_world)
    W = V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    To = np.array(beam.matrix_world.inverted())
    for q in tops:
        q = (To @ np.r_[q, 1.0])[:3]
        assert np.linalg.norm(W - q, axis=1).min() < 0.08
    # under the beam: the sling goes round its bottom
    zs = (np.c_[W, np.ones(len(W))] @ np.array(beam.matrix_world).T)[:, 2]
    from mathutils import Vector
    assert zs.min() < min((beam.matrix_world @ Vector(c)).z for c in beam.bound_box)
    LW.take_off(ld)
    assert not LW.drawn(ld) and not LW.drawn_spreader(ld)
    # back to a choke: the set's text as it was
    assert _press(nid, "choke") == {"FINISHED"}
    back, was = (LS.Graph.from_json(t).data() for t in (ld[GN.KEY], text))
    assert back["nodes"] == was["nodes"] and back["links"] == was["links"]


def test_what_it_cannot_do_is_said_and_changes_nothing(tmp_path, model):
    from fresing_render.blender import gear_window as GW
    sc, ld, pipe, g = A._pipe_load(tmp_path, model)
    _b, GN, _BL, _RG, LW, _l = A._m()
    text = ld[GN.KEY]
    assert _press(LW.end_ids(g)[0], "across") == {"CANCELLED"}
    assert "put a spreader above" in GW.W["msg"] and GW.W["bad"] and ld[GN.KEY] == text


def test_it_survives_a_save_and_a_reopen_and_an_old_set_is_not_touched(tmp_path, model):
    sc, ld, beam, nid = _beam(tmp_path, model)
    _b, GN, BL, RG, LW, _l = A._m()
    _press(nid, "across")
    old = BL.new_load(sc, [A._named(sc, "PIPE")[0]], "Old")
    old[GN.KEY] = LS.beam_round_part_set().to_json()
    LW.put_on(sc, ld)
    texts = {x.name: x[GN.KEY] for x in (ld, old)}
    f = str(tmp_path / "across.blend")
    bpy.ops.wm.save_as_mainfile(filepath=f)
    bpy.ops.wm.open_mainfile(filepath=f)
    sc = bpy.context.scene
    L = {x.name: x for x in sc.fresing.lifting.loads}
    assert {n: L[n][GN.KEY] for n in texts} == texts
    ld = next(x for n, x in L.items() if n != "Old")
    assert LS.across(GN.graph(ld), nid) and len(LW.drawn(ld)) == 1
    res = LW.solve(sc, ld)
    assert not res.blocked and res.hang.tilts[0] < 0.1
    assert "across two padeyes" in RG.wrap_rows(sc, ld)[0]
    # the next model update puts it on again: same result
    assert len(LW.put_on(sc, ld)["objects"]) == 1


def test_over_the_balance_point_moves_the_one_sling_under_the_cog(tmp_path, model):
    sc, ld, beam, nid = _beam(tmp_path, model, x=0.4)
    *_r, LW, _l = A._m()
    _press(nid, "across")
    with pytest.raises(ValueError, match="roll over"):    # 0.4 m beside the middle: it would tip out
        LW.solve(sc, ld)
    LW.balance(sc, ld, nid)
    res = LW.solve(sc, ld)
    assert not res.blocked and res.hang.tilts[0] < 0.6, LW.words(res)


def test_hang_on_the_hook_and_the_gear_list(model):
    _b, BL, RG, LW, _l = R._m()
    g = one_sling()
    from fresing_render.core import gear_layout as GL
    GL.put_across(g, LW.end_ids(g)[0])
    sc, c, ld, beam = R._beam_on_at40(model, g, xs=(0.0,))
    assert ld.rig_state == "HUNG" and RG.wrap_refusal(ld) == ""
    r = RG.result(ld)
    a, b = [lg for lg in r["legs"] if not lg["at_hook"]]
    assert r["tilt"] < 0.5 and a["force"] == pytest.approx(b["force"], rel=0.02)
    (w,) = r["wraps"]
    assert w["across"] is True and "across two padeyes" in w["words"] and w["words"] == RG.wrap_rows(sc, ld)[0]
    assert w["use"] == pytest.approx(0.85 * float(ld.contingency) / (2.0 * w["factor"]), rel=0.02)
    row = next(x for x in r["checks"] if x["title"] == "Slings round a part")
    assert row["status"] == core.AMBER                    # said: off the plumb, held at one place
    names = " ".join(i.label for i in LIST.gear(LS.Graph.from_json(ld[RG.SET_KEY]), lookup=RG.lookup(sc)).items)
    assert "across two padeyes" in names and "Spreader" in names, names
    hook_ob = RG._hook_motion(sc, c)
    for x in ld.rig_objects:
        assert x.obj.parent == (beam if LW.KEY in x.obj else hook_ob)
    assert RG.check_hang(sc, c, ld).startswith("Beam on ")
