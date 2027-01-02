"""1054h. View-only geometry keeps the bounds and moving pieces in their own frame."""
import numpy as np


def test_crane_view():
    from fresing_render.core import model_view, workshop_crane as w
    for name in w.KINDS:
        crane = w.fitted(w.Crane(kind=name))
        parts = [p for group in w.parts(crane).values() for p in group]
        total = 0
        for p in parts:
            m = p.mesh
            v, t = model_view.workshop(p)
            assert np.allclose(v.min(axis=0), m.v.min(axis=0))
            assert np.allclose(v.max(axis=0), m.v.max(axis=0))
            assert len(t) <= p.triangles
            if p.moves is not None:
                assert np.array_equal(v, m.v) and np.array_equal(t, m.t)
            total += len(t)
        assert total < sum(p.triangles for p in parts) / 4


def test_box_winding_and_thin_parts():
    from fresing_render.core import model_view
    v = np.array([[-1., 3., 1.], [3., 4., 7.], [1., 5., -4.]])
    t = np.tile([0, 1, 2], (30, 1))
    points, faces = model_view.part(v, t)
    assert len(points) == 8 and len(faces) == 12
    a, b, c = points[faces].transpose(1, 0, 2)
    assert (np.sum(np.cross(b-a, c-a) * (a-points.mean(axis=0)), axis=1) > 0).all()
    v[:, 2] = 0
    assert model_view.part(v, t)[0] is v
    assert model_view.part(v, t[:1])[0] is v
