"""The app's own ship in any paint and set-up (task 0837b): the plain settings, the shapes they give, and what the
panel, a saved scene and a template do with them in Blender."""

import dataclasses
import json
import math
import os

import pytest

from fresing_render.core import ship_setup as SS
from fresing_render.core import surroundings as S
from fresing_render.core.ship_hull import MATS

HERE = os.path.dirname(__file__)
STEP = os.path.join(HERE, "data", "test_machine.step")
SIZE = (6.4, 2.4, 2.0)


def lay_of(kind="DECK", size=SIZE, detail="DETAILED", **kw):
    return S.build(kind, size, detail, 0.0, look="REAL", ship=SS.Setup(**kw))


def hull_of(lay):
    return lay.ship or lay.moored


# ------------------------------------------------------------------------------------------- without Blender

def test_schemes_are_eight_and_their_numbers_are_kept():
    assert [(s[0], s[1]) for s in SS.SCHEMES] == [
        ("BLUE", 0), ("RED", 1), ("RED_CREAM", 2), ("ORANGE", 3), ("GREEN", 4), ("BLACK", 5), ("WHITE", 6), ("SKY_BLUE", 7), ("BLACK_BLUE", 10)]
    for _id, _n, _label, colours, _tip in SS.SCHEMES:
        assert set(colours) == set(SS.PAINT_KEYS)
        assert all(0.0 <= c <= 1.0 for v in colours.values() for c in v)
        house = colours["house"]
        assert min(house[:2]) > 0.55, "a house that is not white or cream"
    assert {k: [(c[0], c[1]) for c in v] for k, v in SS.CHOICES.items()} == {
        "house_at": [("FORE", 0), ("AFT", 1)], "crane_n": [("NONE", 0), ("ONE", 1), ("TWO", 2)],
        "edge": [("RAIL", 0), ("BULWARK", 1)], "boats": [("DAVITS", 0), ("RESCUE", 1), ("FREEFALL", 2)],
        "funnels": [("TWIN", 0), ("RAKED", 1), ("SINGLE", 2), ("SLIM", 3)]}


def test_her_name_is_light_on_dark_and_dark_on_light():
    for _id, _n, _label, colours, _tip in SS.SCHEMES:
        mark = SS.mark_colour(colours["hull"])
        assert abs(sum(mark) - sum(colours["hull"])) > 0.5, _label


def test_a_company_scheme_works_with_any_two_colours():
    for c1, c2 in (((0.01, 0.02, 0.03), (1, 1, 1)), ((1, 1, 1), (0, 0, 0)), ((0.9, 0.7, 0.0), (0.0, 0.1, 0.5))):
        st = SS.company(SS.Setup(), c1, c2)
        assert st.scheme == SS.COMPANY and st.hull == c1 and st.band == c2
        assert abs(sum(st.boot) - sum(st.hull)) > 0.1, "the boot-top is lost against the hull"


def test_saved_data_round_trip_and_nothing_for_todays_ship():
    assert SS.to_data(SS.Setup()) == {}
    assert SS.from_data({}) == SS.from_data(None) == SS.Setup()
    st = SS.random_setup(11)
    assert SS.to_data(SS.from_data(json.loads(json.dumps(SS.to_data(st))))) == SS.to_data(st)
    odd = SS.from_data({"hull": [2, "x", 0], "boats": "ROCKET", "length": 900, "name": "Ünité <7>", "helideck": 1, "new": 3})
    assert odd.hull == SS.Setup().hull and odd.boats == "DAVITS" and odd.length == SS.LENGTH_MAX
    assert odd.name == "UNITE 7" and odd.helideck is True


def test_random_keeps_what_is_locked_and_never_gives_the_same_ship():
    base = SS.Setup()
    for seed in range(60):
        st = SS.random_setup(seed, base)
        assert st == SS.random_setup(seed, base) and st.scheme != base.scheme and st.name != base.name
        paint = SS.random_setup(seed, base, keep_setup=True)
        assert [getattr(paint, k) for k in SS.SETUP_KEYS] == [getattr(base, k) for k in SS.SETUP_KEYS]
        built = SS.random_setup(seed, base, keep_paint=True)
        assert [getattr(built, k) for k in SS.PAINT_KEYS + ("scheme", "name")] == [
            getattr(base, k) for k in SS.PAINT_KEYS + ("scheme", "name")]
        assert built.shape != base.shape
        base = st


def test_todays_ship_is_the_start_value():
    for kind in ("DECK", "QUAY"):
        a = S.build(kind, SIZE, "DETAILED", 0.0, look="REAL")
        b = lay_of(kind)
        assert [repr(x) for x in a.all_shapes()] == [repr(x) for x in b.all_shapes()] and not b.ship_words


