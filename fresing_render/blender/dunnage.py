"""Loose supports under a selected load, with or without a transporter (1041g)."""

import json

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, StringProperty
from mathutils import Matrix

from . import compat, condition, vehicle_supports as SU
from ..core import condition as CO
from ..core.vehicles import dunnage as D

LOAD, CHOICE, NOTE = "fr_dunnage_load", "fr_dunnage", "fr_dunnage_note"
FIELDS = "kind length width height radius soft handles wear along across up turn tonnes contact".split()


def finish(mesh, worn=False, crib=False):
    """Own copies so wear and cut faces never change a vehicle's materials."""
    for i, original in enumerate(mesh.materials):
        key = original.name.removeprefix("FR vehicle ")
        if original.name.startswith("Loose "):
            continue
        across = crib and key.endswith("_pale")
        name = "Loose " + ("cross " if across else "") + ("used " if worn else "") + key
        mat = bpy.data.materials.get(name)
        if mat is None:
            mat = original.copy()
            mat.name = name
            if key.startswith("timber"):
                grain(mat, across, worn)
            if worn:
                condition.wire(mat, {}, key.startswith("support_"))
        mesh.materials[i] = mat
    return mesh


def grain(mat, across, worn):
    """Sawn faces and annual rings in object metres. Bark-free timber runs along Y."""
    tree = mat.node_tree
    new, link = tree.nodes.new, tree.links.new
    shader = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    coords = new("ShaderNodeTexCoord").outputs["Object"]
    shift = new("ShaderNodeVectorMath")
    shift.operation = "ADD"
    link(coords, shift.inputs[0])
    offset = {"timber_pale": -0.42, "timber_new_pale": -0.21, "timber_dark": -0.20}.get(mat.name.split()[-1], -0.076)
    shift.inputs[1].default_value = (0.06, 0, offset)
    wave = new("ShaderNodeTexWave")
    wave.wave_type, wave.rings_direction, wave.wave_profile = "RINGS", "X" if across else "Y", "SAW"
    for k, v in (("Scale", 23.0), ("Distortion", 6.0), ("Detail Scale", 0.55), ("Detail", 4.0)):
        wave.inputs[k].default_value = v
    link(shift.outputs[0], wave.inputs["Vector"])
    stretch = new("ShaderNodeVectorMath")
    stretch.operation = "MULTIPLY"
    stretch.inputs[1].default_value = (0.055, 1, 1) if across else (1, 0.055, 1)
    link(coords, stretch.inputs[0])
    fine = new("ShaderNodeTexNoise")
    fine.inputs["Scale"].default_value = 175.0
    link(stretch.outputs[0], fine.inputs[0])
    mix = new("ShaderNodeMath")
    mix.operation = "MULTIPLY_ADD"
    mix.inputs[1].default_value = 0.37
    link(wave.outputs[0], mix.inputs[0])
    link(fine.outputs[0], mix.inputs[2])
    ramp = new("ShaderNodeValToRGB")
    for e, pos, factors in zip(ramp.color_ramp.elements, (0.35, 0.92), ((0.28, 0.19, 0.12), (1.3, 1.15, 0.98))):
        e.position = pos
        e.color = (*[v * f for v, f in zip(mat.diffuse_color, factors)], 1)
    link(mix.outputs[0], ramp.inputs[0])
    link(ramp.outputs[0], shader.inputs["Base Color"])
    bump = new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.36
    bump.inputs["Distance"].default_value = 0.00065
    link(mix.outputs[0], bump.inputs["Height"])
    normal = bump.outputs[0]
    if worn:
        # Use the same knocks and grease as the app's wear group. A knocked timber
        # face shows compressed grain, with no change to the bearing dimensions.
        attr = new("ShaderNodeAttribute")
        attr.attribute_type, attr.attribute_name = "INSTANCER", CO.EDGE
        amount = new("ShaderNodeSeparateXYZ")
        link(attr.outputs["Vector"], amount.inputs[0])
        knocks = new("ShaderNodeTexNoise")
        knocks.inputs["Scale"].default_value = 31
        knocks.inputs["Detail"].default_value = 1.5
        link(coords, knocks.inputs[0])
        pits = new("ShaderNodeMapRange")
        pits.inputs["From Min"].default_value = 0.66
        pits.inputs["From Max"].default_value = 0.81
        link(knocks.outputs[0], pits.inputs[0])
        dent = new("ShaderNodeBump")
        dent.name, dent.invert = "Compressed grain", True
        dent.inputs["Distance"].default_value = 0.003
        link(amount.outputs[0], dent.inputs["Strength"])
        link(pits.outputs[0], dent.inputs["Height"])
        link(normal, dent.inputs["Normal"])
        normal = dent.outputs[0]
    link(normal, shader.inputs["Normal"])


