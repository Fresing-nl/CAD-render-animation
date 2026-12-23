"""Test tour set "film_shots": a film that goes there and back, seen by three proposed shots (task 0852e).

The test mill in its enclosure with three lead motions – the doors open, the table comes forward, the spindle goes
down. ``set_up`` is shared with the tests, the PC check and the pictures of the report."""

from __future__ import annotations

from ..tour import Build, MOTION, _check, _look, _ob, _update, stop, tour_set

FILM_ANIM = "There and back"
DOORS, TABLE, SPINDLE = "Doors open", "Table forward", "Spindle down"


def set_up(scene) -> None:
    """The joints and the three lead motions of the enclosed test mill, and an animation with one step for each."""
    from mathutils import Vector

    from ...core import lead_motions as LC
    from .. import joints, lead_motions, logic, waycover
    for name in ("FINISHED PART", "BALL MILL D6"):        # a shape on the stock, a spare tool on the head
        logic.set_hidden(_ob(scene, name), True)
    for name, asm, way in (("Table", "Y.ASM", (0, 1, 0)), ("Spindle", "Z.ASM", (0, 0, -1)),
                           ("Door left", "SLIDING DOOR", (-1, 0, 0)), ("Door right", "SLIDING DOOR RIGHT", (1, 0, 0))):
        ob = _ob(scene, asm)
        joints.create(scene, "SLIDE", [ob], ob.matrix_world.translation.copy(), Vector(way), name=name)
    waycover.set_up_test_mill(scene, axis="Table")        # the covers over the Y rails follow the table
    for name, rows, seconds in ((DOORS, [("Door left", 0.45), ("Door right", 0.45)], 2.0),
                                (TABLE, [("Table", -0.10)], 2.0), (SPINDLE, [("Spindle", 0.02)], 2.0)):
        lead_motions.add(scene, name, rows=[LC.Row(j, 0.0, v) for j, v in rows], seconds=seconds)
    a = scene.fresing.animations.add()
    a.name, a.tail = FILM_ANIM, 0.5
    scene.fresing.animations_index = len(scene.fresing.animations) - 1
    for lm in scene.fresing.lead_motions:
        lead_motions.add_step(scene, a, lm)
    _update()


@tour_set("film_shots", "There and back, three shots", "test_mill_cabinet.step", added="0.2.649", order=656)
def build_film_shots(b: Build):
    """Three steps out, And back again, the three proposed shots of that film, Use these in the film, built."""
    import bpy

    from .. import animation, shot_proposals as SP
    sc = b.scene
    _look("PRODUCT")
    set_up(sc)
    _check(bpy.ops.fresing.lead_and_back() == {"FINISHED"}, "And back again added nothing")
    SP.forget()                          # the same three every time, whatever this session proposed before
    SP.propose(sc)
    _check(bpy.ops.fresing.shots_to_film() == {"FINISHED"}, "the shots did not go into the film")
    SP.forget()
    a = sc.fresing.animations[FILM_ANIM]
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"
    animation.bake(sc, a)
    _update()


def _check_back(scene):
    """The built film ends where it began, nothing jumps on the way, and half way all four joints are out."""
    from .. import joints, lead_motions
    a = scene.fresing.animations.get(FILM_ANIM)
    _check(a is not None and scene.fresing.anim_baked == a.name, "the film is not built")
    steps = [b for b in a.blocks if b.kind == "LEAD"]
    _check([b.lead for b in steps] == [DOORS, TABLE, SPINDLE, SPINDLE, TABLE, DOORS], "the way back is not in order")
    red = [t for t, warn in (lead_motions.start_note(scene, a, b) for b in steps) if warn]
    _check(not red, f"a step starts with a jump: {red[:1]}")
    names = ("Table", "Spindle", "Door left", "Door right")

    def at(frame):
        scene.frame_set(frame)
        _update()
        return [joints.get_value(joints.find(scene, n)) for n in names]
    now = scene.frame_current
    try:
        first, half, last = at(1), at(1 + round(6.0 * int(a.fps))), at(scene.frame_end)
    finally:
        scene.frame_set(now)
    _check(all(abs(h) > 0.01 for h in half), "at 6 s not everything is out")
    _check(max(abs(p - q) for p, q in zip(first, last)) < 1e-5, "the film does not end where it began")
    return f"{len(steps)} steps, out by 6 s and back by {scene.frame_end / int(a.fps):.1f} s"


def _check_cuts(scene):
    """The whole machine opens the film, the close shot runs while the spindle moves and sees it, the last cut is the
    side shot."""
    from .. import cameras, shot_proposals as SP
    a = scene.fresing.animations.get(FILM_ANIM)
    _check(a is not None, "the film is gone")
    cuts = [(round(b.start, 1), b.camera) for b in a.blocks if b.kind == "CAMERA" and b.camera is not None]
    kinds = [(t, SP.kind_of(c)) for t, c in cuts]
    _check(kinds == [(0.0, "hero"), (4.0, "detail"), (8.0, "other")], f"the cuts are {kinds}")
    close = cuts[1][1]
    _check(SP._close_joint(scene, close) == "Spindle", f"'{close.name}' does not look at the spindle")
    now = scene.frame_current
    try:
        for t in (4.2, 6.0, 7.8):
            scene.frame_set(1 + round(t * int(a.fps)))
            _update()
            mark = cameras.focus_marker(close).matrix_world.translation
            _check(SP.shares(scene, close, [tuple(mark)])[2] <= 1.0, f"at {t} s the spindle is outside the close shot")
    finally:
        scene.frame_set(now)
    return "cuts at " + ", ".join(f"{t:.0f} s" for t, _c in cuts)


stop("there_and_back", MOTION, "film_shots", "There and back again",
     "The doors open, the table comes forward, the spindle goes down – and all of it goes back the other way round, the "
     "spindle first, the doors last. The way back is one click: And back again.",
     where="6 Animation > a Lead motion step > And back again", animation=FILM_ANIM, check=_check_back, since="0.2.649",
     order=1043)
stop("shots_in_film", MOTION, "film_shots", "Three shots in the film",
     "The film opens on the whole machine, cuts close when the spindle moves, and ends from the side while the table and "
     "the doors go back. The cuts are ordinary Camera steps.",
     where="5 Scene & Render > Camera > Use these in the film", animation=FILM_ANIM, check=_check_cuts, since="0.2.649",
     order=1044)
