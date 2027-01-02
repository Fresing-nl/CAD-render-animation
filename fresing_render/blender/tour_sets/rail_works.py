"""Test tour set "rail_works": a tunnel, a bridge over a street and a steel bridge over a hollow on one railway track (task 0904g) – its build and its stop.

``maker_rail_works.example`` beside the test crane on its terrain, shared with the PC check's scene.rail_works and the guide's picture."""

from __future__ import annotations

from ..tour import ALL, Build, LOOK, _shot, stop, tour_set


@tour_set("rail_works", "Railway bridges and tunnels", "test_crane_a.step", added="0.2.741", changed="0.2.759", order=498.85)
def build_rail_works(b: Build):
    from .. import cameras, maker_rail_works as K
    K.example(b.scene)
    b.scene.camera = cameras.add_camera(b.scene, "HIGH", 35.0, "Tour railway bridges", points=K.example_view(b.scene))
    _shot(b, "@rail_works")


def _check(scene):
    from .. import maker_rail_works as K
    return K.check_example(scene)


stop("rail_works", LOOK, "rail_works", "A railway bridge and a tunnel",
     "A railway comes out of a hill through a portal, runs on a dam and crosses a street on a concrete bridge; further on two steel beams carry it over a "
     "hollow. The street passes under the bridge without a bump, and you can look into the tunnel. Open Fresing > Surroundings maker…, Outdoor, step 10 "
     "Railway tracks. Click the bridge in the view: two squares show its ends. Drag one along the track. Then pick another picture under Bridges, tunnels, "
     "walls and more, press Put it on a track and click on the track. Ctrl+Z takes every change back.",
     where="Fresing > Surroundings maker… (Outdoor > 10 Railway tracks)", since="0.2.741", check=_check, models=ALL, order=296.985)

stop("rail_work_kinds", LOOK, "rail_works", "Which railway bridge fits here?",
     "There are 17 kinds of bridge and 8 kinds of tunnel mouth. Open Fresing > Surroundings maker…, Outdoor, step 10 Railway tracks. Under Bridges, tunnels, "
     "walls and more leave The one that fits, press Put it on a track and click on the track: the app looks at what lies there and says why it chose that bridge. "
     "Click the concrete bridge in the view and click its picture on the page: pick another kind. One that cannot carry the distance is not taken, and the page "
     "says why. Then try Few, Usual and Many, and the age beside it. Click the tunnel: the two lists beside each other change its two mouths. Ctrl+Z takes every "
     "change back.",
     where="Fresing > Surroundings maker… (Outdoor > 10 Railway tracks)", since="0.2.759", shot="A railway bridge and a tunnel", check=_check, models=ALL, order=296.986)
