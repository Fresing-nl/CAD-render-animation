"""1017n2 · Furniture chosen by hand at Full detail."""
SECS = 193
import bpy  # noqa: F401
import numpy as np
import pytest

from fresing_render.core import props_detail
from fresing_render.core.vehicles import cab_kit, cab_room as room, cab_things, kit, looks, page, parts, spec
from fresing_render.core.vehicles.cab_inside._furniture import Furniture

CABS = [(c.id, s.id) for c in cab_kit.cabs().values() for s in c.sizes]


def catalogue():
    return [m for m in room.SHELF.list("inner") if isinstance(m, Furniture)]


def test_independent_furniture():
    from collections import Counter
    fields = {f.id: f for f in room.fields({"quality": "full"})}
    assert {"in_table", "in_cold"} <= fields.keys()
    assert "in_table" not in {f.id for f in room.fields({"design": "truck_long_square"})}
    assert Counter(m.id.split("_")[0] for m in catalogue()) == dict(
        bed=6, upper=3, cold=5, roof=5, curtain=6, locker=7, table=6)
    for m in catalogue():
        assert m.id in fields[m.slot].ids()
        assert m.fields[0].options[0].id == m.cover.standard
        assert set(m.fields[0].ids()) == set(m.cover.options())
        assert not m.weight


def test_page_and_personal_things():
    p = page.Page(spec.new("truck", design="truck_long_square", cab="high", quality="full", seed=3))
    before = spec.write(p.sp)
    assert p.choose("in_bunk_low", "bed_waist")
    assert p.choose("in_bunk_low_material", "cab_twill")
    assert "aisle" in p.why_not("in_cold", "cold_chest")
    assert p.choose("in_table", "table_board")
    state = spec.write(p.sp)
    assert p.quality("") and p.quality("full") and spec.write(p.sp) == state
    assert spec.read(state)["in_bunk_low_material"] == "cab_twill"
    assert p.choose("cab_set", "work") and p.choose("cab_set", "standard")
    assert spec.write(p.sp) == before
    assert p.choose("in_cold", "cold_twin")
    assert "same space" in p.why_not("in_table", "table_dinette")
    r = room.room("long_square", "high")
    load = dict(cab_items=[["cushion", {"place": "bunk"}]])
    assert cab_things.fit(r, dict(load, in_cold="cold_twin"))[1]
    assert not cab_things.fit(r, load)[1]
    assert "seat" in room.filled(room.room("electric", "high"), {"in_cold": "cold_twin"})[1][0][1]


def test_every_type_can_be_installed():
    ids = {m.id for m in catalogue()}
    for key in (("long_square", "high"), ("long_round", "extra_high"), ("electric", "high")):
        r = room.room(*key)
        for m in catalogue():
            if not room.filled(r, {m.slot: m.id})[1]:
                ids.discard(m.id)
    assert not ids


def lying(st, model, r):
    # Lay the app's complete unhelmeted 1.75 m person face up, not just
    # a height gauge. Keep both elbows inside the narrower ends.
    body = np.concatenate([props_detail._points(q) for q in props_detail.person(helmet=False)])
    pose = {"extension": 1., "insert": 1.} if st.part.id == "bed_slide" else {}
    deployed = parts.opened(model.parts, model.doors, pose)
    deck = np.concatenate([p.V for p in deployed if p.name == "BED DECK"])
    top = max(p.V[:, 2].max() for p in model.parts if p.name == "TICKING")
    x, y, z = body.T
    points = np.column_stack((x*r.hand+.35, (z-.875)*r.hand, top+y.max()-y))
    assert np.all(points[:, :2].min(0) >= deck[:, :2].min(0))
    assert np.all(points[:, :2].max(0) <= deck[:, :2].max(0))
    assert r.inside(points+st.place.at, slack=.001).all()


@pytest.mark.parametrize("kind,size", CABS)
def test_room(kind, size):
    for drive in ("left", "right"):
        r = room.room(kind, size, drive)
        original = room.places(r).copy()
        seated(r)
        for m in catalogue():
            sts, no = room.filled(r, {m.slot: m.id})
            if no:
                assert no[0][0] == m.slot and len(no[0][1]) > 25
                assert not any(st.part.id == m.id for st in sts)
                continue
            st = next(s for s in sts if s.part.id == m.id)
            model = m.make(st.v.at("full", True))
            assert 0 < kit.triangles(model.parts) <= 45000
            assert not room.misplaced(m, st.place, r, model=model)
            assert all(p.mat in looks.KEYS and p.name.isupper() for p in model.parts)
            assert {p.node for p in model.parts} - {"body"} == set(model.doors)
            if m.id.startswith(("bed_", "upper_")):
                lying(st, model, r)
            for share in (.5, 1.) if model.doors else ():
                moved = parts.opened(model.parts, model.doors, dict.fromkeys(model.doors, share))
                points = np.concatenate([q.V for q in moved if q.node != "body"])+st.place.at
                assert r.inside(points, slack=.004).all(), (m.id, share)
        assert room.places(r) == original


