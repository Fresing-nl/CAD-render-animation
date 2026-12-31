"""What the pictures of a film depend on, as one short text (task 0937, before in ``queue.fingerprint``). A job that goes on
after a stop keeps the pictures it has only while this text is the same – on this PC and on the render server alike.

It names no settings one by one: everything the scene shows at frame 1 is read as Blender keeps it – objects, shapes,
materials, lamps, camera, sky, their node trees and modifiers – with **what the files hold** that they read (not where these
lie), every key, and the app's own settings (``scene.fresing``) for what only shows in a later frame. So a setting that is new
tomorrow counts by itself. ``NOT_PICTURE`` / ``SKIP`` say what is left out and why.

Two machines, and two runs of a project saved at another frame, must come to the same answer. What the app works out itself
differs in the last digits then (a cable's keys: 2.79942 and 2.79943), and rounding only moves the edge. So the text is a sum
of all names and choices, then all numbers (``pack``), and ``same`` compares those with a little room. Points count in order,
a file never by its path, the graphics card never."""

from __future__ import annotations

import base64
import hashlib
import os
import re
import zlib

import bpy
import numpy as np

from ..core import file_marks
from ..server.parts import TILES
from . import logic

# scene.fresing: what no picture of a film shows
NOT_PICTURE = {
    "animations",                                     # only the film itself, below
    "poses", "visibility_sets", "shots",              # only those the film names, below
    "queue", "found", "report_new", "report_missing", "report_notes", "report_left", "tree", "cameras",   # lists of the panels
    "clash", "lifting", "crane_setup", "house", "maker", "place", "printing", "toolpath", "view_render", "web3d",
    "instructions", "combos", "cyl_pick_barrel", "cyl_pick_rod", "mech_base",      # work of a panel: the parts it makes are read
    "rules", "group_aliases", "schemes", "patterns", "anim_restore_pose", "anim_restore_visibility",
    "import_cache_search", "import_quality", "import_up_axis", "brand_name", "brand_contact", "brand_logo", "brand_font",
    "brand_color1", "brand_color2", "tree_search", "tree_depth", "isolated", "assets_source", "assets_version", "find_text",
    "find_in_selected", "face_group", "face_only_copy", "face_painting", "rule_set", "rule_set_data", "report_title",
    "unmatched", "small_part_mm", "out_folder", "out_place", "last_render", "last_quick_look", "last_message", "loops_note",
    "lead_pick", "lead_rec", "lead_last", "lead_pose_a", "lead_pose_b", "lead_overlap",  # Order by stages writes start and end
    "ground_kind", "ground_thickness", "cable_speed",   # for the next cable, not the ones already laid
    "active_shot", "anim_baked", "anim_restore_camera",
    "anim_restore_saved", "anim_bars", "bars_view", "ws_name", "ws_data", "ws_ticks", "saved_by", "panels_open", "live_update",
    "env_show_in_view", "people_preview", "view_frame", "view_space", "show_joints", "next_hidden", "rendered_once",
    "setup_kind", "setup_step", "model_count", "use_gpu", "finish_in_view", "finish_card_view", "bounds_valid", "bounds_min",
    "bounds_max", "water_suggested", "water_keel", "cut_new_shape", "mech_kind", "explode_factor", "explode_direction",
    "explode_level", "camera_lens", "quality"}
NOT_PICTURE_START = ("still_logo", "wm_", "turntable_", "pv_", "out_", "queue_")      # stills, other films, the finishing
# a step or list row: shown or worked out while playing or building, a name for the user only
NOT_ROW = {"rna_type", "position", "seq_preview", "value", "along_info", "last", "step_file", "source", "last_bake",
           "FRCylinder.stroke", "FRDrive.home", "FRLeadRow.stage",
           "FRLeadMotion.seconds", "FRLeadMotion.description", "FRLeadMotion.in_menu"}  # defaults for new steps and the menu
FILM = ("tail", "start_shot", "shape_fit", "fps")     # of the animation itself; its video's finishing is made anew anyway

_NODE_UI = {"location", "location_absolute", "width", "height", "dimensions", "color", "use_custom_color", "label", "parent",
            "color_tag", "warning_propagation", "internal_links", "select"}
