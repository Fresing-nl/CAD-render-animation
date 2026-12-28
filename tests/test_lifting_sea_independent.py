"""Task 0858d, written by the independent tester (who did not write the code): the winch of a crane at sea, tried to break. What
the hook should do is worked out here from the matrices Blender shows – with a winch without limits the hook of the picture has to
stand at its height of the still sea, or go up and down exactly with the deck it holds against – never by asking the code under
test. Real undo: ``test_lifting_sea_undo.py``. Scenes are made once, saved and opened again for each test."""

from __future__ import annotations

import math
import os
import re

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
from mathutils import Matrix, Vector  # noqa: E402

import fresing_render  # noqa: E402
import sail_scenes as S  # noqa: E402
import sea_winch_scenes as W  # noqa: E402
from fresing_render.core import lifting_deck as D, lifting_sea as core, lifting_ship as K  # noqa: E402

HOOK = 0.0011              # m: two of the curve's own tolerances (its keys lie within 0.5 mm of the sums)


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def _m():
    from fresing_render.blender import animation, lifting, winch_sea as LS, vessel_motion as VM, vessel_sail as VS
    return animation, lifting, LS, VM, VS


def swing(v) -> float:
    return float(np.ptp(v)) / 2.0


def perfect(sc, name=W.P) -> None:
    """A winch without limits: what the hook still does then is a fault of the picture, not of the winch."""
    w = W.crane(sc, name).winch
    w.speed = w.accel = 500.0
    w.delay_known, w.delay = True, 0.0
    w.modes = {"passive", "active", "tension"}
    w.unit_stroke, w.unit_period = 5.0, 30.0
    W.hoist(sc, name).swing = "NONE"            # the winch alone (task 0803b: a new crane is Calm, and a hook that swings rises)


@pytest.fixture(scope="module")
def files(tmp_path_factory):
    """deck: the app's own vessel with both cranes, Rough. fleet: Anna with the crane, Berta beside her, a quay. workboat: the
    cranes are drawn in the ship's own model."""
    from fresing_render.blender import deck_example as DE
    from test_deck_cranes import new
    folder = str(tmp_path_factory.mktemp("sea"))
    out = {k: os.path.join(folder, k + ".blend") for k in ("deck", "fleet", "workboat")}
    sc = W.on_deck()
    for n in (W.A, W.P):
        perfect(sc, n)
    bpy.ops.wm.save_as_mainfile(filepath=out["deck"], copy=True)
    from test_lifting_sea_sail import fleet
    sc, a, b, quay, ua, ub = fleet(seconds=5.0)
    S.no_camera(sc)
    perfect(sc)
    sc.frame_end = 100
    for ob, k in ((a, "anna"), (b, "berta"), (quay, "quay")):
        ob["t_is"] = k
    bpy.ops.wm.save_as_mainfile(filepath=out["fleet"], copy=True)
    sc = new(DE.WORKBOAT)
    DE.set_up_aframe(sc, DE.IN_SHIP["A"])
    DE.adopt(sc, folder)
    DE.set_up_pedestal(sc, DE.IN_SHIP["P"])
    DE.adopt(sc, folder)
    bpy.ops.wm.save_as_mainfile(filepath=out["workboat"], copy=True)
    return out


def scene(files, which):
    bpy.ops.wm.open_mainfile(filepath=files[which])
    W.update()
    return bpy.context.scene


def model(k):
    return next(o for o in bpy.data.objects if o.get("t_is") == k)


def uid(sc, name) -> str:
    return next(x.uid for x in sc.fresing.vessel.ships if x.name == name)


def hold_against(sc, what, name=None) -> None:
    """``what``: a vessel's name or an object."""
    _a, _l, LS, _vm, _vs = _m()
    c = W.crane(sc)
    c.sea_on_name = name or (what if isinstance(what, str) else what.name)
    c.sea_on = LS.SHIP + uid(sc, what) if isinstance(what, str) else LS.key_of(what)
    W.update()


def at_rest(sc, name=W.P) -> float:
    """The hook's height as the ship lies still, from Blender's matrix."""
    _a, _l, _ls, VM, _vs = _m()
    with VM.at_rest(sc):
        return float(W.hoist(sc, name).motion.matrix_world.translation.z)


def heights(sc, name=W.P, step=5, last=None):
    return W.look(sc, name, step, last)[0][:, 2]


def over_deck(sc, ob, step=5, last=None):
    """(the hook over its height of the still sea, the deck of ``ob``'s vessel under the hook over its own) at the frames, from the
    matrices of the hook and of the part ``ob`` alone. The deck is taken at sea level (z = 4 m), the height she turns about."""
    _a, _l, _ls, VM, _vs = _m()
    m = W.hoist(sc).motion
    with VM.at_rest(sc):
        R, z0 = np.linalg.inv(np.array(ob.matrix_world)), m.matrix_world.translation.z
    out = []
    for f in range(1, (last or sc.frame_end) + 1, step):
        sc.frame_set(f)
        M, h = np.array(ob.matrix_world) @ R, np.array(m.matrix_world.translation)
        p = np.linalg.inv(M) @ np.r_[h, 1.0]
        p[2] = 4.0
        out.append((h[2] - z0, (M @ p)[2] - 4.0))
    return np.array(out).T


