"""Task 0643: the exhibition stand in Blender – its materials, the brand on its wall, its people and plants.

``core/showroom.py`` has the sizes and shapes, ``surroundings._build`` makes them; this module adds what only Blender can:
- **the kit** (``kit(scene)``): the project's own when it has a name or a logo, a picked one (``env_stand_kit``) from the
  libraries, else the Fresing kit; ``note`` says in words what is shown. What was used is kept on the surroundings' root
  (``fr_stand_kit``) with the logo's picture packed in the project (``SOURCE``): a PC without the kit or the file shows
  the same stand.
- **the brand's own colours**: the logo's light box, the name and the contact line send light worked out backwards from
  the picture's tone curve (``core/showroom.to_scene``) and follow the Exposure (``fr_exp``), so they come out as the
  brand's; the band and the rim are painted in them and take the light of the stand.
- **never in the way** (``FR stand side``): every surface of a side knows its wall's plane (``fr_side`` …, world
  coordinates); a camera behind the wall does not see it. Only camera rays: light and reflections stay.
Nothing here is a choice of the user's: it is all made again from the four settings and the kit.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
from dataclasses import dataclass

import bpy
import numpy as np
from bpy.props import EnumProperty
from mathutils import Matrix

from ..core import brand
from ..core import showroom as R

KEYS = tuple(f"{k}.{st.lower()}" for k in R.STYLED for st in R.STYLES) + (
    "st_edge", "st_lamp", "st_led", "st_led_soft", "st_slat", "st_slat_back", "st_plaster", "st_band", "st_box", "st_planter",
    "st_soil", "st_top", "st_metal", "st_seat", "st_paper", "st_leaflet", "st_logo", "st_ink")
VERSION = 2                                  # raise it when a material below changes
KEPT = "fr_stand_kit"                        # on the root: the kit the stand was made with (JSON)
SOURCE = "FR stand logo source"              # its logo's picture, packed
PICTURE = "FR stand logo"                    # ... as light on its ground (float)
SIDE_GROUP = "FR stand side"
SIDE = "fr_side"                             # (x, y, 1) of the wall's outward direction; _d distance, _z height
SIDED = "FR_stand "                          # the app's own materials with the side rule put in
MAX_LOGO = 4096


# =============================================================================
# the kit
# =============================================================================


@dataclass
class Kit:
    name: str
    color1: str
    color2: str
    contact: str = ""
    font: str = ""
    path: str = ""                # the logo's file ("" = none)
    logo: str = ""                # its content's hash
    state: str = ""               # "" as asked | "none" the project has no kit | "missing" not on this PC | "kept"

    def data(self) -> dict:
        return {"name": self.name, "c1": self.color1, "c2": self.color2, "contact": self.contact, "font": self.font,
                "logo": self.logo, "path": self.path, "state": self.state}


_HASH: dict = {}


def _file_hash(path: str) -> str:
    try:
        st = os.stat(path)
        k = (path, st.st_mtime_ns, st.st_size)
        if k not in _HASH:
            with open(path, "rb") as fh:
                _HASH[k] = hashlib.sha1(fh.read()).hexdigest()[:16]
        return _HASH[k]
    except OSError:
        return ""


def kept(scene) -> dict:
    from . import surroundings
    root = surroundings.root_object()
    try:
        return json.loads(root.get(KEPT, "{}")) if root is not None else {}
    except ValueError:
        return {}


def _of(k: brand.BrandKit, folder: str, state: str = "") -> Kit:
    from . import video
    path = brand.logo_path(video.brand_dir() if brand.is_shipped(k.name) else folder, k)
    return Kit(k.name, k.color1, k.color2, k.contact, k.font, path, _file_hash(path) if path else "", state)


def kit(scene) -> Kit:
    """The brand kit on the stand's walls (never raises; always one)."""
    from . import video
    s = scene.fresing
    asked = s.env_stand_kit.strip()
    was = kept(scene)
    if asked:
        for k, folder, _badge in video.all_kits():
            if k.name.strip().lower() == asked.lower():
                return _of(k, folder)
        if was.get("name", "").strip().lower() == asked.lower():        # not on this PC: as the stand was made
            return Kit(was["name"], was["c1"], was["c2"], was.get("contact", ""), was.get("font", ""),
                       was.get("path", ""), was.get("logo", ""), "kept")
        return _of(brand.shipped_kit(), "", "missing")
    if s.brand_name.strip() or s.brand_logo:
        k = video.kit_from_settings(s)
        path = video._logo_path(s)
        logo = _file_hash(path) if path else ""
        if s.brand_logo and not logo and was.get("path") == s.brand_logo and was.get("logo"):
            return Kit(k.name, k.color1, k.color2, k.contact, k.font, s.brand_logo, was["logo"], "kept")
        return Kit(k.name or "", k.color1, k.color2, k.contact, k.font, s.brand_logo if logo else "", logo)
    return _of(brand.shipped_kit(), "", "none")


