"""The levels between Normal and Far (task 0885a): thinner shapes with the same outline, and which one a vehicle shows."""
from __future__ import annotations

import math

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render                                                          # noqa: E402
from fresing_render.blender import vehicles as B                               # noqa: E402
from fresing_render.core import vehicles as V                                  # noqa: E402
from fresing_render.core.vehicles import bake, kit, looks, modular, outline as O, thin, truck_frame as F      # noqa: E402


def ball(r=1.0, n=48, at=(0, 0, 0)):
    a = np.linspace(-math.pi / 2, math.pi / 2, n // 2)
    return kit.revolve("BALL", "body", [(max(r * math.cos(t), 0.0), r * math.sin(t)) for t in a], n).moved(t=at)


def box(size, at=(0, 0, 0), name="BOX", mat="body"):
    return kit.rbox(name, mat, size, at, 0, 0)


# --------------------------------------------------------------------------------------------- the check
def test_the_outline_check_sees_what_is_missing_and_what_sticks_out():
    whole = [box((4, 2, 1), (0, 0, .5)), box((.3, .3, .5), (1.5, 0, 1.25))]
    same = O.off(whole, [box((4, 2, 1), (0, 0, .5)), box((.3, .3, .5), (1.5, 0, 1.25))], "side")
    assert same.most < 1e-3
    gone = O.off(whole, whole[:1], "side")
    assert gone.short == pytest.approx(.5, abs=.01) and gone.out < 1e-3 and gone.at[1] == pytest.approx(1.5, abs=.02)
    spike = O.off(whole[:1], [*whole[:1], box((.2, .2, .4), (0, 0, 1.2))], "corner")
    assert spike.out > .25 and spike.short < 1e-3
    hair = O.off([*whole, box((.004, .004, 1), (0, 0, 1.5))], whole, "side")              # thinner than a pixel: nobody sees it
    assert hair.most < .006
    assert O.off(whole, [], "side").short == math.inf


# --------------------------------------------------------------------------------------------- the thinning
def test_a_round_thing_keeps_its_outline_and_a_flat_one_stays_flat():
    b = ball()
    assert kit.triangles([b]) > 700
    got = thin.fewer([b], 700, .01, .01)
    assert kit.triangles(got) <= 700 and O.off([b], got, "side").most < .02 and O.off([b], got, "corner").most < .02
    rough = thin.fewer([b], 60, .01, .01)                                     # far too few for that: coarser, never gone
    assert 0 < kit.triangles(rough) <= 60 and O.off([b], rough, "side").most < .15
    plate = [kit.rbox("PLATE", "body", (2, 1, .2), (0, 0, 1), .03, 3)]
    got = thin.fewer(plate, 40, .01, .01)
    assert kit.triangles(got) <= 40 and O.off(plate, got, "side").most < .015
    t = got[0].V[got[0].T]
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]) / 2
    a = np.linalg.norm(n, axis=1)
    assert a[n[:, 2] > .9999 * a].sum() > 1.7                          # of its 2 m² on top, still dead level


def test_a_thin_plate_becomes_a_sheet_on_the_side_one_sees():
    wall, sign = box((2, .5, 1), (0, 0, .5)), box((.25, .01, .2), (0, .255, .5), "SIGN", "white")
    got = thin.fewer([wall, sign], 13, .01, .01)
    s = next(p for p in got if p.name == "SIGN")
    assert len(s.T) == 2 and s.V[:, 1] == pytest.approx(.26, abs=1e-4)                     # outside, not in the wall
    n = np.cross(s.V[s.T[:, 1]] - s.V[s.T[:, 0]], s.V[s.T[:, 2]] - s.V[s.T[:, 0]])
    assert (n[:, 1] > 0).all() and (s.N[:, 1] > .9).all()


def test_what_nobody_sees_goes_first():
    case = box((2, 2, 2), (0, 0, 1))
    inside, bar = ball(.4, 40, (0, 0, 1)), box((.004, .004, 1), (0, 0, 2.5), "HAIR")
    assert {p.name for p in thin.fewer([case, inside, bar], 200, .01, .01)} == {"BOX"}
    pane = box((2, 2, 2), (0, 0, 1), "PANE", next(iter(looks.GLASS)))
    assert {p.name for p in thin.fewer([pane, inside], 900, .01, .01)} == {"PANE", "BALL"}           # one sees through glass …
    seat, crane = box((.5, .5, .5), (0, 0, 1), "SEAT"), box((.5, .5, .5), (3, 0, 1), "CRANE SEAT")
    assert {p.name for p in thin.fewer([pane, seat, crane], 900, .01, .01)} == {"PANE", "CRANE SEAT"}      # … but a seat only when it stands outside