def seated(r):
    """IK at the survey hip. Reach each moving control separately."""
    from fresing_render.core import person_rig as rig
    fig = rig.Figure()
    pose = fig.rest()
    pose.local["pelvis"] = rig.rz(np.pi/2)
    pose.pelvis += np.subtract(r.hip, (fig.hip(pose, "l")+fig.hip(pose, "r"))/2)
    for side, sign in (("l", 1), ("r", -1)):
        grip = np.array(r.wheel)+[0., sign*room.DRIVER["wheel_r"], 0.]
        wrist = grip+.075*fig.k*rig.unit(fig.shoulder(pose, side)-grip)
        assert fig.arm_ik(pose, side, wrist) < .001

    hand = "r" if r.hand == 1 else "l"
    seen = set()
    for st in room.filled(r)[0]:
        if st.place.slot not in ("in_pedals", "in_levers"):
            continue
        model = st.part.make(st.v.at("full", True))
        for q in model.parts:
            if q.name in ("SELECTOR GRIP", "PARK GRIP"):
                grip = q.V.mean(0)+st.place.at
                wrist = grip+.075*fig.k*rig.unit(fig.shoulder(pose, hand)-grip)
                assert fig.arm_ik(pose, hand, wrist) < .001
                seen.add(q.name)
            elif q.name in ("BRAKE PAD", "ACCELERATOR PAD"):
                toe = q.V[q.V[:, 2].argmax()]+st.place.at
                toe[1] = q.V[:, 1].mean()+st.place.at[1]
                pitch = np.arcsin((toe[2]-r.floor-.01)/(.272*fig.k))
                foot = rig.rz(np.pi/2) @ rig.rx(-pitch)
                ankle = toe+foot @ (np.array((0, .212, props_detail.ANKLE_H))*fig.k)
                assert fig.leg_ik(pose, "r", ankle, foot) < .001
                assert fig.fk(pose)["r_shin"][0][0]+.08 < r.dash
                seen.add(q.name)
    assert seen == {"SELECTOR GRIP", "PARK GRIP", "BRAKE PAD", "ACCELERATOR PAD"}


def test_drawer_stops_before_chest():
    for drive in ("left", "right"):
        r = room.room("long_square", "high", drive)
        for key in ("cold_portable", "cold_chest"):
            stands, no = room.filled(r, {"in_cold": key, "in_bunk_low": "bed_fixed"})
            assert not no
            storage = next(s for s in stands if s.place.slot == "in_under_bunk")
            box = next(s for s in stands if s.part.id == key)
            model = storage.part.make(storage.v.at("full", True))
            drawer = parts.opened(model.parts, model.doors, {"drawer": 1.})
            chest = box.part.make(box.v.at("full", True))
            front = max(p.V[:, 0].max() for p in drawer)+storage.place.at[0]
            rear = min(p.V[:, 0].min() for p in chest.parts)+box.place.at[0]
            assert rear > front+.015


def test_folding_desk_and_sun_shade():
    from mathutils.bvhtree import BVHTree

    def tree(ps, at):
        mesh = kit.join(ps)
        return BVHTree.FromPolygons(mesh.V+at, mesh.T, all_triangles=True)

    for drive in ("left", "right"):
        r = room.room("long_round", "extra_high", drive)
        stands, no = room.filled(r, {"in_table": "table_fold"})
        assert not no
        desk = next(s for s in stands if s.place.slot == "in_table")
        shades = next(s for s in stands if s.place.slot == "in_curtains")
        model = desk.part.make(desk.v.at("full", True))
        shade = shades.part.make(shades.v.at("full", True))
        for down in (0., 1.):
            blinds = tree(parts.opened(shade.parts, shade.doors, dict.fromkeys(shade.doors, down)), shades.place.at)
            for share in np.linspace(0, 1, 9):
                leaf = parts.opened(model.parts, model.doors, {"leaf": share})
                assert not blinds.overlap(tree(leaf, desk.place.at))


def test_divider_stays_out_of_the_upper_bed():
    for drive in ("left", "right"):
        r = room.room("long_round", "extra_high", drive)
        for bed in ("upper_fold", "upper_shelf"):
            choices = {"in_bunk_high": bed, "in_curtains": "curtain_divide"}
            refused = room.filled(r, choices)[1]
            assert refused[0][0] == "in_curtains" and "side wings" in refused[0][1]
            choices["in_curtains"] = "curtain_wings"
            assert not room.filled(r, choices)[1]
        assert not room.filled(r, {"in_bunk_high": "upper_sling", "in_curtains": "curtain_divide"})[1]


def test_bedding_is_chosen_separately_and_moves_with_the_deck():
    p = page.Page(spec.new("truck", design="truck_long_square", cab="high", quality="full", seed=3))
    assert p.choose("in_bunk_low", "bed_lift")
    for key, mat in (("pillow","rail_linen"), ("sheet","cab_plain"), ("blanket","cab_twill")):
        assert p.choose("in_bunk_low_"+key, mat)
    saved = spec.read(spec.write(p.sp))
    from fresing_render.core.vehicles import truck_frame
    st = next(s for s in truck_frame.FRAME.layout(saved).inner[0] if s.place.slot == "in_bunk_low")
    model = st.part.make(st.v.at("full", True))
    for name in ("PILLOW", "BLANKET", "SHEET"):
        cover, = [q for q in model.parts if q.name == name]
        assert cover.mat == saved["in_bunk_low_"+name.lower()]
        assert cover.node == "lift"
        assert any(q.name == name+" SEAM" and q.node == "lift" for q in model.parts)
    assert kit.triangles(model.parts) <= 45000
