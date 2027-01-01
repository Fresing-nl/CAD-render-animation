"""Task 0840c in the app: the workboat among floating containers (blender/float_example.py), what counts as an obstacle
(blender/float_hits.py), the two ticks. Blender as a module; the solver by itself: tests/test_floater_hits.py."""

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
from mathutils import Matrix  # noqa: E402

import fresing_render  # noqa: E402
import sail_scenes as SS  # noqa: E402
from fresing_render.blender import (animation, float_example as X, float_hits as FH, floaters as F, joints,  # noqa: E402
                                    surroundings)


@pytest.fixture(scope="module", autouse=True)
def addon():
    fresing_render.register()
    yield
    fresing_render.unregister()


def _film(scene, things, every=10):
    out = []
    for f in range(scene.frame_start, scene.frame_end + 1, every):
        scene.frame_set(f)
        out.append([np.array(o.matrix_world) for o in things])
    return np.array(out)


def _container(scene, x, y, z=0.0):
    ob = surroundings.add_prop(scene, "CONTAINER")
    ob.matrix_basis = Matrix.Translation((x, y, z))
    SS.update()
    return ob


def test_the_workboat_bumps_and_rocks_them_and_the_ticks_switch_it_off():
    scene = SS.empty()
    root = SS.model(SS.BARGE)
    o = X.set_up_bumps(scene, root)
    a, things = o["animation"], o["things"]
    a.blocks[0].duration = 12.5
    info = animation.bake(scene, a)
    # (a Vessel step that lies still turns no propeller: nothing to say about thrusters she has not got)
    assert not [w for w in info["warnings"] if "Container" in w or "thrusters" in w], info["warnings"]
    r = X.bumps(scene, things, every=2)
    assert r["deep"] < 0.02 and r["went"][0] > 5.0 and r["went"][1] > 2.0
    assert r["went"][2] < 1.0 and r["lean"][2] > 0.4
    first = _film(scene, things)
    animation.bake(scene, a)
    assert np.array_equal(first, _film(scene, things))                 # the same Build, the same film
    s = scene.fresing
    s.float_bump = False
    assert F.stale(scene)
    s.float_ship_waves = False
    animation.bake(scene, a)
    assert not F.stale(scene)
    r = X.bumps(scene, things, every=12)
    assert max(r["went"]) < 0.5 and r["deep"] > 0.5 and r["lean"][2] < 0.4       # she sails through them, no waves
    animation.clear_keys(scene)


def test_let_go_over_the_quay_it_lands_on_it():
    """The quay of the background counts; what is let go over it lies on its top, not in it."""
    scene = SS.empty()
    SS.model(SS.CRANE)
    SS.sea(scene, "QUAY", level=-3.0)
    floor = next(o for o in scene.objects if o.get("fr_env") == "floor")
    P = np.array([floor.matrix_world @ v.co for v in floor.data.vertices])
    top = float(np.median(P[:, 2]))
    c = _container(scene, 12.0, 0.0, top + 1.5)
    F.add(scene, [c], start="RELEASE", release=0.4)
    a = SS.film(scene, 4.0)
    info = animation.bake(scene, a)
    assert not [w for w in info["warnings"] if "Container" in w or c.name in w], info["warnings"]
    scene.frame_set(scene.frame_end)
    SS.update()
    low = min((c.matrix_world @ v.co).z for v in c.data.vertices)
    assert abs(low - top) < 0.05, (low, top)
    animation.clear_keys(scene)


def test_let_go_over_the_deck_of_a_ship_it_goes_along_on_her():
    from fresing_render.blender import vessel_motion, vessel_sail
    scene = SS.empty()
    root = SS.model(SS.BARGE)
    X.sea(scene, 2.0, level=5.15, still=True)
    sh = vessel_sail.add(scene, [root], "Barge")
    mid = vessel_sail.hull(scene, sh).mid
    vessel_sail.set_line(sh, [(mid.x, mid.y), (mid.x + 200.0, mid.y)])
    sh.begins, sh.speed = "SAILING", 6.0
    crate = surroundings.add_prop(scene, "PALLET")
    crate.matrix_basis = Matrix.Translation((10.0, 1.0, 3.5))          # (her deck there is 2.5 m high)
    SS.update()
    F.add(scene, [crate], start="RELEASE", release=0.5)
    a = SS.film(scene, 6.0)
    info = animation.bake(scene, a)
    assert not [w for w in info["warnings"] if crate.name in w], info["warnings"]
    rig = vessel_motion.rig_of(root)
    M = _film(scene, [crate, rig], every=1)
    aboard = np.array([np.linalg.inv(m[1]) @ m[0] for m in M])[:, :3, 3]
    assert np.linalg.norm(M[-1, 1, :2, 3] - M[0, 1, :2, 3]) > 15.0
    assert np.abs(aboard[-50:] - aboard[-1]).max() < 0.05               # it lies still on her
    assert abs(aboard[-1, 2] - aboard[0, 2] + 1.0) < 0.05 and np.abs(aboard[-1, :2] - aboard[0, :2]).max() < 1.0
    animation.clear_keys(scene)


def test_what_counts_as_an_obstacle():
    """A part on a joint is a piece of its own; hidden parts, the sea and what floats itself do not count."""
    from fresing_render.blender import build
    scene = SS.empty()
    root = SS.model(SS.CRANE)
    SS.sea(scene, "SEA", level=0.5)
    parts = SS.parts(scene, root)
    boom = next(p for p in parts if p.name.startswith("BOOM"))
    pedestal = next(p for p in parts if p.name.startswith("PEDESTAL"))
    trolley = next(p for p in parts if p.name.startswith("TROLLEY"))
    joints.create(scene, "SLIDE", [boom], boom.matrix_world.translation.copy(), Matrix.Identity(3).col[0], name="Out")
    trolley.hide_render = True
    c = _container(scene, 20.0, 0.0)
    d = _container(scene, 30.0, 0.0)
    F.add(scene, [c])
    A = FH.Around(scene, F.items(scene))
    rows = {ob.name: (piece, name) for ob, piece, name in A.rows}
    assert rows[pedestal.name][0] == () and rows[boom.name][0] not in ((), rows[pedestal.name][0])
    assert trolley.name not in rows and c.name not in rows and rows[d.name][0] == ()
    assert not [o for o in rows if o.startswith("FR Sea")]
    assert [o.name for o in A.followed()] and build.model_roots(scene)
