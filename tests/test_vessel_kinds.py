"""core/vessel_kinds (task 0839c): the nine kinds' numbers fit together, a hull drawn from them weighs what they say, own
kinds come back from their file, a model is recognised."""
import json
import math
from dataclasses import asdict, replace

import numpy as np
import pytest

from fresing_render.core import hull_read as H, units as U, vessel_kinds as K, vessel_motion as M
from fresing_render.core.vessel_track import KNOT, Point, sail
from vessel_hulls import block_box, joined, moved, shape, twin

ALL = pytest.mark.parametrize("k", K.KINDS, ids=lambda k: k.key)


def drawn(k):
    """A hull of exactly the kind's size and fullness, her keel under it."""
    if k.hull == "cat":
        v, f, _e = twin(k.lwl, k.bwl, k.demi, k.draught, k.depth, k.block)
    else:
        v, f, _e = shape(k.lwl, k.bwl, k.draught, k.depth, k.block)
    if k.below:
        v, f = joined((v, f), moved(block_box(k.lwl / 7, k.bwl / 18, k.below + k.draught / 2), z=-k.below))
    return v, f


def test_nine_kinds_in_order():
    assert [k.key for k in K.KINDS] == ["RIB", "CTV", "TUG", "MULTICAT", "PSV", "CLV", "BARGE", "JACKUP", "YACHT"]
    assert all(t.kind in K.THRUSTERS and abs(t.ahead) <= 1 and abs(t.port) <= 1 for k in K.KINDS for t in k.thrusters)
    assert all(k.towed_by in ("", *K.BY_KEY) and k.hull in K.HULLS for k in K.KINDS)


@ALL
def test_her_weight_is_the_water_she_pushes_away(k):
    """Fault of the study's table: the barge's 6 000 t did not fit her draught, the yacht's was measured with her keel."""
    assert K.problems(k) == [] and abs(k.weight / k.water - 1) < K.WEIGHT_TOLERANCE
    w = H.Hull(*drawn(k)).at_weight(k.weight)                       # and read back from a hull of these numbers
    assert w.draught == pytest.approx(k.draught, rel=0.03) and w.weight == pytest.approx(k.weight, rel=1e-6)
    assert w.length == pytest.approx(k.lwl, rel=0.01) and w.beam == pytest.approx(k.bwl, rel=0.02)
    assert w.hulls == (2 if k.hull == "cat" else 1)


@ALL
def test_she_floats_upright(k):
    """Fault of the study's table: the stability came out of the roll period, and the barge's below nothing. Here it is
    stored, and with it her centre of gravity lies between her bottom and a little over her deck."""
    assert k.gm > 0.15
    w = H.Hull(*drawn(k)).at_weight(k.weight)
    kg = w.kb + w.bm - k.gm
    assert 0.25 * k.depth < kg < (2.2 if k.key == "JACKUP" else 1.45) * k.depth          # a jack-up carries her legs up
    low, high = {"RIB": (1.5, 3.5), "CTV": (2.5, 4.5), "TUG": (5, 9), "MULTICAT": (4.5, 7.5), "PSV": (8, 14),
                 "CLV": (10, 15), "BARGE": (5.5, 9), "JACKUP": (10, 16), "YACHT": (2.5, 4.5)}[k.key]
    assert low < k.roll_period < high


@ALL
def test_the_motion_panels_setting_gives_her_own_roll_period(k):
    got, _pitch = M.natural_periods(k.length, k.beam, k.roll_setting)
    assert got == pytest.approx(k.roll_period, rel=1e-9) and 0.5 <= k.roll_setting <= 60


# How hard her thrusters push (kN per kW: open-water bollard pull, less for a tunnel and for a jet), sideways and
# astern as shares of ahead. Rough on purpose: the table must stay inside, whatever its author would like.
PUSH = {"AZIMUTH": 0.16, "SHAFT": 0.17, "TUNNEL": 0.13, "JET": 0.09, "OUTBOARD": 0.08}
SIDEWAYS = {"AZIMUTH": 1.0, "SHAFT": 0.3, "TUNNEL": 1.0, "JET": 0.4, "OUTBOARD": 0.4}


