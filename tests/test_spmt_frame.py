"""The self-propelled modular transporter (task 0889a): what fits, how it steers, its shapes within their limits, whole and in parts, in the scene."""
import math
import re

import bpy
import numpy as np
import pytest

import fresing_render
from fresing_render.blender import vehicle_pieces as P, vehicles as B
from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import modular, spmt, spmt_frame as F

SETS = [{}, {"lines": 2}, {"lines": 20, "trains": "two", "beside": "apart", "gap": 6.0}, {"type": "wide", "lines": 9, "trains": "one_half"}, {"type": "heavy", "lines": 12, "wheels": "cross"},
        {"type": "wide_single", "modules": ["4", ["spacer", {"length": 5}], "4"], "wheels": "crab"}, {"lines": 14, "pack_at": "ends", "wheels": "left"}, {"lines": 12, "pack_at": "bed", "marks": ["flags", "boards", "night"]}]


def new(**kw):
    return V.new("spmt", **kw)


def lay(**kw):
    return F.FRAME.layout(new(**kw))


def cloud(m):
    return np.concatenate([p.V for p in m.parts])


@pytest.mark.parametrize("kw", SETS, ids=str)
def test_what_is_ordinary_fits(kw):
    sp = new(**kw)
    assert V.problems(sp) == [] and V.read(V.write(sp)) == sp
    a = lay(**kw)
    size = a.size()
    P_ = cloud(F.make(sp, "near"))
    assert abs(P_[:, 2].min()) < .012 and P_[:, 0].min() > size.rear - .05 and P_[:, 0].max() < size.front + .05        # on the ground, as long as it says
    assert abs(P_[:, 1]).max() < size.width / 2 + .03
    assert [q.number for q in a.lines if q.side == 1 and q.train == 0] == list(range(1, a.lines_long + 1))


@pytest.mark.parametrize("kw,says", [({"lines": 60, "packs": 1}, "power pack"), ({"lines": 7, "modules": ["6"]}, "together, not 7"), ({"modules": ["spacer", "4"]}, "between two modules"),
                                     ({"lines": 200}, "from 2 to 100"), ({"height": 9.0}, "from"), ({"wheels": "spot", "height": 1.85, "lines": 12}, "touch at this bed height"), ({"pack_at": "ends", "packs": 1}, "takes at least two")])
def test_what_does_not_fit_is_said(kw, says):
    with pytest.raises(ValueError) as e:
        new(**kw)
    s = str(e.value)
    assert re.search(says, s) and (s[0].isupper() or s[0].isdigit()) and len(s) < 160


def test_a_later_choice_makes_room():
    """One and a half wide asks for the 3 m modules: they come, and it is said."""
    sp, said = V.change_said(new(), trains="one_half")
    assert V.problems(sp) == [] and F.FRAME.layout(sp).t.half and said


def test_every_wheel_points_at_one_middle():
    a = lay(lines=20, trains="two", beside="apart", gap=4.0, wheels="left", radius=45.0)
    x0, y0 = a.middle[0], 45.0
    for q in a.lines:
        c, s = math.cos(math.radians(q.turn)), math.sin(math.radians(q.turn))
        assert abs((x0 - q.x) * c + (y0 - q.y) * s) < .02
    assert all(abs(q.turn) == 90 for q in lay(lines=6, wheels="cross").lines)
    assert {round(q.turn) for q in lay(lines=6, wheels="crab", crab=25).lines} == {25}


@pytest.mark.parametrize("kind", F.USUAL)
def test_the_arm_reaches_the_ground_over_the_whole_stroke(kind):
    t = spmt.TYPES[kind]
    for h in (t.low, t.mid, t.high):
        _deg, back, down = spmt.swing(t, h)
        assert abs(h + down - t.r) < 1e-9 and abs(back) < 1.2
        V_ = cloud(F.make(new(type=kind, lines=2, height=round(h, 3), marks=[]), "near"))
        assert abs(V_[:, 2].min()) < .012, h


