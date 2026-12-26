"""The lesson "Tensioners" (task 0771): the two tensioners of the invented workboat lay line (test_lay_lesson.step, the
model of the lesson "Lay vessel") get their tracks one by one: a track added from its wheels, a link and a pad, its
speed the cable's, the second track that makes the pair grip the cable (the pads close on its Ø), the second
tensioner in a row, the cable into the sea so the tensioners hold its pull, a Back tension typed (each tensioner's
step of the tension), and the lay built – the tracks run with the cable. 8 steps.

Each step's ``do`` is the button's own call, or for clicks on the model the function the clicks end in (Draw cable
route's Enter → ``paths.draw_cable``, as in ``lessons/lay.py``; Add track's last Enter → ``tracks.add`` with the
wheels, the link and the pad clicked). The test tour's set "tensioner" (``tour_sets/tensioner.py``) runs these steps.
"""

from __future__ import annotations

import bpy

from ..lesson import Lesson, Step, import_model, lesson
from . import lay as L

WHEELS = ("DRIVE SPROCKET#1", "SUPPORT ROLLER#1", "SUPPORT ROLLER#2", "IDLER SPROCKET#1")
BACK = 5.0                        # kN: the Back tension typed (the pull the cable keeps on the carousel's side)
SPEED, SECONDS = 12.0, 10.0       # m/min, s: the lay (as Lay vessel)
ANIM = "Tensioners"


def _base(scene, k: str, which: str) -> str:
    from .. import build
    root = L._root(scene)
    top = str(root.get(build.PROP_UID, "TEST.LAY#1")) if root is not None else "TEST.LAY#1"
    return f"{top}/TENSIONER.ASM#{k}/" + ("BOTTOM TRACK.ASM#1/" if which == "bottom" else
                                          "TOP CARRIAGE.ASM#1/TOP TRACK.ASM#1/")


def track(scene, k: str, which: str):
    """The track of tensioner ``k`` ("1" / "2"), ``which`` "bottom" / "top" (by the link it was made from, however it
    was named), or None."""
    base = _base(scene, k, which)
    for tr in scene.fresing.tracks:
        if str(tr.chain_uid).startswith(base):
            return tr
    return None


def _add_track(scene, k: str, which: str) -> None:
    """Add track (4 Motion > Tracks and belts): click the drive sprocket, the two support rollers and the idler, Enter,
    a chain link, a pad, Enter – the clicks end in ``tracks.add``."""
    from .. import build, tracks
    if track(scene, k, which) is not None:
        return
    p = _base(scene, k, which)
    uids = {o.get(build.PROP_UID): o for o in scene.objects if o.get(build.PROP_UID)}
    try:
        wheels = [uids[p + n] for n in WHEELS]
        link, pad = uids[p + "TRACK CHAIN LINK#2"], uids[p + "TRACK PAD#2"]
    except KeyError as exc:
        raise RuntimeError(f"the model has no part '{exc.args[0]}': import the lay line first") from None
    tracks.add(scene, wheels, link, [pad], name=f"Tensioner {k} {which} track")


def cable(scene):
    return L.cable(scene)


def _cable_joint(scene) -> str:
    it = cable(scene)
    return it.joint if it is not None else ""


def _draw(scene):
    if cable(scene) is None:
        L._draw(scene)


def _first(scene):
    _add_track(scene, "1", "bottom")


def _first_done(scene) -> bool:
    tr = track(scene, "1", "bottom")
    return tr is not None and bool(_cable_joint(scene)) and tr.joint == _cable_joint(scene)


def _first_why(scene) -> str:
    if len(scene.fresing.tracks) and track(scene, "1", "bottom") is None:
        return ("that is not tensioner 1's bottom track: Remove it, then click the four wheels of the lower track of "
                "the tensioner nearest the carousel – or Do it for me")
    return ""


def _grip1(scene):
    _add_track(scene, "1", "top")


def _gripped(n: int):
    def done(scene) -> bool:
        return len(L.grips(scene)) >= n
    return done


def _grip_why(scene) -> str:
    have = len(L.grips(scene))
    if track(scene, "1", "top") is not None and have == 0:
        return "the two tracks do not grip: are both tensioner 1's (the lower and the upper one)?"
    return ""


def _grip2(scene):
    _add_track(scene, "2", "bottom")
    _add_track(scene, "2", "top")


def _sea(scene):
    """5 Scene & Render > Background: Open sea, water level 2 m, depth 20 m; then Cables and paths > Into the sea:
    layback 35 m, Into the sea (as Lay vessel)."""
    if cable(scene) is not None and cable(scene).b_kind == "SEA":
        return
    L._sea(scene)


