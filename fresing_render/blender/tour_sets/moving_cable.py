"""Test tour set "moving_cable": A cable on a moving part – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

from ..tour import Build, MOTION, _camera, _check, _look, _shot, _update, stop, tour_set

MOVING_ANIM = "Over the stern"


@tour_set("moving_cable", "A cable on a moving part", "test_moving.step", added="0.2.95", changed="0.2.381", order=240)
def build_moving(b: Build):
    from .. import paths
    sc = b.scene
    s = sc.fresing
    _look("PRODUCT")
    s.background, s.env_detail, s.sea_state = "SEA", "SIMPLE", "CALM"
    s.water_level = 2.0                     # the hull's draft: the waterline is the model's z = 0
    s.sea_depth, s.sea_clarity = 15.0, 15.0
    _update()
    made = paths.set_up_moving_model(sc)
    _check(made["animation"] == MOVING_ANIM, f"the animation is called '{made['animation']}'")
    from .. import paths_sea
    for name in (made["cable"], made["wire"]):     # (task 0531: the 0.5 m sheave is under the cable's 10 x Ø MBR – the
        it = paths.find(sc, name)                  # stop sea_bends shows that warning)
        _check(it is not None and (not it.problem or paths_sea.default_mbr_note(it.problem)),
               f"'{name}': {it.problem if it is not None else 'missing'}")
    s.sea_cut_auto = True
    s.sea_cutaway = True
    _update()
    _camera(b, "ISO", "Tour view", lens=30.0, points=paths.moving_view_points(sc))
    shot = _shot(b, "Tour: over the stern")
    a = s.animations[made["animation"]]
    a.start_shot = shot.name
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"


def _sea_bends_setup(scene):
    """Task 0531: the cable end chosen and 4 Motion > Cables and paths open."""
    from .. import panels, paths
    s = scene.fresing
    for i, it in enumerate(s.cables):
        if it.name == paths.MOVING_CABLE:
            s.cables_index = i
    try:
        panels.open_to("FRESING_PT_cables")
    except Exception:  # noqa: BLE001 - the stop still opens
        pass


def _check_sea_bends(scene):
    """Task 0531 (owner's pick O1): the sea cable box in metres with the sea state's Hs / Tp and two bend radii; the
    0.5 m sheave under the cable's 10 x Ø MBR warns, a typed MBR below it takes the warning away (put back after)."""
    from .. import paths, paths_sea, sea_settings, ui_paths
    it = paths.find(scene, paths.MOVING_CABLE)
    _check(it is not None and it.b_kind == "SEA", "the cable end into the sea is missing")
    line = sea_settings.state_line(scene)
    _check(" – Hs " in line and ", Tp " in line, f"the sea's line is '{line}'")
    for shown, stored in (("sea_layback_m", "sea_layback"), ("sea_depth_m", "sea_depth"), ("sea_laid_m", "sea_laid")):
        _check(abs(getattr(it, shown) - getattr(it, stored)) < 1e-6, f"{shown} {getattr(it, shown)} m is not "
               f"{stored} {getattr(it, stored)} m")
    _check(abs(it.sea_depth_m - 15.0) < 1e-4 and abs(it.sea_layback_m - 20.0) < 1e-4,
           f"water depth {it.sea_depth_m} m, layback {it.sea_layback_m} m (15 and 20 set)")
    b = paths_sea.bends(scene, it)
    _check(b["default"] and abs(b["mbr"] - 10.0 * it.diameter) < 1e-6, f"the MBR is {b['mbr']:.2f} m")
    _check(b["wheel"] == "SHEAVE" and abs(b["wheel_r"] - 0.5) < 0.01 and b["wheel_low"],
           f"the tightest bend: {b['wheel']} {b['wheel_r']}")
    _check(b["tdp_r"] is not None and b["tdp_r"] > 0.0, "no bend radius at the touch-down")
    lines = ui_paths.bend_lines(b)
    _check(lines[0][1] and "10 × Ø" in lines[2][0], f"the bend lines: {lines}")
    _check(paths_sea.default_mbr_note(it.problem), f"the cable does not warn: '{it.problem}'")
    was = it.mbr
    try:
        it.mbr_m = 0.4
        _update()
        it = paths.find(scene, paths.MOVING_CABLE)
        quiet = "SHEAVE" not in it.problem and not paths_sea.bends(scene, it)["wheel_low"]
    finally:
        it.mbr = was
        _update()
    _check(quiet, "a typed MBR of 0.4 m still warns at the 0.5 m sheave")
    return (f"{line}; bend at SHEAVE {b['wheel_r']:.2f} m under the MBR {b['mbr']:.2f} m (10 × Ø), at the "
            f"touch-down {b['tdp_r']:.2f} m; MBR 0.4 m typed: no warning")


def _check_moving_cable(scene):
    """Along the built animation: the lift wire's winch keeps it tight (its free length as drawn to 0.5 mm, what it
    pays out turns the head sheave), the cable end leaves the horn and hangs from the sheave once that has gone over
    the stern, and after the let-go frame its start stays behind while the block goes on and settles onto the seabed
    (task 0125: it only goes down, and lies on the seabed at the end); its length (start to its end on the seabed) is
    kept throughout."""
    import numpy as np

    from .. import build, paths, paths_sea
    it, w = paths.find(scene, paths.MOVING_CABLE), paths.find(scene, paths.MOVING_WIRE)
    _check(it is not None and w is not None, "the cable end or the lift wire is missing")
    for x in (it, w):
        text, state = paths.status(scene, x)
        _check(state == "OK" or paths_sea.default_mbr_note(text), f"'{x.name}' says: {text}")
    free0 = paths.free_length(scene, w, cad=True)
    f0 = int(round(paths.MOVING_LET_GO * 25)) + 1
    tight, totals, hangs, starts, sheaves = 0.0, [], [], [], []
    sheave = next(o for o in scene.objects if o.get(build.PROP_NAME) == "SHEAVE")
    for f in (scene.frame_start, f0 - 60, f0, (f0 + scene.frame_end) // 2, scene.frame_end):
        scene.frame_set(f)
        _update()
        it, w = paths.find(scene, paths.MOVING_CABLE), paths.find(scene, paths.MOVING_WIRE)
        tight = max(tight, abs(paths.free_length(scene, w) - paths.tight_payout(scene, w) - free0))
        totals.append(float(paths.lengths_now(scene, it)[-1]))
        hangs.append(paths_sea.numbers(scene, it).get("hang_off", ""))
        if f >= f0:
            inv = np.linalg.inv(np.array(paths_sea.bed(scene).matrix_world))
            line = np.array(paths.shape_now(scene, it), dtype=float)
            starts.append(inv[:3, :3] @ line[0] + inv[:3, 3])
            sheaves.append(inv[:3, :3] @ np.array(sheave.matrix_world)[:3, 3] + inv[:3, 3])
    pay = paths.tight_payout(scene, w)
    zs = [float(p[2]) for p in starts]
    bottom = paths_sea.bottom_z(scene, it)
    sank = all(b <= a + 1e-6 for a, b in zip(zs, zs[1:]))
    drift = abs(zs[-1] - bottom)
    went = float(max(np.linalg.norm(p - sheaves[0]) for p in sheaves))
    _check(tight < paths.TIGHT_TOL, f"the lift wire's free length changed by {tight * 1000:.1f} mm")
    _check(pay > 10.0, f"the winch paid out only {pay:.2f} m")
    _check(hangs[0] == "HORN" and hangs[-1] == "SHEAVE", f"the cable hangs from {hangs[0]} and then {hangs[-1]}")
    _check(max(totals) - min(totals) < 1e-3,
           f"the cable's length changed by {(max(totals) - min(totals)) * 1000:.1f} mm")
    _check(sank and drift < 0.01, f"the let-go start did not settle onto the seabed: {zs[-1] - bottom:.3f} m over it")
    _check(went > 3.0, "the block did not go on after the let-go")
    return (f"the winch paid out {pay:.2f} m with the wire tight to {tight * 1000:.2f} mm; the cable left the horn "
            f"for the sheave, kept its length to {(max(totals) - min(totals)) * 1000:.2f} mm and its let-go start "
            f"settled {zs[0] - zs[-1]:.2f} m onto the seabed (to {drift * 1000:.1f} mm) while the block went "
            f"{went:.1f} m on")


stop("moving_cable", MOTION, "moving_cable", "A cable on a moving part",
     "A trolley carries a block with a sheave aft along the gantry, over the stern; the hanger tilts and the block is "
     "lowered. The black cable end, clamped on the block, goes round the sheave and over the horn into the sea: "
     "once the sheave has gone past the horn the cable hangs from the sheave instead. Near the seabed the cable is "
     "let go: its end and its turn round the sheave stay behind while the block is lifted away, and settle onto the "
     "seabed in 2 s – the loop lies flat on it. The grey "
     "lift wire from the fairlead over the trolley's head sheave stays tight: its winch pays out as the trolley "
     "travels and the block goes down, and the head sheave turns with it.",
     where="4 Motion > Cables and paths (Winch keeps it tight, Let go here, Into the sea > Settles in)",
     animation=MOVING_ANIM, play=True,
     since="0.2.95", check=_check_moving_cable, auto="clip", changed="0.2.196", order=700)

stop("sea_bends", MOTION, "moving_cable", "Sea cable in metres, bend radii",
     "The black cable end is chosen in Cables and paths. Its fold Into the sea starts with the sea and its numbers "
     "('Sea: Calm – Hs 0.4 m, Tp 3 s'), then Layback (m) 20.0, Water depth (m) 15.0 and On seabed (m) 40.0 – in "
     "metres – and Min. bend (m) 0.00. Under the cable's numbers a box shows its bend radii: \"Bend at 'SHEAVE': "
     "R 0.5 m – under the MBR\" in red, the bend at the touch-down in metres, and \"Smallest bend (MBR) 1.2 m = 10 × "
     "Ø, from the diameter\". The cable's row warns: the block's 0.5 m sheave is smaller than the 120 mm cable may "
     "bend. Type 0.4 in Min. bend (m) and the red line and the warning go.",
     where="4 Motion > Cables and paths > Into the sea (open the fold)", since="0.2.381", check=_check_sea_bends,
     shot="Tour: over the stern",
     setup=_sea_bends_setup, order=710)
