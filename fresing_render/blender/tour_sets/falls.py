"""Test tour set "falls": a waterfall and a weir on a stream behind the crane – its build and its stop (task 0850b).

The stream is ``ops_maker_falls.set_up_test``'s, the same as the PC check's scene.falling_water."""

from __future__ import annotations

from ..tour import Build, LOOK, _shot, stop, tour_set


@tour_set("falls", "Falling water", "test_crane_a.step", added="0.2.750", order=497.7)
def build_falls(b: Build):
    """The test crane beside a slope with a stream: a waterfall of 2 m, 24 m further down a weir of 1 m; the camera on the
    bank between them, looking up at the waterfall."""
    import numpy as np

    from .. import cameras, ops_maker_falls as OF
    first, _second = OF.set_up_test(b.scene)
    f = first.fall
    cam = cameras.add_camera(b.scene, "HIGH", 30.0, "Tour falling water",
                             points=np.array([(f.x - 4.0, f.y - 4.0, f.bottom), (f.x + 8.0, f.y + 4.0, f.top + 1.0)]))
    OF.look_up_the_stream(cam, first)
    OF.pick(b.scene, first)
    _shot(b, "@falling_water")


def _check_falls(scene):
    from .. import ops_maker_falls as OF
    return OF.check_text(scene)


stop("falling_water", LOOK, "falls", "A waterfall and a weir",
     "A stream that falls 2 m over a ledge of dark, wet rock: the water tears into white ropes and drops on the way down, "
     "the foot boils and throws up mist, and the foam drifts off with the stream. Press Space: it all moves, at any "
     "frame, with nothing to work out first. Open Fresing > Surroundings maker…, Outdoor, step 7 Water, and pick river 1: "
     "its two drops are listed. Click Weir or Rapid instead, or Little and Flood behind Water; each click takes a few "
     "seconds, and Ctrl+Z takes it back. In the view a blue mark stands over each drop; a click on it picks that drop. "
     "Make a drop puts another one where you click on the stream.",
     where="Fresing > Surroundings maker… (Outdoor > 7 Water)", since="0.2.750", check=_check_falls, order=296.95)
