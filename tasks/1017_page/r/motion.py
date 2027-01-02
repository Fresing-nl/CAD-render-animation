"""1017r. Check the moving shell, available accessory positions and occupied slots in both hands.
A rigid-motion and placement check. Use check.py --compare for the separate geometry checker.
"""
from dataclasses import replace
from itertools import combinations
from pathlib import Path
import sys

import bpy  # noqa: F401
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from fresing_render.core.vehicles import cab_kit, cab_sets, cab_things, modular, parts, spec, truck_frame


def positions(kind, size, hand, shell):
    option = "sleeper" if size == "sleeper_low" else size
    sp = spec.new("truck", design="truck_"+kind, cab=option,
                  quality="full", drive=hand, seed=3, cab_load="full")
    r = truck_frame.FRAME.layout(sp).room
    assert (r.kind, r.size) == (kind, option), (r.kind, r.size, kind, option)
    for key in cab_things.catalogue():
        fit, bad = cab_things.fit(r, {"cab_items": [key]})
        assert bool(fit) != bool(bad)
    for style in cab_sets.SETS:
        fitted, _ = cab_sets.apply(sp, style)
        lay = truck_frame.FRAME.layout(fitted)
        assert not lay.clashes and not lay.inner[1] and lay.cab_fittings
        assert not any(cab_things.intersect(a, b) for a, b in combinations(lay.cab_fittings, 2))
        pieces = modular.pieces_at(lay, "full")
        base = next(p for p in pieces if p.kind == "cab")
        # Carry a marker at every fitting's actual origin. Check the door leaf itself below.
        markers = [replace(shell.cab[0], name="FITTING ORIGIN", V=shell.cab[0].V[:3]*0 + np.subtract(p.at, base.at),
                           N=shell.cab[0].N[:3], node=p.node) for p in pieces if p.kind == "inside"]
        for fraction in (0., .5, 1.):
            doors = dict.fromkeys(shell.doors, fraction)
            moved = parts.opened(markers, shell.doors, doors)
            body = replace(shell, cab=moved, links=[], carrier=[], fixed=[])
            tilted = body.posed(hatch=fraction, tilt=fraction)[:len(moved)]
            before, after = (np.array([q.V[0] for q in rows]) for rows in (moved, tilted))
            assert np.isfinite(after).all()
            assert np.allclose(np.linalg.norm(before-before[0], axis=1),
                               np.linalg.norm(after-after[0], axis=1), atol=1e-5)


if __name__ == "__main__":
    for kind, cab in cab_kit.cabs().items():
        if sys.argv[1:] and kind not in sys.argv[1:]:
            continue
        for size in cab.sizes:
            shell = cab_kit.cab(kind, size.id, "full", split=True)
            for fraction in (0., .5, 1.):
                moved = parts.opened(shell.cab, shell.doors, dict.fromkeys(shell.doors, fraction))
                posed = replace(shell, cab=moved).posed(hatch=fraction, tilt=fraction)
                assert np.isfinite(np.concatenate([q.V for q in posed])).all()
            for hand in ("standard", "right"):
                positions(kind, size.id, hand, shell)
                print(kind, size.id, hand, flush=True)
