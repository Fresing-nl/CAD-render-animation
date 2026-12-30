"""Task 1017a: the level "Full" of a cab – panels with two sides, no light through a joint, and nothing changed at the other levels."""
import functools
import json
import os
import sys

import bpy  # noqa: F401  (mathutils)
import numpy as np
import pytest

from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import cab_kit as K, cab_room as R, kit, modular, spec as SP, truck_frame as F

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import cab_light  # noqa: E402
import cab_prints  # noqa: E402

KINDS = list(K.cabs())
SOME = [("long_round", "high"), ("old_bonnet", "day"), ("town", "crew")]


@functools.lru_cache(None)
def cab(kind, size="", level="close"):
    return K.cab(kind, size, level)


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("level", ("near", "light"))
def test_nothing_changed_below(kind, level):
    """Against what stood there before this task (all sizes and levels: ``cab_prints.py``)."""
    was = json.load(open(cab_prints.FILE))
    size = K.cabs()[kind].sizes[-1].id
    assert cab_prints.differs(was[f"{kind}/{size}/{level}"], cab_prints.prints(K.cab(kind, size, level))) == []


def test_nothing_changed_close_by():
    was = json.load(open(cab_prints.FILE))
    for kind, size in SOME:
        assert cab_prints.differs(was[f"{kind}/{size}/close"], cab_prints.prints(cab(kind, size))) == []


@pytest.mark.parametrize("kind,size", SOME)
def test_every_sheet_has_two_sides(kind, size):
    m = cab(kind, size, "full")
    for p in m.parts:
        if p.mat not in K.GLASS and not p.lamp:
            assert not kit.loops(kit.weld(p.V, p.T)[1]), f"{p.name} has an open edge"
    panels = [p for p in m.parts if p.name.startswith("HATCH") and p.mat == "body"] or [p for p in m.parts if p.name.startswith("CAB DOOR") and p.mat == "body"]
    assert panels
    assert kit.triangles(m.parts) <= modular.FULL_MOST["cab"]
    assert kit.triangles(m.parts) > 1.2 * kit.triangles(cab(kind, size).parts)


@pytest.mark.parametrize("kind,size", SOME)
def test_the_outside_stands_where_it_stood(kind, size):
    """Changing the level moves nothing: the same outline."""
    a, b = (np.concatenate([p.V for p in cab(kind, size, level).parts]) for level in ("close", "full"))
    assert np.allclose(a.min(0), b.min(0), atol=2e-3) and np.allclose(a.max(0), b.max(0), atol=2e-3)


def test_the_check_for_light_finds_what_a_game_shows():
    """At Close-up a sheet has one side: a game, which draws no backs, shows daylight behind the bonnet's side."""
    assert cab_light.light("old_bonnet", "sleeper", "close", 1500).backs["BONNET SIDE"] > 1


@pytest.mark.parametrize("kind", KINDS)
def test_every_face_looks_out_and_is_lit_from_there(kind):
    """What a game asks for (his second picture): nothing inside out, no normal against its face, no sheet drawn twice in one place – such a pair is lost on the way over, and light
    came through under the hatch."""
    for p in cab(kind, K.cabs()[kind].sizes[-1].id, "full").parts:
        if p.mat in K.GLASS or p.lamp:
            continue
        P, T = p.V.astype(float), p.T
        F = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
        real = np.linalg.norm(F, axis=1) > 1e-9
        assert (np.einsum("ijk,ik->ij", p.N[T], F)[real] > -1e-9).all(), f"{p.name}: lit from behind"
        W, Q = kit.weld(P, T)
        of = kit.together(len(W), Q)
        v = np.einsum("ij,ij->i", W[Q[:, 0]] - W.mean(0), np.cross(W[Q[:, 1]] - W[Q[:, 0]], W[Q[:, 2]] - W[Q[:, 0]]))
        assert min(v[of == k].sum() for k in np.unique(of)) > -1e-7, f"{p.name}: inside out"
        assert len(np.unique(np.sort(Q, 1), axis=0)) > .995 * len(Q), f"{p.name}: drawn twice in one place"


def test_true_sides():
    """A box inside out, and one with a normal the wrong way."""
    box = kit.rbox("BOX", "body", (1, 1, 1), (0, 0, 3), .1, 1)
    turned = kit.replace(box, T=box.T[:, ::-1], N=-box.N)
    got = kit.true_sides(turned)
    assert np.allclose(got.N[got.T].mean(), box.N[box.T].mean(), atol=1e-6) and (np.sort(got.T, 1) == np.sort(box.T, 1)).all()
    assert (np.einsum("ij,ij->i", got.V[got.T].mean(1) - [0, 0, 3], got.N[got.T].mean(1)) > 0).all()
    N = box.N.copy()
    N[box.T[0, 0]] *= -1
    one = kit.true_sides(kit.replace(box, N=N))
    assert len(one.V) > len(box.V) and (np.einsum("ij,ij->i", one.V[one.T].mean(1) - [0, 0, 3], one.N[one.T].mean(1)) > 0).all()


