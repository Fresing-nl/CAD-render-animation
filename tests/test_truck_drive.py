"""What drives a truck (task 0896a): which engine belongs where, what does not go together, the limits of every level, shafts from gearbox to every
driven axle, what turns, nothing cut into, and the same engines by themselves on a stand, a pallet, in the hook."""

SECS = 111      # until a run has recorded it (task 1022)
import itertools

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
from mathutils.bvhtree import BVHTree                                                      # noqa: E402

from fresing_render.core import vehicles as V                                             # noqa: E402
from fresing_render.core.vehicles import bake, drivelines_alone as A, kit, looks, modular, parts, truck_drive as TD, truck_frame as F   # noqa: E402

ENGINES, BOXES = F.modules("engine"), F.modules("gearbox")
MINE = ("engine", "engine_below", "gearbox", "shafts", "cooling", "cooling_below", "exhaust")


def truck(cab="long_square", **k):
    sp = V.new("truck", design="truck_" + cab)
    return V.change(sp, **k) if k else sp


def drive(sp):
    return V.design_of(sp).frame.layout(sp).drive


def model(sp, level="close", kinds=MINE):
    return [(p, modular.placed(modular.model_of(p, level, True, F.BUDGET), p)) for p in V.design_of(sp).frame.layout(sp).pieces() if p.kind in kinds]


# --------------------------------------------------------------------------------------------- which belongs where
@pytest.mark.parametrize("cab,choices,engine,box", [
    ("town", {}, "four_5", "automatic"), ("site", {"axles": "4x2", "body": "flat"}, "six_9", "auto_12"), ("site", {"axles": "6x2", "body": "flat"}, "six_11", None), ("long_round", {"body": "tractor"}, "six_13", "auto_12"),
    ("site", {"axles": "8x4"}, "six_13", "auto_12_retarder"), ("electric", {}, "electric", "motor"), ("old_bonnet", {}, "old_12", "manual"), ("long_square", {"permit": "yes"}, "v8_16", None),
    ("long_round", {"left": [], "right": [], "behind": ["hydrogen"]}, "fuel_cell", "motor"), ("long_round", {"left": ["gas"], "right": ["gas"]}, "gas_13", None)])
def test_the_usual_engine(cab, choices, engine, box):
    d = drive(truck(cab, **choices))
    assert d.engine.id == engine and (box is None or d.gearbox.id == box)


def test_a_chosen_engine_stays_when_it_fits():
    for e in ("six_11", "six_13", "six_16", "v8_16"):
        sp = truck(engine=e)
        assert drive(sp).engine.id == e and V.problems(sp) == []
    assert drive(truck(gearbox="manual")).gearbox.id == "manual"
    assert drive(truck("electric", engine="electric_axle")).gearbox.id == "axle_motors"


@pytest.mark.parametrize("cab,choices,words", [
    ("electric", {"engine": "six_13"}, "batteries"), ("long_round", {"engine": "electric"}, "traction batteries"), ("long_round", {"engine": "fuel_cell"}, "hydrogen"), ("long_round", {"engine": "gas_13"}, "gas bottles"),
    ("town", {"engine": "six_13"}, "too large"), ("electric", {"take_off": "pump"}, "motors of their own"), ("electric", {"gearbox": "manual"}, "its own gears"), ("old_bonnet", {"gearbox": "auto_12"}, "not behind this engine")])
def test_what_does_not_go_together_is_said(cab, choices, words):
    sp = {**truck(cab), **choices}
    said = V.problems(sp)
    assert any(words in s for s in said), said
    for f, x in choices.items():
        assert words in V.why_not(truck(cab), f, x)


def test_every_engine_and_gearbox_can_be_had():
    """Each option is reached on some truck, and nothing chosen makes a truck that is not all right."""
    # At the automatic payload the axle motors take a 4x2 over 18 t.
    # Also try the unladen tractor, as on the choice page.
    got = set()
    for cab, extra in (("long_square", {}), ("town", {}), ("old_bonnet", {}), ("electric", {}), ("electric", {"load": 0.}), ("long_round", {"left": ["gas"], "right": ["gas"]}), ("long_round", {"left": [], "right": [], "behind": ["hydrogen"]})):
        sp = truck(cab, **extra)
        for name in ("engine", "gearbox", "take_off"):
            for o in V.options(sp, name):
                q = V.change(sp, **{name: o.id})
                assert V.problems(q) == [] and q[name] == o.id
                got |= {(name, o.id), ("engine", drive(q).engine.id), ("gearbox", drive(q).gearbox.id)}
    assert {("engine", e.id) for e in ENGINES} | {("gearbox", g.id) for g in BOXES} | {("take_off", i) for i in ("auto", "none", "pump")} <= got


