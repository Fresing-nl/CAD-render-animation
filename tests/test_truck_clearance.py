"""1041d · The short site cab has its own floor tie and service routes."""

SECS = 68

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
    ("electric", "day", {"CHILLER HOSE", "THERMAL HOSE"}),
    ("long_round", "sleeper", {"HEADER BLEED HOSE"}),
])
def test_service_hoses_clear_the_finished_floor(kind, size, hoses):
    sp = V.change(V.new("truck", design="truck_" + kind, quality="full", seed=3),
                  cab=size, cab_set="work", cab_load="few")
    pieces = F.FRAME.layout(sp).full_pieces()
    with kit.at_level("close"):
        truck = modular.joined([p for p in pieces if p.kind in ("inside", "behind", "cooling")],
                               [], "full", True, F.BUDGET)
    names = {"FOOT PAN", "FLOOR COVER", "FLOOR INSULATION"} | hoses
    parts = [p for p in truck.parts if p.name in names]
    assert {p.name for p in parts} == names
    rows = build_check.check(parts, "full")
    assert not [r for r in rows if r.kind in ("through steel", "self crossing")]