def read(scene, root, tonnes):
    angle, _ = SU.heading_of(scene, root)
    frame = Matrix.Rotation(angle, 4, "Z")
    got = SU.Reading(scene, root, frame, tonnes)
    return got, frame @ Matrix.Translation(got.shape.zero)


def fit(scene, root, items, tonnes, lift=False):
    """Fit together so the weight is shared only by pieces that reach the underside."""
    got, frame = read(scene, root, tonnes)
    rows = []
    for ob, q in items:
        x, y = q["along"] * got.shape.long, q["across"]
        p = D.size(got.shape, q["kind"], x, y, **{k: q[k] for k in ("length", "width", "height", "radius", "soft", "handles")})
        low, area = D.on_face(got.shape, p, x, y, q["turn"])
        z = low - p.bearing + q["up"]
        title = D.TITLES[p.kind]
        worn = q["wear"] != "NEW"
        mesh = finish(SU._mesh("loose " + repr((p, worn)), lambda: D.draw(p), title), worn, p.kind == "crib")
        rows.append((ob, q, p, mesh, (x, y, z), area if abs(q["up"]) < 0.001 else 0))
    if lift:
        if SU.build.held_on(root) or root.parent or root.constraints:
            raise ValueError("This model is attached. Leave Lift model off")
        move = Matrix.Translation((0, 0, max(0.0, -min(row[4][2] for row in rows))))
        SU._move(scene, root, move)
        frame = move @ frame
    count = sum(a > 0 for *_, a in rows)
    out = []
    for ob, q, p, mesh, at, area in rows:
        if ob is None:
            ob = bpy.data.objects.new(D.TITLES[p.kind], mesh)
            SU.V._collection(scene).objects.link(ob)
        elif ob.data != mesh:
            old, ob.data = ob.data, mesh
            if not old.users:
                bpy.data.meshes.remove(old)
        # A film evaluates constraints without running the editor's resize timer.
        # Keep this separate from the transporter's own hold and release commands.
        follow = ob.constraints.get("Follow supported load") or ob.constraints.new("CHILD_OF")
        follow.name = "Follow supported load"
        follow.set_inverse_pending = False
        follow.target = root
        follow.inverse_matrix = root.matrix_world.inverted_safe()
        ob.matrix_basis = frame @ Matrix.Translation(at) @ Matrix.Rotation(q["turn"], 4, "Z")
        ob[LOAD] = root
        ob[CHOICE] = json.dumps(dict(q, tonnes=tonnes))
        if area:
            a = min(q["contact"] or area, area)
            weight = got.tonnes / count
            ob[NOTE] = f"{weight:.3g} t on {a:.4g} m² · {D.message(p, weight, a)}"
        else:
            ob[NOTE] = "Check position. No bearing area measured"
        ob[CO.CHOICE] = CO.pack(CO.of(q["wear"]))
        condition.write(scene, ob, [ob], {})
        out.append(ob)
    _watched[root.session_uid] = len(out)
    return out


def pieces(scene, root):
    return [(o, json.loads(o[CHOICE])) for o in scene.objects if CHOICE in o and o.get(LOAD) == root]


def location(context):
    ob = context.active_object
    if ob and CHOICE in ob:
        return ob.get(LOAD), ob
    return SU.target(context)[0], None


def panel(layout, context):
    row = layout.row(align=True)
    row.operator("fresing.dunnage", text="Supports only", icon="ADD").action = "add"
    ob = context.active_object
    if ob and CHOICE in ob:
        row.operator("fresing.dunnage", text="Edit").action = "edit"
        row.operator("fresing.dunnage", text="Copy").action = "copy"
        note = ob.get(NOTE, "")
        from .ui import wrap

        wrap(layout, context, note)
        layout.label(text="Estimate · equal shares · check contact")
        layout.operator("fresing.dunnage", text="Fit to load again").action = "fit"


