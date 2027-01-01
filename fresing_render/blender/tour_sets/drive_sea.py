"""Test tour set "drive_sea": a ship sails the way she is driven (task 0843b) – its build and its stops."""

from __future__ import annotations

from ...core import places
from ..tour import Build, MOTION, _camera, _check, _look, _shot, _update, stop, tour_set


@tour_set("drive_sea", "Drive a ship", "test_thrusters.step", added="0.2.737", changed="0.2.757", order=618)
def build_drive_sea(b: Build):
    """Task 0843b: the workboat test model sails a line in a bend; her propellers and her wake follow."""
    from mathutils import Matrix, Vector

    from .. import build, drive_sea
    sc = b.scene
    _look("PRODUCT")
    a = drive_sea.set_up_test(sc, build.model_roots(sc)[0])["animation"]
    _update()
    cam = _camera(b, "ISO", "Tour view", lens=28.0)
    at, look = Vector((-55.0, -60.0, 45.0)), Vector((70.0, 32.0, 0.0))
    cam.matrix_world = Matrix.Translation(at) @ (look - at).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    cam.data.clip_end = 5000.0
    a.start_shot = _shot(b, "Tour: drive a ship").name
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"


def check_film(scene) -> str:
    """The tour's check and the PC check's, on the built film."""
    from .. import drive_sea
    got = drive_sea.test_check(scene)
    _check(got["off"] < 0.8, f"she sails up to {got['off']:.2f} m beside the drive")
    _check(got["knots"] > 6.0 and abs(got["wake"] - got["knots"]) < 1.5,
           f"she makes {got['knots']:.1f} kn, her wake is made for {got['wake']:.1f} kn")
    _check(got["turned"] > 2.0, f"a propeller turns only {got['turned']:.1f}° from one frame to the next")
    return f"{got['metres']:.0f} m in {got['seconds']:.0f} s, up to {got['knots']:.1f} kn, at most {got['off']:.2f} m off, propellers turn"


def _check_live(scene) -> str:
    from .. import drive, drive_live
    got = drive_live.test_check(scene, drive.active(scene), drive_live.SHIP_KEYS)
    _check(got["metres"] > 5.0 and got["turn"] > 1.0, f"made keys drove her {got['metres']:.1f} m and turned her {got['turn']:.1f}°")
    _check(got["as_driven"] and got["off"] < 0.05, f"the take plays {got['off']:.3f} m beside the drive")
    _check(got["back"] < 1e-6, "she did not go back to her place")
    return f"made keys: {got['metres']:.1f} m in {got['seconds']:.1f} s, {got['head'][0]} at the end, plays as driven"


stop("drive_ship", MOTION, "drive_sea", "Drive a ship along a line",
     "Press Build & play. The workboat gathers way, sails along the line in a wide bend and stops at its end. Her two propellers under the "
     "stern turn and steer, white water comes off them, and her wake lies in the bend behind her.",
     where=places.where("FRESING_PT_drive"), animation="She sails round", play=True, since="0.2.737", check=check_film, auto="clip", order=989.7)

stop("drive_ship_live", MOTION, "drive_sea", "Drive a ship yourself",
     "Press Drive it yourself… Hold the Up arrow: the lever goes ahead and stays there, she gathers way slowly. Left and right steer, "
     "Q and E push her sideways, A and D turn her where she lies, Space stops her and keeps her there. Enter keeps the drive, Esc "
     "throws it away.",
     where=places.where("FRESING_PT_drive"), shot="Tour: drive a ship", since="0.2.737", check=_check_live, order=989.8)


@tour_set("manoeuvres", "Ready manoeuvres of a ship", "test_thrusters.step", added="0.2.757", order=618.5)
def build_manoeuvres(b: Build):
    """Task 0843c: the workboat test model comes alongside a plain quay, goes clear of it and turns on the spot."""
    from mathutils import Matrix, Vector

    from .. import build, manoeuvres
    sc = b.scene
    _look("PRODUCT")
    a = manoeuvres.set_up_test(sc, build.model_roots(sc)[0])["animation"]
    _update()
    cam = _camera(b, "ISO", "Tour view", lens=28.0)
    at, look = Vector((175.0, 55.0, 42.0)), Vector((70.0, -15.0, 4.0))
    cam.matrix_world = Matrix.Translation(at) @ (look - at).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    cam.data.clip_end = 5000.0
    a.start_shot = _shot(b, "Tour: ready manoeuvres").name
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"


def check_alongside(scene) -> str:
    from .. import manoeuvres
    r = manoeuvres.test_check(scene)
    _check(0.0 < r["gap"] < 0.3, f"she lies {r['gap']:.2f} m off the quay")
    _check(abs(r["turned"] - 180.0) < 5.0, f"she turned {r['turned']:.0f}° instead of 180°")
    _check(not r["through"], "her line runs through " + ", ".join(r["through"]))
    return f"{100 * r['gap']:.0f} cm off the quay, then turned {r['turned']:.0f}° in {r['seconds']:.0f} s"


stop("ready_manoeuvres", MOTION, "manoeuvres", "Come alongside with one click",
     "Press Build & play. The workboat comes to the quay, lies along it, goes clear and turns round where she is. Then select her and press "
     "Ready manoeuvre… > Come alongside…, and click another place on the quay: she goes there next. Her line has points and dots you can drag.",
     where=places.where("FRESING_PT_drive"), animation="She comes alongside", play=True, since="0.2.757", check=check_alongside, auto="clip",
     order=989.85)
