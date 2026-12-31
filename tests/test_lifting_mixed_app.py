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


def both_set(spreader, slings, points, **round_part):
    """``slings`` web slings then ``points`` chains, each on its own padeye / place (``ports``)."""
    ports = round_part.get("ports", tuple(range(slings + points)))
    g = LS.Graph()
    top = g.add("crane_hook")
    up = g.add("spreader", ref=spreader) if spreader else g.add("quad_set", wll=8.0, mass=6.0)
    g.link(top, up)
    for i in range(slings):
        w = g.add("web_sling", wll=2.0, length=round_part.get("web", 4.0))
        r = g.add(LS.ROUND_PART, name=chr(65 + i), hitch=round_part.get("hitch", "choke"), wraps=1, turn=0.0, pads=True)
        g.link(up, w, ports[i]), g.link(w, r)
    for i in range(points):
        c = g.add("web_sling", wll=2.0, length=round_part["strap"]) if "strap" in round_part else \
            g.add("chain", grade=8, diameter=10, length=4.0, shorten_links=0)
        s = g.add("shackle", wll=2.0, style="bow", pin="safety")
        p = g.add("lift_point", name=str(i + 1))
        g.link(up, c, ports[slings + i]), g.link(c, s), g.link(s, p)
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
    for nid, x in zip(LW.end_ids(g), x_round if isinstance(x_round, tuple) else (x_round,)):
        LW.pick_ray(sc, ld, nid, (x, y, z + 1.0), (0.0, 0.0, -1.0))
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
    leg = next(o for o in got.spreader if o.name.endswith("Leg 1") and "Top" not in o.name)
    assert len(leg.data.materials) > 1, "a plain chain: no coupling link on its pin (task 0825b)"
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


def _hang(sc, c, ld):
    _b, BL, RG, _LW, _l = WR._m()
    a = BL.hook_to(sc, c, BL.above_load(sc, ld, rigging=True, crane=c), ld)
    assert a.ok, a.reason
    return RG.hang(sc, c, ld), RG.result(ld)


def _vertical(r):
    """The load's own legs' vertical forces (N): what holds it."""
    low = [lg for lg in r["legs"] if not lg["name"].startswith("top ")]
    return sum(lg["force"] * math.cos(math.radians(lg["angle"])) for lg in low)


def test_two_points_and_two_slings_under_a_frame(model):
    """The Done-when list's: LF-20, four supports; window = list = plan, and no milder than the rule."""
    _b, BL, RG, LW, _l = WR._m()
    from fresing_render.blender import gear_rating as RT, gear_window as GW, lifting_plan as LP
    # both slings from the padeyes at one end (one each side of the narrow beam), the lift points' chains at the other
    assert [e[0] > 0 for e in RG.gear("builtin:LF-20").bottom] == [True, False, False, True]
    g = both_set("builtin:LF-20", 2, 2, web=5.0, ports=(0, 3, 1, 2))
    sc, c, ld, beam = rig(model, g, (1.7, 1.5), [(-1.6, 0.12), (-1.6, -0.12)])
    GW.set_load(ld)
    got = GW.put_on(bpy.context, ld)
    assert got.tilt < 3.0
    assert {f"Shackle {k}" for k in "12"} <= {o.name.split("Beam ", 1)[-1] for o in got.spreader}
    h, r = _hang(sc, c, ld)
    assert r["supports"] == 4 and len(r["wraps"]) == 2
    W = r["mass"] * core.G
    assert _vertical(r) == pytest.approx(W, rel=0.01)
    for lg in r["legs"]:
        if not lg["at_hook"]:
            assert lg["planned"] * math.cos(math.radians(lg["angle"])) >= W / 2 * 0.999, lg      # two carry from a spreader
    inp = RT.of(ld)
    assert inp.source == "hook" and not inp.assumed, inp.assumed
    rated = inp.rate()
    sheet = LP.gear_of(ld)
    assert f"{rated.rating / 1000:.2f}".rstrip("0") in sheet.summary, (rated.rating, sheet.summary)
    # the set's one number is the load by its hardest used item: no item of the plan's rows is used more
    top = max(x["use"] for ck in r["checks"] if ck["check"] == "C4" for x in ck["parts"] if x["use"] is not None
              and x["title"].startswith(("sling ", "shackle ")))
    assert inp.kg / rated.rating >= top * 0.999


