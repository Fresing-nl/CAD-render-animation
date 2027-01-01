"""1017m – cab choices through the same page, layout and meshes as a placed truck."""

SECS = 154      # until a run has recorded it (task 1022)
from types import SimpleNamespace

import bpy  # noqa: F401
import numpy as np
import pytest

from fresing_render.core.vehicles import cab_kit, cab_room, kit, looks, modular, page, spec, truck_frame


def test_page_add_change_and_keep():
    vehicle = spec.new("truck", design="truck_town", quality="full")
    assert spec.field_of(vehicle, "cab_plates")
    p = page.Page(vehicle)
    assert p.add("cab_plates", "driver")
    assert p.choose("cab_plates.0.name", "Árén")
    assert p.choose("cab_plates.0.form", "neon")
    assert p.add("cab_items", "cup")
    assert p.add("cab_items", "cup")
    assert not p.add("cab_plates", "driver")
    saved = spec.read(spec.write(p.sp))
    assert spec.value(saved, "cab_plates")[0][1]["name"] == "Árén"
    assert len(spec.value(saved, "cab_items")) == 2
    assert spec.problems(saved) == []


def test_when_the_ledge_is_full():
    vehicle = spec.new("truck", design="truck_long_round", quality="full")
    p = page.Page(vehicle)
    for i in range(2):
        assert p.add("cab_items", "cup")
        assert p.choose(f"cab_items.{i}.place", "dash")
    before = spec.write(p.sp)
    assert not p.choose("cab_items", [["cup", {"place": "dash"}]]*3)
    assert "room" in " ".join(p.said) and spec.write(p.sp) == before
    assert p.take("cab_items", 0)
    assert p.add("cab_items", "cup")


def test_names_stay_out_of_diagnostics_and_mesh_ids():
    vehicle = spec.new("truck", design="truck_town", quality="full")
    p = page.Page(vehicle)
    assert p.add("cab_plates", "driver")
    for bad in ("私の名前", "Q"*49, "bad\x07"):
        assert not p.choose("cab_plates.0.name", bad)
        assert bad not in str(p.said)
        assert "Latin" in str(p.said)
    assert p.choose("cab_plates.0.name", "Hélène")
    lay = truck_frame.FRAME.layout(p.sp)
    plates = [q for q in modular.pieces_at(lay, "full") if q.module.id == "cab_name_plate"]
    assert len(plates) == 1 and "Hélène" not in plates[0].key
    assert "Hélène" not in spec.title(p.sp) and "Hélène" not in page.said_of(p.sp, "cab_plates")
    assert not any(q.module.id == "cab_name_plate" for q in modular.pieces_at(lay, "close"))
    assert p.quality("")
    assert p.quality("full")
    assert p.sub_value("cab_plates.0.name")[0] == "Hélène"


def test_plates_have_sides_and_light():
    from fresing_render.core.vehicles.cab_things_list import _plates as P
    assert len(P.FORMS) >= 8 and len(P.STYLES) >= 6
    shapes = set()
    for i, form in enumerate(P.FORMS):
        v = P.values("driver", dict(name="ÄèžçØ", form=form, style=P.STYLES[i%6]), 2)
        m = P.make(SimpleNamespace(**v, rise=111))
        assert bool(m.lamps) == (form in ("neon", "backlit"))
        assert all(q.mat in looks.KEYS and q.name.isupper() for q in m.parts)
        q = next(q for q in m.parts if q.name == "NAME LETTERS")
        assert q.V[:, 0].min() > .0049
        assert np.isfinite(q.N).all()
        shapes.add(q.V.tobytes())
    assert len(shapes) >= 6
    v = dict(name="W"*48, style="dotted", size="small")
    m = P.make(SimpleNamespace(**P.values("driver", v, 0), rise=111))
    q = next(q for q in m.parts if q.name == "NAME LETTERS")
    assert np.max(abs(q.V[:, 1])) <= .101
    assert np.ptp(q.V[:, 2]) < .02
    assert kit.triangles(m.parts) <= modular.FULL_MOST["inside"]
    assert all(P.rows(c) for c in P.TEXT.letters)


