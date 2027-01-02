"""Task 0908b round 3 (the owner: "the railing doesn't properly sit on top of the box, and some clipping"): on every excavator and machine each rail foot, step
and bracket touches what holds it, and goes through nothing."""

SECS = 72      # until a run has recorded it (task 1022)
import pytest

pytest.importorskip("bpy")

import machine_hits as H                                                 # noqa: E402
from fresing_render.core import vehicles as V                           # noqa: E402
from fresing_render.core.vehicles import kit, machine_frame as F      # noqa: E402

def check_fittings(name, known):
    d = V.design("machine_" + name)
    got = H.fittings(F.FRAME.layout(V.new(d.kind, design=d.id)))
    contacts = {}
    for pair, depth, _at in got:
        contacts.setdefault(pair, []).append(depth)
    assert sorted((pair, max(ds), len(ds)) for pair, ds in contacts.items()) == known, got


@pytest.mark.parametrize("name", ("excavator", "walker", "digger", "wheel_loader", "rope_crawler"))
def test_what_one_stands_on_and_holds_on_to_is_fixed_to_the_machine(name):
    check_fittings(name, [])


def test_it_finds_a_rail_in_the_air_and_one_in_a_box(monkeypatch):
    """The two faults of the owner's picture, made on purpose."""
    lay = F.FRAME.layout(V.new(V.design("machine_excavator").kind, design="machine_excavator"))
    real = H.M.model_of

    def moved(by):
        def model_of(pc, *a):
            m = real(pc, *a)
            return kit.Model([p.moved(t=(0, 0, by)) if p.name == "RAIL FOOT" else p for p in m.parts])
        return model_of
    for by, word in ((.006, "RAIL FOOT / nothing"), (-.007, "RAIL FOOT / ")):
        monkeypatch.setattr(H.M, "model_of", moved(by))
        got = {g[0] for g in H.fittings(lay)}
        assert any(g.startswith(word) and (by > 0 or not g.endswith("nothing")) for g in got), (by, got)