@pytest.mark.parametrize("size", [(1.0, 0.6, 0.2), SIZE, (25.0, 8.0, 14.0), (60.0, 20.0, 30.0)])
@pytest.mark.parametrize("house", ["FORE", "AFT"])
def test_every_set_up_leaves_the_machine_its_place(size, house):
    for length in (0.0, 40.0, 75.0, 160.0):
        for crane_n, edge, funnels in (("ONE", "RAIL", "TWIN"), ("TWO", "BULWARK", "RAKED")):
            for kind in ("DECK", "QUAY"):
                lay = lay_of(kind, size, "SIMPLE", length=length, house_at=house, crane_n=crane_n, edge=edge, funnels=funnels,
                             helideck=True, cargo_rail=True, boats="FREEFALL", logo=2.0)
                hull = hull_of(lay)
                if hull is None:
                    assert kind == "QUAY" and size[0] > 50
                    continue
                if length and kind == "QUAY":
                    assert abs(hull.length - length) < 0.1
                if length and kind == "DECK" and abs(hull.length - length) > 0.5:
                    assert hull.length > length and any("needs a ship of" in w for w in lay.ship_words)
                for role in ("structure", "contents"):
                    for sh in lay.parts.get(role, ()):
                        box = S.footprint(sh)
                        assert all(math.isfinite(v) for v in box)
                        if not isinstance(sh, S.Loft):
                            assert not S.overlaps_keepout(sh, lay.keepout), (sh.mat, box)
                        if sh.mat == "ship_crane" and box[4] < hull.z + 1.0:      # a crane stands on the deck, not beside it
                            out = max(abs(box[2] - hull.y), abs(box[3] - hull.y))
                            assert out <= hull.half_beam((box[0] + box[1]) / 2, hull.z) + 0.05, (kind, length, box)


def test_each_choice_adds_its_part():
    def mats(**kw):
        return [sh.mat for sh in lay_of("QUAY", length=90.0, **kw).all_shapes()]
    plain = mats()
    assert "ship_crane" not in plain and "ship_heli" not in plain
    one, two = mats(crane_n="ONE").count("ship_crane"), mats(crane_n="TWO").count("ship_crane")
    assert one > 5 and two == 2 * one
    assert "ship_heli" in mats(helideck=True)
    assert mats(boats="RESCUE") != plain != mats(edge="BULWARK")
    assert len({repr(list(lay_of("QUAY", funnels=f).all_shapes())) for f, *_r in SS.CHOICES["funnels"]}) == 4
    assert len(mats(cargo_rail=True)) > len(plain) + 10


@pytest.mark.parametrize("name", ["VELDERIN", "BRELLMARIN", "THE LONGEST NAMES"])
def test_her_name_stays_on_the_short_forecastle(name):
    for length in (45.0, 90.0, 150.0):
        hull = hull_of(lay_of("QUAY", house_at="AFT", length=length, name=name))
        for sh in hull.marks(MATS):
            if sh.mat == MATS["mark"] and isinstance(sh, S.Loft):
                for x, _y, z in (p for r in sh.rings for p in r):
                    if hull.fore_s - 0.5 * hull.beam < hull.s_of(x) and z - hull.z > 0.5:
                        assert hull.s_of(x) > hull.fore_s - 0.2, "off the forecastle's side"


def test_what_does_not_fit_is_said():
    st, words = SS.fitted(SS.Setup(helideck=True, boats="FREEFALL"), 45.0)
    assert not st.helideck and st.boats == "DAVITS" and len(words) == 2
    st, words = SS.fitted(SS.Setup(helideck=True, boats="FREEFALL", house_at="AFT"), 90.0)
    assert st.helideck and st.boats == "FREEFALL" and not words


def test_the_logo_lies_on_the_plating_and_reads_the_right_way_round():
    for kind, kw in (("DECK", {}), ("QUAY", {}), ("QUAY", {"house_at": "AFT"}), ("DECK", {"funnels": "RAKED", "length": 60.0})):
        hull = hull_of(lay_of(kind, logo=2.5, **kw))
        places = hull.logo_places()
        assert len(places) == 4
        for i, grid in enumerate(places):
            a, b, d = grid[0][0], grid[0][-1], grid[-1][0]
            out = 1 if a[1] > hull.y else -1                 # seen from outside the foot's left corner is the first
            assert (b[0] - a[0]) * out < 0, "mirror writing"
            assert abs(abs(b[0] - a[0]) / (d[2] - a[2]) - 2.5) < 0.05, "a squashed logo"
            if i < 2:
                assert len(grid[0]) > 5, "a flat picture on a hollow side sinks into the plating"
                for x, y, z in (p for row in grid for p in row):
                    gap = abs(y - hull.y) - hull.half_beam(x, z)
                    assert 0.0 < gap < 0.06, "off the plating"
    assert not hull_of(lay_of(logo=0.0)).logo_places()