def test_every_drawing_and_moving_part():
    from fresing_render.core.vehicles import cab_things as C, parts
    assert len(C.catalogue()) >= 40
    r = cab_room.room("long_round", "high")
    for key, thing in C.catalogue().items():
        fitted, bad = C.fit(r, {"cab_items": [key]})
        assert not bad, key
        lay = SimpleNamespace(room=r, one=lambda _: "standard", cab_fittings=fitted,
                              cab=SimpleNamespace(stands=None), cab_values=lambda: SimpleNamespace(_got={}))
        cab = SimpleNamespace(kind="cab", at=(0, 0, 0), prefix="")
        p = C.pieces(lay, [cab])[-1]
        m = modular.model_of(p, "full", True, truck_frame.BUDGET)
        assert 0 < kit.triangles(m.parts) < 10000
        assert all(q.mat in looks.KEYS and q.name.isupper() and np.isfinite(q.N).all() for q in m.parts)
        assert {q.node for q in m.parts} - {"body"} == set(m.doors)
        assert {q.lamp.split(":")[0] for q in m.parts if q.lamp} == {lamp.name for lamp in m.lamps}
        if thing.powered:
            assert any("SOCKET" in q.name for q in m.parts)
        for f in (0, .5, 1) if thing.swings else (0,):
            moved = parts.opened(m.parts, m.doors, dict.fromkeys(m.doors, f))
            points = np.concatenate([q.V for q in moved if q.name not in ("BROW BRACKET", "POCKET CLIP", "WALL CLEAT", "ROOF PAD")])
            assert r._in(points+p.at).max() < .003, key
            if thing.swings:
                assert "pendant" in m.doors and np.max(abs(points[:, 1])) <= thing.size[1]*.0005


CABS = [(c.id, s.id) for c in cab_kit.cabs().values() for s in c.sizes]


@pytest.fixture(scope="module")
def accessory_model():
    # The truck shares equal shapes across all placements. Build each of those once here too.
    models = {}

    def model(p):
        if p.key not in models:
            models[p.key] = modular.model_of(p, "full", True, truck_frame.BUDGET)
        return models[p.key]

    return model


@pytest.fixture(scope="module")
def inside_count():
    # The 38 placements share many shapes. Keep just the triangle counts.
    counts = {}

    def count(room):
        total = 0
        for st in cab_room.filled(room)[0]:
            if st.place.slot not in cab_room.INSIDE:
                continue
            key = st.part.id, st.v.key()
            if key not in counts:
                counts[key] = kit.triangles(st.part.make(st.v.at("full", True)).parts)
            total += (2 if st.place.pair else 1) * counts[key]
        return total

    return count


@pytest.mark.parametrize("kind,size", CABS[:6])
@pytest.mark.parametrize("side", ("left", "right"))
def test_every_mount_and_cab(kind, size, side, accessory_model, inside_count):
    check_mounts(kind, size, side, accessory_model, inside_count)


def check_mounts(kind, size, side, accessory_model, inside_count):
    from fresing_render.core.vehicles import cab_things as C
    from itertools import combinations
    r = cab_room.room(kind, size, side)
    spots = C.places(r)
    assert ("bunk" in spots) == r.bunk
    assert all(p.fixing and min(p.size) >= 0 for p in spots.values())
    for key, t in C.catalogue().items():
        fit, bad = C.fit(r, {"cab_items": [key]})
        assert bool(fit) != bool(bad)
        if bad:
            assert t.label in bad[0][1] and "room" in bad[0][1]
            continue
        assert fit[0].place.name in t.places.split()
    boards = [[i, {"size": "large"}] for i in C.plates.PERSON]
    sp = dict(cab_load="full", cab_number=123, cab_plates=boards)
    done, bad = C.fit(r, sp)
    assert not bad
    assert len([q for q in done if q.key == "plate"]) == 4
    assert done[0].at[1]*r.hand > 0 and done[1].at[1]*r.hand < 0
    assert done == C.fit(r, sp)[0]
    assert not any(C.intersect(a, b) for a,b in combinations(done, 2))
    assert C.fit(r, {}) == ([], [])
    assert len(C.fit(r, {"cab_load": "few"})[0]) == 3
    assert C.fit(r, dict(sp, cab_number=127))[0] != done
    lay = SimpleNamespace(room=r, one=lambda _: "standard", cab_fittings=done,
                          cab=SimpleNamespace(stands=None), cab_values=lambda: SimpleNamespace(_got={}))
    cab = SimpleNamespace(kind="cab", at=(0, 0, 0), prefix="")
    total = inside_count(r)
    for p, q in zip(C.pieces(lay, [cab])[1:], done, strict=True):
        model = accessory_model(p)
        total += kit.triangles(model.parts)
        pts = np.concatenate([a.V+p.at for a in model.parts
                              if a.name not in ("BROW BRACKET", "WALL CLEAT", "POCKET CLIP", "ROOF PAD")])
        assert r._in(pts).max() < .004, q.key
        if q.key == "plate":
            assert pts[:, 2].max() < r.eye[2]-.1
        if q.place.name in ("visor", "header", "pillar"):
            assert pts[:, 2].min() > r.eye[2]+.055
        if q.place.name in ("floor", "console"):
            assert (pts[:, 1]*r.hand).max() < cab_room.places(r)["in_levers"].at[1]*r.hand-.08
    assert total <= 350000


