"""Test tour set "flex_drawn": Hoses drawn by clicking – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

import math

from ..tour import (  # noqa: F401
    ALL, Build, MOTION, _animation, _camera, _check, _joint_step, _look, _ob, _points_of, _shot, _update, name_models,
    stop, tour_set)

DRAWN_ANIM = "Drawn hose, chain and cable"

DRAWN_CHAINS_AT = (0.0, -1.5, 0.9)              # the gantry beside the hoses model (m; task 0261: the arm x 3; task

                                                # 0262: the router x 2.5, its stand on the hoses model's floor)
DRAWN_PATHS_AT = (0.0, 2.5, 0.0)                # the cable model on the other side (task 0263: its base 1.9 m wide)

DRAWN_HOSE, DRAWN_CHAIN, DRAWN_CABLE = "Hose 1", "Drag chain 1", "Drawn rope"

#: task 0243: drawn hoses on the base's top behind the arm, past the rail's end (free of the CAD hoses and cable there), one
#: per kind, in three rows of two: each an arch between two ends 300 mm apart along X, looking up
KIND_ROW = ("HYDRAULIC", "BRAIDED", "PNEUMATIC", "SLEEVE", "MACHINE", "POWER")

KIND_ROW_X, KIND_ROW_Y, KIND_ROW_SPAN = (1.80, 2.20), (1.08, 1.17, 1.26), 0.30          # m, along the base (model coordinates)

DRAWN_CHAIN_TYPE = "CLOSED"


def _drawn_click(scene, root, origin, direction, want: str, hide=()):
    """A click as Draw hose / Draw drag chain / Draw cable route take it: a ray (in the model's own coordinates, so
    a moved model is clicked where it is now) cast as the picker casts it, with the CAD parts in ``hide`` hidden
    meanwhile (the picker hides the part it replaces: it lies on the fittings). Returns the spot."""
    import bpy
    from mathutils import Vector

    from .. import build, drawn, hover, logic
    for ob in hide:
        logic.set_visible_flags(ob, True)
    _update()
    try:
        m = root.matrix_world
        o, d = m @ Vector(origin), (m.to_3x3() @ Vector(direction)).normalized()
        ob, index, loc, normal = hover.cast(scene, bpy.context.evaluated_depsgraph_get(), o, d)
        _check(index >= 0 and ob.get(build.PROP_NAME) == want,
               f"the click meant for '{want}' hits '{ob.get(build.PROP_NAME) if ob is not None else 'nothing'}'")
        sp = drawn.spot(ob, index, loc, normal)
        return sp
    finally:
        for ob in hide:
            if not ob.get(build.PROP_EXCLUDED):
                logic.set_visible_flags(ob, False)
        _update()


def drawn_hose_setup(scene, root) -> str:
    """On the hoses model (tools/make_test_flex.py, at ``root``): the CAD hose HYDRAULIC HOSE ARM leaves the list, and
    a hose is drawn in its place – end A on FITTING VALVE C, two clips on the base's top, end B on FITTING ARM –,
    replacing it. The luff gets its limits first (the length then fits the whole travel). Returns the item's name."""
    import math

    from .. import flex, joints
    i = next((k for k, it in enumerate(scene.fresing.flex) if it.name == "HYDRAULIC HOSE ARM"), -1)
    if i >= 0:
        flex.remove(scene, i)
    luff = joints.find(scene, "Luff")
    luff.rot_min, luff.rot_max, luff.use_limits = math.radians(-20.0), math.radians(20.0), True
    cad = _ob(scene, "HYDRAULIC HOSE ARM")
    spots = [_drawn_click(scene, root, (1.292, -0.209, 1.0), (0, 0, -1), "FITTING VALVE C", (cad,)),
             _drawn_click(scene, root, (1.8, -0.36, 2.5), (0, 0, -1), "BASE", (cad,)),
             _drawn_click(scene, root, (2.55, -0.36, 2.5), (0, 0, -1), "BASE", (cad,)),
             _drawn_click(scene, root, (3.002, -0.9, 1.8), (0, 1, 0), "FITTING ARM", (cad,))]
    item, notes = flex.draw_hose(scene, spots, replace=cad)
    _check(not notes, "; ".join(notes))
    return item.name


