"""1034a - cloth and hide that is really laid, sewn, filled and pressed: Blender's cloth solver, driven from a script.

``run`` takes a Geo (mm) and gives it back as it lies after ``frames`` steps. The same input gives the same result.
"""
import bpy
import numpy as np

import kit as K


def solid(geo, thick=2., friction=8., name="hard", outer=2.):
    """Something the cloth lies on or is pushed by (mm)."""
    ob = K.add(name, geo, None, smooth=0, parent=None)
    ob.parent = None
    ob.modifiers.new("Collision", "COLLISION")
    c = ob.collision
    c.thickness_outer, c.thickness_inner, c.cloth_friction, c.damping = outer * .001, thick * .001, friction, .3
    return ob


def run(geo, frames=60, pins=None, stiff=15., shear=8., bend=.5, mass=.3, pressure=0., gravity=1., shrink=0., shrink_group=None, sew=None, sew_force=0.,
        hard=(), self_=False, self_gap=2., gap=2., quality=8, damping=5., air=1., tension_damp=5., goal=None, goal_by=26, keep=False):
    """pins: weight per point (0..1) or a mask. shrink: < 0 = more cloth than its place (it buckles), > 0 = gathered; one number, or per
    point with shrink_group. sew: pairs of points drawn together. pressure and
    gravity: one number, or [(frame, value) ...] (keyed: a value written while it runs starts the solver anew). goal: mm places of all points; the pinned ones
    glide there in ``goal_by`` frames (keyed on a shape key: writing the mesh at every frame would start the solver anew)."""
    sc = bpy.context.scene
    sc.gravity = (0, 0, -9.81)
    ob = K.add("cloth", geo, None, smooth=0)
    ob.parent = None
    me = ob.data
    if sew is not None and len(sew):
        n = len(me.edges)
        me.edges.add(len(sew))
        for i, (a, b) in enumerate(sew):
            me.edges[n + i].vertices = (int(a), int(b))
        me.update()
    if pins is not None:
        w = np.asarray(pins, float)
        g = ob.vertex_groups.new(name="pin")
        for i in np.flatnonzero(w > 0):
            g.add([int(i)], float(w[i]), "REPLACE")
    if goal is not None:
        ob.shape_key_add(name="base")
        key = ob.shape_key_add(name="to")
        key.data.foreach_set("co", (np.asarray(goal, float) * .001).ravel())
        for f, k in ((1, 0.), (goal_by, 1.)):
            key.value = k
            key.keyframe_insert("value", frame=f)
    m = ob.modifiers.new("Cloth", "CLOTH")
    s, c = m.settings, m.collision_settings
    s.quality, s.mass, s.air_damping = quality, mass, air
    s.tension_stiffness = s.compression_stiffness = stiff
    s.shear_stiffness, s.bending_stiffness = shear, bend
    s.tension_damping = s.compression_damping = s.shear_damping = tension_damp
    s.bending_damping = damping * .1
    s.effector_weights.gravity = gravity if np.isscalar(gravity) else gravity[0][1]
    if not np.isscalar(gravity):
        for f, k in gravity:
            s.effector_weights.gravity = k
            s.effector_weights.keyframe_insert("gravity", frame=f)
    if pins is not None:
        s.vertex_group_mass, s.pin_stiffness = "pin", 1.
    if shrink_group is not None:
        g = ob.vertex_groups.new(name="shrink")
        w = np.asarray(shrink_group, float)
        for i in np.flatnonzero(w > 0):
            g.add([int(i)], float(min(1, w[i])), "REPLACE")
        s.vertex_group_shrink = "shrink"
        lo, hi = shrink
        s.shrink_min, s.shrink_max = lo, hi
    elif shrink:
        s.shrink_min = s.shrink_max = shrink
    if pressure:
        s.use_pressure = True
        for f, k in ((1, pressure),) if np.isscalar(pressure) else pressure:
            s.uniform_pressure_force = k
            if not np.isscalar(pressure):
                s.keyframe_insert("uniform_pressure_force", frame=f)
        s.use_pressure_volume = False
    if sew is not None:
        s.use_sewing_springs, s.sewing_force_max = True, sew_force
    c.use_collision, c.collision_quality, c.distance_min = bool(hard), 4, gap * .001
    c.use_self_collision, c.self_distance_min, c.self_friction = self_, self_gap * .001, 5.
    m.point_cache.frame_start, m.point_cache.frame_end = 1, frames + 1
    sc.frame_start, sc.frame_end = 1, frames + 1
    for f in range(1, frames + 1):
        sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    me2 = ob.evaluated_get(dg).to_mesh()
    v = np.empty(len(me2.vertices) * 3)
    me2.vertices.foreach_get("co", v)
    v = v.reshape(-1, 3) * 1000
    ob.evaluated_get(dg).to_mesh_clear()
    bpy.data.objects.remove(ob)
    if not keep:
        for h in hard:
            bpy.data.objects.remove(h)
    sc.frame_set(1)
    if not np.isfinite(v).all():
        raise RuntimeError("the cloth flew apart")
    return K.Geo(v, geo.f, geo.r)
