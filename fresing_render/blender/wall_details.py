"""1046b. Read existing meshes at placement time. Keep fittings as separate children.
No changes to the picked mesh, its materials, the STEP tree or the building recipe.
"""
from __future__ import annotations

import math
import zlib

import bpy
import numpy as np
from mathutils import Matrix, Vector

from ..core import wall_details as W, weather
from ..core.building_pieces import looks, STEP, WHAT, WHATS
from . import buildings

DETAIL = "fr_wall_detail"
AUTO = "fr_wall_street"


def _frame(origin, normal):
    """Orthonormal, even on a scaled part. Up is the steepest ascent on this face."""
    y = -normal.normalized()
    x = y.cross(Vector((0, 0, 1)))
    if x.length < .02:
        raise ValueError("Pick the upright side of the part")
    x.normalize()
    basis = Matrix((x, y, x.cross(y))).transposed().to_4x4()
    basis.translation = origin
    return basis


def _vertices(ob, frame):
    verts = np.empty((len(ob.data.vertices), 3), np.float32)
    ob.data.vertices.foreach_get("co", verts.ravel())
    transform = np.array(frame.inverted() @ ob.matrix_world)
    return verts @ transform[:3, :3].T + transform[:3, 3]


def _gaps(faces, width, height):
    """Scan horizontal strips between vertex heights. Union coplanar faces including STEP triangles.
    Take both limits of a strip, so a sloping reveal gets the smaller usable width.
    """
    cuts = sorted({round(z, 5) for face in faces for _, z in face})
    if len(cuts) > 512:
        raise ValueError("Pick a simpler flat face with fewer curved edges")
    holes = []
    for lo, hi in zip(cuts, cuts[1:]):
        if hi-lo < 1e-5:
            continue
        spans = []
        for face in faces:
            edges = [(a, b) for a, b in zip(face, face[1:]+face[:1])
                     if min(a[1], b[1]) < (lo+hi)/2 < max(a[1], b[1])]
            for z in (lo, hi):
                ticks = sorted(a[0]+(z-a[1])*(b[0]-a[0])/(b[1]-a[1]) for a, b in edges)
                spans.extend((z, x, u) for x, u in zip(ticks[::2], ticks[1::2]))
        for z in (lo, hi):
            end = 0.
            for _, x, u in sorted(q for q in spans if q[0] == z):
                if x-end > .002:
                    holes.append((end, x, lo, hi))
                end = max(end, u)
            if width-end > .002:
                holes.append((end, width, lo, hi))
    return tuple(dict.fromkeys(holes))


