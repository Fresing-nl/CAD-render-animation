"""Test tour set "transporters": modular transporters at work (task 0889c) – its build and its stops.

Three yards made in code with the panel's own functions (``transporter_example.py``, shared with the PC check and the tests): under a steel
section and round a corner, over a ramp onto a barge, two under one long tank."""

from __future__ import annotations

from ...core import places
from ..tour import Build, MOTION, _camera, _check, _shot, _update, stop, tour_set

FILMS = {"yard": ("transporter_corner", "Section round a corner", 0.0, (11.0, 7.0, 1.0), (46.0, -24.0, 19.0)), "quay": ("transporter_barge", "Onto the barge", -80.0, (14.0, 0.0, .5), (20.0, -34.0, 15.0)),
         "long": ("transporter_long", "Long tank round a corner", 90.0, (28.0, 16.0, 1.0), (82.0, -26.0, 36.0))}


@tour_set("transporters", "Modular transporters at work", added="0.2.703", changed="0.2.737", order=271)
def build_transporters(b: Build):
    from mathutils import Vector

    from .. import transporter_example as X
    for what, (sid, name, y, look, at) in FILMS.items():
        a, _it, _load = getattr(X, what)(b.scene, y=y)
        _update()
        cam = _camera(b, "ISO", f"{name} view", lens=36.0)
        look, at = Vector(look) + Vector((0, y, 0)), Vector(at) + Vector((0, y, 0))
        m = (look - at).to_track_quat("-Z", "Y").to_matrix().to_4x4()
        m.translation = at
        cam.matrix_world = m
        a.start_shot = _shot(b, f"@{sid}").name
        a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"


def check_film(scene, what: str, up: float, went: float):
    """The film as it is built now, measured."""
    from .. import transporter as T, transporter_example as X
    it = [it for it in T.items(scene) if T.loads(scene, it)][list(FILMS).index(what)]
    got = X.measure(scene, it, T.loads(scene, it)[0])
    _check(got["lean"] < .02, f"the load leans {got['lean']:.2f}°: it should stay level")
    _check(got.get("slide", 9) < .5, f"a wheel slides {got.get('slide', 9):.2f}°: at most 0.5°")
    _check(got.get("hangs", 9) < .001, f"a wheel pair hangs {got.get('hangs', 9) * 1000:.0f} mm above the ground")
    _check(got["up"] > up and got["went"] > went, f"the load went {got['went']:.1f} m and rose {got['up'] * 1000:.0f} mm")
    return f"the load went {got['went']:.1f} m, stayed level to {got['lean']:.2f}°, wheels roll to {got['slide']:.2f}°"


def check_long(scene):
    """The same for the two under the tank, and that they go back in the end without coming nearer to each other."""
    from mathutils import Vector

    from .. import transporter as T
    said = check_film(scene, "long", .14, 50.0)
    one = next(it for it in T.items(scene) if it.name == "Front transporter")
    two = next(it for it in T.items(scene) if it.with_ == one.name)
    keep, ways, apart = scene.frame_current, [], []
    for f in (scene.frame_end, scene.frame_end - 10 * scene.render.fps, 1):
        scene.frame_set(f)
        P = [(q.top.matrix_world @ Vector((*T.machine(q.top)[1].middle, 0.0))).xy for q in (one, two)]
        ways.append(P[0])
        apart.append((P[0] - P[1]).length)
    scene.frame_set(scene.frame_end)
    looks = one.top.matrix_world.to_3x3().col[0].xy.copy()
    scene.frame_set(keep)
    _check((ways[0] - ways[1]).dot(looks) < -1.0, "the two do not drive back at the end")
    _check(max(apart) - min(apart) < .005, f"the two come {1000 * (max(apart) - min(apart)):.0f} mm nearer to each other")
    return said + ", both back at the end"


stop("transporter_corner", MOTION, "transporters", "A transporter rounds a corner",
     "Press Build & play. The transporter lowers its bed, drives under the red section on its yellow stands, lifts it 15 cm, takes it round "
     "the corner with every wheel pair steered to its own angle, sets it down on the stands there and drives out.",
     where=places.where("FRESING_PT_transporters"), animation=FILMS["yard"][1], play=True, since="0.2.703",
     check=lambda scene: check_film(scene, "yard", .14, 25.0), auto="clip", order=685)
stop("transporter_barge", MOTION, "transporters", "Over a ramp onto a barge",
     "Press Build & play. The transporter drives over the steel ramp onto the barge. The barge goes down 12 cm as the lines come on, the "
     "ramp follows, every arm finds its height and the load stays level.",
     where=places.where("FRESING_PT_transporters"), animation=FILMS["quay"][1], play=True, since="0.2.703",
     check=lambda scene: check_film(scene, "quay", -.2, 40.0), auto="clip", order=686)
stop("transporter_long", MOTION, "transporters", "Two transporters under one tank",
     "Press Build & play. The front transporter lifts and leads, the rear one keeps its distance and follows on the same way; the tank lies on "
     "both and turns with them round the corner. At the end they drive 14 m back: now the rear one leads and the front one follows, and the "
     "tank stays level on both.",
     where=places.where("FRESING_PT_transporters"), animation=FILMS["long"][1], play=True, since="0.2.703",
     check=lambda scene: check_long(scene), auto="clip", order=687)
