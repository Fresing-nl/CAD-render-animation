"""Build the 0806 frame table as a Geometry Nodes instancer. No playback callbacks."""
import bpy
import numpy as np

from ..core import life


def material():
    m = bpy.data.materials.new("Life plumage")
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
    b.inputs["Roughness"].default_value = .83
    b.inputs["Sheen Weight"].default_value = .12
    a = nt.nodes.new("ShaderNodeAttribute")
    a.attribute_name = "col"
    nt.links.new(a.outputs["Color"], b.inputs["Base Color"])
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 95.
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = .24
    bump.inputs["Distance"].default_value = .001
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs[0], b.inputs["Normal"])
    return m


def shapes(name, poses, mat):
    """The pose shapes (points, faces, colours rgb or rgba, rest points or None) in a collection of their own that is never drawn itself."""
    col = bpy.data.collections.new(name)
    for i, (p, f, c) in enumerate(poses):
        me = bpy.data.meshes.new(f"{name} {i:03d}")
        me.from_pydata(np.asarray(p).tolist(), [], f)
        c = np.asarray(c, np.float32)
        if c.shape[1] == 3:
            c = np.c_[c, np.ones(len(c), np.float32)]
        me.attributes.new("col", "FLOAT_COLOR", "POINT").data.foreach_set("color", c.ravel())
        me.shade_smooth()
        me.materials.append(mat)
        ob = bpy.data.objects.new(me.name, me)
        col.objects.link(ob)
    return col


