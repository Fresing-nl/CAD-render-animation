"""Test tour set "tracks": Tracks and a belt – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

import math

from ..tour import Build, MOTION, _animation, _camera, _check, _look, _shot, _update, stop, tour_set

TRACKS_ANIM = "Tracks"


@tour_set("tracks", "Tracks and a belt", "test_tracks.step", added="0.2.87", changed="0.2.374", order=260)
def build_tracks(b: Build):
    from .. import tracks
    sc = b.scene
    _look("PRODUCT")
    made = tracks.set_up_test_model(sc)
    _check(made["animation"] == TRACKS_ANIM, f"the animation is called '{made['animation']}'")
    for it in tracks.items(sc):
        text, level = tracks.status(sc, it)
        _check(level == "OK", f"'{it.name}': {text}")
    _update()
    _camera(b, "ISO", "Tour view")
    shot = _shot(b, "Tour: tracks")
    a = sc.fresing.animations[made["animation"]]
    a.start_shot = shot.name
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"
    tracks.add_test_motor(sc)       # task 0529: a motor on a shaft of its own for the stop "track_drive"
    m = _animation(b, TRACK_DRIVE_ANIM, shot.name)
    blk = m.blocks.add()
    blk.kind, blk.joint, blk.start, blk.duration, blk.easing = "MOTOR", TRACK_MOTOR, 0.0, 4.0, "LINEAR"
    blk.speed_rpm = TRACK_MOTOR_RPM


TRACK_MOTOR = "Belt motor"               # task 0529: a joint the belt follows in the stop "track_drive" (tracks.TEST_MOTOR)

TRACK_DRIVE_ANIM = "Belt on its motor"

TRACK_MOTOR_RPM = 30.0


def _belt_on_motor(scene, on: bool) -> None:
    """The stop "track_drive" makes the belt follow the motor (its radius taken from pulley A); every other stop of
    the set runs it on its own speed joint. Changing it changes the wheels' couplings, so the stop's animation is built
    again."""
    from .. import animation, tracks
    it = tracks.find(scene, "Belt")
    want = TRACK_MOTOR if on else ""
    if it is None or it.drive == want:
        return
    it.drive = want
    it = tracks.find(scene, "Belt")
    if on:
        wa = next(w for w in it.wheels if w.name == "BELT PULLEY A")
        it.drive_radius = 1.0 / float(wa.rate)
    a = scene.fresing.animations.get(TRACK_DRIVE_ANIM if on else TRACKS_ANIM)
    if a is not None and scene.fresing.anim_baked != a.name:
        animation.bake(scene, a)
        scene.frame_set(scene.frame_start)


def _belt_own_speed(scene) -> None:
    _belt_on_motor(scene, False)


def _belt_follows_motor(scene) -> None:
    _belt_on_motor(scene, True)


def _check_track_drive(scene):
    """Along "Belt on its motor": the belt ran radius x the motor's turn (round the loop), its hinges on the loop,
    pulley A turned exactly as the motor."""
    from .. import joints, tracks
    it = tracks.find(scene, "Belt")
    _check(it is not None and it.drive == TRACK_MOTOR, "the belt does not follow the motor")
    wa = next(w for w in it.wheels if w.name == "BELT PULLEY A")
    pulley = wa.joint
    off = slip = turn = 0.0
    for f in sorted(set(range(scene.frame_start, scene.frame_end + 1, 20)) | {scene.frame_end}):
        scene.frame_set(f)
        _update()
        x = joints.get_value(joints.find(scene, TRACK_MOTOR)) * it.drive_radius
        t = tracks.travel_now(scene, it)
        slip = max(slip, min(abs(t - x % it.length), abs(t - (-x) % it.length), it.length - abs(t - x % it.length)))
        mot, pa = joints.find(scene, TRACK_MOTOR), joints.find(scene, pulley)   # (not held over travel_now)
        turn = max(turn, abs(abs(joints.get_value(pa)) - abs(joints.get_value(mot))))
        for ob in [o for o in tracks.parts_of(scene, it) if o.get(tracks.ROLE) == "link"][::3]:
            a, b = tracks.hinge_world(scene, it, ob)
            off = max(off, float(tracks.off_loop(scene, it, [a, b]).max()))
    ran = abs(joints.get_value(mot)) * it.drive_radius
    _check(ran > 0.5, f"the motor ran the belt only {ran:.2f} m")
    _check(slip < 1e-4, f"the belt is {slip * 1000:.2f} mm off radius x the motor's turn")
    _check(turn < 1e-4, "pulley A does not turn as the motor")
    _check(off < 1e-4, f"a link's hinge is {off * 1000:.2f} mm off its loop")
    return (f"the motor turned {math.degrees(abs(joints.get_value(mot))):.0f}°, the belt ran {ran:.3f} m with it "
            f"(to {slip * 1000:.3f} mm), hinges on the loop to {off * 1000:.3f} mm")


def _check_tracks(scene):
    """Along the built animation: every link's two hinges on its loop one pitch apart, the tensioner's gripping pads
    ran as far as the cable, the sprockets turned one tooth per link, the top track lifted and came back."""
    import numpy as np

    from .. import joints, paths, tracks
    its = [tracks.find(scene, n) for n in tracks.TEST_TRACKS]
    _check(all(it is not None for it in its), "a track is missing")
    cab = joints.find(scene, paths.find(scene, tracks.TEST_CABLE).joint)
    lift = joints.find(scene, tracks.TEST_LIFT)
    tilt = joints.find(scene, tracks.TEST_TILT)
    off = chord = 0.0
    lifts, tilts = [], []
    for f in sorted(set(range(scene.frame_start, scene.frame_end + 1, 25)) | {scene.frame_end}):
        scene.frame_set(f)
        _update()
        lifts.append(joints.get_value(lift))
        tilts.append(joints.get_value(tilt) if tilt is not None else 0.0)
        for it in its:
            for ob in [o for o in tracks.parts_of(scene, it) if o.get(tracks.ROLE) == "link"][::5]:
                a, b = tracks.hinge_world(scene, it, ob)
                chord = max(chord, abs(float(np.linalg.norm(b - a)) - it.pitch))
                off = max(off, float(tracks.off_loop(scene, it, [a, b]).max()))
    ran = joints.get_value(cab)
    bot = its[0]
    run = tracks.travel_now(scene, bot)
    run = min(run, bot.length - run)
    want = ran % bot.length
    want = min(want, bot.length - want)
    spr = joints.find(scene, bot.wheels[0].joint)
    turn = abs(joints.get_value(spr))
    _check(ran > 1.9, f"only {ran:.2f} m of cable ran")
    _check(abs(run - want) < 1e-4, f"the pads ran {run:.4f} m, the cable {want:.4f} m (round the loop)")
    _check(abs(turn - abs(bot.wheels[0].rate) * ran) < 1e-4, "a sprocket does not turn one tooth per link")
    _check(off < 1e-4, f"a link's hinge is {off * 1000:.2f} mm off its loop")
    _check(chord < 5e-5, f"a link's hinges are {chord * 1000:.3f} mm from one pitch apart")
    _check(max(lifts) > 0.14 and abs(lifts[-1] + 0.002) < 1e-4, "the top track did not lift and squeeze")
    _check(math.degrees(max(tilts)) > tracks.TEST_TILT_DEG - 0.1 and abs(tilts[-1]) < 1e-4,
           f"the tensioner tilted {math.degrees(max(tilts)):.1f}° (and back)")
    return (f"{ran:.2f} m of cable, the pads with it to {abs(run - want) * 1000:.2f} mm, sprocket "
            f"{math.degrees(turn):.0f}°; hinges on their loops to {off * 1000:.3f} mm, one "
            f"pitch apart to {chord * 1000:.3f} mm; top track lifted {max(lifts) * 1000:.0f} mm, the tensioner tilted "
            f"{math.degrees(max(tilts)):.1f}°")


stop("tracks", MOTION, "tracks", "Tensioner tracks and a belt",
     "Front, the tensioner: the cable runs through at 15 m/min and the pads of both tracks run round their sprockets "
     "with it – the pads that hold the cable move exactly as fast as the cable. The top track lifts 150 mm (its pads "
     "keep running; the rods of its two lift cylinders slide up into the barrels on the portal) and comes back down "
     "to squeeze the cable 2 mm. Meanwhile the whole tensioner tilts 6° on its hinge and back, pushed up by the tilt "
     "cylinder under its deck: the tracks, their pads and the cable go with it and keep running. Behind, a belt of "
     "separate links runs round three pulleys of different size; all wheels turn with the chain.",
     where="4 Motion > Tracks and belts", animation=TRACKS_ANIM, play=True, since="0.2.87", check=_check_tracks,
     auto="clip", changed="0.2.177", setup=_belt_own_speed, order=660)

stop("track_drive", MOTION, "tracks", "A belt that follows a motor",
     "The belt now follows a motor on a shaft of its own (Follows: 'Belt motor', its radius taken from pulley A): the "
     "motor turns at 30 rpm for 4 s and the belt's links run round the three pulleys with it, exactly as far as pulley "
     "A's radius times the motor's turn. Pulley A turns exactly as the motor; the cable and the tensioner stand "
     "still.", where="4 Motion > Tracks and belts > Follows", animation=TRACK_DRIVE_ANIM, play=True, since="0.2.374",
     check=_check_track_drive, setup=_belt_follows_motor, auto="clip", order=670)
