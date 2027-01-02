"""1041d · The short site cab has its own floor tie and service routes."""

SECS = 176

import pytest

pytest.importorskip("bpy")

from fresing_render.core import build_check, vehicles as V
from fresing_render.core.vehicles import kit, modular, truck_frame as F
from test_truck_stops import matrix


def test_short_cab_routes_around_the_fan_and_tie():
    sp = V.change(V.new("truck", design="truck_site", quality="full", seed=3),
                  cab="short_day", cab_set="work", cab_load="few")
    pieces = F.FRAME.layout(sp).full_pieces()
    with kit.at_level("close"):
        truck = modular.joined([p for p in pieces if p.kind in ("cab", "engine", "behind", "cooling")],
                               [], "full", True, F.BUDGET)
    names = {"CAB FLOOR END TIE", "CAB FLOOR LONGITUDINAL", "FAN BLADE", "OIL FILL PIPE",
             "DIPSTICK GUIDE", "BALANCE HOSE", "WATER HOSE", "CHARGE AIR PIPE", "HEADER BLEED HOSE"}
    parts = [p for p in truck.parts if p.name in names]
    assert {p.name for p in parts} == names
    rows = build_check.check(parts, "full")
    assert not [r for r in rows if r.kind in ("through steel", "self crossing")]


def test_lift_bag_and_driven_front_at_droop():
    checks = matrix()
    for axle, spring in (("6x2", "air"), ("4x4", "hydraulic")):
        options = dict(axles=axle, body="flat", springs=spring, springs_front="steel", final_drive="hub")
        if axle == "6x2":
            options["lift_axle"] = "up"
        sp = V.change(V.new("truck", design="truck_site", seed=3), **options)
        assert not checks.sweep(F.FRAME.layout(sp)), axle


@pytest.mark.parametrize("kind,size,hoses", [
    ("electric", "low_entry", {"CHILLER HOSE", "THERMAL HOSE"}),
    ("electric", "day", {"CHILLER HOSE", "THERMAL HOSE"}),
    ("long_round", "sleeper", {"HEADER BLEED HOSE"}),
])
def test_service_hoses_clear_the_finished_floor(kind, size, hoses):
    sp = V.change(V.new("truck", design="truck_" + kind, quality="full", seed=3),
                  cab=size, cab_set="work", cab_load="few")
    pieces = F.FRAME.layout(sp).full_pieces()
    with kit.at_level("close"):
        truck = modular.joined([p for p in pieces if p.kind in ("inside", "cab", "behind", "cooling")],
                               [], "full", True, F.BUDGET)
    names = {"CAB FLOOR LONGITUDINAL", "FOOT PAN", "FLOOR COVER", "FLOOR INSULATION"} | hoses
    parts = [p for p in truck.parts if p.name in names]
    assert {p.name for p in parts} == names
    rows = build_check.check(parts, "full")
    assert not [r for r in rows if r.kind in ("through steel", "self crossing")]


def test_service_brackets_reach_both_ends():
    from test_cab_front import mesh
    sp = V.change(V.new("truck", design="truck_long_round", quality="full", seed=3), cab_set="work")
    pieces = F.FRAME.layout(sp).full_pieces()
    with kit.at_level("close"):
        truck = modular.joined([p for p in pieces if p.kind in ("cab", "behind", "cooling")],
                               [], "full", True, F.BUDGET)

    def connected(name, *ends):
        def trees(label):
            return [mesh([p], (0, 0, 0)) for p in truck.parts if p.name == label]
        links = trees(name)
        assert len(links) == 2, name
        for label in ends:
            targets = trees(label)
            assert all(any(a.overlap(b) for b in targets) for a in links), (name, label)

    connected("FLAP ARM", "HATCH HAT SECTION", "FLAP PIN")
    connected("STAY FOOT", "QUADRANT STAY", "HATCH HAT SECTION")
    connected("LAMP UPPER BRACKET", "LAMP CARRIER", "AIMING EAR")
    connected("SCUTTLE TIE", "A POST", "SCUTTLE POST")
    connected("COOLER TAB", "COOLER FRAME", "FRAME STAY")
    connected("RADIATOR SADDLE", "COOLER MOUNT", "FRAME STAY")
