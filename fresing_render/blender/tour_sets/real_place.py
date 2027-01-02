"""Test tour set "real_place": a real place made from a map – its build and its stop.

Task 0863c (one file per set, task 0585d3): the invented village that ships with the app, made as the page "Real place" makes
it (``ops_real_place.set_up_test``, shared with the PC check's maker.real_place), the test crane on its meadow. No network."""

from __future__ import annotations

from ..tour import ALL, Build, LOOK, _shot, stop, tour_set


@tour_set("real_place", "A real place from a map", "test_crane_a.step", added="0.2.747", changed="0.2.761", order=498.5)
def build_real_place(b: Build):
    from .. import ops_extras, ops_real_place
    ops_real_place.set_up_test(b.scene, far=True)
    b.scene.camera = ops_real_place.test_camera(b.scene, "Tour real place")
    _shot(b, "@real_place")
    _shot(b, "@check_street")
    _shot(b, "@world_ai")
    _shot(b, "@world_plot")
    _shot(b, "@world_handoff")
    b.scene.camera = ops_real_place.far_camera(b.scene, "Tour far land")
    _shot(b, "@real_place_far")
    ops_extras.test_camera(b.scene, "Tour gardens")
    _shot(b, "@real_place_pieces")


def _check_far(scene):
    from .. import ops_real_place
    return ops_real_place.check_far(scene)


def _check_place(scene):
    from .. import ops_real_place
    return ops_real_place.check_test(scene)


stop("real_place", LOOK, "real_place", "A real place, made from a map",
     "From the end of a meadow: the test crane on the grass, brick houses with tiled roofs along a street behind it, more "
     "streets with crossings further on, bushes and trees. The village is invented; it was made from a map file the way "
     "Real place makes one from a link. At the top left of the picture a small line names OpenStreetMap: the app writes it "
     "into every picture of such a place. Open Fresing > Surroundings maker…, Outdoor, and press Real place… in step 1: "
     "Show the map draws the village from above with the green square on it; drag a side of the square. Back to 3D shows "
     "the village again. Click where the machine goes puts the crane anywhere on the ground.",
     where="Fresing > Surroundings maker… (Outdoor > 1 > Real place…)", since="0.2.747", check=_check_place, models=ALL,
     order=296.95)

stop("real_place_far", LOOK, "real_place", "The far land behind a real place",
     "From above the village: behind the last houses the land goes on, fields, woods with trees along their borders, a lake to the "
     "left, a town and mountains with snow in the haze. No edge and no gap where the square ends. This far land is invented too. Click on a "
     "hill: nothing is picked. Open Fresing > Surroundings maker…, Outdoor, Real place…: box 6 The far land has the tick "
     "Land to the horizon; take it off and the ground ends at the square (Ctrl+Z brings the far land back).",
     where="Fresing > Surroundings maker… (Outdoor > 1 > Real place… > 6 The far land)", since="0.2.747", check=_check_far, models=ALL,
     order=296.96)

def _check_pieces(scene):
    from .. import ops_extras
    return ops_extras.check_test(scene)


stop("real_place_pieces", LOOK, "real_place", "Gardens and fences of the houses",
     "The back of a row of brick houses: lawns with a clipped hedge or a low wooden fence, slab paths to the doors, a small shed "
     "here and there. The map does not know gardens: they are a guess and can be switched off. On the page Real place open the "
     "fold Bridges, quays, fences, gardens, press Click a piece in the view and click a hedge: its name shows on the page. Change… "
     "has 38 kinds of fences, walls and hedges, and Age from new to neglected: make it a dry stone wall at 0.8. Remove takes it "
     "away, Ctrl+Z brings it back.",
     where="Fresing > Surroundings maker… (Outdoor > 1 > Real place… > Bridges, quays, fences, gardens)", since="0.2.750",
     check=_check_pieces, models=ALL, order=296.97)


def _check_street(scene):
    from .. import street_fronts
    street = street_fronts.Street(scene)
    return "First front on the street · " + street.current.piece.words


stop("check_street", LOOK, "real_place", "Check this street",
     "In Real place… press Check this street. Change the door and window counts. The drawing changes as you go. "
     "Move to the next house with the right arrow. Esc drops the drafts. No picture or link is needed.",
     where="Fresing > Surroundings maker… (Outdoor > Real place… > Check this street)", since="0.2.761",
     check=_check_street, models=ALL, order=296.975)


def _check_world(scene):
    from .. import world_ai
    if not world_ai.available(scene):
        raise RuntimeError("The houses have no names for the cards")
    return "The village is ready for Try one house"


stop("world_ai", LOOK, "real_place", "Improve a house on the map",
     "On the Real place page under Improve with AI… press Try one house. A number appears on a house in the village. "
     "Move the mouse over it to find its card in Review > Changes > Proposed. Click Before and after to see the two wall colours. "
     "Accept the change and go back to Improve with AI…. Take back this run brings the old walls back. "
     "This example works without an AI app or a network connection.",
     where="Fresing > Surroundings maker… (Outdoor > 1 > Real place… > Improve with AI…)", since="0.2.759",
     check=_check_world, models=ALL, order=296.98)


stop("world_plot", LOOK, "real_place", "Change a plot by hand",
     "In Improve with AI… press Change by hand… under Proposals. Pick Move house and search Piece for a house. "
     "Read the metres from the original position. A positive number moves it away from the street. "
     "Try the choices for a driveway and a hedge, then cancel to leave this village as it is.",
     where="Fresing > Surroundings maker… (Outdoor > Real place… > Improve with AI…)", since="0.2.761",
     check=_check_world, models=ALL, order=296.985)


def _check_handoff(scene):
    from .. import make_place, world_handoff
    _check_world(scene)
    st = world_handoff.page(scene, make_place.made(scene)["world"])
    if not st["wish"]:
        raise RuntimeError("The page has no wish")
    return "The wish is ready. Nothing has been sent."


stop("world_handoff", LOOK, "real_place", "Improve with AI",
     "In Real place… press Improve with AI… and Write a wish. Choose Text only on this invented village. "
     "Press Copy for your AI… and choose a folder. The new folder holds wish.txt and place.json, with no pictures. "
     "Try one house shows how an answer comes back. Click More like this and Skip. Look again… puts your example "
     "in a fresh folder. You can try all of this without sending anything.",
     where="Fresing > Surroundings maker… (Outdoor > Real place… > Improve with AI…)", since="0.2.759",
     check=_check_handoff, models=ALL, order=296.99)
