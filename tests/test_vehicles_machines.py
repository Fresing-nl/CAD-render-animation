"""Task 0836f1: forklifts and telehandlers – sizes, triangles, lamps, what moves (no Blender scene)."""
import bpy  # noqa: F401 – brings mathutils
import numpy as np
import pytest

from fresing_render.core import lamps as L, vehicles as V
from fresing_render.core.vehicles import bake, far, looks

FORK = ("forklift_electric_round", "forklift_diesel_cab", "forklift_gas_old", "forklift_heavy_16t")
TELE = ("telehandler_compact", "telehandler_site", "telehandler_rotating")
SETUPS = [(d, up) for d in FORK + TELE for up in (False, True)]


def made(design, up):
    kind = "forklift" if design in FORK else "telehandler"
    return V.new(kind, design=design, **({"mast" if kind == "forklift" else "boom": "up", "load": "pallet"} if up else {}))


@pytest.mark.parametrize("design,up", SETUPS, ids=lambda v: v if isinstance(v, str) else "raised" if v else "driving")
def test_a_machine(design, up):
    sp = made(design, up)
    g = bake.bake(sp)
    assert V.problems(sp) == []
    assert len(g["near"]["T"]) <= bake.NEAR and len(g["light"]["T"]) <= bake.LIGHT
    assert len(g["far"]["V"]) // 3 + len(g["far"]["lamp_T"]) <= far.LIMIT
    size = V.design_of(sp).size(sp)
    for level in ("near", "light"):
        a = g[level]
        P = a["V"]
        assert np.isfinite(P).all() and np.allclose(np.linalg.norm(a["N"], axis=1), 1, atol=1e-3)
        assert abs(P[:, 0].min() - size.rear) < .06 and abs(P[:, 0].max() - size.front) < .06, (level, P[:, 0].min(), P[:, 0].max())
        assert abs(P[:, 2].max() - size.height) < .15 and P[:, 2].min() > -.03, (level, P[:, 2].max(), size.height)
        paint = P[np.unique(a["T"][np.isin(a["mat"], [looks.KEYS.index(k) for k in ("body", "rubber", "chassis")])])]
        assert size.width - .12 < abs(paint[:, 1]).max() * 2 <= size.width + .03, (level, abs(paint[:, 1]).max() * 2)
    lamps = [L.Lamp(**{n: tuple(v) if isinstance(v, list) else v for n, v in d.items()}) for d in g["meta"]["lamps"]]
    assert L.check(lamps) == []
    assert {"dipped", "work", "indicator", "tail", "stop", "reversing", "beacon"} <= {p.kind for p in lamps}
    names = {n.rpartition(":")[0] for n in g["meta"]["names"]["near"]}
    assert {p.name for p in lamps} <= names                                 # every lamp has a face


@pytest.mark.parametrize("design", FORK + TELE)
def test_what_moves_is_a_part_of_its_own(design):
    m = bake.model(made(design, False), "light", split=True)
    got = {p.node for p in m.parts}
    assert ({"mast", "mast_in", "forks"} if design in FORK else {"boom", "boom_2", "forks"}) <= got
    assert {w for a in m.axles for w in a.wheels.values()} <= got and any(a.steered for a in m.axles)
    if design == "telehandler_rotating":
        assert {"turret", "leg_fl", "leg_rr"} <= got
    if design == "telehandler_site":
        assert {"stab_l", "stab_r"} <= got


def test_the_forks_go_up_and_stay_level():
    for design in FORK + TELE:
        z = []
        for up in (False, True):
            F = np.concatenate([p.V for p in bake.model(made(design, up), "light", split=True).parts if p.node == "forks" and p.name == "FORK"])
            z.append(F[:, 2].min())
            tip = F[F[:, 0] > F[:, 0].max() - .02]
            assert tip[:, 2].min() - F[:, 2].min() < .06, design
        assert z[0] < .45 and z[1] > z[0] + 2.5, (design, z)


def test_lowered_diesel_fork_bars_stay_in_front_of_both_fenders():
    parts = bake.model(made("forklift_diesel_cab", False), "near", split=True).parts
    nose = max(p.V[:, 0].max() for p in parts if p.name == "FENDER")
    assert min(p.V[:, 0].min() for p in parts if p.name == "FORK BAR") > nose + .005
