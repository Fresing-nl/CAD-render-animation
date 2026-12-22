"""Study 0808: one plain light set-up for the clips (Cycles on the processor)."""
import bpy
from mathutils import Vector


def light(sc, cam_at, look_at, lens=45.0, size=(960, 540), samples=20, look="PRODUCT"):
    f = sc.fresing                                               # the app's own light: the product studio, or the sea's day
    assert bpy.ops.fresing.light_look(look=look) == {"FINISHED"}
    if look == "PRODUCT":
        f.background, f.background_color = "COLOR", (0.80, 0.83, 0.86)
    bpy.context.view_layer.update()
    c = bpy.data.objects.new("Clip camera", bpy.data.cameras.new("Clip camera"))
    c.data.lens, c.data.clip_end = lens, 5000
    c.location = cam_at
    c.rotation_euler = (Vector(look_at) - Vector(cam_at)).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(c)
    sc.camera = c
    r = sc.render
    r.engine, sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising = "CYCLES", "CPU", samples, True
    sc.cycles.max_bounces = 4
    r.resolution_x, r.resolution_y, r.resolution_percentage = *size, 100
    r.use_persistent_data = True
    r.image_settings.file_format = "PNG"
    for o in sc.objects:                                         # the joints' empties never render; nothing else to hide
        if o.type == "EMPTY":
            o.hide_render = True
    return c


