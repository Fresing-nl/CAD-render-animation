"""0847f in Blender. Choosing a clear approach and preserving a path the user drew."""

SECS = 156      # until a run has recorded it (task 1022)
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
from fresing_render.blender import animation, crane_arrival as CA, drive as DR, lifting, vehicle_presets as VP, vehicle_rig as VR  # noqa: E402
from fresing_render.core import crane_arrival as A  # noqa: E402
from tests.test_crane_arrival_app import LIB, OFF, addon, box, fresh, world  # noqa: E402,F401

SPLIT_FROM = "test_crane_arrival_app"


def test_it_comes_from_the_side_that_is_free():
    scene, c = fresh(heading=0.0, at=(0.0, 0.0, 0.0))
    got = CA.make(scene, c)
    x, y = DR.read(got["drive"]).pieces[0].points[1]                                      # half-way its straight way, from the left
    c = lifting.crane_named(scene, c.name)
    box("SHED", x + 5.0, y, 4.5, 4.0)
    got = CA.make(scene, c)
    assert got["side"] == A.RIGHT and got["notes"] == []
    c = lifting.crane_named(scene, c.name)
    got = CA.make(scene, c, side=A.LEFT)                                                # asked for: made, and said
    assert got["side"] == A.LEFT and "'SHED' stands in its way" in got["notes"][0]
    box("WALL", x + 5.0, -y, 4.5, 30.0)                                                 # higher than the crane
    got = CA.make(scene, lifting.crane_named(scene, c.name))
    assert got["side"] == A.BEHIND and got["notes"] == []
    box("KERB", -20.0, 0.0, 1.0, 0.15)                                                  # driven over
    assert CA.make(scene, lifting.crane_named(scene, c.name))["side"] == A.BEHIND
    box("HUT", -30.0, 0.0, 1.0, 2.0)
    got = CA.make(scene, lifting.crane_named(scene, c.name))
    assert "stands in its way, from every side" in got["notes"][0]
    assert len(scene.fresing.drives) == 1 and len(scene.fresing.animations) == 1        # never a second one


def test_what_stands_where_a_leg_comes_down():
    scene, c = fresh(heading=0.0, at=(0.0, 0.0, 0.0))
    box("CRATE", 0.971 + 3.95, 3.0, 0.3, 1.0)
    got = CA.make(scene, c, side=A.BEHIND)
    assert any("'CRATE' stands where a leg comes down" in n for n in got["notes"])


def test_made_again_it_keeps_the_other_steps_and_the_users_path():
    scene, c = fresh()
    got = CA.make(scene, c, how=CA.LEGS)
    a = got["anim"]
    assert [b.name for b in a.blocks] == [CA.POSE, CA.DRIVE, "Legs out", "Jacks down", *OFF]
    b = a.blocks.add()
    b.kind, b.name = "JOINT", "Mine"
    n = len(scene.fresing.drives)
    got = CA.make(scene, lifting.crane_named(scene, c.name), how="Long reach")
    a = got["anim"]
    assert len(scene.fresing.animations) == 1 and len(scene.fresing.drives) == n
    assert [x.name for x in a.blocks] == [CA.POSE, CA.DRIVE, "Legs out", "Jacks down", *OFF, "Boom up", "Turns round", "Boom out", "Hook down",
                                          "Mine"]
    item = DR.get(scene, got["drive"].name)
    data = item.data
    got = CA.make(scene, lifting.crane_named(scene, c.name), side=CA.OWN)
    assert got["drive"].data == data and got["side"] == CA.OWN


def test_a_path_the_user_drew_is_not_written_over():
    scene, c = fresh(heading=0.0, at=(0.0, 0.0, 0.0))
    with pytest.raises(RuntimeError, match="no path yet"):
        CA.make(scene, c, side=CA.OWN)
    VP.ready(scene, c)
    c = lifting.crane_named(scene, c.name)
    mine = DR.add(scene, c.root, [(-40.0, 0.0), (-20.0, 1.0), (0.0, 0.0)])
    name, data = mine.name, mine.data
    got = CA.make(scene, c)
    assert got["drive"].name != name and DR.get(scene, name).data == data
    assert VP.mode_of(VR.spec(VR.rigs(scene)[0])) == VP.ROAD                            # as the user has it


def test_it_says_why_not():
    scene, c = fresh()
    ld = scene.fresing.lifting.loads.add()
    ld.rig_state, ld.hung_on = "HUNG", c.name
    assert "set it down first" in CA.why_not(scene, c)
    with pytest.raises(RuntimeError, match="set it down first"):
        CA.make(scene, c)
    assert not len(scene.fresing.drives) and not len(scene.fresing.animations)
    scene.fresing.lifting.loads.clear()
    k = lifting.place(bpy.context, os.path.join(LIB, "KB-20"), location=(30.0, 0.0, 0.0))
    with pytest.raises(RuntimeError, match="no all-terrain"):
        CA.make(scene, k)


def test_a_built_animation_is_taken_off_first():
    scene, c = fresh()
    root, W = c.root, world(c.root)
    animation.bake(scene, CA.make(scene, c)["anim"])
    scene.frame_set(100)
    c = lifting.crane_named(scene, c.name)
    assert CA.why_not(scene, c) == ""
    got = CA.make(scene, c)
    assert not animation.has_keys(scene) and np.allclose(world(root), W, atol=1e-6)
    x, y, _z, _h = DR.home_place(scene, got["drive"], root)
    assert np.allclose(DR.read(got["drive"]).pieces[0].points[-1], (x, y), atol=1e-6)
