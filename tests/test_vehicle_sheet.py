"""Task 0836b: the choice sheet of one kind of vehicle – the same cameras for all, every design on the page, one real run in small."""
import os
import re
import sys

import bpy  # noqa: F401 – brings mathutils
import pytest

from fresing_render.core import vehicles as V
from fresing_render.core.vehicles.spec import Size

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import vehicle_sheet as T                                                                # noqa: E402


def test_everything_stays_in_the_picture():
    """The corners of the largest one, from each of the three places."""
    from mathutils import Vector
    for big in (Size(-4.96, 1.03, 2.05, 2.52), Size(-8.5, 1.4, 2.55, 3.95), Size(-1.6, .9, 1.6, 1.4)):
        views = T.cameras([big, Size(-1, 1, 1, 1)])
        assert set(views) == set(T.VIEWS) and views == T.cameras([Size(-1, 1, 1, 1), big])
        h = big.length / 2
        for at, aim in views.values():
            look = (Vector(at) - Vector(aim)).to_track_quat("Z", "Y").to_matrix().inverted()
            assert at[2] == 1.65
            for x in (-h, h):
                for y in (-big.width / 2, big.width / 2):
                    for z in (0, big.height):
                        p = look @ (Vector((x, y, z)) - Vector(at))
                        u, v = p.x / -p.z * T.LENS / T.SENSOR, p.y / -p.z * T.LENS / T.SENSOR
                        assert abs(u) < .5 and abs(v) < T.SHAPE / 2


def test_the_page_has_every_design():
    items = [("truck_a", "Rounded <nose>", "6.10 m long."), ("truck_b", "Square & old", "5.90 m long."), ("truck_c", "Town", "")]
    t = T.page("0836c1", "Truck: which designs?", items)
    assert "<nose>" not in t and "Rounded &lt;nose&gt;" in t and "Square &amp; old" in t
    pics = re.findall(r'src="img/([a-z_]+)\.jpg"', t)
    assert len(set(pics)) == 18 and len(pics) == 21                                     # six each, and the grey ones side by side
    assert re.findall(r'type="checkbox" value="(\d)" data-id="([a-z_]+)"', t) == [("1", "truck_a"), ("2", "truck_b"), ("3", "truck_c")]
    assert t.count("A remark on") == 6 and 'N="0836c1"' in t and "Copy my picks" in t and "__TASK__" not in t
    assert "</script><b>" not in T.page("</script><b>", "x", items).split("<script>")[1]


def test_a_page_of_several_kinds_shows_other_states_too():
    text = T.page("0836x", "t", [("a", "A", "m"), ("b", "B", "m"), ("c", "C", "m")], groups={"a": "First kind", "c": "Second"}, extra={"b": [("b_also_1.jpg", "Tipped")]})
    assert text.count("<h1>First kind</h1>") == 1 and text.index("<h1>Second</h1>") > text.index('id="d2"') and "img/b_also_1.jpg" in text and "Tipped" in text
    assert T.also(["b:tip=up+legs=up@rear", "b:tip=down"]) == {"b": [({"tip": "up", "legs": "up"}, "rear"), ({"tip": "down"}, "front")]}


def test_wishes_go_where_they_fit():
    a, = T.specs("truck", ["truck_draft"], {"body": "box", "cab": "high"})
    assert a["body"] == "box" and a["cab"] == "sleeper" and V.problems(a) == []
    assert "m long" in T.about(a) and "Cab: Sleeper cab, Day cab" in T.about(a)
    with pytest.raises(SystemExit):
        T.specs("truck", ["truck_draft"], {"wings": "two"})


def test_two_kinds_on_one_page():
    a, b = T.specs("van,truck", ["van_draft", "truck_draft"], {"body": "box"})
    assert (a["kind"], b["kind"], b["body"]) == ("van", "truck", "box")
    right, left = T.cameras([Size(-3, 1, 2, 2)]), T.cameras([Size(-3, 1, 2, 2)], left=True)
    assert all(left[v][0] == (right[v][0][0], -right[v][0][1], 1.65) for v in T.VIEWS)
    t = T.page("x", "x", [("a", "A", "")], own=True, rows=[("As <they> drive", (1920, 200))])
    assert 'src="img/row_1.jpg" width="1920" height="200"' in t and "As &lt;they&gt; drive" in t and "its own pictures" in t


def test_a_small_sheet(tmp_path, monkeypatch):
    from fresing_render.blender import vehicles as B
    monkeypatch.setattr(B, "FOLDER", [str(tmp_path / "shapes")])
    out = tmp_path / "sheet"
    assert T.main(["van", "--designs", "van_draft", "--task", "0836e1", "--out", str(out), "--width", "96", "--samples", "1", "--row", "All"]) == 0
    assert sorted(os.listdir(out / "img")) == sorted(["row_1.jpg"] + [f"van_draft_{p}_{v}.jpg" for p in ("grey", "colour") for v in T.VIEWS])
    mean = {}
    for p in ("grey", "colour"):
        img = bpy.data.images.load(str(out / "img" / f"van_draft_{p}_side.jpg"))
        assert tuple(img.size) == (96, 60)
        px = list(img.pixels)
        i = 4 * (96 * 24 + 40)                                                           # the van's side
        mean[p] = px[i:i + 3]
    assert max(mean["grey"]) - min(mean["grey"]) < .12 < mean["colour"][2] - mean["colour"][0]       # grey, and RAL 5010
    assert "van_draft_grey_front.jpg" in (out / "index.html").read_text(encoding="utf-8")
    assert not hasattr(bpy.types.Scene, "fresing")                                       # the app is switched off again
    assert T.main(["airship", "--out", str(out)]) == 2
