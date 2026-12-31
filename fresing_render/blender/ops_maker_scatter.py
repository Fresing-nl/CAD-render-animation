"""Plant layers' buttons (task 0628b: Add plant layer, Remove plant layer) and the Outdoor tab's **Plants and rocks**
step (task 0628c): pick a layer, its settings (density, size, shuffle, show in the view, what a prop grows like), a
prop from the picker as a layer, and **the Plants brush**. The work on the layers is ``maker_scatter``'s
(``tasks/0628/SCATTER-API.md``); this file is what the buttons call.

**The picked layer** is kept in memory per scene name (``picked`` / ``pick``; the first layer when none is picked) –
never saved: it is what the page shows, not a choice of the project.

**The Plants brush** (``fresing.plants_brush``) is a modal in the Surroundings maker's view, made like the terrain's
brush tool (``ops_maker_terrain``): the ring under the mouse lies on the ground (a POST_VIEW handler of its own); a press
starts a stroke, every mouse move places the dabs the path has reached (``T.Stroke``, the page's Spacing × radius
apart), each dab paints the picked layer's channel (``Terrain.channel_dab``: towards Strength × the pen's pressure,
never lower; Erase takes it towards 0), the changed tiles and only that layer's plants are written
(``maker_terrain.update`` → ``maker_scatter.on_tiles``), and the release pushes ONE undo step ("Plants stroke"; CLAUDE.md
8, task 0565 – no UNDO flag of its own). Ctrl does the opposite (Paint ↔ Erase), [ and ] change the size, the wheel and
the middle mouse button move the view, Esc or a right click end it; over the page every event passes. The terrain's
brush and this one never run together: starting one ends the other.

**One plain function** does a stroke: ``plants_stroke(scene, lid, points, …)`` – the modal's strokes go through the
same ``_Dabber``, so tests and the PC check run the very code a mouse runs.

**The Map's dots** (``dots``): each layer's plants as dots in the layer's colour (``colour``), at most ``DOTS`` a layer,
thinned evenly (every k-th plant in the core's tile order); kept per scene until the plants change.
"""

from __future__ import annotations

import math
from pathlib import Path

import bpy
from bpy.props import BoolProperty, EnumProperty, StringProperty

from ..core import geo
from ..core import plant_regions as R
from ..core import scatter as S
from ..core import terrain as T
from ..core import units
from . import form_window, maker_scatter, maker_window


KIND_ITEMS = [(k.id, k.words, f"A layer of {k.words.lower()}") for k in S.KINDS.values()]
GROWS_ITEMS = [(k.id, k.words, f"Spaced, sized and placed on the ground like {k.words.lower()}")
               for k in S.KINDS.values() if not k.dense]

DOTS = 2000                       # at most this many dots a layer on the Map
SIZE_MIN, SIZE_MAX = 0.25, 4.0    # the Size setting: × the kind's own sizes
COLOURS = {"broadleaf": (0.16, 0.55, 0.12), "conifer": (0.05, 0.36, 0.24), "bush": (0.50, 0.78, 0.22),
           "boulder": (0.55, 0.55, 0.55), "stones": (0.80, 0.78, 0.72), "grass": (0.72, 0.86, 0.30)}
PICTURES = Path(__file__).resolve().parents[1] / "data" / "region_pictures"    # tools/make_region_pictures.py
NONE_WORDS = "Dutch plants"
PROP_COLOUR = (0.92, 0.55, 0.15)  # a layer that scatters a prop from the picker
RING_PAINT = (0.45, 0.95, 0.35)
RING_ERASE = (1.0, 0.35, 0.35)
NAVIGATE = {"MIDDLEMOUSE", "WHEELUPMOUSE", "WHEELDOWNMOUSE", "WHEELINMOUSE", "WHEELOUTMOUSE", "TRACKPADPAN",
            "TRACKPADZOOM", "MOUSEROTATE", "MOUSESMARTZOOM"}
MOVES = {"MOUSEMOVE", "INBETWEEN_MOUSEMOVE"}

_PICKED: dict = {}                # scene name -> layer id
_DOTS: dict = {}                  # scene name -> (key, [(layer id, colour, xy float32 (n, 2))])
_TOOL = {"op": None, "ring": None, "colour": RING_PAINT, "handle": None, "erase": False}
_ICONS = {"pc": None}


def _mt():
    from . import maker_terrain
    return maker_terrain


def _ot():
    from . import ops_maker_terrain
    return ops_maker_terrain


# --------------------------------------------------------------------------------------------------------------------
# the picked layer and its settings


def picked(scene) -> str | None:
    """The layer the page shows the settings of and the brush paints (the first layer when none was picked)."""
    if scene is None:
        return None
    ids = [ly.id for ly in maker_scatter.layers(scene)]
    lid = _PICKED.get(scene.name)
    if lid in ids:
        return lid
    return ids[0] if ids else None


