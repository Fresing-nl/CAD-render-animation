"""Test tour set "float": Let it float (task 0840b) – its build and its stops: a buoy and a pallet on the waves, a crate a
davit lowers and lets go, a steel block that sinks (``blender/float_example.py``, shared with the PC check)."""

from __future__ import annotations

from ...core import places
from ..tour import Build, LOOK, MOTION, _check, _look, _shot, _update, stop, tour_set


@tour_set("float", "Let it float", "test_float.step", added="0.2.657", order=235)
def build_float(b: Build):
    from .. import float_example as X
    sc = b.scene
    _look("PRODUCT")
    a = X.set_up(sc, film=True)["animation"]
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"
    X.camera(sc, "Tour: afloat")
    _update()
    a.start_shot = _shot(b, "@float").name


def _items(scene) -> dict:
    from .. import floaters
    return {it.name: it for it in floaters.items(scene)}


def _check_float(scene):
    from .. import floaters
    it = _items(scene)
    _check(set(it) == {"BUOY.ASM", "PALLET", "STEEL BLOCK", "CRATE.ASM"}, f"these float: {', '.join(sorted(it))}")
    text, bad = floaters.words(scene, it["BUOY.ASM"])
    _check(text.startswith("Lies") and not bad, f"the buoy: '{text}'")
    _check(floaters.words(scene, it["STEEL BLOCK"])[1], "the steel block does not sink")
    return f"the buoy: {text[0].lower() + text[1:]}; the steel block sinks"


def _check_let_go(scene):
    """The crate hangs still over the water until 4 s, then it is in it; the buoy rises, falls and leans."""
    from .. import float_example as X
    crate, buoy = X.named(scene, "CRATE.ASM"), X.named(scene, "BUOY.ASM")
    first, last = scene.frame_start, scene.frame_end
    let = first + round(X.LET_GO * scene.render.fps / scene.render.fps_base)
    at = {}
    for f in (first, let - 2, *range(let + 50, last + 1, 8)):
        scene.frame_set(f)
        _update()
        at[f] = (crate.matrix_world.translation.z, buoy.matrix_world.translation.z, X.leaning(buoy))
    _check(abs(at[first][0] - 2.6) < 0.01 and abs(at[let - 2][0] - 0.6) < 0.05,
           f"the davit lowered the crate from {at[first][0]:.2f} to {at[let - 2][0]:.2f} m, not 2.60 to 0.60")
    wet = [v for f, v in at.items() if f > let]
    _check(all(-1.8 < v[0] < 1.2 for v in wet), "the crate does not float after it was let go")
    rise = max(v[1] for v in wet) - min(v[1] for v in wet)
    lean = max(v[2] for v in wet)
    _check(rise > 0.1 and 0.5 < lean < 40.0, f"the buoy rises {rise:.2f} m and leans {lean:.0f}°")
    return f"let go at {X.LET_GO:.0f} s; the buoy rises and falls {rise:.2f} m and leans up to {lean:.0f}°"


stop("float", LOOK, "float", "Let it float: how deep it lies",
     "A yellow buoy and a wooden pallet lie in the water before any Build, a small ring of foam and a dark, wet band round "
     "each; a crate hangs under a davit. In the list, click a thing: the line under it says how deep it lies, and that the "
     "steel block sinks. Drag the time line: they follow the waves.",
     where=places.where("FRESING_PT_floaters"), since="0.2.657", check=_check_float, order=178)

stop("float_let_go", MOTION, "float", "Let it float: a crate let go",
     "The davit lowers a wooden crate to the water and lets go after 4 s: it drops in, bobs up and rides on the waves, "
     "drifting off. The buoy rises, falls and leans but stays near its place (its line is 6 m); the pallet drifts away; the "
     "steel block sinks at once.",
     where=places.where("FRESING_PT_floaters") + "; 6 Animation", since="0.2.657", animation="Let it float", play=True,
     check=_check_let_go, auto="clip", order=694)


@tour_set("float_hits", "Bumped and rocked by a boat", "test_thrusters.step", added="next", order=236)
def build_float_hits(b: Build):
    from .. import build, float_example as X
    sc = b.scene
    _look("PRODUCT")
    a = X.set_up_bumps(sc, build.model_roots(sc)[0])["animation"]
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"
    X.camera(sc, "Tour: out of the way", eye=(84.0, -33.0, 13.0), at=(56.0, -1.0, 0.0), lens=30.0)
    _update()
    a.start_shot = _shot(b, "@float_bumps").name


def check_bumps(scene) -> str:
    """The built film: both containers in her way pushed off, nothing in anything, the third only rocked: the tour's check and
    the PC check's."""
    from .. import float_example as X
    things = [next(o for o in scene.objects if o.name == n) for n, _at, _deg in X.BUMPED]
    r = X.bumps(scene, things)
    _check(r["deep"] <= 0.02, f"a container sinks {r['deep'] * 100.0:.1f} cm into the boat or into the other one")
    _check(5.0 < r["went"][0] < 80.0 and 2.0 < r["went"][1] < 80.0,
           f"the two in her way were pushed {r['went'][0]:.1f} and {r['went'][1]:.1f} m")
    _check(r["went"][2] < 2.0 and 0.5 < r["lean"][2] < 15.0,
           f"the one off her side went {r['went'][2]:.1f} m and leans {r['lean'][2]:.1f}° in her waves")
    return (f"pushed {r['went'][0]:.0f} and {r['went'][1]:.0f} m, at most {r['deep'] * 1000.0:.0f} mm into each other; the "
            f"third rocks {r['lean'][2]:.1f}° in her waves")


stop("float_bumps", MOTION, "float_hits", "Let it float: bumped and rocked by a boat",
     "A workboat sails through three floating containers. Her bow pushes the first aside, that one hits the second, and both "
     "stay clear of her hull and of each other; the third, off her side, is rocked by her waves only.",
     where=places.where("FRESING_PT_floaters") + ": Bumps into things, Rocked by passing ships; 6 Animation", since="next",
     animation="Out of the way", play=True, check=check_bumps, auto="clip", order=695)
