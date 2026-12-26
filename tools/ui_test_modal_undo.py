"""Real-app test, task 0681: Ctrl+Z / Ctrl+Shift+Z while one of the app's other picks and modals runs (0668's list of
modals that let Ctrl+Z through; its E1: Ctrl+Z while Lifting > Place… placed a crane stopped Blender at once).

Since 0681 each of them ends itself first, then the undo runs (``hover.undo_asked``): a modal that changed the
project (a part picked, a decal or a crane moved, a path point clicked) gives its work one undo step and Ctrl+Z takes
it away; one that changed nothing lets Ctrl+Z undo what came before. One case per kind, 3 times each – what a case
does is in ``ui_undo_cases.py``: the cylinder's Pick in the view (a click) and Pins again (a first pin clicked), Add
decal and Move with the mouse, Draw path of a person (a point clicked), Shape the route of a hose, Edit in the view of a
camera path, Add lift point (a point clicked), Lifting > Place… (a crane read in, following the mouse), Move…, Hook
here and Set down here; task 0722: Add cylinder (a first pin clicked), Add person, a person's Pick point,
a tool's "which part is this tool?" and the double arm's hinge, in projects that keep their gear canvas.
``PICKUNDO_ONLY=place`` (keys below) runs only some.

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1800x1200x24" blender --app-template fresing_render --enable-event-simulate \\
        --python tools/ui_test_modal_undo.py
ui_test_modal_undo.log goes to $UITEST_OUT (default ~/fresing_ui_test_modal_undo).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "modalundo",
    "checks": 213,
    "run": "app",
    "about": ("Real app: Ctrl+Z / Ctrl+Shift+Z while a cylinder, decal, person, tool, double-arm, hose, camera path or "
              "lifting pick runs "
              "(Lifting > Place… with its crane in): it ends first, its work is one undo step, no crash "
              "(0668's modals, E1; ui_test_modal_undo.py)"),
}

import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ui_undo_cases as U  # noqa: E402

OUT = U.setup("modal_undo")
os.environ.setdefault("FRESING_LIFTING_UNDERSTOOD", "1")          # no first-use dialog of the lifting plan


def sc():
    return bpy.context.scene


# ----------------------------------------------------------------------------- what each case works on

def _cyl_prep():
    s = sc().fresing
    s.cylinders_index = 0 if len(s.cylinders) else -1
    s.cyl_pick_barrel.clear()                                     # each round's click adds its part again


def _decal_items():
    out = []
    for ob in sc().objects:
        if ob.type == "MESH" and ob.data is not None:
            out += [it for it in ob.data.fresing_decals] + [it for it in ob.fresing_decals]
    return out


def _decal_part():
    """The part the first decal is on (the mouse goes over it, so Move with the mouse moves the decal)."""
    items = _decal_items()
    if not items:
        return []
    key = items[0].key
    return [ob for ob in sc().objects if ob.type == "MESH" and ob.data is not None
            and any(it.key == key for it in list(ob.data.fresing_decals) + list(ob.fresing_decals))][:1]


def _decal_where():
    items = _decal_items()
    return (tuple(round(x, 5) for x in items[0].anchor), round(items[0].angle, 5)) if items else None


def _decal_add_prep():
    d = sc().fresing_decal
    d.kind, d.text = "TEXT", "FR 0681"


def _person():
    people = U.mod("blender.people")
    found = people.people(sc())
    return found[0] if found else None


def _person_prep():
    ob = _person()
    if ob is not None:
        for o in bpy.context.view_layer.objects.selected:
            o.select_set(False)
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob


def _person_path():
    ob = _person()
    return len(U.mod("blender.people").path_points(ob)) if ob is not None else None


def _hose_prep():
    s = sc().fresing
    s.flex_index = next((i for i, it in enumerate(s.flex) if it.kind == "HOSE"), -1)


def _path_prep():
    s = sc().fresing
    for ai, a in enumerate(s.animations):
        for bi, b in enumerate(a.blocks):
            if b.kind == "CAMERA" and b.camera_mode == "PATH" and len(b.path_points) >= 2:
                s.animations_index, a.blocks_index = ai, bi
                return


def _lifting():
    return U.mod("blender.lifting")


def _load_prep():
    L = _lifting().plan(sc())
    L.load_index = 0 if len(L.loads) else -1
    L.crane_index = 0 if len(L.cranes) else -1


def _load_parts():
    ld = _lifting().active_load(sc())
    return list(_lifting().load_parts(ld)) if ld is not None else []


def _lift_points():
    ld = _lifting().active_load(sc())
    return len(ld.points) if ld is not None else None


def _crane_place():
    c = _lifting().active_crane(sc())
    return tuple(round(x, 4) for x in _lifting().location_of(c)) if c is not None else None


def _crane_count():
    return len(_lifting().plan(sc()).cranes)


def _place_prep():
    _load_prep()
    STATE_PLACE["cranes"] = _crane_count()
    lib = U.mod("core.lifting_library")
    with U.override():
        bpy.ops.fresing.lifting_pick("EXEC_DEFAULT", True, path=os.path.join(lib.BUILTIN_DIR, "AT-40"))


STATE_PLACE = {}


# Task 0722: the lifting project keeps its Lifting-gear canvas. 0681 took it out here: its load had gone, so it never
# matched a text and ``gear_nodes._after_undo`` stepped on up to 6 steps at one Ctrl+Z; since 0722 such a canvas is
# not "half done", and every lifting case below proves one Ctrl+Z = one step with the canvas in the project.


# ---- task 0722: the four picks 0681 never clicked

def _tool_row():
    rows = U.mod("blender.tools").settings(sc()).tools
    return rows[0] if len(rows) else None


def _tool_prep():
    """Each round starts with the row's part cleared, so its click is a change again (round 1 set the same part)."""
    row = _tool_row()
    if row is not None:
        row.obj = None