def pick(scene, lid: str) -> bool:
    if all(ly.id != lid for ly in maker_scatter.layers(scene)):
        return False
    _PICKED[scene.name] = lid
    return True


def picked_layer(scene):
    lid = picked(scene)
    sc = maker_scatter.live(scene)
    return sc.layer(lid) if sc is not None and lid is not None else None


def colour(ly) -> tuple:
    """The layer's colour (its swatch on the page and its dots on the Map): its kind's, orange for a picker prop."""
    if ly is None:
        return (1.0, 1.0, 1.0)
    if str(ly.source).startswith("lib:"):
        return PROP_COLOUR
    return COLOURS.get(ly.kind, (1.0, 1.0, 1.0))


def size_factor(ly) -> float:
    """The layer's Size as the page shows it: × its kind's own sizes (1 = the kind's)."""
    if ly is None or ly.size is None:
        return 1.0
    return float(ly.sizes[1]) / float(S.KINDS[ly.kind].size[1])


def shown(scene, lid: str) -> bool:
    """The layer shows in the 3D view (its modifier's viewport switch; renders always show it)."""
    ob = maker_scatter.layer_object(scene, lid)
    if ob is None:
        return True
    mod = ob.modifiers.get(maker_scatter.MOD) or ob.modifiers.get(maker_scatter.GRASS_MOD)
    return bool(mod.show_viewport) if mod is not None else True


def set_shown(scene, lid: str, on: bool) -> None:
    ob = maker_scatter.layer_object(scene, lid)
    if ob is None:
        return
    for mod in ob.modifiers:
        if mod.name in (maker_scatter.MOD, maker_scatter.GRASS_MOD) and mod.show_viewport != bool(on):
            mod.show_viewport = bool(on)
    maker_scatter._big(scene)
    _DOTS.pop(scene.name, None)


def setting(scene, key: str):
    """The picked layer's setting ``key`` (density, size, show, grows) for the page's fields; a default when none."""
    ly = picked_layer(scene)
    if key == "density":
        return float(ly.density) if ly is not None else 1.0
    if key == "size":
        return size_factor(ly)
    if key == "show":
        return shown(scene, ly.id) if ly is not None else True
    if key in ("full", "cull"):
        return bool(maker_scatter.view_settings(scene)["full_in_view" if key == "full" else "cull_in_view"])
    if key == "grows":
        ids = [i[0] for i in GROWS_ITEMS]
        return ids.index(ly.kind) if ly is not None and ly.kind in ids else 0
    raise KeyError(key)


def set_setting(scene, key: str, value) -> bool:
    """Change the picked layer's setting ``key``; False when there is no layer or the value was refused (the
    refusal's words go to the maker's help line)."""
    if key in ("full", "cull"):
        maker_scatter.set_view(scene, **{"full_in_view" if key == "full" else "cull_in_view": bool(value)})
        return True
    ly = picked_layer(scene)
    if ly is None:
        return False
    try:
        if key == "density":
            v = min(1.0, max(0.0, float(value)))
            if abs(v - ly.density) > 1e-6:
                maker_scatter.change_layer(scene, ly.id, density=v)
        elif key == "size":
            f = min(SIZE_MAX, max(SIZE_MIN, float(value)))
            if abs(f - size_factor(ly)) > 1e-6:
                lo, hi = S.KINDS[ly.kind].size
                size = None if abs(f - 1.0) < 1e-6 else (min(S.SIZE_MAX, lo * f), min(S.SIZE_MAX, hi * f))
                maker_scatter.change_layer(scene, ly.id, size=size)
        elif key == "show":
            set_shown(scene, ly.id, bool(value))
        elif key == "grows":
            kind = GROWS_ITEMS[int(value)][0]
            if kind != ly.kind and not S.KINDS[ly.kind].dense:
                maker_scatter.change_layer(scene, ly.id, kind=kind)
        else:
            raise KeyError(key)
    except S.ScatterError as exc:
        maker_window.say(str(exc), bad=True)
        return False
    _DOTS.pop(scene.name, None)
    return True


def shuffle(scene, lid: str) -> bool:
    """A new seed for the layer: its plants stand elsewhere in the same painted places, as many as before."""
    sc = maker_scatter.live(scene)
    ly = sc.layer(lid) if sc is not None else None
    if ly is None:
        return False
    maker_scatter.change_layer(scene, lid, seed=(int(ly.seed) + 1) % 2 ** 31)
    _DOTS.pop(scene.name, None)
    return True


