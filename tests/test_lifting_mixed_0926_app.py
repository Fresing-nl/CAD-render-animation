"""Task 0926: what the second AI's review of 0656a found, in Blender (as a Python module): a slack sling is amber in Rigging,
at Check and on the sheet; a sling with no shackle is drawn with none, the same by Put on the load and Hang on the hook; a
spreader kept in the project takes Put on, a drop on the canvas and the multi-crane walk."""

import json
import os
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_lifting_mixed_app as A  # noqa: E402
import test_lifting_rigging as T  # noqa: E402
import test_lifting_wrap_rigging as WR  # noqa: E402
from mathutils import Vector  # noqa: E402

from fresing_render.core import gear_points as GP  # noqa: E402
from fresing_render.core import lifting as core  # noqa: E402
from fresing_render.core import lifting_set as LS  # noqa: E402

registered, model = T.registered, WR.model
SLACK = "slack – it carries nothing"


# ---- 1: a slack sling ------------------------------------------------------------------------------------------------

def _second_sling(g, length):
    p = GP.numbered(g)[1]
    next(g.node(x) for x in LS.path_up(g, p) if g.kind(x) == "web_sling")["length"] = length
    return g


def _slack(model):
    """The review's: 0.85 t, a choke at -1 m, points at 1.2 and 1.6 m, the second one's sling 4 m."""
    _b, BL, RG, _LW, _l = WR._m()
    from fresing_render.blender import gear_window as GW
    sc, c, ld, beam = A.rig(model, _second_sling(A.both_set(None, 1, 2, web=3.0, strap=3.0), 4.0), -1.0,
                            [(1.2, 0.0), (1.6, 0.0)])
    GW.set_load(ld)
    got = GW.put_on(bpy.context, ld)
    h, r = A._hang(sc, c, ld)
    return sc, c, ld, got, h, r


def _says(row):
    [x] = [x for x in row["parts"] if x["title"] == "sling on point 2"]
    assert x["status"] == core.AMBER and x["message"] == SLACK, x
    assert row["status"] == core.AMBER and row["words"] == core.STATUS_WORDS[core.AMBER], row


