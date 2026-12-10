import bpy, time
P = sys.modules["proto0601"]
P.SHELF = []
print([ (i.identifier, i.description) for i in bpy.types.AssetShelf.bl_rna.properties["bl_options"].enum_items])
class PROTO_OT_shelf_drag(bpy.types.Operator):
    """Prototype: an asset dragged out of the shelf"""
    bl_idname = "proto.shelf_drag"; bl_label = "Drag from the shelf"; bl_options = {"REGISTER", "UNDO"}
    def invoke(self, context, event):
        a = getattr(context, "asset", None)
        P.SHELF.append(("invoke", time.perf_counter(), event.type, event.value, event.mouse_x, event.mouse_y, a.name if a else None, a.id_type if a else None, context.area.type if context.area else None))
        name = a.name if a else ""
        i = next((k for k, (kind, n) in enumerate(P.THINGS) if n == name), 0)
        return bpy.ops.proto.drag("INVOKE_DEFAULT", thing=i)
class PROTO_AST_things(bpy.types.AssetShelf):
    bl_space_type = "VIEW_3D"
    bl_idname = "PROTO_AST_things"
    bl_drag_operator = "proto.shelf_drag"
    bl_default_preview_size = 64
    @classmethod
    def poll(cls, context): return True
    @classmethod
    def asset_poll(cls, asset): return asset.id_type == "ACTION"
for c in (PROTO_OT_shelf_drag, PROTO_AST_things):
    old = getattr(bpy.types, c.__name__, None)
    if old is not None:
        try: bpy.utils.unregister_class(old)
        except Exception: pass
    bpy.utils.register_class(c)
for kind, name in P.THINGS:
    act = bpy.data.actions.get(name) or bpy.data.actions.new(name)
    act.asset_mark()
    act.asset_data.description = kind
out = []
try:
    class PROTO_AST_tl(bpy.types.AssetShelf):
        bl_space_type = "DOPESHEET_EDITOR"; bl_idname = "PROTO_AST_tl"
        @classmethod
        def poll(cls, context): return True
    bpy.utils.register_class(PROTO_AST_tl); out.append("a shelf in the dope sheet registered")
except Exception as e:
    out.append("dope sheet shelf: " + str(e)[:200])
win, area, region = ui(0)
with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region):
    area.spaces[0].show_region_asset_shelf = True
area.tag_redraw()
result = (out, [(i.identifier) for i in bpy.types.AssetShelf.bl_rna.properties["bl_options"].enum_items])