def test_a_pump_where_the_body_needs_one():
    assert drive(truck("site", body="tipper")).pump and not drive(truck("site", body="flat")).pump
    assert not drive(truck("site", body="tipper", take_off="none")).pump and drive(truck("site", body="flat", crane="loader")).pump


def test_a_heavier_engine_weighs_on_the_truck():
    assert drive(truck(engine="v8_16")).more == pytest.approx(.0 if drive(truck()).engine.id == "v8_16" else .305, abs=.01) and drive(truck()).more == 0
    e = lambda sp: V.design_of(sp).frame.layout(sp).empty                                         # noqa: E731
    assert e(truck(engine="v8_16")) == pytest.approx(e(truck()) + drive(truck(engine="v8_16")).more, abs=1e-6)


# --------------------------------------------------------------------------------------------- the shapes
@pytest.mark.parametrize("role,i", [("engine", e.id) for e in ENGINES] + [("gearbox", g.id) for g in BOXES], ids=lambda x: x)
def test_an_engine_keeps_its_limits_at_every_level(role, i):
    m = F.module(role, i)
    facts = {"colour": "blue", "condition": "clean", "rail": TD.RAIL, "tilt": 0.0, "lever": True, "open": True, "pump": False, "transfer": False, "under": False}
    n = {}
    for level in ("close", "near", "light"):
        q = modular.model_of(modular.Piece(m, modular.values(m, {}, facts), (0, 0, 0), kind=role), level, True, A.BUDGET)
        n[level] = kit.triangles(q.parts)
        assert all(np.isfinite(p.V).all() and p.mat in looks.KEYS for p in q.parts)
        if level == "close" and role == "engine" and not m.unit:          # it is as high, wide and deep as it says
            P = np.concatenate([p.V for p in q.parts if p.name.startswith(("ENGINE BLOCK", "OIL PAN", "VALVE COVER", "ROCKER COVER", "INTAKE LID"))])
            assert -m.deep - .05 < P[:, 2].min() < -m.deep + .06 and P[:, 2].max() < m.top + .05
            assert {"fan", "crank"} & set(q.doors) and all(d.how == "spin" for d in q.doors.values())
        if role == "gearbox" and i != "axle_motors" and level != "light":
            assert q.doors["flange"].pivot == pytest.approx((-m.length, 0, -m.low), abs=.002)
    assert n["close"] <= (60000 if role == "engine" else 18000) and n["near"] <= 4000 and n["light"] <= 150
    assert n["close"] > 3 * n["near"] and F.FAR["engine"] == F.FAR["gearbox"] == 0
    assert i in ("electric", "electric_axle", "fuel_cell") or role == "gearbox" or n["close"] > 40000


@pytest.mark.parametrize("state", ["used", "oily"])
def test_used_and_oily_change_the_look_only(state):
    a, b = (A.make(V.new("driveline", shown="six_11", engine_state=s), "near") for s in ("clean", state))
    assert len(a.parts) == len(b.parts) and all((p.V == q.V).all() for p, q in zip(a.parts, b.parts))
    assert sum(p.mat != q.mat for p, q in zip(a.parts, b.parts)) > 5


SETS = [m.id for m in F.modules("axles")]


@pytest.mark.parametrize("axles", SETS)
def test_shafts_reach_every_driven_axle(axles):
    for cab in ("site", "long_square"):
        try:
            sp = truck(cab, axles=axles)
            break
        except ValueError:
            continue
    lay = V.design_of(sp).frame.layout(sp)
    ms = {p.kind: m for p, m in model(sp, "near")}
    front = len(lay.axles.front)
    driven = [x for k, (x, _s, d, _t, _l) in enumerate(lay.xs) if d and k >= front]
    assert len([n for n in ms["shafts"].doors if n.endswith(".end")]) == len(driven) + sum(lay.axles.pulls)
    P = {n: np.concatenate([q.V for q in ms["shafts"].parts if q.node == n]) for n in ms["shafts"].doors}
    at = np.array(ms["gearbox"].doors["flange"].pivot)
    first = np.array(ms["shafts"].doors["shaft_feed" if lay.drive.remote else "shaft_1"].pivot)
    assert np.linalg.norm(at - first) <= .002
    if lay.drive.transfer and not lay.drive.remote:
        out = np.array(ms["gearbox"].doors["flange_front"].pivot)
        assert np.linalg.norm(out - ms["shafts"].doors["shaft_front"].pivot) <= .002
    for x in driven:                                                 # and one ends before every driven axle
        assert min(abs(q[:, 0].min() - (x + .315)) for q in P.values()) < .03
    assert ("shaft_front" in P) == any(lay.axles.pulls) == lay.drive.transfer
    if "shaft_front" in P:
        xs = [x for x, pull in zip(lay.axles.front, lay.axles.pulls) if pull]
        for k, x in enumerate(reversed(xs)):
            node = "shaft_front_2" if k else "shaft_front"
            assert abs(P[node + ".end"][:, 0].max() - (x - .315)) < .03


