"""Task 0903a: slots on cabs and vans – every type's slots and every part in them, the type in slices is the type, what gives way, what moves (no scene).

The rules a new type or part must keep are tested here for whatever is on the shelf: nothing to add for one more."""
from __future__ import annotations

import re
from dataclasses import replace

import pytest

bpy = pytest.importorskip("bpy")

import numpy as np                                                   # noqa: E402

from fresing_render.core import lamps as L, vehicles as V             # noqa: E402
from fresing_render.core.vehicles import assembly, bake, kit, modular, slots as SL, spec as S, truck_frame as TF, van_frame as VF   # noqa: E402

FRAMES = {"truck": TF, "van": VF}
REAL = {"large": 0, "medium": 6, "electric": 6}                             # vans drawn after a real one, and how many parts of their own they have at least (the large one's come with task 0903c): the plain ones are not measured against them
TYPES = [("truck", t.id) for t in TF.modules("cab") if t.slots] + [("van", t.id) for t in VF.modules("van") if t.slots]


def new(kind, i, **kw):
    return V.new(kind, design=f"{kind}_{i}", **kw)


def lay(sp):
    return FRAMES[sp["kind"]].FRAME.layout(sp)


def typed(sp):
    a = lay(sp)
    return (a.cab, a.cab_values()) if sp["kind"] == "truck" else (a.van, a.shell_values())


def whole(sp, level="near", split=False):
    a, F = lay(sp), FRAMES[sp["kind"]]
    return modular.joined(a.pieces(), [], level, split, F.BUDGET)


def shut(sp, i):
    return re.sub(r"[^a-z]", "", str(sp.get(i)))


@pytest.fixture
def cab():
    """A truck cab with a slot for wheel arches and a bumper that may bring its own lamp openings, whatever the types of the day have."""
    t = TF.module("cab", "long_square")
    slots = tuple(replace(s, tags=(*s.tags, "lamps_in_bumper")) if s.id == "bumper" else s for s in t.slots)
    TF.add(replace(t, id="test_cab", slots=(*slots, SL.Slot("arches", (0, 1.24, .50), SL.arch(.55, .61, -.08), look="side", pair=True, open=False, room=(.03, .08), tags=("truck",)))))
    S.register_design(next(d for d in TF.designs() if d.id == "truck_test_cab"))
    yield "test_cab"
    S._DESIGNS.pop("truck_test_cab", None)
    TF.drop("cab", "test_cab")


def every(kind, i):
    """(slot, option) of every choice the slots of a type bring."""
    sp = new(kind, i)
    return [(f.id, o.id) for f in V.fields(sp) if f.id in SL.SLOTS for o in f.options if not (i in REAL and o.id.startswith("plain_"))]


# ------------------------------------------------------------------------------------------- the shelf
def test_the_slots_are_named_once():
    others = {f.id for F in FRAMES.values() for t in F.modules("cab" if F is TF else "van") for f in V.fields(new("truck" if F is TF else "van", t.id))} - set(SL.SLOTS)
    assert not {i for i in SL.SLOTS if "_" in i or any(o == i or o.startswith(i + "_") for o in others)}
    assert all(g in TF.GROUPS and g in VF.GROUPS for g in SL.GROUPS)
    assert {p.slot for F in FRAMES.values() for p in F.modules("part")} <= set(SL.SLOTS)


@pytest.mark.parametrize("kind,i", TYPES)
def test_a_type_says_its_slots_right(kind, i):
    F = FRAMES[kind]
    t, v = typed(new(kind, i))
    assert SL.check_type(t, v.at("near", False), F.modules("part")) == []


@pytest.mark.parametrize("kind,i", TYPES)
def test_every_part_keeps_its_place_and_its_limits(kind, i):
    F, sp, bad, seen = FRAMES[kind], new(kind, i), [], 0
    t, v = typed(sp)
    for slot, part in every(kind, i):
        if part in (SL.STANDARD, SL.NONE):
            continue
        why = V.why_not(sp, slot, part)
        if why:
            assert re.match(r"^[A-Z].{8,}[^.]$", why), why
            continue
        a = lay(V.change(sp, **{slot: part}))
        f = a.parts.fits[slot]
        bad += [f"{slot} = {part}: {x}" for x in SL.check_part(f.part, f.slot, f.v, F.BUDGET, t.seam(v), getattr(a, "rear", None))]
        for g in a.parts:                                             # and the lamps another bumper brings
            if g is not f:
                bad += [f"{slot} = {part}, its {g.slot.id}: {x}" for x in SL.check_part(g.part, g.slot, g.v, F.BUDGET)]
        seen += 1
    assert bad == [] and seen >= REAL.get(i, 8)


