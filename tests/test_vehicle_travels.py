"""Task 0968: the vehicle page writes over the right file, a logo goes along in it and stands only where there is a place, and a part that is keyed, driven or
carries something stays the same thing when the vehicle gets another shape."""
import json
import os
import random

import bpy
import numpy as np
import pytest
from mathutils import Matrix
from test_vehicle_keeps import cube, place, same
from test_vehicle_ready import logos, truck
from test_vehicle_sets import scene, shapes  # noqa: F401  (fixtures)

from fresing_render.blender import lamps, locations, ops_truck_page as P, ops_vehicles as O, vehicle_sets as T, vehicles as B
from fresing_render.core import brand
from fresing_render.core.vehicles import own as OW, page as PG, spec as S

SPLIT_FROM = "test_vehicle_ready"
ops = bpy.ops.fresing


def mixer(**kw):
    return S.change(truck("mixer", "8x4"), **kw) if kw else truck("mixer", "8x4")


def with_logo(sp, name="Sample", at=("drum",)):
    return {**sp, "paint": {**sp["paint"], "kit": name, "logo_at": list(at)}}


# ---- Save over (0959c 4) ---------------------------------------------------------------------------------------------------

def test_random_lets_go_of_the_file_and_back_brings_it_again():
    mine = [mixer(), truck("refuse", "6x2")]
    for want in PG.MINE:
        p = PG.Page(mixer())
        p.put(mixer(), "/x/Mixer.frvehicle")
        p.mine = want
        p.random(4, "", mine)
        assert p.own == "", want
        assert p.back() and p.own == "/x/Mixer.frvehicle"
        p.random(4, PG.PAINT)                                             # (only its paint: still the same vehicle)
        assert p.own == "/x/Mixer.frvehicle"


# ---- places for a logo (0959c 9) -------------------------------------------------------------------------------------------

def test_only_places_this_tank_has_are_offered():
    p = PG.Page(mixer())
    p.logo("Sample")
    assert "tank" in p.places()
    p.logo_on("tank")
    p.logo_on("drum")
    assert p.logo_at() == ["tank"]
    assert p.choose("body_style", "side")
    assert "tank" not in p.places() and p.logo_at() == ["drum"] and "stands on the drum now" in p.said[0]
    old = with_logo(mixer(), at=("tank",))                                 # one of several that get only the tank
    q = PG.Page(mixer(), ["a", "b"])
    q.choose("body_style", "side")
    assert PG.logo_places(q.for_vehicle(old)) == ["drum"]


def test_every_place_that_is_offered_gets_a_logo(scene):                  # noqa: F811
    n = 0
    for body, axles in (("mixer", "8x4"), ("refuse", "6x2")):
        for seed in range(4):
            sp = PG.another_group(truck(body, axles), "Body", seed, {"body"})
            for k in PG.places_of(sp):
                root = T.put(scene, with_logo(sp, at=(k,)), 0, 0)
                assert logos(root), (body, seed, k)
                B.remove(scene, root)
                n += 1
    assert n > 20


# ---- a part stays the same thing (0959c 3) ---------------------------------------------------------------------------------

def parts_of(root):
    return {o[B.PART]: o for o in B.lamps._family(root) if B.PART in o}


def keyed(ob, path, *rows):
    for frame, v in rows:
        setattr(ob, path, v)
        ob.keyframe_insert(path, frame=frame)


def blue_white(sp):
    return PG.Page(sp).in_ready("blue_white")


def test_a_ready_paint_keeps_the_drum_turning(scene):                     # noqa: F811
    root = B.add(scene, with_logo(mixer(body_drum_look="plain")), parts=True)
    drum = parts_of(root)["drum"]
    keyed(drum, "rotation_euler", (1, (0, 0, 0)), (20, (.5, 0, 0)))
    follower = bpy.data.objects.new("Reads the drum", None)
    scene.collection.objects.link(follower)
    v = follower.driver_add("location", 0).driver.variables.new()
    v.type, v.targets[0].id, v.targets[0].transform_type = "TRANSFORMS", drum, "ROT_X"
    follower.animation_data.drivers[0].driver.type = "AVERAGE"
    scene.frame_set(20)
    cargo = cube(scene, "Cargo", drum, (0, 0, 1.0))
    at = {}
    for f in (1, 11, 20):
        scene.frame_set(f)
        at[f] = place(cargo), place(drum), follower.matrix_world.translation.x
    key = S.shape_key(B.spec(root))
    n, words = T.change_all(scene, [(root, blue_white(B.spec(root)))])
    assert (n, words) == (1, []) and S.shape_key(B.spec(root)) != key
    assert parts_of(root)["drum"] == drum and cargo.parent == drum and [o.parent for o in logos(root)] == [drum, drum]
    for f, (c, d, x) in at.items():
        scene.frame_set(f)
        assert same(place(cargo), c) and same(place(drum), d) and follower.matrix_world.translation.x == pytest.approx(x, abs=1e-5), f
    assert at[20][2] == pytest.approx(.5, abs=1e-4) and B.lost([(root, mixer(body_drum_look="ring"))]) == []


