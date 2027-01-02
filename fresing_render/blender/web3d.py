"""Web 3D model (task 0099): export the machine as one ``.glb`` with its looks baked to textures, plus a viewer page.

How a look becomes a glTF material
----------------------------------
Every material of a visible part has one Principled BSDF. Each of its inputs Base Color, Alpha, Roughness, Metallic,
Normal and Coat Normal is either a number (-> a glTF factor) or fed by nodes. A fed input is a *source*; its
*signature* is a hash of the nodes upstream. Sources with the same signature are baked once (every satin paint shares
one orange-peel normal map). All sources go as quads of **one** bake object into one atlas image (Cycles bakes an
object over the whole image, so one object is much faster than one per look), each quad a 0.2 m square of the look
with the source wired into an Emission shader (the normal as n * 0.5 + 0.5). A tile whose values hardly vary becomes
a factor again; the rest are made seamless and saved as JPG (PNG where the colour has holes).
A look that repeats at a size of its own (a picture material, the workshop's looks) is baked over that size instead
(task 0737, ``web3d_size.py``); its pictures carry the size as a texture transform.
Parts get box-projected UVs in their own axes (``core.web3d.box_uv``), so the texture has the renders' scale and moves
with the part. Decals are baked one by one on their own UVs.

The project is not changed: the bake uses its own scene, object, materials and image, removed at the end; meshes are
read, never given a UV layer.
"""

from __future__ import annotations

import copy
import functools
import hashlib
import importlib
import json
import math
import os
import re
import tempfile
import time

import bpy
import mathutils
import numpy as np

from ..core import web3d as core
from ..core.picture_file import write_whole
from ..core import web3d_keys as keys_core
from ..core import web3d_tubes as tubes_core
from . import build, decals

SOCKETS = {"color": "Base Color", "alpha": "Alpha", "rough": "Roughness", "metal": "Metallic", "normal": "Normal",
           "coat_normal": "Coat Normal"}
KIND = {"color": "color", "alpha": "value", "rough": "value", "metal": "value", "normal": "normal",
        "coat_normal": "normal"}
BAKE_SAMPLES = 4
PROBE = 48                     # px of the quick first bake that finds the inputs that are one number
BAKE_NAME = "FR web bake"
LIGHT_JPG = 90                 # JPG quality of the baked-light atlases (task 0107)
LONG_BAKE_S = 120.0            # task 0742: a light bake estimated longer than this turns the line orange and asks


def long_bake(seconds: float) -> bool:
    """Task 0742: the estimated light bake is long enough to ask before Export (and to say so when no one is asked)."""
    return float(seconds or 0.0) > LONG_BAKE_S


def long_bake_line(seconds: float, gpu: bool = False) -> str:
    """Task 0742: the one plain line an export with no one to ask (a script, a job) writes before a long bake."""
    from . import lightbake
    where = "graphics card" if gpu else "processor"
    return (f"The light bake takes {lightbake.duration(seconds)} on this PC's {where} (estimate): baked anyway, "
            f"no one to ask. Pass light=\"LIVE\" for a quick export")
_RUN: dict = {}
_SKIP_PROPS = {"name", "label", "location", "location_absolute", "width", "height", "dimensions", "select",
               "show_options", "show_preview", "hide", "show_texture", "color", "use_custom_color", "parent",
               "is_active_output", "color_tag", "warning_propagation", "bl_idname", "bl_label", "bl_description",
               "bl_icon", "bl_static_type", "bl_width_default", "bl_width_min", "bl_width_max",
               "bl_height_default", "bl_height_min", "bl_height_max", "type", "internal_links", "rna_type",
               "inputs", "outputs", "image_user", "texture_mapping", "color_mapping"}


def runtime(scene) -> dict:
    return _RUN.setdefault(scene.name, {})


# task 0189 (0183 row 17): the panel's estimates walked every part at every draw (45–60 ms on the small demo). They
# are kept until something changes: a counter that every depsgraph update, undo, redo and file load raises.
# Task 0430 (0414 point 1): a click that only selects (or hides with H) still cost ~80 ms – every click is a depsgraph
# update. An update that only touches the scene itself, with nothing moved, reshaped or reshaded, raises ``_SELECTS``
# instead; then only the shown objects are compared (``_shown_version``), not every part's looks and mesh.
_CHANGES = [0]
_SELECTS = [0]


def _only_selection(depsgraph) -> bool:
    """True for an update that can only have changed what is selected, active or hidden in the view layer: the scene
    alone, ONE entry without a transform, geometry or shading flag (``handlers._only_selection``'s rule, task 0556 –
    task 0718, 0669 G9: it no longer reads ``u.id`` of every entry, 4 / ~18 ms an update at 25k / 100k objects). An
    update without any entry (a Python change of a material or a mesh in Blender as a module) is a change. Task 0875b:
    only the first two entries are asked for – ``len`` lets Blender count them all, 10 ms per Hide on 25,000 objects –;
    ``id_type_updated("OBJECT")`` is no answer: Blender says yes for a plain selection too."""
    # Even starting Blender's iterator can cost several ms on a move in a large project.
    # A rename (one unflagged object) must invalidate the export estimates too.
    changed = getattr(depsgraph, "id_type_updated", None)
    if changed and (not changed("SCENE") or changed("COLLECTION")):
        return False
    from . import handlers
    return handlers._only_selection(depsgraph)


@bpy.app.handlers.persistent
def _changed(*args) -> None:
    dg = args[1] if len(args) > 1 else None
    if isinstance(dg, bpy.types.Depsgraph) and _only_selection(dg):
        _SELECTS[0] += 1
    else:
        _CHANGES[0] += 1


def _shown_names(scene) -> tuple:
    """The names of the objects shown in the view (what ``objects`` asks with ``visible_get``), in one cheap call."""
    ctx = bpy.context
    if getattr(ctx, "scene", None) == scene and getattr(ctx, "view_layer", None) is not None:
        try:
            return tuple(ob.name for ob in ctx.visible_objects)
        except AttributeError:                 # a context without the list
            pass
    return tuple(ob.name for ob in scene.objects if _visible(ob))


def _shown_version(scene) -> int:
    """Task 0430: a number that changes when the set of shown objects changes, worked out again only after an update
    that ``_changed`` took for a selection (a click, H, Show only) – ~0.2 ms on 1,000 objects."""
    rt = runtime(scene)
    k = (_CHANGES[0], _SELECTS[0])
    if rt.get("shown_at") != k:
        rt["shown_at"] = k
        names = _shown_names(scene)
        if rt.get("shown") != names:
            rt["shown"] = names
            rt["shown_ver"] = rt.get("shown_ver", 0) + 1
    return rt.get("shown_ver", 0)


def _memo(scene, name: str) -> dict:
    """Task 0430: a dict kept while ``_CHANGES`` stays the same (frame changes and clicks keep it): per material and
    per mesh answers of the estimates. Plain values only, keyed by names."""
    rt = runtime(scene)
    if rt.get(name + "_at") != _CHANGES[0]:
        rt[name + "_at"] = _CHANGES[0]
        rt[name] = {}
    return rt[name]


_HANDLERS = ("depsgraph_update_post", "undo_post", "redo_post", "load_post")


def register() -> None:
    for name in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        if _changed not in lst:
            lst.append(_changed)


def unregister() -> None:
    for name in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        while _changed in lst:
            lst.remove(_changed)
    _RUN.clear()


def _playing() -> bool:
    scr = getattr(bpy.context, "screen", None)
    return bool(scr is not None and scr.is_animation_playing)


def _kept(scene, name: str, key: tuple, make):
    """``make()`` once per change of the scene (``_CHANGES``), the frame shown, the shown objects (task 0430) and
    ``key``; the result is kept in the scene's runtime under ``name``. Results only: never a Blender object (undo
    replaces them). While the animation plays, a new frame alone keeps the last result (task 0430: ~10 ms a frame on
    the small demo); it is worked out once the animation stops."""
    rt = runtime(scene)
    full = (_CHANGES[0], scene.frame_current, _shown_version(scene)) + tuple(key)
    old = rt.get(name + "_key")
    if old != full:
        if old is not None and old[0] == full[0] and old[2:] == full[2:] and _playing():
            return rt[name]
        rt[name] = make()
        rt[name + "_key"] = full
    return rt[name]


def settings(scene):
    return scene.fresing.web3d


# ---------------------------------------------------------------------------
# what goes in
# ---------------------------------------------------------------------------

def _visible(ob) -> bool:
    try:
        return bool(ob.visible_get())
    except RuntimeError:                       # not in the view layer
        return False


@functools.lru_cache(maxsize=None)
def _hook_modules(line: str) -> tuple:
    from . import registry
    return tuple(registry.declaring(rf"^{line}\s*[:=]"))


def hooks(line: str) -> list:
    """Task 0735: what the modules of ``blender/`` declare for the page, found by name (nothing to edit here):

    ``WEB_PARTS = web_objects``  ``fn(scene) -> objects`` the module draws that belong on the page as parts. Hidden
                                 ones, empties and meshes without faces are left out here, one named twice goes once.
    ``WEB_LEFT = web_left_out``  ``fn(scene) -> [text]`` what belongs to a shown thing but cannot go along, by name
                                 ("the slings of Beam in tandem"): the export's result line says it."""
    return [getattr(importlib.import_module(f"{__package__}.{name}"), line) for name in _hook_modules(line)]


def shown_name(ob) -> str:
    """The name a click on the page shows for ``ob``: the part's own, an app-made object's without its "FR " ("Sling
    Pump skid A", task 0735). The file's node names stay the objects' own."""
    name = str(ob.get(build.PROP_NAME) or ob.name)
    return name[3:4].upper() + name[4:] if name.startswith("FR ") and len(name) > 3 else name


def objects(scene) -> tuple[list, list]:
    """(parts, decal objects) shown in the view: hidden parts and Show only are respected."""
    parts = [ob for ob in build.iter_parts(scene)
             if _visible(ob) and ob.data is not None and len(ob.data.polygons)]
    from . import welds                        # task 0319: the beads; task 0369: their ripples and finish baked along
    parts += welds.web_objects(scene)          # their own UVs (``weld_heats``: the heat-zone strips beside them)
    marks = [ob for ob in scene.objects
             if decals.is_decal(ob) and ob.type == "MESH" and _visible(ob) and ob.data is not None
             and len(ob.data.polygons) and ob.data.uv_layers]
    # task 0735 (0613a began it): what a function draws itself – a lift's load box, slings, shackles, spreader, the
    # reeved rope's sheaves – goes on the page as parts: they ride on the joints / the hang like any part
    have = set(parts)
    for fn in hooks("WEB_PARTS"):
        for ob in fn(scene):
            if ob not in have and ob.type == "MESH" and ob.data is not None and len(ob.data.polygons) and _visible(ob):
                have.add(ob)
                parts.append(ob)
    from . import ops_screen_video             # task 0579b3: a screen goes on the page like a decal (its still)
    marks += ops_screen_video.web_objects(scene)
    return parts, marks


def weld_heats(scene) -> list:
    """Task 0369: the heat-zone strips beside the shown beads (``welds.web_objects`` gives the beads only). They go on
    the page as see-through strips with their tint, not in the baked light."""
    from . import welds
    return [ob for ob in scene.objects
            if ob.get(build.PROP_KIND) == welds.HEAT_KIND and ob.type == "MESH" and ob.data is not None
            and len(ob.data.polygons) and _visible(ob)]


def weld_kind(ob) -> str:
    """Task 0369: "bead" or "heat" for a weld object, else ""."""
    from . import welds
    k = ob.get(build.PROP_KIND)
    return "bead" if k == welds.KIND else "heat" if k == welds.HEAT_KIND else ""


def visibility_curve(ob):
    """The F-curve that shows and hides ``ob`` in a built animation ("hide_render"; tool copies, Show/Hide steps),
    None when its visibility is not keyed (task 0111)."""
    ad = ob.animation_data
    if ad is None or ad.action is None:
        return None
    try:
        from bpy_extras import anim_utils
        cb = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
    except Exception:
        return None
    return cb.fcurves.find("hide_render") if cb is not None else None


def shown_at(fc, frame: float) -> bool:
    return fc is None or fc.evaluate(frame) < 0.5


def appearing(scene, shown: list) -> list:
    """Meshes hidden now that a built animation shows at some frame (task 0111): the tool copies a tool change
    moves between spindle, arm and pots, and parts a Show step brings in. Without them a web model of a tool change
    lost its tools."""
    from . import gcode
    have = {ob.name for ob in shown}
    gear = {ob.name for fn in hooks("WEB_PARTS") for ob in fn(scene)}      # task 0735: a crane's slings fade in with it
    names = set(scene.view_layers[0].objects.keys()) if scene.view_layers else set()
    out = []
    for ob in scene.objects:
        if ob.name in have or ob.type != "MESH" or ob.data is None or not len(ob.data.polygons):
            continue
        if not (ob.get(build.PROP_KIND) == "part" or ob.get(gcode.TAG) == "tool" or ob.name in gear):
            continue
        if ob.name in names and appears(scene, ob):
            out.append(ob)
    return out


def appears(scene, ob) -> bool:
    """Is ``ob``, hidden now, shown at some frame of the built animation?"""
    if ob.hide_get():
        return False
    fc = visibility_curve(ob)
    return fc is not None and any(shown_at(fc, f) for f in range(scene.frame_start, scene.frame_end + 1))


def can_export(scene) -> str:
    """'' when an export can start, else why not (plain words)."""
    if runtime(scene).get("running"):
        return "An export is running"
    parts, _ = objects(scene)
    if not parts:
        return "No part is shown: show the model (2 Structure) first"
    return ""


def _stem(scene) -> str:
    stem = os.path.splitext(os.path.basename(bpy.data.filepath))[0]
    if not stem:
        roots = build.model_roots(scene)
        src = roots[0].get(build.PROP_SOURCE, "") if roots else ""
        stem = os.path.splitext(os.path.basename(src))[0] or "Model"
    return core.safe_name(stem) + " web 3D"


def default_path(scene) -> str:
    """The .glb – a working file in the outputs' folder (Renders); the page goes to ``default_page_path``."""
    from . import render
    return os.path.join(render.default_output_dir(scene), _stem(scene) + ".glb")


def default_page_path(scene) -> str:
    """Task 0516 (S1): the page – a finished output – in the customer folder (``render.finished_dir``)."""
    from . import render
    return os.path.join(render.finished_dir(scene), _stem(scene) + ".html")


def glb_for_page(scene, page: str) -> str:
    """The .glb of a page: in the working folder (Renders) under the page's name; next to the page when the page
    itself is in that folder (a project not saved yet, an own folder)."""
    from . import render
    name = os.path.splitext(os.path.basename(page))[0] + ".glb"
    return os.path.join(render.default_output_dir(scene), name)


def start_path(scene) -> str:
    """Where Export… starts: the last page, unless it was saved in the working folder while the project now has a
    customer folder (an export from before task 0516) – then the customer folder."""
    from . import render
    from ..core import customer as outputs
    last = settings(scene).last_html
    if last:
        folder = os.path.dirname(last)
        fin = render.finished_dir(scene)
        if not (outputs.is_customer_folder(fin) and os.path.normcase(os.path.normpath(folder)) ==
                os.path.normcase(os.path.normpath(render.default_output_dir(scene)))):
            return last
    return default_page_path(scene)


# ---------------------------------------------------------------------------
# looks
# ---------------------------------------------------------------------------

