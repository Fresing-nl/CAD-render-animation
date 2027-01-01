"""0978a – independent checks for lifting calculations missed by nearby tests."""

import math

import numpy as np
import pytest

from fresing_render.core import crane_lift, lifting, lifting_hoist, lifting_reeve, sling_standard, swing
from fresing_render.core import lifting_sea, lifting_ship, workshop_crane

G = 9.80665  # N/kg


def test_translated_diagonal_lift_has_no_side_offset():
    # The span (3, 4) is 5 m. The hook is 2 m along it and 4 m up.
    # Moments about B give A 3/5 of the weight, and B takes the rest.
    r = lifting.two_leg(1000, (2, -1, 0), (5, 3, 0), (3.2, 0.6, 4), leg_wll=800)
    ta = 600 * G * math.sqrt(4**2 + 2**2) / 4
    tb = 400 * G * 5 / 4
    assert r.details["force"] == pytest.approx([ta, tb])
    assert r.use == pytest.approx(ta / (800 * G))
    assert not r.notes


def test_one_unrated_leg_makes_the_whole_assembly_red():
    # Two legs at 45 degrees or less, one at atan(2/1) > 60 degrees.
    # All forces are small compared with the WLL, only the angle rules it out.
    r = lifting.multi_leg(100, [(2, 0, 0), (-0.5, 0.5, 0), (-0.5, -0.5, 0)],
                          (0, 0, 1), leg_wll=1000)
    assert r.value == pytest.approx(50 * G * math.sqrt(5))
    assert r.status == "red"
    assert r.parts[1].limit is None


def test_off_the_hinge_the_vertical_component_carries_all_the_weight():
    r = lifting.upending([(800, 2), (400, 5)], 6, 70, rope=(3, 4), off_hinge=True, capacity=1400)
    # A 3:4:5 rope gives only 4/5 of its tension upwards.
    assert r.value == pytest.approx(1200 * G * 5 / 4)
    assert r.use == pytest.approx(1500 / 1400)
    assert r.status == "red"


def test_two_falls_share_the_load_but_the_sheaves_lose_force():
    r = lifting.hoist_line_pull(4000, 2, max_line_pull=2200, k=1.1)
    # Each sheave divides the pull by 1.1. Together the falls carry 4000 kg.
    pull = 4000 / (1 / 1.1 + 1 / 1.1**2)
    assert r.details["ideal"] == 2000
    assert r.value == pytest.approx(pull)
    assert r.use == pytest.approx(pull / 2200)
    assert r.status == "red"


def test_largest_rope_angle_and_largest_use_are_on_different_axes():
    r = lifting.rope_lean(4, 3, off_limit=8, side_limit=2, rope=10)
    assert r.value == 4
    assert r.parts[0].use == pytest.approx(4 / 8)
    assert r.use == pytest.approx(3 / 2)
    assert r.status == "red"


def test_hook_motion_and_stroke_are_independent_limits():
    r = lifting.left_at_hook(0.3, 0.5, tip=1, travel=1.5, stroke=4, passive=True,
                             load=7000, load_range=(5000, 9000))
    assert r.parts[0].use == pytest.approx(0.3 / 0.5)
    assert r.parts[1].limit == 2  # 4 m end to end, 2 m each way
    assert r.use == pytest.approx(1.5 / 2)


def test_period_warning_names_the_corresponding_rope_lengths():
    # 5 s and 10 s with a 20% margin give 4 s through 12 s.
    r = lifting.swing_in_step(10, {"roll": 5, "pitch": 10}, margin=0.2)
    assert r.status == "amber"
    assert r.details["ropes"] == pytest.approx([G * (t / (2 * math.pi))**2 for t in (4, 12)])


def test_hand_chain_work_and_load_chain_pitch():
    h = lifting_hoist.Hoist("CH-5", (0, 0, 5))
    # CH-5 has 10 mm links at 3 diameters pitch, and takes 39 daN at 75% efficiency.
    assert h.pitch() == pytest.approx(30 / 1000)
    assert h.chains(0.7)["hand_run"] == pytest.approx(5000 * G * 0.7 / (390 * 0.75))


def test_a_clamp_can_carry_exactly_its_rating():
    # The 1 t clamp fits 75–230 mm. One more kg needs the next size.
    assert lifting_hoist.clamp_for(1000, 100) == ("BC-1", [])
    assert lifting_hoist.clamp_for(1001, 100) == ("BC-2", [])