def surface(ob, face=None):
    """World placement, clear wall and load depth. An untagged part needs a face pick."""
    me = ob.data
    labelled = "fr_slots" in ob and buildings.SLOT in me.attributes
    if labelled:
        slots = ob["fr_slots"].split("\n")
        tags = np.empty(len(me.polygons), np.int32)
        me.attributes[buildings.SLOT].data.foreach_get("value", tags)
        slot = "main/0" if face is None else slots[tags[face]//STEP]
        if slot not in slots or tags.size == 0:
            raise ValueError("This building has no front wall here")
        sel = np.flatnonzero(tags == slots.index(slot)*STEP+WHAT["wall"])
        if not len(sel):
            raise ValueError("Pick the wall beside the fitting")
        face = max(sel, key=lambda i: me.polygons[int(i)].area)
    if not labelled and face is None:
        # Explicitly selected plain meshes. Prefer the largest upright polygon.
        axes = ob.matrix_world.to_3x3().inverted_safe().transposed()
        upright = (f for f in me.polygons if abs((axes @ f.normal).normalized().z) < .02)
        pick = max(upright, key=lambda f: f.area, default=None)
        if pick is not None:
            face = pick.index
    if face is None or not 0 <= face < len(me.polygons):
        raise ValueError("Pick a flat wall")
    poly = me.polygons[int(face)]
    normal = ob.matrix_world.to_3x3().inverted_safe().transposed() @ poly.normal
    frame = _frame(ob.matrix_world @ poly.center, normal)
    points = _vertices(ob, frame)
    if labelled:
        counts = np.empty(len(tags), np.int32)
        loops = np.empty(len(me.loops), np.int32)
        me.polygons.foreach_get("loop_total", counts)
        me.loops.foreach_get("vertex_index", loops)
        faces = np.repeat(tags, counts)
        plane = points[loops[faces == tags[face]]]
    else:
        on = abs(points[:, 1]) < .00025
        indices = [list(p.vertices) for p in me.polygons if all(on[j] for j in p.vertices)]
        if not indices:
            raise ValueError("Pick a flat side")
        plane = points[[i for f in indices for i in f]]
    x, _, z = plane.min(0)
    u, _, v = plane.max(0)
    if labelled:
        # The brick starts above the plinth. The building origin is the pavement datum.
        z = min(z, (frame.inverted() @ ob.matrix_world.translation).z)
    frame.translation = frame @ Vector((x, 0, z))
    points -= (x, 0, z)
    present = set()
    if labelled:
        holes = []
        for tag in np.unique(tags):
            where, what = slots[tag//STEP], WHATS[tag % STEP]
            if where == slot or where.startswith(slot+"/"):
                present.add(what)
                if what in ("reveal", "box", "downpipe", "balcony", "canopy", "awning", "porch", "aircon"):
                    p = points[loops[faces == tag]]
                    l, _, low = p.min(0)
                    r, _, high = p.max(0)
                    holes.append((l-.04, r+.04, max(0., low-.07), high+.05))
        # The window furniture may live in the instanced child.
        for child in ob.children:
            if "fr_slots" in child and buildings.SLOT in child.data.attributes:
                for i in range(len(child.data.vertices)):
                    name, what = buildings.place(child, i)
                    if name.startswith(slot+"/"):
                        present.add(what)
        holes = tuple(holes)
    else:
        holes = _gaps([[(points[j, 0], points[j, 2]) for j in f] for f in indices], u-x, v-z)
    return frame, W.Wall(u-x, v-z, holes, frozenset(present)), max(.1, points[:, 1].max())


def wind(scene, ob, m):
    """Stand-in for 1047a. Two displacement fields in quadrature give a travelling ripple.
    The app's keyed weather channels drive them. No playback handlers.
    """
    if not m.free:
        return
    points = np.empty((len(ob.data.vertices), 3), np.float32)
    ob.data.vertices.foreach_get("co", points.ravel())
    travel = {tuple(np.round(np.asarray(k, np.float32), 5)): v for k, v in m.free.items()}
    weights = np.array([travel.get(tuple(p), 0.) for p in np.round(points, 5)])
    if not weights.any():
        return
    ob.shape_key_add(name="Still")
    normal = ob.matrix_world.to_3x3().col[1].normalized()
    x, y, z = points.T
    rate = {"ivy": 5.2, "vine": 5.2, "span": 1.65}.get(ob[DETAIL], 3.2)
    phase = x*3.1+y*2.7-z*2.3
    for i, shape in enumerate((np.sin(phase), np.cos(phase))):
        key = ob.shape_key_add(name=("Ripple", "Flutter")[i], from_mix=False)
        key.slider_min = -1.
        offset = np.stack((.14*shape, .87*shape, .18*shape), axis=1)*weights[:, None]
        key.data.foreach_set("co", (points+offset).astype(np.float32).ravel())
        drv = key.driver_add("value").driver
        for name, channel, fallback in (("speed", "wind", 0.), ("wx", "wind_x", 0.), ("wy", "wind_y", 0.)):
            var = drv.variables.new()
            var.name = name
            target = var.targets[0]
            target.id_type = "SCENE"
            target.id = scene
            target.data_path = f'["{weather.prop(channel)}"]'
            target.use_fallback_value = True
            target.fallback_value = fallback
        strength = f"min(1,speed/9)*(.28+.72*abs(wx*{normal.x:.6f}+wy*{normal.y:.6f}))"
        drv.expression = f"{strength}*{('cos', 'sin')[i]}(frame*{rate:.4f}*{scene.render.fps_base/scene.render.fps:.7f})"


def put(scene, parent, frame, kind, m, automatic=False):
    pack = m.pack()
    pack.looks = [looks.choice(*l) for l in pack.looks]
    name = W.KINDS[kind]
    ob = bpy.data.objects.new(name, buildings.mesh(name, pack))
    ob[DETAIL], ob[AUTO] = kind, automatic
    (parent.users_collection[0] if parent.users_collection else scene.collection).objects.link(ob)
    ob.parent = parent
    ob.matrix_parent_inverse = parent.matrix_world.inverted_safe()
    ob.matrix_world = frame
    wind(scene, ob, m)
    return ob


def place(scene, kind, first, second, month=7, density=.6):
    """The operator and the real-app test use the very same two hits (object, face, location)."""
    parent, index, start = first
    other, _, end = second
    if kind == "tarp":
        poly = parent.data.polygons[index]
        normal = parent.matrix_world.to_3x3().inverted_safe().transposed() @ poly.normal
        normal.z = 0.
        frame = _frame(parent.matrix_world.translation, normal)
        pts = _vertices(parent, frame)
        if other != parent:
            pts = np.concatenate((pts, _vertices(other, frame)))
        frame.translation = frame @ Vector(pts.min(0))
        w, depth, h = np.ptp(pts, axis=0)
        wall = W.Wall(w, h)
    else:
        frame, wall, depth = surface(parent, index)
    inv = frame.inverted()
    a, b = inv @ Vector(start), inv @ Vector(end)
    if kind not in ("span", "washing", "tarp") and (parent != other or abs(b.y) > .015):
        raise ValueError("Pick both points on the same flat wall")
    if kind in ("span", "washing"):
        if b.y > .015:
            raise ValueError("The other hook lies behind this wall")
        if other != parent and abs(b.y) < .015:
            # Shift the two sets of holes to one origin, in either pick order.
            end_frame, end_wall, _ = surface(other, second[1])
            point = end_frame.inverted() @ Vector(end)
            if not end_wall.clear((point.x, point.z), (point.x, point.z), .045):
                raise ValueError("Put the second hook on solid wall")
            if frame.col[0].xyz.dot(end_frame.col[0].xyz) < .999:
                raise ValueError("Put the second hook on the same side of the street")
            delta = inv @ end_frame.translation
            left, base = min(0., delta.x), min(0., delta.z)
            holes = [(l+dx-left, r+dx-left, z+dz-base, t+dz-base)
                     for side, dx, dz in ((wall, 0., 0.), (end_wall, delta.x, delta.z))
                     for l, r, z, t in side.holes]
            frame.translation = frame @ Vector((left, 0, base))
            a.x, b.x = a.x-left, b.x-left
            a.z, b.z = a.z-base, b.z-base
            wall = W.Wall(max(wall.width, delta.x+end_wall.width)-left,
                          max(wall.height, delta.z+end_wall.height)-base, tuple(holes))
    if kind == "tarp":
        a.x, b.x, b.z = 0., wall.width, wall.height
        a.z = max(.085, min(a.z, (inv @ Vector(end)).z))
    across = 0. if abs(b.y) < .015 else b.y
    m = W.draw(wall, kind, (a.x, a.z), (b.x, b.z), depth=depth, month=month, density=density, across=across)
    return put(scene, parent, frame, kind, m)


def street(scene, houses, amount=.45, month=7, eye=None):
    """Replace only this command's children. Evaluate the distance before reading a single face."""
    homes = {ob for ob in houses if ob.type == 'MESH' and not ob.get(DETAIL) and ob.data.polygons}
    before = [ob for ob in scene.objects if ob.get(AUTO) and ob.parent in homes]
    manual = {ob.parent for ob in scene.objects if ob.get(DETAIL) and not ob.get(AUTO)}
    added = []
    for ob in sorted(homes-manual, key=lambda p: p.name):
        if not amount:
            break
        if eye is not None and buildings.level_at(math.dist(eye, ob.matrix_world.translation)) == "block":
            continue
        seed = zlib.crc32(ob.name.encode())
        try:
            frame, wall, _ = surface(ob)
            piece = W.automatic(wall, seed, amount, month)
        except ValueError:
            continue
        if piece:
            added.append(put(scene, ob, frame, *piece, automatic=True))
    for ob in before:
        me = ob.data
        bpy.data.objects.remove(ob, do_unlink=True)
        if not me.users:
            bpy.data.meshes.remove(me)
    return added


def mill_cover(scene):
    """Two front picks on the public test mill, also used by the PC check and tour."""
    from . import build
    ob = next(p for p in build.iter_parts(scene) if p.name.startswith("SPINDLE HOUSING"))
    poly = max((p for p in ob.data.polygons if p.normal.y < -.98), key=lambda p: p.area)
    lo, hi = np.array(ob.bound_box).min(0), np.array(ob.bound_box).max(0)
    hits = [(ob, poly.index, ob.matrix_world @ Vector((x, lo[1], z)))
            for x, z in ((lo[0]+.05, lo[2]+.16), (hi[0]-.05, hi[2]-.07))]
    motor = next(p for p in build.iter_parts(scene) if p.name.startswith("SPINDLE MOTOR"))
    return place(scene, "tarp", hits[0], (motor, 0, motor.matrix_world @ Vector(motor.bound_box[1])))


def _hit(context, event):
    from bpy_extras.view3d_utils import region_2d_to_origin_3d, region_2d_to_vector_3d
    area = context.area
    region = next((r for r in area.regions if r.type == "WINDOW"), None)
    if region is None:
        return None
    xy = event.mouse_x-region.x, event.mouse_y-region.y
    if not (0 <= xy[0] < region.width and 0 <= xy[1] < region.height):
        return None
    view = area.spaces.active.region_3d
    origin = region_2d_to_origin_3d(region, view, xy)
    direction = region_2d_to_vector_3d(region, view, xy)
    ok, p, _, index, obj, _ = context.scene.ray_cast(context.evaluated_depsgraph_get(), origin, direction)
    if not ok or obj.type != "MESH" or obj.get(DETAIL) or not 0 <= index < len(obj.data.polygons):
        return None
    return obj, index, p


class FRESING_OT_wall_pick(bpy.types.Operator):
    """Click both ends in the view. Esc leaves the wall alone"""
    bl_idname = "fresing.wall_pick"
    bl_label = "Pick two points"
    bl_options = {"INTERNAL", "UNDO"}

    kind: bpy.props.StringProperty(options={"HIDDEN"})
    month: bpy.props.IntProperty(options={"HIDDEN"})
    density: bpy.props.FloatProperty(options={"HIDDEN"})

    def invoke(self, context, event):
        from . import ops_maker_terrain, ops_maker_water
        if not context.area or context.area.type != 'VIEW_3D' or self.kind not in W.KINDS:
            return {"CANCELLED"}
        ops_maker_terrain.end_tool()
        if ops_maker_water.running():
            ops_maker_water.end_tool()
        self.first = None
        context.area.header_text_set(W.KINDS[self.kind]+" · Pick the first end · Esc cancels")
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def cancel(self, context):
        if context.area:
            context.area.header_text_set(None)

    def modal(self, context, event):
        from . import compat
        if not context.area or event.type in {"ESC", "RIGHTMOUSE"}:
            self.cancel(context)
            return {"CANCELLED"}
        if event.type in {"MIDDLEMOUSE", "WHEELUPMOUSE", "WHEELDOWNMOUSE", "MOUSEMOVE"}:
            return {"PASS_THROUGH"}
        if event.type != "LEFTMOUSE" or event.value != "PRESS":
            return {"RUNNING_MODAL"}
        hit = _hit(context, event)
        if hit is None:
            self.report({"INFO"}, "Pick a flat side of the building or part")
            return {"RUNNING_MODAL"}
        if self.first is None:
            self.first = hit
            context.area.header_text_set(W.KINDS[self.kind]+" · Pick the other end · Esc cancels")
            return {"RUNNING_MODAL"}
        self.cancel(context)
        try:
            reason = compat.blocked(context.scene)
            if reason:
                raise ValueError(reason)
            place(context.scene, self.kind, self.first, hit, self.month, self.density)
        except (ValueError, ReferenceError) as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        return {"FINISHED"}


class FRESING_OT_wall_detail(bpy.types.Operator):
    """Add a detail with two clicks, or set how many nearby houses get one. Use Undo to take it back"""
    bl_idname = "fresing.wall_detail"
    bl_label = "Wall details"
    bl_options = {"UNDO", "INTERNAL"}
    fr_form = "popup"  # Pick a tool for the current 3D view.

    whole: bpy.props.BoolProperty(name="Whole street", description="Replace automatic pieces on nearby houses. Hand work stays")
    kind: bpy.props.EnumProperty(name="Detail", items=[(k, v, "Place "+v.lower()+" with two clicks") for k, v in W.KINDS.items()],
                                 description="Choose what to put on the wall. Then click two points in the view")
    amount: bpy.props.FloatProperty(name="Amount", subtype='FACTOR', min=0, max=1, default=.45,
                                    description="Share of nearby fronts to dress. Zero removes the automatic pieces")
    density: bpy.props.FloatProperty(name="Thickness", subtype='FACTOR', min=0, max=1, default=.6,
                                     description="Grow more shoots and leaves as you move to the right")
    month: bpy.props.IntProperty(name="Month", min=1, max=12, default=7,
                                 description="Pick a month from January to December. Deciduous climbers lose their leaves in winter")

    def draw(self, context):
        col = self.layout.column()
        col.prop(self, "whole")
        if self.whole:
            col.prop(self, "amount", slider=True)
            col.prop(self, "month")
            col.label(text="Select walls or leave all unselected.")
            col.label(text="Zero clears the automatic details.")
        else:
            col.prop(self, "kind")
            if self.kind in ("ivy", "vine"):
                col.prop(self, "month")
                col.prop(self, "density", slider=True)
                text = "Pick the root position, then the top."
            elif self.kind in ("scaffold", "net", "hoarding"):
                text = "Pick one side, then the top opposite."
            elif self.kind in ("sill", "rust", "leak"):
                text = "Pick below the source, then lower down."
            elif self.kind == "tarp":
                text = "Pick the hem, then the part at the top."
            elif self.kind in ("span", "washing", "awning"):
                text = "Pick the two hooks above head height."
            elif self.kind in ("banner", "poster", "notice", "plate"):
                text = "Pick opposite corners on the wall."
            else:
                text = "Pick the two ends on a flat side."
            col.label(text=text)

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=350, confirm_text="Continue")

    def execute(self, context):
        from . import compat
        from ..core.words import plural
        scene = context.scene
        reason = compat.blocked(scene)
        if reason:
            self.report({"WARNING"}, reason)
            return {"CANCELLED"}
        if not self.whole:
            result = bpy.ops.fresing.wall_pick("INVOKE_DEFAULT", kind=self.kind, month=self.month, density=self.density)
            return {"FINISHED"} if "RUNNING_MODAL" in result else {"CANCELLED"}
        selected = [o for o in context.selected_objects if o.type == "MESH" and o.data.polygons and not o.get(DETAIL)]
        houses = selected or [o for o in scene.objects if "fr_slots" in o]
        if not selected and not self.amount:
            houses += [o.parent for o in scene.objects if o.get(AUTO) and o.parent]
        if not houses:
            self.report({"INFO"}, "Select wall meshes or untick Whole street to draw one detail")
            return {"CANCELLED"}
        eye = scene.camera.matrix_world.translation if scene.camera else None
        added = street(scene, houses, self.amount, self.month, eye)
        self.report({"INFO"}, plural(len(added), "wall detail")+" added")
        return {"FINISHED"}


CLASSES = (FRESING_OT_wall_pick, FRESING_OT_wall_detail)