def _in_sea(scene) -> bool:
    """Hung into the sea with the lesson's layback: the Layback field shows only once Into the sea is pressed, so the
    step waits for it (task 0771's follower: pressing Into the sea alone left the 30 m default)."""
    it = cable(scene)
    return it is not None and it.b_kind == "SEA" and abs(float(it.sea_layback) - L.LAYBACK) < 0.05


def _sea_why(scene) -> str:
    it = cable(scene)
    if it is not None and it.b_kind == "SEA" and abs(float(it.sea_layback) - L.LAYBACK) >= 0.05:
        return f"now type Layback {L.LAYBACK:g} m in Into the sea (it is {float(it.sea_layback):g})"
    return L._sea_why(scene)


def _back(scene):
    """Pick a tensioner's grip row in the cable's list: Back tension 5 kN."""
    it = cable(scene)
    L._active(scene, it)
    it.back_tension = BACK


def _back_done(scene) -> bool:
    from .. import grips
    it = cable(scene)
    return (it is not None and abs(float(it.back_tension) - BACK) < 0.05 and it.b_kind == "SEA"
            and len(grips.tensions(scene, it)) >= 2)


def lay_step(scene):
    it = cable(scene)
    if it is None or not it.joint:
        return None
    for a in scene.fresing.animations:
        for b in a.blocks:
            if (b.kind == "MOTOR" and b.joint == it.joint and L._near(b.speed_mmin, SPEED)
                    and L._near(b.duration, SECONDS)):
                return a, b
    return None


def _motor(scene):
    """Cables and paths: Add a Run motor step; in 6 Animation 12 m/min for 10 s; Build & play."""
    s = scene.fresing
    got = lay_step(scene)
    if got is None:
        it = cable(scene)
        mine = L.motor_step(scene)
        if mine is None:
            L._active(scene, it)
            res = bpy.ops.fresing.cable_motor_step()
            if res != {"FINISHED"}:
                raise RuntimeError(f"Add a Run motor step returned {res}")
            a = s.animations[s.animations_index]
            b = a.blocks[len(a.blocks) - 1]
        else:
            a, b = mine
        if s.animations.get(ANIM) is None:
            a.name = ANIM
        a.tail, a.fps = 0.0, "25"
        a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"
        b.start, b.duration, b.easing, b.speed_mmin = 0.0, SECONDS, "LINEAR", SPEED
        got = lay_step(scene)
    s.animations_index = list(s.animations).index(got[0])
    res = bpy.ops.fresing.anim_build()
    if res != {"FINISHED"}:
        raise RuntimeError(f"Build & play returned {res}")


def _built(scene) -> bool:
    got = lay_step(scene)
    return got is not None and scene.fresing.anim_baked == got[0].name


def _motor_why(scene) -> str:
    got = L.motor_step(scene)
    if got is None:
        return ""
    _a, b = got
    if not (L._near(b.speed_mmin, SPEED) and L._near(b.duration, SECONDS)):
        return f"in 6 Animation: the step's Speed {SPEED:g} m/min and Duration {SECONDS:g} s"
    return "now Build & play"


def tensions_text(scene) -> str:
    from .. import grips
    it = cable(scene)
    if it is None:
        return ""
    return "; ".join(f"{n} holds {h:.1f} kN ({a:.1f} → {b:.1f})" for n, a, b, h in grips.tensions(scene, it))


TRACK_PARTS = ("DRIVE SPROCKET", "SUPPORT ROLLER", "IDLER SPROCKET", "TRACK CHAIN LINK", "TRACK PAD")