def test_full_is_no_distance():
    assert modular.FULL not in modular.LEVELS
    m = next(iter(F.modules("body")))
    assert modular.level_of(m, "full") == modular.level_of(m, "close")            # one that draws no more there shares its Close-up
    assert modular.level_of(F.modules("cab")[0], "full") == "full"


def test_a_truck_at_full_has_what_stands_in_its_slots():
    sp = V.new("truck", design="truck_long_round", seed=3)
    lay = F.FRAME.layout(sp)
    usual, full = lay.pieces(), lay.full_pieces()
    there = {p.module.id for p in full if p.kind == "inside"}
    assert {"plain_dashboard", "plain_seat", "plain_bunk"} <= there and not any(p.kind in ("inside", "behind") for p in usual)
    assert len(full) == len(usual) + sum(p.kind in ("inside", "behind") for p in full)
    m = F.make(sp, "full")
    simple = [p for p in F.make(sp, "close").parts if R.owner(lay.room, p) in {"in_dashboard", "in_driver_seat", "in_passenger_seat", "in_bunk_low"}]
    left = {(p.name, len(p.T), tuple(p.V.min(0).round(3))) for p in m.parts}
    assert simple and not [p.name for p in simple if (p.name, len(p.T), tuple(p.V.min(0).round(3))) in left]           # the simple ones went
    assert sum(len(p.T) for p in m.parts) < 1_500_000


def test_driven_from_the_right():
    sp = V.change(V.new("truck", design="truck_town", seed=3), drive="right")
    assert json.loads(SP.write(sp))["drive"] == "right" and not SP.problems(sp)
    assert "drive" not in json.loads(SP.write(V.change(sp, drive="standard")))
    lay = F.FRAME.layout(sp)
    assert lay.room.hand == -1
    side = {hand: np.mean([p.V[:, 1].mean() for p in K.cab("town", "day", "near", hand).parts if p.name == "STEERING WHEEL"]) for hand in ("left", "right")}
    assert side["left"] > .2 and abs(side["left"] + side["right"]) < .02


def test_a_usual_truck_says_nothing_new():
    """No new word in its text and in the key of its shape: a project from before keeps its shapes."""
    for d in ("truck_long_round", "truck_town", "truck_site"):
        sp = V.new("truck", design=d, seed=3)
        words = set(json.loads(SP.write(sp)))
        assert not words & ({"drive", "quality"} | set(R.SLOTS))
        assert not any(w in SP.shape_key(sp) for w in ('"drive"', '"quality"', '"in_'))
        assert SP.shape_key({**sp, "quality": "full"}) == SP.shape_key(sp)


def test_who_can_be_full():
    assert SP.can_be_full(V.new("truck")) and not SP.is_full(V.new("truck"))
    assert SP.is_full(V.change(V.new("truck"), quality="full"))
    other = next(k.id for k in SP.kinds() if k.group == "van")
    assert not SP.is_full({**V.new(other), "quality": "full"})


@pytest.mark.parametrize("kind", KINDS)
def test_an_open_door_shows_the_cab(kind):
    """Not the dark back of the joints: a look in through the driver's open door meets the floor, a seat, the dashboard or the wall across."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    size = K.cabs()[kind].sizes[-1].id
    r, m = R.room(kind, size), K.cab(kind, size, "full", split=True, open_doors=("door_fl",))
    n = np.cumsum([0] + [len(p.V) for p in m.parts])
    tree = BVHTree.FromPolygons(np.concatenate([p.V for p in m.parts]).tolist(), np.concatenate([p.T + k for p, k in zip(m.parts, n)]).tolist(), all_triangles=True)
    of = np.repeat(np.arange(len(m.parts)), [len(p.T) for p in m.parts])
    met, d = [], r.doors["door_fl"]
    for x in np.linspace(max(d["rear"], r.back) + .30, d["front"] - .30, 5):
        for z in np.linspace(r.floor + .12, r.floor + .80, 5):
            hit = tree.ray_cast(Vector((x, r.hip[1] + 1.2, z + .25)), Vector((0, -1, -.2)))
            met.append(m.parts[of[hit[2]]].name if hit[2] is not None else "nothing")
    assert "nothing" not in met and met.count("JOINT BACK") <= 2, met


def test_panels_come_off_one_by_one():
    m = K.cab("town", "crew", "full", split=True)
    ps = K.panels(m.parts, m.doors, m.hatch)
    names = [p.name for p in ps]
    assert len(set(names)) == len(names) > 20
    assert {"CAB DOOR LEFT", "CAB DOOR RIGHT", "CAB DOOR REAR LEFT", "ROOF", "BUMPER"} <= set(names)
    for p in ps:
        assert not kit.loops(kit.weld(p.part.V, p.part.T)[1]), p.name
    door = next(p for p in ps if p.name == "CAB DOOR LEFT")
    assert door.node == "door_fl" and tuple(door.zero) == tuple(m.doors["door_fl"].pivot)
    assert K.panels(K.cab("town", "crew", "close").parts) == []                       # one-sided there: nothing that could be taken off
