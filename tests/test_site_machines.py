"""The building-site machines (task 0891g): sheets without folded ends, drivers who sit inside, nothing in each other half way through a movement."""

SECS = 411      # until a run has recorded it (task 1022)
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parent))
pytest.importorskip("bpy")

import machine_hits as H                                         # noqa: E402
from fresing_render.core import vehicles as V                    # noqa: E402
from fresing_render.core.vehicles import machine_frame as F, machine_kit as K, modular as M      # noqa: E402

KINDS = ("bulldozer", "grader", "roller_soil", "roller_road", "roller_tyres", "roller_hand", "plate", "paver", "trencher", "drill_rig", "piling_rig", "concrete_pump", "self_mixer", "site_mixer", "generator",
         "compressor", "light_tower")


def machine(kind, size=None, **choices):
    d = V.design("machine_" + kind)
    sp = V.new(d.kind, design=d.id)
    for k, v in ({"size": size} if size else {}).items():
        sp = V.change(sp, **{k: v})
    for k, v in choices.items():
        sp = V.change(sp, **{k: v})
    return sp


def drawn(sp):
    lay = F.FRAME.layout(sp)
    return [p for pc in lay.pieces() for p in M.placed(M.model_of(pc, "close", False, F.BUDGET), pc).parts]


@pytest.mark.parametrize("kind", KINDS)
def test_no_sheet_is_closed_with_a_folded_end(kind, monkeypatch):
    """A bevel as large as its corner's radius turned the inset outline over itself: a black sheet across the vibrating plate."""
    bad, real = [], K.m3

    class Watched:
        def __getattr__(self, name):
            return getattr(real, name)

        def triangulate(self, rings, *a, **k):
            t = real.triangulate(rings, *a, **k)
            R = [np.asarray(r)[:, :2] for r in rings]
            line = abs(sum(.5 * np.sum(r[:, 0] * np.roll(r[:, 1], -1) - np.roll(r[:, 0], -1) * r[:, 1]) for r in R))
            C = np.concatenate(R)[np.asarray(t, int).reshape(-1, 3)]
            a_, b_ = C[:, 1] - C[:, 0], C[:, 2] - C[:, 0]
            filled = np.abs(a_[:, 0] * b_[:, 1] - a_[:, 1] * b_[:, 0]).sum() / 2
            if abs(filled - line) > .03 * line + 1e-6:
                bad.append((sys._getframe(1).f_locals.get("name"), round(float(line), 4), round(float(filled), 4)))
            return t
    monkeypatch.setattr(K, "m3", Watched())
    for size in F.module("machine", kind).sizes:
        lay = F.FRAME.layout(machine(kind, size.id))
        for pc in lay.pieces():
            M.model_of(pc, "close", False, {pc.kind: (1e9, 1e9, 1e9)})
    assert not bad, bad


@pytest.mark.parametrize("kind,size", [("bulldozer", "8"), ("bulldozer", "48"), ("grader", "12"), ("roller_soil", "7"), ("roller_tyres", "16"), ("self_mixer", "25"), ("self_mixer", "35")])
def test_the_driver_sits_inside_the_cab(kind, size):
    parts = drawn(machine(kind, size))
    cab = np.concatenate([p.V for p in parts if p.name == "CAB FRAME"])
    for p in parts:
        if p.name in ("COLUMN", "PEDAL", "STEERING WHEEL", "CONSOLE", "ARMREST", "LEVER"):
            assert p.V[:, 0].max() < cab[:, 0].max() - .02 and p.V[:, 1].max() < cab[:, 1].max() and p.V[:, 1].min() > cab[:, 1].min(), (p.name, p.V.max(0).round(2).tolist(), cab.max(0).round(2).tolist())


def test_tracked_machines_are_driven_with_levers():
    for kind in ("bulldozer", "drill_rig", "piling_rig"):
        names = {p.name for p in drawn(machine(kind))}
        assert "STEERING WHEEL" not in names and "LEVER" in names, kind
    assert "STEERING WHEEL" in {p.name for p in drawn(machine("roller_soil", place="roller_canopy"))}


@pytest.mark.parametrize("size", ["25", "35"])
def test_the_mixers_shovel_swings_clear_over_its_cab(size):
    sp = machine("self_mixer", size)
    for up in (-30.0, 15.0, 33.0, 40.0, 48.0, 56.0, 64.0):            # its ends alone were clear, half way it went through the cab
        lay = F.FRAME.layout({**sp, "to_raise": up})
        assert not [h for h in H.hits(lay, nodes=True) if "BEACON" not in str(h[0])], up


def test_a_steered_wheel_stays_on_its_axle():
    for size in ("25", "35"):
        for to in (-28.0, 14.0, 28.0):
            lay = F.FRAME.layout({**machine("self_mixer", size), "to_steer": to})
            assert not [x for x in H.loose(lay) if "BEACON" not in str(x)], (size, to)
            assert not [h for h in H.hits(lay, nodes=True) if "BEACON" not in str(h[0])], (size, to)


def test_an_exhaust_turns_away_from_a_driver_behind_it():
    for kind in ("bulldozer", "paver", "trencher"):
        lay = F.FRAME.layout(machine(kind))
        x, y, _z, side = lay.values()["exhaust"] if hasattr(lay, "values") and callable(lay.values) else lay.plan.exhaust
        pipe = np.concatenate([p.V for p in drawn(machine(kind)) if p.name == "EXHAUST"])
        assert (pipe[:, 1].max() - y if side > 0 else y - pipe[:, 1].min()) > .10 and pipe[:, 0].min() > x - .10, kind