SKIP = {
    "ID": {"name_full", "id_type", "session_uid", "is_evaluated", "original", "users", "use_fake_user", "use_extra_user",
           "is_embedded_data", "is_linked_packed", "is_missing", "is_runtime_data", "is_editable", "tag", "library",
           "is_library_indirect", "library_weak_reference", "asset_data", "override_library", "preview", "animation_data",
           "grease_pencil", "annotation"},
    "Node": _NODE_UI,
    "NodeSocket": {"name", "label", "description", "hide", "hide_value", "enabled", "node", "display_shape", "type",
                   "is_inactive", "is_unavailable", "link_limit", "pin_gizmo", "is_icon_visible", "inferred_structure_type",
                   "is_multi_input", "is_output", "is_linked", "links", "show_expanded"},
    "Modifier": {"show_viewport", "show_in_editmode", "show_on_cage", "show_expanded", "is_active", "use_pin_to_last",
                 "is_override_data", "execution_time", "persistent_uid", "panels", "node_warnings", "bakes", "bake_directory",
                 "show_group_selector", "show_manage_panel"},
    "Constraint": {"show_expanded", "is_valid", "active", "error_location", "error_rotation"},
    "RenderSettings": {"filepath", "threads", "threads_mode", "frame_map_old", "frame_map_new", "use_lock_interface",
                       "use_persistent_data", "compositor_device", "compositor_denoise_device", "compositor_denoise_preview_quality",
                       "use_file_extension", "use_overwrite", "use_placeholder", "use_render_cache", "save_output", "motion_blur",
                       "preview_pixel_size", "sequencer_gl_preview", "use_auto_generate_texture_cache", "use_texture_cache",
                       "views", "stereo_views", "bake", "ffmpeg", "stamp_note_text", "use_stamp_hostname"},
    "Camera": {"show_limits", "show_mist", "show_passepartout", "passepartout_alpha", "show_safe_areas", "show_safe_center",
               "show_name", "show_sensor", "show_background_images", "background_images", "display_size", "angle", "angle_x",
               "angle_y"},
    "Material": {"diffuse_color", "metallic", "roughness", "preview_render_type", "use_preview_world", "show_transparent_back",
                 "paint_active_slot", "paint_clone_slot", "texture_paint_images", "texture_paint_slots", "is_grease_pencil",
                 "lineart"},
    "ColorManagedInputColorspaceSettings": {"is_data"},
    "PropertyGroup": set(),
}
_CYCLES_PC = {"device", "denoising_use_gpu", "denoiser", "tile_size", "use_auto_tile", "shading_system"}      # which machine renders
_SCENE = ("view_settings", "display_settings", "sequencer_colorspace_settings", "eevee", "cycles", "cycles_curves")
_OB = ("pass_index", "visible_camera", "visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter",
       "visible_shadow", "is_holdout", "is_shadow_catcher", "instance_type", "show_instancer_for_render", "lightgroup")
_COORDS = {"FLOAT": ("value", 1, np.float32), "INT": ("value", 1, np.int32), "BOOLEAN": ("value", 1, bool),
           "INT8": ("value", 1, np.int32), "FLOAT_VECTOR": ("vector", 3, np.float32), "FLOAT2": ("vector", 2, np.float32),
           "FLOAT_COLOR": ("color", 4, np.float32), "BYTE_COLOR": ("color", 4, np.float32),
           "INT32_2D": ("value", 2, np.int32), "INT16_2D": ("value", 2, np.int32), "QUATERNION": ("value", 4, np.float32)}
# the look under water (``underwater.py``) comes into the materials when the camera is under water for the first time, with the sun
# of the frame shown last; what it is made from (the settings of the sea, Weather & time, its steps) is read
UNDER = "fr_uw"
# drawn anew by the app at every frame, from settings that are read: what lies there now is the frame shown last, and it is
# not there at all before the first look. Their materials count
DRAWN = ("FR live ground", "FR coolant", "FR Chips", "FR chip", "FR moving water")
STORE = "film_files.json"         # in the app's cache folder: what this PC's files held


# how far two numbers may be apart and still be the same: places, keys and shapes (m, radians) / settings
PLACE, SETTING = (3e-5, 1e-5), (1e-7, 1e-5)               # (at least, share of the number)


