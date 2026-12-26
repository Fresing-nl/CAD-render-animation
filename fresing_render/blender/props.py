"""Settings stored in the .blend file (scene.fresing).

A new setting does not go in here (task 0880b): the feature's own module says ``SCENE_PROPS`` / ``MAKER_PROPS`` /
``JOINT_PROPS`` / ``STEP_PROPS = {…}`` and it is found by name – ``module_props.py`` says how."""

from __future__ import annotations

import contextlib
import importlib
import math

import bpy
from bpy.props import (BoolProperty, CollectionProperty, EnumProperty, FloatProperty, FloatVectorProperty,
                       IntProperty, PointerProperty, StringProperty)

from ..core import materials_lib, places, presets
from ..core.ocean_floor import FLOORS as _FLOORS_SEA
from ..core import rules as R
from ..core import showroom as _showroom
from ..core import studio
from ..core import surroundings as env
from ..core import underwater as _underwater  # task 0841: the looks under water
from ..core import vessel_motion as vessel_core
from ..core import weather as weather_core
from ..core import camera_moves as _cam_moves  # task 0854b
from ..core import place as _place_core
from ..core import view_render as _vr  # task 0467
from . import steps  # task 0585g: the step kinds (no bpy, no props at their import)

# Blender keeps only references to enum item strings: the list lives in a module global
BACKGROUND_ITEMS = env.enum_items()


# ---------------------------------------------------------------------------
# enum item builders
# ---------------------------------------------------------------------------

def _row_shows(key: str, attr: str, default: int = 0) -> dict:
    """Task 0476b: a list's row index as a get / set property – a click on another row shows its parts in the view
    (``part_rows.clicked``). Never ``update=``: Blender works the whole scene out again after any set of a property
    with an update, even an empty one (0.15 s at 25k parts, task 0498). The value is kept where Blender kept it
    before (the ID property of the same name), so saved projects read the same."""
    def get(self):
        return int(self.get(attr, default))

    def set(self, value):
        old = int(self.get(attr, default))
        self[attr] = int(value)
        if old != int(value):
            from . import part_rows
            part_rows.clicked(key, self)
    return {"get": get, "set": set}


def _redraw_views(self, context):
    """Task 0514: a choice that changes what the 3D view draws (the finishing over the camera view)."""
    for win in getattr(getattr(context, "window_manager", None), "windows", ()):
        for area in win.screen.areas:
            if area.type == "VIEW_3D":
                area.tag_redraw()


def _material_items(self, context):
    items = []
    for cat, mats in materials_lib.items_by_category():
        items.append(("", cat, ""))
        for key, label in mats:
            # the 4th value is what Blender stores in the file: a fixed number per material
            items.append((key, label, materials_lib.MATERIALS[key]["category"], materials_lib.UIDS[key]))
    return items


_MATERIAL_ITEMS_CACHE = None


def material_items(self, context):
    global _MATERIAL_ITEMS_CACHE
    if _MATERIAL_ITEMS_CACHE is None:
        _MATERIAL_ITEMS_CACHE = _material_items(self, context)
    return _MATERIAL_ITEMS_CACHE


# what each choice of a sorting rule means (shown in the drop-down lists of Sorting rules)
FIELD_HELP = {
    "name": "The part's name as in the CAD tree, for example 'BRACKET 40x40'",
    "path": "The names of every subassembly above the part, then the part's own name",
    "assembly": "The name of the subassembly the part sits in",
    "color": "The part's colour in the STEP file, as a hex code such as #F9A800",
    "is_standard": "'yes' for a bolt, nut, washer or pin the app recognised by its name (DIN/ISO number "
                   "or a word such as BOLT)",
    "family": "The kind of fastener: screw, nut, washer, pin or other",
    "kind": "The fastener type as a code: hex_bolt, socket_cap, hex_nut, washer…",
    "finish": "The fastener finish read from its name: galvanized, stainless, black, zinc…",
    "standard": "The DIN or ISO number of a fastener, for example ISO 4017",
    "size": "The thread size of a fastener, for example M12",
    "property_class": "The strength class of a fastener, for example 8.8 or 12.9",
    "part_type": "The part type the part-type library found in the name: profile, bearing, hose…",
    "cad_material": "The material or appearance name in the STEP file (Fusion writes it)",
}
OP_HELP = {
    "contains": "The text appears anywhere in it",
    "equals": "It is exactly this text (capitals do not matter)",
    "starts": "It starts with this text",
    "ends": "It ends with this text",
    "glob": "It fits a pattern: * is any text, ? is one character, for example M6*20",
    "regex": "It fits a regular expression (for experts)",
    "any": "It has any value at all, for example every part with a CAD colour",
    "none": "It is empty, for example every part without a CAD colour",
}
FIELD_ITEMS = [(k, v, FIELD_HELP.get(k, "")) for k, v in R.FIELDS.items()]
OP_ITEMS = [(k, v, OP_HELP.get(k, "")) for k, v in R.OPS.items()]
FORMAT_ITEMS = [(k, v["label"], "", presets.FORMAT_NUMBERS.index(k)) for k, v in presets.FORMATS.items()]
RES_ITEMS = [(k, v["label"], "") for k, v in presets.RESOLUTIONS.items() if not v.get("video_only")]


# ---------------------------------------------------------------------------
# update callbacks
# ---------------------------------------------------------------------------

_HELD: list = []        # task 0366: inside ``held_looks``: {scene name: {group name: its material}} to give the parts


@contextlib.contextmanager
def held_looks():
    """Group looks changed inside this reach the parts in ONE walk over the parts at the end (task 0366): sorting
    makes every new group's material and colour, and each change walked all parts – 38 groups x 2 x 12,000 parts on
    the study's Big machine, 2.3 s. Nested: the outermost one walks."""
    _HELD.append({})
    try:
        yield
    finally:
        held = _HELD.pop()
        if _HELD:                                # an outer one walks
            for name, mats in held.items():
                _HELD[-1].setdefault(name, {}).update(mats)
        else:
            for name, mats in held.items():
                scene = bpy.data.scenes.get(name)
                if scene is not None:
                    _looks_to_parts(scene, mats)


def _looks_to_parts(scene, mats: dict) -> None:
    """Every part of a group in ``mats`` gets its group's material; the milled workpiece's cut faces follow."""
    from . import build, materials               # task 0117: to and from "From file" the parts change material
    for ob in build.iter_parts(scene):           # task 0719: one cheap read per part (the group name), assign only a changed group's own
        grp = ob.get(build.PROP_GROUP)
        if grp in mats:
            materials.assign(ob, mats[grp])
    from . import machining                      # the milled workpiece's cut faces follow its look (task 0051)
    try:
        machining.cut_look_changed(scene)
    except Exception as exc:
        print("Fresing Render: cut faces' look not updated:", exc)


_NONE = object()


def _group_look_changed(self, context):
    from . import materials
    mat = materials.group_material(self)
    if context is not None and context.scene is not None:
        if _HELD:                                # task 0366: given to the parts once, at the end of held_looks()
            _HELD[-1].setdefault(context.scene.name, {})[self.name] = mat
        else:
            _looks_to_parts(context.scene, {self.name: mat})
    from . import material_picker                # task 0314: the Materials window's large picture follows
    material_picker.adjusted(self)


def _adjust_changed(self, context):
    """Task 0314: an Adjust slider moved – the node's input at once (no rebuild when the material has the node)."""
    from . import look_adjust
    look_adjust.live(self, context)


def _adj(name: str, **kw):
    from ..core import look_adjust as LA
    label, lo, hi, d, tip = LA.SLIDERS[name]
    return FloatProperty(name=label, default=d, min=lo, max=hi, soft_min=lo, soft_max=hi, step=5, precision=2,
                         update=_adjust_changed, description=tip, **kw)


def _group_material_changed(self, context):
    """Task 0274: a group that gets a finish starts with that finish's own settings (size, angle, metal, kind).
    Task 0273: a material picked in the drop-down ends the group's link to a material-picker entry of another base."""
    from ..core import finishes as fin_core
    if self.mat_key:
        from . import material_picker
        material_picker.material_changed(self)
    fid = fin_core.finish_id(self.material)
    if fid and self.get("fin_of") != fid:
        d = fin_core.defaults(self.material)
        self["fin_size"] = d["size"]                     # written as ID properties: no update (one rebuild below)
        self["fin_angle"] = math.radians(d["angle"])
        self["fin_amount"] = d["amount"]
        self["fin_base"] = fin_core.BASES[d["base"]][0] if d["base"] else 0
        self["fin_kind"] = fin_core.KINDS[d["kind"]][0] if d["kind"] else 0
        self["fin_of"] = fid
    _group_look_changed(self, context)


def _fin_size_changed(self, context):
    """The finish's own limits (a knurl 0.3 - 3 mm, a tread plate 10 - 50 mm): the field shows what is used."""
    from ..core import finishes as fin_core
    f = fin_core.get(self.material)
    if f and f.get("size"):
        v = min(max(float(self.fin_size), f["size"][3]), f["size"][4])
        if abs(v - self.fin_size) > 1e-9:
            self["fin_size"] = v
    _group_look_changed(self, context)


_FIN_ITEMS: dict = {}            # Blender keeps only references to enum item strings: the lists live here


def _fin_base_items(self, context):
    from ..core import finishes as fin_core
    f = fin_core.get(getattr(self, "material", "")) or {}
    key = ("base", tuple(f.get("bases") or ()))
    if key not in _FIN_ITEMS:
        _FIN_ITEMS[key] = [(b, fin_core.BASES[b][1], f"The metal under the finish: {fin_core.BASES[b][1].lower()}",
                            fin_core.BASES[b][0]) for b in key[1]] or [("NONE", "–", "This material has no metal choice", 0)]
    return _FIN_ITEMS[key]


def _fin_kind_items(self, context):
    from ..core import finishes as fin_core
    f = fin_core.get(getattr(self, "material", "")) or {}
    key = ("kind", tuple(f.get("kinds") or ()))
    if key not in _FIN_ITEMS:
        _FIN_ITEMS[key] = [(k, fin_core.KINDS[k][1], fin_core.KINDS[k][2], fin_core.KINDS[k][0])
                           for k in key[1]] or [("NONE", "–", "This material has no kinds", 0)]
    return _FIN_ITEMS[key]


def _remember_rename(scene, old: str, new: str) -> None:
    """Rules keep producing the old name; remember that it now means the new one."""
    s = scene.fresing
    found = False
    for a in s.group_aliases:
        if a.target == old:
            a.target = new
            found = True
    if not found:
        a = s.group_aliases.add()
        a.source, a.target = old, new
    for i in reversed(range(len(s.group_aliases))):   # renamed back: no alias needed
        if s.group_aliases[i].source == s.group_aliases[i].target:
            s.group_aliases.remove(i)


def _group_renamed(self, context):
    from . import materials
    old = self.get("_old_name", "")
    if old and old != self.name:
        s = context.scene.fresing
        if any(g.name == self.name and g != self for g in s.groups):   # 0055: no two groups with one name
            taken = self.name
            self.name = old                      # runs this update again; old == name then, nothing to do
            s.last_message = f"A group named '{taken}' already exists - pick another name"
            return
        _remember_rename(context.scene, old, self.name)
        for sch in list(s.schemes) + [sh.own_scheme for sh in s.shots]:   # 0055: schemes and scenes follow
            for look in sch.looks:
                if look.group == old:
                    look.group = self.name
        mat = bpy.data.materials.get(materials.material_name(old))
        if mat is not None:
            mat.name = materials.material_name(self.name)
        for ob in context.scene.objects:
            if ob.get("fr_group") == old:
                ob["fr_group"] = self.name
            if ob.get("fr_group_manual") == old:
                ob["fr_group_manual"] = self.name
        from . import faces
        faces.rename_group(old, self.name)
    self["_old_name"] = self.name


def _one_rebake(fn):
    """A setting of the sea, the vessel or the weather: in the background, the re-bakes of a built animation it causes
    (hoses, cables, riding cameras) run as one pass at its end (task 0192, bug hunt 6 row 10)."""
    def run(self, context):
        from . import rebake
        with rebake.gathered():
            return fn(self, context)
    run.__name__, run.__doc__ = fn.__name__, fn.__doc__
    return run


@_one_rebake
def _sea_water_changed(self, context):
    """Water depth or water level changed: the surroundings, then a cable into the sea lies on the new seabed (0081)."""
    if QUIET_LEVEL[0]:              # task 0851c: the app's own suggestion: the background's pick does both itself
        return
    _world_changed(self, context)
    if context is not None and context.scene is not None and len(context.scene.fresing.cables):
        from . import paths_sea
        paths_sea.water_changed(context.scene)


QUIET_LEVEL = [False]        # task 0851c: a water level written while a background is picked: the sea is made once
KEEP_LOOK = [False]          # a saved scene or an old project's own background is put back: its look stays as it is


@contextlib.contextmanager
def keep_look():
    """Task 0834f: a background the app sets itself (a look put back, a bake, a proposal, a sales picture) is not the
    user's click: it never gives an older project the Real look."""
    keep, KEEP_LOOK[0] = KEEP_LOOK[0], True
    try:
        yield
    finally:
        KEEP_LOOK[0] = keep


@_one_rebake
def _background_changed(self, context):
    """Task 0638: the first background picked in a project gives the outdoor ones their real look. A project saved
    before has none stored: it keeps the plain shapes until a background is picked in it (a new project, a click)."""
    if not KEEP_LOOK[0] and self.background in ("SKY", "HDRI", "DECK", "QUAY") \
            and not self.is_property_set("env_look"):
        live = self.live_update
        self.live_update = False
        try:
            self.env_look = "REAL"
        finally:
            self.live_update = live
    level = self.water_level
    if not KEEP_LOOK[0]:
        from . import draught               # task 0851c: a hull gets a water level suggested on its first sea
        QUIET_LEVEL[0] = True
        try:
            draught.background_picked(self)
        finally:
            QUIET_LEVEL[0] = False
    _world_changed(self, context)
    if self.water_level != level and context is not None and context.scene is not None \
            and len(context.scene.fresing.cables):
        from . import paths_sea
        paths_sea.water_changed(context.scene)     # … and a cable into the sea follows the new level


@_one_rebake
def _world_changed(self, context):
    if self.live_update:
        from . import world
        try:
            world.apply(context.scene, self)
        except Exception as exc:  # never break the UI over a preview update
            print("Fresing Render: background update failed:", exc)


def _under_look_picked(self, context):
    from . import underwater
    underwater.look_picked(self)


def _under_slider_moved(self, context):
    from . import underwater
    underwater.moved(self)


def _under_slider(key: str):
    """One slider of the look under water (task 0841, ``core.underwater.SLIDERS``)."""
    k = next(k for k in _underwater.SLIDERS if k.key == key)
    return FloatProperty(name=k.name, default=k.usual, min=k.lo, max=k.hi, precision=0, step=100, subtype="PERCENTAGE",
                         update=_under_slider_moved,
                         description=f"Only for a camera under water. {k.about}")


def _stand_brand_changed(self, context):
    """Task 0643: the exhibition stand wears the project's own kit: changed colours and logo show on its walls."""
    if self.background == "SHOWROOM" and not self.env_stand_kit:
        _world_changed(self, context)


@_one_rebake
def _sea_cutaway_changed(self, context):
    """The cut-away went on or off. Task 0148: when a part reaches below the seabed (the water level over the machine's
    lowest point is more than the water depth) the ground is cut too: its setting goes on by itself."""
    if self.sea_cutaway and not self.sea_cut_ground and self.water_level > self.sea_depth + 0.05:
        self.sea_cut_ground = True               # (its own update builds the surroundings)
        return
    _world_changed(self, context)


def _operator_shown(self, context):
    from . import tc_person
    tc_person.apply_visible(context.scene)


def _props_shown(self, context):
    from . import surroundings
    surroundings.set_props_visible(context.scene, self.props_visible)


def _props_detail_changed(self, context):
    from . import props_scale
    props_scale.apply_detail(context.scene)


def _person_changed(self, context):
    from . import props_scale
    props_scale.person_changed(self, context)


_HEIGHT_ITEMS = [("1.65", "1.65 m", "A shorter person: 1.65 m", 0), ("1.75", "1.75 m", "An average person: 1.75 m", 1),
                 ("1.85", "1.85 m", "A taller person: 1.85 m", 2)]


from ..core import props_detail as _pd  # noqa: E402  (task 0155: the person's poses and clothes)


from ..core import people as _pp  # noqa: E402  (task 0157: people walk and act)


def _people_changed(self, context):
    from . import people
    people.forget()


def _is_person(self, ob):
    return ob is not None and ob.get("fr_prop") == "PERSON"


def _is_item(self, ob):
    return ob is not None and ob.get("fr_item") in _pp.ITEMS


def _carry_changed(self, context):
    from . import people
    people.forget()
    if context is not None and context.scene is not None and not context.scene.fresing.anim_baked:
        people.rest_state(context.scene)


def _preview_changed(self, context):
    from . import people
    if self.people_preview > 0.0:
        people.preview(context.scene, self.people_preview)
    else:
        people.end_preview(context.scene)


class FRPersonAction(bpy.types.PropertyGroup):
    """One thing a person does (task 0157), in the order of the person's list."""
    kind: EnumProperty(name="Action", default="WALK", update=_people_changed,
                       description="What the person does in this step",
                       items=[(i, n, d, k) for k, (i, n, d) in enumerate(_pp.ACTION_ITEMS)])
    place: EnumProperty(name="Where", default="HERE", update=_people_changed,
                        description="Where the person does it: where it stands, at a point of its path (it walks "
                                    "there first) or at the path's end",
                        items=[(i, n, d, k) for k, (i, n, d) in enumerate(_pp.PLACE_ITEMS)])
    point: IntProperty(name="Point", default=1, min=0, max=999, update=_people_changed,
                       description="The number of the path point (shown next to the point in the view; 0 = where "
                                   "the person started)")
    gait: EnumProperty(name="Gait", default="WALK", update=_people_changed,
                       description="How the person walks there. The step length goes with the speed, so the feet "
                                   "never slide. With something heavy in both hands Walk becomes Carry-walk",
                       items=[(i, n, d, k) for k, (i, n, d) in enumerate(_pp.GAIT_ITEMS)])
    duration: FloatProperty(name="Seconds", default=0.0, min=0.0, soft_max=60.0, unit="TIME_ABSOLUTE",
                            update=_people_changed,
                            description="How long it lasts. 0 = a sensible length for this action")
    other: PointerProperty(name="With", type=bpy.types.Object, poll=_is_person, update=_people_changed,
                           description="The other person: for Greet and Talk both must have the step with each "
                                       "other – whoever is there first waits")
    target_kind: EnumProperty(name="At", default="PART", update=_people_changed,
                              description="What the person turns to, looks at, points at",
                              items=[("PART", "A part", "A part of the model (its middle)", 0),
                                     ("PERSON", "A person", "Another person", 1),
                                     ("POINT", "A point", "A point you click in the view", 2)])
    target_object: PointerProperty(name="Part", type=bpy.types.Object, update=_people_changed,
                                   description="The part to turn to, look at or point at")
    target_point: FloatVectorProperty(name="Point", size=3, subtype="TRANSLATION", unit="LENGTH",
                                      update=_people_changed,
                                      description="The point (click Pick point and click in the view)")
    target_set: BoolProperty(name="Point picked", default=False, update=_people_changed,
                             description="A point has been picked")
    item: PointerProperty(name="Item", type=bpy.types.Object, poll=_is_item, update=_people_changed,
                          description="The item to pick up (it must lie within reach of where the person stands)")
    wait_person: PointerProperty(name="Wait for", type=bpy.types.Object, poll=_is_person, update=_people_changed,
                                 description="Start this step only when that person has finished a step of its own")
    wait_step: IntProperty(name="Their step", default=1, min=1, max=999, update=_people_changed,
                           description="Which step of the other person (its number in that person's list) must be "
                                       "done first")


# ---------------------------------------------------------------------------
# task 0340: a model's import settings – Paint or Material for every colour of its STEP file (on the model root;
# 0342 and 0341 add their choices here)
# ---------------------------------------------------------------------------

IMPORT_CHOICE_ITEMS = [
    ("PAINT", "Paint", "The parts and faces in this colour are painted in it: the CAD colour on a paint look", 0),
    ("MATERIAL", "Material", "The parts in this colour show their CAD material (steel, stainless, aluminium …); the "
                             "colour is not used. Faces in it look like their part's material", 1),
]


class FRImportColour(bpy.types.PropertyGroup):
    """One colour of a model's STEP file and what it means (``name`` = the colour, "#RRGGBB")."""
    choice: EnumProperty(name="Paint or Material", items=IMPORT_CHOICE_ITEMS, default="PAINT",
                         description="Paint: the parts and faces in this colour are painted in it. Material: they show "
                                     "their CAD material and the colour is not used")
    look: StringProperty(name="Look",
                         description="The look picked for this colour when the model was imported (empty: the Paint "
                                     "look of the import, or each part's own material)")


class FRImportSettings(bpy.types.PropertyGroup):
    """How this model was imported (task 0340). ``stored`` is False for a model imported before: it is sorted as
    before until its import settings are set (Update to new revision…, then Continue)."""
    stored: BoolProperty(default=False)
    finish: EnumProperty(
        name="Finish", default="PAINT",
        items=[("PAINT", "Keep CAD paint", "Parts and faces painted in the CAD file come in painted in their colour; "
                                           "bare parts as their material", 0),
               ("MATERIAL", "CAD material only", "Every part comes in as its CAD material, the CAD paint is not used "
                                                 "(parts without a material keep their CAD colour)", 1)],
        description="Keep CAD paint: painted parts and faces come in painted, bare parts as their material. CAD "
                    "material only: every part as its material")
    paint_look: StringProperty(name="Paint look", default="paint_satin",
                               description="The look of the colours that come in as Paint (a library material id)")
    welds: BoolProperty(name="Welds", default=True,
                        description="On: weld beads in the file become welds. Off: they are left out, as welds and as "
                                    "parts")
    rows: CollectionProperty(type=FRImportColour)
    # task 0342: what the import left out or made simple (a model update and Import again take them over)
    min_mm: FloatProperty(name="Leave out parts smaller than", default=0.0, min=0.0, unit="NONE",
                          description="Parts whose largest side is shorter than this many mm were left out at the import "
                                      "(0: every part came in)")
    fasteners: EnumProperty(
        name="Bolts, nuts, washers", default="INCLUDE",
        items=[("INCLUDE", "Include", "Bolts, nuts and washers came in as they are in the CAD file", 0),
               ("SIMPLE", "Simple", "Bolts, nuts and washers came in as a light plain shape", 1),
               ("LEAVE", "Leave out", "Bolts, nuts and washers were left out", 2)],
        description="How the import took bolts, nuts and washers (found by their names)")
    skip: StringProperty(name="Sub-assemblies left out",
                         description="The sub-assemblies unticked at the import (a list of their IDs)")
    floor: BoolProperty(name="On the floor, centred", default=False,
                        description="The model was put on the floor and centred when it was imported")
    # task 0341: the speed options (More options)
    merge: BoolProperty(name="One object per sub-assembly", default=False,
                        description="Each sub-assembly at the chosen level came in as one object (its parts as looks of "
                                    "that object): faster with very large models, but its parts cannot move on their own")
    merge_level: IntProperty(name="Level", default=1, min=1, max=20,
                             description="Which sub-assemblies became one object: 1 = those right under the model, 2 = "
                                         "the ones inside those, …")
    hidden: BoolProperty(name="Leave out parts hidden inside others", default=False,
                         description="Parts no view from outside the model reaches (inside a closed housing, bearing "
                                     "rollers in a bearing) were left out at the import")
    # task 0760: parts of several bodies split into a part per body
    split: BoolProperty(name="Split parts of several bodies into parts of their own", default=False,
                        description="Every part made of several bodies came in as a sub-assembly with a part per body")
    split_names: StringProperty(name="Parts split or made one again by hand",
                                description="Right-click Split into its bodies / One part again: the part names and "
                                            "the choice (a JSON object)")


class FRPersonSettings(bpy.types.PropertyGroup):
    """A person prop's pose, height and clothes (task 0155; on the prop's object, Object.fresing_person)."""
    pose: EnumProperty(name="Pose", default="STANDING", update=_person_changed,
                       description="How the person stands: pick one and the figure takes that pose where it stands",
                       items=[(i, n, d, k) for k, (i, n, d) in enumerate(
                           _pd.POSE_ITEMS)])
    height_choice: EnumProperty(name="Height", default="1.75", update=_person_changed, items=_HEIGHT_ITEMS,
                                description="How tall the person is (top of the head, without a helmet). A known "
                                            "height is what makes the machine's size readable")
    outfit: EnumProperty(name="Clothes", default="WORKSHOP", update=_person_changed,
                         description="What the person wears: workshop overalls, an offshore coverall or office "
                                     "clothes with a high-visibility vest",
                         items=[(i, n, d, k) for k, (i, n, d) in enumerate(
                             _pd.OUTFIT_ITEMS)])
    helmet: BoolProperty(name="Helmet", default=True, update=_person_changed,
                         description="A safety helmet on the person's head. Off: you see the hair")
    gloves: BoolProperty(name="Gloves", default=False, update=_person_changed,
                         description="Work gloves on both hands. Off: bare hands")
    look: IntProperty(name="Look", default=0, min=0, max=3, update=_person_changed,
                      description="A different skin tone and hair (0 to 3), so two people side by side do not look "
                                  "the same")
    # task 0157: people walk and act
    path: PointerProperty(name="Path", type=bpy.types.Object, update=_people_changed,
                          description="The curve the person walks along (its points are numbered in the view)")
    actions: CollectionProperty(type=FRPersonAction)
    actions_index: IntProperty(name="Action row", default=0, **_row_shows("actions", "actions_index"),
        description="Which row of the action list is selected")
    start: FloatProperty(name="Starts after", default=0.0, min=0.0, soft_max=60.0, unit="TIME_ABSOLUTE",
                         update=_people_changed,
                         description="Seconds after the animation starts before the person does its first step")
    carry: PointerProperty(name="Holds", type=bpy.types.Object, poll=_is_item, update=_carry_changed,
                           description="An item the person holds at the start (add one in Items below)")

    @property
    def height(self) -> float:
        return float(self.height_choice)


def _env_view_changed(self, context):
    from . import surroundings
    surroundings._show_in_view(context.scene, self)


def _output_changed(self, context):
    from . import cameras, render
    scene = context.scene
    old_aspect = cameras.aspect_of(scene)
    render.apply_output(scene, self)
    msg = cameras.keep_in_view(scene, old_aspect)      # task 0452: a new shape keeps the model in the picture
    if msg:
        self.last_message = msg


# ---- the active camera's lens and blur, shown in panel 5 (task 0017): read from and written to the
#      camera itself, so every camera keeps its own; nothing extra is stored in the scene

def _active_camera(self):
    cam = self.id_data.camera
    return cam if cam is not None and cam.type == "CAMERA" else None


def _lens_get(self):
    cam = _active_camera(self)
    return float(cam.data.lens) if cam is not None else 50.0


def _lens_set(self, value):
    cam = _active_camera(self)
    if cam is None:
        return
    cam.data.lens = value
    from . import cameras
    cameras.update_blur(cam, self.id_data)


_BLUR_NUMBER = {item[0]: item[3] for item in studio.BLUR_ITEMS}


def _blur_get(self):
    from . import cameras
    return _BLUR_NUMBER[cameras.blur_level(_active_camera(self))]


def _blur_set(self, value):
    cam = _active_camera(self)
    if cam is None:
        return
    from . import cameras
    level = next(k for k, n in _BLUR_NUMBER.items() if n == value)
    cameras.set_blur(cam, self.id_data, level)


# ---------------------------------------------------------------------------
# property groups
# ---------------------------------------------------------------------------

class FRMaterialGroup(bpy.types.PropertyGroup):
    name: StringProperty(name="Name", update=_group_renamed,
                         description="Name of the group. Rename it freely: the rules keep sorting parts into it")
    material: EnumProperty(name="Material", items=material_items, update=_group_material_changed,
                           description="Material of every part (and painted face) in this group. "
                                       "All of them change at once")
    color: StringProperty(name="Colour", update=_group_look_changed,
                          description="Colour of the group: a RAL code (e.g. RAL 5010) or a hex colour (#13447C). "
                                      "The magnifier next to it opens the RAL list")
    wear: FloatProperty(name="Wear", default=0.0, min=0.0, max=1.0, subtype="FACTOR", update=_group_look_changed,
                        description="How used the parts of this group look: 0 = new (clean, for marketing), "
                                    "1 = used. Sharp edges turn lighter or bare metal and corners get a little "
                                    "dirt. Shows in Cycles renders; Fast preview (EEVEE) shows only the dirt")
    # task 0318: rust, only where it is logical (core.materials_lib.rust_kind); stainless, aluminium … show why not
    rust: FloatProperty(name="Rust", default=0.0, min=0.0, max=1.0, subtype="FACTOR", update=_group_look_changed,
                        description="How rusty the parts of this group are: 0 = none, a little = a thin brown film "
                                    "(flash rust), 1 = heavy, flaking rust. Bare steel and cast iron rust in patches "
                                    "that start in corners; painted steel only where Wear took the paint off, with "
                                    "short streaks running down; galvanized steel where the zinc is worn (and white "
                                    "rust on the zinc). Welds on these parts follow it")
    # task 0274: the settings of a finish (knurl, spun, cross-hatch, tread plate, blasted …); a finish shows only
    # the ones it uses, with its own name for Size (Pitch, Feed, Hole size, Grain size …)
    fin_size: FloatProperty(name="Size", default=0.001, min=0.00005, max=0.2, precision=2, step=1,
                            subtype="DISTANCE", unit="LENGTH", update=_fin_size_changed,
                            description="The size of the finish's pattern (its name says which: the pitch of a "
                                        "knurl, the feed of a faced end, the thread of a fabric, the holes of a "
                                        "perforated sheet, the grain of leather …). Smaller is finer; a pattern too "
                                        "fine to see from the camera fades to its average by itself")
    fin_angle: FloatProperty(name="Angle", default=math.radians(30.0), min=0.0, max=math.radians(90.0),
                             subtype="ANGLE", update=_group_look_changed,
                             description="The angle of the finish's pattern: of a diamond knurl's grooves to the "
                                         "part's axis (30° is usual), of a honing cross-hatch (the included angle) "
                                         "or of a moulded grid")
    fin_amount: FloatProperty(name="Strength", default=0.8, min=0.0, max=1.0, subtype="FACTOR",
                              update=_group_look_changed,
                              description="How strongly the finish shows: for spun metal how far its highlight "
                                          "stretches round the centre (0 = a plain shine, 1 = a long radial streak)")
    fin_base: EnumProperty(name="Metal", items=_fin_base_items, update=_group_look_changed,
                           description="The metal the finish is on: its colour and shine")
    fin_kind: EnumProperty(name="Kind", items=_fin_kind_items, update=_group_look_changed,
                           description="Which kind of this finish: the blasting medium, the hole shape, the "
                                       "VDI 3400 class or the cast metal")
    # task 0314: Adjust a look – plain sliders on top of the material (core.look_adjust; the node "FR adjust")
    adj_shine: _adj("shine")
    adj_metal: _adj("metal")
    adj_dirt: _adj("dirt", subtype="FACTOR")
    adj_relief: _adj("relief")
    adj_coat: _adj("coat", subtype="FACTOR")
    count: IntProperty(name="Parts", default=0)
    faces: IntProperty(name="Face sets", default=0,
                       description="Painted faces of parts in this group (faces with a look of their own)")
    # the rules put parts or faces in this group (False: only parts put in by hand). Its look then
    # belongs to the rule set; a group that only holds hand-picked parts belongs to the project
    by_rules: BoolProperty(default=False)
    # task 0273: the material picker's entry the group got ("own:<id>", "preset:<id>", "builtin:<id>"); "" = chosen
    # with the Material drop-down (every older project). Its settings are in the fields above; an own material's
    # whole file is kept in the project (``FRSceneSettings.project_materials``)
    mat_key: StringProperty()


class FRProjectMaterial(bpy.types.PropertyGroup):
    """Task 0273: a material of this project – on its short list (``listed``) and/or used by a group. ``name`` is the
    entry's key (so the collection can be looked up by key); an own material keeps its whole material.json in ``data``
    (the project renders on a PC without its folder); a Blender material its appended copy ``blend_mat``."""
    name: StringProperty()
    title: StringProperty()
    data: StringProperty()
    listed: BoolProperty(default=False)
    blend_mat: StringProperty()


def _renamer(kind: str):
    """Update callback: when a pose / visibility set / scene / animation / scheme is renamed,
    everything that refers to it by name follows."""

    def update(self, context):
        old = self.get("_old_name", "")
        new = self.name
        self["_old_name"] = new
        if not old or old == new or context is None or context.scene is None:
            return
        s = context.scene.fresing
        if kind == "pose":
            for shot in s.shots:
                if shot.pose == old:
                    shot.pose = new
            for a in s.animations:
                for b in a.blocks:
                    if b.pose == old:
                        b.pose = new
        elif kind == "visibility":
            for shot in s.shots:
                if shot.visibility == old:
                    shot.visibility = new
        elif kind == "scheme":
            for shot in s.shots:
                if shot.scheme == old:
                    shot.scheme = new
        elif kind == "shot":
            for a in s.animations:
                if a.start_shot == old:
                    a.start_shot = new
            from . import queue
            for j in s.queue:
                if j.shot == old:
                    j.shot = new
                    queue.relabel(j)
            if s.active_shot == old:
                s.active_shot = new
        elif kind == "animation":
            from . import queue
            for j in s.queue:
                if j.animation == old:
                    j.animation = new
                    queue.relabel(j)         # keeps "Time test" and "(with watermark)" (bug hunt row 17c)
            if s.anim_baked == old:
                s.anim_baked = new
            from . import animation
            animation.rename_edits(context.scene, old, new)   # its own key changes kept for its next Build (task 0387)
            for a in s.animations:                  # G-code steps play another animation at tool changes
                for b in a.blocks:
                    if b.gcode_atc == old:
                        b.gcode_atc = new
        elif kind == "lead":                         # task 0309: Lead motion steps find theirs by its name
            for a in s.animations:
                for b in a.blocks:
                    if b.lead == old:
                        b.lead = new
            from . import lead_motions               # task 0572b: rows that run it follow too
            lead_motions.child_renamed(context.scene, old, new)
            from . import drive                      # task 0846d: takes that moved it on the way
            drive.lead_renamed(context.scene, old, new)
        elif kind == "drive":                        # task 0846c: Drive steps find theirs by its name
            for lay in s.ground_lays:                # task 0870b: … and the cables a driving machine lays
                if lay.mover == old:
                    lay["mover"] = new
            for a in s.animations:
                for b in a.blocks:
                    if b.kind == "DRIVE" and b.drive == old:
                        b.drive = new
        elif kind == "xview":                        # task 0480f: steps, scenes and the turntable name a view
            for a in s.animations:
                for b in a.blocks:
                    if b.xview == old:
                        b.xview = new
                    if b.seq_view == old:
                        b.seq_view = new
            for shot in s.shots:
                if shot.xview == old:
                    shot.xview = new
            if s.turntable_xview == old:
                s.turntable_xview = new

    return update


class FRSchemeLook(bpy.types.PropertyGroup):
    group: StringProperty()
    material: StringProperty()
    color: StringProperty()
    key: StringProperty()                # task 0273: the group's material-picker entry (FRMaterialGroup.mat_key)


class FRScheme(bpy.types.PropertyGroup):
    name: StringProperty(name="Name", default="Scheme", update=_renamer("scheme"),
                         description="Name of the paint scheme, also used in saved scenes. Double-click to rename")
    looks: CollectionProperty(type=FRSchemeLook)
    queue_on: BoolProperty(name="Queue in this scheme", default=True,
                           description="Ticked: the buttons under Every paint scheme (7 Render queue) render in "
                                       "this scheme too. Untick a scheme to leave it out")


class FRRule(bpy.types.PropertyGroup):
    target: StringProperty(name="Group",
                           description="The group the parts go to. {color}, {finish}, {kind}, {part_type} or "
                                       "{cad_material} in the name make one group per value")
    field: EnumProperty(name="If", items=FIELD_ITEMS, default="name",
                        description="What the rule looks at: the part name, its CAD colour, the fastener finish, "
                                    "the part type, the CAD material…")
    op: EnumProperty(name="Test", items=OP_ITEMS, default="contains",
                     description="How it is compared with the value ('contains', 'is', 'starts with'…)")
    value: StringProperty(name="Value",
                          description="The text to look for (capitals do not matter). Not used by "
                                      "'has any value' and 'is empty'")
    enabled: BoolProperty(name="On", default=True,
                          description="Switch the rule on or off. A rule that is off is skipped when sorting")
    note: StringProperty(name="Note", description="Your own note about this rule (not used for sorting)")
    count: IntProperty(name="Matches", default=0)


class FRGroupAlias(bpy.types.PropertyGroup):
    source: StringProperty()     # name the rules produce
    target: StringProperty()     # name the user gave the group


class FRTreeItem(bpy.types.PropertyGroup):
    obj: PointerProperty(type=bpy.types.Object)
    depth: IntProperty()
    parts: IntProperty()                 # parts below an assembly
    parent_index: IntProperty(default=-1)
    is_part: BoolProperty()
    same: IntProperty(default=1)         # identical parts side by side shown as one row ("x 24")
    has_kids: BoolProperty()
    expanded: BoolProperty()
    label: StringProperty()              # name, with ":2" for the second of identical subassemblies


class FRFoundPart(bpy.types.PropertyGroup):
    """One part name found by the Looks search (all placed parts with that name)."""
    part_name: StringProperty()
    count: IntProperty()
    groups: StringProperty()             # the group(s) these parts are in now
    use: BoolProperty(name="Tick", default=True,
                      description="Ticked part names go into the group when you press one of the buttons below")


def _tree_index_changed(self, context):
    from . import tree as tree_mod
    tree_mod.on_index_changed(context or bpy.context)


def _tree_index_get(self):
    return int(self.get("tree_index", 0))


def _tree_index_set(self, value):
    # task 0498: a get/set instead of an update – Blender works the whole scene out again after any scene setting
    # with an update (0.15 s at 25k parts, ~0.7 s at 100k), even when the update does nothing
    self["tree_index"] = int(value)
    _tree_index_changed(self, None)


def _find_changed(self, context):
    from . import finder
    finder.run_search(context.scene)


# ---------------------------------------------------------------------------
# phase 2: joints, poses, visibility, scenes, animation, queue
# ---------------------------------------------------------------------------

_BUSY: set = set()


def _model_object_poll(self, ob):
    from . import build
    return ob.get(build.PROP_KIND) in build.MODEL_KINDS


def _camera_poll(self, ob):
    return ob.type == "CAMERA" and not ob.get("fr_anim_camera") and not ob.get("fr_queue_only")


def _joint_renamed(self, context):
    from . import joints
    old = self.get("_old_name", "")
    new = self.name.strip()
    # animation steps, poses and couplings find a joint by its name: never empty, never twice
    taken = sum(1 for j in context.scene.fresing.joints if j.name == new) > 1
    if old and (not new or taken):
        self["name"] = old
        return
    if new != self.name:
        self["name"] = new
    if old and old != self.name:
        joints.rename(context.scene, self, old)
    self["_old_name"] = self.name


def _joint_limits_changed(self, context):
    from . import joints
    if self.follows and self.hold_at_limits:            # task 0857b: they are part of how it follows
        joints.typed(context.scene, self)
    joints.apply_limits(self, joints._model_size(context.scene))
    from . import loops
    loops.limits_changed(context.scene)                  # task 0857f


def _joint_base_changed(self, context):
    from . import joints
    key = ("base", self.as_pointer())
    if key in _BUSY or self.frame is None:
        return
    _BUSY.add(key)
    try:
        if self.base is not self.frame.parent:
            try:
                joints.set_base(context.scene, self, self.base)
            except RuntimeError as exc:
                context.scene.fresing.last_message = str(exc)
                self.base = self.frame.parent
    finally:
        _BUSY.discard(key)


class FRObjectRef(bpy.types.PropertyGroup):
    obj: PointerProperty(type=bpy.types.Object)


def _joint_follows_changed(self, context):
    """The leader picked in the joint details: check it, then build the coupling."""
    from . import joints
    key = ("follows", self.as_pointer())
    if key in _BUSY:
        return
    _BUSY.add(key)
    try:
        new = self.follows
        old = self.get("_old_follows", "")
        self["follows"] = old                        # set_follows decides; back to the old one if refused
        try:
            joints.set_follows(context.scene, self, new)
            self["_old_follows"] = new
            self["_follow_error"] = ""
        except RuntimeError as exc:
            self["_follow_error"] = str(exc)            # shown in red under the field
    finally:
        _BUSY.discard(key)


def _joint_coupling_changed(self, context):
    from . import joints
    joints.typed(context.scene, self)


def _joint_swing_changed(self, context):
    from . import swing
    swing.changed(self.id_data)                          # task 0803c


def _joint_second_changed(self, context):
    """The second leader picked in the joint details (task 0857b): as ``_joint_follows_changed``."""
    from . import joints
    key = ("follows2", self.as_pointer())
    if key in _BUSY:
        return
    _BUSY.add(key)
    try:
        new = self.follows2
        self["follows2"] = self.get("_old_follows2", "")
        try:
            joints.set_second(context.scene, self, new)
            self["_follow_error"] = ""
        except RuntimeError as exc:
            self["_follow_error"] = str(exc)
    finally:
        _BUSY.discard(key)


def _joint_more_changed(name: str):
    """Update of a tick of the coupling (task 0857b): refused in words when the chain cannot take it."""
    def changed(self, context):
        from . import joints
        key = (name, self.as_pointer())
        if key in _BUSY:
            return
        _BUSY.add(key)
        try:
            on = bool(getattr(self, name))
            self[name] = not on
            try:
                if name == "curve_repeat":
                    joints.set_curve(context.scene, self, joints.curve_points(self), on)
                else:
                    joints.set_hold(context.scene, self, on)
                self["_follow_error"] = ""
            except RuntimeError as exc:
                self["_follow_error"] = str(exc)
        finally:
            _BUSY.discard(key)
    return changed


def _curve_point_changed(self, context):
    from . import joints
    j = context.scene.fresing.joints
    if (own := next((x for x in j if any(p == self for p in x.curve)), None)) is not None:
        joints.typed(context.scene, own)


class FRCurvePoint(bpy.types.PropertyGroup):
    """A point of the curve a joint follows another by (task 0857b), as the user reads it: degrees or mm."""
    x: FloatProperty(name="Leader at", precision=2, step=100, min=-1e7, max=1e7, update=_curve_point_changed,
                     description="Where the joint it follows stands at this point: degrees for one that turns, mm for "
                                 "one that slides")
    y: FloatProperty(name="This joint at", precision=2, step=100, min=-1e7, max=1e7, update=_curve_point_changed,
                     description="Where this joint is then: degrees when it turns, mm when it slides")


def _joint_motor_changed(self, context):
    from . import joints
    key = ("motor", self.as_pointer())
    if key in _BUSY:
        return
    _BUSY.add(key)
    try:
        if self.is_motor and self.kind != "ROTATE":
            self.is_motor = False
        joints.set_motor(context.scene, self, self.is_motor)
    finally:
        _BUSY.discard(key)


def _real_speed_changed(self, context):
    """Task 0856e: how fast the real machine is – the steps that go at real speed get their new length at once."""
    from . import real_speed
    real_speed.speeds_changed(self.id_data)


def _real_speed_of(attr):
    """(get, set) of one of the two: no ``update=``, which would work the whole scene out at every set (task 0498)."""
    def set_(self, value):
        self[attr] = max(0.0, float(value))
        _real_speed_changed(self, bpy.context)
    return (lambda self: float(self.get(attr, 0.0))), set_


_RS_TURN, _RS_SLIDE = _real_speed_of("real_turn"), _real_speed_of("real_slide")


def _print_moves_get(self):
    if self.print_tick:
        return self.print_tick == 1
    from . import print_model
    return print_model.moves_by_itself(self)


def _print_moves_set(self, value):
    self.print_tick = 1 if value else 2


class FRJoint(bpy.types.PropertyGroup):
    name: StringProperty(name="Name", update=_joint_renamed,
                         description="Name of the joint, used in animation steps and couplings. Double-click to "
                                     "rename")
    kind: EnumProperty(name="Type", items=[("ROTATE", "Rotate", "Turns about the axis"),
                                           ("SLIDE", "Slide", "Moves along the axis")], default="ROTATE")
    frame: PointerProperty(type=bpy.types.Object)
    motion: PointerProperty(type=bpy.types.Object)
    base: PointerProperty(type=bpy.types.Object, name="Sits on", poll=_model_object_poll,
                          update=_joint_base_changed,
                          description="The subassembly this joint is mounted on; the joint moves along with it. "
                                      "Pick another one to make it move with that one")
    members: CollectionProperty(type=FRObjectRef)
    use_limits: BoolProperty(name="Limits", default=False, update=_joint_limits_changed,
                             description="Keeps the joint between a lowest and a highest value. Set them in the two "
                                         "fields next to it; Min and Max above jump there")
    rot_min: FloatProperty(name="Min", subtype="ANGLE", default=-math.pi / 2, update=_joint_limits_changed,
                           description="Lowest angle this joint can turn to, in degrees (CAD position = 0°)")
    rot_max: FloatProperty(name="Max", subtype="ANGLE", default=math.pi / 2, update=_joint_limits_changed,
                           description="Highest angle this joint can turn to, in degrees (CAD position = 0°)")
    slide_min: FloatProperty(name="Min", unit="LENGTH", default=0.0, update=_joint_limits_changed,
                             description="Shortest position this joint can slide to (CAD position = 0)")
    slide_max: FloatProperty(name="Max", unit="LENGTH", default=1.0, update=_joint_limits_changed,
                             description="Furthest position this joint can slide to (CAD position = 0)")
    # couplings and motors (task 0012); old projects: '' / 1 / 0 / off = moves by itself, as before
    follows: StringProperty(
        name="Follows", update=_joint_follows_changed,
        description="The joint this one follows: when that joint moves, this one moves with it at the ratio "
                    "below. Pick it from the list")
    couple_ratio: FloatProperty(
        name="Ratio", default=1.0, soft_min=-1000.0, soft_max=1000.0, precision=4, step=10,
        update=_joint_coupling_changed,
        description="How far this joint moves for each turn or mm of the joint it follows (the unit is its "
                    "label). Negative: the other way round, like two gears or two gripper jaws")
    couple_offset_angle: FloatProperty(
        name="Offset", subtype="ANGLE", default=0.0, update=_joint_coupling_changed,
        description="Angle this joint is at when the joint it follows is at 0, in degrees. Usually 0")
    couple_offset_dist: FloatProperty(
        name="Offset", unit="LENGTH", default=0.0, update=_joint_coupling_changed,
        description="Position this joint is at when the joint it follows is at 0. Usually 0")
    # follows by a table (task 0080): '' = by the ratio above; else who wrote the table ("spool:Drum"), the keys are
    # on the motion empty (joints.TABLE)
    couple_table: StringProperty(default="")
    is_motor: BoolProperty(
        name="Motor (turns without end)", default=False, update=_joint_motor_changed,
        description="A motor has no limits and turns as far as you like; its angle is also shown in turns. "
                    "In 6 Animation, the step Run motor turns it at a set speed")
    # task 0203: what the joint does on a crane (Set up a crane); '' = no role
    role: EnumProperty(
        name="Role", default="NONE",
        description="What this joint does on a crane: Hook to here and the lifting plan find the crane's joints by "
                    "it. Set by Set up a crane; pick it by hand for an own crane",
        items=[("NONE", "No role", "Not a crane joint (or not used by the lifting plan)"),
               ("slew", "Slew", "Turns the superstructure about the upright slew axis (+ = anticlockwise from above)"),
               ("luff", "Luff", "Raises and lowers the (main) boom (+ = up)"),
               ("telescope", "Telescope", "Slides a boom section out (+ = out)"),
               ("jib", "Jib", "Turns a jib at the boom's head (+ = up)"),
               ("knuckle", "Knuckle", "Turns the outer boom of a knuckle-boom crane (+ = up)"),
               ("extension", "Extension", "Slides an extension of the outer boom out (+ = out)"),
               ("hoist", "Hoist", "Lets the hook down: the rope paid out below the head sheave (+ = down)"),
               ("swing", "Hook swing", "Keeps the hook block hanging plumb while the boom turns"),
               ("outrigger", "Outrigger", "Slides an outrigger or stabiliser beam out (+ = out)"),
               ("jack", "Jack", "Lowers an outrigger jack or stabiliser leg (+ = down)"),
               ("track", "Track", "A crawler track's wheel"),
               ("travel", "Travel", "Drives the whole crane along the ground"),
               ("tilt", "Tilt (A-frame)", "Tilts an A-frame on its hinges (+ = outboard)"),        # task 0858b
               ("payout", "Winch payout", "What an A-frame's tilt does to its hook: worked out by the app")])
    # task 0803a: the load on this hoist swings, worked out at Build (blender/swing.py); None = as before
    swing: EnumProperty(name="Load swings", default="NONE", update=_joint_swing_changed,
                        description="How much the load on this hook swings when the crane starts, stops or turns. "
                                    "Worked out when you press Build & play", items=[
                            ("NONE", "None", "The load always hangs straight"),
                            ("CALM", "Calm", "A good crane driver: a small swing that soon dies out"),
                            ("LIVELY", "Lively", "A clear swing that goes on for a while")])
    swing_top: FloatProperty(name="Rope hangs from", unit="LENGTH", default=0.0, update=_joint_swing_changed,
                             description="How far above the joint's start the rope comes off its sheave: the point "
                                         "the load swings about")
    # task 0856e: how fast the real machine moves this joint (°/s or m/min, by its type); 0 = not known
    real_turn: FloatProperty(name="Real speed", default=0.0, min=0.0, soft_max=360.0, step=100, precision=2,
                             get=_RS_TURN[0], set=_RS_TURN[1],
                             description="How fast the real machine turns this joint at most. 0: not known. An "
                                         "animation step can then last as long as the machine needs (Lasts: At real "
                                         "speed), and a step says when it is faster than the machine")
    real_slide: FloatProperty(name="Real speed", default=0.0, min=0.0, soft_max=100.0, step=100, precision=2,
                              get=_RS_SLIDE[0], set=_RS_SLIDE[1],
                              description="How fast the real machine slides this joint at most. 0: not known. An "
                                          "animation step can then last as long as the machine needs (Lasts: At real "
                                          "speed), and a step says when it is faster than the machine")
    # task 0857b: a follower by a curve, with a second leader, stopping at its limits (all off = as before)
    curve: CollectionProperty(type=FRCurvePoint)
    curve_index: IntProperty(name="Curve point", default=0, description="Which point of the curve is picked in the list")
    curve_repeat: BoolProperty(
        name="Repeats each turn", default=False, update=_joint_more_changed("curve_repeat"),
        description="The curve starts again at every turn of the joint it follows, forwards and backwards: a cam, a "
                    "Geneva wheel. Behind a joint that slides it starts again each time that one has passed all points. "
                    "Off: beyond the first and last point this joint stays where it is")
    follows2: StringProperty(
        name="Also follows", update=_joint_second_changed,
        description="A second joint that moves this one too: what both give is added up, as in a differential or a "
                    "planetary gear. Pick it from the list; empty = only the joint above")
    ratio2: FloatProperty(
        name="Second ratio", default=1.0, soft_min=-1000.0, soft_max=1000.0, precision=4, step=10,
        update=_joint_coupling_changed,
        description="How far this joint moves for each turn or mm of the second joint (the unit is its label). It is "
                    "added to what the first joint gives. Negative: the other way round")
    hold_at_limits: BoolProperty(
        name="Stops at its limits", default=False, update=_joint_more_changed("hold_at_limits"),
        description="This joint stops at its lowest and highest value while the joint it follows goes on: a telescope "
                    "section at its end, a latch, a stop. Off: it goes past them and the panel warns")
    # task 0871: this joint in the model for 3D printing (blender/print_model.py); 0 = the app picks, 1 = yes, 2 = no
    print_tick: IntProperty(default=0, min=0, max=2)
    print_moves: BoolProperty(name="Moves in the print", get=_print_moves_get, set=_print_moves_set,
                              description="On: this joint works in the printed model, with the joint's limits as its "
                                          "stops. Off: both sides are printed in one, in the pose shown now")
    print_style: EnumProperty(name="How", default="AUTO", items=[
        ("AUTO", "The app picks", "A turntable for what turns far round on an upright axis, a loose pivot for a track set "
                                  "standing on the ground, a slide for a slide, a hinge for the rest", 0),
        ("HINGE", "Hinge", "A tongue between two cheeks with a pin through them; stays where you put it", 1),
        ("LOOSE", "Loose pivot", "A hinge that swings freely and leans a little, so a track set lies flat on uneven "
                                 "ground", 2),
        ("TURNTABLE", "Turntable", "A round seat with a screw through its middle: a crane that slews", 3),
        ("SLIDE", "Slide", "A tongue in a slot, with a stop at each end", 4),
        ("THREAD", "On a thread", "An eye on both sides and a thread between them: a hook", 5)],
        description="How the joint is made in the printed model")


class FRPoseJoint(bpy.types.PropertyGroup):
    joint: StringProperty()
    value: FloatProperty()


class FRPlace(bpy.types.PropertyGroup):
    uid: StringProperty()
    matrix: FloatVectorProperty(size=16)


class FRPose(bpy.types.PropertyGroup):
    name: StringProperty(name="Name", default="Pose", update=_renamer("pose"),
                         description="Name of the pose, used in saved scenes and animations. Double-click to rename")
    joints: CollectionProperty(type=FRPoseJoint)
    places: CollectionProperty(type=FRPlace)
    joints_only: BoolProperty(default=False, description="A model's own pose (a crane of the lifting plan): it moves "
                                                         "only its joints, every hand-moved sub-assembly stays")


# ---- cylinders (task 0013) ----

def _cylinder_renamed(self, context):
    from . import cylinders
    old = self.get("_old_name", "")
    new = self.name.strip()
    # animation steps find a cylinder by its name: never empty, never twice
    taken = sum(1 for c in context.scene.fresing.cylinders if c.name == new) > 1
    if old and (not new or taken):
        self["name"] = old
        return
    if new != self.name:
        self["name"] = new
    if old and old != self.name:
        cylinders.rename(context.scene, self, old)
    self["_old_name"] = self.name


def _cylinder_lengths_changed(self, context):
    from . import cylinders
    msg = cylinders.sync_limits(context.scene, self)
    if msg:
        context.scene.fresing.last_message = msg


def _stroke_get(self):
    from . import cylinders
    try:
        return cylinders.stroke_now(self.id_data, self)
    except Exception:
        return 0.0


def _stroke_set(self, value):
    from . import cylinders
    try:
        cylinders.set_stroke(self.id_data, self, value)
    except RuntimeError as exc:
        self.id_data.fresing.last_message = str(exc)


class FRCylinder(bpy.types.PropertyGroup):
    name: StringProperty(name="Name", update=_cylinder_renamed,
                         description="Name of the cylinder, used in Move cylinder animation steps. Double-click to "
                                     "rename")
    mode: EnumProperty(name="Moves", default="FOLLOW", items=[
        ("FOLLOW", "Follows the arm", "The arm's joint moves it; the barrel turns and the rod slides along"),
        ("DRIVE", "Drives the arm", "You set the stroke; the arm's joint turns to match")])
    frame: PointerProperty(type=bpy.types.Object)
    pin: PointerProperty(type=bpy.types.Object)
    barrel_empty: PointerProperty(type=bpy.types.Object)
    rod_empty: PointerProperty(type=bpy.types.Object)
    barrel: CollectionProperty(type=FRObjectRef)
    rod: CollectionProperty(type=FRObjectRef)
    stages: CollectionProperty(type=FRObjectRef)
    stage_empties: CollectionProperty(type=FRObjectRef)
    closed_length: FloatProperty(
        name="Closed length", unit="LENGTH", default=0.5, min=0.0, update=_cylinder_lengths_changed,
        description="Distance between the two pin centres with the rod fully in (the catalogue's "
                    "installation length). From the model fills it in from the parts")
    full_stroke: FloatProperty(
        name="Full stroke", unit="LENGTH", default=0.2, min=0.0, update=_cylinder_lengths_changed,
        description="How far the rod can come out (the catalogue's stroke). From the model fills it in "
                    "from the parts")
    measured: BoolProperty(default=False)
    stroke: FloatProperty(
        name="Stroke", unit="LENGTH", get=_stroke_get, set=_stroke_set, soft_min=0.0,
        description="How far the rod is out (0 = fully in). Drag it or type a number: the arm moves to "
                    "match, within the cylinder's stroke")
    # task 0857a: ball ends, and a rod of one part between two of them
    ends: EnumProperty(name="Ends", default="PINS", items=[
        ("PINS", "Pins", "It turns about the pin at each end, in one plane"),
        ("BALLS", "Balls", "A ball at each end: it points any way, and does not spin about its own line")])
    one_part: BoolProperty(
        name="Rod of one part", default=False,
        description="A tie rod or stabiliser: one part between two ball ends, with no barrel and no stroke")


# ---- mechanisms (task 0014) ----

def _mechanism_renamed(self, context):
    from . import linkages
    old = self.get("_old_name", "")
    new = self.name.strip()
    taken = sum(1 for m in context.scene.fresing.mechanisms if m.name == new) > 1
    if old and (not new or taken):
        self["name"] = old
        return
    if new != self.name:
        self["name"] = new
    if old and old != self.name:
        linkages.rename(context.scene, self, old)
    self["_old_name"] = self.name


def _height_get(self):
    from . import linkages
    try:
        return linkages.height_now(self.id_data, self)
    except Exception:
        return 0.0


def _height_set(self, value):
    from . import linkages
    try:
        reason = linkages.set_height(self.id_data, self, value)
        if reason:
            self.id_data.fresing.last_message = f"{self.name}: {reason}"
    except RuntimeError as exc:
        self.id_data.fresing.last_message = str(exc)


MECHANISM_KINDS = [
    ("SCISSOR", "Scissor lift", "Arms crossing in pairs (stages) between a base and a platform; rollers run on "
     "the base and under the platform. Driven by its bottom pin, its height or a cylinder"),
    ("FOURBAR", "Four-bar or parallel arm", "Three moving links and four pins: a crank and a rocker on the base, "
     "a coupler between them (also a parallel arm, a toggle clamp)"),
    ("SLIDER", "Slider-crank", "A crank on the base, a rod, and a slider or piston that slides along a guide"),
    ("OTHER", "Other linkage", "Any mechanism in one plane: links joined by pins (found from the holes), sliders "
     "found from their round faces"),
]


class FRMechLink(bpy.types.PropertyGroup):
    name: StringProperty()
    objs: CollectionProperty(type=FRObjectRef)
    empty: PointerProperty(type=bpy.types.Object)


class FRMechanism(bpy.types.PropertyGroup):
    name: StringProperty(name="Name", update=_mechanism_renamed,
                         description="Name of the mechanism, used in Lift height animation steps. Double-click to "
                                     "rename")
    kind: EnumProperty(name="Type", items=MECHANISM_KINDS, default="OTHER")
    frame: PointerProperty(type=bpy.types.Object)
    base: PointerProperty(type=bpy.types.Object)
    links: CollectionProperty(type=FRMechLink)
    joint_motion: PointerProperty(type=bpy.types.Object)
    own_joint: BoolProperty(default=False)
    setup: StringProperty()
    signs: StringProperty()
    status: StringProperty()
    height: FloatProperty(
        name="Height", unit="LENGTH", get=_height_get, set=_height_set,
        description="Height of the platform's pin above the base's fixed pin. Drag it or type a number: "
                    "the arms move to match, within the drive joint's limits")


# ---- closed rings (task 0857f) ----

def _loop_renamed(self, context):
    """A name is taken once: another tie's or a joint's (the ring's sentences name both)."""
    s = context.scene.fresing
    old, new = self.get("_old_name", ""), self.name.strip()
    taken = sum(1 for t in s.loops if t.name == new) > 1 or s.joints.get(new) is not None
    if old and (not new or taken):
        self["name"] = old
        return
    if new != self.name:
        self["name"] = new
    self["_old_name"] = self.name
    from . import loops
    loops.forget()


LOOP_KINDS = [
    ("ROD", "Rod", "A rod with a ball at both ends: its two ends stay the rod's length apart"),
    ("BALL", "Ball", "One point of both parts: a ball in its socket"),
    ("PIN", "Pin", "A pin in a hole: both parts turn about it"),
    ("SLOT", "Slot", "A pin, roller or ball that slides along a flat face of the other part"),
]


class FRLoop(bpy.types.PropertyGroup):
    """One place where two parts of a closed ring stay together (``blender/loops.py``)."""
    name: StringProperty(name="Name", update=_loop_renamed,
                         description="Name of this place where two parts stay together, used in the ring's messages. "
                                     "Double-click to rename")
    kind: EnumProperty(name="Type", items=LOOP_KINDS, default="PIN")
    a: PointerProperty(type=bpy.types.Object)
    b: PointerProperty(type=bpy.types.Object)
    point: FloatVectorProperty(size=3)                      # where, in a's own coordinates (as drawn)
    along: FloatVectorProperty(size=3, default=(0.0, 0.0, 1.0))   # the pin's or the slot face's direction, in b's
    seat: FloatVectorProperty(size=3)                       # where b was clicked, in b's own coordinates
    size: FloatProperty(default=0.0)                        # m: the clicked ball's or pin's radius (0: none)
    rod: StringProperty()                                   # ROD: the rod's name (4 Motion > Cylinders)


class FRUid(bpy.types.PropertyGroup):
    uid: StringProperty()


class FRVisSet(bpy.types.PropertyGroup):
    name: StringProperty(name="Name", default="Visibility", update=_renamer("visibility"),
                         description="Name of the visibility set, also used in saved scenes. Double-click to "
                                     "rename")
    hidden: CollectionProperty(type=FRUid)


def _pose_choices(self, context):
    global _POSE_CHOICES
    _POSE_CHOICES = _choices(context.scene.fresing.poses if context else [], "Pose")
    return _POSE_CHOICES


def _vis_choices(self, context):
    global _VIS_CHOICES
    _VIS_CHOICES = _choices(context.scene.fresing.visibility_sets if context else [], "Visibility")
    return _VIS_CHOICES


def _scheme_choices(self, context):
    global _SCHEME_CHOICES
    _SCHEME_CHOICES = _choices(context.scene.fresing.schemes if context else [], "Paint scheme")
    return _SCHEME_CHOICES


_POSE_CHOICES: list = []
_VIS_CHOICES: list = []
_SCHEME_CHOICES: list = []


def _choices(coll, what: str) -> list:
    # Blender keeps only references to these strings: they live in module globals
    items = [("__current__", "As it is now", f"Save the current {what.lower()} with this scene"),
             ("__keep__", "Leave as it is", f"Switching to this scene does not change the {what.lower()}")]
    items += [(x.name, x.name, "") for x in coll]
    return items


class FRShot(bpy.types.PropertyGroup):
    name: StringProperty(name="Name", default="Scene", update=_renamer("shot"),
                         description="Name of the scene, used in the queue and as an animation's start. "
                                     "Double-click to rename")
    scheme: StringProperty()
    pose: StringProperty()
    visibility: StringProperty()
    camera: PointerProperty(type=bpy.types.Object, poll=_camera_poll,
                            description="The camera this scene renders from. Pick another one to change it")
    own_scheme: PointerProperty(type=FRScheme)
    own_pose: PointerProperty(type=FRPose)
    own_visibility: PointerProperty(type=FRVisSet)
    world: StringProperty()
    output: StringProperty()
    cuts: StringProperty()         # which cuts are on (task 0086); '' = saved before cuts
    # task 0480f: an exploded view shown in this scene, and how far (its places are worked out again when it is used)
    xview: StringProperty(name="Exploded view",
                          description="The exploded view this scene shows (made in Fresing > Exploded views…). Empty: "
                                      "none – the parts stand as the pose has them")
    xview_shown: FloatProperty(name="Shown", subtype="PERCENTAGE", default=100.0, min=0.0, max=100.0, precision=0,
                               description="How far the exploded view is shown in this scene: 0 % = every piece where "
                                           "the CAD file has it, 100 % = the exploded view")


EASE_ITEMS = [("SMOOTH", "Smooth", "Slow start and slow stop (a motor speeds up and slows down: Ramp)"),
              ("LINEAR", "Constant speed", "The same speed from start to end, no slowing down"),
              ("EASE_IN", "Slow start", "Starts slowly, stops at full speed"),
              ("EASE_OUT", "Slow stop", "Starts at full speed, slows down to a stop"),
              ("MACHINE", "Machine", "As a real drive moves: it speeds up evenly, keeps its speed, and slows down "
                                     "evenly (Ramp: how long each takes)")]          # task 0856e

WEATHER_PRESET_ITEMS = [("CUSTOM", "Own settings", "The settings below, as you set them", 0)] + [
    (k, weather_core.PRESETS[k][0], weather_core.PRESETS[k][1] + ". Sets the controls below",
     weather_core.PRESET_NUMBER[k]) for k in weather_core.PRESET_ORDER]
# Change to ▸ (task 0299): the presets only (no "Own settings")
WEATHER_CHANGE_ITEMS = [(k, weather_core.PRESETS[k][0], weather_core.PRESETS[k][1], weather_core.PRESET_NUMBER[k])
                        for k in weather_core.PRESET_ORDER]


def _wx_step_preset(self, context):
    """A Weather & time step's 'To' preset: its values follow (task 0109)."""
    if self.wx_preset == "CUSTOM" or context is None or context.scene is None:
        return
    from . import weather
    weather.step_from_preset(context.scene, self, self.wx_preset)


# Task 0585g: the step kinds live one file each in blender/steps/ (id, explicit number, words, icon and what they do);
# this list is built from them in number order – the same tuples as before. A new kind = a new file with the next free
# number (never a renumber or an insert: tests/data/compat/fields.json freezes them); its settings go at the end of
# FRAnimBlock below.
BLOCK_KINDS = steps.enum_items()


def _seq_timing_changed(self, context):
    """An Assembly sequence step's time per part or overlap changed: its length follows (task 0100)."""
    from . import sequence
    sequence.sync_duration(self)


def _seq_preview_changed(self, context):
    if context is None or context.scene is None:
        return
    from . import sequence
    sequence.preview(context.scene, self, self.seq_preview / 100.0)


def _operator_get(self) -> int:
    """Who changes the tool (task 0156): read from the two stored switches, so projects from before keep their hand."""
    if self.get("gcode_person"):
        return 2
    return 1 if self.get("gcode_hand") else 0


def _operator_set(self, value: int) -> None:
    self.gcode_person = value == 2
    self.gcode_hand = value == 1


def _gcode_step_changed(self, context):
    """A G-code step's file or speed changed: its length follows from the program."""
    if context is None or context.scene is None or self.get("_busy"):
        return
    from . import gcode
    gcode.keep_path(self, "gcode_file", gcode.PROGRAM_ABS)     # '//' next to the project (task 0051)
    gcode.step_changed(context.scene, self)


def _cnc_changed(self, context):
    if context is None or context.scene is None or self.get("_busy"):
        return
    from . import gcode
    gcode.setup_changed(context.scene)


def _rotary_changed(self, context):
    """A, B or C picked (or reversed) again: the last Check is of another set-up (task 0071, bug hunt 0068 row 19c)."""
    if context is None or context.scene is None or self.get("_busy"):
        return
    from . import gcode, rotary
    rotary.LAST_CHECK.clear()
    gcode.setup_changed(context.scene)


def _cnc_table_changed(self, context):
    if context is None or context.scene is None or self.get("_busy"):
        return
    from . import gcode
    gcode.keep_path(self, "tool_table", gcode.TABLE_ABS)       # '//' next to the project (task 0051)
    gcode.setup_changed(context.scene)


def _air_changed(self, context):
    """An air-blast setting changed (task 0039): the chips are worked out again (and the motion read again for a
    nozzle of its own)."""
    if context is None or context.scene is None or self.get("_busy"):
        return
    from . import air
    air.settings_changed(context.scene)


AIR_SOURCE_ITEMS = [("SPINDLE", "Through the spindle", "The air comes out at the tool's tip and blows down along the "
                     "tool; it moves with the tool"),
                    ("NOZZLE", "External nozzle", "A nozzle part of the model (on the head or the frame) blows "
                     "where it points; it moves with the part it is fixed to")]


GCODE_SPEED_ITEMS = [("REAL", "Real time", "As long as the program takes on the machine"),
                     ("FASTER", "Faster", "A number of times faster than the machine"),
                     ("FIT", "Fit into", "The whole program fills a set number of seconds")]


def _xray_style(self, context):
    if context is not None and context.scene is not None:
        from . import fade
        fade.restyle(context.scene)


def _trail_changed(self, context):
    if context is None or context.scene is None or self.get("_busy"):
        return
    from . import trails
    trails.style(context.scene, self)


class FRTrail(bpy.types.PropertyGroup):
    """A line that draws the path of a point of a part (task 0073)."""
    name: StringProperty(name="Name", description="Shown in the list: the part's name unless you type something else")
    enabled: BoolProperty(name="On", default=True, update=_trail_changed,
                          description="Switches this trail line on or off (in the view and in renders)")
    part: PointerProperty(type=bpy.types.Object, name="Part",
                          description="The part whose point the line follows (a hook, a tool, a carriage)")
    part_uid: StringProperty()
    point: EnumProperty(name="Point", default="ORIGIN",
                        description="Which point of the part draws the line",
                        items=[("ORIGIN", "Part's origin", "The part's own origin (its zero point from CAD)"),
                               ("CLICKED", "Clicked point", "A point you click on the part"),
                               ("TIP", "Tool tip", "The tip of the milling bit or CNC tool this part is")])
    local: FloatVectorProperty(size=3, default=(0.0, 0.0, 0.0), subtype="XYZ")
    animation: StringProperty(name="Animation", update=_trail_changed,
                              description="The animation whose Build draws this line. Empty: every animation")
    color: FloatVectorProperty(name="Colour", subtype="COLOR", size=3, min=0.0, max=1.0, default=(1.0, 0.35, 0.05),
                               update=_trail_changed, description="The colour of the line")
    thickness: FloatProperty(name="Thickness", unit="LENGTH", default=0.004, min=0.0002, soft_max=0.05,
                             precision=4, update=_trail_changed,
                             description="How thick the line is drawn")
    grow: BoolProperty(name="Draw as it goes", default=True, update=_trail_changed,
                       description="On: the line grows behind the point as the animation plays. Off: the whole path "
                                   "shows from the first frame")
    in_render: BoolProperty(name="In renders", default=True, update=_trail_changed,
                            description="Also shows the line in pictures and videos. Off: only in the 3D view")
    obj: PointerProperty(type=bpy.types.Object)
    count: IntProperty(default=0)
    seq_owner: StringProperty()          # made by an Assembly sequence step (task 0100): its seq_id


class FRPictureCard(bpy.types.PropertyGroup):
    """A picture shown during an animation (task 0025)."""
    name: StringProperty(name="Name", description="Shown in the list: the picture's file name unless you type "
                                                  "something else")
    enabled: BoolProperty(name="On", default=True,
                          description="Switches this picture on or off in the video")
    path: StringProperty(name="Picture", subtype="FILE_PATH",
                         description="The photo or diagram to show (PNG, JPG, TIF, BMP or WebP). It must be there "
                                     "when the video is made")
    start: FloatProperty(name="Start (s)", default=0.0, min=0.0, soft_max=120.0, step=10, precision=2,
                         description="When the picture appears, in seconds from the start of the animation. To "
                                     "show it between two steps, leave a gap between those steps and start it there")
    duration: FloatProperty(name="Seconds", default=3.0, min=0.2, soft_max=30.0, step=10, precision=1,
                            description="How long the picture stays on screen, fades included")
    mode: EnumProperty(name="Shown", default="FULL",
                       description="Whole picture over the animation, or a small picture in one corner",
                       items=[("FULL", "Full screen", "The picture fills the video (the animation is hidden "
                                                      "behind it)"),
                              ("CORNER", "In a corner", "A small picture in one corner, the animation goes on")])
    corner: EnumProperty(name="Corner", default="BR", description="Which corner the small picture sits in",
                         items=[("TL", "Top left", ""), ("TR", "Top right", ""), ("BL", "Bottom left", ""),
                                ("BR", "Bottom right", "")])
    caption: StringProperty(name="Caption", description="A line of text under the picture (optional)")


class FRCallout(bpy.types.PropertyGroup):
    """A label with a line to a point on a part (task 0025)."""
    text: StringProperty(name="Text", default="Label",
                         description="The words in the label, e.g. Gripper or Max. 25 t. Type \\n for a new line. On a "
                                     "cable that hangs into the sea, {top}, {bottom}, {layback}, {angle}, {depth}, "
                                     "{speed}, {laid} and {hanging} show its numbers at every frame")
    enabled: BoolProperty(name="On", default=True, description="Switches this label on or off in the renders")
    part: PointerProperty(type=bpy.types.Object, name="Part",
                          description="The part the line points at. The point moves with the part")
    local: FloatVectorProperty(size=3, default=(0.0, 0.0, 0.0), subtype="XYZ")
    step: StringProperty(name="Only during step", default="",
                         description="Show this label only while this animation step happens (it fades in and "
                                     "out). Empty: all the time. Stills always show every label that is on")


class FRCamPathPoint(bpy.types.PropertyGroup):
    """One point of a Fly a path camera step (task 0087), in world metres."""
    co: FloatVectorProperty(size=3, default=(0.0, 0.0, 0.0), subtype="XYZ", unit="LENGTH")
    # task 0551d (review 0551, 0528 #2): a curve made from a step that zooms or rolls keeps it – the lens (mm) and the
    # turn about the view (radians) the camera had at this point; the camera blends between the points along the path.
    # Lens 0: not set (the lens of the neighbours, or the camera's own); roll 0: upright, as a point Add this view makes
    lens: FloatProperty(default=0.0, min=0.0)
    roll: FloatProperty(default=0.0, subtype="ANGLE")


def _speed_mmin_get(self):
    """A Run motor step's slide speed in m/min (kept in mm/s)."""
    return float(self.speed_mms) * 0.06


def _speed_mmin_set(self, value):
    self.speed_mms = float(value) / 0.06


# ---- lead motions (task 0309) ----

def _lead_raw_get(attr):
    return lambda self: float(self.get(attr, 0.0))


def _lead_raw_set(attr):
    def setter(self, value):
        self[attr] = float(value)
        _lead_rows_changed(self, None)
    return setter


# ---- task 0697: get / set in place of update= on fields a drag or slider sets (CLAUDE.md §8, task 0498's floor:
# a property with update= makes Blender re-evaluate the whole scene at every set – ~150–250 ms at 25k objects).
# The value is kept under the field's own name (what Blender stored before, so saved projects read the same), the
# old update callback runs from the setter with the window's context.

def _raw_value(attr, default, lo=None, hi=None, after=None, kind=float):
    """A (get, set) pair for a plain stored value; ``after(self, context)`` runs after every set."""
    def get(self):
        v = self.get(attr)
        if v is None:
            return default
        if kind is tuple:
            return tuple(float(x) for x in v)
        return kind(v)

    def set_(self, value):
        if kind is tuple:
            v = [min(max(float(x), lo), hi) if lo is not None else float(x) for x in value]
        elif kind is str:
            v = str(value)
        else:
            v = kind(value)
            if lo is not None:
                v = max(v, lo)
            if hi is not None:
                v = min(v, hi)
        self[attr] = v
        if after is not None:
            after(self, bpy.context)
    return get, set_


def _lead_rows_changed(self, context):
    """A row of a lead motion changed: the model follows at once where its slider stands (live editing)."""
    from . import lead_motions
    lead_motions.row_changed(self)


def _lead_position_changed(self, context):
    from . import lead_motions
    lead_motions.position_changed(self)


def _lead_position_get(self):
    return float(self.get("position", 0.0))


def _lead_position_set(self, value):
    # task 0498: a get/set instead of an update (see ``_tree_index_set``): a slider step at 100k parts 1.0 s -> the joints'
    # own scene update
    self["position"] = min(max(float(value), 0.0), 100.0)
    _lead_position_changed(self, None)


_LR_JOINT = _raw_value("joint", "", after=_lead_rows_changed, kind=str)
_LR_EASING = _raw_value("easing", 0, after=_lead_rows_changed, kind=int)
_LR_START = _raw_value("start", 0.0, 0.0, 100.0, _lead_rows_changed)
_LR_END = _raw_value("end", 100.0, 0.0, 100.0, _lead_rows_changed)
_LR_KIND = _raw_value("kind", 0, after=_lead_rows_changed, kind=int)
_LR_CHILD = _raw_value("child", "", after=_lead_rows_changed, kind=str)
_LR_FROM = _raw_value("child_from", 0.0, 0.0, 100.0, _lead_rows_changed)
_LR_TO = _raw_value("child_to", 100.0, 0.0, 100.0, _lead_rows_changed)


class FRLeadRow(bpy.types.PropertyGroup):
    joint: StringProperty(name="Joint", get=_LR_JOINT[0], set=_LR_JOINT[1],
                          description="The joint this row moves. Joints that follow another joint (couplings, "
                                      "cylinders, mechanisms) move with it and need no row of their own")
    # the joint's values at the window's start and end, in its own units inside the app (rad / m); the panel shows
    # the pair that fits the joint (angle in degrees, or length in mm)
    v0: FloatProperty(default=0.0)
    v1: FloatProperty(default=0.0)
    v0_angle: FloatProperty(name="At 0 %", subtype="ANGLE", get=_lead_raw_get("v0"), set=_lead_raw_set("v0"),
                            description="The joint's angle when the slider is at 0 %, in degrees (0 = CAD position)")
    v1_angle: FloatProperty(name="At 100 %", subtype="ANGLE", get=_lead_raw_get("v1"), set=_lead_raw_set("v1"),
                            description="The joint's angle when the slider is at 100 %, in degrees (0 = CAD position)")
    v0_dist: FloatProperty(name="At 0 %", unit="LENGTH", get=_lead_raw_get("v0"), set=_lead_raw_set("v0"),
                           description="The joint's position when the slider is at 0 % (0 = CAD position)")
    v1_dist: FloatProperty(name="At 100 %", unit="LENGTH", get=_lead_raw_get("v1"), set=_lead_raw_set("v1"),
                           description="The joint's position when the slider is at 100 % (0 = CAD position)")
    start: FloatProperty(name="Starts at", subtype="PERCENTAGE", default=0.0, min=0.0, max=100.0, precision=0,
                         get=_LR_START[0], set=_LR_START[1],
                         description="Where on the slider this joint starts to move, in %. Before it, the joint "
                                     "stands at its 0 % value: so one slider can do things one after another")
    end: FloatProperty(name="Ends at", subtype="PERCENTAGE", default=100.0, min=0.0, max=100.0, precision=0,
                       get=_LR_END[0], set=_LR_END[1],
                       description="Where on the slider this joint has arrived, in %. After it, the joint stands at "
                                   "its 100 % value")
    easing: EnumProperty(name="Motion", items=EASE_ITEMS, default="SMOOTH", get=_LR_EASING[0], set=_LR_EASING[1],
                         description="How this joint starts and stops inside its part of the slider: smooth, "
                                     "constant speed, slow start, slow stop or as a machine")
    stage: IntProperty(name="Stage", default=1, min=1, max=9,
                       description="Which stage this joint moves in (1 first, then 2, 3 …). Set the stages, then "
                                   "Order by stages gives every stage its part of the slider")
    # task 0572b (study 0572, pick 1): a row may run another lead motion instead of one joint. Explicit enum numbers
    # (Blender stores the number): JOINT = 0 is what every older row reads.
    kind: EnumProperty(name="Runs", default="JOINT", get=_LR_KIND[0], set=_LR_KIND[1],
                       items=[("JOINT", "A joint", "This row moves one joint from its value at 0 % to its value at "
                                               "100 %", 0),
                              ("LEAD", "A lead motion", "This row runs another lead motion – all of it, part of it "
                                                        "or backwards – in its part of the slider", 1)],
                       description="What this row runs: one joint, or another lead motion (a bar that plays that "
                                   "lead motion in its part of the slider)")
    child: StringProperty(name="Lead motion", get=_LR_CHILD[0], set=_LR_CHILD[1],
                          description="The lead motion this row runs. Its own slider follows while this one moves")
    child_from: FloatProperty(name="From", subtype="PERCENTAGE", default=0.0, min=0.0, max=100.0, precision=0,
                              get=_LR_FROM[0], set=_LR_FROM[1],
                              description="Where the lead motion this row runs starts, on its own slider, in %. "
                                          "Before this row's part of the slider it stands there")
    child_to: FloatProperty(name="To", subtype="PERCENTAGE", default=100.0, min=0.0, max=100.0, precision=0,
                            get=_LR_TO[0], set=_LR_TO[1],
                            description="Where the lead motion this row runs ends, on its own slider, in %. Lower "
                                        "than From: it runs backwards. After this row's part of the slider it stays "
                                        "there")


def _lead_stop_renamed(self, context):
    """A stop was renamed: Lead motion steps that go to it follow (task 0572b)."""
    from . import lead_motions
    lead_motions.stop_item_renamed(self)


class FRLeadStop(bpy.types.PropertyGroup):
    """A named place on a lead motion's slider (task 0572b, study 0572 pick 6): Stowed 0 %, Transport 40 % …"""

    name: StringProperty(name="Name", default="Stop", update=_lead_stop_renamed,
                         description="The stop's name, as a Lead motion step that goes to it shows it (Stowed, "
                                     "Transport, Working)")
    at: FloatProperty(name="At", subtype="PERCENTAGE", default=0.0, min=0.0, max=100.0, precision=1,
                      description="Where on the slider this stop is, in %")


class FRLeadMotion(bpy.types.PropertyGroup):
    name: StringProperty(name="Name", default="Lead motion", update=_renamer("lead"),
                         description="The name of this lead motion, as the Lead motions menu and animation steps "
                                     "show it (Boom up, Slew, Outriggers). Double-click to rename")
    description: StringProperty(name="Description",
                                description="A short line about what it does: shown as the slider's tooltip and as "
                                            "the caption of Show every function")
    seconds: FloatProperty(name="Seconds", default=4.0, min=0.1, soft_max=60.0, step=10, precision=1,
                           description="How long ▶ takes to play it from 0 to 100 %, and how long the step Add to "
                                       "animation makes")
    position: FloatProperty(name="Position", subtype="PERCENTAGE", default=0.0, min=0.0, max=100.0, precision=0,
                            get=_lead_position_get, set=_lead_position_set,
                            description="Drag to move the whole function: every joint of this lead motion moves "
                                        "together, in its own part of the slider")
    rows: CollectionProperty(type=FRLeadRow)
    rows_index: IntProperty(name="Lead motion row", default=0, **_row_shows("lead_rows", "rows_index"),
                            description="Which row of the lead motion's joint list is selected")
    stops: CollectionProperty(type=FRLeadStop)       # task 0572b: named stops on the slider (pick 6)
    in_menu: BoolProperty(name="Show in the menu", default=True,
                          description="Shows this lead motion in the Lead motions menu on the top bar. Untick it for "
                                      "a lead motion that is only a part of others")
    # task 0610: the multi-crane lift that wrote this lead motion (its ``FRMultiLift.uid``); "" = the user's own
    made_by: StringProperty(default="", description="The multi-crane lift that made this lead motion (its id): Delete "
                                                    "the lift takes it away with it")



def _drive_changed(self, context):
    """Task 0846c: a drive's own number changed – its steps get their new length, a built animation is out of date."""
    from . import drive
    if context is not None and context.scene is not None:
        drive.changed(context.scene, self)


def _drive_speed_get(self):
    from . import drive
    return float(self.get("speed", 1.5)) / drive.unit_of(self)[0]


def _drive_speed_set(self, value):
    from . import drive
    self["speed"] = min(max(float(value) * drive.unit_of(self)[0], 0.01), 100.0)
    _drive_changed(self, bpy.context)


def _drive_dot(what):
    """(get, set) of the picked dot's value; a value the drive refuses is said on the panel and not taken."""
    def get(self):
        from . import drive
        v = drive.value_of(self, what)
        return v / drive.unit_of(self)[0] if what == "speed" else v

    def set_(self, value):
        from . import drive
        drive.SAID[0] = ""
        try:
            drive.set_value(bpy.context.scene, self, what, value * drive.unit_of(self)[0] if what == "speed" else value)
        except ValueError as exc:
            drive.SAID[0] = str(exc)
    return get, set_


_DR_SPEED = _raw_value("speed", 1.5, 0.01, 100.0, _drive_changed)
_DR_RADIUS = _raw_value("radius", 1.0, 0.05, 1000.0, _drive_changed)
_DR_RIDE = _raw_value("ride", 0, after=_drive_changed, kind=int)
_DOT_WAIT, _DOT_SPEED, _DOT_ANGLE = (_drive_dot(w) for w in ("wait", "speed", "angle"))


class FRDriveTake(bpy.types.PropertyGroup):
    """Task 0846d: one take of a drive. The picked one's data lies in the drive itself (``drive.pick_take``)."""
    name: StringProperty(name="Name", default="Take", description="The take's name. Double-click to rename")
    data: StringProperty()                   # as FRDrive.data; "" = this one is picked


def _drive_take_get(self):
    from . import drive
    return drive.take_index(self)


def _drive_take_set(self, value):
    from . import drive
    drive.pick_take(bpy.context.scene, self, int(value))


class FRDrive(bpy.types.PropertyGroup):
    """Task 0846c: a thing and the path it drives along (``blender/drive.py``)."""
    name: StringProperty(name="Name", default="Drive", update=_renamer("drive"),
                         description="The drive's name, as the Drive step shows it. Double-click to rename")
    thing: PointerProperty(type=bpy.types.Object)
    data: StringProperty()                   # the path, its pieces and dots (core/drive.to_data as JSON): the user's work
    speed: FloatProperty(name="Speed", default=1.5, min=0.01, max=100.0, get=_DR_SPEED[0], set=_DR_SPEED[1])     # m/s
    speed_shown: FloatProperty(name="Speed", min=0.0, soft_max=100.0, step=50, precision=1,
                               get=_drive_speed_get, set=_drive_speed_set,
                               description="How fast it drives where the path has no speed dot. It speeds up and brakes by "
                                           "itself, and slows down for bends")
    radius: FloatProperty(name="Bend radius", default=1.0, min=0.05, soft_max=50.0, max=1000.0, step=10, precision=2,
                          get=_DR_RADIUS[0], set=_DR_RADIUS[1],
                          description="The radius of the tightest bend it can drive. Where the path bends tighter it runs "
                                      "wide: the orange line shows where it really goes")
    ride: EnumProperty(name="On the ground", default="LEAN", get=_DR_RIDE[0], set=_DR_RIDE[1],
                       items=[("LEAN", "Leans with it", "It goes up and down with the ground and leans with it", 0),
                              ("UPRIGHT", "Stays upright", "It goes up and down with the ground and stays straight up", 1),
                              ("LEVEL", "Keeps its height", "It stays at the height it stands at now, whatever is under it: "
                                                            "a load that hangs, a thing that flies", 2)],
                       description="How it follows the ground under its path")
    front: FloatVectorProperty(size=3, default=(0.0, 0.0, 0.0))       # its front in its own coordinates (0 = not chosen)
    measured: StringProperty()               # its feet and size (JSON, worked out again: drive.measure)
    home: StringProperty()                   # while an animation is built: its own place before it (JSON, 16 numbers)
    takes: CollectionProperty(type=FRDriveTake)
    take: IntProperty(name="Take", default=0, get=_drive_take_get, set=_drive_take_set,
                      description="Which take counts: it is the path you see, and the one the animation plays")
    dot_wait: FloatProperty(name="Stands here", min=0.0, soft_max=60.0, step=50, precision=1, get=_DOT_WAIT[0],
                            set=_DOT_WAIT[1],
                            description="How long it stands still at the picked point, in seconds. 0 at a point on the way: "
                                        "it stops and goes on at once")
    dot_speed: FloatProperty(name="Speed here", min=0.0, soft_max=100.0, step=50, precision=1, get=_DOT_SPEED[0],
                             set=_DOT_SPEED[1],
                             description="How fast it goes at the picked speed dot. Between two dots the speed changes evenly")
    dot_angle: FloatProperty(name="Turned", soft_min=-180.0, soft_max=180.0, step=500, precision=0, get=_DOT_ANGLE[0],
                             set=_DOT_ANGLE[1],
                             description="How far its nose is turned from the way it goes at the picked dot, in degrees: more "
                                         "than 0 is to the left")


def _soil_changed(self, context):
    """Task 0861b: a choice of the live ground: it is worked out again."""
    from . import soil
    soil.changed(self.id_data)


class FRSoilPart(bpy.types.PropertyGroup):
    """Task 0861b: a part (or sub-assembly) that moves the ground (``blender/soil.py``)."""
    part: PointerProperty(type=bpy.types.Object)
    press: BoolProperty(name="Presses", default=False, update=_soil_changed,
                        description="For wheels, tracks and skids: the soil under it is pressed together. Without it the soil "
                                    "is pushed aside and heaps up, as a share or a bucket does")
    takes_on: BoolProperty(name="Takes soil away", default=False, update=_soil_changed,
                           description="For a dredge head or a suction pipe: the soil in its way is gone instead of "
                                       "heaped up beside it. More soil runs in after it")
    takes: FloatProperty(name="How much", default=100.0, min=0.0, max=100.0, step=500, precision=0, subtype="PERCENTAGE",
                         update=_soil_changed,
                         description="How much of the soil in its way is taken away. The rest heaps up beside it")


class FRSoilSettings(bpy.types.PropertyGroup):
    """Task 0861b: the live ground's choices. The ground itself is never stored: it is worked out again from these."""
    parts: CollectionProperty(type=FRSoilPart)
    parts_index: IntProperty(name="Part that moves the ground", default=0, **_row_shows("soil", "parts_index"),
                             description="Click a part to see its settings below")
    show: BoolProperty(name="Show the live ground", default=True, update=_soil_changed,
                       description="Shows the ground that the ticked parts cut and push, in the view and in renders. Off: the "
                                   "terrain or the floor is as it was, your choices stay")
    kind: EnumProperty(name="Soil", default="DRY", update=_soil_changed,
                       items=[("DRY", "Dry sand", "Runs down to a gentle slope, never stands upright", 0),
                              ("WET", "Wet sand", "Stands upright up to about half a metre, then breaks off", 1),
                              ("CLAY", "Clay", "Stands upright up to about one and a half metres, then breaks off", 2),
                              ("GRAVEL", "Gravel", "Heaps up a little steeper than dry sand", 3),
                              ("MUD", "Mud", "Flows out nearly flat", 4)],
                       description="What the ground is made of: how steep it stands and how it falls")
    place: EnumProperty(name="Where", default="AUTO", update=_soil_changed,
                        items=[("AUTO", "Found by itself", "The terrain of the Surroundings maker when there is one, else the "
                                                           "seabed under the open sea, else a bed under the machine", 0),
                               ("BED", "A bed of its own", "A flat bed of soil under the machine, also where there is a terrain "
                                                           "or a seabed", 1)],
                        description="Which ground the parts dig in")
    level: FloatProperty(name="Height of the ground", default=0.0, subtype="DISTANCE", unit="LENGTH", step=5, precision=3,
                         update=_soil_changed,
                         description="How high the bed of soil lies. It was measured under the machine when you ticked the first "
                                     "part; Under the machine measures it again")
    hard_on: BoolProperty(name="Hard ground below", default=False, update=_soil_changed,
                          description="Below this depth nothing can be dug: rock, or a concrete floor under a layer of sand")
    hard: FloatProperty(name="Depth", default=1.0, min=0.0, soft_max=10.0, max=1000.0, subtype="DISTANCE", unit="LENGTH",
                        step=5, precision=3, update=_soil_changed,
                        description="How thick the soil lies on the hard ground")
    falls: FloatProperty(name="Falls in again", default=0.0, min=0.0, max=100.0, step=500, precision=0, subtype="PERCENTAGE",
                         update=_soil_changed,
                         description="How far a trench fills up again behind the machine, as under water with a current. "
                                     "0 %: it stays open. 100 %: nearly flat again")
    falls_time: FloatProperty(name="Within", default=60.0, min=0.1, soft_max=600.0, max=100000.0, subtype="TIME_ABSOLUTE",
                              unit="TIME_ABSOLUTE", step=100, precision=0, update=_soil_changed,
                              description="How long it takes until the trench has fallen in again")
    detail: EnumProperty(name="Detail", default="AUTO", update=_soil_changed,
                         items=[("AUTO", "Fits the parts", "Fine for a share, coarser for a big bucket", 0),
                                ("FINE", "Fine (2.5 cm)", "For small shares and wheels", 1),
                                ("MEDIUM", "Medium (5 cm)", "Quicker than fine", 2),
                                ("COARSE", "Coarse (10 cm)", "For big machines", 3),
                                ("ROUGH", "Rough (25 cm)", "For ship-sized buckets and long ways", 4)],
                         description="How fine the ground is worked out. Finer takes longer")


def _look_in_changed(self, context):
    """Task 0869b: a choice of the cut through the ground that needs the ground, the parts or the film read again."""
    from . import ground_cut
    ground_cut.changed(self.id_data)


def _look_in_drawn(self, context):
    """Task 0869b: a choice of the cut that only draws it otherwise."""
    from . import ground_cut
    ground_cut.changed(self.id_data, solve_again=False)


def _soil_kinds():
    from ..core import ground_cut as G
    return [(k.id, k.name, k.about, n) for n, k in enumerate(G.KINDS)]


class FRGroundLayer(bpy.types.PropertyGroup):
    """Task 0869b: a layer of the ground, from the surface down (``core/ground_cut.KINDS``)."""
    kind: EnumProperty(name="Kind", items=_soil_kinds(), default="SAND", update=_look_in_drawn,
                       description="What this layer is made of: its colour and grain")
    thick: FloatProperty(name="Thickness", default=1.0, min=0.02, soft_max=10.0, max=1000.0, subtype="DISTANCE", unit="LENGTH",
                         step=5, precision=2, update=_look_in_drawn,
                         description="How thick the layer is. The last one goes on downwards for ever")
    own_colour: BoolProperty(name="Own colour", default=False, update=_look_in_drawn,
                             description="Gives the layer the colour beside it instead of the usual one for its kind")
    colour: FloatVectorProperty(name="Colour", subtype="COLOR", size=3, min=0.0, max=1.0, default=(0.4, 0.285, 0.155),
                                update=_look_in_drawn, description="The layer's own colour, used when Own colour is ticked")


class FRGroundCut(bpy.types.PropertyGroup):
    """Task 0869b: a look into the ground (``blender/ground_cut.py``)."""
    on: BoolProperty(name="Cut the ground open", default=False, update=_look_in_changed,
                     description="Opens the ground beside the machine: you see the layers, the slot and the cable in it. Your "
                                 "choices stay when it is off")
    open: FloatProperty(name="Open", default=100.0, min=0.0, max=100.0, precision=0, subtype="PERCENTAGE", update=_look_in_drawn,
                        description="How far the ground is open now. In a film a step Cut the ground opens and shuts it")
    digger: PointerProperty(type=bpy.types.Object)                     # None: the first part ticked in Live ground
    part: PointerProperty(type=bpy.types.Object)                       # what the opening travels with; None: its machine
    where: EnumProperty(name="Along", default="WAY", update=_look_in_changed,
                        items=[("WAY", "The machine's way", "The cut follows the way the machine goes, also round a bend", 0),
                               ("LINE", "A line", "A straight line between two places you type", 1)],
                        description="Where the ground is cut")
    start: FloatVectorProperty(name="From", size=2, default=(-5.0, 0.0), subtype="XYZ", unit="LENGTH", update=_look_in_changed,
                               description="Where the line starts, seen from above")
    end: FloatVectorProperty(name="To", size=2, default=(5.0, 0.0), subtype="XYZ", unit="LENGTH", update=_look_in_changed,
                             description="Where the line ends, seen from above")
    other_way: BoolProperty(name="The other way round", default=False, update=_look_in_changed,
                            description="For a machine that stands still: its front is on the other side")
    side: EnumProperty(name="Seen from", default="AUTO", update=_look_in_changed,
                       items=[("AUTO", "The camera", "The side the camera is on now", 0),
                              ("LEFT", "Left", "From the left of the way it goes", 1),
                              ("RIGHT", "Right", "From the right of the way it goes", 2)],
                       description="From which side one looks into the ground")
    beside: EnumProperty(name="Cut", default="AUTO", update=_look_in_drawn,
                         items=[("AUTO", "Behind everything", "The face stands behind the digging part and the cables: they are "
                                                              "seen whole", 0),
                                ("TYPED", "At a distance", "The face stands where you say, also right through a part's slot", 1)],
                         description="How far beside the machine the ground is cut")
    beside_at: FloatProperty(name="Behind the middle", default=0.5, soft_min=-5.0, soft_max=10.0, subtype="DISTANCE",
                             unit="LENGTH", step=5, precision=2, update=_look_in_drawn,
                             description="How far behind the middle of the slot the face stands, as you look at it. Below 0: in "
                                         "front of it")
    window: EnumProperty(name="Opening", default="TRAVELS", update=_look_in_drawn,
                         items=[("TRAVELS", "Goes along", "The opening travels with the machine", 0),
                                ("STAYS", "Stays", "The opening stays where the machine digs deepest", 1),
                                ("WHOLE", "The whole way", "Open from one end to the other", 2)],
                         description="Which part of the way is open")
    length: FloatProperty(name="Length", default=12.0, min=0.2, soft_max=100.0, max=5000.0, subtype="DISTANCE", unit="LENGTH",
                          step=50, precision=1, update=_look_in_changed, description="How long the opening is, along the way")
    shift: FloatProperty(name="Ahead", default=0.7, soft_min=-20.0, soft_max=20.0, subtype="DISTANCE", unit="LENGTH", step=20,
                         precision=1, update=_look_in_changed,
                         description="How far the opening goes on ahead of the digging part; the rest of it lies behind. Below 0: "
                                     "it ends before the part. Without a digging part: how far its middle is moved")
    front: EnumProperty(name="In front", default="AUTO", update=_look_in_drawn,
                        items=[("AUTO", "Fits the camera", "A pit as wide as the camera needs to look down to the slot; seen "
                                                           "from low down, or under water, everything in front is taken away", 0),
                               ("PIT", "A pit", "A pit as wide as you say", 1),
                               ("AWAY", "Taken away", "All ground and water in front of the face is taken away", 2)],
                        description="What happens to the ground between the face and you")
    wide: FloatProperty(name="Width", default=4.0, min=0.1, soft_max=50.0, max=1000.0, subtype="DISTANCE", unit="LENGTH", step=20,
                        precision=1, update=_look_in_drawn, description="How wide the pit is, from the face towards you")
    deep_on: BoolProperty(name="Own depth", default=False, update=_look_in_drawn,
                          description="Types how deep the opening goes. Without it: a little deeper than the slot")
    deep: FloatProperty(name="Depth", default=3.0, min=0.1, soft_max=20.0, max=500.0, subtype="DISTANCE", unit="LENGTH", step=10,
                        precision=2, update=_look_in_drawn, description="How deep the opening goes under the ground")
    slot: EnumProperty(name="Slot", default="DUG", update=_look_in_changed,
                       items=[("DUG", "By the digging part", "As deep as the digging part goes in the film, filled again behind "
                                                             "it with mixed soil", 0),
                              ("TYPED", "Typed", "A slot as deep and wide as you say: also without live ground", 1),
                              ("NONE", "None", "Only the layers", 2)],
                       description="The slot that is seen in the face, in another shade than the ground beside it")
    slot_deep: FloatProperty(name="Slot depth", default=1.5, min=0.0, soft_max=10.0, max=200.0, subtype="DISTANCE", unit="LENGTH",
                             step=10, precision=2, update=_look_in_changed, description="How deep the slot goes under the ground")
    slot_wide: FloatProperty(name="Slot width", default=0.4, min=0.02, soft_max=5.0, max=100.0, subtype="DISTANCE", unit="LENGTH",
                             step=5, precision=2, update=_look_in_changed, description="How wide the slot is")
    layers: CollectionProperty(type=FRGroundLayer)                     # empty: core/ground_cut.LAYERS
    layers_index: IntProperty(name="Layer", default=0,
                              description="Click a layer to see its settings below")
    water_on: BoolProperty(name="Groundwater", default=False, update=_look_in_drawn,
                           description="Draws the groundwater's line in the face. Below it the ground is dark and wet")
    water: FloatProperty(name="Groundwater at", default=1.0, min=0.0, soft_max=20.0, max=500.0, subtype="DISTANCE", unit="LENGTH",
                         step=10, precision=2, update=_look_in_drawn, description="How deep under the ground the groundwater stands")
    staff: BoolProperty(name="Depth scale", default=True, update=_look_in_drawn,
                        description="A staff with the depth under the ground, in your units")
    staff_at: FloatProperty(name="Scale at", default=14.0, min=0.0, max=100.0, precision=0, subtype="PERCENTAGE",
                            update=_look_in_drawn, description="Where the scale stands along the opening. 0 %: at its end behind the "
                                                           "machine")
    mark: BoolProperty(name="Depth line", default=True, update=_look_in_drawn,
                       description="One dimension line from the ground down to the cable, or to the slot's bottom. Its number "
                                   "follows the depth while the film runs")
    mark_at: FloatProperty(name="Line at", default=48.0, min=0.0, max=100.0, precision=0, subtype="PERCENTAGE",
                           update=_look_in_drawn, description="Where the depth line stands along the opening. 0 %: at its end behind "
                                                          "the machine")
    mark_part: PointerProperty(type=bpy.types.Object)                  # what the depth line goes down to; None: the slot's bottom
    mark_text: StringProperty(name="Words", default="", update=_look_in_drawn,
                              description="Words in front of the number, for example Cable")
    mark_size: FloatProperty(name="Size of the marks", default=100.0, min=20.0, max=500.0, precision=0, subtype="PERCENTAGE",
                             update=_look_in_drawn, description="How large the scale and the depth line are drawn")


def _anim_block_timing(self, context):
    """Task 0422 (0456 row 4): a step's start, length or motion changed – the built animation is out of date."""
    from . import animation
    animation.timing_changed(getattr(context, "scene", None), self)



_AB_START = _raw_value("start", 0.0, 0.0, None, _anim_block_timing)
_AB_DUR = _raw_value("duration", 2.0, 0.0, None, _anim_block_timing)
_AB_XFROM = _raw_value("xview_from", 0.0, 0.0, 100.0, _anim_block_timing)
_AB_XTO = _raw_value("xview_to", 100.0, 0.0, 100.0, _anim_block_timing)
_AB_GFROM = _raw_value("ground_from", 0.0, 0.0, 100.0, _anim_block_timing)
_AB_GTO = _raw_value("ground_to", 100.0, 0.0, 100.0, _anim_block_timing)


def _screen_step_changed(self, context):
    """Task 0579d: a Screen step's own setting changed – its screen's keys follow at once when its animation is built
    (no Build needed: the screen's keys are its own, nothing else depends on them)."""
    from .steps import screen as screen_step
    screen_step.changed(getattr(context, "scene", None), self)


_SCR_PICK_ITEMS: list = []             # (Blender needs the items of a dynamic enum kept alive)


def _scr_pick_items(self, context):
    from .steps import screen as screen_step
    _SCR_PICK_ITEMS[:] = screen_step.pick_items()
    return _SCR_PICK_ITEMS


def _scr_pick_get(self) -> int:
    from .steps import screen as screen_step
    return screen_step.pick_get(self)


def _scr_pick_set(self, value: int) -> None:
    from .steps import screen as screen_step
    screen_step.pick_set(self, value)


def _path_ease_set(self, start: bool, stop: bool) -> None:
    """Task 0528: a Fly a path step's Slow start / Slow stop ticks are its Motion (``easing``) in two ticks; nothing
    new is stored. A path of the built animation: its camera follows at once (no Build needed)."""
    want = {(True, True): "SMOOTH", (True, False): "EASE_IN", (False, True): "EASE_OUT",
            (False, False): "LINEAR"}[(bool(start), bool(stop))]
    if self.easing == want:
        return
    scene = getattr(bpy.context, "scene", None)
    from . import animation, camera_path
    was = scene is not None and bool(scene.get(animation.STALE))
    self.easing = want
    if scene is not None and self.kind == "CAMERA" and self.camera_mode == "PATH" \
            and camera_path.built_anim(scene, self) is not None and camera_path.rekey(scene) is not None and not was:
        scene.pop(animation.STALE, None)            # (the keys are worked out again: the Build is up to date)


def _slow_start_get(self):
    return self.easing in ("SMOOTH", "EASE_IN", "MACHINE")


def _slow_start_set(self, value):
    _path_ease_set(self, value, _slow_stop_get(self))


def _slow_stop_get(self):
    return self.easing in ("SMOOTH", "EASE_OUT", "MACHINE")


def _slow_stop_set(self, value):
    _path_ease_set(self, _slow_start_get(self), value)


def _path_closed_changed(self, context):
    """Task 0551d: Closed loop ticked or unticked – the line in the view and a built camera follow at once."""
    from . import camera_path
    scene = getattr(context, "scene", None)
    if scene is not None and self.kind == "CAMERA" and self.camera_mode == "PATH":
        camera_path.changed(scene, self)


def _camera_mode_changed(self, context):
    """Task 0528: a step made Fly a path before it has points flies at an even speed (the ticks Slow start / Slow
    stop add the ramps)."""
    if self.camera_mode == "PATH" and not len(self.path_points) and self.easing == "SMOOTH":
        self.easing = "LINEAR"


def _typed_start_get(self):
    return self.start


def _typed_start_set(self, value):
    if self.start_rule != "AT":
        self.start_rule = "AT"
    self.start = value


def _typed_dur_get(self):
    return self.duration


def _ramp_typed_get(self):
    from ..core import real_speed
    dur = float(self.duration)
    return real_speed.ramp_share(float(self.machine_ramp), dur) * dur


def _ramp_typed_set(self, value):
    self.machine_ramp = value


def _typed_dur_set(self, value):
    if self.length_rule != "OWN":
        self.length_rule = "OWN"
    self.duration = value


# ---- the Ready-made move step (task 0854b) ----
# its choices are plain stored values with a getter and a setter: a property with ``update=`` makes Blender work the
# whole scene out again at every set (~150 ms at 25,000 objects), and an option has to key the camera at once

def _mv(attr, default, lo=None, hi=None, kind=int):
    """(get, set) of one choice: a change keys a built film's camera again (``camera_moves.changing``)."""
    get, put = _raw_value(attr, default, lo, hi, kind=kind)

    def set_(self, value):
        if get(self) == value:
            return
        from . import camera_moves
        with camera_moves.changing(self, pace=attr == "mv_pace"):
            put(self, value)
    return get, set_


def _mv_items(key: str) -> list:
    return [(i, label, about + ".", n) for n, (i, label, about, _v) in enumerate(_cam_moves.OPTIONS[key].items)]


def _mv_default(key: str) -> str:
    return _cam_moves.OPTIONS[key].default


def _mv_choice(key: str) -> dict:
    o = _cam_moves.OPTIONS[key]
    get, set_ = _mv("mv_" + key, [i[0] for i in o.items].index(o.default))
    return {"name": o.label, "items": _mv_items(key), "default": o.default, "get": get, "set": set_}


_MV_KIND = _mv("mv_kind", 0)
_MV_TURN = _mv("mv_turn", math.pi, math.radians(5.0), 2 * math.pi, float)
_MV_SIDE = _mv("mv_side", 0.0, -2 * math.pi, 2 * math.pi, float)
_MV_SIDE_ON = _mv("mv_side_on", False, kind=bool)


def _mv_side_shown_get(self):
    from . import camera_moves
    return camera_moves.side_shown(self)


def _mv_side_shown_set(self, value):
    from . import camera_moves
    if abs(camera_moves.side_shown(self) - value) < 1e-6:
        return                                 # (a copied step: the move's own side stays its own)
    with camera_moves.changing(self):
        self.mv_side = value
        self.mv_side_on = True


def _mv_blend_get(self):
    return self.cam_blend


def _mv_blend_set(self, value):
    if abs(self.cam_blend - value) < 1e-9:
        return
    from . import camera_moves
    with camera_moves.changing(self):
        self.cam_blend = value


def _mv_motion_get(self):
    return [i[0] for i in EASE_ITEMS].index(self.easing)


def _mv_motion_set(self, value):
    want = EASE_ITEMS[value][0]
    if self.easing == want:
        return
    from . import animation, camera_moves
    scene = self.id_data
    was = bool(scene.get(animation.STALE))
    with camera_moves.changing(self):
        self.easing = want
    if not was:
        scene.pop(animation.STALE, None)       # (the camera is keyed again: the Build is up to date)


_CAM_ARC = _raw_value("cam_arc", False, kind=bool)


def _cam_arc_set(self, value):
    """Task 0854b: Move to straight or as an arc – a built film's camera follows at once."""
    if _CAM_ARC[0](self) == bool(value):
        return
    _CAM_ARC[1](self, value)
    from . import camera_path, steps
    scene = self.id_data
    if self.enabled and steps.camera_mode(self) == "MOVE" and camera_path.built_anim(scene, self) is not None:
        camera_path.rekey(scene, arc=True)


class FRAnimBlock(bpy.types.PropertyGroup):
    name: StringProperty(name="Label", description="Shown in the list and as a marker on the timeline. Empty: a "
                                                   "name made from the step")
    enabled: BoolProperty(name="On", default=True, update=_anim_block_timing,
                          description="Switches this step on or off. A step that is off is left out of Build & play "
                                      "and the video")
    kind: EnumProperty(name="Type", default="JOINT", items=BLOCK_KINDS)
    # task 0480b: when a step starts and how long it lasts, by a rule (core/step_times.py). The defaults read "At a
    # time" + "Its own time" – what every step made before this task was – so an old project keeps every step where it
    # was; the + button gives a new step "After the one above"
    start_rule: EnumProperty(
        name="Starts", default="AT", update=_anim_block_timing,
        items=[("AFTER", "After above", "After the one above: starts when the step above it ends. When that step gets longer or "
                "moves, this one moves along", 0),
               ("WITH", "With above", "With the one above: starts together with the step above it, so the two play at the same "
                "time (a camera that rides along a lift)", 1),
               ("AT", "At a time", "Starts at the time you type in Start (seconds from the beginning of the video)",
                2),
               ("STATE", "From state before", "Starts when the last step before it that moves the same ends: a camera "
                "after the camera before it, a view after that view – wherever that step stands in the list. When that one "
                "gets longer or moves, this one moves along", 3)],                    # task 0856e
        description="When this step starts: after the step above it, together with it, at a time you type, or when "
                    "the step before it that moves the same ends. "
                    "Steps that are off and steps that last the whole animation are skipped as 'the one above'")
    length_rule: EnumProperty(
        name="Lasts", default="OWN", update=_anim_block_timing,
        items=[("OWN", "Own time", "Its own time: lasts the time you type in Duration", 0),
               ("WHOLE", "To the end", "The whole animation: lasts from its start to the end of the last other step, and follows "
                "when the animation gets longer (a camera that rides along to the end)", 1),
               ("SAME", "As above", "As long as the one above: lasts as long as the step above it, and follows when that step "
                "gets longer or shorter", 2),
               ("REAL", "At real speed", "As long as the real machine needs: the slowest joint sets the time and the others "
                "arrive with it. Each joint's speed is its Real speed in 4 Motion > Joints. Another pose or another speed "
                "changes the length", 3)],                                             # task 0856e
        description="How long this step lasts: the time you type, the whole animation (it follows when the "
                    "animation gets longer), as long as the step above it, or as long as the real machine needs")
    start: FloatProperty(name="Start (s)", default=0.0, min=0.0, soft_max=120.0, step=10, precision=2,
                         get=_AB_START[0], set=_AB_START[1],
                         description="When this step starts, in seconds from the beginning of the video")
    duration: FloatProperty(name="Duration (s)", default=2.0, min=0.0, soft_max=60.0, step=10, precision=2,
                            get=_AB_DUR[0], set=_AB_DUR[1],
                            description="How long this step takes, in seconds")
    easing: EnumProperty(name="Motion", items=EASE_ITEMS, default="SMOOTH", update=_anim_block_timing,
                         description="How the motion starts and stops: smooth (slow start and stop), constant "
                                     "speed, slow start, slow stop, or as a machine (speeds up evenly, keeps its "
                                     "speed, slows down evenly)")
    joint: StringProperty(name="Joint", description="The joint this step moves (made in 4 Motion)")
    pose: StringProperty(name="Pose", description="The saved pose everything moves to (made in 4 Motion)")
    use_from: BoolProperty(name="From where it is", default=True,
                           description="Starts from where the joint is when this step begins. Off: from the value "
                                       "you set in From")
    from_angle: FloatProperty(name="From", subtype="ANGLE", default=0.0,
                              description="The angle the joint starts at, in degrees (0 = CAD position)")
    to_angle: FloatProperty(name="To", subtype="ANGLE", default=math.radians(45),
                            description="The angle the joint moves to, in degrees (0 = CAD position)")
    from_dist: FloatProperty(name="From", unit="LENGTH", default=0.0,
                             description="The position the joint starts at (0 = CAD position)")
    to_dist: FloatProperty(name="To", unit="LENGTH", default=0.5,
                           description="The position the joint moves to (0 = CAD position)")
    camera_mode: EnumProperty(name="Camera", default="MOVE", update=_camera_mode_changed, items=[
        ("CUT", "Cut to", "Switches to a saved camera at once"),
        ("MOVE", "Move to", "Flies smoothly to a saved camera"),
        ("ORBIT", "Orbit", "Turns around the model"),
        ("RIDE", "Ride along", "The camera rides on a part: it keeps its place and view on the part while the part "
                               "moves (on the carriage, the boom tip, a vessel)"),
        ("PATH", "Fly a path", "The camera flies along a smooth path through points, at an even speed. Make the "
                               "path from saved cameras or add points from the view"),
        ("AIM", "Watch part", "Keeps a part in the middle: the camera stays where it is and turns, so a part you "
                              "pick stays in the middle of the picture (a hook, the tool, the carriage)")],
        description="Cut to: switch to a camera at once. Move to: fly smoothly to a camera. Orbit: turn around "
                    "the model. Ride along: ride on a moving part. Fly a path: fly through points. Watch part: "
                    "turn so a part stays in the middle")
    camera: PointerProperty(type=bpy.types.Object, name="Camera", poll=_camera_poll,
                            description="The camera to cut or fly to (cameras are made in 5 Scene & Render)")
    # camera rides along / flies a path / keeps a part in the middle (task 0087)
    ride_camera: PointerProperty(
        type=bpy.types.Object, name="Seat", poll=_camera_poll,
        description="A saved camera that shows where the camera sits on the part and how it looks (place it with "
                    "the model as it stands at the start). Empty: it rides from where the camera is when the step "
                    "starts")
    ride_level: BoolProperty(
        name="Keep level", default=False,
        description="The riding camera stays upright when its part tilts or rolls (on a vessel at sea, a boom that "
                    "lifts): it follows the part's place and its turn seen from above, not its tilt")
    ride_look: EnumProperty(
        name="Look", default="WITH",
        items=[("WITH", "With the part", "Keeps its view on the part: it turns when the part turns"),
               ("PART", "At a part", "Turns so the part you pick below stays in the middle of the picture")],
        description="With the part: the camera keeps its view on the part it rides. At a part: it turns so another "
                    "part (or the same one) stays in the middle of the picture")
    path_look: EnumProperty(
        name="Look", default="AHEAD",
        items=[("AHEAD", "Ahead", "Looks where the path goes, like from a drone"),
               ("MODEL", "At the model", "Looks at the middle of the model all the way"),
               ("PART", "At a part", "Turns so the part you pick below stays in the middle of the picture")],
        description="Where the camera looks while it flies: ahead along the path, at the middle of the model, or "
                    "at a part you pick (it stays in the middle of the picture)")
    aim_uid: StringProperty()
    aim_name: StringProperty(name="Part to keep in the middle")
    cam_blend: FloatProperty(
        name="Blend in (s)", default=1.0, min=0.0, soft_max=10.0, step=10, precision=2,
        description="How long the camera takes to glide from where it was into this step's view, in seconds (0: it "
                    "jumps there at once)")
    path_from_here: BoolProperty(
        name="Start where the camera is", default=True,
        description="The path starts where the camera is when this step begins, so it never jumps. Off: it starts "
                    "at the path's first point (it glides there during Blend in)")
    path_points: CollectionProperty(type=FRCamPathPoint)
    path_obj: PointerProperty(type=bpy.types.Object)
    path_closed: BoolProperty(
        name="Closed loop", default=False, update=_path_closed_changed,
        description="The path runs on from its last point back to the first and closes smoothly, so the camera goes "
                    "round without a jump – an orbit made a curve gets it by itself. Off: the path ends at its last "
                    "point")
    # task 0854d: set by Make it a curve on an arc (no button): off in every path made before, which so stays as it was
    path_round: BoolProperty(
        name="Round ends", default=False,
        description="The path leaves its first point and reaches its last one along the arc of the points there, so an "
                    "orbit made a curve stays round up to its ends")
    # task 0528: the path step's speed as two ticks – they read and set ``easing`` (nothing stored)
    path_slow_start: BoolProperty(
        name="Slow start", get=_slow_start_get, set=_slow_start_set,
        description="The camera speeds up gently at the start of the path (over Ramp). Off: it starts at full speed")
    path_slow_stop: BoolProperty(
        name="Slow stop", get=_slow_stop_get, set=_slow_stop_set,
        description="The camera slows down gently at the end of the path (over Ramp). Off: it stops at full speed")
    orbit_angle: FloatProperty(name="Angle", subtype="ANGLE", default=math.radians(90),
                               description="How far the camera turns around the model, in degrees (360 = once "
                                           "round; negative: the other way)")
    target_uid: StringProperty()
    target_name: StringProperty(name="Subassembly")
    # Run motor (task 0012)
    speed_rpm: FloatProperty(name="Speed (rpm)", default=12.0, soft_min=-3000.0, soft_max=3000.0, precision=2,
                             step=100,
                             description="How fast the motor turns, in turns per minute (rpm). Negative: the other "
                                         "way round")
    speed_mms: FloatProperty(name="Speed (mm/s)", default=100.0, soft_min=-5000.0, soft_max=5000.0, precision=1,
                             step=100,
                             description="How fast the joint slides, in mm per second. Negative: the other way")
    # the same speed in m/min, shown for a cable's joint (task 0078): 10 m/min = 166.7 mm/s
    speed_mmin: FloatProperty(name="Cable speed (m/min)", soft_min=-300.0, soft_max=300.0, precision=2, step=100,
                              get=_speed_mmin_get, set=_speed_mmin_set,
                              description="How fast the cable runs (laying a power cable is slow: a walking pace "
                                          "or less). Negative: the cable is hauled back in")
    # Move cylinder (task 0013)
    cylinder: StringProperty(name="Cylinder", description="The cylinder this step moves (made in 4 Motion > "
                                                          "Cylinders); the arm moves with it")
    from_stroke: FloatProperty(name="From", unit="LENGTH", default=0.0, min=0.0,
                               description="The stroke the rod starts at (0 = fully in)")
    to_stroke: FloatProperty(name="To", unit="LENGTH", default=0.1, min=0.0,
                             description="The stroke the rod moves to (0 = fully in)")
    # Lift height (task 0014)
    mechanism: StringProperty(name="Mechanism", description="The scissor lift this step raises or lowers (made in "
                                                            "4 Motion > Mechanisms)")
    from_height: FloatProperty(name="From", unit="LENGTH", default=0.5,
                               description="The platform's height the step starts at (pin to pin)")
    to_height: FloatProperty(name="To", unit="LENGTH", default=1.0,
                             description="The platform's height the step moves to (pin to pin)")
    ramp: FloatProperty(name="Ramp (s)", default=0.5, min=0.0, soft_max=10.0, step=10, precision=2,
                        description="How long the motor (or the camera flying a path) takes to get up to speed and "
                                    "to stop, in seconds (with Motion set to Smooth, Slow start or Slow stop)")
    # Run G-code program (task 0026)
    gcode_file: StringProperty(
        name="Program", subtype="FILE_PATH", update=_gcode_step_changed, options={"PATH_SUPPORTS_BLEND_RELATIVE"},
        description="The CNC program (.ngc, .nc, .tap, .gcode): the one your CAM writes for the machine. A program "
                    "next to the saved project is found there on another PC too; a copy is also kept in the project")
    gcode_from: IntProperty(
        name="From line", default=0, min=0, update=_gcode_step_changed,
        description="Plays the program from this line on (0 = from the start). The machine starts where the "
                    "program would be at that line")
    gcode_to: IntProperty(
        name="To line", default=0, min=0, update=_gcode_step_changed,
        description="Plays the program up to and including this line (0 = to the end)")
    gcode_speed: EnumProperty(
        name="Speed", items=GCODE_SPEED_ITEMS, default="REAL", update=_gcode_step_changed,
        description="Real time: as long as on the machine. Faster: a number of times faster. Fit into: the whole "
                    "program fills a set number of seconds")
    gcode_factor: FloatProperty(
        name="Times faster", default=10.0, min=0.01, soft_max=1000.0, update=_gcode_step_changed,
        description="How many times faster than the machine the program plays (10 = a 10-minute program takes "
                    "1 minute)")
    gcode_fit: FloatProperty(
        name="Seconds", default=30.0, min=0.1, soft_max=600.0, update=_gcode_step_changed,
        description="How long the whole program takes in the video, in seconds (tool changes included)")
    gcode_rapid: FloatProperty(
        name="Rapids faster", default=1.0, min=1.0, soft_max=20.0, update=_gcode_step_changed,
        description="Rapid moves (G0, the tool moving through the air) play this many times faster again, so the "
                    "video spends its time on the cutting. 1 = at the machine's own rapid speed")
    gcode_tc_time: FloatProperty(
        name="Tool change pause", default=1.0, min=0.0, max=5.0, unit="TIME_ABSOLUTE", update=_gcode_step_changed,
        description="How long the machine pauses at each manual tool change (M6), 0 to 5 seconds; the head's "
                    "travel to the change position comes on top. Short looks best in a video. The new tool shows "
                    "half way (with the hand: when the hand has put it in)")
    gcode_hand: BoolProperty(
        name="Show hand", default=False, update=_gcode_step_changed,
        description="At a manual tool change a gloved hand reaches in, takes the old tool out of the spindle, "
                    "puts the new one in and leaves. It needs 2.8 seconds: a shorter pause grows to that (the "
                    "step's Details say so)")
    gcode_person: BoolProperty(default=False, update=_gcode_step_changed)
    gcode_operator: EnumProperty(
        name="Who changes the tool", get=_operator_get, set=_operator_set,
        items=[("NONE", "Nobody", "The tools swap in the pause without anyone shown"),
               ("HAND", "Hand", "A gloved hand reaches in, takes the old tool out of the spindle, puts the new one "
                                "in and leaves. It needs 2.8 seconds: a shorter pause grows to that"),
               ("PERSON", "Person", "A whole person walks up to the machine before the change, opens the door (if "
                                    "it has one), takes the old tool out, lays it on a tool trolley, puts the new one "
                                    "in, closes the door and walks away after the last change. The pause grows to "
                                    "what the person needs (about 6 seconds, the door on top)")],
        description="Who changes the tool at a manual tool change (M6): nobody shown, a gloved hand, or a whole "
                    "person at the machine. The step's Details say how long each change takes")
    gcode_tc_caption: BoolProperty(
        name="Caption at tool changes", default=False, update=_gcode_step_changed,
        description="Shows a caption such as 'Tool change: T3 Ø50 face mill' at every tool change of a video, in "
                    "the brand kit's caption look (6 Animation > Video finishing)")
    gcode_changer_speed: FloatProperty(
        name="Changer speed", default=1.0, min=0.25, max=4.0, update=_gcode_step_changed,
        description="How fast the tool changer works in the video: 1 = real (its turns and its animation as set "
                    "up), 2 = twice as fast, 0.5 = half as fast. The head's travel follows 'Rapids faster'")
    gcode_atc: StringProperty(
        name="Changer animation", update=_gcode_step_changed,
        description="An animation of the tool changer (arm, cover, the carousel moving in) that plays at every tool "
                    "change (M6); the program waits for it. Make it as an animation of its own with the tool "
                    "changer's joints. The carousel's turn to the right pocket is made by the app. Empty: none")
    gcode_atc_swap: FloatProperty(
        name="Swap at (s)", default=1.0, min=0.0, soft_max=30.0, update=_gcode_step_changed,
        description="When in the changer animation the tools swap, in seconds from its start: up to here it plays "
                    "before the old tool goes into its pocket, the rest after the new one is in the spindle")
    gcode_spindle: EnumProperty(
        name="Spindle", default="SLOW", update=_gcode_step_changed,
        description="How fast the spindle turns in the video. A real 10,000 rpm spindle looks still or turning "
                    "backwards in a video (25 pictures per second), so by default it is slowed down",
        items=[("SLOW", "Looks right (slowed)", "Turns at most 1/7 turn per picture: clearly turning, in the "
                                                "right direction"),
               ("REAL", "Real speed", "The program's S rpm (fast spindles look still or turning backwards)")])
    gcode_path: BoolProperty(
        name="Show toolpath", default=True, update=_gcode_step_changed,
        description="Shows the program's path as a line on the workpiece: cutting moves solid, rapid moves dashed; "
                    "the part already cut changes colour as the program plays")
    gcode_clean: BoolProperty(
        name="Blow the part clean at the end", default=False, update=_gcode_step_changed,
        description="Makes the step longer by 'Time at end': the tool goes up and air blows the chips off the "
                    "workpiece, so the last frames show the clean part. Set the air up in 4 Motion > CNC machine > "
                    "Air blast; works with or without air codes in the program")
    gcode_clean_time: FloatProperty(
        name="Time at end", default=2.0, min=0.5, max=10.0, unit="TIME_ABSOLUTE", update=_gcode_step_changed,
        description="How many seconds the air blows the part clean at the end of the step (0.5 to 10 s). Through "
                    "the spindle the tool goes over the part in that time; then it stays still")
    # Fade out / Fade in (task 0073)
    fade_stop: FloatProperty(name="Stop at", subtype="PERCENTAGE", default=0.0, min=0.0, max=95.0, precision=0,
                             description="How much of the part stays visible at the faded end, in %: 0 = gone "
                                         "(then hidden, it costs nothing), 20 = a faint ghost stays")
    fade_xray: BoolProperty(name="Fade to X-ray", default=False,
                            description="The parts turn see-through with glowing edges (X-ray) instead of vanishing, "
                                        "so the mechanism inside shows and the housing's outline stays")
    fade_color: FloatVectorProperty(name="X-ray colour", subtype="COLOR", size=3, min=0.0, max=1.0,
                                    default=(0.35, 0.65, 1.0),
                                    description="The colour of the X-ray look of this step")
    fade_strength: FloatProperty(name="X-ray strength", default=0.7, min=0.0, max=1.0, subtype="FACTOR",
                                 description="How strongly the X-ray look shows: 0 = almost invisible, 1 = clearly "
                                             "drawn edges and a coloured haze")
    # Assembly sequence (task 0100)
    seq_id: StringProperty()
    seq_mode: EnumProperty(
        name="Way", default="APART",
        items=[("APART", "Take apart", "The parts fly out one after another, to an exploded place"),
               ("TOGETHER", "Put together", "The parts come in one after another and end exactly at their places "
                                            "(the exact reverse of Take apart)")],
        description="Take apart: the parts fly out of the subassembly one after another. Put together: they come in "
                    "from the exploded places and end exactly where they belong")
    seq_order: EnumProperty(
        name="Order", default="OUTSIDE_IN",
        items=[("OUTSIDE_IN", "Outside in", "Fasteners first, then the parts nearest the outside (seen along the way "
                                            "each part leaves)"),
               ("TREE", "Tree order", "In the order of the model tree"),
               ("REVERSE", "Reverse", "The model tree from the bottom up")],
        description="Which part goes first when taken apart (put together plays it backwards). Outside in: bolts, "
                    "nuts and washers first, then the parts nearest the outside")
    seq_direction: EnumProperty(
        name="Direction", default="AXIS",
        items=[("CENTRE", "Away from the centre", "Each part flies straight away from the middle of the "
                                                  "subassembly"),
               ("AXIS", "Along an axis", "Along one axis of the subassembly, all the same way (it turns with the "
                                         "subassembly)"),
               ("UP", "Up", "Straight up")],
        description="Which way the parts fly. Parts that would end in each other's way are stacked one beyond the "
                    "other. A part whose way runs into a part outside the subassembly (a frame round it) takes another "
                    "way that is clear")
    seq_axis: EnumProperty(name="Axis", default="Z",
                           items=[("X", "+X", "Along the subassembly's own X axis"),
                                  ("Y", "+Y", "Along the subassembly's own Y axis"),
                                  ("Z", "+Z", "Along the subassembly's own Z axis"),
                                  ("-X", "-X", "Against the subassembly's own X axis"),
                                  ("-Y", "-Y", "Against the subassembly's own Y axis"),
                                  ("-Z", "-Z", "Against the subassembly's own Z axis")],
                           description="The axis of the subassembly the parts fly along, and which way (its own axes "
                                       "from CAD, also when a joint has turned it)")
    seq_by_size: BoolProperty(
        name="By size", default=True,
        description="On: each part flies far enough to clear the whole subassembly. Off: the distance you set")
    seq_distance: FloatProperty(name="Distance", unit="LENGTH", default=0.2, min=0.0, soft_max=5.0,
                                description="How far each part flies out (parts stacked beyond others go "
                                            "further)")
    seq_part_time: FloatProperty(name="Time per part (s)", default=1.0, min=0.05, soft_max=10.0, step=10,
                                 precision=2, update=_seq_timing_changed,
                                 description="How long each part takes to fly out (or in), in seconds. The step's "
                                             "length follows from this, the overlap and the number of parts")
    seq_overlap: FloatProperty(name="Overlap", subtype="PERCENTAGE", default=50.0, min=0.0, max=90.0, precision=0,
                               update=_seq_timing_changed,
                               description="How much the parts overlap in time: 0 % = one after the other, 50 % = "
                                           "the next starts half way through the one before")
    seq_end: EnumProperty(
        name="At the end", default="STAY",
        items=[("STAY", "Stay", "The parts stay where they flew to (put together: they wait out there)"),
               ("HIDE", "Hide", "Each part disappears when it is out (put together: it appears as it starts to "
                                "come in)"),
               ("FADE", "Fade", "Each part fades away as it flies out (put together: fades in as it comes)")],
        description="What happens to a part once it is out: it stays, it disappears, or it fades away while it "
                    "flies (Put together: the same backwards)")
    seq_trails: BoolProperty(
        name="Trail lines", default=False,
        description="Draws the path of every part as a line (a trail line per part, made at Build; they show in "
                    "6 Animation > Trail lines, where you can change their look)")
    seq_preview: FloatProperty(
        name="Preview", subtype="PERCENTAGE", default=0.0, min=0.0, max=100.0, precision=0,
        update=_seq_preview_changed,
        description="Drag to see the step in the view without building: 0 % = the start, 100 % = the end. Back to "
                    "0 % (or Build & play) puts the parts back. A built animation is taken off when you start: Build & play "
                    "again after")
    seq_count: IntProperty(default=0)
    seq_fasteners: IntProperty(default=0)
    seq_left_out: IntProperty(default=0)
    seq_riders: IntProperty(default=0)
    seq_hidden: IntProperty(default=0)      # parts hidden in 2 Structure, left out (task 0140)
    # Back to CAD (task 0129)
    cad_whole: BoolProperty(
        name="Whole model", default=True,
        description="On: every joint of the model goes back to its CAD value. Off: only the joints and moved parts of "
                    "the subassembly picked below (Use selected)")
    gcode_path_render: BoolProperty(
        name="Toolpath in renders", default=False, update=_gcode_step_changed,
        description="Also shows the toolpath in pictures and videos (for presentations). Off: only in the view")
    gcode_coolant: EnumProperty(
        name="Coolant", default="PROGRAM", update=_gcode_step_changed,
        items=[("PROGRAM", "From the program", "Coolant flows as the program says: the flood code (M8) floods, the "
                                               "mist code (M7) mists, M9 stops both"),
               ("FLOOD", "Flood while cutting", "Flood coolant whenever the spindle turns (for programs without "
                                                "coolant codes)"),
               ("MIST", "Mist while cutting", "Mist whenever the spindle turns (for programs without coolant codes)"),
               ("OFF", "Off", "No coolant in this step, whatever the program says")],
        description="When coolant flows in this step (task 0042). Switch coolant on first in 4 Motion > CNC machine "
                    "> Coolant")

    # ---- Weather & time step (task 0109): the weather at the step's end (it starts from the weather before it) ----
    wx_preset: EnumProperty(
        name="To", items=WEATHER_PRESET_ITEMS, default=0, update=_wx_step_preset,
        description="A ready-made weather to change to. Sets the values below; change any of them afterwards")
    wx_hour: FloatProperty(name="Time", default=12.0, min=0.0, max=24.0, step=25, precision=2,
                           description="The clock time at the end of the step (sun time). Later than the start: the "
                                       "clock runs forward (an earlier time goes on through midnight)")
    wx_clouds: FloatProperty(name="Clouds", default=0.1, min=0.0, max=1.0, subtype="FACTOR",
                             description="Cloud cover at the end of the step: 0 clear, 1 overcast")
    wx_low_clouds: FloatProperty(name="Low clouds", default=0.0, min=0.0, max=1.0, subtype="FACTOR",
                                 description="Low, dark clouds at the end of the step")
    wx_visibility: FloatProperty(name="Visibility", default=40000.0, min=50.0, max=100000.0, soft_max=40000.0,
                                 precision=0,
                                 description="How far you can see at the end of the step: 40 km clear, 2 km mist, "
                                             "below 1 km fog")
    wx_rain: FloatProperty(name="Rain", default=0.0, min=0.0, max=1.0, subtype="FACTOR",
                           description="Falling rain at the end of the step (0 = it stops, 1 = a downpour)")
    wx_wet: FloatProperty(name="Wet", default=0.0, min=0.0, max=1.0, subtype="FACTOR",
                          description="How wet the machine and the deck look at the end of the step")
    wx_snow: FloatProperty(name="Snow", default=0.0, min=0.0, max=1.0, subtype="FACTOR",
                           description="Falling snow at the end of the step")
    wx_snow_cover: FloatProperty(name="Snow layer", default=0.0, min=0.0, max=1.0, subtype="FACTOR",
                                 description="The snow layer at the end of the step (it grows or melts over the step)")
    wx_wind: FloatProperty(name="Wind", default=3.0, min=0.0, max=12.0, precision=1,
                           description="Wind strength (Beaufort) at the end of the step: rain, snow, spray and the "
                                       "white caps follow it (the waves themselves keep the wind of the start)")
    wx_wind_from: FloatProperty(name="Wind from", default=225.0, min=-360.0, max=360.0, precision=0,
                                description="Where the wind comes from at the end of the step (as in Weather & time)")
    # task 0299
    wx_drop_size: FloatProperty(name="Drop size", default=2.0, min=0.5, max=6.0, precision=1,
                                description="Size of the rain drops (mm) at the end of the step")
    wx_lightning: FloatProperty(name="Lightning", default=0.0, min=0.0, max=1.0, subtype="FACTOR",
                                description="How often lightning flashes at the end of the step (0 = none). Flashes "
                                            "come at random while it is above 0, more often the higher it is")
    wx_flash_at: StringProperty(
        name="Flash at", default="",
        description="Lightning flashes at these moments, in seconds from the step's start (e.g. 1.5, 3). Added to the "
                    "random flashes; leave empty for random flashes only")
    wx_mist: FloatProperty(name="Sea mist", default=0.0, min=0.0, max=1.0, subtype="FACTOR",
                           description="Mist lying low on the water or the ground at the end of the step (it rolls "
                                       "in or lifts over the step)")
    wx_hail: FloatProperty(name="Hail", default=0.0, min=0.0, max=1.0, subtype="FACTOR",
                           description="Falling hail at the end of the step: the stones bounce on the deck")
    wx_heat: FloatProperty(name="Heat", default=0.0, min=0.0, max=1.0, subtype="FACTOR",
                           description="Hot air at the end of the step: a bright haze and heat shimmer in the distance")

    # ---- Lead motion step (task 0309) ----
    lead: StringProperty(name="Lead motion", description="The lead motion this step moves (made with the Lead "
                                                         "motions menu on the top bar)")
    lead_use_from: BoolProperty(name="From where it is", default=True,
                                description="Starts from where the joints are when this step begins (after the steps "
                                            "before it): the slider position they fit, and a joint that is off it "
                                            "eases on over the step – nothing jumps. Off: from the % you set in From")
    lead_from: FloatProperty(name="From", subtype="PERCENTAGE", default=0.0, min=0.0, max=100.0, precision=0,
                             description="The slider position the step starts at, in % (0 = start, 100 = end)")
    lead_to: FloatProperty(name="To", subtype="PERCENTAGE", default=100.0, min=0.0, max=100.0, precision=0,
                           description="The slider position the step moves to, in % (0 = start, 100 = end)")
    lead_stop: StringProperty(name="To stop",
                              description="A named stop of the lead motion the step moves to (task 0572b). Empty: "
                                          "the % in To")

    # ---- Vessel at work step (task 0154): what the vessel does at the step's end (it starts from what it did) ----
    vw_mode: EnumProperty(
        name="Vessel", default="AHEAD",
        description="What the vessel does at the end of the step. The propellers, the wake and the thrusters' jets "
                    "change over the step from what it did before",
        items=[("STILL", "Still", "Lies still: the propellers stop, no wake, no jets"),
               ("AHEAD", "Ahead", "Sails ahead at the speed below: the propellers push, a wake and a bow wave"),
               ("DP", "Sideways", "Pushed sideways by its thrusters (DP, holding or shifting its place): tunnel "
                                  "thrusters and azimuths push to one side, white jets beside the hull"),
               ("TURN", "Turning", "Turns on the spot: the bow thrusters push one way, the stern thrusters the other")])
    vw_speed: FloatProperty(name="Speed", default=8.0, min=0.0, max=20.0, precision=1,
                            description="Speed ahead (knots) at the end of the step: the wake, the bow wave and the "
                                        "propellers follow it. A cable-lay vessel lays at walking pace or slower")
    vw_side: EnumProperty(
        name="To", default="STBD",
        description="Sideways: where the vessel is pushed to. Turning: where the bow turns to",
        items=[("PORT", "Port", "To port (left, seen from the stern looking to the bow)"),
               ("STBD", "Starboard", "To starboard (right, seen from the stern looking to the bow)")])
    vw_thrust: FloatProperty(name="Thrust", default=0.6, min=0.0, max=1.0, subtype="FACTOR",
                             description="How hard the thrusters push at the end of the step (1 = full power): "
                                         "the propellers' speed and the size of the jets follow it")

    # ---- Explode to view step + an Assembly sequence that ends in a view (task 0480f) ----
    xview: StringProperty(name="Exploded view", update=_anim_block_timing,
                          description="The exploded view this step plays (made in Fresing > Exploded views…). Its "
                                      "pieces move, nothing else does")
    xview_from: FloatProperty(name="From", subtype="PERCENTAGE", default=0.0, min=0.0, max=100.0, precision=0,
                              get=_AB_XFROM[0], set=_AB_XFROM[1],
                              description="How far the view is shown when the step starts, in %: 0 = every piece where "
                                          "the CAD file has it, 100 = the exploded view")
    xview_to: FloatProperty(name="To", subtype="PERCENTAGE", default=100.0, min=0.0, max=100.0, precision=0,
                            get=_AB_XTO[0], set=_AB_XTO[1],
                            description="How far the view is shown when the step ends, in %: 100 = the exploded view. "
                                        "To below From plays it back together")
    seq_view: StringProperty(name="Ends in", update=_anim_block_timing,
                             description="The parts fly to their places in this exploded view instead of the "
                                         "sequence's own spread; the order and the times stay. Empty: the sequence's "
                                         "own spread (Direction, Distance)")
    # task 0579d: the Screen step (kind SCREEN) – which screen (its key, as FRScreen.key) and what it does from the step's
    # start until the screen's next step
    scr_key: StringProperty(name="Screen", update=_screen_step_changed,
                            description="The screen this step plays, pauses or switches (its key)")
    scr_pick: EnumProperty(name="Screen", items=_scr_pick_items, get=_scr_pick_get, set=_scr_pick_set,
                           description="The screen this step plays, pauses or switches (made in 5 Scene & Render > "
                                       "Screens)")
    scr_do: EnumProperty(
        name="Does", default="PLAY", update=_screen_step_changed,
        items=[("PLAY", "Play from", "Plays its video from the time you type (m:ss into the video)", 0),
               ("PAUSE", "Pause", "Holds the video on the frame it shows", 1),
               ("GO_ON", "Go on", "Plays on from where it was paused, at the speed it had", 2),
               ("PICTURE", "Show a picture", "Shows the screen's still picture", 3),
               ("STANDBY", "Standby", "Shows the calm standby picture", 4),
               ("OFF", "Off", "Dark glass: the screen is off", 5)],
        description="What the screen does from this step on, until its next step")
    scr_at: FloatProperty(name="From", default=0.0, min=0.0, unit="TIME_ABSOLUTE", update=_screen_step_changed,
                          description="Where in the video it starts playing (m:ss)")
    scr_speed: FloatProperty(name="Speed", default=1.0, min=0.25, max=4.0, update=_screen_step_changed,
                             description="How fast the video plays (1 = its own speed)")
    # task 0767 (0757 point 8): the times as the step's box shows them – a time typed while Starts or Lasts follows
    # the step above switches that rule to "At a time" / "Own time" (no click on the rule first); nothing stored
    start_typed: FloatProperty(name="Start (s)", min=0.0, soft_max=120.0, step=10, precision=2,
                               get=_typed_start_get, set=_typed_start_set,
                               description="When this step starts, in seconds from the beginning of the video. Type a "
                                           "time to start it then: Starts changes to At a time by itself")
    duration_typed: FloatProperty(name="Duration (s)", min=0.0, soft_max=60.0, step=10, precision=2,
                                  get=_typed_dur_get, set=_typed_dur_set,
                                  description="How long this step takes, in seconds. Type a time to make it last that "
                                              "long: Lasts changes to Own time by itself")
    drive: StringProperty(name="Drive", update=_anim_block_timing,
                          description="Which drive of 4 Motion > Drive along a path this step plays")
    # task 0856e: Motion "Machine" – one ramp in seconds; 0 = 15 % of the move (a motor and a camera's path keep ``ramp``)
    machine_ramp: FloatProperty(default=0.0, min=0.0, update=_anim_block_timing)
    ramp_typed: FloatProperty(name="Ramp (s)", min=0.0, soft_max=10.0, step=10, precision=2,
                              get=_ramp_typed_get, set=_ramp_typed_set,
                              description="How long it takes to get up to speed, and to stop, in seconds. It starts at "
                                          "15 % of the step and follows the step's length until you type a time; type 0 "
                                          "to go back to that. Never more than half the step")

    # ---- Ready-made move step (task 0854b): the user's choices and nothing else – the way is worked out at every Build
    #      (core/camera_moves.py). The part it goes round is ``aim_uid`` / ``aim_name``, as for the other camera steps.
    mv_kind: EnumProperty(
        name="Move", default="ORBIT", get=_MV_KIND[0], set=_MV_KIND[1],
        items=[(k.id, k.label, k.about + ".", n) for n, k in enumerate(_cam_moves.KINDS.values())],
        description="Which ready-made move the camera makes")
    mv_turn: FloatProperty(name="Turn", subtype="ANGLE", default=math.pi, min=math.radians(5.0), max=2 * math.pi, step=1500,
                           precision=0, get=_MV_TURN[0], set=_MV_TURN[1],
                           description="How far the camera goes round, in degrees (360 = once round)")
    mv_height: EnumProperty(**_mv_choice("height"), description="How high the camera goes round it")
    mv_distance: EnumProperty(**_mv_choice("distance"), description="How much room there is round it in the picture")
    mv_way: EnumProperty(**_mv_choice("way"), description="Which way the camera travels")
    mv_closeness: EnumProperty(**_mv_choice("closeness"), description="How close the camera comes to what it shows")
    mv_rise: EnumProperty(**_mv_choice("rise"), description="How far above the machine the camera goes")
    mv_travel: EnumProperty(**_mv_choice("travel"), description="How far the camera slides, against the width of the "
                                                                 "picture")
    mv_look: EnumProperty(**_mv_choice("look"), description="Where the camera looks while it slides")
    mv_ends: EnumProperty(**_mv_choice("ends"), description="Which side of the machine the camera shows at its low end")
    mv_pace: EnumProperty(**_mv_choice("pace"), description="How quickly it goes. It sets the length of the step; a "
                                                             "Duration you type after it stays")
    mv_side_on: BoolProperty(name="Own side", default=False, get=_MV_SIDE_ON[0], set=_MV_SIDE_ON[1],
                             description="The camera starts on the side you chose. Off: on the move's own side")
    mv_side: FloatProperty(name="Side", subtype="ANGLE", default=0.0, get=_MV_SIDE[0], set=_MV_SIDE[1],
                           description="The side the camera starts on, seen from above (0 = right, -90 = front)")
    mv_pace_s: FloatProperty(default=0.0, min=0.0)      # the length the pace rule wrote (``Duration`` is it: not typed)
    # the same as the panel shows them (nothing stored)
    mv_side_shown: FloatProperty(
        name="From side", subtype="ANGLE", soft_min=-math.pi, soft_max=math.pi, step=1500, precision=0,
        get=_mv_side_shown_get, set=_mv_side_shown_set,
        description="The side the camera starts on, in degrees as seen from above: -90 = the front, 0 = the right side, 90 = "
                    "the back, 180 = the left side. The button beside it takes the side you look from now")
    mv_blend: FloatProperty(
        name="Blend in (s)", min=0.0, soft_max=10.0, step=10, precision=2, get=_mv_blend_get, set=_mv_blend_set,
        description="How long the camera takes to glide from where it was into this move, in seconds. 0: the film cuts "
                    "to the move")
    mv_motion: EnumProperty(name="Motion", items=[(*i, n) for n, i in enumerate(EASE_ITEMS)], get=_mv_motion_get,
                            set=_mv_motion_set,
                            description="How the camera starts and stops. A Loop always goes at one speed")
    # Move to as an arc (task 0854b)
    cam_arc: BoolProperty(
        name="In an arc", default=False, get=_CAM_ARC[0], set=_cam_arc_set,
        description="The camera goes round the machine to the other camera, so the machine keeps its size in the picture. "
                    "Off: it flies in a straight line, and the machine grows half way")
    # task 0869b: a Cut the ground step (steps/ground_cut.py): how far the look into the ground opens or shuts
    ground_from: FloatProperty(name="From", subtype="PERCENTAGE", default=0.0, min=0.0, max=100.0, precision=0,
                               get=_AB_GFROM[0], set=_AB_GFROM[1],
                               description="How far the ground is open when the step starts. 0 %: shut, 100 %: as long and wide "
                                           "as you chose in Look into the ground")
    ground_to: FloatProperty(name="To", subtype="PERCENTAGE", default=100.0, min=0.0, max=100.0, precision=0,
                             get=_AB_GTO[0], set=_AB_GTO[1],
                             description="How far the ground is open when the step ends. 0 %: shut again")


def _film_shape_changed(self, context):
    """Task 0854b: a ready-made camera move fits the film's shape – a built film's camera follows at once."""
    from . import camera_moves
    camera_moves.shape_changed(self.id_data, self)


def _piece_switched(self, context):
    """Task 0513: switched on, the piece takes the timeline's Start / End (inside the film)."""
    if not self.piece_on or context is None or context.scene is None:
        return
    from ..core import estimate
    from . import animation
    scene = context.scene
    fps = animation.fps_of(self)
    a, b = estimate.timeline_piece(scene.frame_start, scene.frame_end, fps, animation.length_seconds(self))
    self.piece_from, self.piece_to = a, b


_START_SHOT_ITEMS: list = []           # (Blender needs the items of a dynamic enum kept alive)


def _start_shot_names(anim) -> list[str]:
    """Task 0480b (0480 pick H): the saved scenes a video can start from, the one made last first (a scene kept for a
    render job only is left out, unless it is the one picked)."""
    scene = anim.id_data
    shots = getattr(getattr(scene, "fresing", None), "shots", ())
    return [sh.name for sh in reversed(list(shots)) if not sh.get("fr_queue_only") or sh.name == anim.start_shot]


def _shot_label(shots, name: str) -> str:
    """Task 0480f: a saved scene's name in the Start scene list, with the exploded view it shows."""
    shot = shots.get(name) if shots is not None else None
    if shot is None or not shot.xview:
        return name
    from ..core import xview_play
    return f"{name} · {xview_play.shown_words(shot.xview, shot.xview_shown)}"


def _start_shot_items(self, context):
    items = [("NONE", "As the model is now", "No saved scene: the video starts as the model is now", "X", 0)]
    shots = getattr(getattr(self.id_data, "fresing", None), "shots", None)
    items += [(f"S{i}", _shot_label(shots, name), f"Starts from the saved scene '{name}'", "SCENE_DATA", i + 1)
              for i, name in enumerate(_start_shot_names(self))]
    _START_SHOT_ITEMS[:] = items
    return items


def _start_shot_get(self) -> int:
    names = _start_shot_names(self)
    return names.index(self.start_shot) + 1 if self.start_shot in names else 0


def _start_shot_set(self, value: int) -> None:
    names = _start_shot_names(self)
    self.start_shot = names[value - 1] if 0 < value <= len(names) else ""


class FRAnimation(bpy.types.PropertyGroup):
    name: StringProperty(name="Name", default="Animation", update=_renamer("animation"),
                         description="Name of the animation, shown in the queue and the video's file name. "
                                     "Double-click to rename")
    fps: EnumProperty(name="Frame rate", default="25",
                      items=[(v, f"{v} fps", "") for v in ("24", "25", "30", "50", "60")],
                      description="Pictures per second: 25 is usual in Europe, 30 in the US. 50 or 60 moves more "
                                  "smoothly but has twice as many frames to render")
    start_shot: StringProperty(name="Start from scene",
                               description="The saved scene (colours, pose, visibility, camera, background) the video "
                                           "starts from. Empty: as the model is now")
    start_shot_pick: EnumProperty(
        name="Start scene", items=_start_shot_items, get=_start_shot_get, set=_start_shot_set,
        description="The saved scene the video starts from (colours, pose, visibility, camera, background) – the one "
                    "made last is at the top. As the model is now: no saved scene")
    tail: FloatProperty(name="Hold at end (s)", default=1.0, min=0.0, soft_max=10.0,
                        description="How many seconds the last picture stays at the end of the video")
    blocks: CollectionProperty(type=FRAnimBlock)
    blocks_index: IntProperty(name="Animation step row", default=0, **_row_shows("steps", "blocks_index"),
        description="Which row of the animation step list is selected")
    out_resolution: EnumProperty(
        name="Video size", default="hd",
        description="Size of the video in pixels: HD for screens and presentations, Small for quick checks, 4K "
                    "for big screens",
        items=[("preview", "Small (960 × 540)", "Quick checks; renders fastest"),
               ("hd", "HD (1920 × 1080)", "Screens and presentations"),
               ("qhd", "QHD (2560 × 1440)", "Sharper on big monitors"),
               ("4k", "4K (3840 × 2160)", "Big screens and trade fairs; four times the work of HD"),
               ("mail", "Very small (480 × 270)", "E-mail clips and a first look on a slow PC; a quarter of the "
                                                 "work of Small")])
    out_format: EnumProperty(
        name="Shape", default="presentation", update=_film_shape_changed,
        description="Shape of the video: 16:9 for screens, 1:1 for posts, 4:5 upright for LinkedIn and Instagram, "
                    "9:16 upright for phones",
        items=[("presentation", "16:9", "Wide: screens, presentations, YouTube", 0),
               ("square", "1:1", "Square: social media posts", 1),
               ("upright", "4:5 (LinkedIn, Instagram)", "Upright 4:5: LinkedIn and Instagram posts (1080 × 1350 in "
                                                        "HD)", 3),
               ("social", "9:16 (phone, upright)", "Upright: phone stories and reels", 2)])
    video: EnumProperty(name="Save as", default="MP4",
                        description="MP4: a video file (the single frames are kept too). PNG frames only: numbered "
                                    "pictures, transparency kept",
                        items=[("MP4", "MP4 video", "Video file (plus the single frames)"),
                               ("PNG", "PNG frames only", "Numbered images, keeps transparency")])
    quality: EnumProperty(name="Quality", default="preview",
                          description="Fast preview (EEVEE) checks the motion in minutes on a PC with a graphics card; "
                                      "without one it is slower than Draft. Draft to Best: real light, cleaner but "
                                      "slower. Try Time test first",
                          items=[("eevee", "Fast preview (EEVEE)", "Real-time engine: quick check of the motion. Needs a "
                                                                     "graphics card: without one Draft is quicker"),
                                 ("draft", "Draft", "Real light, few passes: quick"), ("preview", "Preview", "Real light, a good first look"),
                                 ("final", "Final", "Real light, clean"), ("best", "Best", "Real light, very clean (slow)")])
    # ---- a piece of the film (task 0513, user tests V2): Draft, Final, the Time test and Quick look render only it ----
    piece_on: BoolProperty(name="Only a piece", default=False, update=_piece_switched,
                           description="Renders only a piece of the film: From – to in seconds. Switched on, it takes "
                                       "the timeline's Start and End. Render animation, the Time test and Quick look "
                                       "then make only that piece; the file name says which piece")
    piece_from: FloatProperty(name="From (s)", default=0.0, min=0.0, soft_max=600.0, precision=1, step=10,
                              description="Where the piece starts, in seconds from the start of the film")
    piece_to: FloatProperty(name="To (s)", default=5.0, min=0.0, soft_max=600.0, precision=1, step=10,
                            description="Where the piece ends, in seconds from the start of the film")

    # ---- finishing (task 0018): logo, title card, end card, captions, shape ----
    fin_logo: EnumProperty(
        name="Logo", default="NONE",
        description="Puts the brand kit's logo in one corner of the whole video. Needs a logo in the brand kit "
                    f"({places.where('brand')})",
        items=[("NONE", "No logo", "No logo in the picture"), ("TL", "Top left", "Logo in the top left corner"),
               ("TR", "Top right", "Logo in the top right corner"),
               ("BL", "Bottom left", "Logo in the bottom left corner"),
               ("BR", "Bottom right", "Logo in the bottom right corner")])
    fin_logo_size: FloatProperty(name="Logo size", default=0.12, min=0.03, max=0.4, precision=2, step=1,
                                 description="How wide the logo is, as a part of the picture width (0.12 = about "
                                             "an eighth)")
    fin_title_on: BoolProperty(name="Title card", default=False,
                               description="Puts a card with a title and a subtitle in front of the video, in the "
                                           "brand kit's colours")
    fin_title: StringProperty(name="Title", description="The big text on the title card, e.g. the machine's name")
    fin_subtitle: StringProperty(name="Subtitle", description="The smaller line under the title, e.g. the version or "
                                                              "the client")
    fin_title_seconds: FloatProperty(name="Title card (s)", default=3.0, min=0.5, soft_max=10.0, precision=1,
                                     description="How long the title card stays, in seconds")
    fin_end_on: BoolProperty(name="End card", default=False,
                             description="Puts a card with the logo and the contact line at the end of the video")
    fin_end_seconds: FloatProperty(name="End card (s)", default=3.0, min=0.5, soft_max=10.0, precision=1,
                                   description="How long the end card stays, in seconds")
    fin_captions: BoolProperty(name="Captions", default=False,
                               description="Shows the label of each animation step as a caption at the bottom, "
                                           "while that step happens. Only steps that have a label typed in get "
                                           "a caption")
    fin_lift: BoolProperty(name="Each crane's share", default=True,         # task 0613d
                           description="In a film of a multi-crane lift, shows each crane's share of the load, the use "
                                       "of its limit and its rope angle in the bottom left corner while the load "
                                       "hangs. Untick it for a picture without numbers")
    shape_fit: EnumProperty(
        name="Framing", default="EXTEND", update=_film_shape_changed,
        description="What happens to the framing when the video is square (1:1) or upright (4:5, 9:16): Extend keeps "
                    "everything you see from side to side, Crop keeps what you see from top to bottom",
        items=[("EXTEND", "Extend", "Keeps the width of the 16:9 picture and shows more above and below"),
               ("CROP", "Crop", "Keeps the height of the 16:9 picture and cuts the sides")])

    # ---- picture cards and music (task 0025) ----
    cards: CollectionProperty(type=FRPictureCard)
    cards_index: IntProperty(name="Picture card row", default=0,
        description="Which row of the picture card list is selected")
    music_on: BoolProperty(name="Music", default=False,
                           description="Puts the music file under the whole video. Only for MP4 videos. Use music "
                                       "you have the rights to")
    music_file: StringProperty(name="Music file", subtype="FILE_PATH",
                               description="Your own music or sound (WAV, MP3, OGG, FLAC or M4A). You need the "
                                           "rights to use it in your videos")
    music_start: FloatProperty(name="Starts at (s)", default=0.0, min=0.0, soft_max=60.0, step=10, precision=1,
                               description="Where in the video the music begins, in seconds. 0: from the very first "
                                           "picture, title card included")
    music_volume: FloatProperty(name="Volume", default=0.8, min=0.0, max=1.0, precision=2, step=5,
                                description="How loud the music is: 1 is the file as it is")
    music_fade_in: FloatProperty(name="Fade in (s)", default=1.0, min=0.0, soft_max=10.0, precision=1, step=10,
                                 description="How long the music takes to rise to full volume")
    music_fade_out: FloatProperty(name="Fade out (s)", default=2.0, min=0.0, soft_max=10.0, precision=1, step=10,
                                  description="How long the music takes to fade away at the end of the video")


class FRQueueJob(bpy.types.PropertyGroup):
    job_id: StringProperty()
    label: StringProperty(name="Job")
    kind: EnumProperty(items=[("STILL", "Image", "", 0), ("ANIMATION", "Animation", "", 1),
                              ("TEST", "Time test", "", 2),
                              ("INSTRUCTIONS", "Assembly instructions", "", 3)],      # task 0534
                       default="STILL")
    shot: StringProperty()
    camera: StringProperty()
    animation: StringProperty()
    quality: StringProperty(default="final")
    status: EnumProperty(default="WAITING", items=[
        ("WAITING", "Waiting", "", "TIME", 0), ("RUNNING", "Rendering", "", "RENDER_ANIMATION", 1),
        ("DONE", "Done", "", "CHECKMARK", 2), ("FAILED", "Failed", "", "ERROR", 3),
        ("STOPPED", "Stopped", "", "CANCEL", 4)])
    progress: FloatProperty(default=0.0)
    message: StringProperty()
    output: StringProperty()
    watermark: BoolProperty(default=False)
    scheme: StringProperty()           # task 0074: the paint scheme this job renders in ("" = as the project is)
    # task 0513 (V2): the piece of the film this job renders, in frames of the animation (0 = the whole film)
    piece_first: IntProperty(default=0, min=0)
    piece_last: IntProperty(default=0, min=0)
    # task 0515 (V9): the job's project in the PC's one queue (its file, or "<unsaved …>"); '' = a row saved by an app
    # before the PC queue (moved into it once, at open). The list is the PC queue as shown – worked out, not a choice
    project: StringProperty()


class FRReportLine(bpy.types.PropertyGroup):
    text: StringProperty()
    uid: StringProperty()


# ---------------------------------------------------------------------------
# milling (task 0027): the bit takes material away from the workpiece
# ---------------------------------------------------------------------------

def _mill_tool_changed(self, context):
    if self.get("_busy") or context is None or context.scene is None:
        return
    from . import machining
    machining.tool_changed(context.scene)


def _mill_detail_changed(self, context):
    from . import machining
    machining.mark_stale(context.scene)


def _mill_enabled_changed(self, context):
    from . import machining
    machining.enabled_changed(context.scene)


def _mill_cut_look_changed(self, context):
    if context is None or context.scene is None:
        return
    from . import machining
    machining.cut_look_changed(context.scene)


def _mill_marks_changed(self, context):
    if context is None or context.scene is None:
        return
    from . import machining
    machining.marks_changed(context.scene)


def _chips_changed(self, context):
    if context is None or context.scene is None:
        return
    from . import chips
    chips.settings_changed(context.scene)


MILL_SHAPE_ITEMS = [
    ("AUTO", "From its shape", "Read from the part itself: flat, ball, corner radius, V-bit and drill are "
                               "recognised, any other shape is used as it is"),
    ("FLAT", "Flat end mill", "A flat bottom: square slots and pockets with flat floors"),
    ("BALL", "Ball end mill", "A round tip: rounded slots, 3D surfaces"),
    ("BULL", "Corner radius", "A flat bottom with rounded corners (bull nose)"),
    ("VEE", "V-bit / chamfer", "A pointed tip: V-grooves, chamfers, engraving"),
    ("DRILL", "Drill", "A drill point (118° by default)"),
]


class FRMillBit(bpy.types.PropertyGroup):
    obj: PointerProperty(type=bpy.types.Object)
    uid: StringProperty()
    shape: EnumProperty(
        name="Shape", items=MILL_SHAPE_ITEMS, default="AUTO", update=_mill_tool_changed,
        description="The shape the bit cuts with. 'From its shape' reads it from the part; pick a type to "
                    "type in the sizes yourself (when the part is drawn simplified, or with its holder)")
    diameter: FloatProperty(name="Diameter", unit="LENGTH", default=0.01, min=1e-5, soft_max=0.1,
                            update=_mill_tool_changed,
                            description="Cutting diameter of the bit. Slots come out this wide")
    corner: FloatProperty(name="Corner radius", unit="LENGTH", default=0.001, min=0.0, soft_max=0.02,
                          update=_mill_tool_changed,
                          description="Radius of the rounded corners at the bit's bottom edge")
    angle: FloatProperty(name="Tip angle", subtype="ANGLE", default=math.radians(90), min=math.radians(10),
                         max=math.radians(175), update=_mill_tool_changed,
                         description="Included angle of the point: 90° for a common V-bit, 118° for a drill")
    length: FloatProperty(name="Length", unit="LENGTH", default=0.04, min=1e-4, soft_max=0.3,
                          update=_mill_tool_changed,
                          description="How much of the bit cuts, measured from its tip. Material higher up "
                                      "than this is not touched by the bit")
    flipped: BoolProperty(default=False)
    detected: StringProperty()           # what was recognised, e.g. "Flat end mill Ø10.0 mm, 40 mm long"
    auto: StringProperty()               # JSON: the recognised shape
    tip: FloatVectorProperty(size=3)     # in the bit's own space
    axis: FloatVectorProperty(size=3, default=(0.0, 0.0, 1.0))


class FRMilling(bpy.types.PropertyGroup):
    bits: CollectionProperty(type=FRMillBit)
    bits_index: IntProperty(name="Milling bit row", default=0, **_row_shows("bits", "bits_index"),
        description="Which row of the milling bit list is selected")
    workpiece: PointerProperty(type=bpy.types.Object)
    workpiece_uid: StringProperty()
    finished: PointerProperty(type=bpy.types.Object)
    finished_uid: StringProperty()
    stock_mesh: PointerProperty(type=bpy.types.Mesh)      # the workpiece's CAD mesh, untouched
    cut_mesh: PointerProperty(type=bpy.types.Mesh)        # what the workpiece shows: milled
    detail: EnumProperty(
        name="Detail", default="NORMAL", update=_mill_detail_changed,
        description="How finely the bit's round shape and curved moves are followed. Fine looks best in "
                    "close-ups; Fast keeps long programs quick in the view",
        items=[("FINE", "Fine", "64 corners on the bit's circle, follows curves to 0.002 mm"),
               ("NORMAL", "Normal", "40 corners on the bit's circle, follows curves to 0.005 mm"),
               ("FAST", "Fast", "24 corners on the bit's circle, follows curves to 0.01 mm")])
    fast_map: BoolProperty(
        name="Fast 3-axis passes", default=True, update=_mill_detail_changed,
        description="A long program that cuts straight from above with a flat, ball or corner-radius mill, such "
                    "as a finishing program from CAM, is worked out as a height map: seconds instead of minutes. "
                    "V-bits and drills, side cuts, tilted and rotary moves and short programs are cut exactly as "
                    "before. Switch off to cut every move exactly: with the map, sharp outside corners of walls "
                    "can be up to 0.2 mm off and steep rounded flanks up to 0.1 mm at Detail Normal (half at Fine)")
    enabled: BoolProperty(
        name="Cut material", default=True, update=_mill_enabled_changed,
        description="Material disappears where the bits cut. Off: the workpiece shows as it came from CAD "
                    "(the set-up is kept)")
    path_sig: StringProperty()           # fingerprint of the motion the stored paths were read from
    # ---- the look of cut faces (task 0051) ----
    cut_look: EnumProperty(
        name="Cut faces", default="AUTO", update=_mill_cut_look_changed,
        description="What the faces the bit cuts look like. The block keeps its own look outside. Automatic "
                    "gives freshly cut metal or plastic made from the block's material in 3 Looks",
        items=[("AUTO", "Automatic (fresh cut)", "Bright machined metal (or matte plastic) of the block's material "
                                                 "in 3 Looks: raw steel and cast iron cut bright, aluminium "
                                                 "plate cut machined, a painted block shows machined aluminium "
                                                 "under the paint. Glass, wood and rubber stay as the block", 0),
               ("SAME", "Same as the block", "Cut faces look like the rest of the block", 1),
               ("PICK", "Pick a material…", "Cut faces get the ready-made material picked below", 2)])
    cut_material: EnumProperty(
        name="Cut material", items=material_items, default=materials_lib.UIDS["aluminium_machined"],
        update=_mill_cut_look_changed,
        description="The ready-made material of the faces the bit cuts. A material that takes a colour uses the "
                    "colour of the block's group in 3 Looks")
    # ---- tool marks on cut faces (task 0061) ----
    marks: BoolProperty(
        name="Tool marks", default=True, update=_mill_marks_changed,
        description="Cut faces show the marks of the tool that made them, in the direction it went: the arcs of a "
                    "face mill or end mill on a floor, fine lines on walls, rings in a drilled hole, and the sheen "
                    "that follows them. Off: every cut face gets the same plain machined look")
    marks_size: FloatProperty(
        name="Mark size", default=1.0, min=1.0, max=10.0, step=10, precision=1, update=_mill_cut_look_changed,
        description="How far apart the tool marks are drawn. 1 is real up close: the feed per tooth of the "
                    "program, often 0.05 to 0.3 mm. Further away every 2nd, 4th … mark is drawn, so they stay a few "
                    "pixels apart and never shimmer; in a shot of the whole machine you see the sheen. Raise it (up "
                    "to 10 times wider) for bigger marks")
    marks_strength: FloatProperty(
        name="Strength", default=1.0, min=0.0, max=2.0, step=10, precision=2, update=_mill_cut_look_changed,
        description="How deep the tool marks look. 1 is a normal fresh cut; lower for a fine finishing cut, "
                    "higher for a rough one. The marks also depend on the cut faces' material: crisp on "
                    "aluminium, finer on steel, faint on plastic")

    # ---- chips (task 0028) ----
    chips: EnumProperty(
        name="Chips", default="NONE", update=_chips_changed,
        description="Chips fly off the bit while it cuts, land on the workpiece, the table and the machine bed, "
                    "and pile up. Few is quick; Realistic makes as many as the removed material would. Both "
                    "make renders slower (see the user guide for measured times)",
        items=[("NONE", "None", "No chips"),
               ("FEW", "Few", "A sprinkle of chips (at most 3,000 at a time): quick to work out and to render"),
               ("REALISTIC", "Realistic", "As many chips as the removed material makes (at most 25,000 at a "
                                          "time, the oldest fade away): they pile up; slower to render")])
    chip_material: EnumProperty(
        name="Chip material", default="AUTO", update=_chips_changed,
        description="What the chips look like. 'From the workpiece' reads it from the workpiece's name, its "
                    "group name and its material in 3 Looks (aluminium, steel, POM …); pick one to override it",
        items=[("AUTO", "From the workpiece", "Read from the workpiece's name, group and material in 3 Looks")]
              + [(k, v, f"{v} chips") for k, v in (("ALU", "Aluminium"), ("STEEL", "Steel"),
                                                   ("STAINLESS", "Stainless steel"),
                                                   ("BRASS", "Brass / bronze / copper"), ("CAST_IRON", "Cast iron"),
                                                   ("PLASTIC", "Plastic (POM, PE, nylon, acrylic)"),
                                                   ("WOOD", "Wood / MDF"))])
    chip_spindle: EnumProperty(
        name="Spindle turns", default="CW", update=_chips_changed,
        description="Which way the spindle turns, seen from above: the chips are thrown off in that direction",
        items=[("CW", "Clockwise (M3)", "The usual direction for right-hand cutters"),
               ("CCW", "Counter-clockwise (M4)", "Left-hand cutters, tapping back out")])
    chip_mist: BoolProperty(
        name="Coolant mist", default=False, update=_chips_changed,
        description="A fine mist of coolant drops around the bit while it cuts. The drops fade after a moment")


def _cnc_tool_changed(self, context):
    """A size or the type of a tool list row changed (task 0040): its shape and its cut follow."""
    if context is None or context.scene is None or self.get("_busy"):
        return
    from . import tools
    tools.row_changed(context.scene, self)


def _cnc_tool_number_changed(self, context):
    if context is None or context.scene is None or self.get("_busy"):
        return
    from . import gcode, tools
    gcode.setup_changed(context.scene)
    tools.row_changed(context.scene, self)


#: the tool types (task 0040). The first five keep their places: rows saved before 0.2.36 read them unchanged.
TOOL_KIND_ITEMS = [
    ("FLAT", "Flat end mill", "Square slots, pockets with flat floors, outlines"),
    ("BALL", "Ball end mill", "A round tip: rounded slots, 3D surfaces"),
    ("BULL", "Bull-nose end mill", "A flat bottom with rounded corners (corner radius)"),
    ("VEE", "Spot drill / chamfer mill", "A pointed tip: spot drilling, chamfers, V-grooves, engraving"),
    ("DRILL", "Drill", "A drill with its point (118° by default)"),
    ("FACE", "Face mill", "A wide cutter with inserts round its rim, for facing the top of the part"),
    ("THREAD", "Thread mill", "Mills threads on a helix; cuts the thread's outer diameter"),
    ("SLOT", "Slot / T-slot cutter", "A disc on a narrow neck: T-slots, grooves in a wall"),
]
HOLDER_ITEMS = [
    ("NONE", "None", "No holder is drawn: the spindle of your model holds the tool"),
    ("ER", "ER collet", "A collet nut (ER32 by default), as on router spindles"),
    ("SK40", "SK40", "A steep-taper holder to DIN 69871 (SK40): nose, flange with a groove, 7:24 taper, pull stud"),
    ("BT30", "BT30", "A steep-taper BT30 holder, as on smaller machining centres: nose, flange Ø46 with a groove, "
             "7:24 taper, pull stud"),
    ("BT40", "BT40", "A steep-taper BT40 holder: nose, flange with a groove, 7:24 taper, pull stud"),
    ("HSK63", "HSK63", "A hollow short taper holder HSK63: nose, flange with a groove, short taper"),
]


class FRCncTool(bpy.types.PropertyGroup):
    """A row of the tool list (task 0026, a full tool library since task 0040). ``length`` is the stick-out."""
    number: IntProperty(name="T", default=1, min=0, update=_cnc_tool_number_changed,
                        description="The tool number (T) the program uses for this tool")
    name: StringProperty(name="Name", update=_cnc_tool_changed,
                         description="A name for the tool, for example the manufacturer's order code. Empty: the "
                                     "type and size are shown")
    obj: PointerProperty(type=bpy.types.Object)
    uid: StringProperty()
    diameter: FloatProperty(name="Diameter", unit="LENGTH", default=0.006, min=1e-5, soft_max=0.2,
                            update=_cnc_tool_changed,
                            description="Cutting diameter: slots and holes come out this wide (a face mill: the "
                                        "diameter at its tip)")
    length: FloatProperty(name="Stick-out", unit="LENGTH", default=0.03, min=1e-4, soft_max=0.3,
                          update=_cnc_tool_changed,
                          description="How far the tool sticks out of its holder, from the tip to the holder's "
                                      "nose. With the holder's length it gives the tool's length for the tool "
                                      "length offset (G43)")
    gauge_length: FloatProperty(name="Gauge length", unit="LENGTH", default=0.0, min=0.0, soft_max=0.4,
                                update=_cnc_tool_changed,
                                description="From the tip up to the holder's gauge line (where it meets the spindle). "
                                            "A tool that is longer than the one in the spindle moves the spindle up "
                                            "by the difference, like G43. Type it in for a part or STEP model with "
                                            "its holder inside. 0: the stick-out plus the holder's length")
    kind: EnumProperty(name="Type", default="FLAT", update=_cnc_tool_changed, items=TOOL_KIND_ITEMS,
                       description="The type of tool: it sets the sizes below, the shape that cuts, the shape "
                                   "that is shown and the kind of chips")
    corner: FloatProperty(name="Corner radius", unit="LENGTH", default=0.001, min=0.0, soft_max=0.02,
                          update=_cnc_tool_changed,
                          description="Radius of the rounded corners at the bottom of a bull-nose end mill")
    angle: FloatProperty(name="Tip angle", subtype="ANGLE", default=math.radians(118), min=math.radians(10),
                         max=math.radians(175), update=_cnc_tool_changed,
                         description="Included angle of the point: 118° or 135° for a drill, 90° for a spot drill or "
                                     "chamfer mill")
    flute_length: FloatProperty(name="Flute length", unit="LENGTH", default=0.0, min=0.0, soft_max=0.2,
                                update=_cnc_tool_changed,
                                description="How far up from the tip the tool cuts. Material higher up than this is "
                                            "not removed. 0: what the type usually has (2.5 × the diameter)")
    flutes: IntProperty(name="Flutes", default=0, min=0, max=24, update=_cnc_tool_changed,
                        description="Number of flutes (cutting edges), for the shape that is shown. 0: what the "
                                    "type usually has")
    inserts: IntProperty(name="Inserts", default=0, min=0, max=40, update=_cnc_tool_changed,
                         description="Number of inserts round the face mill's rim, for the shape that is shown. 0: "
                                     "one per 10 mm of diameter")
    insert_size: FloatProperty(name="Insert size", unit="LENGTH", default=0.0, min=0.0, soft_max=0.03,
                               update=_cnc_tool_changed,
                               description="Edge length of a face mill's inserts: half of it is the deepest cut "
                                           "the face mill takes. 0: from the diameter")
    lead_angle: FloatProperty(name="Lead angle", subtype="ANGLE", default=math.radians(90), min=math.radians(10),
                              max=math.radians(90), update=_cnc_tool_changed,
                              description="Angle of the face mill's cutting edge to the surface it cuts: 90° for a "
                                          "square shoulder, 45° for a 45° face mill (the wall it leaves slopes)")
    pitch: FloatProperty(name="Pitch", unit="LENGTH", default=0.0, min=0.0, soft_max=0.006,
                         update=_cnc_tool_changed,
                         description="Thread pitch of a thread mill (the distance between its teeth). 0: from the "
                                     "diameter")
    width: FloatProperty(name="Cutting width", unit="LENGTH", default=0.0, min=0.0, soft_max=0.05,
                         update=_cnc_tool_changed,
                         description="Height of a slot cutter's disc: the slot comes out this wide. 0: a quarter "
                                     "of the diameter")
    neck: FloatProperty(name="Neck diameter", unit="LENGTH", default=0.0, min=0.0, soft_max=0.05,
                        update=_cnc_tool_changed,
                        description="Diameter of the slot cutter's neck above the disc (it must fit through the "
                                    "slot's opening). 0: from the diameter")
    shank: FloatProperty(name="Shank diameter", unit="LENGTH", default=0.0, min=0.0, soft_max=0.05,
                         update=_cnc_tool_changed,
                         description="Diameter of the shank above the flutes, for the shape that is shown. 0: as "
                                     "the cutting diameter")
    holder: EnumProperty(name="Holder", items=HOLDER_ITEMS, default="NONE", update=_cnc_tool_changed,
                         description="A simple holder drawn above the tool. None when the spindle of your model "
                                     "already has one")
    holder_diameter: FloatProperty(name="Holder nose Ø", unit="LENGTH", default=0.0, min=0.0, soft_max=0.1,
                                   update=_cnc_tool_changed,
                                   description="Diameter of the holder's nose, where the tool comes out. 0: what "
                                               "the holder type usually has")
    holder_length: FloatProperty(name="Holder length", unit="LENGTH", default=0.0, min=0.0, soft_max=0.2,
                                 update=_cnc_tool_changed,
                                 description="From the holder's nose up to its gauge line, where it meets the spindle "
                                             "(the holder's gauge length). 0: what the holder type usually has")
    place: EnumProperty(
        name="Place", default="POCKET", update=_cnc_tool_changed,
        items=[("SPINDLE", "Spindle", "In the spindle when the program starts"),
               ("POCKET", "Changer pocket", "In a pocket of the tool changer (the pocket number is used by the "
                                            "tool changer)"),
               ("BENCH", "Bench", "On the bench: put in by hand at a tool change")],
        description="Where the tool is when the program starts")
    pocket: IntProperty(name="Pocket", default=0, min=0, max=999, update=_cnc_tool_changed,
                        description="The tool changer's pocket this tool stands in (0: as the T number)")
    step_file: StringProperty(name="STEP file", subtype="FILE_PATH",
                              description="The manufacturer's STEP model of the tool (or tool with holder) that "
                                          "is shown for this tool")
    step_mesh: PointerProperty(type=bpy.types.Mesh)           # the STEP model, read into the project
    tip: FloatVectorProperty(size=3)                           # STEP model: tip in its own space
    axis: FloatVectorProperty(size=3, default=(0.0, 0.0, 1.0))  # STEP model: from the tip into the holder
    note: StringProperty()            # e.g. "Fusion type 'lollipop mill' read as a ball end mill"
    source: StringProperty()          # where the sizes came from: "program comment", "tool table", "typed", ...


def _pockets_changed(self, context):
    if context is None or context.scene is None or self.get("_busy"):
        return
    from . import toolchange
    toolchange.pockets_changed(context.scene)


class FRCncPocket(bpy.types.PropertyGroup):
    """A pocket of the tool changer (task 0041): a point on a part (it follows the part, e.g. a turning carousel)
    where a tool's gauge line sits, and the way the tool points from its tip into its holder."""
    number: IntProperty(name="Pocket", default=1, min=1, max=999, update=_pockets_changed,
                        description="The pocket's number: a tool stands in the pocket its tool list row names "
                                    "(Pocket, under 'Shank, holder sizes, place'), or the pocket with its T number")
    obj: PointerProperty(type=bpy.types.Object)
    uid: StringProperty()
    loc: FloatVectorProperty(size=3)                 # where the tool's gauge line sits, in the part's own space
    dir: FloatVectorProperty(size=3, default=(0.0, 0.0, 1.0))   # from the tool's tip into its holder, part's space
    tip_joint: StringProperty()                      # double-arm changer (task 0064): the joint that tips this pot


# ---------------------------------------------------------------------------
# coolant (task 0042): flood and mist while milling
# ---------------------------------------------------------------------------

def _coolant_changed(self, context):
    """A coolant setting changed: the view shows it at once, the steps' summaries and the chips follow."""
    if context is None or context.scene is None or self.get("_busy"):
        return
    from . import coolant
    coolant.settings_changed(context.scene)


def _coolant_look_changed(self, context):
    """A look-only coolant setting changed (flow, liquid, draft): the current frame is drawn again."""
    if context is None or context.scene is None or self.get("_busy"):
        return
    from . import coolant
    coolant.look_changed(context.scene)


def _liquid_changed(self, context):
    """A setting of the liquid on the machine changed (task 0346): shown, or worked out again soon."""
    if context is None or context.scene is None or self.get("_busy"):
        return
    from . import liquid
    liquid.settings_changed(context.scene)


def _flow_changed(self, context):
    """Flow changed: the streams are drawn again, and the liquid on the machine (its fingerprint holds the flow rate)
    is shown or worked out again like after any other setting (task 0392)."""
    _coolant_look_changed(self, context)
    _liquid_changed(self, context)


class FRCoolantNozzle(bpy.types.PropertyGroup):
    """A coolant nozzle that is a part of the model (on the spindle head): where the liquid comes out and which
    way, in the part's own space."""
    obj: PointerProperty(type=bpy.types.Object)
    uid: StringProperty()
    tip: FloatVectorProperty(
        name="Nozzle tip", size=3, unit="LENGTH", subtype="TRANSLATION", update=_coolant_look_changed,
        description="Where the coolant comes out, in the nozzle part's own space (found from its shape or the "
                    "clicked point; change it here to move it)")
    dir: FloatVectorProperty(
        name="Points towards", size=3, subtype="DIRECTION", default=(0.0, 0.0, -1.0), update=_coolant_look_changed,
        description="The way the nozzle squirts, in the nozzle part's own space. Drag the ball to aim it, or press "
                    "'Aim at the tool'")


class FRCoolant(bpy.types.PropertyGroup):
    enabled: BoolProperty(
        name="Coolant", default=False, update=_coolant_changed,
        description="The machine has coolant: liquid jets from the nozzles onto the tool, splash where it cuts, a "
                    "wet sheen on the block, table and vise, wet chips. When it flows is set per G-code step "
                    "(6 Animation); press Build & play after switching it on")
    flood_code: IntProperty(
        name="Flood code", default=8, min=0, max=199, update=_coolant_changed,
        description="The M-code that switches flood coolant on in your programs: M8 on most machines. 0: none")
    mist_code: IntProperty(
        name="Mist code", default=7, min=0, max=199, update=_coolant_changed,
        description="The M-code that switches mist on: M7 on most machines. When the air-on code (Air blast) is "
                    "M7 too, M7 also blows air (mist is air with drops). 0: M7 is not mist")
    off_code: IntProperty(
        name="Off code", default=9, min=0, max=199, update=_coolant_changed,
        description="The M-code that stops the coolant: M9 on most machines (M9 always stops flood and mist)")
    source: EnumProperty(
        name="Nozzles", default="AUTO", update=_coolant_changed,
        items=[("AUTO", "Automatic", "The app adds flexible coolant hoses (Loc-Line look) on a ring round the "
                                     "spindle, aimed at the tool; they follow the tool's length after each tool "
                                     "change"),
               ("PARTS", "Parts of the model", "Nozzles of your model: click each nozzle part (or the spot where "
                                               "the coolant comes out)")],
        description="Where the coolant comes from: hoses the app adds, or nozzle parts of your model")
    auto_count: IntProperty(
        name="Hoses", default=2, min=1, max=4, update=_coolant_look_changed,
        description="How many flexible hoses the app puts round the spindle (2 to 4 on most machines)")
    auto_turn: FloatProperty(
        name="Turn hoses", subtype="ANGLE", default=0.0, min=-math.pi, max=math.pi, update=_coolant_look_changed,
        description="Turns the hoses round the spindle, e.g. so they do not hide the tool from the camera")
    show_hoses: BoolProperty(
        name="Show hoses", default=True, update=_coolant_look_changed,
        description="Shows the app's hoses and their ring on the spindle. Off: only the liquid shows (when your "
                    "model has its own hoses in about the same place)")
    nozzles: CollectionProperty(type=FRCoolantNozzle)
    nozzles_index: IntProperty(name="Nozzle row", default=0, **_row_shows("nozzles", "nozzles_index"),
        description="Which row of the nozzle list is selected")
    liquid: EnumProperty(
        name="Liquid", default="EMULSION", update=_coolant_look_changed,
        items=[("EMULSION", "Emulsion", "Water-mixed coolant: milky white and see-through (most machines)"),
               ("OIL", "Cutting oil", "Neat cutting oil: clear, slightly yellow")],
        description="What the coolant looks like: milky emulsion or clear cutting oil")
    flow: FloatProperty(
        name="Flow", default=0.7, min=0.1, max=1.0, subtype="FACTOR", update=_flow_changed,
        description="How much coolant flows: low gives thin streams and few drops, full flood thick streams and "
                    "a lot of splash")
    dry_time: FloatProperty(
        name="Dries in", default=4.0, min=0.5, max=30.0, unit="TIME_ABSOLUTE", update=_coolant_changed,
        description="How many seconds the block, table and vise stay wet after the coolant stops (M9)")
    wet_parts: BoolProperty(
        name="Wet sheen", default=True, update=_coolant_changed,
        description="The block, the table and the vise look wet while coolant flows: darker, glossier, drops on "
                    "the sides; they dry after it stops")
    draft: BoolProperty(
        name="Draft", default=False, update=_coolant_look_changed,
        description="Quick look for the view: plain streams, no splash or drops. Switch off for the final video")
    liquid_on: BoolProperty(
        name="Liquid on the machine", default=False, update=_liquid_changed,
        description="The coolant collects on the machine: it fills the cut pockets and slots, runs over the table "
                    "and along its slots, off its ends into the chip tray and down the drain. Worked out after "
                    "Build & play (a while for a long program; you can keep working meanwhile)")
    liquid_detail: EnumProperty(
        name="Detail", default="NORMAL", update=_liquid_changed,
        items=[("DRAFT", "Draft", "Cells of 4 mm on the table, 10 mm in the tray: about 8 times quicker, narrow "
                                  "slots look blocky"),
               ("NORMAL", "Normal", "Cells of 2 mm on the table, 5 mm in the tray: for the final video")],
        description="How fine the liquid is worked out: Draft to try things, Normal for the final video")
    liquid_eevee: EnumProperty(
        name="EEVEE look", default="MILKY", update=_liquid_changed,
        items=[("CLEAR", "Clear", "See-through with ray-traced refraction, the closest to Cycles (may look grainy "
                                  "at few samples)"),
               ("MILKY", "Milky", "Milky white without refraction: smooth at any sample count"),
               ("BLENDED", "Blended", "See-through drawn blended: smooth, the table shows through faintly")],
        description="How the pooled liquid looks in EEVEE renders (Cycles always shows it see-through and milky). "
                    "Pick the one that looks best on your graphics card")


CHANGE_MODE_ITEMS = [("STAY", "Where it is", "The head stays where the program left it; the tool is swapped there"),
                     ("Z", "Z up only", "Only Z goes to the change position's Z (machine coordinates); X and Y stay"),
                     ("XYZ", "Change position", "The head goes to the change position (machine coordinates) and "
                                                "comes back")]


ZERO_ITEMS = [("TOP_CENTRE", "Top, centre", "The middle of the workpiece's top face"),
              ("TOP_FL", "Top, front left corner", "Smallest X and Y, on top"),
              ("TOP_FR", "Top, front right corner", "Largest X, smallest Y, on top"),
              ("TOP_BL", "Top, back left corner", "Smallest X, largest Y, on top"),
              ("TOP_BR", "Top, back right corner", "Largest X and Y, on top"),
              ("BOTTOM_CENTRE", "Bottom, centre", "The middle of the workpiece's bottom face"),
              ("POINT", "Clicked point", "The point you clicked on the workpiece (snaps to a corner near it)")]


class FRCnc(bpy.types.PropertyGroup):
    x_joint: StringProperty(name="X", update=_cnc_changed,
                            description="The slide joint that moves the machine's X axis (made in 4 Motion)")
    y_joint: StringProperty(name="Y", update=_cnc_changed,
                            description="The slide joint that moves the machine's Y axis (made in 4 Motion)")
    z_joint: StringProperty(name="Z", update=_cnc_changed,
                            description="The slide joint that moves the machine's Z axis (made in 4 Motion)")
    x_reverse: BoolProperty(name="Reverse X", default=False, update=_cnc_changed,
                            description="Tick when the program's +X moves the tool the other way than the app "
                                        "thinks (the tool should go towards the model's +X for +X)")
    y_reverse: BoolProperty(name="Reverse Y", default=False, update=_cnc_changed,
                            description="Tick when the program's +Y moves the tool the other way than the app "
                                        "thinks (the tool should go towards the model's +Y for +Y)")
    z_reverse: BoolProperty(name="Reverse Z", default=False, update=_cnc_changed,
                            description="Tick when the program's +Z moves the tool the other way than the app "
                                        "thinks (+Z should lift the tool off the workpiece)")
    rapid_x: FloatProperty(name="X rapid (mm/min)", default=5000.0, min=1.0, soft_max=60000.0, precision=0,
                           step=10000, update=_cnc_changed,
                           description="The machine's rapid speed on X in mm per minute (MAX_VELOCITY of the "
                                       "axis in LinuxCNC's .ini × 60). Sets how long G0 moves take")
    rapid_y: FloatProperty(name="Y rapid (mm/min)", default=5000.0, min=1.0, soft_max=60000.0, precision=0,
                           step=10000, update=_cnc_changed,
                           description="The machine's rapid speed on Y in mm per minute")
    rapid_z: FloatProperty(name="Z rapid (mm/min)", default=3000.0, min=1.0, soft_max=60000.0, precision=0,
                           step=10000, update=_cnc_changed,
                           description="The machine's rapid speed on Z in mm per minute")
    # ---- travel (task 0530, C3): where each axis can go, machine coordinates (mm) as G53 counts them ----
    x_travel: BoolProperty(
        name="X travel", default=False,
        description="Gives the X axis its travel: Build then warns at every line where the program takes X past it "
                    "(\"X goes 40 mm past its travel at line 112\"). Set From and To in machine coordinates (mm, as "
                    "G53 counts them; 0 = the machine's home)")
    x_travel_from: FloatProperty(
        name="X from (mm)", default=-500.0, soft_min=-5000.0, soft_max=5000.0, precision=1, step=100,
        description="The lowest the X axis can go, in machine coordinates (mm; LinuxCNC's MIN_LIMIT of the axis)")
    x_travel_to: FloatProperty(
        name="X to (mm)", default=0.0, soft_min=-5000.0, soft_max=5000.0, precision=1, step=100,
        description="The highest the X axis can go, in machine coordinates (mm; LinuxCNC's MAX_LIMIT of the axis)")
    y_travel: BoolProperty(
        name="Y travel", default=False,
        description="Gives the Y axis its travel: Build then warns at every line where the program takes Y past it "
                    "(\"Y goes 40 mm past its travel at line 112\"). Set From and To in machine coordinates (mm, as "
                    "G53 counts them; 0 = the machine's home)")
    y_travel_from: FloatProperty(
        name="Y from (mm)", default=-500.0, soft_min=-5000.0, soft_max=5000.0, precision=1, step=100,
        description="The lowest the Y axis can go, in machine coordinates (mm; LinuxCNC's MIN_LIMIT of the axis)")
    y_travel_to: FloatProperty(
        name="Y to (mm)", default=0.0, soft_min=-5000.0, soft_max=5000.0, precision=1, step=100,
        description="The highest the Y axis can go, in machine coordinates (mm; LinuxCNC's MAX_LIMIT of the axis)")
    z_travel: BoolProperty(
        name="Z travel", default=False,
        description="Gives the Z axis its travel: Build then warns at every line where the program takes Z past it "
                    "(\"Z goes 40 mm past its travel at line 112\"). Set From and To in machine coordinates (mm, as "
                    "G53 counts them; 0 = the machine's home)")
    z_travel_from: FloatProperty(
        name="Z from (mm)", default=-500.0, soft_min=-5000.0, soft_max=5000.0, precision=1, step=100,
        description="The lowest the Z axis can go, in machine coordinates (mm; LinuxCNC's MIN_LIMIT of the axis)")
    z_travel_to: FloatProperty(
        name="Z to (mm)", default=0.0, soft_min=-5000.0, soft_max=5000.0, precision=1, step=100,
        description="The highest the Z axis can go, in machine coordinates (mm; LinuxCNC's MAX_LIMIT of the axis)")
    # ---- acceleration (task 0103) ----
    use_accel: BoolProperty(
        name="Speed up and slow down (acceleration)", default=True, update=_cnc_changed,
        description="Times every G-code move as the machine runs it: each axis speeds up and slows down with its "
                    "maximum acceleration, slows at corners (G64) or stops at them (G61), so short moves take "
                    "longer, as on the machine. Off: every move runs at full speed from start to end (projects "
                    "made before this setting came keep it off until you tick it)")
    spindle_runup: FloatProperty(
        name="Spindle run-up (s)", default=3.0, min=0.0, soft_max=15.0, precision=1, step=10, update=_cnc_changed,
        description="Seconds the machine waits each time the spindle starts or changes speed (M3, M4, S) before it "
                    "cuts on, so the cycle time matches the machine's. Real spindles take about 1 to 5 s. 0: no "
                    "wait (projects made before this setting came keep 0 until you set it)")
    accel_x: FloatProperty(
        name="X accel. (mm/s²)", default=1000.0, min=1.0, soft_max=20000.0, precision=0, step=10000,
        update=_cnc_changed,
        description="The X axis' maximum acceleration in mm per second² (MAX_ACCELERATION of the axis in "
                    "LinuxCNC's .ini). Bigger: short moves are quicker. Read from LinuxCNC INI fills it in")
    accel_y: FloatProperty(
        name="Y accel. (mm/s²)", default=1000.0, min=1.0, soft_max=20000.0, precision=0, step=10000,
        update=_cnc_changed,
        description="The Y axis' maximum acceleration in mm per second² (MAX_ACCELERATION in LinuxCNC's .ini)")
    accel_z: FloatProperty(
        name="Z accel. (mm/s²)", default=1000.0, min=1.0, soft_max=20000.0, precision=0, step=10000,
        update=_cnc_changed,
        description="The Z axis' maximum acceleration in mm per second² (MAX_ACCELERATION in LinuxCNC's .ini)")
    accel_a: FloatProperty(
        name="A accel. (°/s²)", default=3600.0, min=1.0, soft_max=100000.0, precision=0, step=10000,
        update=_cnc_changed,
        description="The A axis' maximum acceleration in degrees per second² (MAX_ACCELERATION in LinuxCNC's .ini)")
    accel_b: FloatProperty(
        name="B accel. (°/s²)", default=3600.0, min=1.0, soft_max=100000.0, precision=0, step=10000,
        update=_cnc_changed,
        description="The B axis' maximum acceleration in degrees per second² (MAX_ACCELERATION in LinuxCNC's .ini)")
    accel_c: FloatProperty(
        name="C accel. (°/s²)", default=3600.0, min=1.0, soft_max=100000.0, precision=0, step=10000,
        update=_cnc_changed,
        description="The C axis' maximum acceleration in degrees per second² (MAX_ACCELERATION in LinuxCNC's .ini)")
    spindle_joint: StringProperty(name="Spindle", update=_cnc_changed,
                                  description="The rotate joint of the spindle. Picking it ticks Motor on it, so it turns "
                                              "without end, as the program's S and M3 / M4 / M5 say. Empty: the "
                                              "spindle does not turn")
    tool: PointerProperty(type=bpy.types.Object, update=_cnc_changed)
    tool_uid: StringProperty()
    workpiece: PointerProperty(type=bpy.types.Object, update=_cnc_changed)
    workpiece_uid: StringProperty()
    zero_mode: EnumProperty(name="Work zero", items=ZERO_ITEMS, default="TOP_CENTRE", update=_cnc_changed,
                            description="Where the program's zero (X0 Y0 Z0) is on the workpiece: the same point "
                                        "as in the CAM set-up (Fusion: Setup > WCS)")
    zero_point: FloatVectorProperty(size=3, update=_cnc_changed)        # clicked, in the workpiece's own space
    zero_shift: FloatVectorProperty(
        name="Shift", size=3, unit="LENGTH", subtype="TRANSLATION", update=_cnc_changed,
        description="Moves the work zero by this much along the machine's X, Y and Z, for a zero that is "
                    "not on a corner or the centre")
    home: FloatVectorProperty(size=3)              # the X/Y/Z joint values at machine zero (G53 X0 Y0 Z0, G28)
    home_set: BoolProperty(default=False)

    # ---- rotary axes A, B, C (task 0066) ----
    a_joint: StringProperty(
        name="A", update=_rotary_changed,
        description="The rotate joint the program's A turns (4th / 5th axis, about +X), made in 4 Motion. "
                    "Empty: the machine has no A axis")
    a_reverse: BoolProperty(
        name="Reverse A", default=False, update=_rotary_changed,
        description="Tick when the program's +A turns the axis the other way than the app thinks. The app "
                    "takes + as the tool going round the part right-handed about +X (the table turns the other way). "
                    "Check shows which way it turns")
    rapid_a: FloatProperty(
        name="A rapid (°/min)", default=3600.0, min=1.0, soft_max=100000.0, precision=0, step=10000,
        update=_cnc_changed,
        description="The A axis' rapid speed in degrees per minute (MAX_VELOCITY in LinuxCNC's .ini × 60). "
                    "Sets how long G0 turns take; a feed move never turns faster")
    a_wrapped: BoolProperty(
        name="Wrapped", default=False, update=_cnc_changed,
        description="The A axis counts 0 … 360° and keeps turning (LinuxCNC WRAPPED_ROTARY): A90 turns "
                    "the + way to 90°, A-90 the - way to 90°. Off: plain degrees (A0 after A720 "
                    "turns back two turns)")
    b_joint: StringProperty(
        name="B", update=_rotary_changed,
        description="The rotate joint the program's B turns (4th / 5th axis, about +Y), made in 4 Motion. "
                    "Empty: the machine has no B axis")
    b_reverse: BoolProperty(
        name="Reverse B", default=False, update=_rotary_changed,
        description="Tick when the program's +B turns the axis the other way than the app thinks. The app "
                    "takes + as the tool going round the part right-handed about +Y (the table turns the other way). "
                    "Check shows which way it turns")
    rapid_b: FloatProperty(
        name="B rapid (°/min)", default=3600.0, min=1.0, soft_max=100000.0, precision=0, step=10000,
        update=_cnc_changed,
        description="The B axis' rapid speed in degrees per minute (MAX_VELOCITY in LinuxCNC's .ini × 60). "
                    "Sets how long G0 turns take; a feed move never turns faster")
    b_wrapped: BoolProperty(
        name="Wrapped", default=False, update=_cnc_changed,
        description="The B axis counts 0 … 360° and keeps turning (LinuxCNC WRAPPED_ROTARY): B90 turns "
                    "the + way to 90°, B-90 the - way to 90°. Off: plain degrees (B0 after B720 "
                    "turns back two turns)")
    c_joint: StringProperty(
        name="C", update=_rotary_changed,
        description="The rotate joint the program's C turns (4th / 5th axis, about +Z), made in 4 Motion. "
                    "Empty: the machine has no C axis")
    c_reverse: BoolProperty(
        name="Reverse C", default=False, update=_rotary_changed,
        description="Tick when the program's +C turns the axis the other way than the app thinks. The app "
                    "takes + as the tool going round the part right-handed about +Z (the table turns the other way). "
                    "Check shows which way it turns")
    rapid_c: FloatProperty(
        name="C rapid (°/min)", default=3600.0, min=1.0, soft_max=100000.0, precision=0, step=10000,
        update=_cnc_changed,
        description="The C axis' rapid speed in degrees per minute (MAX_VELOCITY in LinuxCNC's .ini × 60). "
                    "Sets how long G0 turns take; a feed move never turns faster")
    c_wrapped: BoolProperty(
        name="Wrapped", default=False, update=_cnc_changed,
        description="The C axis counts 0 … 360° and keeps turning (LinuxCNC WRAPPED_ROTARY): C90 turns "
                    "the + way to 90°, C-90 the - way to 90°. Off: plain degrees (C0 after C720 "
                    "turns back two turns)")
    home_rot: FloatVectorProperty(size=3)          # the A/B/C joint values (rad) at machine zero (A0 B0 C0, G28)
    kinematics: EnumProperty(
        name="Kinematics", default="PLAIN", update=_cnc_changed,
        items=[("PLAIN", "Plain", "A, B and C are just angles of the joints; the CAM post worked out X, Y and Z for the "
                                  "turned part (LinuxCNC trivkins, most 4th-axis set-ups)"),
               ("TCP", "Follows part (TCP)", "Tool follows the part: the program is written for the part as it lies at A0 B0 C0; "
                                                      "the app moves X, Y and Z so the tool tip stays on that point "
                                                      "while the table turns (LinuxCNC TCP kinematics, table side "
                                                      "only)")],
        description="How X, Y and Z go with the rotary axes: Plain (the CAM post did the maths) or Tool follows the "
                    "part (TCP) for a rotary table or trunnion")
    tools: CollectionProperty(type=FRCncTool)
    tools_index: IntProperty(name="Tool row", default=0, **_row_shows("tools", "tools_index"),
        description="Which row of the tool list is selected")
    add_kind: EnumProperty(name="Type", items=TOOL_KIND_ITEMS, default="FLAT",
                           description="The type a tool the program uses but the list does not have is added as")
    tool_lengths: BoolProperty(
        name="Tool lengths move the spindle", default=True, update=_cnc_changed,
        description="Like a tool length offset (G43): a tool that sticks out further than the one in the spindle "
                    "moves the spindle up by the difference, so every tool's tip is where the program says. Off: "
                    "every tool is shown with its tip where the spindle's tool has its tip")
    tool_table: StringProperty(
        name="Tool table", subtype="FILE_PATH", update=_cnc_table_changed, options={"PATH_SUPPORTS_BLEND_RELATIVE"},
        description="LinuxCNC's tool table (tool.tbl), optional: tool numbers, diameters and lengths. Without it "
                    "the sizes come from the tool comments at the top of the program (Fusion writes them)")
    zero_empty: PointerProperty(type=bpy.types.Object)       # the work zero marker (child of the workpiece)

    # ---- tool changes (task 0041) ----
    changer: EnumProperty(
        name="Tool change", default="MANUAL", update=_cnc_changed,
        items=[("MANUAL", "Manual", "No tool changer: at each M6 the head goes to the change position, pauses and the "
                                    "tool is swapped (optionally by a hand)"),
               ("ATC", "Carousel / umbrella", "A carousel or umbrella tool changer: the tools stand in pockets, the "
                                              "carousel turns to the right pocket, the spindle leaves the old tool "
                                              "and takes the new one"),
               ("ARM", "Double-arm", "A double-arm tool changer: the magazine turns the new tool's pot to the change "
                                     "station and tips it down, the arm grips both tools, pulls them out, turns "
                                     "180° and pushes them in. The old tool goes into the pot the new one came "
                                     "from")],
        description="How the machine changes tools at M6: by hand, with a carousel or umbrella tool changer, or with "
                    "a double-arm tool changer")
    change_mode: EnumProperty(
        name="Change position", items=CHANGE_MODE_ITEMS, default="STAY", update=_cnc_changed,
        description="Where the head goes for a manual tool change (and an ATC change without pockets): stay, lift "
                    "Z only, or go to the change position")
    change_pos: FloatVectorProperty(
        name="Change position", size=3, unit="LENGTH", subtype="TRANSLATION", update=_cnc_changed,
        description="The change position in machine coordinates (G53), like TOOL_CHANGE_POSITION in LinuxCNC's .ini. "
                    "'Axes now' takes the position the axes are at")
    carousel_joint: StringProperty(
        name="Carousel", update=_pockets_changed,
        description="The rotate joint that turns the tool carousel (made in 4 Motion). The app turns it the shortest "
                    "way to the pocket it needs. Empty: a rack, the head goes to each pocket")
    pockets: CollectionProperty(type=FRCncPocket)
    pockets_index: IntProperty(name="Tool pocket row", default=0, **_row_shows("pockets", "pockets_index"),
        description="Which row of the tool pocket list is selected")
    pocket_count: IntProperty(
        name="Pockets", default=8, min=2, max=120,
        description="How many pockets the carousel has: 'Fill the carousel' puts them evenly round its axis, "
                    "starting at pocket 1")
    pockets_reverse: BoolProperty(
        name="Number the other way", default=False,
        description="'Fill the carousel' numbers the pockets clockwise instead of counter-clockwise (seen from the "
                    "carousel's axis arrow)")
    station: IntProperty(
        name="Change station", default=1, min=1, max=999, update=_pockets_changed,
        description="The pocket that is at the spindle (where tools are swapped) when the carousel is as in the CAD "
                    "model. Usually pocket 1")
    pocket_time: FloatProperty(
        name="Turn per pocket", default=0.5, min=0.05, soft_max=3.0, unit="TIME_ABSOLUTE", update=_cnc_changed,
        description="How long the carousel takes to turn from one pocket to the next, in seconds (as on the "
                    "machine). 'Changer speed' in the step makes it faster or slower in the video")
    atc_lift: FloatProperty(
        name="Lift above pocket", default=0.1, min=0.0, soft_max=0.5, unit="LENGTH", update=_cnc_changed,
        description="How far the spindle goes up out of a pocket after leaving a tool, and comes down from to take "
                    "one")

    # ---- double-arm tool changer (task 0064) ----
    arm_slide: StringProperty()                      # the joints the app made for the arm (stroke, turn)
    arm_turn: StringProperty()
    arm_rest: FloatProperty(
        name="Rest angle", subtype="ANGLE", default=0.0, soft_min=-math.pi, soft_max=math.pi, update=_cnc_changed,
        description="Where the arm waits between tool changes, as its turn from the CAD model (0°: as in the CAD "
                    "model). After each change it waits half a turn further on, which looks the same")
    arm_grip: FloatProperty(
        name="Grip angle", subtype="ANGLE", default=math.radians(90.0), soft_min=-math.pi, soft_max=math.pi,
        update=_cnc_changed,
        description="Where the arm grips the tools, as its turn from the CAD model: one claw round the spindle's "
                    "tool, the other round the tool in the tipped pot. Read from the arm's claws when the arm is "
                    "made; type another value if it turns the wrong way")
    arm_stroke: FloatProperty(
        name="Pull-out stroke", unit="LENGTH", default=0.076, min=0.005, soft_max=0.2, update=_cnc_changed,
        description="How far the arm moves down to pull both tools out (and up to push them in). It must clear "
                    "the holder's taper and pull stud: 76 mm for BT30, 95 to 100 mm for BT40 or SK40")
    orient_angle: FloatProperty(
        name="Orient angle", subtype="ANGLE", default=0.0, update=_cnc_changed,
        description="The spindle's angle when it stops for a tool change (M19), so the holder's drive keys line up "
                    "with the arm: 0° = as in the CAD model. Only with a spindle joint")
    arm_grip_time: FloatProperty(
        name="Grip", default=0.3, min=0.02, soft_max=2.0, unit="TIME_ABSOLUTE", update=_cnc_changed,
        description="Seconds the arm takes to turn from rest onto both tools (and back after the change), as on "
                    "the machine. 'ATC speed' in the step makes it faster or slower in the video")
    arm_stroke_time: FloatProperty(
        name="Pull out", default=0.25, min=0.02, soft_max=2.0, unit="TIME_ABSOLUTE", update=_cnc_changed,
        description="Seconds the arm takes to pull both tools out (and to push them in), as on the machine")
    arm_swap_time: FloatProperty(
        name="Half turn", default=0.5, min=0.02, soft_max=3.0, unit="TIME_ABSOLUTE", update=_cnc_changed,
        description="Seconds the arm takes for its 180° turn that swaps the tools, as on the machine")
    pot_tip: BoolProperty(
        name="Pots tip down", default=False, update=_cnc_changed,
        description="Tick when the magazine's pots lie at an angle and the pot at the change station tips down "
                    "so the tool hangs parallel with the spindle. Then press 'Click the hinge'")
    pot_tip_angle: FloatProperty(
        name="Tip angle", subtype="ANGLE", default=math.radians(90.0), min=math.radians(5.0), max=math.radians(180.0),
        update=_cnc_changed,
        description="How far a pot tips down at the change station (usually 90°)")
    pot_tip_sign: FloatProperty(default=1.0)         # which way the pot joints turn to tip down (worked out)
    pot_tip_time: FloatProperty(
        name="Pot tips", default=0.4, min=0.02, soft_max=2.0, unit="TIME_ABSOLUTE", update=_cnc_changed,
        description="Seconds a pot takes to tip down (and up again), as on the machine")

    # ---- air blast (task 0039) ----
    air_on_code: IntProperty(
        name="Air on code", default=7, min=7, max=199, update=_air_changed,
        description="The M-code that switches the air on in your programs: M7 (mist) on most machines, M8 if "
                    "your machine blows air on flood, or a user code M100 to M199. The air blows from this code "
                    "to the air-off code")
    air_off_code: IntProperty(
        name="Air off code", default=9, min=7, max=199, update=_air_changed,
        description="The M-code that switches the air off: M9 on most machines (M9 always stops M7 and M8), or "
                    "a user code M100 to M199")
    air_always: BoolProperty(
        name="Air always on while the spindle turns", default=False, update=_air_changed,
        description="For programs without an air code: the air blows whenever the spindle turns (M3 / M4 until "
                    "M5)")
    air_source: EnumProperty(
        name="Air from", items=AIR_SOURCE_ITEMS, default="SPINDLE", update=_air_changed,
        description="Where the air comes out: through the spindle at the tool's tip, or from an external nozzle "
                    "part of the model")
    air_nozzle: PointerProperty(type=bpy.types.Object, update=_air_changed)
    air_nozzle_uid: StringProperty()
    air_tip: FloatVectorProperty(
        name="Nozzle tip", size=3, unit="LENGTH", subtype="TRANSLATION", update=_air_changed,
        description="Where the air comes out, in the nozzle part's own space (found from its shape or the "
                    "clicked point; change it here to move it)")
    air_dir: FloatVectorProperty(
        name="Blows towards", size=3, subtype="DIRECTION", default=(0.0, 0.0, -1.0), update=_air_changed,
        description="The way the nozzle blows, in the nozzle part's own space. Drag the ball to aim it, or press "
                    "'Aim at the workpiece'")
    air_strength: EnumProperty(
        name="Strength", items=[("SOFT", "Soft", "A light blow: dust and light chips fly, heavy ones are only "
                                                 "pushed"),
                                ("NORMAL", "Normal", "Shop air: most chips are blown off the part (nozzle within "
                                                     "about 10 cm of the cut)"),
                                ("STRONG", "Strong", "A strong blast: chips fly off the part even from a nozzle "
                                                     "15 cm away")],
        default="NORMAL", update=_air_changed,
        description="How hard the air blows. Soft moves light chips, Normal blows most chips off the part, "
                    "Strong clears it also from further away")
    air_cone: FloatProperty(
        name="Cone angle", subtype="ANGLE", default=math.radians(15), min=math.radians(3), max=math.radians(45),
        update=_air_changed,
        description="How wide the jet spreads (half of the cone's opening angle): narrow blows hard on one spot, "
                    "wide blows softer over a larger area")
    air_reach: FloatProperty(
        name="Reach", unit="LENGTH", default=0.25, min=0.02, soft_max=1.0, update=_air_changed,
        description="How far the air reaches from the nozzle. Chips further away than this are not moved")
    air_show: BoolProperty(
        name="Show air", default=False, update=_air_changed,
        description="Shows the jet as a faint cone while the air blows (in the view and in renders). Off by "
                    "default: real air cannot be seen")

    # ---- the operator at a manual tool change (task 0156) ----
    op_height: EnumProperty(name="Height", default="1.75", items=_HEIGHT_ITEMS, update=_cnc_changed,
                            description="How tall the operator who changes the tools is. Press Build & play again "
                                        "to see it")
    op_outfit: EnumProperty(
        name="Clothes", default="WORKSHOP", update=_cnc_changed,
        items=[(i, n, d, k) for k, (i, n, d) in enumerate(_pd.OUTFIT_ITEMS)],
        description="What the operator wears: workshop overalls, an offshore coverall or office clothes with a "
                    "high-visibility vest. The operator always wears work gloves")
    op_helmet: BoolProperty(name="Helmet", default=False, update=_cnc_changed,
                            description="A safety helmet on the operator's head (off: usual in a machine shop)")
    op_door: StringProperty(
        name="Door", update=_cnc_changed,
        description="The joint (made in 4 Motion) that opens the machine's door: a slide joint for a sliding door, a "
                    "rotate joint for a hinged one. The operator opens it before the change and closes it after. "
                    "Empty: the machine has no door")
    op_door_open: FloatProperty(
        name="Door opens by", unit="LENGTH", default=0.47, min=0.0, soft_max=2.0, update=_cnc_changed,
        description="How far the sliding door moves to be open (from where it is in the CAD model, which is "
                    "closed). A negative joint direction: turn the joint's arrow round in 4 Motion")
    op_door_angle: FloatProperty(
        name="Door opens by", subtype="ANGLE", default=math.radians(90.0), soft_min=-math.pi, soft_max=math.pi,
        update=_cnc_changed,
        description="How far the hinged door turns to be open (from where it is in the CAD model, which is closed)")
    op_button: BoolProperty(
        name="Press the release button", default=True, update=_cnc_changed,
        description="The operator's left hand presses the drawbar button on the head while the right hand takes the "
                    "tool out and puts the new one in. Off: the left hand stays down")


def _joint_clicked(self, context):
    """Task 0290: a joint clicked in the list shows its arrow and the parts it moves (joint_show.py)."""
    from . import joint_show
    joint_show.joint_clicked(self, context)


def _mechanism_clicked(self, context):
    from . import joint_show
    joint_show.mechanism_clicked(self, context)


def _show_joints_changed(self, context):
    """Show or hide the joints' arrows and the cylinders' pin markers. (Defined above the class that uses it:
    Blender reads the property definitions while this file is read, so a function further down is not
    there yet – that was the NameError of 0.2.19.)"""
    from . import cylinders
    show = self.show_joints
    for j in self.joints:
        if j.frame is not None:
            try:
                j.frame.hide_set(not show)
            except RuntimeError:
                pass
    cylinders.show(context.scene, show)
    from . import linkages
    linkages.show(context.scene, show)


# ---------------------------------------------------------------------------
# hoses, cables and drag chains (task 0058): parts that bend along with the motion
# ---------------------------------------------------------------------------

def _flex_changed(self, context):
    """A setting of a hose or drag chain changed: its shape is worked out again (also along a built animation)."""
    if context is None or context.scene is None or self.get("_busy"):
        return
    from . import flex
    flex.changed(context.scene, self)


def _flex_avoid_changed(self, context):
    """Avoid other parts was switched (task 0298): the parts near it are looked for again, then as any setting."""
    if context is None or context.scene is None or self.get("_busy"):
        return
    from . import flex_avoid
    flex_avoid.drop(context.scene, self)
    _flex_changed(self, context)


def _flex_length_auto_changed(self, context):
    """Automatic length was switched (task 0298): on, the length follows the route at once."""
    if context is None or context.scene is None or self.get("_busy"):
        return
    from . import flex_route
    flex_route.changed(context.scene, self)


def _flex_renamed(self, context):
    """A drawn hose or chain was renamed (task 0240): its own object and the CAD parts it replaces follow."""
    old = self.get("name_was", "")
    if old == self.name:
        return
    self["name_was"] = self.name
    if self.drawn and old:
        from . import drawn
        drawn.renamed(self, old)


# ---- task 0243: standard kinds, colours and sizes (blender/kinds.py, core/flex_kinds.py) ----
def _kind_picked(self, context):
    """A kind was picked: its look, its first colour and the standard size nearest the item's numbers."""
    if context is None or context.scene is None or self.get("_busy"):
        return
    from . import kinds
    kinds.kind_changed(context.scene, self)


def _kinds_items(*args, **kw):
    from ..core import flex_kinds
    return flex_kinds.enum_items(*args, **kw)


def _colour_items(self, context):
    from . import kinds
    return kinds.colour_items(self, context)


def _colour_get(self):
    from . import kinds
    return kinds.colour_get(self)


def _colour_set(self, value):
    from . import kinds
    kinds.colour_set(self, value)


def _size_items(self, context):
    from . import kinds
    return kinds.size_items(self, context)


def _size_get(self):
    from . import kinds
    return kinds.size_get(self)


def _size_set(self, value):
    from . import kinds
    kinds.size_set(self, value)


def _flex_edited(self, context):
    """A size number of a hose or chain changed by hand: its size is Custom now, then as any setting."""
    from . import kinds
    kinds.edited(self)
    _flex_changed(self, context)


def _cable_edited(self, context):
    """The diameter or smallest bend of a cable changed by hand: its size is Custom now, then as any setting."""
    from . import kinds
    kinds.edited(self)
    _cable_changed(self, context)
    if context is not None and context.scene is not None and not self.get("_busy") \
            and any(c.kind == "GRIP" for c in self.contacts):
        from . import grips                     # (task 0532c: its tensioners' pads close on the new diameter)
        grips.diameter_changed(context.scene, self)


def _band_picked(self, context):
    """Task 0376: an ID band colour was picked: the hose part's band numbers (its shared look draws it)."""
    if context is None or context.scene is None or self.get("_busy"):
        return
    from . import kinds
    kinds.band_changed(context.scene, self)


def _band_items():
    from ..core import flex_kinds
    return flex_kinds.band_items()


_COLOUR_TIP = "The colour of this kind. One look per kind and colour, shared by every item that has it (3 Looks shows it as a group)"
_SIZE_TIP = ("A standard size of this kind: it sets the diameter and the smallest bend at once (a chain: width, "
             "height, link length and bend radius). Custom = your own numbers; changing a number sets Custom")


class FRFlexClip(bpy.types.PropertyGroup):
    """A clip a drawn hose runs through (task 0240): the part it is on and where, in that part's own coordinates. Or
    a via point set by hand (task 0298, ``via``): carried by the two end parts, see blender/flex_route.py."""
    part: PointerProperty(type=bpy.types.Object)
    uid: StringProperty()
    point: FloatVectorProperty(size=3, default=(0.0, 0.0, 0.0))
    dir: FloatVectorProperty(size=3, default=(1.0, 0.0, 0.0))
    via: BoolProperty(default=False)
    rel: FloatVectorProperty(size=16, default=(1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1))
    weight: FloatProperty(default=0.5)


class FRFlex(bpy.types.PropertyGroup):
    """A hose, a cable or a drag chain that follows the motion (task 0058). See blender/flex.py."""
    name: StringProperty(name="Name", description="Name of this hose, cable or drag chain. Double-click to rename it",
                         update=_flex_renamed)
    # ---- drawn in the app (task 0240): ``part`` is then the app's own object (blender/drawn.py) ----
    drawn: BoolProperty(default=False)
    clips: CollectionProperty(type=FRFlexClip)             # a drawn hose: the clips it runs through, from end A on
    replaces: CollectionProperty(type=FRObjectRef)         # the simplified CAD parts it replaces (excluded meanwhile)
    replace_uids: StringProperty()
    kind: EnumProperty(name="Kind", default="HOSE",
                       items=[("HOSE", "Hose or cable", "One bendable part between two ends"),
                              ("CHAIN", "Drag chain", "An energy chain: two straight runs and a bend that rolls")])
    enabled: BoolProperty(
        name="On", default=True, update=_flex_changed,
        description="On: the part bends along with the motion. Off: it shows stiff, exactly as in the CAD file")
    part: PointerProperty(type=bpy.types.Object)           # the hose part; a chain drawn as one solid: that solid
    part_uid: StringProperty()
    links: CollectionProperty(type=FRObjectRef)            # a chain's CAD link parts, fixed end first
    link_uids: StringProperty()                            # their part IDs, one per line (model update)
    made_links: BoolProperty(default=False)                # the app draws the links (the CAD chain is one solid)
    # the two ends: the part each end sits on, and where on it (in that part's own coordinates). Hose: the point the
    # centreline ends at and the direction the hose runs there (from end A towards end B). Chain: A = the fixed end,
    # B = the moving end (its last pin).
    a_part: PointerProperty(type=bpy.types.Object)
    a_uid: StringProperty()
    a_point: FloatVectorProperty(size=3, default=(0.0, 0.0, 0.0))
    a_dir: FloatVectorProperty(size=3, default=(1.0, 0.0, 0.0))
    b_part: PointerProperty(type=bpy.types.Object)
    b_uid: StringProperty()
    b_point: FloatVectorProperty(size=3, default=(0.0, 0.0, 0.0))
    b_dir: FloatVectorProperty(size=3, default=(1.0, 0.0, 0.0))
    # chain: its own frame in a_part's coordinates (4 x 4, row by row): origin = the fixed end's pin, x = along the
    # fixed run towards the bend, y = from the fixed run to the moving run, z = across the chain
    frame: FloatVectorProperty(size=16, default=(1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1))
    # ---- standard kind, colour and size (task 0243): "NONE" = the CAD part's look, the numbers as typed ----
    hose_kind: EnumProperty(
        name="Kind", default="NONE", update=_kind_picked,
        description="What kind of hose or cable this is. It brings the look, its standard colours and sizes. "
                    "'As in the CAD file' keeps the part's own look",
        items=_kinds_items(("HYDRAULIC", "BRAIDED", "PNEUMATIC", "SLEEVE", "MACHINE", "POWER"),
                           "As in the CAD file", "The part's own look and the numbers below"))
    chain_kind: EnumProperty(
        name="Type", default="NONE", update=_kind_picked,
        description="What type of drag chain the app draws: open, closed, half-open or steel. It brings the "
                    "links' shape, the standard colours and sizes",
        items=_kinds_items(("OPEN", "CLOSED", "HALF", "STEEL"), "As drawn so far",
                           "Open links in the part's own look, the numbers below"))
    kind_colour: StringProperty(default="")
    colour: EnumProperty(name="Colour", description=_COLOUR_TIP, items=_colour_items, get=_colour_get,
                         set=_colour_set)
    size_id: StringProperty(default="")
    size: EnumProperty(name="Size", description=_SIZE_TIP, items=_size_items, get=_size_get, set=_size_set)
    # ---- task 0376 ----
    id_band: EnumProperty(
        name="ID band", default="NONE", update=_band_picked,
        description="A coloured band printed round a hydraulic hose near each end, as makers mark hoses to tell "
                    "circuits apart. It is part of the hose's look: no extra part",
        items=_band_items())
    fill_cables: BoolProperty(
        name="Cables inside", default=False, update=_flex_changed,
        description="On: the app draws a row of cables inside an open or half-open chain (or a steel one), so it "
                    "does not look empty. Off: the chain is drawn empty, for example when the CAD model has its "
                    "own cables or hoses in it. New chains start with it on")
    # ---- hose / cable ----
    length: FloatProperty(
        name="Length", unit="LENGTH", default=0.5, min=0.001, soft_max=20.0, precision=4, update=_flex_changed,
        description="How long the hose is, measured along its middle. It stays this long while the machine "
                    "moves. 'Fit to the CAD pose' puts back the length drawn in the CAD file")
    cad_length: FloatProperty(default=0.0)
    diameter: FloatProperty(
        name="Diameter", unit="LENGTH", default=0.02, min=0.0005, soft_max=0.5, precision=4, update=_flex_edited,
        description="The outside diameter of the hose. It is read from the CAD part; change it to draw a "
                    "thicker or thinner hose")
    stiffness: FloatProperty(
        name="Stiffness", default=0.6, min=0.0, max=1.0, subtype="FACTOR", update=_flex_changed,
        description="How stiff the hose is. 0 = a soft cable that hangs down, 1 = a stiff hydraulic hose that "
                    "keeps wide bends. Move it until the hose looks like the real one")
    sag: FloatProperty(
        name="Sag", default=0.5, min=0.0, max=1.0, subtype="FACTOR", update=_flex_changed,
        description="How much the hose hangs down under its own weight. 0 = no weight at all (it only bends), "
                    "1 = a heavy hose. A stiff hose sags less")
    min_radius: FloatProperty(
        name="Smallest bend", unit="LENGTH", default=0.0, min=0.0, soft_max=2.0, precision=4, update=_flex_edited,
        description="The tightest bend the hose may make, as a radius (from the hose maker's data sheet). "
                    "The hose keeps to it where it can; you get a warning when the motion forces a tighter bend. "
                    "0 = no limit")
    avoid: BoolProperty(
        name="Avoid other parts", default=False, update=_flex_avoid_changed,
        description="On: the hose stays outside the other parts near it – it lies on them and slides along, while "
                    "you move the machine and in the built animation (slower while it lies on a part). Off: it may "
                    "pass through parts")
    length_auto: BoolProperty(
        name="Automatic length", default=False, update=_flex_length_auto_changed,
        description="On: the app works out the length from the route (its ends, clips and via points) every time "
                    "you change it, long enough for the joints' travel. Off: the length stays as typed")
    # ---- drag chain ----
    pitch: FloatProperty(
        name="Link length", unit="LENGTH", default=0.04, min=0.001, soft_max=0.5, precision=4, update=_flex_edited,
        description="The length of one chain link from pin to pin. It is read from the CAD links")
    radius: FloatProperty(
        name="Bend radius", unit="LENGTH", default=0.08, min=0.001, soft_max=2.0, precision=4, update=_flex_edited,
        description="The radius of the chain's bend, measured to the links' pins. It is read from the CAD "
                    "pose; the bend keeps exactly this radius while it rolls")
    count: IntProperty(
        name="Links", default=20, min=2, soft_max=400, update=_flex_changed,
        description="How many links the chain has. Its length is this number times the link length")
    mode: EnumProperty(
        name="Upper run", default="STRAIGHT", update=_flex_changed,
        description="How the run between the bend and the moving end is drawn",
        items=[("STRAIGHT", "Straight", "The run goes straight from the bend to the moving end: a chain that "
                                         "carries itself, hangs, stands or lies on its side"),
               ("GLIDE", "Lies on the lower run", "A long chain: after the bend the run comes down and slides on "
                                                  "the run below it")])
    width: FloatProperty(
        name="Width", unit="LENGTH", default=0.06, min=0.001, soft_max=1.0, precision=4, update=_flex_edited,
        description="The width of the links the app draws (across the chain)")
    height: FloatProperty(
        name="Height", unit="LENGTH", default=0.025, min=0.001, soft_max=0.5, precision=4, update=_flex_edited,
        description="The height of the links the app draws (the thickness of one run)")
    # ---- state (written by blender/flex.py) ----
    problem: StringProperty(default="")                    # '' or the warning shown in the panel
    problem_frame: IntProperty(default=0)                  # the first frame it happens at (0 = in the pose shown)
    offset: IntProperty(default=0)                         # its first point in a frame of the shapes mesh
    points: IntProperty(default=0)                         # how many points it has there


# ---------------------------------------------------------------------------
# cables and paths (task 0078): a cable laid over rollers, sheaves and chutes, moved by one cable speed
# ---------------------------------------------------------------------------

def _cable_changed(self, context):
    """A setting of a cable changed: its path, its look and what it turns are brought up to date."""
    if context is None or context.scene is None or self.get("_busy"):
        return
    from . import paths
    paths.changed(context.scene, self)


def _cable_renamed(self, context):
    """A cable was renamed (double-click in the list): what names it by name follows (task 0160)."""
    from . import paths
    paths.cable_renamed(self.id_data, self)


def _look_changed(self, context):
    """The look changed: a served cable's band pitch starts at one metre (one turn of the spiral), not the stripe
    distance's default (task 0164); then as any cable setting."""
    if self.look == "SERVED" and abs(self.pitch - 0.5) < 1e-6 and not self.get("_busy"):
        self["_busy"] = True
        try:
            self.pitch = 1.0
        finally:
            del self["_busy"]
    _cable_changed(self, context)


def _grip_changed(self, context):
    """Task 0532c: "Grips the cable" switched: the cable is drawn with or without the grip, the pads close again."""
    if context is None or context.scene is None or self.get("_busy"):
        return
    from . import grips
    grips.toggled(context.scene, self)


def _cable_contact_changed(self, context):
    """A setting of one contact changed (turns or not): the cable it belongs to is brought up to date."""
    if context is None or context.scene is None or self.get("_busy"):
        return
    from . import paths
    paths.contact_changed(context.scene, self)


def _keep_tight_changed(self, context):
    """"Winch keeps it tight" switched: the cable speed follows the free length, or is left alone (task 0082)."""
    if context is None or context.scene is None or self.get("_busy"):
        return
    from . import paths
    paths.keep_tight_changed(context.scene, self)


class FRCableContact(bpy.types.PropertyGroup):
    """One thing a cable touches: a sheave, a roller, a chute or a bend. See blender/paths.py."""
    name: StringProperty(name="Name", description="The part the cable touches here")
    kind: EnumProperty(
        name="Kind", default="ROLLER",
        items=[("SHEAVE", "Sheave", "The cable bends round it and turns it", 0),
               ("ROLLER", "Roller", "The cable rests on it or runs past it and turns it", 1),
               ("CHUTE", "Chute", "The cable bends round it and slides over it: it does not turn", 2),
               ("BEND", "Bend", "A bend the cable was drawn with where no single part carries it", 3),
               ("GRIP", "Grip", "A tensioner whose pads hold the cable straight between its two tracks", 4)])
    part: PointerProperty(type=bpy.types.Object)           # the round part or the chute (none for a bend)
    part_uid: StringProperty()
    carrier: PointerProperty(type=bpy.types.Object)        # centre and axis are in this object's coordinates
    carrier_uid: StringProperty()                          # (a part's ID; '' when the carrier is a joint's arrow)
    centre: FloatVectorProperty(size=3, default=(0.0, 0.0, 0.0))     # a point on the axis, in the cable's plane
    axis: FloatVectorProperty(size=3, default=(0.0, 0.0, 1.0))       # unit
    radius: FloatProperty(default=0.1)                     # from the axis to the cable's middle (m)
    surface: FloatProperty(default=0.1)                    # from the axis to the surface the cable lies on (m)
    side: IntProperty(default=1)                           # +1: the cable goes round it turning about +axis; -1: about -axis
    wrap: FloatProperty(default=0.0)                       # rad, as drawn now (written by paths.py)
    wrap_cad: FloatProperty(default=-1.0)                  # rad, in the CAD pose (-1: not known): a lifted wheel and
    #                                                        a loop are measured against it
    wrap_user: BoolProperty(default=False)                 # wrap_cad was set by hand (the demo's top pulley): every
    #                                                        reading keeps it (task 0192)
    gap: FloatProperty(default=0.0)                        # m: how far the CAD cable was drawn off the surface
    s: FloatProperty(default=0.0)                          # m along the cable from its start: where the contact is
    full: BoolProperty(default=True)                       # the part is round all the way (it may turn)
    turns: BoolProperty(
        name="Turns with the cable", default=True, update=_cable_contact_changed,
        description="On: this roller or sheave turns as fast as the cable runs over it. Off: it stands still "
                    "(a fixed guide, a seized roller)")
    joint: StringProperty()                                # the rotate joint that turns it ('' = none)
    made_joint: BoolProperty(default=False)                # the app made that joint (removed with the contact)
    coupled: BoolProperty(default=False)                   # the app made that joint follow the cable
    ratio: FloatProperty(default=0.0)                      # degrees per mm of cable, with its sign
    user: BoolProperty(default=False)                      # added or changed by the user: a new reading keeps it
    note: StringProperty(default="")                       # '' or what the user should know (its own joint, a gap)
    let_go_frame: IntProperty(default=-1)                  # task 0082: from this frame on it stays where it was then
    #                                                        (in the seabed's coordinates for a cable into the sea),
    #                                                        whatever its carrier does; -1 = it stays with its carrier
    # ---- task 0532c: a GRIP (a tensioner's two tracks hold the cable straight between their pads) ----
    grips: BoolProperty(
        name="Grips the cable", default=True, update=_grip_changed,
        description="On: the tensioner's pads hold the cable straight between them, closed on its diameter, and the "
                    "tension steps there. Off: its tracks only run with the cable, the cable is drawn as if the "
                    "tensioner were not there")
    normal: FloatVectorProperty(size=3, default=(0.0, 0.0, 0.0))    # carrier coordinates: from the standing track's
    #                                                        pad faces (``centre``) towards the cable's middle
    length: FloatProperty(default=0.0)                     # m: the gripping length (the overlap of the pad rows)
    tracks: StringProperty(default="")                     # the two tracks' keys (tracks.key_of), one per line
    closes: StringProperty(default="")                     # the key of the track whose pads move ('' = both)
    squeeze: StringProperty(default="")                    # the slide joint(s) that close the pads, one per line as
    #                                                        "<joint name>|+1" or "|-1" (the way its + closes them)
    squeeze_made: BoolProperty(default=False)              # the app made that joint (removed with the grip)
    gap_cad: FloatProperty(default=0.0)                    # m: the pads' gap in the CAD pose
    swivel: StringProperty(
        name="Swivel", default="", update=_cable_contact_changed,
        description="The rotate joint of the swivel this sheave sits on (a sheave head that turns about a post). The "
                    "app turns it so the cable leaving the sheave stays in the sheave's plane, live and at Build & "
                    "play. Empty: the sheave keeps the turn its joints give it")
    # ---- task 0532g: it holds the cable's second end (blender/second_end.py) ----
    holds_at: FloatProperty(default=-1.0)                  # m paid out from which on it does (-1: it does not) …
    holds_point: FloatVectorProperty(size=3, default=(0.0, 0.0, 0.0))    # … at this place (carrier coordinates)
    holds_pull: FloatProperty(default=0.0)                 # m: the hanging cable's catenary parameter then (its pull at
    #                                                        the seabed), kept while the end goes down


def _sea_end_changed(self, context):
    """A setting of a cable's sea end changed: the touch-down is set again and the cable drawn (task 0081)."""
    if context is None or context.scene is None or self.get("_busy"):
        return
    from . import paths_sea
    paths_sea.changed(context.scene, self)


def _rider_changed(self, context):
    """A setting of a thing fitted on the cable changed: it is placed again (task 0081)."""
    if context is None or context.scene is None or self.get("_busy"):
        return
    from . import paths_sea
    paths_sea.rider_changed(context.scene, self)


class FRCableRiderPart(bpy.types.PropertyGroup):
    """One part of a thing on the cable: a segment, or the tube."""
    part: PointerProperty(type=bpy.types.Object)
    part_uid: StringProperty()
    at: FloatProperty(default=0.0)                         # m along the thing's own axis from its front end
    length: FloatProperty(default=0.0)                     # m: its length along that axis (its chord on the cable)


class FRCableRider(bpy.types.PropertyGroup):
    """A thing fitted on a cable that rides along with it (a CPS set, a bend restrictor, a pull head; task 0081)."""
    name: StringProperty(name="Name", description="Name of this thing on the cable. Double-click to rename it")
    enabled: BoolProperty(
        name="On", default=True, update=_rider_changed,
        description="On: the parts ride along the cable. Off: they stay where the CAD file has them")
    where: EnumProperty(
        name="Place", default="END", update=_rider_changed,
        description="How its place on the cable is given",
        items=[("END", "From the cable's end", "Metres from the cable's end (its end on the seabed for a cable "
                                               "into the sea), with nothing paid out"),
               ("MARK", "At a payout mark", "It passes the cable's last contact (horn, chute) when this much cable "
                                            "has been paid out")])
    at: FloatProperty(
        name="Metres", unit="LENGTH", default=5.0, soft_min=-1000.0, soft_max=10000.0, precision=2,
        update=_rider_changed,
        description="From the cable's end: how far its front end is from the cable's end (m). At a payout mark: "
                    "how much cable is paid out when its front end passes the last contact (m)")
    flip: BoolProperty(
        name="Turned round", default=False, update=_rider_changed,
        description="Turn it end for end on the cable")
    parts: CollectionProperty(type=FRCableRiderPart)
    length: FloatProperty(default=0.0)                     # m: the whole thing along its axis
    origin: FloatVectorProperty(size=3, default=(0.0, 0.0, 0.0))     # its front end in the CAD pose (cable part coords)
    axis: FloatVectorProperty(size=3, default=(1.0, 0.0, 0.0))       # its axis there, front to back (unit)
    mark: FloatProperty(default=0.0)                       # m along the cable (from its start, nothing paid out)
    note: StringProperty(default="")


def _tightest_shown(self, context):
    """Task 0532d: the ring at the tightest bend on or off (blender/cable_mark.py draws it)."""
    try:
        from . import cable_mark
        cable_mark.refresh(context)
    except Exception:                           # noqa: BLE001 - a redraw never breaks a setting
        pass


class FRCable(bpy.types.PropertyGroup):
    """A cable or wire rope on its path (task 0078). See blender/paths.py."""
    name: StringProperty(name="Name", description="Name of this cable. Double-click to rename it",
                         update=_cable_renamed)
    name_was: StringProperty(default="")                   # the name the things that name it by name know (task 0160)
    enabled: BoolProperty(
        name="On", default=True, update=_cable_changed,
        description="On: the app draws the cable on its path and it moves with the cable speed. Off: the cable "
                    "shows exactly as in the CAD file and nothing turns with it")
    part: PointerProperty(type=bpy.types.Object)           # the CAD cable (its shape is replaced by the drawn one)
    part_uid: StringProperty()
    drawn: BoolProperty(default=False)                     # task 0240: ``part`` is the app's own object (drawn.py)
    replaces: CollectionProperty(type=FRObjectRef)         # … and the simplified CAD parts it replaces
    replace_uids: StringProperty()
    joint: StringProperty()                                # the slide joint whose value is the metres paid out
    made_joint: BoolProperty(default=False)                # the app made that joint (removed with the cable)
    diameter: FloatProperty(
        name="Diameter", unit="LENGTH", default=0.05, min=0.001, soft_max=0.6, precision=4, update=_cable_edited,
        description="The outside diameter of the cable. It is read from the CAD cable; change it to draw a "
                    "thicker or thinner cable (it then lies higher or lower on its rollers)")
    cad_diameter: FloatProperty(default=0.0)
    # ---- standard kind, colour and size (task 0243): "NONE" = the look below, the numbers as typed ----
    cable_kind: EnumProperty(
        name="Kind", default="NONE", update=_kind_picked,
        description="What kind of cable this is. It brings the look, its standard colours and sizes. 'Own look' "
                    "keeps the look picked below",
        items=_kinds_items(("MACHINE", "POWER", "OFFSHORE", "ROPE", "LAND", "DATA"), "Own look",
                           "The look picked below and the numbers as typed"))
    kind_colour: StringProperty(default="")
    colour: EnumProperty(name="Colour", description=_COLOUR_TIP, items=_colour_items, get=_colour_get,
                         set=_colour_set)
    size_id: StringProperty(default="")
    size: EnumProperty(name="Size", description=_SIZE_TIP, items=_size_items, get=_size_get, set=_size_set)
    look: EnumProperty(
        name="Look", default="POWER", update=_look_changed,
        description="How the cable looks. The pattern runs along with the cable, so you see it move",
        items=[("POWER", "Power cable", "Black with yellow stripes at an angle"),
               ("SERVED", "Served cable (yarn)", "Black yarn served round the cable, with pairs of yellow marker "
                "bands, as on large export and array cables"),
               ("ROPE", "Steel wire rope", "Twisted steel strands, as on a winch"),
               ("PLAIN", "Plain", "The look the part has in 3 Looks: nothing shows the cable moving")])
    pitch: FloatProperty(
        name="Stripe distance", unit="LENGTH", default=0.5, min=0.005, soft_max=5.0, precision=4,
        update=_cable_changed,
        description="Power cable: the distance from one yellow stripe to the next along the cable. Served "
                    "cable: the length of cable for one full turn of the yellow marker lines (about 1000 mm on a real export "
                    "cable); with Rings, the distance from one pair of rings to the next. Steel wire rope: the length of "
                    "one full twist of a strand (about 6 to 7 times the diameter)")
    angle: FloatProperty(
        name="Stripe angle", subtype="ANGLE", default=math.radians(45.0), min=math.radians(5.0),
        max=math.radians(90.0), update=_cable_changed,
        description="The angle between a stripe and the cable. 90° gives rings straight round the cable. The app "
                    "takes the nearest angle that closes up round the cable")
    stripe: FloatProperty(
        name="Stripe width", subtype="FACTOR", default=0.3, min=0.05, max=0.95, update=_cable_changed,
        description="How much of the cable is yellow: 0.3 = stripes a bit under a third of the distance wide")
    # the served cable (task 0158): its yarn and its marker bands
    yarn_pitch: FloatProperty(
        name="Yarn pitch", unit="LENGTH", default=0.0025, min=0.0002, soft_max=0.02, precision=4,
        update=_cable_changed,
        description="Served cable: how far apart the yarn strands lie along the cable (2 to 3 mm on a large "
                    "export cable). Smaller gives finer grooves")
    yarn_angle: FloatProperty(
        name="Lay angle", subtype="ANGLE", default=math.radians(82.0), min=math.radians(30.0),
        max=math.radians(90.0), update=_cable_changed,
        description="Served cable: the angle between a yarn strand and the cable. Near 90° the strands go almost "
                    "straight round the cable, as on a real serving")
    yarn_color: FloatVectorProperty(
        name="Yarn colour", subtype="COLOR", size=3, min=0.0, max=1.0, default=(0.0045, 0.0045, 0.0049),
        update=_cable_changed,
        description="Served cable: the colour of the yarn. Black polypropylene by default; each strand is drawn a "
                    "little darker or lighter")
    wear: FloatProperty(
        name="Wear", subtype="FACTOR", default=0.35, min=0.0, max=1.0, update=_cable_changed,
        description="Served cable: how used the yarn looks. 0 = new and clean, 1 = dusty, with lint caught "
                    "between the strands")
    band_style: EnumProperty(
        name="Marker lines", default="SPIRAL", update=_cable_changed,
        description="Served cable: how the yellow marker lines run. A spiral goes round the whole cable in one "
                    "piece, as on a real cable. Rings are separate rings round it, as older projects have them",
        items=[("SPIRAL", "Spiral", "Continuous lines that wind round the cable, once round per Pitch of cable"),
               ("RINGS", "Rings", "Separate rings straight round the cable, one pair every Pitch of cable")])
    band_hand: EnumProperty(
        name="Hand", default="RIGHT", update=_cable_changed,
        description="Served cable: which way the spiral winds. Right hand is like a normal screw thread: held "
                    "upright, the lines on the near side lean like the middle stroke of a Z",
        items=[("RIGHT", "Right", "Like a normal screw thread"), ("LEFT", "Left", "The other way round")])
    band_count: EnumProperty(
        name="Lines", default="PAIR", update=_cable_changed,
        description="Served cable: one marker line, or two close together side by side",
        items=[("PAIR", "Two lines", "Two lines with a gap between them"),
               ("SINGLE", "One line", "One line")])
    band_width: FloatProperty(
        name="Band width", unit="LENGTH", default=0.035, min=0.002, soft_max=0.2, precision=4,
        update=_cable_changed,
        description="Served cable: how wide one marker band is along the cable (30 to 40 mm on a large "
                    "export cable)")
    band_gap: FloatProperty(
        name="Band gap", unit="LENGTH", default=0.03, min=0.0, soft_max=0.2, precision=4, update=_cable_changed,
        description="Served cable: the black gap between the two bands of a pair")
    band_color: FloatVectorProperty(
        name="Band colour", subtype="COLOR", size=3, min=0.0, max=1.0, default=(0.879, 0.546, 0.0),
        update=_cable_changed,
        description="Served cable: the colour of the painted marker bands. Traffic yellow by default")
    band_wear: FloatProperty(
        name="Paint wear", subtype="FACTOR", default=0.35, min=0.0, max=1.0, update=_cable_changed,
        description="Served cable: how worn the bands' paint is. 0 = fresh with clean edges, 1 = ragged edges, "
                    "paint gone from the grooves and smudged black in places")
    back_tension: FloatProperty(
        name="Back tension", default=2.0, min=0.0, soft_max=100.0, precision=2,
        description="The pull (kN) left in the cable on the carousel's or drum's side of the first tensioner that "
                    "grips it. The tensioners share the drop from the cable's top tension down to this evenly; "
                    "each grip's row shows what it holds. Friction on rollers and chutes is left out")
    mbr: FloatProperty(
        name="Smallest bend", unit="LENGTH", default=0.0, min=0.0, soft_max=10.0, precision=4, update=_cable_edited,
        description="The tightest bend the cable may make (its minimum bend radius, MBR), measured to the middle of "
                    "the cable; stored in metres – type it in the field 'Smallest bend', in the unit shown there. You "
                    "get a warning naming the sheave or bend that is tighter. 0 = the default, 10 times the cable's "
                    "diameter (a usual figure; type the data sheet's), on deck and in the sea alike. A wire rope is judged "
                    "by D/d instead – the sheave or drum diameter over the rope's: at least 20 on a sheave, 18 on its "
                    "drum (ISO 4308-1 / FEM 1.001, group M5, now ISO 16625)")
    still: BoolProperty(
        name="Stays as drawn", default=False, update=_cable_changed,
        description="Off: the cable follows the sheaves and chutes it lies on when they move against each other "
                    "(a sheave on a luffing frame, a chute on a tilting arm). On: it keeps the path it has in the "
                    "CAD pose whatever moves – it still runs and turns its rollers, and costs no time per frame")
    reverse: BoolProperty(
        name="Runs the other way", default=False, update=_cable_changed,
        description="Off: paying out moves the cable from its start to its end. On: from its end to its start. "
                    "Tick it when the rollers and the stripes run the wrong way")
    # the two ends. FIXED: a point on a part (``a_part``, in its coordinates). WHEEL: the cable starts on its first
    # contact (the point is in that contact's carrier's coordinates). A free end is a FIXED point on the last
    # contact's carrier, ``a_free`` metres straight on from where the cable leaves it (0 = as drawn in CAD).
    a_kind: EnumProperty(default="FIXED", items=[("FIXED", "Fixed point", ""), ("WHEEL", "On its first contact", ""),
                                                 ("SPOOL", "Comes off a drum or carousel", ""),      # (task 0080)
                                                 ("GROUND", "Lies on the ground", "")])             # (task 0870b)
    a_part: PointerProperty(type=bpy.types.Object)
    a_uid: StringProperty()
    a_point: FloatVectorProperty(size=3, default=(0.0, 0.0, 0.0))
    a_free_end: BoolProperty(default=False)                # a free end: the start touches no part
    a_free: FloatProperty(
        name="Free length at the start", unit="LENGTH", default=0.0, min=0.0, soft_max=100.0, precision=3,
        update=_cable_changed,
        description="How far the cable runs straight on before its first contact. 0 = as drawn in the CAD "
                    "file")
    # ---- task 0870b: from the ground, into the ground (blender/paths_ground.py); both ends GROUND ----
    ground: StringProperty(default="")                     # the name of its FRGroundLay: the cables that share a guide
    b_kind: EnumProperty(default="FIXED", items=[("FIXED", "Fixed point", ""), ("WHEEL", "On its last contact", ""),
                                                 ("SEA", "Hangs into the sea", ""),                # (task 0081)
                                                 ("GROUND", "Goes into the ground", "")])           # (task 0870b)
    b_part: PointerProperty(type=bpy.types.Object)
    b_uid: StringProperty()
    b_point: FloatVectorProperty(size=3, default=(0.0, 0.0, 0.0))
    b_free_end: BoolProperty(default=False)                # a free end: the end touches no part
    b_free: FloatProperty(
        name="Free length at the end", unit="LENGTH", default=0.0, min=0.0, soft_max=100.0, precision=3,
        update=_cable_changed,
        description="How far the cable runs straight on after its last contact. 0 = as drawn in the CAD "
                    "file")
    contacts: CollectionProperty(type=FRCableContact)      # in order along the cable, from its start
    contacts_index: IntProperty(name="Cable contact row", default=0, **_row_shows("contacts", "contacts_index"),
        description="Which row of the cable contact list is selected")
    # ---- a cable on a moving part (task 0082, blender/paths.py) ----
    keep_tight: BoolProperty(
        name="Winch keeps it tight", default=False, update=_keep_tight_changed,
        description="On: the cable speed pays out or hauls in just as much cable as the moving sheaves and chutes "
                    "need, so the free length stays as in the CAD file (a winch that keeps its wire tight). Its "
                    "drum and sheaves turn with it. Off: the cable speed only moves when an animation step moves it")
    sea_settle: FloatProperty(
        name="Settles in", default=4.0, min=0.0, soft_max=30.0, precision=1, unit="TIME_ABSOLUTE",
        update=_cable_changed,
        description="A cable into the sea: how long the stretch that is let go takes to sink onto the seabed and lie "
                    "there (seconds). 0 = it stays where it was let go, also when that is above or in the seabed")
    a_let_go_frame: IntProperty(default=-1)                # task 0082: the start stays where it was from this frame on
    b_let_go_frame: IntProperty(default=-1)                # … the end (-1 = it stays with its part)
    # ---- state (written by blender/paths.py) ----
    problem: StringProperty(default="")                    # '' or the warning shown in the panel
    problem_frame: IntProperty(default=0)                  # the first frame it happens at (0 = in the pose shown)
    length: FloatProperty(default=0.0)                     # of the drawn path, m
    moving: BoolProperty(default=False)                    # its contacts move against each other: a shape per frame
    shapes: PointerProperty(type=bpy.types.Object)         # the hidden mesh holding its points (frames x points)
    # ---- the sea end (task 0081, blender/paths_sea.py): the cable hangs from its last contact into the sea ----
    sea_mode: EnumProperty(
        name="Touch-down", default="LAYBACK", update=_sea_end_changed,
        description="How the app finds where the cable touches the seabed",
        items=[("LAYBACK", "Layback", "You type how far behind the last contact (horn, chute, sheave) the cable "
                                      "touches the seabed; the app works out the tension"),
               ("TENSION", "Bottom tension", "You type the cable's pull along the seabed and its weight in water; "
                                             "the app works out where it touches down")])
    sea_layback: FloatProperty(
        name="Layback", unit="LENGTH", default=30.0, min=0.5, soft_max=500.0, precision=2, update=_sea_end_changed,
        description="How far behind the last contact the cable touches the seabed, measured flat. 26 to 39 m "
                    "(85 to 130 ft) is usual in 20 to 50 m (65 to 165 ft) of water")
    sea_tension: FloatProperty(
        name="Bottom tension", default=10.0, min=0.01, soft_max=500.0, precision=2, update=_sea_end_changed,
        description="The cable's pull where it lies on the seabed, in kN. More tension: a flatter curve and the "
                    "touch-down further behind the vessel")
    sea_weight: FloatProperty(
        name="Weight in water", default=0.0, min=0.0, soft_max=1000.0, precision=1, update=_sea_end_changed,
        description="What one metre of cable weighs in water, in kg/m. 0 = worked out from the diameter (about "
                    "38 kg/m for a 200 mm power cable)")
    sea_depth: FloatProperty(
        name="Water depth", unit="LENGTH", default=0.0, min=0.0, soft_max=500.0, precision=2,
        update=_sea_end_changed,
        description="From the water's surface down to the seabed this cable lies on (m). 0 = the sea's own water "
                    "depth (5 Scene & Render > Background & surroundings); any other number is this cable's own "
                    "seabed, and the sea's rows say so")
    sea_laid: FloatProperty(
        name="Already on the seabed", unit="LENGTH", default=60.0, min=0.0, soft_max=2000.0, precision=1,
        update=_sea_end_changed,
        description="How much cable already lies on the seabed behind the touch-down, in the pose where you set "
                    "the touch-down (m). Its end lies still on the seabed while more is paid out")
    sea_speed: EnumProperty(
        name="Vessel speed", default="LAY", update=_sea_end_changed,
        description="How fast the vessel sails while it lays the cable. The seabed and the cable on it move aft "
                    "under the vessel at this speed",
        items=[("LAY", "With the lay", "The vessel moves as fast as the cable is paid out: the touch-down stays in "
                                       "the same place behind the vessel"),
               ("WEATHER", "Vessel speed of Weather & time", "The vessel's own speed, the one the wake shows: 5 "
                                                              "Scene & Render > Vessel at work (Ahead at the vessel "
                                                              "speed of Weather & time, on or off; Still: 0) and its "
                                                              "steps in 6 Animation. The touch-down moves further "
                                                              "back or nearer when it differs from the lay speed")])
    sea_was: StringProperty(default="")                    # b_kind before the sea end (put back when it is removed)
    # task 0531 / 0536d: sea_layback_m, sea_depth_m, sea_laid_m, mbr_m – shown in the user's units (units_fields)
    sea_mark: FloatProperty(default=0.0)                   # metres along the cable (from its start, nothing paid out)
    #                                                        of the cable's end lying on the seabed
    sea_start: FloatVectorProperty(size=3, default=(0.0, 0.0, 0.0))   # that end, in the seabed's coordinates (m)
    sea_dir: FloatVectorProperty(size=3, default=(-1.0, 0.0, 0.0))    # the way the cable is laid (seabed coords)
    sea_info: StringProperty(default="")                   # JSON: layback, angle, tensions … of the pose shown
    riders: CollectionProperty(type=FRCableRider)          # things fitted on the cable (CPS sets, bend restrictors)
    riders_index: IntProperty(name="Rider row", default=0, **_row_shows("riders", "riders_index"),
        description="Which row of the rider list is selected")
    # task 0532d: the bend and the pull along the whole cable (blender/lay_stations.py)
    along_info: StringProperty(default="")                 # JSON (derived): the tightest bend over the last Build or
    #                                                        the pose shown, the stations under the MBR (lay_stations)
    show_tightest: BoolProperty(
        name="Show where", default=True, update=_tightest_shown,
        description="Shows a ring round the cable where it bends tightest, red when that is tighter than its smallest "
                    "bend. Only while the fold 'Along the cable' is open")
    # ---- task 0532g: its second end comes off the drum or carousel (blender/second_end.py) ----
    a_off_at: FloatProperty(default=-1.0)                  # metres paid out when it comes off (-1: never)
    lower_ahead: BoolProperty(
        name="Vessel goes on by itself", default=True, update=_cable_changed,
        description="On: while the held end goes down, the app moves the vessel on just as far as it takes to keep the "
                    "cable's pull at the seabed as it was – no pile, no cable too short. Off: you do it with a step for "
                    "the cable speed. Grey when the cable's Vessel speed comes from Weather & time and the vessel "
                    "sails: the seabed then moves with the clock")


# ---------------------------------------------------------------------------
# drums and carousels (task 0080): the cable comes off a spool layer by layer. See blender/spool.py.
# ---------------------------------------------------------------------------

def _spool_changed(self, context):
    """A setting of a drum or carousel changed: its tables, its drawn rope and the cable's start follow."""
    if context is None or context.scene is None or self.get("_busy"):
        return
    from . import spool
    spool.changed(context.scene, self)


class FRSpoolFollower(bpy.types.PropertyGroup):
    """A joint that follows where the cable leaves the spool (a level wind, a loading arm, a guide swivel)."""
    joint: StringProperty(name="Joint", description="The joint that follows the layer")
    mode: EnumProperty(
        name="Follows", default="ACROSS", update=_spool_changed,
        description="How this joint follows where the cable leaves the drum or carousel: along the drum (a level "
                    "wind), an arm swinging over the coil, or a guide turning along the turn",
        items=[("ACROSS", "Across the drum", "A slide along the drum: it keeps in line with the wrap being paid out "
                                             "(a level wind), going back and forth layer by layer"),
               ("ARM", "Arm over the coil", "A turn about an axis beside the spool: the arm swings so its guide stays "
                                            "over the turn being paid out (a loading arm or arch)"),
               ("ALONG", "Along the turn", "A turn about an upright axis at the guide: it keeps the guide lined up "
                                           "with the turn the cable lifts off (a guide's swivel)")])
    point: FloatVectorProperty(size=3, default=(0.0, 0.0, 0.0))     # ARM: the point kept over the turn (spool frame)
    note: StringProperty(default="")


def _spool_renamed(self, context):
    """A drum or carousel was renamed (double-click in the list): what it drew and the tables it wrote follow
    (task 0174)."""
    from . import spool
    spool.renamed(self.id_data, self)


class FRSpool(bpy.types.PropertyGroup):
    """A drum or carousel the cable comes off (task 0080). See blender/spool.py."""
    name: StringProperty(name="Name", description="Name of this drum or carousel. Double-click to rename it",
                         update=_spool_renamed)
    name_was: StringProperty(default="")                   # the name its drawn objects and tables know (task 0174)
    enabled: BoolProperty(
        name="On", default=True, update=_spool_changed,
        description="On: the cable comes off the drum or carousel layer by layer, and the drum or carousel turns "
                    "with the cable speed. Off: the coil shows as in the CAD file and nothing turns with it")
    kind: EnumProperty(name="Kind", default="DRUM",
                       items=[("DRUM", "Drum", "A winch or reel drum: the wraps lie side by side along it"),
                              ("CAROUSEL", "Carousel", "A turntable with a coil: flat layers, one on top of the other")])
    cable: StringProperty(name="Cable", description="The cable that comes off it (4 Motion > Cables and paths)")
    part: PointerProperty(type=bpy.types.Object)           # the part clicked (barrel / turntable)
    part_uid: StringProperty()
    coil: PointerProperty(type=bpy.types.Object)           # the CAD coil or wire on the drum (its shape is replaced)
    coil_uid: StringProperty()
    owner: PointerProperty(type=bpy.types.Object)          # what the rope is drawn on: the coil, or one the app made
    joint: StringProperty()                                # the rotate joint that turns it
    made_joint: BoolProperty(default=False)
    # the spool's numbers in its joint's arrow coordinates (z = the turning axis), metres
    r1: FloatProperty(name="First layer radius", unit="LENGTH", default=0.1, min=0.001, precision=4,
                      update=_spool_changed,
                      description="Drum: from the axis to the middle of the cable on the first layer. Read "
                                  "from the barrel; a new cable diameter moves it with the barrel. It cannot be "
                                  "smaller than half the cable's diameter")
    barrel: FloatProperty(default=0.0)                     # the barrel's surface radius (task 0492; 0 = not stored yet)
    r1_was: FloatProperty(default=0.0)                     # the r1 the barrel was stored for (a typed r1 differs)
    a_lo: FloatProperty(default=-0.2)
    a_hi: FloatProperty(default=0.2)
    r_max: FloatProperty(default=1.0)
    pitch: FloatProperty(name="Groove pitch", unit="LENGTH", default=0.0, min=0.0, precision=4,
                         update=_spool_changed,
                         description="Drum: the distance from one wrap to the next along the drum. 0 = the cable's "
                                     "diameter x 1.06 (a usual spiral groove). A Lebus pitch under 1.01 x the diameter "
                                     "is warned about: the wraps lean in the crossovers and come closer than the cable")
    r_in: FloatProperty(name="Inner radius", unit="LENGTH", default=0.3, min=0.001, precision=4, update=_spool_changed,
                        description="Carousel: from the axis to the middle of the innermost turn")
    r_out: FloatProperty(name="Outer radius", unit="LENGTH", default=0.8, min=0.001, precision=4,
                         update=_spool_changed,
                         description="Carousel: from the axis to the middle of the outermost turn")
    a_bot: FloatProperty(default=0.0)
    a_top: FloatProperty(default=1.0)
    other_side: BoolProperty(
        name="First layer from the other side", default=False, update=_spool_changed,
        description="Drum: off = the first layer starts at the flange the arrow points away from, on = at the other "
                    "flange. Carousel: off = the first layer starts at the core, on = at the rim")
    hand: IntProperty(default=1)                           # +1: the wraps turn about +axis from the anchor outwards
    zsign: IntProperty(default=1)                          # -1: the spool frame's z is the joint arrow's -z
    leave: FloatVectorProperty(size=3, default=(1.0, 0.0, 0.0))   # where the CAD cable leaves it (spool frame)
    phase: FloatProperty(default=0.0)                      # rad: the wound path's turn so it leaves where CAD drew it
    wound: FloatProperty(
        name="Wound at the start", default=10.0, min=0.0, soft_max=100000.0, precision=1, step=100,
        update=_spool_changed,
        description="How much cable is on the drum or carousel when the cable speed's joint is at 0, in m. Read from "
                    "where the CAD cable leaves it; type another length to start with more or less")
    wound_user: BoolProperty(default=False)                # typed: a new reading keeps it
    groove: EnumProperty(
        name="Grooves", default="SPIRAL", update=_spool_changed,
        description="How the drum is grooved: Spiral – one helical groove, the wraps side by side; Lebus – parallel "
                    "grooves with two crossovers per turn. The wraps follow the grooves",
        items=[("SPIRAL", "Spiral groove", "One helical groove: each wrap a little further along than the last"),
               ("LEBUS", "Lebus", "Parallel grooves with two crossovers per turn: the wraps step half a groove there")])
    crossover: FloatProperty(name="Crossover", subtype="ANGLE", default=0.6108652, min=0.05, max=1.5,
                             update=_spool_changed,
                             description="Lebus: how much of a turn one crossover takes (usually 30° to 40°)")
    fleet_limit: FloatProperty(
        name="Fleet angle warning", subtype="ANGLE", default=0.02617994, min=0.0, max=0.5, update=_spool_changed,
        description="A warning when the cable runs to its first sheave at more than this angle from square to the "
                    "drum, at either flange (1.5° is a usual limit for grooved drums). 0 = no warning")
    followers: CollectionProperty(type=FRSpoolFollower)
    followers_index: IntProperty(name="Follower row", default=0, **_row_shows("followers", "followers_index"),
        description="Which row of the follower list is selected")
    q: FloatVectorProperty(size=3, default=(1.0, 0.0, 0.0))  # where the cable runs to from the spool (spool frame,
    #                                                        CAD pose): its first contact's far end, or its end
    q_on: StringProperty(default="")                       # the object that carries that point
    removed: StringProperty(default="")                    # JSON: the cable's contacts on the spool, taken off
    group_was: StringProperty(default="")                  # the coil part's manual group before the look's
    # ---- state (written by blender/spool.py) ----
    problem: StringProperty(default="")
    layer: IntProperty(default=0)                          # the layer the cable leaves from (1 = the first)
    layers: IntProperty(default=0)                         # how many layers it holds
    on_spool: FloatProperty(default=0.0)                   # m on it now
    capacity: FloatProperty(default=0.0)                   # m it holds when full
    fleet_lo: FloatProperty(default=0.0)
    fleet_hi: FloatProperty(default=0.0)


# ---------------------------------------------------------------------------
# cables from the ground, into the ground (task 0870b): the cables that go down one guide. See blender/paths_ground.py.
# ---------------------------------------------------------------------------

def _lay_changed(self, context):
    """A setting of cables that go into the ground changed: they are worked out again, all that share the guide."""
    if context is None or context.scene is None or self.get("_busy"):
        return
    from . import paths_ground
    paths_ground.changed(context.scene, self)


def _lay_movers(self, context, text):
    """What can move the machine: the drives and the joints its guide rides on."""
    from . import paths_ground
    return paths_ground.mover_names(getattr(context, "scene", None), self)


class FRGroundRow(bpy.types.PropertyGroup):
    """One cable's place in the guide."""
    cable: StringProperty()


class FRGroundLay(bpy.types.PropertyGroup):
    """Cables that lie on the ground before a machine, run over it and go down one guide into the ground."""
    name: StringProperty(default="")
    guide: PointerProperty(type=bpy.types.Object)
    guide_uid: StringProperty()
    entry: FloatVectorProperty(size=3, default=(0.0, 0.0, 0.0))      # the middle of the guide's top, in the guide's own numbers
    mouth: FloatVectorProperty(size=3, default=(0.0, 0.0, 0.0))      # the middle of the slot's bottom where they come out
    guide_box: FloatVectorProperty(size=6, default=(0.0,) * 6)       # the guide's box when it was clicked (its own numbers)
    radius: FloatProperty(default=0.0)                               # of the arc at its foot, read from it (0: as the cables bend)
    mover: StringProperty(
        name="Machine moves by", default="", update=_lay_changed, search=_lay_movers,
        description="The drive or the joint that moves the machine over the ground. Empty: the app takes the one its guide and "
                    "its wheels ride on")
    width: FloatProperty(
        name="Guide width", unit="LENGTH", default=0.5, min=0.01, soft_max=2.0, precision=3, update=_lay_changed,
        description="How wide the guide is inside, across the way the machine drives. The cables lie beside each other in it; "
                    "what does not fit goes on top")
    depth_from: EnumProperty(
        name="Depth", default="TOOL", update=_lay_changed,
        items=[("TOOL", "From the machine", "The cables lie as deep as the guide's foot goes: they follow it when it is lowered "
                                            "or raised", 0),
               ("TYPED", "Typed", "The cables lie at the depth you type, wherever the guide's foot is", 1)],
        description="How deep the cables lie in the ground")
    depth: FloatProperty(
        name="Depth", unit="LENGTH", default=1.5, min=0.0, soft_max=10.0, precision=2, update=_lay_changed,
        description="From the ground as it was down to the bottom of the slot the cables lie on")
    ahead: FloatProperty(
        name="Lies ahead", unit="LENGTH", default=0.0, min=0.0, soft_max=1000.0, precision=1, update=_lay_changed,
        description="How far the cables lie on the ground before the machine at the first picture. 0 = as far as the machine "
                    "drives and on: you never see their ends. When they run out, their ends go over the machine into the ground")
    behind: FloatProperty(
        name="Lies behind", unit="LENGTH", default=20.0, min=0.0, soft_max=1000.0, precision=1, update=_lay_changed,
        description="How far the cables lie in the ground behind the machine already at the first picture. 0 = the machine starts "
                    "there with their ends in its guide")
    pickup: FloatProperty(
        name="Leaves the ground", unit="LENGTH", default=0.0, min=0.0, soft_max=50.0, precision=1, update=_lay_changed,
        description="How far before the first wheel the cables come up from the ground. 0 = worked out from the wheel's height and "
                    "how far the cable bends")
    draw_from: EnumProperty(
        name="Gives way", default="AHEAD", update=_lay_changed,
        items=[("AHEAD", "Before the machine", "The cable on the ground before the machine is drawn in or given back; what lies in "
                                               "the ground stays still", 0),
               ("BEHIND", "Behind the machine", "The cable in the slot is drawn along; what lies before the machine stays still", 1)],
        description="Which side gives cable when the guide goes deeper or the machine takes a bend")
    arrange: EnumProperty(
        name="In the guide", default="BESIDE", update=_lay_changed,
        items=[("BESIDE", "Beside each other", "In as few layers as fit in the guide's width", 0),
               ("OVER", "On top of each other", "One above the other", 1)],
        description="How the cables lie in the guide and in the slot")
    gap: FloatProperty(
        name="Gap", unit="LENGTH", default=0.01, min=0.0, soft_max=0.5, precision=3, update=_lay_changed,
        description="The room between two cables in the guide and in the slot")
    own_order: BoolProperty(
        name="Own order", default=False, update=_lay_changed,
        description="Off: the cables lie in the guide as they come from their wheels, so none crosses another. On: in the order of "
                    "the list; move one with the arrows")
    order: CollectionProperty(type=FRGroundRow)            # left to right (or bottom to top), as the machine drives
    order_index: IntProperty(name="Cable in the guide", default=0, min=0,
                             description="Which cable of the list is chosen")
    # ---- state (written by blender/paths_ground.py) ----
    problem: StringProperty(default="")                    # why they cannot be laid ('' = they can)
    notes: StringProperty(default="")                      # JSON (derived): what is worth knowing, a sentence each


# ---------------------------------------------------------------------------
# the app's own ship (task 0837b): her paint and set-up. See blender/ship.py and core/ship_setup.py.
# ---------------------------------------------------------------------------

from ..core import ship_setup as _ship_core  # noqa: E402
from . import ship as _ship  # noqa: E402


def _ship_scene(self, context):
    return self.id_data, self.id_data.fresing


def _ship_look_changed(self, context):
    _ship.changed(*_ship_scene(self, context))


def _ship_scheme_changed(self, context):
    _ship.scheme_changed(*_ship_scene(self, context))


def _ship_colour_changed(self, context):
    _ship.colour_changed(*_ship_scene(self, context))


def _ship_logo_changed(self, context):
    _ship.logo_changed(*_ship_scene(self, context))


def _ship_colour(key: str):
    label, tip = next((lb, t) for k, lb, t in _ship_core.PAINTS if k == key)
    return FloatVectorProperty(name=label, subtype="COLOR", size=3, min=0.0, max=1.0,
                               default=_ship_core.TODAY[key], update=_ship_colour_changed,
                               description=f"{tip}. Wear, rust and salt stay on any colour")


def _ship_choice(key: str, name: str, tip: str):
    items = [(i, label, t, "NONE", n) for i, n, label, t in _ship_core.CHOICES[key]]
    return EnumProperty(name=name, description=tip, items=items, default=items[0][0], update=_ship_look_changed)


class FRShipLook(bpy.types.PropertyGroup):
    """How the ship of the Vessel deck and the Harbour quay is painted and set up (task 0837b)."""
    scheme: EnumProperty(name="Paint scheme", default="BLUE", items=_ship.SCHEME_ITEMS, update=_ship_scheme_changed,
                         description="How the ship is painted: ready schemes as seen offshore, or your brand kit's colours. "
                                     "Change any colour below; it is then called Own colours")
    hull: _ship_colour("hull")
    boot: _ship_colour("boot")
    under: _ship_colour("under")
    house: _ship_colour("house")
    deck: _ship_colour("deck")
    funnel: _ship_colour("funnel")
    band: _ship_colour("band")
    crane: _ship_colour("crane")
    gear: _ship_colour("gear")
    logo: BoolProperty(name="Logo on her side", default=False, update=_ship_logo_changed,
                       description="Puts the brand kit's logo on both sides of the hull and on the funnels. The picture is kept in "
                                   "the project. Nothing to tick when the brand kit has no logo")
    ship_name: StringProperty(name="Name", default=_ship_core.NAME, maxlen=40, update=_ship_look_changed,
                              description="Her name on the bow and the stern, in capitals (18 letters at most). The names that come "
                                          "with the app are invented. Empty: no name")
    port: StringProperty(name="Home port", default=_ship_core.PORT, maxlen=40, update=_ship_look_changed,
                         description="The town under her name on the stern. Empty: none")
    own_length: BoolProperty(name="Own length", default=False, update=_ship_look_changed,
                             description="Off: the ship is as long as the machine on her deck or the quay needs. On: as long as you "
                                         "set it, but never shorter than the machine needs")
    length: FloatProperty(name="Length", default=80.0, min=_ship_core.LENGTH_MIN, max=_ship_core.LENGTH_MAX, step=100,
                          precision=0, update=_ship_look_changed,
                          description="Her length over all, 40 to 160 m. Her width follows from it")
    house_at: _ship_choice("house_at", "House", "Where the house with the bridge stands")
    helideck: BoolProperty(name="Helideck", default=False, update=_ship_look_changed,
                           description="A helicopter deck on legs over the bow or the house. Needs a ship of 60 m or more")
    crane_n: _ship_choice("crane_n", "Deck cranes", "The ship's own folding cranes at the side of the working deck")
    edge: _ship_choice("edge", "Deck's edge", "What closes the working deck at the sides")
    cargo_rail: BoolProperty(name="Cargo rail", default=False, update=_ship_look_changed,
                             description="A heavy rail of steel tubes inside the deck's edge that keeps the cargo off the side")
    boats: _ship_choice("boats", "Lifeboats", "The boats the ship carries for her crew")
    funnels: _ship_choice("funnels", "Funnels", "The shape of the funnels")
    keep_paint: BoolProperty(name="Random keeps the paint", default=False,
                             description="On: Random leaves the colours, the logo and the name as they are")
    keep_setup: BoolProperty(name="Random keeps the set-up", default=False,
                             description="On: Random leaves the length, the house, the cranes and all else built on her as they are")


# ---------------------------------------------------------------------------
# tracks and belts (task 0079): a chain of CAD links, pads and plates runs round its wheels. See blender/tracks.py.
# ---------------------------------------------------------------------------

def _track_changed(self, context):
    """A setting of a track changed (on/off, speed, direction): its parts and wheels follow at once."""
    if context is None or context.scene is None or self.get("_busy"):
        return
    from . import tracks
    tracks.changed(context.scene, self)


def _track_joints(self, context, edit_text):
    """The joints a track can run on: slide joints, and the rotate joints of its own wheels."""
    scene = context.scene if context is not None else None
    if scene is None:
        return []
    own = {w.joint for w in self.wheels}
    out = []
    for j in scene.fresing.joints:
        if j.kind == "SLIDE" or j.name in own:
            if not edit_text or edit_text.lower() in j.name.lower():
                out.append(j.name)
    return out


def _track_drives(self, context, edit_text):
    """The joints a track can follow (task 0529): every turning and slide joint but its own speed joint."""
    scene = context.scene if context is not None else None
    if scene is None:
        return []
    out = []
    for j in scene.fresing.joints:
        if j.kind in ("ROTATE", "SLIDE") and j.name != self.joint:
            if not edit_text or edit_text.lower() in j.name.lower():
                out.append(j.name)
    return out


class FRTrackWheel(bpy.types.PropertyGroup):
    """One wheel of a track: a sprocket, idler or roller. See blender/tracks.py."""
    name: StringProperty(name="Name", description="The wheel's part")
    part: PointerProperty(type=bpy.types.Object)
    part_uid: StringProperty()
    joint: StringProperty()                                # the rotate joint that turns it
    made_joint: BoolProperty(default=False)                # the app made that joint (removed with the track)
    coupled: BoolProperty(default=False)                   # the app made that joint follow the track's speed
    radius: FloatProperty(default=0.0)                     # m: the chain's pitch line round it (or to the run it touches)
    side: IntProperty(default=1)                           # +1: inside the loop
    wrapped: BoolProperty(default=True)                    # the chain bends round it (False: it only touches)
    wrap: FloatProperty(default=0.0)                       # rad the chain lies on it
    rate: FloatProperty(default=0.0)                       # rad about the loop's normal per metre of chain
    ratio: FloatProperty(default=0.0)                      # as its coupling has it: ° per mm (or turns per turn)
    note: StringProperty(default="")


# ---------------------------------------------------------------------------
# tracks and digging chains the app makes itself (task 0868b). See blender/chain_make.py.
# ---------------------------------------------------------------------------

def _chain_track(self):
    """The track these settings belong to."""
    s = self.id_data.fresing
    return next((t for t in s.tracks if t.make == self), None)


def _chain_changed(self, context):
    """A size or the kind of a made chain changed: it is drawn again at once."""
    if context is None or self.get("_busy"):
        return
    from . import chain_make
    item = _chain_track(self)
    if item is not None:
        chain_make.rebuild(self.id_data, item)


def _chain_kind_changed(self, context):
    """Another kind of shoe: its grousers get the height that kind has."""
    if context is None or self.get("_busy"):
        return
    self["height"] = 0.0
    _chain_changed(self, context)


def _chain_speed_changed(self, context):
    """Its Run motor steps run at the new speed."""
    if context is None or self.get("_busy"):
        return
    from . import ops_tracks
    item = _chain_track(self)
    if item is not None:
        ops_tracks.speed_to_steps(self.id_data, item)


class FRChainMake(bpy.types.PropertyGroup):
    """How a track or digging chain the app makes looks (task 0868b); ``on`` False = a track of CAD links."""
    on: BoolProperty(default=False)
    what: EnumProperty(items=[("TRACK", "Track", "", 0), ("CHAIN", "Digging chain", "", 1)], default="TRACK")
    kind: EnumProperty(
        name="Shoes", default="TRIPLE", update=_chain_kind_changed,
        description="What the track's shoes look like. Pick one: the track is drawn with it at once",
        items=[("SINGLE", "Single grouser", "Steel shoes with one high bar each: soft ground, much grip", 0),
               ("DOUBLE", "Double grouser", "Steel shoes with two bars each", 1),
               ("TRIPLE", "Triple grouser", "Steel shoes with three low bars each: excavators, most machines", 2),
               ("FLAT", "Flat pads", "Flat shoes without bars: hard floors and roads", 3),
               ("RUBBER", "Rubber track", "One rubber belt with lugs in a chevron", 4)])
    width: FloatProperty(
        name="Width", unit="LENGTH", default=0.0, min=0.0, soft_min=0.02, soft_max=5.0, precision=1,
        update=_chain_changed,
        description="How wide the shoes, or the digging chain's bars and teeth, are. 0 = what fits the wheels")
    shoe: FloatProperty(
        name="Shoe length", unit="LENGTH", default=0.0, min=0.0, soft_min=0.01, soft_max=1.0, precision=1,
        update=_chain_changed,
        description="How long one shoe or link is, from pin to pin. The app takes the nearest length that gives whole "
                    "links round the loop and whole teeth on the sprocket. 0 = what fits the wheels")
    height: FloatProperty(
        name="Height", unit="LENGTH", default=0.0, min=0.0, soft_max=0.5, precision=1, update=_chain_changed,
        description="How far the grousers or lugs stand out of the shoe, or the teeth out of the digging chain. 0 = what "
                    "fits its length")
    pattern: EnumProperty(
        name="Teeth", default="LMR", update=_chain_changed,
        description="Where the teeth stand, one link after the other",
        items=[("LMR", "Left, middle, right", "One link cuts left, the next in the middle, the next right", 0),
               ("SPIRAL", "One by one", "One tooth a link, each a step further across", 1),
               ("V", "V shape", "From the middle to both sides", 2),
               ("FULL", "All across", "Every link has teeth over the whole width", 3)])
    scraper: IntProperty(
        name="Scraper bar every", default=6, min=0, max=100, update=_chain_changed,
        description="A bar over the whole width that carries the soil out, on every so many links. 0 = none")
    rollers: BoolProperty(
        name="Rollers", default=True, update=_chain_changed,
        description="On: the app makes the rollers the chain runs over between the wheels. Untick it when your model has "
                    "its own")
    sprocket: BoolProperty(
        name="Sprocket teeth", default=True, update=_chain_changed,
        description="On: the drive wheel gets teeth that fit between the links. Untick it when your wheel has its own")
    swap: BoolProperty(
        name="Sprocket at the other end", default=False, update=_chain_changed,
        description="Puts the sprocket of a track made from a block at its other end")
    speed: FloatProperty(
        name="Speed", unit="VELOCITY", default=0.5, soft_min=-5.0, soft_max=10.0, precision=2,
        update=_chain_speed_changed,
        description="How fast the chain runs. 'Add a Run motor step' uses it, and the Run motor steps this chain has "
                    "follow it. Minus: backwards")
    block: PointerProperty(type=bpy.types.Object)          # the plain part it stands in for
    # ---- state (written by blender/chain_make.py) ----
    boom: StringProperty(default="")                       # the slide joint that makes the loop longer
    shapes: PointerProperty(type=bpy.types.Object)         # the hidden shapes object
    state: StringProperty(default="")                      # JSON: the wheels / the block as read, the loop's lengths
    teeth: IntProperty(default=0)                          # links round the sprocket
    reach: FloatProperty(default=0.0)                      # m: pin line to the outermost point
    problem: StringProperty(default="")


class FRTrack(bpy.types.PropertyGroup):
    """A track or belt: a chain of CAD links (with pads, plates) running round its wheels (task 0079)."""
    name: StringProperty(name="Name", description="Name of this track. Double-click to rename it")
    enabled: BoolProperty(
        name="On", default=True, update=_track_changed,
        description="On: the links, pads and plates run round the wheels with the speed joint and the wheels turn "
                    "with them. Off: they show exactly as in the CAD file and stand still")
    joint: StringProperty(
        name="Speed", update=_track_changed, search=_track_joints,
        description="The joint the track runs with: a cable's joint (metres of cable), any slide joint (metres of "
                    "chain) or the joint of one of its own wheels (the chain runs as that wheel turns). Animate that "
                    "joint, for example with a Run motor step in 6 Animation")
    made_joint: BoolProperty(default=False)                # the app made the speed joint (removed with the track)
    flip: FloatProperty(default=1.0)                       # +1 / -1: the way that moves the pads with the cable (found)
    drive: StringProperty(
        name="Follows", update=_track_changed, search=_track_drives,
        description="A joint the track follows instead of its speed joint: a drive sprocket's motor or any turning "
                    "joint (the chain runs its radius times the turn), a cable's joint (the chain runs with its "
                    "pay-out) or a slide joint. Empty: the track runs on its speed joint")
    drive_radius: FloatProperty(
        name="Radius", unit="LENGTH", default=0.0, min=0.0, soft_max=2.0, precision=1, update=_track_changed,
        description="The radius of the sprocket on the joint it follows, used when that joint turns none of the "
                    "track's own wheels: the chain runs this far for each radian of turn. Press 'From wheel' to take "
                    "the selected wheel's")
    drive_flip: FloatProperty(default=1.0)                 # +1 / -1: a followed cable's way past the loop (found)
    reverse: BoolProperty(
        name="Runs the other way", default=False, update=_track_changed,
        description="Off: the pads on the run nearest the cable move with the cable (or along the slide joint). "
                    "On: the other way round. Tick it when the pads run the wrong way")
    wheels: CollectionProperty(type=FRTrackWheel)
    wheels_index: IntProperty(name="Wheel row", default=0, **_row_shows("wheels", "wheels_index"),
        description="Which row of the wheel list is selected")
    key: StringProperty()                                  # what its parts and app-made joints are tagged with
    chain_uid: StringProperty()                            # the link that was clicked
    rider_uids: StringProperty()                           # the pads / plates that were clicked, one per line
    # ---- state (written by blender/tracks.py) ----
    carrier: PointerProperty(type=bpy.types.Object)        # the loop's coordinates: the first wheel's joint arrow
    loop: PointerProperty(type=bpy.types.Object)           # the hidden loop table "FR track loop <name>"
    run: PointerProperty(type=bpy.types.Object)            # "FR track run <name>": one point per part, its place now
    normal: FloatVectorProperty(size=3, default=(0.0, 1.0, 0.0))  # the loop's normal, carrier coordinates
    pitch: FloatProperty(default=0.0)                      # m
    links: IntProperty(default=0)
    parts: IntProperty(default=0)                          # links + riders that move
    length: FloatProperty(default=0.0)                     # of the loop in metres of chain
    chain_length: FloatProperty(default=0.0)               # links x pitch
    data: StringProperty(default="")                       # JSON: each part's name, ID, phase c0, local matrix
    problem: StringProperty(default="")
    notes: StringProperty(default="")                      # what Add track had to say, one per line
    make: PointerProperty(type=FRChainMake)                # task 0868b: how the app makes this one (``on``)


# ---------------------------------------------------------------------------
# way covers (task 0034): telescopic covers follow one slide axis
# ---------------------------------------------------------------------------

def _waycover_changed(self, context):
    """Travel, direction, counting or the axis changed: made sections get their new shares at once."""
    if context is None or context.scene is None:
        return
    from . import waycover
    waycover.refresh(context.scene)


class FRWayCoverSection(bpy.types.PropertyGroup):
    name: StringProperty(name="Name", description="Name of this way cover section. Double-click to rename it")
    joint: StringProperty()                                # the slide joint made for it ('' until Make it)
    parts: CollectionProperty(type=FRObjectRef)            # chosen parts, until the section is made
    carriage: BoolProperty(default=False)                  # task 0035: parts of the carriage itself (last section,
    #                                                        share 1, no joint of its own; ``parts`` stay)
    uids: StringProperty()                                 # the carriage parts' IDs, one per line (model update)


class FRWayCover(bpy.types.PropertyGroup):
    name: StringProperty(name="Name", default="Way cover",
                         description="Name of this way cover, for example 'X left' and 'X right'. Double-click to "
                                     "rename it")
    axis: StringProperty(
        name="Axis", update=_waycover_changed,
        description="The slide joint (the machine axis) the covers follow. Pick it from the list, or make one "
                    "from the selected parts with 'Make one from the selection'")
    sections: CollectionProperty(type=FRWayCoverSection)
    sections_index: IntProperty(name="Way-cover section row", default=0, **_row_shows("sections", "sections_index"),
        description="Which row of the way-cover section list is selected")
    total: FloatProperty(
        name="Total length of movement", unit="LENGTH", default=0.5, min=0.0, soft_max=5.0, update=_waycover_changed,
        description="How far the axis moves in all. The sections share it out. 'Read from the axis' "
                    "takes it from the axis limits")
    drawn_at: FloatProperty(
        name="Drawn at", unit="LENGTH", default=0.0, soft_min=-5.0, soft_max=5.0, update=_waycover_changed,
        description="The axis position the covers were drawn at in the CAD file (0 = the axis zero). At this "
                    "position every section stays exactly where CAD put it. 'Read from the axis' takes the "
                    "axis' current value")
    flip: BoolProperty(
        name="Flip", default=False, update=_waycover_changed,
        description="The covers open the other way round: use this when they slide against the axis' direction")
    housing_counts: BoolProperty(
        name="Fixed housing counts as a section", default=False, update=_waycover_changed,
        description="Tick this when the first section is the housing on the fixed side (it never moves): the "
                    "others then share the travel in one step less. Off: the sections are the moving covers")


def _clash_row_picked(self, context):
    """Click a row of 6 Animation > Clash check: go to its deepest frame, select both parts, show them red."""
    if self.get("_quiet") or context is None or context.scene is None:
        return
    from . import clash
    clash.show_row(context, context.scene, self.rows_index)


class FRClashRow(bpy.types.PropertyGroup):
    """One clash (or near miss) the clash check found (task 0065)."""
    kind: EnumProperty(items=[("CLASH", "Clash", ""), ("NEAR", "Near miss", ""),
                              ("MODEL", "In the model itself", "")], default="CLASH")   # MODEL: task 0378
    part_a: StringProperty()             # object names
    part_b: StringProperty()
    label_a: StringProperty()            # the names as the tree shows them
    label_b: StringProperty()
    frame_from: IntProperty()
    frame_to: IntProperty()
    deep: FloatProperty()                # the moment of the deepest overlap (a frame, maybe between two)
    depth: FloatProperty()               # m inside each other (a near miss: the gap)
    pairs: IntProperty(default=1)        # task 0425: MODEL rows grouped by name pair – the group's size on its deepest
                                         # row, 0 on the group's other rows


class FRClash(bpy.types.PropertyGroup):
    """6 Animation > Clash check (task 0065): settings and the last result (kept with the project)."""
    depth: FloatProperty(
        name="Clash depth", unit="LENGTH", default=0.0005, min=0.00001, soft_max=0.01, precision=2,
        description="Two parts count as a clash when they go further into each other than this. Parts that "
                    "already touch or overlap in the CAD model (a pin in its bore) only count when they go this "
                    "much deeper than at the first frame")
    use_near: BoolProperty(
        name="Warn about near misses", default=False,
        description="Also list parts that come closer than the distance on the right without touching (they were "
                    "further apart at the first frame). Then press Check for clashes again")
    near_distance: FloatProperty(
        name="Closer than", unit="LENGTH", default=0.005, min=0.0001, soft_max=0.05, precision=1,
        description="A near miss: two parts come closer than this without touching. Used when 'Warn about near "
                    "misses' is ticked")
    check_hoses: BoolProperty(
        name="Check hoses", default=True,
        description="Also list a hose or cable of 4 Motion > Hoses and drag chains that goes further into a part than "
                    "the clash depth, with the frames. Every hose is checked against the parts near it, except the "
                    "parts its ends and clips sit on. Then press Check for clashes again")
    model_overlaps: BoolProperty(
        name="Overlaps in the model itself", default=False,
        description="Also list parts that stand still against each other but are drawn into each other in the CAD "
                    "model (deeper than the clash depth), once per pair, in the list 'In the model itself'. A part "
                    "that turns in place (a roller) is always compared with what it sits on. Touching faces and bolts "
                    "or screws in their holes are not listed. Then press Check for clashes again")
    in_model: IntProperty(default=0)     # overlaps in the model itself found (task 0378)
    model_every: BoolProperty(
        name="Every pair", default=False,
        description="List every pair of parts drawn into each other on its own. Off: one row per two part names "
                    "(\"HEB 300 × DECK PLATE: 28 pairs\"), the deepest pair first – click it to see that pair")
    rows: CollectionProperty(type=FRClashRow)
    rows_index: IntProperty(
        name="Clash row", default=-1, update=_clash_row_picked,
        description="Click a row: the time line goes to the moment the two parts are deepest in each other, both "
                    "are selected and shown red, and the view zooms to them")
    checked: BoolProperty(default=False)
    clashes: IntProperty(default=0)      # all clashes found (the list keeps the first 200)
    near_misses: IntProperty(default=0)
    anim: StringProperty()               # the animation that was checked
    signature: StringProperty()          # fingerprint of its built keys (clash.build_signature)
    seconds: FloatProperty()             # how long the check took
    moments: IntProperty()               # frames and moments between frames looked at


@_one_rebake
def _vessel_changed(self, context):
    """5 Scene & Render > Vessel motion (task 0085): the rig follows (cheap when nothing changed)."""
    if context is None or context.scene is None:
        return
    from . import vessel_motion
    try:
        vessel_motion.changed(context.scene)
    except Exception as exc:                 # never break the UI over a preview update
        print("Fresing Render: vessel motion update failed:", exc)


@_one_rebake
def _vessel_sea_changed(self, context):
    """On/off and the heading change the swell: the sea is built again (then the rig follows)."""
    if context is None or context.scene is None:
        return
    from . import vessel_motion
    try:
        vessel_motion.changed(context.scene, sea=True)
    except Exception as exc:
        print("Fresing Render: vessel motion update failed:", exc)


@_one_rebake
def _vessel_work_changed(self, context):
    """5 Scene & Render > Vessel at work (task 0154): channels, steer joints and maybe the sea follow."""
    if context is None or context.scene is None:
        return
    from . import vessel_work
    try:
        vessel_work.changed(context.scene)
    except Exception as exc:                 # never break the UI over a preview update
        print("Fresing Render: vessel at work update failed:", exc)
    if len(context.scene.fresing.cables):       # a cable into the sea sails at this speed (task 0192)
        from . import paths_sea
        try:
            paths_sea.weather_changed(context.scene)
        except Exception as exc:
            print("Fresing Render: seabed update failed:", exc)


@_one_rebake
def _ship_changed(self, context):
    """A vessel's size, bow or what goes along changed (task 0839b): its rig follows."""
    if context is None or context.scene is None:
        return
    from . import vessel_motion
    try:
        vessel_motion.changed(context.scene)
    except Exception as exc:                 # never break the UI over a preview update
        print("Fresing Render: the vessels could not follow:", exc)


def _ship_line_changed(self, context):
    """A vessel's line or speed changed (task 0839b): it is sailed at the next Build & play."""
    if context is None or context.scene is None:
        return
    from . import vessel_sail
    vessel_sail.line_changed(context.scene)


def _vessel_trail_changed(self, context):
    """Vessel at work > More > Trail from current (task 0403): only the sea's wake is built again."""
    if context is None or context.scene is None:
        return
    from . import surroundings
    s = context.scene.fresing
    try:
        if s.live_update and surroundings.wanted(s):
            surroundings.ensure(context.scene, s)
    except Exception as exc:                 # never break the UI over a preview update
        print("Fresing Render: wake update failed:", exc)


def _wake_trail_changed(self, context):
    """Vessel at work > Trail (task 0838b): a number the water reads – nothing is built again, a built animation stays."""
    if context is None or context.scene is None:
        return
    from . import wake
    try:
        wake.sync(context.scene)
    except Exception as exc:                 # never break the UI over a preview update
        print("Fresing Render: wake update failed:", exc)


def _vessel_work_layout_changed(self, context):
    """A thruster's kind or joints changed: the sea's jets are worked out again."""
    if context is None or context.scene is None:
        return
    from . import vessel_work
    try:
        vessel_work.changed(context.scene, layout=True)
    except Exception as exc:
        print("Fresing Render: vessel at work update failed:", exc)


class FRVesselThruster(bpy.types.PropertyGroup):
    """A propeller of the vessel (task 0154): its joint, its kind, its steer joint."""
    name: StringProperty(name="Name", description="The thruster's name (from its joint)")
    joint: StringProperty(name="Propeller", update=_vessel_work_layout_changed,
                          description="The joint that turns the propeller (a rotate joint; tick Motor on it in "
                                      "4 Motion so it turns without end)")
    kind: EnumProperty(
        name="Kind", default="AZIMUTH", update=_vessel_work_layout_changed,
        description="What kind of thruster this is: it decides where its jet goes",
        items=[("AZIMUTH", "Azimuth", "A propeller in a pod or nozzle under the hull that steers all the way round "
                                      "on its own joint (azimuth thruster)"),
               ("TUNNEL", "Tunnel", "A propeller in a tunnel across the hull: it pushes water to port or to "
                                    "starboard (bow or stern thruster)"),
               ("SHAFT", "Shaft", "A fixed propeller on a shaft: it only pushes the vessel ahead")])
    steer: StringProperty(name="Steer joint", update=_vessel_work_layout_changed,
                          description="Azimuth: the joint that turns the thruster about its upright axis. Its CAD "
                                      "position (0) must push the vessel ahead (the propeller's jet goes aft)")
    rpm: FloatProperty(name="Full speed", default=60.0, min=0.0, soft_max=600.0, precision=0,
                       update=_vessel_work_changed,
                       description="How fast the propeller turns at full power, in turns per minute of the video. "
                                   "Real propellers turn faster, but then they flicker in a video: 30 to 120 look "
                                   "right")
    reverse: BoolProperty(name="Turns the other way", default=False, update=_vessel_work_changed,
                          description="On: the propeller's joint turns the other way round (tick it when the "
                                      "propeller turns backwards in the video)")


class FRVesselWork(bpy.types.PropertyGroup):
    """5 Scene & Render > Vessel at work (task 0154): what the vessel does, and its thrusters."""
    mode: EnumProperty(
        name="The vessel", default="AHEAD", update=_vessel_work_changed,
        description="What the vessel does: the propellers turn, the water shows a wake, a bow wave or the thrusters' "
                    "jets. A Vessel at work step in 6 Animation changes it during a video",
        items=[("STILL", "Still", "Lies still: the propellers stop, no wake, no jets"),
               ("AHEAD", "Ahead", "Sails ahead at the vessel speed: the propellers push, a wake trails behind the "
                                  "stern, a bow wave at the stem (0 knots: lies still)"),
               ("DP", "Sideways", "Pushed sideways by its thrusters (DP, holding or shifting its place): tunnel "
                                  "thrusters and azimuths push to one side, white jets beside the hull"),
               ("TURN", "Turning", "Turns on the spot: the bow thrusters push one way, the stern thrusters the other")])
    side: EnumProperty(
        name="To", default="STBD", update=_vessel_work_changed,
        description="Sideways: where the vessel is pushed to. Turning: where the bow turns to",
        items=[("PORT", "Port", "To port (left, seen from the stern looking to the bow)"),
               ("STBD", "Starboard", "To starboard (right, seen from the stern looking to the bow)")])
    thrust: FloatProperty(name="Thrust", default=0.6, min=0.0, max=1.0, subtype="FACTOR",
                          update=_vessel_work_changed,
                          description="How hard the thrusters push (1 = full power): the propellers' speed and the "
                                      "size of the jets follow it")
    thrusters: CollectionProperty(type=FRVesselThruster)
    thrusters_index: IntProperty(name="Thruster row", default=0, **_row_shows("thrusters", "thrusters_index"), description="The vessel's propellers and thrusters")
    trail_from: FloatProperty(
        name="Trail from current", default=0.5, min=0.0, soft_max=3.0, step=10, precision=2, unit="VELOCITY",
        update=_vessel_trail_changed,
        description="On an ocean type with a current: from this current on, a vessel lying still shows a faint trail "
                    "of foam drifting downstream from its stern. Raise it to keep a still vessel's water clean; "
                    "lower it to show the trail in a weaker current")
    trail: FloatProperty(
        name="Trail", default=100.0, min=0.0, max=200.0, subtype="PERCENTAGE", precision=0,
        update=_wake_trail_changed,
        description="How long the water shows where the vessel sailed. 100% is as at sea: white water for about half a "
                    "minute, milky turquoise for a few minutes, a calm lane for about ten. Lower it for a short trail, "
                    "0% for none; it also works after Build animation")


class FRVesselStill(bpy.types.PropertyGroup):
    """A subassembly that keeps its place while the vessel moves (task 0085)."""
    uid: StringProperty()                # part ID (stays right through a model update)
    label: StringProperty()              # its name, as the tree shows it
    mode: EnumProperty(
        name="Keeps", default="STILL", update=_vessel_changed,
        description="How this subassembly keeps its place while the vessel moves",
        items=[("STILL", "Still", "Stays where it is in the world: no heave, pitch or roll (a motion-compensated "
                                  "gangway, or a hook that holds its place)"),
               ("LEVEL", "Level", "Stays level: roll and pitch are taken out, it still rises and falls with the "
                                  "vessel")])


class FRShipPoint(bpy.types.PropertyGroup):
    """A point of a vessel's line (task 0839b), on the water."""
    at: FloatVectorProperty(name="Place", size=2, unit="LENGTH", default=(0.0, 0.0), update=_ship_line_changed,
                            description="Where the point lies on the water, in the scene's own x and y")
    use_speed: BoolProperty(name="Own speed", default=False, update=_ship_line_changed,
                            description="On: the vessel passes this point at the speed below. Off: whatever the points "
                                        "before and after it give")
    speed: FloatProperty(name="Speed", default=8.0, min=0.0, soft_max=30.0, max=80.0, precision=1,
                         update=_ship_line_changed,
                         description="Speed over the ground at this point (knots). Used when 'Own speed' is on")
    stop: BoolProperty(name="Stop here", default=False, update=_ship_line_changed,
                       description="The vessel slows down, comes to a standstill at this point and then goes on")
    stop_time: FloatProperty(name="Lies still for", default=10.0, min=0.0, soft_max=120.0, precision=1, unit="TIME_ABSOLUTE",
                             update=_ship_line_changed,
                             description="How long the vessel lies still at this point before it goes on (seconds)")
    astern: BoolProperty(name="Astern from here", default=False, update=_ship_line_changed,
                         description="From this point on the vessel goes stern first, until a point where this is off")


class FRShip(bpy.types.PropertyGroup):
    """One vessel of the scene (task 0839b, ``blender/vessel_sail.py``): what it is and the line it sails."""
    uid: StringProperty()                    # its own id: what belongs to it says this (never shown)
    name: StringProperty(name="Name", default="Vessel", description="The vessel's name in the list")
    own: BoolProperty()                      # the scene's own vessel: the Vessel deck and the pivot picked belong to it
    kind: StringProperty(name="Kind", default="", update=_ship_changed,
                         description="What kind of vessel this is. Empty: worked out from its size")
    auto_size: BoolProperty(
        name="Size from the model", default=True, update=_ship_changed,
        description="On: length and beam are measured where the hull meets the water. Off: type them in")
    length: FloatProperty(
        name="Length", default=80.0, min=2.0, soft_max=300.0, unit="LENGTH", precision=1, update=_ship_changed,
        description="Length of this vessel, bow to stern. Used when 'Size from the model' is off")
    beam: FloatProperty(
        name="Beam", default=18.0, min=0.5, soft_max=60.0, unit="LENGTH", precision=1, update=_ship_changed,
        description="Width of this vessel. Used when 'Size from the model' is off")
    roll_period: FloatProperty(
        name="Roll period", default=11.0, min=5.0, max=25.0, precision=1, update=_ship_changed,
        description="Seconds a work vessel of 28 m beam takes to roll from one side to the other and back; a narrower "
                    "vessel rolls quicker by itself")
    bow_turn: FloatProperty(
        name="Turn the bow", default=0.0, min=-math.pi, max=math.pi, subtype="ANGLE", precision=0, update=_ship_changed,
        description="The bow is taken as the narrower end of the hull. 180° when it is the other end; any other angle "
                    "turns it by that much, anticlockwise seen from above")
    turn_radius: FloatProperty(
        name="Turning radius", default=0.0, min=0.0, soft_max=1000.0, unit="LENGTH", precision=0,
        update=_ship_line_changed,
        description="The tightest turn this vessel sails. 0: a usual one for its length")
    top_speed: FloatProperty(
        name="Top speed", default=0.0, min=0.0, soft_max=40.0, max=120.0, precision=1, update=_ship_line_changed,
        description="The fastest this vessel goes through the water (knots). 0: no limit")
    spin: FloatProperty(
        name="Turns on the spot", default=0.0, min=0.0, soft_max=0.1, max=1.0, subtype="ANGLE", precision=1,
        update=_ship_line_changed,
        description="How far its thrusters turn it in one second while it lies still. 0: no thrusters")
    sails: BoolProperty(
        name="Sails along its line", default=True, update=_ship_line_changed,
        description="On: Build & play lets this vessel sail along its line. Off: it stays where it lies")
    points: CollectionProperty(type=FRShipPoint)
    points_index: IntProperty(name="Point row", default=0, description="The points of this vessel's line")
    speed: FloatProperty(
        name="Speed", default=8.0, min=0.1, soft_max=30.0, max=80.0, precision=1, update=_ship_line_changed,
        description="Speed over the ground along the line (knots), where no point has its own")
    wait: FloatProperty(
        name="Starts after", default=0.0, min=0.0, soft_max=60.0, precision=1, unit="TIME_ABSOLUTE", update=_ship_line_changed,
        description="Seconds of the animation before this vessel starts along its line")
    begins: EnumProperty(
        name="Begins", default="STANDING", update=_ship_line_changed,
        description="What the vessel does before its first point",
        items=[("STANDING", "Lying still", "It lies still at its first point, then gets going"),
               ("SAILING", "Sailing", "It is already sailing when it comes to its first point")])
    ends: EnumProperty(
        name="Ends", default="STANDING", update=_ship_line_changed,
        description="What the vessel does at its last point",
        items=[("STANDING", "Lying still", "It slows down and lies still at its last point"),
               ("SAILING", "Sailing on", "It sails straight on past its last point")])
    # measured where the hull meets the water, in the coordinates of its first model (worked out, never typed)
    m_root: StringProperty()                 # the part id of that model
    m_mid: FloatVectorProperty(size=3)       # the hull's middle at the water
    m_bow: FloatVectorProperty(size=3)       # the direction of its bow
    m_length: FloatProperty()
    m_beam: FloatProperty()


class FRShipThing(bpy.types.PropertyGroup):
    """The user's own choice which vessel a model goes along with (task 0839b)."""
    uid: StringProperty()                    # part id of the model's root (stays right through a model update)
    label: StringProperty()                  # its name
    ship: StringProperty()                   # the vessel's uid, or "ASHORE": it stands still


class FRVessel(bpy.types.PropertyGroup):
    """5 Scene & Render > Vessel motion (task 0085): the model and the deck move with the sea."""
    enabled: BoolProperty(
        name="Vessel motion", default=False, update=_vessel_sea_changed,
        description="The machine, the vessel deck and the props heave, pitch and roll gently with the sea, while "
                    "the sea, the sky and the camera stay put. Play the time line to see it. Works with the Open sea "
                    "and the Vessel deck")
    strength: FloatProperty(
        name="Strength", default=100.0, min=0.0, max=200.0, subtype="PERCENTAGE", precision=0,
        update=_vessel_changed,
        description="How much the vessel moves: 100% is the sea state's own motion, 0% holds it still, 200% "
                    "doubles it")
    heading: EnumProperty(
        name="Heading", default="BOW", update=_vessel_sea_changed,
        description="Where the waves come from, seen from the vessel. Beam seas roll it the most, head and "
                    "following seas make it pitch",
        items=[(k, v[0], v[2]) for k, v in vessel_core.HEADINGS.items()])
    auto_size: BoolProperty(
        name="Size from the model", default=True, update=_vessel_changed,
        description="On: the vessel's length and beam come from the Vessel deck (or, on the Open sea, from the "
                    "model's size). Off: type them in. A long vessel ignores short waves")
    length: FloatProperty(
        name="Length", default=124.0, min=5.0, soft_max=300.0, unit="LENGTH", precision=0, update=_vessel_changed,
        description="Length of the vessel, bow to stern. Used when 'Size from the model' is off")
    beam: FloatProperty(
        name="Beam", default=28.0, min=2.0, soft_max=60.0, unit="LENGTH", precision=0, update=_vessel_changed,
        description="Width of the vessel. Used when 'Size from the model' is off")
    roll_period: FloatProperty(
        name="Roll period", default=11.0, min=5.0, max=25.0, precision=1, update=_vessel_changed,
        description="Seconds the vessel takes to roll from one side to the other and back. Most work vessels: "
                    "10 to 12 s. A longer period rolls slower")
    pivot_mode: EnumProperty(
        name="Turns about", default="AUTO", update=_vessel_changed,
        description="The point the vessel turns about",
        items=[("AUTO", "Auto", "At the waterline under the middle of the vessel (on the Open sea: under the "
                                "middle of the model)"),
               ("PICK", "Picked point", "A point you clicked with 'Pick'")])
    pivot: FloatVectorProperty(name="Pivot", size=3, unit="LENGTH", default=(0.0, 0.0, 0.0), update=_vessel_changed,
                               description="The point the vessel turns about (picked in the view)")
    still: CollectionProperty(type=FRVesselStill)
    still_index: IntProperty(name="Still part row", default=0, **_row_shows("still", "still_index"), description="Subassemblies that keep their place while the vessel moves")
    ships: CollectionProperty(type=FRShip)       # task 0839b: empty = one vessel that lies where it is, as before
    ships_index: IntProperty(name="Vessel row", default=0, description="The vessels of this scene")
    belongs: CollectionProperty(type=FRShipThing)
    others: EnumProperty(
        name="Everything else", default="STILL", update=_ship_changed,
        description="What a model or prop does that stands on no vessel and was given to none",
        items=[("STILL", "Stands still", "It stays where it is: a quay, a turbine, a buoy"),
               ("NEAREST", "Goes with the nearest vessel", "It moves with the vessel it is nearest to")])


def _floats_changed(self, context):
    """5 Scene & Render > Let it float (task 0840b): the thing lies in the water as it is set now."""
    if context is None or context.scene is None:
        return
    from . import floaters
    try:
        floaters.changed(context.scene)
    except Exception as exc:                 # never break the UI over a preview update
        print("Fresing Render: what floats was not updated:", exc)


class FRFloater(bpy.types.PropertyGroup):
    """One thing that floats (task 0840b, ``blender/floaters.py``)."""
    key: StringProperty()                # which rig is its own ("FR float …")
    obj: PointerProperty(type=bpy.types.Object)
    uid: StringProperty()                # its part ID (stays right through a model update); '' = a prop
    name: StringProperty()               # its name in the list
    weight_mode: EnumProperty(
        name="Weight", default="AUTO", update=_floats_changed,
        description="Where its weight comes from",
        items=[("AUTO", "From its material", "Its size times what its material weighs (3 Looks). A prop for scale has the "
                                             "weight of the real one"),
               ("TYPED", "Typed", "You type the weight: use it for a thing that is drawn solid but hollow in reality, or "
                                  "one with something in it")])
    weight: FloatProperty(
        name="Weight", default=1000.0, min=0.01, soft_max=100000.0, unit="MASS", precision=1, update=_floats_changed,
        description="Its weight with everything in it. The line below says how deep it lies then")
    watertight: BoolProperty(
        name="Watertight", default=False, update=_floats_changed,
        description="On: no water gets inside – everything its outside closes in keeps it up (a container with its doors "
                    "shut, a tank, a pontoon). Off: only what is drawn as solid material does")
    start: EnumProperty(
        name="Starts", default="WATER", update=_floats_changed,
        description="Where it is when the film begins",
        items=[("WATER", "In the water", "It floats from the first picture on, where it stands now"),
               ("RELEASE", "Let go later", "It first goes with what carries it – a crane's hook, the deck, its own steps. "
                                           "At the moment you type it is let go: it falls or slides in and floats")])
    release: FloatProperty(
        name="Let go at", default=5.0, min=0.0, soft_max=120.0, precision=2, unit="TIME_ABSOLUTE", update=_floats_changed,
        description="The moment of the film it is let go, in seconds. Before it, it moves with what carries it")
    line: FloatProperty(
        name="Line", default=0.0, min=0.0, soft_max=100.0, unit="LENGTH", precision=1, update=_floats_changed,
        description="A line that keeps it near its place, like a buoy's: it drifts no farther than this. 0: it drifts "
                    "freely with the wind and the waves. The line itself is not drawn")


class FRFloating(bpy.types.PropertyGroup):
    """5 Scene & Render > Let it float (task 0840b)."""
    items: CollectionProperty(type=FRFloater)
    index: IntProperty(name="Floating thing", default=0, **_row_shows("floating", "index"),
                       description="The things that float. A click shows a thing's settings below")
    wet: BoolProperty(
        name="Foam and wet band", default=True, update=_floats_changed,
        description="A small ring of foam round each thing and a dark, wet band just above the water. Left out by itself "
                    "with more than 20 things")


_TP_TOOL_ITEMS = []                      # kept: Blender needs the strings of dynamic items to stay alive


def _toolpath_tool_items(self, context):
    """The tool list's rows a toolpath can be made with (task 0029), as menu items; '0' = none."""
    from ..core import toolpath as tp_core
    out = [("0", "None", "No tool: this pass is left out", 0)]
    scene = getattr(context, "scene", None) if context is not None else None
    rows = list(scene.fresing.cnc.tools) if scene is not None and hasattr(scene, "fresing") else []
    seen = set()
    for r in rows:
        if r.number <= 0 or r.number in seen or r.kind not in tp_core.KINDS:
            continue
        seen.add(r.number)
        d = r.diameter * 1000
        kind = {"FLAT": "flat", "BALL": "ball", "BULL": "bull-nose", "FACE": "face mill"}[r.kind]
        text = f"T{r.number} {r.name or ''}".strip() if r.name else f"T{r.number} Ø{d:g} {kind}"
        out.append((str(r.number), text, f"T{r.number}: {kind} Ø{d:g} mm", r.number))
    _TP_TOOL_ITEMS[:] = out
    return _TP_TOOL_ITEMS


class FRToolpath(bpy.types.PropertyGroup):
    """4 Motion > Milling > Make a toolpath (task 0029): the settings and the last result."""
    rough_tool: EnumProperty(
        name="Roughing tool", items=_toolpath_tool_items,
        description="The tool that takes most of the block away, level by level (a flat or bull-nose end mill, or a "
                    "face mill). Pick it from the tool list (4 Motion > CNC machine > Tools). None: no roughing")
    finish_tool: EnumProperty(
        name="Finishing tool", items=_toolpath_tool_items,
        description="The tool that cuts the part to size in parallel lines over its whole top (a ball or bull-nose "
                    "end mill gives smooth slopes and domes; a flat end mill flat faces). None: no finishing")
    leave: FloatProperty(
        name="Leave stock", unit="LENGTH", default=0.0003, min=0.0, soft_max=0.003, precision=2,
        description="How much material roughing leaves on the part for the finishing tool to take off")
    step_down: FloatProperty(
        name="Step-down", unit="LENGTH", default=0.003, min=0.0001, soft_max=0.02, precision=1,
        description="How deep the roughing tool cuts in one level. The flat faces of the part get a level of "
                    "their own, so pocket floors and the tops of bosses are roughed evenly")
    stepover: FloatProperty(
        name="Stepover", subtype="PERCENTAGE", default=50.0, min=5.0, max=95.0,
        description="Roughing: how far apart the lines are, as a share of the tool's diameter. A flat finishing "
                    "tool uses it too")
    scallop: FloatProperty(
        name="Scallop height", unit="LENGTH", default=0.00001, min=0.000001, soft_max=0.0005, precision=3,
        description="Finishing with a ball or bull-nose end mill: how high the ridges between two lines may be. "
                    "The lines are set this close together. Smaller is smoother and takes longer")
    angle: FloatProperty(
        name="Pass direction", subtype="ANGLE", default=0.0, min=-math.pi, max=math.pi,
        description="The direction of the lines, from the program's +X axis (0° = along X, 90° = along Y)")
    detail: EnumProperty(
        name="Detail", default="NORMAL",
        description="How closely the finishing lines follow the part. Fewer moves cut faster in the view; the "
                    "tool never goes into the part at any of them",
        items=[("DRAFT", "Draft", "Quickest: finishing lines at least as far apart as a 0.04 mm scallop, points 0.5 mm "
                                  "apart along them, kept within 0.05 mm"),
               ("NORMAL", "Normal", "Points 0.25 mm apart along the finishing lines, kept within 0.03 mm"),
               ("FINE", "Fine", "Points 0.12 mm apart along the finishing lines, kept within 0.01 mm: smoothest, most "
                                "moves")])
    material: EnumProperty(
        name="Stock material", default="AUTO",
        description="Sets the spindle speeds and feeds when they are left at 0",
        items=[("AUTO", "From the stock", "Read from the stock's material in 3 Looks and its name"),
               ("ALU", "Aluminium", "300 m/min, a chip of 0.6 % of the diameter per tooth"),
               ("STEEL", "Steel", "120 m/min, a chip of 0.4 % of the diameter per tooth"),
               ("POM", "POM / plastic", "250 m/min, a chip of 0.8 % of the diameter per tooth")])
    rough_rpm: FloatProperty(
        name="Roughing speed (rpm)", default=0.0, min=0.0, soft_max=40000.0, precision=0, step=10000,
        description="Spindle speed of the roughing tool in turns per minute. 0: worked out from the stock material "
                    "and the tool's diameter")
    rough_feed: FloatProperty(
        name="Roughing feed (mm/min)", default=0.0, min=0.0, soft_max=20000.0, precision=0, step=10000,
        description="Feed of the roughing tool in mm per minute (ramps go at half of it). 0: worked out from the "
                    "speed, the flutes and the stock material")
    finish_rpm: FloatProperty(
        name="Finishing speed (rpm)", default=0.0, min=0.0, soft_max=40000.0, precision=0, step=10000,
        description="Spindle speed of the finishing tool in turns per minute. 0: worked out")
    finish_feed: FloatProperty(
        name="Finishing feed (mm/min)", default=0.0, min=0.0, soft_max=20000.0, precision=0, step=10000,
        description="Feed of the finishing tool in mm per minute. 0: worked out")
    coolant: EnumProperty(
        name="Coolant", default="FLOOD",
        description="What the program switches on while the tools cut. The coolant and air blast settings of 4 "
                    "Motion > CNC machine show it",
        items=[("NONE", "None", "No coolant code in the program"),
               ("FLOOD", "Flood (M8)", "M8: coolant floods the tool"),
               ("MIST", "Mist (M7)", "M7: a mist of coolant"),
               ("AIR", "Air blast", "The air-on code set in 4 Motion > CNC machine > Air blast")])
    # the last result (shown in the panel)
    result: StringProperty()             # JSON: moves, lengths, times, undercut …
    program_sig: StringProperty()        # fingerprint of the program as written: an edit by hand is noticed


# ---- slice / section view (task 0086) ----

def _cut_changed(self, context):
    if context is None or context.scene is None or self.get("_busy"):
        return
    from . import section
    section.changed(context.scene, self)


def _cut_renamed(self, context):
    """The cut's slide joint takes the same name (steps and poses follow the joint's own rename)."""
    if context is None or context.scene is None or self.get("_busy"):
        return
    from . import section
    j = section.joint_of(context.scene, self)
    if j is not None and self.name and j.name != self.name and context.scene.fresing.joints.get(self.name) is None:
        j.name = self.name
    if j is not None:
        self["joint"] = j.name


def _cut_place_get(self):
    from . import section
    return section.get_place(self)[0]


def _cut_place_set(self, value):
    from . import section
    section.set_place(bpy.context.scene, self, location=tuple(value))


def _cut_turn_get(self):
    from . import section
    return section.get_place(self)[1]


def _cut_turn_set(self, value):
    from . import section
    section.set_place(bpy.context.scene, self, rotation=tuple(value))


class FRCutTarget(bpy.types.PropertyGroup):
    """What a cut cuts: the whole model, a subassembly or part, or a material group (task 0086)."""
    kind: EnumProperty(items=[("MODEL", "Whole model", ""), ("PART", "Subassembly or part", ""),
                              ("GROUP", "Group", "")], default="PART")
    name: StringProperty()
    obj: PointerProperty(type=bpy.types.Object)
    uid: StringProperty()


class FRCut(bpy.types.PropertyGroup):
    """A slice: a plane or box that takes part of the chosen parts away; the cut faces show a cap colour."""
    name: StringProperty(name="Name", update=_cut_renamed,
                         description="The slice's name. Its slide joint (to move it in a Move joint step) has the same "
                                     "name")
    key: StringProperty()
    enabled: BoolProperty(name="On", default=True, update=_cut_changed,
                          description="Switches this slice on or off. Off: the parts look whole again (in the view, "
                                      "pictures and videos)")
    shape_kind: EnumProperty(name="Shape", default="PLANE", update=_cut_changed,
                             description="A plane takes away one side of the parts; a box takes away what is inside "
                                         "it (a corner or a quarter)",
                             items=[("PLANE", "Plane", "Takes away the side the arrow points to (Flip: the other side)",
                                     "MESH_PLANE", 0),
                                    ("BOX", "Box", "Takes away what is inside the box (Flip: everything outside it)",
                                     "MESH_CUBE", 1)])
    flip: BoolProperty(name="Flip", default=False, update=_cut_changed,
                       description="Takes away the other side: for a plane the side behind the arrow, for a box "
                                   "everything outside it")
    color: FloatVectorProperty(name="Cap colour", subtype="COLOR", size=3, min=0.0, max=1.0,
                               default=(0.62, 0.012, 0.012), update=_cut_changed,
                               description="The colour of the cut faces (where the material was cut through)")
    hatch: BoolProperty(name="Hatch lines", default=False, update=_cut_changed,
                        description="Draws diagonal lines on the cut faces, as on a section drawing")
    hatch_spacing: FloatProperty(name="Line spacing", unit="LENGTH", default=0.01, min=0.0005, soft_max=0.1,
                                 update=_cut_changed, description="The distance between the hatch lines")
    size: FloatVectorProperty(name="Box size", subtype="XYZ", unit="LENGTH", size=3, min=0.001,
                              default=(1.0, 1.0, 1.0), update=_cut_changed,
                              description="Length, width and height of the box (along its own X, Y and Z)")
    plane_size: FloatProperty(name="Plane size", unit="LENGTH", default=1.0, min=0.001, update=_cut_changed,
                              description="How big the plane is drawn in the view (it always cuts through "
                                          "everything)")
    place: FloatVectorProperty(name="Position", subtype="TRANSLATION", unit="LENGTH", size=3,
                               get=_cut_place_get, set=_cut_place_set,
                               description="Where the slice's handle (the arrow) is, in the model's coordinates . "
                                           "You can also move the arrow in the view (G)")
    turn: FloatVectorProperty(name="Turn", subtype="EULER", unit="ROTATION", size=3,
                              get=_cut_turn_get, set=_cut_turn_set,
                              description="How the slice is turned about the model's X, Y and Z axes (degrees). You "
                                          "can also turn the arrow in the view (R)")
    targets: CollectionProperty(type=FRCutTarget)
    shape: PointerProperty(type=bpy.types.Object)
    joint: StringProperty()
    root_uid: StringProperty()


def _web3d_env_mode(self, context):
    """Surroundings switched on: the ticks start from the project (task 0106)."""
    if self.env_mode == "PROJECT" and context is not None and context.scene is not None:
        from . import web3d_env
        web3d_env.fill_from_project(context.scene)


def _web3d_anim_get(self):
    """Task 0516 (S3): the panel's Animation tick – ticked by itself once the built animation's camera moves."""
    from . import web3d
    try:
        return web3d.include_animation(self.id_data)
    except Exception:  # noqa: BLE001 - a redraw never fails on it
        return bool(self.animation)


def _web3d_anim_set(self, value):
    from . import web3d
    web3d.set_include_animation(self.id_data, bool(value))


class FRWeb3D(bpy.types.PropertyGroup):
    """Web 3D model (task 0099): settings of 5 Scene & Render > Web 3D model and the last export."""

    texture_size: EnumProperty(
        name="Texture size", default="1024",
        description="Sharpness of the baked looks: pixels per 20 cm tile of each look. Bigger is sharper close up "
                    "but makes the file bigger and the export slower",
        items=[("512", "512", "Small file, for phones and e-mail"),
               ("1024", "1024", "Sharp enough for most screens (the default)"),
               ("2048", "2048", "Sharpest close up; bigger file and slower export")])
    hide_names: BoolProperty(
        name="Hide part names", default=True,
        description="On: the parts are called Part 1, Part 2 … in the file, so a customer does not see your part "
                    "numbers. Off: the parts keep the names they have in the app")
    view_names: EnumProperty(
        name="View names", default="CAMERA",
        description="What the page calls its saved views (one per camera of the project). Camera names: the camera "
                    "names are shown on the page, so a visitor sees \"Shot 3: carousel and arch\". Numbered: View 1, "
                    "View 2 … – choose it when the camera names should stay private",
        items=[("CAMERA", "Camera names", "The page shows each saved view by its camera's name"),
               ("NUMBERED", "Numbered", "The page shows View 1, View 2 …: the camera names stay private")])
    marine_detail: EnumProperty(
        name="Marine detail", default="NORMAL",
        description="How fine the marine looks (growth band, streaks, barnacles) are on the page. Normal: small page. "
                    "Fine: pictures four times as big for these parts, so the streaks and barnacles show on a part "
                    "as big as a turbine tower, but the file is bigger, the export slower and the page heavier on "
                    "a phone. The panel says the size and time",
        items=[("NORMAL", "Normal", "The marine looks' pictures as before: small file, quick export"),
               ("FINE", "Fine", "Four times the pixels for the marine looks (pictures of 4096 px): streaks and "
                                "barnacles on big parts; bigger file, slower export, heavier on phones")])
    animation: BoolProperty(
        name="Include animation", default=False,
        description="Puts the motion of the built animation into the file: the page plays it in a loop. Cables, "
                    "wire ropes, hoses, the rope on drums and carousels and track links move too, with their looks. "
                    "Milling, chips and coolant stay as at the frame shown. Makes the export slower")
    # task 0516 (S3): Animation ticks itself when the built animation's camera moves; an untick by the user is kept
    animation_unticked: BoolProperty(
        name="Animation unticked", default=False,
        description="The user unticked Animation: it stays off even when the built animation's camera moves")
    animation_shown: BoolProperty(
        name="Animation", get=_web3d_anim_get, set=_web3d_anim_set,
        description="Puts the motion of the built animation into the page: it plays in a loop, and with a moving "
                    "camera the page gets a Film button (the motion seen through the video's camera). Ticked by "
                    "itself as soon as the built animation's camera moves; untick it to leave the motion out – the "
                    "app keeps your choice. Cables, ropes, hoses and track links move too. Makes the export slower")
    # task 0252: the Film button plays the video's Animation camera; these add what the video shows over it
    film_captions: BoolProperty(
        name="Film: captions", default=False,
        description="Shows the video's captions (the labelled steps, tool changes) over the page's Film, with the "
                    "same words at the same moments as in the video. Only while the visitor watches the Film. Off: "
                    "nothing of them is in the file")
    film_labels: BoolProperty(
        name="Film: labels", default=False,
        description="Shows the video's part labels with their lines over the page's Film; each line ends on its part "
                    "as it moves and a label shows when it shows in the video. Only while the visitor watches the "
                    "Film. Off: nothing of them is in the file")
    film_cards: BoolProperty(
        name="Film: title and end card", default=False,
        description="Shows the video's title card before the Film starts and its end card (logo, contact line) after "
                    "it ends, for their seconds. Moving the time line skips them. Off: nothing of them is in the file")
    # task 0310: the lead motions (top bar > Lead motions) as sliders on the page
    lead_sliders: BoolProperty(
        name="Lead motions as sliders", default=True,
        description="Puts the project's lead motions on the page: a Motions button opens one slider per function "
                    "(with ▶ and Back to start), so a visitor moves the machine as in the app – and one slider per "
                    "exploded view, together to apart. The parts the joints and views move go into the file once per "
                    "joint or view. Hoses, cables and ropes stay where the page starts. Off: no sliders on the page")
    measure_faces: BoolProperty(
        name="Faces for measuring", default=True,
        description="Puts the flat and round faces of the parts and their straight and round edges into the file, "
                    "so a visitor can measure on the page between planes, read a hole's diameter, measure centre to "
                    "centre and to an edge (Measure on the page's left). Adds about a tenth to the page. Off: the "
                    "page measures between clicked points only")
    compress: BoolProperty(
        name="Smaller file", default=True,
        description="Packs a big model (200,000 triangles or more) tighter: about half the file; its "
                    "page opens it as before, offline too. Some older 3D viewers cannot open such a .glb on its own "
                    "(Blender 5.2, Chrome, Edge, Firefox and Safari can). Off: the plain file, about twice as big")
    # ---- baked light (task 0107): a choice per export; the names are fixed (the house format uses them)
    light: EnumProperty(
        name="Light", default="SOFT",
        description="How the light gets onto the parts in the web model. Soft light baked, sun live (the standard): "
                    "shadows from the sky, light in corners and bounce light come from a Cycles bake; the sun stays "
                    "live. Live only: the page lights them itself (smallest file, fastest export). Everything baked: "
                    "the sun's shadows too, closest to a render, but they do not move with the parts",
        items=[("LIVE", "Live only", "The page lights the parts itself: smallest file, fastest export"),
               ("SOFT", "Soft light baked, sun live",
                "The standard. Shadows from the sky, light in corners and bounce light are baked with Cycles; the "
                "sun's sharp shadows stay live and move with the parts, the vessel and the sea"),
               ("ALL", "Everything baked",
                "The sun's shadows are baked too: closest to the render, but right only for a machine that stands "
                "still – baked shadows do not move with the parts")])
    light_quality: EnumProperty(
        name="Bake quality", default="NORMAL",
        description="How fine and how clean the baked light is. Draft is quick for a first look; Fine takes about "
                    "four times as long as Normal",
        items=[("DRAFT", "Draft", "16 samples, about 1 million light points: quick, a little blotchy"),
               ("NORMAL", "Normal", "64 samples, about 4 million light points: clean on most screens"),
               ("FINE", "Fine", "256 samples, about 16 million light points: sharpest shadows, slow")])
    light_texels: FloatProperty(
        name="Light points per metre", default=0.0, min=0.0, max=400.0, soft_max=200.0, precision=0,
        description="How many baked light points per metre of surface. 0 = Auto: worked out from the bake quality "
                    "and the size of the model. More gives sharper shadow edges but a bigger file and a longer bake")
    # ---- surroundings on the page (task 0106): set for one export, the project itself never changes
    env_mode: EnumProperty(
        name="Surroundings", default="NONE", update=_web3d_env_mode,
        description="What the page shows around the machine. None: the machine alone on a light background (as "
                    "before). As in the project: the sea, the sky, the light and the weather; the ticks below start "
                    "from the project and change only this export",
        items=[("NONE", "None", "The machine alone, as before: the smallest page"),
               ("PROJECT", "As in the project", "The surroundings the ticks below pick, starting from the project's")])
    env_sea: BoolProperty(
        name="Sea", default=False,
        description="An endless moving sea to the horizon with the app's own waves, the water at the project's "
                    "level. Without a sea in the project it goes under the model at its water level")
    env_sea_state: EnumProperty(
        name="Sea state", default="CALM",
        description="How rough the sea on the page is. Starts as the project's",
        items=[("CALM", "Calm", "A gentle swell and small ripples"),
               ("ROUGH", "Rough", "Higher waves, more ripples and white caps"),
               ("TYPE", "As in the project", "The project's own ocean type: its waves, colours and white caps")])
    env_sea_detail: BoolProperty(
        name="Fine waves", default=True,
        description="Adds the short waves between the big ones to the page (about 1 MB), loaded after the page opens "
                    "and only on bigger screens. Untick it for a smaller page; phones always show plain ripples")
    env_wake: BoolProperty(
        name="Wake", default=True,
        description="The water behind the vessel goes along: white, turquoise, the calm lane and her waves (up to about "
                    "0.4 MB). Visitors can switch it off beside Sea. Untick it and nothing of it is in the file")
    env_sail: BoolProperty(
        name="Sailing vessels", default=True,
        description="Vessels that sail their line and things that float go along in the page's animation; the visitor "
                    "lets the view stay or go with a vessel, and can switch it off. Untick it and nothing of it is in "
                    "the file: every vessel then lies where it was put. Needs Sea, Vessel motion and Animation")
    env_vessel: BoolProperty(
        name="Vessel motion", default=False,
        description="The model (and the vessel deck) heave, pitch and roll on the page with the app's numbers, in "
                    "step with the waves; Still and Level parts stay as in the app. Only when the project has "
                    "vessel motion on and the page has a sea")
    env_sky: BoolProperty(
        name="Sky", default=True,
        description="The page's background and light from the project's sky, 360° photo or studio look, so metal "
                    "mirrors what the app shows. Off: a plain light background with the app's soft studio light")
    env_sky_source: EnumProperty(
        name="Sky from", default="PROJECT",
        description="Where the sky on the page comes from",
        items=[("PROJECT", "The project", "The project's sky and sun, or its 360° photo or studio look"),
               ("TIME", "Time of day", "A sky with the sun at the height and direction set below")])
    env_sun_height: FloatProperty(
        name="Sun height", default=45.0, min=0.0, max=90.0,
        description="Height of the sun above the horizon on the page (degrees): low gives long shadows and warm "
                    "light at sunrise or sunset, 90 is noon in the tropics")
    env_sun_direction: FloatProperty(
        name="Sun direction", default=0.0, min=0.0, max=360.0,
        description="Where the sun stands round the machine (degrees, as Rotate light in 5 Scene & Render): turn it "
                    "to move the shadows")
    env_clouds: EnumProperty(
        name="Clouds", default="NONE",
        description="Clouds in the page's sky. They drift slowly",
        items=[("NONE", "None", "A clear sky"),
               ("SOME", "Some", "Scattered clouds; the sun still shines"),
               ("OVERCAST", "Overcast", "A grey sky: soft light, faint shadows")])
    env_haze: BoolProperty(
        name="Haze", default=False,
        description="The distance fades into a colour that matches the sky, as on a hazy or misty day")
    env_haze_strength: FloatProperty(
        name="Haze strength", default=30.0, min=0.0, max=100.0, subtype="PERCENTAGE", precision=0,
        description="How thick the haze is: low only softens the horizon, 100 % hides what is a few model sizes away")
    env_rain: BoolProperty(
        name="Rain and spray", default=False,
        description="Falling rain and a wet look of the machine; on a rough sea also spray at the bow when it dips "
                    "into a wave. The drops move on the graphics card, so they cost little")
    env_rain_strength: FloatProperty(
        name="Rain strength", default=50.0, min=0.0, max=100.0, subtype="PERCENTAGE", precision=0,
        description="How hard it rains: more drops and a wetter look")
    env_shadows: BoolProperty(
        name="Live sun shadows", default=True,
        description="The sun casts sharp shadows on the model, the deck and the sea that move with the parts and the "
                    "rolling vessel. Off: a little faster on old phones")
    env_quality: EnumProperty(
        name="Page quality", default="BALANCED",
        description="How much the page draws: the wave grid, ripple detail, rain drops, the sharpness of the shadows, "
                    "the size of the sky picture and the screen resolution",
        items=[("PHONE", "Phone", "Light: smooth on phones and old laptops; the smallest sky picture"),
               ("BALANCED", "Balanced", "Good on most laptops and PCs (the default)"),
               ("BEST", "Best", "The finest waves, shadows and sky for a big screen with a good graphics card; the "
                                "biggest sky picture")])
    env_auto: BoolProperty(
        name="Auto", default=True,
        description="The page lowers its quality by itself when it cannot draw about 30 pictures a second, and says "
                    "so in a small note in its corner: one page works on a phone and on a PC")
    env_ground: BoolProperty(
        name="Ground", default=False,
        description="The ground round the machine goes on the page: the open ground or your terrain, its roads, its "
                    "water and the plants near by in their light form. The line beside it says what it adds. Off at "
                    "the start, so a page stays small")
    env_hall: BoolProperty(
        name="Hall", default=False,
        description="The hall or the exhibition stand of your background goes on the page: floor, walls, columns and "
                    "what stands in it. What stands between you and the machine is left out while you look around")
    env_people: BoolProperty(
        name="People and props", default=False,
        description="The people, vehicles and other things for scale go on the page as they stand at the frame shown")
    last_path: StringProperty(default="")
    last_html: StringProperty(default="")
    last_text: StringProperty(default="")
    last_size: IntProperty(default=0)



# ---------------------------------------------------------------------------
# 5 Scene & Render > Weather & time (task 0109)
# ---------------------------------------------------------------------------

@_one_rebake
def _lamp_lights_changed(self, context):
    """Task 0836a: the real lights of the lamps made anew."""
    from . import lamps
    lamps.refresh(self.id_data)


def _weather_changed(self, context):
    """A weather setting changed: the scene's weather channels, sky, lamps, looks and rain/snow follow."""
    if context is None or context.scene is None or self.get("_busy"):
        return
    if self.preset != "CUSTOM" and not self.get("_preset_busy"):
        self["_busy"] = True
        try:
            self.preset = "CUSTOM"              # changed by hand: no longer the preset
        finally:
            del self["_busy"]
    from . import weather
    if len(context.scene.fresing.cables):       # a cable into the sea: its seabed's speed (task 0081)
        from . import paths_sea
        paths_sea.weather_changed(context.scene)
    try:
        weather.changed(context.scene)
    except Exception as exc:                 # never break the UI over a preview update
        print("Fresing Render: weather update failed:", exc)
    if context.scene.fresing.background in ("SEA", "DECK", "QUAY"):   # the vessel speed (task 0154)
        from . import vessel_work
        try:
            vessel_work.changed(context.scene)
        except Exception as exc:
            print("Fresing Render: vessel at work update failed:", exc)


def _weather_preset_changed(self, context):
    if context is None or context.scene is None or self.get("_busy") or self.preset == "CUSTOM":
        return
    from . import weather
    try:
        weather.use_preset(context.scene, self.preset)
    except Exception as exc:
        print("Fresing Render: weather preset failed:", exc)


@_one_rebake
def _weather_on_changed(self, context):
    if context is None or context.scene is None or self.get("_busy"):
        return
    from . import weather
    if len(context.scene.fresing.cables):       # a cable into the sea at the weather's vessel speed (task 0081)
        from . import paths_sea
        paths_sea.weather_changed(context.scene)
    try:
        weather.switched(context.scene)
    except Exception as exc:
        print("Fresing Render: weather update failed:", exc)




# ---- the sea's ocean type and controls (task 0402) ----

from ..core import sea_types as _sea_types


def _sea_type_changed(self, context):
    from . import sea_settings
    sea_settings.type_changed(self, context)


def _sea_value_changed(self, context):
    from . import sea_settings
    sea_settings.value_changed(self, context)


def _sea_wind_changed(self, context):
    from . import sea_settings
    sea_settings.wind_changed(self, context)


def _sea_typed(key: str, low: float, high: float):
    """Task 0554: Hs and Tp as get / set settings, kept under the same name as before (old projects read the same).
    A setting with ``update=`` makes Blender work the whole scene out again at every change (~0.2 s at 25k objects,
    ~0.8 s at 100k, study 0498); typing Hs only changes the sea's own numbers (``sea_settings.typed``)."""
    default = float(_sea_types.DEFAULTS[key])

    def get(self):
        return float(self.get(key, default))

    def put(self, value):
        from . import sea_settings
        sea_settings.typed(self, key, min(max(float(value), low), high))   # (a set= setting is not clamped)
    return get, put


_HS, _TP = _sea_typed("hs", 0.0, 20.0), _sea_typed("tp", 0.5, 25.0)


def _sea_type_items_tip(tid: str) -> str:
    return f"{_sea_types.TYPES[tid].what}. {_sea_types.hs_tp_words(tid)}"


def _sea_state_get(self):
    from . import sea_settings
    return sea_settings.state_code(self)


def _sea_state_set(self, value):
    from . import sea_settings
    sea_settings.set_state_code(self, value)


def _sea_tip(key: str) -> str:
    return _sea_types.BY_KEY[key].tip


def _sea_type_items():
    out = [(_sea_types.CUSTOM, "Custom (Calm / Rough / From the wind)",
            "The sea of the 'Sea' choice under it: Calm, Rough or From the wind – the sea of older projects", 0)]
    for i, tid in enumerate(_sea_types.ENUM_ORDER[1:], start=1):
        t = _sea_types.TYPES[tid]
        out.append((tid, t.title, _sea_type_items_tip(tid), i))      # task 0554: its Hs and Tp in the tooltip
    return out


SEA_TYPE_ITEMS = _sea_type_items()


class FRSea(bpy.types.PropertyGroup):
    """The sea's ocean type and its controls (task 0402, ``core/sea_types.py``). Type Custom = the old ``sea_state``
    (Calm / Rough / From the wind), drawn as before; any other type draws the sea from these values (``sea_settings``).
    Water depth, clarity, Moving and Foam stay today's settings on scene.fresing (``sea_*``)."""
    type: EnumProperty(name="Ocean type", items=SEA_TYPE_ITEMS, default=_sea_types.CUSTOM, update=_sea_type_changed,
                       description=_sea_tip("type"))
    beaufort: FloatProperty(name="How rough", default=5.0, min=0.0, max=12.0, precision=1, step=50,
                            update=_sea_wind_changed, description=_sea_tip("beaufort"))
    state_code: IntProperty(name="Sea state", min=0, max=9, get=_sea_state_get, set=_sea_state_set,
                            description="The same sea as a WMO sea state (0 glassy … 9 phenomenal): typing a number "
                                        "sets the wave height to the middle of its range and a usual period")
    fetch: FloatProperty(name="Fetch", default=100.0, min=0.1, max=1000.0, precision=0, unit="NONE",
                         update=_sea_wind_changed, description=_sea_tip("fetch"))
    hs: FloatProperty(name="Wave height (Hs)", default=1.0, min=0.0, max=20.0, precision=2, step=10,
                      get=_HS[0], set=_HS[1], description=_sea_tip("hs"))
    tp: FloatProperty(name="Wave period (Tp)", default=5.5, min=0.5, max=25.0, precision=1, unit="TIME_ABSOLUTE",
                      get=_TP[0], set=_TP[1], description=_sea_tip("tp"))
    gamma: FloatProperty(name="Wave groups", default=3.3, min=1.0, max=7.0, precision=2,
                         update=_sea_value_changed, description=_sea_tip("gamma"))
    from_deg: FloatProperty(name="Waves from", default=0.0, min=-180.0, max=180.0, precision=0,
                            update=_sea_value_changed, description=_sea_tip("from_deg"))
    spread: FloatProperty(name="Crest length", default=10.0, min=1.0, max=75.0, precision=0,
                          update=_sea_value_changed, description=_sea_tip("spread"))
    seed: IntProperty(name="Another sea", default=107, min=0, max=99999, update=_sea_value_changed,
                      description=_sea_tip("seed"))
    bigger_wave: BoolProperty(name="One bigger wave", default=False, description=_sea_tip("bigger_wave"))
    swell_hs: FloatProperty(name="Swell", default=0.0, min=0.0, max=8.0, precision=2, step=10,
                            update=_sea_value_changed, description=_sea_tip("swell_hs"))
    swell_tp: FloatProperty(name="Swell period", default=10.0, min=4.0, max=25.0, precision=1, unit="TIME_ABSOLUTE",
                            update=_sea_value_changed,
                            description="Seconds between the swell's crests: 8 s a young swell, 12–16 s an ocean "
                                        "swell from a far storm")
    swell_from: FloatProperty(name="Swell from", default=0.0, min=-180.0, max=180.0, precision=0,
                              update=_sea_value_changed, description=_sea_types.SWELL_FROM_TIP)
    swell2_hs: FloatProperty(name="Second swell", default=0.0, min=0.0, max=6.0, precision=2, step=10,
                             update=_sea_value_changed, description=_sea_tip("swell2_hs"))
    swell2_tp: FloatProperty(name="Second swell period", default=12.0, min=4.0, max=25.0, precision=1,
                             unit="TIME_ABSOLUTE", update=_sea_value_changed,
                             description="Seconds between the second swell's crests")
    swell2_from: FloatProperty(name="Second swell from", default=90.0, min=-180.0, max=180.0, precision=0,
                               update=_sea_value_changed,
                               description="Where the second swell comes from, counted from the waves' direction")
    swell_spread: FloatProperty(name="Swell crest length", default=40.0, min=2.0, max=100.0, precision=0,
                                update=_sea_value_changed, description=_sea_tip("swell_spread"))
    chop: FloatProperty(name="Sharp crests", default=0.5, min=0.0, max=1.0, subtype="FACTOR",
                        update=_sea_value_changed, description=_sea_tip("chop"))
    current: FloatProperty(name="Current", default=0.0, min=0.0, max=3.0, precision=2, unit="VELOCITY",
                           update=_sea_value_changed, description=_sea_tip("current"))
    current_from: FloatProperty(name="Current from", default=0.0, min=-180.0, max=180.0, precision=0,
                                update=_sea_value_changed,
                                description="Where the current comes from, seen from the vessel (0° = on the bow)")
    ripples: FloatProperty(name="Ripples", default=1.0, min=0.0, max=2.0, subtype="FACTOR",
                           update=_sea_value_changed, description=_sea_tip("ripples"))
    foam_amount: FloatProperty(name="Foam amount", default=1.0, min=0.0, max=3.0, subtype="FACTOR",
                               update=_sea_value_changed, description=_sea_tip("foam_amount"))
    foam_fade: FloatProperty(name="Foam fade", default=4.0, min=1.0, max=10.0, precision=1, unit="TIME_ABSOLUTE",
                             update=_sea_value_changed, description=_sea_tip("foam_fade"))
    height_scale: FloatProperty(name="Height for the picture", default=1.0, min=0.5, max=2.0, precision=2,
                                update=_sea_value_changed, description=_sea_tip("height_scale"))
    quality: EnumProperty(name="Sea quality", default="MEDIUM", description=_sea_tip("quality"),
                          update=_sea_value_changed,
                          items=[("LOW", "Low", "The waves and the shader's small ripples: nothing to make, the "
                                                "fastest", 0),
                                 ("MEDIUM", "Medium", "Real short waves and white water near the camera, made once "
                                                      "per shot (about 600 MB in the cache folder)", 1),
                                 ("HIGH", "High", "The finest short waves, made once per shot (about 1.5 GB in the "
                                                  "cache folder): for close-ups of the hull in a final render", 2)])
    bake_project: StringProperty(name="Fine sea folder", default="", options={"HIDDEN"},
                                 description="The project's own folder in the cache folder's 'sea' folder, where its "
                                             "fine seas are made (task 0404): only the name, never the pictures")


# ---- the real sun for a place and a date (task 0863e, blender/place_sun.py) ----

from ..core import place_sun as _place_sun


@_one_rebake
def _real_sun_changed(self, context):
    """The tick, the date or the clock changed: the sun, the sky and the night follow."""
    if not self.get("_busy"):
        from . import place_sun
        place_sun.changed(self.id_data)


@_one_rebake
def _real_north_changed(self, context):
    if not self.get("_busy"):
        from . import place_sun
        place_sun.north_changed(self.id_data)


@_one_rebake
def _real_place_changed(self, context):
    if not self.get("_busy"):
        from . import place_sun
        place_sun.typed(self.id_data)


def _real_clock(key: str):
    """The clock time ``key`` as text ("14:30"): shown and typed, nothing of its own is stored."""
    def get(self):
        return weather_core.clock(getattr(self, key))

    def put(self, text):
        from . import place_sun
        place_sun.typed_clock(self, key, text)
    return {"get": get, "set": put}


class FRWeather(bpy.types.PropertyGroup):
    """5 Scene & Render > Weather & time (task 0109). Off: the scene looks exactly as it did before."""
    enabled: BoolProperty(
        name="Weather & time", default=False, update=_weather_on_changed,
        description="Sets the time of day and the weather: sun or night, clouds, fog, rain, snow and wind. Off: the "
                    "sky, light and materials are exactly as without it")
    preset: EnumProperty(
        name="Preset", items=WEATHER_PRESET_ITEMS, default=0, update=_weather_preset_changed,
        description="A ready-made weather. Picking one sets all the controls below; change any of them afterwards")
    hour: FloatProperty(
        name="Time", default=12.0, min=0.0, max=24.0, step=25, precision=2, update=_weather_changed,
        description="Clock time (local sun time: 12:00 is when the sun stands highest). Sets the sun's height and "
                    "direction and the colour of the sky: sunrise, day, golden hour, dusk, night")
    use_date: BoolProperty(
        name="Date and place", default=False, update=_weather_changed,
        description="Use the real sun path of one day at one latitude. Off: the sun rises at 6:00 and sets at 18:00 "
                    "(the equinox)")
    day: IntProperty(
        name="Day of the year", default=weather_core.EQUINOX_DAY, min=1, max=366, update=_weather_changed,
        description="Day of the year (1 = 1 January, 172 = 21 June, 355 = 21 December): in summer the sun rises "
                    "earlier and stands higher")
    latitude: FloatProperty(
        name="Latitude", default=weather_core.DEFAULT_LATITUDE, min=-70.0, max=70.0, precision=1,
        update=_weather_changed,
        description="How far north the place is (degrees; south is negative). The southern North Sea is about 54, "
                    "Rotterdam 52, Aberdeen 57")
    north: FloatProperty(
        name="North", default=90.0, min=-360.0, max=360.0, precision=0, update=_weather_changed,
        description="Which way north is in the scene (degrees around the machine: 90 = behind it, 0 = to the "
                    "right). Turns the sun's path, and the wind with it")
    clouds: FloatProperty(
        name="Clouds", default=0.1, min=0.0, max=1.0, subtype="FACTOR", update=_weather_changed,
        description="How much of the sky is cloud: 0 is a clear blue sky, 1 is overcast (soft light, no sun)")
    low_clouds: FloatProperty(
        name="Low clouds", default=0.0, min=0.0, max=1.0, subtype="FACTOR", update=_weather_changed,
        description="A low, dark cloud deck: grey and heavy, the top of the sky hidden. Storms and winter days")
    visibility: FloatProperty(
        name="Visibility", default=40000.0, min=50.0, max=100000.0, soft_max=40000.0, precision=0,
        update=_weather_changed,
        description="How far you can see. 40 km is clear air; 10 km haze; 2 km mist; below 1 km fog, which hides "
                    "everything further away")
    rain: FloatProperty(
        name="Rain", default=0.0, min=0.0, max=1.0, subtype="FACTOR", update=_weather_changed,
        description="Falling rain: 0.1 drizzle, 0.5 steady rain, 1 a downpour. It slants with the wind and splashes "
                    "on the deck and the sea; the machine gets wet")
    drop_size: FloatProperty(
        name="Drop size", default=2.0, min=0.5, max=6.0, precision=1, update=_weather_changed,
        description="Size of the rain drops (mm): 0.5 drizzle, 2 normal rain, 4 or more a heavy shower")
    wet: FloatProperty(
        name="Wet", default=0.0, min=0.0, max=1.0, subtype="FACTOR", update=_weather_changed,
        description="How wet the machine and the deck look: darker and glossier, drops and run-off streaks on "
                    "slopes, puddles on flat parts. Works without falling rain too (after the rain)")
    snow: FloatProperty(
        name="Snow", default=0.0, min=0.0, max=1.0, subtype="FACTOR", update=_weather_changed,
        description="Falling snow: 0.2 a few flakes, 1 heavy snowfall. The flakes drift with the wind")
    snow_cover: FloatProperty(
        name="Snow layer", default=0.0, min=0.0, max=1.0, subtype="FACTOR", update=_weather_changed,
        description="A layer of snow on everything that faces up under the open sky (1 is about 10 cm). Parts "
                    "under a roof or a cover stay clear")
    wind: FloatProperty(
        name="Wind", default=3.0, min=0.0, max=12.0, precision=1, update=_weather_changed,
        description="Wind strength on the Beaufort scale: 3 a gentle breeze, 6 a strong breeze, 8 a gale, 10 a "
                    "storm. The sea (when it follows the wind), rain, snow, spray and flags follow it")
    wind_from: FloatProperty(
        name="Wind from", default=225.0, min=-360.0, max=360.0, precision=0, update=_weather_changed,
        description="Where the wind comes from: a compass bearing (0 = north, 90 = east, 225 = south-west), or "
                    "degrees from the bow when 'From the bow' is picked")
    wind_ref: EnumProperty(
        name="Measured", default="NORTH", update=_weather_changed,
        description="How the wind direction is given",
        items=[("NORTH", "Compass", "Degrees from north (0 = from the north, 90 = from the east)"),
               ("BOW", "From the bow", "Degrees from the vessel's bow: 0 = straight ahead, 90 = from starboard, "
                                       "180 = from astern")])
    floodlights: EnumProperty(
        name="Floodlights", default="AUTO", update=_weather_changed,
        description="Floodlights on masts round the deck or the quay, set up for you",
        items=[("AUTO", "Auto", "On from dusk to dawn"), ("ON", "On", "Always on"), ("OFF", "Off", "Never on")])
    flood_strength: FloatProperty(
        name="Floodlight strength", default=1.0, min=0.0, max=4.0, subtype="FACTOR", update=_weather_changed,
        description="How bright the floodlights are: 1 is normal, 2 twice as bright")
    lightning: FloatProperty(
        name="Lightning", default=0.0, min=0.0, max=1.0, subtype="FACTOR", update=_weather_changed,
        description="How often lightning flashes: 0.3 now and then, 1 every few seconds. In a video the flashes light "
                    "the whole scene for a moment and bolts strike in the distance (Build & play); a picture shows a "
                    "flash with 'Flash in the picture'")
    flash_still: BoolProperty(
        name="Flash in the picture", default=False, update=_weather_changed,
        description="A still picture (and the view now) shows a lightning flash: the scene lit up, a bolt in the sky. "
                    "Videos have their own flashes")
    mist: FloatProperty(
        name="Sea mist", default=0.0, min=0.0, max=1.0, subtype="FACTOR", update=_weather_changed,
        description="Mist lying low on the water or the ground, thinner higher up: banks of it drift with the wind, so "
                    "the machine fades in and out. 1 is thick (about 120 m at the water)")
    hail: FloatProperty(
        name="Hail", default=0.0, min=0.0, max=1.0, subtype="FACTOR", update=_weather_changed,
        description="Falling hail: small ice stones that bounce on the deck and the machine's top faces. With rain and "
                    "a little snow it is sleet")
    heat: FloatProperty(
        name="Heat", default=0.0, min=0.0, max=1.0, subtype="FACTOR", update=_weather_changed,
        description="Hot air: a bright, slightly warm haze and heat shimmer that makes the distance waver (in renders)")
    change_to: EnumProperty(
        name="Change to", items=WEATHER_CHANGE_ITEMS, default="THUNDERSTORM",
        description="The weather an animation changes to at the playhead (Add at playhead)")
    change_seconds: FloatProperty(
        name="Over", default=5.0, min=0.5, max=120.0, precision=1, unit="TIME_ABSOLUTE",
        description="How long the change takes, in seconds of the video")
    spray: BoolProperty(
        name="Spray", default=True, update=_weather_changed,
        description="Spray blown off the wave tops and thrown up at the bow in strong wind (from Bft 6)")
    flag: BoolProperty(
        name="Flag", default=False, update=_weather_changed,
        description="A flag on a pole at the stern (or the back of the machine) that flies in the wind")
    vessel_speed: FloatProperty(
        name="Vessel speed", default=0.0, min=0.0, max=20.0, precision=1, update=_weather_changed,
        description="How fast the vessel sails (knots): a wake with its wave pattern behind the stern, a bow wave, "
                    "the propellers turn, the seabed under a cable into the sea set to this speed sails by (5 Scene & "
                    "Render > Vessel at work: Ahead). 0 for a vessel that lays cable "
                    "(walking pace or slower) or lies still")
    bow: EnumProperty(
        name="Bow", default="AUTO", update=_weather_changed,
        items=(("AUTO", "From the hull", "The end where the hull is narrower at the waterline is the bow (a hull "
                                          "alike at both ends keeps the bow at -x: pick it here)"),
               ("POS_X", "+x", "The bow points to +x: the wake trails behind the stern at -x"),
               ("NEG_X", "-x", "The bow points to -x: the wake trails behind the stern at +x")),
        description="Which way the vessel's bow points: the wake trails behind the stern, the bow throws up the "
                    "spray, the wind 'from the bow' and the swell of vessel motion turn with it. From the hull reads "
                    "it from the waterline")
    # ---- the real sun for a place and a date (task 0863e) ----
    real_sun: BoolProperty(
        name="Real sun for this place", default=False, update=_real_sun_changed,
        description="Puts the sun where it really stands at a place, a date and a clock time: its height, its side, its "
                    "colour and strength, dusk and night. Paste a map link below. It is worked out on this PC: nothing "
                    "is sent. Off: the sun of before")
    real_place: StringProperty(
        name="Place", default="", update=_real_place_changed,
        description="Paste a link from OpenStreetMap, Google Maps, Bing Maps or Apple Maps, or type the coordinates as "
                    "53.5373 N 9.9180 E. Only the coordinates are kept, not the link; nothing is looked up online")
    real_known: BoolProperty(name="Place known", default=False, options={"HIDDEN"},
                             description="A place was given for the real sun")
    real_lat: FloatProperty(name="Place, latitude", default=0.0, min=-90.0, max=90.0, precision=5, options={"HIDDEN"},
                            description="The place's latitude, degrees north")
    real_lon: FloatProperty(name="Place, longitude", default=0.0, min=-180.0, max=180.0, precision=5, options={"HIDDEN"},
                            description="The place's longitude, degrees east")
    real_day: IntProperty(name="Day", default=21, min=1, max=31, update=_real_sun_changed,
                          description="Day of the month. A day the month does not have counts as its last one")
    real_month: EnumProperty(name="Month", default="6", update=_real_sun_changed,
                             description="Month: in summer the sun rises earlier and stands higher",
                             items=[(str(i), m, m, i) for i, m in enumerate(_place_sun.MONTHS, start=1)])
    real_year: IntProperty(name="Year", default=2027, min=_place_sun.YEARS[0], max=_place_sun.YEARS[1],
                           update=_real_sun_changed,
                           description="Year. It hardly moves the sun, but summer time begins and ends on other days")
    real_hour: FloatProperty(name="Time", default=12.0, min=0.0, max=24.0, step=25, precision=2, update=_real_sun_changed,
                             description="Drag: the clock at the place goes on and the sun moves")
    real_clock: StringProperty(name="Clock time", **_real_clock("real_hour"),
                               description="What the clock shows at the place, as 14:30. Summer time is counted by itself")
    real_zone: EnumProperty(
        name="Clock", default="CET", update=_real_sun_changed,
        description="Which clock is used at the place. The app proposes it when you give a place; pick another when it is "
                    "wrong. Summer time goes by the date",
        items=[(k, z[1], z[4], z[0]) for k, z in _place_sun.ZONES.items()])
    real_offset: FloatProperty(name="Hours ahead of UTC", default=0.0, min=-12.0, max=14.0, step=50, precision=2,
                               update=_real_sun_changed,
                               description="How many hours the clock at the place is ahead of UTC on that date, summer time "
                                           "included: Dubai 4, India 5.5, Brazil -3")
    real_north: FloatProperty(
        name="North", default=90.0, min=-360.0, max=360.0, precision=0, update=_real_north_changed,
        description="Which way north is in the scene (degrees around the machine: 90 = behind it, 0 = to the right). Or "
                    "drag the N of the north arrow in the 3D view. The wind's compass turns along")
    real_arrow: BoolProperty(name="North arrow", default=True,
                             description="Shows an arrow to the north on the ground beside the machine, in the view only. "
                                         "Press on it and drag to turn north")
    real_film: BoolProperty(name="Time runs in the film", default=False, update=_real_sun_changed,
                            description="Build lets the clock run evenly over the whole animation, from the time above to "
                                        "the time under this: the shadows move, the evening falls")
    real_to_hour: FloatProperty(name="Until", default=18.0, min=0.0, max=24.0, step=25, precision=2,
                                update=_real_sun_changed,
                                description="Drag: the clock time at the end of the film")
    real_to_clock: StringProperty(name="Until", **_real_clock("real_to_hour"),
                                  description="The clock time at the end of the film, as 18:00. Not later than the start: "
                                              "the next day")
    real_took_on: BoolProperty(name="Weather by the real sun", default=False, options={"HIDDEN"},
                               description="The real sun switched Weather & time on: its tick switches it off again")


class FRHouse(bpy.types.PropertyGroup):
    """A house from House Planner (task 0114): what was imported and the last bake (5 Scene & Render > House)."""
    source: StringProperty(name="House scene", subtype="FILE_PATH",
                           description="The House Planner export (.hpscene) this house was imported from")
    folder: StringProperty(description="Where the house scene was unpacked (next to the project)")
    scene_id: StringProperty(description="The export's own id (House Planner makes a new one each time)")
    title: StringProperty(description="The house's title in House Planner")
    version_name: StringProperty(description="Which version of the house plan this is")
    moment: StringProperty(description="The moment of the day shown now (Preview a moment)")
    last_bake: StringProperty(subtype="FILE_PATH", description="The bake package (.hpbake) written last")
    last_seconds: FloatProperty(default=0.0, description="How long the last bake took, seconds")
    last_problems: StringProperty(default="", description="What the last bake skipped or changed, one line each")
    last_text: StringProperty(default="", description="The last bake's result in one line")


# ---------------------------------------------------------------------------
# Lifting plan (task 0201, Lifting lane L4): placed cranes and loads (8 Lifting plan)
# ---------------------------------------------------------------------------

def _lift_load_changed(self, context):
    from . import lifting
    lifting.load_changed(context.scene if context else None)


def _lift_mass_changed(self, context):
    from . import lifting
    lifting.load_changed(context.scene if context else None, recompute=False)


_BOOM_ITEMS: list = []       # kept: Blender needs the strings to live (task 0533)


def _boom_items(self, context):
    from . import lifting
    try:
        got = lifting.boom_choices(self)
    except Exception:  # noqa: BLE001 - a crane without its file: the first item only
        got = []
    items = [("SHORTEST", "Shortest that reaches", "Hook to here, Above the load and Propose take the shortest boom "
                                                     "that reaches (the lowest crane use first)", 0)]
    for k, b in enumerate(got, start=1):
        items.append((f"{b:g}", f"{b:g} m", f"Keep the boom at {b:g} m (a boom length of the crane's chart): Hook to "
                                             "here, Above the load and Propose move only the luff, slew and hoist", k))
    _BOOM_ITEMS[:] = items
    return items


def _boom_get(self):
    b = float(self.boom_m)
    if b <= 0.0:
        return 0
    for it in _boom_items(self, None)[1:]:
        if abs(float(it[0]) - b) < 1e-4:
            return it[3]
    return 0


def _boom_set(self, value):
    for it in _boom_items(self, None):
        if it[3] == value:
            self.boom_m = 0.0 if it[0] == "SHORTEST" else float(it[0])
            return


def _lift_hook_changed(self, context):
    from . import lifting_hook_choice
    lifting_hook_choice.choice_changed(self, context)


# ---- a crane on a ship's deck (task 0858b, blender/lifting_deck.py) ----

def _crane_winch_changed(self, context):
    if context is None or context.scene is None:
        return
    from . import setup_crane
    setup_crane.changed(context.scene)


class FRCraneWinch(bpy.types.PropertyGroup):
    """A hoist winch's own numbers and the leads its crane may take (0 / off = not known: never filled in)."""
    speed: FloatProperty(
        name="Rope speed", default=0.0, min=0.0, soft_max=10.0, precision=2, unit="VELOCITY", update=_crane_winch_changed,
        description="How fast the winch pulls the rope in or lets it out, at the drum, from the maker's data. 0 = not known: "
                    "what needs it stays 'not checked'")
    accel: FloatProperty(
        name="Rope acceleration", default=0.0, min=0.0, soft_max=10.0, precision=2, unit="ACCELERATION",
        update=_crane_winch_changed,
        description="How quickly the winch gets up to speed, at the drum, from the maker's data. 0 = not known: what needs it "
                    "stays 'not checked'")
    delay_known: BoolProperty(
        name="Reaction time known", default=False, update=_crane_winch_changed,
        description="Tick when the maker gives the winch's reaction time, then type it. Off: not known")
    delay: FloatProperty(
        name="Reaction time", default=0.0, min=0.0, soft_max=2.0, precision=2, unit="TIME_ABSOLUTE", update=_crane_winch_changed,
        description="Seconds between the ship's move and the winch's answer: sensor, controller and drive together")
    modes: EnumProperty(
        name="Modes", options={"ENUM_FLAG"}, default=set(), update=_crane_winch_changed,
        description="What the winch can do besides standing still. Click with Shift for more than one",
        items=[("passive", "Passive", "A gas spring gives and takes rope as the load pulls", 1),
               ("active", "Active", "The winch pays out and in against the ship's motion", 2),
               ("tension", "Constant tension", "The winch keeps the pull in the rope the same", 4)])
    off_lead: FloatProperty(
        name="Off-lead limit", default=0.0, min=0.0, max=math.radians(45.0), subtype="ANGLE", precision=1,
        update=_crane_winch_changed,
        description="How far the rope may lean out or in, away from the crane or towards it, from the maker's data. "
                    "0 = not known")
    side_lead: FloatProperty(
        name="Side-lead limit", default=0.0, min=0.0, max=math.radians(45.0), subtype="ANGLE", precision=1,
        update=_crane_winch_changed,
        description="How far the rope may lean sideways, across the boom, from the maker's data. 0 = not known")


def _lift_area_changed(self, context):
    if context is None or context.scene is None:
        return
    from . import lifting_deck
    lifting_deck.area_typed(context.scene, self)


class FRCraneArea(bpy.types.PropertyGroup):
    """A no-go area of a crane: where its boom should not point."""
    name: StringProperty(name="Name", default="No-go area", description="What stands there: the house, a mast, another crane")
    first: FloatProperty(
        name="From", default=0.0, soft_min=-math.pi, soft_max=2 * math.pi, subtype="ANGLE", precision=0,
        update=_lift_area_changed,
        description="Where the no-go area begins. On a vessel 0° is to the stern, 90° to starboard, 180° to the bow")
    last: FloatProperty(
        name="To", default=math.radians(30.0), soft_min=-math.pi, soft_max=3 * math.pi, subtype="ANGLE", precision=0,
        update=_lift_area_changed,
        description="Where the no-go area ends, counted on from its beginning. 350° to 20° runs across the stern")


def _lift_hold_changed(self, context):
    if context is None or context.scene is None:
        return
    from . import lifting_deck
    lifting_deck.hold_changed(context.scene, self)


def _lift_use_changed(self, context):
    from . import lifting
    lifting._READ.pop(self.name, None)


class FRLiftCrane(bpy.types.PropertyGroup):
    """A crane placed from the lifting equipment library."""
    item_path: StringProperty(description="The equipment file the crane was placed from")
    builtin: BoolProperty(default=False, description="A built-in sample crane (SAMPLE DATA)")
    chart_hash: StringProperty(description="The hash of the file's charts when the crane was placed: a changed file "
                                           "is noticed and named")
    item_name: StringProperty(description="The equipment's name in its file (AT-100 …)")
    rig_hash: StringProperty(description="The hash of the file's rig and hook blocks when the crane was placed: a "
                                         "crane made again (another hook block) is noticed")
    root: PointerProperty(type=bpy.types.Object, description="The crane's model in the project")
    counterweight: FloatProperty(
        name="Counterweight", default=0.0, min=0.0, soft_max=1000.0, unit="NONE",
        description="The counterweight the crane carries, t. The chart is picked for it: a value between two of the "
                    "file's charts takes the next lower one (the next safer chart) and says so")
    spread_from_pose: BoolProperty(
        name="Outrigger spread from the pose", default=True,
        description="On: the outrigger (stabiliser) spread is read from how far the beams are out in the crane's "
                    "pose. Off: type the spread the chart should be picked for")
    outriggers: FloatProperty(
        name="Outrigger spread", default=0.0, min=0.0, soft_max=20.0,
        description="The outrigger (stabiliser) spread across, pad centre to pad centre, m. A value between two of "
                    "the file's charts takes the next narrower one (the next safer chart) and says so")
    boom_m: FloatProperty(
        name="Boom length", default=0.0, min=0.0, soft_max=250.0,
        description="The boom length this plan keeps, m (one of the chart's boom lengths). 0 = the shortest boom that "
                    "reaches: Hook to here, Above the load and Propose pick it themselves")
    boom_pick: EnumProperty(
        name="Boom length", items=_boom_items, get=_boom_get, set=_boom_set,
        description="The boom length for this plan: 'Shortest that reaches' lets Hook to here, Above the load and "
                    "Propose pick it; a length of the crane's chart keeps the boom at that length and moves only the "
                    "luff, the slew and the hoist. Every step names the boom it uses")
    pose: StringProperty(description="The crane's pose put last (its file's poses: Travel, Set up, Working …)")
    reeved: BoolProperty(default=False, description="The hoist rope runs in its falls over the head and block sheaves "
                                                    "to the winch drum (Reeve the rope)")
    falls: IntProperty(default=0, description="The falls (parts of line) the rope was reeved in")
    rope_objects: CollectionProperty(type=FRObjectRef, description="What Reeve the rope made: the rope, the sheaves, "
                                                                   "the drum")
    hook_choice: EnumProperty(
        name="Hook", items=(("AUTO", "By the load", "The hook on the rope while the winch can lift the load with it, else the "
                                                    "hook fixed to the boom's end"),
                            ("ROPE", "On the rope", "The rope's own hook: it goes up and down, and carries what its falls lift"),
                            ("FIXED", "Fixed", "The hook fixed to the boom's end: it carries the chart's largest loads, and only "
                                               "the boom moves it")),
        default="AUTO", update=_lift_hook_changed,
        description="A loader crane has two hooks. By the load picks one at Above the load, Hook to here and the lift path; the "
                    "fixed one lies on the truck while the rope's hook is in use")
    hook_fixed: BoolProperty(default=False, description="The hook fixed to the boom's end is in use (else the rope's hook)")
    # task 0858b: on a ship's deck
    in_ship: BoolProperty(default=False, description="The crane is drawn in the vessel's own model: Remove leaves its parts")
    winch: PointerProperty(type=FRCraneWinch)
    winch_set: BoolProperty(default=False, description="The winch's numbers were read from the crane's file")
    hs: FloatProperty(
        name="Wave height", default=0.0, min=0.0, soft_max=6.0, precision=2, unit="LENGTH", update=_lift_use_changed,
        description="The significant wave height (Hs) the lift is planned for. The chart's next higher column is used. 0 = none "
                    "given: the chart for still water, else its calmest column")
    hold: BoolProperty(
        name="Hold the hook's height", default=False, update=_lift_hold_changed,
        description="On: the winch pays out while the A-frame tilts, so the hook keeps its height. Off: the winch stands still, "
                    "and the tilt lifts or lowers the hook")
    tilting: BoolProperty(
        name="Tilts with the load", default=True, update=_lift_use_changed,
        description="On: the A-frame is judged by what it may hold while it tilts. Off: by what it may hold standing still")
    use_range: BoolProperty(
        name="Slew range", default=False, update=_lift_area_changed,
        description="On: the boom may only point from the first angle to the second. Off: all round")
    range_first: FloatProperty(
        name="From", default=0.0, soft_min=-math.pi, soft_max=2 * math.pi, subtype="ANGLE", precision=0,
        update=_lift_area_changed,
        description="Where the slew range begins. On a vessel 0° is to the stern, 90° to starboard, 180° to the bow")
    range_last: FloatProperty(
        name="To", default=math.pi, soft_min=-math.pi, soft_max=3 * math.pi, subtype="ANGLE", precision=0,
        update=_lift_area_changed,
        description="Where the slew range ends, counted on from its beginning. 270° to 90° runs across the stern")
    areas: CollectionProperty(type=FRCraneArea)
    areas_on: StringProperty(description="The vessel the range and the no-go areas were set on")
    deck: PointerProperty(type=bpy.types.Object, description="The model whose deck was clicked: the vessel while no sea is on")
    foot: CollectionProperty(type=FRObjectRef, description="A crane of the ship's own model: the parts it stands on or hinges in")


def _lift_rig_changed(self, context):
    from . import lifting
    lifting.load_changed(context.scene if context else None, recompute=False)


def _lift_data_box(self, context):
    from . import lifting_path
    lifting_path.data_box_changed(context.scene if context else None)


class FRLiftPoint(bpy.types.PropertyGroup):
    """A lift point of a load (task 0232): a spot on one of its parts where a sling leg's shackle is pinned."""
    obj: PointerProperty(type=bpy.types.Object, description="The part the lift point is on")
    co: FloatVectorProperty(size=3, description="The lift point in the part's own coordinates (m)")
    length: FloatProperty(
        name="Leg", default=0.0, min=0.0, soft_max=30.0, unit="LENGTH", update=_lift_rig_changed,
        description="This leg's length, m (from what it hangs in on the hook to the shackle's pin). 0 = the sling set's "
                    "leg length. Hang on the hook again after a change")
    named: BoolProperty(default=False, description="Found by its part's name (a padeye, a corner casting)")
    # task 0546: a point picked in the Lifting gear window – the hole it was picked in and the set's node it belongs to
    node: StringProperty(default="", description="The lift point of the Lifting gear set this point belongs to (its "
                                                 "node's id); empty for a point of the built-in sling sets")
    axis: FloatVectorProperty(size=3, default=(0.0, 0.0, 0.0),
                              description="The hole's axis in the part's own coordinates (0 = not measured)")
    hole: FloatProperty(default=0.0, min=0.0, unit="LENGTH", description="The hole's diameter, m (0 = not measured)")
    plate: FloatProperty(default=0.0, min=0.0, unit="LENGTH",
                         description="The plate's thickness at the hole (the round face's length along its axis), m")


class FRLiftWrap(bpy.types.PropertyGroup):
    """Task 0604a: where a "Round a part" end of the Lifting gear set goes round the load – its part and the clicked
    spot (``blender/lifting_wrap.py``). The end's choices (hitch, wraps, turn, choke place, pads) stay in the set's
    text; the sling round the part is worked out again from them, never stored."""
    node: StringProperty(default="", description="The \"Round a part\" end of the Lifting gear set this spot belongs to")
    obj: PointerProperty(type=bpy.types.Object, description="The part the sling goes round")
    co: FloatVectorProperty(size=3, description="The clicked spot in the part's own coordinates (m)")
    axis: FloatVectorProperty(size=3, default=(0.0, 0.0, 0.0),
                              description="The part's direction at the spot (a CAD round face's axis) in its own "
                                          "coordinates; 0 = read from the mesh")


class FRLiftDensity(bpy.types.PropertyGroup):
    """A material group's density in a load (a first guess from its look, editable)."""
    density: FloatProperty(
        name="Density", default=7850.0, min=1.0, soft_max=20000.0, update=_lift_load_changed,
        description="kg per m³ of this group's parts (a first guess from its look: steel 7850, aluminium 2700 …). The "
                    "load's mass from volume x density is an estimate")


class FRLiftLoad(bpy.types.PropertyGroup):
    """A load of a lifting plan: parts of the project, or a box."""
    kind: EnumProperty(name="Load", default="PARTS",
                       items=[("PARTS", "Parts", "Parts or sub-assemblies of the project"),
                              ("BOX", "Box", "A box of a size you type")])
    parts: CollectionProperty(type=FRObjectRef)
    box: PointerProperty(type=bpy.types.Object, description="The load's box (a load made with Box…)")
    mass_mode: EnumProperty(
        name="Mass", default="ENTERED", update=_lift_mass_changed,
        description="Where the load's mass comes from",
        items=[("ENTERED", "Entered", "The mass you type, with where it comes from (weighed, drawing, estimate)"),
               ("VOLUME", "Volume x density", "Each part's solid volume x its group's density: a first guess, "
                                              "marked 'estimate'")])
    mass_t: FloatProperty(name="Mass", default=0.0, min=0.0, soft_max=2000.0, precision=3, update=_lift_mass_changed,
                          description="The load's mass in t (without rigging and hook block)")
    source: EnumProperty(name="Source", default="ESTIMATE", update=_lift_mass_changed,
                         description="Where the entered mass comes from: it shows with the mass",
                         items=[("WEIGHED", "Weighed", "The load was weighed"),
                                ("DRAWING", "Drawing", "From the drawing or the CAD model's mass"),
                                ("ESTIMATE", "Estimate", "An estimate")])
    contingency: FloatProperty(
        name="Contingency", default=1.0, min=1.0, max=2.0, soft_max=1.3, precision=2, update=_lift_mass_changed,
        description="Weight contingency factor: the load's mass is multiplied by it (1.0 for a weighed load, up to "
                    "1.3 for an estimate)")
    densities: CollectionProperty(type=FRLiftDensity)
    volume: FloatProperty(default=0.0, description="The parts' solid volume, m³ (worked out)")
    volume_mass: FloatProperty(default=0.0, description="Volume x density, kg (worked out)")
    open_parts: StringProperty(default="", description="Parts that are not closed solids: their box was used")
    carrier: PointerProperty(type=bpy.types.Object, description="The part the CoG marker rides on")
    cog_local: FloatVectorProperty(size=3, default=(0.0, 0.0, 0.0),
                                   description="The worked-out centre of gravity in the carrier's coordinates")
    marker: PointerProperty(type=bpy.types.Object, description="The CoG marker (an empty that rides on the load)")
    clearance: FloatProperty(name="Above the load", default=2.0, min=0.0, soft_max=20.0, unit="LENGTH",
                             description="How far above where it rests the load hangs after Above the load and Hang "
                                         "on the hook, m: Above the load adds the rigging's height (legs, shackles, "
                                         "master link) to it")
    # ---- rigging (task 0232) ----
    points: CollectionProperty(type=FRLiftPoint)
    wraps: CollectionProperty(type=FRLiftWrap)       # task 0604a: the set's ends round a part
    points_index: IntProperty(name="Point row", default=0, **_row_shows("points", "points_index"),
        description="Which row of the point list is selected")
    sling: StringProperty(default="", update=_lift_rig_changed,
                          description="The sling set the load hangs on (a built-in sample or your own gear)")
    shackle: StringProperty(default="", update=_lift_rig_changed,
                            description="The shackle at each lift point")
    spreader: StringProperty(default="", update=_lift_rig_changed,
                             description="A spreader beam or lifting frame between the hook and the load ('' = none)")
    leg_length: FloatProperty(
        name="Leg length", default=3.0, min=0.1, soft_max=30.0, unit="LENGTH", update=_lift_rig_changed,
        description="The sling legs' length, m (from the hook, the link in it or the spreader's bottom padeye to the "
                    "shackle's pin). Longer legs stand steeper and carry less each")
    top_length: FloatProperty(
        name="Top legs", default=3.0, min=0.1, soft_max=30.0, unit="LENGTH", update=_lift_rig_changed,
        description="With a spreader: the legs from the hook to its top padeyes, m")
    leg_mode: EnumProperty(
        name="3 / 4 legs", default="RIGID", update=_lift_rig_changed,
        description="How the legs of a 3- or 4-leg set share the load in the check (C3)",
        items=[("RIGID", "Two legs carry", "Rigid load: plan with two legs carrying it all (LEEA / EN 818-4)"),
               ("EQUALISED", "Equal share", "Only with equalisers fitted: every leg its share"),
               ("DNV", "Share x 1.25", "Offshore: equal share x the skew factor 1.25 (DNV)")])
    rig_state: EnumProperty(default="NONE", items=[("NONE", "Not hung", ""), ("HUNG", "On the hook", ""),
                                                   ("DOWN", "Set down", "")])
    hung_on: StringProperty(default="", description="The crane the load hangs on")
    hang: PointerProperty(type=bpy.types.Object, description="The empty the load's parts follow (on the hook, or "
                                                             "where it was set down)")
    rig_objects: CollectionProperty(type=FRObjectRef, description="Slings, shackles and spreader drawn by the app")
    rig_result: StringProperty(default="", description="The last hang's result (JSON): legs, forces, checks")


# ---- multi-crane lifts (task 0610, study 0573 pick 1: a lift item) ----

class FRMultiLiftCrane(bpy.types.PropertyGroup):
    """A crane of a multi-crane lift: which placed crane, and the tandem limit entered for it (pick 5)."""
    crane: StringProperty(name="Crane", description="The placed crane (8 Lifting plan > Equipment) this row is")
    limit: FloatProperty(name="Tandem limit", subtype="PERCENTAGE", default=0.0, min=0.0, max=100.0, precision=0,
                         description="The share of its chart this crane may use in this lift, %. 0 = none entered: "
                                     "the Tandem limit row is amber until you enter one (75 % is offered)")
    limit_by: StringProperty(name="Entered by", description="Who entered the tandem limit: it is printed on the plan "
                                                            "sheet beside it")
    start: StringProperty(name="Start", default="",
                          description="The start (crane hook) of the load's Lifting gear set this crane's hook is: the "
                                      "lift points below it are held by this crane. Empty: the hold rows say it")
    drop: FloatProperty(name="Legs start under the hook", default=0.0, min=0.0, unit="LENGTH", options={"HIDDEN"},
                        description="How far under the hook point this crane's legs start, m: the link in the hook. "
                                    "Measured on the hook at Propose")


class FRMultiLiftHold(bpy.types.PropertyGroup):
    """Which crane holds which lift point of the load (one row per leg)."""
    point: StringProperty(name="Lift point", description="The lift point of the load (its name in Rigging)")
    crane: StringProperty(name="Crane", description="The crane whose hook holds this lift point")


class FRMultiLiftEvent(bpy.types.PropertyGroup):
    """The user's name for an event the app found (pick 6), kept by the event's id ("off", "handover:Crane 2")."""
    event: StringProperty(description="The event's id")
    name: StringProperty(name="Name", description="Your name for this moment of the lift: it is the stop's name on "
                                                  "the lift's slider and on the plan sheet")


class FRMultiLift(bpy.types.PropertyGroup):
    """A multi-crane lift: one load on 2 or 3 cranes' hooks, one master slider (a lead motion) over each crane's
    lead motions, the limits entered and who entered them."""
    name: StringProperty(name="Name", default="Multi-crane lift",
                         description="The lift's name: its slider in the Lead motions menu has this name")
    uid: StringProperty(description="The lift's own id: the lead motions it made carry it (made_by)")
    load: StringProperty(name="Load", description="The load (8 Lifting plan > Load) the cranes lift together")
    cranes: CollectionProperty(type=FRMultiLiftCrane)
    holds: CollectionProperty(type=FRMultiLiftHold)
    plumb_limit: FloatProperty(name="Rope off plumb", default=0.0, min=0.0, soft_max=10.0, precision=1,
                               description="How far a hoist rope may pull off plumb, degrees. 0 = none entered: the "
                                           "row is amber until you enter one (2° is offered)")
    plumb_by: StringProperty(name="Entered by", description="Who entered the rope-off-plumb limit")
    apart_m: FloatProperty(name="Between the cranes", default=0.0, min=0.0, soft_max=30.0, unit="LENGTH",
                           description="How far the cranes' booms, ropes and hook blocks must stay apart, m. 0 = none "
                                       "entered: the row is amber until you enter one")
    apart_by: StringProperty(name="Entered by", description="Who entered the distance the cranes must keep")
    stands_on: StringProperty(name="Stands on", default="ground",
                              description="What the load stands on before the lift, as the first event says it "
                                          "(Off the ground, Off the saddles)")
    give: FloatProperty(name="Give", default=0.0, min=0.0, soft_max=0.5, unit="LENGTH",
                        description="How far the hooks rise between the ropes going tight and the load coming free, "
                                    "m (rope stretch, boom bending). 0 = the app's 5 cm")
    poses: StringProperty(description="The load's poses (JSON, core lifting_multi.plan_to_data): the plan the cranes' "
                                      "lead motions were made from")
    lowered: StringProperty(description="How far each crane's hook is lowered when it lets go (JSON {crane: m})")
    master: StringProperty(description="The lead motion that is this lift's slider")
    slider_joint: StringProperty(description="The joint that moves nothing and carries the slider's % (the load "
                                             "follows it by a table)")
    made: StringProperty(description="A fingerprint of the lead motions as the lift wrote them: a different one = "
                                     "touched up by hand")
    events: CollectionProperty(type=FRMultiLiftEvent)
    found: StringProperty(description="The events and bands of the last Check (JSON) – worked out again, never edited")
    # task 0611: the user's draft of the load's way in the Multi-crane lift window – the recipe, its numbers and the
    # poses (JSON {"recipe", "args", "poses": core lifting_multi.plan_to_data}); Propose works the lift out from it
    draft: StringProperty(description="The load's way as you set it in the Multi-crane lift window (JSON): the recipe, "
                                      "its numbers and the poses – Propose works the cranes' motions out from it")


def _lift_zones_changed(self, context):
    from . import lifting_zones
    lifting_zones.changed(context.scene if context else None)


class FROwnGear(bpy.types.PropertyGroup):
    """Task 0606: an own piece of lifting gear kept in this project (Make lifting gear > Use once): the item's copy
    (``core/lifting_own.project_copy``) and its model as one mesh in its own frame – never a link to the library, so
    the project opens on any PC."""
    data: StringProperty(default="", description="The item's copy (core/lifting_own.project_copy) as JSON")
    mesh: PointerProperty(type=bpy.types.Mesh, description="The item's model as one mesh, in the item's own frame")
    revision: IntProperty(default=1, min=1, description="The item's revision: raised each time Use once replaces it "
                                                        "with other numbers")


class FRLifting(bpy.types.PropertyGroup):
    """The project's lifting plan (8 Lifting plan)."""
    cranes: CollectionProperty(type=FRLiftCrane)
    crane_index: IntProperty(name="Crane row", default=0, **_row_shows("cranes", "crane_index"),
        description="Which row of the crane list is selected")
    loads: CollectionProperty(type=FRLiftLoad)
    own_gear: CollectionProperty(type=FROwnGear, description="Own lifting gear kept in this project (Make lifting "
                                                              "gear > Use once, task 0606)")
    load_index: IntProperty(name="Load row", default=0, **_row_shows("loads", "load_index"),
        description="Which row of the load list is selected")
    pick: StringProperty(default="", description="The library item Place… places")
    box_size: FloatVectorProperty(name="Box", size=3, default=(2.0, 1.0, 1.0), min=0.01, soft_max=50.0,
                                  subtype="XYZ_LENGTH", unit="LENGTH",
                                  description="Length x width x height of a box load, m")
    box_mass: FloatProperty(name="Mass", default=1.0, min=0.0, soft_max=2000.0, precision=3,
                            description="The box load's mass, t")
    message: StringProperty(default="", description="The last result of Hook to here or a placing")
    # ---- the lift path and its checks (task 0348) ----
    path_anim: StringProperty(default="", description="The animation the checks go along: the proposed lift path, "
                                                      "or your own steps and poses (6 Animation)")
    set_down: FloatVectorProperty(size=3, default=(0.0, 0.0, 0.0), subtype="TRANSLATION", unit="LENGTH",
                                  description="Where the load is set down (world, m): the point clicked")
    has_set_down: BoolProperty(default=False, description="A set-down point was clicked or typed")
    path_clearance: FloatProperty(
        name="Hoist clear", default=2.0, min=0.0, soft_max=30.0, unit="LENGTH",
        description="How far the load goes up before the crane slews: this far above the higher of the pick and the "
                    "set-down point, m. Propose the steps again after a change")
    allowable_kpa: FloatProperty(
        name="Allowable ground pressure", default=0.0, min=0.0, soft_max=2000.0, precision=0, update=_lift_rig_changed,
        description="The ground's allowable pressure under the outrigger mats or the tracks, kPa – from the site's "
                    "ground survey or a competent person. 0 = not entered: the ground pressure is not checked")
    mat_size: FloatVectorProperty(
        name="Mat", size=2, default=(0.0, 0.0), min=0.0, soft_max=10.0, precision=2, update=_lift_rig_changed,
        description="Width x length of the mat under each outrigger pad, m. 0 = no mat: the pressure on the pad "
                    "itself")
    path_result: StringProperty(default="", description="The checks along the path (JSON): each check's worst moment")
    data_box: BoolProperty(
        name="Lift data box", default=False, update=_lift_data_box,
        description="A box of the lift's numbers in the finished video: the load, the radius, the crane use and the "
                    "worst status so far, at every frame (not in a still picture or a time test). It is a label on the "
                    "hook block (5 Scene & Render > Labels)")
    # ---- clearances, reach envelope, exclusion zone, ground footprint (task 0349) ----
    clearance_m: FloatProperty(
        name="Power lines", default=3.05, min=0.05, soft_max=30.0, precision=2, unit="LENGTH",
        update=_lift_zones_changed,
        description="How far the boom, the load and the rigging must stay from a power line, m. The default is OSHA "
                    "29 CFR 1926.1408 Table A: 10 ft (3.05 m) up to 50 kV – a higher voltage needs more (the table "
                    "under it); set the distance your site or the line's owner asks for")
    clear_machine_m: FloatProperty(
        name="Machine to machine", default=3.05, min=0.05, soft_max=30.0, precision=2, unit="LENGTH",
        update=_lift_zones_changed,
        description="How far the boom, the load and the rigging must stay from another machine – another crane, its "
                    "hook block, a vehicle –, m. No standard gives one number: set your site's or the lift plan "
                    "author's distance (the default is the power-line distance)")
    clear_structure_m: FloatProperty(
        name="Load to structure", default=3.05, min=0.05, soft_max=30.0, precision=2, unit="LENGTH",
        update=_lift_zones_changed,
        description="How far the boom, the load and the rigging must stay from a building, a wall, a stack or any "
                    "other part, m. No standard gives one number: set your site's or the lift plan author's distance "
                    "(the default is the power-line distance)")
    zone_margin: FloatProperty(
        name="Zone margin", default=1.0, min=0.0, soft_max=20.0, precision=2, unit="LENGTH",
        update=_lift_zones_changed,
        description="How far the exclusion zone reaches past the crane's tail swing, its outriggers or tracks and "
                    "the load's path, m – your own choice: no guideline gives one number")
    show_reach: BoolProperty(
        name="Reach rings", default=True, update=_lift_zones_changed,
        description="Draws two rings on the ground round the slew axis: how far out the chart carries the load (red) "
                    "and how far within your amber limit (amber). In the 3D view only, never in a render")
    show_zone: BoolProperty(
        name="Exclusion zone", default=True, update=_lift_zones_changed,
        description="Draws the exclusion zone on the ground: the area round the crane and the load's path that "
                    "people keep out of during the lift. In the 3D view only; it is on the plan sheet too")
    show_footprint: BoolProperty(
        name="Ground footprint", default=True, update=_lift_zones_changed,
        description="Colours the outrigger mats or the crawler tracks by the ground pressure under them at the "
                    "frame shown: green, amber, red against the allowable pressure entered (grey: none entered)")
    # task 0660: the header's button – the four drawings above are drawn (and worked out) only while it is on. No
    # update=: the 3D view's draw reads it (a Scene property with update= makes Blender evaluate the whole scene)
    show_ground: BoolProperty(
        name="Lifting plan on the ground", default=False,
        description="Shows the lifting plan's drawing on the ground: exclusion zone, outlines, reach rings, footprint. "
                    "Off: nothing of it is worked out. What it shows: the four ticks in 8 Lifting plan > Clearance & "
                    "zones")
    show_sectors: BoolProperty(
        name="Slew and no-go areas", default=True, update=_lift_zones_changed,
        description="Draws at the foot of the crane's boom where it should not point: its no-go areas and what lies outside its "
                    "slew range (red), and where it points now. In the 3D view only; it is on the plan sheet too")
    # ---- the printed plan and the 2D drawings (task 0412) ----
    show_outlines: BoolProperty(
        name="Outlines from above", default=True, update=_lift_zones_changed,
        description="Draws on the ground the crane's outline seen from above (carrier, superstructure, counterweight, "
                    "boom, hook block) and the outlines of the obstacles near the lift – what the plan view of Plan "
                    "and drawings shows. In the 3D view only, never in a render")
    sheet_paper: EnumProperty(
        name="Paper", default="A4",
        items=[("A4", "A4", "A4 landscape: 297 x 210 mm"), ("A3", "A3", "A3 landscape: 420 x 297 mm – larger views")],
        description="The paper the printed lift plan is laid out for (landscape). The views pick their scale (1:N) "
                    "to fit it, and the DXF drawings' texts are sized for it")
    # ---- sign-off on the plan sheet (task 0533, user tests L5) ----
    prepared_by: StringProperty(name="Prepared by", default="",
                                description="Who prepared the lift plan: printed in the first sign-off box of the plan "
                                            "sheet. Empty: the box is left to write in by hand")
    prepared_on: StringProperty(name="Date", default="", description="The date the plan was prepared (as you write "
                                                                      "it). Empty: written by hand")
    checked_by: StringProperty(name="Checked by", default="",
                               description="Who checked the lift plan: printed in the second sign-off box. Empty: "
                                           "the box is left to write in by hand")
    checked_on: StringProperty(name="Date", default="", description="The date the plan was checked. Empty: written by "
                                                                     "hand")
    approval_by: StringProperty(name="Approved by", default="",
                                description="The person who signs the lift off (the appointed person or the lift's "
                                            "supervisor): printed in the third sign-off box and in every page's "
                                            "title block. The app itself signs nothing")
    approval_on: StringProperty(name="Date", default="", description="The date of that sign-off. Empty: written by "
                                                                      "hand")
    # ---- multi-crane lifts (task 0610) ----
    multi_lifts: CollectionProperty(type=FRMultiLift)
    multi_index: IntProperty(name="Multi-crane lift row", default=0,
                             description="Which multi-crane lift is selected")


# ---- Set up a crane (task 0203) ----

def _crane_setup_changed(self, context):
    from . import setup_crane
    setup_crane.changed(context.scene if context else None)


def _crane_hold_changed(self, context):
    from . import setup_crane
    setup_crane.changed(context.scene if context else None)
    setup_crane.refresh_payout(context.scene if context else None)


class FRCraneAxis(bpy.types.PropertyGroup):
    """An axis Set up a crane offers for the joint it makes (a round face of the picked parts, or a direction)."""
    label: StringProperty()
    origin: FloatVectorProperty(size=3, description="A point on the axis, world, m")
    direction: FloatVectorProperty(size=3, description="The axis direction, world")
    radius: FloatProperty(default=0.0, description="The round face's radius, m (0 = a direction)")
    shared: BoolProperty(default=False, description="The pin is shared with the part it sits on")


class FRCraneGroup(bpy.types.PropertyGroup):
    """A mass group of the crane (carrier, superstructure, counterweight, boom, jib, hook block …)."""
    key: StringProperty(description="The group's key in the equipment file (carrier, upper, boom …)")
    parts: StringProperty(name="Parts", update=_crane_setup_changed,
                          description="The group's parts or sub-assemblies, by name, separated by |")
    mass_mode: EnumProperty(
        name="Mass", default="ENTERED", update=_crane_setup_changed,
        description="Where the group's mass comes from",
        items=[("ENTERED", "Entered", "The mass you type (the maker's data sheet, weighed)"),
               ("VOLUME", "Volume x density", "The parts' solid volume x the density: an estimate")])
    mass_t: FloatProperty(name="Mass", default=0.0, min=0.0, soft_max=2000.0, precision=3,
                          update=_crane_setup_changed,
                          description="The group's mass in t (from the maker's data sheet)")
    density: FloatProperty(name="Density", default=7850.0, min=1.0, soft_max=20000.0, update=_crane_setup_changed,
                           description="kg per m³ for Volume x density (steel 7850). The mass is then an estimate")
    volume_mass: FloatProperty(default=0.0, description="Volume x density, kg (worked out)")
    cog: FloatVectorProperty(name="CoG", size=3, default=(0.0, 0.0, 0.0), precision=3,
                             description="The group's centre of gravity in the crane's model, m (CAD pose)")
    cog_by_hand: BoolProperty(name="CoG set by hand", default=False, update=_crane_setup_changed,
                              description="On: the CoG is the one typed here. Off: worked out from the parts' "
                                          "solid volumes")
    worked: BoolProperty(default=False, description="Volume and CoG were worked out for the parts as they are")
    marker: PointerProperty(type=bpy.types.Object, description="The group's CoG marker")


class FRCraneRow(bpy.types.PropertyGroup):
    """A row of a load chart: radius and capacity (empty capacity = a gap)."""
    radius: StringProperty(name="Radius", description="The radius in m, from the slew axis to the hook")
    capacity: StringProperty(name="Capacity", description="What the crane may lift there, t. Empty or '-': a gap "
                                                          "(not allowed there)")


class FRCraneChart(bpy.types.PropertyGroup):
    """One configuration's load chart (boom length, jib, counterweight, outrigger spread)."""
    boom: FloatProperty(name="Boom", default=0.0, min=0.0, soft_max=200.0, precision=2,
                        description="Boom length of this chart, m (0 = any)")
    jib: FloatProperty(name="Jib", default=0.0, min=0.0, soft_max=150.0, precision=2,
                       description="Jib length of this chart, m (0 = no jib)")
    counterweight: FloatProperty(name="Counterweight", default=0.0, min=0.0, soft_max=1000.0, precision=1,
                                 description="Counterweight of this chart, t (0 = none named)")
    outriggers: FloatProperty(name="Spread", default=0.0, min=0.0, soft_max=20.0, precision=2,
                              description="Outrigger spread of this chart, m, pad centre to pad centre (0 = none "
                                          "named)")
    rows: CollectionProperty(type=FRCraneRow)
    hs: FloatProperty(name="Wave height", default=0.0, min=0.0, soft_max=6.0, precision=2,       # task 0858b
                      description="Significant wave height (Hs) this chart is for, m (0 = still water)")


class FRCraneTiltRow(bpy.types.PropertyGroup):
    """A row of an A-frame's load table (task 0858b): a tilt and what the frame may hold there."""
    tilt: StringProperty(name="Tilt", description="The frame's tilt in degrees: 0 = upright, + = outboard, - = over the deck")
    still: StringProperty(name="Standing still", description="What the frame may hold there standing still, t. Empty or '-': "
                                                             "nothing is allowed there")
    moving: StringProperty(name="While tilting", description="What the frame may hold there while it tilts, t. Empty or '-': "
                                                             "not allowed, or not given")


class FRCraneTiltTable(bpy.types.PropertyGroup):
    """An A-frame's load per tilt angle, for one wave height (task 0858b)."""
    hs: FloatProperty(name="Wave height", default=0.0, min=0.0, soft_max=6.0, precision=2,
                      description="Significant wave height (Hs) this table is for, m (0 = still water)")
    rows: CollectionProperty(type=FRCraneTiltRow)


class FRCraneProblem(bpy.types.PropertyGroup):
    """A line of the Check step: what is wrong and which step fixes it."""
    text: StringProperty()
    step: StringProperty(description="The step key that fixes it")
    severity: StringProperty(default="red")


class FRCraneSetup(bpy.types.PropertyGroup):
    """Set up a crane (task 0203): what the steps need that is not a joint, cylinder, pose or track of the app."""
    name: StringProperty(name="Name", default="", update=_crane_setup_changed,
                         description="The crane's name in your library (your own name for it, e.g. 'Our 60 t crane')")
    cls: StringProperty(name="Class", default="",
                        description="Its size class or type, as you call it (e.g. 'AT-60'). Shown in the library")
    root: PointerProperty(type=bpy.types.Object, description="The crane's model in the project")
    pick: StringProperty(name="Parts", default="",
                         description="The parts or sub-assemblies of this step, by name, separated by |. Type a name "
                                     "or click them in the main window and press Use clicked")
    search: StringProperty(name="Find", default="", options={"TEXTEDIT_UPDATE"},
                           description="Type a part or sub-assembly name (or part of it): the matches show below")
    axes: CollectionProperty(type=FRCraneAxis)
    axis_index: IntProperty(name="Axis row", default=-1,
        description="Which row of the axis list is selected")
    axes_for: StringProperty(default="", description="The picked parts the axes were found for")
    stroke: FloatProperty(name="Stroke", default=0.0, min=0.0, soft_max=100.0, precision=3, unit="LENGTH",
                          description="How far one section (or beam stage, leg) slides out, m: the joint's Max")
    jack_stroke: FloatProperty(name="Jack stroke", default=0.0, min=0.0, soft_max=10.0, precision=3, unit="LENGTH",
                               description="How far an outrigger jack (stabiliser leg) goes down, m: its Max")
    hook_point: FloatVectorProperty(name="Hook point", size=3, default=(0.0, 0.0, 0.0), precision=4,
                                    unit="LENGTH", subtype="XYZ",
                                    description="The hook's saddle (where the sling goes) in the crane's model, m, "
                                                "with the rope at 0")
    hook_set: BoolProperty(default=False, description="The hook point is set")
    hook_part: StringProperty(name="Hook block", default="",
                              description="The hook block's sub-assembly (or part), by name")
    falls: IntProperty(name="Falls", default=1, min=1, max=64,
                       description="How many falls of rope the hook block hangs on (stored; drawing them comes "
                                   "later)")
    rope_part: StringProperty(name="Rope", default="",
                              description="The hoist rope part drawn in the CAD (optional): it follows the hook")
    boom_angle: FloatProperty(name="Boom angle in the model", default=0.0, soft_min=-10.0, soft_max=90.0,
                              precision=2, subtype="ANGLE",
                              description="The (main) boom's angle above level as the CAD model draws it, from the "
                                          "maker's drawing. Measured from the model when you make the joint")
    second_angle: FloatProperty(name="Jib angle to the boom", default=0.0, precision=2, subtype="ANGLE",
                                description="The jib's (outer boom's) angle to the main boom as the CAD model draws "
                                            "it. Measured from the model when you make the joint")
    model_boom: FloatProperty(name="Boom length", default=0.0, min=0.0, soft_max=200.0, precision=2,
                              description="Lattice boom: the boom length the model is drawn with, m (the charts' "
                                          "boom). 0 for a telescopic boom: measured")
    model_jib: FloatProperty(name="Jib length", default=0.0, min=0.0, soft_max=150.0, precision=2,
                             description="Luffing jib: the jib length the model is drawn with, m")
    jib_boom_angle: FloatProperty(name="Jib charts' boom angle", default=0.0, min=0.0, max=90.0, precision=1,
                                  description="Luffing jib charts hold with the main boom at one angle, °. 0: not "
                                              "named")
    counterweight_steps: StringProperty(name="Steps", default="",
                                        description="The counterweight steps the crane can carry, t, separated by "
                                                    "commas (e.g. 0, 40, 80)")
    spreads: FloatVectorProperty(name="Spreads", size=3, default=(0.0, 0.0, 0.0), min=0.0, soft_max=20.0,
                                 precision=2,
                                 description="Outrigger spreads full / middle / narrow, m pad centre to pad centre "
                                             "(0 = not used)")
    groups: CollectionProperty(type=FRCraneGroup)
    group_index: IntProperty(name="Group row", default=0,
        description="Which row of the group list is selected")
    charts: CollectionProperty(type=FRCraneChart)
    chart_index: IntProperty(name="Load chart row", default=0,
        description="Which row of the load chart list is selected")
    chart_wind: FloatProperty(name="Wind", default=9.8, min=0.0, soft_max=30.0, precision=1,
                              description="The highest wind speed the chart allows, m/s (3-second gust at the boom "
                                          "head as the maker's chart says)")
    chart_hook: BoolProperty(name="Chart includes the hook block", default=False,
                             description="Tick when the maker's chart already counts the hook block's mass")
    chart_source: StringProperty(name="Source", default="",
                                 description="Where the chart comes from: maker, chart number, date, who entered it")
    hook_block_t: FloatProperty(name="Hook block", default=0.0, min=0.0, soft_max=50.0, precision=3,
                                description="The hook block's mass, t (added to the load unless the chart includes "
                                            "it)")
    sheave: FloatVectorProperty(size=3, default=(0.0, 0.0, 0.0),
                                description="The head sheave's centre, world, m (the hoist hangs from it)")
    sheave_set: BoolProperty(default=False, description="The head sheave is picked")
    start_pose: StringProperty(name="Start pose", default="",
                               description="The pose the crane is in when it is placed from the library (e.g. "
                                           "Travel)")
    free_role: EnumProperty(
        name="Role", default="luff",
        description="What the next joint does on the crane (Other crane: you pick each joint's role)",
        items=[(k, w, d) for k, w, d in (
            ("slew", "Slew", "Turns the superstructure about the upright axis"),
            ("luff", "Luff", "Raises the (main) boom"), ("telescope", "Telescope", "Slides a boom section out"),
            ("jib", "Jib", "Turns a jib at the boom head"), ("knuckle", "Knuckle", "Turns an outer boom"),
            ("extension", "Extension", "Slides an extension out"), ("outrigger", "Outrigger", "Slides a beam out"),
            ("jack", "Jack", "Lowers a jack or leg"), ("travel", "Travel", "Drives the crane along the ground"))])
    # task 0858b: a crane on a ship's deck
    stands_on: EnumProperty(
        name="Stands on", default="GROUND", update=_crane_setup_changed,
        description="What this crane is made to stand on",
        items=[("GROUND", "The ground", "On its outriggers, tracks or a base on the ground"),
               ("VESSEL", "A vessel", "Fixed to a ship's deck: no outriggers or tracks. It moves with the vessel it is put on")])
    winch: PointerProperty(type=FRCraneWinch)
    winch_lead: FloatVectorProperty(size=3, default=(0.0, 0.0, 0.0),
                                    description="Where the rope leaves the winch drum, in the crane's model, m")
    winch_lead_set: BoolProperty(default=False, description="The winch drum is picked")
    winch_part: StringProperty(default="", description="The part picked as the winch drum")
    winch_size: FloatVectorProperty(size=2, default=(0.0, 0.0), description="The drum's barrel radius and width, m, read from the part")
    hold: BoolProperty(
        name="Hold the hook's height", default=True, update=_crane_hold_changed,
        description="On: the winch pays out while the A-frame tilts, so the hook keeps its height. Off: the winch stands still, "
                    "and the tilt lifts or lowers the hook. You can change it on every crane you place")
    tilt_angle: FloatProperty(name="Tilt in the model", default=0.0, soft_min=-math.pi / 2, soft_max=math.pi / 2,
                              precision=2, subtype="ANGLE", update=_crane_setup_changed,
                              description="The A-frame's angle from upright as the CAD model draws it, + = outboard: the app "
                                          "measures it from the hinges to the sheave. Type 0 when the maker's table counts "
                                          "from upright legs and the legs are drawn upright")
    tilt_tables: CollectionProperty(type=FRCraneTiltTable)
    problems: CollectionProperty(type=FRCraneProblem)
    checked: BoolProperty(default=False, description="Check ran since the last change")
    saved_path: StringProperty(default="", description="Where Save put the crane's file")
    message: StringProperty(default="")


# ---- Place (task 0292): 2 Structure > Place – the fields show and move what is selected ----

def _place_get(i):
    def get(self):
        from . import place
        return place.field_get(i)
    return get


def _place_set(i):
    def set_(self, value):
        from . import place
        place.field_set(i, value)
    return set_


_PLACE_TIP = ("Where it is, in mm (World: its origin; Model axes: how far from where the CAD file has it, along the "
              "model's own axes). Type a number or drag: it moves there and stays (Build, poses and model updates "
              "keep it). Snap rounds it")
_TURN_TIP = ("How it is turned, in degrees (World: about the world's axes; Model axes: from where the CAD file has "
             "it, about the model's own axes). Type a number or drag: it turns about the middle of its box and stays. "
             "Snap rounds it")


def _ground_height_get(self):
    from . import ground_drag
    objs, _offered, _why = ground_drag.what_moves(bpy.context)
    return float(ground_drag.stored(objs[0]).get("off") or 0.0) if objs else 0.0


def _ground_height_set(self, value):
    from . import ground_drag
    objs, _offered, _why = ground_drag.what_moves(bpy.context)
    for ob in objs:
        try:
            ground_drag.set_height(bpy.context.scene, ob, value)
        except RuntimeError as exc:
            bpy.context.scene.fresing.last_message = str(exc)


def _snap_items(table):
    return [(k, label, f"Snap to {label}" if k != "OFF" else "No snap: values stay as typed or dragged")
            for k, label, _v in table]


def _step_items(table, what):
    return [(k, label, f"The – and + buttons {what} by {label}") for k, label, _v in table]


class FRViewRender(bpy.types.PropertyGroup):
    """Task 0467: Render this view's last choice in this project (its window starts from it). ``used`` False: none yet –
    the window starts from the Picture's settings. The Picture itself is never changed by it."""
    used: BoolProperty(default=False)
    quality: EnumProperty(name="Quality", items=_vr.QUALITY_ITEMS, default="final",
                          description="How clean this picture is. Higher is cleaner and takes longer")
    size: EnumProperty(name="Size", items=_vr.SIZE_ITEMS, default=_vr.PICTURE,
                       description="How many pixels this picture has")
    shape: EnumProperty(name="Shape", items=_vr.SHAPE_ITEMS, default=_vr.VIEW,
                        description="The picture's shape: the 3D view's, or the Picture's")
    light: EnumProperty(name="Light", items=_vr.LIGHT_ITEMS, default=_vr.SCENE,
                        description="What lights the machine in this picture")
    denoise: BoolProperty(name="Denoise", default=True, description="Smooths the grain away")
    file_type: EnumProperty(name="File", items=_vr.FILE_ITEMS, default="PNG", description="File type of the picture")
    folder: StringProperty(name="Save to", subtype="DIR_PATH",
                           description="The folder the picture goes to. Empty: where the Picture's pictures go")


class FRPrint(bpy.types.PropertyGroup):
    """Task 0871: File > Model for 3D printing… – its choices in this project (core/print_model.py has the rules)."""
    title: StringProperty(name="Name", description="The model's name: on the base plate, the files and the picture "
                                                   "sheet. Empty: the project's name")
    size_by: EnumProperty(name="Size", default="SCALE", items=[
        ("SCALE", "By scale", "Pick a scale; the window says how big the model gets", 0),
        ("LENGTH", "By length", "Type the longest side in mm; the window says which scale that is", 1)],
        description="Set the model's size by its scale or by its length")
    scale_pick: EnumProperty(name="Scale", default="100", items=[
        ("50", "1 : 50", "20 mm on the print is 1 m of the machine", 0),
        ("100", "1 : 100", "10 mm on the print is 1 m of the machine", 1),
        ("150", "1 : 150", "6.7 mm on the print is 1 m of the machine", 2),
        ("200", "1 : 200", "5 mm on the print is 1 m of the machine", 3),
        ("OWN", "Own", "Type your own scale", 4)], description="How many times smaller than the machine")
    scale_own: FloatProperty(name="1 :", default=75.0, min=1.0, max=5000.0, precision=1,
                             description="Your own scale: 75 means 1 : 75")
    length: FloatProperty(name="Longest side (mm)", default=300.0, min=5.0, max=5000.0, precision=0,
                          description="How long the longest side of the printed model is, in mm")
    printer: EnumProperty(name="Printer", default="H2S", items=[
        ("H2S", "Bambu Lab H2S, 0.4 nozzle", "340 × 320 × 340 mm; walls from 0.8 mm", 0),
        ("H2S_FINE", "Bambu Lab H2S, 0.2 nozzle", "The same printer with the fine nozzle: walls from 0.4 mm, slower. "
                                                  "For small parts and small scales", 1),
        ("FILAMENT", "Filament printer, 0.4 nozzle", "A common size, 220 × 220 × 250 mm; walls from 0.8 mm", 2),
        ("RESIN", "Resin printer", "200 × 125 × 210 mm; walls from 0.4 mm. Fine detail, brittle", 3),
        ("POWDER", "Powder (print service)", "Nylon powder, SLS or MJF; walls from 0.8 mm, no supports", 4),
        ("OWN", "Own numbers", "Type your printer's build space and the thinnest wall yourself", 5)],
        description="What it is printed on: sets the largest piece, the thinnest wall and the gaps")
    space: FloatVectorProperty(name="Build space (mm)", size=3, default=(220.0, 220.0, 250.0), min=20.0, max=5000.0,
                               precision=0, description="How big one piece can be on your printer: width, depth, height")
    wall: FloatProperty(name="Thinnest wall (mm)", default=0.8, min=0.1, max=10.0, precision=2,
                        description="Everything thinner is made this thick. Filament with a 0.4 mm nozzle: 0.8 mm")
    small: FloatProperty(name="Leave out under (mm)", default=2.0, min=0.0, max=20.0, precision=1,
                         description="Bolts and loose parts smaller than this on the print are left out")
    how: EnumProperty(name="Pieces", default="GROUP", items=[
        ("GROUP", "By colour group", "One piece per material group of each moving part: every piece has one colour", 0),
        ("ASSEMBLY", "By sub-assembly", "One piece per sub-assembly of each moving part", 1),
        ("SPACE", "As few as possible", "One piece per moving part, cut only where it is bigger than the printer; cuts get "
                                        "pins and holes", 2),
        ("ONE", "All in one", "Every moving part in one piece, one colour each. Cut only when it does not fit", 3)],
        description="How the model is split into pieces to print")
    pin: EnumProperty(name="Pins", default="SCREW", items=[
        ("SCREW", "M2 screw and nut", "Can be tightened, so a boom stays where you put it. Smallest eye 5 mm", 0),
        ("FILAMENT", "1.75 mm filament", "A piece of printing filament pushed through: nothing to buy", 1),
        ("ROD", "2 mm rod", "A piece of 2 mm steel or brass rod", 2),
        ("PLACE", "Printed in place", "Both sides are printed as one, with a gap between them: no pins, but loose", 3)],
        description="What holds the joints together")
    own_gap: BoolProperty(name="Own gap", default=False,
                          description="Use the gap you found with the gap test strip instead of the printer's usual one")
    gap: FloatProperty(name="Gap in the joints (mm)", default=0.2, min=0.05, max=1.0, precision=2, step=5,
                       description="The room between two parts that move. Print the gap test first and type the "
                                   "smallest gap that turns freely")
    inside: BoolProperty(name="Leave out what is hidden inside", default=True,
                         description="Parts nobody sees from outside (an engine in its house) are not printed")
    strip: BoolProperty(name="Gap test strip", default=True,
                        description="Adds a small file with five discs and holes, gaps 0.1 to 0.5 mm: about half an hour of "
                                    "printing that tells which gap your printer needs")
    base: BoolProperty(name="Base plate", default=False,
                       description="A plate under the model with its name, the scale and your logo")
    letters: EnumProperty(name="Letters", default="RAISED", items=[
        ("RAISED", "Raised", "Name, scale and logo stand on the plate", 0),
        ("SUNK", "Sunk", "Name, scale and logo are cut into the plate", 1)],
        description="How the name, the scale and the logo are made")
    logo: StringProperty(name="Logo", subtype="FILE_PATH",
                         description="A picture of your logo (PNG or JPG): what is dark – or not see-through – goes on "
                                     "the plate. Empty: none")
    ground: BoolProperty(name="Ground with a trench", default=False,
                         description="The base plate as ground: uneven under the loose track sets on one side, with a "
                                     "trench where a boom goes below the tracks")
    trench: FloatProperty(name="Trench at most (mm)", default=20.0, min=2.0, max=300.0, precision=0,
                          description="The deepest trench in the ground; the plate gets that much higher. A boom that goes "
                                      "deeper stops on its bottom")
    infill: FloatProperty(name="Filling (%)", default=15.0, min=0.0, max=100.0, precision=0,
                          description="How much of a piece's inside your slicer fills: only for the weights on the sheet "
                                      "and whether the model stands by itself")
    folder: StringProperty(name="Save to", subtype="DIR_PATH",
                           description="The folder the model's own folder is made in. Empty: where this project's "
                                       "pictures go")


def pattern_props(update=None) -> dict:
    """Task 0798: the settings of a pattern (core/pattern.py DEFAULTS), the same for the stored pattern and for the
    values of its window (``ops_pattern``; ``update`` there). New items of a choice go at the end."""
    kw = {"update": update} if update is not None else {}
    return {
        "layout": EnumProperty(name="Layout", default="ROW", items=[
            ("ROW", "Row", "Copies in one straight row", 0),
            ("GRID", "Grid", "Rows beside each other", 1),
            ("CIRCLE", "Circle", "Copies round a centre; the original stands on the circle", 2),
            ("LINE", "Line", "Copies along a line you draw, an edge, a road or a curve", 3)],
            description="How the copies stand", **kw),
        "count": IntProperty(name="Number", default=5, min=1, soft_max=100, max=100000,
                             description="How many there are in all, the original counted (along a line: how many copies "
                                         "are put on it)", **kw),
        "count2": IntProperty(name="Rows", default=3, min=1, soft_max=100, max=100000,
                              description="How many rows the grid has, the original's row counted", **kw),
        "measure": EnumProperty(name="Measured", default="MIDDLES", items=[
            ("MIDDLES", "Between middles", "The distance from the middle of one to the middle of the next", 0),
            ("GAP", "Free space", "The free space between one machine and the next", 1),
            ("TOTAL", "Total length", "The whole row from the outside of the first to the outside of the last; the "
                                      "machines are spread evenly over it", 2)],
            description="What the typed distance means", **kw),
        "dist": FloatProperty(name="Distance", default=5.0, soft_min=-100.0, soft_max=100.0, precision=3,
                              subtype="DISTANCE", unit="LENGTH",
                              description="How far apart, as Measured says. A minus puts the copies on the other side",
                              **kw),
        "dist2": FloatProperty(name="Between rows", default=5.0, soft_min=-100.0, soft_max=100.0, precision=3,
                               subtype="DISTANCE", unit="LENGTH",
                               description="How far the rows of the grid are apart, as Measured says. A minus puts them "
                                           "on the other side", **kw),
        "axis": EnumProperty(name="Along", default="X", items=[
            ("X", "X", "Along the world's X", 0), ("Y", "Y", "Along the world's Y", 1),
            ("Z", "Up", "On top of each other", 2)], description="Which way the row goes", **kw),
        "angle": FloatProperty(name="Turn the row", default=0.0, subtype="ANGLE", unit="ROTATION", precision=1,
                               description="Turns the direction of the row or grid about the vertical (circle: on which "
                                           "side of the original its middle lies). The machines keep their own "
                                           "direction", **kw),
        "radius": FloatProperty(name="Radius", default=10.0, min=0.0, soft_max=200.0, precision=3, subtype="DISTANCE",
                                unit="LENGTH", description="From the middle of the circle to the middle of a machine",
                                **kw),
        "sweep": FloatProperty(name="Part of the circle", default=6.283185307179586, min=-6.283185307179586,
                               max=6.283185307179586, subtype="ANGLE", unit="ROTATION", precision=1,
                               description="360° is the whole circle. Less: from the original to the last copy", **kw),
        "turn_with": BoolProperty(name="Turn with it", default=True,
                                  description="Each copy turns along with the circle or line. Off: all look the same way "
                                              "as the original", **kw),
        "turn": FloatProperty(name="Turn each", default=0.0, subtype="ANGLE", unit="ROTATION", precision=1,
                              description="Turns every copy on its place by this much more (a machine's own front is "
                                          "along its X)", **kw),
        "offset": FloatProperty(name="Beside the line", default=0.0, soft_min=-50.0, soft_max=50.0, precision=3,
                                subtype="DISTANCE", unit="LENGTH",
                                description="How far beside the line they stand: to its left, a minus to its right", **kw),
        "line": StringProperty(name="Line", default="", options={"HIDDEN"},
                               description="The points of the line the copies stand on (world, metres)"),
        "line_from": StringProperty(name="Line from", default="", options={"HIDDEN"},
                                    description="Where the line came from: drawn, an edge, a road or a curve"),
        "on_ground": BoolProperty(name="Each on the ground", default=False,
                                  description="Every copy stands on the floor with its lowest point, whatever the height "
                                              "of the original or the line", **kw),
    }


_PATTERN_KINDS = [("LIGHT", "Light copy", "Shows the original; no parts or joints of its own", 0),
                  ("WORKING", "Working copy", "A copy with its own parts and joints", 1)]


class FRPatternCopy(bpy.types.PropertyGroup):
    """Task 0798: one place of a pattern and what stands there."""
    key: StringProperty(name="Place", description="Which place of the pattern this is")
    kind: EnumProperty(name="Kind", default="LIGHT", items=_PATTERN_KINDS + [
        ("OUT", "Left out", "Nothing stands here", 2)], description="What stands on this place")
    ob: PointerProperty(name="Copy", type=bpy.types.Object, description="The copy itself")
    uid: StringProperty(name="Copy's ID", description="The part ID of a working copy's model")
    place: FloatVectorProperty(name="Given place", size=16, description="Where the pattern put it")
    work: StringProperty(name="As made", description="What a working copy looked like when the pattern made it")


class FRPattern(bpy.types.PropertyGroup):
    """Task 0798: copies of one original in a row, grid, circle or along a line (``pattern.py``)."""
    key: StringProperty(name="Key", description="The pattern's own key")
    source: PointerProperty(name="Original", type=bpy.types.Object, description="What the copies are copies of")
    uid: StringProperty(name="Original's ID", description="The part ID of the original")
    coll: PointerProperty(name="Shown by light copies", type=bpy.types.Collection,
                          description="The original's objects, for its light copies")
    kind: EnumProperty(name="Kind", default="LIGHT", items=_PATTERN_KINDS,
                       description="What new places of this pattern get")
    foot: FloatVectorProperty(name="Foot", size=3, description="The middle of the original's box at its lowest point, "
                                                               "from where it stands at rest")
    size: FloatVectorProperty(name="Size", size=3, description="The original's box")
    rest: FloatVectorProperty(name="Rest place", size=16, description="Where the original stood when the copies were laid")
    copies: CollectionProperty(type=FRPatternCopy)


FRPattern.__annotations__.update(pattern_props())


class FRPlaceSettings(bpy.types.PropertyGroup):
    space: EnumProperty(name="Measured", default="WORLD", items=[
        ("WORLD", "World", "Positions and turns in the world's X / Y / Z (Z up)"),
        ("MODEL", "Model axes", "How far it is from where the CAD file has it, along and about the model's own axes "
                                "(0 = on its CAD place; a model: from where it was imported)")])
    x: FloatProperty(name="X", get=_place_get(0), set=_place_set(0), precision=1, step=100, description=_PLACE_TIP)
    y: FloatProperty(name="Y", get=_place_get(1), set=_place_set(1), precision=1, step=100, description=_PLACE_TIP)
    z: FloatProperty(name="Z", get=_place_get(2), set=_place_set(2), precision=1, step=100, description=_PLACE_TIP)
    rx: FloatProperty(name="X", get=_place_get(3), set=_place_set(3), precision=1, step=100, description=_TURN_TIP)
    ry: FloatProperty(name="Y", get=_place_get(4), set=_place_set(4), precision=1, step=100, description=_TURN_TIP)
    rz: FloatProperty(name="Z", get=_place_get(5), set=_place_set(5), precision=1, step=100, description=_TURN_TIP)
    step_move: EnumProperty(name="Step", default="10", items=_step_items(_place_core.STEP_MOVE, "move it"))
    step_turn: EnumProperty(name="Step", default="15", items=_step_items(_place_core.STEP_TURN, "turn it"))
    snap_move: EnumProperty(name="Snap", default="OFF", items=_snap_items(_place_core.SNAP_MOVE))
    snap_turn: EnumProperty(name="Snap", default="OFF", items=_snap_items(_place_core.SNAP_TURN))
    arrows: BoolProperty(name="Arrows and rings", default=True,
                         description="Shows arrows (move) and rings (turn) on what is selected while Place is open: "
                                     "drag one to move it along or turn it about that axis. Snap applies")
    # task 0523: Move by… – a distance along X / Y / Z (as Measured says) or along an edge picked on a part
    by_distance: FloatProperty(name="Distance", default=1.0, soft_min=-100.0, soft_max=100.0, precision=1,
                               subtype="DISTANCE", unit="LENGTH",
                               description="How far Move by moves what is selected (a minus moves it the other way)")
    by_axis: EnumProperty(name="Along", default="X", items=[
        ("X", "X", "Along X (World: the world's X; Model axes: the model's own X)", 0),
        ("Y", "Y", "Along Y (World: the world's Y; Model axes: the model's own Y)", 1),
        ("Z", "Z", "Along Z (World: up; Model axes: the model's own Z)", 2),
        ("EDGE", "Edge", "Along an edge you pick on a part with Pick an edge (e.g. a deck's side, a rail)", 3)],
        description="Which way Move by moves it")
    by_edge: FloatVectorProperty(name="Edge", size=3, default=(1.0, 0.0, 0.0),
                                 description="The direction of the edge picked for Move by (world)")
    by_edge_part: StringProperty(name="Edge on", default="",
                                 description="The part whose edge was picked for Move by")
    # task 0797: Drag over the ground – what the selected thing keeps (stored on the thing, not here)
    ground_height: FloatProperty(name="Height above it", get=_ground_height_get, set=_ground_height_set, precision=3,
                                 soft_min=-1.0, soft_max=5.0, min=-20.0, max=200.0, step=1, subtype="DISTANCE",
                                 unit="LENGTH",
                                 description="How far above the ground this thing stands: 0.2 m on blocks or mats, 0 on "
                                             "the ground itself. Kept for this thing; one that stands on the ground "
                                             "already moves at once")


# ---- exploded views (task 0480c): choices only – every place is worked out again from them (blender/xviews.py) ----

class FRExplodedPart(bpy.types.PropertyGroup):
    """One piece the user moved in an exploded view (or kept in place): its part ID and offset in its sub-assembly's
    frame."""
    uid: StringProperty(description="The part or sub-assembly's ID (fr_uid): it keeps its row through a model update")
    offset: FloatVectorProperty(name="Offset", size=3, subtype="TRANSLATION", unit="LENGTH",
                                description="How far the piece is from its CAD place, in its sub-assembly's frame, "
                                            "when the view is shown at 100 %")
    keep: BoolProperty(name="Keep in place", default=False,
                       description="This piece stays where the CAD file has it, whatever Explode does")
    # task 0480i (realistic take-apart): additions only
    order_only: BoolProperty(name="Order only", default=False,
                             description="This row only says how the piece leaves (together with others, its own "
                                         "part of the slider); where it goes is still worked out by Explode")
    together: StringProperty(name="Leaves together with", default="",
                             description="The group this piece leaves with as one piece in a realistic take-apart "
                                         "('' = on its own)")
    win_set: BoolProperty(name="Own window", default=False,
                          description="This piece moves in its own part of the Shown slider (From % … To %) instead "
                                      "of the one the realistic take-apart gave it")
    win_start: FloatProperty(name="From", default=0.0, min=0.0, max=100.0, subtype="PERCENTAGE",
                             description="Where on the Shown slider this piece starts to leave")
    win_end: FloatProperty(name="To", default=100.0, min=0.0, max=100.0, subtype="PERCENTAGE",
                           description="Where on the Shown slider this piece has left")
    # task 0551b (0550 row 23): a hand move grows and shrinks with the view's Spread, as Explode's own offsets do
    spread_at: FloatProperty(name="Made at Spread", default=0.0, min=0.0,
                             description="The view's Spread when this piece was moved by hand: at another Spread its "
                                         "move is that much longer or shorter (0 = it stays as it is)")


def _xv_clicked(self, context):
    from . import xview_client, xviews
    if xview_client.refuse(context.scene):     # task 0480g: the Client view's lock – the row clicked is put back
        return
    xviews.view_clicked(context.scene)


def _xv_field(self, context):
    """Task 0480g: a view's Kind / Spread typed under the Client view's lock is put back."""
    from . import xview_client
    xview_client.field_changed(self, context)


_xv_rename_core = _renamer("xview")


def _xv_renamed(self, context):
    """Task 0480g: a rename under the Client view's lock is put back; otherwise what refers to the view follows."""
    from . import xview_client
    if xview_client._BUSY[0]:
        return
    if xview_client.refuse(getattr(context, "scene", None)):
        return
    _xv_rename_core(self, context)


def _xv_kinds():
    from ..core import xviews as _xv
    return [(k, label, tip, n) for k, label, tip, n in _xv.KINDS]


def _xv_unscrew_get(self):
    """Task 0480j: "Unscrew fasteners" as drawn – As the kind says = on for a realistic take-apart."""
    from . import xviews
    return xviews.unscrew_on(self)


def _xv_unscrew_set(self, value):
    from . import xview_client, xviews
    scene = bpy.context.scene
    if xview_client.refuse(scene):
        return
    self.unscrew_mode = "ON" if value else "OFF"
    try:
        if self == xviews.active_view(scene) and xviews.shown_now(scene):
            xviews.show(scene)
        xviews.redraw()
    except Exception:  # noqa: BLE001
        pass


def _xv_trail_changed(self, context):
    """Task 0480h: a trail line setting changed: the 3D view draws again."""
    try:
        from . import xviews
        xviews.redraw()
    except Exception:  # noqa: BLE001
        pass


_XV_WIDTH = _raw_value("trail_width", 1.0, 0.3, None, _xv_trail_changed)
_XV_COLOUR = _raw_value("trail_colour", (0.278, 0.608, 0.161), 0.0, 1.0, _xv_trail_changed, kind=tuple)


class FRExplodedView(bpy.types.PropertyGroup):
    """A named exploded view (task 0480c): what it explodes, how, how far, and the pieces the user moved."""
    name: StringProperty(name="Name", default="Exploded view", update=_xv_renamed,
                         description="The exploded view's name. Double-click to rename")
    target: StringProperty(description="The ID of the sub-assembly it explodes ('' = the whole model)")
    kind: EnumProperty(name="Kind", items=_xv_kinds(), default="LEVELS", update=_xv_field,
                       description="How the pieces move apart. Press Explode to see a new kind")
    spread: FloatProperty(name="Spread", default=1.0, min=0.0, soft_max=3.0, precision=2, update=_xv_field,
                          description="How far the pieces move apart (1 = a gap of about a third of a piece; 2 = "
                                      "twice as far). Press Explode to see it – pieces you moved stay where you put "
                                      "them")
    parts: CollectionProperty(type=FRExplodedPart)
    # task 0480h: trail lines (additions only)
    trail: BoolProperty(name="Trail lines", default=False, update=_xv_trail_changed,
                        description="Draws a thin line from where each piece stands in its parent to where this view "
                                    "puts it. Also in stills, saved scenes, the turntable and the video; "
                                    "never saved as geometry")
    trail_dashed: BoolProperty(name="Dashed", default=False, update=_xv_trail_changed,
                               description="Draws the trail lines dashed instead of solid")
    trail_width: FloatProperty(name="Width", default=1.0, min=0.3, soft_max=4.0, precision=1,
                               get=_XV_WIDTH[0], set=_XV_WIDTH[1],
                               description="How thick the trail lines are: 1 = thin (about one pixel in a 2560 px "
                                           "picture), 2 = twice as thick")
    trail_colour: FloatVectorProperty(name="Colour", subtype="COLOR", size=3, min=0.0, max=1.0,
                                      default=(0.278, 0.608, 0.161),
                                      get=_XV_COLOUR[0], set=_XV_COLOUR[1],
                                      description="The colour of the trail lines (starts as Fresing Green)")
    # task 0480j: screws and nuts turn out along their thread (additions only)
    unscrew_mode: EnumProperty(name="Unscrew fasteners", default="AUTO",
                               items=[("AUTO", "As the kind says", "On for a realistic take-apart, off for the others", 0),
                                      ("ON", "On", "Screws and nuts turn out along their thread", 1),
                                      ("OFF", "Off", "Screws and nuts slide out without turning", 2)],
                               description="Whether screws and nuts turn out along their thread while they move")
    unscrew: BoolProperty(name="Unscrew fasteners", get=_xv_unscrew_get, set=_xv_unscrew_set,
                          description="Screws and nuts turn about their axis while they move out along it, as many "
                                      "turns as their thread is long for its pitch (at most 8). On by itself for a "
                                      "realistic take-apart. Shown on the slider, in the video, saved scenes and the "
                                      "3D web page")


class FRInstructions(bpy.types.PropertyGroup):
    """Make > Assembly instructions (PDF)… (task 0534): the form's choices – the only thing a project keeps of them."""
    view: StringProperty(name="Exploded view", default="",
                         description="The Realistic take-apart whose order the steps follow (played backwards)")
    camera: StringProperty(name="Camera", default="",
                           description="The camera whose direction every picture has ('' = the scene's camera)")
    quality: EnumProperty(name="Quality", default="draft",
                          items=[("draft", "Draft", "Quick pictures, half size", 0),
                                 ("preview", "Preview", "Better pictures, full size", 1),
                                 ("final", "Final", "The best pictures; takes longest", 2)],
                          description="How good the pictures are: Draft is quick, Final takes longest")
    paper: EnumProperty(name="Paper", default="A4",
                        items=[("A4", "A4", "A4 landscape", 0), ("A3", "A3", "A3 landscape", 1)],
                        description="The paper size of the PDF (landscape)")
    per_page: IntProperty(name="Steps per page", default=1, min=1, max=2,
                          description="One step a page (big pictures) or two steps a page (a shorter PDF)")
    balloons: BoolProperty(name="Item numbers on the pictures", default=True,
                           description="Draws the parts list's item numbers in circles beside the new parts of each "
                                       "step, with a line to the part")


def _anim_bars_toggled(self, context):
    """Task 0480d: "Steps on the time line" switched: the time lines draw again."""
    from . import anim_bars
    anim_bars.toggled(self, context)


# ---- task 0619: the Surroundings maker window and the floor plan under the floor (blender/maker_plan.py) ----

def _plan_call(name):
    def update(self, context):
        from . import maker_plan
        scene = self.id_data if isinstance(self.id_data, bpy.types.Scene) else context.scene
        said = getattr(maker_plan, name)(scene)
        if isinstance(said, str) and said:
            maker_plan.tell(said)                       # task 0619: e.g. the PDF is not on this PC any more
    return update


def _plan_get(key, default):
    def get(self):
        return float(self.get(key, default))
    return get


def _plan_put(key):
    def put(self, value):
        from . import maker_plan
        maker_plan.set_field(self.id_data, self, key, value)
    return put


# ---- task 0620a: the workshop's settings (blender/maker_workshop.py; DESIGN tasks/0620_prep §3) ----
# The workshop is ONE JSON text (``FRMaker.workshop``). The fields of the picked room / wall / opening / column /
# corner are get / set: nothing stored twice, and no ``update=`` (0498: an update re-evaluates the whole scene at every
# set, ~150 ms at 25,000 objects). A set makes the change through maker_workshop and rebuilds in place.

def _ws_item(self, kind):
    from . import maker_workshop as MW
    try:
        k, ident, item = MW.picked(self.id_data)
    except Exception:  # noqa: BLE001 – a redraw never stops
        return None, ""
    return (item, ident) if k == kind else (None, "")


def _ws_num(kind, key, default=0.0, conv=float):
    """A number of the picked item; an optional one left to the size table shows the table's value."""
    def get(self):
        item, _ident = _ws_item(self, kind)
        if item is None:
            return conv(default)
        try:
            if kind == "corner":
                return conv(item["xy".index(key)])
            v = getattr(item, key)
            if v is None:
                from . import maker_workshop as MW
                return conv(MW.by_size(self.id_data, kind, item, key))
            return conv(v) if not isinstance(v, str) else conv(default)
        except (TypeError, ValueError, AttributeError, IndexError):
            return conv(default)

    def put(self, value):
        from . import maker_workshop as MW
        item, _ident = _ws_item(self, kind)
        if item is not None:
            v = conv(value)
            if isinstance(v, float):
                v = round(v, 6)          # the field is float32: 0.4 arrives as 0.4000000059604645
            MW.set_picked(self.id_data, **{key: v})
    return get, put


def _ws_text(kind, key):
    def get(self):
        item, _ident = _ws_item(self, kind)
        v = getattr(item, key, "") if item is not None else ""
        return v if isinstance(v, str) else ""

    def put(self, value):
        from . import maker_workshop as MW
        item, _ident = _ws_item(self, kind)
        if item is not None and getattr(item, key, None) != value:
            MW.set_picked(self.id_data, **{key: str(value)})
    return get, put


def _ws_bool(kind, key):
    def get(self):
        item, _ident = _ws_item(self, kind)
        return bool(getattr(item, key, False)) if item is not None else False

    def put(self, value):
        from . import maker_workshop as MW
        item, _ident = _ws_item(self, kind)
        if item is not None:
            MW.set_picked(self.id_data, **{key: bool(value)})
    return get, put


def _ws_enum(kind, key, values, other=None):
    """An enum of the picked item: ``values`` = the stored choices in the order of the enum's numbers; ``other`` =
    the number shown for a stored value that is none of them (a ridge given as an angle)."""
    def get(self):
        item, _ident = _ws_item(self, kind)
        v = getattr(item, key, None) if item is not None else None
        if v in values:
            return values.index(v)
        return other if other is not None and item is not None else 0

    def put(self, value):
        from . import maker_workshop as MW
        item, _ident = _ws_item(self, kind)
        if item is None or not 0 <= value < len(values) or values[value] is None:
            return
        if getattr(item, key, None) != values[value]:
            MW.set_picked(self.id_data, **{key: values[value]})
    return get, put


def _ws_sized(kind, keys):
    """An ENUM_FLAG of which optional settings of the picked item are left to the size table (stored as None)."""
    def get(self):
        item, _ident = _ws_item(self, kind)
        if item is None:
            return 0
        return sum(1 << i for i, k in enumerate(keys) if getattr(item, k, 0) is None)

    def put(self, value):
        from . import maker_workshop as MW
        item, _ident = _ws_item(self, kind)
        if item is None:
            return
        change = {}
        for i, k in enumerate(keys):
            now = getattr(item, k, 0) is None
            want = bool(value & (1 << i))
            if want and not now:
                change[k] = None
            elif now and not want:
                shown = MW.by_size(self.id_data, kind, item, k)
                change[k] = round(shown, 6) if shown > 0 else _WS_OWN.get(k, 1.0)
        if change:
            MW.set_picked(self.id_data, **change)
    return get, put


_WS_OWN = {"light_width": 1.5, "height": 6.0}        # a number to start from when "by size" shows none


def _ws_ridge_angle():
    def get(self):
        item, _ident = _ws_item(self, "room")
        v = getattr(item, "ridge", None) if item is not None else None
        return float(v) if isinstance(v, (int, float)) else 0.0

    def put(self, value):
        from . import maker_workshop as MW
        item, _ident = _ws_item(self, "room")
        if item is not None:
            MW.set_picked(self.id_data, ridge=round(float(value), 6))
    return get, put


def _ws_roof_put(self, value):
    """The room's roof kind; a roof angle the new kind does not take is brought into its range in the same change (task
    0624b: a 6° pitched roof turned saw-tooth takes 10°), so one change, one undo step."""
    from ..core import workshop as W
    from . import maker_workshop as MW
    item, _ident = _ws_item(self, "room")
    if item is None or not 0 <= value < len(_ROOF) or item.roof == _ROOF[value]:
        return
    change = {"roof": _ROOF[value]}
    rng = W.PITCH_RANGE.get(_ROOF[value])
    if rng is not None and W._is_num(item.pitch) and not rng[0] <= item.pitch <= rng[1]:
        change["pitch"] = min(max(float(item.pitch), rng[0]), rng[1])
    MW.set_picked(self.id_data, **change)


def _ws_detail_get(self):
    return self.get("detail", 1)


def _ws_detail_put(self, value):
    from . import maker_workshop as MW
    MW.set_detail(self.id_data, ("SHELL", "FULL")[value])


_ROOM_SIZED = ("light_width", "parapet", "overhang", "column_bay", "column_across", "lamp_spacing", "lamp_drop")
_ROOF = ("flat", "pitched", "mono", "open", "sawtooth")       # task 0624b: sawtooth at the end
_RIDGE = ("long", "short", None)
_COLUMNS = ("none", "walls", "grid")
_LAMPS = ("none", "highbay", "line")
_OPENING_KINDS = ("door", "double", "roller", "sectional", "gate", "window")
_OPENING_ITEMS = [("DOOR", "Personnel door", "A single door for people", 0),
                  ("DOUBLE", "Double door", "A door with two leaves", 1),
                  ("ROLLER", "Roller door", "A door that rolls up into a hood over the opening", 2),
                  ("SECTIONAL", "Sectional door", "A door of panels that runs up along tracks under the roof", 3),
                  ("GATE", "Gate", "A wide gate with two leaves", 4),
                  ("WINDOW", "Window", "A window with its frame and glass", 5)]
_WS = {}


def _ws(name, *args, **kw):
    """get / set pair, kept by name (Blender keeps the functions)."""
    _WS[name] = args[0](*args[1:], **kw)
    return _WS[name]


# ---- task 0623b: the picked crane on the Workshop tab's step 6 Cranes (blender/ops_maker_cranes.py) ----
# Its own choices go into its entry of the workshop's text (``maker_cranes.set_crane``), the runway's into the runway
# (``set_runway``): one workshop change each, get / set like the fields above – nothing stored twice, no ``update=``.

def _kc():
    from . import ops_maker_cranes
    return ops_maker_cranes


def _kc_own(key, default, conv=float):
    def get(self):
        try:
            v = _kc().own_value(self.id_data, key, default)
            return conv(v)
        except Exception:  # noqa: BLE001 – a redraw never stops
            return conv(default)

    def put(self, value):
        v = conv(value)
        if isinstance(v, float):
            v = round(v, 6)
        _kc().set_own(self.id_data, **{key: v})
    return get, put


def _kc_enum(key, values, default, owner="own"):
    """An enum of the picked crane (``owner`` "own") or of its runway ("runway"); ``values`` = the stored values in
    the order of the enum's numbers."""
    def get(self):
        try:
            K = _kc()
            v = (K.own_value if owner == "own" else K.runway_value)(self.id_data, key, default)
        except Exception:  # noqa: BLE001
            v = default
        return values.index(v) if v in values else values.index(default)

    def put(self, value):
        if 0 <= value < len(values):
            K = _kc()
            (K.set_own if owner == "own" else K.set_runway)(self.id_data, **{key: values[value]})
    return get, put


def _kc_bay_get(self):
    try:
        v = _kc().runway_value(self.id_data, "bay", 0)
        return int(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else 0
    except Exception:  # noqa: BLE001
        return 0


def _kc_bay_put(self, value):
    _kc().set_runway(self.id_data, bay=int(value))


def _kc_along_get(self):                 # task 0834a: the runway along the room, or across it
    try:
        return 1 if _kc().runway_value(self.id_data, "along", "") == "cross" else 0
    except Exception:  # noqa: BLE001
        return 0


def _kc_along_put(self, value):
    _kc().set_along(self.id_data, "cross" if value else "")


def _kc_rail_auto_get(self):
    try:
        return _kc().runway_value(self.id_data, "rail_z", None) is None
    except Exception:  # noqa: BLE001
        return True


def _kc_rail_auto_put(self, value):
    K = _kc()
    if value:
        K.set_runway(self.id_data, rail_z=None)
    elif K.runway_value(self.id_data, "rail_z", None) is None:
        shown = K.rail_shown(self.id_data)
        K.set_runway(self.id_data, rail_z=round(shown, 2) if shown > 0 else 6.0)


def _kc_rail_get(self):
    try:
        return _kc().rail_shown(self.id_data)
    except Exception:  # noqa: BLE001
        return 0.0


def _kc_rail_put(self, value):
    _kc().set_runway(self.id_data, rail_z=round(float(value), 6))


def _kc_name_get(self):
    try:
        K = _kc()
        got = K.picked(self.id_data)
        return K.name_of(got[2]) if got else ""
    except Exception:  # noqa: BLE001
        return ""


def _kc_name_put(self, value):
    if value.strip():
        _kc().set_own(self.id_data, name=value.strip())


_KC_ROOMS: list = []                     # the room choices (kept alive while Blender shows them)


def _kc_room_items(self, context):
    try:
        rooms = _kc().rooms(self.id_data)
    except Exception:  # noqa: BLE001
        rooms = []
    _KC_ROOMS[:] = [(r.id, r.name or f"Room {r.id}", f"The room {r.name or r.id}", i) for i, r in enumerate(rooms)] \
        or [("NONE", "No room yet", "Draw the walls first: a room appears when walls close round it", 0)]
    return _KC_ROOMS


def _kc_room_index(self, rid):
    _kc_room_items(self, None)
    return next((i for i, it in enumerate(_KC_ROOMS) if it[0] == rid), 0)


def _kc_room_get(self):
    try:
        got = _kc().picked(self.id_data)
        return _kc_room_index(self, got[1].get("room") if got else "")
    except Exception:  # noqa: BLE001
        return 0


def _kc_room_put(self, value):
    _kc_room_items(self, None)
    if 0 <= value < len(_KC_ROOMS) and _KC_ROOMS[value][0] != "NONE":
        _kc().set_runway(self.id_data, room=_KC_ROOMS[value][0])


def _kc_add_room_get(self):
    try:
        return _kc_room_index(self, _kc().add_room(self.id_data))
    except Exception:  # noqa: BLE001
        return 0


def _kc_add_room_put(self, value):
    _kc_room_items(self, None)
    if 0 <= value < len(_KC_ROOMS) and _KC_ROOMS[value][0] != "NONE":
        _kc().set_add_room(_KC_ROOMS[value][0])


def _kc_paint(key):
    def get(self):
        try:
            return _kc().colour_rgb(self.id_data, key)
        except Exception:  # noqa: BLE001
            return (0.5, 0.5, 0.5)
    return get


_KC_GIRDERS = (1, 2)
_KC_CONTROL = ("PENDANT", "RADIO")
_KC_WALKWAY = ("AUTO", "YES", "NO")
_KC_ON = ("auto", "columns", "walls")
_KC = {"cap": _kc_own("capacity_t", 10.0), "hook": _kc_own("hook_low", 0.8),
       "remote": _kc_own("remote", True, bool), "gird": _kc_enum("girders", _KC_GIRDERS, 2),
       "ctl": _kc_enum("control", _KC_CONTROL, "PENDANT"), "walk": _kc_enum("walkway", _KC_WALKWAY, "AUTO"),
       "on": _kc_enum("on", _KC_ON, "auto", owner="runway")}


# ---- task 0622b: a door that opens (blender/maker_doors.py, DESIGN tasks/0622_prep §6) ----
# The picked door's hand / gate style / swing / roll are keys of its opening's ``more`` (one workshop change each, the
# door follows). Its Open slider moves the door's joint only – no workshop rebuild (0.36 s a step at 25k objects): the
# joint is the truth and is saved as joints are. ``Opening.open`` is written only when the page changes what the door
# is (kind, hand, style – the door may be made again and then starts there: DESIGN Q2 ★).

def _door(self):
    """(opening id, opening, its joint or None) of the picked opening when it is a door that opens, else None."""
    from ..core import workshop_doors as D
    item, ident = _ws_item(self, "opening")
    if item is None or not D.opens(item):
        return None
    from . import maker_doors
    try:
        j = maker_doors.joint(self.id_data, ident)
    except Exception:  # noqa: BLE001 – a redraw never stops
        j = None
    return ident, item, j


def _door_share(scene, j) -> float:
    """How far the door's joint stands open: 0 closed … 1 as far as its limit goes."""
    from . import joints
    lo, hi = joints.limits(j)
    if hi - lo <= 1e-9:
        return 0.0
    return min(max((joints.get_value(j) - lo) / (hi - lo), 0.0), 1.0)


def _door_open_now(scene, j):
    """The joint's value as the opening's ``open`` (a share of the model's travel, which ``maker_doors.make``
    multiplies back: a hinged leaf's travel is 90°, a slide's its upper limit)."""
    from . import joints
    if j is None:
        return None
    lo, hi = joints.limits(j)
    travel = math.radians(90.0) if j.kind == "ROTATE" else hi
    if travel <= 1e-9:
        return 0.0
    return round(min(max(joints.get_value(j) / travel, 0.0), 1.0), 4)


_ws("oo", _ws_num, "opening", "open")              # a still opening's drawn open (0620)


def _op_open_get(self):
    d = _door(self)
    if d is not None and d[2] is not None:
        return _door_share(self.id_data, d[2])
    return _WS["oo"][0](self)


def _op_open_set(self, value):
    d = _door(self)
    if d is not None and d[2] is not None:
        from . import joints
        j = d[2]
        lo, hi = joints.limits(j)
        joints.set_value(j, lo + min(max(float(value), 0.0), 1.0) * (hi - lo))
        return
    _WS["oo"][1](self, value)


def _op_kind_set(self, value):
    """A new kind: a door that opens and stays one starts where the old one stood."""
    from . import maker_workshop as MW
    item, _ident = _ws_item(self, "opening")
    if item is None or not 0 <= value < len(_OPENING_KINDS) or item.kind == _OPENING_KINDS[value]:
        return
    change = {"kind": _OPENING_KINDS[value]}
    d = _door(self)
    if d is not None and _OPENING_KINDS[value] != "window":
        now = _door_open_now(self.id_data, d[2])
        if now is not None:
            change["open"] = now
    MW.set_picked(self.id_data, **change)


def _door_choice(key, values, default):
    """get / set of one door choice in the picked opening's ``more`` (``values`` in the enum's order; None for the
    swing angle, kept in radians on the page and in degrees in the text)."""
    def get(self):
        from ..core import workshop_doors as D
        d = _door(self)
        if d is None:
            return default
        v = getattr(D.door_of(d[1]), key)
        if values is None:
            return math.radians(v)
        return values.index(v) if v in values else 0

    def put(self, value):
        from . import maker_workshop as MW
        from ..core import workshop as W
        d = _door(self)
        if d is None:
            return
        oid, item, j = d
        v = round(math.degrees(value), 4) if values is None else values[value]
        if values is None:
            v = min(max(v, 30.0), 180.0)
        if (item.more or {}).get(key) == v:
            return
        now = _door_open_now(self.id_data, j)

        def edit(ws):
            o = ws.opening(oid)
            more = dict(o.more or {})
            more[key] = v
            o.more = more
            if now is not None:
                o.open = now
        try:
            MW._change(self.id_data, edit, opening=oid)
        except W.WorkshopError as e:
            from . import maker_plan
            maker_plan.tell(str(e))
    return get, put


_DOOR = {"hand": _door_choice("hand", ("left", "right"), 0),
         "style": _door_choice("style", ("swing", "sliding"), 0),
         "swing": _door_choice("swing", None, math.radians(90.0)),
         "hood": _door_choice("hood", ("open", "box"), 0)}


class FRPlanLayer(bpy.types.PropertyGroup):
    name: StringProperty(name="Layer", description="A layer of the DXF plan")
    use: BoolProperty(
        name="Show", default=True, update=_plan_call("layers_changed"),
        description="Shows this layer's lines in the plan on the floor, and lets walls snap to them. Layers the "
                    "drawing had switched off or frozen start unticked")
    count: IntProperty(default=0, description="How many lines and arcs this layer has")


class FRPlan(bpy.types.PropertyGroup):
    object: PointerProperty(type=bpy.types.Object, description="The plan on the floor (an image in the view)")
    image: PointerProperty(type=bpy.types.Image, description="The plan's picture, packed in the project")
    text: PointerProperty(type=bpy.types.Text, description="A DXF plan's own text, packed in the project")
    kind: EnumProperty(
        name="Kind", default="PICTURE", description="What the plan was made from",
        items=[("PICTURE", "Picture", "A photo or a scan (PNG, JPG …), packed as it came"),
               ("PDF", "PDF page", "One page of a PDF, drawn at 150 dpi, with its lines for snapping"),
               ("DXF", "DXF drawing", "A DXF from a CAD program: to scale, with its layers")])
    file_name: StringProperty(name="File", description="The name of the file the plan came from")
    source_path: StringProperty(
        name="From", description="Where the plan's file was when it was loaded (used to pick another PDF page; the "
                                 "plan itself is inside the project)")
    file_bytes: IntProperty(default=0, description="The loaded picture's size in bytes (for the offer to make a big "
                                                   "photo smaller)")
    page: IntProperty(
        name="Page", default=1, min=1, update=_plan_call("page_changed"),
        description="Which page of the PDF lies on the floor. The PDF must still be where it was loaded from")
    pages: IntProperty(default=0, description="How many pages the PDF has")
    # task 0701: the placement and Fade are get / set (0498: an ``update=`` re-evaluated the whole scene at every set,
    # 142 ms a Fade step at 25k objects); stored as the group's own ID properties under the same names, so a project
    # saved before reads the same. A typed X / Y / Turn / Scale moves what was drawn over the plan with it.
    unit_m: FloatProperty(name="Scale", default=1.0, min=1e-9, precision=6, get=_plan_get("unit_m", 1.0),
                          set=_plan_put("unit_m"),
                          description="Metres on the floor per pixel of the picture (per metre of a DXF). Set the "
                                      "scale with two clicks sets it for you. The walls drawn over the plan follow")
    turn: FloatProperty(name="Turn", default=0.0, subtype="ANGLE", get=_plan_get("turn", 0.0), set=_plan_put("turn"),
                        description="How far the plan is turned on the floor, anticlockwise seen from above. The "
                                    "walls drawn over the plan turn with it")
    x: FloatProperty(name="X", default=0.0, subtype="DISTANCE", unit="LENGTH", get=_plan_get("x", 0.0),
                     set=_plan_put("x"),
                     description="Where the plan's own lower left corner lies on the floor, along X. The walls drawn "
                                 "over the plan move with it")
    y: FloatProperty(name="Y", default=0.0, subtype="DISTANCE", unit="LENGTH", get=_plan_get("y", 0.0),
                     set=_plan_put("y"),
                     description="Where the plan's own lower left corner lies on the floor, along Y. The walls drawn "
                                 "over the plan move with it")
    u0: FloatProperty(default=0.0, description="The picture's lower left corner in the plan's own units")
    v0: FloatProperty(default=0.0, description="The picture's lower left corner in the plan's own units")
    w: FloatProperty(default=1.0, description="The picture's width in the plan's own units")
    h: FloatProperty(default=1.0, description="The picture's height in the plan's own units")
    scaled: BoolProperty(default=False, description="The plan's scale was set (by two clicks, or a DXF's own)")
    fade: FloatProperty(
        name="Fade", default=0.85, min=0.1, max=1.0, subtype="FACTOR", get=_plan_get("fade", 0.85),
        set=_plan_put("fade"),
        description="How strongly the plan shows on the floor: 100 % is the drawing as it is, less lets the floor "
                    "and the machine show through")
    in_picture: BoolProperty(
        name="Show in the picture", default=False, update=_plan_call("in_picture_changed"),
        description="Puts the plan into renders and videos too, lying on the floor. Off: you see it only while you "
                    "work (never by itself in a picture)")
    layers: CollectionProperty(type=FRPlanLayer)
    layer_index: IntProperty(name="Selected layer", default=0,
                             description="The layer picked in the list of the plan's DXF layers")
    unit_text: StringProperty(default="", description="The DXF's own unit, in words")
    left_out: StringProperty(default="", description="What the DXF reader left out, by kind (texts, hatches …)")


# ---- task 0627b: the Outdoor tab's terrain (blender/maker_terrain.py, ops_maker_terrain.py, maker_map.py) ----
# Settings that change while the user works are plain or get / set – never update= (task 0498: an update= property
# makes Blender evaluate the whole scene at every set). The get / set ones read and write the terrain itself (its
# slots and its pad live in the terrain's one store), so nothing is kept twice.

_TERRAIN_KINDS = [("grass", "Grass", "Grass: a soft green ground", 0),
                  ("gravel", "Gravel", "Loose stones: a yard, a path, a road's shoulder", 1),
                  ("sand", "Sand", "Sand: a beach, a building site", 2),
                  ("asphalt", "Asphalt", "A road's dark surface", 3),
                  ("concrete", "Concrete", "A concrete slab: the machine's pad, a quay, a yard", 4),
                  ("rock", "Rock", "Bare rock", 5),
                  ("mud", "Mud", "Wet soft ground", 6),
                  ("snow", "Snow", "Snow lying on the ground", 7)]


def _tr_view_get(self):
    from . import maker_map
    return ("3D", "MAP", "CAMERA").index(maker_map.view(self.id_data))


def _tr_view_set(self, value):
    from . import maker_map
    maker_map.set_view(self.id_data, ("3D", "MAP", "CAMERA")[value])


def _tr_pad_get(key, fallback):
    def get(self):
        from . import maker_terrain
        return float(maker_terrain.pad_settings(self.id_data).get(key, fallback))
    return get


def _tr_pad_set(key):
    def put(self, value):
        from . import maker_terrain
        maker_terrain.set_pad(self.id_data, **{key: float(value)})
    return put


def _tr_kind_get(self):
    from . import maker_terrain
    kinds = [k[0] for k in _TERRAIN_KINDS]
    kind = maker_terrain.slot_kind(self.id_data, self.slot)
    return kinds.index(kind) if kind in kinds else 0


def _tr_kind_set(self, value):
    from . import maker_terrain
    maker_terrain.set_kind(self.id_data, self.slot, _TERRAIN_KINDS[value][0])


def _pl_get(key):
    """Task 0628c: the picked plant layer's setting (``ops_maker_scatter.setting``) – nothing stored here."""
    def get(self):
        from . import ops_maker_scatter
        return ops_maker_scatter.setting(self.id_data, key)
    return get


def _pl_set(key):
    def set_(self, value):
        from . import ops_maker_scatter
        ops_maker_scatter.set_setting(self.id_data, key, value)
    return set_


def _plant_grows_items():
    from ..core import scatter as _S
    return [(k.id, k.words, f"Spaced, sized and placed on the ground like {k.words.lower()}", i)
            for i, k in enumerate(k for k in _S.KINDS.values() if not k.dense)]


_PLANT_GROWS = _plant_grows_items()


class FRMakerOutdoor(bpy.types.PropertyGroup):
    """The Outdoor tab's choices (task 0627b). The terrain itself (its heights, paint, slots and pad) is one store on
    the terrain's collection (``maker_terrain.STORE``), not here."""
    size: EnumProperty(
        name="Size", default="MEDIUM",
        description="How large the ground round the machine is made. Make terrain makes it; you can grow it later",
        items=[("SMALL", "Small", "120 x 120 m round the machine", 0),
               ("MEDIUM", "Medium", "250 x 250 m round the machine", 1),
               ("LARGE", "Large", "500 x 500 m round the machine", 2),
               ("TYPED", "Typed", "The width and depth typed below", 3)])
    width: FloatProperty(
        name="Width", default=250.0, min=10.0, max=20000.0, subtype="DISTANCE", unit="LENGTH",
        description="How wide (along X) the ground is made when Size is Typed. A very large one is only warned about")
    depth: FloatProperty(
        name="Depth", default=250.0, min=10.0, max=20000.0, subtype="DISTANCE", unit="LENGTH",
        description="How deep (along Y) the ground is made when Size is Typed. A very large one is only warned about")
    step: EnumProperty(
        name="Detail", default="0.5",
        description="How far apart the ground's points are. Finer shows smaller shapes but uses more memory. It is "
                    "fixed once the terrain is made",
        items=[("0.25", "0.25 m", "Very fine: small shapes, 4 x the memory of 0.5 m", 0),
               ("0.5", "0.5 m", "Fine: the usual choice", 1),
               ("1", "1 m", "Coarse: for large areas", 2),
               ("2", "2 m", "Very coarse: for very large areas", 3)])
    brush: EnumProperty(
        name="Brush", default="RAISE",
        description="What the brush does where you drag it over the ground",
        items=[("RAISE", "Raise", "Lifts the ground under the brush", "TRIA_UP", 0),
               ("LOWER", "Lower", "Lowers the ground under the brush", "TRIA_DOWN", 1),
               ("SMOOTH", "Smooth", "Evens out bumps and sharp edges", "MOD_SMOOTH", 2),
               ("FLATTEN", "Flatten", "Makes the ground level at the height where you first press", "MESH_PLANE", 3),
               ("ROUGHEN", "Roughen", "Adds small random bumps", "MOD_NOISE", 4),
               ("RESET", "Reset", "Brings the ground back to the machine's floor level", "LOOP_BACK", 5),
               ("PAINT", "Paint", "Paints the picked ground kind", "BRUSH_DATA", 6),
               ("ERASE", "Erase", "Takes paint off: back to the first ground kind", "TRASH", 7)])
    radius: FloatProperty(
        name="Size", default=8.0, min=0.25, max=200.0, subtype="DISTANCE", unit="LENGTH",
        description="The brush's radius. [ and ] change it while you paint")
    strength: FloatProperty(
        name="Strength", default=0.5, min=0.01, max=1.0, subtype="FACTOR",
        description="How much each touch of the brush changes the ground")
    hardness: FloatProperty(
        name="Hardness", default=0.0, min=0.0, max=1.0, subtype="FACTOR",
        description="0: a soft brush that fades to its edge. 1: full strength right up to its edge")
    spacing: FloatProperty(
        name="Spacing", default=0.25, min=0.05, max=2.0, subtype="FACTOR",
        description="How far the brush moves between two touches, as a share of its radius: smaller gives a smoother "
                    "stroke")
    pressure: BoolProperty(
        name="Pen pressure", default=True,
        description="With a drawing pen, pressing harder makes the brush stronger")
    flatten_typed: BoolProperty(
        name="Typed height", default=False,
        description="Flatten to the height typed beside it, instead of the height where you first press")
    flatten_height: FloatProperty(
        name="Height", default=0.0, min=-500.0, max=500.0, subtype="DISTANCE", unit="LENGTH",
        description="The height Flatten makes the ground when Typed height is on (0 = the machine's floor)")
    slot: IntProperty(
        name="Ground kind", default=1, min=0, max=7,
        description="The ground kind Paint puts down (the first one is what Erase gives back)")
    edge_noise: FloatProperty(
        name="Ragged edge", default=0.35, min=0.0, max=1.0, subtype="FACTOR",
        description="How ragged the edge of painted ground is: 0 = a clean round edge")
    view: EnumProperty(
        name="View", get=_tr_view_get, set=_tr_view_set,
        description="How the window's view shows the ground",
        items=[("3D", "3D", "The ground in 3D, as you turned the view", "VIEW3D", 0),
               ("MAP", "Map", "A map from above: the ground kinds in colour, hill shading and height lines every 1 m",
                "IMAGE_DATA", 1),
               ("CAMERA", "Camera", "Through the scene's camera, as the picture will show it",
                "CAMERA_DATA", 2)])
    pad_margin: FloatProperty(
        name="Pad margin", min=0.0, max=50.0, subtype="DISTANCE", unit="LENGTH",
        get=_tr_pad_get("margin", 2.0), set=_tr_pad_set("margin"),
        description="How far the flat pad under the machine reaches beyond the machine on every side")
    pad_slope: FloatProperty(
        name="Pad slope", min=0.0, max=100.0, subtype="DISTANCE", unit="LENGTH",
        get=_tr_pad_get("slope", 6.0), set=_tr_pad_set("slope"),
        description="Over how far the ground blends from the pad back to your own ground")
    slot_kind: EnumProperty(
        name="Kind", get=_tr_kind_get, set=_tr_kind_set, items=_TERRAIN_KINDS,
        description="What the picked ground kind is: its look, its grip for vehicles and what grows on it follow it")
    plants_density: FloatProperty(
        name="Density", min=0.0, max=1.0, subtype="FACTOR", get=_pl_get("density"), set=_pl_set("density"),
        description="How thickly the picked layer grows where it is painted: 1 = as close as its kind grows, 0.5 = half "
                    "as many. Its plants are worked out again at once")
    plants_size: FloatProperty(
        name="Size", min=0.25, max=4.0, soft_min=0.5, soft_max=2.0, get=_pl_get("size"), set=_pl_set("size"),
        description="How large the picked layer's plants are, times their kind's own sizes (1 = as the kind grows; "
                    "each plant still varies a little)")
    plants_show: BoolProperty(
        name="Show in the view", get=_pl_get("show"), set=_pl_set("show"),
        description="Show the picked layer in the window's view. Renders always show it: switch it off when a dense "
                    "forest slows the view")
    plants_full_view: BoolProperty(
        name="Full plants in the view", get=_pl_get("full"), set=_pl_set("full"),
        description="Draw every plant in the view as it renders. Off: plants far off are simple shapes, so a forest "
                    "still turns smoothly (renders always show them in full)")
    plants_cull_view: BoolProperty(
        name="Only what the camera sees", get=_pl_get("cull"), set=_pl_set("cull"),
        description="Show in the view only the plants the scene's camera can see (and those near it). Off: every plant")
    plants_grows: EnumProperty(
        name="Grows like", items=_PLANT_GROWS, get=_pl_get("grows"), set=_pl_set("grows"),
        description="A prop from the picker is spaced, sized and placed on the ground like this kind: Conifers for a "
                    "tree, Boulders for a rock scan")


# ---- task 0624b: the Workshop tab's 7 Mezzanines and 8 Floor markings (blender/ui_maker_mezz.py) ----
# The picked mezzanine's / marking's / stair's fields read its dict in the workshop's text and write it through
# 0624a's change calls (one workshop change, one undo step each) – get / set, nothing stored twice, no ``update=``.

def _mz():
    from . import ui_maker_mezz
    return ui_maker_mezz


def _mz_num(kind, key, default, conv=float):
    def get(self):
        try:
            v = _mz().value(self.id_data, kind, key, default)
            return conv(v) if not isinstance(v, (str, bool, list, dict)) else conv(default)
        except Exception:  # noqa: BLE001 – a redraw never stops
            return conv(default)

    def put(self, value):
        v = conv(value)
        _mz().set_value(self.id_data, kind, **{key: round(v, 6) if isinstance(v, float) else v})
    return get, put


def _mz_enum(kind, key, values, default):
    def get(self):
        try:
            v = _mz().value(self.id_data, kind, key, default)
        except Exception:  # noqa: BLE001
            v = default
        return values.index(v) if v in values else values.index(default)

    def put(self, value):
        if 0 <= value < len(values):
            M = _mz()
            if M.value(self.id_data, kind, key, default) != values[value]:
                M.set_value(self.id_data, kind, **{key: values[value]})
    return get, put


def _mz_stair_num(key, default):
    def get(self):
        try:
            v = _mz().stair_value(self.id_data, key, default)
            return float(v) if not isinstance(v, (str, bool)) else float(default)
        except Exception:  # noqa: BLE001
            return float(default)

    def put(self, value):
        _mz().set_stair(self.id_data, **{key: round(float(value), 6)})
    return get, put


def _mz_stair_enum(key, values, default):
    def get(self):
        try:
            v = _mz().stair_value(self.id_data, key, default)
        except Exception:  # noqa: BLE001
            v = default
        return values.index(v) if v in values else values.index(default)

    def put(self, value):
        if 0 <= value < len(values):
            M = _mz()
            if M.stair_value(self.id_data, key, default) != values[value]:
                M.set_stair(self.id_data, **{key: values[value]})
    return get, put


def _mz_turn_get(self):
    try:
        return float(_mz().turn_shown(self.id_data))
    except Exception:  # noqa: BLE001
        return 0.0


def _mz_turn_put(self, value):
    _mz().set_value(self.id_data, "mezzanine", turn=round(float(value), 6))


def _mz_turn_auto_get(self):
    try:
        return _mz().value(self.id_data, "mezzanine", "turn", None) is None
    except Exception:  # noqa: BLE001
        return True


def _mz_turn_auto_put(self, value):
    M = _mz()
    if value:
        M.set_value(self.id_data, "mezzanine", turn=None)
    elif M.value(self.id_data, "mezzanine", "turn", None) is None:
        M.set_value(self.id_data, "mezzanine", turn=round(float(M.turn_shown(self.id_data)), 4))


_MZ_ROOMS: list = []                     # the room choices (kept alive while Blender shows them)


def _mz_room_items(self, context):
    try:
        rooms = _mz().rooms(self.id_data)
    except Exception:  # noqa: BLE001
        rooms = []
    _MZ_ROOMS[:] = [(r.id, r.name or f"Room {r.id}", f"The room {r.name or r.id}", i) for i, r in enumerate(rooms)] \
        or [("NONE", "No room yet", "Draw the walls first: a room appears when walls close round it", 0)]
    return _MZ_ROOMS


def _mz_room_get(self):
    _mz_room_items(self, None)
    try:
        rid = _mz().add_room(self.id_data)
    except Exception:  # noqa: BLE001
        rid = ""
    return next((i for i, it in enumerate(_MZ_ROOMS) if it[0] == rid), 0)


def _mz_room_put(self, value):
    _mz_room_items(self, None)
    if 0 <= value < len(_MZ_ROOMS) and _MZ_ROOMS[value][0] != "NONE":
        _mz().set_add_room(_MZ_ROOMS[value][0])


def _mz_side_get(self):
    return 0 if _mz()._S["side"] == "back" else 1


def _mz_side_put(self, value):
    _mz()._S["side"] = ("back", "front")[value] if 0 <= value < 2 else "back"


_MZ = {"len": _mz_num("mezzanine", "length", 6.0), "dep": _mz_num("mezzanine", "depth", 4.0),
       "deck": _mz_num("mezzanine", "deck", 3.0), "x": _mz_num("mezzanine", "x", 0.0),
       "y": _mz_num("mezzanine", "y", 0.0), "rails": _mz_enum("mezzanine", "rails", ("free", "all", "none"), "free"),
       "s_edge": _mz_stair_enum("edge", ("front", "right", "back", "left"), "front"),
       "s_at": _mz_stair_num("at", 0.0), "s_width": _mz_stair_num("width", 1.0),
       "s_run": _mz_stair_enum("run", ("out", "left", "right"), "out"),
       "m_kind": _mz_enum("marking", "kind", ("line", "walkway", "zone", "hatch"), "line"),
       "m_width": _mz_num("marking", "width", 1.2), "m_line": _mz_num("marking", "line", 0.1),
       "m_look": _mz_enum("marking", "look", ("marking_yellow", "marking_white"), "marking_yellow")}
# ---- task 0631c: the Water step's picked body – read from and written to the terrain's store (nothing kept twice)

def _wt_get(setting, default):
    def get(self):
        from . import ops_maker_water as OW
        st = OW.picked(self.id_data)
        if st is None:
            return default
        if setting == "level":
            return OW.level_of(st)
        v = getattr(st, setting, default)
        return type(default)(v) if v is not None else default
    return get


def _wt_set(setting):
    def put(self, value):
        from . import ops_maker_water as OW
        OW.field_set(self.id_data, setting, value)
    return put


def _st_get(setting, default):
    """Task 0630b: a field of the picked building or yard (Outdoor > Buildings)."""
    def get(self):
        from . import ops_maker_site as OS
        return OS.field_get(self.id_data, setting, default)
    return get


def _st_set(setting):
    def put(self, value):
        from . import ops_maker_site as OS
        OS.field_set(self.id_data, setting, value)
    return put


def _rd_get(setting, default):
    """Task 0629c: a field of the picked road (Outdoor > Roads)."""
    def get(self):
        from . import ops_maker_roads as OR
        return OR.field_get(self.id_data, setting, default)
    return get


def _rd_set(setting):
    def put(self, value):
        from . import ops_maker_roads as OR
        OR.field_set(self.id_data, setting, value)
    return put


def _jn(setting, default):
    """Task 0629d: a field of the picked crossing or roundabout (Outdoor > Roads)."""
    def get(self):
        from . import ops_maker_roads as OR
        return OR.junction_get(self.id_data, setting, default)

    def put(self, value):
        from . import ops_maker_roads as OR
        OR.junction_set(self.id_data, setting, value)
    return {"get": get, "set": put}


class FRMaker(bpy.types.PropertyGroup):
    tab: EnumProperty(
        name="Tab", default="WORKSHOP", description="What the Surroundings maker makes",
        items=[("OUTDOOR", "Outdoor", "The ground round the machine: its shape, its ground kinds and a map (plants, roads and water follow)"),
               ("WORKSHOP", "Workshop", "A workshop or hall round the machine, drawn over your own floor plan")])
    mode: EnumProperty(
        name="Detail", default="SIMPLE", description="How much the window shows",
        items=[("SIMPLE", "Simple", "The steps and their main buttons"),
               ("MORE", "More", "Every setting: numbers for place and turn, the DXF's layers, what was left out")])
    plan: PointerProperty(type=FRPlan)
    outdoor: PointerProperty(type=FRMakerOutdoor, description="The Outdoor tab's choices (task 0627b)")
    # ---- task 0620a: the workshop (blender/maker_workshop.py) ----
    workshop: StringProperty(
        name="Workshop", default="",
        description="The workshop's settings (corners, walls, rooms, openings, columns) as one text – everything "
                    "else is made from them")
    detail: EnumProperty(
        name="Detail", default="FULL", get=_ws_detail_get, set=_ws_detail_put,
        description="How much of the building is made. Changing it builds the workshop again",
        items=[("SHELL", "Shell", "Walls with their holes, roofs and floors only – light and quick", 0),
               ("FULL", "Full", "Also frames and doors, columns, lamps, plinths, gutters and trims", 1)])
    collection: PointerProperty(type=bpy.types.Collection, description="The workshop's own objects")
    pick: StringProperty(
        default="", description="What is picked on the Workshop tab (\"room r1\", \"wall w2\" …): the page shows "
                                "its settings")
    side: EnumProperty(
        name="The line is", default="CENTRE",
        description="Which line of the wall your clicks draw: its inside face, its middle or its outside face",
        items=[("INSIDE", "Inside face", "You click along the wall's inside face (the room's side)", 0),
               ("CENTRE", "Middle", "You click along the middle of the wall", 1),
               ("OUTSIDE", "Outside face", "You click along the wall's outside face", 2)])
    thickness: FloatProperty(
        name="Thickness", default=0.30, min=0.05, max=1.0, subtype="DISTANCE", unit="LENGTH",
        description="How thick the walls you draw next are. An outer wall is usually 0.30 m, an inside wall 0.20 m")
    opening_kind: EnumProperty(
        name="Kind", default="DOOR", items=_OPENING_ITEMS,
        description="What Add opening puts in the wall you click next")
    # the picked room (get / set: read from and written to the workshop's text – nothing stored twice)
    room_name: StringProperty(name="Name", get=_ws("rn", _ws_text, "room", "name")[0], set=_WS["rn"][1],
                              description="The room's name, as the page and its problems call it")
    room_eaves: FloatProperty(
        name="Eaves", subtype="DISTANCE", unit="LENGTH", min=1.8, max=60.0,
        get=_ws("re", _ws_num, "room", "eaves", 6.0)[0], set=_WS["re"][1],
        description="How high the room's walls are at the eaves, from the floor. Its roof starts there")
    room_roof: EnumProperty(
        name="Roof", get=_ws("rr", _ws_enum, "room", "roof", _ROOF)[0], set=_ws_roof_put,
        description="The room's kind of roof",
        items=[("FLAT", "Flat", "A flat roof inside a parapet", 0),
               ("PITCHED", "Pitched", "Two slopes meeting at a ridge", 1),
               ("MONO", "Mono-pitch", "One slope from one wall to the other", 2),
               ("OPEN", "No roof (a yard)", "No roof: a yard between buildings", 3),
               ("SAWTOOTH", "Saw-tooth", "Teeth of a long sloped face and a steep glazed face: daylight from one side "
                                         "(north light)", 4)])
    room_pitch: FloatProperty(
        name="Roof angle", min=1.0, max=45.0, get=_ws("rp", _ws_num, "room", "pitch", 6.0)[0], set=_WS["rp"][1],
        description="How steep the room's sloped roof is, in degrees (a pitched roof 2–45°, a mono-pitch 1–30°)")
    room_ridge: EnumProperty(
        name="Ridge", get=_ws("rg", _ws_enum, "room", "ridge", _RIDGE, other=2)[0], set=_WS["rg"][1],
        description="Which way the ridge (or the slope of a mono-pitch roof) runs",
        items=[("LONG", "Along the long side", "The ridge runs along the room's long side", 0),
               ("SHORT", "Along the short side", "The ridge runs along the room's short side", 1),
               ("ANGLE", "At an angle", "The ridge runs at the angle set below", 2)])
    room_ridge_angle: FloatProperty(
        name="Ridge angle", min=-360.0, max=360.0, get=_ws("ra", _ws_ridge_angle)[0], set=_WS["ra"][1],
        description="The ridge's direction in degrees from the floor's x axis")
    room_roof_lights: IntProperty(
        name="Roof lights", min=0, max=6, get=_ws("rl", _ws_num, "room", "roof_lights", 0, int)[0],
        set=_WS["rl"][1], description="How many strips of roof light each slope of the roof has")
    room_light_width: FloatProperty(
        name="Roof light width", subtype="DISTANCE", unit="LENGTH", min=0.2, max=20.0,
        get=_ws("rw", _ws_num, "room", "light_width")[0], set=_WS["rw"][1],
        description="How wide each strip of roof light is")
    room_parapet: FloatProperty(
        name="Parapet", subtype="DISTANCE", unit="LENGTH", min=0.0, max=5.0,
        get=_ws("rpa", _ws_num, "room", "parapet")[0], set=_WS["rpa"][1],
        description="How far the walls stand above a flat roof. 0: the roof runs over the walls")
    room_overhang: FloatProperty(
        name="Overhang", subtype="DISTANCE", unit="LENGTH", min=0.0, max=5.0,
        get=_ws("ro", _ws_num, "room", "overhang")[0], set=_WS["ro"][1],
        description="How far a sloped roof reaches past the walls")
    room_roof_material: StringProperty(
        name="Roof material", get=_ws("rm", _ws_text, "room", "roof_material")[0], set=_WS["rm"][1],
        description="The roof's material choice (empty: the usual one)")
    room_floor: StringProperty(
        name="Floor", get=_ws("rf", _ws_text, "room", "floor")[0], set=_WS["rf"][1],
        description="The floor's material choice (empty: the usual one)")
    room_columns: EnumProperty(
        name="Columns", get=_ws("rc", _ws_enum, "room", "columns", _COLUMNS)[0], set=_WS["rc"][1],
        description="Where the room's steel columns stand",
        items=[("NONE", "None", "No columns", 0),
               ("WALLS", "Along the walls", "A row along each long wall", 1),
               ("GRID", "Grid", "Rows across the whole room", 2)])
    room_column_bay: FloatProperty(
        name="Column distance", subtype="DISTANCE", unit="LENGTH", min=0.5, max=60.0,
        get=_ws("rcb", _ws_num, "room", "column_bay")[0], set=_WS["rcb"][1],
        description="How far apart the columns stand along a row (rounded so they fill the room evenly)")
    room_column_across: FloatProperty(
        name="Row distance", subtype="DISTANCE", unit="LENGTH", min=0.5, max=60.0,
        get=_ws("rca", _ws_num, "room", "column_across")[0], set=_WS["rca"][1],
        description="How far apart the rows of a column grid stand")
    room_column_section: StringProperty(
        name="Column section", get=_ws("rcs", _ws_text, "room", "column_section")[0], set=_WS["rcs"][1],
        description="The columns' steel section, for example HEA 300 (empty: by the room's height)")
    room_lamps: EnumProperty(
        name="Lamps", get=_ws("rla", _ws_enum, "room", "lamps", _LAMPS)[0], set=_WS["rla"][1],
        description="The lamps hanging in the room",
        items=[("NONE", "None", "No lamps", 0),
               ("HIGHBAY", "High-bay lamps", "Round lamps hanging high, for tall halls", 1),
               ("LINE", "Light lines", "Long lamps in rows, for lower rooms", 2)])
    room_lamp_spacing: FloatProperty(
        name="Lamp distance", subtype="DISTANCE", unit="LENGTH", min=0.5, max=60.0,
        get=_ws("rls", _ws_num, "room", "lamp_spacing")[0], set=_WS["rls"][1],
        description="How far apart the lamps hang")
    room_lamp_drop: FloatProperty(
        name="Lamp drop", subtype="DISTANCE", unit="LENGTH", min=0.0, max=20.0,
        get=_ws("rld", _ws_num, "room", "lamp_drop")[0], set=_WS["rld"][1],
        description="How far under the eaves the lamps hang")
    room_by_size: EnumProperty(
        name="By size", options={"ENUM_FLAG"}, get=_ws("rbs", _ws_sized, "room", _ROOM_SIZED)[0], set=_WS["rbs"][1],
        description="The room's settings that follow its height (the size table). Untick one to type your own",
        items=[(k.upper(), w, f"{w} follows the room's height", 1 << i)
               for i, (k, w) in enumerate(zip(_ROOM_SIZED, ("Roof light width", "Parapet", "Overhang",
                                                             "Column distance", "Row distance", "Lamp distance",
                                                             "Lamp drop")))])
    # the picked wall
    wall_thickness: FloatProperty(
        name="Thickness", subtype="DISTANCE", unit="LENGTH", min=0.05, max=1.0,
        get=_ws("wt", _ws_num, "wall", "thickness", 0.3)[0], set=_WS["wt"][1],
        description="How thick the picked wall is")
    wall_height: FloatProperty(
        name="Height", subtype="DISTANCE", unit="LENGTH", min=0.05, max=1000.0,
        get=_ws("wh", _ws_num, "wall", "height")[0], set=_WS["wh"][1],
        description="How high the picked wall is (by size: as high as the higher room beside it)")
    wall_plinth: FloatProperty(
        name="Plinth", subtype="DISTANCE", unit="LENGTH", min=0.0, max=10.0,
        get=_ws("wp", _ws_num, "wall", "plinth")[0], set=_WS["wp"][1],
        description="How high the plinth at the foot of the wall is (inside: the dado)")
    wall_bulge: FloatProperty(
        name="Curve", min=-2.0, max=2.0, get=_ws("wb", _ws_num, "wall", "bulge")[0], set=_WS["wb"][1],
        description="0: a straight wall. More or less than 0 curves it to the left or right (1: half a circle)")
    wall_material: StringProperty(
        name="Outside", get=_ws("wm", _ws_text, "wall", "material")[0], set=_WS["wm"][1],
        description="The material choice of the wall's outside face (empty: the usual one)")
    wall_lining: StringProperty(
        name="Inside", get=_ws("wl", _ws_text, "wall", "lining")[0], set=_WS["wl"][1],
        description="The material choice of the wall's inside faces (empty: the usual one)")
    wall_by_size: EnumProperty(
        name="By size", options={"ENUM_FLAG"}, get=_ws("wbs", _ws_sized, "wall", ("height", "plinth"))[0],
        set=_WS["wbs"][1], description="The wall's settings that follow the rooms beside it. Untick one to type your own",
        items=[("HEIGHT", "Height", "The wall is as high as the higher room beside it", 1),
               ("PLINTH", "Plinth", "The plinth follows the size table", 2)])
    # the picked opening
    opening_type: EnumProperty(
        name="Kind", get=_ws("ok", _ws_enum, "opening", "kind", _OPENING_KINDS)[0], set=_op_kind_set,
        items=_OPENING_ITEMS, description="What the picked opening is. A door that opens is made again as the new "
                                          "kind, standing open as far as the old one did")
    opening_at: FloatProperty(
        name="Place", subtype="DISTANCE", unit="LENGTH", min=0.0, max=1.0e5,
        get=_ws("oa", _ws_num, "opening", "at")[0], set=_WS["oa"][1],
        description="Where the middle of the picked opening is, measured along its wall from the wall's first "
                    "corner")
    opening_width: FloatProperty(
        name="Width", subtype="DISTANCE", unit="LENGTH", min=0.2, max=60.0,
        get=_ws("ow", _ws_num, "opening", "width", 1.0)[0], set=_WS["ow"][1],
        description="How wide the picked opening is")
    opening_height: FloatProperty(
        name="Height", subtype="DISTANCE", unit="LENGTH", min=0.2, max=60.0,
        get=_ws("oh", _ws_num, "opening", "height", 2.1)[0], set=_WS["oh"][1],
        description="How high the picked opening is")
    opening_sill: FloatProperty(
        name="Sill", subtype="DISTANCE", unit="LENGTH", min=0.0, max=60.0,
        get=_ws("os", _ws_num, "opening", "sill")[0], set=_WS["os"][1],
        description="How high above the floor the picked opening starts (a window's sill; 0 for a door)")
    opening_open: FloatProperty(
        name="Open", subtype="FACTOR", min=0.0, max=1.0,
        get=_op_open_get, set=_op_open_set,
        description="How far the picked door stands open. A door that opens moves at once (its joint, saved with "
                    "the project); a window's frame is only drawn open")
    opening_flip: BoolProperty(
        name="Other side", get=_ws("of", _ws_bool, "opening", "flip")[0], set=_WS["of"][1],
        description="Puts the door's leaf and its gear on the other side of the wall")
    opening_material: StringProperty(
        name="Material", get=_ws("om", _ws_text, "opening", "material")[0], set=_WS["om"][1],
        description="The material choice of the door's leaf or the window's glass (empty: the usual one)")
    # the picked door that opens (task 0622b: keys of the opening's "more"; get / set, nothing stored twice)
    door_hand: EnumProperty(
        name="Hinges", get=_DOOR["hand"][0], set=_DOOR["hand"][1],
        description="Which side of the opening the door hangs on, seen from the side it opens to – the inside of "
                    "the room, or the outside when Other side is ticked (a sliding gate: the side it runs to). The "
                    "door is made again on the other side",
        items=[("LEFT", "Left", "Hinges on the left, seen from the side the door opens to", 0),
               ("RIGHT", "Right", "Hinges on the right, seen from the side the door opens to", 1)])
    door_style: EnumProperty(
        name="Gate", get=_DOOR["style"][0], set=_DOOR["style"][1],
        description="How the gate opens: two leaves that swing, or one that slides along the wall. The gate is made "
                    "again",
        items=[("SWING", "Swing", "Two leaves on hinges that swing into the room", 0),
               ("SLIDING", "Sliding", "One leaf that runs on a rail along the wall, beside the opening", 1)])
    door_swing: FloatProperty(
        name="Opens to", subtype="ANGLE", min=math.radians(30.0), max=math.radians(180.0),
        get=_DOOR["swing"][0], set=_DOOR["swing"][1],
        description="How far the door's leaves can swing open, from 30° to 180°. The hinges sit in the opening, so a "
                    "leaf stops where it would meet the wall beside it (about 127°); the problems line says so. Open on "
                    "this page goes up to it")
    door_hood: EnumProperty(
        name="Roll", get=_DOOR["hood"][0], set=_DOOR["hood"][1],
        description="Whether the roller door's roll shows at the top on two end plates, or sits in a closed box",
        items=[("OPEN", "Shows", "The curtain winds onto a roll you can see, on two end plates", 0),
               ("BOX", "In a box", "The roll sits in a closed hood over the opening", 1)])
    # the picked single column
    column_x: FloatProperty(
        name="X", subtype="DISTANCE", unit="LENGTH", get=_ws("cx", _ws_num, "column", "x")[0], set=_WS["cx"][1],
        description="Where the picked column stands along the floor's x axis")
    column_y: FloatProperty(
        name="Y", subtype="DISTANCE", unit="LENGTH", get=_ws("cy", _ws_num, "column", "y")[0], set=_WS["cy"][1],
        description="Where the picked column stands along the floor's y axis")
    column_section: StringProperty(
        name="Section", get=_ws("cs", _ws_text, "column", "section")[0], set=_WS["cs"][1],
        description="The column's steel section, for example HEA 300 (empty: by the room's height)")
    column_height: FloatProperty(
        name="Height", subtype="DISTANCE", unit="LENGTH", min=0.1, max=1000.0,
        get=_ws("ch", _ws_num, "column", "height")[0], set=_WS["ch"][1],
        description="How high the picked column is (by size: up to the roof above it)")
    column_turn: FloatProperty(
        name="Turn", min=-360.0, max=360.0, get=_ws("ct", _ws_num, "column", "turn")[0], set=_WS["ct"][1],
        description="How far the picked column is turned, in degrees")
    column_by_size: EnumProperty(
        name="By size", options={"ENUM_FLAG"}, get=_ws("cbs", _ws_sized, "column", ("height",))[0],
        set=_WS["cbs"][1], description="The column reaches up to the roof above it. Untick it to type its height",
        items=[("HEIGHT", "Height", "The column reaches up to the roof above it", 1)])
    # the picked corner
    corner_x: FloatProperty(
        name="X", subtype="DISTANCE", unit="LENGTH", get=_ws("nx", _ws_num, "corner", "x")[0], set=_WS["nx"][1],
        description="Where the picked corner is along the floor's x axis: typing a number moves it with its walls")
    corner_y: FloatProperty(
        name="Y", subtype="DISTANCE", unit="LENGTH", get=_ws("ny", _ws_num, "corner", "y")[0], set=_WS["ny"][1],
        description="Where the picked corner is along the floor's y axis: typing a number moves it with its walls")
    # the picked crane (task 0623b: step 6 Cranes; get / set into its entry of the workshop's text)
    crane_add_room: EnumProperty(
        name="In", items=_kc_room_items, get=_kc_add_room_get, set=_kc_add_room_put,
        description="The room Add crane puts the next crane in (the largest room until you pick another)")
    crane_name: StringProperty(
        name="Name", get=_kc_name_get, set=_kc_name_put,
        description="The picked crane's name, as the page and its problems call it")
    crane_room: EnumProperty(
        name="Room", items=_kc_room_items, get=_kc_room_get, set=_kc_room_put,
        description="The room the picked crane's runway runs in. Another room: the runway moves there and takes the "
                    "room's width and height")
    crane_capacity: FloatProperty(
        name="Capacity (t)", min=1.0, max=50.0, precision=1, step=100, get=_KC["cap"][0], set=_KC["cap"][1],
        description="How much the picked crane lifts, in tonnes (1–50 t). It sets the size of its girders, trolley "
                    "and hook block; the crane is made again in its place")
    crane_girders: EnumProperty(
        name="Girders", get=_KC["gird"][0], set=_KC["gird"][1],
        description="One girder with a hoist hanging under it (light cranes), or two girders with a crab running on "
                    "top (heavier ones)",
        items=[("ONE", "One", "A single girder with a hoist running under it", 0),
               ("TWO", "Two", "A double girder with a crab running on top", 1)])
    crane_hook_low: FloatProperty(
        name="Hook lowest", subtype="DISTANCE", unit="LENGTH", min=0.0, max=30.0,
        get=_KC["hook"][0], set=_KC["hook"][1],
        description="How low the hook goes: its seat's lowest height above the floor")
    crane_rail_auto: BoolProperty(
        name="As high as fits", get=_kc_rail_auto_get, set=_kc_rail_auto_put,
        description="The runway's rail as high as the roof and the lamps let it be: it follows the room's height. "
                    "Switch it off to type the rail's height yourself")
    crane_rail_z: FloatProperty(
        name="Rail height", subtype="DISTANCE", unit="LENGTH", min=2.5, max=30.0,
        get=_kc_rail_get, set=_kc_rail_put,
        description="How high the top of the runway's rail is above the floor (greyed while it is as high as fits). "
                    "Typing a number switches As high as fits off")
    crane_on: EnumProperty(
        name="Carried by", get=_KC["on"][0], set=_KC["on"][1],
        description="What carries the runway's beams",
        items=[("AUTO", "Auto", "The room's columns when it has them, else brackets on its walls", 0),
               ("COLUMNS", "Columns", "The runway lies on the room's columns", 1),
               ("WALLS", "Walls", "Brackets on the room's walls carry the runway", 2)])
    crane_along: EnumProperty(
        name="Runs", get=_kc_along_get, set=_kc_along_put,
        description="Which way the runway runs. Across the hall its beams hang on the other two walls: use it when "
                    "they would cross a big door",
        items=[("ALONG", "Along the hall", "The beams run along the hall's long side (its ridge)", 0),
               ("ACROSS", "Across", "The beams run across the hall, on the walls at its two ends", 1)])
    crane_bay: IntProperty(
        name="Bay", min=0, max=50, get=_kc_bay_get, set=_kc_bay_put,
        description="Which bay of the room's column grid the runway runs in, counted from the first row "
                    "(0: it picks one by itself). Only a room with a grid of columns has bays")
    crane_control: EnumProperty(
        name="Control", get=_KC["ctl"][0], set=_KC["ctl"][1],
        description="How the crane is worked: a pendant hanging from the bridge, or a radio remote",
        items=[("PENDANT", "Pendant", "A push-button pendant hangs from the bridge on its cable", 0),
               ("RADIO", "Radio", "A receiver on the bridge and a hand-held remote", 1)])
    crane_remote: BoolProperty(
        name="Remote in the scene", get=_KC["remote"][0], set=_KC["remote"][1],
        description="With radio control: the hand-held remote stands in the scene on its stand (you may move it). "
                    "Untick it to leave it out")
    crane_walkway: EnumProperty(
        name="Walkway", get=_KC["walk"][0], set=_KC["walk"][1],
        description="A walkway with a handrail along one girder (double-girder cranes only)",
        items=[("AUTO", "Auto", "By itself on the bigger double-girder cranes", 0),
               ("YES", "Yes", "Always a walkway (double girder)", 1),
               ("NO", "No", "No walkway", 2)])
    crane_paint_bridge: FloatVectorProperty(
        name="Bridge", subtype="COLOR", size=3, get=_kc_paint("colour"),
        description="The bridge's colour: girders, end carriages, handrail. The search button beside it changes it")
    crane_paint_trolley: FloatVectorProperty(
        name="Trolley", subtype="COLOR", size=3, get=_kc_paint("colour_trolley"),
        description="The trolley's (or hoist's) colour. The search button beside it changes it")
    crane_paint_hook: FloatVectorProperty(
        name="Hook block", subtype="COLOR", size=3, get=_kc_paint("colour_hook"),
        description="The hook block's colour. The search button beside it changes it")
    crane_paint_runway: FloatVectorProperty(
        name="Runway", subtype="COLOR", size=3, get=_kc_paint("colour_runway"),
        description="The runway beams' and brackets' colour. The search button beside it changes it")
    # the picked room's saw-tooth roof and roof steel (task 0624b; 0624a's settings)
    room_teeth: IntProperty(
        name="Teeth", min=0, max=60, get=_ws("rtt", _ws_num, "room", "teeth", 0, int)[0], set=_WS["rtt"][1],
        description="How many teeth the saw-tooth roof has across the room. 0: one every 8 m of the room's span")
    room_glazing: FloatProperty(
        name="Glass angle", min=60.0, max=85.0, get=_ws("rgz", _ws_num, "room", "glazing", 70.0)[0],
        set=_WS["rgz"][1],
        description="How steep each tooth's glass face stands, in degrees from level (60–85°)")
    room_saw_flip: BoolProperty(
        name="Glass faces the other way", get=_ws("rsf", _ws_bool, "room", "saw_flip")[0], set=_WS["rsf"][1],
        description="Turns the teeth round: the glass faces look the other way (point them north for an even "
                    "daylight without sun)")
    room_steel: EnumProperty(
        name="Roof steel", get=_ws("rst", _ws_enum, "room", "steel", ("none", "rafters", "trusses"))[0],
        set=_WS["rst"][1],
        description="The steel under the room's roof, seen from inside. It is made in Full detail only",
        items=[("NONE", "None", "No steel under the roof", 0),
               ("RAFTERS", "Rafters", "Portal frames from wall to wall with purlins on them – usual under a sloped "
                                      "roof", 1),
               ("TRUSSES", "Trusses", "Lattice trusses with purlins – usual under a wide flat roof; a crane's rail "
                                      "fits under them", 2)])
    # task 0624b: 7 Mezzanines and 8 Floor markings (ui_maker_mezz.py; get / set into the workshop's text)
    mezz_add_room: EnumProperty(
        name="In", items=_mz_room_items, get=_mz_room_get, set=_mz_room_put,
        description="The room Add along a wall puts the next mezzanine in (the picked room, else the first)")
    mezz_add_side: EnumProperty(
        name="Against", get=_mz_side_get, set=_mz_side_put,
        description="Which of the room's long walls Add along a wall puts the next mezzanine against",
        items=[("BACK", "Back wall", "Against the room's back long wall", 0),
               ("FRONT", "Front wall", "Against the room's front long wall", 1)])
    mezz_length: FloatProperty(
        name="Length", subtype="DISTANCE", unit="LENGTH", min=1.0, max=120.0, get=_MZ["len"][0], set=_MZ["len"][1],
        description="How long the picked mezzanine's deck is, along its long side. It grows from its middle")
    mezz_depth: FloatProperty(
        name="Depth", subtype="DISTANCE", unit="LENGTH", min=1.0, max=120.0, get=_MZ["dep"][0], set=_MZ["dep"][1],
        description="How deep the picked mezzanine's deck is, across it. It grows from its middle")
    mezz_deck: FloatProperty(
        name="Deck height", subtype="DISTANCE", unit="LENGTH", min=1.8, max=12.0, get=_MZ["deck"][0],
        set=_MZ["deck"][1],
        description="How high the top of the picked mezzanine's deck is above the floor (1.8–12 m). Its stairs get "
                    "their steps and landings from it")
    mezz_turn: FloatProperty(
        name="Turn", min=-360.0, max=360.0, get=_mz_turn_get, set=_mz_turn_put,
        description="Which way the picked mezzanine's long side runs, in degrees from the floor's x axis (greyed "
                    "while it follows the room). Typing a number lets it stand turned")
    mezz_turn_auto: BoolProperty(
        name="Along the room", get=_mz_turn_auto_get, set=_mz_turn_auto_put,
        description="The mezzanine's long side runs along the room's long side (its ridge). Switch it off to type "
                    "its own turn")
    mezz_x: FloatProperty(
        name="X", subtype="DISTANCE", unit="LENGTH", get=_MZ["x"][0], set=_MZ["x"][1],
        description="Where the middle of the picked mezzanine is along the floor's x axis. Or drag it in the view")
    mezz_y: FloatProperty(
        name="Y", subtype="DISTANCE", unit="LENGTH", get=_MZ["y"][0], set=_MZ["y"][1],
        description="Where the middle of the picked mezzanine is along the floor's y axis. Or drag it in the view")
    mezz_rails: EnumProperty(
        name="Rails", get=_MZ["rails"][0], set=_MZ["rails"][1],
        description="Which edges of the deck get a guard rail (1.1 m with a knee rail and a toe board)",
        items=[("FREE", "Open", "A rail on every open edge: every edge that does not stand against a wall", 0),
               ("ALL", "All", "A rail on every edge, also against a wall", 1),
               ("NONE", "None", "No rails (only for a picture: people need them)", 2)])
    stair_edge: EnumProperty(
        name="Edge", get=_MZ["s_edge"][0], set=_MZ["s_edge"][1],
        description="Which edge of the mezzanine the stair shown here comes down from",
        items=[("FRONT", "Front", "The deck's front long edge", 0),
               ("RIGHT", "Right", "The deck's right short edge", 1),
               ("BACK", "Back", "The deck's back long edge", 2),
               ("LEFT", "Left", "The deck's left short edge", 3)])
    stair_at: FloatProperty(
        name="Place", subtype="DISTANCE", unit="LENGTH", get=_MZ["s_at"][0], set=_MZ["s_at"][1],
        description="Where the stair's middle is along its edge, from the edge's middle (minus: to the left)")
    stair_width: FloatProperty(
        name="Width", subtype="DISTANCE", unit="LENGTH", min=0.8, max=3.0, get=_MZ["s_width"][0],
        set=_MZ["s_width"][1],
        description="How wide the stair is between its handrails (0.8–3 m; EN ISO 14122-3 asks at least 0.8 m)")
    stair_run: EnumProperty(
        name="Runs", get=_MZ["s_run"][0], set=_MZ["s_run"][1],
        description="Which way the stair runs down from its edge",
        items=[("OUT", "Out", "Straight away from the deck", 0),
               ("LEFT", "Left", "Along the edge, to the left, from a landing in front of it", 1),
               ("RIGHT", "Right", "Along the edge, to the right, from a landing in front of it", 2)])
    mark_kind: EnumProperty(
        name="Kind", get=_MZ["m_kind"][0], set=_MZ["m_kind"][1],
        description="What the picked marking is. A zone and a hatched area are closed outlines (they need three "
                    "points or more)",
        items=[("LINE", "Line", "One painted line along the points", 0),
               ("WALKWAY", "Walkway", "Two lines a walkway's width apart: a lane for people", 1),
               ("ZONE", "Zone", "A closed outline round a place (a machine, a store)", 2),
               ("HATCH", "Hatched area", "A closed area with stripes at 45°: keep clear", 3)])
    mark_width: FloatProperty(
        name="Walkway width", subtype="DISTANCE", unit="LENGTH", min=0.6, max=6.0, get=_MZ["m_width"][0],
        set=_MZ["m_width"][1],
        description="How wide the walkway is between its two lines (0.6–6 m). Only a walkway has it")
    mark_line: FloatProperty(
        name="Line width", subtype="DISTANCE", unit="LENGTH", min=0.05, max=0.30, get=_MZ["m_line"][0],
        set=_MZ["m_line"][1],
        description="How wide the painted line is (5–30 cm)")
    mark_look: EnumProperty(
        name="Colour", get=_MZ["m_look"][0], set=_MZ["m_look"][1],
        description="The paint's colour (worn where people walk)",
        items=[("YELLOW", "Yellow", "Safety yellow RAL 1023", 0),
               ("WHITE", "White", "Traffic white RAL 9016", 1)])
    # ---- task 0625a: where the workshop came from (blender/maker_presets.py) ----
    source: StringProperty(
        default="",
        description="Where the workshop came from – a ready-made hall, a saved workshop (its folder's level, file "
                    "and checksum) or another project – as one text. Set when one is used; the travel check reads it")
    # ---- task 0631c: the Outdoor tab's Water step (ops_maker_water.py): the picked body and its settings
    water_pick: StringProperty(
        name="Picked water", default="",
        description="The pond, lake or river picked on the Water step (its id): its settings show under the list")
    water_level: FloatProperty(
        name="Level", min=-10000.0, max=10000.0, subtype="DISTANCE", unit="LENGTH", precision=2,
        get=_wt_get("level", 0.0), set=_wt_set("level"),
        description="The height of the water's surface. A river: its water at its first point – the whole river "
                    "moves up or down by the same amount. Rivers that end in a lake or pond follow its level")
    water_depth: FloatProperty(
        name="Depth", min=0.05, max=100.0, subtype="DISTANCE", unit="LENGTH", precision=2,
        get=_wt_get("depth", 1.0), set=_wt_set("depth"),
        description="How deep the water is at its deepest (a pond) or in its middle (a river): the bed is dug that "
                    "far under the water")
    water_width: FloatProperty(
        name="Width", min=0.5, max=1000.0, subtype="DISTANCE", unit="LENGTH", precision=2,
        get=_wt_get("width", 6.0), set=_wt_set("width"),
        description="How wide the river's water is at its surface")
    water_bank: FloatProperty(
        name="Bank 1 :", min=0.2, max=100.0, precision=1,
        get=_wt_get("bank", 3.0), set=_wt_set("bank"),
        description="How steep the banks are: 1 m up for this many metres across. 3 is a gentle bank, 1 a steep one")
    water_berm: FloatProperty(
        name="Berm", min=0.0, max=100.0, subtype="DISTANCE", unit="LENGTH", precision=1,
        get=_wt_get("berm", 2.0), set=_wt_set("berm"),
        description="How wide the ring round a pond is where low ground is lifted so the pond holds its water")
    water_dig: BoolProperty(
        name="Dig the ground", get=_wt_get("dig", True), set=_wt_set("dig"),
        description="Ticked: the pond's bed and banks are dug into the ground. Unticked (leave the ground as it is): "
                    "only the ground's own hollows inside the outline fill with water")
    # ---- task 0629c: the Outdoor tab's Roads step (ops_maker_roads.py): the picked road, its settings, one of its points
    road_pick: StringProperty(
        name="Picked road", default="",
        description="The road picked on the Roads step (its name): its settings show under the list, its points in the "
                    "view")
    road_point: IntProperty(
        name="Point", default=1, min=1, soft_max=20,
        description="Which of the road's points the height and the pin below are for, counted from its start. A click "
                    "on a point in the view picks it")
    road_kind: EnumProperty(
        name="Kind", get=_rd_get("kind", 0), set=_rd_set("kind"),
        description="The kind of road. Another kind brings its own width, lines, kerbs, surface and slopes; the "
                    "points, pinned heights and joins stay",
        items=[("yard", "Yard / site road", "6 m wide, no lines and no kerb", 0),
               ("lane", "Lane", "3.5 m wide, one lane for both ways", 1),
               ("road", "Country road", "7 m wide with lines and gravel shoulders", 2),
               ("street", "Street with kerbs and pavements", "6.5 m wide with kerbs and pavements", 3),
               ("track", "Gravel track", "5 m wide, painted into the ground", 4),
               ("farm", "Farm track", "Two gravel wheel tracks with grass between them", 5)])
    road_country: EnumProperty(
        name="Country", get=_rd_get("country", 1), set=_rd_set("country"),
        description="Which country the roads look like: the side driven on, lines, zebras, cycle paths, islands and signs. "
                    "It changes every road, crossing and roundabout here, and the ones you add",
        items=[("PLAIN", "Plain", "White lines only: no signs, zebras or cycle paths", 0),
               ("NL", "Netherlands", "Red cycle paths, green corner islands, shark teeth, zebras", 1),
               ("DE", "Germany", "White blocks at a roundabout, zebras, a strip of setts round the island", 2),
               ("GB", "United Kingdom", "Driving on the left, dashed give-way lines, arrow boards on the island", 3),
               ("FR", "France", "White blocks, zebras, a red strip round the island", 4),
               ("US", "United States", "Yellow centre lines, stop signs, wide crosswalks, a red strip round the island", 5)])
    road_cycle: BoolProperty(
        name="Cycle lanes", get=_rd_get("cycle", False), set=_rd_set("cycle"),
        description="Ticked: a red cycle lane along both edges, with a dashed white line beside it")
    road_width: FloatProperty(
        name="Width", min=1.0, max=60.0, subtype="DISTANCE", unit="LENGTH", precision=2,
        get=_rd_get("width", 6.0), set=_rd_set("width"),
        description="How wide the road is between its edges or kerbs, without the pavements")
    road_kerb: BoolProperty(
        name="Kerbs and pavements", get=_rd_get("kerb", False), set=_rd_set("kerb"),
        description="Ticked: a kerb and a pavement along both sides. They open where a side road joins")
    road_kerb_h: FloatProperty(
        name="Kerb height", min=0.0, max=1.0, subtype="DISTANCE", unit="LENGTH", precision=3,
        get=_rd_get("kerb_h", 0.12), set=_rd_set("kerb_h"),
        description="How high the kerb stands over the road's edge. 0 takes the kerbs and pavements away")
    road_walk: FloatProperty(
        name="Pavement width", min=0.0, max=20.0, subtype="DISTANCE", unit="LENGTH", precision=2,
        get=_rd_get("walk", 1.8), set=_rd_set("walk"),
        description="How wide the pavement behind each kerb is")
    road_markings: EnumProperty(
        name="Lines", get=_rd_get("markings", 0), set=_rd_set("markings"),
        description="The white lines painted on the road",
        items=[("none", "None", "No lines on the road", 0),
               ("centre", "Centre line", "A dashed white line along the middle", 1),
               ("edges", "Edge lines", "A white line along both edges", 2),
               ("edges_centre", "Edges and centre", "Edge lines and a dashed centre line", 3)])
    road_follow: BoolProperty(
        name="Follow the ground", get=_rd_get("follow", True), set=_rd_set("follow"),
        description="Ticked: when you change the ground beside the road, the road's heights are fitted to it again. It "
                    "goes off when you pin a height")
    road_height: FloatProperty(
        name="Height", min=-10000.0, max=10000.0, subtype="DISTANCE", unit="LENGTH", precision=2,
        get=_rd_get("height", 0.0), set=_rd_set("height"),
        description="The road's height at this point. Typing one pins it there. The end of a side road has the height "
                    "of the road it joins")
    # ---- task 0629d: the picked crossing or roundabout (the same list: road_pick holds its name)
    junction_kind: EnumProperty(
        name="Kind", **_jn("kind", 0),
        description="A crossing, or a roundabout in its place. The roads stay as they are",
        items=[("CROSSING", "Crossing", "The roads cross, with rounded kerbs and stop lines", "ADD", 0),
               ("ROUNDABOUT", "Roundabout", "A ring round an island; traffic coming in gives way", "MESH_CIRCLE", 1)])
    junction_size: FloatProperty(
        name="Diameter", min=16.0, max=120.0, subtype="DISTANCE", unit="LENGTH", precision=1, **_jn("size", 28.0),
        description="How large the roundabout is across, from outer kerb to outer kerb (16–120 m; cycle paths lie "
                    "outside it). Dragging its edge in the view does the same")
    junction_ring: FloatProperty(
        name="Ring width", min=4.0, max=30.0, subtype="DISTANCE", unit="LENGTH", precision=1, **_jn("ring", 6.5),
        description="How wide the road round the island is (4 m or more; the island needs 2 m of radius)")
    junction_corner: FloatProperty(
        name="Corner radius", min=0.0, max=40.0, subtype="DISTANCE", unit="LENGTH", precision=1, **_jn("corner", 0.0),
        description="How round the kerbs are between one road and the next. 0 = by the kinds of road (4–10 m)")
    junction_splitters: BoolProperty(
        name="Splitter islands", **_jn("splitters", True),
        description="A small island on each road between the traffic coming in and going out, where the road has two "
                    "lanes and room for it")
    junction_cycle: BoolProperty(
        name="Cycle paths", **_jn("cycle", False),
        description="Ticked: a red cycle path goes round it, apart from the cars, with green islands between. Every road "
                    "on it needs kerbs, and it takes about 7 m more room on each side of a roundabout")
    junction_zebra: BoolProperty(
        name="Zebra crossings", **_jn("zebra", False),
        description="Ticked: a zebra on every road here that has pavements")
    junction_signs: BoolProperty(
        name="Signs and lamps", **_jn("signs", False),
        description="Ticked: the country's road signs, the bollards on the small islands and street lamps")
    junction_plants: BoolProperty(
        name="Shrubs on the island", **_jn("plants", False),
        description="Ticked: low shrubs and flowers in the middle of the roundabout")
    junction_apron: FloatProperty(
        name="Lorry strip", min=0.0, max=5.0, subtype="DISTANCE", unit="LENGTH", precision=2, **_jn("apron", 0.0),
        description="The paved strip round the island that the back wheels of a long lorry may drive over. 0 = none")
    junction_stops: EnumProperty(
        name="Stop lines", **_jn("stops", 0),
        description="Which roads stop or give way before the crossing",
        items=[("ALL", "On every road", "A stop line on every road; none when no road here has lines", 0),
               ("SIDE", "Side roads only", "The crossing's first road has the right of way; the others give way, with the "
                "country's own marks", 1),
               ("NONE", "None", "No stop lines", 2)])
    junction_follow: BoolProperty(
        name="Follow the ground", **_jn("follow", True),
        description="Ticked: its height is fitted to the ground again when you change the ground there. It goes off "
                    "when you type a height")
    junction_height: FloatProperty(
        name="Height", min=-10000.0, max=10000.0, subtype="DISTANCE", unit="LENGTH", precision=2, **_jn("height", 0.0),
        description="The height of its middle. Typing one pins it there and the roads on it come along")
    # ---- task 0630b: the Outdoor tab's Buildings step (ops_maker_site.py): the picked building or yard, its settings
    site_pick: StringProperty(
        name="Picked building", default="",
        description="The building or yard picked on the Buildings step: its settings show under the list")
    site_level: FloatProperty(
        name="Floor level", min=-500.0, max=500.0, subtype="DISTANCE", unit="LENGTH", precision=2,
        get=_st_get("level", 0.0), set=_st_set("level"),
        description="How high the building's floor lies over the machine's floor. The ground under it follows. Fit to "
                    "the ground works out the height that needs the least digging. The building the machine stands in "
                    "stays at 0")
    site_x: FloatProperty(
        name="Place X", min=-10000.0, max=10000.0, subtype="DISTANCE", unit="LENGTH", precision=2,
        get=_st_get("x", 0.0), set=_st_set("x"),
        description="Where the building's middle stands along X. Easier: drag the building in the window's view")
    site_y: FloatProperty(
        name="Place Y", min=-10000.0, max=10000.0, subtype="DISTANCE", unit="LENGTH", precision=2,
        get=_st_get("y", 0.0), set=_st_set("y"),
        description="Where the building's middle stands along Y. Easier: drag the building in the window's view")
    site_turn: FloatProperty(
        name="Turn", min=-math.pi, max=math.pi, subtype="ANGLE", unit="ROTATION", precision=1,
        get=_st_get("turn", 0.0), set=_st_set("turn"),
        description="The direction of the building's longest side. Easier: press R while you drag the building, or "
                    "drag the round handle of a picked building")
    site_surface: EnumProperty(
        name="Surface", get=_st_get("surface", 0), set=_st_set("surface"),
        description="What the picked yard is made of",
        items=[("CONCRETE", "Concrete", "Concrete slabs with joints every 4 m", 0),
               ("ASPHALT", "Asphalt", "Dark asphalt", 1),
               ("GRAVEL", "Gravel", "Gravel on the ground: painted, no slab", 2)])


def _camera_index_get(self):
    """Task 0767: the camera list's row = the scene's camera (nothing stored: the scene keeps its camera)."""
    from . import cameras
    return cameras.list_index(self.id_data)


def _camera_index_set(self, value):
    from . import cameras
    cameras.use_row(self.id_data, value)


def _camera_name_get(self):
    """Task 0767: a camera's name in the camera list (a double-click renames it; the places that name it follow)."""
    return self.name


def _camera_name_set(self, value):
    from . import cameras
    scene = bpy.context.scene
    try:
        from . import lock
        if lock.scene_locked(bpy.context):            # the Client view shows the cameras, it does not rename them
            return
    except Exception:  # noqa: BLE001
        pass
    reason = cameras.rename(scene, self, value)
    if reason and scene is not None:
        scene.fresing.last_message = reason


def _vehicle_axle(what: str) -> dict:
    """Get / set of one field of an axle's row: the number stands in the vehicle's text (no ``update=``: that would make
    Blender go over the whole scene at every change)."""
    def get(self):
        from . import vehicle_rig
        return vehicle_rig.axle_get(self, what)

    def set_(self, value):
        from . import vehicle_rig
        vehicle_rig.axle_set(self, what, value)
    return {"get": get, "set": set_}


def _vehicle(getter: str, setter: str, module: str = "vehicle_rig") -> dict:
    def get(self):
        return getattr(importlib.import_module("." + module, __package__), getter)(self)

    def set_(self, value):
        getattr(importlib.import_module("." + module, __package__), setter)(self, value)
    return {"get": get, "set": set_}


def _vehicle_renamed(self, context):
    from . import vehicle_rig
    vehicle_rig.renamed(self)


class FRVehicleAxle(bpy.types.PropertyGroup):
    """Task 0847a: one axle of a vehicle in the Set-up window (nothing is stored here: ``vehicle_rig.axle_get``)."""
    steered: BoolProperty(name="Steers", **_vehicle_axle("steered"),
                          description="The wheels of this axle steer. Each wheel gets its own angle, so none of them "
                                      "slides in a curve")
    suspension: EnumProperty(
        name="Suspension", **_vehicle_axle("suspension"),
        description="How the wheels of this axle go up and down",
        items=[("NONE", "None", "The wheels keep their height against the body", "", 0),
               ("SIMPLE", "Up and down (simple)", "Each wheel goes straight up and down with its upright; the arms and "
                                                  "links of the model are not needed", "", 1),
               ("DOUBLE_WISHBONE", "Double wishbone", "An upper and a lower arm hold the upright: they move as in "
                                                      "your model", "", 2),
               ("STRUT", "Strut", "A lower arm and a damper that holds the upright at its top (many cars' front "
                                  "axle)", "", 3),
               ("TRAILING_ARM", "Trailing arm", "One arm per wheel that turns about a hole across the vehicle (many "
                                                "cars' and trailers' rear axle)", "", 4),
               ("RIGID", "Rigid axle", "One axle from wheel to wheel: it tilts when one wheel goes up (trucks)", "", 5)])
    up: FloatProperty(name="Up", unit="LENGTH", min=0.0, soft_max=0.5, precision=1, **_vehicle_axle("up"),
                      description="How far a wheel can go up against the body from where the CAD has it")
    down: FloatProperty(name="Down", unit="LENGTH", min=0.0, soft_max=0.5, precision=1, **_vehicle_axle("down"),
                        description="How far a wheel can drop from where the CAD has it")


class FRVehicleRig(bpy.types.PropertyGroup):
    """Task 0847a: a vehicle on its wheels (``vehicle_rig.py``; the text in ``data`` / ``made``: tasks/0847/RIG-API.md)."""
    name: StringProperty(name="Name", default="Vehicle", update=_vehicle_renamed,
                         description="The vehicle's name. Its joints are called after it when they are made")
    uid: StringProperty(default="")
    top: PointerProperty(type=bpy.types.Object, description="The sub-assembly or model that carries the whole vehicle")
    top_uid: StringProperty(default="")
    data: StringProperty(default="", description="The vehicle's set-up: wheels, axles, suspension")
    made: StringProperty(default="", description="The set-up its joints were made from; empty = not made yet")
    axles: CollectionProperty(type=FRVehicleAxle)
    most: FloatProperty(name="Largest angle", subtype="ANGLE", min=math.radians(5.0), max=math.radians(75.0), step=100,
                        precision=0, **_vehicle("get_most", "set_most"),
                        description="How far the inner front wheel turns at full lock")
    ratio: FloatProperty(name="Steering ratio", min=1.0, soft_max=30.0, step=50, precision=1,
                         **_vehicle("get_ratio", "set_ratio"),
                         description="Turns of the steering wheel for one turn of the front wheels. A car has about 15, a "
                                     "truck about 20")
    trip: StringProperty(default="", description="How far Try it has driven the vehicle from its start")
    start: FloatVectorProperty(size=16, default=[1.0 if i % 5 == 0 else 0.0 for i in range(16)],
                               description="Where the vehicle stood before Try it")
    gone: FloatProperty(default=0.0, description="Metres driven with Try it")
    forward: FloatProperty(name="Forward", unit="LENGTH", soft_min=-20.0, soft_max=20.0, step=10, precision=2,
                           options={"SKIP_SAVE"}, **_vehicle("forward_get", "forward_set"),
                           description="Drives the vehicle: its wheels roll and it follows its steering. Back to start "
                                       "puts it back")
    ride_load: FloatProperty(name="Load", min=0.0, max=1.0, subtype="FACTOR", default=0.0, options={"SKIP_SAVE"},
                             **_vehicle("get_load", "set_load", "vehicle_ride"),
                             description="How much it carries, from empty to full. Loaded it stands lower, swings slower and "
                                         "leans more. Press Build & play to see it on a drive")
    ride_firm: FloatProperty(name="Soft – Firm", min=0.0, max=1.0, subtype="FACTOR", default=0.5, options={"SKIP_SAVE"},
                             **_vehicle("get_firm", "set_firm", "vehicle_ride"),
                             description="Its springs: soft rolls over bumps and swings, firm follows every one of them. The "
                                         "middle is a usual vehicle of its kind")
    ride_lean: FloatProperty(name="Lean", min=0.0, max=3.0, soft_max=2.0, default=1.0, step=10, precision=1,
                             options={"SKIP_SAVE"}, **_vehicle("get_lean", "set_lean", "vehicle_ride"),
                             description="How far the body leans out in bends and dips its nose when it brakes. 1 = as a real "
                                         "one, 0 = not at all, 2 = twice as much for a video")
    speed_top: FloatProperty(name="Top speed", min=0.4, max=360.0, soft_max=200.0, step=500, precision=0, default=85.0,
                             options={"SKIP_SAVE"}, **_vehicle("get_top", "set_top", "vehicle_presets"),
                             description="The fastest it drives, in km/h, however fast its path asks for")
    speed_back: FloatProperty(name="Backwards", min=0.4, max=108.0, soft_max=30.0, step=100, precision=0, default=7.0,
                              options={"SKIP_SAVE"}, **_vehicle("get_back", "set_back", "vehicle_presets"),
                              description="The fastest it drives backwards, in km/h")
    speed_acc: FloatProperty(name="Speeds up", min=0.05, max=20.0, soft_max=5.0, step=10, precision=1, default=1.0,
                             options={"SKIP_SAVE"}, **_vehicle("get_acc", "set_acc", "vehicle_presets"),
                             description="How hard it speeds up, in metres per second more every second (m/s²). A car about 2, a "
                                         "truck less than 1")
    speed_dec: FloatProperty(name="Brakes", min=0.05, max=20.0, soft_max=8.0, step=10, precision=1, default=2.5,
                             options={"SKIP_SAVE"}, **_vehicle("get_dec", "set_dec", "vehicle_presets"),
                             description="How hard it brakes, in metres per second less every second (m/s²). Gently about 2, an "
                                         "emergency stop of a car about 8")
    crab: FloatProperty(name="Largest crab angle", subtype="ANGLE", min=0.0, max=math.radians(45.0), step=100, precision=0,
                        default=0.0, options={"SKIP_SAVE"}, **_vehicle("get_crab", "set_crab", "vehicle_presets"),
                        description="Crab steering: all wheels turn the same way and the vehicle goes slantwise without turning. "
                                    "This is the furthest they go; 0 = it cannot. Every axle has to steer for it")


def _set_row(what: str) -> dict:
    """Get / set of one field of a track set's row (task 0868a): the number stands in the machine's text."""
    def get(self):
        from . import track_ride
        return track_ride.row_get(self, what)

    def set_(self, value):
        from . import track_ride
        track_ride.row_set(self, what, value)
    return {"get": get, "set": set_}


def _track_ride(getter: str, setter: str) -> dict:
    def get(self):
        from . import track_ride
        return getattr(track_ride, getter)(self)

    def set_(self, value):
        from . import track_ride
        getattr(track_ride, setter)(self, value)
    return {"get": get, "set": set_}


def _track_ride_renamed(self, context):
    from . import track_ride
    track_ride.renamed(self)


class FRTrackSet(bpy.types.PropertyGroup):
    """Task 0868a: one set of tracks of a machine (nothing is stored here: ``track_ride.row_get``)."""
    name: StringProperty(name="Name", options={"SKIP_SAVE"}, **_set_row("name"),
                         description="The set's name: messages after a Build and its joints are called after it")
    tilt: FloatProperty(name="Tilt", subtype="ANGLE", min=0.0, max=math.radians(45.0), step=100, precision=1,
                        options={"SKIP_SAVE"}, **_set_row("tilt"),
                        description="How far this set tilts forwards and backwards, each way. At the end of it the set "
                                    "stays there and the message after the Build says at which frame")
    side: FloatProperty(name="Side tilt", subtype="ANGLE", min=0.0, max=math.radians(30.0), step=100, precision=1,
                        options={"SKIP_SAVE"}, **_set_row("side"),
                        description="How far this set tilts to the left and to the right, each way. 0 = it only tilts "
                                    "forwards and backwards")


class FRTrackRide(bpy.types.PropertyGroup):
    """Task 0868a: a machine on track sets (``track_ride.py``; the text in ``data`` / ``made``: ``core/track_sets.py``)."""
    name: StringProperty(name="Name", default="Machine", update=_track_ride_renamed,
                         description="The machine's name. Its joints are called after it when they are made")
    uid: StringProperty(default="")
    top: PointerProperty(type=bpy.types.Object, description="The sub-assembly or model that holds the frame and all sets")
    top_uid: StringProperty(default="")
    data: StringProperty(default="", description="The machine's set-up: its sets, their pivots and how far they tilt")
    made: StringProperty(default="", description="The set-up its joints were made from; empty = not made yet")
    sets: CollectionProperty(type=FRTrackSet)
    sets_index: IntProperty(name="Set", default=0, **_row_shows("track_sets", "sets_index"),
                            description="Which set the page shows")
    level: EnumProperty(
        name="The frame", options={"SKIP_SAVE"}, **_track_ride("level_get", "level_set"),
        description="How the frame rests on its sets",
        items=[("PLANE", "Rests on its sets", "The frame lies as flat over all pivots as it can and tilts with the ground. What "
                "is left at each pivot is said in millimetres after the Build", "", 0),
               ("LEVEL", "Stays level", "The frame stays level; a cylinder at each set goes up and down with the ground", "", 1)])
    stroke: FloatProperty(name="Stroke", unit="LENGTH", min=0.0, soft_max=2.0, precision=2, options={"SKIP_SAVE"},
                          **_track_ride("stroke_get", "stroke_set"),
                          description="How far a set can go up and down against the frame, each way from where the model has it. "
                                      "A set at the end of it is named after the Build")
    trip: StringProperty(default="", description="How far Try it has driven the machine from its start")
    start: FloatVectorProperty(size=16, default=[1.0 if i % 5 == 0 else 0.0 for i in range(16)],
                               description="Where the machine stood before Try it")
    gone: FloatProperty(default=0.0, description="Metres driven with Try it")
    last: StringProperty(default="", description="What the last Build said about its pivots")
    forward: FloatProperty(name="Forward", unit="LENGTH", soft_min=-20.0, soft_max=20.0, step=10, precision=2,
                           options={"SKIP_SAVE"}, **_track_ride("forward_get", "forward_set"),
                           description="Drives the machine straight on: every track runs as far. Back to start puts it back")


def _platform(key: str) -> dict:
    """Get / set of one slider of a platform on cylinders (task 0857e): the value of its joint."""
    def get(self):
        from . import platforms
        return platforms.get_value(self.id_data, self, key)

    def set_(self, value):
        from . import platforms
        platforms.set_value(self.id_data, self, key, value)
    return {"get": get, "set": set_, "options": {"SKIP_SAVE"}}


def _platform_front_get(self):
    from . import platforms
    return list(platforms.P.FRONTS).index(platforms.draft(self)["front"])


def _platform_front_set(self, value):
    from . import platforms
    platforms.set_front(self, list(platforms.P.FRONTS)[value])


def _platform_renamed(self, context):
    from . import platforms
    platforms.renamed(self)


def _platform_still(self, context):
    from . import platforms
    platforms.still_changed(self)


class FRPlatform(bpy.types.PropertyGroup):
    """Task 0857e: a platform on three or six cylinders (``platforms.py``; the text in ``data`` / ``made``)."""
    name: StringProperty(name="Name", default="Platform", update=_platform_renamed,
                         description="The platform's name. Its joints are called after it when they are made")
    uid: StringProperty(default="")
    base: PointerProperty(type=bpy.types.Object, description="The part the cylinders stand on")
    base_uid: StringProperty(default="")
    plat: PointerProperty(type=bpy.types.Object, description="The part the cylinders carry")
    plat_uid: StringProperty(default="")
    data: StringProperty(default="", description="The platform's set-up: its cylinders, what rides on it and its front")
    made: StringProperty(default="", description="The set-up its joints were made from; empty = not made yet")
    strokes: StringProperty(default="", description="The strokes its limits were worked out from")
    last: StringProperty(default="", description="What the last Build said about its cylinders")
    front: EnumProperty(
        name="Front", options={"SKIP_SAVE"}, get=_platform_front_get, set=_platform_front_set,
        description="Which way the platform's front looks in the model: Shift forward goes that way, and Tilt forward puts "
                    "that side down",
        items=[("+X", "+X", "The front looks along the model's X axis", "", 0),
               ("-X", "−X", "The front looks against the model's X axis", "", 1),
               ("+Y", "+Y", "The front looks along the model's Y axis", "", 2),
               ("-Y", "−Y", "The front looks against the model's Y axis", "", 3)])
    height: FloatProperty(name="Height", unit="LENGTH", step=1, precision=3, **_platform("height"),
                          description="Raises and lowers the platform, from where the model has it. It stops where the first "
                                      "cylinder is at the end of its stroke")
    shift_x: FloatProperty(name="Shift forward", unit="LENGTH", step=1, precision=3, **_platform("shift_x"),
                           description="Moves the platform to its front, minus = back. It stops where the first cylinder is at "
                                       "the end of its stroke")
    shift_y: FloatProperty(name="Shift sideways", unit="LENGTH", step=1, precision=3, **_platform("shift_y"),
                           description="Moves the platform to its left, minus = to its right. It stops where the first "
                                       "cylinder is at the end of its stroke")
    tilt_x: FloatProperty(name="Tilt sideways", subtype="ANGLE", step=50, precision=1, **_platform("tilt_x"),
                          description="Leans the platform to its right, minus = to its left. It stops where the first cylinder "
                                      "is at the end of its stroke")
    tilt_y: FloatProperty(name="Tilt forward", subtype="ANGLE", step=50, precision=1, **_platform("tilt_y"),
                          description="Puts the platform's front down, minus = up. It stops where the first cylinder is at the "
                                      "end of its stroke")
    turn: FloatProperty(name="Turn", subtype="ANGLE", step=50, precision=1, **_platform("turn"),
                        description="Turns the platform to its left, minus = to its right. It stops where the first cylinder "
                                    "is at the end of its stroke")
    still: BoolProperty(name="Keep still at sea", default=False, update=_platform_still,
                        description="The platform stays level and in its place while the ship moves with the waves: its "
                                    "cylinders take up the ship's motion. Works while Vessel motion is on")
    good: FloatProperty(name="How well", subtype="PERCENTAGE", default=100.0, min=50.0, max=100.0, soft_min=80.0, step=100,
                        precision=0, update=_platform_still,
                        description="How much of the ship's motion is taken away. 100 % = perfectly still; a real one leaves a "
                                    "little: 95 % looks real")


class FRSceneSettings(bpy.types.PropertyGroup):
    # ---- import ----
    import_quality: EnumProperty(
        name="Quality", default="normal",
        description="How finely round shapes are made into triangles: the starting value of Detail in the import "
                    "settings window that opens after you pick or drop a STEP file",
        items=[("draft", "Draft", "Fast, coarse curves"),
               ("normal", "Normal", "Good for most renders"),
               ("fine", "Fine", "Smooth curves for close-ups (slower, more memory)")])
    import_up_axis: EnumProperty(
        name="Up axis", default="Z",
        description="Which axis points up in the CAD file: the starting value of Up axis in the import settings "
                    "window; a model's own Up axis can still be changed on its line after the import",
        items=[("Z", "Z up", "Most STEP files"), ("Y", "Y up", "Inventor parts drawn with Y up")])
    import_cache_search: StringProperty(
        name="Search", default="", options={"SKIP_SAVE"},
        description="Shows only the stored models whose name or folder holds these words")

    # ---- brand kit and finishing (task 0018) ----
    brand_name: StringProperty(name="Brand kit", update=_stand_brand_changed, default="",
                               description="The name of the brand kit this project uses (the company: logo, "
                                           "colours, font and contact line)")
    brand_logo: StringProperty(name="Logo", update=_stand_brand_changed, subtype="FILE_PATH",
                               description="The company logo as a PNG or JPG picture (a PNG with a see-through "
                                           "background is best)")
    brand_color1: FloatVectorProperty(name="Card colour", update=_stand_brand_changed, subtype="COLOR",
                                      size=3, min=0.0, max=1.0,
                                      default=(0.0075, 0.0144, 0.0273),
                                      description="The background of the title card and the end card. Left as "
                                                  "it is, the app makes the card light or dark by itself so that "
                                                  "the logo reads")
    brand_color2: FloatVectorProperty(name="Text colour", update=_stand_brand_changed, subtype="COLOR",
                                      size=3, min=0.0, max=1.0,
                                      default=(1.0, 1.0, 1.0),
                                      description="The colour of the text on the title card and the end card. "
                                                  "Left as it is, it is white on a dark card and dark on a light one")
    brand_font: StringProperty(name="Font", update=_stand_brand_changed, subtype="FILE_PATH",
                               description="A font file (.ttf or .otf) for the cards, captions and watermark. "
                                           "Empty: the app's own font")
    brand_contact: StringProperty(name="Contact line", update=_stand_brand_changed,
                                  description="The line under the logo on the end card, e.g. the website and e-mail "
                                              "address")
    still_logo: EnumProperty(
        name="Logo on images", default="NONE",
        description="Puts the brand kit's logo in a corner of every still image you render",
        items=[("NONE", "No logo", "No logo on images"), ("TL", "Top left", "Logo in the top left corner"),
               ("TR", "Top right", "Logo in the top right corner"),
               ("BL", "Bottom left", "Logo in the bottom left corner"),
               ("BR", "Bottom right", "Logo in the bottom right corner")])
    still_logo_size: FloatProperty(name="Logo size", default=0.12, min=0.03, max=0.4, precision=2, step=1,
                                   description="How wide the logo is on images, as a part of the picture width")
    # ---- task 0514 (user tests V4): the finishing in the camera view ----
    finish_in_view: BoolProperty(
        name="Show in the camera view", default=True, update=_redraw_views,
        description="Shows the labels, the logo and the captions of the video on top of the camera view, in the place "
                    "and size the finished video has them. Only in the camera view; nothing that is switched off")
    finish_card_view: EnumProperty(
        name="Card in the camera view", default="NONE", update=_redraw_views,
        description="Puts the title card or the end card over the camera view, as the video will show it, while you "
                    "set it up. Film: the picture with the logo and labels",
        items=[("NONE", "Film", "The camera view with the logo, labels and captions", 0),
               ("TITLE", "Title card", "The title card as the video starts", 1),
               ("END", "End card", "The end card as the video ends", 2),
               ("STILL", "Still", "The picture as a still image gets it: the still's logo (corner and size) and "
                                   "labels, not the video's", 3)])
    wm_on: BoolProperty(name="Watermark on the next renders", default=False,
                        description="Puts the watermark across images and videos you render or add to the queue "
                                    "while this is on. Each queued job remembers it, so you can send a draft and "
                                    "render the final without watermark")
    wm_kind: EnumProperty(name="Watermark", default="DRAFT",
                          description="What goes across the picture: the words DRAFT or CONFIDENTIAL, your own text, "
                                      "the Fresing logo or the logo of your brand kit",
                          items=[("DRAFT", "DRAFT", "The word DRAFT"),
                                 ("CONFIDENTIAL", "CONFIDENTIAL", "The word CONFIDENTIAL"),
                                 ("CUSTOM", "Own text", "Your own words"),
                                 ("FRESING_LOGO", "Fresing logo", "The Fresing logo as a picture"),
                                 ("KIT_LOGO", "Brand kit logo", "The logo of the brand kit you use, as a picture")])
    wm_text: StringProperty(name="Own text", default="PREVIEW",
                            description="Your own watermark words (used when Watermark is set to Own text)")
    wm_size: FloatProperty(name="Size", default=0.12, min=0.03, max=0.4, precision=2, step=1,
                           description="How big the watermark is: the letter height as a part of the picture "
                                       "height, or for a logo its size (the default 0.12 gives a logo about a third "
                                       "of the picture wide in the centre)")
    wm_place: EnumProperty(name="Place", default="CENTRE",
                           description="Where a logo watermark goes: in the centre, tiled across the whole picture "
                                       "or small in a corner. Words always go across the picture",
                           items=[("CENTRE", "Centre", "One logo in the middle of the picture"),
                                  ("TILED", "Tiled", "Many logos in a pattern across the whole picture, turned like the words"),
                                  ("TL", "Top left", "Small, in the top left corner"),
                                  ("TR", "Top right", "Small, in the top right corner"),
                                  ("BL", "Bottom left", "Small, in the bottom left corner"),
                                  ("BR", "Bottom right", "Small, in the bottom right corner")])
    wm_tint: EnumProperty(name="Logo colour", default="COLOUR",
                          description="The colour of a logo watermark: its own colours, all white (for dark pictures) "
                                      "or all dark (for light pictures)",
                          items=[("COLOUR", "Colour", "The logo as it is"),
                                 ("WHITE", "White", "The whole logo white"),
                                 ("DARK", "Dark", "The whole logo dark grey")])
    wm_opacity: FloatProperty(name="See-through", default=0.25, min=0.05, max=1.0, precision=2, step=5,
                              description="How strong the watermark is: 1 = solid, 0.25 = see-through (the default)")

    # ---- structure ----
    tree: CollectionProperty(type=FRTreeItem)
    tree_index: IntProperty(name="Structure row", default=0, get=_tree_index_get, set=_tree_index_set,
                            description="Which row of the structure list is selected")
    tree_depth: IntProperty(name="Levels", default=3, min=1, max=20,
                            description="How many levels of the assembly tree to show (older versions)")
    tree_search: StringProperty(name="Find in the tree", options={"TEXTEDIT_UPDATE"},
                                description="Shows every subassembly and part whose name contains this text")
    isolated: StringProperty(description="What 'Show only' is showing now ('' = everything)")
    small_part_mm: FloatProperty(name="Smaller than", default=6.0, min=0.1, soft_max=100.0, unit="NONE",
                                 description="Parts whose biggest side is smaller than this (in mm) are selected "
                                             "by 'Select the small parts'")

    # ---- looks ----
    groups: CollectionProperty(type=FRMaterialGroup)
    groups_index: IntProperty(name="Group row", default=0, **_row_shows("groups", "groups_index"),
        description="Which row of the group list is selected")
    # task 0355: where this project's looks come from (blender/assets.py; study 0344 2.5). "" = made before the
    # Fresing assets pack (counts as "code"); a new project gets "pack" or "code" at its first save; only "Use the new
    # Fresing looks" (0359) changes it later
    assets_source: StringProperty(
        name="Looks from", default="",
        description="Where this project's looks come from: the Fresing assets pack (pack) or the app's built-in looks "
                    "(code). Set when the project is made; changed only by Use the new Fresing looks")
    assets_version: StringProperty(
        name="Assets pack version", default="",
        description="The version of the Fresing assets pack this project's looks come from (empty for built-in looks)")
    # task 0273: this project's materials (the short list in 3 Looks, copies of the own materials its groups use)
    project_materials: CollectionProperty(type=FRProjectMaterial)
    find_text: StringProperty(name="Find parts", update=_find_changed,
                              description="Part names containing all these words (* = any text)")
    find_in_selected: BoolProperty(name="Only in the selected subassembly", default=False,
                                   update=_find_changed,
                                   description="Search only inside the subassembly selected in 2 Structure")
    found: CollectionProperty(type=FRFoundPart)
    found_index: IntProperty(name="Search result row", default=0, **_row_shows("found", "found_index"),
        description="Which row of the search result list is selected")
    group_aliases: CollectionProperty(type=FRGroupAlias)
    rules: CollectionProperty(type=FRRule)
    rules_index: IntProperty(name="Sorting rule row", default=0, **_row_shows("rules", "rules_index"),
        description="Which row of the sorting rule list is selected")
    schemes: CollectionProperty(type=FRScheme)
    schemes_index: IntProperty(name="Paint scheme row", default=0,
        description="Which row of the paint scheme list is selected")
    unmatched: IntProperty(default=0)
    face_group: StringProperty(
        name="Paint with",
        description="The group whose look the faces you click get. Pick a group, then press "
                    "'Paint faces' and click faces on the model. Empty: the group selected in the list above")
    face_only_copy: BoolProperty(
        name="Only this copy", default=False,
        description="Ticked: painting, Other group and Whole part change only the copy of the part you "
                    "click; the other copies keep their look. Unticked: every copy gets the same faces")
    face_painting: BoolProperty(default=False,
                                description="'Paint faces' is running in the view")
    # rule set (task 0015): the name of the rule set this project uses ('' = a project made before
    # 0.2.13, adopted on open) and the rule set as it was last loaded or saved (JSON), which is the
    # project's own copy: the project opens without the library, and "changed" compares with it
    rule_set: StringProperty(name="Rule set", description="The rule set this project uses")
    rule_set_data: StringProperty()

    # ---- background & light (and the surroundings: task 0016) ----
    live_update: BoolProperty(name="Live update", default=True)
    background: EnumProperty(
        name="Background", default="COLOR", update=_background_changed, items=BACKGROUND_ITEMS,
        description="Where the machine stands: a studio background, a 360° photo, or one of the built-in "
                    "surroundings (sea, vessel deck, quay, factory halls, warehouse). Its settings appear below")
    background_color: FloatVectorProperty(name="Colour", subtype="COLOR", size=3, min=0, max=1,
                                          default=(1.0, 1.0, 1.0), update=_world_changed,
                                          description="The background colour. Click the swatch to pick another one")
    lighting: EnumProperty(
        name="Lighting", default="STUDIO", update=_world_changed,
        description="What lights the machine. The background you see stays as it is. The light looks at the "
                    "top of this panel set it for you",
        items=studio.LIGHT_ITEMS)              # stored by number: old projects keep Studio, 360° photo, Sky
    sky_weather: EnumProperty(
        name="Weather", default="SUN", update=_world_changed, items=studio.WEATHER_ITEMS,
        description="Sun or overcast, wherever the sky gives the light (Sky, the sea, the deck, the quay)")
    hdri_path: StringProperty(name="360° photo", subtype="FILE_PATH", update=_world_changed,
                              description="The 360° photo (.hdr or .exr). The library button picks one from your "
                                          "Backgrounds folders; the folder button any file on your PC")
    light_hdri_path: StringProperty(name="Light from", subtype="FILE_PATH", update=_world_changed,
                                    description="The 360° photo that gives the light (it is not seen). The library "
                                                "button picks one from your Backgrounds folders")
    light_rotation: FloatProperty(name="Rotate light", default=0.0, min=-360, max=360, update=_world_changed,
                                  description="Turns the light, the sun or the 360° photo around the machine "
                                              "(degrees). Drag it and watch the shadows in Live preview")
    light_strength: FloatProperty(name="Light strength", default=1.0, min=0.0, soft_max=5.0, update=_world_changed,
                                  description="How bright the light is. 1 is normal; use Exposure to brighten the "
                                              "whole picture")
    sun_elevation: FloatProperty(name="Sun height", default=45.0, min=0.0, max=90.0, update=_world_changed,
                                 description="Height of the sun above the horizon (degrees): low gives long "
                                             "shadows and warm light, 90 is straight overhead")
    exposure: FloatProperty(name="Exposure", default=0.0, soft_min=-3, soft_max=3, update=_world_changed,
                            description="Makes the whole picture brighter (+) or darker (-), like a camera's "
                                        "exposure. +1 is twice as bright")
    floor: EnumProperty(
        name="Floor", default="SHADOW", update=_world_changed,
        description="What is under the machine",
        items=[("NONE", "None", "The machine floats: no floor and no shadow under it"),
               ("SHADOW", "Shadow only", "An invisible floor that only shows the machine's shadow"),
               ("VISIBLE", "Visible floor", "A solid floor in the background colour (or its own colour)")])
    floor_offset: FloatProperty(name="Floor gap", default=0.0, unit="LENGTH", update=_world_changed,
                                description="Lowers the floor under the machine by this much (0 = the machine "
                                            "stands on it). Also moves the surroundings")
    floor_use_own_color: BoolProperty(name="Own floor colour", default=False, update=_world_changed,
                                      description="Give the visible floor its own colour instead of the "
                                                  "background colour")
    floor_color: FloatVectorProperty(name="Floor colour", subtype="COLOR", size=3, min=0, max=1,
                                     default=(0.6, 0.6, 0.6), update=_world_changed,
                                     description="Colour of the visible floor")
    env_detail: EnumProperty(
        name="Detail", default="SIMPLE", update=_world_changed,
        description="How much is built around the machine",
        items=[("SIMPLE", "Simple", "Fewer things around the machine: renders fastest"),
               ("DETAILED", "Detailed", "More things around the machine and real waves on the sea: more "
                                        "believable, renders a little slower")])
    env_floor: EnumProperty(
        name="Floor", default="USED", update=_world_changed,
        description="The floor of a hall: as in a workshop that is worked in, or as new. Pick Clean for a spotless "
                    "floor, as in a showroom",
        items=[("USED", "Used", "Paint worn where people and trucks go, tyre marks, stains near the machines, dust "
                                "along the walls. Renders about a fifth slower than Clean"),
               ("CLEAN", "Clean", "A spotless floor, as on the day the hall opened")])
    env_look: EnumProperty(
        name="Look", default="PLAIN", update=_world_changed,
        description="How the place outdoors is drawn: as a real place, or with the plain shapes of before. Pick Plain "
                    "for a quiet picture with nothing round the machine",
        items=[("PLAIN", "Plain", "The plain shapes of before: a grey ground under the sky, a box as the ship, a bare "
                                  "quay. Renders fastest", 0),
               ("REAL", "Real", "A real place: a gravel pad, grass and fields to the horizon; a ship with a bow and a "
                                "house; a used quay with a vessel alongside. It leaves a terrain of the Outdoor tab "
                                "free", 1)])
    env_things: IntProperty(
        name="Things on the quay", default=60, min=0, max=100, subtype="PERCENTAGE", update=_world_changed,
        description="How much stands on the real quay: vehicles, pallets, a fence with a gate, light poles. They keep "
                    "clear of the machine and of the camera's side. 0 leaves only the quay, the ship and the sheds")
    env_stand_style: EnumProperty(                # task 0643
        name="Style", default="WHITE", update=_world_changed,
        description="How the exhibition stand looks. The logo and the colours come from the brand kit",
        items=list(_showroom.STYLE_ITEMS))
    env_stand_kit: StringProperty(
        name="Stand's brand kit", default="", update=_world_changed,
        description="The brand kit on the stand's walls. Empty: the kit this project uses for its videos and logos")
    env_stand_things: BoolProperty(
        name="Things around", default=False, update=_world_changed,
        description="Puts a counter, two stools, a leaflet stand and one person on the stand, beside the machine")
    sea_state: EnumProperty(
        name="Sea", default="CALM", update=_world_changed,
        description="How rough the sea is: calm for a quiet day in the harbour, rough for open sea in wind",
        items=[("CALM", "Calm", "A gentle breeze (Beaufort 3): a low swell, small ripples, hardly a white cap"),
               ("ROUGH", "Rough", "A strong breeze (Beaufort 6): higher waves, white caps here and there"),
               ("WIND", "From the wind", "The waves, ripples and white caps follow the wind of Weather & time "
                                         "(its strength and direction)")])
    sea_foam: BoolProperty(name="Foam", default=True, update=_world_changed,
                           description="White foam on the wave tops. Most visible on a rough sea")
    sea_moving: BoolProperty(name="Moving waves", default=True, update=_world_changed,
                             description="The waves move in animations. Off: the sea stands still (the same "
                                         "in every frame)")
    sea_depth: FloatProperty(
        name="Water depth", default=30.0, min=1.0, soft_max=500.0, unit="LENGTH", precision=1,
        update=_sea_water_changed,
        description="From the water's surface down to the seabed. The seabed shows through the cut-away; a cable "
                    "into the sea (4 Motion > Cables and paths) lies on it")
    water_suggested: FloatProperty(default=0.0, options={"HIDDEN"})   # task 0851c: the level the app put in (0 = none)
    water_keel: FloatProperty(default=0.0, options={"HIDDEN"})        # … and how much of it lies under the keel
    sea_floor: BoolProperty(
        name="Detailed ocean floor", default=False, update=_world_changed,
        description="Draws the seabed in the cut-away as a real one: sand waves, coarser patches, hollows, shells, "
                    "stones and seaweed, clear under the cable and round the piles. Off: the plain sand of older "
                    "projects, the fastest to render")
    sea_floor_kind: EnumProperty(
        name="Ocean floor", default="SAND", update=_world_changed,
        description="What the seabed is made of. Pick what lies at the site; the cable and the piles stay clear",
        items=[(f.key, f.title, f.what) for f in _FLOORS_SEA.values()])
    sea_floor_much: FloatProperty(
        name="How much lies on it", default=0.5, min=0.0, max=1.0, subtype="FACTOR", update=_world_changed,
        description="How many stones, shells and plants lie on the ocean floor. Halfway is usual for this floor, 0 is "
                    "bare ground")
    sea_floor_left: BoolProperty(
        name="Things people left behind", default=False, update=_world_changed,
        description="Puts old anchors, a piece of rope or chain, a tyre and a lobster pot here and there on the "
                    "ocean floor")
    sea_floor_shuffle: IntProperty(
        name="Shuffle", default=0, min=0, max=99, update=_world_changed,
        description="Lays the same ocean floor out in another way: other patches, stones and plants in other places. "
                    "The same number always gives the same floor")
    sea_clarity: FloatProperty(
        name="Water clarity", default=10.0, min=2.0, max=40.0, unit="LENGTH", precision=1, update=_world_changed,
        description="How far you can see through the water: 5 to 10 m (16 to 33 ft) is a usual North Sea, 30 to "
                    "40 m (100 to 130 ft) very clear water. Things further away behind the water fade into the water's colour")
    sea_under_look: EnumProperty(
        name="Look under water", default="REAL", update=_under_look_picked,
        items=[(k.key, k.name, k.about, i) for i, k in enumerate(_underwater.LOOKS)],
        description="Only for a camera under water: the style of the picture, on top of the ocean type and Water clarity. "
                    "Pick the one that fits your film, then change it with the sliders under Adjust the look; a saved scene "
                    "keeps its own. The sea seen from above stays the same")
    sea_uw_sight: _under_slider("sight")
    sea_uw_bright: _under_slider("bright")
    sea_uw_contrast: _under_slider("contrast")
    sea_uw_hue: _under_slider("hue")
    sea_uw_strong: _under_slider("strong")
    sea_uw_deep: _under_slider("deep")
    sea_uw_glow: _under_slider("glow")
    sea_uw_beams: _under_slider("beams")
    sea_uw_dance: _under_slider("dance")
    sea_uw_bits: _under_slider("bits")
    sea_cutaway: BoolProperty(
        name="Cut-away behind the stern", default=False, update=_sea_cutaway_changed,
        description="Takes a box of water away behind the stern so you see the cable hang down to the seabed. "
                    "Its walls show the water's colour and clarity")
    sea_cut_ground: BoolProperty(
        name="Show the ground in the cut-away", default=False, update=_world_changed,
        description="The cut goes on into the ground: a soil section (layers from sand to clay) where the box cuts the "
                    "seabed, so a pile or anything else below the seabed shows down to its end. It goes on by itself "
                    "when a part reaches below the seabed. Off: the seabed stays closed")
    sea_cut_auto: BoolProperty(
        name="Place it by the cable", default=True, update=_world_changed,
        description="On: the box reaches from the stern to past the touch-down of the cable into the sea. Off: "
                    "type its size and place")
    sea_cut_length: FloatProperty(
        name="Length", default=60.0, min=1.0, soft_max=1000.0, unit="LENGTH", precision=1, update=_world_changed,
        description="How long the cut-away box is, from the stern backwards")
    sea_cut_width: FloatProperty(
        name="Width", default=24.0, min=1.0, soft_max=500.0, unit="LENGTH", precision=1, update=_world_changed,
        description="How wide the cut-away box is")
    sea_cut_start: FloatProperty(
        name="From the stern", default=0.0, soft_min=-50.0, soft_max=200.0, unit="LENGTH", precision=1,
        update=_world_changed,
        description="Where the box starts, measured backwards from the stern (negative: under the vessel)")
    sea_cut_side: FloatProperty(
        name="Sideways", default=0.0, soft_min=-200.0, soft_max=200.0, unit="LENGTH", precision=1,
        update=_world_changed,
        description="Moves the box to the side (to starboard is negative)")
    sea_cut_camera: BoolProperty(
        name="Keep the touch-down in view", default=True, update=_world_changed,
        description="On: the cut-away placed by the cable grows towards the camera until the camera sees the hanging "
                    "cable and its touch-down through it (fitted at Build, at Touch-down here and with 'Fit to the "
                    "camera'). Off: the box only reaches from the stern to past the touch-down")
    water_level: FloatProperty(name="Water level", default=0.0, unit="LENGTH", soft_min=-20.0, soft_max=20.0,
                               update=_sea_water_changed,
                               description="Height of the water from the machine's lowest point. 0: the machine "
                                           "stands on the water; raise it to put the machine partly under water")
    photo_ground: BoolProperty(name="Stand on the photo's ground", default=True, update=_world_changed,
                               description="The ground of the 360° photo lies flat under the machine and catches "
                                           "its shadow, so the machine stands in the photo. Off: the photo stays "
                                           "far away and the Floor setting is used")
    photo_height: FloatProperty(name="Photo taken at", default=1.7, min=0.1, soft_max=10.0, unit="LENGTH",
                                update=_world_changed,
                                description="How high above the ground the 360° photo was taken (most are taken "
                                            "at 1.5-2 m). Change it until the machine stands on the photo's floor "
                                            "at the right size")
    env_show_in_view: BoolProperty(name="Show in the view", default=True, update=_env_view_changed,
                                   description="Show the surroundings in the 3D view while you work. Renders "
                                               "always include them")
    operator_visible: BoolProperty(
        name="Show the operator", default=True, update=_operator_shown,
        description="Show the operator who changes the tools, its trolley and the tools it carries (a step with "
                    "'Who changes the tool: Person'). Saved with a scene: hide it for one shot. Hidden, the tools "
                    "swap in the spindle without anyone")
    props_visible: BoolProperty(name="Show props", default=True, update=_props_shown,
                                description="Show or hide all props for scale (person, container, pallet, "
                                            "barrier) in the view and in renders")
    props_detail: EnumProperty(
        name="Detail", default="AUTO", update=_props_detail_changed,
        description="How much detail the props have in the view and in renders. Auto keeps the light versions for "
                    "props far from the camera, so many props stay quick",
        items=[("AUTO", "Auto (by distance)", "Detailed near the camera, light beyond the distance below", 0),
               ("DETAILED", "Always detailed", "Every prop in full detail, however far away", 1),
               ("LIGHT", "Always light", "Every prop in its light version: quickest, for many props or a quick "
                                         "look", 2)])
    people_preview: FloatProperty(name="Preview", default=0.0, min=0.0, max=1.0, subtype="FACTOR",
                                  update=_preview_changed,
                                  description="Drag to see the people at a moment of their time without building "
                                              "(0 = the start). Build makes the keys")
    props_far: FloatProperty(name="Light beyond", default=30.0, min=1.0, soft_max=200.0, unit="LENGTH",
                             update=_props_detail_changed,
                             description="With Detail on Auto: props further than this from the camera use their "
                                         "light version. Close-ups always show the detailed one")

    # ---- camera (task 0017) ----
    view_frame: EnumProperty(
        name="Frame", default="MODEL",
        description="What the view buttons and Fit fill the picture with",
        items=[("MODEL", "Whole model", "The whole visible machine fills the picture", 0),
               ("SELECTION", "Selection", "Only what is selected fills the picture (click a subassembly "
                                          "first). Nothing selected: the whole machine", 1)])
    view_space: EnumProperty(
        name="Space around", default="NORMAL",
        description="How much room the view buttons and Fit leave around the machine (or the selection)",
        items=[("TIGHT", "Tight", "The machine just fits: almost no space around it", 0),
               ("NORMAL", "Normal", "A little space around the machine", 1),
               ("ROOMY", "Roomy", "Clear space around the machine, for text or a logo next to it", 2)])
    cameras_index: IntProperty(name="Camera", get=_camera_index_get, set=_camera_index_set,
                               description="Click a camera to look through it: Render image uses it. Double-click "
                                           "its name to rename it")
    camera_lens: FloatProperty(
        name="Lens", min=8.0, max=600.0, soft_min=14.0, soft_max=300.0, step=100, precision=0,
        get=_lens_get, set=_lens_set,
        description="Lens of the active camera in mm. 50 looks natural; 24-35 shows more and looks wider; "
                    "85-135 makes the machine look flatter. Press Fit after changing it")
    camera_blur: EnumProperty(
        name="Background blur", items=studio.BLUR_ITEMS, get=_blur_get, set=_blur_set,
        description="Blurs what is far in front of or behind the sharp spot, like a photo camera. The same "
                    "look on a small and a big machine. Each camera keeps its own")

    # ---- turntable video (task 0017) ----
    turntable_seconds: FloatProperty(
        name="Length (s)", default=10.0, min=2.0, max=600.0, soft_max=60.0, step=100, precision=0,
        description="How long one full turn around the machine takes, in seconds. The video loops: its end "
                    "joins its start without a jump")
    turntable_height: EnumProperty(
        name="Camera height", default="MIDDLE", items=studio.TURNTABLE_HEIGHT_ITEMS,
        description="How high the camera is while it goes round the machine")
    turntable_quality: EnumProperty(
        name="Quality", default="preview",
        description="Fast preview (EEVEE) shows the turn in minutes on a PC with a graphics card; without one it "
                    "is slower than Draft. Draft to Best: real light, cleaner but slower. A turntable has many "
                    "frames: try Fast preview first (without a graphics card: Draft)",
        items=[("eevee", "Fast preview (EEVEE)", "Real-time engine: a quick look at the turn, in minutes"),
               ("draft", "Draft", "Real light, grainy, quick"), ("preview", "Preview", "Real light, a bit grainy"),
               ("final", "Final", "Real light, clean"), ("best", "Best", "Real light, very clean (slow)")])
    # task 0480f: the turntable shows an exploded view the whole turn round
    turntable_xview: StringProperty(
        name="Exploded view",
        description="An exploded view the turntable shows all the way round (made in Fresing > Exploded views…). "
                    "Empty: the model as it is now. Make turntable again after a change")
    turntable_xview_shown: FloatProperty(
        name="Shown", subtype="PERCENTAGE", default=100.0, min=0.0, max=100.0, precision=0,
        description="How far the exploded view is shown in the turntable: 100 % = the exploded view, 50 % = half "
                    "way")

    # ---- one-click product video (task 0101) ----
    pv_seconds: EnumProperty(
        name="Length", default="60",
        items=[("20", "About 20 s", "A very short clip for social media: one turn, one or two motions, a quick "
                                    "take-apart. Cards included, so less is left out when you switch the cards off", "", 3),
               ("30", "About 30 s", "A short video: one turn, a few motions, a quick take-apart", "", 0),
               ("60", "About 60 s", "A full first video", "", 1),
               ("90", "About 90 s", "A long video with time for each piece", "", 2)],
        description="About how long the video is, cards included. The steps share the time between them")
    pv_sub: EnumProperty(
        name="Take apart", default="AUTO",
        items=[("AUTO", "Biggest (automatic)", "The subassembly with the most parts (at least 5) that is not "
                                                   "the whole model"),
               ("SELECTED", "The selected one", "The subassembly selected in the structure list (3 Structure)"),
               ("NONE", "None", "No take-apart in the video")],
        description="Which subassembly flies apart and together again in the video")
    pv_motions: IntProperty(
        name="Motions", default=3, min=0, max=8,
        description="How many of the machine's motions to show: the joints with the longest travel first (each goes "
                    "to its far limit and back), then the saved poses. 0 = none")
    pv_title_on: BoolProperty(name="Title card", default=True,
                              description="Starts the video with a title card in the brand kit's colours (3 s)")
    pv_end_on: BoolProperty(name="End card", default=True,
                            description="Ends the video with the brand kit's end card (3 s)")
    pv_title: StringProperty(name="Title", description="The big text on the title card. Empty: the project's name")
    pv_captions: BoolProperty(name="Captions", default=False,
                              description="Shows the name of each step as a caption while it plays")

    # ---- output ----
    out_format: EnumProperty(name="Format", items=FORMAT_ITEMS, default="presentation", update=_output_changed,
                             description="What the picture is for: sets its shape (16:9, A4...). The size in "
                                         "pixels is shown under Quality")
    out_resolution: EnumProperty(name="Resolution", items=RES_ITEMS, default="hd", update=_output_changed,
                                 description="How many pixels the picture has. Bigger is sharper and takes longer")
    out_orientation: EnumProperty(
        name="Orientation", default="auto", update=_output_changed,
        description="Picture lying (landscape) or standing (portrait)",
        items=[("auto", "Default", "The usual way round for this format"), ("landscape", "Landscape", "Lying"),
               ("portrait", "Portrait", "Standing")])
    out_dpi: EnumProperty(name="DPI", items=[(str(d), f"{d} dpi", "") for d in presets.DPI_CHOICES],
                          default="300", update=_output_changed,
                          description="Print sharpness: 300 dpi for brochures and posters, 150 dpi is enough "
                                      "for large posters seen from a distance")
    out_use_bleed: BoolProperty(name="Bleed", default=False, update=_output_changed,
                                description="Adds a strip around print formats that the printer cuts off, so no "
                                            "white edge shows. Ask your printer whether they want it")
    out_bleed_mm: FloatProperty(name="Bleed (mm)", default=3.0, min=0.0, max=20.0, update=_output_changed,
                                description="Width of the bleed strip in mm (usually 3)")
    out_custom_w: IntProperty(name="Width", default=1920, min=16, max=16384, update=_output_changed,
                              description="Width of the picture in pixels")
    out_custom_h: IntProperty(name="Height", default=1080, min=16, max=16384, update=_output_changed,
                              description="Height of the picture in pixels")
    out_folder: StringProperty(name="Own folder", subtype="DIR_PATH",
                               description="A folder of this project's own for its pictures, videos and 3D pages: it "
                                           "wins over Save to. Empty: Save to decides (Fresing Settings > Exports)")
    out_place: StringProperty(name="Save to", default="",
                              description="The export place this project's pictures, videos and 3D pages go to "
                                          "(Fresing Settings > Exports). Empty: your default place")
    out_file_type: EnumProperty(name="File", default="PNG",
                                description="File type of the saved picture",
                                items=[("PNG", "PNG", "Best quality, keeps a transparent background"),
                                       ("JPEG", "JPEG", "Small files for e-mail and web; no transparency")])
    quality: EnumProperty(
        name="Quality", default="final",
        description="How clean the render is. Higher is cleaner and takes longer",
        items=[("draft", "Draft", "A quick check at half size"), ("preview", "Preview", "Full size, a bit grainy"),
               ("final", "Final", "Clean: for most pictures"), ("best", "Best", "Very clean for big prints; slow")])
    use_gpu: BoolProperty(name="Use graphics card", default=True,
                          description="Render on the graphics card (much faster). Off: on the processor")
    last_render: StringProperty(name="Last render", description="The image saved by the last Render image")
    last_quick_look: StringProperty(name="Last quick look",              # task 0513: Open beside Quick look
                                    description="The video saved by the last Quick look")

    # ---- motion ----
    joints: CollectionProperty(type=FRJoint)
    joints_index: IntProperty(name="Joint", default=0, update=_joint_clicked,
                              description="Click a joint to see its settings below: its arrow shows in the view and "
                                          "the parts it moves light up (a joint riding on it in a lighter shade). "
                                          "Double-click to rename")
    show_joints: BoolProperty(name="Show joint axes", default=True, update=_show_joints_changed,
                              description="Shows or hides the joints' arrows and the cylinders' pin markers in the "
                                          "view. They never show in renders")
    cylinders: CollectionProperty(type=FRCylinder)
    cylinders_index: IntProperty(name="Cylinder row", default=0, **_row_shows("cylinders", "cylinders_index"),
        description="Which row of the cylinder list is selected")
    cyl_pick_barrel: CollectionProperty(type=FRObjectRef)       # what Add cylinder will use
    cyl_pick_rod: CollectionProperty(type=FRObjectRef)
    mechanisms: CollectionProperty(type=FRMechanism)
    mechanisms_index: IntProperty(name="Mechanism", default=0, update=_mechanism_clicked,
                                  description="Click a mechanism to see its settings below: its drive joint's arrow "
                                              "shows in the view and its moving links light up. Double-click to "
                                              "rename")
    # closed rings (task 0857f): where parts of a ring stay together; the note: why a ring does not close, or stops
    loops: CollectionProperty(type=FRLoop)
    loops_index: IntProperty(name="Ring row", default=0, **_row_shows("loops", "loops_index"),
                             description="Click a row to light up the two parts that stay together there. Double-click to "
                                         "rename")
    loops_note: StringProperty()
    mech_base: PointerProperty(type=bpy.types.Object)          # what Add mechanism stands on ('' = the parent)
    mech_kind: EnumProperty(name="Type", items=MECHANISM_KINDS, default="SCISSOR",
                            description="What kind of mechanism to add; the steps below change with it")
    poses: CollectionProperty(type=FRPose)
    poses_index: IntProperty(name="Pose row", default=0,
        description="Which row of the pose list is selected")
    # drives (task 0846c): things that go along a path over the ground
    drives: CollectionProperty(type=FRDrive)
    drives_index: IntProperty(name="Drive", default=0, **_row_shows("drives", "drives_index"),
                              description="Click a drive to see its path in the view and its settings below. Double-click to "
                                          "rename")
    # the live ground (task 0861b): parts that cut, push and press the soil
    soil: PointerProperty(type=FRSoilSettings)
    ground_cut: PointerProperty(type=FRGroundCut)                      # task 0869b: a look into the ground
    # lead motions (task 0309): the short list of the machine's functions, one slider each
    lead_motions: CollectionProperty(type=FRLeadMotion)
    lead_index: IntProperty(name="Lead motion", default=0, **_row_shows("lead", "lead_index"),
                            description="Click a lead motion to see and change its joints below")
    lead_pose_a: StringProperty(name="Start pose", description="The saved pose the lead motion starts at (0 %)")
    lead_pose_b: StringProperty(name="End pose", description="The saved pose the lead motion ends at (100 %)")
    lead_pick: StringProperty(name="Joint", description="A joint to add as a row: type its values in the row")
    lead_overlap: FloatProperty(name="Overlap", subtype="PERCENTAGE", default=10.0, min=0.0, max=50.0, precision=0,
                                description="How far each stage runs into the next one, in % of the slider (0: one "
                                            "stage ends, then the next starts)")
    lead_rec: StringProperty(default="")       # Record: the joints' values at Set start (JSON), '' = not recording
    lead_last: StringProperty(default="")      # the lead motions moved last, newest first (JSON): "moved by …"
    explode_factor: FloatProperty(name="Distance", default=0.5, min=0.0, soft_max=3.0,
                                  description="How far the pieces move apart (0.5 = half their distance from the "
                                              "centre). Then press Explode")
    explode_direction: EnumProperty(name="Direction", default="RADIAL",
                                    description="Which way the pieces move: outwards from the centre, along X, "
                                                "along Y, or up and down", items=[
        ("RADIAL", "Outwards", ""), ("X", "Along X", ""), ("Y", "Along Y", ""), ("Z", "Up / down", "")])
    explode_level: EnumProperty(name="Pieces", default="CHILDREN",
                                description="What moves apart: the subassemblies directly inside the selected one, "
                                            "or every single part", items=[
        ("CHILDREN", "Subassemblies", "Move the subassemblies inside it"),
        ("PARTS", "Every part", "Move every single part")])
    # task 0480c: named exploded views (the Exploded views window); explode_* above keep their meaning, no longer shown
    exploded_views: CollectionProperty(type=FRExplodedView)
    exploded_views_index: IntProperty(name="Exploded view", default=0, update=_xv_clicked,
                                      description="Click an exploded view to show it and edit it below")

    # ---- visibility sets & scenes ----
    visibility_sets: CollectionProperty(type=FRVisSet)
    visibility_index: IntProperty(name="Visibility set row", default=0, **_row_shows("visibility", "visibility_index"),
        description="Which row of the visibility set list is selected")
    shots: CollectionProperty(type=FRShot)
    shots_index: IntProperty(name="Saved scene row", default=0,
        description="Which row of the saved scene list is selected")
    active_shot: StringProperty()

    # ---- animation ----
    animations: CollectionProperty(type=FRAnimation)
    animations_index: IntProperty(name="Animation row", default=0,
                                  description="Which row of the animation list is selected")
    anim_baked: StringProperty()
    anim_bars: BoolProperty(                    # task 0480d: the steps as bars on the time line
        name="Steps on the time line", default=True, update=_anim_bars_toggled,
        description="Shows the animation's steps as bars on the time line under the 3D view. Drag a bar to move its "
                    "step, drag its right end to change how long it lasts, drag the small handle at its left end to "
                    "play only that step")
    bars_view: EnumProperty(                    # task 0856c; Moves is what a project from before it opens with
        name="Drawn as", default="MOVES", items=[
            ("MOVES", "Moves", "The time line shows every step as a bar from its start to its end", 0),
            ("STATES", "States", "The time line shows what is reached: a key with its name at the moment a pose, a "
                                 "camera or a view is there, the move to it before it. Drag a key and the moves round "
                                 "it follow; Ctrl + drag puts the same state there again; X takes it away", 1)],
        description="How the time line draws the animation's steps. The steps themselves stay the same")
    anim_restore_saved: BoolProperty(default=False)
    anim_restore_pose: PointerProperty(type=FRPose)
    anim_restore_visibility: PointerProperty(type=FRVisSet)
    anim_restore_camera: StringProperty()

    # ---- labels pointing at parts (task 0025) ----
    callouts: CollectionProperty(type=FRCallout)
    callouts_index: IntProperty(name="Label row", default=0, **_row_shows("callouts", "callouts_index"),
        description="Which row of the label list is selected")
    # ---- X-ray look and trail lines (task 0073) ----
    xray_color: FloatVectorProperty(name="X-ray colour", subtype="COLOR", size=3, min=0.0, max=1.0,
                                    default=(0.35, 0.65, 1.0), update=_xray_style,
                                    description="The colour of the X-ray look (every X-ray part follows it)")
    xray_strength: FloatProperty(name="Strength", default=0.7, min=0.0, max=1.0, subtype="FACTOR",
                                 update=_xray_style,
                                 description="How strongly the X-ray look shows: 0 = almost invisible, 1 = clearly "
                                             "drawn edges and a coloured haze")
    trails: CollectionProperty(type=FRTrail)
    trails_index: IntProperty(name="Trail row", default=0, **_row_shows("trails", "trails_index"),
        description="Which row of the trail list is selected")
    # ---- slice / section view (task 0086) ----
    cuts: CollectionProperty(type=FRCut)
    cuts_index: IntProperty(name="Camera cut row", default=0, **_row_shows("cuts", "cuts_index"),
        description="Which row of the camera cut list is selected")
    cut_new_shape: EnumProperty(name="Shape", default="PLANE",
                                description="The shape of the next slice you add",
                                items=[("PLANE", "Plane", "Cuts the parts in two and takes away the half facing "
                                        "you", "MESH_PLANE", 0),
                                       ("BOX", "Box", "Takes away the quarter of the parts that faces you",
                                        "MESH_CUBE", 1)])
    callouts_on: BoolProperty(name="Labels in renders", default=True,
                              description="Draws the labels (with their lines) in stills and in MP4 videos. Off: "
                                          "none of them is drawn")
    callout_size: EnumProperty(name="Text size", default="MEDIUM",
                               description="How big the words in the labels are",
                               items=[("SMALL", "Small", "Fine print"), ("MEDIUM", "Medium", "Normal"),
                                      ("LARGE", "Large", "Easy to read on a phone")])

    # ---- render queue ----
    queue: CollectionProperty(type=FRQueueJob)
    queue_index: IntProperty(name="Queue job row", default=0,
        description="Which row of the queue job list is selected")
    queue_dir: StringProperty()
    queue_pid: IntProperty(default=0)
    queue_delay_mode: EnumProperty(
        name="Start", default="IN",
        description="When the queue starts by itself: a number of hours and minutes from now, or at a clock time",
        items=[("IN", "In …", "Starts after the hours and minutes you set"),
               ("AT", "At …", "Starts at the clock time you set, today or tomorrow")])
    queue_delay_hours: IntProperty(name="Hours", default=1, min=0, max=12,
                                   description="Hours to wait before the queue starts (0–12)")
    queue_delay_minutes: IntProperty(name="Minutes", default=0, min=0, max=59,
                                     description="Minutes to wait before the queue starts (0–59)")
    queue_at_hour: IntProperty(name="Hour", default=18, min=0, max=23,
                               description="Hour of the clock time the queue starts (0–23)")
    queue_at_minute: IntProperty(name="Minute", default=0, min=0, max=59,
                                 description="Minute of the clock time the queue starts (0–59)")

    # ---- model update report ----
    report_new: CollectionProperty(type=FRReportLine)
    report_missing: CollectionProperty(type=FRReportLine)
    report_notes: CollectionProperty(type=FRReportLine)
    report_title: StringProperty()
    report_left: CollectionProperty(type=FRReportLine)      # task 0342: what the import settings left out

    # ---- milling (task 0027) ----
    milling: PointerProperty(type=FRMilling)
    # ---- CNC machine for G-code programs (task 0026) ----
    cnc: PointerProperty(type=FRCnc)
    # ---- coolant (task 0042) ----
    coolant: PointerProperty(type=FRCoolant)

    # ---- way covers (task 0034) ----
    waycovers: CollectionProperty(type=FRWayCover)       # task 0035: several covers (one each side, several axes)
    waycovers_index: IntProperty(name="Way cover row", default=0, **_row_shows("waycovers", "waycovers_index"),
        description="Which row of the way cover list is selected")
    place: PointerProperty(type=FRPlaceSettings)         # task 0292: 2 Structure > Place
    patterns: CollectionProperty(type=FRPattern)         # task 0798: 2 Structure > Patterns
    pattern_index: IntProperty(name="Pattern row", default=0, min=0, description="Which pattern is picked")
    view_render: PointerProperty(type=FRViewRender)      # task 0467: Render this view's last choice
    printing: PointerProperty(type=FRPrint)              # task 0871: the model for 3D printing
    # ---- clash check (task 0065) ----
    clash: PointerProperty(type=FRClash)
    # ---- the app makes the toolpath (task 0029) ----
    toolpath: PointerProperty(type=FRToolpath)
    # ---- vessel motion at sea (task 0085) ----
    vessel: PointerProperty(type=FRVessel)
    floating: PointerProperty(type=FRFloating)           # task 0840b
    vessel_work: PointerProperty(type=FRVesselWork, description="What the vessel does: still, ahead, sideways or "
                                                                 "turning (5 Scene & Render > Vessel at work)")
    # ---- hoses, cables and drag chains (task 0058) ----
    flex: CollectionProperty(type=FRFlex)
    flex_index: IntProperty(name="Hose or chain row", default=0, **_row_shows("flex", "flex_index"),
        description="Which row of the hose or chain list is selected")
    # ---- cables and paths (task 0078) ----
    cables: CollectionProperty(type=FRCable)
    cables_index: IntProperty(name="Cable row", default=0, **_row_shows("cables", "cables_index"),
        description="Which row of the cable list is selected")
    ground_lays: CollectionProperty(type=FRGroundLay)      # cables from the ground into the ground (task 0870b)
    ground_kind: EnumProperty(
        name="Kind", default="LAND", items=[("LAND", "Power cable", "A power cable for in the ground, black", 0),
                                            ("DATA", "Data cable", "A data cable or its plastic duct, orange", 1)],
        description="What the next cable is that you lay into the ground. Its colour, its kind and its thickness can be changed "
                    "for each cable afterwards")
    ground_thickness: FloatProperty(
        name="Thickness", unit="LENGTH", default=0.1, min=0.001, soft_max=0.3, precision=3,
        description="How thick the next cable is that you lay into the ground: its outside diameter. You can change it for each "
                    "cable afterwards")
    spools: CollectionProperty(type=FRSpool)               # drums and carousels the cables come off (task 0080)
    spools_index: IntProperty(name="Drum row", default=0, **_row_shows("spools", "spools_index"),
        description="Which row of the drum list is selected")
    # ---- tracks and belts (task 0079) ----
    tracks: CollectionProperty(type=FRTrack)
    tracks_index: IntProperty(name="Track row", default=0, **_row_shows("tracks", "tracks_index"),
        description="Which row of the track list is selected")
    cable_speed: StringProperty(
        name="Speed from joint", default="",
        description="Add cable gives the new cable this slide joint as its speed (its value is the metres of cable "
                    "paid out), for example a joint that already turns rollers. Empty: the app makes a new joint")
    # ---- web 3D model (task 0099) ----
    web3d: PointerProperty(type=FRWeb3D)
    # ---- weather and time of day (task 0109) ----
    sea: PointerProperty(type=FRSea, description="The sea's ocean type and its controls (5 Scene & Render > "
                                                 "Background & surroundings > Sea, task 0402)")
    ship: PointerProperty(type=FRShipLook, description="How the ship of the Vessel deck and the Harbour quay is painted and "
                                                   "set up (5 Scene & Render > Background & surroundings, task 0837b)")
    weather: PointerProperty(type=FRWeather, description="Weather and time of day: sun or night, clouds, fog, rain, "
                                                         "snow and wind (5 Scene & Render > Weather & time)")
    # ---- a house from House Planner (task 0114) ----
    house: PointerProperty(type=FRHouse, description="The house imported from House Planner and its last bake "
                                                     "(5 Scene & Render > House from House Planner)")
    # ---- vehicles on their wheels (task 0847a) ----
    vehicle_rigs: CollectionProperty(type=FRVehicleRig)
    vehicle_rigs_index: IntProperty(name="Vehicle", default=0, **_row_shows("vehicles", "vehicle_rigs_index"),
                                    description="Which vehicle the page shows")
    # ---- machines on track sets (task 0868a) ----
    track_rides: CollectionProperty(type=FRTrackRide)
    track_rides_index: IntProperty(name="Machine", default=0, **_row_shows("track_rides", "track_rides_index"),
                                   description="Which machine the page shows")
    # ---- platforms on cylinders (task 0857e) ----
    platforms: CollectionProperty(type=FRPlatform)
    platforms_index: IntProperty(name="Platform", default=0, **_row_shows("platforms", "platforms_index"),
                                 description="Which platform the page shows")
    # ---- the lifting plan (task 0201) ----
    crane_setup: PointerProperty(type=FRCraneSetup, description="Set up a crane: the steps' settings (task 0203)")
    lifting: PointerProperty(type=FRLifting, description="The lifting plan: placed cranes and loads "
                                                         "(8 Lifting plan)")
    maker: PointerProperty(type=FRMaker, description="The Surroundings maker: its tab, Simple / More and the floor "
                                                     "plan under the floor (task 0619)")
    instructions: PointerProperty(type=FRInstructions, description="Make > Assembly instructions (PDF): the form's "
                                                                   "choices (task 0534)")

    # ---- the side panel: workspace, what shows, the set-up window (task 0062) ----
    ws_name: StringProperty(
        name="Workspace", default="",
        description="The workspace this project uses: which functions the side panel shows. Empty in a project "
                    "from before workspaces: it opens in your default workspace with everything it uses shown")
    ws_data: StringProperty(
        default="", description="Your own workspace as this project uses it (kept in the project, so it opens the "
                                "same on a PC that does not have the workspace's file)")
    ws_ticks: StringProperty(
        default="", description="The function families you switched on or off in this project, on top of its "
                                "workspace")
    saved_by: StringProperty(
        default="", options={"HIDDEN"},
        description="Who saved this project last (the PC user's name), written at every save (task 0333). A project "
                    "saved by someone else opens in your own workspace, and says so once")
    panels_open: StringProperty(
        default="", description="Which sections and sub-panels were open when the project was saved (used with "
                                "Preferences > Keep sections as I left them)")
    next_hidden: BoolProperty(
        name="Hide What's next", default=False,
        description="Hides the What's next card at the top of the Fresing tab in this project. It also goes away by "
                    "itself after the first render")
    rendered_once: BoolProperty(
        default=False, description="A picture or video was made in this project: the What's next card is not "
                                   "needed any more")
    setup_kind: EnumProperty(
        name="Set-up", default="CNC",
        description="What the Set-up window sets up, one step at a time. The steps use the same buttons as the side "
                    "panel: what you do here shows there too",
        items=[("CNC", "Set up a CNC mill", "The axes X, Y and Z, the spindle, the tool and the workpiece, the work "
                                            "zero, then the step that runs a G-code program"),
               ("MECH", "Set up a mechanism", "The type, the base, the moving links, then Add mechanism"),
               ("CRANE_MOBILE", "Set up a mobile crane", "A telescopic crane on wheels: slew, luff, telescope, "
                                                         "hoist, hook block, outriggers, masses and its load chart"),
               ("CRANE_CRAWLER", "Set up a crawler crane", "A lattice-boom crane on tracks: tracks, slew, boom, "
                                                           "luffing jib, hoist, hook block, masses and its chart"),
               ("CRANE_KNUCKLE", "Set up a knuckle-boom crane", "A truck-mounted knuckle-boom crane: slew, main "
                                                                "boom, knuckle, extensions, stabilisers, its chart"),
               ("CRANE_OTHER", "Set up another crane", "Any other crane: its joints in your order, each given its "
                                                       "role by hand"),
               ("VEHICLE", "Set up a vehicle", "A car, a truck or a trailer on its wheels: its wheels, which axles "
                                               "steer, its suspension"),
               ("TRACKED", "Set up a tracked machine", "A heavy machine whose frame rests on two or more sets of tracks: "
                                                       "the sets, their pivots, how far they tilt"),
               ("PLATFORM", "Platform on cylinders", "A platform on three or six cylinders – a gangway kept still at sea, a "
                                                     "tilting table: the base, the platform, its cylinders"),
               ("CRANE_AFRAME", "Set up an A-frame", "An A-frame on a ship's deck: its tilt, the sheave, the winch, its load "
                                                     "per tilt angle")])
    setup_step: IntProperty(
        name="Step", default=0, min=0,
        description="The step of the set-up the Set-up window shows. Saved with the project: the window opens where "
                    "you left off")

    last_message: StringProperty(default="")
    # cached so panels and sliders don't scan thousands of objects on every redraw
    model_count: IntProperty(default=0)
    bounds_valid: BoolProperty(default=False)
    bounds_min: FloatVectorProperty(size=3, default=(0.0, 0.0, 0.0))
    bounds_max: FloatVectorProperty(size=3, default=(1.0, 1.0, 1.0))
    # ---- lamps that work (task 0836a) ----
    lamp_lights: EnumProperty(
        name="Vehicle lamps", default="NORMAL", update=_lamp_lights_changed,
        description="How many lamps of vehicles, ships and machines throw real light on the ground and on what stands "
                    "near. Every lamp glows whatever you pick; more real light takes longer to render and gives more "
                    "grain",
        items=[("FEW", "Few", "Only headlamps, work lights and beacons near the camera (60 m) light the scene: for "
                              "many vehicles in one picture", 1),
               ("NORMAL", "Normal", "Headlamps, work lights and beacons to 150 m; indicators, stop and reversing "
                                    "lamps close by", 2),
               ("ALL", "All", "Every lamp lights the scene, also the small ones and at any distance: for a close "
                              "picture of one vehicle", 3)])


REGISTERS_ITSELF = True                     # task 0585e: its register() registers CLASSES (blender/registry.py)
# ---------------------------------------------------------------------------
# task 0536d: settings shown in the user's units – a shown twin beside each stored setting (blender/units_fields.py;
# nothing stored changes). Site-scale lengths (stored in metres) follow Distances; the rest their own kind.
# ---------------------------------------------------------------------------
from . import units_fields as _uf  # noqa: E402

_uf.twin(FRCable, "sea_layback", "distance", as_="sea_layback_m", name="Layback")
_uf.twins(FRGroundLay, "distance", None, "depth", "ahead", "behind", "pickup")                    # task 0870b
_uf.twin(FRCable, "sea_depth", "distance", as_="sea_depth_m", name="Water depth")
_uf.twin(FRCable, "sea_laid", "distance", as_="sea_laid_m", name="On the seabed")
_uf.twin(FRCable, "mbr", "distance", as_="mbr_m", name="Smallest bend", precision=2)
_uf.twins(FRCable, "distance", None, "a_free", "b_free")
_uf.twins(FRJoint, "turning", "°/s", "real_turn")
_uf.twins(FRJoint, "speed", "m/min", "real_slide")
_uf.twins(FRDrive, "distance", "m", "radius")
_uf.twins(FRSoilSettings, "distance", "m", "hard", "level")
_uf.twins(FRGroundLayer, "distance", "m", "thick")
_uf.twins(FRGroundCut, "distance", "m", "beside_at", "length", "shift", "wide", "deep", "slot_deep", "slot_wide", "water")
_uf.twin(FRCable, "back_tension", "force", "kN")
_uf.twin(FRCableRider, "at", "distance")
_uf.twin(FRSpool, "wound", "distance", "m")
_uf.twins(FRVessel, "distance", None, "length", "beam")
_uf.twins(FRFloater, "distance", None, "line")                              # task 0840b
_uf.twins(FRShip, "distance", None, "length", "beam", "turn_radius")
_uf.twin(FRShip, "speed", "sea_speed", "knots")
_uf.twin(FRShip, "top_speed", "sea_speed", "knots")
_uf.twin(FRShipPoint, "speed", "sea_speed", "knots")
_uf.twins(FRLiftPoint, "distance", None, "length")
_uf.twins(FRLiftLoad, "distance", None, "clearance", "leg_length", "top_length")
_uf.twin(FRLiftLoad, "mass_t", "mass", "t")
_uf.twin(FRCraneGroup, "mass_t", "mass", "t")
_uf.twin(FRCraneSetup, "hook_block_t", "mass", "t")
_uf.twins(FRLifting, "distance", None, "path_clearance", "clearance_m", "clear_machine_m", "clear_structure_m",
          "zone_margin")
_uf.twin(FRSceneSettings, "sea_depth", "distance", as_="sea_depth_m", name="Water depth")
_uf.twins(FRSceneSettings, "distance", None, "sea_clarity", "water_level", "props_far")
_uf.twin(FRSceneSettings, "small_part_mm", "size", "mm")
_uf.twin(FRSceneSettings, "out_bleed_mm", "size", "mm", description="Width of the bleed strip (usually 3 mm, 1/8 in)")
_uf.twins(FRSceneSettings, "angle", "°", "light_rotation", "sun_elevation")
_uf.twins(FRSea, "distance", "m", "hs", "swell_hs", "swell2_hs")
_uf.twin(FRSea, "from_deg", "angle", "°")
_uf.twins(FRShipLook, "distance", "m", "length")
_uf.twin(FRWeb3D, "env_sun_height", "angle", "°")
_uf.twins(FRMakerOutdoor, "distance", None, "width", "depth", "radius", "flatten_height")
_uf.twins(FRMaker, "distance", None, "water_level", "water_depth", "water_width", "water_berm")   # task 0631c
_uf.twins(FRMaker, "distance", None, "site_level", "site_x", "site_y")   # task 0630b
_uf.twins(FRMaker, "distance", None, "road_width", "road_kerb_h", "road_walk", "road_height")   # task 0629c
_uf.twins(FRMaker, "distance", None, "junction_size", "junction_ring", "junction_corner", "junction_height")   # 0629d
_uf.twin(FRPlaceSettings, "by_distance", "distance")
_uf.twins(FRPattern, "distance", None, "dist", "dist2", "radius", "offset")
_uf.twin(FRPlaceSettings, "ground_height", "distance")
_uf.twin(FRAnimBlock, "speed_rpm", "turning", "rpm")
_uf.twin(FRAnimBlock, "speed_mms", "feed", "mm/s")        # a slide: mm/s in Metric, in/min in Imperial
_uf.twin(FRAnimBlock, "speed_mmin", "speed", "m/min")
_uf.twin(FRAnimBlock, "wx_drop_size", "size", "mm")
_uf.twin(FRAnimBlock, "vw_speed", "sea_speed", "knots")
_uf.twin(FRWeather, "drop_size", "size", "mm")
_uf.twin(FRWeather, "vessel_speed", "sea_speed", "knots")
_uf.twins(FRCnc, "feed", "mm/min", "rapid_x", "rapid_y", "rapid_z")
_uf.twins(FRCnc, "size", "mm", "x_travel_from", "x_travel_to", "y_travel_from", "y_travel_to", "z_travel_from",
          "z_travel_to")
_uf.twins(FRCnc, "acceleration", "mm/s²", "accel_x", "accel_y", "accel_z")
_uf.twins(FRVehicleAxle, "size", None, "up", "down")
_uf.twins(FRVehicleRig, "distance", None, "forward")
_uf.twins(FRToolpath, "turning", "rpm", "rough_rpm", "finish_rpm")
_uf.twins(FRToolpath, "feed", "mm/min", "rough_feed", "finish_feed")


CLASSES = (FRMaterialGroup, FRProjectMaterial, FRSchemeLook, FRScheme, FRRule, FRGroupAlias, FRTreeItem, FRFoundPart,
           FRObjectRef, FRCurvePoint, FRJoint, FRPoseJoint, FRPlace, FRPose, FRLeadRow, FRLeadStop, FRLeadMotion, FRDriveTake, FRDrive, FRSoilPart, FRSoilSettings, FRGroundLayer, FRGroundCut, FRCylinder, FRMechLink, FRMechanism, FRUid, FRVisSet,
           FRShot, FRPictureCard, FRCallout, FRTrail, FRCamPathPoint, FRAnimBlock,
           FRAnimation, FRQueueJob, FRReportLine, FRMillBit, FRMilling, FRWayCoverSection, FRWayCover, FRCncTool,
           FRCncPocket, FRCoolantNozzle, FRCoolant, FRCnc, FRClashRow, FRClash, FRToolpath, FRVesselStill, FRShipPoint, FRShip, FRShipThing, FRVessel, FRFloater, FRFloating, FRVesselThruster, FRVesselWork, FRWeb3D, FRSea, FRShipLook, FRWeather,
           FRCutTarget, FRCut, FRFlexClip, FRFlex, FRCableContact, FRCableRiderPart, FRCableRider, FRCable, FRSpoolFollower, FRSpool,
           FRTrackWheel, FRChainMake, FRTrack,
           FRHouse, FRPersonAction, FRPersonSettings, FRImportColour, FRImportSettings,
           FRLiftWrap,                      # task 0604a (before FRLiftLoad, which holds them)
           FRCraneWinch, FRCraneArea,       # task 0858b (before FRLiftCrane and FRCraneSetup, which hold them)
           FRLiftCrane, FRLiftPoint, FRLiftDensity, FRLiftLoad, FROwnGear,
           FRGroundRow, FRGroundLay,        # task 0870b
           FRMultiLiftCrane, FRMultiLiftHold, FRMultiLiftEvent, FRMultiLift, FRLifting,
           FRLoop,                          # task 0857f
           FRCraneAxis, FRCraneGroup, FRCraneRow, FRCraneChart, FRCraneTiltRow, FRCraneTiltTable, FRCraneProblem,
           FRCraneSetup,
           FRViewRender, FRPrint,                           # task 0871
            FRExplodedPart, FRExplodedView, FRInstructions,
            FRVehicleAxle, FRVehicleRig, FRTrackSet, FRTrackRide,                     # task 0847a
            FRPlatform,                                                               # task 0857e
            FRPlanLayer, FRPlan, FRMakerOutdoor, FRMaker,
           FRPatternCopy, FRPattern, FRPlaceSettings, FRSceneSettings)


_REGISTERED: list = []


def all_classes() -> list:
    """``CLASSES`` with the settings and groups other modules declare for the project (task 0880b, module_props.py)."""
    from . import module_props
    module_props.gather()
    return module_props.ordered(CLASSES)


def register():
    _REGISTERED[:] = all_classes()
    for c in _REGISTERED:
        bpy.utils.register_class(c)
    bpy.types.Scene.fresing = PointerProperty(type=FRSceneSettings)
    bpy.types.Object.fresing_person = PointerProperty(type=FRPersonSettings)     # task 0155
    bpy.types.Object.fresing_import = PointerProperty(type=FRImportSettings)     # task 0340
    bpy.types.Object.fresing_camera_name = StringProperty(                    # task 0767: the camera list's names
        name="Name", get=_camera_name_get, set=_camera_name_set,
        description="The camera's name. Double-click to rename it: saved scenes, animation steps and the render "
                    "queue keep using it under its new name")


def unregister():
    del bpy.types.Object.fresing_camera_name
    del bpy.types.Object.fresing_import
    del bpy.types.Object.fresing_person
    del bpy.types.Scene.fresing
    for c in reversed(_REGISTERED):
        bpy.utils.unregister_class(c)
