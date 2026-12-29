"""Task 0962: a saved lift is checked by today's rules. A hang from before the rules changed is out of date whatever it hangs
in; what the load stands on is looked at again; drawing, table and film name the same moment; the worst line pull is the
largest; one film length. Invented shapes only. Blender as a Python module."""

from __future__ import annotations

import json
import math
import os
import re
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_lifting_ground_independent as G  # noqa: E402
import test_lifting_marked_0852m as M  # noqa: E402
import test_lifting_rigging as T  # noqa: E402

from fresing_render.core import lifting as core  # noqa: E402

registered = T.registered


def _mods():
    from fresing_render.blender import animation, lifting as BL, lifting_path as LP, lifting_plan as PL, lifting_rig as RG
    return animation, BL, LP, PL, RG


def _bed(lift, name="BED"):
    return next(o for o in lift.env if o.name.startswith(name))


def _move(lift, ob, x=0.0, y=0.0, z=0.0):
    _mods()[0].clear_keys(lift.sc)
    ob.location.x += x
    ob.location.y += y
    ob.location.z += z
    T._update()


def _ground(rows):
    return next((r for r in rows if r["id"] == "GND"), None)


# ---- 1: a hang by older rules -----------------------------------------------------------------------------------------

def _older(ld):
    """The hang as a version before this one kept it: every row green, the rules not named."""
    old = json.loads(ld.rig_result)
    old["key"] = [x for x in old["key"] if not (isinstance(x, list) and x and x[0] == "rules")]
    for x in old["checks"]:
        for y in (x, *x["parts"]):
            y["status"], y["use"] = core.OK, 0.5
    ld.rig_result = json.dumps(old)


def _never_green(sc, c, ld):
    _a, _BL, LP, _PL, RG = _mods()
    assert not RG.stale(sc, ld)
    _older(ld)
    assert RG.stale(sc, ld)
    rows = [r for r in LP.live_rows(sc, c, ld, force=True) if r.id in ("C2", "C3", "C4")]
    assert rows and all(r.status == core.NOT_CHECKED and "Hang on the hook again" in r.words for r in rows), rows


def test_an_older_hang_in_an_own_set_is_never_green(registered):
    _never_green(*M._frame("EQUALISED", "choke"))


@pytest.mark.parametrize("make", [G.one_leg, G.spreader_down_a_slope])
def test_an_older_hang_in_picked_slings_is_never_green(registered, make):
    lift, _p = make()
    _never_green(lift.sc, lift.c, lift.ld)


# What these hangs come out as. A number here changed because a rule did? Then raise ``RULES`` in blender/lifting_rig.py, so
# that a hang saved before is out of date, and write the new numbers down.
HUNG = {'rules': 1,
 'one_leg': [['Sling leg A WLL', 'ok', 0.57], ['Shackle A WLL', 'amber', 0.92]],
 'spreader_down_a_slope': [['Sling leg A WLL', 'ok', 0.87], ['Sling leg B WLL', 'ok', 0.87],
                           ['Spreader WLL', 'ok', 0.5], ['Sling leg A WLL', 'ok', 0.79],
                           ['Sling leg B WLL', 'ok', 0.79], ['Shackle A WLL', 'ok', 0.77],
                           ['Shackle B WLL', 'ok', 0.77]],
 'cad_beam_onto_a_bed': [['Sling leg A WLL', 'ok', 0.53], ['Sling leg B WLL', 'ok', 0.69],
                         ['Shackle A WLL', 'ok', 0.68], ['Shackle B WLL', 'ok', 0.89]],
 'tower_under_a_leg': [['Sling leg WLL', 'ok', 0.67], ['Sling assembly rating', 'ok', 0.54],
                       ['Shackle A WLL', 'ok', 0.72], ['Shackle B WLL', 'ok', 0.74], ['Shackle C WLL', 'ok', 0.75],
                       ['Shackle D WLL', 'ok', 0.72]],
 'pipe_in_two_chokes': [['sling A round Pipe (choke)', 'amber', 0.36], ['sling B round Pipe (choke)', 'amber', 0.39],
                        ['master link', 'ok', 0.41], ['chain leg A', 'ok', 0.46], ['chain leg B', 'ok', 0.46],
                        ['the whole set', 'ok', 0.46]],
 'EQUALISED choke': [['sling n4 round BAR 0 (choke)', 'amber', 0.3], ['sling n6 round BAR 1 (choke)', 'amber', 0.3],
                     ['sling n8 round BAR 2 (choke)', 'ok', 0.3], ['quad set', 'ok', 0.1], ['web sling', 'ok', 0.3],
                     ['web sling', 'ok', 0.3], ['web sling', 'ok', 0.3], ['the whole set', 'ok', 0.3]],
 'DNV basket': [['sling n4 round BAR 0 (basket)', 'amber', 0.17], ['sling n6 round BAR 1 (basket)', 'amber', 0.17],
                ['sling n8 round BAR 2 (basket)', 'amber', 0.17], ['quad set', 'ok', 0.1], ['web sling', 'ok', 0.17],
                ['web sling', 'ok', 0.17], ['web sling', 'ok', 0.17], ['the whole set', 'ok', 0.17]]}