def table(scene, name, col, pos, rot, pose, scale, first):
    """pos, rot (F, N, 3), pose (F, N), scale (N,). ``first`` = the frame of row 0."""
    F, N = pose.shape
    tm = bpy.data.meshes.new(name + " table")
    tm.vertices.add(F * N)
    tm.vertices.foreach_set("co", np.asarray(pos, np.float32).ravel())
    tm.attributes.new("rot", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.asarray(rot, np.float32).ravel())
    tm.attributes.new("pose", "INT", "POINT").data.foreach_set("value", np.asarray(pose, np.int32).ravel())
    to = bpy.data.objects.new(name + " table", tm)
    to["fr_life"] = "table"
    scene.collection.objects.link(to)
    to.hide_render = to.hide_viewport = True
    me = bpy.data.meshes.new(name)
    me.vertices.add(N)
    me.attributes.new("size", "FLOAT", "POINT").data.foreach_set("value", np.asarray(scale, np.float32))
    ob = bpy.data.objects.new(name, me)
    ob["fr_life"] = "display"
    ob.hide_select = True
    scene.collection.objects.link(ob)
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    n, k = ng.nodes.new, ng.links.new
    gi, go = n("NodeGroupInput"), n("NodeGroupOutput")
    t = n("GeometryNodeInputSceneTime")

    def math_(op, a, b=None, c=None):
        m = n("ShaderNodeMath")
        m.operation = op
        for i, v in enumerate((a, b, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                m.inputs[i].default_value = v
            else:
                k(v, m.inputs[i])
        return m.outputs[0]

    row = math_("MINIMUM", math_("MAXIMUM", math_("FLOOR", math_("SUBTRACT", t.outputs["Frame"], first)), 0), F - 1)
    idx = math_("ADD", math_("MULTIPLY", row, N), n("GeometryNodeInputIndex").outputs[0])
    oi = n("GeometryNodeObjectInfo")
    oi.inputs["Object"].default_value = to

    def sample(kind, attr):
        s = n("GeometryNodeSampleIndex")
        s.data_type = kind
        k(oi.outputs["Geometry"], s.inputs["Geometry"])
        k(idx, s.inputs["Index"])
        if attr is None:
            k(n("GeometryNodeInputPosition").outputs[0], s.inputs["Value"])
        else:
            a = n("GeometryNodeInputNamedAttribute")
            a.data_type = kind
            a.inputs["Name"].default_value = attr
            k(a.outputs["Attribute"], s.inputs["Value"])
        return s.outputs["Value"]

    sp = n("GeometryNodeSetPosition")
    k(gi.outputs[0], sp.inputs["Geometry"])
    k(sample("FLOAT_VECTOR", None), sp.inputs["Position"])
    ci = n("GeometryNodeCollectionInfo")
    ci.inputs["Collection"].default_value = col
    ci.inputs["Separate Children"].default_value = True
    ins = n("GeometryNodeInstanceOnPoints")
    k(sp.outputs[0], ins.inputs["Points"])
    k(ci.outputs[0], ins.inputs["Instance"])
    ins.inputs["Pick Instance"].default_value = True
    k(sample("INT", "pose"), ins.inputs["Instance Index"])
    k(sample("FLOAT_VECTOR", "rot"), ins.inputs["Rotation"])
    sz = n("GeometryNodeInputNamedAttribute")
    sz.data_type = "FLOAT"
    sz.inputs["Name"].default_value = "size"
    k(sz.outputs["Attribute"], ins.inputs["Scale"])
    k(ins.outputs[0], go.inputs[0])
    m = ob.modifiers.new("Life", "NODES")
    m.node_group = ng
    return ob



def draw(scene, batches):
    from ..core.life_fish import MarineKind
    from ..core.life_marine import sand_batch
    from .life_mackerel import finish
    for batch in batches:
        kind, tracks = batch.kind, batch.tracks
        name = "Life " + kind.label + (" far" if batch.far else "")
        numbers, index = np.unique(np.stack([t.pose for t in tracks], 1), return_inverse=True)
        poses = (kind.shape(int(n), batch.far) for n in numbers)
        mat = material()
        if isinstance(kind, MarineKind):
            finish(mat, kind.id)
        col = shapes(name, poses, mat)
        table(scene, name, col, np.stack([t.xyz for t in tracks], 1),
              np.stack([t.rot for t in tracks], 1), index.reshape(-1, len(tracks)),
              [t.scale for t in tracks], scene.frame_start)
        if kind.id == "plaice":
            clouds = sand_batch(batch)
            if clouds.tracks:
                draw(scene, [clouds])


def remove(scene):
    """Release our own generated data only. Another scene can still own a copy."""
    from .life_mackerel import unbend
    unbend(scene)
    for ob in sorted(scene.collection.objects, key=lambda o: o.get("fr_life") == "table"):
        if not ob.get("fr_life"):
            continue
        scene.collection.objects.unlink(ob)
        if ob.users:
            continue
        mesh = ob.data
        groups = [m.node_group for m in ob.modifiers if m.type == 'NODES' and m.node_group]
        bpy.data.objects.remove(ob)
        if not mesh.users:
            bpy.data.meshes.remove(mesh)
        for group in groups:
            if group.users:
                continue
            cols = [n.inputs["Collection"].default_value for n in group.nodes if n.type == 'COLLECTION_INFO']
            bpy.data.node_groups.remove(group)
            for col in cols:
                if col is None or col.users:
                    continue
                objects = list(col.objects)
                bpy.data.collections.remove(col)
                for shape in objects:
                    if shape.users:
                        continue
                    data = shape.data
                    bpy.data.objects.remove(shape)
                    if not data.users:
                        mats = list(data.materials)
                        bpy.data.meshes.remove(data)
                        for mat in mats:
                            if mat and not mat.users:
                                bpy.data.materials.remove(mat)


def client(scene, locked):
    for ob in scene.collection.objects:
        if ob.get("fr_life") == "display":
            ob.hide_viewport = ob.hide_render = locked


def _bounds(ob):
    from mathutils import Vector
    pts = np.array([ob.matrix_world @ Vector(c) for c in ob.bound_box])
    return np.array([pts.min(0), pts.max(0)])


def _moving(ob):
    from .floor_ways import _moves
    if ob.modifiers or getattr(ob.data, "shape_keys", None) or ob.data.animation_data:
        return True
    while ob:
        if _moves(ob):
            return True
        ob = ob.parent
    return False


def _sites(world, ob, bounds, support):
    """Downward rays on long edges and centre lines. Reject slopes and unsupported steps."""
    from mathutils import Vector
    lo, hi = bounds
    span = hi-lo
    axis = int(span[1] > span[0])
    if span[axis] < .095 or span[1-axis] < .028:
        return
    inv = ob.matrix_world.inverted_safe()
    normal = inv.to_3x3().transposed()
    down = inv.to_3x3() @ Vector((0, 0, -1))

    def top(xy):
        start = Vector((*xy, hi[2]+1))
        ok, p, n, _ = ob.ray_cast(inv @ start, down)
        if ok and (normal @ n).normalized().z > .995:
            return np.array(ob.matrix_world @ p)
        return None

    mid = (lo[:2]+hi[:2])*.5
    lines = [mid[1-axis]]
    if span[1-axis] > 1:
        lines += [lo[1-axis]+.17, hi[1-axis]-.17]
    candidates = []
    for line in lines:
        for x in np.linspace(-.43, .43, max(3, min(22, int(span[axis]/1.8)))):
            xy = mid.copy()
            xy[axis] += span[axis]*x
            xy[1-axis] = line
            candidates.append((xy, axis*np.pi/2, span[1-axis] < .14))
    if support is None:
        # A quay or a ship is a few merged meshes. Aim at the actual faces
        # of its posts, roofs and rails, not just at the tallest mast.
        from mathutils.bvhtree import BVHTree
        verts = [ob.matrix_world @ v.co for v in ob.data.vertices]
        faces = [tuple(f.vertices) for f in ob.data.polygons]
        if not faces:
            return
        tree = BVHTree.FromPolygons(verts, faces)
        def free(track, radius):
            for centre in track.xyz:
                q, normal, _, gap = tree.find_nearest(Vector(centre), radius)
                if q is None:
                    continue
                # The ground beneath a perched bird may meet its soles.
                if track.support is None or gap < .075 or normal.z < .98 or centre[2] <= q.z:
                    return False
            return True
        world.extra.setdefault("clearance", []).append(free)
        support = -1
        flats = [f for f in ob.data.polygons if f.area > .004 and (normal @ f.normal).normalized().z > .985]
        flats.sort(key=lambda f: f.area, reverse=True)
        for f in flats[:500]:
            pts = [verts[i] for i in f.vertices]
            d = max((b-a for a,b in zip(pts, pts[1:] + pts[:1])), key=lambda v: v.length)
            candidates.append((np.array(ob.matrix_world @ f.center)[:2], np.arctan2(d.y, d.x),
                               f.area < .14*d.length))
    added = 0
    for xy, heading, narrow in candidates:
        if added >= 36:
            break
        p = top(xy)
        if p is None or (support >= 0 and p[2] < hi[2] - .015):
            continue
        if any(life.distance(p-q[0]) <= 1.65 for q in world.perches):
            continue
        if narrow:
            heading += np.pi/2    # face across the rail so both feet rest on it
        along = np.array([np.cos(heading), np.sin(heading)])
        if np.dot(along, world.wind) > 0:
            along *= -1
            heading += np.pi
        across = np.array([-along[1], along[0]])
        def supported(d):
            for off in (-.045, 0., .045):
                q = top(xy+d*along+off*across)
                if q is None or abs(q[2]-p[2]) > .004:
                    return False
            return True
        if not supported(0):
            continue
        room = 0.
        if not narrow:
            for d in np.arange(.05, .91, .05):
                if not supported(d):
                    break
                room = d
        world.perches.append((p, heading, room, support))
        added += 1


def _weather(scene, world):
    from ..core import weather as air
    from . import floaters, weather
    s = scene.fresing
    world.sea = s.background in {"SEA", "DECK"}
    world.extra.update(coast=s.background == "QUAY", outdoors=s.background in air.OUTDOOR)
    water = floaters.sea_object()
    if water is not None:
        x0, y0, z = water.matrix_world.translation
        drawn = floaters._drawn(scene)
        t0 = floaters.seconds(scene, scene.frame_start)
        world.water = lambda x, y, t: z + drawn.height(x-x0, y-y0, t+t0)
        world.wind = floaters._wind(scene)
    elif s.weather.enabled:
        state = weather.state(scene)
        world.wind = tuple(v * air.bft_to_ms(state.wind) for v in air.wind_vector(state))


def _read(scene, world):
    """Read the evaluated motion after the last keys, including deforming cables and rigging."""
    from . import build, surroundings as env
    scene.frame_set(scene.frame_start)
    _weather(scene, world)
    dg = bpy.context.evaluated_depsgraph_get()
    static, moving, model = [], [], []
    vessel = None
    for ob in scene.objects:
        if ob.type not in {"MESH", "CURVE"} or ob.get("fr_life") or ob.get("fr_uw_role"):
            continue
        if ob.hide_render and not ob.animation_data:
            continue
        role = ob.get(env.TAG)
        if role and role not in {"floor", "structure", "contents"}:
            continue
        subject = ob.get(build.PROP_KIND) == "part" or any(k in ob for k in (
            "fr_rigging", "fr_load_box", "fr_lifting", "fr_cable_part", "fr_vehicle", "fr_vehicle_part"))
        if not role and not subject and not ob.get(env.PROP_TAG):
            # Also respect untagged geometry added in Blender.
            subject = True
        bounds = _bounds(ob.evaluated_get(dg))
        if subject:
            model.append(bounds)
        if role == "structure" and world.sea:
            vessel = ob
        if role and ob.type == "MESH" and not _moving(ob):
            _sites(world, ob, bounds, None)
        elif _moving(ob):
            moving.append((ob, subject, np.empty((world.frames, 2, 3))))
        else:
            static.append((ob, subject, bounds))
    if model:
        boxes = np.array(model)
        lo, hi = boxes[:, 0].min(0), boxes[:, 1].max(0)
        world.centre, world.extent = tuple((hi+lo)/2), tuple(hi-lo)
    elif vessel:
        lo, hi = _bounds(vessel)
        world.centre, world.extent = tuple((hi+lo)/2), tuple(hi-lo)

    # Keep supports separate. Group the remaining static model in spatial
    # runs for the broad phase so an 11,000-part import doesn't cost 11,000 tests per bird.
    static.sort(key=lambda row: -max((row[2][1]-row[2][0])[:2]))
    # All STEP meshes can be candidates. Sample across the size range,
    # including small fittings even on a large import.
    if len(static) > 48:
        ranked = np.linspace(0, len(static)-1, 48, dtype=int)
        chosen = set(ranked)
        others = [row for i, row in enumerate(static) if i not in chosen]
        static = [static[i] for i in ranked] + others
    rest = []
    limit = len(world.perches) + 120
    for ob, subject, bounds in static:
        before = len(world.perches)
        if ob.type == "MESH" and before < limit and not ob.get(env.PROP_TAG):
            _sites(world, ob, bounds, len(world.boxes))
        if before < len(world.perches):
            world.boxes.append(life.Box(*bounds, subject))
        else:
            rest.append((ob, subject, bounds))
    rest.sort(key=lambda row: tuple(row[2][0]))
    for i in range(0, len(rest), 64):
        group = rest[i:i+64]
        boxes = np.array([r[2] for r in group])
        world.boxes.append(life.Box(boxes[:, 0].min(0), boxes[:, 1].max(0), any(r[1] for r in group)))
    eyes, targets, ship = [], [], []
    if moving or scene.camera or vessel:
        from mathutils import Vector
        for i in range(world.frames):
            scene.frame_set(scene.frame_start+i)
            for ob, _, boxes in moving:
                boxes[i] = _bounds(ob.evaluated_get(dg))
            if vessel:
                ship.append(tuple(vessel.matrix_world.translation))
            if scene.camera:
                m = scene.camera.evaluated_get(dg).matrix_world
                eyes.append(tuple(m.translation))
                depth = (m.translation - Vector(world.centre)).length
                targets.append(tuple(m.translation - m.col[2].xyz.normalized()*depth))
    if len(eyes) == world.frames:
        world.eye, world.target = np.array(eyes), np.array(targets)
    if ship:
        world.extra["ship"] = np.asarray(ship) - ship[0]
    for ob, subject, bounds in moving:
        world.boxes.append(life.Box(bounds[:, 0], bounds[:, 1], subject))


def read(scene):
    from importlib import import_module
    from importlib.util import find_spec
    world = life.World(scene.frame_end - scene.frame_start + 1, scene.render.fps / scene.render.fps_base)
    frame, sub = scene.frame_current, scene.frame_subframe
    try:
        _read(scene, world)
        for key in life.kinds():
            name = __package__ + ".life_" + key
            if find_spec(name):
                import_module(name).prepare(scene, world)
    finally:
        scene.frame_set(frame, subframe=sub)
    return world


def rebuild(scene):
    from . import clash, workspaces
    s = scene.fresing
    world = read(scene)
    batches = life.plan(world, s.life_amount, s.life_seed, s.life_omit.split())
    remove(scene)
    draw(scene, batches)
    from .life_mackerel import bend
    visible = {b.kind.id for b in batches}
    if "weed" not in s.life_omit.split() and bend(scene, world):
        visible.add("weed")
    for ob in scene.collection.objects:
        if ob.get("fr_life"):
            clash.leave_out(ob)
    client(scene, workspaces.locked(scene))
    s.life_kinds = " ".join(sorted(visible))
    return sum(len(b.tracks) for b in batches) or int(bool(visible))


def after_build(scene):
    if not scene.fresing.life_on:
        return []
    if not rebuild(scene):
        return ["Life found no clear paths in this scene"]
    return []