def test_two_ropes_run_on_opposite_sides_of_the_head():
    r = lifting_reeve.from_data(dict(head_r=250, block_r=180, rope_d=20, ropes=2), 8)
    assert r.head_r == pytest.approx(250 / 1000)
    assert r.rope_d == pytest.approx(20 / 1000)
    # 2.5 diameters = 50 mm pitch. Each rope has four falls, with two head sheaves.
    assert r.head_pitch == pytest.approx(0.05)
    assert lifting_reeve.rope_ys(r, r.head, r.head_pitch, 0) == pytest.approx([-0.025, -0.075])
    assert lifting_reeve.rope_ys(r, r.head, r.head_pitch, 1) == pytest.approx([0.025, 0.075])
    assert lifting_reeve.payout(r.falls, 0.75) == pytest.approx(4 * 0.75)


def test_single_rope_centres_and_top_tangent():
    assert lifting_reeve.ys(3, 0.06) == pytest.approx([-0.06, 0, 0.06])
    # Point two radii away on +x. The upper tangent has cos(theta) = 1/2.
    assert lifting_reeve.tangent_out(0.3, (0.6, 0)) == pytest.approx(math.pi / 3)


def test_between_sling_rows_the_width_is_still_in_mm():
    # Halfway between the built-in 2 t and 3 t rows, one strand for a round sling.
    assert sling_standard.look("web_sling", {"wll": 2.5})["width"] == pytest.approx((60 + 90) / 2)
    assert sling_standard.look("round_sling", {"wll": 2.5})["width"] == pytest.approx((50 + 60) / 2)


def test_dark_sling_colour_uses_the_linear_part_of_srgb():
    # 10/255 is just below the sRGB knee (0.04045).
    assert sling_standard.linear("#0A0000") == pytest.approx((10 / 255 / 12.92, 0, 0))


def test_only_a_speed_above_the_jump_threshold_resets_the_swing():
    # Neighbouring speeds are 1 m/s, so the threshold is 5 * 1 + 6 = 11 m/s.
    p = np.zeros((4, 3))
    p[:, 0] = [0, 1, 12, 13]
    assert swing.jumps(p, 1) == []
    p[2:, 0] += 0.01
    assert swing.jumps(p, 1) == [2]


def test_hook_clearance_at_the_side_and_above_the_machine():
    c = workshop_crane.Crane()
    s = workshop_crane.sizes(c)
    x, y, _ = workshop_crane.hook_point(c, 5, 0, 0)
    box = [(x - 1, y - 1, 0), (x + 1, y + 1, 2)]
    # At the side the wider of the block's two half sizes counts, plus 30 and 100 mm.
    side = max(s.block_w / 2, s.block_r) + 0.03 + 0.10
    way = crane_lift._Way(c, box)
    assert way.hits(5 - 1 - side + 0.001, 0, s.hook_high - 1)
    assert not way.hits(5 - 1 - side - 0.001, 0, s.hook_high - 1)
    # At 40 mm of clearance under the block it still hits, at 60 mm it clears.
    touch = s.hook_high - 2 - s.hook_under
    assert way.hits(5, 0, touch - 0.04)
    assert not way.hits(5, 0, touch - 0.06)
    # A hook requested inside the machine stops 50 mm plus 10 mm above it.
    r = crane_lift.ends(c, (x - 2, y, 1), (x, y, 1), box)
    assert r.kind == "over"
    assert r.above == pytest.approx(s.hook_under + 0.05 + 0.01)
    assert r.end[2] == pytest.approx(s.hook_high - 2 - r.above)


@pytest.mark.parametrize("kind", ["BRIDGE", "JIB_WALL"])
def test_trolley_box_moves_with_the_trolley_and_bridge(kind):
    c = workshop_crane.Crane(kind=kind, capacity_t=1.0, hoist="CHAIN")
    way = crane_lift._Way(workshop_crane.fitted(c), None)
    # In the zero-angle jib frame 1 m of trolley moves the box along x.
    # A bridge moves it by 2 m along x and its trolley by 1 m along y.
    jib = kind == "JIB_WALL"
    i = next(i for i, (part, _, _) in enumerate(way.boxes) if part == "trolley")
    corners = np.array(way.at(0, 0)[i][0])
    moved = np.array(way.at(0 if jib else 2, 1)[i][0])
    np.testing.assert_allclose(moved, corners + ([1, 0] if jib else [2, 1]))