def drawn_chain_setup(scene, root) -> str:
    """On the gantry (test_flex_chains_a.step, at ``root``, its joints made by ``flex.set_up_test_chains``): the CAD
    chain X leaves the list and a drag chain is drawn between its two brackets, replacing the CAD links."""
    from .. import build, flex
    i = next((k for k, it in enumerate(scene.fresing.flex) if it.name == "CHAIN X.ASM"), -1)
    if i >= 0:
        flex.remove(scene, i)
    home = _ob(scene, "CHAIN X.ASM")
    links = [o for o in build.iter_parts(scene) if build.logical_parent(o) == home]
    a = _drawn_click(scene, root, (-0.07, -1.0, 0.661), (0, 1, 0), "CHAIN BRACKET X FIXED", links)
    b = _drawn_click(scene, root, (-0.01, -1.0, 0.83), (0, 1, 0), "CHAIN BRACKET X MOVING", links)
    item, notes = flex.draw_chain(scene, a, b, replace=links[0])
    _check(not notes, "; ".join(notes))
    return item.name


def drawn_cable_setup(scene, root) -> str:
    """On the cable model (test_paths_a.step, at ``root``): the joint "A-frame luff" and a cable route drawn by
    clicking – the wire on the winch drum (task 0263; "Drum turn" turns the drum with it), SHEAVE 1, SHEAVE 2, the
    CHUTE, a free end –, replacing the CAD rope."""
    from mathutils import Vector

    from .. import joints, paths
    rope = _ob(scene, "WIRE ROPE")
    m = root.matrix_world
    # task 0263: the winch holds wire – the drum and the wire on it turn together; the route starts on the wire
    joints.create(scene, "ROTATE", [_ob(scene, "WINCH DRUM"), _ob(scene, "WIRE ON DRUM")], m @ Vector((1.125, 0.0, 0.6)),
                  (m.to_3x3() @ Vector((0.0, 1.0, 0.0))).normalized(), name="Drum turn")
    start = _drawn_click(scene, root, (0.0, 0.0, 0.6), (1, 0, 0), "WIRE ON DRUM", (rope,))
    wheels = []                 # (task 0263: A-frame and base x 2.5 – above SHEAVE 1, below SHEAVE 2, above the chute)
    for name, o, d in (("SHEAVE 1", (4.776, 0.0, 6.0), (0, 0, -1)), ("SHEAVE 2", (3.75, 0.0, 1.0), (0, 0, 1)),
                       ("CHUTE", (6.75, 0.0, 2.5), (0, 0, -1))):
        sp = _drawn_click(scene, root, o, d, name, (rope,))
        wheels.append((sp["part"], sp["hit"], False))
    item, _notes = paths.draw_cable(scene, start, wheels, None, name=DRAWN_CABLE, diameter=0.024, replace=rope)
    luff = joints.create(scene, "ROTATE", [_ob(scene, "A-FRAME.ASM")], m @ Vector((3.75, 0.0, 1.825)),
                         (m.to_3x3() @ Vector((0.0, 1.0, 0.0))).normalized(), name="A-frame luff")
    luff.rot_min, luff.rot_max, luff.use_limits = -0.26, 0.26, True
    return item.name