def test_what_a_part_is_by_hand_stays_and_a_choice_still_moves_it(scene):   # noqa: F811
    root = B.add(scene, mixer(), parts=True)
    have = parts_of(root)
    have["drum"].rotation_euler.x = .7
    c = have["wheel_fl"].driver_add("rotation_euler", 1).driver
    c.type, c.expression = "SCRIPTED", "frame * 0.1"
    B.set_level(root, "NEAR")
    T.change_all(scene, [(root, blue_white(B.spec(root)))])
    now = parts_of(root)
    assert set(now) == set(have) and all(now[k] == have[k] for k in now)
    assert now["drum"].rotation_euler.x == pytest.approx(.7) and len(now["wheel_fl"].animation_data.drivers) == 1
    assert {B._slot(o.modifiers[B.GROUP], "Level").value for o in now.values()} == {1}
    # another wheelbase and other choices: what nobody touched stands as on a new one
    for sp in (mixer(axles="6x4"), mixer(body_pose="work"), truck("refuse", "6x2"), mixer()):
        T.change_all(scene, [(root, sp)])
        fresh = B.add(scene, B.spec(root), parts=True)
        a, b = parts_of(root), parts_of(fresh)
        assert set(a) == set(b)
        bpy.context.view_layer.update()
        for k in set(a) - {"drum", "wheel_fl"}:
            assert same(root.matrix_world.inverted() @ a[k].matrix_world, b[k].matrix_world, 1e-4), k
        B.remove(scene, fresh)


def test_keys_on_a_place_count_from_where_the_part_hangs_now(scene):      # noqa: F811
    root = B.add(scene, mixer(), parts=True)
    wheel = parts_of(root)["wheel_rl"]
    x = wheel.location.x
    keyed(wheel, "location", (1, wheel.location.copy()), (10, wheel.location + wheel.location * 0 + Matrix.Translation((0, 0, .2)).translation))
    T.change_all(scene, [(root, mixer(axles="6x4"))])
    fresh = B.add(scene, mixer(axles="6x4"), parts=True)
    hung = parts_of(fresh)["wheel_rl"].location
    for f, up in ((1, 0), (10, .2)):
        scene.frame_set(f)
        p = root.matrix_world.inverted() @ place(wheel)
        assert (p.translation - hung).length == pytest.approx(up, abs=1e-4)
    assert abs(hung.x - x) > .01                                          # (or this proved nothing)


def test_what_cannot_be_carried_is_said_before(scene):                    # noqa: F811
    root = T.put(scene, mixer(), 0, 0)
    B.remove(scene, root)
    root = B.add(scene, mixer(), parts=True)
    drum = parts_of(root)["drum"]
    keyed(drum, "rotation_euler", (1, (0, 0, 0)), (20, (.5, 0, 0)))
    cargo = cube(scene, "Cargo", drum, (0, 0, 1.0))
    at, was = place(cargo), len(bpy.data.objects)
    box = truck("refuse", "6x2")
    got = B.lost([(root, box)])
    assert len(got) == 1 and "'drum'" in got[0] and "movement goes" in got[0] and "hangs on the vehicle" in got[0]
    bpy.context.view_layer.objects.active = root
    root.select_set(True)
    O.open_page([root])
    O.page().put(box)
    assert ops.veh_page(change=True) == {"CANCELLED"}
    assert "Nothing is changed yet" in O.page().said[0] and drum.name in bpy.data.objects and len(bpy.data.objects) == was
    assert ops.veh_page(change=True) == {"FINISHED"}
    assert B.spec(root)["body"] == "refuse" and cargo.parent == root and same(place(cargo), at)


def test_forty_changes_at_random_lose_no_key_unsaid(scene):               # noqa: F811
    rng, root = random.Random(5), B.add(scene, mixer(), parts=True)
    choices = [mixer(), mixer(body_style="side"), mixer(body_pose="work"), blue_white(mixer()), mixer(body_loose="none"), truck("refuse", "6x2"), mixer(axles="6x4")]
    kept = 0
    for i in range(40):
        have = parts_of(root)
        o = have[rng.choice(sorted(have))]
        keyed(o, "rotation_euler", (1, (0, 0, 0)), (20, (.1, .2, .3)))
        moving = {n: q for n, q in parts_of(root).items() if q.animation_data is not None}
        thing = cube(scene, f"Thing {i}", o, (0, 0, 1))
        at, sp = place(thing), rng.choice(choices)
        said = " ".join(B.lost([(root, sp)]))
        T.change_all(scene, [(root, sp)])
        now = parts_of(root)
        for n, q in moving.items():
            if n in now:
                assert now[n] == q and len(lamps._curves(q)) == 3, (i, n)
                kept += 1
            else:
                assert f"'{n.replace('_', ' ')}'" in said, (i, n)
        assert same(place(thing), at) and B.of(thing) == root, i
        bpy.data.objects.remove(thing)
    assert kept > 60