def key_of(scene) -> list:
    """What the surroundings' key holds of the stand."""
    s = scene.fresing
    d = kit(scene).data()
    d.pop("path")
    d["state"] = d["state"] if d["state"] in ("none", "missing") else ""
    return [R.VERSION, VERSION, s.env_stand_style, bool(s.env_stand_things), d] + ([True] if s.true_colours else [])


def label(scene) -> str:
    """The kit button's words (from what the stand was made with: nothing is looked up while a panel is drawn)."""
    s = scene.fresing
    if s.env_stand_kit.strip():
        return s.env_stand_kit.strip()
    return f"{s.brand_name.strip() or 'No name'} (this project's)" if s.brand_name.strip() or s.brand_logo else \
        f"{brand.SHIPPED_NAME} (built-in)"


def note(scene) -> str:
    """One line under the kit when it is not simply what was asked ("" = it is)."""
    s = scene.fresing
    was = kept(scene)
    if was.get("state") == "missing":
        return f"The kit '{s.env_stand_kit}' is not on this PC: the stand shows Fresing's"
    if was.get("state") == "none":
        return "This project has no brand kit yet: the stand shows Fresing's. Pick another one above"
    if not s.env_stand_kit and s.brand_logo and not was.get("logo"):
        return "The logo's file cannot be found: the wall shows the name"
    return ""


# =============================================================================
# the logo
# =============================================================================


def _pixels(img) -> np.ndarray:
    w, h = img.size
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    return a.reshape(h, w, 4)


def _source(k: Kit):
    """The logo's pixels (rows from the bottom, sRGB 0 … 1), its picture kept in the project; None without a logo."""
    if not k.logo:
        return None
    img = bpy.data.images.get(SOURCE)
    if img is not None and img.get("fr_logo") == k.logo and img.size[0] > 0:
        return _pixels(img)
    path = bpy.path.abspath(k.path) if k.path else ""
    if not os.path.isfile(path):
        return None
    try:
        new = bpy.data.images.load(path, check_existing=False)
        if new.size[0] < 1:
            raise RuntimeError("an empty picture")
        if new.size[0] > MAX_LOGO:
            new.scale(MAX_LOGO, max(1, round(new.size[1] * MAX_LOGO / new.size[0])))
        new.pack()
    except RuntimeError as exc:
        print("Fresing Render: the stand's logo cannot be read:", exc)
        return None
    if img is not None:
        bpy.data.images.remove(img)
    new.name = SOURCE
    new["fr_logo"] = k.logo
    new.use_fake_user = True                       # it goes along with the project
    return _pixels(new)


def _write_picture(rgb: np.ndarray):
    h, w = rgb.shape[:2]
    img = bpy.data.images.get(PICTURE)
    if img is None or tuple(img.size) != (w, h) or not img.is_float:
        if img is not None:
            bpy.data.images.remove(img)
        img = bpy.data.images.new(PICTURE, w, h, alpha=False, float_buffer=True)
    img.colorspace_settings.name = "Linear Rec.709"
    img.pixels.foreach_set(np.concatenate([rgb, np.ones((h, w, 1), np.float32)], axis=2).ravel())
    img.update()
    img.pack()
    return img