def able(k):
    """(sideways kn, °/min on the spot) her thrusters could give: drag of the hull's side, coefficient 1."""
    push = [(PUSH[t.kind] * SIDEWAYS[t.kind] * t.kw, t.ahead * k.lwl / 2, t.port * k.beam / 2) for t in k.thrusters]
    fore, aft = [p for p in push if p[1] > 0], [p for p in push if p[1] < 0]
    hulls = 2 if k.hull == "cat" else 1
    aft_f, aft_x = sum(p[0] for p in aft), sum(p[0] * -p[1] for p in aft)
    if fore:
        ff, fx = sum(p[0] for p in fore), sum(p[0] * p[1] for p in fore)
        m = min(fx, aft_x)                                    # both ends hold her straight
        side, turn = m / (fx / ff) + m / (aft_x / aft_f), fx + aft_x
    else:                                                     # twin: one ahead, one astern hold her straight
        side, turn = aft_f / math.hypot(1, aft_x / aft_f / aft[0][2]), aft_x
    side = math.sqrt(side / (0.5 * H.RHO * hulls * k.draught * k.lwl)) / KNOT
    return side, math.degrees(math.sqrt(32 * turn / (H.RHO * hulls * k.draught * k.lwl ** 4))) * 60


@pytest.mark.parametrize("k", [k for k in K.KINDS if k.spin], ids=lambda k: k.key)
def test_her_thrusters_can_do_what_she_does(k):
    side, spin = able(k)
    assert k.side < side and k.spin < spin
    if k.dp != "none":
        assert k.side >= 1.94                                 # holds her place in a current of 1 m/s (0843a's test)


@ALL
def test_her_turn_and_stop_are_no_miracle(k):
    """The study let a RIB stop from 30 kn in 1.2 lengths (1.1 g) and turn at 1.8 g."""
    if k.towed_by:
        assert (k.accel_s, k.stop_lengths, k.turn_lengths, k.spin, k.side, k.thrusters) == (0, 0, 0, 0, 0, ())
        return
    v = k.cruise * KNOT
    assert v * v / (k.turn_lengths * k.length / 2) < (0.6 if k.wake == "planing" else 0.25) * 9.81
    assert k.turn_lengths <= (8 if k.wake == "planing" else 5)     # IMO MSC.137(76): at most 5 lengths
    assert 1.5 <= k.stop_lengths <= 15                             # the same: at most 15


@ALL
def test_she_sails_a_line(k):
    s = K.ship(k)
    far = 6 * k.length
    trip = sail([Point(0, 0, speed=k.cruise * KNOT * 0.5), Point(far, 0), Point(2 * far, far, stop=5.0)], s)
    assert np.diff(trip.track([0.0, 5.0]).x)[0] > 0
    if k.stop_lengths:                                              # stops for a stop in twice a crash stop's way
        v = k.cruise * KNOT
        assert v * v / (2 * s.decel) == pytest.approx(2 * k.stop_lengths * k.length)


def test_no_name_or_maker_in_the_app():
    words = json.dumps([asdict(k) for k in K.KINDS]).lower()
    assert not [w for w in ("damen", "ulstein", "class ", "imo ", "atlantic", "bavaria", "hallberg", "stan ") if w in words]


def test_problems_in_plain_words():
    k = K.BY_KEY["PSV"]
    say = {"turns over": dict(gm=0.0), "pushes away": dict(weight=5000.0), "deck is under": dict(depth=6.0),
           "top speed": dict(cruise=15.0), "turning circle": dict(turn_lengths=0.2), "stops too hard": dict(stop_lengths=0.1),
           "over all": dict(length=70.0)}
    for words, change in say.items():
        assert any(words in p for p in K.problems(replace(k, **change))), words
    assert "wider" in K.problems(replace(K.BY_KEY["CTV"], demi=5.0))[0]
    assert K.problems(K.fit_weight(replace(k, draught=5.0))) == []
    with pytest.raises(K.KindError, match="turns over"):
        replace(k, gm=-1.0).roll_period  # noqa: B018


def test_a_bigger_one_of_the_same_kind():
    k = K.scaled(K.BY_KEY["TUG"], 24.0)
    assert K.problems(k) == [] and k.length == 24.0 and k.cruise == 10.0 and k.stop_lengths == 2.0
    assert k.thrusters[0].kw == pytest.approx(2300 * 0.75 ** 2) and k.spin > 720 and k.roll_period < 6.7
    with pytest.raises(K.KindError):
        K.scaled(k, 0.0)


# ---- from the model -----------------------------------------------------------------------------------------------

@ALL
def test_a_model_of_each_kind_is_recognised(k):
    g = K.from_model(*drawn(k), weight=k.weight)
    assert g.order[0] == k.key and g.kind.base == k.key and g.kind.key == K.OWN and not g.turned
    assert g.kind.draught == pytest.approx(k.draught, rel=0.03) and K.problems(g.kind) == []
    assert "draught" in g.read and "weight" not in g.read and "gm" not in g.read
    assert g.kind.roll_period == pytest.approx(k.roll_period, rel=0.1)


