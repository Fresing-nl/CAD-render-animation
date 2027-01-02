"""A camera inside a metro car or a tram (task 0905h): it takes a seat, stands at a door or looks along the car, rides with it, and the car gets its inside ("Full detail") – only then, as the
inside is large. The places: ``core/vehicles/trains/saloon/eyes.py``."""
from __future__ import annotations

import bpy
from bpy.props import StringProperty

from ..core.vehicles import spec as SP
from . import ops_vehicles as O, vehicles as B

NEAR = .02                                       # metres: what stands closer to the lens is not seen


def places(root) -> list:
    from ..core.vehicles.trains.saloon.eyes import eyes
    sp = B.spec(root) if root is not None and B.is_vehicle(root) else None
    return eyes(sp) if sp else []


def add_camera(scene, root, eye):
    """The camera, a child of the car: in a train that drives it goes along."""
    from mathutils import Matrix, Vector

    from . import cameras
    at, to = Vector(eye.at), Vector(eye.to)
    cam = cameras.add_camera(scene, "FRONT", eye.lens, f"Inside {eye.label[0].lower()}{eye.label[1:]}")
    cam.data.clip_start = NEAR
    cam.parent = root
    cam.matrix_parent_inverse = Matrix.Identity(4)
    cam.matrix_basis = Matrix.Translation(at) @ (at - to).to_track_quat("Z", "Y").to_matrix().to_4x4()
    scene.camera = cam
    return cam


class FRESING_OT_veh_inside(O._Selected, bpy.types.Operator):
    """Puts a camera inside the selected metro car or tram"""
    bl_idname = "fresing.veh_inside"
    bl_label = "Camera inside"
    bl_options = set()

    place: StringProperty(default="seat", options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def poll(cls, context):
        if not super().poll(context):
            return False
        sp = B.spec(O.selected(context)[0])
        if not (sp and SP.can_be_full(sp) and sp["kind"].startswith("rail")):
            cls.poll_message_set("Only metro cars and trams have an inside for a camera so far")
            return False
        return True

    @classmethod
    def description(cls, context, properties):
        says = {"seat": "Sits on a seat and looks across the car", "door": "Stands beside a door and looks along the car", "end": "Stands at one end and looks along the whole car",
                "cab": "Stands in the driver's cab and looks over the desk at the way ahead"}
        return says.get(properties.place, cls.__doc__) + ". The camera rides with the car. The car gets Full detail: the first time that takes 10 seconds to 3 minutes"

    def execute(self, context):
        root, scene = O.selected(context)[0], context.scene
        eye = next((e for e in places(root) if e.id == self.place), None)
        if eye is None:
            self.report({"WARNING"}, "This car has no driver's cab" if self.place == "cab" else "This car has no such place")
            return {"CANCELLED"}
        sp, uid, says = B.spec(root), root.session_uid, "The camera is inside the car. Press 0 on the number pad to look through it"
        if SP.is_full(sp):
            add_camera(scene, root, eye)
            from .ops_panels import undo_step
            undo_step("Camera inside")
            self.report({"INFO"}, says)
            return {"FINISHED"}

        def then(context) -> None:                                        # time may have gone by while the inside was made
            car = next((r for r in B.vehicles(context.scene) if r.session_uid == uid), None)
            if car is not None:
                add_camera(context.scene, car, eye)
        return O._changed(self, context, [(root, SP.change(sp, quality=SP.FULL))], [], then)


class FRESING_MT_veh_inside(bpy.types.Menu):
    bl_label = "Camera inside"
    bl_description = "Puts a camera inside a metro car or a tram: on a seat, at a door, or looking along the car"

    def draw(self, context):
        for k, text in (("seat", "From a seat"), ("door", "At the door"), ("end", "Along the whole car"), ("cab", "Behind the driver")):
            self.layout.operator("fresing.veh_inside", text=text, icon="CAMERA_DATA").place = k


def trial(scene, metric=lambda name, s: None) -> str:
    """The PC check's (task 0905h): one of two equal trams gets a camera on a seat and its inside, goes back and stays the tram it was."""
    import time
    sp = SP.new("rail_tram", design="rail_tram_short", seed=3)
    a, b = B.add(scene, sp, (0.0, 0.0, 0.0), name="Tram with a camera"), B.add(scene, sp, (0.0, 9.0, 0.0), name="Tram beside it")
    text, was = a[B.TEXT], b[B.TEXT]
    t = time.perf_counter()
    B.change(scene, a, quality=SP.FULL)
    metric("inside_first", time.perf_counter() - t)
    B.change(scene, a, quality=None)
    if a[B.TEXT] != text or b[B.TEXT] != was:
        raise RuntimeError("Back at Automatic the tram is another one than before")
    B.change(scene, a, quality=SP.FULL)
    cam = add_camera(scene, a, places(a)[0])
    B.set_level(a, "NEAR")
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    from mathutils import Vector
    at = cam.matrix_world.translation
    for way, word in (((0, 0, -1), "floor"), ((0, 0, 1), "ceiling"), ((0, 1, 0), "wall"), ((0, -1, 0), "other wall")):
        hit, loc, *_ = scene.ray_cast(dg, at, Vector(way))
        if not hit or (loc - at).length > 3.0:
            raise RuntimeError(f"The camera on the seat has no {word} near it")
    return f"{len(places(a))} places for a camera in this tram; the inside made, taken away and made again; the tram beside it unchanged"


CLASSES = (FRESING_OT_veh_inside, FRESING_MT_veh_inside)