class Stamp:
    def __init__(self, scene):
        self.scene = scene
        self.h = hashlib.sha256()
        self.todo: list = []                  # datablocks still to be read, in the order they were met
        self.met: set = {scene.session_uid}
        self.exact: set = set()
        self.weighted: set = set()
        self.objects: dict = {}                   # also the objects in scenes used by the film
        self.files: list = []                 # (rows of a text, files it stands for): read together at the end
        self.packed = file_marks.Packed()     # what lies inside the project
        self.places: list = []                # numbers, as arrays (``PLACE``)
        self.settings: list = []              # … (``SETTING``)
        self.names: set = set()               # what materials read from an object ("Attribute" of an object)
        self.props: dict = {}                 # type -> what is read of it
        from . import clash
        self.cut = clash.workpieces(scene)

    def add(self, *vals) -> None:
        self.h.update(repr(vals).encode("utf-8", "replace"))

    def num(self, x: float) -> str:
        self.settings.append(x)
        return "#"

    def flat(self, v) -> list:
        out = []
        for x in v:
            out.append(self.flat(x) if hasattr(x, "__len__") and not isinstance(x, (str, bytes)) else
                       self.num(x) if isinstance(x, float) else x)
        return out

    def place(self, values) -> str:
        self.places.append(np.asarray(values, dtype=np.float32).ravel())
        return f"#{len(self.places[-1])}"

    # -- any piece of Blender's data -----------------------------------------------------------------------------------

    def props_of(self, cls) -> list:
        """(name, type, is it a list, a file's path) of what counts of a type."""
        rna = cls.bl_rna
        got = self.props.get(rna.as_pointer())       # (not by name: every node group has a Socket_1 of its own)
        if got is not None:
            return got
        # Blender 5.2 exposes geometry node inputs as Socket_* property groups. Their "value" renders.
        own = isinstance(cls, bpy.types.PropertyGroup) and not rna.identifier.startswith("Socket_")
        skip, base = set(), rna
        while base is not None:
            skip |= SKIP.get(base.identifier, set())
            base = base.base
        got = []
        for p in rna.properties:
            n = p.identifier
            if n == "rna_type" or n in skip or n.startswith(("bl_", "select", "active_", "is_active")):
                continue
            if own and (n in NOT_ROW or f"{rna.identifier}.{n}" in NOT_ROW or n.endswith(("_index", "_u", "_u_i"))
                        or n.startswith("print_")):
                continue
            if rna.identifier == "CyclesRenderSettings" and (n in _CYCLES_PC or n.startswith(("preview_", "use_preview", "debug_"))):
                continue
            if p.type in ("POINTER", "COLLECTION"):
                got.append((n, p.type, False, False))
            elif not p.is_readonly:
                got.append((n, p.type, bool(getattr(p, "is_array", False) and p.array_length),
                            p.type == "STRING" and p.subtype == "FILE_PATH"))
        self.props[rna.as_pointer()] = got
        return got

    def plain(self, x, depth: int = 0, seen=None, leave=()):
        """``x`` as plain data; a datablock by its name (and it is read too)."""
        from . import queue
        seen = set() if seen is None else seen
        me = (x.as_pointer(), x.bl_rna.identifier)
        if depth > 9 or me in seen:
            return "…"
        seen.add(me)
        out = [x.bl_rna.identifier]
        for n, kind, many, is_file in self.props_of(x):
            if n in leave:
                continue
            try:
                v = getattr(x, n)
            except (AttributeError, RuntimeError, TypeError):
                continue
            if v is None:
                continue
            if kind == "POINTER":
                v = self.block(v) if isinstance(v, bpy.types.ID) else self.plain(v, depth + 1, seen)
            elif kind == "COLLECTION":
                v = [self.block(y) if isinstance(y, bpy.types.ID) else self.plain(y, depth + 1, seen) for y in v
                     if isinstance(y, bpy.types.bpy_struct)]
            elif is_file:
                if v:
                    self.file(v, x)
                v = bool(v)
            elif many:
                v = self.flat(v)
            elif kind == "FLOAT":
                v = self.num(v)
            elif kind == "ENUM" and isinstance(v, set):
                v = sorted(v)
            elif kind == "STRING":
                v = queue._as_said(v)
            out.append((n, v))
        return out

    def block(self, idb) -> tuple:
        if idb is None:
            return ()
        if not isinstance(idb, (bpy.types.Screen, bpy.types.Text, bpy.types.Sound, bpy.types.Brush,
                                bpy.types.WindowManager, bpy.types.WorkSpace, bpy.types.Action)):
            if idb.session_uid not in self.met:
                self.met.add(idb.session_uid)
                self.todo.append(idb)
        return type(idb).__name__, _name(idb)

    # -- files --------------------------------------------------------------------------------------------------------

    def file(self, path: str, owner, base=None) -> None:
        """What the file(s) hold that ``path`` stands for; a file that is not there: its path, as the project says it."""
        from . import queue, server_link
        full = os.path.normpath(bpy.path.abspath(path, library=getattr(base, "library", None)))
        files = server_link._files_of(full, owner)
        # (a row of pictures: which number holds what – their names are cut short on the server)
        self.files.append(("files", files, _numbers(os.path.basename(full), files)) if files else ("not there", os.path.basename(str(queue._as_said(path))), ()))

    def end_files(self) -> None:
        from . import ops_import
        self.add(self.packed.end())
        try:
            store = os.path.join(ops_import.cache_root(), STORE)
        except OSError:
            store = ""
        marks = file_marks.of_files([f for kind, fs, _n in self.files if kind == "files" for f in fs], store)
        for kind, files, numbers in self.files:
            if kind != "files":
                self.add(kind, files)
                continue
            self.add("files", sorted((n, marks[f]) for n, f in zip(numbers, files)))

    # -- datablocks ---------------------------------------------------------------------------------------------------

    def read(self, idb) -> None:
        kind = type(idb).__name__
        self.add(kind, _name(idb))
        if isinstance(idb, bpy.types.Scene):
            self.scene_data(idb)
            return
        if isinstance(idb, bpy.types.Image):
            self.image(idb)
        elif isinstance(idb, bpy.types.Mesh):
            self.mesh(idb)
        elif isinstance(idb, bpy.types.Object):         # one that is not in the scene itself: an instance's source
            if idb.type == "MESH" and self.is_given(idb):
                self.exact.add(idb.data.session_uid)
            self.object(idb)
        elif isinstance(idb, bpy.types.Collection):
            self.add(idb.hide_render, [self.block(o) for o in idb.objects], [self.block(c) for c in idb.children],
                     self.flat(idb.instance_offset))
        elif isinstance(idb, bpy.types.NodeTree):
            self.tree(idb)
        elif isinstance(idb, bpy.types.VectorFont):
            if idb.packed_file is not None:
                self.packed.add(idb.packed_file.data)
            elif idb.filepath != "<builtin>":
                self.file(idb.filepath, idb, idb)
        elif isinstance(idb, bpy.types.Curves) or isinstance(idb, bpy.types.PointCloud):
            self.attributes(idb, exact=False)
        elif isinstance(idb, bpy.types.Curve):
            self.curve(idb)
        else:
            tree = getattr(idb, "node_tree", None)
            self.add(self.plain(idb, leave=("node_tree",)))
            if tree is not None:
                self.tree(tree)
        self.keys(idb)

    def tree(self, nt) -> None:
        self.keys(nt)
        for n in nt.nodes:
            if n.bl_idname == "NodeFrame" or n.name.startswith(UNDER):
                continue
            self.add(n.bl_idname, "" if n.name == "fr_sun" else self.plain(n))         # (the sun of the frame shown last)
            if n.bl_idname == "ShaderNodeAttribute" and n.attribute_type != "GEOMETRY":
                self.names.add(n.attribute_name)
        self.add([(k.from_node.name, k.from_socket.identifier, k.to_node.name, k.to_socket.identifier, k.is_muted)
                  for k in nt.links if not (k.from_node.name.startswith(UNDER) or k.to_node.name.startswith(UNDER))])

    def image(self, im) -> None:
        u = im.colorspace_settings
        self.add(im.source, u.name, im.alpha_mode, im.use_view_as_render, im.use_deinterlace, im.use_half_precision,
                 [t.number for t in im.tiles])
        if im.source in ("VIEWER",):
            return
        if im.packed_files:
            for p in im.packed_files:
                if p.packed_file is not None:
                    self.packed.add(p.packed_file.data)
                self.add("in the project", p.packed_file is not None)
        elif im.filepath and im.source != "GENERATED":
            self.file(im.filepath, im, im)
        else:
            self.add(im.generated_type, tuple(im.size), im.is_float, self.flat(im.generated_color))
        # Unsaved paint can supersede both the file and its packed copy. Clean files need no decoding.
        if im.is_dirty and (n := len(im.pixels)):
            pixels = np.empty(n, np.float32)
            im.pixels.foreach_get(pixels)
            self.add("pixels", tuple(im.size), im.channels)
            self.h.update(pixels)

    def mesh(self, me) -> None:
        self.add(len(me.vertices), len(me.edges), len(me.loops), len(me.polygons))
        if len(me.uv_layers) > 1:
            self.add("render UV", [uv.name for uv in me.uv_layers if uv.active_render])
        if me.session_uid in self.weighted:
            for v in me.vertices:
                if v.groups:
                    self.add(v.index, [(g.group, g.weight) for g in v.groups])
        self.attributes(me, exact=me.session_uid in self.exact)
        self.shape_keys(me)
        self.add([self.block(m) for m in me.materials])

    def shape_keys(self, data) -> None:
        """A key can change the shape without moving any point of the base mesh or curve."""
        keys = data.shape_keys
        if keys is None:
            return
        self.add(keys.use_relative, self.num(keys.eval_time) if not keys.use_relative else None)
        for k in keys.key_blocks:
            self.add(k.name, self.num(k.value), k.mute, k.relative_key.name, k.vertex_group,
                     (k.interpolation, self.num(k.frame)) if not keys.use_relative else None, len(k.data))
            if isinstance(data, bpy.types.Mesh):
                points = np.empty(3 * len(k.data), np.float32)
                k.data.foreach_get("co", points)
                self.h.update(points)
            else:                                         # curves can mix plain points and Bezier handles
                self.add([self.plain(p) for p in k.data])
        self.keys(keys)

    def geometry(self, values, exact=False) -> None:
        # Keep small rebuilt shapes tolerant of rounding. Comparing large arrays
        # exactly can cost a rerender, but never overlooks a changed point.
        if exact or values.size >= 100_000:
            if not exact:
                self.add("exact", values.size)
            self.h.update(values)
        else:
            self.add(self.place(values))

    def attributes(self, me, exact: bool) -> None:
        for at in me.attributes:
            if at.name.startswith((".select", ".hide", ".vs", ".es", ".pn", ".uv_select", ".sculpt")):
                continue
            if at.name == "fr_wet" or not exact and at.name.startswith("."):    # (wet by the frame shown last; its edges)
                continue
            n = len(at.data)
            self.add(at.name, at.domain, at.data_type, n)
            how = _COORDS.get(at.data_type)
            if how is None or not n:
                continue
            a = np.empty(n * how[1], how[2])
            at.data.foreach_get(how[0], a)
            self.geometry(a, exact)
        if exact and len(me.polygons):
            a = np.empty(len(me.polygons), np.int32)
            me.polygons.foreach_get("loop_start", a)
            self.h.update(a.tobytes())

    def curve(self, cu) -> None:
        self.add(self.plain(cu, leave=("splines", "shape_keys")))
        self.shape_keys(cu)
        for sp in cu.splines:
            self.add(self.plain(sp, leave=("points", "bezier_points")), len(sp.points), len(sp.bezier_points))
            for rows, name, w in ((sp.points, "co", 4), (sp.points, "radius", 1), (sp.bezier_points, "co", 3),
                                  (sp.bezier_points, "handle_left", 3), (sp.bezier_points, "handle_right", 3),
                                  (sp.bezier_points, "radius", 1)):
                if len(rows):
                    a = np.empty(len(rows) * w, np.float32)
                    rows.foreach_get(name, a)
                    self.geometry(a)

    def keys(self, idb) -> None:
        """Its keys, the film's and the user's own, and its drivers. Read from here, not from the list of actions: which one of
        "Bit.001" and "Bit.002" belongs to which part changes from one Build to the next."""
        from . import film_check, queue
        ad = getattr(idb, "animation_data", None)
        if ad is None:
            return
        if ad.action is not None:
            slot = getattr(ad, "action_slot", None)
            bags = [list(b.fcurves) for la in ad.action.layers for st in la.strips for b in st.channelbags
                    if slot is not None and b.slot_handle == slot.handle]
            self.curves(bags or queue._fcurves(ad.action))
        for tr in ad.nla_tracks:
            if not tr.mute:
                for st in tr.strips:
                    self.add(st.name, st.mute, self.num(st.frame_start), self.num(st.frame_end), self.num(st.scale), self.num(st.repeat),
                             st.blend_type, st.extrapolation, st.use_auto_blend, self.num(st.blend_in), self.num(st.blend_out),
                             st.use_animated_influence, self.num(st.influence))
                    self.curves([st.fcurves])
                    if st.action is not None:
                        self.curves(queue._fcurves(st.action))
        if len(ad.drivers):                             # (an empty holder comes and goes with an open and a save)
            for fc in ad.drivers:
                if not fc.data_path.startswith(f'nodes["{UNDER}'):
                    self.add(film_check._driver_text(fc), fc.mute, [self.plain(v) for v in fc.driver.variables])

    def curves(self, bags) -> None:
        for bag in bags:
            for fc in bag:
                if fc.sampled_points:
                    samples = np.empty(2 * len(fc.sampled_points), np.float32)
                    fc.sampled_points.foreach_get("co", samples)
                    self.add("samples", self.place(samples))
                n = len(fc.keyframe_points)
                co = np.empty(2 * n, np.float32)
                fc.keyframe_points.foreach_get("co", co)
                self.add(fc.data_path, fc.array_index, fc.extrapolation, fc.mute, self.place(co),
                         [k.interpolation for k in fc.keyframe_points])
                for k in fc.keyframe_points:
                    if k.interpolation not in ("LINEAR", "CONSTANT", "BEZIER"):
                        self.add(k.easing)
                        if k.interpolation == "BACK":
                            self.add(self.num(k.back))
                        elif k.interpolation == "ELASTIC":
                            self.add(self.num(k.amplitude), self.num(k.period))
                if any(k.interpolation == "BEZIER" for k in fc.keyframe_points):
                    for side in ("handle_left", "handle_right"):
                        co = np.empty(2 * n, np.float32)
                        fc.keyframe_points.foreach_get(side, co)
                        self.add(self.place(co))
                if len(fc.modifiers):
                    self.add([self.plain(m) for m in fc.modifiers])

    # -- objects ------------------------------------------------------------------------------------------------------

    def where(self, ob) -> str:
        """Its place; not a helper point of the app's own: "FR lamp eye" stays where it was looked from last."""
        if ob.type == "EMPTY" and ob.name.startswith("FR "):
            return ""
        return self.place([x for row in self.world(ob)[:3] for x in row])

    @staticmethod
    def world(ob):
        """A hidden part's ``matrix_world`` is the one of when it was seen last."""
        return logic.world(ob) if ob.hide_viewport else ob.matrix_world

    def object(self, ob) -> None:
        self.add(_name(ob), ob.type, ob.hide_render, _name(ob.data) if ob.data else "",
                 [_name(sl.material) if sl.material else "" for sl in ob.material_slots],
                 self.where(ob), [getattr(ob, n) for n in _OB], self.flat(ob.color))
        if ob.type == "MESH" and ob.vertex_groups:
            self.add([g.name for g in ob.vertex_groups])
            self.weighted.add(ob.data.session_uid)
        if ob.parent:
            self.add(self.block(ob.parent), ob.parent_type, ob.parent_bone, tuple(ob.parent_vertices),
                     self.place(ob.matrix_parent_inverse))
        for sl in ob.material_slots:
            if sl.material is not None:
                self.block(sl.material)
        if ob.data is not None:
            self.block(ob.data)
        if ob.instance_collection is not None:
            self.add(self.block(ob.instance_collection))
        if len(ob.modifiers):
            self.add([self.plain(m) for m in ob.modifiers if m.show_render])
        if len(ob.constraints):
            self.add([self.plain(c) for c in ob.constraints])
        if len(ob.particle_systems):
            self.add([(self.block(p.settings), p.seed) for p in ob.particle_systems])
        if ob.animation_data is not None:
            self.keys(ob)

    def collections(self, root, obs) -> None:
        """Track all paths to an object, including an ordinary link alongside a hidden one. Use the same stable order as
        the objects themselves, leaving out things drawn anew each frame."""
        rows = [(root, ())]
        paths = {}
        while rows:
            lc, path = rows.pop()
            flags = (lc.exclude, lc.holdout, lc.indirect_only, lc.collection.hide_render)
            if any(flags):
                path += ((lc.name, flags),)
            paths.setdefault(path, []).append(lc.collection)
            rows.extend((child, path) for child in lc.children)
        if len(paths) == 1 and () in paths:              # every path renders normally
            return
        order = {ob.session_uid: i for i, ob in enumerate(obs)}
        for path, collections in sorted(paths.items()):
            self.add(path, sorted({order[o.session_uid] for col in collections for o in col.objects if o.session_uid in order}))

    # -- all of it ----------------------------------------------------------------------------------------------------

    def run(self, setup: dict) -> str:
        from . import queue
        sc, r = self.scene, self.scene.render
        self.add("v2", setup["frames"], setup["quality"], r.resolution_x, r.resolution_y, setup.get("composite"),
                 self.flat(setup.get("color", ())))
        self.add(sorted((k, str(queue._as_said(v))) for k, v in queue._scene_settings(sc.fresing)
                        if k not in ("hdri_path", "light_hdri_path")))
        from . import units_choice
        from ..core import units
        for choice in (units.current(), units_choice.output_choice(sc)):          # (numbers in labels, the depth scale)
            self.add(sorted((k, str(v)) for k, v in choice.as_units().items() if k not in ("name", "level")))
        self.app(setup["anim"])
        sc.frame_set(1)
        self.scene_data(sc)
        done = 0
        while done < len(self.todo):                       # (what is read can name more)
            idb = self.todo[done]
            done += 1
            if idb.session_uid not in self.objects:
                self.read(idb)
        names = sorted(self.names)
        if names:
            for ob in self.objects.values():
                got = [(n, self.flat([v])) for n in names if (v := ob.get(n)) is not None]
                if got:
                    self.add(_name(ob), got)
        self.end_files()
        return pack(self.h.hexdigest(), self.places, self.settings)

    def scene_data(self, sc) -> None:
        """Also follow scenes used by Render Layers and scene strips. block() breaks cycles."""
        r = sc.render
        obs = sorted((o for o in sc.objects if o.type != "SPEAKER" and not o.name.startswith(DRAWN)), key=_order)
        self.exact.update(o.data.session_uid for o in obs if o.type == "MESH" and self.is_given(o))
        self.met.update(ob.session_uid for ob in obs)
        for ob in obs:
            self.objects[ob.session_uid] = ob
            self.object(ob)
        for m in sorted((m for m in bpy.data.materials if m.name.startswith(DRAWN) and m.users), key=lambda m: m.name):
            self.block(m)
        self.add(sc.camera.name if sc.camera is not None else "", self.block(sc.world), self.block(sc.compositing_node_group),
                 self.plain(r))
        for n in _SCENE:
            if getattr(sc, n, None) is not None:
                self.add(n, self.plain(getattr(sc, n), leave=("gi_cache_info",)))
        if r.use_sequencer and sc.sequence_editor is not None:
            self.add(self.plain(sc.sequence_editor, leave=("sequences_all", "strips_all")))
        for marker in sc.timeline_markers:
            if marker.camera:
                self.add(marker.frame, self.block(marker.camera))
        self.keys(sc)
        for vl in sc.view_layers:
            self.add(vl.use, self.plain(vl, leave=("objects", "depsgraph", "layer_collection", "has_export_collections")))
            self.collections(vl.layer_collection, obs)

    def is_given(self, ob) -> bool:
        """A shape that comes from the model or the user, not one the app works out anew: read point by point."""
        from . import build
        if ob.name in self.cut:
            return False
        return ob.get(build.PROP_KIND) == "part" or not any(k.startswith("fr_") for k in ob.keys())

    def app(self, anim) -> None:
        """The app's own settings, for what only shows in a later frame."""
        from . import gcode, sea_detail
        s = self.scene.fresing
        for n, kind, many, is_file in self.props_of(s):
            if n in NOT_PICTURE or n.startswith(NOT_PICTURE_START):
                continue
            v = getattr(s, n)
            if kind == "COLLECTION":
                self.add(n, [self.plain(x) for x in v])
            elif kind == "POINTER":
                if v is not None:
                    self.add(n, self.block(v) if isinstance(v, bpy.types.ID) else self.plain(v))
            elif is_file:
                if v:
                    self.file(v, None)
            else:
                self.add(n, self.flat(v) if many else self.num(v) if kind == "FLOAT" else v)
        steps = repr([self.plain(b) for b in anim.blocks if b.enabled])
        self.add([str(getattr(anim, n)) for n in FILM], steps)
        for n in ("poses", "visibility_sets", "shots"):
            self.add(n, [self.plain(x) for x in getattr(s, n) if x.name == anim.start_shot or repr(x.name) in steps])
        for g, name, key in [(b, b.gcode_file, gcode.PROGRAM_ABS) for b in anim.blocks if b.enabled] + \
                [(s.cnc, s.cnc.tool_table, gcode.TABLE_ABS)]:
            if name:                                               # (found where it lay when it was read last, too)
                self.file(gcode.file_path(name, g.get(key, "")) or name, None)
        self.add("fine sea", os.path.basename(use[1]) if (use := sea_detail.in_use(self.scene)) else "")