def tab_rows(scene) -> list:
    """The list as the page draws it: [(id, name, kind, count or None for grass, shown)] in the user's order."""
    out = []
    for ly in maker_scatter.layers(scene):
        dense = S.KINDS[ly.kind].dense
        out.append((ly.id, ly.name, ly.kind, None if dense else maker_scatter.count(scene, ly.id), shown(scene, ly.id)))
    return out


def row_text(row) -> str:
    _lid, name, _kind, n, _shown = row
    return f"{name} · {n:,}" if n is not None else f"{name} · near the camera"


def guess_kind(item) -> str:
    """What a prop from the picker grows like, from its name and tags (the user can change it: Grows like)."""
    words = " ".join([str(getattr(item, "name", ""))] + [str(t) for t in getattr(item, "tags", ())]).lower()
    for kind, keys in (("conifer", ("pine", "spruce", "fir", "conifer", "cedar", "larch")),
                       ("broadleaf", ("tree", "oak", "beech", "birch", "maple", "poplar", "willow")),
                       ("bush", ("bush", "shrub", "hedge", "fern", "plant")),
                       ("stones", ("pebble", "stone", "gravel"))):
        if any(k in words for k in keys):
            return kind
    return "boulder"


def library_props() -> list:
    """The picker's props that can be scattered: from a library or your own folders, on this PC (Fresing's built-in
    props are drawn by code and cannot be)."""
    try:
        from . import libraries
        got = libraries.items("prop")
    except Exception:  # noqa: BLE001 - no libraries: none to offer
        return []
    return [it for it in got if not it.builtin and it.on_pc and getattr(it, "file", "")]


# --------------------------------------------------------------------------------------------------------------------
# the region of the world (task 0818d)


def region_words(region: str) -> str:
    return R.REGIONS[region][0] if region in R.REGIONS else NONE_WORDS


def region_picture(region: str) -> int:
    """The icon of the region's small picture (0 where pictures cannot be made: a background run, no region)."""
    if bpy.app.background or region not in R.REGIONS:
        return 0
    try:
        from bpy.utils import previews
        if _ICONS["pc"] is None:
            _ICONS["pc"] = previews.new()
        pc = _ICONS["pc"]
        if region not in pc:
            pc.load(region, str(PICTURES / f"{region}.jpg"), "IMAGE")
        return pc[region].icon_id
    except Exception:  # noqa: BLE001 - a menu never breaks over a picture
        return 0


def free_pictures() -> None:
    if _ICONS["pc"] is not None:
        from bpy.utils import previews
        try:
            previews.remove(_ICONS["pc"])
        except Exception:  # noqa: BLE001
            pass
        _ICONS["pc"] = None


def set_plants_region(context, region: str) -> bool:
    """Every plant layer at once gets the region's plants (``maker_scatter.set_region``). The first time a region is
    picked its plants are grown, which takes some seconds: the mouse shows that the app is busy. No undo step (the
    caller's)."""
    wm, win = context.window_manager, context.window
    if win is not None:
        win.cursor_set("WAIT")
    wm.progress_begin(0.0, 1.0)
    try:
        wm.progress_update(0.3)
        changed = maker_scatter.set_region(context.scene, region)
    finally:
        wm.progress_end()
        if win is not None:
            win.cursor_set("DEFAULT")
    _DOTS.pop(context.scene.name, None)
    maker_window.redraw()
    return changed


def region_from_place(context, lat: float, lon: float):
    """The plants of the region at ``lat``, ``lon`` (task 0636's areas from a map call this too). Returns the
    ``plant_regions.Place``; refused in words (``ScatterError``) where no plants are known – nothing changes then."""
    place = R.region_at(lat, lon)
    if not place.region:
        raise S.ScatterError(place.words)
    set_plants_region(context, place.region)
    return place


def mix_lines(scene) -> list:
    """What the picked layer grows in the region, [(plant name, share in percent)], the most first ([] without a region
    or for rocks and picker props)."""
    sc = maker_scatter.live(scene)
    ly = picked_layer(scene)
    if sc is None or ly is None or sc.bare(ly):
        return []
    mix = sc.mix_of(ly)
    return [(p.name, round(100.0 * s)) for p, s in zip(mix.plants, mix.shares)] if mix is not None else []


# --------------------------------------------------------------------------------------------------------------------
# the Map's dots


