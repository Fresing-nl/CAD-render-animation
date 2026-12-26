"""What the shared kit draws shines the way it lies (task 0910): flat faces, rounded boxes, round corners, rolled edges, cuts in a skin."""
import math

import bpy  # noqa: F401 – brings mathutils
import numpy as np
import pytest

from fresing_render.core.vehicles import kit


def off(p, widest=0.0):
    """Per triangle: how far the shine of its corners lies from the way it faces, in degrees; only faces wider than ``widest``."""
    P = p.V[p.T]
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    a = np.linalg.norm(n, axis=1)
    wide = a / np.maximum(np.linalg.norm(P - np.roll(P, 1, 1), axis=2).max(1), 1e-12) > max(widest, 1e-6)
    d = np.einsum("tij,tj->ti", p.N[p.T], n / np.maximum(a, 1e-15)[:, None])
    return np.degrees(np.arccos(np.clip(d, -1, 1))).max(1)[wide]


def grid(nx, ny, cell=.05):
    """A flat sheet looking up, its points in rows."""
    x, y = np.meshgrid(np.arange(nx + 1) * cell, np.arange(ny + 1) * cell, indexing="ij")
    V = np.stack([x, y, 0 * x], 2).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(nx), np.arange(ny), indexing="ij")
    at = lambda i, j: i * (ny + 1) + j                                                          # noqa: E731
    F = np.stack([at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)], 2).reshape(-1, 4)
    return kit.Part("PANEL", "body", V, kit.tris(F), np.tile([0, 0, 1.0], (len(V), 1)))


def test_a_flat_face_beside_a_bevel_stays_flat():
    p = kit.plate("P", "body", kit.rect(-.3, -.2, .3, .2, .03), kit.TOP, 0, .01, bevel=.003)
    top = (p.V[p.T][:, :, 2] > .01 - 1e-6).all(1)
    assert top.any() and p.N[p.T[top]][:, :, 2].min() > .9999


@pytest.mark.parametrize("seg", (1, 2, 3))
def test_a_rounded_box_is_flat_on_its_sides_and_turns_on_its_edges(seg):
    p = kit.rbox("B", "body", (.6, .3, .2), (1, 2, 3), .03, seg)
    P = p.V - (1, 2, 3)
    core = np.clip(P, [-.27, -.12, -.07], [.27, .12, .07])
    d = P - core
    assert np.abs(np.linalg.norm(d, axis=1) - .03).max() < 1e-9 and np.abs(d / .03 - p.N).max() < 1e-9
    assert off(p).max() < 90 / seg / 2 * 1.5


@pytest.mark.parametrize("r", (.01, .05, .2, .4))
def test_a_round_corner_is_as_fine_as_one_sees(r):
    o = kit.rounded([(0, 0), (1, 0), (1, 1), (0, 1)], r)
    c = np.array([1 - r, 1 - r])
    q = o[(o >= c - 1e-9).all(1)]
    mid = (q[1:] + q[:-1]) / 2
    assert np.abs(np.linalg.norm(q - c, axis=1) - r).max() < 1e-9 and r - np.linalg.norm(mid - c, axis=1).min() <= kit.CHORD + 1e-9
    said = kit.rounded([(0, 0), (1, 0), (1, 1), (0, 1)], r, 6)                                   # who says how many pieces gets them
    assert len(said) == 28
    with kit.at_level("light"):
        assert len(kit.rounded([(0, 0), (1, 0), (1, 1), (0, 1)], r)) == 28


def test_the_rolled_edge_of_a_short_side_between_long_ones_faces_its_own_way():
    """An end 50 mm wide between sides of 0.6 m: it took the way of the long ones and shone up to 85 degrees wrong."""
    p = grid(12, 1)
    n = len(p.T)
    kit.add_lips(p, .002, .012)
    P = p.V[p.T[n:]]
    end = np.abs(P[:, :, 0].mean(1) - .6) < .004                                                 # the end at x = 0.6
    end &= np.ptp(P[:, :, 1], axis=1) > .03
    assert end.sum() >= 4
    N = p.N[p.T[n:][end]]
    assert N[:, :, 1].max() < 1e-6 and off(kit.Part("L", "body", p.V, p.T[n:][end], p.N)).max() < 60
    flange = N[np.ptp(P[end][:, :, 2], axis=1) > .005]
    assert len(flange) and flange[:, 0].min() > -1e-6


def test_a_point_that_shines_another_way_is_put_right_without_a_new_triangle():
    p = grid(6, 6)
    p.N[24] = [math.sin(1), 0, math.cos(1)]
    p.sheet = .003
    q = kit.light_right(p)
    assert off(p).max() > 50 and off(q).max() < 1 and len(q.T) == len(p.T)
    assert np.array_equal(q.V[q.T], p.V[p.T])                                                    # nothing moved


def test_a_coarse_round_piece_is_no_fault():
    """A bend drawn with few faces keeps its soft shine: it does not become a row of flats."""
    a = np.radians(np.arange(0, 91, 18))
    V = np.array([(math.sin(t), y, math.cos(t)) for t in a for y in (0.0, 1.0)])
    F = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(5)]
    p = kit.Part("BEND", "body", V, kit.tris(np.array(F)), V * [1, 0, 1], sheet=.003)
    assert kit.light_right(p) is p


def test_a_piece_made_wider_still_shines_the_way_it_lies():
    p = kit.revolve("BALL", "body", [(.2 * math.sin(q), .2 * math.cos(q)) for q in np.linspace(0, math.pi, 25)], 40, "z")
    for R in (np.eye(3) * .9, np.diag([2, 1, 1.0]), np.diag([1, -1.5, 1.0])):
        q = p.moved(R)
        assert np.abs(np.linalg.norm(q.N, axis=1) - 1).max() < 1e-9 and off(q, .002).max() < 14


def test_a_round_wall_shines_evenly_however_its_faces_are_cut():
    p = kit.revolve("TUBE", "body", [(.3, .1), (.3, -.1)], 32)
    d = p.V * [1, 0, 1]
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    assert np.degrees(np.arccos(np.clip(np.abs(np.einsum("ij,ij->i", d, p.N)), -1, 1))).max() < .1


def test_a_needle_leaves_no_point_without_a_way_out():
    for V in ([(0, 0, 0), (1, 0, 0), (.5, 2e-9, 0), (.5, -.4, 0)], [(0, 0, 0), (1e-6, 0, 0), (5e-7, 4e-8, 0), (5e-7, 0, 1)]):
        p = kit.part("N", "body", np.array(V, float), np.array([(0, 1, 2), (1, 0, 3)]))
        assert np.abs(np.linalg.norm(p.N, axis=1) - 1).max() < 1e-6


def test_every_finished_shape_near_enough_is_put_right():
    for level, want in (("near", 1.0), ("light", 50.0)):
        p = grid(6, 6)
        p.N[24], p.sheet = [math.sin(1), 0, math.cos(1)], .003
        with kit.at_level(level):
            got = off(kit.within([p], 10 ** 6)[0]).max()
        assert got < 1 if level == "near" else got > want