def winch_notes(out) -> list:
    return [w for w in out["warnings"] if "Winch at sea" in w]


def curves(sc) -> list:
    """The objects that still carry a curve of the winch, or its offset."""
    return [o.name for o in sc.objects if o.animation_data is not None and any(
        fc.data_path == "delta_location" for fc in o.animation_data.drivers)]


# ---- 1, 2, 9, 10: where the ship lies and sails ----------------------------------------------------------------------

@pytest.mark.parametrize("deg, listed", [(0.0, False), (180.0, False), (180.0, True), (70.0, True)])
def test_whatever_way_she_lies(files, deg, listed):
    """The workboat turned (bow the other way, across), as the scene's one vessel and as one of the list; both cranes of her own
    model with their boom to either side: the hook stands still, in the view and in a film with moves."""
    animation, lifting, LS, VM, VS = _m()
    from fresing_render.blender import build, joints
    sc = scene(files, "workboat")
    root = build.model_roots(sc)[0]
    root.matrix_basis = Matrix.Translation((30.0, 5.0, 0.0)) @ Matrix.Rotation(math.radians(deg), 4, "Z") @ root.matrix_basis
    sc.fresing.background = "SEA"
    W.update()
    if listed:
        VS.add(sc, [root], "Anna")
    else:
        sc.fresing.sea_state = "ROUGH"
        VM.settings(sc).enabled = True
    VM.changed(sc)
    sc.frame_end = 100
    names = [c.name for c in lifting.plan(sc).cranes]
    a, p = names
    slew = joints.find(sc, lifting.prefix(W.crane(sc, p)) + "Slew")
    joints.set_value(slew, math.radians(170.0 if listed else 20.0), use_limits=False)
    W.update()
    for n in names:
        joints.set_value(W.hoist(sc, n), 4.0)
        perfect(sc, n)
        off = heights(sc, n)
        W.mode(sc, "ACTIVE", n)
        assert swing(off) > 0.02
        assert np.abs(heights(sc, n) - at_rest(sc, n)).max() < HOOK
    film = sc.fresing.animations.add()
    film.name, film.fps, film.tail = "Film", "25", 0.0
    for j, t, d, v in ((W.hoist(sc, p), 0.5, 1.5, 6.0), (slew, 0.5, 2.0, math.radians(60.0))):
        b = film.blocks.add()
        b.kind, b.joint, b.start, b.duration = "JOINT", j.name, t, d
        b.to_dist = b.to_angle = v
    za, zp = at_rest(sc, a), at_rest(sc, p)
    assert not winch_notes(W.bake(sc, film))
    assert np.abs(heights(sc, a) - za).max() < HOOK
    h = heights(sc, p, step=1)
    assert np.abs(h[:12] - zp).max() < HOOK and np.abs(h[52:] - (zp - 2.0)).max() < HOOK


@pytest.mark.parametrize("swings", ["NONE", "LIVELY"])
def test_she_sails_round_a_corner(files, swings):
    """Anna sails along a line with a turn, Berta lies still beside it: over the seabed, and against Berta's deck."""
    _a, _l, LS, _vm, VS = _m()
    sc = scene(files, "fleet")
    sh = VS.ship(sc, uid(sc, "Anna"))
    VS.set_line(sh, [VS.start_of(sc, sh), (45.0, 3.0), (60.0, 45.0)])
    sh.begins, sh.speed = "SAILING", 24.0
    W.update()
    W.hoist(sc).swing = swings
    W.mode(sc, "ACTIVE")
    z, film = at_rest(sc), sc.fresing.animations[0]
    assert not winch_notes(W.bake(sc, film))
    hook, _t, root = W.look(sc, step=1)
    turn = np.unwrap(np.arctan2(root[:, 1, 0], root[:, 0, 0]))
    assert np.ptp(root[:, 0, 3]) > 10.0 and math.degrees(np.ptp(turn)) > 8.0
    still = 0.25 if swings == "LIVELY" else HOOK                       # (a hook that swings rises by itself: 1 - cos)
    assert np.abs(hook[:, 2] - z).max() < still
    if swings == "LIVELY":
        return
    hold_against(sc, "Berta")
    W.mode(sc, "TENSION")
    assert not winch_notes(W.bake(sc, film))
    up, deck = over_deck(sc, S.parts(sc, model("berta"))[0], step=3)
    assert swing(deck) > 0.1 and np.abs(up - deck).max() < 0.02


