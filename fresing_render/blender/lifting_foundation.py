"""0858h · Draw a sample foundation lift and put its lead motion on the animation list."""

import json
import math

import bpy
import numpy as np
from mathutils import Matrix

from ..core import lifting_foundation as F

# Linear reflectances for the model. Dimensions and finish are illustrative.
FINISH = {
    "Ochre": ((.83, .345, .013), .22, .34),
    "Frame": ((.043, .086, .12), .54, .38),
    "Shell": ((.215, .265, .292), .66, .48),
    "Ivory": ((.9, .88, .75), .25, .34),
    "Rubber": ((.016, .019, .025), .02, .72),
    "Turned steel": ((.57, .63, .67), .87, .24),
    "Primer": ((.63, .096, .022), .28, .38),
}


def _finish(label):
    name = "Foundation · " + label
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    colour, metal, rough = FINISH[label]
    mat.diffuse_color = (*colour, 1)
    mat.metallic, mat.roughness = metal, rough
    nodes = mat.node_tree.nodes
    surface = nodes.get("Principled BSDF")
    surface.inputs["Base Color"].default_value = mat.diffuse_color
    surface.inputs["Metallic"].default_value = metal
    surface.inputs["Roughness"].default_value = rough
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 40 if label == "Shell" else 360
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = .24
    bump.inputs["Distance"].default_value = .00035
    link = mat.node_tree.links.new
    link(nodes.new("ShaderNodeTexCoord").outputs["Object"], noise.inputs["Vector"])
    link(noise.outputs["Fac"], bump.inputs["Height"])
    link(bump.outputs["Normal"], surface.inputs["Normal"])
    return mat


def _mesh(name, parts):
    mesh = bpy.data.meshes.new(name)
    labels = list(dict.fromkeys(p.mat for p in parts))
    for label in labels:
        mesh.materials.append(_finish(label))
    offset = np.cumsum([0]+[len(p.V) for p in parts])
    verts = np.vstack([p.V for p in parts])
    triangles = np.vstack([p.T+i for p, i in zip(parts, offset)])
    mesh.from_pydata(verts.tolist(), [], triangles.tolist())
    mesh.polygons.foreach_set("material_index", np.repeat([labels.index(p.mat) for p in parts],
                                                           [len(p.T) for p in parts]).astype(np.int32))
    mesh.polygons.foreach_set("use_smooth", np.ones(len(triangles), dtype=bool))
    mesh.normals_split_custom_set_from_vertices(np.vstack([p.N for p in parts]).tolist())
    mesh.update()
    return mesh


def draw(scene, groups, root, slider):
    """Native F-curve tables, including the open gates and the roller spin. No frame handler."""
    from . import joints
    objects = {}
    xs = np.linspace(0, 1, 401)
    for name, g in groups.items():
        ob = bpy.data.objects.new("Foundation · "+name, _mesh(name, g.parts))
        scene.collection.objects.link(ob)
        objects[name] = ob
        ob.parent = objects[g.parent] if g.parent else root
        ob.location, ob.rotation_euler.z = g.at, g.yaw
        for key, fun in g.drive.items():
            path = "rotation_euler" if key.isupper() else "location"
            index = "xyz".index(key.lower())
            vals = np.array([fun(t*100) for t in xs])
            if np.ptp(vals) < 1e-10:
                getattr(ob, path)[index] = vals[0]
                continue
            fc = ob.driver_add(path, index)
            joints._table_driver(fc, slider, joints.Map(xs=xs, ys=vals), joints.BIAS)
    return objects


def job(load):
    if load is None or not load.get("fr_foundation"):
        return None
    data = json.loads(load["fr_foundation"])
    return F.Move(F.Pile(**data["pile"]), F.tool(data["kind"], data["size"]), data["depth"], data["reach"])


def load_numbers(move):
    if move.tp:
        return F.tp_weight(move.pile)
    mass, z = move.pile.weight()
    return mass, (0., 0., z)


def gear_list(move):
    from ..core import lifting_gear_list as GL
    tools = F.kit(move.pile, move.gear)
    items = [GL.Item(g.kind, g.name+" (sample)", g.capacity if g.eye else None,
                     count=8 if g.kind == "guide" else 1, mass=g.mass*(8 if g.kind == "guide" else 1)) for g in tools]
    return GL.Gear("Foundation tools (sample)", items, problem="Deck equipment excluded from hook mass. Ratings not checked.",
                   mass=move.gear.mass)


