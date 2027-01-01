"""People in vans (task 0887g): windows, seats, persons, minibus rows, wheelchair, ambulance, camper, signs, ready-made ones."""

SECS = 64      # until a run has recorded it (task 1022)
import numpy as np
import pytest

pytest.importorskip("bpy")
from fresing_render.core import lamps as L, vehicles as V                              # noqa: E402
from fresing_render.core.vehicles import kit, modular, van_frame as F                  # noqa: E402
from fresing_render.core.vehicles.van_people import _person as P, _ready as R, _windows as W  # noqa: E402

lay = F.FRAME.layout
SIZE = {"small": ("van_city",), "medium": ("van_medium",), "large": ("van_large", "van_large_old")}
NOT_MADE = {("minibus_long", "van_large_old"), ("camper_large", "van_large_old")}      # its longest one is closed only
READY = [(r.id, d) for r in R.READY for d in SIZE[r.size] if (r.id, d) not in NOT_MADE]


def test_what_a_type_is_not_made_as_is_said():
    for i, d in NOT_MADE:
        with pytest.raises(ValueError, match="is not made as"):
            R.choices(next(r for r in R.READY if r.id == i), d)


def glazed(d="van_large", **kw):
    return V.new("van", **{"design": d, "form": "glazed", "wall": "none", **kw})


def parts(sp, level="near"):
    l = lay(sp)
    # Exercise the installed passenger equipment without remeshing the entire
    # pressed-steel cab for each lamp switch, step or occupancy level.
    pieces = [p for p in l.pieces() if p.kind not in ("cab", "wheel", "axle", "under")]
    return modular.joined(pieces, [], level, False, F.BUDGET)


@pytest.mark.parametrize("i,d", READY)
def test_a_ready_made_van_is_what_was_asked(i, d):
    """Nothing gives way: every choice stays, nothing clashes, it may drive with everyone in it."""
    r = next(q for q in R.READY if q.id == i)
    want = R.choices(r, d)
    sp, said = V.change_said(V.new("van", design=d), **want)
    assert V.problems(sp) == []
    for k, v in want.items():
        if isinstance(v, list):
            assert [q if isinstance(q, str) else q[0] for q in sp[k]] == [q if isinstance(q, str) else q[0] for q in v], (k, said)
        else:
            assert sp[k] == v, (k, said)
    l = lay(sp)
    assert l.load >= 0


def test_seats_by_the_length():
    """8 in the medium van, up to 22 in the longest large one; longer never has fewer."""
    n = [lay(glazed(length=q, roof="high", drive="twin", floor=["minibus"])).seats for q in ("l3", "l4", "l5")]
    assert n == sorted(n) and n[-1] == 22, n
    small = lay(glazed("van_medium", length="l2", floor=[["minibus", {"rows": 2}]]))
    assert small.seats == 8


def test_too_many_people_are_refused_or_give_way():
    """22 people weigh more than a van of 3.5 t may take: it gets twin tyres, and says so."""
    sp, said = V.change_said(glazed(length="l5", roof="high", drive="front"), floor=["minibus"])
    assert sp["drive"] == "twin" and "22 people" in " ".join(said)


def test_a_minibus_needs_windows():
    sp, said = V.change_said(V.new("van", design="van_large"), floor=["minibus"])
    assert sp["form"] in F.GLAZED and sp["wall"] == "none" and said


def test_panes_are_real_glass_in_a_frame():
    """Every side window: a pane with two faces, a rubber frame round it, on both sides, never longer than one pane may be."""
    for glass, mat in W.TINTS.items():
        from fresing_render.core.vehicles.vans_new import large
        l = lay(glazed(length="l5", roof="high", van_glass=glass))
        v = next(p.v for p in l.pieces() if p.kind == "cab").at("close", False)
        q = large.Rows(v.wheelbase, -(v.rear + .073) - v.wheelbase, 1)
        s = large.Sheet(large.Van(v), large.form(q), large.pressed(q, v.form))
        large.side_windows(s, v, q.tail)
        g = [p for p in s.out if p.name == "SIDE GLASS"]
        assert len(g) == 6
        assert g and {p.mat for p in g} == {mat}
        assert {np.sign(p.V[:, 1].mean()) for p in g} == {-1.0, 1.0}
        for p in g:
            assert np.ptp(p.V[:, 0]) < 1.7 and np.ptp(p.V[:, 1]) < .2
    assert len({W.TINTS[k] for k in W.TINTS}) == 3


def test_a_driver_holds_the_wheel():
    """Both hands lie within 4 cm of the wheel's rim, in every van that seats a driver."""
    for t in F.modules("van"):
        sp = V.new("van", design="van_" + t.id, in_front=["driver"])
        l = lay(sp)
        s = t.seam(next(p for p in l.pieces() if p.module.role == "van").v)
        q = next(p for p in l.pieces() if p.module.id == "driver")
        m = modular.model_of(q, "near", False, F.BUDGET)
        at = np.array(q.at)
        V0 = np.concatenate([p.V for p in m.parts if p.mat.startswith("skin")]) + at
        x, y, z, lean, r = s.wheel
        c = np.array([x, y, z + q.at[2] * 0])
        up = l.up if hasattr(l, "up") else 0.0
        c[2] += up
        for side in (1, -1):
            h = V0[(V0[:, 1] - y) * side > .05]
            d = np.abs(np.linalg.norm(h - c, axis=1) - r)
            assert d.min() < .04, (t.id, side, d.min())