def principled(mat):
    if mat is None or mat.node_tree is None:
        return None
    nodes = [n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"]
    return nodes[0] if nodes else None


def _value(v):
    if isinstance(v, (str, set, frozenset)):
        return str(sorted(v)) if isinstance(v, (set, frozenset)) else v
    try:
        return tuple(round(float(x), 6) for x in v)
    except TypeError:
        try:
            return round(float(v), 6)
        except (TypeError, ValueError):
            return str(v)
    except ValueError:
        return str(v)


def _node_text(node, memo: dict | None = None) -> str:
    parts = [node.bl_idname]
    for p in node.bl_rna.properties:
        ident = p.identifier
        if ident in _SKIP_PROPS or p.type == "COLLECTION":
            continue
        try:
            v = getattr(node, ident)
        except AttributeError:
            continue
        if p.type == "POINTER":
            v = getattr(v, "name_full", None) if isinstance(v, bpy.types.ID) else None
            if v is None:
                continue
        parts.append(f"{ident}={_value(v)}")
    if node.type == "GROUP" and node.node_tree is not None:
        parts.append(f"tree={signature_tree(node.node_tree, memo)}")
    return "|".join(parts)


def signature_tree(nt, memo: dict | None = None) -> str:
    """A hash of a node group. ``memo`` (the caller's, as in ``signature``) keeps it: each output of a group node asks
    again. The links are read once: ``socket.links`` goes over all links of the tree at every call (task 0807d)."""
    memo = {} if memo is None else memo
    key = ("tree", nt.name_full)
    if key in memo:
        return memo[key]
    fed: dict = {}
    for l in nt.links:
        fed.setdefault(l.to_node.name, []).append(f"{l.to_socket.identifier}<{l.from_node.name}.{l.from_socket.identifier}")
    text = ";".join(sorted(_node_text(n, memo) + ">" + ",".join(sorted(fed.get(n.name, ()))) for n in nt.nodes))
    memo[key] = hashlib.sha1(text.encode()).hexdigest()[:16]
    return memo[key]


def signature(sock, memo: dict | None = None) -> str:
    """A hash of everything that feeds this output socket: equal hashes give equal pictures."""
    memo = {} if memo is None else memo
    key = (sock.node.name, sock.identifier)
    if key in memo:
        return memo[key]
    node = sock.node
    parts = [_node_text(node, memo), "out=" + sock.identifier]
    for inp in node.inputs:
        if not inp.enabled and not inp.is_linked:
            continue
        if inp.is_linked:
            link = inp.links[0]
            parts.append(f"{inp.identifier}<{signature(link.from_socket, memo)}")
        elif hasattr(inp, "default_value"):
            parts.append(f"{inp.identifier}={_value(inp.default_value)}")
    h = hashlib.sha1("\n".join(parts).encode()).hexdigest()[:20]
    memo[key] = h
    return h


def is_pack_material(mat) -> bool:
    """Task 0364: a material of the Fresing assets pack – it holds a pack group, or a pack picture (a decal)."""
    if mat is None:
        return False
    from . import assets, assets_looks
    try:
        if assets_looks.pack_trees(mat):
            return True
        nt = getattr(mat, "node_tree", None)
        return any(getattr(n, "image", None) is not None and assets.stamp_of(n.image).get("id")
                   for n in (nt.nodes if nt is not None else ()))
    except Exception:  # noqa: BLE001
        return False


def _lamp_level(ob, mat) -> float | None:
    """Task 0836a: how far a vehicle's lamps with this material are on (None: no lamp)."""
    if not mat.get("fr_lamp"):
        return None
    from . import lamps
    return lamps.web_level(ob, mat)


def look_key(ob, mat) -> str:
    """The name a material goes by here: a lamp's look also depends on the vehicle's own state."""
    v = _lamp_level(ob, mat)
    return mat.name if v is None else f"{mat.name} {v:g}"


def _sur():
    from . import surroundings
    return surroundings


class Look:
    """One Blender material read for the web: each channel a number or a source to bake."""

    def __init__(self, mat, decal: bool = False, lamp: float | None = None):
        self.mat = mat
        self.decal = decal
        self.own = False                       # task 0161: baked on the part's own UVs (not tiled, not a decal)
        self.weld = ""                         # task 0369: "bead" / "heat": a strip along the weld's own UVs
        self.weld_fade = 0.0                   # task 0382: a heat zone fades out over this many metres at a seam's end
        key = str(mat.get("fr_env", "")) if mat is not None else ""      # task 0852n: a hall's walls, its floor
        self.one_sided, self.keep = key in _sur().ONE_SIDED, key in _sur().NEVER_IN_THE_WAY
        self.bsdf = principled(mat)
        self.const: dict = {}
        self.src: dict = {}                    # channel -> tile key
        self.extra: dict = {}
        self.file_image = None                 # task 0117: a mesh model's own picture, exported as it is
        self.tile = None                       # task 0737: a size of its own (core/web3d_size.Tile), not 20 cm
        self.finish = ""                       # task 0274: a finish too fine for a 0.2 m tile goes as its average
        b = self.bsdf
        if lamp is not None:                   # task 0836a: a lamp glows as far as it is on, and lights nothing
            from . import lamps
            n = lamps.web_numbers(mat, lamp)
            self.extra = {k: n[k] for k in ("emission", "emission_strength") if k in n}
            self.const = {k: v for k, v in n.items() if k not in self.extra}
            return
        if b is None:
            c = tuple(mat.diffuse_color) if mat is not None else (0.8, 0.8, 0.8, 1.0)
            self.const = {"color": c[:3], "alpha": c[3], "rough": float(getattr(mat, "roughness", 0.5)),
                          "metal": float(getattr(mat, "metallic", 0.0))}
            return
        memo: dict = {}
        from . import condition
        for ch, name in SOCKETS.items():
            sock = b.inputs.get(name)
            if sock is None:
                continue
            if sock.is_linked and not sock.links[0].is_muted:
                fed, sock = condition.before(sock)      # task 0848: a worn machine's look without the wear (its own tone
                if fed is not None:                     # comes from ``web_tone``: a flat tile knows no part)
                    self.src[ch] = ("decal:" + mat.name if decal else "") + KIND[ch] + ":" + signature(fed, memo)
                    continue
            if ch in ("normal", "coat_normal"):
                continue
            v = sock.default_value
            self.const[ch] = tuple(v)[:3] if ch == "color" else float(v)

        def num(name, default=0.0):
            s = b.inputs.get(name)
            if s is not None and s.is_linked:
                fed, s = condition.before(s)
                return default if fed is not None else float(s.default_value)
            return float(s.default_value) if s is not None else default

        if mat is not None and mat.get("fr_file_material") and "color" in self.src:
            found = _file_picture(b)
            if found is not None:
                self.file_image, factor = found
                self.src.pop("color")
                self.const["color"] = factor
                for ch in ("rough", "metal", "normal"):   # its other pictures follow its UVs too: plain numbers
                    if self.src.pop(ch, None) is not None and ch != "normal":
                        sock = b.inputs.get(SOCKETS[ch])
                        self.const[ch] = float(sock.default_value) if sock is not None else 0.5

        from . import finishes
        fin = finishes.web_numbers(mat) if not decal else None
        if fin and fin.get("mode") == "average":
            from ..core import ral
            self.finish = "average"
            for ch in ("color", "rough", "metal", "normal", "coat_normal", "alpha"):
                self.src.pop(ch, None)
            self.const["color"] = tuple(ral.srgb_to_linear(c) for c in fin["color"])
            self.const["rough"] = float(fin["roughness"])
            self.const["metal"] = float(fin["metallic"])
            self.const["alpha"] = float(fin.get("alpha", 1.0))
        elif fin:
            self.finish = "tile"

        self.extra = {"coat": num("Coat Weight"), "coat_rough": num("Coat Roughness", 0.03),
                      "transmission": num("Transmission Weight"), "ior": num("IOR", 1.5),
                      "emission_strength": num("Emission Strength")}
        ec = b.inputs.get("Emission Color")
        self.extra["emission"] = tuple(ec.default_value)[:3] if ec is not None and not ec.is_linked else (0, 0, 0)

    def sockets(self) -> dict:
        """tile key -> (channel, input socket name)"""
        return {key: (ch, SOCKETS[ch]) for ch, key in self.src.items()}


def _file_picture(bsdf):
    """A mesh model's base colour picture (task 0117): (image, colour factor) when the Base Color is an Image Texture
    on the part's UVs, alone or multiplied by a colour (``mesh_import._make_material``); else None."""
    sock = bsdf.inputs.get("Base Color")
    if sock is None or not sock.is_linked:
        return None
    node = sock.links[0].from_node
    factor = (1.0, 1.0, 1.0)
    if node.bl_idname == "ShaderNodeMix" and getattr(node, "blend_type", "") == "MULTIPLY":
        a, b = node.inputs[6], node.inputs[7]
        if not a.is_linked or b.is_linked:
            return None
        factor = tuple(float(x) for x in b.default_value[:3])
        node = a.links[0].from_node
    if node.bl_idname != "ShaderNodeTexImage" or node.image is None:
        return None
    return node.image, factor


def picture_bytes(img) -> bytes:
    """A picture as PNG or JPEG bytes: its packed file when it is one, else its pixels as a PNG."""
    data = bytes(img.packed_file.data) if img.packed_file is not None else b""
    if not data and img.filepath:
        try:
            with open(bpy.path.abspath(img.filepath), "rb") as fh:
                data = fh.read()
        except OSError:
            data = b""
    if data[:4] == b"\x89PNG" or data[:3] == b"\xff\xd8\xff":
        return data
    w, h = img.size
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)[::-1, :, :3]
    return encode(np.clip(np.round(px * 255.0), 0, 255).astype(np.uint8), "color")


# ---------------------------------------------------------------------------
# baking
# ---------------------------------------------------------------------------

def _prune(nt, keep_from) -> None:
    keep = set()
    stack = [keep_from]
    while stack:
        nd = stack.pop()
        if nd.name in keep:
            continue
        keep.add(nd.name)
        for i in nd.inputs:
            for l in i.links:
                stack.append(l.from_node)
    for nd in list(nt.nodes):
        if nd.name not in keep:
            nt.nodes.remove(nd)


def _flatten_shape_nodes(nt) -> None:
    """Edge wear and corner dirt come from the part's own shape (Bevel, Ambient Occlusion): on a flat bake tile
    they give nothing but would see the tile's own edges, and they are slow to trace. Give them their flat values:
    the surface's own normal, no occlusion."""
    geo = None
    for nd in list(nt.nodes):
        if nd.type not in ("BEVEL", "AMBIENT_OCCLUSION"):
            continue
        for out in nd.outputs:
            for link in list(out.links):
                to = link.to_socket
                if nd.type == "BEVEL":
                    if geo is None:
                        geo = nt.nodes.new("ShaderNodeNewGeometry")
                    nt.links.new(geo.outputs["Normal"], to)
                else:
                    nt.links.remove(link)
                    if hasattr(to, "default_value"):
                        try:
                            to.default_value = (1.0, 1.0, 1.0, 1.0) if out.name == "Color" else 1.0
                        except (TypeError, ValueError):
                            pass
        nt.nodes.remove(nd)


def needs_own_bake(ob, memo: dict | None = None) -> bool:
    """Task 0161 (0147 row 10): a part with a marine look (growth band, streaks, worn blade edge) – they follow world
    height, up and the part's own axes, which a flat 0.2 m tile cannot carry: it is baked on its own UVs. Parts drawn
    by a modifier (cables, hoses) keep the tiles. ``memo``: {material name: marine?} kept by the caller (task 0430)."""
    from . import web3d_drawn
    if ob.type != "MESH" or web3d_drawn.shaped(ob):
        return False
    from . import marine_looks
    if memo is None:
        return any(sl.material is not None and marine_looks.nodes_of(sl.material) for sl in ob.material_slots)
    for sl in ob.material_slots:
        m = sl.material
        if m is None:
            continue
        k = ("marine", m.name_full)
        v = memo.get(k)
        if v is None:
            v = memo[k] = bool(marine_looks.nodes_of(m))
        if v:
            return True
    return False


def _object_attrs(tree, seen=None) -> set:
    """The names an Attribute node of type Object (or Instancer) reads in a node tree and its groups."""
    seen = set() if seen is None else seen
    out: set = set()
    if tree is None or tree.name_full in seen:
        return out
    seen.add(tree.name_full)
    for nd in tree.nodes:
        if nd.type == "ATTRIBUTE" and nd.attribute_type in ("OBJECT", "INSTANCER"):
            out.add(nd.attribute_name)
        elif nd.type == "GROUP" and nd.node_tree is not None:
            out |= _object_attrs(nd.node_tree, seen)
    return out


def own_share_key(ob, me, mw, memo: dict | None = None) -> tuple:
    """Task 0189 (0183 row 9): parts whose marine looks bake the same share one bake. The looks read the world's
    height (growth band), the world's up in the part's own axes (streaks) and the part's own coordinates (noise,
    worn edge) – so copies with the same mesh, the same materials, the same object properties those materials read,
    the same scale and the same third row of their world matrix (tilt, and height within ``SHARE_DZ``; a turn about the
    vertical and a move across are free) bake the same pictures: the wind park's 9 turbines bake their clamps once,
    not 9 times. Returns (key, height); ``own_groups`` matches the heights. ``memo``: {material name: the names its
    Attribute nodes read} kept by the caller (task 0430: the node walk was a third of a click's cost)."""
    m = [[float(mw[r][c]) for c in range(4)] for r in range(3)]
    scale = tuple(round(math.sqrt(sum(m[r][c] ** 2 for r in range(3))), 4) + 0.0 for c in range(3))
    tilt = tuple(round(m[2][c], 4) + 0.0 for c in range(3))       # + 0.0: no -0.0
    slots = [sl.material for sl in ob.material_slots]
    mats = tuple(mat.name_full if mat is not None else "" for mat in slots)
    names: set = set()
    for mat in slots:
        if mat is None:
            continue
        if memo is None:
            names |= _object_attrs(mat.node_tree)
            continue
        k = ("attrs", mat.name_full)
        got = memo.get(k)
        if got is None:
            got = memo[k] = frozenset(_object_attrs(mat.node_tree))
        names |= got
    props = []
    for k in sorted(names):
        v = ob.get(k)
        if hasattr(v, "to_list"):
            v = v.to_list()
        props.append((k, repr(v)))
    return (me.name_full if me is not None else ob.name, mats, scale, tilt, tuple(props)), m[2][3]


SHARE_DZ = 0.005                 # m: copies this close in height share a bake (float32 places of parts km apart)


def own_groups(keys: list) -> list[int]:
    """Task 0189: for each (key, height) of ``own_share_key``, the index of the first part it shares its bake with
    (itself when none): the same key and a height within ``SHARE_DZ`` of that first part."""
    firsts: dict = {}
    out = []
    for i, (key, z) in enumerate(keys):
        group = firsts.setdefault(key, [])
        j = next((j for j in group if abs(keys[j][1] - z) <= SHARE_DZ), None)
        if j is None:
            group.append(i)
            j = i
        out.append(j)
    return out


def has_marine_looks() -> bool:
    """A material in use has a marine look (the panel's note, task 0161). Reads the materials, not the parts."""
    from . import marine_looks
    return any(m.users and marine_looks.nodes_of(m) for m in bpy.data.materials)


def _bake_material(src_mat, socket_name: str, kind: str, image, flatten: bool = True,
                   source: tuple | None = None) -> bpy.types.Material:
    """A copy of the look that shows one input as light (Emission), for an Emit bake into ``image``. ``flatten``:
    edge wear and corner dirt as on a flat tile (a part's own bake keeps them: it is the real shape). ``source``:
    (node name, output identifier) to show instead of a Principled input (task 0369: a heat zone's cover)."""
    m = src_mat.copy()
    m.name = BAKE_NAME
    if m.get("fr_condition_on"):
        from . import condition
        condition.unwire(m)
    nt = m.node_tree
    if source is not None:
        nd = nt.nodes[source[0]]
        from_sock = next(o for o in nd.outputs if o.identifier == source[1])
    else:
        b = principled(m)
        from_sock = b.inputs[socket_name].links[0].from_socket
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.target = "ALL"
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 1.0
    if kind == "normal":
        vm = nt.nodes.new("ShaderNodeVectorMath")
        vm.operation = "MULTIPLY_ADD"
        vm.inputs[1].default_value = (0.5, 0.5, 0.5)
        vm.inputs[2].default_value = (0.5, 0.5, 0.5)
        nt.links.new(from_sock, vm.inputs[0])
        nt.links.new(vm.outputs[0], em.inputs["Color"])
    else:
        nt.links.new(from_sock, em.inputs["Color"])
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    _prune(nt, out)
    if flatten:
        _flatten_shape_nodes(nt)
    out.is_active_output = True
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = image
    nt.nodes.active = tex
    return m


def weld_cover(mat):
    """Task 0369: how much of a heat zone shows – its look mixes see-through (Transparent BSDF) and the tint
    (``weld_looks.heat_material``). (node name, output identifier) of what feeds the mix, or a number."""
    if mat is None or mat.node_tree is None:
        return 1.0
    for nd in mat.node_tree.nodes:
        if nd.type != "MIX_SHADER":
            continue
        a = nd.inputs[1]
        if not (a.is_linked and a.links[0].from_node.type == "BSDF_TRANSPARENT"):
            continue
        fac = nd.inputs[0]
        if fac.is_linked:
            sock = fac.links[0].from_socket
            return sock.node.name, sock.identifier
        return float(fac.default_value)
    return 1.0


def weld_bump(mat):
    """Task 0369: the Bump node that gives a weld look its ripples – (height source (node name, output identifier),
    strength, distance) when the Principled BSDF's Normal comes straight from a Bump node with a height fed by nodes;
    else None. A baked bump loses each ripple's sharp edge (a step within one texel) and keeps the gentle slope before
    it – every texel leaned the same way –, so the strip bakes the height and works its normals out (``height_normals``)."""
    b = principled(mat)
    if b is None or not b.inputs["Normal"].is_linked:
        return None
    nd = b.inputs["Normal"].links[0].from_node
    if nd.type != "BUMP" or not nd.inputs["Height"].is_linked:
        return None
    if nd.inputs["Strength"].is_linked or nd.inputs["Distance"].is_linked:
        return None
    sock = nd.inputs["Height"].links[0].from_socket
    return ((sock.node.name, sock.identifier), float(nd.inputs["Strength"].default_value),
            float(nd.inputs["Distance"].default_value) * (-1.0 if getattr(nd, "invert", False) else 1.0))


def height_normals(height: np.ndarray, along: float, across: float, strength: float, distance: float) -> np.ndarray:
    """Task 0369: tangent-space normals (h, w, 3) of a weld strip from its baked height (h, w) – u along axis 1
    (``along`` metres, repeating), v along axis 0 (``across`` metres) –, as Blender's Bump node: the surface raised
    by height x distance, mixed with the flat normal by strength."""
    hgt = np.asarray(height, np.float64) * distance
    h, w = hgt.shape
    gx = (np.roll(hgt, -1, axis=1) - np.roll(hgt, 1, axis=1)) / (2.0 * along / w)
    gy = np.gradient(hgt, across / h, axis=0) if h > 1 else np.zeros_like(hgt)
    bumped = np.stack([-gx, -gy, np.ones_like(hgt)], axis=-1)
    bumped /= np.linalg.norm(bumped, axis=-1, keepdims=True)
    s = float(np.clip(strength, 0.0, 1.0))
    n = bumped * s + np.array([0.0, 0.0, 1.0]) * (1.0 - s)
    return (n / np.linalg.norm(n, axis=-1, keepdims=True)).astype(np.float32)


def weld_uv(me, scale: tuple) -> np.ndarray | None:
    """Task 0369: the weld's UV map ``fr_weld`` per corner of the mesh's triangles, divided by ``scale`` (the strip's
    metres along, its v across): the strip repeats along the seam."""
    layer = me.uv_layers.get("fr_weld")
    if layer is None:
        return None
    lt = me.loop_triangles
    loops = np.empty(len(lt) * 3, np.int32)
    lt.foreach_get("loops", loops)
    u = np.empty(len(me.loops) * 2, np.float32)
    layer.data.foreach_get("uv", u)
    uv = u.reshape(-1, 2)[loops].astype(np.float64)
    return uv / np.array([max(scale[0], 1e-9), max(scale[1], 1e-9)])


def weld_ends(me) -> np.ndarray | None:
    """Task 0382 (row D): per corner of the mesh's triangles, metres from the start and to the end of its seam piece
    (``fr_weld`` u against ``fr_weld_end`` (start, end); a closed seam gives ~1000) – the page fades a heat zone out
    over its last metres at an open seam's ends, as the app's look does. None without the two UV maps."""
    layer, ends = me.uv_layers.get("fr_weld"), me.uv_layers.get("fr_weld_end")
    if layer is None or ends is None:
        return None
    lt = me.loop_triangles
    loops = np.empty(len(lt) * 3, np.int32)
    lt.foreach_get("loops", loops)
    u = np.empty(len(me.loops) * 2, np.float32)
    layer.data.foreach_get("uv", u)
    e = np.empty(len(me.loops) * 2, np.float32)
    ends.data.foreach_get("uv", e)
    u = u.reshape(-1, 2)[loops, 0].astype(np.float64)
    e = e.reshape(-1, 2)[loops].astype(np.float64)
    return np.stack([u - e[:, 0], e[:, 1] - u], axis=1)


def _bare(sc) -> None:
    """Task 0189 (0183 row 9): a copy of a project scene keeps what points into the project – the compositor's node
    tree (its Render Layers node reads the project's scene), the project's settings (``scene.fresing``: parts, cables,
    cameras) and custom properties holding a data-block – and every bake built the depsgraph of all of it: 0.6 s per
    bake on the small demo (3,271 objects), 0.07 s without. The working copy drops them."""
    try:
        if hasattr(sc, "compositing_node_group"):
            sc.compositing_node_group = None
        if getattr(sc, "node_tree", None) is not None and hasattr(sc, "use_nodes"):
            sc.use_nodes = False
    except (AttributeError, TypeError, RuntimeError):
        pass
    if hasattr(sc, "fresing"):
        sc.property_unset("fresing")
    for k in list(sc.keys()):
        v = sc[k]
        if isinstance(v, bpy.types.ID) or hasattr(v, "keys"):
            del sc[k]
    sc.camera = None
    if sc.sequence_editor is not None:
        sc.sequence_editor_clear()