def dots(scene) -> list:
    """[(layer id, colour, xy (n, 2) float32)] of the layers shown in the view, each at most ``DOTS`` plants thinned
    evenly (every k-th in the core's tile order); grass gives none."""
    sc = maker_scatter.live(scene)
    if sc is None:
        _DOTS.pop(scene.name, None)
        return []
    t = _mt().current(scene)
    key = (getattr(t, "version", 0), sc.version, tuple((ly.id, sc.count(ly.id), shown(scene, ly.id))
                                                        for ly in sc.layers))
    kept = _DOTS.get(scene.name)
    if kept is not None and kept[0] == key:
        return kept[1]
    import numpy as np
    out = []
    for ly in sc.layers:
        if S.KINDS[ly.kind].dense or not shown(scene, ly.id):
            continue
        p = sc.layer_points(ly.id)
        n = len(p["x"])
        if not n:
            continue
        step = max(1, math.ceil(n / DOTS))
        xy = np.stack([p["x"][::step], p["y"][::step]], axis=1).astype(np.float32)
        out.append((ly.id, colour(ly), xy))
    _DOTS[scene.name] = (key, out)
    return out


def draw_dots(scene) -> None:
    """Draw the dots over the Map (called by ``maker_map.draw_view`` in the maker window's view, after its picture)."""
    got = dots(scene)
    if not got:
        return
    import gpu
    from gpu_extras.batch import batch_for_shader
    sh = gpu.shader.from_builtin("UNIFORM_COLOR")
    gpu.state.depth_test_set("NONE")
    gpu.state.blend_set("ALPHA")
    for _lid, col, xy in got:
        pos = [(float(x), float(y), 0.0) for x, y in xy]
        batch = batch_for_shader(sh, "POINTS", {"pos": pos})
        for size, c in ((8.0, (0.0, 0.0, 0.0, 0.8)), (5.0, (*col, 1.0))):
            gpu.state.point_size_set(size)
            sh.uniform_float("color", c)
            batch.draw(sh)
    gpu.state.point_size_set(1.0)
    gpu.state.blend_set("NONE")


# --------------------------------------------------------------------------------------------------------------------
# the Plants brush


class _Dabber:
    """One stroke on a layer: ``dab(x, y, pressure)`` paints its channel once; ``stroke`` places the dabs along a path
    (``T.Stroke``, ``spacing`` × the radius apart)."""

    def __init__(self, t, lid: str, radius: float, strength: float, erase: bool = False, spacing: float = 0.25):
        self.t, self.channel = t, S.PREFIX + lid
        self.radius, self.strength, self.erase = float(radius), float(strength), bool(erase)
        self.dabs = 0
        self.stroke = T.Stroke(self.dab, self.radius, max(1e-3, float(spacing) * self.radius))

    def dab(self, x: float, y: float, pressure: float = 1.0) -> None:
        value = min(1.0, max(0.0, self.strength * max(0.0, float(pressure))))
        self.dabs += int(bool(self.t.channel_dab(self.channel, x, y, self.radius, value, self.erase)))


def _dabber(scene, t, lid: str, erase: bool, radius=None, strength=None) -> _Dabber:
    o = scene.fresing.maker.outdoor
    return _Dabber(t, lid, o.radius if radius is None else radius, o.strength if strength is None else strength,
                   erase=erase, spacing=o.spacing)


def plants_stroke(scene, lid: str, points, radius=None, strength=None, erase: bool = False, pressures=None) -> int:
    """One stroke of the Plants brush on layer ``lid`` along ``points`` [(x, y), …] in metres, as a mouse makes it: the
    page's Size, Strength and Spacing unless given. Paint takes the layer's painting towards Strength × pressure (never
    lower), Erase towards nothing. Writes the changed tiles (and that layer's plants) once at the end; returns how many
    dabs touched the ground. No undo step (the caller's)."""
    t = _mt().current(scene)
    if t is None:
        raise S.ScatterError("There is no terrain yet: Make terrain first")
    sc = maker_scatter.live(scene)
    if sc is None or sc.layer(lid) is None:
        raise S.ScatterError("There is no such plant layer: add one first")
    pts = [(float(p[0]), float(p[1])) for p in points]
    if not pts:
        return 0
    pr = [1.0] * len(pts) if pressures is None else [float(p) for p in pressures]
    if len(pr) != len(pts):
        raise S.ScatterError("A stroke needs one pressure per point")
    d = _dabber(scene, t, lid, erase, radius, strength)
    for (x, y), p in zip(pts, pr):
        d.stroke.to(x, y, p)
    _mt().update(scene)
    _DOTS.pop(scene.name, None)
    return d.dabs


def running() -> bool:
    op = _TOOL.get("op")
    if op is None:
        return False
    try:
        op.bl_idname
        return True
    except ReferenceError:
        _TOOL["op"] = None
        return False


def running_erase() -> bool:
    return running() and bool(_TOOL.get("erase"))


def end_tool() -> None:
    """Ask a running Plants brush to end at its next event."""
    if running():
        _TOOL["op"]._end_asked = True
    _TOOL["ring"] = None