def _numbers(name: str, files: list) -> list:
    """Which picture of a row, or which tile, each file is (its name may be cut short on the server)."""
    names = [os.path.basename(f) for f in files]
    if len(files) < 2:
        return [""] * len(files)
    if tile := next((t for t in TILES if t in name), ""):
        a, b = name.split(tile, 1)
        return [n[len(a):len(n) - len(b)] for n in names]
    found = [re.findall(r"\d+", os.path.splitext(n)[0]) for n in names]
    return [f[-1].lstrip("0") if f else n for f, n in zip(found, names)]


def _name(idb) -> str:
    """Its name; what the app makes anew for every render ("FR ground tuft 0.001", "FR live ground 25") without its number:
    which piece gets which changes from one render to the next."""
    if not idb.name.startswith("FR "):
        return idb.name
    return re.sub(r"(\.\d{3,}| \d+)+$", "", idb.name).encode()[:55].decode("utf-8", "ignore")      # (a long one is cut for it)


def _order(ob) -> tuple:
    """The parts by name; the app's own pieces with a number by where they lie."""
    n = _name(ob)
    return (n, "") if n == ob.name else (n, "", *(round(x, 2) + 0.0 for x in Stamp.world(ob).translation), len(getattr(ob.data, "vertices", ())),
                                         ob.name)


def pack(names: str, places: list, settings: list) -> str:
    """One line: the sum of the names, then both lists of numbers."""
    def text(a):
        return base64.b64encode(zlib.compress((a + 0.0).tobytes(), 6)).decode()
    a = np.concatenate(places) if places else np.zeros(0, np.float32)
    return f"v2 {names} {text(a)} {text(np.array(settings, dtype=np.float32))}"


def same(a: str, b: str) -> bool:
    """Two of these texts mean the same pictures."""
    if a == b:
        return True
    x, y = a.split(" "), b.split(" ")
    if len(x) != 4 or len(y) != 4 or x[:2] != y[:2]:
        return False
    try:
        for p, q, (least, share) in zip(x[2:], y[2:], (PLACE, SETTING)):
            p, q = (np.frombuffer(zlib.decompress(base64.b64decode(k)), dtype="<f4") for k in (p, q))
            if p.shape != q.shape or not np.allclose(p, q, rtol=share, atol=least, equal_nan=True):
                return False
    except (ValueError, zlib.error):
        return False
    return True


def of(scene, setup: dict) -> str:
    return Stamp(scene).run(setup)