def test_private_text_belongs_to_the_project():
    from fresing_render.core.vehicles import own
    custom = "InventedTestWord"
    vehicle = spec.new("truck", design="truck_town", quality="full",
                       cab_plates=[["driver", {"form": "neon", "name": custom}]])
    assert custom in spec.write(vehicle)
    assert custom not in spec.shape_key(vehicle)
    assert custom not in own.text(vehicle, "Example")
    for result in (page.another_of([vehicle], vehicle, 415), page.another(vehicle, 2, {"design", "cab_plates"})):
        assert custom not in spec.write(result)
    assert custom in spec.write(vehicle)


def test_driver_side_and_door_movement():
    from fresing_render.core.vehicles import parts
    for drive in ("standard", "right"):
        sp = spec.new("truck", design="truck_town", quality="full", drive=drive, cab_items=["atlas", "dice", "strip"])
        lay = truck_frame.FRAME.layout(sp)
        fitted = [p for p in modular.pieces_at(lay, "full") if p.module.id.startswith("cab_item_")]
        assert len(fitted) == 3
        atlas = next(p for p in fitted if p.module.id.endswith("atlas"))
        node = "door_fr" if drive == "standard" else "door_fl"
        m = modular.model_of(atlas, "full", True, truck_frame.BUDGET)
        assert set(m.doors) == {node}
        ys = []
        for f in (0, .5, 1):
            points = np.concatenate([q.V+atlas.at for q in parts.opened(m.parts, m.doors, {node: f})])
            ys.append(abs(points[:, 1].mean()))
        assert ys[0] < ys[1] < ys[2]


def test_short_bonnet_keeps_explicit_tray_free():
    from fresing_render.core.vehicles import cab_things as C
    for side in ("left", "right"):
        r = cab_room.room("old_bonnet", "day", side)
        chosen = dict(in_things="work", cab_load="full")
        fitted, bad = C.fit(r, chosen)
        assert not bad and sum(q.key == "plate" for q in fitted) == 1
        for person in ("passenger", "second"):
            _, bad = C.fit(r, dict(chosen, cab_plates=[person]))
            assert "tray" in bad[0][1]


def test_four_long_engraved_plates_and_repeated_accessories(accessory_model, inside_count):
    from fresing_render.core.vehicles import cab_things as C
    r = cab_room.room("long_round", "high")
    letter = max(C.plates.TEXT.letters, key=lambda c: sum(b.bit_count() for b in C.plates.rows(c)))
    boards = [[who, dict(form="engraved", style="dotted", name=letter*48)] for who in C.plates.PERSON]
    requested = ["pebble"]*26 + ["dice"]*11 + ["first_aid"]*2 + ["strip", "mat", "atlas"]
    done, _ = C.fit(r, dict(cab_items=requested, cab_plates=boards))
    assert len(done) >= 40
    lay = SimpleNamespace(room=r, one=lambda _: "standard", cab_fittings=done,
                          cab=SimpleNamespace(stands=None), cab_values=lambda: SimpleNamespace(_got={}))
    cab = SimpleNamespace(kind="cab", at=(0, 0, 0), prefix="")
    total = inside_count(r) + sum(kit.triangles(accessory_model(p).parts) for p in C.pieces(lay, [cab])[1:])
    assert total <= 350000


def test_preset_plates_can_be_edited_and_removed():
    v = spec.new("truck", design="truck_town", quality="full", cab_load="full")
    p = page.Page(v)
    assert len(spec.value(p.sp, "cab_plates")) == 2
    assert "cab_plates" not in spec.write(v)
    assert p.choose("cab_plates.0.name", "Miko")
    assert p.sub_value("cab_plates.0.name")[0] == "Miko"
    assert p.take("cab_plates", 1) and p.take("cab_plates", 0)
    assert spec.value(p.sp, "cab_plates") == []
    assert not any(q.key == "plate" for q in truck_frame.FRAME.layout(p.sp).cab_fittings)


def test_full_detail_switch_alone_preserves_truck_page_choices():
    """Same two comparisons as s_grille in tools/ui_test_truck_page.py."""
    p = page.Page(spec.new("truck", design="truck_town"))
    before = dict(p.sp)
    assert p.quality("full")
    assert p.sp == {**before, "quality": "full"}
    assert spec.value(p.sp, "in_floor") == "standard"
    assert spec.value(p.sp, "cab_load") == "standard"
    assert spec.value(p.sp, "cab_number") == 0
    assert spec.value(p.sp, "cab_plates") == []
    assert p.quality("") and p.sp == before
    assert p.quality("full") and p.choose("in_floor", "show_floor")
    assert p.add("cab_plates", "driver") and p.choose("cab_plates.0.name", "Miko")
    saved = dict(p.sp)
    assert p.quality("") and p.quality("full") and p.sp == saved