def test_a_curtain_side_stays():
    """The trailer's CURTAIN went for the one round a bunk: every sample lay in its lowest row, behind the beam."""
    near = bake.model(V.new("semi_curtain"), "near", False)
    light = bake.model(V.new("semi_curtain"), "light", False, near)
    for m in (light, bake.model(V.new("semi_curtain"), "distant", False, light)):
        P = [p.V for p in m.parts if p.name == "CURTAIN"]
        assert len(P) == 2 and all(np.ptp(q[:, 0]) > 13 and np.ptp(q[:, 2]) > 2.6 for q in P)


def test_a_narrow_strip_keeps_its_ends():
    """A van's rub strip folded in at its edge: its corner ran 1 m along it, and there was a hole in the door."""
    x, w = np.array([0, .3, .6, 1.0]), .09
    ring = np.array([*[(q, 0) for q in x], *[(q, w) for q in x[::-1]]])
    V_ = np.concatenate([np.c_[ring[:, 0], np.zeros(8), ring[:, 1]], np.c_[ring[:, 0], np.full(8, .02), ring[:, 1]]])
    T = [t for i in range(8) for t in ((i, (i + 1) % 8, (i + 1) % 8 + 8), (i, (i + 1) % 8 + 8, i + 8))]
    T += [t for i in range(3) for t in ((8 + i, 9 + i, 14 - i), (8 + i, 14 - i, 15 - i))]
    for t in list(kit.collapsed(V_, T, [.03, .08, .14, .3], hem=np.full(16, .027)))[1:]:
        P = V_[np.unique(t)]
        assert all(np.linalg.norm(P[:, ::2] - c, axis=1).min() < .03 for c in ((0, 0), (1, 0), (0, w), (1, w)))


def test_a_disc_with_holes_becomes_a_closed_one_with_dark_spots():
    p = next(q for q in bake.model(V.new("van", design="van_draft"), "near", False).parts if q.node == "wheel_fr" and q.name == "RIM" and len(q.T) > 300)
    got = thin.fewer([p], 150, .013, .027)
    assert {q.name for q in got} == {"RIM", "RIM HOLES"} and kit.triangles(got) <= 150
    assert O.off([p], got, "side").most < .03
    n = [q for q in got if q.name == "RIM HOLES"][0].N
    assert (n[:, 1] < -.5).all()                                      # the right wheel looks to the right


def test_small_things_go_before_the_large_one_gets_coarse():
    b = ball(1.0, 48, (0, 0, 1))
    screws = [ball(.02, 16, (1.05 * math.cos(a), 1.05 * math.sin(a), 1)) for a in np.linspace(0, 6, 60)]
    for q in screws:
        q.name = "SCREW"
    got = thin.fewer([b, *screws], 700, .01, .01)
    assert kit.triangles(got) <= 700
    assert O.off([b], [p for p in got if p.name == "BALL"], "side").most < .03


def test_thinning_leaves_the_shape_it_got_alone_and_moving_parts_apart():
    door = kit.rbox("DOOR", "body", (1, .04, 1.4), (0, 1, 1), .01, 2)
    door.node = "door_fl"
    body = kit.rbox("BODY", "body", (3, 1.9, 2), (0, 0, 1), .1, 4)
    before = [(p.V.copy(), p.T.copy()) for p in (door, body)]
    got = thin.fewer([door, body], 60, .01, .01)
    assert {p.node for p in got} == {"door_fl", "body"}
    assert all((p.V == v).all() and (p.T == t).all() for p, (v, t) in zip((door, body), before))
    assert all(np.isfinite(p.V).all() and np.allclose(np.linalg.norm(p.N, axis=1), 1, atol=1e-3) for p in got)
    assert thin.fewer([], 10, .01, .01) == []


# --------------------------------------------------------------------------------------------- the frame
def one(kind):
    sp = V.new("truck")
    return next(p for p in F.FRAME.layout(sp).pieces() if p.kind == kind)


@pytest.mark.parametrize("kind,most", [("cab", .030), ("wheel", .012), ("thing", .035)])
def test_traffic_has_normal_s_outline(kind, most):
    p = one(kind)
    near = modular.model_of(p, "near", False, F.BUDGET)
    light = modular.model_of(p, "light", False, F.BUDGET, near)
    distant = modular.model_of(p, "distant", False, F.BUDGET, light)
    for view in O.VIEWS:
        assert O.off(near.parts, light.parts, view, .013).most < most, view
        assert O.off(near.parts, distant.parts, view, .04).most < 6 * most, view
    assert kit.triangles(near.parts) > kit.triangles(light.parts) > kit.triangles(distant.parts)
    assert [q.name for q in distant.lamps] == [q.name for q in near.lamps]