def test_a_slack_sling_is_amber_everywhere(model, tmp_path):
    _b, BL, RG, _LW, _l = WR._m()
    from fresing_render.blender import lifting_path as LPA, lifting_plan as LP
    sc, c, ld, got, h, r = _slack(model)
    assert ("Point 2: its sling is " + SLACK, "warn") in got.words, got.words      # Put on said it already
    assert not next(lg for lg in r["legs"] if lg["name"] == "2")["taut"]
    row = next(x for x in r["checks"] if x["title"] == "Lift points")
    _says(row)                                                                       # Rigging
    _says(next(x for x in LPA.numbers(sc, c, ld).rig_checks if x["title"] == "Lift points"))         # Check
    # an older project: the row as it was written then, saved, opened again
    old = json.loads(ld.rig_result)
    o = next(x for x in old["checks"] if x["title"] == "Lift points")
    o.pop("rule", None)
    o["status"], o["words"] = core.OK, core.STATUS_WORDS[core.OK]
    next(x for x in o["parts"] if x["title"] == "sling on point 2")["status"] = core.OK
    ld.rig_result = json.dumps(old)
    path = str(tmp_path / "old.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    ld = bpy.context.scene.fresing.lifting.loads[0]
    assert ld.rig_state == "HUNG"
    _says(next(x for x in RG.result(ld)["checks"] if x["title"] == "Lift points"))
    assert LP.gear_of(ld).summary


# ---- 3: no shackle ---------------------------------------------------------------------------------------------------

def _bare(g):
    """The set without its lift points' shackles."""
    d = g.data()
    gone = {n["id"] for n in d["nodes"] if n["kind"] == "shackle"}
    under = {k["from"]: k["to"] for k in d["links"] if k["from"] in gone}
    d["nodes"] = [n for n in d["nodes"] if n["id"] not in gone]
    d["links"] = [{**k, "to": under.get(k["to"], k["to"])} for k in d["links"] if k["from"] not in gone]
    return LS.Graph(d)


def _verts(ob):
    return np.array([ob.matrix_world @ v.co for v in ob.data.vertices])


def _near(ob, at, n=np.array([0.0, 0.0, 1.0])):
    """How far the drawn piece goes below ``at`` within 0.12 m of it, and how near it comes."""
    V = _verts(ob) - at
    V = V[np.linalg.norm(V, axis=1) < 0.12]
    return (float((V @ n).min()), float(np.linalg.norm(V, axis=1).min())) if len(V) else (9.0, 9.0)


@pytest.mark.parametrize("case", ["hook", "hook3", "beam", "strap"])
def test_without_a_shackle_none_is_drawn_and_put_on_draws_what_hang_draws(model, case):
    _b, BL, RG, LW, _l = WR._m()
    from fresing_render.blender import gear_window as GW
    if case == "strap":
        g, xr, xp = A.both_set(None, 1, 1, web=3.0, strap=1.75), -1.0, [(1.2, 0.0)]
    else:
        ref, n, xr, xp, _p = A.CASES[case]
        g = A.mixed_set(ref, n)
    sc, c, ld, beam = A.rig(model, _bare(g), xr, xp)
    GW.set_load(ld)
    if case == "strap":
        ld.points[0].hole = 0.050
    got = GW.put_on(bpy.context, ld)
    assert not got.blocked, got.words
    assert all(p.shackle is None for p in got.result.mixed.points)
    T._update()
    names = {o.name.split("Beam ", 1)[-1] for o in got.spreader}
    assert not [x for x in names if x.startswith("Shackle")] and "Leg 1" in names, names
    hole = np.array(beam.matrix_world @ Vector(tuple(ld.points[0].co)))
    on = _near(next(o for o in got.spreader if o.name.endswith("Leg 1")), hole)
    GW.take_off(sc, ld)
    h, r = A._hang(sc, c, ld)
    T._update()
    drawn = {x.obj.name: x.obj for x in ld.rig_objects if x.obj is not None}
    assert not [x for x in drawn if x.startswith(RG.SHACKLE)], list(drawn)
    hole = np.array(beam.matrix_world @ Vector(tuple(ld.points[0].co)))
    hung = _near(drawn[f"{RG.SLING}Beam 1"], hole)
    # both go through the hole: their loop lies under its upper edge, within the hole
    for low, near in (on, hung):
        assert near < ld.points[0].hole / 2 + 1e-3 and -0.06 < low < 0.009, (on, hung)
    assert on[0] == pytest.approx(hung[0], abs=0.004)
    assert (f"{RG.LUG_SHACKLE}Beam 1" in drawn) == (case == "beam")          # the padeye's own shackle stays
    assert "shackle on point 1" not in {x["title"] for ck in r["checks"] for x in ck["parts"]}


def test_a_sling_that_does_not_go_through_the_hole_is_red_everywhere(model):
    _b, BL, RG, LW, _l = WR._m()
    from fresing_render.blender import gear_window as GW
    sc, c, ld, beam = A.rig(model, _bare(A.both_set(None, 1, 1, web=3.0, strap=1.75)), -1.0, [(1.2, 0.0)])
    GW.set_load(ld)
    ld.points[0].hole = 0.050
    assert not GW.put_on(bpy.context, ld).blocked
    GW.take_off(sc, ld)
    ld.points[0].hole = 0.018                              # (a 2 t web sling's eye, bunched, is thicker)
    got = GW.put_on(bpy.context, ld)
    assert [w for w, s in got.words if s == "bad" and "does not go through the hole" in w], got.words
    h, r = A._hang(sc, c, ld)
    row = next(x for x in r["checks"] if x["title"] == "Lift points")
    assert row["status"] == core.RED and "put a shackle between" in row["message"], row


def test_a_box_under_a_sling_without_a_shackle_keeps_its_lug(model):
    _b, BL, RG, LW, _l = WR._m()
    from fresing_render.blender import gear_window as GW
    sc = T._new(model)
    for ob in list(sc.objects):
        bpy.data.objects.remove(ob)
    ld = BL.new_box(sc, (4.0, 0.6, 0.6), 0.85, location=(0.0, 3.0, 0.0), name="Case")
    g = LS.Graph()
    ld[RG.SET_KEY] = LS.as_graph(_bare(A.both_set(None, 1, 1, web=5.5, strap=3.2))).to_json()
    g = GW.graph(ld)
    T._update()
    LW.pick_ray(sc, ld, LW.end_ids(g)[0], (-1.2, 3.0, 2.0), (0.0, 0.0, -1.0))
    p = ld.points.add()
    p.obj, p.node, p.co = ld.box, GP.numbered(g)[0], (1.2, 0.0, 0.6)
    GW.set_load(ld)
    got = GW.put_on(bpy.context, ld)
    names = {o.name.split("Case ", 1)[-1] for o in got.spreader}
    assert {"Lug 1", "Leg 1"} <= names and "Shackle 1" not in names, names
    GW.take_off(sc, ld)
    p.length = got.result.mixed.levels.get("1", p.length)
    c = T._crane(sc, at=(-5.0, 9.6, 0.0))
    A._hang(sc, c, ld)
    drawn = {x.obj.name for x in ld.rig_objects if x.obj is not None}
    assert f"{RG.SHACKLE}Case 1 lug" in drawn and f"{RG.SHACKLE}Case 1" not in drawn, drawn


# ---- 4: a spreader kept in the project -------------------------------------------------------------------------------

def _kept_beam(sc, name="Yard beam", src="builtin:SB-10") -> str:
    """``src`` kept in the project as an own piece (as Use once writes it): its ref."""
    from fresing_render.blender import lifting_rig as RG
    from fresing_render.core import lifting_own as LO
    row = sc.fresing.lifting.own_gear.add()
    data = json.loads(json.dumps(LS.default_lookup(src)))
    data["name"] = row.name = name
    row.data = LO.project_copy(data) if not isinstance(LO.project_copy(data), dict) else json.dumps(LO.project_copy(data))
    ref = LO.project_ref(name)
    assert RG.project_data(ref, sc)["rigging"]["bottom"]
    return ref


@pytest.mark.parametrize("case", ["mixed", "slings only"])
def test_a_spreader_kept_in_the_project_takes_put_on_and_hang(model, case):
    _b, BL, RG, LW, _l = WR._m()
    from fresing_render.blender import gear_window as GW
    out = {}
    for own in (False, True):
        g = A.mixed_set("builtin:SB-10") if case == "mixed" else WR._beam_set()
        xr, xp = (-2.0, [(2.0, 0.0)]) if case == "mixed" else ((-2.0, 2.0), [])
        sc, c, ld, beam = A.rig(model, g, xr, xp)
        if own:
            ref = _kept_beam(sc)
            ld[RG.SET_KEY] = ld[RG.SET_KEY].replace("builtin:SB-10", ref)
            assert ref in ld[RG.SET_KEY]
        GW.set_load(ld)
        got = GW.put_on(bpy.context, ld)
        assert not got.blocked, got.words
        h, r = A._hang(sc, c, ld)
        out[own] = r
    for a, b in zip(out[False]["legs"], out[True]["legs"]):
        assert a["name"] == b["name"] and a["force"] == pytest.approx(b["force"], rel=1e-3)
    assert out[False]["tilt"] == pytest.approx(out[True]["tilt"], abs=0.02)


def test_the_canvas_takes_a_drop_under_a_spreader_kept_in_the_project(model):
    from fresing_render.core import gear_layout as GL
    from fresing_render.blender import lifting_rig as RG
    sc, c, ld, beam = A.rig(model, A.mixed_set(), (), [])
    ref = _kept_beam(sc)
    g = A.mixed_set(ref)
    leaf = next(n["id"] for n in g.nodes if n["kind"] == "web_sling")
    g.remove(next(n["id"] for n in g.nodes if n["kind"] == LS.ROUND_PART))
    ok = GL.decide(g, leaf, LS.ROUND_PART, lookup=RG.lookup(sc))
    assert ok.ok, ok
    assert not GL.decide(g, leaf, LS.ROUND_PART).ok        # (without the project's own gear it cannot be known)
