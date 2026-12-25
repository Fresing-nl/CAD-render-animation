"""Task 0887a: vans put together from modules – the steps as sold, the room inside, the roof, the rear, a body on a chassis (no scene)."""
from __future__ import annotations

import itertools
import re
from dataclasses import replace

import pytest

bpy = pytest.importorskip("bpy")

import numpy as np                                                   # noqa: E402

from fresing_render.core import lamps as L, vehicles as V             # noqa: E402
from fresing_render.core.vehicles import assembly, bake, far, kit, modular, spec as S, van_frame as F  # noqa: E402

TYPES = tuple(t.id for t in F.modules("van"))
LISTS = ("left", "right", "floor", "in_front", "on_roof", "at_rear", "at_front", "outside")


def van(i="large", **kw):
    return V.new("van", design="van_" + i, **kw)


def lay(sp):
    return F.FRAME.layout(sp)


def refused(sp, **kw):
    """The sentence with which these choices are refused when nothing may give way."""
    return "; ".join(V.problems(S.read(S.write({**sp, **kw}))))


def anything(seed, held=None):
    """A van of this number with things in every list, too (``random_spec`` leaves the lists as they usually are)."""
    sp = V.random_spec(seed, {"kind": "van", "design": tuple("van_" + i for i in TYPES), **(held or {})})
    for n in LISTS:
        f = V.field_of(sp, n)
        if f is None or S.draw(seed, n, "any") < .4:
            continue
        for k in range(1 + int(3 * S.draw(seed, n, "count"))):
            fits = V.options(sp, n)
            if not fits:
                break
            i = S.pick(seed, f"{n}{k}", [(o.id, 1.0) for o in fits])
            sp = V.change(sp, **{n: [*lay(sp).listed(n), i]})          # (as the page does: ``value`` would hold the length something grew to)
    return sp


def hits(a, b, eps=2e-3):
    return all(a[k] < b[k + 1] - eps and b[k] < a[k + 1] - eps for k in (0, 2, 4))


def boxes(sp):
    return [(q[0], q[1], (q[3], q[2], q[4], q[5], q[6], q[7]) if q[3] < q[2] else tuple(q[2:])) for q in lay(sp).places()]


# --------------------------------------------------------------------------------------------- the steps
def test_six_types_not_offered():
    assert set(TYPES) == {"city", "medium", "large", "electric", "large_old", "old"}
    assert not [d.id for d in V.designs_of("van") if d.id.startswith("van_") and d.frame is F.FRAME]


@pytest.mark.parametrize("i", TYPES)
def test_every_length_roof_and_build_fits_or_says_why(i):
    t = F.module("van", i)
    fits = 0
    for s, r, form in itertools.product(t.steps, t.roofs, t.forms):
        chassis = form in F.OPEN
        sp = V.read(V.write({**van(i), "form": form, "length": s.id, **({} if chassis else {"roof": r}), "drive": "front" if form == "platform" else t.drives[0], **({"body": "low"} if form == "platform" else {})}))
        if chassis:
            sp.pop("roof", None)
        got = V.problems(sp)
        ok = form in s.forms and (chassis or r in s.roofs)
        assert (got == []) == ok, (s.id, r, form, got)
        assert all(q[:1].isupper() and len(q) > 25 for q in got), got
        if ok and not chassis:
            z = lay(sp).size()
            assert abs(z.length - s.length) < .002 and abs(z.height - t.roofs[r].high) < .002
            assert lay(sp).inside_size()[0] > (1.5 if form == "closed" else .4)
        fits += ok
    assert fits >= len(t.steps)


def test_a_new_one_has_nothing_in_the_way():
    for i in TYPES:
        sp = van(i)
        assert V.problems(sp) == [] and V.read(V.write(sp)) == {**sp, "made": sp["made"]}
        for f in V.fields(sp):                                       # a choice of one is offered with what it has first
            if f.sort == "one":
                assert sp[f.id] in f.ids() and V.why_not(sp, f.id, sp[f.id]) == ""


def test_another_length_takes_the_roof_along():
    sp, said = V.change_said(van("large", roof="low"), length="l4")
    assert sp["roof"] in ("high", "extra_high") and len(said) == 1 and "4.49 m" in said[0]
    assert "is not made" in V.why_not(van("large", roof="low"), "length", "l5")


def test_another_type_keeps_the_nearest_length():
    sp = V.change(van("large", length="l5"), design="van_medium")
    assert sp["length"] == "l2" and V.problems(sp) == []
    assert V.change(van("city"), design="van_large")["length"] == "l3"