class Baker:
    """A scene of its own with one bake object; removed by ``close``."""

    def __init__(self, scene=None):
        # Setting a scene's engine to Cycles makes Blender wait for running material-preview renders, which need
        # Python, while this code holds it: the app froze (found in the real app). A copy of a scene that already
        # renders with Cycles has no engine to switch; its objects and collections are taken off (only the copy).
        src = scene if scene is not None and scene.render.engine == "CYCLES" else None
        if src is None:
            src = next((s for s in bpy.data.scenes if s.render.engine == "CYCLES"), None)
        if src is not None:
            sc = src.copy()
            sc.name = BAKE_NAME
            for c in list(sc.collection.children):
                sc.collection.children.unlink(c)
            for o in list(sc.collection.objects):
                sc.collection.objects.unlink(o)
            sc.world = None
            _bare(sc)
        else:                                   # nothing renders with Cycles yet: no preview can be running with it
            sc = bpy.data.scenes.new(BAKE_NAME)
            sc.render.engine = "CYCLES"
        sc["fr_bake"] = True                    # a working copy, not a project scene (task 0136)
        from ..core import finishes as fin_core
        sc[fin_core.PIXEL_PROP] = 1e-9          # task 0274: the finishes' patterns at full detail in a tile
        sc.cycles.samples = BAKE_SAMPLES
        sc.cycles.device = "CPU"
        sc.cycles.use_denoising = False
        sc.render.bake.margin = 0
        sc.render.bake.use_clear = True
        self.scene = sc
        self._source = scene if scene is not None else sc
        self.ids: list = []

    def _run(self, ob, kind: str = "EMIT", margin: int = 0) -> None:
        vl = self.scene.view_layers[0]
        for o in self.scene.objects:
            o.select_set(o is ob, view_layer=vl)
        vl.objects.active = ob
        from . import handlers
        with handlers.pause_live(), bpy.context.temp_override(
                scene=self.scene, view_layer=vl, active_object=ob, object=ob,
                selected_objects=[ob], selected_editable_objects=[ob]):
            if kind == "NORMAL":
                res = bpy.ops.object.bake(type="NORMAL", normal_space="TANGENT", margin=margin,
                                          margin_type="EXTEND", use_clear=True)
            else:
                res = bpy.ops.object.bake(type="EMIT", margin=margin, margin_type="EXTEND", use_clear=True)
        if res != {"FINISHED"}:
            raise RuntimeError(f"baking the looks failed ({res})")

    def _image(self, w: int, h: int):
        img = bpy.data.images.new(BAKE_NAME, w, h, alpha=True, float_buffer=True)
        img.colorspace_settings.name = "Non-Color"
        self.ids.append(img)
        return img

    def _object(self, me):
        ob = bpy.data.objects.new(BAKE_NAME, me)
        ob[build.PROP_KIND] = "bake"
        for k, v in (("fr_ax_long", (1.0, 0.0, 0.0)), ("fr_ax_round", (1.0, 0.0, 0.0)), ("fr_ax_centre", (0.0, 0.0, 0.0))):
            ob[k] = v
        self.scene.collection.objects.link(ob)
        self.ids.append(ob)
        return ob

    def tiles(self, jobs: list, size: int, full: int | None = None, skip=()) -> dict:
        """``jobs``: (key, material, socket name, kind). Bakes them as quads of one object into one atlas.
        Returns key -> (size, size, 4) floats, row 0 at the bottom (Blender's order).
        ``full``: a quick look at ``size`` px for a bake of ``full`` px: colours and numbers over the whole tile,
        normals over a patch at the full bake's pixel size (a bump's strength depends on the pixel size).
        ``skip``: keys baked elsewhere (task 0737): their place stays empty, so the others come out as ever."""
        n = len(jobs)
        cols = math.ceil(math.sqrt(n))
        rows = math.ceil(n / cols)
        img = self._image(cols * size, rows * size)
        verts, faces = [], []
        drawn = [k for k in range(n) if jobs[k][0] not in skip]
        for k in drawn:
            x = (k % 8) * 0.5
            y = (k // 8) * 0.5
            o = len(verts)
            d = core.TILE_M * size / full if full and jobs[k][3] == "normal" else core.TILE_M
            verts += [(x, y, 0.0), (x + d, y, 0.0), (x + d, y + d, 0.0), (x, y + d, 0.0)]
            faces.append((o, o + 1, o + 2, o + 3))
        me = bpy.data.meshes.new(BAKE_NAME)
        self.ids.append(me)
        me.from_pydata(verts, [], faces)
        uv = me.uv_layers.new(name="atlas")
        corners = [(0, 0), (1, 0), (1, 1), (0, 1)]
        for k, poly in zip(drawn, me.polygons):
            i, j = k % cols, k // cols
            for li, (a, b) in zip(poly.loop_indices, corners):
                uv.data[li].uv = ((i + a) / cols, (j + b) / rows)
        for at, k in enumerate(drawn):
            _key, mat, sock, kind = jobs[k]
            bm = _bake_material(mat, sock, kind, img)
            self.ids.append(bm)
            me.materials.append(bm)
            me.polygons[at].material_index = at
        ob = self._object(me)
        self._run(ob)
        px = np.empty(cols * size * rows * size * 4, np.float32)
        img.pixels.foreach_get(px)
        px = px.reshape(rows * size, cols * size, 4)
        out = {}
        for k in drawn:
            key = jobs[k][0]
            i, j = k % cols, k // cols
            out[key] = px[j * size:(j + 1) * size, i * size:(i + 1) * size].copy()
        return out

    def decal(self, ob, look: Look, size: int) -> dict:
        """Colour and alpha of one decal on its own UVs: {"color": (h, w, 3), "alpha": (h, w)} (row 0 at the
        bottom); a channel that is a number is left out."""
        dims = sorted(ob.dimensions, reverse=True)
        ratio = dims[1] / dims[0] if dims[0] > 1e-9 else 1.0
        w = min(size, 1024)
        h = max(32, int(round(w * min(1.0, ratio))))
        out = {}
        for ch in ("color", "alpha"):
            if ch not in look.src:
                continue
            img = self._image(w, h)
            bm = _bake_material(look.mat, SOCKETS[ch], KIND[ch], img)
            self.ids.append(bm)
            tmp = self._object(ob.data)
            tmp.material_slots[0].link = "OBJECT"
            tmp.material_slots[0].material = bm
            self._run(tmp)
            px = np.empty(w * h * 4, np.float32)
            img.pixels.foreach_get(px)
            px = px.reshape(h, w, 4)
            out[ch] = px[..., :3] if ch == "color" else px[..., 0]
            self.scene.collection.objects.unlink(tmp)
        return out

    def weld(self, lk: Look, jobs: list, along: float, across: float, v_max: float, w: int, h: int) -> dict:
        """Task 0369: one weld look baked as a strip along its own UVs (``fr_weld``: u = metres along the seam,
        v = 0 … 1 across a bead, metres out from the toe in a heat zone). ``jobs``: (channel, kind, source) – source
        as ``_bake_material``. The strip is a quad ``along`` x ``across`` metres (its noise and bumps at their real
        size), u 0 … ``along``, v 0 … ``v_max``, never near an open seam's end. Returns channel -> (h, w, 4) floats,
        row 0 at the bottom."""
        me = bpy.data.meshes.new(BAKE_NAME)
        self.ids.append(me)
        me.from_pydata([(0.0, 0.0, 0.0), (along, 0.0, 0.0), (along, across, 0.0), (0.0, across, 0.0)], [],
                       [(0, 1, 2, 3)])
        corners = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
        atlas = me.uv_layers.new(name="atlas")
        fw = me.uv_layers.new(name="fr_weld")
        end = me.uv_layers.new(name="fr_weld_end")
        for li, (a, b) in zip(me.polygons[0].loop_indices, corners):
            atlas.data[li].uv = (a, b)
            fw.data[li].uv = (a * along, b * v_max)
            end.data[li].uv = (-1000.0, 1000.0)
        me.uv_layers.active = atlas
        atlas.active_render = True
        ob = self._object(me)
        out = {}
        for ch, kind, source in jobs:
            img = self._image(w, h)
            bm = _bake_material(lk.mat, SOCKETS.get(ch, ""), kind, img, source=source)
            self.ids.append(bm)
            me.materials.clear()
            me.materials.append(bm)
            self._run(ob)
            px = np.empty(w * h * 4, np.float32)
            img.pixels.foreach_get(px)
            out[ch] = px.reshape(h, w, 4)
        return out

    def own(self, ob, me, mw, looks: list, wanted_tpm: float, detail: str = "NORMAL") -> dict:
        """Task 0161 (0147 row 10): the looks of one part baked on its own UVs, with the part where it stands
        (``mw``): marine growth, streaks and the worn blade edge depend on world height, up and the part's own axes,
        which a flat tile cannot carry. ``looks``: a Look (or None) per material slot. Returns {"uv": (m*3, 2) per
        corner of ``me``'s triangles (Blender's v up), "channels": {ch: (side, side, 4) floats, row 0 at the
        bottom}, "tpm": texels per metre, "side": px}."""
        from ..core import lightmap as lm
        from . import lightbake, marine_looks
        md = lightbake._read_mesh(me)
        m3 = np.array([[mw[r][c] for c in range(3)] for r in range(3)], np.float64)
        un = lm.unwrap(md.points @ m3.T, md.tris)               # charts in metres of the world (the part's scale)
        if detail == "FINE":                                    # task 0165: long strips cut into pieces a picture holds
            area_tpm = math.sqrt(core.OWN_FILLS[detail] * core.OWN_MAX_PX[detail] ** 2 / max(un.area, 1e-12))
            un = core.cut_charts(un, 0.3 * core.OWN_MAX_PX[detail] / min(wanted_tpm, area_tpm))
        tpm, side, places = core.own_atlas(un.size, un.area, wanted_tpm, core.OWN_MAX_PX[detail],
                                           fill=core.OWN_FILLS[detail])
        uv, _atlas = lm.place_uv(un, tpm, places, core.OWN_PADDING, side)
        # a triangle copy of the part (its own coordinates, corner normals, UV layers), the bake UVs active
        bme = bpy.data.meshes.new(BAKE_NAME)
        self.ids.append(bme)
        n_v, n_t = len(md.points), len(md.tris)
        bme.vertices.add(n_v)
        bme.vertices.foreach_set("co", md.points.astype(np.float32).ravel())
        bme.loops.add(n_t * 3)
        bme.loops.foreach_set("vertex_index", md.tris.astype(np.int32).ravel())
        bme.polygons.add(n_t)
        bme.polygons.foreach_set("loop_start", np.arange(0, n_t * 3, 3, dtype=np.int32))
        bme.polygons.foreach_set("material_index", md.mat)
        bme.update(calc_edges=True)
        a = bme.attributes.new("custom_normal", "FLOAT_VECTOR", "CORNER")
        a.data.foreach_set("vector", md.normals.astype(np.float32).ravel())
        for name in list(md.uvs)[:7]:
            layer = bme.uv_layers.new(name=name)
            layer.data.foreach_set("uv", md.uvs[name].astype(np.float32).ravel())
        if md.active_render and md.active_render in bme.uv_layers:
            bme.uv_layers[md.active_render].active_render = True
        layer = bme.uv_layers.new(name="FR own")
        layer.data.foreach_set("uv", uv.astype(np.float32).ravel())
        bme.uv_layers.active = layer
        if md.active_render and md.active_render in bme.uv_layers:
            bme.uv_layers[md.active_render].active_render = True
        bob = bpy.data.objects.new(BAKE_NAME, bme)
        bob[build.PROP_KIND] = "bake"
        for k in ob.keys():                     # what the looks read from the part (Attribute nodes of type Object)
            v = ob[k]
            if hasattr(v, "to_list") and len(v) <= 16:
                v = v.to_list()
            if isinstance(v, (int, float, str)) or (isinstance(v, list) and all(isinstance(x, (int, float)) for x in v)):
                try:
                    bob[k] = v
                except (TypeError, ValueError, OverflowError):
                    pass
        bob.matrix_world = mw
        self.scene.collection.objects.link(bob)
        self.ids.append(bob)
        wl = marine_looks.WATERLINE           # the growth's band: the export scene's waterline
        if wl in self._source:
            self.scene[wl] = float(self._source[wl])
        chans = []
        for lk in looks:
            for ch in (lk.src if lk is not None else ()):
                if ch not in chans and ch != "coat_normal":
                    chans.append(ch)
        out = {}
        for ch in chans:
            img = self._image(side, side)
            bme.materials.clear()
            for lk in looks:
                bme.materials.append(self._own_material(lk, ch, img))
            self._run(bob, "NORMAL" if ch == "normal" else "EMIT", core.OWN_MARGIN)
            px = np.empty(side * side * 4, np.float32)
            img.pixels.foreach_get(px)
            out[ch] = px.reshape(side, side, 4)
        return {"uv": uv, "channels": out, "tpm": tpm, "side": side}

    def _own_material(self, lk, ch: str, img):
        """One slot's material for baking channel ``ch`` of a part's own bake into ``img``."""
        if lk is not None and ch in lk.src and ch != "normal":
            m = _bake_material(lk.mat, SOCKETS[ch], KIND[ch], img, flatten=False)
        elif ch == "normal":                    # Cycles' normal bake reads the look's own normal (its bumps)
            m = lk.mat.copy() if lk is not None and lk.mat is not None and lk.mat.node_tree is not None else None
            if m is None:
                m = bpy.data.materials.new(BAKE_NAME)
                m.use_nodes = True
            m.name = BAKE_NAME
            tex = m.node_tree.nodes.new("ShaderNodeTexImage")
            tex.image = img
            m.node_tree.nodes.active = tex
        else:                                   # this slot has a number for the channel: that number everywhere
            v = (lk.const.get(ch) if lk is not None else None)
            if v is None:
                v = {"color": (0.8, 0.8, 0.8), "alpha": 1.0, "rough": 0.5, "metal": 0.0}.get(ch, 0.0)
            m = bpy.data.materials.new(BAKE_NAME)
            m.use_nodes = True
            nt = m.node_tree
            for nd in list(nt.nodes):
                nt.nodes.remove(nd)
            out = nt.nodes.new("ShaderNodeOutputMaterial")
            em = nt.nodes.new("ShaderNodeEmission")
            c = tuple(v)[:3] if isinstance(v, (tuple, list)) else (float(v),) * 3
            em.inputs["Color"].default_value = (*c, 1.0)
            nt.links.new(em.outputs[0], out.inputs["Surface"])
            tex = nt.nodes.new("ShaderNodeTexImage")
            tex.image = img
            nt.nodes.active = tex
        self.ids.append(m)
        return m

    def close(self) -> None:
        for idb in reversed(self.ids):
            try:
                if isinstance(idb, bpy.types.Object):
                    bpy.data.objects.remove(idb)
                elif isinstance(idb, bpy.types.Material):
                    bpy.data.materials.remove(idb)
                elif isinstance(idb, bpy.types.Mesh):
                    bpy.data.meshes.remove(idb)
                elif isinstance(idb, bpy.types.Image):
                    bpy.data.images.remove(idb)
                elif isinstance(idb, bpy.types.World):          # task 0107: the light bake's world copies
                    bpy.data.worlds.remove(idb)
            except ReferenceError:
                pass
        self.ids = []
        if self.scene is not None:
            try:
                bpy.data.scenes.remove(self.scene)
            except ReferenceError:
                pass
            self.scene = None


def finish_tile(tile: np.ndarray, kind: str, decal: bool = False):
    """A baked tile -> its values, or None when it is one number (or colour). ``color``: linear RGB (h, w, 3);
    ``value``: (h, w); ``normal``: unit vectors (h, w, 3)."""
    if kind == "color":
        t = tile[..., :3]
    elif kind == "value":
        t = tile[..., :1]
    else:
        t = tile[..., :3] * 2.0 - 1.0
    if core.is_flat(t) if kind != "normal" else core.normal_flat(t):
        return None
    if not decal:
        t = core.seamless(t)
    if kind == "normal":
        t = t / np.maximum(np.linalg.norm(t, axis=-1, keepdims=True), 1e-6)
    return t[..., 0] if kind == "value" else t


def pack_tile(t: np.ndarray, kind: str) -> np.ndarray:
    """A finished tile as the 8-bit pixels its picture gets (task 0105: a 2048 px colour tile is 12 MB so, 50 MB as
    floats; all tiles wait in memory until the looks are written). ``color``: sRGB (h, w, 3); ``value``: (h, w);
    ``normal``: n * 0.5 + 0.5 (h, w, 3)."""
    if kind == "color":
        return core.to_bytes(core.linear_to_srgb(t))
    if kind == "normal":
        return core.to_bytes(t * 0.5 + 0.5)
    return core.to_bytes(t)


def flat_value(tile: np.ndarray, kind: str):
    if kind == "color":
        return tuple(float(v) for v in tile[..., :3].reshape(-1, 3).mean(0))
    return float(tile[..., 0].mean())


# ---------------------------------------------------------------------------
# pictures into the file
# ---------------------------------------------------------------------------

def jpeg(pixels: np.ndarray, quality: int) -> bytes:
    """A JPG file of (h, w, 3) bytes, row 0 at the bottom (Blender's order), saved by Blender as they are."""
    h, w = pixels.shape[:2]
    img = bpy.data.images.new(BAKE_NAME, w, h, alpha=False)
    try:
        img.colorspace_settings.name = "Non-Color"
        rgba = np.ones((h, w, 4), np.float32)
        rgba[..., :3] = pixels[..., :3].astype(np.float32) / 255.0
        img.pixels.foreach_set(rgba.ravel())
        img.file_format = "JPEG"
        fd, path = tempfile.mkstemp(suffix=".jpg")
        os.close(fd)
        try:
            img.save(filepath=path, quality=int(quality))
            with open(path, "rb") as fh:
                return fh.read()
        finally:
            os.remove(path)
    finally:
        bpy.data.images.remove(img)


def webp(pixels: np.ndarray, quality: int) -> bytes:
    """A WebP file of (h, w, 3) bytes as ``jpeg`` makes a JPG (task 0175); b"" when Blender cannot write one."""
    if not USE_WEBP:
        return b""
    h, w = pixels.shape[:2]
    img = bpy.data.images.new(BAKE_NAME, w, h, alpha=False)
    path = ""
    try:
        img.colorspace_settings.name = "Non-Color"
        rgba = np.ones((h, w, 4), np.float32)
        rgba[..., :3] = pixels[..., :3].astype(np.float32) / 255.0
        img.pixels.foreach_set(rgba.ravel())
        img.file_format = "WEBP"
        fd, path = tempfile.mkstemp(suffix=".webp")
        os.close(fd)
        img.save(filepath=path, quality=int(quality))
        with open(path, "rb") as fh:
            data = fh.read()
        return data if core.is_webp(data) else b""
    except (RuntimeError, TypeError, ValueError, OSError):
        return b""
    finally:
        bpy.data.images.remove(img)
        if path and os.path.exists(path):
            os.remove(path)


def read_back(data: bytes, shape) -> np.ndarray | None:
    """A JPG / WebP file's pixels as Blender reads them, (h, w, 3) float 0 … 255 with row 0 at the bottom (None when
    it cannot be read)."""
    suffix = ".webp" if core.is_webp(data) else ".jpg"
    fd, path = tempfile.mkstemp(suffix=suffix)
    os.close(fd)
    img = None
    try:
        with open(path, "wb") as fh:
            fh.write(data)
        img = bpy.data.images.load(path)
        img.colorspace_settings.name = "Non-Color"
        w, h = img.size
        if (h, w) != tuple(shape[:2]):
            return None
        px = np.empty(w * h * 4, np.float32)
        img.pixels.foreach_get(px)
        return px.reshape(h, w, 4)[..., :3] * 255.0
    except (RuntimeError, OSError):
        return None
    finally:
        if img is not None:
            bpy.data.images.remove(img)
        os.remove(path)


USE_WEBP = True                # tests switch it off: the JPG every Blender can write
WEBP_LOG: list = []            # (kind, jpg bytes, webp bytes, kept) of the last export's pictures


def light_steps(px: int) -> int:
    """Light-map UVs as whole numbers 0 … steps (task 0175): at least 2 steps a texel of a ``px`` atlas (off by at
    most a quarter texel), a power of two (4096 on 2048 px), at most 65535 (the old full 16 bits)."""
    return int(min(65535, 2 ** math.ceil(math.log2(max(2 * int(px), 2)))))


def best(pixels: np.ndarray, kind: str, jpg_q: int) -> bytes:
    """(h, w, 3) bytes -> WebP when it is smaller than the JPG and as faithful (task 0175: its mean difference to
    the pixels at most 1.25 x the JPG's + 0.25, and its worst 0.1 % at most the JPG's + 2 of 255 – smooth light
    keeps no steps the JPG would not have), else the JPG."""
    jpg = jpeg(pixels, jpg_q)
    wp = webp(pixels, core.WEBP_QUALITY[kind])
    kept = "jpg"
    if wp and len(wp) < len(jpg):
        src = pixels[..., :3].astype(np.float32)
        a, b = read_back(jpg, pixels.shape), read_back(wp, pixels.shape)
        if a is not None and b is not None:
            ea, eb = np.abs(a - src), np.abs(b - src)
            if eb.mean() <= 1.25 * ea.mean() + 0.25 and np.percentile(eb, 99.9) <= np.percentile(ea, 99.9) + 2.0:
                kept = "webp"
    WEBP_LOG.append((kind, len(jpg), len(wp), kept))
    return wp if kept == "webp" else jpg


def encode(pixels: np.ndarray, kind: str) -> bytes:
    """(h, w, 3 or 4) bytes, row 0 at the bottom -> WebP or JPG (``best``), or PNG when there is an alpha channel
    with holes."""
    if pixels.shape[2] == 4 and int(pixels[..., 3].min()) < 255:
        return core.png(np.flipud(pixels))
    return best(pixels[..., :3], kind, core.JPG_QUALITY[kind])


# ---------------------------------------------------------------------------
# meshes
# ---------------------------------------------------------------------------

def _textured(mat: dict) -> bool:
    pbr = mat.get("pbrMetallicRoughness", {})
    return bool("baseColorTexture" in pbr or "metallicRoughnessTexture" in pbr or "normalTexture" in mat
                or "clearcoatNormalTexture" in (mat.get("extensions", {}).get("KHR_materials_clearcoat") or {}))


def part_labels(scene, animated: bool = False) -> dict:
    """{part object name: the text of its first label that is on} (task 0025's labels; task 0135's cards). A label's
    live fields (task 0173: a sea cable's numbers) are filled in as at the frame exported, its lines kept. With
    ``animated`` (a page that plays the animation) the lines that hold a live field are left out: the card cannot
    follow the numbers while the animation plays ("Lay speed 0.0 m/min" during the lay, task 0189 / 0183 row 13)."""
    from ..core import callouts as C
    from . import callouts
    out: dict = {}
    for c in getattr(scene.fresing, "callouts", []):
        if c.enabled and c.part is not None and c.text.strip() and c.part.name not in out:
            if animated and C.fields_in(c.text):
                kept = [ln for ln in C.lines(c.text.strip()) if not C.fields_in(ln) and ln.strip()]
                if kept:
                    out[c.part.name] = "\n".join(kept)
                continue                       # only live lines: the card shows the part's name
            out[c.part.name] = callouts.label_text(scene, c)
    return out


def face_data(me, co: np.ndarray, tri: np.ndarray, mi: np.ndarray, dq=None):
    """Task 0135: (runs, rows, edges) of a CAD mesh's flat and round faces in the order its triangles are written (one
    primitive per material slot, ``sorted(set(mi))``), in the coordinates they are written in (``dq``: the 16-bit
    points' (centre, step)); None for a mesh without CAD faces (a milled part, a drawn tube, a mesh model). Task
    0219: ``edges`` = the straight and round CAD edges between two faces (core/web3d_faces.py), None without any."""
    from ..core import web3d_faces as wf
    starts = me.get("fr_face_starts") if me is not None else None
    if starts is None or not len(tri):
        return None
    lt = me.loop_triangles
    poly = np.empty(len(lt), np.int64)
    lt.foreach_get("polygon_index", poly)
    starts = np.asarray(list(starts), np.int64)
    if len(starts) < 2 or int(starts[-1]) != len(me.polygons):
        return None                                   # the mesh was changed after the import
    face = wf.face_of_triangles(len(me.polygons), starts)[poly]
    axes = list(me["fr_axes"]) if "fr_axes" in me else None
    axis_faces = list(me["fr_axis_faces"]) if "fr_axis_faces" in me else None
    if axis_faces:                                    # counted in the import's triangles (= polygons): in loop triangles
        first_lt = np.full(len(me.polygons) + 1, -1, np.int64)
        first_lt[poly[::-1]] = np.arange(len(poly))[::-1]
        af = np.asarray(axis_faces, np.int64).reshape(-1, 3).copy()
        af = af[(af[:, 0] >= 0) & (af[:, 0] < len(me.polygons))]
        af[:, 0] = first_lt[af[:, 0]]
        axis_faces = af[af[:, 0] >= 0].ravel().tolist()
    rows = wf.classify(co, tri, face, axes, axis_faces)
    if not rows:
        return None
    found = wf.edges(co, tri, face, rows)                 # task 0219: the CAD edges between two faces
    per_prim = [face[mi == slot] for slot in sorted(set(mi.tolist()))]
    got = wf.pack(per_prim, wf.to_written(rows, *(dq if dq else (None, None))))
    if got is None:
        return None
    etable = wf.pack_edges(wf.edges_to_written(found, *(dq if dq else (None, None))), wf.row_numbers(per_prim, rows))
    return (*got, etable)


def mesh_arrays(me, own_uv: bool = False, uv: bool = True):
    """(points (n, 3), corner vertex (m*3), corner normals (m*3, 3), corner UVs (m*3, 2) or None, material index of
    each triangle (m))."""
    lt = me.loop_triangles
    m = len(lt)
    loops = np.empty(m * 3, np.int32)
    lt.foreach_get("loops", loops)
    mi = np.empty(m, np.int32)
    lt.foreach_get("material_index", mi)
    cv = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", cv)
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    cn = np.empty(len(me.loops) * 3, np.float32)
    me.corner_normals.foreach_get("vector", cn)
    cn = cn.reshape(-1, 3)
    vert = cv[loops]
    want_uv, uv = uv, None
    if not want_uv:
        pass
    elif own_uv:
        layer = me.uv_layers.get("UV") or me.uv_layers.active
        if layer is not None:
            u = np.empty(len(me.loops) * 2, np.float32)
            layer.data.foreach_get("uv", u)
            uv = u.reshape(-1, 2)[loops]
    else:
        uv = core.box_uv(co, vert.reshape(-1, 3)).reshape(-1, 2)
    return co, vert, cn[loops], uv, mi


# ---------------------------------------------------------------------------
# the export
# ---------------------------------------------------------------------------

def rest_co(me) -> np.ndarray:
    """The points of a mesh (n, 3)."""
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    return co.reshape(-1, 3)


def meshopt_paths() -> list:
    """Where Blender keeps its meshopt library (task 0105): the glTF add-on's bridge (Windows: next to the add-on;
    Linux: Blender's ``lib`` folder), or ``libmeshoptimizer`` next to Blender as a Python module (the tests)."""
    out = []
    try:
        import io_scene_gltf2  # noqa: F401  (dll_path looks the add-on up in sys.modules)
        from io_scene_gltf2.io.com.library import dll_path
        p = dll_path("bf_intern_meshopt_bridge", "MeshOptimizer")
        if p is not None:
            out.append(str(p))
    except Exception:  # noqa: BLE001 - another Blender: look in the usual places below
        pass
    names = {"win32": ("meshoptimizer.dll",), "darwin": ("libmeshoptimizer.dylib",)}.get(
        __import__("sys").platform, ("libmeshoptimizer.so",))
    local = bpy.utils.resource_path("LOCAL") or ""
    for base in (os.path.join(os.path.dirname(local), "lib") if local else "",
                 os.path.dirname(bpy.app.binary_path or "")):
        for n in names if base else ():
            out.append(os.path.join(base, n))
    return out


def meshopt_native():
    """Blender's meshopt library, loaded once (None: the NumPy codec packs the triangle lists, a little bigger)."""
    from ..core import meshopt
    return meshopt.native() or meshopt.use_native(meshopt_paths())


def _matrix_list(m) -> list:
    return [float(m[r][c]) for c in range(4) for r in range(4)]


def _is_identity(m) -> bool:
    return all(abs(m[r][c] - (1.0 if r == c else 0.0)) < 1e-9 for r in range(4) for c in range(4))


class Job:
    """One export. ``steps()`` yields the progress (0 … 1) and sets ``text``; ``finish()`` writes the files.
    ``run()`` does it all at once (scripts, tests, PC check)."""

    def __init__(self, scene, path: str, size: int = core.DEFAULT_SIZE, hide_names: bool = True,
                 animation: bool = False, page: bool = True, compress: bool | None = None,
                 surroundings: dict | None = None, light: str = "SOFT", light_quality: str = "NORMAL",
                 light_texels: float = 0.0, light_samples: int = 0, marine_detail: str = "NORMAL",
                 faces: bool = True, view_names: str = "CAMERA", film_captions: bool = False,
                 film_labels: bool = False, film_cards: bool = False, lead_motions: bool = True,
                 page_path: str = ""):
        from . import lightbake, review_try
        review_try.gate(scene, "The web 3D export")   # task 0777: a web model never holds a tried value
        self.scene = scene
        self.marine_detail = marine_detail if marine_detail in core.MARINE_DETAILS else "NORMAL"
        self.light = lightbake.choice_id(light)  # task 0107: LIVE | SOFT | ALL; task 0742: SOFT is the standard
        self.attended = False                  # task 0742: True when the export window asked (or had nothing to ask)
        self.long_note = ""                    # task 0742: the long-bake line of an export no one was asked about
        self.light_quality = light_quality
        self.light_texels = float(light_texels or 0.0)
        self.light_samples = int(light_samples or 0)
        self._lit = None                       # the bake's Result
        self._bake = None
        self._light_bytes = 0
        self._light_info = None
        self.surroundings = surroundings       # task 0106: the fold's choice (web3d_env.choice); None = today's page
        self.path = os.path.abspath(bpy.path.abspath(path))
        if not self.path.lower().endswith(".glb"):
            self.path += ".glb"
        self.size = int(size)
        self.hide_names = bool(hide_names)
        # task 0179: the saved views' names no longer follow Hide part names (the demo showed "View 1 … View 21")
        self.view_names = "NUMBERED" if view_names == "NUMBERED" else "CAMERA"
        self.faces = bool(faces)               # task 0135: flat and round faces for measuring in the page
        self._faces: dict = {}                 # written mesh -> (runs, rows) of core/web3d_faces.py
        self.animation = bool(animation)
        self.page = bool(page)
        # task 0516 (S2): the page (one file, the model packed inside) may go elsewhere than the .glb – the customer
        # folder; '' = next to the .glb as before
        self.page_path = os.path.abspath(bpy.path.abspath(page_path)) if page_path else ""
        if self.page_path and not self.page_path.lower().endswith((".html", ".htm")):
            self.page_path += ".html"
        self.compress = compress               # None: from core.COMPRESS_FROM triangles on (the panel's tick)
        self.text = "Starting"
        self.t0 = time.perf_counter()
        WEBP_LOG.clear()
        self.gltf = core.Gltf()
        self.result: dict = {}
        self._baker = None
        self.lowered_looks = False             # task 0364: a pack look was baked below the asked size
        self._drawn = None                     # task 0142: web3d_drawn.Drawn
        self._ropes: list = []                 # task 0613c: ``ST.ropes``
        self._bed_track = None                 # task 0143: (times, seabed's world x, y) over the animation
        self._tubes_done = False
        self._rested = False                   # task 0189: the parts are read at rest (vessel motion muted)
        self._rides = None                     # task 0866a: what carries the drawn things (web3d_ride.Rides)
        self._ride_nodes: dict = {}            # … its stiff parts between two groups of the page: (groups, own, shares)
        self._rode = False                     # … and the page needs fr_ride.js
        self._sail = None                      # task 0844b: the vessels that sail on the page (web3d_sail.Sail)
        self._times = np.zeros(1)
        # task 0252: the Film's extras on the page (the export's tick boxes), and the film read with the motion
        self.film_want = {} if self.hide_names else {
            "captions": bool(film_captions), "labels": bool(film_labels), "cards": bool(film_cards)}
        self._film = None
        self._film_block = None
        self.lead_motions = bool(lead_motions)  # task 0310: one clip per lead motion, sliders on the page
        self.lead_time = 0.0                   # the main animation's moment of the frame shown (s)
        self._lead_block = None
        self._hall = False                     # task 0736: a workshop's parts are on the page
        self._start = None                     # ... which then opens where the app's 3D view stands
        self._bends: dict = {}                 # ... and bends these parts itself (web3d_doors.Bend)
        self._around = None                    # task 0852n: what stands round the machine (web3d_around.Around)
        self._work: dict = {}                  # ... the export's times as worked out: "light" (an estimate), "rest" (s)
        self._ar: dict = {}                    # ... its objects' names -> how the page treats them

    # -- names
    def _name(self, ob, k: int, what: str = "Part") -> str:
        if self.hide_names:
            return f"{what} {k}"
        return str(ob.get(build.PROP_NAME) or ob.name)

    def _card(self, ob, labels: dict) -> str:
        """Only built-in groups are safe. A custom group can itself be a part name."""
        if not self.hide_names:
            return labels.get(ob.name) or shown_name(ob)
        from ..core import part_types, rules
        group = str(ob.get(build.PROP_GROUP) or "")
        if (group in rules.DEFAULT_GROUP_MATERIAL or part_types.look_for_group(group)
                or re.fullmatch(r"Colour #[0-9A-Fa-f]{6}", group)):
            return group
        return ""

    def steps(self):
        from . import web3d_sail
        rest = hold = None
        sails = web3d_sail.job(self)           # task 0844b: do the vessels sail on this page?
        try:
            if self.surroundings is not None:  # task 0106: the parts where they stand on a still sea; the page moves them
                from . import vessel_motion
                if vessel_motion.effective(self.scene):
                    from . import web3d_ride
                    hold = web3d_ride.held().__enter__()     # task 0866a: drawn things stay as the app has them now
                    # task 0858d: a crane's winch works on a page whose film and ship both move, else it stands still too
                    rest = vessel_motion.at_rest(self.scene, winches=bool(
                        self.animation and self.scene.fresing.anim_baked and self.surroundings.get("vessel")))
                    rest.__enter__()
                    self._rested = True
                    if sails:
                        self._sail = web3d_sail.Sail(self.scene, self.hide_names)
            for f in self._steps():
                if self.light == "LIVE":
                    yield f
                elif isinstance(f, tuple):     # the light bake: 30 … 80 %
                    yield 0.3 + 0.5 * f[1]
                else:                          # the looks before it (0 … 0.5 -> 0 … 30 %), the parts after it
                    yield f * 0.6 if f <= 0.5 else 0.8 + (f - 0.5) * 0.4
        finally:
            web3d_sail.job_done()
            if self._bake is not None:
                self._bake.close()
                self._bake = None
            if self._baker is not None:
                self._baker.close()
                self._baker = None
            if rest is not None:
                rest.__exit__(None, None, None)
            if hold is not None:
                hold.__exit__(None, None, None)

    def _steps(self):
        from . import spool
        self._spool_solids = spool.web_begin(self.scene)    # task 0174: the full layers as one solid on the page
        from . import lifting_landing, ops_screen_video
        stills, slack = None, []
        try:
            slack = lifting_landing.web_begin(self.scene)   # task 0852m: a lift's slings straight on the page
            stills = ops_screen_video.web_begin(self.scene)  # task 0579b3: each screen's still of the first frame
            yield from self._steps_inner()
        finally:
            ops_screen_video.web_end(stills)
            if self._drawn is not None:
                self._drawn.close()
            if self._around is not None:
                self._around.close()
            lifting_landing.web_end(slack)
            spool.web_end(self.scene, self._spool_solids)

    def _steps_inner(self):
        scene = self.scene
        self.text = "Reading the model"
        from . import close_up
        close_up.drop()                        # task 0918: the page takes Normal or Light, also when the view shows Close-up
        parts, marks = objects(scene)
        if not parts:
            raise RuntimeError("No part is shown: nothing to export")
        lit_parts = parts                      # baked light: what is shown at this frame
        parts = parts + weld_heats(scene)      # task 0369: the heat zones (not in the baked light: a tint on the part)
        if self.animation:
            from . import animation
            if animation.has_keys(scene):      # task 0111: tool copies and parts the animation shows later
                parts = parts + appearing(scene, parts)
        # task 0142: what modifiers draw (cables, ropes, hoses, spools, track and chain links) as Blender draws it
        from . import web3d_around, web3d_drawn
        mine = list(parts)                     # task 0852n: what the page frames (never 6 km of quay)
        if self.surroundings is not None:
            mn, mx = build.world_bounds(parts)
            around = web3d_around.Around(scene, self.surroundings, (np.array(mn) + np.array(mx)) / 2,
                                         float(np.linalg.norm(np.array(mx) - np.array(mn))))
            if around:
                self._around = around
                parts = parts + [ob for ob in around.people if ob not in parts]
        people = {ob.name for ob in parts} - {ob.name for ob in mine}
        parts = parts + [ob for ob in web3d_drawn.spool_objects(scene) if ob not in parts]
        from . import animation as _anim
        self._drawn = web3d_drawn.Drawn(scene, parts, animated=self.animation and _anim.has_keys(scene))
        parts = [ob for ob in parts if self._drawn.kind(ob) != web3d_drawn.HIDDEN]
        from . import maker_workshop, web3d_doors      # task 0736: the curtain and the panels a door's joint bends
        self._bends = web3d_doors.find(scene, parts, self._drawn)
        if any(maker_workshop.TAG in ob for ob in parts):
            self._hall = True
            self._start = maker_workshop.start_view(scene)
        left = [text for fn in hooks("WEB_LEFT") for text in fn(scene)]      # task 0735: said by name in the result
        if self._hall and self.light == "LIVE" and maker_workshop.lamp_lights(scene):
            left.append("the light of the workshop's lamps (Baked light brings it)")
        if left:
            self.result["left_out"] = left
        self._modes = {}
        self._view_box = None
        if self.surroundings is None:          # 0107 / 0134: the plain page, the project's light
            from . import surroundings
            self._floor = surroundings.floor_height(scene)
            mn, mx = build.world_bounds(parts)
            self._bounds = ([float(v) for v in mn], [float(v) for v in mx])
            if self.page and not self.animation:
                # Keep the existing list. The frame, geometry or visible parts can change
                # between this step and finish(), even on a static page.
                self._view_box = (_CHANGES[0], scene.frame_current_final, parts, (mn + mx) / 2)
        if self.surroundings is not None:
            from . import surroundings, web3d_env
            self._floor = surroundings.floor_height(scene)
            self._modes = web3d_env.vessel_modes(scene) if self.surroundings.get("vessel") else {}
            parts = parts + web3d_env.deck_objects(scene, self.surroundings)
            mn, mx = build.world_bounds([ob for ob in parts if ob.name not in people])   # the deck too: the page
            self._bounds = ([float(v) for v in mn], [float(v) for v in mx])              # frames the whole vessel
            if self._around is not None:                  # task 0852n
                for text in self._around.steps():
                    self.text = text
                    yield 0.015
                self._ar = {ob.name: how for ob, how in self._around.items}
                parts = parts + [ob for ob, _how in self._around.items]
            if self._rested:
                self._carried(parts + marks)
        if self.attended:                      # task 0852n: the rest of the work, as the panel works it out
            targets = light_targets(scene)
            ch = self.surroundings or {}
            self._work["rest"] = web3d_around.rest_work(
                len(targets), web3d_around._looks(targets), self.size,
                scene.frame_end - scene.frame_start + 1 if self.animation and _anim.has_keys(scene) else 0,
                web3d_around.seconds(scene, bool(ch.get("sea")), ch.get("around", ())))
        yield 0.02

        # -- looks
        # task 0161 (0147 row 10): parts with a marine look are baked on their own UVs; the rest share the tiles
        own_objs = [ob for ob in parts if needs_own_bake(ob)]
        own_set = {ob.name for ob in own_objs}
        # task 0369: weld beads and heat zones: one strip per weld look, along the weld's own UVs (``fr_weld``)
        weld_groups: dict = {}                 # material name -> [(object, its fr_weld UVs per triangle corner)]
        for ob in parts:
            if not weld_kind(ob) or ob.name in own_set:
                continue
            mat = ob.material_slots[0].material if ob.material_slots else None
            uv = weld_uv(self._drawn.mesh(ob), (1.0, 1.0)) if mat is not None else None
            if uv is not None:
                weld_groups.setdefault(mat.name, []).append((ob, uv))
        weld_set = {ob.name for obs in weld_groups.values() for ob, _uv in obs}
        looks: dict = {}
        for ob in parts:
            if ob.name in own_set or ob.name in weld_set:
                continue
            used = maker_workshop.used_slots(ob)      # task 0736: a workshop's part holds a slot for every surface
            for i, slot in enumerate(ob.material_slots):
                if used is not None and i not in used:
                    continue
                if slot.material is not None and look_key(ob, slot.material) not in looks:
                    looks[look_key(ob, slot.material)] = Look(slot.material, lamp=_lamp_level(ob, slot.material))
        decal_looks = {}
        for ob in marks:
            mat = ob.material_slots[0].material if ob.material_slots else None
            if mat is not None:
                decal_looks[ob.name] = Look(mat, decal=True)
        from ..core import assets_caps          # task 0364
        from . import web3d_size               # task 0737: looks with a size of their own
        self._sized = web3d_size.find(looks, [ob for ob in parts if ob.name not in own_set and ob.name not in weld_set],
                                      self._drawn.mesh,
                                      lambda m: assets_caps.pack_cap(is_pack_material(m), self.size, "look"))
        jobs, seen = [], set()
        for lk in looks.values():
            for key, (ch, sock) in lk.sockets().items():
                if key not in seen:
                    seen.add(key)
                    jobs.append((key, lk.mat, sock, KIND[ch]))
        tiles: dict = {}
        flat: dict = {}
        if jobs or decal_looks or own_objs or weld_groups:
            self._baker = Baker(scene)
        if jobs:                       # a quick look first: inputs that come out as one number need no full bake
            self.text = f"Looking at {len(jobs)} baked inputs"
            yield 0.04
            small = {}
            for start in range(0, len(jobs), 256):
                small.update(self._baker.tiles(jobs[start:start + 256], PROBE, self.size))
            keep = []
            for job in jobs:
                key, kind = job[0], job[3]
                probe = small[key]
                t = probe[..., :3] if kind != "value" else probe[..., :1]
                if core.is_flat(t) if kind != "normal" else core.normal_flat(t * 2.0 - 1.0):
                    flat[key] = flat_value(probe, kind)
                else:
                    keep.append(job)
            jobs = keep
        # a pack look is baked at most LOOK_PX px per 0.2 m whatever the export asks (its own atlases)
        pack_jobs = [j for j in jobs if assets_caps.lowered(is_pack_material(j[1]), self.size, "look")]
        taken = {id(j) for j in pack_jobs}
        groups = [(self.size, [j for j in jobs if id(j) not in taken]),
                  (assets_caps.pack_cap(True, self.size, "look"), pack_jobs)]
        self.lowered_looks = bool(pack_jobs)
        # task 0737: baked below at their own size; their places in the 20 cm atlases stay empty
        plain = {key for name, lk in looks.items() if name not in self._sized for key in lk.src.values()}
        elsewhere = seen - plain
        sized = [(sz, js[i:i + max(1, (core.ATLAS_MAX // sz) ** 2)]) for sz, js in groups if js
                 for i in range(0, len(js), max(1, (core.ATLAS_MAX // sz) ** 2))]
        sized = [(sz, batch) for sz, batch in sized if any(j[0] not in elsewhere for j in batch)]
        n_plain = sum(1 for _sz, batch in sized for j in batch if j[0] not in elsewhere)
        own_first = own_groups([own_share_key(ob, self._drawn.mesh(ob), self._drawn.place(ob)) for ob in own_objs])
        n_own = len(set(own_first))           # task 0189: one bake per group of copies
        n_bakes = len(sized) + len(self._sized) + len(decal_looks) + n_own + len(weld_groups)
        done = 0
        first = 0
        for sz, batch in sized:
            batch_all, batch = batch, [j for j in batch if j[0] not in elsewhere]
            self.text = f"Baking looks {first + 1}–{first + len(batch)} of {n_plain}"
            yield 0.05 + 0.45 * done / max(n_bakes, 1)
            baked = self._baker.tiles(batch_all, sz, skip=elsewhere)
            first += len(batch)
            for key, mat, sock, kind in batch:
                tile = baked.pop(key)
                t = finish_tile(tile, kind)
                if t is None:
                    flat[key] = flat_value(tile, kind)
                else:
                    tiles[key] = pack_tile(t, kind)
            del baked
            done += 1
        for k, (name, own_size) in enumerate(self._sized.items()):       # task 0737
            self.text = f"Baking the looks with a size of their own {k + 1} of {len(self._sized)}"
            yield 0.05 + 0.45 * done / max(n_bakes, 1)
            lk = looks[name]
            keys = {ch: own_size.tile.key() + key for ch, key in lk.src.items()}
            todo = {keys[ch]: (keys[ch], SOCKETS[ch], KIND[ch]) for ch in keys
                    if keys[ch] not in tiles and keys[ch] not in flat}
            if todo:
                for key, arr in web3d_size.bake(self._baker, lk, own_size, list(todo.values())).items():
                    kind = todo[key][2]
                    t = web3d_size.finish(arr, kind)
                    if t is None:
                        flat[key] = flat_value(arr, kind)
                    else:
                        tiles[key] = pack_tile(t, kind)
            lk.src = keys
            lk.tile = own_size.tile
            done += 1
        if self._sized:
            self.result["looks_sized"] = {n: [round(s.tile.pu, 3), round(s.tile.pv, 3), s.tile.w, s.tile.h]
                                          for n, s in self._sized.items()}
        decal_tiles: dict = {}
        for k, ob in enumerate(marks):
            lk = decal_looks.get(ob.name)
            if lk is None:
                continue
            self.text = f"Baking decal {k + 1} of {len(marks)}"
            yield 0.05 + 0.45 * done / max(n_bakes, 1)
            got = self._baker.decal(ob, lk, assets_caps.pack_cap(is_pack_material(lk.mat), self.size, "look"))
            for ch, arr in got.items():
                kind = KIND[ch]
                t = finish_tile(arr[..., None] if kind == "value" else arr, kind, decal=True)
                key = lk.src[ch]
                if t is None:
                    flat[key] = flat_value(arr[..., None] if kind == "value" else arr, kind)
                else:
                    tiles[key] = pack_tile(t, kind)
            done += 1
        weld_looks, weld_labels = {}, {}
        self._weld: dict = {}                  # part name -> (strip UVs per triangle corner, look name); None: not shown
        t_weld = time.perf_counter()
        for gi, (mname, obs) in enumerate(weld_groups.items()):
            self.text = f"Baking the welds {gi + 1} of {len(weld_groups)}"
            yield 0.05 + 0.45 * done / max(n_bakes, 1)
            got = self._weld_strip(obs, tiles, flat)
            done += 1
            if got is None:                    # a heat zone that shows nothing (painted over): left out
                for ob, _uv in obs:
                    self._weld[ob.name] = None
                continue
            lk, scale = got
            name = f"weld:{mname}"
            weld_looks[name] = lk
            weld_labels[name] = ("Weld heat zone" if lk.weld == "heat" else "Weld") + \
                f" · {mname[len('FR weld '):] if mname.startswith('FR weld ') else mname}"
            for ob, uv in obs:
                self._weld[ob.name] = (uv / np.array(scale), name)
        if weld_groups:
            self.result["welds"] = {"looks": len(weld_looks), "objects": sum(1 for v in self._weld.values() if v),
                                    "left_out": sum(1 for v in self._weld.values() if v is None),
                                    "seconds": round(time.perf_counter() - t_weld, 2)}
        own_looks: dict = {}                   # look name -> Look (one per slot of each part baked on its own)
        own_labels: dict = {}
        self._own: dict = {}                   # part name -> (bake UVs per corner, look name per slot)
        own_mm = []
        t_own = time.perf_counter()
        if own_objs:
            from . import lightbake
            area = sum(lightbake._world_area(lightbake._read_mesh(self._drawn.mesh(ob)), self._drawn.place(ob))
                       for ob in own_objs)
            own_px = assets_caps.pack_cap(any(is_pack_material(sl.material) for ob in own_objs for sl in ob.material_slots),
                                          self.size, "look")
            own_tpm = core.own_tpm(own_px, area, self.marine_detail)
        # task 0189 (0183 row 9): copies that bake the same pictures share one bake (``own_share_key``)
        n_shared = 0
        for i, ob in enumerate(own_objs):
            if own_first[i] != i:              # the same pictures, UVs and looks as the part baked first
                self._own[ob.name] = self._own[own_objs[own_first[i]].name]
                n_shared += 1
                continue
            me_ob, mw_ob = self._drawn.mesh(ob), self._drawn.place(ob)
            self.text = f"Baking the marine looks {i + 1 - n_shared} of {n_own}"
            yield 0.05 + 0.45 * done / max(n_bakes, 1)
            lks = [Look(sl.material) if sl.material is not None else None for sl in ob.material_slots] or [None]
            got = self._baker.own(ob, me_ob, mw_ob, lks, own_tpm, self.marine_detail)
            own_mm.append(1000.0 / got["tpm"])
            keys = {}
            for ch, arr in got["channels"].items():
                kind = KIND[ch]
                key = f"own:{ob.name}:{ch}"
                keys[ch] = key
                covered = arr[arr[..., 3] > 0.5].reshape(1, -1, 4)       # the texels on the part (alpha 1)
                if not covered.size or finish_tile(covered, kind, decal=True) is None:
                    flat[key] = flat_value(covered if covered.size else arr, kind)
                else:
                    tiles[key] = pack_tile(finish_tile(arr, kind, decal=True), kind)
            names = []
            for k, lk in enumerate(lks):
                if lk is None:
                    names.append(None)
                    continue
                c = copy.copy(lk)
                c.own = True
                c.src = dict(keys)             # every slot reads the part's pictures (a slot's numbers are baked in)
                name = f"own:{ob.name}:{k}"
                own_looks[name] = c
                own_labels[name] = f"{lk.mat.name} · {ob.get(build.PROP_NAME) or ob.name}"
                names.append(name)
            self._own[ob.name] = (got["uv"], names, ob.name)
            done += 1
        if own_objs:
            self.result["own"] = {"parts": len(own_objs), "bakes": len(own_objs) - n_shared,
                                  "finest_mm": round(min(own_mm), 2), "coarsest_mm": round(max(own_mm), 2),
                                  "seconds": round(time.perf_counter() - t_own, 2)}
        if self._baker is not None:
            self._baker.close()
            self._baker = None

        # -- baked light (task 0107)
        if self.light != "LIVE":
            yield from self._bake_light(lit_parts, marks)

        # -- materials
        self.text = "Writing the looks"
        yield 0.5
        mat_index: dict = {}
        cache: dict = {}
        own_uv: set = set()                    # task 0117: materials with a mesh model's own picture
        for k, (name, lk) in enumerate(list(looks.items()) + list(own_looks.items()) + list(weld_looks.items())
                                       + [(f"decal:{n}", lk) for n, lk in decal_looks.items()]):
            label = (f"Look {k + 1}" if self.hide_names else own_labels.get(name) or weld_labels.get(name) or
                     (name[3:] if name.startswith("FR ") else name).replace("decal:", "Decal "))
            mat = self._material(lk, label, tiles, flat, cache)
            same = json.dumps({k: v for k, v in mat.items() if k != "name"}, sort_keys=True)
            if self.hide_names and same in cache:          # two groups that look alike: one material
                mat_index[name] = cache[same]
                continue
            if self.hide_names:
                mat["name"] = f"Look {len(self.gltf.doc['materials']) + 1}"
            mat_index[name] = cache[same] = self.gltf.material(mat)
        own_uv = {mat_index[name] for name, lk in looks.items() if lk.file_image is not None and name in mat_index}
        self._coords = {mat_index[n]: s.coords for n, s in self._sized.items() if n in mat_index}      # task 0737
        self._mat_index = mat_index            # task 0575: the milled block's cut look (web3d_stock)
        light = self._light_textures() if self._lit is not None else None
        self._light_info = light

        # -- meshes and parts
        unique = {}
        for ob in parts + marks:
            me = self._drawn.mesh(ob)
            unique.setdefault(me.name_full, me)
        tri_total = sum(len(me.loop_triangles) for me in unique.values())
        packed = tri_total >= core.COMPRESS_FROM if self.compress is None else bool(self.compress)
        self.gltf.compress = packed
        if packed:
            meshopt_native()
        self.result["compressed"] = packed
        root = self.gltf.node({"name": "Model", "rotation": list(core.Z_UP_TO_Y_UP)})
        self._decal_meshes = {ob.parent.data.name_full for ob in marks
                              if ob.parent is not None and ob.parent.type == "MESH" and ob.parent.data is not None}
        mesh_of: dict = {}
        self._welded: dict = {}                # mesh -> (first corner of each vertex, vertex of each corner)
        self._nodes = []                       # (object, node index)
        self._ar_meshes = {self._drawn.mesh(ob).name_full for ob in parts if ob.name in self._ar}
        triangles = 0
        everything = [(ob, False) for ob in parts] + [(ob, True) for ob in marks]
        from . import condition
        worn: dict = {}
        from . import animation as _an
        labels = {} if self.hide_names else part_labels(scene, animated=bool(self.animation and _an.has_keys(scene)))
        for k, (ob, is_decal) in enumerate(everything):
            me = self._drawn.mesh(ob)
            own = self._own.get(ob.name) if not is_decal else None
            weld = self._weld.get(ob.name, False) if not is_decal else False
            if weld is None:                   # task 0369: a heat zone with nothing to show
                continue
            if weld:                           # task 0369: its weld look's strip, along the weld's own UVs
                mats = (mat_index.get(weld[1], -1),)
                key = (me.name_full, mats, False, "weld:" + ob.name)
                if key not in mesh_of:
                    mesh_of[key] = self._mesh(me, mats, False, True, len(mesh_of) + 1,
                                              light["first_uv"].get(me.name_full) if light else None, bake_uv=weld[0])
                    if weld_kind(ob) == "heat":        # task 0382: where its seam piece starts and ends
                        self._weld_ends(mesh_of[key][0], me)
            elif is_decal:
                mats = (mat_index.get(f"decal:{ob.name}", -1),)
            elif own is not None:              # task 0161: its own looks, on its own UVs
                mats = tuple(mat_index.get(n, -1) if n is not None else -1 for n in own[1])
            else:
                mats = tuple(mat_index.get(look_key(ob, s.material), -1) if s.material is not None else -1
                             for s in ob.material_slots) or (-1,)
                tone = condition.web_tone(ob)          # task 0848: a worn machine: its looks in its parts' tones
                if tone is not None:
                    mats = tuple(self._toned(i, tone, worn) if i >= 0 else i for i in mats)
            if not weld:
                key = (me.name_full, mats, is_decal, own[2] if own is not None else "")   # 0189: shared bakes
            if own is not None and key not in mesh_of:
                mesh_of[key] = self._mesh(me, mats, False, True, len(mesh_of) + 1,
                                          light["first_uv"].get(me.name_full) if light else None, bake_uv=own[0])
            if key not in mesh_of and ob.name in self._bends and not is_decal:      # task 0736: bent by the page
                mesh_of[key] = self._bent_mesh(self._bends[ob.name], me, mats, len(mesh_of) + 1, light)
            if key not in mesh_of:
                need_uv = is_decal or any(_textured(self.gltf.doc["materials"][m]) for m in mats if m >= 0)
                own = not is_decal and any(m in own_uv for m in mats) and me.uv_layers.active is not None
                mesh_of[key] = self._mesh(me, mats, is_decal, need_uv, len(mesh_of) + 1,
                                          light["first_uv"].get(me.name_full) if light else None, own_uv=own)
            mesh, tris = mesh_of[key]
            src_mesh = mesh
            if light is not None:
                mesh = self._lit_mesh(ob, mesh, light)
            if mesh != src_mesh and src_mesh in self._faces:          # a baked copy keeps its mesh's triangles
                self._faces[mesh] = self._faces[src_mesh]
            triangles += tris
            mw = self._drawn.place(ob)
            node = {"name": self._name(ob, k + 1, "Decal" if is_decal else "Part")}
            how = self._ar.get(ob.name)        # task 0852n: the quay, the ground, a hall – no part of the machine
            if not _is_identity(mw):
                node["matrix"] = _matrix_list(mw)
            mode = self._modes.get(ob.name)
            if mode:                           # task 0106: stays still / level while the vessel moves
                node["extras"] = {"fr_vm": mode}
            if how:
                node.setdefault("extras", {})["fr_ar"] = how
            card = "" if is_decal or how else self._card(ob, labels)
            ride = self._rides.items.get(ob.name) if self._rides is not None else None
            if ride is not None and ride.groups and self._drawn.kind(ob) == web3d_drawn.RIGID:      # task 0866a
                self._ride_nodes[ob.name] = (ride.groups, ride.base, ride.last[None])
            elif ride is not None and ride.shape is not None:            # (a chain drawn as one mesh: point by point)
                node.setdefault("extras", {})["fr_ride"] = ride.shape
                self._rode = True
            if card:                           # task 0135: the part's card in the page
                node.setdefault("extras", {})["fr_card"] = card
            if is_decal:                       # task 0135: the page's tools look through a sticker to its part
                node.setdefault("extras", {})["fr_decal"] = 1
            self._nodes.append((ob, self.gltf.place_mesh(node, mesh, root)))
            if k % 20 == 0:
                self.text = f"Writing part {k + 1} of {len(everything)}"
                yield 0.5 + 0.4 * k / max(len(everything), 1)

        for bend in self._bends.values():      # task 0736: each such door's joint as a place without a mesh
            node = next((n for ob, n in self._nodes if ob == bend.ob), None)
            if node is None:
                continue
            by = next((n for ob, n in self._nodes if ob == bend.motion), None)
            if by is None:
                by = self.gltf.node({"name": f"Door {len(self._nodes) + 1}", "matrix": _matrix_list(bend.motion.matrix_world)},
                                    root)
                self._nodes.append((bend.motion, by))
            self.gltf.doc["nodes"][node].setdefault("extras", {})["bend"] = bend.spec(by)
        if self._bends:
            self.result["bent"] = len(self._bends)
        from . import web3d_rope               # task 0613c: the cranes' reeved ropes, on the parts just placed
        self._ropes = web3d_rope.read(self)

        # -- motion
        anim = False
        if self.animation:
            from . import animation
            if animation.has_keys(scene):
                anim = yield from self._motion()
                if anim:                       # task 0575: the milled block, cut as the program plays
                    from . import web3d_stock
                    yield from web3d_stock.add(self)
        if anim:                               # task 0310: the sliders' parts stand as at the frame shown
            fps = scene.render.fps / scene.render.fps_base
            self.lead_time = max(0.0, (scene.frame_current - scene.frame_start) / fps)
        if self.lead_motions:
            from . import web3d_lead
            self.text = "Reading the lead motions"
            yield 0.985
            from . import swing, web3d_xview           # task 0480g: the exploded views as sliders beside them
            with swing.straight(scene) as swings:      # task 0803a: the sliders show loads that hang straight
                self._lead_block = web3d_xview.read(self, web3d_lead.read(self))
                if swings and self._lead_block is not None:
                    self._stand_straight()
            if swings:
                scene.frame_set(scene.frame_current)
        if not self._tubes_done:               # task 0142: the drawn tubes at the frame shown (their looks' stripes)
            self._drawn.read(bpy.context.evaluated_depsgraph_get(), {})
            self._tubes(np.zeros(1))
        self._rides_out(self._times)
        self.result.update(triangles=triangles, parts=len(parts), decals=len(marks), animated=anim,
                           drawn=self._drawn.counts())
        self._write_faces()
        if self._around is not None:           # task 0852n: read while its copies are there (gone after the steps)
            self._around.read(self)
        yield 1.0

    def _toned(self, index: int, tone: tuple, made: dict) -> int:
        """Task 0848: a look in a worn part's tone (made once per look and tone)."""
        if (index, tone) not in made:
            from . import condition
            mat = condition.web_material(self.gltf.doc["materials"][index], tone)
            mat["name"] = f"Look {len(self.gltf.doc['materials']) + 1}" if self.hide_names else f"{mat['name']} (worn)"
            made[index, tone] = self.gltf.material(mat)
            if index in self._coords:
                self._coords[made[index, tone]] = self._coords[index]
        return made[index, tone]

    def _material(self, lk: Look, label: str, tiles: dict, flat: dict, cache: dict) -> dict:
        def get(ch, default):
            key = lk.src.get(ch)
            if key is not None:
                if key in tiles:
                    return tiles[key]
                return flat.get(key, default)
            return lk.const.get(ch, default)

        color = get("color", (0.8, 0.8, 0.8))
        alpha = get("alpha", 1.0)
        rough = get("rough", 0.5)
        metal = get("metal", 0.0)
        normal = get("normal", None)
        coat_n = get("coat_normal", None)
        pbr: dict = {}
        mat: dict = {"name": label, "pbrMetallicRoughness": pbr, "doubleSided": not lk.one_sided}
        wrap = (core.REPEAT, core.CLAMP) if lk.weld or (lk.tile is not None and lk.tile.clamp_v) else core.CLAMP if (lk.decal or lk.own) else core.REPEAT

        def tex_info(index):                    # tiled looks: the parts' UVs are 16-bit, in 1/UV_Q tile
            info = {"index": index}
            if not (lk.decal or lk.own):
                info["extensions"] = (json.loads(json.dumps(core.UV_TRANSFORM)) if lk.tile is None
                                      else lk.tile.transform())
            return info

        c_tex = isinstance(color, np.ndarray)
        a_tex = isinstance(alpha, np.ndarray)
        if lk.file_image is not None:          # task 0117: the file's own picture on the part's own UVs
            key = ("file", lk.file_image.name_full)
            if key not in cache:
                cache[key] = self.gltf.texture(picture_bytes(lk.file_image), wrap=core.REPEAT)
            pbr["baseColorTexture"] = {"index": cache[key]}
            pbr["baseColorFactor"] = [float(x) for x in color] + [1.0 if a_tex else float(alpha)]
        elif c_tex or a_tex:
            key = ("color", lk.src.get("color"), lk.src.get("alpha"), None if c_tex else color,
                   None if a_tex else alpha)
            if key not in cache:
                h, w = (color if c_tex else alpha).shape[:2]          # tiles are 8-bit already (pack_tile)
                rgb = color if c_tex else np.full((h, w, 3), 255, np.uint8)
                px = rgb
                if a_tex:
                    px = np.concatenate([rgb, alpha[..., None]], axis=2)
                cache[key] = self.gltf.texture(encode(px, "color"), wrap=wrap)
            pbr["baseColorTexture"] = tex_info(cache[key])
            fac = [1.0, 1.0, 1.0] if c_tex else [float(x) for x in color]
            pbr["baseColorFactor"] = fac + [1.0 if a_tex else float(alpha)]
        else:
            pbr["baseColorFactor"] = [float(x) for x in color] + [float(alpha)]
        if a_tex:
            mat["alphaMode"] = "BLEND" if (lk.decal or lk.weld == "heat") else "MASK"
            if mat["alphaMode"] == "MASK":
                mat["alphaCutoff"] = 0.5
        elif float(alpha) < 0.999:
            mat["alphaMode"] = "BLEND"
        r_tex, m_tex = isinstance(rough, np.ndarray), isinstance(metal, np.ndarray)
        if r_tex or m_tex:
            key = ("orm", lk.src.get("rough"), lk.src.get("metal"))
            if key not in cache:
                h, w = (rough if r_tex else metal).shape[:2]
                px = np.zeros((h, w, 3), np.uint8)
                px[..., 0] = 255
                px[..., 1] = rough if r_tex else 255
                px[..., 2] = metal if m_tex else 255
                cache[key] = self.gltf.texture(encode(px, "orm"), wrap=wrap)
            pbr["metallicRoughnessTexture"] = tex_info(cache[key])
        pbr["roughnessFactor"] = 1.0 if r_tex else float(np.clip(rough, 0.0, 1.0))
        pbr["metallicFactor"] = 1.0 if m_tex else float(np.clip(metal, 0.0, 1.0))

        def normal_texture(arr, src_key):
            key = ("normal", src_key)
            if key not in cache:
                cache[key] = self.gltf.texture(encode(arr, "normal"), wrap=wrap)
            return tex_info(cache[key])

        if isinstance(normal, np.ndarray):
            mat["normalTexture"] = normal_texture(normal, lk.src["normal"])
        ext: dict = {}
        if lk.extra.get("coat", 0.0) > 0.0:
            cc = {"clearcoatFactor": float(lk.extra["coat"]), "clearcoatRoughnessFactor": float(lk.extra["coat_rough"])}
            if isinstance(coat_n, np.ndarray):
                cc["clearcoatNormalTexture"] = normal_texture(coat_n, lk.src["coat_normal"])
            ext["KHR_materials_clearcoat"] = cc
        if lk.extra.get("transmission", 0.0) > 0.0:
            ext["KHR_materials_transmission"] = {"transmissionFactor": float(lk.extra["transmission"])}
            ext["KHR_materials_ior"] = {"ior": float(lk.extra["ior"])}
        strength = lk.extra.get("emission_strength", 0.0)
        if strength > 0.0 and max(lk.extra.get("emission", (0, 0, 0))) > 0.0:
            mat["emissiveFactor"] = [float(min(1.0, c)) for c in lk.extra["emission"]]
            if strength != 1.0:
                ext["KHR_materials_emissive_strength"] = {"emissiveStrength": float(strength)}
        if ext:
            mat["extensions"] = ext
        if lk.keep and "cut" in self._ar.values():        # task 0852n: a hall's floor and walls are never cut away
            mat["extras"] = {"fr_keep": 1}
        if lk.weld:                            # task 0369: the page draws a heat zone over its part, casting no shadow
            mat["extras"] = {"fr_weld": lk.weld}
            if lk.weld_fade > 0.0:             # task 0382: the heat zone fades out at an open seam's ends
                mat["extras"]["fr_fade"] = round(float(lk.weld_fade), 6)
        return mat

    def _weld_ends(self, mesh: int, me) -> None:
        """Task 0382: the attribute ``_FR_END`` (metres from the seam piece's start, to its end) on a heat zone's mesh;
        the page fades the zone out over the material's ``fr_fade`` metres."""
        ends = weld_ends(me)
        if ends is None or mesh not in self._welded:
            return
        first, _inverse = self._welded[mesh]
        vals = np.clip(ends[first], -1000.0, 1000.0).astype(np.float32)
        acc = self.gltf.vertex_attribute(mesh, vals, "VEC2", core.FLOAT, normalized=False)
        for p in self.gltf.doc["meshes"][mesh]["primitives"]:
            p["attributes"]["_FR_END"] = acc

    def _weld_strip(self, obs: list, tiles: dict, flat: dict):
        """Task 0369: bake one weld look (the objects ``obs`` share its material) as a strip along the weld's own UVs
        (``Baker.weld``) into ``tiles`` / ``flat``. Returns (its Look, (metres along, v across) of one strip), or None
        for a heat zone that shows nothing."""
        from ..core import welds as weld_core
        from . import lightbake, weld_looks
        ob0 = obs[0][0]
        kind = weld_kind(ob0)
        mat = ob0.material_slots[0].material
        lk = Look(mat)
        try:
            look = json.loads(mat.get(weld_looks.TAG, "") or "{}")
        except (TypeError, ValueError):
            look = {}
        along, w, h = core.weld_strip(weld_core.RIPPLE.get(look.get("process", "MAG"), 0.0016), self.size)
        jobs = [(ch, KIND[ch], None) for ch in lk.src if ch != "coat_normal"]
        bump = weld_bump(mat) if "normal" in lk.src else None
        if bump is not None:                   # the ripples' height, their normals worked out below
            jobs = [j for j in jobs if j[0] != "normal"] + [("height", "value", bump[0])]
        const = dict(lk.const)
        if kind == "heat":
            cover = weld_cover(mat)
            if isinstance(cover, tuple):
                jobs = [j for j in jobs if j[0] != "alpha"] + [("alpha", "value", cover)]
            elif cover < 0.02:
                return None
            else:
                const["alpha"] = float(cover)
            v_max = max(float(uv[:, 1].max()) for _ob, uv in obs)      # metres out from the toe
            across = v_max
        else:
            v_max = 1.0                                                 # toe to toe
            area = length = 0.0
            for ob, uv in obs:
                area += lightbake._read_mesh(self._drawn.mesh(ob)).area
                length += float(uv[:, 0].max() - uv[:, 0].min())
            across = area / length if length > 1e-6 else 0.008
        v_max = max(v_max, 1e-4)
        across = max(across, 1e-4)
        got = self._baker.weld(lk, jobs, along, across, v_max, w, h) if jobs else {}
        if "height" in got:
            hgt = core.seamless_along(got.pop("height")[..., 0])
            n = height_normals(hgt, along, across, bump[1], bump[2])
            packed = np.concatenate([n * 0.5 + 0.5, np.ones(n.shape[:2] + (1,), np.float32)], axis=-1)
            got["normal"] = packed
        keys = {}
        for ch, arr in got.items():
            kd = KIND.get(ch, "value")
            key = f"weld:{mat.name}:{ch}"
            keys[ch] = key
            t = finish_tile(arr, kd, decal=True)
            if t is None:
                flat[key] = flat_value(arr, kd)
                continue
            t = core.seamless_along(t)
            if kd == "normal":
                t = t / np.maximum(np.linalg.norm(t, axis=-1, keepdims=True), 1e-6)
            tiles[key] = pack_tile(t, kd)
        if kind == "heat" and "alpha" in keys and keys["alpha"] in flat and float(flat[keys["alpha"]]) < 0.02:
            return None
        c = copy.copy(lk)
        c.own = True
        c.weld = kind
        if kind == "heat":                     # task 0382: the app's look fades over 0.6 x the zone's width
            c.weld_fade = 0.6 * max(float(look.get("w", 0.0) or 0.0), 1e-4)
        c.src = keys
        c.const = const
        return c, (along, v_max)

    def _mesh(self, me, mats: tuple, is_decal: bool, need_uv: bool, number: int,
              light_uv: np.ndarray | None = None, own_uv: bool = False,
              bake_uv: np.ndarray | None = None, bend=None) -> tuple[int, int]:
        """``own_uv``: the mesh's own UVs (a mesh model's picture, task 0117), not the tiles' box UVs. ``bake_uv``:
        the UVs of a part's own bake (task 0161), per corner of the mesh's triangles."""
        co, vert, nrm, uv, mi = mesh_arrays(me, own_uv=is_decal or own_uv, uv=need_uv and bake_uv is None)
        if bake_uv is not None:
            uv, own_uv = np.asarray(bake_uv, np.float32), True
        if bend is not None and uv is not None:          # task 0736: a curtain's look lies on it as when it is shut
            uv = core.box_uv(rest_co(me if bend.kind == "feed" else bend.ob.data), vert.reshape(-1, 3)).reshape(-1, 2)
        if bend is not None and bend.hang:               # task 0803c: the page leans a rope from where it hangs straight
            co = np.array(co)
            co[:, 0] = rest_co(bend.ob.data)[:, 0]
        keep_uv = False
        if uv is not None and not (is_decal or own_uv) and any(m in self._coords for m in mats):         # task 0737
            from . import web3d_size
            uv, keep_uv = web3d_size.corner_uv(me, co, vert, mi, uv, [self._coords.get(m, "") for m in mats],
                                               rest_co(bend.ob.data) if bend is not None else None)
        vidx, qn, uvw, inverse, first = core.weld(vert, nrm, uv, light_uv, corners=True)
        tri = inverse.reshape(-1, 3)
        groups = []
        for slot in sorted(set(mi.tolist())):
            m = mats[slot] if 0 <= slot < len(mats) else mats[0]
            groups.append((m, tri[mi == slot]))
        name = f"Mesh {number}" if self.hide_names else me.name
        step = core.POS_STEP if (is_decal or me.name_full in self._decal_meshes) else core.POS_STEP_BIG
        k = self.gltf.mesh(name, co[vidx], qn, uvw, groups, max_step=step, tiled_uv=not (is_decal or own_uv),
                           keep_uv=keep_uv)
        self._welded[k] = (first, inverse)
        if bend is not None:                             # task 0736: where each point stands when the door is shut
            from ..core import web3d_doors as wd
            acc = self.gltf.vertex_attribute(k, bend.rest()[vidx], "VEC3", core.FLOAT, normalized=False)
            for p in self.gltf.doc["meshes"][k]["primitives"]:
                p["attributes"][wd.ATTRIBUTE] = acc
        if self.faces and not is_decal and me.name_full not in self._ar_meshes:
            got = face_data(me, co, vert.reshape(-1, 3), mi, self.gltf.dequantize[k])
            if got is not None:
                self._faces[k] = got
        return k, len(tri)

    def _bent_mesh(self, bend, me, mats: tuple, number: int, light) -> tuple[int, int]:
        """Task 0736: a curtain's / the panels' mesh at the frame shown, with each point's place when shut."""
        need_uv = any(_textured(self.gltf.doc["materials"][m]) for m in mats if m >= 0)
        got = self._mesh(me, mats, False, need_uv, number, light["first_uv"].get(me.name_full) if light else None,
                         bend=bend)
        self._faces.pop(got[0], None)
        return got

    def _write_faces(self) -> None:
        """Task 0135: the face data of every written mesh (core/web3d_faces.py ``write``)."""
        from ..core import web3d_faces as wf
        self.result["face_bytes"] = wf.write(self.gltf, self._faces)

    # -- baked light (task 0107)
    def _bake_light(self, parts, marks):
        from . import lightbake, web3d_drawn
        bent = {ob.name: self._drawn.mesh(ob) for ob in parts if ob.name in self._bends}     # task 0736
        targets = [ob for ob in parts + marks if not web3d_drawn.shaped(ob) or ob.name in bent]
        live = [ob for ob in parts if web3d_drawn.shaped(ob) and ob.name not in bent]  # hoses and cables stay live
        ch = self.surroundings or {}
        sky = None
        if ch.get("sky_source") == "TIME":
            sky = {"sun_height": float(ch["sun_height"]), "sun_direction": float(ch["sun_direction"])}
        device = self.scene.cycles.device if hasattr(self.scene, "cycles") else ""
        est = lightbake.quick_estimate(targets, self.light, self.light_quality, self.light_texels or None, device)
        self._work["light"] = est              # task 0852n: against what it takes (``web3d_around.note_times``)
        if not self.attended:                  # task 0742: no one to ask – bake anyway, say so once
            from . import web3d_around
            secs = web3d_around.bake_seconds(est)
            if long_bake(secs):
                self.long_note = long_bake_line(secs, est["gpu"])
                print("Fresing Render web 3D:", self.long_note)
        more: dict = {}
        if self._hall:                         # task 0736: the hall's lamps light it, as in the app
            from . import maker_workshop
            more = {"more_lamps": maker_workshop.lamp_lights(self.scene)}
        if bent:
            more["meshes"] = bent
        self._bake = lightbake.Bake(targets, self.light, sky=sky, occluders=live, quality=self.light_quality,
                                    texels_per_m=self.light_texels or None, samples=self.light_samples or None,
                                    scene=self.scene, **more)
        for f in self._bake.steps():
            self.text = self._bake.text
            yield ("light", f)
        self._lit = self._bake.result
        self._bake = None

    def _light_textures(self) -> dict:
        """The atlases as pictures and the scale of the light factors: {"scale", "atlas" (texture index per
        atlas), "lit" {(material, atlas): material}, "first_uv" {mesh name: a copy's light UVs}, "ref"}."""
        from ..core import lightmap as lm
        res = self._lit
        ref = np.maximum(np.asarray(res.reference, np.float64), 1e-6)
        factors = [a / ref for a in res.atlases]
        factors += [it.corners / ref for it in res.items.values() if it.kind == "VERTEX"]
        scale = lm.scale_of(factors) if factors else 1.0
        before = self.gltf.image_bytes
        atlas = []
        for a in res.atlases:
            atlas.append(self.gltf.texture(best(lm.encode(a / ref, scale), "light", LIGHT_JPG), wrap=core.CLAMP))
        first_uv = {}
        by_name = {it.name: it for it in res.items.values()}
        for ob in self.scene.objects:
            it = by_name.get(ob.name)
            if it is not None and it.kind == "MAP" and it.uv is not None and ob.data is not None:
                first_uv.setdefault(self._drawn.mesh(ob).name_full, it.uv)
        self._light_bytes = self.gltf.image_bytes - before
        return {"scale": scale, "atlas": atlas, "lit": {}, "first_uv": first_uv, "ref": ref, "by_name": by_name,
                "px": [int(max(np.asarray(a).shape[:2])) for a in res.atlases]}

    def _lit_mesh(self, ob, mesh: int, light: dict) -> int:
        """The mesh a baked copy shows: ``mesh`` plus its own light UVs or light per vertex."""
        from ..core import lightmap as lm
        it = light["by_name"].get(ob.name)
        if it is None:
            return mesh
        first, inverse = self._welded[mesh]
        start = len(self.gltf._bin)
        if it.kind == "MAP" and it.uv is not None:
            uv = np.asarray(it.uv, np.float64)[first]
            uv[:, 1] = 1.0 - uv[:, 1]                    # glTF's V runs down the picture
            # task 0175: steps of at most a quarter texel of the atlas (12 bits on 2048 px), scaled back by the
            # material's texture transform – small numbers meshopt packs tighter (6.7 -> 4.1 MB on the demo)
            steps = light_steps(light["px"][it.atlas])
            q = np.clip(np.round(uv * steps), 0, steps).astype(np.uint16)
            acc = self.gltf.vertex_attribute(mesh, q, "VEC2", core.USHORT)
            swap = {}
            for p in self.gltf.doc["meshes"][mesh]["primitives"]:
                m = p.get("material")
                key = (m, it.atlas)
                if key not in light["lit"]:
                    mat = (json.loads(json.dumps(self.gltf.doc["materials"][m])) if m is not None else
                           {"name": "Look", "pbrMetallicRoughness": {"baseColorFactor": [0.8, 0.8, 0.8, 1.0],
                                                                     "metallicFactor": 0.0, "roughnessFactor": 0.5}})
                    f = 65535.0 / light_steps(light["px"][it.atlas])
                    mat["occlusionTexture"] = {"index": light["atlas"][it.atlas], "texCoord": 1}
                    if abs(f - 1.0) > 1e-9:
                        mat["occlusionTexture"]["extensions"] = {"KHR_texture_transform": {"scale": [f, f]}}
                    mat["name"] = f"{mat.get('name', 'Look')} · light {it.atlas + 1}"
                    light["lit"][key] = self.gltf.material(mat)
                swap[m] = light["lit"][key]
            k = self.gltf.mesh_variant(mesh, {"TEXCOORD_1": acc}, swap)
        elif it.kind == "VERTEX" and it.corners is not None:
            n = len(first)
            v = np.zeros((n, 3), np.float64)
            c = np.zeros(n, np.float64)
            np.add.at(v, inverse, it.corners)
            np.add.at(c, inverse, 1.0)
            f = v / np.maximum(c, 1.0)[:, None] / light["ref"]
            acc = self.gltf.vertex_attribute(mesh, lm.encode(f, light["scale"]), "VEC3", core.UBYTE)
            k = self.gltf.mesh_variant(mesh, {"_FR_LIGHT": acc})
        else:
            return mesh
        self._light_bytes += len(self.gltf._bin) - start
        return k

    def _motion(self):
        scene = self.scene
        fps = scene.render.fps / scene.render.fps_base
        frames = list(range(scene.frame_start, scene.frame_end + 1))
        if len(frames) < 2:
            return False
        keep = scene.frame_current
        obs = [ob for ob, _ in self._nodes]
        mats = np.empty((len(frames), len(obs), 4, 4), np.float32)
        curves = [visibility_curve(ob) for ob in obs]
        shown = np.ones((len(frames), len(obs)), bool)     # task 0111: keyed visibility (tool copies)
        from . import web3d_drawn
        ridden = self._drawn.ridden(web3d_drawn.RIGID)
        rigid = {j: self._drawn.items[ob.name] for j, ob in enumerate(obs)
                 if self._drawn.kind(ob) == web3d_drawn.RIGID}
        from . import web3d_film                # task 0252: the video's Animation camera, read on the same frames
        if web3d_film.camera(scene) is not None:
            self._film = web3d_film.Film(scene, self._nodes, self._drawn.place, **self.film_want)
            if self._sail is not None:
                from . import web3d_ride
                self._film.carry = web3d_ride.added
        from . import web3d_env
        bed = [] if self.surroundings is not None and web3d_env.seabed_object(scene) is not None else None
        try:
            for i, f in enumerate(frames):
                scene.frame_set(f)
                if self._rides is not None:
                    self._rides.at(f)
                if bed is not None:            # task 0143: the seabed moves aft with a cable into the sea
                    bed.append(web3d_env.bed_xy(scene))
                now = {}
                for j, ob in enumerate(obs):
                    if curves[j] is not None and not shown_at(curves[j], f):
                        shown[i, j] = False    # hidden: not worked out by Blender, its place is held below
                        now[ob.name] = False
                        mats[i, j] = mats[i - 1, j] if i else np.array(self._drawn.place(ob))
                        continue
                    mats[i, j] = np.array(ob.matrix_world)
                self._drawn.read(bpy.context.evaluated_depsgraph_get(), now)
                if ridden:
                    self._rides.note(ridden)
                if self._film is not None:
                    self._film.read(f)
                if i % 10 == 0:
                    self.text = f"Reading the motion: frame {f} of {frames[-1]}"
                    yield 0.9 + 0.08 * i / len(frames)
        finally:
            scene.frame_set(keep)
            if self._rides is not None:
                self._rides.at(keep)
        for j, it in rigid.items():            # task 0142: a link moved by its modifier: the move on its place
            mv = web3d_drawn.moves(it)
            if mv is None:                     # its modifier changes its shape, not only its place
                mv = np.tile(it.move, (len(frames), 1, 1))
                self.result.setdefault("drawn_still", []).append(it.name)
            mats[:, j] = (mats[:, j].astype(np.float64) @ mv).astype(np.float32)
            if it.name in ridden:              # task 0866a: with what carries it
                mats[:, j], shares = self._rides.track(it.name, mats[:, j])
                if it.name in self._ride_nodes:
                    self._ride_nodes[it.name] = (*self._ride_nodes[it.name][:2], shares)
        for j in np.where(~shown.all(axis=0))[0]:  # hidden at the start: the place where it first shows
            first = int(np.argmax(shown[:, j])) if shown[:, j].any() else 0
            mats[:first, j] = mats[first, j]
        times = self._times = (np.array(frames, np.float64) - frames[0]) / fps
        if bed:
            self._bed_track = (times, np.array(bed, np.float64))
        blink = ~shown.all(axis=0)
        moving = np.where((np.abs(mats - mats[:1]).max(axis=(0, 2, 3)) > 1e-6) | blink)[0]
        tubes = self._tubes(times)
        if self._film is not None:
            mn, mx = self._film_bounds()
            self._film_block = self._film.block(fps, float(np.linalg.norm(np.subtract(mx, mn))))
            self._film = None
        if not len(moving):
            return tubes or self._film_block is not None or self._sail is not None
        tracks = []
        kept = 0
        dropped = 0
        for j in moving:
            ob, node = self._nodes[j]
            t, q, s = core.decompose(mats[:, j])
            own_scale_still = np.abs(s - s[:1]).max() <= 1e-5
            if blink[j]:                       # shown / hidden: scale 0 while hidden, switched (STEP)
                s = s * shown[:, j, None]
            nd = self.gltf.doc["nodes"][node]
            nd.pop("matrix", None)
            here = frames.index(keep) if keep in frames else 0
            nd["translation"] = [float(v) for v in t[here]]
            nd["rotation"] = [float(v) for v in q[here]]
            if np.abs(s - 1.0).max() > 1e-5:
                nd["scale"] = [float(v) for v in s[here]]
            if blink[j]:
                nd["scale"] = [float(v) for v in s[here]]
            scaled = not blink[j] and np.abs(s - s[:1]).max() > 1e-5
            # task 0175: kept moments within 0.1 mm / 0.05° (1 mm at the far end) of every frame as the page plays
            # them, 16-bit turns, a path that never changes left out (0142: 1 mm at the far end, all paths)
            tr = keys_core.node_track(t, q, s if scaled else None, reach=self._reach(ob), frames=times,
                                      packed=self.gltf.compress)
            kept += len(tr.keys)
            for path in ("translation", "rotation", "scale"):
                if path in tr.paths:
                    tracks.append((node, path, tr.paths[path][0], "LINEAR", times[tr.keys], tr.how(path)))
                elif path != "scale":
                    dropped += 1
            if blink[j]:                       # task 0175: a key only where it is shown or hidden
                sk = keys_core.changes(shown[:, j]) if own_scale_still else np.arange(len(frames))
                tracks.append((node, "scale", s[sk], "STEP", times[sk]))
        self.result["still_tracks"] = dropped
        self.result["motion_keys"] = (kept, len(moving) * len(frames))
        self.gltf.animation(scene.fresing.anim_baked or "Animation", times, tracks)
        return True

    def _stand_straight(self) -> None:
        """Task 0803a: the file's own place of every part on a swinging hook = where it hangs straight (now): the sliders
        start from it. The film's clip brings its own places."""
        for ob, node in self._nodes:
            nd = self.gltf.doc["nodes"][node]
            if "matrix" in nd or "translation" not in nd or self._drawn.kind(ob):
                continue
            t, q, _s = core.decompose(np.array(ob.matrix_world)[None])
            nd["translation"] = [float(v) for v in t[0]]
            nd["rotation"] = [float(v) for v in q[0]]

    def _film_bounds(self):
        """The model's box (Blender world) for the film's tolerances: the page's box, else the parts' own."""
        if getattr(self, "_bounds", None):
            return self._bounds
        mn, mx = build.world_bounds([ob for ob, _n in self._nodes])
        return [float(v) for v in mn], [float(v) for v in mx]

    def _reach(self, ob) -> float:
        """How far the part reaches from its own origin (m): a turn by an angle moves its far end that much more."""
        for b in self._bends.values():         # task 0803c: a hoist joint's empty – its rope and load hang below it
            if b.motion == ob:
                return b.reach()
        it = self._drawn.items.get(ob.name) if self._drawn is not None else None
        if it is not None and it.kind == "RIGID":
            return it.reach
        me = self._drawn.mesh(ob) if self._drawn is not None else ob.data
        m = np.array(ob.matrix_world)[:3, :3]
        sc = float(np.cbrt(abs(np.linalg.det(m)))) or 1.0
        try:                                   # the mesh written (a spool's rope: its drawn copy; its own is empty)
            co = np.empty(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get("co", co)
        except (AttributeError, ReferenceError):
            return 1.0
        return float(np.linalg.norm(co.reshape(-1, 3), axis=1).max()) * sc if len(co) else 1.0

    def _carried(self, obs: list) -> None:
        """Task 0866a: what carries each thing in the app is what the page moves it with (``web3d_ride``, the rule at its
        top) – a wire, cable, hose or chain the app draws point by point; what nothing carries stands still."""
        from . import animation, web3d_env, web3d_ride
        rides = web3d_ride.Rides(self)
        block = None
        if self.surroundings.get("vessel"):
            block = web3d_env.vessel_block(self.scene, self.surroundings,
                                           web3d_env.sea_block(self.scene, self.surroundings, *self._bounds))
            if self._sail is not None:         # task 0844b
                block = self._sail.vessel(block)
        rides.on_page(block, self.animation and animation.has_keys(self.scene)
                      and self.scene.frame_end > self.scene.frame_start)
        rides.at(self.scene.frame_current)
        rides.find(self._drawn)
        self._rides = rides
        self._drawn.ride(rides)
        if block is None:
            return
        for ob in obs:
            ride = rides.items.get(ob.name)
            self._modes[ob.name] = ride.base if ride is not None else rides.group_of(ob)

    def _rides_out(self, times: np.ndarray) -> None:
        """Task 0866a: ``extras.fr_ride`` on every part that moves as one piece between two groups of the page."""
        for name, (groups, base, shares) in self._ride_nodes.items():
            node = next((n for ob, n in self._nodes if ob.name == name), None)
            if node is None:
                continue
            spec = {"rg": list(groups), "rb": base}
            s = np.asarray(shares, np.float64)
            keep = np.arange(1)
            if len(s) > 1 and np.ptp(s, axis=0).max() > 1e-4:
                from ..core import web3d_tubes as T
                x = np.concatenate([s, np.zeros((len(s), 3 * ((s.shape[1] + 2) // 3) - s.shape[1]))], axis=1)
                keep = T.thin_frames(x.reshape(len(s), -1, 3), 0.002, times)
                spec["times"] = self.gltf.accessor(times[keep].astype(np.float32), "SCALAR", core.FLOAT)
                spec["rw"] = self.gltf.accessor(np.round(np.clip(s[keep], 0.0, 1.0) * 65535.0).astype(np.uint16).ravel(),
                                                "SCALAR", core.USHORT)
            else:
                spec["w"] = [round(float(v), 5) for v in s[0]]
            self.gltf.doc["nodes"][node].setdefault("extras", {})["fr_ride"] = spec
            self._rode = True

    def _tubes(self, times: np.ndarray) -> bool:
        """``extras.fr_tube`` on every drawn tube and spool rope (task 0142) from what was read at ``times``. True
        when one of them moves."""
        from . import web3d_drawn
        self._tubes_done = True
        node_of = {ob.name: node for ob, node in self._nodes}
        moved = False
        for name, it in self._drawn.items.items():
            if it.kind not in (web3d_drawn.TUBE, web3d_drawn.SPOOL) or name not in node_of:
                continue
            spec = web3d_drawn.tube_spec(self.gltf, it, times,
                                         self._rides.items.get(name) if self._rides is not None else None)
            if spec is None:
                continue
            nd = self.gltf.doc["nodes"][node_of[name]]
            nd.setdefault("extras", {})["fr_tube"] = spec
            self._rode |= "rw" in spec or bool(self._modes.get(name))     # (one that stands still is found by it too)
            moved |= int(spec.get("k", 1)) > 1 or "pay_t" in spec or "trim_t" in spec
        return moved

    def finish(self) -> dict:
        """Writes ``<name>.glb`` (and ``<name>.html``) next to each other; returns the numbers."""
        data = self.gltf.glb()
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        write_whole(self.path, data)                   # task 0849: whole or not at all
        page = self.page_path or os.path.splitext(self.path)[0] + ".html"
        extra = 0
        if self.page:
            # task 0134: every page is the three.js player (0106/0107's page); Surroundings None gives its plain form
            from ..core import web3d_env as env
            from . import web3d_env
            title = "3D model" if self.hide_names else os.path.splitext(os.path.basename(self.path))[0]
            animated = bool(self.result.get("animated"))
            ch = self.surroundings if self.surroundings is not None else web3d_env.plain_choice(self.scene)
            from . import web3d_sail
            with web3d_sail.goes_as(self._sail is not None):
                st, pictures = web3d_env.block(self.scene, ch, *self._bounds, self._floor)
            if self._sail is not None and animated and st.get("sea"):      # task 0844b
                st["vessel"] = self._sail.vessel(st.get("vessel"))
                st["sail"] = self._sail.block(st["sea"], st["wake"].get("sails", False) if st.get("wake") else False)
            if st.get("under") and self._bed_track is not None:
                st["under"] = env.under_motion(st["under"], *self._bed_track)
            if self._lit is not None:
                st["light"] = env.light_block({"light": self.light, "scale": float(self._light_info["scale"]),
                                               "curve": 2.0, "sun": float(self._lit.sun_ratio)})
            if self.surroundings is None:
                st["plain"] = True
            st["views"] = views(self.scene, numbered=self.view_names == "NUMBERED", box=self._view_box)
            if self._around is not None:                  # task 0852n
                st["around"] = self._around.block
                self.result.update(around=self._around.words(), around_bytes=self._around.bytes)
            if self._hall:                                # task 0736
                st["hall"] = {"start": self._start}
            if self._bends:
                st["bent"] = len(self._bends)
            if self._rode and st.get("vessel"):           # task 0866a: things between two that move differently
                st["ride"] = True
            from . import units_choice                 # task 0536i: the words follow the project's Units for outputs
            st["units"] = env.units_block(units_choice.output_choice(self.scene))
            if self._film_block is not None and animated:      # task 0252: the Film button and its camera
                from ..core import web3d_film
                st["films"] = [self._film_block]
                self.result["film_bytes"] = web3d_film.size_bytes(self._film_block)
                self.result["film_keys"] = len(self._film_block["k"])
                self.result["film_frames"] = self._film_block["n"]
            if self._lead_block is not None:              # task 0310: the lead motions' sliders
                st["lead"] = self._lead_block
            if self._ropes:                               # task 0613c: the reeved hoist ropes, joined by the page
                st["ropes"] = self._ropes
            from . import make_place                       # task 0863c: whose map and heights a real place is made from
            note = env.credit_note("Made with Fresing Render", make_place.credit(self.scene, photo=False))
            text = env.page_html(title, data, st, pictures, note=note, animated=animated)
            if self.surroundings is not None:
                # what the surroundings add: the same page in its plain form, without pictures
                bare = env.settings(dict(env.default_choice(), shadows=bool(st.get("shadows"))), *self._bounds,
                                    sky=dict(st["sky"], kind="SKY"), plain=True)
                extra = (self._around.bytes if self._around is not None else 0) + len(text.encode("utf-8")) - len(env.page_html(title, data, bare, {}, note=note,
                                                                      animated=animated).encode("utf-8"))
                self.result.update(env_items=", ".join([env.items_text(st)] + self.result.get("around", [])), env_bytes=extra,
                                   env_pictures=sum(len(b) for _m, b in pictures.values()))
            self.result["views"] = len(st["views"])
            os.makedirs(os.path.dirname(page), exist_ok=True)
            from ..core import customer as outputs
            zipped = os.path.splitext(page)[0] + ".zip"
            previous = outputs.page_archive(page, zipped)
            write_whole(page, text.replace("\n", os.linesep).encode("utf-8"))
            page_bytes = os.path.getsize(page)
            if os.path.lexists(zipped) and (not previous or previous != outputs.archive_stamp(zipped)):
                self.result["kept_zip"] = os.path.basename(zipped)
                zipped = ""
            elif outputs.needs_zip(page_bytes):
                if not outputs.zip_page(page, zipped, previous):
                    self.result["kept_zip"] = os.path.basename(zipped)
                    zipped = ""
            else:
                if previous and os.path.exists(zipped):
                    os.remove(zipped)
                zipped = ""
            self.result.update(page_bytes=page_bytes, zip=zipped, send=zipped or page,
                               send_text=outputs.page_words(page, zipped, page_bytes))
        seconds = time.perf_counter() - self.t0
        textures = len(self.gltf.doc["images"])
        self.result["webp"] = sum(1 for *_x, kept in WEBP_LOG if kept == "webp")
        self.result.update(path=self.path, html=page if self.page else "", size=len(data), textures=textures,
                           texture_bytes=self.gltf.image_bytes, seconds=seconds,
                           text=core.result_line(len(data), self.result.get("triangles", 0), textures, seconds,
                                                 compressed=self.gltf.compress))
        if self.surroundings is not None and self.page:
            self.result["text"] += " · " + core.surroundings_line(extra)
        if self.page and self.result.get("page_bytes"):   # task 0718 (0665 row 20): the file the user sends
            self.result["text"] += f" · page {core.mb(self.result['page_bytes'])}"
        if self.result.get("lead_motions"):             # task 0310
            from ..core.words import plural
            self.result["text"] += f" · {plural(self.result['lead_motions'], 'lead motion')} as sliders"
        if self.result.get("xviews"):                   # task 0480g
            from ..core.words import plural
            self.result["text"] += f" · {plural(self.result['xviews'], 'exploded view')} as sliders"
        if self.result.get("ropes_left"):               # task 0613c
            from ..core.words import plural
            self.result["text"] += (f" · {plural(len(self.result['ropes_left']), 'hoist rope')} not on the page: the "
                                    "crane's superstructure or sheaves are hidden")
        if self.result.get("lead_near"):                # task 0857a
            names = ", ".join(f"'{n}'" for n in self.result["lead_near"])
            self.result["text"] += (f" · the ball ends of {names} fit while one joint moves; with several joints moved "
                                    "by the sliders they can be some mm to cm off (the animation and the film are exact)")
        if self.result.get("lead_rings"):               # task 0857f
            names = ", ".join(f"'{n}'" for n in self.result["lead_rings"])
            self.result["text"] += (f" · the closed ring of {names} is exact while one joint moves; with several joints "
                                    "moved by the sliders it can stand open (the animation and the film are exact)")
        if self.result.get("lead_two"):                 # task 0857b
            names = ", ".join(f"'{n}'" for n in self.result["lead_two"])
            self.result["text"] += (f" · {names} right while one of the joints it follows moves; with both moved by the "
                                    "sliders it can stand beside its place (the animation and the film are exact)")
        if self._around is not None and self._around.notes():      # task 0852n: what the page's limit left out
            self.result.setdefault("left_out", []).extend(self._around.notes())
        if self._work.get("rest") and seconds > 0:       # ... and how long this PC took
            from . import web3d_around
            took = self._lit.seconds if self._lit is not None else 0.0
            web3d_around.note_times(self._work.get("light"), took, self._work["rest"], seconds - took)
        if self.result.get("left_out"):                 # task 0735: by name, what the page cannot show
            self.result["text"] += f" · not on the page: {'; '.join(self.result['left_out'])}"
        if self.result.get("film_bytes"):               # task 0252
            self.result["text"] += f" · Film: the video's camera, {self.result['film_bytes'] / 1000:.0f} KB"
        if self._lit is not None:
            from . import lightbake
            lit = self._lit
            self.result.update(light=self.light, light_label=lightbake.label(self.light),
                               light_seconds=lit.seconds, light_bytes=int(self._light_bytes),
                               light_atlases=len(lit.atlases), light_texels=lit.texels,
                               light_items=len(lit.items), light_problems=list(lit.problems),
                               light_timing={k: round(v, 1) for k, v in lit.timing.items()})
            self.result["text"] += " · " + core.light_line(self.light, int(self._light_bytes), lit.seconds)
        if self.long_note:                               # task 0742: an unattended long bake, in the report
            self.result["long_bake"] = self.long_note
            self.result["text"] += " · " + self.long_note
        if self.result.get("own"):                       # task 0161: the marine looks baked on the parts themselves
            o = self.result["own"]
            self.result["text"] += " · " + core.own_line(o["parts"], o["finest_mm"], o["coarsest_mm"],
                                                           self.marine_detail, o.get("bakes"))
        if self.result.get("drawn_still"):              # task 0142: what the page could not move
            from ..core.words import plural
            self.result["text"] += (f" · {plural(len(self.result['drawn_still']), 'part')} whose modifier changes "
                                    "its shape stay as at the frame shown")
        if self.result.get("kept_zip"):
            self.result["text"] += f" · Left {self.result['kept_zip']} untouched. Send the HTML page."
        return self.result

    def run(self) -> dict:
        for _ in self.steps():
            pass
        return self.finish()


# task 0336 (0328 row 31): the user ticks which cameras become the page's saved views. The tick is a custom property
# on the camera (kept in the project, follows the camera when it is renamed); without one, the user's own cameras go
# on the page and the ones the app makes for its own work (the video's Animation camera, the product video's, the
# turntable's) stay off.
VIEW_TICK = "fr_web3d_view"
APP_CAMERAS = ("fr_anim_camera", "fr_product_video_cam", "fr_turntable")


def app_camera(ob) -> bool:
    """A camera the app made for its own work (Build's Animation camera, the product video's, the turntable's)."""
    return any(ob.get(tag) for tag in APP_CAMERAS)


def on_page(ob) -> bool:
    """Does this camera become a saved view on the page? Its tick, else: yes for the user's cameras, no for the app's."""
    v = ob.get(VIEW_TICK)
    return (not app_camera(ob)) if v is None else bool(v)


def all_cameras(scene) -> list:
    """Every camera the export can offer as a view, in the page's order (by name)."""
    from . import cameras
    return sorted(cameras.fr_cameras(scene), key=lambda o: o.name)


def page_cameras(scene) -> list:
    """The cameras that become the page's saved views (ticked), in the page's order."""
    return [ob for ob in all_cameras(scene) if on_page(ob)]


def set_on_page(ob, on: bool) -> None:
    ob[VIEW_TICK] = bool(on)


def view_names(scene, numbered: bool = False) -> list[str]:
    """The saved views' names as the page will show them (task 0179): the ticked cameras' own names in the page's
    order, or "View 1", "View 2" … (the export's View names setting; Hide part names no longer touches them)."""
    return [f"View {k + 1}" if numbered else ob.name for k, ob in enumerate(page_cameras(scene))]


def views(scene, numbered: bool = False, *, box=None) -> list[dict]:
    """The project's ticked cameras for the page (task 0134, 0336): {name, eye, target, vfov, hfov} in Blender's world
    (metres, degrees of the render's frame). The names are the cameras' own names, or "View 1", "View 2" … with
    ``numbered`` (task 0179: the View names setting). The target lies along the camera's view at its sharp distance
    (the model's middle)."""
    names = view_names(scene, numbered)
    from . import cameras
    cams = page_cameras(scene)
    middle = None
    if box is not None and any(cameras.focus_marker(ob) is None for ob in cams):
        bpy.context.view_layer.update()
        version, frame, parts, centre = box
        if (version == _CHANGES[0] and frame == scene.frame_current_final
                and parts == cameras.machine_parts(scene)):
            middle = mathutils.Vector(centre.tolist())
    return [{"name": names[k], **view_of(scene, ob, middle)} for k, ob in enumerate(cams)]


def view_of(scene, ob, middle=None) -> dict:
    """What camera ``ob`` sees, for the page: {eye, target, vfov, hfov} (see ``views``)."""
    from . import cameras
    r = scene.render
    aspect = (r.resolution_x * r.pixel_aspect_x) / max(1.0, r.resolution_y * r.pixel_aspect_y)
    cam = ob.data
    mw = ob.matrix_world
    eye = mw.translation
    fwd = (mw.to_3x3() @ mathutils.Vector((0.0, 0.0, -1.0))).normalized()
    try:
        if middle is None or cameras.focus_marker(ob) is not None:
            dist = cameras.focus_distance(ob, scene)
        else:
            # cameras.focus_distance has no centre argument. Use its same sharp plane,
            # including the straight distance when the model is behind the camera.
            delta = middle - eye
            dist = delta.dot(fwd)
            dist = max(0.001, float(delta.length if dist <= 0 else dist))
    except Exception:  # noqa: BLE001 - a camera without a model in front: a few metres on
        dist = 5.0
    target = eye + fwd * max(dist, 0.01)
    if cam.type == "ORTHO":
        # task 0161 (0147 row 14): the page has only perspective views; the angle that shows ortho_scale at the
        # target's distance gives the same frame there (the Isometric view came out 1.96 x too wide)
        fov = 2 * math.atan(cam.ortho_scale / 2 / max(dist, 0.01))
    else:
        fov = 2 * math.atan(cam.sensor_width / 2 / max(cam.lens, 1e-3))   # across the wider side (Auto fit)
    if cam.sensor_fit == "VERTICAL" or (cam.sensor_fit == "AUTO" and aspect < 1):
        vfov, hfov = fov, 2 * math.atan(math.tan(fov / 2) * aspect)
    else:
        hfov, vfov = fov, 2 * math.atan(math.tan(fov / 2) / max(aspect, 1e-3))
    return {"eye": [float(v) for v in eye], "target": [float(v) for v in target],
            "vfov": round(math.degrees(vfov), 3), "hfov": round(math.degrees(hfov), 3)}


def light_targets(scene) -> list:
    """The objects whose light an export bakes (task 0107): the shown parts and decals that no modifier draws."""
    from . import web3d_drawn
    parts, marks = objects(scene)
    return [ob for ob in parts + marks if not web3d_drawn.shaped(ob)]


def _panel_targets(scene) -> list:
    """``light_targets`` once for both of the panel's estimates (task 0430: each walked every part). Kept under the
    same key as they are (``_kept``): undo, redo, a load and every deletion raise ``_CHANGES`` before anything reads it
    again, so the list never holds a replaced object."""
    return _kept(scene, "targets", (), lambda: light_targets(scene))


def light_estimate(scene) -> dict:
    """The panel's estimate of the bake, kept while nothing changes (``_kept``) and the settings stay the same."""
    from . import lightbake
    w = settings(scene)
    device = scene.cycles.device if hasattr(scene, "cycles") else ""
    key = (w.light, w.light_quality, round(float(w.light_texels), 1), device)
    if w.light == "LIVE":                     # nothing to bake: no need to look at the parts
        return lightbake.quick_estimate([], w.light, w.light_quality, None, device)
    return _kept(scene, "estimate", key, lambda: lightbake.quick_estimate(
        _panel_targets(scene), w.light, w.light_quality, w.light_texels or None, device,
        areas=_memo(scene, "light_areas")))


def marine_estimate(scene) -> dict | None:
    """Task 0165: what the marine looks cost for each Marine detail, before the export (None: no part has one).
    Task 0189 (0183 row 9): copies that share a bake (``own_share_key``) count once – the time is mostly per bake,
    not per pixel (the demo: 264 bakes of ~7 s, the panel said 34 s). Kept while nothing changes (``_kept``)."""
    w = settings(scene)
    return _kept(scene, "marine_est", (w.texture_size,), lambda: _marine_estimate(scene, int(w.texture_size)))


_AREAS: dict = {}               # task 0215 (0209 row 21): a mesh's world area, kept across scene changes


def _mesh_area(me, mw, akey) -> float:
    """The area of ``me`` under ``mw``. Reading a mesh (``lightbake._read_mesh``: triangles, normals, UVs) cost 2–4 ms
    a part, 167–285 ms on the small demo at every click, selection and frame change; the area only changes with the
    mesh's points, so it is kept by the mesh, its counts, a sum of its points and the matrix's shape (``akey``)."""
    from . import lightbake
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    sig = (akey, len(me.vertices), len(me.polygons), float(co.sum(dtype=np.float64)),
           float(np.abs(co).sum(dtype=np.float64)))
    a = _AREAS.get(sig)
    if a is None:
        if len(_AREAS) > 4000:
            _AREAS.clear()
        a = _AREAS[sig] = lightbake._world_area(lightbake._read_mesh(me), mw)
    return a


def _marine_estimate(scene, texture_size: int) -> dict | None:
    memo = _memo(scene, "marine_memo")       # task 0430: per material and per mesh, kept over clicks and frames
    obs = [ob for ob in _panel_targets(scene) if needs_own_bake(ob, memo)]
    if not obs:
        return None
    keys, part_area = [], []
    area = 0.0
    for ob in obs:
        mw = ob.matrix_world
        m3 = np.array([[mw[r][c] for c in range(3)] for r in range(3)], np.float64)
        akey = ("area", ob.data.name_full, tuple(np.round(m3.T @ m3, 6).ravel()))     # a turn keeps the area
        a = memo.get(akey)
        if a is None:                        # a marine part's mesh changes only with a change (no modifier draws it)
            a = memo[akey] = _mesh_area(ob.data, mw, akey[1:])
        area += a
        part_area.append(a)
        keys.append(own_share_key(ob, ob.data, mw, memo))
    firsts = {j for i, j in enumerate(own_groups(keys)) if i == j}
    unique_area = sum(part_area[j] for j in firsts)
    longest = max(max(ob.dimensions) for ob in obs)
    return {d: core.own_estimate(area, texture_size, d, longest, bakes=len(firsts), unique_area=unique_area)
            for d in core.MARINE_DETAILS}



def left_before(scene) -> list:
    """Task 0852n: what this project shows that will not be on the page, in words, before Export (the result line says
    the same afterwards). Kept while nothing changes."""
    from . import web3d_around
    w = settings(scene)

    def work():
        out = [text for fn in hooks("WEB_LEFT") for text in fn(scene)]
        from . import maker_workshop
        if w.light == "LIVE" and maker_workshop.lamp_lights(scene):
            out.append("the light of the workshop's lamps (Baked light brings it)")
        return out + web3d_around.left_out(scene)
    return _kept(scene, "left_before", (w.env_mode, w.env_sea, w.light, web3d_around.ticked(scene)), work)


def needs_light_question(scene) -> bool:
    """Everything baked while the export moves: an animation in the file or vessel motion on the page."""
    w = settings(scene)
    if w.light != "ALL":
        return False
    from . import animation, vessel_motion
    moving = include_animation(scene) and animation.has_keys(scene)
    return bool(moving or (w.env_mode == "PROJECT" and w.env_vessel and vessel_motion.effective(scene)))


def send_file(w) -> str:
    """Task 0516: the last export's one file to send – the page, or its .zip next to it when the page was big."""
    page = w.last_html
    if not page:
        return ""
    z = os.path.splitext(page)[0] + ".zip"
    from ..core import customer
    return z if customer.page_archive(page, z) else page


def include_animation(scene) -> bool:
    """Task 0516 (S3): Animation – and with it the page's Film – is ticked by itself as soon as the built animation's
    camera moves; the user's own untick is kept (``animation_unticked``) and their own tick too."""
    w = settings(scene)
    if w.animation:
        return True
    if w.animation_unticked:
        return False
    from . import web3d_film
    return web3d_film.camera(scene) is not None


def set_include_animation(scene, on: bool) -> None:
    """The panel's tick (``FRWeb3D.animation_shown``): stores the user's choice."""
    w = settings(scene)
    w.animation = bool(on)
    w.animation_unticked = not on


def remember(scene, out: dict) -> None:
    """The last export's line and files, shown in the panel."""
    w = settings(scene)
    w.last_path = out.get("path", "")
    w.last_html = out.get("html", "")
    w.last_text = out.get("text", "")
    w.last_size = int(out.get("page_bytes") or out.get("size", 0))   # the page file when there is one (0718)


def export(scene, path: str, **kw) -> dict:
    """Export at once (no progress): scripts, tests, PC check and tour."""
    out = Job(scene, path, **kw).run()
    remember(scene, out)
    return out
