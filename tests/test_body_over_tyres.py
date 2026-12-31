"""Nothing of a closed truck body stands in a tyre, nor does the sill of the gas truck (task 0888d, number 207 of ``test_truck_frame.py``): on a low frame the tyres reach up beside its low edge, under a lifted axle too.
Measured on the drawn surface against the tyre as a round body, not on boxes round the parts."""
from __future__ import annotations

import itertools

import numpy as np
import pytest

pytest.importorskip("bpy")

from fresing_render.core import vehicles as V                                                                    # noqa: E402
from fresing_render.core.vehicles import modular, truck_frame as F                                               # noqa: E402

BODIES = ("box", "furniture", "reefer", "curtain", "beverage", "livestock")
TYRES = ("315/80R22.5", "385/65R22.5", "295/80R22.5", "315/70R22.5", "385/55R22.5")


def points(P) -> np.ndarray:
    """Points on the drawn surface, at most about 2 cm apart."""
    out = []
    for p in P:
        A = p.V[p.T]
        out.append(A.reshape(-1, 3))
        long = np.linalg.norm(A - A[:, [1, 2, 0]], axis=2).max(1)
        for n in np.unique(np.ceil(long / .02).astype(int)):
            if n > 1:
                i, j = (q.ravel() for q in np.meshgrid(np.arange(n + 1), np.arange(n + 1)))
                w = np.stack([i, j, n - i - j], 1)[i + j <= n] / n
                out.append(np.einsum("kc,tcx->ktx", w, A[np.ceil(long / .02).astype(int) == n]).reshape(-1, 3))
    return np.concatenate(out)


def in_tyres(sp, level="near") -> dict:
    """{part: how deep it goes into a tyre, mm}: what stands in one by more than 1 mm."""
    lay = F.FRAME.layout(sp)
    P = lay.pieces()
    body = next(p for p in P if p.kind == "body")
    r, w, got = lay.tyre[0], lay.tyre[1], {}
    low = [(q, points([q]) + body.at) for q in modular.model_of(body, level, False, F.BUDGET).parts if (q.V[:, 2] + body.at[2]).min() < lay.axle_z + r + .10]
    for k in range(len(lay.xs)):
        width, middle, twin = lay.wheel_at(k)
        y1, y0 = middle + width / 2 - .005, middle - width / 2 - (width + .03 if twin else 0) + .005
        for q, S in low:
            deep = r - np.hypot(S[:, 0] - lay.xs[k][0], S[:, 2] - lay.wheel_z(k))[(np.abs(S[:, 1]) > y0) & (np.abs(S[:, 1]) < y1)]
            if len(deep) and deep.max() > .001:
                got[q.name] = max(got.get(q.name, 0), round(1000 * float(deep.max())))
    return got


def trucks(body):
    """Trucks with this body whose tyres reach up to it: a low and a usual frame, a lifted axle, every large tyre, its looks, its doors and its side open in turn."""
    n, looks = 0, itertools.product(*([(f"body_{f.id}", o.id) for o in f.options] for f in F.module("body", body).fields if f.id in ("look", "open", "side_door", "side_doors", "style")))
    looks = itertools.cycle([dict(q) for q in looks])
    for height, lift, pairs in (("low", "down", ("4x2", "8x4")), ("normal", "up", ("6x2",)), ("normal", "down", ("4x2",))):
        for tyre in TYRES:
            for axles in pairs:
                try:
                    sp = V.change(V.new("truck", design="truck_long_round"), body=body, axles=axles)
                    sp = V.change(sp, height=height, springs="air", tyre=tyre, **({"lift_axle": "up"} if lift == "up" else {}), **({"twins": "wide"} if tyre.startswith("385") else {}))
                    sp = V.change(sp, **next(looks))
                except (ValueError, KeyError):
                    continue
                if V.problems(sp) or sp["body"] != body or sp["height"] != height or sp["tyre"] != tyre:
                    continue
                n += 1
                yield sp
    assert n >= 10, f"{body}: only {n} trucks"


@pytest.mark.parametrize("body", BODIES)
def test_nothing_of_a_closed_body_stands_in_a_tyre(body):
    seen = {}
    for sp in trucks(body):
        got = in_tyres(sp)
        if got:
            seen[sp["axles"], sp["tyre"], sp["height"], sp.get("body_look"), sp.get("body_open")] = got
    assert not seen, "\n".join(f"{k}: {v}" for k, v in seen.items())


@pytest.mark.parametrize("body", BODIES)
def test_the_same_close_up_and_in_traffic(body):
    for k, sp in enumerate(trucks(body)):
        if k % 5 == 0:
            assert in_tyres(sp, "light") == {}, V.write(sp)
        if k == 0:
            assert in_tyres(sp, "close") == {}, V.write(sp)


def test_on_a_usual_frame_the_body_stays_one_shape():
    """A truck with room over its tyres has the body as it was: nothing cut out, and one shape for every wheelbase."""
    got = set()
    for w in (5.0, 5.4, 5.8):
        lay = F.FRAME.layout(V.change(V.new("truck", design="truck_long_round"), body="box", axles="4x2", height="high", wheelbase=w, body_length=6.2))
        v = lay.body_values()
        assert v.tyres_up == ()
        got.add(next(p for p in lay.pieces() if p.kind == "body").key)
    assert len(got) == 1


def test_number_207_and_no_step_over_a_wheel():
    # The original wild(207) from 0888d. Adding cab and drive choices changes
    # what a random field index means. Keep testing that same low side door.
    sp = V.new("truck", design="truck_site", body="furniture", body_side_doors="one",
               axles="8x4", wheelbase=6.1, height="low", springs="air", load=5.5,
               front=[], side=["ladder"], tyre="315/80R22.5")
    assert sp["axles"] == "8x4" and sp["body_side_doors"] == "one"
    assert sp["body"] == "furniture" and sp["height"] == "low" and in_tyres(sp) == {}
    lay = F.FRAME.layout(sp)                                                                                    # its side door stands over the second front axle
    assert lay.body_values().side_steps == () and lay.body_values().tyres_up


def test_no_lifted_axle_under_a_floor_that_low():
    sp = V.change(V.new("truck", design="truck_long_round"), body="box", axles="6x2", height="normal", springs="air", lift_axle="up")
    assert V.problems(sp) == []
    sp.update(height="low", tyre="315/80R22.5")
    assert any("no axle can be lifted" in t for t in V.problems(sp))


def test_the_sill_of_the_gas_truck_clears_the_tyres():
    """(Its cabinet at the tail is not asked here: on a long wheelbase it reaches over the last axle, see the report of task 0888d.)"""
    got = [(sp["axles"], sp["tyre"], sp["height"], {k: d for k, d in in_tyres(sp).items() if k.startswith(("SIDE SILL", "SILL ARM", "CONTOUR", "SIDE MARKER"))}) for sp in trucks("tank_gas")]
    assert not [g for g in got if g[-1]], got