def _draw_ring() -> None:
    pts = _TOOL.get("ring")
    if pts is None or not maker_window.is_view(bpy.context):
        return
    try:
        import gpu
        from gpu_extras.batch import batch_for_shader
        sh = gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR")
        vp = gpu.state.viewport_get()
        sh.uniform_float("viewportSize", (vp[2], vp[3]))
        gpu.state.blend_set("ALPHA")
        gpu.state.depth_test_set("NONE")
        batch = batch_for_shader(sh, "LINE_STRIP", {"pos": pts})
        for width, col in ((4.0, (0.0, 0.0, 0.0, 0.6)), (2.0, (*_TOOL["colour"], 1.0))):
            sh.uniform_float("lineWidth", width)
            sh.uniform_float("color", col)
            batch.draw(sh)
        gpu.state.blend_set("NONE")
    except Exception:  # noqa: BLE001 - drawing must never break the view
        pass


def _add_ring_handler() -> None:
    if _TOOL["handle"] is None and not bpy.app.background:
        _TOOL["handle"] = bpy.types.SpaceView3D.draw_handler_add(_draw_ring, (), "WINDOW", "POST_VIEW")


def _remove_ring_handler() -> None:
    h = _TOOL.get("handle")
    _TOOL["handle"] = None
    _TOOL["ring"] = None
    if h is not None:
        try:
            bpy.types.SpaceView3D.draw_handler_remove(h, "WINDOW")
        except (ValueError, RuntimeError):
            pass


def help_text(scene, erase: bool) -> str:
    o = scene.fresing.maker.outdoor
    ly = picked_layer(scene)
    name = ly.name if ly is not None else "the layer"
    size = units.show(o.radius, "distance")
    if erase:
        return f"Drag on the ground to take {name} away (size {size}) · Ctrl: paint · [ ]: size · Esc ends"
    return f"Drag on the ground where {name} grow (size {size}) · Ctrl: erase · [ ]: size · Esc ends"


def _ray(area, event):
    """(origin, direction) of the view's ray under the mouse, or None outside the view (over the page …)."""
    from bpy_extras.view3d_utils import region_2d_to_origin_3d, region_2d_to_vector_3d
    region = maker_window.view_region(area)
    if region is None:
        return None
    x, y = event.mouse_x - region.x, event.mouse_y - region.y
    if not (0 <= x < region.width and 0 <= y < region.height):
        return None
    tools = next((r for r in area.regions if r.type == "TOOLS"), None)
    if tools is not None and tools.width > 1 and tools.x <= event.mouse_x < tools.x + tools.width \
            and tools.y <= event.mouse_y < tools.y + tools.height:
        return None                                           # over the page
    rv = area.spaces.active.region_3d
    return tuple(region_2d_to_origin_3d(region, rv, (x, y))), tuple(region_2d_to_vector_3d(region, rv, (x, y)))


# --------------------------------------------------------------------------------------------------------------------
# operators


class FRESING_OT_plants_add(bpy.types.Operator):
    """Adds a layer of plants or rocks to the ground. Paint where they grow: nothing stands until you paint"""
    bl_idname = "fresing.plants_add"
    bl_label = "Add plant layer"
    bl_options = {"REGISTER", "UNDO"}

    kind: EnumProperty(name="Kind", items=KIND_ITEMS,
                       description="What grows on the layer: trees, bushes, rocks or grass. Each has its own spacing "
                                   "and the ground kinds it grows on")

    @classmethod
    def poll(cls, context):
        return context.scene is not None and _mt().current(context.scene) is not None

    def execute(self, context):
        try:
            ly = maker_scatter.add_layer(context.scene, self.kind)
        except S.ScatterError as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        pick(context.scene, ly.id)
        self.report({"INFO"}, f"Added the layer {ly.name}: paint where it grows")
        return {"FINISHED"}


def _prop_items(self, context):
    items = [(it.key, it.name, f"{it.source_label}: {it.description or it.name}") for it in library_props()]
    _prop_items.keep = items                     # Blender needs the strings kept alive while the list is open
    return items or [("", "(none on this PC)", "No props from a library or your own folders on this PC")]