def _text_mesh(name: str, words: str, font: str):
    """(points n x 2, triangles) of ``words``, its capitals about 0.7 high, starting at 0; None when nothing is drawn."""
    cu = bpy.data.curves.new(name, "FONT")
    fonts = set(bpy.data.fonts)
    try:
        path = bpy.path.abspath(font) if font else ""
        if path and os.path.isfile(path):
            try:
                cu.font = bpy.data.fonts.load(path, check_existing=True)
            except RuntimeError:
                pass
        cu.body = words
        ob = bpy.data.objects.new(name, cu)
        try:
            me = ob.to_mesh()
            me.calc_loop_triangles()
            v = np.empty(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get("co", v)
            t = np.empty(len(me.loop_triangles) * 3, np.int32)
            me.loop_triangles.foreach_get("vertices", t)
            ob.to_mesh_clear()
        finally:
            bpy.data.objects.remove(ob)
    finally:
        bpy.data.curves.remove(cu)
        for f in set(bpy.data.fonts) - fonts:
            if f.users == 0:
                bpy.data.fonts.remove(f)
    if not len(t):
        return None
    v = v.reshape(-1, 3)[:, :2].astype(float)
    v -= v.min(0)
    return v, t.reshape(-1, 3)


_WORK: dict = {}                # what ``prepare`` read for the build that follows


def _boxes(scene, root) -> np.ndarray:
    """The machine's shown parts as boxes in the stand's coordinates (what the app's cameras frame)."""
    from . import cameras
    p = np.asarray(cameras._points(scene), float)
    p = p[:len(p) // 8 * 8].reshape(-1, 8, 3) - np.array(root.location)
    return np.stack([p.min(1), p.max(1)], axis=1)


def prepare(scene, root) -> dict:
    """The kit, the logo and the words of the stand about to be built (``surroundings._layout_args``)."""
    k = kit(scene)
    px = _source(k)
    if px is not None:
        px = R.trim(px)
        aspect = px.shape[1] / px.shape[0]
        words = None
    else:
        words = _text_mesh("FR stand name", k.name or "Your brand", k.font)
        ext = words[0].max(0) if words is not None else (3.0, 1.0)
        aspect = float(ext[0]) / max(float(ext[1]), 1e-3)
    _WORK.clear()
    _WORK.update(kit=k, px=px, name=words, aspect=aspect,
                 contact=_text_mesh("FR stand contact", k.contact.strip(), k.font) if k.contact.strip() else None)
    s = scene.fresing
    return {"style": s.env_stand_style, "around": bool(s.env_stand_things), "aspect": _clip(aspect, 0.4, 9.0),
            "boxes": _boxes(scene, root)}


def _clip(v, lo, hi):
    return min(hi, max(lo, v))


# =============================================================================
# the build (after the shapes)
# =============================================================================


def finish(scene, lay, made: list, col, root) -> list:
    """The brand, the person and the plants on the stand just built, every side's rule; returns the new objects."""
    from . import surroundings as sur
    st, w = lay.stand, dict(_WORK)
    _WORK.clear()
    k: Kit = w["kit"]
    c1, c2 = brand.hex_to_rgb(k.color1), brand.hex_to_rgb(k.color2, brand.DEFAULT_COLOR_2)
    ground = R.panel_colour(c1, w["px"])
    true = bool(scene.fresing.true_colours)      # task 0855a: the light that shows a colour differs per colour view
    new = []
    if st.walls:
        new += _brand(st, w, ground, col, root, true)
        for i, (x, y, z, height, variant, turn, side) in enumerate(st.plants):
            new.append(_plant(i, x, y, z, height, variant, turn, side, scene.fresing.env_detail, col, root))
        if st.person is not None:
            new.append(_person(st, scene.fresing.env_detail, col, root))
    lin1, lin2 = [brand.rgb_linear(c) for c in (k.color1, k.color2)]
    box, ink, back = [tuple(float(v) for v in R.to_scene(c, true))
                      for c in (ground, R.ink_on(ground), R.BACKDROP[scene.fresing.env_stand_style])]
    for ob in made + new:
        role = ob[sur.TAG]
        ob["fr_c1"], ob["fr_c2"], ob["fr_box"], ob["fr_ink"] = lin1, lin2, box, ink
        if role in ("backdrop", "aisle"):
            ob["fr_back"] = back
        vis = VISIBILITY.get(role)
        if vis is not None:
            (ob.visible_camera, ob.visible_diffuse, ob.visible_glossy, ob.visible_transmission, ob.visible_shadow) = vis
        side = ob.get("fr_side_of", role)
        plane = R.plane(st, side) if st.walls else None
        if plane is not None:
            ob["fr_plane"] = plane
            _sided(ob)
        if role == "aisle":
            ob["fr_reach"] = float(st.radius)
        if role in ("backdrop", "soft_light"):
            ob.display_type = "WIRE"
    root[KEPT] = json.dumps(k.data(), sort_keys=True)
    root["fr_seen"] = float(st.seen)
    return new


# camera, diffuse, glossy, transmission, shadow. The walls are real ones: they darken their corner and are seen in the
# floor and the machine; the backdrop is there for the camera only (the machine reflects the studio's lights, not a grey dome)
VISIBILITY = {
    "back": (True, True, True, True, True), "side": (True, True, True, True, True),
    "brand": (True, False, True, True, False), "frame_front": (True, False, True, True, False),
    "frame_right": (True, False, True, True, False), "backdrop": (True, False, False, True, False),
    "soft_light": (False, True, True, False, False), "aisle": (True, True, True, True, True),
}


def _object(name: str, V, F, UV, key: str, role: str, col, root):
    from . import surroundings as sur
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in V], [], [tuple(int(i) for i in f) for f in F])
    if UV is not None:
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.asarray(UV, np.float32).ravel())
    me.materials.append(sur.material(key))
    return sur._new_object(name, me, role, col, root)


