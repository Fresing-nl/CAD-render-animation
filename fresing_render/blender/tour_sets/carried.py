"""Test tour set "carried": your model on a heavy transporter (task 0889d) – its build and its stops.

Three loads of the app's own, made and carried with the buttons' functions (``vehicle_supports_example.py``): a ship section on stools, a separator whose supports were changed by hand, and a transformer that is
taken away and left on stands."""

from __future__ import annotations

from ...core import places
from ..tour import Build, MOTION, _camera, _check, _shot, _update, stop, tour_set

FILM = "Transformer left on stands"


@tour_set("carried", "Your model on a heavy transporter", added="next", order=271.5)
def build_carried(b: Build):
    from .. import vehicle_supports_example as X
    a, _top = X.left_behind(b.scene, 0.0)
    a.name = FILM
    X.section(b.scene, 60.0)
    X.by_hand(b.scene, 110.0)
    from .. import dunnage
    dunnage.example(b.scene)
    _update()
    for sid, name, look, at in (("loose_supports", "Pipe on timber", (8.4, 170, 1.2), (13, 164, 2.8)), ("carry_by_hand", "Changed by hand view", (-2, 110, 2.6), (-16, 96, 4.2)), ("carry_ship_section", "Section on stools view", (0, 60, 3.6), (19, 38, 4.5)), ("carry_and_leave", "Left on stands view", (13, 0, 1), (36, -28, 12))):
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


def check_by_hand(scene):
    from .. import vehicle_supports as SU, vehicle_supports_example as X
    top = _of(scene, "separator")
    got = X.measure(scene, top)
    rows = [q for _t, _o, q in SU.listed(top)]
    _check(got["gap"] < .03 and not got["said"], f"a stool ends {got['gap'] * 1000:.0f} mm under the drum; {got['said']}")
    mine = [q for q in rows if q["mine"]]
    _check(len(mine) >= 5 and any(q["kind"] == "cradle" for q in mine) and any(q["size"]["body"] == "blocks" for q in mine), f"{len(mine)} changed by hand")
    t = sum(q["share"] for q in rows if q["kind"] not in ("cross", "along"))
    _check(abs(t - SU.kept(top)["tonnes"]) < 1.0, f"the supports carry {t:.0f} t of {SU.kept(top)['tonnes']:.0f}")
    return f"{len(mine)} of {len(rows)} supports are the user's own; together they carry {t:.0f} t"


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
     "tensioners. The panel says what each line carries and shows the centre of gravity from above. Click a stool, press G and move the mouse: its height follows the hull.",
     where=places.where("FRESING_PT_vehicle_supports"), shot="@carry_ship_section", since="next", check=check_section, order=688.2)
stop("carry_by_hand", MOTION, "carried", "Supports changed by hand",
     "A made-up separator. The app proposed beams, stools and a saddle; then one beam was moved with its stools, one made longer, a stack of timber blocks added and the "
     "saddle changed to a yellow steel cradle. The list in the panel marks them (yours) and says how many tonnes stand on each. 'Automatic again' brings the app's proposal back.",
     where=places.where("FRESING_PT_vehicle_supports"), shot="@carry_by_hand", since="next", check=check_by_hand, order=688.5)
stop("carry_and_leave", MOTION, "carried", "Taken away and left on stands",
     "Press Build & play. The transporter takes the transformer 25 m ahead, lowers its bed until the beams lie on the stands, the chains go off, and it drives out ahead. "
     "The transformer stays.",
     where=places.where("FRESING_PT_vehicle_supports"), animation=FILM, play=True, since="next", check=check_left, auto="clip", order=688.9)

def check_loose(scene):
    from .. import dunnage
    seats = [o for o in scene.objects if dunnage.CHOICE in o]
    _check(len(seats) == 2 and all("30 t on" in o[dunnage.NOTE] for o in seats), "The two timber seats must share 60 t")
    return seats[0][dunnage.NOTE]


stop("loose_supports", MOTION, "carried", "A pipe on notched timber",
     "Two timber beams fit the curve of a pipe without a transporter. Select a beam to see its estimated pressure. Try Edit to change the notch to a V.",
     where=places.where("FRESING_PT_vehicle_supports"), shot="@loose_supports", since="next", check=check_loose, order=688.7)