class FRESING_OT_plants_add_prop(bpy.types.Operator):
    """Scatters a prop from the picker (a rock scan, a tree from a library or your own folders) as a layer: pick it in
    the list, then paint where it stands. It keeps its library's stamp, so the travel check knows it"""
    bl_idname = "fresing.plants_add_prop"
    bl_label = "A prop from the picker…"
    bl_options = {"REGISTER", "UNDO"}
    bl_property = "item"

    item: EnumProperty(name="Prop", items=_prop_items,
                       description="The prop to scatter: its own look and size, spaced like the kind its name "
                                   "suggests (Grows like changes it)")

    @classmethod
    def poll(cls, context):
        return context.scene is not None and _mt().current(context.scene) is not None

    def invoke(self, context, event):
        if not library_props():
            self.report({"INFO"}, "No props from a library or your own folders on this PC yet: get one in the "
                                  "Assets window (Props), then add it here")
            try:
                bpy.ops.fresing.materials("INVOKE_DEFAULT", tab="PROPS")
            except (RuntimeError, TypeError, AttributeError):
                pass
            return {"CANCELLED"}
        context.window_manager.invoke_search_popup(self)
        return {"RUNNING_MODAL"}

    def execute(self, context):
        it = next((i for i in library_props() if i.key == self.item), None)
        if it is None:
            self.report({"WARNING"}, "That prop is not on this PC any more")
            return {"CANCELLED"}
        try:
            ly = maker_scatter.add_prop_layer(context.scene, it, kind=guess_kind(it))
        except (S.ScatterError, OSError, ValueError, RuntimeError) as exc:
            self.report({"WARNING"}, " ".join(str(exc).split()) or type(exc).__name__)
            return {"CANCELLED"}
        pick(context.scene, ly.id)
        self.report({"INFO"}, f"Added the layer {ly.name} ({S.KINDS[ly.kind].words.lower()}' spacing): paint where "
                              "it stands")
        return {"FINISHED"}


class FRESING_OT_plants_remove(bpy.types.Operator):
    """Removes a plant layer: its plants, its painted places and its object go. Undo brings it back"""
    bl_idname = "fresing.plants_remove"
    bl_label = "Remove plant layer"
    bl_options = {"REGISTER", "UNDO"}

    layer: StringProperty(name="Layer", options={"SKIP_SAVE"},
                          description="The layer's id (as the plants list shows it); empty: the picked layer")

    @classmethod
    def poll(cls, context):
        return context.scene is not None and bool(maker_scatter.layers(context.scene))

    def execute(self, context):
        lid = self.layer or picked(context.scene)
        if not lid or not maker_scatter.remove_layer(context.scene, lid):
            self.report({"WARNING"}, "There is no such plant layer")
            return {"CANCELLED"}
        _DOTS.pop(context.scene.name, None)
        return {"FINISHED"}