def test_persons_are_the_same_from_call_to_call_and_differ_from_each_other():
    a, b = P.sitting(0, "near"), P.sitting(0, "near")
    assert all(np.array_equal(p.V, q.V) for p, q in zip(a, b))
    looks = {tuple(sorted({p.mat for p in P.sitting(k, "near")})) for k in range(8)}
    assert len(looks) >= 5
    child = max(p.V[:, 2].max() for p in P.sitting(0, "near", True))
    assert child < max(p.V[:, 2].max() for p in a) - .12


def test_full_half_and_nobody():
    n = [kit.triangles(parts(glazed(length="l4", roof="high", drive="twin", floor=[["minibus", {"people": q}]])).parts) for q in ("none", "half", "full")]
    assert n[0] < n[1] < n[2]


def test_blue_lights_stay_off_unless_asked():
    sp = V.new("van", design="van_large", on_roof=["blue_bar", "blue_rear"], at_front=["blue_front"])
    lamps = [q for q in parts(sp).lamps if L.KINDS[q.kind].function == "blue"]
    assert len(lamps) == 6 and L.check(parts(sp).lamps) == []
    assert all(not s[2].get("blue") for s in (*L.STATES.values(), *L.SEA_STATES.values()))


def test_passenger_lamps_are_on_when_it_drives_at_dusk():
    sp = glazed(length="l4", roof="high", drive="twin", floor=["minibus"])
    lamps = [q for q in parts(sp).lamps if L.KINDS[q.kind].function == "inside"]
    assert len(lamps) >= 2
    real = [r for r in L.real_lights(parts(sp).lamps) if r.function == "inside"]
    assert real and all(r.beam.candela >= 100 and r.aim[2] < -.99 for r in real)            # (they light the seats, not only themselves)
    assert any(s[2].get("inside") for s in L.STATES.values())


@pytest.mark.parametrize("out", ("in", "out"))
def test_the_step_and_the_awning(out):
    """In: inside the van's width; out: past it, the step above the road and the awning's legs on it."""
    sp = glazed(length="l4", roof="high", outside=[["entry_step", {"out": out}], ["awning", {"out": out}]])
    m, half = parts(sp), 0
    half = V.design_of(sp).size(sp).width / 2
    step = np.concatenate([p.V for p in m.parts if p.name.startswith("ENTRY STEP")])
    cloth = [p for p in m.parts if p.name == "AWNING CLOTH"]
    assert step[:, 2].min() > .12
    if out == "in":
        assert step[:, 1].min() > -half - .03 and not cloth
    else:
        assert step[:, 1].min() < -half - .08 and cloth
        legs = np.concatenate([p.V for p in m.parts if p.name == "AWNING FOOT"])
        assert abs(legs[:, 2].min()) < .06                                  # (a twin-tyred one stands a little higher)


def test_a_ramp_needs_open_doors():
    with pytest.raises(ValueError, match="open"):
        V.new("van", design="van_large", form="glazed", wall="none", at_rear=["ramp_out"])


def test_what_stands_at_the_rear_doors_stands_there():
    sp = glazed(length="l4", roof="high", floor=["luggage", ["minibus", {}]], drive="twin")
    q = {p.module.id: p for p in lay(sp).pieces()}
    assert q["luggage"].at[0] < q["minibus"].at[0]


def test_letters_read_the_right_way():
    """TAXI from ahead and from behind: the T first for who reads it (left = the reader's left)."""
    from fresing_render.core.vehicles.van_people._draw import words
    for look in (1, -1):
        p = words("TI", .1, (0, 0, 0), look)
        t, i = p[0].V[:, 1].mean(), p[-1].V[:, 1].mean()
        # seen from ahead (+x, looking back) the reader's left is -y
        assert (t < i) == (look > 0), (look, t, i)
        for q in p:
            n = q.N[np.abs(q.N[:, 0]) > .9] if len(q.N) else q.N
            assert len(n)


def test_two_deep_things_do_not_meet_in_the_middle():
    """A seat that looks across on each wall at one place: refused in words, never one inside the other."""
    sp = glazed(length="l3", roof="high", side_door="none", left=["attendant"])
    why = V.why_not(sp, "right", "attendant")
    assert "on the other wall is in the way" in why, why


def test_one_more_thing_makes_a_grown_one_shorter():
    sp = glazed(length="l4", roof="high", left=["kitchen"])
    got = V.change(sp, left=[*lay(sp).listed("left"), "wardrobe"])
    assert [e if isinstance(e, str) else e[0] for e in got["left"]] == ["kitchen", "wardrobe"]
