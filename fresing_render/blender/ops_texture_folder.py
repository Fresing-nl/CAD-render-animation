"""+ Add my own > A texture folder… (task 0509; owner's 0550 pick P2 (a)): a downloaded texture folder (colour /
roughness / normal / height … as Poly Haven and ambientCG give them) becomes a material in one pick.

``fresing.library_add_texture`` opens a folder window (and where it goes: Mine, or a Department / Company Materials
folder that may be written); then ``fresing.library_add_texture_size`` asks the real size of one picture once – a
guess from the folder's name ("planks 2m", "tiles 50x50cm"), else 1 m – and makes the material there
(``texture_material.add_folder``): it is listed under Mine (or its folder) and picked in the window at once.

Neither button is in ``lock.ALLOWED``: the Client view never adds files.
"""

from __future__ import annotations

import os

import bpy
from bpy.props import EnumProperty, FloatProperty, StringProperty

from ..core import texture_maps as TM

_ITEMS: dict = {}


def _levels(self, context):
    from . import ops_library_keep
    try:
        rows = ops_library_keep.levels_for(("materials",))
    except Exception:  # noqa: BLE001
        rows = []
    _ITEMS["levels"] = list(rows) or [("mine", "Mine", "Your own Materials folder")]
    return _ITEMS["levels"]


def add(folder: str, size_m: float, level: str = "mine", name: str = ""):
    """Make the material of a texture folder in the Materials folder of ``level``. Returns the new entry."""
    from . import material_picker as MP
    from . import ops_library_keep, texture_material
    from ..core import material_files as F
    root = ops_library_keep.folder_at("materials", level)
    if not root:
        raise ValueError(ops_library_keep._no_folder("materials", level))
    out = texture_material.add_folder(bpy.path.abspath(folder), size_m, root, name)
    e = F.read_folder(out, *MP._level_of(root))
    MP._added(e)
    try:
        from . import locations
        locations._changed()
    except Exception:  # noqa: BLE001
        pass
    if not bpy.app.background:
        MP.make_picture(e)
    return e


class FRESING_OT_library_add_texture(bpy.types.Operator):
    """Makes a material of a texture you downloaded: pick its folder (the pictures named colour / diff, rough,
    normal, disp … as Poly Haven and ambientCG give them). Then give the real size of one picture once; the material
    is in Mine and can be used for a group at once"""

    bl_idname = "fresing.library_add_texture"
    bl_label = "A texture folder…"
    bl_options = {"REGISTER"}

    directory: StringProperty(subtype="DIR_PATH", options={"SKIP_SAVE"})
    filter_folder: bpy.props.BoolProperty(default=True, options={"HIDDEN", "SKIP_SAVE"})
    filter_image: bpy.props.BoolProperty(default=True, options={"HIDDEN", "SKIP_SAVE"})
    where: EnumProperty(name="Put it in", items=_levels,
                        description="Mine: your own Materials folder. Department / Company: your organisation's, only "
                                    "when you may write to it")

    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {"RUNNING_MODAL"}

    def draw(self, context):
        layout = self.layout
        layout.prop(self, "where")
        layout.label(text="Open the texture's folder,")
        layout.label(text="then click Make a material")

    def execute(self, context):
        folder = bpy.path.abspath(self.directory)
        maps = TM.recognise(TM.folder_files(folder))
        why = TM.usable(maps)
        if why:
            self.report({"ERROR"}, f"Not added: {why}")
            return {"CANCELLED"}
        if bpy.app.background:
            return bpy.ops.fresing.library_add_texture_size("EXEC_DEFAULT", directory=folder, where=self.where,
                                                            size=TM.guess_size(os.path.basename(folder.rstrip("/\\"))))
        bpy.ops.fresing.library_add_texture_size("INVOKE_DEFAULT", directory=folder, where=self.where)
        return {"FINISHED"}


class FRESING_OT_library_add_texture_size(bpy.types.Operator):
    """The real size of one picture of the texture (the width it covers on a part). The guess comes from the
    folder's name; 1 m when it says nothing. Then Add makes the material"""

    bl_idname = "fresing.library_add_texture_size"
    fr_form = "popup"                 # one number: the real size of a texture folder's picture, then Add (task 0509)
    bl_label = "Real size of the texture"
    bl_options = {"REGISTER", "INTERNAL"}

    directory: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    where: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    name: StringProperty(name="Name", options={"SKIP_SAVE"},
                         description="The material's name in the list (from the folder's name)")
    size: FloatProperty(name="One picture is", default=TM.DEFAULT_SIZE, min=TM.SIZE_RANGE[0], max=TM.SIZE_RANGE[1],
                        unit="LENGTH", precision=3, options={"SKIP_SAVE"},
                        description="How wide one picture of the texture is on a part, for example 2 m for planks, "
                                    "0.5 m for small tiles")

    def invoke(self, context, event):
        base = os.path.basename(self.directory.rstrip("/\\"))
        self.size = TM.guess_size(base)
        self.name = TM.material_name(base)
        return context.window_manager.invoke_props_dialog(self, width=420, title="Real size of the texture",
                                                          confirm_text="Add")

    def draw(self, context):
        maps = TM.recognise(TM.folder_files(self.directory))
        col = self.layout.column()
        col.prop(self, "name")
        col.prop(self, "size")
        r = col.row()
        r.active = False
        r.label(text="Found: " + TM.summary(maps))

    def execute(self, context):
        try:
            e = add(self.directory, self.size, self.where or "mine", self.name)
        except (ValueError, OSError) as exc:
            self.report({"ERROR"}, f"Not added: {exc}")
            return {"CANCELLED"}
        st = getattr(context.window_manager, "fresing_matpick", None)
        if st is not None:
            st.picked = e.key
        self.report({"INFO"}, f"Added your material \"{e.name}\" ({self.size:g} m per picture) to "
                              f"{os.path.dirname(e.folder)}")
        return {"FINISHED"}


CLASSES = (FRESING_OT_library_add_texture, FRESING_OT_library_add_texture_size)