def report(scene, load):
    from . import lifting, lifting_deck, swing
    data = json.loads(load["fr_foundation"])
    move = job(load)
    ob = load.carrier
    if ob is None:
        return "Load missing. Foundation reactions not checked."
    offset = 2.7*move.pile.top if move.tp else move.pile.length
    expected = Matrix.Translation((0., 0., offset))
    if (ob.parent is None or ob.parent.matrix_basis[2][2] < .99999
            or not any(np.allclose(child.matrix_local, expected, atol=1e-5) for child in ob.children)
            or not np.allclose(ob.matrix_local.to_3x3(), Matrix.Rotation(ob.rotation_euler.y, 3, "Y"), atol=1e-5)):
        return "Check the tool position and orientation. Reactions not checked."
    kg, cog = load_numbers(move)
    if (abs(kg-load.mass_t*1000) > max(.01, kg*1e-5) or lifting.cog_by_hand(load)
            or not np.allclose(load.cog_local, cog, atol=1e-4)
            or not np.allclose(ob.matrix_world.to_scale(), (1, 1, 1), atol=1e-5)):
        return "The load has changed. Make the foundation move again. Reactions not checked."
    cranes = [lifting.crane_named(scene, n) for n in data["cranes"]]
    if any(c is None or c.root is None for c in cranes):
        return "A crane is gone. Make the foundation move again. Reactions not checked."
    if any(swing.swings(scene, c) or c.sea_mode != "OFF" for c in cranes):
        return "Set Load swings to None and Winch at sea to Off. Reactions not checked."
    afloat = any(lifting_deck.on(scene, c).key != lifting_deck.GROUND for c in cranes)
    angle = 90-math.degrees(ob.rotation_euler.y)
    if not -.0001 <= angle <= 90.0001:
        return "Pile outside the upending range. Reactions not checked."
    angle = min(90., max(0., angle))
    return F.sheet(move.pile, move.gear, angle, tandem=len(cranes) == 2, afloat=afloat) + (
        f"\nSeabed {move.depth:g} m below the working plane · ring {move.reach:g} m outboard."
        "\nPlumb ropes in the deck frame. Motion relative to the seabed not checked.")


def _paths(scene, move, cranes, origin):
    """Solve before changing the project. Two parallel hoists share the centred crosshead."""
    from ..core import lead_motions as LM, lifting_multi as MM
    from types import SimpleNamespace
    from ..core import lifting_multi_sea as sea
    from . import lifting, lifting_multi as ML, lifting_multi_sea as afloat, swing
    if not cranes:
        return []
    if any(swing.swings(scene, c) for c in cranes):
        raise ValueError("Set Load swings to None in Equipment for a plumb hook.")
    sides = afloat.sides(scene, SimpleNamespace(cranes=[SimpleNamespace(crane=c.name) for c in cranes]))
    if len(sides) != len(cranes):
        raise ValueError("Choose cranes with a hoist rope.")
    if why := sea.agree(sides):
        raise ValueError(why)
    if sea.apart(sides):
        raise ValueError("Choose cranes on the same deck or both on land for this move.")
    if any(c.sea_mode != "OFF" for c in cranes):
        raise ValueError("Set the winches to Off for this deck-relative move.")
    rows = []
    slide = move.slide
    points = [0.] if len(cranes) == 1 else [-.6*move.pile.top, .6*move.pile.top]
    fractions, why = MM.plumb_shares(1., (0, 0), [(0, y) for y in points])
    if why:
        raise ValueError(why)
    for crane, y, share in zip(cranes, points, fractions):
        lifting.check_joints(scene, crane)
        model = MM.Crane(crane.name, lifting.item_at(lifting.path_of(crane)).data, lifting.charts_of(crane),
                         world=np.array(lifting._rest_matrix(crane.root)), start=lifting.values(scene, crane))
        percentages = np.linspace(0., 100., 401)
        offset = (0, y, .34*move.pile.top if y else 0)
        targets = [np.array(origin @ Matrix.Translation(np.array(move.hook(pct, slide))+offset))[:3, 3]
                   for pct in percentages]
        path = F.hook_path(model, targets, share*(load_numbers(move)[0]+move.gear.mass))
        for key, values in path.items():
            name, factor = ML._to_app(scene, crane.name, key, 1.)
            for i, (a, b) in enumerate(zip(values, values[1:])):
                if i == 0 or a != b:
                    rows.append(LM.Row(name, float(a*factor), float(b*factor), percentages[i], percentages[i+1], "LINEAR"))
    return rows


