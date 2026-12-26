"""Study 0503 – probe: can Blender's own side links be hidden in a Python node tree? (real Blender, a window)

    xvfb-run -a -s "-screen 0 1600x1000x24" blender --factory-startup -p 0 0 1600 1000 --python probe_sockets.py -- <out>

Tries, on four links A->B: (1) NodeSocket.hide set AFTER linking, (2) hide set BEFORE linking, (3) NodeSocket.enabled =
False on the output, (4) nothing (control). Reads NodeLink.is_hidden, keeps it after an update and after Ctrl+Z, saves
+ reopens, and takes a picture of the editor. Also: node.location vs. view coordinates and node.dimensions."""
import json
import os
import subprocess
import sys

import bpy

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(argv[0] if argv else "/tmp/probe")
os.makedirs(OUT, exist_ok=True)
R = {}


class T(bpy.types.NodeTree):
    bl_idname = "PROBE_tree"
    bl_label = "Probe"
    bl_icon = "NODETREE"


class S(bpy.types.NodeSocket):
    bl_idname = "PROBE_sock"
    bl_label = "s"

    def draw(self, context, layout, node, text):
        layout.label(text=text)

    @classmethod
    def draw_color_simple(cls):
        return (1, 0.8, 0.2, 1)


class N(bpy.types.Node):
    bl_idname = "PROBE_node"
    bl_label = "Node"

    @classmethod
    def poll(cls, nt):
        return nt.bl_idname == "PROBE_tree"

    def init(self, context):
        self.inputs.new("PROBE_sock", "in")
        self.outputs.new("PROBE_sock", "out")


for c in (T, S, N):
    bpy.utils.register_class(c)


def state(tree):
    return [{"from": l.from_node.name, "to": l.to_node.name, "is_hidden": l.is_hidden, "valid": l.is_valid,
             "out_hide": l.from_socket.hide, "in_hide": l.to_socket.hide, "out_enabled": l.from_socket.enabled}
            for l in tree.links]


def build():
    tree = bpy.data.node_groups.new("probe", "PROBE_tree")
    tree.use_fake_user = True
    out = []
    for i, how in enumerate(("hide_after", "hide_before", "disabled", "control")):
        a = tree.nodes.new("PROBE_node")
        b = tree.nodes.new("PROBE_node")
        a.name, b.name = f"{how}_A", f"{how}_B"
        a.location = (i * 260, 0)
        b.location = (i * 260, -220)          # B straight under A (the top-down place)
        if how == "hide_before":
            a.outputs[0].hide = True
            b.inputs[0].hide = True
        tree.links.new(a.outputs[0], b.inputs[0])
        if how == "hide_after":
            a.outputs[0].hide = True
            b.inputs[0].hide = True
        if how == "disabled":
            a.outputs[0].enabled = False
            b.inputs[0].enabled = False
        out.append(how)
    return tree


def area_of():
    win = bpy.context.window_manager.windows[0]
    return win, max(win.screen.areas, key=lambda a: a.width * a.height)


STEP = [0]


def driver():
    s = STEP[0]
    STEP[0] += 1
    win, area = area_of()
    if s == 0:
        tree = build()
        R["after_build"] = state(tree)
        area.ui_type = "PROBE_tree"
        area.spaces.active.node_tree = tree
        return 0.5
    tree = bpy.data.node_groups["probe"]
    if s == 1:
        tree.update_tag()
        reg = next(r for r in area.regions if r.type == "WINDOW")
        with bpy.context.temp_override(window=win, area=area, region=reg):
            bpy.ops.node.view_all()
        return 0.8
    if s == 2:
        R["after_update_and_draw"] = state(tree)
        reg = next(r for r in area.regions if r.type == "WINDOW")
        n = tree.nodes["control_A"]
        R["ui_scale_fac"] = bpy.context.preferences.system.ui_scale * bpy.context.preferences.system.pixel_size
        R["node_location"] = list(n.location)
        R["node_dimensions"] = list(n.dimensions)
        R["node_width"] = n.width
        R["view_to_region_of_location"] = list(reg.view2d.view_to_region(*n.location, clip=False))
        R["view_to_region_of_location_x_scale"] = list(reg.view2d.view_to_region(
            n.location.x * R["ui_scale_fac"], n.location.y * R["ui_scale_fac"], clip=False))
        R["region"] = [reg.x, reg.y, reg.width, reg.height]
        subprocess.run(["import", "-window", "root", os.path.join(OUT, "probe_sockets.png")], check=False)
        # a change that pushes an undo step, then Ctrl+Z
        bpy.ops.ed.undo_push(message="probe mark")
        tree.nodes["control_A"].location.x += 30
        bpy.ops.ed.undo_push(message="probe move")
        with bpy.context.temp_override(window=win, area=area, region=reg):
            bpy.ops.ed.undo()
        return 0.5
    if s == 3:
        tree = bpy.data.node_groups["probe"]
        R["after_undo"] = state(tree)
        path = os.path.join(OUT, "probe.blend")
        bpy.ops.wm.save_as_mainfile(filepath=path)
        bpy.ops.wm.open_mainfile(filepath=path)
        return 0.5
    if s == 4:
        tree = bpy.data.node_groups["probe"]
        R["after_reopen"] = state(tree)
        # (a) can a linked socket be hidden from Python at all? (b) can a hidden socket be linked by Python?
        l = next(l for l in tree.links if l.from_node.name == "control_A")
        l.from_socket.hide = True
        R["control_hide_after_link_sticks"] = l.from_socket.hide
        json.dump(R, open(os.path.join(OUT, "probe_sockets.json"), "w"), indent=1)
        print("[0503 probe]", json.dumps(R, indent=1), flush=True)
        bpy.ops.wm.quit_blender()
        return None
    return None


bpy.app.timers.register(driver, first_interval=1.5, persistent=True)