def _brand(st, w: dict, ground, col, root, true: bool = False) -> list:
    px, pz, pw, ph = st.panel
    y = st.y1 - 0.134                                   # 4 mm before the light box
    out = []
    contact = w["contact"]
    room_w = pw - 0.3 * ph
    mid = pz + (0.085 * ph if contact is not None else 0.0)
    tall = min((R.LOGO_FILL if contact is not None else 0.72) * ph, room_w / w["aspect"])
    wide = tall * w["aspect"]
    if w["px"] is not None:
        img = _write_picture(R.picture_on(w["px"], ground, true_colours=true))
        V = [(px - wide / 2, y, mid - tall / 2), (px + wide / 2, y, mid - tall / 2), (px + wide / 2, y, mid + tall / 2),
             (px - wide / 2, y, mid + tall / 2)]
        ob = _object("FR Exhibition stand: logo", V, [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)], "st_logo", "brand",
                     col, root)
        _set_picture(ob.data.materials[0], img)
        out.append(ob)
    elif w["name"] is not None:
        out.append(_words("name", w["name"], px, y, mid, wide, col, root))
    if contact is not None:
        v = contact[0]
        size = min(0.085 * ph / 0.72, 0.9 * room_w / max(float(v[:, 0].max()), 1e-6))
        out.append(_words("contact", contact, px, y, pz - ph / 2 + 0.16 * ph, float(v[:, 0].max()) * size, col, root))
    return out


def _words(what: str, mesh, x: float, y: float, z: float, wide: float, col, root):
    v, t = mesh
    k = wide / max(float(v[:, 0].max()), 1e-6)
    h = float(v[:, 1].max()) * k
    V = np.column_stack([x - wide / 2 + v[:, 0] * k, np.full(len(v), y), z - h / 2 + v[:, 1] * k])
    return _object(f"FR Exhibition stand: {what}", V, t, None, "st_ink", "brand", col, root)


def _plant(i: int, x, y, z, height, variant, turn, side, detail, col, root):
    from . import maker_scatter
    from . import surroundings as sur
    lod = "DETAILED" if detail == "DETAILED" else "LIGHT"
    name = f"FR stand plant {variant} {lod.lower()}"
    me = next((m for m in bpy.data.meshes if m.get("fr_stand_plant") == name), None)
    if me is None:
        from ..core import plant_shapes as P
        me = maker_scatter.mesh_from(name, P.bush(variant, 1.4, lod))
        me["fr_stand_plant"] = name
    ob = sur._new_object(f"FR Exhibition stand: plant {i + 1}", me, "plants", col, root)
    v = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", v)
    k = height / max(float(v[2::3].max()), 0.1)
    ob.matrix_basis = Matrix.LocRotScale((x, y, z - 0.02), Matrix.Rotation(turn, 3, "Z"), (k, k, k))
    ob["fr_side_of"] = side
    return ob


