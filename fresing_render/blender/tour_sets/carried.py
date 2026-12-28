"""Test tour set "carried": your model on a heavy transporter (task 0889d) – its build and its stops.

Two loads of the app's own, made and carried with the buttons' functions (``vehicle_supports_example.py``): a ship section on stools, and a transformer that is
taken away and left on stands."""

from __future__ import annotations

from ...core import places
from ..tour import Build, MOTION, _camera, _check, _shot, _update, stop, tour_set

FILM = "Transformer left on stands"


@tour_set("carried", "Your model on a heavy transporter", added="next", order=272)
def build_carried(b: Build):
    from .. import vehicle_supports_example as X
    a, _top = X.left_behind(b.scene, 0.0)
    a.name = FILM
    X.section(b.scene, 60.0)
    _update()
    for sid, name, look, at in (("carry_ship_section", "Section on stools view", (0, 60, 3.6), (19, 38, 4.5)), ("carry_and_leave", "Left on stands view", (13, 0, 1), (36, -28, 12))):
        cam = _camera(b, "ISO", name, lens=36.0)
        cam.matrix_world = X.view(look, at)
        shot = _shot(b, f"@{sid}")
        if sid == "carry_and_leave":
            a.start_shot = shot.name
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"


def _of(scene, kind: str):
    from .. import vehicle_supports as SU
    return next(t for t in SU.tops(scene) if kind in SU.load_of(scene, t).get(SU.OWN, ""))


def check_section(scene):
    from .. import vehicle_supports_example as X
    got = X.measure(scene, _of(scene, "ship_section"))
    _check(got["gap"] < .03, f"a stool ends {got['gap'] * 1000:.0f} mm under the hull")
    _check(got["lines"] >= 6 and not got["said"], f"{got['lines']} chains; {got['said']}")
    return f"{got['pieces']} supports to {got['gap'] * 1000:.0f} mm, {got['lines']} chains, about {got['tonnes']:.0f} t on a line"


def check_left(scene):
    from .. import transporter as T, vehicle_supports as SU, vehicle_supports_example as X
    top = _of(scene, "transformer")
    root, it = SU.load_of(scene, top), SU.item_of(scene, top)
    off = X.loose(scene, top)
    end, bed = root.matrix_world.translation.copy(), T.part_of(it.top, "body").matrix_world.translation.copy()
    scene.frame_set(1)
    went = end.x - root.matrix_world.translation.x
    _check(off < .002, f"the transformer moves {off * 1000:.1f} mm on its beams")
    _check(abs(went - 25) < .1, f"it went {went:.1f} m, not 25")
    _check(bed.x - end.x > 6, "the transporter did not drive out from under it")
    return f"it went {went:.1f} m, still on its beams to {off * 1000:.1f} mm, and stands by itself"


stop("carry_ship_section", MOTION, "carried", "A ship section on stools",
     "A made-up ship section stands on a heavy transporter of two trains: blue beams across, stools of steel and timber that end right under the hull, chains with red "
     "tensioners. The panel says what each line carries and shows the centre of gravity from above. Move a stool (G) and press Fit again: it reaches the hull there too.",
     where=places.where("FRESING_PT_vehicle_supports"), shot="@carry_ship_section", since="next", check=check_section, order=688)
stop("carry_and_leave", MOTION, "carried", "Taken away and left on stands",
     "Press Build & play. The transporter takes the transformer 25 m ahead, lowers its bed until the beams lie on the stands, the chains go off, and it drives out ahead. "
     "The transformer stays.",
     where=places.where("FRESING_PT_vehicle_supports"), animation=FILM, play=True, since="next", check=check_left, auto="clip", order=689)