def kind_row_setup(scene, root) -> list:
    """Task 0243, on the hoses model (at ``root``): a hose of each kind of ``KIND_ROW`` drawn on the base's top, in
    three rows of two arches, each with its kind's first colour and the standard size nearest 20 mm. Returns the items' names."""
    from ...core import flex_kinds
    from .. import flex
    names = []
    for k, kid in enumerate(KIND_ROW):
        x, y = KIND_ROW_X[k % 2], KIND_ROW_Y[k // 2]
        done = [flex.find(scene, n).part for n in names]        # (an arch drawn already may be over the spot)
        a = _drawn_click(scene, root, (x, y, 1.0), (0, 0, -1), "BASE", done)
        b = _drawn_click(scene, root, (x + KIND_ROW_SPAN, y, 1.0), (0, 0, -1), "BASE", done)
        item, notes = flex.draw_hose(scene, [a, b], soft=flex_kinds.get(kid).family == "cable",
                                     name=flex_kinds.get(kid).label)
        _check(not notes, "; ".join(notes))
        item.hose_kind = kid
        item.sag = 0.0                          # (the soft cables too: an arch each, not hanging into the base)
        names.append(item.name)
    return names


def drawn_motion(a, cable_joint: str) -> None:
    """The steps of the drawn stops: the arm luffs, X travels, the A-frame luffs while the drawn rope runs."""
    _joint_step(a, "Luff", 0.0, 2.0, math.radians(16.0), label="Arm up 16°")
    _joint_step(a, "Luff", 2.0, 2.0, math.radians(-10.0), label="Arm down to -10°")
    _joint_step(a, "X", 0.0, 2.0, 0.14, slide=True, label="X out 140 mm")
    _joint_step(a, "X", 2.0, 2.0, -0.14, slide=True, label="X back 280 mm")
    _joint_step(a, "A-frame luff", 0.5, 1.5, math.radians(10.0), label="A-frame forward")
    _joint_step(a, "A-frame luff", 2.5, 1.5, 0.0, label="A-frame back")
    blk = a.blocks.add()
    blk.kind, blk.joint, blk.start, blk.duration, blk.easing = "MOTOR", cable_joint, 0.0, 4.0, "LINEAR"
    blk.speed_mmin = 10.0


@tour_set("flex_drawn", "Hoses drawn by clicking", "test_flex_hoses_a.step",
          "test_flex_chains_a.step", "test_paths_a.step", added="0.2.180", changed="0.2.604", order=190)
def build_flex_drawn(b: Build):
    from mathutils import Vector

    from .. import build, flex, paths
    sc, s = b.scene, b.s
    _look("PRODUCT")
    s.background, s.env_detail = "FACTORY", "SIMPLE"
    roots = sorted(build.model_roots(sc), key=build.uid_scope)
    _check(len(roots) == 3, f"{len(roots)} models instead of 3")
    hoses, chains, cable = roots
    name_models(hoses=hoses, chains=chains, cable=cable)        # task 0773: each stop shows only its own model
    chains.location = chains.location + Vector(DRAWN_CHAINS_AT)
    cable.location = cable.location + Vector(DRAWN_PATHS_AT)
    _update()
    flex.set_up_test_hoses(sc)
    flex.set_up_test_chains(sc)
    for name in ("HYDRAULIC HOSE CYL A", "HYDRAULIC HOSE CYL B", "CABLE", "CHAIN Y.ASM", "CHAIN Z.ASM"):
        it = flex.find(sc, name)                # (only the drawn ones in this set's list)
        if it is not None:
            flex.remove(sc, flex.index_of(sc, it))
    _update()
    hose = drawn_hose_setup(sc, hoses)
    chain = drawn_chain_setup(sc, chains)
    rope = drawn_cable_setup(sc, cable)
    _check((hose, chain, rope) == (DRAWN_HOSE, DRAWN_CHAIN, DRAWN_CABLE), f"named {hose}, {chain}, {rope}")
    # task 0243: standard kinds – a row of one hose per kind, the chain closed, the rope galvanised
    kind_row_setup(sc, hoses)
    flex.find(sc, KIND_BAND[0]).id_band = KIND_BAND[1]       # task 0376: an ID band near each end
    flex.find(sc, DRAWN_CHAIN).chain_kind = DRAWN_CHAIN_TYPE
    cab = paths.find(sc, DRAWN_CABLE)
    cab.cable_kind = "ROPE"
    cab.colour = "GALVANISED"
    cab.size = "R16"                            # sheaves of Ø360: at least 20 x d (ISO 4308-1, M5) allows 18 mm
    _update()
    view = _camera(b, "ISO", "Tour view")
    shot = _shot(b, "Tour: drawn hose, chain and cable")
    drawn_motion(_animation(b, DRAWN_ANIM, shot.name), paths.find(sc, DRAWN_CABLE).joint)
    # task 0521 (B8 F1 row 7): a close view of what each stop is about (Go looks through it, the animation plays on)
    for name, root in DRAWN_CLOSE.values():
        _camera(b, "ISO", name, points=_points_of({"hoses": hoses, "chains": chains, "cable": cable}[root]))
    sc.camera = view
    _update()


#: task 0521: stop id -> (its close camera, the model it frames)
DRAWN_CLOSE = {"drawn_hose": ("Tour: drawn hose", "hoses"), "drawn_chain": ("Tour: drawn chain", "chains"),
               "drawn_cable": ("Tour: drawn cable", "cable"), "flex_kinds": ("Tour: drawn hose", "hoses"),
               "chain_types": ("Tour: drawn chain", "chains")}


def _close_view(stop_id: str):
    """Go's set-up of a drawn stop: look through its close camera (task 0521)."""
    def setup(scene):
        import bpy
        cam = bpy.data.objects.get(DRAWN_CLOSE[stop_id][0])
        if cam is not None:
            scene.camera = cam
    return setup


def check_drawn_hose(scene) -> str:
    """The drawn hose over the animation: ends on their fittings, through its clips, its length kept."""
    import numpy as np

    from ...core import flex as fcore
    from .. import drawn, flex
    it = flex.find(scene, DRAWN_HOSE)
    _check(it is not None and it.drawn, "the drawn hose is missing")
    _check(len(it.clips) == 2, f"it runs through {len(it.clips)} clips, not 2")
    end = stretch = moved = 0.0
    first = None
    for f in sorted({scene.frame_start, scene.frame_end} | set(range(scene.frame_start, scene.frame_end, 12))):
        scene.frame_set(f)
        _update()
        line = flex.shape_now(scene, it)
        stops = [drawn.world_spot(it.a_part, it.a_point, it.a_dir)[0]]
        stops += [drawn.world_spot(c.part, c.point, c.dir)[0] for c in it.clips]
        stops.append(drawn.world_spot(it.b_part, it.b_point, it.b_dir)[0])
        for p in stops:
            end = max(end, float(np.linalg.norm(line - p, axis=1).min()))
        stretch = max(stretch, abs(float(fcore.polyline_length(line)) / it.length - 1.0))
        first = line if first is None else first
        moved = max(moved, float(np.abs(line - first).max()))
    _check(not it.problem, f"'{it.name}': {it.problem}")
    _check(moved > 0.05, f"the drawn hose moved only {moved * 1000:.0f} mm")
    _check(end < 1e-4, f"the drawn hose is {end * 1000:.3f} mm off an end or a clip")
    _check(stretch < 0.005, f"the drawn hose changed its length by {stretch * 100:.2f} %")
    return f"through 2 clips, ends and clips on their parts to {end * 1000:.3f} mm, length kept to {stretch * 100:.2f} %"


def check_drawn_chain(scene) -> str:
    """The drawn chain over the animation: links one pitch apart, the moving end on its bracket."""
    import numpy as np

    from .. import drawn, flex
    it = flex.find(scene, DRAWN_CHAIN)
    _check(it is not None and it.drawn and it.made_links, "the drawn drag chain is missing")
    chord = end = moved = 0.0
    first = None
    for f in sorted({scene.frame_start, scene.frame_end} | set(range(scene.frame_start, scene.frame_end, 12))):
        scene.frame_set(f)
        _update()
        pins = flex.pins_now(scene, it)
        chord = max(chord, float(np.abs(np.linalg.norm(np.diff(pins, axis=0), axis=1) - it.pitch).max()))
        end = max(end, float(np.linalg.norm(pins[-1] - drawn.world_spot(it.b_part, it.b_point, (1, 0, 0))[0])))
        first = pins if first is None else first
        moved = max(moved, float(np.abs(pins - first).max()))
    _check(not it.problem, f"'{it.name}': {it.problem}")
    _check(moved > 0.05, f"the drawn chain moved only {moved * 1000:.0f} mm")
    _check(chord < 1e-5, f"a link is {chord * 1000:.4f} mm longer or shorter than its link length")
    _check(end < 1e-4, f"the chain's moving end is {end * 1000:.3f} mm off its bracket")
    return f"{it.count} links one pitch apart to {chord * 1000:.4f} mm, moving end on its bracket to {end * 1000:.3f} mm"


def check_drawn_cable(scene) -> str:
    """The drawn cable route over the animation: as the CAD rope it replaces – six contacts, five turning, on its
    sheaves, paid out."""
    import numpy as np

    from .. import joints, paths
    it = paths.find(scene, DRAWN_CABLE)
    _check(it is not None and it.drawn, "the drawn cable is missing")
    _check(paths.status(scene, it)[1] == "OK", f"the cable says: {paths.status(scene, it)[0]}")
    kinds = [c.kind for c in it.contacts]
    _check(kinds == ["SHEAVE", "SHEAVE", "SHEAVE", "ROLLER", "ROLLER", "CHUTE"], f"its contacts: {kinds}")
    cab = joints.find(scene, it.joint)
    off = slip = pay = 0.0
    for f in sorted({scene.frame_start, scene.frame_end} | set(range(scene.frame_start, scene.frame_end, 15))):
        scene.frame_set(f)
        _update()
        pts = np.array(paths.shape_now(scene, it), dtype=float)
        for w in paths.wheels_now(scene, it):
            d = pts - np.asarray(w.centre, float)
            ax = np.asarray(w.axis, float)
            off = max(off, abs(float(np.linalg.norm(d - np.outer(d @ ax, ax), axis=1).min()) - float(w.radius)))
        pay = joints.get_value(cab)
        for c in it.contacts:
            if c.kind in paths.TURNING and c.turns and c.joint:
                j = joints.find(scene, c.joint)
                slip = max(slip, abs(joints.get_value(j) - math.radians(c.ratio) * pay * 1000.0)
                           * paths.radius_of(it, c))
    _check(pay > 0.5, f"only {pay:.2f} m of rope ran")
    _check(off < 5e-4, f"the rope is {off * 1000:.2f} mm off a sheave")
    _check(slip < 1e-3, f"a sheave or roller is {slip * 1000:.2f} mm behind the rope")
    return f"6 contacts, {pay:.2f} m ran, on its sheaves to {off * 1000:.2f} mm, wheels turn with it"


def _tube_radius(scene, item) -> float:
    """The drawn tube's radius, measured: the largest distance of its points from the middle line, in a slice
    across the middle of the hose."""
    import bpy
    import numpy as np

    from .. import flex
    _update()
    ob = item.part.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ob.to_mesh()
    pts = np.array([v.co[:] for v in me.vertices], dtype=float)
    ob.to_mesh_clear()
    mw = np.array(item.part.matrix_world)
    pts = pts @ mw[:3, :3].T + mw[:3, 3]
    line = flex.shape_now(scene, item)
    k = len(line) // 2
    mid, tan = line[k], line[k + 1] - line[k - 1]
    tan = tan / np.linalg.norm(tan)
    rel = pts - mid
    near = rel[(np.abs(rel @ tan) < 0.003) & (np.linalg.norm(rel, axis=1) < 0.1)]
    _check(len(near) > 0, f"'{item.name}': no tube points at its middle")
    return float(np.linalg.norm(near - np.outer(near @ tan, tan), axis=1).max())


KIND_BAND = ("Hydraulic hose", "RED")       # task 0376: the hydraulic hose of the kind row has a red ID band


def check_flex_kinds(scene) -> str:
    """Task 0243: one drawn hose per kind – the size's Ø drawn (to 0.1 mm), the kind's look (one shared material per
    kind and colour), the hose patterns' numbers; the rope's kind and colour."""
    from ...core import flex_kinds
    from .. import cable_looks, flex, paths
    mats, worst = {}, 0.0
    for kid in KIND_ROW:
        k = flex_kinds.get(kid)
        it = flex.find(scene, k.label)
        _check(it is not None and it.hose_kind == kid, f"the {k.label.lower()} is missing")
        sz = flex_kinds.size(kid, it.size_id)
        _check(sz is not None, f"'{it.name}' has no standard size")
        _check(abs(it.diameter - sz.od) < 1e-6 and abs(it.min_radius - sz.bend) < 1e-6,
               f"'{it.name}': its numbers are not those of {sz.label}")
        worst = max(worst, abs(2.0 * _tube_radius(scene, it) - sz.od))
        mat = it.part.material_slots[0].material if it.part.material_slots else None
        _check(mat is not None and mat.get("fr_material") == k.colours[0].material,
               f"'{it.name}' has the look {mat.get('fr_material') if mat else None}, not {k.colours[0].material}")
        mats[kid] = mat
        if k.pattern:
            _check(cable_looks.LOOK in it.part and int(round(it.part[cable_looks.LOOK][3])) ==
                   int(cable_looks.KINDS[k.pattern]), f"'{it.name}' draws no {k.pattern.lower()} pattern")
        _check(flex.status(scene, it)[1] == "OK", f"'{it.name}': {flex.status(scene, it)[0]}")
    _check(len({m.name for m in mats.values()}) == len(KIND_ROW), "two kinds share one look")
    _check(worst < 1e-4, f"a hose is drawn {worst * 1000:.2f} mm thicker or thinner than its size")
    cab = paths.find(scene, DRAWN_CABLE)
    _check(cab.cable_kind == "ROPE" and cab.part.get("fr_group_manual") == "Wire ropes, galvanised"
           and abs(cab.diameter - 0.016) < 1e-6, "the drawn rope is not a galvanised wire rope of 16 mm")
    band = _band_check(scene, flex.find(scene, KIND_BAND[0]))
    return (f"{len(KIND_ROW)} kinds, each Ø as its size to {worst * 1000:.3f} mm, one look per kind; the rope "
            f"galvanised; {band}")


def _band_check(scene, it) -> str:
    """Task 0376: the hose's ID band – its numbers on the part, the band's nodes in its look, the tube's length."""
    import bpy
    import numpy as np

    from ...core import flex_kinds
    from .. import cable_looks
    _check(it is not None and it.id_band == KIND_BAND[1], "the hydraulic hose has no ID band")
    look = list(it.part.get(cable_looks.BAND_PROP, ()))
    _check(len(look) == 4 and abs(look[3] - flex_kinds.band_width(it.diameter)) < 1e-6,
           "the ID band's numbers are not on the hose")
    mat = it.part.material_slots[0].material
    _check(cable_looks.NODE_BAND in cable_looks.nodes_of(mat), "the hose's look draws no ID band")
    _update()
    me = it.part.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    _check(cable_looks.LEN_ATTR in me.attributes, "the hose's tube has no length for its ID band")
    length = np.empty(len(me.vertices))
    me.attributes[cable_looks.LEN_ATTR].data.foreach_get("value", length)
    off = abs(float(length.max()) - float(it.length))
    _check(off < 0.01 * float(it.length), f"the tube is {off * 1000:.1f} mm off the hose's length")
    return f"a red ID band {look[3] * 1000:.0f} mm wide near each end (tube length to {off * 1000:.1f} mm)"


def _fill_faces(scene, it) -> int:
    """Task 0376: how many faces of the chain are its cables inside (material slot 1)."""
    import bpy
    import numpy as np
    _update()
    me = it.part.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    mi = np.empty(len(me.polygons), int)
    me.polygons.foreach_get("material_index", mi)
    return int((mi == 1).sum())


def check_chain_types(scene) -> str:
    """Task 0243: the drawn chain as each of the four types in turn, at the start, middle and end of X's travel: its
    standard numbers, links one pitch apart, the moving end on its bracket; back to the closed chain at the end."""
    import numpy as np

    from ...core import flex_kinds
    from .. import drawn, flex
    it = flex.find(scene, DRAWN_CHAIN)
    _check(it is not None and it.made_links, "the drawn drag chain is missing")
    frames = (scene.frame_start, (scene.frame_start + scene.frame_end) // 2 - 10, scene.frame_end)
    chord = end = 0.0
    try:
        filled = []
        for kid in ("OPEN", "CLOSED", "HALF", "STEEL"):
            it.chain_kind = kid
            sz = flex_kinds.size(kid, it.size_id)
            _check(sz is not None and abs(it.pitch - sz.pitch) < 1e-6 and abs(it.width - sz.width) < 1e-6,
                   f"the {kid.lower()} chain does not have its size's numbers")
            faces = _fill_faces(scene, it)                 # task 0376: cables inside, not in a closed chain
            _check((faces > 0) == (kid != "CLOSED"), f"the {kid.lower()} chain has {faces} cable faces inside")
            if faces:
                filled.append(kid.lower().replace("half", "half-open"))
            for f in frames:
                scene.frame_set(f)
                _update()
                flex.refresh(scene, force=True)
                _check(flex.status(scene, it)[1] == "OK", f"{kid.lower()} chain: {flex.status(scene, it)[0]}")
                pins = flex.pins_now(scene, it)
                chord = max(chord, float(np.abs(np.linalg.norm(np.diff(pins, axis=0), axis=1) - it.pitch).max()))
                end = max(end, float(np.linalg.norm(pins[-1] - drawn.world_spot(it.b_part, it.b_point,
                                                                                 (1, 0, 0))[0])))
    finally:
        it.chain_kind = DRAWN_CHAIN_TYPE
        scene.frame_set(scene.frame_start)
        _update()
    _check(chord < 1e-5, f"a link is {chord * 1000:.4f} mm off its link length")
    _check(end < 1e-4, f"the chain's moving end is {end * 1000:.3f} mm off its bracket")
    return f"open, closed, half-open and steel: links one pitch apart to {chord * 1000:.4f} mm, end on its bracket " \
           f"to {end * 1000:.3f} mm; cables inside the {', '.join(filled)} chain"


def check_drawn_replace(scene) -> str:
    """The CAD parts the drawn ones replace: hidden for good – the view, renders, the clash check, the web model."""
    from .. import build, clash, flex, paths, web3d
    items = [flex.find(scene, DRAWN_HOSE), flex.find(scene, DRAWN_CHAIN), paths.find(scene, DRAWN_CABLE)]
    _check(all(it is not None for it in items), "a drawn item is missing")
    replaced = [r.obj for it in items for r in it.replaces if r.obj is not None]
    _check(len(replaced) == 1 + 24 + 1, f"{len(replaced)} replaced CAD parts, not 26 (hose, 24 links, rope)")
    checked = {o.name for o in clash.objects(scene)}
    web = {o.name for o in web3d.objects(scene)[0]}
    for ob in replaced:
        name = ob.get(build.PROP_NAME)
        _check(ob.get(build.PROP_EXCLUDED) and ob.hide_render and not ob.visible_get(), f"'{name}' still shows")
        _check(ob.name not in checked, f"'{name}' is still in the clash check")
        _check(ob.name not in web, f"'{name}' is still in the web 3D model")
    for it in items:
        _check(it.part.name in web, f"the drawn '{it.name}' is not in the web 3D model")
    return "the CAD hose, the 24 CAD links and the CAD rope hidden for good; the drawn ones in the web model"


stop("drawn_hose", MOTION, "flex_drawn", "A drawn hose through two clips",
     "A hydraulic hose that was drawn with four clicks – the valve block's fitting, two clips on the base, the "
     "arm's fitting. The arm goes up and down: the hose bends along, stays in its two clips on the base and on both "
     "fittings, and keeps its length.", where="4 Motion > Hoses and drag chains > Draw hose", animation=DRAWN_ANIM,
     play=True, since="0.2.180", changed="0.2.604", check=check_drawn_hose, auto="clip", setup=_close_view("drawn_hose"),
     models=("hoses",), order=590)

stop("drawn_chain", MOTION, "flex_drawn", "A drawn drag chain",
     "The gantry's X chain was drawn with two clicks on its brackets; the app draws its links. X travels out "
     "and back: the chain rolls over its bend, link by link, and its moving end stays on its bracket.",
     where="4 Motion > Hoses and drag chains > Draw drag chain", animation=DRAWN_ANIM, play=True, at=0.5,
     since="0.2.180", changed="0.2.604", check=check_drawn_chain, auto="clip", setup=_close_view("drawn_chain"),
     models=("chains",), order=600)

stop("drawn_cable", MOTION, "flex_drawn", "A drawn cable route",
     "The A-frame on its base: its wire rope was drawn by clicking the drum, the two sheaves and the chute. It runs "
     "at 10 m/min: the drum, the sheaves and the V rollers turn with it, and it stays in its grooves while the A-frame "
     "leans.",
     where="4 Motion > Cables and paths > Draw cable route", animation=DRAWN_ANIM, play=True, at=0.6,
     since="0.2.180", check=check_drawn_cable, auto="clip", changed="0.2.604", setup=_close_view("drawn_cable"),
     models=("cable",), order=610)

stop("drawn_replace", MOTION, "flex_drawn", "Replaced CAD parts are hidden",
     "The CAD hose, the gantry's 24 CAD chain links and the CAD rope do not show: the drawn ones replace them – also "
     "in renders, the clash check and the web 3D model. Remove a drawn one and its CAD part shows again.",
     where="4 Motion > Hoses and drag chains > Replaces selected CAD part", shot="Tour: drawn hose, chain and cable",
     since="0.2.180", changed="0.2.215", check=check_drawn_replace, models=ALL, order=620)     # (about all three)

stop("flex_kinds", MOTION, "flex_drawn", "Hose and cable kinds and sizes",
     "Behind the arm on the base, six drawn arches in three rows, one per kind: a black hydraulic hose with a white printed line, "
     "a steel-braided hose (a woven steel look), a blue pneumatic tube, a black spiral sleeve over a hose, a grey "
     "machine cable and a black power cable. The hydraulic hose has a red ID band near each end. (The drawn rope "
     "of the stop 'A drawn cable route' is a galvanised 16 mm wire rope, duller than bright steel.)",
     where="4 Motion > Hoses and drag chains > Kind · Colour · Size · ID band", shot="Tour: drawn hose, chain and cable",
     since="0.2.182", changed="0.2.604", check=check_flex_kinds, setup=_close_view("flex_kinds"), models=("hoses",),
     order=630)

stop("chain_types", MOTION, "flex_drawn", "Drag chain types",
     "The drawn chain on the gantry is a closed chain now: lids top and bottom, a closed tube. Its Type can be "
     "open, closed, half-open (a lid on the outside of the bend) or steel; each rolls with X as before. Open, "
     "half-open and steel show a row of dark cables inside (Cables inside).",
     where="4 Motion > Hoses and drag chains > Type", animation=DRAWN_ANIM, play=True, at=0.5,
     since="0.2.182", changed="0.2.604", check=check_chain_types, auto="clip", setup=_close_view("chain_types"),
     models=("chains",), order=640)
