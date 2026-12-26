"""Paint schemes, lettering, wear and contour tape of vehicles (task 0883k)."""
import json
import re

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.core import vehicles as V                                   # noqa: E402
from fresing_render.core.vehicles import bake, contour, lettering as L, paint, spec as SP      # noqa: E402

C = {"c1": "RAL 5010", "c2": "RAL 9016", "c3": "RAL 3020"}


def van(**pt):
    return {**V.new("van", design="van_draft", seed=1), "paint": pt}


def truck(**pt):
    return {**V.change(V.new("truck", design="truck_town", seed=1), body="box"), "paint": pt}


PLACES = [["side", -6.6, -.7, 1.1, 3.2, 0.0], ["cab", -.45, .6, .9, 1.25, 0.0], ["rear", -1.15, 1.15, 1.1, 3.2, -6.8]]


def test_every_scheme_gives_numbers():
    for sp in (van, truck):
        for s in paint.SCHEMES:
            n = paint.numbers(sp(scheme=s, **C))
            assert set(n) == set(paint.NAMES) and all(len(v) == 3 and np.isfinite(v).all() for v in n.values()), s
    assert not {"cab", "primer", "bare"} & set(paint.schemes(van())) and set(paint.schemes(truck())) == set(paint.SCHEMES)


def test_a_vehicle_from_before_looks_the_same():
    """The seven numbers there were before keep their meaning, the new ones say nothing."""
    old = set("abcdpqr")
    for s in ("white", "one", "cab", "contractor", "line", "company"):
        n = paint.numbers(truck(scheme=s, **C))
        assert not any(any(v) for k, v in n.items() if k not in old | {"x"}), s
    assert paint.colour_at(paint.numbers(truck(scheme="cab", **C)), .5, 1.0, 1.5) == pytest.approx(paint.linear("RAL 5010"))


def test_the_pattern_runs_on_over_the_trailer():
    t = {**V.new("truck", design="truck_long_round", seed=1), "paint": {"scheme": "swoosh", **C}}
    q = V.new("semi_curtain", design="semi_curtain_long", seed=2)
    t["trailer"] = q
    q = paint.on_trailer(t, q)
    a, b, off = paint.numbers(t), paint.numbers(q), q["paint"]["on"][0]
    for x in np.linspace(-14, -1, 14):
        for z in np.linspace(.6, 3.9, 9):
            assert paint.colour_at(a, x, 1.2, z, zone=1) == pytest.approx(paint.colour_at(b, x - off, 1.2, z, zone=1))
    assert SP.read(SP.write(q))["paint"] == q["paint"]                         # it is kept with the trailer


def test_letters_can_be_read_and_lie_in_their_place():
    W = L.widths()
    for scheme in paint.SCHEMES:
        for name in ("Tamsloot", "Bakkerij Zonnewold", "A. Merrowby & Sons"):
            n = paint.numbers(truck(scheme=scheme, name=name, number="42", **C), PLACES)
            w, h = W["name"][L.row_of(name)]
            for k, p, zone in (("l0", PLACES[0], 1), ("l2", PLACES[1], 0), ("l3", PLACES[2], 2)):
                x, z, high = n[k]
                if high:
                    half = high * L.WIDE / L.NAME * w / 2
                    assert p[1] - .01 <= x - half and x + half <= p[2] + .01 and p[3] - .01 <= z - high * h / 2 and z + high * h / 2 <= p[4] + .01, (scheme, name, k)
                    if k == "l0":
                        ink = paint.light([c - 1 for c in n["i1"]]) + .05
                        for q in np.linspace(x - half, x + half, 9):
                            g = paint.light(paint.colour_at(n, q, 1.2, z, zone=zone)) + .05
                            assert max(ink, g) / min(ink, g) > 2.9, (scheme, name)
            assert n["l0"][2] and n["l3"][2], (scheme, name)                    # there is room on every one
            assert n["n2"][0] == 43 and not (n["p"][2] and n["n1"][2] and n["n1"][1] - n["n1"][2] / 2 < 1.9)
    assert not any(paint.numbers(truck(scheme="one", name="Tamsloot", **C))["l0"])      # nothing without a place


def test_names_and_numbers_are_invented():
    assert len({c[0] for c in L.COMPANIES}) == len(L.COMPANIES) == len(L.widths()["name"]) == len(L.widths()["line"])
    for name, line, *_ in L.COMPANIES:
        for tel in re.findall(r"\d[\d ]{6,}", line):
            assert re.fullmatch(r"01632 960 \d{3}", tel.strip()), (name, tel)   # Ofcom keeps these free
    img = bpy.data.images.load(L.PICTURE)
    assert tuple(img.size) == (L.WIDE, L.HIGH)
    a = np.array(img.pixels[:]).reshape(L.HIGH, L.WIDE, 4)[::-1]
    for i in range(len(L.COMPANIES)):                                           # every row holds its own letters, none its neighbour's
        r = a[i * (L.NAME + L.LINE):][:L.NAME, :, 0] > .5
        assert r.sum() > 1500 and not r[0].any() and not r[-1].any() and not r[:, 0].any() and not r[:, -1].any()