def test_a_basket_and_a_point(model):
    _b, BL, RG, LW, _l = WR._m()
    from fresing_render.blender import gear_window as GW
    g = both_set(None, 1, 1, hitch="basket", web=5.0)
    sc, c, ld, beam = rig(model, g, -1.0, [(1.2, 0.0)])
    GW.set_load(ld)
    got = GW.put_on(bpy.context, ld)
    assert not got.blocked, got.words
    h, r = _hang(sc, c, ld)
    assert r["supports"] == 2 and len(r["legs"]) == 3                  # a basket is one support with two legs
    assert _vertical(r) == pytest.approx(r["mass"] * core.G, rel=0.01)
    names = {o.obj.name for o in ld.rig_objects}
    assert f"{RG.SLING}Beam 1" in names and f"{RG.SHACKLE}Beam 1" in names and f"{RG.LINK}Beam" in names


def test_a_strap_on_a_padeye_hangs_off_level_and_says_what_levels_it(model):
    _b, BL, RG, LW, _l = WR._m()
    from fresing_render.blender import gear_rating as RT, gear_window as GW, lifting_plan as LP
    g = both_set(None, 1, 1, web=3.0, strap=2.6)
    sc, c, ld, beam = rig(model, g, -1.0, [(1.2, 0.0)])
    GW.set_load(ld)
    got = GW.put_on(bpy.context, ld)
    assert not got.blocked, got.words                                  # allowed (the owner's answer)
    [said] = [(w, s) for w, s in got.words if "off level" in w]
    assert said[1] == "warn" and "on point 1 would level it" in said[0], said
    assert got.tilt > 1.0 and ld.points[0].length == pytest.approx(2.6)
    h, r = _hang(sc, c, ld)
    assert "would level it" in r["off_level"]
    assert _vertical(r) == pytest.approx(r["mass"] * core.G, rel=0.01)
    inp = RT.of(ld)
    assert "off level" in inp.off_level and RT.verdict(inp, inp.rate())[1] in ("warn", "bad")
    assert "off level" in LP.gear_of(ld).summary                        # on the plan sheet
    # the length it names does level it
    L = got.result.mixed.levels["1"]
    RG.remove(sc, ld)
    ld.points[0].length = L
    h, r = _hang(sc, c, ld)
    assert r["tilt"] < 0.6 and r["off_level"] == ""
    assert _vertical(r) == pytest.approx(r["mass"] * core.G, rel=0.01)
    assert RT.of(ld).not_checked and "own" in " ".join(RT.of(ld).not_checked)     # (not the set's own length: said)


@pytest.mark.parametrize("mode", ["RIGID", "EQUALISED", "DNV"])
def test_three_supports_are_never_milder_than_lift_points_only(model, mode):
    _b, BL, RG, LW, _l = WR._m()
    from fresing_render.blender import gear_rating as RT, gear_window as GW
    g = both_set(None, 1, 2, web=4.0)
    sc, c, ld, beam = rig(model, g, -1.0, [(1.4, 0.15), (1.4, -0.15)])
    ld.leg_mode = mode
    GW.set_load(ld)
    GW.put_on(bpy.context, ld)
    h, r = _hang(sc, c, ld)
    W, n = r["mass"] * core.G, 3
    least = {"RIGID": 0.5, "EQUALISED": 1 / 3, "DNV": 1.25 / 3}[mode] * W
    pts = [np.array(lg.bottom) for lg in h.legs]
    rule = core.multi_leg(r["mass"], pts, h.hook, mode=RG.multi_of(ld)).details["force"]
    for lg, f in zip(r["legs"], rule):
        assert lg["planned"] >= least / math.cos(math.radians(lg["angle"])) * 0.999
        assert lg["planned"] >= f * 0.99, (lg, f)
    assert _vertical(r) == pytest.approx(W, rel=0.01)
    inp = RT.of(ld)
    for x in inp.rate().rows:                                          # the window's use of each sling: the same or more
        if x.node in inp.pull:
            assert x.use * x.wll * core.G >= least * 0.999
    window, g = {x.node: x.use for x in inp.rate().rows}, LS.flatten(GW.graph(ld))
    for k, nid in enumerate(LW.points_of(ld), 1):                      # Rigging's row is C3's too, and the window's
        leg = next(y for y in LS.path_up(g, nid) if y in inp.pull)
        use = next(y["use"] for ck in r["checks"] for y in ck["parts"] if y["title"] == f"sling on point {k}")
        wll = r["mass"] / 2.1 if mode != "RIGID" else 0.0              # the marked rating: 2.1 x one leg up to 45 degrees
        assert use * next(x.wll for x in inp.rate().rows if x.node == leg) >= wll * 0.999
        assert window[leg] >= use * 0.999


