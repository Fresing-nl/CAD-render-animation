"""How worn a machine looks (task 0908b, by the rule of 0921): six numbers; at 0 nothing of it is left."""

SECS = 38      # until a run has recorded it (task 1022)
import os
import tempfile

import bpy
import numpy as np
import pytest

from fresing_render.blender import machine_wear, vehicles as B
from fresing_render.core.vehicles import looks, wear


def test_the_ready_sets_are_six_numbers_between_0_and_1():
    assert wear.READY["new"] == (0,) * 6
    for how, v in wear.READY.items():
        assert len(v) == len(wear.NAMES) == 6 and all(0 <= q <= 1 for q in v), how
    assert wear.numbers("worn")["fr_w_rust"] == .8 and wear.numbers((2, -1, 0, 0, 0, 0))["fr_w_paint"] == 1.0
    order = [sum(wear.READY[k]) for k in ("new", "nearly", "used", "worn")]
    assert order == sorted(order)


def test_every_worn_look_exists():
    assert set(machine_wear.KEYS) <= set(looks.KEYS) and set(machine_wear.SCUFFED) <= set(machine_wear.KEYS)


def shot(ob, how):
    """The middle of a small render of ``ob`` with the wear ``how``."""
    for k, v in wear.numbers(how).items():
        ob[k] = v
    ob.update_tag()
    s = bpy.context.scene
    s.render.filepath = os.path.join(tempfile.mkdtemp(), "a.png")
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(s.render.filepath)
    got = np.array(im.pixels[:]).reshape(im.size[1], im.size[0], 4)[..., :3]
    bpy.data.images.remove(im)
    return got


@pytest.mark.parametrize("key", ["bodywear", "undergrey", "rubber"])
def test_at_0_it_is_brand_new_and_each_number_shows(key):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine, s.cycles.samples, s.cycles.seed, s.render.resolution_x, s.render.resolution_y = "CYCLES", 8, 1, 48, 48
    s.cycles.device = "CPU"
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.rotation_euler = 4.0, (.9, 0, 0)
    s.collection.objects.link(sun)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, .5))
    ob = bpy.context.object
    ob.data.materials.append(B.material(key))
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    s.collection.objects.link(cam)
    cam.location, cam.rotation_euler, s.camera = (0, -2.6, .5), (np.pi / 2, 0, 0), cam
    for k in list(ob.keys()):
        if k.startswith("fr_w_"):
            del ob[k]
    bare = shot(ob, "new")
    ob2 = {n: shot(ob, tuple(float(m == n) for m in wear.NAMES)) for n in ("dirt", "dust")}
    assert np.abs(shot(ob, "new") - bare).max() < 1e-4                  # back at 0 nothing is left
    for n, got in ob2.items():
        assert np.abs(got - bare).mean() > .01, n
    assert np.abs(shot(ob, "worn") - bare).mean() > .01