CUT = [("site", {"behind": ["stack"]}), ("long_square", {"right": ["silencer"], "engine": "v8_16"}), ("long_round", {}), ("site", {}), ("town", {}), ("old_bonnet", {}), ("electric", {}), ("long_square", {"engine": "v8_16", "axles": "6x4"}), ("long_square", {"axles": "8x4"}), ("long_round", {"gearbox": "automatic"})]
MEET = {("FLYWHEEL HOUSING", "BELL HOUSING"), ("TIMING COVER", "BELL HOUSING"), ("OUTPUT FLANGE", "PROPSHAFT FLANGE"), ("PROPSHAFT FLANGE", "DIFFERENTIAL"), ("WATER PIPE", "WATER HOSE"), ("CHARGE AIR PIPE", "CHARGE AIR HOSE"), ("CHARGE AIR PIPE", "HOSE CLAMP"), ("EXHAUST PIPE", "EXHAUST"),
        ("PROPSHAFT FLANGE", "DIFFERENTIAL FLANGE"), ("HIGH-VOLTAGE CABLE", "HIGH-VOLTAGE CABLE")}


@pytest.mark.parametrize("cab,choices", CUT, ids=lambda x: x if isinstance(x, str) else "")
def test_it_cuts_into_nothing_on_the_frame(cab, choices):
    """Measured on the Close-up shapes: no part of the drive stands in the frame, an axle, a tank or the body (hoses that end at the engine may touch)."""
    g = model(truck(cab, **choices), kinds=(*MINE, "rails", "axle", "thing", "body"))
    mine = [(p.kind, q) for p, m in g if p.kind in MINE for q in m.parts if len(q.T)]
    other = [(p.kind, q) for p, m in g if p.kind not in MINE for q in m.parts if len(q.T) and not q.name.endswith("HOSE")]
    trees, bad = {}, []
    box = {id(q): (q.V.min(0), q.V.max(0)) for _k, q in mine + other}
    tree = lambda q: trees.setdefault(id(q), None) or trees.__setitem__(id(q), BVHTree.FromPolygons(q.V.tolist(), q.T.tolist())) or trees[id(q)]       # noqa: E731
    for (k, a), (l, b) in itertools.chain(itertools.product(mine, other), itertools.combinations(mine, 2)):
        if k == l or (box[id(a)][0] > box[id(b)][1]).any() or (box[id(b)][0] > box[id(a)][1]).any() or (a.name, b.name) in MEET:
            continue
        n = len(tree(a).overlap(tree(b)))
        if n > 40:                                                    # (a bolt's edge, a clamp round a pipe)
            bad.append((k, a.name, l, b.name, n))
    assert bad == []


def test_under_a_closed_cab_only_what_shows():
    a, b = truck(), truck(engine_seen="whole")
    na, nb = ({q.name for p, m in model(sp) for q in m.parts} for sp in (a, b))
    assert "WATER TANK" in nb and "WATER TANK" not in na and "OIL PAN" in na
    P = np.concatenate([q.V for p, m in model(a) for q in m.parts])
    lay = V.design_of(a).frame.layout(a)
    assert P[:, 2].max() < lay.frame_z + lay.cab.engine_room