def test_a_click_goes_to_the_hole_or_round_the_part(model):
    """Two padeyes' worth: the test beam has no hole, so a click takes the sling, then says what is missing."""
    _b, BL, RG, LW, _l = WR._m()
    from fresing_render.blender import gear_window as GW
    sc, c, ld, beam = rig(model, mixed_set(), (), [])
    GW.set_load(ld)
    bb = np.array([beam.matrix_world @ Vector(v) for v in beam.bound_box])
    ray = (Vector((-0.8, float(bb[:, 1].mean()), float(bb[:, 2].max()) + 1.0)), Vector((0, 0, -1)))
    assert GW.pick_ray(bpy.context, *ray) == ("A", "") and len(ld.wraps) == 1 and len(ld.points) == 0
    k, why = GW.pick_ray(bpy.context, *ray)
    assert k == 0 and why and len(ld.points) == 0


def test_a_model_update_keeps_both_and_a_gone_part_is_said(model):
    _b, BL, RG, LW, _l = WR._m()
    from fresing_render.blender import build, gear_window as GW
    sc, c, ld, beam = rig(model, mixed_set(), -0.8, [(1.1, 0.0)])
    GW.set_load(ld)
    GW.put_on(bpy.context, ld)
    h, r = _hang(sc, c, ld)
    new = beam.copy()
    beam.users_collection[0].objects.link(new)
    assert new.get(build.PROP_UID) == beam.get(build.PROP_UID) is not None
    notes = LW.after_model_update(sc, {beam[build.PROP_UID]: new})
    assert ld.points[0].obj == new and ld.wraps[0].obj == new and ld.points[0].length > 0, notes
    # the part leaves the model: said in words, no error, and Hang says the same
    notes = LW.after_model_update(sc, {})
    assert ld.points[0].obj is None and any("lift point 1 was on is gone" in n for n in notes), notes
    RG.after_model_update(sc, {})
    with pytest.raises(ValueError, match="gone|no longer"):
        RG.hang(sc, c, ld)


def test_only_one_kind_goes_the_old_way(model):
    """A set of slings round a part only has no ``mixed`` – every number as before (their own tests are unchanged)."""
    _b, BL, RG, LW, _l = WR._m()
    g = LS.round_part_set(2, "web_sling", wll=2.0, length=4.0)
    sc, c, ld, beam = rig(model, g, (-1.0, 1.0), [])
    res = LW.solve(sc, ld)
    assert getattr(res, "mixed", None) is None and LW.points_of(ld) == [] and RG.supports(ld) == 2
    h, r = _hang(sc, c, ld)
    assert "supports" not in r and "off_level" not in r
    assert len(ld.points) == 0 and bpy.ops.fresing.lifting_hang.poll()       # (the button was grey without lift points)