def dimension(name, description, low=0):
    return FloatProperty(name=name, description=description, unit="LENGTH", min=low, precision=3, options={"SKIP_SAVE"})


class FRESING_OT_dunnage(bpy.types.Operator):
    """Fit loose supports to the selected model, even without a transporter. Select a piece to change, move or copy it"""

    bl_idname = "fresing.dunnage"
    bl_label = "Supports under the load"
    bl_options = {"REGISTER", "UNDO"}
    fr_form = "window"

    suggestion: StringProperty(default="ribs", options={"HIDDEN"})
    reason: StringProperty(options={"HIDDEN"})
    selected: StringProperty(options={"HIDDEN"})
    action: EnumProperty(items=[(k, k.title(), "") for k in ("add", "edit", "copy", "fit")], options={"HIDDEN"})
    kind: EnumProperty(
        name="Support",
        items=[("auto", "Suggest", "Follow the underside")] + [(k, v, v) for k, v in D.TITLES.items()],
        description="What stands under the model",
    )
    length: dimension("Length", "Across the model, zero follows the load")
    width: dimension("Width", "Along the model, zero follows the load")
    height: dimension("Height or thickness", "Overall height including ribs, zero uses the suggested size")
    radius: dimension("Notch radius", "Radius of pipe or drum, zero measures the underside again")
    soft: BoolProperty(name="Softwood", description="Use softwood instead of hardwood, with a lower estimated limit")
    handles: BoolProperty(name="Rope handle", description="Add a loop with a grip at the end")
    wear: EnumProperty(name="Wear", items=[(k, v[0], v[2]) for k, v in CO.READY.items()], description="Apply the app's wear to this piece")
    along: FloatProperty(name="Along (fraction)", min=-2, max=2, precision=3, description="From the middle, 0.5 is the end")
    across: dimension("Across", "Offset from the middle to the left", -1000)
    up: dimension("Up", "Move above or below the fitted position", -1000)
    turn: FloatProperty(name="Turn", unit="ROTATION", description="Turn about the upright axis")
    tonnes: FloatProperty(name="Whole load (t)", min=0, description="Zero estimates from the model. Shared equally across loose supports")
    contact: FloatProperty(
        name="Contact per piece (m²)", min=0, precision=5, description="Reduce estimated contact to the measured area. Zero uses the estimate"
    )
    pair: BoolProperty(name="Pair", default=True, description="Place two supports at opposite ends")
    lift: BoolProperty(name="Lift model", description="Raise the unattached model by the depth of the supports")

    def invoke(self, context, event):
        root, ob = location(context)
        if root is None:
            self.report({"WARNING"}, "Select a model first")
            return {"CANCELLED"}
        if self.action == "fit":
            return self.execute(context)
        self.tonnes = context.scene.fresing.vehicle_support.tonnes
        if ob:
            q = json.loads(ob[CHOICE])
            self.tonnes = q["tonnes"]
            if self.action != "add":
                for k, v in q.items():
                    setattr(self, k, v)
                if self.action == "copy":
                    self.along += 0.1
        try:
            self.suggestion, self.reason = D.proposal(read(context.scene, root, self.tonnes)[0].shape)
        except ValueError as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        from . import form_window

        self.selected = str((ob or root).session_uid)
        return form_window.open(self, context, width=460, height=440)

    def draw(self, context):
        col = self.layout.column()
        col.label(text="Suggested " + D.TITLES[self.suggestion])
        col.label(text=self.reason)
        col.prop(self, "kind")
        col.label(text="Zero sizes follow the model")
        for keys in (
            ("length", "width"),
            ("height", "radius"),
            ("soft", "handles"),
            ("wear",),
            ("along", "across"),
            ("turn", "up"),
            ("tonnes", "contact"),
        ):
            row = col.row(align=True)
            for k in keys:
                row.prop(self, k)
        if self.action == "add":
            row = col.row()
            row.prop(self, "pair")
            row.prop(self, "lift")
        col.label(text="Pressure is an estimate. Check load sharing and fit.")

    def execute(self, context):
        scene = context.scene
        root, ob = location(context)
        if root is None or (not ob and self.action != "add") or compat.blocked(scene):
            self.report({"WARNING"}, "Select a model or one of its loose supports in an editable project")
            return {"CANCELLED"}
        if self.selected and self.selected != str((ob or root).session_uid):
            self.report({"WARNING"}, "Selection changed. Reopen Supports only for this model")
            return {"CANCELLED"}
        items = pieces(scene, root)
        q = {k: getattr(self, k) for k in FIELDS}
        if self.action == "edit":
            items = [(o, q if o == ob else old) for o, old in items]
        elif self.action == "fit":
            self.tonnes = json.loads(ob[CHOICE])["tonnes"]
        elif self.action == "add" and self.pair:
            items.extend((None, dict(q, along=abs(self.along or 0.28) * sign)) for sign in (-1, 1))
        else:
            items.append((None, q))
        try:
            result = fit(scene, root, items, self.tonnes, self.lift and self.action == "add")
        except ValueError as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        from .ops_vehicle_supports import _pick

        _pick(context, ob if self.action in ("edit", "fit") else result[-1])
        bad = next((o for o in result if "OVER" in o[NOTE] or "Check" in o[NOTE]), None)
        self.report({"WARNING"} if bad else {"INFO"}, (bad or context.active_object)[NOTE])
        return {"FINISHED"}


