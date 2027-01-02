"""One shared farm reader. No Blender data is written while looking for fields."""
import re

import bpy
import numpy as np

from ..core import life_farm
from ..core.life import World
from . import build, life, maker_terrain


class _AboveGround:
    """Let the Life reader group the model without merging a whole meadow into a machine box."""
    def __init__(self, scene, fences):
        from . import ground_pieces, maker_extras, maker_roads, maker_scatter, maker_water, place_far
        self.scene = scene
        terrain = (maker_terrain.TAG, maker_roads.TAG, maker_water.TAG, maker_scatter.TAG,
                   ground_pieces.TAG, place_far.TAG)
        self.objects = [ob for ob in scene.objects if not any(k in ob for k in terrain)
                        and ob.get(maker_extras.TAG) not in fences]

    def __getattr__(self, name):
        return getattr(self.scene, name)


def prepare(scene, world):
    t = maker_terrain.current(scene)
    if t is None:
        return
    plots = list(life_farm.fields(t))
    named = re.compile(r"^(?:plough|plow)(?:[ :._-]|$)", re.I)
    plough = next((ob for ob in scene.objects if ob.type == "MESH"
                   and (named.match(ob.name) or named.match(ob.get(build.PROP_NAME) or ""))
                   and not ob.hide_render and life._moving(ob)), None)
    if not plots and plough is None:
        return
    # The first pass has already grouped terrain tiles with arbitrary parts. Never drop
    # grouped boxes by size or by proximity. Re-read only with stamped surfaces excluded.
    fences = {s.id for s in t.stamps if isinstance(s, life_farm.Fence)}
    above = World(world.frames, world.fps)
    life._read(_AboveGround(scene, fences), above)
    world.centre, world.extent = above.centre, above.extent
    world.eye, world.target, world.boxes, world.perches = above.eye, above.target, above.boxes, above.perches
    world.extra["clearance"] = above.extra.get("clearance", [])
    if plots:
        world.extra["pasture"] = (t, plots)
        marker = scene.objects.get("Farm dog")
        if marker is not None and marker.type == "EMPTY" and not marker.hide_render:
            scene.frame_set(scene.frame_start)
            m = marker.matrix_world
            world.extra["dog"] = (np.array(m.translation.xy), m.to_euler().z)
    if plough is not None:
        dg = bpy.context.evaluated_depsgraph_get()
        centres = []
        for f in range(world.frames):
            scene.frame_set(scene.frame_start+f)
            centres.append(life._bounds(plough.evaluated_get(dg)).mean(0)[:2])
        world.extra["furrow"] = t, np.asarray(centres)
        world.extra["left_out"] = scene.fresing.life_omit.split()
