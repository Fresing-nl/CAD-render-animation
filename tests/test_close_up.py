"""Task 0918: the rule which thing shows its Close-up form, and the two shapes it is proved on (no Blender)."""

SECS = 8      # until a run has recorded it (task 1022)

import ast
import inspect
import math

import numpy as np
import pytest

from fresing_render.core import close_trolley, gear_close, props_detail
from fresing_render.core import close_up as C
from fresing_render.core import gear_hardware as HW

CUBE = np.array([[-0.5, -0.5, 0.0], [0.5, 0.5, 1.0]])


def eye(at, lens=50.0, wide=1920, high=1080):
    """A camera at ``at`` that looks along +y."""
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = (1, 0, 0), (0, 0, 1), (0, -1, 0), at
    f, near, far = 2 * lens / 36.0, 0.01, 1000.0
    P = np.array([[f, 0, 0, 0], [0, f * wide / high, 0, 0], [0, 0, -(far + near) / (far - near), -2 * far * near / (far - near)],
                  [0, 0, -1, 0]])
    return C.Eye(np.linalg.inv(M), P, float(wide))


def look(at, thing=(0, 0, 0), box=CUBE, **kw):
    P = np.eye(4)
    P[:3, 3] = thing
    f, n = C.seen(eye(at, **kw), P[None], box[None])
    return float(f[0]), float(n[0]), bool(C.wanted(f, n)[0])


def test_near_is_close_up_far_is_not():
    f, n, on = look((0, -2.5, 0.5))
    assert on and f < C.FINE
    # one point of the picture at the front face, 2 m away: 36/50 * 2 m / 1920
    assert f == pytest.approx(36 / 50 * 2.0 / 1920, rel=0.05)
    assert not look((0, -30, 0.5))[2]


def test_a_larger_picture_shows_more_of_it():
    assert not look((0, -7.5, 0.5))[2]
    assert look((0, -7.5, 0.5), wide=3840, high=2160)[2]


def test_behind_and_beside_the_camera_is_not_seen():
    assert not look((0, 3.0, 0.5))[2]
    assert not look((9.0, -2.0, 0.5))[2]


def test_a_thing_the_camera_stands_in_is_close():
    assert look((0, 0, 0.5), box=np.array([[-3.0, -3, 0], [3, 3, 3]]))[2]


def test_a_tiny_thing_shows_nothing_of_it():
    assert not look((0, -2.5, 0), box=CUBE * 0.01)[2]


def test_the_choice_by_hand_and_the_projects_best():
    assert C.level("AUTO", "CLOSE", True) == "CLOSE" and C.level("AUTO", "CLOSE", False) != "CLOSE"
    assert C.level("CLOSE", "CLOSE", False) == "CLOSE"
    for own in ("NORMAL", "LIGHT"):
        assert C.level(own, "CLOSE", True) == own
    assert C.level("CLOSE", "NORMAL", True) != "CLOSE"


def test_shots_and_their_moments():
    assert C.shots(1, 100, [40, 40, 1, 200]) == [(1, 39), (40, 100)]
    assert C.shots(1, 10, []) == [(1, 10)]
    for pieces in ([(1, 39), (40, 100)], [(1, 1)], [(k * 10 + 1, k * 10 + 10) for k in range(80)]):
        got = C.moments(pieces)
        assert len(got) == len(pieces)
        for (a, b), frames in zip(pieces, got):
            assert frames[0] == a and frames[-1] == b and frames == sorted(set(frames))


def test_a_jump_of_the_camera_is_a_cut():
    P = np.zeros((60, 3))
    P[:, 0] = np.arange(60) * 0.05
    assert list(C.jumps(P)) == []
    P[30:, 1] += 12.0
    assert list(C.jumps(P)) == [30]


# ---- the two shapes ------------------------------------------------------------------------------

def closed(m) -> int:
    """Edges that do not have two sides (0: a closed shell)."""
    t = np.asarray(m.tris)
    e = np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), axis=1)
    _u, n = np.unique(e, axis=0, return_counts=True)
    return int((n % 2).sum())


def sound(m, most):
    assert len(m.tris) <= most, f"{len(m.tris):,} triangles, {most:,} allowed"
    assert np.isfinite(m.verts).all()
    assert closed(m) == 0
    A, B, D = (m.verts[m.tris[:, k]] for k in range(3))
    assert (np.linalg.norm(np.cross(B - A, D - A), axis=1) > 1e-16).all(), "a face without area"


SHACKLES = [(0.022, 0.032, 0.1, 0.019), (0.035, 0.051, 0.12, 0.029), (0.0127, 0.018, 0.05, 0.011), (0.070, 0.105, 0.26, 0.064)]