CLASSES = (FRESING_OT_dunnage,)


# Keep only session ids between edits. A file open or undo can replace every object.
_watched = {}
_pending = set()


@bpy.app.handlers.persistent
def remember(*args):
    _watched.clear()
    _pending.clear()
    for ob in bpy.data.objects:
        if CHOICE in ob and ob.get(LOAD):
            uid = ob[LOAD].session_uid
            _watched[uid] = _watched.get(uid, 0) + 1


@bpy.app.handlers.persistent
def changed(scene, graph):
    """Defer expensive mesh reads until the user finishes resizing the load."""
    if not _watched or scene != bpy.context.scene or bpy.app.is_job_running("RENDER"):
        return
    if bpy.context.screen and bpy.context.screen.is_animation_playing:
        return
    if graph.id_type_updated("COLLECTION"):
        # Deleting one of a pair changes the pressure on the survivor.
        counts = {}
        for ob in scene.objects:
            if CHOICE in ob and ob.get(LOAD):
                uid = ob[LOAD].session_uid
                counts[uid] = counts.get(uid, 0) + 1
        _pending.update(uid for uid, n in counts.items() if _watched.get(uid) != n)
    for update in graph.updates:
        if not (update.is_updated_geometry or update.is_updated_transform):
            continue
        obj = update.id.original
        if not isinstance(obj, bpy.types.Object) or CHOICE in obj:
            continue
        while obj:
            if obj.session_uid in _watched:
                _pending.add(obj.session_uid)
                break
            obj = obj.parent
    if _pending and not bpy.app.timers.is_registered(refresh):
        bpy.app.timers.register(refresh, first_interval=0.35)


def refresh():
    scene = bpy.context.scene
    if not scene or compat.blocked(scene):
        _pending.clear()
        return
    if bpy.context.mode != "OBJECT" or bpy.app.is_job_running("RENDER"):
        return 0.5
    todo = _pending.copy()
    _pending.clear()
    for root in [o for o in scene.objects if o.session_uid in todo]:
        items = pieces(scene, root)
        if not items:
            _watched.pop(root.session_uid, None)
            continue
        try:
            fit(scene, root, items, items[0][1]["tonnes"])
        except (RuntimeError, ValueError):
            for ob, _ in items:
                ob[NOTE] = "Check model and fit again. Pressure unknown"


def watch(start):
    handlers = bpy.app.handlers
    for group, fn in (
        (handlers.depsgraph_update_post, changed),
        (handlers.load_post, remember),
        (handlers.undo_post, remember),
        (handlers.redo_post, remember),
    ):
        if start and fn not in group:
            group.append(fn)
        elif not start and fn in group:
            group.remove(fn)
    if not start and bpy.app.timers.is_registered(refresh):
        bpy.app.timers.unregister(refresh)
    _watched.clear()
    _pending.clear()


def example(scene):
    """The same loose pipe and seats for the tour and PC check."""
    root = SU.add_load(scene, "monopile", (0, 170, 0), long=30, foot=4, top=4)
    bpy.context.view_layer.update()
    choice = dict(kind="round", length=0, width=.6, height=.6, radius=0, handles=False, soft=False, wear="NEW",
                  contact=0, across=0, up=0, turn=0)
    return fit(scene, root, [(None, dict(choice, along=x)) for x in (-.28,.28)], 60., lift=True)