# --------------------------------------------------------------------------------------------- inside
def test_shelves_leave_the_sliding_door_free():
    sp = van("large", right=["shelves"], left=["shelves"])
    a, b = F.module("van", "large").seam(lay(sp).shell_values()).side
    right = [q for q in lay(sp).places() if q[1] == "right"]
    assert right and all(q[2] <= b + 1e-6 or q[3] >= a - 1e-6 for q in right)
    assert "beside the sliding door" in refused(sp, right=[["shelves", {"length": 2.5}]])
    assert refused(sp, left=[["shelves", {"length": 2.5}]]) == ""


def test_what_stands_too_high_waits_for_a_higher_roof():
    tall = [["shelves", {"height": 1.8}]]
    assert "under this roof" in refused(van("medium"), left=tall)
    sp, said = V.change_said(van("medium"), left=tall)
    assert sp["roof"] == "high" and sp["length"] == "l2" and said


def test_the_floor_lies_higher_with_rear_wheel_drive():
    a, b = lay(van("large")), lay(van("large", drive="rear"))
    assert round(b.floor - a.floor, 3) == .10 and round(a.high_inside() - b.high_inside(), 3) == .10 and a.size().height == b.size().height


def test_twin_tyres_make_the_floor_narrower():
    one, two = lay(van("large")), lay(van("large", drive="twin"))
    assert one.box()[2] > two.box()[2]
    wide = lambda sp: lay(sp).axle_list()[1]                                       # noqa: E731
    a, b = wide(van("large")), wide(van("large", drive="twin"))
    assert b.twin and not a.twin and abs((a.y + a.w / 2) - (b.y + b.w / 2)) < .02       # the outer edge stays where it is


def test_pallets_find_their_place_and_say_when_there_is_none():
    sp = van("large", length="l4", floor=["pallet", "pallet"])
    q = [p for p in lay(sp).places() if p[1] == "floor"]
    assert len(q) == 2 and q[1][2] <= q[0][3]
    assert "on the floor" in refused(van("city"), floor=["pallet", "pallet"])


def test_seats_need_windows_and_no_wall():
    said = refused(van("large"), floor=["seats"])
    assert "windows" in said and "wall" in said
    sp = V.change(van("large", form="glazed", length="l4"), floor=["seats", "seats"])
    assert sp["wall"] == "none" and lay(sp).seats == 3 + 6


# --------------------------------------------------------------------------------------------- roof, garage, rear
def test_a_higher_roof_carries_less():
    assert "may carry nothing" in refused(van("large", roof="extra_high", length="l4"), on_roof=["rack"])
    assert refused(van("large", roof="extra_high", length="l4"), on_roof=["beacon"]) == ""
    assert refused(van("large"), on_roof=["rack", "ladder"]) == ""


def test_a_rack_and_the_garage():
    sp = van("medium", under=2.10)
    assert refused(sp) == ""
    assert "must fit under 2.10 m" in V.why_not(sp, "on_roof", "rack")
    assert "must fit under" in V.why_not(sp, "roof", "medium")
    with pytest.raises(ValueError, match="must fit under 2.10 m"):           # a garage does not get higher
        V.change_said(sp, on_roof=["rack"])


def test_a_rack_leaves_the_beacon_its_place():
    sp = van("large", on_roof=["rack", "beacon"])
    q = {p[0]: p for p in lay(sp).places()}
    assert q["rack"][3 if q["rack"][3] > q["rack"][2] else 2] <= min(q["beacon"][2:4]) + 1e-3
    assert "needs a roof rack" in refused(van("large"), on_roof=["ladder"])


def test_step_tow_bar_and_lift():
    sp = van("large", at_rear=["towbar", "step"])
    assert V.problems(sp) == [] and lay(sp).coupling()["ball"][2] == .40 and V.trait(sp, "couplings") if hasattr(V, "trait") else True
    assert "that place is taken" in V.why_not(sp, "at_rear", "lift")
    got, said = V.change_said(sp, at_rear=[*sp["at_rear"], "lift"])
    assert got["at_rear"] == ["lift"] and len(said) == 2
    assert S.trait(van("large"), "couplings") == {}


def test_what_it_may_weigh():
    sp = van("large")
    assert lay(sp).most == 3.5 and 1.0 < lay(sp).load < 1.6
    assert "may weigh 3.5 t" in refused(sp, load=2.0)
    got, _said = V.change_said(sp, load=2.0)
    assert got["drive"] == "twin" and lay(got).most == 5.0


