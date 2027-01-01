"""Street collection coverage and the 1015c placement and rendering contract."""

SECS = 63      # until a run has recorded it (task 1022)

import json

import bpy
import numpy as np
import pytest

from fresing_render.core import garden_things as G

STREET = [
    "street_bench",
    "shelter",
    "stop_flag",
    "timetable",
    "stop_bin",
    "cycle_stand",
    "cycle_rack",
    "name",
    "speed",
    "parking",
    "direction",
    "traffic_light",
    "lamp",
    "parking_meter",
    "pay_post",
    "bollard",
    "guard_rail",
    "guard",
    "tree_grate",
    "poster",
    "board",
    "letter_box",
    "electric_cabinet",
    "phone_cabinet",
    "hydrant",
    "charge_post",
    "drain",
    "gully",
    "manhole",
    "lowered_kerb",
    "barrier",
    "cone",
    "work_lamp",
    "road_plate",
    "sandbag",
    "site_hut",
    "recycling",
    "underground_bin",
    "collection_bin",
    "kiosk",
    "market_stall",
    "street_scooter",
    "bicycle",
    "street_skip",
]


def test_street_list():
    assert set(STREET) == {i for i, t in G.things().items() if ".street_things." in t.draw.__module__}


@pytest.mark.parametrize("name", STREET)
def test_choices(name):
    t = G.things()[name]
    styles = t.choices["style"]
    assert len(styles) >= {"street_bench": 6, "bollard": 8}.get(name, 3)
    shapes = set()
    for word, values in t.choices.items():
        for value in values:
            a = G.ask(name, **{word: value})
            info = G.info(a)
            assert info.on == "hard" and info.height > 0
            assert G.again(json.loads(json.dumps(a))) == a
            assert G.shape_key(a) == G.shape_key(G.again(a, wear=0.95, colour="red"))
            for level, limit in zip(G.LEVELS, G.LIMITS[t.group]):
                mesh = G.draw(a, level)
                v, tri = mesh["V"], mesh["T"]
                assert 0 < len(tri) <= limit, (a, level, len(tri))
                assert np.isfinite(v).all() and np.allclose(np.linalg.norm(mesh["N"], axis=1), 1, atol=0.001)
                assert 0 <= tri.min() and tri.max() < len(v)
                assert len(mesh["mat"]) == len(tri) and mesh["mat"].max() < len(mesh["names"])
                for look in mesh["names"]:
                    _, colour = G.base.split_look(look)
                    if colour:
                        G.rgb(colour)
                lo, hi = v.min(0), v.max(0)
                assert lo[2] >= -info.deep - 0.015 and lo[2] <= 0.035, (a, level, lo)
                assert abs(hi[2] - info.height) < 0.09, (a, level, hi, info.height)
                assert np.all(lo[:2] >= np.array(info.box[0][:2]) - 0.05), (a, level, lo, info.box)
                assert np.all(hi[:2] <= np.array(info.box[1][:2]) + 0.05), (a, level, hi, info.box)
                if level == "near" and word == "style":
                    shapes.add(v.round(4).tobytes())
    assert len(shapes) == len(styles)


def test_regional_details():
    # A regional choice has to change the mesh, not just its cache key.
    assert "paint#f3b526" in G.draw(G.ask("stop_flag", country="DE"))["names"]
    assert "wood#987453" in G.draw(G.ask("shelter", country="NO"))["names"]
    assert "net" in G.draw(G.ask("collection_bin", country="JP"))["names"]
    assert G.info(G.ask("collection_bin", country="IT")).height > 1.3
    assert G.draw(G.ask("lamp", country="DE"))["V"][:, 0].min() < -1.4
    assert G.draw(G.ask("lamp", country="NL"))["V"][:, 0].min() > -0.2
    for name in ("speed", "direction", "parking", "traffic_light", "name", "lowered_kerb"):
        a = G.ask(name, country="NL")
        b = G.ask(name, country="JP" if name == "traffic_light" else "US")
        m, n = G.draw(a), G.draw(b)
        assert m["names"] != n["names"] or not np.array_equal(m["V"], n["V"])


def test_customer_and_door_clearance():
    for name in ("street_bench", "stop_bin", "cycle_rack", "phone_cabinet", "pay_post", "charge_post", "site_hut", "market_stall"):
        info = G.info(G.ask(name))
        assert info.free and max(y for _, y in info.free[0]) <= info.box[0][1] + 0.001
    kiosk = G.info(G.ask("kiosk"))
    assert kiosk.door and len(kiosk.free) == 2 and min(y for _, y in kiosk.free[1]) > kiosk.door[1]


def test_loading_end_starts_beyond_the_skip_rim():
    for style in G.things()["street_skip"].choices["style"]:
        a = G.ask("street_skip", style=style)
        info = G.info(a)
        start = min(x for x, _ in info.free[0])
        assert start == pytest.approx(info.box[1][0])
        assert start >= G.draw(a)["V"][:, 0].max()
        assert max(x for x, _ in info.free[0]) - start == pytest.approx(2.5)


@pytest.mark.parametrize("name", ["street_scooter", "bicycle"])
def test_fallen_shapes_rest_on_the_ground(name):
    for style in G.things()[name].choices["style"]:
        for number in range(G.things()[name].forms):
            a = G.ask(name, style=style, number=number, pose="lie")
            v = G.draw(a)["V"]
            assert 0.0001 < v[:, 2].min() < 0.005
            assert abs(v[:, 2].max() - G.info(a).height) < 0.07
            low = v[v[:, 2] < 0.012, :2]
            assert np.linalg.matrix_rank(low - low.mean(0), tol=0.02) == 2


def test_street_choices_survive_blender_instancing():
    from fresing_render.blender import garden_things as GT

    bpy.ops.wm.read_factory_settings(use_empty=True)
    asks = [
        G.ask("street_bench", wear=0.02),
        G.ask("street_bench", wear=0.71),
        G.ask("lamp", country="NL"),
        G.ask("lamp", country="DE"),
        G.ask("bicycle", pose="lie"),
        G.ask("bicycle", pose="stand"),
        G.ask("shelter", line="tram"),
    ]
    rows = [(a, (5 * i, 0, 0), 90) for i, a in enumerate(asks)]
    ob = GT.add_many(bpy.context.scene, rows)
    assert [row[:3] for row in GT.rows(ob)] == rows
    for level in ("near", "far"):
        GT.set_level(ob, level.upper())
        graph = bpy.context.evaluated_depsgraph_get()
        drawn = {
            round(item.matrix_world.translation.x, 3): len(item.object.data.polygons)
            for item in graph.object_instances
            if item.object.type == "MESH" and len(item.object.data.polygons)
        }
        assert drawn == {at[0]: len(G.draw(a, level)["T"]) for a, at, _ in rows}