def test_a_street_is_no_paint_box():
    got = {use: [paint.random_paint(i, truck(), use=use) for i in range(600)] for use in ("motorway", "town")}
    for use, ps in got.items():
        plain = sum(p["scheme"] in ("white", "one", "cab") for p in ps) / len(ps)
        assert plain > .6, use
    assert sum(paint.random_paint(i, truck(), use="rescue")["scheme"] == "rescue" for i in range(200)) > 100
    old = V.new("truck", design="truck_old_bonnet", seed=1)
    assert sum(paint.random_paint(i, old)["scheme"] == "old" for i in range(200)) > 110
    assert paint.random_paint(7, truck()) == paint.random_paint(7, truck())
    for ps in got.values():
        for p in ps:
            assert p["scheme"] in paint.schemes(truck()) and all(paint.ral.parse_colour(p[c]) for c in ("c1", "c2", "c3", "frame") if c in p)
            assert p.get("name", "Tamsloot") in {c[0] for c in L.COMPANIES} and p.get("finish", "gloss") in paint.FINISHES
    for table in paint.USES.values():
        assert set(table) <= set(paint.SCHEMES)


def test_free_places():
    got = {p[0]: p for p in L.free(bake.model(van(), "near").parts, "van", -.225)}
    assert got["side"][2] < got["cab"][1] and got["side"][2] - got["side"][1] > 2 and got["rear"][5] < -4.5
    ok = np.zeros((10, 40), bool)
    ok[2:7, 5:30] = True
    assert L.largest(ok) == (2, 7, 5, 30) and L.largest(np.zeros((4, 4), bool)) is None


def test_contour_tape_follows_the_rule():
    assert contour.asked(18, 8, 2.55) == ("contour", "contour") and contour.asked(18, 8, 2.55, tractor=True) == ("", "")
    assert contour.asked(7.5, 8, 2.55) == ("", "") and contour.asked(18, 5.9, 2.0) == ("", "") and contour.asked(39, 13, 2.55, trailer=True, closed=False) == ("line", "line")
    good = contour.side(-6, -.2, 1.1, 3.5)
    assert contour.problems(good, 0, -6.2, 3.6) == []
    assert len(contour.problems(contour.side(-3, -2, .2, 2.0), 0, -6.2, 3.6)) == 4
    assert contour.problems(good, 0, -6.2, 3.6, [(-5, 1.0)]) == ["Tape is closer than 0.20 m to a stop lamp"]


def test_boxes_and_closed_trailers_wear_their_tape():
    for kind, d in (("semi_box", "semi_box_long"), ("semi_curtain", "semi_curtain_long"), ("semi_reefer", "semi_reefer_long")):
        sp = V.new(kind, design=d)
        m, s = bake.model(sp, "near"), V.design_of(sp).size(sp)
        side = [(q.at[0], q.at[2], q.w, q.h) for q in m.lamps if q.kind == "tape_white" and q.at[1] > 0]
        front = max(p.V[:, 0].max() for p in m.parts if p.name.startswith(("BOX", "CORNER", "CANT")))
        assert contour.problems(side, front, s.rear, s.height, [(q.at[0], q.at[2]) for q in m.lamps if q.kind == "stop"]) == [], d
        assert sum(q.kind == "tape_red" for q in m.lamps) == 6 and not any(q.kind == "tape_white" and abs(q.aim[0]) > .5 for q in m.lamps)


