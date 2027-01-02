"""One more copy of a cable lane in a STEP revision. Match every click before offering a route."""
import json
from collections import defaultdict

import bpy
from bpy.props import IntProperty

from . import build, paths, update_motion


def clicks(data):
    return [p for p in (data["start"], *data["wheels"], data.get("end")) if p]


def route(item):
    try:
        data = json.loads(item.get(paths.ROUTE, "null"))
        if data and all(p.get("uid") for p in clicks(data)):
            return data
    except (ValueError, KeyError, TypeError, AttributeError):
        pass
    return None


def offers(scene, pairs, new):
    """Match the whole pattern by one rigid transform. A tie between neighbours needs a manual pick."""
    if not scene.fresing.cables:
        return []
    paired = {o["uid"]: n for o, n in pairs}
    found = {id(n) for n in paired.values()}
    added = defaultdict(list)

    def shape(n):
        return n["leaf"], n["shape"]

    for n in new:
        if n["kind"] == "part" and id(n) not in found:
            added[shape(n)].append(n)
    if not added:
        return []
    options = defaultdict(list)
    for item in scene.fresing.cables:
        data = route(item)
        if not data:
            continue
        src = [paired.get(p["uid"]) for p in clicks(data)]
        if not all(src):
            continue
        for first in added[shape(src[0])]:
            move = first["mat"] @ src[0]["mat"].inverted_safe()
            targets = []
            for part in src:
                aim = move @ part["mat"]
                hits = [n for n in added[shape(part)] if
                        max(abs(a - b) for r, s in zip(n["mat"], aim) for a, b in zip(r, s)) < .00005 and
                        (n["centre"] - move @ part["centre"]).length < .00005]
                if len(hits) != 1:
                    break
                targets.append(hits[0]["uid"])
            else:
                distance = (first["centre"] - src[0]["centre"]).length
                options[tuple(targets)].append((distance, item.name, [n["uid"] for n in src]))
    out = []
    for targets, choices in options.items():
        choices.sort()
        if len(choices) == 1 or choices[1][0] > choices[0][0] + .00005:
            _, name, source = choices[0]
            out.append(dict(name=name, source=source, targets=targets))
    return out


class FRESING_OT_route_new_lane(bpy.types.Operator):
    """Draws a cable on the new parts using the neighbouring route's clicks, diameter and look. Check its path in Motion"""

    bl_idname = "fresing.route_new_lane"
    bl_label = "Give it a route like its neighbour"
    bl_options = {"UNDO", "REGISTER"}
    index: IntProperty(default=0, options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        scene = context.scene
        report = update_motion.report(scene)
        lanes = report.get("lanes", [])
        if not 0 <= self.index < len(lanes):
            return {"CANCELLED"}
        lane = lanes[self.index]
        item = paths.find(scene, lane["name"])
        data = route(item) if item else None
        parts = {o.get(build.PROP_UID): o for o in build.iter_parts(scene)}
        if not data or [p["uid"] for p in clicks(data)] != lane["source"] or any(
                u not in parts for u in lane["targets"]):
            self.report({"WARNING"}, "The route or its parts changed. Pick the new route in Motion")
            return {"CANCELLED"}
        for p, uid in zip(clicks(data), lane["targets"]):
            p["uid"] = uid
        for other in scene.fresing.cables:
            used = route(other)
            if used and [p["uid"] for p in clicks(used)] == lane["targets"]:
                self.report({"WARNING"}, f"'{other.name}' already uses these parts. Check its route in Motion")
                return {"CANCELLED"}
        try:
            start, wheels, end = paths.route_clicks(data, parts.get)
            made, notes = paths.draw_cable(scene, start, wheels, end, name=item.name, look=item.look,
                                           diameter=item.diameter)
        except paths.PathError as exc:
            self.report({"WARNING"}, f"The new lane could not take this route. {exc}")
            return {"CANCELLED"}
        lanes.pop(self.index)
        scene[update_motion.REPORT] = json.dumps(report)
        scene.fresing.last_message = f"New lane uses '{made.name}'. " + " ".join(notes)
        self.report({"INFO"}, scene.fresing.last_message)
        return {"FINISHED"}


CLASSES = (FRESING_OT_route_new_lane,)
