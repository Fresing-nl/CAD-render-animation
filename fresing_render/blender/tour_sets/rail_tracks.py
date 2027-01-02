"""Test tour set "rail_tracks": a main line, a yard and a street across it (task 0904c) – its build and its stop.

``maker_rails.example`` beside the test crane on its terrain, shared with the PC check's scene.rail_tracks and the guide's picture."""

from __future__ import annotations

from ..tour import ALL, Build, LOOK, _shot, stop, tour_set


@tour_set("rail_tracks", "Railway tracks", "test_crane_a.step", added="0.2.737", changed="next", order=498.8)
def build_rail_tracks(b: Build):
    from .. import cameras, maker_rails as M
    M.example(b.scene)
    b.scene.camera = cameras.add_camera(b.scene, "HIGH", 35.0, "Tour railway tracks", points=M.example_view(b.scene))
    _shot(b, "@rail_tracks")


def _check(scene):
    from .. import maker_rails as M
    return M.check_example(scene)


stop("rail_tracks", LOOK, "rail_tracks", "Railway tracks, a yard",
     "Two tracks of a main line on concrete sleepers in grey stones, shiny on top. Behind them a yard of four tracks that leave the line one after the "
     "other. A street with cycle paths comes from both sides and stops at the stones. No grass shows between the sleepers. Open Fresing > "
     "Surroundings maker…, Outdoor, step 10 Railway tracks. Click a track in the view: its points show. Drag one, then press Draw a track, click on a "
     "track, click twice more beside it and press Enter: a turnout lies where it leaves. Pick another Country, for example the United States: sleepers, machine and stones change. "
     "Select one track, choose Germany under Line equipment and press This line. Look at its signals and masts. All lines applies the choice across the railway. Ctrl+Z takes each change back.",
     where="Fresing > Surroundings maker… (Outdoor > 10 Railway tracks)", since="0.2.737", check=_check, models=ALL, order=296.98)