@pytest.mark.parametrize("kind", F.USUAL)
def test_shapes_keep_their_limits(kind):
    """Drawn within them, not cut down to them: a shape that is thinned looks blunt."""
    from fresing_render.core.vehicles import kit
    seen = set()
    for p in lay(type=kind, lines=10, wear="worn", marks=[o.id for o in F.fields(new())[-3].options] if hasattr(F.fields(new())[-3], "options") else []).pieces():
        if p.key in seen:
            continue
        seen.add(p.key)
        for i, level in enumerate(("close", "near", "light")):
            with kit.at_level(level):
                n = kit.triangles(p.module.make(p.v.at(level, False)).parts)
            assert n <= F.BUDGET[p.kind][i] * (1.12 if level == "close" else 1), (p.kind, level, n)
    b = F.BUDGET
    for i, most in enumerate((25000, 4000, 300)):
        assert b["bed6"][i] / 6 + 2 * b["pair"][i] <= most


def test_whole_and_in_parts_are_the_same():
    sp = new(lines=4, wheels="left", marks=["numbers"])
    a, b = F.make(sp, "near"), F.make(sp, "near", split=True)
    assert {"pair_1_1L", "pair_1_1L.arm", "pair_1_1L.axle", "pair_1_1L.wheel_l", "pair_1_1L.wheel_r", "pair_1_1L.barrel", "pair_1_1L.rod"} <= set(b.doors)
    assert b.doors["pair_1_1L.arm"].on == "pair_1_1L" and b.doors["pair_1_1L.wheel_l"].on == "pair_1_1L.axle"
    p, q = (np.unique(np.round(cloud(m), 3), axis=0) for m in (a, b))
    assert abs(len(p) - len(q)) < .05 * len(p) and np.allclose(p.min(0), q.min(0), atol=.003) and np.allclose(p.max(0), q.max(0), atol=.003)


def test_a_long_one_has_no_more_shapes_than_a_short_one():
    short, long = ({p.key for p in lay(lines=n, marks=[]).pieces()} for n in (12, 48))
    assert short == long


def test_random_ones_fit_and_are_the_same_for_a_number():
    kinds = set()
    for n in range(300):
        sp = V.random_spec(n, {"design": "spmt"})
        assert V.problems(sp) == [], n
        assert n > 20 or sp == V.random_spec(n, {"design": "spmt"})
        a = F.FRAME.layout(sp)
        kinds.add((a.t.id, a.trains_id))
    assert len({k for k, _t in kinds}) == len(F.USUAL) and len({t for _k, t in kinds}) == 5


def test_a_load_is_an_estimate_and_says_so():
    a = lay(lines=10)
    each, says = a.per_line(200.0)
    assert each == round((200 + a.empty) / 10, 1) and says.endswith(spmt.SAID)
    more = a.per_line(1000.0)[1]
    n = int(re.search(r"(\d+) lines carry it", more).group(1))
    assert (1000 + 4.6 * 3) / n + a.t.own <= a.t.tonnes + 1.2 and n > 10


# ------------------------------------------------------------------------------------------------------------- in the scene
@pytest.fixture(scope="module")
def shapes(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    B.FOLDER[0] = str(tmp_path_factory.mktemp("vehicles"))
    yield
    B.FOLDER[0] = None
    fresing_render.unregister()


@pytest.fixture
def scene(shapes):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def test_the_pairs_stand_turned_in_the_scene(scene):
    ob = B.add(scene, new(lines=6, wheels="crab", crab=30.0, marks=[]))
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    turns = [round(math.degrees(math.atan2(i.matrix_world[1][0], i.matrix_world[0][0]))) for i in dg.object_instances
             if i.is_instance and i.parent.original == ob and P.PIECE in i.object.original]
    assert sum(t in (30, -150) for t in turns) == 12 and sum(abs(t) in (0, 180) for t in turns) == len(turns) - 12


def test_in_parts_a_pair_turns_and_its_wheels_go_along(scene):
    ob = B.add(scene, new(lines=2, marks=[]), parts=True)
    bpy.context.view_layer.update()
    obs = {o[B.PART]: o for o in B._own_objects(ob)}
    pair, wheel = obs["pair_1_1L"], obs["pair_1_1L.wheel_l"]
    a = wheel.matrix_world.translation.copy()
    assert abs(a.z - lay().t.r) < .002 and wheel.parent == obs["pair_1_1L.axle"]
    pair.rotation_euler[2] += math.pi
    bpy.context.view_layer.update()
    mid, b = pair.matrix_world.translation, wheel.matrix_world.translation
    assert (((a + b) / 2).xy - mid.xy).length < 1e-4 and abs(a.z - b.z) < 1e-4