def test_a_wheel_looks_round():
    p = one("wheel")
    for level, corners in (("light", 18), ("distant", 11)):
        V_ = np.concatenate([q.V for q in modular.model_of(p, level, False, F.BUDGET).parts if q.name == "TYRE"])
        r = np.hypot(V_[:, 0], V_[:, 2])
        a = np.unique(np.degrees(np.arctan2(V_[:, 2], V_[:, 0]))[r > r.max() - .02].round(-1) % 360)
        assert len(a) >= corners, level


def test_a_module_may_draw_a_level_itself():
    seen = []

    def make(v):
        seen.append((v.level, v.close, v.near))
        return kit.Model([ball(.5 if v.near else .4)], None)
    m = F.Thing(id="t_levels", label="Test", make=make, distant=make) if hasattr(F, "Thing") else modular.Module("t_levels", "Test", make, distant=make)
    p = modular.Piece(m, modular.values(m, {}, {}), (0, 0, 0), kind="thing")
    own = modular.model_of(p, "distant", False, F.BUDGET)
    assert seen == [("distant", False, False)] and own.parts[0].V.max() == pytest.approx(.4, abs=.02)
    modular.model_of(p, "light", False, F.BUDGET)
    assert seen[1] == ("near", False, True)
    assert modular.most_of({"cab": (4, 3, 1200)}, "cab", "distant") == 200                # a frame that names three limits
    assert modular.most_of(F.BUDGET, "cab", "distant") == F.BUDGET["cab"][3]


def test_the_wheel_is_kept_with_all_its_levels(tmp_path):
    p = one("wheel")
    got = bake.cached_piece(p, F.BUDGET, 22, str(tmp_path))
    assert {"near", "light", "distant", "far", "meta"} <= set(got) and len(list(tmp_path.iterdir())) == 1
    again = bake.cached_piece(p, F.BUDGET, 22, str(tmp_path))
    assert (again["distant"]["V"] == got["distant"]["V"]).all()


# --------------------------------------------------------------------------------------------- in the project
@pytest.fixture(scope="module")
def shapes(tmp_path_factory):
    """The app switched on, and off again for the next file; each shape is made once for all tests here."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    B.FOLDER[0] = str(tmp_path_factory.mktemp("vehicles"))
    yield
    B.FOLDER[0] = None
    fresing_render.unregister()


@pytest.fixture
def scene(shapes):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.camera = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(sc.camera)
    sc.camera.data.lens = 35
    return sc


def old_group():
    """"FR vehicle detail" as every version up to 0885a made it: three shapes, no Distant."""
    ng = bpy.data.node_groups.new(B.GROUP, "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    for n in ("Near", "Light", "Far"):
        ng.interface.new_socket(n, in_out="INPUT", socket_type="NodeSocketObject")
    ng.interface.new_socket("Level", in_out="INPUT", socket_type="NodeSocketInt")
    for n, v in (("Near to", 25.0), ("Light to", 120.0)):
        ng.interface.new_socket(n, in_out="INPUT", socket_type="NodeSocketFloat").default_value = v
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    ng["fr_version"] = 3
    return ng


def shown(scene, ob):
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    return {i.object.original.get("fr_vehicle_part_level") for i in dg.object_instances if i.is_instance and i.parent and i.parent.original == ob} - {None}


def test_a_vehicle_from_before_stays_as_it_was(scene, monkeypatch):
    ng = old_group()
    old = bpy.data.objects.new("old", bpy.data.meshes.new("old"))
    scene.collection.objects.link(old)
    mod = old.modifiers.new(B.GROUP, "NODES")
    mod.node_group = ng
    for n in ("Near", "Light", "Far"):
        o = bpy.data.objects.new(n, bpy.data.meshes.new(n))
        o.data.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
        o["fr_vehicle_part_level"] = n.lower()
        B._slot(mod, n).value = o
    B.node_group()                                                      # another vehicle was added with this version
    assert bpy.data.node_groups[B.GROUP]["fr_version"] == B.DETAIL_VERSION and B._slot(mod, "Light to").value == 120
    for d, level in ((10, "near"), (60, "light"), (100, "light"), (130, "far"), (300, "far")):
        scene.camera.location = (d, 0, 0)
        assert shown(scene, old) == {level}, d
    monkeypatch.setattr(B, "_own_objects", lambda root: [old])
    B.set_level(old, "DISTANT")
    assert shown(scene, old) == {"light"}                               # it has none: the one before it


def test_a_new_vehicle_goes_through_all_levels(scene):
    for kw in ({}, {"parts": True}):
        v = B.add(scene, V.new("van"), **kw)
        obs = B._own_objects(v)
        for d, level in ((10, "near"), (60, "light"), (80, "distant"), (240, "distant"), (300, "distant" if kw else "far")):
            scene.camera.location = (d, 0, 1.5)
            got = set().union(*({n.split(":")[0] for n in shown(scene, ob)} for ob in obs))
            assert got == {level}, (kw, d)
        B.remove(scene, v)