class _Layout:
    """Records the words a panel draws."""

    def __init__(self, said):
        self.__dict__["said"] = said

    def __setattr__(self, k, v):
        pass

    def __getattr__(self, k):
        def call(*a, **kw):
            for x in (*a, kw.get("text", "")):
                if isinstance(x, str):
                    self.said.append(x)
            return _Layout(self.said) if k in ("row", "column", "box", "split", "column_flow", "grid_flow") else _Op()
        return call


class _Op:
    pass


def test_rigging_says_both_kinds_and_the_tilt(model, monkeypatch):
    from fresing_render.blender import gear_window as GW, ui_lifting as UL
    g = both_set(None, 1, 2, web=3.0, strap=2.6)
    sc, c, ld, beam = rig(model, g, -1.0, [(1.2, 0.15), (1.2, -0.15)])
    GW.set_load(ld)
    GW.put_on(bpy.context, ld)
    _hang(sc, c, ld)
    said = []
    monkeypatch.setattr(UL, "wrap", lambda layout, context, text, **kw: said.append(text))

    class Panel:
        layout = _Layout(said)
    cls = next(v for v in vars(UL).values() if isinstance(v, type) and getattr(v, "bl_label", "") == "Rigging")
    cls.draw(Panel(), bpy.context)
    text = "\n".join(said)
    assert "2 lift points + 1 sling" in text and "3 / 4 legs" in text
    assert "off level" in text and "C4 sling on point 1" in text and "C4 shackle on point 2" in text, text


# ---- task 0656b: the invented spool with a padeye (test_mixed.step), by the clicks -----------------------------------

MIXED_STEP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "test_mixed.step")


def test_the_spool_model_is_the_same_in_the_extension():
    with open(MIXED_STEP, "rb") as a, open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                                        "fresing_render", "data", "test_mixed.step"), "rb") as b:
        assert a.read() == b.read(), "copy tests/data/test_mixed.step to fresing_render/data/"


def test_the_card_is_the_set_the_guide_says():
    from fresing_render.blender import ops_gear
    g = ops_gear.card_graph(LS.PADEYE_ROUND)
    assert (LS.PADEYE_ROUND, "Padeye + sling round a part") in [(n, t) for n, t, _k, _p in ops_gear.CARDS]
    assert len(GP.numbered(g)) == 1 and len(GP.round_parts(g)) == 1 and GP.refusal(g) == ""
    assert ops_gear.card_picture(LS.PADEYE_ROUND)[0] == LS.ROUND_PART


@pytest.mark.parametrize("beam", [False, True])
def test_the_spool_by_the_clicks(model, beam):
    """The tour's own steps: the card, the padeye's hole clicked through its middle, the pipe clicked, Put on, Hang."""
    from fresing_render.blender.tour_sets import lifting_mixed as TM
    sc = T._new(MIXED_STEP)
    c = T._crane(sc, at=(-5.0, 7.6, 0.0))
    TM.set_up_example(sc, c, beam=beam)
    TM._check_hung(sc, beam)


def test_a_taken_hole_and_a_full_set_are_said(model):
    from fresing_render.blender import gear_window as GW
    from fresing_render.blender.tour_sets import lifting_mixed as TM
    sc = T._new(MIXED_STEP)
    ld, _put = TM.set_up_example(sc, hang=False)
    ray = next(r for r in GW.hole_rays(TM.spool_part(sc, "PADEYE")) if 1.0 < r[2] < 100.0)
    c = np.array(ray[0])
    got, why = GW.pick_ray(bpy.context, (float(c[0]), float(c[1]) - 1.0, float(c[2])), (0.0, 1.0, 0.0))
    assert got == 0 and why == GP.already(1), why          # the hole has its point; no node is selected
    pipe = TM.spool_part(sc, "PIPE")
    bb = np.array([pipe.matrix_world @ Vector(v) for v in pipe.bound_box])
    got, why = GW.pick_ray(bpy.context, (0.4, float(bb[:, 1].mean()), float(bb[:, 2].max()) + 1.0), (0.0, 0.0, -1.0))
    assert got == 0 and why == GP.full_both(1, 1), why
    assert len(ld.points) == 1 and len(ld.wraps) == 1