# ------------------------------------------------------------------------------------------- nothing chosen: as before
@pytest.mark.parametrize("kind,i", TYPES)
def test_nobody_has_to_choose(kind, i):
    F, sp = FRAMES[kind], new(kind, i)
    t, _v = typed(sp)
    text, pieces = S.write(sp), lay(sp).pieces()
    assert not set(SL.SLOTS) & set(re.findall(r'"(\w+)":', text)) and [p.kind for p in pieces].count("part") == 0
    F.drop(t.role, t.id)
    F.add(replace(t, slots=()))                                       # the same type from before there were slots
    try:
        old = F.FRAME.layout(S.read(text))
        assert [(p.key, p.at) for p in old.pieces()] == [(p.key, p.at) for p in pieces] and old.size() == lay(sp).size()
        assert S.shape_key(S.read(text)) == S.shape_key(sp)
    finally:
        F.drop(t.role, t.id)
        F.add(t)
    back = V.change(V.change(sp, mirrors="plain_camera"), mirrors=SL.STANDARD)
    assert S.write(back) == text


@pytest.mark.parametrize("level,split", [("near", False), ("near", True), *((n, False) for n in ("light", "distant") if n in modular.LEVELS)])
@pytest.mark.parametrize("kind,i", TYPES)
def test_core_and_slices_are_the_type_to_the_triangle(kind, i, level, split):
    F, sp = FRAMES[kind], new(kind, i)
    one = lay(sp).pieces()[0]
    t = one.module
    m = modular.model_of(one, level, split, F.BUDGET)
    cut = [modular.model_of(SL._cut(one, s), level, split, F.BUDGET) for s in ("", *(s.id for s in t.slots if s.drawn))]
    faces = lambda parts: sorted((p.name, p.mat, p.node, p.lamp, p.zone, p.V.tobytes(), p.T.tobytes()) for p in parts)      # noqa: E731
    assert faces(p for c in cut for p in c.parts) == faces(m.parts)
    assert sorted(q.name for c in cut for q in c.lamps) == sorted(q.name for q in m.lamps)
    for c in cut:                                                     # a lamp is where its glass is
        assert {p.lamp.rpartition(":")[0] for p in c.parts if p.lamp} <= {q.name for q in c.lamps}
    assert cut[0].skin is not None and all(c.skin is None and not c.boxes for c in cut[1:])


@pytest.mark.parametrize("kind,i", TYPES)
def test_one_shape_per_part_never_one_per_combination(kind, i):
    sp, keys = new(kind, i), set()
    picks = [(s, p) for s, p in every(kind, i) if p not in (SL.STANDARD, SL.NONE) and not V.why_not(sp, s, p)]
    for seed in range(60):
        q = sp
        for s, p in picks:
            if S.draw(seed, s, p) < .4:
                q = V.change(q, **{s: p})
        keys |= {p.key for p in lay(q).pieces() if p.kind in ("cab", "part")}
    # the type, its core, a slice per slot, a part per choice – and a bumper once more for other holes, a lamp for another opening
    assert len(keys) <= 2 + len(typed(sp)[0].slots) + 2 * len(picks) + 4


# ------------------------------------------------------------------------------------------- what goes together
def test_a_bumper_with_its_own_openings(cab):
    sp = new("truck", cab)
    b = V.change(sp, bumper="plain_steel_round")
    f = lay(b).parts.fits
    assert f["headlamps"].part.id == "plain_round" and not f["headlamps"].chosen
    assert V.why_not(b, "headlamps", "plain_lamps") == "Plain lamps: from 0.30 to 0.60 m high, the opening in this bumper is 0.34 m" or V.why_not(b, "headlamps", "plain_lamps") == ""
    assert V.why_not(sp, "headlamps", "plain_round") == "Plain round lamps: made for another shape of opening than this one"
    assert V.change(b, headlamps="plain_round")["headlamps"] == "plain_round"
    c, said = V.change_said(V.change(b, headlamps="plain_round"), bumper="plain_steel")
    assert c["headlamps"] == SL.STANDARD and len(said) == 1 and "standard" in said[0].lower(), said
    names = [q.name for q in whole(b).lamps]
    assert len(names) == len(set(names)) and L.check(whole(b).lamps) == []


def test_a_closed_opening():
    sp = new("van", "large", foglamps="plain_fog")
    assert V.why_not(sp, "bumper", "plain_blind") == "" or "fog" in V.why_not(sp, "bumper", "plain_blind")
    b, said = V.change_said(sp, bumper="plain_blind")
    assert b["foglamps"] == SL.STANDARD and said
    assert V.why_not(b, "foglamps", "plain_fog") == "Plain fog lamps: this bumper has no opening for fog lamps"
    assert not any(q.kind == "front_fog" for q in whole(b).lamps) and any(q.kind == "front_fog" for q in whole(sp).lamps)


def test_a_mount_moves_or_goes(cab):
    sp = new("truck", cab)
    bar = lambda q: next(p for p in lay(q).pieces() if p.module.id == "bull_bar").at[0]                    # noqa: E731
    a = V.change(sp, front=["bull_bar"])
    b = V.change(a, bumper="plain_steel")
    assert b["front"] == a["front"] and bar(b) == pytest.approx(lay(b).seam.mounts["bumper"].at[0]) and bar(b) > bar(a) + .03
    with_none = V.change(sp, bumper="plain_front")
    assert "bumper" not in lay(with_none).seam.mounts
    q, said = V.change_said(with_none, front=["bull_bar"])
    assert q["bumper"] == SL.STANDARD and said


