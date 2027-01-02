"""Nothing that breaks hangs under the walking excavator's legs (task 0908b round 3, the owner: "easily hit by the ground"): its lift cylinders lie on top."""

SECS = 188      # until a run has recorded it (task 1022)
import math

import numpy as np
import pytest

pytest.importorskip("bpy")

from fresing_render.core import vehicles as V                           # noqa: E402
from fresing_render.core.vehicles import machine_frame as F, machine_stand as MS, modular as M      # noqa: E402

LEGS = ("fl", "fr", "rl", "rr")


def new(**pose):
    d = V.design("machine_walker")
    return {**V.new(d.kind, design=d.id), **{"to_" + k: float(v) for k, v in pose.items()}}


def lowest(lay, matrix, ground) -> dict:
    """{leg: {"leg": metres its box is over the ground, "lift": …, "hoses": …, "swing": …, "guard": …}}"""
    out, guards, swings = {k: {} for k in LEGS}, [], {}
    for pc in lay.pieces():
        what, k = pc.node.split("_")[0], pc.node.replace("_rod", "").rstrip("_0123456789").rsplit("_", 1)[-1]
        for p in M.placed(M.model_of(pc, "close", False, F.BUDGET), pc).parts:
            W = p.V @ matrix[:3, :3].T + matrix[:3, 3]
            h = float((W[:, 2] - MS.heights(ground, W[:, 0], W[:, 1])).min())
            if p.name == "CYLINDER GUARD":
                guards.append((p.V.mean(0), h))
            elif k in LEGS:
                name = "hoses" if pc.kind == "line" or what in ("lift", "leg", "side") and ("HOSE" in p.name or "SWIVEL" in p.name) else \
                    {"ram": "lift" if "lift" in pc.node else "swing", "leg": "leg"}.get(what)
                if name and not (what == "leg" and p.name not in ("LEG", "WEAR PLATE")):
                    out[k][name] = min(out[k].get(name, 9), h)
                    if name == "swing" and p.name == "CYLINDER":
                        swings[k] = p.V.mean(0)
    for k, c in swings.items():
        out[k]["guard"] = min(guards, key=lambda g: math.dist(g[0], c))[1]
    return out


@pytest.mark.parametrize("slope,way", [(0, 0), (20, 0), (20, 90), (35, 0), (35, 90), (45, 0), (45, 180)])
def test_nothing_of_a_leg_is_lower_than_the_leg(slope, way):
    t, c, s = math.tan(math.radians(slope)), math.cos(math.radians(way)), math.sin(math.radians(way))

    def ground(x, y):
        return (x * c + y * s) * t
    S = MS.stand(new(), ground)
    lay = F.FRAME.layout(new(**{k[3:]: v for k, v in S.pose.items() if k.startswith("to_")}))
    got = lowest(lay, S.matrix(), ground)
    print(slope, way, {k: {a: round(b, 3) for a, b in v.items()} for k, v in got.items()})
    for k, g in got.items():
        assert set(g) >= {"leg", "lift", "hoses", "swing", "guard"}, (k, g)
        assert g["lift"] > g["leg"] + .05 and g["hoses"] > g["leg"], (k, g)
        assert g["swing"] > min(g["guard"], g["leg"]), (k, g)               # a stone meets the plate under it, or the leg, first


def test_the_lift_cylinder_is_a_real_one_s():
    """On top of the leg, longest at most 1.8 times its shortest, and strong enough at both ends of the leg's travel: the four lift the machine together."""
    load, R = 14000 / 4 * 9.81, {}
    for up in (-28, -10, 5, 20, 40, 61):
        lay = F.FRAME.layout(new(**{"lift_" + k: up for k in LEGS}))
        nodes = lay.rig.nodes.values() if isinstance(lay.rig.nodes, dict) else lay.rig.nodes
        for r in (q for q in lay.rig.rams if "lift" in q.id):
            A, B = (np.array(lay.state.at(*e)) for e in (r.a, r.b))
            k = r.id.rsplit("_", 1)[-1]
            pin = np.array(lay.state.at("leg_" + k, tuple(next(q.at for q in nodes if q.id == "leg_" + k))))
            R.setdefault(k, []).append((up, math.dist(A, B), A, B, pin))
    for k, rows in R.items():
        L = [q[1] for q in rows]
        assert max(L) <= 1.8 * min(L), (k, L)
        for up, long, A, B, pin in rows:
            d = B - A
            lever = np.linalg.norm(np.cross(d, pin - A)) / long
            foot = MS.Legged(new(**{"lift_" + k: up})).legs[LEGS.index(k)].wheel(up, 0.0, 0.0)
            bar = load * math.hypot(*(np.array(foot) - pin)[:2]) / lever / (math.pi * .046 ** 2) / 1e5
            print(k, up, round(long, 3), "lever", round(lever, 3), "bar", round(bar))
            assert A[2] > pin[2] + .2 and lever > .12 and bar < 320, (k, up, bar)      # (the pressure real ones of this size work with: 320 to 350 bar)