# ------------------------------------------------------------------------------------------- the nodes draw what the formula says
@pytest.fixture(scope="module")
def look():
    """picture(numbers, zone, cloth) -> colours the material's nodes give on a grid of the left side."""
    import addon_utils
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    from mathutils import Matrix
    from fresing_render.blender import vehicle_paint, vehicles as B
    from fresing_render.blender.lamps import _N
    sc = bpy.context.scene
    x0, x1, z0, z1, px = -6.4, 1.6, .2, 3.4, 10
    me = bpy.data.meshes.new("wall")
    me.from_pydata([(x0, 1.2, z0), (x1, 1.2, z0), (x1, 1.2, z1), (x0, 1.2, z1)], [], [(3, 2, 1, 0)])       # it looks to the left
    B._attribute(me, "rest", "FLOAT_VECTOR", "POINT", np.array([v.co for v in me.vertices]))
    ob = bpy.data.objects.new("wall", me)
    sc.collection.objects.link(ob)
    m = bpy.data.materials.new("m")
    nt = m.node_tree
    nt.nodes.clear()
    b = _N(nt)
    g = B._grouped(b, vehicle_paint.paint_group())
    e = b.new("ShaderNodeEmission")
    b.put(e.inputs[0], g.outputs["Color"])
    nt.links.new(e.outputs[0], b.new("ShaderNodeOutputMaterial").inputs[0])
    me.materials.append(m)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.type, cam.data.ortho_scale = "ORTHO", x1 - x0
    cam.matrix_world = Matrix.Translation(((x0 + x1) / 2, 5, (z0 + z1) / 2)) @ Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0))).to_4x4()
    sc.collection.objects.link(cam)
    sc.camera = cam
    r = sc.render
    r.engine, sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.pixel_filter_type = "CYCLES", 1, False, "BOX"
    r.resolution_x, r.resolution_y, r.resolution_percentage = round((x1 - x0) * px), round((z1 - z0) * px), 100
    r.image_settings.file_format, r.image_settings.color_depth = "OPEN_EXR", "32"
    r.filter_size = .01

    def picture(n, zone, cloth, path):
        for k, v in n.items():
            ob["fr_v_" + k] = v
        g.inputs["Zone"].default_value, g.inputs["Cloth"].default_value = float(zone), float(cloth)
        ob.update_tag()
        r.filepath = path
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(path)
        a = np.array(img.pixels[:]).reshape(r.resolution_y, r.resolution_x, 4)[..., :3]
        bpy.data.images.remove(img)
        X = x1 - (np.arange(r.resolution_x) + .5) / px                          # seen from the left: the front is at the left
        Z = z0 + (np.arange(r.resolution_y) + .5) / px
        return a, X, Z
    return picture


@pytest.mark.parametrize("scheme", [s for s in paint.SCHEMES if s not in ("white", "company", "primer", "bare")])
def test_the_nodes_draw_the_formula(look, tmp_path, scheme):
    n = paint.numbers(truck(scheme=scheme, low="RAL 1021", tarp="RAL 6005", crane="RAL 2004", **C))
    for zone, cloth in ((0, 0), (1, 0), (1, 1), (3, 0)) if scheme in ("one", "fade") else ((0, 0), (1, 0)):
        a, X, Z = look(n, zone, cloth, str(tmp_path / f"{zone}{cloth}.exr"))
        want = np.array([[paint.colour_at(n, x, 1.2, z, zone, cloth) for x in X] for z in Z])
        off = np.abs(a - want).max(2) > .02
        # a pixel on an edge may fall to either side
        edge = np.zeros_like(off)
        for d in (0, 1):
            step = np.abs(np.diff(want, axis=d)).max(2) > .02
            edge |= np.pad(step, ((0, 1), (0, 0)) if d == 0 else ((0, 0), (0, 1))) | np.pad(step, ((1, 0), (0, 0)) if d == 0 else ((0, 0), (1, 0)))
        assert (off & ~edge).mean() < .006 and off.mean() < .12, (scheme, zone, cloth, (off & ~edge).mean(), off.mean())


def test_letters_are_drawn_where_they_are_laid(look, tmp_path):
    sp = truck(scheme="one", c1="RAL 9016", name="NORVAREL")
    n = paint.numbers(sp, PLACES[:1])
    a, X, Z = look(n, 1, 0, str(tmp_path / "l.exr"))
    dark = (a @ [.2126, .7152, .0722]) < .4
    assert dark.sum() > 60
    half = max(n["l0"][2] / L.NAME * L.widths()["name"][1][0], n["l1"][2] / L.LINE * L.widths()["line"][1][0]) * L.WIDE / 2
    xs, zs = X[np.where(dark)[1]], Z[np.where(dark)[0]]
    assert xs.min() > n["l0"][0] - half - .1 and xs.max() < n["l0"][0] + half + .1 and np.ptp(xs) > 1.7 * half
    assert zs.max() < n["l0"][1] + n["l0"][2] / 2 + .1 and zs.min() > n["l1"][1] - n["l1"][2] / 2 - .1


def test_the_text_keeps_the_paint():
    sp = truck(scheme="letters", name="Tamsloot", number="7", low="RAL 7016", wear="salted", finish="pearl", **C)
    assert SP.read(SP.write(sp))["paint"] == json.loads(json.dumps(sp["paint"])) and SP.shape_key(sp) == SP.shape_key(truck())
    n = paint.numbers(paint.worn("muddy", sp))
    assert n["e1"] == (1.0, 0.0, 0.0) and n["r"][0] == .85 and n["x"][2] == 1.0
