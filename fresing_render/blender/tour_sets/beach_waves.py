"""Test tour set "beach_waves": waves that break on a beach and leave it wet (task 0842c) – its build and its stop. The scene is
``shore_example.set_up``'s, shared with the PC check's scene.beach_waves."""

from __future__ import annotations

from ..tour import ALL, Build, LOOK, _shot, stop, tour_set


@tour_set("beach_waves", "Waves on a beach", "test_crane_a.step", added="0.2.709", order=498.7)
def build_beach_waves(b: Build):
    """A North Sea on a beach of sand with a strip of gravel and rocks beside it, looked at along the water's edge."""
    from .. import shore_example as X
    X.set_up(b.scene)
    b.scene.camera = X.camera(b.scene, "Tour beach waves")
    _shot(b, "@beach_waves")


def _check_beach_waves(scene):
    from .. import shore_example as X
    return X.check(scene)


stop("beach_waves", LOOK, "beach_waves", "A beach",
     "Along the water's edge: the waves break, run up the beach and slide back. The sand is dark where the last waves "
     "were, shines while the water still stands on it and gets pale higher up, where no wave came. The dark gravel "
     "behind it lets the water sink in at once; the rocks stay wet and shine longer. Press Space in the 3D view (Material "
     "preview or Rendered) to see it move; with waves the view is slow, a video is not. Then draw with a "
     "Raise brush in the water (Fresing > Surroundings maker…, Outdoor, 2 Shape): the view says \"Waves on the shore are "
     "being worked out\", and after some seconds the waves go round the new sand. A stroke on the dry land behind the "
     "dunes says nothing.",
     where="5 Scene & Render > Background & surroundings (Sea), on Fresing > Surroundings maker… (Outdoor > 1 Ground area > Beach…)",
     since="0.2.709", check=_check_beach_waves, models=ALL, order=296.97)
