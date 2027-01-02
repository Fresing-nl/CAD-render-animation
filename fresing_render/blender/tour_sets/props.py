"""Test tour set "props": Props for scale and people – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

from ..tour import Build, LOOK, _look, _shot, _surround, stop, tour_set


@tour_set("props", "Props for scale and people", "test_crane_a.step", added="0.2.124", changed="0.2.759", order=490)
def build_props(b: Build):
    import bpy
    from mathutils import Vector

    from .. import cameras, props_scale
    from .. import surroundings as sur
    _look("PRODUCT")
    obs = props_scale.line_up(b.scene)
    # task 0521 (B8 F1 row 15): the container stood between the camera and the row and hid the pallet, barrier, IBC,
    # gas rack and trolley – it goes to the far end of the row
    box = next((o for o in obs if o.get(sur.PROP_TAG) == "CONTAINER"), None)
    rest = [o for o in obs if o is not box]
    if box is not None and rest:
        far = max((o.matrix_world @ Vector(c)).y for o in rest for c in o.bound_box)
        box.location.y += far + 1.0 - min((box.matrix_world @ Vector(c)).y for c in box.bound_box)
        box.location.x -= max(0.0, min((box.matrix_world @ Vector(c)).x for c in box.bound_box) -
                              min((o.matrix_world @ Vector(c)).x for o in rest for c in o.bound_box))
        bpy.context.view_layer.update()
    # task 0233: real-size things belong in a hall; task 0521 (B8 F1 row 15): the warehouse's racks stood among the
    # row of props (it keeps only 2 m round the crane clear) – the clean factory hall leaves the floor open
    _surround(b, "FACTORY")
    cameras.add_camera(b.scene, "ISO", 50.0, "Tour props", points=props_scale.corners(obs))
    _shot(b, "@props")
    _shot(b, "@keep_open")
    # task 0918: the tool trolley from near
    from .. import close_props
    close_props.camera_near(b.scene, next(o for o in obs if o.get(sur.PROP_TAG) == "TOOL_TROLLEY"), "Tour from near")
    _shot(b, "@close_up")


def _check_props(scene):
    from .. import props_scale
    return props_scale.check_line_up(scene)


stop("props", LOOK, "props", "Props for scale and people",
     "In a factory hall, beside the crane: three people – one standing in navy overalls and a yellow helmet, one pointing in an orange "
     "offshore coverall with reflective bands and gloves, one with both hands forward in office clothes and a "
     "yellow vest – then a pallet of taped boxes, a red and white barrier, an IBC tank in its cage, a rack of four "
     "gas bottles, a red tool trolley and, at the far end, a container with ribbed walls. Faces, fingers and shoe soles show close "
     "up; nothing floats or sinks into the floor.",
     where="5 Scene & Render > Props for scale (click a person for its pose and clothes)", since="0.2.124",
     check=_check_props, changed="0.2.370", order=290)


def _check_close_up(scene):
    from .. import close_props
    return close_props.check_near(scene)


stop("close_up", LOOK, "props", "The tool trolley from near",
     "The red tool trolley from about 1.5 m. The 3D view shows its simple shape. Open From near under Image size & render and press Show in "
     "the view: sheet edges, handles held by screws, labels in their holders, a ribbed mat, castors with nuts and a brake. "
     "Press it again and the simple shape is back. Render image shows the fine shape by itself.",
     where="5 Scene & Render > Image size & render > From near", since="0.2.755", shot="From near", check=_check_close_up, order=292)

def _check_keep_open(scene):
    from .. import keep_open
    return keep_open.test_check(scene)


stop("keep_open", LOOK, "props", "Keep open: one after another",
     "The same row of props. Try it: tick Keep open above the props and click Euro pallet. It hangs on your mouse; click a few places on "
     "the floor: each click puts one there and the next one follows. Ctrl+Z takes the last one back, Esc stops. The same tick stands in "
     "the Assets window, on the page of the vehicles, and at people, ready-made screens and stickers: there the window stays open too.",
     where="5 Scene & Render > Props for scale > Keep open", since="0.2.759", check=_check_keep_open, order=290.5)