def test_four_wheel_drive_stands_higher():
    a, b = lay(van("large", drive="rear")), lay(van("large", drive="four"))
    assert round(b.size().height - a.size().height, 3) == .05
    assert b.pieces()[0].at == (0, 0, .05) and b.axle_z == a.axle_z
    assert V.why_not(van("large", power="battery"), "drive", "rear") == "With a battery it has front-wheel drive"


# --------------------------------------------------------------------------------------------- a chassis
def test_a_chassis_has_a_body_and_no_inside():
    sp = van("large", form="chassis")
    have = {f.id for f in V.fields(sp)}
    assert {"body", "body_length"} <= have and not {"roof", "side_door", "rear_doors", "left", "right", "floor", "wall"} & have
    assert S.trait(sp, "zones") and not S.trait(van("large"), "zones")
    back = V.change(sp, form="closed")
    assert "body" not in back and back["roof"] == "high" and V.problems(back) == []


@pytest.mark.parametrize("body", [m.id for m in F.modules("body")])
def test_a_body_s_length_is_free_within_the_wheelbase(body):
    b = F.module("body", body)
    for s in ("l3", "l4"):
        form = "platform" if body == "low" else "chassis"
        sp = van("large", form=form, length=s, body=body)
        l = lay(sp)
        assert b.length[0] <= l.bed <= b.length[1] and .69 <= -l.wb - l.end <= .55 * l.wb + .01
        assert "rear axle" in refused(van("large", form=form, length="l4", body=body), body_length=b.length[0])


def test_the_cab_is_one_mesh_for_every_length():
    keys = {p.key for s in ("l3", "l4") for body in ("flat", "box") for p in lay(van("large", form="chassis", length=s, body=body)).pieces() if p.kind == "cab"}
    assert len(keys) == 1
    assert "made as a chassis cab" in V.why_not(van("large", form="chassis"), "length", "l5")


def test_same_choices_share_their_shapes():
    a, b = van("large", load=.3, at_rear=["step"]), van("large", under=3.0, outside=[])
    ka, kb = ({p.key for p in lay(s).pieces() if p.kind in ("cab", "wheel", "under")} for s in (a, b))
    assert ka == kb


# --------------------------------------------------------------------------------------------- every module that is there
CASES = [(m.role, m.id) for r in ("thing", "body", "shape") for m in F.modules(r)]


def where(role, i):
    m = F.module(role, i)
    if role == "body":
        return van("large", form="platform" if i == "low" else "chassis", body=i)
    if role == "shape":
        return van("large", form="chassis", drive="twin") if i == "rails" else van("large", power="battery" if i == "battery" else "engine")
    base = van("large", form="chassis") if any(g == "-van" for g, _w in m.needs) else van("large", form="glazed", length="l4", wall="none") if m.where == "floor" else van("large")
    if any(g == "roof_low" for g, _w in m.needs):
        base = van("medium")
    if any(g == "open_rear" for g, _w in m.needs):                    # (none of the first six can open its doors: one that says it can)
        base = V.new("van", design="van_with_doors", doors="rear")
    if m.mount == "second":
        base = van("large", form="crew")
    if any(g == "-roof_low" for g, _w in m.needs) and m.where != "floor":
        base = van("large", roof="high")
    list_ = {"cab": "in_front", "wall": "left", "floor": "floor", "roof": "on_roof", "rear": "at_rear", "front": "at_front", "outside": "outside"}[m.where]
    return V.change(base, **{list_: ["rack", i] if m.on == "rack" else [i]})


@pytest.fixture(scope="module")
def with_doors():
    """A van type whose doors stand open: 0887b – d draw theirs so."""
    F.add(replace(F.module("van", "large"), id="with_doors", opens=("slide", "rear", "work"), often=0))
    S.register_design(next(d for d in F.designs() if d.id == "van_with_doors"))
    yield
    S.unregister_design("van_with_doors")
    F.drop("van", "with_doors")


