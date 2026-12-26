"""Task 0835e (review 0829c, C5): One part again keeps or names everything.

The findings' scripts as tests (``tasks/0829/c/motion/bodies_back.py`` and ``bodies_workpiece.py``): a body's own group
does not become the whole part's, faces painted on one copy come back, the window names what is lost before OK, and both
ways say when they take the built animation off. Model: ``test_split_bodies.py``'s invented supplier unit."""

import json

import pytest

bpy = pytest.importorskip("bpy")
from mathutils import Vector  # noqa: E402

import test_split_bodies as T  # noqa: E402
from fresing_render.blender import (animation, bodies, build, copy as copy_mod, decals, faces, joints, logic,  # noqa: E402
                                    machining, ops_bodies, screens)
from test_split_bodies import UNIT, addon, imported, named, splits, update  # noqa: E402,F401

NOTHING = "nothing of your work is lost"


def split(sc):
    assert bpy.ops.fresing.split_bodies("EXEC_DEFAULT", part=named(sc, UNIT).name) == {"FINISHED"}
    return splits(sc)


def join(sc):
    assert bpy.ops.fresing.one_part_again("EXEC_DEFAULT", part=splits(sc)[0].name) == {"FINISHED"}
    assert not splits(sc)


def window(sc):
    return ops_bodies._join_lines(bpy.context, splits(sc)[0])


def assign(sc, objs, group, colour="#FF0000"):
    logic.ensure_group(sc.fresing, group).color = colour
    sc.fresing.groups_index = next(i for i, g in enumerate(sc.fresing.groups) if g.name == group)
    for o in list(bpy.context.selected_objects):
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    assert bpy.ops.fresing.group_assign() == {"FINISHED"}


def look(ob):
    """{CAD face of the one part: the group it is drawn in} – of the part, or of a split sub-assembly's bodies."""
    out = {}
    for b in (bodies.body_parts(ob, logic.Tree(bpy.context.scene)) if bodies.is_split(ob) else [ob]):
        n = len(faces.face_starts(b.data)) - 1
        bf = bodies.body_faces(b.data) or range(n)
        now = {f: b.get(build.PROP_GROUP) for f in range(n)}
        for st, g in zip(faces.get_sets(b.data), faces.groups_on(b)):
            now.update({f: g for f in st["faces"]})
        out.update({bf[f]: g for f, g in now.items()})
    return out


def units(sc):
    return [named(sc, UNIT, k) for k in (0, 1)]


# ---- 1. the look --------------------------------------------------------------------------------------------------

def test_one_bodys_group_does_not_become_the_whole_parts():
    sc = imported()
    was = [look(u) for u in units(sc)]
    split(sc)
    assign(sc, [named(sc, "SENSOR") if any(o.get(build.PROP_NAME) == "SENSOR" for o in sc.objects)
                else named(sc, f"{UNIT} body 2")], "My red")
    lost = bodies.losses(sc, splits(sc)[0], False)
    assert lost == [f'Material group "My red" ({UNIT} body 2)'], lost
    join(sc)
    assert [look(u) for u in units(sc)] == was
    assert not any(u.get("fr_group_manual") for u in units(sc))


def test_every_body_in_one_group_puts_the_part_in_it():
    sc = imported()
    a = split(sc)[0]
    assign(sc, bodies.body_parts(a, logic.Tree(sc)), "My red")
    assert NOTHING in window(sc)[-1]
    join(sc)
    assert [u.get("fr_group_manual") for u in units(sc)] == ["My red", None]