def test_what_a_part_takes_beside_its_slot():
    sp = new("van", "large", rearbumper="plain_rear_step")
    assert "that place is taken (plain rear bumper with a step)" in "; ".join(V.problems(S.read(S.write({**sp, "at_rear": [S.entry("step")]}))))
    q, said = V.change_said(sp, at_rear=["step"])
    assert q["rearbumper"] == SL.STANDARD and said and lay(sp).size().rear == pytest.approx(lay(new("van", "large")).size().rear - .2)


def test_it_stands_wider_and_longer(cab):
    for kind, i, slot, part in (("truck", cab, "arches", "plain_arches"), ("van", "city", "steps", "plain_step"), ("truck", cab, "bumper", "plain_steel")):
        a, b = new(kind, i), new(kind, i, **{slot: part})
        f = lay(b).parts.fits[slot]
        assert lay(b).seam.width == pytest.approx(typed(a)[0].seam(typed(a)[1]).width + 2 * f.part.beside(f.v))
        assert lay(b).size().front == pytest.approx(lay(a).size().front + f.part.ahead(f.v), abs=.02)


def test_the_choices_of_a_part_are_on_the_page(cab):
    m = SL.Part("test_one", "Test", TF.modules("part")[0].make, slot="bumper", asks=TF.module("part", "plain_steel").asks, fields=(S.Field("look", "Look", (S.Option("a", "A"), S.Option("b", "B"))),))
    TF.add(m)
    try:
        sp = new("truck", cab, bumper="test_one")
        f = V.field_of(sp, "bumper_look")
        assert f.group == V.field_of(sp, "bumper").group == "Front" and sp["bumper_look"] == "a"
        b = V.change(sp, bumper_look="b")
        assert S.read(S.write(b))["bumper_look"] == "b" and "bumper_look" not in V.change(b, bumper=SL.STANDARD)
    finally:
        TF.drop("part", "test_one")
    assert V.problems(S.read(S.write(b))) == ["Bumper: 'test_one' is not known"]      # as for every module that is no longer there


# ------------------------------------------------------------------------------------------- it moves with it
def test_a_part_on_a_tilting_cab_and_one_on_the_frame():
    t = TF.module("cab", "long_square")
    door = replace(t.hinges["door_fl"], on="cab")
    q = replace(t, id="test_tilt", hinges={"cab": kit.Door((1.1, 0, .8), "y", -60), "door_fl": door}, stands=lambda v: {"cab": 1.0})
    TF.add(q)
    try:
        d = next(d for d in TF.designs() if d.id == "truck_test_tilt")
        S.register_design(d)
        sp = V.new("truck", design=d.id, bumper="plain_steel", visor="plain_visor", mirrors="plain_camera")
        up = {n: np.concatenate([p.V for p in whole(sp).parts if p.name == n]) for n in ("BUMPER", "SUN VISOR", "CAMERA")}
        flat = V.new("truck", design="truck_long_square", bumper="plain_steel", visor="plain_visor", mirrors="plain_camera")
        down = {n: np.concatenate([p.V for p in whole(flat).parts if p.name == n]) for n in up}
        assert np.allclose(up["BUMPER"], down["BUMPER"]) and up["SUN VISOR"][:, 0].min() > down["SUN VISOR"][:, 0].max() + .5
        assert np.abs(up["CAMERA"].mean(0) - down["CAMERA"].mean(0)).max() > .5
        m = whole(sp, split=True)
        nodes = {p.name: p.node for p in m.parts}
        assert nodes["SUN VISOR"] == "cab" and nodes["CAMERA"].startswith("door_f") and nodes["BUMPER"] == "body" and m.doors["door_fl"].on == "cab"
    finally:
        S._DESIGNS.pop("truck_test_tilt", None)
        TF.drop("cab", "test_tilt")


@pytest.mark.parametrize("kind,i", TYPES)
def test_the_shape_that_is_shown(kind, i):
    """From the pieces to one mesh: one thing with all its lamps, within its limits, no lamp inside the bodywork."""
    F, sp = FRAMES[kind], new(kind, i)
    q = sp
    for s, p in every(kind, i):
        if p.startswith("plain_" if i not in REAL else "") and p != SL.NONE and not V.why_not(q, s, p) and q[s] == SL.STANDARD:
            q = V.change(q, **{s: p})
    a, b = whole(sp), whole(q)
    kinds = lambda m: sorted({l.kind for l in m.lamps} - {"daytime", "front_fog"})                          # noqa: E731
    assert kinds(a) == kinds(b)
    lit = {p.lamp.rpartition(":")[0] for p in b.parts if p.lamp}
    assert {l.name for l in b.lamps} == lit
    for p in lay(q).pieces():
        if p.kind in ("cab", "part"):
            got = bake.cached_piece(p, F.BUDGET, F.FAR[p.kind], levels=("light",))
            assert len(got["light"]["T"]) <= F.BUDGET[p.kind][2] if "T" in got["light"] else True
    a = lay(q)
    w = assembly.put_together(a.pieces(), a.axle_list(), a.size(), F.BUDGET, F.FAR)
    assert w.lamps