# ------------------------------------------------------------------------------------------- in Blender

bpy = pytest.importorskip("bpy")


@pytest.fixture(scope="module")
def made():
    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    scene = bpy.context.scene
    assert bpy.ops.fresing.import_step(filepath=STEP, quality="draft") == {"FINISHED"}
    scene.fresing.background = "DECK"
    yield scene
    fresing_render.unregister()


def objs(scene):
    from fresing_render.blender import surroundings
    return {ob.name: ob for ob in surroundings._objects(scene)}


def fresh(scene):
    from fresing_render.blender import ship
    ship.apply(scene, SS.Setup())
    scene.fresing.background = "DECK"
    return scene.fresing


def test_a_colour_builds_nothing_and_a_shape_does(made):
    s = fresh(made)
    before = {n: ob.data.as_pointer() for n, ob in objs(made).items()}
    s.ship.scheme = "RED"
    red = SS.SCHEME["RED"][3]["hull"]
    assert {n: ob.data.as_pointer() for n, ob in objs(made).items()} == before
    painted = [ob for ob in objs(made).values() if "fr_ship_hull" in ob]
    assert painted and all(abs(a - b) < 1e-4 for ob in painted for a, b in zip(ob["fr_ship_hull"], red))
    s.ship.hull = (0.2, 0.0, 0.2)
    assert s.ship.scheme == "OWN" and abs(painted[0]["fr_ship_hull"][2] - 0.2) < 1e-4
    assert {n: ob.data.as_pointer() for n, ob in objs(made).items()} == before
    s.ship.helideck = True
    s.ship.own_length = True
    assert any(m.name.endswith("ship_heli") for ob in objs(made).values() for m in ob.data.materials if m)
    from fresing_render.blender import ship
    assert abs(ship.length_now(made) - 80.0) < 0.1 and not ship.left_out(made)


def test_random_keeps_the_locked_half(made):
    s = fresh(made)
    s.ship.keep_paint = True
    assert bpy.ops.fresing.ship_random(seed=5) == {"FINISHED"}
    assert s.ship.scheme == "BLUE" and s.ship.ship_name == SS.NAME
    s.ship.keep_setup = True
    assert bpy.ops.fresing.ship_random(seed=6) == {"CANCELLED"}
    s.ship.keep_paint = s.ship.keep_setup = False
    assert bpy.ops.fresing.ship_random(seed=6) == {"FINISHED"} and s.ship.scheme != "BLUE"
    s.env_look = "PLAIN"
    assert not bpy.ops.fresing.ship_random.poll()
    s.env_look = "REAL"


def test_company_colours_and_logo_come_from_the_brand_kit(made):
    from fresing_render.blender import ship, video
    from fresing_render.core import brand
    s = fresh(made)
    s.brand_color1, s.brand_color2 = (0.0, 0.2, 0.2), (0.8, 0.3, 0.0)
    s.brand_logo = ""
    s.ship.scheme = "COMPANY"
    assert tuple(round(c, 3) for c in s.ship.hull) == (0.0, 0.2, 0.2) and not s.ship.logo
    assert "FR ship logo" not in objs(made)
    s.brand_logo = os.path.join(video.brand_dir(), brand.SHIPPED_LOGO)
    s.ship.scheme = "COMPANY"
    assert s.ship.logo and len(objs(made)["FR ship logo"].data.polygons) > 40
    assert bpy.data.images["FR ship logo"].packed_file is not None, "the logo would be missing on another PC"
    s.brand_logo = ""                                             # (the kit's file is gone: the project keeps its picture)
    assert ship.logo_ratio() > 0
    s.ship.scheme = "GREEN"
    assert not s.ship.logo and "FR ship logo" not in objs(made)


def test_a_saved_scene_and_a_template_keep_her(made):
    from fresing_render.blender import ship, states
    s = fresh(made)
    states.save_shot(made, "Before")
    today = json.loads(s.shots["Before"].world)
    assert today["ship"] == {}
    ship.apply(made, SS.random_setup(3))
    want = ship.text_of(s)
    states.save_shot(made, "Other")
    states.apply_shot(made, "Before")
    assert ship.data_of(s) == {}
    states.apply_shot(made, "Other")
    assert ship.text_of(s) == want
    changes = states.start_scene_changes(made, "Before")
    assert [c[0] for c in changes] == ["ship"] and "Dark blue" in states.start_scene_words(changes)
    # one saved before this existed has today's ship
    del today["ship"]
    s.shots["Before"].world = json.dumps(today)
    states.apply_shot(made, "Before")
    assert ship.data_of(s) == {}
    # one without a ship leaves her as she is
    s.background = "COLOR"
    states.save_shot(made, "Studio")
    ship.apply(made, SS.random_setup(3))
    states.apply_shot(made, "Studio")
    assert ship.text_of(s) == want