def _person(st, detail, col, root):
    """The host behind the counter: the visitor's clothes without the vest, its reflective bands and the helmet."""
    from ..core import props_detail as D
    from ..core import surroundings as S
    from . import props_scale
    from . import surroundings as sur
    shapes = [sh for sh in D.model("PERSON", D.DETAILED if detail == "DETAILED" else D.LIGHT, outfit="OFFICE", helmet=False,
                                   pose="STANDING", height=1.75, look=1) if not sh.mat.startswith(("hivis", "reflective"))]
    x, y, turn = st.person
    shapes = S.place(shapes, x, y, 0.0, turn)
    keys = sorted({sh.mat for sh in shapes})
    m = sur._Mesh()
    for sh in shapes:
        m.shape(sh, keys.index(sh.mat))
    me = m.to_mesh("FR Exhibition stand: person")
    for k in keys:
        me.materials.append(props_scale.material(k))
    ob = sur._new_object(me.name, me, "person", col, root)
    ob["fr_side_of"] = "things"
    return ob


def update(scene, s, root) -> None:
    """What needs no rebuild (``surroundings._update_live``): the walls' planes in the world, exposure, the light."""
    from . import render
    from . import surroundings as sur
    x, y, z = root.location
    exp = 2.0 ** -float(s.exposure)
    for ob in sur._objects(scene):
        plane = ob.get("fr_plane")
        vals = {"fr_exp": exp}
        if ob[sur.TAG] == "soft_light":
            vals["fr_stand_lamp"] = LAMP[s.env_stand_style] * float(s.light_strength)
        if plane is not None:
            nx, ny, far, top = plane
            vals.update({SIDE + "_x": nx, SIDE + "_y": ny, SIDE + "_d": far + nx * x + ny * y, SIDE + "_z": top + z})
        changed = False
        for k, v in vals.items():
            if k not in ob or abs(float(ob[k]) - v) > 1e-6 * max(1.0, abs(v)):
                ob[k] = float(v)
                changed = True
        if changed:
            ob.update_tag()
    c = getattr(scene, "cycles", None)
    if c is not None and getattr(c, "transparent_max_bounces", 999) < sur.TRANSPARENT_STEPS:
        render._set(c, "transparent_max_bounces", sur.TRANSPARENT_STEPS)        # (a view past many slats and leaves)


LAMP = {"WHITE": 11.0, "DARK": 9.0, "WOOD": 8.0}              # the soft light's strength at Brightness 1


def drop() -> None:
    """The stand is gone (another background): its made-up picture and its copies of materials go; the kit's own logo
    stays packed, so the stand comes back the same on a PC without the kit."""
    for coll, gone in ((bpy.data.materials, lambda m: m.name.startswith(SIDED) and m.users == 0),
                       (bpy.data.meshes, lambda m: m.get("fr_stand_plant") and m.users == 0)):
        old = [x for x in coll if gone(x)]
        if old:
            bpy.data.batch_remove(old)


# =============================================================================
# materials
# =============================================================================


def _side_group():
    """A node group: 1 where the camera is behind this surface's wall (camera rays only), else 0."""
    g = bpy.data.node_groups.get(SIDE_GROUP)
    if g is not None and g.get("fr_version") == VERSION:
        return g
    if g is None:
        g = bpy.data.node_groups.new(SIDE_GROUP, "ShaderNodeTree")
        g.interface.new_socket("Cut", in_out="OUTPUT", socket_type="NodeSocketFloat")
    g["fr_version"] = VERSION
    n, L = g.nodes, g.links
    n.clear()

    def node(kind, **kw):
        x = n.new(kind)
        for k, v in kw.items():
            setattr(x, k, v)
        return x

    def attr(name):
        return node("ShaderNodeAttribute", attribute_type="OBJECT", attribute_name=name).outputs["Fac"]

    def math_(op, *vals):
        m = node("ShaderNodeMath", operation=op)
        for i, v in enumerate(vals):
            if isinstance(v, bpy.types.NodeSocket):
                L.new(v, m.inputs[i])
            else:
                m.inputs[i].default_value = v
        return m.outputs[0]
    geo = node("ShaderNodeNewGeometry")
    # the camera: back from the point along the view ray
    far = node("ShaderNodeVectorMath", operation="SCALE")
    L.new(geo.outputs["Incoming"], far.inputs[0])
    L.new(node("ShaderNodeCameraData").outputs["View Distance"], far.inputs["Scale"])
    cam = node("ShaderNodeVectorMath", operation="ADD")
    L.new(geo.outputs["Position"], cam.inputs[0])
    L.new(far.outputs["Vector"], cam.inputs[1])
    xyz = node("ShaderNodeSeparateXYZ")
    L.new(cam.outputs["Vector"], xyz.inputs[0])
    along = math_("ADD", math_("MULTIPLY", xyz.outputs["X"], attr(SIDE + "_x")),
                  math_("MULTIPLY", xyz.outputs["Y"], attr(SIDE + "_y")))
    cut = math_("MULTIPLY", math_("GREATER_THAN", along, attr(SIDE + "_d")),
                math_("GREATER_THAN", xyz.outputs["Z"], attr(SIDE + "_z")))
    out = node("NodeGroupOutput")
    L.new(math_("MULTIPLY", cut, node("ShaderNodeLightPath").outputs["Is Camera Ray"]), out.inputs[0])
    return g


