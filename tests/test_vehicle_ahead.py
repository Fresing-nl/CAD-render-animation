"""Task 0836g: the long shapes of vehicles (a truck's cab, a van's body) made ahead by helper programs, and the few bodies of vans among many."""
import json
import os

import bpy
import pytest

import fresing_render
from fresing_render.blender import vehicle_ahead as A, vehicles as B
from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import ahead, bake, many as M, page as PG, picture as P


def cabs(sp):
    """The body, as one word."""
    return {"|".join(sorted(p.key for p in V.design_of(sp).frame.drawn(sp, False).pieces() if p.kind == "cab"))}


def test_many_vans_have_few_bodies_and_their_own_looks():
    sps = [M.draw(M.ask(seed=5, only=("van",), scheme="white"), i, "OFF") for i in range(80)]
    bodies = {}
    for sp in sps:
        assert not V.problems(sp) and sp["paint"]["scheme"] == "white" and sp["state"] == "OFF"
        bodies.setdefault(sp["design"], set()).update(cabs(sp))
    assert len(bodies) == 3 and all(1 < len(k) <= M.FEW for k in bodies.values())
    assert len({sp["plate"] for sp in sps}) > 70
    other = [M.draw(M.ask(seed=6, only=("van",)), i, "OFF") for i in range(80)]             # (another number: the same bodies, no waiting)
    assert set().union(*map(cabs, other)) == set().union(*bodies.values())


def test_trucks_keep_every_choice():
    sp = V.random_spec(3, {"group": "truck"})
    assert M.few(sp, 9) is sp


def test_missing_names_each_shape_once(tmp_path):
    a = PG.sample(V.design("truck_town"))
    b = {**a, "paint": {"scheme": "plain", "c1": "RAL 3020"}, "seed": 4}
    jobs = ahead.missing([a, b, PG.sample(V.design("semi_curtain_long"))], str(tmp_path))
    assert [j[1] for j in jobs] == [0, 1] and json.loads(jobs[0][0])["design"] == "truck_town"
    assert not ahead.missing([a], "")                                                       # nothing is kept: nothing to make ahead


def test_a_body_with_a_part_swapped_is_one_job_and_the_part_another(tmp_path):
    sp = V.random_spec(1001, {"design": "van_medium"})
    kinds = [p.kind for p in V.design_of(sp).frame.drawn(sp, False).pieces()]
    if kinds.count("part") == 0 or kinds.count("cab") < 3:
        pytest.skip("this number draws no swapped part any more")
    assert len(ahead.missing([sp], str(tmp_path))) == 2 + kinds.count("part")


@pytest.fixture(scope="module")
def made(tmp_path_factory):
    """One truck's cab, both levels, made by the helpers."""
    base = str(tmp_path_factory.mktemp("shapes"))
    sp, said = PG.sample(V.design("truck_town")), []
    assert A.ensure([sp], base=base, say=said.append)
    stats = dict(A.S["pool"].stats)
    A.close()
    return base, sp, said, stats


def test_helpers_make_it_and_it_is_found_again(made):
    base, sp, said, stats = made
    assert not ahead.missing([sp], base) and said[-1] == 1.0 and not stats["errors"]
    if A.clash_pool.default_helpers():
        assert stats["by_helpers"] == 2
    p, d = next(p for p in V.design_of(sp).frame.drawn(sp, False).pieces() if p.kind == "cab"), V.design_of(sp)
    got = bake.cached_piece(p, d.frame.limits[0], d.frame.limits[1]["cab"], base)
    assert {"near", "light", "far", "meta"} <= set(got) and set(got["meta"]["names"]) >= {"near", "light"}
    assert len(got["near"]["T"]) > 2 * len(got["light"]["T"]) and got["meta"]["lamps"]


def test_the_picture_takes_the_same_shape(made):
    base, sp, _said, _stats = made
    a = P.shape(sp, base)
    z = V.design_of(sp).size(sp)
    assert a["V"][:, 0].min() == pytest.approx(z.rear, abs=.15) and a["V"][:, 0].max() == pytest.approx(z.front, abs=.15)
    assert P.draw(a, sp)[..., 3].mean() > .1


def test_stop_gives_up_and_leaves_nothing_half(tmp_path):
    sp = PG.sample(V.design("truck_site"))
    assert not A.ensure([sp], base=str(tmp_path), stop=lambda: True)
    assert not [f for f in os.listdir(tmp_path) if "cab" in f] and A.S["pool"] is None


def test_a_button_waits_for_its_shapes(made):
    base, sp, _said, _stats = made
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    B.FOLDER[0] = base
    try:
        got = A.when_ready(None, bpy.context, [sp], lambda op, c: {"FINISHED", c.scene.name})
        assert "FINISHED" in got and A.S["job"] is None
    finally:
        B.FOLDER[0] = None
        fresing_render.unregister()


def test_the_version_with_turning_wheels_is_made_ahead_too(tmp_path):
    """Task 0884m: coupling froze the app for 32 s the first time – that version was not among the jobs."""
    sp = PG.sample(V.design("truck_long_round"))
    whole, parts = ahead.missing([sp], str(tmp_path)), ahead.missing([sp], str(tmp_path), parts=True)
    assert len(whole) == 2 and len(parts) == 1                                      # each level by itself; in parts both out of one calculation
    f = V.design_of(sp).frame
    cab = [p for p in f.drawn(sp, True).pieces() if p.kind == "cab"]
    for p in cab:
        open(ahead.bake.piece_path(p, str(tmp_path), True, ahead.LEVELS), "w").close()
    assert not ahead.missing([sp], str(tmp_path), parts=True) and len(ahead.missing([sp], str(tmp_path))) == 2
