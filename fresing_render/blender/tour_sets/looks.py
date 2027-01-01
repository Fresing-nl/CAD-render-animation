"""Test tour set "looks": Materials – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

from ..tour import Build, LOOK, _camera, _check, _shot, _studio, stop, tour_set


@tour_set("looks", "Materials", "test_crane_a.step", added="0.2.47", changed="0.2.755", order=20)
def build_materials(b: Build):
    from .. import logic
    sc, s = b.scene, b.s
    _studio(b)
    picks = (("Welded frames", "paint_gloss", "RAL 1003", 0.6), ("Colour #333333", "cast_iron_painted", "", 0.6),
             ("Shafts", "steel_ground", "", 0.0), ("Hydraulic", "aluminium_anodized_black", "", 0.0),
             ("Chrome rods", "chrome_rod", "", 0.0),
             ("Casters", "rubber_black", "", 0.0), ("Covers", "aluminium_anodized_color", "#2E6DB4", 0.0),
             ("Fasteners", "zinc_flake", "", 0.0))
    for g in s.groups:
        for start, mat, col, wear in picks:
            if g.name.startswith(start):
                g.material = mat
                if col:
                    g.color = col
                g.wear = wear
    logic.refresh_group_materials(sc)
    # task 0233: the camera on the worn parts (their sharp edges and corners show Wear only close up)
    from .. import build
    import numpy as np
    worn = [ob for g in s.groups if g.wear > 0.5 for ob in logic.parts_in_group(sc, g.name)]
    mn, mx = build.world_bounds(worn)
    pts = np.array([(x, y, z) for x in (mn[0], mx[0]) for y in (mn[1], mx[1]) for z in (mn[2], mx[2])])
    _camera(b, "ISO", "Tour view", lens=60.0, points=pts)
    _shot(b, "@materials")
    # task 0273: this project's materials – four on the short list (3 Looks, above Material)
    from ...core import material_files
    from .. import material_picker
    for key in PICKER_LIST:
        material_picker.add_to_project(sc, material_files.builtin(key))
    s.groups_index = next((i for i, g in enumerate(s.groups) if g.name.startswith("Welded frames")), 0)
    _shot(b, "@material_picker")
    # task 0314: the blue covers adjusted – duller, dusty, a clear coat
    cov = next(g for g in s.groups if g.name.startswith("Covers"))
    for k, v in ADJUST.items():
        setattr(cov, "adj_" + k, v)
    s.round_edges = True                          # task 0855b: as in a new project


ADJUST = {"shine": -0.5, "dirt": 0.6, "coat": 0.8}


def _set_up_adjust(scene):
    s = scene.fresing
    s.groups_index = next((i for i, g in enumerate(s.groups) if g.name.startswith("Covers")), s.groups_index)


def _group_parts_row(scene) -> int:
    return next(i for i, g in enumerate(scene.fresing.groups) if g.name.startswith("Welded frames"))


def _set_up_group_parts(scene):
    """Task 0476b: a click on the Welded frames group (the click's own path, also where nothing is drawn)."""
    from .. import part_rows
    s = scene.fresing
    i = _group_parts_row(scene)
    s["groups_index"] = i                         # (the row, without a second show)
    part_rows.show_row(scene, "groups", s, i)


def _check_group_parts(scene):
    """The group's parts are shown, in Edges only (the paint stays its own colour), the label counts them."""
    from .. import logic, part_show
    from ...core import part_show as P
    g = scene.fresing.groups[_group_parts_row(scene)]
    want = sorted(o.name for o in logic.parts_in_group(scene, g.name))
    a = part_show.active()
    _check(a["kind"] == "groups", f"no group is shown ({a['kind']!r})")
    _check(sorted(a["main"]) == want, f"{len(a['main'])} parts shown, the group has {len(want)}")
    _check(a["look"] == part_show.look_for("groups"), f"drawn as {a['look']}")
    _check(part_show.look_for("groups") != P.EDGES or not part_show._S["plan"].tint, "Edges only draws a tint")
    return f"{g.name}: {len(want)} parts shown, {a['look']}"


def _check_adjust(scene):
    """Task 0314: the Covers group's material has the node "FR adjust" with the stop's values; the picker draws its
    Adjust box for it."""
    import bpy

    from .. import look_adjust, materials, ui_material_picker, ui_settings
    g = next(g for g in scene.fresing.groups if g.name.startswith("Covers"))
    mat = materials.group_material(g)
    n = look_adjust.node_of(mat)
    _check(n is not None, "the Covers' material has no FR adjust node")
    for k, v in ADJUST.items():
        got = n.inputs[look_adjust.label(k)].default_value
        _check(abs(got - v) < 1e-4, f"{look_adjust.label(k)} is {got:.2f}, not {v}")
    ui_material_picker.draw_adjust(ui_settings._Any(), bpy.context, g,
                                   ui_material_picker.MP.find(scene, ui_material_picker.MP.group_key(g)))
    return ", ".join(f"{look_adjust.label(k)} {v:+.1f}" for k, v in ADJUST.items())


PICKER_LIST = ("builtin:chrome", "preset:paint_5010", "builtin:knurl_diamond", "builtin:rubber_black")


def _check_picker(scene):
    """Task 0273: the short list and the Materials window's list (its draw, with a stand-in layout)."""
    import bpy

    from ...core import material_files
    from .. import material_picker, ui_material_picker, ui_settings
    listed = [e for e, on, _u in material_picker.short_list(scene) if on]
    _check([e.key for e in listed] == list(PICKER_LIST), f"this project's list is {[e.key for e in listed]}")
    _check(all(e.picture for e in listed), "a material on the list has no picture")
    every = ui_material_picker.visible(bpy.context)
    _check(len(every) >= len(material_files.builtin_keys()), f"the window lists {len(every)} materials")
    ui_material_picker.draw_window(ui_settings._Any(), bpy.context)
    return f"{len(listed)} on this project's list, {len(every)} materials in the window"


def _check_materials(scene):
    s = scene.fresing
    worn = [g for g in s.groups if g.wear > 0.5]
    _check(worn, "no group has Wear")
    mats = {g.material for g in s.groups}
    _check(len(mats) >= 4, f"only {len(mats)} different materials")
    return f"{len(mats)} materials, Wear {worn[0].wear:.1f} on '{worn[0].name}'"


stop("materials", LOOK, "looks", "Ready-made materials and Wear",
     "The crane in eight ready-made materials: yellow gloss paint on boom and pedestal, painted cast iron on base "
     "and trolley (both with Wear: in a rendered picture their sharp edges look worn and corners a little dirty), "
     "ground steel pins, a black anodised cylinder barrel with a chrome rod, rubber wheels, blue anodised cover, "
     "zinc flake bolts. The camera is close on the worn base and trolley, where Wear shows.",
     where="3 Looks: the material groups, More materials…, Wear", check=_check_materials, since="0.2.47", changed="0.2.199",
     order=10)

stop("material_picker", LOOK, "looks", "Material picker, project list",
     "3 Looks, pick a group: above Material, 'This project's materials' shows four small pictures – chrome, blue "
     "paint RAL 5010, a diamond knurl, black rubber – and after them one more for each material a group uses that is "
     "not on the list (marked in use); a click on one gives the group that material. More materials… "
     "opens the Assets window on its tab Materials: a picture of every material, filters Source / Material / Colour / "
     "Look on the left, the picked one large on the right with Use for <group>, Add to this project and Save as my "
     "material….",
     where="3 Looks > a group > This project's materials, More materials…", check=_check_picker, since="0.2.241",
     changed="0.2.425", order=20)

stop("look_adjust", LOOK, "looks", "Adjust a look",
     "The blue anodised covers look duller and dusty, with a clear coat on top (Shine −0.5, Dirt 0.6, Clear coat "
     "0.8; render to see it). 3 Looks > Covers > More materials…: under 'Use for Covers' the box Adjust shows Shine, "
     "Metal ↔ paint, Wear and edges, Dirt, Relief and Clear coat with these values, and Reset; the picture on the right "
     "is made again a moment after a slider moves.",
     where="3 Looks > a group > More materials… > Adjust", check=_check_adjust, setup=_set_up_adjust,
     shot="Material picker, project list", since="0.2.245", order=30)

stop("group_parts", LOOK, "looks", "A paint group shows its parts",
     "3 Looks, a click on the group Welded frames (the yellow boom and pedestal): both parts get a thin green line "
     "along their sharp edges with a dark rim, fainter where a part is in front; no tint, so the yellow stays exactly "
     "its own colour. At the top of the view the label 'Welded frames … · 2 parts'. A click on another group shows "
     "that one instead; Esc clears it. 2 Structure still selects a clicked part (Blender's orange outline).",
     where="3 Looks > a group (Settings > Colours > Show a row's parts: Paint & look groups)",
     check=_check_group_parts, setup=_set_up_group_parts, shot="Ready-made materials and Wear", since="0.2.416",
     order=40)


def _check_true_colours(scene):
    """Task 0855a: a new project's colours – and the tick there and back."""
    from ...core import view_colours as V
    s, vs = scene.fresing, scene.view_settings
    _check(s.true_colours, "this new project did not start with the new colours")
    seen = []
    for on in (False, True):
        s.true_colours = on
        seen.append(vs.view_transform)
    _check(seen == [V.AGX[0], V.NEUTRAL[0]], f"the tick shows {seen}")
    return f"pictures go through {seen[1]}"


stop("true_colours", LOOK, "looks", "Paint in its own colour",
     "5 Scene & Render > Light, under Exposure: 'Use the new colours' is ticked, as in every new project. Render image: "
     "the yellow of boom and pedestal is a strong traffic yellow, the covers a full blue. Untick it: the colours of "
     "before, paler, as an older project keeps them. Tick it again.",
     where="5 Scene & Render > Light > Use the new colours", check=_check_true_colours, since="0.2.730",
     shot="Ready-made materials and Wear", order=45)


LOOK_WORDS = "frame RAL 5010, cylinders chrome"


def _set_up_look_words(scene):
    """Task 0785: the words typed in the line of 3 Looks; the list shows, nothing changes until Apply."""
    import bpy
    wm = bpy.context.window_manager
    wm.fresing_look_words = LOOK_WORDS


def _check_look_words(scene):
    from .. import ops_looks_words as W
    W.preview(scene, LOOK_WORDS)
    lines = W.STATE.get("lines") or []
    _check(len(lines) == 2, f"{len(lines)} lines for the words, 2 expected: {W.STATE.get('problems')}")
    return f"{len(lines)} looks listed"


stop("look_words", LOOK, "looks", "Describe the looks",
     "3 Looks, the line 'Describe the looks' holds 'frame RAL 5010, cylinders chrome'. Below it a list: 'frame – 2 "
     "parts – RAL 5010 Gentian blue' (boom and pedestal) and 'cylinders – 2 parts – Chrome', then the button Apply these "
     "looks. Press it: boom and pedestal turn blue, the cylinder chrome; Ctrl+Z takes it back.",
     where="3 Looks > Describe the looks", check=_check_look_words, setup=_set_up_look_words,
     shot="Ready-made materials and Wear", since="0.2.614", order=50)


def _check_round_edges(scene):
    """Task 0855b: Final puts the rounded edges into the looks, Draft and the end of a picture take them out."""
    import bpy

    from .. import round_edges
    _check(scene.fresing.round_edges, "Rounded edges is off")
    try:
        n = round_edges.for_quality(scene, "final")
        _check(n >= 5, f"only {n} looks got rounded edges in Final")
        _check(round_edges.for_quality(scene, "draft") == 0, "Draft has rounded edges")
    finally:
        round_edges.off()
    _check(not any(round_edges.MARK in m for m in bpy.data.materials), "a look kept the picture's nodes")
    return f"{n} looks with rounded edges in Final, none in Draft"


stop("round_edges", LOOK, "looks", "Edges that catch the light",
     "5 Scene & Render > Image size & render: under Quality the tick Rounded edges is on. Render the picture in Final: "
     "a thin line of light runs along the sharp edges of the yellow boom, the base and the blue cover. Take the tick "
     "off and render again: the edges are knife sharp, as before. The view itself does not change.",
     where="5 Scene & Render > Image size & render > Rounded edges", check=_check_round_edges,
     shot="Ready-made materials and Wear", since="0.2.755", order=60)