class FRESING_OT_plants_pick(bpy.types.Operator):
    """Picks this layer: its settings show under the list and the Plants brush paints it"""
    bl_idname = "fresing.plants_pick"
    bl_label = "Pick plant layer"
    bl_options = {"UNDO"}                        # task 0722's rule: reading the layers may rebuild the terrain after an undo

    layer: StringProperty(name="Layer", options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        if not pick(context.scene, self.layer):
            return {"CANCELLED"}
        maker_window.redraw()
        return {"FINISHED"}


class FRESING_OT_plants_shuffle(bpy.types.Operator):
    """Shuffles the picked layer: its plants stand somewhere else in the same painted places – as many as before, a new
    arrangement. Undo brings the old one back"""
    bl_idname = "fresing.plants_shuffle"
    bl_label = "Shuffle"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return context.scene is not None and picked(context.scene) is not None

    def execute(self, context):
        try:
            ok = shuffle(context.scene, picked(context.scene))
        except S.ScatterError as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        return {"FINISHED"} if ok else {"CANCELLED"}


class FRESING_OT_plants_view(bpy.types.Operator):
    """Shows or hides this layer in the window's view (renders always show it): a dense forest can slow the view"""
    bl_idname = "fresing.plants_view"
    bl_label = "Show in the view"
    bl_options = {"UNDO"}

    layer: StringProperty(name="Layer", options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        if maker_scatter.layer_object(context.scene, self.layer) is None:
            return {"CANCELLED"}
        set_shown(context.scene, self.layer, not shown(context.scene, self.layer))
        maker_window.redraw()
        return {"FINISHED"}


class FRESING_OT_plants_brush(bpy.types.Operator):
    """Paints where the picked plant layer grows: press and drag over the ground in the window's view. Strength is how
    thickly they grow there (1 = full). Ctrl erases, [ and ] change the size, the wheel zooms; Esc or a right click
    ends the brush"""

    bl_idname = "fresing.plants_brush"
    bl_label = "Plants brush"
    bl_options = set()                       # no UNDO: each stroke pushes its own step (task 0565)

    erase: BoolProperty(name="Erase", default=False, options={"SKIP_SAVE"},
                        description="Take the picked layer's plants away where you drag, instead of painting them")

    @classmethod
    def description(cls, context, properties):
        if getattr(properties, "erase", False):
            return ("Erase: takes the picked layer's plants away where you drag over the ground in the window's view. "
                    "Ctrl paints, Esc ends the brush")
        return " ".join(cls.__doc__.split())

    @classmethod
    def poll(cls, context):
        return context.scene is not None and picked(context.scene) is not None

    def invoke(self, context, event):
        scene = context.scene
        if _mt().current(scene) is None:
            self.report({"INFO"}, "Make the terrain first")
            return {"CANCELLED"}
        if picked(scene) is None:
            self.report({"INFO"}, "Add a plant layer first")
            return {"CANCELLED"}
        if running():
            _TOOL["erase"] = bool(self.erase)            # the running brush takes it at its next press
            _TOOL["colour"] = RING_ERASE if self.erase else RING_PAINT
            maker_window.say(help_text(scene, self.erase))
            return {"FINISHED"}
        win = maker_window.window_of(context) or maker_window.window()
        area = maker_window.area_of(win)
        if area is None or bpy.app.background:
            self.report({"INFO"}, "Open the Surroundings maker first (Fresing > Surroundings maker…)")
            return {"CANCELLED"}
        if _ot().running():
            _ot().end_tool()                             # one brush at a time
        self._area = area
        self._dabber = None
        self._end_asked = False
        _TOOL.update(op=self, ring=None, erase=bool(self.erase), colour=RING_ERASE if self.erase else RING_PAINT)
        _add_ring_handler()
        maker_window.say(help_text(scene, self.erase))
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def _finish(self, context, how: str = "FINISHED") -> set:
        self._end_stroke(context)
        _TOOL.update(op=None)
        _remove_ring_handler()
        maker_window.done()
        return {how}

    def _end_stroke(self, context) -> None:
        d = self._dabber
        self._dabber = None
        if d is not None and d.dabs:
            _DOTS.pop(context.scene.name, None)
            from . import ops_panels
            ops_panels.undo_step("Plants stroke")

    def modal(self, context, event):
        scene = context.scene
        try:
            self._area.as_pointer()
            alive = self._area.spaces.active is not None
        except (ReferenceError, AttributeError):
            alive = False
        other = _ot()._TOOL.get("op") if _ot().running() else None
        if not alive or self._end_asked or (other is not None and not getattr(other, "_end_asked", False)):
            return self._finish(context, "CANCELLED")
        if event.type in {"ESC", "RIGHTMOUSE"} and event.value == "PRESS":
            return self._finish(context)
        if event.type in NAVIGATE or event.type.startswith("NDOF"):
            return {"PASS_THROUGH"}
        t = _mt().current(scene)
        lid = picked(scene)
        if t is None or lid is None:                     # removed, or undone to before it was made
            return self._finish(context, "CANCELLED")
        ray = _ray(self._area, event)
        if ray is None and self._dabber is None:
            _TOOL["ring"] = None
            return {"PASS_THROUGH"}                      # the page, another area: the user's own clicks
        o = scene.fresing.maker.outdoor
        if event.type in {"LEFT_BRACKET", "RIGHT_BRACKET"}:
            if event.value == "PRESS":
                o.radius = _ot().resized(o.radius, event.type)
                maker_window.say(help_text(scene, _TOOL["erase"]))
            return {"RUNNING_MODAL"}
        if event.type == "Z" and event.ctrl and self._dabber is None:
            return {"PASS_THROUGH"}                      # each stroke pushed its step: Blender's undo is right
        if event.type == "LEFTMOUSE" and event.value == "RELEASE":
            self._end_stroke(context)
            return {"RUNNING_MODAL"}
        if event.type not in MOVES and event.type != "LEFTMOUSE" and event.type not in {"LEFT_CTRL", "RIGHT_CTRL"}:
            return {"RUNNING_MODAL"}                     # keys over the view do nothing else meanwhile
        erase = (bool(_TOOL["erase"]) != bool(event.ctrl)) if self._dabber is None else self._dabber.erase
        hit = t.ray(*ray) if ray is not None else None
        if hit is None:
            _TOOL["ring"] = None
            maker_window.redraw()
            return {"RUNNING_MODAL"}
        x, y = float(hit[0]), float(hit[1])
        radius = self._dabber.radius if self._dabber is not None else o.radius
        _TOOL["ring"] = [tuple(p) for p in t.circle(x, y, radius)]
        _TOOL["colour"] = RING_ERASE if erase else RING_PAINT
        p = float(event.pressure) if o.pressure and event.pressure > 0 else 1.0
        if event.type == "LEFTMOUSE" and event.value in {"PRESS", "DOUBLE_CLICK"} and self._dabber is None:
            self._dabber = _dabber(scene, t, lid, erase)
            self._dabber.stroke.to(x, y, p)
            _mt().update(scene)
        elif event.type in MOVES and self._dabber is not None:
            if self._dabber.stroke.to(x, y, p):
                _mt().update(scene)
        maker_window.redraw()
        return {"RUNNING_MODAL"}


class FRESING_OT_plants_region(bpy.types.Operator):
    """Gives every plant layer the plants of this region of the world: the places you painted stay, only the plants
    change. The first time takes some seconds. Ctrl+Z takes it back"""
    bl_idname = "fresing.plants_region"
    bl_label = "Region"
    bl_options = {"REGISTER", "UNDO"}

    region: StringProperty(name="Region", options={"SKIP_SAVE"},
                           description="The region's id; empty: no region, the Dutch plants")

    @classmethod
    def description(cls, context, properties):
        rid = getattr(properties, "region", "")
        if rid in R.REGIONS:
            words, note = R.REGIONS[rid]
            return f"{words}: {note}. The painted places stay, the plants become this region's. Ctrl+Z takes it back"
        return "No region: every layer shows the Dutch plants again, in the same painted places. Ctrl+Z takes it back"

    @classmethod
    def poll(cls, context):
        return context.scene is not None and _mt().current(context.scene) is not None

    def execute(self, context):
        try:
            changed = set_plants_region(context, self.region)
        except S.ScatterError as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        if not changed:
            return {"CANCELLED"}
        self.report({"INFO"}, f"Plants of: {region_words(self.region)}")
        return {"FINISHED"}


class FRESING_OT_plants_region_place(bpy.types.Operator):
    """Picks the region from a place on earth: paste a map link or type coordinates, and every plant layer gets the
    plants that grow there. Nothing is sent over the internet. Ctrl+Z takes it back"""
    bl_idname = "fresing.plants_region_place"
    bl_label = "Plants of a place"
    bl_options = {"REGISTER", "UNDO"}
    fr_form = "window"

    place: StringProperty(name="Place", options={"SKIP_SAVE"},
                          description="A map link, or coordinates such as 24.25 N 120.52 E")

    @classmethod
    def poll(cls, context):
        return context.scene is not None and _mt().current(context.scene) is not None

    def invoke(self, context, event):
        return form_window.open(self, context, width=420, title="Plants of a place", confirm="Use its plants")

    def draw(self, context):
        col = self.layout.column()
        col.prop(self, "place", text="")
        row = col.row()
        row.active = False
        row.label(text="A map link, or coordinates such as 24.25 N 120.52 E")

    def execute(self, context):
        got = geo.read_place(self.place)
        if got.status != "ok":
            self.report({"WARNING"}, got.message)
            return {"CANCELLED"}
        try:
            place = region_from_place(context, got.lat, got.lon)
        except (S.ScatterError, R.RegionError) as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        self.report({"INFO"}, f"Plants of {geo.in_words(got.lat, got.lon)}: {place.words}")
        return {"FINISHED"}


class FRESING_OT_plants_region_list(bpy.types.Operator):
    """The regions of the world, each with a small picture of its plants: click one and every plant layer gets its
    plants"""
    bl_idname = "fresing.plants_region_list"
    bl_label = "Region"
    fr_form = "popup"            # a list to pick from: one click, as a search list

    @classmethod
    def poll(cls, context):
        return context.scene is not None and _mt().current(context.scene) is not None

    def invoke(self, context, event):
        return context.window_manager.invoke_popup(self, width=520)

    def draw(self, context):
        now = maker_scatter.region(context.scene)
        ids = ("", *R.REGIONS)
        half = (len(ids) + 1) // 2
        split = self.layout.split(factor=0.5)
        for part in (ids[:half], ids[half:]):
            col = split.column(align=True)
            for rid in part:
                line = col.row(align=True)
                icon = region_picture(rid)
                if icon:
                    line.template_icon(icon_value=icon, scale=2.0)
                else:
                    line.label(text="", icon="BLANK1")
                button = line.column(align=True)
                button.scale_y = 2.0 if icon else 1.0
                button.operator("fresing.plants_region", text=region_words(rid), depress=rid == now).region = rid

    def execute(self, context):
        return {"FINISHED"}


class FRESING_MT_plants_add(bpy.types.Menu):
    """The plants step's Add ▾: the six kinds and a prop from the picker"""
    bl_idname = "FRESING_MT_plants_add"
    bl_label = "Add plant layer"

    def draw(self, context):
        col = self.layout.column()
        for k in S.KINDS.values():
            col.operator("fresing.plants_add", text=k.words, icon="DOT").kind = k.id
        col.separator()
        col.operator("fresing.plants_add_prop", icon="VIEWZOOM")


CLASSES = (FRESING_OT_plants_add, FRESING_OT_plants_add_prop, FRESING_OT_plants_remove, FRESING_OT_plants_pick,
           FRESING_OT_plants_shuffle, FRESING_OT_plants_view, FRESING_OT_plants_brush, FRESING_MT_plants_add,
           FRESING_OT_plants_region, FRESING_OT_plants_region_place, FRESING_OT_plants_region_list)
