"""Task 0962, the independent tester's lifts: what the load stands on changed after Propose, and Check must say so – and say
nothing where it still stands. Written by someone who did not write the code. Invented shapes only. Blender as a Python module."""

from __future__ import annotations

import os
import sys

import pytest

bpy = pytest.importorskip("bpy")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_lifting_ground_independent as G  # noqa: E402
import test_lifting_rigging as T  # noqa: E402

registered = T.registered


def _ground(lift):
    from fresing_render.blender import lifting_path as LP
    return next((r for r in LP.check(lift.sc)["rows"] if r["id"] == "GND"), None)


def _proposed(make):
    from fresing_render.blender import animation
    lift, p = make()
    lift.propose(p)
    animation.clear_keys(lift.sc)
    T._update()
    return lift


def _keys(lift, first, last):
    """The bed moves by keys of the user's own (no step of 6 Animation): this much off its place at the first / last frame."""
    bed, z = lift.env[0], lift.env[0].location.z
    for frame, dz in ((lift.end, last), (1, first)):
        bed.location.z = z + dz
        bed.keyframe_insert("location", frame=frame)
    lift.sc.frame_set(1)
    T._update()


def _held():
    """A beam 1 m up, held by its side in a machine."""
    return G.Lift([("Beam", G.box(3, 0.5, 0.6))], (6, 0, 1.0), [(-1, 0, 0.6), (1, 0, 0.6)], 3.2, mass=4,
                  sling="builtin:WR-2L-20", env=[("CLAMP", G.box(4, 0.3, 3), (6, 0.4, 0))]), (-6, 1, 0)


def test_a_bed_that_sinks_by_its_own_keys_is_red(registered):
    lift = _proposed(G.cad_beam_onto_a_bed)
    _keys(lift, 0.0, -0.6)
    row = _ground(lift)                                    # at the last frame the beam is 0.60 m over the bed
    assert row is not None and "0.60 m above" in row["value"], row


def test_a_bed_that_comes_up_in_time_by_its_own_keys_is_not_red(registered):
    lift = _proposed(G.cad_beam_onto_a_bed)
    _keys(lift, -0.6, 0.0)
    assert _ground(lift) is None                           # at the last frame the beam lies on the bed


def test_the_machine_that_held_the_load_is_gone(registered):
    lift = _proposed(_held)
    assert _ground(lift) is None
    from fresing_render.blender import animation
    animation.clear_keys(lift.sc)
    bpy.data.objects.remove(lift.env.pop())
    T._update()
    row = _ground(lift)                                    # the beam starts 1 m over the ground, held by nothing
    assert row is not None and row["t"] == 1.0, row


def test_a_bed_under_a_load_that_was_held_carries_it(registered):
    lift = _proposed(_held)
    G.mesh_ob(lift.sc, "BED", G.box(4, 3, 1.0), (6, 0, 0))
    T._update()
    assert _ground(lift) is None                           # its top touches the beam's underside


@pytest.mark.parametrize("high", [0.5, 2.6])
def test_a_box_left_on_the_landing_spot(registered, high):
    from fresing_render.core import lifting as CL
    from fresing_render.blender import lifting_path as LP
    lift = _proposed(G.cad_beam_off_a_bed)
    G.mesh_ob(lift.sc, "HUT", G.box(3, 3, high), (-6, 1, 0))
    T._update()
    rows = {r["id"]: r for r in LP.check(lift.sc)["rows"]}  # the beam (0.6 m high) ends inside the box
    assert rows["CLR"]["status"] == CL.RED, rows["CLR"]
    if high < 0.6:                                         # (one taller than the load: the clearance alone says it)
        assert "HUT" in rows["GND"]["words"], rows


def test_the_same_sentence_is_said_once(registered):
    lift = _proposed(G.cad_beam_onto_a_bed)
    lift.env[0].location.z -= 0.4
    T._update()
    _ground(lift)
    lift.sc.frame_set(lift.sc.frame_end)                   # Check once more with the last frame shown
    T._update()
    assert _ground(lift)["words"].count("0.40 m above") == 1


def test_a_modifier_that_lowers_the_bed_is_red(registered):
    lift = _proposed(G.cad_beam_onto_a_bed)
    m = lift.env[0].modifiers.new("D", "DISPLACE")
    m.direction, m.strength, m.mid_level = "Z", -0.4, 0.0
    T._update()
    assert "0.40 m above" in _ground(lift)["value"]
