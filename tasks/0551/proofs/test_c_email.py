import sys
sys.path.insert(0, "/home/user/CAD-render-animation/tests")
import pytest
bpy = pytest.importorskip("bpy")
from test_email_clip import addon, crane, _film_with_boom_up  # noqa
from fresing_render.blender import animation, build, cameras, email_clip, logic, states
from fresing_render.core import email_clip as EC


def test_fit_ignores_the_films_start_scene(crane):
    film = _film_with_boom_up(crane)
    states.save_shot(crane, "Film start")
    film.start_shot = "Film start"                       # the film starts with every part shown
    boom = next(o for o in crane.objects if o.get(build.PROP_NAME) == "BOOM.ASM")
    logic.set_hidden(boom, True)                         # the user hid the boom in the view meanwhile
    info = email_clip.make(crane, EC.FILM)
    a = info["animation"]
    print("\nfitted (as the clip says):", info["fitted"])
    animation.bake(crane, a)                             # as the queue does: the clip's start scene first
    print("boom hidden at render?", boom.hide_render)
    pts = cameras.points_over_frames(crane, [1, animation.frame_of(a, 4.0), animation.frame_of(a, 5.0)])
    r = crane.render
    size = (r.resolution_x, r.resolution_y)
    r.resolution_x, r.resolution_y = 960, 540
    try:
        print("reach of the whole crane in the clip's picture:", cameras.reach(info["camera"], cameras.aspect_of(crane), pts))
    finally:
        r.resolution_x, r.resolution_y = size
