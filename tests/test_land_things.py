"""Public contract for the land families, 1028b."""

SECS = 167      # until a run has recorded it (task 1022)

import itertools
import json

import bpy
import numpy as np
import pytest

from fresing_render.core import garden_things as G

LAND = [
    "trough",
    "feeder",
    "salt_lick",
    "electric_fence",
    "field_gate",
    "stile",
    "round_bale",
    "square_bale",
    "wrapped_bale",
    "silage_heap",
    "silage_clamp",
    "water_tank",
    "irrigation_reel",
    "irrigation_pipe",
    "beehive",
    "scarecrow",
    "hay_rack",
    "log_pile",
    "hunting_stand",
    "wayside_sign",
    "wayside_bench",
    "picnic_table",
    "play_swing",
    "play_slide",
    "climbing_frame",
    "seesaw",
    "sand_pit",
    "spring_horse",
    "goal",
    "small_goal",
    "basket",
    "tennis_net",
    "volleyball_net",
    "floodlight",
    "dugout",
    "small_stand",
    "allotment_shed",
    "allotment_greenhouse",
    "bean_poles",
    "compost",
    "headstone",
    "chapel_bench",
    "hand_pump",
    "vine",
    "orchard_row",
    "hop_poles",
    "maize",
    "wheat",
    "rapeseed",
    "potato",
    "sugar_beet",
    "sunflower",
    "grass",
]


@pytest.mark.parametrize("name", LAND)
def test_land(name):
    t = G.things()[name]
    assert t.draw.__module__.split(".")[-2] == "land_things"
    shapes = set()
    for values in itertools.product(*t.choices.values(), range(t.forms)):
        a = G.ask(name, number=values[-1], **dict(zip(t.choices, values)))
        assert a == G.again(a) == json.loads(json.dumps(a))
        assert G.shape_key(a) == G.shape_key(G.again(a, wear=0.9, number=values[-1] + t.forms))
        info = G.info(a)
        assert info.on in ("soil", "grass", "any", "hard")
        _lo, hi = np.array(info.box)
        for level, limit in zip(G.LEVELS, G.LIMITS[t.group]):
            mesh = G.draw(a, level)
            v, tri = mesh["V"], mesh["T"]
            assert 0 < len(tri) <= limit, (a, level, len(tri))
            assert 0 <= tri.min() and tri.max() < len(v)
            assert np.isfinite(v).all() and np.allclose(np.linalg.norm(mesh["N"], axis=1), 1, atol=0.001)
            assert len(mesh["mat"]) == len(tri) and mesh["mat"].max() < len(mesh["names"])
            for look in mesh["names"]:
                _, colour = G.base.split_look(look)
                if colour:
                    G.rgb(colour)
            assert -0.03 < v[:, 2].min() < 0.04 and hi[2] - 0.25 < v[:, 2].max() < hi[2] + 0.05, (a, level, v.min(0), v.max(0))
            if level == "near":
                shapes.add((len(v), hash(v.tobytes())))
                bounds = np.array([p for ring in [info.outline, *info.free] for p in ring])
                assert (v[:, :2].min(0) >= bounds.min(0) - 0.055).all() and (v[:, :2].max(0) <= bounds.max(0) + 0.055).all(), (
                    a,
                    v.min(0),
                    v.max(0),
                )
    assert len(shapes) >= (6 if name == "field_gate" else 3)


def test_access_and_hinges():
    for name in ("wayside_bench", "chapel_bench", "picnic_table", "play_swing", "goal", "trough", "dugout"):
        a = G.ask(name)
        info = G.info(a)
        assert any(min(y for x, y in space) < info.box[0][1] for space in info.free)
    for style in G.things()["field_gate"].choices["style"]:
        shut = G.ask("field_gate", style=style)
        opened = G.again(shut, door="open")
        assert G.info(shut).door == (0, 0, 3.6)
        assert G.draw(shut)["V"][:, 1].min() > -0.2
        v = G.draw(opened)["V"]
        assert v[:, 1].min() < -3.4
        swing = np.array(G.info(shut).free[0])
        leaf = v[v[:, 1] < -0.17, :2]
        assert (leaf >= swing.min(0)).all() and (leaf <= swing.max(0)).all()


def test_crop_instances():
    from fresing_render.blender import garden_things as GT
    from fresing_render.core.land_things.plants import CROPS

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    asks = [G.ask(name, number=i) for name in CROPS for i in range(3)]
    for a in asks:
        assert len(G.draw(a, "far")["T"]) <= 72
        assert G.info(G.again(a, stage="stubble")).height < G.info(G.again(a, stage="young")).height < G.info(a).height
    rows = [(asks[i % len(asks)], (i % 100, i // 100, 0), 0) for i in range(10000)]
    ob = GT.add_many(scene, rows)
    GT.set_level(ob, "FAR")
    instances = [
        len(q.object.data.polygons)
        for q in bpy.context.evaluated_depsgraph_get().object_instances
        if q.is_instance and q.object.type == "MESH"
    ]
    assert len(instances) == 10000 and max(instances) <= 72
    assert len(GT.shapes()) == len(asks)
    assert sum(GT.SHAPE in ob for ob in bpy.data.objects) == 2 * len(asks)


def test_regional_gate_choices():
    from fresing_render.core.land_things import gate_style

    for fence, expected in (("timber", "five_bar"), ("iron", "rails"), ("mesh", "mesh"), ("hedge", "five_bar")):
        assert G.ask("field_gate", style=gate_style({"fence": fence}))["style"] == expected


def test_catalogue_and_reuse():
    assert set(LAND) == {key for key, t in G.things().items() if ".land_things." in t.draw.__module__}
    for key in LAND:
        a = G.ask(key)
        b = G.again(a, wear=1, number=G.things()[key].forms, colour="blue")
        first, again = G.draw(a, "far"), G.draw(b, "far")
        for field in ("T", "V", "tone", "g", "mat"):
            assert np.array_equal(first[field], again[field]), (key, field)