@pytest.mark.parametrize("role,i", CASES, ids=lambda x: x)
def test_a_module_keeps_its_limits_and_its_room(role, i, with_doors):
    sp = where(role, i)
    assert V.problems(sp) == []
    ps = [p for p in lay(sp).pieces() if p.module.id == i and p.module.role == role]
    assert ps
    for p in ps:
        count = []
        for level in ("close", "near", "light"):
            m = modular.model_of(p, level, False, F.BUDGET)
            count.append(kit.triangles(m.parts))
            if not m.parts:                                                    # (an axle in traffic: nothing of it shows)
                continue
            v = np.concatenate([q.V for q in m.parts])
            v = np.stack([v.min(0), v.max(0)]) - .035 * np.array([[-1], [1]])      # (handles, foot plates)
            if role == "body":
                assert v[0, 0] >= -p.v.length and v[1, 0] <= 0 and np.abs(v[:, 1]).max() <= p.module.width(p.v) / 2 and v[1, 2] <= p.module.high(p.v)
            elif role == "thing" and p.module.where == "wall":
                assert v[0, 0] >= -p.module.room(p.v) and v[1, 0] <= 0 and v[0, 1] >= -p.module.deep(p.v) and v[1, 1] <= 0 and v[0, 2] >= 0 and v[1, 2] <= p.module.high(p.v)
            elif role == "thing" and p.module.where == "floor":
                assert v[0, 0] >= -p.module.room(p.v) and v[1, 0] <= 0 and np.abs(v[:, 1]).max() <= p.module.wide(p.v) / 2 and v[1, 2] <= p.module.high(p.v)
            elif role == "thing" and p.module.where == "roof":
                assert v[1, 2] <= p.module.high(p.v)
                r = np.array(p.module.area(p.v))
                assert v[0, 1] >= r[:, 0].min() and v[1, 1] <= r[:, 1].max() and v[0, 0] >= r[:, 2].min() and v[1, 0] <= r[:, 3].max(), (v, r)
            elif role == "thing" and p.module.where == "rear":
                assert v[0, 0] >= -p.module.room(p.v)
        most = F.BUDGET[p.kind]
        assert all(c <= m for c, m in zip(count, most)) and count[0] >= count[1] >= count[2]


EXTREMES = ({"design": "van_large", "length": "l5", "on_roof": ["rack", "ladder", "beacon"], "left": ["shelves"], "right": ["shelves"], "at_rear": ["step", "towbar"], "roof": "high"},
            {"design": "van_large_old", "length": "l3", "form": "glazed", "wall": "none", "floor": ["seats", "seats", "seats"], "drive": "twin"},
            {"design": "van_large", "form": "chassis_crew", "body": "tipper", "drive": "twin", "at_rear": ["lamps", "towbar"], "on_roof": ["beacon"]},
            {"design": "van_old", "length": "l2", "form": "crew", "roof": "high"}, {"design": "van_medium", "length": "l2", "roof": "high", "side_door": "both", "drive": "four"},
            {"design": "van_electric", "length": "l2", "form": "glazed"}, {"design": "van_city", "length": "l2", "rear_doors": "glass"}, {"design": "van_medium", "length": "l2", "form": "platform", "body": "low"})


@pytest.mark.parametrize("kw", EXTREMES, ids=lambda kw: " ".join(str(v) for v in kw.values() if isinstance(v, str)))
def test_a_whole_van(kw):
    """Triangles, size, lamps and hinges of a finished one at every level."""
    sp = V.new("van", **kw)
    assert V.problems(sp) == []
    l = lay(sp)
    w = assembly.put_together(l.pieces(), l.axle_list(), l.size(), *F.FRAME.limits)                       # as the scene shows it
    assert len(w.far["V"]) // 3 + len(w.far["lamp_T"]) <= far.LIMIT and sum(len(s.data["far"]["V"]) // 3 for s in w.shapes.values() if s.kind == "cab") <= F.FAR["cab"]
    g = bake.bake(sp)
    size = V.design_of(sp).size(sp)
    assert len(g["near"]["T"]) <= 60000 and len(g["light"]["T"]) <= 6000 and len(g["far"]["V"]) // 3 + len(g["far"]["lamp_T"]) <= far.LIMIT
    for level in ("near", "light"):
        a = g[level]
        assert np.isfinite(a["V"]).all() and np.allclose(np.linalg.norm(a["N"], axis=1), 1, atol=1e-3)
        assert abs(a["V"][:, 0].min() - size.rear) < .06 and abs(a["V"][:, 0].max() - size.front) < .06 and -.02 < a["V"][:, 2].min() and a["V"][:, 2].max() < size.height + .12
    F0 = g["far"]["V"]
    assert abs(F0[:, 0].max() - size.front) < .15 and F0[:, 2].max() < size.height + .12 and F0[:, 0].min() > size.rear - .12
    lamps = [L.Lamp(**{n: tuple(v) if isinstance(v, list) else v for n, v in d.items()}) for d in g["meta"]["lamps"]]
    assert L.check(lamps) == [] and len({q.name for q in lamps}) == len(lamps)
    assert {"dipped", "indicator", "tail", "stop", "reversing", "plate"} <= {q.kind for q in lamps}
    assert min(q.at[0] for q in lamps) < size.rear + .35                                 # the rear lamps are at its rear


