"""0860h – Keeping hand edits and an existing workshop."""

SECS = 120      # until a run has recorded it (task 1022)

import numpy as np

from test_maker_area import G, MA, MT, OA, OG, addon, area, fresh, maker_site, pick  # noqa: F401 – autouse fixture

SPLIT_FROM = "test_maker_area"


def test_what_was_changed_by_hand_is_asked_about():
    sc = fresh()
    area(sc, "yard", 2)
    original = MT.current(sc).stamp(G.FENCE).style
    MA.change(sc, G.FENCE, style="mesh" if original == "palisade" else "palisade")
    assert MA.by_hand(sc) == [MA._WORDS["pieces"]]
    MA._things(sc)[0].location.x += 0.5
    title, text = MA.would_lose(sc)
    assert title and "fence" in text and "things" in text
    area(sc, "yard", 2)
    assert MA.by_hand(sc) == []


def test_a_terrain_and_a_workshop_of_the_users_own():
    sc = fresh()
    MT.make(sc, 120.0, 120.0, 1.0)
    sc.fresing.maker.tab = "OUTDOOR"
    OG.FORM.update(kind="small", size="S")
    OG.generate(sc, "3")
    mine = maker_site.buildings(sc)[0]
    title, text = MA.would_lose(sc)
    assert title == "Replace what is there?" and "ground" in text and mine.name in text
    assert mine.name not in MA.would_lose(sc, keep_workshop=True)[1]
    assert OA.keeps(sc)
    pick("yard")
    OA.generate(sc, 5)
    kept = maker_site.building(sc, mine.id)
    assert kept is not None and np.allclose(kept.middle, mine.middle) and len(maker_site.buildings(sc)) >= 2
    assert mine.id not in MA.record(sc)["buildings"]
    OA.again(sc)
    assert maker_site.building(sc, mine.id) is not None, "Again takes only its own"
    assert len(maker_site.buildings(sc)) == 1 + len(MA.record(sc)["buildings"])
    OA.FORM["keep"] = False
    assert mine.name in OA.would_lose(sc)[1]
    OA.generate(sc, 5)
    assert maker_site.building(sc, mine.id) is None or mine.id in MA.record(sc)["buildings"]
