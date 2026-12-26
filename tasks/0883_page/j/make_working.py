"""The two pictures of "Make it a working crane": the same place before and after (``python tasks/0883_page/j/make_working.py <folder>``, ~1 minute)."""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(os.path.dirname(os.path.dirname(HERE)))]


def main(folder, width=1200, samples=24):
    import bpy
    from mathutils import Matrix, Vector
    import fresing_render
    from fresing_render.blender import lifting, vehicle_crane as C, vehicles as B
    import make_pictures as M
    from tools.vehicle_sheet import _stage
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    B.FOLDER[0] = ""
    scene = bpy.context.scene
    v = B.add(scene, M.spec_of(M.truck("site", "8x4", body="flat", crane_size="l", crane_pose="work", crane_turn=60), M.RED), (0, 0, 0))
    B.set_level(v, "NEAR")

    cam, sun = _stage(scene)

    def shoot(name):
        r = scene.render
        r.engine, scene.cycles.samples, scene.cycles.use_denoising = "CYCLES", samples, True
        r.resolution_x, r.resolution_y, r.resolution_percentage = width, round(width * .625), 100
        r.image_settings.file_format, r.image_settings.quality = "JPEG", 88
        a, aim = math.radians(118), Vector((-5.0, 2.0, 5.0))
        at = Vector((aim.x + 30 * math.cos(a), aim.y + 30 * math.sin(a), 2.0))
        cam.matrix_world = Matrix.Translation(at) @ (at - aim).to_track_quat("Z", "Y").to_matrix().to_4x4()
        side = Vector((math.cos(a), math.sin(a), 0))
        sun.matrix_world = (Matrix.Rotation(math.radians(38), 3, "Z") @ side + Vector((0, 0, .95))).to_track_quat("Z", "Y").to_matrix().to_4x4()
        r.filepath = os.path.join(folder, name)
        bpy.ops.render.render(write_still=True)
    shoot("working_before.jpg")
    crane = C.swap(bpy.context, v)
    lifting.apply_pose(scene, crane, "Working")
    print(crane.name, lifting.pose_names(crane))
    shoot("working_after.jpg")


if __name__ == "__main__":
    main(sys.argv[1])
