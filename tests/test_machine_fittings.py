"""Task 0908b round 3 (the owner: "the railing doesn't properly sit on top of the box, and some clipping"): on every excavator and machine each rail foot, step
and bracket touches what holds it, and goes through nothing."""
import pytest

pytest.importorskip("bpy")

import machine_hits as H                                                 # noqa: E402
from fresing_render.core import vehicles as V                           # noqa: E402
from fresing_render.core.vehicles import kit, machine_frame as F      # noqa: E402

# found by this test in machines of other tasks, 28 Dec 2026 (told to the lead; a machine that is mended leaves this list)
KNOWN = {"machine_forklift": {"STEP HANGER / nothing"}, "machine_scissor": {"LADDER / nothing", "RAILING / TOE BOARD"}}


@pytest.mark.parametrize("design", [d.id for d in F.designs()])
def test_what_one_stands_on_and_holds_on_to_is_fixed_to_the_machine(design):
    d = V.design(design)
    got = H.fittings(F.FRAME.layout(V.new(d.kind, design=d.id)))
    assert [g for g in got if g[0] not in KNOWN.get(design, ())] == []
    assert {g[0] for g in got} == KNOWN.get(design, set()), "mended: take it out of KNOWN"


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
