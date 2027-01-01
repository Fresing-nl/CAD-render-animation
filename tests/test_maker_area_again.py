"""0860h – Again, Back and moving between the coast and dry land."""

SECS = 162      # until a run has recorded it (task 1022)

from test_maker_area import MA, MC, MS, MT, OA, SU, addon, area, fresh  # noqa: F401 – autouse fixture

SPLIT_FROM = "test_maker_area"


def test_again_back_and_the_same_number():
    sc = fresh()
    area(sc, "yard", 3)
    first = MA._marks(sc)
    props, layers = len(SU.props(sc)), len(MS.layers(sc))
    OA.again(sc)
    assert MA.record(sc)["number"] == 4 and MA._marks(sc) != first
    OA.back(sc)
    assert MA.record(sc)["number"] == 3 and MA._marks(sc) == first, "the same area as before"
    assert len(SU.props(sc)) == props, "nothing of the other one is left"
    assert len(MS.layers(sc)) == layers, "the plants of the last one went"
    assert OA.back_to(sc)["number"] == 2 and not OA.BACK


def test_from_a_quay_to_a_field_the_sea_goes_again():
    sc = fresh()
    was = sc.fresing.background
    area(sc, "quay", 1)
    assert sc.fresing.background == "SEA"
    area(sc, "field", 1)
    assert sc.fresing.background == "SKY" and MC.beyond_object(sc) is None
    area(sc, "quay", 2)
    MT.remove(sc, put_back=True)
    assert sc.fresing.background == was and not MA.pieces(sc)