@pytest.mark.parametrize("hold", [True, False])
def test_two_cranes_and_a_frame_that_tilts(files, hold):
    """Both cranes with a mode in one film, the A-frame tilting with its Hold on and off: each hook does what it does on a still
    sea; without the winch it does not. Then the film once more: the same curves."""
    animation, _l, LS, VM, _vs = _m()
    from fresing_render.blender import deck_example as DE
    sc = scene(files, "deck")
    DE.set_to(sc, W.crane(sc, W.A), Hoist=4000.0)
    W.crane(sc, W.A).hold = hold
    a = W.film(sc, 4.0, [(W.A, "Tilt", 0.5, 2.0, 35.0), (W.P, "Slew", 0.5, 2.0, 45.0)])
    VM.settings(sc).enabled = False
    VM.changed(sc)
    W.bake(sc, a)
    still = {n: heights(sc, n, 3) for n in (W.A, W.P)}
    assert bool(np.ptp(still[W.A]) < 0.01) is hold
    VM.settings(sc).enabled = True
    VM.changed(sc)
    W.bake(sc, a)
    for n in (W.A, W.P):
        assert np.abs(heights(sc, n, 3) - still[n]).max() > 0.2
        W.mode(sc, "ACTIVE", n)
    sc.frame_set(37)
    assert not winch_notes(W.bake(sc, a)) and len(LS.LAST) == 2
    for n in (W.A, W.P):
        assert np.abs(heights(sc, n, 3) - still[n]).max() < HOOK
    one = W.keys(sc)
    W.bake(sc, a)
    assert W.keys(sc) == one


def test_a_load_on_the_hook_that_swings(files):
    """A box hung on the hook in the waves, the swing on: the load is hung as on a still sea, holds its height in the film and does
    not jump at either end."""
    animation, lifting, LS, VM, _vs = _m()
    from fresing_render.blender import deck_example as DE, lifting_rig as RG
    seen = {}
    for m in ("OFF", "ACTIVE"):
        sc = scene(files, "deck")
        DE.set_to(sc, W.crane(sc), Hoist=500.0)
        W.mode(sc, m)
        sc.frame_set(31)
        W.update()
        lifting.plan(sc).crane_index = 1
        with VM.at_rest(sc):
            h = np.array(W.hoist(sc).motion.matrix_world.translation)
            ld = lifting.new_box(sc, (1.0, 1.0, 1.0), 0.5, location=(h[0], h[1], h[2] - 6.0))
            W.update()
            P = RG.load_points(ld)
            lo, hi = P.min(0), P.max(0)
            for x in (lo[0] + 0.1, hi[0] - 0.1):
                for y in (lo[1] + 0.1, hi[1] - 0.1):
                    RG.add_point(sc, ld, ld.box, (x, y, hi[2]))
        ld.sling_length = 2.0
        lifting.hang(sc, W.crane(sc), ld)
        with VM.at_rest(sc):
            seen[m] = np.array(lifting.plan(sc).loads[0].box.matrix_world)
    assert np.allclose(seen["OFF"], seen["ACTIVE"], atol=2e-5)
    box = lifting.plan(sc).loads[0].box
    W.hoist(sc).swing = "LIVELY"
    W.bake(sc, W.film(sc, 4.0, [(W.P, "Slew", 0.8, 2.0, 25.0)]))
    z = []
    for f in range(0, sc.frame_end + 2):
        sc.frame_set(f)
        z.append(box.matrix_world.translation.z)
    z = np.array(z)
    assert np.abs(z - seen["ACTIVE"][2, 3]).max() < 0.08 and np.abs(np.diff(z)).max() < 0.02


@pytest.mark.parametrize("fps, base", [(24, 1.001), (30, 1.001), (25, 1.3), (12, 1.0), (60, 1.0)])
def test_frame_rates(files, fps, base):
    """Fractional and odd rates, changed while a mode is on; between two frames; a time line made longer, one from frame 0."""
    sc = scene(files, "fleet")
    W.mode(sc, "ACTIVE")
    z = at_rest(sc)
    sc.render.fps, sc.render.fps_base = fps, base
    W.update()
    assert np.abs(heights(sc) - z).max() < HOOK
    sc.frame_start, sc.frame_end = 0, 900
    W.update()
    for f, sub in ((0, 0.0), (0, 0.5), (333, 0.37), (899, 0.99), (900, 0.0), (901, 0.0)):
        sc.frame_set(f, subframe=sub)
        assert abs(W.hoist(sc).motion.matrix_world.translation.z - z) < HOOK, (f, sub)


@pytest.mark.parametrize("scale", [0.5, 3.0])
def test_a_crane_in_another_scale(files, scale):
    sc = scene(files, "fleet")
    root = W.crane(sc).root
    root.scale = [scale * v for v in root.scale]
    W.update()
    W.mode(sc, "ACTIVE")
    z = at_rest(sc)
    assert np.abs(heights(sc) - z).max() < HOOK
    assert not winch_notes(W.bake(sc, sc.fresing.animations[0]))
    assert np.abs(heights(sc) - z).max() < HOOK


@pytest.mark.parametrize("kind", ["CUSTOM", "STORM"])
def test_the_sea_types(files, kind):
    """Every type of sea: over the seabed the hook stands at the height the crane holds it, not beside it."""
    sc = scene(files, "deck")
    sc.fresing.sea.type = kind
    W.update()
    z = at_rest(sc)
    off = heights(sc, last=100)
    W.mode(sc, "ACTIVE")
    h = heights(sc, last=100)
    print(kind, "off", swing(off), "on", swing(h), "beside its height by", float(np.mean(h - z)))
    assert swing(h) < HOOK
    assert np.abs(h - z).max() < 0.005


