"""Test tour set "maker_doors": Doors that open in the workshop – its build and its stops.

Task 0622d (one file per set, task 0585d3): study 0571's two-room example workshop round the test mill, its seven
doors that open (two roller doors, a sectional, a double door, three personnel doors) and the lead motion "Open the
doors" (0622c) played by an animation. A set of its own: the set "maker" shows the made-up DXF hall with its one roller
door, and a project holds one workshop. ``order=`` puts the set and its stop at their place in the tour."""

from __future__ import annotations

from ..tour import ALL, Build, MOTION, _animation, _check, _shot, _update, stop, tour_set

DOORS_ANIM = "Open the doors"            # the animation that plays the lead motion of the same name


@tour_set("maker_doors", "Doors that open in the workshop", "test_mill.step", added="0.2.499", changed="0.2.604",
          order=496)
def build_maker_doors(b: Build):
    """Task 0622d: the example workshop round the test mill (``maker_doors.set_up_test``, shared with the PC check's
    maker.doors), a camera outside its front wall, and an animation with one Lead motion step "Open the doors"."""
    from .. import lead_motions, maker_doors
    r = maker_doors.set_up_test(b.scene)
    b.scene.camera = maker_doors.test_camera(b.scene, "Tour doors")
    shot = _shot(b, "@maker_doors")
    _shot(b, "@doors_page")
    a = _animation(b, DOORS_ANIM, shot.name)
    lm = r["lead_motion"]
    lead_motions.add_step(b.scene, a, lm, 0.0, 100.0, start=0.0, seconds=lm.seconds, label=DOORS_ANIM)


def _check_maker_doors(scene):
    from .. import maker_doors
    _update()
    got = maker_doors.check_places(scene)
    _check(got["doors"] == len(maker_doors.TEST_DOORS),
           f"{got['doors']} doors that open in the workshop, the example has {len(maker_doors.TEST_DOORS)}")
    _check(got["joints"] == 8, f"{got['joints']} joints in the project, the example's doors have 8")
    _check(got["worst"] < 1e-3, "a door part stands {:.1f} mm from where its joint puts it ({})".format(
        got["worst"] * 1000.0, max(got["per"], key=got["per"].get)))
    lm = scene.fresing.lead_motions.get(DOORS_ANIM)
    _check(lm is not None and len(lm.rows) == 7, "no lead motion 'Open the doors' with a row per door")
    a = scene.fresing.animations.get(DOORS_ANIM)
    _check(a is not None and any(blk.kind == "LEAD" for blk in a.blocks),
           f"no animation '{DOORS_ANIM}' with a Lead motion step")
    lo, hi = got["top_panel"]
    _check(hi - lo < 0.06, f"the sectional door's top panel is not on the level track ({(hi - lo) * 1000:.0f} mm "
                           "from its low to its high edge)")
    return (f"{got['doors']} doors, {got['joints']} joints; every part within {got['worst'] * 1000:.3f} mm of where "
            f"its joint puts it; the sectional's top panel level at {hi:.2f} m")


stop("maker_doors", MOTION, "maker_doors", "Doors that open",
     "A two-room workshop stands round the test mill, seen from outside its front wall. Halfway through "
     "'Open the doors' the doors open one after the other: the roller door's curtain winds up onto its roll at the "
     "top, the personnel door swings into the hall, the sectional door's panels run up its tracks and lie level under "
     "the roof. Playing: every door opens in turn. Open Fresing > Surroundings maker…, tab Workshop, More, step 4 "
     "Doors and windows: pick a door and drag Open, change Hinges, Gate, Opens to or Roll; Open the doors makes the "
     "lead motion (top bar, Lead motions).",
     where="Fresing > Surroundings maker… (Workshop, More, 4 Doors and windows)", since="0.2.499",
     animation=DOORS_ANIM, at=0.5, play=True, check=_check_maker_doors, auto="clip", models=ALL, order=1046)


def _check_doors_page(scene):
    import tempfile
    from .. import web3d_doors
    try:
        got = web3d_doors.page(scene, tempfile.mkdtemp(prefix="Fresing tour workshop page "))
    except ValueError as exc:
        _check(False, str(exc))
    _check(got["bent"] == 3, f"{got['bent']} curtains and panels move on the page, the example has 3")
    return (f"{got['parts']} parts of the workshop on the page; its doors at most {got['worst'] * 1000:.2f} mm off the "
            f"app at {len(web3d_doors.PAGE_PCT)} places of the slider")


stop("doors_page", MOTION, "maker_doors", "The workshop and its doors on the 3D page",
     "The two-room workshop stands round the test mill. Make > Web 3D model… saves the page: the machine stands in its "
     "hall there – walls, roof, floor, columns, windows and lamps with their looks – and the page opens where this view "
     "stands. In the page's Motions the slider 'Open the doors' opens every door as in the app: the roller curtains wind "
     "onto their rolls, the sectional door's panels run up under the roof (top bar > Lead motions > Open the doors).",
     where="5 Scene & Render > Web 3D model", since="next", check=_check_doors_page, setup=None, models=ALL,
     order=1046.5)