def test_an_older_project_is_not_repainted(made):
    """Its materials do not read a colour from the object: nothing is written, nothing built, until she gets another paint."""
    from fresing_render.blender import surroundings
    s = fresh(made)
    root = surroundings.root_object()
    assert "ship" not in json.loads(root["fr_key"])
    for ob in objs(made).values():
        for k in [k for k in ob.keys() if k.startswith("fr_ship_")]:
            del ob[k]
        for m in ob.data.materials:
            if m is not None and "fr_out_v" in m:
                m["fr_out_v"] = 2
    names = {ob.as_pointer() for ob in objs(made).values()}
    s.exposure = 0.2
    surroundings.ensure(made, s)
    assert {ob.as_pointer() for ob in objs(made).values()} == names
    assert not any("fr_ship_hull" in ob for ob in objs(made).values())
    s.ship.scheme = "GREEN"
    assert any("fr_ship_hull" in ob for ob in objs(made).values())
    assert all(m.get("fr_out_v", 3) == 3 for ob in objs(made).values() for m in ob.data.materials if m)


def test_the_client_view_does_not_offer_the_ship(made, monkeypatch):
    """A customer looks at the ship, he does not repaint her: neither the row nor its fold is drawn while the view is locked."""
    from fresing_render.blender import lock, ship
    from fresing_render.core import functions as F

    class Boom:
        def __getattr__(self, name):
            raise AssertionError(f"drawn in the Client view: {name}")

    s = fresh(made)
    assert not F.FUNCTIONS["scene.ship"].shown_in("client") and F.FUNCTIONS["scene.ship"].shown_in("offshore")
    import bpy
    with pytest.raises(AssertionError, match="drawn"):
        ship.draw(Boom(), Boom(), bpy.context, s)
    monkeypatch.setattr(lock, "ON", [True])
    ship.draw(Boom(), Boom(), bpy.context, s)


def test_the_deck_cranes_lie_folded_in_their_rests():
    """The owner's word on the first drawing: "The cranes looks wrong" – the jib stood as a loose stick over the boom. Now it
    folds in under the boom, everything stands on the deck, and two cranes are each other's mirror image."""
    from fresing_render.core import ship_hull
    for length in (45, 90, 155):
        for house in ("FORE", "AFT"):
            lay = lay_of("DECK", (6.4, 2.4, 2), "SIMPLE", length=length, house_at=house, crane_n="TWO")
            hull = lay.ship
            groups = hull.cranes()
            assert len(groups) == 2
            boxes = [[S.footprint(sh) for sh in g] for g in groups]
            for g in groups:                                                             # on the deck, not in it
                low = [p[2] for sh in g for p in (getattr(sh, "pts", None) or ((sh.p0, sh.p1) if hasattr(sh, "p0") else ((0, 0, sh.z),)))]
                assert min(low) == pytest.approx(hull.z, abs=0.02)
            for i in (2, 3):                                                             # port and starboard
                a = max(abs(b[i] - hull.y) for b in boxes[0])
                assert a == pytest.approx(max(abs(b[5 - i] - hull.y) for b in boxes[1]), abs=0.02)
            quads = [sh for sh in groups[0] if type(sh).__name__ == "Quad"]
            k = min(1.45, max(0.62, hull.beam / 17.0))
            spans = [(max(p[0] for p in q.pts) - min(p[0] for p in q.pts), max(p[2] for p in q.pts)) for q in quads]
            long = sorted({round(top, 2) for span, top in spans if span > 2.0 * k})
            hinge = hull.z + 5.9 * k                                                    # the boom's middle line
            assert min(long) < hinge - 0.8 * k and max(long) < hinge + 0.6 * k          # the jib under it, nothing long over it


def test_nothing_on_deck_runs_through_a_crane():
    """Cargo rail, bollards and containers stop at a crane's foot and its boom rest."""
    for kind, length, house in (("DECK", 90, "AFT"), ("DECK", 45, "FORE"), ("QUAY", 110, "FORE"), ("QUAY", 90, "AFT")):
        lay = lay_of(kind, (6.4, 2.4, 2), length=length, house_at=house, crane_n="TWO", cargo_rail=True)
        assert lay.standing, (kind, length, house)
        for sh in lay.parts["contents"]:
            if sh.mat in ("rail_yellow", "bollard") or sh.mat.startswith("container"):
                assert not S.runs_into([sh], lay.standing), (kind, length, house, sh)
