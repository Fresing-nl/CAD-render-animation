"""Check 1036a in a fresh Blender Python process. From the repository root run

    ~/venv/bin/python tasks/1036/a/check.py

The scene, picking, Send operator's input handling and Build are real. In place
of a window this supplies a top view and two left presses followed by Enter.
It cannot check drawing, button placement, the event loop or undo.
"""
import sys
from pathlib import Path
from types import SimpleNamespace as NS

import bpy
import numpy as np
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

import fresing_render
from fresing_render.blender import animation, drive_view as V, ops_rail_drive as O, queue, rail_drive as T, rail_points, rails
from fresing_render.core import rail_make as M, rail_net as N
from fresing_render.core.vehicles import consist
from test_rail_drive_app import off_rails, world


class Send:
    """Bind the modal handlers outside Blender's window manager. Only the successful path is used."""
    _end = O._Click._end
    for name in ("_key", "_click", "_pick", "_done", "_said", "_tool", "modal"):
        locals()[name] = getattr(O.FRESING_OT_train_send, name)

    def report(self, level, msg):
        print(msg)


def send(sc, it, dest):
    projection = Matrix(((1 / 300, 0, 0, -0.8), (0, 1 / 200, 0, -0.25), (0, 0, -1 / 500, 0), (0, 0, 0, 1)))
    view = NS(view_matrix=Matrix.Identity(4), perspective_matrix=projection, window_matrix=projection,
              is_perspective=False, view_perspective="ORTHO")
    area = NS(spaces=NS(active=NS(region_3d=view)))
    reg = NS(width=3600, height=2400, x=0, y=0)
    ctx = bpy.context
    bpy.ops.object.select_all(action="DESELECT")
    ctx.view_layer.update()
    top = T.cars(sc, it)[0]
    op = Send()
    op.tool = V.STATE["tool"] = op._tool(ctx, area, reg)
    assert op.tool.trip is None
    for target in (top.matrix_world.translation[:], dest):
        x, y = V.pixels(reg, view, [target])[0]
        result = op.modal(ctx, NS(type="LEFTMOUSE", value="PRESS", mouse_x=x, mouse_y=y))
        assert result == {"RUNNING_MODAL"} and op.tool.trip is not None
    assert len(op.tool.trip.goals) == 1
    assert op.modal(ctx, NS(type="RET", value="PRESS")) == {"FINISHED"}
    assert len(T.read(it).goals) == 1 and T.read(it).goals[0].track == "t2"
    assert len(animation.active(sc).blocks) == 1


def spacing(sc, it, ride, frames):
    tops = T.cars(sc, it)
    worst, clearance = 0, np.inf
    for f in frames:
        sc.frame_set(int(f))
        matrices = [world(sc, ob) for ob in tops]
        for j in range(5):
            car, following = ride.train.vehicles[j:j + 2]
            x, y = matrices[j:j + 2]
            axis = x[:3, 0] + y[:3, 0]
            axis /= np.linalg.norm(axis)
            rear = x[:3, 3] - car.length / 2 * x[:3, 0]
            front = y[:3, 3] + following.length / 2 * y[:3, 0]
            worst = max(worst, abs((rear - front) @ axis))
            # Separate the full widths at the headstocks, excluding compressible buffers.
            left = rear + car.ends["rear"][3] * x[:3, 0]
            right = front - following.ends["front"][3] * y[:3, 0]
            corners = 1.8 * (abs(axis @ x[:3, 1]) + abs(axis @ y[:3, 1]))
            clearance = min(clearance, (left - right) @ axis - corners)
    print("coupling centre error and body clearance (m)", worst, clearance)
    assert worst < 0.005 and clearance > 0


def check(country, loco):
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    cars = consist.new(loco, "open", "hopper", "tank", "coils", "flat_stakes")
    net = N.Net(country, (N.Track("t1", ((0, 0), (510, 0)), use="yard"),))
    net, node, branch = M.branch(net, "t1", 160, ((315, 20), (470, 165)), radii=(180,))
    w = rails.put(sc, net)
    assert not w.problems and min(b.r for b in w.tracks[branch].bends) == 180
    it = T.put(sc, cars["cars"], N.Place("t1", 115))
    assert len(T.cars(sc, it)) == 6
    send(sc, it, w.tracks[branch].at(np.array([335.0])).mid[0])
    ride = T.ride_of(sc, it)
    a = animation.active(sc)
    res = animation.bake(sc, a)
    assert not res.get("warnings") and not ride.notes
    fps = animation.fps_of(a)
    first, last = queue.job_piece({}, res["frames"])
    print("Server frames", first, last, "train samples", T.STATS["frames"])
    expected = max(T.STATS["frames"], 1 + round((ride.seconds + a.tail) * fps))
    assert first == 1 and last == sc.frame_end == expected
    frames = np.unique(np.linspace(1, int(ride.seconds * fps), 41).astype(int))
    side, over, turn = off_rails(sc, it, ride, map(int, frames))
    print("wheel sideways, height (m) and roll error (rad)", side, over, turn)
    assert max(side, over) < 0.003
    q = ride.on(np.arange(0, ride.seconds, 1 / fps))
    gap = max(np.abs(q.coupling(i, sway=False)["gap"]).max() for i in range(5))
    print("buffer travel (m)", gap)
    assert gap < 0.12
    spacing(sc, it, ride, frames)
    assert rail_points.find(sc, node, 0).animation_data.action
    for start, stop, pt, k, pos in ride.passes:
        sc.frame_set(round(1 + (start + stop) * fps / 2))
        assert abs(rail_points.value(sc, pt, k) - pos) < 0.0001
    print("PASS", country, loco)


if __name__ == "__main__":
    fresing_render.register()
    try:
        for country in sys.argv[1:] or ("NL", "US", "SE"):
            for loco in ("electric_six", "diesel_six", "shunter_new"):
                check(country, loco)
    finally:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()