def _put_side(nt) -> None:
    """The side rule before every material output of a tree."""
    for out in [n for n in nt.nodes if n.bl_idname == "ShaderNodeOutputMaterial" and n.inputs["Surface"].is_linked]:
        src = out.inputs["Surface"].links[0].from_socket
        g = nt.nodes.new("ShaderNodeGroup")
        g.node_tree = _side_group()
        mix, clear = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeBsdfTransparent")
        nt.links.new(g.outputs[0], mix.inputs[0])
        nt.links.new(src, mix.inputs[1])
        nt.links.new(clear.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs["Surface"])


def _sided(ob) -> None:
    """Every material of a side's object with the rule in it. The stand's own have it already (``make``); the app's plants
    and clothes get a copy that has."""
    me = ob.data
    for i, m in enumerate(me.materials):
        if m is None or m.name.startswith(SIDED) or m.get("fr_env") in KEYS:
            continue
        name = SIDED + m.name
        c = bpy.data.materials.get(name)
        if c is None:
            c = m.copy()
            c.name = name
            for k in ("fr_env", "fr_prop_mat", "fr_version"):          # (never taken for the original)
                if k in c:
                    del c[k]
            _put_side(c.node_tree)
        me.materials[i] = c


def _set_picture(mat, img) -> None:
    for n in mat.node_tree.nodes:
        if n.bl_idname == "ShaderNodeTexImage":
            n.image = img


def emits(key: str) -> bool:
    return key in ("st_led", "st_led_soft", "st_box", "st_logo", "st_ink") or key.startswith("st_backdrop")


def second(mat, key: str) -> None:
    """After ``surroundings._make`` wired the output: the side rule, and which surfaces light the scene."""
    if not key.startswith(("st_floor", "st_aisle", "st_backdrop", "st_lamp")):
        _put_side(mat.node_tree)
    for owner in (mat, getattr(mat, "cycles", None)):
        if owner is not None and hasattr(owner, "emission_sampling"):
            owner.emission_sampling = "FRONT" if key == "st_lamp" else "NONE"
            break