def test_a_model_that_lies_across_and_no_weight():
    k = K.BY_KEY["PSV"]
    v, f = drawn(k)
    g = K.from_model(np.column_stack([-v[:, 1], v[:, 0], v[:, 2] + 30.0]), f)
    assert g.turned and g.kind.base == "PSV" and g.kind.draught == pytest.approx(6.2, rel=0.05)
    assert "draught" not in g.read and "weight" not in g.read and "Type her weight" in g.notes[0]
    at = K.from_model(v, f, z=5.0)
    assert at.kind.draught == pytest.approx(5.0, abs=2e-3) and {"draught", "weight"} <= set(at.read)
    assert K.from_model(v, f, weight=k.weight, key="CLV").kind.base == "CLV"


def test_a_boom_far_out_is_not_her_beam():
    k = K.BY_KEY["PSV"]
    g = K.from_model(*joined(drawn(k), moved(block_box(1, 60, 1), z=20)), weight=k.weight)
    assert g.kind.beam == pytest.approx(19.0, rel=0.02) and g.kind.base == "PSV"


# ---- own kinds ----------------------------------------------------------------------------------------------------

@ALL
def test_a_saved_vessel_comes_back_the_same(k, tmp_path):
    own = replace(k, key=K.OWN, base=k.key, name=f"Mine – {k.name} é", draught=k.draught)
    path = K.save(str(tmp_path / "Vessels"), own)
    assert path.endswith(f"Mine – {k.name} é.frvessel") and K.load(path) == (own, [])


def test_a_file_with_faults_says_what_it_took_instead():
    d = json.loads(K.text(K.BY_KEY["TUG"]))
    v = d["vessel"]
    v.update(cruise="fast", gm=-3, weight=True, hull="raft", new_thing=1, thrusters=[{"kind": "SAIL"}], what=5)
    del v["spin"]
    k, notes = K.read(json.dumps(d))
    tug = K.BY_KEY["TUG"]
    assert (k.cruise, k.gm, k.weight, k.hull, k.thrusters, k.spin) == (10, 2.4, 890, "mono", tug.thrusters, 720)
    assert len(notes) == 8 and any("Speed: cannot be used" in n and "Harbour tug" in n for n in notes)
    assert any("Turns on the spot: missing" in n for n in notes) and any("'new_thing' is not known" in n for n in notes)


@pytest.mark.parametrize("txt, words", [
    ("", "cannot be read"), ("[1]", "not a vessel"), ('{"format": "x"}', "not a vessel"), ("[" * 99999, "cannot be read"),
    ('{"format": "fresing-vessel-kind", "version": 2, "vessel": {}}', "newer Fresing Render"),
    ('{"format": "fresing-vessel-kind", "version": "1", "vessel": {}}', "version"),
    ('{"format": "fresing-vessel-kind", "version": 1, "vessel": 3}', "not a vessel")])
def test_a_file_that_is_no_vessel(txt, words):
    with pytest.raises(K.KindError, match=words):
        K.read(txt)


@pytest.mark.parametrize("name", ["", "  ", "a/b", "a\\b", "CON", "x:y", "end."])
def test_a_name_that_is_no_file_name(name, tmp_path):
    with pytest.raises(K.KindError):
        K.save(str(tmp_path), replace(K.BY_KEY["RIB"], name=name))


def test_every_number_has_a_row_with_a_tip():
    numbers = {n for n, v in asdict(K.KINDS[0]).items() if isinstance(v, float)}
    assert {c.key for c in K.CONTROLS} == numbers
    for c in K.CONTROLS:
        assert c.tip and c.where in ("Simple", "More") and (c.unit in U.KINDS or c.unit in U.FIXED or c.unit == "share")
        assert all(c.low <= getattr(k, c.key) <= c.high for k in K.KINDS), c.key


def test_a_set_up_shares_vessels(tmp_path):
    from fresing_render.core import locations as L
    assert L.kind("vessels").title == "Vessels" and L.KIND_KEYS.count("vessels") == 1
    mine, pack = tmp_path / "Vessels", str(tmp_path / "firm.frsetup")
    own = replace(K.BY_KEY["CLV"], key=K.OWN, base="CLV", name="Our big one", cruise=9.0)
    K.save(str(mine), own)
    L.write_setup(pack, L.Setup(id="a1", name="Firm"), {"vessels": str(mine)})
    out = L.unpack(pack, str(tmp_path / "there"))
    assert K.load(f"{out['vessels']}/Our big one.frvessel") == (own, [])