@pytest.mark.parametrize("name", ["one_leg", "spreader_down_a_slope", "cad_beam_onto_a_bed", "tower_under_a_leg",
                                  "pipe_in_two_chokes", "EQUALISED choke", "DNV basket"])
def test_new_numbers_need_new_rules(registered, name):
    RG = _mods()[4]
    ld = M._frame(*name.split())[2] if " " in name else getattr(G, name)()[0].ld
    got = [[x["title"], x["status"], None if x["use"] is None else round(x["use"], 2)]
           for c in RG.result(ld)["checks"] for x in c["parts"] or [c]]
    assert (RG.RULES, got) == (HUNG["rules"], HUNG[name])


def test_a_path_checked_with_an_older_hang_is_out_of_date(registered):
    _a, _BL, LP, _PL, RG = _mods()
    lift, p = G.cad_beam_onto_a_bed()
    lift.propose(p)
    LP.check(lift.sc)
    assert not LP.stale(lift.sc)
    _older(lift.ld)
    assert LP.stale(lift.sc)
    got = LP.check(lift.sc)
    assert not [r for r in got["rows"] if r["id"] in ("C2", "C3", "C4") and r["status"] == core.OK]
    _mods()[0].clear_keys(lift.sc)
    RG.hang(lift.sc, lift.c, lift.ld)
    assert not RG.stale(lift.sc, lift.ld)


def test_a_path_checked_by_older_rules_is_out_of_date(registered):
    _a, BL, LP, _PL, _RG = _mods()
    lift, p = G.cad_beam_onto_a_bed()
    lift.propose(p)
    LP.check(lift.sc)
    old = LP.result(lift.sc)
    del old["rules"]
    BL.plan(lift.sc).path_result = json.dumps(old)
    assert LP.stale(lift.sc)


# ---- 6: what the load stands on moved ---------------------------------------------------------------------------------

def _checked(lift):
    got = _mods()[2].check(lift.sc)
    lift.sc.frame_set(lift.sc.frame_end)
    T._update()
    return got


@pytest.mark.parametrize("dz", [-0.4, -0.25, -0.05, 0.2, 0.6])
def test_the_bed_goes_down_or_up_after_the_proposal(registered, dz):
    _a, BL, LP, _PL, _RG = _mods()
    lift, p = G.cad_beam_onto_a_bed()
    lift.propose(p)
    assert _ground(_checked(lift)["rows"]) is None
    _move(lift, _bed(lift), z=dz)
    assert LP.stale(lift.sc)
    got = _checked(lift)
    row = _ground(got["rows"])
    assert row is not None and row["status"] == core.RED, got["rows"]
    assert f"{abs(dz):.2f} m" in row["value"] and "Propose again" in row["words"] and "BED" in row["words"], row
    assert row["t"] == lift.sc.frame_end
    live = LP.live_rows(lift.sc, lift.c, lift.ld, force=True)
    assert any(r.id == "GND" and r.status == core.RED for r in live), [r.id for r in live]
    # the set-down point on the bed as it is now, proposed again: it stands
    _a.clear_keys(lift.sc)
    lift.propose((p[0], p[1], p[2] + dz))
    assert _ground(_checked(lift)["rows"]) is None
    assert not [r for r in LP.live_rows(lift.sc, lift.c, lift.ld, force=True) if r.id == "GND"]


def test_proposed_again_on_the_old_point_the_gap_is_said(registered):
    _a, _BL, LP, _PL, _RG = _mods()
    lift, p = G.cad_beam_onto_a_bed()
    _move(lift, _bed(lift), z=-0.4)
    lift.propose(p)
    assert any("0.40 m above" in n for n in lift.pr.notes), lift.pr.notes
    row = _ground(_checked(lift)["rows"])
    assert row is not None and row["status"] == core.RED and "0.40 m" in row["value"], row


@pytest.mark.parametrize("dx", [1.5, 9.0])
def test_the_bed_goes_aside(registered, dx):
    lift, p = G.cad_beam_onto_a_bed()
    lift.propose(p)
    _move(lift, _bed(lift), x=-dx)
    row = _ground(_checked(lift)["rows"])
    assert row is not None and row["status"] == core.RED, row


