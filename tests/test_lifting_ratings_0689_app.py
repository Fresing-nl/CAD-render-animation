"""Task 0689 (row A of review 0667), the app's side – Blender as a Python module:

* slings #1 in Rigging: a basket's C4 use is the hung mass against factor × WLL (not the legs' tension sum);
* gear #1 / #2 in the Lifting gear window: the review's case B (4 legs, 5 t, CoG 0.4 / 0.2 m off) – Put on, the canvas,
  the sheet's gear list and the plan's C3 row agree on two legs carrying (before: 76 % green next to C3's 104 % red),
  the set is named "the 4 chain legs, two carry", and the project's "3 / 4 legs" rule Equal share gives the marking;
* slings #4: the words page asks each end's spot once, not every part mesh at every redraw.

The core's hand cases: ``test_lifting_ratings_0689.py``.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import test_lifting_rigging as T  # noqa: E402
import test_lifting_wrap_rigging as WR  # noqa: E402

from fresing_render.core import lifting_set as LS  # noqa: E402
from fresing_render.core import lifting_wrap as LWC  # noqa: E402

registered = T.registered
model = WR.model
G = 9.80665


def test_a_basket_s_c4_use_is_the_mass_it_lifts(model):
    """One 3 t web sling in a basket round the pipe (1.15 t × contingency 1.1 = 1265 kg). Hand: C4 use = 1265 kg /
    (factor × 3000 kg) – the factor (1.4 up to 45°) already holds the legs' angle."""
    _b, BL, RG, LW, _l = WR._m()
    g = LS.round_part_set(1, "web_sling", hitch="basket", wll=3.0, length=5.0)
    sc, c, ld, _pipe = WR._pipe_on_at40(model, g, xs=(0.0,))
    r = RG.result(ld)
    (w,) = r["wraps"]
    legs = r["legs"]
    beta = max(lg["angle"] for lg in legs)
    f = 2.0 if beta <= 5.0 else 1.4 if beta <= 45.0 else 1.0
    m = 1150.0 * 1.1
    assert w["factor"] == pytest.approx(f) and w["wll"] == pytest.approx(f * 3000.0)
    assert w["carried"] == pytest.approx(m, rel=0.002)
    assert w["use"] == pytest.approx(m / (f * 3000.0), rel=0.002)
    tension = sum(lg["force"] for lg in legs) / G
    assert tension > m * 1.001                      # the legs' sum (what was counted before) is larger
    c4 = next(x for x in r["checks"] if x["check"] == "C4")
    assert c4["use"] == pytest.approx(m / (f * 3000.0), rel=0.002)


def _case_b(mode="RIGID"):
    """The review's case B: card "4 legs" (chain 10 mm grade 8, 3.15 t a leg, made 3.5 m long; quad set 6.62 t) on a
    box 3.0 x 2.0 x 1.0 m, 5 t, CoG (+0.4, +0.2) m off its middle, points at the four top corners; put on."""
    from mathutils import Vector
    from fresing_render.blender import gear_nodes as GN, gear_window as GW, lifting as BL, lifting_rig as RG
    from fresing_render.core import gear_points as GP
    sc = T._new()
    c = T._crane(sc, "AT-100", (1.0, 12.0, 0.0))
    size = (3.0, 2.0, 1.0)
    ld = BL.new_box(sc, size, 5.0, location=(6.0, 0.0, 0.0), name="Box")
    ld.leg_mode = mode
    bpy.context.view_layer.update()
    mk = BL.ensure_marker(sc, ld)
    mk.location = Vector((0.4, 0.2, size[2] - 0.5))
    bpy.context.view_layer.update()
    sc.fresing.lifting.load_index = len(sc.fresing.lifting.loads) - 1
    GW.set_load(ld)
    assert bpy.ops.fresing.gear_card(card="4 legs") == {"FINISHED"}
    ld = GW.the_load()
    g = GN.graph(ld)
    for n in g.nodes:
        if n["kind"] == "chain":
            n["length"] = 3.5
    GN.set_graph(ld, g)
    ld = GW.the_load()
    box = ld.box
    for nid, (x, y) in zip(GP.numbered(GN.graph(ld)), [(1.5, 1.0), (-1.5, 1.0), (-1.5, -1.0), (1.5, -1.0)]):
        RG.add_point(sc, ld, box, np.array(box.matrix_world @ Vector((x, y, size[2]))))
        p = ld.points[len(ld.points) - 1]
        p.node, p.hole, p.plate, p.axis = nid, 0.040, 0.020, (0.0, 1.0, 0.0)
    assert bpy.ops.fresing.gear_put_on() == {"FINISHED"}, GW.W["msg"]
    return sc, c, GW.the_load()