def test_a_passive_unit_does_not_know_the_deck_below(files):
    """A passive unit hangs from the boom: whatever is picked at Holds still against, the hook moves the same in the world. Only
    the line counts it over the deck."""
    _a, _l, LS, _vm, _vs = _m()
    sc = scene(files, "fleet")
    W.mode(sc, "PASSIVE")
    sea = heights(sc)
    hold_against(sc, "Berta")
    deck = heights(sc)
    print("over the seabed ±", swing(sea), "with Berta picked ±", swing(deck), LS.line(sc, W.crane(sc))[0])
    assert np.abs(deck - sea).max() < HOOK
    film = sc.fresing.animations[0]
    W.bake(sc, film)
    b = heights(sc)
    hold_against(sc, model("quay"))
    W.bake(sc, film)
    assert np.abs(b - heights(sc)).max() < HOOK


# ---- 3: changes on a built film --------------------------------------------------------------------------------------

def test_changes_on_a_built_film_ask_for_build(files):
    """Every number, the mode and the deck: Build is asked for at once, not after Build; back on Off the film is what it was."""
    animation, _l, LS, _vm, _vs = _m()
    sc = scene(files, "fleet")
    c, film = W.crane(sc), sc.fresing.animations[0]
    W.bake(sc, film)
    first = W.keys(sc), W.look(sc)

    def asks():
        c.root.update_tag()                                               # (any click in the view)
        W.update()
        sc.frame_set(12)
        return bool(sc.get(animation.STALE))
    assert not asks()
    LS.set_mode(sc, c, "ACTIVE")
    assert asks()
    for what, value in (("speed", 0.1), ("accel", 0.05), ("delay", 0.4), ("sea_on", "Berta"), ("unit_stroke", 0.4),
                        ("unit_period", 9.0)):
        if what == "unit_stroke":
            LS.set_mode(sc, c, "PASSIVE")
        W.bake(sc, film)
        assert not asks(), what
        was = heights(sc)
        if what == "sea_on":
            hold_against(sc, value)
        else:
            setattr(c.winch, what, value)
        assert asks(), what
        assert np.array_equal(was, heights(sc)), what                     # (the built film stays till then)
        W.bake(sc, film)
        assert not asks() and np.abs(was - heights(sc)).max() > 0.002, what
    LS.set_mode(sc, c, "OFF")
    c.sea_on = ""
    assert asks()
    W.bake(sc, film)
    assert not asks()
    assert W.keys(sc) == first[0] and all(np.array_equal(x, y) for x, y in zip(first[1], W.look(sc)))


@pytest.mark.parametrize("why", ["speed", "no sea motion", "deck gone"])
def test_a_mode_that_cannot_work_does_not_ask_for_build_for_ever(files, why):
    """A mode is on, but a number is taken out, the vessel motion is off or the deck is gone: Build says it once. The film is then
    up to date – pressing Build & play again would change nothing."""
    animation, _l, LS, VM, VS = _m()
    sc = scene(files, "deck" if why != "deck gone" else "fleet")
    W.mode(sc, "ACTIVE")
    if why == "speed":
        W.crane(sc).winch.speed = 0.0
    elif why == "no sea motion":
        VM.settings(sc).enabled = False
        VM.changed(sc)
    else:
        hold_against(sc, "Berta")
        VS.remove(sc, uid(sc, "Berta"))
    film = W.film(sc, 2.0) if why != "deck gone" else sc.fresing.animations[0]
    assert len(winch_notes(W.bake(sc, film))) == 1
    assert not sc.get(animation.STALE)
    W.crane(sc).root.update_tag()                                         # (any click in the view)
    W.update()
    assert not sc.get(animation.STALE), "6 Animation asks for Build & play again right after Build, for ever"


# ---- 4: what it holds against is taken away ----------------------------------------------------------------------------

@pytest.mark.parametrize("built", [False, True])
@pytest.mark.parametrize("how", ["row", "model", "part"])
def test_the_deck_is_taken_away(files, built, how):
    animation, _l, LS, _vm, VS = _m()
    sc = scene(files, "fleet")
    part = max(S.parts(sc, model("quay")), key=lambda o: o.dimensions.x)
    hold_against(sc, part if how == "part" else "Berta")
    W.mode(sc, "TENSION")
    if how != "part":
        up, deck = over_deck(sc, S.parts(sc, model("berta"))[0])
        assert swing(deck) > 0.2 and np.abs(up - deck).max() < 0.003       # it does follow her first
    film = sc.fresing.animations[0]
    if built:
        W.bake(sc, film)
    if how == "row":
        VS.remove(sc, uid(sc, "Berta"))
    else:
        bpy.data.batch_remove([part] if how == "part" else [*S.parts(sc, model("berta")), model("berta")])
    W.update()
    name = part if how == "part" else "Berta"
    text, bad = LS.line(sc, W.crane(sc))
    assert bad and "gone" in text and (how == "part" or name in text)
    if built:
        assert sc.get(animation.STALE)
    else:
        assert not curves(sc)
    assert any("gone" in w for w in winch_notes(W.bake(sc, film)))
    assert not LS.is_on(W.hoist(sc).motion)
    animation.clear_keys(sc, forget=True)
    W.update()
    assert not curves(sc) and np.isfinite(heights(sc)).all()


