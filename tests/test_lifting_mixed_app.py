"""Task 0656a: a set with a padeye's chain and a sling round the part – the gear window's Put on, Hang on the hook, to one
hook and under the built-in 4 m beam (Blender as a Python module, the invented tools/make_test_wrap.py)."""

import json
import math
import os
import sys
import time

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_lifting_rigging as T  # noqa: E402
import test_lifting_wrap_rigging as WR  # noqa: E402
from mathutils import Vector  # noqa: E402

from fresing_render.core import gear_points as GP  # noqa: E402
from fresing_render.core import lifting as core  # noqa: E402
from fresing_render.core import lifting_set as LS  # noqa: E402

registered, model = T.registered, WR.model


def mixed_set(spreader=None, points=1, chain=4.0, web=3.0):
    g = LS.Graph()
    top = g.add("crane_hook")
    if spreader:
        up = g.add("spreader", ref=spreader)
    else:
        up = g.add("quad_set" if points > 1 else "master_link", wll=6.0, mass=4.0)
    g.link(top, up)
    w = g.add("web_sling", wll=2.0, length=web)
    r = g.add(LS.ROUND_PART, name="A", hitch="choke", wraps=1, turn=0.0, pads=True)
    g.link(up, w, 0), g.link(w, r)
    for i in range(points):
        c = g.add("chain", grade=8, diameter=10, length=chain, shorten_links=0)
        s = g.add("shackle", wll=2.0, style="bow", pin="safety")
        p = g.add("lift_point", name=chr(65 + i))
        g.link(up, c, i + 1), g.link(c, s), g.link(s, p)
    return g


def rig(model, g, x_round, x_points):
    _b, BL, RG, LW, _l = WR._m()
    sc = T._new(model)
    beam = WR._part(sc, "BOX BEAM")
    ld = BL.new_load(sc, [beam], "Beam")
    ld.mass_mode, ld.mass_t, ld.source = "ENTERED", 0.85, "ESTIMATE"
    ld[RG.SET_KEY] = LS.as_graph(g).to_json()
    T._update()
    bb = np.array([beam.matrix_world @ Vector(c) for c in beam.bound_box])
    y, z = float(bb[:, 1].mean()), float(bb[:, 2].max())
    for nid in LW.end_ids(g):
        LW.pick_ray(sc, ld, nid, (x_round, y, z + 1.0), (0.0, 0.0, -1.0))
    inv = beam.matrix_world.inverted()
    for nid, (x, dy) in zip(GP.numbered(g), x_points):      # (the test model has no padeye: a hole 60 mm over its top)
        p = ld.points.add()
        p.obj, p.node = beam, nid
        p.co = tuple(inv @ Vector((x, y + dy, z + 0.06)))
        p.axis = tuple((inv.to_3x3() @ Vector((0, 1, 0))).normalized())
        p.hole, p.plate = 0.018, 0.016
    c = T._crane(sc, at=(-5.0, 9.6, 0.0))
    return sc, c, ld, beam


CASES = {"hook": (None, 1, -0.8, [(1.1, 0.0)], ["Shackle 1", "Leg 1", "Link"]),
         "hook3": (None, 2, -1.0, [(1.4, 0.15), (1.4, -0.15)], ["Shackle 1", "Leg 1", "Shackle 2", "Leg 2", "Link"]),
         "beam": ("builtin:SB-10", 1, -2.0, [(2.0, 0.0)], ["Shackle 1", "Leg 1", "Spreader", "Top leg 1", "Link"])}


@pytest.mark.parametrize("case", list(CASES))
def test_put_on_and_hang(model, case, capsys):
    _b, BL, RG, LW, _l = WR._m()
    from fresing_render.blender import gear_window as GW
    ref, n, xr, xp, pieces = CASES[case]
    sc, c, ld, beam = rig(model, mixed_set(ref, n), xr, xp)
    GW.set_load(ld)
    assert GP.refusal(GW.graph(ld)) == ""
    t = time.perf_counter()
    got = GW.put_on(bpy.context, ld)
    ms = (time.perf_counter() - t) * 1000
    assert not got.blocked, got.words
    assert got.tilt < 1.0
    names = {o.name.split("Beam ", 1)[-1] for o in got.spreader}
    assert set(pieces) <= names, names
    assert len(got.objects) == 1                                       # the sling round the beam
    T._update()
    # the drawn shackle stands at the picked hole, the leg reaches the shackle
    sh = next(o for o in got.spreader if "Shackle 1" in o.name)
    hole = np.array(beam.matrix_world @ Vector(tuple(ld.points[0].co)))
    V = np.array([sh.matrix_world @ v.co for v in sh.data.vertices])
    assert np.linalg.norm(V - hole, axis=1).min() < 0.03
    if os.environ.get("P0656_BLEND"):
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.environ["P0656_BLEND"], case + ".blend"), copy=True)
    GW.take_off(sc, ld)
    assert len(ld.rig_objects) == 0
    p = BL.above_load(sc, ld, rigging=True, crane=c)
    a = BL.hook_to(sc, c, p, ld)
    assert a.ok, a.reason
    t = time.perf_counter()
    h = RG.hang(sc, c, ld)
    ms2 = (time.perf_counter() - t) * 1000
    r = RG.result(ld)
    up = sum(lg.force * float((lg.top - lg.bottom)[2] / np.linalg.norm(lg.top - lg.bottom)) for lg in h.legs if lg.at_hook)
    sp = RG.spreader_of(ld)
    assert up == pytest.approx((r["mass"] + (sp.mass if sp else 0.0)) * core.G, rel=0.01)
    assert {"Lift points", "Slings round a part"} <= {x["title"] for x in r["checks"]}
    if case != "hook3":
        assert RG.check_hang(sc, c, ld)
    else:
        by = {lg["name"]: lg for lg in r["legs"]}
        assert by["1"]["planned"] == pytest.approx(
            r["mass"] * core.G / 2 / math.cos(math.radians(by["1"]["angle"])), rel=0.01)
    RG.remove(sc, ld)
    assert len(ld.rig_objects) == 0 and len(ld.points) == n and len(ld.wraps) == 1
    with capsys.disabled():
        print(json.dumps({case: {"put_on_ms": round(ms), "hang_ms": round(ms2), "rounds": got.result.mixed.rounds,
                                 "tilt": round(got.tilt, 2)}}))


def test_a_missing_hole_is_said_and_half_a_spreader_is_refused(model):
    _b, BL, RG, LW, _l = WR._m()
    from fresing_render.blender import gear_window as GW
    sc, c, ld, beam = rig(model, mixed_set(), -0.8, [])
    GW.set_load(ld)
    with pytest.raises(ValueError, match="Pick the hole of point 1"):
        GW.put_on(bpy.context, ld)
    g = mixed_set("builtin:SB-10")
    p = g.add("lift_point", name="B")
    hook = next(n["id"] for n in g.nodes if n["kind"] == "crane_hook")
    ml = g.add("chain", grade=8, diameter=10, length=4.0)
    g.link(hook, ml), g.link(ml, p)
    assert any("or none of them" in w for w in LS.problems(g, solving=True))