# ---- the logo goes along (0959c 8), the newer app is named (11) ------------------------------------------------------------

class Pc:
    """One PC: its own folders for brand kits and vehicles."""
    def __init__(self, top, monkeypatch):
        self.top, self.set = top, monkeypatch.setattr

    def use(self, name):
        at = {k: str(self.top / name / k) for k in ("brand_kits", OW.KIND)}
        for p in at.values():
            os.makedirs(p, exist_ok=True)
        real = locations.items
        self.set(locations, "paths", lambda kind: [at[kind]] if kind in at else [])
        self.set(locations, "save_folder", lambda kind, make=True: at.get(kind, ""))
        self.set(locations, "items", lambda kind, *a, **k: [("", "", os.path.join(at[kind], f), Mine) for f in sorted(os.listdir(at[kind]))] if kind == OW.KIND else real(kind, *a, **k))
        P.LIST.update(rows=[], files={}, names={})
        O.PAGE.update(page=None, show=None)
        B.remove(bpy.context.scene, *B.vehicles(bpy.context.scene))
        old = [m for m in bpy.data.meshes if B.LOGO in m]
        bpy.data.batch_remove([*{t for m in old for t in m.materials if t is not None}, *old, *bpy.data.images])
        return at


class Mine:
    level, badge = "mine", "Mine"


@pytest.fixture
def pc(scene, tmp_path, monkeypatch):                                     # noqa: F811
    yield Pc(tmp_path, monkeypatch)
    P.LIST.update(rows=[], files={}, names={})


def picture(path, w=101, h=33, colour=(1, .2, 0, 1), noise=0):
    img = bpy.data.images.new("made", w, h, alpha=True)
    a = np.tile(np.array(colour, np.float32), (h, w, 1))
    if noise:
        a[..., :3] = np.random.default_rng(noise).random((h, w, 3))
    img.pixels.foreach_set(a.ravel())
    img.filepath_raw, img.file_format = str(path), "JPEG" if str(path).endswith("jpg") else "PNG"
    img.save()
    bpy.data.images.remove(img)
    return str(path)


def kit(at, name, src):
    return brand.save_kit(at["brand_kits"], brand.BrandKit(name=name), src)


def bring(path):
    O.PAGE["page"] = PG.Page(mixer())
    assert ops.veh_own_bring(filepath=path) == {"FINISHED"}
    return O.page()


def shown(root):
    return {i.size[:] for o in logos(root) for m in o.data.materials for n in m.node_tree.nodes if n.bl_idname == "ShaderNodeTexImage" for i in (n.image,)}


def test_a_colleague_sees_the_logo(pc, scene, tmp_path):                  # noqa: F811
    at = pc.use("sender")
    kit(at, "Sample", picture(tmp_path / "s.png"))
    path = P.keep(with_logo(mixer()), "Mixer")
    assert os.path.getsize(path) < 20_000 and "Its logo is in the file too (1 kB)" in P.along(P.look(path).logos)
    here = pc.use("colleague")
    p = bring(path)
    assert p.sp["paint"]["kit"] == "Sample" and p.own.startswith(here[OW.KIND]) and "brand kit 'Sample'" in p.said[0]
    assert [k.name for k in brand.list_kits(here["brand_kits"])] == ["Sample"]
    assert shown(T.put(scene, p.sp, 0, 0)) == {(101, 33)}
    p = bring(path)                                                       # once more: the kit is there, and the same
    assert len(brand.list_kits(here["brand_kits"])) == 1 and not p.said
    third = pc.use("third")                                               # his copy goes on to the next one
    p = bring(os.path.join(here[OW.KIND], "Mixer.frvehicle"))
    assert brand.list_kits(third["brand_kits"]) and shown(T.put(scene, p.sp, 0, 0)) == {(101, 33)}


def test_another_logo_of_that_name_stays_as_it_is(pc, scene, tmp_path):   # noqa: F811
    kit(pc.use("sender"), "Sample", picture(tmp_path / "s.png"))
    path = P.keep(with_logo(mixer()), "Mixer")
    here = pc.use("colleague")
    kit(here, "Sample", picture(tmp_path / "o.png", 60, 60, (0, 0, 1, 1)))
    p = bring(path)
    assert p.sp["paint"]["kit"] == "Sample (2)" and "'Sample (2)'" in p.said[0]
    assert shown(T.put(scene, p.sp, 0, 0)) == {(101, 33)} and shown(T.put(scene, with_logo(mixer()), 0, 9)) == {(60, 60)}
    assert OW.kits_of(OW.load(p.own)) == ["Sample (2)"] and isinstance(OW.look(p.own).logos["Sample (2)"], bytes)


