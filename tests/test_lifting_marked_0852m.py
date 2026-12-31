"""Task 0852m, from 0656a's report: three or more slings round a part with the "3 / 4 legs" rule "equalised" or "dnv" –
Rigging's C4 row left the set's marked rating (2.1 / 1.5 x one sling) out, the Lifting gear window has it."""

from __future__ import annotations

import pytest

bpy = pytest.importorskip("bpy")

import test_lifting_rigging as T  # noqa: E402

from fresing_render.core import lifting_set as LS  # noqa: E402

registered = T.registered


def _set(n, hitch):
    g = LS.Graph()
    top = g.add("crane_hook")
    ring = g.add("quad_set", wll=10.0, mass=4.0)
    g.link(top, ring)
    for _ in range(n):
        s = g.add("web_sling", wll=2.0, length=3.0 if hitch == "choke" else 6.0)
        e = g.add("round_part", hitch=hitch)
        g.link(ring, s)
        g.link(s, e)
    return g


SPOTS = ((-5.0, -0.8), (-5.0, 0.8), (-3.0, 0.0))             # (clear of the test model)


def _frame(mode, hitch):
    """Three round bars, 1 t together, in a triangle: each sling carries about a third, so the marking is what counts."""
    import math

    from mathutils import Matrix, Vector
    from fresing_render.blender import build, lifting as BL, lifting_rig as RG, lifting_wrap as LW
    sc = T._new()
    c = T._crane(sc, at=(-5.0, 7.6, 0.0))
    parts = []
    for k, (x, y) in enumerate(SPOTS):
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.1, depth=0.6)
        ob = bpy.context.object
        ob.name = f"BAR {k}"
        ob[build.PROP_KIND], ob[build.PROP_NAME] = "part", ob.name
        ob.matrix_world = Matrix.Translation(Vector((x, y, 0.1))) @ Matrix.Rotation(math.pi / 2, 4, "X")
        parts.append(ob)
    T._update()
    ld = BL.new_load(sc, parts, "Frame")
    ld.mass_mode, ld.mass_t, ld.source, ld.leg_mode = "ENTERED", 1.0, "ESTIMATE", mode
    ld.contingency = 1.0
    ld[RG.SET_KEY] = LS.as_graph(_set(3, hitch)).to_json()
    T._update()
    for nid, (x, y) in zip(LW.end_ids(LW._graph(ld)), SPOTS):
        LW.pick_ray(sc, ld, nid, (x, y, 1.0), (0.0, 0.0, -1.0))
    p = BL.above_load(sc, ld, rigging=True, crane=c)
    assert p is not None and BL.hook_to(sc, c, Vector(p) + Vector((0.0, 0.0, 0.3 if hitch == "choke" else 1.6)), ld).ok
    RG.hang(sc, c, ld)
    return sc, c, ld


@pytest.mark.parametrize("mode", ["EQUALISED", "DNV"])
@pytest.mark.parametrize("hitch", ["choke", "basket"])
def test_rigging_s_row_and_the_gear_window_say_the_same(registered, hitch, mode):
    from fresing_render.blender import gear_rating as GR, lifting_rig as RG, lifting_wrap as LW
    sc, c, ld = _frame(mode, hitch)
    r = RG.result(ld)
    kg = r["mass"]
    assert all(w["use"] for w in r["wraps"]), [(w["words"], w["checks"]) for w in r["wraps"]]
    row = max(w["use"] for w in r["wraps"])
    g = LW._graph(ld)
    _h, used = RG.solve(sc, c, ld)
    w = GR.from_wrapped(ld, g, used["wrap"], kg)
    got = LS.rate(g, w.angles, load=kg, lookup=RG.lookup(sc), hitch=w.hitch, multi=RG.multi_of(ld), pull=w.pull)
    assert got.rating, (got.words, w.angles, w.reds)
    window = max(got.row(n["id"]).use for n in g.nodes if n["kind"] == "web_sling")
    big = max(lg["angle"] for lg in r["legs"]) if hitch == "choke" else 0.0
    marked = kg / LS.multi_factor(3, big, mode.lower()) / r["wraps"][0]["wll"]
    assert row == pytest.approx(window, rel=0.01)
    assert row >= marked - 1e-6