@pytest.mark.parametrize("built", [False, True])
def test_the_ships_own_cranes_taken_out_of_the_plan(files, built):
    """Remove on a crane drawn in the ship's model: the plan forgets it, its joints stay – without the winch's curve (there is no
    panel any more to take it out with), also when it was the last crane."""
    animation, lifting, LS, VM, _vs = _m()
    sc = scene(files, "workboat")
    sc.fresing.background, sc.fresing.sea_state = "SEA", "ROUGH"
    VM.settings(sc).enabled = True
    VM.changed(sc)
    W.update()
    names = [c.name for c in lifting.plan(sc).cranes]
    hoists = [W.hoist(sc, n).motion.name for n in names]
    for n in names:
        perfect(sc, n)
        W.mode(sc, "ACTIVE", n)
    if built:
        W.bake(sc, W.film(sc, 2.0))
    assert sorted(curves(sc)) == sorted(hoists)
    lifting.remove(sc, W.crane(sc, names[0]))
    W.update()
    LS.sync(sc)
    assert len(curves(sc)) == 1
    lifting.remove(sc, W.crane(sc, names[1]))
    W.update()
    LS.sync(sc)
    assert curves(sc) == []


def test_a_placed_crane_removed_takes_everything_along(files):
    _a, lifting, LS, _vm, _vs = _m()
    sc = scene(files, "fleet")
    W.mode(sc, "ACTIVE")
    W.bake(sc, sc.fresing.animations[0])
    lifting.remove(sc, W.crane(sc))
    W.update()
    assert curves(sc) == [] and not LS.sync(sc) and not winch_notes(W.bake(sc, sc.fresing.animations[0]))


def test_a_deck_that_floats_is_followed_or_refused(files):
    """A pallet in the water (Let it float) picked as the deck: it goes up and down. The hook goes along with it, or the panel or
    Build says that it does not – never as if it lay still."""
    _a, _l, LS, _vm, _vs = _m()
    from fresing_render.blender import build, floaters
    sc = scene(files, "fleet")
    r = S.model(os.path.join(S.DATA, "test_float.step"), x=8.0, y=45.0, z=4.0)
    pallet = next(o for o in S.parts(sc, r) if str(o.get(build.PROP_NAME)) == "PALLET")
    floaters.add(sc, [pallet])
    row = floaters.items(sc)[0]
    row.weight_mode, row.weight = "TYPED", 15.0
    sc.fresing.sea.type, sc.fresing.env_detail = "ATLANTIC", "DETAILED"      # (only there things feel the waves)
    W.update()
    assert not floaters.words(sc, row)[1], floaters.words(sc, row)
    hold_against(sc, pallet)
    W.mode(sc, "TENSION")
    said = LS.line(sc, W.crane(sc))
    notes = winch_notes(W.bake(sc, W.film(sc, 2.0)))
    up, deck = [], []
    for ob in sc.objects:
        ob.hide_viewport = ob.hide_viewport or ob.name.startswith("FR Sea")            # (its fine waves take 0.4 s a frame)
    for f in range(1, sc.frame_end + 1, 6):
        sc.frame_set(f)
        up.append(W.hoist(sc).motion.matrix_world.translation.z)
        deck.append(pallet.matrix_world.translation.z)
    print("the pallet ±", swing(deck), "the hook ±", swing(up), said, notes)
    assert swing(deck) > 0.05
    assert said[1] or notes or np.abs((np.array(up) - up[0]) - (np.array(deck) - deck[0])).max() < 0.1 * swing(deck)


def test_the_deck_is_moved_and_made_longer(files):
    """While posing: Berta put elsewhere, made longer, the sea made weaker – the hook goes on with her as she moves then."""
    _a, _l, _ls, VM, VS = _m()
    sc = scene(files, "fleet")
    hold_against(sc, "Berta")
    W.mode(sc, "TENSION")
    part, sh = S.parts(sc, model("berta"))[0], VS.ship(sc, uid(sc, "Berta"))
    seen = []

    def put():
        model("berta").matrix_basis = Matrix.Translation((30.0, 10.0, 0.0)) @ model("berta").matrix_basis

    def long():
        sh.auto_size, sh.length = False, 100.0

    def weak():
        VM.settings(sc).strength = 50.0
    for change in (lambda: None, put, long, weak):
        change()
        W.update()
        up, deck = over_deck(sc, part)
        assert swing(deck) > 0.1 and np.abs(up - deck).max() < 0.003
        seen.append(deck)
    assert all(np.abs(a - b).max() > 0.02 for a, b in zip(seen, seen[1:]))


# ---- 6, 7: a copy of the project, a model update ------------------------------------------------------------------------