def test_a_vehicle_in_the_departments_folder_brings_its_logo(pc, scene, tmp_path):      # noqa: F811
    kit(pc.use("sender"), "Sample", picture(tmp_path / "s.png"))
    path = P.keep(with_logo(mixer()), "Mixer")
    here = pc.use("colleague")
    new = os.path.join(here[OW.KIND], "Mixer.frvehicle")
    with open(path, "rb") as a, open(new, "wb") as b:
        b.write(a.read())
    P.look_up()
    O.PAGE["page"] = PG.Page(truck("refuse", "6x2"))
    ops.veh_put(path=new)
    assert not O.page().said and shown(T.put(scene, O.page().sp, 0, 0)) == {(101, 33)} and not brand.list_kits(here["brand_kits"])


@pytest.mark.parametrize("name, w, h", [("l.png", 1500, 700), ("l.jpg", 1800, 900), ("s.jpg", 90, 40)])
def test_a_large_logo_is_made_smaller(pc, scene, tmp_path, name, w, h):   # noqa: F811
    kit(pc.use("sender"), "Sample", picture(tmp_path / name, w, h, noise=3))
    path = P.keep(with_logo(mixer()), "Mixer")
    got = P.look(path).logos["Sample"]
    assert isinstance(got, bytes) and len(got) <= OW.LOGO_MOST and os.path.getsize(path) < OW.BIGGEST and OW.picture_type(got)
    pc.use("colleague")
    (a, b), = shown(T.put(scene, bring(path).sp, 0, 0))
    assert a / b == pytest.approx(w / h, rel=.03)


def test_a_logo_that_cannot_come_along_is_said_on_both_sides(pc, scene, tmp_path):      # noqa: F811
    at = pc.use("sender")
    k = kit(at, "Sample", picture(tmp_path / "s.png"))
    os.remove(brand.logo_path(at["brand_kits"], k))
    path = P.keep(with_logo(mixer()), "Mixer")
    assert "'Sample' cannot be read" in P.along(P.look(path).logos)
    typed = P.keep(with_logo(mixer(), "Halmerick"), "Typed")              # a name in letters is no logo: nothing to say
    assert P.along(P.look(typed).logos) == ""
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    old, torn = tmp_path / "Old.frvehicle", tmp_path / "Torn.frvehicle"
    old.write_text(json.dumps({q: v for q, v in d.items() if q != "logos"}), encoding="utf-8")
    torn.write_text(json.dumps({**d, "logos": {"Sample": {"type": "png", "data": "@@@"}}}), encoding="utf-8")
    pc.use("colleague")
    assert "did not come along" in bring(path).said[0]
    assert "did not come along" in bring(str(torn)).said[0]
    assert "If 'Sample' on it is a logo" in bring(str(old)).said[0]
    assert not bring(typed).said


def test_a_newer_app_is_named(pc, tmp_path):
    pc.use("one")
    path = OW.save(mixer(), str(tmp_path), "Mixer", "9.0.0")
    p = bring(path)
    assert "newer Fresing Render (9.0.0)" in p.said[0] and OW.look(p.own, "0.3.0").newer
    ops.veh_put(path=p.own)
    assert "newer Fresing Render (9.0.0)" in O.page().said[0]


def test_what_is_no_picture_is_none(tmp_path):
    png = b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR"
    assert OW.picture_type(png + (9).to_bytes(4, "big") * 2) == "png"
    assert OW.picture_type(png + (90_000).to_bytes(4, "big") * 2) == ""   # (a few bytes that would unpack to gigabytes)
    for bad in (b"", b"GIF89a", png, b"\xff\xd8\xff", b"\xff\xd8\xff\xe0\0\0\0\0\0\0\0\0", b"\xff\xd8\xff\xc0\0\x11\x08\0\0\0\0\0"):
        assert OW.picture_type(bad) == "", bad
    assert OW._logos({"a": 1, "b": {"data": 4}, "c": {"words": True}, "d": None}) == {"a": "lost", "b": "lost", "c": "words", "d": "lost"} and OW._logos([]) == {}
    sp = {**with_logo(mixer(), "A"), "trailer": {"paint": {"kit": "B"}}}
    assert OW.kits_of(sp) == ["A", "B"] and OW.kits_of(OW.with_kits(sp, {"B": "C"})) == ["A", "C"]