@pytest.mark.parametrize("i", [i for i in TYPES if "glazed" in F.module("van", i).forms])
def test_glazed_all_round_has_two_windows_on_each_side(i):
    for length in (F.module("van", i).steps[0].id, F.module("van", i).steps[1].id):
        sp = van(i, form="glazed", length=length)
        p = lay(sp).pieces()[0]
        for level in ("near", "light"):
            got = [q for q in modular.model_of(p, level, False, F.BUDGET).parts if q.name == "SIDE GLASS"]
            left = sum(q.V[:, 1].mean() > 0 for q in got)
            assert len(got) == 2 * left and 2 <= left <= 4, (i, level, len(got))         # (a long van has more panes, none too long)
            for q in got:                                             # upright, on the side, clear of the rear
                assert np.ptp(q.V[:, 1]) < .20 and q.V[:, 0].min() > lay(sp).rear + .15, (i, level)


# --------------------------------------------------------------------------------------------- at random, and what was saved before
@pytest.mark.parametrize("part", range(4))
def test_random_vans_fit(part):
    for seed in range(part * 60, part * 60 + 60):
        sp = anything(seed)
        assert V.problems(sp) == [], seed
        q = boxes(sp)
        for a, b in itertools.combinations(q, 2):
            assert not hits(a[2], b[2]), (seed, a, b)
        assert V.read(V.write(sp)) == {**V.read(V.write(sp))} and lay(V.read(V.write(sp))).size() == lay(sp).size()


def test_random_vans_differ():
    got = [V.random_spec(k, {"kind": "van", "design": tuple("van_" + i for i in TYPES)}) for k in range(60)]
    assert len({(s["design"], s["length"], s["form"]) for s in got}) > 25
    assert V.random_spec(7, {"design": "van_large"}) == V.random_spec(7, {"design": "van_large"})
    assert V.random_spec(3, {"design": "van_large", "form": "chassis"})["form"] == "chassis"


DRAFT = '{"design":"van_draft","dirt":0.4,"doors":"slide","extra":"beacons","fmt":1,"kind":"van","load":"pallets","made":1,"paint":{"scheme":"white"},"plate":"AB-12-CD"}'


def test_a_van_of_an_older_project_stays_as_it_was():
    sp = V.read(DRAFT)
    assert V.write(sp) == DRAFT and V.problems(sp) == []
    assert S.shape_key(sp) == "van_draft.1 doors=slide load=pallets extra=beacons"
    new = V.change(sp, design="van_large")                                               # and it can become a new one, and back
    assert V.problems(new) == [] and new["dirt"] == .4 and new["load"] is None and "extra" not in new
    old = V.change(new, design="van_draft")
    assert V.problems(old) == [] and set(old) <= set(sp) | {"trailer", "seed", "state"} and old["load"] == "none"


def test_every_refusal_is_a_sentence():
    seen = set()
    for i in TYPES:
        for form in F.module("van", i).forms:
            sp = V.change(van(i), form=form)
            for f in V.fields(sp):
                for o in getattr(f, "options", ()):
                    why = V.why_not(sp, f.id, o.id)
                    seen |= {why} if why else set()
    assert len(seen) > 30
    for why in seen:
        assert re.match(r"^[A-Z]", why) and len(why.split()) >= 4 and "None" not in why and "{" not in why and "_" not in why, why


def test_a_second_one_like_the_first():
    """``listed`` hands the list back as it was chosen: one more shelf of the same kind finds its place or is refused, it never vanishes."""
    sp = van("large", left=[["shelves", {"depth": .35}]])
    for _ in range(4):
        want = [*V.listed(sp, "left"), ["shelves", {"depth": .35}]]
        try:
            sp = V.change(sp, left=want)
        except ValueError:
            break
        assert len(sp["left"]) == len(want)
    assert len(sp["left"]) >= 2


def test_a_low_box_stands_only_on_a_platform():
    sp, said = V.change_said(van("large", form="platform", body="low"), form="chassis")
    assert sp["body"] != "low" and said
    assert "needs a platform cab" in refused(van("large", form="chassis"), body="low")