@pytest.mark.parametrize("line", [False, True])
def test_a_built_project_opened_again(files, tmp_path, line):
    """The film is the same, Build is not asked for, and the panel's line does not tell another film: a ship that sails moves
    otherwise than one that lies there."""
    animation, _l, LS, _vm, VS = _m()
    sc = scene(files, "fleet")
    if line:
        sh = VS.ship(sc, uid(sc, "Anna"))
        VS.set_line(sh, [VS.start_of(sc, sh), (160.0, 10.0), (260.0, 90.0)])
        sh.begins, sh.speed = "SAILING", 8.0
    W.crane(sc).winch.speed, W.crane(sc).winch.accel, W.crane(sc).winch.delay = 6.0, 5.0, 0.05
    W.mode(sc, "ACTIVE")
    W.bake(sc, sc.fresing.animations[0])
    hook, text, keys = W.look(sc)[0], LS.line(sc, W.crane(sc))[0], W.keys(sc)
    path = str(tmp_path / "copy.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    W.crane(sc).root.update_tag()
    W.update()
    assert W.keys(sc) == keys and np.allclose(W.look(sc)[0], hook, atol=1e-6) and not sc.get(animation.STALE)
    LS.line(sc, W.crane(sc))                                              # (the panel asks …
    LS._tick()                                                            # … and gets it a moment later)
    now = LS.line(sc, W.crane(sc))[0]
    print(text, "->", now)
    was, tip = (float(re.search(r"tip ±([\d.]+)", t).group(1)) for t in (text, now))
    assert "in this film" in now or abs(tip - was) < 0.1 * was, (text, now)


def test_a_model_update_of_her_and_of_what_it_holds_against(files):
    from fresing_render.blender import build, reimport
    animation, lifting, LS, VM, _vs = _m()
    sc = scene(files, "workboat")
    sc.fresing.background, sc.fresing.sea_state = "SEA", "ROUGH"
    VM.settings(sc).enabled = True
    VM.changed(sc)
    W.update()
    n = [c.name for c in lifting.plan(sc).cranes][1]
    perfect(sc, n)
    from fresing_render.blender import joints
    joints.set_value(W.hoist(sc, n), 4.0)
    W.mode(sc, "ACTIVE", n)
    z = at_rest(sc, n)
    sc.frame_set(33)
    root = build.model_roots(sc)[0]
    reimport.update_model(bpy.context, root, root["fr_cache"])
    W.update()
    LS._tick()                                                            # (the app's own timer)
    assert at_rest(sc, n) == pytest.approx(z, abs=1e-4) and joints.get_value(W.hoist(sc, n)) == pytest.approx(4.0, abs=1e-5)
    assert W.crane(sc, n).sea_mode == "ACTIVE" and np.abs(heights(sc, n) - z).max() < HOOK
    # the quay it holds against: the same part of the new model
    sc = scene(files, "fleet")
    part = max(S.parts(sc, model("quay")), key=lambda o: o.dimensions.x)
    name = str(part.get(build.PROP_NAME))
    hold_against(sc, part, name)
    W.mode(sc, "TENSION")
    r = model("quay")
    out = reimport.update_model(bpy.context, r, r["fr_cache"])
    W.update()
    assert LS.against(sc, W.crane(sc)) == (None, name, ""), out
    # … and not there any more: said by its name, no crash
    said = LS.after_model_update(sc, {W.crane(sc).sea_on[len(LS.THING):]: "gone:1"})
    assert len(said) == 1 and name in said[0]


# ---- 8: the 3D page --------------------------------------------------------------------------------------------------

def _page_scene(files):
    from fresing_render.blender import web3d_env
    sc = scene(files, "deck")
    sc.fresing.web3d.env_mode = "PROJECT"
    web3d_env.fill_from_project(sc)
    sc.fresing.web3d.animation_shown = True
    return sc


def test_the_page_of_a_film_not_built_yet(files, tmp_path):
    """Animation is ticked for the page but nothing is built: the ship moves on the page, the hook goes with her from its place on
    the still sea – not from where the winch had it at the frame shown."""
    import ride_page as R
    from test_lifting_sea_page import hung
    _a, _l, LS, VM, _vs = _m()
    sc = _page_scene(files)
    W.mode(sc, "ACTIVE")
    sc.frame_set(31)
    W.update()
    assert abs(W.hoist(sc).motion.delta_location.z) > 0.2
    page = R.Page(sc, tmp_path, True, True, "unbuilt")
    hooks = [o for o in hung(sc, page) if "HOOK" in o.name]
    with VM.at_rest(sc):
        want = {o.name: np.array(o.matrix_world)[:3, 3] for o in hooks}
    off = {o.name: float(np.abs(page.place(o, 0.0)[:3, 3] - want[o.name]).max()) for o in hooks}
    print(off)
    assert hooks and max(off.values()) < 1e-3


def test_the_page_with_the_cranes_sliders_beside_the_film(files, tmp_path):
    """The film's clip has the winch, a lead motion's slider has the crane without it; the export changes nothing."""
    import ride_page as R
    from fresing_render.blender import lead_motions, lifting
    from fresing_render.core import lead_motions as lm, web3d_lead as lead
    from test_lifting_sea_page import hung, off
    _a, _l, LS, VM, _vs = _m()
    sc = _page_scene(files)
    film = W.film(sc, 4.0, [(W.P, "Slew", 0.5, 2.0, 30.0)])
    W.mode(sc, "ACTIVE")
    slew = lifting.prefix(W.crane(sc)) + "Slew"
    lead_motions.add(sc, "Turn", [lm.Row(slew, 0.0, math.radians(50.0))])
    sc.fresing.lead_motions[0]["position"] = 0.0
    W.bake(sc, film)
    sc.frame_set(47)
    W.update()
    assert abs(W.hoist(sc).motion.delta_location.z) > 0.1
    keys, shown = W.keys(sc), float(W.hoist(sc).motion.delta_location.z)
    page = R.Page(sc, tmp_path, True, True, "lead")
    assert W.keys(sc) == keys and float(W.hoist(sc).motion.delta_location.z) == pytest.approx(shown, abs=1e-6)
    parts = hung(sc, page)
    assert off(sc, page, parts, (1, 47, sc.frame_end)) < 0.002
    ids = [page.nodes[o.name] for o in parts]
    for pct in (50.0, 100.0):
        got = lead.page_places(page.doc, page.binary, page.st["lead"], ids, [(0, pct)])
        with VM.at_rest(sc):
            lead_motions.apply(sc, sc.fresing.lead_motions[0], pct, refresh=True)
            W.update()
            want = np.array([np.array(o.matrix_world) for o in parts])
        assert np.abs(got[:, :3, 3] - want[:, :3, 3]).max() < 0.002, pct


# ---- 11: nothing may store the winch's offset ----------------------------------------------------------------------------

def _ops():
    from fresing_render.blender import animation, copy, deck_example as DE, lifting, lifting_deck, lifting_rope, surroundings

    def move(sc):
        c = W.crane(sc)
        lifting.place_at(c, Vector(lifting.location_of(c)) + Vector((-3.0, 0.0, 0.0)), lifting.heading_of(c) + 0.5)

    def rope(sc):
        lifting_rope.unreeve(sc, W.crane(sc))
        lifting_rope.reeve(sc, W.crane(sc))

    def ashore(sc):
        lifting_deck.stand_on(sc, W.crane(sc), None)

    def pose(sc):
        bpy.ops.fresing.pose_save("EXEC_DEFAULT", name="P1")
        DE.set_to(sc, W.crane(sc), Hoist=3000.0)
        sc.frame_set(60)
        bpy.ops.fresing.pose_apply("EXEC_DEFAULT", name="P1")

    def around(sc):
        surroundings.add_prop(sc, "PERSON")
        surroundings.ensure(sc, sc.fresing)

    def film(sc):
        W.bake(sc, W.film(sc, 2.0, [(W.P, "Hoist", 0.5, 1.0, 5000.0)]))
        sc.frame_set(44)
        animation.clear_keys(sc)

    def ship(sc):
        copy.sort_parts(sc, [o for o in lifting.crane_objects(sc, W.crane(sc)) if o.type == "MESH"][:3])
    return {"moved": move, "reeved": rope, "on the ground": ashore, "pose": pose, "surroundings": around, "film": film,
            "sorted": ship}


@pytest.mark.parametrize("what", ["moved", "reeved", "on the ground", "pose", "surroundings", "film", "sorted"])
def test_nothing_stores_the_rope_paid_out(files, what):
    """The same thing done with the winch off and with it on, half a metre of rope out: everything stands at the same place on a
    still sea, every joint has the same value."""
    _a, _l, LS, VM, _vs = _m()
    seen = {}
    for m in ("OFF", "ACTIVE"):
        sc = scene(files, "deck")
        W.mode(sc, m)
        sc.frame_set(31)
        W.update()
        assert (abs(W.hoist(sc).motion.delta_location.z) > 0.3) is (m == "ACTIVE")
        _ops()[what](sc)
        W.update()
        if m == "ACTIVE":
            W.mode(sc, "OFF")
            assert not curves(sc)
        sc.frame_set(31)
        W.update()
        from fresing_render.blender import joints
        with VM.at_rest(sc):
            seen[m] = {o.name: np.array(o.matrix_world) for o in sc.objects}
        seen[m]["joints"] = np.array([joints.get_value(j) for j in sc.fresing.joints])
    a, b = seen.values()
    assert set(a) == set(b)
    bad = {k: float(np.abs(a[k] - b[k]).max()) for k in a if np.abs(a[k] - b[k]).max() > 2e-5}
    assert not bad, sorted(bad.items(), key=lambda x: -x[1])[:5]


def test_hidden_parts_and_a_render(files, tmp_path):
    """The hook hidden while the mode is picked, shown again later; a render of frames works nothing out and draws it held."""
    from fresing_render.blender import lifting, logic
    _a, _l, LS, _vm, _vs = _m()
    sc = scene(files, "fleet")
    hooks = [o for o in lifting.crane_objects(sc, W.crane(sc)) if o.type == "MESH" and "HOOK" in o.name]
    logic.set_hidden_many(hooks, True)
    z = at_rest(sc)
    W.mode(sc, "ACTIVE")
    W.bake(sc, sc.fresing.animations[0])
    logic.set_hidden_many(hooks, False)
    W.update()
    assert np.abs(heights(sc) - z).max() < HOOK
    animation = _m()[0]
    animation.clear_keys(sc, forget=True)
    W.update()
    seen, n, name = [], LS.STATS["worked"], W.hoist(sc).motion.name

    def look(s, dg=None):
        if dg is not None:
            seen.append(s.objects[name].evaluated_get(dg).matrix_world.translation.z)
    bpy.app.handlers.frame_change_post.append(look)
    try:
        for f in range(1, 40, 3):
            sc.frame_set(f)
    finally:
        bpy.app.handlers.frame_change_post.remove(look)
    assert len(seen) == 13 and np.abs(np.array(seen) - z).max() < HOOK and LS.STATS["worked"] == n


# ---- 12: words -------------------------------------------------------------------------------------------------------

def test_every_missing_number_is_named(files):
    _a, _l, LS, _vm, _vs = _m()
    sc = scene(files, "deck")
    c = W.crane(sc)
    for mode, field, gone, word in (("ACTIVE", "speed", 0.0, "speed"), ("ACTIVE", "accel", 0.0, "acceleration"),
                                    ("ACTIVE", "delay_known", False, "reaction time"), ("TENSION", "speed", 0.0, "speed"),
                                    ("PASSIVE", "unit_stroke", 0.0, "stroke"), ("PASSIVE", "unit_period", 0.0, "period")):
        was = getattr(c.winch, field)
        setattr(c.winch, field, gone)
        assert word in LS.refusal(sc, c, mode), (mode, field)
        with pytest.raises(ValueError, match=word):
            LS.set_mode(sc, c, mode)
        assert c.sea_mode == "OFF" and not curves(sc)
        setattr(c.winch, field, was)
    assert "deck" in LS.refusal(sc, c, "TENSION")
    c.winch.modes = set()
    assert all("not ticked" in LS.refusal(sc, c, m) for m in ("ACTIVE", "PASSIVE", "TENSION")) and not LS.refusal(sc, c, "OFF")


def test_no_word_judges_it():
    """Nothing the panel, Build or a tooltip can say has 'safe' in it."""
    from fresing_render.blender import winch_sea as LS, ops_winch_sea as OPS
    texts = [str(x) for row in LS.MODES for x in row] + [OPS.FRESING_OT_lifting_sea_mode.__doc__,
                                                         OPS.FRESING_OT_lifting_sea_against.__doc__]
    for d in (LS.CRANE_PROPS, LS.WINCH_PROPS):
        texts += [str(p.keywords.get("description", "")) for p in d.values()]
    for mode in (K.OFF, K.PASSIVE, K.ACTIVE, K.TENSION):
        for limit in (0.0, 0.001, 0.4):
            for film in (False, True):
                texts.append(core.words(core.Numbers(1.0, None if mode == K.OFF else 0.2, 0.8, limit, film), mode))
    for name in ("winch_sea.py", "ops_winch_sea.py"):
        with open(os.path.join(os.path.dirname(LS.__file__), name), encoding="utf-8") as f:
            texts += re.findall(r'"([^"\n]*)"', f.read())
    assert len(texts) > 60 and not [t for t in texts if re.search(r"\b(un)?safe", t, re.I)]


def test_the_panel_one_line_and_nothing_worked_out(files):
    """Drawn in every state: the same rows, one line that ends once, nothing worked out and nothing written while it draws."""
    from fresing_render.blender import ui_lifting_deck as UI
    from test_flex_panel import Layout
    animation, _l, LS, VM, _vs = _m()
    sc = scene(files, "deck")
    c, rows = W.crane(sc), []

    def draw(what):
        LS._NUMBERS.clear()
        n, keys, errors, texts = LS.STATS["worked"], W.keys(sc), [], []
        UI._at_sea(Layout(errors, texts), bpy.context, sc, c)
        assert not errors and LS.STATS["worked"] == n and W.keys(sc) == keys, what
        text = LS.line(sc, c)[0]
        assert text and "\n" not in text and not text.endswith(".") and ".." not in text, (what, text)
        LS._tick()
        rows.append(sum(t in ("Winch at sea:", "Holds still against:", "Off", "Passive", "Active", "Tension") for t in texts))
        return LS.line(sc, c)[0]
    said = [draw("off")]
    W.mode(sc, "ACTIVE")
    said.append(draw("active"))
    W.mode(sc, "PASSIVE")
    said.append(draw("passive"))
    c.winch.unit_period = 0.0
    W.update()
    said.append(draw("a number gone"))
    c.winch.unit_period = 30.0
    W.bake(sc, W.film(sc, 2.0))
    said.append(draw("built"))
    VM.settings(sc).enabled = False
    VM.changed(sc)
    said.append(draw("no motion"))
    assert len(set(rows)) == 1 and len(set(said)) == 6 or len(set(said)) == 5, said


def test_the_passive_unit_in_the_cranes_file():
    """What a file can hold: read back as written; nonsense is said, not read as a number."""
    unit = {"stroke": 5.0, "period": 30.0, "load_min": 0.5, "load_max": 8.0}
    block = D.winch_block(1.0, 0.8, 0.1, {"passive"}, None, None, unit)
    assert D.winch_numbers({"winch": block})["passive"] == unit
    assert D.winch_numbers({"winch": {"speed": 1.0}})["passive"] == dict.fromkeys(unit)
    assert "passive" not in D.winch_block(1.0, 0.8, 0.1, {"passive"}, None, None, {"stroke": 0.0, "period": None})
    base = {"stands_on": "vessel"}
    good = D.file_problems({**base, "winch": {"passive": unit}})
    for bad in ([], "5", {"stroke": "5"}, {"stroke": -1.0}, {"period": 0}, {"period": True}, {"load_max": float("nan")}):
        assert len(D.file_problems({**base, "winch": {"passive": bad}})) > len(good), bad
        got = D.winch_numbers({"winch": {"passive": bad}})["passive"]
        assert all(v is None or isinstance(v, float) for v in got.values()), (bad, got)