def test_neighbouring_sizes_with_nearly_identical_colours_warn():
    # The red components differ by 1/255, below the 0.08 separation threshold.
    rows = [sling_standard.Row(1.2, "#901010", 36, 6), sling_standard.Row(1.3, "#911010", 39, 6)]
    table = sling_standard.Standard("trial", "Trial", rows={"web_sling": rows})
    assert any("same colour" in w for w in sling_standard.warnings_of(table))


def test_a_guided_small_swing_in_y_is_critically_damped():
    # Length g/4 gives omega = 2 rad/s. A full hand adds one critical damping.
    # Released from rest, the small-angle solution at 0.5 s is (1 + 1) exp(-1).
    a = 1e-4
    u = swing.solve(np.zeros((31, 3)), 9.81 / 4, 60, swing.Style(0.5, 0),
                    hold=np.ones(31), start=(0, math.sin(a), -math.cos(a)))
    assert u[-1, 1] == pytest.approx(a * 2 / math.e, rel=1e-6)


def test_a_short_rope_stays_a_unit_vector_after_each_step():
    u = swing.solve(np.zeros((61, 3)), 0.5, 60, swing.Style(0.5, 0.1), start=(3, 4, -5))
    np.testing.assert_allclose(np.linalg.norm(u, axis=1), 1, atol=1e-12, rtol=0)


def test_angle_limit_preserves_the_direction_in_plan():
    # At the style angle the softening factor is (1 + 1^4)^(-1/4).
    top = math.pi / 4
    a = top / 2**0.25
    u = np.array([[0.6, 0.8, -1]]) / math.sqrt(2)
    assert swing.shown(u, swing.Style(top, 0.1))[0] == pytest.approx(
        [0.6 * math.sin(a), 0.8 * math.sin(a), -math.cos(a)])


def test_half_of_a_sixty_degree_turn():
    a = np.array([[1., 0, 0]])
    b = np.array([[0.5, math.sqrt(3) / 2, 0]])
    rv = swing.turn(a, b, np.array([0.5]))
    assert rv[0] == pytest.approx([0, 0, math.pi / 6])
    assert swing.matrices(rv)[0] @ a[0] == pytest.approx([math.sqrt(3) / 2, 0.5, 0])


def test_hook_and_tip_motion_ignore_their_different_mean_heights():
    # About their own means the motions are ±2 and ±0.5 m.
    assert lifting_ship.taken_out([8, 12, 8, 12], [2, 3, 2, 3]) == pytest.approx(1 - 0.5 / 2)


def test_winch_pays_out_from_the_mean_of_the_counted_stretch():
    rise = np.arange(10) * 0.01
    w = lifting_ship.Winch(speed=4, accel=2, delay=0, falls=2)
    h = lifting_ship.active(rise, 0.02, w, start=4)
    # Uniform 0.5 m/s, no lag. Counted heights 4…9 cm have a mean of 6.5 cm.
    assert h.paid[0] == pytest.approx(-0.065)
    assert h.line[-1] == pytest.approx(2 * (0.09 - 0.065))


def test_winch_is_at_a_limit_even_when_it_changes_which_one():
    # From rest the demanded speed jumps to 1 m/s. With two falls acceleration
    # is capped at 1 m/s² until the hook reaches 0.06 m/s after three steps.
    w = lifting_ship.Winch(speed=0.12, accel=2, delay=0, falls=2)
    rise = np.r_[0, np.arange(9) * 0.02]
    h = lifting_ship.active(rise, 0.02, w)
    assert h.speed[:5] == pytest.approx([0, 0.02, 0.04, 0.06, 0.06])
    assert h.accel[:5] == pytest.approx([1, 1, 1, 0, 0])
    _, at = lifting_sea.hold(lifting_ship.ACTIVE, rise, 0.02, w, lifting_ship.Unit())
    assert at == pytest.approx(1)  # 3 samples accelerating, then 7 at full speed


def test_free_decay_at_a_quarter_of_the_damped_period():
    # Natural frequency 2 rad/s, damping 0.6 gives damped frequency 1.6.
    # Unit starting velocity, zero displacement: exp(-1.2 t) sin(1.6 t) / 1.6.
    t = math.pi / (2 * 1.6)
    d, _, _ = lifting_ship._oscillator([0, 0], t, math.pi, 0.6, 0, 1)
    assert d[1] == pytest.approx(math.exp(-1.2 * t) / 1.6)