def create(scene, move, cranes=(), at=(0, 0, 0), heading=0., anim=None, landed=None):
    """Create one lift, a named lead motion with stops, and a 15 second step."""
    from ..core import lead_motions as LM
    from ..lifting_model import foundation as model
    from . import animation, build, compat, joints, lead_motions, lifting
    if why := compat.blocked(scene):
        raise ValueError(why)
    if len(cranes) > 2 or any(c is None or c.root is None for c in cranes):
        raise ValueError("Choose one or two placed cranes.")
    if len(cranes) == 2 and cranes[0] == cranes[1]:
        raise ValueError("Choose two different cranes.")
    origin = Matrix.Translation(at) @ Matrix.Rotation(heading, 4, "Z")
    rows = _paths(scene, move, cranes, origin)
    if landed is not None:
        # A fresh Bake clears the preceding animation. Explicitly hold the pile at its last stop.
        travel = next((j.name for j in scene.fresing.joints if j.frame and j.frame.parent == landed.parent), None)
        if not travel or not move.tp:
            raise ValueError("The landed pile needs its original travel joint.")
        rows.append(LM.Row(travel, 1., 1., easing="LINEAR"))
    groups = model.build(move)
    if len(cranes) == 2:
        model.crosshead(groups, move)
    name = "Set transition piece" if move.tp else "Upend pile"
    root = bpy.data.objects.new(name, None)
    root.empty_display_size = .08
    scene.collection.objects.link(root)
    if cranes:
        follow = root.constraints.new("CHILD_OF")
        follow.target = cranes[0].root
        follow.inverse_matrix = lifting._rest_matrix(follow.target).inverted()
    root.matrix_basis = origin
    with joints._batch(scene, objs=[root]):
        j = joints.create(scene, "SLIDE", [], None, None, name=name+" · travel", base=root, stack=False,
                          allow_empty=True, frame_world=origin)
        joints.set_limits(j, 0., 1.)
        objects = draw(scene, groups, root, j.motion)
    body = objects["Load"]
    if landed is not None:
        _exchange(landed, body, move)
    body[build.PROP_KIND] = "part"
    body[build.PROP_NAME] = "Transition piece" if move.tp else "Monopile"
    load = lifting.new_load(scene, [body])
    load["fr_foundation"] = json.dumps(dict(pile=vars(move.pile), kind=move.gear.kind, size=move.gear.size,
                                             depth=move.depth, reach=move.reach, cranes=[c.name for c in cranes]))
    load["mass_t"] = load_numbers(move)[0]/1000
    lifting.refresh_load(scene, load)
    rows.append(LM.Row(j.name, 0., 1., 0., 100., "LINEAR"))
    lm = lead_motions.add(scene, name, rows, seconds=15., description="Sample foundation lift in the deck frame")
    stages = ([("Centre eye", 12), ("Over pile", 57), ("Landed", 100)] if move.tp else
              [("Grip", 5), ("Upright", 44), ("Free", 53), ("Over ring", 68), ("Shut", 75), ("Seabed", 100)])
    lead_motions.set_stops(lm, [LM.Stop("Start", 0)]+[LM.Stop(n, v) for n, v in stages])
    lead_motions.apply(scene, lm, 0.)
    if anim is None:
        s = scene.fresing
        title = animation.unique_name(scene, lm.name)
        anim = s.animations.add()
        anim.name, anim.tail = title, 0.
        s.animations_index = len(s.animations)-1
    step = lead_motions.add_step(scene, anim, lm, use_from=False, label=name)
    step.easing = "LINEAR"
    bpy.context.view_layer.update()
    return lm, objects


def _landed(load, move):
    body = load.carrier
    return (body is not None and body.parent is not None
            and np.allclose(body.location, move.pose(100)[:3], atol=1e-4)
            and abs(body.rotation_euler.y) < 1e-5)


