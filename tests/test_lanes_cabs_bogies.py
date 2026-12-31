"""1006b – the driving side, refused cabs and saved trains."""
import ast
from pathlib import Path

import pytest

pytest.importorskip("bpy")

import fresing_render
from fresing_render.blender import vehicle_sets
from fresing_render.core import roads
from fresing_render.core.vehicles import consist, many, spec


@pytest.mark.parametrize("drive", ["left", "right"])
def test_outer_means_furthest_from_the_middle(drive):
    for kind in roads.KINDS:
        road = roads.new(kind, [(0, 0), (400, 0)], drive=drive)
        for count in ({road.lanes, 4, 6} if kind == "road" else [road.lanes]):
            road.lanes = count
            lanes = vehicle_sets.lanes(road)
            edge = max(abs(line[0, 1]) for _, line, _ in lanes)
            for name, line, outer in lanes:
                assert outer == (abs(line[0, 1]) == edge), (kind, name)


@pytest.mark.parametrize("drive", ["left", "right"])
@pytest.mark.parametrize("group", ["truck", "trailer"])
def test_heavy_vehicles_on_both_motorway_shoulders(drive, group):
    road = roads.new("motorway", [(0, 0), (400, 0)], drive=drive)
    puts, words = many.road(many.ask(way="ROAD", seed=5, gap=30., only=(group,)), vehicle_sets.lanes(road))
    assert "inner lanes stay empty" in words[0]
    assert {round(p.y, 3) for p in puts} == {-8., 8.}


CAB = "This cab needs a locomotive with one long box"


@pytest.mark.parametrize("design", ["rail_diesel_hood", "rail_shunter_three", "rail_diesel_middle"])
def test_upright_cab_needs_a_box(design):
    loco = spec.new("rail_loco", design=design)
    assert spec.why_not(loco, "head", "loco_cab") == CAB
    bad = dict(loco, head="loco_cab")
    assert CAB in spec.problems(bad)
    with pytest.raises(ValueError, match=CAB):
        spec.change(loco, head="loco_cab")
    with pytest.raises(ValueError, match=CAB):
        consist.new(bad)


def test_saved_train_keeps_bad_cab_and_names_its_car():
    train = consist.new("open", "diesel_hood", "open")
    train["cars"][1]["v"].update(head="loco_cab", head_lamps="round")
    saved = consist.write(train)
    opened = consist.read(saved)
    assert consist.write(opened) == saved
    row = consist.Row(opened)
    assert len(row.cars) == 3
    assert consist.Say("Vehicle 2: " + CAB, (1,)) in row.faults()


def test_no_layout_method_hides_another():
    for path in Path(fresing_render.__file__).parent.rglob("*.py"):
        source = path.read_text(encoding="utf-8")
        if "class Layout" not in source:
            continue
        for node in ast.walk(ast.parse(source)):
            if isinstance(node, ast.ClassDef) and node.name == "Layout":
                lines = {}
                for f in node.body:
                    if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        assert f.name not in lines, f"{path}:{f.lineno} hides {f.name} at {lines[f.name]}"
                        lines[f.name] = f.lineno
