"""1019a. Service connections on assembled trucks, in truck metres."""

SECS = 161      # until a run has recorded it (task 1022)
from dataclasses import replace

import numpy as np
import pytest

pytest.importorskip("bpy")

from fresing_render.core import vehicles as V, build_check
from fresing_render.core.vehicles import kit, lines, modular as M, truck_frame as F
from tools import build_check as tool


def test_engine_needs_both_legs():
    net = lines.truck(F.FRAME.layout(V.new("truck", design="truck_long_round")))
    del net.lines["coolant return"]
    assert any("coolant return" in why for why in net.check())
    assert net.posed({}).check()


def test_neighbouring_ports_do_not_interchange():
    net = lines.truck(F.FRAME.layout(V.new("truck", design="truck_site")))
    key, other = "axle1.left brake", "axle1.right brake"
    line = net.lines[key]
    p = net.ports[line.end]
    assert not net.check()
    for bad in (replace(p, node="absent"), replace(p, kind="fuel"), replace(p, direction=(0.,0.,1.))):
        net.ports[line.end] = bad
        assert net.check() and net.posed({}).check()
    net.ports[line.end] = p
    for bad in (replace(line, end=net.lines[other].end), replace(line, diameter=.025),
                replace(line, length=np.nan), replace(line, bend=.75),
                replace(line, points=(*line.points[:-1], lines.plus(p.at,(0,0,.003))))):
        net.lines[key] = bad
        assert net.check() and net.posed({}).check()
    net.lines[key] = line
    mid = np.mean(net.lines["park"].points,axis=0)
    net.obstacles.append(("toolbox",mid-.01,mid+.01))
    assert any("park goes through toolbox" in issue for issue in net.check())


def test_three_hundred_trucks():
    designs = ["truck_"+cab.id for cab in F.modules("cab")]
    for seed in range(300):
        lay = F.FRAME.layout(V.random_spec(seed, {"design":designs}))
        net = lines.truck(lay)
        assert not net.check(), (seed, net.check())
        assert len(net.ports) == 2*len(net.lines)
        assert sum(k.endswith(" brake") for k in net.lines) == 2*len(lay.xs)


@pytest.mark.parametrize("cab,options,kind", [
    ("long_round", {"left":[], "right":[], "behind":["hydrogen"]}, "hydrogen"),
    ("long_round", {"left":["gas"], "right":["gas"]}, "gas"),
    ("electric", {"engine":"electric"}, "high voltage"),
    ("electric", {"engine":"electric_axle", "axles":"4x2"}, "high voltage"),
    ("site", {"body":"tipper", "axles":"8x4"}, "oil")])
def test_power_unit(cab, options, kind):
    lay = F.FRAME.layout(V.change(V.new("truck", design="truck_"+cab), **options))
    net = lines.truck(lay)
    assert not net.check()
    media = {line.kind for line in net.lines.values()}
    assert kind in media
    if cab == "electric":
        assert not media.intersection({"fuel","urea"})
        assert sum(line.shape == "HIGH-VOLTAGE CABLE" and bool(line.loop)
                   for line in net.lines.values()) == (6 if options["engine"]=="electric_axle" else 0)


def test_loader_actual_ends_and_slew_clearance():
    _, state = tool.maker("truck", {})
    parts, _ = state({})
    faults = build_check.inspect(parts, detailed=True)
    assert not faults, faults[:5]
    # Check before thinning too. A small bore can disappear from the checker.
    sp = V.change(V.new("truck", design="truck_site"), body="flat", axles="6x4",
                  crane="loader", crane_size="m", crane_tool="winch")
    raw = []
    with kit.at_level("close"):
        for p in F.FRAME.layout(sp).pieces():
            if p.kind in ("axle", "thing", "crane", "rails"):
                raw.extend(M.spun(p.module.make(p.v.at("close", True)),p).parts)
    names = {"BRAKE HOSE":6,"STEERING HOSE":2,"LAMP CABLE":2}
    for key, count in names.items():
        assert sum(p.name==key for p in raw)==count
    witnesses = build_check.inspect(raw, detailed=True)
    assert not [f for f in witnesses if set(f.names).intersection(names)]
    tank = [p for p in raw if p.name=="CRANE OIL TANK"]
    cyl = [p for p in raw if p.name=="SLEW CYLINDER"]
    assert tank and cyl
    for a in tank:
        for b in cyl:
            assert np.any(a.V.max(0)<b.V.min(0)) or np.any(b.V.max(0)<a.V.min(0))


def test_full_tractor_keeps_the_panel_bearer_with_the_cab_outriggers():
    lay = F.FRAME.layout(V.new("truck", design="truck_long_round", seed=3, quality="full"))
    assert lay.tractor
    rail = next(p for p in lay.full_pieces() if p.kind == "rails")
    names = [q.name for q in rail.module.make(rail.v.at("full", True)).parts]
    assert names.count("PANEL BEARER") == 1
    assert names.count("STEP OUTRIGGER") == 8
    assert names.count("RECOVERY FLANGE") == 2