def _exchange(pile, piece, move):
    """Change tools at touchdown. Scrubbing back restores the upending head."""
    from . import joints
    if not piece.parent.constraints:
        for old in pile.parent.constraints:
            if old.type == "CHILD_OF":
                follow = piece.parent.constraints.new("CHILD_OF")
                follow.target, follow.inverse_matrix = old.target, old.inverse_matrix
    # The equaliser is plumb in the deck frame and has a separate parent.
    gear = [ob for ob in pile.children_recursive if ob.type == "MESH" and ob.name.startswith("Foundation · ")]
    for child in pile.parent.children:
        if child.name.startswith("Foundation · Equaliser"):
            gear.extend([child, *child.children_recursive])
    next_lift = [ob for ob in piece.parent.children_recursive if ob.type == "MESH"]
    for objects, comparison in ((gear, "<"), (next_lift, ">=")):
        for ob in objects:
            for prop in ("hide_render", "hide_viewport"):
                joints._scripted(ob.driver_add(prop), pile, f"a {comparison} {-move.depth+.00001}", paths=("location[2]",))
    bpy.context.view_layer.update()


def panel(layout, context):
    from . import lifting
    from .ui import big, wrap
    big(layout, "fresing.foundation", "Foundation tools…", icon="CON_KINEMATIC")
    load = lifting.active_load(context.scene)
    if load is not None and load.get("fr_foundation"):
        box = layout.box()
        box.label(text=load.name+" · sample")
        for line in report(context.scene, load).splitlines():
            if line.startswith(("C9", "Hook ", "Slide", "OVER")) or "Reactions not checked" in line:
                wrap(box, context, line)
        box.operator("fresing.foundation_sheet", icon="TEXT")


class FRESING_OT_foundation_sheet(bpy.types.Operator):
    """Shows the gear, weights and reactions at this angle. Grey items need separate checks"""

    bl_idname = "fresing.foundation_sheet"
    bl_label = "Foundation sheet"
    fr_form = "window"

    @classmethod
    def poll(cls, context):
        from . import lifting
        return (context.scene is not None and lifting.understood()
                and job(lifting.active_load(context.scene)) is not None)

    def draw(self, context):
        from . import lifting
        load = lifting.active_load(context.scene)
        if load is not None and load.get("fr_foundation"):
            for line in report(context.scene, load).splitlines():
                row = self.layout.row()
                row.active = "not checked" not in line.lower()
                row.alert = line.startswith("OVER")
                row.label(text=line)

    def invoke(self, context, event):
        from . import form_window
        return form_window.open(self, context, width=830, height=610, confirm=None)

    def execute(self, context):
        return {"FINISHED"}


