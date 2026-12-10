"""Test tour set "liquid_lab": Coolant liquid checks – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

import os

from ..tour import Build, MACH, _check, _close_camera, _look, _shot, stop, tour_set

# task 0347 D: the liquid's six stand-alone checks (study 0251's T1–T6, core/liquid_lab.py) side by side, no model
LIQUID_LAB = ("pocket", "slot", "tilt", "tray", "slosh", "wall")


@tour_set("liquid_lab", "Coolant liquid checks", added="0.2.276", changed="0.2.361", order=460)
def build_liquid_lab(b: Build):
    """Six small invented rigs, the coolant liquid worked out on each; one saved scene (camera) per check."""
    from mathutils import Vector

    from .. import liquid_lab
    sc = b.scene
    out = liquid_lab.build(sc, os.path.dirname(b.file("Liquid lab.txt")))
    bad = [out[c]["text"] for c in LIQUID_LAB if not out[c]["ok"]]
    _check(not bad, "; ".join(bad))
    _look("PRODUCT")
    for cid in LIQUID_LAB:
        lo, hi = (Vector(v) for v in liquid_lab.case_row(sc, cid)["box"])
        size = max(max(hi - lo) * 0.8, 0.09)
        _close_camera(b, (lo + hi) / 2, size, f"Tour liquid {cid}")
        _shot(b, f"@liquid_{cid}")
    sc.frame_set(sc.frame_start)


#: task 0499 (B9 row 20): the cards named a "note" the side panel never showed. The number is worked out when the
#: set is made and is in the tester's results; these projects are stand-alone rigs without panels of their own.
_LAB_NUMBER = "the number is in the tester's results (Copy results)."

_LAB_WHERE = ("In the 3D view: a stand-alone liquid rig, so the side panel has no controls for it "
              "(the real settings: 4 Motion > CNC machine > Coolant)")


def _lab_only(cid: str) -> None:
    """Task 0499 (B9 row 22): only this check's rig is shown - the others stood at the edge of the picture (a grey
    block from the stop before). Go on another stop of the lab shows its rig again."""
    import bpy
    mine = (f"FR liquid lab rig {cid} ", f"FR liquid lab {cid} ")
    for ob in bpy.data.objects:
        role = ob.get("fr_liquid_lab")
        if role in ("rig", "sheet"):
            off = not ob.name.startswith(mine)
            if ob.hide_viewport != off:
                ob.hide_viewport = off
            if ob.hide_render != off:
                ob.hide_render = off


def _lab_setup(cid: str):
    def setup(scene):
        """The time line as long as this check (it plays it from the start, again and again)."""
        from .. import liquid_lab
        _lab_only(cid)
        row = liquid_lab.case_row(scene, cid)
        if row:
            scene.frame_end = int(liquid_lab.data(scene).get("start", scene.frame_start)) + int(row["frames"])
    setup.__name__ = f"_lab_setup_{cid}"
    return setup


def _lab_check(cid: str):
    def check(scene):
        """The check's number (worked out when the set was made) is within its limit; its liquid is drawn from the
        bake at the frame that shows it best (that frame is left shown)."""
        from .. import liquid_lab
        row = liquid_lab.case_row(scene, cid)
        _check(bool(row), "the liquid's six checks were not worked out (make the Learning hub again)")
        _check(bool(row.get("ok")), f"out of its limit ({row.get('limit', '')}): {row.get('text', '')}")
        f = liquid_lab.case_frame(scene, cid)
        scene.frame_set(f)
        k, faces, drops = liquid_lab.draw(scene).get(cid, (None, 0, 0))
        _check(k is not None, "the liquid's bake is missing next to the project")
        _check(faces > 0, f"no liquid drawn at frame {f}")
        return f"{row['text']}; {faces:,} faces, {drops:,} drops drawn at frame {f}"
    check.__name__ = f"_check_liquid_{cid}"
    return check


stop("liquid_pocket", MACH, "liquid_lab", "Liquid: closed pocket",
     "A grey plate with a square pocket. Coolant pours into the pocket for 2 s (twice what it holds): it fills to the "
     "brim, the rest runs over the plate's edges and drips off. Then the pocket stays full. The check measures the "
     "volume held (within 2 % of the pocket's); " + _LAB_NUMBER, where=_LAB_WHERE, play=True,
     setup=_lab_setup("pocket"), check=_lab_check("pocket"), auto="still", since="0.2.276", changed="0.2.361",
     order=1240)

stop("liquid_slot", MACH, "liquid_lab", "Liquid: open slot drains",
     "A grey plate with a slot open at its right end. Coolant pours into the slot for 2 s and fills it; it runs out "
     "of the open end and drips off. When the pour stops the slot drains: half is gone within a second, only a thin "
     "film is left (under 15 %).", where=_LAB_WHERE, play=True,
     setup=_lab_setup("slot"), check=_lab_check("slot"), auto="still", since="0.2.276", changed="0.2.361", order=1250)

stop("liquid_tilt", MACH, "liquid_lab", "Liquid: tilted plate spills",
     "A grey plate with a square pocket half full of coolant tilts slowly from level to 30°. The liquid leans to the "
     "low side; at about 14° it reaches the rim and spills over it; at 30° what is left lies in the pocket's low "
     "corner. The check measures the angle it spilled at (14.0° ± 1.5°); " + _LAB_NUMBER, where=_LAB_WHERE, play=True,
     setup=_lab_setup("tilt"), check=_lab_check("tilt"), auto="still", since="0.2.276", changed="0.2.361", order=1260)

stop("liquid_tray", MACH, "liquid_lab", "Liquid: tray runs to its drain",
     "A grey tray with low walls falls gently to a dark drain hole at its left end. Coolant pours onto its far end "
     "for 10 s: it spreads, runs down the slope to the drain and goes down it. Within 30 s after the pour stops the "
     "tray is empty but for a wet film.", where=_LAB_WHERE, play=True,
     setup=_lab_setup("tray"), check=_lab_check("tray"), auto="still", since="0.2.276", changed="0.2.361", order=1270)

stop("liquid_slosh", MACH, "liquid_lab", "Liquid: box stopped sloshes",
     "A grey box with 10 mm of coolant slides to the right and stops hard after half a second. The liquid runs on, "
     "piles up at the right wall and sloshes back and forth, a wave about every 1.3 s, and settles. The check gives "
     "the period (within 0.1 s of 2L / sqrt(g h)); " + _LAB_NUMBER, where=_LAB_WHERE, play=True,
     setup=_lab_setup("slosh"), check=_lab_check("slosh"), auto="still", since="0.2.276", changed="0.2.361", order=1280)

stop("liquid_wall", MACH, "liquid_lab", "Liquid: no leak through a wall",
     "A grey tank with a thin wall across its middle rocks back and forth. The coolant on the left runs up against "
     "the wall and back, but not a drop gets through to the right side (0.000 cm³ in the check); " + _LAB_NUMBER, where=_LAB_WHERE, play=True,
     setup=_lab_setup("wall"), check=_lab_check("wall"), auto="still", since="0.2.276", changed="0.2.361", order=1290)
