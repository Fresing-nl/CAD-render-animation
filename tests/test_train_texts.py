"""What somebody writes on a train and how it is painted (task 0905b): numbers, names, the mark on its side, a container's own number."""
from __future__ import annotations

import json
import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.core.vehicles import consist as C, modular, paint, page as PG, spec as SP, train_frame as F, words     # noqa: E402


def new(i, **own):
    return SP.new(F.module("start", i).kind, design="rail_" + i, **own)


def read(two) -> str:
    """What the material reads from the numbers, worked out as its nodes do: in single precision."""
    v = np.array([*two[0], *two[1]], np.float32)
    out, signs = "", " " + words.SIGNS
    for i in range(int(v[5])):
        k = np.float32(words.BASE ** (3 - i % 4))
        n = np.floor(v[i // 4] / k)
        out += signs[int(n - np.floor(n / words.BASE) * words.BASE)]
    return out


# --------------------------------------------------------------------------------------------- the words themselves
@pytest.mark.parametrize("text", ["905 001", "FRSU 905123 4", "NOORDERLICHT", "", "Z:Z:Z:Z:Z:Z:Z:Z:Z:Z:", words.SIGNS[:20], words.SIGNS[20:40], words.SIGNS[-9:]])
def test_the_material_reads_what_was_typed(text):
    assert read(words.codes(text)) == text


def test_every_sign_is_drawn_and_the_empty_one_is_empty():
    a, (w, h) = words.signs_picture(), words.CELL
    ink = [(a[:, k * w:(k + 1) * w] > .5).sum() for k in range(words.BASE)]
    assert ink[0] == 0 and min(ink[1:len(words.SIGNS) + 1]) > 40
    each = [a[:, k * w:(k + 1) * w] > .5 for k in range(1, len(words.SIGNS) + 1) if words.SIGNS[k - 1] != "O"]       # (O and 0 are alike, as on real ones)
    assert all((p != q).sum() > 30 for i, p in enumerate(each) for q in each[:i])


def test_counting_up():
    assert [words.counted("905 001", k) for k in range(3)] == ["905 001", "905 002", "905 003"]
    assert words.counted("905 099", 1) == "905 100" and words.counted("ANNA", 1) == "ANNA 2" and words.counted("L7 B", 2) == "L9 B"
    a = words.container(new("container_60"), 0)
    b = words.counted(a, 1)
    assert int(b[5:11]) == int(a[5:11]) + 1 and b == words._checked(b)
    assert words._checked("CSQU 305438 0") == "CSQU 305438 3"                      # the example of ISO 6346
    w = words.automatic(new("container_60"))
    assert len({words.counted(w, k) for k in range(60)}) == 60 and all(words.counted(w, k) == words._checked(words.counted(w, k)) for k in range(60))


def test_several_of_the_same_have_numbers_that_count_up():
    t = C.new((new("electric", number="905 040"), 2), (new("container_60"), 5))
    n = [c["v"].get("number") or words.automatic(c["v"]) for c in t["cars"]]
    assert n[:2] == ["905 040", "905 041"] and len(set(n)) == 7
    text = C.write(t)
    assert C.read(text) == t and len(text) < 900                                  # written once, with how many
    t["cars"][4]["v"]["number"] = "905 4556 777-7"                                # one of them given a number by hand: it keeps it
    assert C.read(C.write(t)) == t
    t = C.new((new("container_60", number="ANNA"), 1), (new("container_60", number="ANNA"), 1))
    assert C.read(C.write(t)) == t


def test_a_text_that_cannot_be_is_refused_with_a_sentence():
    sp = new("electric")
    for bad in ("x" * 30, "905§001", 7):
        with pytest.raises(ValueError, match="Number: "):
            SP.change(sp, number=bad)
    assert SP.change(sp, number="  905   007 ")["number"] == "905 007" and SP.change(SP.change(sp, number="905 007"), number="")["number"] is None
    assert SP.field_of(new("pocket"), "name") is None                               # only what has a place for it


# --------------------------------------------------------------------------------------------- on the vehicle
def test_a_text_or_a_mark_makes_no_new_shape():
    a, b = new("electric"), new("electric", number="905 777", name="Anna", mark="word", word="Bagger")
    keys = [[p.key for p in F.FRAME.layout(sp).pieces()] for sp in (a, b)]
    assert keys[0] == keys[1]
    assert words.numbers(a) != words.numbers(b)
    a, b = new("container_60"), new("container_60", loads=[["c40", {"number": "FRSU 905001 0", "mark": "NOORD"}], "c20"])
    p, q = ([p for p in F.FRAME.layout(sp).pieces() if p.kind == "load"] for sp in (a, b))
    assert [x.key for x in p] == [x.key for x in q] and p[0].says != q[0].says and p[1].says == q[1].says
    assert read(q[0].says[2:]) == "NOORD" and read(p[0].says[:2]).startswith("FRSU 905")


@pytest.mark.parametrize("i, most", [("electric", 5), ("container_60", 2)])
def test_the_number_stands_on_both_sides_and_reads_right(i, most):
    """u grows to the reader's right, v up; at Traffic there is none."""
    for level in ("close", "near", "light"):
        m = F.FRAME.layout(new(i)).pieces()
        ps = [q for p in m for q in modular.spun(modular.model_of(p, level, False, F.BUDGET), p).parts if q.mat == "number"]
        if level == "light":
            assert not ps
            continue
        own = [q for q in ps if int(np.floor(q.uv[0, 1]) % 32 // 8) == 0]
        assert len(own) >= most and {int(np.sign(q.V[:, 1].mean())) for q in own if abs(q.V[:, 1].mean()) > .8} == {1, -1}
        for q in ps:
            du, dv = q.uv[2] - q.uv[0], q.V[2] - q.V[0]
            right = np.cross([0, 0, 1.0], q.N[0])
            assert du[0] * (dv @ right) > 0 and q.uv[1, 1] > q.uv[0, 1] and q.V[1, 2] > q.V[0, 2], q.name


@pytest.mark.parametrize("s", paint.RAIL)
def test_every_paint_scheme_of_a_train(s):
    for i in ("electric", "container_60"):
        sp = new(i)
        assert s in paint.schemes(sp)
        p = PG.Page(sp)
        p.scheme(s)
        assert p.sp["paint"]["scheme"] == s and not p.said and PG.scheme_label(p.sp, s)
        assert all(np.isfinite(paint.colour_at(paint.numbers(p.sp), x, 1.4, 2.0, zone=1)).all() for x in (-8, 0, 8))


def test_random_paint_of_trains_is_a_trains():
    for seed in range(60):
        assert paint.random_paint(seed, new("electric"))["scheme"] in paint.RAIL


# --------------------------------------------------------------------------------------------- the page
def test_the_page_takes_a_text():
    p = PG.Page(new("container_60"))
    assert p.choose("number", " 905 4556  010-1 ") and p.sp["number"] == "905 4556 010-1" and PG.said_of(p.sp, "number") == "'905 4556 010-1'"
    assert p.choose("loads.0.mark", "Noord") and p.sub_value("loads.0.mark")[0] == "Noord"
    assert p.choose("loads.0.mark", "") and p.sub_value("loads.0.mark")[0] is None
    was = dict(p.sp)
    assert not p.choose("number", "x" * 40) and "at most" in p.said[0].lower() and p.sp == was
    assert {f.id for _g, fs in PG.groups_of(new("electric")) for f in fs} >= {"number", "name", "mark", "word", "body_side", "head_lamps"}


# --------------------------------------------------------------------------------------------- in Blender
@pytest.fixture
def app():
    """The app switched on, and off again when it was off: the next file in the same process switches it on itself."""
    import fresing_render
    was = hasattr(bpy.types.Scene, "fresing")
    if not was:
        fresing_render.register()
    yield
    if not was:
        fresing_render.unregister()


def test_what_stands_on_the_side_in_the_scene(app):
    from fresing_render.blender import vehicle_marks as K, vehicles as B
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    root = B.add(scene, new("electric", number="905 012"))
    logos = lambda: [o for o in root.children_recursive if " logo" in o.name]                              # noqa: E731
    pic = lambda: {n.image.name for o in logos() for m in o.data.materials for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image}      # noqa: E731
    assert len(logos()) == 2 and all("emblem" in n for n in pic())
    assert read((tuple(root["fr_v_y1"]), tuple(root["fr_v_y2"]))) == "905 012"
    B.change(scene, root, mark="word", word="Bagger")
    assert len(logos()) == 2 and all("word" in n for n in pic())
    B.change(scene, root, mark="none")
    assert not logos()
    B.change(scene, root, mark="fr", paint={"scheme": "one", "c1": "RAL 9010"})
    assert all("dark" in n for n in pic())                                          # on white paint the letters are dark
    assert K.ink(new("electric", paint={"scheme": "one", "c1": "RAL 5010"}), (1, 0, 2.3, 3.9, 1.1, 1.5)) == K.WHITE


def test_the_user_s_own_logo_stands_on_the_side(tmp_path, monkeypatch, app):
    from fresing_render.blender import locations, vehicles as B
    from fresing_render.core import brand
    png = tmp_path / "mark.png"
    brand.write_png(str(png), np.dstack([np.zeros((20, 60, 3)), np.ones((20, 60))]).astype(np.float32))
    folder = tmp_path / "kits"
    folder.mkdir()
    kit = brand.save_kit(str(folder), brand.BrandKit(name="Mine"), str(png))
    was = locations.paths
    monkeypatch.setattr(locations, "paths", lambda what: [str(folder)] if what == "brand_kits" else was(what))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for sp in (new("electric", mark="logo"), new("electric", paint={"scheme": "company", "kit": "Mine"})):            # chosen by hand; his brand as the paint
        root = B.add(bpy.context.scene, sp)
        got = {n.image.filepath for o in root.children_recursive if " logo" in o.name for m in o.data.materials for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image}
        assert got == {brand.logo_path(str(folder), kit)}


def test_the_containers_of_a_train_are_mixed():
    """Task 0905c2: forty equal wagons do not carry forty equal pairs of containers; what somebody chose stays, and so do length and weight."""
    own = new("container_60", loads=[["c40", {"colour": "sand", "mark": "ANNA"}], "c20"])
    t = C.new("electric", ("container_60", 20), own, "open")
    m = C.mixed(t, 3)
    assert m == C.mixed(t, 3) != C.mixed(t, 4) and t == C.new("electric", ("container_60", 20), own, "open")
    looks = {json.dumps(c["v"]["loads"]) for c in m["cars"][1:21]}
    assert len(looks) >= 18 and {c["v"]["loads"][0][0] for c in m["cars"][1:21]} == {"c40", "c20"}
    kept = dict(m["cars"][21]["v"]["loads"])["c40"]
    assert (kept["colour"], kept["mark"]) == ("sand", "ANNA")
    assert m["cars"][0] == t["cars"][0] and m["cars"][22] == t["cars"][22]
    a, b = C.Row(t), C.Row(m)
    assert abs(a.length - b.length) < 1e-6 and not b.faults() and C.read(C.write(m)) == m
    assert [c["v"].get("number") for c in m["cars"]] == [c["v"].get("number") for c in t["cars"]]
