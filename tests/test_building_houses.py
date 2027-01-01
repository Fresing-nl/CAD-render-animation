"""1036g. The five catalogues on one house, before drawing and after a file."""

SECS = 62      # until a run has recorded it (task 1022)
import json

from fresing_render.core import building as B, building_draw as D, building_gen as G
from fresing_render.core import building_rows as R, building_twins as T


def saved(b):
    return B.from_data(json.loads(json.dumps(B.to_data(b))))


def test_catalogues_are_explicit_and_follow_again():
    original = G.make("shop", 75, "it_old_town")
    old = B.to_data(original)
    new = saved(G.varied(original))
    assert old == B.to_data(original)
    assert "opening_set" not in saved(original).more
    for b in (new, G.again(new, 76)):
        assert b.more["opening_set"] == b.more["roof_set"] == b.plot["construction"] == 1
        assert b.made["varied"]
        shops = [o.words for o in b.openings.values() if o.kind == "shop"]
        assert shops and all(w["frontage"] == B.number_of(b)+1 for w in shops)
        for level in ("full", "close"):
            d = D.draw(b, level)
            assert not d.said and d.level == D.LEVELS[level]
            assert [p.key for p in d.puts] == [p.key for p in D.draw(saved(b), level).puts]


def test_plain_window_repeats_are_resolved_in_the_drawing():
    road = R.street([(0, 0), (600, 0)], 1018, "row", "plain", sides=(1,), varied=True)
    bs = road.buildings
    assert len(bs) > 40
    assert not [r for r in road.repeats if r.family.startswith("window") and not r.intentional]
    assert not [r for r in road.repeats if r.family == "front"]
    copies = [saved(b) for b in bs]
    assert T.plan(copies, runs=[copies], audit=True) == road.repeats
    seen = set()
    for b in copies[:40]:
        assert T.describe(G.again(b, B.number_of(b))) == T.describe(b)
        d = D.draw(b, "full")
        layers = T.describe(b)["main", 0]
        for p in d.puts:
            if p.key[0] != "window":
                continue
            slot = d.slots[p.tag // D.STEP].split("/")
            if slot[:2] != ["main", "0"]:
                continue
            division = json.loads(p.key[4]).get("division")
            if division:
                storey = -1 if slot[2] == "g" else int(slot[2])
                assert any(v[:2] == ("division", division) for v in layers[f"window {storey}"])
                seen.add(division)
    assert len(seen) >= 3


def test_repeated_number_with_one_fixed_front_and_one_edited_opening():
    a, b = [G.varied(G.make("row", 15, "plain")) for _ in range(2)]
    b.at = [7., 0.]
    old = B.to_data(a)
    T.plan([a, b], runs=[[a, b]], fixed=[a])
    assert B.to_data(a) == old
    assert T.describe(a)["main", 0]["window 1"] != T.describe(b)["main", 0]["window 1"]
    c = G.change(b, "openings/W/bars", 2)
    T.plan([a, c], fixed=[a], runs=[[a, c]])
    assert c.openings["W"].words["bars"] == 2


def test_loaded_house_keeps_the_original_close_materials_beside_a_varied_house():
    from fresing_render.blender import buildings as BL

    old = saved(G.make("row", 24, "nl_thirties"))
    new = G.varied(old)
    a, b = BL.street([new, old], "close")
    varied, kept = [{m.name for m in o.data.materials if m.get("fr_house_close")} for o in (a, b)]
    assert kept and all(m.endswith((" close", " close sill", " close step")) for m in kept)
    assert any(" close pane" in m for m in varied)
    assert kept.isdisjoint(varied)
    # The original stone slot stays even if every face got its own sill treatment.
    for name in kept:
        if name.endswith((" close sill", " close step")):
            assert name.rsplit(" ", 1)[0] in kept


def test_address_is_not_part_of_the_shared_shop_key():
    b = G.varied(G.make("shop", 75, "it_old_town"))
    for level in ("light", "full"):
        shops = [p for p in D.draw(b, level).puts if p.key[0] == "shop"]
        assert shops and all("frontage" not in json.loads(p.key[4]) for p in shops)


def test_one_fixed_member_of_a_group_pins_its_entrance():
    a, b = [G.varied(G.make("row", 15, "plain")) for _ in range(2)]
    b.at = [7., 0.]
    old = T.describe(b)["main", 0]["entrance"]
    T.plan([a, b], runs=[[a, b]], groups=[(["entrance"], [a, b])], fixed=[a])
    assert T.describe(b)["main", 0]["entrance"] == old