def make(t, key: str):
    """The shader of one of the stand's surfaces (``t``: ``surroundings._NT``)."""
    from . import surroundings as sur
    from .floor_looks import _B
    b = _B(t)
    what, _dot, style = key.partition(".")

    def attr(name, out="Vector"):
        return t.node("ShaderNodeAttribute", _attribute_type="OBJECT", _attribute_name=name).outputs[out]

    def glow(color, strength):
        e = t.node("ShaderNodeEmission")
        t.set(e, "Color", color if not isinstance(color, tuple) else (*color[:3], 1.0))
        t.set(e, "Strength", strength)
        return e.outputs["Emission"]

    if what == "st_lamp":                                   # downwards only
        geo = t.node("ShaderNodeNewGeometry")
        return glow((1.0, 0.985, 0.965), b.mul(b.sub(1.0, geo.outputs["Backfacing"]), attr("fr_stand_lamp", "Fac")))
    if what in ("st_box", "st_ink"):
        return glow(attr("fr_box" if what == "st_box" else "fr_ink", "Color"), attr("fr_exp", "Fac"))
    if what == "st_logo":
        tex = t.node("ShaderNodeTexImage", _interpolation="Cubic", _extension="EXTEND")
        t.link(t.node("ShaderNodeTexCoord").outputs["UV"], tex.inputs["Vector"])
        return glow(tex.outputs["Color"], attr("fr_exp", "Fac"))
    if what in ("st_led", "st_led_soft"):
        return glow((1.0, 0.97, 0.93), 7.0 if what == "st_led" else 1.6)
    if what == "st_backdrop":
        return glow(attr("fr_back", "Color"), 1.0)
    if what == "st_aisle":
        return _aisle(t, b, sur, style)
    if what == "st_floor":
        return _floor(t, b, sur, style)
    if what == "st_wall":
        base = sur._srgb(0.93, 0.933, 0.936) if style == "white" else sur._srgb(0.17, 0.18, 0.195)
        seams = sur._lines(t, 1.0, 1.0, 0.006)
        return sur._principled(t, sur._mix_color(t, b.mul(seams, 0.35), base, tuple(c * 0.4 for c in base)), 0.42,
                               normal=sur._bump(t, seams, 0.25, 0.004))
    if what == "st_plaster":
        n = sur._noise(t, 9.0, 5.0, 0.6, sur._coords(t))
        return sur._principled(t, sur._srgb(0.90, 0.885, 0.855), 0.8, normal=sur._bump(t, n, 0.12, 0.004))
    if what in ("st_slat", "st_top"):
        return _wood(t, b, sur, upright=what == "st_slat")
    if what == "st_slat_back":
        return sur._principled(t, (0.018, 0.016, 0.014), 0.8)
    if what == "st_band":
        return sur._principled(t, attr("fr_c1", "Color"), 0.38)
    if what == "st_edge":
        return sur._principled(t, attr("fr_c2", "Color"), 0.35)
    if what == "st_leaflet":
        return sur._principled(t, attr("fr_c1", "Color"), 0.3)
    if what == "st_metal" or (what == "st_frame" and style != "white"):
        dark = what == "st_frame"
        return sur._principled(t, (0.05, 0.052, 0.056) if dark else (0.62, 0.63, 0.64), 0.4 if dark else 0.3,
                               metal=0.0 if dark else 1.0)
    flat = {"st_frame": ((0.92, 0.92, 0.92), 0.35), "st_planter": ((0.24, 0.245, 0.25), 0.55),
            "st_soil": ((0.13, 0.10, 0.075), 0.95), "st_seat": ((0.13, 0.135, 0.14), 0.5),
            "st_paper": ((0.93, 0.93, 0.92), 0.5),
            "st_counter": ({"white": (0.93, 0.93, 0.93), "dark": (0.15, 0.155, 0.165), "wood": (0.90, 0.885, 0.855)}.get(
                style, (0.9, 0.9, 0.9)), 0.35)}
    rgb, rough = flat[what]
    return sur._principled(t, sur._srgb(*rgb), rough)


def _floor(t, b, sur, style: str):
    P = sur._coords(t)
    if style == "wood":
        tone = t.node("ShaderNodeTexBrick", _offset=0.37, _offset_frequency=2, Vector=P, Color1=(0, 0, 0, 1),
                      Color2=(1, 1, 1, 1), Mortar=(0.5, 0.5, 0.5, 1), Scale=1.0, Bias=0.0,
                      **{"Mortar Size": 0.0015, "Mortar Smooth": 0.1, "Brick Width": 1.9, "Row Height": 0.19})
        joint = tone.outputs["Fac"]
        grain = t.node("ShaderNodeVectorMath", _operation="MULTIPLY", Vector=P)
        grain.inputs[1].default_value = (1.4, 22.0, 1.0)
        off = t.node("ShaderNodeVectorMath", _operation="MULTIPLY_ADD", Vector=tone.outputs["Color"])
        off.inputs[1].default_value = (7.0, 3.0, 11.0)
        t.link(grain.outputs[0], off.inputs[2])
        n = sur._noise(t, 2.2, 6.0, 0.62, off.outputs[0])
        a, c = sur._srgb(0.60, 0.47, 0.335), sur._srgb(0.76, 0.635, 0.485)
        col = sur._mix_color(t, sur._ramp(t, n, 0, 1, 0.3, 0.72), a, c)
        plank = t.node("ShaderNodeSeparateColor", Color=tone.outputs["Color"]).outputs[0]
        col = sur._mix_color(t, b.mul(b.sub(1.0, plank), 0.35), col, sur._srgb(0.50, 0.375, 0.26))
        col = sur._mix_color(t, b.mul(joint, 0.75), col, (0.05, 0.035, 0.022))
        return sur._principled(t, col, sur._ramp(t, n, 0.30, 0.44), normal=sur._bump(t, b.mul(joint, -1.0), 0.3, 0.002))
    joints = sur._lines(t, 1.0, 1.0, 0.005)
    n = sur._noise(t, 0.9, 4.0, 0.6, P)
    if style == "dark":
        base = sur._srgb(0.155, 0.165, 0.18)
        col = sur._mix_color(t, joints, base, (0.004, 0.004, 0.004))
        rough = sur._ramp(t, n, 0.13, 0.24)
    else:
        base = sur._srgb(0.85, 0.855, 0.86)
        col = sur._mix_color(t, b.mul(joints, 0.55), base, (0.25, 0.25, 0.25))
        rough = sur._ramp(t, n, 0.17, 0.28)
    return sur._principled(t, col, b.mx(rough, b.mul(joints, 0.7)), normal=sur._bump(t, b.mul(joints, -1.0), 0.25, 0.002))