TENSIONER = lesson(Lesson(
    "tensioner", "Tensioners",
    "Two tensioners on the lay line: tracks added from their wheels, a link and a pad, run by the cable, the pads "
    "closing on it, the tension each one holds, the lay built",
    [
        Step("import.step", "The lay line",
             "The workboat's lay line is in: a carousel with its arm, a guide sheave and an inlet chute, two "
             "tensioners – each a lower and an upper track –, two deck rollers and the stern chute.",
             more="The tensioners' tracks are CAD parts that stand still: you make them run, track by track. Draft "
                  "quality is enough to learn on.",
             do=import_model("tensioner"), done=lambda sc: sc.fresing.model_count > 0),
        Step("paths.draw_cable", "The cable's route",
             "Draw cable route (4 Motion > Cables and paths): click the top of the carousel's coil, the guide sheave, "
             "the inlet chute, each tensioner once (one click takes the cable rollers between its tracks), the two "
             "deck rollers and the stern chute, then Enter.",
             more="The same route as in the lesson Lay vessel: the cable starts wound on the carousel and runs between "
                  "each tensioner's two tracks over its rollers. The tracks do not hold it yet.",
             parts=("CABLE COIL", "GUIDE SHEAVE", "INLET CHUTE", "CABLE ROLLER", "DECK ROLLER", "STERN CHUTE"),
             do=_draw, done=lambda sc: cable(sc) is not None, why=L._draw_why,
             point={"panel": "FRESING_PT_cables", "button": "fresing.cable_draw"}),
        Step("machines.tracks", "A track: its wheels, a link, a pad",
             "Add track (4 Motion > Tracks and belts), then click the lower track's four wheels of the tensioner "
             "nearest the carousel – the drive sprocket, the two support rollers, the idler –, Enter, one chain "
             "link, one pad, Enter. Under the list its Speed is the cable's own joint (Cable Lay cable): the track runs as "
             "fast as the cable pays out.",
             more="The app reads the loop round the wheels from the links' pins; the other links and pads are found "
                  "as copies and ride along, and the wheels turn one tooth per link. A track near a cable takes the "
                  "cable's speed by itself; Speed can also be any slide joint, or Follows a motor's turning joint.",
             parts=TRACK_PARTS, do=_first, done=_first_done, why=_first_why,
             point={"panel": "FRESING_PT_tracks", "button": "fresing.track_add"}),
        Step("paths.grip", "The upper track: the tensioner grips",
             "Add track again, now the upper track of the same tensioner (its four wheels, Enter, a link, a pad, "
             "Enter): the two tracks face each other across the cable – the cable gets a grip, the pads close on it "
             "and the cable runs straight between them.",
             more="The upper track is lowered by a slide joint the app makes (Tensioner squeeze) until its pads touch "
                  "the cable. In the cable's list the row Tensioner 1 says how far the pads closed. A thicker or "
                  "thinner cable (Diameter) closes them again.",
             parts=TRACK_PARTS, do=_grip1, done=_gripped(1), why=_grip_why,
             point={"panel": "FRESING_PT_tracks", "button": "fresing.track_add"}),
        Step("paths.grip", "Two tensioners in a row",
             "Add the second tensioner's two tracks the same way (lower, then upper): two grips, Tensioner 1 and "
             "Tensioner 2, numbered along the cable from the carousel.",
             more="Between the two grips the cable runs straight over the tensioners' own rollers. Each grip row has "
                  "Switch side (which track closes) and Grips the cable (off: the pads open).",
             parts=TRACK_PARTS, do=_grip2, done=_gripped(2), point={"panel": "FRESING_PT_tracks",
                                                                     "button": "fresing.track_add"}),
        Step("offshore.sea_cable", "The cable into the sea",
             f"5 Scene & Render > Background: Open sea, water level {L.DRAFT:g} m, water depth {L.DEPTH:g} m. Then "
             f"in Cables and paths press Into the sea, and type its Layback {L.LAYBACK:g} m.",
             more="The cable now hangs from the stern chute to the seabed: its weight pulls, and the tensioners hold "
                  "that pull.",
             do=_sea, done=_in_sea, why=_sea_why, point={"panel": "FRESING_PT_scene",
                                                        "prop": "background"}),
        Step("paths.grip", "The tension: each tensioner holds a step",
             f"Pick the row Tensioner 1 in the cable's list and type Back tension {BACK:g} kN: under it the pull on "
             "the carousel side and on the sea side, and what this tensioner holds.",
             more="The top tension (at the chute) comes from the cable hanging in the water. The tensioners take it "
                  "down to the Back tension – the pull the cable keeps on the carousel's side – each the same share. "
                  "Friction is left out.",
             do=_back, done=_back_done, told=tensions_text, point={"panel": "FRESING_PT_cables",
                                                                   "prop": "back_tension"}),
        Step("animation.motor", "The lay: the tracks run with the cable",
             "4 Motion > Cables and paths: Add a Run motor step – it comes with the cable's joint picked; in 6 "
             f"Animation {SPEED:g} m/min for {SECONDS:g} s, then Build & play: the four tracks run with the cable, their pads carrying it towards the stern.",
             more="Nothing of the tracks is animated by hand: the cable's one speed drives them, the carousel and "
                  "the rollers.",
             do=_motor, done=_built, why=_motor_why, play=True,
             point={"panel": "FRESING_PT_cables", "button": "fresing.cable_motor_step"}),
    ]))