def _tool_kw():
    row = _tool_row()
    return {"number": row.number if row is not None else 1}


def _tool_work():
    row = _tool_row()
    return (row.obj.name if row is not None and row.obj is not None else "", row.name if row is not None else "")


def _pockets():
    return len(U.mod("blender.gcode").settings(sc()).pockets)


def _people_count():
    return len(U.mod("blender.people").people(sc()))


def _step_point():
    ob = _person()
    if ob is None or not len(ob.fresing_person.actions):
        return None
    ps = ob.fresing_person
    a = ps.actions[ps.actions_index]
    return (a.target_kind, tuple(round(x, 4) for x in a.target_point), bool(a.target_set))


def _pick_point_prep():
    """The person selected and the step's point cleared, so each round's click is a change again."""
    _person_prep()
    ob = _person()
    if ob is not None and len(ob.fresing_person.actions):
        ps = ob.fresing_person
        a = ps.actions[ps.actions_index]
        a.target_set, a.target_point = False, (0.0, 0.0, 0.0)


CYL = {}


def _cyl_add_prep():
    """Add cylinder needs a barrel and a rod in no cylinder: the project's first cylinder is taken out once (its own
    undo step, before the case's change) and its parts are picked again each round."""
    s = sc().fresing
    if not CYL and len(s.cylinders):
        c = s.cylinders[0]
        CYL["barrel"] = [r.obj.name for r in c.barrel if r.obj is not None]
        CYL["rod"] = [r.obj.name for r in c.rod if r.obj is not None]
        s.cylinders_index = 0
        with U.override():
            bpy.ops.fresing.cylinder_remove("EXEC_DEFAULT", True)
    for coll, names in ((s.cyl_pick_barrel, CYL.get("barrel", ())), (s.cyl_pick_rod, CYL.get("rod", ()))):
        coll.clear()
        for n in names:
            ob = bpy.data.objects.get(n)
            if ob is not None:
                coll.add().obj = ob