def test_the_group_from_before_the_split_comes_back_through_a_save(tmp_path):
    sc = imported()
    assign(sc, [named(sc, UNIT)], "House blue", "#0000FF")
    split(sc)
    assign(sc, [named(sc, "ARM")], "My red")
    path = str(tmp_path / "x.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    T.updated(sc, T.A)                                   # and through a model update
    assert bodies.losses(sc, splits(sc)[0], False) == ['Material group "My red" (ARM)']
    join(sc)
    assert [u.get("fr_group_manual") for u in units(sc)] == ["House blue", None]


def test_back_to_the_rules_on_every_body_is_kept_too():
    sc = imported()
    assign(sc, [named(sc, UNIT)], "House blue", "#0000FF")
    a = split(sc)[0]
    for k in bodies.body_parts(a, logic.Tree(sc)):
        del k["fr_group_manual"]
    logic.apply_rules(sc)
    join(sc)
    assert named(sc, UNIT).get("fr_group_manual") is None


# ---- 2. painted faces ---------------------------------------------------------------------------------------------

def test_faces_painted_on_one_copy_come_back():
    sc = imported()
    u0, u1 = units(sc)
    f = T.cad_face_at(u1, T.COLUMN_SIDE, (1, 0, 0))
    faces.paint(u1, [f], "Painted by hand", only_this_copy=True)
    logic.apply_rules(sc)
    was = [look(u) for u in units(sc)]
    assert was[1][f] == "Painted by hand" != was[0][f]
    split(sc)
    assert NOTHING in window(sc)[-1]
    join(sc)
    assert [look(u) for u in units(sc)] == was
    assert not [t.text for t in sc.fresing.report_notes if t.text.startswith(bodies.ALSO_LOST)]


def test_paint_on_two_bodies_keeps_apart_what_differs_and_joins_what_is_the_same():
    """Both bodies' first sets are called "hand:1": red on one copy of the column, blue on every arm; one set painted
    over two bodies before the split is one set again."""
    sc = imported()
    u = named(sc, UNIT)
    both = [T.cad_face_at(u, T.COLUMN_SIDE, (1, 0, 0)), T.cad_face_at(u, T.ARM_TOP, (0, 0, 1))]
    faces.paint(u, both, "Both")
    split(sc)
    col2, arm = named(sc, "COLUMN", 1), named(sc, "ARM")
    n = len(faces.face_starts(col2.data)) - 1
    free = [f for f in range(n) if not any(f in st["faces"] for st in faces.get_sets(col2.data))]
    faces.paint(col2, free[:1], "Red here", only_this_copy=True)
    arm_free = [f for f in range(len(faces.face_starts(arm.data)) - 1)
                if not any(f in st["faces"] for st in faces.get_sets(arm.data))]
    faces.paint(arm, arm_free[:1], "Blue")
    logic.apply_rules(sc)
    was = [{f: g for f, g in look(a).items() if g in ("Both", "Red here", "Blue")} for a in splits(sc)]
    assert len(was[0]) == 3 and len(was[1]) == 4
    other = named(sc, "COLUMN").get(build.PROP_GROUP)      # the first copy shows its column's own look there
    red = bodies.body_faces(col2.data)[free[0]]
    join(sc)
    assert look(named(sc, UNIT))[red] == other
    now = [{f: g for f, g in look(u).items() if g in ("Both", "Red here", "Blue")} for u in units(sc)]
    assert now == was
    hand = [st for st in faces.get_sets(named(sc, UNIT).data) if st["kind"] == "hand"]
    assert sorted(len(st["faces"]) for st in hand) == [1, 1, 2]       # "Both" is one set again
    keys = [st["key"] for st in hand]
    assert len(set(keys)) == 3 and all(k.split(":")[1].isdigit() for k in keys)      # paintable on (``_new_key``)


def test_a_cad_colour_with_two_groups_keeps_both():
    """Two bodies with the same painted CAD colour, put in different groups: the last one won."""
    sc = imported()
    split(sc)
    sets = {}
    for name, group in (("COLUMN", "One"), ("ARM", "Two")):
        ob = named(sc, name)
        f = next(f for f in range(len(faces.face_starts(ob.data)) - 1)
                 if not any(f in st["faces"] for st in faces.get_sets(ob.data)))
        faces._write(ob.data, faces.get_sets(ob.data) + [{"key": "cad:#123456", "kind": "cad", "color": "#123456",
                                                          "look": "", "group": group, "faces": [f]}])
        for x in faces._users(ob.data):
            faces.link_slots(x)
        sets[group] = bodies.body_faces(ob.data)[f]
    logic.apply_rules(sc)
    join(sc)
    for u in units(sc):
        assert {g: look(u)[f] for g, f in sets.items()} == {"One": "One", "Two": "Two"}


@pytest.mark.parametrize("one_copy", [False, True])
def test_a_group_picked_for_a_cad_colour_comes_along_both_ways(one_copy):
    """The column and the arm are orange all over: as bodies that is their own colour, no painted face – the group
    picked for the orange faces was gone at the split."""
    sc = imported()
    u = named(sc, UNIT)
    logic.ensure_group(sc.fresing, "Picked")
    faces.set_group(u, "cad:#DD7100", "Picked", only_this_copy=one_copy)
    logic.apply_rules(sc)
    was = [look(u) for u in units(sc)]
    picked = [sum(g == "Picked" for g in w.values()) for w in was]
    assert picked == ([12, 0] if one_copy else [12, 12])
    split(sc)
    assert [sum(g == "Picked" for g in look(a).values()) for a in splits(sc)] == picked
    join(sc)
    assert [look(u) for u in units(sc)] == was
    assert not [st for st in faces.get_sets(named(sc, UNIT).data) if st["kind"] == "hand"]   # the colour's own row again


def test_a_colour_picked_on_one_body_leaves_a_body_of_that_colour_alone():
    """A painted face on BASE in the arm's orange, put in a group: the arm itself keeps its look."""
    sc = imported()
    split(sc)
    base = named(sc, "BASE")
    free = next(f for f in range(len(faces.face_starts(base.data)) - 1)
                if not any(f in st["faces"] for st in faces.get_sets(base.data)))
    faces._write(base.data, faces.get_sets(base.data) + [{"key": "cad:#DD7100", "kind": "cad", "color": "#DD7100",
                                                          "look": "", "group": "Picked", "faces": [free]}])
    for x in faces._users(base.data):
        faces.link_slots(x)
    logic.apply_rules(sc)
    face = bodies.body_faces(base.data)[free]
    join(sc)
    for u in units(sc):
        assert [f for f, g in look(u).items() if g == "Picked"] == [face]


# ---- 3. the window --------------------------------------------------------------------------------------------------

def test_the_window_names_everything_on_one_body():
    sc = imported()
    split(sc)
    col, arm, rod, base = (named(sc, n) for n in ("COLUMN", "ARM", "CYL ROD", "BASE"))
    motor = named(sc, f"{UNIT} body 1")
    machining.set_workpiece(sc, col)
    arm.location.z += 0.05
    logic.set_hidden(rod, True)
    screens.add(base, T.cad_face_at(base, (0.08, 0.03, 0.02), (0, 0, 1)), (0.08, 0.03, 0.02), (0, 0, 1))
    joints.create(sc, "SLIDE", [motor], Vector((0, 0, 0)), Vector((1, 0, 0)), name="Motor slide")
    cam = bpy.data.objects.new("Ride along", bpy.data.cameras.new("c"))
    sc.collection.objects.link(cam)
    cam.parent = arm
    hose = sc.fresing.flex.add()
    hose.name, hose.a_part, hose.a_uid = "Feed hose", motor, motor[build.PROP_UID]
    m = sc.fresing_measure.items.add()
    m.name = "Height"
    m.picks.add().part = col
    view = sc.fresing.exploded_views.add()
    view.name = "Open"
    view.parts.add().uid = base[build.PROP_UID]
    arm["fr_id"] = "abc"
    update()
    lost = bodies.losses(sc, splits(sc)[0], False)
    for want in ("Milling: the workpiece (COLUMN)", "Moved by hand: back to its place in the file (ARM)",
                 "Hidden alone: it shows again (CYL ROD)", f"Motor slide ({UNIT} body 1)", 'Camera "Ride along" (ARM)',
                 f'Hose "Feed hose" ({UNIT} body 1)', 'Measurement "Height" (COLUMN)', 'Exploded view "Open" (BASE)',
                 "Review notes about it (ARM)"):
        assert want in lost, (want, lost)
    assert any(t.startswith('Screen "') and t.endswith("(BASE)") for t in lost), lost
    assert len(lost) == 10, lost                         # and nothing twice
    text = " ".join(window(sc))
    assert all(t in text for t in lost) and "nothing" not in text.lower()


def test_nothing_is_lost_only_when_nothing_is():
    """A logo and a label come along (a plain split and back): the window says so and the comparison agrees."""
    sc = imported()
    T._set_up_work(sc)
    split(sc)
    arm = named(sc, "ARM", 1)
    f = T.cad_face_at(arm, T.ARM_TOP, (0, 0, 1))
    decals.add(arm, f, (0.20, 0.08, 0.244), (0, 0, 1), "TEXT", text="ONE", only_copy=True)
    logic.apply_rules(sc)
    assert bodies.losses(sc, splits(sc)[0], False) == [] and NOTHING in window(sc)[-1]
    before = bodies._work(sc, splits(sc))
    assert {w for w, _k, _n in before} == {"face", "logo", "label"}
    join(sc)
    assert bodies._not_back(before, bodies._work(sc, units(sc))) == []
    assert bodies.ALSO_LOST not in sc.fresing.last_message


def test_the_comparison_says_what_the_window_did_not(monkeypatch):
    sc = imported()
    T._set_up_work(sc)
    logic.apply_rules(sc)
    split(sc)
    monkeypatch.setattr(bodies, "_faces_to_part", lambda copies: None)
    monkeypatch.setattr(bodies, "_labels", lambda m: None)
    join(sc)
    assert "Not on the one part: painted faces of COLUMN" in sc.fresing.last_message
    assert 'the label "' in sc.fresing.last_message
    assert any(t.text.startswith(bodies.ALSO_LOST) for t in sc.fresing.report_notes)


def test_every_body_hidden_one_by_one_hides_the_part():
    sc = imported()
    a = split(sc)[0]
    for k in bodies.body_parts(a, logic.Tree(sc)):
        logic.set_hidden(k, True)
    assert bodies.losses(sc, a, False) == []
    join(sc)
    assert [logic.is_hidden(u) for u in units(sc)] == [True, False]


def test_every_saved_field_that_names_a_part_is_walked():
    """The walk is read from the property classes: a field that can name a part, wherever it sits, is found."""
    text = json.dumps(bodies._fields(bpy.types.Scene.bl_rna.properties["fresing"].fixed_type))
    for f in ("workpiece_uid", "a_part", "aim_uid", "rider_uids", "links", "wheels", "own_visibility", "copies"):
        assert f'"{f}"' in text, f


# ---- 4. the film ----------------------------------------------------------------------------------------------------

def _film(sc):
    joints.create(sc, "SLIDE", [named(sc, "FRAME")], Vector((0, 0, 0)), Vector((0, 1, 0)), name="S")
    an = sc.fresing.animations.add()
    an.name = "Film"
    b = an.blocks.add()
    b.kind, b.joint, b.value_to = "JOINT", "S", 0.1
    sc.fresing.animations_index = 0
    assert bpy.ops.fresing.anim_build() == {"FINISHED"} and animation.has_keys(sc)


def test_both_ways_say_that_the_film_comes_off():
    sc = imported()
    unit = named(sc, UNIT)
    assert bodies.FILM not in ops_bodies._split_lines(bpy.context, unit)
    _film(sc)
    assert bodies.FILM in ops_bodies._split_lines(bpy.context, unit)
    split(sc)
    assert not animation.has_keys(sc) and ops_bodies.TAKEN_OFF in sc.fresing.last_message
    assert bodies.FILM not in window(sc)
    assert bpy.ops.fresing.anim_build() == {"FINISHED"}
    assert bodies.FILM in window(sc)
    join(sc)
    assert not animation.has_keys(sc) and ops_bodies.TAKEN_OFF in sc.fresing.last_message
    assert len(sc.fresing.animations[0].blocks) == 1     # its steps stay


# ---- 5. a copied model (task 0881a, review 0865b finding 4) -----------------------------------------------------------

def two_models():
    """The supplier unit's model and its copy, with one split unit of each to work on."""
    sc = imported()
    split(sc)
    copy_mod.paste(sc, [build.model_roots(sc)[0]])
    update()
    a, b = build.model_roots(sc)
    return sc, a, b, [next(u for u in splits(sc) if build.model_root_of(u) == r) for r in (a, b)]


def body(sc, unit, name):
    return next(o for o in bodies.body_parts(unit, logic.Tree(sc)) if o.get(build.PROP_NAME) == name)


def _joint(sc, ob, k):
    joints.create(sc, "ROTATE", [ob], ob.matrix_world @ Vector((0.17, 0.08, 0.22)), Vector((0, 0, 1)),
                  name=f"Swing {k}")
    return f"Swing {k}"


def _group(sc, ob, k):
    assign(sc, [ob], f"My red {k}")
    return f'Material group "My red {k}"'


def _hidden(sc, ob, k):
    logic.set_hidden(ob, True)
    return "Hidden alone: it shows again"


def _pose(sc, ob, k):
    pose = sc.fresing.poses.add()
    pose.name = f"Folded {k}"
    pose.places.add().uid = ob[build.PROP_UID]
    return f'Pose "Folded {k}": its move of'


def _lines(sc, unit):
    return ops_bodies._join_lines(bpy.context, unit)[-1]


@pytest.mark.parametrize("pressed", [0, 1], ids=["pressed-on-original", "pressed-on-copy"])
@pytest.mark.parametrize("where", [(0,), (1,), (0, 1)], ids=["original", "copy", "both"])
@pytest.mark.parametrize("make", [_joint, _group, _hidden, _pose], ids=["joint", "group", "hidden", "pose"])
def test_what_is_lost_on_any_copy_is_named_with_its_model(make, where, pressed):
    sc, a, b, units_ = two_models()
    roots = (a, b)
    made = [(make(sc, body(sc, units_[k], "ARM"), k), roots[k].name) for k in where]
    update()
    line = _lines(sc, units_[pressed])
    assert line.startswith(ops_bodies.LOST) and NOTHING not in line, line
    for what, model in made:
        assert what in line and f"ARM in {model}" in line, (what, model, line)
    for k in {0, 1} - set(where):                       # and nothing of the model that loses nothing
        assert f"in {roots[k].name}," not in line and f"in {roots[k].name})" not in line, line
    assert bpy.ops.fresing.one_part_again("EXEC_DEFAULT", part=units_[pressed].name) == {"FINISHED"}
    assert not splits(sc)
    for what, model in made:
        assert what in sc.fresing.last_message and f"ARM in {model}" in sc.fresing.last_message


@pytest.mark.parametrize("where", [(0,), (1,), (0, 1)], ids=["original", "copy", "both"])
def test_paint_logos_and_labels_of_every_copy_come_back(where):
    sc, a, b, units_ = two_models()
    for k in where:
        arm = body(sc, units_[k], "ARM")
        f = T.cad_face_at(arm, T.ARM_TOP, (0, 0, 1))
        hit = (arm, f) if k == 0 else (body(sc, units_[k], "COLUMN"),
                                       T.cad_face_at(body(sc, units_[k], "COLUMN"), T.COLUMN_SIDE, (1, 0, 0)))
        faces.paint(hit[0], [hit[1]], f"Painted {k}", only_this_copy=True)     # (a face of its own: one shared mesh)
        decals.add(arm, f, (0.20, 0.08, 0.244), (0, 0, 1), "TEXT", text=f"LOGO {k}", only_copy=True)
        c = sc.fresing.callouts.add()
        c.part, c.text = body(sc, units_[k], "COLUMN"), f"Label {k}"
    logic.apply_rules(sc)
    update()
    for u in units_:
        assert NOTHING in _lines(sc, u)
    assert bpy.ops.fresing.one_part_again("EXEC_DEFAULT", part=units_[0].name) == {"FINISHED"}
    msg = sc.fresing.last_message
    assert ops_bodies.LOST not in msg and bodies.ALSO_LOST not in msg, msg
    for k in where:
        ones = [o for o in T.parts(sc) if o.get(build.PROP_NAME) == UNIT and build.model_root_of(o) == (a, b)[k]]
        assert any(f"Painted {k}" in look(o).values() for o in ones), k
        assert any(it.name and not it.lost for o in ones for it in o.fresing_decals), k
        assert next(c for c in sc.fresing.callouts if c.text == f"Label {k}").part in ones


@pytest.mark.parametrize("where", [0, 1], ids=["original", "copy"])
def test_split_names_what_a_copy_loses_before_and_after(where):
    sc = imported()
    copy_mod.paste(sc, [build.model_roots(sc)[0]])
    update()
    root = build.model_roots(sc)[where]
    first = next(o for o in T.parts(sc) if o.get(build.PROP_NAME) == UNIT and build.model_root_of(o) == root)
    machining.set_workpiece(sc, first)
    update()
    pressed = next(o for o in T.parts(sc) if o.get(build.PROP_NAME) == UNIT
                   and build.model_root_of(o) == build.model_roots(sc)[0])
    said = [t for t in ops_bodies._split_lines(bpy.context, pressed) if t.startswith(ops_bodies.NOT_CARRIED)]
    assert len(said) == 1 and "workpiece" in said[0] and said[0].endswith(f"– in {root.name}"), said
    assert bpy.ops.fresing.split_bodies("EXEC_DEFAULT", part=pressed.name) == {"FINISHED"}
    assert said[0] in sc.fresing.last_message