def _wood(t, b, sur, upright: bool):
    """Oak: long grain along the slat (z) or the counter's top (y), each slat its own tone."""
    P = sur._coords(t)
    s = t.node("ShaderNodeVectorMath", _operation="MULTIPLY", Vector=P)
    s.inputs[1].default_value = (24.0, 24.0, 1.1) if upright else (24.0, 1.1, 24.0)
    n = sur._noise(t, 1.6, 5.0, 0.6, s.outputs[0])
    col = sur._mix_color(t, sur._ramp(t, n, 0, 1, 0.3, 0.7), sur._srgb(0.61, 0.46, 0.31), sur._srgb(0.78, 0.64, 0.475))
    return sur._principled(t, col, 0.5)


def _aisle(t, b, sur, style: str):
    """The hall's floor round the stand: a plain carpet that fades into the backdrop, so no horizon is seen."""
    tc = t.node("ShaderNodeTexCoord")
    n = sur._noise(t, 220.0, 2.0, 0.6, tc.outputs["Object"])
    base = {"white": (0.70, 0.71, 0.725), "dark": (0.10, 0.105, 0.115), "wood": (0.66, 0.645, 0.62)}[style]
    base = sur._srgb(*base)
    cloth = sur._principled(t, sur._mix_color(t, n, tuple(c * 0.85 for c in base), tuple(c * 1.15 for c in base)), 0.95)
    far = t.node("ShaderNodeVectorMath", _operation="LENGTH", Vector=tc.outputs["Object"]).outputs["Value"]
    reach = t.node("ShaderNodeAttribute", _attribute_type="OBJECT", _attribute_name="fr_reach").outputs["Fac"]
    fade = b.step(b.m("DIVIDE", far, b.mx(reach, 0.001)), 0.16, 0.62)
    back = sur._emission(t, (0.5, 0.5, 0.5), 1.0)
    t.link(t.node("ShaderNodeAttribute", _attribute_type="OBJECT", _attribute_name="fr_back").outputs["Color"],
           back.node.inputs["Color"])
    mix = t.node("ShaderNodeMixShader", Fac=b.mul(fade, t.node("ShaderNodeLightPath").outputs["Is Camera Ray"]))
    t.link(cloth, mix.inputs[1])
    t.link(back, mix.inputs[2])
    return mix.outputs[0]


# =============================================================================
# picking the kit
# =============================================================================

_ITEMS: list = []


def _items(_self, _context):
    from . import video
    _ITEMS[:] = [("OWN", "This project's own", "The kit this project uses for its videos and logos; without one: "
                                               "Fresing's", "FILE_BLEND", 0)]
    seen = set()
    for k, _folder, badge in video.all_kits():
        if k.name.lower() not in seen:
            seen.add(k.name.lower())
            _ITEMS.append(("KIT:" + k.name, k.name, f"{badge}. Its logo and colours on the stand", "COLOR", len(_ITEMS)))
    return _ITEMS


class FRESING_OT_stand_kit(bpy.types.Operator):
    """Puts another brand kit on the exhibition stand: its logo, colours and contact line. The project's own kit, for
    videos and logos on pictures, stays as it is"""
    bl_idname = "fresing.stand_kit"
    bl_label = "Brand kit on the stand"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    pick: EnumProperty(name="Brand kit", description="The kit whose logo and colours the stand shows", items=_items)

    def execute(self, context):
        context.scene.fresing.env_stand_kit = "" if self.pick == "OWN" else self.pick[4:]
        return {"FINISHED"}


CLASSES = (FRESING_OT_stand_kit,)
