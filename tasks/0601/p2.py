import bpy, time
P = sys.modules["proto0601"]
P.IDX = []
def _idx_get(self): return self.get("_i", 0)
def _idx_set(self, v):
    P.IDX.append((v, time.perf_counter()))
    self["_i"] = v
    if P.ST.get("row_drag"):
        w = bpy.context.window
        bpy.app.timers.register(P._start(v, w.as_pointer()), first_interval=0.0)
class PROTO_Item(bpy.types.PropertyGroup):
    kind: bpy.props.StringProperty()
class PROTO_UL(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index=0, flt_flag=0):
        layout.label(text=item.name, icon="DOT")
class PROTO_PT_pop(bpy.types.Panel):
    bl_space_type = "VIEW_3D"; bl_region_type = "WINDOW"; bl_label = "Lead motions (prototype)"; bl_options = {"INSTANCED"}
    def draw(self, context):
        col = self.layout.column(align=True)
        pg = context.window_manager.proto0601
        for i, (kind, name) in enumerate(P.THINGS):
            row = col.row(align=True)
            row.prop(pg, "grip", index=i, text="", icon="GRIP", emboss=False)
            row.label(text=name)
class PROTO_OT_place(bpy.types.Operator):
    """Prototype: press, then click where it should go on the time line"""
    bl_idname = "proto.place"; bl_label = "Add… click the time line"; bl_options = {"REGISTER", "UNDO", "DEPENDS_ON_CURSOR"}
    bl_cursor_pending = "PICK_AREA"
    thing: bpy.props.IntProperty()
    def invoke(self, context, event):
        a = context.area
        P.LOG.append(("place-invoke", time.perf_counter(), event.type, event.value, event.mouse_x, event.mouse_y, a.type if a else None, P.win_index(context.window)))
        return {"FINISHED"}
P._start = _start; P.win_index = win_index
def draw2(self, context):
    pg = context.window_manager.proto0601
    self.layout.template_list("PROTO_UL", "", pg, "items", pg, "index", rows=3)
    self.layout.popover("PROTO_PT_pop", text="Lead motions ▾")
    self.layout.operator("proto.place").thing = 2
for c in (PROTO_Item, PROTO_UL, PROTO_PT_pop, PROTO_OT_place):
    old = getattr(bpy.types, c.__name__, None)
    if old is not None:
        try: bpy.utils.unregister_class(old)
        except Exception: pass
    bpy.utils.register_class(c)
bpy.utils.unregister_class(PROTO_PG)
PROTO_PG.__annotations__["items"] = bpy.props.CollectionProperty(type=PROTO_Item)
PROTO_PG.__annotations__["index"] = bpy.props.IntProperty(get=_idx_get, set=_idx_set)
bpy.utils.register_class(PROTO_PG)
bpy.types.WindowManager.proto0601 = bpy.props.PointerProperty(type=PROTO_PG)
pg = bpy.context.window_manager.proto0601
pg.items.clear()
for k, n in P.THINGS:
    it = pg.items.add(); it.name = n; it.kind = k
if getattr(P, "D2", None):
    try: bpy.types.PROTO_PT_things.remove(P.D2)
    except Exception: pass
P.D2 = draw2
bpy.types.PROTO_PT_things.append(draw2)
for w in bpy.context.window_manager.windows:
    for a in w.screen.areas: a.tag_redraw()
result = "ok"