@pytest.mark.parametrize("size", SHACKLES)
@pytest.mark.parametrize("kind", [("bow", "safety"), ("dee", "screw")])
def test_the_shackle_from_near(size, kind):
    near, normal = HW.shackle(*size, *kind, lv=HW.CLOSE), HW.shackle(*size, *kind)
    sound(near, 40_000)
    assert len(near.tris) > 3 * len(normal.tris)
    for a, b in ((near.verts.min(0), normal.verts.min(0)), (near.verts.max(0), normal.verts.max(0))):
        assert np.abs(a - b).max() < 0.06 * size[3] + 0.001, "another size or another place"


def test_a_piece_knows_what_it_was_asked_for():
    got = HW.shackle(*SHACKLES[0])
    recipe, _F = got.close
    module, name = recipe["f"].split(".")
    assert (module, name) == ("gear_hardware", "shackle")
    assert HW.shackle(*recipe["a"], lv=HW.CLOSE).tris.shape == HW.shackle(*SHACKLES[0], lv=HW.CLOSE).tris.shape
    M = np.eye(4)
    M[:3, 3] = (1, 2, 3)
    assert np.allclose(got.moved(M).close[1][:3, 3], (1, 2, 3))
    assert all(p.close is not None for _k, p in HW.by_look(got))


def test_the_trolley_from_near():
    c = props_detail.CLOSE["TOOL_TROLLEY"]
    m = c.shape()
    sound(m, 120_000)
    lo, hi = m.verts.min(0), m.verts.max(0)
    assert np.allclose([lo, hi], c.box, atol=0.004)
    pts = np.array([p for sh in props_detail.prop("TOOL_TROLLEY") for p in props_detail._points(sh)]) if hasattr(
        props_detail, "prop") else None
    if pts is not None:
        assert np.abs(lo - pts.min(0)).max() < 0.03 and np.abs(hi - pts.max(0)).max() < 0.03
    assert len(c.looks) == len(close_trolley.LOOKS)
    assert int(np.max(m.look)) < len(c.looks)
    assert abs(m.attrs["wear"]).max() <= 1.5


def test_the_letters_name_what_the_piece_knows():
    """Its size – never a load limit: the shape is not told one."""
    words = [n.value for n in ast.walk(ast.parse(inspect.getsource(gear_close.shackle))) if isinstance(n, ast.Constant)
             and isinstance(n.value, str)][1:]
    assert words and not any("WLL" in w or w.endswith("T") for w in words)
    assert math.isclose(len(HW.shackle(*SHACKLES[0], lv=HW.CLOSE).verts), len(gear_close.shackle(*SHACKLES[0]).verts))


def test_a_crowd_needs_one_inverse_and_only_visible_boxes_get_sampled(monkeypatch):
    places = np.repeat(np.eye(4)[None], 256, axis=0)
    places[:, 1, 3] = np.arange(-128, 128)
    places[:20, 0, 0] = -1
    places[128, 2, 2] = 0  # degenerate transform
    boxes = np.broadcast_to(CUBE, (256, 2, 3))
    camera = eye((0, 0, .5))
    expected = np.array([C.seen(camera, p, CUBE) for p in places]).squeeze().T
    calls, points = [], []
    inverse, product = np.linalg.pinv, np.einsum

    def counted(m):
        calls.append(len(m))
        return inverse(m)

    def projected(eq, *args, **kw):
        if eq == "nij,npj->npi":
            points.append(len(args[1]))
        return product(eq, *args, **kw)

    monkeypatch.setattr(np.linalg, "pinv", counted)
    monkeypatch.setattr(np, "einsum", projected)
    np.testing.assert_array_equal(C.seen(camera, places, boxes), expected)
    assert calls == [256]
    assert points and sum(points) <= 129


@pytest.mark.parametrize("ortho", [True, False])
def test_culling_matches_individual_boxes_for_shifted_lens_and_mirrored_parts(ortho):
    rng = np.random.default_rng(1054)
    places = np.repeat(np.eye(4)[None], 160, axis=0)
    places[:, :3, 3] = rng.uniform(-5, 5, (160, 3))
    places[:, :3, :3] = rng.normal(size=(160, 3, 3))
    places[::19, 0, :3] = 0
    boxes = np.sort(rng.uniform(-1, 1, (160, 2, 3)), axis=1)
    camera = eye((0, 0, .5))
    if ortho:
        camera = C.Eye(camera.view, np.eye(4), camera.wide)
    camera.proj[0, 2] += .35
    camera.proj[1, 2] -= .1
    expected = np.array([C.seen(camera, p, b) for p, b in zip(places, boxes)]).squeeze().T
    np.testing.assert_array_equal(C.seen(camera, places, boxes), expected)


def test_float32_projection_keeps_boxes_on_the_margin():
    proj = np.eye(4, dtype=np.float32)
    proj[0, 0] = proj[1, 1] = 50
    proj[3, 2], proj[3, 3] = -1, 0
    camera = C.Eye(np.eye(4), proj, 3840.)
    places = np.tile(np.eye(4), (64, 1, 1))
    places[:, :3, 3] = (2.12, 0, -100)
    boxes = np.tile([[0., -1., 0.], [1., 1., 1.]], (64, 1, 1))
    assert C.wanted(*C.seen(camera, places, boxes)).all()