def _cyl_parts():
    return [bpy.data.objects.get(n) for n in CYL.get("barrel", ())]


def _cyl_count():
    return len(sc().fresing.cylinders)


def _place_ready():
    """The crane's model is in and follows the mouse (Place…'s second phase)."""
    return _crane_count() > STATE_PLACE.get("cranes", 0)


LIFT = {}

CASES = (   # (key, project, steps, how the project is opened)
    ("cylpick", "cylinder", lambda: U.pick_case(
        "Cylinder: pick in the view", "fresing.cylinder_pick_view", {"role": "BARREL"}, prep=_cyl_prep,
        during="click", work=lambda: len(sc().fresing.cyl_pick_barrel)), {"prep": _cyl_prep}),
    ("cylpins", "cylinder", lambda: U.pick_case(
        "Cylinder: pins again", "fresing.cylinder_pins", prep=_cyl_prep, during="click"), {}),
    ("cyladd", "cylinder", lambda: U.pick_case(
        "Cylinder: Add (a first pin clicked)", "fresing.cylinder_add", prep=_cyl_add_prep, during="click",
        work=_cyl_count, aim_at=_cyl_parts), {}),
    ("decaladd", "decals", lambda: U.pick_case(
        "Add decal", "fresing.decal_add", prep=_decal_add_prep), {}),
    ("decalmove", "decals", lambda: U.pick_case(
        "Decal: move with the mouse", "fresing.decal_move", lambda: {"key": _decal_items()[0].key},
        during="move", work=_decal_where, aim_at=_decal_part), {}),
    ("pathdraw", "people", lambda: U.pick_case(
        "Person: draw path", "fresing.person_path_draw", prep=_person_prep, during="click", work=_person_path), {}),
    ("personadd", "people", lambda: U.pick_case(
        "Person: add (the floor clicked)", "fresing.person_add", during="click", work=_people_count), {}),
    ("pickpoint", "people", lambda: U.pick_case(
        "Person: pick point", "fresing.person_pick_point", prep=_pick_point_prep, during="click", work=_step_point,
        aim_at=lambda: [ob for ob in sc().objects if ob.type == "MESH" and ob.get("fr_name")][:1]), {}),
    ("toolpart", "tools", lambda: U.pick_case(
        "Tool: which part is this tool? (a part clicked)", "fresing.cnc_tool_part_click", _tool_kw, prep=_tool_prep,
        during="click", work=_tool_work), {}),
    ("armhinge", "doublearm", lambda: U.pick_case(
        "Double arm: click the hinge", "fresing.cnc_arm_hinge", during="click", work=_pockets), {}),
    ("route", "flex_avoid", lambda: U.pick_case(
        "Hose: shape the route", "fresing.flex_route", prep=_hose_prep), {}),
    ("pathedit", "basics", lambda: U.pick_case(
        "Camera path: edit in the view", "fresing.path_edit", prep=_path_prep), {}),
    ("liftpoint", "lifting", lambda: U.pick_case(
        "Add lift point", "fresing.lifting_point_add", prep=_load_prep, during="click", work=_lift_points,
        aim_at=_load_parts), LIFT),
    ("place", "lifting", lambda: U.pick_case(
        "Lifting: Place… a crane", "fresing.lifting_place", prep=_place_prep, during="move", work=_crane_count,
        ready=_place_ready), LIFT),
    ("move", "lifting", lambda: U.pick_case(
        "Lifting: Move… the crane", "fresing.lifting_move", prep=_load_prep, during="move", work=_crane_place), LIFT),
    ("hook", "lifting", lambda: U.pick_case(
        "Lifting: hook here", "fresing.lifting_hook_here", prep=_load_prep), LIFT),
    ("setdown", "lifting", lambda: U.pick_case(
        "Lifting: set down here", "fresing.lifting_set_down_point", prep=_load_prep), LIFT),
)

U.run(("cylinder", "decals", "people", "tools", "doublearm", "flex_avoid", "basics", "lifting"), CASES, OUT)