# --------------------------------------------------------------------------------------------- it turns
def test_the_moving_parts_turn_where_they_are():
    for sp in (V.new("driveline", shown="six_13", with_it="gearbox"), V.new("driveline", shown="v8_16"), V.new("driveline", shown="motor")):
        m = A.make(sp, "near", True)
        assert m.doors and set(m.doors) <= {p.node for p in m.parts}
        for n, d in m.doors.items():
            P = [p for p in m.parts if p.node == n]
            for q, r in zip(P, parts.opened(P, m.doors, {n: 1 / abs(d.far[0])})):
                assert np.abs(q.V - r.V).max() < 1e-6                 # a whole turn: as it was
            q, r = np.concatenate([p.V for p in P]), np.concatenate([p.V for p in parts.opened(P, m.doors, {n: .25 / d.far[0]})])
            away = lambda X: np.linalg.norm(np.cross(X - d.pivot, d.far[1:]), axis=1)                 # noqa: E731
            assert np.allclose(away(q), away(r), atol=1e-6) and np.abs(q - r).max() > .02


# --------------------------------------------------------------------------------------------- by itself
def test_every_choice_alone_stands_on_the_floor():
    k = V.get("driveline")
    for shown in k.field("shown").ids():
        for support in k.field("support").ids():
            sp = V.new("driveline", shown=shown, support=support)
            assert V.problems(sp) == [] and V.read(V.write(sp)) == sp
            s = V.design_of(sp).size(sp)
            m = A.make(sp, "near")
            z = np.concatenate([p.V for p in m.parts])[:, 2]
            lift = {"stand": 0, "pallet": 0, "none": 0, "hook": .9}[support]
            assert lift - .01 < z.min() < lift + .06 and s.height == pytest.approx(z.max(), abs=.002), (shown, support)


def test_a_lone_engine_with_all_that_belongs_to_it():
    sp = V.new("driveline", shown="six_13", with_it="all", on_box="both")
    kinds = [p.kind for p in A.pieces(sp)]
    assert kinds == ["engine", "gearbox", "cooling", "support"]
    assert "Only an engine" in V.why_not(V.new("driveline", shown="auto_12"), "with_it", "coolers")
    g = bake.bake(sp)
    assert len(g["near"]["T"]) <= 9000 and len(g["light"]["T"]) <= 500 and g["far"]["V"].size and g["meta"]["lamps"] == []


def test_it_stands_in_a_scene_and_its_fan_is_a_part(tmp_path):
    from fresing_render.blender import vehicles as B
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    whole = B.add(s, V.new("driveline", shown="six_9", support="pallet"))
    root = B.add(s, V.new("driveline", shown="six_9"), at=(3, 0, 0), parts=True)
    assert B.is_vehicle(whole) and B.spec(root)["shown"] == "six_9"
    fan = next(o for o in root.children if o.name.endswith(" fan"))
    bpy.context.view_layer.update()
    assert (fan.matrix_world.translation - root.matrix_world.translation).length > 1.0
    new = B.change(s, whole, shown="v8_16", support="hook")
    assert new["shown"] == "v8_16" and V.problems(new) == []


def test_the_exhaust_goes_on_to_what_is_there():
    run = lambda sp: drive(sp).run()                                                                  # noqa: E731
    assert run(truck("electric")) == () and run(truck("long_round")) == ()
    a, b = run(truck("site", behind=["stack"])), run(truck("long_square", right=["silencer"]))
    assert len(a) == len(b) == 6 and a[3] < -.7 and b[3] < -.9
    for sp in (truck("site", behind=["stack"]), truck("long_square", right=["silencer"])):
        g = model(sp, "close", ("exhaust", "thing"))
        P = np.concatenate([q.V for p, m in g if p.kind == "exhaust" for q in m.parts if q.name == "EXHAUST PIPE"])
        E = np.concatenate([q.V for p, m in g if p.kind == "thing" for q in m.parts if q.name == "EXHAUST"])
        assert min(np.linalg.norm(E - q, axis=1).min() for q in P[-40:]) < .05         # its end meets the other's pipe


def test_the_page_shows_every_choice():
    import os
    import sys
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    sys.path.insert(0, os.path.join(here, "tools"))
    try:
        import driveline_sheet as D
    finally:
        sys.path.pop(0)
    shown = [n for _t, _k, names in D.GROUPS for n in names.split()]
    assert sorted(shown) == sorted(D.P) and len(shown) == len(set(shown))
    k = V.get("driveline")
    for name, first in (("on_box", "on"), ("with_it", "with"), ("support", "support"), ("engine_colour", "colour"), ("engine_state", "state")):
        assert all(f"{first}_{o.id}" in D.P for o in k.field(name).options if o.id != "none" or name == "support")
    assert all(any(n.startswith(m.id) or n.endswith(m.id) for n in D.P) for m in (*ENGINES, *BOXES) if m.id not in ("electric",))
