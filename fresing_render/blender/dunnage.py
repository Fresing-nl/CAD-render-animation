"""Loose supports under a selected load, with or without a transporter (1041g)."""
import json
import math

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty
from mathutils import Matrix

from . import compat, condition, vehicle_supports as SU
from ..core import condition as CO
from ..core.vehicles import dunnage as D

LOAD, CHOICE, NOTE = "fr_dunnage_load", "fr_dunnage", "fr_dunnage_note"
FIELDS = "kind length width height radius soft handles wear along across up turn tonnes contact".split()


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
        p = D.size(got.shape, q["kind"], x,y, **{k:q[k] for k in ("length","width","height","radius","soft","handles")})
        low, area = D.on_face(got.shape,p,x,y,q["turn"])
        z = low - p.bearing + q["up"]
        title = D.TITLES[p.kind]
        mesh = SU._mesh("loose " + repr(p), lambda: D.draw(p), title)
        rows.append((ob,q,p,mesh,(x,y,z),area if abs(q["up"]) < .001 else 0))
    if lift:
        if SU.build.held_on(root) or root.parent or root.constraints:
            raise ValueError("This model is attached. Leave Lift model off")
        move = Matrix.Translation((0,0,max(0.,-min(row[4][2] for row in rows))))
        SU._move(scene, root, move)
        frame = move @ frame
    count = sum(a > 0 for *_,a in rows)
    out = []
    for ob,q,p,mesh,at,area in rows:
        if ob is None:
            ob = bpy.data.objects.new(D.TITLES[p.kind],mesh)
            SU.V._collection(scene).objects.link(ob)
        elif ob.data != mesh:
            old, ob.data = ob.data, mesh
            if not old.users:
                bpy.data.meshes.remove(old)
        ob.matrix_world = frame @ Matrix.Translation(at) @ Matrix.Rotation(q["turn"],4,"Z")
        ob[LOAD] = root
        ob[CHOICE] = json.dumps(dict(q,tonnes=tonnes))
        if area:
            a = min(q["contact"] or area, area)
            weight = got.tonnes/count
            ob[NOTE] = f"{weight:.3g} t on {a:.4g} m² · {D.message(p,weight,a)}"
        else:
            ob[NOTE] = "Check position. No bearing area measured"
        ob[CO.CHOICE] = CO.pack(CO.of(q["wear"]))
        condition.write(scene, ob, [ob], {})
        out.append(ob)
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
        note = ob.get(NOTE,"")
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

    action: EnumProperty(items=[(k,k.title(),"") for k in ("add","edit","copy","fit")], options={"HIDDEN"})
    kind: EnumProperty(name="Support", items=[("auto","Suggest","Follow the underside")] +
                       [(k,v,v) for k,v in D.TITLES.items()], description="What stands under the model")
    length: dimension("Length", "Across the model, zero follows the load")
    width: dimension("Width", "Along the model, zero follows the load")
    height: dimension("Height or thickness", "Overall height including ribs, zero uses the suggested size")
    radius: dimension("Notch radius", "Radius of pipe or drum, zero measures the underside again")
    soft: BoolProperty(name="Softwood", description="Use softwood instead of hardwood, with a lower estimated limit")
    handles: BoolProperty(name="Rope handle", description="Add a loop with a grip at the end")
    wear: EnumProperty(name="Wear", items=[(k,v[0],v[2]) for k,v in CO.READY.items()], description="Apply the app's wear to this piece")
    along: FloatProperty(name="Along (fraction)", min=-2,max=2, precision=3, description="From the middle, 0.5 is the end")
    across: dimension("Across", "Offset from the middle to the left", -1000)
    up: dimension("Up", "Move above or below the fitted position", -1000)
    turn: FloatProperty(name="Turn", unit="ROTATION", description="Turn about the upright axis")
    tonnes: FloatProperty(name="Whole load (t)",min=0,description="Zero estimates from the model. Shared equally across loose supports")
    contact: FloatProperty(name="Contact per piece (m²)",min=0,precision=5,description="Reduce estimated contact to the measured area. Zero uses the estimate")
    pair: BoolProperty(name="Pair",default=True,description="Place two supports at opposite ends")
    lift: BoolProperty(name="Lift model",description="Raise the unattached model by the depth of the supports")

    def invoke(self,context,event):
        root, ob = location(context)
        if root is None:
            self.report({"WARNING"},"Select a model first")
            return {"CANCELLED"}
        if self.action == "fit":
            return self.execute(context)
        self.tonnes = context.scene.fresing.vehicle_support.tonnes
        if ob:
            q = json.loads(ob[CHOICE])
            self.tonnes = q["tonnes"]
            if self.action != "add":
                for k,v in q.items():
                    setattr(self,k,v)
                if self.action == "copy":
                    self.along += .1
        try:
            self.suggestion, self.reason = D.proposal(read(context.scene,root,self.tonnes)[0].shape)
        except ValueError as exc:
            self.report({"WARNING"},str(exc))
            return {"CANCELLED"}
        return context.window_manager.invoke_props_dialog(self,width=390)

    def draw(self,context):
        col = self.layout.column()
        col.label(text=D.TITLES[self.suggestion] + " · " + self.reason)
        col.prop(self,"kind")
        col.label(text="Zero sizes follow the model")
        for keys in (("length","width"),("height","radius"),("soft","handles"),("wear",),
                     ("along","across"),("turn","up"),("tonnes","contact")):
            row = col.row(align=True)
            for k in keys:
                row.prop(self,k)
        if self.action == "add":
            row = col.row()
            row.prop(self,"pair")
            row.prop(self,"lift")
        col.label(text="Pressure is an estimate. Check load sharing and fit.")

    def execute(self, context):
        scene = context.scene
        root, ob = location(context)
        if root is None or (not ob and self.action != "add") or compat.blocked(scene):
            self.report({"WARNING"},"Select a model or one of its loose supports in an editable project")
            return {"CANCELLED"}
        items = pieces(scene,root)
        q = {k:getattr(self,k) for k in FIELDS}
        if self.action == "edit":
            items = [(o,q if o == ob else old) for o,old in items]
        elif self.action == "fit":
            self.tonnes = json.loads(ob[CHOICE])["tonnes"]
        elif self.action == "add" and self.pair:
            items.extend((None,dict(q,along=abs(self.along or .28)*sign)) for sign in (-1,1))
        else:
            items.append((None,q))
        try:
            result = fit(scene,root,items,self.tonnes,self.lift and self.action == "add")
        except ValueError as exc:
            self.report({"WARNING"},str(exc))
            return {"CANCELLED"}
        from .ops_vehicle_supports import _pick
        _pick(context,ob if self.action in ("edit","fit") else result[-1])
        bad = next((o for o in result if "OVER" in o[NOTE] or "Check" in o[NOTE]),None)
        self.report({"WARNING"} if bad else {"INFO"},(bad or context.active_object)[NOTE])
        return {"FINISHED"}


CLASSES = (FRESING_OT_dunnage,)
