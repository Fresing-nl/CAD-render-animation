"""Test tour set "spool": Drum and carousel spooling – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

import math

from ..tour import Build, MOTION, SPOOL_ANIM, _camera, _check, _look, _shot, _update, stop, tour_set


@tour_set("spool", "Drum and carousel spooling", "test_spool.step", added="0.2.85", changed="0.2.652", order=200)
def build_spool(b: Build):
    from .. import spool
    sc = b.scene
    _look("PRODUCT")
    made = spool.set_up_test_model(sc)
    _check(made["animation"] == SPOOL_ANIM, f"the animation is called '{made['animation']}'")
    spool.add_full_range_steps(sc, SPOOL_ANIM)          # task 0174: the drum filled and emptied, the carousel emptied
    for name in made["spools"]:
        sp = spool.find(sc, name)
        _check(sp is not None and not sp.problem, f"'{name}': {sp.problem if sp is not None else 'missing'}")
    _update()
    _camera(b, "ISO", "Tour view")
    shot = _shot(b, "Tour: spooling")
    a = sc.fresing.animations[made["animation"]]
    a.start_shot = shot.name
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"


def _check_spool(scene):
    """Along the built animation: the drum turned and the level wind went along with the wrap being paid out, the
    carousel turned and its arm swung out; each cable leaves its spool on the circle of its layer."""
    import numpy as np

    from ...core import spool as S
    from .. import joints, spool
    sps = [spool.find(scene, n) for n in ("Drum", "Carousel")]
    _check(all(sp is not None for sp in sps), "a drum or carousel is missing")
    seen = {sp.name: [] for sp in sps}
    off = 0.0
    for f in sorted(set(range(scene.frame_start, scene.frame_end + 1, 25)) | {scene.frame_end}):
        scene.frame_set(f)
        _update()
        for sp in sps:
            from .. import paths
            path = spool.path_of(scene, sp)
            p = spool.payout(scene, sp)
            start = np.asarray(paths.shape_now(scene, paths.find(scene, sp.cable))[0], dtype=float)
            loc = np.linalg.inv(spool.frame_cad(scene, sp, {})) @ np.r_[start, 1.0]
            _phi, _a, r, _k = S.at(path, np.array([sp.wound - p]))
            off = max(off, abs(math.hypot(loc[0], loc[1]) - float(r[0])))
            seen[sp.name].append([p, joints.get_value(joints.find(scene, sp.joint))] +
                                 [joints.get_value(joints.find(scene, fl.joint)) for fl in sp.followers])
    drum, car = np.array(seen["Drum"]), np.array(seen["Carousel"])
    six = int(np.argmin(np.abs(np.array([f for f in sorted(set(range(scene.frame_start, scene.frame_end + 1, 25))
                                                            | {scene.frame_end})]) - (scene.frame_start + 200))))
    _check(drum[six, 0] > 5.9 and car[six, 0] > 5.9, "the cables did not pay out 6 m")
    _check(abs(drum[six, 1]) > 30.0, f"the drum turned only {math.degrees(abs(drum[six, 1])):.0f}°")
    _check(np.ptp(drum[:six + 1, 2]) > 0.1, "the level wind did not go along the drum")
    # 6 m off the top layer from r 1.20 outwards: 6 / 1.24 … 6 / 1.20 = 4.8 … 5.0 rad (task 0263: the carousel x 2)
    _check(abs(car[six, 1]) > 4.5, f"the carousel turned only {math.degrees(abs(car[six, 1])):.0f}°")
    _check(np.ptp(car[:six + 1, 2]) > 0.05, "the arm did not swing out with the layer")
    _check(off < 5e-4, f"a cable leaves its spool {off * 1000:.2f} mm off the circle of its layer")
    full = _check_full_spools(scene, sps)
    return (f"drum {math.degrees(abs(drum[six, 1])) / 360.0:.1f} turns, level wind {np.ptp(drum[:, 2]) * 1000:.0f} mm, "
            f"carousel {math.degrees(abs(car[six, 1])):.0f}°, arm {math.degrees(np.ptp(car[:, 2])):.1f}°; "
            f"leave points on their layer to {off * 1000:.2f} mm; {full}")


def _check_full_spools(scene, sps) -> str:
    """Task 0174: every layer is cable – at frames through the fill and the emptying (``spool.add_full_range_steps``)
    the full layers shown are the right ones and, with the moving rope, one cable from the anchor to the leave point
    (no gap of more than 1 mm); the drum full shows every layer, both empty show none."""
    import numpy as np

    from ...core import spool as S
    from .. import spool
    worst, most = 0.0, {sp.name: 0 for sp in sps}
    fewest = {sp.name: 10**9 for sp in sps}
    for f in sorted(set(range(scene.frame_start + 200, scene.frame_end + 1, 10)) | {scene.frame_end}):
        scene.frame_set(f)
        _update()
        for sp in sps:
            path = spool.path_of(scene, sp)
            p = spool.payout(scene, sp)
            want = S.shown_layers(path, float(sp.wound), np.array([p]))[0]
            layers = spool.layer_objects(scene, sp)
            got = np.array([not ob.hide_viewport for ob in layers], bool)
            _check(len(layers) == path.layer_count - 1 and np.array_equal(want, got),
                   f"'{sp.name}' at frame {f}: layers shown {got.astype(int).tolist()}, wanted "
                   f"{want.astype(int).tolist()}")
            on = min(max(float(sp.wound) - p, 0.0), float(path.total))
            spans = [(float(lo), float(hi)) for (lo, hi), shown in zip(S.layer_spans(path)[:-1], got) if shown]
            spans.append((float(S.drawn_from(path, float(sp.wound), np.array([p]))[0]), on))
            reach = 0.0
            for lo, hi in sorted(spans):
                worst = max(worst, lo - reach)
                reach = max(reach, hi)
            if on > 1e-3:
                worst = max(worst, abs(reach - on))
            most[sp.name] = max(most[sp.name], int(got.sum()))
            fewest[sp.name] = min(fewest[sp.name], int(got.sum()))
    drum = next(sp for sp in sps if sp.name == "Drum")
    n_drum = spool.path_of(scene, drum).layer_count - 1
    _check(worst < 1e-3, f"the drawn cable has a gap of {worst * 1000:.1f} mm")
    _check(most["Drum"] == n_drum and fewest["Drum"] == 0, f"the drum showed {fewest['Drum']} … {most['Drum']} of "
           f"its {n_drum} full layers (wanted all when full, none when empty)")
    _check(fewest["Carousel"] == 0, "the carousel was not emptied")
    return (f"drum filled ({n_drum + 1} layers) and emptied, carousel emptied and filled ({most['Carousel']} full "
            f"layers), one cable to {worst * 1000:.2f} mm")


stop("spool", MOTION, "spool", "Drum and carousel spooling",
     "Left, the winch: the wire comes off the drum wrap by wrap and the level wind goes along with it, so the wire "
     "runs straight to its sheave. Right, the carousel: its top layer gets smaller turn by turn (paid out "
     "towards the rim) and the arm swings out so its guide stays over the turn being paid out. Then, fast: the drum "
     "winds its wire fully in – every layer is wire, with its climbs at the flanges – and pays it all out to its "
     "anchor; the carousel pays its cable all out (every layer cable, one after the other, down to its core) and "
     "winds it back in. No grey sleeve or ring under the top layer. On the full drum each layer lies in the grooves "
     "of the one below and rides up over it where they cross: the outer layers show a gentle ripple, no wire sinks "
     "into another; the wire eases off the drum towards its sheave without a kink.",
     where="4 Motion > Drums and carousels", animation=SPOOL_ANIM, play=True, since="0.2.85", check=_check_spool,
     auto="clip", changed="0.2.321", order=650)


def _check_drum_turns(scene):
    """Task 0845b: the drum's one joint turns its barrel, flanges and shaft; the winch's frame stands still, and the
    window lists it without a tick."""
    from .. import build, joints, spool, winch
    sp = spool.find(scene, "Drum")
    _check(sp is not None, "the drum is missing")
    now = {o.get(build.PROP_NAME) for o in winch.turns_with(scene, joints.find(scene, sp.joint))}
    _check(sp.part.get(build.PROP_NAME) in now, f"the drum itself does not turn with '{sp.joint}'")
    still = [n for n in now if winch.STILL.search(n)]
    _check(not still, f"{still} turn with the drum")
    rows = winch.question(scene, sp.joint, True)
    _check(all(on == (n in now) for n, _obs, on in rows), "a tick in the window does not say what turns")
    return f"{', '.join(sorted(now))} turn with '{sp.joint}'; {len(rows)} other parts listed"


stop("drum_turns", MOTION, "spool", "What turns with the drum",
     "One joint turns the whole drum. Choose the drum in the list and press What turns…: a window lists the parts near "
     "it, ticked when they turn. The winch's frame has no tick: it stands still. Close the window without OK.",
     where="4 Motion > Drums and carousels > What turns…", shot="Tour: spooling", since="0.2.652", check=_check_drum_turns,
     order=655)
