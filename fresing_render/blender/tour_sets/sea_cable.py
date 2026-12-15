"""Test tour set "sea_cable": Cable into the sea – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

from ..tour import Build, MOTION, _camera, _check, _look, _shot, _update, stop, tour_set

SEA_ANIM = "Cable into the sea"


@tour_set("sea_cable", "Cable into the sea", "test_sea.step", added="0.2.91", changed="0.2.196", order=220)
def build_sea(b: Build):
    from .. import paths, paths_sea
    sc = b.scene
    s = sc.fresing
    _look("PRODUCT")
    s.background, s.env_detail, s.sea_state = "SEA", "SIMPLE", "CALM"
    s.water_level = 2.0                     # the hull's draft: the waterline is the model's z = 0
    s.sea_depth, s.sea_clarity = 15.0, 15.0
    _update()
    made = paths_sea.set_up_test_model(sc)
    _check(made["animation"] == SEA_ANIM, f"the animation is called '{made['animation']}'")
    it = paths.find(sc, made["cable"])
    _check(it is not None and it.b_kind == "SEA" and not it.problem,
           f"the cable into the sea: {it.problem if it is not None else 'missing'}")
    s.sea_cut_auto = True
    s.sea_cutaway = True
    _update()
    add_lay_label(sc, paths.find(sc, made["cable"]))       # task 0173: the cable's live numbers in a label
    cam = _camera(b, "ISO", "Tour view", lens=30.0)
    cam.matrix_world = paths_sea.view_matrix(sc, paths.find(sc, made["cable"]))
    cam.data.lens = 22.0                    # task 0234: wider, so the hull shows with the cable
    from .. import sea_cut                   # task 0532d: "Fit to the camera" – the touch-down seen through the box
    sea_cut.fit_now(sc)
    sea_cut.redraw(sc)
    shot = _shot(b, "Tour: into the sea")
    a = s.animations[made["animation"]]
    a.start_shot = shot.name
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"


LAY_LABEL = "Lay data\\nTop tension {top} kN\\nLayback {layback} m\\nSpeed {speed} m/min"


def add_lay_label(scene, item):
    """Task 0173: a label of several lines on the cable into the sea, pointing at its touch-down, showing its live
    numbers (the test tour's set and the PC check's line share it)."""
    from .. import callouts, paths_sea
    got = paths_sea.tdp_world(scene, item)
    _check(got is not None, "the cable into the sea has no touch-down")
    c = callouts.add(scene, item.part, got[1], LAY_LABEL)
    scene.fresing.callouts_on = True
    return c


def _check_lay_label(scene, it, n) -> None:
    """The lay data label shows the cable's numbers at the frame shown (task 0173)."""
    from .. import callouts
    from ...core import callouts as C
    labels = [c for c in scene.fresing.callouts if c.part == it.part and C.fields_in(c.text)]
    _check(len(labels) == 1, f"{len(labels)} labels with the cable's numbers (1 expected)")
    rows = callouts.label_text(scene, labels[0]).split("\n")
    _check(len(rows) == 4 and rows[1] == f"Top tension {n['top']:.1f} kN" and rows[2] == f"Layback {n['layback']:.1f} m",
           f"the lay data label reads {rows}, the cable {n['top']:.1f} kN, {n['layback']:.1f} m")


