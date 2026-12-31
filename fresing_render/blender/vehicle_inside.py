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
        says = {"seat": "Sits on a seat and looks across the car", "door": "Stands beside a door and looks along the car", "end": "Stands at one end and looks along the whole car"}
        return says.get(properties.place, cls.__doc__) + ". The camera rides with the car. The car gets Full detail: the first time that takes up to a minute"

    def execute(self, context):
        root, scene = O.selected(context)[0], context.scene
        eye = next((e for e in places(root) if e.id == self.place), None)
        if eye is None:
            self.report({"WARNING"}, "This car has no such place")
            return {"CANCELLED"}
        add_camera(scene, root, eye)
        sp = B.spec(root)
        if SP.is_full(sp):
            from .ops_panels import undo_step
            undo_step("Camera inside")
            self.report({"INFO"}, "The camera is inside the car. Press 0 on the number pad to look through it")
            return {"FINISHED"}
        return O._changed(self, context, [(root, SP.change(sp, quality=SP.FULL))], ["The camera is inside the car. Press 0 on the number pad to look through it"])


class FRESING_MT_veh_inside(bpy.types.Menu):
    bl_label = "Camera inside"
    bl_description = "Puts a camera inside a metro car or a tram: on a seat, at a door, or looking along the car"

    def draw(self, context):
        for k, text in (("seat", "From a seat"), ("door", "At the door"), ("end", "Along the whole car")):
            self.layout.operator("fresing.veh_inside", text=text, icon="CAMERA_DATA").place = k


CLASSES = (FRESING_OT_veh_inside, FRESING_MT_veh_inside)