def test_the_bed_under_the_start_goes_down(registered):
    lift, p = G.cad_beam_off_a_bed()
    lift.propose(p)
    assert _ground(_checked(lift)["rows"]) is None
    _move(lift, _bed(lift), z=-0.3)
    row = _ground(_checked(lift)["rows"])
    assert row is not None and row["status"] == core.RED and "0.30 m" in row["value"] and row["t"] == 1.0, row


@pytest.mark.parametrize("make", [G.three_legs_bumpy, G.spreader_down_a_slope, G.tower_under_a_leg, G.fine_beam_bed_to_bed,
                                  G.cad_crate_on_timbers, G.cad_frame_onto_a_low_bed, G.cad_crate_onto_a_bump,
                                  G.pipe_in_two_chokes])
def test_a_lift_whose_ground_stayed_says_nothing(registered, make):
    lift, p = make()
    lift.propose(p)
    assert _ground(_checked(lift)["rows"]) is None


def test_a_proposal_from_before_is_looked_at_too(registered, tmp_path):
    """A lift proposed by an older version kept nothing about its ground; saved, opened, its bed 0.25 m lower."""
    _a, BL, LP, _PL, _RG = _mods()
    from fresing_render.blender import lifting_landing as LG
    lift, p = G.cad_beam_onto_a_bed()
    lift.propose(p)
    b = next(b for b in LP.path_anim(lift.sc).blocks if b.lift_ground)
    d = json.loads(b.lift_ground)
    for k in ("take", "put"):
        del d[k]["look"]
    b.lift_ground = json.dumps(d)
    assert _ground(_checked(lift)["rows"]) is None
    f = str(tmp_path / "old.blend")
    bpy.ops.wm.save_as_mainfile(filepath=f)
    bpy.ops.wm.open_mainfile(filepath=f)
    sc = bpy.context.scene
    LG._SEEN.clear()
    c, ld = BL.active_crane(sc), BL.active_load(sc)
    T._update()
    assert not [r for r in LP.live_rows(sc, c, ld, force=True) if r.id == "GND"]        # (it stands there right now)
    bpy.data.objects[_name(sc)].location.z -= 0.25
    T._update()
    assert [r for r in LP.live_rows(sc, c, ld, force=True) if r.id == "GND" and "0.25 m above" in r.value]
    assert "0.25 m above" in _ground(LP.check(sc)["rows"])["value"]


def _name(sc):
    return next(o.name for o in sc.objects if o.name.startswith("BED"))


def test_a_deck_drawn_as_a_copy_of_a_collection_carries_the_load(registered):
    """What stands there is no object of its own (a collection instance): it carries the beam – seen at the film's last frame,
    where the beam lies on it, too."""
    _a, BL, LP, _PL, _RG = _mods()
    from fresing_render.blender import lifting_landing as LG
    lift, p = G.cad_beam_onto_a_bed()
    sc, bed = lift.sc, _bed(lift)
    coll = bpy.data.collections.new("Copy")
    for x in list(bed.users_collection):
        x.objects.unlink(bed)
    coll.objects.link(bed)
    e = bpy.data.objects.new("COPY", None)
    e.instance_type, e.instance_collection = "COLLECTION", coll
    sc.collection.objects.link(e)
    T._update()
    lift.propose(p)
    assert _ground(_checked(lift)["rows"]) is None
    assert not [r for r in LP.live_rows(sc, lift.c, lift.ld, force=True) if r.id == "GND"]
    assert not LG.look_again(sc, lift.c, lift.ld, LP.path_anim(sc))
    _move(lift, e, z=-0.4)
    assert "0.40 m above" in _ground(_checked(lift)["rows"])["value"]


def test_a_transporter_whose_bed_goes_down(registered):
    """The review's second case: a self-propelled transporter's Bed height, 1.50 -> 1.25 m."""
    _a, BL, LP, _PL, _RG = _mods()
    from fresing_render.blender import transporter as TR
    lift = G.Lift([("Beam", G.box(6, 0.5, 0.6))], (6, 0, 0), [(-2, 0, 0.6), (2, 0, 0.6)], 3.2, mass=4, cog=(0.3, 0, 0.3),
                  sling="builtin:WR-2L-20")
    TR.add(lift.sc, at=(-6.0, 1.0, 0.0), lines=4)
    it = TR.active(lift.sc)
    it.height = 1.5
    T._update()
    lift.propose((-6, 1, 1.5))
    assert _ground(_checked(lift)["rows"]) is None
    _a.clear_keys(lift.sc)
    it.height = 1.25
    T._update()
    row = _ground(_checked(lift)["rows"])
    assert row is not None and "0.25 m above" in row["value"], row


