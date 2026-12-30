"""Street collection coverage and the 1015c placement and rendering contract."""
import json

import bpy  # noqa: F401
import numpy as np
import pytest

from fresing_render.core import garden_things as G

STREET = "street_bench shelter stop_flag timetable stop_bin poster board name speed parking direction traffic_light lamp".split()


STREET += "parking_meter pay_post electric_cabinet phone_cabinet letter_box hydrant charge_post".split()


STREET += "bollard guard_rail guard tree_grate drain gully manhole lowered_kerb".split()


STREET += "barrier cone work_lamp road_plate sandbag site_hut".split()


STREET += "cycle_stand cycle_rack street_scooter bicycle".split()


STREET += "recycling underground_bin collection_bin street_skip".split()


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
            assert G.shape_key(a) == G.shape_key(G.again(a, wear=.95, colour="red"))
            for level, limit in zip(G.LEVELS, G.LIMITS[t.group]):
                mesh = G.draw(a, level)
                v, tri = mesh["V"], mesh["T"]
                assert 0 < len(tri) <= limit, (a, level, len(tri))
                assert np.isfinite(v).all() and np.allclose(np.linalg.norm(mesh["N"], axis=1), 1, atol=.001)
                assert 0 <= tri.min() and tri.max() < len(v)
                assert len(mesh["mat"]) == len(tri) and mesh["mat"].max() < len(mesh["names"])
                for look in mesh["names"]:
                    _, colour = G.base.split_look(look)
                    if colour:
                        G.rgb(colour)
                lo, hi = v.min(0), v.max(0)
                assert lo[2] >= -info.deep - .015 and lo[2] <= .035, (a, level, lo)
                assert abs(hi[2] - info.height) < .09, (a, level, hi, info.height)
                assert np.all(lo[:2] >= np.array(info.box[0][:2]) - .05), (a, level, lo, info.box)
                assert np.all(hi[:2] <= np.array(info.box[1][:2]) + .05), (a, level, hi, info.box)
                if level == "near" and word == "style":
                    shapes.add(v.round(4).tobytes())
    assert len(shapes) == len(styles)
