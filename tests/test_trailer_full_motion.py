"""Travel requested by hand in Blender on the two Full trailers (1042a)."""

SECS = 57      # until a run has recorded it (task 1022)
import pytest

pytest.importorskip("bpy")
from test_vehicle_moves import VM, addon, apart, places, scene  # noqa: E402,F401
from test_trailer_full import sample, V  # noqa: E402


@pytest.mark.parametrize("low", [True, False])
def test_full_sliders(scene, low):  # noqa: F811
    from fresing_render.blender import vehicles as B
    sp = V.change(sample(low), quality="full")
    top = B.add(scene, sp, (0, 0, 0), 0, parts=True, lights=False)
    before = places(scene)
    rig = VM.make(scene, top)
    got = dict(VM.moves_of(scene, rig))
    assert len(got) <= 14
    for name in (("locker", "neck") if low else ("slide_left", "slide_roof", "rear_doors", "pallet_left")):
        m = got[name]
        m.position = 100
        assert apart(before, places(scene)) > .01
        m.position = 0
        assert apart(before, places(scene)) < .001
