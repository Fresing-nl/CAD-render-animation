"""0980: check the visible plating, not the separate solid used for displacement."""
import bpy  # noqa: F401
import numpy as np
import pytest

from fresing_render.core import boats
from fresing_render.core.boats import fit, ship_frame as frame
from fresing_render.core.vehicles import kit


@pytest.mark.parametrize("end", [(0, 0, 3), (3, 0, 0), (1, 0, -6), (0, 4, 0), (4, -1, 2)])
def test_beam_sections(end):
    p = fit._box_beam("COLUMN", "steel", (0, 0, 0), end, 1.25, 1.55, .98, 1.10)
    along = end / np.linalg.norm(end)
    for centre, w, h in [((0, 0, 0), 1.25, 1.55), (end, .98, 1.10)]:
        rel = p.V - centre
        section = np.unique(rel[abs(rel @ along) < 1e-6], axis=0)
        assert len(section) == 6
        # Both top corners are half a diagonal from the axis.
        assert np.linalg.norm(section, axis=1).max() == pytest.approx(np.hypot(w, h) / 2)


@pytest.mark.parametrize("design", sorted(frame._TYPES))
@pytest.mark.parametrize("level", [level for level in frame.LEVELS if level != "close"])
def test_visible_hull_is_closed(design, level):
    check_visible_hull(design, level)


def check_visible_hull(design, level):
    lay = frame.FRAME.layout(boats.new(frame._TYPES[design].kind, design=design))
    if level == "far":
        model = frame.far(lay)
        assert kit.triangles(model.parts) <= 400
    else:
        piece = next(p for p in lay.pieces() if p.kind == "hull")
        model = frame.model_of(piece, level, 1.5)
    faces = np.concatenate([p.V[p.T] for p in model.parts if p.name.startswith("HULL ")])
    _, ids = np.unique(faces.reshape(-1, 3), axis=0, return_inverse=True)
    t = ids.reshape(-1, 3)
    edges = t[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2)
    # Each directed edge must also occur in reverse, including across paint lines.
    def ordered(e):
        return e[np.lexsort(e.T)]
    assert np.array_equal(ordered(edges), ordered(edges[:, ::-1]))