def test_a_bed_that_drives_off_in_the_film(registered):
    """The bed goes 9 m aside by its own keys while the load is in the air: at its last frame the beam is over nothing."""
    _a, _BL, LP, _PL, _RG = _mods()
    lift, p = G.cad_beam_onto_a_bed()
    lift.propose(p)
    a, bed = LP.path_anim(lift.sc), _bed(lift)
    _a.clear_keys(lift.sc)
    b = a.blocks.add()
    b.kind, b.name = "POSE", "The bed goes"
    bed.keyframe_insert("location", frame=1)
    bed.location.x -= 9.0
    bed.keyframe_insert("location", frame=400)
    lift.sc.frame_set(1)
    row = _ground(_checked(lift)["rows"])
    assert row is not None and row["status"] == core.RED and "1.10 m above" in row["value"], row


def test_a_load_set_down_whose_bed_goes_down(registered):
    """Not in a film: Set down on a deck, then the deck 0.4 m lower. The live row kept its last answer."""
    _a, _BL, LP, _PL, RG = _mods()
    lift = G.Lift([("Plate", G.grid_box(3, 2, 0.5))], (6, 0, 1.0), G._four(1.2, 0.8, 0.5), 3.0, mass=5, cog=(0, 0, 0.25),
                  env=[("DECK", G.box(6, 6, 1.0), (6, 0, 0))])
    RG.set_down(lift.sc, lift.ld)
    T._update()
    assert not [r for r in LP.live_rows(lift.sc, lift.c, lift.ld, force=True) if r.id == "GND"]
    _bed(lift, "DECK").location.z -= 0.4
    T._update()
    LP.forget_live()
    rows = LP.live_rows(lift.sc, lift.c, lift.ld)
    assert [r for r in rows if r.id == "GND" and r.status == core.RED and "0.40 m above" in r.value], [r.id for r in rows]


# ---- 7: one moment ----------------------------------------------------------------------------------------------------

def test_drawing_table_and_film_name_the_same_moment(registered):
    _a, BL, LP, PL, _RG = _mods()
    lift, p = G.cad_beam_onto_a_bed()
    lift.propose(p)
    got = LP.check(lift.sc)
    st, _words = PL.steps(lift.sc, lift.c, lift.ld)
    assert len(st) > 3
    for s in st:
        f = float(s.frame)
        lift.sc.frame_set(int(f), subframe=f - int(f))
        T._update()
        assert np.abs(np.array(s.hook) - BL.hook_world(lift.sc, lift.c)).max() < 0.002, (s.title, s.frame)
    c1 = next(r for r in got["rows"] if r["id"] == "C1")
    lift.sc.frame_set(int(c1["t"]), subframe=c1["t"] % 1.0)
    T._update()
    from fresing_render.blender import lifting_landing as LG
    a, b = LG.span(lift.sc, lift.c)
    assert all(a <= r["t"] <= b for r in got["rows"] if r["t"] is not None), (a, b, got["rows"])


# ---- 5: the worst line pull -------------------------------------------------------------------------------------------

def test_the_worst_line_pull_without_a_maximum_is_the_largest():
    from fresing_render.core import lifting_path as P

    def pull(gross):
        return core.Result("C10", "Hoist line pull", core.NOT_CHECKED, value=gross, limit=None, use=None, inputs={"falls": 2})

    def at(t):
        ck = P.Checks.__new__(P.Checks)
        ck.plan = P.Plan(line_pull=pull)
        return [ck._c10(1000.0 * (1.0 + math.sin(math.pi * t / 100.0)))]
    row = P.search(at, 0.0, 100.0).worst["C10"]
    assert row.t == pytest.approx(50.0, abs=1.0) and row.value.startswith("2.00"), row
    assert P.every(at, range(101)).worst["C10"].t == 50.0


# ---- 10: one film length ----------------------------------------------------------------------------------------------

@pytest.mark.parametrize("film", [0.0, 80.0])
def test_one_film_length(registered, film):
    _a, BL, LP, _PL, _RG = _mods()
    from fresing_render.blender import lifting_film as LF
    lift, p = G.spreader_down_a_slope()
    lift.sc.fresing.lift_film_s = film
    LP.propose(lift.sc, point=p)
    said = float(re.search(r"\), (\d+) s, in the animation", BL.plan(lift.sc).message).group(1))
    a = LP.path_anim(lift.sc)
    panel = LF.numbers(a)[2]
    assert said == float(f"{panel:.0f}") and (not film or said == film)
    lift.build()
    assert lift.sc.frame_end / (lift.sc.render.fps / lift.sc.render.fps_base) == pytest.approx(panel, abs=0.15)