def _check_sea_cable(scene):
    """Along the built animation: the cable keeps its length from the horn to its end on the seabed, the touch-down
    stays the layback behind the horn (the vessel moves with the lay), its end lies still on the seabed (it moves
    aft with the seabed) and the CPS set goes down the catenary on the cable."""
    import numpy as np

    from .. import build, paths, paths_riders, paths_sea
    its = [it for it in paths.items(scene) if it.b_kind == "SEA"]
    _check(len(its) == 1, "the cable into the sea is missing")
    it = its[0]
    _check(paths.status(scene, it)[1] == "OK", f"the cable says: {paths.status(scene, it)[0]}")
    lays, ends, low = [], [], 1e9
    for f in (scene.frame_start, (scene.frame_start + scene.frame_end) // 2, scene.frame_end):
        scene.frame_set(f)
        _update()
        n = paths_sea.numbers(scene, it)
        lays.append(n["layback"])
        _check_lay_label(scene, it, n)
        line = np.array(paths.shape_now(scene, it), dtype=float)
        bed = np.array(paths_sea.bed(scene).matrix_world)
        ends.append(np.linalg.inv(bed)[:3, :3] @ line[-1] + np.linalg.inv(bed)[:3, 3])
        rings = [p.part for r in it.riders for p in r.parts if p.part.get(build.PROP_NAME) == "VERTEBRA"]
        dg = __import__("bpy").context.evaluated_depsgraph_get()
        for ring in rings:
            ev = ring.evaluated_get(dg)
            low = min(low, float((np.array(ev.matrix_world) @ np.r_[np.array(ev.data.vertices[0].co), 1.0])[2]))
    pay = paths_sea.payout(scene, it)
    drift = float(max(np.linalg.norm(e - ends[0]) for e in ends))
    _check(pay > 7.0, f"only {pay:.2f} m of cable ran")
    _check(max(lays) - min(lays) < 0.01, f"the layback changed from {min(lays):.2f} to {max(lays):.2f} m")
    _check(drift < 1e-3, f"the cable's end on the seabed moved {drift * 1000:.1f} mm over the seabed")
    _check(low < -1.0, "the CPS set did not go down into the sea")
    _check(len(paths_riders.rider_parts(scene)) == 9, "the CPS set's 9 parts do not all ride on the cable")
    return (f"{pay:.2f} m paid out, layback {lays[0]:.2f} m held to {(max(lays) - min(lays)) * 1000:.1f} mm, the end "
            f"on the seabed still to {drift * 1000:.2f} mm, the CPS set {-low:.1f} m under the water")


stop("sea_cable", MOTION, "sea_cable", "Cable into the sea",
     "The cable runs over the rollers and the horn at the stern and hangs in a curve down to the seabed 15 m below, "
     "seen through the cut-away behind the stern. It pays out at 60 m/min: its stripes run down the curve but stand "
     "still where it lies on the seabed, the seabed moves aft under the vessel, the touch-down stays 20 m behind the "
     "horn and the orange CPS set goes over the horn and down the curve on the cable. A label of four lines points "
     "at the touch-down: Lay data, the top tension, the layback and the speed (60 m/min while it pays out).",
     where="4 Motion > Cables and paths > Into the sea", animation=SEA_ANIM, play=True, since="0.2.91",
     check=_check_sea_cable, auto="clip", changed="0.2.196", order=680)


def _check_along(scene):
    """Task 0532d: the stations along the cable into the sea – from its start over the rollers and the horn to where it
    leaves and the touch-down – each with its bend and pull; the pull at the hang-off is the top tension, the pull at
    the touch-down the bottom tension."""
    import math

    from .. import lay_stations, paths, paths_sea
    its = [it for it in paths.items(scene) if it.b_kind == "SEA"]
    _check(len(its) == 1, "the cable into the sea is missing")
    it = its[0]
    _update()
    row = lay_stations.now(scene, it)
    _check(row is not None and len(row["stations"]) >= 4, "the cable has no stations along it")
    rows = row["stations"]
    kinds = [r["kind"] for r in rows]
    _check(kinds[-2:] == ["HANG", "TDP"], f"the stations end with {kinds[-2:]}")
    n = paths_sea.numbers(scene, it)
    _check(n.get("top") is not None and abs(rows[-2]["pull"] - n["top"]) < 0.01,
           f"the pull at the hang-off is {rows[-2]['pull']} kN, the top tension {n.get('top')} kN")
    _check(abs(rows[-1]["pull"] - n["bottom"]) < 0.01,
           f"the pull at the touch-down is {rows[-1]['pull']} kN, the bottom tension {n.get('bottom')} kN")
    _check(all(r["pull"] is None or math.isfinite(r["pull"]) for r in rows), "a pull is not a number")
    _check(not any(r["low"] for r in rows), f"a station is under the MBR: {[r['label'] for r in rows if r['low']]}")
    from .. import sea_cut
    seen = sea_cut.seen(scene)
    _check(seen is not None and seen > 0.999, f"the camera sees {0.0 if seen is None else seen:.0%} of the cable "
                                              "under water through the cut-away")
    return (f"the touch-down seen through the cut-away; {len(rows)} stations; pull {rows[0]['pull']:.2f} kN at the start, {n['top']:.2f} kN at the hang-off, "
            f"{n['bottom']:.2f} kN at the touch-down")


stop("along", MOTION, "sea_cable", "The bend and the pull along the cable",
     "The cable's box in 4 Motion > Cables and paths, fold Along the cable: one row per place along the cable – its "
     "start, each roller, the horn, where it leaves the horn and the touch-down – with its bend radius and its pull in "
     "kN; nothing is red. The first row names the tightest bend. In the picture the touch-down is seen through the "
     "cut-away behind the stern.",
     where="4 Motion > Cables and paths > Along the cable", shot="Tour: into the sea", since="next",
     check=_check_along, order=681)