class FRESING_OT_foundation(bpy.types.Operator):
    """Adds a foundation at the 3D cursor. Play its lead motion or build the new 15 second animation"""

    bl_idname = "fresing.foundation"
    bl_label = "Foundation tools"
    bl_options = {"UNDO", "INTERNAL"}
    fr_form = "window"

    @classmethod
    def poll(cls, context):
        from . import lifting
        return context.scene is not None and lifting.understood()

    kind: bpy.props.EnumProperty(name="Move", items=[
        ("flange", "Upend by flange", "Lock beneath the flange and turn on the heel"),
        ("internal", "Upend from inside", "Expand shoes inside the pile and turn on the heel"),
        ("yoke", "Set transition piece", "Centre the yoke and land on the pile at the ring")],
        description="Choose the lift and the head that carries it")
    size: bpy.props.EnumProperty(name="Size", items=[(s, s, f"Sample range {a:g} to {b:g} m") for s,(a,b) in F.RANGES.items()],
                                 default="M", description="Sets the diameter range and sample weights of the gear")
    diameter: bpy.props.FloatProperty(name="Heel diameter (m)", default=6., min=1., max=13.,
                                      description="Outside diameter at the end on the hinge")
    wall: bpy.props.FloatProperty(name="Wall (m)", default=.05, min=.001, precision=4,
                                  description="Radial thickness of the steel shell used for its mass")
    length: bpy.props.FloatProperty(name="Length (m)", default=50., min=1., max=200.,
                                    description="From the heel to the top face, including the flange")
    taper: bpy.props.FloatProperty(name="Taper (m)", default=.5, min=0.,
                                   description="Reduction in outside diameter over the length. Zero makes a straight tube")
    flange: bpy.props.FloatProperty(name="Flange (m)", default=.18, min=0.,
                                    description="Axial thickness of the inward flange. Use zero for a plain end")
    depth: bpy.props.FloatProperty(name="Deck to seabed (m)", default=25., min=.1,
                                   description="Distance down from the cursor plane to the heel at touchdown")
    reach: bpy.props.FloatProperty(name="Ring offset (m)", default=12., min=1.,
                                   description="Distance from the hinge out to the ring along local Y")
    heading: bpy.props.FloatProperty(name="Heading", subtype="ANGLE", description="Turn the layout around the cursor. The pile starts along X")
    hooks: bpy.props.EnumProperty(name="Hooks", items=[
        ("NONE", "Tools alone", "Preview without moving a crane"),
        ("ONE", "Active crane", "Move the selected crane with the head"),
        ("TWO", "Two cranes", "Use the active crane and a second hook on the same deck or on land")],
        description="Solve the hook positions before adding the move")
    second: bpy.props.StringProperty(name="Second crane", description="Crane at the outboard eye of the equaliser")

    seat: bpy.props.BoolProperty(name="On the landed pile", default=False,
                                 description="Use the landed pile's position and remove its head at touchdown")

    def move(self):
        p = F.Pile(self.diameter, self.wall, self.length, self.taper, self.flange)
        return F.Move(p, F.tool(self.kind, self.size), self.depth, self.reach)

    def draw(self, context):
        from . import lifting
        col = self.layout.column()
        col.label(text="Sample gear · hinge at 3D cursor · X along pile, Y outboard")
        for keys in (("kind", "size"), ("diameter", "wall"), ("length", "taper"), ("flange", "heading"),
                     ("depth", "reach"), ("hooks",)):
            row = col.row()
            row.enabled = not (self.kind == "yoke" and self.seat and keys[0] in ("diameter", "length", "flange", "depth"))
            for k in keys:
                row.prop(self, k)
        if self.kind == "yoke":
            col.prop(self, "seat")
        if self.hooks != "NONE":
            col.label(text="Set Load swings to None and Winch at sea to Off on each crane.")
        if self.hooks == "TWO":
            col.prop_search(self, "second", lifting.plan(context.scene), "cranes")
        try:
            move = self.move()
            for g in F.kit(move.pile, move.gear):
                col.label(text=g.line())
            mass, cog = load_numbers(move)
            col.label(text=f"Load {mass/1000:.3f} t · centre {cog[2]:.3f} m from foot")
            col.label(text=f"The tool’s own weight counts on the hook · {(mass+move.gear.mass)/1000:.3f} t fully suspended")
            col.label(text="Sample ratings only. Hinge, ring, water and ovalisation not checked.")
        except ValueError as exc:
            col.label(text=str(exc), icon="ERROR")

    def invoke(self, context, event):
        from . import lifting
        load = lifting.active_load(context.scene)
        previous = job(load)
        if previous:
            for k, v in vars(previous.pile).items():
                setattr(self, k, v)
            self.depth, self.reach, self.size = previous.depth, previous.reach, previous.gear.size
            self.kind = "yoke" if not previous.tp else "flange"
            self.seat = not previous.tp and _landed(load, previous)
            if self.seat:
                names = json.loads(load["fr_foundation"])["cranes"]
                active = lifting.active_crane(context.scene)
                if active and names and names[0] == active.name:
                    self.hooks = "ONE" if len(names) == 1 else "TWO"
                    if self.hooks == "TWO":
                        self.second = names[1]
        from . import form_window
        return form_window.open(self, context, width=695, height=500, confirm="Add move")

    def execute(self, context):
        from . import lifting
        scene = context.scene
        cranes = [] if self.hooks == "NONE" else [lifting.active_crane(scene)]
        if self.hooks == "TWO":
            cranes.append(lifting.crane_named(scene, self.second))
        try:
            move = self.move()
            at, heading = scene.cursor.location, self.heading
            pile = None
            if move.tp and self.seat:
                load = lifting.active_load(scene)
                prev = job(load)
                if (prev is None or prev.tp or not _landed(load, prev)
                        or not np.allclose([*vars(prev.pile).values(), prev.depth, prev.reach],
                                           [*vars(move.pile).values(), move.depth, move.reach], rtol=1e-6)):
                    raise ValueError("Select the matching pile at its Seabed stop and keep its dimensions.")
                # Operator fields are single precision. Use the original dimensions for exact seating.
                move = F.Move(prev.pile, move.gear, prev.depth, prev.reach)
                pile = load.carrier
                origin = pile.parent.matrix_basis
                at, heading = origin.translation, origin.to_euler().z
            lm, _ = create(scene, move, cranes, at, heading, landed=pile)
        except ValueError as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        self.report({"INFO"}, f"{lm.name} added. Play it in Lead motions. Sample ratings only.")
        return {"FINISHED"}


CLASSES = (FRESING_OT_foundation, FRESING_OT_foundation_sheet)