def test_case_b_four_legs_off_centre_agree_with_c3(registered):
    from fresing_render.blender import gear_nodes as GN, gear_window as GW, lifting_plan as PL, lifting_rig as RG
    from fresing_render.core import lifting_gear_list as GL
    sc, c, ld = _case_b()
    put = GW._put(ld)
    beta = max(put["angles"].values())
    two = 2 * math.cos(math.radians(beta)) * 3150.0                  # hand: two legs carry
    assert put["rating"] == pytest.approx(two, rel=1e-4)
    assert 5000.0 / put["rating"] > 1.0                              # over 100 %: red, as C3
    words = [w for w, _s in GW.put_words(ld)]
    assert words[0].startswith("The set carries")                    # Put on's red line
    assert any("rated as two legs carrying it, as the plan's C3 row (8 Lifting plan > Rigging" in w for w in words)
    GN.solve(GN.graph(ld), ld)
    assert GN.STATE["summary_state"] == "bad"
    assert "limited by the 4 chain legs, two carry" in GN.STATE["summary"]
    assert "chain leg A" not in GN.STATE["summary"]
    gr = PL.gear_of(ld)
    rows = {r[0].replace(" (weakest)", ""): r for r in GL.rows(gr)}
    leg_use = 5000.0 / two
    assert rows["Chain leg 10 mm"][2] == f"{leg_use * 100:.0f} %"
    assert "limited by the 4 chain legs, two carry" in gr.summary
    # the plan's C3 row at the hang: the same rule (two legs carry) on the hang's own angles
    T._above(sc, c, ld, 4.5)
    RG.hang(sc, c, ld)
    info = PL.info(sc, c, ld, "x")
    c3 = next(x for x in info.rows if getattr(x, "id", None) == "C3")
    r = RG.result(ld)
    big = max(lg["angle"] for lg in r["legs"])
    assert c3.use == pytest.approx(5000.0 / (2 * math.cos(math.radians(big)) * 3150.0), abs=0.005)
    gr = PL.gear_of(ld)
    rows = {x[0].replace(" (weakest)", ""): x for x in GL.rows(gr)}
    assert float(rows["Chain leg 10 mm"][2].split()[0]) >= 100     # never greener than its C3 row


def test_case_b_with_equal_share_takes_the_marking(registered):
    """With the project's "3 / 4 legs" rule Equal share (equalisers fitted) C3 and the window both take the assembly's
    marking: 2.1 × 3.15 t = 6.62 t, 76 % at 5 t."""
    from fresing_render.blender import gear_nodes as GN, gear_window as GW
    _sc, _c, ld = _case_b("EQUALISED")
    assert GW._put(ld)["rating"] == pytest.approx(2.1 * 3150.0, rel=1e-6)
    GN.solve(GN.graph(ld), ld)
    assert GN.STATE["summary_state"] == "ok"
    assert "limited by the 4 chain legs" in GN.STATE["summary"] and "two carry" not in GN.STATE["summary"]


def test_the_words_page_reads_each_spot_once(model, monkeypatch):
    """slings #4: ``check_spots`` (drawn by the words page at every redraw) works each end's spot out once – a second
    and a third redraw read no mesh; a new file (``forget``) reads it again."""
    _b, BL, RG, LW, _l = WR._m()
    g = LS.round_part_set(2, "round_sling", hitch="choke", wll=2.0, length=3.0)
    _sc, _c, ld, _pipe = WR._pipe_on_at40(model, g, hang=False)
    calls = []
    real = LWC.spot_distance
    monkeypatch.setattr(LWC, "spot_distance", lambda *a, **k: calls.append(1) or real(*a, **k))
    LW.forget()
    assert LW.check_spots(ld) == []
    first = len(calls)
    assert first == 2                                   # two ends: one pass each
    LW.check_spots(ld)
    LW.check_spots(ld)
    assert len(calls) == first
    LW.forget()
    LW.check_spots(ld)
    assert len(calls) == 2 * first
